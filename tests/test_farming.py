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
    fc = pd.DataFrame({"best_median": [4200.0], "best_label": ["raids-dec9-1d"], "best_target": ["2026-12-08T15:00:00+00:00"]},
                      index=[13467])
    products = {15407, 13933}
    out = farming.gather_list(view, fc, META, products, ["Herbalism", "Skinning", "Fishing"], {"raids-dec9": "the Dec 9 raids"})
    herbs = {r["name"]: r for r in out["Herbalism"]}
    assert herbs["Icecap"]["advice"] == "hold" and "Dec 9 raids" in herbs["Icecap"]["why"]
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
