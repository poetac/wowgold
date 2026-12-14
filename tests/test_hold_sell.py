"""hold_sell.py (the hold-or-sell study kept live) on synthetic daily rows: the rule, the exception, the window."""
import math
from datetime import date, datetime, timedelta, timezone

import pandas as pd

from wowgold import hold_sell as HS
from wowgold.calendar import Event
from wowgold.store import DAILY_COLUMNS

META = {1: {"name": "Rugged Leather"}, 2: {"name": "Dreamfoil"}, 3: {"name": "Thick Hide"}, 4: {"name": "Icecap"},
        5: {"name": "Oily Blackmouth"}, 9: {"name": "Something Else"}}
AS_OF = date(2026, 12, 20)
DAYS = [(date(2026, 11, 26) + timedelta(days=i)).isoformat() for i in range(24)]   # Nov 26 .. Dec 19


def frame(price, days=DAYS, hours=lambda d: 24.0, obs=lambda d, i: 24) -> pd.DataFrame:
    rows = []
    for d in days:
        for i in META:
            p = price(d, i)
            if p is None:
                continue
            rows.append({"day": d, "item": i, "obs": obs(d, i), "min_med": p, "qty_avg": 100 * (1 + DAYS.index(d) / 10),
                         "hours_covered": hours(d)})
    return pd.DataFrame(rows).reindex(columns=DAILY_COLUMNS)


def trend(weekly: float):
    """A price moving `weekly` (log) a week from 10s on Nov 26."""
    return lambda d: 100_000 * math.exp(weekly * (date.fromisoformat(d) - date(2026, 11, 26)).days / 7)


def market(h: int):
    def price(d, i):
        if i == 1:
            return trend(-0.20)(d)                     # leather: falling 18% a week everywhere
        if i == 2:
            return trend(0.15)(d)                      # a raid herb rising everywhere
        if i == 3:
            return trend(0.0)(d)                       # flat
        if i == 4:
            return trend(-0.10 if h == 114 else 0.10)(d)   # falls here, rises elsewhere: mixed
        if i == 5:
            return trend(0.08)(d)                      # a fish rising (not a raid good)
        return 100
    return price


RAIDS = Event(id="r", name="Raids unlock", type="raid_unlock", start=datetime(2026, 12, 9, 23, tzinfo=timezone.utc),
              short="the Dec 9 raids")


def daily():
    return {h: frame(market(h)) for h in HS.HOUSES}


def by_good(a):
    return {r["good"]: r for r in a["rows"]}


def test_rule_and_confidence():
    down, up = math.log(0.95), math.log(1.05)
    assert HS.rule(down, 7, 5) == HS.SELL_DAILY
    assert HS.rule(down, 7, 4) == HS.NO_EDGE                    # only 4 houses fell: mixed
    assert HS.rule(math.log(0.98), 7, 7) == HS.NO_EDGE          # under 3% a week
    assert HS.rule(up, 7, 2) == HS.HOLD and HS.rule(up, 7, 3) == HS.NO_EDGE
    assert HS.rule(up, 7, 0, launch=-0.01) == HS.NO_EDGE        # the study's launch term
    assert HS.rule(float("nan"), 7, 0) == HS.THIN and HS.rule(down, 3, 3) == HS.THIN
    assert HS.confidence(HS.SELL_DAILY, [True, True], 12) == "high"
    assert HS.confidence(HS.SELL_DAILY, [True, False], 12) == "medium"
    assert HS.confidence(HS.SELL_DAILY, [True, False, False], 12) == "low"
    assert HS.confidence(HS.HOLD, [True, True], 7) == "low"
    assert HS.confidence(HS.NO_EDGE, [True], 12) == "-"


def test_exception_needs_a_raid_good_and_an_opening():
    assert HS.call(HS.HOLD, "high", True, [RAIDS]) == (HS.SELL_WEEKLY, "low")
    assert HS.call(HS.HOLD, "high", False, [RAIDS]) == (HS.HOLD, "high")
    assert HS.call(HS.HOLD, "high", True, []) == (HS.HOLD, "high")
    assert HS.call(HS.SELL_DAILY, "high", True, [RAIDS]) == (HS.SELL_DAILY, "high")


def test_raid_openings():
    assert HS.raid_openings([RAIDS], "2026-11-28", "2026-12-12") == [RAIDS]
    assert HS.raid_openings([RAIDS], "2026-12-10", "2026-12-20") == []       # 23:00 UTC Dec 9 is market day Dec 9
    assert HS.raid_openings([RAIDS], "2026-11-01", "2026-12-08") == []
    guess = Event(id="g", name="Spring raids", type="raid_unlock", start=RAIDS.start, window_days=45)
    patch = Event(id="p", name="A patch", type="content_patch", start=RAIDS.start)
    also = Event(id="a", name="A patch with raids", type="content_patch", start=RAIDS.start, also_types=["raid_unlock"])
    assert HS.raid_openings([guess, patch, also], "2026-11-28", "2026-12-12") == [also]


def test_assess_calls():
    a = HS.assess(daily(), META, AS_OF, events=[RAIDS], raid_ids={2, 4})
    assert a["n_days"] == HS.WINDOW_DAYS and a["first"] == "2026-12-06" and a["last"] == "2026-12-19"
    assert a["openings"] == [RAIDS] and a["missing"] == [n for names in HS.GOODS.values() for n in names
                                                          if n not in {"Rugged Leather", "Dreamfoil", "Thick Hide",
                                                                       "Icecap", "Oily Blackmouth"}]
    r = by_good(a)
    assert set(r) == {"Rugged Leather", "Dreamfoil", "Thick Hide", "Icecap", "Oily Blackmouth"}
    leather = r["Rugged Leather"]
    assert abs(leather["drift"] + 0.20) < 1e-9 and leather["houses"] == 7 and leather["h_down"] == 7
    assert leather["h_fall10"] == 7 and leather["call"] == HS.SELL_DAILY and leather["call_conf"] == "high"
    assert leather["price"] == trend(-0.20)("2026-12-19") and leather["price_day"] == "2026-12-19"
    assert abs(leather["supply"]) > 0                                   # listings grow in the synthetic rows
    assert r["Dreamfoil"]["verdict"] == HS.HOLD and r["Dreamfoil"]["call"] == HS.SELL_WEEKLY
    assert r["Dreamfoil"]["call_conf"] == "low"
    assert r["Oily Blackmouth"]["call"] == HS.HOLD                      # not a raid good: the rule's HOLD stands
    assert r["Thick Hide"]["call"] == HS.NO_EDGE and r["Thick Hide"]["conf"] == "-"
    assert r["Icecap"]["call"] == HS.NO_EDGE and r["Icecap"]["h_down"] == 1   # mixed evidence stays no edge
    assert [x["good"] for x in HS.falling(a)] == ["Rugged Leather"]
    # no opening inside the window: the raid herb's HOLD stands
    b = by_good(HS.assess(daily(), META, AS_OF, events=[], raid_ids={2, 4}))
    assert b["Dreamfoil"]["call"] == HS.HOLD


def test_valid_days_only():
    # Dec 18 seen 11 hours on every house, Dec 17 a thin listing of the leather: both left out of the window
    short = {h: frame(market(h), hours=lambda d: 11.0 if d == "2026-12-18" else 24.0,
                      obs=lambda d, i: 5 if (d, i) == ("2026-12-17", 1) else 24) for h in HS.HOUSES}
    a = HS.assess(short, META, AS_OF)
    assert a["last"] == "2026-12-19" and a["first"] == "2026-12-05" and a["n_days"] == HS.WINDOW_DAYS
    leather = by_good(a)["Rugged Leather"]
    assert leather["n_days"] == HS.WINDOW_DAYS - 1
    # as-of cuts the days; a house with too few days does not count
    cut = HS.assess(daily(), META, date(2026, 12, 1))
    assert cut["last"] == "2026-12-01" and cut["n_days"] == 6
    assert by_good(cut)["Rugged Leather"]["houses"] == 0 and by_good(cut)["Rugged Leather"]["call"] == HS.THIN


def test_lines():
    a = HS.assess(daily(), META, AS_OF, events=[RAIDS], raid_ids={2, 4})
    text = "\n".join(HS.lines(a))
    assert "**Sell each day you log in**: Rugged Leather" in text and "falling on 7 of 7 houses" in text
    assert "**Sell within the week**: Dreamfoil" in text and "span the Dec 9 raids" in text
    assert "**Hold**: Oily Blackmouth" in text
    assert "No edge on 2 more goods" in text
    assert HS.heading(a) == "## Sell or hold (house 114, 14 valid days, Dec 6 to Dec 19)"
    # many goods: at most MAX_LINES goods on lines of their own, the rest named
    many = {"rows": [dict(by_good(a)["Rugged Leather"], good=f"G{k}") for k in range(15)], "n_days": 14}
    out = HS.lines(many)
    assert sum(ln.startswith("- **") for ln in out) == HS.MAX_LINES
    assert out[-1].startswith("- Sell each day you log in too: G")
    assert HS.lines({"rows": [], "n_days": 0}) == ["- No valid market days to measure: unknown."]


def test_pennies_are_named_once_not_called():
    """Big calls only: a good with under PENNIES a unit a week at stake gets no line or callout of its own."""
    a = HS.assess(daily(), META, AS_OF, events=[RAIDS], raid_ids={2, 4})
    r = dict(by_good(a)["Rugged Leather"], good="Cheap Fish", price=50.0)
    assert HS.stake(r) > -HS.PENNIES
    out = HS.lines({"rows": [r], "n_days": 14})
    assert out == [f"- Pennies either way (under {HS.money(HS.PENNIES)} a unit a week): Cheap Fish."]
    assert HS.falling({"rows": [dict(r, h_fall10=7)]}) == []


def test_slope_t_separates_a_trend_from_noise():
    """Red team H2: a call needs the slope MIN_T standard errors from zero."""
    days = pd.date_range("2026-12-01", periods=14).strftime("%Y-%m-%d")
    trend = pd.DataFrame({"day": days, "min_med": [1000 * 0.98 ** k for k in range(14)]})
    trend["min_med"] *= [1.0, 1.01, 0.99] * 4 + [1.0, 1.01]
    assert HS.slope_t(trend) < -HS.MIN_T
    noise = pd.DataFrame({"day": days, "min_med": [1000, 1300, 800, 1250, 850, 1200, 900] * 2})
    assert abs(HS.slope_t(noise)) < HS.MIN_T
    assert math.isnan(HS.slope_t(trend.head(HS.MIN_DAYS - 1)))


def test_goods_follow_his_professions():
    """He dropped Herbalism on Dec 14: herbs are no longer read, and the page says so."""
    keep, dropped = HS.goods_for(["Enchanting", "Skinning", "Fishing", "Cooking"])
    assert "herb" not in keep and dropped == ["herb"] and set(keep) == {"leather", "fish"}
    assert HS.goods_for(None) == (dict(HS.GOODS), [])
    out = HS.lines({"rows": [{"call": HS.NO_EDGE, "good": "Thick Leather"}], "n_days": 14, "dropped": ["herb"]})
    assert "- Not read: herbs (no character has Herbalism any more)." in out
