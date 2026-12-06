"""Every house hourly (Dec 2): the tracked set on all seven houses, compact columns on the compact houses, the cap on
the secondary houses, daily rollups as before, closed days gzipped and still read."""

from __future__ import annotations

import gzip
from datetime import datetime, timezone

import pandas as pd
import pytest

from wowgold.store import COMPACT_HOURLY_COLUMNS, HOURLY_COLUMNS, Store

HOUSES = [114, 117, 111, 113, 120, 124, 116]
COMPACT = [111, 113, 120, 124, 116]


def _header(p) -> list[str]:
    op = gzip.open if p.name.endswith(".gz") else open
    with op(p, "rt", encoding="utf-8") as fh:
        return fh.readline().strip().split(",")


@pytest.fixture(scope="module")
def collected(tmp_path_factory):
    import os

    from wowgold.collect import run_collection
    from wowgold.config import Paths, Settings
    from wowgold.selftest import ITEMS, META, FakeClient, SimMarket

    tmp = tmp_path_factory.mktemp("hourly7")
    keep = {k: os.environ.get(k) for k in ("WOWGOLD_DATA", "WOWGOLD_CACHE", "WOWGOLD_SITE_OUT")}
    os.environ["WOWGOLD_DATA"], os.environ["WOWGOLD_CACHE"] = str(tmp / "data"), str(tmp / "cache")
    os.environ["WOWGOLD_SITE_OUT"] = str(tmp / "site")
    try:
        paths = Paths()
        paths.ensure()
        settings = Settings.load(paths)
        settings.raw["game"]["houses"].update(hourly=list(HOUSES), hourly_compact=list(COMPACT), daily_only=[],
                                              watch=[])      # the simulated API answers every house id
        settings.raw["tracking"]["secondary_hourly_items"] = 4
        store = Store(paths.data, paths.cache)
        store.add_items_meta(META)
        tracked = sorted(ITEMS)                       # ordered, as state/tracked.json is
        sim = SimMarket(datetime(2026, 11, 26, 0, tzinfo=timezone.utc))
        client = FakeClient(sim)
        reports = []
        for _ in range(13):                           # past 10:00 UTC: market day Nov 25 closes
            sim.step()
            reports.append(run_collection(client, settings, paths, tracked))
        yield {"store": Store(paths.data, paths.cache), "settings": settings, "tracked": tracked, "reports": reports,
               "items": ITEMS}
    finally:
        for k, val in keep.items():
            if val is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = val


def test_every_house_writes_hourly_rows(collected):
    store, tracked = collected["store"], collected["tracked"]
    for h in HOUSES:
        files = sorted((store.root / "hourly" / str(h)).glob("*/*.csv*"))
        assert files, f"house {h} wrote no hourly rows"
        rows = store.load_hourly(h, days=3, end=datetime(2026, 11, 26, 13, tzinfo=timezone.utc))
        assert rows["ts"].nunique() == 13
        items = set(rows["item"].astype(int))
        if h == 114:
            assert items == set(tracked) & items and len(items) > 4          # the primary keeps the whole list
        else:
            assert items <= set(tracked[:4]) and len(items) == 4             # the cap holds: the list's head only
        assert (rows["sold_lo"] >= 0).sum() > 0                               # sales were diffed after the first hour
    last = collected["reports"][-1]
    assert all(r["status"] == "ok" and r["hourly_rows"] > 0 for r in last["houses"])


def test_compact_houses_keep_the_compact_columns(collected):
    store = collected["store"]
    for h in HOUSES:
        for p in (store.root / "hourly" / str(h)).glob("*/*.csv"):
            assert _header(p) == (COMPACT_HOURLY_COLUMNS if h in COMPACT else HOURLY_COLUMNS), (h, p.name)
    rows = store.load_hourly(111, days=3, end=datetime(2026, 11, 26, 13, tzinfo=timezone.utc))
    assert list(rows.columns[:len(HOURLY_COLUMNS)]) == HOURLY_COLUMNS   # read by name: the rest come back blank
    assert rows["p10"].isna().all() and rows["mkt"].notna().all()


def test_daily_rollups_are_written_for_every_house_as_before(collected):
    store = collected["store"]
    for h in HOUSES:
        d = store.load_daily(h)
        assert not d.empty and set(d["day"]) == {"2026-11-25"}, h
        # every item, not just the tracked head: daily rows come from the all-items archive
        assert set(d["item"].astype(int)) == set(collected["items"]), h


def test_retention_gzips_closed_days_of_the_other_houses_and_loaders_read_both(collected, tmp_path):
    import shutil

    src = collected["store"]
    shutil.copytree(src.root, tmp_path / "data")
    st = Store(tmp_path / "data", tmp_path / "cache")
    end = datetime(2026, 11, 26, 13, tzinfo=timezone.utc)
    before = {h: st.load_hourly(h, days=3, end=end) for h in HOUSES}
    rep = st.apply_retention("2026-11-27", hourly_keep_days=30, gzip_hourly=collected["settings"].gzip_hourly_houses)
    assert rep["gzipped"] == 6
    assert (st.root / "hourly" / "114" / "2026-11" / "2026-11-26.csv").exists()          # the primary stays plain
    for h in HOUSES[1:]:
        assert (st.root / "hourly" / str(h) / "2026-11" / "2026-11-26.csv.gz").exists()
        assert not (st.root / "hourly" / str(h) / "2026-11" / "2026-11-26.csv").exists()
    for h in HOUSES:
        pd.testing.assert_frame_equal(st.load_hourly(h, days=3, end=end), before[h], check_dtype=False)
    # a late row for a gzipped day is read beside it, then folded in on the next pass
    late = before[111].tail(1).copy()
    late["ts"] = late["ts"] + pd.Timedelta(minutes=5)
    late["ts"] = late["ts"].dt.strftime("%Y-%m-%dT%H:%MZ")
    late[COMPACT_HOURLY_COLUMNS].to_csv(st.root / "hourly" / "111" / "2026-11" / "2026-11-26.csv", index=False)
    assert len(st.load_hourly(111, days=3, end=end)) == len(before[111]) + 1
    assert st.apply_retention("2026-11-27", gzip_hourly=[111])["gzipped"] == 1
    gz = st.root / "hourly" / "111" / "2026-11" / "2026-11-26.csv.gz"
    assert not gz.with_name("2026-11-26.csv").exists() and _header(gz) == COMPACT_HOURLY_COLUMNS
    assert len(st.load_hourly(111, days=3, end=end)) == len(before[111]) + 1
    # and the 30 days take the gzipped days too
    assert st.apply_retention("2027-01-10", hourly_keep_days=30)["hourly_removed"] == 7


def test_load_hourly_reads_only_the_columns_asked(collected):
    rows = collected["store"].load_hourly(113, days=3, end=datetime(2026, 11, 26, 13, tzinfo=timezone.utc),
                                          columns=["mkt"])
    assert list(rows.columns) == ["ts", "item", "mkt"] and not rows.empty
    assert str(rows["ts"].dt.tz) == "UTC"


def test_a_wider_file_takes_narrower_rows_under_its_own_header(tmp_path):
    st = Store(tmp_path / "data", tmp_path / "cache")
    ts = datetime(2026, 12, 2, 1, tzinfo=timezone.utc)
    stats = pd.DataFrame({"n": [2], "qty": [5], "min": [10], "mkt": [11], "p10": [10], "p25": [10], "p50": [12],
                          "d5": [1], "d10": [2], "d25": [5], "cost10": [20]}, index=pd.Index([7], name="item"))
    st.append_hourly(117, ts, stats, None, None)                                    # a full-schema day
    p = st.hourly_path(117, ts)
    size = p.stat().st_size
    st.append_hourly(117, ts.replace(hour=2), stats, None, None, columns=COMPACT_HOURLY_COLUMNS)
    assert _header(p) == HOURLY_COLUMNS and p.stat().st_size > size                  # appended, not rewritten
    rows = st.load_hourly(117, days=1, end=ts.replace(hour=3))
    assert len(rows) == 2 and rows["p10"].isna().sum() == 1 and rows["mkt"].tolist() == [11, 11]


def test_settings_make_every_house_hourly():
    from wowgold.config import Paths, Settings
    from wowgold.configcheck import settings_errors

    s = Settings.load(Paths())
    assert set(s.hourly_houses) == set(HOUSES) and s.daily_only_houses == []
    assert s.all_houses[:2] == [114, 117]                   # the fetch order keeps the primary first
    assert 114 not in s.compact_hourly_houses and 117 not in s.compact_hourly_houses
    assert s.gzip_hourly_houses == [h for h in s.hourly_houses if h != 114]
    assert not settings_errors(s.raw)
    assert settings_errors({"game": {"houses": {"hourly_compact": "111"}}})


def test_the_blackwater_advice_keeps_the_items_it_had(collected):
    from wowgold.pipeline import advice_rows

    tracked = collected["tracked"]
    rows = collected["store"].load_hourly(117, days=3, end=datetime(2026, 11, 26, 13, tzinfo=timezone.utc))
    assert advice_rows(rows, tracked, 4).equals(rows.reset_index(drop=True))        # the cap of the test run
    kept = advice_rows(rows, tracked, 2)
    assert set(kept["item"].astype(int)) == set(tracked[:2]) and len(kept) < len(rows)
    assert advice_rows(rows, None, 2) is rows                                          # no tracked list: unchanged
    assert advice_rows(rows.iloc[:0], tracked, 2).empty


def test_the_pipeline_reads_the_advice_cap_of_300():
    from wowgold.config import Paths, Settings

    s = Settings.load(Paths())
    assert int(s.get("tracking.secondary_advice_items")) == 300


def test_analyze_limits_the_blackwater_view_to_the_advice_items(collected, tmp_path, monkeypatch):
    import shutil
    from datetime import timedelta

    from wowgold.config import Paths
    from wowgold.pipeline import analyze, load_context

    shutil.copytree(collected["store"].root, tmp_path / "data")
    monkeypatch.setenv("WOWGOLD_DATA", str(tmp_path / "data"))
    monkeypatch.setenv("WOWGOLD_CACHE", str(tmp_path / "cache"))
    monkeypatch.setenv("WOWGOLD_SITE_OUT", str(tmp_path / "site"))
    tracked = collected["tracked"]
    Store(tmp_path / "data", tmp_path / "cache").write_json("state/tracked.json", {"day": "2026-11-26", "items": tracked})
    settings = collected["settings"]
    monkeypatch.setitem(settings.raw["tracking"], "secondary_advice_items", 2)
    ctx = load_context(Paths(), settings)
    ctx.now = datetime(2026, 11, 26, 13, 20, tzinfo=timezone.utc)
    analyze(ctx)
    assert set(ctx.bw_hourly["item"].astype(int)) == set(tracked[:2])       # 4 kept hourly, 2 read by the advice
    assert ctx.now - timedelta(days=1) < ctx.bw_hourly["ts"].max().to_pydatetime() <= ctx.now
