"""The arena's statistics: how much a record says, and how much of it is luck (docs/LAB.md, "Judging").

  sharpe_var          the sampling variance of a daily Sharpe ratio (Lo 2002)
  eb_shrink           empirical-Bayes shrinkage of each challenger's Sharpe toward its family's (random effects,
                      DerSimonian-Laird), families toward the whole arena: a short or lucky record moves little
  null_pvalues        p-values against the murlocs (an empirical null), with a generalized Pareto tail where the
                      murlocs run out (Knijnenburg et al. 2009)
  bh                  Benjamini-Hochberg false discovery rate control (1995)
  deflated_sharpe     the probability a Sharpe ratio beats the best of N lucky tries (Bailey & Lopez de Prado 2014)
  effective_trials    how many independent strategies a set of correlated ones amounts to (participation ratio)
  pbo_cscv            probability of backtest overfitting by combinatorially symmetric cross-validation
                      (Bailey, Borwein, Lopez de Prado & Zhu 2017), over days or over markets
  nsga_order          NSGA-II: non-dominated fronts, crowding distance (Deb et al. 2002)
  series_stats        a daily series' mean, moderated deviation (Smyth 2004) and HAC (Newey & West 1987) variance
  dl_pool             random-effects pooling across houses and periods (DerSimonian & Laird 1986; I^2, Higgins &
                      Thompson 2002)
  betting_e / ebh     anytime-valid e-values by betting (Shafer 2021; Waudby-Smith & Ramdas 2024) and e-BH (Wang &
                      Ramdas 2022): promotion stays valid however often anyone looks
  storey_pi0 / bsw    the share of null strategies (Storey 2002) and of skilled and unskilled ones (Barras, Scaillet &
                      Wermers 2010)
  placebo_band        twins against twins: what a headline number looks like when nothing has an edge
  min_trl, haircut    minimum track record length (Bailey & Lopez de Prado 2012); Harvey & Liu (2015) haircuts
  spa                 Hansen's (2005) test for superior predictive ability with the stationary bootstrap
"""

from __future__ import annotations

import math
from itertools import combinations

import numpy as np

EULER = 0.5772156649015329


def norm_cdf(x):
    return 0.5 * (1 + np.vectorize(math.erf)(np.asarray(x, dtype=float) / math.sqrt(2)))


def norm_sf(x):
    return 0.5 * np.vectorize(math.erfc)(np.asarray(x, dtype=float) / math.sqrt(2))


def norm_ppf(p: float) -> float:
    """Inverse normal CDF (Acklam's rational approximation, |error| < 1.2e-9)."""
    if p <= 0:
        return -math.inf
    if p >= 1:
        return math.inf
    a = [-3.969683028665376e+01, 2.209460984245205e+02, -2.759285104469687e+02, 1.383577518672690e+02,
         -3.066479806614716e+01, 2.506628277459239e+00]
    b = [-5.447609879822406e+01, 1.615858368580409e+02, -1.556989798598866e+02, 6.680131188771972e+01,
         -1.328068155288572e+01]
    c = [-7.784894002430293e-03, -3.223964580411365e-01, -2.400758277161838e+00, -2.549732539343734e+00,
         4.374664141464968e+00, 2.938163982698783e+00]
    d = [7.784695709041462e-03, 3.224671290700398e-01, 2.445134137142996e+00, 3.754408661907416e+00]
    lo, hi = 0.02425, 1 - 0.02425
    if p < lo:
        q = math.sqrt(-2 * math.log(p))
        return (((((c[0] * q + c[1]) * q + c[2]) * q + c[3]) * q + c[4]) * q + c[5]) / ((((d[0] * q + d[1]) * q + d[2]) * q + d[3]) * q + 1)
    if p > hi:
        q = math.sqrt(-2 * math.log(1 - p))
        return -(((((c[0] * q + c[1]) * q + c[2]) * q + c[3]) * q + c[4]) * q + c[5]) / ((((d[0] * q + d[1]) * q + d[2]) * q + d[3]) * q + 1)
    q = p - 0.5
    r = q * q
    return (((((a[0] * r + a[1]) * r + a[2]) * r + a[3]) * r + a[4]) * r + a[5]) * q / \
        (((((b[0] * r + b[1]) * r + b[2]) * r + b[3]) * r + b[4]) * r + 1)


# ------------------------------------------------------------------ how much a record says
def sharpe_var(sr: float, n: float) -> float:
    """Sampling variance of a per-day Sharpe ratio estimated from n daily returns (Lo 2002, iid)."""
    return (1 + 0.5 * sr * sr) / max(float(n), 1.0)


def _dl(est: np.ndarray, var: np.ndarray) -> tuple[float, float, float]:
    """DerSimonian-Laird random effects: (mean, between-variance tau^2, variance of the mean)."""
    w = 1 / var
    mu_fe = float(np.sum(w * est) / np.sum(w))
    k = len(est)
    if k < 2:
        return mu_fe, 0.0, float(1 / np.sum(w))
    q = float(np.sum(w * (est - mu_fe) ** 2))
    c = float(np.sum(w) - np.sum(w * w) / np.sum(w))
    tau2 = max(0.0, (q - (k - 1)) / c) if c > 0 else 0.0
    wr = 1 / (var + tau2)
    mu = float(np.sum(wr * est) / np.sum(wr))
    return mu, tau2, float(1 / np.sum(wr))


def eb_shrink(est: dict, var: dict, family: dict, min_family: int = 5) -> dict:
    """Empirical-Bayes posterior of each challenger's true daily Sharpe: {id: (mean, sd, weight on its own record)}.

    Two levels: a challenger's record is shrunk toward its family's mean by how noisy the record is against how much
    the family's members truly differ (tau^2), and each family's mean toward the arena's (families with few members
    borrow more). Records with more days, more houses and more trades have a smaller variance and move less."""
    ids = [i for i in est if i in var and var[i] > 0 and np.isfinite(est[i])]
    if not ids:
        return {}
    e = np.array([est[i] for i in ids], dtype=float)
    v = np.array([var[i] for i in ids], dtype=float)
    mu_all, tau_all, _ = _dl(e, v)
    fams: dict[str, list[int]] = {}
    for k, i in enumerate(ids):
        fams.setdefault(family.get(i, ""), []).append(k)
    fam_stats = {}
    for f, ks in fams.items():
        ks = np.array(ks)
        mu_f, tau_f, var_mu = _dl(e[ks], v[ks])
        # the family's mean is itself an estimate: shrink it toward the arena's (between-family spread tau_all)
        if len(ks) < min_family:
            tau_f = tau_all
        b = tau_all / (tau_all + var_mu) if (tau_all + var_mu) > 0 else 0.0
        mu_f = mu_all + b * (mu_f - mu_all)
        fam_stats[f] = (mu_f, tau_f, (1 - b) ** 2 * var_mu + b * var_mu)
    out = {}
    for k, i in enumerate(ids):
        mu_f, tau_f, var_f = fam_stats[family.get(i, "")]
        b = tau_f / (tau_f + v[k]) if (tau_f + v[k]) > 0 else 0.0
        mean = mu_f + b * (e[k] - mu_f)
        sd = math.sqrt(max(b * v[k] + (1 - b) ** 2 * var_f, 0.0))
        out[i] = (float(mean), float(sd), float(b))
    return out


# ------------------------------------------------------------------ luck
def _gpd_sf(y: np.ndarray, exc: np.ndarray) -> np.ndarray | None:
    """Survival function of a generalized Pareto fitted to the exceedances (probability-weighted moments,
    Hosking & Wallis 1987); None when the fit fails."""
    exc = np.sort(exc)
    n = len(exc)
    if n < 10:
        return None
    a0 = float(np.mean(exc))
    a1 = float(np.sum(exc * (n - np.arange(1, n + 1)) / (n - 1)) / n)
    den = a0 - 2 * a1
    if den <= 0 or a0 <= 0:
        return None
    sigma = 2 * a0 * a1 / den
    k = a0 / den - 2
    if sigma <= 0:
        return None
    y = np.maximum(y, 0)
    if abs(k) < 1e-6:
        return np.exp(-y / sigma)
    base = 1 - k * y / sigma
    with np.errstate(invalid="ignore", divide="ignore"):
        s = np.where(base > 0, np.power(np.clip(base, 0, None), 1 / k), 0.0)
    return s


def null_pvalues(x, null, min_exceed: int = 10, tail: float = 0.1, min_tail: int = 30) -> np.ndarray:
    """One-sided p-values of x against a null sample (the murlocs): the share of murlocs at least as good, and where
    fewer than `min_exceed` are, a generalized Pareto tail fitted to the murlocs' top `tail` (so a challenger far
    beyond every murloc gets a small but finite p-value instead of 1/(N+1)). The tail is only fitted on at least
    `min_tail` exceedances (Knijnenburg et al. fit hundreds); with fewer, the plain share stands, floor 1/(N+1)."""
    x = np.asarray(x, dtype=float)
    nul = np.sort(np.asarray([v for v in null if v is not None and np.isfinite(v)], dtype=float))
    N = len(nul)
    out = np.full(len(x), np.nan)
    if N < 20:
        return out
    counts = N - np.searchsorted(nul, x, side="left")
    p_emp = (1 + counts) / (1 + N)
    if N * tail < min_tail:
        out[:] = p_emp
        return out
    u = float(np.quantile(nul, 1 - tail))
    exc = nul[nul > u] - u
    sf = _gpd_sf(x - u, exc)
    if sf is None:
        med = float(np.median(nul))
        s = float(np.median(np.abs(nul - med))) * 1.4826 or float(np.std(nul)) or 1.0
        p_tail = norm_sf((x - med) / s)
    else:
        p_tail = (len(exc) / N) * sf
    use_tail = (counts < min_exceed) & (x > u)
    out = np.where(use_tail, np.clip(p_tail, 1e-12, 1.0), p_emp)
    return out


def bh(p, q: float = 0.1) -> np.ndarray:
    """Benjamini-Hochberg: which hypotheses are discoveries at false discovery rate q."""
    p = np.asarray(p, dtype=float)
    m = int(np.sum(~np.isnan(p)))
    out = np.zeros(len(p), dtype=bool)
    if m == 0:
        return out
    idx = np.where(~np.isnan(p))[0]
    order = idx[np.argsort(p[idx], kind="stable")]
    th = q * np.arange(1, m + 1) / m
    below = p[order] <= th
    if below.any():
        k = int(np.max(np.where(below)[0]))
        out[order[: k + 1]] = True
    return out


def expected_max_sr(var_sr: float, n_trials: float) -> float:
    """The best Sharpe ratio N lucky strategies would show (Bailey & Lopez de Prado 2014, eq. for SR0)."""
    n = float(n_trials)
    if n <= 1 or var_sr <= 0:
        return 0.0
    return math.sqrt(var_sr) * ((1 - EULER) * norm_ppf(1 - 1 / n) + EULER * norm_ppf(1 - 1 / (n * math.e)))


def deflated_sharpe(r: np.ndarray, sr0: float) -> float:
    """Probability that the true Sharpe of returns r exceeds sr0 (the probabilistic Sharpe ratio at the deflated
    benchmark), with the skew and fat tails of the record taken into account."""
    r = np.asarray(r, dtype=float)
    r = r[np.isfinite(r)]
    t = len(r)
    if t < 5:
        return float("nan")
    sd = float(np.std(r, ddof=1))
    if sd <= 1e-12:
        return float("nan")
    sr = float(np.mean(r)) / sd
    z = (r - r.mean()) / r.std()
    g3 = float(np.mean(z ** 3))
    g4 = float(np.mean(z ** 4))
    den = 1 - g3 * sr + (g4 - 1) / 4 * sr * sr
    if den <= 0:
        den = 1e-6
    return float(norm_cdf((sr - sr0) * math.sqrt(t - 1) / math.sqrt(den)))


def effective_trials(R: np.ndarray) -> float:
    """Days x strategies returns -> how many independent strategies they amount to: (sum of the correlation
    matrix's eigenvalues)^2 / sum of their squares (1 when all move together, N when none do)."""
    R = np.asarray(R, dtype=float)
    if R.ndim != 2 or R.shape[1] < 2 or R.shape[0] < 3:
        return float(R.shape[1] if R.ndim == 2 else 1)
    sd = R.std(axis=0)
    keep = sd > 1e-12
    R = R[:, keep]
    if R.shape[1] < 2:
        return 1.0
    C = np.corrcoef(R, rowvar=False)
    C = np.nan_to_num(C)
    ev = np.linalg.eigvalsh(C)
    ev = np.clip(ev, 0, None)
    s2 = float(np.sum(ev ** 2))
    return float(np.sum(ev) ** 2 / s2) if s2 > 0 else 1.0


# ------------------------------------------------------------------ overfitting
def _sharpe_cols(M: np.ndarray) -> np.ndarray:
    mu = np.nanmean(M, axis=0)
    sd = np.nanstd(M, axis=0)
    return mu / np.maximum(sd, 1e-4)


def pbo_cscv(M: np.ndarray, S: int = 8) -> dict | None:
    """Probability of backtest overfitting over days. M: days x strategies of daily returns. The days are cut into
    S blocks; for every way of picking half of them as the "past", the strategy that looked best there is ranked on
    the other half. PBO = the share of splits where it lands in the bottom half."""
    M = np.asarray(M, dtype=float)
    T, N = M.shape
    if N < 10 or T < S * 2:
        return None
    S = S - (S % 2)
    blocks = np.array_split(np.arange(T), S)
    lam, oos_best, oos_med = [], [], []
    for comb in combinations(range(S), S // 2):
        ins = np.concatenate([blocks[i] for i in comb])
        out = np.concatenate([blocks[i] for i in range(S) if i not in comb])
        a, b = _sharpe_cols(M[ins]), _sharpe_cols(M[out])
        best = int(np.nanargmax(a))
        rank = float(np.sum(b < b[best]) + 0.5 * np.sum(b == b[best]))   # mid-rank among N
        w = rank / N
        w = min(max(w, 0.5 / N), 1 - 0.5 / N)
        lam.append(math.log(w / (1 - w)))
        oos_best.append(float(b[best]))
        oos_med.append(float(np.nanmedian(b)))
    lam = np.array(lam)
    return {"pbo": round(float(np.mean(lam <= 0)), 3), "splits": len(lam), "logit_median": round(float(np.median(lam)), 3),
            "best_oos": round(float(np.median(oos_best)), 4), "median_oos": round(float(np.median(oos_med)), 4),
            "n": int(N), "days": int(T)}


def pbo_cells(P: np.ndarray, rng: np.random.Generator, splits: int = 200) -> dict | None:
    """Probability of backtest overfitting over markets: P is cells x strategies of per-cell Sharpe (0 where idle).
    Each split takes half the cells as the "past"; the best there is ranked on the other half."""
    P = np.nan_to_num(np.asarray(P, dtype=float))
    C, N = P.shape
    if C < 4 or N < 10:
        return None
    lam = []
    half = C // 2
    for _ in range(splits):
        perm = rng.permutation(C)
        a, b = P[perm[:half]].mean(axis=0), P[perm[half:]].mean(axis=0)
        best = int(np.argmax(a))
        rank = float(np.sum(b < b[best]) + 0.5 * np.sum(b == b[best]))
        w = min(max(rank / N, 0.5 / N), 1 - 0.5 / N)
        lam.append(math.log(w / (1 - w)))
    lam = np.array(lam)
    return {"pbo": round(float(np.mean(lam <= 0)), 3), "splits": int(splits), "logit_median": round(float(np.median(lam)), 3),
            "n": int(N), "cells": int(C)}


# ------------------------------------------------------------------ several goals at once
def nondominated_fronts(F: np.ndarray) -> list[np.ndarray]:
    """Fronts of non-dominated points (all objectives maximized). Front 0 is dominated by nobody."""
    F = np.asarray(F, dtype=float)
    n = len(F)
    if n == 0:
        return []
    ge = np.all(F[:, None, :] >= F[None, :, :], axis=2)
    gt = np.any(F[:, None, :] > F[None, :, :], axis=2)
    dom = ge & gt                        # dom[i, j]: i dominates j
    count = dom.sum(axis=0)              # how many dominate j
    fronts = []
    left = np.ones(n, dtype=bool)
    while left.any():
        cur = np.where(left & (count == 0))[0]
        if not len(cur):                 # numerical safety
            cur = np.where(left)[0]
        fronts.append(cur)
        left[cur] = False
        count = count - dom[cur].sum(axis=0)
        count[~left] = -1
    return fronts


def crowding(F: np.ndarray, idx: np.ndarray) -> np.ndarray:
    """Crowding distance of the points idx within their front (boundary points: infinite)."""
    F = np.asarray(F, dtype=float)[idx]
    n, m = F.shape
    d = np.zeros(n)
    if n <= 2:
        return np.full(n, np.inf)
    for j in range(m):
        o = np.argsort(F[:, j], kind="stable")
        lo, hi = F[o[0], j], F[o[-1], j]
        d[o[0]] = d[o[-1]] = np.inf
        if hi - lo <= 0:
            continue
        d[o[1:-1]] += (F[o[2:], j] - F[o[:-2], j]) / (hi - lo)
    return d


def nsga_order(F: np.ndarray, tiebreak: np.ndarray | None = None) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Indices best first (front, then crowding, then the tiebreak), with each point's front and crowding."""
    F = np.asarray(F, dtype=float)
    n = len(F)
    front = np.zeros(n, dtype=int)
    crowd = np.zeros(n)
    for k, fr in enumerate(nondominated_fronts(F)):
        front[fr] = k
        crowd[fr] = crowding(F, fr)
    tb = np.zeros(n) if tiebreak is None else np.asarray(tiebreak, dtype=float)
    cr = np.where(np.isinf(crowd), 1e9, crowd)
    order = np.lexsort((np.arange(n), -tb, -cr, front))
    return order, front, crowd


# ------------------------------------------------------------------ daily series
def nw_var(x: np.ndarray, lags: int = 4) -> float:
    """Newey-West long-run variance of x (Bartlett weights): the variance of sqrt(n) x mean under autocorrelation."""
    x = np.asarray(x, dtype=float)
    n = len(x)
    if n < 2:
        return 0.0
    d = x - x.mean()
    v = float(d @ d) / n
    for l in range(1, min(lags, n - 1) + 1):
        v += 2 * (1 - l / (lags + 1)) * float(d[l:] @ d[:-l]) / n
    return max(v, 0.0)


def series_stats(x, s0: float | None = None, d0: float = 6.0, lags: int = 4, sd_floor: float = 0.002) -> dict | None:
    """A daily series: n, mean, its moderated deviation (the record's own variance pulled toward s0 with d0 prior
    degrees of freedom), the per-day Sharpe on that deviation, the variance of that Sharpe (Lo's iid formula
    inflated by the autocorrelation the HAC variance finds), and the HAC t-statistic of the mean."""
    x = np.asarray([v for v in x if v is not None and np.isfinite(v)], dtype=float)
    n = len(x)
    if n < 3:
        return None
    mu = float(x.mean())
    s2 = float(x.var(ddof=1))
    if s0 is not None and s0 > 0:
        s2m = (d0 * s0 * s0 + (n - 1) * s2) / (d0 + n - 1)
    else:
        s2m = s2
    sd = max(math.sqrt(max(s2m, 0.0)), sd_floor)
    sr = mu / sd
    lr = nw_var(x, lags)
    infl = max(1.0, lr / s2) if s2 > 0 else 1.0
    v = sharpe_var(sr, n) * infl
    t = mu / math.sqrt(max(lr, sd_floor ** 2) / n)
    return {"n": n, "mean": mu, "sd": sd, "sr": sr, "var": v, "t": t}


def dl_pool(est, var) -> dict | None:
    """Random-effects pooled estimate across units (houses, periods): mean, its variance, the between-unit variance
    tau^2 and I^2 (the share of the spread that is real heterogeneity, not noise)."""
    est = np.asarray(est, dtype=float)
    var = np.asarray(var, dtype=float)
    ok = np.isfinite(est) & np.isfinite(var) & (var > 0)
    est, var = est[ok], var[ok]
    k = len(est)
    if k == 0:
        return None
    w = 1 / var
    mu_fe = float(np.sum(w * est) / np.sum(w))
    q = float(np.sum(w * (est - mu_fe) ** 2)) if k > 1 else 0.0
    c = float(np.sum(w) - np.sum(w * w) / np.sum(w)) if k > 1 else 0.0
    tau2 = max(0.0, (q - (k - 1)) / c) if c > 0 else 0.0
    wr = 1 / (var + tau2)
    mu = float(np.sum(wr * est) / np.sum(wr))
    i2 = max(0.0, (q - (k - 1)) / q) if q > 0 else 0.0
    return {"mu": mu, "var": float(1 / np.sum(wr)), "tau2": tau2, "i2": i2, "k": k}


# ------------------------------------------------------------------ anytime-valid promotion
def betting_e(ubar, lam_max: float = 0.5, var_floor: float = 0.05) -> list[float]:
    """Wealth of a bettor betting against "no edge" on daily scores u in [-1, 1] with mean <= 0 under the null.
    The stake lam is chosen from past days only (predictable), so W is a test supermartingale: by Ville's inequality
    the chance it ever reaches 1/alpha without an edge is at most alpha, however often anyone looks."""
    W, out = 1.0, []
    past: list[float] = []
    for u in ubar:
        if u is None or not np.isfinite(u):
            out.append(W)
            continue
        u = float(min(1.0, max(-1.0, u)))
        if len(past) >= 2:
            m = float(np.mean(past))
            v = float(np.var(past, ddof=1))
            lam = min(max(m / max(v, var_floor), 0.0), lam_max)
        else:
            lam = 0.0
        W *= 1 + lam * u
        out.append(W)
        past.append(u)
    return out


def ebh(e, alpha: float = 0.1) -> np.ndarray:
    """e-BH: among K candidates, promote the k* largest e-values, k* = max{k : e_(k) >= K / (alpha k)}. Controls the
    false discovery rate at alpha under any dependence (Wang & Ramdas 2022)."""
    e = np.asarray(e, dtype=float)
    K = len(e)
    out = np.zeros(K, dtype=bool)
    if K == 0:
        return out
    order = np.argsort(-e, kind="stable")
    ks = [k for k in range(1, K + 1) if e[order[k - 1]] >= K / (alpha * k)]
    if ks:
        out[order[: max(ks)]] = True
    return out


# ------------------------------------------------------------------ how many have an edge
def storey_pi0(p, lam: float = 0.5) -> float | None:
    p = np.asarray([x for x in p if x is not None and np.isfinite(x)], dtype=float)
    if len(p) < 10:
        return None
    return float(min(1.0, np.mean(p > lam) / (1 - lam)))


def bsw(p_upper, stat, null_median: float, gam: float = 0.3, pi0: float | None = None) -> dict | None:
    """Barras-Scaillet-Wermers: the shares of challengers with a real edge (pi_plus) and reliably worse than random
    (pi_minus), from one-sided p-values against the twins."""
    p = np.asarray(p_upper, dtype=float)
    st = np.asarray(stat, dtype=float)
    ok = np.isfinite(p) & np.isfinite(st)
    p, st = p[ok], st[ok]
    if len(p) < 10:
        return None
    p2 = 2 * np.minimum(p, 1 - p + 1 / (len(p) + 1))
    pi0 = storey_pi0(p2) if pi0 is None else pi0
    if pi0 is None:
        return None
    plus = max(0.0, float(np.mean((p2 < gam) & (st > null_median))) - pi0 * gam / 2)
    minus = max(0.0, float(np.mean((p2 < gam) & (st < null_median))) - pi0 * gam / 2)
    return {"pi0": round(pi0, 3), "plus": round(plus, 3), "minus": round(minus, 3), "n": int(len(p))}


def placebo_band(null, rng: np.random.Generator, splits: int = 200, q: float = 0.95) -> dict | None:
    """The share of "challengers above the luck line" when the challengers are twins too: half of the placebo
    statistics against the q-quantile of the other half, many times. Its 5-95% range is the luck band of that share."""
    v = np.asarray([x for x in null if x is not None and np.isfinite(x)], dtype=float)
    if len(v) < 20:
        return None
    shares = []
    h = len(v) // 2
    for _ in range(splits):
        perm = rng.permutation(len(v))
        a, b = v[perm[:h]], v[perm[h:]]
        shares.append(float(np.mean(a > np.quantile(b, q))))
    sh = np.array(shares)
    return {"p05": round(float(np.quantile(sh, 0.05)), 3), "p50": round(float(np.median(sh)), 3),
            "p95": round(float(np.quantile(sh, 0.95)), 3)}


def min_trl(sr: float, g3: float = 0.0, g4: float = 3.0, bar: float = 0.0, z: float = 1.6448536) -> float | None:
    """Days of record needed to tell this per-day Sharpe from `bar` at 95% (None: it isn't above the bar)."""
    if sr is None or not np.isfinite(sr) or sr <= bar:
        return None
    return float(1 + (1 - g3 * sr + (g4 - 1) / 4 * sr * sr) * (z / (sr - bar)) ** 2)


def haircut(t: float, n_tests: int) -> tuple[float, float]:
    """Harvey-Liu (2015) Bonferroni haircut: the t-statistic left after counting every strategy tried, and the share
    of the original lost."""
    if t is None or not np.isfinite(t) or t <= 0 or n_tests < 1:
        return 0.0, 1.0
    p1 = float(norm_sf(t))
    p_adj = min(1.0, p1 * n_tests)
    t_adj = max(0.0, norm_ppf(1 - p_adj)) if p_adj < 1 else 0.0
    return t_adj, 1 - t_adj / t


def _stationary_idx(T: int, rng: np.random.Generator, q: float) -> np.ndarray:
    idx = np.empty(T, dtype=int)
    idx[0] = rng.integers(T)
    starts = rng.random(T) < q
    fresh = rng.integers(T, size=T)
    for t in range(1, T):
        idx[t] = fresh[t] if starts[t] else (idx[t - 1] + 1) % T
    return idx


def spa(D: np.ndarray, rng: np.random.Generator, B: int = 1000, mean_block: float = 7.0) -> float | None:
    """Hansen's consistent SPA p-value: does the best of K strategies beat the benchmark (D: days x strategies of
    excess over it) after accounting for the search? Stationary bootstrap of whole days (Politis & Romano 1994)."""
    D = np.asarray(D, dtype=float)
    if D.ndim != 2 or D.shape[0] < 20 or D.shape[1] < 1:
        return None
    T, K = D.shape
    dbar = D.mean(axis=0)
    w = np.sqrt(np.maximum(np.array([nw_var(D[:, k]) for k in range(K)]), 1e-12))
    stat = max(0.0, float(np.max(math.sqrt(T) * dbar / w)))
    thr = -math.sqrt(2 * math.log(max(math.log(T), 1.0001)))
    keep = math.sqrt(T) * dbar / w >= thr
    g = np.where(keep, dbar, 0.0)
    q = 1 / mean_block
    cnt = 0
    for _ in range(B):
        idx = _stationary_idx(T, rng, q)
        z = D[idx].mean(axis=0) - g
        tb = max(0.0, float(np.max(math.sqrt(T) * z / w)))
        cnt += tb >= stat
    return float(cnt / B)


def calibrated_pvalues(real, placebo, min_n: int = 20) -> np.ndarray:
    """One-sided p-values of the challengers' statistics against their twins' placebo statistics, with the null's
    centre and spread taken from the bulk of the challengers themselves (Efron's empirical null, 2004): most
    challengers have no edge, so whatever spreads all of them (marks, fills, sizes interacting with what a rule
    picks) is part of luck, not skill. The spread is never narrower than the placebo's; the tail shape is the
    placebo's (with a generalized Pareto tail past its last values when there are enough of them). The price: in a
    season where most challengers share a real edge, the bulk moves with them and fewer stand out (the forward test,
    which needs no null of this kind, still sees it)."""
    r = np.asarray(real, dtype=float)
    pl = np.asarray([x for x in placebo if x is not None and np.isfinite(x)], dtype=float)
    out = np.full(len(r), np.nan)
    ok = np.isfinite(r)
    if ok.sum() < min_n or len(pl) < min_n:
        return out
    q25, q50, q75 = np.quantile(r[ok], [0.25, 0.5, 0.75])
    p25, p50, p75 = np.quantile(pl, [0.25, 0.5, 0.75])
    sd_p = max((p75 - p25) / 1.349, 1e-9)
    scale = max((q75 - q25) / 1.349, sd_p)
    z_null = (pl - p50) / sd_p
    out[ok] = null_pvalues((r[ok] - q50) / scale, z_null)
    return out
    q25 = float(np.quantile(r[ok], 0.25))
    p25, p50, p75 = np.quantile(pl, [0.25, 0.5, 0.75])
    sd_p = max((p75 - p25) / 1.349, 1e-9)
    scale = max((p50 - q25) / 0.6745, sd_p)
    z_null = (pl - p50) / sd_p
    out[ok] = null_pvalues((r[ok] - p50) / scale, z_null)
    return out
