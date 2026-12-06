"""The paper record and the odds check count a result on the wager's date (Dec 6, 2026).

A paper trade's hit is known the hour it happens and its miss only at its date. Counted as they settled, a group of
trades younger than its dates showed only its winners: 34 event cards read "closed, 100% hit" and not one had reached
its date. Planted cases: what is counted before and after a date, one simulation clock at a time, the day-by-day gate
on the odds verdict, and a repeated suggestion whose target changed being logged as a new trade."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

import pandas as pd
import pytest

from wowgold import betting as B
from wowgold import calibrate as C
from wowgold import wagers as W
from wowgold.store import Store

UTC = timezone.utc
NONE = pd.DataFrame()
N = 12                                   # half of the planted cohort: N hit early, N expire at the date
OPENED, DUE = "2026-12-01T10:00:00+00:00", "2026-12-05T10:00:00+00:00"


def _store(tmp_path) -> Store:
    return Store(tmp_path / "d", tmp_path / "c")


def _cohort(store: Store) -> pd.DataFrame:
    """2N swing trades bought at 100 with a target of 150 four days on, and their hours. Items 1..N: the lowest listing
    stands at 150 from the second hour and units sell there (a hit on the first day). The others: it falls to 60."""
    store.append_jsonl("learn/paper/2026-12.jsonl", [
        {"id": f"swing:{i}:2026-12-01", "kind": "swing", "item": i, "name": f"Item {i}", "opened": OPENED, "entry": 100,
         "qty": 1, "target": 150, "target_date": DUE} for i in range(1, 2 * N + 1)])
    ts = pd.date_range("2026-12-01T11:00Z", "2026-12-05T18:00Z", freq="h")
    hours = pd.concat([pd.DataFrame({"item": i, "ts": ts, "min": [100.0] + [150.0 if i <= N else 60.0] * (len(ts) - 1),
                                     "sold_lo": 2}) for i in range(1, 2 * N + 1)], ignore_index=True)
    return hours.assign(mkt=hours["min"])


def _run(store: Store, hours: pd.DataFrame, now: datetime) -> pd.DataFrame:
    """The paper trades as a run at `now` marks them: it has the hours up to then and sees that hour's market."""
    h = hours[hours["ts"] <= pd.Timestamp(now)]
    return B.paper_evaluate(store, h.sort_values("ts").groupby("item").last()[["min", "mkt"]], now, h)


def test_a_result_counts_on_the_wagers_date_not_when_it_settles(tmp_path):
    store = _store(tmp_path)
    hours = _cohort(store)
    lose = 60 * 0.97 * 0.95 / 100 - 1                         # sold at 97% of the 60c listing, after the cut: -45%

    p = _run(store, hours, datetime(2026, 12, 3, 12, tzinfo=UTC))                  # two days before the date
    assert p["status"].value_counts().to_dict() == {"hit": N, "open": N} and not p["matured"].any()
    rec = B.paper_summary(p)["by_kind"]["swing"]
    # the N winners are known and the N losers are not: nothing is counted yet
    assert (rec["count"], rec["filled"], rec["closed"], rec["votes"], rec["early_hits"]) == (2 * N, 2 * N, 0, 0, N)
    assert rec["hit_rate"] is None and rec["avg_return_closed"] is None and rec["vote_mean"] is None
    assert W.source_weight(rec) == (0.5, "tryout: 0 of 10 independent results so far")
    # counted as they settled, the same trades read "N closed, 100% hit, +42%" and bought their source a large stake
    assert W.source_weight({"votes": N, "hit_rate": 1.0, "vote_mean": 0.425, "vote_sd": 0.0})[0] > 1.5
    frozen = store.read_jsonl("learn/paper_closed/2026-12.jsonl")
    assert len(frozen) == N and all(r["status"] == "hit" and "matured" not in r for r in frozen)
    # the odds check grades nothing yet either: every card said 50%, and the winners alone would read 100%
    odds = [{"id": f"swing:{i}:2026-12-01", "p_hit": 0.5, "p_fill": 1.0, "clock": "hourly"} for i in range(1, 2 * N + 1)]
    oc = W.odds_check(p, odds, min_votes=1, min_weeks=1)
    assert (oc["graded"], oc["waiting"], oc["early_hits"], oc["verdict"]) == (0, 2 * N, N, "too early") and "said" not in oc

    p = _run(store, hours, datetime(2026, 12, 5, 9, 59, tzinfo=UTC))               # a minute before it
    assert not p["matured"].any() and B.paper_summary(p)["by_kind"]["swing"]["closed"] == 0

    p = _run(store, hours, datetime(2026, 12, 5, 10, 0, tzinfo=UTC))               # the date: everything counts
    assert p["status"].value_counts().to_dict() == {"hit": N, "expired": N} and p["matured"].all()
    rec = B.paper_summary(p)["by_kind"]["swing"]
    assert (rec["closed"], rec["votes"], rec["early_hits"], rec["hit_rate"]) == (2 * N, 2 * N, 0, 0.5)
    oc = W.odds_check(p, odds, min_votes=1, min_weeks=1)
    assert (oc["graded"], oc["said"], oc["happened"], oc["waiting"], oc["early_hits"]) == (2 * N, 0.5, 0.5, 0, 0)
    assert rec["avg_return_closed"] == pytest.approx((0.425 + lose) / 2, abs=1e-4)
    assert rec["median_return_closed"] == pytest.approx((0.425 + lose) / 2, abs=1e-4)
    assert W.source_weight(rec)[0] == 0.25                    # half hit and half lost a little more: a losing source

    p = _run(store, hours, datetime(2026, 12, 5, 17, tzinfo=UTC))                  # seven hours on: the misses settle
    assert B.paper_summary(p)["by_kind"]["swing"] == rec
    assert len(store.read_jsonl("learn/paper_closed/2026-12.jsonl")) == 2 * N
    p = _run(store, hours, datetime(2026, 12, 9, tzinfo=UTC))                      # read back from the frozen results
    assert B.paper_summary(p)["by_kind"]["swing"] == rec and p["matured"].all()


def test_a_date_has_passed_from_its_minute_on_and_an_unreadable_date_goes_by_the_status():
    def at(text: str) -> pd.Timestamp:
        return pd.Timestamp(text, tz="UTC")

    assert not B._date_passed(DUE, "hit", at("2026-12-05T09:59")) and B._date_passed(DUE, "hit", at("2026-12-05T10:00"))
    assert B._date_passed("2026-12-05T10:00:00", "open", at("2026-12-05T10:00"))            # no zone: UTC
    assert not B._date_passed("2026-12-05T03:00:00-07:00", "open", at("2026-12-05T09:59"))    # Phoenix time is read
    for unreadable in (None, float("nan"), "", "soon", {}):
        # only a status that needs the date to have passed proves it: expired, or never filled
        assert [B._date_passed(unreadable, s, at("2026-12-05")) for s in ("expired", "unfilled", "hit", "open", "waiting")] \
            == [True, True, False, False, False], unreadable
    # the log's times come with and without fractions of a second and with or without a zone: all are read, as UTC
    mixed = B.stamps(pd.Series(["2026-12-05T10:15:02.457238+00:00", "2026-12-06T00:40:00+00:00", "2026-12-08T15:00:00",
                                "2026-12-08T08:00:00-07:00", "soon", None]))
    assert list(mixed.notna()) == [True, True, True, True, False, False] and mixed[2] == mixed[3] == at("2026-12-08T15:00")
    frame = pd.DataFrame({"status": ["hit", "expired", "unfilled", "open"]})
    assert list(B.matured(frame)) == [False, True, True, False]               # a frame without the mark: the same rule
    assert list(B.matured(frame.assign(matured=[True, None, False, None]))) == [True, True, False, False]
    # the record of a frame without the mark counts no hit: the fix can't be skipped by leaving the mark out
    rec = B.paper_summary(frame.assign(kind="swing", item=[1, 2, 3, 4], opened=OPENED, rules=2,
                                       **{"return": [0.4, -0.2, None, 0.1]}))
    assert (rec["closed"], rec["early_hits"], rec["hit_rate"]) == (1, 1, 0.0)


def test_a_long_wager_is_still_in_the_record_when_its_date_comes(tmp_path):
    """A 60-day card opened Sep 30 has its date on Nov 29. Read from the last three monthly files and dropped 60 days
    after its opening, it left the record just as its result would have counted."""
    store = _store(tmp_path)
    store.append_jsonl("learn/paper/2026-09.jsonl", [
        {"id": "wild-cap:7:2026-09-30", "kind": "wild-cap", "item": 7, "opened": "2026-09-30T12:00:00+00:00", "entry": 100,
         "qty": 1, "target": 300, "target_date": "2026-11-29T12:00:00+00:00"}])
    for month in ("2026-10", "2026-11", "2026-12", "2027-01"):          # every later month has trades of its own
        store.append_jsonl(f"learn/paper/{month}.jsonl", [
            {"id": f"swing:8:{month}-02", "kind": "swing", "item": 8, "opened": f"{month}-02T12:00:00+00:00", "entry": 100,
             "qty": 1, "target": 150, "target_date": f"{month}-06T12:00:00+00:00"}])

    def ids(now: datetime) -> set[str]:
        p = B.paper_evaluate(store, NONE, now, NONE, freeze=False)
        return set(p.loc[p["matured"], "id"])

    assert "wild-cap:7:2026-09-30" not in ids(datetime(2026, 11, 29, 11, tzinfo=UTC))       # an hour before its date
    assert "wild-cap:7:2026-09-30" in ids(datetime(2026, 12, 6, tzinfo=UTC))                # a week after it
    assert "wild-cap:7:2026-09-30" in ids(datetime(2027, 1, 28, 11, tzinfo=UTC))            # 60 days after it
    assert "wild-cap:7:2026-09-30" not in ids(datetime(2027, 1, 28, 13, tzinfo=UTC))
    # a row whose times can't be read is left out, it does not stop the run; a settled one keeps its frozen result and
    # its status says whether its date has passed
    store.append_jsonl("learn/paper/2027-01.jsonl", [
        {"id": "x", "kind": "swing", "item": 9, "opened": "garbage", "entry": 1, "target": 2,
         "target_date": "2027-01-20T12:00:00+00:00"},
        {"id": "y", "kind": "swing", "item": 9, "opened": "2027-01-02T12:00:00+00:00", "entry": 1, "target": 2,
         "target_date": "soon"},
        {"id": "z", "kind": "swing", "item": 9, "opened": "2027-01-02T12:00:00+00:00", "entry": 1, "target": 2}])
    store.append_jsonl("learn/paper_closed/2027-01.jsonl", [{"id": "z", "kind": "swing", "item": 9, "status": "expired",
                                                             "return": -0.1, "rules": 2}])
    p = B.paper_evaluate(store, NONE, datetime(2027, 1, 25, tzinfo=UTC), NONE, freeze=False).set_index("id")
    assert "x" not in p.index and "y" not in p.index and (p.loc["z", "status"], bool(p.loc["z", "matured"])) == ("expired", True)


def test_a_frozen_hit_is_read_for_as_long_as_its_trade_is(tmp_path):
    """Settled results are read from as many monthly files as the trades. Read from fewer, a hit frozen in the month
    its trade opened would drop out first, and the trade would be judged again on hours that are long gone."""
    store = _store(tmp_path)
    store.append_jsonl("learn/paper/2026-07.jsonl", [
        {"id": "wild-trend:9:2026-07-31", "kind": "wild-trend", "item": 9, "opened": "2026-07-31T12:00:00+00:00",
         "entry": 100, "qty": 1, "target": 300, "target_date": "2026-10-06T12:00:00+00:00"}])
    store.append_jsonl("learn/paper_closed/2026-08.jsonl", [
        {"id": "wild-trend:9:2026-07-31", "kind": "wild-trend", "item": 9, "status": "hit", "return": 0.8, "rules": 2,
         "touched": True, "filled_qty": 1, "sold_at_target": 1, "settled": "2026-08-03T00:00:00+00:00"}])
    for month in ("2026-08", "2026-09", "2026-10", "2026-11", "2026-12"):
        store.append_jsonl(f"learn/paper/{month}.jsonl", [
            {"id": f"swing:8:{month}-02", "kind": "swing", "item": 8, "opened": f"{month}-02T12:00:00+00:00", "entry": 100,
             "qty": 1, "target": 150, "target_date": f"{month}-06T12:00:00+00:00"}])
        if month != "2026-08":
            store.append_jsonl(f"learn/paper_closed/{month}.jsonl", [{"id": f"swing:8:{month}-02", "status": "unfilled"}])
    p = B.paper_evaluate(store, NONE, datetime(2026, 12, 1, tzinfo=UTC), NONE, freeze=False).set_index("id")
    row = p.loc["wild-trend:9:2026-07-31"]
    assert (row["status"], row["return"], bool(row["matured"])) == ("hit", 0.8, True)
    rec = B.paper_summary(p.reset_index())["by_kind"]["wild-trend"]
    assert (rec["closed"], rec["hit_rate"], rec["early_hits"]) == (1, 1.0, 0)


# ------------------------------------------------------------------------------------------------- the odds check
def _card(item: int, day: str, status: str, at_date: bool, said: float = 0.5, clock: str | None = None,
          hour: str = "12:00:00", **more) -> tuple[dict, dict]:
    """(a paper trade as paper_evaluate returns it, the odds row its card logged)"""
    cid = f"swing:{item}:{day}"
    return ({"id": cid, "kind": "swing", "item": item, "opened": f"{day}T{hour}+00:00", "status": status,
             "matured": at_date, "rules": 2, **more},
            {"id": cid, "p_hit": said, "p_fill": 1.0} | ({"clock": clock} if clock else {}))


def _frames(made: list[tuple[dict, dict]]) -> tuple[pd.DataFrame, list[dict]]:
    return pd.DataFrame([m[0] for m in made]), [m[1] for m in made]


def _days(per_day: dict[str, tuple[int, int]], said: float) -> tuple[pd.DataFrame, list[dict]]:
    """Cards at their date, every one saying `said`: per opening day (how many, how many of them hit)."""
    made = []
    for day, (n, hits) in per_day.items():
        made += [_card(len(made) + k + 1, day, "hit" if k < hits else "expired", True, said=said) for k in range(n)]
    return _frames(made)


def test_the_odds_check_grades_a_card_on_its_date_not_before():
    made = [_card(i, "2026-11-24", "hit" if i % 2 else "expired", True) for i in range(20)]     # at their date: half hit
    made += [_card(100 + i, "2026-11-27", "hit", False) for i in range(8)]                      # hit before their date
    made += [_card(200, "2026-11-27", "open", False, touched=True)]              # the price got there, the size didn't sell
    made += [_card(300 + i, "2026-11-27", s, False) for i, s in enumerate(["open", "open", "waiting"])]
    paper, odds = _frames(made)
    out = W.odds_check(paper, odds, min_votes=10, min_weeks=1)
    assert (out["graded"], out["trades"], out["said"], out["happened"], out["z"]) == (20, 20, 0.5, 0.5, 0.0)
    assert (out["waiting"], out["early_hits"], out["verdict"]) == (12, 9, "honest so far")
    assert out["by_kind"] == {"swing": {"n": 20, "said": 0.5, "happened": 0.5}} and out["bins"][0]["n"] == 20
    assert out["once_bought"]["graded"] == 20 and out["size_sold"] == {"got_there": 10, "sold": 10}
    # graded as they settled, the eight early hits were in and the cards that opened beside them were not
    settled = W.odds_check(paper.assign(matured=True), odds, min_votes=10, min_weeks=1)
    assert (settled["graded"], settled["happened"], settled["verdict"]) == (28, 0.643, "honest so far")
    # nothing at its date yet: nothing graded, and the page can say what it waits for
    young = W.odds_check(paper[~paper["matured"]], odds)
    assert (young["graded"], young["waiting"], young["early_hits"], young["verdict"]) == (0, 12, 9, "too early")
    assert (young["needed"], young["weeks_needed"], young["days_needed"], young["bins"]) == (50, 4, 5, [])
    assert "said" not in young and young["clock"] == "daily"
    # a frame without the mark grades only what its status proves: the misses, never a hit
    unmarked = W.odds_check(paper.drop(columns="matured"), odds, min_votes=10, min_weeks=1)
    assert (unmarked["graded"], unmarked["happened"]) == (10, 0.0)


def test_the_odds_check_grades_one_simulation_at_a_time():
    """The daily clock said 10% for cards that hit half the time; the hourly clock, in use now, says 50%. Blended the
    check reads "said 30%, 50% happened, too cautious": the old model's verdict on the new model's cards."""
    old = [_card(i, f"2026-11-{24 + i % 5:02d}", "hit" if i % 2 else "expired", True, said=0.1) for i in range(30)]
    new = [_card(500 + i, f"2026-12-{2 + i % 3:02d}", "hit" if i % 2 else "expired", True, said=0.5, clock="hourly")
           for i in range(30)]
    paper, odds = _frames(old + new + [_card(900, "2026-11-28", "hit", False, said=0.1),          # the old model's,
                                       _card(901, "2026-11-28", "open", False, said=0.1)])        # before their date
    out = W.odds_check(paper, odds, min_votes=20, min_weeks=1)
    assert out["clock"] == "hourly"                                # the newest card's, when the run does not say
    assert (out["graded"], out["said"], out["happened"], out["verdict"]) == (30, 0.5, 0.5, "honest so far")
    assert out["by_kind"] == {"swing": {"n": 30, "said": 0.5, "happened": 0.5}} and out["waiting"] == 0
    assert out["earlier_model"] == {"clock": "daily", "graded": 30, "said": 0.1, "happened": 0.5, "waiting": 2,
                                    "early_hits": 1}
    assert W.odds_check(paper, odds, min_votes=20, min_weeks=1, clock="hourly") == out
    assert W.odds_check(paper, odds, min_votes=20, min_weeks=1, clock="weekly") == out      # no such clock: the newest
    daily = W.odds_check(paper, odds, min_votes=20, min_weeks=1, clock="daily")
    assert (daily["clock"], daily["graded"], daily["said"], daily["happened"]) == ("daily", 30, 0.1, 0.5)
    assert (daily["waiting"], daily["early_hits"], daily["verdict"]) == (2, 1, "too cautious")
    assert daily["earlier_model"] == {"clock": "hourly", "graded": 30, "said": 0.5, "happened": 0.5, "waiting": 0,
                                      "early_hits": 0}
    # only the other clock has cards at their date: the one in use has nothing graded and the others stay aside
    only_old = W.odds_check(paper[paper["item"] < 500], odds, clock="hourly")
    assert (only_old["graded"], only_old["verdict"], only_old["earlier_model"]["graded"]) == (0, "too early", 30)


def test_cards_without_a_clock_stamp_are_told_apart_by_the_hour_the_clock_changed():
    """Odds rows written before Dec 6 carry no `clock`. The setting went from daily to hourly with the commit of
    2026-12-02T09:01:43Z: a card whose paper trade opened before that second is the daily clock's."""
    assert W.UNSTAMPED_HOURLY_FROM == "2026-12-02T09:01:43+00:00"
    paper, odds = _frames([
        _card(1, "2026-12-02", "expired", True, hour="09:01:42"),        # the last second of the daily clock
        _card(2, "2026-12-02", "hit", True, hour="09:01:43"),            # the hourly clock, from its first second
        _card(3, "2026-12-04", "hit", True, clock="daily"),              # a stamp wins over the time
        _card(4, "2026-11-30", "expired", True, clock="hourly"),
        _card(5, "2026-12-04", "hit", True, clock="weekly"),             # a stamp nobody knows: told by the time
    ])
    hourly = W.odds_check(paper, odds, clock="hourly")
    assert (hourly["graded"], hourly["happened"]) == (3, 0.667)          # cards 2, 4 and 5
    assert hourly["earlier_model"] == {"clock": "daily", "graded": 2, "said": 0.5, "happened": 0.5, "waiting": 0,
                                       "early_hits": 0}                  # cards 1 and 3
    daily = W.odds_check(paper, odds, clock="daily")
    assert (daily["graded"], daily["happened"], daily["earlier_model"]["graded"]) == (2, 0.5, 3)
    # the same instant written with another zone or with fractions of a second is the same instant
    paper.loc[0, "opened"] = "2026-12-02T02:01:42.999999-07:00"
    paper.loc[1, "opened"] = "2026-12-02T02:01:43.000001-07:00"
    assert W.odds_check(paper, odds, clock="hourly")["graded"] == 3


FOUR_WEEKS = ["2026-11-02", "2026-11-09", "2026-11-16", "2026-11-23", "2026-11-24", "2026-11-25"]


def test_cards_are_called_off_only_when_the_days_agree():
    """One day's wagers share that day's market, so a z that takes every vote as independent overstates (AGENDA rule
    7): "too optimistic" and "too cautious" also need the 90% range of the per-day gaps on z's side of zero."""
    now = datetime(2026, 12, 20, tzinfo=UTC)
    # one day when everything hit and five when the cards were a little high: z says +4.8, the days say nothing
    paper, odds = _days(dict(zip(FOUR_WEEKS, [(30, 30)] + [(6, 1)] * 5)), said=0.3)
    out = W.odds_check(paper, odds)
    assert (out["graded"], out["weeks"], out["days"], out["days_needed"]) == (60, 4, 6, 5) and out["z"] > 4
    assert out["day_gap_mean"] == 0.006 and out["day_gap_range"][0] < 0 < out["day_gap_range"][1]
    assert out["verdict"] == "too early" and C.find_refit(out, now) is None

    # every day the cards said 30% and 60 to 80% happened
    paper, odds = _days(dict(zip(FOUR_WEEKS, [(10, 6), (10, 7), (10, 8)] * 2)), said=0.3)
    out = W.odds_check(paper, odds)
    assert out["z"] > 4 and out["day_gap_mean"] == 0.4 and out["day_gap_range"] == [0.326, 0.474]
    assert out["verdict"] == "too cautious"
    found = C.find_refit(out, now)
    assert found and "too cautious" in found["title"] and found["evidence"]["days"] == 6
    assert "Day by day the gap averaged +40 points over 6 days of wagers (90% range +33 to +47)." in found["summary"]

    # the mirror: said 70%, 20 to 40% happened
    paper, odds = _days(dict(zip(FOUR_WEEKS, [(10, 4), (10, 3), (10, 2)] * 2)), said=0.7)
    out = W.odds_check(paper, odds)
    assert out["z"] < -4 and out["day_gap_range"] == [-0.474, -0.326] and out["verdict"] == "too optimistic"
    assert "too optimistic" in C.find_refit(out, now)["title"]

    # four opening days are too few for a range, however far off the votes look
    paper, odds = _days(dict(zip(FOUR_WEEKS[:4], [(15, 12)] * 4)), said=0.3)
    out = W.odds_check(paper, odds)
    assert out["z"] > 4 and (out["days"], out["day_gap_mean"], out["day_gap_range"]) == (4, 0.5, None)
    assert out["verdict"] == "too early" and C.find_refit(out, now) is None
    assert W.odds_check(paper, odds, min_days=4)["verdict"] == "too cautious"

    # cards that are about right are honest so far, with any number of days
    paper, odds = _days(dict(zip(FOUR_WEEKS[:4], [(15, 5)] * 4)), said=0.3)
    out = W.odds_check(paper, odds)
    assert abs(out["z"]) < 2 and out["verdict"] == "honest so far" and C.find_refit(out, now) is None

    # too few votes or too few weeks: too early, as before
    assert W.odds_check(paper, odds, min_votes=61)["verdict"] == "too early"
    assert W.odds_check(paper, odds, min_weeks=5)["verdict"] == "too early"


def test_cards_log_the_clock_that_made_their_chances():
    cards = [{"id": "swing:1:2026-12-06", "p_hit": 0.4, "clock": "hourly"}, {"id": "swing:2:2026-12-06", "p_hit": 0.2},
             {"id": "scout:egg", "p_hit": 0.3, "clock": "weekly"}, {"id": "swing:3:2026-12-06"}]
    assert [(r["id"], r["clock"]) for r in W.odds_rows(cards, "2026-12-06")] == [
        ("swing:1:2026-12-06", "hourly"), ("swing:2:2026-12-06", "daily"), ("scout:egg:2026-12-06", "daily")]


# --------------------------------------------------------------------------------- a repeat with a changed target
def _bet(item: int, day: str, target, kind: str = "wild-cap", by: str = "2027-02-04T12:00:00+00:00") -> dict:
    return {"id": f"{kind}:{item}:{day}", "kind": kind, "item": item, "name": f"Item {item}", "entry_max": 1000, "qty": 3,
            "target": target, "target_date": by, "expected_return": 0.5, "confidence": 0.3}


def _logged(store: Store, month: str = "2026-12") -> list[tuple[str, object]]:
    return [(r["id"], r["target"]) for r in store.read_jsonl(f"learn/paper/{month}.jsonl")]


def test_a_repeated_suggestion_is_logged_again_only_when_its_target_changed(tmp_path):
    """The Black Market cap trades of Nov 28 aimed at 3g to 30g in 60 days. The cards have since aimed at 2.2 times
    the price, and the old trades kept every one of those claims off the record until late January."""
    store = _store(tmp_path)
    first = [_bet(i, "2026-11-28", 30_000, by="2027-01-27T12:00:00+00:00") for i in (7, 8, 9)]
    assert B.paper_log(store, first + [_bet(10, "2026-11-28", None)], datetime(2026, 11, 28, 12, tzinfo=UTC)) == 4
    assert B._active_ideas(store, datetime(2026, 12, 6, tzinfo=UTC)) == {
        ("wild-cap", 7): [30_000.0], ("wild-cap", 8): [30_000.0], ("wild-cap", 9): [30_000.0], ("wild-cap", 10): [0.0]}

    day6 = datetime(2026, 12, 6, 12, tzinfo=UTC)
    assert B.paper_log(store, [_bet(7, "2026-12-06", 30_000)], day6) == 0                # the same claim: one idea, one trade
    assert B.paper_log(store, [_bet(7, "2026-12-06", 37_500), _bet(8, "2026-12-06", 22_500)], day6) == 0     # 25% is a repeat
    assert B.paper_log(store, [_bet(7, "2026-12-06", 37_501), _bet(8, "2026-12-06", 22_499)], day6) == 2     # more is a new claim
    assert _logged(store) == [("wild-cap:7:2026-12-06", 37_501), ("wild-cap:8:2026-12-06", 22_499)]           # under its own day
    assert B.paper_log(store, [_bet(7, "2026-12-06", 90_000)], day6) == 0                # one trade a day per id
    # a target that can't be read, on either side, never makes a new claim
    assert B.paper_log(store, [_bet(9, "2026-12-06", t) for t in (None, "a lot", float("nan"), 0, -5)], day6) == 0
    assert B.paper_log(store, [_bet(10, "2026-12-06", 99_999)], day6) == 0

    day7 = day6 + timedelta(days=1)
    # compared with every trade still running on the idea: going back to an earlier target is not a new claim either
    assert B.paper_log(store, [_bet(7, "2026-12-07", t) for t in (37_501, 30_000, 33_000, 46_000)], day7) == 0
    assert B.paper_log(store, [_bet(7, "2026-12-07", 50_000)], day7) == 1                # 25% away from both
    assert B.paper_log(store, [_bet(7, "2026-12-07", 50_000)], day7) == 0
    assert _logged(store)[-1] == ("wild-cap:7:2026-12-07", 50_000)

    # the card of this id was already shown today, with a chance worked out for its terms then: a claim that changed
    # since waits for tomorrow's id, so the chance it is graded against is its own card's
    assert B.paper_log(store, [_bet(9, "2026-12-07", 90_000)], day7, shown={"wild-cap:9:2026-12-07"}) == 0
    day8 = day7 + timedelta(days=1)
    assert B.paper_log(store, [_bet(9, "2026-12-08", 90_000)], day8, shown={"wild-cap:9:2026-12-07"}) == 1
    # an idea with no trade running is logged whether its card was shown or not, as before
    assert B.paper_log(store, [_bet(11, "2026-12-08", 500)], day8, shown={"wild-cap:11:2026-12-08"}) == 1
    # every new trade is judged like any other: the old one runs on beside it
    p = B.paper_evaluate(store, NONE, day8, NONE, freeze=False)
    assert sorted(p.loc[p["item"] == 7, "id"]) == ["wild-cap:7:2026-11-28", "wild-cap:7:2026-12-06", "wild-cap:7:2026-12-07"]


def test_scout_and_arena_cards_are_logged_by_the_same_rule(tmp_path):
    store = _store(tmp_path)

    def rows(target: int, day: str, kind: str = "scout") -> list[dict]:
        return W.paper_rows([{"id": f"{kind}:veil-eggs", "kind": kind, "item": 6889, "name": "Small Egg", "entry": 100,
                              "qty": 40, "target": target, "by": "2026-12-22", "ev": 800.0, "p_hit": 0.4}], day)

    day4 = datetime(2026, 12, 4, 12, tzinfo=UTC)
    assert B.paper_log(store, rows(300, "2026-12-04"), day4, "2026-12-04") == 1
    assert B.paper_log(store, rows(300, "2026-12-05"), day4 + timedelta(days=1), "2026-12-05") == 0     # the same card, a day on
    # a research update restated the wager's target after today's card was shown: logged under tomorrow's id
    seen = {"scout:veil-eggs:2026-12-05"}
    assert B.paper_log(store, rows(400, "2026-12-05"), day4 + timedelta(days=1), "2026-12-05", shown=seen) == 0
    assert B.paper_log(store, rows(400, "2026-12-06"), day4 + timedelta(days=2), "2026-12-06", shown=seen) == 1
    assert _logged(store) == [("scout:veil-eggs:2026-12-04", 300), ("scout:veil-eggs:2026-12-06", 400)]
    # a hired Gladiator's card on the same item is another idea
    assert B.paper_log(store, rows(300, "2026-12-06", kind="arena"), day4 + timedelta(days=2), "2026-12-06") == 1


def test_a_long_trade_keeps_its_idea_taken_until_its_date(tmp_path):
    """The running trades were read from the last two monthly files: a 60-day trade opened Nov 28 would have stopped
    holding back its repeats on Jan 1, four weeks before its date."""
    store = _store(tmp_path)
    B.paper_log(store, [_bet(7, "2026-11-28", 30_000, by="2027-01-27T12:00:00+00:00")], datetime(2026, 11, 28, 12, tzinfo=UTC))
    B.paper_log(store, [_bet(1, "2026-12-10", 500, kind="swing", by="2026-12-14T12:00:00+00:00")],
                datetime(2026, 12, 10, 12, tzinfo=UTC))
    jan = datetime(2027, 1, 5, 12, tzinfo=UTC)
    B.paper_log(store, [_bet(2, "2027-01-05", 500, kind="swing", by="2027-01-09T12:00:00+00:00")], jan)
    assert sorted(p.name for p in (store.root / "learn" / "paper").glob("*.jsonl")) == [
        "2026-11.jsonl", "2026-12.jsonl", "2027-01.jsonl"]
    assert B._active_ideas(store, jan) == {("wild-cap", 7): [30_000.0], ("swing", 2): [500.0]}
    assert B.paper_log(store, [_bet(7, "2027-01-05", 30_000)], jan) == 0
    assert B.paper_log(store, [_bet(7, "2027-01-28", 30_000)], datetime(2027, 1, 28, 12, tzinfo=UTC)) == 1   # its date passed


def test_the_ids_shown_today_are_read_from_the_odds_state(tmp_path):
    from wowgold.pipeline import odds_logged

    store = _store(tmp_path)
    assert odds_logged(store, "2026-12-06") == set()
    store.write_json("state/odds_logged.json", {"day": "2026-12-06", "ids": ["swing:1:2026-12-06", "scout:egg:2026-12-06"]})
    assert odds_logged(store, "2026-12-06") == {"swing:1:2026-12-06", "scout:egg:2026-12-06"}
    assert odds_logged(store, "2026-12-07") == set()                    # a new market day: nothing shown yet
    for damaged in ({"day": "2026-12-06"}, {"day": "2026-12-06", "ids": "swing:1"}, [1, 2], "x"):
        store.write_json("state/odds_logged.json", damaged)
        assert odds_logged(store, "2026-12-06") == set()


def test_a_purchase_links_to_its_suggestion_whatever_second_the_run_was_on(tmp_path):
    """A run that lands on a whole second writes its time without a fraction. Beside the other trades' times pandas
    refused the column, and the bets step would have stopped on every run while that trade stayed in the record."""
    from wowgold import ledger

    store = _store(tmp_path)
    paper = [
        {"id": "swing:1:2026-12-05", "kind": "swing", "item": 1, "name": "A", "opened": "2026-12-05T10:15:02.457238+00:00",
         "target": 150, "target_date": DUE},
        {"id": "swing:2:2026-12-06", "kind": "swing", "item": 2, "name": "B", "opened": "2026-12-06T00:40:00+00:00",
         "target": 300, "target_date": "2026-12-10T00:40:00+00:00"},
        {"id": "swing:3:x", "kind": "swing", "item": 3, "name": "C", "opened": "soon", "target": 300, "target_date": DUE}]
    when = pd.Timestamp("2026-12-06T02:00:00Z")
    ev = pd.DataFrame([
        {"e": "buy", "key": "k1", "item": 2, "ts": when, "qty": 4, "unit": 100.0, "total": 420.0},
        {"e": "buy", "key": "k2", "item": 3, "ts": when, "qty": 1, "unit": 100.0, "total": 100.0},      # no readable time
        {"e": "won", "key": "k3", "item": 1, "ts": when + pd.Timedelta(days=3), "qty": 1, "unit": 9.0, "total": 9.0},  # too late
    ])
    assert ledger.autolink_purchases(store, ev, paper) == 1
    assert store.read_jsonl("ledger/autobets.jsonl") == [
        {"event_key": "k1", "suggestion": "swing:2:2026-12-06", "kind": "swing", "item": 2, "name": "B",
         "opened": "2026-12-06T02:00:00+00:00", "qty": 4, "entry": 105, "cost": 420, "target": 300,
         "target_date": "2026-12-10T00:40:00+00:00", "play_money": True}]
    assert ledger.autolink_purchases(store, ev, []) == 0 and ledger.autolink_purchases(store, ev, [{"id": "x"}]) == 0
