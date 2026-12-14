"""The income plan at 60 (income60.py): pricing, a week's plan, the mount date, his own log, and the real config."""
from datetime import date
from pathlib import Path

import pandas as pd
import pytest

from wowgold import income60

C = 10_000
ROOT = Path(__file__).resolve().parents[1]


class FakePrices:
    """coach.Prices' two calls: item(house, name) and price(house, name, day)."""

    def __init__(self, px: dict[str, float], ids: dict[str, int]):
        self.px, self.ids = px, ids

    def item(self, h, name):
        return self.ids.get(name)

    def price(self, h, name, day):
        return self.px.get(name)


def cfg() -> dict:
    return {
        "week": {"hours": [10, 20, 30], "raid_nights": 2, "raid_night_hours": 3},
        "baskets": {"green": {"Illusion Dust": 2.0}},
        "sources": [
            {"id": "dungeon", "kind": "hourly", "fun": True, "unit": "run", "minutes": [60, 60, 60],
             "gold": [2, 3, 4], "costs": [1, 1, 1], "items": {"Runecloth": [10, 10, 10]},
             "baskets": {"green": [1, 1, 1]}},
            {"id": "in_demand", "kind": "weekly", "per_week": 1, "minutes": [0, 0, 0], "gold": [10, 20, 30],
             "needs_runs": 3},
            {"id": "mooncloth", "kind": "cooldown", "hours_between": 84, "minutes": [10, 10, 10],
             "price_factor": [0.5, 1.0, 1.0], "makes": {"Mooncloth": 1}, "takes": {"Felcloth": 2}},
            {"id": "raid", "kind": "raid", "gold": [1, 2, 3]},
            {"id": "farm", "kind": "hourly", "fun": False, "unit": "hour", "minutes": [60, 60, 60],
             "gold": [20, 20, 20]},
            {"id": "pool", "kind": "pool", "pool_hours": [10, 10, 10], "gold_per_hour": [10, 10, 10]},
        ],
        "setup": [{"id": "tailoring", "gold": 100, "min_level": 50, "unlocks": "mooncloth",
                   "done_when": {"Tailoring": 230}}],
        "mount_gold": 900,
        "measured": {"min_runs": 2, "run_gap_minutes": 20, "dungeon_zones": ["Stratholme"], "min_quests": 2},
    }


def pricer() -> income60.Pricer:
    px = FakePrices({"Runecloth": 400, "Illusion Dust": 2_000, "Mooncloth": 400_000, "Felcloth": 5_000},
                    {"Runecloth": 1, "Illusion Dust": 2, "Mooncloth": 3, "Felcloth": 4, "Grey": 5})
    meta = {1: {"name": "Runecloth", "sell": 500}, 2: {"name": "Illusion Dust", "sell": 1},
            3: {"name": "Mooncloth", "sell": 4000}, 4: {"name": "Felcloth", "sell": 2000},
            5: {"name": "Grey", "sell": 3000}}
    return income60.Pricer(px, meta, 114, "2026-12-12")


def test_real_config_has_no_problems():
    raw = income60.load(ROOT / "config" / "income60.yaml")
    assert income60.problems(raw) == []
    assert {s["id"] for s in raw["sources"]} >= {"dungeon", "in_demand", "mooncloth", "raid", "maraudon"}


def test_problems_found():
    bad = {"sources": [{"id": "a", "kind": "nope"}, {"id": "a", "kind": "hourly", "minutes": 0},
                       {"id": "b", "kind": "cooldown"}, {"id": "c", "kind": "weekly", "baskets": {"x": 1}}],
           "setup": [{"id": "s", "unlocks": "zzz"}]}
    p = " | ".join(income60.problems(bad))
    for frag in ("kind must be", "id used twice", "minutes > 0", "hours_between", "basket x", "unknown source zzz"):
        assert frag in p


def test_pricing_takes_vendor_when_higher_and_cut_otherwise():
    pr = pricer()
    assert pr.value("Runecloth") == 500                       # vendor 5s beats 4s less the cut
    assert pr.value("Illusion Dust") == pytest.approx(1_900)  # 2s less 5%
    assert pr.value("Nothing") is None and "Nothing" in pr.missing


def test_sources_priced():
    rows = {r["id"]: r for r in income60.price_sources(cfg(), pricer())}
    # a run: 3g - 1g + 10 Runecloth at 5s + one green (2 Illusion Dust at 1.9s) = 2.538g, one an hour
    assert rows["dungeon"]["per_unit"][1] == pytest.approx(2 * C + 10 * 500 + 2 * 1_900)
    assert rows["dungeon"]["per_hour"][1] == pytest.approx(rows["dungeon"]["per_unit"][1])
    # Mooncloth: 95% of 40g less two Felcloth bought at 50s; the low case at half the price
    assert rows["mooncloth"]["per_unit"][1] == pytest.approx(0.95 * 400_000 - 10_000)
    assert rows["mooncloth"]["per_unit"][0] == pytest.approx(0.5 * 0.95 * 400_000 - 10_000)
    assert rows["mooncloth"]["per_week_units"] == pytest.approx(2.0)
    # the weekly quest's hour is a dungeon hour plus its satchel over its three runs
    assert rows["in_demand"]["per_hour"][1] == pytest.approx(rows["dungeon"]["per_hour"][1] + 20 * C / 3)
    assert income60.ranked(list(rows.values()))[0]["id"] == "mooncloth"


def test_week_plan_fills_every_hour():
    src = income60.price_sources(cfg(), pricer())
    wk = income60.week_plan(src, cfg(), 1, 20, tailor=True)
    assert sum(x["hours"] for x in wk["lines"]) == pytest.approx(20)
    ids = [x["id"] for x in wk["lines"]]
    assert ids[0] == "raid" and "mooncloth" in ids and "in_demand" in ids and wk["fill"] == "dungeon"
    plain = income60.week_plan(src, cfg(), 1, 20, tailor=False)
    assert "mooncloth" not in [x["id"] for x in plain["lines"]] and plain["total"] < wk["total"]
    farm = income60.week_plan(src, cfg(), 1, 20, tailor=False, farm=True)
    assert farm["fill"] == "farm" and farm["total"] > plain["total"]
    # too few hours for the three runs: no weekly quest
    short = income60.week_plan(src, cfg(), 1, 7, tailor=False)
    assert "in_demand" not in [x["id"] for x in short["lines"]]


def test_simulate_switch_then_mount():
    res = income60.simulate(date(2026, 12, 14), 50 * C, 46, date(2026, 12, 28), 10 * C, 140 * C, 70 * C, False,
                            {"gold": 100, "min_level": 50}, 30 * C, date(2027, 1, 12), 900 * C,
                            mooncloth_week=70 * C)
    assert res["switch"] == date(2026, 12, 19)        # 50g + 5 days of 10g = 100g, level 46 + 5 x 14/14 = 51
    assert isinstance(res["mount"], date) and res["mount"] > date(2026, 12, 28)
    none = income60.simulate(date(2026, 12, 14), 0, 46, date(2026, 12, 28), 0, 0, 0, False, None, None, None, 900 * C)
    assert none["mount"] == "never"
    assert income60.simulate(date(2026, 12, 14), None, 46, None, 1, 1, 1, False, None, None, None, 1)["mount"] is None


def test_his_own_runs_replace_the_dungeon_estimate():
    t0 = 1_800_000_000
    rows = []
    for run in range(3):                                      # three 30-minute runs, 10g of coin each
        for j in range(4):
            rows.append({"t": t0 + run * 7200 + j * 600, "zone": "Stratholme", "lvl": 60, "coin": 25_000,
                         "items": [{"i": 5, "q": 1}] if j == 0 else []})
    rows.append({"t": t0, "zone": "Stratholme", "lvl": 58, "coin": 10**7, "items": []})   # not 60: left out
    loot = pd.DataFrame(rows)
    quests = pd.DataFrame([{"t": 1, "lvl": 60, "money": 30_000}, {"t": 2, "lvl": 60, "money": 50_000}])
    m = income60.measure(cfg(), loot, quests, pricer())
    # each run: 4 windows over 30 min -> 40 min timed; 10g coin + a 30s grey
    assert m["dungeon"]["runs"] == 3
    assert m["dungeon"]["per_hour"] == pytest.approx((100_000 + 3_000) / 40 * 60)
    assert m["quests60"] == {"per_quest": 40_000.0, "quests": 2}
    rows_ = {r["id"]: r for r in income60.price_sources(cfg(), pricer(), m)}
    assert rows_["dungeon"]["per_hour"][1] == pytest.approx(m["dungeon"]["per_hour"])
    assert rows_["dungeon"]["measured"]["runs"] == 3


def test_coach_page_has_the_section(tmp_path):
    import shutil

    from test_coach import make, settings  # the coach's synthetic data branch
    store, cfgdir, pdir = make(tmp_path)

    shutil.copy(ROOT / "config" / "income60.yaml", cfgdir / "income60.yaml")
    from wowgold import coach

    r = coach.build(store, settings(), cfgdir, pdir, date(2026, 12, 14))
    assert r["income60"] is not None
    text = coach.render(r)
    assert "## Income at 60" in text and "Epic mount (900g)" in text and "| mount date |" in text
    assert "the income plan" in r["cases"][2]["name"]   # "his pace, then the income plan at 60 (mid week)"


def test_sixty_from_his_stated_hours():
    pytest.importorskip("wowgold.xp")          # the level meter's XP count (it lands with the leveling work)
    from wowgold import xp

    eta = income60.xp_eta(46, 0.5, date(2026, 12, 14), [30, 40])
    hours = xp.hours_left(46, 0.5)
    assert eta["high"] == date(2026, 12, 14) + __import__("datetime").timedelta(days=-(-hours // (40 / 7)))
    assert eta["high"] <= eta["mid"] <= eta["low"]
    assert income60.xp_eta(46, 0.5, date(2026, 12, 14), None) is None


def test_mooncloth_price_falls_to_its_floor():
    c = cfg()
    moon = next(s for s in c["sources"] if s["id"] == "mooncloth")
    moon.update(price_factor=[1, 1, 1], decay_per_week=[0.1, 0.1, 0.1], floor_gold=[15, 15, 15])
    row = {r["id"]: r for r in income60.price_sources(c, pricer())}["mooncloth"]
    today = income60.cast_value(row, 1, 0)
    assert today == pytest.approx(row["per_unit"][1])
    import math
    assert income60.cast_value(row, 1, 4) == pytest.approx(0.95 * 400_000 * math.exp(-0.4) - 10_000)
    assert income60.cast_value(row, 1, 100) == pytest.approx(0.95 * 15 * C - 10_000)    # the floor, less Felcloth
    # a falling price buys the mount later than a flat one
    flat = income60.simulate(date(2026, 12, 14), 200 * C, 60, date(2026, 12, 14), 0, 140 * C, 70 * C, True, None,
                             None, None, 900 * C)
    falling = income60.simulate(date(2026, 12, 14), 200 * C, 60, date(2026, 12, 14), 0,
                                lambda d: 70 * C + 70 * C * math.exp(-0.1 * (d - date(2026, 12, 14)).days / 7),
                                70 * C, True, None, None, None, 900 * C)
    assert falling["mount"] > flat["mount"]
