# Cost of the Tailoring 1-250 route (config/routes/tailoring.yaml) at house 114's Dec 11-12 prices.
from summ import *
import yaml
r=yaml.safe_load(open('/home/user/wowgold/config/routes/tailoring.yaml'))
d=D(); n2i=name2id(); m=meta()
def ah(nm):
    i=n2i.get(nm.lower()); x=d[(d.item==i)&(d.house==114)&d.ok&d.day.isin(W2)].min_med
    return x.median() if len(x) else np.nan
need={}
bolts=r['bolts']
def add(nm,q,lo):
    if nm in bolts and lo>=0:
        pass
    need[nm]=need.get(nm,0)+q
for a,b,rec,n,mats in r['steps']:
    for mat,q in mats.items(): need[mat]=need.get(mat,0)+q*n
    if rec in bolts:  # crafting bolts produces bolts that later steps consume
        need[rec]=need.get(rec,0)-n
# expand bolts into cloth
for b,v in bolts.items():
    q=need.pop(b,0)
    if q>0: need[v['cloth']]=need.get(v['cloth'],0)+q*v['qty']
tot=0; rows=[]
for k,q in sorted(need.items()):
    i=n2i.get(k.lower()); buy=m.get(i,{}).get('buy') if i else None
    p=ah(k); src='AH'
    if buy and (np.isnan(p) or buy<p): p=buy; src='vendor'
    c=q*p if q>0 else 0; tot+=c if not np.isnan(c) else 0
    rows.append((k,q,src,round(p/1e4,3) if not np.isnan(p) else None,round(c/1e4,2) if not np.isnan(c) else None))
for x in sorted(rows,key=lambda r:-(r[4] or 0)): print(x)
print('TOTAL g', round(tot/1e4,1))
