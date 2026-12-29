import json,sys
C=json.load(open('cand.json')); worn=json.load(open('worn.json'))
by=sys.argv[1]; maxreq=int(sys.argv[2]); n=int(sys.argv[3]) if len(sys.argv)>3 else 8
slots=['Head','Neck','Shoulder','Back','Chest','Wrist','Hands','Waist','Legs','Feet','Finger','Trinket','MainHand','OffHand','Staff','Wand']
for sl in slots:
    w=worn.get(sl) or {}
    base=w.get(by,0) if sl not in('Finger','Trinket') else min(w.get(by,0),(worn.get(sl+'2') or {}).get(by,0))
    print(f"\n== {sl} (worn {w.get('name','-')} {by} {w.get(by,'-')})")
    seen=set()
    for c in sorted([c for c in C if c['slot']==sl and c['req']<=maxreq],key=lambda c:-c[by]):
        k=(c['name'])
        if k in seen: continue
        seen.add(k)
        pr=f"{c['price']:.2f}g x{c['n']}" if c['price'] else ''
        print(f" {c[by]:6.1f} D{c['D']:6.1f} T{c['T']:6.1f} R{c['R']:6.1f} r{c['req']:2d} {c['bind']} {c['name'][:40]:40s} {pr:12s} {c['src'][:70]} | {c['st'][:90]}")
        if len(seen)>=n: break
