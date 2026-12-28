import json,glob,os,re,collections,sys
eg="/tmp/eg";db=json.load(open('/tmp/dp/db.json'))
def load(n):
    for b in sorted(glob.glob(f"{eg}/data/wowf/1.*")):
        p=f"{b}/{n}.json"
        if os.path.exists(p): yield os.path.basename(b),json.load(open(p))
enc2npc=collections.defaultdict(set)
for _,d in load("encounters"):
    for e,v in d["encounters"].items():
        for n in v.get("bosses",[]): enc2npc[e].add(str(n))
grp=collections.defaultdict(lambda:[0,collections.Counter()]);rolls=collections.defaultdict(lambda:[0,collections.Counter()])
objs=collections.defaultdict(lambda:[0,collections.Counter()])
for _,d in load("loot"):
    for k,s in d["sources"].items():
        parts=k.split("|")
        if any(p.startswith("spell:") for p in parts): continue
        if parts[0].startswith("npc:"):
            g=grp[parts[0][4:]]
        else:
            g=objs[parts[0]]
        g[0]+=s["windows"]
        for i,v in s.get("items",{}).items(): g[1][i]+=v["drops"]
    for k,v in d.get("rolls",{}).items():
        e,t=re.match(r"encounter:(\d+)\|threshold:(\d+)",k).groups()
        if t not in("2","3"): continue
        for n in enc2npc.get(e,()):
            r=rolls[n]; r[0]+=v["kills"]+v["unconfirmed"]
            for i,x in v.get("items",{}).items(): r[1][i]+=x["drops"]
items={i['id']:i for i in db['items']}
ids=[int(x) for x in sys.argv[1:]]
for i in ids:
    srcs=[s['drop'] for s in items.get(i,{}).get('sources',[]) if 'drop' in s]
    out=[]
    for s in srcs:
        n=str(s.get('npcId'))
        for lab,t in (("rolls",rolls),("loot",grp)):
            k,c=t[n][0],t[n][1][str(i)]
            if k: out.append(f"{lab} npc{n} {c}/{k}")
    for o,(k,c) in objs.items():
        if c[str(i)]: out.append(f"obj {o} {c[str(i)]}/{k}")
    print(i,items.get(i,{}).get('name'),"; ".join(out))
