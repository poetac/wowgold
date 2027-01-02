"""Percent bonuses the item database keeps as pseudo stats (14 rating = 1% crit, 10 = 1% hit in Forever), as ratings for a setup."""
CASTER=('mage','warlock','priest','druid_balance','druid_resto','shaman_ele','shaman_resto','paladin_holy')
def kind(spec):
    if spec.startswith('hunter_ranged'): return 'ranged'
    return 'spell' if spec.startswith(CASTER) else 'melee'
IDX={'melee':{14:('CritRating',14),12:('HitRating',10)},'spell':{15:('CritRating',14),13:('HitRating',10)},'ranged':{25:('CritRating',14),24:('HitRating',10)}}
def extra(pseudo,spec):
    o={}
    for k,(stat,per) in IDX[kind(spec)].items():
        if pseudo and len(pseudo)>k and pseudo[k]: o[stat]=o.get(stat,0)+pseudo[k]*per
    return o
