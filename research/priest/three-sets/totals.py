from lib import *
import collections
def tot(ids,extra=None):
    t=collections.Counter()
    for x in ids:
        s,_=stats(IT[x]); t.update(s)
    if extra: t.update(extra)
    return dict(t)
holy=[260212,18723,22234,13386,13346,13958,12554,18327,18386,13282,16058,272407,18471,272439,13360,15805,22254]  # preraid-path set (Royal Seal holy variant 18469?)
holy[12]=18469
pvp=[272649,18723,272650,19526,272634,273450,272619,275437,272663,272611,16058,272407,274444,20072,13360,15805,22408]
shadow=[22267,22403,18681,272411,280057,254067,13253,11662,22342,11822,12545,22433,13968,270225,18372,18316,22408]
satin=[272562,22403,272565,19085,272564,272567,272569,272566,272563,272568,22433,17045,274444,272438,20220,22408]
print('holy',tot(holy,{'heal':18,'dmg':18}))   # Devout? no: no set at 60; leave
print('pvp ',tot(pvp,{'Sta':20,'heal':44,'dmg':15}))
print('shad',tot(shadow))
print('satin',tot(satin,{'Sta':20,'heal':23,'dmg':23}))
