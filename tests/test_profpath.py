"""The profession path search (profpath.py): skill-up odds, tools, trainer trips, fees, and the Enchanting file."""

from __future__ import annotations

import math
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd
import pytest

from wowgold import profpath as pp

REPO = Path(__file__).resolve().parents[1]
NOW = datetime(2026, 12, 14, 8, tzinfo=timezone.utc)


def test_chance_follows_the_grey_formula_and_matches_a_published_count():
    r = pp.Recipe("Enchant Chest - Inferior Stamina", 15, 70, 90, 110, "trainer", 50, "copper", {"Strange Dust": 1})
    assert r.chance(14) == 0 and r.chance(15) == 1 and r.chance(69) == 1
    assert r.chance(70) == pytest.approx(1.0) and r.chance(90) == pytest.approx(0.5) and r.chance(110) == 0
    # timesaver.gg's Forever route: 23-87 on this recipe takes 69 crafts
    assert round(sum(1 / r.chance(s) for s in range(23, 87))) == 69
    assert pp.Recipe("Rod", 5, 5, 5, 10, "trainer", None, None, {}).learn == 1


def _market(prices: dict[str, float], vendor_sell: dict[str, float] | None = None) -> pp.Market:
    names = sorted(set(prices) | set(vendor_sell or {}))
    meta = {i + 1: {"name": n, "sell": (vendor_sell or {}).get(n, 0)} for i, n in enumerate(names)}
    ids = {n: i + 1 for i, n in enumerate(names)}
    rows = [{"ts": pd.Timestamp(NOW) - pd.Timedelta(hours=h), "item": ids[n], "min": p, "qty": 500, "d25": 400}
            for n, p in prices.items() for h in (1, 2)]
    return pp.Market(pd.DataFrame(rows), pd.DataFrame(), meta, {}, NOW)


def _prof(recipes, far: bool = True) -> pp.Profession:
    ranks = [{"name": "Apprentice", "at": 1, "cap": 50, "level": 1, "fee": 10},
             {"name": "Expert", "at": 40, "cap": 100, "level": 10, "fee": 1000}]
    trainers = {"horde": [{"teaches_to": 50, "stop": "Home", "who": "a"}]
                + ([{"teaches_to": 100, "stop": "Far", "who": "b"}] if far else [])}
    return pp.Profession("Test", 100, ranks, trainers, [("rod", "Rod")], recipes)


def test_the_tool_is_made_before_the_recipe_that_needs_it_and_far_recipes_wait_for_a_visit():
    recipes = [
        pp.Recipe("Cheap", 1, 30, 40, 50, "trainer", 0, None, {"Dust": 2}),
        pp.Recipe("Rod", 20, 30, 40, 50, "trainer", 0, None, {"Bar": 1}, makes="Rod"),
        pp.Recipe("Ruled", 10, 60, 70, 80, "trainer", 0, "rod", {"Dust": 1}),     # cheaper, needs the rod
        pp.Recipe("Late", 45, 90, 95, 100, "trainer", 0, None, {"Dust": 1}),       # taught at the far stop
    ]
    prof = _prof(recipes)
    m = _market({"Dust": 100, "Bar": 300})
    plan = pp.build_plan(prof, m, pp.Setup(start=1, target=100, level=60))
    assert plan["ok"]
    names = [s["recipe"] for s in plan["steps"]]
    assert names.index("Rod") < names.index("Ruled")
    rod = plan["steps"][names.index("Rod")]
    assert rod["from"] == 20 and rod["tool"]
    late = plan["steps"][names.index("Late")]
    far_visit = plan["visits"]["Far"][0]
    assert 40 <= far_visit <= 50 and late["from"] >= max(45, far_visit)   # Expert is trained in the window 40-50
    # the shopping list sums the steps and buys the rod's bar once
    shop = {r["name"]: r for r in plan["shopping"]}
    assert shop["Bar"]["buy"] == 1


def test_held_goods_come_off_the_list_and_fees_are_counted_once():
    recipes = [pp.Recipe("A", 1, 20, 30, 40, "trainer", 500, None, {"Dust": 1}),
               pp.Recipe("B", 15, 40, 45, 50, "trainer", 250, None, {"Dust": 1})]
    prof = _prof(recipes, far=False)
    prof.ranks = prof.ranks[:1]
    m = _market({"Dust": 100})
    plan = pp.build_plan(prof, m, pp.Setup(start=1, target=50), held={"Dust": 10})
    shop = {r["name"]: r for r in plan["shopping"]}
    assert shop["Dust"]["have"] == 10 and shop["Dust"]["buy"] == shop["Dust"]["qty"] - 10
    assert plan["fee_total"] == sum(f["fee"] for f in plan["fees"] if f["fee"])
    assert plan["total"] == pytest.approx(plan["net_mats"] + plan["fee_total"] + plan["rank_total"])


def test_a_fee_that_costs_more_than_it_saves_is_dropped():
    recipes = [pp.Recipe("Plain", 1, 40, 45, 50, "trainer", 0, None, {"Dust": 2}),
               pp.Recipe("Pricey", 10, 40, 45, 50, "trainer", 100_000, None, {"Dust": 1})]   # 10g fee
    prof = _prof(recipes, far=False)
    prof.ranks = prof.ranks[:1]
    plan = pp.build_plan(prof, _market({"Dust": 100}), pp.Setup(start=1, target=50))
    assert {s["recipe"] for s in plan["steps"]} == {"Plain"}


def test_crafts_sold_to_a_merchant_lower_the_cost():
    recipes = [pp.Recipe("Wand", 1, 40, 45, 50, "trainer", 0, None, {"Wood": 1}, makes="Stick"),
               pp.Recipe("Enchant", 1, 40, 45, 50, "trainer", 0, None, {"Dust": 1})]
    prof = _prof(recipes, far=False)
    prof.ranks = prof.ranks[:1]
    plan = pp.build_plan(prof, _market({"Wood": 120, "Dust": 100}, {"Stick": 60}), pp.Setup(start=1, target=50))
    assert {s["recipe"] for s in plan["steps"]} == {"Wand"}      # 120 - 60 = 60 a craft beats 100
    assert plan["sell_back"] > 0


def test_bolts_made_on_the_way_feed_later_steps_before_cloth_is_bought():
    recipes = [pp.Recipe("Bolt", 1, 30, 35, 40, "trainer", 0, None, {"Cloth": 2}, makes="Bolt"),
               pp.Recipe("Shirt", 30, 35, 45, 55, "trainer", 0, None, {"Bolt": 1}, makes="Shirt")]
    prof = _prof(recipes, far=False)
    prof.ranks = prof.ranks[:1]
    m = _market({"Cloth": 100, "Bolt": 1000}, {"Shirt": 10, "Bolt": 5})
    plan = pp.build_plan(prof, m, pp.Setup(start=1, target=50))
    steps = {s["recipe"]: s for s in plan["steps"]}
    assert "Bolt" in steps and "Shirt" in steps
    made = steps["Bolt"]["crafts"]
    shirt = steps["Shirt"]["crafts"]
    cloth = {r["name"]: r for r in plan["shopping"]}["Cloth"]
    # the shirts take the bolts made first; only the rest of the bolts come from bought cloth
    assert cloth["qty"] < 2 * (made + shirt) * 1.3
    assert steps["Bolt"]["sells"] == 0


def test_the_bolts_made_for_a_craft_give_skill_points_too():
    """Dec 23: a Linen Bag's three bolts each can raise the skill; the plan had counted only the bag (175 bags for
    1-65, and the owner reached the wool recipes with most of his Linen left)."""
    bolt = pp.Recipe("Bolt", 1, 25, 37, 50, "trainer", 0, None, {"Cloth": 2}, makes="Bolt")
    bag = pp.Recipe("Bag", 5, 30, 47, 65, "trainer", 0, None, {"Bolt": 3, "Thread": 3}, makes="Bag")
    prof = _prof([bolt, bag], far=False)
    prof.ranks = prof.ranks[:1]
    m = _market({"Cloth": 20, "Bolt": 1000, "Thread": 10}, {"Bag": 200, "Bolt": 5})
    costs = pp.unit_costs(prof, m)
    srch = pp.Search(prof, costs, m, pp.Setup(start=1, target=50))
    assert srch.points(bag, 10) == pytest.approx(4.0)          # the bag and its three bolts, all orange
    assert srch.points(bag, 40) == pytest.approx(25 / 35 + 3 * 10 / 25)
    assert srch.points(bag, 55) == pytest.approx(10 / 35)      # the bolts are grey from 50
    plan = pp.build_plan(prof, m, pp.Setup(start=1, target=50))
    bags = sum(s["crafts"] for s in plan["steps"] if s["recipe"] == "Bag")
    assert bags < 30                                           # about 49 counting the bags alone


@pytest.mark.parametrize("name", ["enchanting", "tailoring"])
def test_the_profession_files_are_consistent(name):
    prof = pp.load_profession(REPO / "config" / "professions" / f"{name}.yaml")
    assert len(prof.recipes) > 100
    names = {r.name for r in prof.recipes}
    for _, tool in prof.tools:
        assert tool in names                          # every rod can be made
    for r in prof.recipes:
        assert r.orange <= r.yellow <= r.green <= r.grey, r.name
        assert r.source in {"trainer", "vendor", "favor", "drop", "auction", "quest", "reputation", "unknown"}, r.name
        assert r.source != "auction" or r.pattern, r.name   # a traded drop names the pattern it is priced by
        assert r.source != "reputation" or r.requires, r.name   # a vendor behind a standing names the standing
        if r.tool:
            prof.tool_index(r.tool)                   # raises on an unknown rod
        assert r.reagents, r.name
    caps = [int(rk["cap"]) for rk in prof.ranks]
    assert caps == sorted(caps) and caps[-1] == prof.cap
    stops = pp.far_stops(prof, "horde")
    if name == "enchanting":
        assert [s["stop"] for s in stops] == ["Sun Rock Retreat", "Uldaman"]
        assert stops[0]["window"] == (125, 150) and stops[1]["window"] == (200, 225)
        # Dec 26 (Wowhead Forever spell 13890): the 225 pair is the Expert trainers', not a second trip to Annora
        for n in ("Enchant Boots - Minor Speed", "Enchant Gloves - Strength"):
            assert pp.trainer_for(prof, "horde", prof.recipe(n))["stop"] == "Sun Rock Retreat", n
        assert pp.trainer_for(prof, "horde", prof.recipe("Runed Golden Rod"))["stop"] == "Sun Rock Retreat"
        assert pp.trainer_for(prof, "horde", prof.recipe("Enchant Boots - Agility"))["stop"] == "Uldaman"
    else:
        assert [s["stop"] for s in stops] == ["Tarren Mill"] and stops[0]["window"] == (200, 225)
        assert len({r.name for r in prof.recipes}) == len(prof.recipes)
        # Dec 26 (Wowhead Forever npc=4576, spell=18401/18402): no city trainer teaches a recipe from 200 up
        for n in ("Bolt of Runecloth", "Runecloth Belt", "Cindercloth Boots"):
            assert pp.trainer_for(prof, "horde", prof.recipe(n))["stop"] == "Tarren Mill", n
        assert pp.trainer_for(prof, "horde", prof.recipe("Bolt of Mageweave"))["stop"] == "Undercity"
        # the patterns he was told to buy while Neutral are behind a standing now, not plain vendor rows
        for n in ("Swarmtender's Footpads", "Cenarion Herb Bag", "Mooncloth Reagent Bag", "Wisdom of the Timbermaw"):
            assert prof.recipe(n).source == "reputation" and prof.recipe(n).requires, n
        for n in ("Runecloth Bag", "Mooncloth Robe", "Admiral's Hat"):       # drops, not vendor patterns
            assert prof.recipe(n).source == "drop", n


@pytest.mark.parametrize("name,allowed", [("enchanting", 0), ("tailoring", 4)])
def test_reagents_match_our_forever_recipe_table_when_it_is_there(name, allowed):
    """Where the data branch's Forever recipe table is checked out, the file's reagents match it (Tailoring's four
    Glacial recipes name Frozen Rune, which our item table lacks)."""
    data = REPO / "datastore" / "static"
    if not (data / "recipes.jsonl").exists():
        pytest.skip("no data branch worktree")
    import json
    names: dict[int, str] = {}
    for line in (data / "items.jsonl").read_text().splitlines():
        d = json.loads(line)
        if d.get("name"):
            names.setdefault(int(d["id"]), d["name"].lower())
    table = {}
    for line in (data / "recipes.jsonl").read_text().splitlines():
        d = json.loads(line)
        if d.get("profession") == name.title() and d.get("source") != "wow-classic-items":
            table[d["name"]] = {names.get(i, f"?{i}"): q for i, q in d["reagents"]}
    prof = pp.load_profession(REPO / "config" / "professions" / f"{name}.yaml")
    checked, off = 0, []
    for r in prof.recipes:
        theirs = table.get(r.name)
        if theirs is None:
            continue
        if {k.lower(): v for k, v in r.reagents.items()} != theirs:
            off.append(r.name)
        checked += 1
    assert checked > 100 and len(off) <= allowed, off


def test_money_reads_like_the_game():
    assert pp.g(203456) == "20g 34s" and pp.g(150) == "1s 50c" and pp.g(4500) == "45s" and pp.g(7) == "7c"
    assert math.isclose(pp.Z90, 1.2816, abs_tol=1e-3)


def test_a_rank_is_still_due_when_he_stands_at_his_cap():
    recipes = [pp.Recipe("Cheap", 1, 30, 40, 50, "trainer", 0, None, {"Dust": 2}),
               pp.Recipe("Late", 45, 90, 95, 100, "trainer", 0, None, {"Dust": 1})]
    prof = _prof(recipes)
    m = _market({"Dust": 100})
    at_cap = pp.build_plan(prof, m, pp.Setup(start=50, target=100, level=60, cap_now=50))
    assert [rk["name"] for rk in at_cap["ranks"]] == ["Expert"] and at_cap["rank_total"] == 1000
    trained = pp.build_plan(prof, m, pp.Setup(start=50, target=100, level=60, cap_now=100))
    assert trained["ranks"] == [] and trained["rank_total"] == 0


def test_a_long_cooldown_recipe_is_no_leveling_step_and_no_cheap_reagent():
    # Dec 19: the Tailoring path made 73 Mooncloth in a row (95 h cooldown); it has to use the slower recipe and price
    # Mooncloth as bought
    recipes = [
        pp.Recipe("Mooncloth", 1, 90, 95, 100, "trainer", 0, None, {"Felcloth": 2}, makes="Mooncloth"),
        pp.Recipe("Robe", 1, 90, 95, 100, "trainer", 0, None, {"Mooncloth": 1, "Thread": 1}),
        pp.Recipe("Shirt", 1, 90, 95, 100, "trainer", 0, None, {"Thread": 30}),
    ]
    assert recipes[0].on_cooldown and not recipes[2].on_cooldown
    m = _market({"Felcloth": 10, "Mooncloth": 5000, "Thread": 100})
    plan = pp.build_plan(_prof(recipes, far=False), m, pp.Setup(start=1, target=50, level=60))
    assert plan["ok"]
    assert {s["recipe"] for s in plan["steps"]} == {"Shirt"}


def test_the_plan_renders_without_any_trainer_trip():
    prof = _prof([pp.Recipe("Cheap", 1, 60, 70, 80, "trainer", 0, None, {"Dust": 2})], far=False)
    plan = pp.build_plan(prof, _market({"Dust": 100}), pp.Setup(start=1, target=50, level=60))
    assert plan["ok"] and not plan["visits"]
    assert "Cash by leg: now: " in pp.render(plan)


def test_a_climb_under_the_current_cap_pays_no_next_rank_and_takes_no_trip():
    # Dec 19: Tailoring 200 to 225 was charged Artisan and sent to Tarren Mill, though Expert's cap is 225
    prof = _prof([pp.Recipe("Cheap", 1, 60, 70, 80, "trainer", 0, None, {"Dust": 2})])
    plan = pp.build_plan(prof, _market({"Dust": 100}), pp.Setup(start=42, target=50, level=60, cap_now=50))
    assert plan["ok"] and not plan["visits"] and plan["rank_total"] == 0
    past = pp.build_plan(prof, _market({"Dust": 100}), pp.Setup(start=42, target=60, level=60, cap_now=50))
    assert past["visits"] and past["rank_total"] == 1000


def _daily(m: pp.Market, rows: dict[str, list[tuple[float, int]]]) -> pd.DataFrame:
    """Daily rows for named goods: [(min_med, sold_lo), ...], one a full market day, the newest last."""
    ids = {str(v["name"]): k for k, v in m.meta.items()}
    out = []
    for name, days in rows.items():
        for n, (px, sold) in enumerate(days):
            out.append({"day": f"2026-12-{10 + n:02d}", "item": ids[name], "min_med": px, "sold_lo": sold,
                        "hours_covered": 24.0})
    return pd.DataFrame(out)


def test_crafts_that_sell_on_the_auction_house_are_listed_beside_the_merchant_path():
    # Dec 19: Enchanting 200+ sold every craft to a merchant while its wands sold for 60% over their materials
    recipes = [pp.Recipe("Wand", 1, 40, 45, 50, "trainer", 0, None, {"Wood": 1, "Dust": 1}, makes="Wand"),
               pp.Recipe("Oil", 1, 40, 45, 50, "trainer", 0, None, {"Dust": 1}, makes="Oil"),
               pp.Recipe("Lone", 1, 40, 45, 50, "trainer", 0, None, {"Dust": 1}, makes="Lone"),
               pp.Recipe("Thin", 1, 40, 45, 50, "trainer", 0, None, {"Dust": 1}, makes="Thin"),
               pp.Recipe("Rod", 1, 40, 45, 50, "trainer", 0, None, {"Dust": 1}, makes="Rod")]
    prof = _prof(recipes, far=False)
    prof.ranks = prof.ranks[:1]
    base = _market({"Wood": 100, "Dust": 100}, {"Wand": 10, "Oil": 10, "Lone": 10, "Thin": 10, "Rod": 10})
    daily = _daily(base, {"Wand": [(400, 6), (420, 9), (380, 12)],      # 400 x 0.95 - 200 = 180 a craft, 9 a day
                          "Oil": [(90, 50)] * 3,                        # under its materials
                          "Lone": [(5000, 0)] * 3,                      # a lone high listing nobody buys
                          "Thin": [(110, 500)] * 3,                     # 4.5% over its materials: inside the noise
                          "Rod": [(5000, 40)] * 3})                     # the tool is kept, never sold
    hourly = pd.DataFrame([{"ts": pd.Timestamp(NOW) - pd.Timedelta(hours=h), "item": i, "min": p, "qty": 500,
                            "d25": 400} for i, p in ((k, v["min"]) for k, v in base.latest.items()) for h in (1, 2)])
    m = pp.Market(hourly, daily, base.meta, {}, NOW)
    plan = pp.build_plan(prof, m, pp.Setup(start=1, target=50))
    rows = plan["auction_crafts"]
    assert [r["makes"] for r in rows] == ["Wand"]
    w = rows[0]
    assert w["cost"] == 200 and w["ah"] == 400 and w["gain"] == pytest.approx(180) and w["sales"] == pytest.approx(9)
    assert w["points"]
    text = pp.render(plan)
    assert "## Crafts that sell on the auction house" in text and "| Wand | 1 (trainer) | 2s | 4s | 1s 80c | 9 |" in text
    # the path itself still counts merchant prices: the total is unchanged by the list
    assert plan["total"] == pytest.approx(pp.build_plan(prof, base, pp.Setup(start=1, target=50))["total"])
    # no daily rows, no claim
    assert pp.build_plan(prof, base, pp.Setup(start=1, target=50))["auction_crafts"] == []
    assert "Crafts that sell" not in pp.render(pp.build_plan(prof, base, pp.Setup(start=1, target=50)))


def test_sales_a_day_count_a_day_without_a_row_as_a_day_without_a_sale():
    base = _market({"Dust": 100, "Wand": 400})
    d = _daily(base, {"Dust": [(100, 10)] * 3, "Wand": [(400, 6)]})     # the wand was listed on one day of three
    m = pp.Market(pd.DataFrame(), d, base.meta, {}, NOW)
    wand = m._pick("Wand")
    assert m.sales_a_day(wand) == pytest.approx(2.0)
    assert m.ah_price("Wand") == (wand, 400.0) and m.ah_price("Nothing") == (None, None)


def test_an_enchanter_counts_a_craft_at_what_it_disenchants_into_when_that_beats_a_merchant():
    prof = _prof([pp.Recipe("Belt", 1, 40, 45, 50, "trainer", 0, None, {"Cloth": 2}, makes="Belt")], far=False)
    m = _market({"Cloth": 100, "Dust": 60, "Belt": 999}, {"Belt": 50})
    plain = pp.build_plan(prof, m, pp.Setup(start=1, target=20, level=60))
    belt, dust = m.ids["belt"][0], m.ids["dust"][0]
    m.disenchant = {belt: [[dust, 1.0, 2.0, 5]]}                    # five disenchants seen: too few to trust
    assert m.craft_value("Belt") == (50, "merchant")
    m.disenchant = {belt: [[dust, 1.0, 2.0, 500]]}                  # 2 Dust at 60c, less the 5% cut = 114c
    assert m.craft_value("Belt") == (pytest.approx(114.0), "disenchant")
    de = pp.build_plan(prof, m, pp.Setup(start=1, target=20, level=60))
    assert de["total"] == pytest.approx(plain["total"] - 19 * (114 - 50))
    assert de["steps"][0]["sells_how"] == "disenchant" and "disenchant the crafts" in pp.render(de)
    assert "disenchanted or sold to a merchant" in pp.render(de) and "disenchant" not in pp.render(plain)


def test_a_traded_drop_pattern_costs_what_the_auction_house_lists_it_for():
    recipes = [pp.Recipe("Dear", 1, 40, 45, 50, "trainer", 0, None, {"Cloth": 5}),
               pp.Recipe("Cuffs", 10, 40, 45, 50, "auction", None, None, {"Cloth": 1}, pattern="Pattern: Cuffs")]
    prof = _prof(recipes, far=False)
    plan = pp.build_plan(prof, _market({"Cloth": 100, "Pattern: Cuffs": 700}), pp.Setup(start=1, target=30, level=60))
    assert [s["recipe"] for s in plan["steps"]] == ["Dear", "Cuffs"] and plan["fee_total"] == 700
    assert plan["fee_unknown"] == 0
    none = pp.build_plan(prof, _market({"Cloth": 100}), pp.Setup(start=1, target=30, level=60))
    assert none["fee_unknown"] == 1                                 # no listing today: the fee reads "not listed"


def test_a_recipe_learned_at_a_rank_cap_belongs_to_that_ranks_trainer():
    # Dec 26: `learn < teaches_to` sent the recipes learned at exactly the cap to the next trainer (a second trip)
    at_cap = pp.Recipe("AtCap", 50, 60, 70, 80, "trainer", 0, None, {"Dust": 1})
    above = pp.Recipe("Above", 51, 60, 70, 80, "trainer", 0, None, {"Dust": 1})
    prof = _prof([at_cap, above])
    assert pp.trainer_for(prof, "horde", at_cap)["stop"] == "Home"
    assert pp.trainer_for(prof, "horde", above)["stop"] == "Far"
    assert pp.trainer_for(prof, "horde", pp.Recipe("Past", 101, 110, 120, 130, "trainer", 0, None, {"Dust": 1})) is None


def test_a_pattern_behind_a_reputation_or_a_quest_is_not_planned_unless_asked_for_or_known():
    # Dec 26: the Silithus patterns (Cenarion Circle Honored) were planned as plain vendor buys while he was Neutral
    recipes = [pp.Recipe("Dear", 1, 40, 45, 50, "trainer", 0, None, {"Cloth": 5}, makes="Dear"),
               pp.Recipe("Gated", 1, 40, 45, 50, "reputation", 300, None, {"Cloth": 1}, makes="Gated", stop="Home",
                         requires="Circle - Honored"),
               pp.Recipe("Quested", 1, 40, 45, 50, "quest", None, None, {"Cloth": 2}, makes="Quested")]
    prof = _prof(recipes, far=False)
    prof.ranks = prof.ranks[:1]
    base = _market({"Cloth": 100}, {"Dear": 1, "Gated": 1, "Quested": 1})
    daily = _daily(base, {"Gated": [(900, 20)] * 3, "Quested": [(900, 20)] * 3})
    hourly = pd.DataFrame([{"ts": pd.Timestamp(NOW) - pd.Timedelta(hours=h), "item": i, "min": v["min"], "qty": 500,
                            "d25": 400} for i, v in base.latest.items() for h in (1, 2)])
    m = pp.Market(hourly, daily, base.meta, {}, NOW)
    plain = pp.build_plan(prof, m, pp.Setup(start=1, target=30))
    assert {s["recipe"] for s in plain["steps"]} == {"Dear"}
    assert plain["auction_crafts"] == [] and plain["requires"] == {} and plain["detours"] == []
    assert "Needs a standing" not in pp.render(plain)
    asked = pp.build_plan(prof, m, pp.Setup(start=1, target=30, sources=("trainer", "vendor", "auction", "reputation")))
    assert {s["recipe"] for s in asked["steps"]} == {"Gated"} and asked["fee_total"] == 300
    assert asked["requires"] == {"Gated": "Circle - Honored"}
    assert "Needs a standing or a quest the plan can't check: Gated: Circle - Honored." in pp.render(asked)
    assert [a["makes"] for a in asked["auction_crafts"]] == ["Gated"] and "needs Circle - Honored" in pp.render(asked)
    quest = pp.build_plan(prof, m, pp.Setup(start=1, target=30, sources=("trainer", "quest")))
    assert {s["recipe"] for s in quest["steps"]} == {"Quested"} and quest["fee_unknown"] == 1
    known = pp.build_plan(prof, m, pp.Setup(start=1, target=30, known=frozenset({"Gated"})))   # he has it: no question
    assert {s["recipe"] for s in known["steps"]} == {"Gated"} and known["requires"] == {} and known["fee_total"] == 0
    # a standing-gated vendor off the trainer trips is not offered as a detour either
    recipes[1].stop = "Elsewhere"
    off = pp.build_plan(prof, m, pp.Setup(start=1, target=30, sources=("trainer", "vendor", "auction", "reputation")))
    assert {s["recipe"] for s in off["steps"]} == {"Dear"} and off["detours"] == []
    # ... and a plain vendor at the same stop is offered without it
    recipes.append(pp.Recipe("Sold", 1, 40, 45, 50, "vendor", 100, None, {"Cloth": 4}, makes="Sold", stop="Elsewhere"))
    both = pp.build_plan(_prof(recipes, far=False), m, pp.Setup(start=1, target=30))
    assert [(d["stop"], d["offers"]) for d in both["detours"]] == [("Elsewhere", ["Sold"])]


def test_the_requires_line_is_read_from_the_profession_file(tmp_path):
    f = tmp_path / "t.yaml"
    f.write_text("profession: T\ncap: 50\nranks: []\ntrainers: {}\ntools: {}\nrecipes:\n"
                 "  - [A, 1, 2, 3, 4, reputation, 100, null, {X: 1}, {requires: Timbermaw Hold - Honored}]\n"
                 "  - [B, 1, 2, 3, 4, trainer, 100, null, {X: 1}]\n", encoding="utf-8")
    prof = pp.load_profession(f)
    assert prof.recipe("A").requires == "Timbermaw Hold - Honored" and prof.recipe("B").requires is None
