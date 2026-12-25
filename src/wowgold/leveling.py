"""Profession leveling plans priced at today's market.

A route (`config/routes/<profession>.yaml`) lists the steps from skill 1 to a goal recipe, such as Tailoring to
Mooncloth for the owner's Mage. Each run prices the steps still ahead of the character's synced skill: materials at
the auction house's lowest listing, NPC goods (threads, dyes) at the vendor's price, and bolts as the raw cloth they
take. Each crafted piece is sold back to a merchant at the price Forever's client gives (the leveling gear has no
buyers on the auction house), so a plan reports what it buys, what comes back and the net. It also prices the goal:
what one craft nets after its reagents and the AH cut, and how many crafts (and days, given the cooldown) repay the
net cost of the leveling at today's price and at lower prices.

Advice for a human; nothing here buys or crafts anything.
"""

from __future__ import annotations

import math
from pathlib import Path

import pandas as pd

from .config import load_yaml

GOLD = 10_000


def load_routes(folder: Path) -> list[dict]:
    out = []
    for p in sorted(Path(folder).glob("*.yaml")) if Path(folder).exists() else []:
        r = load_yaml(p, {}) or {}
        if r.get("profession") and r.get("steps"):
            r["file"] = p.name
            out.append(r)
    return out


def _price(name: str, ids: dict[str, int], view: pd.DataFrame | None, vendor: dict) -> tuple[float | None, str, int | None]:
    """(copper each, 'vendor'|'ah'|'none', item id). NPC-sold goods use the vendor price; everything else the AH low."""
    iid = ids.get(name.lower())
    if iid is None:
        return None, "none", None
    if str(iid) in vendor:
        return float(vendor[str(iid)]), "vendor", iid
    if view is not None and not view.empty and iid in view.index:
        p = view.loc[iid].get("min")
        if p is not None and not pd.isna(p) and float(p) > 0:
            return float(p), "ah", iid
    return None, "none", iid


def plan(route: dict, skill: int | None, view: pd.DataFrame | None, ids: dict[str, int], vendor: dict,
         cut: float = 0.05, sells: dict[int, int] | None = None) -> dict:
    """Price the rest of a route from `skill` (None: from the start) and the goal craft's payoff.

    `sells`: merchant price (copper) of each crafted piece, from Forever's client only (Classic's differ: Crimson Silk
    Pantaloons sell for 24s on Forever, 40s in Classic). A piece with no known price counts as worth nothing."""
    sells = sells or {}
    start = int(skill or 1)
    bolts = {b: (spec["cloth"], int(spec["qty"])) for b, spec in (route.get("bolts") or {}).items()}

    def unit(name: str) -> tuple[float | None, str, int | None]:
        if name in bolts:  # a bolt costs the cloth it takes
            cloth, k = bolts[name]
            p, src, _ = _price(cloth, ids, view, vendor)
            return (p * k if p is not None else None), src, ids.get(name.lower())
        return _price(name, ids, view, vendor)

    steps, need, made, missing = [], {}, {}, set()
    cum = back_total = 0.0
    for lo, hi, recipe, crafts, mats in route["steps"]:
        lo, hi, crafts = int(lo), int(hi), int(crafts)
        if start >= hi:
            steps.append({"from": lo, "to": hi, "recipe": recipe, "crafts": 0, "cost": 0, "cum": round(cum), "done": True})
            continue
        left = crafts if start <= lo else math.ceil(crafts * (hi - start) / max(hi - lo, 1))
        cost = 0.0
        for m, q in (mats or {}).items():
            p, _, _ = unit(m)
            if p is None:
                missing.add(m)
            elif recipe not in bolts:  # a bolt step's cloth is counted in the steps that use the bolts
                cost += p * float(q) * left
        if recipe in bolts:
            made[recipe] = made.get(recipe, 0) + left
        for m, q in (mats or {}).items():
            need[m] = need.get(m, 0) + float(q) * left
        cum += cost
        back = 0.0 if recipe in bolts else float(sells.get(ids.get(recipe.lower()), 0) or 0) * left
        back_total += back
        steps.append({"from": max(lo, start), "to": hi, "recipe": recipe, "crafts": left, "cost": round(cost),
                      "back": round(back), "cum": round(cum), "done": False, "bolt": recipe in bolts})
    # bolts made on the way feed later steps; any shortfall is made from raw cloth (no skill, same cloth)
    for b, (cloth, k) in bolts.items():
        short = need.pop(b, 0) - made.get(b, 0)
        if short > 0:
            need[cloth] = need.get(cloth, 0) + short * k
    shopping = []
    for m, q in need.items():
        p, src, iid = _price(m, ids, view, vendor)
        shopping.append({"name": m, "item": iid, "qty": int(math.ceil(q)), "price": round(p) if p is not None else None,
                         "src": src, "cost": round(p * q) if p is not None else None})
    shopping.sort(key=lambda r: -(r["cost"] or 0))
    total = round(sum(r["cost"] or 0 for r in shopping))
    net = max(0, total - round(back_total))
    return {
        "profession": route["profession"], "character": route.get("character"),
        "character_label": route.get("character_label"), "skill": skill,
        "skill_known": skill is not None, "from": start, "source": route.get("source"), "url": route.get("url"),
        "facts": list(route.get("facts") or []), "steps": steps, "shopping": shopping, "cost_left": total,
        "back_left": round(back_total), "net_left": net,
        "missing_prices": sorted(missing), "goal": _goal(route.get("goal") or {}, net, ids, view, vendor, cut),
    }


def _goal(goal: dict, cost_left: float, ids, view, vendor, cut: float) -> dict:
    if not goal:
        return {}
    price, _, item = _price(goal.get("product", ""), ids, view, vendor)
    reagents = 0.0
    for m, q in (goal.get("reagents") or {}).items():
        p, _, _ = _price(m, ids, view, vendor)
        reagents += (p or 0.0) * float(q)
    hours = float(goal.get("cooldown_hours") or 24)

    def payoff(p: float | None) -> dict:
        if p is None:
            return {"price": None, "net": None, "crafts": None, "days": None}
        net = p * (1 - cut) - reagents
        crafts = math.ceil(cost_left / net) if net > 0 and cost_left > 0 else (0 if net > 0 else None)
        return {"price": round(p), "net": round(net), "crafts": crafts,
                "days": round(crafts * hours / 24) if crafts is not None else None,
                "per_week": round(net * 168 / hours)}

    scenarios = [payoff(price)] + [payoff(g * GOLD) for g in goal.get("price_scenarios_gold") or []
                                   if price is None or g * GOLD < price]
    return {"skill": goal.get("skill"), "recipe": goal.get("recipe"), "product": goal.get("product"), "item": item,
            "reagent_cost": round(reagents), "cooldown_hours": hours, "scenarios": scenarios}


# trainer ranks (Forever, Icy Veins): going past a rank's cap needs the next rank, which needs this character level
RANKS = ((75, "Journeyman", 10), (150, "Expert", 20), (225, "Artisan", 35))


def blockers(skill: int | None, goal_skill: int | None, char_level: int | None) -> list[dict]:
    """Where the road stops until the character levels up: [{at, rank, level}] for ranks it can't train yet."""
    if not goal_skill or char_level is None:
        return []
    start = int(skill or 1)
    return [{"at": cap, "rank": rank, "level": lvl} for cap, rank, lvl in RANKS
            if start <= cap < goal_skill and char_level < lvl]


def _main_reach(profession: str, inv: dict | None) -> dict | None:
    """The main's own reach for a profession: his highest character's rank in it (skill None when that character has
    not learned it), with `other`, the character who does have it. None when no character is synced."""
    chars = [(k, c) for k, c in ((inv or {}).get("chars") or {}).items() if isinstance(c, dict)]
    if not chars:
        return None

    def rank(c: dict) -> int | None:
        profs = c.get("professions") or []
        for q in (profs.values() if isinstance(profs, dict) else profs):
            if isinstance(q, dict) and q.get("name") == profession and isinstance(q.get("rank"), (int, float)):
                return int(q["rank"])
        return None

    def level(c: dict) -> int | None:
        return int(c["level"]) if isinstance(c.get("level"), (int, float)) else None

    key, main = max(chars, key=lambda kc: level(kc[1]) or 0)
    out = {"skill": rank(main), "level": level(main), "char": main.get("name") or key, "source": "synced"}
    if out["skill"] is None:
        others = [(rank(c), c.get("name") or k, level(c)) for k, c in chars if c is not main and rank(c) is not None]
        if others:
            r, name, lvl = max(others, key=lambda x: x[0])
            out["other"] = {"char": name, "skill": r, "level": lvl}
    return out


def build(routes: list[dict], reach: dict[str, dict], craft_profs: list[str], view, meta: dict[int, dict],
          vendor: dict, cut: float = 0.05, inv: dict | None = None) -> list[dict]:
    """Plans for the routes whose profession the owner has (settings or synced).

    A route written for the main (`character: main`) is priced from the main's own skill once characters are synced
    (`inv`): `reach` holds the best rank on any character, and on Dec 19 that priced the priest's road to Mooncloth
    from the mage's Tailoring 126 and reported the mage's level 16 as what blocks it."""
    ids: dict[str, int] = {}
    for i, m in (meta or {}).items():
        n = (m or {}).get("name")
        if n and n.lower() not in ids:
            ids[n.lower()] = int(i)
    # merchant prices from Forever's own client (its table or his hover), never the Classic dataset's
    sells = {int(i): int(m["sell"]) for i, m in (meta or {}).items()
             if m and m.get("sell") and m.get("sell_source") in ("client-db", "addon")}
    out = []
    for r in routes:
        if r["profession"] not in craft_profs:
            continue
        rr = (reach or {}).get(r["profession"]) or {}
        own = _main_reach(r["profession"], inv) if r.get("character") == "main" else None
        if own is not None:
            rr = own
        p = plan(r, rr.get("skill"), view, ids, vendor, cut, sells)
        p["char_name"] = rr.get("char")
        p["char_level"] = rr.get("level")
        if own is not None:
            p["learned"] = own["skill"] is not None
            if own.get("other"):
                p["other"] = own["other"]
        p["blocked"] = blockers(rr.get("skill"), int((r.get("goal") or {}).get("skill") or 0) or None, rr.get("level"))
        out.append(p)
    return out
