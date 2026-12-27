import sys,json,collections
sys.path.insert(0,'/home/user/lvl/py')
from gear import *
from lvl import *
HOLY={'HealingPower':1,'Intellect':.89,'Spirit':1.48,'MP5':2.98,'CritRating':.236,'Stamina':.1}
SHAD={"Intellect":0.26,"SpellDamage":1.0,"ShadowDamage":1.0,"SpellPiercing":2.49,"HitRating":1.2,"CritRating":0.99,"MP5":0.01,"Stamina":0.1}
def slotof(r):
    s=r['slot']
    if s=='Weapon': s='Staff' if r['hand']=='two' else ('OffHand' if r['kind']=='offhand' else 'MainHand')
    if s=='Ranged': s='Wand'
    return s
d=json.load(open('/tmp/work/loot.json')); cur=d['cur']
Q=json.load(open('/tmp/work/Q.json'))
byid=collections.defaultdict(list)
for r in rows(): byid[r['id']].append(r)
qs=[1446,3528,8257,3907,4024,4063,4132,4004,7201,4134,4136,4201,92069,92066,92065,92070,7489,7441,4983,4903,4724,4974,4866,4867,4729,4862,92343,97198,97327,5526,3373,4123,97197,4061,4062]
for q in qs:
    v=Q.get(str(q)); 
    if not v: print(q,'no record'); continue
    r=v.get('rewards',{}); its=[i['itemId'] for i in r.get('choices',[])]+[i['itemId'] for i in r.get('items',[])]
    out=[]
    for i in its:
        rs=[x for x in byid.get(i,[]) if usable(x,'Priest',60)]
        if not rs: out.append(f"{i}(n/a)"); continue
        x=max(rs,key=lambda x:score(x,HOLY)); s=slotof(x)
        h=score(x,HOLY); sh=score(x,SHAD)+(x['dps']*.287 if s=='Wand' else 0)
        ch=min((c[1] for c in cur.get(s,[])),default=0); cs=min((c[2] for c in cur.get(s,[])),default=0)
        out.append(f"{x['name']}[{s} r{x['req']}] H{h:.0f}({h-ch:+.0f}) S{sh:.0f}({sh-cs:+.0f})")
    print(q,v['title'],'L',v.get('level'),'min',v.get('minLevel'),'::',' | '.join(out))
