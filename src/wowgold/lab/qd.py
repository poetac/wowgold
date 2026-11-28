"""Niches: a MAP-Elites archive of different ways to trade (docs/LAB.md, "Breeding").

MAP-Elites (Mouret & Clune 2015) keeps the best challengers per cell of a grid of behaviours instead of one ranking,
so a good slow herb trader isn't crowded out by fast consumable flippers, and when one regime ends the arena already
has strategies alive for the next. Behaviour is what a challenger did in its trials, not what its genes say: its item
group (11), how long it held (3 days or less, 4-8, 9 or more) and how often it closed a trade (under 1 a week, 1-4,
over 4): 99 cells. Each cell is a deep grid of up to 4 members (Flageat & Cully 2020), which keeps one lucky
evaluation from owning a cell forever. A member needs two weeks of record; a retired member's score fades each
season so the archive follows the market. Living members are protected from retirement and are parents.
"""

from __future__ import annotations

import numpy as np

from .panel import GROUPS

HOLD_EDGES = (3.5, 8.5)        # average days held: <=3, 4-8, 9+
FREQ_EDGES = (1.0, 4.0)        # closed trades a week: <1, 1-4, 4+
DEPTH = 4
FADE = 0.9
CELLS_POSSIBLE = len(GROUPS) * (len(HOLD_EDGES) + 1) * (len(FREQ_EDGES) + 1)


def _bucket(x: float, edges) -> int:
    for k, e in enumerate(edges):
        if x < e:
            return k
    return len(edges)


def cell_of(g: dict, trades: int, held_days: int, days: int) -> str | None:
    """The behaviour cell from a record: trades closed, days held in total, days of record (None: no trades)."""
    if trades <= 0 or days <= 0:
        return None
    hold = held_days / trades
    freq = trades / max(1.0, days / 7)
    return f"{g.get('group', 'all')}:h{_bucket(hold, HOLD_EDGES)}f{_bucket(freq, FREQ_EDGES)}"


def update(archive: dict, entries: list[dict], season: int) -> dict:
    """archive: {cell: [members]}, a member {id, g, score, season, alive, sa}. entries: this season's judged
    challengers {id, g, cell, score, sa}. Returns the new archive."""
    out: dict[str, list] = {}
    alive_ids = {e["id"] for e in entries}
    for cell, members in (archive or {}).items():
        ms = []
        for a in members:
            a = dict(a)
            if a["id"] not in alive_ids:
                if a.get("alive", True) is False:
                    a["score"] = round(float(a["score"]) * FADE if a["score"] > 0 else float(a["score"]) / FADE, 6)
                a["alive"] = False
            ms.append(a)
        out[cell] = ms
    for e in sorted(entries, key=lambda x: (-x["score"], x["id"])):
        c = e.get("cell")
        if not c:
            continue
        ms = out.setdefault(c, [])
        # a living member that moved cells leaves its old one
        for cc, mm in out.items():
            if cc != c:
                out[cc] = [a for a in mm if a["id"] != e["id"]]
        cur = next((a for a in ms if a["id"] == e["id"]), None)
        rec = {"id": e["id"], "g": e["g"], "score": round(float(e["score"]), 6), "season": season, "alive": True,
               "sa": e.get("sa")}
        if cur is not None:
            cur.update(rec)
        elif len(ms) < DEPTH:
            ms.append(rec)
        else:
            worst = min(range(len(ms)), key=lambda i: (ms[i]["score"], -ms[i]["id"]))
            if rec["score"] > ms[worst]["score"]:
                ms[worst] = rec
    return {c: sorted(ms, key=lambda a: (-a["score"], a["id"])) for c, ms in sorted(out.items()) if ms}


def champions(archive: dict) -> set[int]:
    """Living members of the archive (protected from retirement)."""
    return {int(a["id"]) for ms in (archive or {}).values() for a in ms if a.get("alive")}


def parent(archive: dict, rng: np.random.Generator, temp: float = 0.1) -> dict | None:
    """A random occupied cell, then a member in proportion to exp(score / temp)."""
    cells = sorted(c for c, ms in (archive or {}).items() if ms)
    if not cells:
        return None
    ms = archive[cells[int(rng.integers(len(cells)))]]
    s = np.array([float(a["score"]) for a in ms])
    w = np.exp((s - s.max()) / temp)
    return ms[int(rng.choice(len(ms), p=w / w.sum()))]


def summary(archive: dict) -> dict:
    fams: dict[str, int] = {}
    groups: dict[str, int] = {}
    members = [a for ms in (archive or {}).values() for a in ms]
    for a in members:
        f = a["g"].get("family")
        fams[f] = fams.get(f, 0) + 1
    for c in archive or {}:
        g = c.split(":")[0]
        groups[g] = groups.get(g, 0) + 1
    top = sorted(((c, a) for c, ms in (archive or {}).items() for a in ms[:1]), key=lambda x: -float(x[1]["score"]))[:12]
    return {"cells": len(archive or {}), "possible": CELLS_POSSIBLE, "members": len(members),
            "alive": sum(1 for a in members if a.get("alive")), "families": dict(sorted(fams.items(), key=lambda kv: -kv[1])),
            "groups": dict(sorted(groups.items(), key=lambda kv: -kv[1])),
            "top": [{"cell": c, "id": a["id"], "family": a["g"].get("family"), "score": a["score"], "alive": a.get("alive")}
                    for c, a in top]}


def heat(archive: dict) -> list[dict]:
    """Per (group, hold, frequency) cell: the best score, for the dashboard's map of where the edges are."""
    out = []
    for c, ms in sorted((archive or {}).items()):
        g, rest = c.split(":")
        out.append({"group": g, "hold": int(rest[1]), "freq": int(rest[3]), "best": round(float(ms[0]["score"]), 4),
                    "n": len(ms), "alive": sum(1 for a in ms if a.get("alive"))})
    return out

