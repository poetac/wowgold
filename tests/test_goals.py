"""The goals after riding (owner, Dec 13): fast leveling to 60 for the raid week, and the weekly gold scoreboard."""

from __future__ import annotations

from datetime import datetime, timezone

from wowgold import plan as P
from wowgold import site

NOW = datetime(2026, 12, 13, 18, 0, tzinfo=timezone.utc)      # 11 am Phoenix, Dec 13
LEVELING = {"target_level": 60, "by": "2027-01-12", "pace_days": 10}
# his real level history from Dec 1 (38) to the day after he bought riding (44)
LEVELS = [["2026-12-01", 38], ["2026-12-03", 39], ["2026-12-05", 39], ["2026-12-07", 40], ["2026-12-09", 41],
          ["2026-12-10", 41], ["2026-12-11", 42], ["2026-12-12", 44]]
CAPITAL = {"reserve_goals": [{"id": "riding40", "name": "Riding", "gold": 90, "reserve": True, "done": True, "done_on": "2026-12-12"},
                             {"id": "riding60", "name": "Epic", "gold": 1100, "reserve": False, "done": False}],
           "goals": {"leveling": LEVELING, "gold": {"week_days": 7}}}


def test_leveling_status_reads_the_slope_over_the_window_and_the_raid_date():
    lv = P.leveling_status(LEVELS, NOW, LEVELING)
    assert lv["level"] == 44 and lv["target"] == 60 and lv["by"] == "2027-01-12" and lv["days_left"] == 30
    assert 0.45 < lv["pace_day"] < 0.55                       # the Dec 1 point is outside the 10-day window
    assert lv["need_day"] == round(16 / 30, 3)
    assert lv["eta"] == "2027-01-15" and lv["on_track"] is False and lv["done"] is False


def test_leveling_status_without_enough_points_has_no_pace_and_at_60_is_done():
    lv = P.leveling_status([["2026-12-12", 44], ["2026-12-13", 44]], NOW, LEVELING)
    assert lv["pace_day"] is None and lv["eta"] is None and lv["on_track"] is None and lv["need_day"] is not None
    assert "after 3 days" in P.leveling_step(lv)["detail"]
    assert P.leveling_status([], NOW, LEVELING) is None and P.leveling_status(LEVELS, NOW, {}) is None
    done = P.leveling_status([["2026-12-12", 60]], NOW, LEVELING)
    assert done["done"] is True and P.leveling_step(done)["title"].endswith("you made 60")
    fast = P.leveling_status([["2026-12-03", 40], ["2026-12-08", 44], ["2026-12-13", 50]], NOW, LEVELING)
    assert fast["on_track"] is True and fast["eta"] < "2027-01-12"
    assert P.leveling_step(fast)["detail"].endswith(": on track.")


def test_gold_counts_the_week_from_the_riding_purchase_not_before_it():
    pts = [["2026-12-06", 300_000], ["2026-12-09", 520_000], ["2026-12-11", 660_878], ["2026-12-12", 11_274]]
    gd = P.gold_status(pts, CAPITAL, NOW)
    assert gd["have"] == 11_274 and gd["week"] == 0 and gd["since"] == "2026-12-12"     # from 11274, not 660878
    assert gd["pace_day"] is None and gd["short"] is True
    assert P.gold_step(gd)["title"] == "Gold: 1g 12s, even since Dec 12"
    later = P.gold_status(pts + [["2026-12-13", 31_274], ["2026-12-14", 61_274]], CAPITAL, NOW.replace(day=14))
    assert later["week"] == 50_000 and later["pace_day"] == 25_000
    assert P.gold_step(later)["title"] == "Gold: 6g 12s, +5g since Dec 12"
    # without a done goal it is the plain last week
    free = P.gold_status(pts, {"goals": {"gold": {"week_days": 7}}}, NOW)
    assert free["since"] == "2026-12-06" and free["week"] == 11_274 - 300_000 and free["short"] is False
    assert P.gold_status([], CAPITAL, NOW) is None


def test_next10_leads_with_leveling_then_gold_after_the_actions_when_no_reserve_goal():
    plan = {"generated": NOW.isoformat(), "capital": {"gold": 11_274, "reserve_goal": None},
            "sell_batch": {"gold": 30_000, "text": "Post 2 items.", "count": 2, "minutes": 2, "clears": True},
            "sell": [{"item": 1, "name": "A", "qty": 1, "price": 15_000}, {"item": 2, "name": "B", "qty": 1, "price": 15_000}],
            "farm": {"loops": [{"title": "Herbs", "detail": "Pick them.", "minutes": 6, "gold": 20_000, "safe": True}]}}
    pts = [["2026-12-11", 660_878], ["2026-12-12", 11_274]]
    n10 = P.next10(plan, pts, levels=LEVELS, capital_cfg=CAPITAL)
    kinds = [s["kind"] for s in n10["steps"]]
    assert kinds == ["ah", "farm", "leveling", "gold"] and n10["riding"] is None
    assert n10["leveling"]["level"] == 44 and n10["gold"]["week"] == 0
    lines = P.next10_text(n10)
    assert len(lines) == 2 and lines[0].startswith("1. ")                # the meters are not numbered steps
    meters = P.next10_meters(n10)
    assert meters[0].startswith("**Level 44 → 60**") and "raid week Jan 12" in meters[0] and meters[1].startswith("**Gold:")
    brief = P.discord_brief({**plan, "next10": n10})["embeds"][0]["description"]
    assert "Level 44 → 60" in brief and "Gold: 1g 12s" in brief
    # without the goals block (old callers) nothing changes
    assert [s["kind"] for s in P.next10(plan, pts, levels=LEVELS)["steps"]] == ["ah", "farm"]


def test_next10_keeps_the_riding_meter_while_a_reserve_goal_is_open():
    plan = {"generated": NOW.isoformat(), "capital": {"gold": 140_000, "reserve_goal": {"name": "Riding", "gold": 900_000, "level": 40}}}
    n10 = P.next10(plan, [["2026-12-11", 100_000], ["2026-12-12", 120_000]], levels=LEVELS, capital_cfg=CAPITAL)
    assert n10["steps"][-1]["kind"] == "riding" and n10["leveling"] is None and n10["gold"] is None


def test_addon_next10_exports_the_compact_goal_keys():
    n10 = P.next10({"generated": NOW.isoformat(), "capital": {"gold": 11_274}}, [["2026-12-12", 11_274]],
                   levels=LEVELS, capital_cfg=CAPITAL)
    a = site.addon_next10(n10)
    assert a["lv"] == {"l": 44, "t": 60, "b": "2027-01-12", "p": 50, "n": 53, "e": 33, "d": 30, "o": 0}
    assert a["gd"] == {"h": 11_274, "w": 0, "s": "2026-12-12"}                  # no pace yet: `p` left out
    assert all(isinstance(v, int) for k, v in a["lv"].items() if k != "b")
    # unknown values are left out, and the meters alone are enough for a record
    only = site.addon_next10({"steps": [], "leveling": {"level": 44, "target": 60, "pace_day": None, "on_track": None},
                              "gold": {"have": 5, "week": -3, "pace_day": 2, "since": "2026-12-12"}})
    assert only["lv"] == {"l": 44, "t": 60} and only["gd"] == {"h": 5, "w": -3, "p": 2, "s": "2026-12-12"}
    assert site.addon_next10({"steps": []}) == {}
