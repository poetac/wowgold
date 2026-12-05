"""The other houses' price beside every item (research H7): the gap, the words, and the owner's sell switch."""

from __future__ import annotations

import math
from datetime import datetime, timedelta, timezone

import pandas as pd

from wowgold import crosshouse as X
from wowgold import plan as P

END = pd.Timestamp("2026-12-05T16:04Z")


def _rows(prices: dict[int, float], n=20, qty=100, hours=6):
    out = []
    for k in range(hours):
        ts = END - pd.Timedelta(hours=k)
        for item, p in prices.items():
            out.append({"ts": ts, "item": item, "mkt": p, "n": n, "qty": qty})
    return pd.DataFrame(out)


def test_the_gap_takes_out_the_house_level_and_needs_three_other_houses():
    # house 114 is 10% dearer across the board, and item 3 is half its usual price on top of that
    own = _rows({1: 110.0, 2: 220.0, 3: 165.0, 4: 440.0})
    others = {h: _rows({1: 100.0, 2: 200.0, 3: 300.0, 4: 400.0}) for h in (111, 113, 116)}
    v = X.peer_view(own, others, END)
    assert set(v.index) == {1, 2, 3, 4}
    assert abs(v.loc[1, "peer_gap"]) < 1e-3                     # 10% dearer like the rest of the house: not out of line
    assert math.isclose(v.loc[3, "peer_gap"], math.log(0.5), abs_tol=1e-3)
    assert v.loc[3, "peer_mkt"] == 300 and v.loc[3, "peer_houses"] == 3
    assert X.peer_view(own, {h: others[h] for h in (111, 113)}, END).empty     # two other houses are not enough


def test_thin_goods_and_old_hours_are_left_out():
    own = pd.concat([_rows({1: 100.0}), _rows({2: 50.0}, n=3)])         # item 2 has 3 listings here
    others = {h: _rows({1: 100.0, 2: 100.0}) for h in (111, 113, 116, 120)}
    assert list(X.peer_view(own, others, END).index) == [1]
    later = END + timedelta(hours=12)                                    # nothing in the last 6 hours
    assert X.peer_view(own, others, later).empty


def test_attach_and_words():
    view = pd.DataFrame({"mkt": [100, 200]}, index=[1, 2])
    peers = pd.DataFrame({"peer_mkt": [150.0], "peer_houses": [6], "peer_gap": [-0.4]}, index=[1])
    v = X.attach(view, peers)
    assert v.loc[1, "peer_gap"] == -0.4 and pd.isna(v.loc[2, "peer_gap"])
    assert X.gap_words(-0.1) is None and X.gap_words(float("nan")) is None and X.gap_words(None) is None
    w = X.gap_words(-0.4, 6)
    assert w.startswith("Here it is 33% under the other 6 houses") and "31%" in w and "39%" in w
    assert "over" in X.gap_words(0.3)


def test_the_switch_is_off_by_default_and_never_waits_while_saving():
    assert X.sell_call(-0.5, False, False) is None
    assert X.sell_call(-0.5, True, True) is None                       # saving for riding: sell, don't wait
    assert X.sell_call(-0.5, True, False) == "wait"
    assert X.sell_call(0.25, True, True) == "sell"
    assert X.sell_call(0.1, True, False) is None


class S(dict):
    def get(self, k, default=None):
        cur = self
        for part in k.split("."):
            if not isinstance(cur, dict) or part not in cur:
                return default
            cur = cur[part]
        return cur


NOW = datetime(2026, 12, 5, 16, 0, tzinfo=timezone.utc)


def _plan(selling=None, saving=True, band_pos=0.6):
    goals = [{"id": "riding40", "name": "Riding", "gold": 90, "reserve": True, "done": not saving}]
    st = S({"game": {"fees": {"faction_cut": 0.05}}, "capital": {"reserve_goals": goals},
            "selling": selling or {}})
    view = pd.DataFrame.from_dict({
        8173: dict(name="Thick Armor Kit", min=1486, mkt=1490, b25=1400, band_pos=band_pos, sold_day_lo=5.0,
                   vendor_sell=100, vendor_buy=float("nan"), peer_mkt=2300.0, peer_houses=6, peer_gap=-0.43)}, orient="index")
    pf = {"gold": 10000, "positions": [{"item": 8173, "name": "Thick Armor Kit", "qty": 20}]}
    return P.build_plan(st, NOW, view, pd.DataFrame(), pf, [], [], [], [], [], [], [], NOW, meta={8173: {"class_id": 0}}, level=39)


def test_a_sell_line_says_the_gap_and_the_switch_decides_the_call():
    plan = _plan()
    line = [x for x in plan["sell"] + plan["small_stuff"] if x["item"] == 8173][0]
    assert "under the other 6 houses" in line["why"]
    on = {"cross_house": True}
    assert any(x["item"] == 8173 for x in _plan(on)["sell"] + _plan(on)["small_stuff"])   # saving: still sells
    held = [x for x in _plan(on, saving=False)["hold"] if x["item"] == 8173]
    assert held and "Wait a day" in held[0]["why"]
    assert not [x for x in _plan({"cross_house": False}, saving=False)["hold"] if x["item"] == 8173]
