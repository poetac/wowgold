"""Group definitions for the Hardcore launch pack: write groups.csv (group, band, item, id, item level)."""
import argparse
import csv
import sys
from pathlib import Path

G = {
    "cloth": [("1-5 Linen", "Linen Cloth"), ("2-15 Wool", "Wool Cloth"), ("3-25 Silk", "Silk Cloth"),
              ("4-35 Mageweave", "Mageweave Cloth"), ("5-50 Runecloth", "Runecloth")],
    "bolt": [("1-5 Linen", "Bolt of Linen Cloth"), ("2-15 Wool", "Bolt of Woolen Cloth"), ("3-25 Silk", "Bolt of Silk Cloth"),
             ("4-35 Mageweave", "Bolt of Mageweave"), ("5-50 Runecloth", "Bolt of Runecloth")],
    "ore": [("1 Copper", "Copper Ore"), ("2 Tin", "Tin Ore"), ("3 Iron", "Iron Ore"), ("4 Mithril", "Mithril Ore"),
            ("5 Thorium", "Thorium Ore")],
    "bar": [("1 Copper", "Copper Bar"), ("2 Tin/Bronze", "Tin Bar"), ("2 Tin/Bronze", "Bronze Bar"), ("3 Iron", "Iron Bar"),
            ("3 Iron", "Steel Bar"), ("4 Mithril", "Mithril Bar"), ("5 Thorium", "Thorium Bar")],
    "stone": [("1 Copper", "Rough Stone"), ("2 Tin/Bronze", "Coarse Stone"), ("3 Iron", "Heavy Stone"),
              ("4 Mithril", "Solid Stone"), ("5 Thorium", "Dense Stone")],
    "herb": [("1 skill 1-70", n) for n in ("Peacebloom", "Silverleaf", "Earthroot", "Mageroyal")]
    + [("2 skill 70-150", n) for n in ("Briarthorn", "Stranglekelp", "Bruiseweed", "Wild Steelbloom", "Grave Moss",
                                        "Kingsblood")]
    + [("3 skill 150-205", n) for n in ("Liferoot", "Fadeleaf", "Goldthorn", "Khadgar's Whisker", "Wintersbite",
                                         "Firebloom")]
    + [("4 skill 205-250", n) for n in ("Purple Lotus", "Arthas' Tears", "Sungrass", "Blindweed", "Ghost Mushroom",
                                         "Gromsblood")]
    + [("5 skill 250-300", n) for n in ("Golden Sansam", "Dreamfoil", "Mountain Silversage", "Plaguebloom", "Icecap")],
    "leather": [("1 Light", "Light Leather"), ("2 Medium", "Medium Leather"), ("3 Heavy", "Heavy Leather"),
                ("4 Thick", "Thick Leather"), ("5 Rugged", "Rugged Leather")],
    "lowlevel_gather": [("pattern 2", n) for n in ("Linen Cloth", "Wool Cloth", "Copper Ore", "Copper Bar", "Tin Ore",
                                                   "Rough Stone", "Peacebloom", "Silverleaf", "Earthroot", "Mageroyal",
                                                   "Briarthorn", "Bruiseweed", "Light Leather", "Medium Leather")],
    "bag": [("1 6-slot", "Small Brown Pouch"), ("1 6-slot", "Linen Bag"), ("2 8-slot", "Woolen Bag"),
            ("2 8-slot", "Red Linen Bag"), ("3 10-slot", "Small Silk Pack"), ("3 10-slot", "Green Woolen Bag"),
            ("4 12-slot", "Mageweave Bag"), ("4 12-slot", "Red Woolen Bag"), ("5 14-slot", "Runecloth Bag")],
    "potion": [("heal 1", "Minor Healing Potion"), ("heal 2", "Lesser Healing Potion"), ("heal 3", "Healing Potion"),
               ("heal 4", "Greater Healing Potion"), ("heal 5", "Superior Healing Potion"), ("heal 6", "Major Healing Potion"),
               ("mana 1", "Minor Mana Potion"), ("mana 2", "Lesser Mana Potion"), ("mana 3", "Mana Potion"),
               ("mana 4", "Greater Mana Potion"), ("mana 5", "Superior Mana Potion"), ("mana 6", "Major Mana Potion")],
    "bandage": [("1 Linen", "Linen Bandage"), ("1 Linen", "Heavy Linen Bandage"), ("2 Wool", "Wool Bandage"),
                ("2 Wool", "Heavy Wool Bandage"), ("3 Silk", "Silk Bandage"), ("3 Silk", "Heavy Silk Bandage"),
                ("4 Mageweave", "Mageweave Bandage"), ("4 Mageweave", "Heavy Mageweave Bandage"),
                ("5 Runecloth", "Runecloth Bandage"), ("5 Runecloth", "Heavy Runecloth Bandage")],
    "enchanting": [("1 dust", "Strange Dust"), ("2 dust", "Soul Dust"), ("3 dust", "Vision Dust"), ("4 dust", "Dream Dust"),
                   ("5 dust", "Illusion Dust"),
                   ("1 essence", "Lesser Magic Essence"), ("1 essence", "Greater Magic Essence"),
                   ("2 essence", "Lesser Astral Essence"), ("2 essence", "Greater Astral Essence"),
                   ("3 essence", "Lesser Mystic Essence"), ("3 essence", "Greater Mystic Essence"),
                   ("4 essence", "Lesser Nether Essence"), ("4 essence", "Greater Nether Essence"),
                   ("5 essence", "Lesser Eternal Essence"), ("5 essence", "Greater Eternal Essence"),
                   ("1 shard", "Small Glimmering Shard"), ("1 shard", "Large Glimmering Shard"),
                   ("2 shard", "Small Glowing Shard"), ("2 shard", "Large Glowing Shard"),
                   ("3 shard", "Small Radiant Shard"), ("3 shard", "Large Radiant Shard"),
                   ("4 shard", "Small Brilliant Shard"), ("4 shard", "Large Brilliant Shard")],
    "endgame": [("endgame", n) for n in ("Arcane Crystal", "Black Lotus", "Mooncloth", "Arcanite Bar",
                                          "Greater Eternal Essence", "Large Brilliant Shard", "Nexus Crystal",
                                          "Essence of Fire", "Essence of Earth", "Essence of Water", "Essence of Air",
                                          "Essence of Undeath", "Living Essence")],
}
# The card baskets (research/predictions/hardcore/TEMPLATE-*.yaml), chosen before any Hardcore price exists.
CARDS = {
    "card_hc_starter": ["Peacebloom", "Silverleaf", "Earthroot", "Mageroyal", "Light Leather", "Copper Ore", "Copper Bar",
                        "Rough Stone", "Linen Cloth"],
    "card_hc_band2": ["Wool Cloth", "Briarthorn", "Bruiseweed", "Wild Steelbloom", "Kingsblood", "Medium Leather",
                      "Tin Ore", "Bronze Bar", "Coarse Stone"],
    "card_hc_crafted": ["Lesser Healing Potion", "Healing Potion", "Minor Mana Potion", "Lesser Mana Potion", "Woolen Bag",
                        "Small Silk Pack"],
    "card_hc_ench_low": ["Strange Dust", "Lesser Magic Essence", "Greater Magic Essence", "Small Glimmering Shard",
                         "Lesser Astral Essence"],
    "card_normal_leveling": ["Wool Cloth", "Mageweave Cloth", "Iron Ore", "Mithril Ore", "Light Leather", "Heavy Leather",
                             "Thick Leather", "Briarthorn", "Kingsblood", "Goldthorn", "Fadeleaf", "Copper Bar"],
}
for _g, _names in CARDS.items():
    G[_g] = [("card", _n) for _n in _names]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--src", required=True)
    ap.add_argument("--data", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    sys.path.insert(0, a.src)
    from wowgold.store import Store
    meta = Store(a.data, "/tmp/wg-cache").load_items_meta()
    ids = {}
    for i, m in sorted(meta.items()):
        if m.get("name"):
            ids.setdefault(m["name"].lower(), (int(i), m.get("level")))
    rows, missing = [], []
    for g, items in G.items():
        for band, n in items:
            if n.lower() in ids:
                i, lvl = ids[n.lower()]
                rows.append((g, band, n, i, lvl))
            else:
                missing.append(n)
    with Path(a.out).open("w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["group", "band", "item", "id", "item_level"])
        w.writerows(rows)
    print(len(rows), "rows; unknown names:", missing)


if __name__ == "__main__":
    main()
