from opt import *
rows=[]
for r in R:
    i=r['creates']; a=AH.get(i)
    c,miss=craft_cost(r)
    if not a: continue
    sold=a.get('sold'); p=a['p']
    rows.append((r['o'],r['name'],r['src'],c/1e4,p/1e4,(p*CUT-c)/1e4,a['qty'],sold, (a.get('w0') or 0)/1e4, len(miss)))
rows.sort(key=lambda x:-x[5])
print(f"{'learn':>5} {'recipe':<28} src  mats    AH   profit  listed  sure/day  W0 miss")
for x in rows[:45]: print(f"{x[0]:>5} {x[1]:<28} {x[2]:>3} {x[3]:6.2f} {x[4]:6.2f} {x[5]:6.2f} {x[6]:7.0f} {x[7]} {x[8]:.2f} {x[9]}")
