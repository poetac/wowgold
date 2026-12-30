"""Healing gear for the main on the way to 60 (config/gear.yaml), kept live for the coach page.

The research of Dec 14, 2026 lists the healing items a Horde priest can reach from level 39 to his first raid and
the healing enchants. `assess()` reads it against his synced level and Enchanting rank and the primary house's prices:

- buy now: the auction house pieces (`get: ah`) he can wear today, the best per slot (two for rings and trinkets),
  priced on the last full day against the median of the last USUAL_DAYS full days; a day at or under CHEAP of that
  median is marked cheap, at or over DEAR of it is marked dear (a spike: wait);
- soon: every item that opens in the next LOOKAHEAD levels, any source;
- enchants: the reagents of each healing enchant priced on the last full day, and whether his rank reaches it.

Items are ranked by a score in healing-power equivalents, not by healing alone (Andrew, Dec 21: "based on real math
not just hearsay"): healing + Spirit, Intellect and mp5 times their weights. One set, judged on boss fights (Andrew,
Dec 28: "i don't want to be swapping gear between 'this is good for bosses' and 'this is good for trash'. i just want
the best overall gear (which will be the one based on boss fights)"): WEIGHTS holds one profile, a 5-minute boss at 60
from the healing model on his own stats and talents (research/priest/README.md section 11; checked against the
published Forever lists in research/priest/preraid-path.md). The Dec 21-25 "dungeon" profile (Spirit 0.25,
Intellect 0.14: mana lasts) is gone: even a 45-second all-out pull empties his pool, and it ranked pure-healing greens
over the Spirit pieces that keep him healing. Stamina and crit are left out (no healing; crit is on few pieces here).

Nothing here buys, posts or sends anything: the page only reads. A name with no price (never listed, or not in the
item table) says so instead of a number.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml

LOOKAHEAD = 5          # levels ahead the "soon" line looks
USUAL_DAYS = 7         # full days behind the "usual" price
CHEAP = 0.80           # today at or under this share of the usual price: cheap today
DEAR = 1.25            # today at or over this share: a spike, wait (the shopping list's 25% rule)
TWO_SLOTS = {"ring", "trinket"}
SLOTS = ["head", "neck", "shoulder", "back", "chest", "wrist", "hands", "waist", "legs", "feet", "ring", "trinket",
         "weapon", "off-hand", "wand"]
GETS = {"ah", "drop", "quest", "vendor", "craft"}
SOON_MAX = 8           # at most this many "soon" items on the page, the biggest score first
C = 10_000
WEIGHTS = {            # healing-power equivalents per point of gear stat (Mental Strength included)
    # Dec 25-26 (research/priest/README.md section 11, heal_model.py on his unbuffed stats): a 5-minute boss at 60 with
    # Prayer of Mending and his Improved Renew 3/3 weighs Spirit 1.06, Intellect 0.63, mp5 2.00 (1% crit 4.2). The
    # Dec 21 weights (2.0 / 1.6 / 5.7) held only without Mending; Dec 25's 1.34 / 0.84 / 2.70 without Improved Renew.
    "boss": {"spi": 1.06, "int": 0.63, "mp5": 2.0},
}


@dataclass(frozen=True)
class Item:
    item: str
    slot: str
    healing: int
    use_at: int
    get: str
    where: str
    extra: str = ""
    int_: int = 0
    spi: int = 0
    mp5: int = 0


@dataclass(frozen=True)
class Enchant:
    name: str
    effect: str
    skill: int
    formula: str
    reagents: tuple[tuple[str, int], ...]


def load(path: Path) -> tuple[list[Item], list[Enchant], list[str]]:
    """(items, enchants, problems). A malformed line is skipped and named in problems, never an error."""
    try:
        raw = yaml.safe_load(Path(path).read_text(encoding="utf-8")) or {}
    except (OSError, yaml.YAMLError) as e:
        return [], [], [f"gear.yaml unreadable: {e}"]
    items, enchants, bad = [], [], []
    for n, x in enumerate(raw.get("items") or []):
        try:
            it = Item(str(x["item"]), str(x["slot"]), int(x["healing"]), int(x["use_at"]), str(x["get"]),
                      str(x.get("where") or ""), str(x.get("extra") or ""),
                      int(x.get("int") or 0), int(x.get("spi") or 0), int(x.get("mp5") or 0))
        except (KeyError, TypeError, ValueError):
            bad.append(f"item {n + 1}: needs item, slot, healing, use_at, get")
            continue
        if it.slot not in SLOTS or it.get not in GETS:
            bad.append(f"{it.item}: slot {it.slot!r} or get {it.get!r} unknown")
            continue
        items.append(it)
    for n, x in enumerate(raw.get("enchants") or []):
        try:
            rg = tuple((str(k), int(v)) for k, v in (x.get("reagents") or {}).items())
            enchants.append(Enchant(str(x["name"]), str(x.get("effect") or ""), int(x["skill"]),
                                    str(x.get("formula") or ""), rg))
        except (KeyError, TypeError, ValueError, AttributeError):
            bad.append(f"enchant {n + 1}: needs name, skill, reagents")
    return items, enchants, bad


def profile(level: int | None) -> str:
    """The weights that rank picks: one set at every level, judged on boss fights (Andrew, Dec 28)."""
    return "boss"


def score(it: Item, prof: str = "boss") -> float:
    """The item in healing-power equivalents under a WEIGHTS profile."""
    return score_of(it.healing, it.spi, it.int_, it.mp5, prof)


def score_of(healing: float, spi: float, int_: float, mp5: float, prof: str = "boss") -> float:
    """The same score from bare stats (character.py reads the file its own way)."""
    w = WEIGHTS[prof]
    return healing + w["spi"] * spi + w["int"] * int_ + w["mp5"] * mp5


def stats(it: Item) -> str:
    """'+37 healing, +11 Spi' style: the stats the score counts."""
    parts = [f"+{it.healing} healing"]
    parts += [f"+{v} {k}" for k, v in (("Int", it.int_), ("Spi", it.spi)) if v]
    if it.mp5:
        parts.append(f"{it.mp5} mp5")
    return ", ".join(parts)


def best_per_slot(items: list[Item], level: int) -> list[Item]:
    """The best-scoring items per slot wearable at level (two for rings and trinkets), in SLOTS order."""
    out = []
    prof = profile(level)
    for s in SLOTS:
        cand = sorted((i for i in items if i.slot == s and i.use_at <= level),
                      key=lambda i: (-score(i, prof), i.use_at))
        out += cand[:2 if s in TWO_SLOTS else 1]
    return out


def assess(items: list[Item], enchants: list[Enchant], level: int | None, rank: int | None,
           price, usual, tailor: bool = False) -> dict[str, Any]:
    """price(name) -> copper on the last full day or None; usual(name) -> the USUAL_DAYS median or None.

    His own Tailoring pieces (`get: craft`) bind on pickup: they are listed only when he is a tailor."""
    r: dict[str, Any] = {"level": level, "rank": rank, "buy": [], "soon": [], "enchants": [],
                         "profile": profile(level)}
    if level is None:
        return r
    items = [i for i in items if tailor or i.get != "craft"]
    for it in best_per_slot([i for i in items if i.get == "ah"], level):
        p, u = price(it.item), usual(it.item)
        tag = None
        if p is not None and u:
            tag = "cheap" if p <= CHEAP * u else "dear" if p >= DEAR * u else None
        r["buy"].append({"item": it, "price": p, "usual": u, "tag": tag})
    soon = [i for i in items if level < i.use_at <= level + LOOKAHEAD]
    soon.sort(key=lambda i: (-score(i, "boss"), i.use_at))
    r["soon_more"] = max(0, len(soon) - SOON_MAX)
    for it in sorted(soon[:SOON_MAX], key=lambda i: (i.use_at, -i.healing)):
        r["soon"].append({"item": it, "price": price(it.item) if it.get == "ah" else None})
    for e in enchants:
        costs = [(n, q, price(n)) for n, q in e.reagents]
        missing = [n for n, _, p in costs if p is None]
        total = None if missing or not costs else sum(q * p for _, q, p in costs)
        r["enchants"].append({"enchant": e, "cost": total, "missing": missing,
                              "ready": rank is not None and rank >= e.skill})
    return r


def _g(c: float | None) -> str:
    if c is None:
        return "not listed"
    v = c / C
    return f"{v:.2f}g" if v < 1 else f"{v:.1f}g"


def lines(r: dict[str, Any]) -> list[str]:
    """The coach's "Healing gear" lines (markdown), from assess()."""
    if r.get("level") is None:
        return ["- Level unknown (no sync): nothing to suggest."]
    out = []
    buy = r["buy"]
    if buy:
        how = "boss-fight weights: one set, no swaps"
        out.append(f"- **Auction house, wearable at {r['level']}** (best per slot by score, {how}; "
                   "check the tooltip before buying):")
        priced = [b for b in buy if b["price"] is not None]
        for b in buy:
            it = b["item"]
            usual = f", usual {_g(b['usual'])}" if b["usual"] is not None and b["price"] is not None else ""
            tag = {"cheap": " **cheap today**", "dear": " dear today: wait"}.get(b["tag"] or "", "")
            sc = score(it, r.get("profile") or "boss")
            worth = f", score {sc:.0f}" if sc != it.healing else ""
            out.append(f"  - {it.slot}: {it.item}, {stats(it)}{worth} (use at {it.use_at}): "
                       f"{_g(b['price'])}{usual}{tag}")
        if priced:
            out.append(f"  - All {len(priced)} priced: {_g(sum(b['price'] for b in priced))}.")
    else:
        out.append(f"- No auction house piece in the plan is wearable at {r['level']} yet.")
    if r["soon"]:
        out.append(f"- **Next {LOOKAHEAD} levels**:")
        for s in r["soon"]:
            it = s["item"]
            cost = f", {_g(s['price'])}" if it.get == "ah" else ""
            ex = f", {it.extra}" if it.extra else ""
            st = stats(it) if (it.int_ or it.spi or it.mp5) else f"+{it.healing}"
            sc = score(it, "boss")
            worth = f", raid score {sc:.0f}" if sc != it.healing else ""
            out.append(f"  - {it.use_at}: {it.item} ({it.slot}, {st}{worth}{ex}): {it.get}, {it.where}{cost}")
        if r.get("soon_more"):
            out.append(f"  - and {r['soon_more']} smaller ones (config/gear.yaml).")
    rk = r.get("rank")
    for e in r["enchants"]:
        en = e["enchant"]
        have = (f"you have {rk}" if rk is not None else "rank unknown")
        state = "ready" if e["ready"] else f"needs Enchanting {en.skill}, {have}"
        cost = _g(e["cost"]) if e["cost"] is not None else "unknown (" + ", ".join(e["missing"]) + " not listed)"
        out.append(f"- Enchant {en.name} ({en.effect}): reagents {cost}; {state}; formula: {en.formula}.")
    return out
