"""research/studies/farm_value.py: what a day's haul of one good nets (cut, deposit, absorption, price impact) and the
hourly-row reading behind it."""
import importlib.util
import sys
from pathlib import Path

import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parent.parent


@pytest.fixture(scope="module")
def fv():
    path = ROOT / "research" / "studies" / "farm_value.py"
    spec = importlib.util.spec_from_file_location("farm_value", path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules["farm_value"] = mod
    spec.loader.exec_module(mod)
    return mod


def test_small_haul_sells_at_the_low_less_the_cut(fv):
    v = fv.item_value(1000, 100, sold_per_day=1000, qty=10, impact=0.0)
    assert v["to_ah"] == 10 and v["to_vendor"] == 0 and v["deposit_lost"] == 0
    assert v["per_unit"] == pytest.approx(950)


def test_merchant_wins_when_it_pays_more_than_the_auction_nets(fv):
    v = fv.item_value(100, 97, sold_per_day=1000, qty=10)      # 100 x 0.95 = 95 < 97
    assert v["to_vendor"] == 10 and v["to_ah"] == 0 and v["per_unit"] == 97


def test_no_market_means_the_merchant(fv):
    for low, sold in ((None, 100), (0, 100), (500, 0)):
        v = fv.item_value(low, 30, sold_per_day=sold, qty=4)
        assert v["net"] == 120 and v["to_vendor"] == 4


def test_what_the_market_does_not_take_goes_to_a_merchant_with_its_deposit_lost(fv):
    # 100 sell a day, he gets half: 50 sell, 150 go back to a merchant after a 24 h listing (60% deposit lost)
    v = fv.item_value(1000, 100, sold_per_day=100, qty=200, share=0.5, impact=0.0, hours=24)
    assert v["to_ah"] == 50 and v["to_vendor"] == 150
    assert v["deposit_lost"] == pytest.approx(150 * 100 * 0.6)
    assert v["net"] == pytest.approx(50 * 950 + 150 * 100 - 150 * 60)
    assert v["per_unit"] < fv.item_value(1000, 100, sold_per_day=100, qty=20, impact=0.0)["per_unit"]


def test_price_impact_grows_with_his_share_of_the_day_and_is_capped(fv):
    small = fv.item_value(1000, 0, sold_per_day=1000, qty=10, impact=0.1)
    half = fv.item_value(1000, 0, sold_per_day=1000, qty=500, impact=0.1, share=1.0)
    flood = fv.item_value(1000, 0, sold_per_day=1000, qty=5000, impact=0.1, share=1.0)
    assert small["price"] == pytest.approx(999)
    assert half["price"] == pytest.approx(950)
    assert flood["price"] == pytest.approx(900)                # never below low x (1 - impact)


def test_value_never_negative_and_zero_qty_is_zero(fv):
    assert fv.item_value(1000, 50, 100, 0)["net"] == 0
    v = fv.item_value(1000, 50, sold_per_day=1, qty=1000, hours=24)
    assert v["net"] > 0                                      # vendor 50 - deposit 30 still pays


def test_market_stats_reads_lows_depth_and_daily_sales(fv):
    rows = []
    for h in range(48):                                     # two full market days from 10:00 UTC
        ts = pd.Timestamp("2026-11-28T10:26Z") + pd.Timedelta(hours=h)
        rows.append({"ts": ts, "item": 1, "min": 100 if h % 2 else 120, "d5": 30, "gap_h": 1.0,
                     "sold_sure": 2, "sold_lo": 10, "sold_hi": 12})
    st = fv.market_stats(pd.DataFrame(rows), hours=48)
    r = st.loc[1]
    assert r["low"] == 110 and r["depth"] == 30
    assert r["sure"] == 48 and r["lo"] == 240 and r["hi"] == 288 and r["days"] == 2


def test_cooking_counts_spices_and_yield(fv):
    stats = pd.DataFrame({"low": [float("nan")], "sure": [0.0]}, index=[99])
    rec = [{"crafted_item": 50, "crafted_name": "Stew", "crafted_qty": 2, "reagents": [[10, 1], [159, 1]], "skill": 175}]
    c = fv.cooking(rec, stats, {10: "Meat"}, {159: 5.0}, {50: 300.0}, qty=20)
    assert c["Meat"]["per_raw"] == pytest.approx(2 * 300 - 5)   # two dishes at a merchant, less the water
    assert fv.cooking(rec, stats, {10: "Meat"}, {159: 5.0}, {50: 300.0}, allowed=set()) == {}
