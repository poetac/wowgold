"""`wowgold bis`: best gear for any class, spec and level 1-60 from every source, answered from our own files.

The library (library/gear/, built by research/gear-library/scripts/) holds:
- items.json.gz: every wearable item in WoW Forever (11,504 with whites): stats, random suffixes, set, effects, the
  profession or reputation it needs, and every known source (boss and zone with a measured drop rate where players'
  recordings have one, quest with its level and whether the item is a choice, vendor with its price by standing,
  recipe, reputation, PvP rank), plus the live game's own tooltip where players' clients read one;
- bis/<spec>.json.gz: for 25 builds and every level, each slot's best pieces from every source (top 15, top 40 at
  60), the best three from each kind of source, pieces that need a profession to wear, and a whole loadout per side
  (Horde, Alliance) with set bonuses counted where they are plain stats;
- weights.json: the stat worths behind the scores (the level-built Forever simulator, Dec 26, 2026);
- suffixes.json, sets.json: random suffix stats per 10,000 points, set pieces and bonuses.

It reads only; nothing is fetched. Scores are in points of the build's reference stat (spell damage, healing or
attack power), so a score of 60 is worth about 60 healing to a Holy priest at that level. `how` says where a score
comes from: sim (the piece simulated on its own), fx+sim (its effect simulated), est (weights calibrated on the
simulated weapons of the same slot), use-avg (an on-use stat buff averaged over its cooldown), '' (weights only),
fx (an effect the score leaves out), vs (a bonus against one creature type, left out).
"""

from __future__ import annotations

import gzip
import json
from functools import lru_cache
from pathlib import Path
from typing import Any

LIB = Path(__file__).resolve().parents[2] / "library" / "gear"
SLOT_ORDER = ["Head", "Neck", "Shoulder", "Back", "Chest", "Wrist", "Hands", "Waist", "Legs", "Feet", "Finger",
              "Trinket", "Two-hand", "Main hand", "Off hand", "Held off-hand", "Shield", "Ranged", "Relic"]
SHORT = {"HealingPower": "healing", "SpellDamage": "spell dmg", "ArcaneDamage": "arcane dmg", "FireDamage": "fire dmg",
         "FrostDamage": "frost dmg", "HolyDamage": "holy dmg", "NatureDamage": "nature dmg", "ShadowDamage": "shadow dmg",
         "AttackPower": "AP", "RangedAttackPower": "RAP", "FeralAttackPower": "feral AP", "HitRating": "hit",
         "CritRating": "crit", "HasteRating": "haste", "ExpertiseRating": "expertise", "DefenseRating": "defense",
         "DodgeRating": "dodge", "ParryRating": "parry", "BlockRating": "block", "BlockValue": "block value",
         "SpellPiercing": "spell pen", "ArmorPenetration": "armor pen", "MP5": "mp5", "HP5": "hp5",
         "Strength": "Str", "Agility": "Agi", "Stamina": "Sta", "Intellect": "Int", "Spirit": "Spi"}
SIDES = ("Horde", "Alliance")


@lru_cache(None)
def items() -> dict[int, dict]:
    return {r["id"]: r for r in json.load(gzip.open(LIB / "items.json.gz"))["items"]}


@lru_cache(None)
def meta() -> dict:
    return json.load(gzip.open(LIB / "items.json.gz"))["meta"]


@lru_cache(None)
def suffixes() -> dict[str, dict]:
    return json.loads((LIB / "suffixes.json").read_text(encoding="utf-8"))


@lru_cache(None)
def sets() -> dict[str, dict]:
    return json.loads((LIB / "sets.json").read_text(encoding="utf-8"))


def specs() -> list[str]:
    return sorted(p.name[:-8] for p in (LIB / "bis").glob("*.json.gz"))


@lru_cache(None)
def spec_data(spec: str) -> dict:
    return json.load(gzip.open(LIB / "bis" / f"{spec}.json.gz"))


def find_spec(cls: str, spec: str | None = None) -> str:
    """'priest', 'holy' -> priest_holy; also 'priest_holy', 'holy priest', 'shadow'."""
    words = [w.lower() for w in (cls + " " + (spec or "")).replace("_", " ").split()]
    hits = [s for s in specs() if all(any(w in part for part in s.split("_")) for w in words)]
    if len(hits) == 1:
        return hits[0]
    raise ValueError(f"no single build matches {' '.join(words)!r}: " + (", ".join(hits) if hits else ", ".join(specs())))


def piece(key: str) -> tuple[dict, str]:
    """'id:suffix' -> (item, its name with the suffix), the item's stats made for that suffix."""
    iid, sfx = (int(x) for x in key.split(":"))
    r = dict(items()[iid])
    if sfx:
        f = suffixes().get(str(sfx)) or {}
        st = dict(r["stats"])
        for k, v in (f.get("per10000") or {}).items():
            st[k] = st.get(k, 0) + int(v * r.get("rpp", 0) / 10000 + 0.5)
        r["stats"] = st
        return r, f"{r['name']} {f.get('name', '')}".strip()
    return r, r["name"]


def stat_text(r: dict) -> str:
    o = []
    if r.get("dps"):
        o.append(f"{r['dps']:.1f} dps {r.get('speed') or 0:.1f}")
    s = r["stats"]
    for k, v in s.items():
        if k in ("Armor", "BonusArmor", "ArmorNoMods") or k.endswith("Resistance"):
            continue
        if k == "RangedAttackPower" and s.get("AttackPower") == v:
            continue
        o.append(f"+{v} {SHORT.get(k, k)}")
    for e in r.get("effects") or []:
        if e.get("text"):
            o.append(f"{e['on']}: {e['text'][:90]}")
    return ", ".join(o)


def money(c: int) -> str:
    g, s = divmod(int(c), 10000)
    s, cu = divmod(s, 100)
    return " ".join(x for x in (f"{g}g" if g else "", f"{s}s" if s else "", f"{cu}c" if cu and not g else "") if x) or "0c"


def source_text(r: dict, side: str | None = None, limit: int = 3) -> str:
    o = []
    for s in r.get("sources") or []:
        if side and s.get("side") not in (None, side):
            continue
        k = s["kind"]
        if k in ("dungeon", "raid", "drop", "world drop"):
            who = s.get("npc") or s.get("from") or ""
            t = f"{k}: {who}" + (f", {s['zone']}" if s.get("zone") else "")
            if "chance" in s:
                n = s.get("measured_kills") or s.get("measured_windows") or 0
                c = 100 * s["chance"]
                t += (f" ({c:.0f}%" if c >= 10 else f" ({c:.1f}%") \
                    + f" over {n} {'kills' if s.get('measured_kills') else 'loots'}" + (", rough" if n < ROUGH_N else "") + ")"
        elif k == "quest":
            t = f"quest: {s.get('quest')}" + (f" (level {s['quest_level']}" if s.get("quest_level") else " (") \
                + (f", {s['reward']}" if s.get("reward") else "") + ")"
            t = t.replace(" ()", "")
        elif k == "vendor":
            t = f"vendor: {s.get('npc')}" + (f", {s['zone']}" if s.get("zone") else "")
            if s.get("copper_by_standing"):
                t += " " + ", ".join(f"{money(c)} at {st}" for st, c in list(s["copper_by_standing"].items())[:2]
                                     if not str(st).isdigit())
            if s.get("costs_items"):
                t += " for " + ", ".join(f"{a} {n}" for n, a in s["costs_items"] if n)
        elif k == "crafted":
            t = f"crafted: {s.get('profession')}" + (f" {s['skill']}" if s.get("skill") else "")
            how = []
            if s.get("trainer"):
                how.append("trainer")
            if s.get("recipe_source"):
                how.append(f"{s['recipe_source']} recipe" + (f", {s['recipe_where']}" if s.get("recipe_where") else "")
                           + (f", needs {s['recipe_requires']}" if s.get("recipe_requires") else ""))
            elif s.get("recipes"):
                f = [x for r in s["recipes"] for x in r.get("found", [])]
                how.append(s["recipes"][0]["recipe"] + (": " + ", ".join(
                    f"{x.get('npc') or x.get('where')}" + (f" {100 * x['chance']:.1f}% of {x['measured_windows']} loots" if x.get("chance") is not None and x["kind"] != "vendor" else "")
                    for x in f[:2]) if f else ", source not recorded"))
            if how:
                t += " (" + "; ".join(how) + ")"
        elif k == "reputation":
            t = f"reputation: {s.get('faction')} {s.get('standing')}"
        elif k == "pvp":
            t = "PvP rank reward" if s.get("rank_gear") else "PvP reward"
        else:
            t = k
        if t not in o:
            o.append(t)
    if r.get("bind") in ("BoE", "BoU"):
        o.append("auction house (binds when equipped)")
    more = len(o) - limit
    return "; ".join(o[:limit]) + (f"; +{more} more" if more > 0 else "") if o else "no source known"


ROUGH_N = 30          # a drop chance measured over fewer kills or loot windows than this is shown as rough
RARE = 0.05           # drops below this chance are flagged
DROPS = ("dungeon", "raid", "drop", "world drop")
# battleground quartermasters (Warsong Gulch, Arathi Basin, Alterac Valley) and their reputations
BG_VENDORS = {"Kelm Hargunth", "Illiyana Moonblaze", "Samuel Hawke", "Rutherford Twing", "Grunnda Wolfheart",
              "Gaelden Hammersmith", "Jekyll Flandring", "Thanthaldis Snowgleam", "Smith Regzar", "Primalist Thurloga",
              "Quartermaster Jaffrey Noreliqe", "Quartermaster Maclure", "Brogus Thunderbrew", "Sergeant Major Clate",
              "Lieutenant Haggerdin", "Lieutenant Stouthandle"}
BG_REPS = {"The League of Arathor", "The Defilers", "Stormpike Guard", "Frostwolf Clan", "Silverwing Sentinels",
           "Warsong Outriders"}
T05_NPCS = {"Mokvar", "Deliana"}   # the Tier 0.5 upgrade quests: listed as their vendor in the data, with no price


def flags(r: dict, spec: str | None = None, side: str | None = None) -> list[str]:
    """What to know before chasing a piece: an effect the score leaves out, a rare or unmeasured drop, a battleground
    vendor, a recipe nobody has found, a price not recorded."""
    o = []
    if spec:
        un = (spec_data(spec).get("unscored") or {}).get(str(r["id"]))
        if un:
            o.append("effect not scored: " + "; ".join(t[:80] for t in un))
    src = [s for s in r.get("sources") or [] if not side or s.get("side") in (None, side)]
    kinds = {s["kind"] for s in src}
    if src and kinds <= set(DROPS) and r.get("bind") not in ("BoE", "BoU"):
        ch = [n["chance"] for n in r.get("notes") or [] if n.get("chance") is not None] \
            or [s["chance"] for s in src if s.get("chance") is not None]   # a checked rate (notes.json) wins
        if not ch:
            o.append("drop rate not measured")
        elif max(ch) < RARE:
            o.append(f"rare drop ({100 * max(ch):.1f}%)")
    if any(s["kind"] == "vendor" and s.get("npc") in BG_VENDORS for s in src) or (r.get("needs_rep") or [None])[0] in BG_REPS:
        o.append("battleground reputation (no battlegrounds in Hardcore)")
    if any(s["kind"] == "vendor" and s.get("npc") in T05_NPCS for s in src):
        o.append("Tier 0.5 upgrade quest chain, not a plain purchase (about 496g by our endgame notes)")
    elif kinds == {"vendor"} and not any(s.get("copper_by_standing") or s.get("costs_items") for s in src):
        o.append("vendor price not recorded")
    cr = [s for s in src if s["kind"] == "crafted"]
    if cr and kinds == {"crafted"} and not any(
            s.get("trainer") or (s.get("recipe_source") not in (None, "unknown"))
            or any(x.get("found") for x in s.get("recipes") or []) for s in cr):
        o.append("recipe source not recorded: check it can be learned before counting on it")
    return o


def available(r: dict, side: str | None) -> bool:
    if not side:
        return True
    if r.get("faction") and r["faction"] != side:
        return False
    src = r.get("sources") or []
    return not src or r.get("bind") in ("BoE", "BoU") or any(s.get("side") in (None, side) for s in src)


def needs(r: dict) -> str:
    o = []
    if r.get("needs_skill"):
        o.append(f"needs {r['needs_skill'][0]} {r['needs_skill'][1]}")
    if r.get("needs_rep"):
        o.append(f"needs {r['needs_rep'][0]} {r['needs_rep'][1]}")
    if r.get("classes"):
        o.append("only " + ", ".join(r["classes"]))
    if r.get("set"):
        o.append(f"set: {r['set']}")
    if r.get("unique"):
        o.append("unique")
    for n in r.get("notes") or []:
        o.append(f"note: {n['note']} ({n['source']})")
    return ", ".join(o)


def _level(d: dict, level: int) -> dict:
    lv = d["levels"].get(str(level))
    if lv is None:
        raise ValueError(f"{d['label']} is ranked from level {d['start']} to 60")
    return lv


def loadout(spec: str, level: int, side: str = "Horde") -> dict[str, Any]:
    d = spec_data(spec)
    lo = _level(d, level)["_loadout"][side]
    rows = []
    for slot in SLOT_ORDER:
        for key, score, how in lo["pick"].get(slot, []):
            r, name = piece(key)
            rows.append(dict(slot=slot, key=key, name=name, score=score, how=how, stats=stat_text(r),
                             source=source_text(r, side), needs=needs(r), flags=flags(r, spec, side)))
    return dict(spec=spec, label=d["label"], level=level, side=side, ref=d["ref"], rows=rows, total=lo["total"],
                sets=lo["sets"], active_sets=lo.get("active_sets", lo["sets"]))


KINDS = ("auction house", "crafted", "quest", "vendor", "reputation", "dungeon", "world drop", "drop", "raid", "pvp")


def slot_list(spec: str, level: int, slot: str, side: str | None = "Horde", kinds: list[str] | None = None,
              top: int = 10) -> list[dict]:
    d = spec_data(spec)
    lv = _level(d, level)
    lab = next((s for s in lv if s.lower() == slot.lower()), None)
    if lab is None:
        raise ValueError(f"no slot {slot!r} at this level; slots: {', '.join(s for s in lv if not s.startswith('_'))}")
    v = lv[lab]
    if kinds:
        seen: dict[str, list] = {}
        for k in kinds:
            for x in v["by_source"].get(k, []):
                seen.setdefault(x[0], x)
        cand = sorted(seen.values(), key=lambda x: -x[1])
    else:
        cand = v["top"] + [x + ["needs a profession"] for x in v.get("skill", [])]
        cand = sorted(cand, key=lambda x: -x[1])
    out = []
    for x in cand:
        r, name = piece(x[0])
        if not available(r, side):
            continue
        out.append(dict(key=x[0], name=name, score=x[1], how=x[2], stats=stat_text(r), source=source_text(r, side),
                        needs=needs(r), req=r.get("req"), q=r.get("q"), flags=flags(r, spec, side)))
        if len(out) >= top:
            break
    return out


def find_items(text: str) -> list[dict]:
    t = text.strip().lower()
    if t.isdigit():
        r = items().get(int(t))
        return [r] if r else []
    return [r for r in items().values() if t in r["name"].lower()][:20]
