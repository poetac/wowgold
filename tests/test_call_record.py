"""call_record.py (how the coach's own calls have done), on a synthetic market: no look-ahead, the scoring of each
call type, the kit rule and the unreliable flag."""
import math
from datetime import date, datetime, timedelta, timezone

import pandas as pd

from wowgold import call_record as CR, coach, coach_discord as cd, hold_sell as HS
from wowgold.store import DAILY_COLUMNS

META = {1: {"name": "Rugged Leather"}, 2: {"name": "Dreamfoil"}, 3: {"name": "Thick Hide"}, 9: {"name": "Filler"}}
DAYS = [(date(2026, 11, 26) + timedelta(days=i)).isoformat() for i in range(24)]   # Nov 26 .. Dec 19
AS_OF = date(2026, 12, 20)


def trend(weekly, d):
    return 100_000 * math.exp(weekly * (date.fromisoformat(d) - date(2026, 11, 26)).days / 7)


def price(d, i):
    return {1: trend(-0.20, d), 2: trend(0.15, d), 3: trend(0.0, d)}.get(i, 100.0)


def frame(px=price, days=DAYS) -> pd.DataFrame:
    rows = [{"day": d, "item": i, "obs": 24 if i == 9 else 17, "min_med": px(d, i), "qty_avg": 100.0,
             "hours_covered": 24.0} for d in days for i in META]
    return pd.DataFrame(rows).reindex(columns=DAILY_COLUMNS)


def daily(px=price):
    return {h: frame(px) for h in HS.HOUSES}


def key(calls):
    return {(c["day"], c["item"]): (c["call"], c["p0"], round(c["stake"], 6)) for c in calls}


# ------------------------------------------------------------------------------------------ causality
def test_a_call_as_of_d_cannot_change_when_later_rows_change():
    cut = "2026-12-08"
    base = CR.replay(daily(), META, AS_OF)

    def wild(d, i):                    # every row from the cut on is rewritten: a crash, then a spike
        return price(d, i) * (0.2 if d < "2026-12-12" else 9.0) if d >= cut else price(d, i)

    moved = CR.replay(daily(wild), META, AS_OF)
    a, b = key(base), key(moved)
    early = {k for k in a if k[0] <= cut}
    assert early and all(k in b and a[k] == b[k] for k in early)        # the calls as of days up to the cut stand
    assert any(a[k] != b.get(k) for k in a if k[0] > cut)              # later calls did see the new rows
    # and the scores did change: they read the forward days, which is the point
    sa = {(c["day"], c["item"]): c["right"] for c in base}
    sb = {(c["day"], c["item"]): c["right"] for c in moved}
    assert any(sa[k] != sb[k] for k in early)


def test_causal_daily_cuts_the_days_and_keeps_the_coverage():
    d = daily()
    cut = CR.causal_daily(d, "2026-12-05", ids=[1, 2, 3])
    for h, f in cut.items():
        assert f["day"].max() < "2026-12-05"
        assert set(f["item"]) <= {1, 2, 3, 9}            # 9 only as the row carrying the day's most snapshots
    full = HS.assess(CR.causal_daily(d, "2026-12-05"), META, date(2026, 12, 4))
    thin = HS.assess(cut, META, date(2026, 12, 4))
    assert [(r["good"], r["call"], r["drift"]) for r in full["rows"]] == \
        [(r["good"], r["call"], r["drift"]) for r in thin["rows"]]
    assert full["n_days"] == thin["n_days"] > 0
    # the goods alone are seen in 17 snapshots a day: without the filler's row the days would not be valid
    bare = {h: f[f["item"] != 9] for h, f in cut.items()}
    assert HS.assess(bare, META, date(2026, 12, 4))["n_days"] == 0


def test_replay_scores_only_closed_weeks():
    calls = CR.replay(daily(), META, AS_OF)
    assert calls and max(c["day"] for c in calls) <= (AS_OF - timedelta(days=CR.FWD_DAYS)).isoformat()
    lea = [c for c in calls if c["good"] == "Rugged Leather"]
    assert lea and all(c["call"] == HS.SELL_DAILY and c["right"] for c in lea)     # it fell, as called
    herb = [c for c in calls if c["good"] == "Dreamfoil"]
    assert herb and all(c["call"] == HS.HOLD and c["right"] for c in herb)         # +15% a week: it rose
    assert not [c for c in calls if c["good"] == "Thick Hide"]                    # flat: no call
    # the gold exists only where its window is closed: 14 days, a hold's 7
    for c in calls:
        span = CR.HOLD_DAYS if c["call"] == HS.HOLD else CR.NAIVE_DAYS
        assert (c["saved"] is not None) == ((date.fromisoformat(c["day"]) + timedelta(days=span - 1)) < AS_OF)
    assert all(c["saved"] > 0 for c in lea + herb if c["saved"] is not None)


# ------------------------------------------------------------------------------------------ scoring
def test_score_each_call_type():
    p0 = 1000.0
    falling = [1000 - 20 * k for k in range(14)]
    rising = [1000 + 30 * k for k in range(14)]
    s = CR.score_call(HS.SELL_DAILY, p0, falling, True, True)
    assert s["right"] is True
    naive = sum(falling) / 14
    assert abs(s["saved"] - (sum(falling[:7]) / 7 - naive) * 0.95) < 1e-9 and s["saved"] > 0
    assert CR.score_call(HS.SELL_DAILY, p0, rising, True, True)["right"] is False
    assert CR.score_call(HS.SELL_DAILY, p0, rising, True, True)["saved"] < 0     # it cost him
    # hold: right when the week's end is above the price the call saw; a 7-day hold sold at the week's end, against
    # selling on a random day of that week
    h = CR.score_call(HS.HOLD, p0, rising, True, True)
    assert h["right"] is True and abs(h["saved"] - (1000 + 30 * 5 - sum(rising[:7]) / 7) * 0.95) < 1e-9
    assert CR.score_call(HS.HOLD, p0, rising, True, False)["saved"] is not None     # needs its 7 days only
    small = [1000 + 6 * k for k in range(14)]                 # +3% at the week's end, under the 5% cut: still right
    assert CR.score_call(HS.HOLD, p0, small, True, True)["right"] is True           # (red team Dec 15, R12)
    assert CR.score_call(HS.HOLD, p0, falling, True, True)["right"] is False
    # sell within the week: right when the week's sales beat holding two weeks
    assert CR.score_call(HS.SELL_WEEKLY, p0, falling, True, True)["right"] is True
    assert CR.score_call(HS.SELL_WEEKLY, p0, rising, True, True)["right"] is False
    assert CR.score_call(HS.SELL_WEEKLY, p0, falling, True, False)["right"] is None   # needs 14 closed days


def test_scoring_waits_for_closed_days_and_enough_of_them():
    f = [900.0] * 14
    assert CR.score_call(HS.SELL_DAILY, 1000, f, False, False) == {"right": None, "saved": None, "move": None}
    s = CR.score_call(HS.SELL_DAILY, 1000, f, True, False)
    assert s["right"] is True and s["saved"] is None                    # right/wrong after 7, gold after 14
    holes = [900.0, None, None, None, None, None, 900.0] + [None] * 7   # 2 of 7 days seen: not enough
    assert CR.score_call(HS.SELL_DAILY, 1000, holes, True, True)["right"] is None


# ------------------------------------------------------------------------------------------ the kit rule
def hourly(days=3, premium=0.10, start=datetime(2026, 12, 1, 7, tzinfo=timezone.utc), skip=()):
    rows = []
    for k in range(days * 24):
        ts = start + timedelta(hours=k)
        phx = (ts - timedelta(hours=7)).hour
        if phx in skip:
            continue
        for i in (11, 12, 13):
            p = 1000.0 * (1 + premium if phx in CR.EVENING else 1)
            rows.append({"ts": ts.isoformat(), "item": i, "min": p})
    return pd.DataFrame(rows)


def test_kit_rule_day_by_day():
    kit = {11: 8, 12: 4, 13: 4}
    h = hourly()
    out = CR.kit_days(h, kit, now=datetime(2026, 12, 4, 7, tzinfo=timezone.utc))
    assert [x["day"] for x in out] == ["2026-12-01", "2026-12-02", "2026-12-03"]
    x = out[0]
    assert x["right"] and abs(x["outside"] - 16 * 1000) < 1e-6 and abs(x["evening"] - 16 * 1100) < 1e-6
    assert abs(x["saved"] - 16 * 100 * 4 / 24) < 1e-6            # a random hour pays the evening 4 hours in 24
    # an open day is not scored; a day without its evening is not a test
    assert len(CR.kit_days(h, kit, now=datetime(2026, 12, 3, 12, tzinfo=timezone.utc))) == 2
    assert CR.kit_days(hourly(skip=set(CR.EVENING)), kit, now=datetime(2026, 12, 4, 7, tzinfo=timezone.utc)) == []
    cheap = CR.kit_days(hourly(premium=-0.1), kit, now=datetime(2026, 12, 4, 7, tzinfo=timezone.utc))
    assert cheap and not any(x["right"] for x in cheap) and all(x["saved"] < 0 for x in cheap)


# ------------------------------------------------------------------------------------------ the flag
def calls_of(call, n_days, per_day, wrong_per_day, last=date(2026, 12, 12), group="leather"):
    out = []
    for k in range(n_days):
        d = (last - timedelta(days=k)).isoformat()
        for j in range(per_day):
            out.append({"day": d, "group": group, "good": f"g{j}", "item": j, "call": call,
                        "right": j >= wrong_per_day, "saved": -50.0 if j < wrong_per_day else 20.0})
    return out


def calls_by_day(first, right_per_day, call=HS.SELL_DAILY, per_day=4):
    """One call type's calls from `first` on, day k right on round(right_per_day[k] * per_day) of its calls."""
    out = []
    for k, share in enumerate(right_per_day):
        d = (first + timedelta(days=k)).isoformat()
        n_right = round(share * per_day)
        for j in range(per_day):
            out.append({"day": d, "group": "leather", "good": f"g{j}", "item": j, "call": call,
                        "right": j < n_right, "saved": 20.0 if j < n_right else -50.0})
    return out


def test_unreliable_flag_needs_its_hit_range_below_half_and_enough_days():
    """P5 (red team Dec 15, R14): the flag reads the day-clustered 90% hit range of the last 3 weeks, over two
    7-day blocks or more (batch means): a majority vote on a few days no longer flags a call."""
    as_of = date(2026, 12, 20)
    bad = calls_of(HS.SELL_DAILY, 15, 3, 2)                     # 30 wrong of 45 on 15 days
    s = CR.summarize(bad, [], as_of)[HS.SELL_DAILY]
    assert s["unreliable"] and s["recent_n"] == 45 and s["recent_range"][1] < 0.5
    assert s["range"] is not None and s["range"][1] < 0
    short = calls_of(HS.SELL_DAILY, 6, 3, 2)                    # 12 wrong of 18, but in one 7-day block
    assert not CR.summarize(short, [], as_of)[HS.SELL_DAILY]["unreliable"]
    few = calls_of(HS.SELL_DAILY, 15, 1, 1)[:11]                # 11 calls: not enough
    assert not CR.summarize(few, [], as_of)[HS.SELL_DAILY]["unreliable"]
    even = calls_of(HS.SELL_DAILY, 15, 4, 2)                    # half wrong: not more wrong than right
    assert not CR.summarize(even, [], as_of)[HS.SELL_DAILY]["unreliable"]
    old = calls_of(HS.SELL_DAILY, 15, 3, 2, last=date(2026, 11, 20))   # wrong, but over three weeks ago
    assert not CR.summarize(old, [], as_of)[HS.SELL_DAILY]["unreliable"]
    # a few bad days among good ones: the range holds one half, no flag
    mixed = calls_by_day(date(2026, 11, 26), [0.25 if k % 4 == 0 else 0.75 for k in range(18)])
    assert not CR.summarize(mixed, [], as_of)[HS.SELL_DAILY]["unreliable"]
    kit = [{"day": (date(2026, 12, 19) - timedelta(days=k)).isoformat(), "right": k % 7 == 0, "saved": -10.0,
            "evening": 1.0, "outside": 2.0} for k in range(21)]
    assert CR.summarize([], kit, as_of)[CR.KIT]["unreliable"]
    assert not CR.summarize([], kit[:9], as_of)[CR.KIT]["unreliable"]    # 9 days: under MIN_KIT_DAYS


def test_the_flag_has_hysteresis_and_replays_the_same_on_any_later_day():
    """Once on, the flag stays on while the range straddles one half and clears only when its lower end is above
    it; each day's reading uses only the calls closed by that day, so a later build replays the same past."""
    first = date(2026, 11, 1)
    shares = [0.25] * 18 + [0.25 if k % 2 else 0.75 for k in range(24)] + [1.0] * 24
    calls = calls_by_day(first, shares)
    hist = CR.flag_history(calls, HS.SELL_DAILY, first + timedelta(days=len(shares) + 7))
    states = [f for _, f in hist]
    on = states.index(True)
    assert all(states[on:on + 20])                              # the mediocre stretch does not clear it
    assert not states[-1]                                       # the good stretch does
    assert sum(1 for a, b in zip(states, states[1:]) if a != b) == 2
    s = CR.summarize(calls, [], first + timedelta(days=len(shares) + 7))[HS.SELL_DAILY]
    assert s["flips"] == 2 and not s["unreliable"]
    # the same days read the same whatever the day the record is built on
    mid = first + timedelta(days=40)
    early = CR.flag_history([c for c in calls if CR._day(c["day"], CR.FWD_DAYS - 1) < mid.isoformat()],
                            HS.SELL_DAILY, mid)
    assert early == hist[:len(early)]


def test_an_unreliable_call_is_flagged_instead_of_made():
    as_of = date(2026, 12, 20)
    calls = calls_of(HS.SELL_DAILY, 15, 3, 2)
    summ = CR.summarize(calls, [], as_of)
    rec = {"as_of": as_of, "house": 114, "calls": calls, "kit": [], "summary": summ,
           "unreliable": [t for t in CR.TYPES if summ[t]["unreliable"]]}
    hs = {"rows": [{"group": "leather", "good": "Rugged Leather", "item": 1, "price": 1400, "call": HS.SELL_DAILY,
                    "drift": -0.2, "houses": 7, "h_down": 7, "h_fall10": 7, "supply": 0.0},
                   {"group": "herb", "good": "Dreamfoil", "item": 2, "price": 9000, "call": HS.HOLD,
                    "drift": 0.2, "houses": 7, "h_down": 0, "h_fall10": 0, "supply": 0.0}],
          "n_days": 12, "first": "2026-12-01", "last": "2026-12-12", "house": 114}
    shown = CR.demote(hs, rec)
    by = {r["good"]: r for r in shown["rows"]}
    assert by["Rugged Leather"]["call"] == CR.UNRELIABLE and by["Dreamfoil"]["call"] == HS.HOLD
    text = "\n".join(CR.sell_lines(shown, rec))
    assert "**Hold**: Dreamfoil" in text and "Sell each day you log in**: Rugged" not in text
    assert "Not called" in text and "Rugged Leather" in text
    co = CR.callout(rec)
    assert co and "right 15 of 45" in co and "no longer makes that call" in co and "not called" in co
    r = {"hold_sell": shown, "call_record": rec}
    assert CR.falling(r) == []                                  # the falling callout says "sell each day": held back
    page = coach.callouts(r)
    assert page and page[0] == co and not any("fall 10%" in c or "falls 10%" in c for c in page)
    block = "\n".join(CR.lines(rec))
    assert "Sell-each-day calls on leather: right 15 of 45" in block and "**Unreliable now.**" in block
    # Nixxle: the demoted good earns no "sell your ..." callout, and the card carries the page's callout as it is
    inv = {"chars": {}}
    assert cd.held_goods(inv, META, shown, 0) == []
    assert co in " ".join(r_ for r_ in coach.callouts(r))


def test_record_block_reads_on_a_synthetic_market():
    calls = CR.replay(daily(), META, AS_OF)
    kit = CR.kit_days(hourly(days=6), {11: 8, 12: 4, 13: 4}, now=datetime(2026, 12, 7, 7, tzinfo=timezone.utc))
    summ = CR.summarize(calls, kit, AS_OF)
    rec = {"as_of": AS_OF, "house": 114, "calls": calls, "kit": kit, "summary": summ, "unreliable": []}
    out = CR.lines(rec)
    assert out[0].startswith("## How these calls have done") and 2 <= len(out) - 1 <= 4
    text = "\n".join(out)
    assert "Sell-each-day calls on leather: right" in text and "Hold calls on herbs: right" in text
    assert "saved about" in text and "6 of 6 days" in text
    assert CR.callout(rec) is None and CR.demote({"rows": []}, rec) == {"rows": []}


def test_the_kit_rules_callout_says_what_changes():
    """R15: the page gives no evening advice, so the kit rule's callout must not say the page stops making a call."""
    as_of = date(2026, 12, 20)
    kit = [{"day": (date(2026, 12, 19) - timedelta(days=k)).isoformat(), "right": k % 7 == 0, "saved": -10.0,
            "evening": 1.0, "outside": 2.0} for k in range(21)]
    summ = CR.summarize([], kit, as_of)
    rec = {"as_of": as_of, "house": 114, "calls": [], "kit": kit, "summary": summ,
           "unreliable": [t for t in CR.TYPES if summ[t]["unreliable"]]}
    assert rec["unreliable"] == [CR.KIT]
    co = CR.callout(rec)
    assert "evening rule" in co and "has been wrong lately" in co and "nothing on it changes" in co
    assert "no longer makes" not in co and "does not make" not in co
    assert CR.demote({"rows": [{"call": HS.HOLD, "good": "x"}]}, rec)["rows"][0]["call"] == HS.HOLD
