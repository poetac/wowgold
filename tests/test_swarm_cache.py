"""The board's cached scoring gives the same tables and lines as the plain one (research/swarm/harness.py `run`).

A small synthetic market and dummy models: nothing from the private lab is needed or used."""
from __future__ import annotations

import json
import sys
import types
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

SWARM = Path(__file__).resolve().parents[1] / "research" / "swarm"
sys.path.insert(0, str(SWARM))
import board as B  # noqa: E402
import harness as H  # noqa: E402

HOUSES = [111, 114, 116, 124]


def _market(seed: int, t0: int, hours: int, houses=HOUSES, items: int = 45) -> pd.DataFrame:
    """Long table like harness.load gives: random walks of market value with listings and sales around them."""
    rng = np.random.default_rng(seed)
    rows = []
    for house in houses:
        base = rng.uniform(50, 5000, items)
        walk = np.cumsum(rng.normal(0, 0.04, (hours, items)), axis=0)
        for k in range(hours):
            mkt = base * np.exp(walk[k])
            for i in range(items):
                if rng.random() < 0.03:          # an item missing at an hour now and then
                    continue
                n = int(rng.integers(5, 60))
                rows.append({"item": 1000 + i, "n": n, "qty": float(rng.integers(20, 400)), "min": mkt[i] * rng.uniform(.8, 1),
                             "mkt": mkt[i], "p10": mkt[i], "p25": mkt[i] * 1.05, "p50": mkt[i] * 1.1,
                             "d5": float(rng.integers(0, 20)), "d10": 0.0, "d25": 0.0, "cost10": 0.0,
                             "sold_lo": float(rng.integers(0, 4)), "sold_hi": 0.0, "new_qty": 0.0,
                             "house": np.int16(house), "t": np.int32(t0 + k)})
    df = pd.DataFrame(rows)
    for c in df.columns:
        if c not in ("house", "t"):
            df[c] = df[c].astype(np.int32 if c == "item" else np.float32)
    return df.sort_values(["house", "t", "item"]).reset_index(drop=True)


def _model(name: str, horizons=None, fit: bool = True) -> types.ModuleType:
    """A pure model: cheap against its own last six hours, weighted by what it learned of each item."""
    m = types.ModuleType(name)
    m.NAME = name
    if horizons:
        m.HORIZONS = horizons
    if fit:
        def _fit(history, static):
            return history.groupby("item")["mkt"].mean().rank(pct=True)
        m.fit = _fit

    def score(past, static, state):
        t = past["t"].max()
        now = past[past["t"] == t].set_index(["house", "item"])["mkt"]
        before = past[past["t"] >= t - 6].groupby(["house", "item"])["mkt"].mean()
        s = np.log(before.reindex(now.index) / now)
        if state is not None:
            s = s * (1 + state.reindex(now.index.get_level_values("item")).fillna(0.5).to_numpy())
        return s.dropna()
    m.score = score
    return m


def _stateful() -> types.ModuleType:
    """A model that remembers what it saw: its first hour's answer changes once it has seen later hours."""
    m = types.ModuleType("remembers")
    m.NAME, m.seen = "remembers", []

    def score(past, static, state):
        m.seen.append(int(past["t"].max()))
        now = past[past["t"] == past["t"].max()].set_index(["house", "item"])["mkt"]
        return np.log(now.astype(float)) * len(m.seen)
    m.score = score
    return m


def _clumsy() -> types.ModuleType:
    """A model that writes into the rows it is handed (allowed: they are its own copy)."""
    m = types.ModuleType("clumsy")
    m.NAME = "clumsy"

    def score(past, static, state):
        past["mkt"] = past["mkt"] * 0 + 1.0
        past.sort_values("item", ascending=False, inplace=True)
        past.drop(columns=["min"], inplace=True)
        now = past[past["t"] == past["t"].max()]
        return pd.Series(-now["item"].to_numpy(float), index=pd.MultiIndex.from_frame(now[["house", "item"]]))
    m.score = score
    return m


@pytest.fixture(scope="module")
def data():
    return {"learned": _market(1, 600, 30, houses=[111, 116]), "day": _market(2, 682, 24)}


def test_block_gives_the_same_tables_as_run(data):
    model, day, learned = _model("dummy"), data["day"], data["learned"]
    block = H.Block(day, [111, 116], HOUSES, H.ALL_HORIZONS, learned)
    got = H.run_cached(model, block, {}, H.ALL_HORIZONS)
    assert got is not None
    for h in H.ALL_HORIZONS:
        want = H.run(model, day, {}, [111, 116], HOUSES, h, learned=learned)
        assert len(want) > 0
        pd.testing.assert_frame_equal(got[h], want)
        assert H.metrics(got[h]) == H.metrics(want)


def test_open_house_runs_agree_too(data):
    """Without `learned` (the open houses and the exam), fit on some houses and score others."""
    model, day = _model("dummy", horizons=(3, 6)), data["day"]
    got = H.run_horizons(model, day, {}, [111, 116], [114, 124], (3, 6))
    for h in (3, 6):
        pd.testing.assert_frame_equal(got[h], H.run(model, day, {}, [111, 116], [114, 124], h))


def test_a_model_that_remembers_is_caught(data):
    block = H.Block(data["day"], [111], HOUSES, (6,), data["learned"])
    assert H.run_cached(_stateful(), block, {}, (6,)) is None


def test_models_scored_side_by_side_do_not_see_each_others_writes(data):
    """The rows up to an hour are cut once and shared: a model that writes into its copy changes nothing for the
    next one, and is itself sent to `run` (which works the known effects out from the rows it wrote into)."""
    day, learned = data["day"], data["learned"]
    models = [_clumsy(), _model("dummy"), H.KNOWN["gap"], _clumsy(), H.KNOWN["rev"]]
    block = H.Block(day, [111, 116], HOUSES, H.ALL_HORIZONS, learned)
    got = H.run_cached_many(models, block, {}, [H.ALL_HORIZONS] * len(models))
    assert got[0] is None and got[3] is None
    for m, res in zip(models, got):
        if res is not None:
            for h in (1, 12):
                pd.testing.assert_frame_equal(res[h], H.run(m, day, {}, [111, 116], HOUSES, h, learned=learned))
    res = H.run_horizons(_clumsy(), day, {}, [111, 116], HOUSES, (6,), learned=learned)
    pd.testing.assert_frame_equal(res[6], H.run(_clumsy(), day, {}, [111, 116], HOUSES, 6, learned=learned))


def test_fast_metrics_are_the_definition(data):
    """The scorer's numbers from plain arrays equal its own definition, float for float, ties and gaps included."""
    j = H.run(_model("dummy"), data["day"], {}, [111, 116], HOUSES, 6, learned=data["learned"])
    j = j.assign(s=j["s"].round(1))                         # many ties
    j.loc[j.index[::7], "rev"] = np.nan                     # gaps in the known effects
    j.loc[j.index[::11], "usual"] = np.nan
    assert H._per_hour_fast(j) is not None
    plain = lambda x: json.dumps(x, default=lambda o: o.item())       # noqa: E731  (numpy scalars as numbers)
    assert plain(H._per_hour_fast(j)) == plain(H._per_hour(j))
    assert json.dumps(H.metrics(j), sort_keys=True) == json.dumps(H.metrics(j, plain=True), sort_keys=True)


def _board(tmp_path, monkeypatch, data, name: str) -> dict:
    home = tmp_path / name
    (home / "models").mkdir(parents=True)
    models = {"alpha": _model("alpha", horizons=(6, 12)), "beta": _model("beta", fit=False), "remembers": _stateful(),
              "clumsy": _clumsy()}
    board = {"models": {n: {"file": f"models/{n}.py", "frozen": "2026-11-28", "forward": {}} for n in models},
             "known": {k: {"forward": {}} for k in H.KNOWN}}
    (home / "board.json").write_text(json.dumps(board), encoding="utf-8")
    monkeypatch.setattr(B, "HOME", home)
    monkeypatch.setattr(B, "BOARD", home / "board.json")
    monkeypatch.setattr(H, "load_static", lambda _d: {})
    monkeypatch.setattr(H, "load", lambda d: data["learned"] if d == "dev" else data["days"])
    monkeypatch.setattr(H, "load_model", lambda p: models[Path(p).stem])
    return home


def test_forward_lines_match_the_old_path(tmp_path, monkeypatch, capsys, data):
    """The whole board step: the old path, the cached one, and the cached one split over two forked workers give the
    same board, byte for byte."""
    # two full market days after the freeze (Nov 29 and 30): t = 682 is 2026-11-29 10:00 UTC
    three = [111, 114, 116]
    data = dict(data, days=pd.concat([_market(2, 682, 24, houses=three, items=35), _market(3, 706, 24, houses=three, items=35)],
                                     ignore_index=True))
    out = {}
    for run in ("old", "new", "jobs2"):
        home = _board(tmp_path, monkeypatch, data, run)
        a = types.SimpleNamespace(data="ds", dev="dev", archives="arch", old_path=run == "old", jobs=2 if run == "jobs2" else 1)
        B.forward(a)
        out[run] = (home / "board.json").read_text(encoding="utf-8")
        if run == "new":        # (a forked worker's note goes to its own stderr)
            err = capsys.readouterr().err
            assert "remembers: off the shared path" in err and "clumsy: off the shared path" in err
    assert out["old"] == out["new"] == out["jobs2"]
    board = json.loads(out["new"])
    days = board["models"]["alpha"]["forward"]
    assert sorted(days) == ["2026-11-29", "2026-11-30"] and sorted(days["2026-11-29"]) == ["12", "6"]
    assert days["2026-11-29"]["6"]["rows"] > 0 and days["2026-11-29"]["6"]["ic"] is not None
    assert sorted(board["known"]["gap"]["forward"]["2026-11-30"]) == ["1", "12", "3", "6"]
