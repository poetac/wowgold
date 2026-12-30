import json
db=json.load(open('/tmp/wsf/assets/database/db.json'))
IT={i['id']:i for i in db['items']}
NPC={n['id']:n['name'] for n in db['npcs']}; Z={z['id']:z['name'] for z in db['zones']}
K={2:'Sta',3:'Int',4:'heal',5:'dmg',11:'sh',12:'pen',13:'Spi',17:'hit',18:'crit',31:'mp5'}
def stats(i):
    so=i.get('scalingOptions',{}).get('0',{})
    return {K[int(k)]:v for k,v in so.get('stats',{}).items() if int(k) in K}, so.get('ilvl')
def src(i):
    o=[];raid=False
    for s in i.get('sources',[]):
        k,v=next(iter(s.items()))
        if k=='drop':
            r=v.get('difficulty')==2 or Z.get(v.get('zoneId')) in ('Hyjal Summit','The Barrow Deeps',"Onyxia's Lair")
            raid|=r
            o.append(f"{NPC.get(v.get('npcId')) or v.get('otherName') or 'trash'} ({Z.get(v.get('zoneId'),'?')})"+(' RAID' if r else ''))
        elif k=='quest': o.append('quest '+str(v.get('name')))
        elif k=='crafted': o.append('crafted')
        elif k=='soldBy': o.append('vendor '+str(v.get('npcName')))
        elif k=='rep': o.append('rep')
        else: o.append(k)
    return '; '.join(dict.fromkeys(o)), raid
def show(iid):
    i=IT[iid]; s,il=stats(i); so,_=src(i)
    return f"{iid} {i['name']} req{i.get('reqLvl')} il{il} q{i['quality']} bind{i.get('bindType')} {s} | {so}"
