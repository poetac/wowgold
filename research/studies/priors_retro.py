#!/usr/bin/env python3
"""Would the project's own price assumptions have beaten "prices stay the same"? (a retro test, Dec 14, 2026)

config/priors.yaml (the tag drift `lifecycle_drift_per_week` and the event responses of `event_types`, laid on
config/calendar.yaml) is what the forecast and the prediction cards' `priors` baseline assume about weeks to months.
This replays it on the month-scale changes Forever has already shown, with the config as it stood at each origin
(recovered from git), so the forecast is the one the project could have made then.

Design (stated before any number was computed; research/studies/2026-12-14-priors-retro.md has it in words):
  A  API origin, market days Nov 28-29 -> Dec 11-12 (13 days), the seven houses. Config of the origin's close
     (59a614d, Nov 29 22:23 UTC, the last before Nov 30 10:00 UTC): out of sample. Also the first config
     (e2a9f6c, Nov 27, before any research update), Dec 1's (98164e6; it had seen Nov 30) and today's (in-sample).
  B  Backfill origin, Auctionator scans of house 114, Nov 8-10 (Nov 8 is the one full scan) -> API Dec 11-12 (about
     five weeks). The earliest config (e2a9f6c) was written on Nov 27, after the window: partly in-sample.
  C  One week, Dec 4-5 -> Dec 11-12, the seven houses, config 87ca8e0 (Dec 6 07:28 UTC) and today's.
  Goods: every item with a price in both windows and 20+ units listed (server_lifecycle's control set): API days with
  12+ hours, two priced days per API window, one for the scan window.
  Forecasts: no change (0, band +-SPREAD); priors (predictions.priors_quantiles pointed at the historical config,
  band +-sqrt(SPREAD^2 + event sd term)); its drift part and its event part alone; on today's config the pending
  proposals R20261214-0320-15 (endgame_crafting drift) and -13 (raid_consumable late drift), and a flat +2.05% a week
  (what R20261213-1946-01 means to add).
  Truth: y = log(target / base) per good and house, absolute and against the house's own level (y minus the median
  y of the house's goods). Scores: median |error|, the share of goods (with a non-zero prior) where the prior was
  closer, mean WIS; 90% ranges by resampling items (an item keeps all its houses) within each tag.

Run (a copy of the data branch, never the branch itself; the old configs come from git, and the commits before Dec 2
live on the pre-squash branches: `git fetch origin weekly-squash` if `git show` cannot find them):
  WOWGOLD_DATA=/tmp/ds python research/studies/priors_retro.py --out /tmp/priors_retro.json
Prints the tables of the write-up; the JSON holds aggregates only (no rows).
"""
from __future__ import annotations

import argparse
import json
import math
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

HERE = Path(__file__).resolve().parent
REPO = HERE.parent.parent
sys.path.insert(0, str(REPO / "src"))
from wowgold import predictions as P  # noqa: E402
from wowgold.auctionator import as_daily, load_backfill  # noqa: E402
from wowgold.backtest import wis  # noqa: E402
from wowgold.config import Paths  # noqa: E402
from wowgold.store import Store  # noqa: E402

HOUSES = [111, 113, 114, 116, 117, 120, 124]
SPREAD = 0.5          # the hand-written card spread of research/predictions/README.md rule 10 (0.4 to 0.6)
REPS = 2000
SEED = 20261214
MIN_HOURS = 12
FILES = ("priors", "calendar", "universe", "settings")
CONFIGS = {  # name: (commit, what it had seen)
    "nov27": ("e2a9f6c", "first config, Nov 27 23:44 UTC, before any research update"),
    "origin": ("59a614d", "config at the A origin's close, Nov 29 22:23 UTC"),
    "dec1": ("98164e6", "config of Nov 30 19:26 UTC (had seen Nov 30)"),
    "dec6": ("87ca8e0", "config at the C origin's close, Dec 6 07:28 UTC"),
    "today": ("HEAD", "today's config: in-sample"),
}
DESIGNS = {
    "A": {"what": "API Nov 28-29 -> Dec 11-12, 7 houses", "base": ("2026-11-28", "2026-11-29"),
          "target": ("2026-12-11", "2026-12-12"), "houses": HOUSES, "source": "api",
          "configs": ["origin", "nov27", "dec1", "today"], "variants": True},
    "B": {"what": "scans Nov 8-10 -> API Dec 11-12, house 114", "base": ("2026-11-08", "2026-11-10"),
          "target": ("2026-12-11", "2026-12-12"), "houses": [114], "source": "backfill",
          "configs": ["nov27", "today"], "variants": True},
    "C": {"what": "API Dec 4-5 -> Dec 11-12, 7 houses", "base": ("2026-12-04", "2026-12-05"),
          "target": ("2026-12-11", "2026-12-12"), "houses": HOUSES, "source": "api",
          "configs": ["dec6", "today"], "variants": False},
}
BIAS_FIX_WEEK = 0.0205   # R20261213-1946-01's value, applied to every good as its finding intends


def _endgame(p: dict) -> None:   # R20261214-0320-15
    p["lifecycle_drift_per_week"]["endgame_crafting"] = {"early": -0.03, "late": -0.005, "switch_weeks_after_launch": 12}


def _rc_late(p: dict) -> None:   # R20261214-0320-13
    p["lifecycle_drift_per_week"]["raid_consumable"]["late"] = -0.005


VARIANTS = {"today+endgame": _endgame, "today+rc_late": _rc_late}


# ------------------------------------------------------------------ inputs
def config_dir(root: Path, name: str, commit: str, patch=None) -> Path:
    out = root / name
    out.mkdir(parents=True, exist_ok=True)
    for f in FILES:
        r = subprocess.run(["git", "-C", str(REPO), "show", f"{commit}:config/{f}.yaml"], capture_output=True,
                           text=True, encoding="utf-8")
        if r.returncode:
            sys.exit(f"git show {commit}:config/{f}.yaml failed ({r.stderr.strip()}); git fetch origin weekly-squash")
        (out / f"{f}.yaml").write_text(r.stdout, encoding="utf-8")
    if patch:
        pri = yaml.safe_load((out / "priors.yaml").read_text(encoding="utf-8"))
        patch(pri)
        (out / "priors.yaml").write_text(yaml.safe_dump(pri, sort_keys=False), encoding="utf-8")
    return out


def prices(store: Store, design: dict) -> pd.DataFrame:
    """One row per good and house: base and target window prices (min_med), the server_lifecycle control set."""
    base, target = P.span(*design["base"]), P.span(*design["target"])
    rows = []
    for h in design["houses"]:
        d = P.valid_house_days(store.load_daily(h, months=6), MIN_HOURS)
        t = P.window_price(d, target)
        if design["source"] == "backfill":
            bf = as_daily(load_backfill(store))
            b = P.window_price(bf[bf["min_med"] > 0], base, min_days=1)
        else:
            b = P.window_price(d, base)
        both = pd.concat([b.rename("base"), t.rename("target")], axis=1, join="inner").dropna()
        both = both[(both["base"] > 0) & (both["target"] > 0)]
        rows.append(both.assign(house=h).rename_axis("item").reset_index())
    out = pd.concat(rows, ignore_index=True)
    out["item"] = out["item"].astype(int)
    out["y"] = np.log(out["target"] / out["base"])
    out["ctrl"] = out.groupby("house")["y"].transform("median")
    out["yrel"] = out["y"] - out["ctrl"]
    return out


def forecast(items: list[int], design: dict, cfg: Path, meta: dict) -> pd.DataFrame:
    card = {"target": {"base_window": list(design["base"]), "target_window": list(design["target"])}}
    pq = P.priors_quantiles(card, {str(i): i for i in items}, meta, cfg, SPREAD)
    rows = []
    for name, (q10, q50, q90) in pq["priors"].items():
        g = pq["detail"]["goods"][name]
        rows.append({"item": int(name), "mu": q50, "q10": q10, "q90": q90, "drift": g["drift"], "event": g["event"],
                     "tags": tuple(g["tags"])})
    return pd.DataFrame(rows)


def prior_tags(cfg: Path) -> set[str]:
    pri = yaml.safe_load((cfg / "priors.yaml").read_text(encoding="utf-8")) or {}
    tags = {t for t in (pri.get("lifecycle_drift_per_week") or {}) if t != "default"}
    for spec in (pri.get("event_types") or {}).values():
        tags |= set((spec or {}).get("tags") or {})
    return tags


# ------------------------------------------------------------------ scoring
def _wmedian(v: np.ndarray, order: np.ndarray, w: np.ndarray) -> np.ndarray:
    """Weighted medians of v (sorted by `order`) for each row of weights w (reps x n)."""
    cw = np.cumsum(w[:, order], axis=1)
    k = (cw >= cw[:, -1:] / 2).argmax(axis=1)
    return v[order][k]


def score(g: pd.DataFrame, truth: str, mu: str, rng: np.random.Generator) -> dict:
    """No change against a forecast column on rows g: median |error|, the share closer, mean WIS; a 90% range of
    the median |error| difference by resampling items."""
    y, m = g[truth].to_numpy(), g[mu].to_numpy()
    e0, ep = np.abs(y), np.abs(y - m)
    half0 = SPREAD
    lo, hi = g[mu.replace("mu", "q10")].to_numpy(), g[mu.replace("mu", "q90")].to_numpy()
    w0, wp = wis(-half0, 0.0, half0, y), wis(lo, m, hi, y)
    moved = np.abs(m) > 1e-9
    codes, uniq = pd.factorize(g["item"])
    n = len(uniq)
    o0, op = np.argsort(e0), np.argsort(ep)
    diffs = []
    for _ in range(REPS // 200):
        cnt = rng.multinomial(n, np.full(n, 1.0 / n), size=200)
        wt = cnt[:, codes].astype(float)
        diffs.append(_wmedian(ep, op, wt) - _wmedian(e0, o0, wt))
    d = np.concatenate(diffs)
    out = {"items": int(n), "rows": int(len(g)), "moved_rows": int(moved.sum()),
           "y_med": float(np.median(y)), "mu_med": float(np.median(m)),
           "mdae_nochange": float(np.median(e0)), "mdae_priors": float(np.median(ep)),
           "d_mdae": float(np.median(ep) - np.median(e0)),
           "d_mdae_90": [float(np.quantile(d, 0.05)), float(np.quantile(d, 0.95))],
           "share_closer": float((ep[moved] < e0[moved]).mean()) if moved.any() else float("nan"),
           "wis_nochange": float(w0.mean()), "wis_priors": float(wp.mean()),
           "bias_priors": float(np.median(y - m))}
    return out


def by_house(g: pd.DataFrame, truth: str, mu: str) -> dict:
    out = {}
    for h, x in g.groupby("house"):
        y, m = x[truth].to_numpy(), x[mu].to_numpy()
        out[int(h)] = float(np.median(np.abs(y - m)) - np.median(np.abs(y)))
    return out


def run_design(key: str, store: Store, meta: dict, tmp: Path, rng: np.random.Generator) -> dict:
    design = DESIGNS[key]
    px = prices(store, design)
    items = sorted(px["item"].unique())
    res = {"design": design["what"], "goods": len(items), "rows": int(len(px)),
           "control": {int(h): float(c) for h, c in px.groupby("house")["ctrl"].first().items()},
           "y_abs_med": float(px["y"].median()), "forecasts": {}}
    fcs = [(c, config_dir(tmp, c, CONFIGS[c][0])) for c in design["configs"]]
    if design["variants"]:
        fcs += [(v, config_dir(tmp, v, "HEAD", fn)) for v, fn in VARIANTS.items()]
    weeks = (P._mid(design["target"]) - P._mid(design["base"])).total_seconds() / (7 * 86400)
    for name, cfg in fcs:
        f = forecast(items, design, cfg, meta)
        g = px.merge(f, on="item", how="left")
        g["mu_d"], g["mu_e"] = g["drift"], g["event"]
        half = (g["q90"] - g["q10"]) / 2
        for part in ("d", "e"):
            g[f"q10_{part}"], g[f"q90_{part}"] = g[f"mu_{part}"] - half, g[f"mu_{part}"] + half
        g["mu_b"] = g["mu"] + BIAS_FIX_WEEK * weeks
        g["q10_b"], g["q90_b"] = g["q10"] + BIAS_FIX_WEEK * weeks, g["q90"] + BIAS_FIX_WEEK * weeks
        tags = prior_tags(cfg)
        fr = {"config": CONFIGS.get(name, ("HEAD", name))[0], "by_tag": {}, "overall": {}, "houses": {}}
        for truth in ("yrel", "y"):
            fr["overall"][truth] = {m: score(g, truth, m, rng) for m in ("mu", "mu_d", "mu_e", "mu_b")}
            fr["houses"][truth] = by_house(g, truth, "mu")
            touched = g[g["mu"].abs() > 1e-9]
            fr["overall"][truth]["touched"] = score(touched, truth, "mu", rng) if len(touched) else {}
            bt = {}
            for t in sorted(tags):
                sub = g[g["tags"].map(lambda x, t=t: t in x)]
                # a tag's row is read only where the prior moves most of its goods (a good's whole prior counts
                # under each of its tags, so a tag that carries no prior of its own would only echo the others)
                if sub["item"].nunique() >= 5 and (sub["mu"].abs() > 1e-9).mean() >= 0.5:
                    bt[t] = {"mu": score(sub, truth, "mu", rng), "mu_d": score(sub, truth, "mu_d", rng),
                             "mu_e": score(sub, truth, "mu_e", rng)}
            fr["by_tag"][truth] = bt
        res["forecasts"][name] = fr
    return res


def bridge(store: Store, meta: dict) -> dict:
    """Design B's checks on house 114: the scan-to-API source step (scan Nov 27 against API Nov 28-29), and the five
    weeks cut at Nov 27 (scans Nov 8-10 -> scans Nov 25 and 27; API Nov 28-29 -> Dec 11-12), per tag of today's
    universe against the house level."""
    from wowgold.universe import Universe
    bf = as_daily(load_backfill(store))
    bf = bf[bf["min_med"] > 0]
    d = P.valid_house_days(store.load_daily(114, months=6), MIN_HOURS)
    w = {"s8": P.window_price(bf, P.span("2026-11-08", "2026-11-10"), min_days=1),
         "s27": P.window_price(bf, ["2026-11-25", "2026-11-27"], min_days=1),
         "s27only": P.window_price(bf, ["2026-11-27"], min_days=1),
         "a28": P.window_price(d, ["2026-11-28", "2026-11-29"]), "a11": P.window_price(d, ["2026-12-11", "2026-12-12"])}

    def change(a: str, b: str) -> pd.Series:
        x = pd.concat([w[a].rename("a"), w[b].rename("b")], axis=1, join="inner").dropna()
        return np.log(x["b"] / x["a"])
    uni = Universe.load(REPO / "config" / "universe.yaml")
    uni.resolve(meta)
    out = {"source_step": float(change("s27only", "a28").median())}
    segs = {"nov8_nov27": change("s8", "s27"), "nov28_dec12": change("a28", "a11"), "nov8_dec12": change("s8", "a11")}
    out["level"] = {k: float(v.median()) for k, v in segs.items()}
    out["tags"] = {}
    for tag in ("endgame_crafting", "raid_consumable", "farm_herb", "scarce_material", "early_premium", "lowlevel_mat",
                "profession_leveling", "enchanting_mat"):
        row = {}
        for k, v in segs.items():
            r = (v - v.median())[[tag in uni.tags_for(int(i), meta) for i in v.index]]
            row[k] = [int(len(r)), float(r.median()) if len(r) else float("nan")]
        out["tags"][tag] = row
    return out


# ------------------------------------------------------------------ report
def pct(x: float) -> str:
    return f"{math.expm1(x) * 100:+.1f}%"


def pp(x: float) -> str:
    return f"{x * 100:+.1f}"


def report(results: dict) -> None:
    b = results.get("bridge")
    if b:
        print(f"## B checks on 114: source step scan Nov 27 -> API Nov 28-29 {pct(b['source_step'])}; house level "
              + ", ".join(f"{k} {pct(v)}" for k, v in b["level"].items()))
        print("| tag (today's) | " + " | ".join(b["level"]) + " |\n|---|---|---|---|")
        for t, row in b["tags"].items():
            print(f"| {t} | " + " | ".join(f"{pct(m)} (n {n})" for n, m in row.values()) + " |")
    for key, r in results.items():
        if key == "bridge":
            continue
        print(f"\n## {key}: {r['design']}  ({r['goods']} goods, {r['rows']} good-house rows, median change "
              f"{pct(r['y_abs_med'])}; house levels {', '.join(f'{h} {pct(c)}' for h, c in r['control'].items())})")
        for name, fr in r["forecasts"].items():
            for truth in ("yrel", "y"):
                o = fr["overall"][truth]
                lab = "against the house level" if truth == "yrel" else "absolute"
                print(f"\n### {key} / {name} ({fr['config']}) / {lab}")
                print("| forecast | MdAE no change | MdAE prior | diff (log pts) | 90% range | closer | WIS 0 | WIS p |"
                      " median y | median prior |")
                print("|---|---|---|---|---|---|---|---|---|---|")
                for m, lbl in (("mu", "priors"), ("mu_d", "drift only"), ("mu_e", "events only"), ("mu_b", "+2.05%/wk"),
                               ("touched", "priors, goods it moves")):
                    s = o.get(m) or {}
                    if not s:
                        continue
                    print(f"| {lbl} | {s['mdae_nochange']:.3f} | {s['mdae_priors']:.3f} | {pp(s['d_mdae'])} | "
                          f"{pp(s['d_mdae_90'][0])} to {pp(s['d_mdae_90'][1])} | {s['share_closer']:.0%} | "
                          f"{s['wis_nochange']:.3f} | {s['wis_priors']:.3f} | {s['y_med']:+.3f} | {s['mu_med']:+.3f} |")
                hs = fr["houses"][truth]
                print(f"houses where priors closer: {sum(v < 0 for v in hs.values())}/{len(hs)}  "
                      + " ".join(f"{h}:{pp(v)}" for h, v in hs.items()))
                print("| tag | items | median y | median prior | drift | event | diff (log pts) | 90% range | closer |"
                      " drift-only diff | event-only diff |")
                print("|---|---|---|---|---|---|---|---|---|---|---|")
                for t, s in sorted(fr["by_tag"][truth].items(), key=lambda kv: kv[1]["mu"]["d_mdae"]):
                    a = s["mu"]
                    print(f"| {t} | {a['items']} | {a['y_med']:+.3f} | {a['mu_med']:+.3f} | {s['mu_d']['mu_med']:+.3f} | "
                          f"{s['mu_e']['mu_med']:+.3f} | {pp(a['d_mdae'])} | {pp(a['d_mdae_90'][0])} to "
                          f"{pp(a['d_mdae_90'][1])} | {a['share_closer']:.0%} | {pp(s['mu_d']['d_mdae'])} | "
                          f"{pp(s['mu_e']['d_mdae'])} |")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--out", type=Path, help="write the aggregates as JSON here")
    ap.add_argument("--designs", default="A,B,C")
    a = ap.parse_args(argv)
    p = Paths()
    store = Store(p.data, p.cache)
    meta = store.load_items_meta()
    rng = np.random.default_rng(SEED)
    results = {}
    with tempfile.TemporaryDirectory(prefix="priors_retro_") as tmp:
        for key in a.designs.split(","):
            results[key] = run_design(key, store, meta, Path(tmp) / key, rng)
    if "B" in results:
        results["bridge"] = bridge(store, meta)
    report(results)
    if a.out:
        a.out.write_text(json.dumps(results, indent=1), encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
