import os
import sys, numpy as np, pandas as pd
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..', '..', 'src'))
from wowgold import auctionator as A
from wowgold.store import Store
store = Store(os.environ.get('WOWGOLD_DATA', 'datastore'), '/tmp/wg-cache')
bf = A.load_backfill(store); bf['mid'] = (bf.min_low + bf.min_high) / 2
meta = store.load_items_meta()
by_name = {}
for i, m in meta.items():
    if m.get('name'): by_name.setdefault(m['name'].lower(), []).append(i)
def c(s):  # "1s 61c" -> copper
    t = 0
    for part in s.split():
        if part.endswith('g'): t += int(part[:-1]) * 10000
        elif part.endswith('s'): t += int(part[:-1]) * 100
        elif part.endswith('c'): t += int(part[:-1])
    return t
week1 = {"Linen Cloth": "30c", "Wool Cloth": "1s 61c", "Silk Cloth": "3s 90c", "Mageweave Cloth": "13s 1c",
 "Bolt of Silk Cloth": "14s 50c", "Bolt of Mageweave": "33s 49c", "Copper Ore": "86c", "Tin Ore": "3s 13c",
 "Iron Ore": "8s 94c", "Mithril Ore": "20s", "Copper Bar": "69c", "Iron Bar": "7s 69c", "Mithril Bar": "33s",
 "Heavy Stone": "7s 32c", "Light Leather": "38c", "Medium Leather": "1s 50c", "Heavy Leather": "5s 58c",
 "Thick Leather": "6s 86c", "Peacebloom": "32c", "Silverleaf": "18c", "Briarthorn": "1s 40c", "Bruiseweed": "1s 84c",
 "Kingsblood": "4s 10c", "Liferoot": "6s 86c", "Goldthorn": "22s 28c", "Fadeleaf": "14s 47c", "Strange Dust": "98c",
 "Lesser Magic Essence": "1s 58c", "Greater Magic Essence": "3s 35c", "Soul Dust": "8s 57c", "Vision Dust": "23s 90c",
 "Healing Potion": "3s 34c", "Greater Healing Potion": "9s 25c", "Mana Potion": "6s 64c", "Heavy Linen Bandage": "20c",
 "Heavy Silk Bandage": "7s", "Small Silk Pack": "65s", "Mageweave Bag": "2g 83s"}
rows = []
for n, p in week1.items():
    ids = [i for i in by_name.get(n.lower(), []) if i in set(bf.item)]
    if not ids: rows.append((n, c(p), None, None)); continue
    sub = bf[bf.item == ids[0]].sort_values('day')
    early = sub[sub.day <= '2026-11-08']
    now = sub[sub.day >= '2026-11-25'].mid.median()
    rows.append((n, c(p), round(float(early.mid.median())) if not early.empty else None, round(float(now)) if now == now else None))
d = pd.DataFrame(rows, columns=['item', 'us_median_nov7', 'h_normal_nov6_8', 'h_normal_nov25_27'])
d['chg_vs_nov7'] = (d.h_normal_nov25_27 / d.us_median_nov7 - 1).round(2)
print(d.to_string(index=False))
print('median change vs Nov 7 US median:', d.chg_vs_nov7.median())
d.to_csv('./week1_vs_now.csv', index=False)
