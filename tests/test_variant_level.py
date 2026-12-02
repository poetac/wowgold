"""The research variant research/forecast/variants/level.py: shape of the forecast and causality of its inputs."""

import importlib.util
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]


def _mod():
    p = ROOT / "research" / "forecast" / "variants" / "level.py"
    s = importlib.util.spec_from_file_location("variant_level_test", p)
    m = importlib.util.module_from_spec(s)
    s.loader.exec_module(m)
    return m


def _hist(hours=60, items=40, seed=1):
    """Items around 100c with one-hour spikes (+60 %) that vanish, and a dip on the last hour for half of them."""
    rng = np.random.default_rng(seed)
    t0 = pd.Timestamp("2026-11-28T07:26Z")
    rows = []
    for i in range(items):
        for h in range(hours):
            p = 100 * np.exp(rng.normal(0, 0.02))
            if rng.random() < 0.08:
                p *= 1.6
            rows.append((t0 + pd.Timedelta(hours=h), 1000 + i, p, 1 if rng.random() < 0.5 else 0))
    df = pd.DataFrame(rows, columns=["ts", "item", "mkt", "sold_lo"])
    last = df["ts"] == df["ts"].max()
    df.loc[last & (df["item"] % 2 == 0), "mkt"] = 200.0     # a spike at the origin
    df.loc[last & (df["item"] % 2 == 1), "mkt"] = 50.0      # a dip at the origin
    return df


def test_spikes_fade_toward_the_level_and_short_horizons_stay_near_last():
    lv = _mod()
    hist = _hist()
    items, pts, model = lv.point(hist, (0.25, 1.0, 2.0))
    assert model["maxlag"] > 0 and model["pairs"] > 0
    spike = items % 2 == 0
    # the spikes in the history faded within the hour: the fitted spike decay is fast
    assert all(model["taus"][(b, 1)] <= 6 for b in range(lv.NB) if model["taus"][(b, 1)] != lv.TAU0_H)
    for h in (0.25, 1.0, 2.0):
        m = pts[h]
        assert np.all((m[spike] <= 200.0 + 1e-6) & (m[spike] >= 90.0))
        assert np.all((m[~spike] >= 50.0 - 1e-6) & (m[~spike] <= 110.0))
    # longer horizons sit closer to the level
    assert np.all(pts[2.0][spike] <= pts[0.25][spike] + 1e-9)


def test_cross_level_never_reads_rows_after_now():
    lv = _mod()
    hist = _hist(hours=30, items=5)
    now = hist["ts"].max()
    other = hist[["ts", "item", "mkt"]].copy()
    late = other.assign(ts=other["ts"] + pd.Timedelta(minutes=20), mkt=1e9)   # after now, same hour bucket
    idx = pd.date_range(hist["ts"].min().floor("h"), now.floor("h"), freq="h")
    items = pd.Index(sorted(hist["item"].unique()))
    a = lv.cross_level(idx, items, now, {1: other}, len(idx) - 1)
    b = lv.cross_level(idx, items, now, {1: pd.concat([other, late[late["ts"] > now]])}, len(idx) - 1)
    assert np.allclose(a, b, equal_nan=True)
    assert np.nanmax(b) < np.log(1e6)
