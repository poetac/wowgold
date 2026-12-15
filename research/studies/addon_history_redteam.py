#!/usr/bin/env python3
"""Red team the plan's leveling and dungeon assumptions with the history his other addons kept.

Reads three SavedVariables files from his game folder (read only; nothing is copied into the repository) and prints
aggregates: no party member, loot winner, character or realm name, and never DungeonJournal's `exportKey`.

- RestedXP (`RXPCTrackingData`, per character): per level, /played seconds at start and finish, mob and quest XP.
  /played counts time logged in, AFK included (the owner: many AFK hours while caring for the baby), so an XP an
  hour from it is a FLOOR on his at-keyboard rate, and hours a week from it are a CEILING on his at-keyboard hours.
  Their product (XP a calendar day) has no AFK bias at all.
- DungeonJournal (`ForeverDungeonJournalCharacterDB.runLog.runs`): each run's first kill to last seen, kill XP,
  coin, vendor value of loot, deaths and release-to-return time, and the rolled loot (quality from the item link).
  The owner: his runs are nearly all full effort, so their timings can be trusted. Group forming and travel are NOT
  in a run's minutes.
- DungeonJournal's account file: `flightTimes`, every flight he took with its seconds.

Write-up: research/studies/2026-12-15-addon-history-redteam.md.

Run:  python research/studies/addon_history_redteam.py \
          --rxp ".../WTF/Account/<acct>/<realm>/<char>/SavedVariables/RXPGuides.lua" \
          --fdj ".../WTF/Account/<acct>/<realm>/<char>/SavedVariables/ForeverDungeonJournal.lua" \
          --fdj-account ".../WTF/Account/<acct>/SavedVariables/ForeverDungeonJournal.lua" [--utc-offset -7]
"""
from __future__ import annotations

import argparse
import datetime as dt
import statistics as st
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))
from wowgold import xp  # noqa: E402
from wowgold.luaparse import parse_savedvariables  # noqa: E402


def _load(path: str) -> dict:
    return parse_savedvariables(Path(path).read_text(encoding="utf-8", errors="replace"))


def _date(x) -> dt.datetime | None:
    try:
        return dt.datetime(x["year"], x["month"], x["monthDay"], x["hour"], x["minute"])
    except (TypeError, KeyError, ValueError):
        return None


def levels(rxp: dict) -> list[dict]:
    """One row a level with clean /played boundaries (RestedXP leaves some at 0-2 or missing: those are skipped)."""
    prof = next(iter(rxp["RXPCTrackingData"]["profiles"].values()))
    out = []
    for i, lv in enumerate(prof["levels"]):
        if not isinstance(lv, dict):
            continue
        level = i + 1                       # Lua's levels[L] read as a 0-based list
        ts = lv.get("timestamp") or {}
        s, f = ts.get("started"), ts.get("finished")
        mobs = lv.get("mobs") if isinstance(lv.get("mobs"), dict) else {}
        quests = lv.get("quests") if isinstance(lv.get("quests"), dict) else {}
        out.append({
            "level": level, "start": _date(ts.get("dateStarted")), "end": _date(ts.get("dateFinished")),
            "played_h": (f - s) / 3600 if isinstance(s, (int, float)) and isinstance(f, (int, float)) and s > 10 and f > s
            else None,
            "mob_xp": sum(int(v.get("xp", 0)) for v in mobs.values() if isinstance(v, dict)),
            "quest_xp": sum(sum(z.values()) for z in quests.values() if isinstance(z, dict)),
            "need": xp.TO_NEXT.get(level),
        })
    return out


def runs(fdj: dict, lv_rows: list[dict], utc_offset: float, me: str = "") -> list[dict]:
    """`me`: his character's name, compared with each roll's winner and never printed."""
    off = dt.timedelta(hours=utc_offset)
    out = []
    for r in fdj["ForeverDungeonJournalCharacterDB"]["runLog"]["runs"]:
        t0, t1 = r.get("created") or r.get("firstKill"), r.get("endedAt") or r.get("lastSeen")
        if not t0 or not t1 or t1 - t0 < 300:
            continue                         # zone-ins and resets
        local = dt.datetime.fromtimestamp(t0, dt.timezone.utc).replace(tzinfo=None) + off
        level = max((x["level"] for x in lv_rows if x["start"] and x["start"] <= local), default=None)
        kills = r.get("kills") or []
        blues = mine = 0
        for k in kills:
            for loot in k.get("loot") or []:
                if "IQ3" in str(loot.get("link", "")):          # a blue (rare) roll
                    blues += 1
                    mine += 1 if me and str(loot.get("w") or "").split("-")[0] == me else 0
        out.append({
            "id": r.get("id"), "dungeon": r.get("dungeon"), "level": level, "minutes": (t1 - t0) / 60,
            "kills": len(kills), "xp": sum(int(k.get("x", 0)) for k in kills) + int(r.get("otherXP") or 0),
            "coin_g": (r.get("money") or 0) / 1e4,
            "items_g": (r.get("itemValue") / 1e4) if r.get("itemValue") is not None else None,
            "deaths": int(r.get("deaths") or 0),
            "ghost_min": sum(((e.get("back") or e.get("t")) - e.get("t")) for e in (r.get("exits") or [])
                             if isinstance(e, dict) and e.get("why") == "released") / 60,
            "blues": blues, "blues_won": mine,
            "completed": bool(r.get("completed")),
        })
    return out


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--rxp", required=True)
    ap.add_argument("--fdj", required=True)
    ap.add_argument("--fdj-account")
    ap.add_argument("--utc-offset", type=float, default=-7.0, help="RestedXP's dates are the Mac's local time")
    a = ap.parse_args()

    lv = levels(_load(a.rxp))
    print("level  played_h  xp/h_played  quest_share")
    for x in lv:
        if x["played_h"]:
            tot = x["mob_xp"] + x["quest_xp"]
            print(f"{x['level']:5}  {x['played_h']:8.2f}  {x['need'] / x['played_h']:11.0f}  "
                  f"{(x['quest_xp'] / tot if tot else 0):.0%}")
    for lo, hi in ((20, 29), (30, 37), (42, 46)):
        sel = [x for x in lv if lo <= x["level"] <= hi and x["played_h"]]
        if sel:
            h = sum(x["played_h"] for x in sel)
            print(f"levels {lo}-{hi}: {sum(x['need'] for x in sel) / h:,.0f} XP a played hour over {h:.1f} h")

    # the character folder is <name>-<realm>: his own name, used only to count the rolls he won
    me = Path(a.fdj).resolve().parents[1].name.split("-")[0]
    rs = runs(_load(a.fdj), lv, a.utc_offset, me)
    print("\nrun  level  dungeon                     min   xp/h   coin_g  items_g  deaths  ghost_min  blues")
    for r in rs:
        print(f"{r['id']:>3}  {r['level'] or '?':>5}  {str(r['dungeon'])[:26]:26} {r['minutes']:5.0f} "
              f"{r['xp'] / r['minutes'] * 60:6.0f}  {r['coin_g']:6.2f}  {(r['items_g'] or 0):7.2f}  {r['deaths']:6}  "
              f"{r['ghost_min']:9.1f}  {r['blues']:5}")
    big = [r for r in rs if (r["level"] or 0) >= 37 and r["minutes"] >= 45]
    if big:
        m = sum(r["minutes"] for r in big)
        print(f"\nfull dungeons at 37+: {len(big)} runs, median {st.median(r['minutes'] for r in big):.0f} min, "
              f"{sum(r['xp'] for r in big) / m * 60:,.0f} kill XP an hour, "
              f"{sum(r['coin_g'] + (r['items_g'] or 0) for r in big) / (m / 60):.2f}g an hour (coin + vendor value), "
              f"{sum(r['blues'] for r in big) / len(big):.2f} blues rolled a run, "
              f"{sum(r['blues_won'] for r in big) / len(big):.2f} of them his")

    if a.fdj_account:
        ft = _load(a.fdj_account)["ForeverDungeonJournalDB"].get("flightTimes") or {}
        if ft:
            nodes = {n for k in ft for n in k.split(">")}
            secs = list(ft.values())
            print(f"\nflights: {len(ft)} routes timed, {len(nodes)} flight points, median {st.median(secs) / 60:.1f} "
                  f"min, longest {max(secs) / 60:.1f} min")


if __name__ == "__main__":
    main()
