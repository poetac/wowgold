"""research/studies/event_plan.py: the hold-or-sell arithmetic for event windows (pure parts, and a planted run)."""
import importlib.util
import math
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent


@pytest.fixture(scope="module")
def ep():
    spec = importlib.util.spec_from_file_location("event_plan", ROOT / "research" / "studies" / "event_plan.py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules["event_plan"] = mod            # dataclasses look their module up while the class is built
    spec.loader.exec_module(mod)
    return mod


def test_faire_target_is_a_share_of_novembers_height(ep):
    assert ep.faire_target(825, 2.0, 1.0) == pytest.approx(1650)
    assert ep.faire_target(825, 2.0, 0.5) == pytest.approx(1237.5)
    assert ep.faire_target(825, 0.8, 0.5) == pytest.approx(825)   # a multiple under 1 never goes below the floor


def test_prior_gain_picks_the_best_day_against_now(ep):
    i, g = ep.prior_gain([0.0, 0.1, 0.3, 0.2], 0.1)
    assert i == 2 and g == pytest.approx(math.exp(0.2) - 1)
    assert ep.prior_gain([], 0.0) == (0, 0.0)


def test_worst_case_is_the_floor_less_the_lost_deposit(ep):
    # sold today at 9s it nets 8s55c; listed later, unsold (deposit 1s65c lost) and vendored at 8s25c it nets 6s60c
    w = ep.worst_unit(900, 825, 165)
    assert w == pytest.approx(0.95 * 825 - 0.95 * 900 - 165)
    assert ep.worst_unit(100, 0, 1) == pytest.approx(-95)   # no merchant price: the unit is lost


def test_prior_worst_never_under_the_floor(ep):
    assert ep.prior_worst(1000, 900, 0.1) == 900
    assert ep.prior_worst(1000, 0, 0.1) == pytest.approx(1000 * math.exp(-1.28 * 0.25))
    assert ep.prior_worst(1000, 0, 0.5) == pytest.approx(1000 * math.exp(-1.28 * 0.5))


def test_absorbable_and_held_units(ep):
    assert ep.absorbable(1000, 2) == 200
    assert ep.absorbable(-5, 2) == 0
    r = ep.Row("x", 500, today=900, floor=825, sales_day=1000, window_days=2, sell_on="Dec 08", target=1200,
               upside=1650, worst_price=825, deposit_unit=165, basis="")
    assert r.held == 200                                     # holding pays: capped at what the market takes
    e, up, w = r.totals()
    assert e == pytest.approx(200 * 0.95 * 300)
    assert w < 0 < e < up
    s = ep.Row("y", 50, today=1700, floor=92, sales_day=1000, window_days=2, sell_on="", target=127, upside=127,
               worst_price=92, deposit_unit=1, basis="")
    assert s.extra_unit < 0 and s.held == 50                 # sell now: every unit counts


def test_read_goods_skips_blanks_and_comments(ep, tmp_path):
    p = tmp_path / "g.csv"
    p.write_text("name,units,event\nVibrant Plume,20,\n#note,1,\n,3,\nSmall Egg,0,winter-veil-2026\n", encoding="utf-8")
    g = ep.read_goods(p)
    assert [x["name"] for x in g] == ["Vibrant Plume", "Small Egg"]
    assert g[1]["event"] == "winter-veil-2026" and g[0]["units"] == 20


def test_faire_multiples_read_from_the_event_study(ep):
    ratios, default = ep.faire_multiples()
    assert default > 1.0
    assert all(v > 0 for v in ratios.values())
