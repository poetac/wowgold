"""What to gather and craft today, for the owner's own professions.

The owner is low on gold and gathers (herbalism, skinning, fishing) more than he trades, so the fastest edge is
knowing which of the things he can farm are worth the most right now, which to hold for an event, and whether a fish
is worth more cooked than raw. Everything here is advice for a human with a few minutes; nothing is automated.

Inputs: the market view (prices, quantities, tags, trends), forecast summaries, item metadata and recipes.
Professions come from the addon sync when it has run, else from settings `owner.professions`. Skill ranks and
character levels ("reach") come from the sync, else settings `owner.reach`; with a known reach, things the owner
can't gather or craft yet are left out, and without one every row says what it needs.

config/gathering.yaml is the map: Forever's scarce bonus drops (a node or a skin can also drop Frilled Lichen,
Pristine Hide...), farming loops by zone with a Horde base, fishing spots, and trainer ranks. Node and skin values
include the expected scarce bonus at today's price; yields there are estimates and every surface says "about".
"""

from __future__ import annotations

import math
import re
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd

from .config import load_yaml
from .money import fmt

GATHERING = ("Herbalism", "Skinning", "Fishing", "Mining")
CRAFTING = ("Cooking", "Tailoring", "Alchemy", "Leatherworking", "Blacksmithing", "Engineering", "Enchanting", "First Aid")
HERB, LEATHER, METAL, MEAT = 9, 6, 7, 8
FISH_WORDS = re.compile(
    r"^(Raw |Oily Blackmouth|Firefin Snapper|Stonescale Eel|Lightning Eel|Deviate Fish|Darkclaw Lobster|Winter Squid|"
    r"Spotted Yellowtail|Rockscale Cod|Big-mouth Clam|Thick-shelled Clam|Small Barnacled Clam|Torn Barnacled Clam|"
    r"Plated Armorfish|Large Raw Mightfish|Nightfin Snapper|Sunscale Salmon)|(Snapper|Eel|Mightfish|Lobster|Squid|Salmon|"
    r"Catfish|Smallfish|Mackerel|Grouper|Trout|Bass|Sagefish|Clam|Armorfish|Yellowtail|Cod)$")


# ---- what the owner can reach. Classic 1.12 numbers: Forever may move a few; the synced skill rank decides.
HERB_SKILL = {
    765: 1, 2447: 1, 2449: 15, 785: 50, 2452: 50, 2450: 70, 3820: 85, 2453: 100, 3355: 115, 3369: 120, 3356: 125,
    3357: 150, 3818: 160, 3821: 170, 3358: 185, 3819: 195, 4625: 205, 8831: 210, 8836: 220, 8838: 230, 8839: 235,
    8845: 245, 8846: 250, 13464: 260, 13463: 270, 13465: 280, 13466: 285, 13467: 290, 13468: 300,
}
# how far above your level a zone can be and still be worth farming (fishing is mostly from the shore)
LEVEL_MARGIN = {"Herbalism": 5, "Mining": 5, "Skinning": 3, "Fishing": 8, "Cloth": 3}


def gather_need(prof: str, item: int, m: dict) -> tuple[int | None, int | None]:
    """(skill needed, zone level) to gather an item; None where unknown. The item level of a raw material follows the
    level of the zone or mob it comes from; level-1 items (special drops) say nothing about the zone."""
    lvl = m.get("level")
    lvl = int(lvl) if isinstance(lvl, (int, float)) and not pd.isna(lvl) and lvl > 1 else None
    if prof == "Herbalism":
        skill = HERB_SKILL.get(item) or (min(300, 5 * lvl) if lvl else None)
    elif prof == "Mining":
        skill = min(300, 5 * lvl) if lvl else None
    elif prof == "Skinning":  # a mob of level L needs skill 1 up to L10, (L-10)*10 up to L20, then 5*L
        skill = None if not lvl else 1 if lvl <= 10 else (lvl - 10) * 10 if lvl <= 20 else min(315, 5 * lvl)
    elif prof == "Fishing":  # lures add 25-100 skill, so a zone needs less than its fish's level suggests
        skill = None if not lvl else max(1, 5 * lvl - 75)
    else:  # cloth: anyone who can kill the mob
        skill = None
    return skill, lvl


def owner_reach(settings, inv: dict | None) -> dict[str, dict]:
    """{profession: {'skill', 'level', 'char', 'source'}}: the best synced rank per profession and that character's
    level, else settings `owner.reach`. 'Cloth' is the highest character level (anyone loots cloth)."""
    out: dict[str, dict] = {}
    top_level, top_char = None, None
    for key, ch in ((inv or {}).get("chars") or {}).items():
        lvl = ch.get("level")
        if isinstance(lvl, (int, float)) and (top_level is None or lvl > top_level):
            top_level, top_char = int(lvl), ch.get("name") or key
        profs = ch.get("professions") or []
        if isinstance(profs, dict):
            profs = list(profs.values())
        for p in profs:
            if not isinstance(p, dict) or not p.get("name"):
                continue
            rank = p.get("rank")
            cur = out.get(p["name"])
            if cur is None or (rank or 0) > (cur.get("skill") or 0):
                out[p["name"]] = {"skill": int(rank) if isinstance(rank, (int, float)) else None,
                                  "level": int(lvl) if isinstance(lvl, (int, float)) else None,
                                  "char": ch.get("name") or key, "source": "synced"}
    if top_level is not None:
        out["Cloth"] = {"skill": None, "level": top_level, "char": top_char, "source": "synced"}
    for name, r in (settings.get("owner.reach", {}) or {}).items():
        if name not in out and isinstance(r, dict) and (r.get("skill") is not None or r.get("level") is not None):
            out[name] = {"skill": r.get("skill"), "level": r.get("level"), "char": None, "source": "settings"}
    return out


def reachable(prof: str, skill_need: int | None, zone: int | None, reach: dict | None) -> bool | None:
    """True/False when the owner's reach for that profession is known, None when it isn't."""
    if not reach:
        return None
    skill, level = reach.get("skill"), reach.get("level")
    if skill is None and level is None:
        return None
    if skill is not None and skill_need is not None and skill < skill_need:
        return False
    if level is not None and zone is not None and zone > level + LEVEL_MARGIN.get(prof, 5):
        return False
    return True


def needs_text(prof: str, skill_need: int | None, zone: int | None) -> str:
    bits = []
    if skill_need and skill_need > 1 and prof != "Cloth":
        bits.append(f"{prof} {skill_need}")
    if zone:
        bits.append(f"level {zone} zones")
    return ", ".join(bits)


def leaving(settings) -> set[str]:
    """Professions he is dropping (settings `owner.leaving`): no farm list, rank prompt or sell-or-hold line."""
    try:
        return {str(x) for x in (settings.get("owner.leaving", []) or [])}
    except (AttributeError, TypeError):
        return set()


def holding(settings, level) -> set[str]:
    """Professions the plan holds until a level (settings capital.goals.professions_wait) while he is under it: no
    rank prompt for them (Dec 25: "Train Artisan Enchanting" at 53, which the gold plan leaves for 60)."""
    try:
        w = settings.get("capital.goals.professions_wait", {}) or {}
        return {str(x) for x in (w.get("names") or [])} if (level or 0) < int(w.get("until_level") or 0) else set()
    except (AttributeError, TypeError, ValueError):
        return set()


def owner_professions(settings, synced: set[str]) -> dict[str, list[str]]:
    """{'gather': [...], 'craft': [...], 'source': 'synced'|'settings'}

    A profession in settings `owner.leaving` is left out even while a character still has it in the sync: one he has
    said he is dropping (Dec 25: the alt's Skinning 75 gave the plan leather to farm and a rank to train, two days
    after the main dropped Skinning)."""
    if synced:
        names, source = set(synced), "synced"
    else:
        p = settings.get("owner.professions", {}) or {}
        names, source = set((p.get("main") or []) + (p.get("alt") or [])), "settings"
    names -= leaving(settings)
    return {"gather": [g for g in GATHERING if g in names], "craft": [c for c in CRAFTING if c in names], "source": source}


def _is_fish(name: str, m: dict) -> bool:
    if (m.get("class_id") == 0) or not name:  # cooked food is a consumable; raw fish is a trade good
        return False
    return bool(FISH_WORDS.search(name))


CLOTH = 5
NOT_RAW = ("Cured ", "Refined ", "Enchanted ", "Bolt of ", "Recipe: ", "Pattern: ", "Plans: ", "Formula: ", "Schematic: ")
# leather-subclass items that drop from mobs (or come from raids) instead of being skinned
NOT_SKINNED = re.compile(r"Feather|Murloc Scale|Deviate Scale|Whelp Scale|Salt|Silithid|Chitin|Onyxia|Dreamscale|Primal|"
                         r"Chromatic|Brilliant")
JUNK = 15  # item class "Miscellaneous": junk fish and bloated containers are worth what a vendor pays


def _gather_profession(item: int, name: str, m: dict, tags: set[str]) -> str | None:
    """Which gathering profession produces this raw item (cloth: everyone loots it)."""
    cls, sub = m.get("class_id"), m.get("subclass_id")
    if name.startswith(NOT_RAW):
        return None
    if _is_fish(name, m):
        return "Fishing"
    if cls not in (7, None):  # trade goods only; recipes reuse subclass numbers for professions
        return None
    if sub == HERB or (cls is None and "farm_herb" in tags):
        return "Herbalism"
    if sub == LEATHER or (cls is None and "farm_leather" in tags):
        return None if NOT_SKINNED.search(name) else "Skinning"
    if sub == CLOTH:
        return "Cloth"
    if sub == METAL and name.endswith(("Ore", "Stone")) and "Bar" not in name:
        return "Mining"
    return None


def _advice(r: pd.Series, f: pd.Series | None, events: dict[str, str], cut: float, saving: bool = False,
            now: datetime | None = None) -> tuple[str, str, dict]:
    """(code, sentence, details): sell now, hold for an event (details: event, gain, when), or sell as you go.

    Hold only when an event drives the forecast (a trend is named a trend, never an event), and while you're saving
    for riding only when it's near (14 days) and big (+25%): gold now beats a few percent later."""
    mkt = float(r.get("mkt") or 0)
    chg7 = r.get("chg_7d")
    chg7 = None if chg7 is None or pd.isna(chg7) else float(chg7)
    if f is not None and f.get("best_median") and mkt > 0:
        lvl = f.get("level")       # the forecast's medians are moves from its own level, not from today's price
        lvl = float(lvl) if lvl is not None and not pd.isna(lvl) and float(lvl) > 0 else mkt
        gain = float(f["best_median"]) / lvl - 1
        label = str(f.get("best_label") or "")
        event_part = float(f.get("best_event_part") or 0) if not pd.isna(f.get("best_event_part")) else 0.0
        drift_part = float(f.get("best_drift_part") or 0) if not pd.isna(f.get("best_drift_part")) else 0.0
        driven = event_part > 0 and event_part >= 0.6 * (event_part + max(drift_part, 0))
        days = None
        if f.get("best_target"):
            try:
                days = (pd.Timestamp(f["best_target"]) - pd.Timestamp(now or datetime.now(timezone.utc))).total_seconds() / 86400
            except (ValueError, TypeError):
                days = None
        need_gain, max_days = (0.25, 14) if saving else (0.15, 90)
        if gain >= need_gain and not label.startswith("+") and driven and (days is None or days <= max_days):
            mm = re.match(r"^(.*?)([+-]\d+d)$", label)
            ev = mm.group(1) if mm else label
            when = pd.Timestamp(f["best_target"]).strftime("%b %d").replace(" 0", " ").replace(" ", "\u00a0") if f.get("best_target") else ""
            return "hold", f"Hold for {events.get(ev, ev)}: forecast {gain:+.0%} around {when}.", {
                "event": events.get(ev, ev), "gain": round(gain, 3), "when": when}
        if gain >= 0.10 and not driven and saving:
            weekly = drift_part / max((days or 7) / 7, 1) if drift_part else None
            trend = f" (prices may drift up about {math.expm1(weekly):.0%} a week)" if weekly and weekly > 0 else ""
            return "steady", f"Sell as you go: you're saving for riding{trend}; not worth waiting.", {}
    if chg7 is not None and chg7 <= -0.2:
        return "sell", f"Falling ({chg7:+.0%} in a week): sell what you have.", {}
    if chg7 is not None and chg7 >= 0.2:
        return "rising", f"Rising ({chg7:+.0%} in a week): worth farming now; sell into the climb.", {}
    return "steady", "Steady: sell as you go." if not saving else "Sell as you go: you're saving for riding.", {}


# ------------------------------------------------------------------------------------- the map (gathering.yaml)
def load_gathering(path: Path | str | None) -> dict:
    return (load_yaml(path, {}) or {}) if path else {}


def _ids_by_name(view: pd.DataFrame | None, meta: dict[int, dict]) -> dict[str, int]:
    out: dict[str, int] = {}
    for i, m in (meta or {}).items():
        n = (m or {}).get("name")
        if n and n.lower() not in out:
            out[n.lower()] = int(i)
    if view is not None and not view.empty and "name" in view:
        for i, n in view["name"].items():
            if isinstance(n, str) and n.lower() not in out:
                out[n.lower()] = int(i)
    return out


SPIKE_CAP = 1.5   # what you pick sells over days: price it at no more than 1.5x its 7-day median


def _price(r: pd.Series) -> float | None:
    """What a unit he gathers is likely to fetch when he gets to the auction house: the lower of the lowest listing
    now and the usual lowest listing of the last day (`min_med_24h`, analytics.market_view). He sells by matching the
    lowest listing at some later hour, so that hour's low is what a price has to predict. Measured on Nov 28 against
    the lows of the hours that followed (the swarm's second red team, Nov 30): on house 114 the latest market value,
    which this module used, stood 25% or more above them for 40% of the goods he gathers; the latest low for 30%;
    this price for 16%, with the median error down from 20% to 13%. The same order on the four other houses checked.
    None without a day of hourly lows (scan days only): the caller keeps the market value and its caps."""
    low, usual = r.get("min"), r.get("min_med_24h")
    if low is None or usual is None or pd.isna(low) or pd.isna(usual) or float(low) <= 0 or float(usual) <= 0:
        return None
    return min(float(low), float(usual))


def _net(view: pd.DataFrame | None, item: int | None, cut: float) -> float:
    """What a gathered unit nets after the cut, at the price it is likely to fetch (_price; today's market value
    where a day of hourly lows is missing) but never more than SPIKE_CAP times its 7-day median: a one-hour buyout
    (Wild Steelbloom went 69c -> 6s 80c for an hour on Nov 28) mustn't send him farming for a price that is gone by
    the time he posts."""
    if item is None or view is None or view.empty or item not in view.index:
        return 0.0
    r = view.loc[item]
    p = _price(r)
    if p is None:
        p = r.get("mkt")
    if p is None or pd.isna(p):
        return 0.0
    med = r.get("b50")
    if med is not None and not pd.isna(med) and float(med) > 0:
        rts = r.get("reset_ts")
        reset = rts is not None and not pd.isna(rts)      # one seller's relist (analytics.resets): gone in hours
        p = min(float(p), (1.0 if reset else SPIKE_CAP) * float(med))
    return float(p) * (1 - cut)


class Scarce:
    """Forever's scarce bonus drops, priced at today's market: the bonus a node or a skin is worth on top."""

    def __init__(self, cfg: dict, view, meta, cut: float = 0.05, char_level: int | None = None):
        ids = _ids_by_name(view, meta)
        self.rows = []
        for sc in cfg.get("scarce") or []:
            iid = ids.get(str(sc.get("name", "")).lower())
            # some drop only for low-level characters (max_char_level): no bonus for a character above it
            off = bool(char_level and sc.get("max_char_level") and int(char_level) > int(sc["max_char_level"]))
            self.rows.append({**sc, "item": iid, "net": _net(view, iid, cut), "off": off})
        self.names = {str(r.get("name", "")).lower() for r in self.rows}

    def for_herb(self, herb: str, skill_need: int | None) -> list[dict]:
        out = []
        for r in self.rows:
            if r.get("profession") != "Herbalism" or r.get("off"):
                continue
            if herb in (r.get("from") or []) or (r.get("min_skill") and skill_need and skill_need >= r["min_skill"]):
                out.append(r)
        return out

    def for_mob_level(self, level: int | None) -> list[dict]:
        if level is None:
            return []
        return [r for r in self.rows if r.get("profession") == "Skinning" and r.get("mob_levels") and not r.get("off")
                and r["mob_levels"][0] <= level <= r["mob_levels"][1]]

    @staticmethod
    def value(rows: list[dict]) -> float:
        return sum(float(r.get("rate") or 0) * float(r.get("net") or 0) for r in rows)

    @staticmethod
    def words(rows: list[dict]) -> str:
        if not rows:
            return ""
        r = max(rows, key=lambda x: float(x.get("rate") or 0) * float(x.get("net") or 0))
        rng = r.get("rate_range") or [r.get("rate"), r.get("rate")]
        lo, hi = (float(rng[0] or 0), float(rng[1] or 0))
        pct = f"{lo * 100:.0f}-{hi * 100:.0f}%" if hi > lo else f"about {lo:.0%}"
        return f"{r['name']} drops from {pct} of them ({fmt(r['net'])} each)"


def gather_list(view: pd.DataFrame, fc: pd.DataFrame, meta: dict[int, dict], products: set[int], gather: list[str],
                events: dict[str, str], cut: float = 0.05, per_prof: int = 6,
                reach: dict[str, dict] | None = None, cfg: dict | None = None, saving: bool = False,
                now: datetime | None = None, level: int | None = None) -> dict[str, list[dict]]:
    """The best things to gather per profession. A herb's or a skin's value includes the scarce bonus it can drop
    (config/gathering.yaml). Gather-first materials stay in even when a recipe can also make them (Thick Leather is
    skinned, whatever Leatherworking can do); junk fish and things whose requirement is unknown are left out when
    your reach is known; scarce materials are bonuses, not rows."""
    out: dict[str, list[dict]] = {g: [] for g in gather}
    reach = reach or {}
    cfg = cfg or {}
    if view is None or view.empty or not gather:
        return out
    scarce = Scarce(cfg, view, meta, cut, level)
    y = cfg.get("yields") or {}
    per_action = {"Herbalism": float(y.get("herbs_per_node", 1.8)), "Skinning": float(y.get("leather_per_skin", 1.2))}
    for item, r in view.iterrows():
        item = int(item)
        name = str(r.get("name") or "")
        if not bool(r.get("named", True)) or name.lower() in scarce.names:
            continue
        vb = r.get("vendor_buy")
        if vb is not None and not pd.isna(vb) and float(vb) > 0:
            continue
        m = meta.get(item) or {}
        tags = set(r.get("tags") or [])
        prof = _gather_profession(item, name, m, tags)
        if prof not in out:
            continue
        if m.get("class_id") == JUNK:   # untargetable junk catches: the fishing block says to vendor them
            continue
        mkt = float(r.get("mkt") or 0)
        qty_med = float(r.get("qty_med") or r.get("qty") or 0)
        sold = r.get("sold_day_lo")
        sold = 0.3 * qty_med if sold is None or pd.isna(sold) else float(sold)
        if mkt <= 0 or qty_med < 10:
            continue
        skill_need, zone = gather_need(prof, item, m)
        rr = reach.get(prof) or {}
        if (rr.get("skill") is not None or rr.get("level") is not None) and skill_need is None and zone is None:
            continue                     # we can't say whether you can gather it: don't claim you can
        ok = reachable(prof, skill_need, zone, rr or None)
        if ok is False:
            continue
        price = _price(r)       # what it is likely to fetch, not the latest price (a relist's tail read as income)
        net = (mkt if price is None else price) * (1 - cut)
        vendor = m.get("sell")
        vendor = float(vendor) if isinstance(vendor, (int, float)) and not pd.isna(vendor) else 0.0
        value = max(net, vendor)
        bonus_rows = (scarce.for_herb(name, skill_need) if prof == "Herbalism"
                      else scarce.for_mob_level(zone) if prof == "Skinning" else [])
        bonus = Scarce.value(bonus_rows)
        k = per_action.get(prof, 1.0)
        per_node = k * value + bonus
        # value of a farming session: what a node/skin is worth, capped by how much the market absorbs in a day
        score = per_node * min(max(sold, 1.0), 200) ** 0.5
        f = fc.loc[item] if (fc is not None and not fc.empty and item in fc.index) else None
        code, why, hold = _advice(r, f, events, cut, saving, now)
        if vendor >= net:  # a merchant pays more than the AH after its cut
            code, why = "vendor", f"Sell to a vendor ({fmt(vendor)} each): more than the AH pays after its cut."
        if bonus_rows and bonus > 0:
            noun = "node" if prof == "Herbalism" else "skin"
            why += f" About {fmt(per_node)} a {noun} with the bonus: {Scarce.words(bonus_rows)}."
        out[prof].append({
            "item": item, "name": name, "net_each": int(round(net)), "vendor_each": int(vendor) or None,
            "listed": int(qty_med), "sold_day_est": round(sold, 1),
            "chg_7d": None if pd.isna(r.get("chg_7d")) else round(float(r.get("chg_7d")), 3),
            "advice": code, "why": why, "needs": needs_text(prof, skill_need, zone), "reach": ok, "score": score,
            "value_each": int(round(per_node)), "bonus": int(round(bonus)) or None,
            "bonus_item": (max(bonus_rows, key=lambda x: float(x.get("rate") or 0) * float(x.get("net") or 0)).get("item")
                           if bonus_rows else None),
            **({"hold": hold} if code == "hold" and hold else {}),
        })
    for prof in out:
        out[prof] = sorted(out[prof], key=lambda x: -x["score"])[:per_prof]
        for x in out[prof]:
            x.pop("score", None)
    return out


def _safe_words(lo: int, hi: int, level: int | None) -> tuple[bool, str]:
    if level is None:
        return True, f"level {lo}-{hi}"
    if hi <= level + 3:
        return True, f"level {lo}-{hi}: safe at {level}"
    return False, f"level {lo}-{hi}: careful at {level}, some mobs are {hi - level} levels above you"


def best_loops(cfg: dict, view: pd.DataFrame | None, meta: dict[int, dict], gather: list[str], reach: dict[str, dict],
               level: int | None, cut: float = 0.05, top: int = 4) -> list[dict]:
    """Farming loops you can do now (skill and a zone near your level), each priced per node or skin INCLUDING the
    scarce bonus, and per 10 minutes from estimated yields. Best first."""
    if not cfg or view is None or view.empty:
        return []
    ids = _ids_by_name(view, meta)
    scarce = Scarce(cfg, view, meta, cut, level)
    y = cfg.get("yields") or {}
    out = []
    for lp in cfg.get("loops") or []:
        prof = lp.get("profession")
        if prof not in gather:
            continue
        rr = reach.get(prof) or {}
        lo, hi = (int(x) for x in (lp.get("levels") or [1, 60])[:2])
        if level is not None and lo > level + LEVEL_MARGIN.get(prof, 5):
            continue
        safe, safety = _safe_words(lo, hi, level)
        if prof == "Herbalism":
            herbs = []
            for hname in lp.get("herbs") or []:
                iid = ids.get(hname.lower())
                need = HERB_SKILL.get(iid) if iid else None
                if rr.get("skill") is not None and need is not None and rr["skill"] < need:
                    continue
                net = _net(view, iid, cut)
                bonus_rows = scarce.for_herb(hname, need)
                herbs.append((hname, iid, net, bonus_rows))
            if not herbs:
                continue
            per_node = sum(float(y.get("herbs_per_node", 1.8)) * h[2] + Scarce.value(h[3]) for h in herbs) / len(herbs)
            per10 = per_node * float(y.get("nodes_per_10min", 5))
            names = " and ".join(h[0] for h in herbs) if len(herbs) <= 2 else f"{herbs[0][0]}, {herbs[1][0]} and more"
            bonus = next((Scarce.words(h[3]) for h in herbs if h[3]), "")
            title = f"Herb {names} in {lp['zone']}"
            detail = (f"From {lp.get('base')} ({safety}). About {fmt(per_node)} a node"
                      + (f" with the bonus ({bonus})" if bonus else "") + f": roughly {fmt(per10)} in 10 minutes (estimate).")
            items = [{"item": h[1], "name": h[0], "qty": None, "price": int(round(h[2]))} for h in herbs if h[1]]
        elif prof == "Skinning":
            need = 1 if hi <= 10 else (hi - 10) * 10 if hi <= 20 else min(315, 5 * hi)
            if rr.get("skill") is not None and rr["skill"] < need:
                continue
            leather = {n: float(w) for n, w in (lp.get("leather") or {}).items()}
            base = sum(w * _net(view, ids.get(n.lower()), cut) for n, w in leather.items())
            bonus_rows = scarce.for_mob_level((lo + hi) // 2)
            per_skin = float(y.get("leather_per_skin", 1.2)) * base + Scarce.value(bonus_rows)
            per10 = per_skin * float(y.get("skins_per_10min", 8))
            main = max(leather, key=leather.get) if leather else "leather"
            title = f"Skin {lp.get('mobs') or 'beasts'} in {lp['zone']}"
            detail = (f"From {lp.get('base')} ({safety}). Mostly {main}: about {fmt(per_skin)} a skin"
                      + (f" ({Scarce.words(bonus_rows)})" if bonus_rows else "") + f": roughly {fmt(per10)} in 10 minutes (estimate).")
            items = [{"item": ids.get(n.lower()), "name": n, "qty": None, "price": int(round(_net(view, ids.get(n.lower()), cut)))}
                     for n in leather if ids.get(n.lower())]
        else:
            continue
        out.append({"profession": prof, "zone": lp["zone"], "base": lp.get("base"), "levels": [lo, hi], "safe": safe,
                    "title": title, "detail": detail.replace(f"roughly {fmt(per10)} in 10 minutes",
                                                             f"roughly {fmt(per10 * 0.8)} in 8 minutes"),
                    "per10": int(round(per10)), "minutes": 8,
                    "gold": int(round(per10 * 0.8)), "items": items, "estimate": True, "sources": lp.get("sources") or []})
    out.sort(key=lambda x: (not x["safe"], -x["per10"]))
    per: dict[str, int] = {}
    keep = []
    for x in out:                       # the best few per profession, so one profession can't crowd out the others
        if per.get(x["profession"], 0) < max(1, top // 2):
            keep.append(x)
            per[x["profession"]] = per.get(x["profession"], 0) + 1
    return keep


CAST_GAP = 90.0     # seconds: a longer pause between two catches ends a stretch of fishing


def catch_stats(events: pd.DataFrame | None, now: datetime | None = None, days: int = 45) -> dict:
    """What the owner's own fishing log says (the addon notes each catch and each fish that got away, with the zone
    and subzone): per water the casts that landed, the ones that got away, the minutes fished, landed casts per 10
    minutes and what a landed cast holds; and his pace over all of it. A guide's table is somebody else's water and
    somebody else's hands: this is his."""
    if events is None or events.empty or "e" not in events or "ts" not in events:
        return {"casts": 0, "waters": []}
    ev = events[events["e"].isin(["catch", "fish_away"])]
    if now is not None and not ev.empty:
        ev = ev[ev["ts"] >= pd.Timestamp(now) - pd.Timedelta(days=days)]
    if ev.empty:
        return {"casts": 0, "waters": []}
    ev = ev.sort_values("ts")

    def text(v) -> str:
        return v if isinstance(v, str) else ""
    casts: list[dict] = []          # one per loot window (a catch can hold two kinds of fish) or getaway
    for r in ev.itertuples(index=False):
        place = (text(getattr(r, "zone", "")), text(getattr(r, "sub", "")))
        who = getattr(r, "c", None)
        landed = r.e == "catch"
        last = casts[-1] if casts else None
        if landed and last and last["landed"] and last["ts"] == r.ts and last["place"] == place and last["who"] == who:
            c = last
        else:
            c = {"ts": r.ts, "place": place, "who": who, "landed": landed, "items": {}}
            casts.append(c)
        if landed:
            item, q = getattr(r, "item", None), getattr(r, "qty", None)
            if item is not None and not pd.isna(item):
                c["items"][int(item)] = c["items"].get(int(item), 0) + (int(q) if q is not None and not pd.isna(q) and q > 0 else 1)
    waters: dict[tuple, dict] = {}
    prev = None
    for c in casts:
        w = waters.setdefault(c["place"], {"zone": c["place"][0], "sub": c["place"][1], "landed": 0, "away": 0,
                                           "seconds": 0.0, "stretches": 0, "items": {}, "last": None})
        w["landed" if c["landed"] else "away"] += 1
        for item, q in c["items"].items():
            w["items"][item] = w["items"].get(item, 0) + q
        gap = (c["ts"] - prev["ts"]).total_seconds() if prev is not None and prev["place"] == c["place"] and prev["who"] == c["who"] else None
        if gap is not None and 0 <= gap <= CAST_GAP:
            w["seconds"] += gap
        else:
            w["stretches"] += 1      # the first cast of a stretch took time too: counted below at the stretch's own pace
        w["last"] = c["ts"]
        prev = c
    out, total_casts, total_sec = [], 0, 0.0
    for w in waters.values():
        n = w["landed"] + w["away"]
        timed = n - w["stretches"]                  # casts with a measured wait before them
        if timed > 0:
            w["seconds"] += w["stretches"] * (w["seconds"] / timed)
        minutes = w["seconds"] / 60
        per10 = round(w["landed"] / minutes * 10, 1) if minutes >= 3 else None
        mix = sorted(({"item": i, "per_cast": round(q / w["landed"], 3), "qty": q} for i, q in w["items"].items()),
                     key=lambda m: -m["qty"]) if w["landed"] else []
        out.append({"zone": w["zone"], "sub": w["sub"], "casts": n, "landed": w["landed"], "away": w["away"],
                    "minutes": round(minutes, 1), "per10": per10, "mix": mix,
                    "last": w["last"].isoformat(timespec="minutes") if w["last"] is not None else None})
        if minutes >= 3:
            total_casts, total_sec = total_casts + n, total_sec + w["seconds"]
    out.sort(key=lambda w: -w["casts"])
    pace = round(total_casts / (total_sec / 60) * 10, 1) if total_sec >= 600 and total_casts >= 30 else None
    return {"casts": sum(w["casts"] for w in out), "pace": pace, "waters": out}


def _landing(skill: float | None, mn: int, clean: int) -> float:
    """The share of bites that land. Below a water's `min_skill` nothing bites; from `clean_skill` (95 above it in
    the zones Classic published) no fish gets away; in between it rises about a point per skill point."""
    if skill is None or clean <= mn or skill >= clean:
        return 1.0
    if skill < mn:
        return 0.0
    return max(0.05, min(1.0, (skill - mn + 5) / (clean - mn + 5)))


def _fish_value(name: str, ids: dict[str, int], view, cut: float, cooked: dict[int, dict]) -> tuple[int | None, float, dict | None]:
    """A fish's item id, what one is worth to him, and the recipe when cooking it (a recipe he knows) pays more."""
    iid = ids.get(name.lower())
    raw = _net(view, iid, cut)
    c = cooked.get(iid) if iid is not None else None
    if c and float(c.get("crafted_each") or 0) > raw:
        return iid, float(c["crafted_each"]), c
    return iid, raw, None


def _water_spots(fc: dict, casts: float, skill, level, view, meta, cut: float, in_season, cooked: dict[int, dict]) -> list[dict]:
    """`fishing.waters`: each water with the share of landed casts each fish makes up (`catch`). A water's 10 minutes
    are worth casts x the share that lands x what a landed cast holds, with the cheapest lure that stops the
    getaways when that pays for itself (its price comes off)."""
    ids = _ids_by_name(view, meta)
    lures = []
    for lu in fc.get("lures") or []:
        iid = ids.get(str(lu.get("name", "")).lower())
        price = None
        if view is not None and iid in view.index:
            v = view.at[iid, "min"] if "min" in view else None
            price = float(v) if v is not None and pd.notna(v) and v > 0 else None
        if price is None and lu.get("price"):
            price = float(lu["price"])
        if price is not None and lu.get("price"):
            price = min(price, float(lu["price"]))        # a vendor sells it: never dearer than that
        lures.append({"name": lu.get("name"), "bonus": int(lu.get("bonus") or 0), "min_skill": int(lu.get("min_skill") or 0),
                      "minutes": float(lu.get("minutes") or 10), "price": price})
    spots = []
    for w in fc.get("waters") or []:
        lo, hi = (int(x) for x in (w.get("levels") or [1, 60])[:2])
        mn, clean = int(w.get("min_skill") or 0), int(w.get("clean_skill") or 0)
        if skill is not None and skill < mn:
            continue
        if level is not None and lo > level + LEVEL_MARGIN["Fishing"]:
            continue
        fish, per_cast = [], 0.0
        for name, share in (w.get("catch") or {}).items():
            if not in_season(name):
                continue
            iid, each, recipe = _fish_value(str(name), ids, view, cut, cooked)
            if each <= 0 or not isinstance(share, (int, float)):
                continue
            per_cast += float(share) * each
            row = {"item": iid, "name": name, "price": int(round(each)), "share": round(float(share), 3)}
            if recipe:
                row["cook"] = recipe.get("product_name")
            fish.append(row)
        if not fish:
            continue
        fish.sort(key=lambda f: -f["share"] * f["price"])
        keep = _landing(skill, mn, clean)
        best, lure = casts * keep * per_cast, None
        if keep < 1.0 and skill is not None:
            for lu in sorted(lures, key=lambda x: (x["price"] is None, x["price"] or 0)):
                if skill < lu["min_skill"] or lu["price"] is None:
                    continue
                k2 = _landing(skill + lu["bonus"], mn, clean)
                v2 = casts * k2 * per_cast - lu["price"] * 10 / lu["minutes"]
                if v2 > best:
                    best, lure, keep = v2, {"name": lu["name"], "bonus": lu["bonus"], "cost": int(round(lu["price"] * 10 / lu["minutes"]))}, k2
        safe, safety = _safe_words(lo, hi, level)
        if w.get("guarded"):         # you stand in a guarded town (a dock, a camp's riverbank): the zone's mobs don't reach you
            safe, safety = True, f"level {lo}-{hi} zone, but you fish from {w['guarded']}"
        spots.append({"zone": w.get("zone"), "where": w.get("where"), "base": w.get("base"), "safe": safe, "safety": safety,
                      "per10": int(round(best)), "per_cast": int(round(per_cast)), "fish": fish[:5], "night": bool(w.get("night")),
                      "note": w.get("note") or "", "getaways": keep < 1.0, "lands": round(keep, 2), "lure": lure,
                      "travel": w.get("travel"), "confidence": w.get("confidence") or "estimate", "id": w.get("id")})
    return spots


def _measured_waters(stats: dict | None, view, meta, cut: float, cooked: dict[int, dict], min_casts: int = 20) -> list[dict]:
    """His own waters from the catch log, valued at today's prices: what a landed cast held on average (cooked when a
    recipe he knows pays more), at the pace he fished there."""
    rows = []
    for w in (stats or {}).get("waters") or []:
        if w["casts"] < min_casts or not w.get("per10"):
            continue
        per_cast, fish = 0.0, []
        for m in w["mix"]:
            raw = _net(view, m["item"], cut)
            c = cooked.get(m["item"])
            each = max(raw, float(c["crafted_each"])) if c else raw
            per_cast += m["per_cast"] * each
            if each > 0:
                fish.append({"item": m["item"], "name": (meta.get(m["item"]) or {}).get("name") or f"item {m['item']}",
                             "price": int(round(each)), "share": m["per_cast"],
                             **({"cook": c.get("product_name")} if c and float(c["crafted_each"]) > raw else {})})
        fish.sort(key=lambda f: -f["share"] * f["price"])
        rows.append({"zone": w["zone"], "where": w["sub"] or None, "casts": w["casts"], "away": w["away"],
                     "minutes": w["minutes"], "pace": w["per10"], "per_cast": int(round(per_cast)),
                     "per10": int(round(w["per10"] * per_cast)), "fish": fish[:5], "last": w["last"]})
    rows.sort(key=lambda r: -r["per10"])
    return rows


def fishing_plan(cfg: dict, view: pd.DataFrame | None, meta: dict[int, dict], gather: list[str], reach: dict[str, dict],
                 level: int | None, cut: float = 0.05, now: datetime | None = None, raid_day: datetime | None = None,
                 cook: list[dict] | None = None, loops: list[dict] | None = None, catches: dict | None = None,
                 walk_minutes: float | None = None, flight_paths: list[str] | None = None) -> dict | None:
    """Fishing on a walk: the best water for your skill and level, the fish worth keeping for the raids, what to
    cook, what to vendor, and an honest comparison with your other gathering. With `fishing.waters` in the config a
    water is valued by what its casts hold (the share of each fish, cooked when you know the recipe, a lure when it
    pays); `catches` (catch_stats: your own log) sets the pace and lists the waters you have measured yourself."""
    fc = (cfg or {}).get("fishing") or {}
    if "Fishing" not in gather or not fc or view is None or view.empty:
        return None
    skill = (reach.get("Fishing") or {}).get("skill")
    ids = _ids_by_name(view, meta)
    now = now or datetime.now(timezone.utc)
    md = now.strftime("%m-%d")

    def in_season(name: str) -> bool:
        for se in fc.get("seasonal") or []:
            if se.get("name") == name:
                a, b = str(se.get("from")), str(se.get("to"))
                return (a <= md or md <= b) if a > b else (a <= md <= b)
        return True
    casts = float(((cfg or {}).get("yields") or {}).get("casts_per_10min", 30))
    pace = (catches or {}).get("pace")
    if pace:                             # his own pace, once the log has ten minutes of it
        casts = float(pace)
    cooked = {int(c["item"]): c for c in cook or [] if c.get("item") is not None}
    spots = []
    if fc.get("waters"):
        spots = _water_spots(fc, casts, skill, level, view, meta, cut, in_season, cooked)
    for sp in ([] if fc.get("waters") else fc.get("spots") or []):
        lo, hi = (int(x) for x in (sp.get("levels") or [1, 60])[:2])
        if skill is not None and skill < int(sp.get("min_skill") or 0):
            continue
        if level is not None and lo > level + LEVEL_MARGIN["Fishing"]:
            continue
        fish = [(n, ids.get(n.lower()), _net(view, ids.get(n.lower()), cut)) for n in sp.get("fish") or [] if in_season(n)]
        fish = [f for f in fish if f[2] > 0]
        if not fish:
            continue
        clean = int(sp.get("clean_skill") or 0)
        mn = int(sp.get("min_skill") or 0)
        keep = 1.0 if skill is None or skill >= clean or clean <= mn else 0.6 + 0.4 * (skill - mn) / (clean - mn)
        # about half the casts in a good spot land the fish you came for (estimate); the rest is filler
        per10 = casts * keep * 0.5 * sum(f[2] for f in fish) / len(fish)
        safe, safety = _safe_words(lo, hi, level)
        spots.append({"zone": sp["zone"], "base": sp.get("base"), "safe": safe, "safety": safety, "per10": int(round(per10)),
                      "fish": [{"item": f[1], "name": f[0], "price": int(round(f[2]))} for f in fish],
                      "night": bool(sp.get("night")), "note": sp.get("note") or "", "getaways": keep < 1.0})
    # a far water he can fly to is not far (owner.flight_paths, his own word): the way there is a flight, said as such
    flown = {str(x).strip().lower() for x in flight_paths or [] if x}
    for sp in spots:
        if sp.get("travel") and str(sp.get("base") or "").strip().lower() in flown:
            sp["travel"], sp["flight"] = None, sp["base"]
    # safe waters first, then by what 10 minutes pay; a water with a long way to it (`travel`) has to beat an easy
    # one by a quarter to be the pick, since the way there comes out of the same walk
    spots.sort(key=lambda x: (not x["safe"], -x["per10"] * (0.8 if x.get("travel") else 1.0)))
    keep_rows = []
    for rf in fc.get("raid_fish") or []:
        iid = ids.get(str(rf["name"]).lower())
        if iid is None:
            continue
        keep_rows.append({"item": iid, "name": rf["name"], "price": int(round(_net(view, iid, cut))), "makes": rf.get("makes")})
    when = ""
    if raid_day is not None:
        d1 = raid_day - pd.Timedelta(days=2)
        when = f"{d1:%b} {d1.day}-{(raid_day - pd.Timedelta(days=1)).day}"
    junk = sorted({(meta.get(i) or {}).get("name") for i, m in (meta or {}).items()
                   if (m or {}).get("class_id") == JUNK and re.search(r"Pound (Catfish|Grouper|Salmon|Redgill|Flatfish)", str((m or {}).get("name") or ""))} - {None})
    cooks = [c for c in cook or [] if _is_fish(c.get("name") or "", meta.get(int(c["item"])) or {})]
    best = spots[0] if spots else None
    compare = None
    if best and loops:
        other = {lp["profession"]: lp["per10"] for lp in reversed(loops)}
        bits = [f"fishing about {fmt(best['per10'])}"] + [f"{p.lower()} about {fmt(v)}" for p, v in other.items()]
        compare = "In 10 minutes, roughly: " + ", ".join(bits) + ". Fishing is the relaxed one; it pays when you'd be walking anyway."
    measured = _measured_waters(catches, view, meta, cut, cooked)
    # a water that pays clearly more but isn't safe at his level yet: shown apart, as something to grow into
    risky = next((x for x in spots if not x["safe"] and best and best["safe"] and x["per10"] > 1.25 * best["per10"]), None)
    return {"skill": skill, "spot": best, "spots": spots[:4 if fc.get("waters") else 3], "later": risky,
            "keep": keep_rows, "sell_window": when,
            "cook": cooks[:3], "junk": junk[:6], "compare": compare, "rack": fc.get("rack"),
            "source": fc.get("source"), "casts": round(casts, 1), "pace_measured": bool(pace),
            "walk_minutes": int(walk_minutes) if isinstance(walk_minutes, (int, float)) and walk_minutes > 0 else None,
            "measured": measured, "logged_casts": int((catches or {}).get("casts") or 0)}


def ledger_professions(ch: dict) -> list[dict]:
    """A character's professions as the inventory holds them: tables only (a Lua array with a hole is a dict)."""
    profs = ch.get("professions") or []
    return [p for p in (profs.values() if isinstance(profs, dict) else profs) if isinstance(p, dict)] \
        if isinstance(profs, (list, dict)) else []


def _opened_by_skill(x: dict, cap: float) -> bool:
    """A rank opens what needs skill over the old cap. A line that says nothing about skill stays in; a gathered good
    that waits on the zone's level (`needs_skill` None) does not."""
    need = x.get("needs_skill") if "needs_skill" in x else x.get("skill", cap + 1)
    return isinstance(need, (int, float)) and need > cap


def training_prompts(inv: dict | None, cfg: dict, nxt: dict | None = None, reach: dict | None = None,
                     skip: set[str] | None = None) -> list[dict]:
    """'Train Expert Herbalism next time you're in town': a profession within 10 points of its rank cap, with the
    level the next rank needs and what it opens.

    `nxt` is written for the character with the best rank (`reach`), so it is quoted only for that character, and
    only the lines that skill over this cap opens: on Dec 19 the level-16 alt at Skinning 75/75 was told Journeyman
    "opens Black Dragonscale and Heavy Scorpid Scale", the main's next goods at 281, which wait on level 55 zones."""
    ranks = sorted((cfg or {}).get("ranks") or [], key=lambda r: r["cap"])
    out = []
    for key, ch in ((inv or {}).get("chars") or {}).items():
        lvl = ch.get("level")
        for p in (q for q in ledger_professions(ch) if isinstance(q.get("name"), str)):
            if p["name"] in (skip or ()):      # a profession he is dropping (settings owner.leaving)
                continue
            rank, cap = p.get("rank"), p.get("max")
            if not isinstance(rank, (int, float)) or not isinstance(cap, (int, float)) or cap >= 300 or rank < cap - 10:
                continue
            nr = next((r for r in ranks if r["cap"] > cap), None)
            if nr is None:
                continue
            best = ((reach or {}).get(p["name"]) or {}).get("char")
            mine = best is None or best == (ch.get("name") or key)

            opens = [x.get("name") or x.get("product_name") or x.get("recipe")
                     for x in ((nxt or {}).get(p["name"]) or [])[:2] if mine and _opened_by_skill(x, cap)]
            opens = [o for o in opens if o]
            if isinstance(lvl, (int, float)) and lvl < nr["level"]:
                text = f"{nr['name']} {p['name']} needs level {nr['level']} ({ch.get('name')} is {int(lvl)}): you're {int(rank)}/{int(cap)}."
            else:
                text = (f"Train {nr['name']} {p['name']} next time you're in town: {ch.get('name')} is {int(rank)}/{int(cap)}"
                        + (f", and it opens {' and '.join(opens)}." if opens else "."))
            out.append({"char": ch.get("name"), "profession": p["name"], "rank": int(rank), "cap": int(cap),
                        "next": nr["name"], "text": text})
    return out


def bag_space(inv: dict | None) -> dict | None:
    """Free bag slots of the character played last (chars[*].bags.free / .slots, synced by the addon), with the
    cheapest ways to get more (research/storage: a level-1 bank alt in Undercity, a Herb Pouch, 10-slot bags).
    Slots on other characters don't help the one in the field, so they aren't added up."""
    best = None
    for ch in ((inv or {}).get("chars") or {}).values():
        b = ch.get("bags") or {}
        if not isinstance(b.get("free"), (int, float)):
            continue
        if best is None or float(b.get("at") or 0) > float((best.get("bags") or {}).get("at") or 0):
            best = ch
    if best is None:
        return {"free": None, "slots": None, "advice": STORAGE_STEPS[0]}
    b = best["bags"]
    return {"free": int(b["free"]), "slots": int(b["slots"]) if isinstance(b.get("slots"), (int, float)) else None,
            "char": best.get("name"), "advice": STORAGE_STEPS[0]}


STORAGE_STEPS = [
    "Make a level-1 bank alt and park it at the Undercity mailbox next to the auction house: mail it everything you're "
    "holding for later (instant between your own characters, 30 days before it returns).",
    "Give the bank alt Enchanting to disenchant greens: ten greens become three or four slots of sellable dust and essences.",
    "A Herb Pouch (12 slots, about 10-14s) for herbs, then 10-slot bags (about 20s) before bank slots.",
    "Never buy a 10g+ bag or bank slot before riding.",
]
STORAGE_SOURCE = "Forever gives a 20-slot backpack with the authenticator (you have it), 48 bank slots and no account-wide bank yet"


def gatherable_ids(settings, view: pd.DataFrame | None, meta: dict[int, dict], inv: dict | None,
                   synced_profs: set[str] | None = None, cfg: dict | None = None) -> set[int]:
    """Items the owner gathers himself (his professions, at his skill and level), including the scarce bonus drops
    of those professions. A wager to BUY one of these is the wrong advice: farm it instead."""
    profs = owner_professions(settings, set(synced_profs or set()))
    reach = owner_reach(settings, inv)
    out: set[int] = set()
    if view is None or view.empty:
        return out
    for item, r in view.iterrows():
        m = meta.get(int(item)) or {}
        name = str(r.get("name") or m.get("name") or "")
        prof = _gather_profession(int(item), name, m, set(r.get("tags") or []))
        if prof not in profs["gather"] or m.get("class_id") == JUNK:
            continue
        if reachable(prof, *gather_need(prof, int(item), m), reach.get(prof)) is not False:
            out.add(int(item))
    ids = _ids_by_name(view, meta)
    level = max((int(ch.get("level") or 0) for ch in ((inv or {}).get("chars") or {}).values()), default=0) or None
    for sc in (cfg or {}).get("scarce") or []:
        iid = ids.get(str(sc.get("name", "")).lower())
        prof = sc.get("profession")
        if prof not in profs["gather"] or not iid:
            continue
        if level and sc.get("max_char_level") and level > int(sc["max_char_level"]):
            continue        # it drops only for low-level characters: buying it is still a fair idea for him
        skill = (reach.get(prof) or {}).get("skill")
        if prof == "Herbalism":
            needs = [HERB_SKILL.get(ids.get(h.lower())) for h in sc.get("from") or []]
            needs = [n for n in needs if n is not None]
            ok = (skill is None or (needs and min(needs) <= skill)
                  or (sc.get("min_skill") is not None and skill >= int(sc["min_skill"])))
        else:
            lo = int((sc.get("mob_levels") or [1])[0])
            ok = (level is None or lo <= level + LEVEL_MARGIN["Skinning"]) and (skill is None or 5 * lo <= skill + 50)
        if ok:
            out.add(iid)
    return out


def can_craft(r: dict, reach: dict[str, dict] | None, known: dict[str, set[str]] | None = None) -> bool:
    """False when the synced (or configured) skill rank is below the recipe's, or when the recipe list for that
    profession was synced and doesn't have it. Unknown reach or skill: True (the row says what it needs)."""
    prof = r.get("profession")
    rr = (reach or {}).get(prof) or {}
    need = r.get("skill")
    if rr.get("skill") is not None and isinstance(need, (int, float)) and not pd.isna(need) and rr["skill"] < need:
        return False
    names = (known or {}).get(prof)
    if names and (r.get("name") or "") not in names and (r.get("crafted_name") or "") not in names:
        return False
    return True


def known_recipes(inv: dict | None) -> dict[str, set[str]]:
    """{profession: learned recipe names} from the addon sync (only professions whose window was opened)."""
    out: dict[str, set[str]] = {}
    for ch in ((inv or {}).get("chars") or {}).values():
        for prof, names in (ch.get("recipes") or {}).items():
            if isinstance(names, dict):
                names = list(names.values())
            out.setdefault(prof, set()).update(n for n in (names or []) if isinstance(n, str))
    return out


def cook_or_sell(view: pd.DataFrame, recipes: list[dict], book, meta: dict[int, dict], craft_profs: list[str],
                 cut: float = 0.05, top: int = 6, gather_profs: list[str] | None = None,
                 reach: dict[str, dict] | None = None, known: dict[str, set[str]] | None = None) -> list[dict]:
    """For things you gather yourself: is it worth more turned into something (by a profession you have) than sold raw?"""
    if view is None or view.empty or not recipes:
        return []
    own = set(gather_profs or []) | {"Cloth"}
    products = {int(r["crafted_item"]) for r in recipes if r.get("crafted_item")}
    vendor = getattr(book, "vendor_prices", {}) or {}

    def gathered(rid: int) -> bool:
        if rid in products or rid in vendor:  # made or bought from an NPC, not gathered
            return False
        m = meta.get(rid) or {}
        prof = _gather_profession(rid, m.get("name") or "", m, set())
        if prof not in own:
            return False
        skill_need, zone = gather_need(prof, rid, m)
        return reachable(prof, skill_need, zone, (reach or {}).get(prof)) is not False
    best: dict[int, dict] = {}
    for r in recipes:
        if r.get("profession") not in craft_profs or not can_craft(r, reach, known):
            continue
        prod = int(r.get("crafted_item") or 0)
        sell = book.sell_price(prod) if prod else None
        if not sell:
            continue
        sold = float(book.sold_day.get(prod, 0) or 0)
        if sold < 2:  # nobody buys it: cooking it doesn't help
            continue
        out_value = sell * (1 - cut) * float(r.get("crafted_qty") or 1)
        reagents = r.get("reagents") or []
        for rid, n in reagents:
            rid = int(rid)
            raw = book.sell_price(rid)
            if not raw or rid not in view.index or not gathered(rid):
                continue
            others = 0.0
            ok = True
            for oid, on in reagents:
                if int(oid) == rid:
                    continue
                p = book.buy_price(int(oid))
                if p is None:
                    ok = False
                    break
                others += p * on
            if not ok:
                continue
            per_unit_crafted = (out_value - others) / max(n, 1)
            per_unit_raw = raw * (1 - cut)
            gain = per_unit_crafted / per_unit_raw - 1 if per_unit_raw > 0 else 0
            cur = best.get(rid)
            if gain > 0.15 and (cur is None or per_unit_crafted > cur["crafted_each"]):
                best[rid] = {
                    "item": rid, "name": (meta.get(rid) or {}).get("name") or f"item {rid}",
                    "product": prod, "product_name": r.get("crafted_name") or (meta.get(prod) or {}).get("name"),
                    "profession": r.get("profession"), "skill": r.get("skill"),
                    "makes": float(r.get("crafted_qty") or 1), "uses": int(n), "recipe_source": r.get("source") or "blizzard",
                    "raw_each": int(round(per_unit_raw)), "crafted_each": int(round(per_unit_crafted)),
                    "gain": round(gain, 3), "product_sold_day_est": round(sold, 1),
                }
    return sorted(best.values(), key=lambda x: -(x["crafted_each"] - x["raw_each"]))[:top]


def craft_list(craft: pd.DataFrame, craft_profs: list[str], per_prof: int = 5, reach: dict[str, dict] | None = None,
               known: dict[str, set[str]] | None = None, require_known: bool = False) -> dict[str, list[dict]]:
    """Profitable crafts per profession. With `require_known`, only recipes the addon synced as learned (a profession
    whose window was never opened lists nothing: see `unsynced_professions`)."""
    out: dict[str, list[dict]] = {p: [] for p in craft_profs}
    if craft is None or craft.empty:
        return out
    c = craft[(craft["profit"] > 0) & (craft["sold_day"] >= 2) & (craft["margin"] >= 0.2)]
    if require_known:
        names = known or {}
        c = c[[(r.profession in names and (r.recipe in names[r.profession] or r.product_name in names[r.profession]))
               for r in c.itertuples()]]
    if reach or known:
        ok = [can_craft({"profession": r.profession, "skill": getattr(r, "skill", None), "name": r.recipe,
                         "crafted_name": r.product_name}, reach, known) for r in c.itertuples()]
        c = c[ok]
    for prof in craft_profs:
        # (stable: among equal figures crafting.margins' order stands, the copy of a recipe that names its skill first)
        sub = (c[c["profession"] == prof].sort_values("profit_day_cap", ascending=False, kind="stable")
               .drop_duplicates("recipe").head(per_prof))
        out[prof] = [{"recipe": r.recipe, "product": int(r.product), "product_name": r.product_name,
                      "cost": int(r.cost), "sell": int(r.sell), "profit": int(r.profit), "margin": round(float(r.margin), 3),
                      "makes": float(r.qty), "sold_day_est": float(r.sold_day),
                      "skill": None if pd.isna(getattr(r, "skill", None)) else int(r.skill),
                      "recipe_source": getattr(r, "source", None) or "blizzard"} for r in sub.itertuples()]
    return out


def skill_guess(m: dict | None) -> int | None:
    """Roughly the skill a recipe with no listed skill needs, from what it makes: 5 points a level of the level
    needed to use the piece (a level-60 belt: 300), or of its item level where it has no level to use (a bag). The
    Blizzard API lists Forever's recipes without their skill; None when the product says nothing either."""
    m = m or {}
    for key in ("req_level", "level"):
        v = m.get(key)
        if isinstance(v, (int, float)) and not pd.isna(v) and v > 1:
            return int(min(300, 5 * v))
    return None


SKILL_GUESS_MARGIN = 25     # a guessed skill may be this far over his own before the recipe is left out


def recipes_to_learn(craft: pd.DataFrame, craft_profs: list[str], reach: dict[str, dict] | None,
                     known: dict[str, set[str]] | None, per_prof: int = 3, meta: dict[int, dict] | None = None) -> dict[str, list[dict]]:
    """Profitable recipes at or under your skill that you haven't learned (or whose profession isn't synced).

    A recipe whose skill is not listed is judged by what it makes (`skill_guess`): on Dec 19 a tailor at 126 was
    shown Belt of the Archmage (a level-60 belt, 422g of "profit") and an enchanter at 200 the level-60 relics, since
    an unknown skill passed as 0."""
    if craft is None or craft.empty:
        return {}
    c = craft[(craft["profit"] > 0) & (craft["sold_day"] >= 2) & (craft["margin"] >= 0.2)]
    out = {}
    for prof in craft_profs:
        have = (known or {}).get(prof) or set()
        sk = ((reach or {}).get(prof) or {}).get("skill")
        sub = c[(c["profession"] == prof) & ~c["recipe"].isin(have) & ~c["product_name"].isin(have)]
        guess = pd.Series([skill_guess((meta or {}).get(int(i))) for i in sub["product"]], index=sub.index, dtype="float64")
        if sk is not None and "skill" in sub:
            listed = sub["skill"].astype("float64")
            sub = sub[(listed.fillna(0) <= sk) & (listed.notna() | guess.isna() | (guess <= sk + SKILL_GUESS_MARGIN))]
        sub = sub.sort_values("profit_day_cap", ascending=False, kind="stable").drop_duplicates("recipe").head(per_prof)
        rows = []
        for r in sub.itertuples():
            listed = None if pd.isna(getattr(r, "skill", None)) else int(r.skill)
            row = {"recipe": r.recipe, "product": int(r.product), "product_name": r.product_name, "profit": int(r.profit),
                   "skill": listed, "recipe_source": getattr(r, "source", None) or "blizzard"}
            if listed is None and not pd.isna(guess.get(r.Index)):
                row["skill_guess"] = int(guess[r.Index])
            rows.append(row)
        if rows:
            out[prof] = rows
    return out


def unsynced_professions(craft_profs: list[str], known: dict[str, set[str]] | None) -> list[str]:
    return [p for p in craft_profs if not (known or {}).get(p)]


# ---- his own yields, measured from the addon's loot log (WowGoldDB.loot -> ledger/loot/, ledger.load_income)
# The farming loops above price a node from config/gathering.yaml's `yields`, which are estimates. Every loot window
# he opens is now logged with its source (herb, mining, skinning, a creature's corpse...), its zone and what was in
# it, so the numbers can be his own. They are SHOWN beside the assumed ones ("measured vs assumed"); the plan keeps
# ranking on the assumed values until the owner accepts a finding that changes them (Rule 5, research.find_measured_yields).
ACTIVITIES = {"herb": "Herbalism", "mining": "Mining", "skinning": "Skinning", "creature": "Creatures"}
GATHER_GAP = 300.0   # seconds: a longer pause between two loot windows of one kind ends a session (riding between nodes)
MIN_SESSIONS = 5     # sessions an activity needs before its measurement may be put to the owner as a finding
BOOT = 2000          # bootstrap resamples (over sessions, so a lucky stretch counts once, not node by node)
# the assumed value each measurement is shown beside: (activity, measured key) -> gathering.yaml yields key
ASSUMED = {("herb", "per10"): "nodes_per_10min", ("herb", "units_per_node"): "herbs_per_node",
           ("skinning", "per10"): "skins_per_10min", ("skinning", "units_per_node"): "leather_per_skin"}


def _loot_value(view, meta: dict[int, dict], cut: float, cache: dict[int, float], item: int) -> float:
    """A looted unit at today's prices after the cut (farming's own _net, spike-capped), or what a merchant pays when
    that is more (grey drops, cloth nobody lists)."""
    if item not in cache:
        vendor = (meta or {}).get(item, {}).get("sell")
        cache[item] = max(_net(view, item, cut), float(vendor) if isinstance(vendor, (int, float)) and vendor > 0 else 0.0)
    return cache[item]


def _scarce_ids(cfg: dict, view, meta: dict[int, dict]) -> list[dict]:
    """The scarce materials of config/gathering.yaml with their item ids and the herb ids they come from."""
    ids = _ids_by_name(view, meta)
    out = []
    for sc in (cfg or {}).get("scarce") or []:
        iid = ids.get(str(sc.get("name", "")).lower())
        if not iid:
            continue
        frm = {ids[n.lower()] for n in sc.get("from") or [] if ids.get(n.lower())}
        out.append({**sc, "item": iid, "from_ids": frm})
    return out


def _eligible(sc: dict, act: str, items: set[int], lvl) -> bool:
    """Whether a loot window could have held this scarce material: its profession's node, a herb it comes from (or
    one at its skill), a character not above its level limit, and for a skin the character's level inside the beasts'
    levels (the corpse's own level isn't logged: his level stands in for it)."""
    prof = {"herb": "Herbalism", "skinning": "Skinning", "mining": "Mining"}.get(act)
    if sc.get("profession") != prof:
        return False
    lvl = None if lvl is None or (isinstance(lvl, float) and math.isnan(lvl)) else int(lvl)
    if sc.get("max_char_level") and lvl is not None and lvl > int(sc["max_char_level"]):
        return False
    if act == "herb":
        if sc["from_ids"]:
            return bool(items & sc["from_ids"])
        if sc.get("min_skill"):
            return any((HERB_SKILL.get(i) or 0) >= int(sc["min_skill"]) for i in items)
        return True
    if act == "skinning" and sc.get("mob_levels"):
        lo, hi = sc["mob_levels"][:2]
        return lvl is not None and int(lo) <= lvl <= int(hi)
    return True


def _sessions(rows: list[dict]) -> list[dict]:
    """Loot windows of one kind -> sessions: a new one after GATHER_GAP seconds, a zone change or another character.
    A session of n windows over s seconds took s * n / (n - 1) (its first window at the session's own pace); a
    session of one window has no time of its own and counts for what a node holds, not for the pace."""
    out: list[dict] = []
    for r in sorted(rows, key=lambda x: x["t"]):
        cur = out[-1] if out else None
        if cur is None or r["t"] - cur["last"] > GATHER_GAP or r["zone"] != cur["zone"] or r["c"] != cur["c"]:
            cur = {"zone": r["zone"], "c": r["c"], "first": r["t"], "last": r["t"], "rows": []}
            out.append(cur)
        cur["last"] = r["t"]
        cur["rows"].append(r)
    for s in out:
        n = len(s["rows"])
        s["minutes"] = (s["last"] - s["first"]) * n / (n - 1) / 60 if n >= 2 else 0.0
    return out


def _ratio_range(num, den, rng, scale: float = 1.0) -> list[float] | None:
    """A 90% range for sum(num) / sum(den) * scale, resampling sessions. None with fewer than two sessions."""

    num, den = np.asarray(num, float), np.asarray(den, float)
    if len(num) < 2 or den.sum() <= 0:
        return None
    pick = rng.integers(0, len(num), size=(BOOT, len(num)))
    d = den[pick].sum(axis=1)
    r = np.where(d > 0, num[pick].sum(axis=1) / np.where(d > 0, d, 1), np.nan) * scale
    lo, hi = np.nanpercentile(r, [5, 95])
    return [round(float(lo), 3), round(float(hi), 3)]


def _summary(sessions: list[dict], rng) -> dict:
    """What a set of sessions says: windows, timed minutes, windows per 10 minutes, units and value a window, gold an
    hour (copper), each rate with its 90% range over sessions."""
    nodes = [len(s["rows"]) for s in sessions]
    units = [s["units"] for s in sessions]
    value = [s["value"] for s in sessions]
    timed = [s for s in sessions if s["minutes"] > 0]
    t_nodes = [len(s["rows"]) for s in timed]
    t_min = [s["minutes"] for s in timed]
    t_val = [s["value"] for s in timed]
    minutes = sum(t_min)
    n = sum(nodes)
    return {
        "nodes": n, "sessions": len(sessions), "timed_sessions": len(timed), "minutes": round(minutes, 1),
        "per10": round(sum(t_nodes) / minutes * 10, 2) if minutes >= 3 else None,
        "per10_range": _ratio_range(t_nodes, t_min, rng, 10) if minutes >= 3 else None,
        "units_per_node": round(sum(units) / n, 3) if n else None,
        "units_range": _ratio_range(units, nodes, rng),
        "value_per_node": int(round(sum(value) / n)) if n else None,
        "gold_per_hour": int(round(sum(t_val) / minutes * 60)) if minutes >= 3 else None,
        "gph_range": [int(round(x)) for x in _ratio_range(t_val, t_min, rng, 60) or []] or None if minutes >= 3 else None,
    }


def yield_stats(loot: pd.DataFrame | None, view, meta: dict[int, dict], cfg: dict | None = None, cut: float = 0.05,
                now: datetime | None = None, days: int = 45, catches: dict | None = None, seed: int = 7) -> dict:
    """His own gathering, measured from the loot log: per activity (herb, mining, skinning, creatures) and per zone,
    loot windows (nodes, skins, kills) per 10 minutes, units a window (the scarce bonus left out), value a window and
    gold an hour at today's prices, and each scarce material's drop rate, every rate with a 90% range from resampling
    his sessions. `compare` puts each measurement beside the assumed value in config/gathering.yaml; `enough` says when
    an activity has MIN_SESSIONS sessions (the bar for a finding). Fishing is measured by catch_stats (its pace is
    shown here beside `casts_per_10min`). Display only: nothing here changes what the plan ranks by."""

    rng = np.random.default_rng(seed)
    y = (cfg or {}).get("yields") or {}
    out: dict = {"activities": {}, "compare": [], "scarce": [], "windows": 0, "min_sessions": MIN_SESSIONS,
                 "gap_seconds": int(GATHER_GAP)}
    fish_pace = (catches or {}).get("pace")
    if fish_pace is not None or y.get("casts_per_10min") is not None:
        out["compare"].append({"activity": "fishing", "field": "casts_per_10min", "assumed": y.get("casts_per_10min"),
                               "measured": fish_pace, "range": None, "sessions": None, "enough": fish_pace is not None,
                               "in_use": fish_pace is not None,
                               "note": "your own pace already replaces this in the fishing plan (catch_stats)"})
    if loot is None or loot.empty or "src" not in loot or "ts" not in loot:
        for (act, key), field in ASSUMED.items():
            out["compare"].append({"activity": act, "field": field, "assumed": y.get(field), "measured": None,
                                   "range": None, "sessions": 0, "enough": False})
        return out
    lt = loot[loot["src"].isin(list(ACTIVITIES))]
    if now is not None and not lt.empty:
        lt = lt[lt["ts"] >= pd.Timestamp(now) - pd.Timedelta(days=days)]
    scarce = _scarce_ids(cfg or {}, view, meta)
    scarce_ids = {s["item"] for s in scarce}
    cache: dict[int, float] = {}

    def text(v) -> str:
        return v if isinstance(v, str) else ""
    by_act: dict[str, list[dict]] = {}
    for r in lt.itertuples(index=False):
        items: dict[int, int] = {}
        for x in getattr(r, "items", None) or []:
            if isinstance(x, dict) and x.get("i") is not None:
                items[int(x["i"])] = items.get(int(x["i"]), 0) + int(x.get("q") or 1)
        coin = getattr(r, "coin", None)
        coin = float(coin) if isinstance(coin, (int, float)) and not pd.isna(coin) and coin > 0 else 0.0
        value = sum(q * _loot_value(view, meta, cut, cache, i) for i, q in items.items()) + coin
        units = sum(q for i, q in items.items() if i not in scarce_ids)
        by_act.setdefault(r.src, []).append({"t": float(r.t), "c": getattr(r, "c", None), "zone": text(getattr(r, "zone", "")),
                                             "items": items, "units": units, "value": value, "lvl": getattr(r, "lvl", None)})
    for act, rows in by_act.items():
        sessions = _sessions(rows)
        for s in sessions:
            s["units"] = sum(w["units"] for w in s["rows"])
            s["value"] = sum(w["value"] for w in s["rows"])
        a = _summary(sessions, rng)
        a["name"] = ACTIVITIES[act]
        a["enough"] = a["sessions"] >= MIN_SESSIONS
        zones: dict[str, list[dict]] = {}
        for s in sessions:
            zones.setdefault(s["zone"], []).append(s)
        a["zones"] = sorted(({"zone": z or None, **_summary(ss, rng)} for z, ss in zones.items()), key=lambda z: -z["nodes"])
        last = max(w["t"] for w in rows)
        a["last"] = datetime.fromtimestamp(last, tz=timezone.utc).isoformat(timespec="minutes")
        out["activities"][act] = a
        out["windows"] += a["nodes"]
        for sc in scarce:            # each scarce material: its drop rate over the windows that could have held it
            per = [(sum(1 for w in s["rows"] if _eligible(sc, act, set(w["items"]), w["lvl"])),
                    sum(1 for w in s["rows"] if _eligible(sc, act, set(w["items"]), w["lvl"]) and sc["item"] in w["items"]))
                   for s in sessions]
            per = [p for p in per if p[0] > 0]
            if not per:
                continue
            elig, drops = sum(p[0] for p in per), sum(p[1] for p in per)
            out["scarce"].append({"name": sc["name"], "item": sc["item"], "activity": act, "windows": elig, "drops": drops,
                                  "rate": round(drops / elig, 4), "range": _ratio_range([p[1] for p in per], [p[0] for p in per], rng),
                                  "assumed": sc.get("rate"), "sessions": len(per), "enough": len(per) >= MIN_SESSIONS})
    for (act, key), field in ASSUMED.items():
        a = out["activities"].get(act) or {}
        rng_key = {"per10": "per10_range", "units_per_node": "units_range"}[key]
        out["compare"].append({"activity": act, "field": field, "assumed": y.get(field), "measured": a.get(key),
                               "range": a.get(rng_key), "sessions": a.get("sessions", 0), "enough": bool(a.get("enough"))})
    for c in out["compare"] + out["scarce"]:
        lo_hi, assumed = c.get("range"), c.get("assumed")
        c["differs"] = bool(lo_hi and assumed is not None and not lo_hi[0] <= float(assumed) <= lo_hi[1])
    return out


def build(settings, view, fc, meta, recipes, craft, book, synced_profs: set[str], events: dict[str, str],
          inv: dict | None = None, cfg: dict | None = None, now: datetime | None = None,
          raid_day: datetime | None = None, log: pd.DataFrame | None = None, loot: pd.DataFrame | None = None) -> dict:
    """`log`: the owner's event log (ledger.load_events); its fishing catches measure his own waters and pace.
    `loot`: his loot log (ledger.load_income(store, "loot")); `yields` shows what it measures beside the assumed
    yields, for display only."""
    profs = owner_professions(settings, synced_profs)
    reach = owner_reach(settings, inv)
    known = known_recipes(inv)
    cut = float(settings.get("game.fees.faction_cut", 0.05))
    goals = settings.get("capital.reserve_goals", []) or []
    saving = any(g.get("reserve") and not g.get("done") for g in goals)
    level = max((int(ch.get("level") or 0) for ch in ((inv or {}).get("chars") or {}).values()), default=0) or None
    products = {int(r["crafted_item"]) for r in recipes or [] if r.get("crafted_item")}
    gather = gather_list(view, fc, meta, products, profs["gather"], events, cut, int(settings.get("owner.farm_list_size", 6)),
                         reach, cfg, saving, now, level)
    crafts = craft_list(craft, profs["craft"], int(settings.get("owner.craft_list_size", 5)), reach, known,
                        require_known=bool(known))
    cook = cook_or_sell(view, recipes or [], book, meta, profs["craft"], cut,
                        gather_profs=profs["gather"], reach=reach, known=known) if book is not None else []
    loops = best_loops(cfg or {}, view, meta, profs["gather"], reach, level, cut)
    nxt = next_unlocks(view, fc, meta, products, craft, profs, events, cut, reach, gather, crafts)
    catches = catch_stats(log, now)
    return {
        "professions": profs,
        "reach": reach,
        "saving": saving,
        "gather": gather,
        "loops": loops,
        "fishing": fishing_plan(cfg or {}, view, meta, profs["gather"], reach, level, cut, now, raid_day, cook, loops,
                                catches, settings.get("owner.walk_minutes"), settings.get("owner.flight_paths")),
        "yields": yield_stats(loot, view, meta, cfg or {}, cut, now, catches=catches),
        "cook_or_sell": cook,
        "crafts": crafts,
        "to_learn": recipes_to_learn(craft, profs["craft"], reach, known, meta=meta),
        "unsynced": unsynced_professions(profs["craft"], known) if known else [],
        "next": nxt,
        "training": training_prompts(inv, cfg or {}, nxt, reach, leaving(settings) | holding(settings, level)),
        "bountiful_harvest": ((cfg or {}).get("bountiful_harvest") or {}).get("text"),
        # the last step is a saving rule for the first mount: gone once no reserve goal is open (riding, Dec 12)
        "storage": {"steps": STORAGE_STEPS if saving else STORAGE_STEPS[:-1], "source": STORAGE_SOURCE},
    }


def next_unlocks(view, fc, meta, products, craft, profs, events, cut, reach, gather, crafts, skill_step: int = 50,
                 level_step: int = 8, per_prof: int = 2) -> dict[str, list[dict]]:
    """What a bit more skill (or a few levels) would open up, per profession with a known reach: the best items or
    recipes just out of reach. Shows whether leveling a profession is worth the time."""
    out: dict[str, list[dict]] = {}
    ahead = {p: {**r, "skill": (r["skill"] + skill_step) if r.get("skill") is not None else None,
                 "level": (r["level"] + level_step) if r.get("level") is not None else None}
             for p, r in (reach or {}).items()}
    known_g = [p for p in profs["gather"] if p in (reach or {})]
    if known_g:
        later = gather_list(view, fc, meta, products, known_g, events, cut, 50, ahead)
        for p in known_g:
            rows = []
            for x in later.get(p, []):
                skill_need, zone = gather_need(p, x["item"], meta.get(x["item"]) or {})
                if reachable(p, skill_need, zone, reach[p]) is not False:
                    continue
                have = reach[p]
                short_skill = have.get("skill") is not None and skill_need is not None and have["skill"] < skill_need
                short_level = (have.get("level") is not None and zone is not None
                               and zone > have["level"] + LEVEL_MARGIN.get(p, 5))
                x = dict(x)
                x["needs_skill"] = skill_need if short_skill else None
                x["needs_level"] = zone if short_level else None
                x["needs"] = " and ".join(b for b in (f"{p} {skill_need}" if short_skill else "",
                                                      f"level {zone} zones" if short_level else "") if b) or x.get("needs")
                rows.append(x)
                if len(rows) >= per_prof:
                    break
            if rows:
                out[p] = rows
    known_c = [p for p in profs["craft"] if (reach or {}).get(p, {}).get("skill") is not None]
    if known_c and craft is not None and not craft.empty:
        later = craft_list(craft, known_c, 50, ahead, None)  # recipes not learned yet are the point here
        for p in known_c:
            have = {x["recipe"] for x in crafts.get(p, [])}
            rows = [x for x in later.get(p, []) if x["recipe"] not in have and (x.get("skill") or 0) > reach[p]["skill"]]
            if rows:
                out[p] = rows[:per_prof]
    return out


def reconcile_spikes(farm: dict, alerts: list[dict], meta: dict[int, dict]) -> None:
    """Spike alerts on things the owner gathers become farming calls, and one item never gets two opposite calls:
    when today's spike meets a forecast that says hold for an event, both say the same thing, sell half now and
    hold half (a forecast built on top of a one-day spike tends to run high)."""
    gp = set((farm.get("professions") or {}).get("gather") or [])
    rows = {r["item"]: r for rs in (farm.get("gather") or {}).values() for r in rs}
    for a in alerts:
        if a.get("type") != "spike" or not a.get("item"):
            continue
        item = int(a["item"])
        m = meta.get(item) or {}
        prof = _gather_profession(item, m.get("name") or "", m, set())
        if prof not in gp:
            continue
        ratio = (a.get("numbers") or {}).get("ratio")
        spiked = f"Spiked to {ratio:.1f}x its 7-day level today." if ratio else "Spiked today."
        held = float((a.get("numbers") or {}).get("held") or 0) > 0
        if (a.get("numbers") or {}).get("reset"):
            # one seller bought the cheap supply and relisted it: others undercut within hours (Wild Steelbloom, Nov
            # 28: 6s 80c to 1s in two hours), so it is no reason to farm, and the farm list's advice stands
            a["action"] = (f"You gather this ({prof}), but this is one seller's price and others usually undercut it "
                           f"within hours: don't farm for it.{' Sell what you have now at the lowest.' if held else ''}")
            for lp in farm.get("loops") or []:
                if any(int(x.get("item") or 0) == item for x in lp.get("items") or []) and "relist" not in lp.get("detail", ""):
                    lp["detail"] = (f"{lp.get('detail', '')} {m.get('name') or 'It'} is at one seller's relist today; "
                                    "the estimate counts it at its usual price.").strip()
            continue
        # with none in his bags "sell about half of what you have" is no instruction: say what to do with what he picks
        half = "Sell about half of what you have now and" if held else "Sell about half of what you pick the same day and"
        # a loop priced at a spike says so: its gold per 10 minutes holds only while the spike does
        for lp in farm.get("loops") or []:
            if any(int(x.get("item") or 0) == item for x in lp.get("items") or []) and "spike" not in lp.get("detail", ""):
                lp["detail"] = (f"{lp.get('detail', '')} {m.get('name') or 'It'} is priced at today's spike"
                                f"{f' ({ratio:.1f}x its 7-day level)' if ratio else ''}: post what you pick the same day.").strip()
        r = rows.get(item)
        if r is not None and float((a.get("numbers") or {}).get("min") or 0) >= 50:
            a["gathered"] = True          # on your farm list and worth farming for: a headline, not a quiet line
        if r is not None and r.get("advice") == "hold" and r.get("hold"):
            h = r["hold"]
            rest = (f"hold the rest for {h['event']} (forecast {h['gain']:+.0%} around {h['when']}, though a forecast that "
                    "starts from a spike tends to run high).")
            a["action"] = f"You gather this ({prof}). {half} {rest}"
            r["advice"], r["why"] = "split", f"{spiked} Sell half now and {rest}"
        elif r is not None and r.get("advice") == "rising":
            a["action"] = (f"You gather this ({prof}). {half} keep farming while it lasts; most spikes lose half their price "
                           "within three hours.")
            r["advice"], r["why"] = "split", f"{spiked} Sell half now and keep farming while it lasts."
        elif r is not None:   # only what's on your farm list (your skill, your level): not every leather there is
            a["action"] = (f"You can gather this ({prof}): {'sell what you have now and ' if held else ''}farm more while "
                           "the price lasts; most spikes lose half their price within three hours.")

