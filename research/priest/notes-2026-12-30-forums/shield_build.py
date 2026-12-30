"""Shield build (18/33/0: Soul Warding + Prayer of Mending) against the planned 16/35/0. Dec 30, 2026.

Runs the Dec 25 healing model (notes-2026-12-25-minmax/model/heal_model.py) through preraid/trinkets.py's level 55 stats.
Assumes 85-90% of absorbs are useful, so the gain counts only shields on people about to take damage.
    python3 research/priest/notes-2026-12-30-forums/shield_build.py
"""
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "preraid"))
import trinkets as t  # noqa: E402

H = t.H
for spell, rank in (("Greater Heal", 5), ("Renew", 10), ("Prayer of Healing", 5)):  # Ahn'Qiraj books, not learnable yet
    H.SPELLS[spell]["ranks"] = [r for r in H.SPELLS[spell]["ranks"] if r[0] != rank]


def per_second(stats, talents, scenario, seconds, targets, litany=0.10):
    old, H.RULES["litany_refund"] = H.RULES["litany_refund"], litany
    try:
        return H.solve(H.derive(stats, talents), talents, dict(scenario, shield_targets=targets), seconds)["heal"] / seconds
    finally:
        H.RULES["litany_refund"] = old


SHIELD = dict(mental_agility=0.0, imp_shield=0.20, soul_warding=True, holy_spec=5.0)
S56 = dict(t.S55, level=56, base_mana=1017.0)
S58 = dict(t.S55, level=58, base_mana=1056.0)
DUNGEON = dict(H.SC_DUNGEON, potion=1200.0)

rows = [
    # name, stats, scenario, planned talents, planned litany, shield-build talents, shield-build litany
    ("56 dungeon, 18/31 vs plan", S56, DUNGEON, dict(t.T55, mental_agility=0.03), 0.10, dict(t.T55, **SHIELD), 0.05),
    ("58 dungeon, 18/33 vs plan", S58, DUNGEON, dict(t.T55, mental_agility=0.07, holy_spec=2.0), 0.10,
     dict(t.T55, **SHIELD), 0.10),
    ("60 raid, 18/33 vs 16/35", H.STATS_60, H.SC_RAID, dict(H.TALENTS_HOLY), 0.10, dict(H.TALENTS_HOLY, **SHIELD), 0.10),
]
for name, stats, scenario, plan, plan_l, new, new_l in rows:
    for seconds in (120, 300):
        out = []
        for n in (1, 2, 3, 6):
            a = per_second(stats, plan, scenario, seconds, n, plan_l)
            b = per_second(stats, new, scenario, seconds, n, new_l)
            out.append(f"{n} shielded {100 * (b / a - 1):+.1f}%")
        print(f"{name:27s} {seconds // 60} min: " + ", ".join(out))
