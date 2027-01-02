"""Every-source ranking for every class setup, level 1-60 and slot (Jan 2, 2027). Same scoring as rank.py (Dec 26):
weights from the level-built simulator, weapons and effect pieces simulated directly where they were; what the direct
runs did not cover is estimated from the weights, calibrated on the simulated pieces of the same slot and level.
Writes out/rankall/<spec>.json: {levels: {L: {slot: {top: [[key, score, how]], by_source: {kind: [[key, score, how]]}, skill: [...]}}}}.
how: 'sim' simulated directly, 'fx+sim' effect value simulated, 'est' weights calibrated on simulated pieces,
'' weights only, 'fx' has an effect the score does not count, 'vs' only a creature-type bonus not counted."""
import sys,json,os,re,gzip
sys.path[:0]=['/home/user/lvl/specs','/home/user/lvl/py']
import numpy as np, gear as G, lvl
from direct import W,CLS,mod,arrange,dwl,ok
import rank as RK
from multiprocessing import Pool
import pseudo as PS, setbonus as SB
SETS=json.load(open('/home/user/wowgold/library/gear/sets.json'))
SETOF={p:sid for sid,v in SETS.items() for p in (v.get('pieces') or [])}
M0=RK.M.copy()
LIB=json.load(gzip.open(os.environ.get('LIB','/home/user/wowgold/library/gear/items.json.gz')))['items']
LI={r['id']:r for r in LIB}
def kindsof(iid):
    """Every way to get a piece: its sources' kinds, PvP rank vendors as pvp, 'auction house' when it can be traded."""
    r=LI.get(iid) or {}; ks={s['kind'] for s in r.get('sources',[])}
    if 'pvp' in ks: ks.discard('vendor')
    if r.get('needs_rep'): ks.add('reputation')
    if r.get('bind') in('BoE','BoU'): ks.add('auction house')
    return ks or {'unknown'}
def use_avg(iid,w):
    """On-use stat buffs averaged over their cooldown (healers and tanks, whose effects were not simulated)."""
    t=0
    for e in lvl.items()[iid].get('itemEffects') or []:
        u=e.get('onUse'); st=((e.get('scalingOptions') or {}).get('0') or {}).get('stats') or {}
        if u and u.get('cooldownMs') and st and e.get('effectDurationMs'):
            t+=sum(w[int(k)]*v for k,v in st.items())*min(1,e['effectDurationMs']/u['cooldownMs'])
    return t
def avail(iid,req):
    """The level a piece can be had: its required level, else a quest's level, else item level minus 5 (rank.py's rule)."""
    r=LI.get(iid) or {}
    if r.get('req',0)>1: return r['req']
    ql=[s.get('quest_level') for s in r.get('sources',[]) if s['kind']=='quest' and s.get('quest_level')]
    return min(ql) if ql else req
R=RK.R
for r in R: r['req']=avail(r['id'],r['req'])
REQ=np.array([r['req'] for r in R]); RK.REQ=REQ
KIND=[kindsof(r['id']) for r in R]
SINGLE=['Head','Neck','Shoulder','Back','Chest','Wrist','Hands','Waist','Legs','Feet']
UNIQ={r['id']:bool(r.get('unique')) for r in LIB}
def bonus_value(sid,k,spec,wl):
    v=0; parts=[]
    for b in SETS[sid]['bonuses']:
        if b['count']>k: continue
        st=SB.stats(b['text'],spec)
        if st is None: parts.append(b['text']); continue
        v+=sum(wl[lvl.S[a]]*x for a,x in st.items() if a in lvl.S)
    return v,parts
def side_ok(iid,side):
    r=LI.get(iid) or {}
    if r.get('faction') and r['faction']!=side: return False
    src=r.get('sources') or []
    if not src: return True
    return any(s.get('side') in (None,side) for s in src) or r.get('bind') in('BoE','BoU')
def loadout(spec,res,arr,wl,L,side=None):
    """The best whole set at level L from the lists: one piece a slot, two rings and two trinkets (different items), the
    best weapon arrangement, then set bonuses that pay for the pieces they displace (greedy, stats bonuses only)."""
    cand={}
    for lab,v in res.items():
        if lab.startswith('_'): continue
        c={}
        for k,sc,h in v['top']+v.get('set_pieces',[]):
            i=int(k.split(':')[0])
            if side and not side_ok(i,side): continue
            if any(x.get('rank_gear') for x in (LI.get(i) or {}).get('sources',[])): continue   # PvP rank rewards: lists only
            if i not in c or sc>c[i][1]: c[i]=(k,sc,h)
        cand[lab]=sorted(c.values(),key=lambda x:-x[1])
    pick={}
    for lab in SINGLE+['Relic']:
        if cand.get(lab): pick[lab]=[cand[lab][0]]
    for lab in ('Finger','Trinket'):
        if cand.get(lab): pick[lab]=cand[lab][:2]
    groups={}
    for lab,(slot,t,n) in arr.items():
        if lab=='Ranged': continue
        groups.setdefault(n,[]).append(lab)
    best=None
    for n,labs in groups.items():
        if not all(cand.get(l) for l in labs) and not any(cand.get(l) for l in labs): continue
        v=0; p={}
        used=set()
        for l in sorted(labs,key=lambda l:l!='Main hand'):
            c=[x for x in cand.get(l,[]) if not (UNIQ.get(int(x[0].split(':')[0])) and int(x[0].split(':')[0]) in used)]
            if c: p[l]=[c[0]]; v+=c[0][1]; used.add(int(c[0][0].split(':')[0]))
        if best is None or v>best[0]: best=(v,p)
    if best: pick.update(best[1])
    if cand.get('Ranged') and 'Ranged' in arr: pick['Ranged']=[cand['Ranged'][0]]
    def total(): return sum(x[1] for v in pick.values() for x in v)
    base=total(); locked=set(); used_sets=[]
    for _ in range(3):
        opt=None
        for sid,S_ in SETS.items():
            if sid in [u[0] for u in used_sets]: continue
            slots={}
            for lab,c in cand.items():
                if lab not in pick or lab in locked: continue
                for k,sc,h in c:
                    if SETOF.get(int(k.split(':')[0]))==sid:
                        cur=pick[lab]
                        if any(x[0].split(':')[0]==k.split(':')[0] for x in cur): loss=0
                        else: loss=min(x[1] for x in cur)-sc
                        if lab not in slots or loss<slots[lab][0]: slots[lab]=(loss,(k,sc,h))
            if len(slots)<2: continue
            order=sorted(slots.items(),key=lambda kv:kv[1][0])
            for kk in sorted({b['count'] for b in S_['bonuses']}):
                if kk>len(order): break
                bv,_=bonus_value(sid,kk,spec,wl)
                g=bv-sum(x[1][0] for x in order[:kk])
                if g>0.5 and (opt is None or g>opt[0]): opt=(g,sid,kk,order[:kk],bv)
        if not opt: break
        g,sid,kk,ch,bv=opt
        for lab,(loss,x) in ch:
            if lab in('Finger','Trinket'):
                cur=pick[lab]
                if not any(y[0].split(':')[0]==x[0].split(':')[0] for y in cur): cur=sorted(cur,key=lambda y:-y[1])[:1]+[x]
                pick[lab]=cur
            else: pick[lab]=[x]
            locked.add(lab)
        used_sets.append([sid,SETS[sid]['name'],kk,round(bv,1),bonus_value(sid,kk,spec,wl)[1]])
    return dict(pick=pick,total=round(total()+sum(u[3] for u in used_sets),1),without_sets=round(base,1),sets=used_sets)
def ranks(spec):
    os.makedirs('/home/user/lvl/out/rankall',exist_ok=True)
    cls=CLS[spec.split('_')[0]]; steps=sorted(map(int,W[spec])); role=mod(spec).SPECS[spec]['role']
    RK.M=M0.copy()
    for n,r in enumerate(R):
        for k,v in PS.extra(r.get('pseudo'),spec).items(): RK.M[n,lvl.S[k]]+=v
    S={s:RK.step_scores(spec,str(s)) for s in steps}; D={}
    WV={}
    for s in steps:
        e=RK.entry(spec,str(s)); w=np.zeros(40)
        for k,v in e['w'].items():
            if k in lvl.S: w[lvl.S[k]]=v
        WV[s]=w
    for s in steps:
        p=f'/home/user/lvl/out/direct/{spec}_{s}.json'; D[s]={}
        if os.path.exists(p):
            d=json.load(open(p)); f=RK.fxf(spec,s); q=d['K']/f['K'] if f else 1
            D[s]={a:{k:v*q for k,v in c.items()} for a,c in d['cand'].items() if a in arrange(spec)}
            for a,c in (f.get('vs') or {}).items():
                if a in D[s]: D[s][a].update(c)
    def eff2(spec,s):
        o=RK.eff(spec,s); p=f'/home/user/lvl/out/fx2/{spec}_{s}.json'
        if os.path.exists(p):
            d=json.load(open(p)); f0=RK.fxf(spec,s); q=(d['K']/f0['K']) if f0 and f0.get('K') else 1
            for i,x in (d.get('eff') or {}).items():
                it=lvl.items()[int(i)].get('itemEffects') or []; cd=max([((e.get('onUse') or {}).get('cooldownMs') or 0)/1000 for e in it] or [0])
                if cd and any('onUse' not in e for e in it): x*=min(1,d['dur']/cd)
                o.setdefault(int(i),x)
        return o
    EF={s:eff2(spec,s) for s in steps}
    arr=arrange(spec); start=1 if steps[0]<=15 else steps[0]
    use=np.array([G.usable(dict(r,req=0),cls,60,True) for r in R]); idx=np.where(use)[0]
    slotidx={}
    for n in idx:
        r=R[n]
        if r['kind'] in RK.RELIC: slotidx.setdefault('Relic',[]).append(n); continue
        if r['slot'] in('Weapon','Ranged'): continue
        slotidx.setdefault(r['slot'],[]).append(n)
    wtest={}
    for lab,(s,t,_) in arr.items(): wtest[lab]=[n for n in idx if R[n]['slot'] in('Weapon','Ranged') and R[n]['kind'] and ok(t,R[n])]
    if cls in('Warrior','Rogue') and 'Ranged' not in wtest:
        arr=dict(arr,Ranged=('Ranged',None,0)); wtest['Ranged']=[n for n in idx if R[n]['slot']=='Ranged']
    out={}
    for L in range(start,61):
        lo=max([s for s in steps if s<=L] or [steps[0]]); hi=min(s for s in steps if s>=L) if L<=steps[-1] else steps[-1]
        f=0 if hi==lo else (L-lo)/(hi-lo); base=S[lo][0]*(1-f)+S[hi][0]*f; dw=dwl(spec,L); res={}
        for lab,ns in list(slotidx.items())+list(wtest.items()):
            weap=lab in wtest; ns=[n for n in ns if REQ[n]<=L and G.usable(R[n],cls,L,dw)]
            if lab=='Off hand' and dw is not False and not dw: continue
            if not ns: continue
            d=D.get(hi,{}).get(lab,{}); wt=0
            if weap:
                g={'MainHand':'mh','OffHand':'oh','Ranged':'ranged'}[arr[lab][0]]
                wt=(S[lo][1].get(g) or 0)*(1-f)+(S[hi][1].get(g) or 0)*f
                if lab in('Shield','Held off-hand'): wt=0
                if spec=='priest_holy' and lab=='Ranged': wt=.1
            direct=weap and wt>0 and len(d)>=8
            sc={}; how={}
            formula={n:base[n]+wt*RK.DPSV[n] for n in ns}
            if direct:
                # calibrate the weights on the pieces the simulator ran at this step: sim ~ a + b * formula
                xs=[(formula[n],d[RK.KEY[n]]) for n in ns if RK.KEY[n] in d]
                if len(xs)>=5:
                    x=np.array(xs); b,a=np.polyfit(x[:,0],x[:,1],1)
                    if b<=0: b,a=1.0,float(np.median(x[:,1]-x[:,0]))
                else: b,a=1.0,0.0
            for n in ns:
                k=RK.KEY[n]
                if direct:
                    if k in d: sc[n]=d[k]; how[n]='sim'
                    else: sc[n]=a+b*formula[n]; how[n]='est'+('+fx' if RK.FX[n] else '')
                    continue
                v=formula[n]; e=''
                if RK.FX[n]:
                    x=EF[hi].get(R[n]['id'],0) if not weap else 0
                    if x: v+=x; e='fx+sim'
                    elif role!='dps' and not weap and use_avg(R[n]['id'],WV[lo]):
                        v+=use_avg(R[n]['id'],WV[lo]*(1-f)+WV[hi]*f); e='use-avg'
                    else: e='vs' if RK.VSONLY[n] else 'fx'
                sc[n]=v; how[n]=e
            def top(sel,N):
                b={}
                for n in sel: b.setdefault(R[n]['id'],[]).append(n)
                o=[]
                for i,x in sorted(b.items(),key=lambda kv:(-max(sc[n] for n in kv[1]),kv[0])):
                    x.sort(key=lambda n:-sc[n])
                    if not weap and sc[x[0]]<=0.01 and lab!='Relic': continue
                    o.append([RK.KEY[x[0]],round(float(sc[x[0]]),1),how[x[0]]])
                    if len(o)>=N: break
                return o
            plain=[n for n in sc if not RK.SK[n]]
            skill=[n for n in sc if RK.SK[n]]
            t=top(plain,40 if L==60 else 15)
            if not t: continue
            bys={}
            for kd in sorted({k for n in plain for k in KIND[n]}):
                x=top([n for n in plain if kd in KIND[n]],3)
                if x: bys[kd]=x
            res[lab]=dict(top=t,by_source=bys,skill=top(skill,3))
            sp=[n for n in plain if R[n]['id'] in SETOF]
            if sp: res[lab]['set_pieces']=top(sp,60)
        wl=WV[lo]*(1-f)+WV[hi]*f
        res['_loadout']={sd:loadout(spec,res,arr,wl,L,sd) for sd in ('Horde','Alliance')}
        out[L]=res
    json.dump(dict(role=role,label=mod(spec).SPECS[spec]['label'],cls=cls,ref=mod(spec).SPECS[spec]['ref'],start=start,levels=out),open(f'/home/user/lvl/out/rankall/{spec}.json','w'))
    return spec
if __name__=='__main__':
    J=[s for s in W if len(sys.argv)<2 or re.search(sys.argv[1],s)]
    with Pool(4) as p:
        for x in p.imap_unordered(ranks,J): print(x,flush=True)
