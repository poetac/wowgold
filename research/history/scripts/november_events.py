"""Event studies of November 2026 on Horde Normal (house 114), from the daily rows the pipeline itself uses (the
Auctionator backfill, rescaled per item to the API's level where days overlap, then the API's market days).

Events (config/calendar.yaml): the first Darkmoon Faire (Nov 9-16), the Blackmaw Hold gold faucet (Nov 14-17),
the 1-copper minimum deposit (Nov 17) and the dungeon entry cap (Nov 20); plus a check of the Dec 9 raid run-up so
far (the automatic run-up check needs hourly rows from before Nov 24, which the API collector does not have).

Each study compares the median of an item's full-scan days before and after the event, per group, against a
control group over the same days (difference of the two medians; 90% interval from resampling items).
Prices are log changes. Run: WOWGOLD_DATA=<a copy of the data branch> python research/history/scripts/november_events.py
Writes november_events.json to $OUT (default: the current directory)."""
import json
import math
import os
import sys
from datetime import datetime, timezone

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..', '..', 'src'))
from wowgold import auctionator as A  # noqa: E402
from wowgold.config import Paths  # noqa: E402
from wowgold.forecast import item_effect  # noqa: E402
from wowgold.pipeline import load_context  # noqa: E402

RNG = np.random.default_rng(20261129)
ctx = load_context(Paths())
st, meta, uni = ctx.store, ctx.meta, ctx.universe
api = st.load_daily(114, months=24)
bf_raw = A.load_backfill(st)
daily = pd.concat([api, A.as_daily(bf_raw, api)], ignore_index=True)
daily['day'] = daily['day'].astype(str)
counts = bf_raw.groupby(bf_raw['day'].astype(str))['item'].nunique()
FULL = sorted(set(counts[counts >= 4000].index) | set(api['day'].astype(str)))   # full Auctionator scans + API days
TAGS = {}


def tags(i):
    i = int(i)
    if i not in TAGS:
        TAGS[i] = set(uni.tags_for(i, meta))
    return TAGS[i]


def m(i):
    return meta.get(int(i)) or {}


def ilvl(i):
    return int(m(i).get('level') or 0)


def window(days):
    w = daily[daily['day'].isin([d for d in days if d in FULL])]
    return w.groupby('item').agg(p=('mkt_avg', 'median'), q=('qty_avg', 'median'), n=('day', 'nunique'))


def change(pre_days, post_days, min_qty=20, min_days=None):
    a, b = window(pre_days), window(post_days)
    j = a.join(b, lsuffix='_a', rsuffix='_b', how='inner')
    need_a = min_days or min(2, len([d for d in pre_days if d in FULL]))
    need_b = min_days or min(2, len([d for d in post_days if d in FULL]))
    j = j[(j.n_a >= need_a) & (j.n_b >= need_b) & (j.q_a >= min_qty) & (j.p_a > 0) & (j.p_b > 0)]
    j['dp'] = np.log(j.p_b / j.p_a)
    j['dq'] = np.log(j.q_b.clip(lower=1) / j.q_a.clip(lower=1))
    return j


def boot_diff(x, y, reps=2000):
    """Median of x minus median of y, with a 90% interval from resampling items."""
    x, y = np.asarray(x, float), np.asarray(y, float)
    if len(x) == 0 or len(y) == 0:
        return None
    est = float(np.median(x) - np.median(y))
    bx = np.median(RNG.choice(x, (reps, len(x))), axis=1)
    by = np.median(RNG.choice(y, (reps, len(y))), axis=1)
    lo, hi = np.percentile(bx - by, [5, 95])
    return {'diff': round(est, 3), 'lo90': round(float(lo), 3), 'hi90': round(float(hi), 3)}


def summary(j, sel, ctrl, label):
    g, c = j[[sel(i) for i in j.index]], j[[ctrl(i) for i in j.index]]
    out = {'group': label, 'n': int(len(g)), 'control_n': int(len(c))}
    if len(g) == 0:
        return out
    out.update({'price_med': round(float(g.dp.median()), 3), 'price_q25': round(float(g.dp.quantile(.25)), 3),
                'price_q75': round(float(g.dp.quantile(.75)), 3), 'supply_med': round(float(g.dq.median()), 3),
                'control_price_med': round(float(c.dp.median()), 3) if len(c) else None,
                'control_supply_med': round(float(c.dq.median()), 3) if len(c) else None,
                'price_vs_control': boot_diff(g.dp, c.dp), 'supply_vs_control': boot_diff(g.dq, c.dq)})
    return out


def pct(x):
    return None if x is None else f"{math.expm1(x):+.0%}"


def show(title, rows):
    print(f"\n== {title}")
    for r in rows:
        if r.get('n', 0) == 0:
            print(f"  {r['group']}: no items")
            continue
        pv, sv = r.get('price_vs_control') or {}, r.get('supply_vs_control') or {}
        print(f"  {r['group']:<44} n={r['n']:<4} price {pct(r['price_med'])} (control {pct(r['control_price_med'])}; "
              f"diff {pct(pv.get('diff'))} [{pct(pv.get('lo90'))}, {pct(pv.get('hi90'))}])  supply {pct(r['supply_med'])} "
              f"(control {pct(r['control_supply_med'])}; diff {pct(sv.get('diff'))})")


is_trade = lambda i: m(i).get('class_id') == 7  # noqa: E731
commodity = lambda i: m(i).get('class_id') in (0, 7)  # consumables and trade goods  # noqa: E731
gear = lambda i: 'gear' in tags(i)  # noqa: E731
out = {'house': 114, 'full_scan_days': FULL, 'made': datetime.now(timezone.utc).isoformat()}

# 1. Darkmoon Faire, Elwynn, Mon Nov 9 to Mon Nov 16 (turn-in items, against everything else near its merchant price)
dmf = lambda i: 'dmf_turnin' in tags(i)  # noqa: E731
vend = {int(k): float(v) for k, v in (st.read_json('static/vendor_prices.json', {}) or {}).items()}


def near_vendor(i, p):
    s = float(m(i).get('sell') or 0)
    return s > 0 and p <= 2.0 * s


pre = window(['2026-11-08'])
base_ok = {i for i, r in pre.iterrows() if r.q >= 5}
dmf_rows = []
for label, days in [('day 3 (Nov 11)', ['2026-11-11']), ('day 5 (Nov 13)', ['2026-11-13']),
                    ('days 7-8 (Nov 15-16)', ['2026-11-15', '2026-11-16']), ('after (Nov 17-19)', ['2026-11-17', '2026-11-18', '2026-11-19'])]:
    j = change(['2026-11-08'], days, min_qty=5, min_days=1)
    j = j[j.index.isin(base_ok)]
    ctrl = lambda i, j=j: (not dmf(i)) and near_vendor(i, j.at[i, 'p_a']) and commodity(i)  # noqa: E731
    r = summary(j, dmf, ctrl, f"turn-ins, {label} vs Nov 8")
    # the price as a multiple of the merchant price, as the Nov 28 study put it
    rat = [j.at[i, 'p_b'] / float(m(i).get('sell')) for i in j.index if dmf(i) and float(m(i).get('sell') or 0) > 0]
    rat_c = [j.at[i, 'p_b'] / float(m(i).get('sell')) for i in j.index if ctrl(i)]
    r['x_vendor_med'] = round(float(np.median(rat)), 2) if rat else None
    r['control_x_vendor_med'] = round(float(np.median(rat_c)), 2) if rat_c else None
    dmf_rows.append(r)
show('Darkmoon Faire Nov 9-16: turn-ins vs commodities near their merchant price (vs Nov 8)', dmf_rows)
for r in dmf_rows:
    print(f"    {r['group']}: turn-ins at {r.get('x_vendor_med')}x merchant price, control {r.get('control_x_vendor_med')}x")
# Drops (pelts, plumes, eyes) against crafted turn-ins (a recipe makes them): the second kind was still losing its
# launch premium, so one number for both hides two different responses.
from wowgold.metadata import load_recipes  # noqa: E402
crafted_ids = {int(r['crafted_item']) for r in load_recipes(st) if r.get('crafted_item')}
dmf_items = []
for i in sorted({int(x) for x in daily['item'].unique() if dmf(x)}):
    s = daily[daily['item'] == i].set_index('day')['mkt_avg']
    row = {'item': i, 'name': m(i).get('name'), 'kind': 'crafted' if i in crafted_ids else 'drop',
           'sell': int(m(i).get('sell') or 0)}
    for d in ('2026-11-08', '2026-11-11', '2026-11-13', '2026-11-16', '2026-11-19', '2026-11-28'):
        row[d] = int(s[d]) if d in s.index else None
    dmf_items.append(row)
for kind in ('drop', 'crafted'):
    both = [r for r in dmf_items if r['kind'] == kind and r['2026-11-08'] and r['2026-11-11']]
    ratios = [r['2026-11-11'] / r['2026-11-08'] for r in both]
    listed = ', '.join('%s %.2fx' % (r['name'], x) for r, x in zip(both, ratios))
    print(f"    {kind} turn-ins priced on Nov 8 and Nov 11: n={len(both)}, median day-3 move "
          f"{pct(float(np.median(np.log(ratios)))) if ratios else None} ({listed})")
    late = [r for r in dmf_items if r['kind'] == kind and r['2026-11-11'] and r['2026-11-16'] and r['sell']]
    print(f"      {kind}: day 3 at {np.median([r['2026-11-11'] / r['sell'] for r in late]):.2f}x merchant price, "
          f"last day {np.median([r['2026-11-16'] / r['sell'] for r in late]):.2f}x (n={len(late)})" if late else '')
out['darkmoon_faire'] = dmf_rows
out['darkmoon_items'] = dmf_items

# 2. Blackmaw Hold faucet: found the weekend of Nov 14-15, hotfixed ~10:00 UTC Nov 16, gold removed Nov 17
l60 = lambda i: is_trade(i) and ilvl(i) >= 50  # noqa: E731
low = lambda i: 'lowlevel_mat' in tags(i)  # noqa: E731
epic_gear = lambda i: gear(i) and 'epic' in tags(i)  # noqa: E731
rare_gear = lambda i: gear(i) and (m(i).get('quality') or '').upper() == 'RARE'  # noqa: E731
mid_trade = lambda i: is_trade(i) and 35 <= ilvl(i) < 50  # noqa: E731
consum60 = lambda i: m(i).get('class_id') == 0 and max(ilvl(i), int(m(i).get('req_level') or 0)) >= 45  # noqa: E731
bm_rows = []
for label, days in [('farm weekend (Nov 15-16)', ['2026-11-15', '2026-11-16']), ('gold removed (Nov 17)', ['2026-11-17']),
                    ('after (Nov 18-20)', ['2026-11-18', '2026-11-19', '2026-11-20']),
                    ('a week on (Nov 22-25)', ['2026-11-22', '2026-11-23', '2026-11-24', '2026-11-25'])]:
    j = change(['2026-11-11', '2026-11-13'], days, min_days=1)
    rows = [summary(j, l60, low, f"level-50+ trade goods, {label}"),
            summary(j, consum60, low, f"level-45+ consumables, {label}"),
            summary(j, epic_gear, low, f"epic gear, {label}"),
            summary(j, rare_gear, low, f"rare gear, {label}"),
            summary(j, mid_trade, low, f"level 35-49 trade goods, {label}")]
    show(f"Blackmaw faucet: {label} vs Nov 11-13, against low-level materials", rows)
    lw = j[[low(i) for i in j.index]]
    print(f"    low-level materials themselves: price {pct(float(lw.dp.median()))}, supply {pct(float(lw.dq.median()))} (n={len(lw)})")
    bm_rows.append({'window': label, 'rows': rows, 'lowlevel_price_med': round(float(lw.dp.median()), 3),
                    'lowlevel_n': int(len(lw))})
# the farm's own drops
drops = {}
for name in ('Mote of Unstable Magic', 'Blackmaw Pouch'):
    ids = [i for i, x in meta.items() if (x or {}).get('name') == name]
    if ids:
        s = daily[daily['item'] == ids[0]].set_index('day')
        drops[name] = {d: {'price': int(r.mkt_avg), 'qty': int(r.qty_avg)} for d, r in s.iterrows() if d in FULL}
out['blackmaw'] = bm_rows
out['blackmaw_drops'] = drops
print('\n  farm drops by day (price c, qty):', json.dumps(drops)[:900])

# 3. The 1-copper minimum deposit (US, Nov 17 maintenance): cheap items against dearer ones
pre_d, post_d, late_d = ['2026-11-13', '2026-11-15', '2026-11-16'], ['2026-11-18', '2026-11-19', '2026-11-20'], \
    ['2026-11-22', '2026-11-23', '2026-11-24', '2026-11-25']
dep_rows = []
for label, days in [('Nov 18-20', post_d), ('Nov 22-25', late_d)]:
    j = change(pre_d, days, min_qty=5)
    price_before = j['p_a']

    def in_band(lo, hi, pb=price_before):
        return lambda i: commodity(i) and lo <= pb[i] < hi

    mid = in_band(500, 5000)
    rows = [summary(j, in_band(0, 50), mid, f"commodities under 50c, {label}"),
            summary(j, in_band(50, 100), mid, f"commodities 50c-1s, {label}"),
            summary(j, in_band(100, 500), mid, f"commodities 1s-5s, {label}"),
            summary(j, in_band(5000, float('inf')), mid, f"commodities 50s+, {label}")]
    show(f"1c deposit: {label} vs Nov 13-16, against commodities at 5s-50s", rows)
    dep_rows.append({'window': label, 'rows': rows})
# how many items were listed under 1s on each full scan (a cheaper deposit should bring more of them)
scan = bf_raw.copy()
scan['day'] = scan['day'].astype(str)
scan['mid'] = (scan.min_low + scan.min_high) / 2
per_day = []
for d in [x for x in FULL if x in set(scan['day'])]:
    s = scan[scan['day'] == d]
    per_day.append({'day': d, 'items': int(len(s)), 'under_1s': int((s.mid < 100).sum()),
                    'share_under_1s': round(float((s.mid < 100).mean()), 3),
                    'qty_under_1s': int(s.loc[s.mid < 100, 'qty'].sum()), 'qty_all': int(s['qty'].sum())})
print('\n  items listed under 1s per full scan:')
for r in per_day:
    print(f"    {r['day']}: {r['under_1s']} of {r['items']} items ({r['share_under_1s']:.1%}), "
          f"{r['qty_under_1s']:,} of {r['qty_all']:,} units")
out['deposit'] = {'rows': dep_rows, 'per_scan': per_day}

# 4. Dungeon cap (5 entries an hour, from about 18:00 UTC Nov 20): dungeon-farmed goods against open-world gathering
ench = lambda i: 'enchanting_mat' in tags(i)  # noqa: E731
cloth = lambda i: 'farm_cloth' in tags(i) and ilvl(i) >= 35  # noqa: E731
boe = lambda i: gear(i) and (m(i).get('quality') or '').upper() in ('UNCOMMON', 'RARE') and int(m(i).get('req_level') or 0) >= 40  # noqa: E731
openw = lambda i: bool(tags(i) & {'farm_herb', 'farm_ore'}) and ilvl(i) >= 35  # noqa: E731
dc_rows = []
for label, days in [('Nov 22-25', late_d), ('Nov 27-28 (API)', ['2026-11-27', '2026-11-28'])]:
    j = change(['2026-11-17', '2026-11-18', '2026-11-19'], days)
    rows = [summary(j, ench, openw, f"enchanting materials, {label}"),
            summary(j, cloth, openw, f"cloth (item level 35+), {label}"),
            summary(j, boe, openw, f"BoE green and blue gear (level 40+), {label}")]
    show(f"Dungeon cap: {label} vs Nov 17-19, against level 35+ herbs and ore", rows)
    for name in ('Runecloth', 'Mageweave Cloth', 'Felcloth', 'Greater Eternal Essence', 'Large Brilliant Shard',
                 'Illusion Dust', 'Dream Dust', 'Greater Nether Essence', 'Small Brilliant Shard'):
        ids = [i for i, x in meta.items() if (x or {}).get('name') == name]
        if ids and ids[0] in j.index:
            r = j.loc[ids[0]]
            print(f"    {name}: {r.p_a / 100:.2f}s -> {r.p_b / 100:.2f}s ({pct(r.dp)}), supply {pct(r.dq)}")
    dc_rows.append({'window': label, 'rows': rows})
out['dungeon_cap'] = dc_rows

# 5. The Dec 9 raid run-up so far, like for like. The prior's ramp starts Nov 24 15:00 (14 days before a peak the day
# before the unlock). (a) The lowest listing in the owner's Auctionator scans of Nov 22-25 against the median hourly
# lowest listing of the API's last 24 hours; (b) within the API alone, the same seven night hours (03:26-10:26 UTC)
# a day apart. The daily rows' market price (cheapest 15% of units) is not used here: for the Auctionator days it is
# the scan's lowest listing rescaled by one overlap day (clipped at 1.5x), which overstates moves on deep books
# (raid consumables read +11% that way against +2% by the lowest listing).
ev = next(e for e in ctx.calendar.events if e.id == 'raids-dec9')
profiles = ctx.priors.tag_profiles(ev.type)
raid_tags = set(profiles)
noraid = lambda i: not (tags(i) & raid_tags) and commodity(i)  # noqa: E731
hourly = st.load_hourly(114, days=30)
END = min(hourly['ts'].max(), pd.Timestamp(os.environ.get('RUNUP_END', '2026-11-29T19:26Z')))
scan = bf_raw.assign(day=bf_raw['day'].astype(str), mid=(bf_raw.min_low + bf_raw.min_high) / 2)


def scan_win(days):
    w = scan[scan['day'].isin(days)]
    return w.groupby('item').agg(p=('mid', 'median'), q=('qty', 'median'), n=('day', 'nunique'))


def hour_win(t0, t1):
    w = hourly[(hourly['ts'] > t0) & (hourly['ts'] <= t1)]
    return w.groupby('item').agg(p=('min', 'median'), q=('qty', 'median'), n=('ts', 'nunique'))


def pair(a, b, na, nb, min_qty=20):
    j = a.join(b, lsuffix='_a', rsuffix='_b', how='inner')
    j = j[(j.n_a >= na) & (j.n_b >= nb) & (j.q_a >= min_qty) & (j.p_a > 0) & (j.p_b > 0)]
    return j.assign(dp=np.log(j.p_b / j.p_a), dq=np.log(j.q_b.clip(lower=1) / j.q_a.clip(lower=1)))


ru = {'window_end': str(END), 'scan_vs_api': [], 'api_night_vs_night': []}
t_mid = (END - pd.Timedelta(hours=12)).to_pydatetime()
j = pair(scan_win(['2026-11-22', '2026-11-23', '2026-11-24', '2026-11-25']),
         hour_win(END - pd.Timedelta(hours=24), END), 2, 12)
n0, n1 = pd.Timestamp('2026-11-28T03:00Z'), pd.Timestamp('2026-11-29T03:00Z')
k = pair(hour_win(n0, n0 + pd.Timedelta(hours=7.5)), hour_win(n1, n1 + pd.Timedelta(hours=7.5)), 6, 6)
for tag in sorted(raid_tags):
    sel = lambda i, tag=tag: tag in tags(i)  # noqa: E731
    r = summary(j, sel, noraid, f"{tag}: scans Nov 22-25 -> API last 24 h")
    r.update({'tag': tag, 'expected_by_then': round(float(item_effect({tag}, [ev], ctx.priors, t_mid)[0]), 3),
              'expected_at_peak': round(float(profiles[tag].runup * float((ev.emphasis or {}).get(tag, 1.0))), 3)})
    ru['scan_vs_api'].append(r)
    r2 = summary(k, sel, noraid, f"{tag}: API Nov 28 night -> Nov 29 night")
    e0 = item_effect({tag}, [ev], ctx.priors, (n0 + pd.Timedelta(hours=4)).to_pydatetime())[0]
    e1 = item_effect({tag}, [ev], ctx.priors, (n1 + pd.Timedelta(hours=4)).to_pydatetime())[0]
    r2.update({'tag': tag, 'expected_step': round(float(e1 - e0), 3)})
    ru['api_night_vs_night'].append(r2)
show(f"Raid run-up so far, lowest listing: Auctionator Nov 22-25 -> API 24 h to {END}, against commodities with no raid tag",
     ru['scan_vs_api'])
for r in ru['scan_vs_api']:
    if r.get('n'):
        print(f"    {r['tag']:<18} expected by then {pct(r['expected_by_then'])} (at the peak {pct(r['expected_at_peak'])}), "
              f"observed vs control {pct((r.get('price_vs_control') or {}).get('diff'))}")
show('Raid run-up, API only: lowest listing 03:26-10:26 UTC Nov 28 -> the same hours Nov 29', ru['api_night_vs_night'])
for r in ru['api_night_vs_night']:
    if r.get('n'):
        print(f"    {r['tag']:<18} expected step {pct(r['expected_step'])}, observed vs control "
              f"{pct((r.get('price_vs_control') or {}).get('diff'))}")
out['raid_runup'] = ru

with open(os.path.join(os.environ.get('OUT', '.'), 'november_events.json'), 'w', encoding="utf-8") as fh:
    json.dump(out, fh, indent=1, default=str)
