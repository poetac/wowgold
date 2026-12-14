from summ import *
d=D(); n2i=name2id()
CK=['2026-11-28','2026-12-01','2026-12-05','2026-12-08','2026-12-09','2026-12-10','2026-12-11','2026-12-12','2026-12-13']
for nm in ['Major Mana Potion','Greater Mageblood Elixir','Flask of Distilled Wisdom',"Greater Cleric's Elixir",'Mooncloth','Felcloth','Large Brilliant Shard','Greater Eternal Essence','Illusion Dust','Dream Dust','Greater Nether Essence']:
    x=d[(d.item==n2i[nm.lower()])&(d.house==114)].set_index('day')
    print(f'{nm:28s}', ' '.join(f'{x.min_med.get(k,np.nan)/1e4:7.2f}' for k in CK))
import json
L=[json.loads(l) for l in open('/tmp/datastore/learn/shopping/2026-12.jsonl')]
for e in L: print(e['day'], e.get('call'), 'last', round(e['last']/1e4,2), 'best', round(e['best']/1e4,2), e.get('best_day'), 'hi', round(e['hi']/1e4,2), e.get('id', ''), len(e['lines']))
