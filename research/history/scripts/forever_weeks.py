import os
"""Forever's first weeks from the Auctionator backfill: drift by item group (log change per week)."""
import json, sys
import numpy as np, pandas as pd
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..', '..', 'src'))
from wowgold import auctionator as A
from wowgold.store import Store
from wowgold.universe import Universe, auto_tags

store = Store(os.environ.get('WOWGOLD_DATA', 'datastore'), '/tmp/wg-cache')
bf = A.load_backfill(store)
bf['mid'] = (bf['min_low'] + bf['min_high']) / 2
meta = store.load_items_meta()
uni = Universe.load(os.path.join(os.path.dirname(__file__), '..', '..', '..', 'config', 'universe.yaml'))
uni.resolve(meta)

def window(d0, d1):
    w = bf[(bf.day >= d0) & (bf.day <= d1)]
    return w.groupby('item').agg(mid=('mid', 'median'), qty=('qty', 'median'), days=('day', 'nunique'))

a, b = window('2026-11-13', '2026-11-16'), window('2026-11-24', '2026-11-27')
j = a.join(b, lsuffix='_a', rsuffix='_b', how='inner')
j = j[(j.days_a >= 2) & (j.days_b >= 2) & (j.qty_a >= 20) & (j.qty_b >= 20)]
weeks = (pd.Timestamp('2026-11-25T12') - pd.Timestamp('2026-11-14T12')).days / 7
j['drift_wk'] = np.log(j.mid_b / j.mid_a) / weeks
j['qty_chg'] = np.log(j.qty_b / j.qty_a) / weeks

def groups(i):
    m = meta.get(int(i), {})
    tags = set(auto_tags(m)) | set(uni.tags_for(int(i), m) or [])
    lvl = max(m.get('req_level') or 0, m.get('level') or 0)
    out = set()
    for t in ('raid_consumable', 'resist_fire', 'enchanting_mat', 'scarce_material', 'endgame_crafting', 'gear',
              'recipe', 'flask', 'elixir', 'potion', 'food', 'bandage', 'curated'):
        if t in tags: out.add(t)
    for t in ('farm_cloth', 'farm_ore', 'farm_herb', 'farm_leather', 'farm_elemental', 'farm_fish'):
        if t in tags:
            out.add(t + (':lvl<35' if lvl and lvl < 35 else ':lvl35-49' if lvl and lvl < 50 else ':lvl50+' if lvl else ':lvl?'))
    if int(i) >= 200000: out.add('forever_new_item')
    if not m: out.add('unnamed')
    return out

rows = []
for i, r in j.iterrows():
    for g in groups(i):
        rows.append((g, r.drift_wk, r.qty_chg, r.mid_b))
g = pd.DataFrame(rows, columns=['group', 'drift_wk', 'qty_chg', 'price_now'])
summ = g.groupby('group').agg(n=('drift_wk', 'size'), drift_med=('drift_wk', 'median'),
                              q25=('drift_wk', lambda s: s.quantile(.25)), q75=('drift_wk', lambda s: s.quantile(.75)),
                              supply_med=('qty_chg', 'median')).round(3)
summ = summ[summ.n >= 8].sort_values('drift_med')
print('items compared:', len(j), ' weeks:', round(weeks, 2))
print(summ.to_string())
allm = j.drift_wk.median(); print('ALL liquid items median drift/wk', round(allm, 3), ' pct/wk', round(np.expm1(allm) * 100, 1))
# value-weighted market index (liquid items): sum(mid*qty) at fixed qty weights
w = j.qty_a * j.mid_a
print('value-weighted drift/wk', round(float(np.average(j.drift_wk, weights=w)), 3))
json.dump({'groups': summ.reset_index().to_dict('records'), 'n_items': int(len(j)), 'weeks': weeks,
           'all_median_drift_wk': float(allm)}, open('./forever_weeks.json', 'w', encoding="utf-8"), indent=1)
