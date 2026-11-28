"""Wager cards: the simulated odds, the merchant floor, War Chest stakes, decisions."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

import numpy as np
import pandas as pd

from wowgold import wagers as W

NOW = datetime(2026, 11, 28, 12, 0, tzinfo=timezone.utc)


def test_simulation_is_deterministic_and_sensible():
    path = np.full(8, 100.0)
    a = W.simulate("x", 100, 110, path, 0.05, 0.05)
    b = W.simulate("x", 100, 110, path, 0.05, 0.05)
    assert a == b
    far = W.simulate("x", 100, 150, path, 0.05, 0.05)
    assert far["p_hit"] < a["p_hit"]                         # a farther target hits less often
    rising = W.simulate("x", 100, 110, np.linspace(100, 130, 8), 0.05, 0.05)
    assert rising["p_hit"] > a["p_hit"] and rising["mean"] > a["mean"]


def test_the_merchant_floor_caps_the_downside():
    path = np.linspace(100, 40, 8)                            # a crash
    bare = W.simulate("y", 100, 130, path, 0.05, 0.05)
    floored = W.simulate("y", 100, 130, path, 0.05, 0.05, floor=90)
    assert floored["p10"] >= 90 - 100 - 1e-9 and floored["p10"] > bare["p10"]
    assert floored["p01"] >= -10 - 1e-9


def test_a_mixture_sits_between_its_futures():
    up, flat = np.linspace(100, 200, 15), np.full(15, 100.0)
    mix = W.simulate("z", 100, 150, [(up, 0.3), (flat, 0.7)], 0.03, 0.03)
    only_up = W.simulate("z", 100, 150, up, 0.03, 0.03)
    only_flat = W.simulate("z", 100, 150, flat, 0.03, 0.03)
    assert only_flat["p_hit"] < mix["p_hit"] < only_up["p_hit"]
    assert mix["p_hit_each"][0] > mix["p_hit_each"][1]


def test_price_model_follows_the_forecast_and_strips_events():
    fc = pd.DataFrame([
        {"item": 1, "label": "+1d", "h_days": 1.0, "median": 105, "p10": 90, "p90": 120, "effect": 0.0},
        {"item": 1, "label": "+7d", "h_days": 7.0, "median": 140, "p10": 100, "p90": 200, "effect": 0.25},
    ])
    path, rw, noise, flat = W.price_model(1, 100, fc, {}, NOW, 7)
    assert abs(path[0] - 100) < 1e-6 and abs(path[7] - 140) < 1 and 0 < rw <= 0.08 and noise > 0
    assert flat[7] < path[7] and abs(flat[7] - 140 * np.exp(-0.25)) < 2


def card(i, kind="swing", ev=50.0, entry=100, target=130, qty=500, p_hit=0.5):
    return {"id": f"{kind}:{i}:2026-11-28", "kind": kind, "item": i, "name": f"Item {i}", "entry": entry, "target": target,
            "by": "2026-12-05", "floor": 0, "max_qty": qty,
            "_unit": {"mean": ev, "p_hit": p_hit, "p_loss": 0.3, "p10": -20.0, "p01": -40.0, "p90": 60.0, "median_exit_day": 3,
                      "p_profit": 0.6, "p_double": 0.05, "p_half": 0.02}}


def test_stakes_follow_edge_and_track_record_within_the_caps():
    cards = [card(1, ev=30), card(2, ev=10), card(3, kind="wild-event", ev=60), card(4, ev=1)]
    records = {"swing": {"closed": 30, "hit_rate": 0.7, "avg_return_closed": 0.2}}   # wild-event: no record
    W.size_stakes(cards, available=50_000, max_per_bet=10_000, wild_cap=2_000, records=records)
    by = {c["item"]: c for c in cards}
    assert all(c["stake"] <= 10_000 for c in cards)
    assert by[1]["stake"] > by[2]["stake"] > 0                 # more edge, more stake
    assert by[3]["stake"] <= 2_000 and by[3]["source_weight"] == 0.5   # wild cap + tryout
    assert by[4]["stake"] == 0                                 # 1% edge: under the 5% bar
    assert by[1]["upside"] == int(round(by[1]["qty"] * (130 * 0.95 - 100)))
    assert by[1]["ev"] == by[1]["qty"] * 30 and by[1]["risk"] == "medium"


def test_decisions_follow_reissued_wagers():
    cards = [card(1), card(2)]
    decisions = [{"wager": "swing:1:2026-11-27", "action": "place", "at": (NOW - timedelta(hours=20)).isoformat()},
                 {"wager": "swing:2:2026-11-20", "action": "skip", "at": (NOW - timedelta(days=8)).isoformat()}]
    placed = W.apply_decisions(cards, decisions, NOW)
    assert [c["item"] for c in placed] == [1] and cards[0]["decision"] == "placed"
    assert "decision" not in cards[1]                          # too old to count


def test_source_weight_shrinks_small_records():
    lucky = W.source_weight({"closed": 2, "hit_rate": 1.0, "avg_return_closed": 0.5})[0]
    proven = W.source_weight({"closed": 60, "hit_rate": 0.7, "avg_return_closed": 0.5})[0]
    losing = W.source_weight({"closed": 60, "hit_rate": 0.2, "avg_return_closed": -0.3})[0]
    assert losing < 1 < lucky < proven and losing >= 0.25


def test_milestones_and_trust_are_granular():
    path = np.linspace(100, 120, 31)
    u = W.simulate("m", 100, 300, path, 0.06, 0.05)
    assert 0 < u["p_double"] < u["p_profit"] < 1 and 0 <= u["p_half"] < 0.2 and u["p_hit"] < u["p_double"]
    deep = {"data_quality": "good", "hours": 240, "sold_day_lo": 400.0}
    thin = {"data_quality": "thin", "hours": 6, "sold_day_lo": 2.0}
    rec = {"closed": 25, "avg_return_closed": 0.15}
    t_deep, why = W.trust({"kind": "swing"}, deep, rec, None)
    t_thin, _ = W.trust({"kind": "swing"}, thin, None, None)
    t_event, why_e = W.trust({"kind": "event"}, deep, None, 0.35)
    assert 0 <= t_thin < t_event < t_deep <= 100
    assert any("training dummy" in w for w in why) and any("believed 35%" in w for w in why_e)


def test_a_hired_gladiator_brings_its_own_weight():
    strong, weak = card(1, kind="arena", ev=20), card(2, kind="arena", ev=20)
    strong["weight_hint"], strong["record_hint"] = 2.5, "steadiness 3.10 vs the murlocs' 0.40 since you hired it"
    weak["weight_hint"] = 0.5
    W.size_stakes([strong, weak], available=6_000, max_per_bet=10_000, wild_cap=2_000, records={})
    assert strong["stake"] > weak["stake"] > 0 and strong["source_weight"] == 2.5 and "since you hired" in strong["source_record"]


def test_scout_wagers_come_and_go_only_through_research_decisions(tmp_path):
    from wowgold.research import _apply_op

    repo = tmp_path
    (repo / "config").mkdir()
    w = {"id": "veil-eggs", "item": "Small Egg", "buy_below_gold": 0.01, "target_gold": 0.03, "expected_gold": 0.025,
         "peak": "2026-12-18", "by": "2026-12-22", "confidence": "medium", "max_qty": 40,
         "why": "Winter Veil cooking quests lift eggs every year.", "sources": ["https://example.org/a"]}
    _apply_op(repo, {"op": "scout_add", "wager": w})
    path = repo / "config" / "scout_wagers.yaml"
    text = path.read_text()
    assert "Scout wagers" in text and "veil-eggs" in text and "status: open" in text
    view = pd.DataFrame({"min": [80.0], "name": ["Small Egg"]}, index=[6889])
    cards = W.scout_bets(path, view, {"small egg": 6889}, NOW)
    assert len(cards) == 1 and cards[0]["id"] == "scout:veil-eggs" and cards[0]["target"] == 300
    assert cards[0]["thesis"]["confidence"] == W.CONFIDENCE["medium"]
    _apply_op(repo, {"op": "scout_add", "wager": {**w, "target_gold": 0.04}})     # re-stated, not duplicated
    assert path.read_text().count("veil-eggs") == 1
    _apply_op(repo, {"op": "scout_set", "id": "veil-eggs", "field": "status", "value": "retired"})
    assert W.scout_bets(path, view, {"small egg": 6889}, NOW) == []
    path.write_text(path.read_text().replace("status: retired", "status: off"))   # YAML's bare `off` is false
    assert W.scout_bets(path, view, {"small egg": 6889}, NOW) == []


def test_odds_are_graded_one_vote_per_idea_and_week():
    rows, odds = [], []
    rng = np.random.default_rng(3)
    for i in range(30):                      # 30 ideas called 70%; about 70% hit
        hit = rng.random() < 0.7
        for d in range(3):                   # each re-issued on three days of the same week: still one vote
            cid = f"swing:{1000 + i}:2026-11-{23 + d:02d}"
            rows.append({"id": cid, "kind": "swing", "item": 1000 + i, "opened": f"2026-11-{23 + d:02d}T12:00:00+00:00",
                         "status": "hit" if hit else "expired"})
            odds.append({"id": cid, "p_hit": 0.7})
    out = W.odds_check(pd.DataFrame(rows), odds)
    assert out["graded"] == 30 and out["trades"] == 90
    assert out["verdict"] == "honest so far" and abs(out["said"] - 0.7) < 1e-9
    assert out["bins"][0]["from"] == 0.6 and out["bins"][0]["n"] == 30
    assert out["brier"] < 0.3
    too_soon = W.odds_check(pd.DataFrame(rows[:9]), odds)
    assert too_soon["verdict"] == "too early" and too_soon["graded"] == 3
    assert W.log_key("scout:veil-eggs", "2026-11-28") == "scout:veil-eggs:2026-11-28"
    assert W.log_key("swing:12:2026-11-28", "2026-11-29") == "swing:12:2026-11-28"


def test_a_buy_under_the_market_only_counts_when_the_price_comes_down():
    path = np.full(8, 100.0)
    now = W.simulate("fill-now", 100.0, 130.0, path, 0.05, 0.05)
    low = W.simulate("fill-low", 60.0, 130.0, path, 0.05, 0.05)
    assert now["p_fill"] == 1.0
    assert low["p_fill"] < 0.2                         # 40% under a flat market: it rarely comes down that far
    assert low["p_hit"] <= low["p_fill"] and low["p_profit"] <= low["p_fill"]
    assert abs(low["mean"]) < abs(now["mean"]) + 1     # a week that never fills makes and loses nothing
    cheap_listing = W.simulate("fill-ratio", 90.0, 130.0, path, 0.05, 0.05, fill_ratio=0.88)
    assert cheap_listing["p_fill"] == 1.0              # today's lowest (88) is already under 90
