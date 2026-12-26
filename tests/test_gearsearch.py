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


SUFFIXES = pd.DataFrame(
    [(f"2026-12-{d:02d}", 2, "4", 6000, 6500, 2) for d in range(18, 25)]          # of the Owl, 60s for a week
    + [("2026-12-25", 2, "4", 4500, 6000, 3),                                      # 25% under: cheap
       ("2026-12-25", 2, "12", 9000, 9000, 1), ("2026-12-24", 2, "12", 3000, 3000, 1),
       ("2026-12-25", 2, "of the Sorcerer", 20000, 20000, 1),
       ("2026-12-25", 3, "4", 50000, 50000, 1),
       ("2026-12-24", 1, "6", 100, 100, 1),                                        # not listed on the newest scan day
       ("2026-12-25", 6, "4", 1, 1, 1)],                                           # cloth is not gear
    columns=["day", "item", "suffix", "min_low", "min_high", "qty"])


def test_suffix_rows_price_each_suffix_on_its_own():
    rows = gs.search(META, DAILY, suffix="all", suffixes=SUFFIXES, quality="uncommon")
    assert [(r["item"], r["suffix_id"]) for r in rows] == [(3, "4"), (2, "4"), (2, "12"), (2, "of the Sorcerer")]
    assert [r["name"] for r in rows] == ["Vorpal Dagger of the Owl", "Bandit Boots of the Owl",
                                         "Bandit Boots (suffix 12)", "Bandit Boots of the Sorcerer"]
    owl = rows[1]
    assert (owl["day"], owl["src"], owl["price"], owl["units"], owl["suffix_name"]) == ("2026-12-25", "scan", 4500, 3, "of the Owl")
    assert (owl["usual"], owl["days"], owl["hist"], owl["vs"], owl["note"], owl["suffix"]) == (6000, 7, 8, 0.75, "cheap", True)
    assert (rows[2]["usual"], rows[2]["days"], rows[2]["note"]) == (3000, 1, "dear")
    assert rows[3]["usual"] is None and rows[3]["vs"] is None
    # one suffix by number or by a measured name; the number of a spelled key finds it too
    assert [(r["item"], r["suffix_id"]) for r in gs.search(META, DAILY, suffix="owl", suffixes=SUFFIXES)] == [(3, "4"), (2, "4")]
    assert [r["suffix_id"] for r in gs.search(META, DAILY, suffix="12", suffixes=SUFFIXES)] == ["12"]
    assert [r["suffix_id"] for r in gs.search(META, DAILY, suffix="30", suffixes=SUFFIXES)] == ["of the Sorcerer"]
    assert [r["item"] for r in gs.search(META, DAILY, suffix="4", suffixes=SUFFIXES, type=["leather"], max_price=5000)] == [2]
    assert gs.search(META, DAILY, suffix="6", suffixes=SUFFIXES) == []
    # without --suffix nothing changes: one row a base item
    assert [r["item"] for r in gs.search(META, DAILY, suffixes=SUFFIXES, type=["leather"], min_level=30, max_level=38)] == [1, 2]
    assert "suffix_id" not in gs.search(META, DAILY, suffixes=SUFFIXES)[0]


def test_suffix_search_says_when_it_cannot_answer():
    with pytest.raises(ValueError, match="No per-suffix rows yet"):
        gs.search(META, DAILY, suffix="owl")
    with pytest.raises(ValueError, match="No per-suffix rows yet"):
        gs.search(META, DAILY, suffix="12", suffixes=SUFFIXES.iloc[0:0])
    with pytest.raises(ValueError, match="names measured so far"):
        gs.search(META, DAILY, suffix="monkey", suffixes=SUFFIXES)


def test_suffix_report_names_the_known_and_numbers_the_rest():
    text = gs.report(gs.search(META, DAILY, suffix="all", suffixes=SUFFIXES), 114, suffix_known=True)
    assert "Bandit Boots of the Owl" in text and "Bandit Boots (suffix 12)" in text
    assert "2026-12-25 (his Auctionator scan)" in text and "any suffix" not in text
    assert "One row a suffix" in text and "7 of 52" in text and "38 = of the Defender" in text


def test_the_command_reads_the_suffix_files(tmp_path, monkeypatch, capsys):
    import json
    from types import SimpleNamespace

    from wowgold import cli
    from wowgold.store import Store

    data = tmp_path / "data"
    monkeypatch.setenv("WOWGOLD_DATA", str(data))
    monkeypatch.setenv("WOWGOLD_CACHE", str(tmp_path / "cache"))
    store = Store(data, tmp_path / "cache")
    store.append_jsonl("static/items.jsonl", [META[2], META[3]])
    (data / "daily" / "114").mkdir(parents=True)
    full = DAILY.assign(mkt_last=DAILY["mkt_avg"], p50_avg=0, qty_max=1, n_avg=1, sold_lo=0, sold_hi=0, new_qty=0,
                        hours_covered=24.0, sold_sure=0)
    full.to_csv(data / "daily" / "114" / "2026-12.csv", index=False, encoding="utf-8")
    sdir = data / "backfill" / "auctionator" / "pve-horde" / "suffix"
    sdir.mkdir(parents=True)
    for day, g in SUFFIXES.groupby("day"):
        g.drop(columns=["day"]).to_csv(sdir / f"{day}.csv", index=False, encoding="utf-8")
    args = dict(house=114, no_scan=False, slot=None, type=None, kind=None, min_level=0, max_level=60,
                quality="uncommon", name=None, max_price=None, sort="level", top=40, json=True)
    assert cli.cmd_gear_search(SimpleNamespace(**args, suffix="owl")) == 0
    rows = json.loads(capsys.readouterr().out)
    assert [(r["item"], r["suffix_id"], r["price"], r["usual"]) for r in rows] == [(3, "4", 50000.0, None), (2, "4", 4500.0, 6000.0)]
    assert cli.cmd_gear_search(SimpleNamespace(**{**args, "json": False}, suffix="12")) == 0
    assert "Bandit Boots (suffix 12)" in capsys.readouterr().out
    assert cli.cmd_gear_search(SimpleNamespace(**args, suffix="monkey")) == 2
    assert "names measured so far" in capsys.readouterr().out
    assert cli.cmd_gear_search(SimpleNamespace(**args, suffix=None)) == 0
    assert [r["item"] for r in json.loads(capsys.readouterr().out)] == [3, 2]
