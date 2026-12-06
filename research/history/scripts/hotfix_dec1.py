"""Event study of the Dec 1, 2026 hotfix on Horde Normal (house 114): food, drinks, bandages and healing potions
restore 25% more (about 18:00 UTC Dec 1); mana potions are not named. It overlaps the Dec 9 raid run-up, so each
group is read against two controls: commodities with no raid tag (as in november_events.py) and, for healing
potions, the mana potions that share their raid run-up but not the hotfix.

Market days: before = Nov 28-30 (the Dec 1 market day holds hours on both sides and is left out); after = Dec 2-5.
Per item, the median over the window's market days of the lowest listing of the day's hours (min_med), the
median listed quantity (qty_avg), and the sales count (sold_lo; its method changed from market day Dec 1, the
buyer's order, so a sales change is read only against the control, which shares that change).
Liquid items only (median 20+ listed before, every window day present). Log changes; group median minus control
median with a 90% interval from resampling items.
Run: WOWGOLD_DATA=<a copy of the data branch> python research/history/scripts/hotfix_dec1.py
Writes hotfix_dec1.json to $OUT (default: the current directory)."""
import json
import math
import os
import re
import sys
from datetime import datetime, timezone

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..', '..', 'src'))
from wowgold.config import Paths  # noqa: E402
from wowgold.pipeline import load_context  # noqa: E402

RNG = np.random.default_rng(20261206)
ctx = load_context(Paths())
st, meta, uni = ctx.store, ctx.meta, ctx.universe
daily = st.load_daily(114, months=2)
daily['day'] = daily['day'].astype(str)
PRE = ['2026-11-28', '2026-11-29', '2026-11-30']
POST = ['2026-12-02', '2026-12-03', '2026-12-04', '2026-12-05']
TAGS = {}


def m(i):
    return meta.get(int(i)) or {}


def tags(i):
    i = int(i)
    if i not in TAGS:
        TAGS[i] = set(uni.tags_for(i, meta))
    return TAGS[i]


def name(i):
    return m(i).get('name') or ''


def window(days):
    w = daily[daily['day'].isin(days)]
    return w.groupby('item').agg(p=('min_med', 'median'), q=('qty_avg', 'median'), s=('sold_lo', 'median'),
                                 n=('day', 'nunique'))


a, b = window(PRE), window(POST)
j = a.join(b, lsuffix='_a', rsuffix='_b', how='inner')
j = j[(j.n_a == len(PRE)) & (j.n_b == len(POST)) & (j.q_a >= 20) & (j.p_a > 0) & (j.p_b > 0)]
j['dp'] = np.log(j.p_b / j.p_a)
j['dq'] = np.log(j.q_b.clip(lower=1) / j.q_a.clip(lower=1))
j['ds'] = np.log((j.s_b.fillna(0) + 1) / (j.s_a.fillna(0) + 1))

DRINK = re.compile(r'water|juice|milk|nectar|tea|cider|melon juice|sweet nectar|mana biscuit|morning glory dew', re.I)
food_drink = lambda i: m(i).get('class') == 'Consumable' and m(i).get('subclass') == 'Food & Drink'  # noqa: E731
drink = lambda i: food_drink(i) and bool(DRINK.search(name(i)))  # noqa: E731
food = lambda i: food_drink(i) and not drink(i)  # noqa: E731
bandage = lambda i: 'bandage' in name(i).lower()  # noqa: E731
heal_pot = lambda i: 'healing potion' in name(i).lower()  # noqa: E731
mana_pot = lambda i: 'mana potion' in name(i).lower()  # noqa: E731
CLOTH = {'Linen Cloth', 'Wool Cloth', 'Silk Cloth', 'Mageweave Cloth', 'Runecloth', 'Felcloth'}
cloth = lambda i: name(i) in CLOTH  # noqa: E731
meat = lambda i: m(i).get('class') == 'Trade Goods' and m(i).get('subclass') in ('Meat', 'Cooking')  # noqa: E731
hit = lambda i: food(i) or drink(i) or bandage(i) or heal_pot(i)  # noqa: E731
RAID = {'raid_consumable', 'raid_healer', 'raid_caster', 'raid_melee', 'raid_tank', 'raid_hunter', 'resist_fire'}
control = lambda i: (m(i).get('class_id') in (0, 7) and not (tags(i) & RAID) and not hit(i)  # noqa: E731
                     and not cloth(i) and not meat(i) and not mana_pot(i))


def boot_diff(x, y, reps=2000):
    x, y = np.asarray(x, float), np.asarray(y, float)
    if len(x) == 0 or len(y) == 0:
        return None
    est = float(np.median(x) - np.median(y))
    bx = np.median(RNG.choice(x, (reps, len(x))), axis=1)
    by = np.median(RNG.choice(y, (reps, len(y))), axis=1)
    lo, hi = np.percentile(bx - by, [5, 95])
    return {'diff': round(est, 3), 'lo90': round(float(lo), 3), 'hi90': round(float(hi), 3)}


def row(sel, ctrl, label):
    g, c = j[[sel(i) for i in j.index]], j[[ctrl(i) for i in j.index]]
    r = {'group': label, 'n': int(len(g)), 'control_n': int(len(c))}
    if len(g):
        r.update({'price_log': round(float(g.dp.median()), 3), 'supply_log': round(float(g.dq.median()), 3),
                  'sales_log': round(float(g.ds.median()), 3),
                  'price_vs_control': boot_diff(g.dp, c.dp), 'supply_vs_control': boot_diff(g.dq, c.dq),
                  'sales_vs_control': boot_diff(g.ds, c.ds),
                  'items': {name(i): round(float(g.at[i, 'dp']), 3) for i in g.index} if len(g) <= 12 else None})
    return r


def pct(x):
    return 'n/a' if x is None else f"{math.expm1(x):+.0%}"


rows = [row(food, control, 'food'), row(drink, control, 'drinks'), row(bandage, control, 'bandages'),
        row(heal_pot, control, 'healing potions'), row(mana_pot, control, 'mana potions (not named)'),
        row(heal_pot, mana_pot, 'healing potions vs mana potions'), row(cloth, control, 'cloth (bandage input)'),
        row(meat, control, 'meat and cooking goods (food input)'),
        row(control, control, 'control: commodities, no raid tag')]
c = j[[control(i) for i in j.index]]
out = {'house': 114, 'made': datetime.now(timezone.utc).isoformat(), 'pre': PRE, 'post': POST,
       'control_price_log': round(float(c.dp.median()), 3), 'control_supply_log': round(float(c.dq.median()), 3),
       'rows': rows}
print(f"control n={len(c)}: price {pct(out['control_price_log'])}, supply {pct(out['control_supply_log'])}")
for r in rows:
    if not r['n']:
        print(f"  {r['group']}: no items")
        continue
    pv, sv, sa = r['price_vs_control'] or {}, r['supply_vs_control'] or {}, r['sales_vs_control'] or {}
    print(f"  {r['group']:<40} n={r['n']:<4} price {pct(r['price_log'])} vs ctrl {pct(pv.get('diff'))} "
          f"[{pct(pv.get('lo90'))}, {pct(pv.get('hi90'))}]  supply vs ctrl {pct(sv.get('diff'))} "
          f"[{pct(sv.get('lo90'))}, {pct(sv.get('hi90'))}]  sales vs ctrl {pct(sa.get('diff'))}")
    if r.get('items'):
        print('     ', ', '.join(f"{k} {pct(v)}" for k, v in r['items'].items()))
with open(os.path.join(os.environ.get('OUT', '.'), 'hotfix_dec1.json'), 'w') as f:
    json.dump(out, f, indent=1, default=str)
