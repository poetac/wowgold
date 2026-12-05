"""The goods a content phase moves, on Horde Normal (house 114): lowest-listing medians over chosen windows.

Written Dec 5, 2026 for research/history/phases.md and the stated tests C1 and C2 of research/AGENDA.md. It reads
the daily rows the pipeline keeps for good (daily/114/<month>.csv[.gz], min_med, days with 6 hours or more
collected) and, before Nov 27, the owner's Auctionator scans (midpoint of a day's lowest and highest minimum).
No resampling here: this prints the table. The tests' ranges come from the scorer named in the agenda.

Run: WOWGOLD_DATA=<a copy of the data branch> python research/history/scripts/phase_watch.py \
         --window base=2026-11-24:2026-11-27 --window now=2026-12-01:2026-12-04
"""
import argparse
import csv
import glob
import gzip
import os
import statistics
from datetime import date, timedelta

GOODS = {
    # flask herbs and raid consumables (the run-up and its decay: C2)
    13463: 'Dreamfoil', 13465: 'Mountain Silversage', 13466: 'Plaguebloom', 13467: 'Icecap', 13464: 'Golden Sansam',
    8846: 'Gromsblood', 8831: 'Purple Lotus', 13468: 'Black Lotus', 7068: 'Elemental Fire', 7067: 'Elemental Earth',
    6049: 'Fire Protection Potion', 13457: 'Greater Fire Protection Potion', 13444: 'Major Mana Potion',
    13446: 'Major Healing Potion', 13511: 'Flask of Distilled Wisdom', 13512: 'Flask of Supreme Power',
    13510: 'Flask of the Titans',
    # crafted Tier 1 inputs (C1)
    8170: 'Rugged Leather', 8171: 'Rugged Hide', 15407: 'Cured Rugged Hide', 4304: 'Thick Leather',
    15417: 'Devilsaur Leather', 12810: 'Enchanted Leather', 14047: 'Runecloth', 14048: 'Bolt of Runecloth',
    14342: 'Mooncloth', 14256: 'Felcloth', 12359: 'Thorium Bar', 12360: 'Arcanite Bar',
    # one-time and capped goods
    12363: 'Arcane Crystal', 12811: 'Righteous Orb', 14344: 'Large Brilliant Shard', 16204: 'Illusion Dust',
    16203: 'Greater Eternal Essence', 20725: 'Nexus Crystal',
}


def days(spec):
    a, b = (date.fromisoformat(x) for x in spec.split(':'))
    return [(a + timedelta(n)).isoformat() for n in range((b - a).days + 1)]


def load(root):
    price = {}
    for f in sorted(glob.glob(os.path.join(root, 'backfill/auctionator/pve-horde/*.csv'))):
        day = os.path.basename(f)[:10]
        for r in csv.DictReader(open(f)):
            try:
                item, lo, hi = int(r['item']), int(r['min_low']), int(r['min_high'])
            except (KeyError, ValueError):
                continue
            if item in GOODS and lo > 0:
                price.setdefault(item, {})[day] = (lo + hi) / 2
    for f in sorted(glob.glob(os.path.join(root, 'daily/114/*.csv*'))):
        op = gzip.open if f.endswith('.gz') else open
        with op(f, 'rt') as fh:
            for r in csv.DictReader(fh):
                try:
                    item, hours, p = int(r['item']), float(r['hours_covered'] or 0), float(r['min_med'] or 0)
                except (KeyError, ValueError):
                    continue
                if item in GOODS and hours >= 6 and p > 0:
                    price.setdefault(item, {})[r['day']] = p   # the API wins where both have a day
    return price


def fmt(c):
    if c is None:
        return '-'
    return f'{c / 10000:.2f}g' if c >= 10000 else f'{c / 100:.1f}s'


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--window', action='append', required=True, help='name=YYYY-MM-DD:YYYY-MM-DD (two or more)')
    args = ap.parse_args()
    wins = [(w.split('=')[0], days(w.split('=')[1])) for w in args.window]
    price = load(os.environ.get('WOWGOLD_DATA', 'datastore'))
    print('| Good | ' + ' | '.join(n for n, _ in wins) + ' | Change |')
    print('|---' * (len(wins) + 2) + '|')
    for item, name in GOODS.items():
        d = price.get(item, {})
        meds = []
        for _, ds in wins:
            v = [d[x] for x in ds if x in d]
            meds.append(statistics.median(v) if len(v) >= 2 else None)
        ch = f'{(meds[-1] / meds[0] - 1) * 100:+.0f}%' if meds[0] and meds[-1] else '-'
        print(f'| {name} | ' + ' | '.join(fmt(m) for m in meds) + f' | {ch} |')


if __name__ == '__main__':
    main()
