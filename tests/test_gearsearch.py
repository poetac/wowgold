"""`wowgold gear-search` (gearsearch.py): gear from the daily all-items file and his scans, by slot, type and level."""
import pandas as pd
import pytest

from wowgold import gearsearch as gs

META = {
    # the three spellings of a slot the item table holds: API, client, the open dataset
    1: {"id": 1, "name": "Nightscape Headband", "class": "Armor", "subclass": "Leather", "inv_type": "HEAD",
        "quality": "UNCOMMON", "req_level": 36, "level": 41},
    2: {"id": 2, "name": "Bandit Boots", "class": "Armor", "subclass": "Leather", "inv_type": "INVTYPE_FEET",
        "quality": "UNCOMMON", "req_level": 30, "level": 35},
    3: {"id": 3, "name": "Vorpal Dagger", "class": "Weapon", "subclass": "Daggers", "inv_type": "One-Hand",
        "quality": "UNCOMMON", "req_level": 38, "level": 43},
    4: {"id": 4, "name": "Big Sword", "class": "Weapon", "subclass": "Two-Handed Swords", "inv_type": "TWOHWEAPON",
        "quality": "RARE", "req_level": 39, "level": 44},
    5: {"id": 5, "name": "Grey Hat", "class": "Armor", "subclass": "Leather", "inv_type": "HEAD", "quality": "POOR",
        "req_level": 35, "level": 40},
    6: {"id": 6, "name": "Mageweave Cloth", "class": "Trade Goods", "subclass": "Cloth", "quality": "COMMON"},
    7: {"id": 7, "name": "Robe of Power", "class": "Armor", "subclass": "Cloth", "inv_type": "ROBE",
        "quality": "RARE", "req_level": 33, "level": 38},
    8: {"id": 8, "missing": True},
}


def _daily(rows):
    cols = ["day", "item", "obs", "min_low", "min_med", "mkt_avg", "d25_avg", "qty_avg"]
    return pd.DataFrame([dict(zip(cols, r)) for r in rows], columns=cols)


DAILY = _daily(
    [(f"2026-12-{d:02d}", 1, 24, 4000, 4000, 4100, 30, 300) for d in range(17, 24)]
    + [("2026-12-24", 1, 24, 2900, 3000, 3100, 30, 300),          # 25% under its usual 40s: cheap
       ("2026-12-22", 2, 10, 5000, 5000, 5000, 2, 2), ("2026-12-24", 2, 12, 9000, 10000, 10000, 1, 1),   # dear
       ("2026-12-24", 3, 3, 20000, 20000, 20000, 1, 1),            # first day listed: no usual price
       ("2026-12-23", 4, 5, 70000, 70000, 70000, 1, 1),            # not listed on the newest day
       ("2026-12-24", 5, 24, 100, 100, 100, 5, 5), ("2026-12-24", 6, 24, 300, 300, 300, 900, 900),
       ("2026-12-24", 7, 24, 30000, 30000, 30000, 2, 2)])


def test_classify_reads_every_spelling_and_skips_what_is_not_gear():
    assert gs.classify(META[1]) == {"kind": "armor", "type": "leather", "slot": "head", "req": 36, "ilvl": 41,
                                    "quality": "UNCOMMON", "name": "Nightscape Headband"}
    assert gs.classify(META[2])["slot"] == "feet"
    assert (gs.classify(META[3])["type"], gs.classify(META[3])["slot"]) == ("dagger", "one-hand")
    assert (gs.classify(META[4])["type"], gs.classify(META[4])["slot"]) == ("sword", "two-hand")
    assert gs.classify(META[7])["slot"] == "chest"
    assert gs.classify(META[6]) is None and gs.classify(META[8]) is None and gs.classify(None) is None
    assert set(gs.gear_table(META)["item"]) == {1, 2, 3, 4, 5, 7}


def test_search_filters_by_level_type_slot_and_quality():
    rows = gs.search(META, DAILY, type=["leather"], min_level=30, max_level=38)
    assert [r["item"] for r in rows] == [1, 2]                     # highest level first; the grey hat is left out
    head = rows[0]
    assert (head["day"], head["src"], head["price"], head["low"]) == ("2026-12-24", "daily", 3000, 2900)
    assert (head["usual"], head["days"], head["hist"], head["vs"], head["note"]) == (4000, 7, 8, 0.75, "cheap")
    assert (rows[1]["usual"], rows[1]["days"], rows[1]["note"]) == (5000, 1, "dear")
    assert [r["item"] for r in gs.search(META, DAILY, type=["leather"], quality="poor", slot=["head"])] == [1, 5]
    assert [r["item"] for r in gs.search(META, DAILY, kind="weapon")] == [3]     # item 4 is not listed on the day
    assert gs.search(META, DAILY, kind="weapon")[0]["vs"] is None
    assert [r["item"] for r in gs.search(META, DAILY, name="robe", quality="rare")] == [7]
    assert [r["item"] for r in gs.search(META, DAILY, max_price=5000)] == [1]
    assert [r["item"] for r in gs.search(META, DAILY, sort="price", top=2)] == [1, 2]
    assert gs.search(META, DAILY, sort="discount")[0]["item"] == 1
    with pytest.raises(ValueError):
        gs.search(META, DAILY, quality="shiny")


def test_a_newer_scan_wins_and_keeps_the_daily_days_as_the_usual_price():
    scans = pd.DataFrame([{"day": "2026-12-25", "item": 1, "min_low": 3500, "min_high": 4200, "qty": 200, "last": 3900.0},
                          {"day": "2026-12-25", "item": 4, "min_low": 60000, "min_high": 60000, "qty": 1, "last": None},
                          {"day": "2026-12-23", "item": 3, "min_low": 1, "min_high": 1, "qty": 1, "last": 1.0}])
    rows = {r["item"]: r for r in gs.search(META, DAILY, scans, quality="uncommon")}
    assert (rows[1]["src"], rows[1]["day"], rows[1]["price"], rows[1]["units"]) == ("scan", "2026-12-25", 3900, 200)
    assert rows[1]["usual"] == 4000 and rows[1]["days"] == 7        # Dec 18-24: six days at 40s and one at 30s
    assert (rows[4]["src"], rows[4]["price"]) == ("scan", 60000)    # no "last": the scan day's lowest
    assert rows[3]["src"] == "daily"                                 # an older scan day changes nothing
    assert rows[2]["src"] == "daily" and rows[2]["day"] == "2026-12-24"


def test_suffix_items_are_marked_and_the_report_says_what_a_price_is():
    rows = gs.search(META, DAILY, type=["leather"], suffix_items=[2])
    assert [r["suffix"] for r in rows] == [False, True]
    text = gs.report(rows, 114, suffix_known=True)
    assert "2026-12-24" in text and "Listings change every hour" in text
    assert "Nightscape Headband" in text and "cheap" in text and "any suffix" in text
    assert "Stats are not in the item table" in text
    assert "does not say which pieces" in gs.report(rows, 114)
    assert gs.report([]).startswith("No gear listed")
    assert gs.search({}, DAILY) == [] and gs.search(META, DAILY.iloc[0:0]) == []


def test_cli_prints_from_a_data_directory(tmp_path, monkeypatch, capsys):
    import json

    from wowgold.cli import main
    (tmp_path / "static").mkdir()
    (tmp_path / "static" / "items.jsonl").write_text("\n".join(json.dumps(r) for r in META.values() if "name" in r), encoding="utf-8")
    (tmp_path / "daily" / "114").mkdir(parents=True)
    full = DAILY.assign(mkt_last=DAILY["mkt_avg"], p50_avg=DAILY["mkt_avg"], qty_max=DAILY["qty_avg"], n_avg=1,
                        sold_lo=0, sold_hi=0, new_qty=0, hours_covered=24.0, sold_sure=0)
    full.to_csv(tmp_path / "daily" / "114" / "2026-12.csv", index=False)
    monkeypatch.setenv("WOWGOLD_DATA", str(tmp_path))
    assert main(["gear-search", "--type", "leather", "--max-level", "38", "--max-price", "50s"]) == 0
    out = capsys.readouterr().out
    assert "Nightscape Headband" in out and "Bandit Boots" not in out
    assert main(["gear-search", "--quality", "shiny"]) == 2
