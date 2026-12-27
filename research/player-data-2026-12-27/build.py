"""Guesses checked against recorded player data (Dec 27, 2026).

Rebuilds every number in README.md from four recorded sources, none of them edited here:
- EG Link output (github.com/JIVESCORP/eg-link-output-wowf, CC BY 4.0, data from Efficient Games,
  https://efficient.games): loot windows, need/greed rolls, quest turn-ins, creatures, every live build summed.
- Polestar (github.com/fitzforge/polestar): data/route-levels.json, the levels players' recordings start and
  finish each leveling guide at.
- wowsims/forever assets/database/db.json: which boss drops which item, and boss zones.
- His own records on the data branch: ledger/quests (turn-ins with XP) and the synced Goblin Ledger file
  (dungeon run log with start and end times).

    git clone --depth 1 https://github.com/JIVESCORP/eg-link-output-wowf /tmp/eg
    git clone --depth 1 https://github.com/fitzforge/polestar /tmp/polestar
    curl -sLo /tmp/db.json https://raw.githubusercontent.com/wowsims/forever/master/assets/database/db.json
    git worktree add datastore origin/data
    python research/player-data-2026-12-27/build.py --eg /tmp/eg --polestar /tmp/polestar --db /tmp/db.json \
        --data datastore --csv research/player-data-2026-12-27/drop-rates.csv
"""
from __future__ import annotations

import argparse
import collections
import csv
import glob
import json
import math
import os
import re
import statistics as st
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, "src"))
from wowgold import xp as X  # noqa: E402

REAL = "3469"            # Tarnished Undermine Real, a currency in loot windows
SATCHEL = "item:271994"  # Undermine Satchel
BEADS = "263439"         # Deadwood Tribal Beads
ST_AREA, BLACKMAW_AREA, UNGORO_AREA = 1417, 16554, 490


def builds(eg: str) -> list[str]:
    return sorted(glob.glob(os.path.join(eg, "data", "wowf", "1.*")))


def load(eg: str, name: str):
    for b in builds(eg):
        p = os.path.join(b, name + ".json")
        if os.path.exists(p):
            with open(p) as fh:
                yield os.path.basename(b), json.load(fh)


def interval(k: int, n: int, z: float = 1.0) -> tuple[float, float]:
    """Wilson interval, one standard deviation (about 68%)."""
    p = k / n
    den = 1 + z * z / n
    c = (p + z * z / (2 * n)) / den
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return max(0.0, c - h), min(1.0, c + h)


def reals(eg: str, db: dict) -> None:
    zone = {n["id"]: n.get("zoneId") for n in db["npcs"]}
    zname = {z["id"]: z["name"] for z in db["zones"]}
    name = {n["id"]: n["name"] for n in db["npcs"]}
    per = collections.defaultdict(lambda: [0, 0, 0])
    zero = collections.defaultdict(int)
    satchel = [0, collections.Counter(), 0]
    loot_builds = collections.defaultdict(set)
    for b, d in load(eg, "loot"):
        for k, s in d["sources"].items():
            head = k.split("|")[0]
            if k.startswith(SATCHEL):
                satchel[0] += s["windows"]
                satchel[2] += s.get("currencies", {}).get(REAL, {}).get("drops", 0)
                for i, v in s.get("items", {}).items():
                    satchel[1][i] += v["drops"]
            if not head.startswith("npc:") or "spell:" in k:
                continue
            n = int(head[4:])
            c = s.get("currencies", {}).get(REAL)
            if c:
                a = per[n]
                a[0] += s["windows"]
                a[1] += c["drops"]
                a[2] += c.get("quantity", c["drops"])
                loot_builds[zone.get(n)].add(b)
            elif n in (9018, 9025):           # High Interrogator Gerstahn, Lord Roccor: listed at 0
                zero[n] += s["windows"]
    print("## 1. Undermine Reals in loot windows\n")
    print("| dungeon | bosses seen dropping | windows with a Real / boss windows | more than one a kill |")
    print("|---|---|---|---|")
    byz = collections.defaultdict(list)
    for n, a in per.items():
        byz[zname.get(zone.get(n), "?")].append((name.get(n, str(n)), a))
    for z, rows in sorted(byz.items(), key=lambda r: -len(r[1])):
        w = sum(a[0] for _, a in rows)
        dr = sum(a[1] for _, a in rows)
        many = ", ".join(f"{nm} {a[2] / a[1]:.0f}" for nm, a in rows if a[2] > a[1] * 1.2)
        print(f"| {z} | {len(rows)} | {dr} / {w} | {many or '-'} |")
    print(f"\nGerstahn and Roccor (BRD, listed at 0): {sum(zero.values())} windows, no Real.")
    print(f"Undermine Satchels opened: {satchel[0]}, Reals inside: {satchel[2]}.")
    # who ran Sunken Temple and Blackmaw Hold in the builds whose loot shows their Reals
    quests = {}
    for _, d in load(eg, "quests.enUS"):
        quests.update(d["quests"])
    st_q = {q for q, x in quests.items() if x.get("zoneAreaId") in (ST_AREA, BLACKMAW_AREA)}
    print("\nQuest turn-ins inside Sunken Temple (S) and Blackmaw Hold (B), by character level, per build:")
    for b, d in load(eg, "turn_ins"):
        lv = collections.Counter()
        for q in st_q:
            for o in d["quests"].get(q, []):
                tag = "S" if quests[q].get("zoneAreaId") == ST_AREA else "B"
                lv[f"{tag}{o['level']}"] += o.get("sources", 1)
        if lv:
            print(f"- {b}: {dict(sorted(lv.items()))}")
    print()


def drops(eg: str, db: dict, bis: str, notes: list[str], out_csv: str | None) -> None:
    enc2npc = collections.defaultdict(set)
    for _, d in load(eg, "encounters"):
        for e, v in d["encounters"].items():
            for n in v.get("bosses", []):
                enc2npc[e].add(str(n))
    solo = collections.defaultdict(lambda: [0, collections.Counter()])
    grp = collections.defaultdict(lambda: [0, collections.Counter()])
    rolls = collections.defaultdict(lambda: [0, collections.Counter()])
    for _, d in load(eg, "loot"):
        for k, s in d["sources"].items():
            parts = k.split("|")
            if not parts[0].startswith("npc:") or any(p.startswith("spell:") for p in parts):
                continue
            g = (grp if "group" in parts else solo)[parts[0][4:]]
            g[0] += s["windows"]
            for i, v in s.get("items", {}).items():
                g[1][i] += v["drops"]
        for k, v in d.get("rolls", {}).items():
            e, t = re.match(r"encounter:(\d+)\|threshold:(\d+)", k).groups()
            if t not in ("2", "3"):
                continue
            for n in enc2npc.get(e, ()):
                r = rolls[n]
                r[0] += v["kills"] + v["unconfirmed"]
                for i, x in v.get("items", {}).items():
                    r[1][i] += x["drops"]
    items = {i["id"]: i for i in db["items"]}
    name = {n["id"]: n["name"] for n in db["npcs"]}
    text = "".join(open(p).read() for p in notes)
    want = {}
    with open(bis) as fh:
        for x in csv.DictReader(fh):
            if x["kind"] in ("dungeon", "T0.5"):
                want.setdefault(int(x["id"]), x)
    rows = []
    for iid, x in want.items():
        for s in items.get(iid, {}).get("sources", []):
            n = s.get("drop", {}).get("npcId")
            if not n:
                continue
            n = str(n)
            k = v = 0
            how = ""
            if rolls[n][0] >= 5:              # rolls see every item at the threshold, whoever looted first
                k, v, how = rolls[n][1][str(iid)], rolls[n][0], "group rolls"
            if solo[n][0] > v:                # one player looting every corpse
                k, v, how = solo[n][1][str(iid)], solo[n][0], "solo corpses"
            if v == 0 and grp[n][0]:          # undercounts: another member may have looted first
                k, v, how = grp[n][1][str(iid)], grp[n][0], "group corpses (low)"
            if not v:
                continue
            m = re.search(re.escape(x["name"]) + r"[^%|]{0,80}?(\d+\.?\d*)%", text)
            lo, hi = interval(k, v)
            rows.append({"item": x["name"], "id": iid, "spec": x["spec"], "slot": x["slot"],
                         "boss": name.get(int(n), n), "drops": k, "kills": v, "seen_pct": round(100 * k / v, 1),
                         "range_68pct": f"{100 * lo:.0f}-{100 * hi:.0f}", "how": how,
                         "wowhead_pct": m.group(1) if m else ""})
    seen, uniq = set(), []
    for r in sorted(rows, key=lambda r: (r["boss"], r["item"])):
        if r["item"] not in seen:
            seen.add(r["item"])
            uniq.append(r)
    if out_csv:
        with open(out_csv, "w", newline="") as fh:
            w = csv.DictWriter(fh, fieldnames=list(uniq[0]))
            w.writeheader()
            w.writerows(uniq)
    print("## 2. Drop rates: players' records against Wowhead's\n")
    k = e = var = n = 0
    for r in uniq:
        if r["wowhead_pct"] and r["kills"] >= 9 and not r["how"].startswith("group corpses"):
            p = float(r["wowhead_pct"]) / 100
            k += r["drops"]
            e += r["kills"] * p
            var += r["kills"] * p * (1 - p)
            n += 1
    print(f"{len(uniq)} of his dungeon and T0.5 items have player records. On the {n} with a Wowhead rate and 9+ "
          f"kills, players saw {k} drops where Wowhead's rates expect {e:.1f} (sd {math.sqrt(var):.1f}).\n")
    print("| item | boss | players: drops / kills | seen | 68% range | Wowhead |")
    print("|---|---|---|---|---|---|")
    for r in uniq:
        if r["item"].startswith("Devout") or (r["wowhead_pct"] and r["kills"] >= 9):
            print(f"| {r['item']} | {r['boss']} | {r['drops']} / {r['kills']} ({r['how']}) | {r['seen_pct']}% | "
                  f"{r['range_68pct']}% | {r['wowhead_pct'] + '%' if r['wowhead_pct'] else '-'} |")
    print()


def zone_xp(eg: str, polestar: str, ledger: str, hyjal_csv: str) -> None:
    with open(os.path.join(polestar, "data", "route-levels.json")) as fh:
        rl = json.load(fh)

    def tot(lv: float) -> float:
        return X.total(int(lv), lv - int(lv))

    print("## 3. XP in Un'Goro and Mount Hyjal\n")
    print("Polestar players' recordings, Horde (median start and finish level of each guide, players):\n")
    for g, (a, b, ppl) in sorted(rl["recorded"]["Horde"].items()):
        if "50-60" in g:
            print(f"- {g.split('/')[-1]}: {a} -> {b}, {ppl} players, {(tot(b) - tot(a)) / 1000:.0f}k XP")
    quests = {}
    for _, d in load(eg, "quests.enUS"):
        quests.update(d["quests"])
    turn = collections.defaultdict(list)
    for _, d in load(eg, "turn_ins"):
        for q, obs in d["quests"].items():
            turn[q].extend(obs)
    ug = []
    for q, x in quests.items():
        if x.get("zoneAreaId") == UNGORO_AREA:
            ob = [o["xp"] for o in turn.get(q, []) if o.get("faction") == "Horde" and 52 <= o["level"] <= 56 and o.get("xp")]
            if ob:
                ug.append(max(ob))
    with open(hyjal_csv) as fh:
        hy = [int(r["xp_base"]) for r in csv.DictReader(fh)]
    mine = []
    for p in glob.glob(os.path.join(ledger, "quests", "*.jsonl")):
        with open(p) as fh:
            mine += [r["xp"] for r in map(json.loads, fh) if r["c"] == "Edgarr" and 47 <= r["lvl"] <= 53]
    print(f"\nXP a quest: his own turn-ins at 47-53 {st.mean(mine):,.0f} (n {len(mine)}); Un'Goro, Horde players at "
          f"52-56 {st.mean(ug):,.0f} (n {len(ug)}); Mount Hyjal's 97 route quests {st.mean(hy) * 1.03:,.0f} "
          f"(base x 1.03)\n")


def runs(sync_lua: str) -> None:
    s = open(sync_lua).read()
    i = s.index('["runs"] = {')
    j = s.index("{", i)
    depth = 0
    for k in range(j, len(s)):
        depth += {"{": 1, "}": -1}.get(s[k], 0)
        if depth == 0:
            break
    print("## 4. His own dungeon runs (Dungeon Journal run log, start to end)\n")
    print("| dungeon | minutes | kills | kill XP |")
    print("|---|---|---|---|")
    for body in re.findall(r"\{([^{}]*)\}", s[j + 1:k]):
        kv = dict(re.findall(r'\["(\w+)"\] = "?([^",\n]*)"?,', body))
        if kv.get("c") == "Edgarr" and kv.get("done") == "true" and int(kv.get("kills", 0)) >= 150:
            print(f"| {kv['dg']} | {(int(kv['t1']) - int(kv['t'])) / 60:.0f} | {kv['kills']} | {int(kv['kxp']):,} |")
    print()


def beads(eg: str) -> None:
    win = got = 0
    for _, d in load(eg, "loot"):
        for k, s in d["sources"].items():
            it = s.get("items", {}).get(BEADS)
            if it is not None or k.split("|")[0] in ("npc:252063", "npc:252096", "npc:252116"):
                win += s["windows"]
                got += it["drops"] if it else 0
    lo, hi = interval(got, win)
    print(f"## 5. Deadwood Tribal Beads\n\nDeadwood corpses looted in Hyjal: {win}, beads: {got} "
          f"({100 * got / win:.0f}%, 68% range {100 * lo:.0f}-{100 * hi:.0f}%).\n")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--eg", required=True)
    ap.add_argument("--polestar", required=True)
    ap.add_argument("--db", required=True)
    ap.add_argument("--data", required=True, help="a worktree of the data branch")
    ap.add_argument("--hyjal-csv", default=os.path.join(ROOT, "research/priest/notes-2026-12-27-hyjal/hyjal-horde-route.csv"))
    ap.add_argument("--csv", default=None)
    a = ap.parse_args()
    with open(a.db) as fh:
        db = json.load(fh)
    notes = [os.path.join(ROOT, "research/endgame/notes-2026-12-25", f)
             for f in ("06-dungeons-60.md", "04-tier05-valthalak.md")]
    reals(a.eg, db)
    drops(a.eg, db, os.path.join(ROOT, "research/priest/bis-60-items.csv"), notes, a.csv)
    if os.path.exists(a.hyjal_csv):
        zone_xp(a.eg, a.polestar, os.path.join(a.data, "ledger"), a.hyjal_csv)
    runs(glob.glob(os.path.join(a.data, "sync", "acct-*", "WowGold.lua"))[0])
    beads(a.eg)


if __name__ == "__main__":
    main()
