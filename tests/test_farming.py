"""Farming advisor: what to gather for the owner's professions and what's worth more crafted."""

from __future__ import annotations

from datetime import datetime, timezone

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


def test_the_copy_of_a_recipe_that_names_its_skill_leads_whatever_the_order():
    """Blizzard's API and the Classic dataset both carry most recipes, the API's copy without a skill number; with the
    same reagents the two tie on every figure. The default sort let either lead, and the craft list (one row per
    recipe) then said the skill or nothing: Robes of Arcana fell off Tailoring's "next" that way on Dec 6, 2026."""
    from wowgold import crafting
    view = pd.DataFrame.from_dict({2996: dict(name="Bolt of Linen Cloth", mkt=100, min=100, qty=600, qty_med=600),
                                   5770: dict(name="Robes of Arcana", mkt=5000, min=5000, qty=10, qty_med=10)}
                                  | {900000 + k: dict(name=f"Shirt {k}", mkt=1000 + 37 * k, min=1000 + 37 * k, qty=10, qty_med=10)
                                     for k in range(40)}, orient="index")
    view["named"], view["sold_day_lo"], view["vendor_buy"] = True, 5.0, float("nan")
    book = PriceBook(view, {})
    robes = {"name": "Robes of Arcana", "profession": "Tailoring", "crafted_item": 5770, "crafted_qty": 1, "reagents": [[2996, 10]]}
    shirts = [{"id": -k, "name": f"Shirt {k}", "profession": "Tailoring", "crafted_item": 900000 + k, "crafted_qty": 1,
               "reagents": [[2996, 3]], "skill": 100} for k in range(40)]
    for recipes in ([{**robes, "id": 1}, {**robes, "id": 2, "skill": 120}] + shirts,
                    shirts + [{**robes, "id": 2, "skill": 120}, {**robes, "id": 1}]):
        m = crafting.margins(recipes, book)
        assert m[m["recipe"] == "Robes of Arcana"]["skill"].tolist()[0] == 120
        listed = farming.craft_list(m, ["Tailoring"], per_prof=50)["Tailoring"]
        assert next(r for r in listed if r["recipe"] == "Robes of Arcana")["skill"] == 120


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
    sc = {r["name"]: r for r in yaml.safe_load((repo / "config" / "gathering.yaml").read_text(encoding="utf-8"))["scarce"]}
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


def test_a_gathered_good_is_priced_at_the_lower_of_the_latest_low_and_the_days_usual_low():
    """Grave Moss on Nov 30: lifted to 7s 65c against a day's usual low of 4s 88c, and the plan read "52s 80c in 8
    minutes" off the lifted price. He sells by matching the lowest listing at some later hour; the lower of the latest
    low and the day's usual low predicts that hour best (farming._price)."""
    from wowgold.analytics import market_view

    ts = pd.date_range("2026-11-29T10:26Z", periods=30, freq="h")
    lows = [480.0] * 24 + [500.0] * 3 + [765.0] * 3                       # lifted for the last three hours
    rows = [{"ts": t, "item": 3369, "n": 40, "qty": 1000, "min": lo, "mkt": lo + 10, "p10": lo, "p25": lo, "p50": lo,
             "d5": 100, "d10": 200, "d25": 300, "cost10": 0, "sold_lo": 10, "sold_hi": 10, "new_qty": 0, "gap_h": 1.0}
            for t, lo in zip(ts, lows)]
    rows += [{**rows[-1], "item": 785, "ts": t, "min": 200.0, "mkt": 210.0} for t in ts[-3:]]     # three looks: no usual low
    v = market_view(pd.DataFrame(rows))
    assert v.loc[3369, "min_med_24h"] == 480.0 and pd.isna(v.loc[785, "min_med_24h"])
    assert farming._price(v.loc[3369]) == 480.0 and farming._price(v.loc[785]) is None
    assert farming._net(v, 3369, 0.05) == 480.0 * 0.95                    # the usual low, not the lifted 7s 75c
    assert farming._net(v, 785, 0.0) == 210.0                             # no day of lows: the market value, as before
    dip = v.copy()
    dip.loc[3369, "min"] = 300.0
    assert farming._net(dip, 3369, 0.0) == 300.0                          # under its usual low: what it fetches now
    # the gather table reads the same price: its own net, and so the per-node value and the route estimates
    meta = {3369: {"name": "Grave Moss", "class_id": 7, "subclass_id": 9}}
    table = farming.gather_list(v.assign(name="Grave Moss", tags=[["farm_herb"]] * len(v)).loc[[3369]], pd.DataFrame(), meta,
                                set(), ["Herbalism"], {}, cut=0.05)
    assert table["Herbalism"][0]["net_each"] == 456


WATERS = {
    "yields": {"casts_per_10min": 30},
    "fishing": {
        "lures": [{"name": "Bright Baubles", "bonus": 75, "min_skill": 100, "minutes": 10, "price": 250}],
        "seasonal": [{"name": "Raw Winter Squid", "from": "09-23", "to": "03-19"}],
        "waters": [
            {"id": "oases", "zone": "The Barrens", "where": "the oases", "base": "The Crossroads", "levels": [10, 25],
             "min_skill": 1, "clean_skill": 75, "catch": {"Deviate Fish": 0.30, "Raw Longjaw Mud Snapper": 0.40}},
            {"id": "coast", "zone": "Desolace", "where": "the coast", "base": "Shadowprey Village", "levels": [30, 40],
             "min_skill": 130, "clean_skill": 225, "catch": {"Firefin Snapper": 0.12, "Oily Blackmouth": 0.12}},
            {"id": "docks", "zone": "Tanaris", "where": "the docks", "base": "Gadgetzan", "levels": [40, 50],
             "guarded": "the docks of Steamwheedle Port", "min_skill": 205, "clean_skill": 300, "travel": "A long run at 37.",
             "catch": {"Stonescale Eel": 0.10, "Raw Glossy Mightfish": 0.08, "Raw Winter Squid": 0.08}},
            {"id": "lakes", "zone": "The Hinterlands", "where": "inland", "base": "Revantusk Village", "levels": [40, 50],
             "min_skill": 205, "clean_skill": 300, "catch": {"Raw Sunscale Salmon": 0.5}},
            {"id": "bay", "zone": "Azshara", "where": "Bay of Storms", "levels": [45, 55], "min_skill": 330,
             "clean_skill": 425, "catch": {"Darkclaw Lobster": 0.4}}]}}


def _fish_view():
    rows = {6522: ("Deviate Fish", 170), 6289: ("Raw Longjaw Mud Snapper", 5), 6359: ("Firefin Snapper", 18),
            6358: ("Oily Blackmouth", 100), 13422: ("Stonescale Eel", 160), 13754: ("Raw Glossy Mightfish", 70),
            13755: ("Raw Winter Squid", 240), 13760: ("Raw Sunscale Salmon", 400), 13888: ("Darkclaw Lobster", 600),
            6532: ("Bright Baubles", 267), 13927: ("Cooked Glossy Mightfish", 380)}
    view = pd.DataFrame.from_dict({i: dict(name=n, mkt=p, min=p, b50=p, qty=1000, named=True) for i, (n, p) in rows.items()},
                                  orient="index")
    meta = {i: {"name": n, "class_id": 7, "subclass_id": 8} for i, (n, _) in rows.items()}
    return view, meta


def test_a_water_is_worth_what_its_casts_hold_not_the_average_of_two_named_fish():
    """Nov 28 reevaluation: the plan sent him to Desolace's coast for "about 8s 69c in 10 minutes" (half the casts x
    the average price of Firefin Snapper and Oily Blackmouth). By what its casts hold it is worth a third of that,
    and the Barrens oases three times as much."""
    view, meta = _fish_view()
    now = datetime(2026, 11, 28, 21, tzinfo=timezone.utc)
    cook = [{"item": 13754, "name": "Raw Glossy Mightfish", "product_name": "Cooked Glossy Mightfish", "raw_each": 67,
             "crafted_each": 361}]
    fp = farming.fishing_plan(WATERS, view, meta, ["Fishing"], {"Fishing": {"skill": 242, "level": 37}}, 37, now=now, cook=cook)
    by = {s["id"]: s for s in fp["spots"]}
    assert fp["spot"]["id"] == "oases" and fp["spot"]["where"] == "the oases"
    # 30 casts x (30% x 1s 70c + 40% x 5c), after the 5% cut
    assert by["oases"]["per10"] == round(30 * 0.95 * (0.30 * 170 + 0.40 * 5)) and by["oases"]["lure"] is None
    assert by["coast"]["per10"] == round(30 * 0.95 * (0.12 * 18 + 0.12 * 100)) < by["oases"]["per10"] / 3
    # the docks need 300 for no getaways: at 242 only 42% land, and Bright Baubles (+75) pay for themselves
    per_cast = 0.10 * 160 * 0.95 + 0.08 * 361 + 0.08 * 240 * 0.95        # the mightfish at its cooked value
    docks = by["docks"]
    assert docks["lure"] == {"name": "Bright Baubles", "bonus": 75, "cost": 250} and docks["lands"] == 1.0
    assert docks["per10"] == round(30 * per_cast - 250)
    assert docks["safe"] and "you fish from the docks of Steamwheedle Port" in docks["safety"]
    # 16s 20c at the docks against 15s 10c at the oases: not enough to be worth the long way there
    assert docks["per10"] > by["oases"]["per10"] > 0.8 * docks["per10"] and [s["id"] for s in fp["spots"]][:2] == ["oases", "docks"]
    assert docks["fish"][0] == {"item": 13754, "name": "Raw Glossy Mightfish", "price": 361, "share": 0.08,
                                "cook": "Cooked Glossy Mightfish"}
    # he has the Gadgetzan flight path (owner.flight_paths): the docks are a flight, so they are ranked by what they
    # pay and the way there is said as a flight; a path he doesn't have changes nothing
    args = (WATERS, view, meta, ["Fishing"], {"Fishing": {"skill": 242, "level": 37}}, 37)
    flown = farming.fishing_plan(*args, now=now, cook=cook, walk_minutes=60, flight_paths=["Gadgetzan"])
    assert [s["id"] for s in flown["spots"]][:2] == ["docks", "oases"] and flown["walk_minutes"] == 60
    assert flown["spot"]["flight"] == "Gadgetzan" and flown["spot"]["travel"] is None
    other = farming.fishing_plan(*args, now=now, cook=cook, flight_paths=["Everlook"])
    assert other["spot"]["id"] == "oases" and "flight" not in by["docks"] and other["walk_minutes"] is None
    # level 40-50 with no guarded spot: shown apart as something to grow into, never as today's pick
    assert "lakes" not in [s["id"] for s in fp["spots"][:1]] and fp["later"]["id"] == "lakes"
    assert "bay" not in by                                               # skill 330 water: nothing bites at 242
    # without a lure that reaches, the getaways are counted
    no_lure = dict(WATERS, fishing=dict(WATERS["fishing"], lures=[]))
    d2 = next(s for s in farming.fishing_plan(no_lure, view, meta, ["Fishing"], {"Fishing": {"skill": 242}}, 37, now=now,
                                              cook=cook)["spots"] if s["id"] == "docks")
    assert d2["lure"] is None and d2["getaways"] and d2["lands"] == 0.42 and d2["per10"] == round(30 * 0.42 * per_cast)
    # out of season the squid isn't counted
    summer = farming.fishing_plan(WATERS, view, meta, ["Fishing"], {"Fishing": {"skill": 300}}, 60,
                                  now=datetime(2026, 6, 1, tzinfo=timezone.utc), cook=cook)
    assert "Raw Winter Squid" not in [f["name"] for s in summer["spots"] for f in s["fish"]]
    assert farming._landing(204, 205, 300) == 0.0 and farming._landing(300, 205, 300) == 1.0
    assert farming._landing(None, 205, 300) == 1.0 and farming._landing(205, 205, 300) == 0.05


def test_his_own_catch_log_sets_the_pace_and_measures_his_waters():
    view, meta = _fish_view()
    t0 = pd.Timestamp("2026-11-29T16:00:00Z")
    rows = []
    # 40 casts at the oasis, one every 24 seconds: 30 land (18 Deviate Fish, 12 mud snappers), 10 get away
    for i in range(40):
        ts = t0 + pd.Timedelta(seconds=24 * i)
        place = dict(zone="The Barrens", sub="Lushwater Oasis", c="Main", ts=ts)
        if i % 4 == 3:
            rows.append(dict(e="fish_away", **place))
        else:
            rows.append(dict(e="catch", item=6522 if i % 20 < 12 else 6289, qty=1, **place))
    # a double catch is one cast; a stretch elsewhere an hour later, too short to time
    rows.append(dict(e="catch", item=13422, qty=2, zone="Tanaris", sub="Steamwheedle Port", c="Main", ts=t0 + pd.Timedelta(hours=1)))
    rows.append(dict(e="catch", item=13754, qty=1, zone="Tanaris", sub="Steamwheedle Port", c="Main", ts=t0 + pd.Timedelta(hours=1)))
    rows.append(dict(e="sold", item=6522, qty=5, net=800, c="Main", ts=t0))
    ev = pd.DataFrame(rows)
    st = farming.catch_stats(ev, datetime(2026, 11, 30, tzinfo=timezone.utc))
    oasis, docks = st["waters"]
    assert (oasis["sub"], oasis["casts"], oasis["landed"], oasis["away"]) == ("Lushwater Oasis", 40, 30, 10)
    assert oasis["minutes"] == 16.0 and oasis["per10"] == 18.8           # 40 casts x 24s; 30 landed in 16 minutes
    assert {m["item"]: m["qty"] for m in oasis["mix"]} == {6522: 18, 6289: 12}
    assert (docks["casts"], docks["per10"]) == (1, None) and docks["mix"][0] == {"item": 13422, "per_cast": 2.0, "qty": 2}
    assert st["pace"] == 25.0 and st["casts"] == 41                      # his own casts per 10 minutes, getaways included
    fp = farming.fishing_plan(WATERS, view, meta, ["Fishing"], {"Fishing": {"skill": 242, "level": 37}}, 37,
                              now=datetime(2026, 11, 30, tzinfo=timezone.utc), catches=st)
    assert fp["casts"] == 25.0 and fp["pace_measured"] and fp["logged_casts"] == 41
    m = fp["measured"][0]
    assert (m["zone"], m["where"], m["casts"], m["pace"]) == ("The Barrens", "Lushwater Oasis", 40, 18.8)
    each = (18 * 170 * 0.95 + 12 * 5 * 0.95) / 30                        # what a landed cast held, after the cut
    assert m["per_cast"] == round(each) and m["per10"] == round(18.8 * each)
    assert len(fp["measured"]) == 1                                      # one cast at the docks measures nothing
    # an old log is left out, and no log is no measurement
    assert farming.catch_stats(ev, datetime(2027, 3, 1, tzinfo=timezone.utc)) == {"casts": 0, "waters": []}
    assert farming.catch_stats(None)["casts"] == 0 and farming.catch_stats(pd.DataFrame())["waters"] == []


def test_fishing_waters_change_only_through_a_checked_patch(tmp_path):
    """Rule 5: where the plan sends him to fish is an assumption, so a water comes in through a finding he accepts.
    The patch is checked like any other (it may be applied from a phone, where only its title shows)."""
    import shutil
    from pathlib import Path

    import yaml

    from wowgold.research import _apply_op, patch_summary, validate_op

    repo = tmp_path / "repo"
    shutil.copytree(Path(__file__).resolve().parents[1] / "config", repo / "config")
    water = {"id": "barrens-oases", "zone": "The Barrens", "where": "the oases", "base": "The Crossroads", "levels": [10, 25],
             "min_skill": 1, "clean_skill": 75, "catch": {"Deviate Fish": 0.30, "Raw Longjaw Mud Snapper": 0.40},
             "confidence": "medium", "sources": ["https://forevermastery.com/en/professions/fishing"]}
    op = {"op": "fishing_water", "water": water}
    assert validate_op(op, repo) is None
    assert patch_summary(op) == ("fishing water The Barrens (the oases): Raw Longjaw Mud Snapper 40%, Deviate Fish 30%; "
                                 "no getaways from skill 75")
    for bad in (dict(water, catch={"Deviate Fish": 1.3}), dict(water, catch={"Deviate Fish": 0.7, "Oily Blackmouth": 0.6}),
                dict(water, catch={}), dict(water, id="no spaces allowed"), dict(water, clean_skill="75"),
                dict(water, levels=[10]), dict(water, run="rm -rf"), {k: v for k, v in water.items() if k != "zone"}):
        assert validate_op({"op": "fishing_water", "water": bad}, repo) is not None, bad
    assert validate_op(dict(op, file="config/settings.yaml"), repo) is not None
    _apply_op(repo, op)
    _apply_op(repo, {"op": "fishing_water", "water": dict(water, id="docks", zone="Tanaris", min_skill=205, clean_skill=300,
                                                         catch={"Stonescale Eel": 0.1})})
    _apply_op(repo, {"op": "fishing_water", "water": dict(water, catch={"Deviate Fish": 0.35})})     # same id: replaced
    season = {"op": "fishing_set", "field": "seasonal", "value": [{"name": "Raw Winter Squid", "from": "09-23", "to": "03-19"}]}
    assert validate_op(season, repo) is None and patch_summary(season) == "fishing seasonal: Raw Winter Squid"
    assert validate_op(dict(season, field="spots"), repo) is not None
    assert validate_op(dict(season, value=[{"from": "09-23"}]), repo) is not None
    _apply_op(repo, season)
    _apply_op(repo, {"op": "fishing_set", "field": "lures",
                     "value": [{"name": "Bright Baubles", "bonus": 75, "min_skill": 100, "minutes": 10, "price": 250}]})
    text = (repo / "config" / "gathering.yaml").read_text(encoding="utf-8")
    fishing = yaml.safe_load(text)["fishing"]
    ids = [w["id"] for w in fishing["waters"]]         # beside whatever waters the owner has accepted since
    waters = {w["id"]: w for w in fishing["waters"]}
    assert ids.count("barrens-oases") == 1 and ids.count("docks") == 1
    assert waters["barrens-oases"]["catch"] == {"Deviate Fish": 0.35} and waters["docks"]["zone"] == "Tanaris"
    assert fishing["seasonal"] == [{"name": "Raw Winter Squid", "from": "09-23", "to": "03-19"}]
    assert fishing["lures"][0]["bonus"] == 75 and fishing["spots"]                 # the old spots are left alone
    assert "# " in text and "scarce:" in text                                      # comments and the rest survive
    assert "levels: [10, 25]" in text                                              # short lists stay on one line
    # his own facts (how long he walks, the flight paths he has) are settings, changed the same checked way
    for fact in ({"op": "set", "file": "config/settings.yaml", "path": "owner.walk_minutes", "value": 60},
                 {"op": "set", "file": "config/settings.yaml", "path": "owner.flight_paths", "value": ["Gadgetzan"]}):
        assert validate_op(fact, repo) is None
        _apply_op(repo, fact)
    stext = (repo / "config" / "settings.yaml").read_text(encoding="utf-8")
    owner = yaml.safe_load(stext)["owner"]
    assert owner["walk_minutes"] == 60 and owner["flight_paths"] == ["Gadgetzan"] and "flight_paths: [Gadgetzan]" in stext
    assert owner["professions"]["main"] == ["Tailoring", "Enchanting", "Cooking", "Fishing"]     # the rest is untouched
    # and the plan uses the waters once they are there
    cfg = farming.load_gathering(repo / "config" / "gathering.yaml")
    view, meta = _fish_view()
    fp = farming.fishing_plan(cfg, view, meta, ["Fishing"], {"Fishing": {"skill": 242, "level": 37}}, 37,
                              now=datetime(2026, 11, 28, tzinfo=timezone.utc))
    assert fp["spot"]["id"] == "barrens-oases" and fp["spot"]["per10"] == round(30 * 0.95 * 0.35 * 170)


YIELD_CFG = {"yields": {"herbs_per_node": 1.8, "nodes_per_10min": 5, "leather_per_skin": 1.2, "skins_per_10min": 8,
                        "casts_per_10min": 30},
             "scarce": [{"name": "Frilled Lichen", "profession": "Herbalism", "from": ["Peacebloom"], "rate": 0.08,
                         "max_char_level": 25}]}


def _loot_log(sessions: int = 6) -> pd.DataFrame:
    """`sessions` stretches of herbing an hour apart, each six Peacebloom nodes a minute apart (two herbs a node, a
    Frilled Lichen in every third), plus things that aren't herbing: a lone node elsewhere, a skin, a corpse with
    coin, a fishing catch."""
    t0 = pd.Timestamp("2026-12-01T16:00:00Z").timestamp()
    rows = []
    for s in range(sessions):
        for n in range(6):
            items = [{"i": 2447, "q": 2}] + ([{"i": 249399, "q": 1}] if n % 3 == 0 else [])
            rows.append(dict(t=t0 + s * 3600 + n * 60, c="Main", src="herb", zone="Tirisfal Glades", items=items, lvl=20))
    rows.append(dict(t=t0 + 30 * 3600, c="Main", src="herb", zone="Silverpine Forest", items=[{"i": 2447, "q": 3}], lvl=20))
    rows.append(dict(t=t0 + 31 * 3600, c="Main", src="skinning", zone="The Barrens", items=[{"i": 8170, "q": 1}], lvl=20))
    rows.append(dict(t=t0 + 31 * 3600 + 5, c="Main", src="creature", zone="The Barrens", items=[], coin=37, lvl=20))
    rows.append(dict(t=t0 + 32 * 3600, c="Main", src="fishing", zone="The Barrens", items=[{"i": 13888, "q": 1}], lvl=20))
    df = pd.DataFrame(rows)
    df["ts"] = pd.to_datetime(df["t"], unit="s", utc=True)
    return df


def test_his_own_gathering_is_measured_beside_the_assumed_yields():
    """Every loot window is logged with its source. Herbing in sessions (split at 5-minute gaps): nodes per 10
    minutes, herbs a node (the scarce bonus apart), gold an hour at today's prices and the scarce drop rate, each
    with a range from resampling sessions, shown beside config/gathering.yaml's estimates. Display only."""
    view = _view()
    meta = {**META, 249399: {"name": "Frilled Lichen", "class_id": 7}}
    st = farming.yield_stats(_loot_log(), view, meta, YIELD_CFG, 0.05, datetime(2026, 12, 3, tzinfo=timezone.utc),
                             catches={"pace": 25.0})
    herb = st["activities"]["herb"]
    assert (herb["nodes"], herb["sessions"], herb["timed_sessions"]) == (37, 7, 6)
    assert herb["minutes"] == 36.0 and herb["per10"] == 10.0             # six nodes a minute apart: six minutes each
    assert herb["units_per_node"] == round(75 / 37, 3)                   # the lichen isn't a herb
    assert herb["gold_per_hour"] == round(36 * 2 * 60 * 0.95 / 36 * 60)   # Peacebloom nets 57c
    assert herb["per10_range"] == [10.0, 10.0] and herb["enough"]
    tir, silver = herb["zones"]
    assert (tir["zone"], tir["nodes"], silver["zone"], silver["per10"]) == ("Tirisfal Glades", 36, "Silverpine Forest", None)
    assert st["activities"]["creature"]["value_per_node"] == 37 and "fishing" not in st["activities"]
    cmp = {(c["activity"], c["field"]): c for c in st["compare"]}
    nodes = cmp[("herb", "nodes_per_10min")]
    assert (nodes["assumed"], nodes["measured"], nodes["sessions"], nodes["enough"], nodes["differs"]) == (5, 10.0, 7, True, True)
    assert cmp[("skinning", "skins_per_10min")]["measured"] is None and not cmp[("skinning", "skins_per_10min")]["enough"]
    assert cmp[("fishing", "casts_per_10min")]["measured"] == 25.0 and cmp[("fishing", "casts_per_10min")]["in_use"]
    lichen = st["scarce"][0]
    assert (lichen["name"], lichen["windows"], lichen["drops"], lichen["rate"]) == ("Frilled Lichen", 37, 12, round(12 / 37, 4))
    assert lichen["differs"] and lichen["assumed"] == 0.08
    # above the lichen's level limit no window could have held it
    old = _loot_log().assign(lvl=30)
    assert farming.yield_stats(old, view, meta, YIELD_CFG)["scarce"] == []
    # no log: the assumed values with nothing measured
    empty = farming.yield_stats(None, view, meta, YIELD_CFG)
    assert empty["activities"] == {} and all(c["measured"] is None for c in empty["compare"] if c["activity"] != "fishing")


def test_a_measured_yield_becomes_a_finding_only_with_enough_sessions(tmp_path):
    """Rule 5: switching the plan to his own yields is an assumption change. With five sessions or more, and the
    assumed value outside the measured range, the research update proposes it; accepting writes config/gathering.yaml."""
    import shutil
    from pathlib import Path

    import yaml

    from wowgold.research import _apply_op, find_measured_yields, patch_summary, validate_op

    view = _view()
    meta = {**META, 249399: {"name": "Frilled Lichen", "class_id": 7}}
    assert find_measured_yields(farming.yield_stats(_loot_log(3), view, meta, YIELD_CFG)) == []
    found = find_measured_yields(farming.yield_stats(_loot_log(6), view, meta, YIELD_CFG))
    ops = [f["patch"][0] for f in found]
    assert [(o["op"], o.get("field"), o["value"]) for o in ops] == [
        ("gathering_yield", "nodes_per_10min", 10.0), ("gathering_yield", "herbs_per_node", 2.03),
        ("gathering_set", "rate", 0.324)]
    assert found[0]["title"] == "Your own herb nodes per 10 minutes: 10, not the assumed 5"
    assert all(f["status"] == "pending" for f in found)
    repo = tmp_path / "repo"
    shutil.copytree(Path(__file__).resolve().parents[1] / "config", repo / "config")
    for op in ops:
        assert validate_op(op, repo) is None
    assert patch_summary(ops[0]) == "gathering yields: nodes_per_10min → 10.0 (was 5)"
    for bad in (dict(ops[0], field="scarce"), dict(ops[0], value=0), dict(ops[0], value="7"), dict(ops[0], value=True),
                dict(ops[0], file="config/settings.yaml")):
        assert validate_op(bad, repo) is not None, bad
    _apply_op(repo, ops[0])
    y = yaml.safe_load((repo / "config" / "gathering.yaml").read_text(encoding="utf-8"))["yields"]
    assert y["nodes_per_10min"] == 10.0 and y["herbs_per_node"] == 3.6       # the Dec 17 hotfix (finding R20261218-1344-11)


def test_a_recipe_with_no_listed_skill_is_judged_by_what_it_makes():
    """Dec 19: an unknown skill passed as 0, so a tailor at 126 was shown Belt of the Archmage and Mooncloth Bag."""
    import pandas as pd

    from wowgold import farming

    craft = pd.DataFrame([
        {"profession": "Tailoring", "recipe": "Belt of the Archmage", "product": 18405, "product_name": "Belt of the Archmage",
         "profit": 4_000_000, "sold_day": 3, "margin": 2.0, "profit_day_cap": 9e6, "skill": None, "source": "blizzard"},
        {"profession": "Tailoring", "recipe": "Mooncloth Bag", "product": 14155, "product_name": "Mooncloth Bag",
         "profit": 400_000, "sold_day": 9, "margin": 0.5, "profit_day_cap": 3e6, "skill": None, "source": "blizzard"},
        {"profession": "Tailoring", "recipe": "Linen Reagent Bag", "product": 253664, "product_name": "Linen Reagent Bag",
         "profit": 170, "sold_day": 120, "margin": 0.4, "profit_day_cap": 2e4, "skill": None, "source": "blizzard"},
        {"profession": "Tailoring", "recipe": "Odd Thing", "product": 1, "product_name": "Odd Thing",
         "profit": 90, "sold_day": 5, "margin": 0.4, "profit_day_cap": 400, "skill": None, "source": "blizzard"},
        {"profession": "Tailoring", "recipe": "Enchanter's Cowl", "product": 4322, "product_name": "Enchanter's Cowl",
         "profit": 3000, "sold_day": 20, "margin": 0.7, "profit_day_cap": 6e4, "skill": 165.0, "source": "wow-classic-items"},
    ])
    meta = {18405: {"req_level": 60, "level": 62}, 14155: {"req_level": 0, "level": 60}, 253664: {"req_level": 0, "level": 10}}
    reach = {"Tailoring": {"skill": 126}}
    got = farming.recipes_to_learn(craft, ["Tailoring"], reach, {}, meta=meta)["Tailoring"]
    # the level-60 belt and bag are out, the listed 165 is out as before; a product that says nothing stays in
    assert [r["recipe"] for r in got] == ["Linen Reagent Bag", "Odd Thing"]
    assert got[0]["skill"] is None and got[0]["skill_guess"] == 50 and "skill_guess" not in got[1]
    at300 = farming.recipes_to_learn(craft, ["Tailoring"], {"Tailoring": {"skill": 300}}, {}, meta=meta)["Tailoring"]
    assert [r["recipe"] for r in at300] == ["Belt of the Archmage", "Mooncloth Bag", "Enchanter's Cowl"]
    assert farming.skill_guess({"req_level": 45, "level": 45}) == 225 and farming.skill_guess({}) is None


def test_a_profession_he_is_dropping_is_left_out():
    """Dec 25: the main dropped Skinning on Dec 23 and the alt's 75 goes too, yet the plan listed leather to skin and
    told the alt to train Journeyman Skinning. settings `owner.leaving` takes it out, synced or not."""
    s = S({"owner.leaving": ["Skinning"],
           "owner.professions": {"main": ["Skinning", "Fishing"], "alt": ["Tailoring"]}})
    assert farming.owner_professions(s, {"Skinning", "Fishing", "Tailoring"})["gather"] == ["Fishing"]
    assert farming.owner_professions(s, set())["gather"] == ["Fishing"]
    assert farming.owner_professions(S({}), {"Skinning"})["gather"] == ["Skinning"]      # no list: as before
    cfg = {"ranks": [{"name": "Journeyman", "cap": 150, "level": 10, "skill": 50}]}
    inv = {"chars": {"Glas": {"name": "Glas", "level": 19, "professions": [{"name": "Skinning", "rank": 75, "max": 75}]}}}
    assert len(farming.training_prompts(inv, cfg)) == 1
    assert farming.training_prompts(inv, cfg, skip=farming.leaving(s)) == []
