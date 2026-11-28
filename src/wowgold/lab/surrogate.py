"""The surrogate: what the whole hall of record says about genomes nobody has tried yet (docs/LAB.md, "Breeding").

A Bayesian linear regression (Bishop 2006, ch. 3) over one-hot genome features (family, every gene value, family x
group) is trained on every challenger the arena has judged, living and retired, weighted by how much evidence each
record holds. Its prior precision and extra noise are chosen by maximizing the marginal likelihood. For a candidate
genome it gives a predicted daily Sharpe and how unsure it is; explorers are the candidates with the largest
expected improvement over the best challenger alive (Jones, Schonlau & Welch 1998; Snoek, Larochelle & Adams
2012), a few per family at most. This is how what every past generation learned reaches the next one.
"""

from __future__ import annotations

import math

import numpy as np

from . import genome as G
from .stats import norm_cdf

TINY = 1e-9


def _space() -> dict[str, int]:
    names: list[str] = ["bias"]
    fams = [f for f in G.STRATEGY_FAMILIES]
    names += [f"fam:{f}" for f in fams]
    for k, vals in G.COMMON.items():
        for v in dict.fromkeys(vals):
            names.append(f"c:{k}={v}")
    for f, grid in G.FAMILIES.items():
        for k, vals in grid.items():
            for v in dict.fromkeys(vals):
                names.append(f"p:{f}:{k}={v}")
    for f in fams:
        for grp in G.COMMON["group"]:
            names.append(f"fg:{f}:{grp}")
    return {n: i for i, n in enumerate(names)}


SPACE = _space()
DIM = len(SPACE)


def features(g: dict) -> np.ndarray:
    x = np.zeros(DIM)
    x[0] = 1.0
    f = g.get("family")
    for name in (f"fam:{f}", f"fg:{f}:{g.get('group', 'all')}"):
        if name in SPACE:
            x[SPACE[name]] = 1.0
    for k in G.COMMON:
        n = f"c:{k}={g.get(k)}"
        if n in SPACE:
            x[SPACE[n]] = 1.0
    for k in G.FAMILIES.get(f, {}):
        n = f"p:{f}:{k}={g.get(k)}"
        if n in SPACE:
            x[SPACE[n]] = 1.0
    return x


class Surrogate:
    def __init__(self):
        self.m = None
        self.Ainv = None
        self.ybar = 0.0
        self.alpha = None
        self.s2 = None
        self.n = 0
        self.cv = None

    def fit(self, X: np.ndarray, y: np.ndarray, v: np.ndarray, alphas=(0.3, 1.0, 3.0, 10.0, 30.0),
            s2s=(0.0, 0.0004, 0.0016, 0.0064)) -> "Surrogate":
        X, y, v = np.asarray(X, float), np.asarray(y, float), np.asarray(v, float)
        self.n = len(y)
        if self.n < 20:
            return self
        best = None
        for s2 in s2s:
            wts = 1 / (v + s2)
            ybar = float(np.sum(wts * y) / np.sum(wts))
            yc = y - ybar
            XtW = X.T * wts
            XtWX = XtW @ X
            XtWy = XtW @ yc
            ywy = float(np.sum(wts * yc * yc))
            logdetD = float(np.sum(np.log(v + s2)))
            for a in alphas:
                A = XtWX + a * np.eye(DIM)
                try:
                    L = np.linalg.cholesky(A)
                except np.linalg.LinAlgError:
                    continue
                z = np.linalg.solve(L, XtWy)
                quad = ywy - float(z @ z)
                logdetA = 2 * float(np.sum(np.log(np.diag(L))))
                ll = -0.5 * (quad + logdetD + logdetA - DIM * math.log(a) + self.n * math.log(2 * math.pi))
                if best is None or ll > best[0]:
                    best = (ll, a, s2, A, XtWy, ybar)
        if best is None:
            return self
        _, self.alpha, self.s2, A, XtWy, self.ybar = best
        self.Ainv = np.linalg.inv(A)
        self.m = self.Ainv @ XtWy
        return self

    @property
    def ready(self) -> bool:
        return self.m is not None

    def predict(self, X: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        X = np.atleast_2d(np.asarray(X, float))
        mu = X @ self.m + self.ybar
        var = np.einsum("ij,jk,ik->i", X, self.Ainv, X)
        return mu, np.sqrt(np.clip(var, TINY, None))

    def cross_check(self, X, y, v, rng: np.random.Generator, folds: int = 5) -> float | None:
        """Rank correlation between held-out predictions and records (does it know anything?)."""
        n = len(y)
        if n < 50 or self.alpha is None:
            return None
        idx = rng.permutation(n)
        pred = np.zeros(n)
        for k in range(folds):
            te = idx[k::folds]
            tr = np.setdiff1d(idx, te)
            s = Surrogate().fit(X[tr], y[tr], v[tr], alphas=(self.alpha,), s2s=(self.s2,))
            if not s.ready:
                return None
            pred[te] = s.predict(X[te])[0]
        ra = np.argsort(np.argsort(pred)).astype(float)
        rb = np.argsort(np.argsort(y)).astype(float)
        if ra.std() == 0 or rb.std() == 0:
            return None
        self.cv = float(np.corrcoef(ra, rb)[0, 1])
        return self.cv


def expected_improvement(mu: np.ndarray, sd: np.ndarray, best: float, xi: float = 0.0) -> np.ndarray:
    imp = mu - best - xi
    z = imp / np.maximum(sd, TINY)
    pdf = np.exp(-0.5 * z * z) / math.sqrt(2 * math.pi)
    return imp * norm_cdf(z) + sd * pdf


def propose(sur: Surrogate, rng: np.random.Generator, n: int, best: float, elites: list[dict], taboo: set[str],
            pool: int = 3000, per_family: int = 3) -> list[tuple[dict, float, float, float]]:
    """n explorer genomes with the largest expected improvement over `best`: (genome, ei, mu, sd)."""
    if not sur.ready or n <= 0:
        return []
    fams = [f for f in G.STRATEGY_FAMILIES if f != "cma"]
    cands: list[dict] = []
    seen = set(taboo)
    by_fam: dict[str, list[dict]] = {}
    for e in elites:
        if e["family"] != "cma":
            by_fam.setdefault(e["family"], []).append(e)
    tries = 0
    while len(cands) < pool and tries < pool * 3:
        tries += 1
        u = rng.random()
        if u < 0.4 or not elites:
            g = G.random_genome(rng, fams[int(rng.integers(len(fams)))])
        elif u < 0.8:
            par = elites[int(rng.integers(len(elites)))]
            if par["family"] == "cma":
                continue
            g = G.mutate(par, rng, n_genes=int(rng.integers(2, 4)))
        else:
            f2 = [f for f, es in by_fam.items() if len(es) >= 2]
            if not f2:
                continue
            es = by_fam[f2[int(rng.integers(len(f2)))]]
            i, j = rng.choice(len(es), size=2, replace=False)
            g = G.crossover(es[int(i)], es[int(j)], rng)
        k = G.key(g)
        if k in seen:
            continue
        seen.add(k)
        cands.append(g)
    if not cands:
        return []
    X = np.vstack([features(g) for g in cands])
    mu, sd = sur.predict(X)
    ei = expected_improvement(mu, sd, best)
    order = np.argsort(-ei, kind="stable")
    out, count = [], {}
    for i in order:
        f = cands[i]["family"]
        if count.get(f, 0) >= per_family:
            continue
        count[f] = count.get(f, 0) + 1
        out.append((cands[i], float(ei[i]), float(mu[i]), float(sd[i])))
        if len(out) >= n:
            break
    return out
