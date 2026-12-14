import json, pandas as pd, numpy as np, glob, os, re
DS='/tmp/datastore'
HOUSES=[114,111,113,116,117,120,124]
def names():
    m={}
    for f in [f'{DS}/static/items.jsonl']:
        for l in open(f):
            d=json.loads(l); m.setdefault(d['id'],d)
    return m
_meta=None
def meta():
    global _meta
    if _meta is None: _meta=names()
    return _meta
def name2id():
    out={}
    for i,d in sorted(meta().items()):
        if d.get('name'): out.setdefault(d['name'].lower(),i)
    return out
def load_daily(houses=HOUSES):
    fr=[]
    for h in houses:
        for f in sorted(glob.glob(f'{DS}/daily/{h}/*.csv*')):
            d=pd.read_csv(f); d['house']=h; fr.append(d)
    d=pd.concat(fr,ignore_index=True)
    d['hours_covered']=pd.to_numeric(d['hours_covered'],errors='coerce')
    return d
def load_backfill():
    fr=[]
    for f in sorted(glob.glob(f'{DS}/backfill/auctionator/*/*.csv')):
        d=pd.read_csv(f); d['day']=os.path.basename(f)[:10]; fr.append(d)
    return pd.concat(fr,ignore_index=True)
def g(c):
    return None if c is None or pd.isna(c) else round(c/1e4,3)
def hourly_day(h, day):
    """Provisional daily row for market day `day` from hourly rows (10:00 UTC to 10:00 UTC)."""
    t0=pd.Timestamp(day+'T10:00Z'); t1=t0+pd.Timedelta(days=1)
    fr=[]
    for dd in [t0.date(), t1.date()]:
        for ext in ['.csv','.csv.gz']:
            f=f'{DS}/hourly/{h}/{dd:%Y-%m}/{dd}{ext}'
            if os.path.exists(f):
                try: fr.append(pd.read_csv(f))
                except Exception: pass
    x=pd.concat(fr,ignore_index=True)
    x['ts']=pd.to_datetime(x['ts'],utc=True)
    x=x[(x.ts>=t0)&(x.ts<t1)]
    hrs=x.groupby('ts')['gap_h'].max()
    hc=float(hrs[hrs>0].sum())
    m=x[x.gap_h>0]
    agg=x.groupby('item').agg(min_med=('min','median'),qty_avg=('qty','mean'),obs=('ts','nunique'),d25_avg=('d25','mean'))
    if 'p50' in x: agg['p50_avg']=x.groupby('item')['p50'].mean()
    s=m.groupby('item')[['sold_lo','sold_hi','sold_sure']].apply(lambda g: g.clip(lower=0).sum())
    agg=agg.join(s)
    agg['hours_covered']=hc; agg['day']=day; agg['house']=h
    return agg.reset_index()
def load_all(with13=True):
    d=load_daily()
    if with13:
        ex=pd.concat([hourly_day(h,'2026-12-13') for h in HOUSES],ignore_index=True)
        ex['provisional']=True
        d=pd.concat([d,ex],ignore_index=True)
    d['provisional']=d.get('provisional',False)
    d['provisional']=d['provisional'].fillna(False).astype(bool)
    return d
