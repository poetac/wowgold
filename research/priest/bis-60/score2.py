import sys,json,collections
sys.path.insert(0,'/home/user/lvl/py')
from gear import *
from lvl import *
it=items(); db=json.load(open(W+'assets/database/db.json'))
NPC={n['id']:n['name'] for n in db['npcs']}; ZONE={z['id']:z['name'] for z in db['zones']}
HOLY={'HealingPower':1,'Intellect':.627,'Spirit':1.059,'MP5':1.995,'CritRating':.301,'HasteRating':.007,'Stamina':.1}
SHAD={"Intellect":0.26,"SpellDamage":1.0,"ShadowDamage":1.0,"SpellPiercing":2.49,"HitRating":1.2,"CritRating":0.99,"HasteRating":-0.09,"MP5":0.01,"Stamina":0.1}
RAIDS={'hyjal':[1,2],'bd':[7,8],'ony':[8,9]}
def src(r):
    out=[]
    for s in r['src']:
        k,v=next(iter(s.items()))
        if k=='drop':
            n=NPC.get(v.get('npcId')) or v.get('otherName') or 'trash'
            out.append(f"{n}, {ZONE.get(v.get('zoneId'),'?')}")
        elif k=='quest': out.append(f"quest {v.get('name')}")
        elif k=='crafted': out.append({11:'Tailoring',8:'Leatherworking',3:'crafted (prof 3)',4:'Engineering'}.get(v.get('profession'),f"prof {v.get('profession')}"))
        elif k=='soldBy':
            if v.get('faction')!=1: out.append(f"vendor {v.get('npcName')}")
        elif k=='pvp': out.append('PvP rank' if v.get('rankGear') else 'PvP')
        elif k=='rep': out.append(f"rep {v.get('repFactionId')} lvl {v.get('repLevel')}")
    return '; '.join(dict.fromkeys(out)) or 'unknown'
def kind(r):
    t=json.dumps(r['src'])
    if '"difficulty": 2' in t: return 'raid'
    if 'pvp' in t: return 'pvp'
    if 'crafted' in t: return 'crafted'
    if 'Pix Xizzix' in t: return 'reals'
    if 'Mokvar' in t: return 'T0.5'
    if '"rep"' in t: return 'rep'
    if 'soldBy' in t: return 'vendor'
    if 'quest' in t: return 'quest'
    if 'World Drop' in t: return 'world/AH'
    if '"drop"' in t: return 'dungeon'
    return 'unknown'
out=[]
for r in rows():
    if not usable(r,'Priest',60): continue
    i=it[r['id']]
    if r['faction']==1 or any(s.get('pvp',{}).get('faction')==1 for s in r['src']): continue
    if r['prof'] and r['prof']!=11: continue
    if r['q']<2: continue
    o=i['scalingOptions']['0']; area=o.get('areaStats') or []
    slot=r['slot'] if r['slot']!='Weapon' else ('Staff' if r['hand']=='two' else 'OffHand' if r['kind']=='offhand' else 'MainHand')
    if slot=='Ranged': slot='Wand'
    st={STATS[k]:v for k,v in r['stats'].items() if v}
    rec=dict(id=r['id'],sfx=r['sfx'],name=r['name'],slot=slot,q=r['q'],ilvl=r['ilvl'],req=r['req'],bind='BoP' if r['bind']==1 else 'BoE',
        stats=st,fx=bool(i.get('itemEffects')),set=r['set'] or '',src=src(r),kind=kind(r),unique=bool(i.get('unique')),
        dps=round(r['dps'],1),area=[(a['areaType'],{STATS[k]:v for k,v in enumerate(a['unitStats']['stats']) if v}) for a in area])
    for spec,w in (('holy',HOLY),('shadow',SHAD)):
        base=score(r,w)+(r['dps']*0.287 if spec=='shadow' and slot=='Wand' else 0)
        rec[spec]=round(base,1)
        for rn,types in RAIDS.items():
            b=sum(w.get(k,0)*v for t,s in rec['area'] if t in types for k,v in s.items())
            rec[f'{spec}_{rn}']=round(base+b,1)
    out.append(rec)
# best suffix per id
best={}
for r in out:
    if r['id'] not in best or r['holy']>best[r['id']]['holy']: best[r['id']]=r
bests={}
for r in out:
    if r['id'] not in bests or r['shadow']>bests[r['id']]['shadow']: bests[r['id']]=r
json.dump(dict(holy=list(best.values()),shadow=list(bests.values())),open('rows2.json','w'))
print(len(best))
for r in best.values():
    if r['area'] and r['slot']=='Trinket': print(r['name'],r['area'],r['holy'],r['holy_hyjal'],r['holy_bd'])
