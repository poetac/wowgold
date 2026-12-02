"""research/studies/craft_and_vendor.py: the margin arithmetic (the cut, the deposit, the merchant's price) and the
book walks that size a craft-to-merchant sitting."""
import importlib.util
from pathlib import Path

import pandas as pd
import pytest


@pytest.fixture(scope="module")
def cv():
    path = Path(__file__).resolve().parents[1] / "research" / "studies" / "craft_and_vendor.py"
    spec = importlib.util.spec_from_file_location("craft_and_vendor", path)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def test_deposit_matches_plan(cv):
    from wowgold import plan

    for qty, vend, hours in ((1, 400, 2), (20, 125, 8), (5, 3, 24), (1, 0, 2), (3, 7, 2)):
        assert cv.deposit(qty, vend, hours) == plan.deposit(qty, vend, hours)
    assert cv.DEPOSIT_RATE == plan.DEPOSIT_RATE
    assert cv.deposit(1, 0, 24) == 1              # no merchant price: the 1c minimum


def test_ah_net_cut_and_lost_deposit(cv):
    # sells: 5% cut, deposit back
    assert cv.ah_net(1000, 2, vendor_sell=100, hours=8) == pytest.approx(1900)
    # never sells: only the deposit is lost (20% of 2 x 100c)
    assert cv.ah_net(1000, 2, vendor_sell=100, hours=8, p_sell=0) == pytest.approx(-40)
    # half and half
    assert cv.ah_net(1000, 2, vendor_sell=100, hours=8, p_sell=0.5) == pytest.approx(0.5 * 1900 - 0.5 * 40)


def test_craft_margins(cv):
    # Heavy Silk Bandage: two cloth at 1s 90c, a merchant pays 4s
    assert cv.craft_to_vendor(400, 1, 2 * 190) == 20
    # a craft that makes three: the merchant pays for all three
    assert cv.craft_to_vendor(100, 3, 264) == 36
    m = cv.craft_to_ah(low=635, made=1, reagent_cost=338, vendor_sell=125, hours=2)
    assert m["sold"] == pytest.approx(635 * 0.95 - 338)
    assert m["worst"] == 125 - 338 - cv.deposit(1, 125, 2)   # nothing sells: deposit lost, product to a merchant
    # a product no merchant buys: the worst case is the reagents and the 1c deposit
    assert cv.craft_to_ah(1500, 1, 180, 0, 24)["worst"] == -181


def test_walk_cost_and_under_vendor(cv):
    book = [(12, 5), (10, 3), (20, 100)]
    assert cv.walk_cost(book, 3) == 30
    assert cv.walk_cost(book, 5) == 30 + 2 * 12
    assert cv.walk_cost(book, 9) == 30 + 60 + 20
    assert cv.walk_cost(book, 200) is None        # the book runs out
    units, gain = cv.under_vendor_value([(80, 10), (124, 5), (125, 7), (200, 1)], 125)
    assert units == 15 and gain == 10 * 45 + 5 * 1


def test_max_crafts_stops_when_the_next_craft_gains_nothing(cv):
    # a craft needs 2 cloth (auction) and 1 thread (merchant, 10c); the merchant pays 400c for the product
    books = {1: [(180, 4), (190, 2), (195, 10)]}
    reag = [(1, 2), (2, 1)]
    k, gain = cv.max_crafts_to_vendor(books, reag, {2: 10}, 400)
    # crafts 1-2 cost 370 (gain 30 each), craft 3 costs 190+190+10 = 390 (gain 10), craft 4 costs 400: stop
    assert k == 3 and gain == pytest.approx(30 + 30 + 10)
    assert cv.batch_cost(books, reag, {2: 10}, 2) == 4 * 180 + 2 * 10
    assert cv.batch_cost(books, reag, {2: 10}, 100) is None


def test_his_skills_ignores_recipe_windows_without_the_profession(cv):
    inv = {"chars": {
        "a": {"professions": [{"name": "Cooking", "rank": 289}, {"name": "First Aid", "rank": 210}],
              "recipes": {"Cooking": ["Bear Brisket"], "First Aid": ["Silk Bandage"]}},
        "b": {"professions": [{"name": "Tailoring", "rank": 126}, {"name": "First Aid", "rank": 48}],
              "recipes": {"Tailoring": ["Linen Bag"], "Enchanting": ["Runed Copper Rod"]}},
    }}
    rank, known = cv.his_skills(inv)
    assert rank == {"Cooking": 289, "First Aid": 210, "Tailoring": 126}
    assert "Enchanting" not in known and known["Tailoring"] == {"Linen Bag"}


def test_q3_under_counts_only_listings_under_the_merchant(cv):
    t0 = pd.Timestamp("2026-11-29T10:26Z")
    rows = []
    for k in range(3):
        t = t0 + pd.Timedelta(hours=k)
        rows.append({"ts": t.isoformat(), "item": 1, "n": 1, "qty": 10, "min": 80 if k < 2 else 130, "mkt": 90,
                     "d5": 2, "d10": 4, "d25": 10, "cost10": 800, "sold_lo": 0, "sold_hi": 0, "day": "2026-11-29"})
        rows.append({"ts": t.isoformat(), "item": 2, "n": 1, "qty": 1, "min": 500, "mkt": 500, "d5": 1, "d10": 1,
                     "d25": 1, "cost10": 500, "sold_lo": 0, "sold_hi": 0, "day": "2026-11-29"})
    h = pd.DataFrame(rows)
    h["t"] = pd.to_datetime(h["ts"], utc=True).dt.floor("h")
    h["phx"] = (h["t"].dt.hour + cv.PHOENIX) % 24
    x, by_hour, top = cv.q3_under(h, {1: 125, 2: 400}, {1: "cheap", 2: "dear"})
    assert set(x["item"]) == {1} and len(x) == 2
    # the best band: 10 units within 25% of 80c (at most 100c) under 125c, at least 10 x 25c (4 x 37c, 2 x 41c less)
    assert x["gain_lb"].iloc[0] == pytest.approx(250)
    assert x["next_hour_too"].tolist() == [True, False]
