"""What each family wants to buy at the close of a market day.

Features are computed from the panel's columns up to and including day t only (`DayFeatures` never reads a later
column), and cached so hundreds of betters with the same lookback share the work.
"""

from __future__ import annotations

import warnings
from datetime import datetime, timedelta, timezone

import numpy as np

from .panel import Panel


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


class DayFeatures:
    """Everything a better may know at the close of day t."""

    def __init__(self, panel: Panel, t: int, ff_typ: np.ndarray, fc: dict | None = None):
        self.p, self.t = panel, t
        self.typ = panel.typ[:, t]
        self.qty = panel.qty[:, t]
        self.sold = panel.sold[:, t]
        self.ff = ff_typ[:, : t + 1]
        self.fc = fc or {}
        self.floor = panel.floor[:, t] if panel.floor is not None else np.zeros(len(self.typ))
        self._c: dict = {}
        lo = max(0, t - 6)
        seen = np.sum(~np.isnan(panel.typ[:, lo: t + 1]), axis=1)
        # tradable: seen today and on at least 4 of the last 7 days, at 5c or more
        self.eligible = (~np.isnan(self.typ)) & (self.typ >= 5) & (seen >= 4)
        self.weekday = datetime.fromisoformat(panel.days[t]).weekday()

    def _win(self, a: np.ndarray, n: int) -> np.ndarray:
        return a[:, max(0, self.t - n): self.t]

    def _q(self, k, fn):
        if k not in self._c:
            with warnings.catch_warnings():
                warnings.simplefilter("ignore", RuntimeWarning)
                self._c[k] = fn()
        return self._c[k]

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
        return self._q(("qmed", n), lambda: np.nanmedian(self._win(self.p.qty, n), axis=1)
                       if self.t > 0 else np.full(len(self.typ), np.nan))

    def smed(self, n: int) -> np.ndarray:
        return self._q(("smed", n), lambda: np.nanmedian(self._win(self.p.sold, n), axis=1)
                       if self.t > 0 else np.full(len(self.typ), np.nan))

    def listed_value(self) -> np.ndarray:
        return self._q(("value",), lambda: np.nan_to_num(self.typ) * np.nan_to_num(self.qty))

    def event_days(self) -> np.ndarray:
        if self.p.event_days is None:
            return np.full(len(self.typ), np.nan)
        return self.p.event_days[:, self.t]

    def forecast_return(self, h: int) -> np.ndarray:
        m = self.fc.get(int(h))
        if m is None:
            return np.full(len(self.typ), np.nan)
        return self._q(("fc", h), lambda: m[:, self.t] / self.typ - 1)


def _rank_frac(vals: np.ndarray, mask: np.ndarray, q: float, top: bool) -> np.ndarray:
    """True for the best (top) or worst q fraction of vals among mask (at least one item)."""
    out = np.zeros(len(vals), dtype=bool)
    idx = np.where(mask & ~np.isnan(vals))[0]
    if len(idx) < 5:
        return out
    k = max(1, int(round(q * len(idx))))
    order = idx[np.argsort(vals[idx])]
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
            ratio = f.qty / f.qmed(g["n"])
            ok = (ratio <= g["s"]) & (np.abs(f.ret(2)) <= g["mv"])
            return np.where(ok, -ratio, np.nan)
        if fam == "flood":
            ratio = f.qty / f.qmed(g["n"])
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
