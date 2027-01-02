"""(Jan 2, 2027, second pass) What fx.py and fx2.py left out, simulated the same way (the piece against its bare stats, same seed):
1. weapon effects for builds whose weapons were not simulated directly (casters: a staff's proc counts, its swing does not);
2. set bonuses the simulator implements, for every set with a bonus that is not plain stats: k pieces of the set against the
   same pieces' bare stats, for each bonus count k. Writes out/fx3/<spec>_<L>.json: {K, sd, eff: {id: points}, sets: {set id: {k: points}}}."""
import sys,os,json,copy,math,time,re,subprocess,gzip
sys.path[:0]=['/home/user/lvl/specs','/home/user/lvl/py']
import lvl,gear as G
from direct import *
import pseudo as PS, effects as EF
IT=int(os.environ.get('ITERS','2000')); I=lvl.items()
SETS=json.load(open('/home/user/wowgold/library/gear/sets.json'))
def registered():
    src=subprocess.run("grep -rh -A3 'NewItemSet(core.ItemSet{' sim --include=*.go",shell=True,capture_output=True,text=True,cwd='/home/user/ext/wowsims').stdout
    return set(map(int,re.findall(r'ID:\s*(\d+)',src))),set(re.findall(r'Name:\s*"([^"]+)"',src))
RID,RNAME=registered()
ROWS=None
def rows():
    global ROWS
    if ROWS is None: ROWS={}; [ROWS.setdefault(r['id'],r) for r in G.rows() if r['sfx']==0]
    return ROWS
def cooldown(i):
    c=[((x.get('onUse') or {}).get('cooldownMs') or 0)/1000 for x in I[i].get('itemEffects') or []]; p=[x for x in I[i].get('itemEffects') or [] if 'onUse' not in x]
    return max(c) if c and not p else 0
SLOTS={'Finger':['Finger1','Finger2'],'Trinket':['Trinket1','Trinket2']}
def set_jobs(spec,L,cls,role):
    """[(set id, [k...], pieces in wear order)] for sets the simulator implements that have a bonus beyond plain stats."""
    o=[]
    for sid,v in SETS.items():
        if not(int(sid) in RID or v.get('name') in RNAME): continue
        if all(EF.classify(b['text'],spec,role)[0] in('stat','resist') for b in v['bonuses']): continue
        ps=[rows()[p] for p in v['pieces'] if p in rows()]
        ps=[r for r in ps if r['req']<=L and G.usable(r,cls,L) and r['slot'] not in('Weapon','Ranged')]
        mx=G.MAXARMOR[cls]-(1 if G.MAXARMOR[cls]>=3 and L<40 else 0)
        if any(r.get('armor') and r['armor']<mx-(1 if role!='tank' and cls in('Warrior','Paladin') else 0) for r in ps): continue   # a set of lighter armor than the build wears is not worn
        if not ps or max(r['req'] for r in ps)<L-15: continue   # an old set does not rank at this level
        ks=[b['count'] for b in v['bonuses'] if b['count']<=len(ps)]
        if ks: o.append((sid,sorted(set(ks)),sorted(ps,key=lambda r:(-r['req'],r['id']))))
    return o
def fxjob(a):
    spec,L=a; out=f'/home/user/lvl/out/fx3/{spec}_{L}.json'; t0=time.time()
    if os.path.exists(out): return a,'have'
    lvl.BIN='/home/user/lvl/bin/sim%d'
    try:
        m=mod(spec); d=m.SPECS[spec]; cls=CLS[spec.split('_')[0]]; e=W[spec][str(L)]; keys=[];rqs=[]; dur=[0]; role=m.SPECS[spec]['role']
        def add(k,g,bonus=None,seed=7):
            u=m.setup(spec,L,g); pl=copy.deepcopy(u['player'])
            if bonus: addbonus(pl,bonus)
            enc=neutral(u.get('enc') or lvl.encounter(L)); dur[0]=enc['duration']
            keys.append(k); rqs.append({'id':str(len(keys)),'sim':{'raid':{'parties':[{'players':[pl],'buffs':u.get('party') or {}}],'buffs':u.get('raid') or {},'debuffs':u.get('debuffs') or {},'numActiveParties':1},'encounter':enc,'simOptions':{'iterations':IT,'randomSeed':seed}}})
        gs={n:G.typical_gear(cls,L,e['w'],arr,dwl(spec,L)) for n,arr in enumerate(d['weapons'])}; g0=gs[0]; N=20+L
        def vec(st):
            b=[0]*40
            for k,v in st.items(): b[k]+=v
            return b
        def bare(rs):
            st={}
            for r in rs:
                for k,v in r['stats'].items(): st[k]=st.get(k,0)+v
                for a,b in PS.extra(r['pseudo'],spec).items(): st[lvl.S[a]]=st.get(lvl.S[a],0)+b
            return st
        add('b0',g0); add('b2',g0,vec({lvl.S[d['ref']]:2*N}))
        for q in range(1,4): add('s%d'%q,g0,seed=7+100000*q)
        nw=0
        if not e.get('mh') and os.environ.get('WEAPONS')=='1':
            seen=set()
            for r in G.rows():
                if r['slot']!='Weapon' or not r['fx'] or r['id'] in seen or r['sfx'] or not(L-15<=r['req']<=L) or not G.usable(r,cls,L,dwl(spec,L)): continue
                seen.add(r['id']); g=dict(g0); g.pop('MainHand',None)
                if r['hand']=='two': g.pop('OffHand',None)
                add((r['id'],0),g,vec(bare([r]))); add((r['id'],1),dict(g,MainHand=(r['id'],0))); nw+=1
        sj=set_jobs(spec,L,cls,role)
        for sid,ks,ps in sj:
            for k in ks:
                used={}; take=[]
                for r in ps:
                    for s in SLOTS.get(r['slot'],[r['slot']]):
                        if s not in used: used[s]=r; take.append(r); break
                    if len(take)==k: break
                if len(take)<k: continue
                g=dict(g0)
                for s in used: g.pop(s,None)
                add(('set',sid,k,0),g,vec(bare(take))); add(('set',sid,k,1),dict(g,**{s:(r['id'],0) for s,r in used.items()}))
        res=[]
        for j in range(0,len(rqs),60): res+=lvl.run(L,rqs[j:j+60])
        D={k:(None if x.get('error') else x.get('dps')) for k,x in zip(keys,res)}
        z=[D['b0'],D['s1'],D['s2'],D['s3']]; mz=sum(z)/4; sd=math.sqrt(sum((q-mz)**2 for q in z)/3); K=(D['b2']-D['b0'])/(2*N)
        eff={}; sets={}
        for k,v in D.items():
            if isinstance(k,str) or v is None: continue
            if k[0]=='set':
                if k[3]==1 and D.get(k[:3]+(0,)) is not None: sets.setdefault(k[1],{})[k[2]]=round((v-D[k[:3]+(0,)])/K,2)
            elif k[1]==1 and D.get((k[0],0)) is not None:
                x=(v-D[(k[0],0)])/K
                if abs(x)>max(1.5,1.5*sd/K): eff[k[0]]=round(x,2)
        os.makedirs(os.path.dirname(out),exist_ok=True)
        json.dump(dict(K=K,sd=sd/K,eff=eff,sets=sets,dur=dur[0],weapons=nw,set_jobs=len(sj)),open(out,'w')); return a,f'{len(rqs)} sims {time.time()-t0:.0f}s K {K:.4f} sd {sd/K:.2f} eff {len(eff)} sets {len(sets)}'
    except Exception:
        import traceback; return a,'FAIL '+traceback.format_exc()[-800:]
if __name__=='__main__':
    J=[(s,int(L)) for s in DPS for L in W[s]]
    if len(sys.argv)>1: J=[j for j in J if re.search(sys.argv[1],f'{j[0]}_{j[1]}$')]
    q=[j for j in J if not os.path.exists('/home/user/lvl/out/fx3/%s_%d.json'%j)]
    q.sort(key=lambda j:(-j[1],j[0])); print(len(q),'jobs',flush=True)
    from multiprocessing import Pool
    with Pool(4) as p:
        for a,msg in p.imap_unordered(fxjob,q): print(a,msg,flush=True)
