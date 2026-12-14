from summ import *
d=D(); n2i=name2id(); bf=load_backfill()
fr=pd.read_csv('/home/user/wowgold/research/studies/data/lifecycle_2026-12-01.csv')
G={b:sorted(set(g.item)) for b,g in fr.groupby('basket')}
def ids(names): return [n2i[n.lower()] for n in names]
G['runecloth']=ids(['Runecloth','Bolt of Runecloth']); G['mageweave']=ids(['Mageweave Cloth','Bolt of Mageweave'])
G['thorium']=ids(['Thorium Ore','Thorium Bar']); G['arcane_crystal']=ids(['Arcane Crystal']); G['black_lotus']=ids(['Black Lotus'])
mid=['Liferoot','Fadeleaf','Goldthorn',"Khadgar's Whisker",'Wintersbite','Firebloom','Purple Lotus',"Arthas' Tears",'Sungrass','Blindweed','Ghost Mushroom','Gromsblood']
top=['Golden Sansam','Dreamfoil','Mountain Silversage','Plaguebloom','Icecap']
G['herbs_mid_150_250']=ids(mid); G['herbs_top_260_290']=ids(top)
G['mooncloth']=ids(['Mooncloth']); G['ench_endgame']=ids(['Large Brilliant Shard','Greater Eternal Essence','Illusion Dust','Nexus Crystal'])
G['ench_mid']=ids(['Vision Dust','Dream Dust','Lesser Nether Essence','Greater Nether Essence','Large Radiant Shard','Small Brilliant Shard','Lesser Eternal Essence'])
BASE=['2026-11-28','2026-11-29']
ok=d[d.ok & (d.min_med>0)]
CK=['2026-12-01','2026-12-05','2026-12-08','2026-12-09','2026-12-10','2026-12-11','2026-12-12']
out={}
for h in HOUSES:
    x=ok[ok.house==h]
    base=x[x.day.isin(BASE)].groupby('item').agg(b=('min_med','median'),q=('qty_avg','median'))
    p=x.pivot_table(index='day',columns='item',values='min_med')
    q=x.pivot_table(index='day',columns='item',values='qty_avg')
    lc=np.log(p.div(base.b,axis=1))
    ctrl_items=base[base.q>=20].index
    ctrl=lc[ctrl_items.intersection(lc.columns)].where(q[ctrl_items.intersection(q.columns)]>=20).median(axis=1)
    for gname,items in G.items():
        it=[i for i in items if i in lc.columns]
        if gname=='high_end_recipes':
            pass
        else:
            it=[i for i in it if i in base.index and base.q.get(i,0)>=20] or it
        a=lc[it].median(axis=1)
        out[(h,gname,'abs')]=a; out[(h,gname,'rel')]=a-ctrl
    out[(h,'CONTROL','abs')]=ctrl
R=pd.DataFrame(out)
pct=lambda s: (np.expm1(s)*100).round(1)
print('control (all commodities qty>=20) % vs Nov28-29 base, per house:'); print(pct(R.xs('CONTROL',axis=1,level=1).xs('abs',axis=1,level=1)).loc[CK].to_string())
names=[k for k in G]+[]
t114=pd.DataFrame({g:pct(R[(114,g,'abs')]) for g in names}).loc[CK].T
t114r=pd.DataFrame({g:pct(R[(114,g,'rel')]) for g in names}).loc[CK].T
med_abs=pd.DataFrame({g:pct(pd.concat([R[(h,g,'abs')] for h in HOUSES],axis=1).median(axis=1)) for g in names}).loc[CK].T
med_rel=pd.DataFrame({g:pct(pd.concat([R[(h,g,'rel')] for h in HOUSES],axis=1).median(axis=1)) for g in names}).loc[CK].T
print('\n114 absolute %'); print(t114.to_string())
print('\n114 vs own level %'); print(t114r.to_string())
print('\nmedian of 7 houses absolute %'); print(med_abs.to_string())
print('\nmedian of 7 houses vs own level %'); print(med_rel.to_string())
# houses agreeing in sign at Dec 12 rel
print('\nhouses with rel<0 at Dec12:', {g: int(sum(R[(h,g,'rel')].get('2026-12-12',np.nan)<0 for h in HOUSES)) for g in names})
# backfill for 114: absolute vs Nov28-29 API base, using backfill midpoint
bf['mid']=(bf.min_low+bf.min_high)/2
x=ok[ok.house==114]; base=x[x.day.isin(BASE)].groupby('item').agg(b=('min_med','median'),q=('qty_avg','median'))
bp=bf.pivot_table(index='day',columns='item',values='mid'); bq=bf.pivot_table(index='day',columns='item',values='qty')
blc=np.log(bp.div(base.b,axis=1))
ci=base[base.q>=20].index.intersection(blc.columns)
bctrl=blc[ci].where(bq[ci]>=20).median(axis=1)
BD=['2026-11-11','2026-11-13','2026-11-15','2026-11-17','2026-11-20','2026-11-23','2026-11-25','2026-11-27']
print('\nbackfill rows per day:', bf.groupby('day').size().to_dict())
bt={'CONTROL':pct(bctrl)}
for gname,items in G.items():
    it=[i for i in items if i in blc.columns]; bt[gname]=pct(blc[it].median(axis=1))
print('\n114 backfill (Auctionator midpoint) absolute % vs Nov28-29 API base'); print(pd.DataFrame(bt).loc[BD].T.to_string())
R.to_pickle('/tmp/coach/groups.pkl')
