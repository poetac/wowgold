"""research/studies/winter_veil_test.py: the frozen scoring rule of the Winter Veil pre-registration, on synthetic
daily rows (log WIS against no_change, 80% coverage, the sign, the verdict and the headline)."""
import importlib.util
import math
from pathlib import Path

import numpy as np
import pandas as pd
import pytest


@pytest.fixture(scope="module")
def wv():
    path = Path(__file__).resolve().parents[1] / "research" / "studies" / "winter_veil_test.py"
    spec = importlib.util.spec_from_file_location("winter_veil_test", path)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


HOUSES = [1, 2, 3, 4, 5]
BASE = ["2026-12-10", "2026-12-11", "2026-12-12", "2026-12-13"]
ALT = ["2026-12-03", "2026-12-04", "2026-12-05", "2026-12-06"]
WINDOWS = {"R1": ["2026-12-16", "2026-12-17", "2026-12-18", "2026-12-19"],
           "R2": ["2026-12-22", "2026-12-23", "2026-12-24", "2026-12-25", "2026-12-26"]}
VEIL = {1: "Small Egg", 2: "Ice Cold Milk"}
CTRL = list(range(10, 16))
RAID = list(range(20, 26))


def fc(med, half):
    return {"priors_med": med, "priors_lo": med - half, "priors_hi": med + half,
            "no_veil_med": 0.0, "no_veil_lo": -half, "no_veil_hi": half,
            "no_change_med": 0.0, "no_change_lo": -half, "no_change_hi": half,
            "alt_priors_med": med, "alt_priors_lo": med - half, "alt_priors_hi": med + half,
            "alt_no_veil_med": 0.0, "alt_no_veil_lo": -half, "alt_no_veil_hi": half,
            "alt_no_change_med": 0.0, "alt_no_change_lo": -half, "alt_no_change_hi": half}


def make(tmp: Path, veil_move: float, ctrl_move: float = 0.05, raid_move: float = -0.1, pred: float = 0.25,
         half: float = 0.3, skip_house_day=None):
    """Daily rows for five houses: the veil goods move by veil_move (against the control) in R1 and R2 on top of
    the control's own ctrl_move; a little house noise. And the frozen dict the freeze would write."""
    rng = np.random.default_rng(7)
    rows = []
    for h in HOUSES:
        noise = rng.normal(0, 0.03)
        for day in ALT + BASE + [d for w in WINDOWS.values() for d in w]:
            inwin = any(day in w for w in WINDOWS.values())
            c = ctrl_move if inwin else 0.0
            obs = 3 if skip_house_day == (h, day) else 24
            for i in CTRL:
                rows.append((h, day, i, obs, 1000 * math.exp(c), 50))
            for i in VEIL:
                rows.append((h, day, i, obs, 100 * math.exp(c + ((veil_move + noise) if inwin else 0.0)), 80))
            for i in RAID:
                rows.append((h, day, i, obs, 500 * math.exp(c + (raid_move if inwin else 0.0)), 40))
    d = pd.DataFrame(rows, columns=["house", "day", "item", "obs", "min_med", "qty_avg"])
    for h in HOUSES:
        for month, g in d[d["house"] == h].groupby(d["day"].str[:7]):
            p = tmp / "daily" / str(h)
            p.mkdir(parents=True, exist_ok=True)
            g.drop(columns="house").to_csv(p / f"{month}.csv", index=False)
    by_house = {}
    for h in HOUSES:
        by_house[h] = {
            "control": {"members": CTRL, "base": {i: 1000.0 for i in CTRL},
                        "windows": {w: {"priors_med": 0.0, "priors_lo": -0.1, "priors_hi": 0.1, "no_veil_med": 0.0,
                                        "no_veil_lo": -0.1, "no_veil_hi": 0.1, "no_change_med": 0.0,
                                        "no_change_lo": -0.1, "no_change_hi": 0.1} for w in WINDOWS}},
            "goods": {i: {"name": n, "group": "winter_veil", "base": 100.0, "alt_base": 100.0,
                          "windows": {w: fc(pred, half) for w in WINDOWS}} for i, n in VEIL.items()}}
    baskets = {"raid_consumable": {h: {"members": {i: 500.0 for i in RAID},
                                       "windows": {w: {k: v for k, v in fc(-0.08, 0.2).items()
                                                       if not k.startswith("alt_")} for w in WINDOWS}}
                                   for h in HOUSES}}
    return {"houses": HOUSES, "base_days": BASE, "alt_base_days": ALT, "windows": WINDOWS,
            "rules": {"min_base_days": 2, "min_window_days": 2}, "by_house": by_house, "baskets": baskets,
            "rho": {"winter_veil": 0.2, "raid_consumable": 0.2, "control": 0.0}}


def test_score_rows_wis_and_coverage(wv):
    df = wv.score_rows([{"house": 1, "group": "g", "good": 1, "window": "R1", "y": 0.3,
                         "priors_med": 0.25, "priors_lo": -0.05, "priors_hi": 0.55,
                         "no_change_med": 0.0, "no_change_lo": -0.2, "no_change_hi": 0.2}])
    r = df.iloc[0]
    # the doubled pinball losses at 0.1/0.5/0.9, averaged (backtest.wis)
    exp_p = (2 / 3) * (0.1 * 0.35 + 0.5 * 0.05 + 0.1 * 0.25)
    exp_n = (2 / 3) * (0.1 * 0.5 + 0.5 * 0.3 + 0.9 * 0.1)
    assert r["priors_wis"] == pytest.approx(exp_p)
    assert r["no_change_wis"] == pytest.approx(exp_n)
    assert r["priors_cov"] == 1.0 and r["no_change_cov"] == 0.0


def test_window_value_needs_days_and_snapshots(wv, tmp_path):
    make(tmp_path, 0.3, skip_house_day=(1, "2026-12-16"))
    px, _ = wv.price_table(wv.load_daily(tmp_path, 1), WINDOWS["R1"])
    assert px.loc[1, "2026-12-16"] != px.loc[1, "2026-12-16"]   # the house-day under DAY_SNAPS is not priced
    v = wv.window_value(px, WINDOWS["R1"], 2)
    assert 1 in v.index
    assert wv.window_value(px, WINDOWS["R1"], 4).empty          # three priced days are under four


def test_priors_right_when_the_move_comes(wv, tmp_path):
    fz = make(tmp_path, veil_move=0.3, pred=0.25)
    res = wv.score(tmp_path, fz, gifts=False)
    s = {(r["group"], r["window"], r["ref"]): r for r in res["summary"]}
    r1 = s[("winter_veil", "R1", "no_change")]
    assert r1["houses"] == 5 and r1["n"] == 10
    assert r1["y_mean"] == pytest.approx(0.3, abs=0.05)        # against the control: its +5% is taken off
    assert r1["ratio"] < 1 and r1["coverage"] == 1.0
    assert r1["sign_right_houses"] == 5
    assert r1["verdict"] == "RIGHT"
    assert res["headline"] == "RIGHT"
    # the frozen base is the data's
    assert all(c["base_matched"] == c["base_compared"] == 2 for c in res["checks"].values())
    # the raid basket: the median member's -10% against the control
    rb = s[("raid_consumable basket", "R1", "no_change")]
    assert rb["y_median"] == pytest.approx(-0.1, abs=1e-6)
    # the control's own move: priors predict 0 like no_change, so it is no test
    assert s[("control", "R1", "no_change")]["verdict"].startswith("NO TEST")
    assert s[("control", "R1", "no_change")]["y_mean"] == pytest.approx(0.05, abs=1e-6)


def test_priors_wrong_when_nothing_moves(wv, tmp_path):
    fz = make(tmp_path, veil_move=0.0, pred=0.6, half=0.1)
    res = wv.score(tmp_path, fz, gifts=False)
    r1 = next(r for r in res["summary"] if r["group"] == "winter_veil" and r["window"] == "R1"
              and r["ref"] == "no_change")
    assert r1["ratio"] > 1 and r1["coverage"] < 0.5
    assert r1["verdict"] == "WRONG"
    assert res["headline"] == "WRONG"


def test_sensitivity_base_reads_the_alt_values(wv, tmp_path):
    fz = make(tmp_path, veil_move=0.3, pred=0.25)
    res = wv.score(tmp_path, fz, alt=True, gifts=False)
    assert res["base"] == "alt_base"
    assert res["headline"] == "RIGHT"


def test_verdict_rule(wv):
    base = {"houses": 7, "pred_mean": 0.2, "coverage": 0.8, "sign_houses": 7, "sign_right_houses": 5,
            "sign_wrong_houses": 2}
    assert wv.verdict({**base, "log_ratio": {"lo_deff": -0.4, "hi_deff": -0.1}}) == "RIGHT"
    assert wv.verdict({**base, "log_ratio": {"lo_deff": -0.4, "hi_deff": 0.1}}) == "UNDECIDED"
    assert wv.verdict({**base, "log_ratio": {"lo_deff": 0.05, "hi_deff": 0.3}}) == "WRONG"
    assert wv.verdict({**base, "coverage": 0.4, "log_ratio": {"lo_deff": -0.4, "hi_deff": -0.1}}) == "WRONG"
    assert wv.verdict({**base, "coverage": 0.6, "log_ratio": {"lo_deff": -0.4, "hi_deff": -0.1}}) == "UNDECIDED"
    assert wv.verdict({**base, "sign_right_houses": 2, "sign_wrong_houses": 5,
                       "log_ratio": {"lo_deff": -0.4, "hi_deff": -0.1}}) == "UNDECIDED"
    assert wv.verdict({**base, "houses": 3, "log_ratio": {"lo_deff": -0.4, "hi_deff": -0.1}}).startswith("NO TEST")
    assert wv.verdict({**base, "pred_mean": 0.01, "log_ratio": {}}).startswith("NO TEST")


def test_headline(wv):
    def s(v1, v2):
        return [{"group": "winter_veil", "window": "R1", "model": "priors", "verdict": v1},
                {"group": "winter_veil", "window": "R2", "model": "priors", "verdict": v2},
                {"group": "winter_veil", "window": "R3", "model": "priors", "verdict": "WRONG"}]
    assert wv.headline(s("RIGHT", "RIGHT")) == "RIGHT"
    assert wv.headline(s("RIGHT", "UNDECIDED")) == "UNDECIDED"
    assert wv.headline(s("RIGHT", "WRONG")) == "WRONG"
    assert wv.headline(s("NO DATA", "NO DATA")) == "NO DATA"


def test_basket_needs_a_third_of_its_members(wv):
    fb = {"b": {1: {"members": {i: 1.0 for i in range(9)}, "windows": {"R1": {"priors_med": 0.0}}}}}
    assert math.isnan(wv.basket_rows({("b", 1, "R1"): [0.1, 0.2]}, fb)[0]["y"])
    assert wv.basket_rows({("b", 1, "R1"): [0.1, 0.2, 0.4]}, fb)[0]["y"] == pytest.approx(0.2)


def test_band_sd_matches_the_engine_shape(wv):
    # no event: band_scale * sqrt(rw^2 h + noise^2), rw capped at 8% a day; vol_shrink 1 keeps the good's own vol
    assert wv.band_sd(0.05, 0.05, 4.0, 0.0, 1.0, 1.0) == pytest.approx(math.sqrt(0.05 ** 2 * 4))
    v = 0.2
    assert wv.band_sd(v, v, 4.0, 0.1, 1.35, 1.0) == pytest.approx(
        1.35 * math.sqrt(0.08 ** 2 * 4 + (v ** 2 - 0.08 ** 2) + 0.1 ** 2))
