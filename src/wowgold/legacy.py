"""Legacy points and the Explorer sweep, read from the addon sync (`wowgold legacy`).

Goblin Ledger 0.9.2 (addon/WowGold/Character.lua) records, per character: Legacy points (earned on the account, the
points that exist, unspent and spent), every achievement the client lists (done on the account, earned by this
character, the Legacy points it gives, the criteria still open) and how much of each zone's map is uncovered.
ledger._merge_sheet keeps them in ledger/inventory.json as `legacy`, `ach` and `explored`. This module reads them:

- points: earned of the points that exist, unspent and spent on this character;
- challenges: the achievements that give Legacy points, done and open, the open ones with their progress;
- the Explorer sweep: every "Explore <zone>" achievement, earned by this character or not (Explorer needs them all
  on one character), and for an open one the areas still to find;
- zones whose map is still blank (never visited), from the map itself, which works without the achievements.

Read only: nothing here sends, buys or clicks anything. Before the first sync with 0.9.2 it says "not synced yet".
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any

from .character import _day, main_char

EXPLORE = re.compile(r"^Explore (?:the )?(.+)$")
# the three that are made of other achievements, not of areas
EXPLORE_ROLLUPS = {"Azeroth", "Kalimdor", "Eastern Kingdoms"}
MAX_AREAS = 12          # areas named per open zone before "and N more"


def _rows(ch: dict) -> list[dict]:
    ach = ch.get("ach") if isinstance(ch.get("ach"), dict) else {}
    cats = ach.get("cats") or {}
    out = []
    for aid, a in (ach.get("list") or {}).items():
        if isinstance(a, dict) and a.get("name"):
            cat = cats.get(str(a.get("cat"))) or {}
            out.append({**a, "id": int(aid), "category": cat.get("name")})
    return sorted(out, key=lambda a: (a["name"], a["id"]))


def _progress(a: dict) -> str:
    """One open achievement's progress in words: a counted criterion as have/need, else criteria done of all."""
    counted = [m for m in a.get("missing") or [] if m.get("need")]
    if len(a.get("missing") or []) == 1 and counted:
        return f"{counted[0]['have']:,} of {counted[0]['need']:,}"
    k = a.get("criteria")
    return f"{k[0]} of {k[1]}" if k and k[1] else ""


def summary(ch: dict | None) -> dict[str, Any]:
    """What the synced character says about Legacy points, the challenges and the Explorer sweep."""
    ch = ch or {}
    rows = _rows(ch)
    r: dict[str, Any] = {"name": ch.get("name"), "synced": bool(rows or ch.get("legacy") or ch.get("explored")),
                         "points": ch.get("legacy") or {}, "points_at": _day(ch.get("legacyAt")),
                         "ach_at": _day(ch.get("achAt")), "achievements": len(rows),
                         "api": {k: v for k, v in (ch.get("sheetApi") or {}).items() if k in ("legacy", "ach", "explored")}}
    worth = [a for a in rows if a.get("points")]
    r["challenges"] = {"done": [a for a in worth if a["done"]], "open": [a for a in worth if not a["done"]],
                       "points_done": sum(a["points"] for a in worth if a["done"]),
                       "points_open": sum(a["points"] for a in worth if not a["done"])}
    zones, rollups = [], []
    for a in rows:
        m = EXPLORE.match(a["name"])
        if m:
            (rollups if m.group(1) in EXPLORE_ROLLUPS else zones).append({**a, "zone": m.group(1)})
    if not zones:
        # the names are Classic's and retail's; should Forever word them differently, the category still says so
        zones = [{**a, "zone": a["name"]} for a in rows if "explor" in (a.get("category") or "").lower()
                 and not any(a["id"] == x["id"] for x in rollups)]
    r["explorer"] = {"zones": zones, "rollups": rollups,
                     "mine": [z for z in zones if z["done"] and z["mine"]],
                     # done on the account by another character: Explorer wants it on this one too
                     "other": [z for z in zones if z["done"] and not z["mine"]],
                     "open": [z for z in zones if not z["done"]]}
    maps = [{"id": int(k), **v} for k, v in (ch.get("explored") or {}).items() if isinstance(v, dict) and v.get("name")]
    r["maps"] = {"at": _day(ch.get("exploredAt")), "zones": len(maps),
                 "blank": sorted(z["name"] for z in maps if not z.get("areas"))}
    return r


def _areas(z: dict) -> str:
    names = [m["name"] for m in z.get("missing") or []]
    k = z.get("criteria") or [0, 0]
    left = max(k[1] - k[0], len(names))
    if not names:
        return f"{left} areas left" if left else "areas not listed"
    more = left - min(len(names), MAX_AREAS)
    return ", ".join(names[:MAX_AREAS]) + (f" and {more} more" if more > 0 else "")


def render(r: dict[str, Any]) -> str:
    out = [f"# Legacy points and the Explorer sweep: {r.get('name') or 'no character'}", ""]
    if not r["synced"]:
        return "\n".join(out + ["Not synced yet: this needs Goblin Ledger 0.9.2 or newer, a login, and a logout or "
                                "/reload so the game saves it."]) + "\n"
    p = r["points"]
    if p:
        bits = []
        if p.get("earned") is not None:
            bits.append(f"{p['earned']} earned" + (f" of {p['max']}" if p.get("max") else ""))
        if p.get("spent") is not None:
            bits.append(f"{p['spent']} spent and {p.get('unspent', 0)} unspent on this character")
        out.append(f"**Legacy points** ({r['points_at'] or 'no date'}): " + ", ".join(bits) + ".")
    else:
        out.append(f"**Legacy points**: the client gave no answer ({r['api'].get('legacy', 'not read')}).")
    c = r["challenges"]
    out += ["", f"## Challenges ({r['ach_at'] or 'no date'}, {r['achievements']} achievements read)"]
    if not (c["done"] or c["open"]):
        out.append("No achievement carried Legacy points in this reading "
                   f"({r['api'].get('ach', 'not read')}): the points per challenge are unknown.")
    else:
        out.append(f"{len(c['done'])} done ({c['points_done']} points), {len(c['open'])} open ({c['points_open']} points).")
        for a in sorted(c["open"], key=lambda a: (a.get("category") or "", a["name"])):
            prog = _progress(a)
            out.append(f"- {a['name']}" + (f" [{a['category']}]" if a.get("category") else "")
                       + (f": {prog}" if prog else "") + (f" ({a['points']} points)" if a["points"] != 1 else ""))
    e = r["explorer"]
    out += ["", "## Explorer sweep"]
    if not e["zones"]:
        out.append("No \"Explore <zone>\" achievement in this reading.")
    else:
        out.append(f"{len(e['mine'])} of {len(e['zones'])} zones explored on this character, {len(e['open'])} open"
                   + (f", {len(e['other'])} done only on another character" if e["other"] else "") + ".")
        for z in e["open"]:
            k = z.get("criteria")
            out.append(f"- {z['zone']}" + (f" ({k[0]} of {k[1]})" if k and k[1] else "") + f": {_areas(z)}")
        for z in e["other"]:
            k = z.get("criteria")
            out.append(f"- {z['zone']} (another character has it" + (f"; {k[0]} of {k[1]} here" if k and k[1] else "")
                       + f"): {_areas(z)}")
    m = r["maps"]
    if m["zones"]:
        out += ["", f"## Maps ({m['at'] or 'no date'})",
                f"{m['zones'] - len(m['blank'])} of {m['zones']} zone maps have something uncovered."
                + (" Still blank: " + ", ".join(m["blank"]) + "." if m["blank"] else "")]
    return "\n".join(out) + "\n"


def main(out: str | None = None, char: str | None = None) -> int:
    from .config import Paths
    from .store import Store

    paths = Paths()
    inv = Store(paths.data, paths.cache).read_json("ledger/inventory.json", {}) or {}
    chars = [c for c in (inv.get("chars") or {}).values() if isinstance(c, dict)]
    if char:
        ch = next((c for c in chars if str(c.get("name") or "").lower() == char.lower()), None)
        if ch is None:
            print(f"no synced character named {char}")
            return 1
    else:
        ch = main_char(inv)
    text = render(summary(ch))
    if out:
        Path(out).parent.mkdir(parents=True, exist_ok=True)
        Path(out).write_text(text, encoding="utf-8")
    else:
        print(text, end="")
    return 0
