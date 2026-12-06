"""Calibration: the harness grades the way the paper trades do, uses only past data, and the maps behave."""

from __future__ import annotations

from datetime import datetime, timezone

import numpy as np
import pandas as pd

from wowgold import calibrate as C


def test_isotonic_maps_are_monotone_and_shrink_toward_the_identity():
    rng = np.random.default_rng(0)
    p = rng.random(4000)
    y = (rng.random(4000) < 0.5 * p).astype(float)          # the model says twice what happens
    pts = C.fit_map(p, y, min_bin=50, prior_n=150)
    xs, ys = [a for a, _ in pts], [b for _, b in pts]
    assert xs == sorted(xs) and ys == sorted(ys)
    mid = C.apply_map(0.6, pts)
    assert 0.27 < mid < 0.45                                 # pulled most of the way to the truth (0.30)
    few = C.fit_map(p[:120], y[:120], min_bin=50, prior_n=150)
    assert abs(C.apply_map(0.6, few) - 0.6) < abs(mid - 0.6)  # little data: stays near the identity
    assert C.fit_map(p[:40], y[:40]) == []                    # too little to fit at all
    assert C.apply_map(0.42, []) == 0.42


def test_calibrated_unit_keeps_the_expected_gold_consistent():
    card = {"class": "thin", "target": 200, "entry": 100, "model": {}}
    params = {**C.DEFAULTS, "maps": {"thin": {"p_hit": [[0.0, 0.0], [0.5, 0.25], [1.0, 0.8]],
                                              "p_fill": [[0.0, 0.0], [1.0, 0.9]]}}}
    hp = 200 * 0.95 - 100
    miss = -20.0
    u = {"p_hit": 0.5, "p_fill": 1.0, "p_profit": 0.55, "p_double": 0.3, "p_half": 0.1, "p_hit_given_fill": 0.5,
         "mean": 0.5 * hp + 0.5 * miss}
    out = C.calibrated_unit(u, card, params)
    assert abs(out["p_hit"] - 0.25) < 1e-9 and abs(out["p_fill"] - 0.9) < 1e-9 and out["p_hit"] <= out["p_fill"]
    assert abs(out["mean"] - (0.25 * hp + (0.9 - 0.25) * miss)) < 1e-6
    assert card["model"]["raw"]["p_hit"] == 0.5 and out["p_half"] == 0.1      # raw kept; halves left raw
    assert C.calibrated_unit(u, {"class": "liquid", "target": 200, "entry": 100}, {**C.DEFAULTS, "maps": {}}) is u


def test_load_reads_the_model_file_and_falls_back_to_defaults(tmp_path):
    p = tmp_path / "model.yaml"
    assert C.load(p, refresh=True)["phi"] == C.DEFAULTS["phi"]
    C.write_model(p, {**C.DEFAULTS, "phi": 0.35, "maps": {"all": {"p_hit": [[0.0, 0.0], [0.5, 0.3], [1.0, 1.0]]}}},
                  {"data": "test", "fit": "test", "split": "test", "oos": "test"})
    got = C.load(p, refresh=True)
    assert got["phi"] == 0.35 and got["df"] == C.DEFAULTS["df"]
    assert got["maps"]["all"]["p_hit"][1] == [0.5, 0.3]


def test_item_classes():
    assert C.item_class({"class_id": 4}, {}) == "gear"
    assert C.item_class({"class_id": 7}, {"cap": 30000}) == "scarce"
    assert C.item_class({"class_id": 0}, {"qty_med": 900}) == "consumable"
    assert C.item_class({"class_id": 7}, {"qty_med": 900}) == "liquid"
    assert C.item_class({"class_id": 7}, {"qty_med": 20}) == "thin"


def test_a_refit_is_proposed_only_when_live_grading_drifts():
    now = datetime(2027, 1, 10, tzinfo=timezone.utc)
    assert C.find_refit({"graded": 30, "weeks": 6, "z": -3.0}, now) is None          # too few votes
    assert C.find_refit({"graded": 80, "weeks": 6, "z": -1.5}, now) is None          # within noise
    f = C.find_refit({"graded": 80, "weeks": 6, "z": -2.6, "said": 0.4, "happened": 0.28}, now)
    assert f and f["type"] == "model_refit" and "too optimistic" in f["title"]
    # an odds check that carries its day-by-day reading must show the drift there too: one day's wagers share that
    # day's market, so z alone overstates (wagers.odds_check, research/AGENDA.md rule 7)
    days = {"graded": 80, "weeks": 6, "z": -2.6, "said": 0.4, "happened": 0.28, "clock": "hourly", "days": 9, "day_gap_mean": -0.12}
    assert C.find_refit({**days, "day_gap_range": [-0.25, 0.01]}, now) is None      # the days do not settle it
    assert C.find_refit({**days, "day_gap_range": None}, now) is None               # too few days for a range
    assert C.find_refit({**days, "day_gap_range": [0.02, 0.2]}, now) is None        # the days say the opposite
    f = C.find_refit({**days, "day_gap_range": [-0.2, -0.04]}, now)
    assert f and "too optimistic" in f["title"] and f["evidence"]["day_gap_range"] == [-0.2, -0.04]
    assert "Day by day the gap averaged -12 points over 9 days of wagers (90% range -20 to -4)." in f["summary"]
    assert f["evidence"]["clock"] == "hourly" and f["evidence"]["z"] == -2.6


def _history(prices: dict[int, list[float]], qty: float = 500.0) -> C.History:
    days = [f"2026-11-{d:02d}" for d in range(10, 10 + len(next(iter(prices.values()))))]
    low = pd.DataFrame(prices, index=days).T.astype(float)
    return C.History(days, low, low.copy(), low * 0 + qty, low.copy(), low.isna() & False,
                     {i: {"name": f"Item {i}", "class_id": 7} for i in prices}, [True] * len(days))


def test_realize_grades_like_the_paper_trades():
    h = _history({1: [100, 100, 95, 120, 130, 90], 2: [100, 110, 120, 130, 140, 150]})
    # a limit under the market fills when the lowest comes down to it, then hits when a later day stands above
    c = C.Case(1, 1, 96.0, 125.0, 4, "below", "liquid")
    assert C.realize(h, c) == {"fill": 1.0, "hit": 1.0, "profit": 1.0, "double": 0.0}
    # never comes down to 80: nothing happens
    assert C.realize(h, C.Case(2, 0, 80.0, 120.0, 5, "below", "liquid"))["fill"] == 0.0
    # bought at today's lowest, the target never reached: sold at 97% of the last lowest after the cut
    r = C.realize(h, C.Case(1, 0, 102.0, 200.0, 5, "at", "liquid"))
    assert r["fill"] == 1.0 and r["hit"] == 0.0 and r["profit"] == 0.0


def test_the_view_uses_only_the_past():
    base = {1: [100, 102, 98, 101, 99, 103, 100, 97, 105, 100]}
    h1 = _history(base)
    later = {1: base[1][:6] + [400, 10, 900, 1]}               # the future changes wildly
    h2 = _history(later)
    v1, v2 = C.causal_view(h1, 5, None), C.causal_view(h2, 5, None)
    pd.testing.assert_frame_equal(v1, v2)


def test_platt_fits_are_damped_and_recover_a_known_distortion():
    rng = np.random.default_rng(3)
    p = rng.random(5000) * 0.9 + 0.05
    truth = 1 / (1 + np.exp(-(0.3 + 0.5 * np.log(p / (1 - p)))))     # the model is too extreme (true slope 0.5)
    y = (rng.random(5000) < truth).astype(float)
    a, b = C.platt_fit(p, y)
    assert abs(b - 0.5) < 0.12 and abs(a - 0.3) < 0.15
    rare = np.full(400, 1e-4)
    ya = np.zeros(400)
    ya[:3] = 1                                                       # a handful of events at ~0 predicted chance
    a2, b2 = C.platt_fit(rare, ya)
    assert -6 <= a2 <= 6 and 0.05 <= b2 <= 4                         # no blow-up
    pts = C.platt_knots(a, b)
    assert pts[0] == [0.0, 0.0] and pts[-1] == [1.0, 1.0] and all(pts[i][1] <= pts[i + 1][1] for i in range(len(pts) - 1))


def test_untested_flag_past_the_graded_horizon():
    from wowgold import discord_bot, site
    params = {"graded_horizon_days": 5}
    far = C.mark_untested({"id": "wild-cap:1:x", "item": 1, "horizon": 60, "p_hit": 0.7, "entry": 100, "target": 200}, params)
    near = C.mark_untested({"id": "swing:2:x", "item": 2, "horizon": 5, "p_hit": 0.3, "entry": 100, "target": 120}, params)
    assert far["untested"] is True and far["graded_horizon"] == 5 and "untested" not in near
    assert "Odds untested past 5 days" in discord_bot.wager_line(far) and "untested" not in discord_bot.wager_line(near)
    w = {x["id"]: x for x in site.addon_wagers([far, near])}
    assert w["wild-cap:1:x"]["ut"] == 5 and "ut" not in w["swing:2:x"]
    assert C.load()["graded_horizon_days"] == 5
    mapped = {**C.DEFAULTS, "graded_horizon_days": 5, "maps": {"all": {"p_double": [[0.0, 0.0], [0.5, 0.8], [1.0, 1.0]]}}}
    u = {"p_hit": 0.4, "p_fill": 1.0, "p_double": 0.5, "mean": 10.0}
    assert C.calibrated_unit(u, {"horizon": 60, "entry": 100, "target": 200}, mapped) is u     # maps only where graded
    assert C.calibrated_unit(u, {"horizon": 5, "entry": 100, "target": 200, "model": {}}, mapped)["p_double"] == 0.8


def test_maps_stop_lifting_past_what_they_were_fitted_on():
    pts = C.platt_knots(1.39, 0.81)
    capped = C.cap_knots(pts, 0.05)
    lift = C.apply_map(0.05, capped)
    assert abs(lift - C.apply_map(0.05, pts)) < 1e-3                  # unchanged inside the fitted range
    assert C.apply_map(0.26, capped) == lift < C.apply_map(0.26, pts)  # no more lift than at the edge
    assert abs(C.apply_map(0.6, capped) - 0.6) < 1e-9 and C.apply_map(1.0, capped) == 1.0
    xs = [C.apply_map(p, capped) for p in np.linspace(0, 1, 101)]
    assert all(b >= a - 1e-12 for a, b in zip(xs, xs[1:]))           # still monotone


def test_a_drifting_odds_check_becomes_a_refit_finding(tmp_path):
    from datetime import datetime, timezone

    from wowgold.research import _model_refit
    from wowgold.store import Store

    store = Store(tmp_path / "data", tmp_path / "cache")
    now = datetime(2027, 1, 10, tzinfo=timezone.utc)
    assert _model_refit(store, now) is None                                     # nothing graded yet
    store.write_json("state/wagers.json", {"war_chest": {"odds_check": {
        "graded": 80, "weeks": 5, "said": 0.30, "happened": 0.18, "z": -3.1, "brier": 0.2, "brier_base": 0.19}}})
    f = _model_refit(store, now)
    assert f and f["type"] == "model_refit" and "too optimistic" in f["title"] and f["status"] == "pending"


def test_the_fit_resolves_curated_names_so_views_carry_curated_tags():
    from wowgold import calibrate_fit as CF

    h = _history({2771: [100.0] * 8})
    h.meta[2771]["name"] = "Tin Ore"          # curated: "Tin Ore | profession_leveling early_premium"
    tags = C.causal_view(h, 6, CF.load_universe(h.meta)).at[2771, "tags"]
    assert {"early_premium", "curated"} <= set(tags)
