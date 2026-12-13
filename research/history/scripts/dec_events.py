"""Two event studies of Horde Normal (house 114), written by the weekly research session of Dec 13, 2026.

1. The second Darkmoon Faire (Mulgore, Mon Dec 7 to Mon Dec 14). The turn-ins, against commodities near their
   merchant price, as research/history/scripts/november_events.py measured the first faire (Nov 9-16). Base: market
   day Dec 6 (the day before it opened). Read on day 2 (Dec 8, 15 hours covered), day 3 (Dec 9), days 5-6 (Dec 11-12).
   Price: the day's average market price (mkt_avg), as the November study used.

2. The alchemy hotfix of Dec 11 (Blizzard forum post at 22:06 UTC, "Adjustments to Consumables are Now Live"): the
   four flasks and many elixirs and potions need fewer of the raiding herbs, some take a Crystal Vial instead of an
   Imbued Vial, 30-minute stat elixirs last an hour, and the Damaged Undermine Supply Crate gives more raiding herbs
   plus Dark Rune and Death Lotus. An early read only: before = market day Dec 10 (the first full day after the raids
   opened Dec 9 23:00 UTC, so the raid demand is in both windows); after = market day Dec 12 (22 hours); market day
   Dec 11 straddles the post and is left out. Price: the median over the day's hours of the lowest listing (min_med),
   as hotfix_dec1.py. Groups against two controls: herbs the post does not name, and commodities with no raid tag.
   One day on each side is noise-prone; the raid unlock study of Dec 16 reads the longer window.

Liquid items only (20+ listed on the base day, 5+ for the faire). Log changes; group median minus control median
with a 90% interval from resampling items.
Run: WOWGOLD_DATA=<a copy of the data branch> python research/history/scripts/dec_events.py
Writes dec_events.json to $OUT (default: the current directory)."""
import json
import math
import os
import sys
from datetime import datetime, timezone

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..', '..', 'src'))
from wowgold.config import Paths  # noqa: E402
from wowgold.metadata import load_recipes  # noqa: E402
from wowgold.pipeline import load_context  # noqa: E402

RNG = np.random.default_rng(20261213)
ctx = load_context(Paths())
st, meta, uni = ctx.store, ctx.meta, ctx.universe
daily = st.load_daily(114, months=2)
daily['day'] = daily['day'].astype(str)
TAGS = {}


def m(i):
    return meta.get(int(i)) or {}


def name(i):
    return m(i).get('name') or ''


def tags(i):
    i = int(i)
    if i not in TAGS:
        TAGS[i] = set(uni.tags_for(i, meta))
    return TAGS[i]


def change(pre, post, col, min_qty):
    def win(days):
        w = daily[daily['day'].isin(days)]
        return w.groupby('item').agg(p=(col, 'median'), q=('qty_avg', 'median'), n=('day', 'nunique'))
    a, b = win(pre), win(post)
    j = a.join(b, lsuffix='_a', rsuffix='_b', how='inner')
    j = j[(j.n_a == len(pre)) & (j.n_b == len(post)) & (j.q_a >= min_qty) & (j.p_a > 0) & (j.p_b > 0)]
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
        print(f"  {r['group']:<46} n={r['n']:<3} price {pct(r['price_log'])} (ctrl {pct(r['control_price_log'])}, "
              f"n={r['control_n']}) diff {pct(pv.get('diff'))} [{pct(pv.get('lo90'))}, {pct(pv.get('hi90'))}]  "
              f"supply diff {pct(sv.get('diff'))} [{pct(sv.get('lo90'))}, {pct(sv.get('hi90'))}]")
        if r.get('items'):
            print('     ', ', '.join(f"{k} {pct(v)}" for k, v in sorted(r['items'].items(), key=lambda kv: kv[1])))


out = {'house': 114, 'made': datetime.now(timezone.utc).isoformat()}
commodity = lambda i: m(i).get('class_id') in (0, 7)  # noqa: E731

# 1. Darkmoon Faire, Mulgore, Dec 7-14
dmf = lambda i: 'dmf_turnin' in tags(i)  # noqa: E731
crafted_ids = {int(r['crafted_item']) for r in load_recipes(st) if r.get('crafted_item')}
drop = lambda i: dmf(i) and int(i) not in crafted_ids  # noqa: E731
crafted = lambda i: dmf(i) and int(i) in crafted_ids  # noqa: E731


def near_vendor(i, p):
    s = float(m(i).get('sell') or 0)
    return s > 0 and p <= 2.0 * s


BASE = ['2026-12-06']
dmf_rows = []
for label, days in [('day 2 (Dec 8)', ['2026-12-08']), ('day 3 (Dec 9)', ['2026-12-09']),
                    ('days 5-6 (Dec 11-12)', ['2026-12-11', '2026-12-12'])]:
    j = change(BASE, days, 'mkt_avg', 5)
    ctrl = lambda i, j=j: (not dmf(i)) and near_vendor(i, j.at[i, 'p_a']) and commodity(i)  # noqa: E731
    for sel, kind in ((drop, 'drops'), (crafted, 'crafted')):
        r = row(j, sel, ctrl, f"{kind} turn-ins, {label} vs Dec 6")
        rat = [j.at[i, 'p_b'] / float(m(i).get('sell')) for i in j.index if sel(i) and float(m(i).get('sell') or 0)]
        r['x_vendor_med'] = round(float(np.median(rat)), 2) if rat else None
        dmf_rows.append(r)
show('Darkmoon Faire Dec 7-14 (Mulgore): turn-ins vs commodities near their merchant price', dmf_rows)
out['darkmoon_faire_dec'] = dmf_rows

# 2. The alchemy hotfix of Dec 11
HERBS_CUT = {"Gromsblood", "Dreamfoil", "Icecap", "Mountain Silversage", "Blindweed", "Arthas' Tears", "Sungrass",
             "Ghost Mushroom", "Golden Sansam", "Plaguebloom"}
PRODUCTS = {"Flask of the Titans", "Flask of Distilled Wisdom", "Flask of Supreme Power",
            "Flask of Chromatic Resistance", "Greater Mageblood Elixir", "Elixir of the Phalanx", "Elixir of Ferocity",
            "Elixir of Cunning", "Elixir of the Grizzly", "Elixir of the Whale", "Elixir of Sages", "Elixir of the Owl",
            "Elixir of Shadow Power", "Greater Arcane Elixir", "Elixir of Nature Power",
            "Elixir of Wicked Regeneration", "Elixir of Greater Spirit", "Greater Cleric's Elixir",
            "Elixir of Greater Fortitude", "Distilled Firewater", "Major Mana Potion", "Superior Mana Potion",
            "Mighty Rage Potion", "Major Mender's Potion", "Major Frenzy Potion", "Major Spellblasting Potion"}
CRATE_IN = {"Dark Rune", "Death Lotus"}
CRATE_OUT = {"Raw Winter Squid", "Stonescale Eel", "Devilsaur Leather", "Huge Emerald"}
RAID = {'raid_consumable', 'raid_healer', 'raid_caster', 'raid_melee', 'raid_tank', 'raid_hunter', 'resist_fire'}
herb = lambda i: m(i).get('class_id') == 7 and m(i).get('subclass') == 'Herb'  # noqa: E731
herb_cut = lambda i: name(i) in HERBS_CUT  # noqa: E731
herb_other = lambda i: herb(i) and name(i) not in HERBS_CUT and name(i) not in CRATE_IN  # noqa: E731
product = lambda i: name(i) in PRODUCTS  # noqa: E731
named = HERBS_CUT | PRODUCTS | CRATE_IN | CRATE_OUT | {'Stonescale Oil', 'Imbued Vial', 'Crystal Vial'}
control = lambda i: commodity(i) and not (tags(i) & RAID) and name(i) not in named and not herb(i)  # noqa: E731
elixir_other = lambda i: (m(i).get('class_id') == 0 and ('Elixir' in name(i) or 'Potion' in name(i) or  # noqa: E731
                                                         'Flask' in name(i)) and name(i) not in PRODUCTS)
j = change(['2026-12-10'], ['2026-12-12'], 'min_med', 20)
alch = [row(j, herb_cut, herb_other, 'herbs the hotfix cuts vs other herbs'),
        row(j, herb_cut, control, 'herbs the hotfix cuts vs commodities, no raid tag'),
        row(j, herb_other, control, 'other herbs vs commodities, no raid tag'),
        row(j, product, elixir_other, 'changed flasks/elixirs/potions vs unchanged ones'),
        row(j, product, control, 'changed flasks/elixirs/potions vs commodities'),
        row(j, lambda i: name(i) in CRATE_IN, control, 'crate adds (Dark Rune, Death Lotus)'),
        row(j, lambda i: name(i) in CRATE_OUT, control, 'crate removes (squid, eel, Devilsaur, emerald)'),
        row(j, lambda i: name(i) in ('Stonescale Oil', 'Imbued Vial'), control, 'Stonescale Oil, Imbued Vial'),
        row(j, control, control, 'control: commodities, no raid tag')]
show('Alchemy hotfix Dec 11: market day Dec 12 vs Dec 10 (lowest listing)', alch)
out['alchemy_hotfix_dec11'] = {'pre': ['2026-12-10'], 'post': ['2026-12-12'], 'rows': alch}
with open(os.path.join(os.environ.get('OUT', '.'), 'dec_events.json'), 'w') as f:
    json.dump(out, f, indent=1, default=str)
