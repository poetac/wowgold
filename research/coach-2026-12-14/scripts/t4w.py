import pandas as pd, numpy as np
R=pd.read_pickle('/tmp/coach/groups.pkl')
W=['2026-12-11','2026-12-12']
gs=sorted(set(R.columns.get_level_values(1)))
rows=[]
for g in gs:
    for k in ['abs','rel']:
        if (114,g,k) not in R: continue
        v114=R[(114,g,k)].loc[W].mean()
        med=np.median([R[(h,g,k)].loc[W].mean() for h in [114,111,113,116,117,120,124]])
        rows.append((g,k,round(np.expm1(v114)*100,1),round(np.expm1(med)*100,1)))
print(pd.DataFrame(rows,columns=['group','kind','114_%','7h_median_%']).to_string(index=False))
