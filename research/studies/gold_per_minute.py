#!/usr/bin/env python3
"""What earns him the most gold per minute, at level 45-50 and at 60? (study, Dec 14, 2026)

Question (owner, through the coach: "more and deeper and better"): for one Undead priest (Skinning, Fishing,
Cooking; Herbalism swapped for Enchanting on Dec 13-14) and a level 16 Tailoring alt, on house 114, which activity
pays the most gold per minute he spends, and when does the epic mount come at that rate?

Three kinds of evidence, kept apart:
  1. His own record (the data branch): the addon log (ledger/events: sales, buys, deposits, posts, mail, catches),
     the daily gold and level points (state/*_history.json), and, with --git-repo, every committed version of the
     inventory (money, level, bags and bank at each sync) and of the synced addon file (each version carries the
     session it was written by: `sessionStart`, set when the UI loads, and `writtenAt`, set at logout or /reload).
     From these: gold made per market day by source; per session the logged-in minutes, the money change, what the
     log explains (sales, buys, deposits) and the rest (loot coin, quest gold, merchant sales, less training,
     repairs and merchant buys: "questing"), and the gathered goods that came into his bags (bags + bank gained,
     plus what he posted in between, valued at today's floor after the cut); the catch rate inside a burst of
     catches; his own listings' fates per good; and the minutes of his auction house visits against what the posts
     of each visit brought.
  2. What the market can absorb (house 114, daily rows of market days Dec 1 on with 18 hours or more measured; the
     buyer's order changed the count on Dec 1): per good, the floor (median `min_med` of the last VALID_LAST valid
     days), certain sales a day (`sold_sure`, units taken from a listing still there) and the count (`sold_lo`,
     whole listings gone from the front as well: sold or cancelled, relists included), both scaled to 24 hours, and
     the depth at the floor (`d5`, units within 5% of the lowest listing, median over the last DEPTH_DAYS days of
     hourly rows). His daily cap at about the floor is a range: SHARE of the certain sales (low) to SHARE of the
     count, the count capped at ABSORB_X times the certain sales (high): sold_lo carries relists and cancels
     (relists_and_dumps, reposts, the Dec 6 sales study), and the swarm red team put true sales near 4.4x the
     certain units. Posted beyond the cap, a listing sits, is undercut and expires.
  3. Rates he has not measured (kills, nodes, greens, cooldown trips): stated ASSUMPTIONS with a low and a high,
     named in the output. Every gold-per-minute range pairs the low rate with the low price side (certain sales,
     the floor) and the high rate with the high side.

Net of a unit: price x 0.95 (the cut) less the 8-hour deposit (20% of the merchant price, his posts' length) on the
share that does not sell (1 - his own sell-through, 82% of units on Dec 14), counted against the share that does.

Output: tables in plain text (derived numbers only: no raw rows, no names; characters are "main" and "alt"), and
with --json the same numbers. Nothing is written into the repository.

Run:  PYTHONPATH=src python research/studies/gold_per_minute.py /tmp/ds --git-repo <clone with the data branch> \
          --git-ref origin/data [--json /tmp/gpm.json]
"""
from __future__ import annotations

import argparse
import json
import math
import re
import subprocess
import sys
from collections import defaultdict
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parents[1] / "src"))
from income_audit import (audit, catalog, flows, inventory_docs_from_git, listings, market_day,  # noqa: E402
                          money_points, outcomes, read_events)

C = 10_000
CUT = 0.05
DEPOSIT_8H = 0.20                    # his posts are 8-hour listings (length code 2): 20% of the merchant price a unit
HOURS_MIN = 18                       # a valid market day: 18 hours or more measured (the prediction cards' rule)
FIRST_DAY = "2026-12-01"             # the buyer's order changed the sales count from this market day
VALID_LAST = 5                       # the floor: median min_med of the last this many valid days
DEPTH_DAYS = 7                       # d5: median over the last this many days of hourly rows
SHARE = 0.5                          # the part of a day's buyers a seller who matches the floor gets (farm_value)
ABSORB_X = 4.0                       # the count is capped at this many times the certain sales (farm_value)
BURST_GAP_S = 60                     # catches closer than this are one burst at the water
SESSION_MIN = 5                      # sessions shorter than this (a /reload) are joined to the next one

# ------------------------------------------------------------------------------------------------ the goods
GOODS = {
    "leather": ["Heavy Leather", "Thick Leather", "Thick Hide", "Rugged Leather", "Rugged Hide", "Heavy Scorpid Scale",
                "Turtle Scale", "Worn Dragonscale", "Warbear Leather", "Devilsaur Leather", "Frostsaber Leather",
                "Chimera Leather", "Black Dragonscale", "Green Dragonscale", "Pristine Hide", "Pristine Scale"],
    "cloth": ["Silk Cloth", "Mageweave Cloth", "Runecloth", "Felcloth", "Mooncloth"],
    "herb (dropped)": ["Kingsblood", "Goldthorn", "Sungrass", "Golden Sansam", "Dreamfoil", "Mountain Silversage",
                       "Gromsblood", "Plaguebloom", "Icecap", "Arthas' Tears", "Ghost Mushroom", "Black Lotus"],
    "fish": ["Raw Spotted Yellowtail", "Oily Blackmouth", "Firefin Snapper", "Stonescale Eel", "Raw Redgill",
             "Raw Nightfin Snapper", "Raw Sunscale Salmon", "Raw Whitescale Salmon", "Raw Glossy Mightfish",
             "Raw Winter Squid", "Large Raw Mightfish", "Darkclaw Lobster", "Raw Greater Sagefish",
             "Raw Mithril Head Trout", "Big-mouth Clam", "Black Pearl"],
    "cooked": ["Nightfin Soup", "Poached Sunscale Salmon", "Grilled Squid", "Mightfish Steak", "Baked Salmon",
               "Lobster Stew", "Smoked Desert Dumplings", "Monster Omelet", "Tender Wolf Steak", "Dragonbreath Chili"],
    "enchanting": ["Vision Dust", "Dream Dust", "Illusion Dust", "Lesser Nether Essence", "Greater Nether Essence",
                   "Lesser Eternal Essence", "Greater Eternal Essence", "Small Radiant Shard", "Large Radiant Shard",
                   "Small Brilliant Shard", "Large Brilliant Shard"],
}

# Classic's disenchant table for uncommon armor (weapons swap the dust and essence shares): ilvl band ->
# [(good, share, mean count)]. ASSUMED for Forever (not verified; the profession plan says the same).
DISENCHANT = {
    (36, 40): [("Vision Dust", 0.75, 1.5), ("Greater Mystic Essence", 0.20, 1.5), ("Large Glowing Shard", 0.05, 1)],
    (41, 45): [("Vision Dust", 0.75, 3.5), ("Lesser Nether Essence", 0.20, 1.5), ("Small Radiant Shard", 0.05, 1)],
    (46, 50): [("Dream Dust", 0.75, 1.5), ("Greater Nether Essence", 0.20, 1.5), ("Large Radiant Shard", 0.05, 1)],
    (51, 55): [("Dream Dust", 0.75, 3.5), ("Lesser Eternal Essence", 0.20, 1.5), ("Small Brilliant Shard", 0.05, 1)],
    (56, 60): [("Illusion Dust", 0.75, 1.5), ("Greater Eternal Essence", 0.20, 1.5), ("Large Brilliant Shard", 0.05, 1)],
    (61, 65): [("Illusion Dust", 0.75, 3.5), ("Greater Eternal Essence", 0.20, 2.5), ("Large Brilliant Shard", 0.05, 1)],
}

# ------------------------------------------------------------------------------------------------ assumptions
# Each a (low, high) a minute of play, named so the write-up can list them. None of them is his measurement.
A = {
    # skins a minute when he kills beasts for them (a priest kills slower than a warrior; two levels under him)
    "skins_per_min": (0.5, 1.0),
    "leather_per_skin": (1.0, 1.3),        # gathering.yaml leather_per_skin 1.2 (estimate)
    # herb nodes a minute on his 60% mount (farm_value: 15-30 an hour on foot; a mount about doubles it)
    "nodes_per_min": (0.4, 0.8),
    "herbs_per_node": (1.5, 2.5),          # gathering.yaml 1.8, Classic 1-3
    # greens a minute while questing at 45-60 (drops and quest rewards he does not wear): Classic's ~1-2% of kills
    "greens_per_min": (0.01, 0.04),
    # humanoid kills a minute for cloth at 60, and cloth a kill (Runecloth: Classic's 25-45% from 50+ humanoids)
    "kills_per_min_60": (0.6, 1.0),
    "runecloth_per_kill": (0.25, 0.45),
    "felcloth_per_kill": (0.03, 0.08),     # Felwood satyrs (Classic)
    "coin_per_kill_60": (40, 120),         # copper of coin and grey items a level 55-60 kill (Classic: 1-3 s)
    # Mooncloth: keyboard minutes a cooldown (fly to the moonwell, transmute, post one): at 50-60
    "mooncloth_minutes": (5, 15),
    # dungeon runs at 60 (coin, cloth, greens, the odd BoE blue sold): gold an hour, wide (guides, not his record)
    "dungeon_g_per_h": (6, 20),
    # quests at 60 pay gold in place of experience: gold an hour of questing at 60 (unverified for Forever)
    "quest60_g_per_h": (4, 10),
}
FISH_55_60 = {  # ASSUMED catch shares for a 55-60 water (Azshara, Feralas coast, Western/Eastern Plaguelands); Classic
    "Raw Whitescale Salmon": 0.25, "Raw Nightfin Snapper": 0.2, "Raw Sunscale Salmon": 0.15, "Stonescale Eel": 0.12,
    "Large Raw Mightfish": 0.08, "Oily Blackmouth": 0.08, "Firefin Snapper": 0.07, "Darkclaw Lobster": 0.05,
}
HERBS_45_50 = {"Sungrass": 0.35, "Golden Sansam": 0.2, "Arthas' Tears": 0.15, "Gromsblood": 0.1,
               "Purple Lotus": 0.2}           # ASSUMED node mix of Feralas, the Hinterlands, Felwood at Herbalism 230-270
HERBS_60 = {"Dreamfoil": 0.3, "Golden Sansam": 0.15, "Mountain Silversage": 0.2, "Plaguebloom": 0.15,
            "Icecap": 0.15, "Black Lotus": 0.005}  # ASSUMED node mix of Un'Goro, the Plaguelands, Winterspring at 300
SKINS_45_50 = {"Thick Leather": 0.55, "Rugged Leather": 0.35, "Turtle Scale": 0.04, "Heavy Scorpid Scale": 0.03,
               "Thick Hide": 0.02, "Pristine Scale": 0.02}   # ASSUMED share a skin at 45-50 (Feralas, Tanaris)
SKINS_60 = {"Rugged Leather": 0.8, "Warbear Leather": 0.08, "Devilsaur Leather": 0.03, "Rugged Hide": 0.03,
            "Heavy Scorpid Scale": 0.03, "Pristine Scale": 0.02}  # ASSUMED share a skin at 55-60 (Winterspring, EPL)
DEVILSAUR = {"skins_per_min": (0.05, 0.15), "per_skin": (1.5, 2.5)}  # Un'Goro, contested: ASSUMED

# The goal costs the mount date has to pay before the mount (profession plan of Dec 14; DECISIONS Dec 13).
EPIC_MOUNT = (900, 1000)             # gold: Honored with Undercity, or not
ENCHANTING_COST = 21.5               # gold, Enchanting 1-250 (profession plan, section 2)
TAILORING_COST = 95                  # gold, Tailoring 1-230 for Mooncloth, net of vendored crafts (plan, section 1)
RAID_KIT_WEEK = (23, 30)             # gold a raid week from Jan 12: the core list, and with extras (coach, Dec 14)
RIDING_ADDED = 90                    # gold, Apprentice Riding on Dec 12: config riding40 (the session's money agrees)
COOKED_FROM = [("Raw Winter Squid", "Grilled Squid"), ("Raw Whitescale Salmon", "Baked Salmon"),
               ("Large Raw Mightfish", "Mightfish Steak"), ("Darkclaw Lobster", "Lobster Stew"),
               ("Raw Sunscale Salmon", "Poached Sunscale Salmon"), ("Raw Nightfin Snapper", "Nightfin Soup")]


# ------------------------------------------------------------------------------------------------ helpers
def g(c: float | None, nd: int = 2) -> str:
    return "-" if c is None or (isinstance(c, float) and math.isnan(c)) else f"{c / C:,.{nd}f}g"


def s(c: float | None) -> str:
    return "-" if c is None or (isinstance(c, float) and math.isnan(c)) else f"{c / 100:,.1f}s"


def utc(t: float) -> datetime:
    return datetime.fromtimestamp(float(t), timezone.utc)


def item_tables(data: Path) -> tuple[dict[int, dict], dict[str, int]]:
    """id -> {n, c, sc, q, il, s} from the game client's own table (static/client/items.jsonl), names -> the id."""
    info: dict[int, dict] = {}
    f = Path(data) / "static" / "client" / "items.jsonl"
    for line in f.read_text(encoding="utf-8").splitlines():
        try:
            d = json.loads(line)
        except ValueError:
            continue
        if d.get("id"):
            info[int(d["id"])] = d
    ids: dict[str, int] = {}
    for i in sorted(info):
        ids.setdefault(info[i].get("n") or "", i)
    return info, ids


# ------------------------------------------------------------------------------------------------ 2. the market
def read_daily(data: Path, house: int) -> pd.DataFrame:
    d = pd.concat([pd.read_csv(f) for f in sorted((Path(data) / "daily" / str(house)).glob("*.csv*"))],
                  ignore_index=True)
    d["day"] = d["day"].astype(str)
    cov = d.groupby("day")["hours_covered"].max()
    d["cov"] = d["day"].map(cov)
    return d


def read_depth(data: Path, house: int, ids: set[int], days: int = DEPTH_DAYS) -> pd.DataFrame:
    """Per item: median d5 (units within 5% of the low) and median listed units over the last `days` of hourly rows."""
    files = sorted((Path(data) / "hourly" / str(house)).rglob("*.csv"))[-(days + 1):]
    frames = []
    for f in files:
        h = pd.read_csv(f, usecols=["ts", "item", "qty", "min", "d5"])
        frames.append(h[h["item"].isin(ids)])
    if not frames:
        return pd.DataFrame(columns=["d5", "qty_h"])
    h = pd.concat(frames, ignore_index=True)
    return h.groupby("item").agg(d5=("d5", "median"), qty_h=("qty", "median"))


def market(data: Path, house: int, info: dict, ids: dict, sell_through: float,
           extra: dict[int, str] | None = None) -> pd.DataFrame:
    """The absorption table: one row per good of GOODS that the house lists (and of `extra`: id -> kind)."""
    d = read_daily(data, house)
    valid = d[(d["cov"] >= HOURS_MIN) & (d["day"] >= FIRST_DAY)]
    days = sorted(valid["day"].unique())
    rows = []
    want = {n: k for k, names in GOODS.items() for n in names}
    for more in ("Greater Mystic Essence", "Large Glowing Shard", "Purple Lotus"):
        want.setdefault(more, "enchanting" if "Lotus" not in more else "herb (dropped)")
    wid = {ids[n]: n for n in want if n in ids}
    for i, kind in (extra or {}).items():
        n = info.get(i, {}).get("n")
        if n and i not in wid:
            wid[i] = n
            want.setdefault(n, kind)
    depth = read_depth(data, house, set(wid))
    for i, name in wid.items():
        r = valid[valid["item"] == i].sort_values("day")
        if r.empty:
            continue
        scale = 24 / r["hours_covered"].clip(lower=1, upper=24)
        sure, lo, hi = (r["sold_sure"] * scale), (r["sold_lo"] * scale), (r["sold_hi"] * scale)
        floor = float(r["min_med"].tail(VALID_LAST).median())
        vendor = float(info.get(i, {}).get("s") or 0)
        dep = DEPOSIT_8H * vendor * (1 - sell_through) / sell_through
        net = max(vendor, floor * (1 - CUT) - dep)
        sure_m, lo_m = float(sure.median()), float(lo.median())
        cap_lo = SHARE * sure_m
        cap_hi = SHARE * min(lo_m, ABSORB_X * max(sure_m, 1.0)) if lo_m > 0 else cap_lo
        dp = depth.loc[i] if i in depth.index else None
        rows.append({"kind": want[name], "good": name, "item": i, "days": len(r), "floor": floor, "vendor": vendor,
                     "net": net, "to_vendor": net == vendor and floor * (1 - CUT) - dep < vendor,
                     "sure": sure_m, "count": lo_m, "count_hi": float(hi.median()),
                     "d5": float(dp["d5"]) if dp is not None else None,
                     "listed": float(dp["qty_h"]) if dp is not None else float(r["qty_avg"].median()),
                     "cap_lo": cap_lo, "cap_hi": max(cap_lo, cap_hi),
                     "first_day": r["day"].iloc[0], "last_day": r["day"].iloc[-1]})
    out = pd.DataFrame(rows)
    out.attrs["days"] = days
    return out


# ------------------------------------------------------------------------------------------------ 1. his record
GATHER_KIND = {(7, 5): "cloth", (7, 6): "leather", (7, 9): "herb", (7, 8): "meat/fish", (7, 10): "elemental",
               (7, 11): "other trade good"}
FISH = re.compile(r"^(Raw |Oily Blackmouth|Firefin Snapper|Stonescale Eel|Darkclaw Lobster|Large Raw Mightfish|"
                  r"Big-mouth Clam|Lightning Eel)")


def sale_kind(i, info: dict, traded: set[int]) -> str:
    if i is None or (isinstance(i, float) and math.isnan(i)):
        return "unknown"
    i = int(i)
    if i in traded:
        return "AH trades (bought, then sold)"
    d = info.get(i, {})
    n, c, sc = d.get("n") or "", d.get("c"), d.get("sc")
    if FISH.search(n):
        return "gathered: fish"
    if (c, sc) == (7, 9):
        return "gathered: herbs"
    if (c, sc) == (7, 6):
        return "gathered: leather"
    if (c, sc) == (7, 5):
        return "looted cloth and bolts"
    if (c, sc) == (7, 8):
        return "gathered: meat"
    if c in (2, 4):
        return "gear (greens)"
    if c == 0:
        return "potions, crates, writs, food"
    return "other loot (dyes, recipes, quest items)"


def his_record(data: Path, info: dict, git_repo: Path | None, git_ref: str) -> dict:
    ev = read_events(data)
    cat, names = catalog(data)
    posts = listings(ev, cat)
    now = ev["ts"].max()
    outcomes(posts, ev, names, now)
    fl = flows(ev, posts, names)
    inv_p = Path(data) / "ledger" / "inventory.json"
    inv = json.loads(inv_p.read_text(encoding="utf-8")) if inv_p.exists() else None
    aud = audit(ev, cat, names, money_points([]), inv, {}, now)     # the income audit's trading books
    # a good is a trade when what he bought of it is half or more of what he posted of it
    posted_q = defaultdict(int)
    for x in posts:
        posted_q[x["item"]] += x["qty"]
    trade_ids = {t["item"] for t in aud["trades"] if t["bought"] * 2 >= posted_q.get(t["item"], 0)}
    out: dict = {"log_from": ev["ts"].min().isoformat(timespec="minutes"),
                 "log_to": now.isoformat(timespec="minutes")}

    # sales by source, all of the log
    sales = fl[fl["kind"] == "sale"].copy()
    sales["src"] = [sale_kind(i, info, trade_ids) for i in sales["item"]]
    out["sales_by_source"] = {k: int(v) for k, v in sales.groupby("src")["amount"].sum().sort_values(ascending=False).items()}
    buys = fl[fl["kind"] == "buy"].copy()
    buys["trade"] = buys["item"].isin(trade_ids)
    out["buys_to_trade"] = int(-buys.loc[buys["trade"], "amount"].sum())
    out["buys_to_use"] = int(-buys.loc[~buys["trade"], "amount"].sum())
    out["deposits"] = int(-fl.loc[fl["kind"] == "deposit", "amount"].sum())
    out["trades_net"] = int(aud["summary"]["trading_realized"])
    out["trades_held_cost"] = int(aud["summary"]["trading_held_cost"])
    out["ah_visits"] = int(aud["summary"]["ah_visits"])

    # his listings, per good he posted 20 units or more of
    per = defaultdict(lambda: {"qty": 0, "sold": 0, "expired": 0, "cancelled": 0, "days": set(), "first_gone_h": []})
    for x in posts:
        p = per[x["item"]]
        p["qty"] += x["qty"]
        p["sold"] += x["sold"] + x["pending"]
        p["expired"] += x["expired"] + x["expired_unmailed"]
        p["cancelled"] += x["cancelled"]
        p["days"].add(market_day(x["t"]))
        if x["gone"]:
            p["first_gone_h"].append((min(x["gone"]) - x["t"]).total_seconds() / 3600)
    tot_q = sum(p["qty"] for p in per.values())
    tot_s = sum(p["sold"] for p in per.values())
    out["sell_through"] = tot_s / tot_q if tot_q else 0.82
    out["listings"] = sorted(({"good": info.get(i, {}).get("n"), "item": i, "posted": p["qty"], "sold": p["sold"],
                               "expired": p["expired"], "post_days": len(p["days"]),
                               "first_gone_h": (float(pd.Series(p["first_gone_h"]).median())
                                                if p["first_gone_h"] else None)}
                              for i, p in per.items() if p["qty"] >= 20), key=lambda r: -r["posted"])

    # AH visits: his own post rows closer than 10 minutes form one visit; minutes from the first to the last post
    # plus one; what those posts brought (sale mails matched to them, and sales still on the way)
    vis, cur = [], []
    for x in sorted(posts, key=lambda x: x["t"]):
        if cur and (x["t"] - cur[-1]["t"]) > pd.Timedelta(minutes=10):
            vis.append(cur)
            cur = []
        cur.append(x)
    if cur:
        vis.append(cur)
    out["visits"] = [{"day": market_day(v[0]["t"]), "minutes": round((v[-1]["t"] - v[0]["t"]).total_seconds() / 60 + 1, 1),
                      "posts": len(v), "units": sum(x["qty"] for x in v),
                      "brought": int(sum(x["net"] + x["pending"] * x["unit"] * (1 - CUT) - x["deposit"] for x in v))}
                     for v in vis]

    # the daily gold points: change by market day, split by source
    gh = json.loads((Path(data) / "state" / "gold_history.json").read_text(encoding="utf-8")).get("points") or []
    lv = json.loads((Path(data) / "state" / "level_history.json").read_text(encoding="utf-8")).get("points") or []
    fl = fl.assign(day=fl["ts"].map(market_day))
    fl["src"] = [("sale:" + sale_kind(i, info, trade_ids)) if k == "sale" else
                 ("buy:trade" if (k == "buy" and i in trade_ids) else ("buy:use" if k == "buy" else k))
                 for k, i in zip(fl["kind"], fl["item"])]
    days = []
    for (d0, g0), (d1, g1) in zip(gh, gh[1:]):
        f = fl[(fl["day"] > d0) & (fl["day"] <= d1)]
        parts = {k: int(v) for k, v in f.groupby("src")["amount"].sum().items()}
        days.append({"day": d1, "gold": g1, "change": g1 - g0, "parts": parts, "rest": g1 - g0 - sum(parts.values())})
    out["days"] = days
    out["levels"] = lv

    # sessions, money and bags at each sync (the data branch's history)
    raw = _lua_versions(git_repo, git_ref) if git_repo else []
    out["sessions"] = sessions(raw, git_repo, git_ref, info, ev, cat, names) if git_repo else []
    # logged-in minutes per Phoenix day (UTC-7, no DST): every UI session the synced file kept
    per_day: dict[str, float] = defaultdict(float)
    for x in raw:
        a_, b_ = utc(x["start"]) - timedelta(hours=7), utc(x["end"]) - timedelta(hours=7)
        while a_ < b_:
            nxt = min(b_, datetime(a_.year, a_.month, a_.day, tzinfo=timezone.utc) + timedelta(days=1))
            per_day[a_.date().isoformat()] += (nxt - a_).total_seconds() / 60
            a_ = nxt
    out["minutes_by_phoenix_day"] = {k: round(v) for k, v in sorted(per_day.items())}

    # catches: bursts at the water
    c = ev[ev["e"] == "catch"].sort_values("ts")
    gaps = c["ts"].diff().dt.total_seconds()
    burst = gaps[gaps <= BURST_GAP_S]
    out["catches"] = {"n": int(len(c)), "days": int(c["ts"].map(market_day).nunique()),
                      "burst_gaps": int(len(burst)), "burst_median_s": float(burst.median()) if len(burst) else None,
                      "burst_mean_s": float(burst.mean()) if len(burst) else None,
                      "other_gaps_median_min": float(gaps[gaps > BURST_GAP_S].median() / 60) if (gaps > BURST_GAP_S).any() else None}
    return out


def _lua_versions(repo: Path, ref: str) -> list[dict]:
    """sessionStart, writtenAt and the addon version of every committed synced addon file on `ref`."""
    files = subprocess.run(["git", "-C", str(repo), "ls-tree", "-r", "--name-only", ref, "sync/"],
                           capture_output=True, text=True, check=True, encoding="utf-8").stdout.split()
    out = []
    for p in [f for f in files if f.endswith(".lua")]:
        hs = subprocess.run(["git", "-C", str(repo), "log", "--format=%H", ref, "--", p], capture_output=True,
                            text=True, check=True, encoding="utf-8").stdout.split()
        for h in hs:
            txt = subprocess.run(["git", "-C", str(repo), "show", f"{h}:{p}"], capture_output=True, check=True
                                 ).stdout.decode("utf-8", "replace")
            a = re.search(r'\["sessionStart"\] = (\d+)', txt)
            b = re.search(r'\["writtenAt"\] = (\d+)', txt)
            v = re.search(r'\["addonVersion"\] = "([^"]+)"', txt)
            if a and b:
                out.append({"start": int(a.group(1)), "end": int(b.group(1)), "version": v.group(1) if v else None})
    uniq = {(x["start"], x["end"]): x for x in out}
    return sorted(uniq.values(), key=lambda x: x["start"])


def sessions(raw: list[dict], repo: Path, ref: str, info: dict, ev: pd.DataFrame, cat: dict, names: dict) -> list[dict]:
    """Per play session (UI loaded to logout, short /reloads joined): minutes, level, money change, its parts and
    the gathered goods that came into the main character's bags and bank."""
    joined: list[dict] = []
    for x in raw:
        if joined and x["start"] - joined[-1]["end"] <= 120 and (joined[-1]["end"] - joined[-1]["start"]) < SESSION_MIN * 60:
            joined[-1]["end"] = x["end"]
            continue
        if joined and x["start"] - joined[-1]["end"] <= 120 and (x["end"] - x["start"]) < SESSION_MIN * 60:
            joined[-1]["end"] = x["end"]
            continue
        joined.append(dict(x))
    docs = inventory_docs_from_git(repo, ref)
    pts = money_points(docs)
    if pts.empty:
        return []
    main_name = pts.sort_values("level").iloc[-1]["c"]
    posts = listings(ev, cat)
    fl = flows(ev, posts, names)
    mp = pts[pts["c"] == main_name].sort_values("t")
    mp = mp.assign(total=mp["money"] + mp["mail_money"])
    fl = fl[fl["c"] == main_name]

    def money_at(t: float) -> tuple[pd.Timestamp, int] | None:
        m = mp[mp["t"] <= t]
        return (m["ts"].iloc[-1], int(m["total"].iloc[-1])) if len(m) else None

    # bags + bank of the main character at each bag scan
    snaps = []
    for d in docs:
        ch = ((d or {}).get("chars") or {}).get(main_name) or {}
        at = (ch.get("bags") or {}).get("at")
        if not at:
            continue
        tot: dict[int, int] = defaultdict(int)
        for place in ("bags", "bank"):
            for k, n in ((ch.get(place) or {}).get("items") or {}).items():
                tot[int(k)] += int(n)
        snaps.append((int(at), dict(tot), ch.get("level")))
    snaps = sorted({a: (a, t, lv) for a, t, lv in snaps}.values())
    mine = ev[ev["c"] == main_name]
    out = []
    for sx in joined:
        t0, t1 = sx["start"], sx["end"] + 120
        before = [x for x in snaps if x[0] <= t0 + 60]
        after = [x for x in snaps if t0 < x[0] <= t1]
        if not before or not after:
            continue
        a, b = before[-1], after[-1]
        lo, hi = pd.Timestamp(a[0], unit="s", tz="UTC"), pd.Timestamp(b[0], unit="s", tz="UTC")
        win = mine[(mine["ts"] > lo) & (mine["ts"] <= hi)]
        posted = defaultdict(int)
        for _, r in win[win["e"] == "post"].iterrows():
            if pd.notna(r["item"]):
                posted[int(r["item"])] += int(r["qty"] or 0)
        bought = defaultdict(int)
        for _, r in win[win["e"].isin(["buy", "won"])].iterrows():
            if pd.notna(r["item"]):
                bought[int(r["item"])] += int(r["qty"] or 0)
        back = defaultdict(int)
        for _, r in win[win["e"].isin(["expired", "cancelled"])].iterrows():
            m = re.match(r"^[^:]*:\s*(.*?)(?:\s*\((\d+)\))?\s*$", str(r.get("subject") or ""))
            if m and m.group(1) in names:
                back[names[m.group(1)]] += int(m.group(2) or 1)
        gains = {}
        for i in set(a[1]) | set(b[1]) | set(posted):
            kind = GATHER_KIND.get((info.get(i, {}).get("c"), info.get(i, {}).get("sc")))
            if not kind:
                continue
            n = b[1].get(i, 0) - a[1].get(i, 0) + posted.get(i, 0) - bought.get(i, 0) - back.get(i, 0)
            if n > 0:
                gains[i] = n
        m0, m1 = money_at(t0 + 60), money_at(t1)
        if not m0 or not m1:
            continue
        f = fl[(fl["ts"] > m0[0]) & (fl["ts"] <= m1[0])]
        parts = {k: int(v) for k, v in f.groupby("kind")["amount"].sum().items()}
        change = m1[1] - m0[1]
        out.append({"start": utc(sx["start"]).isoformat(timespec="minutes"), "minutes": round((sx["end"] - sx["start"]) / 60),
                    "level_from": a[2], "level_to": b[2], "change": change,
                    "logged": parts, "rest": change - sum(parts.values()), "gains": gains})
    return out


# ------------------------------------------------------------------------------------------------ 3. activities
def unit_net(mk: pd.DataFrame, name: str) -> dict | None:
    r = mk[mk["good"] == name]
    return None if r.empty else r.iloc[0].to_dict()


def mix_value(mk: pd.DataFrame, mix: dict[str, float]) -> float:
    """Copper a unit of a mix (shares of each good; a good the house does not list counts 0)."""
    return sum(sh * u["net"] for n, sh in mix.items() if (u := unit_net(mk, n)))


def binds_after(mk: pd.DataFrame, mix: dict[str, float], units_per_min: float) -> float | None:
    """Minutes a day after which the first good of the mix reaches its low cap, at `units_per_min`."""
    out = []
    for n, sh in mix.items():
        u = unit_net(mk, n)
        if u and units_per_min * sh > 0:
            out.append(u["cap_lo"] / (units_per_min * sh))
    return min(out) if out else None


def session_rates(rec: dict, mk: pd.DataFrame) -> dict:
    """Copper a logged-in minute from his sessions of 20 minutes or more (the riding purchase left out): questing
    (the money the log does not explain) and the haul (gathered goods into his bags, at today's floor net)."""
    ss = [x for x in rec.get("sessions", []) if x["minutes"] >= 20 and abs(x["change"]) < 40 * C]
    if not ss:
        return {}
    net = dict(zip(mk["item"], mk["net"]))
    q = pd.Series([x["rest"] / x["minutes"] for x in ss])
    h = pd.Series([sum(n * net.get(i, 0.0) for i, n in x["gains"].items()) / x["minutes"] for x in ss])
    mins = sum(x["minutes"] for x in ss)
    kinds = dict(zip(mk["item"], mk["kind"]))
    by_kind: dict[str, float] = defaultdict(float)
    for x in ss:
        for i, n in x["gains"].items():
            by_kind[kinds.get(i, "other")] += n * net.get(i, 0.0)
    lv = [x for x in rec["sessions"] if x["level_from"] and x["level_to"]]
    gained = (lv[-1]["level_to"] - lv[0]["level_from"]) if lv else 0
    lmins = sum(x["minutes"] for x in lv)
    return {"n": len(ss), "minutes": mins, "quest": (float(q.quantile(0.25)), float(q.quantile(0.75))),
            "quest_pooled": sum(x["rest"] for x in ss) / mins,
            "haul": (float(h.quantile(0.25)), float(h.quantile(0.75))), "haul_pooled": float((h * [x["minutes"] for x in ss]).sum() / mins),
            "haul_by_kind": {k: v / mins for k, v in sorted(by_kind.items(), key=lambda kv: -kv[1])},
            "levels": gained, "level_minutes": lmins,
            "hours_per_level": lmins / 60 / gained if gained else None}


def activities(mk: pd.DataFrame, rec: dict) -> list[dict]:
    """Each activity: copper a minute (lo, hi), the minutes a day after which a cap binds (at the high rate), the
    level it needs, and where its numbers come from (measured or ASSUMED)."""
    rows = []

    def add(name, when, lo, hi, source, binds=None, cap_g_day=None, needs=""):
        rows.append({"activity": name, "when": when, "lo": lo, "hi": hi, "source": source, "binds_min": binds,
                     "cap_g_day": cap_g_day, "needs": needs})

    sr = rec.get("rates") or {}
    if sr:
        add("Quest (quest gold, loot coin, vendor trash, less repairs and training)", "45-50", *sr["quest"],
            f"measured: {sr['n']} sessions, {sr['minutes']} min, pooled {s(sr['quest_pooled'])}/min",
            needs="nothing: every leveling minute pays it")
        add("Skin and loot cloth while questing (what came home in his bags, at today's floor)", "45-50", *sr["haul"],
            f"measured: bag gains of the same sessions, pooled {s(sr['haul_pooled'])}/min", needs="a selling trip")
    # fishing (catch rate measured in his one burst; catch tables from gathering.yaml or assumed)
    cr = rec.get("catches", {})
    burst = 60 / cr["burst_mean_s"] if cr.get("burst_mean_s") else 3.0
    rate = (2.0, max(2.0, burst))                      # 120 an hour (farm_value's low end) to his burst rate
    tanaris = {"Raw Spotted Yellowtail": 0.25, "Stonescale Eel": 0.1, "Raw Winter Squid": 0.08,
               "Raw Glossy Mightfish": 0.08, "Firefin Snapper": 0.1}
    hinter = {"Raw Redgill": 0.35, "Raw Sunscale Salmon": 0.18, "Raw Nightfin Snapper": 0.18, "Oily Blackmouth": 0.1,
              "Raw Mithril Head Trout": 0.1}
    for name, mix, when, src in (("Fish the Hinterlands' lakes", hinter, "45-50", "gathering.yaml table"),
                                 ("Fish Tanaris' docks", tanaris, "45-50", "gathering.yaml table"),
                                 ("Fish a 55-60 water (Azshara, Feralas coast, the Plaguelands)", FISH_55_60, "55-60",
                                  "ASSUMED Classic table")):
        v = mix_value(mk, mix)
        add(name, when, rate[0] * v, rate[1] * v,
            f"measured catches/min {rate[0]:.1f}-{rate[1]:.1f} (120/h to his Dec 12 burst); {src}",
            binds=binds_after(mk, mix, rate[1]), needs="Fishing 300 (he has it)")
    # skinning farms (kill rates assumed)
    for name, mix, when in (("Skin a beast zone at 45-50 (Feralas, Tanaris)", SKINS_45_50, "45-50"),
                            ("Skin a beast zone at 60 (Winterspring, the Plaguelands)", SKINS_60, "60")):
        v = mix_value(mk, mix)
        lo = A["skins_per_min"][0] * A["leather_per_skin"][0] * v
        hi = A["skins_per_min"][1] * A["leather_per_skin"][1] * v
        add(name, when, lo, hi, "ASSUMED kills and leather a skin; measured floors and caps",
            binds=binds_after(mk, mix, A["skins_per_min"][1] * A["leather_per_skin"][1]), needs="Skinning 273+ (he has it)")
    dv = unit_net(mk, "Devilsaur Leather")
    if dv:
        hi_u = DEVILSAUR["skins_per_min"][1] * DEVILSAUR["per_skin"][1]
        add("Skin Devilsaurs in Un'Goro", "55-60", DEVILSAUR["skins_per_min"][0] * DEVILSAUR["per_skin"][0] * dv["net"],
            hi_u * dv["net"], "ASSUMED (contested spawns, a slow kill for a priest)",
            binds=dv["cap_lo"] / hi_u, needs="Skinning 300, level 55+")
    # herbalism, for the record: dropped on Dec 13-14
    for name, mix, when in (("Herb Feralas / the Hinterlands at 230-270 (Herbalism: dropped Dec 13-14)", HERBS_45_50, "45-50"),
                            ("Herb Un'Goro / the Plaguelands / Winterspring at 300 (dropped)", HERBS_60, "60")):
        v = mix_value(mk, mix)
        lo = A["nodes_per_min"][0] * A["herbs_per_node"][0] * v
        hi = A["nodes_per_min"][1] * A["herbs_per_node"][1] * v
        add(name, when, lo, hi, "ASSUMED nodes and herbs a node; measured floors (raid run-up prices) and caps",
            binds=binds_after(mk, mix, A["nodes_per_min"][1] * A["herbs_per_node"][1]),
            needs="Herbalism back (it was 172) and 230-300 skill")
    # disenchanting the greens he loots instead of selling them to a merchant
    gv = rec.get("green_vendor") or {}
    for band, when in (((41, 45), "45-50"), ((51, 55), "55-60"), ((56, 60), "60")):
        v = sum(sh * cnt * ((unit_net(mk, n) or {}).get("net") or 0.0) for n, sh, cnt in DISENCHANT[band])
        gain = v - (gv.get(band) or 0.0)
        add(f"Disenchant looted greens of item level {band[0]}-{band[1]} instead of vendoring them", when,
            A["greens_per_min"][0] * gain, A["greens_per_min"][1] * gain,
            f"ASSUMED greens a minute and Classic's table: a green's dust and essence {s(v)} against {s(gv.get(band))}"
            " at a merchant (median of the client table)", needs="Enchanting at the green's level")
    # Mooncloth
    mc, fc = unit_net(mk, "Mooncloth"), unit_net(mk, "Felcloth")
    if mc and fc:
        per_cd = mc["floor"] * (1 - CUT) - 2 * fc["floor"]
        add("Mooncloth: one transmute every 95 hours, posted one at a time", "50-60",
            per_cd / A["mooncloth_minutes"][1], per_cd / A["mooncloth_minutes"][0],
            f"measured floor {g(mc['floor'])}, certain sales {mc['sure']:.1f}/day, listed {mc['listed']:.0f}; "
            "ASSUMED 5-15 keyboard minutes a cooldown", cap_g_day=per_cd * 24 / 95 / C,
            needs=f"Tailoring 230 on the main (about {TAILORING_COST}g), the pattern at Everlook, level ~50")
    rc, fe = unit_net(mk, "Runecloth"), unit_net(mk, "Felcloth")
    k = A["kills_per_min_60"]
    if rc:
        add("Kill humanoids at 60 for Runecloth and coin", "60",
            k[0] * (A["runecloth_per_kill"][0] * rc["net"] + A["coin_per_kill_60"][0]),
            k[1] * (A["runecloth_per_kill"][1] * rc["net"] + A["coin_per_kill_60"][1]),
            "ASSUMED kills, cloth a kill and coin; measured Runecloth floor")
    if fe and rc:
        add("Kill Felwood satyrs at 55-60 (Felcloth, Runecloth, coin)", "55-60",
            k[0] * (A["felcloth_per_kill"][0] * fe["net"] + A["runecloth_per_kill"][0] * rc["net"] + A["coin_per_kill_60"][0]),
            k[1] * (A["felcloth_per_kill"][1] * fe["net"] + A["runecloth_per_kill"][1] * rc["net"] + A["coin_per_kill_60"][1]),
            "ASSUMED as above; measured Felcloth floor")
    add("Quest at 60 (gold in place of experience)", "60", A["quest60_g_per_h"][0] * C / 60,
        A["quest60_g_per_h"][1] * C / 60, "ASSUMED: unverified for Forever; the addon's income log measures it")
    add("Dungeon runs at 60 (coin, cloth, greens, the odd blue)", "60", A["dungeon_g_per_h"][0] * C / 60,
        A["dungeon_g_per_h"][1] * C / 60, "ASSUMED: guide-level, not his record", needs="a group")
    rows.sort(key=lambda r: -(r["lo"] + r["hi"]))
    return rows


def green_vendor_prices(info: dict) -> dict:
    """Median merchant price of uncommon armor and weapons per disenchant band (the client's own table)."""
    out = {}
    for band in DISENCHANT:
        v = [d.get("s") or 0 for d in info.values() if d.get("q") == 2 and d.get("c") in (2, 4)
             and band[0] <= (d.get("il") or 0) <= band[1] and (d.get("s") or 0) > 0]
        out[band] = float(pd.Series(v).median()) if v else None
    return out


# ------------------------------------------------------------------------------------------------ 4. the mount
# Play patterns: hours logged in a day (low, high). A: his recent average (the level pace times his measured hours a
# level); B and C: the stated habit (owner.walk_minutes 60 and ~10 minutes at the keyboard) and a middle case.
PATTERNS = [
    ("A: as the last three weeks (3-5 hours a day logged in)", (3.0, 5.0), ("skin60", "dungeon", "quest60"), True),
    ("B: an hour or two a day", (1.0, 2.0), ("skin60", "dungeon", "quest60"), True),
    ("C: ten keyboard minutes and the walk (0.75-1.25 hours a day)", (0.75, 1.25), ("quest60", "skin60", "fish60"), True),
]
HOURS_PER_LEVEL_SCALE = (1.0, 1.4)    # ASSUMED: 45-60 levels take 1.0-1.4x his measured hours a level at 42-45
MOONCLOTH_LOW = 0.5                   # the low side: Mooncloth at half today's price by the time he makes it


def simulate(as_of: date, gold: float, l60: date, pre: float, post: float, mooncloth: float | None, raid: float,
             goal: float, horizon: int = 3 * 365) -> tuple[date | None, date | None]:
    """(the mount day, the day Tailoring is bought). Enchanting is paid tomorrow; Tailoring when the gold covers it,
    no earlier than two weeks before 60, and the first Mooncloth comes a week after it (crafting to 230) at
    `mooncloth` gold a day; the raid kit every Tuesday from the later of Jan 12 and 60."""
    have, tailor, d = gold, None, as_of
    raid_start = max(date(2027, 1, 12), l60)
    for i in range(1, horizon + 1):
        d = as_of + timedelta(days=i)
        have += pre if d < l60 else post
        if i == 1:
            have -= ENCHANTING_COST
        if mooncloth is not None and tailor is None and d >= l60 - timedelta(days=14) and have >= TAILORING_COST:
            have -= TAILORING_COST
            tailor = d
        if tailor is not None and d >= tailor + timedelta(days=7):
            have += mooncloth or 0.0
        if raid and d >= raid_start and d.weekday() == 1:
            have -= raid
        if have >= goal:
            return d, tailor
    return None, tailor


def patterns(rec: dict, acts: list[dict], gold_now: float, as_of: date) -> list[dict]:
    sr = rec.get("rates") or {}
    by = {"skin60": "Skin a beast zone at 60", "dungeon": "Dungeon runs", "quest60": "Quest at 60",
          "fish60": "Fish a 55-60 water", "moon": "Mooncloth"}
    pick = {k: next((a for a in acts if a["activity"].startswith(p)), None) for k, p in by.items()}
    lvl_g_min = ((sr["quest"][0] + sr["haul"][0]) if sr else 0.0, (sr["quest"][1] + sr["haul"][1]) if sr else 0.0)
    hpl = sr.get("hours_per_level") or 6.5
    level = (rec.get("levels") or [[None, 45]])[-1][1]
    left = 60 - level
    moon = pick["moon"]
    out = []
    for name, hours, mix, mooncloth in PATTERNS:
        acts60 = [pick[m] for m in mix if pick[m]]
        g60 = (float(pd.Series([a["lo"] for a in acts60]).median()) * 60 / C,
               float(pd.Series([a["hi"] for a in acts60]).median()) * 60 / C)
        pre = (lvl_g_min[0] * 60 * hours[0] / C, lvl_g_min[1] * 60 * hours[1] / C)
        post = (g60[0] * hours[0], g60[1] * hours[1])
        mday = (moon["cap_g_day"] * MOONCLOTH_LOW, moon["cap_g_day"]) if (moon and mooncloth) else (None, None)
        res = {"pattern": name, "hours": hours, "g60_per_h": g60, "pre_g_day": pre, "post_g_day": post,
               "mooncloth_g_day": mday, "dates": {}}
        mid_h = sum(hours) / 2
        cases = {"early": (pre[1], post[1], mday[1], math.ceil(left * hpl * HOURS_PER_LEVEL_SCALE[0] / hours[1]),
                           EPIC_MOUNT[0], RAID_KIT_WEEK[0]),
                 "middle": (sum(lvl_g_min) / 2 * 60 * mid_h / C, sum(g60) / 2 * mid_h,
                            (sum(mday) / 2 if mday[0] is not None else None),
                            math.ceil(left * hpl * sum(HOURS_PER_LEVEL_SCALE) / 2 / mid_h), EPIC_MOUNT[0],
                            sum(RAID_KIT_WEEK) / 2),
                 "late": (pre[0], post[0], mday[0], math.ceil(left * hpl * HOURS_PER_LEVEL_SCALE[1] / hours[0]),
                          EPIC_MOUNT[1], RAID_KIT_WEEK[1])}
        for tag, (pre_g, post_g, moon_g, d60, goal, kit) in cases.items():
            l60 = as_of + timedelta(days=d60)
            row = {"level60": l60.isoformat(), "goal": goal, "pre": pre_g, "post": post_g, "moon": moon_g}
            for raid_tag, raid in (("no_raid", 0.0), ("raid", kit)):
                d, tailor = simulate(as_of, gold_now, l60, pre_g, post_g, moon_g, raid, goal)
                row[raid_tag] = _iso(d)
                row["tailoring"] = _iso(tailor)
            res["dates"][tag] = row
        out.append(res)
    return out


def _iso(d: date | None) -> str | None:
    return d.isoformat() if d else None


# ------------------------------------------------------------------------------------------------ report
def report(rec: dict, mk: pd.DataFrame, acts: list[dict], pats: list[dict]) -> str:
    L = []
    a = L.append
    a(f"his log {rec['log_from'][:16]} to {rec['log_to'][:16]} UTC")
    a("\n== 1a. sales by source, all of the log (net of the cut, before deposits)")
    for k, v in rec["sales_by_source"].items():
        a(f"  {g(v):>9s}  {k}")
    a(f"  bought to trade {g(rec['buys_to_trade'])}, bought to use {g(rec['buys_to_use'])}, deposits {g(rec['deposits'])};"
      f" trades net of cost and lost deposits {g(rec['trades_net'])}")
    a("\n== 1b. by market day (gold points: the latest sync of each day; 'rest' = quest gold, loot coin, merchant"
      " sales, less training, repairs, merchant buys; the riding day carries the purchase)")
    for d in rec["days"]:
        p = d["parts"]
        sale = sum(v for k, v in p.items() if k.startswith("sale:"))
        trade_sale = sum(v for k, v in p.items() if k.startswith("sale:AH trades"))
        a(f"  {d['day']}  gold {g(d['gold']):>8s}  change {g(d['change']):>8s}  sales {g(sale):>7s} (trades {g(trade_sale)})"
          f"  buys {g(p.get('buy:trade', 0) + p.get('buy:use', 0)):>7s}  deposits {g(p.get('deposit', 0)):>6s}"
          f"  rest {g(d['rest']):>8s}")
    a("\n== 1c. play sessions (the synced addon file's sessionStart to writtenAt; main character)")
    for x in rec["sessions"]:
        hv = sum(n * float(mk.loc[mk['item'] == i, 'net'].iloc[0]) for i, n in x["gains"].items()
                 if (mk["item"] == i).any())
        a(f"  {x['start'][5:16]}  {x['minutes']:4d} min  level {x['level_from']}->{x['level_to']}  change {g(x['change']):>8s}"
          f"  logged {', '.join(f'{k} {g(v)}' for k, v in x['logged'].items()) or '-'}  rest {g(x['rest'])}"
          f"  haul {sum(x['gains'].values())} units ~{g(hv)} at the floor")
    md = rec.get("minutes_by_phoenix_day") or {}
    if md:
        a("  logged-in minutes by Phoenix day (the first and last days are partial): "
          + ", ".join(f"{k[5:]} {v}" for k, v in md.items()))
    sr = rec.get("rates") or {}
    ride = [x for x in rec["sessions"] if x["change"] <= -40 * C]
    if ride and sr:
        x = ride[0]
        lo, hi = sr["quest"][0] * x["minutes"] - x["rest"], sr["quest"][1] * x["minutes"] - x["rest"]
        rec["riding_cost"] = (lo, hi)
        a(f"  the riding purchase: that session's unexplained money {g(x['rest'])} over {x['minutes']} min; at his"
          f" questing rate (quartiles) the session also earned {g(sr['quest'][0] * x['minutes'])} to"
          f" {g(sr['quest'][1] * x['minutes'])}, so riding cost {g(lo)} to {g(hi)}")
    c = rec["catches"]
    a(f"\n== 1d. catches: {c['n']} on {c['days']} days; {c['burst_gaps']} gaps inside bursts, median {c['burst_median_s']}"
      f" s (mean {c['burst_mean_s'] and round(c['burst_mean_s'], 1)} s); other gaps median {c['other_gaps_median_min'] and round(c['other_gaps_median_min'])} min")
    a(f"\n== 1e. his listings: {rec['sell_through']:.0%} of units posted sold; goods with 20+ units posted")
    for r in rec["listings"][:20]:
        a(f"  {r['good'][:28]:28s} posted {r['posted']:5d} sold {r['sold']:5d} expired {r['expired']:4d} on {r['post_days']} days")
    a("  his listings against the house's cap (units a posting day, sold share; cap = his share of a day's buyers)")
    for r in rec["listings"][:20]:
        m = mk[mk["item"] == r["item"]]
        if m.empty:
            continue
        m = m.iloc[0]
        a(f"    {r['good'][:28]:28s} {r['posted'] / max(1, r['post_days']):6.0f} a day, {r['sold'] / r['posted']:4.0%} sold;"
          f" cap {m['cap_lo']:.0f}-{m['cap_hi']:.0f} a day, certain sales {m['sure']:.0f}, floor {s(m['floor'])}")
    v = rec["visits"]
    a(f"\n== 1f. AH visits: {len(v)}, {sum(x['minutes'] for x in v):.0f} posting minutes, {sum(x['units'] for x in v)} units,"
      f" brought {g(sum(x['brought'] for x in v))} after deposits")
    a(f"\n== 2. what house 114 absorbs (valid days {', '.join(mk.attrs.get('days', []))})")
    a("  good                         floor     net   merchant  certain/day  count/day  depth@floor  listed   his cap/day")
    for _, r in mk.sort_values(["kind", "net"], ascending=[True, False]).iterrows():
        a(f"  {r['kind'][:8]:8s} {r['good'][:22]:22s} {s(r['floor']):>8s} {s(r['net']):>7s} {s(r['vendor']):>8s}"
          f" {r['sure']:10.0f} {r['count']:10.0f} {r['d5'] if r['d5'] is not None else float('nan'):11.0f}"
          f" {r['listed']:8.0f}   {r['cap_lo']:.0f}-{r['cap_hi']:.0f}")
    sr = rec.get("rates") or {}
    if sr:
        a(f"\n== 1g. per logged-in minute ({sr['n']} sessions, {sr['minutes']} min): questing {s(sr['quest_pooled'])}/min,"
          f" haul {s(sr['haul_pooled'])}/min; {sr['levels']} levels in {sr['level_minutes']} min"
          f" ({sr['hours_per_level'] and round(sr['hours_per_level'], 1)} h a level)")
        a("  the haul by kind, a logged-in minute: " + ", ".join(f"{k} {s(v)}" for k, v in sr["haul_by_kind"].items()))
    v = rec["visits"]
    mins = sum(x["minutes"] for x in v)
    if mins:
        b_ = sum(x["brought"] for x in v)
        a(f"  a selling trip turns {s(b_ / mins / 2)} to {s(b_ / mins)} of goods into gold a posting minute"
          " (the low end doubles the minutes for the walk to the auction house)")
    a("\n== 2b. cooking what he catches (dish net less raw net, a raw unit; spices and water not counted)")
    for raw_n, dish in COOKED_FROM:
        r0, r1 = mk[mk["good"] == raw_n], mk[mk["good"] == dish]
        if len(r0) and len(r1):
            a(f"  {raw_n} {s(r0.iloc[0]['net'])} -> {dish} {s(r1.iloc[0]['net'])}: {s(r1.iloc[0]['net'] - r0.iloc[0]['net'])}"
              f" (certain sales of the dish {r1.iloc[0]['sure']:.0f} a day)")
    ds = rec["days"]
    if ds:
        a("\n== 1h. gold made by period (gold points; riding added back at "
          f"{RIDING_ADDED}g on its day)")
        for a0, b0 in (("2026-11-27", "2026-12-06"), ("2026-12-06", "2026-12-13"), ("2026-11-27", "2026-12-13")):
            g0 = next((d["gold"] - d["change"] for d in ds if d["day"] > a0), None)
            sel = [d for d in ds if a0 < d["day"] <= b0]
            if not sel or g0 is None:
                continue
            ch = sum(d["change"] for d in sel) + (RIDING_ADDED * C if any(d["change"] <= -40 * C for d in sel) else 0)
            n = (date.fromisoformat(sel[-1]["day"]) - date.fromisoformat(a0)).days
            sales = sum(v for d in sel for k, v in d["parts"].items() if k.startswith("sale:"))
            a(f"  {a0} to {sel[-1]['day']}: {g(ch)} in {n} days = {g(ch / n)} a day (sales {g(sales)})")
    a("\n== 3. gold a minute (silver), ranked by the middle of the range")
    for r in acts:
        extra = ""
        if r.get("binds_min"):
            extra = f"; a cap binds after ~{r['binds_min']:.0f} min a day"
        if r.get("cap_g_day"):
            extra = f"; at most {r['cap_g_day']:.1f}g a day"
        a(f"  {s(r['lo']):>7s} - {s(r['hi']):>7s}  [{r['when']}] {r['activity']}  ({r['source']}{extra})")
    a("\n== 4. the epic mount under three play patterns (gold now "
      f"{g(rec['days'][-1]['gold'] if rec['days'] else 0)}; Enchanting {ENCHANTING_COST}g first, Tailoring "
      f"{TAILORING_COST}g where Mooncloth is in the plan, raid kit {RAID_KIT_WEEK[0]}-{RAID_KIT_WEEK[1]}g a week)")
    for p in pats:
        mc = p["mooncloth_g_day"]
        a(f"  {p['pattern']}: before 60 {p['pre_g_day'][0]:.1f}-{p['pre_g_day'][1]:.1f} g/day; at 60"
          f" {p['g60_per_h'][0]:.1f}-{p['g60_per_h'][1]:.1f} g/h = {p['post_g_day'][0]:.1f}-{p['post_g_day'][1]:.1f}"
          f" g/day" + (f" + Mooncloth {mc[0]:.1f}-{mc[1]:.1f} g/day" if mc[0] is not None else ""))
        for k, d in p["dates"].items():
            a(f"     {k:6s}: {d['pre']:.1f} then {d['post']:.1f} g/day; 60 on {d['level60']}; {d['goal']}g mount {d['no_raid']} without the raid kit,"
              f" {d['raid']} with it" + (f"; Tailoring bought {d['tailoring']}" if d.get("tailoring") else ""))
    return "\n".join(L)


def run(data: Path, git_repo: Path | None, git_ref: str, house: int, as_of: date | None) -> dict:
    info, ids = item_tables(data)
    rec = his_record(data, info, git_repo, git_ref)
    rec["green_vendor"] = green_vendor_prices(info)
    mk = market(data, house, info, ids, rec["sell_through"], {r["item"]: "his posts" for r in rec["listings"]})
    rec["rates"] = session_rates(rec, mk)
    acts = activities(mk, rec)
    gh = rec["days"][-1]["gold"] if rec["days"] else 0
    as_of = as_of or date.fromisoformat(rec["log_to"][:10])
    pats = patterns(rec, acts, gh / C, as_of)
    return {"record": rec, "market": mk, "activities": acts, "patterns": pats}


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("data", type=Path, help="a copy of the data branch")
    ap.add_argument("--git-repo", type=Path, help="a clone holding the data branch (sessions, bags, money)")
    ap.add_argument("--git-ref", default="origin/data")
    ap.add_argument("--house", type=int, default=114)
    ap.add_argument("--as-of", type=date.fromisoformat)
    ap.add_argument("--json", type=Path, help="also write the numbers here (outside the repository)")
    a = ap.parse_args()
    res = run(a.data, a.git_repo, a.git_ref, a.house, a.as_of)
    print(report(res["record"], res["market"], res["activities"], res["patterns"]))
    if a.json:
        out = dict(res)
        out["market"] = res["market"].to_dict(orient="records")
        out["record"] = {k: v for k, v in res["record"].items() if k != "green_vendor"}
        a.json.write_text(json.dumps(out, indent=1, default=str), encoding="utf-8")


if __name__ == "__main__":
    main()
