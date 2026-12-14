from common import *
d=load_daily()
hc=d.groupby(['house','day'])['hours_covered'].max().unstack(0)
pd.set_option('display.width',200); pd.set_option('display.max_rows',100)
print(hc.round(1))
print('days >=12h per house (from 11-27):', (hc[hc.index>='2026-11-27']>=12).sum().to_dict())
print('days >=20h:', (hc[hc.index>='2026-11-27']>=20).sum().to_dict())
print('days in daily per house', hc.notna().sum().to_dict(), hc.index.min(), hc.index.max())
