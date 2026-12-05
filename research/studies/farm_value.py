#!/usr/bin/env python3
"""What to gather or farm, ranked by gold an hour on one house, from that house's own prices and sales.

A gathered unit is worth what it nets when he sells it, not the lowest listing on the screen: the 5% cut comes off,
a unit the market does not take in a day goes back to a merchant with its deposit lost, and the more he brings the
further the low sinks. `item_value` is that sum for one good and one day's haul; `market_stats` reads, from the
hourly rows (`h<house>_<day>.csv.gz` of the archive releases, or the data branch's `hourly/<house>/`), the three
numbers it needs: the usual low (median hourly lowest listing over the last `hours`), the units a day the book loses
at its front (`sold_lo`, whole listings gone from the cheapest end, sold or cancelled; `sold_sure`, units taken from a
listing still there, the floor) and the depth at the low (`d5`, units within 5% of it).

An activity is a rate (casts, nodes or kills an hour: each a stated assumption with its source; his own loot and
catch logs replace them once they exist, farming.yield_stats / catch_stats) times what one cast, node or kill holds.
Fishing waters and their catch tables are read from config/gathering.yaml; the landing share at his skill is
farming._landing. Cooking compares a raw good against its cooked form per raw unit, with merchant-bought reagents at
the merchant's price (static/vendor_prices.json), limited to the recipes he knows (--inventory) and BUYABLE. Several
level-35 dishes sell to a merchant for 3s (his client reported Jungle Stew, Carrion Surprise and Monster Omelet at
300c; Heavy Crocolisk Stew per wowhead's Forever tooltip): that is a floor under the meat with no auction risk.

Every rate, drop share and absorption multiple is an assumption with a range; the ranking moves with them. What
the house's data fixes is the price side. Derived numbers only: the script prints a table and writes nothing into
the repository. No outside prices.

Run:  python research/studies/farm_value.py --arch /tmp/arch --hourly datastore/hourly/114 --static datastore/static \
          --house 114 --skills Herbalism=150,Skinning=245,Fishing=242,Cooking=289 --level 38 \
          --inventory datastore/ledger/inventory.json --char <name>
"""
from __future__ import annotations

import argparse
import json
import math
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
CUT = 0.05
DEPOSIT_RATE = {2: 0.05, 8: 0.20, 24: 0.60}     # wowgold.plan.DEPOSIT_RATE (Classic's rule, matched his deposit mails)


def item_value(low: float | None, vendor: float, sold_per_day: float, qty: float, *, share: float = 0.5,
               impact: float = 0.10, cut: float = CUT, hours: int = 24) -> dict:
    """What `qty` units of one good, brought to the auction house in one day, net in copper.

    low           the usual lowest listing (copper a unit); None or 0: no market, everything to a merchant
    vendor        what a merchant pays for one
    sold_per_day  units the house takes a day at its front
    share         the part of those he gets: he posts at the low and buyers take the newest listing at a price first,
                  but other sellers post after him (0.5 assumed; 1.0 is "every buyer of the day is his")
    impact        how far the low sinks when he alone brings a full day's sales (0.10: assumed, not measured); the
                  price he gets is low * (1 - impact * min(1, qty / sold_per_day))
    hours         the listing's duration: its deposit (rate x vendor price a unit) is lost on what does not sell

    What the market does not take in a day is sold to a merchant after one expired listing. If a merchant pays more
    than the auction house nets, everything goes to the merchant.
    Returns: price (the unit price he posts at), to_ah, to_vendor, deposit_lost, net (total) and per_unit."""
    qty = max(0.0, float(qty))
    vendor = max(0.0, float(vendor or 0))
    if qty == 0:
        return {"price": low, "to_ah": 0.0, "to_vendor": 0.0, "deposit_lost": 0.0, "net": 0.0, "per_unit": 0.0}
    sold = max(0.0, float(sold_per_day or 0))
    price = 0.0
    if low and low > 0 and sold > 0:
        price = float(low) * (1 - impact * min(1.0, qty / sold))
    if price * (1 - cut) <= vendor:
        net = qty * vendor
        return {"price": price or None, "to_ah": 0.0, "to_vendor": qty, "deposit_lost": 0.0, "net": net,
                "per_unit": net / qty}
    to_ah = min(qty, share * sold)
    rest = qty - to_ah
    dep = rest * vendor * DEPOSIT_RATE[hours]
    net = to_ah * price * (1 - cut) + rest * vendor - dep
    return {"price": price, "to_ah": to_ah, "to_vendor": rest, "deposit_lost": dep, "net": net, "per_unit": net / qty}


def read_hourly(arch: Path | None, hourly: Path | None, house: int) -> pd.DataFrame:
    """Every hourly row of one house: the archive's market-day files and the data branch's calendar-day files
    (a timestamp in both counts once)."""
    frames = []
    if arch:
        frames += [pd.read_csv(f) for f in sorted(Path(arch).glob(f"h{house}_*.csv.gz"))]
    if hourly:
        frames += [pd.read_csv(f) for f in sorted(Path(hourly).rglob("*.csv"))]
    if not frames:
        raise SystemExit("no hourly rows found")
    df = pd.concat(frames, ignore_index=True)
    df = df.drop_duplicates(["ts", "item"], keep="last")
    df["ts"] = pd.to_datetime(df["ts"], utc=True)
    return df


def market_stats(df: pd.DataFrame, hours: int = 48) -> pd.DataFrame:
    """Per item: low (median hourly lowest listing over the last `hours` of the data), last (the latest lowest),
    depth (median units within 5% of the low), and units a day leaving the front of the book (sure / lo / hi), each
    a median over market days (a day starts 10:00 UTC) scaled to 24 hours by the hours its snapshots cover."""
    end = df["ts"].max()
    recent = df[df["ts"] > end - pd.Timedelta(hours=hours)]
    g = recent.groupby("item")
    out = pd.DataFrame({"low": g["min"].median(), "depth": g["d5"].median()})
    out["last"] = df.sort_values("ts").groupby("item")["min"].last()
    day = (df["ts"] - pd.Timedelta(hours=10)).dt.date
    cov = df.assign(day=day).groupby(["item", "day"]).agg(gap=("gap_h", "sum"), sure=("sold_sure", "sum"),
                                                          lo=("sold_lo", "sum"), hi=("sold_hi", "sum"))
    cov = cov[cov["gap"] >= 12]                              # a day with half its hours or more
    for c in ("sure", "lo", "hi"):
        out[c] = (cov[c] * 24 / cov["gap"].clip(upper=24)).groupby("item").median()
    out["days"] = cov.groupby("item").size()
    return out


# --- activities -------------------------------------------------------------------------------------------------
# Rates an hour are (low, high) ASSUMPTIONS, on foot at level 37-40 without a mount; replace them with his loot log.
#  nodes:  15-30 herb nodes an hour on foot in a 30-45 zone (config/gathering.yaml assumes 30, an estimate); a drop
#          below is units a node, i.e. herbs a node (1.5-2.5; Classic: 1-3) times that herb's share of the nodes.
#  kills:  40-60 beasts or humanoids an hour, about a minute a kill with drinking and skinning, two levels under him.
#  casts:  120-180 an hour (20-30 seconds a cast); the red team's floor from his November posts is 46-100 fish a day.
# Drops a kill (Classic tables as published on wowhead/warcraft.wiki.gg; Forever is said to keep them): ranges.
# Absorption: `sold_lo` counts cancelled-and-reposted listings too (Heavy Leather: 26,000-41,000 units a day "gone"
# while 6,500-10,000 stand listed), so it is no measure of demand. The floor is `sold_sure`; the swarm's red team put
# an hour's true sales at about 4.4x the certain units (Nov 29): the low end uses 1x, the high end ABSORB_X.
ABSORB_X = 4.0
ACTIVITIES = [
    {"name": "Skin STV tigers and panthers (Grom'gol)", "rate": (40, 60), "skill": ("Skinning", 200), "level": 38,
     "drops": {"Heavy Leather": (0.9, 1.2), "Tiger Meat": (0.35, 0.5), "Heavy Hide": (0.02, 0.05),
               "Pristine Hide": (0.02, 0.08)}, "coin": (0, 10), "grey": (15, 40),
     "note": "tigers 31-35 in the north (little XP at 38), panthers 40-41; Tiger Meat -> Jungle Stew (recipe 30s, Nerrist)"},
    {"name": "Skin STV raptors (Grom'gol)", "rate": (40, 60), "skill": ("Skinning", 200), "level": 38,
     "drops": {"Heavy Leather": (0.9, 1.2), "Raptor Flesh": (0.35, 0.5), "Raptor Hide": (0.05, 0.12),
               "Heavy Hide": (0.02, 0.05), "Pristine Hide": (0.02, 0.08)}, "coin": (0, 10), "grey": (15, 40),
     "note": "Lashtail 35-37, Jungle Stalkers 40s: full XP; Raptor Flesh -> Roast Raptor (recipe 50s, Nerrist)"},
    {"name": "Skin Dustwallow beasts (Brackenwall)", "rate": (40, 55), "skill": ("Skinning", 200), "level": 38,
     "drops": {"Heavy Leather": (0.6, 0.9), "Thick Leather": (0.3, 0.6), "Raptor Flesh": (0.15, 0.3),
               "Pristine Hide": (0.02, 0.08)}, "coin": (0, 10), "grey": (15, 45),
     "note": "Bloodfen raptors 35-37, spiders, crocolisks"},
    {"name": "Skin Alterac yetis (Tarren Mill)", "rate": (45, 65), "skill": ("Skinning", 175), "level": 34,
     "drops": {"Heavy Leather": (1.0, 1.3), "Heavy Hide": (0.02, 0.05), "Pristine Hide": (0.02, 0.08)},
     "coin": (0, 10), "grey": (15, 35), "note": "Mountain and Giant Yetis 32-34: fast kills, little XP"},
    {"name": "Skin Tanaris scorpids and turtles (Gadgetzan)", "rate": (35, 50), "skill": ("Skinning", 225), "level": 41,
     "drops": {"Thick Leather": (0.8, 1.1), "Scorpid Scale": (0.1, 0.3), "Turtle Scale": (0.05, 0.15),
               "Turtle Meat": (0.05, 0.15), "Pristine Hide": (0.02, 0.08)}, "coin": (0, 10), "grey": (20, 50),
     "note": "scorpids 40-45 (Scorpid Scale: wowhead's specialty-scales guide), turtles 42-43 on the east coast; at 40+"},
    {"name": "Kill Arathi humanoids (Hammerfall)", "rate": (40, 55), "skill": None, "level": 38,
     "drops": {"Mageweave Cloth": (0.25, 0.45), "Silk Cloth": (0.1, 0.3)}, "coin": (40, 90), "grey": (25, 60),
     "green": (0.01, 0.02), "note": "Syndicate, Witherbark, Boulderfist 33-39: cloth, coin, greens"},
    {"name": "Kill Desolace centaurs (Shadowprey)", "rate": (40, 55), "skill": None, "level": 38,
     "drops": {"Mageweave Cloth": (0.25, 0.45), "Silk Cloth": (0.1, 0.25)}, "coin": (40, 90), "grey": (25, 60),
     "green": (0.01, 0.02), "note": "Magram and Gelkis 33-40"},
    {"name": "Herb Desolace (Shadowprey)", "rate": (15, 30), "skill": ("Herbalism", 120), "level": 38,
     "drops": {"Grave Moss": (0.3, 0.6), "Kingsblood": (0.4, 0.6), "Wild Steelbloom": (0.3, 0.6)},
     "note": "Grave Moss around the Kodo Graveyard; open ground"},
    {"name": "Herb Arathi (Hammerfall)", "rate": (15, 30), "skill": ("Herbalism", 150), "level": 38,
     "drops": {"Liferoot": (0.3, 0.5), "Kingsblood": (0.4, 0.7), "Wild Steelbloom": (0.3, 0.6), "Rosecap": (0.01, 0.06)},
     "note": "Liferoot along the rivers; Fadeleaf, Goldthorn, Khadgar's Whisker need 160-185"},
    {"name": "Herb STV (Grom'gol)", "rate": (15, 30), "skill": ("Herbalism", 150), "level": 38,
     "drops": {"Liferoot": (0.3, 0.5), "Kingsblood": (0.5, 0.8), "Stranglekelp": (0.2, 0.4), "Rosecap": (0.01, 0.06)},
     "note": "half its nodes need 160-210"},
    {"name": "Herb Badlands at Herbalism 205 (Kargath)", "rate": (15, 30), "skill": ("Herbalism", 205), "level": 38,
     "drops": {"Firebloom": (0.4, 0.7), "Goldthorn": (0.3, 0.6), "Kingsblood": (0.2, 0.4), "Rosecap": (0.02, 0.08)},
     "note": "Firebloom needs 205; Rosecap from Goldthorn and Firebloom"},
    {"name": "Herb Arathi / STV at Herbalism 185", "rate": (20, 35), "skill": ("Herbalism", 185), "level": 38,
     "drops": {"Liferoot": (0.3, 0.5), "Kingsblood": (0.4, 0.7), "Fadeleaf": (0.3, 0.5), "Goldthorn": (0.3, 0.5),
               "Khadgar's Whisker": (0.2, 0.4), "Rosecap": (0.03, 0.12)},
     "note": "every node in the zone; Rosecap from Liferoot, Fadeleaf, Goldthorn, Khadgar's Whisker"},
    {"name": "Alt under level 26: herb the Barrens (Crossroads)", "rate": (20, 35), "skill": ("Herbalism", 100),
     "level": 10, "max_level": 25, "drops": {"Earthroot": (0.4, 0.6), "Mageroyal": (0.3, 0.5), "Peacebloom": (0.3, 0.5),
                             "Silverleaf": (0.3, 0.5), "Briarthorn": (0.2, 0.4), "Bruiseweed": (0.1, 0.3),
                             "Frilled Lichen": (0.02, 0.12)},
     "note": "Frilled Lichen only to character level 25 (beta forum, accepted Nov 28; unconfirmed): an alt's job"},
]
FISH_RATE = (120, 180)       # casts an hour, see above


def _rng(a, k: int):
    return a[k] if isinstance(a, (tuple, list)) else a


def good_value(name: str, qty: float, stats: pd.DataFrame, ids: dict, vendor: dict, *, share: float = 0.5,
               absorb_x: float = 1.0) -> dict:
    """item_value for a good by name: its usual low, a merchant's price, and `absorb_x` times its certain sales."""
    i = ids.get(name)
    if i is None:
        return {"net": 0.0, "missing": True}
    v = vendor.get(i, 0)
    if i not in stats.index:
        return item_value(None, v, 0, qty)
    r = stats.loc[i]
    sold = float(r["sure"]) * absorb_x if not pd.isna(r["sure"]) else 0.0
    low = float(r["low"]) if not pd.isna(r["low"]) else None
    return item_value(low, v, sold, qty, share=share)


def _haul(drops: dict, units: float, stats, ids, vendor, cooked, k: int, hours_a_day: float) -> tuple[float, dict]:
    """Copper an hour from one hour's drops (`units` events times units an event), each good sold raw or cooked,
    whichever nets more per raw unit."""
    total, parts = 0.0, {}
    for name, per in drops.items():
        q = units * _rng(per, k) * hours_a_day
        v = good_value(name, q, stats, ids, vendor, absorb_x=(1.0, ABSORB_X)[k])
        how = "sell"
        c = cooked.get(name)
        if c and q > 0 and c["per_raw"] * q > v["net"]:
            v, how = {"net": c["per_raw"] * q}, c["dish"]
        elif v.get("to_vendor") and not v.get("to_ah"):
            how = "merchant"
        parts[name] = {"silver": round(v["net"] / hours_a_day / 100, 1), "how": how}
        total += v["net"] / hours_a_day
    return total, parts


def activity_value(act: dict, stats: pd.DataFrame, ids: dict, vendor: dict, cooked: dict, *,
                   hours_a_day: float = 1.0) -> dict:
    """Silver an hour (lo / hi) for one land activity: its drops at the day's haul, plus coin and grey items (copper a
    kill) and greens (5s each, a merchant's price at these levels: a floor). lo pairs the low rate with the low drops
    and the certain sales; hi the high ones."""
    out = {}
    for k, tag in ((0, "lo"), (1, "hi")):
        rate = act["rate"][k]
        total, parts = _haul(act["drops"], rate, stats, ids, vendor, cooked, k, hours_a_day)
        total += rate * (_rng(act.get("coin", 0), k) + _rng(act.get("grey", 0), k) + _rng(act.get("green", 0), k) * 500)
        out[tag] = round(total / 100, 1)
        out["parts_" + tag] = parts
    return out


def fishing_value(water: dict, skill: float, stats, ids, vendor, cooked, *, hours_a_day: float = 1.0) -> dict:
    """Silver an hour (lo / hi) on one water of config/gathering.yaml: casts x the share that lands x its catch table.
    lo lands farming._landing's share (Classic's getaway rule as the repository models it), hi every cast: Forever's
    getaway rate at his skill is not measured."""
    import sys
    sys.path.insert(0, str(ROOT / "src"))
    from wowgold.farming import _landing
    land = _landing(skill, int(water.get("min_skill", 1)), int(water.get("clean_skill", 75)))
    out = {"landing": round(land, 2)}
    if land <= 0:
        return {**out, "lo": 0.0, "hi": 0.0, "parts_lo": {}, "parts_hi": {}}
    for k, tag in ((0, "lo"), (1, "hi")):
        casts = FISH_RATE[k] * (land if k == 0 else 1.0)
        total, parts = _haul(water.get("catch") or {}, casts, stats, ids, vendor, cooked, k, hours_a_day)
        out[tag] = round(total / 100, 1)
        out["parts_" + tag] = parts
    return out


# Recipes a Horde cook at 38 can buy on the way (wow-professions.com's Forever vendor pages, Dec 2): name -> where, cost
BUYABLE = {"Jungle Stew": "Nerrist, Grom'gol: 30s", "Roast Raptor": "Nerrist, Grom'gol, or Ogg'marr, Brackenwall: 50s",
           "Carrion Surprise": "Ogg'marr, Brackenwall: 50s", "Heavy Crocolisk Stew": "Ogg'marr, Brackenwall: 20s",
           "Curiously Tasty Omelet": "Nerrist, Grom'gol: 16s"}


def cooking(recipes: list[dict], stats, names: dict, spices: dict, vendor_sell: dict, *, qty: float = 20,
            allowed: set[str] | None = None) -> dict:
    """Per raw good with a recipe that takes one gathered good (and merchant spices or water): what one raw unit nets
    cooked, the dish valued with item_value at `qty` raw units a day (certain sales only) less the spices. Keyed by
    the raw good's name; the best recipe per good. A dish a merchant buys for more than the raw good nets is a floor
    with no auction risk."""
    out = {}
    for r in recipes:
        if allowed is not None and r.get("crafted_name") not in allowed:
            continue
        reag = r.get("reagents") or []
        raw = [(int(i), q) for i, q in reag if int(i) not in spices]
        if len(raw) != 1 or r.get("crafted_item") is None:
            continue
        rid, rq = raw[0]
        spice = sum(spices[int(i)] * q for i, q in reag if int(i) in spices)
        dish = int(r["crafted_item"])
        n_dish = qty * float(r.get("crafted_qty") or 1) / rq
        if dish in stats.index and not pd.isna(stats.loc[dish]["low"]):
            s = stats.loc[dish]
            v = item_value(float(s["low"]), vendor_sell.get(dish, 0), float(s["sure"]) if not pd.isna(s["sure"]) else 0,
                           n_dish)
        else:
            v = item_value(None, vendor_sell.get(dish, 0), 0, n_dish)
        per_raw = (v["net"] - spice * qty / rq) / qty
        name = names.get(rid)
        if name and (name not in out or per_raw > out[name]["per_raw"]):
            out[name] = {"dish": r.get("crafted_name"), "skill": r.get("skill"), "per_raw": round(per_raw, 1),
                         "makes": float(r.get("crafted_qty") or 1) / rq, "spice": spice / rq,
                         "dish_merchant": vendor_sell.get(dish), "recipe_item": (r.get("recipe_items") or [None])[0]}
    return out


def money(c: float | None) -> str:
    if c is None or (isinstance(c, float) and math.isnan(c)):
        return "-"
    c = int(round(c))
    g, s, cc = c // 10000, (c // 100) % 100, c % 100
    return (f"{g}g " if g else "") + (f"{s}s " if g or s else "") + f"{cc}c"


def load_static(static: Path, stats: pd.DataFrame) -> tuple[dict, dict, dict, dict, list]:
    """ids by name (the id the house trades under), names by id, a merchant's buying price (the game client's own
    report first), a merchant's selling price, and the cooking recipes."""
    ids, names, sell = {}, {}, {}
    for line in open(static / "items.jsonl", encoding="utf-8"):
        d = json.loads(line)
        if d.get("name") and d.get("id"):
            i = int(d["id"])
            if d["name"] not in ids or i in stats.index:
                ids[d["name"]] = i
            names[i] = d["name"]
            if d.get("sell") is not None:
                sell.setdefault(i, float(d["sell"]))
    client = static / "vendor_sell_client.json"
    if client.exists():
        sell.update({int(k): float(v["sell"]) for k, v in json.load(open(client, encoding="utf-8")).items()
                     if isinstance(v, dict) and v.get("sell") is not None})
    buy = {int(k): float(v) for k, v in json.load(open(static / "vendor_prices.json", encoding="utf-8")).items()}
    recipes = [json.loads(line) for line in open(static / "recipes.jsonl", encoding="utf-8")]
    recipes = [r for r in recipes if r.get("profession") == "Cooking"]
    return ids, names, sell, buy, recipes


SPICES = ("Mild Spices", "Hot Spices", "Soothing Spices", "Refreshing Spring Water")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--arch", type=Path)
    ap.add_argument("--hourly", type=Path)
    ap.add_argument("--static", type=Path, required=True)
    ap.add_argument("--house", type=int, default=114)
    ap.add_argument("--skills", default="Herbalism=150,Skinning=245,Fishing=242,Cooking=289")
    ap.add_argument("--hours-a-day", type=float, default=1.0, help="hours a day he spends on one activity")
    ap.add_argument("--level", type=int, default=38, help="the character's level")
    ap.add_argument("--inventory", type=Path, help="ledger/inventory.json: cook only recipes he knows or can buy")
    ap.add_argument("--char", default="", help="the character in --inventory")
    ap.add_argument("--json", type=Path, help="also write the table here (outside the repository)")
    a = ap.parse_args()
    skills = {k: float(v) for k, v in (p.split("=") for p in a.skills.split(","))}
    stats = market_stats(read_hourly(a.arch, a.hourly, a.house))
    ids, names, sell, buy, recipes = load_static(a.static, stats)
    spices = {i: buy[i] for i in buy if names.get(i) in SPICES}
    recipes = [r for r in recipes if (r.get("skill") or 0) <= skills.get("Cooking", 0)]
    allowed = None
    if a.inventory:
        chars = json.load(open(a.inventory, encoding="utf-8")).get("chars") or {}
        known = set((chars.get(a.char) or {}).get("recipes", {}).get("Cooking") or [])
        allowed = known | set(BUYABLE)
    cooked = cooking(recipes, stats, names, spices, sell, allowed=allowed)
    import yaml
    cfg = yaml.safe_load(open(ROOT / "config" / "gathering.yaml", encoding="utf-8"))
    rows = []
    for act in ACTIVITIES:
        sk = act.get("skill")
        ready = (not sk or skills.get(sk[0], 0) >= sk[1]) and act.get("level", 0) <= a.level <= act.get("max_level", 99)
        v = activity_value(act, stats, ids, sell, cooked, hours_a_day=a.hours_a_day)
        rows.append({"activity": act["name"], **v, "ready": ready, "needs": sk, "note": act.get("note")})
    for w in (cfg.get("fishing") or {}).get("waters") or []:
        v = fishing_value(w, skills.get("Fishing", 0), stats, ids, sell, cooked, hours_a_day=a.hours_a_day)
        rows.append({"activity": f"Fish {w['zone']}: {w['where']}", **v, "ready": v["landing"] > 0, "note": w.get("note")})
    rows.sort(key=lambda r: -(r["lo"] + r["hi"]))
    print(f"house {a.house}: silver an hour at {a.hours_a_day:g} h a day (low - high); * = needs more skill or level")
    for r in rows:
        land = f"  (lands {r['landing']:.0%} to 100%)" if "landing" in r else ""
        print(f"  {r['lo']:6.1f} - {r['hi']:6.1f} {' ' if r['ready'] else '*'} {r['activity']}{land}")
    if a.json:
        a.json.write_text(json.dumps({"rows": rows, "cooked": cooked}, indent=1, default=float), encoding="utf-8")


if __name__ == "__main__":
    main()
