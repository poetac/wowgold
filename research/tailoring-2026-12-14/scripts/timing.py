"""When in the day the leveling cloth is cheapest on house 114 (Dec 1-14, hours in America/Phoenix), and the price
spread that sets the 'good at' limits in BUYING.md."""
import glob, os
import pandas as pd
DS = os.environ.get('WOWGOLD_DATA', '/tmp/datastore')
NAMES = {4338: 'Mageweave', 4306: 'Silk', 14047: 'Runecloth', 14341: 'Rune Thread', 4291: 'Silken Thread',
         14256: 'Felcloth', 2592: 'Wool', 2589: 'Linen', 3827: 'Mana Potion'}
x = pd.concat([pd.read_csv(f) for f in sorted(glob.glob(f'{DS}/hourly/114/2026-12/*.csv'))])
x = x[x.item.isin(list(NAMES))]
x['ts'] = pd.to_datetime(x.ts, utc=True)
x = x[x.ts >= '2026-12-01']
loc = x.ts.dt.tz_convert('America/Phoenix')
x['h'], x['ld'] = loc.dt.hour, loc.dt.date
x['rel'] = x['min'] / x.groupby(['item', 'ld'])['min'].transform('median')
ev = x[x.h.isin([20, 21, 22, 23, 0, 1])].groupby('item').rel.median()
md = x[x.h.isin(range(10, 17))].groupby('item').rel.median()
q = x.groupby('item')['min'].quantile([.1, .25, .5, .9]).unstack() / 100
for i, n in NAMES.items():
    print(f"{n:<14} evening {100*(ev[i]-1):+5.1f}%  midday {100*(md[i]-1):+5.1f}%  "
          f"lowest listing (silver) p10 {q.loc[i,.1]:.2f} p25 {q.loc[i,.25]:.2f} p50 {q.loc[i,.5]:.2f} p90 {q.loc[i,.9]:.2f}")
