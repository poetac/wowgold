#!/usr/bin/env python3
"""Shadow priest solo kill model, levels 53-59, World of Warcraft: Forever.  No dependencies.

Run:  python3 shadow_model.py            (prints every table used in 04-shadow-leveling-math.md)

What is CHECKED (T = Forever tooltip on nether.wowhead.com/forever/tooltip/spell/<id>, read 2026-12-25):
  Mind Blast r8 (10946, lvl 52)  310 mana, 1.5 s cast, 8 s cooldown, 406-428
  Mind Blast r9 (10947, lvl 58)  350 mana, 485-511
  SW:Pain r7 (10893, lvl 50)     385 mana, 582 over 18 s;  r8 (10894, lvl 58) 470 mana, 762 over 18 s
  Mind Flay r5 (17314, lvl 52)   165 mana, 294 over 3 s channel, 20 yd, 50% slow
  Devouring Plague r5 (19279, lvl 52) 810 mana, 656 over 24 s, heals for the damage (cooldown 24 s: README, T)
  SW:Death r3 (1309635, lvl 48)  250 mana, 402-426, 18 s cooldown, 30% max health backlash if the target lives
  SW:Death r4 (1309636, lvl 56)  340 mana, 447-474
  PW:Shield r8 (10899, lvl 48)   355 mana, absorbs 700, 15 s Weakened Soul;  r9 (10900, lvl 54) 425 mana, absorbs 821
  Holy Fire r6 (15266, lvl 48)   200 mana, 3.5 s cast, 133-166 + 50 over 10 s (stored copy Oct 8: may be stale)
  Spirit Tap (15270)             +100% Spirit for 15 s after a kill, 50% of regeneration continues while casting
  Shadowform (README, T)         +10% Shadow damage, Shadow spells cost 50% less, 15% less physical damage
  Devouring Contagion (README,T) Devouring Plague costs half, jumps to 2 enemies within 10 yd when the target dies
  Vampiric Embrace (README, T)   he is healed for 20% of his Shadow damage on the target
  Dark Inspiration (README, T)   Mind Blast or a full Mind Flay: +15% Spirit for 10 s
  Cannibalize (20577, T)         7% health and mana every 2 s for 10 s, 2 min cooldown, humanoid/undead corpse
  Wand: Glowstar Rod 50.0 dps, Torch of Austen 56.8, Satyr's Touch 58.4 (README, T)

What is a GUIDE CLAIM (B, unchecked): coefficients (Mind Blast 42.9%, SW:Pain 120%, Mind Flay 50%, Devouring Plague
  80%, SW:Death 42.9%: Icy Veins stat page), Spirit regeneration 12.5 + Spirit/4 per 2 s, spell miss 4/5/6% at +0/+1/+2,
  Improved Mind Flay 2/2 = each later tick +25% (Blizzard Dec 4 via TweakTown), Shadow Weaving 3% a stack,
  Wand Specialization +25%, kill XP formula (Classic's; his own Burning Steppes kills at 53 fit it).

What is an ASSUMPTION (A?): everything in ASSUME below.  Mob health and mob damage are NOT from a Forever source: they
  are Classic-era values, used only because no Forever table was found.  The inter-kill time is fitted to his own loot
  log (median 53.5 s between loots at level 52, Dec 2026).  Change ASSUME and rerun to see what moves.

How a pull runs: the script's casts in order (each instant costs a 1.5 s global cooldown), then the wand until the mob
  dies.  "FILL" means Mind Blast whenever it is ready and Mind Flay otherwise until the target has about a second to
  live.  DoTs and the wand are applied as continuous damage; Mind Flay as three ticks.  The mob reaches him 4.5 s after
  the first hit.  Hit in melee with no Shield, a Mind Flay loses a third and a Mind Blast takes 1 s longer (assumed).
  After each kill he loots and walks (inter_kill), Spirit Tap runs 15 s, and he sits to drink and eat only when mana
  is below the script's cost or health below 45%.  The run is 160 pulls after 20 warm-up pulls.

SECOND PASS (research agent 13, 2026-12-25).  Values marked B-sim below were replaced with the open-source simulator
  wowsims/forever at commit 81ff9b7 (2026-12-24): sim/core/spelldata/spells_auto_gen.go (the game files' spell rows),
  the talent curves beside it, sim/priest/*.go, sim/core/target.go (spell miss) and sim/core/base_stats_auto_gen.go
  (CreatureStatsByLevel: the game's ExpectedStat table of creature health and melee dps by level).  B-measured = a
  simulator evidence note with a measurement from logs (EV-0242 Vampiric Embrace 20%, EV-0253 Spirit regeneration).
  Neither is a tooltip.  Tables: 13-sim-spell-data.md.  What changed against the first pass:
    spell bases now scale with HIS level (the first pass used the tooltip's cap-level value: Mind Blast r8 is 407.4
    at 53, not 417; SW:Death r4 448 at 56, not 460.5; Shield r9 801 at 54, not 821); Improved Mind Flay 2/2 is +35% a
    tick, compounding (1 / 1.35 / 1.82 = 1.39 x a plain channel; was 1.25 x); mob health and melee dps by level from
    the game table (3,317 and 62.8 at 53; were 3,090 and 58.3); Shadow Focus 5/5 = 5% hit (was 4%); Vampiric Embrace
    costs 40 before Shadowform (was 15 after); pushback from the measured rule (an unshielded Mind Flay in melee
    lands 61% of its damage, was 67%; Mind Blast +0.45 s, was +1.0 s); pool at 53 scaled to the simulator's level-60 base (4,140; was
    4,400); crit per Intellect 59.52; a Twin Disciplines switch (its class masks name SW:Pain, Mind Flay, Devouring
    Plague and SW:Death, not Mind Blast).  Coefficients, Darkness 10%, Shadowform, Shadow Weaving 3% a stack, Spirit
    Tap, Dark Inspiration and the 6.25 + Spirit/8 regeneration all agree with the first pass: now B-sim / B-measured.

THIRD PASS (gap agent regen-coeff, 2026-12-25), against wowsims/forever f93a490 (Dec 25), his synced talents (Shadow
  group 14/0/32) and his synced sheet.  MEASURED = his data; GAME = the simulator's game rows (spells_auto_gen.go);
  SIM = simulator code.  Every spell row above was re-read and agrees.  What changed, each against the PR 194 file:
    Wand Specialization: 0/2, so wand_spec 1.0 (was 1.25).  Wand 50.09 dps (db.json item 15281), and a wand shot can
      crit for x1.5 on spell crit (SIM: sim/common/shared/wand_shoot.go:32); it is Arcane, so Shadowform adds nothing.
    Meditation 3/3: meditation 0.5 (was 0; MEASURED twice: talents sync, and the sheet's casting regen is exactly half
      the Spirit part).  Meditation and Spirit Tap ADD while casting, capped at all of it (SIM: mana.go:193-198 and
      mana_regen_casting_test.go; a code reading, no log): the model took the larger of the two.
    Dark Inspiration 3/5: +9% Spirit (was 15%; GAME curve row 1326159: 3/6/9/12/15).
    Twin Disciplines 5/5: twin 1.05 on SW:Pain, Mind Flay, Devouring Plague, SW:Death (was off).
    Improved Shadow Word: Pain 2/2: 24 s, 8 ticks (was 18 s; GAME curve row 15275: 3,000 ms a rank).
    Shadow Weaving: stacks are now counted (3% each, 5 at most, 15 s, one per landed Shadow cast; ticks add none; a
      DoT tick reads the stacks at the tick, R-0006), in place of a flat 6%.
    Spell power 203 = 187 on gear (GAME item sum 158 + suffixes 14 + three Mystic Thick Armor Kits 15) + 16 from the
      Jewel of the Guard Captain in forest and grassland zones (db.json item 270225; Felwood is one).  The sheet's 283
      to 325 carried about 80 that no gear explains: it fits Rallying Cry of the Dragonslayer (+80, +10% crit; one
      site, unchecked), with the sheet's 15% haste and 10 extra mp5 fitting Warchief's Blessing.  Section 7 runs 283.
    Crit 6.0% = the sheet's 16.02 (Holy school; the Shadow school is not synced) less that 10 (was assumed 5%).
    Intellect 242, armor 1,784 (sheet, elixirs gone).  2 mp5 on gear, never paused, added to regeneration.
    Shield takes 0.10 of healing power (GAME row 10899 coefficient; healing 320 in a forest zone): +32 absorb.
    Holy Fire and Smite cannot be cast in Shadowform (GAME: rows 15266 and 10934 carry Not Shapeshifted and name no
      Shadowform stance, unlike Mind Blast or Power Word: Shield; SIM: shapeshift.go:21-33): rotations d1 and d2 are
      kept for the record, marked, and left out of every "best" pick.
    Spell hit as an input (hit; Shadow Focus 5% is separate).  No 1% miss floor in Forever (SIM: spell_result.go:337).
    Section 5's pool and health by level: 958 at 53 rising to the simulator's 1,096 at 60 (an estimate between).
  Still not from a Forever source: mob health multiplier 1.0, mob swing and hit chance, time between kills, kill XP
  formula, eat rate, drink rate.  Inner Focus (he has it in this group: one free spell every 3 minutes) is left out.
"""
import copy

# ----------------------------------------------------------------------------------------------- inputs
# name: (mana, cast_or_channel_s, BasePoints, coefficient, shadow?, BaseLevel, MaxLevel, points per level)
# All rows B-sim (spells_auto_gen.go); the first pass's tooltip readings (T) are these rows at their MaxLevel.
# base at his level = BasePoints + per level x (min(level, MaxLevel) - BaseLevel).  DoTs: ticks x the tick's row.
SPELLS = {
    "MB8": (310, 1.5, 405.0, 0.429, True, 52, 57, 2.4),     # 10946: 407.4 at 53, 417 from 57
    "MB9": (350, 1.5, 485.0, 0.429, True, 58, 63, 2.6),     # 10947: 485 at 58, 490.2 at 60
    "SWP7": (385, 0.0, 582.0, 1.20, True, 50, 0, 0.0),      # 10893: 6 ticks of 97, 0.2 a tick
    "SWP8": (470, 0.0, 762.0, 1.20, True, 58, 0, 0.0),      # 10894: 6 ticks of 127
    "MF5": (165, 3.0, 294.0, 0.501, True, 52, 0, 0.0),      # 17314: 3 ticks of 98, 0.167 a tick
    "DP5": (810, 0.0, 656.0, 0.80, True, 52, 0, 0.0),       # 19279: 8 ticks of 82, 0.1 a tick, 24 s cooldown
    "SWD3": (250, 0.0, 403.0, 0.429, True, 48, 53, 2.2),    # 1309635: 414 from 53
    "SWD4": (340, 0.0, 448.0, 0.429, True, 56, 61, 2.5),    # 1309636: 448 at 56, 458 at 60
    "HF6": (200, 3.5, 139.0 + 50.0, 0.75 + 0.25, False, 48, 54, 1.7),   # 15266: direct 139 + 1.7/level, burn 5 x 10
}
TWIN = ("SWP", "MF", "DP", "SWD")     # B-sim: the spells Twin Disciplines' class masks name (Mind Blast is not one)


def spell_base(key, level):
    mana, cast, base, coef, shadow, bl, ml, ppl = SPELLS[key]
    return base + ppl * max(0, (min(level, ml) if ml else level) - bl)


# rank: (mana, BasePoints, per level, BaseLevel, MaxLevel)  B-sim (10899, 10900).  r8 699.5 at 53; r9 801 at 54,
# 805.2 at 55, 822 from 59 (the first pass used 821 from 54).  The simulator adds 0.10 of his HEALING power: not
# counted here (his healing power in Shadow gear is not synced).
SHIELD = {8: (355, 680.0, 3.9, 48, 53), 9: (425, 801.0, 4.2, 54, 59)}


def shield_absorb(rank, level):
    mana, base, ppl, bl, ml = SHIELD[rank]
    return base + ppl * max(0, min(level, ml) - bl)


ASSUME = dict(
    level=53,
    spell_power=203.0,     # GAME item sum 187 + 16 (Jewel of the Guard Captain, forest zones); see THIRD PASS
    shadow_power=0.0,      # extra Shadow-only damage (Elixir of Shadow Power, Felcloth, Umbral Crystal)
    spirit=245.0,          # OWN: sheet, Dec 25 (was assumed 215)
    intellect=242.0,       # MEASURED: sheet, Dec 25 18:25 UTC, elixirs gone (253 with one up)
    base_mana=958.0,       # OWN: sheet mana 4,753 less 15 x 253 (was assumed 840). Old note: pool less 15 x Intellect.  B-sim gives 1,096 at level 60 (1376 + 20 - 300); the
                           # simulator is level 60 only, so 53 keeps the first pass's ratio: 1100 x 1096 / 1436
    max_health=3390.0,     # OWN: sheet, Dec 25
    crit=0.060,            # MEASURED sheet 16.02% (Holy school) less 10 that fits a world buff (unchecked)
    hit=0.0,               # spell hit from gear (he has none); Shadow Focus is separate
    mp5=2.0,               # GAME: Charstone Dirk; never paused (MEASURED on the sheet's casting regen)
    heal_power=320.0,      # GAME item sum 304 + 16 in forest zones: the Shield takes 0.10 of it
    swp_duration=24.0,     # GAME + OWN: 18 s + 6 s (Improved Shadow Word: Pain 2/2), a tick every 3 s
    dark_insp_mult=1.09,   # GAME curve 3/6/9/12/15%; OWN: 3/5
    crit_mult=2.0,         # Shadowform: Shadow crits hit twice as hard (T); DoTs can crit (B)
    darkness=1.10,         # B-sim: Darkness curve 2/4/6/8/10% (5/5 taken: his talents are not synced)
    shadowform=1.10,       # T
    weaving=0.03,          # GAME: 3% a stack, 5 stacks, 15 s, 100% chance at 3/3 (OWN), on each landed Shadow CAST
                           # (ticks add no stacks).  Stacks are counted per mob (0 turns the talent off)
    twin=1.05,             # Twin Disciplines on SW:Pain, Mind Flay, Devouring Plague, SW:Death: 5/5 (OWN; GAME masks)
    imf_ramp=1.35,         # B-sim: Improved Mind Flay curve 18% / 35%; each tick = the one before x 1.35
    imf=(1 + 1.35 + 1.35 ** 2) / 3,   # = 1.391: a full channel against a plain one (1.25 in the first pass)
    wand_dps=50.09, wand_spec=1.0,   # GAME: Glowstar Rod 50.088 dps; OWN: Wand Specialization 0/2
    meditation=0.5,        # OWN + MEASURED: Meditation 3/3; Spirit Tap's 50% adds to it (SIM), capped at 1
    spirit_tap=True, dark_inspiration=True, vampiric_embrace=True,
    contagion=True,
    mob_level_delta=0,     # mob level minus his level
    mob_hp_mult=1.0,
    inter_kill=30.0,       # s of looting and walking between kills: 30 fits his loot log (see section 8);
                           # 12 is a dense camp where the next mob is in range
    regen_mult=1.0,        # scales Spirit regeneration (the formula is a guide claim)
    mob_dmg_mult=1.0,      # scales mob damage (assumed)
    fill_floor=0.25,       # "Flay/MB to the end" stops casting below this share of the mana pool
    hp_spread=0.15,        # mob health varies +-15% pull to pull (same sequence in every run)
    cannibalize=False,     # humanoid/undead corpses available
    drink_rate=117.5,      # mana/s (Sage's Tea 3,525 mana, T; 30 s duration assumed)
    eat_rate=0.04,         # share of max health per second (A?)
    armor=1784.0,          # MEASURED: sheet, Dec 25 18:25 UTC (2,234 with Elixir of Greater Defense)
    well_fed=1.05, rested=1.0,
    shield_rank=8, mb="MB8", swp="SWP7", swd_rank="SWD3",
    # Pushback rule B-measured (simulator EV-0240): a hit cuts a quarter of a channel's full length off its end
    # (0.75 s of a Mind Flay: the third tick is lost), and delays a hardcast by 1.0 s for the first hit, capped at
    # the cast time already done.  A? on top: the mob swings every 2 s and 90% of its swings land.
    pushback_mf=0.61,      # 0.9 x (1 + 1.35) / (1 + 1.35 + 1.82) + 0.1: the third tick is 44% of an improved channel
                           # (the first pass used 0.67 = two of three equal ticks)
    pushback_mb=0.45,      # 0.9 x 0.75 (a swing falls in the 1.5 s) x 0.67 s mean delay (the first pass used 1.0)
)

# B-sim: CreatureStatsByLevel in sim/core/base_stats_auto_gen.go, the game files' ExpectedStat table ("creature
# values by level").  A creature's own health multiplier is NOT in the simulator: 1.0 is A? (an ordinary non-elite).
# The first pass used Classic-era numbers 7% lower (3,090 at 53).
MOB_HP = {48: 2681, 49: 2779, 50: 2909, 51: 3040, 52: 3174, 53: 3317, 54: 3458, 55: 3602, 56: 3755, 57: 3909,
          58: 4105, 59: 4234, 60: 4365, 61: 4496, 62: 4629, 63: 4763}
# B-sim: the same table's AutoAttackDps (before the creature's melee mod, 1.0 for a creature with no mana, 0.93 /
# 0.73 for most casters, and before his armor).  The first pass assumed 1.1 x level (58.3 at 53).
MOB_DPS = {48: 56.32, 49: 57.64, 50: 59.04, 51: 60.19, 52: 61.66, 53: 62.84, 54: 64.28, 55: 65.62, 56: 66.92,
           57: 68.33, 58: 69.64, 59: 71.06, 60: 72.54, 61: 73.84, 62: 75.30, 63: 76.63}


def mob_raw_dps(ml):       # B-sim table; misses, dodges and the mob's own abilities are not modelled
    return MOB_DPS[ml]


def kill_xp(cl, ml):       # Classic formula (B); his three Burning Steppes kills at 53 averaged 290, which fits
    base = 45 + 5 * ml
    if ml >= cl:
        return base * (1 + 0.05 * min(ml - cl, 4))
    zd = 15 if cl < 55 else 16 if cl < 60 else 17
    return max(0.0, base * (1 - (cl - ml) / zd))


def miss(delta, shadow_focus=0.05, hit=0.0):
    # B-sim (sim/core/target.go spellMissChance): 4% at equal level, one point a level, 17% at +3 or more.
    # Shadow Focus 5/5 = 5% (curve 1..5; the first pass used 4%).
    base = 0.17 if delta >= 3 else max(0.0, 0.04 + 0.01 * delta)
    return max(0.0, base - shadow_focus - hit), max(0.0, base - hit)      # spells, wand (no 1% floor: SIM)


# ----------------------------------------------------------------------------------------------- simulation
class Sim:
    DT = 0.1

    def __init__(self, cfg):
        self.c = c = cfg
        self.t = 0.0
        self.max_mana = c["base_mana"] + 15 * c["intellect"]
        self.mana = self.max_mana
        self.hp = c["max_health"]
        self.cd = dict(MB=0.0, SWD=0.0, DP=0.0, PWS=0.0, CANN=0.0)
        self.tap_until = -1.0
        self.di_until = -1.0
        self.last_spend = -99.0
        self.shield = 0.0
        self.kills = 0
        self.xp = 0.0
        self.rest_time = 0.0
        self.fight_time = 0.0
        self.mana_spent = 0.0
        self.deaths = 0
        self.backlash = 0
        self.mobs = []
        self.ml = c["level"] + c["mob_level_delta"]
        self.smiss, self.wmiss = miss(c["mob_level_delta"], hit=c.get("hit", 0.0))
        self.mult = c["shadowform"] * c["darkness"] * (1 + c["crit"] * (c["crit_mult"] - 1))
        self.wand = c["wand_dps"] * c["wand_spec"] * (1 + 0.5 * c["crit"]) * (1 - self.wmiss)   # crit x1.5 (SIM)
        dr = c["armor"] / (c["armor"] + 400 + 85 * self.ml)
        self.mob_dps = mob_raw_dps(self.ml) * (1 - dr) * 0.85 * c["mob_dmg_mult"]
        self.seed = 12345

    # -- helpers
    def sp(self, shadow=True):
        return self.c["spell_power"] + (self.c["shadow_power"] if shadow else 0.0)

    def dmg(self, key, mult=1.0):
        mana, cast, _, coef, shadow = SPELLS[key][:5]
        base = spell_base(key, self.c["level"])
        d = (base + coef * self.sp(shadow)) * mult * (1 - self.smiss)
        if key.startswith(TWIN):
            d *= self.c["twin"]
        return d * (self.mult if shadow else 1 + self.c["crit"] * 0.5)

    def sw(self, m):
        """Shadow Weaving's factor on this mob now."""
        if m["sw"] and self.t > m["sw_until"]:
            m["sw"] = 0
        return 1 + self.c["weaving"] * m["sw"]

    def weave(self, m):
        """A landed Shadow cast adds a stack (after its own damage is worked out)."""
        if self.c["weaving"] > 0:
            m["sw"] = min(5, m["sw"] + 1)
            m["sw_until"] = self.t + 15.0

    def cost(self, key):
        mana, shadow = SPELLS[key][0], SPELLS[key][4]
        if key.startswith("DP") and self.c["contagion"]:
            mana *= 0.5
        return mana * (0.5 if shadow else 1.0)

    def spend(self, mana):
        self.mana -= mana
        self.mana_spent += mana
        self.last_spend = self.t

    def hurt(self, mob, d, shadow=True):
        d = min(d, mob["hp"])
        mob["hp"] -= d
        if mob["aggro"] is None:
            mob["aggro"] = self.t
        if shadow and mob["ve"]:
            self.hp = min(self.c["max_health"], self.hp + 0.20 * d)
        if mob["hp"] <= 1e-9 and not mob["dead"]:
            mob["dead"] = True
            self.kills += 1
            self.xp += kill_xp(self.c["level"], self.ml) * self.c["well_fed"] * self.c["rested"]
            if self.c["spirit_tap"]:
                self.tap_until = self.t + 15.0
            if mob["dp"] > 0 and self.c["contagion"]:
                n = 0
                for o in self.mobs:
                    if not o["dead"] and n < 2:
                        o["dp"] = 24.0
                        o["dp_rate"] = mob["dp_rate"]
                        if o["aggro"] is None:
                            o["aggro"] = self.t
                        n += 1
        return d

    def step(self, dur, wand=None, resting=False):
        c = self.c
        n = max(1, int(round(dur / self.DT)))
        dt = dur / n
        for _ in range(n):
            self.t += dt
            # mana regeneration
            spi = c["spirit"]
            tap = self.t < self.tap_until
            if tap:
                spi *= 2.0
            if c["dark_inspiration"] and self.t < self.di_until:
                spi *= c["dark_insp_mult"]
            rate = c["regen_mult"] * (12.5 + spi / 4.0) / 2.0
            if self.t - self.last_spend < 5.0:
                rate *= min(1.0, c["meditation"] + (0.5 if tap else 0.0))    # the shares add (SIM: mana.go:193-198)
            rate += c.get("mp5", 0.0) / 5.0
            if resting:
                rate += c["drink_rate"]
                self.hp = min(c["max_health"], self.hp + c["eat_rate"] * c["max_health"] * dt)
            self.mana = min(self.max_mana, self.mana + rate * dt)
            # mobs
            for m in self.mobs:
                if m["dead"]:
                    continue
                if m["swp"] > 0:
                    self.hurt(m, m["swp_rate"] * dt * self.sw(m))
                    m["swp"] -= dt
                if m["dp"] > 0 and not m["dead"]:
                    d = self.hurt(m, m["dp_rate"] * dt * self.sw(m))
                    self.hp = min(c["max_health"], self.hp + d)
                    m["dp"] -= dt
                if not m["dead"] and m["aggro"] is not None and self.t - m["aggro"] > 4.5:
                    d = self.mob_dps * dt
                    a = min(self.shield, d)
                    self.shield -= a
                    self.hp -= d - a
            if wand is not None and not wand["dead"]:
                self.hurt(wand, self.wand * dt, shadow=False)
            if self.hp <= 0:
                self.deaths += 1
                self.hp = c["max_health"]
                self.mana = self.max_mana
                self.t += 120.0
                self.rest_time += 120.0
                for m in self.mobs:
                    m["dead"] = True

    def in_melee(self):
        return any((not m["dead"]) and m["aggro"] is not None and self.t - m["aggro"] > 4.5 for m in self.mobs)

    def target(self, idx=None):
        if idx is not None and idx < len(self.mobs) and not self.mobs[idx]["dead"]:
            return self.mobs[idx]
        for m in self.mobs:
            if not m["dead"]:
                return m
        return None

    def mob_hp(self):
        self.seed = (self.seed * 1103515245 + 12345) % 2147483648
        u = self.seed / 2147483648.0
        return MOB_HP[self.ml] * self.c["mob_hp_mult"] * (1 + self.c["hp_spread"] * (2 * u - 1))

    # -- one pull
    def rate_on(self, m):
        """damage per second the target takes without another cast (DoTs + wand)"""
        return ((m["swp_rate"] if m["swp"] > 0 else 0.0) + (m["dp_rate"] if m["dp"] > 0 else 0.0)
                + self.wand)

    def gcd(self, wand=None):
        if self.target() is not None:        # after the last kill he can walk during the global cooldown
            self.step(1.5, wand=wand)

    def cast_mb(self, m):
        c = self.c
        key = c["mb"]
        if self.cd["MB"] > self.t or self.mana < self.cost(key):
            return False
        cast = 1.5 + (c["pushback_mb"] if (self.in_melee() and self.shield <= 0) else 0.0)
        self.step(cast)
        if m["dead"]:
            return True
        self.spend(self.cost(key))
        self.cd["MB"] = self.t + 8.0
        self.hurt(m, self.dmg(key) * self.sw(m))
        self.weave(m)
        self.di_until = self.t + 10.0
        return True

    def cast_mf(self, m):
        c = self.c
        if self.mana < self.cost("MF5"):
            return False
        self.spend(self.cost("MF5"))
        pushed = self.in_melee() and self.shield <= 0
        total = self.dmg("MF5", c["imf"] * (c["pushback_mf"] if pushed else 1.0))
        r = c["imf_ramp"] if c["imf"] > 1 else 1.0
        ticks = [1.0, r, r * r]
        self.weave(m)
        for k in ticks:
            self.step(1.0)
            if m["dead"]:
                return True
            self.hurt(m, total * k / sum(ticks) * self.sw(m))
        if not pushed:
            self.di_until = self.t + 10.0
        return True

    def swd_ready(self, m):
        c = self.c
        if self.cd["SWD"] > self.t or self.mana < self.cost(c["swd_rank"]):
            return False
        lo = ((spell_base(c["swd_rank"], c["level"]) - 12 + 0.429 * self.sp()) * c["shadowform"] * c["darkness"]
              * c["twin"] * self.sw(m))
        return m["hp"] <= lo                 # the lowest non-crit hit kills: no backlash unless it misses

    def pull(self, script, n_mobs=1, swd_finisher=False):
        c = self.c
        self.mobs = [dict(hp=self.mob_hp(), swp=0.0, swp_rate=0.0, dp=0.0, dp_rate=0.0, ve=False, aggro=None,
                          dead=False, sw=0, sw_until=0.0) for _ in range(n_mobs)]
        t0 = self.t
        for act in script:
            idx = None
            if isinstance(act, tuple):
                act, idx = act
            m = self.target(idx)
            if m is None:
                break
            r = self.rate_on(m)
            if act == "PWS":
                mana = SHIELD[c["shield_rank"]][0]
                absorb = shield_absorb(c["shield_rank"], c["level"]) + 0.10 * c.get("heal_power", 0.0)
                if self.cd["PWS"] > self.t or self.mana < mana:
                    continue
                self.spend(mana)
                self.shield = absorb
                self.cd["PWS"] = self.t + 15.0
                self.step(1.5)
            elif act == "VE":
                if not c["vampiric_embrace"] or m["hp"] <= 6.0 * r:
                    continue
                self.spend(20.0)                      # B-sim: 15286 costs 40; half in Shadowform
                m["ve"] = True
                if m["aggro"] is None:
                    m["aggro"] = self.t
                self.gcd(wand=None)
            elif act == "MB":
                if m["hp"] <= 1.5 * r:
                    continue
                if self.cd["MB"] > self.t:
                    self.step(self.cd["MB"] - self.t, wand=m)
                if not m["dead"]:
                    self.cast_mb(m)
            elif act == "SWP":
                key = c["swp"]
                if self.mana < self.cost(key) or m["hp"] <= 4.0 * r:
                    continue
                self.spend(self.cost(key))
                m["swp"] = c["swp_duration"]          # the rate is the tick's: 6 ticks in 18 s, 8 in 24 s
                m["swp_rate"] = self.dmg(key) / 18.0
                self.weave(m)
                if m["aggro"] is None:
                    m["aggro"] = self.t
                self.gcd()
            elif act == "DP":
                if self.cd["DP"] > self.t or self.mana < self.cost("DP5") or m["hp"] <= 6.0 * r:
                    continue
                self.spend(self.cost("DP5"))
                m["dp"] = 24.0
                m["dp_rate"] = self.dmg("DP5") / 24.0
                self.weave(m)
                if m["aggro"] is None:
                    m["aggro"] = self.t
                self.cd["DP"] = self.t + 24.0
                self.gcd()
            elif act == "MF":
                if m["hp"] > 1.0 * r:
                    self.cast_mf(m)
            elif act == "HF":
                if self.mana < self.cost("HF6"):
                    continue
                self.step(3.5)
                self.spend(self.cost("HF6"))
                self.hurt(m, self.dmg("HF6"), shadow=False)
            elif act == "SWD":
                self._swd(m)
            elif act == "FILL":
                # Mind Blast when it is ready, Mind Flay otherwise, until the target is nearly dead or mana is at
                # the floor; then the wand takes over.  Works down every mob of the pull.
                guard = 0
                while guard < 200:
                    guard += 1
                    m = self.target()
                    if m is None or self.mana < c["fill_floor"] * self.max_mana:
                        break
                    r = self.rate_on(m)
                    if swd_finisher and self.swd_ready(m):
                        self._swd(m)
                    elif m["hp"] <= 1.0 * r:
                        self.step(self.DT, wand=m)
                    elif self.cd["MB"] <= self.t and m["hp"] > 1.5 * r and self.mana >= self.cost(c["mb"]):
                        self.cast_mb(m)
                    elif self.mana >= self.cost("MF5"):
                        self.cast_mf(m)
                    else:
                        break
        # wand to the end
        if self.target() is not None:
            self.step(0.5)                                # wand needs half a second standing still (B, one guide)
        guard = 0
        while self.target() is not None and guard < 20000:
            guard += 1
            m = self.target()
            if swd_finisher and self.swd_ready(m):
                self._swd(m)
                continue
            self.step(self.DT, wand=m)
        self.fight_time += self.t - t0
        self.shield = 0.0

    def _swd(self, m):
        key = self.c["swd_rank"]
        if self.cd["SWD"] > self.t or self.mana < self.cost(key):
            return
        self.spend(self.cost(key))
        self.cd["SWD"] = self.t + 18.0
        self.hurt(m, self.dmg(key) * self.sw(m))
        self.weave(m)
        if not m["dead"]:
            self.hp -= 0.30 * self.c["max_health"]
            self.backlash += 1
        self.gcd(wand=None)

    # -- between pulls
    def between(self, script_cost, n_mobs=1):
        c = self.c
        if c["cannibalize"] and self.cd["CANN"] <= self.t and (
                self.mana < 0.62 * self.max_mana or self.hp < 0.62 * c["max_health"]):
            for _ in range(5):
                self.step(2.0)
                self.mana = min(self.max_mana, self.mana + 0.07 * self.max_mana)
                self.hp = min(c["max_health"], self.hp + 0.07 * c["max_health"])
            self.cd["CANN"] = self.t + 120.0
        self.step(c["inter_kill"] * n_mobs)
        if self.mana < script_cost or self.hp < 0.45 * c["max_health"]:
            t0 = self.t
            self.step(1.0)
            while (self.mana < 0.9 * self.max_mana or self.hp < 0.9 * c["max_health"]) and self.t - t0 < 40:
                self.step(1.0, resting=True)
            self.rest_time += self.t - t0


def script_cost(sim, script):
    tot = 0.0
    for act in script:
        if isinstance(act, tuple):
            act = act[0]
        if act == "PWS":
            tot += SHIELD[sim.c["shield_rank"]][0]
        elif act == "MB":
            tot += sim.cost(sim.c["mb"])
        elif act == "SWP":
            tot += sim.cost(sim.c["swp"])
        elif act == "MF":
            tot += sim.cost("MF5")
        elif act == "DP":
            tot += sim.cost("DP5")
        elif act == "HF":
            tot += sim.cost("HF6")
        elif act == "VE":
            tot += 20
    return tot


def run(script, n_mobs=1, pulls=160, swd=False, **over):
    cfg = copy.deepcopy(ASSUME)
    cfg.update(over)
    s = Sim(cfg)
    need = script_cost(s, script)
    warm = 20
    mark = None
    for i in range(pulls + warm):
        if i == warm:
            mark = (s.t, s.kills, s.xp, s.rest_time, s.fight_time, s.mana_spent)
        s.pull(script, n_mobs=n_mobs, swd_finisher=swd)
        s.between(need, n_mobs=n_mobs)
    T = s.t - mark[0]
    k = s.kills - mark[1]
    return dict(kph=3600 * k / T, xph=3600 * (s.xp - mark[2]) / T, rest=(s.rest_time - mark[3]) / T,
                fight=(s.fight_time - mark[4]) / k, cycle=T / k, mana=(s.mana_spent - mark[5]) / k,
                deaths=s.deaths, backlash=s.backlash, need=need)


# ----------------------------------------------------------------------------------------------- rotations
ROT = {
    "a0  Shield, MB, SWP, wand":                 ["PWS", "MB", "SWP"],
    "a1  Shield, MB, SWP, 1 Flay, wand":         ["PWS", "MB", "SWP", "MF"],
    "a2  Shield, MB, SWP, 2 Flay, wand":         ["PWS", "MB", "SWP", "MF", "MF"],
    "a9  Shield, MB, SWP, Flay/MB to the end":   ["PWS", "MB", "SWP", "FILL"],
    "a9v Shield, MB, SWP, VE, Flay/MB to the end": ["PWS", "MB", "SWP", "VE", "FILL"],
    "n0  no Shield: MB, SWP, VE, wand":          ["MB", "SWP", "VE"],
    "n1  no Shield: MB, SWP, VE, 1 Flay, wand":  ["MB", "SWP", "VE", "MF"],
    "n2  no Shield: MB, SWP, VE, 2 Flay, wand":  ["MB", "SWP", "VE", "MF", "MF"],
    "n9  no Shield: MB, SWP, VE, Flay/MB to end": ["MB", "SWP", "VE", "FILL"],
    "b1  heavy wand: SWP, VE, wand":             ["SWP", "VE"],
    "b2  heavy wand: Shield, SWP, wand":         ["PWS", "SWP"],
    "b3  heavy wand: Shield, MB, wand":          ["PWS", "MB"],
    "c1  Shield, MB, SWP, DP, Flay/MB to end":   ["PWS", "MB", "SWP", "DP", "FILL"],
    "c2  no Shield: MB, SWP, DP, Flay/MB to end": ["MB", "SWP", "DP", "FILL"],
    "c2v no Shield: MB, SWP, DP, VE, Flay/MB":   ["MB", "SWP", "DP", "VE", "FILL"],
    "c3  no Shield: MB, SWP, DP, wand":          ["MB", "SWP", "DP"],
    "f1  Shield, MB, SW:Death, SWP, DP, Flay/MB": ["PWS", "MB", "SWD", "SWP", "DP", "FILL"],
    "d1  (not in Shadowform) Holy Fire, Shield, MB, SWP":  ["HF", "PWS", "MB", "SWP", "FILL"],
    "d2  (not in Shadowform) Holy Fire, SWP, VE, wand":    ["HF", "SWP", "VE"],
}
MULTI = {
    "e1  2 mobs: Shield, SWP 2nd, MB, SWP, DP 1st, Flay/MB": ["PWS", ("SWP", 1), ("MB", 0), ("SWP", 0), ("DP", 0),
                                                               "FILL"],
    "e2  2 mobs: no Shield, same":                           [("SWP", 1), ("MB", 0), ("SWP", 0), ("DP", 0), "FILL"],
    "e3  2 mobs: Shield, SWP both, DP 1st, wand only":       ["PWS", ("SWP", 1), ("SWP", 0), ("DP", 0)],
    "e4  3 mobs: Shield, SWP all, MB, DP 1st, Flay/MB":      ["PWS", ("SWP", 2), ("SWP", 1), ("MB", 0), ("SWP", 0),
                                                               ("DP", 0), "FILL"],
    "e5  3 mobs: Shield, SWP all, DP 1st, wand only":        ["PWS", ("SWP", 2), ("SWP", 1), ("SWP", 0), ("DP", 0)],
}


def line(name, r):
    return (f"{name:54s} {r['fight']:5.1f} {r['cycle']:6.1f} {r['mana']:5.0f} {100 * r['rest']:5.1f}% "
            f"{r['kph']:6.1f} {3600 / (r['cycle'] * (1 - r['rest'])):7.1f} {r['xph']:7.0f}"
            + (f"  deaths {r['deaths']}" if r["deaths"] else "") + (f"  backlashes {r['backlash']}" if r["backlash"] else ""))


HEAD = f"{'rotation':54s} fight  cycle  mana  rest%  kills/h  no-rest   XP/h"


def table(title, rots, **kw):
    print(f"\n### {title}")
    print(HEAD)
    out = {}
    for name, sc in rots.items():
        n = max([a[1] for a in sc if isinstance(a, tuple)] + [0]) + 1
        r = run(sc, n_mobs=n, **kw)
        out[name] = r
        print(line(name, r))
    return out


def best(rots=ROT, max_rest=None, swd=False, **kw):
    b = None
    for name, sc in rots.items():
        if name.startswith(("f1", "d1", "d2")):     # d1, d2: Holy Fire cannot be cast in Shadowform (GAME)
            continue
        r = run(sc, swd=swd, **kw)
        if r["deaths"]:
            continue
        if max_rest is not None and r["rest"] > max_rest:
            continue
        if b is None or r["xph"] > b[1]["xph"]:
            b = (name, r)
    return b


PACES = (("his pace (30 s between kills)", 30.0), ("dense camp (12 s between kills)", 12.0))

TESTS = [
    ("+16 spell damage (Lesser Wizard Oil)", dict(spell_power=ASSUME["spell_power"] + 16)),
    ("+24 spell damage, +0% crit (Wizard Oil)", dict(spell_power=ASSUME["spell_power"] + 24)),
    ("+15 spell damage (Lesser Arcane Elixir)", dict(spell_power=ASSUME["spell_power"] + 15)),
    ("+20 spell damage (Arcane Elixir)", dict(spell_power=ASSUME["spell_power"] + 20)),
    ("+35 spell damage (Greater Arcane Elixir)", dict(spell_power=ASSUME["spell_power"] + 35)),
    ("+40 Shadow damage (Elixir of Shadow Power)", dict(shadow_power=40)),
    ("+22 spell damage (Spotted Yellowtail)", dict(spell_power=ASSUME["spell_power"] + 22)),
    ("+28 spell damage (Lobster Stew)", dict(spell_power=ASSUME["spell_power"] + 28)),
    ("+12 Shadow net (Umbral Crystal for his scepter)", dict(shadow_power=12)),
    ("+13 damage (Earthenweave Leggings)", dict(spell_power=ASSUME["spell_power"] + 13)),
    ("+26 Shadow (Felcloth Pants)", dict(shadow_power=26)),
    ("+30 damage, +1% crit, -10 Spirit (Grove Subjugator's Blade)", dict(spell_power=ASSUME["spell_power"] + 30, crit=ASSUME["crit"] + 0.01, spirit=ASSUME["spirit"] + -10)),
    ("kit: oil 16 + Lesser Arcane 15 + Shadow Power 40 + food 22", dict(spell_power=ASSUME["spell_power"] + 53, shadow_power=40)),
    ("+100 spell damage (for the slope)", dict(spell_power=ASSUME["spell_power"] + 100)),
    ("Wand 56.8 dps (Torch of Austen)", dict(wand_dps=56.8)),
    ("Wand 58.4 dps (Satyr's Touch)", dict(wand_dps=58.4)),
    ("Wand 59.6 dps (Brilliant Wand, level 55)", dict(wand_dps=59.6)),
    ("+25 Spirit", dict(spirit=ASSUME["spirit"] + 25)),
    ("+25 Intellect (Elixir of Greater Intellect)", dict(intellect=ASSUME["intellect"] + 25, crit=ASSUME["crit"] + 25 / 52.4 / 100)),   # 52.4 a point at 53: MEASURED slope
    ("+1% spell crit", dict(crit=ASSUME["crit"] + 0.01)),
    ("+1% spell hit (nothing to gain: Shadow Focus covers an equal-level mob)", dict(hit=0.01)),
    ("+10 mana per 5 s", dict(mp5=ASSUME["mp5"] + 10)),
    ("+450 armor (Elixir of Greater Defense)", dict(armor=ASSUME["armor"] + 450)),
    ("Wand Specialization 2/2 (+25% wand damage)", dict(wand_spec=1.25)),
    ("Dark Inspiration 5/5 (15% Spirit)", dict(dark_insp_mult=1.15)),
    ("No Meditation (the PR 194 input)", dict(meditation=0.0)),
    ("No Twin Disciplines (the PR 194 input)", dict(twin=1.0)),
    ("Improved Mind Flay at the first pass's value (x1.25 a channel)", dict(imf=1.25, imf_ramp=1.25)),
    ("No Well Fed (lose the 5% kill XP)", dict(well_fed=1.0)),
    ("Rested (kill XP doubled)", dict(rested=2.0)),
    ("2 s less walking or looting per kill", None),
    ("Mobs with 10% less health", dict(mob_hp_mult=0.9)),
    ("Mobs one level higher (54)", dict(mob_level_delta=1)),
    ("Mobs one level lower (52)", dict(mob_level_delta=-1)),
]

if __name__ == "__main__":
    print("Shadow kill model.  Kill XP only (Well Fed +5% in, rested out unless stated).  fight = seconds from first")
    print("cast to death; cycle = seconds per kill with looting, walking and rests; mana = spent per kill; rest% =")
    print("share of time sitting to drink or eat; kills/h includes rests, no-rest = kills/h if rests took no time.")
    print("Inputs and their grades: see the docstring.  Mob health varies +-15% from pull to pull.")
    s = Sim(dict(ASSUME))
    print(f"\nLevel {ASSUME['level']}: mana pool {s.max_mana:.0f}, spell power {ASSUME['spell_power']:.0f}, "
          f"Spirit {ASSUME['spirit']:.0f}, wand {ASSUME['wand_dps'] * ASSUME['wand_spec']:.1f} dps after talent")
    print("Damage and mana per cast in Shadowform at that spell power (expected, with crit and miss):")
    for k, lab in (("MB8", "Mind Blast r8"), ("SWP7", "SW:Pain r7 (18 s)"), ("MF5", "Mind Flay r5 (3 s, improved)"),
                   ("DP5", "Devouring Plague r5 (24 s, Contagion)"), ("SWD3", "SW:Death r3"), ("HF6", "Holy Fire r6")):
        d = s.dmg(k, ASSUME["imf"] if k == "MF5" else 1.0)
        m = s.cost(k)
        ct = max(1.5, SPELLS[k][1])   # cast or channel seconds
        print(f"  {lab:38s} {d:6.0f} dmg  {m:5.0f} mana  {d / m:5.2f} dmg/mana  {d / ct:6.0f} dmg per cast-second"
              f"  {d / ct - s.wand:6.0f} over the wand")
    print(f"  {'Wand (Glowstar Rod, no Wand Spec)':38s} {s.wand:6.1f} dps with crits, free")
    print("  (no Shadow Weaving stacks in these lines; each stack on the mob adds 3%, five at most)")
    print(f"  {'PW:Shield r8':38s}  {shield_absorb(8, ASSUME['level']) + 0.1 * ASSUME['heal_power']:.1f} absorbed for 355 mana (not a Shadow "
          f"spell: full price); r9 from 54: {shield_absorb(9, 54):.0f} for 425")
    sp = ASSUME["spirit"]
    m5 = ASSUME["mp5"] / 5
    print(f"Regeneration: {(12.5 + sp / 4) / 2 + m5:.1f} mana/s outside the five-second rule and "
          f"{(12.5 + sp / 4) / 4 + m5:.1f}/s while casting (Meditation 3/3); with Spirit Tap "
          f"{(12.5 + sp / 2) / 2 + m5:.1f}/s outside AND while casting (Meditation 50% + Tap 50%); "
          f"a full 15 s Tap = {15 * ((12.5 + sp / 2) / 2 + m5):.0f} mana")
    print(f"Mob at level {s.ml}: {MOB_HP[s.ml]} health (game table, B-sim; the creature's own multiplier assumed 1), "
          f"hits him for {s.mob_dps:.0f} dps after armor and Shadowform (table dps {MOB_DPS[s.ml]:.1f}); "
          f"kill XP {kill_xp(53, 53):.0f}")

    for lab, ik in PACES:
        table(f"1. Rotations, level 53 vs level 53 mob, {lab}, no Cannibalize", ROT, inter_kill=ik)
    table("2. Dense camp, humanoid or undead corpses (Cannibalize on cooldown)", ROT, inter_kill=12.0, cannibalize=True)
    table("2b. Dense camp, mobs hit 60% harder, no Cannibalize", ROT, inter_kill=12.0, mob_dmg_mult=1.6)
    table("2c. Dense camp, mobs hit 60% harder, Cannibalize", ROT, inter_kill=12.0, mob_dmg_mult=1.6, cannibalize=True)
    table("2d. Dense camp, Spirit regeneration half of the guide formula, no Cannibalize", ROT, inter_kill=12.0,
          regen_mult=0.5)
    table("2e. Dense camp, Spirit regeneration half of the guide formula, Cannibalize", ROT, inter_kill=12.0,
          regen_mult=0.5, cannibalize=True)
    table("3. Multi-mob pulls, his pace (30 s per mob between pulls)", MULTI)
    table("3b. Multi-mob pulls, dense camp", MULTI, inter_kill=12.0)
    table("3c. Multi-mob pulls, dense camp, mobs hit 60% harder, Cannibalize", MULTI, inter_kill=12.0,
          mob_dmg_mult=1.6, cannibalize=True)

    print("\n### 4. Best rotation by mob level (he is 53), with SW:Death as the killing blow")
    print(f"{'mob':>4s} {'XP/kill':>8s}  {'his pace: best':44s} {'XP/h':>6s} {'kills/h':>8s}  {'dense camp: best':44s} "
          f"{'XP/h':>6s} {'kills/h':>8s}")
    for d in (-3, -2, -1, 0, 1, 2):
        row = f"{53 + d:4d} {kill_xp(53, 53 + d) * 1.05:8.0f}"
        for lab, ik in PACES:
            b = best(mob_level_delta=d, inter_kill=ik, swd=True)
            row += f"  {b[0][:44]:44s} {b[1]['xph']:6.0f} {b[1]['kph']:8.1f}"
        print(row)

    print("\n### 5. By his level (mob at his level; ranks as trained: Shield r9 at 54, SW:Death r4 at 56, Mind Blast r9")
    print("    and SW:Pain r8 at 58), same gear, SW:Death finisher on")
    for lv in (53, 54, 55, 56, 57, 58, 59):
        kw = dict(level=lv, shield_rank=9 if lv >= 54 else 8, mb="MB9" if lv >= 58 else "MB8",
                  swp="SWP8" if lv >= 58 else "SWP7", swd_rank="SWD4" if lv >= 56 else "SWD3",
                  base_mana=958 + 19.7 * (lv - 53),      # MEASURED 958 at 53; reaches the simulator's 1,096 at 60
                  max_health=3390 + 60 * (lv - 53))      # MEASURED 3,390 at 53; 60 a level is an estimate
        row = f"  {lv}:"
        for lab, ik in PACES:
            b = best(inter_kill=ik, swd=True, **kw)
            row += f"  {b[0][:44]:44s} {b[1]['xph']:6.0f} XP/h {b[1]['kph']:5.1f} kills/h"
            if lv >= 58:
                old = run(ROT[b[0]], swd=True, inter_kill=ik, **dict(kw, mb="MB8", swp="SWP7"))
                row += f" (old ranks {old['xph']:.0f})"
            if lv >= 56:
                old = run(ROT[b[0]], swd=True, inter_kill=ik, **dict(kw, swd_rank="SWD3"))
                row += f" (SW:Death r3 {old['xph']:.0f})"
        print(row)

    print("\n### 6. What each thing is worth (level 53, mob 53; the base rotation is held fixed)")
    for lab, ik in PACES:
        name, base = best(inter_kill=ik)
        print(f"\n  {lab}. Base: {name.strip()}: {base['xph']:.0f} XP/h, {base['kph']:.1f} kills/h, "
              f"cycle {base['cycle']:.1f} s, rest {100 * base['rest']:.1f}%")
        for tl, over in TESTS:
            o = dict(inter_kill=ik - 2.0) if over is None else dict(over, inter_kill=ik)
            r = run(ROT[name], **o)
            d = r["xph"] - base["xph"]
            print(f"    {tl:60s} {d:+7.0f} XP/h ({100 * d / base['xph']:+5.1f}%)  rest {100 * r['rest']:.0f}%")
        r = run(ROT[name], swd=True, inter_kill=ik)
        d = r["xph"] - base["xph"]
        print(f"    {'SW:Death r3 as the killing blow':60s} {d:+7.0f} XP/h ({100 * d / base['xph']:+5.1f}%)"
              f"  backlashes {r['backlash']}")
        r = run(ROT["f1  Shield, MB, SW:Death, SWP, DP, Flay/MB"], swd=True, inter_kill=ik)
        d = r["xph"] - base["xph"]
        print(f"    {'SW:Death in the opener as well (f1; 990 health each pull)':60s} {d:+7.0f} XP/h "
              f"({100 * d / base['xph']:+5.1f}%)  rest {100 * r['rest']:.0f}%  deaths {r['deaths']}")

    print("\n### 7. Does the answer hold if an assumed input is wrong? (best rotation and XP/h; SW:Death finisher off)")
    for lab, over in (("base", {}), ("spell power 187 (gear only, outside forest zones)", dict(spell_power=187)),
                      ("spell power 283, crit 16% (the sheet as read, world buffs on)", dict(spell_power=283, crit=0.16)),
                      ("spell power 325, crit 16% (the PR 194 input)", dict(spell_power=325, crit=0.16)),
                      ("crit 16% alone (all of the sheet's crit his own)", dict(crit=0.16)),
                      ("the PR 194 talents (Wand Spec 2/2, no Meditation, no Twin, DI 15%)",
                       dict(wand_spec=1.25, meditation=0.0, twin=1.0, dark_insp_mult=1.15)),
                      ("Spirit 180", dict(spirit=180)), ("Spirit 260", dict(spirit=260)),
                      ("Spirit regeneration half the formula", dict(regen_mult=0.5)),
                      ("mob health +20%", dict(mob_hp_mult=1.2)), ("mob health -20%", dict(mob_hp_mult=0.8)),
                      ("mobs hit 60% harder", dict(mob_dmg_mult=1.6)),
                      ("no pushback penalty", dict(pushback_mf=1.0, pushback_mb=0.0)),
                      ("pushback of the first pass (Flay 0.67, Blast +1.0 s)", dict(pushback_mf=0.67, pushback_mb=1.0)),
                      ("every unshielded Flay loses its third tick (0.56)", dict(pushback_mf=0.563, pushback_mb=0.67)),
                      ("Darkness and Shadow Weaving absent", dict(darkness=1.0, weaving=0.0)),
                      ("mana pool 3,500", dict(base_mana=200.0)),
                      ("mana pool 4,400 (the first pass)", dict(base_mana=1100.0)),
                      ("mob health and damage of the first pass (-7%, -7%)", dict(mob_hp_mult=0.9316, mob_dmg_mult=0.928)),
                      ("Improved Mind Flay x1.25 a channel (the first pass)", dict(imf=1.25, imf_ramp=1.25)),
                      ("Shadow Weaving at the old flat 6% in effect (2 stacks' worth)", dict(weaving=0.012)),
                      ):
        row = f"  {lab:58s}"
        for pl, ik in PACES:
            b = best(inter_kill=ik, **over)
            row += f" {b[0][:40]:40s} {b[1]['xph']:6.0f} rest {100 * b[1]['rest']:2.0f}% |"
        print(row)

    print("\n### 9. Stat weights for questing (XP/h gained per point, and as spell damage equivalents)")
    print("    base rotation held fixed; mob level = his level + delta; finite differences of +50 spell damage, +50")
    print("    Spirit, +50 Intellect (pool, and crit at 52.4 a point), +20 mp5, +2% crit, +2% hit")
    for lv, delta, ik in ((53, 0, 30.0), (53, 0, 12.0), (53, 2, 30.0), (53, 2, 12.0), (56, 0, 30.0), (56, 0, 12.0),
                          (59, 0, 30.0), (59, 0, 12.0), (59, 2, 12.0)):
        kw = dict(level=lv, mob_level_delta=delta, inter_kill=ik, shield_rank=9 if lv >= 54 else 8,
                  mb="MB9" if lv >= 58 else "MB8", swp="SWP8" if lv >= 58 else "SWP7",
                  swd_rank="SWD4" if lv >= 56 else "SWD3", base_mana=958 + 19.7 * (lv - 53),
                  max_health=3390 + 60 * (lv - 53))
        name, base = best(**kw)
        def gain(**over):
            return run(ROT[name], **dict(kw, **over))["xph"] - base["xph"]
        sp = gain(spell_power=ASSUME["spell_power"] + 50) / 50
        spi = gain(spirit=ASSUME["spirit"] + 50) / 50
        inte = gain(intellect=ASSUME["intellect"] + 50, crit=ASSUME["crit"] + 50 / 52.4 / 100) / 50
        mp5 = gain(mp5=ASSUME["mp5"] + 20) / 20
        crit = gain(crit=ASSUME["crit"] + 0.02) / 2
        hit = gain(hit=0.02) / 2
        f = (lambda v: v / sp) if sp > 0 else (lambda v: float("nan"))
        print(f"  level {lv}, mob +{delta}, {ik:.0f} s between kills ({name.split()[0]}, {base['xph']:.0f} XP/h, rest "
              f"{100 * base['rest']:.0f}%): spell damage {sp:5.1f} XP/h a point = 1; Spirit {f(spi):5.2f}; "
              f"Intellect {f(inte):5.2f}; mp5 {f(mp5):5.2f}; 1% crit {f(crit):5.1f}; 1% hit {f(hit):5.1f}")

    print("\n### 8. Check against his own log")
    for ik in (12.0, 20.0, 30.0, 40.0):
        r = run(ROT["a1  Shield, MB, SWP, 1 Flay, wand"], level=52, inter_kill=ik)
        r2 = run(ROT["a0  Shield, MB, SWP, wand"], level=52, inter_kill=ik)
        print(f"  Level 52, {ik:.0f} s between kills: a1 {r['cycle']:.1f} s per kill, a0 {r2['cycle']:.1f} s per kill")
    print("  His loot log at 52 (Azshara, Hinterlands, Searing Gorge): median 53.5 s, mean 71 s between loots (102 gaps")
    print("  under 4 minutes). 30 s between kills reproduces the median with a one-Flay rotation.")
