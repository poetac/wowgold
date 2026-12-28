import json,glob,os,collections
db=json.load(open('/tmp/dp/db.json'))
zone={n["id"]:n.get("zoneId") for n in db["npcs"]};zn={z["id"]:z["name"] for z in db["zones"]};nm={n["id"]:n["name"] for n in db["npcs"]}
per=collections.defaultdict(lambda:[0,0])
for b in sorted(glob.glob("/tmp/eg/data/wowf/1.*")):
    p=b+"/loot.json"
    if not os.path.exists(p): continue
    for k,s in json.load(open(p))["sources"].items():
        h=k.split("|")[0]
        if not h.startswith("npc:") or "spell:" in k: continue
        c=s.get("currencies",{}).get("3469")
        if c: n=int(h[4:]); per[n][0]+=s["windows"]; per[n][1]+=c.get("quantity",c["drops"])
by=collections.defaultdict(list)
for n,(w,q) in per.items(): by[zn.get(zone.get(n),'?')].append((nm.get(n,n),w,q))
for z,rows in sorted(by.items()):
    print(f"{z}: bosses {len(rows)}, Reals per full clear ~{sum(q/w for _,w,q in rows):.1f}; "+", ".join(f"{a} {q}/{w}" for a,w,q in rows))
