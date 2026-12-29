"""Trinket pairs against Serenity Field + Royal Seal at 60, and against his worn pair at 55 (Dec 29, 2026).
Run: python pairs.py"""
import trinkets as trink
from trinkets import hm,tal,sc0,rows
orig=trink.orig
# each trinket: (stat adds, use mana) at fight length T
def tr(n,T):
    st,m=rows[n](T); return {k:st.get(k,0)-trink.base.get(k,0) for k in st if st.get(k,0)!=trink.base.get(k,0)},m
def total(base,names,T,sc=sc0,level_tal=tal):
    s=dict(base); mana=0
    for n in names:
        a,m=tr(n,T); mana+=m
        for k,v in a.items(): s[k]=s.get(k,0)+v
    hm.extra_mana=lambda d,c,t: orig(d,c,t)+mana
    h=hm.solve(hm.derive(s,level_tal),level_tal,sc,T)['heal']; hm.extra_mana=orig
    d=hm.derive(s,level_tal); hb=hm.burst_hps(d,level_tal,sc)*T
    return h,hb
short={'Mindtap':'Mindtap Talisman (6 mp5; 1,250 mana, -60 Int 2 min)','SecondWind':'Second Wind (15 heal; 630 mana)','Burst':'Burst of Knowledge (8 mp5; -150 a cast for 10 s, 5 casts)','Burst3':'Burst, 3 casts','Serenity':'Serenity Field (21 heal; +72 Spi 15 s)','Seal':'Royal Seal (22 heal)','SealCave':'Royal Seal in caves (+16 Spi)','Theka':"Theka's Last Breath (6 mp5)",'Beads':'Blessed Prayer Beads (11 heal)'}
pairs=[('Serenity','Seal'),('Serenity','SealCave'),('Beads','Theka'),('Burst','Beads'),('SecondWind','Beads'),('SecondWind','Burst'),('SecondWind','Burst3'),('SecondWind','Serenity'),('SecondWind','Seal'),('SecondWind','SealCave'),('Mindtap','Seal'),('Mindtap','Serenity'),('Mindtap','SealCave'),('Mindtap','Burst'),('Mindtap','SecondWind')]
bases={'assumed raid block':dict(hm.STATS_60),
 # most-worn raider set (wowforeverprogress, Dec 29) less its two trinkets (43 heal) + buffs: DS 40 Spi, AI 31 Int, kit 40+44+20 heal, 30 mp5, 2% crit, base attributes about 100 Int/120 Spi ASSUMED
 'most-worn set':dict(hm.STATS_60,heal=431-43+104,int=142+31+100,spirit=165+40+120,mp5=4+30,crit_extra=2)}
if __name__=='__main__':
  for bn,b in bases.items():
    print('\n##',bn,b)
    for p in pairs:
        r=[]
        for T in (120,180,300,480):
            h,_=total(b,[short[x] for x in p],T)
            h0,_=total(b,[short[x] for x in ('Serenity','Seal')],T); r.append('%+5.1f%%'%(100*(h/h0-1)))
        hb=total(b,[short[x] for x in p],300)[1]; hb0=total(b,[short[x] for x in ('Serenity','Seal')],300)[1]
        print('%-24s'%'+'.join(p),*r,' mana never matters %+5.1f%%'%(100*(hb/hb0-1)))
  # his own sheet at 55 (the Dec 28 set without its trinkets, model/w.py), one mana potion, Prayer of Mending in use
  T54=dict(hm.TALENTS_55,inner_focus=True,mental_agility=0.0,holy_spec=1.0)
  S55=dict(level=55,heal=436.0,int=210.0,spirit=259.0,mp5=2.0,crit_extra=0.0,base_mana=997.0,base_crit=1.40,int_per_crit=52.4)
  sc=dict(hm.SC_DUNGEON,potion=1200.0)
  print("\n## at 55 on his own gear, against Blessed Prayer Beads + Theka's; fights of 60, 120, 180, 300 s")
  for p in (('Beads','Serenity'),('Burst','Beads'),('SecondWind','Beads'),('SecondWind','Burst'),('SecondWind','Burst3')):
    r=[total(S55,[short[x] for x in p],T,sc,T54)[0]/total(S55,[short[x] for x in ('Beads','Theka')],T,sc,T54)[0]-1 for T in (60,120,180,300)]
    print('%-24s'%'+'.join(p),*('%+5.1f%%'%(100*x) for x in r))
