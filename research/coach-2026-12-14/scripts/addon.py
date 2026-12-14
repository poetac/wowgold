import sys, json, collections, datetime as dt
sys.path.insert(0,'/home/user/wowgold/src')
from wowgold import luaparse
txt=open('/tmp/datastore/sync/acct-ccecbd46/WowGold.lua',encoding='utf-8').read()
db=luaparse.parse_savedvariables(txt)['WowGoldDB']
print(list(db.keys()))
for k in ['money','moneyAt','chars','professions','cooldowns','login','sessionStart','writtenAt']:
    v=db.get(k); print(k, json.dumps(v)[:600] if v is not None else None)
log=db['log']
print(len(log))
def md(t): return (dt.datetime.utcfromtimestamp(t)-dt.timedelta(hours=10)).date().isoformat()
c=collections.Counter((md(e['t']),e.get('e')) for e in log if 't' in e)
for k in sorted(c): print(k,c[k])
for ev in ['buy','won','sold','posted','catch']:
    ex=[e for e in log if e.get('e')==ev][:1]
    print(ev, {k:v for k,v in ex[0].items() if k not in ('c',)} if ex else None)
inc=collections.defaultdict(int); spend=collections.defaultdict(int); byitem=collections.Counter()
for e in log:
    d=md(e['t'])
    if e.get('e')=='sold': inc[d]+=e.get('net',0); byitem[e.get('name')]+=e.get('net',0)
    if e.get('e') in ('buy',): spend[d]+=e.get('total',0) or 0
print('day sold_net_g buy_total_g')
for d in sorted(set(inc)|set(spend)): print(d, round(inc[d]/1e4,2), round(spend[d]/1e4,2))
print('total sold net g', sum(inc.values())/1e4, 'total buy g', sum(spend.values())/1e4)
print('top sold items (g):', [(k, round(v/1e4,1)) for k,v in byitem.most_common(15)])
ch=db['chars']
for n,c in ch.items():
    print('char', c.get('class'), c.get('level'), c.get('money'), c.get('professions'), json.dumps(c.get('cooldowns'))[:300])
