"""What each family wants to buy at the close of a market day.

Features are computed from the panel's columns up to and including day t only (`DayFeatures` never reads a later
column), and cached so hundreds of betters with the same lookback share the work. A `House` (world.py) adds what
some families need beyond one item's own prices: the market's daily move (regimes), the other side of the counter
(arbitrage), matched pairs, recipes, and the learned families' standardized feature matrix.
"""

from __future__ import annotations

import warnings
from datetime import date, datetime, timedelta, timezone

import math

import numpy as np

from .panel import MIN_DAYS, MIN_PRICE, Panel

UNDERCUT = 0.97
RESET_WEEKDAY = 1          # Tuesday (settings time.weekly_reset); the market day the weekly reset falls in

# The learned families' inputs, in order (standardized across today's tradable items; docs/LAB.md)
LEARNED_FEATURES = [
    ("dip", "price vs its 7-day median, in deviations"), ("r1", "1-day change"), ("r3", "3-day change"),
    ("r7", "7-day change"), ("brk", "price vs its 14-day high"), ("qty", "listings vs their 7-day median"),
    ("sold", "sales vs their 7-day median"), ("floor", "price vs what a merchant pays"), ("vol", "7-day wobble"),
    ("sqz", "3-day wobble vs 14-day wobble"), ("rsi", "14-day up-days vs down-days"), ("event", "an event soon"),
    ("level", "price level"), ("liq", "gold listed"), ("grel", "7-day change vs its group"),
    ("craft", "price vs its materials"), ("xprem", "price vs the goblin auction house"),
]
N_LEARNED = len(LEARNED_FEATURES)


def ffill(a: np.ndarray) -> np.ndarray:
    """Forward-fill along days (causal: a value only moves to later days)."""
    out = a.copy()
    n, m = out.shape
    if m == 0:
        return out
    idx = np.where(~np.isnan(out), np.arange(m)[None, :], 0)
    np.maximum.accumulate(idx, axis=1, out=idx)
    out = out[np.arange(n)[:, None], idx]
    return out


def _robust_z(x: np.ndarray, mask: np.ndarray) -> np.ndarray:
    """(x - median) / (1.4826 MAD) over the masked items, clipped to +-4; NaN and constant columns become 0."""
    out = np.zeros_like(x, dtype=float)
    v = x[mask]
    v = v[~np.isnan(v)]
    if len(v) < 5:
        return out
    med = float(np.median(v))
    mad = float(np.median(np.abs(v - med))) * 1.4826
    if mad <= 1e-12:
        sd = float(np.std(v))
        if sd <= 1e-12:
            return out
        mad = sd
    z = (x - med) / mad
    z = np.clip(np.nan_to_num(z, nan=0.0, posinf=4.0, neginf=-4.0), -4, 4)
    return z


class DayFeatures:
    """Everything a better may know at the close of day t."""

    def __init__(self, panel: Panel, t: int, ff_typ: np.ndarray, fc: dict | None = None, hx=None,
                 reset_weekday: int = RESET_WEEKDAY):
        self.p, self.t, self.hx = panel, t, hx
        self.typ = panel.typ[:, t]
        self.qty = panel.qty[:, t]
        self.sold = panel.sold[:, t]
        self.dep = panel.depth if panel.depth is not None else panel.qty     # supply near the lowest price
        self.depth = self.dep[:, t]
        self.typ0 = np.nan_to_num(self.typ)
        self.qty0 = np.nan_to_num(self.depth)
        self.ff_all = ff_typ
        self.ff = ff_typ[:, : t + 1]
        self.fc = fc or {}
        self.floor = panel.floor[:, t] if panel.floor is not None else np.zeros(len(self.typ))
        self.cut = float(getattr(hx, "cut", 0.05))
        self.reset_weekday = int(reset_weekday)
        self._c: dict = {}
        lo = max(0, t - 6)
        seen = np.sum(~np.isnan(panel.typ[:, lo: t + 1]), axis=1)
        good = panel.good[:, t] if panel.good is not None else np.sum(np.nan_to_num(panel.typ[:, : t + 1]) >= MIN_PRICE, axis=1)
        # tradable: seen today and on at least 4 of the last 7 days, at 5c or more, with 3 such days so far
        self.eligible = (~np.isnan(self.typ)) & (self.typ >= MIN_PRICE) & (seen >= 4) & (good >= MIN_DAYS)
        self.day = panel.days[t]
        self.weekday = datetime.fromisoformat(panel.days[t]).weekday()

    def _win(self, a: np.ndarray, n: int) -> np.ndarray:
        return a[:, max(0, self.t - n): self.t]

    def _q(self, k, fn):
        if k not in self._c:
            with warnings.catch_warnings():
                warnings.simplefilter("ignore", RuntimeWarning)
                self._c[k] = fn()
        return self._c[k]

    # ------------------------------------------------------------------ one item's own history
    def base(self, n: int) -> np.ndarray:
        """Median typical price of the previous n days (not today), with at least half of them seen."""
        def f():
            w = self._win(self.p.typ, n)
            ok = np.sum(~np.isnan(w), axis=1) >= max(2, (n + 1) // 2)
            return np.where(ok, np.nanmedian(w, axis=1), np.nan) if w.shape[1] else np.full(len(self.typ), np.nan)
        return self._q(("base", n), f)

    def mad(self, n: int) -> np.ndarray:
        """Robust deviation of log prices over the previous n days (at least 3%)."""
        def f():
            w = self._win(self.p.typ, n)
            if not w.shape[1]:
                return np.full(len(self.typ), np.nan)
            lw = np.log(np.clip(w, 1, None))
            dev = np.abs(lw - np.nanmedian(lw, axis=1)[:, None])
            return np.maximum(np.nanmedian(dev, axis=1) * 1.4826, 0.03)
        return self._q(("mad", n), f)

    def ret(self, n: int) -> np.ndarray:
        """Change of the (carried-forward) typical price over n days, only where today was seen."""
        def f():
            if self.t - n < 0:
                return np.full(len(self.typ), np.nan)
            r = self.ff[:, self.t] / self.ff[:, self.t - n] - 1
            return np.where(np.isnan(self.typ), np.nan, r)
        return self._q(("ret", n), f)

    def high(self, n: int) -> np.ndarray:
        return self._q(("high", n), lambda: np.nanmax(self._win(self.p.typ, n), axis=1)
                       if self.t > 0 else np.full(len(self.typ), np.nan))

    def qmed(self, n: int) -> np.ndarray:
        """Median supply near the lowest price over the previous n days (listings when depth isn't known)."""
        return self._q(("qmed", n), lambda: np.nanmedian(self._win(self.dep, n), axis=1)
                       if self.t > 0 else np.full(len(self.typ), np.nan))

    def smed(self, n: int) -> np.ndarray:
        return self._q(("smed", n), lambda: np.nanmedian(self._win(self.p.sold, n), axis=1)
                       if self.t > 0 else np.full(len(self.typ), np.nan))

    def listed_value(self) -> np.ndarray:
        return self._q(("value",), lambda: self.typ0 * self.qty0)

    def dlog(self, n: int) -> np.ndarray:
        """Daily log changes of the carried-forward price over the last n days, today included (items x n)."""
        def f():
            lo = max(0, self.t - n)
            w = np.log(np.clip(self.ff[:, lo: self.t + 1], 1, None))
            return np.diff(w, axis=1) if w.shape[1] > 1 else np.zeros((len(self.typ), 0))
        return self._q(("dlog", n), f)

    def vol(self, n: int) -> np.ndarray:
        """Wobble: deviation of the daily log changes over the last n days (needs half of them; at least 0.5%)."""
        def f():
            d = self.dlog(n)
            ok = np.sum(~np.isnan(d), axis=1) >= max(2, n // 2)
            v = np.nanstd(d, axis=1) if d.shape[1] else np.full(len(self.typ), np.nan)
            return np.where(ok & ~np.isnan(self.typ), np.maximum(v, 0.005), np.nan)
        return self._q(("vol", n), f)

    def rsi(self, n: int) -> np.ndarray:
        """Relative strength over n days: up-moves as a share of all moves (0-100); NaN without moves."""
        def f():
            d = self.dlog(n)
            up = np.nansum(np.clip(d, 0, None), axis=1)
            dn = np.nansum(np.clip(-d, 0, None), axis=1)
            tot = up + dn
            out = np.where(tot > 1e-9, 100 * up / np.where(tot > 1e-9, tot, 1), np.nan)
            return np.where(np.isnan(self.typ) | (np.sum(~np.isnan(d), axis=1) < max(2, n // 2)), np.nan, out)
        return self._q(("rsi", n), f)

    def event_days(self) -> np.ndarray:
        if self.p.event_days is None:
            return np.full(len(self.typ), np.nan)
        return self.p.event_days[:, self.t]

    def forecast_return(self, h: int) -> np.ndarray:
        m = self.fc.get(int(h))
        if m is None or m.shape[1] <= self.t:
            return np.full(len(self.typ), np.nan)
        return self._q(("fc", h), lambda: m[:, self.t] / self.typ - 1)

    # ------------------------------------------------------------------ the market and other houses
    def regime(self, kind: str) -> bool:
        """The market's own mood: up / down over the last week (median daily move of all items), or calm (this
        week's wobble of the market under the last four weeks')."""
        if kind in ("", "any", None):
            return True
        if self.hx is None:
            return False
        idx = self.hx.index_returns()[: self.t + 1]
        w = idx[max(1, self.t - 6): self.t + 1]
        if not len(w):
            return False
        if kind == "up":
            return float(np.sum(w)) > 0
        if kind == "down":
            return float(np.sum(w)) < 0
        if kind == "calm":
            long = idx[max(1, self.t - 27): self.t + 1]
            return len(long) >= 10 and float(np.std(w)) <= float(np.std(long))
        return True

    def src_typ(self) -> np.ndarray | None:
        if self.hx is None:
            return None
        b = self.hx.src_bar(self.t)
        return None if b is None else b[0]

    def craft_cost(self) -> np.ndarray:
        if self.hx is None:
            return np.full(len(self.typ), np.nan)
        return self.hx.craft_cost(self.t)

    def pair_score(self, n: int, z: float, kinds: str) -> np.ndarray:
        """Matched pairs: when the price ratio of a pair sits z deviations off its n-day median, the cheap side
        (both seen today). Score = how far off, per item (the strongest of its pairs)."""
        def f():
            out = np.full(len(self.typ), np.nan)
            hx = self.hx
            if hx is None or not len(hx.pair_a):
                return out
            sel = np.array([kinds == "both" or k == kinds for k in hx.pair_kind], dtype=bool) & hx.pairs_live(self.t)
            a, b = hx.pair_a[sel], hx.pair_b[sel]
            if not len(a):
                return out
            lt = np.log(np.clip(self.p.typ[:, : self.t + 1], 1, None))
            s = lt[b] - lt[a]                                 # pairs x days
            hist = s[:, max(0, self.t - n): self.t]
            ok = np.sum(~np.isnan(hist), axis=1) >= max(3, n // 2)
            med = np.nanmedian(hist, axis=1)
            mad = np.maximum(np.nanmedian(np.abs(hist - med[:, None]), axis=1) * 1.4826, 0.03)
            zz = (s[:, self.t] - med) / mad
            zz = np.where(ok, zz, np.nan)
            cheap_b = zz <= -z
            cheap_a = zz >= z
            for rows, mask, val in ((b, cheap_b, -zz), (a, cheap_a, zz)):
                for r, v in zip(rows[mask], val[mask]):
                    if np.isnan(out[r]) or v > out[r]:
                        out[r] = v
            return out
        return self._q(("pairs", n, z, kinds), f)

    def margin_reagents(self, m: float, n: int) -> np.ndarray:
        """Materials of goods that sell far above what their materials cost: per reagent, the best margin
        (product price / material cost - 1) of the recipes it feeds, where that margin held for n days."""
        def f():
            out = np.full(len(self.typ), np.nan)
            hx = self.hx
            if hx is None or hx.recipe_R is None or not len(hx.recipe_prod):
                return out
            margins = []
            for k in range(n):
                t = self.t - k
                if t < 0:
                    return out
                cost = hx.craft_cost(t)
                margins.append(hx.ff[:, t] / cost - 1)
            mg = np.nanmin(np.vstack(margins), axis=0)        # the worst of the n days, per product
            rec = mg[hx.recipe_prod]
            good = ~np.isnan(rec) & (rec >= m)
            if not good.any():
                return out
            R = hx.recipe_R[good] > 0
            sc = np.where(R, rec[good][:, None], -np.inf).max(axis=0)
            out = np.where(np.isfinite(sc), sc, np.nan)
            return out
        return self._q(("mats", m, n), f)

    def cost_push(self, k: int, r: float, mv: float) -> np.ndarray:
        """Crafted goods whose cheapest recipe's material cost rose by r to 100% over k days, and was already up the
        day before (one odd scan can't do it), while the good moved less than mv. Score: cost move - price move."""
        def f():
            out = np.full(len(self.typ), np.nan)
            hx, t = self.hx, self.t
            if hx is None or hx.recipe_R is None or not len(hx.recipe_prod) or t - k < 0 or k < 2:
                return out
            with np.errstate(invalid="ignore", divide="ignore"):
                c0, c1, ck = hx.craft_cost(t), hx.craft_cost(t - 1), hx.craft_cost(t - k)
                dc = np.log(c0 / ck)
                dc1 = np.log(c1 / ck)
                dp = np.log(self.typ / hx.ff[:, t - k])
            ok = (dc >= math.log1p(r)) & (dc <= math.log(2.0)) & (dc1 > 0) & (np.abs(dp) < math.log1p(mv))
            return np.where(ok, dc - dp, np.nan)
        return self._q(("cpush", k, r, mv), f)

    def demand_pull(self, k: int, j: float, mv: float, sh: float) -> np.ndarray:
        """Materials of crafted goods that jumped by j or more over k days (already up the day before) while the
        material, worth at least sh of the good's material cost, moved less than mv. Score: the good's jump minus the
        material's move, the best over the goods it goes into."""
        def f():
            out = np.full(len(self.typ), np.nan)
            hx, t = self.hx, self.t
            if hx is None or hx.recipe_R is None or not len(hx.recipe_prod) or t - k < 0 or k < 2:
                return out
            ff = hx.ff
            with np.errstate(invalid="ignore", divide="ignore"):
                lk = np.log(ff[:, t - k])
                dp = np.log(ff[:, t]) - lk
                dp1 = np.log(ff[:, t - 1]) - lk
                dm = np.log(self.typ) - lk
            prod = hx.recipe_prod
            # only recipes that exist today: the good and every AH material admitted (world.House.recipes_live)
            up = (dp[prod] >= math.log1p(j)) & (dp1[prod] > 0) & hx.recipes_live(t)
            if not up.any():
                return out
            R = hx.recipe_R[up]
            px = np.nan_to_num(ff[:, t])
            cost = R @ px + hx.recipe_vendor[up]
            with np.errstate(invalid="ignore", divide="ignore"):
                share = R * px[None, :] / cost[:, None]
            ok = (share >= sh) & (dm < math.log1p(mv))[None, :] & hx.admitted(t)[None, :]
            gap = dp[prod][up][:, None] - dm[None, :]
            sc = np.where(ok, gap, -np.inf).max(axis=0)
            return np.where(np.isfinite(sc), sc, np.nan)
        return self._q(("pull", k, j, mv, sh), f)

    # ------------------------------------------------------------------ the learned families
    def learned(self) -> np.ndarray:
        """items x N_LEARNED: the learned families' inputs, standardized across today's tradable items."""
        hx = self.hx
        key = ("L", self.t)
        if hx is not None and key in hx.cache:
            return hx.cache[key]

        def f():
            with np.errstate(invalid="ignore", divide="ignore"):
                lt = np.log(np.clip(self.typ, 1, None))
                cols = []
                cols.append((lt - np.log(np.clip(self.base(7), 1, None))) / self.mad(7))
                for n in (1, 3, 7):
                    cols.append(np.log1p(self.ret(n)))
                cols.append(self.typ / self.high(14) - 1)
                cols.append(np.log(np.clip(self.depth, 1, None) / np.clip(self.qmed(7), 1, None)))
                sm = self.smed(7)
                cols.append(np.where(np.isnan(self.sold) | np.isnan(sm), np.nan, np.log1p(self.sold) - np.log1p(sm)))
                cols.append(np.where(self.floor > 0, np.clip(np.log(np.clip(self.typ, 1, None) / np.where(self.floor > 0, self.floor, 1)), -1, 2), np.nan))
                cols.append(self.vol(7))
                cols.append(np.log(self.vol(3) / self.vol(14)))
                cols.append((self.rsi(14) - 50) / 50)
                ev = self.event_days()
                cols.append(np.where((ev >= 0) & (ev <= 30), np.exp(-ev / 7), 0.0))
                cols.append(lt)
                cols.append(np.log1p(self.listed_value()))
                r7 = np.log1p(self.ret(7))
                grel = np.full(len(self.typ), np.nan)
                for g, mask in self.p.groups.items():
                    if g == "all":
                        continue
                    sel = mask & self.eligible & ~np.isnan(r7)
                    if sel.sum() >= 5:
                        med = float(np.median(r7[sel]))
                        put = mask & np.isnan(grel)
                        grel[put] = r7[put] - med
                cols.append(grel)
                cc = self.craft_cost()
                cols.append(np.where(cc > 0, np.clip(np.log(np.clip(self.typ, 1, None) / np.where(cc > 0, cc, 1)), -2, 2), np.nan))
                src = self.src_typ()
                cols.append(np.full(len(self.typ), np.nan) if src is None else
                            np.clip(np.log(np.clip(self.typ, 1, None) / np.clip(src, 1, None)), -2, 2))
            X = np.zeros((len(self.typ), N_LEARNED))
            for j, c in enumerate(cols):
                X[:, j] = _robust_z(np.asarray(c, dtype=float), self.eligible)
            return X

        X = self._q(("learned",), f)
        if hx is not None:
            hx.cache[key] = X
        return X

    def ridge_pred(self, h: int, L: int, lam: float) -> np.ndarray:
        """A straight-line model of the next h days' change (vs the market), fitted on the last L days that have
        known outcomes, refitted each Monday; its prediction for today's items (NaN where untradable)."""
        hx = self.hx
        if hx is None:
            return np.full(len(self.typ), np.nan)
        d = date.fromisoformat(self.day)
        anchor_day = (d - timedelta(days=d.weekday())).isoformat()
        ta = self.p.day_index(anchor_day)
        if ta is None:
            ta = 0
        key = ("ridge", ta, int(h), int(L), float(lam))
        if key not in hx.cache:
            hx.cache[key] = fit_ridge(self.p, hx, ta, int(h), int(L), float(lam), self.fc, self.reset_weekday)
        w = hx.cache[key]
        if w is None:
            return np.full(len(self.typ), np.nan)
        pred = self.learned() @ w
        return np.where(self.eligible, pred, np.nan)


def learned_at(panel: Panel, hx, t: int, fc: dict | None = None, reset_weekday: int = RESET_WEEKDAY) -> tuple[np.ndarray, np.ndarray]:
    """(features, eligible) for day t, through the house cache."""
    key = ("L", t)
    f = DayFeatures(panel, t, hx.ff, fc, hx, reset_weekday)
    X = hx.cache[key] if key in hx.cache else f.learned()
    return X, f.eligible


def fit_ridge(panel: Panel, hx, ta: int, h: int, L: int, lam: float, fc=None, reset_weekday: int = RESET_WEEKDAY):
    """Ridge weights from samples (item, day d) with d + h <= ta (the outcome is known at the anchor day): features
    at d, target = log change over the next h days minus that day's median change. lam is per sample."""
    Xs, ys = [], []
    for d in range(max(0, ta - L), ta - h + 1):
        if d + h > ta or d < 0:
            continue
        X, ok = learned_at(panel, hx, d, fc, reset_weekday)
        a, b = hx.ff[:, d], panel.typ[:, d + h]
        with np.errstate(invalid="ignore", divide="ignore"):
            y = np.log(np.clip(b, 1, None)) - np.log(np.clip(a, 1, None))
        sel = ok & ~np.isnan(y)
        if sel.sum() < 10:
            continue
        yy = y[sel] - np.median(y[sel])
        Xs.append(X[sel])
        ys.append(np.clip(yy, -1.5, 1.5))
    if not Xs:
        return None
    X = np.vstack(Xs)
    y = np.concatenate(ys)
    n = len(y)
    if n < 50:
        return None
    A = X.T @ X + lam * n * np.eye(X.shape[1])
    return np.linalg.solve(A, X.T @ y)


def _rank_frac(vals: np.ndarray, mask: np.ndarray, q: float, top: bool) -> np.ndarray:
    """True for the best (top) or worst q fraction of vals among mask (at least one item)."""
    out = np.zeros(len(vals), dtype=bool)
    idx = np.where(mask & ~np.isnan(vals))[0]
    if len(idx) < 5:
        return out
    k = max(1, int(round(q * len(idx))))
    order = idx[np.argsort(vals[idx], kind="stable")]
    out[order[-k:] if top else order[:k]] = True
    return out


def family_score(g: dict, f: DayFeatures, group_mask: np.ndarray) -> np.ndarray:
    """Signal strength per item (NaN = no signal) for one genome at the close of day t."""
    fam = g["family"]
    nan = np.full(len(f.typ), np.nan)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", RuntimeWarning)
        if fam == "dip":
            z = (np.log(np.clip(f.typ, 1, None)) - np.log(np.clip(f.base(g["n"]), 1, None))) / f.mad(g["n"])
            return np.where(z <= -g["k"], -z, np.nan)
        if fam == "drop":
            r = f.ret(g["w"])
            return np.where(r <= -g["d"], -r, np.nan)
        if fam in ("laggard", "leader"):
            r = f.ret(g["n"])
            sel = _rank_frac(r, group_mask & f.eligible, g["q"], top=fam == "leader")
            if fam == "laggard":
                sel &= r < 0
                return np.where(sel, -r, np.nan)
            sel &= r > 0
            return np.where(sel, r, np.nan)
        if fam == "trend":
            r = f.ret(g["n"])
            return np.where(r >= g["m"], r, np.nan)
        if fam == "breakout":
            x = f.typ / f.high(g["n"]) - 1
            return np.where(x >= g["b"], x, np.nan) if f.t >= 3 else nan
        if fam == "scarce":
            ratio = f.depth / f.qmed(g["n"])
            ok = (ratio <= g["s"]) & (np.abs(f.ret(2)) <= g["mv"])
            return np.where(ok, -ratio, np.nan)
        if fam == "flood":
            ratio = f.depth / f.qmed(g["n"])
            chg = f.typ / f.base(g["n"]) - 1
            return np.where((ratio >= g["f"]) & (chg <= -g["d"]), -chg, np.nan)
        if fam == "demand":
            sm = f.smed(g["n"])
            ratio = np.where(sm > 0, f.sold / sm, np.nan)
            ok = (ratio >= g["r"]) & (np.abs(f.ret(2)) <= g["mv"]) & (f.sold >= 5)
            return np.where(ok, ratio, np.nan)
        if fam == "event":
            ev = f.event_days()
            return np.where((ev >= g["d1"]) & (ev <= g["d2"]), 1.0 / np.maximum(ev, 0.5), np.nan)
        if fam == "weekday":
            if f.weekday != g["wb"]:
                return nan
            return np.where(f.eligible, f.listed_value(), np.nan)
        if fam == "forecast":
            er = f.forecast_return(g["h"])
            return np.where(er >= g["f"], er, np.nan)
        if fam == "floor":
            fl = f.floor
            ok = (fl > 0) & (f.typ <= fl * (1 + g["f"]))
            return np.where(ok, fl / f.typ, np.nan)
        if fam == "arb":
            src = f.src_typ()
            if src is None:
                return nan
            edge = f.typ * UNDERCUT * (1 - f.cut) / src - 1      # selling at home after the cut vs buying there
            return np.where(edge >= g["g"], edge, np.nan)
        if fam == "pairs":
            return f.pair_score(int(g["n"]), float(g["z"]), g["pk"])
        if fam == "undercost":
            cost = f.craft_cost()
            ratio = f.typ / cost
            return np.where(ratio <= 1 + g["m"], 1 / ratio, np.nan)
        if fam == "mats":
            return f.margin_reagents(float(g["m"]), int(g["n"]))
        if fam == "costpush":
            return f.cost_push(int(g["k"]), float(g["r"]), float(g["mv"]))
        if fam == "pull":
            return f.demand_pull(int(g["k"]), float(g["j"]), float(g["mv"]), float(g["sh"]))
        if fam == "squeeze":
            ratio = f.vol(g["ns"]) / f.vol(g["nl"])
            brk = f.typ / f.high(g["ns"]) - 1
            return np.where((ratio <= g["s"]) & (brk >= g["b"]), 1 / ratio, np.nan)
        if fam == "rsi":
            r = f.rsi(g["n"])
            return np.where(r <= g["lo"], g["lo"] - r + 1, np.nan)
        if fam == "reset":
            if (f.weekday - f.reset_weekday) % 7 != g["bd"] % 7 or f.t < 7:
                return nan
            ratio = f.depth / f.dep[:, f.t - 7]
            return np.where(f.eligible & (ratio <= g["s"]), -np.nan_to_num(ratio, nan=9.0), np.nan)
        if fam == "ridge":
            pred = f.ridge_pred(g["h"], g["L"], g["lam"])
            return np.where(pred >= g["thr"], pred, np.nan)
    return nan


def forecast_matrix(rows: list[dict], panel: Panel, boundary_hour: int = 10) -> dict[int, np.ndarray]:
    """{horizon days: items x days of forecast medians}, from logged forecasts (learn/forecasts). A forecast made
    during market day d (which ends at the boundary hour the next UTC day) counts at the close of d."""
    out: dict[int, np.ndarray] = {}
    if not rows or not panel.days:
        return out
    pos = {int(i): k for k, i in enumerate(panel.items)}
    dpos = {d: k for k, d in enumerate(panel.days)}
    latest: dict[tuple, tuple] = {}
    for r in rows:
        try:
            h = int(round(float(r.get("h_days") or 0)))
            item = int(r["item"])
            made = datetime.fromisoformat(str(r["made"]).replace("Z", "+00:00"))
        except (KeyError, TypeError, ValueError):
            continue
        if h not in (3, 7) or item not in pos or r.get("median") in (None, ""):
            continue
        made = made if made.tzinfo else made.replace(tzinfo=timezone.utc)
        day = (made.astimezone(timezone.utc) - timedelta(hours=boundary_hour)).strftime("%Y-%m-%d")
        if day not in dpos:
            continue
        k = (h, item, day)
        if k not in latest or made > latest[k][0]:
            latest[k] = (made, float(r["median"]))
    for (h, item, day), (_, med) in latest.items():
        m = out.setdefault(h, np.full((len(panel.items), len(panel.days)), np.nan))
        m[pos[item], dpos[day]] = med
    return out
