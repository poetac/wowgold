"""Check the level 60 rankings against the gear sets the Forever simulator publishes (wowsims/forever ui/specs/*/gear_sets):
for every piece of every preset, where it stands in our list for its slot. Usage: check_presets.py <wowsims> <rankall dir> <items.json.gz>"""
import sys,json,gzip,glob,re,os,collections
WS,RA,IT=sys.argv[1:4]
I={r['id']:r for r in json.load(gzip.open(IT))['items']}
def slug(n): return re.sub(r'[^a-z0-9]+','_',n.lower().replace("'",'')).strip('_')
BYSLUG=collections.defaultdict(list)
for r in I.values(): BYSLUG[slug(r['name'])].append(r['id'])
SLOTS=['head','neck','shoulder','back','chest','wrist','hands','waist','legs','feet','finger1','finger2','trinket1','trinket2','main_hand','off_hand','ranged']
MAP={'druid/balance':'druid_balance','druid/feralbear':'druid_bear','druid/feralcat':'druid_cat','hunter/dps/gear_sets/bis_melee':'hunter_melee','hunter/dps/gear_sets/prebis_melee':'hunter_melee',
 'hunter/dps':'hunter_ranged','mage/dps/raidFire':'mage_fire','mage/dps/preraidFire':'mage_fire','mage/dps/raidFrost':'mage_frost','mage/dps/preraidFrost':'mage_frost','mage/dps/raidArcane':'mage_arcane','mage/dps/preraid':'mage_arcane',
 'paladin/holy':'paladin_holy','paladin/protection':'paladin_prot','paladin/retribution':'paladin_ret','priest/healer':'priest_holy','priest/dps':'priest_shadow',
 'rogue/dps/gear_sets/sinister':'rogue_combat','rogue/dps/gear_sets/backstab':'rogue_dagger','rogue/dps/gear_sets/muti':'rogue_dagger','rogue/dps/gear_sets/hemo':'rogue_combat',
 'shaman/elemental':'shaman_ele','shaman/enhancement':'shaman_enh','warlock/dps/gear_sets/aff':'warlock_aff','warlock/dps/gear_sets/demo':'warlock_demo','warlock/dps/gear_sets/destro':'warlock_destro',
 'warrior/dps/gear_sets/prebis_arms':'warrior_arms','warrior/dps/gear_sets/bis_arms':'warrior_arms','warrior/dps/gear_sets/p1_arms':'warrior_arms','warrior/dps/gear_sets/prebis_fury.':'warrior_fury','warrior/dps/gear_sets/bis_fury.':'warrior_fury','warrior/dps/gear_sets/p1_fury':'warrior_fury','warrior/protection':'warrior_prot'}
def spec_of(p):
    for k,v in sorted(MAP.items(),key=lambda kv:-len(kv[0])):
        if k in p: return v
def pieces(p):
    if p.endswith('.json'):
        return [(SLOTS[n],[x['id']]) for n,x in enumerate(json.load(open(p))['items']) if x.get('id')]
    o=[]
    for ln in open(p):
        m=re.match(r'(\w+)\s+([a-z0-9_]+)',ln)
        if not m or m[1] not in SLOTS: continue
        s=m[2]; s=re.sub(r'_ilvl\d+$','',s); ids=BYSLUG.get(s)
        while not ids and '_' in s: s=s.rsplit('_',1)[0]; ids=BYSLUG.get(s)
        o.append((m[1],ids if ids else m[2]))
    return o
def labels(slot,r):
    if slot.startswith('finger'): return ['Finger']
    if slot.startswith('trinket'): return ['Trinket']
    if slot in('main_hand',): return ['Two-hand','Main hand']
    if slot=='off_hand': return ['Off hand','Held off-hand','Shield']
    if slot=='ranged': return ['Ranged','Relic']
    return [slot.capitalize()]
def raidish(i):
    src=I.get(i,{}).get('sources') or []
    ks={x['kind'] for x in src}
    if any(x.get('rank_gear') for x in src): return True
    return 'raid' in ks and not (ks-{'raid'}) and I.get(i,{}).get('bind')=='BoP'
res=[]; tot=collections.Counter()
for p in sorted(glob.glob(WS+'/ui/specs/**/gear_sets/**/*.gear.*',recursive=True)):
    sp=spec_of(p)
    if not sp or not os.path.exists(f'{RA}/{sp}.json'): continue
    R=json.load(open(f'{RA}/{sp}.json'))['levels']['60']; rows=[]
    pre='pre' in os.path.basename(p).lower() or 'default' in p or 'budget' in p
    for slot,iids in pieces(p):
        if not isinstance(iids,list): iid=iids
        else:
            iid=iids[0]
            for x in iids:
                if any(x==int(k.split(':')[0]) for lab in labels(slot,None) for k,s_,h in R.get(lab,{}).get('top',[])): iid=x; break
        if not isinstance(iid,int): rows.append((slot,iid,'name not found',None)); tot['unknown']+=1; continue
        best=None
        for lab in labels(slot,I.get(iid)):
            t=R.get(lab,{}).get('top',[])+R.get(lab,{}).get('skill',[])
            ids=[]
            for k,s,h in t:
                i=int(k.split(':')[0])
                if pre and i!=iid and raidish(i): continue
                if i not in ids: ids.append(i)
            if iid in ids:
                rk=ids.index(iid)+1
                if best is None or rk<best[0]: best=(rk,lab,ids[0])
        nm=I.get(iid,{}).get('name',iid)
        if best: rows.append((slot,nm,best[0],I[best[2]]['name'])); tot['top1' if best[0]==1 else 'top3' if best[0]<=3 else 'top10' if best[0]<=10 else 'top40']+=1
        else:
            ph=I.get(iid,{}).get('phase'); rows.append((slot,nm,'not in our top 40'+(f' (phase {ph})' if ph!=1 else ''),None)); tot['out']+=1
    res.append((p.split('ui/specs/')[1],sp,rows))
for p,sp,rows in res:
    print(f'\n## {p} -> {sp}')
    for slot,nm,rk,ours in rows: print(f'  {slot:9} {nm:45} {rk}' + (f'   (our #1: {ours})' if ours and rk!=1 else ''))
print('\nTOTAL',dict(tot), 'pieces:',sum(tot.values()))
print('(pre-raid sets are ranked against our list without raid-only and PvP rank pieces)')
