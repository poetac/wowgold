"""Cheapest expected Tailoring path on house 114 from Forever's recipe colours (Wowhead) and Dec 11-13 prices."""
import json, sys, collections
import os
HERE=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,HERE)
DS=os.environ.get('WOWGOLD_DATA','/tmp/datastore')   # a copy of the data branch
OUT=os.environ.get('TL_OUT','/tmp/tl')                  # scratch: the priced window
os.makedirs(OUT,exist_ok=True)
sys.path.insert(0,os.path.join(HERE,'..','..','coach-2026-12-14','scripts'))
from common import meta
M=meta()
AH={int(k):v for k,v in json.load(open(os.path.join(OUT,'ah114.json'))).items()}
VB={int(k):v for k,v in json.load(open(DS+'/static/vendor_prices.json')).items()}
VS={}
for l in open(DS+'/static/client/items.jsonl'):   # Forever's client table (wago.tools), newest build wins
    x=json.loads(l)
    if 's' in x: VS[x['id']]=x['s']
for k,v in json.load(open(DS+'/static/vendor_sell_client.json')).items(): VS[int(k)]=v['sell']   # seen in his client
CLIENT_IL={}
for l in open(DS+'/static/client/items.jsonl'):
    x=json.loads(l)
    if 'il' in x: CLIENT_IL[x['id']]=(x['il'],x.get('q'))
CUT=0.95
R=[]
for l in open(os.path.join(HERE,'..','data','forever_tailoring_recipes.txt')):
    if l.startswith('#') or not l.strip(): continue
    sp,nm,col,cr,rg,src,tc=l.strip().split('|')
    o,y,g,gr=map(int,col.split('/'))
    R.append(dict(spell=int(sp),name=nm,o=o,y=y,g=g,grey=gr,creates=int(cr),
        reag=[(int(a.split('x')[0]),int(a.split('x')[1])) for a in rg.split()],src=src,tc=int(tc)))
BOLT={2996:(2589,2),2997:(2592,3),4305:(4306,4),4339:(4338,5),14048:(14047,5)}
def unit(i, held=None):
    """copper each to obtain: vendor if sold by an NPC, else AH low; bolts at min(AH bolt, cloth x k)."""
    c=[]
    if i in VB: c.append(VB[i])
    if i in AH: c.append(AH[i]['p'])
    if i in BOLT:
        cl,k=BOLT[i]; cc=unit(cl)
        if cc is not None: c.append(cc*k)
    return min(c) if c else None
# disenchant (Classic table, armour; UNVERIFIED on Forever): ilvl band -> [(item, avg qty, chance)]
DE=[(15,[(10940,1.5,.8),(10938,1.5,.2)]),(20,[(10940,2.5,.75),(10939,1.5,.2),(10978,1,.05)]),
    (25,[(10940,5,.75),(10998,1.5,.15),(10978,1,.1)]),(30,[(11083,1.5,.75),(11082,1.5,.2),(11084,1,.05)]),
    (35,[(11083,3.5,.75),(11134,1.5,.2),(11138,1,.05)]),(40,[(11137,1.5,.75),(11135,1.5,.2),(11139,1,.05)]),
    (45,[(11137,3.5,.75),(11174,1.5,.2),(11177,1,.05)]),(50,[(11176,1.5,.75),(11175,1.5,.2),(11178,1,.05)]),
    (55,[(11176,3.5,.75),(16202,1.5,.2),(14343,1,.05)]),(60,[(16204,1.5,.75),(16203,1.5,.2),(14344,1,.05)]),
    (65,[(16204,3.5,.75),(16203,2.5,.2),(14344,1,.05)])]
DESKILL=[(20,1),(25,25),(30,50),(35,75),(40,100),(45,125),(50,150),(55,175),(60,200),(65,225)]
DEOBS={int(k):v for k,v in json.load(open(os.path.join(HERE,'..','data','forever_disenchant_observed.json'))).items()}  # Wowhead Forever disenchant counts
def de_value(item, sale=True):
    if item in DEOBS:
        il=CLIENT_IL.get(item,(M.get(item,{}).get('level') or 0,2))[0]
        sk=next((s for t,s in DESKILL if il<=t),225)
        return sum(ch*q*(AH.get(i,{}).get('p') or 0)*(CUT if sale else 1) for i,ch,q,_ in DEOBS[item]), sk
    m=M.get(item,{})
    il,q=CLIENT_IL.get(item,(m.get('level') or 0, 2 if m.get('quality')=='UNCOMMON' else 1))
    if q!=2 or not m.get('equippable', True): return 0.0, None
    for top,tab in DE:
        if il<=top:
            v=sum(q*ch*(AH.get(i,{}).get('p') or 0)*(CUT if sale else 1) for i,q,ch in tab)
            sk=next(s for t,s in DESKILL if il<=t)
            return v, sk
    return 0.0,None
def salvage(item, mode):
    vs=VS.get(item,0) or 0
    if mode=='vendor': return vs
    if mode=='de':
        v,_=de_value(item); return max(vs,v)
    return 0
def craft_cost(r):
    t=0; miss=[]
    for i,q in r['reag']:
        u=unit(i)
        if u is None: miss.append(i); u=0
        t+=u*q
    return t, miss
def chance(r,s):
    if s<r['o']: return 0
    if s<r['y']: return 1.0
    if s>=r['grey']: return 0
    return (r['grey']-s)/(r['grey']-r['y'])
PER_CRAFT=50  # copper: time to buy, click and sell one craft (about 5 s at ~3g an hour)
COOLDOWN={'Mooncloth'}
EXCLUDE=tuple(x for x in os.environ.get('TL_EXCLUDE','').split(',') if x)   # e.g. TL_EXCLUDE='Azure Silk Cloak'
def route(start, end, mode='vendor', allow=('6','5'), exclude=(), bolt_free=True, min_p=0.0):
    exclude=tuple(exclude)+EXCLUDE
    steps=[]
    for s in range(start,end):
        best=None
        for r in R:
            if r['src'] not in allow or r['name'] in exclude or r['name'] in COOLDOWN: continue
            p=chance(r,s)
            if p<=0 or p<min_p: continue
            c,miss=craft_cost(r)
            if r['creates'] in BOLT and bolt_free: net=0.0   # bolts get used by the next steps
            else: net=c-salvage(r['creates'],mode)
            e=(net+PER_CRAFT)/p
            if best is None or e<best[0]: best=(e,r,p,c)
        steps.append((s,best))
    return steps
def summarize(steps, mode):
    seg=[]; 
    for s,(e,r,p,c) in steps:
        if seg and seg[-1]['r'] is r: seg[-1]['to']=s+1; seg[-1]['crafts']+=1/p; seg[-1]['cost']+=e
        else: seg.append(dict(r=r,frm=s,to=s+1,crafts=1/p,cost=e))
    return seg
def totals(seg, mode):
    need=collections.Counter(); made=collections.Counter(); back=0; tc=0; seen=set()
    for x in seg:
        r=x['r']; n=x['crafts']
        if r['spell'] not in seen: tc+=r['tc']; seen.add(r['spell'])
        if r['creates'] in BOLT: made[r['creates']]+=n
        else: back+=salvage(r['creates'],mode)*n
        for i,q in r['reag']: need[i]+=q*n
    # bolts crafted for points are used first; the rest of the bolt demand is bought as cloth (or bolts if cheaper)
    buy=collections.Counter()
    for i,q in need.items():
        if i in BOLT:
            rest=max(0,q-made[i]); cl,k=BOLT[i]; buy[cl]+=made[i]*k
            if rest: buy[i if (AH.get(i,{}).get('p',9e9) < (unit(cl) or 9e9)*k) else cl]+=rest*(1 if AH.get(i,{}).get('p',9e9) < (unit(cl) or 9e9)*k else k)
        else: buy[i]+=q
    for b,n in made.items():
        if need[b]<n: buy[BOLT[b][0]]+=0  # surplus bolts already counted above
    cost=sum(unit(i)*q for i,q in buy.items() if unit(i) is not None)
    return dict(buy=buy,cost=cost,back=back,tc=tc)
def show(start,end,mode='vendor',allow=('6','5'),exclude=(),min_p=0.0,quiet=False):
    seg=summarize(route(start,end,mode,allow,exclude,min_p=min_p),mode)
    if not quiet:
        for x in seg:
            r=x['r']; c,miss=craft_cost(r)
            sv=0 if r['creates'] in BOLT else salvage(r['creates'],mode)
            print(f"{x['frm']:>3}-{x['to']:<3} {r['name']:<32} crafts {x['crafts']:5.1f}  mats {c/1e4:6.3f}g  back {sv/1e4:5.3f}g  {'MISSING '+str(miss) if miss else ''}")
    t=totals(seg,mode)
    if not quiet:
        print(f"bought {t['cost']/1e4:.1f}g  back {t['back']/1e4:.1f}g  net {(t['cost']-t['back'])/1e4:.1f}g  training {t['tc']/1e4:.2f}g  crafts {sum(x['crafts'] for x in seg):.0f}")
        for i,q in sorted(t['buy'].items(), key=lambda kv:-(unit(kv[0]) or 0)*kv[1])[:14]:
            print(f"   {M.get(i,{}).get('name',i):<26} {q:7.0f}  @{(unit(i) or 0)/1e4:.4f}g = {(unit(i) or 0)*q/1e4:6.2f}g  listed {AH.get(i,{}).get('qty')}")
    return seg,t
if __name__=='__main__':
    a=sys.argv; show(int(a[1]),int(a[2]),a[3] if len(a)>3 else 'vendor',tuple(a[4].split(',')) if len(a)>4 else ('6','5'),min_p=float(a[5]) if len(a)>5 else 0.0)
