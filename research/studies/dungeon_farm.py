#!/usr/bin/env python3
"""Solo dungeon runs for Bind-on-Equip blueprints: expected gold a run and an hour, with the drop chance unknown.

Forever's camping blueprints (tier 2: Tanning Rack, Journeyman Campfire, Fishing Rack, Fermenter, Spinning Wheel ...)
drop from dungeon bosses and are traded on the auction house. No first-hand drop chance is published: one database
(foreverchanges.pro) shows 4.7% to 9% for each boss, figures with no sample size, and the same site shows one
blueprint at 18 in 16,486 kills (a dungeon's creatures together, it seems). So the drop chance is a Beta prior, wide
on purpose (default mean 7%, worth 12 kills: its 90% interval runs from about 0.3% to 22%), and his own kills move
it (`posterior`): the addon's loot log records every corpse he loots with its creature's NPC id (`npc`, from Dec 2,
2026), so a boss looted without a blueprint is a kill counted as surely as one with.

A run is worth: for each boss on the route, chance x the blueprint's net (the house's usual low less an undercut and
the 5% cut, a lost deposit allowed for), plus what the trash leaves (coin and grey items a kill, cloth, skins, the
odd green to a merchant). An hour holds at most RESET_CAP runs (Forever's Nov 20 hotfix: five instances an hour),
and a session pays the walk there once. Clear times, kills a run and trash are ASSUMPTIONS for a level-38 shadow
priest (ranges, stated per run in RUNS); the prices and the sales a day are the house's own hourly rows. The
break-even chance is the common drop chance at which a run pays as much an hour as his best alternative (default 2g
an hour, Stranglethorn skinning at 1.35g to 4.2g in farm_value.py).

Sales a day for a blueprint: blueprints are single-item auctions, so the hourly rows' `sold_sure` is always 0 and
`sold_lo` (whole listings gone from the cheap end) is an upper bound. Before market day Dec 1, 2026 that count also
took cancelled listings as sold and ran about five times higher than after (Tanning Rack 27 to 29 a day, then about
6). `--since` (default 2026-12-01) counts from the new series when it has a day.

Derived numbers only; the script prints a table and writes nothing into the repository. No outside prices.

Run:  python research/studies/dungeon_farm.py --arch /tmp/arch --hourly datastore/hourly/114 \
          --static datastore/static --loot datastore/ledger/loot --alt 2.0
"""
from __future__ import annotations

import argparse
import json
import math
from pathlib import Path

import pandas as pd

CUT = 0.05
RESET_CAP = 5               # instances entered an hour (Nov 20, 2026 hotfix; was 10)
UNDERCUT = 0.03             # he posts a little under the low to sell inside a day or two
DEPOSIT = 0.60 * 375        # a 24-hour listing of a blueprint (merchant price 3s75); one lost per sale allowed
PRIOR_MEAN, PRIOR_K = 0.07, 12.0


# --- the drop chance --------------------------------------------------------------------------------------------
def beta_prior(mean: float = PRIOR_MEAN, k: float = PRIOR_K) -> tuple[float, float]:
    """Beta(a, b) with the given mean, worth `k` kills of evidence."""
    return mean * k, (1 - mean) * k


def posterior(a: float, b: float, kills: int, drops: int) -> tuple[float, float]:
    """The Beta after `kills` kills that left `drops` blueprints."""
    if drops > kills or drops < 0:
        raise ValueError("drops must lie between 0 and kills")
    return a + drops, b + kills - drops


def _betacf(a: float, b: float, x: float) -> float:
    """Continued fraction of the incomplete beta (Numerical Recipes, betacf)."""
    qab, qap, qam = a + b, a + 1, a - 1
    c, d = 1.0, 1 - qab * x / qap
    d = 1 / (d if abs(d) > 1e-300 else 1e-300)
    h = d
    for m in range(1, 300):
        m2 = 2 * m
        aa = m * (b - m) * x / ((qam + m2) * (a + m2))
        d = 1 + aa * d
        d = 1 / (d if abs(d) > 1e-300 else 1e-300)
        c = 1 + aa / c if abs(1 + aa / c) > 1e-300 else 1e-300
        h *= d * c
        aa = -(a + m) * (qab + m) * x / ((a + m2) * (qap + m2))
        d = 1 + aa * d
        d = 1 / (d if abs(d) > 1e-300 else 1e-300)
        c = 1 + aa / c if abs(1 + aa / c) > 1e-300 else 1e-300
        de = d * c
        h *= de
        if abs(de - 1) < 1e-12:
            break
    return h


def beta_cdf(x: float, a: float, b: float) -> float:
    """The regularized incomplete beta I_x(a, b)."""
    if x <= 0:
        return 0.0
    if x >= 1:
        return 1.0
    lb = math.lgamma(a + b) - math.lgamma(a) - math.lgamma(b) + a * math.log(x) + b * math.log(1 - x)
    if x < (a + 1) / (a + b + 2):
        return math.exp(lb) * _betacf(a, b, x) / a
    return 1 - math.exp(lb) * _betacf(b, a, 1 - x) / b


def beta_quantile(q: float, a: float, b: float) -> float:
    lo, hi = 0.0, 1.0
    for _ in range(80):
        mid = (lo + hi) / 2
        if beta_cdf(mid, a, b) < q:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


def chance_of_none(p: float, kills: int) -> float:
    """How likely `kills` kills leave nothing at drop chance p: the dry streak he should expect."""
    return (1 - p) ** kills


# --- a run --------------------------------------------------------------------------------------------------------
# Assumptions for a level-38 shadow priest (99 spell damage), on foot from Undercity. Minutes are boss-to-boss clears
# including drinking and the run back out; kills are the corpses on the way; coin+grey is copper a kill (Classic
# rules of thumb for mobs of that level: Classic's coin a kill grows with mob level, about 10-25c at 20-25 and 25-50c
# at 28-35, greys about as much again). None of this is measured: his loot log replaces it (yield per zone).
RUNS = [
    {"name": "Ruins of Lordaeron: Rath'mael", "travel": 2, "minutes": (12, 20), "kills": (25, 40), "mob": "15-22",
     "coin_grey": (12, 35), "cloth": {"Linen Cloth": (0.15, 0.3), "Wool Cloth": (0.05, 0.15)}, "skins": {},
     "drops": [{"boss": "Rath'mael", "npc": None, "item": "Blueprint: Fermenter", "site": 0.073},
               {"boss": "Rath'mael", "npc": None, "item": "Blueprint: Arcane Salvager", "site": 0.065}],
     "access": "entrance inside Undercity; a Forever dungeon for 15-22: every mob is grey to him",
     "solo": "certain at 38 (mobs 16+ levels under him)"},
    {"name": "Shadowfang Keep: Razorclaw only", "travel": 12, "minutes": (10, 16), "kills": (20, 30), "mob": "20-26",
     "coin_grey": (20, 45), "cloth": {"Linen Cloth": (0.1, 0.2), "Wool Cloth": (0.15, 0.3)},
     "skins": {"Medium Leather": (0.05, 0.15)},
     "drops": [{"boss": "Razorclaw the Butcher", "npc": 3886, "item": "Blueprint: Tanning Rack", "site": 0.079}],
     "access": "Silverpine, south of the Sepulcher: a 10-15 minute run from Undercity, once a session",
     "solo": "likely at 38 (elites 20-26); the courtyard opens after Deathstalker Adamant's prison"},
    {"name": "Shadowfang Keep: Razorclaw + Springvale", "travel": 12, "minutes": (20, 30), "kills": (45, 65),
     "mob": "20-26", "coin_grey": (20, 45), "cloth": {"Linen Cloth": (0.1, 0.2), "Wool Cloth": (0.15, 0.3)},
     "skins": {"Medium Leather": (0.05, 0.15)},
     "drops": [{"boss": "Razorclaw the Butcher", "npc": 3886, "item": "Blueprint: Tanning Rack", "site": 0.079},
               {"boss": "Commander Springvale", "npc": 4278, "item": "Blueprint: Toxin Study", "site": 0.073}],
     "access": "as above", "solo": "likely at 38"},
    {"name": "Blackfathom Deeps: Gelihast", "travel": 35, "minutes": (12, 20), "kills": (20, 35), "mob": "22-28",
     "coin_grey": (20, 50), "cloth": {"Wool Cloth": (0.1, 0.25), "Silk Cloth": (0.02, 0.08)}, "skins": {},
     "drops": [{"boss": "Gelihast", "npc": 6243, "item": "Blueprint: Fishing Rack", "site": 0.09}],
     "access": "Ashenvale's Zoram Strand: zeppelin to Orgrimmar, then the Zoram'gar flight if he has it",
     "solo": "likely at 38 (a swim; murloc packs before Gelihast)"},
    {"name": "Wailing Caverns: Anacondra + Serpentis", "travel": 30, "minutes": (20, 30), "kills": (35, 55),
     "mob": "17-25", "coin_grey": (15, 40), "cloth": {"Linen Cloth": (0.05, 0.15), "Wool Cloth": (0.05, 0.1)},
     "skins": {"Medium Leather": (0.2, 0.4), "Deviate Scale": (0.1, 0.25), "Perfect Deviate Scale": (0.01, 0.03)},
     "drops": [{"boss": "Lady Anacondra", "npc": 3671, "item": "Blueprint: Field Guide", "site": 0.047},
               {"boss": "Lord Serpentis", "npc": 3673, "item": "Blueprint: Journeyman Campfire", "site": 0.08}],
     "access": "the Barrens: zeppelin to Orgrimmar, Crossroads flight, a short run",
     "solo": "certain at 38; the cave is a maze, the slow part is the walk"},
    {"name": "City of Dalaran: Unstable Sentinel + Shade", "travel": 12, "minutes": (35, 55), "kills": (60, 90),
     "mob": "28-35", "coin_grey": (30, 70), "cloth": {"Wool Cloth": (0.1, 0.2), "Silk Cloth": (0.15, 0.35)},
     "skins": {},
     "drops": [{"boss": "Unstable Sentinel", "npc": None, "item": "Blueprint: Spinning Wheel", "site": 0.085},
               {"boss": "Shade of the Archmage", "npc": None, "item": "Blueprint: Arcane Salvager", "site": 0.076}],
     "access": "Horde key: Magus Wordeen Voidglare's chain in Tarren Mill; then the Sepulcher entrance in Silverpine",
     "solo": "uncertain: 8 bosses, elites up to 35, the Sentinel is the 7th; try one run before counting on it"},
    {"name": "Razorfen Kraul: Charlga", "travel": 30, "minutes": (35, 50), "kills": (60, 85), "mob": "29-38",
     "coin_grey": (30, 70), "cloth": {"Wool Cloth": (0.05, 0.15), "Silk Cloth": (0.1, 0.25)},
     "skins": {"Medium Leather": (0.05, 0.15)},
     "drops": [{"boss": "Charlga Razorflank", "npc": 4421, "item": "Blueprint: Arcane Salvager", "site": 0.07}],
     "access": "the southern Barrens", "solo": "risky at 38: elites at his level"},
    {"name": "Scarlet Library: Loksey", "travel": 8, "minutes": (10, 18), "kills": (12, 25), "mob": "33-40",
     "coin_grey": (40, 80), "cloth": {"Silk Cloth": (0.2, 0.35), "Mageweave Cloth": (0.05, 0.15)}, "skins": {},
     "drops": [{"boss": "Houndmaster Loksey", "npc": 3974, "item": "Blueprint: Trapper's Workbench", "site": 0.04}],
     "access": "Tirisfal, close to Undercity", "solo": "hard at 38: linked elites at his level"},
]
GREEN = (0.008, 0.02)       # greens a kill (Classic's rule of thumb), sold to a merchant
GREEN_VENDOR = (800, 2500)  # copper a green of level 20-35 at a merchant (a guess)


def blueprint_net(low: float) -> float:
    """What one blueprint nets after the undercut, the cut and a deposit allowance (copper)."""
    return max(0.0, low * (1 - UNDERCUT) * (1 - CUT) - DEPOSIT)


def trash_value(run: dict, prices: dict, k: int) -> float:
    """Copper of coin, greys, cloth, skins and greens a clear leaves, at the low (k=0) or high (k=1) end."""
    kills = run["kills"][k]
    v = kills * run["coin_grey"][k] + kills * GREEN[k] * GREEN_VENDOR[k]
    for name, rate in {**run["cloth"], **run["skins"]}.items():
        v += kills * rate[k] * prices.get(name, 0.0)
    return v


def runs_an_hour(minutes: float) -> float:
    return min(60.0 / minutes, float(RESET_CAP))


def per_hour(run_value: float, minutes: float, *, session_min: float = 90, travel: float = 0) -> float:
    """Copper an hour over a session: `session_min` of runs and one walk there."""
    runs = session_min / 60 * runs_an_hour(minutes)
    return run_value * runs / ((session_min + travel) / 60)


def break_even(alt_per_hour: float, minutes: float, trash: float, nets: list[float], *, session_min: float = 90,
               travel: float = 0) -> float | None:
    """The common drop chance at which a run pays `alt_per_hour` (copper); None if the trash alone beats it."""
    need = alt_per_hour * ((session_min + travel) / 60) / (session_min / 60 * runs_an_hour(minutes)) - trash
    if need <= 0:
        return 0.0
    total = sum(nets)
    return need / total if total > 0 else None


# --- his kills, from the loot log --------------------------------------------------------------------------------
def read_loot(path: Path | None) -> list[dict]:
    rows: list[dict] = []
    if path and Path(path).exists():
        for f in sorted(Path(path).glob("*.jsonl")):
            rows += [json.loads(line) for line in open(f, encoding="utf-8") if line.strip()]
    return rows


def kills_and_drops(loot: list[dict], npc: int | None, item: int, gap: float = 120.0) -> tuple[int, int]:
    """Kills of one boss (its corpse's loot windows, a window reopened within `gap` seconds counted once) and the
    windows of them that held the blueprint."""
    if npc is None:
        return 0, 0
    kills = drops = 0
    last = None
    for r in sorted((r for r in loot if r.get("npc") == npc), key=lambda r: r.get("t", 0)):
        got = any(int(x.get("i", 0)) == item for x in r.get("items") or [])
        if last is not None and r.get("t", 0) - last["t"] <= gap:
            if got and not last["got"]:
                drops += 1
                last["got"] = True
            continue
        kills += 1
        drops += int(got)
        last = {"t": r.get("t", 0), "got": got}
    return kills, drops


def npcs_by_zone(loot: list[dict], zones: set[str] | None = None) -> dict[str, dict[int, int]]:
    """Corpses looted per creature id in each zone: in a dungeon a boss is the id looted once a run, which names
    Forever's new bosses (Rath'mael, the Unstable Sentinel) whose ids no database gives yet."""
    out: dict[str, dict[int, int]] = {}
    for r in loot:
        if r.get("npc") is None or (zones and r.get("zone") not in zones):
            continue
        z = out.setdefault(r.get("zone") or "?", {})
        z[int(r["npc"])] = z.get(int(r["npc"]), 0) + 1
    return out


# --- the house ----------------------------------------------------------------------------------------------------
def read_hourly(arch: Path | None, hourly: Path | None, house: int) -> pd.DataFrame:
    frames = []
    if arch:
        frames += [pd.read_csv(f) for f in sorted(Path(arch).glob(f"h{house}_*.csv.gz"))]
    if hourly:
        frames += [pd.read_csv(f) for f in sorted(Path(hourly).rglob("*.csv"))]
    if not frames:
        raise SystemExit("no hourly rows found")
    df = pd.concat(frames, ignore_index=True).drop_duplicates(["ts", "item"], keep="last")
    df["ts"] = pd.to_datetime(df["ts"], utc=True)
    return df


def item_market(df: pd.DataFrame, item: int, *, hours: int = 48, since: str = "2026-12-01") -> dict:
    """The usual low (median hourly lowest over the last `hours`), the low on each market day, listings standing,
    and listings gone a day (sold_lo scaled to 24 hours; from `since` when that series has a day)."""
    g = df[df["item"] == item]
    if g.empty:
        return {}
    end = g["ts"].max()
    day = (g["ts"] - pd.Timedelta(hours=10)).dt.date
    daily = g.assign(day=day).groupby("day").agg(low=("min", "median"), gone=("sold_lo", lambda s: s.clip(lower=0).sum()),
                                                 hrs=("gap_h", lambda s: s.clip(lower=0).sum()), n=("n", "median"))
    daily = daily[daily["hrs"] >= 6]
    daily["per_day"] = daily["gone"] * 24 / daily["hrs"].clip(upper=24)
    new = daily[daily.index >= pd.Timestamp(since).date()]
    return {"low": float(g[g["ts"] > end - pd.Timedelta(hours=hours)]["min"].median()),
            "lows": {str(d): float(v) for d, v in daily["low"].items()},
            "listed": float(g[g["ts"] > end - pd.Timedelta(hours=hours)]["n"].median()),
            "gone_day": float(new["per_day"].median()) if len(new) else float(daily["per_day"].median()),
            "gone_day_old": float(daily[daily.index < pd.Timestamp(since).date()]["per_day"].median())
            if (daily.index < pd.Timestamp(since).date()).any() else float("nan"),
            "new_series": bool(len(new))}


def money(c: float | None) -> str:
    if c is None or (isinstance(c, float) and math.isnan(c)):
        return "-"
    c = int(round(c))
    sign = "-" if c < 0 else ""
    c = abs(c)
    g, s = c // 10000, (c // 100) % 100
    return sign + (f"{g}g{s:02d}" if g else f"{s}s{c % 100:02d}")


def evaluate(run: dict, market: dict, ids: dict, prices: dict, loot: list[dict], *, alt: float,
             session_min: float = 90, prior_k: float = PRIOR_K, use_site: bool = False) -> dict:
    """Per run and per hour, low / central / high, and the break-even chance. Low: the posterior's 5% chance, the
    slow clear and the lean trash; high: its 95%, the fast clear and the rich trash; central: the posterior mean."""
    drops = []
    for d in run["drops"]:
        i = ids.get(d["item"])
        m = market.get(i) or {}
        a, b = beta_prior(d["site"] if use_site else PRIOR_MEAN, prior_k)
        kills, got = kills_and_drops(loot, d.get("npc"), i or -1)
        a, b = posterior(a, b, kills, got)
        drops.append({**d, "id": i, "low": m.get("low"), "net": blueprint_net(m.get("low") or 0), "kills": kills,
                      "got": got, "p": (beta_quantile(0.05, a, b), a / (a + b), beta_quantile(0.95, a, b)),
                      "gone_day": m.get("gone_day"), "listed": m.get("listed"), "lows": m.get("lows", {})})
    out = {"run": run, "drops": drops}
    trash = (trash_value(run, prices, 0), trash_value(run, prices, 1))
    for key, k_p, k_t, minutes in (("low", 0, 0, run["minutes"][1]), ("mid", 1, None, sum(run["minutes"]) / 2),
                                   ("high", 2, 1, run["minutes"][0])):
        t = sum(trash) / 2 if k_t is None else trash[k_t]
        v = t + sum(d["p"][k_p] * d["net"] for d in drops)
        out[key] = {"run": v, "hour": per_hour(v, minutes, session_min=session_min, travel=run["travel"]),
                    "trash": t}
    mid_min = sum(run["minutes"]) / 2
    out["break_even"] = break_even(alt * 10000, mid_min, sum(trash) / 2, [d["net"] for d in drops],
                                   session_min=session_min, travel=run["travel"])
    return out


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--arch", type=Path)
    ap.add_argument("--hourly", type=Path)
    ap.add_argument("--static", type=Path, required=True)
    ap.add_argument("--house", type=int, default=114)
    ap.add_argument("--loot", type=Path, help="the data branch's ledger/loot (his loot windows)")
    ap.add_argument("--alt", type=float, default=2.0, help="his best other gold an hour, in gold")
    ap.add_argument("--session", type=float, default=90, help="minutes of runs a session")
    ap.add_argument("--prior-k", type=float, default=PRIOR_K, help="kills the prior is worth")
    ap.add_argument("--site", action="store_true", help="center each prior on the database's figure, not 7%%")
    ap.add_argument("--since", default="2026-12-01", help="first market day of the buyer's-order sales count")
    ap.add_argument("--json", type=Path, help="also write the table here (outside the repository)")
    a = ap.parse_args()

    df = read_hourly(a.arch, a.hourly, a.house)
    ids, sell = {}, {}
    for line in open(a.static / "items.jsonl", encoding="utf-8"):
        d = json.loads(line)
        if d.get("name") and d.get("id"):
            if d["name"] not in ids or int(d["id"]) in set(df["item"].unique()):
                ids[d["name"]] = int(d["id"])
            if d.get("sell") is not None:
                sell.setdefault(int(d["id"]), float(d["sell"]))
    wanted = {d["item"] for r in RUNS for d in r["drops"]}
    wanted |= {n for r in RUNS for n in {**r["cloth"], **r["skins"]}}
    market = {ids[n]: item_market(df, ids[n], since=a.since) for n in wanted if n in ids}
    prices = {}
    for n in {n for r in RUNS for n in {**r["cloth"], **r["skins"]}}:
        m = market.get(ids.get(n)) or {}
        prices[n] = max((m.get("low") or 0) * (1 - CUT), sell.get(ids.get(n), 0))
    loot = read_loot(a.loot)
    res = [evaluate(r, market, ids, prices, loot, alt=a.alt, session_min=a.session, prior_k=a.prior_k,
                    use_site=a.site) for r in RUNS]
    res.sort(key=lambda x: -x["mid"]["hour"])

    print(f"house {a.house}; prior Beta mean {'site figure' if a.site else PRIOR_MEAN} worth {a.prior_k:g} kills; "
          f"{RESET_CAP} instances an hour; session {a.session:g} min; alternative {a.alt:g}g an hour\n")
    print(f"{'run':44s} {'a run (low/mid/high)':>24s} {'an hour (low/mid/high)':>26s} {'trash':>7s} {'break-even p':>12s}")
    for x in res:
        be = x["break_even"]
        print(f"{x['run']['name']:44s} {money(x['low']['run']):>7s} {money(x['mid']['run']):>7s} "
              f"{money(x['high']['run']):>8s}  {money(x['low']['hour']):>8s} {money(x['mid']['hour']):>8s} "
              f"{money(x['high']['hour']):>8s} {money(x['mid']['trash']):>7s} "
              f"{'-' if be is None else f'{be:.1%}':>12s}")
    print("\nblueprints (usual low; lows by market day; listings standing; listings gone a day, new count / old)")
    seen = set()
    for x in res:
        for d in x["drops"]:
            if d["item"] in seen:
                continue
            seen.add(d["item"])
            m = market.get(d["id"]) or {}
            lows = " ".join(money(v) for v in d["lows"].values())
            print(f"  {d['item']:34s} {money(d['low']):>7s} net {money(d['net']):>7s}  [{lows}]  listed "
                  f"{d['listed'] or 0:.0f}  gone {m.get('gone_day', float('nan')):.0f}/{m.get('gone_day_old', float('nan')):.0f} a day"
                  f"  his kills {d['kills']}, drops {d['got']}, p {d['p'][0]:.1%}-{d['p'][1]:.1%}-{d['p'][2]:.1%}")
    for zone, npcs in sorted(npcs_by_zone(loot).items()):
        top = sorted(npcs.items(), key=lambda kv: kv[1])[:12]
        print(f"  {zone}: corpses by npc id (fewest first: bosses) " + ", ".join(f"{i}x{n}" for i, n in top))
    print("\ndry streaks: chance that 10 / 20 / 30 kills leave nothing, at 3% / 7% / 15%")
    for p in (0.03, 0.07, 0.15):
        print(f"  p={p:.0%}: " + " / ".join(f"{chance_of_none(p, k):.0%}" for k in (10, 20, 30)))
    if a.json:
        a.json.write_text(json.dumps([{"run": x["run"]["name"], "low": x["low"], "mid": x["mid"], "high": x["high"],
                                       "break_even": x["break_even"],
                                       "drops": [{k: v for k, v in d.items() if k != "lows"} for d in x["drops"]]}
                                      for x in res], indent=1, default=str), encoding="utf-8")


if __name__ == "__main__":
    main()
