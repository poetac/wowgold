#!/usr/bin/env python3
"""Healing math for a WoW: Forever priest (research agent 03, Dec 25, 2026).

Plain Python, no dependencies:  python heal_model.py

What is data and what is assumption
-----------------------------------
Grades: T = Forever tooltip read on nether.wowhead.com/forever/tooltip/spell/<id> (stored copies, Oct 7 - Dec 9,
        2026); B = a Forever guide or tool, unchecked; B-sim = the open-source Forever simulator (wowsims/forever,
        read by agent 01, notes 01-build-sheets.md); ASSUMED = no Forever source, a labelled guess.

* Spell rows: mana cost and base heal at level 60 are RankedBoost's priest downranking table (B, Dec 12, build
  1.60.1). Eight ranks were checked against tooltips (T) and agree to the point once the tooltip's hidden
  per-level field is applied (see `ppl` below): Greater Heal 1, 3, 5; Flash Heal 7; Renew 10; Prayer of Healing 5;
  Power Word: Shield 10; Penance 1; and Prayer of Mending 1, whose tooltip prints its own coefficient (0.429).
* `ppl` = (learn level, cap level, base at learn level, growth per level): the hidden field in Wowhead's tooltip
  (`<!--ppl40:45:844:510-->`: 844 at 40, +5.10 a level to 45 = 869.5). Wowhead prints the value at the CAP level
  even when the cap is over 60, so its Greater Heal 5 (1893-2108) and Shield 10 (950) are level-65 numbers; at 60
  they are 1960 and 928.
* Coefficients: NOT on any tooltip. cast time / 3.5 is the guides' rule (ConquestCapped says "from the game's spell
  data where it shows them"; RankedBoost's table uses the same numbers): B for Greater Heal, Heal, Flash Heal,
  Renew, Prayer of Healing, Lesser Heal, Shield 10%, Prayer of Mending. ASSUMED for Penance.
* Low ranks: share of the coefficient kept = clamp((32 + rank's last level - player level) / 20, 0.1, 1), where
  the rank's last level is the level before the next rank is learned (B-sim, measured on 727 raid-log points).
  The base heal is not cut.
* Mana: 15 mana per Intellect, 59.2 Intellect per 1% crit (B, guides say these follow Classic, untested);
  Spirit regeneration 6.25 + Spirit/8 mana a second (B-sim; fits a character sheet of 204 Spirit = "158"); the
  five-second rule (B); Meditation 50% (T); mp5 never paused (B); crit heals 1.5x (B-sim, measured 1.501).
* Base mana (no Intellect) is ASSUMED: 1436 at 60 and 1250 at 55. No Forever source read.
* Talent numbers are B (talent calculator read by the earlier pass) unless the README marks them T.

Everything marked ASSUMED or B is a parameter: change it here when a tooltip or his client says otherwise.

SECOND PASS (research agent 13, Dec 25, 2026): every spell row, coefficient and talent number below that is marked
"B-sim" was replaced with the value in the open-source simulator wowsims/forever at commit 81ff9b7 (Dec 24, 2026):
`sim/core/spelldata/spells_auto_gen.go` (the game files' spell rows: BasePoints, per-level points, BaseLevel,
MaxLevel, coefficient, cost, cast, cooldown), the talent curves in the same package, `sim/priest/*.go` (what each
talent touches) and `sim/core/mana.go`, `base_stats*.go` (regeneration, mana and crit per Intellect). "B-measured"
= a simulator evidence note with a stated measurement from logs (docs/evidence/EV-0242, EV-0243, EV-0253). Neither
is a tooltip. The tables are in `13-sim-spell-data.md`. What changed against the first pass:
  all ranks of every heal with their own per-level growth; Shield ranks 1-10 with costs; Penance ranks 2-4 and
  Prayer of Mending ranks 2-3 with costs; Lesser Heal's cast time and coefficient by rank; the low-rank rule keyed on
  the rank's MaxLevel in the game files; Spiritual Healing 10% (was 9%); Mental Agility 7% at 2/3 (was 6%); Twin
  Disciplines on Renew, Penance and Prayer of Mending but not on Shield; Renew ticks can crit; base crit 0.8% and
  59.5 Intellect per 1%; mana = 1096 + 15 x Intellect at 60 (was 1436 + 15 x Intellect); Inner Focus every 180 s;
  Dark Sacrifice 1600 + Spirit at 60 (the tooltip's 1640 is its level-68 value).

THIRD PASS (gap agent regen-coeff, Dec 25, 2026), against wowsims/forever f93a490 (Dec 25) and his synced sheet.
Grades: MEASURED = his synced data; GAME = the simulator's extracted game rows (sim/core/spelldata/spells_auto_gen.go
line numbers); SIM = simulator code or an evidence note. Every spell row above was re-read from the store and agrees.
What changed:
  * Improved Renew added (talent 14908, curve 5/10/15% of Renew, spells_auto_gen.go:40489 curve row "14908"): he has
    3/3 in his Holy group (MEASURED, talents sync Dec 25) and the model had no such talent. On Renew it multiplies with
    Spiritual Healing and Twin Disciplines (parse_effects_table.go:706-708: two percent rows on one spell multiply).
  * His sheet (MEASURED, ledger/inventory.json commits 96b85625, cbc92345, 468a1e2b of Dec 25; read in the Shadow
    group, which has Mental Strength 5 and Meditation 3 like the Holy group):
      mana = 958 + 15 x Intellect on all three readings (4,753 / 253; 4,588 / 242; 4,768 / 254): 15 a point and a
        base of 958 at level 53 are MEASURED. 55 (997) is a straight line to the simulator's 1,096 at 60: an estimate.
      regen not casting 39.28 / 39.28 / 40.65 mana a second at Spirit 245 / 245 / 256 = 6.25 + Spirit/8 + 2.40
        exactly; casting 20.84 / 20.84 / 21.53 = half of the Spirit part + 2.40 exactly. So the Spirit formula, 50%
        from Meditation 3/3 and 12 mp5 that is never paused are MEASURED. Of the 12 mp5, 2 is the Charstone Dirk
        (GAME, db.json item 17710 stat 31); the other 10 came with a 15.00% haste reading and fits Warchief's Blessing
        (10 mp5, 15% haste: one site, unchecked). The model uses mp5 = 2.
      spell crit (Holy school) 16.23 / 16.02 / 16.25 at Intellect 253 / 242 / 254: slope 0.0191 a point (52.4
        Intellect per 1%; the level-60 game value is 59.52), intercept 11.40. No Forever source explains 11.40 from
        his talents; 10.00 of it fits Rallying Cry of the Dragonslayer (+10% crit, one site, unchecked), leaving a
        base of 1.40. The model uses base 1.40 and 52.4 at 53 and 55 (crit 6.0% + Holy Specialization 1), and
        prints the weights again with the whole 16% as his own (crit_extra 10).
      bonus healing 400 / 400 / 384 against the item sum 289: the three Mystic Thick Armor Kits add 15 (GAME, enchant
        8489), which makes 304 on gear. The last reading is 304 + 80 exactly, and spell power is 187 + 80 + 28 (a
        damage food) in the same reading: one +80 damage-and-healing buff fits both, and fits Rallying Cry of the
        Dragonslayer (one site, unchecked; buffs do not sync, so this is an inference). The first two readings are 16
        higher, which is the Jewel of the Guard Captain's area bonus (GAME, db.json item 270225 areaStats). The
        model uses heal = 304 unbuffed.
  * Scenarios are now level 53 (his sheet), 55 (same gear, Greater Mageblood and Greater Cleric's usable) and 60.
  * Well Fed from Sage's Tea and Wicked Smoothie lasts 15 minutes (README, T), not 30.
  * Dark Sacrifice rank 4 at 53 is 5 x 261 = 1,305 health for 1,305 + Spirit mana (GAME, row 1277327: 258 + 1 a level).
Not changed, now graded: Spirit regen (EV-0253, twelve characters, and MEASURED on his sheet); regen while casting =
  Spirit regen x min(1, sum of the shares) + mp5/5 (mana.go:193-198); the five seconds start when the cost is paid,
  which for a cast-time spell is the END of the cast (mana.go:613, 634-643; a code reading, EV-0107 records no
  measurement); crit heals x1.5 (EV-0243, 1.501 on 54 groups); Litany 5/10% of base cost (curve row 1317006);
  Inner Focus 180 s (row 14751).
"""

# --------------------------------------------------------------------------------------------------------------
# 1. Spell data
# --------------------------------------------------------------------------------------------------------------
# rank row: (rank, learn level, mana, base heal at 60 (average), grade, ppl or None)
# kind: direct | hot | shield | channel | group | bounce.  cast = seconds before talents (instants use the 1.5 s
# global cooldown as their time cost).  coef = share of healing power added per cast (per target for group).
SPELLS = {
    # Every row: wowsims/forever sim/core/spelldata/spells_auto_gen.go (B-sim). ppl = (BaseLevel, MaxLevel,
    # BasePoints, points per level); "base at 60" = BasePoints + per level x (min(60, MaxLevel) - BaseLevel).
    # The nine rows the first pass read on tooltips (T) agree with these to the point.
    # Lesser Heal: cast time and coefficient differ by rank (1.5 / 2.0 / 2.5 s; 0.429 / 0.571 / 0.714).
    "Lesser Heal": dict(kind="direct", cast=2.5, coef=0.714, coef_grade="B-sim",
                        rank_cast={1: 1.5, 2: 2.0, 3: 2.5}, rank_coef={1: 0.429, 2: 0.571, 3: 0.714}, ranks=[
        (1, 1, 30, 51.6, "B-sim", (1, 3, 51, 0.3)),
        (2, 4, 45, 97.5, "B-sim", (4, 9, 94, 0.7)),
        (3, 10, 75, 169, "B-sim", (10, 15, 163, 1.2))]),
    "Heal": dict(kind="direct", cast=3.0, coef=0.857, coef_grade="B-sim", ranks=[
        (1, 16, 155, 280, "B-sim", (16, 21, 270, 2)),
        (2, 22, 205, 389.5, "B-sim", (22, 27, 375, 2.9)),
        (3, 28, 255, 543, "B-sim", (28, 33, 523, 4)),
        (4, 34, 305, 673.5, "B-sim", (34, 39, 651, 4.5))]),
    "Greater Heal": dict(kind="direct", cast=3.0, coef=0.857, coef_grade="B-sim", ranks=[
        (1, 40, 370, 869.5, "T + B-sim", (40, 45, 844, 5.1)),     # tooltip spell 2060: 819-920 at 45+
        (2, 46, 455, 1128, "B-sim", (46, 51, 1099, 5.8)),
        (3, 52, 545, 1436, "T + B-sim", (52, 57, 1403, 6.6)),     # spell 10964: 1357-1515 at 57+
        (4, 58, 655, 1797, "B-sim", (58, 63, 1782, 7.5)),         # 1782 at 58, 1797 at 60
        (5, 60, 710, 1960, "T + B-sim", (60, 65, 1960, 8.1))]),   # spell 25314 (tooltip prints level 65)
    "Flash Heal": dict(kind="direct", cast=1.5, coef=0.429, coef_grade="B-sim", ranks=[
        (1, 20, 125, 203.5, "B-sim", (20, 25, 194, 1.9)),
        (2, 26, 155, 260, "B-sim", (26, 31, 249, 2.2)),
        (3, 32, 185, 324.5, "B-sim", (32, 37, 312, 2.5)),
        (4, 38, 215, 397, "B-sim", (38, 43, 383, 2.8)),
        (5, 44, 265, 523.5, "B-sim", (44, 49, 507, 3.3)),
        (6, 50, 315, 662.5, "B-sim", (50, 55, 644, 3.7)),
        (7, 56, 380, 841.8, "T + B-sim", (56, 61, 825, 4.2))]),   # spell 10917: 778-914 at 61
    # Renew: 5 ticks; the row states the tick (9 ... 166) and 0.2 of healing power a tick, no per-level growth.
    # The rows carry "Periodic Can Crit" (attribute word 8, 0x200) and the simulator rolls a crit on each tick.
    "Renew": dict(kind="hot", cast=0.0, coef=1.0, coef_grade="B-sim", duration=15.0, ranks=[
        (1, 8, 30, 45, "B-sim", None), (2, 14, 65, 75, "B-sim", None), (3, 20, 105, 125, "B-sim", None),
        (4, 26, 140, 160, "B-sim", None), (5, 32, 170, 205, "B-sim", None), (6, 38, 205, 270, "B-sim", None),
        (7, 44, 250, 370, "B-sim", None), (8, 50, 305, 510, "B-sim", None), (9, 56, 365, 670, "B-sim", None),
        (10, 60, 410, 830, "T + B-sim", None)]),            # spell 25315: 830 over 15 s, 166 a tick
    "Prayer of Healing": dict(kind="group", cast=3.0, coef=0.286, coef_grade="B-sim", ranks=[
        (1, 30, 410, 185.2, "B-sim", (30, 39, 178, 0.8)),
        (2, 40, 560, 274, "B-sim", (40, 49, 265, 1)),
        (3, 50, 770, 412.7, "B-sim", (50, 59, 401, 1.3)),   # 407.5 at 55
        (4, 60, 1030, 583, "B-sim", (60, 69, 583, 1.5)),
        (5, 60, 1070, 649, "T + B-sim", (60, 69, 649, 1.6))]),    # spell 25316 (rank 5 is a book)
    # Shield: every rank's cost and absorb from the simulator's rows (they hold the absorbs after the Dec 11/14
    # hotfixes). Coefficient 0.10 of HEALING power (the simulator reads spell.HealingPower), no low-rank cut, and
    # only the spell's own modifiers scale it (Improved Power Word: Shield): no Spiritual Healing, no Twin
    # Disciplines (their class masks leave Shield out).
    "Power Word: Shield": dict(kind="shield", cast=0.0, coef=0.10, coef_grade="B-sim", ranks=[
        (1, 6, 45, 62, "B-sim", (6, 11, 57, 1)),
        (2, 12, 80, 120, "B-sim", (12, 17, 112, 1.6)),
        (3, 18, 130, 210.5, "B-sim", (18, 23, 200, 2.1)),
        (4, 24, 175, 307, "B-sim", (24, 29, 294, 2.6)),
        (5, 30, 210, 393, "B-sim", (30, 35, 378, 3)),
        (6, 36, 250, 495, "B-sim", (36, 41, 478, 3.4)),
        (7, 42, 300, 582, "B-sim", (42, 47, 564, 3.6)),
        (8, 48, 355, 699.5, "B-sim", (48, 53, 680, 3.9)),
        (9, 54, 425, 822, "B-sim", (54, 59, 801, 4.2)),     # 805.2 at 55 (was ASSUMED 442 mana / 821)
        (10, 60, 500, 928, "T + B-sim", (60, 65, 928, 4.3))]),    # spell 10901
    # Penance: the cast (402174 / 1240720 / 1240721 / 1316995) costs 150 / 220 / 270 / 385 and has a 12 s
    # cooldown; it fires 3 heal bolts (402289 / 1240723 / 1240724 / 1316991) of 252 / 400 / 536 / 850 base, each
    # with 0.19 of healing power (0.57 a cast: the first pass assumed 0.571). Rows here are the 3 bolts together.
    "Penance": dict(kind="channel", cast=2.0, coef=3 * 0.19, coef_grade="B-sim", cooldown=12.0, ranks=[
        (1, 30, 150, 779.49, "T + B-sim", (30, 39, 3 * 252, 3 * 0.87)),
        (2, 40, 220, 1226.46, "B-sim", (40, 49, 3 * 400, 3 * 0.98)),
        (3, 50, 270, 1642.29, "B-sim", (50, 59, 3 * 536, 3 * 1.27)),    # 1627.05 at 55
        (4, 60, 385, 2550, "B-sim", None)]),
    # Prayer of Mending: 210 / 305 / 390 mana, 172 / 298 / 413 a heal, 0.429 of healing power a heal, 10 s
    # cooldown, 5 charges = 5 heals at most (the simulator schedules charges - 1 jumps after the first heal).
    # No low-rank cut in the simulator (the cast row has no MaxLevel). In 21,803 logged chains 10,681 used all
    # five charges and 1,137 healed nothing before the recast (EV-0242, B-measured): pom_land stays ASSUMED 0.8.
    "Prayer of Mending": dict(kind="bounce", cast=0.0, coef=0.429, coef_grade="T", cooldown=10.0, heals=5, ranks=[
        (1, 40, 210, 172, "T + B-sim", None),
        (2, 50, 305, 298, "B-sim", None),
        (3, 60, 390, 413, "B-sim", None)]),
}
# The rank's MaxLevel in the game files (B-sim), which the low-rank rule counts from (EV-0243, B-measured on 727
# points). None = the row has no MaxLevel or the simulator applies no cut (Shield, Prayer of Mending).
MAX_LEVEL = {
    "Lesser Heal": {1: 3, 2: 9, 3: 15},
    "Heal": {1: 21, 2: 27, 3: 33, 4: 39},
    "Greater Heal": {1: 45, 2: 51, 3: 57, 4: 63, 5: 65},
    "Flash Heal": {1: 25, 2: 31, 3: 37, 4: 43, 5: 49, 6: 55, 7: 61},
    "Renew": {1: 13, 2: 19, 3: 25, 4: 31, 5: 37, 6: 43, 7: 49, 8: 55, 9: 61, 10: 65},
    "Prayer of Healing": {1: 39, 2: 49, 3: 59, 4: 69, 5: 69},
    "Power Word: Shield": {},
    "Penance": {1: 39, 2: 49, 3: 59, 4: 60},
    "Prayer of Mending": {},
}
# Known but not modelled, because a number is missing in every Forever source read:
NOT_MODELLED = {
    "Holy Nova": "data now known (B-sim): rank 5 at 52 = 635 mana, heals 238 + 0.8/level, 0.107 of healing power; "
                 "rank 6 at 60 = 750 mana, 311. Needs a group-damage model, so it is not in the fight mix",
    "Lightwell": "data now known (B-sim): 225 / 295 / 365 mana, 1.5 s cast, 10 min cooldown, each drink 800 / 1165 "
                 "/ 1600 over 10 s, no coefficient on the row. Depends on others clicking it",
    "Desperate Prayer": "Dwarf quest spell (A): not available to an Undead priest",
    "Divine Aegis, Inspiration, Renewed Hope": "talent effects on other people's damage taken or crit",
}

# --------------------------------------------------------------------------------------------------------------
# 2. Rules
# --------------------------------------------------------------------------------------------------------------
RULES = dict(
    mana_per_int=15.0,            # B
    int_per_crit=59.52,           # B-sim: 0.0168% a point (sim/core/base_stats_auto_gen.go CritPerIntMaxLevel)
    crit_bonus=0.5,               # B-sim (1.501 measured)
    spirit_regen_a=6.25,          # mana a second = a + Spirit * b   (B-sim; Spirit > 50)
    spirit_regen_b=0.125,
    five_second_rule=5.0,         # B
    gcd=1.5,                      # ASSUMED (no Forever source read; every cast-time line fits it)
    base_crit=0.8,                # B-sim: priest base spell crit 0.8% (sim/core/base_stats.go; level 60)
    litany_refund=0.10,           # B-sim: the talent curve is 5% / 10% of BASE cost (the code comment's "20%" is
                                  # the unranked row; the code reads the curve). Agrees with Method.
    inner_focus_cd=180.0,         # B-sim: spell 14751, 180 s; the cooldown starts when the buff is used (R-0015)
)

TALENTS_NONE = dict(meditation=0.0, mental_strength=0.0, twin_disciplines=0.0, holy_spec=0.0, divine_fury=0.0,
                    improved_healing=0.0, litany=False, spiritual_guidance=0.0, spiritual_healing=0.0,
                    imp_shield=0.0, soul_warding=False, penance=False, holy_binding=False, inner_focus=False,
                    mental_agility=0.0, pom=False, improved_renew=0.0)
# Deep Holy 16/35/0 (Method, Dec 16; the simulator's test build). Values B unless noted.
TALENTS_HOLY = dict(TALENTS_NONE, meditation=0.50,          # T
                    mental_strength=0.10, twin_disciplines=0.05, holy_spec=5.0, divine_fury=0.5,
                    improved_healing=0.15, litany=True, spiritual_guidance=0.25,   # T
                    spiritual_healing=0.10,                 # B-sim curve 3 / 7 / 10%; B-measured (EV-0242, EV-0243)
                    holy_binding=True, inner_focus=True,
                    mental_agility=0.07,                    # B-sim curve 3 / 7 / 10%: 2 of 3 points ASSUMED
                    pom=True,
                    improved_renew=0.15)                    # GAME curve 5 / 10 / 15%; MEASURED: he has 3/3 at 53
# Penance / Soul Warding hybrid 21/30/0 (Method, Dec 16).
TALENTS_HYBRID = dict(TALENTS_HOLY, imp_shield=0.20, soul_warding=True, penance=True, mental_agility=0.0,
                      mental_strength=0.10, pom=False)
# Level 55 (46 points), ASSUMED: his talents do not sync. Meditation, Twin Disciplines; Holy to Spiritual Healing.
# MEASURED (talents sync, Dec 25, Holy group 13/32/0 with one point unspent): Meditation 3, Mental Strength 5, Twin
# Disciplines 5; Divine Fury 5, Holy Specialization 1, Improved Healing 3, Improved Renew 3, Inspiration 3, Litany of
# Light 2, Spiritual Guidance 5, Spiritual Healing 3, Holy Binding, Holy Nova, Prayer of Mending, Twilight Focus 3.
TALENTS_55 = dict(TALENTS_HOLY, inner_focus=False, mental_agility=0.0, pom=True, holy_spec=1.0, improved_renew=0.15)  # OWN: his synced 13/32/0 (Dec 25): Mental Strength 5, Prayer of Mending, no Inner Focus yet
TALENTS_55_PENANCE = dict(TALENTS_55, penance=True)


def coefficient_share(spell, rank, level):
    """Share of the +healing coefficient a rank keeps: clamp((32 + MaxLevel - level) / 20, 0.1, 1)
    (sim/core/aura_helpers.go HealCoefficientShare; EV-0243, B-measured)."""
    ml = MAX_LEVEL[spell].get(rank)
    if ml is None:
        return 1.0
    return max(0.1, min(1.0, (32 + ml - level) / 20.0))


def base_heal(row, level):
    rank, learn, mana, base60, grade, ppl = row
    if ppl:
        lo, cap, base, per = ppl
        return base + per * (min(level, cap) - lo)
    return base60          # level-60 value; a rank learned within 5 levels may be a little lower before then


def spell_row(spell, rank):
    for row in SPELLS[spell]["ranks"]:
        if row[0] == rank:
            return row
    raise KeyError((spell, rank))


def derive(stats, talents):
    """Sheet numbers from gear stats. `stats`: int, spirit (with buffs), heal (gear + consumables, before Spiritual
    Guidance), mp5, crit_extra (percent), base_mana, level."""
    intel = stats["int"] * (1 + talents["mental_strength"])
    spirit = stats["spirit"]
    spirit_regen = RULES["spirit_regen_a"] + spirit * RULES["spirit_regen_b"] if spirit > 50 else spirit / 4.0
    return dict(
        hp=stats["heal"] + talents["spiritual_guidance"] * spirit,
        pool=stats["base_mana"] + RULES["mana_per_int"] * intel + stats.get("extra_mana", 0),
        crit=(stats.get("base_crit", RULES["base_crit"]) + intel / stats.get("int_per_crit", RULES["int_per_crit"])
              + talents["holy_spec"]
              + stats.get("crit_extra", 0)) / 100.0,
        regen_cast=spirit_regen * talents["meditation"] + stats["mp5"] / 5.0,
        regen_idle=spirit_regen + stats["mp5"] / 5.0,
        level=stats["level"], spirit=spirit,
    )


def cast(spell, rank, d, talents, targets=1, overheal=0.0, crit_overheal=0.5, litany_share=0.0, self_heal=0.0,
         pom_land=1.0):
    """One cast: dict(heal, mana, time, hpm, hps). heal is the expected effective healing.
    overheal: share of the non-crit heal wasted; crit_overheal: share of the crit bonus wasted.
    litany_share: share of casts that follow a different heal (Litany of Light refund).
    self_heal: share of Holy Binding's 50% self-heal that is useful (0..1)."""
    s = SPELLS[spell]
    row = spell_row(spell, rank)
    level = d["level"]
    kind = s["kind"]
    coef = s.get("rank_coef", {}).get(rank, s["coef"])
    raw = base_heal(row, level) + coef * coefficient_share(spell, rank, level) * d["hp"]
    mult = 1 + talents["spiritual_healing"]
    if kind in ("hot", "bounce"):
        mult *= 1 + talents["twin_disciplines"]            # B-sim class masks: Renew; B-measured: Prayer of Mending
    if kind == "hot":
        mult *= 1 + talents.get("improved_renew", 0.0)     # GAME: 14908, SPELLMOD_DOT on Renew's mask; rows multiply
    if kind == "channel":
        mult = 1 + talents["spiritual_healing"] + talents["twin_disciplines"]   # B-measured (EV-0243): added on Penance
    if kind == "shield":
        mult = 1 + talents["imp_shield"]                   # B-sim: neither Spiritual Healing nor Twin Disciplines
    raw *= mult
    # B-sim: Renew's rows carry "Periodic Can Crit" and the simulator rolls each tick; Shield cannot crit.
    crit = d["crit"] if kind in ("direct", "group", "channel", "hot", "bounce") else 0.0
    heal = raw * (1 - overheal) + raw * crit * RULES["crit_bonus"] * (1 - crit_overheal)
    heal *= targets
    if kind == "bounce":
        heal *= s["heals"] * pom_land                       # pom_land: share of the heals that go off in time
    if spell == "Flash Heal" and talents["holy_binding"]:
        heal += 0.5 * raw * (1 + crit * RULES["crit_bonus"]) * self_heal
    mana = row[2]
    if spell in ("Lesser Heal", "Heal", "Greater Heal", "Penance", "Prayer of Mending"):   # B-sim list
        mana *= 1 - talents["improved_healing"]
    if kind in ("hot", "shield", "bounce"):
        mana *= 1 - talents["mental_agility"]
    if kind == "shield" and talents["soul_warding"]:
        mana *= 0.40                                                              # A: 60% off since Dec 15
    if talents["litany"] and kind != "shield":
        mana -= RULES["litany_refund"] * row[2] * litany_share
    t = s.get("rank_cast", {}).get(rank, s["cast"])
    if spell in ("Heal", "Greater Heal"):
        t -= talents["divine_fury"]
    t = max(t, RULES["gcd"])
    return dict(spell=spell, rank=rank, heal=heal, mana=mana, time=t, hpm=heal / mana, hps=heal / t, raw=raw)


# --------------------------------------------------------------------------------------------------------------
# 3. Fight model
# --------------------------------------------------------------------------------------------------------------
def options(d, talents, sc):
    """Everything the priest may spend a second on: (name, healing per second, mana per second, cap = largest
    share of the fight it may fill)."""
    level = d["level"]
    out = []
    oh = sc["overheal"]
    for spell, s in SPELLS.items():
        for row in s["ranks"]:
            rank, learn = row[0], row[1]
            if learn > level:
                continue
            kind = s["kind"]
            if kind == "group":
                continue                                    # Prayer of Healing: its own table (needs group damage)
            if spell == "Penance" and not talents["penance"]:
                continue
            if spell == "Prayer of Mending" and not talents["pom"]:
                continue
            if "ASSUMED" in row[4] and any(r[1] <= level and r[0] > rank for r in s["ranks"]):
                continue                                    # an assumed row is used only while it is his top rank
            cap = 1.0
            kw = dict(overheal=oh["direct"], litany_share=sc["litany_share"], self_heal=sc.get("self_heal", 0.0))
            if kind == "hot":
                cap = sc["renew_targets"] * RULES["gcd"] / s["duration"]
                kw["overheal"] = oh["hot"]
            elif kind == "shield":
                cap = sc["shield_targets"] * RULES["gcd"] / 15.0          # Weakened Soul 15 s (T)
                if not talents["soul_warding"]:
                    cap = min(cap, RULES["gcd"] / 4.0)                     # 4 s cooldown (T)
                kw["overheal"] = oh["shield"]
            elif kind == "channel":
                cap = s["cast"] / s["cooldown"]
            elif kind == "bounce":
                cap = RULES["gcd"] / s["cooldown"]
                kw["pom_land"] = sc.get("pom_land", 0.8)
            c = cast(spell, rank, d, talents, **kw)
            out.append(dict(name=f"{spell} {rank}", group=spell, hps=c["hps"], mps=c["mana"] / c["time"],
                            cap=cap, c=c))
    return out


def extra_mana(d, sc, T):
    """Mana that does not come from the pool or regeneration, for a fight of T seconds."""
    uses = max(1, int(T // 120))                 # one potion (and one rune) per 2 minutes, at least one
    m = sc.get("potion", 0) * uses + sc.get("rune", 0) * uses
    if sc.get("dark_sacrifice"):
        m += sc["dark_sacrifice"] + d["spirit"]  # B-sim: 5 ticks of (320 + level - 60) at 60 = 1600, + Spirit
    # Inner Focus: a free top-rank cast at the pull and every 180 s after (B-sim cooldown)
    m += sc.get("inner_focus_mana", 0) * (1 + int(T // RULES["inner_focus_cd"]))
    return m


def solve(d, talents, sc, T):
    """Most effective healing in T seconds: a small linear program (time and mana), solved by pricing mana.
    Idle time is allowed: it earns the regeneration that casting pauses (after the five-second rule)."""
    opts = options(d, talents, sc)
    # Idle: regeneration outside the rule minus the lead-in. An idle block of `idle_block` seconds earns full
    # regeneration only after 5 s.
    blk = sc.get("idle_block", 10.0)
    idle_gain = (d["regen_idle"] - d["regen_cast"]) * max(0.0, (blk - RULES["five_second_rule"])) / blk
    budget = d["pool"] + extra_mana(d, sc, T) + d["regen_cast"] * T

    def alloc(lam):
        left, a, used = 1.0, {}, {}                         # ranks of one spell share its cap
        scored = sorted(opts, key=lambda o: o["hps"] - lam * o["mps"], reverse=True)
        for o in scored:
            if o["hps"] - lam * o["mps"] <= 0 or left <= 1e-12:
                break
            share = min(o["cap"] - used.get(o["group"], 0.0), left)
            if share <= 0:
                continue
            a[o["name"]] = share
            used[o["group"]] = used.get(o["group"], 0.0) + share
            left -= share
        a["(idle)"] = left
        heal = sum(a.get(o["name"], 0) * o["hps"] for o in opts) * T
        mana = sum(a.get(o["name"], 0) * o["mps"] for o in opts) * T - a["(idle)"] * idle_gain * T
        return a, heal, mana

    a0, h0, m0 = alloc(0.0)
    if m0 <= budget:
        return dict(heal=h0, mix=a0, lam=0.0, limited="time", budget=budget, used=m0)
    lo, hi = 0.0, 50.0
    for _ in range(80):
        mid = (lo + hi) / 2
        if alloc(mid)[2] > budget:
            lo = mid
        else:
            hi = mid
    (a1, h1, m1), (a2, h2, m2) = alloc(lo), alloc(hi)
    th = 0.0 if m1 == m2 else (m1 - budget) / (m1 - m2)
    mix = {k: (1 - th) * a1.get(k, 0) + th * a2.get(k, 0) for k in set(a1) | set(a2)}
    return dict(heal=(1 - th) * h1 + th * h2, mix=mix, lam=hi, limited="mana", budget=budget, used=budget)


def burst_hps(d, talents, sc):
    """Largest healing per second with no thought for mana (what a stat is worth when mana lasts)."""
    return solve(dict(d, pool=1e12), talents, sc, 60.0)["heal"] / 60.0


STEP = dict(heal=10.0, spirit=10.0, int=10.0, mp5=10.0, crit_extra=1.0)


def weights(stats, talents, sc, T, fn=None):
    """Stat weights by finite difference, healing power = 1."""
    fn = fn or (lambda st: solve(derive(st, talents), talents, sc, T)["heal"])
    base = fn(stats)
    out = {}
    for k, step in STEP.items():
        st = dict(stats)
        st[k] = st.get(k, 0) + step
        out[k] = (fn(st) - base) / step
    ref = out["heal"]
    return {k: v / ref for k, v in out.items()}, base


# --------------------------------------------------------------------------------------------------------------
# 4. Scenarios (assumed stat totals are stated here and printed)
# --------------------------------------------------------------------------------------------------------------
# (a) Level 55, his gear of the Dec 25 sync. Healing on gear = 325 (sum of the addon's per-item healing: OWN).
# Intellect, Spirit, crit and base mana do not sync: ASSUMED. Spirit includes his own Divine Spirit.
# base_mana is the pool with Intellect taken out at 15 a point. At 60 the simulator gives 1376 + 20 - 15 x 20 =
# 1096 (B-sim: sim/core/base_stats.go and mana.go: the first 20 Intellect give 1 mana each). The simulator is
# level 60 only, so 55 is ASSUMED: the first pass's ratio (1250 / 1436) of 1376, less the same 280 = 918.
# OWN, his sheet of Dec 25 18:25 UTC, read in the Shadow group with the morning's damage food and elixirs gone
# (spell power 283, was 325): bonus healing 400 (no Spiritual Guidance in that group, so the model adds it),
# Intellect 242 with Mental Strength (220 before it), Spirit 245, mana 4,588 (958 + 15 x 242), spell crit 16.02%.
# crit_extra carries the sheet's crit above what the model derives from Intellect. The sheet's 400 is 111 above
# the sum of the item tooltips (289): 15 armor kits + 16 Jewel area bonus + 80 that fits one buff (docstring).
# THIRD PASS: see the docstring. heal = 289 (item tooltips) + 15 (three Mystic Thick Armor Kits), no consumables;
# Intellect 220 before Mental Strength (242 on the sheet); Spirit 245 as the sheet read it (whether his Divine Spirit
# was up is not synced); mp5 2 (Charstone Dirk); base crit 1.40 and 52.4 Intellect per 1% (MEASURED fit, see the
# docstring: it takes a 10% crit buff out of the sheet's 16%). STATS_53_SHEETCRIT keeps all 16% as his own.
STATS_53 = dict(level=53, heal=304.0, int=220.0, spirit=245.0, mp5=2.0, crit_extra=0.0, base_mana=958.0,
                base_crit=1.40, int_per_crit=52.4)
STATS_53_SHEETCRIT = dict(STATS_53, crit_extra=10.0)
# Level 55 on the same gear: base mana 997 is an ESTIMATE (a straight line from 958 at 53 to 1,096 at 60).
STATS_55 = dict(STATS_53, level=55, base_mana=997.0)
SC_DUNGEON = dict(name="5-player dungeon, level 55, current gear",
                  overheal=dict(direct=0.15, hot=0.25, shield=0.10), litany_share=0.5,
                  renew_targets=1, shield_targets=1, potion=1200.0,      # Superior Mana Potion 900-1500 (T)
                  rune=0.0, dark_sacrifice=0.0,                           # rank 4 at 55 = 5 x 263 = 1315 health for
                  # 1315 + Spirit mana (B-sim), 10 min cooldown: left out of a dungeon pull, see PER_USE
                  inner_focus_mana=0.0, idle_block=10.0)
# (b) Level 60 pre-raid. Healing 553 and Spirit 272 are the level-60 Holy medians (B, RankedBoost from Blizzard's
# API, Dec 22-23); it is ASSUMED the 553 already contains Spiritual Guidance, so gear healing = 553 - 68 = 485.
# Intellect 270, mp5 20: ASSUMED. Spirit 312 = 272 + Divine Spirit 40 (B).
STATS_60 = dict(level=60, heal=485.0, int=270.0, spirit=312.0, mp5=20.0, crit_extra=0.0, base_mana=1096.0)
SC_RAID = dict(name="10/20-player raid, level 60, pre-raid set",
               overheal=dict(direct=0.25, hot=0.35, shield=0.15), litany_share=0.5,
               renew_targets=3, shield_targets=3, potion=1800.0,         # Major Mana Potion 1350-2250 (T)
               rune=1200.0,                                               # Dark Rune 900-1500 (T)
               dark_sacrifice=1600.0, inner_focus_mana=710.0, idle_block=10.0)
FIGHTS = (120, 300, 480)


# --------------------------------------------------------------------------------------------------------------
# 5. Printing
# --------------------------------------------------------------------------------------------------------------
def fmt_mix(mix, n=4):
    items = sorted(((v, k) for k, v in mix.items() if v > 0.005), reverse=True)[:n]
    return ", ".join(f"{k} {v * 100:.0f}%" for v, k in items)


def spell_table(stats, talents, sc, title):
    d = derive(stats, talents)
    print(f"\n### {title}")
    print(f"healing power {d['hp']:.0f}, crit {d['crit'] * 100:.1f}%, mana {d['pool']:.0f}, "
          f"regen casting {d['regen_cast'] * 5:.0f} mp5 / idle {d['regen_idle'] * 5:.0f} mp5")
    print(f"{'spell':24s} {'lvl':>3s} {'coef kept':>9s} {'mana':>6s} {'cast':>5s} {'heal':>6s} {'eff.':>6s} "
          f"{'per mana':>8s} {'per sec':>7s}")
    oh = sc["overheal"]
    for spell, s in SPELLS.items():
        for row in s["ranks"]:
            if row[1] > d["level"]:
                continue
            kind = s["kind"]
            kw = dict(overheal=oh["direct"], litany_share=sc["litany_share"])
            if kind == "hot":
                kw["overheal"] = oh["hot"]
            if kind == "shield":
                kw["overheal"] = oh["shield"]
            if kind == "bounce":
                kw["pom_land"] = sc.get("pom_land", 0.8)
            c = cast(spell, row[0], d, talents, **kw)
            tag = ""
            if (spell == "Penance" and not talents["penance"]) or (kind == "bounce" and not talents["pom"]):
                tag = "  (talent not taken in this build)"
            if kind == "bounce":
                tag += "  5 heals, 80% of them counted"
            if kind == "hot":
                tag += "  ticks can crit (B-sim)"
            if kind == "group":
                tag = "  per target"
            print(f"{spell + ' ' + str(row[0]):24s} {row[1]:3d} {coefficient_share(spell, row[0], d['level']):9.2f} "
                  f"{c['mana']:6.0f} {c['time']:5.1f} {c['raw']:6.0f} {c['heal']:6.0f} {c['hpm']:8.2f} "
                  f"{c['hps']:7.0f}{tag}")


def fight_table(stats, talents, sc, title):
    print(f"\n### {title}: the most healing a fight allows, and stat weights (healing power = 1)")
    print(f"{'fight':>6s} {'limit':>5s} {'healing':>8s} {'per sec':>7s} {'mana':>6s} {'heal/mana':>9s}  "
          f"{'Spirit':>6s} {'Int':>5s} {'mp5':>5s} {'1% crit':>7s}   mix")
    for T in FIGHTS:
        r = solve(derive(stats, talents), talents, sc, T)
        w, _ = weights(stats, talents, sc, T)
        print(f"{T // 60:4d} m {r['limited']:>5s} {r['heal']:8.0f} {r['heal'] / T:7.0f} {r['budget']:6.0f} "
              f"{r['lam']:9.2f}  {w['spirit']:6.2f} {w['int']:5.2f} {w['mp5']:5.2f} {w['crit_extra']:7.1f}   "
              f"{fmt_mix(r['mix'])}")
    wb, hps = weights(stats, talents, sc, 0, fn=lambda st: burst_hps(derive(st, talents), talents, sc))
    print(f" burst  time {'':8s} {hps:7.0f} {'':6s} {'':9s}  {wb['spirit']:6.2f} {wb['int']:5.2f} "
          f"{wb['mp5']:5.2f} {wb['crit_extra']:7.1f}   (mana ignored: the weights when mana lasts)")


def demand_table(stats, talents, sc, title, demands):
    """For a steady healing need, how long the mana lasts with the cheapest mix that meets it."""
    print(f"\n### {title}: how long mana lasts at a steady healing need")
    d = derive(stats, talents)
    print(f"{'need/s':>6s} {'lasts':>8s}   cheapest mix that meets it")
    for need in demands:
        lo, hi = 10.0, 3600.0
        if solve(d, talents, sc, hi)["heal"] / hi >= need:
            r = solve(d, talents, sc, hi)
            print(f"{need:6.0f} {'60+ min':>8s}   {fmt_mix(r['mix'])}")
            continue
        if solve(d, talents, sc, lo)["heal"] / lo < need:
            print(f"{need:6.0f} {'never':>8s}   above his largest healing per second")
            continue
        for _ in range(40):
            mid = (lo + hi) / 2
            if solve(d, talents, sc, mid)["heal"] / mid >= need:
                lo = mid
            else:
                hi = mid
        r = solve(d, talents, sc, lo)
        print(f"{need:6.0f} {lo / 60:6.1f} m   {fmt_mix(r['mix'])}")


def prayer_table(stats, talents, sc, title, rank):
    d = derive(stats, talents)
    oh = sc["overheal"]["direct"]
    top = max(r[0] for r in SPELLS["Greater Heal"]["ranks"] if r[1] <= d["level"])
    gh = cast("Greater Heal", top, d, talents, overheal=oh, litany_share=sc["litany_share"])
    print(f"\n### {title}: Prayer of Healing {rank} against Greater Heal {top} ({gh['hpm']:.2f} per mana, "
          f"{gh['hps']:.0f} per second)")
    print(f"{'hurt in the group':>17s} {'heal':>6s} {'per mana':>8s} {'per sec':>7s}")
    for n in (1, 2, 3, 4, 5):
        c = cast("Prayer of Healing", rank, d, talents, targets=n, overheal=oh, litany_share=sc["litany_share"])
        print(f"{n:17d} {c['heal']:6.0f} {c['hpm']:8.2f} {c['hps']:7.0f}")


# Consumables of the README's Holy table. price in silver (house 114, Dec 25); minutes the purchase lasts.
# delta = change to the stats or the scenario. `combat_share` of the buff's time is spent in fights.
CONSUMABLES = [
    ("Lesser Mageblood Elixir", 3.5, 60, dict(mp5=6)),
    ("Greater Mageblood Elixir (55)", 62, 60, dict(mp5=20)),
    ("Lesser Cleric's Elixir", 8, 60, dict(heal=20)),
    ("Cleric's Elixir", 64, 60, dict(heal=30)),
    ("Greater Cleric's Elixir (55)", 27, 60, dict(heal=40)),
    ("Sage's Tea (Well Fed)", 10, 15, dict(heal=44)),             # Well Fed 15 min (README section 9, T)
    ("Wicked Smoothie (Well Fed)", 17, 15, dict(spirit=20)),
    ("Bat Hachee (Well Fed)", 9, 30, dict(int=20)),
    ("Lesser Mana Oil, 5 charges", 14, 150, dict(mp5=10, heal=20)),
    ("Lesser Wizard Oil, 5 charges", 11, 150, dict(heal=16)),
    ("Wizard Oil, 5 charges", 55, 150, dict(heal=24)),
    ("Flask of Distilled Wisdom", 1500, 120, dict(extra_mana=2000)),
    ("Elixir of the Sages etc: 2% crit only", 125, 60, dict(crit_extra=2)),
    ("Elixir of the Mongoose: 2% crit if it counts", 30, 60, dict(crit_extra=2)),
    ("Elixir of Greater Intellect, no mage", 26, 60, dict(int=25)),
]
# Per use, inside one fight: (name, price in silver, mana, takes the potion cooldown?)
PER_USE = [
    ("Greater Mana Potion (700-900)", 1.6, 800),
    ("Superior Mana Potion (900-1500)", 31, 1200),
    ("Major Mana Potion (1350-2250)", 84, 1800),
    ("Dark Rune (900-1500, costs health)", 140, 1200),
    ("Night Dragon's Breath (394-456)", 0, 425),
    ("Dark Sacrifice r4 at 53 (1,305 health -> 1,550)", 0, 1550),   # GAME row 1277327; 1,315 -> 1,560 at 55
]


def consumable_table(stats, talents, sc, title, T=300, combat_share=0.4):
    print(f"\n### {title}: what each consumable adds ({T // 60}-minute fights, {combat_share:.0%} of the buff's "
          f"time in fights)")
    d0 = derive(stats, talents)
    r0 = solve(d0, talents, sc, T)
    b0 = burst_hps(d0, talents, sc)
    print(f"baseline: {r0['heal'] / T:.0f} healing a second over the fight ({r0['limited']}-limited), "
          f"burst {b0:.0f} a second; one more mana is worth {r0['lam']:.2f} healing")
    print(f"{'item':46s} {'price':>6s} {'+heal/s fight':>13s} {'+burst/s':>8s} {'healing per silver':>18s}")
    rows = []
    for name, price, minutes, delta in CONSUMABLES:
        st = dict(stats)
        for k, v in delta.items():
            st[k] = st.get(k, 0) + v
        d1 = derive(st, talents)
        r1 = solve(d1, talents, sc, T)
        gain = (r1["heal"] - r0["heal"]) / T
        burst = burst_hps(d1, talents, sc) - b0
        per_silver = gain * minutes * 60 * combat_share / price
        rows.append((per_silver, name, price, gain, burst))
    for per_silver, name, price, gain, burst in sorted(rows, reverse=True):
        print(f"{name:46s} {price:5.1f}s {gain:13.1f} {burst:8.1f} {per_silver:18.0f}")
    print(f"{'per use (one fight)':46s} {'price':>6s} {'+healing':>13s} {'':8s} {'healing per silver':>18s}")
    for name, price, mana in PER_USE:
        sc1 = dict(sc, potion=sc.get("potion", 0))
        d1 = dict(d0, pool=d0["pool"] + mana)
        gain = solve(d1, talents, sc1, T)["heal"] - r0["heal"]
        per = f"{gain / price:18.0f}" if price else f"{'free':>18s}"
        print(f"{name:46s} {price:5.1f}s {gain:13.0f} {'':8s} {per}")
    # Major Mender's Potion: +88 healing for 30 s, but it takes the potion cooldown from a mana potion.
    st = dict(stats, heal=stats["heal"] + 88)
    gain = (burst_hps(derive(st, talents), talents, sc) - b0) * 30
    lost = sc.get("potion", 0) * r0["lam"]
    print(f"{'Major Mender s Potion (+88 for 30 s)':46s} {50.0:5.1f}s {gain:13.0f} {'':8s} "
          f"{gain / 50:18.0f}   and it costs the mana potion it replaces: -{lost:.0f} healing when mana-limited")


def old_weights_check():
    print("\n### Our older weights (priest-stat-weights.py) against this model")
    print("older, mana runs out: Spirit 2.0, Intellect 1.6, 1 mp5 5.7; older, mana lasts: Spirit 0.25")
    for label, stats, talents, sc in (("55 dungeon", STATS_55, TALENTS_55, SC_DUNGEON),
                                      ("60 raid", STATS_60, TALENTS_HOLY, SC_RAID)):
        for T in FIGHTS:
            w, _ = weights(stats, talents, sc, T)
            r = solve(derive(stats, talents), talents, sc, T)
            print(f"{label:11s} {T // 60} min ({r['limited']}-limited): Spirit {w['spirit']:.2f}, Int {w['int']:.2f}, "
                  f"mp5 {w['mp5']:.2f}, 1% crit {w['crit_extra']:.1f}")


def sensitivity():
    print("\n### Sensitivity: what the unknowns move (level 60 raid, 5 minutes)")
    base_w, base = weights(STATS_60, TALENTS_HOLY, SC_RAID, 300)

    def line(label, stats=STATS_60, talents=TALENTS_HOLY, sc=SC_RAID, rules=None):
        saved = dict(RULES)
        if rules:
            RULES.update(rules)
        w, h = weights(stats, talents, sc, 300)
        RULES.clear()
        RULES.update(saved)
        print(f"{label:58s} healing {h:7.0f} ({(h / base - 1) * 100:+5.1f}%)  Spirit {w['spirit']:.2f} "
              f"Int {w['int']:.2f} mp5 {w['mp5']:.2f}")

    line("baseline (deep Holy, Litany 10%, half the casts alternate)")
    line("Litany of Light refunds 20% (not what the simulator's data says)", rules=dict(litany_refund=0.20))
    line("every cast alternates (Litany on all)", sc=dict(SC_RAID, litany_share=1.0))
    line("no Litany at all", sc=dict(SC_RAID, litany_share=0.0))
    line("deep Holy without Prayer of Mending", talents=dict(TALENTS_HOLY, pom=False))
    line("Prayer of Mending: only 3 of 5 heals count", sc=dict(SC_RAID, pom_land=0.6))
    line("hybrid 21/30 (Penance 4, Soul Warding shields)", talents=TALENTS_HYBRID)
    line("no runes", sc=dict(SC_RAID, rune=0.0))
    line("no potions, no runes, no Dark Sacrifice", sc=dict(SC_RAID, rune=0.0, potion=0.0, dark_sacrifice=0.0))
    line("Spirit constant 13 instead of 12.5 per tick", rules=dict(spirit_regen_a=6.5))
    line("pool 340 larger (the first pass's base mana 1,436)", stats=dict(STATS_60, base_mana=1436.0))
    line("Spiritual Healing 9% (the first pass)", talents=dict(TALENTS_HOLY, spiritual_healing=0.09))
    line("Inner Focus once a fight (the first pass)", rules=dict(inner_focus_cd=1e9))
    line("overheal 40% on direct heals instead of 25%",
         sc=dict(SC_RAID, overheal=dict(direct=0.40, hot=0.35, shield=0.15)))
    line("idle blocks of 20 s (more time outside the rule)", sc=dict(SC_RAID, idle_block=20.0))


def downrank_table():
    """Healing per mana by rank as healing power grows (level 60, deep Holy, no overheal, no crit, no Litany)."""
    print("\n### Downranking: healing per mana by rank and healing power (level 60, deep Holy talents, raw heal)")
    hps = (300, 563, 800, 1000, 1200)
    print(f"{'rank':16s} {'heal at 563':>11s} " + " ".join(f"{h:>6d}" for h in hps))
    for spell, ranks in (("Greater Heal", (1, 2, 3, 4, 5)), ("Flash Heal", (4, 5, 6, 7)), ("Renew", (6, 7, 8, 9, 10)),
                         ("Heal", (4,))):
        for rank in ranks:
            cells = []
            for h in hps:
                d = dict(hp=h, crit=0.0, level=60)
                c = cast(spell, rank, d, TALENTS_HOLY)
                cells.append(f"{c['hpm']:6.2f}")
            d = dict(hp=563, crit=0.0, level=60)
            print(f"{spell + ' ' + str(rank):16s} {cast(spell, rank, d, TALENTS_HOLY)['raw']:11.0f} " + " ".join(cells))


def flash_table():
    print("\n### Flash Heal with Holy Binding (half of it also heals him, if he is hurt), level 60, 25% overheal")
    d = derive(STATS_60, TALENTS_HOLY)
    gh = cast("Greater Heal", 5, d, TALENTS_HOLY, overheal=0.25, litany_share=0.5)
    print(f"Greater Heal 5: {gh['hpm']:.2f} per mana, {gh['hps']:.0f} per second, 2.5 s cast")
    for share in (0.0, 0.5, 1.0):
        c = cast("Flash Heal", 7, d, TALENTS_HOLY, overheal=0.25, litany_share=0.5, self_heal=share)
        print(f"Flash Heal 7, self-heal {share:.0%} useful: {c['hpm']:.2f} per mana, {c['hps']:.0f} per second")


def penance_breakeven():
    print("\n### Penance ranks 1-4 against Greater Heal 5 (level 60, hybrid 21/30; costs and bolts from the simulator)")
    d = derive(STATS_60, TALENTS_HYBRID)
    gh = cast("Greater Heal", 5, d, TALENTS_HYBRID, overheal=0.25, litany_share=0.5)
    print(f"Greater Heal 5: {gh['hpm']:.2f} effective healing per mana, {gh['hps']:.0f} per second")
    for rank in (1, 2, 3, 4):
        c = cast("Penance", rank, d, TALENTS_HYBRID, overheal=0.25, litany_share=0.5)
        print(f"Penance {rank}: {c['raw']:5.0f} a cast ({c['heal']:5.0f} effective) in 2 s for {c['mana']:.0f} mana: "
              f"{c['hpm']:.2f} per mana, {c['hps']:.0f} per second, coefficient share kept "
              f"{coefficient_share('Penance', rank, 60):.2f}")


def requested_table():
    """The table the README quotes: stat weights (healing power = 1) on a 5-minute fight and when mana lasts."""
    print("\n### Stat weights for the README (healing power = 1): 5-minute fight, and when mana lasts (burst)")
    print(f"{'case':58s} {'limit':>5s} {'Spirit':>6s} {'Int':>5s} {'mp5':>5s} {'1% crit':>7s} | burst: "
          f"{'Spirit':>6s} {'Int':>5s} {'mp5':>5s} {'1% crit':>7s}")
    cases = (
        ("53 dungeon, his sheet and talents (13/32, Mending)", STATS_53, TALENTS_55, SC_DUNGEON),
        ("53 dungeon, same, all 16% sheet crit his own", STATS_53_SHEETCRIT, TALENTS_55, SC_DUNGEON),
        ("53 dungeon, same, no mana potion", STATS_53, TALENTS_55, dict(SC_DUNGEON, potion=0.0)),
        ("53 dungeon, his talents without Prayer of Mending", STATS_53, dict(TALENTS_55, pom=False), SC_DUNGEON),
        ("55 dungeon, same gear and talents", STATS_55, TALENTS_55, SC_DUNGEON),
        ("60 raid, deep Holy with Mending (assumed pre-raid set)", STATS_60, TALENTS_HOLY, SC_RAID),
        ("60 raid, same, Improved Renew not taken", STATS_60, dict(TALENTS_HOLY, improved_renew=0.0), SC_RAID),
        ("60 raid, deep Holy without Mending", STATS_60, dict(TALENTS_HOLY, pom=False), SC_RAID),
        ("60 dungeon (5 players, no rune or Dark Sacrifice)", STATS_60, TALENTS_HOLY,
         dict(SC_DUNGEON, potion=1800.0)),
    )
    for label, stats, talents, sc in cases:
        w, _ = weights(stats, talents, sc, 300)
        r = solve(derive(stats, talents), talents, sc, 300)
        wb, _ = weights(stats, talents, sc, 0, fn=lambda st: burst_hps(derive(st, talents), talents, sc))
        print(f"{label:58s} {r['limited']:>5s} {w['spirit']:6.2f} {w['int']:5.2f} {w['mp5']:5.2f} "
              f"{w['crit_extra']:7.1f} |        {wb['spirit']:6.2f} {wb['int']:5.2f} {wb['mp5']:5.2f} "
              f"{wb['crit_extra']:7.1f}")
    print("\n### Sage's Tea (+44 healing) against Wicked Smoothie (+20 Spirit): healing a second added")
    for label, stats, talents, sc in cases[:1] + cases[4:6]:
        for T in FIGHTS:
            base = solve(derive(stats, talents), talents, sc, T)
            tea = solve(derive(dict(stats, heal=stats["heal"] + 44), talents), talents, sc, T)["heal"]
            smo = solve(derive(dict(stats, spirit=stats["spirit"] + 20), talents), talents, sc, T)["heal"]
            print(f"{label[:34]:34s} {T // 60} min ({base['limited']}): tea {(tea - base['heal']) / T:+5.1f}, "
                  f"smoothie {(smo - base['heal']) / T:+5.1f}")
        b0 = burst_hps(derive(stats, talents), talents, sc)
        print(f"{label[:34]:34s} burst: tea {burst_hps(derive(dict(stats, heal=stats['heal'] + 44), talents), talents, sc) - b0:+5.1f}, "
              f"smoothie {burst_hps(derive(dict(stats, spirit=stats['spirit'] + 20), talents), talents, sc) - b0:+5.1f}")
    print("\n### Regeneration check against his sheet (MEASURED: 39.28 not casting, 20.84 casting at Spirit 245, 12 mp5)")
    d = derive(dict(STATS_53, mp5=12.0), TALENTS_55)
    print(f"model at Spirit 245 with 12 mp5: {d['regen_idle']:.2f} a second not casting ({d['regen_idle'] * 5:.0f} per 5 s), "
          f"{d['regen_cast']:.2f} casting ({d['regen_cast'] * 5:.0f} per 5 s); pool {d['pool']:.0f} (sheet 4,588)")


def main():
    print("# heal_model.py output (WoW: Forever priest healing model, Dec 25, 2026)")
    print("\nAssumed stat totals (not synced by the addon):")
    print(f"  (a0) level 53, his sheet:   {STATS_53}")
    print(f"  (a) level 55, current gear: {STATS_55}")
    print(f"  (b) level 60, pre-raid:     {STATS_60}")
    print("  Not modelled for want of a number: " + "; ".join(f"{k} ({v})" for k, v in NOT_MODELLED.items()))

    spell_table(STATS_55, TALENTS_55, SC_DUNGEON, "(a) Level 55 dungeon, every rank he has (overheal 15% direct, 25% Renew, 10% Shield)")
    spell_table(STATS_60, TALENTS_HOLY, SC_RAID, "(b) Level 60 raid, deep Holy 16/35 (overheal 25% direct, 35% Renew, 15% Shield)")
    spell_table(STATS_60, TALENTS_HYBRID, SC_RAID, "(b2) Level 60, hybrid 21/30 (Penance, Soul Warding)")

    requested_table()
    spell_table(STATS_53, TALENTS_55, SC_DUNGEON, "(a0) Level 53 dungeon, his sheet and talents")
    fight_table(STATS_53, TALENTS_55, SC_DUNGEON, "(a0) Level 53 dungeon")
    consumable_table(STATS_53, TALENTS_55, SC_DUNGEON, "(a0) Level 53 dungeon")
    fight_table(STATS_55, TALENTS_55, SC_DUNGEON, "(a) Level 55 dungeon")
    fight_table(STATS_55, TALENTS_55_PENANCE, SC_DUNGEON, "(a2) Level 55 dungeon with Penance talented (rank 3 from 50)")
    fight_table(STATS_55, dict(TALENTS_55, pom=False), SC_DUNGEON, "(a3) Level 55 dungeon WITHOUT Prayer of Mending")
    fight_table(STATS_60, TALENTS_HOLY, SC_RAID, "(b) Level 60 raid, deep Holy")
    fight_table(STATS_60, TALENTS_HYBRID, SC_RAID, "(b2) Level 60 raid, hybrid")
    fight_table(STATS_60, TALENTS_HOLY, dict(SC_RAID, rune=0.0, potion=0.0, dark_sacrifice=0.0, inner_focus_mana=0.0),
                "(b3) Level 60 raid, deep Holy, no potion, rune or Dark Sacrifice")

    fight_table(STATS_60, dict(TALENTS_HOLY, pom=False), SC_RAID, "(b4) Level 60 raid, deep Holy WITHOUT Prayer of Mending")

    demand_table(STATS_55, TALENTS_55, SC_DUNGEON, "(a) Level 55 dungeon", (100, 150, 200, 250, 300, 400))
    demand_table(STATS_60, TALENTS_HOLY, SC_RAID, "(b) Level 60 raid, deep Holy", (200, 300, 400, 500, 600, 800))

    prayer_table(STATS_55, TALENTS_55, SC_DUNGEON, "(a) Level 55", 3)
    prayer_table(STATS_60, TALENTS_HOLY, SC_RAID, "(b) Level 60", 5)
    prayer_table(STATS_60, TALENTS_HOLY, SC_RAID, "(b) Level 60", 2)

    consumable_table(STATS_55, TALENTS_55, SC_DUNGEON, "(a) Level 55 dungeon")
    consumable_table(STATS_60, TALENTS_HOLY, SC_RAID, "(b) Level 60 raid")

    old_weights_check()
    sensitivity()
    downrank_table()
    flash_table()
    penance_breakeven()


if __name__ == "__main__":
    main()
