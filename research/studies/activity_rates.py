#!/usr/bin/env python3
"""Gold an hour and XP an hour by activity, from the history his addons kept before Accountant Classic (Dec 15, 2026).

Writes the history half of `config/measured_rates.yaml` (aggregates only): what `wowgold.rates` uses until his synced
logs (Accountant Classic, Goblin Ledger's XP samples, Dungeon Journal runs from addon 0.9.0) hold enough hours of
their own. Nothing is copied into the repository but the numbers printed: no party member, loot winner, realm, GUID
or `exportKey`.

Inputs (read only):
- RestedXP (`RXPCTrackingData`, per character): per level, /played seconds and the wall clock at its start and end,
  mob and quest XP. /played counts every minute logged in, AFK included, so its rates are per LOGGED-IN hour.
- Dungeon Journal (`ForeverDungeonJournalCharacterDB.runLog.runs`): each run's minutes (first pull to end), kill XP,
  coin, the merchant value of his loot (`itemValue`), and the blues he won (the rolls whose winner is his character).
- The data branch: `state/gold_history.json` (his gold at the last save of each market day, mail included) and the
  auction log (`ledger/events/`: `sold` net of the cut, `buy` totals).

Questing gold (the method, stated so the yaml can be read without this file):
  gold earned outside the auction house = the change in his gold over a window of market days
      - auction sales (net) + auction purchases + a goal bought in the window (riding, `capital.reserve_goals`).
  It is NET of training, repairs and flights (costs of leveling) and includes coin, quest rewards and merchant sales.
  Gathered goods sold on the auction house are not in it: they are the auction activity.
  The window's logged-in hours come from RestedXP. A market day ends at 10:00 UTC (3 am in Phoenix), when he is
  offline, but RestedXP only knows /played at level-ups: the hours of a window whose ends fall inside a level are
  bounded by that level's whole /played (low: none of it inside the window; high: all of it) and the middle is the
  straight-line share by wall clock. Rate range = gold over the high and the low hours.

Run:  python research/studies/activity_rates.py \\
          --rxp ".../WTF/Account/<acct>/<realm>/<char>/SavedVariables/RXPGuides.lua" \\
          --fdj ".../WTF/Account/<acct>/<realm>/<char>/SavedVariables/ForeverDungeonJournal.lua" \\
          --data datastore --from 2026-12-11 --to 2026-12-13 [--goal-gold 90 --goal-day 2026-12-12]
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from addon_history_redteam import _date, _load, levels  # noqa: E402

UTC = dt.timezone.utc
C = 10_000


def anchors(rxp: dict, utc_offset: float) -> list[tuple[dt.datetime, float, int]]:
    """(wall clock UTC, /played seconds, level) at every level start and finish RestedXP logged cleanly."""
    prof = next(iter(rxp["RXPCTrackingData"]["profiles"].values()))
    out = set()
    for i, lv in enumerate(prof["levels"]):
        if not isinstance(lv, dict):
            continue
        ts = lv.get("timestamp") or {}
        for dk, pk in (("dateStarted", "started"), ("dateFinished", "finished")):
            d, p = _date(ts.get(dk)), ts.get(pk)
            if d and isinstance(p, (int, float)) and p > 10:
                out.add(((d - dt.timedelta(hours=utc_offset)).replace(tzinfo=UTC), float(p), i + 1))
    return sorted(out)


def played_bounds(anc: list, t: dt.datetime) -> tuple[float, float, float] | None:
    """(low, mid, high) /played seconds at wall time t: the level's start and end, and the straight line between."""
    for (a, pa, _), (b, pb, _) in zip(anc, anc[1:]):
        if a <= t <= b:
            share = (t - a) / (b - a) if b > a else 0.0
            return pa, pa + (pb - pa) * share, pb
    return None


def market_end(day: str) -> dt.datetime:
    return dt.datetime.fromisoformat(day).replace(tzinfo=UTC) + dt.timedelta(days=1, hours=10)


def auction_flows(data: Path, t0: dt.datetime, t1: dt.datetime) -> tuple[int, int]:
    """(sales net of the cut, purchases) in copper between t0 and t1, from his own auction log."""
    sold = bought = 0
    for f in sorted((data / "ledger" / "events").glob("*.jsonl")):
        for line in f.read_text(encoding="utf-8").splitlines():
            e = json.loads(line)
            if e.get("c") == "auctionator" or not isinstance(e.get("t"), (int, float)):
                continue
            t = dt.datetime.fromtimestamp(e["t"], UTC)
            if not t0 <= t < t1:
                continue
            if e.get("e") == "sold":
                sold += int(e.get("net") or 0)
            elif e.get("e") == "buy":
                bought += int(e.get("total") or 0)
    return sold, bought


def questing(rxp: dict, data: Path, d_from: str, d_to: str, goal_c: int, utc_offset: float) -> dict:
    gold = dict(json.loads((data / "state" / "gold_history.json").read_text(encoding="utf-8"))["points"])
    prev = (dt.date.fromisoformat(d_from) - dt.timedelta(days=1)).isoformat()
    t0, t1 = market_end(prev), market_end(d_to)
    anc = anchors(rxp, utc_offset)
    p0, p1 = played_bounds(anc, t0), played_bounds(anc, t1)
    if p0 is None or p1 is None or prev not in gold or d_to not in gold:
        raise SystemExit("the window's ends need a gold point and a RestedXP level around them")
    sold, bought = auction_flows(data, t0, t1)
    earned = gold[d_to] - gold[prev] - sold + bought + goal_c
    hours = {"low": (p1[0] - p0[2]) / 3600, "mid": (p1[1] - p0[1]) / 3600, "high": (p1[2] - p0[0]) / 3600}
    lv = [x for x in levels(rxp) if x["played_h"] and x["start"] and x["end"]
          and t0 <= x["start"].replace(tzinfo=UTC) - dt.timedelta(hours=utc_offset)
          and x["end"].replace(tzinfo=UTC) - dt.timedelta(hours=utc_offset) <= t1 + dt.timedelta(hours=12)]
    per_level = {x["level"]: round(x["need"] / x["played_h"]) for x in lv}
    xp_h = sum(x["need"] for x in lv) / sum(x["played_h"] for x in lv) if lv else None
    return {
        "window": [d_from, d_to], "levels": [min(per_level), max(per_level)] if per_level else None,
        "gold_c": int(earned), "auction_sold_c": sold, "auction_bought_c": bought, "goal_added_c": goal_c,
        "hours": {k: round(v, 1) for k, v in hours.items()},
        "gold_hour_c": {"low": int(earned / hours["high"]), "mid": int(earned / hours["mid"]),
                        "high": int(earned / hours["low"])},
        "xp_hour": {"low": min(per_level.values()), "mid": int(xp_h), "high": max(per_level.values())} if lv else None,
        "xp_hours": round(sum(x["played_h"] for x in lv), 1), "xp_per_level": per_level,
    }


def dungeons(fdj: dict, rxp: dict, me: str, utc_offset: float, min_level: int) -> list[dict]:
    lv = levels(rxp)
    off = dt.timedelta(hours=utc_offset)
    by: dict[str, dict] = {}
    for r in fdj["ForeverDungeonJournalCharacterDB"]["runLog"]["runs"]:
        t0, t1 = r.get("created") or r.get("firstKill"), r.get("endedAt") or r.get("lastSeen")
        kills = r.get("kills") or []
        if not t0 or not t1 or t1 - t0 < 300 or len(kills) < 5:
            continue
        local = dt.datetime.fromtimestamp(t0, UTC).replace(tzinfo=None) + off
        level = max((x["level"] for x in lv if x["start"] and x["start"] <= local), default=None)
        if level is None or level < min_level:
            continue
        name = str(r.get("dungeon") or "?")
        d = by.setdefault(name, {"name": name, "runs": 0, "minutes": 0.0, "kill_xp": 0, "coin_c": 0, "vendor_c": 0,
                                 "blues_won": 0, "levels": [level, level], "last": None})
        d["runs"] += 1
        d["minutes"] += (t1 - t0) / 60
        d["kill_xp"] += sum(int(k.get("x", 0)) for k in kills) + int(r.get("otherXP") or 0)
        d["coin_c"] += int(r.get("money") or 0)
        d["vendor_c"] += int(r.get("itemValue") or 0)
        d["blues_won"] += sum(1 for k in kills for x in k.get("loot") or []
                              if "IQ3" in str(x.get("link", "")) and str(x.get("w") or "").split("-")[0] == me)
        d["levels"] = [min(d["levels"][0], level), max(d["levels"][1], level)]
        d["last"] = dt.datetime.fromtimestamp(t0, UTC).date().isoformat()
    out = []
    for d in by.values():
        d["minutes"] = round(d["minutes"])
        out.append(d)
    return sorted(out, key=lambda d: d["last"] or "")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--rxp", required=True)
    ap.add_argument("--fdj", required=True)
    ap.add_argument("--data", required=True, help="a copy of the data branch")
    ap.add_argument("--from", dest="d_from", required=True, help="first market day of the questing window")
    ap.add_argument("--to", dest="d_to", required=True, help="last market day of the questing window")
    ap.add_argument("--goal-gold", type=float, default=0.0, help="gold of a goal bought inside the window")
    ap.add_argument("--min-level", type=int, default=30, help="dungeon runs from this level on")
    ap.add_argument("--utc-offset", type=float, default=-7.0, help="RestedXP's dates are the Mac's local time")
    a = ap.parse_args()
    rxp, fdj = _load(a.rxp), _load(a.fdj)
    me = Path(a.fdj).resolve().parents[1].name.split("-")[0]       # only to count his own rolls; never printed
    q = questing(rxp, Path(a.data), a.d_from, a.d_to, int(a.goal_gold * C), a.utc_offset)
    ds = dungeons(fdj, rxp, me, a.utc_offset, a.min_level)
    print(json.dumps({"questing": q, "dungeons": ds}, indent=1))


if __name__ == "__main__":
    main()
