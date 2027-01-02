"""Devout 5-piece (Forever set bonus: 5% a cast for 200 mana, level 60) against the plan's Herald, Whipvine,
Wyrmthalak's Shackles, Ogreseer and Padre's, on the healing model (Jan 2, 2027).

python3 devout5.py   (needs library/gear/items.json.gz from the gear library, PR 269)
"""
import gzip
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import trinkets as T  # noqa: E402

I = {x['name']: x for x in json.load(gzip.open(os.path.join(HERE, '..', '..', '..', 'library', 'gear', 'items.json.gz')))['items']}
M = {'HealingPower': 'heal', 'Intellect': 'int', 'Spirit': 'spirit', 'MP5': 'mp5'}


def tot(names, extra=None):
    d = {}
    for n in names:
        for k, v in I[n]['stats'].items():
            if k in M:
                d[M[k]] = d.get(M[k], 0) + v
    for k, v in (extra or {}).items():
        d[k] = d.get(k, 0) + v
    return d


PLAN = tot(["Hands of the Exalted Herald", "Whipvine Cord", "Wyrmthalak's Shackles", "Ogreseer Tower Boots", "Padre's Trousers"])
DEV5 = tot(["Devout Gloves", "Devout Belt", "Devout Bracers", "Devout Sandals", "Devout Skirt"], {'heal': 18})
DEV3 = tot(["Devout Gloves", "Devout Belt", "Devout Bracers", "Ogreseer Tower Boots", "Padre's Trousers"], {'heal': 18})


def run(st, tal, sc, tm, add, mana):
    base = dict(st)
    for k in ('heal', 'int', 'spirit', 'mp5'):
        base[k] = base.get(k, 0) - PLAN.get(k, 0)
    return T.total(base, tal, sc, tm, (add, mana, 0))[0]


for case, (st, tal, sc, tm) in T.CASES.items():
    if not case.startswith(('60', 'raid')):
        continue
    proc = 200 * 0.05 * tm / 2.2  # one cast every 2.2 s
    a = run(st, tal, sc, tm, PLAN, 0)
    print(case, f"Devout 5 {(run(st, tal, sc, tm, DEV5, proc) / a - 1) * 100:+.1f}%",
          f"(no proc {(run(st, tal, sc, tm, DEV5, 0) / a - 1) * 100:+.1f}%)",
          f"Devout 3 + Ogreseer + Padre's {(run(st, tal, sc, tm, DEV3, 0) / a - 1) * 100:+.1f}%", f"proc mana {proc:.0f}")
