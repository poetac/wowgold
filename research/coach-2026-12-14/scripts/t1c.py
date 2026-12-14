from summ import *
d=D()
for it,nm in [(14342,'Mooncloth'),(14256,'Felcloth')]:
    x=d[(d.item==it)&d.ok].copy()
    x['wk']=np.where(x.day<='2026-12-05','wk1 Nov29-Dec5', 'wk2 Dec6-12')
    x=x[x.day>='2026-11-29']
    a=x.groupby(['wk','house']).agg(ss=('ss24','mean'),sl=('sl24','mean'),p=('min_med','median'),q=('qty_avg','median')).round(1)
    a['p']=(a.p/1e4).round(2)
    print(nm); print(a.unstack(0).to_string())
