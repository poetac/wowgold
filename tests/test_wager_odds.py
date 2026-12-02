"""research/forecast/wager_odds.py: the grading rules on a tiny hand-made hourly series."""

import importlib.util
from pathlib import Path

import numpy as np

_P = Path(__file__).resolve().parents[1] / "research" / "forecast" / "wager_odds.py"
_spec = importlib.util.spec_from_file_location("wager_odds", _P)
wo = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(wo)


def _grid(n):
    t0 = np.datetime64("2026-11-29T07:26")
    return np.array([t0 + np.timedelta64(h, "h") for h in range(n)])


def test_touched_needs_two_hours_and_a_sale():
    times = _grid(26)
    mins = np.full(26, 100.0)
    sold = np.zeros(26)
    mins[5] = 130.0                      # one hour at the target: a point touch, not "touched"
    g = wo.grade(mins, sold, times, 0, times[24], 102.0, 125.0, 1)
    assert g["fill"] == 1 and g["hit_point"] == 1 and g["hit"] == 0
    mins[6], sold[6] = 130.0, 3          # start and end of an hour with sales at or above the target
    g = wo.grade(mins, sold, times, 0, times[24], 102.0, 125.0, 1)
    assert g["hit"] == 1 and g["profit"] == 1
    assert np.isnan(g["hit_sure"])       # no certain-sales column given


def test_limit_fill_and_daily_look():
    times = _grid(50)
    mins = np.full(50, 100.0)
    mins[10] = 85.0                      # the limit fills at hour 10 only
    g = wo.grade(mins, np.ones(50), times, 0, times[48], 90.0, 200.0, 2)
    assert g["fill"] == 1 and g["hit"] == 0 and g["fill_d"] == 0   # the daily looks never see 85
    mins[24] = 205.0                     # the daily look at +1d sees the target, after a daily fill at the origin
    g = wo.grade(mins, np.ones(50), times, 0, times[48], 101.0, 200.0, 2)
    assert g["fill_d"] == 1 and g["hit_d"] == 1 and g["double"] == 1


def test_unseen_window_is_not_graded_and_reflection_bounds():
    times = _grid(26)
    mins = np.full(26, np.nan)
    mins[0] = 100.0
    assert wo.grade(mins, np.zeros(26), times, 0, times[24], 102.0, 120.0, 1) is None
    assert wo.reflect(0.0, 0.05, 24) == 1.0
    assert 0 < wo.reflect(0.2, 0.05, 24) < wo.reflect(0.1, 0.05, 24) < 1
