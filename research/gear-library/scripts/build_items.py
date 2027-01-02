"""Build library/gear/items.json.gz: every wearable item of WoW Forever with its stats, random suffixes, set, effects,
requirements and every known source, so a gear question can be answered without another database.

Inputs (paths as arguments, nothing fetched here):
  --wowsims   a clone of github.com/wowsims/forever (assets/database: db.json, leftover_db.json, tooltips.json,
              item_first_seen.json): items, suffixes, sets and sources extracted from Forever's client + hotfixes.
  --eglink    a clone of github.com/JIVESCORP/eg-link-output-wowf (CC BY 4.0, Efficient Games): what players' games
              recorded on the live servers: loot counts, quest rewards, vendor prices, trainer levels, weapon tooltips.
  --wago      a folder with wago.tools client-table CSVs of the same build (Faction.csv, ItemSparse.csv).
  --profs     the repository's config/professions (Tailoring and Enchanting recipes: skill, source, Wowhead-checked
              drop counts, reagents; checked Dec 25-26, 2026).
Usage: python build_items.py --wowsims ~/ext/wowsims --eglink ~/ext/eglink --wago /tmp/wago --out ../../../library/gear
"""
import argparse, csv, glob, gzip, json, os, re, collections, datetime

STATS = ['Strength','Agility','Stamina','Intellect','HealingPower','SpellDamage','ArcaneDamage','FireDamage','FrostDamage',
  'HolyDamage','NatureDamage','ShadowDamage','SpellPiercing','Spirit','AttackPower','RangedAttackPower','FeralAttackPower',
  'HitRating','CritRating','HasteRating','ArmorPenetration','ExpertiseRating','DefenseRating','BlockRating','BlockValue',
  'DodgeRating','ParryRating','Armor','BonusArmor','Health','Mana','MP5','ArcaneResistance','FireResistance',
  'FrostResistance','NatureResistance','ShadowResistance','PhysicalDamage','ArmorNoMods','HP5']
SLOT = {1:'Head',2:'Neck',3:'Shoulder',4:'Back',5:'Chest',6:'Wrist',7:'Hands',8:'Waist',9:'Legs',10:'Feet',11:'Finger',
        12:'Trinket',13:'Weapon',14:'Ranged'}
ARMOR = {0:'',1:'cloth',2:'leather',3:'mail',4:'plate'}
WTYPE = {1:'axe',2:'dagger',3:'fist',4:'mace',5:'offhand',6:'polearm',7:'shield',8:'staff',9:'sword',10:'fishing pole'}
HAND = {1:'main',2:'one',3:'off',4:'two'}
RTYPE = {1:'bow',2:'crossbow',3:'gun',4:'thrown',5:'wand',6:'idol',7:'libram',8:'totem',9:'sigil'}
CLASSID = {1:'Warrior',2:'Paladin',3:'Hunter',4:'Rogue',5:'Priest',7:'Shaman',8:'Mage',9:'Warlock',11:'Druid'}
PROF = {1:'Alchemy',2:'Blacksmithing',3:'Enchanting',4:'Engineering',5:'Herbalism',6:'Inscription',7:'Jewelcrafting',
        8:'Leatherworking',9:'Mining',10:'Skinning',11:'Tailoring',12:'Cooking',13:'First Aid',14:'Fishing'}
STANDING = {0:'Hated',1:'Hostile',2:'Unfriendly',3:'Neutral',4:'Friendly',5:'Honored',6:'Revered',7:'Exalted'}
AREA = {1:'Forest/Grassland',2:'Mountainous',3:'Snowy',4:'Desert',5:'Swamp',6:'Wasteland',7:'Haunted',8:'Cavernous',9:'Volcanic',10:'Strongholds/Cities',11:'Day',12:'Night',13:'Water'}
MOB = {1:'Beast',2:'Demon',3:'Dragonkin',4:'Elemental',5:'Giant',6:'Humanoid',7:'Mechanical',8:'Undead'}
TRIGGER = {0:'Use',1:'Equip',2:'Chance on hit'}

def load_json(p): return json.load(open(p))

def render(node):
    """Best-effort text of a tooltip template (numbers at their base value; talent modifiers left out)."""
    if isinstance(node, str): return node
    if isinstance(node, (int, float)): return node
    if isinstance(node, list): return ''.join(str(fmt(render(x))) for x in node)
    if isinstance(node, dict):
        if 'n' in node: 
            v = value(node['n']); return fmt(v) if v is not None else '?'
        return ''
    return ''
def value(e):
    if isinstance(e, (int, float)): return e
    if isinstance(e, dict):
        if 'fx' in e: return e['fx'].get('b', 0)
        if 'a' in e:
            xs = [value(x) for x in e['a']]
            if any(x is None for x in xs): return None
            o = e.get('o')
            try:
                if o == '*': r = 1; [r := r * x for x in xs]; return r
                if o == '/': return xs[0] / xs[1]
                if o == '+': return sum(xs)
                if o == '-': return xs[0] - sum(xs[1:])
                if o == 'floor': return int(xs[0] // 1)
                if o in ('max',): return max(xs)
                if o in ('min',): return min(xs)
            except Exception: return None
            return xs[0] if xs else None
        if 'v' in e: return 0   # a character value (spell power ...): left at 0
    return None
def fmt(v):
    if isinstance(v, float): 
        v = abs(v); return str(int(v)) if v == int(v) else f'{v:.1f}'
    return str(abs(v)) if isinstance(v, int) else str(v)

def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--wowsims'); ap.add_argument('--eglink'); ap.add_argument('--wago'); ap.add_argument('--out'); ap.add_argument('--profs'); ap.add_argument('--notes')
    a = ap.parse_args(); W = a.wowsims + '/assets/database/'
    db = load_json(W+'db.json'); left = load_json(W+'leftover_db.json'); tips = load_json(W+'tooltips.json')
    first = {}
    items = {i['id']: (i, True) for i in left['items']}; items.update({i['id']: (i, False) for i in db['items']})
    ZONE = {z['id']: z['name'] for z in db['zones'] + left.get('zones', [])}
    NPC = {n['id']: n['name'] for n in left.get('npcs', []) + db['npcs']}
    FAC = {}
    for r in csv.DictReader(open(a.wago+'/Faction.csv')): FAC[int(r['ID'])] = r['Name_lang']
    SPELL = tips['spells']; TIPI = tips['items']
    # ---- EG Link: the live servers as players' games recorded them (all builds of wowf added up) ----
    EG = a.eglink + '/data/wowf/'; builds = sorted(os.listdir(EG), key=lambda b: [int(x) for x in b.split('.')])
    loot = collections.defaultdict(lambda: collections.defaultdict(lambda: [0.0, 0]))   # item -> npc -> [sum chance*windows, windows]
    rolls = collections.defaultdict(lambda: collections.defaultdict(lambda: [0, 0]))     # item -> npc -> [drops, kills]
    enc_boss = {}; quests = {}; vend = collections.defaultdict(dict); tscan = {}; reward_of = collections.defaultdict(list)
    names = {}; npcname = {}; teach = collections.defaultdict(dict)   # craft spell -> trainer npc -> (name, skill, cost)
    objloot = collections.defaultdict(lambda: collections.defaultdict(lambda: [0.0, 0]))  # item -> container/object key -> chance
    for b in builds:
        p = EG + b + '/'
        if os.path.exists(p+'encounters.json'):
            for eid, e in load_json(p+'encounters.json')['encounters'].items(): enc_boss[eid] = e.get('bosses') or enc_boss.get(eid, [])
        if os.path.exists(p+'item_hotfixes.enUS.json'):
            for k, v in load_json(p+'item_hotfixes.enUS.json')['items'].items():
                if v.get('name'): names[int(k)] = v['name']
        if os.path.exists(p+'creatures.json'):
            for k, v in load_json(p+'creatures.json')['creatures'].items():
                if v.get('name'): npcname[int(k)] = v['name']
        if os.path.exists(p+'trainers.json'):
            for nid, tr in load_json(p+'trainers.json')['trainers'].items():
                if tr.get('trainerType') != 2: continue
                for sid, sv in tr.get('services', {}).items():
                    teach[int(sid)][int(nid)] = (tr.get('name'), sv.get('skill'), sv.get('skillRank'), (sv.get('costs') or {}).get('3') or (sv.get('costs') or {}).get('4') or next(iter((sv.get('costs') or {}).values()), None))
        if os.path.exists(p+'loot.json'):
            L = load_json(p+'loot.json')
            for k, s in L['sources'].items():
                m = re.match(r'npc:(\d+)(\|quest)?(\|group)?$', k)
                if not m:
                    m2 = re.match(r'(object:\d+|item:\d+|fishing:\d+)', k)
                    if m2:
                        for iid, x in (s.get('items') or {}).items():
                            c = objloot[int(iid)][m2[1]]; c[0] += (x.get('chance') or 0) * s.get('windows', 0); c[1] += s.get('windows', 0)
                    continue
                for iid, x in (s.get('items') or {}).items():
                    c = loot[int(iid)][int(m[1])]; c[0] += (x.get('chance') or 0) * s.get('windows', 0); c[1] += s.get('windows', 0)
            for k, r in (L.get('rolls') or {}).items():
                eid = re.match(r'encounter:(\d+)', k)[1]
                for iid, x in r.get('items', {}).items():
                    for npc in enc_boss.get(eid, [0])[:1]:
                        c = rolls[int(iid)][npc]; c[0] += x.get('drops', 0); c[1] += r.get('kills', 0) + r.get('unconfirmed', 0)
        if os.path.exists(p+'quests.enUS.json'):
            for qid, q in load_json(p+'quests.enUS.json')['quests'].items(): quests[int(qid)] = q
        if os.path.exists(p+'vendors.json'):
            for nid, v in load_json(p+'vendors.json')['vendors'].items():
                for e in v.get('entries', {}).values():
                    if e.get('itemId'): vend[e['itemId']][int(nid)] = dict(npc=v.get('name'), costs=e.get('costs'), costItems=e.get('costItems'))
        if os.path.exists(p+'tooltip_scan.enUS.json'):
            for iid, t in load_json(p+'tooltip_scan.enUS.json').get('items', {}).items(): tscan[int(iid)] = dict(t, build=b)
    for qid, q in quests.items():
        rw = q.get('rewards') or {}
        for x in rw.get('items') or []: reward_of[x['itemId']].append((qid, 'given'))
        for x in rw.get('choices') or rw.get('choiceItems') or []: reward_of[x['itemId']].append((qid, 'choice'))
    for r in csv.DictReader(open(a.wago+'/ItemSparse.csv')): names.setdefault(int(r['ID']), r['Display_lang'])
    recipe_for = collections.defaultdict(list)   # crafted item name -> recipe item ids
    for rid, n in names.items():
        m = re.match(r'^(Formula|Pattern|Plans|Schematic|Recipe|Manual|Design): (.+)$', n)
        if m: recipe_for[m[2].strip()].append(rid)
    NOTES = load_json(a.notes) if a.notes else {}
    prof_rows = {}
    if a.profs:
        import yaml
        for f in glob.glob(a.profs + '/*.yaml'):
            y = yaml.safe_load(open(f))
            for row in y.get('recipes') or []:
                extra = row[9] if len(row) > 9 and isinstance(row[9], dict) else {}
                prof_rows[(y['profession'], extra.get('makes') or row[0])] = dict(skill=row[1], source=row[5], reagents=row[8], **{k: v for k, v in extra.items() if k in ('where', 'requires', 'pattern', 'faction')})
    def recipe_sources(rid):
        o = []
        for npc, (cw, w) in sorted(loot.get(rid, {}).items(), key=lambda kv: -kv[1][1]):
            if w: o.append(dict(kind='drop', npc=npcname.get(npc) or NPC.get(npc) or npc, npc_id=npc, chance=round(cw / w, 5), measured_windows=w))
        for key, (cw, w) in objloot.get(rid, {}).items():
            if w: o.append(dict(kind='container', where=key, chance=round(cw / w, 4), measured_windows=w))
        for nid, e in vend.get(rid, {}).items():
            o.append(dict(kind='vendor', npc=e['npc'], npc_id=nid, **({'copper_by_standing': {STANDING.get(int(s), s): c for s, c in e['costs'].items()}} if e.get('costs') else {})))
        return o[:12]
    SUF = {s['id']: s for s in db['randomSuffixes'] + left.get('randomSuffixes', [])}
    out = []; now = datetime.date.today().isoformat()
    for iid, (i, leftover) in sorted(items.items()):
        if 'type' not in i or i.get('quality', 0) < 1: continue
        o = i['scalingOptions']['0']; t = TIPI.get(str(iid), {})
        st = {STATS[int(k)]: v for k, v in (o.get('stats') or {}).items() if v}
        if o.get('hp5'): st.setdefault('HP5', o['hp5'])
        slot = SLOT[i['type']]
        r = dict(id=iid, name=i['name'], q=i['quality'], ilvl=o.get('ilvl'), req=i.get('reqLvl') or 0, slot=slot,
                 phase=i.get('phase'), bind={1:'BoP',2:'BoE',3:'BoU',4:'quest'}.get(i.get('bindType'), ''), stats=st)
        if slot in ('Weapon', 'Ranged'):
            r['kind'] = RTYPE.get(i.get('rangedWeaponType')) if slot == 'Ranged' else WTYPE.get(i.get('weaponType'))
            r['hand'] = HAND.get(i.get('handType')); r['speed'] = i.get('weaponSpeed')
            if o.get('weaponDamageMin'): r['dmg'] = [o.get('weaponDamageMin'), o.get('weaponDamageMax')]; r['dps'] = round(o.get('unroundedDps', 0), 2)
        elif i.get('armorType'): r['armor'] = ARMOR[i['armorType']]
        if i.get('classAllowlist'): r['classes'] = [CLASSID[c] for c in i['classAllowlist'] if c in CLASSID]
        if i.get('factionRestriction'): r['faction'] = {1:'Alliance',2:'Horde'}.get(i['factionRestriction'], i['factionRestriction'])
        if i.get('unique') or t.get('u'): r['unique'] = True
        if t.get('k'): r['needs_skill'] = [t['k']['n'], t['k']['r']]
        if t.get('g'): r['needs_rep'] = [t['g']['n'], STANDING.get(t['g']['r'], t['g']['r'])]
        if i.get('setName'): r['set'] = i['setName']
        if i.get('setId'): r['set_id'] = i['setId']
        if i.get('randomSuffixOptions'): r['suffixes'] = [s for s in i['randomSuffixOptions'] if s in SUF]; r['rpp'] = o.get('randPropPoints', 0)
        fx = []
        for e in t.get('e') or []:
            trig, sid, cd = e[0], e[1], e[2] if len(e) > 2 else 0
            sp = SPELL.get(str(sid), {}); txt = render(sp.get('d')) if sp.get('d') else sp.get('n', '')
            fx.append(dict(on=TRIGGER.get(trig, trig), spell=sid, text=re.sub(r'\s+', ' ', str(txt)).strip()[:300], **({'cd_s': cd // 1000} if cd else {})))
        if fx: r['effects'] = fx
        if o.get('areaStats'): r['biome_stats'] = [dict(biome=AREA.get(a.get('areaType'), a.get('areaType')), stats={STATS[k]: v for k, v in enumerate(a['unitStats'].get('stats', [])) if v}) for a in o['areaStats']]
        if o.get('mobTypeStats'): r['vs_creature'] = [dict(creatures=[MOB.get(m, m) for m in a.get('mobTypes', [])], stats={STATS[k]: v for k, v in enumerate(a['unitStats'].get('stats', [])) if v}) for a in o['mobTypeStats']]
        # ---- sources ----
        src = []
        for s in i.get('sources') or []:
            k, v = next(iter(s.items()))
            if k == 'drop':
                d = dict(kind={1:'dungeon',2:'raid'}.get(v.get('difficulty'), 'world drop' if v.get('otherName') == 'World Drop' else 'drop'))
                if v.get('npcId'): d['npc'] = NPC.get(v['npcId'], v['npcId']); d['npc_id'] = v['npcId']
                if v.get('otherName'): d['from'] = v['otherName']
                if v.get('zoneId'): d['zone'] = ZONE.get(v['zoneId'], v['zoneId'])
                c = loot.get(iid, {}).get(v.get('npcId')); rr = rolls.get(iid, {}).get(v.get('npcId'))
                if rr and rr[1] >= 3: d['chance'] = round(rr[0] / rr[1], 3); d['measured_kills'] = rr[1]; d['chance_from'] = 'rolls'
                elif c and c[1] >= 5: d['chance'] = round(c[0] / c[1], 4); d['measured_windows'] = c[1]; d['chance_from'] = 'loot windows'
                src.append(d)
            elif k == 'quest':
                q = quests.get(v.get('id'), {}); d = dict(kind='quest', quest=v.get('name') or q.get('title'), quest_id=v.get('id'))
                if v.get('zoneId'): d['zone'] = ZONE.get(v['zoneId'], v['zoneId']) if v['zoneId'] > 0 else 'class/profession quest'
                if q.get('level'): d['quest_level'] = q['level']
                if q.get('minLevel'): d['min_level'] = q['minLevel']
                how = [h for qq, h in reward_of.get(iid, []) if qq == v.get('id')]
                if how: d['reward'] = how[0]
                if v.get('faction'): d['side'] = {1:'Alliance',2:'Horde'}.get(v['faction'], v['faction'])
                src.append(d)
            elif k == 'soldBy':
                d = dict(kind='vendor', npc=v.get('npcName'), npc_id=v.get('npcId'))
                if v.get('zoneId'): d['zone'] = ZONE.get(v['zoneId'], v['zoneId'])
                if v.get('faction'): d['side'] = {1:'Alliance',2:'Horde'}.get(v['faction'], v['faction'])
                e = vend.get(iid, {}).get(v.get('npcId'))
                if e:
                    if e.get('costs'): d['copper_by_standing'] = {STANDING.get(int(s), s): c for s, c in e['costs'].items()}
                    if e.get('costItems'): d['costs_items'] = [[x.get('name'), x.get('amount')] for x in e['costItems']]
                src.append(d)
            elif k == 'crafted':
                d = dict(kind='crafted', profession=PROF.get(v.get('profession'), v.get('profession')), spell_id=v.get('spellId'))
                tr = teach.get(v.get('spellId'))
                if tr:
                    nm, sk, rank, cost = next(iter(tr.values()))
                    d['trainer'] = sorted({x[0] for x in tr.values()})[:4]; d['skill'] = rank
                    if cost: d['training_copper'] = cost
                rec = [rid for rid in recipe_for.get(i['name'], [])]
                if rec:
                    d['recipes'] = [dict(recipe=names[rid], recipe_id=rid, found=recipe_sources(rid)) for rid in rec[:3]]
                pr = prof_rows.get((d['profession'], i['name']))
                if pr:
                    d['skill'] = pr['skill']; d['recipe_source'] = pr['source']; d['reagents'] = pr['reagents']
                    for k in ('where', 'requires', 'faction'):
                        if pr.get(k): d['recipe_' + k] = pr[k]
                if not tr and not rec and not pr: d['learned'] = 'unknown'
                src.append(d)
            elif k == 'rep':
                d = dict(kind='reputation', faction=FAC.get(v.get('repFactionId'), v.get('repFactionId')), standing=STANDING.get(v.get('repLevel'), v.get('repLevel')))
                if v.get('factionId'): d['side'] = {1:'Alliance',2:'Horde'}.get(v['factionId'], v['factionId'])
                src.append(d)
            elif k == 'pvp':
                d = dict(kind='pvp', rank_gear=bool(v.get('rankGear')))
                if v.get('faction'): d['side'] = {1:'Alliance',2:'Horde'}.get(v['faction'], v['faction'])
                src.append(d)
        # vendors that players saw but the extraction did not name
        named = {s.get('npc_id') for s in src if s['kind'] == 'vendor'}
        for nid, e in vend.get(iid, {}).items():
            if nid not in named:
                src.append(dict(kind='vendor', npc=e['npc'], npc_id=nid, seen_live=True, **({'copper_by_standing': {STANDING.get(int(s), s): c for s, c in e['costs'].items()}} if e.get('costs') else {}), **({'costs_items': [[x.get('name'), x.get('amount')] for x in e['costItems']]} if e.get('costItems') else {})))
        named = {s.get('quest_id') for s in src if s['kind'] == 'quest'}
        for qid, how in reward_of.get(iid, []):
            if qid not in named:
                q = quests[qid]; src.append(dict(kind='quest', quest=q.get('title'), quest_id=qid, quest_level=q.get('level'), min_level=q.get('minLevel'), reward=how, seen_live=True)); named.add(qid)
        uniq = []
        for d in src:   # the same vendor or drop can be listed more than once in the extraction
            if d not in uniq: uniq.append(d)
        src = uniq
        if src: r['sources'] = src
        if iid in tscan:
            ts = tscan[iid]; r['live_tooltip'] = dict(build=ts['build'], stats=ts.get('stats'), ilvl=ts.get('itemLevel'), min_level=ts.get('minLevel'))
        if leftover: r['leftover'] = True
        if NOTES.get(str(iid)): r['notes'] = NOTES[str(iid)]
        out.append(r)
    os.makedirs(a.out, exist_ok=True)
    meta = dict(built=now, wowsims_commit=os.popen(f'git -C {a.wowsims} rev-parse HEAD').read().strip(),
                wowsims_db=os.popen(f'git -C {a.wowsims} log -1 --format=%cd:%s -- assets/database/db.json').read().strip(),
                eglink_commit=os.popen(f'git -C {a.eglink} rev-parse HEAD').read().strip(), eglink_builds=builds[-3:],
                attribution='Item data: wowsims/forever (MIT), extracted from the WoW Forever client. Live records: Efficient Games (https://efficient.games), CC BY 4.0. Client tables: wago.tools. Game data (c) Blizzard Entertainment.')
    with gzip.open(a.out+'/items.json.gz', 'wt') as f: json.dump(dict(meta=meta, items=out), f, separators=(',', ':'))
    suf = {s['id']: dict(name=s['name'], per10000={STATS[k]: v for k, v in enumerate(s['unitStats']['stats']) if v}) for s in SUF.values()}
    json.dump(suf, open(a.out+'/suffixes.json', 'w'), indent=0, sort_keys=True)
    sets = {}
    for sid, s in tips['sets'].items():
        sets[sid] = dict(name=s['n'], pieces=s.get('p'), bonuses=[dict(count=c, spell=sp, text=re.sub(r'\s+', ' ', str(render(SPELL.get(str(sp), {}).get('d', '')))).strip()) for c, sp in s.get('b', [])])
    json.dump(sets, open(a.out+'/sets.json', 'w'), indent=1, sort_keys=True)
    print(len(out), 'items;', sum(1 for r in out if r.get('sources')), 'with a source;', len(suf), 'suffixes;', len(sets), 'sets')
main()
