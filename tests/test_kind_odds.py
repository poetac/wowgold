"""Honest odds per kind (kind_odds): the shown chance recalibrated on its kind's paper record, capped, with the fill
haircut on what a hit pays (research/studies/2026-12-14-card-odds.md)."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

import numpy as np
import pandas as pd

from wowgold import kind_odds as K
from wowgold import wagers as W

NOW = datetime(2026, 12, 14, 12, 0, tzinfo=timezone.utc)


class S(dict):
    """Settings: only what the test sets; every other key takes its default."""

    def get(self, k, default=None):
        return super().get(k, default)


def record(kind: str, n: int, said: float, rate: float, seed: int = 1, start: int = 2) -> tuple[list[dict], list[dict]]:
    """n paper trades of one kind at their date, each card shown `said`, about `rate` of them got there."""
    rng = np.random.default_rng(seed)
    rows, odds = [], []
    for i in range(n):
        day = f"2026-12-{start + i % 7:02d}"
        cid = f"{kind}:{5000 + i}:{day}"
        hit = rng.random() < rate
        rows.append({"id": cid, "kind": kind, "item": 5000 + i, "opened": f"{day}T12:00:00+00:00",
                     "target_date": f"{day}T23:00:00+00:00", "status": "expired", "touched": bool(hit),
                     "matured": True})
        odds.append({"id": cid, "p_hit": said, "clock": "hourly"})
    return rows, odds


def test_an_overconfident_kind_is_pulled_back_and_an_untested_one_capped():
    r1, o1 = record("event", 80, 0.97, 0.45)
    r2, o2 = record("swing", 120, 0.6, 0.6, seed=2)
    g = K.graded(pd.DataFrame(r1 + r2), o1 + o2, clock="hourly")
    assert len(g) == 200 and set(g["kind"]) == {"event", "swing"}
    f = K.fit(K.votes(g))
    assert f["kinds"]["event"]["tested"] and f["kinds"]["event"]["n"] == 80
    ev = K.chance(0.97, "event", f)
    assert 0.3 < ev < 0.65                                      # 97% said, about 45% happened
    assert abs(K.chance(0.6, "swing", f) - 0.6) < 0.12          # an honest kind stays near its chance
    wc = K.chance(0.996, "wild-cap", f)                         # no record at all: the average card's rate at most
    assert wc <= f["pooled"]["rate"] + 1e-9 and wc < 0.7
    assert K.chance(0.999, "swing", f, cap=0.9) <= 0.9          # never above the cap
    # nothing graded yet: an empty fit leaves the model's map, still capped
    empty = K.fit(K.votes(K.graded(pd.DataFrame(), [])))
    assert empty["pooled"]["n"] == 0 and K.chance(0.5, "swing", empty) == 0.5


def test_only_cards_at_their_date_and_of_one_clock_count_and_the_raw_chance_is_what_is_fitted():
    rows, odds = record("swing", 10, 0.7, 0.5)
    rows[0]["matured"], rows[0]["status"] = False, "hit"       # a hit before its date: not graded yet
    odds[1]["clock"] = "daily"                                  # another simulation's card
    odds[2]["p_raw"] = 0.95                                     # shown with kind_odds on: fitted on the model's own
    g = K.graded(pd.DataFrame(rows), odds, clock="hourly")
    assert len(g) == 8 and 0.95 in set(g["p"])
    # as the record stood on a morning: a trade whose date is after it does not count
    early = K.graded(pd.DataFrame(rows), odds, clock="hourly", as_of=pd.Timestamp("2026-12-04T10:00:00+00:00"))
    assert len(early) < len(g)


def test_the_stake_follows_the_honest_chance_and_the_fill_haircut():
    u = W.simulate("k", 1000.0, 1030.0, np.linspace(1000, 1100, 6), 0.02, 0.03)   # a 3% target on a rise: near sure
    assert u["p_hit"] > 0.85
    card = {"kind": "event", "entry": 1000, "target": 1030}
    f = {"pooled": {"a": 0.0, "b": 0.5, "n": 200, "rate": 0.55},
         "kinds": {"event": {"a": -0.5, "b": 0.3, "n": 40, "tested": True}}}
    out = K.apply(u, card, f, {"fill_haircut": 0.08})
    assert out["p_hit"] < 0.75 and abs(out["p_hit_given_fill"] - out["p_hit"] / u["p_fill"]) < 1e-9
    assert out["mean"] < u["mean"] and out["var"] >= u["var"] and out["p_profit"] <= u["p_profit"]
    assert card["model"]["kind_odds"]["p_hit"] == round(u["p_hit"], 3)
    # the haircut alone: a hit pays the target less 8% more than the limit
    same = {"pooled": {"a": 0.0, "b": 1.0, "n": 0, "rate": None}, "kinds": {}}
    h0 = K.apply(u, dict(card), same, {"fill_haircut": 0.0, "cap": 1.0})
    h8 = K.apply(u, dict(card), same, {"fill_haircut": 0.08, "cap": 1.0})
    assert abs(h0["mean"] - u["mean"]) < 1e-6 and abs(h0["mean"] - h8["mean"] - h8["p_hit"] * 80) < 1e-6
    big = {"kind": "event", "entry": 100, "target": 140, "max_qty": 10_000}
    ub = W.simulate("b", 100.0, 140.0, np.linspace(100, 150, 6), 0.02, 0.03)
    fb = {"pooled": {"a": 0.0, "b": 1.0, "n": 0, "rate": None},
          "kinds": {"event": {"a": -1.5, "b": 0.5, "n": 40, "tested": True}}}
    cards = [dict(big, id="a", _unit=ub), dict(big, id="b", _unit=K.apply(ub, dict(big), fb))]
    W.size_stakes(cards, 100_000, 10_000_000, 10_000_000, {}, min_ev=0, kelly=1e-4)
    assert 0 < cards[1]["stake"] < cards[0]["stake"]           # honest odds, smaller stake
    assert cards[1]["p_hit"] < cards[0]["p_hit"]


def test_build_uses_the_fit_unless_the_setting_turns_it_off():
    view = pd.DataFrame([{"min": 100.0, "mkt": 105.0, "min_b50": 100.0, "qty": 5_000.0, "d5": 400.0,
                          "sold_day_lo": 300.0, "data_quality": "good", "hours": 200.0, "vol_daily": 0.02,
                          "name": "Thing"}], index=[7])
    bet = {"id": "event:7:2026-12-14", "kind": "event", "item": 7, "entry_max": 101, "qty": 50, "target": 104,
           "target_date": (NOW + timedelta(days=3)).isoformat()}
    f = {"pooled": {"a": 0.0, "b": 0.4, "n": 100, "rate": 0.5},
         "kinds": {"event": {"a": -2.0, "b": 0.3, "n": 40, "tested": True}}}
    off = W.build([bet], view, None, {}, S({"wagers.kind_odds": {"enabled": False}}), NOW, {}, {}, {}, kind_fit=f)[0]
    on = W.build([bet], view, None, {}, S(), NOW, {}, {}, {}, kind_fit=f)[0]
    assert on["p_hit"] < off["p_hit"]
    assert on["p_hit"] == round(min(K.chance(off["p_hit"], "event", f), off["p_fill"]), 3) or abs(
        on["p_hit"] - K.chance(off["p_hit"], "event", f)) < 0.01
    assert on["model"]["kind_odds"]["p_hit"] == off["p_hit"]
    row = W.odds_rows([on], "2026-12-14")[0]
    assert row["p_raw"] == off["p_hit"] and row["p_hit"] == on["p_hit"]
    assert "p_raw" not in W.odds_rows([off], "2026-12-14")[0]
    assert K.settings_of(S())["enabled"] is True and K.settings_of(S({"wagers.kind_odds": False}))["enabled"] is False


def test_wild_cap_cards_stop_when_the_setting_says_so():
    from wowgold import betting

    view = pd.DataFrame([{"min": 1_000.0, "mkt": 1_100.0, "cap": 200_000.0, "qty": 50.0, "qty_med": 50.0,
                          "sold_day_lo": 3.0, "data_quality": "good", "hours": 200.0, "name": "Bauxite"}], index=[9])
    empty = pd.DataFrame()
    _, wild = betting.generate(view, empty, empty, S(), NOW)
    assert [w["kind"] for w in wild] == ["wild-cap"]
    _, wild = betting.generate(view, empty, empty, S({"bets": {"wild_cap": False}}), NOW)
    assert wild == []
