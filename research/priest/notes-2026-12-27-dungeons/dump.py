import csv,json,sys,re,collections
D='/tmp/db2/'
def rd(t): return list(csv.DictReader(open(D+t+'.csv',encoding='utf-8')))
names={int(r['ID']):r['Name_lang'] for r in rd('SpellName')}
desc={int(r['ID']):(r['Description_lang'],r['AuraDescription_lang']) for r in rd('Spell')}
cat={}
for r in rd('SpellCategories'): cat[int(r['SpellID'])]=(int(r['DispelType']),int(r['Mechanic']))
DT={0:'',1:'Magic',2:'Curse',3:'Disease',4:'Poison',7:'All',8:'npc',9:'Frenzy'}
MECH={int(r['ID']):r['StateName_lang'] for r in rd('SpellMechanic')}
emech=collections.defaultdict(set); auras=collections.defaultdict(set)
for r in rd('SpellEffect'):
    s=int(r['SpellID']); m=int(r['EffectMechanic']);
    if m: emech[s].add(MECH.get(m,m))
    a=int(r['EffectAura'])
    if a: auras[s].add(a)
cre=json.load(open('/tmp/cre.json'))
def spell(sid):
    dt,m=cat.get(sid,(0,0))
    ms=set(emech[sid]); 
    if m: ms.add(MECH.get(m,m))
    d=desc.get(sid,('',''))
    txt=(d[1] or d[0]).replace('\n',' ')
    return DT.get(dt,dt), ','.join(sorted(ms)), txt[:160]
mp=int(sys.argv[1]); filt=sys.argv[2] if len(sys.argv)>2 else None
rows=[(k,c) for k,c in cre.items() if mp in c['maps'] and (not filt or re.search(filt,c['name'] or '',re.I))]
rows.sort(key=lambda kc:-max(kc[1]['levels'] or [0]))
for k,c in rows:
    hp=c['hp']; hps=max((int(x) for v in hp.values() for x in (v if isinstance(v,list) else [v])),default=0)
    print(f"## {c['name']} ({k}) L{min(c['levels'] or [0])}-{max(c['levels'] or [0])} {','.join(c['cls'])} hp~{hps} deaths {c['deaths']}")
    for sid,n in sorted(c['casts'].items(),key=lambda x:-x[1]):
        sid=int(sid); dt,ms,t=spell(sid)
        print(f"   {n:5d} {names.get(sid) or c['names'].get(str(sid))} [{sid}] {dt} {ms} :: {t}")
