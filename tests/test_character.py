"""The coach's Character section (character.py): what the addon synced, read back as plain lines."""

from pathlib import Path

from wowgold import character

GEAR_YAML = """
items:
  - {item: Cassandra's Grace, slot: head, healing: 44, use_at: 42, get: ah, where: "world drop"}
  - {item: Mooncloth Circlet, slot: head, healing: 51, use_at: 57, get: ah, where: "Tailoring"}
  - {item: Grimlok's Tribal Vestments, slot: chest, healing: 29, use_at: 42, get: drop, where: "Uldaman, Grimlok"}
  - {item: Band of Bossman, slot: ring, healing: 22, use_at: 40, get: drop, where: "Krol'dok Stronghold"}
  - {item: Other Ring, slot: ring, healing: 10, use_at: 40, get: drop, where: "somewhere"}
  - {item: Nethergeld Cuffs, slot: wrist, healing: 20, use_at: 40, get: craft, where: "Tailoring 205"}
  - {item: Some Off-hand, slot: off-hand, healing: 15, use_at: 40, get: ah, where: "x"}
"""


def setup(tmp_path: Path, **ch) -> tuple[dict, Path]:
    cfg = tmp_path / "config"
    cfg.mkdir()
    (cfg / "gear.yaml").write_text(GEAR_YAML, encoding="utf-8")
    (cfg / "gathering.yaml").write_text("ranks:\n  - {name: Journeyman, cap: 150, level: 10, skill: 50}\n"
                                        "  - {name: Expert, cap: 225, level: 20, skill: 125}\n", encoding="utf-8")
    addon = tmp_path / "addon" / "WowGold"
    addon.mkdir(parents=True)
    (addon / "WowGold.lua").write_text('WG.version = "0.4.0"\n', encoding="utf-8")
    main = {"name": "Edgarr", "level": 46, "professions": [{"name": "Enchanting", "rank": 70, "max": 75}], **ch}
    return {"addon_version": "0.4.0", "chars": {"Edgarr": main, "Glas": {"name": "Glas", "level": 16}}}, cfg


def test_upgrades_are_the_best_listed_pieces_he_can_wear_against_what_he_wears(tmp_path):
    inv, cfg = setup(tmp_path, gearAt=1796775161, sheetApi={"gear": "x"}, gear={
        "1": {"item": 1, "name": "Cassandra's Grace"},                 # healing from gear.yaml: 44
        "5": {"item": 2, "name": "Old Robe", "healing": 5, "dur": 10, "dur_max": 80},
        "11": {"item": 3, "name": "Plain Ring"},                        # no healing number
        "16": {"item": 4, "name": "Staff", "healing": 60},              # two hands: no off-hand suggested
    })
    r = character.build(inv, tmp_path, cfg)
    gr = r["gear"]
    assert gr["healing"] == 44 + 5 + 60 and [w["name"] for w in gr["unknown"]] == ["Plain Ring"]
    ups = [(u["kind"], u["item"]["item"], u["gain"]) for u in gr["upgrades"]]
    # the empty ring slot takes the best ring, the unknown one the next; head is already the best wearable at 46;
    # the crafted cuffs need Tailoring, which the main doesn't have
    assert ups == [("chest", "Grimlok's Tribal Vestments", 24), ("ring", "Band of Bossman", 22),
                   ("ring", "Other Ring", 10)]
    assert "instead of Old Robe (5, healing only), **+24**" in "\n".join(character.lines(r))
    text = "\n".join(character.lines(r))
    assert "Old Robe (chest) is at 12% durability" in text and "Update Goblin Ledger" not in text
    assert "Train Journeyman Enchanting next time you're in town" in text


def test_upgrades_rank_by_the_boss_score_and_leave_out_auction_pieces(tmp_path):
    """Dec 29: the list put Cassandra's Grace (+44 healing, 42g and up) over the Bad Hat he keeps (+37, 17 Int, 17 Spi)."""
    inv, cfg = setup(tmp_path, gear={"1": {"item": 1, "name": "Bad Hat", "healing": 37}})
    (cfg / "gear.yaml").write_text("""
items:
  - {item: Bad Hat, slot: head, healing: 37, use_at: 40, get: quest, where: q, int: 17, spi: 17}
  - {item: Cassandra's Grace, slot: head, healing: 44, use_at: 42, get: ah, where: w, spi: 9}
  - {item: Plain Hood, slot: head, healing: 50, use_at: 42, get: drop, where: d}
""", encoding="utf-8")
    assert character.build(inv, tmp_path, cfg)["gear"]["upgrades"] == []
    with (cfg / "gear.yaml").open("a", encoding="utf-8") as f:       # a worn piece outside `items` has its points
        f.write("  - {item: Rose, slot: off-hand, healing: 40, use_at: 40, get: quest, where: q}\n"
                "worn_points: {Old Tankard: 20.1}\n")
    inv["chars"]["Edgarr"]["gear"].update({"16": {"item": 2, "name": "Dirk", "healing": 9},
                                          "17": {"item": 3, "name": "Old Tankard"}})
    ups = character.build(inv, tmp_path, cfg)["gear"]["upgrades"]
    assert [(u["item"]["item"], u["gain"], u["scored"]) for u in ups] == [("Rose", 20, True)]


def test_talents_reputation_and_merchants_favor(tmp_path):
    inv, cfg = setup(tmp_path, talentsAt=1796775161,
                     talents={"trees": [{"name": "Discipline", "points": 5}, {"name": "Holy", "points": 31}], "free": 2},
                     reps={"68": {"name": "Undercity", "standing": 5, "value": 7400},
                           "1": {"name": "Durotar Supply and Logistics", "standing": 4, "value": 2500}},
                     currency={"3402": {"name": "Merchant's Favor", "quantity": 1340}})
    text = "\n".join(character.lines(character.build(inv, tmp_path, cfg)))
    assert "Discipline 5 / Holy 31; **2 points unspent**" in text
    assert "**Undercity**: Friendly (7,400); 1,600 to Honored" in text
    assert "Durotar Supply and Logistics: Neutral, 500 to Friendly." in text
    assert "**Merchant's Favor**: 1,340; enough for a profession title, an Advertising License Application; " \
           "next: a Packmule Treat at 1,500." in text
    assert "Gear: not synced yet." in text


def test_an_old_addon_gets_the_one_update_step(tmp_path):
    inv, cfg = setup(tmp_path)
    inv["addon_version"] = "0.3.0"
    text = "\n".join(character.lines(character.build(inv, tmp_path, cfg)))
    assert "**Update Goblin Ledger** (yours: 0.3.0; current: 0.4.0)" in text and "install-sync.ps1" in text
    assert "mac/install.sh" in text      # he plays on the Mac laptop (Dec 25): its update step comes first
    assert "/reload" in text


def test_nothing_synced(tmp_path):
    r = character.build({}, tmp_path, tmp_path)
    assert character.lines(r) == ["- No character synced yet."]
