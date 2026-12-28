import sys,csv,gzip
import os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from score import *
SL={1:'Head',2:'Neck',3:'Shoulder',4:'Back',5:'Chest',6:'Wrist',7:'Hands',8:'Waist',9:'Legs',10:'Feet',11:'Finger',12:'Trinket'}
def slot(i):
    t=i.get('type')
    if t in SL:
        if t in (1,3,5,6,7,8,9,10) and i.get('armorType') not in (1,): return None
        return SL[t]
    if t==13:
        wt,ht=i.get('weaponType'),i.get('handType')
        if ht==4 and wt==8: return 'Staff'
        if ht in (1,2) and wt in (2,4): return 'MainHand'
        if ht==3 and wt==5: return 'OffHand'
        return None
    if t==14 and i.get('rangedWeaponType')==5: return 'Wand'
# prices: latest hour per (item,sfx)
price={}
for r in csv.DictReader(open('/tmp/ds/gear/hourly/114/2026-12/2026-12-28.csv')):
    if r['item']=='0' or not r['min']: continue
    price[(int(r['item']),int(r['sfx']))]=(r['ts'],int(r['min']),int(r['n']))
out=[]
for r in rows:
    iid,sfx,name,q,_,req,st=r[:7]
    i=IT.get(iid)
    if not i or q<2 or (req or 0)>60 or i.get('phase',1)!=1: continue
    if 'only ' in (st or '') and 'only Priest' not in st: continue
    sl=slot(i)
    if not sl: continue
    s=parse(st)
    if s['heal']<=0 and s['Int']+s['Spi']+s['mp5']<=0: continue
    so=src(i)
    if ' RAID' in so: continue
    if so and all('Alliance' in x for x in so.split('; ')): continue
    p=price.get((iid,sfx))
    out.append(dict(id=iid,sfx=sfx,name=name,slot=sl,q=q,req=req or 0,st=st,bind='BoP' if i.get('bindType')==1 else 'BoE',
        unique=bool(i.get('unique')),fx=bool(i.get('itemEffects')),src=so,
        D=round(score(s,W['D']),1),T=round(score(s,W['T']),1),R=round(score(s,W['R']),1),
        price=p[1]/10000 if p else None,n=p[2] if p else 0,ts=p[0] if p else None,s=dict(s)))
json.dump(out,open('cand.json','w'))
print(len(out))
