"""Profession leveling plans: a route priced at today's market from the character's skill, and the goal's payoff."""

from __future__ import annotations

import math
from pathlib import Path

import pandas as pd

from wowgold import leveling

ROUTE = {
    "profession": "Tailoring", "character": "alt",
    "goal": {"skill": 250, "recipe": "Mooncloth", "product": "Mooncloth", "reagents": {"Felcloth": 2},
             "cooldown_hours": 96, "price_scenarios_gold": [20, 10, 80]},
    "bolts": {"Bolt of Runecloth": {"cloth": "Runecloth", "qty": 5}},
    "steps": [
        [205, 214, "Bolt of Runecloth", 11, {"Runecloth": 5}],
        [214, 234, "Runecloth Belt", 21, {"Bolt of Runecloth": 3, "Rune Thread": 1}],
        [234, 250, "Runecloth Cloak", 18, {"Bolt of Runecloth": 4, "Ironweb Spider Silk": 1, "Rune Thread": 1}],
    ],
}
IDS = {"runecloth": 14047, "bolt of runecloth": 14048, "rune thread": 14341, "ironweb spider silk": 14227,
       "mooncloth": 14342, "felcloth": 14256}
VENDOR = {"14341": 5000}  # Rune Thread from a trade supplies vendor
VIEW = pd.DataFrame({"min": [500.0, 7000.0, 570000.0, 9500.0]}, index=[14047, 14227, 14342, 14256])


def test_route_from_its_start_counts_bolts_once():
    p = leveling.plan(ROUTE, 205, VIEW, IDS, VENDOR)
    bolts_used = 21 * 3 + 18 * 4  # 135, of which the first step makes 11
    shop = {r["name"]: r for r in p["shopping"]}
    assert shop["Runecloth"]["qty"] == bolts_used * 5 and shop["Runecloth"]["src"] == "ah"
    assert shop["Rune Thread"]["qty"] == 39 and shop["Rune Thread"]["src"] == "vendor" and shop["Rune Thread"]["price"] == 5000
    assert "Bolt of Runecloth" not in shop
    assert p["cost_left"] == bolts_used * 5 * 500 + 39 * 5000 + 18 * 7000
    assert p["steps"][-1]["cum"] == p["cost_left"]  # the step costs add up to the shopping list
    assert p["steps"][0]["bolt"] and p["steps"][0]["cost"] == 0


def test_partway_through_a_step_prices_only_what_is_left():
    p = leveling.plan(ROUTE, 230, VIEW, IDS, VENDOR)
    belt, cloak = p["steps"][1], p["steps"][2]
    assert p["steps"][0]["done"] and belt["crafts"] == math.ceil(21 * 4 / 20) and belt["from"] == 230
    assert cloak["crafts"] == 18 and not cloak["done"]
    shop = {r["name"]: r["qty"] for r in p["shopping"]}
    assert shop["Runecloth"] == (belt["crafts"] * 3 + 18 * 4) * 5  # no bolt step left: all bolts from raw cloth
    assert leveling.plan(ROUTE, 260, VIEW, IDS, VENDOR)["cost_left"] == 0


def test_goal_payoff_and_lower_price_scenarios():
    p = leveling.plan(ROUTE, 205, VIEW, IDS, VENDOR)
    g = p["goal"]
    assert g["reagent_cost"] == 2 * 9500 and g["item"] == 14342
    now, s20, s10 = g["scenarios"]  # 80g is above today's price, so it is left out
    net = 570000 * 0.95 - 19000
    assert now["net"] == round(net) and now["crafts"] == math.ceil(p["cost_left"] / net) and now["days"] == now["crafts"] * 4
    assert s20["price"] == 200000 and s10["crafts"] > s20["crafts"] > now["crafts"]


def test_unknown_prices_are_listed_and_skill_defaults_to_the_start():
    p = leveling.plan(ROUTE, None, VIEW.drop(index=[14227]), IDS, VENDOR)
    assert p["from"] == 1 and not p["skill_known"]
    assert p["missing_prices"] == ["Ironweb Spider Silk"]


def test_build_uses_owner_professions_and_reach():
    meta = {i: {"name": n.title()} for n, i in IDS.items()}
    meta[14227] = {"name": "Ironweb Spider Silk"}
    out = leveling.build([ROUTE], {"Tailoring": {"skill": 214, "char": "Tac", "level": 36}}, ["Tailoring"], VIEW, meta, VENDOR)
    assert len(out) == 1 and out[0]["skill"] == 214 and out[0]["char_name"] == "Tac" and out[0]["steps"][0]["done"]
    assert leveling.build([ROUTE], {}, ["Cooking"], VIEW, meta, VENDOR) == []


def test_a_route_for_the_main_is_priced_from_the_mains_own_skill():
    """Dec 19: the priest's road to Mooncloth read "Tailoring 126 on Glas (level 16)" and was blocked at the mage's
    level, because the best rank on any character stood in for the main's. The main had not learned it."""
    meta = {i: {"name": n.title()} for n, i in IDS.items()}
    reach = {"Tailoring": {"skill": 214, "char": "Glas", "level": 16}}
    inv = {"chars": {"Edgarr": {"name": "Edgarr", "level": 47, "professions": [{"name": "Enchanting", "rank": 200}]},
                     "Glas": {"name": "Glas", "level": 16, "professions": [{"name": "Tailoring", "rank": 214}]}}}
    route = {**ROUTE, "character": "main"}
    p = leveling.build([route], reach, ["Tailoring"], VIEW, meta, VENDOR, inv=inv)[0]
    assert p["char_name"] == "Edgarr" and p["char_level"] == 47 and p["from"] == 1
    assert not p["skill_known"] and p["learned"] is False and not p["steps"][0]["done"]
    assert p["other"] == {"char": "Glas", "skill": 214, "level": 16}
    assert p["blocked"] == []       # 47 trains every rank; the mage's level 16 no longer blocks the priest's road
    # once the main has it, his rank counts; a route with no character keeps the best rank; no sync keeps `reach`
    inv["chars"]["Edgarr"]["professions"].append({"name": "Tailoring", "rank": 230})
    p = leveling.build([route], reach, ["Tailoring"], VIEW, meta, VENDOR, inv=inv)[0]
    assert p["skill"] == 230 and p["learned"] is True and "other" not in p
    assert leveling.build([ROUTE], reach, ["Tailoring"], VIEW, meta, VENDOR, inv=inv)[0]["char_name"] == "Glas"
    assert leveling.build([route], reach, ["Tailoring"], VIEW, meta, VENDOR)[0]["char_name"] == "Glas"


def test_the_shipped_tailoring_route_loads():
    routes = leveling.load_routes(Path(__file__).resolve().parents[1] / "config" / "routes")
    t = next(r for r in routes if r["profession"] == "Tailoring")
    assert t["goal"]["product"] == "Mooncloth" and t["steps"][0][0] == 1 and t["steps"][-1][1] == t["goal"]["skill"]
    prev = 1
    for lo, hi, _, crafts, mats in t["steps"]:
        assert lo == prev and hi > lo and crafts > 0 and mats
        prev = hi


def test_crafted_pieces_sold_back_lower_the_net_and_the_payback():
    sells = {13856: 5112, 13860: 8741}  # Runecloth Belt, Runecloth Cloak: Forever merchant prices
    ids = dict(IDS, **{"runecloth belt": 13856, "runecloth cloak": 13860})
    p = leveling.plan(ROUTE, 205, VIEW, ids, VENDOR, sells=sells)
    assert p["steps"][0]["back"] == 0  # bolts are not sold
    assert p["back_left"] == 21 * 5112 + 18 * 8741
    assert p["net_left"] == p["cost_left"] - p["back_left"]
    gross = leveling.plan(ROUTE, 205, VIEW, ids, VENDOR)
    assert gross["net_left"] == gross["cost_left"] and gross["back_left"] == 0
    assert p["goal"]["scenarios"][0]["crafts"] <= gross["goal"]["scenarios"][0]["crafts"]


def test_build_takes_merchant_prices_only_from_forevers_client():
    meta = {i: {"name": n.title()} for n, i in IDS.items()}
    meta[14227] = {"name": "Ironweb Spider Silk"}
    meta[13856] = {"name": "Runecloth Belt", "sell": 5112, "sell_source": "client-db"}
    meta[13860] = {"name": "Runecloth Cloak", "sell": 9999}  # a Classic dataset price: not used
    out = leveling.build([ROUTE], {"Tailoring": {"skill": 205}}, ["Tailoring"], VIEW, meta, VENDOR)
    assert out[0]["back_left"] == 21 * 5112
