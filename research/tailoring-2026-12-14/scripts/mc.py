"""Craft-count luck: simulate the chosen route 2,000 times (each craft gives a point with the Classic chance)."""
import random
from opt import *
def sim(start,end,mode,seed):
    rnd=random.Random(seed); steps=route(start,end,mode,('6','5'),min_p=0.4)
    buy=0; back=0; crafts=0
    for s,(e,r,p,c) in steps:
        while True:
            crafts+=1; buy+=c if r['creates'] not in BOLT else 0
            back+=0 if r['creates'] in BOLT else salvage(r['creates'],mode)
            if rnd.random()<p: break
    return crafts,buy,back
for mode in ['vendor','de']:
    res=sorted(sim(1,230,mode,i) for i in range(2000))
    nets=sorted((b-k)/1e4 for _,b,k in res); cr=sorted(c for c,_,_ in res); bu=sorted(b/1e4 for _,b,_ in res)
    q=lambda a,f:a[int(f*(len(a)-1))]
    print(mode,'crafts p10/50/90',q(cr,.1),q(cr,.5),q(cr,.9),' gross bought (excl. bolts) p50/p90',round(q(bu,.5),1),round(q(bu,.9),1),' net p10/50/90',round(q(nets,.1),1),round(q(nets,.5),1),round(q(nets,.9),1))
