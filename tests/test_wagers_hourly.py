"""The wager cards' hourly clock (settings wagers.sim_clock, docs/MODEL.md "The hourly clock"), and the golden test that
keeps the daily clock (the default) exactly as it was."""

from __future__ import annotations

import json
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

import numpy as np
import pandas as pd

from wowgold import calibrate as C
from wowgold import wagers as W

NOW = datetime(2026, 11, 28, 12, 0, tzinfo=timezone.utc)
GOLDEN = Path(__file__).parent / "data" / "wagers_daily_golden.json"


class S(dict):
    def get(self, k, default=None):
        cur = self
        for part in k.split("."):
            if not isinstance(cur, dict) or part not in cur:
                return default
            cur = cur[part]
        return cur


def _view() -> pd.DataFrame:
    rows = {
        7: {"min": 100.0, "mkt": 105.0, "min_b50": 100.0, "qty": 5_000.0, "d5": 400.0, "sold_day_lo": 300.0,
            "data_quality": "good", "hours": 200.0, "vol_daily": 0.06, "name": "Thing"},
        8: {"min": 260.0, "mkt": 250.0, "min_b50": 255.0, "qty": 120.0, "d5": 30.0, "sold_day_lo": 8.0,
            "data_quality": "good", "hours": 60.0, "vol_daily": float("nan"), "name": "Other"},
        9: {"min": 40.0, "mkt": 44.0, "min_b50": 41.0, "qty": 30.0, "d5": 5.0, "sold_day_lo": 1.0,
            "data_quality": "good", "hours": 30.0, "vol_daily": 0.2, "name": "Thin"},
    }
    return pd.DataFrame.from_dict(rows, orient="index")


def _points() -> pd.DataFrame:
    return pd.DataFrame([
        {"item": 7, "label": "+1d", "h_days": 1.0, "median": 106, "p10": 92, "p90": 121, "effect": 0.0, "eff_sd": 0.0},
        {"item": 7, "label": "+7d", "h_days": 7.0, "median": 130, "p10": 95, "p90": 180, "effect": 0.2, "eff_sd": 0.1},
        {"item": 8, "label": "+1d", "h_days": 1.0, "median": 252, "p10": 230, "p90": 275, "effect": 0.0, "eff_sd": 0.0},
        {"item": 8, "label": "+3d", "h_days": 3.0, "median": 255, "p10": 220, "p90": 300, "effect": 0.0, "eff_sd": 0.0},
    ])


def _bets() -> list[dict]:
    by = lambda d: (NOW + timedelta(days=d)).isoformat()  # noqa: E731
    return [
        {"id": "swing:7:2026-11-28", "kind": "swing", "item": 7, "entry_max": 102, "qty": 50, "target": 125,
         "target_date": by(7), "events": ["winter-veil"]},
        {"id": "swing:8:2026-11-28", "kind": "swing", "item": 8, "entry_max": 230, "qty": 5, "target": 290,
         "target_date": by(3), "stop": 200},
        {"id": "wild:9:2026-11-28", "kind": "wild-trend", "item": 9, "entry_max": 36, "qty": 10, "target": 80,
         "target_date": by(20)},
        {"id": "scout:egg", "kind": "scout", "item": 7, "entry_max": 90, "qty": 30, "target": 150, "target_date": by(24),
         "thesis": {"expected": 160, "peak": by(18), "confidence": 0.5}},
    ]


def _cards(settings: S) -> list[dict]:
    cards = W.build(_bets(), _view(), _points(), {}, settings, NOW, {}, {}, {},
                    fc_summary=pd.DataFrame({"level": [104.0, 250.0], "prior_conf": [0.5, None]}, index=[7, 8]))
    keep = []
    for c in cards:
        keep.append({k: v for k, v in c.items() if not k.startswith("_") and k not in ("headline",)})
    return keep


def _dump(cards: list[dict]) -> str:
    return json.dumps(cards, sort_keys=True, default=repr)


def test_the_daily_clock_is_byte_identical_to_before_the_switch():
    """Golden output of wagers.build made with the code before `wagers.sim_clock` existed (Dec 2, 2026)."""
    want = GOLDEN.read_text(encoding="utf-8").strip()
    assert _dump(_cards(S())) == want
    assert _dump(_cards(S({"wagers": {"sim_clock": "daily"}}))) == want
    assert _dump(_cards(S({"wagers": {"sim_clock": "nonsense"}}))) == want        # unknown: the default


SPIKES = {"q_levels": [0.0, 0.5, 0.9, 0.99, 1.0], "sale_bands": [0.0953, 0.4055],
          "buckets": {"thin": {"sales_per_day": [0, 3], "noise_rho_hour": 0.85,
                               "spike": {"p_hour": 0.005, "size_q": [0.41, 0.8, 2.0, 5.0, 14.0], "half_life_h": 9.0},
                               "dip": {"p_hour": 0.006, "size_q": [0.41, 0.7, 1.4, 2.9, 6.0], "half_life_h": 25.0},
                               "p_sale_hour": {"low": 0.05, "mid": 0.05, "high": 0.05}},
                      "liquid": {"sales_per_day": [30, None], "noise_rho_hour": 0.74,
                                 "spike": {"p_hour": 0.018, "size_q": [0.41, 0.86, 2.3, 4.7, 9.9], "half_life_h": 3.7},
                                 "dip": {"p_hour": 0.009, "size_q": [0.41, 0.67, 1.2, 2.3, 7.2], "half_life_h": 1.9},
                                 "p_sale_hour": {"low": 0.47, "mid": 0.53, "high": 0.38}}}}


def test_spike_bucket_follows_sales_a_day():
    assert W.spike_bucket(SPIKES, {"sold_day_lo": 300.0})["spike"]["half_life_h"] == 3.7
    assert W.spike_bucket(SPIKES, {"sold_day_lo": 1.0})["spike"]["half_life_h"] == 9.0
    assert W.spike_bucket(SPIKES, {"sold_day_lo": float("nan")})["spike"]["half_life_h"] == 9.0
    assert W.spike_bucket(SPIKES, {})["q_levels"] == SPIKES["q_levels"]
    assert W.spike_bucket(None, {"sold_day_lo": 3.0}) is None


def test_the_ar_filter_matches_its_loop():
    rng = np.random.default_rng(0)
    e = rng.normal(size=(100, 5))                     # time-major: hours x paths
    for rho in (0.0, 0.3, 0.74, 0.97):
        want = np.zeros_like(e)
        s = np.zeros(5)
        for j in range(100):
            s = rho * s + e[j]
            want[j] = s
        assert np.allclose(W._ar(e.copy(), rho), want)


def test_the_hourly_clock_keeps_the_daily_spread_at_whole_days_without_spikes():
    """No spikes: at each whole day the hourly price has the daily clock's spread (the same walk and the same passing
    noise: sd^2 = k rw^2 + min(noise x TRANSIENT, cap)^2) and its fat tails (Student t, DF 4)."""
    rw, noise = 0.04, 0.1
    sim = W.hourly_prices(np.random.default_rng(1), np.full(6, 100.0), rw, noise, n=20000,
                          spike={"noise_rho_hour": 0.8})
    lp = np.log(sim["prices"].astype(float) / 100.0)
    passing = min(noise * W.TRANSIENT, W.MAX_DAILY_NOISE)
    for k in (1, 3, 5):
        x = lp[24 * k - 1]
        want = np.sqrt(k * rw ** 2 + passing ** 2)
        assert abs(np.std(x) - want) / want < 0.05
        assert abs(np.median(x)) < 0.01
    tail = np.mean(np.abs(lp[24 * 2 - 1]) > 3 * np.std(lp[24 * 2 - 1]))
    assert 0.004 < tail < 0.03                     # a normal curve leaves 0.27% past 3 sd; t(4) about 1.4%


def test_the_hourly_clock_hits_more_than_the_daily_one_and_spikes_add_doubles():
    path = np.full(4, 100.0)
    d = W.simulate("s", 102.0, 125.0, path, 0.03, 0.06, x0=-0.02)
    calm_spike = {"noise_rho_hour": 0.8, "p_sale_hour": {"low": 1, "mid": 1, "high": 1}}
    near_d = W.simulate("s", 102.0, 110.0, path, 0.03, 0.06, x0=-0.02)
    near_h = W.simulate_hourly("s", 102.0, 110.0, path, 0.03, 0.06, x0=-0.02, spike=calm_spike)
    calm = W.simulate_hourly("s", 102.0, 125.0, path, 0.03, 0.06, x0=-0.02, spike=calm_spike)
    liquid = W.spike_bucket(SPIKES, {"sold_day_lo": 300.0})
    spiky = W.simulate_hourly("s", 102.0, 125.0, path, 0.03, 0.06, x0=-0.02, spike=liquid)
    assert d["p_fill"] == calm["p_fill"] == spiky["p_fill"] == 1.0           # on offer now
    assert near_h["p_hit"] > near_d["p_hit"]                                   # 24 looks a day see more
    assert spiky["p_hit"] > calm["p_hit"] and spiky["p_double"] > d["p_double"] + 0.05
    # a sale is needed in the hour: a market that never sells never "touches"
    dead = dict(liquid, p_sale_hour={"low": 0.0, "mid": 0.0, "high": 0.0})
    assert W.simulate_hourly("s", 102.0, 125.0, path, 0.03, 0.06, spike=dead)["p_hit"] == 0.0
    # deterministic
    assert W.simulate_hourly("s", 102.0, 125.0, path, 0.03, 0.06, spike=liquid) == \
        W.simulate_hourly("s", 102.0, 125.0, path, 0.03, 0.06, spike=liquid)


def test_dips_make_limit_buys_fill_more_often():
    path = np.full(3, 100.0)
    liquid = W.spike_bucket(SPIKES, {"sold_day_lo": 300.0})
    no_dip = dict(liquid, dip=None)
    a = W.simulate_hourly("f", 80.0, 100.0, path, 0.02, 0.04, spike=no_dip)
    b = W.simulate_hourly("f", 80.0, 100.0, path, 0.02, 0.04, spike=liquid)
    assert b["p_fill"] > a["p_fill"] + 0.05


def test_hourly_hit_needs_two_hours_at_the_target_after_the_fill():
    """The live rule: the price stands at or over the target at the start AND the end of an hour after the fill."""
    path = np.full(2, 100.0)
    # an enormous one-hour spike every hour would be two hours; a spike with a tiny half-life fades within the hour
    flash = {"noise_rho_hour": 0.0, "q_levels": [0, 1], "p_sale_hour": {"low": 1, "mid": 1, "high": 1},
             "spike": {"p_hour": 0.02, "size_q": [3.0, 3.0], "half_life_h": 0.25}}
    r = W.simulate_hourly("g", 101.0, 500.0, path, 0.0, 0.0, spike=flash)
    assert r["p_double"] > 0.3            # one day: it is seen at 20x on 1 - 0.98^24 of the paths
    assert r["p_hit"] < 0.03              # but rarely two hours in a row (two spikes back to back)


def test_cards_carry_the_clock_and_skip_the_daily_maps():
    out: dict = {}
    cards = W.build(_bets(), _view(), _points(), {}, S({"wagers": {"sim_clock": "hourly"}}), NOW, {}, {}, {}, out=out)
    assert cards and all(c.get("clock") == "hourly" for c in cards)
    # the run is told which clock made the cards, and every odds row is stamped with it: the odds check grades one
    # clock at a time (wagers.odds_check)
    assert out["clock"] == "hourly" and {r["clock"] for r in W.odds_rows(cards, "2026-11-28")} == {"hourly"}
    W.build(_bets(), _view(), _points(), {}, S({}), NOW, {}, {}, {}, out=out)
    assert out["clock"] == "daily"
    assert W.clock_in_use(S({"wagers": {"sim_clock": "hourly"}}))[0] == "hourly"
    assert W.clock_in_use(S({})) == W.clock_in_use(S({"wagers": {"sim_clock": "weekly"}})) == ("daily", None)
    u = {"p_fill": 0.01, "p_hit": 0.01, "p_profit": 0.01, "p_double": 0.01, "mean": 1.0, "p_hit_given_fill": 1.0}
    card = {"class": "liquid", "horizon": 2, "target": 125, "entry": 100}
    assert C.calibrated_unit(u, dict(card, clock="hourly")) == u
    daily = C.calibrated_unit(u, dict(card))
    if (C.load().get("maps") or {}).get("all", {}).get("p_fill"):
        assert daily["p_fill"] != u["p_fill"]


def test_the_hourly_clock_is_fast_enough():
    """~50 cards of a few days to a few weeks in about a couple of seconds (2,000 paths x 24 hours x H days)."""
    liquid = W.spike_bucket(SPIKES, {"sold_day_lo": 300.0})
    t0 = time.time()
    for i in range(50):
        H = (2, 3, 5, 7, 10, 14, 30)[i % 7]
        W.simulate_hourly(f"t{i}", 98.0, 130.0, np.linspace(100, 110, H + 1), 0.03, 0.08, spike=liquid)
    assert time.time() - t0 < 6.0          # generous for slow CI boxes; about 1-2 s on a laptop


def test_load_spikes_reads_the_shipped_file_or_nothing(tmp_path):
    shipped = W.load_spikes(refresh=True)
    if shipped is not None:
        assert set(shipped["buckets"]) >= {"thin", "liquid"}
        for b in shipped["buckets"].values():
            assert 0 <= b["spike"]["p_hour"] < 0.2 and b["spike"]["half_life_h"] > 0
    assert W.load_spikes(tmp_path / "missing.yaml") is None
    bad = tmp_path / "bad.yaml"
    bad.write_text("buckets: [1, 2\n", encoding="utf-8")
    assert W.load_spikes(bad) is None


def test_fitted_hourly_noise_replaces_the_inherited_one():
    """wagers.hourly_noise: fitted takes the wobble's spread from the spike model, not the forecast band."""
    path = np.full(3, 100.0)
    base = {"noise_rho_hour": 0.7, "noise_sd_hour": 0.01, "p_sale_hour": {"low": 1, "mid": 1, "high": 1}}
    wide = W.simulate_hourly("n", 102.0, 115.0, path, 0.0, 0.3, spike=base)                       # inherited: 0.225
    tight = W.simulate_hourly("n", 102.0, 115.0, path, 0.0, 0.3, spike=dict(base, noise_mode="fitted"))
    assert tight["p_hit"] < 0.05 < wide["p_hit"]
    cards = W.build(_bets(), _view(), _points(), {}, S({"wagers": {"sim_clock": "hourly", "hourly_noise": "fitted"}}),
                    NOW, {}, {}, {})
    assert cards and all(c.get("clock") == "hourly" for c in cards)
    from wowgold import configcheck as cc
    assert cc.settings_errors({"wagers": {"hourly_noise": "fitted"}}) == []
    assert cc.settings_errors({"wagers": {"hourly_noise": "guessed"}})


def test_config_check_reads_the_clock_and_the_spike_model():
    from wowgold import configcheck as cc

    assert cc.settings_errors({"wagers": {"sim_clock": "hourly"}}) == []
    assert cc.settings_errors({"wagers": {"sim_clock": "weekly"}})
    assert cc.spike_errors(SPIKES) == []
    bad = {"q_levels": [0, 1], "buckets": {"a": {"spike": {"p_hour": 2, "half_life_h": 1},
                                                 "dip": {"p_hour": 0.1, "half_life_h": 0, "size_q": [2, 1]}}}}
    assert len(cc.spike_errors(bad)) == 3
    assert cc.spike_errors({"buckets": {}})


def test_a_bad_spike_file_means_no_spike_model_and_the_daily_clock(tmp_path, monkeypatch):
    """load_spikes validates the file (configcheck.spike_errors): q_levels increasing in [0, 1], sizes positive and as
    long as the levels. A bad file gives None, and an hourly build falls back to the daily clock (no crash)."""
    import yaml

    good = tmp_path / "good.yaml"
    good.write_text(yaml.safe_dump(SPIKES), encoding="utf-8")
    assert W.load_spikes(good, refresh=True) is not None
    bads = [
        {k: v for k, v in SPIKES.items() if k != "q_levels"},                       # size_q but no q_levels
        dict(SPIKES, q_levels=[0.0, 0.5, 0.4, 0.99, 1.0]),                         # not increasing
        dict(SPIKES, q_levels=[0.0, 0.5, 0.9, 0.99, 1.5]),                         # out of [0, 1]
        {**SPIKES, "buckets": {**SPIKES["buckets"], "thin": {**SPIKES["buckets"]["thin"],
                                                               "spike": {"p_hour": 0.005, "half_life_h": 9.0,
                                                                         "size_q": [-0.1, 0.8, 2.0, 5.0, 14.0]}}}},
    ]
    from wowgold import configcheck as cc
    for i, raw in enumerate(bads):
        p = tmp_path / f"bad{i}.yaml"
        p.write_text(yaml.safe_dump(raw), encoding="utf-8")
        assert cc.spike_errors(raw), i
        assert W.load_spikes(p, refresh=True) is None, i
    monkeypatch.setenv("WOWGOLD_SPIKES", str(tmp_path / "bad0.yaml"))
    hourly = _cards(S({"wagers": {"sim_clock": "hourly"}}))
    assert hourly and not any(c.get("clock") == "hourly" for c in hourly)
    # and the run knows it: its cards are logged and graded as the daily clock's
    assert W.clock_in_use(S({"wagers": {"sim_clock": "hourly"}})) == ("daily", None)
    assert {r["clock"] for r in W.odds_rows(hourly, "2026-11-28")} == {"daily"}
    assert _dump(hourly) == GOLDEN.read_text(encoding="utf-8").strip()                              # the daily clock, as it was
