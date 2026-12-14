from common import *
d=load_all()
bf=load_backfill()
pd.set_option('display.width',250); pd.set_option('display.max_rows',200); pd.set_option('display.max_columns',30)
for it,nm in [(14342,'Mooncloth'),(14256,'Felcloth'),(14047,'Runecloth'),(14048,'Bolt of Runecloth')]:
    print('=====',nm)
    b=bf[bf.item==it]
    print('backfill 114 (g):', [(r.day, round(r.min_low/1e4,2), r.qty) for r in b.itertuples()])
    x=d[d.item==it].copy()
    x['ok']=(x.hours_covered>=12)
    x['ss24']=np.where(x.sold_sure>=0, x.sold_sure/x.hours_covered*24, np.nan)
    x['sl24']=x.sold_lo/x.hours_covered*24
    print(x.pivot_table(index='day',columns='house',values='min_med').div(1e4).round(2))
    print('p50'); print(x.pivot_table(index='day',columns='house',values='p50_avg').div(1e4).round(2))
    print('qty'); print(x.pivot_table(index='day',columns='house',values='qty_avg').round(0))
    print('sold_sure/24h'); print(x.pivot_table(index='day',columns='house',values='ss24').round(1))
    print('sold_lo/24h'); print(x.pivot_table(index='day',columns='house',values='sl24').round(1))
