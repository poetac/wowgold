"""Two event studies of Horde Normal (house 114), written by the weekly research session of Dec 15, 2026.

1. rep-recipes-cheaper-2026-12-08 (Blizzard's Dec 8 hotfixes, calendar hour 17:00 UTC, estimated): about 25% fewer
   reagents in 191 reputation recipes. The reagents the client tables show cut most (Cerulean Dye, Golden Pearl,
   Mooncloth, Small Radiant Shard, Magenta Dye, Thorium Bar, the cloth bolts) against commodities with no raid tag
   that the post does not name. Before = the 24 hours to Dec 8 10:00 UTC (market day Dec 7); after = Dec 8 18:00 to
   Dec 9 18:00 UTC, which ends before the Dec 9 hotfix and the raid unlock (23:00). A longer read, Dec 12 10:00 to
   Dec 15 10:00, carries the raid weeks and the Dec 11 alchemy hotfix in both group and control.

2. shock-20261208-03 (found by shocks.py, no post): the six Forever-only camp-workstation reagents (Bottled Screams,
   Lich's Index Finger, Essence of Anarchy, Undeath Engine, Golem Heart, Maker's Spark; each crafts one workstation:
   Loom, Alchemy Laboratory, Anarchist's Workbench, Sewing Machine, Master Forge, Arcane Forge) and the workstations
   themselves. Read on the same windows and on the hourly path, to tell a step (a hotfix) from a slide (demand used
   up), and against their merchant price (50s each).

Price: the median over the window's hours of the lowest listing; supply: the median listed quantity. Log changes;
group median minus control median, 90% interval from resampling items. Liquid items only (5+ listed before).
Run: WOWGOLD_DATA=<a copy of the data branch> python research/history/scripts/dec8_events.py
Writes dec8_events.json to $OUT (default: the current directory)."""
import json
import math
import os
import sys
from datetime import datetime, timezone

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..', '..', 'src'))
from wowgold.config import Paths  # noqa: E402
from wowgold.pipeline import load_context  # noqa: E402

RNG = np.random.default_rng(20261215)
ctx = load_context(Paths())
st, meta, uni = ctx.store, ctx.meta, ctx.universe
h = st.load_hourly(114, days=10, end=datetime(2026, 12, 15, 12, tzinfo=timezone.utc), columns=['min', 'qty'])
TAGS = {}
RAID = {'raid_consumable', 'raid_healer', 'raid_caster', 'raid_melee', 'raid_tank', 'raid_hunter', 'resist_fire',
        'flask', 'potion'}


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


def change(pre, post, min_qty=5):
    a, b = win(*pre), win(*post)
    j = a.join(b, lsuffix='_a', rsuffix='_b', how='inner')
    j = j[(j.n_a >= 8) & (j.n_b >= 8) & (j.q_a >= min_qty) & (j.p_a > 0) & (j.p_b > 0)]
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
        print(f"  {r['group']:<52} n={r['n']:<3} price {pct(r['price_log'])} (ctrl {pct(r['control_price_log'])}, "
              f"n={r['control_n']}) diff {pct(pv.get('diff'))} [{pct(pv.get('lo90'))}, {pct(pv.get('hi90'))}]  "
              f"supply diff {pct(sv.get('diff'))} [{pct(sv.get('lo90'))}, {pct(sv.get('hi90'))}]")
        if r.get('items'):
            print('     ', ', '.join(f"{k} {pct(v)}" for k, v in sorted(r['items'].items(), key=lambda kv: kv[1])))


CUT = {'Cerulean Dye', 'Golden Pearl', 'Mooncloth', 'Small Radiant Shard', 'Magenta Dye', 'Thorium Bar',
       'Bolt of Runecloth', 'Bolt of Mageweave', 'Bolt of Silk Cloth'}
SHOCK_REAGENTS = {'Bottled Screams', "Lich's Index Finger", 'Essence of Anarchy', 'Undeath Engine', 'Golem Heart',
                  "Maker's Spark"}
STATIONS = {'Loom', 'Alchemy Laboratory', "Anarchist's Workbench", 'Sewing Machine', 'Master Forge', 'Arcane Forge'}
named = CUT | SHOCK_REAGENTS | STATIONS
commodity = lambda i: m(i).get('class_id') in (0, 7, 15)  # noqa: E731
control = lambda i: commodity(i) and not (tags(i) & RAID) and name(i) not in named  # noqa: E731
cut = lambda i: name(i) in CUT  # noqa: E731
shock = lambda i: name(i) in SHOCK_REAGENTS  # noqa: E731
station = lambda i: name(i) in STATIONS  # noqa: E731

PRE = ('2026-12-07T10:00', '2026-12-08T10:00')
WINDOWS = [('short: Dec 8 18:00 to Dec 9 18:00', ('2026-12-08T18:00', '2026-12-09T18:00')),
           ('long: Dec 12 10:00 to Dec 15 10:00', ('2026-12-12T10:00', '2026-12-15T10:00'))]
out = {'house': 114, 'made': datetime.now(timezone.utc).isoformat(), 'pre': PRE}
for label, post in WINDOWS:
    j = change(PRE, post)
    rows = [row(j, cut, control, 'reagents the Dec 8 cut names'),
            row(j, shock, control, 'workstation reagents (Dec 8 shock)'),
            row(j, station, control, 'workstations'),
            row(j, control, control, 'control: commodities, no raid tag')]
    show(f"{label} vs market day Dec 7 (lowest listing)", rows)
    out[label] = rows

# The hourly path of the workstation reagents: median over the six, log vs Dec 7, every 6 hours, and x merchant.
ids = [i for i in h.item.unique() if shock(i)]
p = h[h.item.isin(ids)].pivot_table(index='ts', columns='item', values='min')
base = p[(p.index >= ts(PRE[0])) & (p.index < ts(PRE[1]))].median()
path = np.log(p / base).median(axis=1).resample('6h').median().dropna()
sell = float(np.median([float(m(i).get('sell') or 0) for i in ids]))
xm = (p.median(axis=1) / sell).resample('6h').median().dropna()
print("\n== workstation reagents, median log change vs Dec 7, every 6 hours (and x merchant price)")
pathrows = []
for t in path.index:
    if t >= ts('2026-12-07T12:00'):
        print(f"  {t:%b %d %H:%M}  {pct(path[t]):>6}  x{xm.get(t, float('nan')):.1f}")
        pathrows.append({'t': t.isoformat(), 'log': round(float(path[t]), 3), 'x_merchant': round(float(xm[t]), 2)})
out['workstation_reagents_path'] = pathrows
with open(os.path.join(os.environ.get('OUT', '.'), 'dec8_events.json'), 'w') as f:
    json.dump(out, f, indent=1, default=str)
