#!/usr/bin/env python3
"""Where his logged-in time goes: every minute online put in one of five bins, from his own logs.

Accountant Classic counts the minutes he is logged in during each hour of his day (the same clock as /played: the
RestedXP level log's /played per level agrees with it to a few minutes for levels 47 and 48). Goblin Ledger and
Accountant stamp what he does with the game clock: loot windows, quests turned in, gold changes and their reason,
auction and mail actions, flights paid, trainers, and Dungeon Journal's runs from first pull to end. A minute online
is binned by what was recorded in it or the minute either side:

- **dungeon**: inside a Dungeon Journal run of MIN_KILLS kills or more (a minute either side included).
- **field**: a corpse looted, a quest turned in, a fish caught; and a silence of at most FIELD_GAP minutes between two
  of those (the walk to the next creature, a drink).
- **town**: auction house, mail, merchant, repair, trainer; and any silence between two of those (crafting leaves no
  row, so a tailoring evening is town actions with silences between them).
- **travel**: a flight paid, the silence after it up to FLIGHT_CAP minutes (the rest of a longer one is quiet), and a
  silence that ends at the flight master. Walking and riding are not seen: they sit in field's short silences or in
  quiet. With FLIGHT_CAP at 8 the bin is about a third smaller; with no cap about a third larger.
- **quiet**: online with nothing recorded and none of the above: away from the keyboard, waiting for a group, a long
  walk, reading. The logs cannot tell these apart.

What it cannot show: which minutes of a partly online hour he was on (the block is placed where it covers the most
rows, against a neighbouring online hour on a tie); whether a quiet minute was him away or walking; a kill he did not
loot; time in a group that is forming. XP is read from the addon's XP samples (one at most every 15 minutes, and at
each loading screen), spread evenly between two samples at most 20 minutes apart.

Derived numbers only; prints tables and writes nothing. Nothing here acts in the game.

Run:  python research/studies/lost_time.py --ledger datastore/ledger --since 2026-12-14 \
          [--until 2026-12-25] [--char Edgarr] [--exclude "2026-12-23 19:55,2026-12-24 07:45"] [--strip]
"""
from __future__ import annotations

import argparse
import bisect
import collections
import glob
import json
import os
import sys
from datetime import datetime, timedelta, timezone

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "src"))
from wowgold import xp as X  # noqa: E402

TZ = timezone(timedelta(hours=-7))      # America/Phoenix, no daylight time: the clock Accountant's hours are in
MIN_KILLS = 5                           # sessions.MIN_KILLS: a run with fewer kills is a fragment
NEAR = 1                                # a row bins its own minute and this many either side
FIELD_GAP = 5
FLIGHT_CAP = 12
SAMPLE_GAP = 20 * 60                    # xp.measured_rate's gap: two XP samples further apart are not joined
BINS = ("field", "dungeon", "town", "travel", "quiet")
SYM = {"field": "k", "dungeon": "D", "town": "a", "travel": "f", "quiet": "."}


def _rows(ledger: str, kind: str, char: str) -> list[dict]:
    out = []
    for p in sorted(glob.glob(os.path.join(ledger, kind, "*.jsonl"))):
        with open(p) as fh:
            for line in fh:
                r = json.loads(line)
                if r.get("c") == char:
                    out.append(r)
    return sorted(out, key=lambda r: r["t"])


def _local(t: float) -> datetime:
    return datetime.fromtimestamp(t, TZ)


def load(ledger: str, char: str) -> dict:
    acc = _rows(ledger, "accountant", char)
    acc_at = collections.defaultdict(set)
    for r in acc:
        acc_at[r["t"]].add(r["k"])
    ev: list[tuple[int, str]] = []          # (epoch, kind) with kind in field / town / taxi
    for r in _rows(ledger, "loot", char):
        ev.append((r["t"], "field"))
    for r in _rows(ledger, "quests", char):
        ev.append((r["t"], "field"))
    for r in _rows(ledger, "events", char):
        ev.append((r["t"], "field" if r.get("e") in ("catch", "fish_away") else "town"))
    acc_kind = {"LOOT": "field", "QUEST": "field", "AH": "town", "MAIL": "town", "MERCH": "town", "REPAIRS": "town",
                "TRAIN": "town", "TAXI": "taxi"}
    for r in acc:
        if r["k"] in acc_kind:
            ev.append((r["t"], acc_kind[r["k"]]))
    why = {"loot": "field", "quest": "field", "auction": "town", "mail": "town", "merchant": "town",
           "trainer": "town", "flight": "taxi"}
    for r in _rows(ledger, "money", char):
        k = why.get(r["why"])
        if k is None:                       # "other": Accountant's row at the same second says what it was
            near = set().union(*(acc_at.get(r["t"] + d, set()) for d in (-2, -1, 0, 1, 2)))
            k = next((acc_kind[a] for a in ("TAXI", "LOOT", "QUEST", "TRAIN", "MERCH", "REPAIRS") if a in near), None)
        if k:
            ev.append((r["t"], k))
    runs = {}
    for r in _rows(ledger, "runs", char):
        if r.get("kills", 0) >= MIN_KILLS:
            runs[r["id"]] = r               # a run still open is uploaded again: the latest copy
    samples = [(r["t"], X.total(X.sample_level(r["lvl"], r.get("max"))) + r["xp"])
               for r in _rows(ledger, "progress", char) if r.get("k") == "xp"]
    with open(os.path.join(ledger, "accountant_days.json")) as fh:
        days = json.load(fh).get(char, {})
    return {"ev": sorted(ev), "runs": list(runs.values()), "samples": samples, "days": days,
            "quests": _rows(ledger, "quests", char)}


def online_minutes(days: dict, by_min: dict) -> set[int]:
    """The minutes (epoch // 60) he was online: an hour of 58 minutes or more whole, a partial hour as one block."""
    hours = {}
    for day, d in days.items():
        for h, m in d.get("hours", {}).items():
            if m > 0:
                t0 = datetime.strptime(day, "%Y-%m-%d").replace(tzinfo=TZ, hour=int(h))
                hours[int(t0.timestamp())] = int(m)
    on: set[int] = set()
    for t0, m in sorted(hours.items()):
        b = t0 // 60
        if m >= 58:
            on.update(range(b, b + 60))
            continue
        prev, nxt = hours.get(t0 - 3600, 0) > 0, hours.get(t0 + 3600, 0) > 0
        best = None
        for s in range(0, 60 - m + 1):
            cover = sum(1 for i in range(b + s, b + s + m) if i in by_min)
            adj = (1 if s == 0 and prev else 0) + (1 if s == 60 - m and nxt else 0)
            mid = 0 if (prev or nxt) else -abs(s - (60 - m) / 2)
            if best is None or (cover, adj, mid) > best[0]:
                best = ((cover, adj, mid), s)
        on.update(range(b + best[1], b + best[1] + m))
    return on


def classify(data: dict) -> dict[int, str]:
    by_min = collections.defaultdict(collections.Counter)
    for t, k in data["ev"]:
        by_min[t // 60][k] += 1
    on = online_minutes(data["days"], by_min)
    raw = {}
    for mi in on:
        t = mi * 60
        if any(r["t"] - 60 <= t <= r["t1"] + 60 for r in data["runs"]):
            raw[mi] = "dungeon"
            continue
        c = collections.Counter()
        for j in range(mi - NEAR, mi + NEAR + 1):
            for k, n in by_min.get(j, {}).items():
                c[k] += n * (3 if j == mi else 1)
        raw[mi] = c.most_common(1)[0][0] if c else "quiet"
    out = {}
    ms = sorted(raw)
    i = 0
    while i < len(ms):
        k = raw[ms[i]]
        if k != "quiet":
            out[ms[i]] = "travel" if k == "taxi" else k
            i += 1
            continue
        j = i
        while j < len(ms) and raw[ms[j]] == "quiet" and (j == i or ms[j] == ms[j - 1] + 1):
            j += 1
        n = j - i
        before = raw[ms[i - 1]] if i > 0 and ms[i - 1] == ms[i] - 1 else "login"
        after = raw[ms[j]] if j < len(ms) and ms[j] == ms[j - 1] + 1 else "logout"
        if before == "taxi":
            fill = ["travel"] * min(n, FLIGHT_CAP) + ["quiet"] * max(0, n - FLIGHT_CAP)
        elif after == "taxi":
            fill = ["travel"] * n               # on the way to the flight master
        elif before == after == "field" and n <= FIELD_GAP:
            fill = ["field"] * n
        elif before == after == "town":
            fill = ["town"] * n
        else:
            fill = ["quiet"] * n
        for m, lab in zip(ms[i:j], fill):
            out[m] = lab
        i = j
    return out


def xp_between(samples: list[tuple], t0: float, t1: float) -> float:
    ts = [s[0] for s in samples]

    def at(t: float) -> float:
        i = bisect.bisect_right(ts, t)
        if i == 0:
            return samples[0][1]
        if i == len(samples):
            return samples[-1][1]
        (ta, a), (tb, b) = samples[i - 1], samples[i]
        return a if tb - ta > SAMPLE_GAP else a + (b - a) * (t - ta) / (tb - ta)

    return at(t1) - at(t0) if samples else 0.0


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--ledger", required=True, help="the data branch's ledger/ directory")
    ap.add_argument("--char", default="Edgarr")
    ap.add_argument("--since", default="2026-12-14", help="first local day (Accountant's record starts Dec 14, 2026)")
    ap.add_argument("--until", default=None, help="last local day, inclusive")
    ap.add_argument("--exclude", action="append", default=[],
                    help='"YYYY-MM-DD HH:MM,YYYY-MM-DD HH:MM" local: a window shown apart (a profession evening)')
    ap.add_argument("--strip", action="store_true", help="print each online hour minute by minute")
    a = ap.parse_args()

    data = load(a.ledger, a.char)
    lab = classify(data)
    lo = datetime.strptime(a.since, "%Y-%m-%d").replace(tzinfo=TZ).timestamp() // 60
    hi = ((datetime.strptime(a.until, "%Y-%m-%d").replace(tzinfo=TZ) + timedelta(days=1)).timestamp() // 60
          if a.until else float("inf"))
    lab = {m: v for m, v in lab.items() if lo <= m < hi}
    if not lab:
        sys.exit("no online minutes in that window")
    wins = []
    for w in a.exclude:
        s, e = (datetime.strptime(x.strip(), "%Y-%m-%d %H:%M").replace(tzinfo=TZ).timestamp() // 60
                for x in w.split(","))
        wins.append((s, e))

    def apart(m: int) -> bool:
        return any(s <= m < e for s, e in wins)

    def table(title: str, ms: list[int], total_xp: float | None = None) -> None:
        c = collections.Counter(lab[m] for m in ms)
        n = len(ms)
        xp = sum(xp_between(data["samples"], m * 60, m * 60 + 60) for m in ms)
        if total_xp is not None:
            xp = total_xp                       # the samples' own first-to-last difference: no minute is missed
        print(f"\n{title}: {n / 60:.1f} h online, {xp / 1000:.0f}k XP, "
              f"{xp / (n / 60) / 1000:.1f}k XP an hour online" if n else f"\n{title}: nothing")
        for k in BINS:
            print(f"  {k:8s} {c[k] / 60:5.1f} h  {100 * c[k] / n:3.0f}%")

    ms = sorted(lab)
    print(f"{a.char}, {_local(ms[0] * 60):%b %d %H:%M} to {_local(ms[-1] * 60):%b %d %H:%M} Phoenix")
    inwin = [p for t, p in data["samples"] if ms[0] * 60 - 600 <= t <= ms[-1] * 60 + 600]
    table("All of it", ms, inwin[-1] - inwin[0] if inwin else None)
    if wins:
        table("Inside the windows shown apart", [m for m in ms if apart(m)])
        table("Outside them", [m for m in ms if not apart(m)])

    print("\nday     online  field  dung   town travel  quiet |    XP  XP/h online  quest XP")
    byday = collections.defaultdict(list)
    for m in ms:
        byday[_local(m * 60).strftime("%m-%d")].append(m)
    for d, dm in sorted(byday.items()):
        c = collections.Counter(lab[m] for m in dm)
        xp = sum(xp_between(data["samples"], m * 60, m * 60 + 60) for m in dm)
        qx = sum(r["xp"] for r in data["quests"] if _local(r["t"]).strftime("%m-%d") == d and lo <= r["t"] // 60 < hi)
        print(f"{d}   {len(dm) / 60:5.1f}  " + "  ".join(f"{c[k] / 60:5.1f}" for k in BINS)
              + f" | {xp / 1000:4.0f}k  {xp / (len(dm) / 60) / 1000:5.1f}k      {qx / 1000:4.0f}k")

    quiet = []
    i = 0
    while i < len(ms):
        if lab[ms[i]] != "quiet":
            i += 1
            continue
        j = i
        while j < len(ms) and lab[ms[j]] == "quiet" and (j == i or ms[j] == ms[j - 1] + 1):
            j += 1
        quiet.append((ms[i], j - i))
        i = j
    long = [q for q in quiet if q[1] >= 10]
    print(f"\nQuiet stretches: {len(quiet)}, of them {len(long)} of 10 minutes or more "
          f"({sum(n for _m, n in long) / 60:.1f} h):")
    for m, n in long:
        print(f"  {_local(m * 60):%b %d %H:%M}  {n} min")
    flights = [t for t, k in data["ev"] if k == "taxi" and lo <= t // 60 < hi]
    paid = sorted({t // 5 for t in flights})          # Accountant and the addon both log a flight: one per 5 seconds
    print(f"\nFlights paid: {len(paid)}")

    if a.strip:
        print()
        hours = sorted({m // 60 for m in ms})
        for h in hours:
            s = "".join(SYM[lab[m]] if m in lab else " " for m in range(h * 60, h * 60 + 60))
            xp = xp_between(data["samples"], h * 3600, h * 3600 + 3600)
            print(f"{_local(h * 3600):%m-%d %H}  {s}  {xp / 1000:5.1f}k")


if __name__ == "__main__":
    main()
