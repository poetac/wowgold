import json,re,sys,urllib.request,time
out={}
for a in sys.argv[1:]:
    i=int(a)
    try:
        d=json.load(urllib.request.urlopen(f"https://nether.wowhead.com/forever/tooltip/item/{i}",timeout=20))
        t=re.sub(r'<[^>]+>',' ',d['tooltip']);t=re.sub(r'\s+',' ',t)
        m=re.search(r'Dropped by: (.*?) Drop Chance: ([\d.]+)%',t)
        out[i]=dict(name=d['name'],src=m.group(1) if m else None,pct=float(m.group(2)) if m else None,t=t)
    except Exception as e: out[i]=dict(err=str(e))
    time.sleep(0.3)
json.dump(out,open('/tmp/tt/tt.json','w'),indent=1)
for i,v in out.items(): print(i,v.get('name'),'|',v.get('src'),v.get('pct'),'|',(v.get('t') or v.get('err',''))[:330])
