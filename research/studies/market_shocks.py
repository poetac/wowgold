#!/usr/bin/env python3
"""Unannounced market shocks on the seven Normal houses: the detector's record on the known events, its false-alarm
rate, and what else it finds since Nov 27 (Dec 14, 2026). Write-up: research/studies/2026-12-14-market-shocks.md.

The detector is src/wowgold/shocks.py (its docstring is the method). This script runs it on the hourly lowest
listings and units listed of houses 111, 113, 114, 116, 117, 120 and 124: the release archives (every item) for the
market days they hold, the data branch's hourly tree (tracked items) after them. Only commodities are read
(stackable goods that are not recipes, gear or quest items, `shocks.commodities`) with a median of 5+ units listed
and listed in half the hours on 5+ houses.

1. **Known events.** Each event the calendar or research/history/forever.md holds, with its hour (or its day when
   the hour was never published), a window, and the goods it named. For each: the shocks breaking in the window,
   the named goods flagged among those read, the first alarm against the announcement, and what else moved.
2. **False alarms.** (a) A null: each house's grid rolled by a different whole number of days (so the hour of day,
   the weekday pattern and each house's own noise stay, but nothing is simultaneous across houses any more), five
   draws; every alarm under it is a false alarm. (b) The alarms on calm hours: hours in no known event's window.
   Some of those are real shocks nobody announced, so (b) is an upper bound and (a) the floor.
3. **Candidates.** The shocks outside every known window, strongest first, with their goods, hour and whether they
   held the next day; and the moves inside a known day that its post did not name. 3b: goods (gear too) whose every
   listing left every house at once (`shocks.vanished`), read on the archives only.
4. **What the research run would propose** (shocks.find_market_shocks on the data branch's tree as of its last
   snapshot, the calendar as it is): the calendar entries it would ask the owner to accept or ignore.

Output: tables on stdout; a JSON of derived numbers with --out (no raw rows).
Run (a copy of the data branch, never the branch itself; about 3 minutes):
  PYTHONPATH=src python research/studies/market_shocks.py --data /tmp/ds_shock --archives /tmp/arch_v3 \
      [--out /tmp/market_shocks.json] [--cache /tmp/shock_panel.pkl]
"""
from __future__ import annotations

import argparse
import glob
import json
import math
import os
import sys
from datetime import timedelta
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
REPO = HERE.parent.parent
sys.path.insert(0, str(REPO / "src"))
sys.path.insert(0, str(HERE))
from raid_unlock_event import DEC8_REAGENTS, DEC11_ALL  # noqa: E402

from wowgold import shocks  # noqa: E402
from wowgold.calendar import Calendar  # noqa: E402
from wowgold.universe import Universe  # noqa: E402

# static/vendor_changes.jsonl: the only merchant-price changes since Nov 27 (build 71346, created Dec 9 00:58 UTC):
# Lich's Index Finger, Golem Heart, Maker's Spark, Essence of Anarchy, Undeath Engine, Bottled Screams, buy 10g -> 2g
VENDOR_71346 = {273125, 273127, 273128, 273129, 273130, 273131}
HOUSES = [111, 113, 114, 116, 117, 120, 124]
NULL_DRAWS = 5
RNG = np.random.default_rng(20261214)
T = pd.Timestamp


def load_panel(data: Path, archives: list[Path], cache: Path | None) -> pd.DataFrame:
    if cache and cache.exists():
        return pd.read_pickle(cache)
    cols = ["ts", "item", "qty", "min"]
    dt = {"item": "int32", "qty": "float32", "min": "float64"}
    parts = []
    for h in HOUSES:
        seen, last = {}, ""
        for a in archives:
            for f in sorted(glob.glob(str(Path(a) / f"h{h}_*.csv.gz"))):
                seen.setdefault(os.path.basename(f), f)
        for f in sorted(seen.values()):
            d = pd.read_csv(f, usecols=cols, dtype=dt)
            d["house"] = h
            parts.append(d)
            last = max(last, d["ts"].max())
        for f in sorted(glob.glob(str(Path(data) / "hourly" / str(h) / "*" / "*.csv*"))):
            d = pd.read_csv(f, usecols=cols, dtype=dt)
            d = d[d["ts"] > last]
            if len(d):
                d["house"] = h
                parts.append(d)
    p = pd.concat(parts, ignore_index=True)
    p["ts"] = pd.to_datetime(p["ts"], utc=True)
    p = p[p["min"] > 0].drop_duplicates(["house", "ts", "item"]).reset_index(drop=True)
    if cache:
        p.to_pickle(cache)
    return p


def known_events(meta: dict, name: dict, tg) -> list[dict]:
    """The events the repository knows, with the goods each one named (research/history/forever.md, calendar.yaml)."""
    def sub(i, s):
        return (meta.get(i) or {}).get("subclass") == s

    dec1_names = {"Mild Spices", "Simple Flour", "Small Egg", "Pincer Bites", "Skywall Souffle", "SAF-T Tabs",
                  "SAF-T Copper Bomb"}
    return [
        {"id": "hotfix-dec1", "label": "Dec 1 consumables hotfix", "at": T("2026-12-01T18:00Z"),
         "announced": T("2026-12-01T18:00Z"), "lo": -12, "hi": 24,
         "named": lambda i: sub(i, "Food & Drink") or "Bandage" in name.get(i, "") or "Healing Potion" in
         name.get(i, "") or name.get(i, "") in dec1_names},
        {"id": "weekly-reset-dec1", "label": "weekly reset Dec 1", "at": T("2026-12-01T15:00Z"), "announced": None,
         "lo": -3, "hi": 3, "named": lambda i: False, "recurring": True},
        {"id": "hotfix-dec7", "label": "Dec 7 hotfix (hour not published)", "at": T("2026-12-07T12:00Z"),
         "announced": None, "lo": -12, "hi": 12,
         "named": lambda i: name.get(i, "") in {"Potion of Demon Slaying", "Potion of Beast Slaying",
                                                 "Black Dragonflight Molt"}},
        {"id": "darkmoon-dec7", "label": "Darkmoon Faire opens (Mulgore)", "at": T("2026-12-07T12:00Z"),
         "announced": T("2026-12-07T12:00Z"), "lo": -6, "hi": 24, "named": lambda i: "dmf_turnin" in tg(i),
         "recurring": True},
        {"id": "vendor-71346", "label": "camp-station reagents' merchant price 10g to 2g (client build 71346, no post)",
         "at": T("2026-12-08T12:00Z"), "announced": T("2026-12-09T00:58Z"), "lo": -36, "hi": 24,
         "named": lambda i: i in VENDOR_71346},
        {"id": "hotfix-dec8", "label": "Dec 8 hotfix: writs, reputation recipes (hour not published)",
         "at": T("2026-12-08T12:00Z"), "announced": None, "lo": -12, "hi": 12,
         "named": lambda i: name.get(i, "") in DEC8_REAGENTS or "Waylaid Crate" in name.get(i, "")
         or "Writ" in name.get(i, "") or "rep_grind" in tg(i)},
        {"id": "weekly-reset-dec8", "label": "weekly reset Dec 8", "at": T("2026-12-08T15:00Z"), "announced": None,
         "lo": -3, "hi": 3, "named": lambda i: False, "recurring": True},
        {"id": "raids-dec9", "label": "raids unlock Dec 9", "at": T("2026-12-09T23:00Z"),
         "announced": T("2026-12-09T23:00Z"), "lo": -24, "hi": 24,
         "named": lambda i: bool(tg(i) & {"raid_consumable", "raid_healer", "raid_caster", "raid_melee", "raid_tank",
                                          "raid_hunter", "resist_fire", "resist_frost", "resist_nature",
                                          "resist_shadow", "resist_arcane", "hyjal_raid", "enchanting_mat"})},
        {"id": "hotfix-dec11", "label": "Dec 11 consumables hotfix (post 22:06 UTC)", "at": T("2026-12-11T22:06Z"),
         "announced": T("2026-12-11T22:06Z"), "lo": -12, "hi": 24, "named": lambda i: name.get(i, "") in DEC11_ALL},
    ]


def in_window(at, ev) -> bool:
    return ev["at"] + pd.Timedelta(hours=ev["lo"]) <= T(at) <= ev["at"] + pd.Timedelta(hours=ev["hi"])


def pct(x) -> str:
    return "  n/a" if x is None or not np.isfinite(x) else f"{math.expm1(x):+.0%}"


def hhmm(t) -> str:
    return f"{T(t):%b %d %H}:00"


def lead(t, ann) -> str:
    if ann is None:
        return "no hour published"
    h = (T(t) - ann).total_seconds() / 3600
    return f"{h:+.1f} h against {hhmm(ann)}"


def roll_null(g: shocks.Grid, rng) -> shocks.Grid:
    days = len(g.hours) // 24
    offs = rng.choice(np.arange(1, days), size=len(g.houses), replace=False) * 24
    offs[0] = 0
    pr = np.stack([np.roll(g.price[h], offs[h], axis=0) for h in range(len(g.houses))])
    qt = np.stack([np.roll(g.qty[h], offs[h], axis=0) for h in range(len(g.houses))])
    return shocks.Grid(g.hours, g.items, g.houses, pr, qt, g.names)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", required=True, type=Path)
    ap.add_argument("--archives", nargs="+", default=[], type=Path)
    ap.add_argument("--out", type=Path)
    ap.add_argument("--cache", type=Path)
    a = ap.parse_args()

    from wowgold.store import Store
    store = Store(a.data, a.data / ".cache")
    meta = store.load_items_meta()
    uni = Universe.load(REPO / "config" / "universe.yaml")
    uni.resolve(meta)
    name = {int(i): (m.get("name") or f"item {i}") for i, m in meta.items()}
    recipes = store.read_jsonl("static/recipes.jsonl")
    cal = Calendar.load(REPO / "config" / "calendar.yaml")
    prm = shocks.Params()

    panel = load_panel(a.data, a.archives, a.cache)
    g = shocks.grids(panel, HOUSES, prm.min_cover, prm.min_houses, shocks.commodities(meta), prm.min_qty)
    tags = {int(i): set(uni.tags_for(int(i), meta)) for i in g.items}

    def tg(i):
        return tags.get(int(i), set())

    res = shocks.detect(g, prm, tags, recipes)
    obs = np.isfinite(g.price).any(axis=(0, 2))
    first_z = g.hours[0] + pd.Timedelta(hours=prm.min_vol + prm.pre_h + prm.post_h)
    out = {"made": pd.Timestamp.now(tz="UTC").isoformat(timespec="minutes"), "goods_read": res["items"],
           "tags_read": res["tags"], "hours": res["hours"], "hours_with_snapshots": int(obs.sum()),
           "first_hour": str(g.hours[0]), "last_hour": str(g.hours[-1]), "first_alarm_possible": str(first_z),
           "burst_n": res["burst_n"]}
    print(f"goods read {res['items']} (commodities), tags {res['tags']}, hours {res['hours']} "
          f"({int(obs.sum())} with snapshots), {g.hours[0]:%b %d %H}:00 to {g.hours[-1]:%b %d %H}:00 UTC; "
          f"alarms possible from {first_z:%b %d %H}:00; a burst needs {res['burst_n']} weak movers an hour")
    print(f"episodes {len(res['episodes'])} (items {sum(e['what'] == 'item' for e in res['episodes'])}, tags "
          f"{sum(e['what'] == 'tag' for e in res['episodes'])}), bursts {len(res['bursts'])}, shocks {len(res['shocks'])}")

    # ---------------------------------------------------------------------------------------- 1. known events
    evs = known_events(meta, name, tg)
    print("\n== 1. Known events: shocks breaking in the window; named goods flagged / named goods read")
    k_out = {}
    for ev in evs:
        named_read = [int(i) for i in g.items if ev["named"](int(i))]
        shs = [s for s in res["shocks"] if in_window(s["break_at"], ev)]
        flagged = sorted({i for s in shs for i in s["items"]})
        named_hit = [i for i in flagged if ev["named"](i)]
        other = [i for i in flagged if not ev["named"](i)]
        firsts = [s["first_alarm_at"] for s in shs if any(ev["named"](i) for i in s["items"])
                  or any(t for t in s["tags"])]
        first = min(firsts) if firsts else None
        br = [s for s in shs if s.get("burst")]
        rec = {"label": ev["label"], "at": str(ev["at"]), "named_read": len(named_read), "named_flagged": len(named_hit),
               "other_flagged": len(other), "shocks": len(shs), "bursts": len(br),
               "first_alarm": str(first) if first is not None else None,
               "lead_h": None if first is None or ev["announced"] is None
               else round((T(first) - ev["announced"]).total_seconds() / 3600, 1),
               "named_goods": [name[i] for i in sorted(named_hit, key=lambda i: name[i])][:25],
               "tags": sorted({t for s in shs for t in s["tags"]} | {t for s in shs for t, *_ in s.get("enriched") or []})}
        k_out[ev["id"]] = rec
        print(f"\n-- {ev['label']} ({hhmm(ev['at'])} UTC, window {ev['lo']:+d} to {ev['hi']:+d} h)")
        print(f"   shocks {len(shs)} (bursts {len(br)}); named goods flagged {len(named_hit)} of {len(named_read)} read; "
              f"other goods flagged {len(other)}; first alarm on a named good or tag: "
              f"{hhmm(first) + ' UTC, ' + lead(first, ev['announced']) if first is not None else 'none'}")
        for s in sorted(shs, key=lambda s: -shocks.score(s))[:6]:
            b = s.get("burst")
            print(f"   {hhmm(s['break_at'])} (seen {hhmm(s['first_alarm_at'])}, gap {s['gap_before']} h) "
                  f"{pct(s['step'])} held {pct(s['held'])} {s['kind']:<12} n={s['n']:<3}"
                  + (f" burst peak {b['peak_n']}" if b else "")
                  + f" | {shocks.describe_goods(s, lambda i: name.get(int(i), str(i)), 6)}")
        if named_hit:
            print("   named goods flagged: " + ", ".join(rec["named_goods"]))
    out["known"] = k_out

    # ---------------------------------------------------------------------------------------- 2. false alarms
    def calm(at) -> bool:
        return T(at) >= first_z and not any(in_window(at, ev) for ev in evs)

    calm_rows = [r for r, h in enumerate(g.hours) if calm(h)]
    calm_obs_h = int(sum(obs[r] for r in calm_rows))
    calm_days = len(calm_rows) / 24
    real_calm = [s for s in res["shocks"] if calm(s["break_at"])]
    real_eps = [e for e in res["episodes"] if calm(e["break_at"])]
    span_rows = [r for r, h in enumerate(g.hours) if h >= first_z]
    span_days = len(span_rows) / 24
    print(f"\n== 2. False alarms. Calm hours: {len(calm_rows)} ({calm_days:.1f} days, {calm_obs_h} with snapshots); "
          f"the whole span from the first possible alarm: {span_days:.1f} days")
    nul = {"shocks": [], "episodes": [], "items": [], "strong": [], "bursts": [], "burst_counts": []}
    for d in range(NULL_DRAWS):
        gn = roll_null(g, RNG)
        rn = shocks.detect(gn, prm, tags, recipes, burst_n=res["burst_n"])
        sel = [s for s in rn["shocks"] if T(s["break_at"]) >= first_z]
        nul["shocks"].append(len(sel) / span_days)
        nul["episodes"].append(sum(T(e["break_at"]) >= first_z for e in rn["episodes"]) / span_days)
        nul["items"].append(sum(T(e["break_at"]) >= first_z and e["what"] == "item" for e in rn["episodes"]) / span_days)
        nul["strong"].append(sum(shocks.strong(s) for s in sel) / span_days)
        nul["bursts"].append(sum(T(b["break_at"]) >= first_z for b in rn["bursts"]) / span_days)
        # the weak movers an hour under the null, for the burst bar
        st = np.stack([shocks.drift_out(shocks.steps(gn.price[h], prm)) for h in range(len(HOUSES))])
        S, ag, _ = shocks.cross(st, prm)
        z = S / shocks.scale(S, prm)
        with np.errstate(invalid="ignore"):
            w = ((np.abs(z) >= prm.weak_z) & (np.abs(S) >= prm.weak_step) & (ag >= prm.weak_agree)
                 & np.isfinite(gn.price).any(axis=(0, 2))[:, None])
            for sgn in (1, -1):
                nul["burst_counts"] += list((w & (np.sign(S) == sgn)).sum(1)[span_rows])
    bc = np.array(nul["burst_counts"])
    q = {f"q{k}": float(np.percentile(bc, k)) for k in (50, 90, 99, 99.9)}
    real_strong = [s for s in real_calm if shocks.strong(s)]
    fa = {"null_per_day": {k: round(float(np.mean(v)), 2) for k, v in nul.items() if k != "burst_counts"},
          "null_weak_movers_an_hour": q, "null_hours_at_or_over_burst_bar": round(float((bc >= res["burst_n"]).mean()), 4),
          "calm_days": round(calm_days, 1),
          "calm_per_day": {"shocks": round(len(real_calm) / calm_days, 2), "episodes": round(len(real_eps) / calm_days, 2),
                           "items": round(sum(e["what"] == "item" for e in real_eps) / calm_days, 2),
                           "strong": round(len(real_strong) / calm_days, 2),
                           "bursts": round(sum(1 for s in real_calm if s.get("burst")) / calm_days, 2)}}
    out["false_alarms"] = fa
    print(f"   null (houses rolled by whole days, {NULL_DRAWS} draws), per day: {fa['null_per_day']}")
    print(f"   null weak movers an hour (one sign): {q}; hours at or over the burst bar ({res['burst_n']}): "
          f"{fa['null_hours_at_or_over_burst_bar']:.2%}")
    print(f"   real, calm hours, per day: {fa['calm_per_day']}")

    # the research run reads the data branch's tree: only the tracked goods. Its burst bar and its false alarms
    tracked = set(store.load_hourly(114, days=1, end=g.hours[-1].to_pydatetime(), columns=["min"])["item"].astype(int))
    gt = shocks.grids(panel, HOUSES, prm.min_cover, prm.min_houses, shocks.commodities(meta) & tracked, prm.min_qty)
    rt = shocks.detect(gt, prm, tags, recipes)
    tn = {"strong": [], "bursts": [], "proposals": []}
    for d in range(NULL_DRAWS):
        rn = shocks.detect(roll_null(gt, RNG), prm, tags, recipes)
        sel = [s for s in rn["shocks"] if T(s["break_at"]) >= first_z]
        tn["strong"].append(sum(shocks.strong(s) for s in sel) / span_days)
        tn["bursts"].append(sum(1 for s in sel if s.get("burst")) / span_days)
        tn["proposals"].append(sum(shocks.proposable(s) for s in sel) / span_days)
    real_t = [s for s in rt["shocks"] if calm(s["break_at"])]
    fa["tracked"] = {"goods_read": rt["items"], "burst_n": rt["burst_n"],
                     "null_per_day": {k: round(float(np.mean(v)), 2) for k, v in tn.items()},
                     "calm_per_day": {"strong": round(sum(shocks.strong(s) for s in real_t) / calm_days, 2),
                                      "bursts": round(sum(1 for s in real_t if s.get("burst")) / calm_days, 2)}}
    print(f"   the research run's goods (tracked commodities, {rt['items']}; a burst needs {rt['burst_n']}): null per day "
          f"{fa['tracked']['null_per_day']}; calm per day {fa['tracked']['calm_per_day']}")

    # ---------------------------------------------------------------------------------------- 3. candidates
    print("\n== 3. Candidates: shocks outside every known window (strongest first)")
    cands = sorted(real_calm, key=shocks.score, reverse=True)
    rows = []
    for s in cands:
        b = s.get("burst")
        rows.append({"break": str(s["break_at"]), "first_alarm": str(s["first_alarm_at"]), "gap_h": s["gap_before"],
                     "change": round(math.expm1(s["step"]), 3),
                     "held": None if not np.isfinite(s["held"]) else round(math.expm1(s["held"]), 3),
                     "kind": s["kind"], "n": s["n"], "strong": shocks.strong(s), "burst_peak": b["peak_n"] if b else None,
                     "goods": shocks.describe_goods(s, lambda i: name.get(int(i), str(i)), 8)})
    for r in rows[:40]:
        print(f"   {'*' if r['strong'] else ' '} {hhmm(r['break'])} (seen {hhmm(r['first_alarm'])}, gap {r['gap_h']} h) "
              f"{r['change']:+.0%} held {('n/a' if r['held'] is None else format(r['held'], '+.0%'))} {r['kind']:<12} "
              f"n={r['n']:<3}{' burst ' + str(r['burst_peak']) if r['burst_peak'] else ''} | {r['goods']}")
    out["candidates"] = rows[:60]
    print("\n   moves inside a known window that its post did not name (strong only)")
    unnamed = []
    for ev in evs:
        for s in res["shocks"]:
            if not in_window(s["break_at"], ev) or not shocks.strong(s):
                continue
            other = [i for i in s["items"] if not ev["named"](i)]
            if len(other) < max(1, len(s["items"]) // 2):
                continue
            unnamed.append({"event": ev["id"], "break": str(s["break_at"]), "change": round(math.expm1(s["step"]), 3),
                            "held": round(math.expm1(s["held"]), 3), "n": s["n"], "kind": s["kind"],
                            "goods": ", ".join(name.get(i, str(i)) for i in other[:8])})
    seen = set()
    for u in unnamed:
        key = (u["break"], u["goods"])
        if key in seen:
            continue
        seen.add(key)
        print(f"   [{u['event']}] {hhmm(u['break'])} {u['change']:+.0%} held {u['held']:+.0%} {u['kind']} n={u['n']} | "
              f"{u['goods']}")
    out["unnamed_in_known"] = unnamed[:30]

    # ---------------------------------------------------------------------------------------- 3b. vanished goods
    # every good, gear included, from the archives only (the tree after them holds only the tracked goods, so every
    # other good would seem to vanish where the archives end)
    days = sorted(os.path.basename(f)[-17:-7] for a_ in a.archives for f in glob.glob(str(Path(a_) / "h*_*.csv.gz")))
    arch_end = T(days[-1] + "T10:00Z") + pd.Timedelta(days=1) if days else panel["ts"].max()   # the market day's end
    arch_end = panel.loc[panel["ts"] < arch_end, "ts"].max()
    van = shocks.vanished(panel[panel["ts"] <= arch_end], HOUSES)
    print(f"\n== 3b. Goods whose every listing left every house at once (archives to {hhmm(arch_end)} UTC; listed on "
          f"{shocks.VANISH_HOUSES}+ houses in the median of the last {shocks.VANISH_BEFORE} snapshots, then none for "
          f"{shocks.VANISH_AFTER}+)")
    out["vanished"] = []
    for v in van:
        known = [ev["id"] for ev in evs if in_window(v["at"], ev)]
        print(f"   gone between {hhmm(v['last_seen'])} and {hhmm(v['at'])} UTC, none in the {v['after']} snapshots since"
              f"{' [in ' + ', '.join(known) + ']' if known else ''}: "
              + ", ".join(f"{name.get(i, i)} ({h} houses)" for i, h in v["items"]))
        out["vanished"].append({"last_seen": str(v["last_seen"]), "at": str(v["at"]), "after": v["after"],
                                "goods": [[name.get(i, str(i)), h] for i, h in v["items"]], "known": known})
    # the null: each house's snapshots moved by a different whole number of days, wrapped inside the span
    pa = panel[panel["ts"] <= arch_end]
    t0 = pa["ts"].min()
    span_d = int(math.ceil((arch_end - t0) / pd.Timedelta(days=1)))
    van_null = []
    for d in range(NULL_DRAWS):
        offs = RNG.choice(np.arange(1, span_d), size=len(HOUSES), replace=False)
        offs[0] = 0
        parts = []
        for h, o in zip(HOUSES, offs):
            q = pa[pa["house"] == h].copy()
            t = q["ts"] + pd.Timedelta(days=int(o))
            q["ts"] = t.where(t <= arch_end, t - pd.Timedelta(days=span_d))
            parts.append(q)
        van_null.append(sum(len(v["items"]) for v in shocks.vanished(pd.concat(parts), HOUSES)))
    out["vanished_null_goods"] = van_null
    print(f"   null (houses rolled by whole days, {NULL_DRAWS} draws): goods vanished {van_null}")
    # the thin goods of the same claim (sweep fact 15: Golden Statue, Gold Ring, Silver Necklace, Huge Quartz Gem and
    # Gold Nugget bind on pickup from Dec 7), house by house: their last listing
    claim = ["Golden Statue", "Gold Ring", "Silver Necklace", "Huge Quartz Gem", "Gold Nugget"]
    cid = {i for i, n in name.items() if n in claim}
    last = panel[panel["item"].isin(cid) & (panel["ts"] <= arch_end)].groupby("item")["ts"].agg(["max", "count"])
    out["bop_claim"] = {name[int(i)]: {"last_listed": str(r["max"]), "rows": int(r["count"])} for i, r in last.iterrows()}
    print("   the Dec 7 bind-on-pickup claim (grade C): last listing on any house: "
          + "; ".join(f"{name[int(i)]} {hhmm(r['max'])} ({int(r['count'])} rows)" for i, r in last.iterrows())
          + "; never listed: " + (", ".join(n for n in claim if n not in {name[int(i)] for i in last.index}) or "none"))

    # ---------------------------------------------------------------------------------------- 4. the research run
    from wowgold.config import Settings, load_yaml
    ctx = {"store": store, "calendar": cal, "now": g.hours[-1].to_pydatetime() + timedelta(hours=1),
           "settings": Settings(load_yaml(REPO / "config" / "settings.yaml", {})), "meta": meta, "universe": uni,
           "recipes": recipes}
    fs = shocks.find_market_shocks(ctx)
    print(f"\n== 4. What the research run would propose as of {ctx['now']:%b %d %H}:00 UTC (data branch tree only, "
          f"the last {shocks.LOOKBACK_DAYS} days): {len(fs)} findings")
    for f in fs:
        ev = f["patch"][0]["event"]
        print(f"   {ev['id']} conf {f['confidence']} {f['impact']}: {f['title']}")
    out["research_run"] = [{"id": f["patch"][0]["event"]["id"], "title": f["title"], "confidence": f["confidence"],
                            "impact": f["impact"]} for f in fs]
    if a.out:
        a.out.write_text(json.dumps(out, indent=1, default=str), encoding="utf-8")


if __name__ == "__main__":
    main()
