"""Honest odds per kind of card: the shown chance, recalibrated on the paper record of its own kind.

The simulation's chance on a card (`wagers.simulate`, "the lowest listing comes down to the entry AND later reaches
the target") is a model's claim. On Dec 14, 2026 event, scout and long-shot "wild-cap" cards showed 97-99.8%, while
the paper record of the cards made by the same simulation had touched their target far less often
(research/studies/2026-12-14-card-odds.md). The stakes are sized from those chances (`wagers.size_stakes`: quarter
Kelly on the simulated edge), so an overconfident chance oversizes a stake.

This module learns, from the cards already graded at their date, how far each kind's shown chance runs from what
happened, and pulls the chance back:

* `votes`: one vote per idea and ISO week (kind, item, week), as the odds check counts them: the mean shown chance
  of its cards and the share of them whose price got there (touched; a trade that never filled is a miss, because
  the chance is of the whole wager). Only cards at their date count (a hit is known the hour it happens, a miss only
  at the date) and only cards made by one simulation clock.
* `fit`: a Platt map per kind, logit(p') = a + b * logit(p), shrunk toward a pooled map (all kinds), which is shrunk
  toward "the model is right" (a = 0, b = 1). The shrinkage is a ridge worth about `prior_votes` votes, so a kind
  with 6 graded votes mostly takes the pooled map and a kind with 200 mostly its own. A kind with fewer than
  `min_votes` graded votes ("untested": wild-cap had none at its 60-day date on Dec 14) takes the pooled map and is
  capped at the pooled realized rate (a Beta posterior mean): a kind with no record is not shown better odds than
  the average card has had.
* `apply`: a card's simulated per-unit results with the recalibrated chance, never above `cap` (0.9: nothing in
  this market is a sure thing). The expected profit follows the chance (a hit makes the target's profit, a fill that
  misses its simulated average, as `calibrate.calibrated_unit` does), and the profit of a hit is cut by
  `fill_haircut`: the paper record fills each card at its limit on small lots, and the eight real wagers the arena
  audit lists (research/studies/2026-12-15-arena-audit.md) paid a median of about 8% over the card's limit (0.93x to
  5.7x). The chance of a touch is unchanged by the haircut; what it pays is not.

Settings (`wagers.kind_odds`, code defaults in DEFAULTS; config/settings.yaml has no such key until the owner adds
one): `enabled`, `cap`, `fill_haircut`, `prior_votes`, `min_votes`.
"""

from __future__ import annotations

import math

import numpy as np
import pandas as pd

DEFAULTS = {
    "enabled": True,        # on by default: passed the pre-registered out-of-time check (card-odds study, Dec 14)
    "cap": 0.9,             # no card shows more than this chance
    "fill_haircut": 0.08,   # a real fill pays this much over the card's limit (arena audit: median of 8 wagers)
    "prior_votes": 10.0,    # the shrinkage, in votes
    "min_votes": 10,        # fewer graded votes than this: the kind is untested
}
_CLIP = 0.01                # chances are read within [1%, 99%] before the logit


def settings_of(settings) -> dict:
    """The kind-odds settings (code defaults, overridden by `wagers.kind_odds` when settings carries it)."""
    raw = None
    if settings is not None and hasattr(settings, "get"):
        raw = settings.get("wagers.kind_odds", None)
    out = dict(DEFAULTS)
    if isinstance(raw, dict):
        out.update({k: raw[k] for k in DEFAULTS if raw.get(k) is not None})
    elif isinstance(raw, bool):
        out["enabled"] = raw
    return out


def _logit(p) -> np.ndarray:
    p = np.clip(np.asarray(p, dtype=float), _CLIP, 1 - _CLIP)
    return np.log(p / (1 - p))


def _sig(x) -> np.ndarray:
    return 1.0 / (1.0 + np.exp(-np.asarray(x, dtype=float)))


# ---------------------------------------------------------------------------------------------- the graded votes
def graded(paper: pd.DataFrame | None, odds: list[dict] | pd.DataFrame | None, clock: str | None = None,
           as_of: pd.Timestamp | None = None) -> pd.DataFrame:
    """Every paper trade at its date whose card's chance is on the odds log, one row a card: kind, item, day (UTC
    opening date), week (ISO), clock, p (shown chance), y (1 when the price got there: `touched`, or a hit), filled.
    `clock`: only that simulation's cards (None: all). `as_of`: count a trade only once its date is before it (the
    out-of-time check reads the record as it stood on a day)."""
    cols = ["kind", "item", "day", "week", "clock", "p", "y", "filled"]
    if paper is None or len(paper) == 0 or odds is None or len(odds) == 0 or "id" not in paper:
        return pd.DataFrame(columns=cols)
    from .betting import matured, stamps
    from .wagers import SIM_CLOCKS, UNSTAMPED_HOURLY_FROM

    shown = pd.DataFrame(odds)
    if "id" not in shown or "p_hit" not in shown:
        return pd.DataFrame(columns=cols)
    shown = shown.assign(p_hit=pd.to_numeric(shown["p_hit"], errors="coerce"))
    if "p_raw" in shown:     # a card shown with kind_odds on: the map is fitted on the simulation's own chance
        shown["p_hit"] = pd.to_numeric(shown["p_raw"], errors="coerce").fillna(shown["p_hit"])
    shown = shown.dropna(subset=["p_hit"])
    shown = shown.drop_duplicates("id", keep="first").set_index("id")
    opened = stamps(paper["opened"]) if "opened" in paper else pd.Series(pd.NaT, index=paper.index)
    keep = paper["id"].isin(shown.index) & paper["status"].isin(["hit", "expired", "unfilled"]) & opened.notna()
    keep &= matured(paper)
    if as_of is not None:
        due = stamps(paper["target_date"]) if "target_date" in paper else opened
        keep &= due.notna() & (due < as_of)
    cards, opened = paper[keep], opened[keep]
    if cards.empty:
        return pd.DataFrame(columns=cols)
    said = shown.reindex(cards["id"])
    made = np.where((opened < pd.Timestamp(UNSTAMPED_HOURLY_FROM)).to_numpy(), "daily", "hourly")
    if "clock" in said:
        made = np.where(said["clock"].isin(SIM_CLOCKS).to_numpy(), said["clock"].astype(object).to_numpy(), made)
    got = cards["status"] == "hit"
    if "touched" in cards:
        got = got | cards["touched"].astype("boolean").fillna(False).astype(bool)
    g = pd.DataFrame({"kind": cards["kind"].astype(str).to_numpy(), "item": cards["item"].astype(int).to_numpy(),
                      "day": opened.dt.strftime("%Y-%m-%d").to_numpy(), "week": opened.dt.strftime("%G-%V").to_numpy(),
                      "clock": made, "p": said["p_hit"].astype(float).to_numpy(), "y": got.astype(float).to_numpy(),
                      "filled": (cards["status"] != "unfilled").to_numpy()})
    if clock is not None:
        g = g[g["clock"] == clock]
    return g.reset_index(drop=True)


def votes(g: pd.DataFrame) -> pd.DataFrame:
    """One vote per idea and week: its cards' mean shown chance and mean outcome, on its first opening day."""
    if g is None or g.empty:
        return pd.DataFrame(columns=["kind", "item", "week", "p", "y", "day"])
    return g.groupby(["kind", "item", "week"], as_index=False).agg(p=("p", "mean"), y=("y", "mean"), day=("day", "min"))


# ---------------------------------------------------------------------------------------------- the map
def _platt(x: np.ndarray, y: np.ndarray, center: tuple[float, float], lam: float, iters: int = 100) -> tuple[float, float]:
    """Ridge logistic fit of y on (1, x), penalty lam/2 * |theta - center|^2: Newton steps, halved until the penalized
    likelihood improves (a plain Newton step overshoots when the chances sit near 0 or 1)."""
    c = np.array(center, dtype=float)
    X = np.column_stack([np.ones_like(x), x])

    def obj(th: np.ndarray) -> float:
        z = X @ th
        return float(np.sum(y * z - np.logaddexp(0.0, z)) - 0.5 * lam * np.sum((th - c) ** 2))

    th = c.copy()
    cur = obj(th)
    for _ in range(iters):
        p = _sig(X @ th)
        grad = X.T @ (y - p) - lam * (th - c)
        H = (X * (p * (1 - p))[:, None]).T @ X + lam * np.eye(2)
        step = np.linalg.solve(H, grad)
        t = 1.0
        while t > 1e-6:
            new = th + t * step
            val = obj(new)
            if val >= cur - 1e-12:
                break
            t *= 0.5
        th, moved, cur = new, float(np.abs(t * step).max()), val
        if moved < 1e-9:
            break
    if th[1] < 0:          # a chance map never turns a higher shown chance into a lower one: the level only, then
        a, _ = _platt(np.zeros_like(x), y, (float(c[0]), 0.0), lam, iters)
        return a, 0.0
    return float(th[0]), float(th[1])


def fit(v: pd.DataFrame, prior_votes: float = DEFAULTS["prior_votes"], min_votes: int = DEFAULTS["min_votes"]) -> dict:
    """{"pooled": {a, b, n, rate}, "kinds": {kind: {a, b, n, said, happened, tested}}} from the votes (`votes`).
    The ridge is `prior_votes` votes' worth of information at p = 1/2 (each vote carries about a quarter)."""
    lam = 0.25 * float(prior_votes)
    out: dict = {"pooled": {"a": 0.0, "b": 1.0, "n": 0, "rate": None}, "kinds": {}, "prior_votes": float(prior_votes),
                 "min_votes": int(min_votes)}
    if v is None or v.empty:
        return out
    x, y = _logit(v["p"].to_numpy()), v["y"].to_numpy(dtype=float)
    a0, b0 = _platt(x, y, (0.0, 1.0), lam)
    # the pooled realized rate, Beta(1, 1) prior: what an untested kind may show at most
    rate = (float(y.sum()) + 1.0) / (len(y) + 2.0)
    out["pooled"] = {"a": round(a0, 4), "b": round(b0, 4), "n": int(len(v)), "rate": round(rate, 4)}
    for k, g in v.groupby("kind"):
        n = int(len(g))
        a, b = _platt(_logit(g["p"].to_numpy()), g["y"].to_numpy(dtype=float), (a0, b0), lam)
        out["kinds"][str(k)] = {"a": round(a, 4), "b": round(b, 4), "n": n, "said": round(float(g["p"].mean()), 3),
                                "happened": round(float(g["y"].mean()), 3), "tested": n >= int(min_votes)}
    return out


def chance(p: float, kind: str, f: dict | None, cap: float = DEFAULTS["cap"]) -> float:
    """A shown chance recalibrated for its kind (`fit`), within [0, cap]."""
    if p is None or not f:
        return p
    k = (f.get("kinds") or {}).get(str(kind))
    pooled = f.get("pooled") or {}
    if k and k.get("tested"):
        a, b, ceiling = k["a"], k["b"], cap
    else:
        a, b = pooled.get("a", 0.0), pooled.get("b", 1.0)
        ceiling = min(cap, float(pooled["rate"])) if pooled.get("rate") is not None else cap
    q = float(_sig(a + b * _logit(float(p))))
    return float(min(max(q, 0.0), ceiling))


def apply(u: dict, card: dict, f: dict | None, opts: dict | None = None) -> dict:
    """A card's per-unit results (`wagers.simulate`, after `calibrate.calibrated_unit`) with the kind's honest chance:
    p_hit recalibrated and capped, the chance once bought and of a profit no higher than it allows, and the expected
    profit and its spread following (a hit pays the target less the fill haircut; a fill that misses keeps the
    simulation's average). Keeps the chance before it as card["model"]["kind_odds"]."""
    o = dict(DEFAULTS, **(opts or {}))
    if not f or u.get("p_hit") is None:
        return u
    out = dict(u)
    rh, rf = float(u.get("p_hit") or 0.0), float(u.get("p_fill", 1.0) or 0.0)
    p = min(chance(rh, str(card.get("kind")), f, float(o["cap"])), rf)
    entry, target = float(card["entry"]), float(card["target"])
    hp_raw = target * 0.95 - entry
    hp = target * 0.95 - entry * (1 + float(o["fill_haircut"]))
    if rf - rh > 1e-6:
        miss = (float(u["mean"]) - rh * hp_raw) / (rf - rh)
    else:
        miss = min(0.0, float(u.get("p10_filled", 0.0)))   # every fill hit in the simulation: a miss is its bad case
    out["p_hit"] = p
    out["mean"] = p * hp + max(rf - p, 0.0) * miss
    if rf > 1e-9:
        out["p_hit_given_fill"] = min(1.0, p / rf)
    if u.get("p_profit") is not None:
        out["p_profit"] = min(float(u["p_profit"]), p + max(float(u["p_profit"]) - rh, 0.0))
    # the spread: a two-point mixture (hit / miss-or-nothing) around the new mean, never under the simulation's own
    m2 = p * hp ** 2 + max(rf - p, 0.0) * miss ** 2
    out["var"] = max(float(u.get("var", 0.0)), m2 - out["mean"] ** 2)
    card.setdefault("model", {})["kind_odds"] = {"p_hit": round(rh, 3), "mean": round(float(u["mean"]), 1)}
    return out


def brier(p, y) -> float:
    p, y = np.asarray(p, float), np.asarray(y, float)
    return float(np.mean((p - y) ** 2)) if len(p) else math.nan


def log_loss(p, y) -> float:
    p, y = np.clip(np.asarray(p, float), _CLIP, 1 - _CLIP), np.asarray(y, float)
    return float(-np.mean(y * np.log(p) + (1 - y) * np.log(1 - p))) if len(p) else math.nan
