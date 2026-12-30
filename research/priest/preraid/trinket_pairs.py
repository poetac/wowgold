"""Trinket pairs on his level 55 sheet and at 60 (Dec 29, 2026): python3 trinket_pairs.py

% more healing than the pair he wears now (Blessed Prayer Beads + Theka's Last Breath). Same rules as trinkets.py: one
use of each per fight. Burst of Knowledge is shown with 3, 4 and 5 casts inside its 10 seconds. `pot` = with one mana
potion (as in trinkets.py) or none.
"""
import trinkets as t

WORN = ('Blessed Prayer Beads (has it)', "Theka's Last Breath (has it)")
M, B, W = 'Mindtap Talisman', 'Burst of Knowledge', 'Second Wind'
PAIRS = [(M, B), (M, W), (W, B), (B, WORN[0]), (W, WORN[0]), (M, 'Dormant Heart of the Mountain'),
         (B, 'Dormant Heart of the Mountain'), (M, 'Royal Seal, cavernous area')]
SHEETS = {'55': (t.S55, t.T55, dict(t.H.SC_DUNGEON, potion=1200.0)),
          '55 no pot': (t.S55, t.T55, dict(t.H.SC_DUNGEON, potion=0.0)),
          '60 raid': (t.S60, t.H.TALENTS_HOLY, t.H.SC_RAID)}


def pair_total(sheet, names, T, casts):
    stats, tal, sc = SHEETS[sheet]
    table = t.trinkets(stats['level'], 0.95, casts_in_10s=casts, T=T)
    add, mana, free = {}, 0, 0
    for n in names:
        a, m, f = table[n]
        for k, v in a.items(): add[k] = add.get(k, 0) + v
        mana += m; free += f
    return t.total(stats, tal, sc, T, (add, mana, free))[0]


if __name__ == "__main__":
    for sheet in SHEETS:
        print(f"\n{sheet:58s}" + ''.join(f'{x:>9s}' for x in ('2 min', '3 min', '5 min', '8 min')))
        for p in PAIRS:
            for casts in ((3, 4, 5) if B in p else (4,)):
                v = [100 * (pair_total(sheet, p, T, casts) / pair_total(sheet, WORN, T, 4) - 1) for T in (120, 180, 300, 480)]
                tag = f' ({casts} casts)' if B in p else ''
                print(f"{' + '.join(p) + tag:58s}" + ''.join(f'{x:+8.1f}%' for x in v))
