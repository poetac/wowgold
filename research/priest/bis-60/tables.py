import json,re
D=json.load(open('rows2.json'))
DROP={278272:'13.7%',278420:'11.1%',279487:'9.4%',278317:'11.1%',278556:'8.1%',278551:'9.7%',278223:'9.1%',278505:'3.1%',278501:'3.3%',278664:'11.7%',279495:'1.9%',17064:'10.0%',278305:'28.6%',278208:'12.1%'}
TIP={278940,278448,278420,278913,279487,278317,278556,278498,278551,278223,266153,14154,278272,278505,278501,20717,279246,278664,19312,280913,226945,280923,279495,17064,19288,272439,280917,280912,22254,18469,22334,226949,226950,226948,226946,226952,226951,10020}
NOTE={19312:'needs Frostwolf Clan Exalted (tooltip)',19309:'Frostwolf Exalted (AV vendor)',19315:'Frostwolf Exalted (AV vendor)',20717:'quest Armaments of War (AQ war effort): not known to be open',
 279246:'Enchanting recipe (skill not shown; 2 Malleable Essence, Nexus Crystal, 6 Large Brilliant, 5 Lesser Eternal); BoE, also buyable',
 266153:'legendary: chain starts from Twisted Bough (Nythus)',266152:'stage 2 of the legendary chain',266151:'drops from Nythus; starts the legendary chain',
 14154:'Tailoring 295, self only; Fade -2 s',278501:'chase (ilvl 75); +6% crit on targets under 25%',278498:'chase (ilvl 75)',278505:'chase (ilvl 75)',
 275983:'The Watchers Exalted',275979:'The Watchers Revered',275982:'The Watchers Exalted',272439:'Reals vendor; Use +72 Spirit 15 s, 6 min',
 19288:'Darkmoon Beast Deck; 3% per cast: +150 Spirit 15 s (score is an estimate)',18469:'+16 Spirit in Cavernous zones (Barrow Deeps, Onyxia)',
 270225:'he owns it; tripled in Forest/Grassland (Hyjal)',270276:'same effect as the Jewel; tripled in Forest/Grassland (Hyjal)',
 17064:'+235 mana per Dragonkin kill (10 s cd)',278551:'proc: Onyxia Whelpling 15 s (45 s cd)',278223:'+18 healing in Snowy areas (none of the raids)',
 272681:'PvP rank gear',272686:'PvP rank gear',272683:'PvP rank gear',272603:'PvP rank gear',280213:'fear resist 5%',
 }
def cell_src(r):
    k=r['kind']; s=r['src']
    s=re.sub(r'rep 2819 lvl 8','The Watchers Exalted',s); s=re.sub(r'rep 2819 lvl 7','The Watchers Revered',s); s=re.sub(r'rep 2798 lvl (\d)',lambda m:'Darkspear Raiders '+{'5':'Friendly','6':'Honored','7':'Revered','8':'Exalted'}[m[1]],s)
    s=s.replace('vendor Pix Xizzix','Reals (Pix Xizzix)').replace('vendor Mokvar','T0.5 chain (Mokvar)').replace('crafted (prof 3)','Enchanting')
    s=s.replace('vendor Grunnda Wolfheart; vendor Jekyll Flandring','Frostwolf quartermaster (AV)')
    return s
def stats(r):
    m={'HealingPower':'heal','SpellDamage':'dmg','Intellect':'Int','Spirit':'Spi','MP5':'mp5','CritRating':'crit','HitRating':'hit','ShadowDamage':'shadow','HasteRating':'haste','SpellPiercing':'pen'}
    return ', '.join(f"{v} {m[k]}" for k,v in r['stats'].items() if k in m)
SLOTS=['Head','Neck','Shoulder','Back','Chest','Wrist','Hands','Waist','Legs','Feet','Finger','Trinket','MainHand','OffHand','Staff','Wand']
def table(spec,n):
    rows=D[spec]; out=[]
    for s in SLOTS:
        c=sorted([r for r in rows if r['slot']==s],key=lambda r:-max(r[f'{spec}_hyjal'],r[f'{spec}_bd']))
        seen_world=False; lst=[]
        for r in c:
            if r['kind']=='world/AH':
                if seen_world: continue
                seen_world=True
            if r['id'] in(270276,) and spec=='holy': pass
            lst.append(r)
            if len(lst)>=n: break
        out.append(f"\n### {s}\n\n| # | Item (id) | Hyjal | BD/Ony | Stats | Source | Drop | Checked | Note |\n|---|---|---|---|---|---|---|---|---|")
        for i,r in enumerate(lst,1):
            out.append(f"| {i} | {r['name']} ({r['id']}) | {r[f'{spec}_hyjal']:.0f} | {r[f'{spec}_bd']:.0f} | {stats(r)} | {cell_src(r)} | {DROP.get(r['id'],'')} | {'tooltip' if r['id'] in TIP else 'data'} | {NOTE.get(r['id'],'')}{' set: '+r['set'] if r['set'] else ''} |")
    return '\n'.join(out)
open('holy_tables.md','w').write(table('holy',7))
open('shadow_tables.md','w').write(table('shadow',4))
# csv
import csv
w=csv.writer(open('bis60_priest.csv','w'))
w.writerow(['spec','slot','rank','id','name','score','score_hyjal','score_bd','score_ony','ilvl','bind','kind','source','stats','set'])
for spec in('holy','shadow'):
    for s in SLOTS:
        c=sorted([r for r in D[spec] if r['slot']==s],key=lambda r:-r[spec])[:25]
        for i,r in enumerate(c,1): w.writerow([spec,s,i,r['id'],r['name'],r[spec],r[f'{spec}_hyjal'],r[f'{spec}_bd'],r[f'{spec}_ony'],r['ilvl'],r['bind'],r['kind'],cell_src(r),stats(r),r['set']])
