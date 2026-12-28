import json,glob,os,sys,re
Q={};before={}
for b in sorted(glob.glob("/tmp/eg/data/wowf/1.*")):
    p=b+"/quests.enUS.json"
    if os.path.exists(p): Q.update(json.load(open(p))["quests"])
    p=b+"/quest_prerequisites.json"
    if os.path.exists(p):
        for k,e in json.load(open(p))["quests"].items():
            s=set(e["before"]); before[k]=s if k not in before else before[k]&s
pat=sys.argv[1]
for k,q in Q.items():
    if re.search(pat,q.get("title",""),re.I) or k in sys.argv[2:]:
        r=q.get("rewards",{})
        print(k,q["title"],"lvl",q.get("level"),"min",q.get("minLevel"),"zone",q.get("zoneAreaId"),"startItem",q.get("startItemId"),
              "choices",[c["itemId"] for c in r.get("choices",[])],"items",[c["itemId"] for c in r.get("items",[])])
        bb=before.get(k)
        if bb is not None: print("   before:",sorted((x,Q.get(x,{}).get("title")) for x in bb)[:30])
        print("   obj:",(q.get("objectivesText") or "")[:250].replace("\n"," "))
