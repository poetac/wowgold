# Disenchant value vs vendor for uncommon (green) armor and weapons, item levels 41-65.
# The table is the standard Classic (1.12) disenchant table, from memory of the well-known table; Forever not verified.
from summ import *
d=D(); n2i=name2id()
def p(nm):
    x=d[(d.item==n2i[nm.lower()])&(d.house==114)&d.ok&d.day.isin(W2)].min_med
    return x.median()*0.95  # net of the 5% cut
# band: (dust, n, essence, n, shard)
T={ (36,40):('Vision Dust',1.5,'Greater Mystic Essence',1.5,'Large Glowing Shard'),
    (41,45):('Vision Dust',3.5,'Lesser Nether Essence',1.5,'Small Radiant Shard'),
    (46,50):('Dream Dust',1.5,'Greater Nether Essence',1.5,'Large Radiant Shard'),
    (51,55):('Dream Dust',3.5,'Lesser Eternal Essence',1.5,'Small Brilliant Shard'),
    (56,60):('Illusion Dust',1.5,'Greater Eternal Essence',1.5,'Large Brilliant Shard'),
    (61,65):('Illusion Dust',3.5,'Greater Eternal Essence',2.5,'Large Brilliant Shard')}
items=[json.loads(l) for l in open(f'{DS}/static/items.jsonl')]
seen=set(); vend=[]
for it in items:
    if it['id'] in seen: continue
    seen.add(it['id'])
    if it.get('quality')=='UNCOMMON' and it.get('class') in ('Armor','Weapon') and it.get('sell') and it.get('level'):
        vend.append((it['level'],it['class'],it['sell']))
v=pd.DataFrame(vend,columns=['ilvl','cls','sell'])
rows=[]
for (a,b),(du,dn,es,en,sh) in T.items():
    arm=0.75*dn*p(du)+0.20*en*p(es)+0.05*p(sh)
    wep=0.20*dn*p(du)+0.75*en*p(es)+0.05*p(sh)
    vv=v[(v.ilvl>=a)&(v.ilvl<=b)]
    rows.append({'ilvl':f'{a}-{b}','DE_armor_s':round(arm/100,1),'DE_weapon_s':round(wep/100,1),
      'vendor_armor_med_s':round(vv[vv.cls=='Armor'].sell.median()/100,1),'vendor_weapon_med_s':round(vv[vv.cls=='Weapon'].sell.median()/100,1),
      'n_armor':int((vv.cls=='Armor').sum()),'dust':du,'dust_g':round(p(du)/1e4,3),'ess':es,'ess_g':round(p(es)/1e4,3),'shard':sh,'shard_g':round(p(sh)/1e4,3)})
print(pd.DataFrame(rows).to_string(index=False))
