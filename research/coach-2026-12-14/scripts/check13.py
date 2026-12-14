from common import *
d=load_daily([114,111])
for h in [114,111]:
    x=hourly_day(h,'2026-12-12'); y=d[(d.house==h)&(d.day=='2026-12-12')]
    m=x.merge(y,on='item',suffixes=('_h','_d'))
    print(h, len(x), len(y), 'hc', x.hours_covered.iloc[0], y.hours_covered.iloc[0])
    for c in ['min_med','qty_avg','sold_lo','sold_sure']:
        r=(m[c+'_h']-m[c+'_d']).abs()
        print(c, 'exact share', round((r<1e-6).mean(),3), 'sum h vs d', m[c+'_h'].sum(), m[c+'_d'].sum())
for h in HOUSES:
    x=hourly_day(h,'2026-12-13'); print(h,'Dec13 hours', x.hours_covered.iloc[0], 'items',len(x))
