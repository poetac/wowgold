"""His own listings hour by hour (own_hours.py, research/AGENDA.md G1): the rows, and the collect hook's rules."""
from __future__ import annotations

import json
import shutil
from datetime import datetime, timedelta, timezone

import pandas as pd

from wowgold import own_hours
from wowgold.own_hours import COLUMNS, hour_rows
from wowgold.snapshot import diff_snapshots
from wowgold.store import Store

from test_collect_robust import _Client, _setup


def _book(rows):
    """rows: (id, item, qty, unit, tl, kind)"""
    return pd.DataFrame(rows, columns=["id", "item", "qty", "unit", "tl", "kind"])


def test_rows_for_his_listings_only_with_what_the_count_put_on_each():
    prev = _book([
        (10, 7, 5, 90, "LONG", "c"),        # his: first in line, gone (a sale or his cancel)
        (11, 7, 20, 100, "VERY_LONG", "c"),  # someone else's, partly bought: never written
        (12, 7, 8, 120, "LONG", "c"),       # his, behind the walk, untouched
        (13, 9, 1, 5000, "LONG", "i"),      # his gear, still there
    ])
    curr = _book([(11, 7, 12, 100, "VERY_LONG", "c"), (12, 7, 8, 120, "LONG", "c"), (13, 9, 1, 5000, "MEDIUM", "i")])
    per: dict = {}
    diff_snapshots(prev, curr, 1.0, per_listing=per)
    r = hour_rows(prev, curr, {10, 12, 13, 99}, per).set_index("id")
    assert list(r.index) == [10, 12, 13]                                 # 11 is not his; 99 is not in the book
    assert (r.at[10, "qty_before"], r.at[10, "qty_after"], r.at[10, "tl_after"]) == (5, 0, "")
    assert [r.at[10, k] for k in ("lo", "hi", "sure")] == per[10] == [5, 5, 0]
    assert [r.at[12, k] for k in ("lo", "hi", "sure")] == [0, 0, 0] and r.at[12, "qty_after"] == 8
    assert (r.at[13, "kind"], r.at[13, "tl_before"], r.at[13, "tl_after"]) == ("i", "LONG", "MEDIUM")
    assert hour_rows(prev, curr, set(), per).empty and hour_rows(None, curr, {10}, per).empty


def _his_posts(paths, ids, when):
    d = paths.data / "ledger" / "events"
    d.mkdir(parents=True, exist_ok=True)
    rows = [{"t": when.timestamp(), "c": "Main", "e": "posted", "id": i} for i in ids]
    rows.append({"t": when.timestamp(), "c": "Main", "e": "post", "item": 2447, "qty": 10, "unit": 101})
    rows.append({"t": (when - timedelta(days=5)).timestamp(), "c": "Main", "e": "posted", "id": 5002})   # long gone
    (d / f"{when:%Y-%m}.jsonl").write_text("\n".join(json.dumps(r) for r in rows) + "\n", encoding="utf-8")


def _rows(paths):
    return own_hours.load(Store(paths.data, paths.cache).root)


def test_collect_keeps_his_listings_each_hour_once(tmp_path):
    from wowgold.collect import run_collection

    paths, settings = _setup(tmp_path)
    t0 = datetime.now(timezone.utc).replace(second=0, microsecond=0) - timedelta(hours=3)
    _his_posts(paths, [5001, 5038, 1039, 77777], t0 - timedelta(hours=1))
    rep = run_collection(_Client(t0), settings, paths, {2447})["houses"][0]
    assert rep["own_listings"] is None                             # a first snapshot: nothing to diff against
    rep = run_collection(_Client(t0 + timedelta(hours=1), n=35), settings, paths, {2447})["houses"][0]
    assert rep["own_listings"] == 3
    rows = _rows(paths)
    assert list(rows.columns) == COLUMNS
    assert set(rows["id"]) == {5001, 5038, 1039}                   # his logged ids in the book; 5002 is too old
    r = rows.set_index("id")
    assert r.at[5001, "qty_after"] == 10 and r.at[5038, "qty_after"] == 0 and r.at[1039, "qty_after"] == 0
    assert (r.at[5038, "kind"], r.at[1039, "kind"]) == ("c", "i")
    assert set(rows["ts"]) == {(t0 + timedelta(hours=1)).strftime("%Y-%m-%dT%H:%MZ")} and (rows["gap_h"] == 1.0).all()
    # what the sales count put on each is what diff_snapshots gives that listing on the same pair
    from wowgold.collect import combine, parse_auctions
    c0, c1 = _Client(t0), _Client(t0 + timedelta(hours=1), n=35)
    book = lambda c: combine(parse_auctions(c.auctions(0, 114).data, "i"), parse_auctions(c.commodities(0, 114).data, "c"))  # noqa: E731
    per: dict = {}
    diff_snapshots(book(c0), book(c1), 1.0, per_listing=per)
    for aid in (5001, 5038, 1039):
        assert [int(r.at[aid, k]) for k in ("lo", "hi", "sure")] == per.get(aid, [0, 0, 0])
    # the next hour: only 5001 is still listed; a forced re-collect of it adds nothing
    run_collection(_Client(t0 + timedelta(hours=2), n=30), settings, paths, {2447})
    rows = _rows(paths)
    assert rows["ts"].nunique() == 2 and set(rows[rows["ts"] == rows["ts"].max()]["id"]) == {5001}
    before = len(rows)
    run_collection(_Client(t0 + timedelta(hours=2), n=30), settings, paths, {2447}, force=True)
    assert len(_rows(paths)) == before


def test_no_rows_off_his_house_or_without_his_ids(tmp_path):
    from wowgold.collect import run_collection

    paths, settings = _setup(tmp_path)
    t0 = datetime.now(timezone.utc).replace(second=0, microsecond=0) - timedelta(hours=3)
    run_collection(_Client(t0), settings, paths, {2447})
    rep = run_collection(_Client(t0 + timedelta(hours=1), n=35), settings, paths, {2447})["houses"][0]
    assert rep["own_listings"] == 0 and _rows(paths).empty        # no "posted" event logged
    settings.raw["game"]["houses"]["primary"] = 117                # 114 is not his house now
    _his_posts(paths, [5001], t0)
    rep = run_collection(_Client(t0 + timedelta(hours=2), n=30), settings, paths, {2447})["houses"][0]
    assert rep["own_listings"] is None and _rows(paths).empty


def test_no_rows_from_a_stale_baseline(tmp_path):
    from wowgold.collect import run_collection

    paths, settings = _setup(tmp_path)
    t0 = datetime.now(timezone.utc).replace(second=0, microsecond=0) - timedelta(hours=3)
    _his_posts(paths, [5001], t0 - timedelta(hours=1))
    run_collection(_Client(t0), settings, paths, {2447})
    saved = tmp_path / "cache_t0"
    shutil.copytree(paths.cache, saved)
    run_collection(_Client(t0 + timedelta(hours=1), n=35), settings, paths, {2447})
    n1 = len(_rows(paths))
    assert n1 == 1
    shutil.rmtree(paths.cache)
    shutil.copytree(saved, paths.cache)                     # an older baseline than the data branch has
    rep = run_collection(_Client(t0 + timedelta(hours=2), n=30), settings, paths, {2447})["houses"][0]
    assert rep["baseline"] == "stale" and rep["own_listings"] is None and len(_rows(paths)) == n1


def test_a_broken_own_listings_step_never_costs_the_snapshot(tmp_path, monkeypatch):
    from wowgold.collect import run_collection

    paths, settings = _setup(tmp_path)
    t0 = datetime.now(timezone.utc).replace(second=0, microsecond=0) - timedelta(hours=2)
    _his_posts(paths, [5001], t0 - timedelta(hours=1))
    run_collection(_Client(t0), settings, paths, {2447})

    def boom(*a, **k):
        raise ValueError("bad row")

    monkeypatch.setattr(own_hours, "hour_rows", boom)
    rep = run_collection(_Client(t0 + timedelta(hours=1), n=35), settings, paths, {2447})
    h = rep["houses"][0]
    assert h["status"] == "ok" and h["sales_estimated"] is True and h["own_listings"] is None
    assert h["fates"] and any("own listings 114" in w for w in rep["warnings"])
    assert Store(paths.data, paths.cache).load_prev(114)[1] is not None


def test_closed_months_are_gzipped_and_still_read(tmp_path):
    st = Store(tmp_path / "d", tmp_path / "c")
    p = st.root / "learn" / "own_listings" / "2026-11.csv"
    row = {"ts": "2026-11-30T23:26Z", "gap_h": 1.0, "id": 5, "item": 7, "kind": "c", "qty_before": 4, "qty_after": 0,
           "unit": 90, "tl_before": "LONG", "tl_after": "", "lo": 4, "hi": 4, "sure": 0}
    st.append_rows(p, pd.DataFrame([row]), COLUMNS)
    st.append_rows(p.with_name("2026-12.csv"), pd.DataFrame([dict(row, ts="2026-12-01T00:26Z")]), COLUMNS)
    st.apply_retention("2026-12-03")
    assert not p.exists() and p.with_name("2026-11.csv.gz").exists() and p.with_name("2026-12.csv").exists()
    got = own_hours.load(st.root)
    assert len(got) == 2 and got["tl_after"].tolist() == ["", ""] and got["lo"].tolist() == [4, 4]
    assert len(own_hours.load(st.root, ["2026-12"])) == 1
