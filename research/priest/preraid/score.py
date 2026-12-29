import json,re,csv,glob,collections
db=json.load(open('/tmp/wsf/assets/database/db.json'))
IT={i['id']:i for i in db['items']}
NPC={n['id']:n['name'] for n in db['npcs']}; ZONE={z['id']:z['name'] for z in db['zones']}
rows=json.load(open('/mnt/project-files/gear-rankings/page/items.json'))
# weights (healing power = 1), from w.py
W=dict(D=dict(Spi=1.22,Int=1.83,mp5=2.55,crit=3.8),   # 54 dungeon, 2-min boss, one mana potion
       T=dict(Spi=0.82,Int=3.34,mp5=1.77,crit=4.0),   # 54 hard 45-s pull, no potion
       R=dict(Spi=1.06,Int=0.63,mp5=2.00,crit=4.2))   # 60 raid boss, 5 min
def parse(st):
    s=collections.Counter()
    for p in (st or '').split(', '):
        m=re.match(r'([+-]?[\d.]+) (.*)',p)
        if not m: continue
        v=float(m.group(1)); k=m.group(2)
        if k=='Intellect': s['Int']+=v
        elif k=='Spirit': s['Spi']+=v
        elif k=='Stamina': s['Sta']+=v
        elif k=='healing': s['heal']+=v
        elif k=='damage and healing': s['heal']+=v; s['dmg']+=v
        elif k=='spell damage': s['dmg']+=v
        elif k=='crit rating': s['critr']+=v
        elif k.startswith('mana per'):
            sec=float(k.split()[-2]) if k.split()[-2].replace('.','').isdigit() else 5
            s['mp5']+=v*5/sec
    return s
def score(s,w):
    return s['heal']+w['Spi']*s['Spi']+w["Int"]*s["Int"]+w['mp5']*s['mp5']+w['crit']*s['critr']/14
def src(i):
    out=[]
    for s in i.get('sources',[]):
        k,v=next(iter(s.items()))
        if k=='drop':
            out.append(f"{NPC.get(v.get('npcId')) or v.get('otherName') or 'trash'} ({ZONE.get(v.get('zoneId'),'?')}){' RAID' if v.get('difficulty')==2 else ''}")
        elif k=='quest': out.append(f"quest {v.get('name')}{' (Alliance)' if v.get('faction')==1 else ''}")
        elif k=='crafted': out.append(f"crafted prof {v.get('profession')}")
        elif k=='soldBy': out.append(f"vendor {v.get('npcName')}")
        else: out.append(k)
    return '; '.join(dict.fromkeys(out))
