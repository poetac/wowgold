"""Healing trinkets with their use effects, one by one, on the 5-minute-boss model (Dec 29, 2026).
Effects from the Forever tooltips read that day. Run: python trinkets.py"""
import book_ranks

hm=book_ranks.hm
for s,n in (('Greater Heal',5),('Renew',10),('Prayer of Healing',5)):
    hm.SPELLS[s]['ranks']=[r for r in hm.SPELLS[s]['ranks'] if r[0]<n]
sc0=dict(hm.SC_RAID,inner_focus_mana=655); tal=hm.TALENTS_HOLY
base=dict(hm.STATS_60)  # assumed pre-raid block, trinkets NOT removed: every row adds one trinket to it
orig=hm.extra_mana
def run(st,T,mana):
    hm.extra_mana=lambda d,sc,t: orig(d,sc,t)+mana
    h=hm.solve(hm.derive(st,tal),tal,sc0,T)['heal']; hm.extra_mana=orig; return h
def pts(fn,T):
    b=run(base,T,0); per=(run(dict(base,heal=base['heal']+20),T,0)-b)/20
    st,m=fn(T); return (run(st,T,m)-b)/per, 100*(run(st,T,m)/b-1)
def add(**k):
    s=dict(base)
    for a,v in k.items(): s[a]=s.get(a,0)+v
    return s
uses=lambda T,cd: 1+int((T-20)//cd)
rows={
 'Mindtap Talisman (6 mp5; 1,250 mana, -60 Int 2 min)': lambda T:(add(mp5=6,int=0,crit_extra=-60/59.5*min(1,120/T)),1250*uses(T,420)),
 'Burst of Knowledge (8 mp5; -150 a cast for 10 s, 5 casts)': lambda T:(add(mp5=8),750*uses(T,360)),
 'Burst, 3 casts': lambda T:(add(mp5=8),450*uses(T,360)),
 'Second Wind (15 heal; 630 mana)': lambda T:(add(heal=15),630*uses(T,900)),
 'Second Wind, mountains (1,260)': lambda T:(add(heal=15),1260*uses(T,900)),
 'Serenity Field (21 heal; +72 Spi 15 s)': lambda T:(add(heal=21,spirit=72*1.0*15*uses(T,360)/T),0),
 'Royal Seal (22 heal)': lambda T:(add(heal=22),0),
 'Royal Seal in caves (+16 Spi)': lambda T:(add(heal=22,spirit=16),0),
 'Blue Dragon (150 Spi, 20% up)': lambda T:(add(spirit=30),0),
 'Blue Dragon (35% up)': lambda T:(add(spirit=52),0),
 "Theka's Last Breath (6 mp5)": lambda T:(add(mp5=6),0),
 'Blessed Prayer Beads (11 heal)': lambda T:(add(heal=11),0)}
if __name__=='__main__':
    print('%-60s'%'trinket',*(f'{T}s pts  %  ' for T in (120,180,300,480)))
    for n,f in rows.items(): print('%-60s'%n,*('%6.1f %4.1f%%'%pts(f,T) for T in (120,180,300,480)))
