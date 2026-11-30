"""Reagent watch: recipe graph, crafting costs, the lead-lag study, today's watch and the forecast term."""

from __future__ import annotations

import math
from datetime import datetime, timedelta, timezone

import numpy as np
import pandas as pd

from wowgold import costpush as CP

NOW = datetime(2026, 12, 20, 12, 0, tzinfo=timezone.utc)
HERB, VIAL, ORE, BAR, FLASK, ARMOR = 100, 101, 102, 103, 200, 201
RECIPES = [
    {"id": 1, "name": "Flask", "crafted_item": FLASK, "crafted_qty": 1, "profession": "Alchemy", "skill": 300,
     "reagents": [[HERB, 3], [VIAL, 1]]},
    {"id": 2, "name": "Bar", "crafted_item": BAR, "crafted_qty": 1, "profession": "Mining", "reagents": [[ORE, 2]]},
    {"id": 3, "name": "Armor", "crafted_item": ARMOR, "crafted_qty": 1, "profession": "Blacksmithing",
     "reagents": [[BAR, 4]]},
]


def rows(prices: dict[int, list[float]], start: str = "2026-11-28", api: bool = True, qty: float = 500.0) -> pd.DataFrame:
    out = []
    d0 = datetime.fromisoformat(start)
    for item, ps in prices.items():
        for k, p in enumerate(ps):
            if p is None or (isinstance(p, float) and math.isnan(p)):
                continue
            out.append({"day": (d0 + timedelta(days=k)).strftime("%Y-%m-%d"), "item": item, "mkt_avg": float(p),
                        "min_low": float(p) * 0.95, "qty_avg": qty, "n_avg": 40.0 if api else np.nan, "sold_lo": 5})
    return pd.DataFrame(out)


def test_the_graph_runs_both_ways_and_vendor_and_crafted_reagents_are_priced():
    g = CP.build_graph(RECIPES)
    assert [r.name for r in g.by_product[FLASK]] == ["Flask"] and (FLASK, 3.0) in g.users[HERB]
    days = 6
    d = rows({HERB: [100.0] * days, ORE: [50.0] * days, FLASK: [500.0] * days, ARMOR: [700.0] * days})
    P = CP.panels(d)
    C = CP.costs(P, g, vendor={VIAL: 25})
    i = C.products.index(FLASK)
    assert abs(math.exp(C.logc[i, -1]) - (3 * 100 + 25)) < 1e-6          # vendor vial at its fixed price
    a = C.products.index(ARMOR)
    assert abs(math.exp(C.logc[a, -1]) - 4 * (2 * 50)) < 1e-6           # bar has no price: crafted from ore
    shares = dict((r, s) for r, _, s in C.shares[FLASK])
    assert abs(shares[HERB] - 300 / 325) < 1e-6


def _market(n: int = 60, days: int = 40, lag_effect: bool = True, seed: int = 1) -> tuple[pd.DataFrame, list[dict]]:
    """n flasks, each with its own herb. With `lag_effect`, a flask follows its herb's cost two days later."""
    rng = np.random.default_rng(seed)
    prices, recipes = {}, []
    for j in range(n):
        herb, flask = 1000 + j, 5000 + j
        lh = np.cumsum(rng.normal(0, 0.06, days)) + math.log(100)
        own = np.cumsum(rng.normal(0, 0.06, days))
        if lag_effect:
            cost = lh + math.log(3)
            lf = np.concatenate([[cost[0]] * 2, cost[:-2]]) + math.log(1.3) + rng.normal(0, 0.01, days)
        else:
            lf = own + math.log(400)
        prices[herb] = list(np.exp(lh) + rng.normal(0, 0.5, days))
        prices[flask] = list(np.exp(lf))
        recipes.append({"id": 10 + j, "name": f"Flask {j}", "crafted_item": flask, "crafted_qty": 1,
                        "profession": "Alchemy", "reagents": [[herb, 3]]})
    return rows(prices, start="2026-11-01"), recipes


def test_the_study_finds_a_real_lead_and_not_a_fake_one():
    d, recipes = _market(lag_effect=True)
    P = CP.panels(d)
    C = CP.costs(P, CP.build_graph(recipes), {})
    st = CP.study(P, C)
    fe = st["push"][3]["fe"]
    assert fe["coef"]["x"] > 0.2 and fe["ci90"]["x"][0] > 0
    assert st["verdict"] in ("proven", "promising")
    d0, recipes0 = _market(lag_effect=False, seed=2)
    P0 = CP.panels(d0)
    st0 = CP.study(P0, CP.costs(P0, CP.build_graph(recipes0), {}))
    assert st0["verdict"] == "not supported" or st0["push"][7]["fe"]["ci90"]["x"][0] <= 0.2


def test_todays_watch_lists_lagging_items_and_your_mats():
    days = 8
    flat = [500.0] * days
    herb_up = [100.0] * 4 + [112.0, 125.0, 130.0, 133.0]                # +33% over 3 days, and up yesterday too
    d = rows({HERB: herb_up, FLASK: flat, ORE: [50.0] * days, ARMOR: [400.0] * 4 + [430.0, 470.0, 520.0, 560.0]})
    meta = {HERB: {"name": "Peacebloom", "class_id": 7, "subclass_id": 9}, FLASK: {"name": "Flask of Tests"},
            ORE: {"name": "Iron Ore", "class_id": 7, "subclass_id": 7}, ARMOR: {"name": "Iron Armor"},
            BAR: {"name": "Iron Bar"}}
    P = CP.panels(d)
    C = CP.costs(P, CP.build_graph(RECIPES), {VIAL: 25})
    w = CP.watch(P, C, meta, {"verdict": "not supported"}, owner={"Herbalism", "Mining"})
    names = [r["name"] for r in w["watch"]]
    assert names == ["Flask of Tests"] and w["watch"][0]["expected"] is None        # a hint, not a number
    assert "Peacebloom" in w["watch"][0]["why"] and "up 17% in 3 days" in w["watch"][0]["why"]
    # mixing scans and API in the window is never a move
    mixed = pd.concat([rows({HERB: herb_up[:5], FLASK: flat[:5]}, api=False),
                       rows({HERB: herb_up[5:], FLASK: flat[5:]}, start="2026-12-03")])
    Pm = CP.panels(mixed, clean=False)
    assert CP.watch(Pm, CP.costs(Pm, CP.build_graph(RECIPES), {VIAL: 25}), meta, None, set())["watch"] == []


def test_your_mats_follow_a_spiking_product():
    days = 8
    flask_up = [500.0] * 4 + [560.0, 620.0, 680.0, 700.0]               # +40% in 3 days, up yesterday too
    d = rows({HERB: [100.0] * days, FLASK: flask_up})
    meta = {HERB: {"name": "Peacebloom", "class_id": 7, "subclass_id": 9}, FLASK: {"name": "Flask of Tests"}}
    P = CP.panels(d)
    C = CP.costs(P, CP.build_graph(RECIPES), {VIAL: 25})
    w = CP.watch(P, C, meta, None, owner={"Herbalism"}, vendor={VIAL: 25})
    assert [m["name"] for m in w["your_mats"]] == ["Peacebloom"] and "Flask of Tests is up" in w["your_mats"][0]["why"]
    assert CP.watch(P, C, meta, None, owner={"Skinning"})["your_mats"] == []          # not a herbalist: not yours


def test_the_forecast_term_is_off_unless_given_and_moves_the_median_when_given():
    from wowgold.calendar import Calendar
    from wowgold.forecast import Priors, forecast_items

    view = pd.DataFrame({"mkt": [500.0], "min": [490.0], "tags": [[]], "vol_daily": [0.05], "hours": [200.0],
                         "data_quality": ["good"]}, index=[FLASK])
    cal, pri = Calendar([], []), Priors({})
    s0, p0 = forecast_items(view, pd.DataFrame(columns=["ts", "item", "mkt"]), cal, pri, NOW, NOW - timedelta(days=40))
    s1, p1 = forecast_items(view, pd.DataFrame(columns=["ts", "item", "mkt"]), cal, pri, NOW, NOW - timedelta(days=40),
                            catch_up={FLASK: (math.log(1.2), 7.0)})
    m0 = p0[p0["label"] == "+7d"]["median"].iloc[0]
    m1 = p1[p1["label"] == "+7d"]["median"].iloc[0]
    assert abs(m1 / m0 - 1.2) < 0.01
    assert CP.forecast_catch_up([{"item": FLASK, "expected": None}]) == {}             # unproven hints add nothing


def test_a_recurring_event_with_a_prior_reaches_the_forecast_when_the_owner_switches_it_on():
    """The Darkmoon Faire is a recurring calendar entry, and the forecast skipped every recurring event: the hand-ins'
    accepted profile (+73% on day two, measured on November's Faire) never moved a forecast. The switch is his
    (settings: forecast.recurring_events, set by a research finding); off, nothing changes."""
    from wowgold.calendar import Calendar
    from wowgold.forecast import Priors, forecast_items

    view = pd.DataFrame({"mkt": [830.0, 100.0], "min": [825.0, 99.0], "tags": [["dmf_turnin"], ["farm_herb"]],
                         "vol_daily": [0.05, 0.05], "hours": [200.0, 200.0], "data_quality": ["good", "good"]}, index=[5117, HERB])
    cal = Calendar([], [{"id": "weekly-reset", "type": "weekly_reset", "weekday": "tuesday"},
                        {"id": "darkmoon-faire", "type": "darkmoon_faire", "rule": "monday_after_first_saturday", "days": 7}])
    pri = Priors({"event_types": {"darkmoon_faire": {"tags": {"dmf_turnin": {
        "runup": 0.55, "lead_days": 0, "peak_days": 2, "persist": 0.0, "decay_days": 5, "sd": 0.3, "confidence": 0.35}}}}})
    now = datetime(2026, 11, 30, 15, tzinfo=timezone.utc)
    _, off = forecast_items(view, pd.DataFrame(columns=["ts", "item", "mkt"]), cal, pri, now, now - timedelta(days=26))
    assert (off["effect"] == 0).all() and not off["label"].str.startswith("darkmoon").any()        # off by default
    _, pts = forecast_items(view, pd.DataFrame(columns=["ts", "item", "mkt"]), cal, pri, now, now - timedelta(days=26),
                            recurring=True)
    peak = pts[(pts["item"] == 5117) & (pts["label"] == "darkmoon-faire-2026-12+2d")]
    assert len(peak) == 1 and abs(peak["effect"].iloc[0] - 0.55) < 1e-9 and peak["drivers"].iloc[0] == "darkmoon-faire-2026-12:dmf_turnin"
    assert pd.Timestamp(peak["target"].iloc[0]) == pd.Timestamp("2026-12-09T10:00Z")
    assert (pts[pts["item"] == HERB]["effect"] == 0).all()                       # no hand-in tag: untouched
    assert not pts["label"].str.startswith("weekly-reset").any()                  # no prior for the reset: it stays out
    # one Faire ahead: January's would be the same lift plus a month of drift, and every card would point at it
    assert not pts["label"].str.startswith("darkmoon-faire-2027").any()
    summ, _ = forecast_items(view, pd.DataFrame(columns=["ts", "item", "mkt"]), cal, pri, now, now - timedelta(days=26),
                             recurring=True)
    assert summ.loc[5117, "best_label"] == "darkmoon-faire-2026-12+2d"
    during = datetime(2026, 12, 10, 15, tzinfo=timezone.utc)                       # the Faire is running: still this one
    _, p2 = forecast_items(view, pd.DataFrame(columns=["ts", "item", "mkt"]), cal, pri, during, during - timedelta(days=36),
                           recurring=True)
    assert not p2["label"].str.startswith("darkmoon-faire-2027").any() and (p2[p2["item"] == 5117]["effect"] > 0).any()


def test_the_research_finding_proposes_only_on_proven_evidence():
    from wowgold.research_costpush import find_cost_push

    class S(dict):
        def get(self, k, default=None):
            return dict.get(self, k, default)

    class Store:
        def read_json(self, rel, default=None):
            return {}

    d, recipes = _market(lag_effect=True)
    out = find_cost_push({"daily": d, "recipes": recipes, "store": Store(), "settings": S(), "meta": {}})
    if out:   # proven on this synthetic market: one proposal to switch it on, with the evidence
        assert out[0]["patch"][0]["path"] == "forecast.cost_push" and out[0]["patch"][0]["value"]["enabled"] is True
    d0, r0 = _market(lag_effect=False, seed=2)
    assert find_cost_push({"daily": d0, "recipes": r0, "store": Store(), "settings": S(), "meta": {}}) == []
