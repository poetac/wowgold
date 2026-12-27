import pandas as pd, glob, numpy as np
h=pd.concat([pd.read_csv(p,usecols=['ts','item','min','mkt','d5','qty','sold_sure']) for p in sorted(glob.glob('hourly/114/2026-12/*.csv'))])
h['t']=pd.to_datetime(h.ts,format='%Y-%m-%dT%H:%MZ',utc=True)
h=h.sort_values(['item','t'])
g=h.groupby('item')
h['ref']=g['min'].transform(lambda s:s.shift(1).rolling(24,min_periods=12).median())
h['nmin']=g['min'].shift(-1); h['nt']=g['t'].shift(-1)
h['n2']=g['min'].shift(-2)
e=h[(h['min']<0.7*h.ref)&((h.nt-h.t).dt.total_seconds()<=75*60)].copy()
e['profit']=(e.ref*0.97*0.95-e['min']).clip(lower=0)*e.d5.clip(upper=20)
for lo in [0,2000,10000]:
    s=e[e.profit>=lo]
    print(f'dips >=30% under 24h median, profit>={lo}c: n={len(s)} ({len(s)/27:.1f}/day); still that cheap next hour {(s.nmin<=s["min"]*1.05).mean():.0%}; back within 10% of usual next hour {(s.nmin>=0.9*s.ref).mean():.0%}')
s=e[e.profit>=2000]
print('gold/day if every >=20s dip caught at snapshot', round(s.profit.sum()/1e4/27,2))
# liquid goods only
liq=e[(e.sold_sure>0)&(e.profit>=2000)]
print('liquid', len(liq), (liq.nmin<=liq['min']*1.05).mean())
print('=== one-off cheap listings (the Bargains rule: <0.7x usual, <=5 units at that price) ===')
b=e[(e.d5<=5)&(e.profit>=2000)].copy()
print('n',len(b),'per day',round(len(b)/27,1))
gone=(b.nmin>=0.9*b.ref); still=(b.nmin<=b['min']*1.05)
print(f'gone by next hour {gone.mean():.0%}, still there {still.mean():.0%}')
# for the still-there: future 72h median of min
h2=h.set_index(['item','t'])['min']
def fut(r):
    try: s=h2.loc[r["item"]]
    except KeyError: return np.nan
    w=s[(s.index>r.t+pd.Timedelta(hours=2))&(s.index<=r.t+pd.Timedelta(hours=72))]
    return w.median() if len(w)>=12 else np.nan
st=b[still].copy()
st=st.sample(min(len(st),3000),random_state=1)
st['f']=st.apply(fut,axis=1)
st=st.dropna(subset=['f'])
st['ret']=st.f*0.95*0.97/st.nmin-1
print('still-there bargains bought next hour, sold at the 72h median lowest less cut: n',len(st),'median return',round(st.ret.median(),2),'share winning',round((st.ret>0).mean(),2))
st['pg']=(st.f*0.95*0.97-st.nmin)*st.d5.clip(upper=5)
print('median gold per buy (c)',st.pg.median(),'mean',round(st.pg.mean()))
