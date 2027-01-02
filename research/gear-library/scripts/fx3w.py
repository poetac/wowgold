"""(Jan 2, 2027) fx3w: weapon effects for builds whose weapons were not simulated directly (casters), each weapon against a
plain reference weapon of the same hand carrying the stat difference, so having a weapon at all does not count as its effect.
Two more plain weapons are run as controls: 'ctl' in the output is their spread, the noise floor of this comparison."""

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
def plain(cls,L,spec,hand):
    c=[r for r in G.rows() if r['slot']=='Weapon' and not r['fx'] and r['sfx']==0 and r['q']>=2 and r['req']<=L and G.usable(r,cls,L,dwl(spec,L)) and (r['hand']=='two')==(hand=='two') and r['kind'] not in('offhand','shield') and r['hand']!='off']
    c.sort(key=lambda r:(-r['req'],r['id'])); return c[:3]
def fxjob(a):
    spec,L=a; out=f'/home/user/lvl/out/fx3w/{spec}_{L}.json'; t0=time.time()
    if os.path.exists(out): return a,'have'
    lvl.BIN='/home/user/lvl/bin/sim%d'
    try:
        m=mod(spec); d=m.SPECS[spec]; cls=CLS[spec.split('_')[0]]; e=W[spec][str(L)]; keys=[];rqs=[]; dur=[0]
        if e.get('mh'): return a,'weapons simulated directly'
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
        def stat(r):
            st=dict(r['stats'])
            for a_,b_ in PS.extra(r['pseudo'],spec).items(): st[lvl.S[a_]]=st.get(lvl.S[a_],0)+b_
            return st
        def diff(r,ref):
            x=stat(r); y=stat(ref); return {k:x.get(k,0)-y.get(k,0) for k in set(x)|set(y)}
        add('b0',g0); add('b2',g0,vec({lvl.S[d['ref']]:2*N}))
        refs={h:plain(cls,L,spec,h) for h in('one','two')}
        def gear_with(r):
            g=dict(g0); g.pop('MainHand',None); g.pop('OffHand',None)
            return dict(g,MainHand=(r['id'],0))
        for h,rs in refs.items():
            for c in rs[1:]: add(('ctl',h,c['id'],1),gear_with(c)); add(('ctl',h,c['id'],0),gear_with(rs[0]),vec(diff(c,rs[0])))
        seen=set(); nw=0
        for r in G.rows():
            if r['slot']!='Weapon' or not r['fx'] or r['id'] in seen or r['sfx'] or not(L-15<=r['req']<=L) or not G.usable(r,cls,L,dwl(spec,L)): continue
            if r['kind'] in('offhand','shield') or r['hand']=='off': continue
            h='two' if r['hand']=='two' else 'one'
            if not refs[h]: continue
            seen.add(r['id']); ref=refs[h][0]
            add((r['id'],0),gear_with(ref),vec(diff(r,ref))); add((r['id'],1),gear_with(r)); nw+=1
        res=[]
        for j in range(0,len(rqs),60): res+=lvl.run(L,rqs[j:j+60])
        D={k:(None if x.get('error') else x.get('dps')) for k,x in zip(keys,res)}
        K=(D['b2']-D['b0'])/(2*N)
        ctl=[(D[k]-D[k[:3]+(0,)])/K for k in D if isinstance(k,tuple) and k[0]=='ctl' and k[3]==1 and D[k] is not None and D.get(k[:3]+(0,)) is not None]
        fl=max([abs(x) for x in ctl]+[1.5])
        eff={}
        for k,v in D.items():
            if isinstance(k,str) or k[0]=='ctl' or v is None or k[1]!=1 or D.get((k[0],0)) is None: continue
            x=(v-D[(k[0],0)])/K
            if abs(x)>1.5*fl: eff[k[0]]=round(x,2)
        os.makedirs(os.path.dirname(out),exist_ok=True)
        json.dump(dict(K=K,eff=eff,ctl=[round(x,2) for x in ctl],floor=round(fl,2),weapons=nw,refs={h:[r['id'] for r in rs] for h,rs in refs.items()}),open(out,'w'))
        return a,f'{len(rqs)} sims {time.time()-t0:.0f}s K {K:.4f} ctl {[round(x,1) for x in ctl]} eff {len(eff)}'
    except Exception:
        import traceback; return a,'FAIL '+traceback.format_exc()[-800:]
if __name__=='__main__':
    J=[(s,int(L)) for s in DPS for L in W[s] if not W[s][L].get('mh')]
    if len(sys.argv)>1: J=[j for j in J if re.search(sys.argv[1],f'{j[0]}_{j[1]}$')]
    q=[j for j in J if not os.path.exists('/home/user/lvl/out/fx3w/%s_%d.json'%j)]
    q.sort(key=lambda j:(-j[1],j[0])); print(len(q),'jobs',flush=True)
    from multiprocessing import Pool
    with Pool(2) as p:
        for a,msg in p.imap_unordered(fxjob,q): print(a,msg,flush=True)
