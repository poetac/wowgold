import json
D=json.load(open('rows2.json'))['shadow']
ARM=['Head','Neck','Shoulder','Back','Chest','Wrist','Hands','Waist','Legs','Feet']
SET='Raiments of Conviction'
def bonus(c): return (12 if c>=2 else 0)+(14 if c>=4 else 0)
def hit(r): return r['stats'].get('HitRating',0)
for raid in ['hyjal','bd','ony']:
  for label,allow in [('everything',lambda r:True),('no 3% chase',lambda r:not(r['kind']=='raid' and r['ilvl']==75))]:
    pool=[r for r in D if allow(r)]
    by={s:sorted([r for r in pool if r['slot']==s],key=lambda r:-r[f'shadow_{raid}']) for s in set(r['slot'] for r in pool)}
    v=lambda r:r[f'shadow_{raid}']
    dp={0:(0,[])}
    for s in ARM:
        cands=by.get(s,[])[:4]+[r for r in by.get(s,[]) if r['set']==SET and r['kind']=='raid'][:1]
        nd={}
        for c,(sc,l) in dp.items():
            for r in cands:
                k=c+(r['set']==SET and r['kind']=='raid'); ns=sc+v(r)
                if k not in nd or nd[k][0]<ns: nd[k]=(ns,l+[r])
        dp=nd
    c,(sc,l)=max(dp.items(),key=lambda kv:kv[1][0]+bonus(kv[0]))
    rings=by['Finger'][:2]; tr=by['Trinket'][:2]
    mh,oh,st=by['MainHand'][0],by['OffHand'][0],by['Staff'][0]
    wep=[mh,oh] if v(mh)+v(oh)>=v(st) else [st]
    allp=l+rings+tr+wep+[by['Wand'][0]]
    h=sum(hit(r) for r in allp)+(10 if c>=2 else 0)
    print(f"\n## {raid} {label}: score {sum(v(r) for r in allp)+bonus(c):.0f} tier {c} hit rating {h}")
    for r in allp: print(f"  {r['slot']:9} {v(r):6.1f} {r['name'][:36]:36} {r['kind']:8} {r['src'][:50]}")
