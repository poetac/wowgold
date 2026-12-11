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


def test_each_side_is_graded_against_nulls_of_its_own_side():
    """Round 2: sell traders were graded against nulls that only bought. A buy pays the cut and the spread (its nulls
    sit far below 0); a sell is graded against posting later (its nulls sit near 0). A sell trader with no edge beat
    the buy nulls' bar by that friction alone; against the sell nulls it does not."""
    buy_nulls = ledger(60, planted={i: -3000.0 for i in range(60)}, seed=5, prefix="null-buy-")
    sell_nulls = ledger(60, seed=6, prefix="null-sell-").assign(side="sell")
    cand = ledger(3, seed=7, prefix="cand").assign(side="sell")
    buyer = ledger(2, planted={0: 1500.0, 1: -3000.0}, seed=8, prefix="buyer")
    nulls = sorted(set(buy_nulls["trader"]) | set(sell_nulls["trader"]))
    led = pd.concat([buy_nulls, sell_nulls, cand, buyer], ignore_index=True)
    rep = S.promotion_report(led, null_traders=nulls, n_groups=8, boot=300)
    assert set(rep["sides"]) == {"buy", "sell"}
    tab = rep["table"]
    sells = tab[tab["side"] == "sell"]
    assert set(sells.index) == {"cand0", "cand1", "cand2"} and not sells["beats_null_bar"].any()
    assert set(tab.loc[tab["side"] == "buy"].index) == {"buyer0", "buyer1"}
    assert bool(tab.loc[(tab.index == "buyer0") & (tab["side"] == "buy"), "beats_null_bar"].iloc[0])
    # graded against the buy nulls (the old, mixed grading) the no-edge sell traders cleared the bar
    old = S.promotion_side(pd.concat([buy_nulls, cand]), null_traders=sorted(set(buy_nulls["trader"])),
                           n_groups=8, boot=300)
    assert old["table"]["beats_null_bar"].all()
    # a post side with no nulls of its own is reported, never promoted
    post = ledger(2, planted={0: 5000.0, 1: 5000.0}, seed=9, prefix="poster").assign(side="post")
    rep = S.promotion_report(pd.concat([led, post]), null_traders=nulls, n_groups=8, boot=300)
    assert "post" in rep["sides"] and not rep["sides"]["post"]["table"]["passes"].any()
    assert any("never promoted" in x for x in rep["lines"])


def test_the_sell_sides_ic_reads_a_fall_coming_as_positive():
    led = pd.concat([ledger(2, seed=10 + i, prefix="s").assign(side="sell", item=i) for i in range(6)],
                    ignore_index=True)                                 # six goods a (house, hour): the ic's groups
    rng = np.random.default_rng(0)
    led["y"] = rng.normal(size=len(led))
    led["score"] = -led["y"] + rng.normal(0, 0.1, len(led))        # a sell's score is its strength: high = a fall
    nl = ledger(4, seed=11, prefix="null-sell-").assign(side="sell", y=0.0)
    rep = S.promotion_report(pd.concat([led, nl], ignore_index=True), null_traders=list(nl["trader"].unique()),
                             n_groups=8, boot=100)
    assert (rep["table"]["ic"] > 0.9).all()


def _hold(led: pd.DataFrame, h: int) -> pd.DataFrame:
    return led.assign(t_exit=led["t_fill"] + h)


def test_each_candidate_is_graded_against_the_nulls_of_its_own_hold():
    """Round 3: the nulls held 6 hours only, and pnl grows with the hold: a 24-hour trader with no edge over 24-hour
    nulls cleared the 6-hour nulls' bar. Each candidate is graded against the nulls of its own HOLD (the nearest one
    when its own has none)."""
    n6 = _hold(ledger(40, planted={i: -3000.0 for i in range(40)}, seed=21, prefix="null-buy-6h-"), 6)
    n24 = _hold(ledger(40, planted={i: 2000.0 for i in range(40)}, seed=22, prefix="null-buy-24h-"), 24)
    c24 = _hold(ledger(1, planted={0: 1000.0}, seed=23, prefix="long"), 24)      # under its own nulls
    c20 = _hold(ledger(1, planted={0: 1000.0}, seed=24, prefix="near"), 20)      # no 20h nulls: the 24h ones
    c12 = _hold(ledger(1, planted={0: 1000.0}, seed=25, prefix="mid"), 12)       # 12h: nearer to 6 than to 24
    led = pd.concat([n6, n24, c24, c20, c12], ignore_index=True)
    nulls = sorted(set(n6["trader"]) | set(n24["trader"]))
    rep = S.promotion_report(led, null_traders=nulls, n_groups=8, boot=200)
    tab = rep["table"]
    assert tab.loc["long0", "hold"] == 24 and tab.loc["long0", "null_hold"] == 24
    assert tab.loc["near0", "null_hold"] == 24 and tab.loc["mid0", "null_hold"] == 6
    assert not tab.loc["long0", "beats_null_bar"] and not tab.loc["near0", "beats_null_bar"]
    assert tab.loc["mid0", "beats_null_bar"]
    assert set(rep["bar"]["by_hold"]) == {6.0, 24.0}
    # pooled with the 6-hour nulls alone (the old grading), the 24-hour trader cleared the bar
    old = S.promotion_report(pd.concat([n6, c24], ignore_index=True), null_traders=sorted(set(n6["trader"])),
                             n_groups=8, boot=200)
    assert old["table"].loc["long0", "beats_null_bar"]


def test_the_report_shows_a_daily_deflated_score_and_capital_use():
    """Round 3 (a power study on planted markets): the hourly deflated score's luck spread comes from the nulls'
    hourly Sharpes (their hours overlap more than a candidate's), and the null bar and PBO do not filter a trader that
    simply spends less. The promotion rule is unchanged; the report adds the deflated score on daily bars and the
    copper deployed per active hour beside the nulls'."""
    nulls = ledger(40, planted={i: -3000.0 for i in range(40)}, seed=31, prefix="null-buy-")
    cand = ledger(2, planted={0: 1500.0, 1: -1500.0}, seed=32, prefix="cand")
    cand.loc[cand["trader"] == "cand1", "px_fill"] = 5_000.0                       # spends a quarter of the nulls'
    rep = S.promotion_report(pd.concat([nulls, cand], ignore_index=True), null_traders=sorted(set(nulls["trader"])),
                             n_groups=8, boot=200)
    tab = rep["table"]
    assert tab["dsr_daily"].between(0, 1).all() and (tab["dsr"] >= 0).all()
    assert tab.loc["cand0", "capital_hour"] == pytest.approx(20_000.0 * len(HOUSES))
    assert tab.loc["cand1", "capital_hour"] == pytest.approx(5_000.0 * len(HOUSES))
    assert tab["null_capital_hour"].iloc[0] == pytest.approx(20_000.0 * len(HOUSES))
    assert any("daily bars" in x for x in rep["lines"])
    cap = next(x for x in rep["lines"] if x.startswith("Capital use"))
    assert "cand1" in cap and "cand0" not in cap
    s = rep["summary"]
    assert s.loc["cand0", "n_days"] == DAYS
    assert s.loc["cand0", "sr_daily"] == pytest.approx(
        (lambda d: d.mean() / d.std(ddof=1))(cand[cand.trader == "cand0"].groupby(S.market_day(
            cand.loc[cand.trader == "cand0", "t"].to_numpy()))["pnl"].sum()))
