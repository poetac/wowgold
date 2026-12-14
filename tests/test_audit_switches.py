"""The arena audit's proposals (research/studies/2026-12-15-arena-audit.md, Dec 14), each one settings switch away.

P1 capital.link: placed_only        only a card he placed is a play-money wager; repeated buys on it are one wager
P2 capital.play_money.guards        the Dec 11 reset's terms as stake rules (no thin goods, spikes, above craft cost)
P3 capital.play_money.show_limit    each purchase carries its card's limit; "N% over the card's limit"
P4 capital.play_money.scoreboard    realized profit per wager and week, beside doing nothing

Every switch is absent by default and then changes nothing: the defaults are today's behaviour."""

from __future__ import annotations

import json
import math
from datetime import datetime, timezone

import pandas as pd

from wowgold import ledger, pipeline
from wowgold import plan as P
from wowgold import wagers as W
from wowgold.config import Settings
from wowgold.money import fmt
from wowgold.store import Store

NOW = datetime(2026, 12, 14, 12, 0, tzinfo=timezone.utc)
T_EGGS = 1795848314                  # Nov 28, 06:45:14 UTC
T_FEATHER_1 = 1797187200             # Dec 13, 18:40 UTC
T_FEATHER_2 = T_FEATHER_1 + 3 * 3600
EVENTS = [
    {"c": "Main", "e": "buy", "item": 6889, "key": "b-eggs", "qty": 80, "t": T_EGGS, "total": 14846, "unit": 185},
    {"c": "Main", "e": "buy", "item": 4589, "key": "b-f1", "qty": 10, "t": T_FEATHER_1, "total": 16119, "unit": 1612},
    {"c": "Main", "e": "buy", "item": 4589, "key": "b-f2", "qty": 10, "t": T_FEATHER_2, "total": 20870, "unit": 2087},
]


def _iso(t: int) -> str:
    return datetime.fromtimestamp(t, tz=timezone.utc).isoformat()


AUTOBETS = [
    {"event_key": "b-eggs", "item": 6889, "name": "Small Egg", "qty": 80, "entry": 185, "cost": 14846, "target": 450,
     "target_date": "2026-12-23T15:00:00+00:00", "suggestion": "scout:winter-veil-eggs", "kind": "scout",
     "opened": _iso(T_EGGS)},
    {"event_key": "b-f1", "item": 4589, "name": "Long Elegant Feather", "qty": 10, "entry": 1612, "cost": 16119,
     "target": 2144, "target_date": "2026-12-17T00:00:00+00:00", "suggestion": "swing:4589:2026-12-10", "kind": "swing",
     "opened": _iso(T_FEATHER_1)},
    {"event_key": "b-f2", "item": 4589, "name": "Long Elegant Feather", "qty": 10, "entry": 2087, "cost": 20870,
     "target": 2144, "target_date": "2026-12-17T00:00:00+00:00", "suggestion": "swing:4589:2026-12-10", "kind": "swing",
     "opened": _iso(T_FEATHER_2)},
]
# he placed the egg card (the addon's Place), never a feather card
PLACED_EGGS = {"wager": "event:6889:2026-11-28", "action": "place", "at": "2026-11-28T06:45:40+00:00",
               "source": "addon", "uid": "u1", "terms": {"entry": 194, "target": 1066, "by": "2026-12-22"}}
INV = {"chars": {"Main": {"name": "Main", "bags": {"items": {"6889": 80, "4589": 20}}}}}
PAPER = [{"id": "swing:4589:2026-12-10", "kind": "swing", "item": 4589, "entry": 1427, "target": 2144},
         {"id": "scout:winter-veil-eggs", "kind": "scout", "item": 6889, "entry_max": 190, "target": 450}]


def _store(tmp_path) -> Store:
    store = Store(tmp_path / "data", tmp_path / "cache")
    store.append_jsonl("ledger/events/2026-11.jsonl", [e for e in EVENTS if e["t"] < 1796000000])
    store.append_jsonl("ledger/events/2026-12.jsonl", [e for e in EVENTS if e["t"] >= 1796000000])
    store.append_jsonl("ledger/autobets.jsonl", AUTOBETS)
    store.append_jsonl("learn/paper/2026-12.jsonl", PAPER)
    return store


def _load(store, decisions=(PLACED_EGGS,), **kw):
    ev = ledger.load_events(store)
    return ledger.open_auto_bets(ledger.load_autobets(store, ev, list(decisions), {}, None, **kw), INV), ev


# ------------------------------------------------------------------------------------------------------------- P1
def test_link_mode_defaults_to_the_72_hour_window():
    assert ledger.link_mode(Settings({})) == "window"
    assert ledger.link_mode(Settings({"capital": {"link": "placed_only"}})) == "placed_only"
    assert ledger.link_mode(Settings({"capital": {"link": "every purchase"}})) == "window"     # a slip is no switch


def test_the_window_default_is_todays_book(tmp_path):
    store = _store(tmp_path)
    ev = ledger.load_events(store)
    before = ledger.load_autobets(store, ev, [PLACED_EGGS], {}, None)
    assert ledger.load_autobets(store, ev, [PLACED_EGGS], {}, None, link="window", max_per_bet=10_000) == before
    assert [b["event_key"] for b in before] == ["b-eggs", "b-f1", "b-f2"]
    assert not any(k in b for b in before for k in ("wager_id", "wager_cost", "over_cap", "card_limit"))


def test_placed_only_keeps_the_cards_he_placed_and_the_rest_are_plain_purchases(tmp_path):
    store = _store(tmp_path)
    bets, ev = _load(store, link="placed_only", max_per_bet=10_000)
    assert [b["item"] for b in bets] == [6889]                    # the eggs: he clicked Place
    assert ledger.exposure(bets) == 14846                          # the feathers no longer fill the chest
    # the feathers are what he bought, shown with what he paid; the plan never sells them below it
    bought = ledger.recent_purchases(ev, bets, NOW)
    assert bought[4589]["qty"] == 20 and bought[4589]["cost"] == 16119 + 20870
    assert 6889 not in ledger.recent_purchases(ev, bets, datetime(2026, 11, 29, tzinfo=timezone.utc))
    # the window links both feather buys to the swing card
    win, _ = _load(store)
    assert ledger.exposure(win) == 14846 + 16119 + 20870 and 4589 not in ledger.recent_purchases(ev, win, NOW)


def test_repeated_buys_on_one_placed_card_are_one_wager_against_the_cap(tmp_path):
    store = _store(tmp_path)
    placed_feather = {"wager": "swing:4589:2026-12-13", "action": "place", "at": _iso(T_FEATHER_1 + 10),
                      "source": "discord", "uid": "d1"}
    bets, ev = _load(store, decisions=[PLACED_EGGS, placed_feather], link="placed_only", max_per_bet=10_000)
    f = [b for b in bets if b["item"] == 4589]
    assert len(f) == 2 and len({b["wager_id"] for b in f}) == 1
    assert all(b["wager_cost"] == 36989 and b["wager_buys"] == 2 and b["over_cap"] == 26989 for b in f)
    eggs = next(b for b in bets if b["item"] == 6889)
    assert eggs["wager_buys"] == 1 and eggs["over_cap"] == 4846   # one buy, 1g 48s 46c: over the 1g too
    book = ledger.bet_book(bets, None, 0.05, INV, ev, NOW)
    row = next(r for r in book if r["item"] == 4589)
    words = ledger.bet_words(row, fmt)
    assert "One wager of 2 buys, 3g 69s 89c in all: " + fmt(26989) + " over the " + fmt(10_000) + " a wager may take." in words


# --------------------------------------------------------------------------- F21: bought on a card's tip without Place
def _unplaced(store, now=NOW, decisions=(PLACED_EGGS,), card_items=None):
    win, _ = _load(store, decisions=decisions)
    placed, _ = _load(store, decisions=decisions, link="placed_only", max_per_bet=10_000)
    return ledger.unplaced_tips(win, placed, now, 7, 10_000, 50_000, card_items), win, placed


def test_window_mode_has_no_unplaced_line(tmp_path):
    store = _store(tmp_path)
    win, _ = _load(store)
    # in the window every tip-linked buy is a wager already: nothing is left over, nothing is said
    assert ledger.unplaced_tips(win, win, NOW, 7, 10_000, 50_000) is None
    assert ledger.unplaced_words(None, fmt) == []

    class Ctx:
        window_bets = None
    assert pipeline.unplaced_line(Ctx()) is None
    plan = {"capital": {"play_money": {"budget": 50_000, "available": 40_000}}, "next10": {"steps": []},
            "war_chest": {"budget": 50_000, "staked": 0}}
    text = P.discord_brief(plan, None)["embeds"][0]["description"]
    assert "War Chest (play money): 4g of 5g free" in text and "without Place" not in text
    assert "np" not in _addon_chest(plan)


def test_placed_only_lists_the_buys_made_on_a_cards_tip_without_place(tmp_path):
    store = _store(tmp_path)
    u, _, placed = _unplaced(store)
    assert [b["item"] for b in placed] == [6889]
    assert u["buys"] == 2 and u["cost"] == 16119 + 20870 and u["days"] == 7
    (g,) = u["cards"]
    assert g["card"] == "swing:4589:2026-12-10" and g["name"] == "Long Elegant Feather" and g["qty"] == 20
    assert g["cap"] == 10_000 and g["cap_used"] == 10_000 and g["over_cap"] == 26989 and g["of_budget"] == 0.74
    # NOW is Dec 14 12:00 UTC: a Place still links the later buy (Dec 13 21:40) until a day after it
    assert g["place_until"] == _iso(T_FEATHER_2 + 24 * 3600)[:16] + "+00:00"
    words = ledger.unplaced_words(dict(u, tz="America/Phoenix"), fmt)
    assert words[0] == ("Bought on a card's tip without Place (last 7 days): 2 buys, 3g 69s 89c. Not counted as "
                        "wagers: they use none of the War Chest or of the cap on one wager.")
    assert words[1].startswith("Long Elegant Feather ×20: 3g 69s 89c in 2 buys, card swing:4589:2026-12-10; "
                               "as one wager 2g 69s 89c over the 1g cap, 74% of the War Chest.")
    assert "Place on today's card for it before Dec 14, 2:40 pm" in words[1]
    # no card of the item today, or a day after the last buy: no Place offer, the rest stands
    u2, _, _ = _unplaced(store, card_items={6889})
    assert u2["cards"][0]["place_until"] is None and "Place on" not in ledger.unplaced_words(u2, fmt)[1]
    later = datetime(2026, 12, 15, 12, 0, tzinfo=timezone.utc)
    u3, _, _ = _unplaced(store, now=later)
    assert u3["cards"][0]["place_until"] is None and u3["cost"] == 36989
    # a week later they are gone from the line; a Place he clicks removes them from it at once
    assert _unplaced(store, now=datetime(2026, 12, 21, 12, 0, tzinfo=timezone.utc))[0] is None
    placed_feather = {"wager": "swing:4589:2026-12-14", "action": "place", "at": "2026-12-14T11:00:00+00:00",
                      "source": "addon", "uid": "u2"}
    assert _unplaced(store, decisions=[PLACED_EGGS, placed_feather])[0] is None


def _addon_chest(plan) -> dict:
    """The War Chest the addon reads (WowGold_Data.lua's plan.wc)."""
    from wowgold import site
    from wowgold.luaparse import parse_savedvariables
    text = site.addon_data(NOW, None, pd.DataFrame(), pd.DataFrame(), plan, [], [], pd.DataFrame(), {}, "api")
    return json.loads(parse_savedvariables(text)["WowGoldDataRaw"])["plan"]["wc"]


def test_the_unplaced_line_reaches_the_brief_and_the_addon(tmp_path):
    u, _, _ = _unplaced(_store(tmp_path))
    plan = {"capital": {"play_money": {"budget": 50_000, "available": 50_000}}, "next10": {"steps": []},
            "war_chest": {"budget": 50_000, "staked": 0, "unplaced": dict(u, tz="America/Phoenix")}}
    text = P.discord_brief(plan, None)["embeds"][0]["description"]
    assert "Bought on a card's tip without Place (last 7 days): 2 buys, 3g 69s 89c." in text
    assert _addon_chest(plan)["np"] == {"n": 2, "c": 36989, "d": 7}


# ------------------------------------------------------------------------------------------------------------- P2
def _card(kind="swing", item=1, entry=100, sold=50.0, med=100.0, ev=30.0):
    c = {"id": f"{kind}:{item}:2026-12-14", "kind": kind, "item": item, "name": f"Item {item}", "entry": entry,
         "target": int(entry * 1.5), "by": "2026-12-20", "floor": 0, "max_qty": 500, "events": [],
         "_view": {"sold_day_lo": sold, "min_b50": med},
         "_unit": {"mean": ev, "var": 10_000.0, "p_fill": 1.0, "p_hit": 0.5, "p_loss": 0.3, "p10": -20.0, "p01": -40.0,
                   "p90": 60.0, "median_exit_day": 3, "p_profit": 0.6, "p_double": 0.05, "p_half": 0.02}}
    return c


GUARDS = {"capital": {"play_money": {"guards": {"no_kinds": ["wild-reset"], "min_daily_sold": 5,
                                                "max_entry_over_median": 1.5, "max_entry_over_craft": 1.0}}}}


def test_no_guard_settings_is_no_guard():
    assert W.stake_guards(Settings({})) == {}
    assert W.stake_guards(Settings({"capital": {"play_money": {"guards": {"min_daily_sold": 0, "no_kinds": []}}}})) == {}
    a, b = [_card(item=1), _card("wild-reset", 2, sold=1.0, med=10.0)], [_card(item=1), _card("wild-reset", 2, sold=1.0, med=10.0)]
    W.size_stakes(a, 50_000, 10_000, 12_500, {}, min_ev=0)
    W.size_stakes(b, 50_000, 10_000, 12_500, {}, min_ev=0, guards={}, craft_costs={1: 1})
    assert a == b and all(c["qty"] > 0 and "guard" not in c for c in a)


def test_each_guard_gives_no_stake_and_says_why():
    g = W.stake_guards(Settings(GUARDS))
    ok = _card(item=1)
    reset = _card("wild-reset", item=2)
    thin = _card(item=3, sold=4.0)
    guessed = _card(item=4, sold=float("nan"))          # sales estimated from listings are not measured sales
    spike = _card(item=5, entry=160, med=100.0)
    craft = _card(item=6, entry=120)
    cards = [ok, reset, thin, guessed, spike, craft]
    W.size_stakes(cards, 50_000, 10_000, 12_500, {}, min_ev=0, guards=g, craft_costs={6: 110, 1: 150})
    assert ok["qty"] > 0 and "guard" not in ok
    for c in cards[1:]:
        assert c["qty"] == 0 and c["stake"] == 0 and c["guard"]["rule"]
        assert c["p_hit"] == 0.5 and c["ev"]                        # still priced, so still paper-traded and graded
    assert [c["guard"]["rule"] for c in cards[1:]] == ["kind", "thin", "thin", "spike", "craft"]
    assert reset["guard"]["why"] == "a wild-reset long shot on a thin book, which the Dec 11 reset rules out"
    assert thin["guard"]["why"] == "about 4 measured sales a day, under the 5 the Dec 11 reset asks of a good"
    assert guessed["guard"]["why"] == "no measured sales, under the 5 the Dec 11 reset asks of a good"
    assert spike["guard"]["why"] == f"buying at {fmt(160)} is 1.6x its 7-day median of {fmt(100)}: into a spike"
    assert craft["guard"]["why"] == f"buying at {fmt(120)} is over the {fmt(110)} its materials cost to make"
    assert W.headline(spike).endswith(f"no stake: buying at {fmt(160)} is 1.6x its 7-day median of {fmt(100)}: into a spike.")
    # the guards are each their own switch: only the one set acts
    only = W.stake_guards(Settings({"capital": {"play_money": {"guards": {"max_entry_over_median": 1.5}}}}))
    again = [_card("wild-reset", item=2), _card(item=5, entry=160)]
    W.size_stakes(again, 50_000, 10_000, 12_500, {}, min_ev=0, guards=only)
    assert again[0]["qty"] > 0 and again[1]["guard"]["rule"] == "spike"


def test_the_stake_a_guard_frees_goes_to_the_other_cards():
    g = W.stake_guards(Settings(GUARDS))
    cards = [_card(item=i, ev=30.0) for i in range(1, 8)] + [_card("wild-reset", item=9, ev=30.0)]
    W.size_stakes(cards, 30_000, 10_000, 12_500, {}, min_ev=0)
    free = sum(c["stake"] for c in cards)
    cards = [_card(item=i, ev=30.0) for i in range(1, 8)] + [_card("wild-reset", item=9, ev=30.0)]
    W.size_stakes(cards, 30_000, 10_000, 12_500, {}, min_ev=0, guards=g)
    assert cards[-1]["stake"] == 0 and sum(c["stake"] for c in cards) <= 30_000 and free <= 30_000


# ------------------------------------------------------------------------------------------------------------- P3
def test_the_cards_limit_rides_on_each_purchase_only_when_switched_on(tmp_path):
    store = _store(tmp_path)
    limits = ledger.card_limits(store)
    assert limits == {"swing:4589:2026-12-10": 1427, "scout:winter-veil-eggs": 190}
    bets, ev = _load(store, limits=limits)
    book = ledger.bet_book(bets, None, 0.05, INV, ev, NOW)
    f1, f2 = sorted((r for r in book if r["item"] == 4589), key=lambda r: r["cost"])
    assert (f1["limit"], f1["over_limit"], f2["over_limit"]) == (1427, 13, 46)
    eggs = next(r for r in book if r["item"] == 6889)
    assert eggs["limit"] == 194 and "over_limit" not in eggs      # the terms at his click; he paid 1s 85c 6/10
    assert f", 46% over the card's limit of {fmt(1427)}." in ledger.bet_words(f2, fmt)
    # off: no limit anywhere and the same words as before
    off, ev = _load(store)
    plain = ledger.bet_book(off, None, 0.05, INV, ev, NOW)
    assert not any("limit" in r or "over_limit" in r for r in plain)
    assert all("limit" not in ledger.bet_words(r, fmt) for r in plain)


# ------------------------------------------------------------------------------------------------------------- P4
def test_the_weekly_scoreboard_counts_what_sold_beside_doing_nothing(tmp_path):
    store = _store(tmp_path)
    # 10 feathers sold on Dec 14 for 23,000 gross: 21,850 after the cut; the mail adds the 1,060 deposit back
    store.append_jsonl("ledger/events/2026-12.jsonl", [
        {"c": "Main", "e": "sold", "item": 4589, "key": "s-f", "qty": 10, "t": T_FEATHER_2 + 12 * 3600,
         "gross": 23000, "cut": 1150, "deposit": 1060, "net": 22910}])
    inv = {"chars": {"Main": {"name": "Main", "bags": {"items": {"6889": 80, "4589": 10}}}}}
    ev = ledger.load_events(store)
    bets = ledger.open_auto_bets(ledger.load_autobets(store, ev, [PLACED_EGGS], {}, None), inv)
    view = pd.DataFrame.from_dict({4589: {"min": 2300}, 6889: {"min": 200}}, orient="index")
    book = ledger.bet_book(bets, view, 0.05, inv, ev, NOW)
    sb = ledger.wager_scoreboard(bets, ev, inv, NOW, "2026-12-12", 0.05, 7, book)
    assert len(sb["weeks"]) == 1 and sb["weeks"][0]["from"] == "2026-12-12T10:00:00+00:00"
    row = sb["weeks"][0]["rows"][0]
    # held units go to the oldest bet, so the 10 sold are the second buy's (20s 87c): 21,850 - 20,870
    assert (row["wager"], row["sold_qty"], row["realized"], row["nothing"]) == ("swing:4589", 10, 980, 0)
    assert row["bought"] == 16119 + 20870 and sb["realized"] == 980 and sb["nothing"] == 0
    assert sb["realized"] == sum(int(r.get("realized") or 0) for r in book)      # the same as the book's results
    assert sb["held_cost"] == sum(r["cost"] for r in book if r["open"] and r.get("gain") is not None)
    lines = ledger.scoreboard_words(sb, fmt)
    assert lines[0] == f"Week of Dec 12: realized +{fmt(980)} (Long Elegant Feather +{fmt(980)}), {fmt(36989)} put in; doing nothing: +{fmt(0)}."
    assert lines[1].startswith("Still held: ")
    # two weeks back: the eggs' week has no sale, the Dec 12 week the feathers'
    sb2 = ledger.wager_scoreboard(bets, ev, inv, NOW, "2026-11-28", 0.05, 7, book)
    assert len(sb2["weeks"]) == math.ceil((NOW - datetime(2026, 11, 28, 10, tzinfo=timezone.utc)).days / 7 + 1e-9)
    assert sb2["realized"] == 980 and sb2["weeks"][0]["realized"] == 980


def test_the_scoreboard_is_off_until_switched_on():
    goals = {"reserve_goals": [{"id": "riding40", "done": True, "done_on": "2026-12-12"}],
             "play_money": {"paused_until": "riding40"}}
    assert pipeline.scoreboard_since(Settings({"capital": goals})) is None
    on = {"capital": {**goals, "play_money": {"paused_until": "riding40", "scoreboard": True}}}
    assert pipeline.scoreboard_since(Settings(on)) == "2026-12-12"
    since = {"capital": {**goals, "play_money": {"scoreboard": {"since": "2026-11-28"}}}}
    assert pipeline.scoreboard_since(Settings(since)) == "2026-11-28"
