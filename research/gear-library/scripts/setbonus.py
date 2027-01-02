"""Set bonuses read as stats (Forever ratings: 14 crit = 1%, 10 hit = 1%, 10 haste = 1%, 10 expertise = 1%).
Bonuses that are not plain stats (procs, cooldowns, class spells) are listed but not counted."""
import re,json
CASTER=('mage','warlock','priest','druid_balance','druid_resto','shaman_ele','shaman_resto','paladin_holy')
def stats(text,spec):
    caster=spec.startswith(CASTER); t=text; o={}
    def add(k,v): o[k]=o.get(k,0)+v
    m=re.fullmatch(r'\+(\d+) (Stamina|Agility|Strength|Intellect|Spirit|Armor)\.',t)
    if m: add(m[2],int(m[1])); return o
    m=re.fullmatch(r'Increases Spirit by (\d+)\.',t) or re.fullmatch(r'\+(\d+) Spirit\.',t)
    if m: add('Spirit',int(m[1])); return o
    m=re.fullmatch(r'\+(\d+) Attack Power\.',t)
    if m: add('AttackPower',int(m[1])); add('RangedAttackPower',int(m[1])); return o
    m=re.fullmatch(r'Increases damage and healing done by magical spells and effects by up to (\d+)\.',t)
    if m: add('SpellDamage',int(m[1])); add('HealingPower',int(m[1])); return o
    m=re.fullmatch(r'Increases healing done by up to (\d+) and damage done by up to (\d+) for all magical spells and effects\.',t)
    if m: add('HealingPower',int(m[1])); add('SpellDamage',int(m[2])); return o
    m=re.fullmatch(r'Restores (\d+) mana per 5 sec\.',t)
    if m: add('MP5',int(m[1])); return o
    m=re.fullmatch(r'Restores (\d+) health per 5 sec\.',t)
    if m: add('HP5',int(m[1])); return o
    m=re.fullmatch(r'Improves your chance to hit by (\d+)%\.',t)
    if m:
        if not caster: add('HitRating',10*int(m[1]))
        return o
    m=re.fullmatch(r'Improves your chance to get a critical strike with melee attacks by (\d+)%\.',t)
    if m:
        if not caster and not spec.startswith('hunter_ranged'): add('CritRating',14*int(m[1]))
        return o
    m=re.fullmatch(r'Improves your chance to get a critical strike by (\d+)%\.',t)
    if m:
        if not caster: add('CritRating',14*int(m[1]))
        return o
    m=re.fullmatch(r'Improves your chance to get a critical strike with spells by (\d+)%\.',t)
    if m:
        if caster: add('CritRating',14*int(m[1]))
        return o
    m=re.fullmatch(r'Increases your attack speed and casting speed by (\d+)%\.',t)
    if m: add('HasteRating',10*int(m[1])); return o
    m=re.fullmatch(r'Reduces the chance for your (?:melee )?attacks to be [Dd]odged or [Pp]arried by (\d+)%\.',t)
    if m:
        if not caster: add('ExpertiseRating',10*int(m[1]))
        return o
    m=re.fullmatch(r'Increase[sd] Defense (?:by |\+)(\d+)\.',t)
    if m: add('DefenseRating',int(m[1])); return o
    m=re.fullmatch(r'\+(\d+) All Resistances\.',t)
    if m: return o   # resistances are not weighed
    return None
