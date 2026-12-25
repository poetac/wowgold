"""What class training costs, from the trainer's own window.

Goblin Ledger 0.10.0 (Trainer.lua) reads the list a trainer's window shows when he opens it: each spell or recipe,
its rank, the level it needs, its price, and whether he can learn it now. The sync carries it into
`ledger/inventory.json` (`chars.<key>.trainers`, cleaned in `ledger._merge_char`). This module turns the class
trainer's last reading into a bill: what is waiting now, and what each level ahead costs to 60.

Why: the Dec 18 gold plan carries "class training 48-60 ~60g" as an estimate between 40g and 110g, the widest
number in it. One visit to the class trainer with "Unavailable" ticked replaces it with his own trainer's prices
(his reputation discount included, as of the visit).

    wowgold training            the bill for every character that has opened a class trainer
"""

from __future__ import annotations

from datetime import datetime, timezone

from . import money

CAP = 60
CLASS_MIN = 8          # a trainer that is not a profession's, with at least this many lines, is the class trainer
STATUS = {"a": "available", "u": "unavailable", "d": "known"}


def _num(v) -> float | None:
    if isinstance(v, bool) or not isinstance(v, (int, float)) or v != v:
        return None
    return float(v)


def clean_reading(raw) -> dict | None:
    """One trainer's reading as the addon saved it ({at, npc, ts, line, lvl, un, api, s = [{n, r, lv, c, s, x}]})
    into the ledger's words, or None when it is not a reading. A bad line is dropped, never the reading."""
    if not isinstance(raw, dict) or _num(raw.get("at")) is None:
        return None
    rows = raw.get("s")
    rows = list(rows.values()) if isinstance(rows, dict) else rows
    if not isinstance(rows, list):
        return None
    services = []
    for s in rows[:300]:
        if not isinstance(s, dict) or not isinstance(s.get("n"), str) or s.get("s") not in STATUS:
            continue
        row: dict = {"name": s["n"][:60]}
        if isinstance(s.get("r"), str) and s["r"].strip():
            row["rank"] = s["r"][:30]
        lv = _num(s.get("lv"))
        if lv is not None and 0 < lv <= 100:
            row["level"] = int(lv)
        cost = _num(s.get("c"))
        row["cost"] = int(cost) if cost is not None and cost >= 0 else 0
        row["status"] = STATUS[s["s"]]
        if s.get("x") is True:
            row["locked"] = True
        services.append(row)
    if not services:
        return None
    out: dict = {"at": _num(raw["at"]), "npc": str(raw.get("npc") or "trainer")[:60], "services": services}
    if raw.get("ts") is True:
        out["profession"] = True
        if isinstance(raw.get("line"), str) and raw["line"].strip():
            out["line"] = raw["line"][:40]
    if _num(raw.get("lvl")) is not None:
        out["level"] = int(raw["lvl"])
    if isinstance(raw.get("un"), bool):
        out["unavailable_listed"] = raw["un"]
    if isinstance(raw.get("api"), str):
        out["api"] = raw["api"][:20]
    return out


def merge(merged: dict, raw) -> None:
    """The character's trainers from one upload into its merged entry: the newer reading of each trainer wins."""
    if not isinstance(raw, dict):
        return
    have = merged.get("trainers") if isinstance(merged.get("trainers"), dict) else {}
    for name, reading in raw.items():
        r = clean_reading(reading)
        if r is None:
            continue
        key = str(name)[:60]
        if r["at"] >= (_num((have.get(key) or {}).get("at")) or 0):
            have[key] = r
    if have:
        merged["trainers"] = have


def class_reading(ch: dict) -> dict | None:
    """The class trainer's newest reading: not a profession's, and a real list (a riding trainer has a line or two)."""
    best = None
    for r in ((ch or {}).get("trainers") or {}).values():
        if not isinstance(r, dict) or r.get("profession") or len(r.get("services") or []) < CLASS_MIN:
            continue
        if best is None or (r.get("at") or 0) > (best.get("at") or 0):
            best = r
    return best


def bill(ch: dict, level: int | None = None, target: int = CAP) -> dict | None:
    """{trainer, at, read_level, level, now {n, cost}, ahead {n, cost}, by_level [{level, n, cost}], locked,
    complete}, or None before a class trainer was read. `now` is what he can learn at `level` (his level today:
    what was ahead at the reading and has since come due counts); `ahead` runs to `target`. `locked` counts later
    ranks of talents he doesn't have, left out. `complete` is False when the window hid what he can't learn yet."""
    r = class_reading(ch)
    if r is None:
        return None
    level = int(level if level is not None else (ch.get("level") or r.get("level") or 0))
    now, ahead, locked, by = {"n": 0, "cost": 0}, {"n": 0, "cost": 0}, 0, {}
    for s in r["services"]:
        if s["status"] == "known":
            continue
        if s.get("locked"):
            locked += 1
            continue
        lv = int(s.get("level") or 0)
        if s["status"] == "available" or lv <= level:
            now["n"] += 1
            now["cost"] += s["cost"]
        elif lv <= target:
            ahead["n"] += 1
            ahead["cost"] += s["cost"]
            row = by.setdefault(lv, {"level": lv, "n": 0, "cost": 0})
            row["n"] += 1
            row["cost"] += s["cost"]
    return {"trainer": r["npc"], "at": r["at"], "read_level": r.get("level"), "level": level, "now": now,
            "ahead": ahead, "by_level": [by[k] for k in sorted(by)], "locked": locked,
            "complete": r.get("unavailable_listed") is not False}


def report(inv: dict) -> str:
    """The bill of every character that has opened a class trainer, as text."""
    out = []
    chars = (inv or {}).get("chars") or {}
    for key in sorted(chars, key=lambda k: -(chars[k].get("level") or 0)):
        ch = chars[key]
        b = bill(ch)
        if b is None:
            continue
        day = datetime.fromtimestamp(b["at"], tz=timezone.utc).strftime("%b %d") if b["at"] else "?"
        out.append(f"{ch.get('name') or key} (level {b['level']}): {b['trainer']}, read {day} at level {b['read_level']}")
        out.append(f"  to learn now: {b['now']['n']} for {money.fmt(b['now']['cost'])}")
        if b["complete"]:
            out.append(f"  to level {CAP}: {b['ahead']['n']} more, {money.fmt(b['ahead']['cost'])}"
                       + (f" ({b['locked']} later ranks of talents he doesn't have left out)" if b["locked"] else ""))
            for row in b["by_level"]:
                out.append(f"    level {row['level']}: {row['n']} for {money.fmt(row['cost'])}")
        else:
            out.append("  the levels ahead were not listed: the window's Unavailable filter was off")
    if not out:
        return ("No class trainer read yet. With Goblin Ledger 0.10.0 or later, open the class trainer's window once "
                "(Unavailable ticked in its filter); the next sync brings the bill.")
    return "\n".join(out)
