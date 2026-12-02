"""research/studies/post_timing.py: the undercut hazard and the made-up post, on books small enough to work by hand."""
import importlib.util
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

nan = np.nan


@pytest.fixture(scope="module")
def pt():
    path = Path(__file__).resolve().parents[1] / "research" / "studies" / "post_timing.py"
    spec = importlib.util.spec_from_file_location("post_timing", path)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def test_hazard_finds_the_first_listing_under_the_low(pt):
    mins = np.array([
        [100, 100, 99, 90, 100, 100],      # t=0: first under at k=2 (99), depth 1%; t=2: at k=1 (90)
        [100, 101, 102, 103, 104, 105],    # never undercut: the low only rises
        [100, nan, 100, 95, nan, 80],      # nothing listed is nobody under it; t=0 first at k=3 (95)
    ], dtype=float)
    hz = pt.undercut_hazard(mins, (1, 2, 3))
    k, d = hz["first_k"], hz["depth"]
    assert k[0, 0] == 2 and d[0, 0] == pytest.approx(0.01)
    assert k[0, 1] == 1                     # 100 -> 99 next hour
    assert k[0, 2] == 1 and d[0, 2] == pytest.approx(1 - 90 / 99)
    assert np.isnan(k[1]).all()
    assert k[2, 0] == 3 and d[2, 0] == pytest.approx(0.05)
    assert np.isnan(k[2, 1])                # not listed at t: not counted
    assert k[2, 2] == 1                     # 100 -> 95
    # censoring: horizon h counts only t with h hours after it inside the window (T=6)
    # h=1: t=0..4, listed: row0 5, row1 5, row2 t=0,2,3 -> 13; undercut within 1: row0 t=1,2; row2 t=2 -> 3
    assert hz[1] == (3, 13)
    # h=3: t=0..2: row0 3 (all hit: t0 k2, t1 k1, t2 k1), row1 3 (none), row2 t=0,2 (t0 k3, t2 k1) -> 5 of 8
    assert hz[3] == (5, 8)


def test_hazard_nearest_undercut_wins_over_a_deeper_later_one(pt):
    mins = np.array([[100, 100, 98, 50]], dtype=float)
    hz = pt.undercut_hazard(mins, (3,))
    assert hz["first_k"][0, 0] == 2 and hz["depth"][0, 0] == pytest.approx(0.02)


def test_post_takes_sales_while_first_and_waits_once_passed(pt):
    # one good, post of 10 at 100 after snapshot 0
    mins = np.array([[100, 100, 95, 95, 101, 100]], dtype=float)
    sales = np.array([[0, 3, 4, 5, 6, 7]], dtype=float)
    newq = np.zeros_like(sales)
    q = np.array([10.0])
    # hour 1: first, takes 3. hour 2: passed (95 < 100), takes half of 4 = 2. hour 3: still behind, 0.
    # hour 4: the snapshot shows 101 (> 100): the cheaper units are gone, first again from hour 5: takes the 5 left
    assert pt.simulate_posts(mins, sales, newq, 0, 24, q)[0] == pytest.approx(10.0)
    assert pt.simulate_posts(mins, sales, newq, 0, 3, q)[0] == pytest.approx(5.0)
    # cautious: nothing of the hour it is passed in, so 3 by hour 4 (the snapshot showing the cheaper units gone
    # makes it first for the next hour); hour 5 takes the 7 left
    assert pt.simulate_posts(mins, sales, newq, 0, 4, q, cautious=True)[0] == pytest.approx(3.0)
    assert pt.simulate_posts(mins, sales, newq, 0, 5, q, cautious=True)[0] == pytest.approx(10.0)


def test_cautious_post_is_passed_by_a_probable_match(pt):
    mins = np.array([[100, 100, 100]], dtype=float)
    sales = np.array([[0, 4, 4]], dtype=float)
    newq = np.array([[0, 0, 5]], dtype=float)     # new units at hour 2 while the low stays 100
    q = np.array([20.0])
    assert pt.simulate_posts(mins, sales, newq, 0, 2, q)[0] == pytest.approx(8.0)
    assert pt.simulate_posts(mins, sales, newq, 0, 2, q, cautious=True)[0] == pytest.approx(4.0)


def test_post_on_a_good_not_listed_is_nan(pt):
    mins = np.array([[nan, 100, 100]], dtype=float)
    out = pt.simulate_posts(mins, np.ones((1, 3)), np.zeros((1, 3)), 0, 2, np.array([5.0]))
    assert np.isnan(out[0])


def test_raw_match_share_counts_under_and_at(pt, tmp_path):
    a = pd.DataFrame({"id": [1, 2, 3], "item": [10, 10, 20], "qty": [5, 5, 5], "unit": [100, 120, 50],
                      "tl": "LONG", "kind": "c", "ts": "2026-11-29T10:26Z"})
    b = pd.DataFrame({"id": [1, 2, 3, 4, 5], "item": [10, 10, 20, 10, 20], "qty": 5, "unit": [100, 120, 50, 100, 60],
                      "tl": "LONG", "kind": "c", "ts": "2026-11-29T11:26Z"})
    a.to_csv(tmp_path / "raw114_2026-11-29.csv.gz", index=False)
    b.to_csv(tmp_path / "rawb114_2026-11-29.csv.gz", index=False)
    # a pair without times (before Nov 29) is skipped
    a.drop(columns="ts").to_csv(tmp_path / "raw114_2026-11-28.csv.gz", index=False)
    b.drop(columns="ts").to_csv(tmp_path / "rawb114_2026-11-28.csv.gz", index=False)
    r = pt.raw_match_share(tmp_path, {10, 20})
    assert r == {"pairs": 1, "goods": 2, "under": 0, "at_or_under": 1}
