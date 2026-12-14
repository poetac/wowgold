from summ import *
import yaml
sh=yaml.safe_load(open('/home/user/wowgold/config/shopping.yaml'))['lists'][0]['lines']
n2i=name2id(); d=D()
lines=[(l['item'],l.get('qty'),l['group']) for l in sh]
print(lines)
for nm,q,gp in lines: print(nm, n2i.get(nm.lower()))
core=[(n2i[n.lower()],q) for n,q,gp in lines if gp=='core']
extra=[(n2i[n.lower()],q) for n,q,gp in lines if gp=='extra']
later=[(n2i[n.lower()],q) for n,q,gp in lines if gp=='later']
def cost(basket):
    out={}
    x=d[d.item.isin([i for i,_ in basket])]
    p=x.pivot_table(index=['house','day'],columns='item',values='min_med')
    tot=sum(p[i]*q for i,q in basket)
    return tot
res=pd.DataFrame({'core':cost(core),'extra':cost(extra),'later':cost(later)})
res['core+extra']=res.core+res.extra
okd=d.groupby(['house','day']).ok.first()
res=res.join(okd)
print('house 114 basket gold per day (min_med x qty):')
print((res.loc[114].drop(columns='ok')/1e4).round(2).assign(ok=res.loc[114].ok).to_string())
r=res[res.ok].reset_index()
print('cross-house core+extra W2 median:'); print((r[r.day.isin(W2)].groupby('house')[['core','extra','core+extra']].median()/1e4).round(2))
print('cross-house W0:'); print((r[r.day.isin(W0)].groupby('house')[['core','core+extra']].median()/1e4).round(2))
for b in ['core','core+extra']:
    sl=[]
    for h in HOUSES:
        x=r[(r.house==h)].dropna(subset=[b]); t=(pd.to_datetime(x.day)-pd.Timestamp('2026-11-28')).dt.days
        sl.append(np.expm1(np.polyfit(t,np.log(x[b]),1)[0]*7)*100)
    print(b,'weekly slope by house %', [round(s,1) for s in sl])
    x=r[(r.house==114)&(r.day>='2026-12-06')].dropna(subset=[b]); t=(pd.to_datetime(x.day)-pd.Timestamp('2026-11-28')).dt.days
    print(b,'114 last 7d slope', round(np.expm1(np.polyfit(t,np.log(x[b]),1)[0]*7)*100,1))
# individual
S=summ(['Major Mana Potion','Greater Mageblood Elixir','Mageblood Elixir','Flask of Distilled Wisdom',"Greater Cleric's Elixir","Dark Rune","Sage's Tea","Lesser Mana Oil","Major Mender's Potion","Elixir of the Sages","Greater Fire Protection Potion","Brilliant Mana Oil"])
print(S[['first_day_114','p_W0','p_W1','p_W2','p_Dec13prov','chg_W0_W2_%','wk_slope_14d_%_med7','wk_slope_last7_%_med7','wk_slope_114_%','W2_min_7h','W2_max_7h','ss24_114','ss24_all7','sl24_114','qty_114_W2']].to_string())
