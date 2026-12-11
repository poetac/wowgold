"""The trader contract of the replay (research/swarm/replay/SPEC.md, "The trader contract").

A trader is one Python file with NAME, FAMILY, HOLD, REFIT, WINDOW, an optional fit(history, static) and
decide(past, static, state) -> DataFrame[house, item, side, qty, limit, score]. `load_trader(path)` reads and checks
one. Three kinds are built here without a file:

  from_score_model(model, top, hold)   a harness score model (score(past, static, state), optional fit) as a trader:
                                       per house, among the liquid rows it scored, buy the top tenth where the
                                       harness's `fill` condition holds (5+ units within 5% of the low and about one
                                       sold an hour), and sell-signal the bottom tenth
  known_trader("gap" | "rev", hold)    the harness's two known effects through the same adapter
  random_trader(seed, top, hold)       the luck baseline: the same buys and sells as the adapter, drawn at random from
                                       the same pool (liquid rows with the fill condition), seeded by (seed, hour) so a
                                       draw never depends on which process ran it

`guard(name)` watches a trader's fit and decide calls (the engine wraps every call in it): reading or listing a file
outside the Python installation, reaching a caller's frame (sys._getframe, a traceback's or generator's frame, the
garbage collector's lists), starting a process or opening a socket during the call is a breach, and the engine drops
the trader. The rows it is handed are all a trader may know of the market: the engine's own frames hold every row,
the later ones too, and so do the archives on disk (red team, Dec 6).

Every Trader carries a `spec`, a small tuple that rebuilds it with `build(spec)`: that is what a spawned worker gets
(Windows has no fork, and a function loaded from a file does not pickle). A trader made by hand (`Trader(...)` with
spec None) runs in the parent process or in forked workers only.

numpy and pandas only.
"""
from __future__ import annotations

import hashlib
import importlib.util
import math
import os
import sys
import sysconfig
from dataclasses import dataclass
from pathlib import Path
from typing import Callable

import numpy as np
import pandas as pd

_SWARM = Path(__file__).resolve().parents[1]
if str(_SWARM) not in sys.path:
    sys.path.insert(0, str(_SWARM))
import harness as H  # noqa: E402

SIDES = ("buy", "sell", "post", "vendor")
REFITS = ("hour", "day", None)
MAX_WINDOW = 30 * 24
DECISION_COLS = ["house", "item", "side", "qty", "limit", "score"]
STAKE = 5000                 # copper the adapter aims to put into one buy (qty = stake / market value, at most d5)


@dataclass
class Trader:
    name: str
    family: str
    hold: int
    refit: str | None
    window: int
    decide: Callable
    fit: Callable | None = None
    spec: tuple | None = None        # rebuilds this trader in another process: see build()
    sha256: str | None = None        # the trader file's (or the wrapped model file's) hash, for the ledger's sidecar

    def __post_init__(self):
        check(self)


class TraderError(Exception):
    """A trader that breaks the contract: bad attributes, bad decisions, an exception, or writes into its rows."""


def check(tr: Trader) -> Trader:
    where = tr.name if isinstance(tr.name, str) else repr(tr.name)
    if not isinstance(tr.name, str) or not tr.name.strip():
        raise TraderError(f"{where}: NAME must be a non-empty string")
    if not isinstance(tr.family, str) or not tr.family.strip():
        raise TraderError(f"{where}: FAMILY must be a non-empty string")
    if isinstance(tr.hold, bool) or not isinstance(tr.hold, (int, np.integer)) or not 1 <= tr.hold <= 24:
        raise TraderError(f"{where}: HOLD must be an integer from 1 to 24 hours, got {tr.hold!r}")
    if tr.refit not in REFITS:
        raise TraderError(f"{where}: REFIT must be 'hour', 'day' or None, got {tr.refit!r}")
    if isinstance(tr.window, bool) or not isinstance(tr.window, (int, np.integer)) or not 1 <= tr.window <= MAX_WINDOW:
        raise TraderError(f"{where}: WINDOW must be an integer from 1 to {MAX_WINDOW} hours, got {tr.window!r}")
    if not callable(tr.decide):
        raise TraderError(f"{where}: decide(past, static, state) is missing")
    if tr.fit is not None and not callable(tr.fit):
        raise TraderError(f"{where}: fit must be callable")
    tr.hold, tr.window = int(tr.hold), int(tr.window)
    return tr


def file_sha256(path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def _load_module(path: str, prefix: str):
    p = str(Path(path).resolve())
    spec = importlib.util.spec_from_file_location(f"{prefix}_{hashlib.sha1(p.encode()).hexdigest()[:12]}", p)
    if spec is None or spec.loader is None:
        raise TraderError(f"{path}: not a Python file")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def load_trader(path) -> Trader:
    """A trader file, checked against the contract."""
    path = str(Path(path).resolve())
    mod = _load_module(path, "replay_trader")
    missing = [k for k in ("NAME", "FAMILY", "HOLD", "WINDOW", "decide") if not hasattr(mod, k)]
    if not hasattr(mod, "REFIT"):
        missing.append("REFIT")
    if missing:
        raise TraderError(f"{path}: a trader needs {', '.join(missing)}")
    return Trader(name=mod.NAME, family=mod.FAMILY, hold=mod.HOLD, refit=mod.REFIT, window=mod.WINDOW,
                  decide=mod.decide, fit=getattr(mod, "fit", None), spec=("file", path), sha256=file_sha256(path))


# ---------------------------------------------------------------------------------------------- the guard
_G: dict = {"on": None, "hits": [], "busy": False, "installed": False, "roots": None}
_DENY = {"sys._getframe", "sys._getframemodulename", "sys._current_frames", "sys._current_exceptions",
         "gc.get_objects", "gc.get_referrers", "gc.get_referents", "subprocess.Popen", "os.system", "os.exec",
         "os.posix_spawn", "os.spawn", "os.fork", "os.forkpty", "socket.connect", "socket.bind", "socket.getaddrinfo",
         "os.listdir", "os.scandir", "os.walk", "glob.glob", "os.chdir", "ctypes.dlopen", "ctypes.dlsym",
         "ctypes.addressof", "ctypes.cdata", "ctypes.string_at", "ctypes.wstring_at", "ctypes.call_function",
         "sys.settrace", "sys.setprofile", "sys.addaudithook", "sys.monitoring.register_callback", "urllib.Request",
         "mmap.__new__", "shutil.copyfile", "os.remove", "os.rename"}
_FRAME_ATTRS = {"tb_frame", "gi_frame", "cr_frame", "ag_frame", "f_back", "gi_yieldfrom", "cr_await", "f_locals",
                "f_globals", "__globals__", "f_builtins"}
_FRAME_EVENTS = {"sys._getframe", "sys._getframemodulename"}
_LIST = {"os.listdir", "os.scandir"}


def _roots() -> tuple:
    """Where Python and its libraries live: reading code from there is not reading data."""
    if _G["roots"] is None:
        r = {sys.prefix, sys.base_prefix, sys.exec_prefix, sys.base_exec_prefix, "/usr/share/zoneinfo"}
        r |= {v for v in sysconfig.get_paths().values() if v}
        r |= {p for p in sys.path if p and ("site-packages" in p or "dist-packages" in p)}
        _G["roots"] = tuple(sorted(os.path.realpath(x) + os.sep for x in r if x))
    return _G["roots"]


def _library_frame(f) -> bool:
    """The nearest caller outside the standard library is library code (numpy, pandas: their warnings look up
    their callers' frames), not the trader's."""
    std = os.path.realpath(sysconfig.get_paths()["stdlib"]) + os.sep
    lib = tuple(r for r in _roots() if "site-packages" in r or "dist-packages" in r)
    me = os.path.realpath(__file__)
    while f is not None:
        fn = os.path.realpath(f.f_code.co_filename) if f.f_code.co_filename else ""
        if lib and fn.startswith(lib):          # site-packages can sit inside the standard library's folder
            return True
        if fn == me or fn.startswith(std) or f.f_code.co_filename.startswith("<frozen"):
            f = f.f_back
            continue
        return False
    return False


def _lib_path(fn) -> bool:
    """A file name inside site-packages / dist-packages (library code)."""
    if not isinstance(fn, (str, bytes, os.PathLike)):
        return False
    _G["busy"] = True
    try:
        rp = os.path.realpath(os.fsdecode(fn))
    finally:
        _G["busy"] = False
    lib = tuple(r for r in _roots() if "site-packages" in r or "dist-packages" in r)
    return bool(lib) and rp.startswith(lib)


def _caller_is_library() -> bool:
    _G["busy"] = True
    try:
        return _library_frame(sys._getframe(2))
    finally:
        _G["busy"] = False


def _audit(event: str, args) -> None:
    if _G["on"] is None or _G["busy"]:
        return
    breach = None
    if event == "open":
        path, mode = args[0], args[1] if len(args) > 1 else "r"
        if isinstance(path, (str, bytes, os.PathLike)):
            _G["busy"] = True
            try:
                rp = os.path.realpath(os.fsdecode(path))
                is_dir = os.path.isdir(rp)
            finally:
                _G["busy"] = False
            writes = isinstance(mode, str) and any(c in mode for c in "wax+")
            if writes or not rp.startswith(_roots()):
                if not (not writes and is_dir and _caller_is_library()):      # a library listing a folder: names only
                    breach = f"opened {rp!r}"
    elif event in _LIST and _caller_is_library():
        return                    # a library's import machinery lists the folders on sys.path (names, no data)
    elif event.startswith("ctypes."):
        # a library's own ctypes calls (LightGBM hands numpy buffers to its C library: ctypes.addressof, dlopen,
        # call_function) are let through; ctypes from the trader's own code is a breach (round 2: the owner allowed
        # gradient-boosted learners)
        if not _caller_is_library():
            breach = f"used {event}"
    elif event in ("compile", "code.__new__") or (event == "object.__setattr__" and len(args) > 1
                                                  and args[1] == "__code__") or event == "marshal.loads":
        # code made by the trader under a library's file name would pass for library code above: a breach
        fn = args[1] if event in ("compile", "code.__new__") and len(args) > 1 else None
        if event == "object.__setattr__" or event == "marshal.loads" or _lib_path(fn):
            if not _caller_is_library():
                breach = f"used {event}" + (f" as {fn!r}" if fn else "")
    elif event in _DENY or (event == "object.__getattr__" and len(args) > 1 and args[1] in _FRAME_ATTRS):
        what = args[1] if event == "object.__getattr__" else event
        if event in _FRAME_EVENTS or event == "object.__getattr__":
            _G["busy"] = True
            try:
                lib = _library_frame(sys._getframe(1))
            finally:
                _G["busy"] = False
            if lib:
                return
        breach = f"used {what}"
    if breach:
        _G["hits"].append(f"{_G['on']}: {breach}")
        raise TraderError(f"{_G['on']}: {breach} (a trader knows the market only from the rows it is handed)")


class guard:
    """`with guard(name) as g:` around a trader's call; afterwards g.hits lists every breach (also those the trader
    caught and swallowed). Installs one audit hook per process the first time (it stays: audit hooks cannot be
    removed; outside a guarded call it does nothing)."""

    def __init__(self, name: str, on: bool = True):
        self.name, self.active, self.hits = name, on, []

    def __enter__(self):
        if self.active:
            if not _G["installed"]:
                _roots()
                sys.addaudithook(_audit)
                _G["installed"] = True
            _G["hits"] = []
            _G["on"] = self.name
        return self

    def __exit__(self, *exc):
        if self.active:
            _G["on"] = None
            self.hits = list(_G["hits"])
            _G["hits"] = []
        return False


# ---------------------------------------------------------------------------------------------- decisions
def empty_decisions() -> pd.DataFrame:
    return pd.DataFrame({"house": pd.Series([], dtype=np.int16), "item": pd.Series([], dtype=np.int32),
                         "side": pd.Series([], dtype=object), "qty": pd.Series([], dtype=float),
                         "limit": pd.Series([], dtype=float), "score": pd.Series([], dtype=float)})


def clean_decisions(d, name: str, t: int, houses) -> pd.DataFrame:
    """A trader's answer as the engine keeps it, or TraderError."""
    if d is None:
        return empty_decisions()
    if not isinstance(d, pd.DataFrame):
        raise TraderError(f"{name} at t={t}: decide must return a DataFrame, got {type(d).__name__}")
    if d.empty:
        return empty_decisions()
    miss = [c for c in ("house", "item", "side", "qty") if c not in d.columns]
    if miss:
        raise TraderError(f"{name} at t={t}: decisions lack {miss}")
    out = pd.DataFrame({
        "house": pd.to_numeric(d["house"], errors="coerce").to_numpy(),
        "item": pd.to_numeric(d["item"], errors="coerce").to_numpy(),
        "side": d["side"].astype(object).to_numpy(),
        "qty": pd.to_numeric(d["qty"], errors="coerce").to_numpy(float),
        "limit": pd.to_numeric(d["limit"], errors="coerce").to_numpy(float) if "limit" in d else np.nan,
        "score": pd.to_numeric(d["score"], errors="coerce").to_numpy(float) if "score" in d else np.nan,
    })
    bad = []
    if out["house"].isna().any() or out["item"].isna().any():
        bad.append("house/item not numeric")
    elif not out["house"].isin(list(houses)).all():
        bad.append(f"houses outside the data: {sorted(set(out['house']) - set(houses))[:5]}")
    if not out["side"].isin(SIDES).all():
        bad.append(f"side not one of {SIDES}: {sorted(set(map(str, out['side'])) - set(SIDES))[:5]}")
    q = out["qty"].to_numpy()
    if not (np.isfinite(q) & (q > 0)).all():
        bad.append("qty must be a finite number above 0")
    lim = out["limit"].to_numpy()
    if (np.isfinite(lim) & (lim <= 0)).any() or np.isinf(lim).any():
        bad.append("limit must be NaN (at the market) or a price above 0")
    if bad:
        raise TraderError(f"{name} at t={t}: " + "; ".join(bad))
    out["house"] = out["house"].astype(np.int16)
    out["item"] = out["item"].astype(np.int32)
    return out


# ---------------------------------------------------------------------------------------------- the adapter
_POOL: dict = {}


def clear_cache() -> None:
    """Forget the pool of the hour (the engine calls this whenever it cuts new rows)."""
    _POOL.clear()


def _now_pool(past: pd.DataFrame) -> pd.DataFrame:
    """The liquid rows at the latest hour (10+ listings, 50+ units, as the harness scores) with the harness's fill
    condition: 5+ units within 5% of the low and 6+ sold over the item's last six snapshots (three or more; snapshots
    older than a day are not looked at). Only rows up to the latest hour are read. Every adapter trader of an hour
    asks the same question of the same rows, so the answer is kept until the engine cuts new rows."""
    t = int(past["t"].max())
    key = (id(past), t, len(past))
    if key in _POOL:
        return _POOL[key]
    tt = past["t"].to_numpy()
    rec = past[tt > t - 24]
    now = rec[(rec["t"].to_numpy() == t) & (rec["n"].to_numpy() >= H.MIN_N) & (rec["qty"].to_numpy() >= H.MIN_QTY)]
    r = rec[["house", "item", "t", "sold_lo"]]
    dh, dt = np.diff(r["house"].to_numpy().astype(np.int64)), np.diff(r["t"].to_numpy().astype(np.int64))
    if not ((dh > 0) | ((dh == 0) & (dt >= 0))).all():    # as harness.load sorts (house, t, item): no sort needed
        r = r.sort_values(["house", "item", "t"], kind="stable")
    g = r.groupby(["house", "item"], sort=False)
    last6 = r[g.cumcount(ascending=False).to_numpy() < 6]
    s = last6.groupby(["house", "item"])["sold_lo"].agg(["sum", "count"])
    sold6 = s["sum"].where(s["count"] >= 3)
    key_now = pd.MultiIndex.from_frame(now[["house", "item"]])
    pool = pd.DataFrame({"house": now["house"].to_numpy(), "item": now["item"].to_numpy(),
                         "mkt": now["mkt"].to_numpy(float), "d5": now["d5"].to_numpy(float),
                         "sold6": sold6.reindex(key_now).to_numpy(float)})
    pool["fill"] = (pool["d5"] >= 5) & (pool["sold6"] >= 6)
    _POOL.clear()
    _POOL[key] = pool
    return pool


def _qty(pool: pd.DataFrame, stake: float) -> np.ndarray:
    return np.maximum(1.0, np.minimum(pool["d5"].to_numpy(float), np.floor(stake / pool["mkt"].to_numpy(float))))


def _pick(pool: pd.DataFrame, score: np.ndarray, top: float, stake: float, sell: bool, buy: bool = True) -> pd.DataFrame:
    """Per house, among rows with a score: buy the top `top` share where fill holds, sell-signal the bottom share.
    A sell's score is its strength, minus the model's score (the lowest score is the strongest sell): the engine keeps
    each side's best scores (red team, round 2: with the raw scores the sells ranked last and the cap dropped them)."""
    p = pool.assign(score=score)
    p = p[np.isfinite(p["score"].to_numpy(float))]
    if p.empty:
        return empty_decisions()
    pct = p.groupby("house")["score"].rank(pct=True, method="average").to_numpy()
    parts = []
    if buy:
        b = p[(pct > 1 - top) & p["fill"].to_numpy()]
        parts.append(pd.DataFrame({"house": b["house"], "item": b["item"], "side": "buy", "qty": _qty(b, stake),
                                   "limit": np.nan, "score": b["score"]}))
    if sell:
        lo = p[pct <= top]
        parts.append(pd.DataFrame({"house": lo["house"], "item": lo["item"], "side": "sell", "qty": 1.0,
                                   "limit": np.nan, "score": -lo["score"]}))
    if not parts:
        return empty_decisions()
    return pd.concat(parts, ignore_index=True)


def from_score_model(model, top: float = 0.1, hold: int = 6, refit: str | None = "day", window: int = 72,
                     stake: float = STAKE, sell: bool = True, name: str | None = None, family: str | None = None) -> Trader:
    """A harness score model (an object or module with score(past, static, state) and an optional fit; or the path of
    its file) as a trader. The model and its file are not changed; `fit`, when it has one, is refitted on the past per
    `refit` and `window`."""
    path = None
    if isinstance(model, (str, Path)):
        path = str(Path(model).resolve())
        model = H.load_model(path)
    elif getattr(model, "__file__", None):
        path = str(Path(model.__file__).resolve())
    if not hasattr(model, "score"):
        raise TraderError("a score model needs score(past, static, state)")
    if not 0 < top <= 0.5:
        raise TraderError(f"top must be in (0, 0.5], got {top}")
    base = name or getattr(model, "NAME", None) or getattr(model, "__name__", "model")
    known = next((k for k, v in H.KNOWN.items() if v is model), None)

    def decide(past, static, state):
        pool = _now_pool(past)
        s = model.score(past, static, state)
        if s is None or len(s) == 0 or pool.empty:
            return empty_decisions()
        s = pd.Series(s)
        s = s[~s.index.duplicated(keep="last")]
        sc = s.reindex(pd.MultiIndex.from_frame(pool[["house", "item"]])).to_numpy(float)
        return _pick(pool, sc, top, stake, sell)

    if known:
        spec = ("known", known, top, hold, refit, window, stake, sell, name, family)
    elif path:
        spec = ("score_model", path, top, hold, refit, window, stake, sell, name, family)
    else:
        spec = None
    return Trader(name=f"{base}-{hold}h" if name is None else name, family=family or ("known" if known else "model"),
                  hold=hold, refit=refit if hasattr(model, "fit") else None, window=window, decide=decide,
                  fit=getattr(model, "fit", None), spec=spec, sha256=file_sha256(path) if path else None)


def known_trader(effect: str, top: float = 0.1, hold: int = 6, stake: float = STAKE) -> Trader:
    """The harness's known effect `gap` or `rev` through the adapter: NAME known-<effect>-<hold>h, FAMILY known."""
    if effect not in H.KNOWN:
        raise TraderError(f"known effects are {sorted(H.KNOWN)}, got {effect!r}")
    return from_score_model(H.KNOWN[effect], top=top, hold=hold, stake=stake)


def random_trader(seed: int, top: float = 0.1, hold: int = 6, stake: float = STAKE, sell: bool = True,
                  side: str | None = None) -> Trader:
    """The luck baseline: the adapter's buys and sells drawn from the same pool with a random score. The draw at hour t
    depends on (seed, t) and the pool only. `side` "buy" (NAME null-buy-<seed>-<hold>h) or "sell" (null-sell-...,
    one unit a sell, as the adapter) draws one side only: each side of a candidate is graded against its own nulls
    (red team, round 2); None draws both (null-random-...)."""
    seed = int(seed)
    if side not in (None, "buy", "sell"):
        raise TraderError(f"a random trader's side is 'buy', 'sell' or None, got {side!r}")
    do_buy, do_sell = side in (None, "buy"), (side is None and sell) or side == "sell"

    def decide(past, static, state):
        pool = _now_pool(past)
        if pool.empty:
            return empty_decisions()
        t = int(past["t"].max())
        rng = np.random.default_rng([seed, t])
        order = np.lexsort((pool["item"].to_numpy(), pool["house"].to_numpy()))   # the draw does not hang on row order
        pool = pool.iloc[order].reset_index(drop=True)
        return _pick(pool, rng.random(len(pool)), top, stake, do_sell, do_buy)

    name = f"null-random-{seed}-{hold}h" if side is None else f"null-{side}-{seed}-{hold}h"
    return Trader(name=name, family="null", hold=hold, refit=None, window=1, decide=decide,
                  spec=("random", seed, top, hold, stake, sell, side))


def build(spec: tuple) -> Trader:
    """The trader a spec describes (in a spawned worker)."""
    kind = spec[0]
    if kind == "file":
        return load_trader(spec[1])
    if kind == "known":
        _, eff, top, hold, refit, window, stake, sell, name, family = spec
        return from_score_model(H.KNOWN[eff], top, hold, refit, window, stake, sell, name, family)
    if kind == "score_model":
        _, path, top, hold, refit, window, stake, sell, name, family = spec
        return from_score_model(path, top, hold, refit, window, stake, sell, name, family)
    if kind == "random":
        _, seed, top, hold, stake, sell, *rest = spec
        return random_trader(seed, top, hold, stake, sell, rest[0] if rest else None)
    raise TraderError(f"unknown trader spec {spec!r}")


def describe(tr: Trader) -> dict:
    """What the ledger's sidecar keeps of a trader."""
    spec = None if tr.spec is None else [x if not isinstance(x, float) or math.isfinite(x) else None for x in tr.spec]
    return {"name": tr.name, "family": tr.family, "hold": tr.hold, "refit": tr.refit, "window": tr.window,
            "spec": spec, "sha256": tr.sha256}
