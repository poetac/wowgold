"""Longer horizons (3, 7, 14 days): does the forecast's drift (and its event effects) beat simpler level forecasts?

In-sample period, house 114 scans. The only long price series is house 114's Auctionator backfill (Nov 6-27, a scan
most days) plus the API daily rollups of house 114 for Nov 28-30. The same scans calibrated the wager model
(wowgold.calibrate_fit), and the priors were written while these weeks were being watched: nothing here is held out.

Causal replay (reuses wowgold.calibrate: load_history, causal_view, market_drifts):
  origin  = every FULL scan day from the 7th scan day on; the view is what the live system had at that day's end
  target  = origin + h calendar days (h = 3, 7, 14), graded only where the target day is a full scan and the item's
            scan that day is not a partial look (calibrate's grading-only flag), actual = the target day's scan
            price (mid of Auctionator's lowest and highest minimum, the `mkt` the view and the forecast start from)
  extension: targets Nov 28-30 come from daily/114 (API mkt_avg), bridged to the scan scale by each item's ratio
            scan mid / API mkt_avg on Nov 27 (the one day both exist); items whose ratio is outside 0.67-1.5 drop.

Forecasters (one median each; spread = the engine's own 10-90 band, re-centred, so coverage is comparable):
  engine          forecast_items with config/priors.yaml + calendar.yaml (recurring events, as settings say) and
                  the market drift known that day (calibrate.market_drifts: the index from the scans up to that day)
  engine_nodrift  same, lifecycle drift and market drift set to 0 (event effects kept)
  engine_noevent  same as engine, empty calendar (drift only)
  engine_clamp    tag drift + market drift clamped together to [-6%, +3%] a week (today: tag part clamped, then
                  market drift added)
  naive           the origin day's scan price
  med7            the median scan price of the last 7 scan days (causal_view's b50): full reversion
  half7           halfway between naive and med7 (log)
  fam_cls         naive + a pooled empirical drift: OLS slope of log price over the last 14 days (full scans,
                  >= 4 points) per item, median per item family (class/subclass), shrunk toward the all-item
                  median with weight n/(n+10), capped at +-3% a day
  fam_tag         same, family = the item's lifecycle tag when it has one, class/subclass otherwise

Metrics per horizon: MAE of log(pred/actual), median |pred/actual - 1|, bias (mean log(pred/actual)), coverage of
the 10-90 band; bootstrap CIs (2000 resamples of origin days) for MAE and for the paired MAE difference.

Second part: did Nov 6-27 look like the priors' "early" phase? Per item OLS slope of log scan price per week over
full, non-partial days (>= 6 points); median per lifecycle tag with a bootstrap CI over items, beside the prior.

    PYTHONPATH=src python -I research/forecast/longer_horizons.py --data <copy of the data branch> --out <stem>

Writes <stem>.json and <stem>.md (derived numbers only). The data directory gets a .calib_cache (use a copy).
"""

from __future__ import annotations

import argparse
import json
import math
from datetime import datetime, timedelta
from pathlib import Path

import numpy as np
import pandas as pd

from wowgold import calibrate as C
from wowgold import forecast as F
from wowgold.calendar import Calendar
from wowgold.config import REPO_ROOT
from wowgold.pipeline import LAUNCH
from wowgold.universe import Universe

HORIZONS = (3, 7, 14)
LIFE_TAGS = ("early_premium", "cooldown_product", "scarce_material", "profession_leveling", "pre_raid_bis",
             "collectible", "raid_consumable", "lowlevel_mat")
FORECASTERS = ("engine", "engine_nodrift", "engine_noevent", "engine_clamp", "naive", "med7", "half7", "fam_cls",
               "fam_tag")
Z90 = 1.2816


class ClampPriors(F.Priors):
    """weekly_drift = clamp(tag drift + market drift); the market drift is then passed to forecast_items as 0."""

    def __init__(self, raw: dict, market: float):
        super().__init__(raw)
        self.market = market

    def weekly_drift(self, tags, weeks_since_launch):
        tot = 0.0
        for tag in tags:
            d = self.drift.get(tag)
            if d is None:
                continue
            if isinstance(d, dict):
                tot += float(d.get("early", 0) if weeks_since_launch < float(d.get("switch_weeks_after_launch", 12)) else d.get("late", 0))
            else:
                tot += float(d)
        return max(-0.06, min(0.03, tot + self.market))


def family_key(meta: dict | None) -> str:
    m = meta or {}
    return f"{m.get('class') or '?'}/{m.get('subclass') or '?'}"


def item_slopes(h: C.History, t: int, items, span: int = 14) -> dict[int, float]:
    """Per item OLS slope (log price per day) over full scan days in the last `span` calendar days up to day t."""
    d_t = datetime.fromisoformat(h.days[t]).date()
    cols = [j for j in range(t + 1) if h.full[j] and (d_t - datetime.fromisoformat(h.days[j]).date()).days < span]
    if len(cols) < 4:
        return {}
    x = np.array([(datetime.fromisoformat(h.days[j]).date() - d_t).days for j in cols], float)
    mid = h.mid.loc[list(items), [h.days[j] for j in cols]].to_numpy(float)
    out = {}
    for k, item in enumerate(items):
        y = mid[k]
        ok = np.isfinite(y) & (y > 0)
        if ok.sum() < 4:
            continue
        xx, yy = x[ok], np.log(y[ok])
        xc = xx - xx.mean()
        den = float((xc ** 2).sum())
        if den <= 0:
            continue
        out[int(item)] = float((xc * (yy - yy.mean())).sum() / den)
    return out


def pooled_drift(slopes: dict[int, float], keys: dict[int, str], k0: float = 10.0, cap: float = 0.03) -> dict[int, float]:
    if not slopes:
        return {}
    allmed = float(np.median(list(slopes.values())))
    fam: dict[str, list] = {}
    for i, s in slopes.items():
        fam.setdefault(keys.get(i, "?"), []).append(s)
    est = {f: (len(v) * float(np.median(v)) + k0 * allmed) / (len(v) + k0) for f, v in fam.items()}
    return {i: float(np.clip(est.get(k, allmed), -cap, cap)) for i, k in keys.items()}


def load_extension(data: Path, h: C.History) -> tuple[pd.DataFrame, dict]:
    """item x day (Nov 28..) actuals from daily/114 on the scan scale, plus bridge stats."""
    p = data / "daily" / "114" / "2026-11.csv"
    if not p.exists() or "2026-11-27" not in h.days:
        return pd.DataFrame(), {}
    d = pd.read_csv(p, usecols=["day", "item", "mkt_avg"])
    d["item"] = d["item"].astype(int)
    piv = d.pivot_table(index="item", columns="day", values="mkt_avg", aggfunc="first")
    bf27 = h.mid["2026-11-27"].where(~h.partial["2026-11-27"].astype(bool))
    common = piv.index.intersection(bf27.dropna().index)
    ratio = (bf27.loc[common] / piv.loc[common, "2026-11-27"]).replace([np.inf, -np.inf], np.nan).dropna()
    keep = ratio[(ratio >= 0.67) & (ratio <= 1.5)]
    later = [c for c in piv.columns if c > "2026-11-27"]
    ext = piv.loc[keep.index, later].mul(keep, axis=0)
    stats = {"items_both_on_nov27": int(len(ratio)), "kept": int(len(keep)), "ratio_median": round(float(ratio.median()), 3),
             "ratio_iqr": [round(float(ratio.quantile(.25)), 3), round(float(ratio.quantile(.75)), 3)], "days": later}
    return ext, stats


def actual_lookup(h: C.History, ext: pd.DataFrame):
    full = {d: f for d, f in zip(h.days, h.full)}

    def get(item: int, day: str) -> float:
        if day in full:
            if not full[day]:
                return np.nan
            if bool(h.partial.at[item, day]) if item in h.partial.index else True:
                return np.nan
            v = h.mid.at[item, day] if item in h.mid.index else np.nan
            return float(v) if v and v > 0 else np.nan
        if not ext.empty and day in ext.columns and item in ext.index:
            v = ext.at[item, day]
            return float(v) if v and v > 0 else np.nan
        return np.nan
    return get


def replay(data: Path, use_ext: bool = True, log=print) -> tuple[pd.DataFrame, dict]:
    h = C.load_history(data)
    uni = Universe.load(REPO_ROOT / "config" / "universe.yaml")
    uni.resolve(h.meta)       # curated names -> ids (calibrate_fit skips this, so its views carry auto tags only)
    priors_raw = F.Priors.load(REPO_ROOT / "config" / "priors.yaml").raw
    cal = Calendar.load(REPO_ROOT / "config" / "calendar.yaml")
    nodrift_raw = {**priors_raw, "lifecycle_drift_per_week": {}}
    mdrift = C.market_drifts(data, h)
    ext, bridge = load_extension(data, h) if use_ext else (pd.DataFrame(), {})
    get = actual_lookup(h, ext)
    all_days = list(h.days) + (list(ext.columns) if not ext.empty else [])
    first = 6                                   # the 7th scan day
    origins = [t for t in range(first, len(h.days)) if h.full[t]]
    empty_h = pd.DataFrame(columns=["ts", "item", "mkt"])
    rows = []
    for t in origins:
        day = h.days[t]
        d0 = datetime.fromisoformat(day).date()
        tdays = {hz: (d0 + timedelta(days=hz)).isoformat() for hz in HORIZONS}
        tdays = {hz: d for hz, d in tdays.items() if d in all_days}
        if not tdays:
            continue
        v = C.causal_view(h, t, uni)
        if v.empty:
            continue
        # only items with at least one gradable target
        act = {hz: {int(i): get(int(i), d) for i in v.index} for hz, d in tdays.items()}
        items = [int(i) for i in v.index if any(np.isfinite(act[hz][int(i)]) for hz in act)]
        if not items:
            continue
        v = v.loc[items]
        now = C._day_end(day)
        md = float(mdrift.get(t, 0.0))
        hz_tuple = tuple(sorted(tdays))
        runs = {
            "engine": F.forecast_items(v, empty_h, cal, F.Priors(priors_raw), now, LAUNCH, md, horizons=hz_tuple, recurring=True)[1],
            "engine_nodrift": F.forecast_items(v, empty_h, cal, F.Priors(nodrift_raw), now, LAUNCH, 0.0, horizons=hz_tuple, recurring=True)[1],
            "engine_noevent": F.forecast_items(v, empty_h, Calendar([], []), F.Priors(priors_raw), now, LAUNCH, md, horizons=hz_tuple, recurring=True)[1],
            "engine_clamp": F.forecast_items(v, empty_h, cal, ClampPriors(priors_raw, md), now, LAUNCH, 0.0, horizons=hz_tuple, recurring=True)[1],
        }
        pts = {}
        for name, p in runs.items():
            p = p[p["label"].isin([f"+{hz}d" for hz in hz_tuple])]
            pts[name] = {(int(r.item), int(r.label[1:-1])): (float(r.median), float(r.p10), float(r.p90), float(r.effect))
                         for r in p.itertuples()}
        keys_cls = {i: family_key(h.meta.get(i)) for i in items}
        life = {i: [x for x in (v.at[i, "tags"] or []) if x in LIFE_TAGS] for i in items}
        keys_tag = {i: (sorted(life[i])[0] if life[i] else keys_cls[i]) for i in items}
        sl = item_slopes(h, t, items)
        fam_c = pooled_drift(sl, keys_cls)
        fam_t = pooled_drift(sl, keys_tag)
        log(f"origin {day}: {len(items)} items, market drift {md:+.4f}/wk, targets {tdays}")
        for i in items:
            r = v.loc[i]
            last = float(r["mkt"])
            b50 = float(r["b50"])
            cls = C.item_class(h.meta.get(i), r)
            for hz, d in tdays.items():
                a = act[hz][i]
                e = pts["engine"].get((i, hz))
                if not np.isfinite(a) or e is None or last <= 0:
                    continue
                # the engine's own spread (log), re-centred on each simple forecaster's median
                sd_lo = math.log(e[0] / e[1]) if e[1] > 0 else np.nan
                sd_hi = math.log(e[2] / e[0]) if e[0] > 0 else np.nan
                med = {k: pts[k][(i, hz)][0] for k in ("engine", "engine_nodrift", "engine_noevent", "engine_clamp") if (i, hz) in pts[k]}
                med["naive"] = last
                med["med7"] = b50
                med["half7"] = math.exp(0.5 * math.log(last) + 0.5 * math.log(b50))
                med["fam_cls"] = last * math.exp(fam_c.get(i, 0.0) * hz)
                med["fam_tag"] = last * math.exp(fam_t.get(i, 0.0) * hz)
                row = {"origin": day, "target": d, "h": hz, "item": i, "cls": cls, "life": ",".join(life[i]),
                       "ext": d not in h.days, "actual": a, "effect": e[3], "sd_lo": sd_lo, "sd_hi": sd_hi}
                for k, m in med.items():
                    row[f"m_{k}"] = m
                for k in ("engine", "engine_nodrift", "engine_noevent", "engine_clamp"):
                    if (i, hz) in pts[k]:
                        _, lo, hi, _ = pts[k][(i, hz)]
                        row[f"lo_{k}"], row[f"hi_{k}"] = lo, hi
                for k in ("naive", "med7", "half7", "fam_cls", "fam_tag"):
                    row[f"lo_{k}"] = med[k] * math.exp(-sd_lo)
                    row[f"hi_{k}"] = med[k] * math.exp(sd_hi)
                rows.append(row)
    info = {"days": h.days, "full": h.full, "origins": [h.days[t] for t in origins], "bridge": bridge,
            "market_drift": {h.days[t]: round(mdrift.get(t, 0.0), 4) for t in origins}}
    return pd.DataFrame(rows), info


# ------------------------------------------------------------------------------------------------------- scoring
def _metrics(g: pd.DataFrame, k: str) -> dict:
    e = np.log(g[f"m_{k}"].to_numpy(float) / g["actual"].to_numpy(float))
    cov = ((g[f"lo_{k}"] <= g["actual"]) & (g["actual"] <= g[f"hi_{k}"])).to_numpy(float)
    return {"mae": float(np.mean(np.abs(e))), "med_miss": float(np.median(np.abs(np.exp(e) - 1))),
            "bias": float(np.mean(e)), "bias_med": float(np.median(e)), "cov": float(np.mean(cov))}


def _boot(g: pd.DataFrame, k: str, ref: str | None, B: int, rng) -> tuple:
    """Bootstrap over origin days: CI of MAE (and of MAE(k) - MAE(ref) when ref)."""
    ae = {x: np.abs(np.log(g[f"m_{x}"].to_numpy(float) / g["actual"].to_numpy(float))) for x in {k, ref} if x}
    od = g["origin"].to_numpy()
    days = np.unique(od)
    idx = {d: np.where(od == d)[0] for d in days}
    out = []
    for _ in range(B):
        pick = np.concatenate([idx[d] for d in rng.choice(days, size=len(days), replace=True)])
        m = ae[k][pick].mean()
        out.append(m - ae[ref][pick].mean() if ref else m)
    return float(np.quantile(out, 0.05)), float(np.quantile(out, 0.95))


def score(df: pd.DataFrame, B: int = 2000, seed: int = 7) -> dict:
    rng = np.random.default_rng(seed)
    subsets = {"all": df, "non-gear": df[df["cls"] != "gear"], "lifecycle-tagged": df[df["life"] != ""],
               "scan days only (no Nov 28-30)": df[~df["ext"]],
               "all, without origin Nov 24 (a thin scan)": df[df["origin"] != "2026-11-24"]}
    for c in sorted(df["cls"].unique()):
        subsets[f"class {c}"] = df[df["cls"] == c]
    for tg in LIFE_TAGS:
        s = df[df["life"].str.contains(tg)]
        if len(s):
            subsets[f"tag {tg}"] = s
    res = {}
    for name, s in subsets.items():
        res[name] = {}
        for hz, g in s.groupby("h"):
            if len(g) < 20:
                continue
            g = g.dropna(subset=["m_engine", "m_engine_nodrift", "m_engine_noevent", "m_engine_clamp"])
            per = {"n": int(len(g)), "n_origins": int(g["origin"].nunique()), "n_items": int(g["item"].nunique())}
            full = name in ("all", "non-gear", "lifecycle-tagged", "scan days only (no Nov 28-30)") or name.startswith("tag ")
            for k in FORECASTERS:
                m = _metrics(g, k)
                if full and g["origin"].nunique() >= 2:
                    m["mae_ci"] = _boot(g, k, None, B, rng)
                    if k != "engine":
                        m["d_vs_engine_ci"] = _boot(g, k, "engine", B, rng)
                    if k != "naive":
                        m["d_vs_naive_ci"] = _boot(g, k, "naive", B, rng)
                per[k] = m
            # per origin day: engine vs naive vs med7
            if full:
                per["by_origin"] = {d: {k: round(_metrics(gg, k)["mae"], 4) for k in ("engine", "engine_nodrift", "naive", "med7", "fam_cls")}
                                    | {"n": int(len(gg))} for d, gg in g.groupby("origin")}
            res[name][int(hz)] = per
    return res


# ------------------------------------------------------------------------------------------------ lifecycle check
def lifecycle(data: Path, B: int = 2000, seed: int = 3) -> dict:
    h = C.load_history(data)
    uni = Universe.load(REPO_ROOT / "config" / "universe.yaml")
    uni.resolve(h.meta)
    pri = F.Priors.load(REPO_ROOT / "config" / "priors.yaml").drift
    rng = np.random.default_rng(seed)
    cols = [d for d, f in zip(h.days, h.full) if f]
    x_all = np.array([(datetime.fromisoformat(d) - datetime.fromisoformat(cols[0])).days for d in cols], float)
    windows = {"Nov 8-27": (cols[0], cols[-1]), "Nov 8-17": (cols[0], "2026-11-17"), "Nov 17-27": ("2026-11-17", cols[-1])}
    tags_of = {int(i): uni.tags_for(int(i), h.meta) for i in h.mid.index}
    out = {}
    for wname, (a, b) in windows.items():
        sel = [j for j, d in enumerate(cols) if a <= d <= b]
        x = x_all[sel]
        mid = h.mid[[cols[j] for j in sel]].to_numpy(float)
        part = h.partial[[cols[j] for j in sel]].to_numpy(bool)
        slopes = {}
        for k, item in enumerate(h.mid.index):
            y = mid[k]
            ok = np.isfinite(y) & (y > 0) & ~part[k]
            if ok.sum() < (6 if wname == "Nov 8-27" else 4):
                continue
            xx, yy = x[ok], np.log(y[ok])
            xc = xx - xx.mean()
            slopes[int(item)] = float((xc * (yy - yy.mean())).sum() / (xc ** 2).sum()) * 7
        groups = {tg: [i for i in slopes if tg in tags_of[i]] for tg in LIFE_TAGS}
        groups["(no lifecycle tag, non-gear)"] = [i for i in slopes if not (tags_of[i] & set(LIFE_TAGS)) and "gear" not in tags_of[i]]
        groups["(gear)"] = [i for i in slopes if "gear" in tags_of[i]]
        res = {}
        for g, ids in groups.items():
            if not ids:
                res[g] = {"n": 0}
                continue
            v = np.array([slopes[i] for i in ids])
            bs = [np.median(rng.choice(v, size=len(v))) for _ in range(B)]
            p = pri.get(g)
            prior = (p.get("early") if isinstance(p, dict) else p) if p is not None else None
            res[g] = {"n": len(ids), "median_week": float(np.median(v)), "ci90": [float(np.quantile(bs, .05)), float(np.quantile(bs, .95))],
                      "share_down": float(np.mean(v < 0)), "prior_early": prior}
        out[wname] = res
    return out


# ------------------------------------------------------------------------------------------------------- report
def _pct(x, signed=False):
    return "n/a" if x is None or (isinstance(x, float) and not np.isfinite(x)) else (f"{x * 100:+.1f}%" if signed else f"{x * 100:.1f}%")


def render(sc: dict, info: dict, life: dict) -> str:
    L = ["# Longer horizons: drift vs simpler level forecasts", "",
         "**In-sample period, house 114 scans** (Auctionator Nov 6-27 + API daily Nov 28-30, bridged). Nothing is held "
         "out: these scans calibrated the wager model, and the priors/calendar were written while watching these weeks.", "",
         f"Origins (full scan days from the 7th scan day): {', '.join(info['origins'])}", "",
         f"Bridge for Nov 28-30 targets: {info['bridge']}", "",
         f"Market drift known each origin (per week): {info['market_drift']}", ""]
    for name, per in sc.items():
        if not per:
            continue
        L += [f"## {name}", ""]
        for hz, p in per.items():
            L += [f"### +{hz}d  (n={p['n']}, {p['n_origins']} origin days, {p['n_items']} items)", "",
                  "| forecaster | MAE log | 90% CI | d vs engine (90% CI) | d vs naive (90% CI) | median miss | bias (mean) | bias (median) | cover 10-90 |",
                  "|---|---|---|---|---|---|---|---|---|"]
            for k in FORECASTERS:
                m = p[k]
                ci = m.get("mae_ci")
                de = m.get("d_vs_engine_ci")
                dn = m.get("d_vs_naive_ci")
                L.append(f"| {k} | {m['mae']:.4f} | {f'{ci[0]:.4f}..{ci[1]:.4f}' if ci else ''} | "
                         f"{f'{m['mae'] - p['engine']['mae']:+.4f} ({de[0]:+.4f}..{de[1]:+.4f})' if de else ''} | "
                         f"{f'{m['mae'] - p['naive']['mae']:+.4f} ({dn[0]:+.4f}..{dn[1]:+.4f})' if dn else ''} | "
                         f"{_pct(m['med_miss'])} | {_pct(m['bias'], True)} | {_pct(m['bias_med'], True)} | {_pct(m['cov'])} |")
            if "by_origin" in p:
                L += ["", "Per origin day (MAE log): " + "; ".join(
                    f"{d} n={v['n']} eng {v['engine']:.3f} nodrift {v['engine_nodrift']:.3f} naive {v['naive']:.3f} med7 {v['med7']:.3f} fam {v['fam_cls']:.3f}"
                    for d, v in p["by_origin"].items())]
            L.append("")
    L += ["## Did Nov 6-27 look like the priors' 'early' phase?", "",
          "Per item OLS slope of log scan price, per week, full non-partial scan days; median per tag, 90% CI by "
          "bootstrap over items.", ""]
    for w, res in life.items():
        L += [f"### {w}", "", "| tag | n items | median drift/wk | 90% CI | share falling | prior (early) |", "|---|---|---|---|---|---|"]
        for g, r in res.items():
            if not r.get("n"):
                L.append(f"| {g} | 0 | | | | |")
                continue
            L.append(f"| {g} | {r['n']} | {_pct(r['median_week'], True)} | {_pct(r['ci90'][0], True)}..{_pct(r['ci90'][1], True)} | "
                     f"{_pct(r['share_down'])} | {_pct(r['prior_early'], True) if r['prior_early'] is not None else ''} |")
        L.append("")
    return "\n".join(L)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--data", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--no-ext", action="store_true", help="scan days only (no Nov 28-30 targets)")
    ap.add_argument("--boot", type=int, default=2000)
    a = ap.parse_args(argv)
    data = Path(a.data)
    df, info = replay(data, use_ext=not a.no_ext)
    sc = score(df, B=a.boot)
    life = lifecycle(data, B=a.boot)
    out = Path(a.out)
    out.with_suffix(".json").write_text(json.dumps({"info": info, "scores": sc, "lifecycle": life}, indent=1, default=str), encoding="utf-8")
    out.with_suffix(".md").write_text(render(sc, info, life), encoding="utf-8")
    print(render(sc, info, life))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
