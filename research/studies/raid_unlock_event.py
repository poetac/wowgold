#!/usr/bin/env python3
"""The event study of Forever's first raid unlock (raids-dec9, Dec 9 23:00 UTC) and of the hotfixes around it.

Question (Dec 14, 2026): what did the unlock do, tag by tag and good by good, on all seven Normal houses; how do the
measured paths compare with config/priors.yaml `event_types.raid_unlock`; how much of the move was the hotfixes of
Dec 1, Dec 7-8 and Dec 11 rather than the unlock; and what does it say for the owner's raid week of Jan 12 and for
the next unlock. Write-up: research/studies/2026-12-14-raid-unlock-event.md.

Data: the hourly rows of houses 111, 113, 114, 116, 117, 120, 124. The release archives (`archive-YYYY-MM`, one
`h<house>_<market day>.csv.gz` per house and market day, every item, every column) are read for the market days they
hold; the data branch's hourly tree (tracked items only) adds every later snapshot. Only `ts, item, qty, min` are
read. Prices are copper; the price of a good in a period is the median of its hourly lowest listing (`min`).

Event time. Day x = (snapshot time - Dec 9 23:00 UTC) / 24 h. Bin k holds the snapshots with k <= x < k + 1, so bin -1
is the last 24 hours before the unlock and bin 0 the first 24 hours after it. A good is priced in a bin when it was
listed in 6 or more of the bin's snapshots. Base: bins -12 to -10 (Nov 27 23:00 to Nov 30 23:00 UTC), before the Dec 1
hotfix; a good needs a price in two of them.

Against a control. A good's path is log(price in bin k / base price) minus the control's median path on the same house.
The control: trade goods of item level 35 or more with none of the raid_unlock tags, no Darkmoon Faire or holiday tag,
not named by a hotfix here and no Waylaid Crate or Writ, a median of 20 or more units listed in the base and a price
in every bin (about 40 a house; flat within 3% through the unlock on every house). The broad control of
server_lifecycle (every good with no raid_unlock tag) is read beside it: it rose 15-25% into the unlock, because it
holds the Faire's turn-ins (Dec 7-14), the low-level goods the Dec 8 reputation quests bought, and the sub-60
potions and elixirs raiders bought in place of dear ones. A tag's path on a house is the median over its goods (20+
units listed in the base for a stackable good; 1+ for gear, which lists one at a time) of the good's path.

Measured per house and tag: the peak (the highest bin from -7 to 3; bin 4 holds only Dec 14's evening hours) and its
bin; the run-up start (the earliest bin from which the path stays at or above a quarter of the peak up to the peak;
lead = peak bin - that bin + 1); what was left on days 3 and 4 (bin 4 partial) as a share of the peak. Like-for-like
hours: the evening hours (00-08 UTC, 5 pm to 1 am Phoenix) of each bin, read the same way.

Fit. config/priors.yaml's profile (forecast.profile_effect: a ramp of frac^1.5 over lead_days to the peak, then a
straight line over decay_days to persist x runup), less its value over the base bins, fitted to each house's binned
path (bin centres). Given lead, peak and decay (a grid), the path is linear in runup and runup x persist, solved by
least squares. Decay and persist are not separately identified by 4.3 days after the unlock: the fit reports them with
decay fixed at the prior's value and the share retained at day 4.5 (identified) beside it.

Intervals. Houses as replicates: the mean of the seven house estimates, with a t interval on 6 degrees of freedom,
widened by the design effect 1 + (n - 1) rho, where rho is the median pairwise correlation across houses of the tag's
daily path changes from bin -12 to bin -3 (common shocks do not average out across houses).

Hotfixes. Dec 11 (22:06 UTC, x = +1.96): the goods it names against the raid goods it does not name (they share the
unlock's fade), hourly: 06:00-18:00 UTC Dec 11 (the prices start to fall about 18:00, before the post said "now
live") against 12 to 36 hours after the post, and the last 24 hours. Its step is taken out of the goods it names
(the first 36 hours' step off bin 2, the last 24 hours' off bins 3 and 4) for the "unlock alone" reading. Dec 1 (about
18:00 UTC, x = -8.2): food, drink, bandages and healing potions against the control, 24 hours before and 12 to 36
after. Dec 8 (the reputation recipes' reagent cut; hour not published): the named reagents against same-tag goods not
named, bins -4 to -3 against bins -1 to 0.

Output: tables on stdout and a JSON of derived numbers only (no raw rows) with --out.
Run (a copy of the data branch, never the branch itself; about 3 minutes):
  WOWGOLD_DATA=/tmp/ds_events PYTHONPATH=src python research/studies/raid_unlock_event.py \
      --data /tmp/ds_events --archives /tmp/arch_v3 [--out /tmp/raid_unlock.json] [--cache /tmp/raid_panel.pkl]
"""
from __future__ import annotations

import argparse
import glob
import json
import math
import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

HERE = Path(__file__).resolve().parent
REPO = HERE.parent.parent
sys.path.insert(0, str(REPO / "src"))
from wowgold.forecast import Profile, profile_effect  # noqa: E402
from wowgold.research_stats import t_ppf  # noqa: E402
from wowgold.universe import Universe  # noqa: E402

HOUSES = [111, 113, 114, 116, 117, 120, 124]
UNLOCK = pd.Timestamp("2026-12-09T23:00Z")
BASE_BINS = [-12, -11, -10]
FIRST_BIN = -12
MIN_SNAPS = 6
LAST_FULL = 3  # bin 4 holds only the evening hours of Dec 14 (UTC 00-07): kept out of peaks and fits
HOTFIX_DEC11 = pd.Timestamp("2026-12-11T22:06Z")
HOTFIX_DEC1 = pd.Timestamp("2026-12-01T18:00Z")
RNG = np.random.default_rng(20261214)

# The owner's goods (in-game names). The kit is an assumption: a Holy priest's two raid nights a week.
KIT = {"Major Mana Potion": 8, "Greater Mageblood Elixir": 4, "Dark Rune": 4, "Sage's Tea": 4}
GOODS = {
    "raid kit": ["Major Mana Potion", "Greater Mageblood Elixir", "Dark Rune", "Sage's Tea", "Lesser Mana Oil",
                 "Superior Mana Potion", "Greater Cleric's Elixir", "Major Mender's Potion", "Elixir of the Sages",
                 "Brilliant Mana Oil", "Major Healing Potion"],
    "flasks": ["Flask of the Titans", "Flask of Distilled Wisdom", "Flask of Supreme Power",
               "Flask of Chromatic Resistance"],
    "flask herbs": ["Gromsblood", "Dreamfoil", "Mountain Silversage", "Icecap", "Black Lotus", "Stonescale Oil",
                    "Golden Sansam", "Plaguebloom", "Blindweed", "Arthas' Tears"],
    "resist potions": ["Greater Fire Protection Potion", "Greater Frost Protection Potion",
                       "Greater Nature Protection Potion", "Greater Shadow Protection Potion",
                       "Greater Arcane Protection Potion", "Elemental Fire", "Essence of Water"],
    "enchanting": ["Large Brilliant Shard", "Small Brilliant Shard", "Nexus Crystal", "Greater Eternal Essence",
                   "Lesser Eternal Essence", "Illusion Dust", "Dream Dust", "Greater Nether Essence"],
    "cloth": ["Mooncloth", "Felcloth", "Runecloth", "Bolt of Runecloth"],
}
# Named by the Dec 11 hotfix (research/history/forever.md "Hotfixes that touch the economy"; dec_events.py's lists)
DEC11_HERBS = {"Gromsblood", "Dreamfoil", "Icecap", "Mountain Silversage", "Blindweed", "Arthas' Tears", "Sungrass",
               "Ghost Mushroom", "Golden Sansam", "Plaguebloom", "Stonescale Oil"}
DEC11_PRODUCTS = {"Flask of the Titans", "Flask of Distilled Wisdom", "Flask of Supreme Power",
                  "Flask of Chromatic Resistance", "Greater Mageblood Elixir", "Elixir of the Phalanx",
                  "Elixir of Ferocity", "Elixir of Cunning", "Elixir of the Grizzly", "Elixir of the Whale",
                  "Elixir of the Sages", "Elixir of the Owl", "Elixir of Shadow Power", "Greater Arcane Elixir",
                  "Elixir of Nature Power", "Elixir of Wicked Regeneration", "Elixir of Greater Spirit",
                  "Greater Cleric's Elixir", "Elixir of Greater Fortitude", "Distilled Firewater",
                  "Major Mana Potion", "Superior Mana Potion", "Mighty Rage Potion", "Major Mender's Potion",
                  "Major Frenzy Potion", "Major Spellblasting Potion", "Winterfall Firewater",
                  "Elixir of the Mongoose", "Elixir of Greater Agility", "Elixir of Giants", "Elixir of Brute Force",
                  "Elixir of Greater Firepower", "Elixir of Fortitude", "Elixir of Superior Defense"}
DEC11_CRATE = {"Dark Rune", "Death Lotus", "Raw Winter Squid", "Stonescale Eel", "Devilsaur Leather", "Huge Emerald"}
DEC11_ALL = DEC11_HERBS | DEC11_PRODUCTS | DEC11_CRATE | {"Imbued Vial", "Crystal Vial"}
# Named by the Dec 8 cut in the reputation recipes' reagents (client tables, forever.md)
DEC8_REAGENTS = {"Cerulean Dye", "Golden Pearl", "Mooncloth", "Small Radiant Shard", "Magenta Dye",
                 "Bolt of Runecloth", "Thorium Bar"}
HOTFIX_NAMED = DEC11_ALL | DEC8_REAGENTS


# ------------------------------------------------------------------ data
def load_panel(data: Path, archives: list[Path], cache: Path | None) -> pd.DataFrame:
    """house, ts, x (event days), item, qty, min for every snapshot from the archives, then the tree's later ones."""
    if cache and cache.exists():
        return pd.read_pickle(cache)
    cols = ["ts", "item", "qty", "min"]
    parts, last = [], {}
    for h in HOUSES:
        seen = {}
        for a in archives:
            for f in sorted(glob.glob(str(a / f"h{h}_*.csv.gz"))):
                seen.setdefault(os.path.basename(f), f)
        for f in sorted(seen.values()):
            d = pd.read_csv(f, usecols=cols, dtype={"item": "int32", "qty": "float32", "min": "float64"})
            d["house"] = h
            parts.append(d)
        last[h] = max(p["ts"].max() for p in parts if p["house"].iat[0] == h) if seen else ""
        for f in sorted(glob.glob(str(data / "hourly" / str(h) / "*" / "*.csv*"))):
            d = pd.read_csv(f, usecols=cols, dtype={"item": "int32", "qty": "float32", "min": "float64"})
            d = d[d["ts"] > last[h]]
            if len(d):
                d["house"] = h
                parts.append(d)
    p = pd.concat(parts, ignore_index=True)
    p = p[p["min"] > 0].dropna(subset=["min"])
    p["ts"] = pd.to_datetime(p["ts"], utc=True)
    p = p.drop_duplicates(["house", "ts", "item"])
    p["x"] = ((p["ts"] - UNLOCK).dt.total_seconds() / 86400).astype("float32")
    p = p[p["x"] >= FIRST_BIN].reset_index(drop=True)
    if cache:
        p.to_pickle(cache)
    return p


def bin_prices_n(p: pd.DataFrame, min_snaps: int) -> tuple[pd.DataFrame, pd.DataFrame]:
    q = p.assign(k=np.floor(p["x"]).astype(int))
    g = q.groupby(["house", "item", "k"])
    b = g.agg(price=("min", "median"), qty=("qty", "median"), n=("min", "size"))
    b = b[b["n"] >= min_snaps]
    return b["price"].unstack("k"), b["qty"].unstack("k")


def bin_prices(p: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """(price, qty) per (house, item) x bin: the median hourly min and qty over the bin's snapshots (6 or more)."""
    return bin_prices_n(p, MIN_SNAPS)


# ------------------------------------------------------------------ paths
def item_paths(price: pd.DataFrame) -> tuple[pd.DataFrame, pd.Series]:
    base_cols = [c for c in BASE_BINS if c in price.columns]
    ok = price[base_cols].notna().sum(axis=1) >= 2
    base = price.loc[ok, base_cols].median(axis=1)
    y = np.log(price.loc[ok].div(base, axis=0))
    return y, base


def profile_curve(runup, lead, peak, persist, decay, xs):
    p = Profile(runup=runup, lead_days=lead, peak_days=peak, persist=persist, decay_days=decay, sd=0, confidence=0)
    return np.array([profile_effect(p, float(x)) for x in xs])


def fit_profile(xs: np.ndarray, ys: np.ndarray, decay_fixed: float | None = None) -> dict | None:
    """Least squares of the prior's profile (less its base-bin value) on one path: grid on lead, peak, decay;
    runup and runup x persist linear. xs are bin centres; the base bins are in xs with ys = their own values."""
    ok = np.isfinite(ys)
    xs, ys = xs[ok], ys[ok]
    if len(xs) < 8:
        return None
    base_x = np.array([b + 0.5 for b in BASE_BINS])
    best = None
    leads = [1, 2, 3, 4, 5, 6, 7, 8, 10, 12, 14]
    peaks = [x / 2 for x in range(-12, 9)]
    decays = [decay_fixed] if decay_fixed else [1, 2, 3, 4, 5, 7, 10, 14, 21, 28]
    for lead in leads:
        for peak in peaks:
            for decay in decays:
                # g1: the ramp and the part of the decay that goes away; g2: the part that persists
                g1 = profile_curve(1.0, lead, peak, 0.0, decay, xs) - profile_curve(1.0, lead, peak, 0.0, decay, base_x).mean()
                g_all = profile_curve(1.0, lead, peak, 1.0, decay, xs) - profile_curve(1.0, lead, peak, 1.0, decay, base_x).mean()
                g2 = g_all - g1
                A = np.vstack([g1, g2]).T
                coef, *_ = np.linalg.lstsq(A, ys, rcond=None)
                sse = float(((A @ coef - ys) ** 2).sum())
                if best is None or sse < best[0]:
                    best = (sse, lead, peak, decay, coef)
    sse, lead, peak, decay, (a, b) = best
    runup = float(a)
    persist = float(b / a) if abs(a) > 1e-6 else float("nan")
    kept = float(profile_curve(runup, lead, peak, persist, decay, [4.5])[0]) if math.isfinite(persist) else float("nan")
    return {"runup": runup, "lead_days": lead, "peak_days": peak, "decay_days": decay, "persist": persist,
            "at_day_4_5": kept, "rmse": math.sqrt(sse / len(xs))}


def describe(path: pd.Series) -> dict:
    """Peak, its bin, the run-up start and the share left on days 3 and 4 of one tag-house path (index: bins)."""
    after = path[(path.index >= -7) & (path.index <= LAST_FULL)].dropna()
    if after.empty:
        return {}
    kp = int(after.idxmax())
    pk = float(after.max())
    start = kp
    for k in range(kp - 1, FIRST_BIN - 1, -1):
        v = path.get(k, np.nan)
        if not np.isfinite(v) or v < 0.25 * pk:
            break
        start = k
    out = {"peak": pk, "peak_bin": kp, "start_bin": start, "lead": kp - start + 1}
    for k in (2, 3, 4):
        v = path.get(k, np.nan)
        out[f"d{k}"] = float(v) if np.isfinite(v) else float("nan")
        out[f"kept{k}"] = float(v / pk) if np.isfinite(v) and pk > 0.02 else float("nan")
    out["pre"] = {int(k): float(path.get(k, np.nan)) for k in (-7, -5, -3, -2)}
    return out


def house_rho(paths: dict[int, pd.Series]) -> float:
    """Median pairwise correlation across houses of the daily changes of a tag's path, bins -12 to -3."""
    ch = pd.DataFrame({h: s.reindex(range(FIRST_BIN, -2)).diff() for h, s in paths.items()}).dropna()
    if len(ch) < 5 or ch.shape[1] < 3:
        return float("nan")
    c = ch.corr().values
    iu = np.triu_indices_from(c, 1)
    return float(np.nanmedian(c[iu]))


def across(vals: list[float], rho: float) -> dict:
    v = np.array([x for x in vals if np.isfinite(x)])
    if len(v) < 3:
        return {"n": int(len(v))}
    n, mean, sd = len(v), float(v.mean()), float(v.std(ddof=1))
    t = t_ppf(0.95, n - 1)
    deff = 1 + (n - 1) * max(rho, 0.0) if np.isfinite(rho) else 1.0
    half, half_d = t * sd / math.sqrt(n), t * sd / math.sqrt(n / deff)
    return {"n": n, "mean": mean, "median": float(np.median(v)), "sd": sd, "lo": mean - half, "hi": mean + half,
            "lo_deff": mean - half_d, "hi_deff": mean + half_d, "n_eff": n / deff, "min": float(v.min()),
            "max": float(v.max())}


def boot_med_diff(a, b, reps=2000):
    a, b = np.asarray(a, float), np.asarray(b, float)
    a, b = a[np.isfinite(a)], b[np.isfinite(b)]
    if len(a) < 2 or len(b) < 2:
        return (float("nan"),) * 3
    est = float(np.median(a) - np.median(b))
    d = np.median(RNG.choice(a, (reps, len(a))), axis=1) - np.median(RNG.choice(b, (reps, len(b))), axis=1)
    lo, hi = np.percentile(d, [5, 95])
    return est, float(lo), float(hi)


def pct(x: float) -> str:
    return "n/a" if x is None or not np.isfinite(x) else f"{math.expm1(x) * 100:+.0f}%"


# ------------------------------------------------------------------ main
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
    priors = yaml.safe_load((REPO / "config" / "priors.yaml").read_text(encoding="utf-8"))
    ru = priors["event_types"]["raid_unlock"]["tags"]
    emph = {"resist_fire": 1.3, "hyjal_raid": 1.5}  # calendar.yaml raids-dec9 emphasis
    name = {int(i): (m.get("name") or "") for i, m in meta.items()}
    by_name = {}
    for i, n in sorted(name.items()):
        by_name.setdefault(n, i)
    stack = {int(i): bool(m.get("stackable")) for i, m in meta.items()}
    tags = {}

    def tg(i):
        if i not in tags:
            tags[i] = uni.tags_for(int(i), meta)
        return tags[i]

    panel = load_panel(a.data, a.archives, a.cache)
    snaps = panel.groupby("house")["ts"].nunique().to_dict()
    last_x = float(panel["x"].max())
    price, qty = bin_prices(panel)
    bins = sorted(price.columns)
    y, base = item_paths(price)
    bq = qty.reindex(y.index)[[c for c in BASE_BINS if c in qty.columns]].median(axis=1)
    out = {"made": pd.Timestamp.now(tz="UTC").isoformat(timespec="minutes"), "last_x": last_x, "snapshots": snaps,
           "bins": [int(b) for b in bins]}
    print(f"snapshots per house: {snaps}; last snapshot at day {last_x:+.2f}; bins {bins[0]}..{bins[-1]}")

    # snapshots per bin (the collector runs only while the owner's Mac is awake)
    nsnap = panel.assign(k=np.floor(panel["x"]).astype(int)).groupby(["house", "k"])["ts"].nunique().unstack("k")
    out["snapshots_per_bin"] = {int(k): int(nsnap[k].median()) for k in nsnap.columns}
    print("snapshots per bin (median over houses): " + " ".join(f"{k}:{int(nsnap[k].median())}" for k in nsnap.columns))

    # controls per house. The main one: trade goods of level 35 or more with no raid_unlock, Faire or holiday tag,
    # not named by a hotfix. The broad one (server_lifecycle's): every good with no raid_unlock tag.
    ru_tags = set(ru)
    other_events = {"dmf_turnin", "dmf_drop", "holiday_winter_veil", "winter_veil_cooking"}

    def broad_ok(i):
        return not (tg(i) & ru_tags) and name.get(i, "") not in HOTFIX_NAMED

    def ctrl_ok(i):
        m = meta.get(i) or {}
        lvl = max(m.get("level") or 0, m.get("req_level") or 0)
        n_ = name.get(i, "")
        return (broad_ok(i) and not (tg(i) & other_events) and m.get("class_id") == 7 and lvl >= 35
                and "Waylaid" not in n_ and "Writ" not in n_)

    ctrl, ctrl_broad, ctrl_ids = {}, {}, {}
    for h in HOUSES:
        yh = y.loc[h]
        full = [i for i in yh.index if bq.loc[(h, i)] >= 20 and yh.loc[i].notna().all()]
        ctrl_ids[h] = [i for i in full if ctrl_ok(i)]
        ctrl[h] = (yh.loc[ctrl_ids[h]].median(), len(ctrl_ids[h]))
        b_ids = [i for i in full if broad_ok(i)]
        ctrl_broad[h] = (yh.loc[b_ids].median(), len(b_ids))
    out["control"] = {h: {"n": n, "path": {int(k): round(float(v), 4) for k, v in c.items()}} for h, (c, n) in ctrl.items()}
    out["control_broad"] = {h: {"n": n, "path": {int(k): round(float(v), 4) for k, v in c.items()}}
                            for h, (c, n) in ctrl_broad.items()}
    print("\ncontrols (median log change against the base): per house, bins -9 -5 -3 -1 0 1 2 3")
    for h in HOUSES:
        for lab, (c, n) in (("main ", ctrl[h]), ("broad", ctrl_broad[h])):
            print(f"  {h} {lab} n={n:<4} " + " ".join(f"{pct(c.get(k)):>5}" for k in (-9, -5, -3, -1, 0, 1, 2, 3)))
    rel = pd.concat({h: y.loc[h] - ctrl[h][0] for h in HOUSES}, names=["house", "item"])
    rel_broad = pd.concat({h: y.loc[h] - ctrl_broad[h][0] for h in HOUSES}, names=["house", "item"])

    # the Dec 11 hotfix's step for each good it names, per house: the change from the 12 hours before it went live
    # (06:00-18:00 UTC; the drop starts about 18:00, before the 22:06 post) to 12-36 hours after the post, against
    # the control, less the same change of the raid goods it does not name (they share the unlock's fade)
    hourly = panel

    def hourly_rel(h, ids, t0, t1):
        """log(min / base) less the control's median at the same snapshot, from t0 to t1 (one row per snapshot)"""
        q = hourly[(hourly["house"] == h) & (hourly["ts"] >= t0) & (hourly["ts"] < t1)]
        bh = base.loc[h]
        q = q[q["item"].isin(bh.index)]
        q = q.assign(l=np.log(q["min"].values / bh.reindex(q["item"]).values))
        c = q[q["item"].isin(set(ctrl_ids[h]))].groupby("ts")["l"].median()
        g = q[q["item"].isin(set(ids))]
        return g.assign(l=g["l"].values - c.reindex(g["ts"]).values)

    def window_change(h, ids, pre, post):
        a_ = hourly_rel(h, ids, *pre).groupby("item")["l"].median()
        b_ = hourly_rel(h, ids, *post).groupby("item")["l"].median()
        return (b_ - a_).dropna()

    def liquid_ids(h, sel, mn=20):
        return [i for i in base.loc[h].index if sel(i) and bq.loc[(h, i)] >= mn]

    raid_any = ru_tags - {"pre_raid_bis"}

    def unnamed_raid(i):
        return bool(tg(i) & raid_any) and name.get(i, "") not in HOTFIX_NAMED

    pre11 = (HOTFIX_DEC11 - pd.Timedelta(hours=16), HOTFIX_DEC11 - pd.Timedelta(hours=4))
    post11 = (HOTFIX_DEC11 + pd.Timedelta(hours=12), HOTFIX_DEC11 + pd.Timedelta(hours=36))
    end = panel["ts"].max()
    late = (end - pd.Timedelta(hours=24), end + pd.Timedelta(minutes=1))
    steps, steps_late = {}, {}
    for h in HOUSES:
        named = [i for i in base.loc[h].index if name.get(i, "") in DEC11_ALL]
        ref_ids = liquid_ids(h, unnamed_raid, 20)
        ref = window_change(h, ref_ids, pre11, post11).median()
        ref_l = window_change(h, ref_ids, pre11, late).median()
        for i, v in window_change(h, named, pre11, post11).items():
            steps[(h, i)] = float(v - ref)
        for i, v in window_change(h, named, pre11, late).items():
            steps_late[(h, i)] = float(v - ref_l)
    # the step of the first 36 hours comes off bin 2, the step of the last 24 hours off bins 3 and 4
    adj = rel.copy()
    for (h, i), v in steps.items():
        if (h, i) in adj.index and 2 in adj.columns:
            adj.loc[(h, i), 2] = adj.loc[(h, i), 2] - v
    for (h, i), v in steps_late.items():
        if (h, i) in adj.index:
            for k in (3, 4):
                if k in adj.columns:
                    adj.loc[(h, i), k] = adj.loc[(h, i), k] - v

    def members(h, sel, liquid=True, table=None):
        r = (rel if table is None else table).loc[h]
        ids = [i for i in r.index if sel(i)]
        if liquid:
            ids = [i for i in ids if (bq.loc[(h, i)] >= 20 if stack.get(i, True) else bq.loc[(h, i)] >= 1)]
        ids = [i for i in ids if r.loc[i].reindex([-1, 0]).notna().any()]
        return r.loc[ids]

    fit_bins = [b for b in bins if b <= LAST_FULL]
    xs = np.array([b + 0.5 for b in fit_bins])
    group_rows = {}

    def study(label, sel, prior=None, liquid=True, table=None):
        paths, desc, fits, fits_d, ns = {}, {}, {}, {}, {}
        for h in HOUSES:
            m = members(h, sel, liquid, table)
            if len(m) < 3:
                continue
            path = m.median()
            paths[h], ns[h] = path, len(m)
            desc[h] = describe(path)
            yy = path.reindex(fit_bins).values.astype(float)
            fits[h] = fit_profile(xs, yy)
            if prior:
                fits_d[h] = fit_profile(xs, yy, decay_fixed=prior["decay_days"])
        if len(paths) < 3:
            return None
        rho = house_rho(paths)
        pooled = pd.DataFrame(paths).median(axis=1)
        res = {"n_items": ns, "rho": rho, "pooled_path": {int(k): round(float(v), 4) for k, v in pooled.items()},
               "pooled_desc": describe(pooled),
               "pooled_fit": fit_profile(xs, pooled.reindex(fit_bins).values.astype(float)),
               "houses": {h: {"desc": desc[h], "fit": fits[h], "fit_prior_decay": fits_d.get(h)} for h in paths}}
        summ = {}
        for key, get in [("peak", lambda h: desc[h].get("peak")), ("peak_bin", lambda h: desc[h].get("peak_bin")),
                         ("lead", lambda h: desc[h].get("lead")), ("start_bin", lambda h: desc[h].get("start_bin")),
                         ("d3", lambda h: desc[h].get("d3")), ("kept3", lambda h: desc[h].get("kept3")),
                         ("d4", lambda h: desc[h].get("d4")),
                         ("runup", lambda h: (fits[h] or {}).get("runup")),
                         ("fit_peak", lambda h: (fits[h] or {}).get("peak_days")),
                         ("fit_lead", lambda h: (fits[h] or {}).get("lead_days")),
                         ("fit_decay", lambda h: (fits[h] or {}).get("decay_days")),
                         ("fit_persist", lambda h: (fits[h] or {}).get("persist")),
                         ("at_4_5", lambda h: (fits[h] or {}).get("at_day_4_5")),
                         ("persist_prior_decay", lambda h: (fits_d.get(h) or {}).get("persist")),
                         ("runup_prior_decay", lambda h: (fits_d.get(h) or {}).get("runup"))]:
            summ[key] = across([float(get(h)) if get(h) is not None else np.nan for h in paths], rho)
        res["across"] = summ
        if prior:
            res["prior"] = prior
        group_rows[label] = res
        return res

    def show_tag(label, r, prior_peak=None):
        s = r["across"]
        f = r["pooled_fit"] or {}
        print(f"{label:<26} {int(np.median(list(r['n_items'].values()))):>4} {r['rho']:>5.2f} "
              f"{pct(s['peak'].get('mean')):>6} ({pct(s['peak'].get('lo_deff'))}..{pct(s['peak'].get('hi_deff'))}) "
              f"{s['peak_bin'].get('median', float('nan')):>5.1f} {s['lead'].get('median', float('nan')):>5.1f} "
              f"{pct(s['d3'].get('mean')):>6} {pct(s['d4'].get('mean')):>6} "
              f"| fit {f.get('runup', float('nan')):+.2f} L{f.get('lead_days', '')} P{f.get('peak_days', '')} "
              f"D{f.get('decay_days', '')} p{f.get('persist', float('nan')):+.2f} @4.5 {pct(f.get('at_day_4_5'))}"
              + (f" | prior {pct(prior_peak)}" if prior_peak is not None else ""))

    head = (f"{'tag':<26} {'n':>4} {'rho':>5} {'peak (deff 90%)':>20} {'bin':>5} {'lead':>5} {'day 3':>6} {'day 4*':>6}"
            " | pooled fit: runup lead peak decay persist, at day 4.5")
    # 1. the tags of priors' raid_unlock profile
    for variant, table, sel_extra in (("as observed", None, None),
                                      ("Dec 11 step taken out of the goods it names (the unlock alone)", adj, None),
                                      ("goods named by the Dec 8 or Dec 11 hotfixes left out", None, "unnamed"),
                                      ("against the broad control (every good with no raid_unlock tag)", rel_broad, None)):
        print(f"\n== raid_unlock tags, {variant}: median over goods; houses as replicates; *day 4 = evening hours only")
        print(head)
        for tag, pr in ru.items():
            prior = dict(pr)
            prior["runup_emph"] = pr["runup"] * emph.get(tag, 1.0)
            if sel_extra:
                sel = lambda i, t=tag: t in tg(i) and name.get(i, "") not in HOTFIX_NAMED  # noqa: E731
            else:
                sel = lambda i, t=tag: t in tg(i)  # noqa: E731
            key = tag if variant == "as observed" else f"{tag}|{variant.split(' ')[0]}"
            r = study(key, sel, prior, liquid=(tag != "pre_raid_bis"), table=table)
            if r is None:
                print(f"{tag:<26} too few goods")
                continue
            show_tag(tag, r, prior["runup_emph"])

    # 1c. the house fits, across houses (the unlock alone: the Dec 11 step taken out)
    print("\n== profile fits per house, the unlock alone (Dec 11 step out): mean of 7 house fits; 90% t interval "
          "widened by the design effect; median lead/peak/decay/persist; the level at day 4.5")
    print(f"{'tag':<18} {'runup (log)':>24} {'n_eff':>5} {'lead':>5} {'peak':>5} {'decay':>5} {'persist':>7} "
          f"{'@4.5':>6} {'persist|D=prior':>15} | prior runup lead peak persist decay")
    fit_table = {}
    for tag, pr in ru.items():
        r = group_rows.get(f"{tag}|Dec")
        if not r:
            continue
        s_ = r["across"]
        ru_ = s_["runup"]
        fit_table[tag] = {k: s_[k] for k in ("runup", "fit_lead", "fit_peak", "fit_decay", "fit_persist", "at_4_5",
                                              "persist_prior_decay", "runup_prior_decay", "peak", "d3")}
        print(f"{tag:<18} {ru_.get('mean', float('nan')):+.2f} ({ru_.get('lo_deff', float('nan')):+.2f}..{ru_.get('hi_deff', float('nan')):+.2f}) "
              f"{ru_.get('n_eff', float('nan')):>5.1f} {s_['fit_lead'].get('median', float('nan')):>5.0f} "
              f"{s_['fit_peak'].get('median', float('nan')):>5.1f} {s_['fit_decay'].get('median', float('nan')):>5.0f} "
              f"{s_['fit_persist'].get('median', float('nan')):>+7.2f} {pct(s_['at_4_5'].get('mean')):>6} "
              f"{s_['persist_prior_decay'].get('median', float('nan')):>+15.2f} | {pr['runup']:+.2f} {pr['lead_days']} "
              f"{pr['peak_days']} {pr['persist']:+.2f} {pr['decay_days']}")
    out["fit_table"] = fit_table

    # 2. the owner's goods, one by one and as groups
    print("\n== the owner's goods: pooled over houses (median of house paths), against the control")
    print(f"{'good':<34} {'houses':>6} {'d-7':>5} {'d-3':>5} {'d-1':>5} {'d0':>5} {'d1':>5} {'d2':>5} {'d3':>5} "
          f"{'d4':>5} {'peak bin':>8} {'base':>8}")
    goods_out = {}
    for grp, names in GOODS.items():
        ids = [by_name[n] for n in names if n in by_name]
        r = study("goods:" + grp, lambda i, s=set(ids): i in s, liquid=False)
        for n in names:
            i = by_name.get(n)
            if i is None:
                continue
            hs = [h for h in HOUSES if (h, i) in rel.index]
            if len(hs) < 3:
                continue
            m = pd.DataFrame({h: rel.loc[(h, i)] for h in hs})
            pooled = m.median(axis=1)
            d = describe(pooled)
            b = float(np.median([base.loc[(h, i)] for h in hs]))
            goods_out[n] = {"group": grp, "houses": len(hs), "path": {int(k): round(float(v), 4) for k, v in pooled.items()},
                            "desc": d, "base_copper_median": b,
                            "peak_bin_by_house": {h: describe(m[h]).get("peak_bin") for h in hs}}
            print(f"{n:<34} {len(hs):>6} " + " ".join(f"{pct(pooled.get(k)):>5}" for k in (-7, -3, -1, 0, 1, 2, 3, 4))
                  + f" {d.get('peak_bin', ''):>8} {b / 1e4:>7.2f}g")
        if r:
            s = r["across"]
            print(f"  -> {grp}: peak {pct(s['peak'].get('mean'))} ({pct(s['peak'].get('lo'))}..{pct(s['peak'].get('hi'))}), "
                  f"bin {s['peak_bin'].get('median')}, lead {s['lead'].get('median')}, day3 {pct(s['d3'].get('mean'))}, rho {r['rho']:.2f}")
    out["goods"] = goods_out

    # 3. hotfixes
    hf = {}
    print("\n== Dec 11 hotfix (post 22:06 UTC; prices fall from about 18:00): 06-18 UTC Dec 11 against 12-36 h after "
          "the post (and the last 24 h), against the control; diff = less the raid goods it did not name")
    pre, post = pre11, post11
    groups11 = {
        "herbs it cuts": lambda i: name.get(i, "") in DEC11_HERBS,
        "products it changes": lambda i: name.get(i, "") in DEC11_PRODUCTS,
        "crate adds (Dark Rune, Death Lotus)": lambda i: name.get(i, "") in {"Dark Rune", "Death Lotus"},
        "raid goods it does not name": unnamed_raid,
        "other herbs": lambda i: (meta.get(i) or {}).get("subclass") == "Herb" and name.get(i, "") not in HOTFIX_NAMED,
    }
    for label, sel in groups11.items():
        rows = {}
        for h in HOUSES:
            ids = liquid_ids(h, sel, 5)
            ref = liquid_ids(h, groups11["raid goods it does not name"], 20)
            g, r_ = window_change(h, ids, pre, post), window_change(h, ref, pre, post)
            gl, rl = window_change(h, ids, pre, late), window_change(h, ref, pre, late)
            if len(g) < 1:
                continue
            rows[h] = {"n": int(len(g)), "vs_control": float(g.median()), "did": float(g.median() - r_.median()),
                       "did_last24": float(gl.median() - rl.median()), "vs_control_last24": float(gl.median()),
                       "items": {name.get(i, str(i)): round(float(v), 3) for i, v in g.items()} if len(g) <= 12 else None}
        rho = float("nan")
        hf.setdefault("dec11", {})[label] = {"houses": rows, "did": across([r["did"] for r in rows.values()], rho),
                                             "did_last24": across([r["did_last24"] for r in rows.values()], rho),
                                             "vs_control": across([r["vs_control"] for r in rows.values()], rho)}
        s = hf["dec11"][label]
        print(f"  {label:<38} n~{int(np.median([r['n'] for r in rows.values()])):<3} vs control {pct(s['vs_control'].get('mean'))} "
              f"diff {pct(s['did'].get('mean'))} ({pct(s['did'].get('lo'))}..{pct(s['did'].get('hi'))}; houses "
              f"{pct(s['did'].get('min'))}..{pct(s['did'].get('max'))}); last 24 h diff {pct(s['did_last24'].get('mean'))}")

    # the kit goods one by one across the Dec 11 hotfix
    print("  kit goods across the hotfix (vs control, pooled median of houses): 12-36 h after / last 24 h")
    kit11 = {}
    for n in list(KIT) + ["Flask of Distilled Wisdom", "Gromsblood", "Dreamfoil", "Black Lotus", "Mountain Silversage",
                          "Greater Fire Protection Potion"]:
        i = by_name.get(n)
        v = [window_change(h, [i], pre, post) for h in HOUSES]
        vl = [window_change(h, [i], pre, late) for h in HOUSES]
        v = [float(s.iloc[0]) for s in v if len(s)]
        vl = [float(s.iloc[0]) for s in vl if len(s)]
        if v:
            kit11[n] = {"post": float(np.median(v)), "last24": float(np.median(vl)) if vl else None, "houses": len(v)}
            print(f"    {n:<32} {pct(np.median(v)):>6} / {pct(np.median(vl)) if vl else 'n/a':>6} ({len(v)} houses)")
    hf["dec11_goods"] = kit11

    print("\n== Dec 1 hotfix (about 18:00 UTC): 24 h before against 12-36 h after, against the control")
    pre1 = (HOTFIX_DEC1 - pd.Timedelta(hours=24), HOTFIX_DEC1)
    post1 = (HOTFIX_DEC1 + pd.Timedelta(hours=12), HOTFIX_DEC1 + pd.Timedelta(hours=36))

    def sub(m, s):
        return (m or {}).get("subclass") == s

    groups1 = {
        "food & drink": lambda i: (meta.get(i) or {}).get("class_id") == 0 and sub(meta.get(i), "Food & Drink"),
        "bandages": lambda i: "Bandage" in name.get(i, ""),
        "healing potions": lambda i: "Healing Potion" in name.get(i, ""),
        "mana potions (not named)": lambda i: "Mana Potion" in name.get(i, ""),
        "raid consumables": lambda i: "raid_consumable" in tg(i),
    }
    for label, sel in groups1.items():
        rows = {}
        for h in HOUSES:
            ids = liquid_ids(h, sel, 20)
            g = window_change(h, ids, pre1, post1)
            if len(g):
                rows[h] = {"n": int(len(g)), "vs_control": float(g.median())}
        s = across([r["vs_control"] for r in rows.values()], float("nan"))
        hf.setdefault("dec1", {})[label] = {"houses": rows, "vs_control": s}
        if rows:
            print(f"  {label:<26} n~{int(np.median([r['n'] for r in rows.values()])):<4} {pct(s.get('mean'))} "
                  f"({pct(s.get('lo'))}..{pct(s.get('hi'))}; houses {pct(s.get('min'))}..{pct(s.get('max'))})")

    print("\n== Dec 8 reagent cut: bins -4..-3 against -1..0, named reagents against same-tag goods not named")
    for n in sorted(DEC8_REAGENTS):
        i = by_name.get(n)
        if i is None:
            continue
        v = []
        for h in HOUSES:
            if (h, i) not in rel.index:
                continue
            r = rel.loc[h]
            own = r.loc[i]
            peers = [j for j in r.index if (tg(j) & tg(i) & {"endgame_crafting", "crafted_tier_mat", "enchanting_mat"})
                     and name.get(j, "") not in HOTFIX_NAMED and bq.loc[(h, j)] >= 20]
            if len(peers) < 5:
                continue
            pe = r.loc[peers]
            d_own = own.reindex([-1, 0]).mean() - own.reindex([-4, -3]).mean()
            d_peer = (pe[[-1, 0]].mean(axis=1) - pe[[-4, -3]].mean(axis=1)).median()
            if np.isfinite(d_own):
                v.append(float(d_own - d_peer))
        if v:
            s = across(v, float("nan"))
            hf.setdefault("dec8", {})[n] = s
            print(f"  {n:<22} {pct(s['mean'])} ({pct(s.get('lo'))}..{pct(s.get('hi'))}), {len(v)} houses")

    # 4. the kit in gold
    print("\n== the kit in gold (assumption: 8 Major Mana, 4 Greater Mageblood, 4 Dark Rune, 4 Sage's Tea a week)")
    kit_ids = {n: by_name[n] for n in KIT}
    kit = {}
    for h in HOUSES:
        row = {}
        for k in bins:
            tot, ok = 0.0, True
            for n, q in KIT.items():
                v = price.get(k, pd.Series(dtype=float)).get((h, kit_ids[n]), np.nan)
                if not np.isfinite(v):
                    ok = False
                    break
                tot += q * v
            row[int(k)] = tot / 1e4 if ok else float("nan")
        kit[h] = row
    kdf = pd.DataFrame(kit)
    print("  bin  " + " ".join(f"{h:>6}" for h in HOUSES) + "  median")
    for k in kdf.index:
        print(f"  {k:>3}  " + " ".join(f"{v:>6.1f}" for v in kdf.loc[k]) + f"  {kdf.loc[k].median():>6.1f}")
    # the kit without the Dec 11 step (its goods' own steps per house put back), bins 2 and 3
    cf = {}
    for h in HOUSES:
        for k in (2, 3):
            tot = 0.0
            for n, q in KIT.items():
                i = kit_ids[n]
                v = price.get(k, pd.Series(dtype=float)).get((h, i), np.nan)
                tot += q * v * math.exp(-(steps if k == 2 else steps_late).get((h, i), 0.0))
            cf.setdefault(k, {})[h] = tot / 1e4
    print("  without the Dec 11 step: " + " ".join(f"bin {k}: {np.nanmedian(list(v.values())):.1f}g" for k, v in cf.items()))
    out["kit_gold_without_dec11"] = {k: round(float(np.nanmedian(list(v.values()))), 2) for k, v in cf.items()}
    # the kit over the unlock, 2-hour blocks, median over houses (gold)
    blk = panel[(panel["x"] >= -4) & panel["item"].isin(set(kit_ids.values()))].copy()
    blk["b"] = blk["ts"].dt.floor("2h")
    bm = blk.groupby(["house", "b", "item"])["min"].median().unstack("item")
    bm = bm[[kit_ids[n] for n in KIT]]
    kg = (bm * np.array(list(KIT.values()))).sum(axis=1, min_count=len(KIT)) / 1e4
    kg = kg.unstack("house").median(axis=1)
    print("  the kit every 6 hours (UTC block start: gold, median of houses; blocks with no snapshot left out)")
    k6 = kg.groupby(kg.index.floor("6h")).median()
    for i0 in range(0, len(k6), 8):
        print("   " + "  ".join(f"{t:%b %d %H}h {v:.1f}" for t, v in k6.iloc[i0:i0 + 8].items()))
    out["kit_gold_6h"] = {f"{t:%Y-%m-%dT%H:%MZ}": round(float(v), 2) for t, v in k6.items()}
    top = kg.sort_values(ascending=False).head(5)
    print("  the kit's dearest 2-hour blocks (UTC, median of houses): "
          + ", ".join(f"{t:%b %d %H:%M} {v:.1f}g" for t, v in top.items()))
    out["kit_gold_2h_top"] = {f"{t:%Y-%m-%dT%H:%MZ}": round(float(v), 2) for t, v in top.items()}
    out["kit_gold_2h"] = {f"{t:%Y-%m-%dT%H:%MZ}": round(float(v), 2) for t, v in kg.items()}
    out["kit_gold"] = {int(k): {h: (round(float(v), 2) if np.isfinite(v) else None) for h, v in kdf.loc[k].items()}
                       for k in kdf.index}
    out["kit_control"] = {h: {int(k): round(float(v), 4) for k, v in ctrl[h][0].items()} for h in HOUSES}

    # 5. like-for-like hours: the night hours 00:00-07:59 UTC (5 pm to 1 am Phoenix, the raid evening) of each bin,
    # so the partial last bin (only those hours) compares with the others
    night = panel[panel["ts"].dt.hour < 8]
    nprice, _ = bin_prices_n(night, 4)
    ny, _ = item_paths(nprice)
    nctrl = {h: ny.loc[h].reindex([i for i in ctrl_ids[h] if i in ny.loc[h].index]).median() for h in HOUSES}
    nrel = pd.concat({h: ny.loc[h] - nctrl[h] for h in HOUSES}, names=["house", "item"])
    print("\n== evening hours only (00-08 UTC of each bin), pooled median of houses, against the control")
    nb = [k for k in sorted(nprice.columns) if k >= -3]
    print(f"{'good':<34} " + " ".join(f"{'d' + str(k):>5}" for k in nb))
    night_out = {}
    for n in list(KIT) + ["Lesser Mana Oil", "Flask of Distilled Wisdom", "Greater Fire Protection Potion", "Gromsblood",
                          "Dreamfoil", "Black Lotus", "Large Brilliant Shard", "Nexus Crystal", "Mooncloth"]:
        i = by_name.get(n)
        hs = [h for h in HOUSES if (h, i) in nrel.index]
        if len(hs) < 3:
            continue
        pooled = pd.DataFrame({h: nrel.loc[(h, i)] for h in hs}).median(axis=1)
        night_out[n] = {int(k): round(float(pooled.get(k, np.nan)), 4) for k in nb}
        print(f"{n:<34} " + " ".join(f"{pct(pooled.get(k)):>5}" for k in nb))
    out["evening_hours"] = night_out
    nkit = {}
    for h in HOUSES:
        nkit[h] = {int(k): (sum(q * nprice[k].get((h, kit_ids[n]), np.nan) for n, q in KIT.items()) / 1e4) for k in nb}
    nk = pd.DataFrame(nkit)
    print("  kit in gold, evening hours: " + " ".join(f"d{k}:{nk.loc[k].median():.1f}" for k in nk.index))
    out["kit_gold_evening"] = {int(k): round(float(nk.loc[k].median()), 2) for k in nk.index}

    out["groups"] = group_rows
    out["hotfixes"] = hf
    if a.out:
        a.out.write_text(json.dumps(out, indent=1, default=lambda o: None if isinstance(o, float) and not math.isfinite(o)
                                    else (int(o) if isinstance(o, np.integer) else float(o))), encoding="utf-8")


if __name__ == "__main__":
    main()
