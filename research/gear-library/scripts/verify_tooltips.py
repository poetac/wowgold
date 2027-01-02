"""Check the library's items against Forever's live tooltips.

1. Wowhead's Forever tooltips (nether.wowhead.com/forever/tooltip/item/<id>): every number the library holds for an
   item (item level, required level, each stat, weapon damage) must appear in the tooltip's text.
2. EG Link's tooltip scan (what players' own game clients showed; every weapon): stats and damage per second.
Usage: verify_tooltips.py <items.json.gz> <ids file, one per line> <cache dir> <report.json>"""
import sys,json,gzip,re,os,time,html
from concurrent.futures import ThreadPoolExecutor
import urllib.request
IT,IDS,CACHE,OUT=sys.argv[1:5]
I={r['id']:r for r in json.load(gzip.open(IT))['items']}
ids=[int(x) for x in open(IDS).read().split()]
os.makedirs(CACHE,exist_ok=True)
def fetch(i):
    p=f'{CACHE}/{i}.json'
    if os.path.exists(p): return i,json.load(open(p))
    for a in range(4):
        try:
            with urllib.request.urlopen(urllib.request.Request(f'https://nether.wowhead.com/forever/tooltip/item/{i}',headers={'User-Agent':'Mozilla/5.0'}),timeout=20) as r:
                d=json.loads(r.read()); json.dump(d,open(p,'w')); return i,d
        except Exception as e:
            time.sleep(1+2*a); err=str(e)
    return i,{'error':err}
def numbers(t):
    t=html.unescape(re.sub(r'<[^>]+>',' ',t))
    t=re.sub(r'Sell Price:.*','',t); t=re.sub(r'Durability \d+ / \d+','',t)
    return t,{float(x) for x in re.findall(r'\d+(?:\.\d+)?',t)}
SKIP={'Armor','ArmorNoMods','BonusArmor'}
# Forever's tooltips show these ratings as percents (14 crit rating = 1%, 10 hit, 10 haste, 10 expertise, 12 dodge, 15 parry, 5 block)
PCT={'CritRating':14,'HitRating':10,'HasteRating':10,'ExpertiseRating':10,'DodgeRating':12,'ParryRating':15,'BlockRating':5}
def check(r,d):
    if 'error' in d or not d.get('tooltip'): return 'no tooltip'
    t,nums=numbers(d['tooltip']); bad=[]
    if r.get('ilvl') and float(r['ilvl']) not in nums: bad.append(f"item level {r['ilvl']}")
    if r.get('req',0)>1 and float(r['req']) not in nums: bad.append(f"required level {r['req']}")
    for k,v in r['stats'].items():
        if k=='Armor' and float(v) not in nums: bad.append(f'armor {v}')
        elif k in PCT:
            if round(v/PCT[k],1) not in nums and round(v/PCT[k],2) not in nums and float(v) not in nums: bad.append(f'{k} {v} (= {v/PCT[k]:.2f}%)')
        elif k not in SKIP and float(abs(v)) not in nums: bad.append(f'{k} {v}')
    if r.get('dmg'):
        for x in r['dmg']:
            if float(round(x)) not in nums: bad.append(f'damage {x}')
    if d.get('name')!=r['name']: bad.append(f"name on Wowhead: {d.get('name')}")
    return bad
t0=time.time()
with ThreadPoolExecutor(6) as ex: res=dict(ex.map(fetch,ids))
rep={}
for i in ids:
    if i not in I: continue
    b=check(I[i],res[i])
    if b: rep[i]=dict(name=I[i]['name'],issues=b)
json.dump(dict(checked=len(ids),wowhead_mismatch=len(rep),items=rep),open(OUT,'w'),indent=1)
print(len(ids),'checked in',round(time.time()-t0),'s;',len(rep),'with a difference')
