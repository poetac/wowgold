import sys, json, pandas as pd, numpy as np
import os
HERE=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,HERE)
DS=os.environ.get('WOWGOLD_DATA','/tmp/datastore')   # a copy of the data branch
OUT=os.environ.get('TL_OUT','/tmp/tl')                  # scratch: the priced window
os.makedirs(OUT,exist_ok=True)
sys.path.insert(0,os.path.join(HERE,'..','..','coach-2026-12-14','scripts'))
from common import load_daily, hourly_day
d=load_daily([114])
d13=hourly_day(114,'2026-12-13'); 
print('dec13 hours', d13.hours_covered.max())
d=pd.concat([d,d13],ignore_index=True)
d=d[d.hours_covered>=12]
days=['2026-12-11','2026-12-12','2026-12-13']
w=d[d.day.isin(days)]
pr=w.groupby('item').min_med.median()
qty=w.groupby('item').qty_avg.median()
sold=w.groupby('item').sold_sure.median()
w0=d[d.day.isin(['2026-11-28','2026-11-29','2026-11-30'])].groupby('item').min_med.median()
w1=d[d.day.isin(['2026-12-04','2026-12-05','2026-12-06'])].groupby('item').min_med.median()
out={int(i):{'p':float(pr[i]),'qty':float(qty.get(i,np.nan)),'sold':float(sold.get(i,np.nan)) if not pd.isna(sold.get(i,np.nan)) else None,
  'w0':float(w0[i]) if i in w0 else None,'w1':float(w1[i]) if i in w1 else None} for i in pr.index}
json.dump(out,open(os.path.join(OUT,'ah114.json'),'w'))
print(len(out))
