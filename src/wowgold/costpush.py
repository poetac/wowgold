"""Reagent watch: crafting costs as a leading indicator for crafted goods, and the reverse.

When the reagents of a crafted item get dearer and the item doesn't follow, crafting stops paying: crafters stop
making it, its supply thins, and the item tends to catch up ("cost push"). The reverse happens too: demand for a
crafted item (a raid flask) bids up its reagents (the herbs you pick, "demand pull").

This module
  * maps every recipe both ways: product -> recipes -> reagents, and reagent -> the products that use it, with each
    reagent's share of the product's crafting cost (intermediate goods roll up two levels: ore -> bar -> armor);
  * prices each product's crafting cost every market day from the same daily rows the rest of the toolkit uses
    (vendor-bought reagents at their fixed vendor price, never a spike);
  * measures on our own history whether cost moves really lead product moves (`study`): a pooled regression with
    product fixed effects and day-clustered errors, an event study against same-day matched controls, an
    out-of-sample check, the reverse direction, and when it works. That is the evidence the owner decides on (a
    research finding proposes using it in forecasts; until accepted it changes no forecast, rule 5);
  * lists today's candidates (`watch`) and the herbs, skins and fish the owner gathers whose products are spiking.

Changes are only ever measured within one price source (Auctionator scans or the Blizzard API): the two sit at
different levels, so a change across the switch would be an artifact, not a move.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field

import numpy as np
import pandas as pd

from .money import fmt

CUT = 0.05
K_DAYS = 3                    # the look-back for "cost rose": 3 market days
HORIZONS = (1, 3, 7)          # look-ahead for "the item followed"
JUMP = math.log(1.15)         # a cost jump: +15% in K_DAYS
QUIET = math.log(1.05)        # "didn't move": within +-5%
MAX_DEPTH = 2                 # intermediate goods roll up two levels (bar -> bolt -> robe)
LIQUID_QTY = 50               # a product needs a median of 50 listed to be watched (thin books are scan noise)
SCAN, API = 1.0, 2.0          # price-source codes in the source panels
RAID_TAGS = {"raid_consumable", "raid_melee", "raid_caster", "raid_healer", "raid_tank", "raid_hunter", "resist_fire",
             "resist_nature", "resist_frost", "resist_shadow", "resist_arcane", "flask", "endgame_crafting"}


# ---------------------------------------------------------------------------------------------- the recipe graph
@dataclass
class Recipe:
    id: int
    name: str
    product: int
    makes: float                                   # units crafted per cast
    reagents: list[tuple[int, float]]              # (item, qty per cast)
    profession: str | None = None
    skill: int | None = None


@dataclass
class Graph:
    by_product: dict[int, list[Recipe]] = field(default_factory=dict)
    users: dict[int, list[tuple[int, float]]] = field(default_factory=dict)   # reagent -> [(product, qty per unit)]

    @property
    def n_recipes(self) -> int:
        return sum(len(v) for v in self.by_product.values())


def build_graph(recipes: list[dict]) -> Graph:
    """Both directions of every recipe. A product made by several recipes keeps them all (the cheapest fully priced
    one is chosen per product later)."""
    g = Graph()
    for r in recipes or []:
        prod = r.get("crafted_item")
        reag = [(int(i), float(q)) for i, q in (r.get("reagents") or []) if i and q]
        if not prod or not reag or str(r.get("profession") or "").startswith("Test"):
            continue
        makes = float(r.get("crafted_qty") or 1) or 1.0
        rec = Recipe(int(r.get("id") or 0), str(r.get("name") or ""), int(prod), makes, reag, r.get("profession"),
                     int(r["skill"]) if isinstance(r.get("skill"), (int, float)) and not pd.isna(r.get("skill")) else None)
        g.by_product.setdefault(int(prod), []).append(rec)
        for i, q in reag:
            g.users.setdefault(i, []).append((int(prod), q / makes))
    return g


# ---------------------------------------------------------------------------------------------- daily panels
@dataclass
class Panels:
    days: pd.DatetimeIndex
    items: pd.Index
    logp: np.ndarray        # items x days: log price (NaN = not seen)
    src: np.ndarray         # items x days: SCAN / API (NaN = not seen)
    qty: pd.Series          # median listed quantity per item

    def row(self, item: int) -> int | None:
        try:
            return int(self.items.get_loc(item))
        except KeyError:
            return None


def panels(daily: pd.DataFrame, col: str = "mkt_avg", clean: bool = True) -> Panels | None:
    """Items x market days of log prices and their source. Scan days that caught only a few expensive listings are
    dropped (auctionator.scan_outliers); API days (rows with an auction count) are kept as they are."""
    if daily is None or daily.empty or col not in daily:
        return None
    d = daily.copy()
    d["day"] = pd.to_datetime(d["day"].astype(str)).dt.normalize()
    d["item"] = d["item"].astype(int)
    d[col] = pd.to_numeric(d[col], errors="coerce")
    d = d[d[col] > 0]
    is_api = d["n_avg"].notna() if "n_avg" in d else pd.Series(False, index=d.index)
    d["src"] = np.where(is_api, API, SCAN)
    if clean and (~is_api).any():
        from .auctionator import scan_outliers

        scan = d[~is_api]
        bad = scan_outliers(scan.assign(day=scan["day"].dt.strftime("%Y-%m-%d"), mkt_avg=scan[col]))
        d = d.drop(index=scan.index[bad.values])
    if d.empty:
        return None
    d = d.sort_values(["item", "day"]).drop_duplicates(["item", "day"], keep="last")
    days = pd.date_range(d["day"].min(), d["day"].max(), freq="D")
    lp = d.pivot(index="item", columns="day", values=col).reindex(columns=days)
    sp = d.pivot(index="item", columns="day", values="src").reindex(index=lp.index, columns=days)
    q = (pd.to_numeric(d["qty_avg"], errors="coerce").groupby(d["item"]).median() if "qty_avg" in d
         else pd.Series(dtype=float)).reindex(lp.index)
    return Panels(days, lp.index, np.log(lp.to_numpy(dtype=float)), sp.to_numpy(dtype=float), q)


def _ffill(a: np.ndarray, limit: int) -> np.ndarray:
    """Forward-fill along days, at most `limit` days (scans skip items now and then)."""
    out = a.copy()
    for _ in range(limit):
        prev = np.roll(out, 1, axis=1)
        prev[:, 0] = np.nan
        m = np.isnan(out) & ~np.isnan(prev)
        out[m] = prev[m]
    return out


@dataclass
class Costs:
    products: list[int]
    logc: np.ndarray           # products x days: log crafting cost per crafted unit
    src: np.ndarray            # products x days: SCAN / API / NaN (mixed or missing)
    recipe: dict[int, Recipe]  # the recipe used for each product
    shares: dict[int, list[tuple[int, float, float]]]   # product -> [(reagent, qty per unit, share of cost)] (latest)


def costs(P: Panels, g: Graph, vendor: dict[int, float] | None = None, ffill: int = 1) -> Costs:
    """Each product's crafting cost per crafted unit, every day, from its cheapest fully priced recipe (the recipe
    priced on the most days; ties go to the cheaper). A reagent without a price of its own but with a recipe of its
    own costs what its reagents cost (two levels). Vendor reagents cost their vendor price, or less if the AH has
    them cheaper."""
    vendor = {int(k): float(v) for k, v in (vendor or {}).items() if v}
    nd = len(P.days)
    lp = _ffill(P.logp, ffill)
    sp = _ffill(P.src, ffill)
    memo: dict[tuple[int, int], tuple[np.ndarray, np.ndarray]] = {}

    def unit(item: int, depth: int) -> tuple[np.ndarray, np.ndarray]:
        """(price per unit, source) series for one reagent: market, else vendor, else crafted from its reagents."""
        key = (item, depth)
        if key in memo:
            return memo[key]
        r = P.row(item)
        price = np.exp(lp[r]) if r is not None else np.full(nd, np.nan)
        src = sp[r].copy() if r is not None else np.full(nd, np.nan)
        v = vendor.get(item)
        if v:
            # a vendor sells it: never dearer than that, and its price doesn't move (no source needed)
            price = np.where(np.isnan(price), v, np.minimum(price, v))
            src = np.where(price >= v - 1e-9, np.nan, src)
            memo[key] = (price, src)
            return memo[key]
        if np.isnan(price).all() and depth < MAX_DEPTH and item in g.by_product:
            best = None
            for rec in g.by_product[item]:
                c, s = recipe_cost(rec, depth + 1)
                if best is None or np.sum(~np.isnan(c)) > np.sum(~np.isnan(best[0])):
                    best = (c, s)
            if best is not None:
                price, src = best
        memo[key] = (price, src)
        return memo[key]

    def recipe_cost(rec: Recipe, depth: int) -> tuple[np.ndarray, np.ndarray]:
        total = np.zeros(nd)
        src = np.full(nd, np.nan)
        moving = np.zeros(nd, dtype=bool)
        mixed = np.zeros(nd, dtype=bool)
        for i, q in rec.reagents:
            p, s = unit(i, depth)
            total = total + q * p
            has = ~np.isnan(s)
            mixed |= has & moving & (src != s)
            src = np.where(has & ~moving, s, src)
            moving |= has
        total = total / rec.makes
        src = np.where(mixed, np.nan, src)
        src = np.where(~moving, SCAN, src)       # all-vendor recipes: a constant cost, comparable with anything
        return total, src

    prods, rows_c, rows_s, used, shares = [], [], [], {}, {}
    for prod, recs in g.by_product.items():
        best = None
        for rec in recs:
            c, s = recipe_cost(rec, 0)
            ok = int(np.sum(~np.isnan(c)))
            if ok == 0:
                continue
            med = float(np.nanmedian(c))
            if best is None or ok > best[0] or (ok == best[0] and med < best[1]):
                best = (ok, med, rec, c, s)
        if best is None:
            continue
        _, _, rec, c, s = best
        prods.append(prod)
        rows_c.append(np.log(np.where(c > 0, c, np.nan)))
        rows_s.append(s)
        used[prod] = rec
        last = int(np.where(~np.isnan(c))[0][-1])
        parts = []
        for i, q in rec.reagents:
            p, _ = unit(i, 0)
            pv = float(p[last]) if not np.isnan(p[last]) else 0.0
            parts.append((i, q / rec.makes, (q * pv / rec.makes) / c[last] if c[last] > 0 else 0.0))
        shares[prod] = parts
    if not prods:
        return Costs([], np.zeros((0, nd)), np.zeros((0, nd)), {}, {})
    return Costs(prods, np.vstack(rows_c), np.vstack(rows_s), used, shares)


def market_index(P: Panels, min_qty: float = 50.0) -> np.ndarray:
    """Cumulative median daily log change of liquid items (same source on both days), one value per day."""
    liquid = (P.qty.fillna(0).to_numpy() >= min_qty)
    lp, sp = P.logp[liquid], P.src[liquid]
    d = lp[:, 1:] - lp[:, :-1]
    same = sp[:, 1:] == sp[:, :-1]
    d = np.where(same, d, np.nan)
    import warnings

    with np.errstate(all="ignore"), warnings.catch_warnings():
        warnings.simplefilter("ignore", RuntimeWarning)
        med = np.nanmedian(d, axis=0)
    med = np.where(np.isnan(med), 0.0, med)
    return np.concatenate([[0.0], np.cumsum(med)])


# ---------------------------------------------------------------------------------------------- the study
def _shift(a: np.ndarray, k: int) -> np.ndarray:
    """a shifted right by k days (value at t is a[t-k]); NaN where undefined. k may be negative (look-ahead)."""
    out = np.full_like(a, np.nan, dtype=float)
    if k > 0:
        out[:, k:] = a[:, :-k]
    elif k < 0:
        out[:, :k] = a[:, -k:]
    else:
        out = a.astype(float).copy()
    return out


def frame(P: Panels, C: Costs, meta: dict | None = None, tags: dict[int, set] | None = None, k: int = K_DAYS,
          horizons: tuple[int, ...] = HORIZONS) -> pd.DataFrame:
    """One row per (product, day t): the gapped design. Everything known by t-1 explains the move from t onward,
    so one day's measurement noise can't sit on both sides of the regression.
      x   = cost change over k days ending t-1      yp = the product's own change, same window
      m   = the market's change, same window          y{h} = the product's change from t to t+h
      yr{h} = the reagent basket's change from t to t+h (the reverse direction)
      margin = log(0.95 x price / cost) at t-1 (below 0: crafting loses money)
    A window counts only when every price in it comes from one source."""
    meta, tags = meta or {}, tags or {}
    rows = [P.row(p) for p in C.products]
    keep = [i for i, r in enumerate(rows) if r is not None]
    if not keep:
        return pd.DataFrame()
    pr = np.array([rows[i] for i in keep])
    lp, sp = P.logp[pr], P.src[pr]
    lc, sc = C.logc[keep], C.src[keep]
    M = market_index(P)[None, :]
    a1, ak1 = 1, 1 + k                    # t-1 and t-1-k
    cols = {
        "x": _shift(lc, a1) - _shift(lc, ak1), "yp": _shift(lp, a1) - _shift(lp, ak1),
        "m": _shift(np.repeat(M, len(keep), 0), a1) - _shift(np.repeat(M, len(keep), 0), ak1),
        "margin": _shift(lp, a1) + math.log(1 - CUT) - _shift(lc, a1),
    }
    s_ref = _shift(sp, a1)
    ok = (s_ref == _shift(sp, ak1)) & (_shift(sc, a1) == s_ref) & (_shift(sc, ak1) == s_ref)
    for h in horizons:
        cols[f"y{h}"] = np.where((sp == s_ref) & (_shift(sp, -h) == s_ref), _shift(lp, -h) - lp, np.nan)
        cols[f"yr{h}"] = np.where((sc == s_ref) & (_shift(sc, -h) == s_ref), _shift(lc, -h) - lc, np.nan)
    n_p, n_d = lp.shape
    df = pd.DataFrame({k_: np.where(ok, v, np.nan).ravel() if k_ in ("x", "yp", "m", "margin") else v.ravel()
                       for k_, v in cols.items()})
    df["product"] = np.repeat(np.array([C.products[i] for i in keep]), n_d)
    df["t"] = np.tile(np.arange(n_d), n_p)
    df["src"] = np.where(ok, s_ref, np.nan).ravel()
    df = df.dropna(subset=["x", "yp", "m"])
    if df.empty:
        return df
    qty = P.qty.reindex([C.products[i] for i in keep]).fillna(0)
    qmap = dict(zip(qty.index.astype(int), qty.values))
    df["liquid"] = df["product"].map(lambda p: qmap.get(int(p), 0) >= 50)
    df["kind"] = df["product"].map(lambda p: _kind((meta.get(int(p)) or {}).get("class_id")))
    df["raid"] = df["product"].map(lambda p: bool(set(tags.get(int(p)) or ()) & RAID_TAGS))
    return df.reset_index(drop=True)


def _kind(cls) -> str:
    try:
        c = int(cls)
    except (TypeError, ValueError):
        return "other"
    return {0: "consumable", 2: "equipment", 4: "equipment", 7: "trade goods"}.get(c, "other")


def _demean(df: pd.DataFrame, cols: list[str], by: list[str], iters: int = 10) -> pd.DataFrame:
    """Within transform for one or two sets of fixed effects (alternating projections)."""
    out = df[cols].astype(float).copy()
    for _ in range(iters if len(by) > 1 else 1):
        for b in by:
            out = out - out.groupby(df[b]).transform("mean")
    return out


_T95 = [(1, 6.314), (2, 2.920), (3, 2.353), (4, 2.132), (5, 2.015), (6, 1.943), (7, 1.895), (8, 1.860), (9, 1.833),
        (10, 1.812), (12, 1.782), (15, 1.753), (20, 1.725), (30, 1.697), (60, 1.671), (120, 1.658)]


def _t95(df: int) -> float:
    """One-sided 95% Student t quantile (two-sided 90% interval), interpolated in 1/df (no scipy needed)."""
    if df >= 120:
        return 1.645 + (1.658 - 1.645) * 120 / df
    for (d0, t0), (d1, t1) in zip(_T95, _T95[1:]):
        if d0 <= df <= d1:
            w = (1 / df - 1 / d1) / (1 / d0 - 1 / d1)
            return t1 + w * (t0 - t1)
    return 6.314


def fe_ols(df: pd.DataFrame, y: str, xs: list[str], fe: tuple[str, ...] = ("product",), cluster: str = "t") -> dict | None:
    """OLS on fixed-effect-demeaned data with cluster-robust (CR1) standard errors by `cluster`."""
    d = df.dropna(subset=[y] + xs)
    if len(d) < 30 or d[cluster].nunique() < 4:
        return None
    w = _demean(d, [y] + xs, list(fe))
    X, Y = w[xs].to_numpy(), w[y].to_numpy()
    xtx = X.T @ X
    try:
        inv = np.linalg.inv(xtx)
    except np.linalg.LinAlgError:
        return None
    b = inv @ X.T @ Y
    u = Y - X @ b
    meat = np.zeros((len(xs), len(xs)))
    groups = d[cluster].to_numpy()
    for g_ in np.unique(groups):
        idx = groups == g_
        s = X[idx].T @ u[idx]
        meat += np.outer(s, s)
    G, N, K = len(np.unique(groups)), len(Y), len(xs)
    adj = (G / max(G - 1, 1)) * ((N - 1) / max(N - K - d["product"].nunique(), 1))
    V = inv @ meat @ inv * adj
    se = np.sqrt(np.clip(np.diag(V), 0, None))
    tcrit = _t95(max(G - 1, 1))                     # small-sample t with G-1 degrees of freedom
    return {"n": int(N), "clusters": int(G), "products": int(d["product"].nunique()),
            "coef": {x: round(float(b[i]), 4) for i, x in enumerate(xs)},
            "se": {x: round(float(se[i]), 4) for i, x in enumerate(xs)},
            "ci90": {x: [round(float(b[i] - tcrit * se[i]), 4), round(float(b[i] + tcrit * se[i]), 4)] for i, x in enumerate(xs)}}


def event_study(df: pd.DataFrame, y: str, trigger: str = "x", calm: str = "yp", reps: int = 1000, seed: int = 7) -> dict | None:
    """Rows where `trigger` jumped >= +15% while `calm` stayed under +5%, against same-day controls whose trigger
    stayed within +-5% and whose `calm` is within 5 points of the event's. Difference of the outcome `y`, averaged
    over events; 90% interval by resampling days."""
    d = df.dropna(subset=[y, trigger, calm])
    ev = d[(d[trigger] >= JUMP) & (d[calm] < QUIET)]
    if len(ev) < 5:
        return {"events": int(len(ev))} if len(ev) else None
    ctrl = d[d[trigger].abs() < QUIET]
    diffs, days = [], []
    by_t = {t: g for t, g in ctrl.groupby("t")}
    for r in ev.itertuples():
        g = by_t.get(r.t)
        if g is None:
            continue
        g = g[(g[calm] - getattr(r, calm)).abs() < 0.05]
        if len(g) < 3:
            continue
        diffs.append(getattr(r, y) - float(g[y].mean()))
        days.append(r.t)
    if len(diffs) < 5 or len(set(days)) < 5:
        return {"events": len(diffs), "days": len(set(days)), "note": "too few days for an interval"}
    diffs, days = np.array(diffs), np.array(days)
    rng = np.random.default_rng(seed)
    ud = np.unique(days)
    boot = []
    for _ in range(reps):
        pick = rng.choice(ud, size=len(ud), replace=True)
        vals = np.concatenate([diffs[days == t] for t in pick])
        boot.append(vals.mean())
    lo, hi = np.percentile(boot, [5, 95])
    return {"events": int(len(diffs)), "days": int(len(ud)), "diff": round(float(diffs.mean()), 4),
            "ci90": [round(float(lo), 4), round(float(hi), 4)], "hit": round(float((diffs > 0).mean()), 3)}


def out_of_sample(df: pd.DataFrame, y: str, xs: list[str], frac: float = 0.6) -> dict | None:
    """Fit on the first `frac` of the days, then rank the products every later day by the fitted prediction and
    by the cost change alone; mean daily Spearman correlation with what happened (and its t across days)."""
    d = df.dropna(subset=[y] + xs)
    ts = np.sort(d["t"].unique())
    if len(ts) < 6:
        return None
    cut = ts[int(len(ts) * frac)]
    train, test = d[d["t"] < cut], d[d["t"] >= cut]
    fit = fe_ols(train, y, xs)
    if not fit or test.empty:
        return None
    pred = sum(fit["coef"][x] * test[x] for x in xs)
    ics, ics_x = [], []
    for t, g in test.assign(_p=pred).groupby("t"):
        if len(g) < 10:
            continue
        ics.append(g["_p"].rank().corr(g[y].rank()))
        ics_x.append(g["x"].rank().corr(g[y].rank()))
    if len(ics) < 2:
        return None
    ics, ics_x = np.array(ics), np.array(ics_x)

    def tstat(a):
        return round(float(a.mean() / (a.std(ddof=1) / math.sqrt(len(a)))), 2) if len(a) > 1 and a.std(ddof=1) > 0 else None

    return {"train_days": int((ts < cut).sum()), "test_days": int(len(ics)), "ic": round(float(ics.mean()), 4),
            "ic_t": tstat(ics), "ic_cost_only": round(float(ics_x.mean()), 4), "ic_cost_only_t": tstat(ics_x),
            "train_beta": fit["coef"].get("x")}


def noise(P: Panels, C: Costs, k: int = K_DAYS) -> dict:
    """How much of a day-to-day move is measurement noise. For a price that wanders (sd s_eta a day) plus noise
    around it (sd s_eps), daily changes correlate at rho1 = -s_eps^2 / (s_eta^2 + 2 s_eps^2). The share of a k-day
    change that is real (the reliability) attenuates any slope on it toward zero by that factor."""
    def rho_rel(lp, sp):
        d = lp[:, 1:] - lp[:, :-1]
        same = (sp[:, 1:] == sp[:, :-1])
        d = np.where(same, d, np.nan)
        a, b = d[:, 1:].ravel(), d[:, :-1].ravel()
        m = ~np.isnan(a) & ~np.isnan(b)
        if m.sum() < 50:
            return None, None
        rho = float(np.corrcoef(a[m], b[m])[0, 1])
        var1 = float(np.nanvar(d))
        s_eps2 = max(0.0, -rho * var1)
        s_eta2 = max(1e-9, var1 - 2 * s_eps2)
        rel = (k * s_eta2) / (k * s_eta2 + 2 * s_eps2)
        return round(rho, 3), round(rel, 3)

    rows = [P.row(p) for p in C.products]
    pr = np.array([r for r in rows if r is not None]) if any(r is not None for r in rows) else np.array([], dtype=int)
    rp, relp = rho_rel(P.logp[pr], P.src[pr]) if len(pr) else (None, None)
    rc, relc = rho_rel(C.logc, C.src) if len(C.products) else (None, None)
    return {"rho1_products": rp, "reliability_products": relp, "rho1_costs": rc, "reliability_costs": relc}


def study(P: Panels | None, C: Costs | None, meta: dict | None = None, tags: dict[int, set] | None = None,
          horizons: tuple[int, ...] = HORIZONS) -> dict:
    """Does a rise in a product's reagent cost predict a rise in the product, beyond its own momentum and the
    market? And the reverse: does a jump in a product predict its reagents rising? With intervals; the verdict
    is the owner's evidence."""
    if P is None or C is None or not C.products:
        return {"verdict": "no data", "n": 0}
    df = frame(P, C, meta, tags, horizons=horizons)
    if df.empty:
        return {"verdict": "no data", "n": 0}
    xs = ["x", "yp", "m"]
    out: dict = {"n_rows": int(len(df)), "products": int(df["product"].nunique()), "days": int(df["t"].nunique()),
                 "sources": sorted({"scan" if s == SCAN else "api" for s in df["src"].dropna().unique()}),
                 "push": {}, "pull": {}, "subsets": {}, "noise": noise(P, C)}
    for h in horizons:
        y = f"y{h}"
        out["push"][h] = {"fe": fe_ols(df, y, xs), "fe_two_way": fe_ols(df, y, ["x", "yp"], fe=("product", "t")),
                          "event": event_study(df, y, "x", "yp"), "oos": out_of_sample(df, y, xs)}
        yr = f"yr{h}"
        out["pull"][h] = {"fe": fe_ols(df.rename(columns={"x": "_x", "yp": "x"}).rename(columns={"_x": "yp"}), yr, xs),
                          "event": event_study(df, yr, "yp", "x")}
    hmain = 7 if 7 in horizons else horizons[-1]
    for name, sub in (("consumables", df[df["kind"] == "consumable"]), ("equipment", df[df["kind"] == "equipment"]),
                      ("trade goods", df[df["kind"] == "trade goods"]), ("raid-tagged", df[df["raid"]]),
                      ("liquid", df[df["liquid"]]), ("thin", df[~df["liquid"]]),
                      ("crafting at a loss", df[df["margin"] < 0]), ("crafting pays", df[df["margin"] >= 0])):
        fit = fe_ols(sub, f"y{hmain}", xs)
        if fit:
            out["subsets"][name] = {"n": fit["n"], "beta": fit["coef"]["x"], "ci90": fit["ci90"]["x"]}
    out["verdict"], out["beta"], out["why"] = _verdict(out, hmain)
    out["horizon_days"] = hmain
    return out


def _verdict(s: dict, h: int) -> tuple[str, float, str]:
    push = s["push"].get(h) or {}
    fe, ev, oos = push.get("fe"), push.get("event"), push.get("oos")
    if not fe:
        return "too early", 0.0, "not enough comparable days yet"
    b, lo = fe["coef"]["x"], fe["ci90"]["x"][0]
    ev_ok = bool(ev and ev.get("ci90") and ev["ci90"][0] > 0)
    oos_ok = bool(oos and oos.get("ic", 0) > 0 and (oos.get("ic_t") or 0) > 1.5)
    if b > 0 and lo > 0 and ev_ok and oos_ok:
        return "proven", float(b), "positive in the regression, the event study and out of sample"
    if b > 0 and (lo > 0 or ev_ok or oos_ok):
        return "promising", float(b), "positive, but not yet in every test"
    return "not supported", 0.0, "the data doesn't show cost moves leading item moves yet"


# ---------------------------------------------------------------------------------------------- today's watch
def _gather_kind(item: int, m: dict, owner: set[str]) -> str | None:
    """What the owner gathers himself: herbs (Herbalism), skinned leather (Skinning), raw fish (Fishing), cloth."""
    from .farming import HERB, LEATHER, NOT_RAW, NOT_SKINNED, _is_fish

    name = str(m.get("name") or "")
    cls, sub = m.get("class_id"), m.get("subclass_id")
    if cls != 7 or not name or name.startswith(NOT_RAW):
        return None
    if sub == HERB and "Herbalism" in owner:
        return "herb"
    if sub == LEATHER and "Skinning" in owner and not NOT_SKINNED.search(name):
        return "skin"
    if "Fishing" in owner and _is_fish(name, m):
        return "fish"
    if sub == 5 and not name.startswith("Bolt"):
        return "cloth"
    return None


def watch(P: Panels | None, C: Costs | None, meta: dict, st: dict | None = None, owner: set[str] | None = None,
          vendor: dict | None = None, k: int = K_DAYS, top: int = 12) -> dict:
    """Today's Reagent watch: liquid products whose reagents got dearer (on two days running, so one odd scan can't
    do it) while the product stayed flat (crafters stop, supply thins, the item tends to catch up); and the
    owner's own mats whose products are spiking (demand for them may follow). Measured on the latest days that
    share one price source. Until the study proves the effect, rows carry no expected gain: they're hints."""
    if P is None or C is None or not C.products:
        return {"watch": [], "your_mats": [], "as_of": None, "proven": False}
    verdict = (st or {}).get("verdict")
    coef = ((((st or {}).get("push") or {}).get(7) or {}).get("fe") or {}).get("coef") if st else None
    bx = float(coef["x"]) if coef else 0.0
    proven = verdict in ("proven", "promising") and bx > 0
    vendor = {int(i) for i in (vendor or {})}
    nd = len(P.days)
    rows, mats = [], []
    names = {int(i): (m or {}).get("name") for i, m in (meta or {}).items()}

    def change(row: np.ndarray, src: np.ndarray, t: int) -> float | None:
        if t - k < 0 or np.isnan(row[t]) or np.isnan(row[t - k]) or src[t] != src[t - k]:
            return None
        return float(row[t] - row[t - k])

    for j, prod in enumerate(C.products):
        r = P.row(prod)
        if r is None or not names.get(prod) or float(P.qty.get(prod, 0) or 0) < LIQUID_QTY:
            continue
        lp, sp, lc, sc = P.logp[r], P.src[r], C.logc[j], C.src[j]
        okd = np.where(~np.isnan(lp) & ~np.isnan(lc))[0]
        if not len(okd):
            continue
        t = int(okd[-1])
        x, yp = change(lc, sc, t), change(lp, sp, t)
        if x is None or yp is None or sp[t] != sc[t]:
            continue                     # never across the scan/API switch
        x_prev, yp_prev = change(lc, sc, t - 1), change(lp, sp, t - 1)
        price, cost = math.exp(lp[t]), math.exp(lc[t])
        margin = price * (1 - CUT) - cost
        name = names[prod]
        parts = sorted(C.shares.get(prod, []), key=lambda z: -z[2])
        # cost push: reagents up 10-100% (and still up yesterday), the item flat (not crashed: that's another story)
        if (math.log(1.10) <= x <= math.log(2.0) and (x_prev is None or x_prev >= math.log(1.05))
                and math.log(0.85) <= yp <= math.log(1.05)):
            moved = []
            for i, _, share in parts:
                ri = P.row(i)
                ch = change(P.logp[ri], P.src[ri], t) if ri is not None else None
                if ch is None:
                    continue
                moved.append({"item": int(i), "name": names.get(int(i)) or f"item {i}", "change": round(math.expm1(ch), 3),
                              "share": round(share, 2)})
            moved.sort(key=lambda z: -(z["change"] * z["share"]))
            top_r = [z for z in moved if z["change"] > 0.02][:2]
            why = (f"{name}: its reagents" + (f" ({', '.join(z['name'] for z in top_r)})" if top_r else "")
                   + f" are up {math.expm1(x):.0%} in {k} days, the item {math.expm1(yp):+.0%}")
            why += (f"; crafting it now costs {fmt(cost)} and it sells for {fmt(price * (1 - CUT))} after the cut,"
                    " so crafters may stop making it" if margin < 0 else f"; the crafting margin is down to {fmt(margin)}")
            rows.append({"item": int(prod), "name": name, "recipe": C.recipe[prod].name,
                         "profession": C.recipe[prod].profession, "cost_change": round(math.expm1(x), 3),
                         "item_change": round(math.expm1(yp), 3), "cost": int(round(cost)), "price": int(round(price)),
                         "margin": int(round(margin)), "gap": round(x - yp, 4),
                         "expected": round(math.expm1(bx * x), 3) if proven else None, "reagents": moved[:4],
                         "why": why + "."})
        # demand pull: the item jumped 15-100% (and was already up yesterday); its mats that you gather lag behind
        if (JUMP <= yp <= math.log(2.0) and (yp_prev is None or yp_prev >= math.log(1.05))):
            for i, _, share in parts:
                if int(i) in vendor or share < 0.15:
                    continue              # a vendor sells it: its price can't follow
                kind = _gather_kind(int(i), meta.get(int(i)) or {}, owner or set())
                if not kind:
                    continue
                ri = P.row(i)
                ch = change(P.logp[ri], P.src[ri], t) if ri is not None else None
                if ch is not None and ch >= yp:
                    continue              # it has already followed
                mats.append({"item": int(i), "name": names.get(int(i)) or f"item {i}", "kind": kind,
                             "change": None if ch is None else round(math.expm1(ch), 3), "product": int(prod),
                             "product_name": name, "product_change": round(math.expm1(yp), 3), "share": round(share, 2)})
    rows.sort(key=lambda z: -(z["expected"] if z["expected"] is not None else z["gap"]))
    best: dict[int, dict] = {}
    for m_ in sorted(mats, key=lambda z: -z["product_change"] * z["share"]):
        best.setdefault(m_["item"], m_)
    pull = ((((st or {}).get("pull") or {}).get(3) or {}).get("event") or {}) if st else {}
    follows = bool(pull.get("ci90") and pull["ci90"][0] > 0)
    lift = math.expm1(float(pull.get("diff") or 0)) if follows else 0.0
    your = []
    for m_ in list(best.values())[:8]:
        ch = "" if m_["change"] is None else f" (yours is {m_['change']:+.0%} so far)"
        m_["why"] = (f"{m_['product_name']} is up {m_['product_change']:.0%} in {k} days and {m_['name']} is "
                     f"{m_['share']:.0%} of its crafting cost{ch}: "
                     + (f"in our data reagents rose about {lift:.0%} more than similar items in the 3 days after what"
                        " they make jumped." if follows else "its price may follow.")
                     + " Keep the ones you gather and list them a little above the usual price.")
        your.append(m_)
    as_of = P.days[nd - 1].strftime("%Y-%m-%d")
    return {"watch": rows[:top], "your_mats": your, "as_of": as_of, "proven": proven}


def forecast_catch_up(rows: list[dict], horizon: int = 7, cap: float = 0.3) -> dict[int, tuple[float, float]]:
    """The expected catch-up for each watched product as (log change in total, over how many days), for the
    forecast's optional cost-push term (forecast.cost_push, off until the owner accepts the study)."""
    out = {}
    for r in rows or []:
        e = float(r.get("expected") or 0)   # None until the study proves the effect: nothing is added then
        if e > 0:
            out[int(r["item"])] = (min(math.log1p(e), cap), float(horizon))
    return out


# ---------------------------------------------------------------------------------------------- one call for the pipeline
def run(daily: pd.DataFrame, recipes: list[dict], vendor: dict, meta: dict, tags: dict[int, set], owner: set[str],
        now, settings=None) -> dict:
    """Graph + costs + study + watch, as the dashboard's data/reagents.json."""
    g = build_graph(recipes)
    P = panels(daily)
    C = costs(P, g, vendor) if P is not None else None
    st = study(P, C, meta, tags) if C is not None else {"verdict": "no data"}
    w = watch(P, C, meta, st, owner, vendor) if C is not None else {"watch": [], "your_mats": [], "as_of": None, "proven": False}
    cp = (settings.get("forecast.cost_push", {}) if settings is not None else {}) or {}
    return {"generated": now.isoformat() if hasattr(now, "isoformat") else str(now),
            "graph": {"recipes": g.n_recipes, "products": len(g.by_product), "reagents": len(g.users),
                      "priced": 0 if C is None else len(C.products)},
            "study": _compact(st), "in_forecasts": bool(cp.get("enabled")), **w}


def _compact(st: dict) -> dict:
    """The study, trimmed for the dashboard (the full one goes into research findings)."""
    def pick(h):
        p = (st.get("push") or {}).get(h) or {}
        q = (st.get("pull") or {}).get(h) or {}
        fe, ev, oos, qfe, qev = p.get("fe") or {}, p.get("event") or {}, p.get("oos") or {}, q.get("fe") or {}, q.get("event") or {}
        return {"beta": (fe.get("coef") or {}).get("x"), "ci90": (fe.get("ci90") or {}).get("x"), "n": fe.get("n"),
                "event": {k: ev.get(k) for k in ("events", "diff", "ci90", "hit")} if ev else None,
                "oos_ic": oos.get("ic"), "oos_ic_t": oos.get("ic_t"),
                "pull_beta": (qfe.get("coef") or {}).get("x"), "pull_ci90": (qfe.get("ci90") or {}).get("x"),
                "pull_event": {k: qev.get(k) for k in ("events", "diff", "ci90")} if qev else None}
    return {"verdict": st.get("verdict"), "why": st.get("why"), "beta": st.get("beta"), "days": st.get("days"),
            "products": st.get("products"), "sources": st.get("sources"),
            "by_horizon": {str(h): pick(h) for h in HORIZONS if (st.get("push") or {}).get(h) is not None},
            "subsets": st.get("subsets"), "noise": st.get("noise")}
