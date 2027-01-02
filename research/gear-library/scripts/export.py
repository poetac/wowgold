"""Harness rankings (out/rankall/<spec>.json) -> library/gear/bis/<spec>.json.gz + a readable <spec>.md, and the stat
weights -> library/gear/weights.json. Usage: export.py <harness dir> <library/gear dir>"""
import sys,json,gzip,glob,os
sys.path.insert(0,os.path.join(os.path.dirname(__file__),'..','..','..','src'))
H,LIBD=sys.argv[1:3]
from wowgold import bis
os.makedirs(LIBD+'/bis',exist_ok=True)
W={}
for f in sorted(glob.glob(H+'/out/weights_*.json')): W.update(json.load(open(f)))
json.dump({s:{L:{k:v for k,v in e.items() if k in('w','mh','oh','ranged','caps','src','note','ci','dps')} for L,e in v.items()} for s,v in W.items()},open(LIBD+'/weights.json','w'),indent=0,sort_keys=True)
KEYS=['Head','Neck','Shoulder','Back','Chest','Wrist','Hands','Waist','Legs','Feet','Finger','Trinket','Two-hand','Main hand','Off hand','Held off-hand','Shield','Ranged','Relic']
for f in sorted(glob.glob(H+'/out/rankall/*.json')):
    spec=os.path.basename(f)[:-5]; d=json.load(open(f))
    with gzip.open(f'{LIBD}/bis/{spec}.json.gz','wt') as g: json.dump(d,g,separators=(',',':'))
bis.spec_data.cache_clear()
def short(r,side):
    return bis.source_text(r,side,limit=1)
for spec in bis.specs():
    d=bis.spec_data(spec); o=[f"# {d['label']} ({d['cls']}): best gear by level\n",
      f"Scores are {d['ref']} points at that level (the Forever simulator's stat worths, Dec 26, 2026). Every source counts: "
      "drops, quests, crafting, reputation, vendors, PvP and the auction house. Horde side; `wowgold bis "
      f"{spec.replace('_',' ')} --level N --side alliance` for the other. What each slot's list and each number mean: "
      "library/gear/README.md. ⚠ marks a piece to check first: an effect the score leaves out, a rare or unmeasured drop, a "
      "battleground vendor, a recipe nobody has found (`wowgold bis ... --level N` prints the reason).\n"]
    prev={}
    for L in range(d['start'],61):
        lo=bis.loadout(spec,L,'Horde'); cur={}
        for r in lo['rows']: cur.setdefault(r['slot'],[]).append(r)
        full=L in(10,20,30,40,50,60) or L==d['start']
        ch=[]
        for s in KEYS:
            a=[x['name'] for x in cur.get(s,[])]; b=[x['name'] for x in prev.get(s,[])]
            if a!=b: ch.append(s)
        if full:
            o.append(f"\n## Level {L}: whole set (total {lo['total']})\n\n| Slot | Piece | Score | How to get it |\n|---|---|---:|---|")
            for s in KEYS:
                for x in cur.get(s,[]):
                    fl=(' ⚠ '+'; '.join(x['flags'])) if x['flags'] else ''
                    o.append(f"| {s} | {x['name']} | {x['score']} | {x['source'][:110]}{' ['+x['needs']+']' if x['needs'] else ''}{fl} |")
            for st in lo['active_sets']:
                op=[p[0][:70] for p in st[4] if isinstance(p,list) and p[1] in('open','vs','biome')]
                sim=any(isinstance(p,list) and p[1]=='sim' for p in st[4])
                o.append(f"\nSet bonus {'simulated' if sim else 'counted'}: {st[1]}, {st[2]} pieces (+{st[3]})"+(f"; ⚠ not scored: {'; '.join(op)}" if op else ""))
        elif ch:
            o.append(f"\n**Level {L}** (total {lo['total']}): " + "; ".join(f"{s}: {' + '.join(x['name']+(' ⚠' if x['flags'] else '') for x in cur.get(s,[]))} ({cur[s][0]['source'][:70]})" for s in ch if cur.get(s)))
        prev=cur
    open(f'{LIBD}/bis/{spec}.md','w',encoding='utf-8').write('\n'.join(o)+'\n')
print(len(bis.specs()),'builds exported')
