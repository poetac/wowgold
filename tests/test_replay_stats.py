"""research/swarm/replay/stats.py on synthetic ledgers only (no real rows).

The ledgers: every trader decides once per (house, hour) over eight market days of seven houses; its pnl at an hour
is the sum of six consecutive independent shocks (a 6-hour hold overlapping its neighbours: tau = 6 exactly), plus a
market-wide part shared by every trader. A planted trader adds a steady edge; its score also ranks a planted outcome.
"""

import importlib.util
import math
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
_spec = importlib.util.spec_from_file_location("replay_stats", ROOT / "research" / "swarm" / "replay" / "stats.py")
S = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(S)

HOUSES = [111, 113, 114, 116, 117, 120, 124]
DAYS, HOLD = 8, 6
T0 = 26 * 24 + 10                     # 2026-11-27 10:00 UTC


def ledger(n_traders: int, planted: dict | None = None, seed: int = 0, prefix: str = "tr") -> pd.DataFrame:
    """pnl in copper per (trader, house, hour): MA(HOLD) noise of sd 1000 per shock + a shared market part; planted
    traders add `edge` copper per decision."""
    rng = np.random.default_rng(seed)
    nh, n = len(HOUSES), DAYS * 24
    shocks = rng.normal(0, 1000, size=(n_traders, nh, n + HOLD - 1))
    c = np.cumsum(shocks, axis=2)
    pnl = c[:, :, HOLD - 1:] - np.concatenate([np.zeros((n_traders, nh, 1)), c[:, :, :-HOLD]], axis=2)
    market = np.convolve(rng.normal(0, 300, size=n + HOLD - 1), np.ones(HOLD), "valid")
    pnl += market[None, None, :]
    edge = np.zeros(n_traders)
    for i, e in (planted or {}).items():
        edge[i] = e
    pnl += edge[:, None, None]
    tr, ho, hr = np.meshgrid(np.arange(n_traders), np.arange(nh), np.arange(n), indexing="ij")
    t = T0 + hr.ravel()
    cost = 20_000.0
    p = pnl.ravel()
    return pd.DataFrame({
        "trader": np.char.add(prefix, tr.ravel().astype(str)), "house": np.asarray(HOUSES)[ho.ravel()], "t": t,
        "side": "buy", "qty": 1, "limit": np.nan, "score": 0.0, "t_fill": t + 1, "qty_filled": 1, "px_fill": cost,
        "t_exit": t + 1 + HOLD, "qty_sold": 1, "px_exit": cost + p, "pnl": p, "ret": p / cost, "status": "filled"})


@pytest.fixture(scope="module")
def noise():
    return ledger(500, seed=1)


@pytest.fixture(scope="module")
def planted():
    return ledger(500, planted={i: 1500.0 for i in (11, 97, 230, 311, 488)}, seed=2)


def test_integrated_time_known_series():
    rng = np.random.default_rng(0)
    ma = np.convolve(rng.normal(size=20_000), np.ones(6), "valid")
    assert abs(S.integrated_time(ma) - 6) < 0.6
    assert abs(S.integrated_time(rng.normal(size=20_000)) - 1) < 0.1
    assert S.market_day([10, 33, 34])[2] == 1 and S.day_label(0) == "2026-11-01"


def test_deflated_sharpe_paper_example():
    # Bailey and Lopez de Prado (2014), section on the numerical example: DSR about 0.9004
    r = S.deflated_sharpe(2.5 / math.sqrt(250), 100, 1250, -3, 10, 0.5 / 250)
    assert abs(r["dsr"] - 0.9004) < 1e-3


def test_pbo_extremes():
    rng = np.random.default_rng(0)
    m = rng.normal(size=(16, 50))
    assert 0.25 < S.pbo(m)["pbo"] < 0.75
    m[:, 0] += 3
    r = S.pbo(m)
    assert r["pbo"] == 0 and r["p_oos_loss"] == 0


def test_noise_traders_are_not_promoted(noise):
    s = S.trader_summary(noise, boot=500)
    assert len(s) == 500 and (s["n_decisions"] == DAYS * 24 * 7).all()
    # overlap: tau near 6, effective readings far below raw hours
    assert 4.5 < s["tau"].median() < 7.5
    assert (s["n_eff"] < 0.3 * s["active_hours"]).mean() > 0.95
    # the day bootstrap range holds the trader's true mean for most noise traders: 0 plus the market part every
    # trader shares (one realization of it, read as the median trader's mean)
    m = s["mean_hourly"].median()
    assert ((s["boot_day_lo"] < m) & (s["boot_day_hi"] > m)).mean() > 0.8
    best = S.deflate_best(s)
    assert best["dsr"] < 0.95
    cv = S.cpcv_paths(noise, n_groups=8, k_test=2)
    assert cv["pbo_purged"] > 0.3
    days = cv["perf"].groupby(level="day").sum()
    assert S.pbo(days.to_numpy())["pbo"] > 0.3
    assert cv["paths"] is not None and len(cv["paths"]) == 7


def test_planted_edge_is_found(planted):
    want = {f"tr{i}" for i in (11, 97, 230, 311, 488)}
    nulls = ledger(200, seed=3, prefix="null")
    rep = S.promotion_report(pd.concat([planted, nulls]), null_traders=[f"null{i}" for i in range(200)],
                             n_groups=8, boot=500)
    s = rep["summary"]
    assert set(s.drop(index=[f"null{i}" for i in range(200)]).nlargest(5, "mean_hourly").index) == want
    assert rep["cpcv"]["pbo_purged"] < 0.1
    assert set(t for c in rep["cpcv"]["splits"]["chosen"] for t in c) <= want
    assert rep["best"]["trader"] in want and rep["best"]["dsr"] > 0.95
    got = set(rep["table"].index[rep["table"]["passes"]])
    assert got <= want and len(got) >= 4          # on other seeds one of the five sometimes falls just short
    assert len(rep["lines"]) >= 6


def test_noise_report_promotes_nothing(noise):
    nulls = ledger(200, seed=4, prefix="null")
    rep = S.promotion_report(pd.concat([noise, nulls]), null_traders=[f"null{i}" for i in range(200)],
                             n_groups=8, boot=300)
    assert not rep["table"]["passes"].any()
    assert rep["lines"][-1].startswith("No candidate")


def test_max_null_bar():
    rng = np.random.default_rng(0)
    nulls = rng.normal(size=200)
    b = S.max_null_bar(nulls, 500)
    assert b["capped"] and b["bar"] >= b["empirical"] and b["bar"] > 3.0
    # fresh nulls: the best of 500 beats the bar about 5% of the time
    big = rng.normal(size=20_000)
    bar = S.max_null_bar(big, 50)["bar"]
    beat = (rng.normal(size=(2000, 50)).max(axis=1) > bar).mean()
    assert 0.02 < beat < 0.09


def test_summary_columns_and_ic():
    rng = np.random.default_rng(5)
    rows = []
    for tr, k in (("good", 0.8), ("blind", 0.0)):
        for t in range(T0, T0 + 48):
            y = rng.normal(size=20)
            rows.append(pd.DataFrame({"trader": tr, "house": 114, "t": t, "score": k * y + rng.normal(size=20),
                                      "y": y, "pnl": rng.normal(size=20), "qty_filled": 1, "px_fill": 10_000.0,
                                      "t_fill": t + 1, "t_exit": t + 7, "ret": 0.0, "status": "filled"}))
    led = pd.concat(rows)
    led.loc[led.index[:3], "status"] = "open"
    s = S.trader_summary(led, boot=200)
    assert s.loc["good", "ic"] > 0.4 and abs(s.loc["blind", "ic"]) < 0.1
    assert s.loc["good", "gold_hours"] > 0 and s.loc["good", "max_drawdown"] >= 0
    w = S.trader_summary(led, window=(T0, T0 + 24), boot=0)
    assert (w["hours"] == 24).all()


def test_a_few_huge_trades_do_not_hide_the_overlap():
    """Red team, Dec 6: an MA(6) pnl series (tau 6) with three outsized trades reads tau about 1 on the plain
    autocorrelation; the summary also reads the ranks and keeps the larger, so the effective readings stay honest."""
    rng = np.random.default_rng(3)
    n = 400
    x = np.convolve(rng.normal(0, 1000, n + 5), np.ones(6), "valid")
    x[[50, 200, 330]] += 5e6
    assert S.integrated_time(x) < 2
    t = T0 + np.arange(n)
    led = pd.DataFrame({"trader": "a", "house": 114, "item": 1, "t": t, "pnl": x, "status": "filled"})
    s = S.trader_summary(led, boot=0).loc["a"]
    assert s["tau_raw"] < 2 and 4 < s["tau"] < 9
    assert s["n_eff"] < n / 4


def test_sr0_comes_from_the_nulls_not_from_the_candidates_real_differences():
    """Red team, Dec 6: candidates that differ for real (one pays far more friction) spread their Sharpes widely; that
    spread is not luck. With null traders the variance behind SR0 is the nulls' (robust), floored at one estimate's
    noise (1 / readings)."""
    summ = pd.DataFrame({"sr_hourly": [-2.0, -1.0, 0.0, 0.3, 0.01, -0.01, 0.02, -0.02, 0.0, 9.0],
                         "n_eff_grid": [100.0] * 10},
                        index=["c1", "c2", "c3", "c4", "n1", "n2", "n3", "n4", "n5", "n6"])
    nulls, cand = ["n1", "n2", "n3", "n4", "n5", "n6"], ["c1", "c2", "c3", "c4"]
    v = S.null_sr_var(summ, nulls, cand)
    assert v == pytest.approx(0.01)                             # the floor: 1 / 100 readings (the nulls' MAD is tighter)
    assert v < summ.loc[cand, "sr_hourly"].var()                # the candidates' spread is 0.9: not used
    summ.loc[nulls[:5], "sr_hourly"] = [0.5, -0.5, 0.3, -0.3, 0.0]
    assert S.null_sr_var(summ, nulls, cand) == pytest.approx((1.4826 * 0.4) ** 2)   # the lucky 9.0 does not set it
