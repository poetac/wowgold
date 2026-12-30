from lib import *
SL={1:'Head',2:'Neck',3:'Shoulder',4:'Back',5:'Chest',6:'Wrist',7:'Hands',8:'Waist',9:'Legs',10:'Feet',11:'Finger',12:'Trinket'}
def slot(i):
    t=i.get('type')
    if t in SL:
        if t in (1,3,5,6,7,8,9,10) and i.get('armorType')!=1: return None
        return SL[t]
    if t==13:
        wt,ht=i.get('weaponType'),i.get('handType')
        if ht==4 and wt==8: return 'Staff'
        if ht in (1,2) and wt in (2,4): return 'MainHand'
        if ht==3 and wt==5: return 'OffHand'
    if t==14 and i.get('rangedWeaponType')==5: return 'Wand'
W=dict(dmg=1,sh=1,Int=.26,pen=2.49,hit=1.2,crit=.99,mp5=.01,Sta=.1)
HW=dict(Spi=1.06,Int=.63,mp5=2.0,critp=4.2)
def sh(s): return sum(W.get(k,0)*v for k,v in s.items())
def ho(s): return s.get('heal',0)+HW['Spi']*s.get('Spi',0)+HW['Int']*s.get('Int',0)+HW['mp5']*s.get('mp5',0)+HW['critp']*s.get('crit',0)/14
import collections,sys
best=collections.defaultdict(list)
for i in db['items']:
    if i.get('phase',1)!=1: continue
    rl=i.get('reqLvl') or 0
    if rl>60: continue
    cr=i.get('classAllowlist')
    if cr and 5 not in cr and 'ClassPriest' not in str(cr): continue
    sl=slot(i)
    if not sl: continue
    s,il=stats(i)
    if not s: continue
    so,raid=src(i)
    if raid or 'pvp' in so and not sys.argv[1:]: continue
    best[sl].append((sh(s),ho(s),s.get('Sta',0),i['id'],i['name'],rl,i['quality'],i.get('bindType'),so[:70],s))
for sl in ['Head','Neck','Shoulder','Back','Chest','Wrist','Hands','Waist','Legs','Feet','Finger','Trinket','MainHand','OffHand','Staff','Wand']:
    print('##',sl)
    for r in sorted(best[sl],reverse=True)[:7]:
        print(f"  S{r[0]:6.1f} H{r[1]:6.1f} Sta{r[2]:3d} {r[3]} {r[4][:32]:32s} r{r[5]} b{r[7]} {r[8]} {r[9]}")
