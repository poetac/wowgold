"""Honest grading of a replay ledger (research/swarm/replay/SPEC.md, "Grading").

Neighbouring hours are not new evidence: a 6-hour hold decided at 14:00 shares five hours with the one decided at
15:00, and a score barely moves from one hour to the next. Hundreds of traders are then compared on a handful of
market days, so the best of them is partly the luckiest. Everything here is built against those two ways of being
fooled, with numpy, pandas and the standard library only.

Per trader (`trader_summary`):
- the plain numbers: decisions, fills, pnl, pnl per gold-hour of capital, hit rate, median ret, worst drawdown on
  the pnl path by exit hour, the ranking ic of `score` against an outcome column (the harness's `y`) when present;
- the trader's hourly pnl series: every hour of the window (decision hour t; an hour without a decision is 0), summed
  over houses. Its **integrated autocorrelation time** tau (Geyer's initial positive sequence, made monotone) says how
  many hours one independent reading is worth (the larger of the reading on the pnl and on its ranks: a few huge
  trades hide the overlap from the plain reading); **n_eff** = hours with a decision / tau, the spec's reading;
- a **block bootstrap** of the mean hourly pnl over market days, and a two-stage one over (day, house): days drawn
  with replacement, then houses within each drawn day. Days are treated as independent; the measured 24-hour
  autocorrelation (about 0.3) says they are not quite, so the range is a little too narrow, never too wide.

Across traders:
- `block_matrix`: performance per (market day x house group) block per trader (pnl summed, 0 where idle).
- `cpcv_paths`: combinatorial purged cross-validation (Lopez de Prado). The "fit" is choosing the best trader (or the
  top k) on the train blocks; it is measured on the test blocks. Every block within `purge_days` of a test block's
  day is dropped from training (by default in every house group: the same day on another house shares its server-
  wide moves). Returns each split's choice and out-of-sample result, the rebuilt backtest paths, and a purged PBO.
- `pbo`: probability of backtest overfitting by CSCV (Bailey, Borwein, Lopez de Prado, Zhu 2015) on any
  blocks x traders matrix: the logit of the out-of-sample relative rank of the in-sample best; PBO = share <= 0; the
  degradation slope of out-of-sample on in-sample performance of the chosen one.
- `deflated_sharpe`: Bailey and Lopez de Prado (2014). `deflate_best` applies it to the best trader with n_obs = its
  effective readings (hours / tau), never raw hours. With null traders, the variance behind SR0 is theirs
  (`null_sr_var`), not the candidates' spread.
- `max_null_bar`: assumption-light alternative: the 95th percentile of the best of N null traders' scores.
- `promotion_report`: all of it in one table and a few plain lines, side by side; each candidate against the null
  traders of its own side and HOLD (the nearest hold when its own has none). Beside the promotion tests, never part of
  them (round 3): `dsr_daily`, the deflated score on daily bars (market-day pnl sums, n_obs = days, SR0 from the
  nulls' daily Sharpes; a power study on planted markets found the hourly hurdle about twice the textbook one,
  because the nulls' hours overlap more than a candidate's), and `capital_hour` against `null_capital_hour` (copper
  deployed per hour with a decision: the null bar and PBO do not filter a trader that simply spends less).

Units: pnl in copper; "hourly" means per hour of the window, all houses together.
"""

from __future__ import annotations

import math
from itertools import combinations
from statistics import NormalDist

import numpy as np
import pandas as pd

EULER_GAMMA = 0.5772156649015329
_N = NormalDist()
GOLD = 10_000            # copper per gold


# ---------------------------------------------------------------------------------------------------------------
# small pieces

def market_day(t) -> np.ndarray:
    """The market day (it starts 10:00 UTC) of a harness hour, as an integer: 0 = the day starting 2026-11-01 10:00."""
    return np.floor((np.asarray(t, dtype=float) - 10) / 24).astype(np.int64)


def day_label(d: int) -> str:
    return (pd.Timestamp("2026-11-01") + pd.Timedelta(days=int(d))).strftime("%Y-%m-%d")


def _clean(ledger: pd.DataFrame, window=None) -> pd.DataFrame:
    """The rows that count: settled (not `open`), inside the window [t0, t1) of decision hours; pnl NaN -> 0."""
    d = ledger
    if "status" in d:
        d = d[d["status"].astype(str) != "open"]
    if window is not None:
        t0, t1 = window
        d = d[(d["t"] >= t0) & (d["t"] < t1)]
    d = d.copy()
    d["pnl"] = pd.to_numeric(d["pnl"], errors="coerce").fillna(0.0).astype(float)
    d["t"] = d["t"].astype(np.int64)
    return d


def _hours(d: pd.DataFrame, window=None) -> np.ndarray:
    if window is not None:
        return np.arange(int(window[0]), int(window[1]), dtype=np.int64)
    if d.empty:
        return np.zeros(0, dtype=np.int64)
    return np.arange(int(d["t"].min()), int(d["t"].max()) + 1, dtype=np.int64)


def hourly_matrix(d: pd.DataFrame, hours: np.ndarray) -> pd.DataFrame:
    """Hours x traders: pnl summed over the trader's decisions of that hour (all houses), 0 where none."""
    m = d.groupby(["t", "trader"])["pnl"].sum().unstack("trader")
    return m.reindex(index=hours).fillna(0.0)


def autocorr(x: np.ndarray, max_lag: int | None = None) -> np.ndarray:
    """Sample autocorrelations rho_0..rho_max_lag of each column of x (1-D or hours x series), by FFT."""
    x = np.asarray(x, dtype=float)
    one = x.ndim == 1
    if one:
        x = x[:, None]
    n = x.shape[0]
    max_lag = n - 1 if max_lag is None else min(max_lag, n - 1)
    d = x - x.mean(axis=0)
    size = 1 << (2 * n - 1).bit_length()
    f = np.fft.rfft(d, n=size, axis=0)
    ac = np.fft.irfft(f * np.conj(f), n=size, axis=0)[: max_lag + 1]
    with np.errstate(invalid="ignore", divide="ignore"):
        r = ac / ac[0]
    r[:, ac[0] == 0] = np.nan
    return r[:, 0] if one else r


def integrated_time(x: np.ndarray, max_lag: int | None = None) -> np.ndarray | float:
    """Integrated autocorrelation time tau = 1 + 2 sum rho_k, truncated by Geyer's initial monotone positive
    sequence: pair sums Gamma_m = rho_2m + rho_2m+1 are added while positive and made non-increasing. Clipped to
    tau >= 1 (a series is never counted as more readings than it has hours). NaN for a constant series."""
    x = np.asarray(x, dtype=float)
    one = x.ndim == 1
    n = x.shape[0]
    r = autocorr(x if not one else x[:, None], max_lag=max_lag if max_lag is not None else n - 1)
    out = np.full(r.shape[1], np.nan)
    for j in range(r.shape[1]):
        rho = r[:, j]
        if not np.isfinite(rho[0]):
            continue
        m = len(rho) // 2
        g = rho[0: 2 * m: 2] + rho[1: 2 * m: 2]
        if len(g) == 0:
            out[j] = 1.0
            continue
        neg = np.flatnonzero(~(g > 0))
        g = g[: neg[0]] if len(neg) else g
        g = np.minimum.accumulate(g) if len(g) else g
        out[j] = max(1.0, -1.0 + 2.0 * float(g.sum())) if len(g) else 1.0
    return float(out[0]) if one else out


def _spearman_groups(d: pd.DataFrame, keys: list[str], s: str, y: str, min_group: int) -> pd.DataFrame:
    """Spearman of s against y within each group of `keys` with min_group rows or more."""
    f = d.dropna(subset=[s, y])
    f = f[f.groupby(keys)[s].transform("size") >= min_group]
    if f.empty:
        return pd.DataFrame(columns=keys + ["ic"])
    g = f.groupby(keys)
    rs, ry = g[s].rank(), g[y].rank()
    k = [f[c] for c in keys]
    rs, ry = rs - rs.groupby(k).transform("mean"), ry - ry.groupby(k).transform("mean")
    num = (rs * ry).groupby(k).sum()
    den = np.sqrt((rs * rs).groupby(k).sum() * (ry * ry).groupby(k).sum())
    return (num / den.where(den > 0)).dropna().rename("ic").reset_index()


# ---------------------------------------------------------------------------------------------------------------
# per trader

def trader_summary(ledger: pd.DataFrame, window=None, outcome: str = "y", min_group: int = 5, boot: int = 2000,
                   ci: float = 0.90, seed: int = 0) -> pd.DataFrame:
    """One row per trader (see the module docstring). `window`: (t0, t1) decision hours, else the ledger's span.
    `ic` is the harness's reading on the trader's own decisions: Spearman of score against `outcome` per
    (house, hour) with `min_group` rows or more, averaged over the houses of an hour, then over hours."""
    d = _clean(ledger, window)
    hours = _hours(d, window)
    traders = sorted(d["trader"].unique())
    if not traders:
        return pd.DataFrame()
    g = d.groupby("trader")
    out = pd.DataFrame(index=pd.Index(traders, name="trader"))
    out["n_decisions"] = g.size()
    qf = pd.to_numeric(d.get("qty_filled", pd.Series(1.0, index=d.index)), errors="coerce").fillna(0.0)
    filled = qf > 0
    out["n_filled"] = filled.groupby(d["trader"]).sum().reindex(out.index).fillna(0).astype(int)
    out["pnl"] = g["pnl"].sum()

    # capital: cost x hours held, in gold-hours
    if {"px_fill", "t_exit", "t_fill"} <= set(d.columns):
        cost = qf * pd.to_numeric(d["px_fill"], errors="coerce").fillna(0.0)
        held = (pd.to_numeric(d["t_exit"], errors="coerce") - pd.to_numeric(d["t_fill"], errors="coerce")).clip(lower=1)
        gh = (cost * held.fillna(0) / GOLD).groupby(d["trader"]).sum()
        out["gold_hours"] = gh
        out["pnl_per_gold_hour"] = out["pnl"] / gh.where(gh > 0)
    fd = d[filled]
    out["hit_rate"] = (fd["pnl"] > 0).groupby(fd["trader"]).mean()
    if "ret" in d:
        out["median_ret"] = pd.to_numeric(fd["ret"], errors="coerce").groupby(fd["trader"]).median()

    # worst drawdown on the realized path (pnl booked at t_exit)
    tx = pd.to_numeric(d["t_exit"], errors="coerce").fillna(d["t"]) if "t_exit" in d else d["t"]
    path = d.assign(tx=tx).groupby(["trader", "tx"])["pnl"].sum().groupby(level=0).cumsum()
    peak = path.groupby(level=0).cummax().clip(lower=0)
    out["max_drawdown"] = (peak - path).groupby(level=0).max()

    if outcome in d and "score" in d:
        ic = _spearman_groups(d, ["trader", "house", "t"], "score", outcome, min_group)
        if len(ic):
            per_t = ic.groupby(["trader", "t"])["ic"].mean()
            out["ic"] = per_t.groupby(level=0).mean()
            out["ic_hours"] = per_t.groupby(level=0).size()

    # the hourly series: overlap and effective readings
    H = hourly_matrix(d, hours).reindex(columns=traders, fill_value=0.0)
    X = H.to_numpy()
    n = X.shape[0]
    active = d.groupby("trader")["t"].nunique().reindex(traders)
    # one huge trade makes a series look white (its square swamps every lag's sum), so tau is also read on the
    # hours' ranks, and the larger of the two counts (red team, Dec 6: on the dev replay a handful of outsized
    # trades read tau about 1 where the ranks read 2 to 7)
    tau_raw = integrated_time(X) if n >= 4 else np.full(len(traders), np.nan)
    tau_rank = integrated_time(pd.DataFrame(X).rank().to_numpy()) if n >= 4 else np.full(len(traders), np.nan)
    tau = np.fmax(tau_raw, tau_rank)
    out["tau_raw"] = tau_raw
    out["hours"] = n
    out["active_hours"] = active.to_numpy()
    out["mean_hourly"] = X.mean(axis=0)
    sd = X.std(axis=0, ddof=1) if n > 1 else np.full(len(traders), np.nan)
    out["sd_hourly"] = sd
    out["tau"] = tau
    out["n_eff"] = active.to_numpy() / tau                    # the spec's reading: hours with a decision / overlap
    out["n_eff_grid"] = n / tau                                # the same series' readings, all hours (used by the t)
    with np.errstate(invalid="ignore", divide="ignore"):
        out["sr_hourly"] = out["mean_hourly"] / out["sd_hourly"].where(out["sd_hourly"] > 0)
        out["t_eff"] = out["sr_hourly"] * np.sqrt(out["n_eff_grid"])
    if n >= 3:
        x = X - X.mean(axis=0)
        out["skew"] = (x ** 3).mean(axis=0) / np.where(sd > 0, sd, np.nan) ** 3
        out["kurt"] = (x ** 4).mean(axis=0) / np.where(sd > 0, sd, np.nan) ** 4

    # daily bars (round 3, a power study on planted markets: the hourly deflated score's luck spread comes from the
    # nulls' hourly Sharpes, whose hours overlap more than a candidate's; on daily bars both overlap alike): pnl summed
    # per market day of the window, 0 where idle; Sharpe on days, its moments, the number of days
    if len(hours):
        days = np.unique(market_day(hours))
        Dm = (d.assign(day=market_day(d["t"].to_numpy())).groupby(["day", "trader"])["pnl"].sum()
              .unstack("trader").reindex(index=days, columns=traders).fillna(0.0).to_numpy())
        nd = Dm.shape[0]
        sdd = Dm.std(axis=0, ddof=1) if nd > 1 else np.full(len(traders), np.nan)
        out["n_days"] = nd
        with np.errstate(invalid="ignore", divide="ignore"):
            out["sr_daily"] = Dm.mean(axis=0) / np.where(sdd > 0, sdd, np.nan)
            xd = Dm - Dm.mean(axis=0)
            out["skew_daily"] = (xd ** 3).mean(axis=0) / np.where(sdd > 0, sdd, np.nan) ** 3
            out["kurt_daily"] = (xd ** 4).mean(axis=0) / np.where(sdd > 0, sdd, np.nan) ** 4

    # capital use (round 3: the null bar and PBO do not filter a trader that simply spends less of its capital, as
    # friction scales with it): mean copper deployed (units filled x copper a unit) per hour with a decision
    if {"qty_filled", "px_fill"} <= set(d.columns):
        dep = (qf * pd.to_numeric(d["px_fill"], errors="coerce").fillna(0.0)).abs()
        out["capital_hour"] = dep.groupby(d["trader"]).sum().reindex(out.index) / out["active_hours"]

    # the HOLD: hours from the fill to the exit decision (the median over filled rows), else the NAME's "-<h>h" end
    hold = pd.Series(np.nan, index=out.index)
    if {"t_exit", "t_fill"} <= set(d.columns):
        h = pd.to_numeric(d["t_exit"], errors="coerce") - pd.to_numeric(d["t_fill"], errors="coerce")
        hold = h.groupby(d["trader"]).median().reindex(out.index)
    by_name = pd.Series(out.index, index=out.index).astype(str).str.extract(r"-(\d+)h$")[0].astype(float)
    out["hold"] = hold.fillna(by_name)

    lo, hi = _bootstrap(d, hours, traders, boot, ci, seed)
    for k in lo:
        out[f"boot_{k}_lo"], out[f"boot_{k}_hi"] = lo[k], hi[k]
    return out


def _bootstrap(d: pd.DataFrame, hours: np.ndarray, traders: list, boot: int, ci: float, seed: int):
    """Ranges of the mean hourly pnl: market days drawn with replacement ("day"), and days then houses within each
    drawn day ("dayhouse"). All traders share the same draws."""
    if boot <= 0 or not len(hours):
        return {}, {}
    days = np.unique(market_day(hours))
    hpd = pd.Series(market_day(hours)).value_counts().reindex(days).to_numpy(float)
    houses = np.sort(d["house"].unique())
    nd, nh = len(days), len(houses)
    di = np.searchsorted(days, market_day(d["t"].to_numpy()))
    hi_ = np.searchsorted(houses, d["house"].to_numpy())
    ti = pd.Index(traders).get_indexer(d["trader"])
    C = np.zeros((nd * nh, len(traders)))
    np.add.at(C, (di * nh + hi_, ti), d["pnl"].to_numpy(float))
    D = C.reshape(nd, nh, -1).sum(axis=1)
    rng = np.random.default_rng(seed)
    pick = rng.integers(0, nd, size=(boot, nd))
    W = np.zeros((boot, nd))
    np.add.at(W, (np.repeat(np.arange(boot), nd), pick.ravel()), 1.0)
    den = W @ hpd
    a = (1 - ci) / 2
    lo, hi = {}, {}
    s = (W @ D) / den[:, None]
    lo["day"], hi["day"] = np.quantile(s, a, axis=0), np.quantile(s, 1 - a, axis=0)
    hp = rng.integers(0, nh, size=(boot, nd, nh))
    cell = (pick[:, :, None] * nh + hp).reshape(boot, -1)
    W2 = np.zeros((boot, nd * nh))
    np.add.at(W2, (np.repeat(np.arange(boot), nd * nh), cell.ravel()), 1.0)
    s2 = (W2 @ C) / den[:, None]
    lo["dayhouse"], hi["dayhouse"] = np.quantile(s2, a, axis=0), np.quantile(s2, 1 - a, axis=0)
    return lo, hi


# ---------------------------------------------------------------------------------------------------------------
# across traders: blocks, CPCV, PBO

def block_matrix(ledger: pd.DataFrame, window=None, house_groups: dict | None = None,
                 by=("day", "house_group")) -> pd.DataFrame:
    """Blocks x traders: pnl summed per (market day, house group) block (0 where a trader did nothing). Rows are
    every block any trader traded in, sorted by day. `house_groups`: house -> group label (None: each house its own
    group). With by=("day",) a block is a whole market day."""
    d = _clean(ledger, window)
    d["day"] = market_day(d["t"].to_numpy())
    keys = ["day"]
    if "house_group" in by:
        hg = house_groups or {}
        d["house_group"] = d["house"].map(lambda h: hg.get(h, str(h))).astype(str)
        keys.append("house_group")
    m = d.groupby(keys + ["trader"])["pnl"].sum().unstack("trader").fillna(0.0).sort_index()
    return m


def _rank_pct(v: np.ndarray, i: int) -> float:
    """Relative rank of entry i among v, in (0, 1): (average rank) / (N + 1)."""
    r = pd.Series(v).rank(method="average").to_numpy()
    return float(r[i] / (len(v) + 1))


def _perf(M: np.ndarray, rows: np.ndarray, metric: str) -> np.ndarray:
    x = M[rows]
    if metric == "mean":
        return x.mean(axis=0)
    if metric == "sharpe":
        sd = x.std(axis=0, ddof=1) if len(x) > 1 else np.zeros(x.shape[1])
        with np.errstate(invalid="ignore", divide="ignore"):
            return np.where(sd > 0, x.mean(axis=0) / sd, 0.0)
    raise ValueError(f"metric {metric!r}")


def cpcv_paths(ledger: pd.DataFrame | None = None, n_groups: int | None = None, k_test: int = 2, purge_days: int = 1,
               by=("day", "house_group"), house_groups: dict | None = None, top_k: int = 1, metric: str = "mean",
               purge_scope: str = "all", window=None, matrix: pd.DataFrame | None = None, max_splits: int = 5000,
               seed: int = 0) -> dict:
    """Combinatorial purged cross-validation where the fitted thing is the choice of trader.

    Unit blocks are (market day, house group) (`block_matrix`), sorted by day; `n_groups` contiguous groups of them
    (None: every block its own group). Each split tests `k_test` groups. Training uses every other block except
    those within `purge_days` of a test block's day: in every house group (`purge_scope="all"`, default) or only in
    the test block's own group ("group"). On the train blocks the best `top_k` traders by `metric` (mean block pnl,
    or its mean / sd) are chosen; their equal-weight mean block pnl on the test blocks is the out-of-sample result.

    Returns {"blocks", "perf" (blocks x traders), "splits" (one row per split), "paths" (Lopez de Prado's rebuilt
    backtest paths, when every split was run), "pbo_purged", "oos_mean"}."""
    M = matrix if matrix is not None else block_matrix(ledger, window, house_groups, by)
    if M.empty:
        raise ValueError("no blocks")
    traders = np.asarray(M.columns)
    X = M.to_numpy(float)
    idx = M.index.to_frame(index=False)
    if "day" not in idx:
        idx["day"] = np.arange(len(idx))
    day = idx["day"].to_numpy()
    grp_lab = idx["house_group"].to_numpy() if "house_group" in idx else np.zeros(len(idx), dtype=object)
    nb = len(M)
    n_groups = nb if n_groups is None else min(int(n_groups), nb)
    gid = np.empty(nb, dtype=int)
    for g, part in enumerate(np.array_split(np.arange(nb), n_groups)):
        gid[part] = g
    if not 1 <= k_test < n_groups:
        raise ValueError("need 1 <= k_test < n_groups")
    combos = list(combinations(range(n_groups), k_test))
    full = len(combos) <= max_splits
    if not full:
        rng = np.random.default_rng(seed)
        combos = [combos[i] for i in sorted(rng.choice(len(combos), size=max_splits, replace=False))]

    rows = []
    for c in combos:
        test = np.isin(gid, c)
        near = np.zeros(nb, dtype=bool)
        for b in np.flatnonzero(test):
            close = np.abs(day - day[b]) <= purge_days
            near |= close if purge_scope == "all" else (close & (grp_lab == grp_lab[b]))
        train = ~test & ~near
        if not train.any():
            continue
        is_perf = _perf(X, np.flatnonzero(train), metric)
        oos_perf = _perf(X, np.flatnonzero(test), metric)
        order = np.argsort(-is_perf, kind="stable")
        pick = order[:top_k]
        oos_pick = float(X[test][:, pick].mean())
        # relative rank of the chosen (top_k: their mean) among every trader's out-of-sample result
        oos_all = np.append(oos_perf, oos_perf[pick].mean()) if top_k > 1 else oos_perf
        w = _rank_pct(oos_all, len(oos_all) - 1 if top_k > 1 else int(pick[0]))
        rows.append({"test_groups": c, "n_train": int(train.sum()), "n_purged": int((near & ~test).sum()),
                     "n_test": int(test.sum()), "chosen": [str(traders[i]) for i in pick],
                     "is_perf": float(is_perf[pick].mean()), "oos_perf": float(oos_perf[pick].mean()),
                     "oos_block_mean": oos_pick, "oos_median_all": float(np.median(oos_perf)),
                     "oos_rank": w, "logit": float(math.log(w / (1 - w)))})
    splits = pd.DataFrame(rows)
    paths = _paths(splits, X, gid, n_groups, k_test, top_k, traders) if full and len(splits) == len(combos) else None
    blocks = idx.assign(group=gid)
    return {"blocks": blocks, "perf": M, "splits": splits, "paths": paths,
            "pbo_purged": float((splits["logit"] <= 0).mean()) if len(splits) else float("nan"),
            "oos_mean": float(splits["oos_block_mean"].mean()) if len(splits) else float("nan")}


def _paths(splits: pd.DataFrame, X: np.ndarray, gid: np.ndarray, n_groups: int, k_test: int, top_k: int,
           traders: np.ndarray) -> pd.DataFrame:
    """Lopez de Prado's paths: each group is tested in C(N-1, k-1) splits; path j takes, for every group, the j-th
    of those splits' choice and its result on that group. One row per path: mean block pnl over all blocks, and
    the trader chosen for each group."""
    col = {str(t): i for i, t in enumerate(traders)}
    per_group: list[list[int]] = [[] for _ in range(n_groups)]
    for s, c in enumerate(splits["test_groups"]):
        for g in c:
            per_group[g].append(s)
    n_paths = math.comb(n_groups - 1, k_test - 1)
    out = []
    for j in range(n_paths):
        tot, nblk, chosen = 0.0, 0, []
        for g in range(n_groups):
            s = per_group[g][j]
            pick = [col[t] for t in splits.at[s, "chosen"]]
            rows = np.flatnonzero(gid == g)
            tot += float(X[np.ix_(rows, pick)].mean(axis=1).sum())
            nblk += len(rows)
            chosen.append("+".join(splits.at[s, "chosen"]))
        out.append({"path": j, "oos_block_mean": tot / nblk, "chosen_by_group": chosen})
    return pd.DataFrame(out)


def pbo(perf_matrix, n_splits: int | None = None, metric: str = "mean", max_combos: int = 5000, seed: int = 0) -> dict:
    """Probability of backtest overfitting by CSCV (Bailey, Borwein, Lopez de Prado, Zhu 2015).

    `perf_matrix`: observations (rows, in time order: blocks or hours) x trials (columns). Rows are cut into
    `n_splits` (even; default the largest even number <= min(rows, 16)) contiguous parts; for every half of the parts
    as in-sample, the in-sample best trial's relative rank w out of sample gives logit = log(w / (1 - w)).
    PBO = share of logit <= 0 (0.5 or more: the selection learned nothing). Also the slope of out-of-sample on
    in-sample performance of the chosen trial (degradation; near 0 or below: in-sample performance says nothing),
    and the share of splits where the chosen trial lost money out of sample. No purge between parts: use
    `cpcv_paths(...)["pbo_purged"]` when the rows overlap in time."""
    M = np.asarray(perf_matrix, dtype=float)
    T, N = M.shape
    S = n_splits if n_splits is not None else min(T, 16) // 2 * 2
    if S < 2 or S % 2 or S > T:
        raise ValueError(f"n_splits must be even, 2..{T}")
    parts = np.array_split(np.arange(T), S)
    combos = list(combinations(range(S), S // 2))
    if len(combos) > max_combos:
        rng = np.random.default_rng(seed)
        combos = [combos[i] for i in rng.choice(len(combos), size=max_combos, replace=False)]
    logits, is_best, oos_best = [], [], []
    for c in combos:
        ins = np.concatenate([parts[i] for i in c])
        oos = np.concatenate([parts[i] for i in range(S) if i not in c])
        p_is, p_oos = _perf(M, ins, metric), _perf(M, oos, metric)
        n_star = int(np.argmax(p_is))
        w = _rank_pct(p_oos, n_star)
        logits.append(math.log(w / (1 - w)))
        is_best.append(p_is[n_star])
        oos_best.append(p_oos[n_star])
    logits, is_best, oos_best = map(np.asarray, (logits, is_best, oos_best))
    slope = float(np.polyfit(is_best, oos_best, 1)[0]) if len(is_best) > 2 and np.ptp(is_best) > 0 else float("nan")
    return {"pbo": float((logits <= 0).mean()), "logits": logits, "n_splits": S, "combos": len(combos),
            "degradation_slope": slope, "p_oos_loss": float((oos_best < 0).mean()),
            "is_best": is_best, "oos_best": oos_best}


# ---------------------------------------------------------------------------------------------------------------
# deflated score and the max-of-nulls bar

def expected_max_sr(n_trials: float, sr_var_across_trials: float) -> float:
    """SR0: the expected best Sharpe of n_trials trials that know nothing, given the variance of their Sharpes."""
    n = max(float(n_trials), 1.0)
    if n <= 1:
        return 0.0
    z1 = _N.inv_cdf(1 - 1 / n)
    z2 = _N.inv_cdf(1 - 1 / (n * math.e))
    return math.sqrt(max(sr_var_across_trials, 0.0)) * ((1 - EULER_GAMMA) * z1 + EULER_GAMMA * z2)


def deflated_sharpe(sr: float, n_trials: float, n_obs: float, skew: float = 0.0, kurt: float = 3.0,
                    sr_var_across_trials: float = 0.0) -> dict:
    """Deflated Sharpe ratio (Bailey and Lopez de Prado 2014). `sr`: per-observation (not annualized) Sharpe;
    `kurt`: plain kurtosis (3 for a normal); `n_obs`: independent observations. Returns the probability that the
    true Sharpe beats SR0 (the expected best of n_trials nulls); 0.95 or more is the usual bar."""
    sr0 = expected_max_sr(n_trials, sr_var_across_trials)
    den = 1 - skew * sr + (kurt - 1) / 4 * sr * sr
    if n_obs <= 1 or not np.isfinite(den) or den <= 0:
        return {"dsr": float("nan"), "sr0": sr0, "z": float("nan")}
    z = (sr - sr0) * math.sqrt(n_obs - 1) / math.sqrt(den)
    return {"dsr": _N.cdf(z), "sr0": sr0, "z": z}


def null_sr_var(summary: pd.DataFrame, nulls, candidates, col: str = "sr_hourly", n_col: str = "n_eff_grid") -> float:
    """The variance of a know-nothing trader's hourly Sharpe, for SR0: the spread of the null traders' Sharpes
    (robust: 1.4826 MAD, squared, so one lucky null does not set it), never under one Sharpe estimate's own noise
    (1 / effective readings, the candidates' median). The candidates' own spread is not used when nulls exist: it
    holds their real differences (a trader that pays more friction has a lower Sharpe), which is not luck (red team,
    Dec 6: on the dev replay that spread put SR0 at 1.32 where the nulls' spread and the readings put it near 0.46).
    `col`, `n_col`: the Sharpe and the readings it is read on (daily bars: "sr_daily", "n_days")."""
    x = summary.loc[[t for t in nulls if t in summary.index], col].to_numpy(float)
    x = x[np.isfinite(x)]
    mad = 1.4826 * float(np.median(np.abs(x - np.median(x)))) if len(x) >= 2 else 0.0
    ne = summary.loc[[t for t in candidates if t in summary.index], n_col].to_numpy(float)
    ne = ne[np.isfinite(ne) & (ne > 0)]
    floor = float(np.median(1.0 / ne)) if len(ne) else 0.0
    return max(mad * mad, floor)


def deflate_best(summary: pd.DataFrame, n_trials: int | None = None, candidates=None,
                 sr_var: float | None = None) -> dict:
    """The deflated score of the best trader by hourly Sharpe among `candidates` (default every row of a
    `trader_summary`): n_obs = its effective readings of the hourly series (hours / tau), the Sharpes' variance taken
    across the candidates, n_trials = their number unless given (pass the count of every variant tried)."""
    s = summary if candidates is None else summary.loc[list(candidates)]
    s = s[np.isfinite(s["sr_hourly"])]
    if s.empty:
        return {}
    best = s["sr_hourly"].idxmax()
    r = s.loc[best]
    n = int(n_trials or len(s))
    v = sr_var if sr_var is not None else (float(s["sr_hourly"].var(ddof=1)) if len(s) > 1 else 0.0)
    out = deflated_sharpe(float(r["sr_hourly"]), n, float(r["n_eff_grid"]), float(r.get("skew", 0.0)),
                          float(r.get("kurt", 3.0)), v)
    raw = deflated_sharpe(float(r["sr_hourly"]), n, float(r["hours"]), float(r.get("skew", 0.0)),
                          float(r.get("kurt", 3.0)), v)
    return {"trader": best, "sr_hourly": float(r["sr_hourly"]), "n_trials": n, "n_obs": float(r["n_eff_grid"]),
            "hours": int(r["hours"]), **out, "dsr_if_hours_were_independent": raw["dsr"]}


def max_null_bar(null_scores, n: int, q: float = 0.95, draws: int = 20000, seed: int = 0) -> dict:
    """The q-quantile of the best of `n` null traders' scores: "beat the best of n random traders".

    Two readings, the higher is the bar: `empirical` (n scores drawn with replacement from the nulls, the max, its
    q-quantile over `draws`), which cannot exceed the best null seen and so is too low when n is large against the
    number of nulls; and `normal` (a normal fitted to the nulls: mean + sd x z at q^(1/n)), which reaches past the
    nulls seen but trusts a normal tail. With n_null >= 20 n the empirical one is the honest one."""
    x = np.asarray(null_scores, dtype=float)
    x = x[np.isfinite(x)]
    if len(x) < 2:
        return {"bar": float("nan"), "n_null": int(len(x))}
    rng = np.random.default_rng(seed)
    chunk = max(1, min(draws, 2_000_000 // max(n, 1)))
    mx = []
    left = draws
    while left > 0:
        k = min(chunk, left)
        mx.append(x[rng.integers(0, len(x), size=(k, n))].max(axis=1))
        left -= k
    emp = float(np.quantile(np.concatenate(mx), q))
    nor = float(x.mean() + x.std(ddof=1) * _N.inv_cdf(q ** (1 / n)))
    return {"bar": max(emp, nor), "empirical": emp, "normal": nor, "n_null": int(len(x)), "n": int(n), "q": q,
            "capped": bool(len(x) < 20 * n)}


# ---------------------------------------------------------------------------------------------------------------
# the report

SIDES = ("buy", "sell", "post", "vendor")
GRADED = ("buy", "sell")        # sides a candidate can be promoted on (against null traders of the same side)


def promotion_report(ledger: pd.DataFrame, null_traders=(), window=None, n_trials: int | None = None,
                     house_groups: dict | None = None, n_groups: int | None = None, k_test: int = 2,
                     purge_days: int = 1, score: str = "mean_hourly", dsr_min: float = 0.95, pbo_max: float = 0.2,
                     top: int = 15, outcome: str = "y", boot: int = 2000, seed: int = 0) -> dict:
    """The promotion report, side by side (red team, round 2: sell traders were graded against nulls that only
    bought). Each side of the ledger is graded alone (`promotion_side`): a trader's buy rows against the null
    traders' buy rows, its sell rows against their sell rows (the outcome's sign flipped for sells, so a sell that
    sees a fall coming reads a positive ic). `post` and `vendor` rows are graded against nulls of their own side
    when there are any and are otherwise reported but never promoted; so is a side with fewer than two nulls.
    With one side in the ledger this is `promotion_side` of it (plus "sides"). With several: "table" and "summary"
    stack the sides (a `side` column, the trader as index), "lines" are each side's lines under its name, "sides"
    holds each side's full report, and "cpcv", "pbo", "best", "bar" are the buy side's (else the first side's)."""
    side = ledger["side"].astype(str) if "side" in ledger else pd.Series("buy", index=ledger.index)
    present = [x for x in SIDES if (side == x).any()] + sorted(set(side) - set(SIDES))
    reps = {}
    for sd in present:
        sub = ledger[side == sd]
        if outcome in sub and sd != "buy":
            sub = sub.assign(**{outcome: -pd.to_numeric(sub[outcome], errors="coerce")})
        tr = set(sub["trader"])
        nl = [t for t in null_traders if t in tr]
        if not (tr - set(nl)):
            continue
        promote = len(nl) >= 2               # post and vendor have no nulls of their own yet: never promoted
        reps[sd] = promotion_side(sub, nl, window, n_trials, house_groups, n_groups, k_test, purge_days, score,
                                  dsr_min, pbo_max, top, outcome, boot, seed, promote=promote)
    if not reps:
        raise ValueError("no candidate rows")
    if len(reps) == 1:
        (sd, r), = reps.items()
        return {**r, "sides": reps, "table": r["table"].assign(side=sd)}
    main = reps.get("buy") or next(iter(reps.values()))
    lines = []
    for sd, r in reps.items():
        lines += [f"[{sd}] {x}" for x in r["lines"]]
    table = pd.concat([r["table"].assign(side=sd) for sd, r in reps.items()])
    summ = pd.concat([r["summary"].assign(side=sd) for sd, r in reps.items()])
    return {**main, "table": table, "summary": summ, "lines": lines, "sides": reps}


def _null_groups(summary: pd.DataFrame, nulls) -> dict:
    """The null traders by HOLD ({hold: [names]}, holds with two nulls or more); all of them under None when no null
    has a hold reading; {} with fewer than two nulls."""
    if len(nulls) < 2:
        return {}
    h = summary.loc[list(nulls), "hold"] if "hold" in summary else pd.Series(np.nan, index=list(nulls))
    g: dict = {}
    for name, v in h.items():
        if np.isfinite(v):
            g.setdefault(float(v), []).append(name)
    g = {k: v for k, v in sorted(g.items()) if len(v) >= 2}
    return g or {None: list(nulls)}


def _nearest_hold(h, groups: dict):
    """The null group a candidate of HOLD h is graded against: its own hold, else the nearest (the shorter on a tie);
    a candidate without a hold reading: the group with the most nulls."""
    keys = [k for k in groups if k is not None]
    if not keys:
        return None
    if h is None or not np.isfinite(h):
        return max(keys, key=lambda k: len(groups[k]))
    return min(keys, key=lambda k: (abs(k - h), k))


def _hold_label(k) -> str:
    return "the nulls of every hold" if k is None else f"HOLD {k:g}h's nulls"


def _daily_line(cand: pd.DataFrame, n: int, vard_h: dict, main_key) -> str:
    if "dsr_daily" not in cand or not np.isfinite(cand["sr_daily"]).any():
        return "Daily bars: too few market days for a daily Sharpe."
    b = cand["sr_daily"].idxmax()
    hb = cand["sr_hourly"].idxmax() if np.isfinite(cand["sr_hourly"]).any() else b
    sr0d = expected_max_sr(n, vard_h.get(cand.at[b, "null_hold"], float("nan")))
    return (f"On daily bars ({int(cand['n_days'].iloc[0])} market days; SR0 from the nulls' daily Sharpes of the same "
            f"HOLD; reported beside the hourly score, not a promotion test): SR0 about {sr0d:.3f}; the best candidate "
            f"by daily Sharpe ({b}) shows {cand.at[b, 'sr_daily']:.3f}, deflated score {cand.at[b, 'dsr_daily']:.3f}; "
            f"the hourly best ({hb}) reads {cand.at[hb, 'dsr_daily']:.3f} on days against {cand.at[hb, 'dsr']:.3f} "
            "on hours.")


def _capital_line(cand: pd.DataFrame) -> str:
    if "capital_hour" not in cand or not np.isfinite(cand["capital_hour"]).any():
        return "Capital use: not read (the ledger has no fills)."
    if not np.isfinite(cand["null_capital_hour"]).any():
        return (f"Capital use (copper deployed per hour with a decision): the median candidate deploys "
                f"{cand['capital_hour'].median():,.0f}; no nulls to compare.")
    ratio = cand["capital_hour"] / cand["null_capital_hour"]
    lo = ratio[ratio < 0.5]
    return (f"Capital use (copper deployed per hour with a decision; a trader that spends less loses less to "
            f"friction, which the null bar and PBO do not see): the median candidate deploys "
            f"{cand['capital_hour'].median():,.0f} against its nulls' {cand['null_capital_hour'].median():,.0f}; "
            f"{len(lo)} candidate(s) deploy under half their nulls'"
            + (": " + ", ".join(map(str, lo.index[:8])) if len(lo) else "") + ".")


def promotion_side(ledger: pd.DataFrame, null_traders=(), window=None, n_trials: int | None = None,
                   house_groups: dict | None = None, n_groups: int | None = None, k_test: int = 2,
                   purge_days: int = 1, score: str = "mean_hourly", dsr_min: float = 0.95, pbo_max: float = 0.2,
                   top: int = 15, outcome: str = "y", boot: int = 2000, seed: int = 0, promote: bool = True) -> dict:
    """Everything the promotion decision needs, for the candidates (every trader not in `null_traders`), on one
    side's rows. promote=False: reported, never promoted (`passes` False).

    A candidate passes when (1) its deflated score (n_obs = effective readings, n_trials = candidates or the count
    given; SR0 from the nulls of the candidate's own HOLD, the nearest hold when its own has none) is >= dsr_min,
    (2) its `score` beats the best-of-N bar of the null traders of its HOLD (N = number of candidates),
    (3) the lower end of its day-bootstrap range of mean hourly pnl is above 0, and (4) the selection itself is not
    overfit: purged-CPCV PBO <= pbo_max. Reported beside them, never tested (round 3): `dsr_daily`, the same deflated
    score on daily bars (n_obs = market days, SR0 from the nulls' daily Sharpes), and `capital_hour` against
    `null_capital_hour` (copper deployed per hour with a decision). Returns {"table", "lines", "summary", "cpcv",
    "pbo", "best", "bar"} ("bar": the best candidate's null group's bar, with "by_hold")."""
    s = trader_summary(ledger, window, outcome=outcome, boot=boot, seed=seed)
    nulls = [t for t in null_traders if t in s.index]
    cand = s.drop(index=nulls)
    n = int(n_trials or len(cand))
    # each candidate against the nulls of its own HOLD (round 3: the nulls held 6 hours only, and pnl grows with the
    # hold), the nearest hold when its own has fewer than two nulls; without hold readings all nulls together
    groups = _null_groups(s, nulls)
    key = pd.Series([_nearest_hold(h, groups) for h in cand["hold"]], index=cand.index, dtype=object)
    var_h, vard_h, bar_h, cap_h = {}, {}, {}, {}
    for k, nl in groups.items():
        var_h[k] = null_sr_var(s, nl, cand.index)
        vard_h[k] = (null_sr_var(s, nl, cand.index, "sr_daily", "n_days") if "sr_daily" in s
                     else float("nan"))
        bar_h[k] = max_null_bar(s.loc[nl, score], len(cand), seed=seed)
        cap_h[k] = float(s.loc[nl, "capital_hour"].mean()) if "capital_hour" in s else float("nan")
    if not groups:
        v = float(cand["sr_hourly"].var(ddof=1)) if len(cand) > 1 else 0.0
        vd = float(cand["sr_daily"].var(ddof=1)) if len(cand) > 1 and "sr_daily" in cand else 0.0
        var_h[None], vard_h[None], bar_h[None], cap_h[None] = v, vd, {"bar": float("nan")}, float("nan")
        key[:] = None
    var = key.map(var_h).astype(float)
    vard = key.map(vard_h).astype(float)
    barv = key.map(lambda k: bar_h[k]["bar"]).astype(float)

    def dsr(r) -> float:
        return deflated_sharpe(r["sr_hourly"], n, r["n_eff_grid"], r.get("skew", 0.0), r.get("kurt", 3.0),
                               var[r.name])["dsr"]

    def dsr_daily(r) -> float:
        if not np.isfinite(r.get("sr_daily", np.nan)):
            return float("nan")
        return deflated_sharpe(r["sr_daily"], n, r["n_days"], r.get("skew_daily", 0.0), r.get("kurt_daily", 3.0),
                               vard[r.name])["dsr"]

    cand = cand.assign(null_hold=key, dsr=cand.apply(dsr, axis=1), dsr_daily=cand.apply(dsr_daily, axis=1),
                       null_capital_hour=key.map(cap_h).astype(float))
    cand = cand.assign(beats_null_bar=np.where(np.isfinite(barv), cand[score] > barv, np.nan))
    main_key = (key.loc[cand["sr_hourly"].idxmax()] if np.isfinite(cand["sr_hourly"]).any()
                else next(iter(bar_h)))
    bar = {**bar_h[main_key], "hold": main_key,
           "by_hold": {k: b for k, b in bar_h.items()}}
    sr0 = expected_max_sr(n, var_h[main_key])
    sub = ledger[ledger["trader"].isin(cand.index)]
    cv = cpcv_paths(sub, n_groups=n_groups, k_test=k_test, purge_days=purge_days, house_groups=house_groups,
                    window=window)
    M = cv["perf"]
    days = M.groupby(level="day").sum() if "day" in M.index.names else M
    cs = pbo(days.to_numpy(), n_splits=min(len(days), 16) // 2 * 2) if len(days) >= 4 else {"pbo": float("nan")}
    best = deflate_best(cand, n_trials=n, sr_var=var_h[main_key])
    pbo_ok = bool(cv["pbo_purged"] <= pbo_max)
    cand = cand.assign(passes=(cand["dsr"] >= dsr_min) & (cand["beats_null_bar"] == True)   # noqa: E712
                       & (cand["boot_day_lo"] > 0) & pbo_ok & promote)
    cols = ["hold", "null_hold", "n_decisions", "n_filled", "pnl", "mean_hourly", "boot_day_lo", "boot_day_hi",
            "boot_dayhouse_lo", "boot_dayhouse_hi", "hit_rate", "median_ret", "max_drawdown", "ic", "hours",
            "active_hours", "tau", "n_eff", "t_eff", "dsr", "dsr_daily", "capital_hour", "null_capital_hour",
            "beats_null_bar", "passes"]
    table = cand.sort_values(score, ascending=False)[[c for c in cols if c in cand]].head(top)

    spl = cv["splits"]
    chosen = pd.Series([t for c in spl["chosen"] for t in c] if "chosen" in spl else [], dtype=object).value_counts()
    oos_med = spl["oos_median_all"].mean() if "oos_median_all" in spl else float("nan")
    lines = [
        f"{len(cand)} candidates and {len(nulls)} null traders over {int(s['hours'].iloc[0])} hours; "
        f"deflation counts {n} tries.",
        f"Overlap: the median candidate's hourly pnl has tau {cand['tau'].median():.1f} hours, so its "
        f"{int(cand['active_hours'].median())} hours with a decision are about {cand['n_eff'].median():.0f} "
        "independent readings.",
        f"The best of {n} traders that know nothing would show an hourly Sharpe of about {sr0:.3f}"
        + (" (" + ", ".join(f"HOLD {k:g}h {expected_max_sr(n, v):.3f}" if k is not None else f"{expected_max_sr(n, v):.3f}" for k, v in var_h.items()) + ")"
           if len(var_h) > 1 else "")
        + f"; the best candidate ({best.get('trader')}, "
        + (f"against {_hold_label(main_key)}" if groups else "no nulls: SR0 from the candidates' spread")
        + ") shows "
        f"{best.get('sr_hourly', float('nan')):.3f}, deflated score "
        f"{best.get('dsr', float('nan')):.3f} (it would read {best.get('dsr_if_hours_were_independent', float('nan')):.3f} "
        "if every hour counted as new).",
        _daily_line(cand, n, vard_h, main_key),
        (f"Null bar (best of {len(cand)} at the 95th percentile, each candidate against the nulls of its own HOLD): "
         + "; ".join(f"HOLD {k:g}h ({b['n_null']} nulls) {b['bar']:.1f}" if k is not None
                     else f"all {b['n_null']} nulls {b['bar']:.1f}"
                     for k, b in bar_h.items() if np.isfinite(b["bar"])) + " copper an hour"
         + (" (fewer nulls than 20 per candidate: the normal tail sets it)" if bar.get("capped") else "") + "."
         if np.isfinite(bar["bar"]) else "No null traders given: the null bar is not checked."),
        _capital_line(cand),
        f"Choosing the best on the other blocks: purged CPCV over {len(cv['blocks'])} (day, house group) blocks, "
        f"{len(cv['splits'])} splits, PBO {cv['pbo_purged']:.2f} (0.5 = the choice learned nothing); by days without "
        f"purge (CSCV) {cs['pbo']:.2f}. The chosen trader's out-of-sample block pnl averages {cv['oos_mean']:.0f} "
        f"copper against a median trader's {oos_med:.0f}.",
        "Most chosen in training: " + ", ".join(f"{t} ({k}x)" for t, k in chosen.head(5).items()) + ".",
        (f"{int(cand['passes'].sum())} candidate(s) pass all four tests: " + ", ".join(map(str, cand.index[cand['passes']][:10]))
         if cand["passes"].any() else "No candidate passes all four tests: nothing is promoted") + ".",
    ]
    if not promote:
        lines.insert(-1, "No null traders of this side: reported, never promoted.")
    return {"table": table, "lines": lines, "summary": s, "cpcv": cv, "pbo": cs, "best": best, "bar": bar}
