"""Healing gear (gear.py, config/gear.yaml): the plan file, the picks per level, prices, and the coach section."""
from datetime import date
from pathlib import Path

import yaml

from wowgold import coach, gear

from test_coach import make, settings

ROOT = Path(__file__).resolve().parents[1]


def items(*rows):
    return [gear.Item(*r) for r in rows]


def test_real_plan_loads_clean():
    its, ens, bad = gear.load(ROOT / "config" / "gear.yaml")
    assert bad == []
    assert len(its) >= 40 and len(ens) >= 3
    names = [i.item for i in its]
    assert len(names) == len(set(names)), "an item is listed twice"
    assert {i.get for i in its} == gear.GETS
    # the Forever numbers, not the Classic Era ones the guides copied (research of Dec 14)
    by = {i.item: i for i in its}
    assert by["Truefaith Vestments"].healing == 73 and by["Cassandra's Grace"].healing == 44
    assert by["Nethergeld Cuffs"].use_at == 45 and by["Gilded Sandals"].use_at == 50


def test_load_skips_bad_lines(tmp_path):
    p = tmp_path / "gear.yaml"
    p.write_text(yaml.safe_dump({"items": [
        {"item": "A", "slot": "head", "healing": 10, "use_at": 40, "get": "ah"},
        {"item": "B", "slot": "hat", "healing": 10, "use_at": 40, "get": "ah"},
        {"item": "C", "slot": "head", "healing": "lots", "use_at": 40, "get": "ah"},
        {"item": "D", "slot": "head", "healing": 1, "use_at": 40, "get": "steal"}],
        "enchants": [{"name": "E", "skill": 100, "reagents": {"Dust": 2}}, {"name": "F"}]}), encoding="utf-8")
    its, ens, bad = gear.load(p)
    assert [i.item for i in its] == ["A"] and [e.name for e in ens] == ["E"]
    assert len(bad) == 4
    assert gear.load(tmp_path / "missing.yaml")[2][0].startswith("gear.yaml unreadable")


def test_best_per_slot_keeps_two_rings():
    its = items(("H1", "head", 20, 40, "ah", ""), ("H2", "head", 30, 45, "ah", ""), ("H3", "head", 50, 50, "ah", ""),
                ("R1", "ring", 10, 40, "ah", ""), ("R2", "ring", 12, 40, "ah", ""), ("R3", "ring", 11, 40, "ah", ""))
    assert [i.item for i in gear.best_per_slot(its, 46)] == ["H2", "R2", "R3"]


def test_assess_prices_tags_soon_and_enchants():
    its = items(("Cheap", "head", 44, 42, "ah", "world drop"), ("Dear", "legs", 15, 39, "ah", ""),
                ("Unlisted", "feet", 24, 45, "ah", ""), ("Drop", "weapon", 116, 49, "drop", "Maraudon"),
                ("Craft", "wrist", 20, 48, "craft", "Tailoring 205"), ("Far", "chest", 73, 57, "quest", ""))
    ens = [gear.Enchant("Necklace", "+11", 210, "vendor", (("Dust", 4), ("Shard", 2))),
           gear.Enchant("Bracer", "+16", 1, "rep", (("Dust", 1), ("Nope", 1)))]
    pr = {"Cheap": 50_000, "Dear": 90_000, "Dust": 2_000, "Shard": 17_000}
    us = {"Cheap": 70_000, "Dear": 25_000}
    r = gear.assess(its, ens, 46, 1, pr.get, us.get)
    assert [(b["item"].item, b["tag"]) for b in r["buy"]] == [("Cheap", "cheap"), ("Dear", "dear"),
                                                              ("Unlisted", None)]
    assert [s["item"].item for s in r["soon"]] == ["Drop"]          # Craft hidden (not a tailor), Far too far
    assert [s["item"].item for s in gear.assess(its, ens, 46, 1, pr.get, us.get, tailor=True)["soon"]] == \
        ["Craft", "Drop"]
    neck, bracer = r["enchants"]
    assert neck["cost"] == 4 * 2_000 + 2 * 17_000 and not neck["ready"]
    assert bracer["cost"] is None and bracer["missing"] == ["Nope"] and bracer["ready"]
    text = "\n".join(gear.lines(r))
    assert "head: Cheap, +44 healing (use at 42): 5.0g, usual 7.0g **cheap today**" in text
    assert "legs: Dear, +15 healing (use at 39): 9.0g, usual 2.5g dear today: wait" in text
    assert "feet: Unlisted, +24 healing (use at 45): not listed" in text
    assert "All 2 priced: 14.0g." in text
    assert "49: Drop (weapon, +116): drop, Maraudon" in text
    assert "needs Enchanting 210, you have 1" in text and "unknown (Nope not listed)" in text


def test_unknown_level_says_so():
    r = gear.assess([], [], None, None, lambda n: None, lambda n: None)
    assert gear.lines(r) == ["- Level unknown (no sync): nothing to suggest."]


def test_coach_section(tmp_path):
    store, cfg, pdir = make(tmp_path)
    (cfg / "gear.yaml").write_text(yaml.safe_dump({"items": [
        {"item": "Mooncloth", "slot": "head", "healing": 51, "use_at": 40, "get": "ah", "where": "test"},
        {"item": "Charstone Dirk", "slot": "weapon", "healing": 116, "use_at": 49, "get": "drop", "where": "Maraudon"}],
        "enchants": [{"name": "Necklace - Healing Power", "effect": "+11 healing", "skill": 210, "formula": "vendor",
                      "reagents": {"Soul Dust": 4}}]}), encoding="utf-8")
    r = coach.build(store, settings(), cfg, pdir, date(2026, 12, 14))
    gr = r["gear"]
    assert gr["level"] == 44 and gr["rank"] == 1 and gr["day"] == "2026-12-12"
    assert gr["buy"][0]["price"] == 400_000 and gr["buy"][0]["usual"] == 400_000
    assert [s["item"].item for s in gr["soon"]] == ["Charstone Dirk"]
    assert gr["enchants"][0]["cost"] == 4 * 500
    text = coach.render(r)
    assert "## Healing gear (level 44), house 114, 2026-12-12" in text
    assert "head: Mooncloth, +51 healing (use at 40): 40.0g, usual 40.0g" in text
    assert text.index("## Healing gear") < text.index("## Profession signals")


def test_coach_without_plan_hides_section(tmp_path):
    store, cfg, pdir = make(tmp_path)
    text = coach.render(coach.build(store, settings(), cfg, pdir, date(2026, 12, 14)))
    assert "## Healing gear" not in text


def test_score_weighs_spirit_int_and_mp5_by_profile():
    moon = gear.Item("Mooncloth Shoulders", "shoulder", 37, 56, "ah", "", "", 0, 11, 0)
    green = gear.Item("Green of Healing", "shoulder", 44, 50, "ah", "")
    # mana lasts: healing nearly all that counts; mana runs out: Spirit is mana (doc "Holy priest item math", Dec 21)
    assert gear.score(green, "dungeon") > gear.score(moon, "dungeon")
    assert gear.score(moon, "raid") == 37 + 1.34 * 11 > gear.score(green, "raid")
    assert gear.profile(54) == "dungeon" and gear.profile(55) == "raid" and gear.profile(None) == "dungeon"
    assert [i.item for i in gear.best_per_slot([moon, green], 56)] == ["Mooncloth Shoulders"]
    assert [i.item for i in gear.best_per_slot([moon, green], 50)] == ["Green of Healing"]
    assert gear.stats(gear.Item("X", "legs", 37, 56, "drop", "", "", 20, 0, 7)) == "+37 healing, +20 Int, 7 mp5"


def test_real_plan_reads_the_stats():
    by = {i.item: i for i in gear.load(ROOT / "config" / "gear.yaml")[0]}
    assert (by["Bad Hat"].int_, by["Bad Hat"].spi) == (17, 17)
    assert by["Padre's Trousers"].mp5 == 7 and by["Stormcloth Pants"].spi == 15
    assert by["Royal Seal of Eldre'Thalas"].spi == 0          # +16 Spi only underground: not counted
    # with Prayer of Mending's weights (Dec 25) the +37 healing shoulders pass the Int and Spirit mantle; they did
    # not on the Dec 21 weights (Spirit 2.0, Intellect 1.6)
    assert gear.score(by["Mooncloth Shoulders"], "raid") > gear.score(by["Mantle of the Scarlet Crusade"], "raid")
    assert by["Stormcloth Vest"].healing == 58 and by["Stormcloth Vest"].use_at == 40
