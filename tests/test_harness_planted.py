"""The swarm's scorer (research/swarm/harness.py) against a synthetic market with effects planted at known sizes
(tests/synth_archive.py; research/AGENDA.md, rule 7). Does it line up each score with the right hours, recover a
planted ic, give a bent known effect almost nothing "beyond known", and report nothing on scores that know nothing?"""
import sys
import warnings
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "research" / "swarm"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import harness as H  # noqa: E402
import synth_archive as S  # noqa: E402

HOUSES, ITEMS, HORIZON = (111, 113, 114, 116), 48, 6


class Model:
    def __init__(self, fn):
        self.fn = fn

    def score(self, past, static, state):
        return self.fn(past)


@pytest.fixture(scope="module")
def market(tmp_path_factory):
    warnings.simplefilter("ignore")
    m = S.make_market(seed=0, houses=HOUSES, n_items=ITEMS, days=2)
    d = tmp_path_factory.mktemp("synth_arch")
    S.write_archives(m, d, seed=0)
    return m, H.load(str(d))


@pytest.fixture(scope="module")
def gap_run(market):
    m, df = market
    return H.run(H.KNOWN["gap"], df, {}, [], list(HOUSES), HORIZON)


def _panel(m, values) -> pd.Series:
    return pd.Series(np.asarray(values).ravel(), index=pd.MultiIndex.from_product([m.houses, m.items]))


def _true_y(m, t: int, h: int = HORIZON) -> np.ndarray:
    k = t - m.t0
    r = m.logp[:, :, k + h] - m.logp[:, :, k]
    return r - np.median(r, axis=1, keepdims=True)


def test_the_loader_reads_every_hour_at_its_own_hour(market):
    m, df = market
    assert int(df["t"].min()) == m.t0 and int(df["t"].max()) == m.t0 + 47
    assert len(df) == len(HOUSES) * ITEMS * 48
    row = df[(df["house"] == 114) & (df["item"] == m.items[5]) & (df["t"] == m.t0 + 30)]
    assert float(row["mkt"].iloc[0]) == pytest.approx(np.exp(m.logp[2, 5, 30]), rel=1e-6)


def test_outcomes_are_the_next_h_hours_and_the_model_sees_nothing_later(market, gap_run):
    """y is the move from the decision hour to `horizon` hours later against the house's median move: computed
    here from the generator's own prices, it must agree row for row. And no score sees a later row."""
    m, df = market
    j = gap_run
    hi = np.searchsorted(HOUSES, j["house"].to_numpy())
    ii = j["item"].to_numpy() - m.items[0]
    want = np.array([_true_y(m, int(t))[a, b] for t, a, b in zip(j["t"], hi, ii)])
    assert np.abs(j["y"].to_numpy() - want).max() < 1e-5
    assert j["t"].min() == m.t0 + H.WARMUP and j["t"].max() == m.t0 + 47 - HORIZON

    seen = []

    def spy(past):
        seen.append(int(past["t"].max()))
        return H.gap_score(past)
    j2 = H.run(Model(spy), df, {}, [], list(HOUSES), HORIZON)
    assert sorted(set(j2["t"])) == sorted(seen)          # one call per decision hour, at that hour, nothing later


def test_a_planted_ic_is_recovered(market):
    """A score built from the true next moves plus noise sized for a correlation of 0.3 (Spearman about 0.29):
    the harness must report what a direct calculation on the generator gives, hour for hour."""
    m, df = market

    def cheat(past):
        t = int(past["t"].max())
        if t - m.t0 + HORIZON >= m.logp.shape[2]:
            return pd.Series(dtype=float)
        y = _true_y(m, t)
        return _panel(m, y + np.random.default_rng(t).normal(0, y.std() * 3.18, y.shape))
    j = H.run(Model(cheat), df, {}, [], list(HOUSES), HORIZON)
    r = H.metrics(j)
    direct = []
    for t in sorted(j["t"].unique()):
        s = cheat(df[df["t"] <= t]).to_numpy().reshape(len(HOUSES), ITEMS)
        y = _true_y(m, int(t))
        direct.append(np.mean([pd.Series(s[a]).rank().corr(pd.Series(y[a]).rank()) for a in range(len(HOUSES))]))
    assert r["ic"] == pytest.approx(float(np.mean(direct)), abs=0.002)
    assert r["ic"] == pytest.approx(0.29, abs=0.06)
    assert r["ic_t"] > 10


def test_the_planted_gap_is_found_and_the_oracle_beats_the_plain_gap(market, gap_run):
    m, df = market
    g = H.metrics(gap_run)
    assert g["ic"] > 0.08 and g["ic_t"] > 3

    def oracle(past):          # knows which gaps close and how big they are
        k = int(past["t"].max()) - m.t0
        return _panel(m, -m.gap[:, :, k] * m.closing[None, :])
    o = H.metrics(H.run(Model(oracle), df, {}, [], list(HOUSES), HORIZON))
    assert o["ic"] > 0.03 and o["ic_t"] > 3


def test_a_bent_gap_scores_almost_nothing_beyond_known(market, gap_run):
    """tanh and cube of the plain gap rank the moves exactly as the gap does, and inside fifths of the known
    effects they keep only a few hundredths (the measured leak, harness._binned_corr)."""
    m, df = market
    g = H.metrics(gap_run)
    for fn in (lambda p: np.tanh(10 * H.gap_score(p)), lambda p: H.gap_score(p) ** 3):
        b = H.metrics(H.run(Model(fn), df, {}, [], list(HOUSES), HORIZON))
        assert b["ic"] == pytest.approx(g["ic"], abs=1e-4)
        assert abs(b["ic_binned"]) < 0.03 and abs(b["ic_binned"]) < b["ic"] / 4


def test_shuffled_scores_report_nothing(gap_run):
    """Scores drawn anew every hour, knowing nothing: |ic_t| over 2 in about 5% of draws."""
    over = 0
    for s in range(12):
        r = H.metrics(gap_run.assign(s=np.random.default_rng(100 + s).normal(size=len(gap_run))))
        over += abs(r["ic_t"]) > 2
    assert over <= 2


def test_a_fixed_score_that_knows_nothing_needs_the_item_swap(gap_run):
    """A score that stays put from hour to hour and knows nothing lines up by chance with whatever slow part of
    the moves exists, for many hours at once, and the t across hours counts those hours as new draws. Measured on
    four synthetic markets, 30 such scores each (Dec 2, 2026): ic_binned_t passed |t| > 2 for 20% to 40% of them
    (31% in all), its Newey-West version for 10% to 33% (21%), the plain ic_t for 3% to 23% (14%) and its
    Newey-West version for 3% to 13% (8%); the item swap's z for 0% to 7% (3%). The swap
    (--ranges: ic_item_swap, ic_binned_item_swap) keeps the score's shape and stays honest."""
    keys = gap_run[["house", "item"]].drop_duplicates()
    worst, ps = None, []
    for s in range(12):
        k = keys.assign(s=np.random.default_rng(200 + s).normal(size=len(keys)))
        j = gap_run.drop(columns="s").merge(k, on=["house", "item"])
        bt = H.metrics(j)["ic_binned_t"]
        if worst is None or abs(bt) > abs(worst[0]):
            worst = (bt, j)
        ps.append(H._perm(j, perms=60, seed=s)["p_upper"])
    assert sum(p < 0.05 for p in ps) <= 2
    assert abs(worst[0]) > 2                       # one of the twelve passes the plain beyond-known t
    assert abs(H._perm(worst[1], perms=20, beyond=True)["z"]) < 2     # and not the swap


def test_ranges_only_add_keys(gap_run):
    plain = H.metrics(gap_run)
    full = H.metrics(gap_run, ranges=True, lags=HORIZON, perms_beyond=0)
    assert {k: v for k, v in full.items() if k != "ranges"} == plain
    r = full["ranges"]
    assert set(r) == {"ic_t_hac", "ic_binned_t_hac", "hac_lags", "ic_item_swap", "ic_binned_item_swap", "ic_days"}
    assert r["ic_item_swap"]["value"] == pytest.approx(plain["ic"], abs=1e-3) and r["ic_item_swap"]["p_upper"] < 0.05
    assert r["ic_binned_item_swap"] is None
    assert sorted(r["ic_days"]) == ["2026-11-27", "2026-11-28"]
    assert sum(d["hours"] for d in r["ic_days"].values()) == plain["hours"]
