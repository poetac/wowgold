import pandas as pd, glob
h=pd.concat([pd.read_csv(p) for p in sorted(glob.glob('learn/flips/114/*.csv'))])
h['t']=pd.to_datetime(h.ts,format='%Y-%m-%dT%H:%MZ',utc=True)
looks=sorted(h.t.unique()); print('looks',len(looks),looks[0],looks[-1])
lk=pd.Series(looks); gap=lk.diff().dt.total_seconds()/60; print('gap min median',gap.median(), (gap<=75).mean())
f=h[h.item>0]; print('flip rows',len(f),'items',f.item.nunique(),'profit total g',f.profit.sum()/1e4)
print('profit dist (c):',f.profit.describe(percentiles=[.5,.75,.9,.99]).round(0).to_dict())
big=f[f.profit>=2000]; print('rows >=20s',len(big), 'per day', len(big)/ ((looks[-1]-looks[0]).days))
# persistence: next look within 75 min exists, was item there?
idx={t:i for i,t in enumerate(looks)}
S=set(zip(f.t,f.item))
res=[]
for t,it,p in zip(f.t,f.item,f.profit):
    i=idx[t]
    if i+1<len(looks) and (looks[i+1]-t).total_seconds()<=75*60:
        res.append((p,(looks[i+1],it) in S))
r=pd.DataFrame(res,columns=['p','next'])
for lo,hi in [(0,500),(500,2000),(2000,10000),(10000,1e9)]:
    s=r[(r.p>=lo)&(r.p<hi)]; print(f'profit {lo}-{hi}c: n={len(s)} still there next hour {s.next.mean():.0%}')
# hour of day spread Phoenix
f2=big.copy(); f2['ph']=(f2.t.dt.hour-7)%24; print(f2.groupby('ph').profit.agg(['count','sum']).T)
print(big.sort_values('profit',ascending=False).head(15)[['ts','name','vendor','cheapest','units','profit']])
print('=== excluding known-false (vendor 25000 Dec7 reagents, Blinding Powder) ===')
bad=set(f[(f.vendor==25000)].item)|set(f[f.name.str.contains('Blinding Powder',na=False)].item)
g=f[~f.item.isin(bad)]
print('rows',len(g),'total g',g.profit.sum()/1e4)
r2=[]
for t,it,p in zip(g.t,g.item,g.profit):
    i=idx[t]
    if i+1<len(looks) and (looks[i+1]-t).total_seconds()<=75*60:
        r2.append((p,(looks[i+1],it) in S))
r2=pd.DataFrame(r2,columns=['p','next'])
for lo,hi in [(0,500),(500,2000),(2000,10000),(10000,1e9)]:
    s=r2[(r2.p>=lo)&(r2.p<hi)]; print(f'profit {lo}-{hi}c: n={len(s)} next hour {s.next.mean():.0%} sum {s.p.sum()/1e4:.1f}g')
gb=g[g.profit>=2000]; days=(looks[-1]-looks[0]).days
print('>=20s real-ish rows',len(gb),'per day',round(len(gb)/days,2),'gold/day if all caught',round(gb.profit.sum()/1e4/days,2))
print(gb.sort_values('profit',ascending=False).head(20)[['ts','name','vendor','cheapest','units','profit']].to_string())
# last 14 days
rec=g[g.t>=looks[-1]-pd.Timedelta(days=14)]
print('last14 rows',len(rec),'>=20s',(rec.profit>=2000).sum(),'sum g',rec.profit.sum()/1e4)
