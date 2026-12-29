import sys
import os; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'notes-2026-12-25-minmax', 'model'))
import heal_model as H
# his Holy group now (Dec 28 sync): Disc 14 (Meditation 3, Mental Strength 5, Twin Disciplines 5, Inner Focus),
# Holy 33 (Divine Fury 5, Holy Spec 1, Improved Healing 3, Improved Renew 3, Litany 2, Mending, SG 5, SH 3, Holy Binding)
T54 = dict(H.TALENTS_55, inner_focus=True, mental_agility=0.0, holy_spec=1.0)
# gear now: heal 348 items + 31 cloak + 42 boots (suffix) + 15 kits + 18 Devout 3-piece = 454 ; Int 85 gear ; Spi 114 gear
# sheet (buffed?) Int 231, Spi 259. base mana at 54 ~ 978 (estimate line)
S54 = dict(level=54, heal=454.0, int=210.0, spirit=259.0, mp5=8.0, crit_extra=0.0, base_mana=978.0,
           base_crit=1.40, int_per_crit=52.4)
S60 = H.STATS_60
def table(stats, tal, sc, Ts, label):
    print(f"\n## {label}")
    print(f"{'T s':>5} {'limit':>5} {'heal':>7} {'hps':>5}  Spi   Int   mp5  crit%")
    for T in Ts:
        r = H.solve(H.derive(stats, tal), tal, sc, T)
        w,_ = H.weights(stats, tal, sc, T)
        print(f"{T:5d} {r['limited']:>5} {r['heal']:7.0f} {r['heal']/T:5.0f}  {w['spirit']:.2f}  {w['int']:.2f}  {w['mp5']:.2f}  {w['crit_extra']:.1f}")
    wb,h = H.weights(stats, tal, sc, 0, fn=lambda st: H.burst_hps(H.derive(st, tal), tal, sc))
    print(f"burst (mana never binds): {h:.0f} hps  Spi {wb['spirit']:.2f} Int {wb['int']:.2f} mp5 {wb['mp5']:.2f} crit {wb['crit_extra']:.1f}")
d=H.derive(S54,T54); print('54 derived', {k:round(v,2) for k,v in d.items()})
trash = dict(H.SC_DUNGEON, potion=0.0)
boss = dict(H.SC_DUNGEON, potion=1200.0)
table(S54,T54,trash,(20,30,45,60,90,120,180,300),"54 dungeon, full mana at pull, no potion")
table(S54,T54,boss,(60,90,120,180,300),"54 dungeon boss, one Superior Mana Potion")
table(S60,H.TALENTS_HOLY,dict(H.SC_DUNGEON,potion=0.0),(30,60,90,120),"60 dungeon trash")
table(S60,H.TALENTS_HOLY,H.SC_RAID,(60,120,180,300,480),"60 raid boss")
