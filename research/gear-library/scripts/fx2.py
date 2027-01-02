"""(Jan 2, 2027: the same for pieces bound on pickup, which fx.py left out) Effects of non-weapon pieces and relics: with the piece against its bare stats, on a target of no creature type. out/fx/<spec>_<L>.json:
{K: dps per reference point (setup's own bonus stats kept), eff: {id: points}, pierce: points per spell piercing, vs: {id:sfx weapon points}}"""
import sys,os,json,copy,math,time,re
sys.path[:0]=['/home/user/lvl/specs','/home/user/lvl/py']
import lvl,gear as G
from direct import *
IT=2000; I=lvl.items()
def cooldown(i):
    c=[((x.get('onUse') or {}).get('cooldownMs') or 0)/1000 for x in I[i].get('itemEffects') or []]; p=[x for x in I[i].get('itemEffects') or [] if 'onUse' not in x]
    return max(c) if c and not p else 0
def fxjob(a):
    spec,L=a; out=f'/home/user/lvl/out/fx2/{spec}_{L}.json'; t0=time.time()
    if os.path.exists(out): return a,'have'
    lvl.BIN='/home/user/lvl/bin/sim%d'
    try:
        m=mod(spec); d=m.SPECS[spec]; cls=CLS[spec.split('_')[0]]; e=W[spec][str(L)]; keys=[];rqs=[]; dur=[0]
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
        add('b0',g0); add('b2',g0,vec({lvl.S[d['ref']]:2*N})); add('p',g0,vec({lvl.S['SpellPiercing']:10}))
        for q in range(1,4): add('s%d'%q,g0,seed=7+100000*q)
        seen=set(); steps=sorted(map(int,W[spec])); i=steps.index(L)
        for r in G.rows():
            if not r['fx'] or r['id'] in seen or r['slot']=='Weapon' or (r['slot']=='Ranged' and r['kind'] not in('idol','libram','totem')) or not G.usable(r,cls,L): continue
            if r['bind']!=1 or not r['src']: continue
            s={'Finger':'Finger1','Trinket':'Trinket1'}.get(r['slot'],r['slot']); seen.add(r['id'])
            import pseudo as PS
            st=dict(r['stats']); [st.__setitem__(lvl.S[a],st.get(lvl.S[a],0)+b) for a,b in PS.extra(r['pseudo'],spec).items()]
            g=dict(g0); g.pop(s,None); add((r['id'],0),g,vec(st)); g=dict(g,**{s:(r['id'],r['sfx'])}); add((r['id'],1),g)
        ar=arrange(spec); vs=[]
        for lab,(s,t,n) in ar.items():
            c=[r for r in G.rows() if r['slot'] in('Weapon','Ranged') and r['kind'] and I[r['id']]['scalingOptions']['0'].get('mobTypeStats') and r['bind']!=1 and G.usable(r,cls,L,dwl(spec,L)) and ok(t,r)]
            if False and ({'MainHand':e.get('mh'),'OffHand':e.get('oh'),'Ranged':e.get('ranged')}[s] or 0):
                add((lab,'ref'),gs[n])
                for r in c: add((lab,f"{r['id']}:{r['sfx']}"),dict(gs[n],**{s:(r['id'],r['sfx'])}))
        res=[]
        for j in range(0,len(rqs),60): res+=lvl.run(L,rqs[j:j+60])
        D={k:(None if x.get('error') else x.get('dps')) for k,x in zip(keys,res)}
        z=[D['b0'],D['s1'],D['s2'],D['s3']]; mz=sum(z)/4; sd=math.sqrt(sum((q-mz)**2 for q in z)/3); K=(D['b2']-D['b0'])/(2*N)
        eff={}; vs={}
        for k,v in D.items():
            if isinstance(k,str) or v is None: continue
            if isinstance(k[0],int):
                if k[1]==1 and D.get((k[0],0)) is not None:
                    x=(v-D[(k[0],0)])/K; 
                    if abs(x)>max(1.5,1.5*sd/K):
                        cd=cooldown(k[0]); eff[k[0]]=round(x*(min(1,dur[0]/cd) if cd else 1),2)
            elif k[1]!='ref': vs.setdefault(k[0],{})[k[1]]=round((v-D[(k[0],'ref')])/K,2)
        json.dump(dict(K=K,sd=sd/K,eff=eff,pierce=round((D['p']-D['b0'])/10/K,3),vs=vs,dur=dur[0]),open(out,'w')); return a,f'{len(rqs)} sims {time.time()-t0:.0f}s K {K:.4f} sd {sd/K:.2f} eff {len(eff)}'
    except Exception:
        import traceback; return a,'FAIL '+traceback.format_exc()[-500:]
def either(x): return fxjob(x[1]) if x[0]=='fx' else job(x[1])
if __name__=='__main__':
    J=[(s,int(L)) for s in DPS for L in W[s]]
    if len(sys.argv)>1: J=[j for j in J if re.search(sys.argv[1],f'{j[0]}_{j[1]}$')]
    os.makedirs('/home/user/lvl/out/fx2',exist_ok=True)
    q=[('fx',j) for j in J if not os.path.exists('/home/user/lvl/out/fx2/%s_%d.json'%j)]
    q.sort(key=lambda x:(x[1][1]%10!=0,x[0]!='fx',x[1][0])); print(len(q),'jobs',flush=True)
    with Pool(4) as p:
        for a,m in p.imap_unordered(either,q): print(a,m,flush=True)
