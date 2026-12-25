"""Dungeons against questing: XP an hour and gold an hour of each, from his own logs.

Owner, Dec 14: "i think im going to prioritize running a few dungeons ... the quests from those should be well worth
the time from xp along with the gold and gear. after those dungeons ill lock back in following my leveling guide". This
answers, after each session he syncs, which of the two paid better for him.

Where the numbers come from:
- Dungeon runs: Dungeon Journal (the ForeverDungeonJournal addon he runs) times every run and counts its kill XP, the
  coin looted inside and the merchant value of the items he looted. Goblin Ledger 0.9.0 copies those numbers (never the
  party or the loot rolls) into `WowGoldDB.runs`, synced to `ledger/runs/`. A run's time is the journal's, from its
  first pull to its end (deaths and corpse runs included); fragments with fewer than MIN_KILLS kills are left out.
- Dungeon quests: a quest turned in (the addon's quest log) whose id is one the journal lists as a dungeon quest he
  has done (`dungeonQuests` on the character record). Its XP and gold count for the dungeons; the minutes spent
  turning it in are not counted (they are usually a stop in town on the way).
- Questing: the addon's XP samples (one every 15 minutes while XP comes in, and at every loading screen since 0.9.0).
  Two samples at most GAP_MINUTES apart are play; a pair that overlaps a dungeon run is left out, so is the XP of a
  dungeon quest turned in between them. Gold is the coin of loot windows and quest rewards in those stretches, plus
  the merchant value of the items looted in them.
- Gold is counted the same way on both sides: coin plus what a merchant pays for the items. A green that is worth more
  disenchanted or on the auction house is worth more than this, on either side.

Accuracy: every row is timed by the game clock when it happens, so logging out late or reloading changes nothing in
the numbers; the game only writes them to disk at logout or /reload, so a session shows up after that (the Mac sync
uploads within minutes), and a crash loses what was not yet written. Questing time is measured to about a quarter of an
hour per stretch (the sample spacing); a dungeon run to the minute.

Nothing here acts in the game or changes a setting: it is shown on the coach page and the Discord card.
"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

import pandas as pd

from . import xp as xp_mod
from .money import fmt as money_fmt

WINDOW_DAYS = 14          # the comparison looks at the last two weeks: rates move with his level
GAP_MINUTES = 20          # two XP samples further apart than this are time away (xp.measured_rate uses the same)
MIN_KILLS = 5             # a "run" with fewer kills is a fragment (a zone-in and out, a wing peeked into)
MIN_QUEST_HOURS = 1.0     # questing needs this much measured play before its rates are shown
RUN_PAD = 60              # seconds around a run that belong to it (zoning in and out)
LAST_RUNS = 6
HISTORY_LEVELS = 8        # RestedXP history: questing-only levels within this many of his latest
FOCUSED_SHARE = 0.25      # ... and the best quarter of them stands in for a focused hour (see history_questing)
# dungeons by the zone name RestedXP gives them (a level with kills in one is not questing-only), beside every
# dungeon Dungeon Journal has logged; "Scarlet Monastery" matches the journal's "Scarlet Monastery: Library"
DUNGEON_ZONES = {
    "Ragefire Chasm", "Wailing Caverns", "The Deadmines", "Shadowfang Keep", "Blackfathom Deeps", "The Stockade",
    "Gnomeregan", "Razorfen Kraul", "Scarlet Monastery", "Razorfen Downs", "Uldaman", "Zul'Farrak", "Maraudon",
    "Sunken Temple", "The Temple of Atal'Hakkar", "Blackrock Depths", "Blackrock Spire", "Lower Blackrock Spire",
    "Upper Blackrock Spire", "Dire Maul", "Stratholme", "Scholomance", "City of Dalaran", "Excavation Site: Wetlands",
    "The Drowned City", "Krol'dok Stronghold",
}


def _num(v) -> float | None:
    try:
        f = float(v)
    except (TypeError, ValueError):
        return None
    return None if f != f else f


def _short(name: Any) -> str:
    return str(name or "").split("-")[0]


def load_runs(df: pd.DataFrame | None, name: str | None = None) -> list[dict]:
    """Runs from `ledger/runs/` (ledger.load_income(store, "runs")), one per run: the latest copy of each (a run still
    open is uploaded again as it grows), for one character when `name` is given, oldest first."""
    if df is None or getattr(df, "empty", True) or "t" not in df:
        return []
    best: dict[tuple, dict] = {}
    for r in df.to_dict("records"):
        t0 = _num(r.get("t"))
        if t0 is None or (name and _short(r.get("c")) != _short(name)):
            continue
        k = (_short(r.get("c")), r.get("id") if _num(r.get("id")) is not None else None, int(t0))
        end = _num(r.get("t1")) or t0
        cur = best.get(k)
        if cur is None or end >= (_num(cur.get("t1")) or cur["t"]):
            best[k] = {**r, "t": t0, "t1": end}
    return sorted(best.values(), key=lambda r: r["t"])


def _level_at(t: float, samples: list[tuple], level_points: list) -> int | None:
    """His level at time t: the last XP sample before it, else the level history's day (a market day starts 10:00 UTC,
    close enough for a level)."""
    before = [s for s in samples if s[0] <= t]
    if before:
        return int(before[-1][1])
    day = datetime.fromtimestamp(t, tz=timezone.utc).date().isoformat()
    lv = [int(v) for d, v in sorted(level_points or []) if d <= day]
    return lv[-1] if lv else None


def _level_spans(log: dict) -> list[tuple[int, int, float, float, list[dict]]]:
    """RestedXP's levels as spans of /played seconds: (first level, last level, start, end, the levels' rows).

    RestedXP loses a level's boundary now and then (a level-up while it was not loaded leaves `s` at 1 or 2, `f` at 0
    or missing: his levels 50 to 52, Dec 22-24). A level with both ends is its own span. A run of levels whose inner
    boundaries are lost, between a good start and a good end, is one span over all of them: the hours and the XP of
    the run are both whole, only the split between its levels is unknown. A run with no good end (the level he is on)
    is left out."""
    levels = {}
    for k, v in log.items():
        try:
            levels[int(k)] = v if isinstance(v, dict) else {}
        except (TypeError, ValueError):
            continue

    def start(lv):
        x = _num(levels[lv].get("s"))
        return x if x is not None and x > 2 else None

    def end(lv):
        x = _num(levels[lv].get("f"))
        return x if x is not None and x > 2 else None
    out, order, i = [], sorted(levels), 0
    while i < len(order):
        st, j = start(order[i]), i
        if st is None:
            i += 1
            continue
        # walk on while the end is lost and the next level follows directly with its start lost too
        while end(order[j]) is None and j + 1 < len(order) and order[j + 1] == order[j] + 1 and start(order[j + 1]) is None:
            j += 1
        fin = end(order[j])
        if fin is not None and fin > st:
            out.append((order[i], order[j], st, fin, [levels[lv] for lv in order[i:j + 1]]))
        i = j + 1
    return out


def history_questing(char: dict | None, run_names: set[str] | None = None, levels: int = HISTORY_LEVELS,
                     run_spans: list[tuple[float, float]] | None = None) -> dict | None:
    """His questing pace from RestedXP's per-level record (`levelLog` on the character: /played seconds at each
    level's start and end, mob and quest XP by zone): the last `levels` levels with no kill in a dungeon.

    /played counts every minute logged in, AFK included (owner, Dec 14: "ive played a lot of afk hours due to the
    baby"), so XP over /played is a floor for a questing hour, never its real pace. Two numbers come out:
    A level is left out when it had kills in a dungeon zone, or when its wall-clock start and end (`ws`, `wf`) hold a
    Dungeon Journal run: Forever's new dungeons report their outdoor zone (the Drowned City counts as Riverglades), so
    the zone alone misses them. Levels more than `levels` below his latest are too old to say much.
    `floor_xp_hour` (all of those levels' XP over all of their /played hours) and `focused_xp_hour` (the best quarter of
    those levels, at least two: the levels with the least AFK in them). Dungeon runs are timed by the journal from
    first pull to end, nearly all in earnest, so they need no such allowance."""
    log = (char or {}).get("levelLog")
    if not isinstance(log, dict) or not log:
        return None
    dz = set(DUNGEON_ZONES) | set(run_names or ())

    def dungeon(zone: str) -> bool:
        return any(zone == d or d.startswith(zone + ":") or zone.startswith(d + ":") for d in dz)
    rows = []
    for first, last, st, fin, parts in _level_spans(log):
        mob, quest = {}, {}
        for v in parts:
            for z, x in (v.get("mob") or {}).items():
                mob[z] = mob.get(z, 0) + (_num(x) or 0)
            for z, x in (v.get("quest") or {}).items():
                quest[z] = quest.get(z, 0) + (_num(x) or 0)
        if any(dungeon(z) for z in mob):
            continue
        ws, wf = _num(parts[0].get("ws")), _num(parts[-1].get("wf"))
        if ws is not None and wf is not None and any(a < wf + 60 and b > ws - 60 for a, b in run_spans or []):
            continue
        xp = sum(mob.values()) + sum(x for z, x in quest.items() if not dungeon(z))
        hours = (fin - st) / 3600
        if xp > 0 and hours > 0:
            row = {"level": last, "hours": round(hours, 2), "xp": int(xp), "xp_hour": int(round(xp / hours))}
            if first != last:
                row["from_level"] = first
            rows.append(row)
    top = max((int(k) for k in log if str(k).isdigit()), default=0)
    rows = sorted((r for r in rows if r["level"] > top - levels), key=lambda r: r["level"])
    if len(rows) < 2:
        return None
    hours, xp = sum(r["hours"] for r in rows), sum(r["xp"] for r in rows)
    best = sorted(rows, key=lambda r: -r["xp_hour"])[:max(2, round(len(rows) * FOCUSED_SHARE))]
    return {"levels": rows, "from": rows[0]["level"], "to": rows[-1]["level"], "hours": round(hours, 1),
            "floor_xp_hour": int(round(xp / hours)),
            "focused_xp_hour": int(round(sum(r["xp"] for r in best) / sum(r["hours"] for r in best))),
            "focused_levels": sorted(r["level"] for r in best)}


def _rates(xp: float, gold: float, hours: float) -> dict:
    return {"xp_hour": int(round(xp / hours)) if hours > 0 else None,
            "gold_hour": int(round(gold / hours)) if hours > 0 else None}


def build(runs_df: pd.DataFrame | None, progress_df: pd.DataFrame | None, quests_df: pd.DataFrame | None,
          money_df: pd.DataFrame | None, loot_df: pd.DataFrame | None, meta: dict[int, dict] | None,
          char: dict | None, name: str | None, level_points: list | None, now: datetime,
          days: int = WINDOW_DAYS) -> dict | None:
    """{dungeon, questing, runs, days, since, level, prior_xp_hour, verdict}; None when there is nothing to show (no
    run and no questing measured)."""
    meta = meta or {}
    since = now.timestamp() - days * 86400
    short = _short(name)

    def mine(df: pd.DataFrame | None) -> pd.DataFrame:
        if df is None or getattr(df, "empty", True) or "t" not in df:
            return pd.DataFrame()
        d = df[pd.to_numeric(df["t"], errors="coerce") >= since]
        if short and "c" in d:
            d = d[d["c"].astype(str).str.split("-").str[0] == short]
        return d

    samples = []
    if progress_df is not None and not getattr(progress_df, "empty", True) and "k" in progress_df:
        p = progress_df[progress_df["k"] == "xp"]
        if short and "c" in p:
            p = p[p["c"].astype(str).str.split("-").str[0] == short]
        for r in p.to_dict("records"):
            t, lv, x = _num(r.get("t")), _num(r.get("lvl")), _num(r.get("xp"))
            if t is not None and lv is not None and x is not None:
                samples.append((t, xp_mod.sample_level(int(lv), r.get("max")), x))
    samples.sort()
    rests = []          # (t, rested pool) from the same samples: what a run's kills drew from the bar
    if progress_df is not None and not getattr(progress_df, "empty", True) and "k" in progress_df and "rest" in progress_df:
        p = progress_df[progress_df["k"] == "xp"]
        if short and "c" in p:
            p = p[p["c"].astype(str).str.split("-").str[0] == short]
        for r in p.to_dict("records"):
            t, rest = _num(r.get("t")), _num(r.get("rest"))
            if t is not None and rest is not None and rest == rest:
                rests.append((t, rest))
    rests.sort()

    runs = [r for r in load_runs(runs_df, name) if r["t"] >= since and (_num(r.get("kills")) or 0) >= MIN_KILLS]
    spans = [(r["t"] - RUN_PAD, r["t1"] + RUN_PAD) for r in runs]

    dq = {int(q) for q in (char or {}).get("dungeonQuests") or [] if _num(q) is not None}
    quests = mine(quests_df)
    qrows = []
    for r in quests.to_dict("records") if not quests.empty else []:
        t = _num(r.get("t"))
        if t is None:
            continue
        qrows.append({"t": t, "q": int(_num(r.get("q")) or 0), "xp": _num(r.get("xp")) or 0.0,
                      "money": _num(r.get("money")) or 0.0, "dungeon": int(_num(r.get("q")) or 0) in dq})

    # dungeons --------------------------------------------------------------------------------------------------
    run_rows = []
    for r in runs:
        mins = max(0.0, (r["t1"] - r["t"]) / 60)
        kxp = (_num(r.get("kxp")) or 0.0) + (_num(r.get("oxp")) or 0.0)
        gold = (_num(r.get("coin")) or 0.0) + (_num(r.get("iv")) or 0.0)
        hrs = mins / 60
        run_rows.append({"day": datetime.fromtimestamp(r["t"], tz=timezone.utc).isoformat(timespec="minutes"),
                         "dungeon": str(r.get("dg") or "?"), "level": _level_at(r["t"], samples, level_points or []),
                         "minutes": round(mins, 1), "xp": int(kxp), "gold": int(gold),
                         "done": bool(r.get("done")), "open": bool(r.get("open")), "deaths": int(_num(r.get("deaths")) or 0),
                         **_rates(kxp, gold, hrs)})
    dqs = [q for q in qrows if q["dungeon"]]
    # whole trips (Dec 21, the owner: "does the dungeon figure factor in the quest xp"): the minutes before the first
    # pull and the turn-ins after the run, from his XP samples and quest log
    starts = sorted(r["t"] for r in runs)
    for r, row in zip(runs, run_rows):
        nxt = next((t for t in starts if t > r["t"] + RUN_PAD), None)
        row.update(trip(r, samples, rests, dqs, nxt))
    d_hours = sum(x["minutes"] for x in run_rows) / 60
    d_kill_xp = sum(x["xp"] for x in run_rows)
    d_q_xp = sum(q["xp"] for q in dqs)
    d_gold = sum(x["gold"] for x in run_rows) + sum(q["money"] for q in dqs)
    dungeon = None
    if run_rows:
        tripped = [x for x in run_rows if x.get("trip_min") is not None]
        t_hours = sum(x["trip_min"] for x in tripped) / 60
        t_xp = sum(x["xp"] + x["quest_xp"] for x in tripped)
        # a repeat run: no quests left (no turn-ins), with and without the rested bonus (rest doubles kill XP; the
        # pool falls by the doubled XP, so the bonus is half of what the pool lost)
        r_hours = sum(x["before_min"] + x["minutes"] for x in tripped) / 60
        r_rest = sum(x["xp"] for x in tripped)
        r_bare = sum(max(0.0, x["xp"] - (x.get("rest_spent") or 0) / 2) for x in tripped)
        trips = ({"runs": len(tripped), "hours": round(t_hours, 2), "xp": int(t_xp),
                  "xp_hour": int(round(t_xp / t_hours)) if t_hours > 0 else None,
                  "repeat_rested_xp_hour": int(round(r_rest / r_hours)) if r_hours > 0 else None,
                  "repeat_xp_hour": int(round(r_bare / r_hours)) if r_hours > 0 else None}
                 if tripped else None)
        dungeon = {"runs": len(run_rows), "hours": round(d_hours, 2), "kill_xp": int(d_kill_xp), "trips": trips,
                   "quest_xp": int(d_q_xp), "quests": len(dqs), "xp": int(d_kill_xp + d_q_xp), "gold": int(d_gold),
                   "kill_xp_hour": int(round(d_kill_xp / d_hours)) if d_hours > 0 else None,
                   **_rates(d_kill_xp + d_q_xp, d_gold, d_hours)}

    # questing --------------------------------------------------------------------------------------------------
    def in_run(a: float, b: float) -> bool:
        return any(a < hi and b > lo for lo, hi in spans)

    stretches = []
    q_secs = q_xp = 0.0
    recent = [s for s in samples if s[0] >= since]
    for (t0, l0, x0), (t1, l1, x1) in zip(recent, recent[1:]):
        dt = t1 - t0
        if dt <= 0 or dt > GAP_MINUTES * 60 or l1 < l0 or in_run(t0, t1):
            continue
        g = (xp_mod.total(l1) + x1) - (xp_mod.total(l0) + x0)
        g -= sum(q["xp"] for q in dqs if t0 < q["t"] <= t1)
        if g <= 0:          # no XP at all in a stretch: town, the auction house, a flight; not questing
            continue
        stretches.append((t0, t1))
        q_secs += dt
        q_xp += g

    def inside(t: float) -> bool:
        return any(a < t <= b for a, b in stretches)
    q_gold = 0.0
    money = mine(money_df)
    for r in money.to_dict("records") if not money.empty else []:
        t, d = _num(r.get("t")), _num(r.get("d"))
        if t is not None and d and d > 0 and r.get("why") in ("loot", "quest") and inside(t):
            q_gold += d
    q_gold -= sum(q["money"] for q in dqs if inside(q["t"]))
    loot = mine(loot_df)
    for r in loot.to_dict("records") if not loot.empty else []:
        t = _num(r.get("t"))
        if t is None or not inside(t):
            continue
        for x in r.get("items") or []:
            if isinstance(x, dict) and _num(x.get("i")) is not None:
                sell = _num((meta.get(int(x["i"])) or {}).get("sell")) or 0.0
                q_gold += sell * (_num(x.get("q")) or 1)
    q_hours = q_secs / 3600
    questing = {"hours": round(q_hours, 2), "xp": int(q_xp), "gold": int(max(q_gold, 0.0)),
                "measured": q_hours >= MIN_QUEST_HOURS,
                **(_rates(q_xp, max(q_gold, 0.0), q_hours) if q_hours >= MIN_QUEST_HOURS else
                   {"xp_hour": None, "gold_hour": None})}

    level = _num((char or {}).get("level"))
    level = int(level) if level is not None else (run_rows[-1]["level"] if run_rows else None)
    prior = int(xp_mod.rate_for(level)) if level else None
    every = load_runs(runs_df, name)
    history = history_questing(char, {str(r.get("dg")) for r in every}, run_spans=[(r["t"], r["t1"]) for r in every])
    if not run_rows and not questing["measured"]:
        return None
    return {"days": days, "since": datetime.fromtimestamp(since, tz=timezone.utc).date().isoformat(),
            "level": level, "prior_xp_hour": prior, "dungeon": dungeon, "questing": questing, "history": history,
            "runs": run_rows[-LAST_RUNS:][::-1], "verdict": verdict(dungeon, questing, prior, history)}


TRIP_AFTER_HOURS = 3       # dungeon quests turned in this long after a run (before the next) belong to its trip
TRIP_STILL_XP = 1000       # XP under this between samples before a run is travel and forming the group, not play


def trip(run: dict, samples: list[tuple], rests: list[tuple], dqs: list[dict], next_start: float | None) -> dict:
    """The whole trip around one run, from his XP samples: {before_min (the play time before the first pull that
    earned no XP: travel, forming the group; back from the run's start over samples at most GAP_MINUTES apart),
    after_min (run end to the last dungeon quest turned in for it, less any stretch of more than GAP_MINUTES with no
    XP: time away), quest_xp, quests, trip_min, rest_spent (the rested pool his kills drew on in the run)}.
    trip_min is None when no sample sits within GAP_MINUTES of the run's start (the samples began Dec 14)."""
    gap = GAP_MINUTES * 60
    t0, t1 = float(run["t"]), float(run["t1"])
    pos = [(t, xp_mod.total(lv) + x) for t, lv, x in samples]
    before = [(t, v) for t, v in pos if t <= t0 + RUN_PAD]
    out: dict[str, Any] = {"before_min": None, "after_min": None, "quest_xp": 0, "quests": 0, "trip_min": None,
                           "rest_spent": None}
    if not before or t0 - before[-1][0] > gap:
        return out
    start, ref = before[-1]
    for t, v in reversed(before[:-1]):
        if start - t > gap or ref - v > TRIP_STILL_XP:
            break
        start = t
    mine = [q for q in dqs if t1 < q["t"] <= t1 + TRIP_AFTER_HOURS * 3600 and (next_start is None or q["t"] < next_start)]
    end = max((q["t"] for q in mine), default=t1)
    away = 0.0
    inside = [(t, v) for t, v in pos if t1 <= t <= end]
    for (a, va), (b, vb) in zip(inside, inside[1:]):
        if b - a > gap and vb - va < TRIP_STILL_XP:
            away += b - a
    rb = [r for t, r in rests if t <= t0 + RUN_PAD]
    ra = [r for t, r in rests if t0 < t <= t1 + RUN_PAD]
    before_min = max(0.0, (min(t0, before[-1][0]) - start) / 60) if start < t0 else 0.0
    after_min = max(0.0, (end - t1 - away) / 60)
    out.update({"before_min": round(before_min, 1), "after_min": round(after_min, 1),
                "quest_xp": int(sum(q["xp"] for q in mine)), "quests": len(mine),
                "trip_min": round(before_min + (t1 - t0) / 60 + after_min, 1),
                "rest_spent": int(max(0.0, rb[-1] - min(ra))) if rb and ra else None})
    return out


def _k(x: float | None) -> str:
    return "?" if x is None else (f"{x / 1000:.1f}k" if x < 10000 else f"{x / 1000:.0f}k")


def _g(c: float | None) -> str:
    return "?" if c is None else money_fmt(c)


def verdict(dungeon: dict | None, questing: dict, prior: int | None, history: dict | None = None) -> str:
    """One sentence: which paid more XP an hour, and by how much; or why it can't be said yet."""
    q = questing.get("xp_hour") if questing.get("measured") else None
    if not dungeon:
        return "No dungeon run in the window yet."
    d = dungeon.get("xp_hour")
    if not q and history and d:
        lo, hi = history["floor_xp_hour"], history["focused_xp_hour"]
        rng = f"{_k(lo)} with every AFK minute counted, {_k(hi)} in your most focused levels"
        quests = ("" if dungeon.get("quests") else
                  " Dungeon quest turn-ins are not in the dungeon figure yet: they count from Goblin Ledger 0.9.0, which reads the journal's list of dungeon quests.")
        if d >= hi:
            head = f"Dungeons ahead: {_k(d)} XP an hour against questing's {rng} (levels {history['from']}-{history['to']})."
        elif d <= lo * 1.1:
            head = f"Questing ahead: dungeons ran {_k(d)} XP an hour, no better than questing's {rng}."
        else:
            head = (f"Too close to call: dungeons ran {_k(d)} XP an hour, inside questing's {rng}. Questing wins the "
                    "hours you are at the keyboard throughout.")
        return head + quests
    if not q:
        guide = f" (the leveling guide assumes {_k(prior)} XP an hour at your level)" if prior else ""
        quests = "" if dungeon.get("quests") else " Dungeon quests count once Goblin Ledger has logged their turn-ins."
        return (f"Not comparable yet: questing hasn't been measured{guide}. Dungeon kills alone ran "
                f"{_k(dungeon.get('kill_xp_hour'))} XP an hour.{quests}")
    ratio = d / q if d else 0.0
    if 0.9 <= ratio <= 1.1:
        side = "Dungeons and questing are about even in XP an hour"
    elif ratio > 1:
        side = f"Dungeons paid {ratio - 1:.0%} more XP an hour than questing"
    else:
        side = f"Questing paid {(1 / ratio - 1) if ratio else 1:.0%} more XP an hour than dungeons"
    gold = ""
    if dungeon.get("gold_hour") is not None and questing.get("gold_hour") is not None:
        gold = f"; gold an hour {_g(dungeon['gold_hour'])} in dungeons, {_g(questing['gold_hour'])} questing"
    tr = dungeon.get("trips") or {}
    rep = ""
    if tr.get("repeat_xp_hour") and tr.get("repeat_rested_xp_hour"):
        # Dec 21: most of a first clear's lead is its quests; a run with none left is a different trade
        rep = (f" A repeat run with no quests left: {_k(tr['repeat_rested_xp_hour'])} an hour on a full rested bar, "
               f"{_k(tr['repeat_xp_hour'])} without, against questing's {_k(q)}.")
    return side + gold + "." + rep


def lines(s: dict | None) -> list[str]:
    """The coach page's section body (markdown)."""
    if not s:
        return []
    out = []
    d, q = s.get("dungeon"), s["questing"]
    out.append(f"Last {s['days']} days, from Dungeon Journal's run log and Goblin Ledger's XP samples. "
               "Gold is coin plus what a merchant pays for the loot, the same on both sides.")
    out.append("")
    out.append("| | Hours | XP an hour | Gold an hour |")
    out.append("|---|---|---|---|")
    if d:
        qx = f", {_k(d['quest_xp'])} from {d['quests']} dungeon quest{'s' if d['quests'] != 1 else ''}" if d["quests"] else ""
        out.append(f"| Dungeons ({d['runs']} run{'s' if d['runs'] != 1 else ''}{qx}) | {d['hours']:.1f} | "
                   f"{_k(d['xp_hour'])} (kills {_k(d['kill_xp_hour'])}) | {_g(d['gold_hour'])} |")
        tr = d.get("trips")
        if tr and tr.get("xp_hour"):
            out.append(f"| Dungeons, whole trips ({tr['runs']} run{'s' if tr['runs'] != 1 else ''}: getting there, the "
                       f"run, the turn-ins) | {tr['hours']:.1f} | {_k(tr['xp_hour'])} | |")
            out.append(f"| A repeat run (no quests left): with a full rested bar / without | | "
                       f"{_k(tr['repeat_rested_xp_hour'])} / {_k(tr['repeat_xp_hour'])} | |")
    else:
        out.append("| Dungeons | 0 | no run yet | |")
    if q["measured"]:
        out.append(f"| Questing | {q['hours']:.1f} | {_k(q['xp_hour'])} | {_g(q['gold_hour'])} |")
    else:
        # his own RestedXP history, when there is one, is the questing figure, not a guide's (Dec 14 decision)
        pr = ("not measured live: his RestedXP levels below" if s.get("history") else
              f"the guide's pace: {_k(s['prior_xp_hour'])}" if s.get("prior_xp_hour") else "not measured yet")
        out.append(f"| Questing | {q['hours']:.1f} measured | {pr} | not measured yet |")
    h = s.get("history")
    if h:
        out.append(f"| Questing, RestedXP levels {h['from']}-{h['to']} | {h['hours']:.0f} /played | "
                   f"{_k(h['floor_xp_hour'])} floor, {_k(h['focused_xp_hour'])} focused | |")
    out.append("")
    out.append(f"**{s['verdict']}**")
    if h:
        out.append("")
        out.append(f"_RestedXP times a level in /played, which counts AFK minutes, so its {_k(h['floor_xp_hour'])} is a "
                   f"floor; the focused figure is the best quarter of those levels (levels "
                   f"{', '.join(str(x) for x in h['focused_levels'])}). Levels with dungeon kills are left out. Dungeon "
                   "runs are timed from first pull to the end, nearly always full effort, so they are taken as they are._")
    if s.get("runs"):
        out.append("")
        out.append("Recent runs:")
        for r in s["runs"]:
            lv = f" at {r['level']}" if r.get("level") else ""
            tag = " (still open)" if r.get("open") else ("" if r.get("done") else " (not finished)")
            tr = ""
            if r.get("trip_min") is not None:
                tr = (f"; whole trip {r['trip_min']:.0f} min ({r['before_min']:.0f} before, {r['after_min']:.0f} "
                      f"turning in {r['quests']} quest{'s' if r['quests'] != 1 else ''} for {_k(r['quest_xp'])})")
                if r.get("rest_spent"):
                    tr += f", {_k(r['rest_spent'])} of rested bar spent"
            out.append(f"- {r['day'][:10]} {r['dungeon']}{lv}{tag}: {r['minutes']:.0f} min, {_k(r['xp'])} kill XP "
                       f"({_k(r['xp_hour'])} an hour), {_g(r['gold'])} ({_g(r['gold_hour'])} an hour){tr}")
    out.append("")
    out.append("_Dungeon quest XP counts once turned in. The first rows time a run from first pull to the end; a whole "
               "trip adds the play before the first pull that earned no XP (travel, forming the group) and the time to "
               "the last turn-in, less time away. A run shows up after you log "
               "out or /reload; the numbers themselves are timed in game. Greens worth more disenchanted are counted "
               "at the merchant price on both sides._")
    return out


def card_line(s: dict | None) -> str | None:
    """The Discord card's line."""
    if not s or not (s.get("dungeon") or s["questing"]["measured"]):
        return None
    d, q = s.get("dungeon"), s["questing"]
    parts = []
    if d:
        parts.append(f"dungeons {_k(d['xp_hour'])} XP, {_g(d['gold_hour'])} an hour "
                     f"({d['runs']} run{'s' if d['runs'] != 1 else ''})")
    if q["measured"]:
        parts.append(f"questing {_k(q['xp_hour'])} XP, {_g(q['gold_hour'])} an hour ({q['hours']:.1f} h)")
    elif s.get("history"):
        h = s["history"]
        parts.append(f"questing {_k(h['floor_xp_hour'])}-{_k(h['focused_xp_hour'])} XP an hour (levels "
                     f"{h['from']}-{h['to']}, /played with AFK to focused)")
    elif s.get("prior_xp_hour"):
        parts.append(f"questing not measured yet (guide: {_k(s['prior_xp_hour'])} XP an hour)")
    return f"**Dungeons vs questing** ({s['days']} days) " + "; ".join(parts) + "."
