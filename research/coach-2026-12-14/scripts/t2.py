from summ import *
E=["Strange Dust","Soul Dust","Vision Dust","Dream Dust","Illusion Dust","Lesser Mystic Essence","Greater Mystic Essence","Lesser Nether Essence","Greater Nether Essence","Lesser Eternal Essence","Greater Eternal Essence","Small Glimmering Shard","Large Glimmering Shard","Small Glowing Shard","Large Glowing Shard","Small Radiant Shard","Large Radiant Shard","Small Brilliant Shard","Large Brilliant Shard","Nexus Crystal"]
s=summ(E)
print(s[['p_W0','p_W1','p_W2','p_Dec13prov','chg_W0_W2_%','wk_slope_14d_%_med7','wk_slope_last7_%_med7','W2_min_7h','W2_max_7h','ss24_114','ss24_all7','sl24_114','qty_114_W2']].to_string())
bf=load_backfill(); n2i=name2id()
print('backfill 114 min_low (g) by date, selected days')
for nm in E:
    b=bf[bf.item==n2i[nm.lower()]].set_index('day').min_low
    print(nm, {k:round(v/1e4,3) for k,v in b.items() if k in ('2026-11-11','2026-11-15','2026-11-20','2026-11-25','2026-11-27')})
