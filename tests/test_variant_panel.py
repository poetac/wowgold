"""The pooled panel quantile-regression backtest variant (research/forecast/variants/panel.py) on a small synthetic
five-house market: the quantile solver, causality (rows after `now` change nothing) and the output's shape."""

from __future__ import annotations

import importlib.util
import math
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]


def _mod():
    p = ROOT / "research" / "forecast" / "variants" / "panel.py"
    s = importlib.util.spec_from_file_location("panel_variant_test", p)
    m = importlib.util.module_from_spec(s)
    s.loader.exec_module(m)
    return m


def _write_market(d: Path, hours: int = 72, items: int = 40, seed: int = 3, bump_after=None) -> None:
    """Five dev houses, one archive file per house (the loader only globs h<house>_*.csv.gz)."""
    rng = np.random.default_rng(seed)
    ts = pd.date_range(pd.Timestamp("2026-11-27T18:26Z"), periods=hours, freq="h")
    for h in (111, 113, 116, 117, 120):
        rows = []
        for i in range(items):
            lvl = 1000.0 * (i + 1) * math.exp(rng.normal(0, 0.1))
            for t in ts:
                lvl *= math.exp(rng.normal(0, 0.05))
                p = round(lvl * (3.0 if bump_after is not None and t > bump_after else 1.0))
                rows.append({"ts": t.strftime("%Y-%m-%dT%H:%MZ"), "item": 100 + i, "qty": 10 + i, "mkt": p,
                             "sold_lo": int(rng.integers(0, 3))})
        pd.DataFrame(rows).to_csv(d / f"h{h}_2026-11-27.csv.gz", index=False)


class _Env:
    def __init__(self, archives, house=111):
        self.archives, self.house, self.cache = str(archives), house, {}


def _hist(d: Path, house: int, now: pd.Timestamp) -> pd.DataFrame:
    df = pd.read_csv(d / f"h{house}_2026-11-27.csv.gz")
    df["ts"] = pd.to_datetime(df["ts"], utc=True)
    return df[df["ts"] <= now]


def test_qreg_recovers_quantiles():
    m = _mod()
    rng = np.random.default_rng(0)
    x = rng.uniform(0, 1, 20000)
    y = 2 * x + rng.normal(0, 1, x.size)
    X = np.stack([np.ones_like(x), x], axis=1)
    for q in (0.1, 0.5, 0.9):
        b = m.qreg(X, y, q)
        z = {0.1: -1.2816, 0.5: 0.0, 0.9: 1.2816}[q]
        assert abs(b[0] - z) < 0.08 and abs(b[1] - 2) < 0.12
        assert abs(np.mean(y <= X @ b) - q) < 0.02


def test_forecast_shape_and_causality(tmp_path, monkeypatch):
    m = _mod()
    monkeypatch.setattr(m, "MIN_PAIRS", 200)
    now = pd.Timestamp("2026-11-29T14:26Z")
    a, b = tmp_path / "a", tmp_path / "b"
    a.mkdir(); b.mkdir()
    _write_market(a)
    _write_market(b, bump_after=now)                  # the same market, prices x3 after now on every house
    out = {}
    for d in (a, b):
        fc = m.panel(_hist(d, 111, now), None, now, (0.25, 0.5, 1.0), _Env(d))
        out[d.name] = fc.sort_values(["h", "item"]).reset_index(drop=True)
    fa, fb = out["a"], out["b"]
    assert set(fa.columns) >= {"item", "h", "median", "p10", "p90"}
    assert len(fa) == 40 * 3
    assert (fa["p10"] <= fa["median"]).all() and (fa["median"] <= fa["p90"]).all()
    assert np.isfinite(fa[["median", "p10", "p90"]].to_numpy()).all()
    pd.testing.assert_frame_equal(fa, fb)               # rows after now change nothing


def test_refuses_holdout_house(tmp_path):
    m = _mod()
    _write_market(tmp_path, hours=12, items=3)
    env = _Env(tmp_path, house=114)
    try:
        m.panel(pd.DataFrame(), None, pd.Timestamp("2026-11-28T04:26Z"), (0.25,), env)
    except ValueError:
        return
    raise AssertionError("house 114 must be refused")
