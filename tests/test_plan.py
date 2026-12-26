"""The 10-minute plan: next10, one source of truth for buys, riding pace, supplies, alerts worth his time."""

from __future__ import annotations

from datetime import datetime, timezone

import pandas as pd

from wowgold import anomalies, farming
from wowgold import plan as P

NOW = datetime(2026, 11, 28, 12, 0, tzinfo=timezone.utc)


class S(dict):
    def get(self, k, default=None):
        cur = self
        for part in k.split("."):
            if not isinstance(cur, dict) or part not in cur:
                return default
            cur = cur[part]
        return cur


SETTINGS = S({"game": {"fees": {"faction_cut": 0.05}},
              "capital": {"reserve_goals": [{"id": "riding40", "name": "Riding", "gold": 90, "reserve": True, "done": False}],
                          "play_money": {"budget_gold": 5, "paused_until": "riding40"}}})


def _view():
    rows = {
        8173: dict(name="Thick Armor Kit", min=1486, mkt=1490, b25=1400, band_pos=0.7, sold_day_lo=float("nan"), vendor_sell=1000, vendor_buy=float("nan")),
        1645: dict(name="Moonberry Juice", min=326, mkt=330, b25=320, band_pos=0.6, sold_day_lo=40.0, vendor_sell=100, vendor_buy=384.0),
        6365: dict(name="Strong Fishing Pole", min=5995, mkt=6000, b25=5900, band_pos=0.6, sold_day_lo=1.0, vendor_sell=180, vendor_buy=float("nan")),
        1703: dict(name="Crystal Basilisk Spine", min=87, mkt=87, b25=85, band_pos=0.6, sold_day_lo=3.0, vendor_sell=81, vendor_buy=float("nan")),
        2459: dict(name="Swiftness Potion", min=500, mkt=502, b25=480, band_pos=0.6, sold_day_lo=30.0, vendor_sell=25, vendor_buy=float("nan")),
    }
    return pd.DataFrame.from_dict(rows, orient="index")


META = {8173: {"class_id": 0, "subclass_id": 6, "req_level": 30}, 1645: {"class_id": 0, "subclass_id": 5, "req_level": 35},
        6365: {"class_id": 2, "subclass": "Fishing Pole"}, 1703: {"class_id": 0, "subclass_id": 8, "req_level": 25},
        2459: {"class_id": 0, "subclass_id": 1, "req_level": 5}}


def _portfolio(gold=140081):
    names = {8173: "Thick Armor Kit", 1645: "Moonberry Juice", 6365: "Strong Fishing Pole", 1703: "Crystal Basilisk Spine",
             2459: "Swiftness Potion"}
    qty = {8173: 2, 1645: 29, 6365: 1, 1703: 1, 2459: 6}
    return {"gold": gold, "positions": [{"item": i, "name": n, "qty": qty[i]} for i, n in names.items()]}


def _plan(settings=SETTINGS, **kw):
    return P.build_plan(settings, NOW, _view(), pd.DataFrame(), _portfolio(), [], [], kw.get("anomalies", []), [], [], [], [],
                        NOW, meta=META, level=37)


# a town trip is worth making from 20s here, so the 28s Thick Armor Kit trip of _plan() is one
TRIP_20S = S(dict(SETTINGS, alerts={"floor_held_gold": {1: 0.2}}))


def test_his_supplies_are_kept_and_the_ah_has_to_beat_the_merchant():
    plan = _plan()
    kept = {x["name"]: x["why"] for x in plan["kept"]}
    assert "innkeeper" not in str(kept) and "a vendor sells it" in kept["Moonberry Juice"]    # selling water at a loss
    assert kept["Strong Fishing Pole"] == "a tool you use" and "your level" in kept["Swiftness Potion"]
    sells = {x["name"]: x for x in plan["sell"] + plan["small_stuff"]}
    assert sells["Crystal Basilisk Spine"]["kind"] == "vendor"           # 87c on the AH nets less than 81c +10%
    kit = sells["Thick Armor Kit"]
    assert kit["kind"] == "sell" and "nan" not in kit["why"] and "Post all 2" in kit["why"]
    assert _plan(TRIP_20S)["sell_batch"]["text"].startswith("Post 1 item in one visit")


def test_next10_fits_ten_minutes_and_never_suggests_a_wager_while_the_war_chest_waits():
    plan = _plan(TRIP_20S)
    plan["farm"] = {"loops": [{"profession": "Herbalism", "safe": True, "title": "Herb Grave Moss in Desolace",
                               "detail": "From Shadowprey Village.", "minutes": 8, "gold": 3800, "items": []}], "training": []}
    plan["wagers"] = [{"name": "Thorium Shells", "qty": 50, "entry": 36, "target": 117, "p_hit": 0.4, "ev": 900}]
    pts = [["2026-11-25", 100000], ["2026-11-26", 110000], ["2026-11-27", 125000], ["2026-11-28", 140081]]
    n10 = P.next10(plan, pts)
    kinds = [s["kind"] for s in n10["steps"]]
    assert kinds == ["ah", "farm", "riding"] and n10["minutes"] <= 10 and "wager" not in kinds
    assert n10["steps"][0]["title"] == "Post your Thick Armor Kit"
    r = n10["riding"]
    assert r["goal"] == 900000 and r["have"] == 140081               # paused: no War Chest money set aside
    assert r["pace_day"] == 13524 and r["eta_days"] == 57           # least-squares over the synced days
    assert "about 57 days" in n10["steps"][-1]["detail"]


def test_buys_come_from_staked_cards_you_did_not_skip():
    cards = [{"id": "event:1:d", "kind": "event", "item": 1, "name": "A", "qty": 5, "entry": 100, "target": 150, "by": "2026-12-08"},
             {"id": "swing:2:d", "kind": "swing", "item": 2, "name": "B", "qty": 0, "entry": 10, "target": 20, "by": "2026-12-02"},
             {"id": "wild-cap:3:d", "kind": "wild-cap", "item": 3, "name": "C", "qty": 2, "entry": 50, "target": 300, "by": "2027-01-27"},
             {"id": "event:4:d", "kind": "event", "item": 4, "name": "D", "qty": 3, "entry": 70, "target": 90, "by": "2026-12-08",
              "decision": "skipped"}]
    buy, wild = P.buys_from_cards(cards)
    assert [b["name"] for b in buy] == ["A"] and buy[0]["qty"] == 5 and buy[0]["max_price"] == 100
    assert [w["name"] for w in wild] == ["C"]


def test_riding_pace_needs_three_days_of_gold():
    assert P.gold_pace([["2026-11-27", 1], ["2026-11-28", 5]]) is None
    assert round(P.gold_pace([["2026-11-26", 0], ["2026-11-27", 10_000], ["2026-11-28", 20_000]])) == 10_000


def test_alerts_worth_under_fifty_silver_are_quiet_lines():
    small = {"type": "spike", "item": 3745, "headline": "Rune of Opening spiked", "action": "x", "severity": 0.9, "quiet": True,
             "numbers": {"min": 5, "median": 1, "held": 3}}
    flip = {"type": "vendor_arb", "item": 5, "headline": "Flip", "action": "y", "severity": 0.9, "numbers": {"profit": 9000}}
    crash = {"type": "crash", "item": 6, "headline": "Crash", "action": "z", "severity": 0.8, "numbers": {"gain_per_unit": 3000, "units": 5}}
    loud, quiet = P.split_alerts([small, flip, crash], set(), floor=5_000)
    assert [a["headline"] for a in loud] == ["Crash", "Flip"] and [a["headline"] for a in quiet] == ["Rune of Opening spiked"]
    loud_p, quiet_p = P.split_alerts([small, flip, crash], set(), paused=True, floor=5_000)   # buy-and-relist waits for riding
    assert [a["headline"] for a in loud_p] == ["Flip"]
    # the default floor is 1g (owner, Dec 4): the 90s flip is a quiet line
    loud, _ = P.split_alerts([small, flip, crash], set())
    assert [a["headline"] for a in loud] == ["Crash"]


def test_the_alert_floor_follows_his_level():
    s = {"alerts.floor_gold": {1: 1.0, 60: 10.0}}
    get = lambda k, d=None: s.get(k, d)   # noqa: E731
    cfg = type("S", (), {"get": staticmethod(get)})()
    assert P.alert_floor(cfg, 39) == 10_000 and P.alert_floor(cfg, 59) == 10_000
    assert P.alert_floor(cfg, 60) == 100_000 and P.alert_floor(cfg, None) == 10_000
    assert P.alert_floor(type("S", (), {"get": staticmethod(lambda k, d=None: d)})(), 39) == P.ALERT_WORTH


def test_noise_of_nov_and_dec_2026_stays_off_his_phone():
    """Dec 4 audit: of 58 alerts sent Nov 20 - Dec 4 one was worth more than 1g. The Skinning Knife (his tool) made a
    spike and a supply drop; spikes with no buyers at the spike price claimed up to 41g; supply moves, market moves and
    spikes on gathered goods skipped the value test."""
    knife_spike = {"type": "spike", "item": 7005, "headline": "Skinning Knife spiked", "action": "x", "severity": 1.0,
                   "numbers": {"min": 10_000, "median": 25, "held": 2, "sold_day": 0}}
    knife_drop = {"type": "supply_drop", "item": 7005, "headline": "Skinning Knife supply fell", "action": "x", "severity": 0.65,
                  "numbers": {"held": 2, "held_value": 75_000}}
    magefist = {"type": "spike", "item": 9, "headline": "Magefist spiked", "action": "x", "severity": 1.0,
                "numbers": {"min": 440_000, "median": 9_700, "held": 1, "sold_day": 0}}
    move = {"type": "market_move", "item": 0, "headline": "Market moved", "action": "x", "severity": 0.9, "worth": 0}
    gathered = {"type": "spike", "item": 13464, "headline": "Golden Sansam spiked", "action": "x", "severity": 0.9,
                "gathered": True, "quiet": True, "numbers": {"min": 400, "median": 150, "held": 5, "sold_day": 30}}
    runecloth = {"type": "vendor_arb", "item": 14047, "headline": "Runecloth under vendor", "action": "x", "severity": 0.9,
                 "numbers": {"profit": 25_500}}
    loud, quiet = P.split_alerts([knife_spike, knife_drop, magefist, move, gathered, runecloth], set(), kept={7005})
    assert [a["headline"] for a in loud] == ["Runecloth under vendor"]
    assert {a["headline"] for a in quiet} >= {"Skinning Knife spiked", "Magefist spiked", "Market moved", "Golden Sansam spiked"}
    # a spike buyers do take at the price, on stock he holds and does not keep, still gets through
    sell = {"type": "spike", "item": 3, "headline": "Dye spiked", "action": "x", "severity": 0.9,
            "numbers": {"min": 30_000, "median": 9_000, "held": 7, "sold_day": 40}}
    loud, _ = P.split_alerts([sell], set())
    assert [a["headline"] for a in loud] == ["Dye spiked"]


def test_quiet_alerts_show_what_he_holds_before_spikes_on_goods_he_does_not():
    """With the curated list at 750 lines, eight spikes on thin goods he did not hold (Darkmoon cards, gloves), each at
    the top severity, filled the eight quiet lines and pushed out "Thorium Shells supply fell to 33%" (500 held)."""
    spikes = [{"type": "spike", "item": 19000 + k, "name": f"Card {k}", "severity": 1.0, "quiet": True,
               "numbers": {"held": 0, "min": 60000, "median": 10000}} for k in range(9)]
    shells = {"type": "supply_drop", "item": 15997, "name": "Thorium Shells", "severity": 0.65, "quiet": True, "worth": 2750,
              "numbers": {"held": 500, "held_value": 15000}}
    rum = {"type": "supply_drop", "item": 21151, "name": "Rumsey Rum Black Label", "severity": 0.65, "quiet": True, "worth": 25,
           "numbers": {"held": 1, "held_value": 250}}
    _, quiet = P.split_alerts(spikes + [rum, shells], set())
    assert [a["name"] for a in quiet[:2]] == ["Thorium Shells", "Rumsey Rum Black Label"] and len(quiet) == 8


def test_the_blackwater_alert_compares_with_a_price_people_pay_and_says_how_much_cheaper():
    """Nov 29: "Magefist Gloves is 6396% cheaper on Blackwater" was one 69g listing on the Horde house against a
    1g one in Gadgetzan, and the figure was the markup, not the discount. The Horde price to beat is now the lower
    of today's and the week's usual one, the good has to be selling on the Horde house, and the headline says how
    far under the Horde price the Blackwater listing is."""
    row = dict(d5=3, qty=12, qty_med=12, vendor_sell=2, data_quality="good", named=True, tags=["curated"])
    view = pd.DataFrame.from_dict({
        1: dict(row, name="Absurd Gloves", min=690_000, mkt=690_000, min_b50=10_000, b50=10_000, sold_day_lo=5.0),
        2: dict(row, name="Steady Recipe", min=20_000, mkt=20_000, min_b50=20_000, b50=20_000, sold_day_lo=5.0),
        3: dict(row, name="Nobody Buys It", min=20_000, mkt=20_000, min_b50=20_000, b50=20_000, sold_day_lo=0.0),
    }, orient="index")
    bw = pd.DataFrame.from_dict({i: dict(min=10_000, d5=4) for i in (1, 2, 3)}, orient="index")
    got = [a for a in anomalies.detect(view, S({"anomalies": {"min_value_gold": 0}}), {}, bw, None, 0, "2026-11-29")
           if a["type"] == "cross_house"]
    assert [a["item"] for a in got] == [2]
    assert "47% under" in got[0]["headline"] or "50% under" in got[0]["headline"], got[0]["headline"]
    assert "cheaper" not in got[0]["headline"]


def test_a_spike_above_what_a_merchant_sells_it_for_is_not_an_alert():
    """Nov 29: "Skinning Knife spiked to 400.0x its 7-day median ... You hold 1: list some now" led his plan. A
    merchant sells the knife for 10c, so a listing above that is nobody's price. Recipes keep their alerts (many are
    sold by one merchant in one place), and so does a good that is still under the merchant's price."""
    row = dict(mkt=4000, d5=3, qty=12, qty_med=40, vendor_sell=2, min_b50=10, b50=10, data_quality="good", named=True, sold_day_lo=1.0)
    view = pd.DataFrame.from_dict({
        7005: dict(row, name="Skinning Knife", min=4000, tags=["curated"]),
        6325: dict(row, name="Recipe: Brilliant Smallfish", min=4000, tags=["curated", "recipe"]),
        2320: dict(row, name="Coarse Thread", min=8, min_b50=2, b50=2, tags=["curated"]),
    }, orient="index")
    shop = {"7005": 10, "6325": 40, "2320": 10}
    S_ = S({"anomalies": {"min_value_gold": 0}})
    before = {a["item"] for a in anomalies.detect(view, S_, {7005: 1}, None, None, 0, "2026-11-29") if a["type"] == "spike"}
    after = {a["item"] for a in anomalies.detect(view, S_, {7005: 1}, None, None, 0, "2026-11-29", merchant=shop) if a["type"] == "spike"}
    assert before == {7005, 6325, 2320} and after == {6325, 2320}


def test_a_few_units_under_the_merchants_price_are_not_a_wall_of_them():
    """Nov 30, 17:26 UTC: "Vibrant Plume listed under its vendor price ... about 1g 1s profit, no risk". The lowest
    listing was 8s 5c, a merchant pays 8s 25c, and 509 units stood within 5% of the lowest: the alert took all 509
    at 8s 5c. The cheapest 15% of the units averaged 8s 28c, so about four plumes were under the merchant's price
    and the wall behind them was above it. Only units surely under the line count, at the most they can cost."""
    plume = dict(name="Vibrant Plume", min=805, mkt=828, p10=828, p25=829, p50=829, d5=509, d10=549, d25=632, qty=674,
                 qty_med=500, vendor_sell=825, meta_source="api", sell_source="api", min_b50=832, b50=830,
                 data_quality="good", tags=["dmf_drop"], named=True, sold_day_lo=40.0)
    line = 825 * 0.98
    assert anomalies.cheap_units(pd.Series(plume), line) == (1, 805)             # something is there; no more is known
    s = S({"anomalies": {"min_value_gold": 2}})
    out = anomalies.detect(pd.DataFrame.from_dict({5117: plume}, orient="index"), s, {}, None, None, 0, "2026-11-30")
    assert not any(a["type"] == "vendor_arb" for a in out)                       # 20c is not an alert
    # a real wall under the line: the lowest listing 5% or more under it, every unit near it counts, at the low + 5%
    wall = dict(plume, min=700, mkt=702, p10=700, p25=705, p50=829)
    assert anomalies.cheap_units(pd.Series(wall), line) == (509, 735.0)
    arb = next(a for a in anomalies.detect(pd.DataFrame.from_dict({5117: wall}, orient="index"), s, {}, None, None, 0,
                                           "2026-11-30") if a["type"] == "vendor_arb")
    assert arb["numbers"]["units"] == 509 and arb["numbers"]["profit"] == (825 - 735) * 509
    assert "at least 509 units under it" in arb["detail"] and "4g 58s profit or more, no risk" in arb["action"]
    # between the two: a quarter of the units are listed under the line (their price says so), the low is not 5% under
    quarter = dict(plume, min=790, mkt=800, p10=795, p25=806, p50=829)
    assert anomalies.cheap_units(pd.Series(quarter), line) == (168, 806)        # a quarter of 674, at that price
    # only the market value is under the line: of the cheapest 15% (102 units) at least 102 x (808.5 - 800) / 18.5
    mean_only = dict(plume, min=790, mkt=800, p10=810, p25=829, p50=829)
    assert anomalies.cheap_units(pd.Series(mean_only), line) == (46, line)
    assert anomalies.cheap_units(pd.Series(dict(plume, min=830)), line) == (0, 0.0)


def test_unconfirmed_classic_vendor_prices_and_parked_stock_dont_make_headlines():
    view = pd.DataFrame.from_dict({
        19933: dict(name="Glowing Scorpid Blood", min=1188, mkt=1200, d5=298, qty=300, qty_med=300, vendor_sell=2080,
                    meta_source="wow-classic-items", sell_source=None, min_b50=1190, b50=1200, data_quality="good",
                    tags=[], named=True, sold_day_lo=10.0),
        6889: dict(name="Small Egg", min=230, mkt=354, d5=30, d25=30, d25_med=31, qty=4148, qty_med=900, vendor_sell=1,
                   meta_source="api", sell_source="api", min_b50=230, b50=300, data_quality="good", tags=["curated"],
                   named=True, sold_day_lo=50.0),
    }, orient="index")
    out = anomalies.detect(view, S({"anomalies": {"min_value_gold": 2}}), {}, None, None, 0, "2026-11-28")
    arb = next(a for a in out if a["type"] == "vendor_arb")
    assert arb["quiet"] and arb["worth"] == 0 and "unconfirmed" in arb["detail"]
    # 4,148 eggs listed against a usual 900, but only ~30 near the lowest price, as usual: no supply flood
    assert not any(a["type"] == "supply_surge" and a["item"] == 6889 for a in out)


def test_a_buyout_and_relist_is_named_as_one_sellers_price_and_a_ban_wave_is_not():
    """Nov 28, 10:26 UTC: about 2,300 Stonescale Eels bought from 1s 74c up and 1,174 relisted at 14s 80c, all new,
    one price; an hour later others were at 7s 22c. A ban wave also empties the book, but what is left is old."""
    from wowgold.analytics import market_view

    t0 = pd.Timestamp("2026-11-28T07:26Z")
    rows = []
    for h in range(5):
        ts = t0 + pd.Timedelta(hours=h)
        after = h >= 3
        # 13422: reset at h=3 (bought from the bottom, relisted at one price, all new), undercut at h=4
        eel = dict(n=198, qty=5263, min=174, p50=200, sold_lo=300, new_qty=400)
        if h == 3:
            eel = dict(n=29, qty=1174, min=1480, p50=1488, sold_lo=2329, new_qty=1174)
        elif h == 4:
            eel = dict(n=135, qty=4393, min=722, p50=999, sold_lo=0, new_qty=3266)
        # 3818: a ban wave: four in five listings gone at h=3, what is left is old (few new listings)
        leaf = dict(n=30 if after else 211, qty=400 if after else 2600, min=900 if after else 419, p50=950 if after else 480,
                    sold_lo=2200 if h == 3 else 100, new_qty=20)
        for item, x in ((13422, eel), (3818, leaf)):
            rows.append({"ts": ts, "item": item, "mkt": x["p50"], "p10": x["min"], "p25": x["p50"], "d5": 10, "d10": 20,
                         "d25": 50, "cost10": 10 * x["min"], "sold_hi": x["sold_lo"], "gap_h": 1.0, **x})
    v = market_view(pd.DataFrame(rows))
    assert v.loc[13422, "reset_min"] == 1480 and v.loc[13422, "reset_from"] == 174 and v.loc[13422, "reset_bought"] == 2329
    assert pd.isna(v.loc[3818, "reset_ts"])                                    # emptied, not relisted: no reset
    v["name"] = ["Stonescale Eel", "Fadeleaf"]
    v["min_b50"], v["b50"], v["qty_med"], v["data_quality"] = 174.0, 200.0, 5000.0, "good"
    v["tags"], v["named"] = [["curated"], ["curated"]], True
    out = anomalies.detect(v, S({"anomalies": {"min_value_gold": 2}}), {}, None, None, 0, "2026-11-28")
    eel = next(a for a in out if a["type"] == "spike" and a["item"] == 13422)
    assert eel["headline"] == "Stonescale Eel was bought out and relisted at 4.1x its 7-day median"
    assert eel["detail"].startswith("About 2,329 were bought from 1s 74c up 1 hour ago, then relisted at 14s 80c")
    assert eel["action"].startswith("Don't buy: this is one seller's price") and eel["numbers"]["reset"]
    leaf = next(a for a in out if a["type"] == "spike" and a["item"] == 3818)
    assert leaf["headline"].startswith("Fadeleaf spiked to") and not leaf["numbers"].get("reset")
    held = anomalies.detect(v, S({"anomalies": {"min_value_gold": 2}}), {13422: 40}, None, None, 0, "2026-11-28")
    assert next(a for a in held if a["item"] == 13422 and a["type"] == "spike")["action"] == (
        "You hold 40: list some now at 7s 22c (match the lowest) before others undercut it.")


def test_the_morning_brief_says_the_war_chest_waits_for_riding():
    plan = {"capital": {"play_money": {"budget": 50_000, "available": 0, "paused": {"until": "riding40"}}},
            "next10": {"steps": []}}
    text = P.discord_brief(plan, None)["embeds"][0]["description"]
    assert "War Chest opens after riding; the training dummy keeps learning." in text and "0c of 5g" not in text
    plan["capital"]["play_money"] = {"budget": 50_000, "available": 40_000}
    assert "War Chest (play money): 4g of 5g free" in P.discord_brief(plan, None)["embeds"][0]["description"]


def test_food_a_vendor_sells_is_kept_to_use_with_a_plain_reason():
    meta = {"class_id": 0, "subclass_id": 5, "name": "Bristle Whisker Catfish"}
    why = P.is_supply(4593, "Bristle Whisker Catfish", meta, 100.0, 37)
    assert why == "a vendor sells it for 1s: use it; selling it nets less than buying it back costs"
    assert P.is_supply(4593, "Bristle Whisker Catfish", meta, None, 37) != why


def test_faire_note_and_raid_prep_follow_the_evidence():
    from datetime import timedelta

    class E:
        def __init__(self, t, start):
            self.type, self.start, self.notes = t, start, ""
    dec7 = datetime(2026, 12, 7, 10, tzinfo=timezone.utc)
    note = P._prep_note(E("darkmoon_faire", dec7), 9)
    assert "Mulgore" in note and "Dec 8-9" in note and "1.8x" in note
    raid = P._prep_note(E("raid_unlock", dec7 + timedelta(days=2)), 11)
    assert "don't stock up early" in raid and "Dec 7-8" in raid


def test_scarce_bonuses_make_low_herbs_worth_picking():
    cfg = {"yields": {"herbs_per_node": 2.0, "nodes_per_10min": 5},
           "scarce": [{"name": "Frilled Lichen", "profession": "Herbalism", "from": ["Kingsblood"], "rate": 0.1, "rate_range": [0.04, 0.2]}],
           "loops": [{"profession": "Herbalism", "zone": "Stranglethorn Vale", "base": "Grom'gol", "levels": [30, 45], "herbs": ["Kingsblood"]}]}
    view = pd.DataFrame.from_dict({3356: dict(name="Kingsblood", mkt=140), 249399: dict(name="Frilled Lichen", mkt=3400)}, orient="index")
    meta = {3356: {"name": "Kingsblood"}, 249399: {"name": "Frilled Lichen"}}
    loops = farming.best_loops(cfg, view, meta, ["Herbalism"], {"Herbalism": {"skill": 140, "level": 37}}, 37)
    per_node = 2 * 140 * 0.95 + 0.1 * 3400 * 0.95
    assert loops and loops[0]["per10"] == round(per_node * 5) and "Frilled Lichen drops from 4-20%" in loops[0]["detail"]
    assert loops[0]["safe"] is False and "careful" in loops[0]["detail"]                  # mobs up to 45 at level 37


def test_training_prompt_until_the_next_rank_is_trained():
    cfg = {"ranks": [{"name": "Journeyman", "cap": 150, "level": 10, "skill": 50}, {"name": "Expert", "cap": 225, "level": 20, "skill": 125}]}
    inv = {"chars": {"Edgarr": {"name": "Edgarr", "level": 37, "professions": [{"name": "Herbalism", "rank": 140, "max": 150}]}}}
    t = farming.training_prompts(inv, cfg, {"Herbalism": [{"name": "Goldthorn"}]})
    assert t and t[0]["text"].startswith("Train Expert Herbalism") and "Goldthorn" in t[0]["text"]
    inv["chars"]["Edgarr"]["professions"][0]["max"] = 225                       # trained: the prompt goes away
    assert farming.training_prompts(inv, cfg) == []


def test_training_prompt_quotes_what_the_rank_opens_for_that_character_only():
    """Dec 19: the alt at Skinning 75/75 was told Journeyman "opens Black Dragonscale and Heavy Scorpid Scale", the
    main's next goods at 281 (they wait on level 55 zones, not on skill)."""
    cfg = {"ranks": [{"name": "Journeyman", "cap": 150, "level": 10, "skill": 50}, {"name": "Expert", "cap": 225, "level": 20, "skill": 125}]}
    inv = {"chars": {"Edgarr": {"name": "Edgarr", "level": 47, "professions": [{"name": "Skinning", "rank": 281, "max": 300}]},
                     "Glas": {"name": "Glas", "level": 16, "professions": [{"name": "Skinning", "rank": 75, "max": 75},
                                                                         {"name": "Tailoring", "rank": 148, "max": 150}]}}}
    nxt = {"Skinning": [{"name": "Black Dragonscale", "needs_skill": None, "needs_level": 55}],
           "Tailoring": [{"recipe": "Enchanter's Cowl", "product_name": "Enchanter's Cowl", "skill": 165},
                         {"recipe": "Robes of Arcana", "product_name": "Robes of Arcana", "skill": 150}]}
    reach = {"Skinning": {"skill": 281, "level": 47, "char": "Edgarr"}, "Tailoring": {"skill": 148, "level": 16, "char": "Glas"}}
    t = {x["profession"]: x["text"] for x in farming.training_prompts(inv, cfg, nxt, reach)}
    assert t["Skinning"] == "Train Journeyman Skinning next time you're in town: Glas is 75/75."
    assert t["Tailoring"] == "Expert Tailoring needs level 20 (Glas is 16): you're 148/150."
    inv["chars"]["Glas"]["level"] = 20                      # at 20: the recipe over the cap is named, the one at it is not
    t = {x["profession"]: x["text"] for x in farming.training_prompts(inv, cfg, nxt, reach)}
    assert t["Tailoring"].endswith("Glas is 148/150, and it opens Enchanter's Cowl.")


def test_mooncloth_road_says_where_it_is_blocked():
    from wowgold.leveling import blockers
    assert blockers(126, 250, 11) == [{"at": 150, "rank": "Expert", "level": 20}, {"at": 225, "rank": "Artisan", "level": 35}]
    assert blockers(126, 250, 40) == []


def test_sell_lines_say_how_long_to_list_and_what_the_deposit_risks():
    """Deposit = floor(vendor price x qty x 5% / 20% / 60%) for 2 / 8 / 24 h (Forever; 1c minimum). The longest
    listing whose deposit is at most a tenth of the price: 24 h at 6x vendor or more, 8 h at 2-6x, 2 h below."""
    assert [P.listing_hours(p, 100) for p in (650, 600, 599, 200, 199, 131)] == [24, 24, 8, 8, 2, 2]
    assert P.listing_hours(50, 0) == 24 and P.deposit(3, 0, 24) == 1          # no vendor price: a 1c deposit
    assert P.deposit(20, 97, 8) == 388                                         # floor(20 x 97 x 0.2)
    kit = next(x for x in _plan()["sell"] if x["name"] == "Thick Armor Kit")   # 1486c against a 1000c vendor price
    assert kit["hours"] == 2 and kit["deposit"] == 100
    assert "List for 2 h between 8 am and 4 pm (deposit 1s); at other times 8 h (deposit 4s)." in kit["why"]


def test_a_price_far_above_the_usual_low_is_not_counted_at_face_value():
    """Nov 30, 10:26 am: "Post 6 items: about 6g 97s". 4g 71s of it was one pair of Silk-threaded Trousers at
    4g 95s 99c, an hour after someone bought five pairs near 1g and relisted (lowest listing near 60s for two days),
    and 63s a Greater Adept's Robe at 66s 10c (34s for two days). The line keeps the price to match; the total counts
    the unit at 1.3x the usual lowest listing of the last day and the line says so, ahead of the study's sentence."""
    view = pd.DataFrame.from_dict({
        1929: dict(name="Silk-threaded Trousers", min=49599, mkt=49599, band_pos=0.9, sold_day_lo=19.0, vendor_sell=515,
                   vendor_buy=float("nan"), min_med_24h=6000.0, reset_from=9900.0, reset_age_h=1.0),
        6264: dict(name="Greater Adept's Robe", min=6610, mkt=6610, band_pos=0.9, sold_day_lo=41.0, vendor_sell=883,
                   vendor_buy=float("nan"), min_med_24h=3400.0),
        12977: dict(name="Magefist Gloves", min=9398, mkt=9500, band_pos=0.4, sold_day_lo=30.0, vendor_sell=355,
                    vendor_buy=float("nan"), min_med_24h=9500.0),
        4339: dict(name="Bolt of Mageweave", min=2724, mkt=2730, band_pos=0.7, sold_day_lo=5313.0, vendor_sell=250,
                   vendor_buy=float("nan")),                                   # no day of hourly lows, no week's either
    }, orient="index")
    pf = {"gold": 79182, "positions": [{"item": i, "name": view.loc[i, "name"], "qty": 1} for i in view.index]}
    plan = P.build_plan(SETTINGS, NOW, view, pd.DataFrame(), pf, [], [], [], [], [], [], [], NOW, meta={}, level=37)
    line = {x["name"]: x for x in plan["sell"]}
    trousers, robe = line["Silk-threaded Trousers"], line["Greater Adept's Robe"]
    assert trousers["price"] == 49599 and trousers["count"] == 7800            # the price to match stays on the line
    assert ("The price to match is 8.3x where the lowest listing stood most of the last day (60s): the total counts 78s. "
            "At 3x the usual low or more almost nothing sold where that was measured (seven houses, Nov 28 and 29). "
            "The lowest listing is one seller's relist: it stood near 99s an hour ago.") in trousers["why"]
    assert robe["price"] == 6610 and robe["count"] == 4420 and "1.9x" in robe["why"] and "almost nothing sold" not in robe["why"]
    assert "count" not in line["Magefist Gloves"] and "count" not in line["Bolt of Mageweave"]
    assert "The price to match" not in line["Magefist Gloves"]["why"]
    assert plan["sell_batch"]["gold"] == round((7800 + 4420 + 9398 + 2724) * 0.95)     # 2g 31s, not 6g 49s
    assert [x["name"] for x in plan["sell"]][:2] == ["Magefist Gloves", "Silk-threaded Trousers"]   # by what it counts
    step = P.next10(plan)["steps"][0]
    assert step["gold"] == plan["sell_batch"]["gold"] and "about 2g 31s" in step["detail"]
    # the week's median low stands in where a day of hourly lows is missing; within 1.3x of it nothing changes
    assert P._count_on(pd.Series({"min_b50": 100.0}), 131.0) == (130.0, 100.0)
    assert P._count_on(pd.Series({"min_b50": 100.0}), 130.0) is None and P._count_on(pd.Series({"min": 500}), 500.0) is None
    one = P.build_plan(SETTINGS, NOW, view.loc[[1929]], pd.DataFrame(), {"gold": 79182, "positions": pf["positions"][:1]},
                       [], [], [], [], [], [], [], NOW, meta={}, level=37)
    assert "×1 at 4g 95s, counted at 78s: about 74s 10c after the cut." in P.next10(one)["steps"][0]["detail"]


def test_the_merchant_threshold_is_a_setting_and_dumps_are_matched_not_undercut():
    s = S(dict(SETTINGS, selling={"vendor_below_x": 1.5}))
    plan = P.build_plan(s, NOW, _view(), pd.DataFrame(), _portfolio(), [], [], [], [], [], [], [], NOW, meta=META, level=37)
    kinds = {x["name"]: x["kind"] for x in plan["sell"] + plan["small_stuff"]}
    assert kinds["Thick Armor Kit"] == "vendor"                                # 1.49x vendor < 1.5x: the merchant
    few = {"min_b25": 1400, "d5": 2, "sold_day_lo": 30.0}                     # a few units at the low
    assert P._post_price(pd.Series({"min": 1190, **few})) == 1190              # 15% under the low is still the low
    assert P._post_price(pd.Series({"min": 1189, **few})) == 1400              # a small dump: match the normal low
    assert P._post_price(pd.Series({"min": 1189, **few, "d5": 300})) == 1189   # a wall at the low is the market
    assert P._post_price(pd.Series({"min": 1189, "b25": 1400, "d5": 2})) == 1189   # the typical band isn't the low


def test_an_open_wager_on_what_you_hold_is_held_for_its_target_not_sold():
    """Nov 28: the plan's first step was "post your 80 Small Eggs at 1s 90c" (below the 1s 85c he had just paid) while
    the egg wager he bought them for aimed at 4s 50c by Dec 23. An open bet is held until its target or its date."""
    egg = dict(name="Small Egg", min=190, mkt=280, b25=200, band_pos=0.7, sold_day_lo=float("nan"), vendor_sell=4,
               vendor_buy=float("nan"))
    view = pd.concat([_view(), pd.DataFrame.from_dict({6889: egg}, orient="index")])
    pf = _portfolio()
    pf["positions"].append({"item": 6889, "name": "Small Egg", "qty": 80})
    auto = [{"item": 6889, "suggestion": "scout:winter-veil-small-egg:2026-11-27", "target": 450, "qty": 80, "entry": 185,
             "target_date": "2026-12-23T23:59:00+00:00"}]

    def plan(auto_bets=(), placed=None):
        return P.build_plan(SETTINGS, NOW, view, pd.DataFrame(), pf, [], [], [], [], list(auto_bets), [], [], NOW,
                            meta=META, level=37, placed=placed)

    p = plan(auto)
    assert all(x["item"] != 6889 for x in p["sell"] + p["small_stuff"])
    hold = next(x for x in p["hold"] if x["item"] == 6889)
    assert hold["qty"] == 80 and hold["until"].startswith("2026-12-23")
    assert hold["why"] == ("Your wager (80, paid 1s 85c each): hold for 4s 50c by Dec 23 (the lowest listing is 1s 90c "
                           "now). List them at that price when you log in: 24 hours costs 1s 92c in deposit (back if "
                           "they sell) and catches a spike while you're away.")
    assert "Small Egg" not in str(P.next10(p)["steps"])
    # a wager you placed in the addon or Discord counts too (eggs you already had)
    card = {"id": "event:6889:2026-11-27", "item": 6889, "target": 624, "by": "2026-12-17", "decision": "placed"}
    assert "hold for 6s 24c by Dec 17" in next(x for x in plan(placed=[card])["hold"] if x["item"] == 6889)["why"]
    assert any(x["item"] == 6889 for x in plan(placed=[dict(card, decision="skipped")])["sell"])
    # past its date the bet is over and the usual sell logic runs; at its target it sells (as before)
    assert any(x["item"] == 6889 for x in plan([dict(auto[0], target_date="2026-11-27T23:59:00+00:00")])["sell"])
    hit = next(x for x in plan([dict(auto[0], target=180)])["sell"] if x["item"] == 6889)
    assert hit["kind"] == "bet target hit"


def test_a_wager_is_held_for_the_nearest_estimate_above_what_he_paid_and_says_the_card_he_placed():
    """Nov 28 reevaluation: he placed the egg card at "15% chance of 10s 66c by Dec 22" and bought 80 for 1g 48s 46c.
    Today's cards for the same thesis say 17% of 9s 17c by Dec 17 and 55% of 4s 50c by Dec 23. The plan holds for the
    nearest of them that pays, says its chance, and says what the card he placed aimed at."""
    egg = dict(name="Small Egg", min=254, mkt=282, b25=200, band_pos=0.7, sold_day_lo=float("nan"), vendor_sell=4,
               vendor_buy=float("nan"))
    view = pd.concat([_view(), pd.DataFrame.from_dict({6889: egg}, orient="index")])
    pf = _portfolio()
    pf["positions"].append({"item": 6889, "name": "Small Egg", "qty": 80})
    bet = {"item": 6889, "name": "Small Egg", "suggestion": "event:6889:2026-11-28", "kind": "event", "target": 1066,
           "qty": 80, "qty_bought": 80, "entry": 186, "cost": 14846, "target_date": "2026-12-22", "p_hit": 0.154,
           "terms": "placed", "status": "open"}
    est = [{"id": "event:6889:2026-11-28", "item": 6889, "kind": "event", "target": 917, "by": "2026-12-17", "p_hit": 0.168},
           {"id": "scout:6889", "item": 6889, "kind": "scout", "target": 450, "by": "2026-12-23", "p_hit": 0.548}]

    def hold(estimates):
        p = P.build_plan(SETTINGS, NOW, view, pd.DataFrame(), pf, [], [], [], [], [bet], [], [], NOW, meta=META, level=37,
                         estimates=estimates)
        assert p["capital"]["play_money"]["exposure"] in (0, 14846)       # never 80 x a rounded unit price
        return next(x for x in p["hold"] if x["item"] == 6889)

    h = hold(est)
    # a card's chance assumes a listing waiting at the price; he logs in ten minutes a day, so the plan says to keep
    # one up when a day of it is cheap (80 eggs: 60% of 4c x 80 = 1s 92c for 24 hours, under 1% of the 3g 42s sale)
    assert h["why"] == ("Your wager (80, paid 1s 86c each): hold for 4s 50c by Dec 23, today's estimate (55%) (the lowest "
                        "listing is 2s 54c now). List them at that price when you log in: 24 hours costs 1s 92c in deposit "
                        "(back if they sell) and catches a spike while you're away. The card you placed aimed at 10s 66c "
                        "by Dec 22, a 15% chance then. Today's other estimate: 9s 17c by Dec 17 (17%).")
    assert h["until"].startswith("2026-12-23")
    # a dear deposit (500 shells: 30s a day against a 4g 18s sale) or a target under what he paid: no standing listing
    assert P.standing_listing({"target": 88, "each": 46.0}, 500, 0.05, 10, 10) is None
    assert P.standing_listing({"target": 450, "each": 185.6}, 80, 0.05, 4, 25) == 192
    assert P.standing_listing({"target": 190, "each": 185.6}, 80, 0.05, 4, 25) is None
    assert P.standing_listing({"target": 450}, 80, 0.05, 4, 25) is None and P.standing_listing({"target": 450, "each": 185.6}, 80, 0.05, 4, None) is None
    # an estimate under what he paid after the cut is no target (1s 90c nets 1s 80c against 1s 86c paid)
    low = hold([dict(est[1], target=190)])
    assert low["why"].startswith("Your wager (80, paid 1s 86c each): hold for 10s 66c by Dec 22 (the lowest listing")
    # nor is a card of another kind (a swing on the same item is another thesis)
    assert "hold for 10s 66c by Dec 22" in hold([dict(est[1], kind="swing")])["why"]
    # with no estimates today the card he placed stands
    assert "hold for 10s 66c by Dec 22" in hold(None)["why"]


def test_the_headline_counts_what_the_page_shows():
    assert P.headline_of({"sell": [1], "alerts": [1]}) == "1 to sell, 0 to buy, 0 cooldowns, 1 alert"
    assert P.headline_of({}) == "0 to sell, 0 to buy, 0 cooldowns, 0 alerts"


def test_the_headline_and_the_minutes_count_the_buys_the_cards_give():
    """The War Chest's first day, rehearsed (Dec 6): three wagers and a long shot to buy read "3 to buy" over the
    game's "Buy today 4", and the minutes still counted the bet generator's four buys when the cards gave two."""
    plan = {"sell": [1], "sell_batch": {"clears": True, "minutes": 7}, "craft": [1],
            "buy": [{"name": "A"}, {"name": "B"}, {"name": "C"}], "wild": [{"name": "D"}]}
    assert P.headline_of(plan) == "1 to sell, 4 to buy, 1 cooldowns, 0 alerts"
    assert P.errand_minutes(plan) == round(2 + 7 + 4 * 1.5 + 1)
    assert P.errand_minutes(dict(plan, buy=[], wild=[])) == 10
    assert P.errand_minutes({"sell_batch": {"clears": False, "minutes": 7}}) == 2      # a trip under the floor isn't made
    assert P.errand_minutes({}) == 2


def test_a_wager_hold_says_when_todays_forecast_falls_short_of_its_target():
    """Thorium Shells: the auto-linked bet aims at 1s 23c by Dec 8 (from a suggestion that read a stale forecast
    level as today's price); today's forecast is +16% from its own level. The hold line says the target looks out of
    reach instead of silently holding for it."""
    shells = dict(name="Thorium Shells", min=30, mkt=46, b25=35, band_pos=0.4, sold_day_lo=float("nan"), vendor_sell=1,
                  vendor_buy=float("nan"))
    view = pd.concat([_view(), pd.DataFrame.from_dict({15997: shells}, orient="index")])
    pf = _portfolio()
    pf["positions"].append({"item": 15997, "name": "Thorium Shells", "qty": 500})
    auto = [{"item": 15997, "suggestion": "event:15997:2026-11-28", "target": 123, "qty": 500, "entry": 46,
             "target_date": "2026-12-08T15:00:00+00:00"}]
    fc = pd.DataFrame({"level": [71.0], "best_median": [82.0], "best_target": ["2026-12-08T15:00:00+00:00"],
                       "best_event_part": [0.2], "best_drift_part": [0.0]}, index=[15997])
    p = P.build_plan(SETTINGS, NOW, view, fc, pf, [], [], [], [], auto, [], [], NOW, meta=META, level=37)
    hold = next(x for x in p["hold"] if x["item"] == 15997)
    assert "hold for 1s 23c by Dec 8" in hold["why"] and "only reaches about 35c" in hold["why"] and hold["short"]


def test_two_wagers_on_one_item_hold_for_the_nearer_target_and_name_the_other():
    egg = dict(name="Small Egg", min=150, mkt=280, b25=200, band_pos=0.7, sold_day_lo=float("nan"), vendor_sell=4,
               vendor_buy=float("nan"))
    view = pd.concat([_view(), pd.DataFrame.from_dict({6889: egg}, orient="index")])
    pf = _portfolio()
    pf["positions"].append({"item": 6889, "name": "Small Egg", "qty": 80})
    auto = [{"item": 6889, "suggestion": "scout:winter-veil-small-egg:2026-11-27", "target": 450, "qty": 80, "entry": 185,
             "target_date": "2026-12-23T23:59:00+00:00"}]
    card = {"id": "event:6889:2026-11-27", "item": 6889, "target": 551, "by": "2026-12-17", "decision": "placed"}
    p = P.build_plan(SETTINGS, NOW, view, pd.DataFrame(), pf, [], [], [], [], auto, [], [], NOW, meta=META, level=37,
                     placed=[card])
    hold = next(x for x in p["hold"] if x["item"] == 6889)
    assert hold["why"].startswith("Your wager (80, paid 1s 85c each): hold for 4s 50c by Dec 23")
    assert "Your other wager on it aims at 5s 51c by Dec 17" in hold["why"]
    hit = P.build_plan(SETTINGS, NOW, view.assign(min=view["min"].where(view.index != 6889, 460)), pd.DataFrame(), pf,
                       [], [], [], [], auto, [], [], NOW, meta=META, level=37, placed=[card])
    assert any(x["item"] == 6889 and x["kind"] == "bet target hit" for x in hit["sell"])   # the first target reached


def test_a_reissued_card_he_already_bought_into_keeps_the_target_he_bought_for():
    """His 500 Thorium Shells (46c each) are linked to the event card `event:15997:2026-11-28` (1s 23c by Dec 8), and he
    placed that card in the addon. A placed decision follows the card when it is re-issued under a new day's id; the
    re-issue is priced from today's lowest listing (here 38c). It is the same wager, not a nearer second one: the plan
    must not sell his 500 shells at 40c (38c after the cut, under the 46c he paid) as "target reached"."""
    shells = dict(name="Thorium Shells", min=40, mkt=46, b25=35, band_pos=0.4, sold_day_lo=float("nan"), vendor_sell=1,
                  vendor_buy=float("nan"))
    view = pd.concat([_view(), pd.DataFrame.from_dict({15997: shells}, orient="index")])
    pf = _portfolio()
    pf["positions"].append({"item": 15997, "name": "Thorium Shells", "qty": 500})
    auto = [{"item": 15997, "suggestion": "event:15997:2026-11-28", "target": 123, "qty": 500, "entry": 46,
             "target_date": "2026-12-08T15:00:00+00:00"}]
    reissued = {"id": "event:15997:2026-11-29", "item": 15997, "target": 38, "by": "2026-12-08", "decision": "placed"}
    p = P.build_plan(SETTINGS, NOW, view, pd.DataFrame(), pf, [], [], [], [], auto, [], [], NOW, meta=META, level=37,
                     placed=[reissued])
    assert not [x for x in p["sell"] + p["small_stuff"] if x["item"] == 15997]
    hold = next(x for x in p["hold"] if x["item"] == 15997)
    assert hold["qty"] == 500 and hold["why"].startswith("Your wager (500, paid 46c each): hold for 1s 23c by Dec 8")
    assert "other wager" not in hold["why"]
    # a placed card on a different wager for the same item is still a second wager (the eggs: scout + event)
    other = dict(reissued, id="swing:15997:2026-11-29", target=150)
    p = P.build_plan(SETTINGS, NOW, view, pd.DataFrame(), pf, [], [], [], [], auto, [], [], NOW, meta=META, level=37,
                     placed=[other])
    assert "Your other wager on it aims at 1s 50c" in next(x for x in p["hold"] if x["item"] == 15997)["why"]


def test_the_walk_gets_its_own_line_with_where_to_fish():
    """He fishes from his phone on walks, yet "Your next 10 minutes" never said where: only herbs and skins got a step."""
    spot = {"zone": "The Barrens", "where": "the oases", "base": "The Crossroads", "per10": 2118, "per_cast": 71,
            "getaways": False, "lure": None, "fish": [{"item": 6522, "name": "Deviate Fish", "price": 164, "share": 0.3},
                                   {"item": 6291, "name": "Raw Brilliant Smallfish", "price": 90, "share": 0.13}]}
    st = P.walk_step({"spot": spot, "measured": [], "logged_casts": 0})
    assert st["kind"] == "fish" and st["minutes"] == 0 and st["gold"] is None
    assert st["title"] == "On your walk: fish the oases in The Barrens (about 21s 18c per 10 minutes)"
    assert st["detail"] == ("From The Crossroads. For Deviate Fish (1s 64c) and Raw Brilliant Smallfish (90c). An estimate "
                            "from catch tables: the addon now logs your catches, so this becomes your own numbers.")
    assert [i["item"] for i in st["items"]] == [6522, 6291]
    # a lure, a fish worth cooking, and a long way there are all said
    docks = dict(spot, zone="Tanaris", where="the docks of Steamwheedle Port", base="Gadgetzan", per10=2010,
                 lure={"name": "Bright Baubles", "bonus": 75, "cost": 250}, travel="A long run at 37.",
                 fish=[{"item": 13754, "name": "Raw Glossy Mightfish", "price": 361, "share": 0.08, "cook": "Cooked Glossy Mightfish"}])
    d = P.walk_step({"spot": docks, "logged_casts": 12})["detail"]
    assert "Raw Glossy Mightfish (3s 61c, cooked as Cooked Glossy Mightfish)" in d and "Put Bright Baubles on your pole (+75)" in d
    assert "A long run at 37." in d and d.endswith("your own log has 12 casts so far.")
    # with the flight path the way there is a flight, and the long run is not mentioned
    d = P.walk_step({"spot": dict(docks, travel=None, flight="Gadgetzan")})["detail"]
    assert d.startswith("Fly to Gadgetzan and run to the water; log out there and your next walk starts on the spot. For Raw")
    assert "long run" not in d and "From Gadgetzan" not in d
    # a water he has measured himself wins when it pays more (60 casts or more)
    mine = {"zone": "The Barrens", "where": "Lushwater Oasis", "casts": 140, "pace": 22.5, "per10": 3100,
            "fish": [{"name": "Deviate Fish"}]}
    st = P.walk_step({"spot": spot, "measured": [mine], "logged_casts": 140})
    assert st["title"] == "On your walk: fish Lushwater Oasis in The Barrens (about 31s per 10 minutes)"
    assert st["detail"] == "Measured from your own 140 casts there: 22.5 catches per 10 minutes, mostly worth it for Deviate Fish."
    assert P.walk_step({"spot": spot, "measured": [dict(mine, casts=30)]})["title"].startswith("On your walk: fish the oases")
    assert P.walk_step(None) is None and P.walk_step({"spot": None}) is None
    # he walks for an hour (owner.walk_minutes): the line says what the walk pays, not only ten minutes
    assert P.walk_step({"spot": spot, "walk_minutes": 60})["title"] == (
        "On your walk: fish the oases in The Barrens (about 21s 18c per 10 minutes, 1g 27s in your hour)")
    assert "1g 5s in your 50 minutes" in P.walk_step({"spot": spot, "walk_minutes": 50})["title"]
    # the old four-spot table never headlines (its value is the average of two named fish)
    assert P.walk_step({"spot": {"zone": "Desolace", "base": "Shadowprey Village", "per10": 869, "fish": []}}) is None
    # it rides along after the two steps and before riding, taking no minutes
    farm = {"loops": [{"safe": True, "title": "Herb Grave Moss in Desolace", "detail": "x", "minutes": 8, "gold": 3400,
                       "profession": "Herbalism"}], "fishing": {"spot": spot}}
    n10 = P.next10({"capital": {"gold": 101834, "reserve_goal": {"name": "Riding", "gold": 900000}}, "farm": farm})
    assert [s["kind"] for s in n10["steps"]] == ["farm", "fish", "riding"] and n10["minutes"] == 8



def test_a_farm_step_names_only_the_farming_characters_cap():
    """Dec 16: the main at Skinning 279 was told "Your Skinning is capped at 75" from the level-16 alt's 75/75."""
    loop = {"safe": True, "title": "Skin beasts", "detail": "x.", "minutes": 8, "gold": 3300, "profession": "Skinning"}
    alt = {"char": "Glas", "profession": "Skinning", "rank": 75, "cap": 75, "text": "Train Journeyman Skinning."}
    farm = {"loops": [loop], "training": [alt], "reach": {"Skinning": {"char": "Edgarr", "skill": 279}}}
    step = P.next10({"capital": {"gold": 100}, "farm": farm})["steps"][0]
    assert step["kind"] == "farm" and "capped" not in step["detail"]
    farm["reach"]["Skinning"]["char"] = "Glas"
    step = P.next10({"capital": {"gold": 100}, "farm": farm})["steps"][0]
    assert "Your Skinning is capped at 75" in step["detail"]

def test_goods_he_bought_to_resell_are_not_supplies():
    """Dec 5: Craftsman's Writs bought Dec 1 sit in the plan's "kept" list as a recent purchase; their spike is his to
    sell into (the owner: "a great alert"), so only tools and consumables count as supplies."""
    kept = [{"item": 264121, "bought": True, "why": "you bought it on Dec 1"}, {"item": 7005, "why": "a tool you use"}]
    assert P.supplies(kept) == {7005}


def test_a_wager_on_something_he_could_use_is_goods_and_the_rest_stays_a_supply():
    """Dec 6: Scroll of Intellect III (a swing wager, 8 held) and Filet of Redgill (a long shot, 31 held) read "you can
    use it at your level", so the plan said nothing about selling them and the Bags page counted them as supplies. A
    wager's units are goods: at its target they are a sell line, and only what he holds beyond them is a supply."""
    bet = {"suggestion": "swing:2459:2026-11-20", "kind": "swing", "item": 2459, "qty": 4, "cost": 1200, "target": 450,
           "target_date": "2026-12-05", "status": "open"}

    def plan(auto, manual=(), **kw):
        return P.build_plan(SETTINGS, NOW, _view(), pd.DataFrame(), _portfolio(), [], [], [], list(manual), auto, [], [],
                            NOW, meta=META, level=37, **kw)

    p = plan([bet])                                     # 6 Swiftness Potions held, 4 of them the wager's; lowest 5s
    kept = {x["name"]: x for x in p["kept"]}
    assert kept["Swiftness Potion"]["qty"] == 2 and kept["Swiftness Potion"]["wager"] == 4
    hit = {x["name"]: x for x in p["sell"] + p["small_stuff"]}["Swiftness Potion"]
    assert hit["kind"] == "bet target hit" and hit["qty"] == 4
    assert 2459 not in P.supplies(p["kept"]) and 1645 in P.supplies(p["kept"])
    whole = plan([dict(bet, qty=10)])                   # a wager of every unit he holds: nothing of it is a supply
    assert "Swiftness Potion" not in {x["name"] for x in whole["kept"]}
    closing = plan([dict(bet, exit="2026-12-06", target=900)])     # one he is closing sells at today's price
    assert {x["name"]: x["kind"] for x in closing["sell"] + closing["small_stuff"]}["Swiftness Potion"] == "wager exit"
    by_hand = plan([], [{"id": "b1", "item_id": 2459, "target_copper": 450, "qty": 3, "status": "open"}])
    assert {x["name"]: x["qty"] for x in by_hand["kept"]}["Swiftness Potion"] == 3
    # a card he placed and never bought into holds nothing: all six are still his to drink
    placed = [{"id": "swing:2459:2026-11-27", "decision": "placed", "item": 2459, "target": 450, "by": "2026-12-05"}]
    assert {x["name"]: x["qty"] for x in plan([], placed=placed)["kept"]}["Swiftness Potion"] == 6


def test_soulbound_bind_on_pickup_and_quest_items_are_not_his_to_sell():
    """Dec 4: Sage's Stave (bind on equip, worn) in his bags made a spike alert to sell it. Soulbound units (the
    addon's `bound`), bind-on-pickup and quest items are left out of what he can sell; bind-on-equip gear the addon
    has not read binding for is marked, and the alert step leaves it out."""
    from wowgold import ledger
    meta = {15934: {"binding": "ON_EQUIP", "equippable": True}, 6948: {"binding": "ON_ACQUIRE"},
            9: {"binding": "QUEST"}, 2589: {}}
    old = {"chars": {"a": {"name": "Edgarr", "bags": {"items": {"15934": 1, "6948": 1, "9": 3, "2589": 20}}}}}
    h = ledger.holdings(old, meta, sellable=True)
    assert set(h["item"]) == {15934, 2589} and bool(h.set_index("item").loc[15934, "bound_unknown"])
    new = {"chars": {"a": {"name": "Edgarr", "bags": {"items": {"15934": 1, "2589": 20}, "bound": {"15934": 1}}}}}
    h = ledger.holdings(new, meta, sellable=True)
    assert list(h["item"]) == [2589] and not h["bound_unknown"].any()
    assert len(ledger.holdings(old)) == 4          # everything he holds, for wagers and the bag count


def test_the_sync_keeps_what_the_addon_says_is_soulbound():
    from wowgold import ledger
    merged = {}
    ledger._merge_char(merged, {"name": "Edgarr", "bags": {"at": 5, "items": {"15934": 1, "2589": 4}, "bound": {"15934": 1},
                                                           "boundv": 1}})
    assert merged["bags"]["bound"] == {"15934": 1}
    merged = {}
    ledger._merge_char(merged, {"name": "Edgarr", "bags": {"at": 5, "items": {"15934": 1}, "bound": [], "boundv": 1}})
    assert merged["bags"]["bound"] == {}          # an empty Lua table: read, and nothing bound
    merged = {}
    ledger._merge_char(merged, {"name": "Edgarr", "bags": {"at": 5, "items": {"15934": 1}}})
    assert "bound" not in merged["bags"]          # an older addon: not known


def test_selling_what_he_holds_into_a_spike_has_the_lower_floor():
    """Owner, Dec 5: spikes on stock he holds alert from 50s (the Craftsman's Writ alert, about 50s, was "a great
    alert"); everything else keeps the 1g floor."""
    writ = {"type": "spike", "item": 264121, "headline": "Craftsman's Writ spiked", "action": "x", "severity": 1.0,
            "numbers": {"min": 666, "median": 35, "held": 18, "sold_day": 36}}
    flip = {"type": "vendor_arb", "item": 5, "headline": "Flip", "action": "y", "severity": 0.9, "numbers": {"profit": 6000}}
    loud, quiet = P.split_alerts([writ, flip], set(), floor=10_000, held_floor=5_000)
    assert [a["headline"] for a in loud] == ["Craftsman's Writ spiked"] and [a["headline"] for a in quiet] == ["Flip"]
    # the Dec 5 writ alert itself (3s 33c against 35c, 18 held) said about 51s; three hours on the lowest was 1s 99c
    # and none had sold at the spike. Counted at what a spike keeps three hours on, it is about 22s: a quiet line
    writ["numbers"]["min"] = 333
    loud, quiet = P.split_alerts([writ], set(), floor=10_000, held_floor=5_000)
    assert not loud and quiet[0]["worth"] == int(18 * (0.5 * 333 - 35) * 0.95)
    cfg = type("S", (), {"get": staticmethod(lambda k, d=None: {"alerts.floor_held_gold": {1: 0.5, 60: 5.0}}.get(k, d))})()
    assert P.alert_floor(cfg, 39, "alerts.floor_held_gold") == 5_000 and P.alert_floor(cfg, 60, "alerts.floor_held_gold") == 50_000


def test_leveling_mode_until_60_keeps_buy_ideas_off_his_phone():
    """Owner, Dec 5 ("keep pushing forward" on the Dec 4 plan): until 60 Discord stays nearly silent. Buy-side ideas
    (crashes, Blackwater, the Black Market) are quiet lines even once the War Chest opens; flips and selling what he
    holds still pass the floor."""
    get = lambda table: type("S", (), {"get": staticmethod(lambda k, d=None: table.get(k, d))})()   # noqa: E731
    assert P.alert_mode(get({}), 39) == "leveling" and P.alert_mode(get({}), 60) == "gold"
    assert P.alert_mode(get({}), None) == "leveling"
    assert P.alert_mode(get({"alerts.mode": "gold"}), 39) == "gold"
    assert P.alert_mode(get({"alerts.mode": "leveling"}), 60) == "leveling"
    assert P.alert_mode(get({"alerts.gold_level": 45}), 45) == "gold"
    crash = {"type": "crash", "item": 6, "headline": "Crash", "action": "z", "severity": 0.8,
             "numbers": {"gain_per_unit": 3000, "units": 5}}
    bw = {"type": "cross_house", "item": 7, "headline": "Blackwater", "action": "z", "severity": 0.8, "worth": 30_000}
    flip = {"type": "vendor_arb", "item": 5, "headline": "Flip", "action": "y", "severity": 0.9, "numbers": {"profit": 25_000}}
    sell = {"type": "spike", "item": 3, "headline": "Dye spiked", "action": "x", "severity": 0.9,
            "numbers": {"min": 30_000, "median": 9_000, "held": 7, "sold_day": 40}}
    loud, _ = P.split_alerts([crash, bw, flip, sell], set(), paused=False)
    assert {a["headline"] for a in loud} == {"Crash", "Blackwater", "Flip", "Dye spiked"}       # gold mode, War Chest open
    loud, quiet = P.split_alerts([crash, bw, flip, sell], set(), paused=False, leveling=True)
    assert {a["headline"] for a in loud} == {"Flip", "Dye spiked"} and {a["headline"] for a in quiet} == {"Crash", "Blackwater"}


def test_the_brief_leaves_out_wagers_in_leveling_mode():
    plan = {"capital": {"play_money": {"budget": 50_000, "available": 40_000}}, "next10": {"steps": []},
            "buy": [{"name": "Peacebloom", "qty": 20, "max_price": 1250, "target": 1500}]}
    names = lambda p: [f["name"] for f in P.discord_brief(p, None)["embeds"][0]["fields"]]   # noqa: E731
    assert "Wagers you'd stake (optional)" in names(plan)
    assert "Wagers you'd stake (optional)" not in names(dict(plan, alert_mode="leveling"))


def test_a_target_hit_reaches_him_only_when_selling_clears_the_floor(tmp_path):
    """Dec 4: "Sell target hit: Mageweave Cloth" for 4 units at about half a silver under what he paid. The plan's
    target line now carries what selling makes over the cost; under the floor for selling what he holds it stays a
    line in the plan."""
    from wowgold import alerts
    from wowgold.store import Store

    class D(alerts.Discord):
        sent: list = []

        @property
        def enabled(self):
            return True

        def post(self, payload):
            self.sent.append(payload)
            return True

    d = D(Store(tmp_path / "d", tmp_path / "c"), {}, webhook="https://example.invalid/hook")
    lines = [{"item": 4338, "name": "Mageweave Cloth", "qty": 4, "price": 470, "kind": "bet target hit", "why": "x", "gain": -50},
             {"item": 5, "name": "Small Egg", "qty": 80, "price": 449, "kind": "bet target hit", "why": "y", "gain": 19_000}]
    assert d.targets_hit(lines, 5_000) == 1 and "Small Egg" in d.sent[0]["embeds"][0]["title"]


def _trip_plan(qty: dict[int, int], level=39, settings=SETTINGS, flips=None):
    """Cloth, leather and a stack a merchant pays more for, like his bags on Dec 5."""
    rows = {
        1: dict(name="Cerulean Dye", min=9494, mkt=9500, band_pos=0.7, sold_day_lo=float("nan"), vendor_sell=100),
        2: dict(name="Bolt of Silk Cloth", min=839, mkt=840, band_pos=0.7, sold_day_lo=float("nan"), vendor_sell=100),
        3: dict(name="Abandoned Leggings", min=12000, mkt=12000, band_pos=0.7, sold_day_lo=float("nan"), vendor_sell=900),
        4: dict(name="Spider's Silk", min=1219, mkt=1220, band_pos=0.7, sold_day_lo=float("nan"), vendor_sell=100),
        5: dict(name="Heavy Leather", min=225, mkt=225, band_pos=0.7, sold_day_lo=float("nan"), vendor_sell=25),
        6: dict(name="Bolt of Woolen Cloth", min=510, mkt=510, band_pos=0.7, sold_day_lo=float("nan"), vendor_sell=40),
        7: dict(name="Light Leather", min=40, mkt=40, band_pos=0.7, sold_day_lo=float("nan"), vendor_sell=5),
        8: dict(name="Linen Cloth", min=20, mkt=20, band_pos=0.7, sold_day_lo=float("nan"), vendor_sell=1),
        9: dict(name="Silk Cloth", min=120, mkt=125, band_pos=0.7, sold_day_lo=float("nan"), vendor_sell=150),
        10: dict(name="Boar Ribs", min=295, mkt=295, band_pos=0.7, sold_day_lo=float("nan"), vendor_sell=20),
    }
    view = pd.DataFrame.from_dict({i: r for i, r in rows.items() if i in qty}, orient="index").assign(vendor_buy=float("nan"))
    pf = {"gold": 144739, "positions": [{"item": i, "name": rows[i]["name"], "qty": q} for i, q in qty.items()]}
    meta = {i: {"class_id": 7} for i in qty}
    plan = P.build_plan(settings, NOW, view, pd.DataFrame(), pf, [], [], [], [], [], [], [], NOW, meta=meta, level=level)
    plan["flips"] = flips or []
    return plan


def test_one_floor_per_town_trip_and_every_line_rides_along():
    """Dec 5: the plan listed the six biggest sells and dropped 14 lines worth 3g 47s, 109 Silk Cloth a merchant
    pays 1g 64s for among them. The floor now applies to the trip: every line from 3s up joins it, the most gold
    first, and the short surfaces name six and say how many more."""
    plan = _trip_plan({1: 7, 2: 29, 3: 1, 4: 8, 5: 16, 6: 7, 7: 52, 8: 43, 9: 109, 10: 1})
    names = [x["name"] for x in plan["sell"]]
    assert len(names) == 9 and names[:5] == ["Cerulean Dye", "Bolt of Silk Cloth", "Silk Cloth", "Abandoned Leggings",
                                             "Spider's Silk"]
    assert plan["sell"][2]["kind"] == "vendor" and [x["name"] for x in plan["small_stuff"]] == ["Boar Ribs"]   # 2s 95c
    b = plan["sell_batch"]
    worth = 7 * 9494 + 29 * 839 + 12000 + 8 * 1219 + 16 * 225 + 7 * 510 + 52 * 40 + 43 * 20
    assert b["clears"] and b["floor"] == 5_000 and b["posts"] == 8 and b["vendor"] == 1 and b["minutes"] == 4
    assert b["gold"] == round(worth * 0.95) + 109 * 150 and b["text"].startswith("Post 8 items and vendor 1 in one visit")
    step = P.next10(plan)["steps"][0]
    assert step["kind"] == "ah" and step["gold"] == b["gold"] and len(step["items"]) == 9
    assert step["title"] == "Post 8 items at the auction house, vendor 1"
    assert "Heavy Leather ×16 and 3 more: about " in step["detail"]
    sell = next(f for f in P.discord_brief(plan, None)["embeds"][0]["fields"] if f["name"] == b["text"])
    assert sell["value"].count("\n") == 6 and sell["value"].endswith("…and 3 more on the dashboard")
    assert plan["headline"].startswith("9 to sell") and plan["minutes"] == 2 + 4


def test_a_town_trip_under_the_floor_waits_for_one_worth_making():
    """Two stacks worth 27s in all: not today's errand at 39 (a trip is worth it from 50s, the floor for selling what
    he holds). The lines stay on the dashboard and in the Quest Log for his next time in town; his ten minutes, the
    brief and the headline don't send him to the auction house for them. At 60 the floor is 5g."""
    plan = _trip_plan({5: 8, 6: 2})                                           # 18s + 10s 20c, before the cut
    b = plan["sell_batch"]
    assert not b["clears"] and b["gold"] == round((8 * 225 + 2 * 510) * 0.95) and b["floor"] == 5_000
    assert b["text"] == ("Not worth a trip yet: about 26s 79c in all; a trip is worth it from 50s. "
                         "Post 2 items next time you're in town.")
    assert [s["kind"] for s in P.next10(plan)["steps"]] == ["riding"]
    assert [f["name"] for f in P.discord_brief(plan, None)["embeds"][0]["fields"]] == []
    assert plan["headline"] == "2 small sells (not worth a trip yet), 0 to buy, 0 cooldowns, 0 alerts" and plan["minutes"] == 2
    # a merchant flip on the same visit makes it one: 26s 79c and 25s clear 50s together
    flips = [{"item": 14047, "name": "Runecloth", "profit": 2_500}]
    step = P.next10(_trip_plan({5: 8, 6: 2}, flips=flips))["steps"][0]
    assert step["kind"] == "ah" and step["gold"] == b["gold"] + 2_500 and "Merchant flips: buy Runecloth" in step["detail"]
    assert step["title"] == "Post 2 items at the auction house, and merchant flips"     # both named, the larger first
    big = [dict(flips[0], profit=40_000)]
    assert P.next10(_trip_plan({5: 8, 6: 2}, flips=big))["steps"][0]["title"] == "Merchant flips and post 2 items at the auction house"
    # a flip on a merchant price his own client hasn't given doesn't (Dec 7: 98g of Bottled Screams on the data files'
    # 2g 50s, a merchant pays 50s)
    screams = [{"item": 273131, "name": "Bottled Screams", "profit": 982_000, "confirmed": False}]
    assert [s["kind"] for s in P.next10(_trip_plan({5: 8, 6: 2}, flips=screams))["steps"]] == ["riding"]
    step = P.next10(_trip_plan({5: 8, 6: 2}, flips=screams + [dict(flips[0], confirmed=True)]))["steps"][0]
    assert step["gold"] == b["gold"] + 2_500 and "Bottled Screams" not in step["detail"]
    # at 60 the floor is ten times higher (alerts.floor_held_gold): a 13g trip clears, a 4g one waits
    at60 = S(dict(SETTINGS, alerts={"floor_gold": {1: 1.0, 60: 10.0}, "floor_held_gold": {1: 0.5, 60: 5.0}}))
    assert _trip_plan({1: 14}, level=60, settings=at60)["sell_batch"]["clears"]
    assert not _trip_plan({1: 4}, level=60, settings=at60)["sell_batch"]["clears"]
    assert _trip_plan({1: 4}, level=59, settings=at60)["sell_batch"]["clears"]


def test_what_an_open_shopping_list_buys_is_kept_not_sold():
    """Dec 15: the plan told him to post Mageweave and vendor Silk the day the Tailoring list buys them. What a list
    still needs is kept, up to the list's quantity; the rest is sold as before."""
    plan = P.build_plan(SETTINGS, NOW, _view(), pd.DataFrame(), _portfolio(), [], [], [], [], [], [], [], NOW, meta=META,
                        level=37, for_lists={8173: {"qty": 1, "list": "Tailoring 1-230"}})
    kit = [x for x in plan["kept"] if x["name"] == "Thick Armor Kit"]
    assert kit and kit[0]["qty"] == 1 and "Tailoring 1-230 list needs it" in kit[0]["why"]
    sold = {x["name"]: x for x in plan["sell"] + plan["small_stuff"]}
    assert sold["Thick Armor Kit"]["qty"] == 1                        # the second kit is beyond the list: sold


def test_the_war_chest_can_wait_for_a_goal_that_is_not_riding():
    """Owner, Dec 15: "lets pause the wager pot and push for tailoring faster". The pause names the goal it waits for,
    and the paused budget is not set aside from the gold he has."""
    s = S({"capital": {"reserve_goals": [{"id": "riding40", "name": "Riding (level 40)", "gold": 90, "reserve": True, "done": True},
                                         {"id": "tailoring230", "name": "the Tailoring switch (Tailoring 230)", "gold": 45,
                                          "reserve": False, "done": False}],
                       "play_money": {"budget_gold": 25, "paused_until": "tailoring230"}}})
    cap = P.capital_state(s, 100_000, 0)
    assert cap["play_money"]["paused"]["until"] == "tailoring230" and cap["play_money"]["available"] == 0
    assert cap["reserve_goal"] is None and cap["free_for_bets"] == 100_000
    assert P.waits_word(cap["play_money"]["paused"]) == "the Tailoring switch"
    assert P.waits_word({"until": "riding40"}) == "riding" and P.waits_word(None) == "your goal"
    text = P.discord_brief({"capital": cap, "next10": {"steps": []}}, None)["embeds"][0]["description"]
    assert "War Chest opens after the Tailoring switch;" in text
    s["capital"]["reserve_goals"][1]["done"] = True                    # `goal done tailoring230`: it opens again
    assert P.capital_state(s, 100_000, 0)["play_money"]["paused"] is None
