"""Merchant's Favor and the trade factions (favor.py): crates, writs, the road to Honored, targets, the city."""
from pathlib import Path

from wowgold import favor

CFG = {
    "standings": {"neutral": 0, "friendly": 3000, "honored": 9000, "revered": 21000, "exalted": 42000},
    "silver_back_per_favor": 50,
    "favor_per_crate": {"journeyman": [10, 20], "expert": [15, 30]},
    "crates": {
        "Waylaid Crate: Expert Textiles": {"tier": "expert", "bundles": {"Mageweave Cloth": 40, "Heavy Leather": 20}},
        "Waylaid Crate: Expert Fabrics": {"tier": "expert", "crafted": True, "bundles": {"Bolt of Mageweave": 8}},
        "Waylaid Crate: Journeyman Ore": {"tier": "journeyman", "bundles": {"Iron Ore": 20}},
    },
    "quests": [{"id": "a", "rep": 2000, "favor": 50, "crates": 1, "writs": 0},
               {"id": "b", "rep": 3000, "favor": 25, "crates": 3, "writs": 0},
               {"id": "c", "rep": 4000, "favor": 30, "crates": 0, "writs": 3}],
    "writs": {"tiers": {"journeyman": {"rep": 175, "coin_max": 10000, "min_level": 0},
                        "expert": {"rep": 225, "coin_max": 25000, "min_level": 20},
                        "artisan": {"rep": 300, "coin_max": 60000, "min_level": 35}},
              "tier_by_item_level": {"expert": 35, "artisan": 45}, "coin_share": 0.5,
              "bundle_items": {"Crafted Solid Shot": 200}},
    "receipt": {"favor": 15, "rep": 50, "needs": "friendly"},
    "favor_targets": [{"name": "Enchant Necklace - Healing Power", "favor": 120, "standing": "friendly",
                       "profession": "Enchanting", "skill": 210},
                      {"name": "Recipe: Wicked Smoothie", "favor": 90, "standing": "honored", "profession": "Cooking",
                       "skill": None}],
    "city": {"faction_id": 68, "name": "Undercity", "honored_saves_g": 100, "donations": [
        {"name": "Wool", "cloth": "Wool Cloth", "qty": 60, "rep": 350, "level": 12},
        {"name": "Runecloth", "cloth": "Runecloth", "qty": 60, "rep": 350, "level": 50}]},
    "faction_names": {"trade": ["Durotar Supply and Logistics"]},
    "currency_names": ["Merchant's Favor"],
}
PRICES = {"Waylaid Crate: Expert Textiles": 1000, "Mageweave Cloth": 100, "Heavy Leather": 150,
          "Waylaid Crate: Expert Fabrics": 20000, "Bolt of Mageweave": 1000,
          "Waylaid Crate: Journeyman Ore": 5, "Iron Ore": 500,
          "Craftsman's Writ: Cheap Thing": 3000, "Cheap Thing": 2000,       # level 40: expert, 5,000 for 225
          "Craftsman's Writ: Dear Thing": 50000, "Dear Thing": 50000,       # level 20: journeyman
          "Craftsman's Writ: Crafted Solid Shot": 1000, "Crafted Solid Shot": 10,
          "Craftsman's Writ: High Thing": 100, "High Thing": 100,           # level 50: artisan
          "Wool Cloth": 200, "Runecloth": 500}
META = {1: {"name": "Cheap Thing", "level": 40}, 2: {"name": "Craftsman's Writ: Cheap Thing"},
        3: {"name": "Dear Thing", "level": 20}, 4: {"name": "Craftsman's Writ: Dear Thing"},
        5: {"name": "Crafted Solid Shot", "level": 35}, 6: {"name": "Craftsman's Writ: Crafted Solid Shot"},
        7: {"name": "High Thing", "level": 50}, 8: {"name": "Craftsman's Writ: High Thing"},
        9: {"name": "Craftsman's Writ: Unlisted Thing"}}
INV = {"chars": {"m": {"level": 46, "professions": [{"name": "Enchanting", "rank": 150}, {"name": "Cooking", "rank": 289}],
                       "reps": {"68": {"name": "Undercity", "standing": 5, "value": 7000, "min": 3000, "max": 9000},
                                "2001": {"name": "Durotar Supply and Logistics", "standing": 4, "value": 0,
                                         "min": 0, "max": 3000}},
                       "currency": {"3402": {"name": "Merchant's Favor", "quantity": 40}}},
                 "alt": {"level": 16}}}


def price(n):
    return PRICES.get(n)


def test_crates_take_the_cheapest_bundle_and_pay_silver_back():
    cs = {c.name: c for c in favor.crates(CFG, price)}
    t = cs["Waylaid Crate: Expert Textiles"]
    # 40 Mageweave = 4,000 beats 20 Heavy Leather = 3,000? no: leather is cheaper
    assert (t.bundle, t.bundle_qty, t.bundle_cost, t.favor) == ("Heavy Leather", 20, 3000, 15)
    assert t.bought == (1000 + 3000 - 15 * 50) / 15 and t.looted == (3000 - 750) / 15
    f = cs["Waylaid Crate: Expert Fabrics"]
    assert f.crafted and f.favor == 30 and f.outlay == 28000
    assert favor.cheapest(list(cs.values()), "bought").name == "Waylaid Crate: Expert Textiles"


def test_writs_are_tiered_by_item_level_priced_with_their_item_and_sorted():
    ws = favor.writs(CFG, price, META, level=46)
    assert [w.item for w in ws] == ["High Thing", "Crafted Solid Shot", "Cheap Thing", "Dear Thing"]
    high, shot = ws[0], ws[1]
    assert (high.tier, high.rep) == ("artisan", 300) and high.coin == 30000
    assert shot.qty == 200 and shot.gross == 1000 + 200 * 10 and shot.tier == "expert"
    # an artisan writ needs level 35: a level 30 character never sees it
    assert "High Thing" not in [w.item for w in favor.writs(CFG, price, META, level=30)]


def test_honored_road_counts_the_three_quests_their_crates_and_writs():
    cs, ws = favor.crates(CFG, price), favor.writs(CFG, price, META, 46)
    road = favor.honored_road(CFG, cs, ws)
    assert road["crates"] == 4 and road["writs"] == 3
    assert road["rep"] == 9000 + 300 + 225 + 225 and road["honored"]
    assert road["favor"] == 105 + 4 * 15
    assert road["cost"] == 4 * 4000 + (200 + 3000 + 5000)


def test_beyond_honored_uses_the_remaining_writs_then_receipts():
    ws = favor.writs(CFG, price, META, 46)
    r = favor.rep_after(CFG, ws, have=9750, need=9900, skip=3, cpf=100)
    assert (r["writs"], r["receipts"], r["cost"]) == (1, 0, 100000)
    r = favor.rep_after(CFG, ws, have=9750, need=10500, skip=3, cpf=100)   # 175 from the writ, 575 by receipts
    assert (r["writs"], r["receipts"]) == (1, 12) and r["cost"] == 100000 + 12 * 15 * 100
    assert favor.rep_after(CFG, ws, 9750, 10500, skip=3, cpf=None)["cost"] is None


def test_assess_reads_his_synced_state_and_prices_targets_and_city():
    a = favor.assess(CFG, price, META, INV)
    me = a["me"]
    assert me["level"] == 46 and me["favor"] == 40 and me["trade"]["value"] == 0 and me["city"]["value"] == 7000
    t = a["targets"]
    assert t[0]["skill_ok"] is False and t[1]["skill_ok"] is True
    assert t[1]["running"] == 210 and t[1]["gold_to_go"] == (210 - 40) * a["cpf"]
    city = {d["name"]: d for d in a["city"]}
    assert city["Wool"]["cost"] == 12000 and city["Wool"]["open"] and not city["Runecloth"]["open"]
    text = "\n".join(favor.lines(a))
    assert "Durotar Supply Neutral 0/3,000" in text and "Undercity Friendly 4,000/6,000" in text
    assert "Merchant's Favor 40" in text and "Honored with Durotar Supply" in text
    assert "## Writs" in favor.table(a)


def test_nothing_synced_and_nothing_priced_say_unknown():
    a = favor.assess(CFG, lambda n: None, META, {})
    assert a["cpf"] is None and a["road"]["cost"] is None and a["writs"] == []
    text = "\n".join(favor.lines(a))
    assert "not synced" in text and "unknown" in text


def test_the_shipped_config_loads_and_has_every_tier():
    cfg = favor.load(Path(__file__).resolve().parents[1] / "config" / "trade_factions.yaml")
    assert len(cfg["crates"]) == 30 and set(cfg["favor_per_crate"]) == {"apprentice", "journeyman", "expert", "artisan"}
    assert sum(q["rep"] for q in cfg["quests"]) == 9000
    assert all(c["tier"] in cfg["favor_per_crate"] for c in cfg["crates"].values())


def test_road_starts_from_his_synced_rep_and_skips_quests_done():
    cs, ws = favor.crates(CFG, price), favor.writs(CFG, price, META, 46)
    road = favor.honored_road(CFG, cs, ws, have=2000)     # Shipping Label done
    assert road["done"] == ["a"] and road["left"] == ["b", "c"]
    assert road["crates"] == 3 and road["writs"] == 3 and road["rep"] == 2000 + 7000 + 300 + 225 + 225
    assert road["favor"] == 55 + 3 * 15 and road["cost"] == 3 * 4000 + (200 + 3000 + 5000)
    # quests all done but short of Honored: writs fill the gap
    cfg = {**CFG, "standings": {**CFG["standings"], "honored": 9400}}
    late = favor.honored_road(cfg, cs, ws, have=9000)
    assert late["crates"] == 0 and late["writs"] == 2 and late["rep"] == 9525 and late["cost"] == 200 + 3000
    a = favor.assess(CFG, price, META, {"chars": {"m": {**INV["chars"]["m"], "reps": {
        "68": {"name": "Undercity", "standing": 6, "value": 16433, "min": 9000, "max": 21000},
        "2587": {"name": "Durotar Supply and Logistics", "standing": 4, "value": 2000, "min": 0, "max": 3000}}}}})
    text = "\n".join(favor.lines(a))
    assert "from 2,000 rep (Neutral 2,000/3,000)" in text and "discount is already his" in text
