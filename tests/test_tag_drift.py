"""tag_drift.py (test D1): the lifecycle drifts of priors.yaml against what each tag's goods did; and the two guards
against one joke listing (analytics.market_index weights, store.daily_from_archive's typical prices)."""
from datetime import date, datetime, timedelta, timezone

import numpy as np
import pandas as pd
import pytest

from wowgold import tag_drift
from wowgold.analytics import market_index
from wowgold.forecast import Priors
from wowgold.store import daily_from_archive

LAUNCH = datetime(2026, 11, 4, 22, 0, tzinfo=timezone.utc)
MARKET, FALLING = range(1000, 1200), range(2000, 2030)


def _days(n):
    d0 = date(2026, 11, 28)
    return [(d0 + timedelta(days=k)).isoformat() for k in range(n)]


def _house(n_days, seed, fall=-0.03):
    rng = np.random.default_rng(seed)
    rows = []
    for k, day in enumerate(_days(n_days)):
        for i in MARKET:
            p = 1000 * np.exp(rng.normal(0, 0.03))
            rows.append((day, i, p))
        for i in FALLING:
            p = 300 * np.exp(fall * k + rng.normal(0, 0.03))
            rows.append((day, i, p))
    d = pd.DataFrame(rows, columns=["day", "item", "min_med"])
    return d.assign(obs=24, hours_covered=24.0, qty_avg=100.0, sold_lo=50, mkt_avg=d["min_med"] * 1.05,
                    min_low=d["min_med"])


def _tags(i):
    return {"collectible"} if i in FALLING else {"trade_goods"}


PRIORS = Priors({"lifecycle_drift_per_week": {"collectible": 0.01, "default": 0.0,
                                               "lowlevel_mat": {"early": 0.03, "late": 0.0, "switch_weeks_after_launch": 12}}})


def test_a_falling_tag_is_called_off_and_a_patch_proposed():
    houses = {h: _house(12, h) for h in tag_drift.HOUSES}
    res = tag_drift.measure(houses, _tags, PRIORS, [], LAUNCH, tags=["collectible"])
    r = res["tags"]["collectible"]
    assert r["goods"] == 30 and r["days"] == 11
    assert -0.25 < r["measured_week"] < -0.17          # -3% a day against a flat market
    assert r["prior_week"] == 0.01
    assert r["two_way_range"][1] < 0 and r["houses_same_sign"] == 7
    assert r["verdict"] == "off" and not r["event_driven"]
    p = tag_drift.proposal("collectible", r, PRIORS, LAUNCH, datetime(2026, 12, 10, tzinfo=timezone.utc))
    assert p == {"op": "set", "file": "config/priors.yaml", "path": "lifecycle_drift_per_week.collectible",
                 "value": -0.06, "old": 0.01}     # half of about -21% a week, inside the forecast's bounds


def test_too_few_days_is_too_early():
    houses = {h: _house(6, h) for h in tag_drift.HOUSES}
    r = tag_drift.measure(houses, _tags, PRIORS, [], LAUNCH, tags=["collectible"])["tags"]["collectible"]
    assert r["verdict"] == "too early"
    assert tag_drift.proposal("collectible", r, PRIORS, LAUNCH, datetime(2026, 12, 4, tzinfo=timezone.utc)) is None


def test_a_tag_that_does_what_the_prior_says_holds():
    houses = {h: _house(12, h, fall=0.0) for h in tag_drift.HOUSES}
    r = tag_drift.measure(houses, _tags, PRIORS, [], LAUNCH, tags=["collectible"])["tags"]["collectible"]
    assert r["verdict"] != "off"
    assert abs(r["residual_week"]) < 0.05


def test_dict_priors_patch_the_phase_they_are_in():
    r = {"verdict": "off", "event_driven": False, "measured_week": -0.04}
    p = tag_drift.proposal("lowlevel_mat", r, PRIORS, LAUNCH, datetime(2026, 12, 10, tzinfo=timezone.utc))
    assert p["path"] == "lifecycle_drift_per_week.lowlevel_mat.early" and p["value"] == -0.02 and p["old"] == 0.03
    late = tag_drift.proposal("lowlevel_mat", r, PRIORS, LAUNCH, datetime(2027, 3, 1, tzinfo=timezone.utc))
    assert late["path"].endswith(".late")
    assert tag_drift.proposal("lowlevel_mat", {**r, "event_driven": True}, PRIORS, LAUNCH,
                              datetime(2026, 12, 10, tzinfo=timezone.utc)) is None


def test_one_joke_listing_does_not_move_the_market_index():
    d = _house(8, 1, fall=0.0)
    clean = market_index(d)
    joke = d.copy()
    hit = (joke["item"] == 1000) & (joke["day"] == _days(8)[3])
    joke.loc[hit, "mkt_avg"] = 555_556_027.0           # house 111, Dense Sharpening Stone, Dec 1
    idx = market_index(joke)
    assert np.allclose(idx["index"], clean["index"], rtol=0.03)
    assert idx["index"].max() < 120


def test_daily_typical_prices_leave_out_a_joke_hour(tmp_path):
    rows = []
    for h in range(18):
        ts = f"2026-12-01T{10 + h:02d}:04Z" if h < 14 else f"2026-12-02T{h - 14:02d}:04Z"
        mkt = 9_999_999_999 if h == 15 else 480
        rows.append({"ts": ts, "item": 12404, "n": 1 if h == 15 else 40, "qty": 1 if h == 15 else 2000,
                     "min": mkt, "mkt": mkt, "p10": mkt, "p25": mkt, "p50": mkt, "d5": 1, "d10": 1, "d25": 1,
                     "cost10": mkt, "sold_lo": 10, "sold_hi": 20, "new_qty": 5, "gap_h": 1.0, "sold_sure": 2})
    path = tmp_path / "h111_2026-12-01.csv.gz"
    pd.DataFrame(rows).to_csv(path, index=False, compression="gzip", encoding="utf-8")
    d = daily_from_archive(path, "2026-12-01").set_index("item")
    assert d.loc[12404, "mkt_avg"] == 480 and d.loc[12404, "p50_avg"] == 480
    assert d.loc[12404, "obs"] == 18 and d.loc[12404, "min_med"] == 480


def test_the_research_update_finder():
    class FakeStore:
        def load_daily(self, house, months=3):
            return _house(12, house)

    class Uni:
        def tags_for(self, i, meta):
            return _tags(i)

    class Cal:
        events = []

    ctx = {"store": FakeStore(), "priors": PRIORS, "calendar": Cal(), "universe": Uni(), "meta": {},
           "now": datetime(2026, 12, 10, tzinfo=timezone.utc)}
    found = tag_drift.find_tag_drift(ctx)
    assert [f["type"] for f in found] == ["tag_drift"]
    assert found[0]["patch"][0]["path"] == "lifecycle_drift_per_week.collectible"
    from wowgold.research import validate_op
    assert validate_op(found[0]["patch"][0]) is None


def test_the_default_drift_reaches_every_good():
    """`lifecycle_drift_per_week.default` is where the forecast-bias finding writes its correction; before Dec 14 no
    code read it, so accepting that finding changed nothing (research/studies/2026-12-14-priors-retro.md)."""
    from wowgold.forecast import Priors

    p = Priors({"lifecycle_drift_per_week": {"default": 0.02, "collectible": 0.01}})
    assert p.weekly_drift({"curated", "leveling"}, 5) == pytest.approx(0.02)
    assert p.weekly_drift({"collectible"}, 5) == pytest.approx(0.03)
    assert p.weekly_drift({"default"}, 5) == pytest.approx(0.02)          # never counted twice
    assert Priors({"lifecycle_drift_per_week": {"default": 0.0, "collectible": 0.01}}).weekly_drift(
        {"collectible"}, 5) == pytest.approx(0.01)                        # today's 0.0 changes no forecast
    assert Priors({"lifecycle_drift_per_week": {"default": 0.5}}).weekly_drift(set(), 5) == pytest.approx(0.03)
