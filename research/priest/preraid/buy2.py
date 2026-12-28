import json,sys
C=json.load(open('cand.json')); worn=json.load(open('worn.json'))
maxreq=int(sys.argv[1]); maxp=float(sys.argv[2])
best={}
for c in C:
    if c['price'] is None or c['price']>maxp or c['req']>maxreq or c['bind']!='BoE': continue
    sl=c['slot']
    if sl=='Staff': continue
    if sl in ('Finger','Trinket'): w=min((worn[sl],worn[sl+'2']),key=lambda x:x['R'])
    else: w=worn.get(sl)
    if not w: continue
    if sl in ('Hands','Waist','Wrist'): continue  # Devout 3-piece +18 anchors these
    g={k:round(c[k]-w[k],1) for k in 'DTR'}
    if min(g.values())<=0: continue
    k=(sl)
    best.setdefault(sl,[]).append((g,c))
for sl,l in best.items():
    for g,c in sorted(l,key=lambda x:-(x[0]['D']+x[0]['R']))[:4]:
        print(f"{sl:8s} D{g['D']:+6.1f} T{g['T']:+6.1f} R{g['R']:+6.1f}  {c['price']:6.2f}g x{c['n']:<3d} r{c['req']} {c['name'][:42]:42s} {c['st'][:80]}")
