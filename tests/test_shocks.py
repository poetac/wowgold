"""The shock detector (src/wowgold/shocks.py) on a synthetic seven-house market with injected shocks and noise."""

from __future__ import annotations

import math
from datetime import datetime, timezone
from types import SimpleNamespace

import numpy as np
import pandas as pd
import pytest

from wowgold import shocks
from wowgold.calendar import Event
from wowgold.research import validate_op

HOUSES = [111, 113, 114, 116, 117, 120, 124]
START = pd.Timestamp("2026-12-01T00:00Z")
N_H = 300
GAP = range(120, 126)          # the collector's machine asleep: no house has these hours
COMMON, LOCAL, SUPPLY = 1, 2, 3
HERBS = list(range(10, 20))
T_COMMON, T_LOCAL, T_DRIFT, T_SUPPLY, T_HERBS = 200, 150, 180, 220, 250


def market(seed: int = 7, inject: bool = True) -> pd.DataFrame:
    """30 goods on 7 houses, hourly: a base price, each house's own drift, house-specific noise and the odd
    single-house jump; with `inject`, the shocks of the module docstring's kinds."""
    rng = np.random.default_rng(seed)
    items = np.arange(1, 31)
    base = rng.uniform(math.log(500), math.log(50000), len(items))
    rows = []
    for k, h in enumerate(HOUSES):
        drift = np.cumsum(rng.normal(0, 0.004, N_H))
        lp = base[None, :] + drift[:, None] + rng.normal(0, 0.03, (N_H, len(items)))
        lq = np.log(rng.uniform(40, 80, (N_H, len(items))))
        for _ in range(6):                                   # one cheap or dear listing on one house for a few hours
            t, i = rng.integers(30, N_H - 5), rng.integers(0, len(items))
            lp[t:t + 3, i] += rng.choice([-0.6, 0.6])
        if inject:
            lp[T_COMMON:, COMMON - 1] += 0.5                 # every house, at once: a stealth hotfix
            if k == 0:
                lp[T_LOCAL:, LOCAL - 1] += 0.8               # one house only: noise
            if k == 3:
                lp[T_DRIFT:, :] += 0.3                       # one house's every good: its drift
            if k != 6:
                lp[T_SUPPLY:, SUPPLY - 1] += 0.4             # listings vanish on six houses
                lq[T_SUPPLY:, SUPPLY - 1] += math.log(0.1)
            for i in HERBS:                                  # a group, each good moving the same way
                lp[T_HERBS:, i - 1] -= 0.22
        for t in range(N_H):
            if t in GAP:
                continue
            ts = START + pd.Timedelta(hours=t, minutes=26)
            for j, i in enumerate(items):
                rows.append((h, ts, int(i), float(round(math.exp(lp[t, j]))), float(round(math.exp(lq[t, j])))))
    return pd.DataFrame(rows, columns=["house", "ts", "item", "min", "qty"])


TAGS = {i: {"herb"} for i in HERBS} | {i: {"other"} for i in range(1, 10)} | {i: {"misc"} for i in range(20, 31)}


@pytest.fixture(scope="module")
def result():
    return shocks.find(market(), HOUSES, tags=TAGS)


def at_row(t: int) -> pd.Timestamp:
    return START + pd.Timedelta(hours=t)


def eps_of(res, item):
    return [e for e in res["episodes"] if e["what"] == "item" and e["item"] == item]


def test_finds_a_common_shock_at_its_hour(result):
    e = eps_of(result, COMMON)
    assert len(e) == 1, e
    e = e[0]
    assert e["sign"] == 1 and e["agree"] >= 6
    assert abs((e["break_at"] - at_row(T_COMMON)).total_seconds()) <= 3600
    assert e["first_at"] <= at_row(T_COMMON + shocks.POST_H)      # visible within the post window
    assert e["held"] == pytest.approx(0.5, abs=0.1)
    assert e["kind"] == "price_only"


def test_house_specific_noise_and_drift_are_not_shocks(result):
    assert not eps_of(result, LOCAL)
    near_drift = [e for e in result["episodes"] if abs((e["break_at"] - at_row(T_DRIFT)).total_seconds()) <= 6 * 3600]
    assert not near_drift
    # nothing else alarms: only the injected goods (and the herbs' group)
    flagged = {e["item"] for e in result["episodes"] if e["what"] == "item"}
    assert flagged <= {COMMON, SUPPLY} | set(HERBS)


def test_supply_cut_is_told_from_a_price_move(result):
    e = eps_of(result, SUPPLY)
    assert len(e) == 1 and e[0]["kind"] == "supply_gone" and e[0]["sign"] == 1
    assert e[0]["qty_step"] < -math.log(2)
    assert "supply cut" in shocks.reading(e[0]["kind"], e[0]["sign"])


def test_a_group_moving_together_is_one_shock(result):
    sh = [s for s in result["shocks"] if abs((s["break_at"] - at_row(T_HERBS)).total_seconds()) <= 3 * 3600]
    assert len(sh) == 1, [(s["break_at"], s["items"]) for s in sh]
    s = sh[0]
    assert s["sign"] == -1 and len(set(s["items"]) & set(HERBS)) >= 8
    assert s["burst"] is not None or "herb" in s["tags"]
    tags = set(s["tags"]) | {t for t, *_ in s.get("enriched") or []}
    assert "herb" in tags


def test_an_alarm_uses_no_later_hour():
    p = market()
    full = shocks.grids(p, HOUSES)
    cut = shocks.grids(p[p["ts"] < at_row(T_COMMON + 3)], HOUSES)
    prm = shocks.Params()
    n = len(cut.hours)

    def zs(g):
        st = np.stack([shocks.drift_out(shocks.steps(g.price[h], prm)) for h in range(len(HOUSES))])
        S, agree, _ = shocks.cross(st, prm)
        return S, S / shocks.scale(S, prm)

    (S1, z1), (S2, z2) = zs(full), zs(cut)
    np.testing.assert_allclose(S1[:n], S2, equal_nan=True)
    np.testing.assert_allclose(z1[:n], z2, equal_nan=True)


def test_a_quiet_market_raises_nothing():
    res = shocks.find(market(seed=11, inject=False), HOUSES, tags=TAGS)
    assert res["episodes"] == [] and res["bursts"] == []


def test_the_gap_before_a_break_is_reported():
    p = market()
    p.loc[(p["ts"] >= at_row(T_COMMON - 5)) & (p["ts"] < at_row(T_COMMON)), "min"] = np.nan
    res = shocks.find(p.dropna(), HOUSES, tags=TAGS)
    e = eps_of(res, COMMON)[0]
    assert e["gap_before"] >= 4


def test_links_skip_common_reagents():
    recipes = [{"crafted_item": 100 + k, "reagents": [[1 if k < 2 else 2, 1], [999, 1]]} for k in range(10)]
    lk = shocks.links(recipes, max_uses=8)
    assert 999 not in lk and lk[1] == {100, 101} and lk[100] == {1}


def test_known_event_and_proposal_format(result):
    sh = next(s for s in result["shocks"] if COMMON in s["items"])
    ev = Event(id="x", name="x", type="market_rule", start=at_row(T_COMMON).to_pydatetime() + pd.Timedelta(hours=5))
    assert shocks.known_event(sh["break_at"], [ev]) is ev
    far = Event(id="y", name="y", type="market_rule", start=at_row(T_COMMON).to_pydatetime() + pd.Timedelta(hours=30))
    assert shocks.known_event(sh["break_at"], [far]) is None
    reset = Event(id="weekly-reset", name="reset", type="weekly_reset", recurring=True,
                  start=at_row(T_COMMON).to_pydatetime() + pd.Timedelta(hours=5))
    assert shocks.known_event(sh["break_at"], [reset]) is None
    ev = shocks.proposal(sh, lambda i: f"Good {i}")
    assert ev["type"] == "market_rule" and ev["confidence"] == "estimated" and ev["id"].startswith("shock-20261209")
    assert ev["start"].endswith(":00:00Z") and "Good 1" in ev["name"] and len(ev["notes"]) <= 500
    assert validate_op({"op": "calendar_add", "event": ev}) is None


class FakeStore:
    def __init__(self, panel):
        self.p = panel

    def read_json(self, rel, default=None):
        return {"items": list(range(1, 31))} if rel == "state/tracked.json" else default

    def load_hourly(self, house, days=21, items=None, end=None, columns=None):
        d = self.p[self.p["house"] == house]
        return d[d["ts"] <= pd.Timestamp(end)][["ts", "item", "qty", "min"]].reset_index(drop=True)


def ctx_for(tmp_path, events=()):
    from wowgold.calendar import Calendar

    meta = {i: {"name": f"Good {i}", "stackable": True, "class": "Trade Goods"} for i in range(1, 31)}
    uni = SimpleNamespace(tags_for=lambda i, m: TAGS.get(int(i), set()))
    return {"store": FakeStore(market()), "calendar": Calendar(list(events), []),
            "now": (START + pd.Timedelta(hours=N_H)).to_pydatetime(),
            "settings": SimpleNamespace(hourly_houses=HOUSES), "meta": meta, "universe": uni, "recipes": [],
            "paths": SimpleNamespace(research=tmp_path)}


def test_research_finding_proposes_calendar_entries_only_for_new_shocks(tmp_path):
    fs = shocks.find_market_shocks(ctx_for(tmp_path), lookback_days=14)
    assert fs and all(f["type"] == "market_shock" for f in fs)
    for f in fs:
        assert len(f["patch"]) == 1 and f["patch"][0]["op"] == "calendar_add"
        assert validate_op(f["patch"][0]) is None
        assert f["status"] == "pending" and f["evidence"]["goods"]
    herbs = [f for f in fs if f["patch"][0]["event"]["id"].startswith("shock-20261211")]
    assert herbs, [f["title"] for f in fs]
    # the calendar already has it: not proposed
    ev = Event(id="hotfix-x", name="x", type="market_rule", start=at_row(T_HERBS).to_pydatetime())
    fs2 = shocks.find_market_shocks(ctx_for(tmp_path, [ev]), lookback_days=14)
    assert not [f for f in fs2 if f["patch"][0]["event"]["id"].startswith("shock-20261211")]
    # asked once: an earlier update holding it (any status) stops a second proposal an hour apart
    import yaml

    old = dict(herbs[0]["patch"][0]["event"])
    old["id"] = shocks.shock_id(at_row(T_HERBS + 1))
    (tmp_path / "updates").mkdir()
    (tmp_path / "updates" / "20261215-0000.yaml").write_text(yaml.safe_dump(
        {"findings": [{"type": "market_shock", "status": "ignored", "patch": [{"op": "calendar_add", "event": old}]}]}),
        encoding="utf-8")
    fs3 = shocks.find_market_shocks(ctx_for(tmp_path), lookback_days=14)
    assert not [f for f in fs3 if f["patch"][0]["event"]["id"].startswith("shock-20261211")]


def test_recent_calls_only_watched_goods_in_the_last_day():
    store = FakeStore(market())
    now = (START + pd.Timedelta(hours=T_COMMON + 10)).to_pydatetime()
    out = shocks.recent(store, HOUSES, now, {COMMON: "raid kit", 25: "cloth"})
    assert [x["item"] for x in out] == [COMMON] and out[0]["why"] == "raid kit" and out[0]["change"] > 0.4
    later = (START + pd.Timedelta(hours=T_COMMON + 40)).to_pydatetime()
    assert shocks.recent(store, HOUSES, later, {COMMON: "raid kit"}) == []
    assert shocks.recent(store, HOUSES[:4], now, {COMMON: "raid kit"}) == []
    ev = Event(id="hotfix-x", name="x", type="market_rule", start=at_row(T_COMMON).to_pydatetime())
    assert shocks.recent(store, HOUSES, now, {COMMON: "raid kit"}, events=[ev]) == []   # on the calendar: no surprise


def test_coach_callout_names_the_goods():
    from wowgold import coach

    r = {"shocks": [{"item": 1, "name": "Dark Rune", "why": "raid kit", "change": -0.31, "agree": 7,
                     "at": datetime(2026, 12, 11, 23, tzinfo=timezone.utc), "kind": "price_only"}]}
    calls = coach.callouts(r)
    assert any("Dark Rune -31%" in c and "Market shock" in c for c in calls)
    assert not any("Market shock" in c for c in coach.callouts({"shocks": []}))


def test_a_good_whose_listings_leave_every_house_is_found():
    p = market(inject=False)
    gone = (p["item"] == 7) & (p["ts"] >= at_row(230))
    one_house = (p["item"] == 8) & (p["ts"] >= at_row(230)) & (p["house"] == 114)
    v = shocks.vanished(p[~gone & ~one_house], HOUSES)
    assert len(v) == 1 and [i for i, _ in v[0]["items"]] == [7] and v[0]["items"][0][1] == 7
    assert v[0]["at"] == at_row(230) and v[0]["last_seen"] == at_row(229)
    sh = shocks.vanish_shock(v[0])
    assert sh["kind"] == "supply_gone" and "every listing left every house" in shocks.evidence_text(sh, str)
    ev = shocks.proposal(sh, lambda i: f"Good {i}")
    assert validate_op({"op": "calendar_add", "event": ev}) is None
