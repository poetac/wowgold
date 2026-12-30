"""Trinkets scored with their use and proc effects, on the healing model (Dec 29, 2026).

python3 trinkets.py            (needs nothing outside the repo; stats are typed from Forever tooltips read Dec 29)

Each trinket goes into an EMPTY slot and the fight is re-solved: % more healing he can put out. One use per fight for
use effects (every cooldown is 5 minutes or more). `lam` is the model's own price of one mana.
"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'notes-2026-12-25-minmax', 'model'))
import heal_model as H

# His logout sheet, Dec 29 06:31 UTC (level 55), trinket stats taken out by the caller: healing 535 is buffed, so gear
# healing is the sum of his item lines: 420 items + 15 (three Mystic Thick kits) + 18 (Devout 3-piece) = 453, less the
# Blessed Prayer Beads' 11 = 442. Intellect 190 before Mental Strength, Spirit 257, mp5 2 (Charstone Dirk; Theka's 6 out).
S55 = dict(level=55, heal=442.0, int=190.0, spirit=257.0, mp5=2.0, crit_extra=0.0, base_mana=997.0,
           base_crit=1.40, int_per_crit=52.4)
T55 = dict(H.TALENTS_55, inner_focus=True, mental_agility=0.03, holy_spec=1.0)
S60 = dict(H.STATS_60, heal=H.STATS_60['heal'] - 30, mp5=H.STATS_60['mp5'] - 6)
SPELLHEAL = 1.10  # Spiritual Healing

def dormant(up): return dict(heal=40 * up)

# name: (always-on stats, mana from one use, free healing from one use)
def trinkets(level, up, casts_in_10s=4, T=300):
    # Serenity: 72 Spirit for 15 s: regen while casting 72/8*0.5*15 = 68 mana, +18 healing for 15 s of the fight
    # Blue Dragon: 3% a cast, 150 Spirit 15 s, one cast every 2.2 s, procs refresh
    cps = 1 / 2.2
    blue = 1 - (1 - 0.03) ** (15 * cps)
    return {
        'Dormant Heart of the Mountain': (dormant(up), 0, 0),
        'Royal Seal, cavernous area': (dict(heal=22, spirit=16), 0, 0),
        'Royal Seal, elsewhere': (dict(heal=22), 0, 0),
        'Serenity Field (125 Reals)': (dict(heal=21 + 18 * 15 / T), 68, 0),
        'Mindtap Talisman': (dict(mp5=6, crit_extra=-60 / 59.5 * 120 / T), 1250, 0),
        'Burst of Knowledge': (dict(mp5=8), 150 * casts_in_10s, 0),
        'Second Wind': (dict(heal=15), 630, 0),
        'Second Wind, mountainous area': (dict(heal=15), 1260, 0),
        "Theka's Last Breath (has it)": (dict(mp5=6), 0, 0),
        'Blessed Prayer Beads (has it)': (dict(heal=11), 0, 648 * SPELLHEAL),
        'Jewel of the Guard Captain, elsewhere': (dict(heal=8), 0, 0),
        'Jewel of the Guard Captain, forest/grassland': (dict(heal=24), 0, 0),
        'Darkspear Voodoo Seal, elsewhere': (dict(mp5=5), 0, 0),
        'Darkspear Voodoo Seal, forest/grassland': (dict(mp5=15), 0, 0),
        'Darkmoon Card: Blue Dragon': (dict(spirit=150 * blue), 0, 0),
    }

def total(stats, tal, sc, T, tr):
    st = dict(stats); add, mana, free = tr
    for k, v in add.items(): st[k] = st.get(k, 0) + v
    r = H.solve(H.derive(dict(st, extra_mana=st.get('extra_mana', 0) + mana), tal), tal, sc, T)
    return r['heal'] + free, r

CASES = {
    '55 2m': (S55, T55, dict(H.SC_DUNGEON, potion=1200.0), 120),
    '55 5m': (S55, T55, dict(H.SC_DUNGEON, potion=1200.0), 300),
    '60 2m': (S60, H.TALENTS_HOLY, dict(H.SC_DUNGEON, potion=1800.0), 120),
    '60 5m': (S60, H.TALENTS_HOLY, dict(H.SC_DUNGEON, potion=1800.0), 300),
    'raid 5m': (S60, H.TALENTS_HOLY, H.SC_RAID, 300),
    'raid 8m': (S60, H.TALENTS_HOLY, H.SC_RAID, 480),
}
def big_ranks(level):
    """Second reading: he heals with his two newest Greater Heal ranks and no filler ranks below them, so mana buys
    less healing than the model's all-downranked mix. The use effects are worth less this way."""
    learned = [r for r in H.SPELLS['Greater Heal']['ranks'] if r[1] <= level]
    H.SPELLS['Greater Heal']['ranks'] = learned[-2:]
    for s in ('Heal', 'Lesser Heal'): H.SPELLS[s]['ranks'] = []
    H.SPELLS['Flash Heal']['ranks'] = [r for r in H.SPELLS['Flash Heal']['ranks'] if r[1] <= level][-2:]

if __name__ == '__main__':
    if 'big' in sys.argv: big_ranks(60); print('(two newest ranks only: pass)')
    if 'big55' in sys.argv: big_ranks(55)
    print('What the model casts with no trinket (share of the fight):')
    for c, (s, t, sc, T) in CASES.items():
        b, r = total(s, t, sc, T, ({}, 0, 0))
        print(f"  {c:8s} {b/T:5.0f}/s {r['limited']:5s} 1 mana = {r['lam']:.2f} healing; {H.fmt_mix(r['mix'], 6)}")
    print('\nMana never runs out (raid): % more healing a second')
    for n, (add, _, _) in trinkets(60, 0.95).items():
        s, t, sc, T = CASES['raid 5m']; b = H.burst_hps(H.derive(s, t), t, sc)
        st = dict(s)
        for k, v in add.items(): st[k] = st.get(k, 0) + v
        print(f'  {n:46s}{100 * (H.burst_hps(H.derive(st, t), t, sc) - b) / b:+6.2f}%')
    for up in (0.95, 0.75, 0.5):
        print(f"\nDormant Heart up {up:.0%} of the fight; % more healing than an empty slot")
        print(f"{'':46s}" + ''.join(f'{c:>9s}' for c in CASES))
        rows = []
        for n in trinkets(60, up):
            if up != 0.95 and 'Dormant' not in n: continue
            v = []
            for c, (s, t, sc, T) in CASES.items():
                b, _ = total(s, t, sc, T, ({}, 0, 0))
                a, _ = total(s, t, sc, T, trinkets(s['level'], up, T=T)[n])
                v.append(100 * (a - b) / b)
            rows.append((v[3], n, v))
        for _, n, v in sorted(rows, reverse=True):
            print(f'{n:46s}' + ''.join(f'{x:+8.2f}%' for x in v))
