"""Compare the library with EG Link's tooltip scan: weapons (and a few items of each stat) as players' own game clients
showed them on the live servers. Prints every difference. Usage: verify_live.py <items.json.gz> [report.json]"""
import sys,json,gzip
I=json.load(gzip.open(sys.argv[1]))['items']
KEY={'ITEM_MOD_STAMINA_SHORT':'Stamina','ITEM_MOD_AGILITY_SHORT':'Agility','ITEM_MOD_STRENGTH_SHORT':'Strength','ITEM_MOD_INTELLECT_SHORT':'Intellect',
 'ITEM_MOD_SPIRIT_SHORT':'Spirit','ITEM_MOD_SPELL_HEALING_DONE_SHORT':'HealingPower','ITEM_MOD_SPELL_DAMAGE_DONE_SHORT':'SpellDamage',
 'ITEM_MOD_ATTACK_POWER_SHORT':'AttackPower','ITEM_MOD_RANGED_ATTACK_POWER_SHORT':'RangedAttackPower','ITEM_MOD_MANA_REGENERATION_SHORT':'MP5',
 'ITEM_MOD_HEALTH_REGEN_SHORT':'HP5','ITEM_MOD_CRIT_RATING_SHORT':'CritRating','ITEM_MOD_HIT_RATING_SHORT':'HitRating','ITEM_MOD_HASTE_RATING_SHORT':'HasteRating',
 'ITEM_MOD_EXPERTISE_RATING_SHORT':'ExpertiseRating','ITEM_MOD_DEFENSE_SKILL_RATING_SHORT':'DefenseRating','ITEM_MOD_DODGE_RATING_SHORT':'DodgeRating',
 'ITEM_MOD_PARRY_RATING_SHORT':'ParryRating','ITEM_MOD_BLOCK_RATING_SHORT':'BlockRating','ITEM_MOD_BLOCK_VALUE_SHORT':'BlockValue',
 'ITEM_MOD_SPELL_PENETRATION_SHORT':'SpellPiercing','RESISTANCE0_NAME':'Armor','RESISTANCE2_NAME':'FireResistance','RESISTANCE3_NAME':'NatureResistance',
 'RESISTANCE4_NAME':'FrostResistance','RESISTANCE5_NAME':'ShadowResistance','RESISTANCE6_NAME':'ArcaneResistance','ITEM_MOD_FERAL_ATTACK_POWER_SHORT':'FeralAttackPower',
 'ITEM_MOD_ARCANE_DAMAGE_DONE_SHORT':'ArcaneDamage','ITEM_MOD_FIRE_DAMAGE_DONE_SHORT':'FireDamage','ITEM_MOD_FROST_DAMAGE_DONE_SHORT':'FrostDamage',
 'ITEM_MOD_HOLY_DAMAGE_DONE_SHORT':'HolyDamage','ITEM_MOD_NATURE_DAMAGE_DONE_SHORT':'NatureDamage','ITEM_MOD_SHADOW_DAMAGE_DONE_SHORT':'ShadowDamage',
 'ITEM_MOD_ARCANE_RESISTANCE_SHORT':'ArcaneResistance','ITEM_MOD_FIRE_RESISTANCE_SHORT':'FireResistance','ITEM_MOD_FROST_RESISTANCE_SHORT':'FrostResistance',
 'ITEM_MOD_NATURE_RESISTANCE_SHORT':'NatureResistance','ITEM_MOD_SHADOW_RESISTANCE_SHORT':'ShadowResistance'}
n=0; diff=[]; unknown=set()
for r in I:
    t=r.get('live_tooltip')
    if not t: continue
    n+=1; d=[]
    for k,v in (t.get('stats') or {}).items():
        if k=='ITEM_MOD_DAMAGE_PER_SECOND_SHORT':
            if r.get('dps') and abs(r['dps']-v)>0.6: d.append(f"dps {r['dps']} vs live {v}")
            continue
        s=KEY.get(k)
        if not s: unknown.add(k); continue
        mine=r['stats'].get(s,0)
        if s=='Armor' and r.get('slot')=='Weapon': continue
        if mine!=v and not (s=='BlockValue'): d.append(f'{s} {mine} vs live {v}')
    if t.get('ilvl') and r.get('ilvl') and t['ilvl']!=r['ilvl']: d.append(f"item level {r['ilvl']} vs live {t['ilvl']}")
    if d: diff.append(dict(id=r['id'],name=r['name'],issues=d,build=t.get('build')))
print(n,'items with a live reading;',len(diff),'differ')
for x in diff[:60]: print(x)
print('keys not mapped:',sorted(unknown))
if len(sys.argv)>2: json.dump(dict(checked=n,differ=diff),open(sys.argv[2],'w'),indent=1)
