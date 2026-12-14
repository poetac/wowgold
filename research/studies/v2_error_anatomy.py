#!/usr/bin/env python3
"""Where does the live engine's (forecast v2) remaining error come from? (Dec 14, 2026)
Write-up: research/studies/2026-12-14-v2-error-anatomy.md.

It reads the step-engine study's stage-1 replay (research/studies/step_engine.py, `--work`): per Normal house, v2
with the live switches at one origin per market day (Nov 28 to Dec 12), its +1/+3/+7/+14 day points and the actual
(the median mkt within 3 h of the target), the 12-hour level (no_change's median) and no_change's pooled band. To each
(house, origin, good) it adds features read at or before the origin from the hourly archives (listings, sales a day,
the price tier, the last week's realized volatility of the 6-hour bins) and two read after it, for diagnosis only
(whether a level shift happened inside the horizon; whether a major event or market rule fell inside it).

Stages (`--stage`):
  rows     the scored frame (cached in --out as rows.pkl; about a minute a house: it reads the archives)
  anatomy  the decomposition tables (all rows, and the dev split the fixes were chosen on)
  dev      the candidate fixes' parameters, fitted on the dev split only (written to --out/fixes.json)
  test     the pre-registered rule on the held-out split, read once (refuses to run without fixes.json)

Dev = houses 111, 113, 116, target market days to Dec 7 (the step-engine study's dev split). Held out = houses 114,
117, 120, 124, every target day, and the final week (Dec 8-14) of the dev houses: rows that neither the fixes nor the
anatomy's choice of fixes read.

Usage (a copy of the data branch; the release archives in their own directory; PYTHONPATH at this checkout's src):
  PYTHONPATH=src python research/studies/v2_error_anatomy.py --stage rows --steps /tmp/steps_work \\
      --data /tmp/ds_anat --archives /tmp/arch_v3 --out /tmp/anat_work
Prints the write-up's tables; derived numbers only.
"""
from __future__ import annotations

import argparse
import json
import pickle
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HOUSES = (114, 111, 113, 116, 117, 120, 124)
DEV = (111, 113, 116)
HELD = (114, 117, 120, 124)
FINAL_FROM = "2026-12-08"
HORIZONS = (1, 3, 7)                      # the horizons the rule reads (+14 d reported only)
MAJOR = ("raid_unlock", "content_patch", "holiday", "hardcore_launch", "profession_update", "pvp_season")
PRICE_EDGES = (1_000.0, 10_000.0, 100_000.0)          # copper: <10s | 10s-1g | 1-10g | >10g
GROUPS = (                                             # interval_widths_layer.GROUPS: first match wins
    ("event", ("event_driven", "resist_fire", "dungeon_drop", "farm_elemental", "hyjal_raid")),
    ("raid_consumable", ("raid_consumable", "flask", "elixir", "potion", "pvp_consumable")),
    ("gear", ("gear", "epic", "world_drop", "bag", "pre_raid_bis")),
    ("recipe", ("recipe",)),
    ("material", ("lowlevel_mat", "trade_goods", "enchanting_mat", "scarce_material", "crafted_tier_mat",
                  "endgame_crafting", "cooldown_product", "farm_ore", "farm_herb", "farm_leather", "farm_cloth",
                  "farm_fish")),
    ("consumable", ("consumable", "food", "bandage")),
)

PREREG = """\
Written after the anatomy of the DEV split (houses 111, 113, 116, targets to Dec 7) was read and before any held-out
row was scored. Each fix is a post-processing of v2's own output (median and 10/90), with its parameters fitted on
dev rows only (grid search on the mean WIS over +1, +3, +7 days), then frozen in fixes.json:

F1 "liquidity blend": in the thin goods (sales a day below the dev-chosen cut), the median moves a share s toward
   the 12-hour median (no_change's): m' = m + s (r - m), the band moving with it. s and the cut from the dev grid.
F2 "volatility band": each band side is multiplied by (vol / vol_med)^g, vol the good's realized 6-hour-bin
   volatility over the last 7 days, vol_med the house's median at the origin, clipped to 0.5-2. g from the dev grid.
F3 "group band": each band side is multiplied by a factor per tag group (gear, consumable, event, the rest at 1),
   fitted on dev as the factor that minimizes the group's WIS.

A fix PASSES on held-out rows when (a) the pooled WIS ratio fix / v2 is below 1.000 at each of +1, +3 and +7 days,
(b) the per-target-day mean WIS difference fix - v2 (research.forecast_day_blocks: blocks of ceil(h) days, effective
n, 90%) has its upper end below 0 at two of the three horizons at least, and (c) the 80% band's coverage on held-out
rows is not further from 80% than v2's by more than 2 points at any of the three horizons. Only a passing fix goes
into src, behind a settings key whose code default is off; the owner decides. +14 days is reported only.
"""


def group_of(tags) -> str:
    t = set(tags or ())
    for name, members in GROUPS:
        if t & set(members):
            return name
    return "other"


def mday(ts) -> pd.Series:
    return (pd.to_datetime(ts, utc=True) - pd.Timedelta(hours=10)).dt.strftime("%Y-%m-%d")


# ------------------------------------------------------------------------------------------------ stage rows
def house_rows(house: int, steps: Path, data: str, archives: str) -> pd.DataFrame:
    from wowgold import backtest as bt
    from wowgold.backtest import wis
    with open(steps / f"stage1_h{house}.pkl", "rb") as f:
        st = pickle.load(f)
    env = bt.live_env(house, data=data, cache=str(steps / f"cache_{house}"))
    items = set()
    for rec in st["recs"]:
        items |= set(rec["points"]["item"].astype(int))
    full = bt.load_house(house, archives, data, items=items)
    full = full[["ts", "item", "n", "mkt", "sold_lo"]]
    bins = st["bins"]                                  # 6-hour medians of log mkt (index: bin end, columns: items)
    dif = bins.diff()
    parts = []
    for rec in st["recs"]:
        now = pd.Timestamp(rec["origin"])
        p = rec["points"][["item", "h_days", "median", "p10", "p90", "actual"]].copy()
        p = p[(p["actual"] > 0) & (p["median"] > 0) & (p["p10"] > 0) & (p["p90"] > 0)]
        p["item"] = p["item"].astype(int)
        p["h"] = p["h_days"].round().astype(int)
        lv = rec["level12"].reindex(p["item"]).to_numpy(float)
        p["r"] = lv
        nb = rec["naive_bands"]
        p["nb_lo"] = p["h_days"].map(lambda h, nb=nb: nb.get(float(h), (np.nan, np.nan))[0]).astype(float)
        p["nb_hi"] = p["h_days"].map(lambda h, nb=nb: nb.get(float(h), (np.nan, np.nan))[1]).astype(float)
        p = p[np.isfinite(p["r"]) & (p["r"] > 0) & np.isfinite(p["nb_lo"])]
        # liquidity at the origin: listings (mean of the last 24 h), certain sales a day (the last 48 h)
        h24 = full[(full["ts"] > now - pd.Timedelta(hours=24)) & (full["ts"] <= now)]
        h48 = full[(full["ts"] > now - pd.Timedelta(hours=48)) & (full["ts"] <= now)]
        listings = h24.groupby("item")["n"].mean()
        sold = h48.assign(s=h48["sold_lo"].clip(lower=0)).groupby("item")["s"].sum() / 2.0
        p["listings"] = listings.reindex(p["item"]).to_numpy(float)
        p["sales_day"] = sold.reindex(p["item"]).fillna(0.0).to_numpy(float)
        # recent volatility: sd of 6-hour log changes over the last 7 days (bins ending at or before the origin)
        pre = dif[(dif.index <= now) & (dif.index > now - pd.Timedelta(days=7))]
        vol = pre.std()
        p["vol7"] = vol.reindex(p["item"]).to_numpy(float)
        p["vol_med"] = float(np.nanmedian(vol.reindex(sorted(set(p["item"]))).to_numpy(float)))
        # diagnosis only (read after the origin): did the level shift inside the horizon? The median of the bins
        # in (origin, target] against the median of the 48 h before, beyond 0.15 log and 3 bin-noise units
        pre48 = bins[(bins.index <= now) & (bins.index > now - pd.Timedelta(hours=48))].median()
        noise = (pre.abs().median() * 1.4826)
        shift = np.zeros(len(p), dtype=bool)
        size = np.full(len(p), np.nan)
        for h in sorted(set(p["h"])):
            post = bins[(bins.index > now) & (bins.index <= now + pd.Timedelta(days=h))].median()
            d = (post - pre48)
            m = (p["h"] == h).to_numpy()
            dd = d.reindex(p.loc[m, "item"]).to_numpy(float)
            nn = noise.reindex(p.loc[m, "item"]).to_numpy(float)
            size[m] = dd
            shift[m] = np.abs(dd) > np.maximum(0.15, 3 * np.nan_to_num(nn, nan=0.0))
        p["shift_size"] = size
        p["shift"] = shift
        # diagnosis only: the last 6-hour bin that ends 3 h or more before the target (a forecast made 3-9 h ahead
        # with the path known up to then): the noise a near-perfect forecaster still meets
        lnext = np.full(len(p), np.nan)
        for h in sorted(set(p["h"])):
            b = bins[bins.index <= now + pd.Timedelta(days=h) - pd.Timedelta(hours=3)]
            if len(b):
                m = (p["h"] == h).to_numpy()
                lnext[m] = b.iloc[-1].reindex(p.loc[m, "item"]).to_numpy(float)
        p["lnext"] = lnext
        tg = {i: tuple(t or ()) for i, t in rec["view"]["tags"].items()} if "tags" in rec["view"] else {}
        p["tags"] = p["item"].map(lambda i, tg=tg: tg.get(int(i), ()))
        p["origin"] = now
        parts.append(p)
    j = pd.concat(parts, ignore_index=True)
    j["house"] = house
    j["target"] = pd.to_datetime(j["origin"], utc=True) + pd.to_timedelta(j["h"], unit="D")
    j["tday"] = mday(j["target"])
    j["oday"] = mday(j["origin"])
    j["ohour"] = pd.to_datetime(j["origin"], utc=True).dt.hour
    j["group"] = j["tags"].map(group_of)
    # calendar: a major event's start within 3 days before to 4 days after the target (interval_widths' window),
    # and a raid unlock or market rule (the hotfixes the calendar has) inside the horizon
    evs = [e for e in env.calendar.occurrences(pd.Timestamp("2026-11-01", tz="UTC").to_pydatetime(),
                                               pd.Timestamp("2027-01-15", tz="UTC").to_pydatetime(),
                                               include_recurring=False)]
    near = np.zeros(len(j), dtype=bool)
    inside = np.zeros(len(j), dtype=bool)
    for e in evs:
        s = pd.Timestamp(e.start)
        s = s.tz_convert("UTC") if s.tzinfo else s.tz_localize("UTC")
        if e.type in MAJOR:
            near |= ((s >= j["target"] - pd.Timedelta(days=4)) & (s <= j["target"] + pd.Timedelta(days=3))).to_numpy()
        if e.type in MAJOR or e.type == "market_rule":
            inside |= ((s > j["origin"]) & (s <= j["target"])).to_numpy()
    j["event_near"] = near
    j["event_inside"] = inside
    # scores
    la = np.log(j["actual"].astype(float))
    lo, md, hi = (np.log(j[c].astype(float)) for c in ("p10", "median", "p90"))
    j["la"], j["lo"], j["lm"], j["hi"] = la, lo, md, hi
    j["lr"] = np.log(j["r"].astype(float))
    j["wis_v2"] = wis(lo, md, hi, la)
    j["wis_nc"] = wis(j["lr"] + j["nb_lo"], j["lr"], j["lr"] + j["nb_hi"], la)
    j["cov_v2"] = ((la >= lo) & (la <= hi)).astype(float)
    keep = ["house", "origin", "oday", "ohour", "tday", "target", "item", "h", "group", "tags", "lm", "lo", "hi",
            "la", "lr", "nb_lo", "nb_hi", "r", "median", "listings", "sales_day", "vol7", "vol_med", "shift",
            "shift_size", "lnext", "event_near", "event_inside", "wis_v2", "wis_nc", "cov_v2"]
    print(f"rows house {house}: {len(j)}", file=sys.stderr, flush=True)
    return j[keep].reset_index(drop=True)


# ------------------------------------------------------------------------------------------------ helpers
def parts_of(g: pd.DataFrame, lo="lo", lm="lm", hi="hi") -> dict:
    """WIS = (1/3)|y - m| + (1/15) width + (2/3) distance outside the band (backtest.wis, exactly)."""
    y = g["la"]
    med = (y - g[lm]).abs() / 3.0
    wid = (g[hi] - g[lo]) / 15.0
    out = ((g[lo] - y).clip(lower=0) + (y - g[hi]).clip(lower=0)) * (2.0 / 3.0)
    return {"median": float(med.sum()), "width": float(wid.sum()), "miss": float(out.sum())}


def wis_cols(g: pd.DataFrame, lo, lm, hi) -> np.ndarray:
    from wowgold.backtest import wis
    return np.asarray(wis(lo, lm, hi, g["la"].to_numpy(float)), dtype=float)


def add_slices(j: pd.DataFrame) -> pd.DataFrame:
    j = j.copy()
    j["liq"] = pd.cut(j["sales_day"], [-1, 0.5, 3, 15, 1e9], labels=["<0.5/d", "0.5-3/d", "3-15/d", ">15/d"])
    j["listq"] = pd.cut(j["listings"].fillna(0), [-1, 3, 10, 40, 1e9], labels=["<=3", "4-10", "11-40", ">40"])
    j["tier"] = pd.cut(j["r"], [0, *PRICE_EDGES, 1e12], labels=["<10s", "10s-1g", "1-10g", ">10g"])
    rv = j["vol7"] / j["vol_med"]
    j["volq"] = pd.cut(rv, [-1, 0.5, 1.0, 2.0, 1e9], labels=["<0.5x", "0.5-1x", "1-2x", ">2x"])
    j["volq"] = j["volq"].cat.add_categories(["no estimate"]).fillna("no estimate")
    j["ev"] = np.where(j["event_inside"], "event in horizon", np.where(j["event_near"], "near event", "calm"))
    j["shiftc"] = np.where(j["shift"], "level shift", "no shift")
    j["hourc"] = np.where(j["ohour"].between(10, 12), "10-12 UTC", "other hour")
    j["hc"] = "+" + j["h"].astype(str) + "d"
    j["housec"] = j["house"].astype(str)
    return j


SLICES = [("horizon", "hc"), ("house", "housec"), ("tag group", "group"), ("sales a day", "liq"),
          ("listings", "listq"), ("price tier", "tier"), ("volatility vs house", "volq"), ("calendar", "ev"),
          ("level shift in horizon", "shiftc"), ("origin hour", "hourc")]


def slice_table(j: pd.DataFrame, col: str) -> list[dict]:
    tot = float(j["wis_v2"].sum())
    gain = float((j["wis_nc"] - j["wis_v2"]).sum())
    out = []
    for k, g in j.groupby(col, observed=True):
        pp = parts_of(g)
        s = float(g["wis_v2"].sum())
        out.append({"slice": str(k), "n": int(len(g)), "share_rows": len(g) / len(j), "share_wis": s / tot,
                    "wis": s / len(g), "ratio_nc": s / float(g["wis_nc"].sum()),
                    "share_gain": float((g["wis_nc"] - g["wis_v2"]).sum()) / gain if gain else float("nan"),
                    "med": pp["median"] / s, "wid": pp["width"] / s, "miss": pp["miss"] / s,
                    "cov": float(g["cov_v2"].mean())})
    return sorted(out, key=lambda r: -r["share_wis"])


def fmt_slices(name: str, rows: list[dict]) -> list[str]:
    out = [f"\n**{name}**\n", "| slice | n | rows | WIS share | WIS | v2/no_change | share of v2's gain | median, width, "
           "miss parts | inside 80% |", "|---|---|---|---|---|---|---|---|---|"]
    for r in rows:
        out.append(f"| {r['slice']} | {r['n']} | {r['share_rows']:.0%} | {r['share_wis']:.0%} | {r['wis']:.4f} | "
                   f"{r['ratio_nc']:.3f} | {r['share_gain']:.0%} | {r['med']:.0%}, {r['wid']:.0%}, {r['miss']:.0%} | "
                   f"{r['cov']:.0%} |")
    return out


def pareto(j: pd.DataFrame, cols=("group", "liq", "volq", "shiftc")) -> list[str]:
    """Cells of the cross of the slices that carry the most WIS, and the ones where v2 loses to no_change."""
    tot = float(j["wis_v2"].sum())
    g = j.groupby(list(cols), observed=True).agg(n=("wis_v2", "size"), v2=("wis_v2", "sum"), nc=("wis_nc", "sum"))
    g = g[g["n"] >= 200].sort_values("v2", ascending=False)
    g["share"] = g["v2"] / tot
    g["cum"] = g["share"].cumsum()
    g["ratio"] = g["v2"] / g["nc"]
    out = [f"\nCells ({' x '.join(cols)}) with at least 200 rows: {len(g)}. Rows in them: "
           f"{int(g['n'].sum())} of {len(j)}.\n",
           "| cell | n | rows | WIS share | cumulative | v2/no_change |", "|---|---|---|---|---|---|"]
    out.append(f"Cells needed for half of v2's WIS: {int((g['cum'] < 0.5).sum()) + 1}; for 80%: "
               f"{int((g['cum'] < 0.8).sum()) + 1}.\n")
    for k, r in g.head(12).iterrows():
        out.append(f"| {', '.join(map(str, k))} | {int(r['n'])} | {r['n'] / len(j):.1%} | {r['share']:.1%} | "
                   f"{r['cum']:.0%} | {r['ratio']:.3f} |")
    lose = g[g["ratio"] > 1.0].sort_values("v2", ascending=False)
    out += [f"\nCells where v2 loses to no_change (ratio above 1): {len(lose)}, holding "
            f"{lose['n'].sum() / len(j):.1%} of rows and {lose['v2'].sum() / tot:.1%} of v2's WIS; the excess over "
            f"no_change there is {(lose['v2'] - lose['nc']).sum() / tot:.2%} of v2's total WIS.\n",
            "| cell | n | WIS share | v2/no_change |", "|---|---|---|---|"]
    for k, r in lose.head(10).iterrows():
        out.append(f"| {', '.join(map(str, k))} | {int(r['n'])} | {r['share']:.1%} | {r['ratio']:.3f} |")
    # concentration: how much of the WIS do the worst 10% / 20% of rows carry
    s = np.sort(j["wis_v2"].to_numpy())[::-1]
    c = np.cumsum(s) / s.sum()
    out.append(f"\nConcentration over rows: the worst 5% of rows carry {c[int(0.05 * len(s)) - 1]:.0%} of v2's WIS, "
               f"the worst 10% {c[int(0.10 * len(s)) - 1]:.0%}, the worst 20% {c[int(0.20 * len(s)) - 1]:.0%}.")
    return out


def anatomy(j: pd.DataFrame, title: str) -> list[str]:
    out = [f"\n### {title}\n"]
    pp = parts_of(j)
    tot = sum(pp.values())
    out.append(f"Rows {len(j)}; v2 WIS {j['wis_v2'].mean():.4f}, no_change {j['wis_nc'].mean():.4f} "
               f"(ratio {j['wis_v2'].sum() / j['wis_nc'].sum():.3f}). v2's WIS is {pp['median'] / tot:.0%} median "
               f"error, {pp['width'] / tot:.0%} band width, {pp['miss'] / tot:.0%} misses outside the band.")
    for name, col in SLICES:
        out += fmt_slices(name, slice_table(j, col))
    out.append("\n**Pareto: the cross of tag group, sales a day, volatility and a level shift**")
    out += pareto(j)
    out += headroom(j)
    # how much of the error is "explainable" in principle: v2 against an oracle that knew the shift
    sh = j[j["shift"]]
    out.append(f"\nRows with a level shift inside the horizon: {len(sh) / len(j):.0%} of rows, "
               f"{sh['wis_v2'].sum() / j['wis_v2'].sum():.0%} of v2's WIS; their median shift "
               f"{sh['shift_size'].abs().median():.2f} log; up {float((sh['shift_size'] > 0).mean()):.0%}.")
    return out


def headroom(j: pd.DataFrame) -> list[str]:
    """What is left to win, read on the rows themselves (in sample, so upper bounds for a recalibration by slice)."""
    out = ["\n**Headroom (in sample: upper bounds, not forecasts)**\n"]
    k = j[np.isfinite(j["lnext"])]
    med_v2 = float((k["la"] - k["lm"]).abs().mean())
    med_nx = float((k["la"] - k["lnext"]).abs().mean())
    med_nc = float((k["la"] - k["lr"]).abs().mean())
    out.append(f"- Mean |log error| of the median: v2 {med_v2:.3f}, no_change {med_nc:.3f}, and the last 6-hour bin "
               f"3-9 hours before the target {med_nx:.3f} (n {len(k)}). A forecaster that knew the path up to a few "
               f"hours before the target would still miss by {med_nx / med_v2:.0%} of v2's median error.")
    for h in (1, 3, 7, 14):
        kh = k[k["h"] == h]
        if len(kh):
            out.append(f"  - +{h}d: v2 {(kh['la'] - kh['lm']).abs().mean():.3f}, no_change "
                       f"{(kh['la'] - kh['lr']).abs().mean():.3f}, bin 3-9 h before {(kh['la'] - kh['lnext']).abs().mean():.3f}")
    # the best band factor and the best median blend toward no_change per cell (group x volatility x horizon),
    # chosen on the very rows they are scored on
    base = float(j["wis_v2"].sum())
    best_band, best_blend, best_both = 0.0, 0.0, 0.0
    for _, g in j.groupby(["group", "volq", "h"], observed=True):
        lo, lm, hi, lr = (g[c].to_numpy(float) for c in ("lo", "lm", "hi", "lr"))
        y = g["la"].to_numpy(float)
        from wowgold.backtest import wis
        bb = min(float(wis(lm - (lm - lo) * f, lm, lm + (hi - lm) * f, y).sum()) for f in np.arange(0.5, 2.01, 0.05))
        bl = min(float(wis(lo + s * (lr - lm), lm + s * (lr - lm), hi + s * (lr - lm), y).sum())
                 for s in np.arange(-0.5, 1.01, 0.1))
        bo = min(float(wis(lm + s * (lr - lm) - (lm - lo) * f, lm + s * (lr - lm), lm + s * (lr - lm) + (hi - lm) * f,
                           y).sum()) for f in np.arange(0.5, 2.01, 0.1) for s in np.arange(-0.5, 1.01, 0.25))
        best_band += bb
        best_blend += bl
        best_both += bo
    out.append(f"- The best band factor per cell (tag group x volatility x horizon, chosen on the rows scored): "
               f"WIS {best_band / base:.3f} of v2's. The best median blend toward no_change per cell: "
               f"{best_blend / base:.3f}. Both: {best_both / base:.3f}.")
    return out


# ------------------------------------------------------------------------------------------------ the fixes
def apply_fix(j: pd.DataFrame, fix: str, p: dict) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    lo, lm, hi = j["lo"].to_numpy(float), j["lm"].to_numpy(float), j["hi"].to_numpy(float)
    if fix == "F1":
        thin = (j["sales_day"].to_numpy(float) < p["cut"])
        d = np.where(thin, p["s"] * (j["lr"].to_numpy(float) - lm), 0.0)
        return lo + d, lm + d, hi + d
    if fix == "F2":
        rv = (j["vol7"] / j["vol_med"]).to_numpy(float)
        f = np.clip(np.nan_to_num(rv, nan=1.0), 0.5, 2.0) ** p["g"]
        return lm - (lm - lo) * f, lm, lm + (hi - lm) * f
    if fix == "F3":
        f = j["group"].map(lambda g: p.get(g, 1.0)).to_numpy(float)
        return lm - (lm - lo) * f, lm, lm + (hi - lm) * f
    if fix == "F2+F3":                 # not judged: read beside the rule, after it
        j2 = j.assign(lo=apply_fix(j, "F2", p["F2"])[0], hi=apply_fix(j, "F2", p["F2"])[2])
        return apply_fix(j2, "F3", p["F3"])
    raise ValueError(fix)


def objective(j: pd.DataFrame, fix: str, p: dict) -> float:
    lo, lm, hi = apply_fix(j, fix, p)
    w = wis_cols(j, lo, lm, hi)
    return float(np.mean([w[(j["h"] == h).to_numpy()].mean() for h in HORIZONS]))


def fit_fixes(dev: pd.DataFrame) -> tuple[dict, list[str]]:
    log = []
    base = float(np.mean([dev.loc[dev["h"] == h, "wis_v2"].mean() for h in HORIZONS]))
    log.append(f"dev objective, v2 as is: {base:.5f}")
    best1 = None
    for cut in (0.5, 1.0, 3.0, 10.0, 1e9):
        for s in (0.0, 0.1, 0.25, 0.5, 0.75):
            o = objective(dev, "F1", {"cut": cut, "s": s})
            if best1 is None or o < best1[0]:
                best1 = (o, {"cut": cut, "s": s})
    log.append(f"F1 liquidity blend: best {best1[1]} -> {best1[0]:.5f}")
    best2 = None
    for g in (-0.25, 0.0, 0.1, 0.2, 0.3, 0.5, 0.75):
        o = objective(dev, "F2", {"g": g})
        log.append(f"  F2 g {g}: {o:.5f}")
        if best2 is None or o < best2[0]:
            best2 = (o, {"g": g})
    log.append(f"F2 volatility band: best {best2[1]} -> {best2[0]:.5f}")
    p3 = {}
    for grp in ("gear", "consumable", "event"):
        sub = dev[dev["group"] == grp]
        best = None
        for f in np.round(np.arange(0.5, 1.81, 0.05), 2):
            o = objective(sub, "F3", {grp: float(f)})
            if best is None or o < best[0]:
                best = (o, float(f))
        p3[grp] = best[1]
    log.append(f"F3 group band: {p3} -> {objective(dev, 'F3', p3):.5f}")
    return {"F1": best1[1], "F2": best2[1], "F3": p3}, log


def judge(j: pd.DataFrame, fix: str, p: dict) -> tuple[bool, list[str]]:
    from wowgold.research import forecast_day_blocks
    lo, lm, hi = apply_fix(j, fix, p)
    w = wis_cols(j, lo, lm, hi)
    y = j["la"].to_numpy(float)
    cov = ((y >= lo) & (y <= hi)).astype(float)
    ok_a, n_b, ok_c, lines = True, 0, True, []
    for h in (1, 3, 7, 14):
        m = (j["h"] == h).to_numpy()
        if not m.any():
            continue
        ratio = w[m].sum() / j.loc[m, "wis_v2"].sum()
        per = pd.Series(w[m] - j.loc[m, "wis_v2"].to_numpy(float)).groupby(j.loc[m, "tday"].to_numpy()).mean()
        b = forecast_day_blocks(per, float(h))
        c0, c1 = float(j.loc[m, "cov_v2"].mean()), float(cov[m].mean())
        hi_ = b["hi"]
        ci = "no interval" if b["lo"] is None else f"{b['lo']:+.5f} to {hi_:+.5f}"
        lines.append(f"| {fix} | +{h}d | {int(m.sum())} | {ratio:.4f} | {b['mean']:+.5f} "
                     f"({ci}, n_eff {b['n_eff']:.1f}) | {c0:.0%} -> {c1:.0%} |")
        if h in HORIZONS:
            ok_a &= ratio < 1.0
            n_b += int(hi_ is not None and hi_ < 0)
            ok_c &= abs(c1 - 0.8) <= abs(c0 - 0.8) + 0.02
    passed = ok_a and n_b >= 2 and ok_c
    lines.append(f"| {fix} | verdict | | (a) {'met' if ok_a else 'NOT met'} | (b) {n_b} of 3 below 0 | "
                 f"(c) {'met' if ok_c else 'NOT met'}: **{'PASS' if passed else 'FAIL'}** |")
    return passed, lines


def split(j: pd.DataFrame, name: str) -> pd.DataFrame:
    dev = j["house"].isin(DEV) & (j["tday"] < FINAL_FROM)
    return j[dev] if name == "dev" else j[~dev]


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--stage", choices=("rows", "anatomy", "dev", "test"), required=True)
    ap.add_argument("--steps", default="/tmp/steps_work")
    ap.add_argument("--data", default="/tmp/ds_anat")
    ap.add_argument("--archives", default="/tmp/arch_v3")
    ap.add_argument("--out", default="/tmp/anat_work")
    a = ap.parse_args(argv)
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    rows_p = out / "rows.pkl"
    if a.stage == "rows":
        j = pd.concat([house_rows(h, Path(a.steps), a.data, a.archives) for h in HOUSES], ignore_index=True)
        j.to_pickle(rows_p)
        print(f"{len(j)} rows")
        return 0
    j = add_slices(pd.read_pickle(rows_p))
    j = j[j["h"].isin((1, 3, 7, 14))]
    if a.stage == "anatomy":
        lines = anatomy(split(j, "dev"), "Dev split (houses 111, 113, 116, targets to Dec 7): what the fixes were "
                                         "chosen from")
        lines += anatomy(j, "Every row (all seven houses, targets Nov 29 to Dec 14)")
        print("\n".join(lines))
        return 0
    if a.stage == "dev":
        fixes, log = fit_fixes(split(j, "dev"))
        (out / "fixes.json").write_text(json.dumps(fixes, indent=1), encoding="utf-8")
        print(PREREG)
        print("\n".join(log))
        return 0
    fx = out / "fixes.json"
    if not fx.exists():
        print("run --stage dev first: the fixes are fitted there", file=sys.stderr)
        return 2
    fixes = json.loads(fx.read_text(encoding="utf-8"))
    held = split(j, "held")
    lines = ["| fix | horizon | n | WIS fix / v2 | fix - v2 a day (90%, n_eff) | inside 80%: v2 -> fix |",
             "|---|---|---|---|---|---|"]
    verdicts = {}
    for fix in ("F1", "F2", "F3"):
        ok, ls = judge(held, fix, fixes[fix])
        verdicts[fix] = ok
        lines += ls
    print("\n".join(lines))
    print(json.dumps({k: bool(v) for k, v in verdicts.items()}))
    # beside the rule: does the fix fix the shape? held-out coverage and WIS by volatility and by tag group
    y = held["la"].to_numpy(float)
    res = {f: apply_fix(held, f, fixes[f]) for f in ("F2", "F3")}
    print("\n| slice | n | inside 80%: v2, F2, F3 | WIS F2 / v2 | WIS F3 / v2 |\n|---|---|---|---|---|")
    for col in ("volq", "group"):
        for k, g in held.groupby(col, observed=True):
            m = (held[col] == k).to_numpy()
            cv = [float(g["cov_v2"].mean())]
            wr = []
            for f in ("F2", "F3"):
                lo, lm, hi = (x[m] for x in res[f])
                cv.append(float(((y[m] >= lo) & (y[m] <= hi)).mean()))
                wr.append(float(wis_cols(g, lo, lm, hi).sum() / g["wis_v2"].sum()))
            print(f"| {k} | {len(g)} | {cv[0]:.0%}, {cv[1]:.0%}, {cv[2]:.0%} | {wr[0]:.3f} | {wr[1]:.3f} |")
    # beside the rule: the held-out houses only (114, 117, 120, 124) and the final week only
    for name, sub in (("every held-out row (F2+F3 stacked, not judged)", held),
                      ("held-out houses only", held[held["house"].isin(HELD)]),
                      ("final week only (all houses)", held[held["tday"] >= FINAL_FROM])):
        print(f"\nBeside the rule, {name}:")
        for fix in ("F1", "F2", "F3", "F2+F3"):
            lo, lm, hi = apply_fix(sub, fix, fixes if fix == "F2+F3" else fixes[fix])
            w = wis_cols(sub, lo, lm, hi)
            r = [w[(sub["h"] == h).to_numpy()].sum() / sub.loc[sub["h"] == h, "wis_v2"].sum() for h in HORIZONS]
            print(f"  {fix}: " + ", ".join(f"+{h}d {x:.4f}" for h, x in zip(HORIZONS, r)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
