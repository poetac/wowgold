"""Cash on hand for the 1-230 route: what he holds is used first, merchant returns are spent again in the sitting,
disenchanted pieces are not cash until the dust sells. Run after prices.py (window Dec 12-14 for BUYING.md)."""
import sys; sys.path.insert(0,'.')
from opt import *
seg=summarize(route(1,230,'de',('6','5'),min_p=0.4),'de')
held={4338:157+10,4306:43,14047:10}   # his bags on Dec 14: 157 Mageweave + 2 Bolts of Mageweave, 43 Silk, 2 Bolts of Runecloth
cum=0; peak=0; rows=[]
fees={1:0,50:500,125:5000,200:50000}  # ranks: journeyman 5s @50, expert 50s @125, artisan 5g @200
seen=set(); spent_total=0; cash_back=0; de_back=0
for x in seg:
    r=x['r']; t=totals([x],'de'); cost=0
    for i,q in t['buy'].items():
        u=unit(i) or 0; h=held.get(i,0); use=min(h,q); held[i]=h-use; cost+=u*(q-use)
    fee=sum(v for k,v in fees.items() if x['frm']<=k<x['to'] or (k==x['frm']))
    for k in list(fees):
        if x['frm']<=k<x['to']: fees.pop(k)
    tc=r['tc'] if r['spell'] not in seen else 0; seen.add(r['spell'])
    vs=VS.get(r['creates'],0) or 0; dv,_=de_value(r['creates'])
    back_cash = vs*x['crafts'] if (r['creates'] not in BOLT and vs>=dv) else 0
    back_de = dv*x['crafts'] if (r['creates'] not in BOLT and dv>vs) else 0
    cum += cost+tc+fee; peak=max(peak,cum); cum -= back_cash
    spent_total+=cost+tc+fee; cash_back+=back_cash; de_back+=back_de
    rows.append((x['frm'],x['to'],r['name'],round(cost/1e4,2),round((tc+fee)/1e4,2),round(back_cash/1e4,2),round(back_de/1e4,2),round(cum/1e4,2)))
for r in rows: print(r)
print('spent',spent_total/1e4,'cash back',cash_back/1e4,'de mats',de_back/1e4,'peak cash',peak/1e4,'end net cash',cum/1e4)
