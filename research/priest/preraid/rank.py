import json,sys
C=json.load(open('cand.json'))
key={(c['id'],c['sfx']):c for c in C}
worn={'Head':(260212,0),'Neck':(10769,0),'Shoulder':(254119,0),'Back':(10212,12735),'Chest':(254121,0),'Wrist':(16697,0),
 'Hands':(16692,0),'Waist':(16696,0),'Legs':(254125,0),'Feet':(10211,12735),'Finger':(274295,0),'Finger2':(275043,0),
 'Trinket':(270225,0),'Trinket2':(274641,0),'MainHand':(17710,0),'OffHand':(4696,0),'Wand':(15281,12746)}
W={}
for s,k in worn.items():
    c=key.get(k); W[s]=c
    print(f"{s:9s} {c['name'] if c else k:38s} D {c['D'] if c else '?':>6} T {c['T'] if c else '?':>6} R {c['R'] if c else '?':>6}  {c['st'] if c else ''}")
json.dump({s:(c or {}) for s,c in W.items()},open('worn.json','w'))
