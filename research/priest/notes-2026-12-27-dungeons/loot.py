import sys,json,collections
sys.path.insert(0,'/home/user/lvl/py')
from gear import *
from lvl import *
db=json.load(open(W+'assets/database/db.json'))
NPC={n['id']:n['name'] for n in db['npcs']}; Z={z['id']:z['name'] for z in db['zones']}
HOLY={'HealingPower':1,'Intellect':.89,'Spirit':1.48,'MP5':2.98,'CritRating':.236,'Stamina':.1}
SHAD={"Intellect":0.26,"SpellDamage":1.0,"ShadowDamage":1.0,"SpellPiercing":2.49,"HitRating":1.2,"CritRating":0.99,"MP5":0.01,"Stamina":0.1}
ZONES={1417:'ST',1477:'ST',1584:'BRD',2557:'DM',1583:'BRS',1216:'BMH',16554:'BMH',17183:'BMH'}
inv=json.load(open('/tmp/work/inv.json'))['chars']['Edgarr']['gear']
allrows=[r for r in rows()]
byid=collections.defaultdict(list)
for r in allrows: byid[r['id']].append(r)
SLOTMAP={'1':'Head','2':'Neck','3':'Shoulder','5':'Chest','6':'Waist','7':'Legs','8':'Feet','9':'Wrist','10':'Hands','11':'Finger','12':'Finger','13':'Trinket','14':'Trinket','15':'Back','16':'MainHand','17':'OffHand','18':'Wand'}
def slotof(r):
    s=r['slot']
    if s=='Weapon': s='Staff' if r['hand']=='two' else ('OffHand' if r['kind']=='offhand' else 'MainHand')
    if s=='Ranged': s='Wand'
    return s
cur=collections.defaultdict(list)
for k,g in inv.items():
    rs=byid.get(g['item'],[])
    if not rs: continue
    best=max(rs,key=lambda r:score(r,HOLY))
    cur[SLOTMAP[k]].append((g['name'],round(score(best,HOLY),1),round(score(best,SHAD)+(best['dps']*.287 if SLOTMAP[k]=='Wand' else 0),1)))
# staff compares to MH+OH
mhoh=sum(x[1] for x in cur['MainHand']+cur['OffHand']); mhohs=sum(x[2] for x in cur['MainHand']+cur['OffHand'])
cur['Staff']=[('Charstone Dirk + Opulent Scepter',round(mhoh,1),round(mhohs,1))]
out=[]
for r in allrows:
    if not usable(r,'Priest',60) or r['faction']==1: continue
    drops=[s['drop'] for s in r['src'] if 'drop' in s]
    dz=[d for d in drops if d.get('zoneId') in ZONES]
    if not dz: continue
    s=slotof(r)
    h=score(r,HOLY); sh=score(r,SHAD)+(r['dps']*.287 if s=='Wand' else 0)
    ch=min((x[1] for x in cur.get(s,[])),default=0); cs=min((x[2] for x in cur.get(s,[])),default=0)
    who='; '.join(sorted({(NPC.get(d.get('npcId')) or d.get('otherName') or 'trash') for d in dz}))
    out.append(dict(z=ZONES[dz[0]['zoneId']],id=r['id'],sfx=r['sfx'],name=r['name'],slot=s,req=r['req'],bind='BoP' if r['bind']==1 else 'BoE',q=r['q'],
        holy=round(h,1),cur_holy=ch,up_h=round(h-ch,1),shadow=round(sh,1),cur_sh=cs,up_s=round(sh-cs,1),who=who,
        stats={STATS[k]:v for k,v in r['stats'].items() if v},fx=r['fx']))
json.dump(dict(cur=cur,items=out),open('/tmp/work/loot.json','w'))
print(json.dumps(cur))
for zz in ['ST','BRD','BMH','DM','BRS']:
    L=[o for o in out if o['z']==zz and o['sfx']==0 and (o['up_h']>3 or o['up_s']>3 or o['fx'] and (o['holy']>10))]
    L.sort(key=lambda o:-max(o['up_h'],o['up_s']))
    print('=====',zz,len(L))
    for o in L[:40]: print(f"{o['name']} [{o['slot']} r{o['req']} {o['bind']} q{o['q']}] H{o['holy']}(+{o['up_h']}) S{o['shadow']}(+{o['up_s']}) fx={o['fx']} <- {o['who']} :: {o['stats']}")
