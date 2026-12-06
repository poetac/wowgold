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


def card(i, kind="swing", ev=50.0, entry=100, target=130, qty=500, p_hit=0.5, var=10_000.0, events=None):
    return {"id": f"{kind}:{i}:2026-11-28", "kind": kind, "item": i, "name": f"Item {i}", "entry": entry, "target": target,
            "by": "2026-12-05", "floor": 0, "max_qty": qty, "events": events or [],
            "_unit": {"mean": ev, "var": var, "p_fill": 1.0, "p_hit": p_hit, "p_loss": 0.3, "p10": -20.0, "p01": -40.0,
                      "p90": 60.0, "median_exit_day": 3, "p_profit": 0.6, "p_double": 0.05, "p_half": 0.02}}


PROVEN = {"votes": 30, "vote_mean": 0.2, "vote_sd": 0.3, "hit_rate": 0.7}


def test_stakes_follow_edge_and_track_record_within_the_caps():
    cards = [card(1, ev=30), card(2, ev=10), card(3, kind="wild-event", ev=60), card(4, ev=1)]
    records = {"swing": PROVEN}   # wild-event: no record
    W.size_stakes(cards, available=50_000, max_per_bet=10_000, wild_cap=2_000, records=records, min_ev=0)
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


def test_source_weight_needs_independent_votes_and_a_confident_edge():
    lucky = W.source_weight({"votes": 2, "hit_rate": 1.0, "vote_mean": 0.5, "vote_sd": 0.1})[0]
    unproven = W.source_weight({"votes": 12, "hit_rate": 0.5, "vote_mean": 0.05, "vote_sd": 0.4})[0]
    proven = W.source_weight({"votes": 60, "hit_rate": 0.7, "vote_mean": 0.5, "vote_sd": 0.4})[0]
    losing = W.source_weight({"votes": 60, "hit_rate": 0.2, "vote_mean": -0.3, "vote_sd": 0.4})[0]
    assert lucky == 0.5                     # two lucky trades are still a tryout
    assert losing < lucky < unproven < 1 < proven <= 2.0


def test_milestones_and_trust_are_granular():
    path = np.linspace(100, 120, 31)
    u = W.simulate("m", 100, 300, path, 0.06, 0.05)
    assert 0 < u["p_double"] < u["p_profit"] < 1 and 0 <= u["p_half"] < 0.2 and u["p_hit"] < u["p_double"]
    deep = {"data_quality": "good", "hours": 240, "sold_day_lo": 400.0}
    thin = {"data_quality": "thin", "hours": 6, "sold_day_lo": 2.0}
    rec = {"votes": 25, "vote_mean": 0.15}
    t_deep, why = W.trust({"kind": "swing"}, deep, rec, None)
    t_thin, _ = W.trust({"kind": "swing"}, thin, None, None)
    t_event, why_e = W.trust({"kind": "event"}, deep, None, 0.35)
    assert 0 <= t_thin < t_event < t_deep <= 100
    assert any("training dummy" in w for w in why) and any("believed 35%" in w for w in why_e)


def test_a_hired_gladiator_brings_its_own_weight():
    strong, weak = card(1, kind="arena", ev=20), card(2, kind="arena", ev=20)
    strong["weight_hint"], strong["record_hint"] = 2.5, "steadiness 3.10 vs the murlocs' 0.40 since you hired it"
    weak["weight_hint"] = 0.5
    W.size_stakes([strong, weak], available=6_000, max_per_bet=10_000, wild_cap=2_000, records={}, min_ev=0)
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
    text = path.read_text(encoding="utf-8")
    assert "Scout wagers" in text and "veil-eggs" in text and "status: open" in text
    view = pd.DataFrame({"min": [80.0], "name": ["Small Egg"]}, index=[6889])
    cards = W.scout_bets(path, view, {"small egg": 6889}, NOW)
    assert len(cards) == 1 and cards[0]["id"] == "scout:veil-eggs" and cards[0]["target"] == 300
    assert cards[0]["thesis"]["confidence"] == W.CONFIDENCE["medium"]
    _apply_op(repo, {"op": "scout_add", "wager": {**w, "target_gold": 0.04}})     # re-stated, not duplicated
    assert path.read_text(encoding="utf-8").count("veil-eggs") == 1
    _apply_op(repo, {"op": "scout_set", "id": "veil-eggs", "field": "status", "value": "retired"})
    assert W.scout_bets(path, view, {"small egg": 6889}, NOW) == []
    path.write_text(path.read_text(encoding="utf-8").replace("status: retired", "status: off"), encoding="utf-8")   # YAML's bare `off` is false
    assert W.scout_bets(path, view, {"small egg": 6889}, NOW) == []


def test_odds_are_graded_one_vote_per_idea_and_week():
    rows, odds = [], []
    rng = np.random.default_rng(3)
    for i in range(30):                      # 30 ideas called 70%; about 70% hit
        hit = rng.random() < 0.7
        for d in range(3):                   # each re-issued on three days of the same week: still one vote
            cid = f"swing:{1000 + i}:2026-11-{23 + d:02d}"
            rows.append({"id": cid, "kind": "swing", "item": 1000 + i, "opened": f"2026-11-{23 + d:02d}T12:00:00+00:00",
                         "status": "hit" if hit else "expired", "matured": True})      # all at their date
            odds.append({"id": cid, "p_hit": 0.7})
    out = W.odds_check(pd.DataFrame(rows), odds, min_votes=20, min_weeks=1)
    assert out["graded"] == 30 and out["trades"] == 90
    assert out["verdict"] == "honest so far" and abs(out["said"] - 0.7) < 1e-9
    assert W.odds_check(pd.DataFrame(rows), odds)["verdict"] == "too early"   # 30 votes in one week: not enough
    assert out["bins"][0]["from"] == 0.6 and out["bins"][0]["n"] == 30
    assert out["brier"] < 0.3
    too_soon = W.odds_check(pd.DataFrame(rows[:9]), odds, min_votes=20, min_weeks=1)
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



def test_one_event_cannot_take_the_whole_chest_and_small_stakes_are_dropped():
    cards = [card(i, ev=60, var=900.0, events=["raids-dec9"]) for i in range(1, 5)] + [card(9, ev=60, var=900.0)]
    records = {"swing": PROVEN}
    W.size_stakes(cards, available=50_000, max_per_bet=10_000, wild_cap=12_500, records=records, min_ev=0, event_cap=20_000)
    raid = sum(c["stake"] for c in cards if c["events"])
    assert raid <= 20_000 + 400 and cards[-1]["stake"] > cards[0]["stake"]
    tiny = [card(1, ev=6, var=900.0)]
    W.size_stakes(tiny, available=50_000, max_per_bet=10_000, wild_cap=2_000, records=records, min_ev=2_000)
    assert tiny[0]["qty"] == 0 and tiny[0]["small"] is True


def view_row(**kw):
    base = {"min": 100.0, "mkt": 105.0, "min_b50": 100.0, "qty": 5_000.0, "d5": 400.0, "sold_day_lo": 300.0,
            "data_quality": "good", "hours": 200.0, "vol_daily": 0.06, "name": "Thing"}
    base.update(kw)
    return pd.DataFrame([base], index=[7])


def test_wagers_live_in_lowest_listings_not_the_typical_price():
    from wowgold.betting import is_snipe, sell_anchor

    # Thorium Shells, Nov 28: 172 units at 35c sell; a wall of 24,000 at 99c doesn't (typical price 90c)
    wall = view_row(min=35.0, mkt=90.0, min_b50=35.0, d5=172.0)
    assert sell_anchor(wall.iloc[0]) == 35.0
    bet = {"id": "event:7:2026-11-28", "kind": "event", "item": 7, "entry_max": 36, "qty": 200, "target": 117,
           "target_date": (NOW + timedelta(days=10)).isoformat()}
    c = W.card_from_bet(bet, wall, None, {}, NOW, {})
    assert c["anchor"] == 35 and not c["snipe"]
    assert c["_unit"]["p_hit"] < 0.05 and c["_unit"]["p_double"] < 0.05     # not "100% doubles"
    # Runecloth: one stray 1s listing among 5s ones is a snipe, not a wager
    stray = view_row(min=100.0, mkt=507.0, min_b50=495.0, d5=1.0)
    a = sell_anchor(stray.iloc[0])
    assert 490 <= a <= 510 and is_snipe(stray.iloc[0], a, 300.0)
    s = W.card_from_bet({**bet, "entry_max": 102, "target": 615}, stray, None, {}, NOW, {})
    assert s["snipe"]


def test_odds_check_counts_never_filled_wagers_as_misses_and_tests_honestly():
    rows, odds = [], []
    rng = np.random.default_rng(5)
    for i in range(60):
        week = 46 + i % 4
        day = f"2026-11-{9 + 7 * (i % 4):02d}"
        cid = f"swing:{2000 + i}:{day}"
        filled = rng.random() < 0.5
        hit = filled and rng.random() < 0.6                      # P(hit) = 0.5 x 0.6 = 0.30, exactly as claimed
        rows.append({"id": cid, "kind": "swing", "item": 2000 + i, "opened": f"{day}T12:00:00+00:00",
                     "status": "hit" if hit else ("expired" if filled else "unfilled"), "matured": True})
        odds.append({"id": cid, "p_hit": 0.30, "p_fill": 0.5})
        assert week
    out = W.odds_check(pd.DataFrame(rows), odds)
    assert out["graded"] == 60 and out["weeks"] == 4
    assert out["verdict"] == "honest so far" and abs(out["z"]) < 2
    assert out["once_bought"]["said"] == 0.6


def test_the_war_chest_waits_for_riding_but_cards_are_still_simulated():
    from wowgold.plan import capital_state

    class S(dict):
        def get(self, k, default=None):
            cur = self
            for part in k.split("."):
                if not isinstance(cur, dict) or part not in cur:
                    return default
                cur = cur[part]
            return cur

    s = S({"capital": {"reserve_goals": [{"id": "riding40", "name": "Riding", "gold": 90, "reserve": True, "done": False}],
                       "play_money": {"enabled": True, "budget_gold": 5, "paused_until": "riding40"}}})
    cap = capital_state(s, 140_000, 0)
    assert cap["play_money"]["available"] == 0 and cap["play_money"]["paused"]["until"] == "riding40"
    assert cap["reserve_goal"]["gold"] == 900_000
    s["capital"]["reserve_goals"][0]["done"] = True
    cap = capital_state(s, 140_000, 0)
    assert cap["play_money"]["available"] == 50_000 and cap["play_money"]["paused"] is None
    poor = capital_state(s, 30_000, 0)
    assert poor["play_money"]["available"] == 30_000          # never more than the gold you hold


def test_one_card_per_item_keeps_the_placed_or_researched_card():
    from wowgold.wagers import one_card_per_item

    cards = [{"id": "event:6889", "item": 6889, "kind": "event", "target": 551, "p_hit": 0.15, "by": "2026-12-17", "ev": 900},
             {"id": "swing:2447", "item": 2447, "kind": "swing", "target": 60, "p_hit": 0.5, "by": "2026-12-02", "ev": 100},
             {"id": "scout:egg", "item": 6889, "kind": "scout", "target": 450, "p_hit": 0.83, "by": "2026-12-23", "ev": 400}]
    shown = one_card_per_item(cards)
    assert [c["id"] for c in shown] == ["scout:egg", "swing:2447"] or [c["id"] for c in shown] == ["swing:2447", "scout:egg"]
    egg = next(c for c in shown if c["item"] == 6889)
    assert egg["id"] == "scout:egg" and egg["also"] == [{"kind": "event", "target": 551, "p_hit": 0.15, "by": "2026-12-17"}]
    placed = one_card_per_item([dict(cards[0], decision="placed"), cards[2]])
    assert [c["id"] for c in placed] == ["event:6889"]                     # the one he placed wins
    assert one_card_per_item([cards[1]]) == [cards[1]]                      # alone: untouched


def test_max_open_bets_caps_how_many_wagers_get_a_stake():
    from wowgold.wagers import size_stakes

    def card(i, mean):
        return {"id": f"c{i}", "kind": "swing", "entry": 100, "target": 150, "floor": 10,
                "_unit": {"mean": mean, "var": 400.0, "p10": -20, "p01": -40, "p_hit": 0.5, "p_loss": 0.3,
                          "median_exit_day": 3, "p_profit": 0.6, "p_double": 0.05, "p_half": 0.02, "p_fill": 1.0}}

    rec = {"swing": {"votes": 40, "vote_mean": 0.1, "vote_sd": 0.2}}
    cards = [card(i, 10.0 + i) for i in range(6)]
    size_stakes(cards, 50_000, 10_000, 12_500, rec, min_ev=0, max_open=2)
    staked = [c["id"] for c in cards if c["qty"] > 0]
    assert staked == ["c4", "c5"] or sorted(staked) == ["c4", "c5"]          # the two that buy the most expected gold
    cards = [card(i, 10.0 + i) for i in range(6)]
    size_stakes(cards, 50_000, 10_000, 12_500, rec, min_ev=0, max_open=0)     # already at the limit
    assert not any(c["qty"] for c in cards)


def test_a_simulated_buy_pays_the_listing_it_takes_not_its_limit():
    """Like the paper trades: a limit of 1s with the lowest listing at 80c on offer costs 80c, so its outcomes match
    a limit placed at 80c."""
    import numpy as np

    from wowgold.wagers import simulate

    path = np.array([80.0] * 11)
    high = simulate("t", 100.0, 120.0, path, 0.02, 0.05, n=4000)
    exact = simulate("t", 80.0, 120.0, path, 0.02, 0.05, n=4000)
    assert high["p_fill"] == exact["p_fill"] == 1.0
    assert abs(high["mean"] - exact["mean"]) < 1e-6 and abs(high["p_profit"] - exact["p_profit"]) < 1e-9


def test_a_holder_is_shown_the_chance_the_price_gets_there_not_a_new_buys():
    """Nov 28: his 80 Small Eggs were held for 4s 50c by Dec 23. The plan's "today's estimate" read 96% with the
    lowest listing at 2s, 55% at 2s 54c, 37% at 3s 14c and 12% at 3s 94c: the chance FELL as the price climbed toward
    the target. It was the scout card's own chance, "a new buy at 2s 40c or less fills and then hits", and a price
    above the entry rarely comes back down to it. Someone who holds the eggs asks the other question: does the price
    get to 4s 50c from here. That one rises with the price."""
    class S(dict):                                  # settings with nothing set: every default applies
        def get(self, k, default=None):
            return default

    by = (NOW + timedelta(days=24)).isoformat()
    bet = {"id": "scout:winter-veil-small-egg", "kind": "scout", "item": 7, "entry_max": 240, "qty": 30, "target": 450,
           "target_date": by, "thesis": {"expected": 600, "peak": (NOW + timedelta(days=18)).isoformat(), "confidence": 0.5}}
    cards = {}
    for low in (200, 254, 314, 394):
        view = view_row(min=float(low), mkt=float(low) * 1.05, min_b50=float(low), vol_daily=0.2)
        cards[low] = W.build([bet], view, None, {}, S(), NOW, {}, {}, {})[0]
    own = [cards[k]["p_hit"] for k in (200, 254, 314, 394)]
    reach = [cards[k]["p_reach"] for k in (200, 254, 314, 394)]
    assert cards[200]["p_fill"] == 1.0 and reach[0] == own[0]              # on offer today: one and the same chance
    assert own[1] < own[0] and own[3] < own[2] < 0.6 * own[0]              # the card's own chance falls as the price climbs
    assert all(b >= a - 0.02 for a, b in zip(reach, reach[1:])) and reach[3] > reach[0] - 0.02   # the holder's doesn't
    assert all(r >= o for r, o in zip(reach, own)) and reach[3] > 3 * own[3]
    assert "_reach" not in cards[394] and cards[394]["p_fill"] < 0.5
    # at or over the target it is there now
    there = W.build([bet], view_row(min=460.0, mkt=480.0, min_b50=460.0, vol_daily=0.2), None, {}, S(), NOW, {}, {}, {})[0]
    assert there["p_reach"] == 1.0
    # the simulation itself: holding skips the wait for a fill and pays today's lowest
    path = np.full(8, 100.0)
    wait = W.simulate("held", 60.0, 110.0, path, 0.05, 0.05)
    mine = W.simulate("held", 60.0, 110.0, path, 0.05, 0.05, held=True)
    assert wait["p_fill"] < 0.2 and mine["p_fill"] == 1.0 and mine["p_hit"] > wait["p_hit"] + 0.2
    # the folded card under another keeps its holder's chance, and the model-fitting backtest skips the extra run
    two = W.one_card_per_item([dict(cards[394], id="a", decision="placed"), dict(cards[314], id="b")])
    assert two[0]["also"][0]["p_reach"] == cards[314]["p_reach"]
    assert W.card_from_bet(bet, view_row(min=394.0, mkt=410.0, min_b50=394.0), None, {}, NOW, {}, holder=False)["_reach"] is None


def test_a_card_on_something_he_already_holds_takes_no_new_stake():
    """The War Chest's first day, rehearsed (Dec 6): one gold a wager is one gold an item. A card on an item he holds
    a wager on is today's estimate for it: it takes no stake, no max_open_bets slot and no share of the chest, so no
    screen tells him to buy it a second time (the game already said "yours"; `quests` and the brief said "buy")."""
    mine, fresh = card(1, ev=30), card(2, ev=30)
    mine["held"] = {"qty": 32, "cost": 8_736}
    W.size_stakes([mine, fresh], available=50_000, max_per_bet=10_000, wild_cap=12_500, records={"swing": PROVEN},
                  min_ev=0, max_open=1)
    assert mine["qty"] == 0 and mine["stake"] == 0 and mine["per"] == "unit"
    assert fresh["qty"] > 0 and fresh["stake"] <= 10_000         # the one free slot goes to the card he can still place


def test_long_shots_he_holds_count_against_the_wild_quarter():
    """At most a quarter of the chest in long shots (capital.play_money.max_wild_fraction): the long shots he already
    holds are part of that quarter. On Dec 6 he held 59s 68c of them and the cards could add a full 1g 25s."""
    def long_shots():
        return [card(i, kind="wild-cap", ev=110, var=1.0, entry=100, target=250) for i in (1, 2, 3, 4, 5, 6)]

    cards = long_shots()
    W.size_stakes(cards, available=50_000, max_per_bet=10_000, wild_cap=12_500, records={}, min_ev=0)
    assert 12_000 <= sum(c["stake"] for c in cards) <= 12_500    # six tryouts of 25s would be 1g 50s: the quarter binds
    cards = long_shots()
    W.size_stakes(cards, available=50_000, max_per_bet=10_000, wild_cap=12_500, records={}, min_ev=0, wild_open=5_968)
    assert 0 < sum(c["stake"] for c in cards) <= 12_500 - 5_968
    cards = long_shots()
    W.size_stakes(cards, available=50_000, max_per_bet=10_000, wild_cap=12_500, records={}, min_ev=0, wild_open=13_000)
    assert not any(c["qty"] for c in cards)                      # the quarter is already full


def test_the_war_chest_counts_only_the_cards_still_his_to_buy():
    """"Staked on today's cards" and the Used meter: a card he skipped is not staked, and a card he placed is counted
    once (it was in "wagers you hold" and in "staked" at once: 78% used where 48% was true, rehearsal of Dec 6)."""
    cards = [{"kind": "swing", "qty": 36, "stake": 9_828, "ev": 6_463, "decision": "placed"},
             {"kind": "swing", "qty": 1, "stake": 5_194, "ev": 3_162, "decision": "skipped"},
             {"kind": "wild-cap", "qty": 10, "stake": 2_040, "ev": 2_261},
             {"kind": "wild-cap", "qty": 0, "stake": 0, "ev": 990}]
    wc = W.war_chest(cards, {"play_money": {"budget": 50_000, "exposure": 10_136, "available": 39_864}}, {})
    assert wc["staked"] == 9_828 + 2_040 and wc["exposure"] == 10_136 and wc["available"] == 39_864
    by = {s["kind"]: s for s in wc["sources"]}
    assert by["swing"]["staked"] == 9_828 and by["swing"]["ev"] == 6_463 and by["swing"]["cards"] == 2
    assert by["wild-cap"]["staked"] == 2_040 and by["wild-cap"]["ev"] == 2_261


def test_the_chest_as_a_whole_leaves_out_a_card_he_skipped():
    """"All 4 staked wagers together: about +1g 29s expected" stood over three wagers and one he had skipped
    (rehearsal of Dec 6). The joint risk is of the cards still his to buy; a skip follows a re-issued card."""
    def cards():
        out = []
        for i, gain in ((1, 100.0), (2, 300.0), (3, 50.0)):
            out.append({"id": f"swing:{i}:2026-12-06", "kind": "swing", "item": i, "qty": 2,
                        "_profits": np.full(1000, gain, dtype=np.float32)})
        return out

    every = W.joint_risk(cards())
    assert every["cards"] == 3 and every["ev"] == 2 * (100 + 300 + 50)
    now = datetime(2026, 12, 6, 2, tzinfo=timezone.utc)
    said = [{"wager": "swing:2:2026-12-05", "action": "skip", "at": "2026-12-05T20:00:00+00:00"},
            {"wager": "swing:3:2026-12-05", "action": "place", "at": "2026-12-05T20:00:00+00:00"},
            {"wager": "swing:1:2026-11-20", "action": "skip", "at": "2026-11-20T20:00:00+00:00"}]     # too old to follow
    assert W.skipped_keys(said, now) == {"swing:2"}
    cs = cards()
    mine = W.joint_risk(cs, skip=W.skipped_keys(said, now))
    assert mine["cards"] == 2 and mine["ev"] == 2 * (100 + 50)
    assert not any("_profits" in c or "_p" in c for c in cs)        # nothing left on the cards that a file can't hold
