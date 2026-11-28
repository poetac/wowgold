"""The hall of record and learned breeding (docs/LAB.md, "Breeding").

Every challenger the arena ever judged, living or retired, is a row: its genome and its shrunk score that season,
minus that season's average (so a genome isn't credited for living through a good week). Three ways that record
feeds the next generation:

  tpe       Tree-structured Parzen proposals (Bergstra et al. 2011; Watanabe 2023): per family, the best fifth of
            the hall against the rest, gene by gene (number genes borrow from their neighbouring grid values);
            sample candidates from the good side and keep the one most likely to be good rather than bad.
  eda       an estimation-of-distribution / cross-entropy update (de Boer et al. 2005): per family and gene, a
            probability for every grid value, moved 30% toward the frequencies among this season's elites each
            season, never under 2% (no value ever goes extinct). "Informed explorers" are drawn from it.
  bandit    Thompson sampling over the ways of making children (Fialho et al. 2010): an operator earns a win when
            its child, judged at two weeks or older, lands in the better half of its age layer. Every operator keeps
            between 10% and 50% of the births, so uniform explorers never stop.
"""

from __future__ import annotations

import math

import numpy as np

from . import genome as G

OPS = ("mutation", "crossover", "tpe", "eda", "explorer", "archive", "surrogate")
SHARE_LO, SHARE_HI = 0.10, 0.50


def _vals(fam: str, k: str) -> list:
    return list(dict.fromkeys(G._grid(fam, k) or []))


def _ordinal(vals: list) -> bool:
    return all(isinstance(v, (int, float)) and not isinstance(v, bool) for v in vals)


def genes_of(fam: str) -> list[str]:
    return sorted(G.FAMILIES.get(fam, {})) + list(G.COMMON)


# ------------------------------------------------------------------ TPE
def _density(rows: list[dict], fam: str, k: str, vals: list, prior: float = 1.0) -> np.ndarray:
    idx = {repr(v): i for i, v in enumerate(vals)}
    c = np.zeros(len(vals))
    for r in rows:
        i = idx.get(repr(r["g"].get(k)))
        if i is not None:
            c[i] += 1
    d = c + prior
    if _ordinal(vals) and len(vals) > 2:
        nb = np.zeros(len(vals))
        nb[1:] += c[:-1]
        nb[:-1] += c[1:]
        d = d + 0.5 * nb
    return d / d.sum()


def tpe_propose(rows: list[dict], fam: str, rng: np.random.Generator, taboo: set[str], n_cand: int = 64,
                gamma: float = 0.2, min_rows: int = 10) -> dict | None:
    rs = [r for r in rows if r["g"].get("family") == fam and r.get("days", 0) >= 14]
    if len(rs) < min_rows:
        return None
    rs = sorted(rs, key=lambda r: (-r["adj"], G.key(r["g"])))
    ng = max(2, int(round(gamma * len(rs))))
    good, bad = rs[:ng], rs[ng:]
    if not bad:
        return None
    best, best_s = None, -math.inf
    dens = {}
    for k in genes_of(fam):
        vals = _vals(fam, k)
        if vals:
            dens[k] = (vals, _density(good, fam, k, vals), _density(bad, fam, k, vals))
    for _ in range(n_cand):
        g = {"family": fam}
        score = 0.0
        for k, (vals, l, b) in dens.items():
            i = int(rng.choice(len(vals), p=l))
            g[k] = vals[i]
            score += math.log(l[i] / b[i])
        g = G._valid(g)
        key = G.key(g)
        if key in taboo:
            continue
        if score > best_s:
            best, best_s = g, score
    return best


# ------------------------------------------------------------------ EDA
def eda_update(state: dict, elites: list[dict], a: float = 0.3, floor: float = 0.02) -> dict:
    """state: {family: {gene: [p per grid value]}}; elites: genomes. Families without elites keep their state."""
    out = {f: {k: list(v) for k, v in genes.items()} for f, genes in (state or {}).items()}
    by_fam: dict[str, list[dict]] = {}
    for g in elites:
        by_fam.setdefault(g["family"], []).append(g)
    for fam in G.STRATEGY_FAMILIES:
        cur = out.setdefault(fam, {})
        for k in genes_of(fam):
            vals = _vals(fam, k)
            if not vals:
                continue
            p = np.asarray(cur.get(k) or [1.0 / len(vals)] * len(vals), dtype=float)
            if len(p) != len(vals):
                p = np.full(len(vals), 1.0 / len(vals))
            es = by_fam.get(fam) or []
            if es:
                idx = {repr(v): i for i, v in enumerate(vals)}
                freq = np.zeros(len(vals))
                for g in es:
                    i = idx.get(repr(g.get(k)))
                    if i is not None:
                        freq[i] += 1
                if freq.sum() > 0:
                    p = (1 - a) * p + a * freq / freq.sum()
            p = np.maximum(p, floor)
            cur[k] = [round(float(x), 5) for x in p / p.sum()]
    return out


def eda_sample(state: dict, fam: str, rng: np.random.Generator) -> dict:
    g = {"family": fam}
    for k in genes_of(fam):
        vals = _vals(fam, k)
        if not vals:
            continue
        p = np.asarray(((state or {}).get(fam) or {}).get(k) or [1.0 / len(vals)] * len(vals), dtype=float)
        if len(p) != len(vals):
            p = np.full(len(vals), 1.0 / len(vals))
        g[k] = vals[int(rng.choice(len(vals), p=p / p.sum()))]
    return G._valid(g)


# ------------------------------------------------------------------ the operator bandit
def allocate(state: dict, n: int, rng: np.random.Generator, ops: list[str]) -> dict[str, int]:
    """How many of n births each operator makes: Thompson draws from Beta(1 + wins, 1 + losses), shares kept
    between 10% and 50%, rounded by largest remainder."""
    ops = [o for o in ops if o in OPS]
    if n <= 0 or not ops:
        return {o: 0 for o in ops}
    draws = np.array([rng.beta(1 + float((state.get(o) or [0, 0])[0]), 1 + float((state.get(o) or [0, 0])[1])) for o in ops])
    sh = draws / draws.sum()
    lo, hi = min(SHARE_LO, 1.0 / len(ops)), max(SHARE_HI, 1.0 / len(ops))
    for _ in range(20):
        sh = np.clip(sh, lo, hi)
        sh = sh / sh.sum()
    raw = sh * n
    cnt = np.floor(raw).astype(int)
    rem = n - int(cnt.sum())
    order = np.argsort(-(raw - cnt), kind="stable")
    for i in order[:rem]:
        cnt[i] += 1
    return {o: int(c) for o, c in zip(ops, cnt)}


def reward(state: dict, results: list[tuple[str, bool]]) -> dict:
    out = {k: list(v) for k, v in (state or {}).items()}
    for op, won in results:
        w = out.setdefault(op, [0, 0])
        w[0 if won else 1] += 1
    return out


def season_adjusted(rows: list[dict]) -> list[dict]:
    """Subtract each season's mean score (a fixed effect) so a genome isn't credited for a good week."""
    by: dict[int, list[float]] = {}
    for r in rows:
        by.setdefault(int(r.get("season", 0)), []).append(float(r["theta"]))
    mean = {s: float(np.mean(v)) for s, v in by.items()}
    return [dict(r, adj=float(r["theta"]) - mean[int(r.get("season", 0))]) for r in rows]
