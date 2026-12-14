import json, pandas as pd, numpy as np
g=pd.DataFrame(json.load(open('/tmp/datastore/state/gold_history.json'))['points'],columns=['day','c']).set_index('day').c/1e4
l=pd.DataFrame(json.load(open('/tmp/datastore/state/level_history.json'))['points'],columns=['day','lvl']).set_index('day').lvl
x=pd.concat([g.rename('gold'),l],axis=1); x['delta']=x.gold.diff()
print(x.round(2).to_string())
pos=x.delta.drop('2026-12-12')
print('Nov27->Dec11 per day', round((g['2026-12-11']-g['2026-11-27'])/14,2), 'Dec6->Dec11', round((g['2026-12-11']-g['2026-12-06'])/5,2), 'Dec1->Dec11',round((g['2026-12-11']-g['2026-12-01'])/10,2))
# projections: from Jan 12 (60), start S, income I/day, raid consumables C/week
res=[]
for S in [50,150]:
  for I in [5,10,20]:
    for C in [0,35]:
        net=I-C/7
        days=(1100-S)/net if net>0 else np.inf
        res.append({'start_g_Jan12':S,'income_g_day':I,'raid_g_week':C,'net_g_day':round(net,1),'days':(round(days) if np.isfinite(days) else 'never'),'date':(pd.Timestamp('2027-01-12')+pd.Timedelta(days=days)).date() if np.isfinite(days) else None})
print(pd.DataFrame(res).to_string(index=False))
