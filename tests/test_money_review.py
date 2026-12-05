"""Red-team review of the money paths (Nov 28): one regression test per fixed bug."""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
from types import SimpleNamespace

import pandas as pd

from wowgold import pipeline

NOW = datetime(2026, 11, 28, 12, 0, tzinfo=timezone.utc)
REPO = Path(__file__).resolve().parents[1]


class S:
    def __init__(self, d):
        self.d = d

    def get(self, k, default=None):
        return self.d.get(k, default)

    def market_day(self, ts):
        return "2026-11-28"


def test_wagers_leave_out_what_you_gather_yourself():
    # pipeline.py called gatherable_ids(settings, inv, view, meta) against its (settings, view, meta, inv) signature:
    # it raised every run, the error was swallowed, and Peacebloom swings were offered to a herbalist
    view = pd.DataFrame.from_dict({
        2447: dict(name="Peacebloom", mkt=50, min=35, qty=11000, qty_med=11000, tags=["farm_herb"]),
        15997: dict(name="Thorium Shells", mkt=46, min=46, qty=53000, qty_med=48000, tags=["curated"]),
    }, orient="index")
    meta = {2447: {"name": "Peacebloom", "class_id": 7, "subclass_id": 9},
            15997: {"name": "Thorium Shells", "class_id": 6, "subclass_id": 3}}
    inv = {"chars": {"Edgarr": {"name": "Edgarr", "level": 37,
                                "professions": [{"name": "Herbalism", "rank": 140}, {"name": "Fishing", "rank": 242}]}}}
    ctx = SimpleNamespace(settings=S({}), view=view, meta=meta, inv=inv, paths=SimpleNamespace(config=REPO / "config"))
    got = pipeline.gathered_items(ctx)
    assert 2447 in got and 15997 not in got


class Nested(dict):
    def get(self, k, default=None):
        cur = self
        for part in k.split("."):
            if not isinstance(cur, dict) or part not in cur:
                return default
            cur = cur[part]
        return cur

    def market_day(self, ts):
        return "2026-11-28"


# Thorium Shells on Nov 28: 99c -> 90c -> 52c -> 46c in four hourly snapshots. The forecast starts from the 12-hour
# median of the typical price (71c) and peaks at 82c (+16% from 71c) for the Dec 9 raids; the book sits at 46c.
SHELLS = dict(name="Thorium Shells", min=46, mkt=46, min_b15=34, min_b50=36, min_b75=46, b10=34, b15=34, b25=35,
              b50=36, b75=46, b90=62, qty=53474, qty_med=48289, d5=24475, d10=27475, sold_day_lo=float("nan"),
              hours=96, vol_daily=0.11, chg_7d=0.2, band_pos=0.43, tags=["curated", "raid_hunter"], named=True,
              data_quality="backfill")
SHELLS_FC = pd.DataFrame({"level": [71], "best_median": [82.0], "best_label": ["raids-dec9-1d"],
                          "best_target": ["2026-12-08T15:00:00+00:00"], "exp_return_best": [82 / 71 - 1],
                          "best_event_part": [0.216], "best_drift_part": [-0.067], "drivers": ["raids-dec9:raid_hunter"],
                          "best_drivers": ["raids-dec9:raid_hunter"], "prior_conf": [0.35]}, index=[15997])


def _shell_points():
    rows = [("+1d", 1.0, 72, 56, 91, 0.0485, 0.0654), ("+3d", 3.0, 73, 52, 102, 0.0826, 0.1115),
            ("+7d", 7.0, 78, 47, 128, 0.1668, 0.2252), ("raids-dec9-1d", 10.31, 82, 43, 157, 0.25, 0.3375)]
    return pd.DataFrame([{"item": 15997, "label": lb, "h_days": h, "median": m, "p10": lo, "p90": hi, "effect": e,
                          "eff_sd": es, "drivers": "raids-dec9:raid_hunter"} for lb, h, m, lo, hi, e, es in rows])


def test_a_forecast_is_a_move_from_its_own_level_not_from_todays_price():
    from wowgold import betting, farming, plan
    from wowgold import wagers as W

    view = pd.DataFrame.from_dict({15997: SHELLS}, orient="index")
    pts = _shell_points()
    bet = {"id": "event:15997:2026-11-28", "kind": "event", "item": 15997, "name": "Thorium Shells", "entry_max": 47,
           "qty": 300, "target": 82, "target_date": "2026-12-08T15:00:00+00:00", "events": ["raids-dec9"]}
    card = W.card_from_bet(bet, view, pts, {}, NOW, {}, {15997: 0.35}, None, {15997: 71.0})
    # the median path ends near 46c x 82/71 = 53c (it used to run through the forecast's own 72c-82c prices)
    assert abs(card["model"]["median_by"] - 53) <= 2
    assert card["_unit"]["p_hit"] < 0.35 and card["p_hit_forecast"] < 0.2   # was 0.71 and 0.65 (82c is +78% from 46c)

    # the bet generator: +16% from 46c doesn't clear the 15% bar after the cut (it booked 82c, +66%)
    s = Nested({"bets": {"min_expected_return": 0.15}, "capital": {"play_money": {"max_per_bet_gold": 1.0}},
                "game": {"fees": {"faction_cut": 0.05}}})
    best, wild = betting.generate(view, SHELLS_FC, pts, s, NOW)
    assert not [b for b in best + wild if b["kind"] in ("event", "wild-event")]

    # the plan's hold call: +16% is not "+78%", and while saving for riding it's under the 25% bar
    f = SHELLS_FC.loc[15997]
    assert plan._hold_call(f, 46.0, NOW, saving=True) is None
    hold = plan._hold_call(f, 46.0, NOW, saving=False)
    assert hold and "(+15%)" in hold["why"] and "53c" in hold["why"]
    # farming's advice reads the same move
    code, why, _ = farming._advice(pd.Series(SHELLS), f, {"raids-dec9": "the Dec 9 raids"}, 0.05, saving=True, now=NOW)
    assert code != "hold"


# Nov 28, the owner's starter bet as the data branch logged it: each purchase twice (the buy hook, then the
# "Auction won" mail opened five minutes later), and each became an auto-linked bet.
EVENTS = [
    {"c": "Edgarr", "commodity": True, "e": "buy", "item": 6889, "key": "9d243fb3411e9421", "qty": 80, "t": 1795848314,
     "total": 14846, "unit": 185},
    {"c": "Edgarr", "commodity": True, "e": "buy", "item": 15997, "key": "c260f9a2e98240ef", "qty": 500, "t": 1795848398,
     "total": 23000, "unit": 46},
    {"bid": 23000, "buyout": 500, "c": "Edgarr", "count": 500, "cut": 0, "deposit": 0, "e": "won", "gross": 23000,
     "invoice": "buyer", "item": 15997, "key": "f8c8db736d9834fc", "name": "Thorium Shells", "qty": 500,
     "subject": "Auction won: Thorium Shells (500)", "t": 1795848725, "total": 23000},
    {"bid": 14846, "buyout": 80, "c": "Edgarr", "count": 80, "cut": 0, "deposit": 0, "e": "won", "gross": 14846,
     "invoice": "buyer", "item": 6889, "key": "df5fe1bd22c0f5f3", "name": "Small Egg", "qty": 80,
     "subject": "Auction won: Small Egg (80)", "t": 1795848725, "total": 14846},
]
AUTOBETS = [
    {"entry": 185, "event_key": "9d243fb3411e9421", "item": 6889, "kind": "scout", "qty": 80,
     "opened": "2026-11-28T06:45:14+00:00", "target": 450, "target_date": "2026-12-23T23:59:00+00:00", "play_money": True},
    {"entry": 46, "event_key": "c260f9a2e98240ef", "item": 15997, "kind": "event", "qty": 500,
     "opened": "2026-11-28T06:46:38+00:00", "target": 123, "target_date": "2026-12-08T15:00:00+00:00", "play_money": True},
    {"entry": 46, "event_key": "f8c8db736d9834fc", "item": 15997, "kind": "event", "qty": 500,
     "opened": "2026-11-28T06:52:05+00:00", "target": 123, "target_date": "2026-12-08T15:00:00+00:00", "play_money": True},
    {"entry": 185, "event_key": "df5fe1bd22c0f5f3", "item": 6889, "kind": "scout", "qty": 80,
     "opened": "2026-11-28T06:52:05+00:00", "target": 450, "target_date": "2026-12-23T23:59:00+00:00", "play_money": True},
]


def _inv(shells=500, eggs=80):
    items = {k: v for k, v in (("15997", shells), ("6889", eggs)) if v}
    return {"chars": {"Edgarr": {"name": "Edgarr", "money": 101834, "mail": {"items": items, "money": 0}}}}


def test_a_purchase_and_its_auction_won_mail_are_one_purchase():
    from wowgold import ledger

    df = ledger.normalize_events(pd.DataFrame(EVENTS))
    assert sorted(df["e"]) == ["buy", "buy"]
    assert ledger._realized(df)["purchases"] == 23000 + 14846           # was 75,692: every purchase twice
    # a "won" mail with no logged buy (bought where the addon didn't see it) is still a purchase
    alone = ledger.normalize_events(pd.DataFrame([dict(EVENTS[2], key="x", t=1795948725, qty=20, total=920)] + EVENTS[:2]))
    assert sorted(alone["e"]) == ["buy", "buy", "won"]
    # two real purchases of the same size: each buy keeps its own invoice, one to one
    two = ledger.normalize_events(pd.DataFrame([EVENTS[1], dict(EVENTS[1], key="b2", t=1795849000), EVENTS[2],
                                                dict(EVENTS[2], key="w2", t=1795849100)]))
    assert sorted(two["e"]) == ["buy", "buy"]


def test_war_chest_exposure_is_what_is_still_held_and_counts_each_purchase_once():
    from wowgold import ledger, plan

    held = ledger.open_auto_bets(AUTOBETS, _inv())
    exposure = sum(b["entry"] * b["qty"] for b in held if b["status"] == "open")
    assert exposure == 500 * 46 + 80 * 185 == 37_800                    # was 75,600: more than the 5g War Chest
    assert [b["status"] for b in held].count("closed") == 2
    # selling the shells frees their gold (auto-linked bets never closed, so the chest would stay spent for good)
    after = ledger.open_auto_bets(AUTOBETS, _inv(shells=0))
    assert sum(b["entry"] * b["qty"] for b in after if b["status"] == "open") == 80 * 185
    # once riding is bought the chest opens with what is really in play
    s = Nested({"capital": {"reserve_goals": [{"id": "riding40", "name": "Riding", "gold": 90, "reserve": True, "done": True}],
                            "play_money": {"budget_gold": 5, "paused_until": "riding40"}}})
    cap = plan.capital_state(s, 500_000, exposure)
    assert cap["play_money"]["available"] == 50_000 - 37_800
    # no synced inventory: nothing can be said, the bets stay as logged
    assert ledger.open_auto_bets(AUTOBETS, {"chars": {}}) == AUTOBETS


def test_the_plan_never_sells_an_open_wagers_units_under_its_thesis():
    from wowgold import ledger, plan

    s = Nested({"game": {"fees": {"faction_cut": 0.05}},
                "capital": {"reserve_goals": [{"id": "riding40", "name": "Riding", "gold": 90, "reserve": True, "done": False}],
                            "play_money": {"budget_gold": 5, "paused_until": "riding40"}}})
    view = pd.DataFrame.from_dict({
        6889: dict(name="Small Egg", min=190, mkt=280, b25=190, band_pos=0.6, sold_day_lo=float("nan"), vendor_sell=4,
                   vendor_buy=float("nan")),
        15997: dict(name="Thorium Shells", min=46, mkt=46, b25=35, band_pos=0.43, sold_day_lo=float("nan"), vendor_sell=10,
                    vendor_buy=float("nan")),
    }, orient="index")
    portfolio = {"gold": 101834, "positions": [{"item": 6889, "name": "Small Egg", "qty": 100},
                                              {"item": 15997, "name": "Thorium Shells", "qty": 500}]}
    autos = ledger.open_auto_bets(AUTOBETS, {"chars": {"Edgarr": {"name": "Edgarr", "mail": {"items": {"6889": 100, "15997": 500}}}}})
    p = plan.build_plan(s, NOW, view, pd.DataFrame(), portfolio, [], [], [], [], autos, [], [], NOW, meta={}, level=37)
    holds = {(h["item"], h["qty"]): h for h in p["hold"]}
    # the Winter Veil wager (80 eggs at 1s 85c, target 4s 50c by Dec 23) is held; it used to be "Post all 80 at 1s
    # 90c", 1s 80c each after the cut: under what he paid
    assert (6889, 80) in holds and "4s 50c" in holds[(6889, 80)]["why"] and "Dec 23" in holds[(6889, 80)]["why"]
    assert (15997, 500) in holds
    # the 20 eggs outside the wager are still his to sell
    assert [(x["item"], x["qty"]) for x in p["sell"] + p["small_stuff"] if x["item"] == 6889] == [(6889, 20)]
    # after the wager's date the units are ordinary goods again
    late = plan.build_plan(s, datetime(2026, 12, 24, 12, tzinfo=timezone.utc), view, pd.DataFrame(), portfolio, [], [], [],
                           [], autos, [], [], NOW, meta={}, level=37)
    assert not [h for h in late["hold"] if h["item"] == 6889 and h["qty"] == 80]


def test_sell_lines_match_the_wall_and_skip_only_a_small_dump():
    from wowgold.analytics import market_view
    from wowgold.plan import _post_price

    # Small Egg on Nov 28: four hourly snapshots, lowest 1s 90c-2s with 35 eggs at the low, typical price 2s 80c
    ts = pd.to_datetime(["2026-11-28T03:26Z", "2026-11-28T04:26Z", "2026-11-28T05:26Z", "2026-11-28T06:26Z"], utc=True)
    rows = [dict(ts=t, item=6889, n=40, qty=5200, min=m, mkt=k, p10=k, p25=k, p50=k + 20, d5=35, d10=60, d25=200,
                 cost10=9000, sold_lo=-1, sold_hi=-1, new_qty=-1) for t, m, k in zip(ts, (199, 200, 194, 190), (290, 285, 280, 280))]
    v = market_view(pd.DataFrame(rows))
    assert "min_b25" in v and float(v.loc[6889, "b25"]) > 270
    assert _post_price(v.loc[6889]) == 190                      # was 2s 81c: above every egg listed at the low
    # a real one-off: 2 units 50% under a 1s wall that sells 40 a day -> post at the normal low
    dump = pd.Series({"min": 50, "min_b25": 100, "d5": 2, "sold_day_lo": 40.0})
    assert _post_price(dump) == 100
    # a wall at the low is the market: match it (143 Peacebloom at 35c, normal low 47c)
    assert _post_price(pd.Series({"min": 35, "min_b25": 47, "d5": 143, "sold_day_lo": float("nan")})) == 35
    # no count of units at the low (a scan row): match the lowest seen
    assert _post_price(pd.Series({"min": 60, "min_b25": 100, "d5": float("nan")})) == 60


def test_a_daily_fill_never_comes_from_before_the_suggestion(tmp_path):
    from wowgold.betting import paper_evaluate
    from wowgold.store import Store

    store = Store(tmp_path / "d", tmp_path / "c")
    # suggested at 15:00 UTC on Nov 28 at <= 1s; that day's scan saw 95c at 01:00, then it never came back under 1s
    store.append_jsonl("learn/paper/2026-11.jsonl", [
        {"id": "swing:1:2026-11-28", "item": 1, "kind": "swing", "opened": "2026-11-28T15:00:00+00:00", "entry": 100,
         "target": 140, "target_date": "2026-12-02T15:00:00+00:00"}])
    daily = pd.DataFrame([{"day": "2026-11-28", "item": 1, "mkt_avg": 110.0, "min_low": 95.0, "min_med": 105.0},
                          {"day": "2026-11-29", "item": 1, "mkt_avg": 150.0, "min_low": 141.0, "min_med": 145.0},
                          {"day": "2026-11-30", "item": 1, "mkt_avg": 150.0, "min_low": 142.0, "min_med": 146.0}])
    view = pd.DataFrame({"mkt": [150.0], "min": [142.0]}, index=[1])
    p = paper_evaluate(store, view, datetime(2026, 12, 1, tzinfo=timezone.utc), pd.DataFrame(), daily=daily, freeze=False)
    assert p.iloc[0]["status"] == "waiting"           # was "hit": filled at the 95c from before it was suggested


def test_a_bare_number_means_the_same_in_bets_yaml_and_from_the_cli(tmp_path):
    from wowgold.ledger import load_manual_bets, parse_price

    # `wowgold bet add --entry 600 --target 900` writes the text '600' (quoted) into bets.yaml
    p = tmp_path / "bets.yaml"
    p.write_text("bets:\n- {id: B1, item: Small Flame Sac, entry: '600', target: '900', qty: 40, status: open}\n"
                 "- {id: B2, item: Small Flame Sac, entry: 600, target: 0.09, qty: 40, status: open}\n", encoding="utf-8")
    b1, b2 = load_manual_bets(p, {"small flame sac": 4402})
    assert b1["entry_copper"] == b2["entry_copper"] == 600              # was 6,000,000 (600g) for the CLI's text
    assert b1["target_copper"] == b2["target_copper"] == 900
    assert parse_price("0.06") == 600 and parse_price("6s") == 600 and parse_price("1g 20s") == 12_000
