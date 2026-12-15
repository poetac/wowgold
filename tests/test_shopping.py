"""Shopping lists: a list with a need-by date, priced today, the forecast's cheapest day, and the score of waiting."""

from __future__ import annotations

import json
from datetime import date, datetime, timezone
from types import SimpleNamespace

import pandas as pd
import pytest

import forecast_market as fm
from wowgold import configcheck, pipeline, shopping
from wowgold import plan as P
from wowgold.forecast import forecast_items
from wowgold.store import Store

TODAY = "2027-01-01"        # ten days ahead of the last day to buy (Jan 11) for a list needed by Jan 12
NEED = date(2027, 1, 12)
META = {1: {"name": "Mana Potion"}, 2: {"name": "Sage Tea"}, 3: {"name": "Dark Rune"}, 4: {"name": "Mana Oil"},
        5: {"name": "Fire Potion"}, 9: {"name": "Demon Rune"}}


class S(dict):
    def get(self, k, default=None):
        cur = self
        for part in k.split("."):
            if not isinstance(cur, dict) or part not in cur:
                return default
            cur = cur[part]
        return cur


def _settings(done=False):
    return S({"capital": {"reserve_goals": [{"id": "riding40", "name": "Apprentice Riding (level 40)", "gold": 90, "reserve": True,
                                             "done": done},
                                            {"id": "riding60", "name": "Epic riding", "gold": 1100, "reserve": True}],
                          "play_money": {"budget_gold": 5, "paused_until": "riding40"}}})


FREE = _settings(done=True)        # riding is bought: the lists may say "buy"


def _row(low, typ=None, d5=50, qty=500, usual=None, **more):
    return dict(min=low, mkt=typ or low, d5=d5, qty=qty, min_med_24h=usual or low, min_b50=usual or low, **more)


def _view(**rows):
    return pd.DataFrame.from_dict({int(k[1:]): v for k, v in rows.items()}, orient="index")


def _points(paths: dict[int, list[tuple[int, float]]]) -> pd.DataFrame:
    """Forecast points as forecast_items writes them: +Nd rows with a band, and an event's peak row to be ignored."""
    rows = [{"item": i, "label": f"+{h}d", "median": float(m), "p10": 0.8 * m, "p90": 1.5 * m} for i, p in paths.items() for h, m in p]
    rows += [{"item": i, "label": "raids-dec9-1d", "median": 1.0, "p10": 1.0, "p90": 1.0} for i in paths]
    return pd.DataFrame(rows)


def _falling(start, step, days=10):
    return [(h, start - step * h) for h in range(1, days + 1)]


def _list(lines, need_by=NEED, after=None, **kw):
    return dict({"id": "kit", "name": "Kit", "need_by": need_by, "after": after, "note": "", "skip_over": shopping.SKIP_OVER,
                 "lines": [dict({"group": "core", "need_by": None, "note": ""}, **ln) for ln in lines]}, **kw)


def _one(built):
    (lst,) = built["lists"]
    return lst


def _line(lst, name):
    return next(ln for ln in lst["lines"] if ln["name"] == name)


# ------------------------------------------------------------------------------------------------ the calls
def test_wait_when_a_later_day_is_forecast_cheaper():
    view = _view(i1=_row(1000))
    lst = _one(shopping.build([_list([{"name": "Mana Potion", "qty": 8}])], view, _points({1: _falling(1000, 20)}), TODAY, FREE, META))
    ln = _line(lst, "Mana Potion")
    assert (ln["call"], ln["say"]) == ("wait", "Wait until Jan 10")
    assert ln["item"] == 1 and (ln["low"], ln["each"], ln["cost"]) == (1000, 1000, 8000)
    assert ln["best"] == {"day": "2027-01-11", "each": 800, "lo": 640, "hi": 1200}     # the cheapest forecast day, with its band
    assert ln["until"] == "2027-01-10"                 # Jan 10 (820) is within 3% of the cheapest day
    assert ln["saving"] == 8 * (1000 - 800)
    # a forecast weeks out is said to the silver (6s 40c is "6s"); plan.json keeps the copper
    assert ln["why"] == "10s each today. The forecast says about 8s each on Jan 11 (likely 6s to 12s): 16s less for the 8."
    k = lst["kit"]
    assert (lst["call"], k["now"], k["best"], k["lo"], k["hi"], k["saving"]) == ("wait", 8000, 6400, 5120, 9600, 1600)
    assert (k["best_day"], k["window"], k["last"]) == ("2027-01-11", ["2027-01-10", "2027-01-11"], 6400)
    assert lst["text"]["headline"] == "Wait: buy between Jan 10 and Jan 11."
    assert "costs about 80s today" in lst["text"]["detail"] and "is Jan 11: about 64s (likely 51s to 96s), 16s less" in lst["text"]["detail"]
    assert (lst["need_by"], lst["last_day"], lst["days_left"], lst["blocked"]) == ("2027-01-12", "2027-01-11", 10, None)


def test_buy_now_when_today_is_at_or_under_the_cheapest_forecast():
    view = _view(i1=_row(1000))
    rising = [(h, 1000 + 10 * h) for h in range(1, 11)]
    lst = _one(shopping.build([_list([{"name": "Mana Potion", "qty": 8}])], view, _points({1: rising}), TODAY, FREE, META))
    ln = _line(lst, "Mana Potion")
    assert (ln["call"], ln["say"]) == ("buy", "Buy now") and "at or under the cheapest the forecast sees before Jan 12" in ln["why"]
    assert lst["call"] == "buy" and lst["text"]["headline"] == "Buy now: no day before Jan 12 is forecast cheaper."
    assert "cheap_now" not in lst and "cheap_now" not in ln


def test_a_spike_is_not_bought():
    """Today's lowest listing far above where it usually stands: not today, whatever the forecast says."""
    view = _view(i1=_row(1500, usual=1000), i2=_row(600, usual=300, reset_from=280.0, reset_age_h=2.0))
    rising = {1: [(h, 2000) for h in range(1, 11)], 2: [(h, 900) for h in range(1, 11)]}        # "buy now" but for the spike
    lists = [_list([{"name": "Mana Potion", "qty": 8}, {"name": "Sage Tea", "qty": 4}])]
    lst = _one(shopping.build(lists, view, _points(rising), TODAY, FREE, META))
    a, b = _line(lst, "Mana Potion"), _line(lst, "Sage Tea")
    assert (a["call"], a["say"], a["spike"]) == ("wait", "Not today: a spike", {"usual": 1000, "x": 1.5, "kind": None})
    assert "Today's lowest listing (15s) is 1.5x where it usually stands (10s): a spike. Not today." in a["why"]
    assert b["spike"] == {"usual": 280, "x": 2.14, "kind": "relist"} and "one seller bought the cheap ones" in b["why"]
    assert "Leave out Mana Potion, Sage Tea today: their prices are a spike." in lst["text"]["detail"]
    # 20% over the usual low is inside the owner's 25%: no spike; a list can set its own limit
    calm = _view(i1=_row(1200, usual=1000))
    assert "spike" not in _line(_one(shopping.build(lists, calm, _points(rising), TODAY, FREE, META)), "Mana Potion")
    strict = [_list([{"name": "Mana Potion", "qty": 8}], skip_over=0.1)]
    assert _line(_one(shopping.build(strict, calm, _points(rising), TODAY, FREE, META)), "Mana Potion")["call"] == "wait"
    # a relist that has stood most of a day has pulled the day's median up with it: the level before still counts
    old = _view(i1=_row(2000, usual=1900, reset_from=1000.0, reset_age_h=14.0))
    assert _line(_one(shopping.build(lists, old, _points(rising), TODAY, FREE, META)), "Mana Potion")["spike"]["usual"] == 1000


def test_the_need_by_date_is_here():
    """The last day to buy (the day before he needs it) and the day itself: buy, and skip what is a spike."""
    view = _view(i1=_row(1000), i2=_row(900, usual=300))
    lists = [_list([{"name": "Mana Potion", "qty": 8}, {"name": "Sage Tea", "qty": 4}])]
    for today in ("2027-01-11", "2027-01-12"):
        lst = _one(shopping.build(lists, view, _points({1: _falling(1000, 20), 2: _falling(900, 10)}), today, FREE, META))
        a, b = _line(lst, "Mana Potion"), _line(lst, "Sage Tea")
        assert (a["call"], a["say"], a["why"]) == ("buy", "Buy now", "You need it by Jan 12: buy it today.")
        assert "best" not in a and "saving" not in a           # no day is left to wait for
        assert (b["call"], b["say"]) == ("skip", "Skip it: a spike") and b["why"].endswith("Skip it this time rather than overpay.")
        assert lst["call"] == "buy" and lst["text"]["headline"] == "Buy now: you need it by Jan 12."
        assert "Leave out Sage Tea today: its price is a spike." in lst["text"]["detail"]


def test_not_on_the_house_and_names_that_match_nothing():
    view = _view(i1=_row(1000))
    lists = [_list([{"name": "Mana Potion", "qty": 8}, {"name": "Demon Rune", "qty": 2}, {"name": "Elixir of Nowhere", "qty": 1},
                    {"name": "Dark Rune", "qty": None, "group": "watch"}])]
    built = shopping.build(lists, view, _points({1: _falling(1000, 20)}), TODAY, FREE, META)
    lst = _one(built)
    known, unknown, watched = _line(lst, "Demon Rune"), _line(lst, "Elixir of Nowhere"), _line(lst, "Dark Rune")
    assert (known["item"], known["call"], known["say"], known["why"]) == (9, "missing", "Not listed yet",
                                                                     "No one has it on the auction house today.")
    assert (unknown["item"], unknown["call"], unknown["say"]) == (None, "missing", "Name not found") and "renamed" in unknown["why"]
    assert (watched["call"], watched["qty"], watched["kit"]) == ("missing", None, False)
    assert built["unresolved"] == ["Elixir of Nowhere"] == shopping.unresolved(lists, META)
    assert shopping.item_ids(lists, META) == {1, 3, 9}                 # followed by the hour, listed or not
    # what is missing counts in no total; the kit says how many lines it could not price
    assert (lst["kit"]["now"], lst["kit"]["lines"], lst["kit"]["priced"], lst["kit"]["missing"]) == (8000, 3, 1, 2)
    # nothing listed at all
    empty = _one(shopping.build(lists, _view(), None, TODAY, FREE, META))
    assert empty["call"] == "none" and empty["text"]["headline"] == "Nothing on this list is on the auction house yet."
    # a watched line that appears: priced and said so, counted in no total
    seen = _one(shopping.build(lists, _view(i1=_row(1000), i3=_row(1900)), _points({1: _falling(1000, 20)}), TODAY, FREE, META))
    w = _line(seen, "Dark Rune")
    assert (w["call"], w["say"], w["each"], w["cost"]) == ("listed", "Listed now", 1900, 0) and seen["kit"]["now"] == 8000
    assert [g["now"] for g in seen["groups"] if g["group"] == "watch"] == [0]


def test_goods_that_bind_when_picked_up_are_never_on_the_house():
    """Demonic Rune binds when picked up: the line says it never comes to the house, not "not listed yet"."""
    meta = {**META, 10: {"name": "Demonic Rune", "binding": "ON_ACQUIRE"}, 11: {"name": "Quest Thing", "binding": "QUEST"}}
    lists = [_list([{"name": "Mana Potion", "qty": 8}, {"name": "Demonic Rune", "qty": 4}, {"name": "Quest Thing", "qty": None}])]
    lst = _one(shopping.build(lists, _view(i1=_row(1000)), _points({1: _falling(1000, 20)}), TODAY, FREE, meta))
    rune, quest = _line(lst, "Demonic Rune"), _line(lst, "Quest Thing")
    assert (rune["call"], rune["say"], rune["why"]) == ("bound", "Never on the house",
                                                        "It binds when picked up, so no one can sell it on the auction house.")
    assert quest["call"] == "bound" and (lst["kit"]["missing"], lst["kit"]["now"]) == (1, 8000)
    # the house is read first: a listing wins over the item data's binding
    listed = _one(shopping.build(lists, _view(i1=_row(1000), i10=_row(5000)), _points({1: _falling(1000, 20)}), TODAY, FREE, meta))
    assert _line(listed, "Demonic Rune")["call"] == "wait" and _line(listed, "Demonic Rune")["each"] == 5000


def test_a_forecast_is_said_to_the_silver():
    assert [shopping._about(c) for c in (2378, 640, 99, 7, 149999, 0)] == ["24s", "6s", "99c", "7c", "15g", "0c"]
    assert shopping._about(-1288) == "-13s"


def test_a_date_that_has_passed():
    view = _view(i1=_row(1000), i5=_row(500))
    lists = [_list([{"name": "Mana Potion", "qty": 8}])]
    lst = _one(shopping.build(lists, view, _points({1: _falling(1000, 20)}), "2027-01-13", FREE, META))
    assert (lst["state"], lst["call"], lst["kit"]) == ("past", "past", None) and lst["text"]["headline"] == "Its date (Jan 12) has passed."
    assert (lst["lines"][0]["call"], lst["lines"][0]["say"]) == ("past", "Date passed") and "each" not in lst["lines"][0]
    # a line with a later date of its own keeps the list open: it is its own trip, with its own call
    later = [_list([{"name": "Mana Potion", "qty": 8}, {"name": "Fire Potion", "qty": 3, "group": "later", "need_by": date(2027, 1, 26)}])]
    lst = _one(shopping.build(later, view, _points({5: _falling(500, 10)}), "2027-01-13", FREE, META))
    fire = _line(lst, "Fire Potion")
    assert (lst["state"], lst["call"], lst["text"]["headline"]) == ("open", "own", "Each line here has its own date.")
    assert (fire["call"], fire["kit"], fire["need_by"], fire["last_day"]) == ("wait", False, "2027-01-26", "2027-01-25")
    assert _line(lst, "Mana Potion")["call"] == "past"


def test_mount_first_a_list_never_says_buy_while_its_goal_is_not_done():
    view = _view(i1=_row(1000), i2=_row(300))
    lists = [_list([{"name": "Mana Potion", "qty": 8}, {"name": "Sage Tea", "qty": 4}], after="riding40")]
    pts = _points({1: [(h, 1100) for h in range(1, 11)], 2: _falling(300, 5)})       # potion: buy now; tea: wait
    blocked = _one(shopping.build(lists, view, pts, TODAY, _settings(done=False), META))
    assert blocked["blocked"] == {"id": "riding40", "name": "Apprentice Riding (level 40)"}
    a, b = _line(blocked, "Mana Potion"), _line(blocked, "Sage Tea")
    assert (a["call"], a["say"], a["cheap_now"]) == ("wait", "Riding first", True) and a["why"].endswith("Riding comes first.")
    assert (b["call"], b["say"]) == ("wait", "Wait until Jan 10") and "cheap_now" not in b
    assert all(ln["call"] != "buy" for ln in blocked["lines"]) and blocked["call"] == "wait"
    assert blocked["text"]["headline"] == "Riding comes first: buy nothing from this list yet."
    assert "costs about 92s today" in blocked["text"]["detail"]            # what it costs and when it is cheap, still said
    # the need-by date is here and riding is not bought: still no "buy"
    late = _one(shopping.build(lists, view, pts, "2027-01-11", _settings(done=False), META))
    assert late["call"] == "wait" and late["cheap_now"] is True and all(ln["call"] == "wait" for ln in late["lines"])
    assert late["text"]["headline"] == "Riding comes first. You need this by Jan 12."
    # one message on the last day: never "buy it today" beside "riding comes first"
    assert {ln["why"] for ln in late["lines"]} == {"You need it by Jan 12, and riding comes first."}
    # riding bought: the same list says what the forecast says
    free = _one(shopping.build(lists, view, pts, TODAY, _settings(done=True), META))
    assert free["blocked"] is None and _line(free, "Mana Potion")["call"] == "buy" and "cheap_now" not in free
    # no `after`: the goal the War Chest waits for. A goal the settings don't know blocks too (the safe side).
    assert shopping.waits_for({"after": None}, _settings(done=False))["id"] == "riding40"
    assert shopping.waits_for({"after": None}, _settings(done=True)) is None
    assert shopping.waits_for({"after": "riding60"}, _settings(done=True)) == {"id": "riding60", "name": "Epic riding"}
    assert shopping.waits_for({"after": "typo"}, _settings(done=True)) == {"id": "typo", "name": "typo"}
    assert shopping.waits_for({"after": None}, S({})) is None and shopping.waits_for({"after": None}, None) is None


def test_the_kit_is_one_trip_on_the_day_its_sum_is_cheapest():
    """Two lines whose own cheapest days differ: the kit's day is where their sum is lowest, and group totals and
    each line's price on that day (`trip`) add up to it."""
    view = _view(i1=_row(1000), i2=_row(200), i5=_row(500))
    a = [(h, 1000 - 40 * h if h <= 5 else 800) for h in range(1, 11)]
    b = [(h, 200 if h <= 5 else 200 + 40 * (h - 5)) for h in range(1, 11)]
    lists = [_list([{"name": "Mana Potion", "qty": 2}, {"name": "Sage Tea", "qty": 2, "group": "extra"},
                    {"name": "Fire Potion", "qty": 3, "group": "later", "need_by": date(2027, 1, 26)}])]
    lst = _one(shopping.build(lists, view, _points({1: a, 2: b, 5: _falling(500, 10, 24)}), TODAY, FREE, META))
    k = lst["kit"]
    assert (k["best_day"], k["best"], k["now"], k["saving"], k["window"]) == ("2027-01-06", 2000, 2400, 400, ["2027-01-06", "2027-01-06"])
    assert lst["text"]["headline"] == "Wait: buy on Jan 6."
    assert _line(lst, "Sage Tea")["best"]["day"] == "2027-01-02" and _line(lst, "Sage Tea")["trip"] == {"day": "2027-01-06", "each": 200, "lo": 160, "hi": 300}
    assert k["weeks"] == [["2027-01-04", 2160, 1728, 3240], ["2027-01-11", 2400, 1920, 3600]]      # a week at a time, back from the last day
    groups = {g["group"]: g for g in lst["groups"]}
    assert (groups["core"]["now"], groups["core"]["best"], groups["extra"]["now"], groups["extra"]["best"]) == (2000, 1600, 400, 400)
    assert groups["core"]["best"] + groups["extra"]["best"] == k["best"] and groups["core"]["lo"] + groups["extra"]["lo"] == k["lo"]
    assert (groups["core"]["day"], groups["extra"]["day"], groups["later"]["day"]) == ("2027-01-06", "2027-01-06", "2027-01-25")
    # the later line is its own trip: its own date, its own cheapest day, in no kit total
    fire = _line(lst, "Fire Potion")
    assert (fire["kit"], fire["best"]["day"], fire["best"]["each"], groups["later"]["best"]) == (False, "2027-01-25", 260, 780)
    assert "core 20s, extras 4s" in lst["text"]["detail"]
    assert all("path" not in ln for ln in lst["lines"])               # the day-by-day rows stay out of plan.json


def test_what_he_holds_is_taken_off_and_a_thin_house_is_said():
    view = _view(i1=_row(1000, qty=3), i2=_row(300))
    lists = [_list([{"name": "Mana Potion", "qty": 8}, {"name": "Sage Tea", "qty": 4}])]
    lst = _one(shopping.build(lists, view, _points({1: _falling(1000, 20), 2: _falling(300, 5)}), TODAY, FREE, META, held={1: 3, 2: 9}))
    a, b = _line(lst, "Mana Potion"), _line(lst, "Sage Tea")
    assert (a["have"], a["buy"], a["cost"], a["saving"]) == (3, 5, 5000, 1000) and "You hold 3 of 8." in a["why"]
    assert a["thin"] is True and "Only 3 listed: fewer than you need." in a["why"]
    assert (b["call"], b["say"], b["have"], b["buy"], b["cost"]) == ("have", "You have it", 4, 0, 0)
    assert (lst["kit"]["now"], lst["kit"]["have"]) == (5000, 1)
    full = _one(shopping.build(lists, view, None, TODAY, FREE, META, held={1: 8, 2: 4}))
    assert full["call"] == "have" and full["text"]["headline"] == "You hold everything on this list."


def test_one_stray_cheap_unit_does_not_price_eight():
    r = pd.Series(_row(500, typ=1000, d5=1, qty=400))
    assert shopping.price_now(r, 8) == {"low": 500, "typical": 1000, "each": 938, "listed": 400}     # one at 5s, seven at 10s
    assert shopping.price_now(r, 1)["each"] == 500
    assert shopping.price_now(pd.Series(_row(990, typ=1000, d5=200)), 8)["each"] == 990
    # no count of units at the low: a lowest listing far under the typical price is taken for a one-off
    assert shopping.price_now(pd.Series({"min": 500, "mkt": 1000}), 8)["each"] == 1000
    assert shopping.price_now(pd.Series({"min": 900, "mkt": 1000}), 8)["each"] == 900
    assert shopping.price_now(pd.Series({"min": float("nan"), "mkt": float("nan")}), 8) is None
    assert shopping.price_now(pd.Series({"min": float("nan"), "mkt": 700.0, "qty": float("nan")}), 2) == {
        "low": 700, "typical": 700, "each": 700, "listed": None}


def test_no_forecast_and_the_points_that_count():
    view = _view(i1=_row(1000))
    lst = _one(shopping.build([_list([{"name": "Mana Potion", "qty": 8}])], view, None, TODAY, FREE, META))
    ln = lst["lines"][0]
    assert (ln["call"], ln["say"]) == ("wait", "Wait") and "No forecast" in ln["why"] and "best" not in ln
    assert lst["text"]["headline"] == "No forecast this run: prices only." and "best" not in lst["kit"]
    pts = _points({1: _falling(1000, 20, 30)})
    paths = shopping.paths_from(pts)
    assert [p[0] for p in paths[1]] == list(range(1, 31)) and paths[1][0] == (1, 980, 784, 1470)      # the event's peak row is left out
    assert shopping.paths_from(None) == {} and shopping.paths_from(pd.DataFrame()) == {}
    # only days up to the last day to buy count, however far the points go
    assert _one(shopping.build([_list([{"name": "Mana Potion", "qty": 8}])], view, pts, TODAY, FREE, META))["kit"]["best_day"] == "2027-01-11"
    lists = [_list([{"name": "Mana Potion", "qty": 8}, {"name": "Fire Potion", "qty": 3, "need_by": date(2027, 1, 26)}])]
    assert shopping.horizon(lists, date(2027, 1, 1)) == 24             # to the last buy day of the furthest line
    assert shopping.horizon(lists, date(2027, 2, 1)) == 0 and shopping.horizon([], date(2027, 1, 1)) == 0
    assert shopping.horizon([_list([{"name": "Mana Potion", "qty": 8}], need_by=date(2028, 1, 1))], date(2027, 1, 1)) == shopping.MAX_DAYS


def test_the_built_lists_are_plain_json():
    view = _view(i1=_row(1000, d5=float("nan"), qty=float("nan"), usual=float("nan")), i2=_row(300))
    lists = [_list([{"name": "Mana Potion", "qty": 8}, {"name": "Sage Tea", "qty": 4}, {"name": "Elixir of Nowhere", "qty": 1}],
                   after="riding40")]
    pts = _points({1: _falling(1000, 20), 2: _falling(300, 5)})
    pts.loc[pts["label"] == "+3d", ["p10", "p90"]] = float("nan")       # a point without a band is its own band
    for today in (TODAY, "2027-01-11", "2027-02-01"):
        for st in (_settings(False), FREE):
            json.dumps(shopping.build(lists, view, pts, today, st, META), allow_nan=False)


# ------------------------------------------------------------------------------------------------ the config file
GOOD = """
lists:
  - id: raid-week-1
    name: First raid week
    need_by: 2027-01-12
    after: riding40
    note: Two nights
    lines:
      - {item: Mana Potion, qty: 8, group: core, note: 4 a night}
      - {item: Sage Tea, qty: 4}
      - {item: Fire Potion, qty: 3, group: Later, need_by: 2027-01-26}
      - {item: Dark Rune, group: watch}
      - {item: Mana Oil, qty: 2, need_by: 2027-01-12}
"""
BAD = """
lists:
  - name: Bad one
    need_by: soon
    after: riding99
    skip_over: 9
    lines:
      - {item: Mana Potion, qty: 0}
      - {item: Sage Tea, qty: 2}
      - {item: sage tea, qty: 3}
      - {qty: 2}
      - {item: Dark Rune, qty: 1.5, need_by: later, group: 3}
  - name: Bad one
    need_by: 2027-01-12
  - need_by: 2027-01-12
  - name: Kept
    need_by: 2027-01-12
    lines:
      - {item: Mana Potion, qty: true}
      - {item: Sage Tea, qty: 2}
      - {item: Sage Tea, qty: 5}
"""


def test_the_config_file_loads_and_is_checked(tmp_path):
    from wowgold.config import load_yaml

    good, bad = tmp_path / "shopping.yaml", tmp_path / "bad.yaml"
    good.write_text(GOOD, encoding="utf-8")
    bad.write_text(BAD, encoding="utf-8")
    (lst,) = shopping.load(good)
    assert (lst["id"], lst["name"], lst["need_by"], lst["after"], lst["note"], lst["skip_over"]) == (
        "raid-week-1", "First raid week", NEED, "riding40", "Two nights", 0.25)
    assert [(ln["name"], ln["qty"], ln["group"], ln["need_by"]) for ln in lst["lines"]] == [
        ("Mana Potion", 8, "core", None), ("Sage Tea", 4, "core", None), ("Fire Potion", 3, "later", date(2027, 1, 26)),
        ("Dark Rune", None, "watch", None), ("Mana Oil", 2, "core", None)]       # the list's own date written again is no own date
    goals = {"riding40", "riding60"}
    assert configcheck.shopping_errors(load_yaml(good), goals) == []
    errs = configcheck.shopping_errors(load_yaml(bad), goals)
    for part in ("lists[0] (Bad one): need_by must be a date", "after must be a goal in settings capital.reserve_goals (riding40, riding60)",
                 "skip_over is a fraction", "Mana Potion: qty must be a whole number of 1 or more, not 0", "sage tea: listed twice",
                 "lines[3] needs an item name", "Dark Rune: qty must be a whole number of 1 or more, not 1.5",
                 "Dark Rune: need_by must be a date", "Dark Rune: group must be a word", "lists[1] (Bad one): the id 'bad-one' is used twice",
                 "lists[1] (Bad one): needs lines", "lists[2] needs a name", "Mana Potion: qty must be a whole number of 1 or more, not True",
                 "lists[3] (Kept): Sage Tea: listed twice"):
        assert any(part in e for e in errs), part
    assert len(errs) == 14
    # what the check reports is left out, and the rest still loads: a bad line never costs the run
    (kept,) = shopping.load(bad)
    assert kept["id"] == "kept" and [(ln["name"], ln["qty"]) for ln in kept["lines"]] == [("Sage Tea", 2)]
    assert shopping.load(tmp_path / "none.yaml") == []
    for raw, said in (({"lists": "x"}, "lists must be a list"), ([1], "not a mapping")):
        assert said in configcheck.shopping_errors(raw)[0]
    assert configcheck.shopping_errors(None) == [] == configcheck.shopping_errors({})
    assert configcheck.shopping_errors(load_yaml(good), None) == []       # settings unreadable: `after` is not judged


def test_a_name_that_matches_no_item_is_a_note_never_an_error(tmp_path):
    from wowgold.config import Paths

    repo = tmp_path / "repo"
    (repo / "config").mkdir(parents=True)
    (repo / "config" / "shopping.yaml").write_text(GOOD.replace("Mana Oil", "Brilliant Wizard Oyl"), encoding="utf-8")
    (repo / "config" / "settings.yaml").write_text(
        "capital:\n  reserve_goals:\n    - {id: riding40, name: Riding, gold: 90, reserve: true}\n", encoding="utf-8")
    paths = Paths(repo=repo, data=tmp_path / "data", cache=tmp_path / "cache", site_out=tmp_path / "site")
    assert configcheck.notes(paths) == [] and not (tmp_path / "data").exists()      # no item table at hand: nothing to say
    assert not [e for e in configcheck.check(paths) if "shopping" in e]
    store = Store(paths.data, paths.cache)
    store.add_items_meta([{"id": i, "name": m["name"]} for i, m in META.items()])
    (note,) = configcheck.notes(paths)
    assert "no item is called 'Brilliant Wizard Oyl'" in note
    assert not [e for e in configcheck.check(paths) if "shopping" in e]            # the check itself still passes
    (repo / "config" / "shopping.yaml").write_text("lists: [", encoding="utf-8")   # a file that does not parse
    assert any(e.startswith("config/shopping.yaml:") for e in configcheck.check(paths)) and configcheck.notes(paths) == []


def test_the_repo_list_passes_the_check():
    from wowgold.config import Paths, Settings, load_yaml

    paths = Paths()
    goals = {g["id"] for g in Settings.load(paths).get("capital.reserve_goals", [])}
    assert configcheck.shopping_errors(load_yaml(paths.config / "shopping.yaml", {}), goals) == []


# ------------------------------------------------------------------------------------------------ keeping score
def _day_built(today, price, path, settings=FREE, qty=8):
    view = _view(i1=_row(price), i2=_row(300))
    lists = [_list([{"name": "Mana Potion", "qty": qty}, {"name": "Sage Tea", "qty": 4, "group": "later", "need_by": date(2027, 1, 26)}],
                   after="riding40")]
    return shopping.build(lists, view, _points({1: path, 2: _falling(300, 2, 24)}), today, settings, META, held={1: 3})


def _made(day):
    return datetime.fromisoformat(day + "T18:00:00").replace(tzinfo=timezone.utc)


def test_the_log_has_one_row_per_list_per_market_day(tmp_path):
    store = Store(tmp_path / "data", tmp_path / "cache")
    built = _day_built(TODAY, 1000, _falling(1000, 20))
    assert shopping.log_rows(store, built, _made(TODAY)) == 1
    assert shopping.log_rows(store, built, _made(TODAY)) == 0              # a second run of the day adds nothing
    (row,) = store.read_jsonl("learn/shopping/2027-01.jsonl")
    assert (row["day"], row["list"], row["call"], row["blocked"], row["need_by"], row["last_day"]) == (
        TODAY, "kit", "wait", None, "2027-01-12", "2027-01-11")
    # the list's full quantities, whatever he holds (3 of the 8), so days compare
    assert (row["now"], row["best_day"], row["best"], row["lo"], row["hi"], row["last"], row["window"]) == (
        8000, "2027-01-11", 6400, 5120, 9600, 6400, ["2027-01-10", "2027-01-11"])
    potion, tea = row["lines"]
    assert potion == {"item": 1, "name": "Mana Potion", "qty": 8, "group": "core", "kit": True, "low": 1000, "typ": 1000, "each": 1000,
                      "call": "wait", "best_day": "2027-01-11", "best": 800, "lo": 640, "hi": 1200}
    assert (tea["kit"], tea["best_day"]) == (False, "2027-01-25")         # a line with its own date is logged, in no kit cost
    # a list held back by riding logs the forecast's own call, and that it was held back
    shopping.log_rows(store, _day_built("2027-01-02", 1000, [(h, 1100) for h in range(1, 10)], _settings(False)), _made("2027-01-02"))
    rows = shopping.read_log(store)
    assert [(r["day"], r["call"], r["blocked"]) for r in rows] == [(TODAY, "wait", None), ("2027-01-02", "buy", "riding40")]
    assert rows[1]["lines"][0]["call"] == "buy"                            # the line too: the forecast's call, not riding's
    # nothing priced, a date that has passed: no row
    nothing = shopping.build([_list([{"name": "Demon Rune", "qty": 2}])], _view(), None, "2027-01-03", FREE, META)
    past = _day_built("2027-02-01", 1000, _falling(1000, 20))
    assert shopping.log_rows(store, nothing, _made("2027-01-03")) == 0 == shopping.log_rows(store, past, _made("2027-02-01"))
    # the kit's date has passed, a line with its own later date has not: that line is still logged, with no kit cost
    assert shopping.log_rows(store, _day_built("2027-01-13", 1000, _falling(1000, 20)), _made("2027-01-13")) == 1
    (own,) = [r for r in shopping.read_log(store) if r["day"] == "2027-01-13"]
    assert "now" not in own and [ln["name"] for ln in own["lines"]] == ["Sage Tea"] and own["call"] == "own"
    # a union merge of two runs' appends leaves a day twice: the reader keeps the first
    store.append_jsonl("learn/shopping/2027-01.jsonl", [dict(row, now=1)])
    assert [r["now"] for r in shopping.read_log(store) if r["day"] == TODAY] == [8000]
    json.dumps(shopping.read_log(store), allow_nan=False)


def test_the_score_says_how_waiting_did(tmp_path):
    store = Store(tmp_path / "data", tmp_path / "cache")
    shopping.log_rows(store, _day_built(TODAY, 1000, _falling(1000, 20)), _made(TODAY))
    assert shopping.score(shopping.read_log(store), "kit") is None        # one day: nothing to say yet
    shopping.log_rows(store, _day_built("2027-01-02", 950, _falling(950, 15, 9)), _made("2027-01-02"))
    sc = shopping.score(shopping.read_log(store), "kit")
    assert sc["so_far"] == {"since": TODAY, "day": "2027-01-02", "then": 8000, "now": 7600, "saved": 400} and "due" not in sc
    assert sc["text"] == "Since Jan 1 the same goods went from 80s to 76s: waiting has saved 4s so far."
    assert shopping.score(shopping.read_log(store), "another") is None
    # the day both calls pointed at comes (Jan 11): each is scored on what the same goods cost that day
    shopping.log_rows(store, _day_built("2027-01-11", 820, []), _made("2027-01-11"))
    sc = shopping.score(shopping.read_log(store), "kit")
    assert sc["due"] == {"calls": 2, "paid": 2, "saved": 1240, "since": TODAY, "days": ["2027-01-11"]} and sc["logged"] == 3
    assert sc["text"] == "It said wait on 2 days: by Jan 11 the same goods cost less on 2 of them, 12s 40c less on average."


def test_the_score_is_honest_when_waiting_cost(tmp_path):
    store = Store(tmp_path / "data", tmp_path / "cache")
    shopping.log_rows(store, _day_built(TODAY, 1000, _falling(1000, 20, 3), qty=8), _made(TODAY))      # points at Jan 4
    shopping.log_rows(store, _day_built("2027-01-02", 1100, [(1, 1200)]), _made("2027-01-02"))          # said buy: not a wait call
    sc = shopping.score(shopping.read_log(store), "kit")
    assert sc["text"] == "Since Jan 1 the same goods went from 80s to 88s: waiting has cost 8s so far."
    # no run on Jan 4: the first logged day after it stands in, up to three days late
    shopping.log_rows(store, _day_built("2027-01-06", 1150, [(1, 1200)]), _made("2027-01-06"))
    sc = shopping.score(shopping.read_log(store), "kit")
    assert sc["due"] == {"calls": 1, "paid": 0, "saved": -1200, "since": TODAY, "days": ["2027-01-06"]}
    assert sc["text"] == "It said wait on Jan 1: by Jan 6 the same goods cost 12s more."
    # a call whose day has no logged day within reach is left unscored rather than guessed
    late = Store(tmp_path / "d2", tmp_path / "c2")
    shopping.log_rows(late, _day_built(TODAY, 1000, _falling(1000, 20, 3)), _made(TODAY))
    shopping.log_rows(late, _day_built("2027-01-09", 900, [(1, 880), (2, 870)]), _made("2027-01-09"))
    assert "due" not in shopping.score(shopping.read_log(late), "kit")


def test_learn_shopping_logs_scores_and_never_raises(tmp_path):
    store = Store(tmp_path / "data", tmp_path / "cache")
    shopping.log_rows(store, _day_built(TODAY, 1000, _falling(1000, 20)), _made(TODAY))
    built = _day_built("2027-01-02", 950, _falling(950, 15, 9))
    ctx = SimpleNamespace(plan={"shopping": built}, store=store, now=_made("2027-01-02"), health={})
    pipeline.learn_shopping(ctx)
    assert ctx.health["shopping"]["logged"] == 1 and built["lists"][0]["score"]["so_far"]["saved"] == 400
    pipeline.learn_shopping(ctx)
    assert ctx.health["shopping"]["logged"] == 0 and len(shopping.read_log(store)) == 2
    for plan in ({}, {"shopping": None}, {"shopping": {"lists": []}}):          # no lists: nothing to do, no file
        quiet = SimpleNamespace(plan=plan, store=Store(tmp_path / "d3", tmp_path / "c3"), now=_made(TODAY), health={})
        pipeline.learn_shopping(quiet)
        assert quiet.health == {} and not (tmp_path / "d3" / "learn").exists()
    broken = SimpleNamespace(plan={"shopping": {"day": TODAY, "lists": [{"state": "open"}]}}, store=store, now=_made(TODAY), health={})
    pipeline.learn_shopping(broken)                                            # a malformed plan: a warning, no exception
    assert broken.health["warnings"] == ["shopping log: KeyError"]


# ------------------------------------------------------------------------------------------------ the forecast, by the day
@pytest.mark.parametrize("model", ["legacy", "v2"])
def test_the_day_by_day_forecast_of_a_few_items_is_the_full_forecast(model, monkeypatch):
    """`only` and a kept `fit`: the same numbers as a call for every item, without fitting the level model again."""
    from wowgold import levelmodel

    h, v, now = fm.market()
    args = (fm.calendar(), fm.priors(), now, fm.LAUNCH, -0.02)
    fit: dict = {}
    _, full = forecast_items(v, h, *args, horizons=(1, 3, 7, 14, 30), model=model, recurring=True, fit=fit)
    fits = []
    real = levelmodel.fit
    monkeypatch.setattr(levelmodel, "fit", lambda *a, **k: fits.append(1) or real(*a, **k))
    few_ids = {6049, 13446}
    _, few = forecast_items(v, h, *args, horizons=tuple(range(1, 31)), model=model, recurring=True, only=few_ids, fit=fit)
    assert set(few["item"]) == few_ids and not fits
    labels = ["+1d", "+3d", "+7d", "+14d", "+30d"]
    cols = ["median", "p10", "p90"]
    a = few[few["label"].isin(labels)].set_index(["item", "label"])[cols].sort_index()
    b = full[full["item"].isin(few_ids) & full["label"].isin(labels)].set_index(["item", "label"])[cols].sort_index()
    assert len(a) == 10 and a.equals(b)
    assert sorted(shopping.paths_from(few)) == [6049, 13446] and len(shopping.paths_from(few)[6049]) == 30
    if model == "v2":
        assert fit.get("level_model") is not None
        forecast_items(v, h.iloc[:-50], *args, model=model, recurring=True, only=few_ids, fit=fit)      # other rows: fitted again
        assert fits == [1]
    # the pipeline's helper: the forecast step's own call, asked again
    ctx = SimpleNamespace(view=v, hourly=h, calendar=fm.calendar(), priors=fm.priors(), now=now,
                          fc_call={"kw": {"recurring": True}, "drift": -0.02, "model": model, "fit": {}})
    monkeypatch.setattr(pipeline, "LAUNCH", fm.LAUNCH)
    pts = pipeline.shopping_points(ctx, few_ids, 30)
    c = pts[pts["label"].isin(labels)].set_index(["item", "label"])[cols].sort_index()
    assert c.equals(b)
    assert pipeline.shopping_points(ctx, set(), 30).empty and pipeline.shopping_points(ctx, few_ids, 0).empty
    ctx.fc_call = None                                  # the forecast step failed: no path, the lists still price today
    assert pipeline.shopping_points(ctx, few_ids, 30).empty


# ------------------------------------------------------------------------------------------------ the whole run
SELFTEST_LIST = [{"id": "sim-kit", "name": "Simulated kit zq", "need_by": date(2026, 12, 20), "after": None, "note": "", "skip_over": 0.25,
                  "lines": [{"name": "Fire Protection Potion", "qty": 5, "group": "core", "need_by": None, "note": ""},
                            {"name": "Major Healing Potion", "qty": 4, "group": "core", "need_by": None, "note": ""},
                            {"name": "Swiftness Potion", "qty": 30, "group": "extra", "need_by": None, "note": ""},
                            {"name": "Small Flame Sac", "qty": 50, "group": "extra", "need_by": None, "note": ""},
                            {"name": "Runecloth", "qty": 20, "group": "later", "need_by": date(2026, 12, 28), "note": ""},
                            {"name": "Elixir of Nowhere", "qty": 1, "group": "core", "need_by": None, "note": ""},
                            {"name": "Arcanite Bar", "qty": None, "group": "watch", "need_by": None, "note": ""}]}]


def test_the_run_prices_the_lists_and_keeps_them_off_every_other_surface(monkeypatch):
    """The selftest's market with a list of its goods: the step prices and calls every line from the run's own
    forecast, the learn step logs it, plan.json carries it, and nothing of it reaches the next 10 minutes, the
    brief, the wagers or the addon's data."""
    seen = {}
    real_build = pipeline.build_site

    def build_site(ctx):
        pipeline.learn_shopping(ctx)              # the learn step's part (the selftest runs analyze and build_site)
        real_build(ctx)
        seen["ctx"] = ctx
        seen["plan"] = json.loads((ctx.paths.site_out / "data" / "plan.json").read_text(encoding="utf-8"))
        seen["lua"] = (ctx.paths.site_out / "addon" / "WowGold_Data.lua").read_text(encoding="utf-8")
        seen["log"] = shopping.read_log(ctx.store)

    monkeypatch.setattr(shopping, "load", lambda path: SELFTEST_LIST)
    monkeypatch.setattr(pipeline, "build_site", build_site)
    for k in ("WOWGOLD_DATA", "WOWGOLD_CACHE", "WOWGOLD_SITE_OUT", "WOWGOLD_KEEP_SELFTEST"):
        monkeypatch.delenv(k, raising=False)          # main() sets them; monkeypatch puts them back
    from wowgold.selftest import main
    assert main() == 0
    ctx, plan = seen["ctx"], seen["plan"]
    assert ctx.health["steps"]["shopping"]["ok"] and not ctx.health["errors"]
    hs = ctx.health["shopping"]
    assert (hs["lists"], hs["lines"], hs["unresolved"], hs["logged"]) == (1, 7, 1, 1) and hs["forecast_points"] > 0
    (lst,) = plan["shopping"]["lists"]
    assert plan["shopping"]["day"] == "2026-12-05" and plan["shopping"]["unresolved"] == ["Elixir of Nowhere"]
    by = {ln["name"]: ln for ln in lst["lines"]}
    for name in ("Fire Protection Potion", "Major Healing Potion", "Runecloth"):
        ln = by[name]
        assert ln["each"] > 0 and ln["best"]["lo"] <= ln["best"]["each"] <= ln["best"]["hi"] and ln["call"] in ("wait", "buy")
    assert by["Fire Protection Potion"]["best"]["day"] <= "2026-12-19" < by["Runecloth"]["need_by"]
    assert (by["Swiftness Potion"]["have"], by["Swiftness Potion"]["buy"]) == (20, 10)        # the fake sync's bags
    assert by["Small Flame Sac"]["call"] == "have" and by["Elixir of Nowhere"]["call"] == "missing"
    assert by["Arcanite Bar"]["call"] == "listed" and lst["kit"]["now"] > 0 and lst["kit"]["best_day"] <= "2026-12-19"
    # mount first, with the repo's own settings: while the War Chest waits for a goal, nothing here says buy
    paused = ((ctx.plan.get("capital") or {}).get("play_money") or {}).get("paused")
    assert bool(lst["blocked"]) == bool(paused)
    if lst["blocked"]:
        assert lst["call"] != "buy" and all(ln["call"] != "buy" for ln in lst["lines"])
    # scored: one row for the market day
    assert [(r["list"], r["day"]) for r in seen["log"]] == [("sim-kit", "2026-12-05")]
    # never a wager, never in the 10 minutes, the brief or the game
    rest = {k: v for k, v in ctx.plan.items() if k != "shopping"}
    assert "Simulated kit zq" not in json.dumps(rest, default=str)
    assert "Simulated kit zq" not in json.dumps(P.discord_brief(ctx.plan), default=str) and "Simulated kit zq" not in seen["lua"]
    assert "shopping" not in seen["lua"].lower()
    assert not any(b.get("item") == 6049 and "kit" in str(b).lower() for b in ctx.plan.get("buy") or [])


def test_keeps_names_what_an_open_list_still_buys():
    lists = [{"id": "a", "name": "Raid", "need_by": NEED, "after": "riding40", "lines": [
                 {"name": "Mana Potion", "qty": 8}, {"name": "Dark Rune", "qty": None}]},
             {"id": "b", "name": "Old", "need_by": date(2026, 11, 1), "after": None, "lines": [{"name": "Sage Tea", "qty": 2}]}]
    today = date.fromisoformat(TODAY)
    assert shopping.keeps(lists, META, today, _settings(done=False)) == {}          # the goal it waits for is open
    got = shopping.keeps(lists, META, today, FREE)
    assert got == {1: {"qty": 8, "list": "Raid"}, 3: {"qty": None, "list": "Raid"}}  # a list long past its date drops out
