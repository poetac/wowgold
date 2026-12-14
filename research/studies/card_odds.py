"""Are the cards' chances honest, per kind? And does "far below the Black Market cap" predict a rise?
(research/studies/2026-12-14-card-odds.md)

Reads a COPY of the data branch and prints derived numbers only (counts, rates, intervals):

    cp -r <data worktree> /tmp/ds_odds
    PYTHONPATH=src python research/studies/card_odds.py --data /tmp/ds_odds --as-of 2026-12-14T12:00:00+00:00

Parts
1. Calibration by kind: each paper trade at its date (learn/paper + learn/paper_closed) against the chance its card
   showed on the day the trade opened (learn/odds). One vote per idea and ISO week (kind_odds.votes), as the odds
   check counts. Intervals: Wilson 90% on the votes, and a 90% t-interval of the per-opening-day gap
   (happened - said; the day is the unit, research/AGENDA.md rule 7).
2. Reliability: the hourly clock's cards by shown chance.
3. The out-of-time check of kind_odds (PRE-REGISTERED, written before the run; the rule is in the write-up):
   hourly-clock cards only; the test days are the later half of the opening days with graded cards; for each test
   day D the map is fitted on the trades whose date had passed by D 10:00 UTC (the record as it stood that morning)
   and scores D's cards. PASS = on the test cards together, Brier AND log loss both lower than the shown chance,
   AND the per-day Brier lower on more than half of the test days.
4. The wild-cap thesis on the daily history of all seven houses: for the capped materials (config/universe.yaml
   caps), the forward 7- and 14-day change of the day's median lowest listing, when it sat under 30% of the cap
   (the card's condition), against the same day's median change over every other item of the house; and whether
   sitting farther below the cap goes with a larger rise. Plus the share that doubled (the card's target is 2.2x).
"""

from __future__ import annotations

import argparse
import glob
import gzip
import json
import math
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

from wowgold import kind_odds as K
from wowgold.research_stats import t_ppf

HOUSES = ("111", "113", "114", "116", "117", "120", "124")


def _jsonl(pattern: str) -> list[dict]:
    rows = []
    for f in sorted(glob.glob(pattern)):
        with open(f, encoding="utf-8") as fh:
            rows += [json.loads(x) for x in fh if x.strip()]
    return rows


def wilson(k: float, n: int, z: float = 1.645) -> tuple[float, float]:
    if n <= 0:
        return 0.0, 1.0
    p = k / n
    d = 1 + z * z / n
    mid = (p + z * z / (2 * n)) / d
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return max(0.0, mid - half), min(1.0, mid + half)


def t90(v) -> tuple[float, float] | None:
    v = [x for x in v if math.isfinite(x)]
    if len(v) < 3:
        return None
    m, s = float(np.mean(v)), float(np.std(v, ddof=1))
    h = t_ppf(0.95, len(v) - 1) * s / math.sqrt(len(v))
    return round(m - h, 3), round(m + h, 3)


def paper_frame(root: Path, as_of: pd.Timestamp) -> pd.DataFrame:
    """The paper record as paper_evaluate leaves it for the settled trades: the opening row plus its frozen result,
    and `matured` (its date before `as_of`). Trades not settled yet have no status and are left out."""
    p = pd.DataFrame(_jsonl(str(root / "learn/paper/*.jsonl")))
    c = pd.DataFrame(_jsonl(str(root / "learn/paper_closed/*.jsonl")))
    m = p.merge(c.drop(columns=["item", "kind"], errors="ignore"), on="id", how="left")
    due = pd.to_datetime(m["target_date"], utc=True, format="ISO8601", errors="coerce")
    m["matured"] = due < as_of
    return m


def part1(g: pd.DataFrame, paper: pd.DataFrame) -> None:
    print("\n## 1. Calibration by kind (cards at their date; one vote per idea and week)")
    print("| clock | kind | cards | votes | days | said | happened | 90% (votes) | hit once filled | day gap 90% |")
    print("|---|---|---|---|---|---|---|---|---|---|")
    for (clock, kind), x in g.groupby(["clock", "kind"]):
        v = K.votes(x)
        lo, hi = wilson(float(v["y"].sum()), len(v))
        f = x[x["filled"]]
        per_day = [float((d["y"] - d["p"]).mean()) for _, d in x.groupby("day")]
        print(f"| {clock} | {kind} | {len(x)} | {len(v)} | {x['day'].nunique()} | {v['p'].mean():.2f} | "
              f"{v['y'].mean():.2f} | {lo:.2f}-{hi:.2f} | {f['y'].mean() if len(f) else float('nan'):.2f} ({len(f)}) | "
              f"{t90(per_day)} |")
    # the trades not at their date yet, per kind: early hits (they don't count above)
    op = paper[~paper["matured"]]
    got = (op["status"] == "hit") | op.get("touched", pd.Series(False, index=op.index)).fillna(False).astype(bool)
    print("\nNot at their date yet (not graded):",
          {k: {"open": int(len(x)), "touched_already": int(got[x.index].sum())} for k, x in op.groupby("kind")})
    print("\nThe filled cards' record (all clocks, at their date):",
          {"filled": int(g["filled"].sum()), "touched": round(float(g[g["filled"]]["y"].mean()), 3)})


def part2(g: pd.DataFrame) -> None:
    print("\n## 2. Reliability, hourly clock (cards)")
    h = g[g["clock"] == "hourly"]
    print("| shown | cards | days | said | happened | 90% |")
    print("|---|---|---|---|---|---|")
    for lo, hi in [(0, .2), (.2, .4), (.4, .6), (.6, .8), (.8, .95), (.95, 1.01)]:
        b = h[(h["p"] >= lo) & (h["p"] < hi)]
        if len(b):
            a, c = wilson(float(b["y"].sum()), len(b))
            print(f"| {lo:.2f}-{min(hi, 1):.2f} | {len(b)} | {b['day'].nunique()} | {b['p'].mean():.2f} | {b['y'].mean():.2f} | {a:.2f}-{c:.2f} |")
    print("\nBy kind, shown >= 0.8:", {k: {"n": int(len(x)), "said": round(float(x["p"].mean()), 3),
                                          "happened": round(float(x["y"].mean()), 3)}
                                      for k, x in h[h["p"] >= 0.8].groupby("kind")})


def part3(paper: pd.DataFrame, odds: list[dict], opts: dict) -> dict:
    print("\n## 3. Out-of-time check (pre-registered)")
    allg = K.graded(paper, odds, clock="hourly")
    days = sorted(allg["day"].unique())
    test_days = days[len(days) // 2:]
    rows = []
    for d in test_days:
        as_of = pd.Timestamp(f"{d}T10:00:00+00:00")
        train = K.votes(K.graded(paper, odds, clock="hourly", as_of=as_of))
        f = K.fit(train, opts["prior_votes"], opts["min_votes"])
        t = allg[allg["day"] == d]
        q = np.array([K.chance(p, k, f, opts["cap"]) for p, k in zip(t["p"], t["kind"])])
        rows.append({"day": d, "train_votes": int(len(train)), "n": int(len(t)),
                     "raw_brier": K.brier(t["p"], t["y"]), "cal_brier": K.brier(q, t["y"]),
                     "raw_ll": K.log_loss(t["p"], t["y"]), "cal_ll": K.log_loss(q, t["y"]),
                     "said": float(t["p"].mean()), "cal": float(q.mean()), "happened": float(t["y"].mean()),
                     "_p": t["p"].to_numpy(), "_q": q, "_y": t["y"].to_numpy(), "_k": t["kind"].to_numpy()})
    print("| test day | fitted on votes | cards | said | calibrated | happened | Brier raw | Brier cal | log loss raw | log loss cal |")
    print("|---|---|---|---|---|---|---|---|---|---|")
    for r in rows:
        print(f"| {r['day']} | {r['train_votes']} | {r['n']} | {r['said']:.2f} | {r['cal']:.2f} | {r['happened']:.2f} | "
              f"{r['raw_brier']:.3f} | {r['cal_brier']:.3f} | {r['raw_ll']:.3f} | {r['cal_ll']:.3f} |")
    P = np.concatenate([r["_p"] for r in rows]) if rows else np.array([])
    Q = np.concatenate([r["_q"] for r in rows]) if rows else np.array([])
    Y = np.concatenate([r["_y"] for r in rows]) if rows else np.array([])
    kk = np.concatenate([r["_k"] for r in rows]) if rows else np.array([])
    tot = {"cards": int(len(Y)), "raw_brier": round(K.brier(P, Y), 4), "cal_brier": round(K.brier(Q, Y), 4),
           "raw_ll": round(K.log_loss(P, Y), 4), "cal_ll": round(K.log_loss(Q, Y), 4)}
    better_days = sum(r["cal_brier"] < r["raw_brier"] for r in rows)
    diffs = [r["raw_brier"] - r["cal_brier"] for r in rows]
    verdict = ("PASS" if tot["cal_brier"] < tot["raw_brier"] and tot["cal_ll"] < tot["raw_ll"]
               and better_days > len(rows) / 2 else "FAIL")
    print("\nTest cards together:", tot)
    print(f"Per day: calibrated Brier lower on {better_days} of {len(rows)} test days; "
          f"day-mean Brier gain {np.mean(diffs) if diffs else float('nan'):.4f}, 90% t-interval {t90(diffs)}")
    for k in sorted(set(kk)):
        s = kk == k
        print(f"  {k}: cards {int(s.sum())}, said {P[s].mean():.2f}, calibrated {Q[s].mean():.2f}, happened {Y[s].mean():.2f}, "
              f"Brier {K.brier(P[s], Y[s]):.3f} -> {K.brier(Q[s], Y[s]):.3f}")
    print("VERDICT:", verdict)
    return {"verdict": verdict, **tot}


def part_fit(paper: pd.DataFrame, odds: list[dict], opts: dict) -> dict:
    print("\n## The map as the pipeline fits it today (hourly clock, every trade at its date)")
    v = K.votes(K.graded(paper, odds, clock="hourly"))
    f = K.fit(v, opts["prior_votes"], opts["min_votes"])
    print("pooled:", f["pooled"])
    for k, x in f["kinds"].items():
        print(f"  {k}: {x}")
    print("| shown | swing | event | scout | wild-cap | wild-reset |")
    print("|---|---|---|---|---|---|")
    for p in (0.05, 0.2, 0.47, 0.6, 0.8, 0.9, 0.97, 0.998):
        print(f"| {p} | " + " | ".join(f"{K.chance(p, k, f, opts['cap']):.2f}" for k in
                                       ("swing", "event", "scout", "wild-cap", "wild-reset")) + " |")
    return f


def part4(root: Path, repo: Path) -> None:
    print("\n## 4. The wild-cap thesis: does far below the cap predict a rise? (seven houses, daily)")
    caps = {k.lower(): float(v) * 10_000 for k, v in (yaml.safe_load(open(repo / "config/universe.yaml", encoding="utf-8"))
                                                         .get("caps") or {}).items()}
    names = {}
    with open(root / "static/items.jsonl", encoding="utf-8") as fh:
        for line in fh:
            if line.strip():
                r = json.loads(line)
                names[int(r["id"])] = str(r.get("name") or "").lower()
    capped = {i: caps[n] for i, n in names.items() if n in caps}
    frames = []
    for h in HOUSES:
        for f in sorted(glob.glob(str(root / f"daily/{h}/*.csv*"))):
            op = gzip.open if f.endswith(".gz") else open
            with op(f, "rt", encoding="utf-8") as fh:
                d = pd.read_csv(fh, usecols=["day", "item", "min_med", "obs"])
            d["house"] = h
            frames.append(d)
    d = pd.concat(frames, ignore_index=True)
    d = d[(d["obs"] >= 12) & (d["min_med"] > 0)]
    d["day"] = pd.to_datetime(d["day"])
    d = d.sort_values(["house", "item", "day"])
    for hz in (7, 14):
        nxt = d[["house", "item", "day", "min_med"]].copy()
        nxt["day"] = nxt["day"] - pd.Timedelta(days=hz)
        d = d.merge(nxt.rename(columns={"min_med": f"f{hz}"}), on=["house", "item", "day"], how="left")
        d[f"r{hz}"] = np.log(d[f"f{hz}"] / d["min_med"])
        # the 2.2x target: did any later day within hz reach it
    d["cap"] = d["item"].map(capped)
    d["ratio"] = d["min_med"] / d["cap"]
    for hz in (7, 14):
        base = d.dropna(subset=[f"r{hz}"]).groupby(["house", "day"])[f"r{hz}"].median().rename("base")
        x = d.dropna(subset=[f"r{hz}"]).join(base, on=["house", "day"])
        x["ex"] = x[f"r{hz}"] - x["base"]
        c = x[x["cap"].notna()]
        far = c[c["ratio"] < 0.3]
        per_day = far.groupby("day")["ex"].mean()
        print(f"\nForward {hz} days: capped material-days {len(c)} (items {c['item'].nunique()}, houses {c['house'].nunique()}, "
              f"start days {c['day'].nunique()}); under 30% of the cap: {len(far)}")
        if len(far):
            print(f"  under 30% of cap: median change {np.expm1(far[f'r{hz}'].median()):+.1%}, "
                  f"vs the house's same-day median item {np.expm1(far['ex'].median()):+.1%} (excess); "
                  f"mean excess log change {far['ex'].mean():+.3f}, per-start-day 90% t {t90(per_day.tolist())}")
            print(f"  share that rose: {(far[f'r{hz}'] > 0).mean():.2f}; share up 2.2x (the card's target) at day {hz}: "
                  f"{(far[f'r{hz}'] >= math.log(2.2)).mean():.3f}; share down by a third or more: "
                  f"{(far[f'r{hz}'] <= math.log(2 / 3)).mean():.2f}")
        cc = c.dropna(subset=["ratio"])
        if len(cc) > 10:
            lr = np.log(cc["ratio"])
            # within item and house: does sitting farther below its cap than usual go with a larger rise?
            dm = cc.assign(lr=lr).groupby(["house", "item"])
            xr = (cc.assign(lr=lr)["lr"] - dm["lr"].transform("mean")).to_numpy()
            yr = (cc["ex"] - dm["ex"].transform("mean")).to_numpy()
            ok = np.isfinite(xr) & np.isfinite(yr)
            slope = float(np.sum(xr[ok] * yr[ok]) / max(np.sum(xr[ok] ** 2), 1e-12))
            slopes = []
            for _, g in cc.assign(lr=lr, xr=xr, yr=yr).groupby("day"):
                if len(g) >= 5 and np.sum(g["xr"] ** 2) > 0:
                    slopes.append(float(np.sum(g["xr"] * g["yr"]) / np.sum(g["xr"] ** 2)))
            print(f"  slope of excess change on log(price/cap), within item and house: {slope:+.3f} "
                  f"(negative = farther below the cap rises more); per-start-day 90% t {t90(slopes)}")
            # the same slope for every item WITHOUT a cap (log price within item and house): if it is as negative,
            # the capped slope is plain mean reversion of any price, not the cap
            u = x[x["cap"].isna()].copy()
            u["lp"] = np.log(u["min_med"])
            gu = u.groupby(["house", "item"])
            ux = (u["lp"] - gu["lp"].transform("mean")).to_numpy()
            uy = (u["ex"] - gu["ex"].transform("mean")).to_numpy()
            ok = np.isfinite(ux) & np.isfinite(uy)
            print(f"  the same slope over items without a cap (log price within item and house): "
                  f"{float(np.sum(ux[ok] * uy[ok]) / max(np.sum(ux[ok] ** 2), 1e-12)):+.3f} ({int(ok.sum())} item-days)")
        for lo, hi in ((0, 0.1), (0.1, 0.3), (0.3, 0.6), (0.6, 2.0)):
            b = c[(c["ratio"] >= lo) & (c["ratio"] < hi)]
            if len(b):
                print(f"    price/cap {lo:.1f}-{hi:.1f}: n {len(b)}, median excess {np.expm1(b['ex'].median()):+.1%}, "
                      f"rose {(b[f'r{hz}'] > 0).mean():.2f}")


def wildcap_paper(paper: pd.DataFrame) -> None:
    w = paper[paper["kind"] == "wild-cap"]
    t = w.get("touched", pd.Series(False, index=w.index)).fillna(False).astype(bool) | (w["status"] == "hit")
    print("\nwild-cap paper trades:", {"trades": int(len(w)), "items": int(w["item"].nunique()),
                                       "at_their_date": int(w["matured"].sum()), "touched_2.2x_so_far": int(t.sum()),
                                       "touched_items": int(w[t]["item"].nunique())})


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", required=True)
    ap.add_argument("--as-of", default="2026-12-14T12:00:00+00:00")
    ap.add_argument("--repo", default=str(Path(__file__).resolve().parents[2]))
    a = ap.parse_args()
    root, as_of = Path(a.data), pd.Timestamp(a.as_of)
    paper = paper_frame(root, as_of)
    odds = _jsonl(str(root / "learn/odds/*.jsonl"))
    opts = dict(K.DEFAULTS)
    g = K.graded(paper, odds)
    part1(g, paper)
    part2(g)
    part_fit(paper, odds, opts)
    part3(paper, odds, opts)
    wildcap_paper(paper)
    part4(root, Path(a.repo))


if __name__ == "__main__":
    main()
