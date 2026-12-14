from summ import *
d=D()
for it in [14342,14256]:
  x=d[(d.item==it)&(d.house==114)&d.ok][['day','qty_avg','n_avg','new_qty','sold_lo','sold_hi','sold_sure','hours_covered']]
  x['units_per_listing']=x.qty_avg/x.n_avg
  print(x.round(1).to_string())
