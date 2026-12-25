"""C2, how fast the raid run-up fades (research/AGENDA.md, stated Dec 5, 2026): the Sunday reading.

House 114. Group: the commodities E1 froze as "raid" (research/studies/data/run_up_2026-11-30.csv: a raid tag whose
ramp ends the day before the Dec 9 unlock) and the seven flask herbs. Control: commodities with no raid tag and no
`crafted_tier_mat` tag (C1's control), 20 or more units listed on the base window and on the day. Base: Nov 24-27,
from the owner's Auctionator scans (midpoint of the day's lowest and highest minimum; the API has no full day before
Nov 28). A day: the API's daily row (`min_med`, 6 hours or more). Per-day reading: the group's median log change from
the base minus the control's; ranges resample items (5th to 95th percentile). The run-up's size is the reading on
Dec 8; the answer is the first market week after Dec 9 whose seven-day median reading is under half of it, and the
first under 0.10. Read each Sunday from Dec 20; final Feb 1.

Run: WOWGOLD_DATA=<a copy of the data branch> python research/studies/raid_fade_c2.py [--json out.json]
"""
import argparse
import csv
import glob
import gzip
import json
import os
import statistics
import sys
from datetime import date, timedelta
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent.parent / 'src'))
from wowgold.config import Paths  # noqa: E402
from wowgold.pipeline import load_context  # noqa: E402

FLASK_HERBS = {13463, 13465, 13464, 8846, 13466, 13467, 13468}
BASE = ['2026-11-24', '2026-11-25', '2026-11-26', '2026-11-27']
RAIDISH = ('raid_', 'resist_', 'flask', 'potion', 'hyjal_raid', 'farm_herb', 'crafted_tier_mat')
RNG = np.random.default_rng(20261205)


def load(root):
    base_p, base_q = {}, {}
    for d in BASE:
        for r in csv.DictReader(open(os.path.join(root, 'backfill/auctionator/pve-horde', d + '.csv'))):
            try:
                i, lo, hi, q = int(r['item']), int(r['min_low']), int(r['min_high']), int(r['qty'] or 0)
            except (KeyError, ValueError):
                continue
            if lo > 0:
                base_p.setdefault(i, []).append((lo + hi) / 2)
                base_q.setdefault(i, []).append(q)
    day_p, day_q = {}, {}
    for f in sorted(glob.glob(os.path.join(root, 'daily/114/2026-12.csv*'))) + \
            sorted(glob.glob(os.path.join(root, 'daily/114/2027-*.csv*'))):
        op = gzip.open if f.endswith('.gz') else open
        with op(f, 'rt') as fh:
            for r in csv.DictReader(fh):
                try:
                    i, hrs, p, q = int(r['item']), float(r['hours_covered'] or 0), float(r['min_med'] or 0), \
                        float(r['qty_avg'] or 0)
                except (KeyError, ValueError):
                    continue
                if hrs >= 6 and p > 0:
                    day_p.setdefault(r['day'], {})[i] = p
                    day_q.setdefault(r['day'], {})[i] = q
    bp = {i: statistics.median(v) for i, v in base_p.items() if len(v) >= 2}
    bq = {i: statistics.median(v) for i, v in base_q.items() if len(v) >= 2}
    return bp, bq, day_p, day_q


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--json')
    a = ap.parse_args()
    ctx = load_context(Paths())
    meta, uni = ctx.meta, ctx.universe
    frozen = {int(r['item']) for r in csv.DictReader(open(HERE / 'data' / 'run_up_2026-11-30.csv'))
              if r['group'] == 'raid'}
    group = frozen | FLASK_HERBS

    def commodity(i):
        return (meta.get(i) or {}).get('class_id') in (0, 7, 15)

    def ctrl(i):
        t = set(uni.tags_for(i, meta))
        return commodity(i) and not any(x.startswith(RAIDISH) or x in RAIDISH for x in t)

    bp, bq, dp, dq = load(os.environ.get('WOWGOLD_DATA', 'datastore'))
    rows = []
    for d in sorted(dp):
        g = [np.log(dp[d][i] / bp[i]) for i in group if i in dp[d] and i in bp]
        c = [np.log(dp[d][i] / bp[i]) for i in dp[d] if i in bp and i not in group and ctrl(i)
             and bq.get(i, 0) >= 20 and dq[d].get(i, 0) >= 20]
        if len(g) < 10 or len(c) < 30:
            continue
        g, c = np.array(g), np.array(c)
        est = float(np.median(g) - np.median(c))
        bg = np.median(RNG.choice(g, (2000, len(g))), axis=1)
        bc = np.median(RNG.choice(c, (2000, len(c))), axis=1)
        lo, hi = np.percentile(bg - bc, [5, 95])
        rows.append({'day': d, 'n': len(g), 'control_n': len(c), 'reading': round(est, 3),
                     'lo90': round(float(lo), 3), 'hi90': round(float(hi), 3)})
    by = {r['day']: r for r in rows}
    runup = by.get('2026-12-08', {}).get('reading')
    print(f"run-up (Dec 8): {runup}")
    for r in rows:
        print(f"  {r['day']}  {r['reading']:+.3f} [{r['lo90']:+.3f}, {r['hi90']:+.3f}]  n={r['n']} ctrl={r['control_n']}")
    weeks = []
    start = date(2026, 12, 9)
    while True:
        ds = [(start + timedelta(k)).isoformat() for k in range(7)]
        v = [by[x]['reading'] for x in ds if x in by]
        if len(v) < 4:
            break
        weeks.append({'week_from': ds[0], 'days': len(v), 'median': round(statistics.median(v), 3)})
        start += timedelta(7)
    half = next((w['week_from'] for w in weeks if runup is not None and w['median'] < runup / 2), None)
    under10 = next((w['week_from'] for w in weeks if w['median'] < 0.10), None)
    print('weeks:', weeks)
    print(f"first week under half of the run-up: {half}; first under 0.10: {under10}")
    if a.json:
        json.dump({'runup_dec8': runup, 'days': rows, 'weeks': weeks, 'first_under_half': half,
                   'first_under_0_10': under10}, open(a.json, 'w'), indent=1)


if __name__ == '__main__':
    main()
