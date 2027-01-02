"""Robes of Insight (use: spells cost 200 less for 12 s, 10 min cooldown, about 5 casts) against the Earthenweave Vest and
Robes of the Exalted on the healing model (Jan 2, 2027). One use per fight.

python3 robes_insight.py
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import trinkets as T  # noqa: E402

CHESTS = {'Earthenweave Vest': (dict(heal=40, spirit=17), 0, 0),
          'Robes of the Exalted': (dict(heal=40, spirit=25, int=8), 0, 0),
          'Robes of Insight, one use': (dict(heal=33, int=24), 200 * 5, 0),
          'Robes of Insight, no use': (dict(heal=33, int=24), 0, 0)}

for case, (st, tal, sc, tm) in T.CASES.items():
    base = dict(st)
    base['heal'] -= 40
    base['spirit'] -= 17  # his Earthenweave Vest out
    out = {name: T.total(base, tal, sc, tm, tr)[0] for name, tr in CHESTS.items()}
    b = out['Earthenweave Vest']
    print(case, {k: f"{(v / b - 1) * 100:+.1f}%" for k, v in out.items()})
