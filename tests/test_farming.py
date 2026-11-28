"""Farming advisor: what to gather for the owner's professions and what's worth more crafted."""

from __future__ import annotations

import pandas as pd

from wowgold import farming
from wowgold.crafting import PriceBook


class S:
    def __init__(self, d):
        self.d = d

    def get(self, k, default=None):
        return self.d.get(k, default)


META = {
    13467: {"name": "Icecap", "class_id": 7, "subclass_id": 9},
    2447: {"name": "Peacebloom", "class_id": 7, "subclass_id": 9},
    8170: {"name": "Rugged Leather", "class_id": 7, "subclass_id": 6},
    15407: {"name": "Cured Rugged Hide", "class_id": 7, "subclass_id": 6},
    13888: {"name": "Darkclaw Lobster", "class_id": 7, "subclass_id": 8},
    13933: {"name": "Lobster Stew", "class_id": 0, "subclass_id": 5},
    13470: {"name": "Recipe: Something", "class_id": 9, "subclass_id": 6},  # alchemy recipe: subclass 6 is not leather
    2678: {"name": "Mild Spices", "class_id": 7, "subclass_id": 11},
}


def _view():
    rows = {
        13467: dict(name="Icecap", mkt=3000, min=2900, qty=400, qty_med=400, chg_7d=0.30, tags=["farm_herb"]),
        2447: dict(name="Peacebloom", mkt=60, min=55, qty=900, qty_med=900, chg_7d=-0.25, tags=["farm_herb"]),
        8170: dict(name="Rugged Leather", mkt=2000, min=1900, qty=600, qty_med=600, chg_7d=0.0, tags=["farm_leather"]),
        15407: dict(name="Cured Rugged Hide", mkt=190000, min=180000, qty=50, qty_med=50, chg_7d=0.0, tags=["farm_leather"]),
        13888: dict(name="Darkclaw Lobster", mkt=500, min=480, qty=300, qty_med=300, chg_7d=0.0, tags=["farm_fish"]),
        13933: dict(name="Lobster Stew", mkt=1500, min=1450, qty=200, qty_med=200, chg_7d=0.0, tags=["food"]),
        13470: dict(name="Recipe: Something", mkt=500000, min=500000, qty=20, qty_med=20, chg_7d=0.0, tags=["recipe"]),
    }
    v = pd.DataFrame.from_dict(rows, orient="index")
    v["named"] = True
    v["sold_day_lo"] = float("nan")
    v["vendor_buy"] = float("nan")
    return v


RECIPES = [
    {"id": -1, "profession": "Cooking", "crafted_item": 13933, "crafted_name": "Lobster Stew", "crafted_qty": 1,
     "reagents": [[13888, 1], [2678, 1]], "skill": 275, "source": "wow-classic-items"},
    {"id": -2, "profession": "Leatherworking", "crafted_item": 15407, "crafted_name": "Cured Rugged Hide", "crafted_qty": 1,
     "reagents": [[8170, 1]]},
]


def test_gather_list_by_profession_and_advice():
    view = _view()
    now = pd.Timestamp("2026-11-28T12:00:00+00:00").to_pydatetime()
    # an event drives Icecap's forecast (most of the gain is the event's)
    fc = pd.DataFrame({"best_median": [4200.0], "best_label": ["raids-dec9-1d"], "best_target": ["2026-12-08T15:00:00+00:00"],
                       "best_event_part": [0.30], "best_drift_part": [0.03]}, index=[13467])
    products = {15407, 13933}
    out = farming.gather_list(view, fc, META, products, ["Herbalism", "Skinning", "Fishing"], {"raids-dec9": "the Dec 9 raids"}, now=now)
    herbs = {r["name"]: r for r in out["Herbalism"]}
    assert herbs["Icecap"]["advice"] == "hold" and "Dec 9 raids" in herbs["Icecap"]["why"]
    # the same gain from a slow trend is not an event: while saving for riding, sell as you go
    trend = fc.assign(best_event_part=[0.0], best_drift_part=[0.33], best_label=["hardcore-launch+0d"])
    out_t = farming.gather_list(view, trend, META, products, ["Herbalism"], {"hardcore-launch": "the Hardcore launch"},
                                saving=True, now=now)
    ice = next(r for r in out_t["Herbalism"] if r["name"] == "Icecap")
    assert ice["advice"] != "hold" and "Hardcore" not in ice["why"] and "saving for riding" in ice["why"]
    assert herbs["Peacebloom"]["advice"] == "sell"
    assert [r["name"] for r in out["Skinning"]] == ["Rugged Leather"]  # crafted hide and the recipe are not skinned
    assert [r["name"] for r in out["Fishing"]] == ["Darkclaw Lobster"]
    assert out["Herbalism"][0]["net_each"] == round(3000 * 0.95)


def test_cook_or_sell_uses_own_professions_and_vendor_prices():
    view = _view()
    book = PriceBook(view, META, vendor_prices={"2678": 2})
    rows = farming.cook_or_sell(view, RECIPES, book, META, ["Cooking"], gather_profs=["Fishing"])
    assert len(rows) == 1 and rows[0]["name"] == "Darkclaw Lobster" and rows[0]["product_name"] == "Lobster Stew"
    assert rows[0]["crafted_each"] == round(1500 * 0.95 - 2) and rows[0]["raw_each"] == round(500 * 0.95)
    # without Cooking there is nothing to suggest
    assert farming.cook_or_sell(view, RECIPES, book, META, ["Tailoring"], gather_profs=["Fishing"]) == []


def test_professions_from_settings_until_the_addon_syncs():
    s = S({"owner.professions": {"main": ["Herbalism", "Skinning", "Cooking", "Fishing"], "alt": ["Tailoring"]}})
    p = farming.owner_professions(s, set())
    assert p["source"] == "settings" and p["gather"] == ["Herbalism", "Skinning", "Fishing"] and p["craft"] == ["Cooking", "Tailoring"]
    assert farming.owner_professions(s, {"Mining", "Blacksmithing"})["gather"] == ["Mining"]


def test_gather_needs_follow_classic_skill_and_zone_levels():
    assert farming.gather_need("Herbalism", 13468, {"level": 60}) == (300, 60)       # Black Lotus
    assert farming.gather_need("Herbalism", 2447, {"level": 5}) == (1, 5)            # Peacebloom
    assert farming.gather_need("Herbalism", 252000, {"level": 44}) == (220, 44)      # unknown herb: 5 x item level
    assert farming.gather_need("Skinning", 8170, {"level": 50}) == (250, 50)         # Rugged Leather
    assert farming.gather_need("Skinning", 2318, {"level": 10}) == (1, 10)           # Light Leather
    assert farming.gather_need("Skinning", 7392, {"level": 1}) == (None, None)       # special drop: level says nothing
    assert farming.gather_need("Fishing", 4603, {"level": 45}) == (150, 45)          # Spotted Yellowtail (lures help)


def test_reach_from_the_sync_wins_over_settings():
    inv = {"chars": {
        "Ada-Normal": {"name": "Ada", "level": 36, "professions": [{"name": "Herbalism", "rank": 190, "max": 225},
                                                                    {"name": "Fishing", "rank": 160, "max": 225}]},
        "Bo-Normal": {"name": "Bo", "level": 22, "professions": [{"name": "Tailoring", "rank": 110, "max": 150}]},
    }}
    s = S({"owner.reach": {"Herbalism": {"skill": 300, "level": 60}, "Skinning": {"skill": 200, "level": 40}}})
    r = farming.owner_reach(s, inv)
    assert r["Herbalism"] == {"skill": 190, "level": 36, "char": "Ada", "source": "synced"}
    assert r["Tailoring"]["skill"] == 110 and r["Tailoring"]["level"] == 22
    assert r["Skinning"]["source"] == "settings"            # not synced yet: the setting fills in
    assert r["Cloth"]["level"] == 36                        # anyone loots cloth: the highest character
    assert farming.reachable("Herbalism", 300, 60, r["Herbalism"]) is False
    assert farming.reachable("Herbalism", 185, 37, r["Herbalism"]) is True  # Khadgar's Whisker
    assert farming.reachable("Herbalism", 100, 45, r["Herbalism"]) is False  # skill is fine, zone too high
    assert farming.reachable("Herbalism", 300, 60, None) is None


def test_gather_list_leaves_out_what_you_cant_reach_and_labels_the_rest():
    view = _view()
    meta = {k: dict(v) for k, v in META.items()}
    meta[13467]["level"], meta[2447]["level"], meta[13888]["level"] = 58, 5, 55
    reach = {"Herbalism": {"skill": 120, "level": 30}}
    out = farming.gather_list(view, None, meta, set(), ["Herbalism", "Fishing"], {}, reach=reach)
    assert [r["name"] for r in out["Herbalism"]] == ["Peacebloom"]  # Icecap needs 290 and level-58 zones
    lobster = out["Fishing"][0]  # fishing reach unknown: listed, with what it needs
    assert lobster["reach"] is None and lobster["needs"] == "Fishing 200, level 55 zones"


def test_junk_catches_are_not_farm_targets_and_get_vendored():
    view = _view()
    view.loc[6364] = dict(name="32 Pound Catfish", mkt=300, min=290, qty=40, qty_med=40, chg_7d=0.0, tags=[], named=True,
                          sold_day_lo=float("nan"), vendor_buy=float("nan"))
    meta = dict(META)
    meta[6364] = {"name": "32 Pound Catfish", "class_id": 15, "subclass_id": 0, "level": 25, "sell": 375}
    out = farming.gather_list(view, None, meta, set(), ["Fishing"], {})
    assert all(r["name"] != "32 Pound Catfish" for r in out["Fishing"])      # nobody can fish for a junk catch
    cfg = {"fishing": {"spots": [{"zone": "Desolace", "base": "Shadowprey Village", "levels": [30, 40], "fish": ["Darkclaw Lobster"],
                                  "min_skill": 55, "clean_skill": 150}]}, "yields": {"casts_per_10min": 30}}
    fp = farming.fishing_plan(cfg, view, meta, ["Fishing"], {"Fishing": {"skill": 242, "level": 37}}, 37)
    assert fp["spot"]["zone"] == "Desolace" and "32 Pound Catfish" in fp["junk"]
    assert fp["spot"]["per10"] == round(30 * 0.5 * 500 * 0.95)


def test_crafts_need_the_skill_and_a_learned_recipe():
    stew = RECIPES[0]
    assert farming.can_craft(stew, {"Cooking": {"skill": 300}}) is True
    assert farming.can_craft(stew, {"Cooking": {"skill": 200}}) is False
    assert farming.can_craft(stew, {}) is True  # unknown: keep it (the row says the skill)
    assert farming.can_craft(stew, {}, {"Cooking": {"Smoked Sagefish"}}) is False  # synced list doesn't have it
    assert farming.can_craft(stew, {}, {"Cooking": {"Lobster Stew"}}) is True
    view = _view()
    book = PriceBook(view, META, vendor_prices={"2678": 2})
    assert farming.cook_or_sell(view, RECIPES, book, META, ["Cooking"], gather_profs=["Fishing"],
                                reach={"Cooking": {"skill": 200}}) == []


def test_next_unlocks_show_what_a_bit_more_skill_opens():
    view = _view()
    meta = {k: dict(v) for k, v in META.items()}
    meta[13467]["level"], meta[2447]["level"] = 58, 5
    craft = pd.DataFrame([
        {"recipe": "Lobster Stew", "profession": "Cooking", "product": 13933, "product_name": "Lobster Stew", "qty": 1,
         "cost": 600, "sell": 1500, "profit": 825, "margin": 1.4, "sold_day": 60, "profit_day_cap": 16500, "skill": 275},
        {"recipe": "Smoked Sagefish", "profession": "Cooking", "product": 21072, "product_name": "Smoked Sagefish", "qty": 1,
         "cost": 30, "sell": 100, "profit": 65, "margin": 2.0, "sold_day": 30, "profit_day_cap": 1300, "skill": 80},
    ])
    s = S({"owner.professions": {"main": ["Herbalism", "Cooking"]}})
    inv = {"chars": {"a": {"name": "Ada", "level": 52, "professions": [{"name": "Herbalism", "rank": 245}, {"name": "Cooking", "rank": 230}]}}}
    farm = farming.build(s, view, None, meta, [], craft, None, {"Herbalism", "Cooking"}, {}, inv)
    assert [r["name"] for r in farm["gather"]["Herbalism"]] == ["Peacebloom"]
    assert [r["name"] for r in farm["next"]["Herbalism"]] == ["Icecap"]          # 290 is within +50 of 245
    assert [r["recipe"] for r in farm["crafts"]["Cooking"]] == ["Smoked Sagefish"]
    assert [r["recipe"] for r in farm["next"]["Cooking"]] == ["Lobster Stew"]    # 275 is within +50 of 230


def test_cooldown_crafts_count_one_per_cooldown():
    from wowgold import crafting
    view = pd.DataFrame.from_dict({
        14256: dict(name="Felcloth", mkt=9000, min=8900, qty=600, qty_med=600, chg_7d=0.0, tags=[]),
        14342: dict(name="Mooncloth", mkt=570000, min=560000, qty=100, qty_med=100, chg_7d=0.0, tags=[]),
    }, orient="index")
    view["named"], view["sold_day_lo"], view["vendor_buy"] = True, float("nan"), float("nan")
    book = PriceBook(view, {})
    recipes = [{"id": -143420, "name": "Mooncloth", "profession": "Tailoring", "crafted_item": 14342, "crafted_qty": 1,
                "reagents": [[14256, 2]], "skill": 250}]
    m = crafting.margins(recipes, book)
    row = m.iloc[0]
    assert row["cooldown"] and row["cooldown_h"] == 95
    assert row["profit_day_cap"] == round(row["profit"] * 24 / 95)  # not 20 a day just because 30 sell
    cd = crafting.cooldown_table(m)
    assert cd.iloc[0]["value_per_day"] == round(row["profit"] * 24 / 95)


def test_a_spike_and_a_hold_become_one_call():
    farm = {"professions": {"gather": ["Herbalism"]},
            "gather": {"Herbalism": [
                {"item": 4625, "name": "Firebloom", "advice": "hold", "why": "Hold for the Dec 9 raids: forecast +63% around Dec 8.",
                 "hold": {"event": "the Dec 9 raids", "gain": 0.63, "when": "Dec 8"}},
                {"item": 2447, "name": "Peacebloom", "advice": "steady", "why": "Steady: sell as you go."}]}}
    alerts = [{"type": "spike", "item": 4625, "numbers": {"ratio": 3.9}, "action": "Don't buy."},
              {"type": "spike", "item": 2447, "numbers": {"ratio": 2.5, "held": 12}, "action": "Don't buy."},
              {"type": "spike", "item": 13468, "numbers": {"ratio": 2.2}, "action": "Don't buy."}]
    meta = {4625: {"name": "Firebloom", "class_id": 7, "subclass_id": 9}, 2447: {"name": "Peacebloom", "class_id": 7, "subclass_id": 9},
            13468: {"name": "Black Lotus", "class_id": 7, "subclass_id": 9}}
    farming.reconcile_spikes(farm, alerts, meta)
    fire = farm["gather"]["Herbalism"][0]
    assert fire["advice"] == "split" and "Sell half now" in fire["why"] and "3.9x" in fire["why"]
    assert "Sell about half" in alerts[0]["action"] and "hold the rest for the Dec 9 raids (forecast +63%" in alerts[0]["action"]
    assert alerts[1]["action"].startswith("You can gather this (Herbalism): sell what you have now")
    # Black Lotus isn't on his farm list (his skill, his level): no "you can gather this" for it
    assert alerts[2]["action"] == "Don't buy." and not alerts[2].get("gathered")


def test_a_scarce_drop_limited_to_low_level_characters_adds_nothing_above_the_limit():
    """Frilled Lichen drops only for characters of level 25 or lower (beta tests): a level-37 herbalist gets no
    bonus from it; a fresh alt does."""
    view = _view()
    view.loc[99001] = dict(name="Frilled Lichen", mkt=3600, min=3500, qty=40, qty_med=40, chg_7d=0.0, tags=["farm_herb"],
                           named=True, sold_day_lo=float("nan"), vendor_buy=float("nan"))
    meta = {**META, 99001: {"name": "Frilled Lichen", "class_id": 7, "subclass_id": 9}}
    cfg = {"scarce": [{"name": "Frilled Lichen", "profession": "Herbalism", "from": ["Peacebloom"], "rate": 0.08,
                       "max_char_level": 25}]}
    main = farming.Scarce(cfg, view, meta, 0.05, char_level=37)
    alt = farming.Scarce(cfg, view, meta, 0.05, char_level=12)
    assert main.for_herb("Peacebloom", 1) == [] and "frilled lichen" in main.names
    assert [r["name"] for r in alt.for_herb("Peacebloom", 1)] == ["Frilled Lichen"]
    assert farming.Scarce(cfg, view, meta, 0.05).for_herb("Peacebloom", 1)        # level unknown: keep the bonus


def test_gathering_set_changes_one_scarce_material_by_name(tmp_path):
    import shutil
    from pathlib import Path

    import yaml

    from wowgold.research import _apply_op, patch_summary, validate_op

    repo = tmp_path / "repo"
    shutil.copytree(Path(__file__).resolve().parents[1] / "config", repo / "config")
    op = {"op": "gathering_set", "name": "Frilled Lichen", "field": "max_char_level", "value": 25}
    assert validate_op(op, repo) is None and patch_summary(op) == "gathering: Frilled Lichen max_char_level → 25"
    assert validate_op(dict(op, field="profession"), repo) is not None
    assert validate_op(dict(op, file="config/settings.yaml"), repo) is not None
    _apply_op(repo, op)
    sc = {r["name"]: r for r in yaml.safe_load((repo / "config" / "gathering.yaml").read_text())["scarce"]}
    assert sc["Frilled Lichen"]["max_char_level"] == 25 and "max_char_level" not in sc["Rosecap"]


def test_bag_space_is_the_last_played_characters_and_survives_the_sync_merge():
    from wowgold.ledger import _merge_char

    merged = {}
    _merge_char(merged, {"name": "Edgarr", "bags": {"at": 200, "items": {"2589": 3}, "slots": 70, "free": 3}})
    assert merged["bags"]["slots"] == 70 and merged["bags"]["free"] == 3
    inv = {"chars": {"Edgarr-Normal": merged,
                     "Glas-Normal": {"name": "Glas", "bags": {"at": 100, "items": {}, "slots": 16, "free": 12}},
                     "Old-Normal": {"name": "Old", "bags": {"at": 300, "items": {}}}}}      # an older addon: no counts
    sp = farming.bag_space(inv)
    assert sp["free"] == 3 and sp["slots"] == 70 and sp["char"] == "Edgarr"            # not 15 summed over alts
    assert farming.bag_space({"chars": {}})["free"] is None


def test_a_spike_on_something_you_dont_hold_and_a_loop_priced_at_it():
    """Nov 28: Wild Steelbloom went from 69c to 6s 80c in an hour (about 1,400 bought out). The alert told him to "sell
    about half of what you have" with none in his bags, and the 10-minute farm step priced at the spike didn't say so."""
    farm = {"professions": {"gather": ["Herbalism"]},
            "gather": {"Herbalism": [{"item": 3355, "name": "Wild Steelbloom", "advice": "rising", "why": "Rising."}]},
            "loops": [{"title": "Herb Wild Steelbloom in Arathi Highlands", "detail": "roughly 71s 64c in 10 minutes (estimate).",
                       "items": [{"item": 3355, "name": "Wild Steelbloom", "qty": None, "price": 646}]},
                      {"title": "Skin Yetis", "detail": "roughly 19s in 10 minutes (estimate).", "items": [{"item": 4304}]}]}
    alerts = [{"type": "spike", "item": 3355, "numbers": {"ratio": 9.3, "held": 0, "min": 680}, "action": "Don't buy."}]
    farming.reconcile_spikes(farm, alerts, {3355: {"name": "Wild Steelbloom", "class_id": 7, "subclass_id": 9}})
    assert "what you have" not in alerts[0]["action"] and "what you pick the same day" in alerts[0]["action"]
    assert farm["loops"][0]["detail"].endswith("Wild Steelbloom is priced at today's spike (9.3x its 7-day level): "
                                               "post what you pick the same day.")
    assert "spike" not in farm["loops"][1]["detail"]
    farming.reconcile_spikes(farm, alerts, {3355: {"name": "Wild Steelbloom", "class_id": 7, "subclass_id": 9}})
    assert farm["loops"][0]["detail"].count("spike") == 1          # said once, however often it runs


def test_a_buyout_and_relist_on_something_you_gather_is_no_reason_to_farm():
    """Wild Steelbloom, Nov 28: one seller bought about 1,400 and relisted at 6s 80c; others undercut it to 1s within
    two hours. The old call ("farm more while the price lasts", and a headline) sent him after a price that was gone."""
    farm = {"professions": {"gather": ["Herbalism"]},
            "gather": {"Herbalism": [{"item": 3355, "name": "Wild Steelbloom", "advice": "rising", "why": "Rising."}]},
            "loops": [{"title": "Herb Wild Steelbloom in Arathi Highlands", "detail": "roughly 71s in 10 minutes (estimate).",
                       "items": [{"item": 3355, "name": "Wild Steelbloom", "qty": None, "price": 109}]}]}
    alerts = [{"type": "spike", "item": 3355, "action": "Don't buy: this is one seller's price.",
               "numbers": {"ratio": 9.3, "held": 0, "min": 680, "reset": True, "bought": 1413, "relist": 680, "before": 69}}]
    meta = {3355: {"name": "Wild Steelbloom", "class_id": 7, "subclass_id": 9}}
    farming.reconcile_spikes(farm, alerts, meta)
    assert alerts[0]["action"] == ("You gather this (Herbalism), but this is one seller's price and others usually "
                                   "undercut it within hours: don't farm for it.")
    assert not alerts[0].get("gathered")                                  # stays a quiet line
    row = farm["gather"]["Herbalism"][0]
    assert row["advice"] == "rising" and row["why"] == "Rising."           # the farm list's own advice stands
    assert farm["loops"][0]["detail"].endswith("Wild Steelbloom is at one seller's relist today; the estimate counts "
                                               "it at its usual price.")
    farming.reconcile_spikes(farm, alerts, meta)
    assert farm["loops"][0]["detail"].count("relist") == 1


def test_farm_value_is_capped_at_one_and_a_half_times_the_weekly_median():
    """Wild Steelbloom went 69c -> 6s 80c for one hour on Nov 28: what he picks sells over days, so the planner
    prices it at no more than 1.5x its 7-day median."""
    view = pd.DataFrame({"mkt": [680.0, 100.0, 50.0], "b50": [73.0, float("nan"), 60.0]}, index=[3355, 2447, 765])
    assert farming._net(view, 3355, 0.0) == 73.0 * 1.5          # the spike is capped
    assert farming._net(view, 2447, 0.0) == 100.0               # no median yet: today's value
    assert farming._net(view, 765, 0.05) == 50.0 * 0.95         # under the cap: unchanged, after the cut
    view["reset_ts"] = [pd.Timestamp("2026-11-28T06:26Z"), pd.NaT, pd.NaT]
    assert farming._net(view, 3355, 0.0) == 73.0                # one seller's relist: its usual price, no uplift
