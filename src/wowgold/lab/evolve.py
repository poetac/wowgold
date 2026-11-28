"""Fitness helpers, the season's selection, and breeding (docs/LAB.md, "Judging" and "Breeding").

Selection is noise-aware (docs/LAB.md):
  * the score is theta: the empirical-Bayes posterior of a challenger's per-day Sharpe of excess over its Murloc
    twins, pooled over every house and period of the season's trials (arena.py)
  * age layers (Hornby's ALPS, 2006): under 14 days (on probation), 14-41, 42 and older. Elites are crowned per layer,
    in proportion to its size, so a lucky newborn never outranks a steady veteran and old elites never block new ideas
  * soft culling: at most a third of the judged retire each season (racing: drop a strategy once the evidence says
    it's worse, not on one noisy week). First the long idle, then probationers the evidence is sure have no edge
    (P(edge > 0) under 5%), then the bottom of each older layer by NSGA-II (Deb et al. 2002) over theta, the share of
    houses where it beat its twins, and its worst drawdown of excess. Hired Gladiators, Gladiator candidates and
    living niche-archive members are protected; every family keeps its floor.
Births: families under their floor first, then the operator bandit's shares (hall.py): mutation and crossover of
elites, TPE proposals and informed explorers from the hall of record, niche-archive parents, uniform explorers, and
(once it has shown it knows something) the surrogate model's proposals.
"""

from __future__ import annotations

import math
from collections import Counter

import numpy as np

from . import genome as G
from . import hall as H
from . import qd
from . import stats as S

SD_FLOOR = 0.002
LAYER_EDGES = (14, 42)


def returns(eq: list[float]) -> np.ndarray:
    a = np.asarray(eq, dtype=float)
    if len(a) < 2:
        return np.zeros(0)
    a = np.clip(a, 1.0, None)
    return np.diff(np.log(a))


def fitness(eq: list[float], window: int = 28) -> float:
    """Live steadiness: the t-statistic of daily log equity returns over the last `window` days (display only: it
    mixes skill with exposure to the market's drift and with costs; selection uses theta)."""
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
    """The spread of a set of scores (the placebo's: what luck looks like)."""
    v = np.asarray([x for x in values if x is not None and not math.isnan(x)], dtype=float)
    if len(v) < 5:
        return {"n": int(len(v)), "p50": None, "p90": None, "p95": None, "max": None}
    return {"n": int(len(v)), "p50": round(float(np.percentile(v, 50)), 3), "p90": round(float(np.percentile(v, 90)), 3),
            "p95": round(float(np.percentile(v, 95)), 3), "max": round(float(v.max()), 3)}


def spearman(a: list[float], b: list[float]) -> float | None:
    if len(a) < 8:
        return None
    ra = np.argsort(np.argsort(a, kind="stable"), kind="stable").astype(float)
    rb = np.argsort(np.argsort(b, kind="stable"), kind="stable").astype(float)
    if ra.std() == 0 or rb.std() == 0:
        return None
    return float(np.corrcoef(ra, rb)[0, 1])


def layer(age: int) -> int:
    return 0 if age < LAYER_EDGES[0] else 1 if age < LAYER_EDGES[1] else 2


def select(judged: list[dict], idle: list[dict], cfg: dict, protected: set[int], fam_count: Counter) -> tuple[list[dict], list[dict]]:
    """judged: {id, g, theta, pedge, age, cons, dd}; idle: {id, g, age} with no evidence. Returns (elites, retired)."""
    by_layer: dict[int, list[dict]] = {}
    for j in judged:
        by_layer.setdefault(layer(j["age"]), []).append(j)
    elites = []
    for L, js in sorted(by_layer.items()):
        js = sorted(js, key=lambda j: (-j["theta"], j["id"]))
        k = max(1, int(round(float(cfg["elite_frac"]) * len(js))))
        elites += js[:k]
    elite_ids = {e["id"] for e in elites}
    budget = int(math.floor(float(cfg["cull_frac"]) * (len(judged) + len(idle))))
    order: list[dict] = []
    order += sorted((j for j in idle if j["age"] >= 14), key=lambda j: (-j["age"], j["id"]))
    order += sorted((j for j in by_layer.get(0, []) if j["pedge"] < 0.05), key=lambda j: (j["theta"], j["id"]))
    ranked: list[tuple[float, dict]] = []
    for L in (1, 2):
        js = by_layer.get(L, [])
        if not js:
            continue
        F = np.array([[j["theta"], j["cons"], -j["dd"]] for j in js])
        o, front, crowd = S.nsga_order(F, tiebreak=F[:, 0])
        n = len(js)
        for pos, i in enumerate(o[::-1]):          # worst first
            ranked.append((pos / n, js[int(i)]))
    order += [j for _, j in sorted(ranked, key=lambda x: (x[0], x[1]["id"]))]
    retired, seen = [], set()
    for j in order:
        if len(retired) >= budget:
            break
        if j["id"] in seen or j["id"] in elite_ids or j["id"] in protected:
            continue
        f = j["g"]["family"]
        if fam_count[f] <= int(cfg["min_per_family"]):
            continue
        seen.add(j["id"])
        retired.append(j)
        fam_count[f] -= 1
    return elites, retired


def breed(n_new: int, elites: list[dict], rng: np.random.Generator, cfg: dict, keys: set[str], fam_count: Counter,
          counts: dict[str, int], hall_rows: list[dict], eda_state: dict, archive: dict,
          proposals: list[dict]) -> list[dict]:
    """Children for the empty places: {g, parents, how, sa, pred?}. `counts`: births per operator (hall.allocate)."""
    children: list[dict] = []

    def add(g: dict | None, parents: list, how: str, sa: dict, **extra) -> bool:
        if g is None:
            return False
        k = G.key(g)
        if k in keys or len(children) >= n_new:
            return False
        keys.add(k)
        children.append({"g": g, "parents": parents, "how": how, "sa": sa, **extra})
        fam_count[g["family"]] += 1
        return True

    for f in G.STRATEGY_FAMILIES:
        tries = 0
        while fam_count[f] < int(cfg["min_per_family"]) and len(children) < n_new and tries < 50:
            tries += 1
            add(G.random_genome(rng, f), [], "floor", dict(G.SA_DEFAULT))
    by_fam: dict[str, list[dict]] = {}
    for e in elites:
        by_fam.setdefault(e["g"]["family"], []).append(e)
    fams2 = [f for f, es in sorted(by_fam.items()) if len(es) >= 2]
    hall_fams = sorted({r["g"]["family"] for r in hall_rows if r.get("days", 0) >= 14})
    props = list(proposals)
    preds = {G.key(p["g"]): p.get("pred") for p in proposals}

    def mutation():
        if not elites:
            return None, [], G.SA_DEFAULT
        i, j = rng.choice(len(elites), size=2, replace=len(elites) < 2)
        a, b = elites[int(i)], elites[int(j)]
        par = a if (a["theta"], -a["id"]) >= (b["theta"], -b["id"]) else b
        sa = G.sa_child([par.get("sa")], rng)
        return G.mutate(par["g"], rng, n_genes=G.sa_genes(sa, rng), jump=sa["j"]), [par["id"]], sa

    def crossover():
        if not fams2:
            return mutation()
        w = np.array([len(by_fam[f]) for f in fams2], dtype=float)
        f = fams2[int(rng.choice(len(fams2), p=w / w.sum()))]
        i, j = rng.choice(len(by_fam[f]), size=2, replace=False)
        a, b = by_fam[f][int(i)], by_fam[f][int(j)]
        sa = G.sa_child([a.get("sa"), b.get("sa")], rng)
        g = G.crossover(a["g"], b["g"], rng)
        if G.key(g) in keys:
            g = G.mutate(g, rng, n_genes=G.sa_genes(sa, rng), jump=sa["j"])
        return g, [a["id"], b["id"]], sa

    def tpe():
        if not hall_fams:
            return mutation()
        f = hall_fams[int(rng.integers(len(hall_fams)))]
        g = H.tpe_propose(hall_rows, f, rng, keys)
        return (g, [], dict(G.SA_DEFAULT)) if g is not None else mutation()

    def eda():
        f = G.STRATEGY_FAMILIES[int(rng.integers(len(G.STRATEGY_FAMILIES)))]
        return H.eda_sample(eda_state, f, rng), [], dict(G.SA_DEFAULT)

    def explorer():
        return G.random_genome(rng), [], dict(G.SA_DEFAULT)

    def from_archive():
        a = qd.parent(archive, rng)
        if a is None:
            return mutation()
        sa = G.sa_child([a.get("sa")], rng)
        return G.mutate(a["g"], rng, n_genes=G.sa_genes(sa, rng), jump=sa["j"]), [int(a["id"])], sa

    def surrogate():
        while props:
            p = props.pop(0)
            if G.key(p["g"]) not in keys:
                return p["g"], [], dict(G.SA_DEFAULT)
        return explorer()

    makers = {"mutation": mutation, "crossover": crossover, "tpe": tpe, "eda": eda, "explorer": explorer,
              "archive": from_archive, "surrogate": surrogate}
    for op in H.OPS:
        want = int(counts.get(op, 0))
        made = tries = 0
        while made < want and len(children) < n_new and tries < want * 8 + 8:
            tries += 1
            g, parents, sa = makers[op]()
            if g is None:
                continue
            k = 0
            while G.key(g) in keys and k < 6:
                g = G.mutate(g, rng, n_genes=1, jump=float(sa.get("j", 0.5)))
                k += 1
            extra = {}
            if op == "surrogate" and preds.get(G.key(g)) is not None:
                extra["pred"] = preds[G.key(g)]
            if add(g, parents, op, sa, **extra):
                made += 1
    tries = 0
    while len(children) < n_new and tries < 10 * n_new + 100:
        tries += 1
        add(G.random_genome(rng), [], "explorer", dict(G.SA_DEFAULT))
    return children
