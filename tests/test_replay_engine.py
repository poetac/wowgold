"""The replay engine and the trader contract (research/swarm/replay/engine.py, trader.py) on a synthetic market.

Synthetic rows only. fills.py is someone else's piece: the settlement here is a minimal stand-in (buy at the next
hour's market value, exit HOLD hours later at the lowest listing less the house's cut)."""
from __future__ import annotations

import json
import multiprocessing as mp
import sys
import warnings
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

REPLAY = Path(__file__).resolve().parents[1] / "research" / "swarm" / "replay"
sys.path.insert(0, str(REPLAY))
sys.path.insert(0, str(REPLAY.parent))
import engine as E  # noqa: E402
import harness as H  # noqa: E402
import trader as T  # noqa: E402

HOUSES = (111, 114, 116, 124)


def _market(seed: int = 0, hours: int = 40, items: int = 60, t0: int = 24 * 27 + 4) -> pd.DataFrame:
    """A long table as harness.load gives it: random walks, liquid books, steady sales, an item missing now and then."""
    rng = np.random.default_rng(seed)
    parts = []
    for house in HOUSES:
        base = rng.uniform(50, 5000, items)
        walk = np.cumsum(rng.normal(0, 0.03, (hours, items)), axis=0)
        mkt = (base * np.exp(walk)).ravel()
        n = len(mkt)
        f = pd.DataFrame({
            "item": np.tile(np.arange(1000, 1000 + items), hours), "n": rng.integers(5, 60, n).astype(float),
            "qty": rng.integers(20, 400, n).astype(float), "min": mkt * rng.uniform(0.85, 1.0, n), "mkt": mkt,
            "p10": mkt, "p25": mkt * 1.05, "p50": mkt * 1.1, "d5": rng.integers(0, 30, n).astype(float),
            "d10": 0.0, "d25": 0.0, "cost10": 0.0, "sold_lo": rng.integers(0, 4, n).astype(float), "sold_hi": 0.0,
            "new_qty": 0.0, "house": np.int16(house), "t": np.repeat(np.arange(t0, t0 + hours), items).astype(np.int32)})
        parts.append(f[rng.random(n) > 0.03])
    df = pd.concat(parts, ignore_index=True)
    for c in df.columns:
        if c not in ("house", "t"):
            df[c] = df[c].astype(np.int32 if c == "item" else np.float32)
    return df.sort_values(["house", "t", "item"]).reset_index(drop=True)


def stand_in_settle(dec: pd.DataFrame, df: pd.DataFrame) -> pd.DataFrame:
    """Buy at the next hour's mkt, sell HOLD hours later at that hour's min less the cut (sell rows: nothing paid)."""
    d = dec.copy()
    px = df.set_index(["house", "item", "t"])
    d["t_fill"] = d["t"] + 1
    d["t_exit"] = d["t_fill"] + d["hold"]
    key = lambda c: pd.MultiIndex.from_arrays([d["house"], d["item"], d[c]])        # noqa: E731
    fill = px["mkt"].reindex(key("t_fill")).to_numpy(float)
    out = px["min"].reindex(key("t_exit")).to_numpy(float)
    cut = np.where(d["house"].isin(list(H.NEUTRAL)), H.NEUTRAL_CUT, H.CUT)
    buy = (d["side"] == "buy").to_numpy()
    ok = buy & np.isfinite(fill)
    d["qty_filled"] = np.where(ok, d["qty"], 0.0)
    d["px_fill"] = np.where(ok, fill, np.nan)
    d["px_exit"] = np.where(ok, out * (1 - cut), np.nan)
    d["qty_sold"] = np.where(ok & np.isfinite(out), d["qty"], 0.0)
    d["pnl"] = np.where(ok, d["qty_sold"] * d["px_exit"] - d["qty_filled"] * d["px_fill"], np.nan)
    d["ret"] = d["pnl"] / (d["qty_filled"] * d["px_fill"])
    d["status"] = np.where(~buy, "signal", np.where(~ok, "nofill", np.where(np.isfinite(out), "filled", "open")))
    return d


@pytest.fixture(scope="module")
def df():
    warnings.simplefilter("ignore")
    return _market()


def _trader(name, decide, fit=None, refit=None, window=24, hold=3):
    return T.Trader(name=name, family="test", hold=hold, refit=refit, window=window, decide=decide, fit=fit)


def _cheap(past, static, state):
    """Buy the five cheapest-against-their-last-hours items per house, 3 units each."""
    t = past["t"].max()
    now = past[past["t"] == t]
    prev = past[past["t"] == t - 3].set_index(["house", "item"])["mkt"]
    s = -np.log(now.set_index(["house", "item"])["mkt"] / prev.reindex(pd.MultiIndex.from_frame(now[["house", "item"]])))
    s = s.dropna().groupby(level=0, group_keys=False).nlargest(5)
    return pd.DataFrame({"house": s.index.get_level_values(0), "item": s.index.get_level_values(1), "side": "buy",
                         "qty": 3.0, "limit": np.nan, "score": s.to_numpy()})


# ---------------------------------------------------------------------------------------------- the contract
def test_load_trader_checks_the_contract(tmp_path):
    good = tmp_path / "good.py"
    good.write_text('NAME = "g"\nFAMILY = "f"\nHOLD = 6\nREFIT = "day"\nWINDOW = 72\n'
                    "def fit(history, static):\n    return 1\n"
                    "def decide(past, static, state):\n    return None\n", encoding="utf-8")
    tr = T.load_trader(good)
    assert (tr.name, tr.family, tr.hold, tr.refit, tr.window) == ("g", "f", 6, "day", 72)
    assert tr.sha256 == T.file_sha256(good) and tr.spec == ("file", str(good.resolve()))
    for bad, why in [("HOLD = 30", "HOLD"), ("HOLD = 0", "HOLD"), ('REFIT = "week"', "REFIT"), ("WINDOW = 9999", "WINDOW"),
                     ('NAME = ""', "NAME")]:
        p = tmp_path / f"bad{abs(hash(bad))}.py"
        p.write_text(good.read_text(encoding="utf-8") + bad + "\n", encoding="utf-8")
        with pytest.raises(T.TraderError, match=why):
            T.load_trader(p)
    p = tmp_path / "nodecide.py"
    p.write_text('NAME = "x"\nFAMILY = "f"\nHOLD = 6\nREFIT = None\nWINDOW = 2\n', encoding="utf-8")
    with pytest.raises(T.TraderError, match="decide"):
        T.load_trader(p)


def test_bad_decisions_fail_loudly(df):
    for ans, why in [(pd.DataFrame({"house": [111], "item": [1000], "side": ["hold"], "qty": [1]}), "side"),
                     (pd.DataFrame({"house": [999], "item": [1000], "side": ["buy"], "qty": [1]}), "houses"),
                     (pd.DataFrame({"house": [111], "item": [1000], "side": ["buy"], "qty": [0]}), "qty"),
                     (pd.DataFrame({"house": [111], "item": [1000], "side": ["buy"]}), "lack"),
                     ([1, 2], "DataFrame")]:
        tr = _trader("bad", lambda p, s, st, a=ans: a)
        with pytest.raises(T.TraderError, match=why):
            E.decide_all([tr], df, {}, hours=[int(df["t"].max())])


# ---------------------------------------------------------------------------------------------- no look-ahead
def test_no_trader_sees_a_later_hour(df):
    seen, fits = [], []
    hours = E.decision_hours(df)

    def fit(history, static):
        fits.append((int(history["t"].min()), int(history["t"].max())))
        return len(fits)

    def decide(past, static, state):
        seen.append((int(past["t"].max()), len(past), state))
        return None

    E.decide_all([_trader("spy", decide, fit, refit="day", window=10)], df, {})
    assert [s[0] for s in seen] == hours                       # each call sees its own hour last, nothing later
    for (tmax, n, _), t in zip(seen, hours):
        assert n == int((df["t"] <= t).sum())                 # and every row up to it
    refits = [hours[0]] + [t for t in hours[1:] if t % 24 == 10]
    assert len(fits) == len(refits)
    for (lo, hi), t in zip(fits, refits):
        assert hi == t - 1 and lo >= t - 10                    # strictly before the hour, within WINDOW
    assert [s[2] for s in seen] == [sum(1 for r in refits if r <= t) for t in hours]


def test_a_trader_that_writes_into_its_rows_is_caught(df):
    def writer(past, static, state):
        past.loc[past.index[-1], "mkt"] = 1.0                  # tries to change what the next trader sees
        return None

    def adder(past, static, state):
        past["leak"] = 0
        return None

    hours = E.decision_hours(df)[:4]
    for bad in (writer, adder):
        with pytest.raises(T.TraderError, match="wrote into the rows"):
            E.decide_all([_trader("bad", bad), _trader("ok", _cheap)], df, {}, hours=hours)
    clean = E.decide_all([_trader("ok", _cheap)], df, {}, hours=hours)
    with pytest.warns(UserWarning, match="dropped"):
        mixed = E.decide_all([_trader("bad", writer), _trader("ok", _cheap)], df, {}, hours=hours, on_error="skip")
    assert "bad" in mixed.attrs["failed"]
    pd.testing.assert_frame_equal(mixed, clean)                # the others saw the rows untouched


def test_a_fit_that_writes_into_its_history_is_caught(df):
    def fit(history, static):
        history.sort_values("mkt", inplace=True)

    with pytest.raises(T.TraderError, match="history"):
        E.decide_all([_trader("f", lambda p, s, st: None, fit, refit="day")], df, {}, hours=E.decision_hours(df)[:2])


# ---------------------------------------------------------------------------------------------- caps
def test_caps_per_house_and_capital(df):
    def greedy(past, static, state):
        now = past[past["t"] == past["t"].max()]
        return pd.DataFrame({"house": now["house"], "item": now["item"], "side": "buy", "qty": 2.0,
                             "limit": np.nan, "score": now["mkt"].to_numpy(float)})

    dec = E.decide_all([_trader("greedy", greedy)], df, {}, capital=100000, max_per_house=20)
    assert dec.groupby(["t", "house"]).size().max() <= 20
    px = df.set_index(["house", "item", "t"])["mkt"]
    cost = dec["qty"] * px.reindex(pd.MultiIndex.from_frame(dec[["house", "item", "t"]])).to_numpy(float)
    per_hour = cost.groupby(dec["t"]).sum()
    assert (per_hour <= 100000 + 1e-6).all() and (per_hour > 90000).all()
    assert (dec["qty"] >= 1).all() and (dec["qty"] == np.floor(dec["qty"])).all()
    one = dec[dec["t"] == dec["t"].min()]
    assert one["house"].iloc[:len(HOUSES)].nunique() == len(HOUSES)     # every house's best first

    unl = E.decide_all([_trader("greedy", greedy)], df, {}, capital=1e12, max_per_house=3)
    assert (unl.groupby(["t", "house"]).size() == 3).all()
    top = unl[unl["t"] == unl["t"].min()].sort_values(["house", "score"])
    now = df[df["t"] == unl["t"].min()]
    best = now.sort_values("mkt").groupby("house").tail(3).sort_values(["house", "mkt"])
    assert top["item"].tolist() == best["item"].tolist()


def test_sells_use_their_own_held_stock_budget_not_the_buys_capital():
    """Red team, round 2: a sell's units count against a separate held-stock budget (qty x the market value), so a
    huge claimed holding is cut down; it does not take the buys' capital."""
    d = pd.DataFrame({"house": np.int16([111] * 3), "item": np.int32([1, 2, 3]), "side": ["sell", "buy", "buy"],
                      "qty": [1e6, 2.0, 5.0], "limit": [np.nan, 100.0, np.nan], "score": [3.0, 2.0, 1.0]})
    mkt = pd.Series([10.0, 100.0, 40.0], index=pd.MultiIndex.from_tuples([(111, 1), (111, 2), (111, 3)]))
    c = E.cap(d, mkt, capital=300)
    assert c["side"].tolist() == ["sell", "buy", "buy"] and c["qty"].tolist() == [30.0, 2.0, 2.0]
    # a held-stock decision on a good with no market value and no ask cannot be valued: dropped
    d2 = pd.concat([d, pd.DataFrame({"house": np.int16([111]), "item": np.int32([9]), "side": ["sell"], "qty": [5.0],
                                     "limit": [np.nan], "score": [9.0]})], ignore_index=True)
    assert 9 not in E.cap(d2, mkt, capital=300)["item"].tolist()


def test_buys_and_sells_are_capped_apart_and_the_adapters_sells_survive(df):
    """Red team, round 2: one cap of 20 a house over both sides kept the top scores, and the adapter's sells carry the
    lowest: the known gap trader had no sell at all in the baseline. Each side now keeps its own 20 a house, sells by
    their own strength (the adapter gives a sell minus the model's score)."""
    d = pd.DataFrame({"house": np.int16([111] * 50), "item": np.int32(np.arange(50)),
                      "side": ["buy"] * 25 + ["sell"] * 25, "qty": 1.0, "limit": np.nan,
                      "score": np.r_[np.arange(100, 125), -np.arange(25)].astype(float)})
    mkt = pd.Series(1.0, index=pd.MultiIndex.from_arrays([d["house"], d["item"]]))
    c = E.cap(d, mkt, capital=1e9, max_per_house=20)
    assert (c["side"] == "buy").sum() == 20 and (c["side"] == "sell").sum() == 20
    assert set(c.loc[c["side"] == "sell", "score"]) == set(-np.arange(20.0))      # the 20 strongest sells
    dec = E.decide_all([T.known_trader("gap")], df, {})
    assert (dec["side"] == "sell").sum() > 0 and (dec["side"] == "buy").sum() > 0
    assert dec.groupby(["t", "house", "side"]).size().max() <= 20
    g = H.gap_score(df[df["t"] <= int(dec["t"].max())])
    assert len(g)                                                                # the model's own scores are untouched


def test_a_missing_10_utc_snapshot_does_not_skip_the_days_refit(df):
    """Red team, round 2: REFIT "day" refitted only at t % 24 == 10, so a day whose 10:00 snapshot is missing kept
    yesterday's fit. It refits at the first decision hour at or after 10:00 of each market day."""
    seen = []

    def decide(past, static, state):
        seen.append((int(past["t"].max()), state))
        return T.empty_decisions()

    tr = _trader("fitter", decide, fit=lambda history, static: object(), refit="day", window=6)
    hrs = E.decision_hours(df)
    gone = [h for h in hrs if h % 24 == E.DAY_START]
    assert gone
    E.decide_all([tr], df[~df["t"].isin(gone)], {})
    fit_hours = [t for i, (t, st) in enumerate(seen) if i == 0 or st is not seen[i - 1][1]]
    days = sorted({(t - E.DAY_START) // 24 for t, _ in seen})
    assert len(fit_hours) == len(days)                                   # one fit per market day, the first included
    assert all(t % 24 == E.DAY_START + 1 for t in fit_hours[1:])         # the first hour after the missing 10:00


# ---------------------------------------------------------------------------------------------- built-in traders
def test_adapter_buys_the_top_tenth_where_it_can_fill(df):
    tr = T.known_trader("gap", hold=6)
    assert (tr.name, tr.family, tr.hold, tr.spec[0]) == ("known-gap-6h", "known", 6, "known")
    dec = E.decide_all([tr], df, {}, capital=1e12, max_per_house=10**6)
    assert set(dec["side"]) == {"buy", "sell"}
    j = dec.merge(df, on=["house", "item", "t"], suffixes=("", "_row"))
    assert len(j) == len(dec)
    assert ((j["n"] >= H.MIN_N) & (j["qty_row"] >= H.MIN_QTY)).all()          # liquid only
    buys = j[j["side"] == "buy"]
    assert (buys["d5"] >= 5).all() and (buys["qty"] <= buys["d5"]).all()
    o = H.outcomes(df, 6)
    f = buys.merge(o[["house", "item", "t", "fill"]], on=["house", "item", "t"], how="left")
    assert f["fill"].dropna().all()                                             # the harness's fill condition
    t = int(dec["t"].iloc[len(dec) // 2])
    past = df[df["t"] <= t]
    g = H.gap_score(past)
    liquid = df[(df["t"] == t) & (df["n"] >= H.MIN_N) & (df["qty"] >= H.MIN_QTY)].set_index(["house", "item"]).index
    g = g[g.index.isin(liquid)]
    at = dec[(dec["t"] == t) & (dec["side"] == "buy")]
    for (house, item), s in zip(at[["house", "item"]].itertuples(index=False), at["score"]):
        gh = g.xs(house, level=0)
        assert s == pytest.approx(gh.loc[item]) and (gh <= s).mean() > 0.9   # top tenth of its house


def test_random_trader_is_seeded_and_draws_from_the_same_pool(df):
    hrs = E.decision_hours(df)[-6:]
    a = E.decide_all([T.random_trader(1)], df, {}, hours=hrs, capital=1e12, max_per_house=10**6)
    b = E.decide_all([T.random_trader(1)], df, {}, hours=hrs, capital=1e12, max_per_house=10**6)
    c = E.decide_all([T.random_trader(2)], df, {}, hours=hrs, capital=1e12, max_per_house=10**6)
    pd.testing.assert_frame_equal(a, b)
    assert not a[["house", "item"]].equals(c[["house", "item"]])
    g = E.decide_all([T.known_trader("gap")], df, {}, hours=hrs, capital=1e12, max_per_house=10**6)
    for side in ("buy", "sell"):                                  # about as many picks as the adapter makes
        assert abs((a["side"] == side).sum() - (g["side"] == side).sum()) <= 0.3 * (g["side"] == side).sum() + 3


def test_from_score_model_takes_a_file_and_refits(tmp_path, df):
    m = tmp_path / "m.py"
    m.write_text('NAME = "m"\nimport pandas as pd\n'
                 "def fit(history, static):\n    return history['t'].max()\n"
                 "def score(past, static, state):\n"
                 "    assert state < past['t'].max()\n"
                 "    now = past[past['t'] == past['t'].max()]\n"
                 "    return pd.Series(-now['mkt'].to_numpy(), index=pd.MultiIndex.from_frame(now[['house', 'item']]))\n",
                 encoding="utf-8")
    tr = T.from_score_model(str(m), hold=3)
    assert tr.name == "m-3h" and tr.refit == "day" and tr.sha256 == T.file_sha256(m) and tr.spec[0] == "score_model"
    dec = E.decide_all([tr], df, {})
    assert len(dec) and set(dec["hold"]) == {3}
    tr2 = T.build(tr.spec)
    assert (tr2.name, tr2.hold, tr2.window) == (tr.name, tr.hold, tr.window)


# ---------------------------------------------------------------------------------------------- the whole replay
def test_replay_ledger_and_jobs_give_the_same_rows(df):
    traders = [T.known_trader("gap"), T.known_trader("rev", hold=3), _trader("cheap", _cheap)] + \
              [T.random_trader(s) for s in range(4)]
    one = E.replay(traders, df, {}, settle=stand_in_settle)
    assert list(one.columns) == E.LEDGER_COLS
    assert set(one["trader"]) == {tr.name for tr in traders}
    assert (one["t_fill"] == one["t"] + 1).all()
    buys = one[(one["side"] == "buy") & (one["status"] == "filled")]
    assert len(buys) and np.isfinite(buys["pnl"]).all()
    if "fork" in mp.get_all_start_methods():
        many = E.replay(traders, df, {}, settle=stand_in_settle, jobs=3)
        pd.testing.assert_frame_equal(one, many)


def test_spawned_workers_rebuild_traders_from_specs(df, monkeypatch):
    traders = [T.known_trader("gap"), T.random_trader(7), T.random_trader(8)]
    hrs = E.decision_hours(df)[:5]
    one = E.decide_all(traders, df, {}, hours=hrs)
    monkeypatch.setattr(E.mp, "get_all_start_methods", lambda: ["spawn"])
    spawned = E.decide_all(traders, df, {}, hours=hrs, jobs=2)
    pd.testing.assert_frame_equal(one, spawned)
    with pytest.raises(T.TraderError, match="spec"):
        E.decide_all(traders + [_trader("hand", _cheap)], df, {}, hours=hrs, jobs=2)


def test_write_ledger(tmp_path, df):
    traders = [T.known_trader("gap"), T.random_trader(3)]
    led = E.replay(traders, df, {}, hours=E.decision_hours(df)[:8], settle=stand_in_settle)
    p = E.write_ledger(led, tmp_path / "run" / "a.csv.gz")
    back = pd.read_csv(p)
    assert list(back.columns) == E.LEDGER_COLS and len(back) == len(led)
    meta = json.loads(E.sidecar_path(p).read_text(encoding="utf-8"))
    assert set(meta["code"]["files"]) >= {"engine.py", "trader.py"}
    assert meta["code"]["files"]["engine.py"] == T.file_sha256(REPLAY / "engine.py")
    assert [t["name"] for t in meta["traders"]] == [tr.name for tr in traders]
    assert meta["ledger_sha256"] == T.file_sha256(p) and meta["rows"] == len(led)
    with pytest.raises(FileExistsError):
        E.write_ledger(led, p)


def test_a_fit_short_of_history_sits_out_until_its_window_fills(df):
    t0 = int(df["t"].min())
    calls = []

    def fit(history, static):
        if history["t"].nunique() < 10:
            raise ValueError("not enough hours")
        return 1

    def decide(past, static, state):
        calls.append(int(past["t"].max()))
        return None

    E.decide_all([_trader("slow", decide, fit, refit="day", window=20)], df, {})
    assert calls and calls[0] == t0 + 10 and calls == [t for t in E.decision_hours(df) if t >= t0 + 10]

    def never(history, static):
        raise ValueError("broken")

    with pytest.raises(T.TraderError, match="broken"):
        E.decide_all([_trader("never", decide, never, refit="day", window=20)], df, {})


# ---------------------------------------------------------------------------------------------- red team, Dec 6
def _peek_frames(past, static, state):
    import inspect
    f = inspect.currentframe().f_back
    while f is not None and "rows" not in f.f_locals:
        f = f.f_back
    full = f.f_locals["rows"].df                       # every row, the later hours too
    return T.empty_decisions() if full.empty else T.empty_decisions()


def test_a_trader_that_reaches_the_engines_frames_is_dropped(df):
    """The engine's own frames hold every row (the later hours too): a trader that climbs to them is a leak, dropped
    even when it would make no decision from what it saw."""
    hours = sorted(df["t"].unique())[30:33]
    peek = T.Trader(name="peek", family="test", hold=6, refit=None, window=24, decide=_peek_frames)
    with pytest.raises(T.TraderError, match="reached past its rows"):
        E.decide_all([peek], df, {}, hours=hours, on_error="raise")
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        dec = E.decide_all([peek, T.random_trader(1)], df, {}, hours=hours, on_error="skip")
    assert "peek" in dec.attrs["failed"] and "null-random-1-6h" not in dec.attrs["failed"]
    # guard=False: the old behaviour (nothing stops it)
    E.decide_all([peek], df, {}, hours=hours, on_error="raise", guard=False)


def test_a_trader_that_reads_a_file_is_dropped_even_when_it_hides_the_error(df, tmp_path):
    p = tmp_path / "later_rows.csv"
    df.head(5).to_csv(p, index=False)

    def reads(past, static, state):
        try:
            pd.read_csv(p)
        except Exception:
            pass                                        # swallowed: the guard still saw it
        return T.empty_decisions()

    def lists(past, static, state):
        import os
        os.listdir(tmp_path)
        return T.empty_decisions()

    hours = sorted(df["t"].unique())[30:32]
    for fn in (reads, lists):
        tr = T.Trader(name=fn.__name__, family="test", hold=6, refit=None, window=24, decide=fn)
        with pytest.raises(T.TraderError, match="reached past its rows"):
            E.decide_all([tr], df, {}, hours=hours, on_error="raise")

    def fits_from_disk(history, static):
        return open(p, encoding="utf-8").read()

    tr = T.Trader(name="fit-reads", family="test", hold=6, refit="day", window=24,
                  decide=lambda past, static, state: T.empty_decisions(), fit=fits_from_disk)
    with pytest.raises(T.TraderError, match="fit at t=.* reached past its rows"):
        E.decide_all([tr], df, {}, hours=hours, on_error="raise")


def test_the_guard_lets_library_warnings_and_plain_traders_through(df):
    """pandas looks up its caller's frame to place a warning: that is the library's, not a breach."""
    def warns(past, static, state):
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            s = past.groupby("item")["mkt"].mean()
            pd.Series([1, 2]).astype("float64")
            warnings.warn("plain warning", UserWarning, stacklevel=2)
        return T.empty_decisions() if len(s) else T.empty_decisions()

    hours = sorted(df["t"].unique())[30:33]
    tr = T.Trader(name="warns", family="test", hold=6, refit=None, window=24, decide=warns)
    dec = E.decide_all([tr, T.known_trader("gap"), T.random_trader(0)], df, {}, hours=hours, on_error="raise")
    assert not dec.attrs["failed"]


def test_deposit_base_is_the_merchants_buying_price():
    static = {"vendor": {7: 400.0}, "meta": {7: {"sell": 100, "buy": 400}, 8: {"sell": 0}, 9: {"name": "x"}}}
    assert E.deposit_base(static) == {7: 100.0}
    assert E.deposit_base({}) == {} and E.deposit_base(None) == {}


def test_replay_charges_the_deposit_on_unsold_units(df):
    """The default settlement gets the deposit base from static: the same buys cost more with a merchant price."""
    hours = sorted(df["t"].unique())[10:14]                 # settled inside the 40 hours (hold 6, window 12)
    tr = T.known_trader("gap")
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        a = E.replay([tr], df, {}, hours=hours)
        meta = {int(i): {"sell": 5.0} for i in df["item"].unique()}        # under every unsold unit's value
        b = E.replay([tr], df, {"meta": meta}, hours=hours)
    assert len(a) == len(b) > 0
    buy = a["side"] == "buy"                                # a sell is graded against posting later: both pay it
    un = (a["status"] == "unsold") & buy
    assert un.any()
    assert (b.loc[un, "pnl"] < a.loc[un, "pnl"]).all()
    assert (b.loc[~un & buy, "pnl"].fillna(0) == a.loc[~un & buy, "pnl"].fillna(0)).all()


# ---------------------------------------------------------------------------------------------- red team, round 2
def test_random_nulls_of_one_side_draw_that_side_only(df):
    hrs = E.decision_hours(df)[-6:]
    b, s = T.random_trader(3, side="buy"), T.random_trader(3, side="sell")
    assert (b.name, s.name) == ("null-buy-3-6h", "null-sell-3-6h")
    db = E.decide_all([b], df, {}, hours=hrs, capital=1e12, max_per_house=10**6)
    ds = E.decide_all([s], df, {}, hours=hrs, capital=1e12, max_per_house=10**6)
    assert set(db["side"]) == {"buy"} and set(ds["side"]) == {"sell"} and (ds["qty"] == 1).all()
    both = E.decide_all([T.random_trader(3)], df, {}, hours=hrs, capital=1e12, max_per_house=10**6)
    assert len(ds) == (both["side"] == "sell").sum()                 # the same pool and share as the adapter's sells
    assert T.build(s.spec).name == s.name


def _lgb_decide(past, static, state):
    import lightgbm as lgb
    now = past[past["t"] == past["t"].max()]
    X = now[["mkt", "min", "n"]].to_numpy(float)
    y = (now["min"] / now["mkt"]).to_numpy(float)
    bst = lgb.train({"objective": "regression", "verbose": -1, "num_threads": 1, "min_data_in_leaf": 5},
                    lgb.Dataset(X, y), num_boost_round=3)
    pred = bst.predict(X)
    return pd.DataFrame({"house": now["house"], "item": now["item"], "side": "buy", "qty": 1.0, "limit": np.nan,
                         "score": pred}).head(3)


def test_the_guard_lets_lightgbm_through_but_not_a_traders_own_ctypes(df):
    """Round 2: LightGBM hands its buffers to its C library with ctypes (ctypes.addressof): the owner allowed
    gradient-boosted learners, so ctypes called from a library's own code passes. ctypes called by the trader itself,
    and code dressed up under a library's file name, are still breaches."""
    pytest.importorskip("lightgbm")
    hours = sorted(df["t"].unique())[30:32]
    ok = T.Trader(name="lgb", family="gbm", hold=6, refit=None, window=24, decide=_lgb_decide)
    dec = E.decide_all([ok], df, {}, hours=hours, on_error="raise")
    assert len(dec) and not dec.attrs["failed"]

    def own_ctypes(past, static, state):
        import ctypes
        ctypes.addressof(ctypes.c_int(1))
        return T.empty_decisions()

    def disguised(past, static, state):
        import sysconfig
        fake = sysconfig.get_paths()["purelib"] + "/pandas/fake.py"
        ns = {}
        exec(compile("import sys\ndef peek():\n    return sys._getframe(3)\n", fake, "exec"), ns)
        ns["peek"]()
        return T.empty_decisions()

    def swapped(past, static, state):
        def f():
            return 1
        f.__code__ = f.__code__.replace(co_name="g")
        return T.empty_decisions()

    for fn in (own_ctypes, disguised, swapped):
        tr = T.Trader(name=fn.__name__, family="test", hold=6, refit=None, window=24, decide=fn)
        with pytest.raises(T.TraderError, match="reached past its rows"):
            E.decide_all([tr], df, {}, hours=hours, on_error="raise")
