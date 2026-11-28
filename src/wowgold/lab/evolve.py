"""Fitness, the luck band from the random controls, and the next generation.

Fitness is the t-statistic of a better's daily log returns over its last `window` days: mean / deviation x
sqrt(days). It rewards steady gains over one lucky jump, and an idle better scores 0. The deviation has a floor
(0.2% a day) so a better that made one tiny gain doesn't look like a genius.
"""

from __future__ import annotations

import math
from collections import Counter

import numpy as np

from . import genome as G

SD_FLOOR = 0.002


def returns(eq: list[float]) -> np.ndarray:
    a = np.asarray(eq, dtype=float)
    if len(a) < 2:
        return np.zeros(0)
    a = np.clip(a, 1.0, None)
    return np.diff(np.log(a))


def fitness(eq: list[float], window: int = 28) -> float:
    r = returns(eq[-(window + 1):])
    if len(r) < 3:
        return 0.0
    sd = max(float(np.std(r, ddof=1)), SD_FLOOR)
    return float(np.mean(r) / sd * math.sqrt(len(r)))


def total_return(eq: list[float]) -> float:
    return float(eq[-1] / eq[0] - 1) if len(eq) >= 2 and eq[0] > 0 else 0.0


def max_drawdown(eq: list[float]) -> float:
    if len(eq) < 2:
        return 0.0
    a = np.asarray(eq, dtype=float)
    peak = np.maximum.accumulate(a)
    return float(np.max(1 - a / peak))


def luck_band(values: list[float]) -> dict:
    """What luck looks like: the spread of the random controls' fitness."""
    v = np.asarray([x for x in values if x is not None and not math.isnan(x)], dtype=float)
    if len(v) < 5:
        return {"n": int(len(v)), "p50": None, "p90": None, "p95": None, "max": None}
    return {"n": int(len(v)), "p50": round(float(np.percentile(v, 50)), 3), "p90": round(float(np.percentile(v, 90)), 3),
            "p95": round(float(np.percentile(v, 95)), 3), "max": round(float(v.max()), 3)}


def spearman(a: list[float], b: list[float]) -> float | None:
    if len(a) < 8:
        return None
    ra = np.argsort(np.argsort(a)).astype(float)
    rb = np.argsort(np.argsort(b)).astype(float)
    if ra.std() == 0 or rb.std() == 0:
        return None
    return float(np.corrcoef(ra, rb)[0, 1])


def next_generation(strategies: list[dict], fit: dict[int, float], age: dict[int, int], rng: np.random.Generator,
                    cfg: dict, living_keys: set[str], protected: set[int] | None = None) -> tuple[list[dict], list[dict], list[dict]]:
    """Rank the strategy betters old enough to judge; keep the elites, retire the bottom (each family keeps a floor),
    breed replacements. Returns (elites, retired, children) where a child is {"g": genome, "parents": [ids], "how"}."""
    ranked = sorted((b for b in strategies if age.get(b["id"], 0) >= int(cfg["min_age"])),
                    key=lambda b: (fit.get(b["id"], 0.0), -b["id"]), reverse=True)
    if not ranked:
        return [], [], []
    n = len(ranked)
    elites = ranked[: max(1, int(round(float(cfg["elite_frac"]) * n)))]
    fam_count = Counter(b["g"]["family"] for b in strategies)
    retired: list[dict] = []
    n_cull = int(round(float(cfg["cull_frac"]) * n))
    for b in reversed(ranked):
        if len(retired) >= n_cull:
            break
        f = b["g"]["family"]
        if fam_count[f] <= int(cfg["min_per_family"]) or b in elites or b["id"] in (protected or set()):
            continue
        retired.append(b)
        fam_count[f] -= 1
    n_new = max(0, int(cfg["population"]) - (len(strategies) - len(retired)))
    keys = set(living_keys) - {G.key(b["g"]) for b in retired}
    by_fam: dict[str, list[dict]] = {}
    for e in elites:
        by_fam.setdefault(e["g"]["family"], []).append(e)
    children: list[dict] = []
    # families that fell under the floor get fresh blood first
    for f in G.STRATEGY_FAMILIES:
        while fam_count[f] < int(cfg["min_per_family"]) and len(children) < n_new:
            g = G.random_genome(rng, f)
            children.append({"g": g, "parents": [], "how": "floor"})
            keys.add(G.key(g))
            fam_count[f] += 1
    n_explore = int(round(float(cfg["explorer_frac"]) * n_new))
    n_cross = int(round(float(cfg["crossover_frac"]) * n_new))
    while len(children) < n_new:
        k = len(children)
        if k < n_explore or not elites:
            g, parents, how = G.random_genome(rng), [], "explorer"
        elif k < n_explore + n_cross:
            fams = [f for f, es in by_fam.items() if len(es) >= 2]
            if fams:
                w = np.array([len(by_fam[f]) for f in fams], dtype=float)
                f = fams[int(rng.choice(len(fams), p=w / w.sum()))]
                i, j = rng.choice(len(by_fam[f]), size=2, replace=False)
                a, b = by_fam[f][int(i)], by_fam[f][int(j)]
                g, parents, how = G.crossover(a["g"], b["g"], rng), [a["id"], b["id"]], "crossover"
            else:
                g, parents, how = None, [], ""
        else:
            g, parents, how = None, [], ""
        if g is None:  # mutation of a tournament winner among the elites
            i, j = rng.choice(len(elites), size=2, replace=len(elites) < 2)
            a = elites[int(i)] if fit.get(elites[int(i)]["id"], 0) >= fit.get(elites[int(j)]["id"], 0) else elites[int(j)]
            g, parents, how = G.mutate(a["g"], rng), [a["id"]], "mutation"
        tries = 0
        while G.key(g) in keys and tries < 6:
            g = G.mutate(g, rng)
            tries += 1
        if G.key(g) in keys:
            g, parents, how = G.random_genome(rng), [], "explorer"
        keys.add(G.key(g))
        children.append({"g": g, "parents": parents, "how": how})
    return elites, retired, children
