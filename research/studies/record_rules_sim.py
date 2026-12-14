#!/usr/bin/env python3
"""Which rules should the prediction record use? A simulation study (Dec 14, 2026; research/studies/
2026-12-14-record-rules.md; REDTEAM-2026-12-14b.md S2, S3, S8). Synthetic market only: no data branch is read.

The market has the properties of ours: cards are frozen in rounds (one house, one freeze day, 1 to 6 cards of 1 to 4
goods each), the goods of a round share the house's weather (their outcomes correlate +0.3), some rounds' bases are
read on a moving day (the price had already moved by `s` when the card was frozen: what the forecaster saw), and every
card gives one q10/q50/q90 for all its goods, as the real cards do. Outcome of good g: y = s + a + e, with total
unseen variance sigma^2 (sigma from 0.30 to 0.55 per card, the round-5 bands' range); `a` is the part a skilled
forecaster knows (share r2 of the variance), e the rest.

Forecasters: no skill (his median is what he saw), no skill with opinions of his own, lucky (every base straddles a
move and he centres on it), skilled at r2 = 0.05 / 0.10 / 0.20, skilled with every base on a moving day,
overconfident (half the honest band), and no skill with a baseline spread written too wide.

Rule sets (the record's word, over the scored cards):
  a  today's (grader v1): vote = score against no_change, 0 for a BEAT that standing still also earns; clusters =
     overlapping target windows on a house; SKILL SHOWN = 95% cluster t-interval below 0 and card-weighted pooled WIS
     below no_change_spread; NO SKILL = interval above -0.05.
  b  a, with the symmetric vote: every card scored against no_change re-centred at the standstill level.
  c  b, with one cluster per (house, freeze day).
  d  c's clusters, one headline: log(sum over clusters of WIS / the same for no_change_spread re-centred at the
     standstill level), 95% percentile bootstrap over clusters; exclusive bands: SKILL SHOWN when the interval is
     below 0, NO SKILL when it is above -0.05 and reaches 0, NOT YET otherwise.
  e  c's vote and clusters, with S8 fixed: SKILL SHOWN = t-interval below 0 and the cluster-weighted pooled WIS below
     no_change_spread re-centred at the standstill level; the same exclusive bands as d.

Each forecaster's records are read when the rule's own cluster count reaches 16, 30 and 50 (the count a rule gates
on), with the number of rounds (independent house-days) behind it.

Part 2 (`--frozen`): on the 15 frozen cards, the per-card grade of the committed grader at `--old-rev` against the
current one under RECORD_RULES v1 and v2, on simulated outcomes; and the record's clusters on them under each.

Run: PYTHONPATH=src python research/studies/record_rules_sim.py [--records 2000] [--frozen]
"""
from __future__ import annotations

import argparse
import importlib.util
import math
import subprocess
import sys
import tempfile
import warnings
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
REPO = HERE.parent.parent
sys.path.insert(0, str(REPO / "src"))

from wowgold.research_stats import t_ppf  # noqa: E402

Z90 = 1.2815515655446004
MARGIN, LEVEL = 0.05, 0.95
KS = (16, 30, 50)
ROUNDS, CMAX, GMAX, SLOTS = 50, 6, 4, 4
CARDS_P = {1: 0.25, 2: 0.25, 3: 0.2, 4: 0.15, 6: 0.15}
GOODS_P = {1: 0.4, 2: 0.2, 3: 0.2, 4: 0.2}
RHO = 0.3

FORECASTERS = [
    # name, r2 (known share), opinion sd, band scale, spread scale, p_move, sd_move
    ("no skill (centres on what he saw)", 0.0, 0.0, 1.0, 1.0, 0.4, 0.2),
    ("no skill, opinions of his own (sd 0.1)", 0.0, 0.1, 1.0, 1.0, 0.4, 0.2),
    ("lucky: every base on a moving day", 0.0, 0.0, 1.0, 1.0, 1.0, 0.25),
    ("overconfident, no skill (band x0.5)", 0.0, 0.0, 0.5, 1.0, 0.4, 0.2),
    ("no skill, baseline spread too wide (x1.5)", 0.0, 0.0, 1.0, 1.5, 0.4, 0.2),
    ("skill r2 0.05", 0.05, 0.0, 1.0, 1.0, 0.4, 0.2),
    ("skill r2 0.10", 0.10, 0.0, 1.0, 1.0, 0.4, 0.2),
    ("skill r2 0.20", 0.20, 0.0, 1.0, 1.0, 0.4, 0.2),
    ("skill r2 0.35", 0.35, 0.0, 1.0, 1.0, 0.4, 0.2),
    ("skill r2 0.50", 0.50, 0.0, 1.0, 1.0, 0.4, 0.2),
    ("skill r2 0.10, every base on a moving day", 0.10, 0.0, 1.0, 1.0, 1.0, 0.25),
    ("skill r2 0.35, every base on a moving day", 0.35, 0.0, 1.0, 1.0, 1.0, 0.25),
    ("skill r2 0.10, overconfident (band x0.5)", 0.10, 0.0, 0.5, 1.0, 0.4, 0.2),
]
RULES = ("a", "b", "c", "d", "e")


def wis(q10, q50, q90, y):
    """backtest.wis, vectorised: (1/3)|y - q50| + (1/15)[(q90 - q10) + 10(q10 - y)+ + 10(y - q90)+]."""
    return (np.abs(y - q50) / 3 + ((q90 - q10) + 10 * np.maximum(q10 - y, 0) + 10 * np.maximum(y - q90, 0)) / 15)


def draw(rng, probs, shape):
    k = np.array(list(probs))
    return rng.choice(k, size=shape, p=np.array(list(probs.values())))


def simulate(rng, R, fc) -> dict:
    """R records of ROUNDS rounds; per card: the two votes, the standstill verdict, the card-mean WIS and baselines."""
    _, r2, tau, bscale, sscale, p_move, sd_move = fc
    shp = (R, ROUNDS, CMAX)
    ncards = draw(rng, CARDS_P, (R, ROUNDS))
    cm = np.arange(CMAX)[None, None, :] < ncards[..., None]
    ngoods = draw(rng, GOODS_P, shp)
    gm = (np.arange(GMAX)[None, None, None, :] < ngoods[..., None]) & cm[..., None]
    slot = rng.integers(0, SLOTS, shp)
    sigma = rng.uniform(0.30, 0.55, shp)
    moving = rng.random((R, ROUNDS)) < p_move
    s = sd_move * (math.sqrt(RHO) * rng.standard_normal((R, ROUNDS, 1, 1))
                   + math.sqrt(1 - RHO) * rng.standard_normal(shp + (GMAX,))) * moving[..., None, None]
    a = rng.standard_normal(shp) * sigma * math.sqrt(r2)
    e = (sigma * math.sqrt(1 - r2))[..., None] * (math.sqrt(RHO) * rng.standard_normal((R, ROUNDS, 1, 1))
                                                  + math.sqrt(1 - RHO) * rng.standard_normal(shp + (GMAX,)))
    y = s + a[..., None] + e
    s = np.where(gm, s, np.nan)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", RuntimeWarning)
        seen = np.nanmean(s, axis=-1)
    c = np.nan_to_num(seen) + a + tau * rng.standard_normal(shp)
    half = Z90 * sigma * math.sqrt(1 - r2) * bscale
    q10, q50, q90 = [(c + d)[..., None] for d in (-half, 0 * half, half)]
    spread = (Z90 * sigma * sscale)[..., None]
    w = wis(q10, q50, q90, y)
    w0 = wis(q10 - q50, 0.0, q90 - q50, y)                        # no_change: the card's band at no change
    ws = wis(q10 - q50 + s, s, q90 - q50 + s, y)                  # no_change re-centred at the standstill level
    sp0 = wis(-spread, 0.0, spread, y)                            # no_change_spread
    sps = wis(s - spread, s, s + spread, y)                       # no_change_spread re-centred at the standstill
    st = np.log(wis(q10, q50, q90, s) / wis(q10 - q50, 0.0, q90 - q50, s))   # the card graded at standstill
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", RuntimeWarning)
        med = lambda x: np.nanmedian(np.where(gm, x, np.nan), axis=-1)   # noqa: E731
        mean = lambda x: np.nanmean(np.where(gm, x, np.nan), axis=-1)    # noqa: E731
        score, st_score = med(np.log(w / w0)), med(st)
        v1 = np.where((score < -MARGIN) & (st_score < -MARGIN), 0.0, score)
        v2 = med(np.log(w / ws))
        out = {"cm": cm, "slot": slot, "v1": v1, "v2": v2, "m": mean(w), "sp0": mean(sp0), "sps": mean(sps),
               "free": (score < -MARGIN) & (st_score < -MARGIN)}
    return out


def tci(v, k):
    """95% t-interval over the last axis (k values each)."""
    mu = v.mean(-1)
    half = t_ppf(0.5 + LEVEL / 2, k - 1) * v.std(-1, ddof=1) / math.sqrt(k)
    return mu - half, mu + half


def words_v1(lo, hi, pooled):
    return np.where((hi < 0) & (pooled < 0), "S", np.where(lo > -MARGIN, "N", "-"))


def words_x(lo, hi, guard):
    return np.where((hi < 0) & guard, "S", np.where((lo > -MARGIN) & (hi >= 0), "N", "-"))


def first_k(valid, k):
    """Mask of the first k True entries per row (rows have at least k)."""
    return valid & (np.cumsum(valid, axis=1) <= k)


def read(sim, rng, boot=400) -> dict:
    """Per rule and K: P(SKILL SHOWN), P(NO SKILL), the mean cluster vote and the rounds behind K clusters."""
    cm, R = sim["cm"], sim["cm"].shape[0]
    n = cm.sum(-1)                                                        # cards per round
    res: dict = {}
    # a, b: clusters = (round, slot); c, d, e: clusters = round
    one = np.eye(SLOTS)[sim["slot"]] * cm[..., None]                      # (R, ROUNDS, CMAX, SLOTS)
    ns = one.sum(2)                                                       # cards per (round, slot)
    valid_ab = (ns > 0).reshape(R, -1)
    rounds_of = np.repeat(np.arange(ROUNDS), SLOTS)[None, :].repeat(R, 0)
    for rule in RULES:
        vote = sim["v1"] if rule == "a" else sim["v2"]
        for k in KS:
            if rule in ("a", "b"):
                sel = first_k(valid_ab, k)
                vs = (np.nan_to_num(vote)[..., None] * one).sum(2).reshape(R, -1) / np.maximum(ns.reshape(R, -1), 1)
                vals = vs[sel].reshape(R, k)
                lo, hi = tci(vals, k)
                num = (np.nan_to_num(sim["m"])[..., None] * one).sum(2).reshape(R, -1)
                den = (np.nan_to_num(sim["sp0"])[..., None] * one).sum(2).reshape(R, -1)
                pooled = np.log((num * sel).sum(1) / (den * sel).sum(1))
                word = words_v1(lo, hi, pooled)
                rounds = (np.where(sel, rounds_of, -1).max(1) + 1).mean()
            else:
                vals = (np.nan_to_num(vote) * cm).sum(-1)[:, :k] / n[:, :k]
                A = ((np.nan_to_num(sim["m"]) * cm).sum(-1) / n)[:, :k]
                B = ((np.nan_to_num(sim["sps"]) * cm).sum(-1) / n)[:, :k]
                rounds = float(k)
                if rule == "c":
                    lo, hi = tci(vals, k)
                    pooled = np.log(((np.nan_to_num(sim["m"]) * cm)[:, :k].sum((1, 2)))
                                    / ((np.nan_to_num(sim["sp0"]) * cm)[:, :k].sum((1, 2))))
                    word = words_v1(lo, hi, pooled)
                elif rule == "e":
                    lo, hi = tci(vals, k)
                    word = words_x(lo, hi, np.log(A.sum(1) / B.sum(1)) < 0)
                else:                                                     # d: the bootstrap of the pooled ratio
                    lo, hi = np.empty(R), np.empty(R)
                    for j in range(0, R, 100):                            # in chunks: (100, boot, k) indices
                        a_, b_ = A[j:j + 100], B[j:j + 100]
                        idx = rng.integers(0, k, (len(a_), boot, k))
                        h = np.log(np.take_along_axis(a_[:, None, :], idx, 2).sum(-1)
                                   / np.take_along_axis(b_[:, None, :], idx, 2).sum(-1))
                        lo[j:j + 100], hi[j:j + 100] = np.quantile(h, [0.025, 0.975], axis=1)
                    word = words_x(lo, hi, np.ones(R, bool))
                    vals = np.log(A / B)                                  # for the mean column only
            if rule == "d":
                truth = float(np.log(A.sum() / B.sum()))
            else:
                truth = float(vals.mean())
            res[(rule, k)] = {"skill": float((word == "S").mean()), "noskill": float((word == "N").mean()),
                              "mean": float(vals.mean()), "rounds": float(rounds),
                              "miss": float(((lo > truth) | (hi < truth)).mean())}
    res["free_beats"] = float(sim["free"][cm].mean())
    res["mean_v1"], res["mean_v2"] = float(np.nanmean(sim["v1"][cm])), float(np.nanmean(sim["v2"][cm]))
    return res


def study(records: int, seed: int) -> None:
    rng = np.random.default_rng(seed)
    print(f"# {records} records per forecaster, {ROUNDS} rounds each; seed {seed}\n")
    rows = []
    for fc in FORECASTERS:
        sim = simulate(rng, records, fc)
        rows.append((fc[0], read(sim, rng)))
    print("## Card votes: mean per card (a: today's vote; b-e: symmetric), share of BEATs standing still also earns\n")
    print("| forecaster | free BEATs | mean vote, today's | mean vote, symmetric |")
    print("|---|---|---|---|")
    for name, r in rows:
        print(f"| {name} | {r['free_beats']:.0%} | {r['mean_v1']:+.3f} | {r['mean_v2']:+.3f} |")
    for what, key in (("SKILL SHOWN", "skill"), ("NO SKILL", "noskill")):
        print(f"\n## Share of records that read {what}, by the rule's own cluster count (16 / 30 / 50)\n")
        print("| forecaster | " + " | ".join(RULES) + " |")
        print("|---|" + "---|" * len(RULES))
        for name, r in rows:
            cells = [" / ".join(f"{r[(u, k)][key]:.0%}" for k in KS) for u in RULES]
            print(f"| {name} | " + " | ".join(cells) + " |")
    print("\n## Share of records whose 95% interval misses the true value (should be 5%), 16 / 30 / 50 clusters\n")
    print("The true value: the mean cluster vote (a, b, c, e) or the pooled ratio (d) over every record.\n")
    print("| forecaster | " + " | ".join(RULES) + " |")
    print("|---|" + "---|" * len(RULES))
    for name, r in rows:
        cells = [" / ".join(f"{r[(u, k)]['miss']:.0%}" for k in KS) for u in RULES]
        print(f"| {name} | " + " | ".join(cells) + " |")
    print("\n## Rounds (independent house-days) behind 16 / 30 / 50 clusters\n")
    print("| rule | rounds |")
    print("|---|---|")
    r = rows[0][1]
    for u in RULES:
        print(f"| {u} | " + " / ".join(f"{r[(u, k)]['rounds']:.1f}" for k in KS) + " |")


# ------------------------------------------------------------------ part 2: the 15 frozen cards
def _old_module(rev: str):
    src = subprocess.run(["git", "-C", str(REPO), "show", f"{rev}:src/wowgold/predictions.py"], check=True,
                         capture_output=True).stdout.decode("utf-8")
    tmp = Path(tempfile.mkdtemp()) / "predictions_old.py"
    tmp.write_text(src, encoding="utf-8")
    spec = importlib.util.spec_from_file_location("wowgold._predictions_old", tmp)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def frozen(rev: str, draws: int, seed: int) -> None:
    from wowgold import predictions as pr
    old = _old_module(rev)
    rng = np.random.default_rng(seed)
    cards = [pr.load_card(p) for p in sorted((REPO / "research" / "predictions").glob("P2026-12-*.yaml"))]
    print(f"\n# The 15 frozen cards: grade at {rev[:8]} against the current grader, {draws} outcomes each\n")
    worst, n = 0.0, 0
    for c in cards:
        goods = [str(g) for g in c["target"]["goods"]]
        for _ in range(draws):
            ys = {g: float(rng.normal(c["forecast"]["q50"], 0.8)) for g in goods if rng.random() > 0.15}
            want = old.grade(c, ys)
            for rules in ("v1", "v2"):
                pr.RECORD_RULES = rules
                got = pr.grade(c, ys)
                if got != want:
                    raise SystemExit(f"{c['id']}: grade differs under {rules}: {got} != {want}")
                if "scores" in got:
                    worst = max(worst, max(abs(got["scores"][b] - want["scores"][b]) for b in got["scores"]))
            n += 1
    pr.RECORD_RULES = "v1"
    print(f"{len(cards)} cards, {n} outcome sets, every grade identical under v1 and v2 (largest score difference "
          f"{worst:g})")
    # the record over the 15, scored on one simulated future, under each rule set
    rows = []
    for c in cards:
        goods = [str(g) for g in c["target"]["goods"]]
        ys = {g: float(rng.normal(c["forecast"]["q50"], 0.5)) for g in goods}
        still = {g: float(rng.normal(0, 0.15)) for g in goods}
        rows.append(pr.score_record(c, ys, still))
    for rules in ("v1", "v2"):
        r = pr.record(rows, rules=rules)
        print(f"record {rules}: {r['clusters']['k']} cluster(s), mean vote {r['clusters']['mean']:+.3f}, "
              f"word {r['word']}")
    print(f"record v1 at {rev[:8]} on the same rows: {old.record(rows)['clusters']['k']} cluster(s), "
          f"word {old.record(rows)['word']}; current v1 equals it: "
          f"{old.record(rows) == {k: v for k, v in pr.record(rows, rules='v1').items() if k != 'rules'}}")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--records", type=int, default=2000)
    ap.add_argument("--seed", type=int, default=20261214)
    ap.add_argument("--frozen", action="store_true", help="also check the 15 frozen cards (needs git)")
    ap.add_argument("--old-rev", default="80878d1", help="the committed grader to compare with")
    ap.add_argument("--draws", type=int, default=2000)
    a = ap.parse_args()
    study(a.records, a.seed)
    if a.frozen:
        frozen(a.old_rev, a.draws, a.seed)


if __name__ == "__main__":
    main()
