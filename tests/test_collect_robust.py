"""The collection path under failure: what the API can answer, what a killed run leaves behind, what a damaged state
file does to the next run (src/wowgold/blizzard.py, collect.py, snapshot.py, store.py, .github/workflows/collect.yml).
No network: every answer is made up here."""

from __future__ import annotations

import gzip
import json
import os
import re
import subprocess
import sys
from datetime import datetime, timedelta, timezone
from email.utils import format_datetime

import pandas as pd
import pytest

from wowgold import blizzard
from wowgold.blizzard import ApiError, ApiResponse, BlizzardClient
from wowgold.store import HOURLY_COLUMNS, Store, hourly_rows

REPO = __import__("pathlib").Path(__file__).resolve().parents[1]


# ----------------------------------------------------------------------------- the API client
class _Resp:
    def __init__(self, status=200, body=None, text=None, headers=None):
        self.status_code, self._body, self._text, self.headers = status, body, text, headers or {}

    def json(self):
        if self._text is not None:
            return json.loads(self._text)       # raises ValueError (JSONDecodeError) on a cut-off or HTML body
        return self._body


class _Session:
    """Answers GETs from a script; OAuth posts hand out numbered tokens."""

    def __init__(self, gets, token_answer=None):
        self.gets, self.headers, self.tokens, self.seen = list(gets), {}, 0, []
        self.token_answer = token_answer

    def post(self, url, **kw):
        self.tokens += 1
        return self.token_answer or _Resp(200, {"access_token": f"t{self.tokens}", "expires_in": 86400})

    def get(self, url, params=None, headers=None, timeout=None):
        self.seen.append(headers.get("Authorization"))
        r = self.gets.pop(0)
        if isinstance(r, Exception):
            raise r
        return r


@pytest.fixture
def no_sleep(monkeypatch):
    waits = []
    monkeypatch.setattr(blizzard.time, "sleep", lambda s: waits.append(s))
    return waits


def _client(session):
    return BlizzardClient("id", "secret", session=session)


def test_a_cut_off_or_html_body_is_retried_not_a_crash(no_sleep):
    s = _Session([_Resp(200, text='{"auctions": [{"id": 1'), _Resp(200, text="<html>maintenance</html>"),
                  _Resp(200, {"auctions": []}, headers={"Last-Modified": "x"})])
    r = _client(s).auctions(2, 114)
    assert r.status == 200 and r.data == {"auctions": []} and len(no_sleep) == 2
    s = _Session([_Resp(200, text="")] * 4)
    with pytest.raises(ApiError, match="unreadable body"):
        _client(s).auctions(2, 114)


def test_429_waits_as_long_as_the_server_asks_but_never_past_30_seconds(no_sleep):
    s = _Session([_Resp(429, headers={"Retry-After": "3"}), _Resp(503, headers={"Retry-After": "600"}),
                  _Resp(502, headers={"Retry-After": "Wed, 21 Oct 2026 07:28:00 GMT"}), _Resp(200, {"auctions": []})])
    assert _client(s).auctions(2, 114).status == 200
    assert no_sleep == [3.0, 30.0, 8.0]          # seconds as given; capped; a date form falls back to exponential


def test_an_expired_token_is_renewed_mid_run(no_sleep):
    s = _Session([_Resp(200, {"auctions": []}), _Resp(401), _Resp(200, {"auctions": []})])
    c = _client(s)
    c.auctions(2, 114)
    c.commodities(2, 114)
    assert s.seen == ["Bearer t1", "Bearer t1", "Bearer t2"] and s.tokens == 2
    s = _Session([_Resp(401)] * 4)
    with pytest.raises(ApiError, match="HTTP 401"):       # says why, not "giving up: None"
        _client(s).auctions(2, 114)


@pytest.mark.parametrize("answer", [_Resp(200, text="<html>oops</html>"), _Resp(200, {"error": "x"}),
                                    _Resp(200, {"access_token": ""}), _Resp(200, ["not", "a", "dict"])])
def test_an_oauth_answer_without_a_token_is_an_api_error(answer):
    with pytest.raises(ApiError, match="OAuth"):
        _client(_Session([], token_answer=answer)).token()


# ----------------------------------------------------------------------------- parsing what comes back
def test_odd_listings_cost_themselves_never_the_house():
    from wowgold.snapshot import parse_auctions

    good = {"id": 1, "item": {"id": 2447}, "quantity": 5, "unit_price": 100, "time_left": "LONG"}
    rows = [good, None, 7, "x", [],
            {"id": 2, "item": {}, "quantity": 1, "buyout": 500},                    # an item object without an id
            {"id": 3, "item": True, "quantity": 1, "buyout": 500},                  # not an id
            {"id": 4, "item": {"id": 2447}, "quantity": 1, "unit_price": 10**30},   # past any int64
            {"id": 5, "item": {"id": 2447}, "quantity": 10**12, "unit_price": 100},
            {"id": 6, "item": {"id": 2447}, "quantity": -3, "unit_price": 100},
            {"id": None, "item": {"id": 2447}, "quantity": 1, "unit_price": 100},
            {"id": 8, "item": 2449, "quantity": "2", "unit_price": "40", "time_left": "SOMETHING_NEW"}]
    df = parse_auctions({"auctions": rows}, "c")
    assert sorted(df["id"]) == [1, 8] and sorted(df["item"]) == [2447, 2449]
    for payload in (None, [], "x", {"auctions": None}, {"auctions": {"1": good}}, {}):
        assert parse_auctions(payload, "i").empty


# ----------------------------------------------------------------------------- collect_house / run_collection
class _Client:
    configured = True

    def __init__(self, lm: datetime, n: int = 40):
        self.lm, self.n = format_datetime(lm, usegmt=True), n

    def _payload(self, kind):
        base = 1000 if kind == "i" else 5000
        rows = [{"id": base + i, "item": {"id": 2447 + i % 3}, "quantity": 1 if kind == "i" else 10,
                 ("buyout" if kind == "i" else "unit_price"): 100 + i, "time_left": "LONG"} for i in range(self.n)]
        return ApiResponse(200, {"auctions": rows}, self.lm, "fake")

    def auctions(self, ruleset, house, if_modified_since=None):
        return self._payload("i")

    def commodities(self, ruleset, house, if_modified_since=None):
        return self._payload("c")


def _setup(tmp_path):
    from wowgold.config import Paths, Settings

    paths = Paths(data=tmp_path / "d", cache=tmp_path / "c", site_out=tmp_path / "s")
    paths.ensure()
    settings = Settings.load(paths)
    settings.raw["game"]["houses"]["hourly"] = [114]
    settings.raw["game"]["houses"]["daily_only"] = []
    settings.raw["game"]["houses"]["watch"] = []      # this fake answers every house id: nothing to watch for
    return paths, settings


@pytest.mark.parametrize("bad", ['["not", "an", "object"]', '"x"', '{"114": "garbage"}',
                                 '{"114": {"n_items": 40, "n_comm": 40, "suspect_n": "two"}}'])
def test_a_damaged_last_modified_state_never_stops_every_run(tmp_path, bad):
    from wowgold.collect import run_collection

    paths, settings = _setup(tmp_path)
    (paths.data / "state").mkdir(parents=True)
    (paths.data / "state" / "last_modified.json").write_text(bad, encoding="utf-8")
    rep = run_collection(_Client(datetime.now(timezone.utc) - timedelta(minutes=5)), settings, paths, {2447})
    assert [h["status"] for h in rep["houses"]] == ["ok"]
    assert isinstance(json.loads((paths.data / "state" / "last_modified.json").read_text(encoding="utf-8"))["114"], dict)


def test_a_last_modified_from_the_future_does_not_freeze_the_house(tmp_path):
    from wowgold.collect import run_collection

    paths, settings = _setup(tmp_path)
    now = datetime.now(timezone.utc)
    rep = run_collection(_Client(now + timedelta(days=3)), settings, paths, {2447})
    ts = datetime.fromisoformat(rep["houses"][0]["ts"])
    assert abs((ts - now).total_seconds()) < 120              # dated now, not in three days
    # a cache stamped in the future by an older run does not make every later snapshot "the same one"
    st = Store(paths.data, paths.cache)
    prev, _ = st.load_prev(114)
    st.save_prev(114, prev, now + timedelta(days=3))
    rep = run_collection(_Client(now + timedelta(minutes=1)), settings, paths, {2447})
    assert rep["houses"][0]["status"] == "ok"


def test_a_broken_flips_list_does_not_cost_the_primary_snapshot(tmp_path, monkeypatch):
    from wowgold import collect

    paths, settings = _setup(tmp_path)

    def boom(*a, **k):
        raise KeyError("vendor")

    monkeypatch.setattr(collect, "write_flips", boom)
    monkeypatch.setattr("wowgold.metadata.trusted_vendor", lambda meta: {2447: 50})
    rep = collect.run_collection(_Client(datetime.now(timezone.utc) - timedelta(minutes=5)), settings, paths, {2447})
    assert rep["houses"][0]["status"] == "ok" and rep["houses"][0]["flips"] is None
    assert any("flips 114" in w for w in rep["warnings"])
    assert (paths.cache / "prev_114.csv.gz").exists()


# ----------------------------------------------------------------------------- the day's archive
def _stats(price=90):
    return pd.DataFrame({"n": [3], "qty": [100], "min": [price], "mkt": [100], "p10": [95], "p25": [97], "p50": [100],
                         "d5": [10], "d10": [20], "d25": [40], "cost10": [900]}, index=pd.Index([7], name="item"))


def test_a_run_killed_mid_append_costs_one_snapshot_not_the_day(tmp_path):
    """Appends used to write a gzip member straight onto the day's file. A run killed in the middle (the collect
    step's 10-minute cap) left half a member at the end: pandas then read nothing of the file, the day got no daily
    rows, and every later append went after the torn member, unreadable too."""
    st = Store(tmp_path / "d", tmp_path / "c")
    sales = pd.DataFrame({"sold_lo": [5], "sold_hi": [6], "new_qty": [1], "sold_sure": [2]}, index=pd.Index([7], name="item"))
    t0 = datetime(2026, 11, 28, 11, 0, tzinfo=timezone.utc)
    for i in range(3):
        st.append_archive_rows(114, "2026-11-28", hourly_rows(_stats(), sales, t0 + timedelta(hours=i), 1.0, sold_out=True))
    p = st.archive_path(114, "2026-11-28")
    torn = gzip.compress(b"2026-11-28T14:00Z,7,3,100,90,100,95,97,100,10,20,40,900,5,6,1,1.0,2\n" * 50, mtime=0)
    p.write_bytes(p.read_bytes() + torn[: len(torn) // 2])
    with pytest.raises((EOFError, OSError)):
        pd.read_csv(p, compression="gzip")                    # what the close used to see
    day = st.close_days(114, "2026-11-29")[0].set_index("item")
    assert day.loc[7, "obs"] == 3 and day.loc[7, "sold_lo"] == 15

    # appending after a torn end repairs the file first, so the uploaded archive is readable from end to end
    p2 = st.archive_path(113, "2026-11-28")
    st.append_archive_rows(113, "2026-11-28", hourly_rows(_stats(), sales, t0, 1.0, sold_out=True))
    p2.write_bytes(p2.read_bytes() + torn[:40])
    st.append_archive_rows(113, "2026-11-28", hourly_rows(_stats(), sales, t0 + timedelta(hours=1), 1.0, sold_out=True))
    back = pd.read_csv(p2, compression="gzip")
    assert list(back.columns) == HOURLY_COLUMNS and len(back) == 2
    assert any("repaired a torn archive" in w for w in st.warnings)
    assert not list(st.cache.glob("*.tmp"))


def test_the_same_snapshot_archived_twice_counts_once(tmp_path):
    """mode=force reprocesses the newest snapshot: its rows went into the day's archive a second time and the
    day's sales were counted twice for that hour."""
    st = Store(tmp_path / "d", tmp_path / "c")
    sales = pd.DataFrame({"sold_lo": [5], "sold_hi": [6], "new_qty": [1], "sold_sure": [2]}, index=pd.Index([7], name="item"))
    t0 = datetime(2026, 11, 28, 11, 0, tzinfo=timezone.utc)
    for t in (t0, t0 + timedelta(hours=1), t0 + timedelta(hours=1)):
        st.append_archive_rows(114, "2026-11-28", hourly_rows(_stats(), sales, t, 1.0, sold_out=True))
    day = st.close_days(114, "2026-11-29")[0].set_index("item")
    assert (day.loc[7, "obs"], day.loc[7, "sold_lo"], day.loc[7, "sold_sure"], day.loc[7, "hours_covered"]) == (2, 10, 4, 2.0)


def test_the_raw_snapshot_and_previous_snapshot_time_are_written_aside_first(tmp_path, monkeypatch):
    from wowgold.collect import save_raw_snapshot

    st = Store(tmp_path / "d", tmp_path / "c")
    df = pd.DataFrame({"id": [1], "item": [7], "qty": [1], "unit": [5], "tl": ["LONG"], "kind": ["c"]})

    def killed(self, path, *a, **k):          # the process dies with half a file written
        open(path, "wb").write(b"\x1f\x8b\x08half")
        raise KeyboardInterrupt

    monkeypatch.setattr(pd.DataFrame, "to_csv", killed)
    with pytest.raises(KeyboardInterrupt):
        save_raw_snapshot(st, 114, "2026-11-28", df)
    monkeypatch.undo()
    assert not (st.cache / "raw_114_2026-11-28.csv.gz").exists()       # so the next snapshot takes its place
    save_raw_snapshot(st, 114, "2026-11-28", df)
    assert len(pd.read_csv(st.cache / "raw_114_2026-11-28.csv.gz")) == 1
    st.save_prev(114, df, datetime(2026, 11, 28, 11, tzinfo=timezone.utc))
    assert st.load_prev(114)[1] == datetime(2026, 11, 28, 11, tzinfo=timezone.utc)
    assert not list(st.cache.glob("*.tmp"))


# ----------------------------------------------------------------------------- the workflow's shell
def _step(name):
    import yaml
    wf = yaml.safe_load((REPO / ".github" / "workflows" / "collect.yml").read_text(encoding="utf-8"))
    return {s.get("name"): s for s in wf["jobs"]["run"]["steps"]}[name]["run"]


def _shim(tmp_path, name, body):
    d = tmp_path / "bin"
    d.mkdir(exist_ok=True)
    f = d / name
    f.write_text("#!/usr/bin/env bash\n" + body, encoding="utf-8")
    f.chmod(0o755)
    return d


def test_a_collection_that_reports_errors_still_saves_its_cache(tmp_path):
    """`wowgold run` exits 1 when a step reported an error, snapshots taken or not. Under the runner's `bash -e`
    the outputs were never written, so the run cache was not saved while the data branch moved on."""
    (tmp_path / "state").mkdir()
    (tmp_path / "state" / "health.json").write_text(json.dumps({"collect": {"houses": [{"house": 114, "status": "ok"}]}}), encoding="utf-8")
    out = tmp_path / "out.txt"
    out.write_text("", encoding="utf-8")
    bindir = _shim(tmp_path, "python", f'if [ "$1" = "-m" ]; then exit 1; fi\nexec "{sys.executable}" "$@"\n')
    env = {**os.environ, "PATH": f"{bindir}:{os.environ['PATH']}", "WOWGOLD_DATA": str(tmp_path),
           "GITHUB_OUTPUT": str(out), "MODE": "full"}
    r = subprocess.run(["bash", "-e", "-c", _step("Collect")], env=env, capture_output=True, text=True, encoding="utf-8")
    assert r.returncode == 1                                   # still red: the error is not hidden
    assert dict(line.split("=", 1) for line in out.read_text(encoding="utf-8").split()) == {"new_snapshot": "true", "save_cache": "true"}


@pytest.mark.parametrize("ls_rc,expect_rc,orphan", [(128, 1, False), (2, 0, True), (0, 0, False)])
def test_an_unreachable_data_branch_is_never_replaced_by_a_new_one(tmp_path, ls_rc, expect_rc, orphan):
    log = tmp_path / "git.log"
    bindir = _shim(tmp_path, "git", f'echo "$*" >> "{log}"\nif [ "$1" = ls-remote ]; then exit {ls_rc}; fi\nexit 0\n')
    _shim(tmp_path, "sleep", "exit 0\n")
    _shim(tmp_path, "cp", "exit 0\n")
    (tmp_path / "datastore").mkdir()
    env = {**os.environ, "PATH": f"{bindir}:{os.environ['PATH']}"}
    r = subprocess.run(["bash", "-e", "-c", _step("Check out the data branch (create it on first run)")],
                       env=env, capture_output=True, text=True, cwd=tmp_path, encoding="utf-8")
    calls = log.read_text(encoding="utf-8")
    assert r.returncode == expect_rc, r.stdout + r.stderr
    assert ("checkout --orphan" in calls) is orphan
    assert len(re.findall("ls-remote", calls)) == (3 if ls_rc == 128 else 1)


def test_a_cache_older_than_the_data_branch_is_not_diffed_against(tmp_path):
    """The previous snapshot lives in the Actions cache, the record of the last one in the data branch. A run whose
    cache was not saved leaves the next run an older baseline; diffing against it counted the same sales twice."""
    import shutil

    from wowgold.collect import run_collection

    paths, settings = _setup(tmp_path)
    t0 = datetime.now(timezone.utc).replace(second=0, microsecond=0) - timedelta(hours=3)
    run_collection(_Client(t0), settings, paths, {2447})
    saved = tmp_path / "cache_t0"
    shutil.copytree(paths.cache, saved)                      # the last cache that was saved
    run_collection(_Client(t0 + timedelta(hours=1), n=35), settings, paths, {2447})
    shutil.rmtree(paths.cache)
    shutil.copytree(saved, paths.cache)                      # ...restored by the next run
    rep = run_collection(_Client(t0 + timedelta(hours=2), n=30), settings, paths, {2447})["houses"][0]
    assert rep["status"] == "ok" and rep["baseline"] == "stale" and rep["sales_estimated"] is False
    h = Store(paths.data, paths.cache).load_hourly(114, days=2)
    last = h[h["ts"] == h["ts"].max()]
    assert (last["sold_lo"] == -1).all() and (last["gap_h"] == -1).all()
    # and the snapshot after it diffs normally again
    rep = run_collection(_Client(t0 + timedelta(hours=3), n=28), settings, paths, {2447})["houses"][0]
    assert rep["baseline"] == "ok" and rep["sales_estimated"] is True


def test_a_gap_longer_than_the_diff_limit_is_unknown_sales_not_zero(tmp_path):
    """Dec 1: the Mac slept seven hours. Sales over a gap past MAX_DIFF_GAP_HOURS are not estimated: the rows say
    -1 (unknown) and the day's hours_covered leaves those hours out, so nothing reads them as zero sales."""
    from wowgold.collect import MAX_DIFF_GAP_HOURS, run_collection

    paths, settings = _setup(tmp_path)
    t0 = datetime.now(timezone.utc).replace(second=0, microsecond=0) - timedelta(hours=9)
    run_collection(_Client(t0), settings, paths, {2447})
    rep = run_collection(_Client(t0 + timedelta(hours=MAX_DIFF_GAP_HOURS + 1), n=20), settings, paths, {2447})
    h = rep["houses"][0]
    assert h["status"] == "ok" and h["gap_hours"] == MAX_DIFF_GAP_HOURS + 1 and h["sales_estimated"] is False
    rows = Store(paths.data, paths.cache).load_hourly(114, days=2)
    last = rows[rows["ts"] == rows["ts"].max()]
    assert (last[["sold_lo", "sold_hi", "new_qty", "gap_h"]] == -1).all().all()


def test_a_forced_recollect_never_erases_the_hours_measured_sales(tmp_path):
    """mode=force fetches the same snapshot again with a gap of 0, so its second row has unknown sales (-1): the
    archive's dedup kept that row and the hour's measured sales were lost."""
    st = Store(tmp_path / "d", tmp_path / "c")
    sales = pd.DataFrame({"sold_lo": [5], "sold_hi": [6], "new_qty": [1], "sold_sure": [2]}, index=pd.Index([7], name="item"))
    t0 = datetime(2026, 11, 28, 11, 0, tzinfo=timezone.utc)
    st.append_archive_rows(114, "2026-11-28", hourly_rows(_stats(), sales, t0, 1.0, sold_out=True))
    st.append_archive_rows(114, "2026-11-28", hourly_rows(_stats(), None, t0, None, sold_out=True))
    day = st.close_days(114, "2026-11-29")[0].set_index("item")
    assert (day.loc[7, "sold_lo"], day.loc[7, "hours_covered"]) == (5, 1.0)


def test_a_snapshot_the_data_branch_already_has_is_not_appended_again(tmp_path):
    """With a stale cache, Blizzard serving the already-recorded snapshot again would append it with unknown
    sales and hide the sales the data branch already measured for it."""
    import shutil

    from wowgold.collect import run_collection

    paths, settings = _setup(tmp_path)
    t0 = datetime.now(timezone.utc).replace(second=0, microsecond=0) - timedelta(hours=3)
    run_collection(_Client(t0), settings, paths, {2447})
    saved = tmp_path / "cache_t0"
    shutil.copytree(paths.cache, saved)
    run_collection(_Client(t0 + timedelta(hours=1), n=35), settings, paths, {2447})
    before = Store(paths.data, paths.cache).load_hourly(114, days=2)
    shutil.rmtree(paths.cache)
    shutil.copytree(saved, paths.cache)
    rep = run_collection(_Client(t0 + timedelta(hours=1), n=35), settings, paths, {2447})["houses"][0]
    assert rep["status"] == "same-snapshot"
    after = Store(paths.data, paths.cache).load_hourly(114, days=2)
    assert len(after) == len(before) and (after["sold_lo"] >= 0).any()
