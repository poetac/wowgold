"""Event studies of Horde Normal (house 114), written by the weekly research session of Dec 27, 2026: the calendar
events of Dec 16-18 that research/history/analogs.yaml did not cover yet.

1. raid-nerfs-dec16 (blue post Dec 16, hotfix list 01:45 UTC Dec 17; hour estimated 18:00 UTC Dec 16): every Barrow
   Deeps and Hyjal Summit boss 10-40% less health, Onyxia -33%. Raid-tagged goods that are not herbs or herb products
   against commodities with no raid tag. Before = Dec 16 06:00-18:00; after = Dec 16 18:00 to Dec 18 01:00 (ends at
   the herb hotfix). Read as an upper bound: the raid run-up's fade is in the same window.
2. hotfix-dec17-herbs (forum post 01:04 UTC Dec 18; type respawn_change): herb nodes give twice the herbs (not scarce
   or zone herbs), raid herbs a 1-3% bonus Black Lotus, mana potions drop twice as often. Groups: the herbs the
   hotfix names, other non-scarce herbs (farm_herb), Black Lotus, the scarce materials (the respawn_change prior
   gives scarce_material -1.2 log), potions and flasks (alchemy products), the mana potions. Before = Dec 17 06:00 to
   Dec 18 01:00; four windows after: day 1 (Dec 18 06:00 to Dec 19 06:00), days 2-3, days 5-6, days 8-9 (to Dec 27
   06:00). Each against the control, next to the prior's value at the window's middle
   (forecast.profile_effect, x emphasis 1).

Price: the median over the window's hours of the lowest listing; supply: the median listed quantity. Log changes;
group median minus control median, 90% interval from resampling items. Liquid items only (5+ listed before).
Run: WOWGOLD_DATA=<a copy of the data branch> python research/history/scripts/dec17_events.py
Writes dec17_events.json to $OUT (default: the current directory)."""
import json
import math
import os
import sys
from datetime import datetime, timezone

import numpy as np
import pandas as pd

HERE = os.path.dirname(__file__)
sys.path.insert(0, os.path.join(HERE, '..', '..', '..', 'src'))
from wowgold.config import Paths  # noqa: E402
from wowgold.forecast import profile_effect  # noqa: E402
from wowgold.pipeline import load_context  # noqa: E402

RNG = np.random.default_rng(20261227)
ctx = load_context(Paths())
st, meta, uni, priors = ctx.store, ctx.meta, ctx.universe, ctx.priors
h = st.load_hourly(114, days=13, end=datetime(2026, 12, 27, 12, tzinfo=timezone.utc), columns=['min', 'qty'])
TAGS = {}
RAID = {'raid_consumable', 'raid_healer', 'raid_caster', 'raid_melee', 'raid_tank', 'raid_hunter', 'resist_fire',
        'resist_frost', 'resist_nature', 'resist_shadow', 'resist_arcane', 'hyjal_raid', 'flask', 'potion',
        'farm_herb', 'enchanting_mat', 'pre_raid_bis', 'scarce_material'}
HOTFIX_HERBS = {'Gromsblood', 'Golden Sansam', 'Dreamfoil', 'Mountain Silversage', 'Plaguebloom', 'Icecap',
                'Demonsage', 'Marefoil'}
MANA_POTIONS = {'Major Mana Potion', 'Superior Mana Potion', 'Greater Mana Potion', 'Mana Potion'}


def m(i):
    return meta.get(int(i)) or {}


def name(i):
    return m(i).get('name') or ''


def tags(i):
    i = int(i)
    if i not in TAGS:
        TAGS[i] = set(uni.tags_for(i, meta))
    return TAGS[i]


def ts(s):
    return pd.Timestamp(s, tz='UTC')


def win(a, b):
    w = h[(h.ts >= ts(a)) & (h.ts < ts(b))]
    return w.groupby('item').agg(p=('min', 'median'), q=('qty', 'median'), n=('ts', 'nunique'))


def change(pre, post, min_qty=5, min_hours=6):
    a, b = win(*pre), win(*post)
    j = a.join(b, lsuffix='_a', rsuffix='_b', how='inner')
    j = j[(j.n_a >= min_hours) & (j.n_b >= min_hours) & (j.q_a >= min_qty) & (j.p_a > 0) & (j.p_b > 0)]
    j['dp'] = np.log(j.p_b / j.p_a)
    j['dq'] = np.log(j.q_b.clip(lower=1) / j.q_a.clip(lower=1))
    return j


def boot_diff(x, y, reps=2000):
    x, y = np.asarray(x, float), np.asarray(y, float)
    if len(x) == 0 or len(y) == 0:
        return None
    est = float(np.median(x) - np.median(y))
    bx = np.median(RNG.choice(x, (reps, len(x))), axis=1)
    by = np.median(RNG.choice(y, (reps, len(y))), axis=1)
    lo, hi = np.percentile(bx - by, [5, 95])
    return {'diff': round(est, 3), 'lo90': round(float(lo), 3), 'hi90': round(float(hi), 3)}


def row(j, sel, ctrl, label):
    g, c = j[[sel(i) for i in j.index]], j[[ctrl(i) for i in j.index]]
    r = {'group': label, 'n': int(len(g)), 'control_n': int(len(c))}
    if len(g):
        r.update({'price_log': round(float(g.dp.median()), 3), 'supply_log': round(float(g.dq.median()), 3),
                  'control_price_log': round(float(c.dp.median()), 3) if len(c) else None,
                  'price_vs_control': boot_diff(g.dp, c.dp), 'supply_vs_control': boot_diff(g.dq, c.dq),
                  'items': {name(i): round(float(g.at[i, 'dp']), 3) for i in g.index} if len(g) <= 16 else None})
    return r


def pct(x):
    return 'n/a' if x is None else f"{math.expm1(x):+.0%}"


def show(title, rows):
    print(f"\n== {title}")
    for r in rows:
        if not r['n']:
            print(f"  {r['group']}: no items")
            continue
        pv, sv = r['price_vs_control'] or {}, r['supply_vs_control'] or {}
        extra = f"  prior {pct(r['prior'])}" if r.get('prior') is not None else ''
        print(f"  {r['group']:<40} n={r['n']:<3} price {pct(r['price_log'])} (ctrl {pct(r['control_price_log'])}, "
              f"n={r['control_n']}) diff {pct(pv.get('diff'))} [{pct(pv.get('lo90'))}, {pct(pv.get('hi90'))}]  "
              f"supply diff {pct(sv.get('diff'))} [{pct(sv.get('lo90'))}, {pct(sv.get('hi90'))}]{extra}")
        if r.get('items'):
            print('     ', ', '.join(f"{k} {pct(v)}" for k, v in sorted(r['items'].items(), key=lambda kv: kv[1])))


commodity = lambda i: m(i).get('class_id') in (0, 7, 15)  # noqa: E731
control = lambda i: commodity(i) and not (tags(i) & RAID) and name(i) not in MANA_POTIONS  # noqa: E731
herb = lambda i: 'farm_herb' in tags(i) or m(i).get('subclass_id') == 9 and m(i).get('class_id') == 7  # noqa: E731
scarce = lambda i: 'scarce_material' in tags(i) and name(i) != 'Black Lotus'  # noqa: E731
alch = lambda i: bool(tags(i) & {'flask', 'potion'}) and name(i) not in MANA_POTIONS  # noqa: E731

out = {'house': 114, 'made': datetime.now(timezone.utc).isoformat()}

# 1. Dec 16 raid nerfs
j = change(('2026-12-16T06:00', '2026-12-16T18:00'), ('2026-12-16T18:00', '2026-12-18T01:00'))
raid_nonherb = lambda i: (bool(tags(i) & (RAID - {'pre_raid_bis', 'enchanting_mat', 'farm_herb', 'scarce_material'}))  # noqa: E731
                          and not herb(i) and not alch(i))
rows = [row(j, raid_nonherb, control, 'raid-tagged, not herbs or potions'),
        row(j, alch, control, 'potions and flasks'),
        row(j, lambda i: bool(tags(i) & {'resist_fire', 'resist_frost', 'resist_nature', 'resist_shadow',
                                         'resist_arcane'}) and not herb(i), control, 'resistance goods'),
        row(j, control, control, 'control')]
show('raid-nerfs-dec16: Dec 16 18:00 to Dec 18 01:00 vs Dec 16 06:00-18:00', rows)
out['raid_nerfs_dec16'] = rows

# 2. Dec 17 herb hotfix, four windows, against the respawn_change prior
prof = priors.tag_profiles('respawn_change')
start = ts('2026-12-18T01:00')
pre = ('2026-12-17T06:00', '2026-12-18T01:00')
windows = [('day 1', ('2026-12-18T06:00', '2026-12-19T06:00')),
           ('days 2-3', ('2026-12-19T06:00', '2026-12-21T06:00')),
           ('days 5-6', ('2026-12-22T06:00', '2026-12-24T06:00')),
           ('days 8-9', ('2026-12-25T06:00', '2026-12-27T06:00'))]
groups = [('herbs the hotfix names', lambda i: name(i) in HOTFIX_HERBS, 'farm_herb'),
          ('other herbs (not scarce)', lambda i: herb(i) and name(i) not in HOTFIX_HERBS and not scarce(i)
           and name(i) != 'Black Lotus', 'farm_herb'),
          ('Black Lotus', lambda i: name(i) == 'Black Lotus', 'scarce_material'),
          ('scarce materials (not Black Lotus)', scarce, 'scarce_material'),
          ('potions and flasks', alch, None),
          ('mana potions', lambda i: name(i) in MANA_POTIONS, None),
          ('control', control, None)]
res = {}
for label, post in windows:
    j = change(pre, post)
    mid = ((ts(post[0]) - start) + (ts(post[1]) - start)).total_seconds() / 2 / 86400
    rr = []
    for g, sel, ptag in groups:
        r = row(j, sel, control, g)
        r['prior'] = round(profile_effect(prof[ptag], mid), 3) if ptag in prof else None
        rr.append(r)
    show(f'hotfix-dec17-herbs: {label} ({post[0]} to {post[1]}) vs Dec 17 06:00 to Dec 18 01:00', rr)
    res[label] = rr
out['hotfix_dec17_herbs'] = res

with open(os.path.join(os.environ.get('OUT', '.'), 'dec17_events.json'), 'w') as f:
    json.dump(out, f, indent=1, default=str)
