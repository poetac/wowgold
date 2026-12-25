"""Event studies of Horde Normal (house 114), written by the weekly research session of Dec 20, 2026: the calendar
events of Dec 10-15 that research/history/analogs.yaml did not cover yet.

1. raid-nerfs-dec10 (hotfix list of Dec 10/11; hour estimated 18:00 UTC): enemy melee -25% and boss health -10 to -20%
   in Barrow Deeps and Hyjal Summit. Raid-tagged goods against commodities with no raid tag. Before = Dec 10 06:00 to
   18:00; after = Dec 10 18:00 to Dec 11 21:00 (ends before the Dec 11 alchemy hotfix at 22:06). The first raid week's
   fade is in the same window: read as an upper bound on the nerf's effect.
2. shock-20261211-23: the break of the Dec 11 alchemy hotfix (post 22:06 UTC). Already measured as
   alchemy_hotfix_2026_12_11 (dec_events.py) and through the raid week (raid_unlock_week.py): not studied again.
3. shock-20261213-03 (found by shocks.py, no post): its 16 goods (from research/updates/20261214-1257.yaml) on the
   hourly path, against the control, through Dec 17 (the herb hotfix of Dec 18 01:00 UTC ends the window), and the
   same hours one week later (Sat evening Phoenix, Dec 20 03:00 UTC) to tell a one-off from a weekly raid-night swing.
4. raid-items-update-2026-12-14 (blue post Dec 12; hour estimated 18:00 UTC): raiders were asked to keep drops until
   then, so fewer were disenchanted. The raid-tier enchanting materials and pre_raid_bis goods. Before = Dec 13 10:00
   to Dec 14 18:00; after = Dec 14 18:00 to Dec 16 18:00 (ends at the Dec 16 raid nerfs).
5. class-tuning-2026-12-15 (forum 2447984; weekly reset 15:00 UTC): healer buffs; small changes to healer mana potions
   and warrior Strength and Agility elixirs. Before = the 24 hours to Dec 15 15:00; after = the 24 hours from it.

Price: the median over the window's hours of the lowest listing; supply: the median listed quantity. Log changes;
group median minus control median, 90% interval from resampling items. Liquid items only (5+ listed before).
Run: WOWGOLD_DATA=<a copy of the data branch> python research/history/scripts/dec14_events.py
Writes dec14_events.json to $OUT (default: the current directory)."""
import json
import math
import os
import sys
from datetime import datetime, timezone

import numpy as np
import pandas as pd
import yaml

HERE = os.path.dirname(__file__)
sys.path.insert(0, os.path.join(HERE, '..', '..', '..', 'src'))
from wowgold.config import Paths  # noqa: E402
from wowgold.pipeline import load_context  # noqa: E402

RNG = np.random.default_rng(20261220)
ctx = load_context(Paths())
st, meta, uni = ctx.store, ctx.meta, ctx.universe
h = st.load_hourly(114, days=13, end=datetime(2026, 12, 20, 12, tzinfo=timezone.utc), columns=['min', 'qty'])
TAGS = {}
RAID = {'raid_consumable', 'raid_healer', 'raid_caster', 'raid_melee', 'raid_tank', 'raid_hunter', 'resist_fire',
        'resist_frost', 'resist_nature', 'resist_shadow', 'resist_arcane', 'hyjal_raid', 'flask', 'potion',
        'farm_herb', 'enchanting_mat', 'pre_raid_bis'}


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
        print(f"  {r['group']:<44} n={r['n']:<3} price {pct(r['price_log'])} (ctrl {pct(r['control_price_log'])}, "
              f"n={r['control_n']}) diff {pct(pv.get('diff'))} [{pct(pv.get('lo90'))}, {pct(pv.get('hi90'))}]  "
              f"supply diff {pct(sv.get('diff'))} [{pct(sv.get('lo90'))}, {pct(sv.get('hi90'))}]")
        if r.get('items'):
            print('     ', ', '.join(f"{k} {pct(v)}" for k, v in sorted(r['items'].items(), key=lambda kv: kv[1])))


upd = yaml.safe_load(open(os.path.join(HERE, '..', '..', 'updates', '20261214-1257.yaml')))
shock_f = next(f for f in upd['findings'] if f.get('id') == 'R20261214-1257-02')


def _items(ev):
    if isinstance(ev, dict):
        for k, v in ev.items():
            if k == 'item' and isinstance(v, int):
                yield v
            else:
                yield from _items(v)
    elif isinstance(ev, list):
        for v in ev:
            yield from _items(v)


SHOCK13 = set(_items(shock_f['evidence']))
DE_MATS = {'Nexus Crystal', 'Large Brilliant Shard', 'Small Brilliant Shard', 'Greater Eternal Essence',
           'Lesser Eternal Essence', 'Illusion Dust', 'Malleable Essence of Nature'}
TUNING = {'Major Mana Potion', 'Superior Mana Potion', 'Elixir of Giants', 'Elixir of the Mongoose',
          'Elixir of Greater Agility', 'Elixir of Brute Force', 'Juju Power', 'Juju Might'}
commodity = lambda i: m(i).get('class_id') in (0, 7, 15)  # noqa: E731
named = DE_MATS | TUNING
control = lambda i: (commodity(i) and not (tags(i) & RAID) and name(i) not in named  # noqa: E731
                     and int(i) not in SHOCK13)
raidtag = lambda i: bool(tags(i) & (RAID - {'pre_raid_bis', 'enchanting_mat'}))  # noqa: E731

out = {'house': 114, 'made': datetime.now(timezone.utc).isoformat()}

# 1. Dec 10 raid nerfs
j = change(('2026-12-10T06:00', '2026-12-10T18:00'), ('2026-12-10T18:00', '2026-12-11T21:00'))
rows = [row(j, raidtag, control, 'raid-tagged goods'),
        row(j, lambda i: 'resist_fire' in tags(i) or 'resist_frost' in tags(i), control, 'fire and frost resistance'),
        row(j, control, control, 'control')]
show('raid-nerfs-dec10: Dec 10 18:00 to Dec 11 21:00 vs Dec 10 06:00-18:00', rows)
out['raid_nerfs_dec10'] = rows

# 3. Dec 13 shock: windows and the weekly repeat
s13 = lambda i: int(i) in SHOCK13  # noqa: E731
pre13 = ('2026-12-12T03:00', '2026-12-12T23:00')
res = {}
for label, post in [('Dec 13 03:00-23:00', ('2026-12-13T03:00', '2026-12-13T23:00')),
                    ('Dec 14 10:00 to Dec 16 10:00', ('2026-12-14T10:00', '2026-12-16T10:00')),
                    ('Dec 16 10:00 to Dec 18 01:00', ('2026-12-16T10:00', '2026-12-18T01:00'))]:
    rr = [row(change(pre13, post), s13, control, 'Dec 13 shock goods'),
          row(change(pre13, post), control, control, 'control')]
    show(f'shock-20261213-03: {label} vs Dec 12 03:00-23:00', rr)
    res[label] = rr
# the same Saturday-evening hours a week later (Dec 19 03:00-23:00 vs Dec 20 03:00-11:00), after the herb hotfix
rr = [row(change(('2026-12-19T03:00', '2026-12-19T23:00'), ('2026-12-20T03:00', '2026-12-20T12:00')), s13, control,
          'Dec 13 shock goods, a week later'),
      row(change(('2026-12-19T03:00', '2026-12-19T23:00'), ('2026-12-20T03:00', '2026-12-20T12:00')), control, control,
          'control')]
show('the same hours a week later: Dec 20 03:00-12:00 vs Dec 19 03:00-23:00', rr)
res['week_later'] = rr
ids = [i for i in h.item.unique() if s13(i)]
p = h[h.item.isin(ids)].pivot_table(index='ts', columns='item', values='min')
base = p[(p.index >= ts(pre13[0])) & (p.index < ts(pre13[1]))].median()
path = np.log(p / base).median(axis=1).resample('12h').median().dropna()
print('\n== Dec 13 shock goods, median log change vs Dec 12, every 12 hours')
res['path'] = []
for t in path.index:
    if t >= ts('2026-12-12T00:00'):
        print(f"  {t:%b %d %H:%M}  {pct(path[t]):>6}")
        res['path'].append({'t': t.isoformat(), 'log': round(float(path[t]), 3)})
out['shock_20261213_03'] = res

# 4. Dec 14 raid items update
j = change(('2026-12-13T10:00', '2026-12-14T18:00'), ('2026-12-14T18:00', '2026-12-16T18:00'))
rows = [row(j, lambda i: name(i) in DE_MATS, control, 'raid-tier enchanting materials'),
        row(j, lambda i: 'pre_raid_bis' in tags(i), control, 'pre_raid_bis goods'),
        row(j, lambda i: 'enchanting_mat' in tags(i) and name(i) not in DE_MATS, control, 'other enchanting materials'),
        row(j, control, control, 'control')]
show('raid-items-update-2026-12-14: Dec 14 18:00 to Dec 16 18:00 vs Dec 13 10:00 to Dec 14 18:00', rows)
out['raid_items_update_2026_12_14'] = rows

# 5. Dec 15 class tuning
j = change(('2026-12-14T15:00', '2026-12-15T15:00'), ('2026-12-15T15:00', '2026-12-16T15:00'))
rows = [row(j, lambda i: name(i) in TUNING, control, 'goods the tuning names'),
        row(j, raidtag, control, 'raid-tagged goods'),
        row(j, control, control, 'control')]
show('class-tuning-2026-12-15: the 24 hours after vs before 15:00 UTC', rows)
out['class_tuning_2026_12_15'] = rows

with open(os.path.join(os.environ.get('OUT', '.'), 'dec14_events.json'), 'w') as f:
    json.dump(out, f, indent=1, default=str)
