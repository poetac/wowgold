"""Causal walk-forward backtest of the price forecast (forecast.forecast_items) against simple baselines.

What it does
------------
For each house, the hourly snapshots (the releases' archive files ``h<house>_<YYYY-MM-DD>.csv.gz``, optionally
extended by the data branch's ``hourly/<house>/...`` rows after the archive's last hour) are read into one frame.
From the first snapshot that has ``warmup_h`` hours of history before it, an ORIGIN is taken every ``step_h`` hours.
At each origin ``now`` every forecaster sees only rows with ``ts <= now``:

* ``hist``  the hourly rows up to ``now`` (selected items only, the data branch's hourly columns, ``ts`` UTC),
* ``view``  the market view built the way the live pipeline builds ``ctx.view`` (pipeline.analyze):
            ``analytics.market_view(hist, lookback_days=bets.swing_lookback_days)``, unpriced rows dropped,
            ``analytics.attach_meta`` (tags, cap) from the data branch's item metadata and config/universe.yaml.
            The Auctionator daily view the live run merges in for house 114 is left out (it only fills items with
            under 24 hours of API history, which the liquidity filter below excludes anyway).

and is asked for the price ``h`` days after ``now`` for every horizon ``h`` (fractional days allowed).

The TARGET is the median of ``mkt`` (or ``min`` with ``target="min"``) over the snapshots within ``window_h`` hours
of ``now + h`` (default +-1 h, about three snapshots: robust to one odd hour, still a point in time). The live
scorecard (forecast.score_forecasts) uses +-3 h; pass ``window_h=3`` to match it.

Items: the liquid ones, chosen causally from the warm-up hours only (present with ``mkt > 0`` in at least
``min_presence`` of the snapshots before the first origin), optionally sampled down to ``max_items`` with a fixed
seed. The same items are scored at every origin (no survivorship from the future).

Forecaster interface (for variants)
-----------------------------------
A forecaster is a plain function::

    def my_forecaster(hist: pd.DataFrame, view: pd.DataFrame, now: pd.Timestamp, horizons: tuple[float, ...],
                      env: BacktestEnv) -> pd.DataFrame:
        ...
        return DataFrame with columns  item (int), h (float, one of `horizons`), median, p10, p90  (copper)

* ``hist`` and ``view`` are as above and must not be modified (they are shared by all forecasters at an origin).
* ``now`` is the origin (the last snapshot's time, a tz-aware pandas Timestamp).
* ``p10`` / ``p90`` may be NaN: the row then counts for the point metrics but not for coverage, pinball or CRPS.
* ``env`` carries the live inputs: ``env.calendar``, ``env.priors``, ``env.settings`` (dict), ``env.meta``,
  ``env.universe``, ``env.launch``, ``env.house``, ``env.drift`` (the causal market drift at ``now``),
  ``env.recurring``, ``env.band_scale``, and ``env.engine(view, hist, now, horizons, **kw)`` which returns the live
  engine's points in this format (``kw`` goes to ``forecast_items``, e.g. ``band_scale=1.5``), so a variant can wrap or
  post-process the engine. ``env.cache`` is a dict the variant may use to keep state across origins of one house
  (origins are visited in time order).

Register one from the command line with ``--variant package.module:function`` or ``--variant path/to/file.py:function``
(optionally ``...:function=name``); in code, ``REGISTRY[name] = function``.

Built in: ``engine`` (forecast_items with the real calendar/priors and the settings' recurring/band_scale switches),
``engine_v2`` / ``engine_v2_x`` (the same with forecast.model v2, and with its cross-house offset from the other
houses' hourly archive rows; ``wowgold.backtest:engine_v2_xd`` takes the other houses' daily rows instead),
``naive_last`` (the last snapshot's mkt), ``naive_med12`` / ``naive_med24`` (median mkt of the last 12/24 h; 12 h is the
engine's own level). The naive bands are the 10th/90th percentiles of the house's pooled log change over the same lag
seen in the history so far (scaled by sqrt(time) when the history is shorter than the lag).

Scores (per forecaster, horizon and house, and pooled over houses): n, median absolute log error (and as a %, the
live scorecard's "miss"), mean absolute log error, bias (median and mean signed log error, forecast minus actual),
skill vs ``naive_last`` on identical rows (1 - median|e| / median|e_naive|, the live scorecard's definition), p10-p90
coverage, median interval width (log p90/p10), mean pinball loss at q = 0.1/0.5/0.9 on log prices and the CRPS
approximation 2/3 * (sum of the three), a per-origin-market-day breakdown, and bootstrap confidence intervals for
the skill and the mean-abs-error difference between pairs of forecasters, resampling origin market days and
(house, item) clusters independently (two-way cluster bootstrap). With only a few market days of history the day
dimension is coarse: read the per-day table before trusting a pooled number.
"""

from __future__ import annotations

import importlib
import importlib.util
import math
import os
import time
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Callable

import numpy as np
import pandas as pd

from .analytics import attach_meta, commodity_ids, index_drift_per_week, market_index, market_view
from .config import REPO_ROOT, load_yaml
from .store import HOURLY_COLUMNS

DEFAULT_HORIZONS = (0.25, 0.5, 1.0, 2.0, 3.0)
TS_FORMAT = "%Y-%m-%dT%H:%MZ"
QS = (0.1, 0.5, 0.9)
Forecaster = Callable[..., pd.DataFrame]
REGISTRY: dict[str, Forecaster] = {}


def register(name: str):
    def deco(fn: Forecaster) -> Forecaster:
        REGISTRY[name] = fn
        return fn
    return deco


# ------------------------------------------------------------------------------------------------ loading
_KEEP = set(HOURLY_COLUMNS)


def _read_hourly(path: Path, items: set[int] | None = None) -> pd.DataFrame:
    df = pd.read_csv(path, usecols=lambda c: c in _KEEP)
    df = df[[c for c in HOURLY_COLUMNS if c in df.columns]]
    if items is not None:
        df = df[df["item"].isin(items)]
    return df


def load_house(house: int, archives: Path | str, extend: Path | str | None = None,
               items: set[int] | None = None) -> pd.DataFrame:
    """Every archive day of `house` in one hourly frame (`ts` as UTC timestamps, sorted by item, ts). With `extend`
    (a copy of the data branch), its `hourly/<house>/*/*.csv` rows after the archive's last hour are appended for the
    items the archive has (the data branch keeps tracked items only). `items` keeps only those items, file by file
    (an archive day holds every item, ~170k rows: a month of them would not fit the runner's memory unfiltered)."""
    files = sorted(Path(archives).glob(f"h{int(house)}_*.csv.gz"))
    if not files:
        raise FileNotFoundError(f"no archive files for house {house} in {archives}")
    items = {int(i) for i in items} if items is not None else None
    df = pd.concat([_read_hourly(p, items) for p in files], ignore_index=True)
    df["ts"] = pd.to_datetime(df["ts"], utc=True, format=TS_FORMAT, errors="coerce")
    df = df.dropna(subset=["ts"])
    if extend is not None:
        d = Path(extend) / "hourly" / str(int(house))
        ext = sorted(d.glob("*/*.csv")) + sorted(d.glob("*/*.csv.gz")) if d.exists() else []
        if ext:
            last = df["ts"].max()
            known = set(df["item"].unique().tolist())
            more = pd.concat([_read_hourly(p, known) for p in ext], ignore_index=True)
            more["ts"] = pd.to_datetime(more["ts"], utc=True, format=TS_FORMAT, errors="coerce")
            more = more[more["ts"] > last]
            if not more.empty:
                df = pd.concat([df, more], ignore_index=True)
    return df.drop_duplicates(["ts", "item"], keep="last").sort_values(["item", "ts"]).reset_index(drop=True)


def archive_end(archives: Path | str, house: int) -> pd.Timestamp:
    last = sorted(Path(archives).glob(f"h{int(house)}_*.csv.gz"))[-1]
    ts = pd.read_csv(last, usecols=["ts"])["ts"]
    return pd.to_datetime(ts, utc=True, format=TS_FORMAT, errors="coerce").max()


def select_items(hourly: pd.DataFrame, warmup_h: float = 24.0, min_presence: float = 0.8,
                 max_items: int | None = None, seed: int = 0, min_sold: float = 0.0,
                 only: set[int] | None = None) -> list[int]:
    """Liquid items, judged on the warm-up hours only (causal): present with mkt > 0 in `min_presence` of them and,
    with `min_sold`, at least that many sales (sold_lo) counted in them. `only` restricts to a given set first (e.g.
    the data branch's tracked items)."""
    first = hourly["ts"].min()
    warm = hourly[hourly["ts"] < first + pd.Timedelta(hours=warmup_h)]
    w = warm[warm["mkt"] > 0]
    n_ts = max(int(warm["ts"].nunique()), 1)
    pres = w.groupby("item")["ts"].nunique() / n_ts
    keep = pres >= min_presence
    if min_sold > 0 and "sold_lo" in warm:
        sold = warm[warm["sold_lo"] > 0].groupby("item")["sold_lo"].sum().reindex(pres.index).fillna(0)
        keep &= sold >= min_sold
    items = sorted(int(i) for i in pres.index[keep] if only is None or int(i) in only)
    if max_items and len(items) > max_items:
        rng = np.random.default_rng(seed)
        items = sorted(int(i) for i in rng.choice(items, size=max_items, replace=False))
    return items


def origins(hourly: pd.DataFrame, warmup_h: float = 24.0, step_h: float = 6.0,
            last: pd.Timestamp | None = None) -> list[pd.Timestamp]:
    """Snapshot times from the first with `warmup_h` hours of history, at least `step_h` hours apart (10 minutes of
    slack for collector jitter), up to `last` (default: the last snapshot)."""
    ts = pd.Series(sorted(hourly["ts"].unique()))
    if ts.empty:
        return []
    start = ts.iloc[0] + pd.Timedelta(hours=warmup_h) - pd.Timedelta(minutes=10)
    last = last if last is not None else ts.iloc[-1]
    out: list[pd.Timestamp] = []
    for t in ts[(ts >= start) & (ts <= last)]:
        if not out or t >= out[-1] + pd.Timedelta(hours=step_h) - pd.Timedelta(minutes=10):
            out.append(pd.Timestamp(t))
    return out


def market_day(t: pd.Timestamp) -> str:
    """The market day (starts 10:00 UTC) a time belongs to."""
    return (pd.Timestamp(t) - pd.Timedelta(hours=10)).strftime("%Y-%m-%d")


# ------------------------------------------------------------------------------------------------ the live inputs
@dataclass
class BacktestEnv:
    house: int
    calendar: object = None
    priors: object = None
    settings: dict = field(default_factory=dict)
    meta: dict = field(default_factory=dict)
    universe: object = None
    launch: datetime | None = None
    daily: pd.DataFrame | None = None
    recurring: bool = False
    band_scale: float = 1.0
    lookback_days: int = 7
    drift: float = 0.0
    cache: dict = field(default_factory=dict)
    archives: str | None = None         # the archive directory being walked (engine_v2_x reads the other houses there)
    data: str | None = None             # the data branch copy (engine_v2_xd reads the other houses' daily rows there)
    no_refs: tuple = ()                 # houses never read as cross-house references (the holdout on a dev run)

    def setting(self, dotted: str, default=None):
        cur = self.settings
        for part in dotted.split("."):
            if not isinstance(cur, dict) or part not in cur:
                return default
            cur = cur[part]
        return cur

    def build_view(self, hist: pd.DataFrame) -> pd.DataFrame:
        """ctx.view as pipeline.analyze builds it (without the Auctionator daily merge)."""
        v = market_view(hist, lookback_days=self.lookback_days)
        if not v.empty and {"mkt", "min"} <= set(v.columns):
            v = v[(v["mkt"] > 0) & (v["min"] > 0)]
        if self.universe is not None:
            v = attach_meta(v, self.meta, self.universe)
        return v

    def market_drift(self, now: pd.Timestamp) -> float:
        """pipeline.analyze's market drift, from the daily rows whose market day had closed by `now`."""
        if self.daily is None or self.daily.empty:
            return 0.0
        d = self.daily
        closed = pd.to_datetime(d["day"].astype(str)) + pd.Timedelta(days=1, hours=10)
        d = d[(closed.dt.tz_localize("UTC") <= now).to_numpy()]
        if d.empty:
            return 0.0
        elig = commodity_ids(self.meta)
        ix = market_index(d, include_backfill=bool(self.setting("forecast.drift_from_backfill", False)), eligible=elig)
        return float(index_drift_per_week(ix) or 0.0)

    def engine(self, view: pd.DataFrame, hist: pd.DataFrame, now: pd.Timestamp, horizons, **kw) -> pd.DataFrame:
        """The live engine's points at `horizons` as a forecaster frame. `kw` overrides forecast_items' arguments."""
        from .calendar import Calendar
        from .forecast import Priors, forecast_items

        args = dict(band_scale=self.band_scale, recurring=self.recurring)
        args.update(kw)
        drift = args.pop("market_drift_week", self.drift)
        hz = tuple(float(h) for h in horizons)
        _, pts = forecast_items(view, hist, self.calendar or Calendar([], []), self.priors or Priors({}),
                                pd.Timestamp(now).to_pydatetime(), self.launch or now.to_pydatetime(), drift,
                                horizons=hz, **args)
        if pts is None or pts.empty:
            return _empty()
        lab = {f"+{h}d": h for h in hz}
        pts = pts[pts["label"].isin(lab)]
        return pd.DataFrame({"item": pts["item"].astype(int).to_numpy(), "h": pts["label"].map(lab).to_numpy(),
                             "median": pts["median"].astype(float).to_numpy(), "p10": pts["p10"].astype(float).to_numpy(),
                             "p90": pts["p90"].astype(float).to_numpy()})


def live_env(house: int, data: Path | str | None = None, cache: Path | str | None = None,
             repo: Path | str = REPO_ROOT) -> BacktestEnv:
    """The live run's calendar, priors, settings switches, item metadata (tags, caps) and daily rows (market drift).
    `data` is a copy of the data branch (read only: the store's cache goes to `cache`)."""
    from .calendar import Calendar
    from .forecast import BAND_SCALE, Priors
    from .pipeline import LAUNCH
    from .universe import Universe

    repo = Path(repo)
    settings = load_yaml(repo / "config" / "settings.yaml", {}) or {}
    env = BacktestEnv(house=int(house), calendar=Calendar.load(repo / "config" / "calendar.yaml"),
                      priors=Priors.load(repo / "config" / "priors.yaml"), settings=settings,
                      universe=Universe.load(repo / "config" / "universe.yaml"), launch=LAUNCH)
    env.recurring = bool(env.setting("forecast.recurring_events", False))
    env.band_scale = float(env.setting("forecast.band_scale", BAND_SCALE))
    env.lookback_days = int(env.setting("bets.swing_lookback_days", 7))
    env.data = str(data) if data is not None else None
    if data is not None and Path(data).exists():
        from .metadata import apply_client_vendor
        from .store import Store

        import tempfile
        store = Store(Path(data), Path(cache or tempfile.mkdtemp(prefix="wowgold_bt_")))
        try:
            env.meta = apply_client_vendor(store.load_items_meta(), store)
        except Exception:   # noqa: BLE001  metadata only adds tags and caps
            env.meta = store.load_items_meta()
        env.daily = store.load_daily(int(house), months=24)
    env.universe.resolve(env.meta)
    return env


# ------------------------------------------------------------------------------------------------ forecasters
def _empty() -> pd.DataFrame:
    return pd.DataFrame(columns=["item", "h", "median", "p10", "p90"])


def _wide(hist: pd.DataFrame, col: str = "mkt") -> pd.DataFrame:
    """ts (hourly grid) x item matrix of `col` (NaN where missing or not > 0)."""
    w = hist.assign(_t=hist["ts"].dt.floor("h")).pivot_table(index="_t", columns="item", values=col, aggfunc="last")
    w = w.where(w > 0)
    return w.reindex(pd.date_range(w.index.min(), w.index.max(), freq="h")) if len(w) else w


def naive_bands(hist: pd.DataFrame, horizons, env: BacktestEnv | None = None) -> dict[float, tuple[float, float]]:
    """10th/90th percentile of the pooled log change over each horizon's lag in the history so far."""
    key = ("_naive_bands", pd.Timestamp(hist["ts"].max()))
    if env is not None and key in env.cache:
        return env.cache[key]
    lw = np.log(_wide(hist))
    out = {}
    for h in horizons:
        lag = max(int(round(float(h) * 24)), 1)
        use = min(lag, len(lw) - 1)
        if use < 1:
            out[float(h)] = (np.nan, np.nan)
            continue
        d = (lw - lw.shift(use)).to_numpy().ravel()
        d = d[np.isfinite(d)]
        if len(d) < 20:
            out[float(h)] = (np.nan, np.nan)
            continue
        s = math.sqrt(lag / use)
        out[float(h)] = (float(np.quantile(d, 0.1)) * s, float(np.quantile(d, 0.9)) * s)
    if env is not None:
        env.cache = {k: v for k, v in env.cache.items() if not (isinstance(k, tuple) and k[:1] == ("_naive_bands",))}
        env.cache[key] = out
    return out


def _naive(point: pd.Series, hist, horizons, env) -> pd.DataFrame:
    point = point[point > 0].dropna()
    if point.empty:
        return _empty()
    bands = naive_bands(hist, horizons, env)
    frames = []
    for h in horizons:
        lo, hi = bands.get(float(h), (np.nan, np.nan))
        frames.append(pd.DataFrame({"item": point.index.astype(int), "h": float(h), "median": point.to_numpy(float),
                                    "p10": point.to_numpy(float) * math.exp(lo) if np.isfinite(lo) else np.nan,
                                    "p90": point.to_numpy(float) * math.exp(hi) if np.isfinite(hi) else np.nan}))
    return pd.concat(frames, ignore_index=True)


@register("engine")
def engine(hist, view, now, horizons, env):
    """The live forecast (forecast_items) with the real calendar, priors and settings switches."""
    return env.engine(view, hist, now, horizons)


@register("naive_last")
def naive_last(hist, view, now, horizons, env):
    """The price stays at the last snapshot's market value."""
    last = hist[hist["ts"] == hist["ts"].max()].set_index("item")["mkt"]
    return _naive(last, hist, horizons, env)


def _naive_med(hours: float):
    def fn(hist, view, now, horizons, env):
        rec = hist[hist["ts"] >= hist["ts"].max() - pd.Timedelta(hours=hours)]
        return _naive(rec[rec["mkt"] > 0].groupby("item")["mkt"].median(), hist, horizons, env)
    fn.__doc__ = f"The median market value of the last {hours:g} hours."
    return fn


REGISTRY["naive_med12"] = _naive_med(12)   # the engine's own level
REGISTRY["naive_med24"] = _naive_med(24)


ALL_HOUSES = (111, 113, 114, 116, 117, 120, 124)
HOLDOUT = (114, 124)        # scored once, at the end (--exam); on a dev run they are not even reference prices
_OTHERS: dict = {}


def _ref_houses(env: BacktestEnv) -> list[int]:
    return [h for h in ALL_HOUSES if h != int(env.house) and h not in set(env.no_refs or ())]


def _other_hourly(env: BacktestEnv, items) -> dict:
    """{house: rows ts, item, mkt} of every other house in the archive directory (all their rows: the level model
    reads only rows at or before the scored house's last snapshot). Reference prices only: never scored."""
    items = sorted(int(i) for i in items)
    key = ("hourly", env.archives, int(env.house), tuple(sorted(env.no_refs or ())), hash(tuple(items)), len(items))
    if key not in _OTHERS:
        _OTHERS.clear()
        out = {}
        for h in _ref_houses(env):
            if not env.archives:
                continue
            try:
                df = load_house(h, env.archives, None, set(items))
            except FileNotFoundError:
                continue
            out[h] = df.loc[df["mkt"] > 0, ["ts", "item", "mkt"]].reset_index(drop=True)
        _OTHERS[key] = out
    return _OTHERS[key]


def _other_daily(env: BacktestEnv) -> dict:
    """{house: (rows, 36)} from the data branch's daily rows of every other house, dated at their market day's close:
    what the live pipeline has for the daily-only houses."""
    key = ("daily", env.data, int(env.house), tuple(sorted(env.no_refs or ())))
    if key not in _OTHERS:
        _OTHERS.clear()
        from .levelmodel import others_from_daily
        out = {}
        for h in _ref_houses(env):
            d = Path(env.data or "") / "daily" / str(h)
            if not d.exists():
                continue
            daily = pd.concat([pd.read_csv(p) for p in sorted(d.glob("*.csv"))], ignore_index=True)
            out[h] = (others_from_daily(daily), 36)
        _OTHERS[key] = out
    return _OTHERS[key]


@register("engine_v2")
def engine_v2(hist, view, now, horizons, env):
    """The live engine with forecast.model v2 (levelmodel.py: fitted level and empirical residual bands)."""
    return env.engine(view, hist, now, horizons, model="v2")


@register("engine_v2_x")
def engine_v2_x(hist, view, now, horizons, env):
    """engine_v2 with the cross-house offset, the other houses' HOURLY rows from the archives (the full version)."""
    others = _other_hourly(env, sorted(int(i) for i in hist["item"].unique()))
    return env.engine(view, hist, now, horizons, model="v2", cross_house="offset", others=others)


def engine_v2_xd(hist, view, now, horizons, env):
    """engine_v2 with the cross-house offset from the other houses' DAILY rows (what the live pipeline has for the
    daily-only houses). Not built in (it reads the data branch's daily rows of every house): --variant
    wowgold.backtest:engine_v2_xd."""
    return env.engine(view, hist, now, horizons, model="v2", cross_house="offset", others=_other_daily(env))


def load_variant(spec: str) -> tuple[str, Forecaster]:
    """'pkg.module:function', 'path/to/file.py:function', either with an optional '=name'."""
    spec, _, name = spec.partition("=")
    mod, _, fn = spec.rpartition(":")
    if not mod or not fn:
        raise ValueError(f"variant {spec!r}: expected module:function")
    if mod.endswith(".py"):
        p = Path(mod).resolve()
        s = importlib.util.spec_from_file_location(f"wowgold_bt_variant_{p.stem}", p)
        m = importlib.util.module_from_spec(s)
        s.loader.exec_module(m)
    else:
        m = importlib.import_module(mod)
    return (name or fn), getattr(m, fn)


# ------------------------------------------------------------------------------------------------ the walk
def target_matrix(full: pd.DataFrame, target: str = "mkt") -> pd.DataFrame:
    """ts x item matrix of the target column (prices > 0 only)."""
    f = full[full[target] > 0]
    return f.pivot_table(index="ts", columns="item", values=target, aggfunc="last").sort_index()


def actuals(w: pd.DataFrame, targets: list[pd.Timestamp], window_h: float = 1.0) -> pd.Series:
    """Median of the target matrix `w` (target_matrix) over the snapshots within `window_h` hours of each target
    time, per item: a Series indexed by (target time, item), NaN where no snapshot in the window saw a price."""
    tol = pd.Timedelta(hours=window_h) + pd.Timedelta(minutes=5)
    rows = {}
    for t in targets:
        sub = w[(w.index >= t - tol) & (w.index <= t + tol)]
        rows[t] = sub.median(axis=0, skipna=True) if len(sub) else pd.Series(np.nan, index=w.columns)
    return pd.DataFrame(rows).T.stack(future_stack=True)


def run_house(house: int, archives: Path | str, horizons=DEFAULT_HORIZONS, forecasters: list[str] | None = None,
              variants: list[str] | None = None, data: Path | str | None = None, extend: bool = True,
              step_h: float = 6.0, warmup_h: float = 24.0, min_presence: float = 0.8, max_items: int | None = None,
              seed: int = 0, window_h: float = 1.0, target: str = "mkt", env: BacktestEnv | None = None,
              hourly: pd.DataFrame | None = None, min_sold: float = 0.0, universe: str = "liquid",
              holdout: tuple = HOLDOUT, exam: bool = False, history_days: float | None = None,
              origin_days: set[str] | None = None) -> dict:
    """Walk one house forward. Returns {"rows": DataFrame of scored forecasts, "info": {...}} (rows stay in memory).
    `universe`: "liquid" (select_items' filter on the warm-up hours) or "tracked" (also restricted to the data
    branch's state/tracked.json list: the items the live forecast sees, chosen on house 114 on a later day, so the
    selection is not strictly causal; the forecasts still are). `holdout` houses are not read as cross-house
    references (engine_v2_x, engine_v2_xd) unless `exam`: the exam run that scores the holdout.
    `history_days`: each origin's `hist` starts that many UTC days before the origin's own UTC day, as the live run
    loads `tracking.history_days_for_signals` days of hourly files (None: everything since the archive's start; the
    same as long as the archive is shorter than the window). `origin_days`: forecast only at origins whose market day
    is in the set (the forward test of a frozen model: only the days after its freeze are forecast at all)."""
    t0 = time.time()
    reg = dict(REGISTRY)
    vnames = []
    for spec in variants or []:
        name, fn = load_variant(spec)
        reg[name] = fn
        vnames.append(name)
    names = list(dict.fromkeys(list(forecasters or REGISTRY) + vnames))
    if "naive_last" not in names:
        names.append("naive_last")      # the reference for skill
    horizons = tuple(float(h) for h in horizons)
    only = None
    if universe == "tracked":
        import json
        p = Path(data) / "state" / "tracked.json" if data else None
        if p is None or not p.exists():
            raise FileNotFoundError("universe 'tracked' needs --data with state/tracked.json")
        only = {int(i) for i in json.loads(p.read_text(encoding="utf-8")).get("items", [])}
    if hourly is None:
        hourly = load_house(house, archives, data if extend else None, only)
        a_end = archive_end(archives, house)
    else:
        a_end = hourly["ts"].max()
    items = select_items(hourly[hourly["ts"] <= a_end], warmup_h, min_presence, max_items, seed, min_sold, only)
    full = hourly[hourly["item"].isin(set(items))].reset_index(drop=True)
    del hourly
    env = env or live_env(house, data)
    env.house = int(house)
    env.archives = str(archives)
    env.no_refs = () if exam else tuple(int(h) for h in holdout or ())
    orgs = origins(full[full["ts"] <= a_end], warmup_h, step_h)
    if origin_days is not None:
        orgs = [o for o in orgs if market_day(o) in origin_days]
    last_ts = full["ts"].max()
    tmat = target_matrix(full, target)
    out, timing = [], {n: 0.0 for n in names}
    timing["view"] = 0.0
    for now in orgs:
        hist = full[full["ts"] <= now]
        if history_days is not None:
            hist = hist[hist["ts"] >= now.floor("D") - pd.Timedelta(days=float(history_days))]
        hz = [h for h in horizons if now + pd.Timedelta(days=h) <= last_ts + pd.Timedelta(hours=window_h)]
        if not hz:
            continue
        s = time.time()
        view = env.build_view(hist)
        env.drift = env.market_drift(now)
        timing["view"] += time.time() - s
        tgt = {h: now + pd.Timedelta(days=h) for h in hz}
        act = actuals(tmat, list(tgt.values()), window_h)
        for n in names:
            s = time.time()
            fc = reg[n](hist, view, now, tuple(hz), env)
            timing[n] += time.time() - s
            if fc is None or fc.empty:
                continue
            fc = fc[fc["item"].isin(items) & fc["h"].isin(hz)].copy()
            key = pd.MultiIndex.from_arrays([fc["h"].map(tgt).to_numpy(), fc["item"].astype(int).to_numpy()])
            fc["actual"] = act.reindex(key).to_numpy(float)
            fc["forecaster"] = n
            fc["origin"] = now
            out.append(fc)
    rows = pd.concat(out, ignore_index=True) if out else pd.DataFrame()
    if not rows.empty:
        rows["house"] = int(house)
        rows["day"] = (pd.to_datetime(rows["origin"], utc=True) - pd.Timedelta(hours=10)).dt.strftime("%Y-%m-%d")
        rows = rows[(rows["actual"] > 0) & (rows["median"] > 0)].reset_index(drop=True)
    info = {"house": int(house), "items": len(items), "origins": len(orgs),
            "first_origin": orgs[0].isoformat() if orgs else None, "last_origin": orgs[-1].isoformat() if orgs else None,
            "data_end": last_ts.isoformat(), "archive_end": a_end.isoformat(),
            "seconds": round(time.time() - t0, 1), "seconds_by_step": {k: round(v, 1) for k, v in timing.items()}}
    return {"rows": rows, "info": info}


# ------------------------------------------------------------------------------------------------ scoring
def _errors(rows: pd.DataFrame) -> pd.DataFrame:
    r = rows.copy()
    la = np.log(r["actual"].astype(float))
    r["e"] = np.log(r["median"].astype(float)) - la
    r["ae"] = r["e"].abs()
    lo, hi = np.log(r["p10"].astype(float).where(r["p10"] > 0)), np.log(r["p90"].astype(float).where(r["p90"] > 0))
    has = lo.notna() & hi.notna()
    r["cov"] = np.where(has, ((r["p10"] <= r["actual"]) & (r["actual"] <= r["p90"])).astype(float), np.nan)
    r["width"] = np.where(has, hi - lo, np.nan)
    lm = np.log(r["median"].astype(float))
    r["pin10"], r["pin50"], r["pin90"] = (pinball(q, lq, la) for q, lq in zip(QS, (lo, lm, hi)))
    r["crps"] = np.where(has, wis(lo, lm, hi, la), np.nan)
    return r


def pinball(q: float, qhat, y):
    """The pinball (quantile) loss of the q quantile `qhat` at outcome `y` (scalars or arrays)."""
    d = y - qhat
    return np.maximum(q * d, (q - 1) * d)


def wis(q10, q50, q90, y):
    """The weighted interval score of a median and one 80% interval (Bracher et al. 2021, K = 1):
    (1/3)|y - q50| + (1/15) IS_0.2, which is the mean of the doubled pinball losses at 0.1, 0.5 and 0.9 and the CRPS
    approximation this backtest reports. One formula for the backtest's `crps` and the prediction cards
    (wowgold.predictions). Inputs on the scale scored (log prices here); scalars or arrays."""
    return (2.0 / 3.0) * (pinball(0.1, q10, y) + pinball(0.5, q50, y) + pinball(0.9, q90, y))


def _summ(g: pd.DataFrame, ref: pd.DataFrame | None = None) -> dict:
    out = {"n": int(len(g)), "mdae": round(float(g["ae"].median()), 4),
           "miss_pct": round(100 * math.expm1(float(g["ae"].median())), 2),
           "mae": round(float(g["ae"].mean()), 4), "bias_med": round(float(g["e"].median()), 4),
           "bias_mean": round(float(g["e"].mean()), 4)}
    c = g["cov"].dropna()
    if len(c):
        out.update({"n_int": int(len(c)), "coverage": round(float(c.mean()), 3),
                    "below_p10": round(float((g.loc[c.index, "actual"] < g.loc[c.index, "p10"]).mean()), 3),
                    "above_p90": round(float((g.loc[c.index, "actual"] > g.loc[c.index, "p90"]).mean()), 3),
                    "width": round(float(g["width"].median()), 4),
                    "pin10": round(float(g.loc[c.index, "pin10"].mean()), 4),
                    "pin50": round(float(g.loc[c.index, "pin50"].mean()), 4),
                    "pin90": round(float(g.loc[c.index, "pin90"].mean()), 4),
                    "crps": round(float(g["crps"].mean()), 4)})
    if ref is not None:
        k = ["house", "origin", "item", "h"]
        j = g[k + ["ae"]].merge(ref[k + ["ae"]], on=k, suffixes=("", "_ref"))
        if len(j):
            out["paired"] = int(len(j))
            out["skill"] = round(1 - float(j["ae"].median()) / max(float(j["ae_ref"].median()), 1e-9), 4)
            out["mae_skill"] = round(1 - float(j["ae"].mean()) / max(float(j["ae_ref"].mean()), 1e-9), 4)
    return out


def _wmedian(sorted_vals: np.ndarray, w: np.ndarray) -> float:
    cw = np.cumsum(w)
    if cw[-1] <= 0:
        return float("nan")
    return float(sorted_vals[np.searchsorted(cw, cw[-1] / 2.0)])


def bootstrap_pair(a: pd.DataFrame, b: pd.DataFrame, reps: int = 400, seed: int = 0) -> dict | None:
    """Skill of A over B (1 - median|eA| / median|eB|), the mean-abs-error difference (A - B) and the CRPS difference,
    with 95% intervals from a two-way cluster bootstrap: origin market days and (house, item) clusters are resampled
    independently and each row is weighted by the product of its day's and its cluster's draw counts."""
    k = ["house", "origin", "item", "h"]
    j = a[k + ["day", "ae", "crps"]].merge(b[k + ["ae", "crps"]], on=k, suffixes=("_a", "_b"))
    if len(j) < 10:
        return None
    rng = np.random.default_rng(seed)
    d_codes, _ = pd.factorize(j["day"])
    c_codes, _ = pd.factorize(j["house"].astype(str) + ":" + j["item"].astype(str))
    nd, nc = d_codes.max() + 1, c_codes.max() + 1
    ea, eb = j["ae_a"].to_numpy(float), j["ae_b"].to_numpy(float)
    oa, ob = np.argsort(ea), np.argsort(eb)
    sa, sb = ea[oa], eb[ob]
    ca, cb = j["crps_a"].to_numpy(float), j["crps_b"].to_numpy(float)
    has_crps = np.isfinite(ca) & np.isfinite(cb)

    def stats(w):
        ma, mb = _wmedian(sa, w[oa]), _wmedian(sb, w[ob])
        tw = w.sum()
        dm = float(((ea - eb) * w).sum() / tw)
        wc = w * has_crps
        dc = float(((np.nan_to_num(ca) - np.nan_to_num(cb)) * wc).sum() / wc.sum()) if wc.sum() > 0 else np.nan
        return 1 - ma / max(mb, 1e-9), dm, dc

    point = stats(np.ones(len(j)))
    gpu = _torch_device()
    if gpu is not None:
        # the same draws from the same generator, in the same order; only the weighted sums run on the GPU
        wds, wcs = [], []
        for _ in range(reps):
            wds.append(rng.multinomial(nd, np.full(nd, 1.0 / nd)))
            wcs.append(rng.multinomial(nc, np.full(nc, 1.0 / nc)))
        dr = _boot_stats_torch(gpu, wds, wcs, d_codes, c_codes,
                               ea, eb, oa, ob, sa, sb, ca, cb, has_crps)
        return _boot_result(j, nd, nc, point, dr)
    draws = []
    for _ in range(reps):
        wd = rng.multinomial(nd, np.full(nd, 1.0 / nd))
        wc_ = rng.multinomial(nc, np.full(nc, 1.0 / nc))
        w = (wd[d_codes] * wc_[c_codes]).astype(float)
        if w.sum() <= 0:
            continue
        draws.append(stats(w))
    return _boot_result(j, nd, nc, point, np.array(draws))


def _torch_device():
    """The CUDA device when the owner's big box asks for it (WOWGOLD_BOOT_DEVICE=cuda and torch sees a GPU), else
    None: the runner and the tests always take the numpy path."""
    if os.environ.get("WOWGOLD_BOOT_DEVICE", "").lower() != "cuda":
        return None
    try:
        import torch
    except ImportError:
        return None
    return torch.device("cuda") if torch.cuda.is_available() else None


def _boot_stats_torch(dev, wds, wcs, d_codes, c_codes, ea, eb, oa, ob, sa, sb, ca, cb, has_crps) -> np.ndarray:
    """bootstrap_pair's stats for every replicate at once, in chunks that fit the GPU's memory. Weights are integers
    (draw counts), so the cumulative sums behind the weighted medians are exact (int64) and pick the same row as the
    numpy path; the means are float64 sums in another order (they agree to ~1e-12)."""
    import torch
    if not wds:
        return np.zeros((0, 3))
    n = len(ea)
    t = lambda x, dt=torch.float64: torch.as_tensor(np.ascontiguousarray(x), dtype=dt, device=dev)  # noqa: E731
    dcode, ccode = t(d_codes, torch.int64), t(c_codes, torch.int64)
    toa, tob = t(oa, torch.int64), t(ob, torch.int64)
    tsa, tsb = t(sa), t(sb)
    diff = t(ea - eb)
    hc = t(has_crps.astype(np.int64), torch.int64)
    cdiff = t(np.nan_to_num(ca) - np.nan_to_num(cb))
    WD, WC = t(np.stack(wds), torch.int64), t(np.stack(wcs), torch.int64)
    chunk = max(1, int(1.5e8 // max(n, 1)))
    out = []
    for s in range(0, len(wds), chunk):
        w = WD[s:s + chunk][:, dcode] * WC[s:s + chunk][:, ccode]              # (B, n) int64
        tw = w.sum(1)
        keep = tw > 0
        w, tw = w[keep], tw[keep]
        if not len(w):
            continue

        def wmed(w, order, sv):
            cw = torch.cumsum(w[:, order], 1)
            # numpy: searchsorted(cw, cw[-1] / 2.0), side left, on a float target; cw is integer, so the first
            # index with cw >= total / 2 is the first with 2 * cw >= total
            idx = torch.searchsorted(2 * cw, cw[:, -1:].contiguous(), right=False).clamp(max=n - 1)
            return sv[idx[:, 0]]
        ma, mb = wmed(w, toa, tsa), wmed(w, tob, tsb)
        wf = w.to(torch.float64)
        dm = (diff * wf).sum(1) / tw.to(torch.float64)
        wc = w * hc
        wcs_ = wc.sum(1)
        dc = torch.where(wcs_ > 0, (cdiff * wc.to(torch.float64)).sum(1) / wcs_.clamp(min=1).to(torch.float64),
                         torch.full_like(dm, float("nan")))
        out.append(torch.stack([1 - ma / mb.clamp(min=1e-9), dm, dc], 1).cpu().numpy())
    return np.concatenate(out) if out else np.zeros((0, 3))


def _boot_result(j, nd, nc, point, dr: np.ndarray) -> dict:

    def ci(i):
        x = dr[:, i][np.isfinite(dr[:, i])]
        return [round(float(np.quantile(x, 0.025)), 4), round(float(np.quantile(x, 0.975)), 4)] if len(x) else None

    return {"n": int(len(j)), "days": int(nd), "clusters": int(nc),
            "skill": round(point[0], 4), "skill_ci95": ci(0),
            "mae_diff": round(point[1], 4), "mae_diff_ci95": ci(1),
            "crps_diff": round(point[2], 4) if np.isfinite(point[2]) else None, "crps_diff_ci95": ci(2),
            "p_skill_le_0": round(float((dr[:, 0] <= 0).mean()), 3)}


def score(rows: pd.DataFrame, ref: str = "naive_last", pairs: list[tuple[str, str]] | None = None,
          reps: int = 400, seed: int = 0) -> dict:
    """All the scores, pooled over houses and per house, per forecaster and horizon; per origin day; bootstrap CIs."""
    if rows is None or rows.empty:
        return {"pooled": [], "by_house": [], "by_day": [], "bootstrap": []}
    r = _errors(rows)
    names = list(dict.fromkeys(r["forecaster"]))
    refr = r[r["forecaster"] == ref]
    pooled, by_house, by_day, boot = [], [], [], []
    for (f, h), g in r.groupby(["forecaster", "h"], sort=False):
        rr = refr[refr["h"] == h]
        pooled.append({"forecaster": f, "h": float(h), **_summ(g, rr if f != ref else None)})
        for hs, gg in g.groupby("house"):
            by_house.append({"forecaster": f, "h": float(h), "house": int(hs),
                             **_summ(gg, rr[rr["house"] == hs] if f != ref else None)})
        for d, gg in g.groupby("day"):
            s = _summ(gg, rr[rr["day"] == d] if f != ref else None)
            by_day.append({"forecaster": f, "h": float(h), "day": d,
                           **{k: s[k] for k in ("n", "miss_pct", "bias_med", "coverage", "skill") if k in s}})
    if pairs is None:
        pairs = [(f, ref) for f in names if f != ref]
        if "engine" in names:
            pairs += [("engine", f) for f in names if f not in ("engine", ref)]
    for a, b in pairs:
        for h in sorted(r["h"].unique()):
            res = bootstrap_pair(r[(r["forecaster"] == a) & (r["h"] == h)], r[(r["forecaster"] == b) & (r["h"] == h)],
                                 reps, seed)
            if res:
                boot.append({"a": a, "b": b, "h": float(h), **res})
    order = {n: i for i, n in enumerate(names)}
    pooled.sort(key=lambda x: (x["h"], order[x["forecaster"]]))
    by_house.sort(key=lambda x: (x["h"], order[x["forecaster"]], x["house"]))
    by_day.sort(key=lambda x: (x["h"], order[x["forecaster"]], x["day"]))
    return {"pooled": pooled, "by_house": by_house, "by_day": by_day, "bootstrap": boot}


def _fmt(v, nd=3):
    if v is None or (isinstance(v, float) and not np.isfinite(v)):
        return ""
    return f"{v:.{nd}f}" if isinstance(v, float) else str(v)


def markdown(result: dict) -> str:
    """A compact report: pooled table, bootstrap table, per-day skill, per-house miss."""
    sc, cfg = result["scores"], result.get("config", {})
    lines = [f"# Forecast backtest ({cfg.get('target', 'mkt')} target, +-{cfg.get('window_h', 1)}h window, "
             f"origins every {cfg.get('step_h')}h)", "",
             f"Houses {cfg.get('houses')}; items per house {[i['items'] for i in result.get('houses', [])]}; "
             f"origins per house {[i['origins'] for i in result.get('houses', [])]}.", "",
             "Errors are log(forecast/actual). miss = median |error| as %; skill = 1 - median|e|/median|e naive_last| "
             "on identical rows; CRPS ~ 2/3 * sum of pinball losses at q=.1/.5/.9 on log prices.", "",
             "| h (d) | forecaster | n | miss % | MAE | bias (med) | skill | coverage | <p10 | >p90 | width | CRPS |",
             "|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for p in sc["pooled"]:
        lines.append(f"| {p['h']:g} | {p['forecaster']} | {p['n']} | {_fmt(p['miss_pct'], 1)} | {_fmt(p['mae'])} | "
                     f"{_fmt(p['bias_med'])} | {_fmt(p.get('skill'))} | {_fmt(p.get('coverage'))} | "
                     f"{_fmt(p.get('below_p10'))} | {_fmt(p.get('above_p90'))} | {_fmt(p.get('width'))} | "
                     f"{_fmt(p.get('crps'), 4)} |")
    if sc["bootstrap"]:
        lines += ["", "Bootstrap (origin days x (house, item) clusters), A vs B, 95% intervals:", "",
                  "| h | A | B | n | days | skill | skill CI | MAE diff | MAE diff CI | CRPS diff | CRPS diff CI |",
                  "|---|---|---|---|---|---|---|---|---|---|---|"]
        for b in sc["bootstrap"]:
            lines.append(f"| {b['h']:g} | {b['a']} | {b['b']} | {b['n']} | {b['days']} | {_fmt(b['skill'])} | "
                         f"{b['skill_ci95']} | {_fmt(b['mae_diff'], 4)} | {b['mae_diff_ci95']} | "
                         f"{_fmt(b['crps_diff'], 4)} | {b['crps_diff_ci95'] or ''} |")
    if sc["by_day"]:
        lines += ["", "Per origin market day (pooled houses): miss % / skill vs naive_last / coverage", "",
                  "| h | forecaster | day | n | miss % | skill | coverage |", "|---|---|---|---|---|---|---|"]
        for d in sc["by_day"]:
            lines.append(f"| {d['h']:g} | {d['forecaster']} | {d['day']} | {d['n']} | {_fmt(d['miss_pct'], 1)} | "
                         f"{_fmt(d.get('skill'))} | {_fmt(d.get('coverage'))} |")
    if sc["by_house"]:
        lines += ["", "Per house: miss % (skill)", ""]
        houses = sorted({x["house"] for x in sc["by_house"]})
        lines += ["| h | forecaster | " + " | ".join(str(h) for h in houses) + " |",
                  "|---|---|" + "---|" * len(houses)]
        keyed = {(x["h"], x["forecaster"], x["house"]): x for x in sc["by_house"]}
        for h, f in dict.fromkeys((x["h"], x["forecaster"]) for x in sc["by_house"]):
            cells = []
            for hs in houses:
                x = keyed.get((h, f, hs))
                cells.append(f"{_fmt(x['miss_pct'], 1)} ({_fmt(x.get('skill'), 2)})" if x else "")
            lines.append(f"| {h:g} | {f} | " + " | ".join(cells) + " |")
    return "\n".join(lines) + "\n"


def _worker(kw: dict) -> dict:
    return run_house(**kw)


def run(houses: list[int], archives: Path | str, processes: int | None = None, reps: int = 400, **kw) -> dict:
    """Walk every house (in parallel when processes > 1) and score them together."""
    t0 = time.time()
    jobs = [dict(house=int(h), archives=archives, **kw) for h in houses]
    processes = processes if processes is not None else min(len(jobs), 4)
    if processes > 1 and len(jobs) > 1:
        import multiprocessing as mp
        # fork on Linux and macOS (the runner, the Mac); Windows has only spawn, which re-imports the package in each
        # process: slower to start, the same results (every house is walked from its own arguments)
        method = "fork" if "fork" in mp.get_all_start_methods() else "spawn"
        with mp.get_context(method).Pool(processes) as pool:
            res = pool.map(_worker, jobs)
    else:
        res = [_worker(j) for j in jobs]
    rows = pd.concat([r["rows"] for r in res if not r["rows"].empty], ignore_index=True) if res else pd.DataFrame()
    scores = score(rows, reps=reps, seed=int(kw.get("seed", 0)))
    cfg = {"houses": [int(h) for h in houses], "horizons": [float(h) for h in kw.get("horizons", DEFAULT_HORIZONS)],
           **{k: kw[k] for k in ("step_h", "warmup_h", "min_presence", "max_items", "seed", "window_h", "target",
                                  "extend", "min_sold", "universe", "forecasters", "variants", "holdout", "exam",
                                  "history_days")
              if k in kw}}
    return {"config": cfg, "houses": [r["info"] for r in res], "scores": scores,
            "made": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%MZ"), "seconds": round(time.time() - t0, 1),
            "_rows": rows}
