"""Every market alert that reached his phone (state/alerts_sent.json, 14 days kept) against what house 114 did after
it: the lowest listing at the alert, its lowest and median over the next 3 hours, its median over 12 hours, and the
units counted sold. Accuracy audit of Dec 7, 2026 (docs/notes/accuracy-audit-2026-12-07.md).

    python3 -I research/studies/alert_outcomes.py <data worktree>
"""
import json, glob, pandas as pd, sys
ds = sys.argv[1]
frames=[pd.read_csv(f) for f in sorted(glob.glob(f"{ds}/hourly/114/*/*.csv"))]
h=pd.concat(frames); h['ts']=pd.to_datetime(h.ts,utc=True)
sent=json.load(open(f"{ds}/state/alerts_sent.json"))
log={}
for f in glob.glob(f"{ds}/learn/alerts/sent/*.jsonl"):
    for l in open(f):
        r=json.loads(l); log[(r['type'],r['item'],r['at'][:13])]=r
rows=[]
for k,v in sent.items():
    if not k.startswith(('anom:','target:')): continue
    p=k.split(':'); typ=p[1] if p[0]=='anom' else 'target'; item=int(p[-1])
    t=pd.Timestamp(v)
    g=h[h.item==item].sort_values('ts')
    before=g[g.ts<=t].tail(1)
    after=g[(g.ts>t)]
    def at(hrs, after=after, t=t):
        return after[after.ts <= t + pd.Timedelta(hours=hrs)]
    if before.empty: rows.append((k,v[:16],'no hourly row')); continue
    b=before.iloc[0]
    a3,a12=at(3),at(12)
    rows.append(dict(alert=k,at=v[:16],min0=b['min'],qty0=b.qty,d5=b.d5,
        min_3h=a3['min'].min() if len(a3) else None, med_3h=a3['min'].median() if len(a3) else None,
        min_12h_med=a12['min'].median() if len(a12) else None,
        sold_lo_12h=a12.sold_lo.clip(lower=0).sum(), sure_12h=a12.sold_sure.clip(lower=0).sum(), hrs=len(a12)))
pd.set_option('display.width',250); pd.set_option('display.max_columns',20)
print(pd.DataFrame([r for r in rows if isinstance(r,dict)]).sort_values('at').to_string())
