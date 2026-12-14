from common import *
W0=['2026-11-28','2026-11-29','2026-11-30']; W1=['2026-12-04','2026-12-05','2026-12-06']; W2=['2026-12-11','2026-12-12']
LASTWK=[f'2026-12-{i:02d}' for i in range(6,13)]
_D=None
def D():
    global _D
    if _D is None:
        d=load_all()
        d['ok']=(d.hours_covered>=12)&(~d.provisional)
        d['ss24']=np.where(d.sold_sure>=0, d.sold_sure/d.hours_covered*24, np.nan)
        d['sl24']=d.sold_lo/d.hours_covered*24
        _D=d
    return _D
def slope(x, col='min_med', days=None):
    x=x[x.ok & (x[col]>0)]
    if days: x=x[x.day.isin(days)]
    if len(x)<4: return np.nan
    t=(pd.to_datetime(x.day)-pd.Timestamp('2026-11-28')).dt.days.values
    b=np.polyfit(t,np.log(x[col].values),1)[0]
    return np.expm1(b*7)*100
def summ(items, col='min_med'):
    d=D(); rows=[]
    n2i=name2id()
    for nm in items:
        it=n2i.get(nm.lower()) if isinstance(nm,str) else nm
        x=d[(d.item==it)]
        r={'name':nm}
        h=x[x.house==114]
        ok=h[h.ok]
        def wp(dd,days): 
            v=dd[dd.ok & dd.day.isin(days)][col]; return v.median() if len(v) else np.nan
        r['first_day_114']=h.day.min()
        r['p_W0']=g(wp(h,W0)); r['p_W1']=g(wp(h,W1)); r['p_W2']=g(wp(h,W2))
        r['p_Dec13prov']=g(h[h.day=='2026-12-13'][col].median()) if col in h else None
        r['chg_W0_W2_%']=round((wp(h,W2)/wp(h,W0)-1)*100,1) if wp(h,W0)>0 else np.nan
        sl=[slope(x[x.house==hh],col) for hh in HOUSES]; sl7=[slope(x[x.house==hh],col,LASTWK) for hh in HOUSES]
        r['wk_slope_14d_%_med7']=round(np.nanmedian(sl),1) if not all(np.isnan(sl)) else np.nan
        r['wk_slope_last7_%_med7']=round(np.nanmedian(sl7),1) if not all(np.isnan(sl7)) else np.nan
        r['wk_slope_114_%']=round(slope(h,col),1)
        w2=[wp(x[x.house==hh],W2) for hh in HOUSES]
        r['W2_min_7h']=g(np.nanmin(w2)) if not all(np.isnan(w2)) else None; r['W2_max_7h']=g(np.nanmax(w2)) if not all(np.isnan(w2)) else None
        lw=x[x.ok & x.day.isin(LASTWK)]
        r['ss24_114']=round(lw[lw.house==114].ss24.median(),1)
        r['ss24_all7']=round(lw.groupby('house').ss24.median().sum(),1)
        r['sl24_114']=round(lw[lw.house==114].sl24.median(),1)
        r['qty_114_W2']=round(h[h.ok & h.day.isin(W2)].qty_avg.median(),0)
        rows.append(r)
    return pd.DataFrame(rows).set_index('name')
pd.set_option('display.width',300); pd.set_option('display.max_columns',40); pd.set_option('display.max_rows',200)
