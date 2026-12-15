"""The Hardcore watch (src/wowgold/hardcore.py): nothing live costs six small requests a snapshot hour and leaves no
trace; a blip is written down and starts nothing; the opening is collected in the same run, told once and proposed
once; a restart changes none of that; a failing Hardcore fetch costs the other houses nothing; and no analysis reads
the new houses. No network: Blizzard's answers are made up here."""

from __future__ import annotations

import json
import shutil
from datetime import datetime, timedelta, timezone
from email.utils import format_datetime
from pathlib import Path
from unittest import mock

import pandas as pd
import pytest
from test_collect_robust import _client, _Resp, _Session
from test_health import FakeDiscord

from wowgold import collect, hardcore, health
from wowgold.blizzard import ApiError, ApiResponse, BudgetExceeded
from wowgold.collect import run_collection
from wowgold.config import Paths, Settings
from wowgold.store import COMPACT_HOURLY_COLUMNS, Store

REPO = Path(__file__).resolve().parents[1]
UTC = timezone.utc
NORMAL = [114, 117]
HARDCORE = [115, 112, 118]              # the order of game.houses.watch
T0 = datetime(2027, 1, 14, 17, 4, tzinfo=UTC)
TRACKED = [2447, 2449]                  # chosen on the Normal economy
NORMAL_ITEMS = [2447, 2449, 2450, 765]
HARDCORE_ITEMS = [2447] + list(range(2589, 2619))     # one tracked item and thirty the tracked list never heard of


class Api:
    """Blizzard, made up. A Normal house always has a book. A Hardcore house answers what the test sets: None is a
    404 on both halves, (items, commodities) that many auctions (None for a half: its 404), an exception is raised.
    Every request is written down as (house, half, conditional, retries)."""
    configured = True

    def __init__(self, **books):
        self.t = T0
        self.books: dict[int, object] = {h: None for h in HARDCORE}
        self.asked: list[tuple] = []
        self.before_hardcore = None          # called once, before the first Hardcore request is answered
        self.set(**books)

    def set(self, hours: float | None = None, **books) -> "Api":
        if hours is not None:
            self.t = T0 + timedelta(hours=hours)
        self.books.update({int(k[1:]): v for k, v in books.items()})    # h115=(80, 60)
        return self

    def hardcore_requests(self) -> list[tuple]:
        return [a for a in self.asked if a[0] in HARDCORE]

    def _answer(self, house, half, ims, retries):
        if house in HARDCORE and self.before_hardcore:
            hook, self.before_hardcore = self.before_hardcore, None
            hook()
        self.asked.append((house, half, ims is not None, retries))
        lm = format_datetime(self.t, usegmt=True)
        book = self.books.get(house, (40, 40))
        if isinstance(book, Exception):
            raise book
        n = None if book is None else book[0 if half == "i" else 1]
        if n is None:
            return ApiResponse(404, None, None, "fake")
        if ims == lm:
            return ApiResponse(304, None, lm, "fake")
        ids = HARDCORE_ITEMS if house in HARDCORE else NORMAL_ITEMS
        base = house * 100_000 + (0 if half == "i" else 50_000)
        rows = [{"id": base + i, "item": {"id": ids[i % len(ids)]}, "quantity": 1 if half == "i" else 10,
                 ("buyout" if half == "i" else "unit_price"): 100 + i, "time_left": "LONG"} for i in range(n)]
        return ApiResponse(200, {"auctions": rows}, lm, "fake")

    def auctions(self, ruleset, house, if_modified_since=None, retries=4):
        return self._answer(house, "i", if_modified_since, retries)

    def commodities(self, ruleset, house, if_modified_since=None, retries=4):
        return self._answer(house, "c", if_modified_since, retries)


def _settings(paths, **houses) -> Settings:
    s = Settings.load(paths)                       # a new one each time: what a new run starts from
    s.raw["game"]["houses"].update(hourly=list(NORMAL), hourly_compact=[117], daily_only=[], watch=list(HARDCORE),
                                   watch_min_auctions=100, watch_every_hours=1)
    s.raw["game"]["houses"].update(houses)
    return s


def _setup(tmp_path, **houses):
    paths = Paths(data=tmp_path / "d", cache=tmp_path / "c", site_out=tmp_path / "s")
    paths.ensure()
    return paths, _settings(paths, **houses)


def _run(api: Api, paths, settings) -> dict:
    with mock.patch.object(collect, "now_utc", lambda: api.t + timedelta(minutes=2)):
        return run_collection(api, settings, paths, list(TRACKED))


def _state(paths) -> dict | None:
    p = paths.data / "state" / "hardcore.json"
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else None


def _status(rep: dict) -> dict:
    return {h["house"]: h["status"] for h in rep["houses"]}


def _health(paths, settings, api: Api, later: timedelta = timedelta(minutes=5)) -> dict:
    return health.report(Store(paths.data, paths.cache), settings, now=api.t + later)


# ------------------------------------------------------------------------------------------- nothing live
@pytest.mark.parametrize("closed", [None, (0, 0)], ids=["404", "empty lists"])
def test_nothing_live_costs_six_requests_a_snapshot_hour_and_leaves_no_trace(tmp_path, closed):
    paths, settings = _setup(tmp_path)
    api = Api(h115=closed, h112=closed, h118=closed)
    rep = _run(api, paths, settings)
    assert _status(rep) == {114: "ok", 117: "ok"}                       # the Hardcore houses are not in the run at all
    asked = api.hardcore_requests()
    assert [(h, half) for h, half, _, _ in asked] == [(h, half) for h in HARDCORE for half in "ic"]
    assert all(not conditional and retries == 1 for _, _, conditional, retries in asked)     # one plain attempt each
    n = None if closed is None else 0
    assert rep["watch"]["houses"] == {str(h): {"n_items": n, "n_comm": n} for h in HARDCORE}

    again = _run(api, paths, settings)                                  # 15 minutes later: the same snapshot
    assert _status(again) == {114: "unchanged", 117: "unchanged"}
    assert len(api.hardcore_requests()) == 6                            # no look between snapshots
    assert again["watch"]["looked"] == rep["watch"]["looked"]           # the last look stays in the report

    _run(api.set(hours=1), paths, settings)                             # the next snapshot: the next look
    assert len(api.hardcore_requests()) == 12

    assert _state(paths) is None                                        # no state
    lm = json.loads((paths.data / "state" / "last_modified.json").read_text(encoding="utf-8"))
    assert set(lm) == {"114", "117"}
    assert not any((paths.data / "hourly" / str(h)).exists() for h in HARDCORE)
    assert settings.launch_houses == [] and settings.collected_houses == NORMAL
    disc = FakeDiscord(Store(paths.data, paths.cache))
    hr = _health(paths, settings, api)
    assert hr["hardcore"]["closed"] == HARDCORE and hr["hardcore"]["open"] == {} and not hr["hardcore"]["announce"]
    assert health.notify(hr, disc) == [] and disc.sent == []            # no alert
    assert "Hardcore watch: Horde (115), Alliance (112) and Blackwater (118) not open" in health.text(hr)
    assert hardcore.find_launch({"store": Store(paths.data, paths.cache)}) == []


def test_the_looks_can_be_spaced_out_and_the_switch_turns_them_off(tmp_path):
    paths, settings = _setup(tmp_path, watch_every_hours=6)
    api = Api()
    for hour in range(7):
        _run(api.set(hours=hour), paths, settings)
    assert len(api.hardcore_requests()) == 12                           # hour 0 and hour 6

    paths, settings = _setup(tmp_path / "off", watch=[])
    api = Api(h115=(500, 500))                                          # even a full house: nobody is looking
    rep = _run(api, paths, settings)
    assert api.hardcore_requests() == [] and "watch" not in rep and _state(paths) is None
    assert health.report(Store(paths.data, paths.cache), settings, now=api.t)["hardcore"] is None


def test_a_slip_in_the_watch_settings_falls_back_to_the_defaults(tmp_path):
    paths, settings = _setup(tmp_path, watch_every_hours="often", watch_min_auctions=0)
    api = Api(h115=(4, 8))                                              # twelve: under the default bar of 100
    rep = _run(api, paths, settings)
    assert len(api.hardcore_requests()) == 6 and "opened" not in rep["watch"] and "warnings" not in rep
    _run(api.set(hours=1), paths, settings)                             # every snapshot hour, the default
    assert len(api.hardcore_requests()) == 12 and settings.launch_houses == []
    assert "under the bar of 100" in health.text(_health(paths, settings, api))


# ------------------------------------------------------------------------------------------------- a blip
def test_a_blip_is_written_down_and_starts_nothing(tmp_path):
    paths, settings = _setup(tmp_path)
    api = Api(h115=(3, 9))                                              # twelve auctions: under the bar of 100
    rep = _run(api, paths, settings)
    assert _status(rep) == {114: "ok", 117: "ok"} and "opened" not in rep["watch"]
    st = _state(paths)
    assert st["houses"]["115"]["seen"] == [["2027-01-14T17:04Z", 3, 9]] and "opened" not in st["houses"]["115"]
    assert st["houses"]["115"]["first_seen"] == T0.isoformat() and "opened" not in st and set(st["houses"]) == {"115"}
    _run(api, paths, settings)                                          # the same snapshot again: the same single line
    assert _state(paths) == st
    assert settings.launch_houses == [] and not (paths.data / "hourly" / "115").exists()
    assert "115" not in json.loads((paths.data / "state" / "last_modified.json").read_text(encoding="utf-8"))
    disc = FakeDiscord(Store(paths.data, paths.cache))
    hr = _health(paths, settings, api)
    assert health.notify(hr, disc) == [] and disc.sent == []
    assert "house 115 showed 12 auctions at 2027-01-14T17:04Z, under the bar of 100" in health.text(hr)
    assert hardcore.find_launch({"store": Store(paths.data, paths.cache)}) == []

    _run(api.set(hours=1, h115=None), paths, settings)                  # gone again an hour later
    st = _state(paths)
    assert "first_seen" not in st["houses"]["115"] and st["houses"]["115"]["blips"] == 1
    assert "showed" not in health.text(_health(paths, settings, api))
    _run(api.set(hours=2, h115=(50, 49)), paths, settings)              # 99: still under, and the count starts over
    st = _state(paths)
    assert st["houses"]["115"]["first_seen"] == (T0 + timedelta(hours=2)).isoformat()
    assert [s[0] for s in st["houses"]["115"]["seen"]] == ["2027-01-14T17:04Z", "2027-01-14T19:04Z"]
    assert "opened" not in st and _settings(paths).launch_houses == []
    assert not (paths.data / "hourly" / "115").exists() and disc.sent == []


# -------------------------------------------------------------------------------------------- the opening
@pytest.fixture
def opened(tmp_path):
    """Hour 0: nothing. Hour 1: Horde shows 140 auctions (over the bar), Alliance 50 (under it, but the ruleset is
    live), Blackwater nothing."""
    paths, settings = _setup(tmp_path)
    api = Api()
    _run(api, paths, settings)
    before = len(api.asked)
    rep = _run(api.set(hours=1, h115=(80, 60), h112=(30, 20)), paths, settings)
    return {"paths": paths, "settings": settings, "api": api, "rep": rep, "asked": api.asked[before:],
            "store": Store(paths.data, paths.cache), "at": T0 + timedelta(hours=1)}


def test_the_opening_is_collected_in_the_run_that_sees_it(opened):
    paths, settings, api, rep, at = (opened[k] for k in ("paths", "settings", "api", "rep", "at"))
    assert [h["house"] for h in rep["houses"]] == [114, 117, 115, 112]          # the Normal houses first
    assert _status(rep) == {114: "ok", 117: "ok", 115: "ok", 112: "ok"}
    assert rep["watch"]["opened"] == [115, 112] and settings.launch_houses == [115, 112]
    # the look's own answers are the first snapshot: no house was downloaded twice
    assert sorted(a[:2] for a in opened["asked"] if a[0] in HARDCORE) == sorted((h, half) for h in HARDCORE for half in "ic")

    st = _state(paths)
    assert st["opened"] == at.isoformat() and st["first_seen"] == at.isoformat() and st["bar"] == 100
    assert st["houses"]["115"] == {"first_seen": at.isoformat(), "opened": at.isoformat(), "n_items": 80, "n_comm": 60,
                                   "seen": [["2027-01-14T18:04Z", 80, 60]]}
    assert st["houses"]["112"]["opened"] == at.isoformat() and "118" not in st["houses"]

    store = opened["store"]
    lm = json.loads((paths.data / "state" / "last_modified.json").read_text(encoding="utf-8"))
    assert lm["115"]["ts"] == at.isoformat() and lm["115"]["n_items"] == 80 and "118" not in lm
    for h in (115, 112):                # hourly rows with the compact columns, and the day's all-items archive
        p = store.hourly_path(h, at)
        assert p.read_text(encoding="utf-8").splitlines()[0].split(",") == COMPACT_HOURLY_COLUMNS
        assert (paths.cache / f"archive_{h}_2027-01-14.csv.gz").exists()
    # day zero: the tracked list comes from another economy, so the new house keeps its own markets too
    rows = store.load_hourly(115, days=1, end=at + timedelta(minutes=5))
    assert set(rows["item"].astype(int)) == set(HARDCORE_ITEMS) and len(HARDCORE_ITEMS) > len(TRACKED)
    normal = store.load_hourly(117, days=1, end=at + timedelta(minutes=5))
    assert set(normal["item"].astype(int)) == set(TRACKED)              # an older house keeps the tracked list only


def test_an_opened_house_is_then_collected_like_the_others_and_the_rest_follow_at_their_first_auction(opened):
    paths, api, at = opened["paths"], opened["api"], opened["at"]
    settings = _settings(paths)                                         # a new run: nothing carried over in memory
    before = len(api.asked)
    rep = _run(api.set(hours=2, h115=(70, 55), h112=(35, 30), h118=(None, 1)), paths, settings)
    assert settings.launch_houses == [115, 112, 118]
    assert _status(rep) == {114: "ok", 117: "ok", 115: "ok", 112: "ok", 118: "ok"}
    by_house = {h["house"]: h for h in rep["houses"]}
    assert by_house[115]["sales_estimated"] and by_house[115]["gap_hours"] == 1.0       # diffed against the opening
    asked = api.asked[before:]
    assert [a[2] for a in asked if a[0] == 115] == [True, True]         # the ordinary conditional fetch
    assert [a[2:] for a in asked if a[0] == 118] == [(False, 1), (False, 1)]            # the look, used as its snapshot
    st = _state(paths)
    assert st["houses"]["118"]["opened"] == (at + timedelta(hours=1)).isoformat()       # one commodity was enough
    assert st["opened"] == at.isoformat()                               # the opening itself is the first house's
    assert "watch" in rep and rep["watch"]["opened"] == [118]
    after = _run(api.set(hours=3), paths, _settings(paths))             # every house open: no look, no watch entry
    assert "watch" not in after and len(after["houses"]) == 5
    assert all(a[3] == 4 for a in api.asked if a[0] in HARDCORE and a[2])       # collected with the usual retries


def test_the_day_closes_into_daily_rows_and_retention_covers_the_new_houses(opened):
    paths, api, store = opened["paths"], opened["api"], opened["store"]
    settings = _settings(paths)
    rep = _run(api.set(hours=17, h115=(90, 70), h112=(40, 30)), paths, settings)        # Jan 15, 10:04: a new market day
    assert {h["house"]: h["closed_day"] for h in rep["houses"]}[115] == "2027-01-14"
    daily = store.load_daily(115)
    assert set(daily["day"]) == {"2027-01-14"} and set(daily["item"].astype(int)) == set(HARDCORE_ITEMS)
    assert 115 in settings.gzip_hourly_houses and 115 in settings.compact_hourly_houses
    done = store.apply_retention("2027-01-15", hourly_keep_days=30, gzip_hourly=settings.gzip_hourly_houses)
    assert done["gzipped"] >= 3                                          # Jan 14 of 117, 115 and 112
    assert (paths.data / "hourly" / "115" / "2027-01" / "2027-01-14.csv.gz").exists()
    assert not store.load_hourly(115, days=2, end=api.t + timedelta(minutes=5)).empty   # read back, gzipped or not
    assert store.apply_retention("2027-03-01", hourly_keep_days=30)["hourly_removed"] >= 6
    assert not list((paths.data / "hourly" / "115").glob("*/*.csv*"))   # the 30 days take the new houses too


def test_the_owner_is_told_once_and_a_restart_does_not_tell_him_again(opened):
    paths, settings, api, store = (opened[k] for k in ("paths", "settings", "api", "store"))
    disc = FakeDiscord(store)
    for minutes in (5, 10, 15, 60):                                     # every health check sees it
        health.notify(_health(paths, settings, api, timedelta(minutes=minutes)), disc)
    assert len(disc.sent) == 1
    embed = disc.sent[0]["embeds"][0]
    assert embed["title"] == "Hardcore has opened"
    msg = embed["description"]
    assert ("Alliance (112) and Horde (115) are being collected every hour from 18:04 UTC on Jan 14 "
            "(11:04 am your time)") in msg
    assert "Blackwater (118) has no auctions yet" in msg and "do not read them" in msg
    assert not any(ch in msg for ch in "—–→")                           # plain words for the owner
    disc.save()

    # a restart: new objects from what is on the data branch, a later run, a later check
    settings = _settings(paths)
    rep = _run(api.set(hours=2, h115=(85, 65), h112=(32, 22)), paths, settings)
    assert _status(rep)[115] == "ok" and _status(rep)[112] == "ok"      # collection goes on
    again = FakeDiscord(Store(paths.data, paths.cache))
    hr = _health(paths, settings, api)
    assert hr["hardcore"]["announce"] and health.notify(hr, again) == [] and again.sent == []
    assert ("Hardcore: Alliance (112) and Horde (115) collected since 2027-01-14T18:04:00+00:00; "
            "not open yet: Blackwater (118)") in health.text(hr)
    # the alert keys are forgotten after two weeks: by then the report has stopped offering the message
    late = _health(paths, settings, api, timedelta(days=8))
    forgetful = FakeDiscord(Store(paths.data.parent / "x", paths.data.parent / "y"))      # no memory of any alert
    assert not late["hardcore"]["announce"] and not [k for k in health.notify(late, forgetful) if "hardcore" in k]
    assert all(m["embeds"][0]["title"] != "Hardcore has opened" for m in forgetful.sent)


def test_a_few_auctions_that_stay_for_days_never_open_a_house_until_the_bar_is_lowered(tmp_path):
    """One bar, however long a handful of auctions stays (a test listing relisted for days is not a market). The
    health line keeps naming it, and the owner can let a market that stays small in with a lower bar."""
    paths, settings = _setup(tmp_path)
    api = Api(h115=(4, 8), h118=(None, 2))                              # never near the bar of 100
    for hour in (0, 24, 48, 72):
        rep = _run(api.set(hours=hour), paths, settings)
        assert _status(rep) == {114: "ok", 117: "ok"} and "opened" not in rep["watch"]
    st = _state(paths)
    assert "opened" not in st and [s[0][:10] for s in st["houses"]["115"]["seen"]] == [
        "2027-01-14", "2027-01-15", "2027-01-16", "2027-01-17"]
    hr = _health(paths, settings, api)
    # (runs a day apart leave hourly holes in the primary house, said as missed hours: not this test's subject)
    assert not [k for k in health.notify(hr, FakeDiscord(Store(paths.data, paths.cache))) if "hardcore" in k]
    assert "house 115 showed 12 auctions at 2027-01-17T17:04Z, under the bar of 100" in health.text(hr)
    assert hardcore.find_launch({"store": Store(paths.data, paths.cache)}) == []
    rep = _run(api.set(hours=73), paths, _settings(paths, watch_min_auctions=10))
    assert rep["watch"]["opened"] == [115, 118] and _status(rep)[118] == "ok"   # the other follows at its first one


def test_a_sighting_before_the_bar_is_the_date_the_owner_is_given(tmp_path):
    paths, settings = _setup(tmp_path)
    api = Api(h115=(10, 20))
    _run(api, paths, settings)                                          # 17:04: thirty auctions, under the bar
    _run(api.set(hours=1, h115=(10, 20)), paths, settings)              # 18:04: still thirty
    _run(api.set(hours=2, h115=(60, 90)), paths, settings)              # 19:04: a market
    st = _state(paths)
    assert st["first_seen"] == T0.isoformat() and st["opened"] == (T0 + timedelta(hours=2)).isoformat()
    assert [s[0][11:16] for s in st["houses"]["115"]["seen"]] == ["17:04", "18:04", "19:04"]
    said = hardcore.announcement(hardcore.status(Store(paths.data, paths.cache), settings, api.t))
    assert "from 19:04 UTC on Jan 14" in said[2] and "The first auctions were seen at 17:04 UTC on Jan 14." in said[2]
    assert said[0] == f"watch:hardcore_open:{st['opened']}"


# ---------------------------------------------------------------------------------- the research finding
CALENDAR = """\
events:
  - id: hardcore-launch
    name: Hardcore ruleset launches
    type: hardcore_launch
    start: 2027-01-20T00:00:00Z
    window_days: 45      # a guess
    confidence: announced
    notes: no date yet
recurring: []
"""


def _research(tmp_path, paths, calendar: str = CALENDAR):
    from wowgold.calendar import Calendar

    repo = tmp_path / "repo"
    (repo / "config").mkdir(parents=True, exist_ok=True)
    (repo / "research" / "updates").mkdir(parents=True, exist_ok=True)
    if not (repo / "config" / "calendar.yaml").exists():
        (repo / "config" / "calendar.yaml").write_text(calendar, encoding="utf-8")
    rp = Paths(repo=repo, data=paths.data, cache=paths.cache, site_out=paths.site_out)
    return repo, {"store": Store(paths.data, paths.cache), "paths": rp,
                  "calendar": Calendar.load(repo / "config" / "calendar.yaml")}


def _file(repo: Path, finding: dict, name: str) -> Path:
    from wowgold.research import _yaml

    upd = repo / "research" / "updates" / name
    with upd.open("w", encoding="utf-8") as fh:
        _yaml.dump({"created": "x", "trigger": "test", "findings": [{**finding, "id": "R1"}]}, fh)
    return upd


def test_the_opening_is_proposed_for_the_calendar_once_and_the_owner_decides(opened, tmp_path):
    from wowgold import research
    from wowgold.calendar import Calendar

    repo, ctx = _research(tmp_path, opened["paths"])
    found = hardcore.find_launch(ctx)
    assert len(found) == 1
    f = found[0]
    assert f["type"] == "hardcore_launch" and f["status"] == "pending" and f["confidence"] >= 0.3
    assert f["title"] == "Hardcore opened on Jan 14: put the date on the calendar"
    assert "The calendar has the launch on Jan 20, 2027, give or take 45 days (announced)." in f["summary"]
    assert f["patch"] == [
        {"op": "calendar_set", "id": "hardcore-launch", "field": "start", "value": "2027-01-14T18:00:00Z"},
        {"op": "calendar_set", "id": "hardcore-launch", "field": "confidence", "value": "confirmed"},
        {"op": "calendar_set", "id": "hardcore-launch", "field": "window_days", "value": 0}]
    assert all(research.validate_op(op, repo) is None for op in f["patch"])
    assert f["evidence"]["houses"]["115"]["n_items"] == 80 and set(f["evidence"]["houses"]) == {"112", "115"}
    # nothing was edited: the calendar changes only when the owner accepts
    assert (repo / "config" / "calendar.yaml").read_text(encoding="utf-8") == CALENDAR

    # while it waits for his answer, a later update does not ask again (research.run_update's own filter)
    upd = _file(repo, f, "20270114-1900.yaml")
    assert research._patch_key(hardcore.find_launch(ctx)[0]) in research._pending_patches(repo / "research" / "updates")

    # accepted: the calendar has the observed hour, and there is nothing left to propose
    res = research.apply_update(repo, upd, ["R1"], [])
    assert res["applied"] == ["R1"] and not res["errors"]
    ev = next(e for e in Calendar.load(repo / "config" / "calendar.yaml").events if e.id == "hardcore-launch")
    assert ev.start == datetime(2027, 1, 14, 18, tzinfo=UTC) and ev.confidence == "confirmed" and ev.window_days == 0
    assert hardcore.find_launch(_research(tmp_path, opened["paths"])[1]) == []


def test_a_finding_the_owner_turned_down_is_not_raised_again(opened, tmp_path):
    from wowgold import research

    repo, ctx = _research(tmp_path, opened["paths"])
    upd = _file(repo, hardcore.find_launch(ctx)[0], "20270114-1900.yaml")
    assert research.apply_update(repo, upd, [], ["R1"])["ignored"] == ["R1"]
    assert hardcore.find_launch(ctx) == []                              # research/decisions.jsonl is the memory


def test_without_the_event_the_finding_adds_it_and_the_real_calendar_has_the_event(opened, tmp_path):
    from wowgold import research
    from wowgold.calendar import Calendar

    repo, ctx = _research(tmp_path, opened["paths"], "events: []\nrecurring: []\n")
    patch = hardcore.find_launch(ctx)[0]["patch"]
    assert [op["op"] for op in patch] == ["calendar_add"] and patch[0]["event"]["start"] == "2027-01-14T18:00:00Z"
    assert research.validate_op(patch[0], repo) is None
    assert any(e.id == hardcore.EVENT_ID for e in Calendar.load(REPO / "config" / "calendar.yaml").events)


# ------------------------------------------------------------------- the extra houses cannot hurt the job
def test_the_normal_houses_are_fetched_and_their_state_written_before_any_hardcore_request(tmp_path):
    paths, settings = _setup(tmp_path)
    api = Api(h115=(80, 60))
    seen = {}

    def hook():
        seen["asked"] = [a[0] for a in api.asked]
        seen["lm"] = json.loads((paths.data / "state" / "last_modified.json").read_text(encoding="utf-8"))
    api.before_hardcore = hook
    _run(api, paths, settings)
    assert seen["asked"] == [114, 114, 117, 117]                        # the primary first, then the rest
    assert set(seen["lm"]) == {"114", "117"} and seen["lm"]["114"]["ts"] == T0.isoformat()


@pytest.mark.parametrize("failure", [ApiError("HTTP 503 for /data/wow/ruleset/2/auctions/115"), ValueError("odd answer")])
def test_a_failing_look_costs_the_other_houses_nothing(tmp_path, failure):
    paths, settings = _setup(tmp_path)
    api = Api(h115=failure, h112=(80, 60))
    rep = _run(api, paths, settings)
    assert _status(rep) == {114: "ok", 117: "ok", 112: "ok"}            # the others, and the house that did answer
    assert type(failure).__name__ in rep["watch"]["houses"]["115"]["error"] and rep["watch"]["opened"] == [112]
    assert "warnings" not in rep
    assert len([a for a in api.asked if a[0] == 115]) == 1              # one attempt, no retry
    rep = _run(api.set(hours=1, h115=(5, 5)), paths, _settings(paths))  # the next look: 115 answers, and follows
    assert _status(rep)[115] == "ok" and _state(paths)["houses"]["115"]["opened"]


def test_a_failing_fetch_of_an_opened_house_does_not_stop_the_others_or_fail_the_run(opened):
    from wowgold.pipeline import collect_trouble

    paths, api = opened["paths"], opened["api"]
    settings = _settings(paths)
    rep = _run(api.set(hours=2, h115=RuntimeError("boom"), h112=(35, 30)), paths, settings)
    assert _status(rep) == {114: "ok", 117: "ok", 115: "error", 112: "ok"}
    lm = json.loads((paths.data / "state" / "last_modified.json").read_text(encoding="utf-8"))
    assert lm["114"]["ts"] == api.t.isoformat() and lm["115"]["ts"] == opened["at"].isoformat()
    error, warning = collect_trouble(rep, settings)
    assert error is None and warning.startswith("collect, Hardcore houses: 115 error: RuntimeError")
    # three broken Hardcore houses are still no error; a broken primary is, as before
    hc = [{"house": h, "status": "error", "error": "x"} for h in HARDCORE]
    settings.opened = list(HARDCORE)
    assert collect_trouble({"houses": hc}, settings)[0] is None
    primary = [{"house": 114, "status": "suspect", "why": "y"}]
    assert collect_trouble({"houses": hc + primary}, settings)[0] == "collect: 114 suspect: y"
    rep = _run(api.set(hours=3, h115=(70, 50)), paths, _settings(paths))        # it answers again: collected again
    assert _status(rep)[115] == "ok"


def test_a_run_short_of_time_or_a_broken_watch_never_costs_a_snapshot(tmp_path, monkeypatch):
    import time

    paths, settings = _setup(tmp_path)
    api = Api(h115=(80, 60))
    api.deadline = time.monotonic() + 20                                # under a minute left of the run's budget
    rep = _run(api, paths, settings)
    assert _status(rep) == {114: "ok", 117: "ok"} and api.hardcore_requests() == [] and "watch" not in rep
    del api.deadline

    api.set(hours=1, h115=BudgetExceeded("out of time"))                # the budget runs out during the look
    rep = _run(api, paths, settings)
    assert _status(rep) == {114: "ok", 117: "ok"} and rep["watch"]["stopped"] == "time budget"
    assert len(api.hardcore_requests()) == 1 and _state(paths) is None

    def broken(*a, **k):
        raise RuntimeError("a bug in the watch")
    monkeypatch.setattr(hardcore, "watch", broken)
    rep = _run(api.set(hours=2, h115=(80, 60)), paths, settings)
    assert _status(rep) == {114: "ok", 117: "ok"} and any("hardcore watch: RuntimeError" in w for w in rep["warnings"])
    lm = json.loads((paths.data / "state" / "last_modified.json").read_text(encoding="utf-8"))
    assert lm["114"]["ts"] == api.t.isoformat()


def test_the_watch_asks_once_where_the_collector_retries(monkeypatch):
    waits = []
    monkeypatch.setattr("wowgold.blizzard.time.sleep", lambda s: waits.append(s))
    s = _Session([_Resp(503), _Resp(200, {"auctions": []})])
    with pytest.raises(ApiError, match="HTTP 503"):
        _client(s).auctions(2, 115, retries=1)
    assert len(s.gets) == 1                                             # the second answer was never asked for
    s = _Session([_Resp(503), _Resp(200, {"auctions": []})])
    assert _client(s).commodities(2, 115).status == 200                 # the collector's default: it tries again


def test_a_slow_house_cannot_keep_the_others_from_being_looked_at(tmp_path, monkeypatch):
    class Clock:                    # every reading 20 s after the last: a look has time for one house, then stops
        t = 0.0

        def monotonic(self):
            self.t += 20.0
            return self.t
    monkeypatch.setattr(hardcore, "time", Clock())
    paths, settings = _setup(tmp_path)
    api = Api()
    for hour in range(4):
        assert _run(api.set(hours=hour), paths, settings)["watch"]["stopped"] == "slow answers"
    # each look starts with the house the one before did not reach
    assert [h for h, half, _, _ in api.hardcore_requests() if half == "i"] == [115, 112, 118, 115]


def test_a_fresh_house_keeps_its_hours_while_its_small_counts_jump(opened):
    """Day zero: the opening's 80 item auctions are bought out while 900 commodities come in, and Alliance's few
    halve. On a house of thousands that is a broken half (suspect: no rows for up to three hours); on a house this
    small it is the market, and the hour is kept."""
    from wowgold.collect import suspect_reason

    paths, api, store = opened["paths"], opened["api"], opened["store"]
    rep = _run(api.set(hours=2, h115=(0, 900), h112=(5, 3)), paths, _settings(paths))
    assert _status(rep)[115] == "ok" and _status(rep)[112] == "ok"
    assert store.load_hourly(115, days=1, end=api.t + timedelta(minutes=5))["ts"].nunique() == 2
    assert suspect_reason(0, 900, {"n_items": 80, "n_comm": 60}) is None
    assert suspect_reason(0, 12_000, {"n_items": 40_000, "n_comm": 12_000}).startswith("item auctions missing")
    assert suspect_reason(400, 12_000, {"n_items": 1_000, "n_comm": 12_000}) == "item auctions fell from 1000 to 400"
    assert suspect_reason(10, 10, {"n_items": "two"}) is None          # a damaged count: nothing to compare with


def test_a_state_file_that_cannot_be_read_never_stops_a_run(tmp_path, monkeypatch):
    paths, settings = _setup(tmp_path)
    (paths.data / "state").mkdir(parents=True, exist_ok=True)
    (paths.data / "state" / "hardcore.json").write_text('{"houses": {"115": {"opened": "x"', encoding="utf-8")
    assert hardcore.activate(settings, Store(paths.data, paths.cache)) == []    # torn: as if nothing had opened

    def broken(store):
        raise OSError("unreadable")
    monkeypatch.setattr(hardcore, "load", broken)
    settings.opened = [115]
    assert hardcore.activate(settings, Store(paths.data, paths.cache)) == [] and settings.opened == []
    rep = _run(Api(h115=(80, 60)), paths, settings)
    assert _status(rep) == {114: "ok", 117: "ok"} and any("hardcore watch: OSError" in w for w in rep["warnings"])
    assert health.report(Store(paths.data, paths.cache), settings, now=T0)["hardcore"] is None


def test_a_broken_announcement_never_costs_the_other_alerts(tmp_path, monkeypatch):
    def broken(*a, **k):
        raise ValueError("a bad time zone")
    monkeypatch.setattr(hardcore, "announcement", broken)
    rep = {"problems": [{"key": "fail:collect:7", "level": "alert", "text": "`collect` has failed 3 runs in a row."}],
           "snapshot": {"newest": None}, "hardcore": {"open": {"115": T0.isoformat()}, "announce": True}}
    assert health.notify(rep, FakeDiscord(Store(tmp_path / "d", tmp_path / "c"))) == ["watch:fail:collect:7"]


# -------------------------------------------------------------------------- no analysis reads the new houses
def _hourly(store: Store, house: int, at: datetime, prices: dict[int, int]) -> None:
    for back in range(3):
        stats = pd.DataFrame({"n": 20, "qty": 100, "min": list(prices.values()), "mkt": list(prices.values()),
                              "p10": 1, "p25": 1, "p50": 1, "d5": 1, "d10": 1, "d25": 1, "cost10": 1},
                             index=pd.Index(list(prices), name="item"))
        store.append_hourly(house, at - timedelta(hours=back), stats, None, None, columns=COMPACT_HOURLY_COLUMNS)


def test_the_cross_house_prices_the_forecast_and_the_arena_leave_the_hardcore_houses_out(tmp_path):
    from wowgold import crosshouse, pipeline
    from wowgold.configcheck import settings_errors
    from wowgold.lab.arena import _house_list

    paths, settings = _setup(tmp_path, hourly=[114, 117, 111, 113], hourly_compact=[111, 113])
    store = Store(paths.data, paths.cache)
    at = T0 + timedelta(hours=3)
    for h in (114, 117, 111, 113):
        _hourly(store, h, at, {2447: 100, 2449: 200})                   # a month-old economy: the same prices everywhere
    for h in HARDCORE:
        _hourly(store, h, at, {2447: 5000, 2449: 1})                    # day zero: nothing like them
        store.put_daily(h, pd.DataFrame([{"day": "2027-01-13", "item": 2447, "obs": 24, "mkt_avg": 5000, "min_low": 5000}]))
    store.write_json("state/hardcore.json", {"opened": at.isoformat(), "first_seen": at.isoformat(),
                                             "houses": {str(h): {"opened": at.isoformat()} for h in HARDCORE}})
    assert hardcore.activate(settings, store) == HARDCORE               # they are open and collected...
    assert settings.collected_houses == [114, 117, 111, 113, 115, 112, 118]
    assert settings.hourly_collected == [114, 117, 111, 113, 115, 112, 118]
    assert not store.load_hourly(115, days=1, end=at).empty             # ...and their rows are on disk
    # ...and every list an analysis pools is the same as before they opened
    assert settings.hourly_houses == [114, 117, 111, 113] and settings.all_houses == [114, 117, 111, 113]
    assert settings.daily_only_houses == []
    others = pipeline.peer_hourly(store, settings, 114, at)
    assert set(others) == {117, 111, 113}
    peers = crosshouse.peer_view(store.load_hourly(114, days=1, end=at), others, pd.Timestamp(at))
    assert list(peers["peer_mkt"]) == [100, 200] and (peers["peer_gap"].abs() < 1e-9).all()     # untouched by day zero
    assert set(pipeline.forecast_others(store, settings, 114, 21, at)) == {117, 111, 113}
    assert _house_list({}, settings, 114) == [114, 117, 111, 113]

    # a slip in settings.yaml cannot pool one either: a watch house is taken out of the analysed lists, and said
    slip = _settings(paths, hourly=[114, 117, 111, 113, 115], daily_only=[118])
    hardcore.activate(slip, store)
    assert slip.hourly_houses == [114, 117, 111, 113] and slip.all_houses == [114, 117, 111, 113]
    assert set(pipeline.peer_hourly(store, slip, 114, at)) == {117, 111, 113}
    assert set(pipeline.forecast_others(store, slip, 114, 21, at)) == {117, 111, 113}
    errs = settings_errors(slip.raw)
    assert len(errs) == 2 and all("belongs in one list only" in e for e in errs)


def test_the_watch_settings_are_checked():
    from wowgold.configcheck import settings_errors

    real = Settings.load(Paths())
    assert real.watch_houses == HARDCORE and not settings_errors(real.raw)
    assert not set(real.watch_houses) & set(real.all_houses) and real.launch_houses == []
    bad = {"game": {"houses": {"primary": 114, "watch": [114, 155], "watch_min_auctions": 0, "watch_every_hours": "often"}}}
    errs = settings_errors(bad)
    assert len(errs) == 4 and any("155 is not an auction house id" in e for e in errs)
    assert settings_errors({"game": {"houses": {"watch": "115"}}}) == [
        "settings: game.houses.watch must be a list of auction house ids"]
    assert Settings({"game": {"houses": {"primary": 114, "watch": [114, 115, 115]}}}).watch_houses == [115]
    # every analysed list reads watch_houses: a slip there is skipped (and named by the check), never a run that stops
    slip = Settings({"game": {"houses": {"primary": 114, "hourly": [114, 117], "watch": ["x", 115, None, True, "118"]}}})
    assert slip.watch_houses == [115, 118] and slip.hourly_houses == [114, 117] and slip.all_houses == [114, 117]
    assert Settings({"game": {"houses": {"primary": 114, "hourly": [114, 117], "watch": "115"}}}).all_houses == [114, 117]
    assert settings_errors(slip.raw) == ["settings: game.houses.watch must be a list of auction house ids"]


# --------------------------------------------------------------------------------------------- a refill
def test_a_refill_puts_a_launch_houses_hourly_rows_back(opened, tmp_path):
    from wowgold.restore import refill

    paths, api, store = opened["paths"], opened["api"], opened["store"]
    _run(api.set(hours=2, h115=(70, 55), h112=(35, 30)), paths, _settings(paths))
    end = api.t + timedelta(minutes=5)
    before = store.load_hourly(115, days=2, end=end).sort_values(["ts", "item"]).reset_index(drop=True)
    archives = tmp_path / "archives"
    archives.mkdir()
    for p in paths.cache.glob("archive_*_2027-01-14.csv.gz"):
        shutil.copy(p, archives / ("h" + p.name[len("archive_"):]))
    shutil.rmtree(paths.data / "hourly")                                # the raw rows are lost; the state file is not
    store.write_json("state/tracked.json", {"items": TRACKED})
    rep = refill(Store(paths.data, paths.cache), _settings(paths), archives, now=T0 + timedelta(days=1))
    assert rep["hourly_rows"] > 0
    after = store.load_hourly(115, days=2, end=end).sort_values(["ts", "item"]).reset_index(drop=True)
    assert len(before) == 2 * len(HARDCORE_ITEMS)
    # every item the collector had written, not the tracked two
    assert list(zip(after["ts"], after["item"])) == list(zip(before["ts"], before["item"]))
    assert set(store.load_hourly(117, days=2, end=end)["item"].astype(int)) == set(TRACKED)
