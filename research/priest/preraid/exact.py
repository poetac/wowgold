import sys
import os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from w import *
import io,contextlib
cases={
 'Duskwoven Branch of Magic for Tankard': dict(heal=+15, spirit=-16, int=-5),
 'Councillor\'s Pants of Healing+kit for EW Leggings+kit': dict(heal=+55-37, spirit=-16),
 'Mystical Headwrap of Healing for Bad Hat': dict(heal=+55-37, spirit=-17, int=-17),
 'Two Obsidian Band of the Elder for Crimson+Bloodmaster': dict(heal=(5+5)-(18+9), spirit=+12, int=+20-6),
 'Obsidian Band of the Elder for Band of Crimson Light': dict(heal=5-18, spirit=+6, int=+10),
 'Queldorai Rod for Dirk+Tankard': dict(heal=124-116, spirit=8-16, int=18-11-5, mp5=+6),
 'Lorespinner for Dirk': dict(heal=124-116, spirit=5, int=6-11, mp5=+1),
}
def run(stats,tal,sc,T,delta):
    b=H.solve(H.derive(stats,tal),tal,sc,T)['heal']
    s=dict(stats); [s.__setitem__(k,s[k]+v) for k,v in delta.items()]
    a=H.solve(H.derive(s,tal),tal,sc,T)['heal']
    return 100*(a-b)/b
def burst(stats,tal,sc,delta):
    b=H.burst_hps(H.derive(stats,tal),tal,sc)
    s=dict(stats); [s.__setitem__(k,s[k]+v) for k,v in delta.items()]
    return 100*(H.burst_hps(H.derive(s,tal),tal,sc)-b)/b
print(f"{'swap':58s} {'45s pull':>9} {'2m boss':>8} {'5m boss':>8} {'burst':>6}  (% more healing he can put out)")
for k,d in cases.items():
    print(f"{k:58s} {run(S54,T54,trash,45,d):+8.2f}% {run(S54,T54,boss,120,d):+7.2f}% {run(S54,T54,boss,300,d):+7.2f}% {burst(S54,T54,trash,d):+5.2f}%")
more={
 'Embrace of the Wind Serpent for EW Vest (kit kept)': dict(heal=33-40, spirit=30-17, int=10),
 'Hands of the Exalted Herald for Devout Gloves (kit kept)': dict(heal=31-15, spirit=12-17, int=13-10),
 'Senior Designer\'s Pantaloons for EW Leggings (kit kept)': dict(heal=0, spirit=2, int=7),
 'Whipvine Cord for Devout Belt': dict(heal=29-11, spirit=-9, int=9-20, mp5=6),
 'Mantle of Lost Hope for EW Mantle': dict(heal=0, spirit=-12, int=11, mp5=4),
 'Celestial Kilt of the Prophet for EW Leggings+kit': dict(heal=18-37-5, spirit=11-16, int=19),
}
for k,d in more.items():
    print(f"{k:58s} {run(S54,T54,trash,45,d):+8.2f}% {run(S54,T54,boss,120,d):+7.2f}% {run(S54,T54,boss,300,d):+7.2f}% {burst(S54,T54,trash,d):+5.2f}%")
last={'Obsidian Band of the Elder for Bloodmaster\'s Ring': dict(heal=-4, spirit=6, int=4),
      'Mystical Orb of the Prophet for Tankard': dict(heal=10-0, spirit=6-16, int=10-5)}
for k,d in last.items():
    print(f"{k:58s} {run(S54,T54,trash,45,d):+8.2f}% {run(S54,T54,boss,120,d):+7.2f}% {run(S54,T54,boss,300,d):+7.2f}% {burst(S54,T54,trash,d):+5.2f}%")
