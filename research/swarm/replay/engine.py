"""The replay: every trader through every past hour, its decisions settled as trades (research/swarm/replay/SPEC.md).

    ledger = replay(traders, df, static)             # df as harness.load gives it, static as harness.load_static
    write_ledger(ledger, "/tmp/swarm/replay/run1.csv.gz")

Hour by hour, from the data's first hour + harness.WARMUP to its last (or the `hours` given):
  - every trader gets the rows with t <= the decision hour, and nothing later. The rows are cut once per hour and the
    same frame is handed to every trader of the process (no copy per trader). Under pandas' copy-on-write (always on
    from pandas 3) a write into it copies what it touches, so the shared rows cannot be changed by a trader; a trader
    that writes into them (a new column, a changed value, a re-sort) is still caught, after each call, and fails loudly
    (TraderError; with on_error="skip" it is dropped with a warning and named in ledger.attrs["failed"]), and the next
    trader gets a fresh cut;
  - fit(history, static) gets the rows with t - WINDOW <= t' < t (strictly before the hour), at the first decision hour,
    then per REFIT: "hour" every hour, "day" at the first decision hour at or after 10:00 UTC of each market day (a
    missing 10:00 snapshot no longer skips the day's refit: red team, round 2), None never again. A first fit
    that raises while its window still reaches back before the data's first hour is not a failure: the trader sits
    those hours out (no decisions) and is fitted again the next hour, until its window is full;
  - every fit and decide call runs inside trader.guard: a trader that reads or lists a file outside the Python
    installation, reaches a caller's frame (where the engine keeps every row, the later ones too) or the garbage
    collector's lists, or starts a process, is dropped (TraderError, or with on_error="skip" named in
    ledger.attrs["failed"]), even when it caught the error itself (red team, Dec 6). guard=False turns it off;
  - decide(past, static, state) answers; the answer is checked (trader.clean_decisions) and capped (`cap`): buys and
    held-stock decisions (sell, post, vendor) apart, at most `max_per_house` of each per house (each side's best by
    score, NaN last, ties in its own order: a score is the decision's strength on its side), then the buys within
    `capital` copper for the hour and the held-stock decisions within a budget of the same size (qty x the market
    value at the hour: a trader cannot grade a sell on a holding it claims without limit), each taken in turn by rank
    inside each house (every house's best, then every house's second, ...), the decision that crosses the line cut
    down to the units that still fit. A buy's cost is qty x limit, or qty x the market value at the hour when limit
    is NaN (at the market). A buy of a good not listed at the hour costs nothing here (it cannot fill).
Then `settle(decisions, df)` (fills.settle with the deposit base of `deposit_base(static)` unless another is given)
prices every decision; the ledger is its answer
in the columns of SPEC "The ledger". The decisions handed to settle carry a `hold` column (the trader's HOLD).

Processes (`jobs`): the traders are dealt out to `jobs` workers, each cutting the rows once per hour for its share.
On Linux the workers are forked and inherit the rows and the traders; where fork is missing (Windows) they are spawned,
get the rows and static pickled once, and rebuild each trader from its spec (trader.build): a trader made by hand,
without a spec, then needs jobs=1. The ledger is the same, row for row, whatever `jobs` is.

numpy and pandas only.
"""
from __future__ import annotations

import hashlib
import json
import multiprocessing as mp
import sys
import time
import warnings
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd

_HERE = Path(__file__).resolve().parent
for _p in (_HERE, _HERE.parent):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))
import harness as H  # noqa: E402
import trader as T  # noqa: E402

LEDGER_COLS = ["trader", "house", "item", "t", "side", "qty", "limit", "score",
               "t_fill", "qty_filled", "px_fill", "t_exit", "qty_sold", "px_exit", "pnl", "ret", "status"]
DECISION_COLS = ["trader", "house", "item", "t", "side", "qty", "limit", "score", "hold"]
CAPITAL = 100000             # copper per trader per hour (10g)
MAX_PER_HOUSE = 20
DAY_START = 10               # a market day starts 10:00 UTC; t is hours since 2026-11-01 00:00 UTC


# ---------------------------------------------------------------------------------------------- the rows
def _ptr(a: np.ndarray) -> tuple:
    return a.__array_interface__["data"][0], a.shape, a.strides


class Rows:
    """The data of one process: the rows up to an hour (cut once per hour, shared by every trader) and the history
    windows for fit (cut once per hour and window)."""

    def __init__(self, df: pd.DataFrame):
        need = {"house", "item", "t", "mkt"}
        if not need <= set(df.columns):
            raise ValueError(f"df lacks {sorted(need - set(df.columns))}: give it as harness.load does")
        if not H._COW:
            raise RuntimeError("the replay needs pandas copy-on-write (pandas 3, or mode.copy_on_write = True)")
        self.df = df.copy()                      # one consolidated copy: no block of it moves under a trader
        self.t = self.df["t"].to_numpy()
        self.t0 = int(self.t.min()) if len(self.t) else 0
        self.houses = sorted(int(h) for h in pd.unique(self.df["house"]))
        self._t, self._own, self._past, self._sig, self._mkt = None, None, None, None, None
        self._hist: dict = {}

    def past(self, t: int) -> pd.DataFrame:
        if self._t != t or self._past is None:
            own = self.df.iloc[np.flatnonzero(self.t <= t)]
            assert len(own) == 0 or int(own["t"].max()) <= t, "look-ahead: a row after the decision hour"
            self._t, self._own, self._mkt = t, own, None
            self._hist = {}
            self._hand_out()
        return self._past

    def _hand_out(self) -> None:
        # a shallow copy of the cut: the two share their numbers, so under copy-on-write a write into the one handed
        # out copies what it touches (and moves it, which `untouched` sees) instead of writing into the shared rows
        self._past = self._own.copy(deep=False)
        self._sig = self.signature(self._past)
        T.clear_cache()

    def drop_past(self) -> None:
        """A trader wrote into the shared rows: the next one gets a fresh copy."""
        self._hand_out()

    def history(self, t: int, window: int) -> pd.DataFrame:
        key = (t, window)
        if key not in self._hist:
            own = self.df.iloc[np.flatnonzero((self.t < t) & (self.t >= t - window))]
            assert len(own) == 0 or (int(own["t"].max()) < t and int(own["t"].min()) >= t - window), "fit window leak"
            h = own.copy(deep=False)
            self._hist[key] = (own, h, self.signature(h))
        return self._hist[key][1]

    def history_untouched(self, t: int, window: int, h: pd.DataFrame) -> bool:
        own, _, sig = self._hist[(t, window)]
        ok = self.signature(h) == sig
        if not ok:
            h = own.copy(deep=False)
            self._hist[(t, window)] = (own, h, self.signature(h))
        return ok

    @staticmethod
    def signature(p: pd.DataFrame) -> tuple:
        """What a write into the frame would change: its columns, its index and where each column's numbers live
        (under copy-on-write any write moves the column it touches)."""
        return (tuple(p.columns), id(p.index), len(p.index), tuple(_ptr(p[c].to_numpy()) for c in p.columns))

    def untouched(self, p: pd.DataFrame) -> bool:
        return self.signature(p) == self._sig

    def mkt_now(self, t: int) -> pd.Series:
        """Market value per (house, item) at hour t (for a buy's cost at the market)."""
        if self._mkt is None or self._mkt[0] != t:
            p = self.past(t)
            now = p[p["t"].to_numpy() == t]
            s = pd.Series(now["mkt"].to_numpy(float), index=pd.MultiIndex.from_frame(now[["house", "item"]]))
            self._mkt = (t, s[~s.index.duplicated(keep="last")])
        return self._mkt[1]


def decision_hours(df: pd.DataFrame, hours=None) -> list[int]:
    """The hours decided at: the given ones that hold rows, or every hour from the first + harness.WARMUP."""
    have = np.unique(df["t"].to_numpy())
    if hours is None:
        return [int(x) for x in have if x >= have.min() + H.WARMUP] if len(have) else []
    return sorted(set(int(x) for x in hours) & set(int(x) for x in have))


# ---------------------------------------------------------------------------------------------- caps
def _within(d: pd.DataFrame, rows: np.ndarray, px: np.ndarray, qty: np.ndarray, budget: float,
            drop: np.ndarray) -> None:
    """Take `rows` in turn within `budget` copper (qty x px each); the crossing one is cut down to the whole units that
    still fit, a row that fits no unit is dropped (in place on qty and drop)."""
    left = float(budget)
    for i in rows:
        cost = qty[i] * px[i]
        if cost <= left:
            left -= cost
            continue
        fit = np.floor(left / px[i]) if px[i] > 0 else qty[i]
        if fit >= 1:
            qty[i], left = fit, left - fit * px[i]
        else:
            drop[i] = True


def cap(d: pd.DataFrame, mkt: pd.Series, capital: float = CAPITAL, max_per_house: int = MAX_PER_HOUSE,
        held: float | None = None) -> pd.DataFrame:
    """Buys and held-stock decisions (sell, post, vendor) are capped apart (red team, round 2: one cap over both sides
    kept the adapter's sells, which carry the lowest scores, out of the ledger):
      - at most `max_per_house` buys and `max_per_house` held-stock decisions per house, each side's best score first
        (NaN last, ties in the trader's order): a score is the decision's strength on its own side;
      - the buys within `capital`, taken by rank inside each house in turn; a buy costs qty x limit, or qty x the
        market value at the hour when limit is NaN; a buy of a good not listed at the hour costs nothing here (it
        cannot fill);
      - the held-stock decisions within `held` (default: `capital`): qty x the market value at the hour (x the ask
        when the good has no row then; neither: dropped), so a trader cannot claim more stock than that budget to
        grade a sell on.
    The crossing decision is cut down to the units that still fit."""
    if d.empty:
        return d
    held = capital if held is None else held
    d = d.reset_index(drop=True)
    sc = d["score"].to_numpy(float)
    order = np.lexsort((np.arange(len(d)), np.where(np.isfinite(sc), -sc, np.inf)))   # best first, stable
    d = d.iloc[order].reset_index(drop=True)
    is_buy = (d["side"] == "buy").to_numpy()
    rank = d.groupby([d["house"].to_numpy(), is_buy]).cumcount().to_numpy()
    keep = rank < max_per_house
    d, rank = d[keep].reset_index(drop=True), rank[keep]
    d = d.iloc[np.lexsort((np.arange(len(d)), rank))].reset_index(drop=True)
    buy = (d["side"] == "buy").to_numpy()
    lim = d["limit"].to_numpy(float)
    m = mkt.reindex(pd.MultiIndex.from_arrays([d["house"].to_numpy(), d["item"].to_numpy()])).to_numpy(float)
    qty = d["qty"].to_numpy(float).copy()
    drop = np.zeros(len(d), bool)
    px = np.where(np.isfinite(lim), lim, m)
    px = np.where(np.isfinite(px), px, 0.0)
    _within(d, np.flatnonzero(buy), px, qty, capital, drop)
    hv = np.where(np.isfinite(m), m, lim)
    drop |= ~buy & ~(np.isfinite(hv) & (hv > 0))
    _within(d, np.flatnonzero(~buy & ~drop), np.where(np.isfinite(hv), hv, 0.0), qty, held, drop)
    d["qty"] = qty
    return d[~drop].reset_index(drop=True)


# ---------------------------------------------------------------------------------------------- one share of traders
def _run_share(rows: Rows, traders: list, static: dict, hours: list[int], capital: float, max_per_house: int,
               on_error: str, guard: bool = True) -> tuple[list, dict, dict]:
    """Every trader of the share through every hour: (decision frames, failures {name: message}, seconds per trader)."""
    states = [None] * len(traders)
    fitted = [False] * len(traders)
    fit_day = [None] * len(traders)          # the market day of the last fit (REFIT "day")
    alive = [True] * len(traders)
    out, failed, secs = [], {}, {tr.name: 0.0 for tr in traders}

    def fail(i, msg):
        if on_error == "raise":
            raise T.TraderError(msg)
        alive[i] = False
        failed[traders[i].name] = msg

    for t in hours:
        for i, tr in enumerate(traders):
            if not alive[i]:
                continue
            t0 = time.perf_counter()
            day = (t - DAY_START) // 24
            if tr.fit is not None and (not fitted[i] or tr.refit == "hour" or (tr.refit == "day" and fit_day[i] != day)):
                hist = rows.history(t, tr.window)
                with T.guard(tr.name, on=guard) as g:
                    try:
                        states[i] = tr.fit(hist, static)
                        err = None
                    except Exception as e:
                        err = e
                if g.hits:
                    fail(i, f"{tr.name}: fit at t={t} reached past its rows: {g.hits[0]}")
                    continue
                if err is not None:
                    e = err
                    if not fitted[i] and t - tr.window < rows.t0 and rows.history_untouched(t, tr.window, hist):
                        continue                         # its window still reaches before the data: sit out, try again
                    fail(i, f"{tr.name}: fit at t={t} raised {type(e).__name__}: {e}")
                    continue
                fitted[i] = True
                fit_day[i] = day
                if not rows.history_untouched(t, tr.window, hist):
                    fail(i, f"{tr.name}: fit at t={t} wrote into the history it was handed")
                    continue
            past = rows.past(t)
            with T.guard(tr.name, on=guard) as g:
                try:
                    ans = tr.decide(past, static, states[i])
                except Exception as e:
                    ans = e
            if g.hits:
                if not rows.untouched(past):
                    rows.drop_past()
                fail(i, f"{tr.name}: decide at t={t} reached past its rows: {g.hits[0]}")
                continue
            if not rows.untouched(past):
                rows.drop_past()
                fail(i, f"{tr.name}: decide at t={t} wrote into the rows it was handed")
                continue
            if isinstance(ans, Exception):
                fail(i, f"{tr.name}: decide at t={t} raised {type(ans).__name__}: {ans}")
                continue
            try:
                d = T.clean_decisions(ans, tr.name, t, rows.houses)
            except T.TraderError as e:
                fail(i, str(e))
                continue
            if len(d):
                d = cap(d, rows.mkt_now(t), capital, max_per_house)
                if len(d):
                    d.insert(0, "trader", tr.name)
                    d.insert(3, "t", np.int32(t))
                    d["hold"] = np.int16(tr.hold)
                    d["_k"] = i
                    out.append(d)
            secs[tr.name] += time.perf_counter() - t0
    return out, failed, secs


# worker side: what the share needs, set before a fork or by the spawn initializer
_W: dict = {}


def _init_spawn(df, static, specs, opts):
    _W.update(rows=Rows(df), static=static, traders=[T.build(s) for s in specs], opts=opts)


def _work(idx: list[int]):
    traders = [_W["traders"][i] for i in idx]
    o = _W["opts"]
    try:
        out, failed, secs = _run_share(_W["rows"], traders, _W["static"], o["hours"], o["capital"],
                                       o["max_per_house"], o["on_error"], o.get("guard", True))
    except T.TraderError as e:
        return None, str(e), None
    for d in out:                              # back to the traders' places in the caller's list
        d["_k"] = [idx[k] for k in d["_k"]]
    return out, failed, secs


def decide_all(traders: list, df: pd.DataFrame, static: dict, hours=None, capital: float = CAPITAL,
               max_per_house: int = MAX_PER_HOUSE, jobs: int = 1, on_error: str = "raise",
               guard: bool = True) -> pd.DataFrame:
    """Every trader's capped decisions at every hour, unsettled (DECISION_COLS). attrs: failed, seconds, hours."""
    if on_error not in ("raise", "skip"):
        raise ValueError("on_error is 'raise' or 'skip'")
    traders = [T.check(tr) for tr in traders]
    names = [tr.name for tr in traders]
    dup = sorted({n for n in names if names.count(n) > 1})
    if dup:
        raise T.TraderError(f"trader names must be unique: {dup}")
    hrs = decision_hours(df, hours)
    jobs = max(1, min(int(jobs), len(traders)))
    if jobs == 1:
        out, failed, secs = _run_share(Rows(df), traders, static, hrs, capital, max_per_house, on_error, guard)
    else:
        shares = [list(range(j, len(traders), jobs)) for j in range(jobs)]
        opts = {"hours": hrs, "capital": capital, "max_per_house": max_per_house, "on_error": on_error, "guard": guard}
        if "fork" in mp.get_all_start_methods():
            _W.update(rows=Rows(df), static=static, traders=traders, opts=opts)
            try:
                with mp.get_context("fork").Pool(jobs) as pool:
                    res = pool.map(_work, shares, chunksize=1)
            finally:
                _W.clear()
        else:
            no_spec = [tr.name for tr in traders if tr.spec is None]
            if no_spec:
                raise T.TraderError(f"without fork a worker rebuilds each trader from its spec; none for {no_spec[:5]}: "
                                    "use jobs=1")
            with mp.get_context("spawn").Pool(jobs, initializer=_init_spawn,
                                              initargs=(df, static, [tr.spec for tr in traders], opts)) as pool:
                res = pool.map(_work, shares, chunksize=1)
        out, failed, secs = [], {}, {}
        for o, f, s in res:
            if o is None:
                raise T.TraderError(f)
            out += o
            failed.update(f)
            secs.update(s)
    for name, msg in failed.items():
        warnings.warn(f"replay: trader dropped: {msg}", stacklevel=2)
    if out:
        dec = pd.concat(out, ignore_index=True)
        dec["_n"] = np.arange(len(dec))
        dec = dec.sort_values(["_k", "t", "_n"], kind="stable")      # trader order, then hour: the same for any jobs
        dec = dec[DECISION_COLS].reset_index(drop=True)
    else:
        dec = pd.DataFrame({c: pd.Series([], dtype=object if c in ("trader", "side") else float) for c in DECISION_COLS})
    dec.attrs.update(failed=failed, seconds=secs, hours=[hrs[0], hrs[-1], len(hrs)] if hrs else [],
                     traders=[T.describe(tr) for tr in traders])
    return dec


def deposit_base(static: dict | None) -> dict:
    """The merchant's buying price per good ({item: copper}, from static["meta"][item]["sell"]): the base of the
    auction deposit and of the `vendor` side in fills.settle. static["vendor"] is what a merchant SELLS a good for and
    is not it. Goods without a price pay no deposit."""
    meta = (static or {}).get("meta") or {}
    out = {}
    for k, m in meta.items():
        v = (m or {}).get("sell") if isinstance(m, dict) else None
        if isinstance(v, (int, float)) and v > 0:
            out[int(k)] = float(v)
    return out


def replay(traders: list, df: pd.DataFrame, static: dict, hours=None, capital: float = CAPITAL,
           max_per_house: int = MAX_PER_HOUSE, settle=None, jobs: int = 1, on_error: str = "raise",
           guard: bool = True) -> pd.DataFrame:
    """The ledger (LEDGER_COLS, one row per decision) of every trader over the hours; `settle(decisions, df)` prices
    the decisions (default: fills.settle). attrs: failed, seconds (per trader, deciding), hours, traders."""
    dec = decide_all(traders, df, static, hours, capital, max_per_house, jobs, on_error, guard)
    if settle is None:
        import fills
        base = deposit_base(static)

        def settle(d, f):
            return fills.settle(d, f, deposit_base=base)
    attrs = dict(dec.attrs)
    led = settle(dec, df)
    miss = [c for c in LEDGER_COLS if c not in led.columns]
    if miss:
        raise ValueError(f"settle gave no {miss}")
    if len(led) != len(dec):
        raise ValueError(f"settle gave {len(led)} rows for {len(dec)} decisions")
    led = led[LEDGER_COLS].reset_index(drop=True)
    led.attrs.update(attrs)
    return led


# ---------------------------------------------------------------------------------------------- on disk
CODE_FILES = ("engine.py", "trader.py", "fills.py")


def code_hashes() -> dict:
    """sha256 of the replay's own code files (fills.py when it exists) and one hash over them all."""
    files = {f: T.file_sha256(_HERE / f) for f in CODE_FILES if (_HERE / f).exists()}
    allh = hashlib.sha256("".join(f"{k}:{v}\n" for k, v in sorted(files.items())).encode()).hexdigest()
    return {"files": files, "sha256": allh}


def sidecar_path(path) -> Path:
    p = Path(path)
    return p.with_name(p.name[:-len(".csv.gz")] + ".json") if p.name.endswith(".csv.gz") else p.with_suffix(".json")


def write_ledger(ledger: pd.DataFrame, path, traders: list | None = None, extra: dict | None = None) -> Path:
    """The ledger as csv.gz and beside it <name>.json: the code's hashes, each trader (file hash when it has one),
    the hours, failures and `extra`. Settled rows never change: an existing file is not overwritten."""
    path = Path(path)
    if not path.name.endswith(".csv.gz"):
        raise ValueError("a ledger is written as .csv.gz")
    side = sidecar_path(path)
    if path.exists() or side.exists():
        raise FileExistsError(f"{path} exists: a replay writes a new ledger file")
    path.parent.mkdir(parents=True, exist_ok=True)
    ledger.to_csv(path, index=False, compression="gzip")
    desc = [T.describe(tr) for tr in traders] if traders is not None else ledger.attrs.get("traders", [])
    meta = {"written": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), "rows": int(len(ledger)),
            "ledger_sha256": T.file_sha256(path), "code": code_hashes(), "traders": desc,
            "hours": ledger.attrs.get("hours"), "failed": ledger.attrs.get("failed", {}), **(extra or {})}
    side.write_text(json.dumps(meta, indent=1, default=str), encoding="utf-8")
    return path
