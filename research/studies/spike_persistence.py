"""How much of a spike is left one and three hours on (house 114, every hourly row): a spike is a lowest listing at
2.5x or more its 7-day median, on a good with 10+ usually listed; `runb` is how many snapshots in a row it has been
spiked (2 = the first). Behind anomalies.SPIKE_KEEP_3H (docs/notes/accuracy-audit-2026-12-07.md).

    python3 -I research/studies/spike_persistence.py <data worktree>
"""
import glob, pandas as pd, numpy as np, sys
ds=sys.argv[1]
h=pd.concat([pd.read_csv(f,usecols=['ts','item','qty','min','sold_lo']) for f in sorted(glob.glob(f"{ds}/hourly/114/*/*.csv"))])
h['ts']=pd.to_datetime(h.ts,utc=True); h=h.sort_values(['item','ts'])
res=[]
for item,g in h.groupby('item'):
    g=g.set_index('ts')
    if len(g)<48: continue
    base=g['min'].rolling('7D',min_periods=24).median().shift(1)
    qbase=g['qty'].rolling('7D',min_periods=24).median().shift(1)
    r=g['min']/base
    sp=(r>=2.5)&(qbase>=10)
    run=sp.groupby((~sp).cumsum()).cumcount()+1  # consecutive spiked snapshots so far
    run=run.where(sp,0)
    m=g['min'].values; ts=g.index
    for i in np.where(sp.values)[0]:
        t=ts[i]; fut=g["min"][t+pd.Timedelta(minutes=30):t+pd.Timedelta(hours=3.5)]; nx=g["min"][t+pd.Timedelta(minutes=30):t+pd.Timedelta(hours=1.5)]
        if fut.empty: continue
        res.append(dict(item=item,run=int(run.iloc[i]),hold3=fut.iloc[-1]>=0.9*m[i],r3=fut.iloc[-1]/m[i],
                        still_spike3=fut.iloc[-1]>=2.5*base.iloc[i], r1=(nx.iloc[0]/m[i]) if len(nx) else np.nan, abovebase3=fut.iloc[-1]/base.iloc[i]))
d=pd.DataFrame(res); d['runb']=d.run.clip(upper=6)
print(len(d),'spiked item-hours')
print(d.groupby('runb').agg(n=('item','size'),items=('item','nunique'),hold3=('hold3','mean'),still_spike3=('still_spike3','mean'),med_r3=('r3','median'),med_r1=('r1','median'),hold1=('r1',lambda x:(x>=0.9).mean()),med_base3=('abovebase3','median')).round(2))
