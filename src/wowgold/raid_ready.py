"""Raid readiness for the first raid week (config/raid_ready.yaml), kept live for the coach page.

ROADMAP "Now" 1 (Dec 13): besides level 60, each of Forever's three raids asks something of him. `assess()` reads the
plan against his synced character:

- Hyjal Summit: level 60 only.
- The Barrow Deeps: The Watchers' standing (synced reputations). Trash rep stops at Friendly; the first five bosses
  give `boss_rep` each once a lockout, so the weeks from Friendly to Honored (the locked wing) are counted from his
  standing; Unsullied Owl Statuettes shorten it and are not counted.
- Onyxia's Lair: the Drakefire Amulet chain, step by step, from the quest ids in his turn-in log (Goblin Ledger's
  `quests` log). The next step, where it is, and whether it needs a dungeon group; nothing before `chain_from`.

Nothing here acts in the game: it only reads the sync and the plan file. A missing input says so.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from datetime import date
from pathlib import Path
from typing import Any

import yaml

STANDINGS = {1: "Hated", 2: "Hostile", 3: "Unfriendly", 4: "Neutral", 5: "Friendly", 6: "Honored", 7: "Revered",
             8: "Exalted"}
# cumulative reputation at the start of each standing (the game's bar values, as the addon syncs them)
FLOOR = {4: 0, 5: 3000, 6: 9000, 7: 21000, 8: 42000}
LEVEL_CAP = 60


@dataclass(frozen=True)
class Step:
    q: int
    name: str
    where: str
    do: str
    run: str = ""
    group: bool = False
    lead_in: bool = False       # a talk-to step that only hands out the next quest: done when the next one is


def load(path: Path) -> tuple[dict[str, Any], list[Step], list[str]]:
    """(plan, chain, problems). A malformed step is skipped and named in problems, never an error."""
    try:
        raw = yaml.safe_load(Path(path).read_text(encoding="utf-8")) or {}
    except (OSError, yaml.YAMLError) as e:
        return {}, [], [f"cannot read {Path(path).name}: {e}"]
    chain, bad = [], []
    for i, s in enumerate(raw.get("chain") or []):
        try:
            chain.append(Step(int(s["q"]), str(s["name"]), str(s.get("where", "")), str(s.get("do", "")),
                              str(s.get("run") or ""), bool(s.get("group", False)),
                              bool(s.get("lead_in", False))))
        except (KeyError, TypeError, ValueError):
            bad.append(f"chain step {i + 1} is malformed")
    if len({s.q for s in chain}) != len(chain):
        bad.append("a chain quest is listed twice")
    return raw, chain, bad


def done_quests(quests_log: Any, char: str | None) -> set[int]:
    """Quest ids he has turned in, from the addon's `quests` log (a DataFrame or rows with `q` and `c`)."""
    rows = quests_log.to_dict("records") if hasattr(quests_log, "to_dict") else (quests_log or [])
    out = set()
    for r in rows:
        if char and r.get("c") not in (None, char):
            continue
        try:
            out.add(int(r.get("q")))
        except (TypeError, ValueError):
            continue
    return out


def _rep(reps: dict | None, faction: str) -> dict | None:
    for v in (reps or {}).values():
        if isinstance(v, dict) and v.get("name") == faction:
            return v
    return None


def watchers(raid: dict, reps: dict | None, synced: bool) -> dict:
    """The faction gate of a raid: standing now and the lockouts from it to the needed standing."""
    faction, need = raid["faction"], int(raid.get("need", 6))
    rep = _rep(reps, faction)
    if rep is None:
        # never met: the faction starts Neutral 0 (an unsynced character says unknown instead)
        value, standing = (0.0, 4) if synced else (None, None)
    else:
        value, standing = float(rep.get("value") or 0), int(rep.get("standing") or 4)
    out = {"faction": faction, "need": STANDINGS.get(need, str(need)), "standing": STANDINGS.get(standing),
           "value": value, "met": rep is not None, "ready": standing is not None and standing >= need, "weeks": None}
    if value is not None and not out["ready"]:
        cap = FLOOR.get(int(raid.get("trash_cap", 5)), 3000)
        after_trash = max(value, float(cap))           # the first raid's trash takes him to Friendly
        per_week = int(raid.get("boss_rep", 770)) * int(raid.get("bosses", 5))
        out["weeks"] = max(1, math.ceil((FLOOR.get(need, 9000) - after_trash) / per_week)) if per_week else None
    return out


def assess(plan: dict, chain: list[Step], level: int | None, reps: dict | None, done: set[int],
           level60: date | None = None, synced: bool = True) -> dict:
    raids = {r.get("id"): r for r in plan.get("raids") or [] if isinstance(r, dict)}
    out: dict[str, Any] = {"level": level, "level60": level60, "raid_start": plan.get("raid_start"),
                           "raids": [], "chain": None}
    for rid, r in raids.items():
        row = {"id": rid, "name": r.get("name", rid), "size": r.get("size"), "gate": r.get("gate", ""),
               "note": r.get("note", "")}
        if r.get("faction"):
            row["rep"] = watchers(r, reps, synced)
        if rid == "onyxia" and chain:
            # a lead-in is done once the quest it hands out is done (a turn-in logged before the step was listed)
            done = done | {s.q for s, nx in zip(chain, chain[1:]) if s.lead_in and nx.q in done}
            left = [s for s in chain if s.q not in done]
            nxt = left[0] if left else None
            frm = int(r.get("chain_from", 55))
            out["chain"] = {"total": len(chain), "done": len(chain) - len(left), "next": nxt, "from": frm,
                            "can_start": level is not None and level >= frm,
                            "runs": sorted({s.run for s in left if s.run}),
                            "run_steps": sum(1 for s in left if s.run), "group_steps": sum(1 for s in left if s.group)}
        out["raids"].append(row)
    return out


def _day(d: Any) -> str:
    if isinstance(d, date):
        return f"{d:%b} {d.day}"
    return str(d) if d else "unknown"


def lines(r: dict) -> list[str]:
    """The coach's "Raid readiness" lines (markdown), from assess()."""
    out = []
    lv = r.get("level")
    if lv is None:
        out.append("- Level unknown (no sync).")
    elif lv >= LEVEL_CAP:
        out.append(f"- Level {LEVEL_CAP}: every raid's level gate is met.")
    else:
        out.append(f"- Level {lv}: all three raids need {LEVEL_CAP}"
                   + (f"; at your pace about {_day(r['level60'])}" if r.get("level60") else "")
                   + (f", raid week {_day(r['raid_start'])}" if r.get("raid_start") else "") + ".")
    for raid in r["raids"]:
        head = f"- **{raid['name']}** ({raid['size']} players): {raid['gate']}."
        rep = raid.get("rep")
        if rep:
            if rep["value"] is None:
                head += f" {rep['faction']}: unknown (no sync)."
            elif rep["ready"]:
                head += f" {rep['faction']}: {rep['standing']}, the locked wing is open to you."
            else:
                now = f"{rep['standing']} {rep['value']:,.0f}" if rep["met"] else "not met yet (Neutral)"
                head += (f" {rep['faction']}: {now}; {rep['need']} takes about {rep['weeks']} raid "
                         f"week{'s' if rep['weeks'] != 1 else ''} of the first five bosses after the trash's Friendly"
                         " (fewer with Owl Statuettes).")
        if raid["id"] == "onyxia" and r.get("chain"):
            ch = r["chain"]
            if ch["done"] == ch["total"]:
                head += " Drakefire Amulet chain: done."
            else:
                nx = ch["next"]
                need = f" ({nx.run} group)" if nx.run else (" (bring a few players)" if nx.group else "")
                when = "now" if ch["can_start"] else f"at {ch['from']}"
                head += (f" Chain: {ch['done']} of {ch['total']} done; next, {when}: {nx.name}, {nx.where}: "
                         f"{nx.do}{need}. Still ahead: {ch['run_steps']} dungeon steps "
                         f"({', '.join(ch['runs']) or 'none'}; one run can hold several) and {ch['group_steps']} steps that need "
                         "a few players.")
        if raid.get("note"):
            head += f" {raid['note']}"
        out.append(head)
    return out
