import math,random
# (item, dungeon/boss, pct, points gain over what he wears or will wear then)
T=[("Embrace of the Wind Serpent","ST Shade of Hakkar",1.93),("Dragon's Eye","ST Eranikus",28.75),
("Senior Designer's Pantaloons","BRD Fineous",21.39),("Mantle of Lost Hope","BRD Roccor",22.24),("Burst of Knowledge","BRD Flamelash",23.92),
("Second Wind","BRD Argelmach",22.03),("Emperor's Seal of Healing","BRD Emperor",18.23),("Hands of the Exalted Herald","BRD Moira",22.05),("Verek's Loyal Wraps","BRD Verek (rare)",29.71),
("Whipvine Cord","DME Alzzin",16.81),("Quel'dorai Channeling Rod","DME Lethtendris",23.56),
("Ogreseer Tower Boots","LBRS Magus",29.64),("Rosewine Circle","LBRS Urok",23.68),
("Padre's Trousers","DMW Illyanna",21.15),("Boots of the Full Moon","DMN Kromcrush",23.53),
("Archivist Cape of Healing","Strat Galford",18.81),("Gift of the Elven Magi","Strat Dathrohan",17.22),("Mantle of the Scarlet Crusade","Strat Willey",16.58),
("Animated Chain Necklace","Strat Ramstein",10.91),("Robes of the Exalted","Strat Baron",14.14),("Band of Mending","Strat Dathrohan",2.0)]
for n,b,p in T:
    q=p/100; e=1/q; n75=math.ceil(math.log(0.25)/math.log(1-q)); n50=math.ceil(math.log(0.5)/math.log(1-q))
    print(f"{n:30} {b:22} {p:5.1f}%  mean {e:5.1f}  half {n50:3}  3-in-4 {n75:3}")
def allof(ps,N=200000):
    r=[]
    for _ in range(N):
        k=0; got=[False]*len(ps)
        while not all(got):
            k+=1
            for i,p in enumerate(ps):
                if not got[i] and random.random()<p: got[i]=True
        r.append(k)
    r.sort(); return sum(r)/N, r[N//2], r[int(N*.75)]
print("BRD Fineous+Moira+Emperor", allof([.2139,.2205,.1823]))
print("BRD +Flamelash+Argelmach", allof([.2139,.2205,.1823,.2392,.2203]))
print("Strat UD Ramstein+Baron", allof([.1091,.1414]))
print("Strat Live Galford+Dathrohan", allof([.1881,.1722]))
print("LBRS Magus+Urok", allof([.2964,.2368]))
