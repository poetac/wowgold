import csv,sys,re
D='/tmp/db2/'
desc={int(r['ID']):(r['Description_lang'],r['AuraDescription_lang']) for r in csv.DictReader(open(D+'Spell.csv',encoding='utf-8'))}
names={int(r['ID']):r['Name_lang'] for r in csv.DictReader(open(D+'SpellName.csv',encoding='utf-8'))}
dur={int(r['ID']):r['Duration'] for r in csv.DictReader(open(D+'SpellDuration.csv'))}
misc={int(r['SpellID']):r for r in csv.DictReader(open(D+'SpellMisc.csv'))}
eff={}
for r in csv.DictReader(open(D+'SpellEffect.csv')):
    eff.setdefault(int(r['SpellID']),[]).append(r)
def res(t):
    return re.sub(r'\$@spelldesc<?(\d+)>?',lambda m:desc.get(int(m.group(1)),('',''))[0],t)
for s in map(int,sys.argv[1:]):
    d=desc.get(s,('',''))
    du=dur.get(int(misc[s]['DurationIndex'])) if s in misc else None
    pts=[(e['EffectIndex'],e['Effect'],e['EffectAura'],e['EffectBasePointsF'] if 'EffectBasePointsF' in e else e.get('EffectBasePoints'),e.get('EffectTriggerSpell'),e.get('EffectAuraPeriod')) for e in eff.get(s,[])]
    print(s,names.get(s),'| dur',du,'|',res(d[0]).replace('\n',' ')[:300],'| AURA:',res(d[1])[:150],'| eff',pts)
