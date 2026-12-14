#!/usr/bin/env python3
"""How soon can the prediction record honestly say something? A simulation of designs (Dec 15, 2026;
research/studies/2026-12-15-record-grid.md; the Dec 15 red team's R19 and P6).

Synthetic markets only: no data branch is read. The 15 frozen cards enter with their real windows, goods and score
dates (read from research/predictions/P2026-12-*.yaml, read only); everything after them is simulated.

The market. Daily log prices of 40 goods (8 categories of 5) on the 7 Normal houses, Dec 2026 to 2032. A good's
daily move mixes five shocks: one for every house and good (the game: patches, the calendar), one per house (its
price level), one per category on every house, one per good on every house, and its own. Scenario "base": shares
0.10 / 0.20 / 0.10 / 0.10 / 0.50, so the same good on two houses correlates 0.3 (as measured) and two goods on one
house 0.3 (REDTEAM-2026-12-14b S3). The volatility of every good moves together (log volatility AR(1), 0.98 a day,
sd 0.4). Scenario "harsh": shares 0.25 / 0.10 / 0.15 / 0.05 / 0.45, volatility sd 0.6, the game-wide shock
trending (AR(1) 0.3 a day), and a category-wide jump (sd 0.15, every house) about every 60 days.

The forecaster. For each card he knows a share r2 of the outcome's variance (his median is r2*y plus his error), his
band is honest for what he does not know (+-1.2816 sd), and his errors are half shared by every card frozen the
same day (one man, one day, one view: the stress the clusters must survive). The no-skill forecaster also has
opinions of his own (sd 0.3 of the outcome's, half shared within the day). A card votes the median over its goods
of log(WIS_card / WIS of no_change with the card's band), as v2 and v3 do; nothing was seen before the freeze in
this study (the vote's symmetry is the record-rules study's subject), so v1's vote is the same.

Designs. Hand cards (the monthly coach: one freeze day a month from Jan 4, 2027, 2 cards of 1 to 4 goods on 114,
horizons drawn from the 15 frozen cards'):
  T   target windows as they fall (7 days ending at freeze + horizon); clusters v1 / v2 as coded
      (`predictions.cluster_groups`, checked on every schedule) and v3's span rule.
  A   the same cards, target weeks on a fixed grid of Monday-Sunday weeks, no two cards in one week.
  B   A's cards on all 7 houses as separate cards: clusters v2 as coded (a house-week is a cluster), or one cluster
      per round (every house's copy together: the design effect taken whole).
The card factory (pre-registered, one good per card, on 114; a week with 14 calls of 32 goods on average; a period
is missed (not frozen in time) with probability 0.15, a card void with 0.05; its band follows the volatility of the
28 days before the base, as factory.yaml's `band_days`; `--detail` compares a fixed band):
  FW  weekly: base Monday, target Saturday-Sunday, frozen Tuesday. FF fortnightly: base Monday, target the next
      week. FM monthly: base the 1st, target the 22nd to 28th. Clusters v3 (cards whose spans, base start to target
      end, share a day): one per period. FW7 / FW7-hw: FW on all 7 houses, one cluster per week, or one per
      house-week (the replicate design that counts houses as independent).
  D   the mix: the factory's record (v3, its own track) beside the hand cards' (v3); one record over both would
      chain every factory week to the long hand cards and say nothing.

Each record is read the first day its clusters of scored cards reach 16 (`MIN_CLUSTERS`): the record's word
(v2/v3's: SKILL SHOWN = 95% t-interval on the cluster means below 0 and the cluster-pooled WIS below no_change_spread;
NO SKILL = interval above -0.05 reaching 0), and whether the interval lies wholly below the true mean vote: the false
positive at the null's edge, nominal 2.5% (one side of a 95% interval), for any forecaster.

Run: PYTHONPATH=src python research/studies/record_grid_sim.py [--records 1000] [--seed 20261215] (about 4
minutes on the small box); --detail: the weekly factory at 16 / 26 / 52 weeks, its band fixed or following the
regime, on weeks or 4-week batches (about 4 minutes); --frozen REV: the 15 frozen cards' grades against the grader
committed at REV (about 20 seconds).
"""
from __future__ import annotations

import argparse
import math
import sys
from datetime import date, timedelta
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
REPO = HERE.parent.parent
sys.path.insert(0, str(REPO / "src"))

from wowgold import predictions as pr  # noqa: E402
from wowgold.research_stats import t_ppf  # noqa: E402

Z90 = 1.2815515655446004
DAY0 = date(2026, 11, 30)                 # day index 0 (a Monday)
START = date(2027, 1, 4)                  # the first future freeze (a Monday)
READ_UNTIL = date(2031, 1, 1)             # a record not at 16 clusters by then: "never"
NDAYS = (date(2032, 3, 1) - DAY0).days
HOUSES, GOODS, CATS = 7, 40, 8
K16 = pr.MIN_CLUSTERS
MARGIN, LEVEL = pr.MARGIN, pr.RECORD_LEVEL
F_GOODS, F_CALL_P, F_MISS, F_VOID = 32, 0.45, 0.15, 0.05
SCEN = {
    "base": dict(rho=(0.10, 0.20, 0.10, 0.10, 0.50), vol_sd=0.4, ar=0.0, jump_p=0.0),
    "harsh": dict(rho=(0.25, 0.10, 0.15, 0.05, 0.45), vol_sd=0.6, ar=0.3, jump_p=1 / 60),
}
FORECASTERS = [   # name, r2, opinion sd (share of the outcome's sd), shared share within a freeze day
    ("no skill, opinions of his own", 0.0, 0.3, 0.5),
    ("skill r2 0.05", 0.05, 0.0, 0.5),
    ("skill r2 0.10", 0.10, 0.0, 0.5),
    ("skill r2 0.20", 0.20, 0.0, 0.5),
]


def d2i(d: date) -> int:
    return (d - DAY0).days


def i2d(i: int) -> date:
    return DAY0 + timedelta(days=int(i))


# ------------------------------------------------------------------ the market
def market(rng, n: int, sc: dict) -> np.ndarray:
    """n markets: cumulative sums of daily log levels, shape (n, HOUSES, GOODS, NDAYS + 1), S[..., t + 1] = sum of
    L[0..t] (window means come from differences)."""
    rg, rh, rc, rgood, ri = sc["rho"]
    T = NDAYS
    sig = rng.uniform(0.025, 0.045, (n, 1, GOODS, 1)).astype(np.float32)
    lv = np.zeros((n, T), np.float32)
    phi, sd = 0.98, sc["vol_sd"]
    eps = rng.standard_normal((n, T)).astype(np.float32) * sd * math.sqrt(1 - phi ** 2)
    lv[:, 0] = rng.standard_normal(n) * sd
    for t in range(1, T):
        lv[:, t] = phi * lv[:, t - 1] + eps[:, t]
    vol = np.exp(lv - sd ** 2 / 2)[:, None, None, :]
    lvol = lv - sd ** 2 / 2
    F = rng.standard_normal((n, T)).astype(np.float32)
    if sc["ar"]:
        a = sc["ar"]
        for t in range(1, T):
            F[:, t] = a * F[:, t - 1] + math.sqrt(1 - a * a) * F[:, t]
    H = rng.standard_normal((n, HOUSES, 1, T)).astype(np.float32)
    C = rng.standard_normal((n, 1, CATS, T)).astype(np.float32)[:, :, np.repeat(np.arange(CATS), GOODS // CATS), :]
    G = rng.standard_normal((n, 1, GOODS, T)).astype(np.float32)
    E = rng.standard_normal((n, HOUSES, GOODS, T)).astype(np.float32)
    x = (math.sqrt(rg) * F[:, None, None, :] + math.sqrt(rh) * H + math.sqrt(rc) * C + math.sqrt(rgood) * G
         + math.sqrt(ri) * E)
    del H, C, G, E
    d = sig * vol * x
    if sc["jump_p"]:
        j = (rng.random((n, 1, CATS, T)) < sc["jump_p"]) * rng.standard_normal((n, 1, CATS, T)) * 0.15
        d = d + j.astype(np.float32)[:, :, np.repeat(np.arange(CATS), GOODS // CATS), :]
    L = np.cumsum(d, axis=-1, dtype=np.float64)
    S = np.zeros(L.shape[:-1] + (T + 1,), np.float64)
    np.cumsum(L, axis=-1, out=S[..., 1:])
    return S, sig[:, 0, :, 0], lvol


def wmean(S, h, g, a: int, b: int):
    """Window mean of the log level over days a..b (inclusive), shape (n,)."""
    return (S[:, h, g, b + 1] - S[:, h, g, a]) / (b - a + 1)


def wis(q10, q50, q90, y):
    return np.abs(y - q50) / 3 + ((q90 - q10) + 10 * np.maximum(q10 - y, 0) + 10 * np.maximum(y - q90, 0)) / 15


# ------------------------------------------------------------------ schedules
FROZEN = sorted((REPO / "research" / "predictions").glob("P2026-12-*.yaml"))


_FROZEN: list[dict] = []


def frozen_cards() -> list[dict]:
    if _FROZEN:
        return [dict(c) for c in _FROZEN]
    names: dict[str, int] = {}
    out = []
    for p in FROZEN:
        c = pr.load_card(p)
        t = c["target"]
        gs = [names.setdefault(str(g), len(names)) for g in t["goods"]]
        out.append({"id": c["id"], "houses": [0], "goods": gs,
                    "b0": d2i(t["base_window"][0]), "b1": d2i(t["base_window"][1]),
                    "t0": d2i(t["target_window"][0]), "t1": d2i(t["target_window"][1]),
                    "ext": int(t.get("extend_days", 0) or 0),
                    "fd": d2i(date.fromisoformat(pr.freeze_day({"frozen_at": c["frozen"]["at"]}))),
                    "scored": d2i(date.fromisoformat(pr._day(c["score_on"]))),
                    "horizon": int(c["horizon_days"])})
    _FROZEN.extend(out)
    return [dict(c) for c in out]


def horizons() -> list[int]:
    return [c["horizon"] for c in frozen_cards()]


def hand_schedule(rng, grid: bool) -> list[dict]:
    """The 15 frozen cards, then 2 cards a month on 114 from START (one freeze day), horizons drawn from the 15's;
    `grid`: target weeks on Monday-Sunday weeks, no two cards in one week (the nearest free week)."""
    cards = frozen_cards()
    hs = horizons()
    taken = {(c["t0"] - d2i(START)) // 7 for c in cards} | {(c["t1"] - d2i(START)) // 7 for c in cards}
    m = 0
    while True:
        fd = d2i(START) + int(round(30.4 * m))
        if fd > d2i(READ_UNTIL):
            break
        for _ in range(2):
            h = int(rng.choice(hs))
            ng = int(rng.choice([1, 2, 3, 4], p=[0.4, 0.2, 0.2, 0.2]))
            goods = sorted(int(x) for x in rng.choice(GOODS, ng, replace=False))
            t0 = fd + h
            if grid:
                w0 = (t0 - d2i(START)) // 7
                for k in sorted(range(-26, 27), key=lambda k: (abs(k), -k)):
                    if w0 + k not in taken and (w0 + k) * 7 + d2i(START) - fd >= h // 2 + 2:
                        w = w0 + k
                        break
                taken.add(w)
                t0 = d2i(START) + 7 * w
            cards.append({"id": f"H{len(cards)}", "houses": [0], "goods": goods, "b0": fd - 1, "b1": fd - 1,
                          "t0": t0, "t1": t0 + 6, "ext": 3, "fd": fd, "scored": t0 + 6 + 4})
        m += 1
    return cards


# ------------------------------------------------------------------ clusters
def as_score(c: dict) -> dict:
    """A card as the record reads its score file (the fields cluster_groups uses)."""
    return {"target_window": [i2d(c["t0"]).isoformat(), i2d(c["t1"]).isoformat()],
            "base_window": [i2d(c["b0"]).isoformat(), i2d(c["b1"]).isoformat()],
            "items": c["goods"], "houses": [114 + h for h in c["houses"]],
            "frozen_at": f"{i2d(c['fd']).isoformat()}T12:00:00Z",
            "span": [i2d(c["b0"]).isoformat(), i2d(c["t1"] + c["ext"]).isoformat()],
            "source": c.get("source", "hand")}


def linked(a: dict, b: dict, rule: str) -> bool:
    """cluster_groups' link, re-stated on day numbers (v1, v2 as coded; v3 the span rule; "round": one cluster per
    freeze day, every house; "hw": v2's for B's replicates)."""
    if rule == "round":
        return a["fd"] == b["fd"]
    if rule == "v3":
        return a.get("source", "hand") == b.get("source", "hand") and \
            a["b0"] <= b["t1"] + b["ext"] and b["b0"] <= a["t1"] + a["ext"]
    overlap = a["t0"] <= b["t1"] and b["t0"] <= a["t1"]
    good = bool(set(a["goods"]) & set(b["goods"]))
    house = bool(set(a["houses"]) & set(b["houses"]))
    base = (a["b0"], a["b1"]) == (b["b0"], b["b1"])
    day = rule == "v2" and a["fd"] == b["fd"]
    return overlap and (good or house) or base and good and house or day and house


def first_reading(cards: list[dict], rule: str, check: bool, weight=None) -> tuple[int | None, list[list[int]]]:
    """The first day the scored cards make K16 clusters, and the clusters then (indices into cards). `weight(group)`:
    how many clusters a group counts for (B's house-weeks: 7 for a group with a card copied to every house)."""
    order = sorted(range(len(cards)), key=lambda i: cards[i]["scored"])
    parent: dict[int, int] = {}

    def root(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i
    k = 0
    while k < len(order):
        day = cards[order[k]]["scored"]
        if day > d2i(READ_UNTIL):
            return None, []
        while k < len(order) and cards[order[k]]["scored"] == day:
            i = order[k]
            parent[i] = i
            for j in list(parent):
                if j != i and linked(cards[i], cards[j], rule):
                    ri, rj = root(i), root(j)
                    if ri != rj:
                        parent[ri] = rj
            k += 1
        groups: dict[int, list[int]] = {}
        for i in parent:
            groups.setdefault(root(i), []).append(i)
        g = list(groups.values())
        if sum(weight(x) if weight else 1 for x in g) >= K16:
            if check and rule in ("v1", "v2", "v3"):
                got = pr.cluster_groups([as_score(cards[i]) for i in sorted(parent)], rule)
                if len(got) != len(g):
                    raise SystemExit(f"cluster count differs from predictions.cluster_groups ({rule}): "
                                     f"{len(got)} != {len(g)}")
            return day, g
    return None, []


# ------------------------------------------------------------------ votes
def card_votes(S, sig, c: dict, fc, z_day, o_day, rng, houses=None):
    """Per record (shape n): the card's vote, its mean WIS and its mean no_change_spread WIS. `houses`: B's copies,
    one per house, all with the forecaster's one centre (what he knows is the mean over the card's houses); returns
    lists over those houses."""
    _, r2, tau, kappa = fc
    n = S.shape[0]
    hs = houses or c["houses"]
    yh = np.array([[wmean(S, h, g, c["t0"], c["t1"]) - wmean(S, h, g, c["b0"], c["b1"]) for g in c["goods"]]
                   for h in hs])                                        # (houses, goods, n)
    hz = (c["t0"] + c["t1"]) / 2 - (c["b0"] + c["b1"]) / 2
    sy = sig[:, c["goods"]].mean(axis=1) * math.sqrt(hz)                # (n,)
    ybar = yh.mean(axis=(0, 1))
    z = math.sqrt(kappa) * z_day + math.sqrt(1 - kappa) * rng.standard_normal(n)
    o = math.sqrt(kappa) * o_day + math.sqrt(1 - kappa) * rng.standard_normal(n)
    cen = r2 * ybar + math.sqrt(r2 * (1 - r2)) * sy * z + tau * sy * o
    hw = Z90 * sy * math.sqrt(1 - r2)
    if houses is None:
        ys = yh.mean(axis=0)
        w, w0 = wis(cen - hw, cen, cen + hw, ys), wis(-hw, 0.0, hw, ys)
        sp = wis(-Z90 * sy, 0.0, Z90 * sy, ys)
        return np.median(np.log(w / w0), axis=0), w.mean(axis=0), sp.mean(axis=0)
    out = []
    for ys in yh:
        w, w0 = wis(cen - hw, cen, cen + hw, ys), wis(-hw, 0.0, hw, ys)
        sp = wis(-Z90 * sy, 0.0, Z90 * sy, ys)
        out.append((np.median(np.log(w / w0), axis=0), w.mean(axis=0), sp.mean(axis=0)))
    return out


def word(vals: np.ndarray, num: float, den: float) -> tuple[str, float, float]:
    k = len(vals)
    mu = float(vals.mean())
    half = t_ppf(0.5 + LEVEL / 2, k - 1) * float(vals.std(ddof=1)) / math.sqrt(k)
    lo, hi = mu - half, mu + half
    w = "S" if hi < 0 and math.log(num / den) < 0 else "N" if lo > -MARGIN and hi >= 0 else "-"
    return w, lo, hi


# ------------------------------------------------------------------ the factory
def factory_periods(kind: str) -> list[dict]:
    """The factory's grid from START: base, target, freeze and score day of each period."""
    out = []
    if kind == "FM":
        y, m = START.year, START.month
        while date(y, m, 1) <= READ_UNTIL:
            b = d2i(date(y, m, 1))
            out.append({"b0": b, "b1": b, "t0": b + 21, "t1": b + 27, "fd": b + 1, "scored": b + 29, "ext": 0})
            y, m = (y + (m == 12), m % 12 + 1)
        return out
    step, t0, t1 = {"FW": (7, 5, 6), "FF": (14, 7, 13)}[kind]
    b = d2i(START)
    while b <= d2i(READ_UNTIL):
        out.append({"b0": b, "b1": b, "t0": b + t0, "t1": b + t1, "fd": b + 1, "scored": b + t1 + 2, "ext": 0})
        b += step
    return out


def factory_votes(S, sig, lvol, kind: str, houses: list[int], per_house: bool, fc, rng, adaptive: bool = False):
    """The factory's clusters per record: their mean vote V, mean WIS A and mean no_change_spread WIS B, shape
    (n, clusters), and each cluster's score day D. A period is missed with F_MISS, a card void with F_VOID; each good
    is called with F_CALL_P; one card per good and house. Clusters: the period (v3) or the period and house
    (per_house). `adaptive`: the band follows the volatility of the 28 days before the base (the regime he sees)."""
    _, r2, tau, kappa = fc
    n = S.shape[0]
    per = factory_periods(kind)
    H = np.array(houses)
    cv, ca, cb, days = [], [], [], []
    for p in per:
        Sx = S[:, H[0]:H[-1] + 1, :F_GOODS]
        y = ((Sx[..., p["t1"] + 1] - Sx[..., p["t0"]]) / (p["t1"] - p["t0"] + 1)
             - (Sx[..., p["b1"] + 1] - Sx[..., p["b0"]]) / (p["b1"] - p["b0"] + 1))          # (n, H, G)
        hz = (p["t0"] + p["t1"]) / 2 - (p["b0"] + p["b1"]) / 2
        sy = (sig[:, :F_GOODS] * math.sqrt(hz))[:, None, :]
        if adaptive:
            sy = sy * np.exp(lvol[:, p["b0"] - 28:p["b0"]].mean(axis=1))[:, None, None]
        zd, od = rng.standard_normal((n, 1, 1)), rng.standard_normal((n, 1, 1))
        z = math.sqrt(kappa) * zd + math.sqrt(1 - kappa) * rng.standard_normal(y.shape)
        o = math.sqrt(kappa) * od + math.sqrt(1 - kappa) * rng.standard_normal(y.shape)
        cen = r2 * y + math.sqrt(r2 * (1 - r2)) * sy * z + tau * sy * o
        hw = Z90 * sy * math.sqrt(1 - r2)
        w = wis(cen - hw, cen, cen + hw, y)
        v = np.log(w / wis(-hw, 0.0, hw, y))
        sp = wis(-Z90 * sy, 0.0, Z90 * sy, y)
        ok = (rng.random((n, 1, F_GOODS)) < F_CALL_P) & (rng.random((n, 1, 1)) >= F_MISS) & \
            (rng.random(y.shape) >= F_VOID)
        ok = np.broadcast_to(ok, y.shape)
        ax = 2 if per_house else (1, 2)
        cnt = ok.sum(axis=ax)
        with np.errstate(invalid="ignore", divide="ignore"):
            for lst, x in ((cv, v), (ca, w), (cb, sp)):
                m = np.where(ok, x, 0).sum(axis=ax) / cnt
                lst.append(m if per_house else m[:, None])
        days.append(p["scored"])
    V, A, B = (np.concatenate(x, axis=1) for x in (cv, ca, cb))              # (n, clusters), period-major
    D = np.repeat(np.array(days), V.shape[1] // len(per))
    return V, A, B, D


def read_at(V, A, B, D, k: int, batch: int = 1):
    """Per record: (the day its k-th cluster is scored or None, word, lo, hi, mean) over every cluster scored by then.
    `batch` > 1: the t-interval over means of `batch` consecutive clusters (batch means, k / batch of them)."""
    res = []
    for r in range(V.shape[0]):
        ok = np.isfinite(V[r])
        if ok.sum() < k:
            res.append((None, "-", np.nan, np.nan, np.nan))
            continue
        day = D[ok][k - 1]
        sel = ok & (D <= day)
        vals = V[r, sel]
        if batch > 1:
            m = len(vals) // batch
            vals = vals[:m * batch].reshape(m, batch).mean(axis=1)
        w_, lo, hi = word(vals, float(A[r, sel].sum()), float(B[r, sel].sum()))
        res.append((int(day), w_, lo, hi, float(V[r, sel].mean())))
    return res


def factory_reading(S, sig, lvol, kind: str, houses: list[int], per_house: bool, fc, rng):
    """The factory as recommended: its band follows the regime (factory.yaml's band_days)."""
    return read_at(*factory_votes(S, sig, lvol, kind, houses, per_house, fc, rng, adaptive=True), K16)


def hand_reading(S, sig, cards: list[dict], groups, day, fc, rng, expand=None):
    """Per record: (day, word, lo, hi, mean) at the first reading. `expand`: None (the cards as they are), "all"
    (every future card copied to the 7 houses, a group's copies one cluster) or "hw" (a group's copies one cluster
    per house)."""
    n = S.shape[0]
    if day is None:
        return [(None, "-", np.nan, np.nan, np.nan)] * n
    zs, per = {}, {}
    for i in sorted({i for g in groups for i in g}):
        c = cards[i]
        if c["fd"] not in zs:
            zs[c["fd"]] = (rng.standard_normal(n), rng.standard_normal(n))
        hs = [0] if expand is None or c["id"].startswith("P") else list(range(HOUSES))
        per[i] = dict(zip(hs, card_votes(S, sig, c, fc, *zs[c["fd"]], rng, houses=hs)))
    cl = []
    for g in groups:
        if expand == "hw":
            for h in range(HOUSES):
                xs = [per[i][h] for i in g if h in per[i]]
                if xs:
                    cl.append(xs)
        else:
            cl.append([x for i in g for x in per[i].values()])
    vals = np.array([np.mean([x[0] for x in xs], axis=0) for xs in cl])       # (K, n)
    num = np.array([np.mean([x[1] for x in xs], axis=0) for xs in cl]).sum(0)
    den = np.array([np.mean([x[2] for x in xs], axis=0) for xs in cl]).sum(0)
    out = []
    for r in range(n):
        w, lo, hi = word(vals[:, r], num[r], den[r])
        out.append((day, w, lo, hi, float(vals[:, r].mean())))
    return out


HAND = [("T v1", "T", "v1", None), ("T v2", "T", "v2", None), ("T v3", "T", "v3", None),
        ("A v1", "A", "v1", None), ("A v2", "A", "v2", None),
        ("B house-week", "A", "v2", "hw"), ("B one per round", "A", "round", "all")]
FACT = [("FW", "FW", [0], False), ("FF", "FF", [0], False), ("FM", "FM", [0], False),
        ("FW7", "FW", list(range(HOUSES)), False), ("FW7 house-week", "FW", list(range(HOUSES)), True)]


def _hw_weight(cards):
    return lambda g: HOUSES if any(not cards[i]["id"].startswith("P") for i in g) else 1


def run(records: int, seed: int, scen: str, chunk: int, out: dict) -> None:
    rng = np.random.default_rng(seed)
    sc = SCEN[scen]
    for c0 in range(0, records, chunk):
        n = min(chunk, records - c0)
        S, sig, lvol = market(rng, n, sc)
        sets = {"T": hand_schedule(np.random.default_rng(seed + 7 * c0 + 1), grid=False),
                "A": hand_schedule(np.random.default_rng(seed + 7 * c0 + 1), grid=True)}
        reads = {}
        for name, which, rule, expand in HAND:
            cards = sets[which]
            reads[name] = (cards, *first_reading(cards, rule, check=c0 < 5 * chunk,
                                                 weight=_hw_weight(cards) if expand == "hw" else None))
        for fc in FORECASTERS:
            for name, which, rule, expand in HAND:
                cards, day, groups = reads[name]
                out.setdefault((scen, fc[0], name), []).extend(
                    hand_reading(S, sig, cards, groups, day, fc, rng, expand))
            for name, kind, hs, ph in FACT:
                out.setdefault((scen, fc[0], name), []).extend(factory_reading(S, sig, lvol, kind, hs, ph, fc, rng))
        print(f"  {scen}: {c0 + n} of {records} records", file=sys.stderr, flush=True)


def summarise(out: dict, scen: str) -> list[str]:
    names = [h[0] for h in HAND] + [f[0] for f in FACT]
    lines = [f"\n## Scenario {scen}\n",
             "| design | first verdict (median; never by 2031) | interval wholly below the truth, no skill / r2 0.05 / "
             "r2 0.20 (nominal 2.5%) | SKILL SHOWN, no skill | SKILL SHOWN at r2 0.05 / 0.10 / 0.20 | NO SKILL, no "
             "skill |", "|---|---|---|---|---|---|"]
    for nm in names:
        rows = {fc[0]: out.get((scen, fc[0], nm)) for fc in FORECASTERS}
        r0 = rows[FORECASTERS[0][0]]
        days = [x[0] for x in r0]
        never = sum(d is None for d in days)
        got = sorted(d for d in days if d is not None)
        when = i2d(got[len(got) // 2]).isoformat() if got and never < len(days) / 2 else "never"
        when += f" ({never / len(days):.0%} never)" if never else ""

        def miss(rs):
            if not rs:
                return "n/a"
            live = [x for x in rs if x[0] is not None]
            if len(live) < 20:
                return "n/a"
            truth = float(np.mean([x[4] for x in live]))
            return f"{np.mean([x[3] < truth for x in live]):.1%}"

        def share(rs, w):
            if not rs:
                return "n/a"
            return f"{np.mean([x[1] == w for x in rs]):.0%}"
        lines.append(f"| {nm} | {when} | " + " / ".join(miss(rows[f[0]]) for f in (FORECASTERS[0], FORECASTERS[1],
                                                                                     FORECASTERS[3]))
                     + f" | {share(r0, 'S')} | "
                     + " / ".join(share(rows[f[0]], "S") for f in FORECASTERS[1:]) + f" | {share(r0, 'N')} |")
    return lines


DETAIL = [("FW", "FW", [0]), ("FW7", "FW", list(range(HOUSES)))]
DETAIL_K = (16, 26, 52)


def detail(records: int, seed: int, scen: str, chunk: int) -> list[str]:
    """The weekly factory read at 16 / 26 / 52 weeks, its band fixed or following the regime, the interval on the
    weeks or on 4-week batch means: where does the false positive sit at its nominal 2.5%?"""
    rng = np.random.default_rng(seed + 99)
    sc = SCEN[scen]
    out: dict = {}
    for c0 in range(0, records, chunk):
        n = min(chunk, records - c0)
        S, sig, lvol = market(rng, n, sc)
        for fc in FORECASTERS:
            for name, kind, hs in DETAIL:
                for adaptive in (False, True):
                    vv = factory_votes(S, sig, lvol, kind, hs, False, fc, rng, adaptive)
                    for k in DETAIL_K:
                        for batch in (1, 4):
                            out.setdefault((fc[0], name, adaptive, k, batch), []).extend(read_at(*vv, k, batch))
        print(f"  detail {scen}: {c0 + n} of {records} records", file=sys.stderr, flush=True)
    lines = [f"\n## The weekly factory in detail, scenario {scen}\n",
             "| design | band | interval on | read at | first verdict (median) | wholly below the truth, no skill / "
             "r2 0.05 / r2 0.20 (nominal 2.5%) | SKILL SHOWN, no skill | SKILL SHOWN at r2 0.05 / 0.10 / 0.20 |",
             "|---|---|---|---|---|---|---|---|"]
    for name, *_ in DETAIL:
        for adaptive in (False, True):
            for batch in (1, 4):
                for k in DETAIL_K:
                    rows = {fc[0]: out[(fc[0], name, adaptive, k, batch)] for fc in FORECASTERS}
                    r0 = rows[FORECASTERS[0][0]]
                    got = sorted(x[0] for x in r0 if x[0] is not None)
                    when = i2d(got[len(got) // 2]).isoformat() if got else "never"

                    def miss(rs):
                        live = [x for x in rs if x[0] is not None]
                        truth = float(np.mean([x[4] for x in live]))
                        return f"{np.mean([x[3] < truth for x in live]):.1%}"
                    lines.append(f"| {name} | {'follows the regime' if adaptive else 'fixed'} | "
                                 f"{'4-week batches' if batch > 1 else 'weeks'} | {k} weeks | {when} | "
                                 + " / ".join(miss(rows[f[0]]) for f in (FORECASTERS[0], FORECASTERS[1],
                                                                          FORECASTERS[3]))
                                 + f" | {np.mean([x[1] == 'S' for x in r0]):.0%} | "
                                 + " / ".join(f"{np.mean([x[1] == 'S' for x in rows[f[0]]]):.0%}"
                                              for f in FORECASTERS[1:]) + " |")
    return lines


def check_frozen() -> list[str]:
    cards = frozen_cards()
    s = [as_score(c) for c in cards]
    return [f"The 15 frozen cards: {len(pr.cluster_groups(s, r))} cluster(s) under {r}" for r in ("v1", "v2", "v3")]


def frozen_grades(rev: str, draws: int, seed: int) -> list[str]:
    """The 15 frozen cards' grades under the grader committed at `rev` and the current one, under every rule set, on
    `draws` simulated outcome sets per card (some goods left out, to exercise VOID); the score rows the record reads
    (`score_record`) the same apart from v3's two new fields; the v1 and v2 records the same on them."""
    import importlib.util
    import json
    import subprocess
    import tempfile
    src = subprocess.run(["git", "-C", str(REPO), "show", f"{rev}:src/wowgold/predictions.py"], check=True,
                         capture_output=True).stdout.decode("utf-8")
    tmp = Path(tempfile.mkdtemp()) / "predictions_old.py"
    tmp.write_text(src, encoding="utf-8")
    spec = importlib.util.spec_from_file_location("wowgold._predictions_old", tmp)
    old = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(old)
    rng = np.random.default_rng(seed)
    cards = [pr.load_card(p) for p in FROZEN]
    n, rows_old, rows_new = 0, [], []
    for c in cards:
        goods = [str(g) for g in c["target"]["goods"]]
        for _ in range(draws):
            ys = {g: float(rng.normal(c["forecast"]["q50"], 0.8)) for g in goods if rng.random() > 0.15}
            still = {g: float(rng.normal(0, 0.15)) for g in ys}
            want = json.dumps(old.grade(c, ys), sort_keys=True)
            for rules in pr.RECORD_RULE_SETS:
                pr.RECORD_RULES = rules
                if json.dumps(pr.grade(c, ys), sort_keys=True) != want:
                    raise SystemExit(f"{c['id']}: grade differs under {rules}")
            pr.RECORD_RULES = "v1"
            if ys:
                a, b = old.score_record(c, ys, still), pr.score_record(c, ys, still)
                if {k: v for k, v in b.items() if k not in ("source", "span")} != a:
                    raise SystemExit(f"{c['id']}: score row differs beyond source and span")
            n += 1
        ys = {g: float(rng.normal(c["forecast"]["q50"], 0.5)) for g in goods}
        still = {g: float(rng.normal(0, 0.15)) for g in goods}
        rows_old.append(old.score_record(c, ys, still))
        rows_new.append(pr.score_record(c, ys, still))
    same = all(old.record(rows_old, rules=r) == {k: v for k, v in pr.record(rows_new, rules=r).items()}
               for r in ("v1", "v2"))
    return [f"\n## The 15 frozen cards against the grader at {rev}\n",
            f"{len(cards)} cards, {n} outcome sets: every grade identical under " + ", ".join(pr.RECORD_RULE_SETS)
            + "; every score row identical apart from `source` and `span`",
            f"records v1 and v2 on one simulated future: identical to {rev}'s: {same}; clusters v1 "
            f"{pr.record(rows_new, 'v1')['clusters']['k']}, v2 {pr.record(rows_new, 'v2')['clusters']['k']}, v3 "
            f"{pr.record(rows_new, 'v3')['clusters']['k']}"]


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--records", type=int, default=1000)
    ap.add_argument("--seed", type=int, default=20261215)
    ap.add_argument("--chunk", type=int, default=10)
    ap.add_argument("--scenarios", default="base,harsh")
    ap.add_argument("--detail", action="store_true", help="only the weekly factory in detail")
    ap.add_argument("--frozen", help="only the 15 frozen cards' grades against the grader at this git revision")
    ap.add_argument("--draws", type=int, default=2000)
    a = ap.parse_args()
    if a.frozen:
        print("\n".join(frozen_grades(a.frozen, a.draws, a.seed)))
        return
    if a.detail:
        for scen in a.scenarios.split(","):
            print("\n".join(detail(a.records, a.seed, scen, a.chunk)), flush=True)
        return
    print(f"# {a.records} records a scenario, seed {a.seed}; read at {K16} clusters\n")
    for x in check_frozen():
        print(x)
    out: dict = {}
    for scen in a.scenarios.split(","):
        run(a.records, a.seed, scen, a.chunk, out)
        print("\n".join(summarise(out, scen)), flush=True)


if __name__ == "__main__":
    main()
