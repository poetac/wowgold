"""The gear library (library/gear) answers from our own files: every build loads, loadouts are whole and legal."""
import pytest

from wowgold import bis


def test_every_build_has_every_level():
    assert len(bis.specs()) == 25
    for spec in bis.specs():
        d = bis.spec_data(spec)
        assert set(map(int, d["levels"])) == set(range(d["start"], 61)), spec


@pytest.mark.parametrize("spec", ["priest_holy", "rogue_combat", "warrior_fury", "hunter_ranged", "paladin_prot"])
def test_loadout_is_whole_and_wearable(spec):
    it = bis.items()
    for level in (20, 40, 60):
        lo = bis.loadout(spec, level, "Horde")
        slots = [r["slot"] for r in lo["rows"]]
        assert slots.count("Finger") == 2 and slots.count("Trinket") == 2
        rings = [r["key"].split(":")[0] for r in lo["rows"] if r["slot"] == "Finger"]
        assert len(set(rings)) == 2
        for r in lo["rows"]:
            item = it[int(r["key"].split(":")[0])]
            assert (item.get("req") or 0) <= level
            assert item.get("faction") in (None, "Horde")
            assert not any(s.get("rank_gear") for s in item.get("sources", []))


def test_holy_priest_60_matches_the_checked_raid_list():
    names = {r["name"] for r in bis.loadout("priest_holy", 60)["rows"]}
    # research/priest/bis-60.md (Dec 26, 2026): the every-source list built by hand for his priest
    for n in ("Circlet of Preserved Moments", "Truefaith Vestments", "Lucid Slumber Leggings", "Belt of Restorative Gales",
              "Shackles of Lost Sisters", "Shroud of Vitality", "Astraea's Promise"):
        assert n in names


def test_slot_list_filters_by_source_and_side():
    rows = bis.slot_list("priest_holy", 60, "Head", "Horde", ["quest"], top=5)
    assert rows and all("quest" in r["source"] for r in rows)


def test_item_facts():
    torch = bis.find_items("Torch of Light")[0]
    assert torch["notes"] and "raid trash" in torch["notes"][0]["note"]
    assert any(s["kind"] == "crafted" for s in torch["sources"])
