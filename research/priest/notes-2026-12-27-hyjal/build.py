"""Rebuild the Mount Hyjal tables of ../hyjal.md from two open Forever datasets.

    git clone --depth 1 https://github.com/fitzforge/polestar /tmp/polestar
    git clone --depth 1 https://github.com/JIVESCORP/eg-link-output-wowf /tmp/eglink
    python build.py /tmp/polestar /tmp/eglink

Polestar (GPL-3.0 data, CC BY 4.0 notes): quest levels, XP, prerequisites, the Mount Hyjal guide's order.
EG Link output (CC BY 4.0, data from Efficient Games, https://efficient.games): what turn-ins paid players
(XP, money, reputation), quest rewards as the server describes them, solo kill XP by character and mob level,
and the prerequisites learned from the order players did quests in.
Writes hyjal-horde-route.csv and prints the totals, the kill XP fit and the prerequisite checks.
"""
import collections
import csv
import json
import os
import re
import sys

PS, EG = sys.argv[1], sys.argv[2]
DB = os.path.join(PS, "forever-db", "data")
GUIDE = os.path.join(PS, "guides", "forever", "50-60", "mount-hyjal.guide")
WOWF = os.path.join(EG, "data", "wowf")
BUILDS = sorted(os.listdir(WOWF), key=lambda b: [int(x) for x in b.split(".")])
FACTIONS = {2747: "Barkskin", 2765: "Guardians", 609: "Cenarion Circle"}
TIER = {1: 10, 2: 25, 3: 50, 4: 75, 5: 100, 6: 150, 7: 200}  # fitted on 4,000+ recorded turn-ins


def jsonl(name):
    with open(os.path.join(DB, name)) as f:
        return [json.loads(line) for line in f]


def each_build(name):
    for b in BUILDS:
        p = os.path.join(WOWF, b, name)
        if os.path.exists(p):
            with open(p) as f:
                yield json.load(f)


Q = {d["id"]: d for d in jsonl("quest.jsonl")}
ITEM = {d["id"]: d.get("name") for d in jsonl("item.jsonl")}
SERVER = {}
for d in each_build("quests.enUS.json"):  # newest build wins
    SERVER.update({int(k): v for k, v in d.get("quests", {}).items()})
TURNINS = collections.defaultdict(list)
for d in each_build("turn_ins.json"):
    for k, obs in d.get("quests", {}).items():
        TURNINS[int(k)].extend(obs)

# The guide's Horde turn-ins in order, by part.
part, seen, rows = 1, set(), []
for line in open(GUIDE):
    if line.startswith("# Mount Hyjal part 2"):
        part = 2
    if line.startswith("# Mount Hyjal part 3"):
        part = 3
    m = re.match(r"\s*turnin\s+(\d+)", line)
    if not m or int(m.group(1)) in seen:
        continue
    qid = int(m.group(1))
    seen.add(qid)
    q = Q.get(qid, {})
    if q.get("side") == 1:
        continue
    rw = SERVER.get(qid, {}).get("rewards", {})
    rep = []
    for r in rw.get("reputation", []):
        if r["factionId"] in FACTIONS:
            amount = r["override"] // 100 if r.get("override") else TIER.get(r.get("tier"), 0)
            rep.append(f"{FACTIONS[r['factionId']]} {amount}")
    items = [ITEM.get(i["itemId"], str(i["itemId"])) for i in rw.get("items", []) + rw.get("choices", [])]
    recorded = sum(1 for o in TURNINS[qid] if o.get("xp"))
    rows.append([part, qid, q.get("title"), q.get("min_level", ""), q.get("level"), q.get("xp", 0),
                 round(rw.get("money", 0) / 100), "; ".join(rep), "; ".join(items[:4]), recorded])

with open("hyjal-horde-route.csv", "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["part", "quest", "title", "min_level", "quest_level", "xp_base", "money_silver", "reputation",
                "rewards", "turnins_recorded"])
    w.writerows(rows)
for p in (1, 2, 3):
    r = [x for x in rows if x[0] == p]
    print(f"part {p}: {len(r)} quests, {sum(x[5] for x in r):,} base XP, {sum(x[6] for x in r) / 100:.1f}g")
ratios = collections.Counter()
for x in rows:
    for o in TURNINS[x[1]]:
        if o.get("xp") and o.get("level", 60) < 60 and x[5]:
            ratios[round(o["xp"] / x[5], 2)] += 1
print("recorded turn-in XP / base XP:", dict(ratios))

# Solo kill XP of normal mobs, players' records: fit (5 x mob level + 45) x k x (1 - gap / Z).
xp = collections.defaultdict(collections.Counter)
classes = {}
for d in each_build("creatures.json"):
    for n, c in d.get("creatures", {}).items():
        classes[n] = c.get("classifications", classes.get(n, []))
        for key, vals in c.get("xp", {}).items():
            a, b = map(int, key.split(":"))
            for v, cnt in vals.items():
                xp[(n, a, b)][int(v)] += cnt
table = collections.defaultdict(collections.Counter)
for (n, a, b), c in xp.items():
    if set(classes.get(n) or ["normal"]) == {"normal"}:
        table[(a, b)].update(c)


def mode(a, b):
    c = table.get((a, b))
    return c.most_common(1)[0][0] if c and c.most_common(1)[0][1] >= 3 else None


for lo, hi in [(45, 49), (50, 54), (55, 59)]:
    for z in (14, 15, 16):
        err = [abs((5 * (lv - g) + 45) * 1.08 * (1 - g / z) - mode(lv, lv - g)) / mode(lv, lv - g)
               for lv in range(lo, hi + 1) for g in range(1, 9) if mode(lv, lv - g)]
        print(f"kills {lo}-{hi} Z={z}: {len(err)} cells, mean error {sum(err) / len(err):.3f}")
print("equal level:", {lv: mode(lv, lv) for lv in range(55, 60)})

# Prerequisites: the quests every character seen accepting a quest had done first, intersected over builds.
before = {}
for d in each_build("quest_prerequisites.json"):
    for k, e in d["quests"].items():
        s = set(e["before"])
        before[int(k)] = s if int(k) not in before else before[int(k)] & s
CHECKS = {3981: [3906, 3907], 7201: [3906, 3907], 4903: [98325], 5526: [5527], 4788: [5065], 4024: [4022, 4023],
          4867: [4866], 7441: [7492], 7489: [7492], 4724: [4903], 4974: [4903, 4941]}
for qid, cands in CHECKS.items():
    if qid in before:
        print("prereq", qid, Q.get(qid, {}).get("title"), {c: c in before[qid] for c in cands})
