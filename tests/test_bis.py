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


def test_flags_say_what_to_check_first():
    # an on-use mana trinket is estimated (not left out), and its unmeasured drop rate is flagged
    rows = bis.slot_list("priest_holy", 60, "Trinket", "Horde", top=10)
    mind = next(r for r in rows if r["name"] == "Mindtap Talisman")
    assert mind["how"] == "fx-est" and "drop rate not measured" in mind["flags"]
    # battleground quartermasters are flagged (no battlegrounds in Hardcore)
    band = next(r for r in bis.find_items("Protector's Band"))
    assert any("battleground" in f for f in bis.flags(band))
    # a crafted piece whose pattern nobody has found
    vest = bis.find_items("Stormcloth Vest")[0]
    assert any("recipe source not recorded" in f for f in bis.flags(vest))


def test_loadout_reports_every_set_bonus_and_unscored_effects():
    for spec in ("priest_holy", "warlock_destro", "warrior_prot"):
        d = bis.spec_data(spec)
        assert isinstance(d.get("unscored"), dict)
        lo = bis.loadout(spec, 60)
        assert "active_sets" in lo and all("flags" in r for r in lo["rows"])
        for s in lo["active_sets"]:
            assert all(isinstance(p, list) and len(p) == 2 for p in s[4])
