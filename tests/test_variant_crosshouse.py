"""The cross-house variant (research/forecast/variants/crosshouse.py): output shape and causality."""
import importlib.util
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]


def _load():
    p = ROOT / "research" / "forecast" / "variants" / "crosshouse.py"
    spec = importlib.util.spec_from_file_location("crosshouse_t", p)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def _archives(d: Path, bump_after=None, seed=0):
    rng = np.random.default_rng(seed)
    ts = pd.date_range("2026-11-28T10:26Z", periods=60, freq="h")
    for h, lvl in ((111, 1.0), (113, 1.1), (116, 0.8)):
        rows = []
        for i, t in enumerate(ts):
            for item in range(1, 31):
                p = 1000 * item * lvl * float(np.exp(rng.normal(0, 0.1)))
                if bump_after is not None and t > bump_after:
                    p *= 3.0
                rows.append({"ts": t.strftime("%Y-%m-%dT%H:%MZ"), "item": item, "n": 5 + item % 7, "mkt": round(p)})
        pd.DataFrame(rows).to_csv(d / f"h{h}_2026-11-28.csv.gz", index=False)


class Env:
    def __init__(self, house):
        self.house = house
        self.cache = {}


def _run(m, d, now):
    m._STORE.clear(); m._FITS.clear()
    S = m.load_all(d)
    m._STORE[str(m._archives())] = S          # the forecaster reads the default path
    hist = []
    for t, row in S["lp"][111].iterrows():
        if t <= now.floor("h"):
            hist.append(pd.DataFrame({"ts": t + pd.Timedelta(minutes=26), "item": row.index, "mkt": np.exp(row.to_numpy())}))
    hist = pd.concat(hist, ignore_index=True)
    return m.ch_gap(hist, None, now, (0.25, 0.5), Env(111))


def test_shape_and_causal(tmp_path):
    m = _load()
    a, b = tmp_path / "a", tmp_path / "b"
    a.mkdir(); b.mkdir()
    now = pd.Timestamp("2026-11-29T22:26Z")
    _archives(a)
    _archives(b, bump_after=now)          # the future changes; the forecast at `now` must not
    fa, fb = _run(m, a, now), _run(m, b, now)
    assert set(fa.columns) >= {"item", "h", "median", "p10", "p90"}
    assert len(fa) == 60 and (fa["median"] > 0).all()
    assert (fa["p10"] <= fa["median"]).all() and (fa["median"] <= fa["p90"]).all()
    pd.testing.assert_frame_equal(fa.reset_index(drop=True), fb.reset_index(drop=True))
