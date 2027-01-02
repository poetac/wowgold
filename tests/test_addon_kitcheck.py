# ruff: noqa: F811  (pytest fixtures imported from test_addon are parameters here by design)
"""Goblin Ledger 0.15.0: the kit check (KitCheck.lua). Per spec, which consumables are running, which to take, and the
shared potion and camp cooldowns; display only, and it keeps counting through combat when buffs are hidden."""

import pytest

pytest.importorskip("lupa")

from test_addon import ADDON, _list, login, wow  # noqa: E402,F401

from wowgold import consumables  # noqa: E402

# A level 54 priest: Holy talents in group 1, Shadow in group 2 (Forever names the tree "Shadow Magic"). Item ids are made up; each use spell is the item's id
# plus 100000 (the game's buff carries the use spell's id for elixirs).
KIT = r"""
NOW = 5000
function GetTime() return NOW end
function UnitLevel() return 54 end
WowGoldData = { dataAsOf = T, generated = T - 60, plan = {},
  cons = {
    { k = "leveling", n = "Leveling kit", c = "priest", p = "5 runs", l = {
      { i = 101, n = "Major Healing Potion", q = 5, m = 2, a = 45, b = 60, t = 1, s = "potion" },
      { i = 102, n = "Lobster Stew", q = 25, m = 8, a = 45, b = 60, t = 1, s = "food", sp = "shadow" },
      { i = 103, n = "Sage's Tea", q = 15, m = 6, a = 45, b = 60, t = 1, s = "food", sp = "holy" },
      { i = 104, n = "Fish Bowl", q = 20, m = 6, a = 1, b = 60, t = 1, s = "camp" },
      { i = 105, n = "Lesser Mana Oil", q = 4, m = 2, a = 40, b = 60, t = 2, s = "oil", sp = "holy" },
      { i = 106, n = "Lesser Mageblood Elixir", q = 5, m = 2, a = 1, b = 54, t = 2, s = "elixir-mp5", sp = "holy" },
      { i = 107, n = "Greater Mageblood Elixir", q = 4, m = 2, a = 55, b = 60, t = 2, s = "elixir-mp5", sp = "holy" },
      { i = 108, n = "Cleric's Elixir", q = 5, m = 2, a = 45, b = 54, t = 2, s = "elixir-heal", sp = "holy" },
      { i = 109, n = "Elixir of Greater Intellect", q = 5, m = 2, a = 37, b = 59, t = 2, s = "elixir-int" },
      { i = 110, n = "Major Mana Potion", q = 6, m = 3, a = 49, b = 60, t = 2, s = "potion", sp = "holy" },
      { i = 111, n = "Wizard Oil", q = 1, m = 1, a = 40, b = 60, t = 3, s = "oil", sp = "shadow" },
      { i = 112, n = "Elixir of the Mongoose", q = 2, m = 1, a = 46, b = 60, t = 3, s = "elixir-crit" },
      { i = 113, n = "Elixir of Shadow Power", a = 40, b = 60, t = 4, o = 1, s = "elixir-shadow", sp = "shadow" },
      { i = 115, n = "Elixir of Fortitude", q = 5, m = 2, a = 45, b = 60, t = 2, s = "elixir-health" },
      { i = 116, n = "Rumsey Rum Black Label", q = 10, m = 4, a = 1, b = 60, t = 2, s = "rum" },
      { i = 117, n = "Rumsey Rum", a = 1, b = 60, t = 4, o = 1, s = "rum" },
      { i = 114, n = "Morning Glory Dew", q = 20, m = 10, a = 45, b = 60, t = 1 } } },
    { k = "mage", n = "Mage kit", c = "mage", l = { { i = 201, n = "Healing Potion", q = 5, a = 1, b = 60, s = "potion" } } } } }
COUNT = { [101] = 3, [102] = 20, [103] = 9, [104] = 6, [105] = 1, [106] = 4, [108] = 2, [109] = 0, [110] = 5, [111] = 1 }
C_Item.GetItemCount = function(id) return COUNT[id] or 0 end
C_Item.GetItemSpell = function(id) return "Use " .. id, id + 100000 end
AURAS = {}
C_UnitAuras = { GetAuraDataByIndex = function(unit, i, filter) return AURAS[i] end }
CDS = {}
C_Container.GetItemCooldown = function(id) local c = CDS[id]; if c then return c[1], c[2], 1 end return 0, 0, 1 end
WEAPON = {}
C_Item.GetWeaponEnchantInfo = function(slot) return WEAPON end
C_SpecializationInfo = { GetActiveSpecGroup = function() return GROUP end }
GROUP = 1
INSTANCE = false
function IsInInstance() return INSTANCE, INSTANCE and "party" or "none" end
"""

TALENTS = """
local c = WowGold.Char()
c.talents = { g = 1, tabs = {}, specs = {
  [1] = { tabs = { { n = "Discipline", p = 14 }, { n = "Holy", p = 32 }, { n = "Shadow Magic", p = 0 } } },
  [2] = { tabs = { { n = "Discipline", p = 14 }, { n = "Holy", p = 0 }, { n = "Shadow Magic", p = 32 } } } } }
"""


def setup(wow, full=True):
    wow.execute(KIT)
    g = login(wow)
    wow.execute(TALENTS)
    if full:  # every row (/gl buffs full); the window's default is compact, tested on its own
        wow.execute("WowGold.UI().kitFull = true")
    g.PRINTED = ""
    return g


def rows(wow):
    wow.execute("WowGold.KitCheck.dirty = true; WowGold.KitCheck.Read()")
    d = wow.eval("WowGold.KitCheck.Rows()")
    out = {}
    for r in _list(d.rows):
        out[r["slot"]] = (r["state"], wow.globals().PLAIN(r["text"]))
    return d.spec, out


def test_holy_lists_holy_lines_and_says_what_to_take(wow):
    setup(wow)
    spec, r = rows(wow)
    assert spec == "holy"
    assert r["food"] == ("take", "Sage's Tea (9)")                    # the Holy food, not Lobster Stew
    assert r["elixir-heal"] == ("take", "Cleric's Elixir (2)")
    assert r["elixir-mp5"] == ("take", "Lesser Mageblood Elixir (4)")  # 54: the Lesser line, not the Greater
    assert r["oil"] == ("take", "Lesser Mana Oil (1)")
    assert r["potion"] == ("ready", "Major Mana Potion (5)")         # Holy's potion first
    assert r["camp"] == ("take", "Fish Bowl (6)")                   # no camp buff, off cooldown: place one
    assert r["elixir-int"] == ("buy", "Elixir of Greater Intellect (0)")  # tier 2, none carried
    assert "elixir-shadow" not in r                                        # Shadow's line
    assert "elixir-crit" not in r                                          # tier 3, none carried: not nagged
    wow.execute("COUNT[112] = 2")
    assert rows(wow)[1]["elixir-crit"] == ("could", "Elixir of the Mongoose (2)")   # carried: offered


def test_switching_talent_group_switches_to_the_shadow_lists(wow):
    setup(wow)
    wow.globals().GROUP = 2
    spec, r = rows(wow)
    assert spec == "shadow"
    assert r["food"] == ("take", "Lobster Stew (20)")
    assert r["oil"] == ("could", "Wizard Oil (1)")              # tier 3 for Shadow
    assert r["potion"] == ("ready", "Major Healing Potion (3)")
    assert "elixir-heal" not in r and "elixir-mp5" not in r
    # by hand: /gl buffs holy wins over the talents until /gl buffs auto
    wow.execute('WowGold.Slash("buffs holy")')
    assert rows(wow)[0] == "holy"
    wow.execute('WowGold.Slash("buffs auto")')
    assert rows(wow)[0] == "shadow"


def test_running_buffs_count_down_and_warn_near_the_end(wow):
    g = setup(wow)
    wow.execute("""
      AURAS = { { name = "Well Fed", spellId = 999, expirationTime = NOW + 600 },
                { name = "Mana Regeneration", spellId = 100106, expirationTime = NOW + 3000 },
                { name = "Healing Power", spellId = 100108, expirationTime = NOW + 200 } }
      WEAPON = { { hasEnchant = true, timeLeft = 1500 * 1000, charges = 3, enchantID = 2625 } }
    """)
    _, r = rows(wow)
    assert r["food"] == ("up", "Well Fed 10 min")
    assert r["elixir-mp5"] == ("up", "Lesser Mageblood Elixir 50 min")
    assert r["elixir-heal"] == ("low", "Cleric's Elixir 3:20")
    assert r["oil"] == ("up", "an oil 25 min")
    # a buff from another line of the same slot fills it (a Greater Mageblood drunk at 54)
    wow.execute("AURAS[2].spellId = 100107")
    assert rows(wow)[1]["elixir-mp5"] == ("up", "Greater Mageblood Elixir 50 min")
    # time passes: the window redraws from what it read, without reading again
    g.NOW = 5000 + 590
    wow.execute("WowGold.KitCheck.dirty = false")
    d = wow.eval("WowGold.KitCheck.Rows()")
    food = next(x for x in _list(d.rows) if x["slot"] == "food")
    assert food["state"] == "low" and g.PLAIN(food["text"]) == "Well Fed 0:10"


def test_one_potion_cooldown_for_every_potion(wow):
    g = setup(wow)
    # a healing potion drunk 30 s ago: the mana potion waits too
    wow.execute("CDS = { [101] = { NOW - 30, 120 } }")
    assert rows(wow)[1]["potion"] == ("wait", "1:30")
    # seen from the cast alone (cooldowns hidden): still 2 minutes
    wow.execute("CDS = {}")
    g.FIRE("UNIT_SPELLCAST_SUCCEEDED", "player", "guid", 100110)
    g.NOW = 5000 + 20
    assert rows(wow)[1]["potion"] == ("wait", "1:40")
    g.NOW = 5000 + 121
    assert rows(wow)[1]["potion"][0] == "ready"
    # the camp's hour
    wow.execute("CDS = { [104] = { NOW - 600, 3600 } }")
    assert rows(wow)[1]["camp"] == ("wait", "cd 50 min")


def test_an_oil_is_learned_from_its_cast_and_the_other_specs_oil_is_called_out(wow):
    g = setup(wow)
    g.GROUP = 2   # Shadow applies a Wizard Oil: the next enchant on the weapon is the Wizard Oil
    g.FIRE("UNIT_SPELLCAST_SUCCEEDED", "player", "guid", 100111)
    wow.execute("WEAPON = { { hasEnchant = true, timeLeft = 1700 * 1000, charges = 5, enchantID = 2627 } }")
    assert rows(wow)[1]["oil"] == ("up", "Wizard Oil 28 min")
    assert wow.eval("WowGoldDB.kitOils[2627]") == 111
    g.GROUP = 1   # back to Holy with the Wizard Oil still on
    assert rows(wow)[1]["oil"] == ("take", "swap to Lesser Mana Oil")


def test_in_combat_hidden_buffs_keep_the_last_reading(wow):
    g = setup(wow)
    wow.execute('AURAS = { { name = "Well Fed", spellId = 999, expirationTime = NOW + 600 } }')
    rows(wow)
    wow.execute("""
      issecretvalue = function(v) return v == SECRET end
      SECRET = {}
      AURAS = { SECRET }
    """)
    spec, r = rows(wow)
    assert r["food"] == ("up", "Well Fed 10 min")
    assert wow.eval("WowGold.KitCheck.state.stale") is True
    lines = [g.PLAIN(x) for x in _list(wow.eval("WowGold.KitCheck.ChatLines()"))]
    assert lines[-1] == "  (combat: as of the pull)"


def test_the_window_shows_at_login_draws_rows_and_hides_on_its_switch(wow):
    g = setup(wow)
    wow.execute("WowGold.KitCheck.Apply()")
    f = wow.eval("GoblinLedgerKitCheck")
    assert f.shown
    rs = wow.eval("GoblinLedgerKitCheck.rows")   # frames point back at their parents: read them one by one
    shown = [g.PLAIN(rs[i].text.text_value) for i in range(1, 13) if rs[i].shown]
    assert shown[0] == "Potion: Major Mana Potion (5)" and "Food: Sage's Tea (9)" in shown
    wow.execute('WowGold.Options.Set("kitCheck", false)')
    assert not f.shown
    wow.execute('WowGold.Slash("buffs")')
    assert f.shown
    # the spec word cycles auto -> holy -> shadow -> auto
    wow.execute("GoblinLedgerKitCheck.spec.scripts.OnClick()")
    assert wow.eval("WowGold.UI().kitSpec") == "holy"
    wow.execute("GoblinLedgerKitCheck.spec.scripts.OnClick()")
    assert wow.eval("WowGold.UI().kitSpec") == "shadow"
    wow.execute("GoblinLedgerKitCheck.spec.scripts.OnClick()")
    assert wow.eval("WowGold.UI().kitSpec") is None


def test_a_mage_without_slots_sees_no_window_and_entering_a_dungeon_says_what_is_missing(wow):
    g = setup(wow)
    g.INSTANCE = True
    g.FIRE("PLAYER_ENTERING_WORLD", False, False)
    said = g.PLAIN(g.PRINTED)
    assert "Kit check (Holy): cast Inner Fire, Touch, Fortitude, Spirit, Shadow prot; Sage's Tea (9), Cleric's Elixir (2)" in said and "potion ready" in said
    wow.execute('function UnitClass() return "Mage", "MAGE" end; C_SpellBook = { IsSpellKnown = function() return false end }')
    assert [r for r in _list(wow.eval("WowGold.KitCheck.Rows().rows")) if r["slot"] != "potion"] == []


def test_the_repository_kit_tags_the_priests_slots_for_both_specs():
    kits = consumables.load(ADDON.parents[1] / "config" / "consumables.yaml")
    lines = [ln for k in kits if k["id"] == "leveling" for ln in k["lines"]]
    by = {ln["name"]: (ln["slot"], ln["spec"]) for ln in lines if ln["lo"] <= 55 <= ln["hi"]}
    assert by["Sage's Tea"] == ("food", "holy") and by["Lobster Stew"] == ("food", "shadow")
    assert by["Major Mana Potion"] == ("potion", "holy") and by["Major Healing Potion"] == ("potion", None)
    assert by["Lesser Mana Oil"] == ("oil", "holy") and by["Wizard Oil"] == ("oil", "shadow")
    assert by["Greater Cleric's Elixir"] == ("elixir-heal", "holy")
    assert by["Fish Bowl"] == ("camp", None)
    assert by["Morning Glory Dew"] == (None, None)                     # water: nothing to remind
    out = consumables.addon({"kits": [{**k, "lines": [{**ln, "item": i + 1} for i, ln in enumerate(k["lines"])]}
                                      for k in kits]})
    tea = next(ln for k in out for ln in k["l"] if ln["n"] == "Sage's Tea")
    assert tea["s"] == "food" and tea["sp"] == "holy"


def test_a_bad_slot_or_spec_is_reported(tmp_path):
    from wowgold import configcheck
    raw = {"kits": [{"name": "K", "lines": [{"item": "A", "qty": 1, "slot": "flask-ish"},
                                            {"item": "B", "qty": 1, "spec": "retribution"}]}]}
    errs = configcheck.consumables_errors(raw)
    assert any("slot must be one of" in e for e in errs) and any("spec must be one of" in e for e in errs)


def test_an_older_data_file_without_slots_uses_the_addons_copy_and_the_copy_matches_the_kit(wow):
    import re
    g = setup(wow)
    wow.execute("for _, k in ipairs(WowGoldData.cons) do for _, l in ipairs(k.l) do l.s, l.sp = nil, nil end end")
    spec, r = rows(wow)
    assert r["food"] == ("take", "Sage's Tea (9)") and r["potion"][1] == "Major Mana Potion (5)"
    assert g.PLAIN(g.PRINTED) == ""
    src = (ADDON / "KitCheck.lua").read_text(encoding="utf-8")
    block = src[src.index("K.FALLBACK = {"):src.index("}\n\nlocal LIGHT")]
    copy = {m[0]: (m[1], m[2] or None) for m in re.findall(r'\["([^"]+)"\] = \{ "([^"]+)"(?:, "([^"]+)")? \}', block)}
    kits = consumables.load(ADDON.parents[1] / "config" / "consumables.yaml")
    want = {ln["name"]: (ln["slot"], ln["spec"]) for k in kits for ln in k["lines"] if ln["slot"]}
    assert copy == want


def test_magical_awareness_is_kept_up_while_you_carry_the_attractor(wow):
    g = setup(wow)
    _, r = rows(wow)
    assert "motes" not in r                                              # no Elemental Attractor: no row
    wow.execute("COUNT[281371] = 1")
    _, r = rows(wow)
    assert r["motes"] == ("take", "Elemental Attractor")
    order = [x["slot"] for x in _list(wow.eval("WowGold.KitCheck.Rows().rows"))]
    assert order[:3] == ["potion", "food", "motes"]
    wow.execute('AURAS = { { name = "Magical Awareness", spellId = 1297774, expirationTime = NOW + 6000 } }')
    assert rows(wow)[1]["motes"] == ("up", "Magical Awareness 1 h 40 min")
    g.NOW = 5000 + 5500
    wow.execute("WowGold.KitCheck.dirty = false")
    d = wow.eval("WowGold.KitCheck.Rows()")
    m = next(x for x in _list(d.rows) if x["slot"] == "motes")
    assert m["state"] == "low" and g.PLAIN(m["text"]) == "Magical Awareness 8:20"


def test_one_intellect_elixir_greater_intellect_in_both_specs_and_an_active_sages_fills_the_row(wow):
    """Elixir of the Sages and Greater Intellect share a group (he found they don't stack, Dec 28), and its Spirit adds
    nothing under Divine Spirit (measured in game the same night): both specs ask for Greater Intellect, and a Sages
    that is up fills the row, so nothing is asked on top."""
    g = setup(wow)
    wow.execute("COUNT[109] = 13; COUNT[13447] = 9")
    assert rows(wow)[1]["elixir-int"] == ("take", "Elixir of Greater Intellect (13)")
    wow.execute('AURAS = { { name = "Sages", spellId = 113447, expirationTime = NOW + 3000 } }')
    assert rows(wow)[1]["elixir-int"] == ("up", "Elixir of the Sages 50 min")
    g.GROUP = 2
    wow.execute("AURAS = {}")
    assert rows(wow)[1]["elixir-int"] == ("take", "Elixir of Greater Intellect (13)")


def test_elixir_of_fortitude_is_a_regular_row_in_both_specs(wow):
    """He tested it stacks with Power Word: Fortitude (Dec 28): a counted line, red when down, in Holy and Shadow."""
    g = setup(wow)
    wow.execute("COUNT[115] = 4")
    assert rows(wow)[1]["elixir-health"] == ("take", "Elixir of Fortitude (4)")
    g.GROUP = 2
    assert rows(wow)[1]["elixir-health"] == ("take", "Elixir of Fortitude (4)")
    wow.execute('AURAS = { { name = "Health", spellId = 100115, expirationTime = NOW + 3000 } }')
    assert rows(wow)[1]["elixir-health"] == ("up", "Elixir of Fortitude 50 min")
    kits = consumables.load(ADDON.parents[1] / "config" / "consumables.yaml")
    fort = next(ln for k in kits for ln in k["lines"] if ln["name"] == "Elixir of Fortitude")
    assert (fort["tier"], fort["qty"], fort["min"], fort["optional"], fort["spec"]) == (2, 5, 2, False, None)


def test_a_rum_is_a_regular_row_and_an_older_rum_you_hold_is_pressed(wow):
    """Rums are their own group and stack with his other Stamina buffs (he tested, Dec 28): a counted line in both
    specs; with no Black Label in the bags, the Rumsey Rum he holds is asked for (not offered grey)."""
    g = setup(wow)
    _, r = rows(wow)
    assert r["rum"] == ("buy", "Rumsey Rum Black Label (0)")
    wow.execute("COUNT[117] = 3")
    assert rows(wow)[1]["rum"] == ("take", "Rumsey Rum (3)")
    wow.execute("COUNT[116] = 5")
    assert rows(wow)[1]["rum"] == ("take", "Rumsey Rum Black Label (5)")
    g.GROUP = 2
    wow.execute('AURAS = { { name = "Rumsey Rum", spellId = 100117, expirationTime = NOW + 100 } }')
    assert rows(wow)[1]["rum"] == ("low", "Rumsey Rum 1:40")


SPELLS = r"""
KNOWN = { [588] = true, [10951] = true, [2652] = true, [6346] = true }
C_SpellBook = { IsSpellKnown = function(id) return KNOWN[id] == true end }
SPELLCD = {}
C_Spell = C_Spell or {}
C_Spell.GetSpellCooldown = function(id) local c = SPELLCD[id] or { 0, 0 }
  return { startTime = c[1], duration = c[2], isEnabled = true } end
INGROUP = false
function IsInGroup() return INGROUP end
"""


def test_inner_fire_touch_and_fear_ward_rows(wow):
    """Owner, Dec 28: "reminders for inner fire touch of weakness along with fear ward"."""
    g = setup(wow)
    wow.execute(SPELLS)
    r = rows(wow)[1]
    assert r["innerfire"] == ("take", "cast") and r["touch"] == ("take", "cast")
    assert r["fearward"] == ("cast", "ready")                    # tracked solo too (owner, Dec 31)
    wow.execute("""AURAS = { { name = "Inner Fire", spellId = 10951, expirationTime = NOW + 480, applications = 14 },
                             { name = "Touch of Weakness", spellId = 19254, expirationTime = NOW + 30 } }""")
    r = rows(wow)[1]
    assert r["innerfire"] == ("up", "8:00 · 14")
    assert r["touch"] == ("low", "0:30")
    wow.execute("AURAS[1].applications = 4")
    assert rows(wow)[1]["innerfire"][0] == "low"                 # few charges left
    g.INGROUP = True
    assert rows(wow)[1]["fearward"] == ("cast", "ready")
    wow.execute("SPELLCD[6346] = { NOW - 30, 180 }")             # cast on the tank 30 s ago
    assert rows(wow)[1]["fearward"] == ("wait", "cd 2:30")
    wow.execute('table.insert(AURAS, { name = "Fear Ward", spellId = 6346, expirationTime = NOW + 150 })')
    assert rows(wow)[1]["fearward"] == ("up", "2:30")
    wow.execute("KNOWN = {}")                                    # a spell you don't know gets no row
    r = rows(wow)[1]
    assert "innerfire" not in r and "touch" not in r and "fearward" not in r


def test_the_camp_row_reads_the_camp_buff(wow):
    """Owner, Dec 28: the Fish Bowl and campfire rows were "just about my stock not about cooldowns or buff being on"."""
    setup(wow)
    wow.execute('AURAS = { { name = "Fish Bowl", spellId = 1255254, expirationTime = NOW + 1500 } }')
    assert rows(wow)[1]["camp"] == ("up", "Fish Bowl 25 min")
    wow.execute('AURAS = { { name = "Cozy Fire", spellId = 1232234, expirationTime = 0 } }')
    assert rows(wow)[1]["camp"] == ("up", "Cozy Fire")
    wow.execute("AURAS = {}; CDS = { [104] = { NOW - 600, 3600 } }")   # buff gone, camp still cooling
    assert rows(wow)[1]["camp"] == ("wait", "cd 50 min")
    seen = wow.eval("WowGoldDB.kitAuras")
    assert seen["Fish Bowl"] == 1255254 and seen["Cozy Fire"] == 1232234   # kept for the sync


def test_compact_window_shows_only_what_needs_you(wow):
    """Owner, Dec 28: "make the ui smaller so it doesn't get in the way during dungeons"."""
    setup(wow, full=False)
    wow.execute("""AURAS = { { name = "Well Fed", spellId = 999, expirationTime = NOW + 600 } }""")
    wow.execute("WowGold.KitCheck.dirty = true; WowGold.KitCheck.Read()")
    d = wow.eval("WowGold.KitCheck.Rows()")
    slots = [x["slot"] for x in _list(d.rows)]
    assert "food" not in slots and "potion" not in slots and "elixir-heal" in slots   # potions carried: no row
    assert d.hidden >= 1
    wow.execute('WowGold.Slash("buffs full")')
    assert "food" in rows(wow)[1]
    wow.execute('WowGold.Slash("buffs compact")')
    assert "food" not in rows(wow)[1]


def test_camp_benefits_is_the_camp_buff_and_sitting_is_yellow(wow):
    """Owner, Dec 31: "my fish bowl buff is active but the tracker shows it as red". His game names the hour-long camp
    buff "Camp Benefits" (1229741); the minute of sitting before it is "Welcoming Campfire" (1229739)."""
    setup(wow)
    wow.execute('AURAS = { { name = "Camp Benefits", spellId = 1229741, expirationTime = NOW + 3000 } }')
    assert rows(wow)[1]["camp"] == ("up", "Camp Benefits 50 min")
    wow.execute('AURAS = { { name = "Welcoming Campfire", spellId = 1229739, expirationTime = NOW + 40 } }')
    assert rows(wow)[1]["camp"] == ("eating", "sitting")


def test_compact_potion_row_only_warns_about_a_missing_potion(wow):
    """Owner, Dec 31: "id rather only get a warning if i don't have a pot i should have"."""
    setup(wow, full=False)
    wow.execute("COUNT[101] = 3; COUNT[110] = 5")           # Holy: Major Healing and Major Mana both carried
    assert "potion" not in rows(wow)[1]
    wow.execute("CDS = { [101] = { NOW - 30, 120 } }")       # on cooldown: still no row in the compact window
    assert "potion" not in rows(wow)[1]
    wow.execute("CDS = {}; COUNT[101] = 0")                  # out of healing potions
    assert rows(wow)[1]["potion"] == ("missing", "Major Healing Potion (0)")
    wow.execute("COUNT[101] = 3; COUNT[110] = 0")            # mana potions follow the same rule
    assert rows(wow)[1]["potion"] == ("missing", "Major Mana Potion (0)")


def test_choose_what_to_track_from_class_and_known_spells(wow):
    """Owner, Dec 31: "the user should be able to choose from a list or check boxes based on their class and level"."""
    g = setup(wow)
    wow.execute(SPELLS)
    wow.execute("KNOWN[1243] = true; KNOWN[14752] = true; KNOWN[976] = true")
    keys = [t["key"] for t in _list(wow.eval("WowGold.KitCheck.Trackable()"))]
    assert {"potion", "food", "oil", "camp", "elixir-heal", "innerfire", "touch", "fearward", "fortitude", "spirit",
            "shadowprot"} <= set(keys)
    assert "intellect" not in keys                               # a mage's row: not for a priest
    wow.execute('AURAS = { { name = "Prayer of Fortitude", spellId = 21562, expirationTime = NOW + 3000 } }')
    assert rows(wow)[1]["fortitude"][0] == "up"                  # the group version fills the row
    assert rows(wow)[1]["shadowprot"] == ("take", "cast")
    wow.execute('WowGold.Slash("buffs track shadowprot")')         # off
    assert "shadowprot" not in rows(wow)[1] and "not tracked" in g.PLAIN(g.PRINTED)
    wow.execute('WowGold.KitCheck.SetTracked("food", false)')
    assert "food" not in rows(wow)[1]
    wow.execute('WowGold.Slash("buffs track shadowprot")')         # on again
    assert "shadowprot" in rows(wow)[1]
    wow.execute('WowGold.Slash("buffs track")')                    # the picker: a box a row, ticked as set
    n = wow.eval("#WowGold.KitCheck.picker.boxes")
    boxes = {}
    for i in range(1, n + 1):
        b = wow.eval(f"WowGold.KitCheck.picker.boxes[{i}]")
        boxes[b.key] = bool(b.checked)
    assert boxes["food"] is False and boxes["shadowprot"] is True and boxes["innerfire"] is True


def test_a_mage_tracks_arcane_intellect_and_an_armor(wow):
    setup(wow)
    wow.execute(SPELLS)
    wow.execute('function UnitClass() return "Mage", "MAGE" end; KNOWN = { [1459] = true, [168] = true }')
    keys = [t["key"] for t in _list(wow.eval("WowGold.KitCheck.Trackable()"))]
    assert "intellect" in keys and "armor" in keys and "innerfire" not in keys
    wow.execute('AURAS = { { name = "Frost Armor", spellId = 168, expirationTime = NOW + 1500 } }')
    r = rows(wow)[1]
    assert r["armor"] == ("up", "25 min") and r["intellect"] == ("take", "cast")


def test_mooncloth_and_long_cooldowns_show_only_at_rest_out_of_combat(wow):
    """Owner, Jan 2: "build mooncloth timer into our buff addon. Only when out of combat in city or something so it's
    not a bother", and "all the important, cool downs, such as moon cloth reminded"."""
    g = setup(wow)
    wow.execute(SPELLS)
    wow.execute("""RESTING = false; COMBAT = false
      function IsResting() return RESTING end
      function InCombatLockdown() return COMBAT end
      local c = WowGold.Char()
      c.recipes = { Tailoring = { "Bolt of Runecloth", "Mooncloth" } }
      c.cooldowns = { Mooncloth = time() + 90000 }""")
    assert "mooncloth" not in rows(wow)[1]                          # questing: no timer
    g.RESTING = True
    assert rows(wow)[1]["mooncloth"] == ("wait", "1d 1h")           # in town: the time left
    g.COMBAT = True
    assert "mooncloth" not in rows(wow)[1]                          # a fight in town: hidden
    g.COMBAT = False
    wow.execute("WowGold.Char().cooldowns.Mooncloth = time() - 60")
    assert rows(wow)[1]["mooncloth"] == ("cast", "ready")
    assert "transmute" not in rows(wow)[1]                          # no Alchemy on the priest
    # the game's own spell cooldown wins over the saved time when it gives one
    wow.execute("SPELLCD[18560] = { NOW - 100, 342000 }")
    assert rows(wow)[1]["mooncloth"][0] == "wait"
    wow.execute("SPELLCD[18560] = nil")
    # the Hearthstone shows only while it cools
    wow.execute("COUNT[6948] = 1")
    assert rows(wow)[1]["hearth"][0] == "up"
    wow.execute("CDS[6948] = { NOW - 600, 3600 }")
    assert rows(wow)[1]["hearth"] == ("wait", "50 min")
    keys = [t["key"] for t in _list(wow.eval("WowGold.KitCheck.Trackable()"))]
    assert "mooncloth" in keys and "hearth" in keys and "transmute" not in keys
    # compact: a ready Mooncloth shows, a ready hearth does not
    wow.execute("WowGold.UI().kitFull = nil; CDS = {}")
    compact = rows(wow)[1]
    assert "mooncloth" in compact and "hearth" not in compact
    # one chat line on coming to rest with it ready, once
    g.PRINTED = ""
    wow.execute("WowGold.KitCheck.RestNudge(); WowGold.KitCheck.RestNudge()")
    assert g.PLAIN(g.PRINTED).count("Mooncloth is ready to make.") == 1


def test_a_transmute_cooldown_for_an_alchemist(wow):
    setup(wow)
    wow.execute("""function IsResting() return true end
      local c = WowGold.Char()
      c.recipes = { Alchemy = { "Transmute: Iron to Gold", "Elixir of Fortitude" } }
      c.cooldowns = { ["Transmute: Iron to Gold"] = time() + 7200 }""")
    assert rows(wow)[1]["transmute"] == ("wait", "2h 0m")
