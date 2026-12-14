"""research.find_event_studies and event_study.py: an event's tags measured on seven houses against a narrow control.

A synthetic market of seven houses, hourly snapshots from day -14 to day +8 around an event, with a known profile
injected into one tag's goods (forecast.profile_effect's shape), a market-wide drift that the control must take
out, house-level shocks shared by every good of a house, and noise on every good and snapshot. The finder must
recover lead, peak, decay and size within tolerance, keep event-tagged goods out of its control, propose only
what the interval excludes, and wait for a tag's window to close.
"""
from datetime import datetime, timedelta, timezone

import numpy as np
import pandas as pd
import pytest
import yaml

from wowgold import event_study as es
from wowgold.calendar import Calendar, Event
from wowgold.forecast import Priors, Profile, profile_effect
from wowgold.research import _pending_paths, event_study_proposals, find_event_studies

START = datetime(2026, 12, 9, 23, 0, tzinfo=timezone.utc)
HOUSES = [111, 113, 114, 116, 117, 120, 124]
TRUE = {"runup": 0.40, "lead_days": 8, "peak_days": 0.0, "decay_days": 3, "persist": 0.5}
# tolerances of the recovery test (the fit is on a grid: lead 1-2 days apart, peak half days, decay 1-3 days)
TOL = {"runup": 0.06, "lead_days": 2.0, "peak_days": 0.5, "decay_days": 1.0}
LAST_DAY = 22.4       # the prior (peak -1, decay 21) closes its window at day 23 capped at MAX_WINDOW (21): bins to 21

CONTROL = list(range(100, 140))           # trade goods of level 50, no tag
TAGGED = list(range(200, 225))            # raid_consumable (trade goods too: the control must still leave them out)
HERB_FAIRE = list(range(300, 310))        # trade goods with a Darkmoon Faire tag (the Faire overlaps the window)
TURNIN = [400, 401]                       # "Waylaid" crates: quest turn-ins
LOWLEVEL = list(range(500, 510))          # level-20 trade goods that rise with the event (the broad level would)


def _meta():
    m = {}
    for i in CONTROL + TAGGED + HERB_FAIRE:
        m[i] = {"name": f"Good {i}", "class_id": 7, "level": 50, "stackable": True}
    for i in TURNIN:
        m[i] = {"name": f"Waylaid Supplies {i}", "class_id": 7, "level": 50, "stackable": True}
    for i in LOWLEVEL:
        m[i] = {"name": f"Cheap {i}", "class_id": 7, "level": 20, "stackable": True}
    return m


def _tags(i):
    if i in TAGGED:
        return {"raid_consumable"}
    if i in HERB_FAIRE:
        return {"dmf_turnin"}
    return set()


class _Universe:
    def tags_for(self, i, meta):
        return _tags(int(i))


def _priors(**override):
    p = {"runup": 0.10, "lead_days": 14, "peak_days": -1, "persist": 0.5, "decay_days": 21, "sd": 0.25,
         "confidence": 0.4}
    p.update(override)
    return Priors({"event_types": {
        "raid_unlock": {"tags": {"raid_consumable": p}},
        "darkmoon_faire": {"tags": {"dmf_turnin": {"runup": 0.3, "lead_days": 0, "peak_days": 2, "persist": 0.0,
                                                   "decay_days": 5}}}}})


def _calendar():
    faire = Event(id="faire", name="Darkmoon Faire", type="darkmoon_faire", start=START - timedelta(days=2))
    return Calendar([Event(id="raids", name="Raids", type="raid_unlock", start=START, short="the raids"), faire], [])


def _market(first_day=-14.0, last_day=LAST_DAY, seed=7, true=TRUE):
    """Hourly rows per house: ts, item, qty, min (copper)."""
    rng = np.random.default_rng(seed)
    prof = Profile(sd=0, confidence=0, **true)
    hours = np.arange(int(first_day * 24), int(last_day * 24))
    x = hours / 24.0
    effect = np.array([profile_effect(prof, float(v)) for v in x])
    drift = 0.10 * (x - first_day) / 22.4                            # every good, every house: inflation
    items = CONTROL + TAGGED + HERB_FAIRE + TURNIN + LOWLEVEL
    base = {i: 1000 * (1 + (i % 17)) for i in items}
    ts = pd.to_datetime([START + timedelta(hours=int(k)) for k in hours], utc=True)
    out = {}
    for h in HOUSES:
        shock = np.cumsum(rng.normal(0, 0.008, len(x)))             # the house's own weather, shared by its goods
        size = rng.normal(1.0, 0.25)                                # houses differ in how hard the event hits
        frames = []
        for i in items:
            wander = np.cumsum(rng.normal(0, 0.003, len(x)))         # each good's own slow walk
            lvl = np.log(base[i]) + drift + shock + wander + rng.normal(0, 0.10, len(x))
            if i in TAGGED:
                lvl = lvl + size * effect + rng.normal(0, 0.02)
            if i in LOWLEVEL or i in TURNIN:
                lvl = lvl + 0.5 * effect                            # bought in place of the dear goods
            if i in HERB_FAIRE:
                lvl = lvl + 0.3 * (np.abs(x + 1) < 2)
            frames.append(pd.DataFrame({"ts": ts, "item": i, "qty": 50.0, "min": np.round(np.exp(lvl))}))
        out[h] = pd.concat(frames, ignore_index=True)
    return out


class _Store:
    def __init__(self, hourly, daily=None):
        self.hourly, self.daily = hourly, daily or {}

    def load_hourly(self, house, days=21, items=None, end=None, columns=None):
        d = self.hourly.get(int(house))
        if d is None:
            return pd.DataFrame(columns=["ts", "item", "qty", "min"])
        return d[d["ts"] <= pd.Timestamp(end)].copy()

    def load_daily(self, house, months=24):
        return self.daily.get(int(house), pd.DataFrame(columns=["day", "item", "obs", "min_med", "qty_avg",
                                                                "hours_covered"]))


def _study(hourly, priors=None, daily=None, end_day=LAST_DAY):
    store = _Store(hourly, daily)
    end = pd.Timestamp(START + timedelta(days=end_day))
    meta = _meta()
    panel = es.load_panel_store(store, HOUSES, pd.Timestamp(START), -18, end)
    stack = {i: True for i in meta}
    cal = _calendar()
    ev = next(e for e in cal.events if e.id == "raids")
    return es.study_event(panel, ev, cal, priors or _priors(), _tags, meta, stack, end, daily=daily)


@pytest.fixture(scope="module")
def market():
    return _market()


@pytest.fixture(scope="module")
def study(market):
    return _study(market)


def test_the_profile_is_recovered_within_tolerance(study):
    t = study["tags"]["raid_consumable"]
    m = es.measured_params(t["group"])
    assert abs(m["runup"]["point"] - TRUE["runup"]) <= TOL["runup"]
    assert abs(m["lead_days"]["point"] - TRUE["lead_days"]) <= TOL["lead_days"]
    assert abs(m["peak_days"]["point"] - TRUE["peak_days"]) <= TOL["peak_days"]
    assert abs(np.exp(m["decay_days"]["point"]) - TRUE["decay_days"]) <= TOL["decay_days"]
    assert m["runup"]["lo"] < TRUE["runup"] < m["runup"]["hi"]
    # the study's robust peak (the highest day of each house's path, averaged) sits near the injected size
    assert abs(t["group"]["across"]["peak"]["mean"] - TRUE["runup"]) < 0.12


def test_the_control_holds_no_event_tagged_good(study, market):
    ids = set().union(*map(set, study["control_ids"].values()))
    assert ids and ids <= set(CONTROL)
    assert not ids & set(TAGGED)          # the event's own tag
    assert not ids & set(HERB_FAIRE)      # another event whose window overlaps
    assert not ids & set(TURNIN) and not ids & set(LOWLEVEL)
    assert "dmf_turnin" in study["excluded_tags"] and "raid_consumable" in study["excluded_tags"]
    # the market moved (drift and the house's own weather), the control carries the move, and the tag's path
    # against it starts flat
    path = pd.Series(study["control_path"][114])
    d = market[114][market[114]["item"].isin(study["control_ids"][114])]
    k = np.floor((d["ts"] - pd.Timestamp(START)).dt.total_seconds() / 86400)
    b = d.assign(k=k).groupby(["item", "k"])["min"].median().unstack("k")
    moved = float(np.median(np.log(b[0] / b[study["base_bins"]].median(axis=1))))
    assert abs(moved) > 0.03 and path.loc[0] == pytest.approx(moved, abs=0.01)
    assert study["tags"]["raid_consumable"]["group"]["pooled_path"][-12] == pytest.approx(0, abs=0.03)


def test_control_good_rules():
    meta = _meta()
    assert es.control_good(meta[100], set(), "Good 100", {"raid_consumable"})
    assert not es.control_good(meta[200], {"raid_consumable"}, "Good 200", {"raid_consumable"})
    assert not es.control_good(meta[400], set(), meta[400]["name"], set())
    assert not es.control_good(meta[500], set(), "Cheap 500", set())               # below level 35
    assert not es.control_good({"class_id": 0, "level": 60}, set(), "Food", set())  # not a trade good


def test_changes_are_proposed_only_where_the_interval_excludes_the_prior(study):
    priors = _priors()
    found = event_study_proposals({**study, "name": "the raids"}, priors, "raid_unlock")
    assert len(found) == 1
    f = found[0]
    ops = {o["path"].rsplit(".", 1)[-1]: o for o in f["patch"]}
    assert {"runup", "lead_days", "peak_days", "decay_days"} <= set(ops)
    for o in ops.values():
        assert o["path"].startswith("event_types.raid_unlock.tags.raid_consumable.")
        assert o["file"] == "config/priors.yaml"
    # shrunk toward the prior by one event's evidence: at most halfway
    assert 0.10 < ops["runup"]["value"] <= 0.10 + 0.5 * (TRUE["runup"] - 0.10) + 0.03
    assert TRUE["lead_days"] <= ops["lead_days"]["value"] < 14
    assert -1 < ops["peak_days"]["value"] <= TRUE["peak_days"]
    assert TRUE["decay_days"] < ops["decay_days"]["value"] < 21
    assert f["type"] == "event_study" and f["status"] == "pending"
    # a parameter proposed once for this event is not proposed again
    again = event_study_proposals({**study, "name": "the raids"}, priors, "raid_unlock",
                                  done={("raids", "raid_consumable", k) for k in ops})
    assert not again or not {o["path"].rsplit(".", 1)[-1] for o in again[0]["patch"]} & set(ops)


def test_nothing_is_proposed_when_the_interval_holds_the_prior(market):
    priors = _priors(**{k: TRUE[k] for k in ("runup", "lead_days", "peak_days", "decay_days", "persist")})
    st = _study(market, priors)
    assert "raid_consumable" in st["tags"]
    assert event_study_proposals({**st, "name": "the raids"}, priors, "raid_unlock") == []


def test_a_tag_is_measured_only_once_its_window_closed(market):
    """P2 (red team Dec 15, R8): not at the prior peak + 2 days, but once the decay (peak -1 + 21 days, capped at
    MAX_WINDOW) and its margin are in the data."""
    assert es.MAX_WINDOW == 21
    for day in (2.2, 8.4, 21.6):
        early = _study(market, end_day=day)
        assert "raid_consumable" not in early["tags"]
        assert early["skipped"]["raid_consumable"].startswith("window open: needs full bins to day 21")
    later = _study(market, end_day=22.2)
    assert "raid_consumable" in later["tags"] and later["tags"]["raid_consumable"]["window"][1] == 21


def test_the_pre_window_comes_from_daily_api_rows_where_hourly_rows_are_gone(market):
    """Five houses keep hourly rows only from day -8 (like the compact houses before Dec 2): their base comes from
    the daily rows of API days; a scan day (few hours covered) is never used."""
    hourly, daily = {}, {}
    for h, d in market.items():
        x = (d["ts"] - pd.Timestamp(START)).dt.total_seconds() / 86400
        if h not in (114, 117):
            day = (d["ts"] - pd.Timedelta(hours=10)).dt.strftime("%Y-%m-%d")
            g = d.assign(day=day).groupby(["day", "item"]).agg(min_med=("min", "median"), qty_avg=("qty", "mean"),
                                                               obs=("min", "size")).reset_index()
            g["hours_covered"] = 24.0
            g.loc[g["day"] == g["day"].min(), "hours_covered"] = 2.0   # a scan-like day: not an API day
            daily[h] = g
            d = d[x >= -8]
        hourly[h] = d
    st = _study(hourly, daily=daily)
    assert st["filled_from_daily"] > 0 and st["base_bins"][0] <= -11
    m = es.measured_params(st["tags"]["raid_consumable"]["group"])
    assert m["runup"]["n"] == 7
    assert abs(m["runup"]["point"] - TRUE["runup"]) <= TOL["runup"]
    assert abs(m["peak_days"]["point"] - TRUE["peak_days"]) <= TOL["peak_days"]


def test_find_event_studies_end_to_end(market, tmp_path):
    store = _Store(market)
    now = START + timedelta(days=LAST_DAY)
    found = find_event_studies(store, _calendar(), _priors(), _Universe(), _meta(), now, houses=HOUSES,
                               updates_dir=tmp_path)
    found = [f for f in found if f["evidence"]["event"] == "raids"]
    assert [f["evidence"]["tag"] for f in found] == ["raid_consumable"]
    ev = found[0]["evidence"]
    assert ev["houses"] == 7 and ev["event"] == "raids" and ev["control_goods_per_house"] >= 30
    assert found[0]["title"].startswith("the raids: raid consumable peaked")


def test_an_inherited_tag_is_proposed_on_the_parent_unscaled(study):
    """A content patch inherits raid_unlock's tags at scale 0.8: its runup is proposed on raid_unlock's entry, the
    measured size divided by the scale."""
    priors = Priors({"event_types": {
        "raid_unlock": {"tags": {"raid_consumable": {"runup": 0.10, "lead_days": 14, "peak_days": -1,
                                                     "persist": 0.5, "decay_days": 21, "sd": 0.25}}},
        "content_patch": {"inherit": "raid_unlock", "scale": 0.8}}})
    tags = {"raid_consumable": {**study["tags"]["raid_consumable"],
                                "prior": priors.tag_profiles("content_patch")["raid_consumable"]}}
    found = event_study_proposals({**study, "tags": tags, "name": "spring"}, priors, "content_patch")
    ops = {o["path"]: o for o in found[0]["patch"]}
    op = ops["event_types.raid_unlock.tags.raid_consumable.runup"]
    assert op["old"] == 0.10
    same = event_study_proposals({**study, "name": "x"}, _priors(), "raid_unlock")[0]
    plain = next(o for o in same["patch"] if o["path"].endswith("runup"))["value"]
    assert op["value"] > plain                      # the same measurement is a bigger bump at full scale


def test_the_vectorized_fit_matches_the_scalar_profile():
    xs = np.array([b + 0.5 for b in range(-12, 7)])
    base_x = np.array([-11.5, -10.5, -9.5])
    truth = es.profile_curve(0.3, 6, 0.5, 0.4, 3, xs) - es.profile_curve(0.3, 6, 0.5, 0.4, 3, base_x).mean()
    f = es.fit_profile(xs, truth, [-12, -11, -10])
    assert f["lead_days"] == 6 and f["peak_days"] == 0.5 and f["decay_days"] == 3
    assert f["runup"] == pytest.approx(0.3, abs=1e-9) and f["persist"] == pytest.approx(0.4, abs=1e-9)


# ------------------------------------------------------------------ red team of Dec 15, 2026 (R5-R7)
def test_a_path_a_pending_finding_already_patches_is_left_alone(study, tmp_path):
    """R7: a session's external finding pending on the same path (R20261214-0945-05 on the Dec 9 raids' timing) is
    not met by a second value from the finder; once it is decided the path is free again."""
    path = "event_types.raid_unlock.tags.raid_consumable.lead_days"
    upd = tmp_path / "20261214-0945.yaml"
    upd.write_text(yaml.safe_dump({"findings": [
        {"id": "R1", "type": "external", "status": "pending", "patch": [{"op": "set", "path": path, "value": 10}]},
        {"id": "R2", "type": "external", "status": "ignored",
         "patch": [{"op": "set", "path": path.replace("lead_days", "peak_days"), "value": 0}]}]}), encoding="utf-8")
    pending = _pending_paths(tmp_path)
    assert pending == {path: "R1"}
    f = event_study_proposals({**study, "name": "the raids"}, _priors(), "raid_unlock", pending=pending)[0]
    ops = {o["path"].rsplit(".", 1)[-1] for o in f["patch"]}
    assert "lead_days" not in ops and "peak_days" in ops
    assert "R1" in f["evidence"]["params"]["lead_days"]["not_proposed"]
    # a pending replacement of the whole tag entry holds every parameter under it
    whole = {"event_types.raid_unlock.tags.raid_consumable": "R3"}
    assert event_study_proposals({**study, "name": "the raids"}, _priors(), "raid_unlock", pending=whole) == []


def test_a_lead_whose_run_up_starts_in_the_base_is_not_proposed():
    """R6: with the data starting 10 days out, a 12-day lead puts the run-up's start before the base ends: censored,
    so not proposed (the Dec 9 study's raid consumable lead, 12 of a possible 14)."""
    true = dict(TRUE, lead_days=12)
    st = _study(_market(first_day=-10.0, true=true), _priors(lead_days=5))
    t = st["tags"]["raid_consumable"]
    assert t["window"][0] == -10
    f = event_study_proposals({**st, "name": "the raids"}, _priors(lead_days=5), "raid_unlock")[0]
    row = f["evidence"]["params"]["lead_days"]
    assert "proposed" not in row and row["not_proposed"].startswith("not identified")
    assert "runup" in {o["path"].rsplit(".", 1)[-1] for o in f["patch"]}


def test_persist_is_not_proposed_across_a_sign_change_of_the_runup(study):
    """R5: persist is a share of the bump; a prior dip measured as a rise would flip its meaning."""
    priors = _priors(runup=-0.10, persist=-1.5)
    tags = {"raid_consumable": {**study["tags"]["raid_consumable"],
                                "prior": priors.tag_profiles("raid_unlock")["raid_consumable"]}}
    f = event_study_proposals({**study, "tags": tags, "name": "the raids"}, priors, "raid_unlock")[0]
    ops = {o["path"].rsplit(".", 1)[-1]: o for o in f["patch"]}
    assert ops["runup"]["value"] > 0 and "persist" not in ops
    assert f["evidence"]["params"]["persist"]["not_proposed"].startswith("the runup changes sign")


# ------------------------------------------------------------------ red team of Dec 15, 2026 (P2, P3)
def test_a_window_waits_for_a_fitted_decay_longer_than_the_prior():
    """P2: the prior's decay (3 days) closes the window at day 5, but the houses fit a 10-day decay: the tag waits
    for that decay and its margin, then is read on the longer window."""
    true = dict(TRUE, decay_days=10, persist=0.2)
    priors = _priors(decay_days=3, peak_days=-1)
    # read the late study past MAX_WINDOW (21 days): a shorter late read sits on the edge where a refit decay a day
    # longer keeps the window open (it failed so on one CI runner, Dec 14); past the cap it is read whatever the fit
    m = _market(last_day=22.4, true=true, seed=11)
    early = _study(m, priors, end_day=9.4)
    assert "raid_consumable" not in early["tags"]
    assert "the fitted decay runs to day" in early["skipped"]["raid_consumable"]
    late = _study(m, priors, end_day=22.4)
    t = late["tags"]["raid_consumable"]
    assert t["window"][1] >= 11            # well past the prior's close at day 5
    assert abs(np.exp(es.measured_params(t["group"])["decay_days"]["point"]) - 10) <= 3


def test_a_tag_is_not_read_once_the_hours_around_the_start_are_gone(market):
    """The hourly tree keeps 30 days: a window read after the hours around the start have left it is not read."""
    gone = {h: d[((d["ts"] - pd.Timestamp(START)).dt.total_seconds() / 86400).between(-1, 1, inclusive="left") == False]  # noqa: E712
            for h, d in market.items()}
    st = _study(gone)
    assert not st["tags"] and "hourly tree" in st["why"]


def test_the_control_is_chosen_on_listings_before_the_start(market):
    """P3 (R10): a good that stops being listed after the start is still a control good (its listings before the
    event are what picks it); one missing before the start is not."""
    m = {h: d.copy() for h, d in market.items()}
    x = {h: (d["ts"] - pd.Timestamp(START)).dt.total_seconds() / 86400 for h, d in m.items()}
    for h, d in m.items():
        m[h] = d[~((d["item"] == CONTROL[0]) & (x[h] >= 0)) & ~((d["item"] == CONTROL[1]) & (x[h] < -5))]
    st = _study(m)
    ids = set(st["control_ids"][114])
    assert CONTROL[0] in ids and CONTROL[1] not in ids


def test_timing_points_are_the_centre_of_their_intervals(study):
    """P3 (R9): every parameter's point is the statistic its interval is centred on (the mean of the house fits)."""
    m = es.measured_params(study["tags"]["raid_consumable"]["group"])
    for name in ("runup", "lead_days", "peak_days", "decay_days"):
        q = m[name]
        assert q["point"] == pytest.approx((q["lo"] + q["hi"]) / 2)
    q = m["persist"]
    assert q["kept"] == pytest.approx((q["lo"] + q["hi"]) / 2)
