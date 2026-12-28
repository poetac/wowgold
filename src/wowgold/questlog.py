"""The quests he is carrying, and the rest of what a route or a gear answer starts from.

Goblin Ledger 0.11.0 writes these onto the character (addon/WowGold/QuestSync.lua, Traits.lua, Extras.lua); the
ingest cleans them here into `ledger/inventory.json`, each as of its own time, the newest reading winning:

- `questlog`: the active quest log: id, title, level, zone header, tag (Dungeon, Elite, Raid), objectives with their
  progress, ready to turn in or failed;
- `done`: the ids of the quests already turned in on this character (the client's own list);
- `where`: zone, subzone, map id, the inn his hearthstone is set to, resting or not;
- `stats`: the character sheet's numbers as worn and buffed at that moment;
- `lockouts`: dungeon and raid lockouts with the time they reset;
- `played`: /played seconds, in all and at this level;
- `perks`: the Legacy perks bought, a tree at a time;
- `pvp`: PvP kills (addon 0.16.0): honorable kills today, yesterday and in all, PvP rank and points, Honor Points,
  honorable kills and his own killing blows day by day, and his last killing blows on players (class, race, zone; no
  names);
- `guide`: the RestedXP guide and step he is on; `flights`: the flight points he has (RestedXP or Dungeon Journal);
- on the inventory itself, `flight_times`: Dungeon Journal's measured flights, seconds by "from>to".

Talents (both talent groups, from Forever's trait trees) stay under `talents`, cleaned in ledger.py.

`wowgold quests` prints it for a session: what is in his log, what is ready to hand in, where he is, where his
hearthstone is, the guide step, and how old each reading is. Nothing here changes a price, a plan or a goal.
"""

from __future__ import annotations

import math
from datetime import datetime, timezone
from typing import Any

QUEST_CAP, OBJECTIVE_CAP, DONE_CAP, LOCKOUT_CAP, FLIGHT_CAP, FLIGHT_TIME_CAP = 60, 12, 8000, 40, 200, 1500
FREQUENCY = {1: "daily", 2: "weekly"}
STAT_KEYS = ("str", "agi", "sta", "int", "spi", "hp", "mana", "armor", "heal", "crit", "regen", "regenCast", "haste")
STAT_NAMES = {"regenCast": "regen_casting"}
SCHOOLS = {2: "holy", 3: "fire", 4: "nature", 5: "frost", 6: "shadow", 7: "arcane"}


def _num(v) -> float | None:
    if isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v):
        return None
    return float(v)


def _int(v) -> int | None:
    f = _num(v)
    return int(f) if f is not None and f >= 0 else None


def _text(v, cap: int = 120) -> str | None:
    return v.strip()[:cap] if isinstance(v, str) and v.strip() else None


def _rows(v) -> list:
    """A Lua array as a list (one with a hole parses as a dict keyed by position)."""
    if isinstance(v, list):
        return v
    if isinstance(v, dict):
        keyed = [(int(k), x) for k, x in v.items() if isinstance(k, int) or (isinstance(k, str) and k.isdigit())]
        return [x for _, x in sorted(keyed)]
    return []


def _by_id(v) -> dict[int, Any]:
    if isinstance(v, list):
        return {i + 1: x for i, x in enumerate(v) if x is not None}
    if isinstance(v, dict):
        return {int(k): x for k, x in v.items() if isinstance(k, int) or (isinstance(k, str) and k.isdigit())}
    return {}


def _ranks(v) -> dict[str, int]:
    return {str(k)[:60]: _int(r) for k, r in (v.items() if isinstance(v, dict) else []) if _int(r)}


# ------------------------------------------------------------------------------------------------ cleaners
def clean_questlog(raw) -> dict | None:
    if not isinstance(raw, dict):
        return None
    quests = []
    for q in _rows(raw.get("q"))[:QUEST_CAP]:
        if not isinstance(q, dict) or not _int(q.get("i")):
            continue
        row: dict[str, Any] = {"id": _int(q["i"]), "title": _text(q.get("t")), "level": _int(q.get("l")),
                               "zone": _text(q.get("z"), 60)}
        if _text(q.get("k"), 30):
            row["tag"] = _text(q["k"], 30)
        if (_int(q.get("g")) or 0) > 1:
            row["group"] = _int(q["g"])
        if _int(q.get("f")) in FREQUENCY:
            row["repeats"] = FREQUENCY[_int(q["f"])]
        if q.get("x"):
            row["failed"] = True
        row["ready"] = bool(q.get("c")) and not q.get("x")
        objectives = []
        for o in _rows(q.get("o"))[:OBJECTIVE_CAP]:
            if not isinstance(o, dict):
                continue
            ob: dict[str, Any] = {"text": _text(o.get("t")), "done": bool(o.get("d"))}
            if _int(o.get("r")):
                ob["have"], ob["need"] = _int(o.get("h")) or 0, _int(o["r"])
            objectives.append(ob)
        row["objectives"] = objectives
        quests.append(row)
    count = _int(raw.get("n"))
    return {"count": count if count is not None else len(quests), "max": _int(raw.get("max")), "quests": quests}


def clean_done(raw) -> dict | None:
    if not isinstance(raw, dict):
        return None
    ids = sorted({_int(i) for i in _rows(raw.get("ids")) if _int(i)})[:DONE_CAP]
    return {"count": _int(raw.get("n")) or len(ids), "ids": ids}


def clean_where(raw) -> dict | None:
    if not isinstance(raw, dict) or not _text(raw.get("z")):
        return None
    return {"zone": _text(raw["z"], 60), "subzone": _text(raw.get("s"), 60), "map": _int(raw.get("m")),
            "hearth": _text(raw.get("h"), 60), "resting": bool(raw.get("r"))}


def clean_stats(raw) -> dict | None:
    if not isinstance(raw, dict):
        return None
    out: dict[str, Any] = {}
    for k in STAT_KEYS:
        v = _num(raw.get(k))
        if v is not None:
            out[STAT_NAMES.get(k, k)] = int(v) if v == int(v) else round(v, 2)
    sp = {SCHOOLS[s]: int(v) for s, v in _by_id(raw.get("sp")).items() if s in SCHOOLS and _num(v) is not None}
    if sp:
        out["spell_power"] = sp
    # The addon's scan at logout stores a block of zeros (the client answers 0 for every stat while logging out).
    # A character with no health is not a reading.
    if out and not out.get("hp") and not out.get("mana"):
        return None
    return out or None


def clean_lockouts(raw) -> list | None:
    if not isinstance(raw, (list, dict)):
        return None
    out = []
    for r in _rows(raw)[:LOCKOUT_CAP]:
        if isinstance(r, dict) and _text(r.get("n")) and _num(r.get("r")):
            out.append({"name": _text(r["n"], 60), "difficulty": _text(r.get("d"), 30), "raid": bool(r.get("raid")),
                        "resets": int(_num(r["r"])), "killed": _int(r.get("k")), "bosses": _int(r.get("of"))})
    return out


def clean_played(raw) -> dict | None:
    if not isinstance(raw, dict) or _int(raw.get("t")) is None:
        return None
    return {"total": _int(raw["t"]), "level": _int(raw.get("l"))}


def clean_perks(raw) -> dict | None:
    out = {}
    for tree, t in _by_id(raw).items():
        if isinstance(t, dict):
            out[str(tree)] = {"name": _text(t.get("n"), 40), "points": _int(t.get("p")), "ranks": _ranks(t.get("r"))}
    return out or None


def clean_guide(raw) -> dict | None:
    if not isinstance(raw, dict) or not _text(raw.get("n")):
        return None
    return {"group": _text(raw.get("g"), 80), "name": _text(raw["n"], 80), "step": _int(raw.get("s"))}


def clean_flights(raw) -> list | None:
    names = sorted({_text(n, 80) for n in _rows(raw) if _text(n, 80)}, key=str.lower)[:FLIGHT_CAP]
    return names or None


def clean_flight_times(raw) -> dict[str, int]:
    """Dungeon Journal's measured flights: {"from>to": seconds}. Place names only."""
    out = {}
    for route, sec in (raw.items() if isinstance(raw, dict) else []):
        s = _num(sec)
        if isinstance(route, str) and ">" in route and s and 0 < s < 3600 and len(out) < FLIGHT_TIME_CAP:
            out[route.strip()[:160]] = int(round(s))
    return dict(sorted(out.items()))


PVP_DAY_CAP, PVP_KILL_CAP = 120, 300


def clean_pvp(raw) -> dict | None:
    """The addon's `pvp` table: the client's kill counters, rank, honor, the day list and his killing blows."""
    if not isinstance(raw, dict):
        return None

    def pair(v) -> dict:
        v = v if isinstance(v, dict) else {}
        return {"hk": _int(v.get("hk")), "dk": _int(v.get("dk"))}

    out = {"lifetime_hk": _int(raw.get("hk")), "highest_rank": _int(raw.get("top")), "today": pair(raw.get("today")),
           "yesterday": pair(raw.get("yday")), "rank": _int(raw.get("rank")), "rank_points": _int(raw.get("pts")),
           "rank_next": _int(raw.get("next")), "honor": _int(raw.get("honor")), "season": _int(raw.get("season"))}
    if out["lifetime_hk"] is None and out["today"]["hk"] is None:
        return None
    days = {}
    for k, d in (raw.get("days") or {}).items() if isinstance(raw.get("days"), dict) else []:
        if isinstance(k, str) and len(k) == 10 and isinstance(d, dict):
            days[k] = {"hk": _int(d.get("hk")) or 0, "kb": _int(d.get("kb")) or 0}
    out["days"] = dict(sorted(days.items())[-PVP_DAY_CAP:])
    kills = []
    for k in _rows(raw.get("kills"))[-PVP_KILL_CAP:]:
        if isinstance(k, dict) and _num(k.get("t")):
            kills.append({"at": int(_num(k["t"])), "class": _text(k.get("c"), 20), "race": _text(k.get("r"), 30),
                          "zone": _text(k.get("z"), 60), "battleground": bool(k.get("bg"))})
    out["kills"] = kills
    return out


def clean_specs(raw, tree) -> list[dict]:
    """The talent groups of `talents.specs` (dual spec), each with its trees cleaned by `tree` (ledger's cleaner)."""
    out = []
    for g, spec in sorted(_by_id(raw).items()):
        t = tree(spec) if isinstance(spec, dict) else None
        if t and 1 <= g <= 4:
            code = _text(spec.get("code"), 400)
            out.append({"group": g, **t, **({"code": code} if code else {})})
    return out


# reading on the addon's character table -> (inventory key, cleaner); each with its own "<reading>At" time
READINGS = {"questlog": ("questlog", clean_questlog), "done": ("done", clean_done), "where": ("where", clean_where),
            "stats": ("stats", clean_stats), "lockouts": ("lockouts", clean_lockouts), "played": ("played", clean_played),
            "perks": ("perks", clean_perks), "guide": ("guide", clean_guide), "flights": ("flights", clean_flights),
            "pvp": ("pvp", clean_pvp)}


def merge(merged: dict, ch: dict) -> None:
    """One upload's readings into the character's merged entry: the newest reading of each wins, a reading that does
    not clean (a torn table) changes nothing."""
    for src, (key, clean) in READINGS.items():
        at = _num(ch.get(f"{src}At"))
        if at is None or ch.get(src) is None or at < (_num(merged.get(f"{key}At")) or 0):
            continue
        v = clean(ch[src])
        if v is not None:
            merged[key], merged[f"{key}At"] = v, at


def merge_flight_times(inv: dict, db: dict) -> None:
    at = _num(db.get("flightTimesAt"))
    if at is None or at < (_num(inv.get("flight_times_at")) or 0):
        return
    times = clean_flight_times(db.get("flightTimes"))
    if times:
        inv["flight_times"], inv["flight_times_at"] = times, at


# ------------------------------------------------------------------------------------------------ reading it
def find_char(inv: dict, who: str | None = None) -> dict | None:
    """`main` (the highest level, the default), `alt` (the next), or a character's name."""
    chars = [c for c in ((inv or {}).get("chars") or {}).values() if isinstance(c, dict)]
    ranked = sorted(chars, key=lambda c: -(c.get("level") or 0))
    if who and who.lower() not in ("main", "alt"):
        return next((c for c in chars if str(c.get("name") or "").lower() == who.lower()), None)
    i = 1 if (who or "").lower() == "alt" else 0
    return ranked[i] if len(ranked) > i else None


def _age(at, now: float) -> str:
    t = _num(at)
    if t is None:
        return "never"
    h = max(0.0, (now - t) / 3600)
    when = datetime.fromtimestamp(t, tz=timezone.utc).strftime("%b %-d %H:%M UTC")
    return f"{when}, {h:.0f} h ago" if h < 48 else f"{when}, {h / 24:.0f} days ago"


def _objective(o: dict) -> str:
    text = o.get("text") or "?"
    return f"{text} (done)" if o.get("done") and "need" not in o else text


def lines(ch: dict | None, inv: dict | None = None, now: float | None = None) -> list[str]:
    """The quest log and the readings beside it as markdown, for a session to read."""
    now = now if now is not None else datetime.now(tz=timezone.utc).timestamp()
    if ch is None:
        return ["No character synced yet."]
    out = [f"# {ch.get('name') or '?'}, level {ch.get('level') or '?'}", ""]
    ql = ch.get("questlog")
    if not isinstance(ql, dict):
        why = (ch.get("sheetApi") or {}).get("questlog")
        out.append("**Quest log: not synced yet**" + (f" (the client said: {why})." if why
                   else " (it needs Goblin Ledger 0.11.0 or later and one login)."))
    else:
        quests = ql.get("quests") or []
        ready = [q for q in quests if q.get("ready")]
        cap = f" of {ql['max']}" if ql.get("max") else ""
        out.append(f"## Quest log: {ql.get('count', len(quests))}{cap} quests, {len(ready)} ready to turn in "
                   f"({_age(ch.get('questlogAt'), now)})")
        zone = object()
        for q in sorted(quests, key=lambda q: (str(q.get("zone") or ""), q.get("level") or 0, q.get("id") or 0)):
            if q.get("zone") != zone:
                zone = q.get("zone")
                out += ["", f"### {zone or 'No zone'}"]
            marks = [m for m in (q.get("tag"), f"group of {q['group']}" if q.get("group") else None, q.get("repeats"),
                                 "FAILED" if q.get("failed") else None, "**ready to turn in**" if q.get("ready") else None) if m]
            out.append(f"- [{q.get('level') or '?'}] {q.get('title') or '?'} (quest {q.get('id')})"
                       + (": " + ", ".join(marks) if marks else ""))
            if not q.get("ready"):
                out += [f"  - {_objective(o)}" for o in q.get("objectives") or []]
    out.append("")
    w = ch.get("where")
    if isinstance(w, dict):
        sub = f", {w['subzone']}" if w.get("subzone") and w["subzone"] != w.get("zone") else ""
        out.append(f"- **Where**: {w.get('zone')}{sub}{' (resting)' if w.get('resting') else ''}; hearthstone: "
                   f"{w.get('hearth') or 'unknown'} ({_age(ch.get('whereAt'), now)}).")
    g = ch.get("guide")
    if isinstance(g, dict):
        out.append(f"- **RestedXP guide**: {g.get('name')}, step {g.get('step')} ({g.get('group') or '?'}; "
                   f"{_age(ch.get('guideAt'), now)}).")
    d = ch.get("done")
    if isinstance(d, dict):
        out.append(f"- **Quests done**: {d.get('count')} (ids in `done.ids`; {_age(ch.get('doneAt'), now)}).")
    f = ch.get("flights")
    if f:
        out.append(f"- **Flight points** ({len(f)}; {_age(ch.get('flightsAt'), now)}): {', '.join(f)}.")
    t = ch.get("talents")
    if isinstance(t, dict) and t.get("specs"):
        for s in t["specs"]:
            trees = " / ".join(f"{x['name']} {x['points']}" for x in s.get("trees") or [])
            active = " (active)" if s.get("group") == t.get("active") else ""
            out.append(f"- **Talents, group {s.get('group')}{active}**: {trees}"
                       + (f"; build `{s['code']}`" if s.get("code") else "") + ".")
    p = ch.get("perks")
    if isinstance(p, dict):
        for tree in p.values():
            ranks = ", ".join(f"{n} {r}" for n, r in sorted((tree.get("ranks") or {}).items())) or "none bought"
            out.append(f"- **Legacy perks, {tree.get('name') or '?'}**: {ranks}.")
    st = ch.get("stats")
    if isinstance(st, dict):
        sp = st.get("spell_power") or {}
        out.append(f"- **Sheet** (as worn, world buffs and zone bonuses included; regen is mana a second; {_age(ch.get('statsAt'), now)}): "
                   + ", ".join(f"{k} {st[k]}" for k in ("int", "spi", "sta", "hp", "mana", "heal", "crit", "regen",
                                                        "regen_casting") if k in st)
                   + (f", shadow {sp['shadow']}" if "shadow" in sp else "") + ".")
    for lock in ch.get("lockouts") or []:
        left = (lock["resets"] - now) / 3600
        if left > 0:
            out.append(f"- **Locked**: {lock['name']} ({lock.get('difficulty') or '?'}), resets in {left:.0f} h.")
    out += pvp_lines(ch, now)
    pl = ch.get("played")
    if isinstance(pl, dict):
        out.append(f"- **/played**: {pl['total'] / 3600:.0f} h in all"
                   + (f", {pl['level'] / 3600:.1f} h at this level" if pl.get("level") is not None else "")
                   + f" ({_age(ch.get('playedAt'), now)}).")
    ft = (inv or {}).get("flight_times")
    if ft:
        out.append(f"- **Measured flights**: {len(ft)} routes in `flight_times` (seconds, Dungeon Journal).")
    return out


def pvp_lines(ch: dict, now: float) -> list[str]:
    p = ch.get("pvp")
    if not isinstance(p, dict):
        return []
    today, yday = p.get("today") or {}, p.get("yesterday") or {}
    days = p.get("days") or {}
    week = sorted(days.items())[-7:]
    rank = (f"rank {p['rank']}" + (f" ({p.get('rank_points') or 0}/{p['rank_next']})" if p.get("rank_next") else "")
            if p.get("rank") is not None else "rank unknown")
    out = [f"- **PvP** ({_age(ch.get('pvpAt'), now)}): honorable kills today {today.get('hk') or 0}, yesterday "
           f"{yday.get('hk') or 0}, in all {p.get('lifetime_hk') or 0}; {rank}; honor {p.get('honor') or 0}; "
           f"killing blows on players logged: {len(p.get('kills') or [])}."]
    if week:
        out.append("  - Last days (honorable kills / his killing blows): "
                   + ", ".join(f"{k[5:]} {d['hk']}/{d['kb']}" for k, d in week) + ".")
    return out


def main(store, who: str | None = None, as_json: bool = False) -> str:
    import json

    inv = store.read_json("ledger/inventory.json", {}) or {}
    ch = find_char(inv, who)
    if as_json:
        keys = [k for pair in READINGS.values() for k in (pair[0], f"{pair[0]}At")] + ["name", "level", "talents",
                                                                                         "talentsAt", "sheetApi"]
        return json.dumps({k: ch[k] for k in keys if ch and k in ch}, indent=1, sort_keys=True)
    return "\n".join(lines(ch, inv))
