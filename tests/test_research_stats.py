"""wowgold.research_stats: day-level ranges, days needed and the anytime-valid reading (research/AGENDA.md, rule 7).
Synthetic numbers only, fixed seeds."""
import math

import numpy as np
import pytest

from wowgold.research_stats import (day_cluster_ci, days_needed, mde, mean_stat, sequential_verdict, slope_stat,
                                    t_cdf, t_ppf)


@pytest.mark.parametrize("df,q95", [(1, 6.3138), (2, 2.9200), (3, 2.3534), (4, 2.1318), (9, 1.8331), (30, 1.6973)])
def test_t_quantiles_match_the_tables(df, q95):
    assert t_ppf(0.95, df) == pytest.approx(q95, abs=1e-4)
    assert t_ppf(0.05, df) == pytest.approx(-q95, abs=1e-4)
    assert t_cdf(q95, df) == pytest.approx(0.95, abs=1e-5)
    assert t_cdf(0.0, df) == 0.5


def test_t_tends_to_the_normal():
    assert t_ppf(0.975, 1000) == pytest.approx(1.95996, abs=2e-3)


def _panel(seed, days, day_sd, items=150):
    rng = np.random.default_rng(seed)
    item = np.repeat(np.arange(items), days)
    day = np.tile(np.arange(days), items)
    x = rng.normal(0, 1, items * days)
    y = (-0.3 + rng.normal(0, day_sd, days)[day]) * x + rng.normal(0, 0.5, items * days)
    return item, day, x, y


def test_item_ranges_miss_a_day_effect_that_day_ranges_catch():
    """The slope moves from day to day (sd 0.08 around -0.3). Resampling items alone covers the true -0.3 about
    half the time on five days; counting the days brings it back to about 90%."""
    hits = {"item_range": 0, "two_way_range": 0, "t_range": 0}
    n = 40
    for s in range(n):
        item, day, x, y = _panel(s, 5, 0.08)
        r = day_cluster_ci(item, day, slope_stat(x, y), reps=300, seed=s)
        for k in hits:
            lo, hi = r[k]
            hits[k] += lo <= -0.3 <= hi
    assert hits["item_range"] / n < 0.7
    assert hits["two_way_range"] / n >= 0.8
    assert hits["t_range"] / n >= 0.8


def test_without_a_day_effect_the_ranges_agree():
    item, day, x, y = _panel(3, 4, 0.0, items=400)
    r = day_cluster_ci(item, day, slope_stat(x, y), reps=400)
    assert r["estimate"] == pytest.approx(-0.3, abs=0.05)
    assert r["days"] == 4 and r["items"] == 400 and len(r["per_day"]) == 4
    w = {k: r[k][1] - r[k][0] for k in ("item_range", "two_way_range")}
    assert w["two_way_range"] < 2.5 * w["item_range"]


def test_one_day_has_no_t_range_and_the_mean_stat_works():
    r = day_cluster_ci(np.arange(50), np.zeros(50), mean_stat(np.arange(50.0)), reps=100)
    assert r["estimate"] == pytest.approx(24.5)
    assert r["t_range"] is None and r["days"] == 1
    assert r["two_way_range"] == pytest.approx(r["item_range"], abs=3)


def test_days_needed_on_the_logs_kind_of_numbers():
    r = days_needed([28.0, 33.0], width=10)
    assert r["mean"] == pytest.approx(30.5) and r["sd"] == pytest.approx(5 / math.sqrt(2))
    lo, hi = r["range_now"]
    assert lo == pytest.approx(30.5 - 6.3138 * 2.5, abs=1e-3) and hi > 40
    assert r["to_exclude_zero"] == 2 and r["to_width"] == 4
    # a reading that swings from day to day needs more days
    b1 = days_needed([5.0, 1.0], width=4)
    assert b1["to_exclude_zero"] == 5 and b1["for_power"] > b1["to_exclude_zero"]
    assert days_needed([1.0]) is None
    assert days_needed([2.0, 2.0])["to_exclude_zero"] is None       # no spread: nothing to say


def test_the_smallest_effect_shrinks_with_days():
    seq = [mde(1.0, n) for n in (2, 3, 5, 10, 30)]
    assert all(a > b for a, b in zip(seq, seq[1:]))
    assert mde(1.0, 1) == math.inf
    assert mde(1.0, 30) == pytest.approx((1.6991 + 0.8538) / math.sqrt(30), abs=1e-3)


def test_sequential_verdict_holds_its_error_rate_under_the_null():
    """No effect: the share of 30-day runs whose wealth ever reaches 1/alpha stays under alpha, read every day."""
    edges = sum(sequential_verdict(np.random.default_rng(s).normal(0, 0.2, 30), scale=1.0)["verdict"] == "edge"
                for s in range(60))
    assert edges / 60 <= 0.1


def test_sequential_verdict_finds_a_steady_effect_and_waits_two_days():
    days = np.random.default_rng(5).normal(0.3, 0.1, 40)
    r = sequential_verdict(days, scale=1.0)
    assert r["path"][0] == r["path"][1] == 1.0
    assert r["verdict"] == "edge" and r["e_max"] >= 10
    # a falling effect, stated with sign -1
    assert sequential_verdict(-days, scale=1.0, sign=-1)["verdict"] == "edge"
    # the wrong sign never gets an edge
    assert sequential_verdict(-days, scale=1.0)["verdict"] == "not yet"


def test_a_day_outside_the_stated_scale_voids_the_verdict():
    r = sequential_verdict([0.3] * 30 + [5.0], scale=1.0)
    assert r["clipped"] == 1 and r["verdict"].startswith("void")
    with pytest.raises(ValueError):
        sequential_verdict([0.1], scale=0)
