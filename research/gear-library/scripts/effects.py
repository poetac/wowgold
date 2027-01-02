"""What an item effect or a set bonus is worth in a boss fight (Jan 2, 2027). Shared by rank_all.py and the library export.

classify(text, spec, role, on=None, cd_s=None) -> (kind, detail)
  kind 'stat'  : plain stats; detail = {stat: amount} (Forever ratings: 14 crit, 10 hit, 10 haste, 10 expertise, 5 block = 1%)
       'util'  : does nothing for this build in a boss fight (crowd control on you, movement, professions, stealth, PvP spells,
                 procs this role never triggers: a healer's melee procs, a damage dealer's "when struck"); worth 0, and that is the score
       'vs'    : only against one creature type (depends on the boss)
       'biome' : only in some zone types (raid dependent; library/gear/items.json.gz carries the zone stats)
       'resist': resistances (not weighed; matter on some bosses)
       'est'   : estimated from a formula; detail = {'mana': per fight} | {'heal': per fight} | {'absorb': per fight}
       'open'  : has a boss-fight value this library does not score
FIGHT_S, CAST_S: the fight length and the cast time the estimates assume (the 5 minute raid scene of the healing model; one cast
every 2 seconds). Estimates are labelled in the output."""
import re
FIGHT_S=300.; CAST_S=2.0
CASTER=('mage','warlock','priest','druid_balance','druid_resto','shaman_ele','shaman_resto','paladin_holy')
NUM=r'(\d+(?:\.\d+)?)'
def _n(x): v=float(x); return int(v) if v==int(v) else v
def stats(text,spec):
    """Plain stat text -> {stat: amount}, or None when the text is not plain stats. {} means it is stats this build does not use."""
    caster=spec.startswith(CASTER); t=text.strip(); o={}
    def add(k,v): o[k]=o.get(k,0)+v
    m=re.fullmatch(r'\+(\d+) (Stamina|Agility|Strength|Intellect|Spirit|Armor)\.',t)
    if m: add(m[2],int(m[1])); return o
    m=re.fullmatch(r'Increases (Stamina|Agility|Strength|Intellect|Spirit) by (\d+)\.',t) or None
    if m: add(m[1],int(m[2])); return o
    m=re.fullmatch(r'\+(\d+) Spirit\.',t)
    if m: add('Spirit',int(m[1])); return o
    m=re.fullmatch(r'\+(\d+) Attack Power\.',t) or re.fullmatch(r'Increases Attack Power by (\d+)\.',t)
    if m: add('AttackPower',int(m[1])); add('RangedAttackPower',int(m[1])); return o
    m=re.fullmatch(r'Increases Attack Power by (\d+) for both you and your pet\.',t)
    if m: add('AttackPower',int(m[1])); add('RangedAttackPower',int(m[1])); return o
    m=re.fullmatch(r'Increases damage and healing done by magical spells and effects by up to (\d+)\.',t)
    if m: add('SpellDamage',int(m[1])); add('HealingPower',int(m[1])); return o
    m=re.fullmatch(r'Increases healing done by up to (\d+) and damage done by up to (\d+) for all magical spells and effects\.',t)
    if m: add('HealingPower',int(m[1])); add('SpellDamage',int(m[2])); return o
    m=re.fullmatch(r'Increases healing done by spells and effects by up to (\d+)(?: and damage done by spells and effects by up to (\d+))?\.',t)
    if m:
        add('HealingPower',int(m[1]))
        if m[2]: add('SpellDamage',int(m[2]))
        return o
    m=re.fullmatch(r'Restores (\d+) mana per 5 sec\.',t,re.I)
    if m: add('MP5',int(m[1])); return o
    m=re.fullmatch(r'Restores (\d+) health per 5 sec\.',t,re.I)
    if m: add('HP5',int(m[1])); return o
    m=re.fullmatch(r'Improves your chance to hit by %s%%\.'%NUM,t)
    if m:
        if not caster: add('HitRating',_n(10*float(m[1])))
        return o
    m=re.fullmatch(r'Improves your chance to hit with spells by %s%%\.'%NUM,t)
    if m:
        if caster: add('HitRating',_n(10*float(m[1])))
        return o
    m=re.fullmatch(r'Improves your chance to get a critical strike with melee attacks by %s%%\.'%NUM,t)
    if m:
        if not caster and not spec.startswith('hunter_ranged'): add('CritRating',_n(14*float(m[1])))
        return o
    m=re.fullmatch(r'Improves your chance to get a critical strike by %s%%\.'%NUM,t)
    if m:
        if not caster: add('CritRating',_n(14*float(m[1])))
        return o
    m=re.fullmatch(r'Improves your chance to get a critical strike with spells by %s%%\.'%NUM,t,re.I)
    if m:
        if caster: add('CritRating',_n(14*float(m[1])))
        return o
    m=re.fullmatch(r'Increases your attack speed and casting speed by (\d+)%\.',t)
    if m: add('HasteRating',10*int(m[1])); return o
    m=re.fullmatch(r'Reduces the chance for your (?:melee )?attacks to be [Dd]odged or [Pp]arried by %s%%\.'%NUM,t)
    if m:
        if not caster: add('ExpertiseRating',_n(10*float(m[1])))
        return o
    m=re.fullmatch(r'Increases your chance to block attacks with a shield by %s%%\.'%NUM,t)
    if m: add('BlockRating',_n(5*float(m[1]))); return o
    m=re.fullmatch(r'Increase[sd] Defense (?:by |\+)(\d+)\.',t)
    if m: add('DefenseRating',int(m[1])); return o
    return None

UTIL=[r'hit chance of .*against you', r'duration of (all )?.*(effects|impairing).* (on|to) you', r'[Mm]ovement speed|[Rr]un speed|running and swimming|speed while mounted|Ghost Wolf|Sprint',
      r'Underwater|falling|falls', r'Disenchant|Cooking|crafting time|Smelt|Lockpicking|Pick Pocket|Fishing', r'stealth (detection )?level|Unable to be tracked',
      r'revive|Rebirth|Hibernate|Banish|Turn Undead|Mind Control|Shackle|Psychic Scream|Fear Ward|Blink\b|Gouge|Intercept|Kidney Shot|Hammer of Justice|Concussive Shot|Counterspell',
      r'Intimidating Shout|Challenging (Shout|Roar)|Taunt|Earthbind|Nature\'s Grasp|Trap abilities|Blessing of Protection|Lay on Hands|Fade\b|Evasion|Blind\b|Barkskin|Last Stand|Forbearance',
      r'Battle Ring|full inventory|[Kk]ill(ing)? (a|an) |when you kill|^Dying|Falling below|below 2[05]% health|at or below 2[05]% health|health drops below',
      r'range of|radius of|Arcane Intellect|Faerie Fire|Frost Shock|duration of all Blessings|Judgements by|Seal spells|Serpent Sting|Flamestrike|Blizzard spell',
      r'Immune to Disarm|melee attack range|remove a (Disarm|Snare|Root)|[Ss]tuns? (target|the target)|Horrif|Transform|Disarm|Silenc|flee in terror|freezing the attacker|Immobilizes',
      r'evil aura|Summon Scarlet Cannon|Commune|threat level|Stunned by|Return to Sender',r'^(DNT|\(DNT\))',r'Increases the damage absorbed by your Mana Shield|Mana Shield',
      r'reduce threat|less threat|generate no threat|Reduces the threat',r'damage taken increased',r'Summon Voidwalker|Conjures|Purify|Cleanse']
HEALER_NOT=r'Flame Shock|Lightning Bolt|Shock spells|Moonfire|Wrath\b|Insect Swarm|\bRip\b|Rake|Claw|Maul|Swipe|shapeshifting|Starfire|Judgement|Seal|Holy Strike|Stormstrike'
VS=r'against (Humanoids|Undead|Demons|Beasts|Dragonkin|Elementals|undead|Mechanical|Giants)|when fighting|to Dragonkin|Undead targets|Attacks against|against Demons|casts against'
BIOME=r'in (\w+ )?(\w+ )?(Marsh|Swamp|Forest|Grassland|Snowy|Desert|Wasteland|Haunted|Cavernous|Volcanic|Mountainous|Strongholds|Cities|swamps)|at Night|in Tirisfal|in Elwynn|in Silverpine|The Barrens|Plaguelands'
PROC_MELEE=r'melee|[Oo]n [Hh]it|autoattack|attacks have|[Aa]ttacks with|successful melee|Chance on hit|your attacks|[Dd]ealing damage|ranged (attack|target|critical)|weapon attack|Melee and [Rr]anged'
PROC_STRUCK=r'[Ww]hen struck|[Ww]hen damaged|[Tt]aking damage|when you block|whenever you block|every time you block|on block'
PROC_HARM=r'[Hh]armful spell|damaging spell|[Dd]amage spells|damage spells|Shadow Bolts|[Ll]anding a damaging|spells is resisted|spells are resisted'
def _avg(a,b=None): return (float(a)+float(b or a))/2
def uses(cd_s):
    if not cd_s: return 1
    return int((FIGHT_S-1)//cd_s)+1
def classify(text,spec,role,on=None,cd_s=None):
    t=(text or '').strip()
    if not t: return 'util',None
    st=stats(t,spec)
    if st is not None: return 'stat',st
    if re.search(r'Resistance\.?$|All Resistances',t) and not re.search(r'chance|when',t,re.I): return 'resist',None
    if re.search(VS,t): return 'vs',None
    if re.search(BIOME,t) and not re.search(r'[Cc]hance',t): return 'biome',None
    for p in UTIL:
        if re.search(p,t): return 'util',None
    healer=role=='healer'; tank=role=='tank'; dps=role=='dps'
    if on=='Use' and re.fullmatch(r'Increases (your )?(Spirit|Intellect|Stamina|Strength|Agility|armor|Armor|Attack Power|spell damage|healing)( and \w+)? by (up to )?\d+( and \w+ by \d+)? for \d+ sec\.',t):
        return 'use',None   # an on-use stat buff: rank_all.use_avg counts it for healers and tanks, the simulator for damage builds
    if on=='Chance on hit' and healer: return 'util',None
    if healer and not re.search(r'[Hh]eal|[Mm]ana|Spirit|Intellect|[Ss]pell|[Cc]ast',t): return 'util',None
    if healer and (re.search(PROC_MELEE,t) or re.search(PROC_STRUCK,t) or re.search(PROC_HARM,t)) and not re.search(r'[Hh]ealing spells|spellcast|heals?\b',t): return 'util',None
    if dps and re.search(PROC_STRUCK,t): return 'util',None
    if dps and re.search(r'Absorbs \d+ to \d+ physical damage',t): return 'util',None   # nobody strikes a damage dealer on a boss
    if healer and re.search(HEALER_NOT,t) and not re.search(r'[Hh]eal',t): return 'util',None
    if re.search(r'call forth|Calls forth|Summons? (a|an|the)|[Pp]rotect you|raise a Skeleton|Whelp',t) and role!='dps': return 'util',None
    if re.search(r'threat generated by',t): return ('open' if tank else 'util'),None
    # estimates
    if healer:
        m=re.search(r'Reduces the [Mm]ana cost of all spells by (\d+) for (\d+) sec',t)
        if m and on=='Use': return 'est',{'mana':int(m[1])*int(m[2])/CAST_S*uses(cd_s)}
        m=re.fullmatch(r'Restores (\d+)(?: to (\d+))? mana\.',t,re.I)
        if m and on=='Use': return 'est',{'mana':_avg(m[1],m[2])*uses(cd_s)}
        if re.search(r'remain seated',t): return 'util',None
        m=re.search(r'Heal your target for (\d+) to (\d+)',t)
        if m and on=='Use': return 'est',{'heal':_avg(m[1],m[2])*uses(cd_s)}
        m=re.search(r'healing yourself for (\d+) to (\d+) and your nearest ally for (\d+) to (\d+)',t)
        if m and on=='Use': return 'est',{'heal':(_avg(m[1],m[2])+_avg(m[3],m[4]))*uses(cd_s)}
        m=re.fullmatch(r'Your spellcasts have a (\d+)% chance to energize you for (\d+) mana\.',t)
        if m: return 'est',{'mana':FIGHT_S/CAST_S*int(m[1])/100*int(m[2])}
        m=re.search(r'Heal friendly target for (\d+) to (\d+)',t)
        if m and on=='Use': return 'est',{'heal':_avg(m[1],m[2])*uses(cd_s)}
        m=re.search(r'restoring (\d+) mana over \d+ sec|^Restores (\d+) mana over \d+ sec',t)
        if m and on=='Use':
            d={'mana':int(m[1] or m[2])*uses(cd_s)}
            m2=re.search(r'reducing (Intellect|Spirit) by (\d+) for (\d+) min',t)
            if m2: d['stats']={m2[1]:-int(m2[2])*min(1,int(m2[3])*60*uses(cd_s)/FIGHT_S)}
            return 'est',d
        m=re.fullmatch(r'Increases (?:damage and )?healing done by magical spells and effects by up to (\d+) for (\d+) sec\.',t)
        if m and on=='Use': return 'est',{'stats':{'HealingPower':int(m[1])*min(1,int(m[2])*uses(cd_s)/FIGHT_S)}}
        m=re.search(r'next 5 (?:damage or healing )?spells.*?up to (\d+)(?: healing)? .*?(\d+) sec',t)
        m2=re.search(r'up to (\d+) to (?:their )?healing|up to (\d+) healing|healing done by the next 5 spells by up to (\d+)',t)
        if m2 and on=='Use': return 'est',{'heal':5*int(m2[1] or m2[2] or m2[3])*0.86*uses(cd_s)}
        m=re.fullmatch(r'(\d+)% chance on successful spellcast to increase your Spirit by (\d+) for (\d+) sec\.',t)
        if m: return 'est',{'stats':{'Spirit':int(m[2])*min(1,FIGHT_S/CAST_S*int(m[1])/100*int(m[3])/FIGHT_S)}}
        m=re.fullmatch(r'Increases healing done by magical spells and effects of all party members within 30 yards by up to (\d+)\.',t)
        if m: return 'est',{'stats':{'HealingPower':int(m[1])}}
        m=re.fullmatch(r'Increases damage and healing done by magical spells and effects of all party members within 30 yards by up to (\d+)\.',t)
        if m: return 'est',{'stats':{'HealingPower':int(m[1])}}
        m=re.fullmatch(r'Restores (\d+) mana per 5 seconds to all party members within 30 yards\.',t)
        if m: return 'est',{'stats':{'MP5':int(m[1])}}
        m=re.fullmatch(r'Increases the critical effect chance of your Holy spells by (\d+)%\.',t)
        if m and spec in('priest_holy','paladin_holy'): return 'est',{'stats':{'CritRating':14*int(m[1])}}
    if tank:
        m=re.search(r'Absorbs (\d+) to (\d+) physical damage',t)
        if m and on=='Use': return 'est',{'absorb':_avg(m[1],m[2])*uses(cd_s)}
        m=re.search(r'Heal yourself for (\d+) to (\d+)',t)
        if m and on=='Use': return 'est',{'absorb':_avg(m[1],m[2])*uses(cd_s)}
    if dps and re.search(r'[Hh]eal(s|ing)? (you|yourself|wielder|your target|all party)|[Hh]ealing spells|heals on others|Your Cleanse|Judgement of Light',t) and not re.search(r'damage',t): return 'util',None
    return 'open',None
