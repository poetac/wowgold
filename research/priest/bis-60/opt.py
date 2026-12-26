import json,itertools
D=json.load(open('rows2.json'))['holy']
EST={19288:('Darkmoon Card: Blue Dragon',29,'est: 150 Spi x ~18% uptime'),272439:(None,24,'est: +72 Spi 15s/6min used on cooldown')}
ARM=['Head','Neck','Shoulder','Back','Chest','Wrist','Hands','Waist','Legs','Feet']
SETC='Vestments of Conviction'; SETV='Vestments of the Virtuous'
def val(r,raid):
    v=r[f'holy_{raid}'] if raid else r['holy']
    if r['id'] in EST: v=max(v,EST[r['id']][1]+(0 if r['id']!=272439 else 0))
    return v
def bonus(c,v):
    b=0
    if c>=2:b+=10*1.059
    if c>=4:b+=26
    if v>=3:b+=8*1.995
    if v>=4:b+=40
    if v>=6:b+=23
    return b
def solve(raid,allow):
    pool=[r for r in D if allow(r)]
    by={s:sorted([r for r in pool if r['slot']==s],key=lambda r:-val(r,raid)) for s in set(r['slot'] for r in pool)}
    # DP over armor slots with set counts
    dp={(0,0):(0,[])}
    for s in ARM:
        cands=by.get(s,[])[:4]+[r for r in by.get(s,[]) if r['set'] in(SETC,SETV)][:4]
        nd={}
        for (c,v),(sc,lst) in dp.items():
            for r in cands:
                k=(c+(r['set']==SETC and r['kind']!='crafted'),v+(r['set']==SETV))
                ns=sc+val(r,raid)
                if k not in nd or nd[k][0]<ns: nd[k]=(ns,lst+[r])
        dp=nd
    best=max(dp.items(),key=lambda kv:kv[1][0]+bonus(*kv[0]))
    (c,v),(sc,lst)=best
    rings=[r for r in by.get('Finger',[])][:2]
    trk=by.get('Trinket',[])[:2]
    mh=by['MainHand'][0];oh=by['OffHand'][0];st=by['Staff'][0]
    wep=[mh,oh] if val(mh,raid)+val(oh,raid)>=val(st,raid) else [st]
    wand=by['Wand'][0]
    allp=lst+rings+trk+wep+[wand]
    tot=sum(val(r,raid) for r in allp)+bonus(c,v)
    return tot,(c,v),allp
for raid in ['hyjal','bd','ony']:
  for label,allow in [('everything',lambda r:True),('no 3% chase',lambda r:not(r['kind']=='raid' and r['ilvl']==75) and r['id']!=266153)]:
    tot,cv,p=solve(raid,allow)
    print(f"\n## {raid} {label}: score {tot:.0f} conviction {cv[0]} virtuous {cv[1]}")
    for r in p: print(f"  {r['slot']:9} {val(r,raid):6.1f} {r['name'][:36]:36} {r['kind']:8} {r['src'][:50]}")
