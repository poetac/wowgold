"""The main's character sheet, read from the addon sync, for the coach page's "Character" section.

Goblin Ledger 0.4.0 (addon/WowGold/Character.lua) records what he wears, his talents and his currencies; earlier
versions already recorded level, profession skills and reputations (ledger._merge_char keeps them in
ledger/inventory.json). This module reads them so the coach says what it knows instead of asking him:

- the addon version that wrote the newest upload, and the one step to update when it is older than the repository's;
- gear: per slot what he wears and its healing bonus (the tooltip's number, else config/gear.yaml's), worn-out pieces,
  and, when config/gear.yaml lists healing items, the upgrades he can wear at his level: per slot, the best listed item
  against what he wears, the biggest healing gain first;
- talents: points per tree and points unspent;
- reputation: Undercity to Honored (the epic mount costs 900g there instead of 1,000g) and the supply faction Merchant's
  Favor goes with (Durotar Supply and Logistics), standing and the points to the next one;
- Merchant's Favor (currency 3402): the balance and what it buys;
- professions: the next rank to train (farming.training_prompts, config/gathering.yaml's ranks).

Read only: nothing here sends, buys or clicks anything. Missing data says "unknown" or "not synced yet".
"""

from __future__ import annotations

import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import yaml

from . import farming
from . import gear as healgear

# inventory slot -> gear.yaml slot (11/12 rings and 13/14 trinkets share one; 16 main hand or staff is `weapon`)
SLOT_NAMES = {1: "head", 2: "neck", 3: "shoulder", 15: "back", 5: "chest", 9: "wrist", 10: "hands", 6: "waist",
              7: "legs", 8: "feet", 11: "ring", 12: "ring", 13: "trinket", 14: "trinket", 16: "weapon", 17: "off-hand",
              18: "wand"}
SLOT_ORDER = [1, 2, 3, 15, 5, 9, 10, 6, 7, 8, 11, 12, 13, 14, 16, 17, 18]
WORN_OUT = 0.25          # durability at or under this share: repair before the next dungeon
MAX_UPGRADES = 6

STANDINGS = {1: "Hated", 2: "Hostile", 3: "Unfriendly", 4: "Neutral", 5: "Friendly", 6: "Honored", 7: "Revered",
             8: "Exalted"}
# absolute reputation where each standing starts (the client's barValue: Neutral 0, Friendly 3,000, ...)
STANDING_AT = {4: 0, 5: 3000, 6: 9000, 7: 21000, 8: 42000}
UNDERCITY = 68
SUPPLY_FACTION = "Durotar Supply and Logistics"     # the Horde supply-crate camp, west of the Crossroads

MERCHANTS_FAVOR = "3402"
# What Merchant's Favor buys (warcraft.wiki.gg "Merchant's Favor", read Dec 14, 2026); recipes vary and are left out.
FAVOR_BUYS = [(200, "the Durotar Supply and Logistics tabard"), (1000, "a profession title"),
              (1200, "an Advertising License Application"), (1500, "a Packmule Treat"),
              (6000, "Reins of the Pack Kodo (a mount)")]
FAVOR_SOURCE = "https://warcraft.wiki.gg/wiki/Merchant%27s_Favor"

ADDON_FALLBACK = "0.4.0"


def addon_version(repo: Path) -> str:
    """The version in the repository's addon (WowGold.lua `WG.version`): what install-sync.ps1 installs."""
    try:
        m = re.search(r'WG\.version\s*=\s*"([\d.]+)"', (repo / "addon" / "WowGold" / "WowGold.lua").read_text("utf-8"))
        return m.group(1) if m else ADDON_FALLBACK
    except OSError:
        return ADDON_FALLBACK


def _ver(v: str | None) -> tuple[int, ...]:
    try:
        return tuple(int(x) for x in str(v).split("."))
    except ValueError:
        return ()


def main_char(inv: dict) -> dict | None:
    """The highest-level synced character (the coach's main)."""
    chars = [c for c in ((inv or {}).get("chars") or {}).values() if isinstance(c, dict)]
    if not chars:
        return None
    return max(chars, key=lambda c: (int(c.get("level") or 0) if isinstance(c.get("level"), (int, float)) else 0))


def load_gear_items(path: Path) -> list[dict]:
    """config/gear.yaml's healing items (item, slot, healing, use_at, get, where); [] when the file is absent."""
    try:
        raw = yaml.safe_load(Path(path).read_text(encoding="utf-8")) or {}
    except (OSError, yaml.YAMLError):
        return []
    out = []
    for x in raw.get("items") or []:
        try:
            out.append({"item": str(x["item"]), "slot": str(x["slot"]), "healing": int(x["healing"]),
                        "use_at": int(x["use_at"]), "get": str(x.get("get") or ""), "where": str(x.get("where") or ""),
                        "score": healgear.score_of(int(x["healing"]), int(x.get("spi") or 0), int(x.get("int") or 0),
                                                   int(x.get("mp5") or 0))})
        except (KeyError, TypeError, ValueError):
            continue
    return out


def load_worn_points(path: Path) -> dict[str, float]:
    """config/gear.yaml's `worn_points`: boss-fight scores of worn pieces that are no upgrade candidates."""
    try:
        raw = (yaml.safe_load(Path(path).read_text(encoding="utf-8")) or {}).get("worn_points") or {}
        return {str(k): float(v) for k, v in raw.items()}
    except (OSError, yaml.YAMLError, AttributeError, TypeError, ValueError):
        return {}


def _day(t) -> str | None:
    if not isinstance(t, (int, float)) or t <= 0:
        return None
    d = datetime.fromtimestamp(t, timezone.utc)
    return f"{d:%b} {d.day}"


def gear(ch: dict, items: list[dict], worn_points: dict[str, float] | None = None) -> dict[str, Any]:
    """What he wears and the upgrades config/gear.yaml lists for his level.

    Upgrades rank by the boss-fight score (gear.score: healing plus Spirit, Intellect and mp5 at their weights), not by
    healing alone, which put greens over the Spirit pieces he wears (owner, Dec 28: one set, judged on boss fights). A
    worn piece the file doesn't list has only its healing number, so it is marked. Auction house pieces are left to the
    "Healing gear" section, which prices them."""
    raw = ch.get("gear") if isinstance(ch.get("gear"), dict) else {}
    by_name = {i["item"]: i["healing"] for i in items}
    by_score = {**(worn_points or {}), **{i["item"]: i["score"] for i in items}}
    worn = []
    for slot in SLOT_ORDER:
        g = raw.get(str(slot))
        if not isinstance(g, dict):
            worn.append({"slot": slot, "kind": SLOT_NAMES[slot], "name": None, "healing": 0, "score": 0, "scored": True})
            continue
        h = g.get("healing")
        if h is None:
            h = by_name.get(g.get("name") or "")
        dur = (g["dur"] / g["dur_max"]) if g.get("dur_max") and g.get("dur") is not None else None
        worn.append({"slot": slot, "kind": SLOT_NAMES[slot], "name": g.get("name") or f"item {g.get('item')}",
                     "healing": h, "dur": dur, "score": by_score.get(g.get("name") or "", h or 0),
                     "scored": g.get("name") in by_score})
    r: dict[str, Any] = {"synced": bool(raw), "at": _day(ch.get("gearAt")), "worn": worn, "upgrades": [],
                         "worn_out": [w for w in worn if w.get("dur") is not None and w["dur"] <= WORN_OUT]}
    known = [w["healing"] for w in worn if w["name"] and w["healing"] is not None]
    r["healing"] = sum(known) if known else None
    r["unknown"] = [w for w in worn if w["name"] and w["healing"] is None]
    level = ch.get("level")
    if not raw or not items or not isinstance(level, (int, float)):
        return r
    names = {w["name"] for w in worn if w["name"]}
    # `get: craft` pieces are his own Tailoring's (they bind on pickup): only for a main who is a tailor
    tailor = any(isinstance(p, dict) and p.get("name") == "Tailoring" for p in (ch.get("professions") or []))
    items = [i for i in items if i["get"] != "ah" and (tailor or i["get"] != "craft")]
    two_hand = bool(raw.get("16")) and not raw.get("17")   # a staff in both hands: no off-hand to fill
    for kind in dict.fromkeys(SLOT_NAMES.values()):
        if kind == "off-hand" and two_hand:
            continue
        mine = sorted((w for w in worn if w["kind"] == kind), key=lambda w: w["score"])
        cand = sorted((i for i in items if i["slot"] == kind and i["use_at"] <= level and i["item"] not in names),
                      key=lambda i: (-i["score"], i["use_at"]))
        for w, it in zip(mine, cand):     # the weakest worn piece against the best listed one, then the next pair
            gain = round(it["score"] - w["score"])
            if gain > 0:
                r["upgrades"].append({"kind": kind, "worn": w["name"], "worn_score": w["score"],
                                      "scored": w["scored"], "item": it, "gain": gain})
    r["upgrades"].sort(key=lambda u: -u["gain"])
    return r


def talents(ch: dict) -> dict | None:
    t = ch.get("talents")
    if not isinstance(t, dict) or not t.get("trees"):
        return None
    return {"trees": [(x["name"], x["points"]) for x in t["trees"]], "free": t.get("free"), "at": _day(ch.get("talentsAt"))}


def _standing(r: dict) -> dict:
    s, v = int(r.get("standing") or 0), int(r.get("value") or 0)
    nxt = STANDING_AT.get(s + 1)
    return {"name": r.get("name"), "standing": STANDINGS.get(s, str(s)), "s": s, "value": v,
            "next": STANDINGS.get(s + 1), "to_next": (nxt - v) if nxt is not None and nxt > v else None,
            "to_honored": max(0, STANDING_AT[6] - v)}


def reputation(ch: dict) -> dict:
    reps = ch.get("reps") if isinstance(ch.get("reps"), dict) else {}
    uc = reps.get(str(UNDERCITY))
    sup = next((r for r in reps.values() if isinstance(r, dict) and r.get("name") == SUPPLY_FACTION), None)
    return {"synced": bool(reps), "undercity": _standing(uc) if isinstance(uc, dict) else None,
            "supply": _standing(sup) if isinstance(sup, dict) else None}


def favor(ch: dict) -> dict | None:
    cur = ch.get("currency") if isinstance(ch.get("currency"), dict) else None
    if cur is None:
        return None
    q = int((cur.get(MERCHANTS_FAVOR) or {}).get("quantity") or 0)
    return {"have": q, "can": [(c, w) for c, w in FAVOR_BUYS if c <= q],
            "next": next(((c, w) for c, w in FAVOR_BUYS if c > q), None)}


def build(inv: dict, repo: Path, config_dir: Path, settings=None) -> dict[str, Any]:
    """Everything the section says, from the inventory and two config files."""
    ch = main_char(inv)
    r: dict[str, Any] = {"addon_have": (inv or {}).get("addon_version"), "addon_repo": addon_version(repo),
                         "char": None}
    have = r["addon_have"]
    r["addon_old"] = (have is not None and _ver(have) < _ver(r["addon_repo"])) or (have is None and ch is not None
                                                                                    and not ch.get("sheetApi"))
    if ch is None:
        return r
    r["char"] = {"name": ch.get("name"), "level": ch.get("level")}
    r["gear"] = gear(ch, load_gear_items(Path(config_dir) / "gear.yaml"),
                     load_worn_points(Path(config_dir) / "gear.yaml"))
    r["talents"] = talents(ch)
    r["rep"] = reputation(ch)
    r["favor"] = favor(ch)
    r["api"] = ch.get("sheetApi") or {}
    try:
        cfg = yaml.safe_load((Path(config_dir) / "gathering.yaml").read_text(encoding="utf-8")) or {}
    except (OSError, yaml.YAMLError):
        cfg = {}
    main_inv = {"chars": {"main": ch}}
    skip = farming.leaving(settings) | farming.holding(settings, ch.get("level"))     # dropped, or waiting for 60
    r["training"] = [t["text"] for t in farming.training_prompts(main_inv, cfg, skip=skip)]
    return r


def lines(r: dict[str, Any]) -> list[str]:
    """The coach's "Character" lines (markdown)."""
    out = []
    if r.get("addon_old"):
        have = r.get("addon_have") or "older than 0.4.0"
        out.append(f"- **Update Goblin Ledger** (yours: {have}; current: {r['addon_repo']}): on the Mac, in the wowgold "
                   "folder, run `git pull && bash mac/install.sh`; on the PC, `powershell -ExecutionPolicy Bypass "
                   "-File windows\\install-sync.ps1` (it pulls the new version first). Then type `/reload` in game."
                   # the character sheet came with 0.4.0: a later update has nothing new to show here (Dec 16)
                   + (" Gear, talents, reputations and Merchant's Favor show here after your next sync."
                      if _ver(r.get("addon_have")) < (0, 4, 0) else ""))
    ch = r.get("char")
    if ch is None:
        return out + ["- No character synced yet."]
    gr = r["gear"]
    if not gr["synced"]:
        why = f" (the client said: {r['api'].get('gear')})" if r["api"].get("gear") else ""
        out.append(f"- Gear: not synced yet{why}.")
    else:
        tot = f"+{gr['healing']} healing from what the addon could read" if gr["healing"] is not None else "healing unknown"
        unk = f"; {len(gr['unknown'])} piece(s) with no healing number" if gr["unknown"] else ""
        out.append(f"- **Gear** ({gr['at'] or 'unknown'}): {tot}{unk}.")
        empty = [w["kind"] for w in gr["worn"] if not w["name"]]
        if empty:
            out.append(f"  - Empty: {', '.join(dict.fromkeys(empty))}.")
        for w in gr["worn_out"]:
            out.append(f"  - {w['name']} ({w['kind']}) is at {w['dur']:.0%} durability: repair before the next dungeon.")
        if gr["upgrades"]:
            out.append("  - Free upgrades you can wear now, by boss-fight score (the slot plan is research/priest/preraid-path.md):")
            for u in gr["upgrades"][:MAX_UPGRADES]:
                it = u["item"]
                was = (f"{u['worn']} ({u['worn_score']:.0f}{'' if u['scored'] else ', healing only'})" if u["worn"]
                       else "nothing")
                out.append(f"    - {u['kind']}: {it['item']} ({it['score']:.0f}) instead of {was}, **+{u['gain']}**: "
                           f"{it['get']}, {it['where']}")
        elif r["gear"]["worn"] and r["gear"]["healing"] is not None:
            out.append("  - No listed upgrade for your level (or no config/gear.yaml).")
    t = r.get("talents")
    if t:
        trees = " / ".join(f"{n} {p}" for n, p in t["trees"])
        free = t.get("free")
        out.append(f"- **Talents** ({t['at'] or 'unknown'}): {trees}"
                   + (f"; **{free} point{'s' if free != 1 else ''} unspent**" if free else "") + ".")
    else:
        why = f" (the client said: {r['api'].get('talents')})" if r["api"].get("talents") else ""
        out.append(f"- Talents: not synced yet{why}.")
    rep = r["rep"]
    uc = rep["undercity"]
    if uc:
        tail = ("Honored or better: the epic mount is 900g" if uc["s"] >= 6
                else f"{uc['to_honored']:,} to Honored (the epic mount is 900g there instead of 1,000g)")
        out.append(f"- **Undercity**: {uc['standing']} ({uc['value']:,}); {tail}.")
    elif not rep["synced"]:
        out.append("- Reputation: not synced yet.")
    sup = rep["supply"]
    if sup:
        nxt = f", {sup['to_next']:,} to {sup['next']}" if sup["to_next"] else ""
        out.append(f"- {SUPPLY_FACTION}: {sup['standing']}{nxt}.")
    fv = r.get("favor")
    if fv is not None:
        can = "; enough for " + ", ".join(w for _, w in fv["can"][-2:]) if fv["can"] else ""
        nxt = f"; next: {fv['next'][1]} at {fv['next'][0]:,}" if fv["next"] else ""
        out.append(f"- **Merchant's Favor**: {fv['have']:,}{can}{nxt}.")
    for t in r.get("training") or []:
        out.append(f"- {t}")
    return out
