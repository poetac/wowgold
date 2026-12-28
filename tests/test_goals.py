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


def test_leveling_status_counts_xp_so_the_bigger_levels_ahead_take_longer():
    lv = P.leveling_status(LEVELS, NOW, LEVELING)
    assert lv["level"] == 44 and lv["target"] == 60 and lv["by"] == "2027-01-12" and lv["days_left"] == 30
    assert lv["basis"] == "history" and lv["hours"] is None
    # 0.5 levels a day in the 40s is about 48k XP a day; the levels from 44 to 60 average 160k, so the straight line
    # through his levels (Jan 15, the meter before Dec 14) was three weeks early
    assert 45_000 < lv["history"]["xp_day"] < 50_000
    assert lv["eta"] == lv["history"]["eta"] == "2027-02-04" and lv["on_track"] is False
    assert 0.28 < lv["pace_day"] < 0.31                       # levels a day at the levels ahead: togo / pace = days
    assert lv["need_day"] == round(16 / 30, 3) and lv["done"] is False
    assert lv["xp_left"] == 2_480_600                         # halfway through 44 to the start of 60


def test_the_hours_he_plays_set_the_date_and_his_recent_pace_stands_beside_it():
    cfg = {**LEVELING, "hours_week": [30, 40], "pace_days": 5}
    lv = P.leveling_status(LEVELS, NOW, cfg, char={"level": 44, "xp": 0, "xpMax": 111_800})
    hrs = lv["hours"]
    assert lv["basis"] == "hours" and hrs["rate"] == "prior" and hrs["week"] == [30.0, 35.0, 40.0]
    assert lv["xp_left"] == 2_536_500 and 50 < hrs["left"] < 60     # the bracket prior: 40k an hour to 50, 51k after
    late, mid, early = hrs["dates"]
    assert early < mid < late and lv["eta"] == mid and lv["on_track"] is True
    assert lv["history"]["window"] == 5 and lv["history"]["eta"] > mid
    step = P.leveling_step(lv)
    assert step["title"] == f"Level 44 of 60: about {P.riding_mod.describe_day(mid)} at 35 hours a week"
    assert "hours of play left (2.5M XP at about" in step["detail"] and "a guide's rate" in step["detail"]
    assert "At your last 5 days' pace" in step["detail"] and step["detail"].endswith(": on track.")
    assert site.whole_sentences(step["detail"], 320).endswith("on track.") or len(step["detail"]) > 320
    assert "at 35 hours a week" in P.next10_meters({"leveling": lv})[0]
    # his own XP samples replace the guide's rate: 2 hours of 15-minute samples at 60k an hour
    t0 = 1_797_000_000
    samples = [{"k": "xp", "t": t0 + i * 900, "lvl": 44, "xp": i * 15_000, "max": 111_800} for i in range(8)]
    samples += [{"k": "xp", "t": t0 + 8 * 900, "lvl": 45, "xp": 120_000 - 111_800, "max": 117_500}]
    own = P.leveling_status(LEVELS, NOW, {**cfg, "measured_min_hours": 2, "measured_min_days": 1},
                            char={"level": 44, "xp": 0, "xpMax": 111_800}, progress=samples)
    assert own["hours"]["rate"] == "measured" and own["hours"]["xp_hour"] == 60_000 and own["hours"]["measured_hours"] == 2.0
    assert own["hours"]["left"] < hrs["left"] and "your own 60k XP an hour" in P.leveling_step(own)["detail"]
    # the addon gets hours left, the hours a week and the rate
    m = site.addon_next10({"steps": [], "leveling": own})["lv"]
    assert m["h"] == round(own["hours"]["left"]) and m["w"] == 35 and m["x"] == 60_000 and m["m"] == 1
    assert "h" not in site.addon_next10({"steps": [], "leveling": P.leveling_status(LEVELS, NOW, LEVELING)})["lv"]


def test_his_played_history_replaces_the_guides_rate_until_his_samples_sync():
    """Dec 14: RestedXP's /played per level put him at 22.5k XP an hour in the 40s (levels 42-46), not the guide's 40k:
    the settings' `xp_hour` is his history, named as his own, and later than the guide's date. His samples still win."""
    from wowgold.config import Settings

    played = Settings.load().raw["capital"]["goals"]["leveling"]
    assert played["xp_hour"] == {40: 22500, 50: 28700}
    cfg = {**LEVELING, "hours_week": [30, 40], "pace_days": 5}
    char = {"level": 47, "xp": 6020, "xpMax": 129_100}
    guide = P.leveling_status(LEVELS, NOW, cfg, char=char)
    own = P.leveling_status(LEVELS, NOW, {**cfg, "xp_hour": played["xp_hour"], "xp_hour_from": played["xp_hour_from"]},
                            char=char)
    hrs = own["hours"]
    assert hrs["rate"] == "played" and hrs["rate_from"] == "your logged-in hours at levels 42-46, AFK included"
    assert hrs["left"] > 1.7 * guide["hours"]["left"]                              # about 1.8x the guide's hours
    assert own["eta"] > guide["eta"]
    assert "from your logged-in hours at levels 42-46, AFK included" in P.leveling_step(own)["detail"]
    assert site.addon_next10({"steps": [], "leveling": own})["lv"]["m"] == 1        # the addon says "(yours)"
    t0 = 1_797_000_000
    samples = [{"k": "xp", "t": t0 + i * 900, "lvl": 47, "xp": 6020 + i * 7_500, "max": 129_100} for i in range(9)]
    mine = P.leveling_status(LEVELS, NOW, {**cfg, "xp_hour": played["xp_hour"], "measured_min_hours": 2,
                                           "measured_min_days": 1}, char=char, progress=samples)
    assert mine["hours"]["rate"] == "measured" and mine["hours"]["xp_hour"] == 30_000


def test_a_few_hours_of_samples_do_not_replace_his_played_history():
    """Dec 17: 2.1 hours of XP samples (1.75 of them an evening of professions at 0 XP) read as 7.5k XP an hour and put
    60 on Feb 12 in the brief and the addon, while the coach page's measured rates called them too few hours (8 over
    3 days). The same bar holds here: under it his /played history keeps the date."""
    from wowgold.config import Settings

    played = Settings.load().raw["capital"]["goals"]["leveling"]
    assert played["measured_min_hours"] == 8 and played["measured_min_days"] == 3
    cfg = {**LEVELING, "hours_week": [30, 40], "pace_days": 5, "xp_hour": played["xp_hour"],
           "measured_min_hours": played["measured_min_hours"], "measured_min_days": played["measured_min_days"]}
    char = {"level": 47, "xp": 6020, "xpMax": 129_100}
    t0 = 1_797_000_000
    idle = [{"k": "xp", "t": t0 + i * 900, "lvl": 47, "xp": 6020, "max": 129_100} for i in range(8)]  # 1.75 h, 0 XP
    play = [{"k": "xp", "t": t0 + 86_400 + i * 900, "lvl": 47, "xp": 6020 + i * 5_000, "max": 129_100} for i in range(2)]
    thin = P.leveling_status(LEVELS, NOW, cfg, char=char, progress=idle + play)
    assert thin["hours"]["rate"] == "played" and thin["hours"]["sampled_hours"] == 2.0
    base = P.leveling_status(LEVELS, NOW, cfg, char=char)
    assert thin["eta"] == base["eta"]
    # eight hours over three days: his own rate wins
    many = [{"k": "xp", "t": t0 + d * 86_400 + i * 900, "lvl": 47, "xp": 6020 + d * 40_000 + i * 3_000,
             "max": 129_100} for d in range(3) for i in range(13)]
    own = P.leveling_status(LEVELS, NOW, cfg, char=char, progress=many)
    assert own["hours"]["rate"] == "measured" and own["hours"]["measured_hours"] == 9.0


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
    # Dec 16: one high day no longer turns a gain into a loss a day (the slope said -1g 46s, the week +91s)
    real = [["2026-12-12", 76_762], ["2026-12-13", 250_604], ["2026-12-14", 73_436], ["2026-12-15", 85_886],
            ["2026-12-16", 85_886]]
    dec16 = P.gold_status(pts[:-1] + real, CAPITAL, NOW.replace(day=16))
    assert dec16["week"] == 9_124 and dec16["pace_day"] == 2_281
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
    # an event that started yesterday is under way (Dec 16: "Feast of Winter Veil in -1 days")
    ev = {"name": "Feast of Winter Veil", "in_days": -1.2, "prep": "Holiday items get a bump."}
    fields = P.discord_brief({**plan, "next10": n10, "events": [ev]})["embeds"][0]["fields"]
    assert fields[-1]["value"].startswith("Feast of Winter Veil under way:")
    fields = P.discord_brief({**plan, "next10": n10, "events": [{**ev, "in_days": 3.4}]})["embeds"][0]["fields"]
    assert fields[-1]["value"].startswith("Feast of Winter Veil in 3 days:")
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
    assert a["lv"] == {"l": 44, "t": 60, "b": "2027-01-12", "p": 29, "n": 53, "e": 53, "d": 30, "o": 0}   # XP-counted (Dec 14)
    assert a["gd"] == {"h": 11_274, "w": 0, "s": "2026-12-12"}                  # no pace yet: `p` left out
    assert all(isinstance(v, int) for k, v in a["lv"].items() if k != "b")
    # unknown values are left out, and the meters alone are enough for a record
    only = site.addon_next10({"steps": [], "leveling": {"level": 44, "target": 60, "pace_day": None, "on_track": None},
                              "gold": {"have": 5, "week": -3, "pace_day": 2, "since": "2026-12-12"}})
    assert only["lv"] == {"l": 44, "t": 60} and only["gd"] == {"h": 5, "w": -3, "p": 2, "s": "2026-12-12"}
    assert site.addon_next10({"steps": []}) == {}


def test_xp_table_is_classics_and_his_samples_skip_time_away():
    from wowgold import xp
    assert xp.total(60) == 4_084_700                          # the "XP to 60" Forever guides publish
    assert xp.left(59, 0.5) == 104_900 and xp.left(60, 0.0) == 0
    assert round(xp.TO_NEXT[59] / xp.TO_NEXT[40], 1) == 2.3
    # 40k an hour below 50, 51k from 50: 49 to 51 is 141,200 / 40k + 147,500 / 51k hours
    assert abs(xp.hours_left(49, 0.0, 51) - (141_200 / 40_000 + 147_500 / 51_000)) < 1e-9
    assert xp.hours_left(49, 0.0, 51, xp_hour=50_000) == (141_200 + 147_500) / 50_000
    t0 = 1_797_000_000
    rows = [{"k": "xp", "t": t0 + i * 900, "lvl": 50, "xp": i * 12_500, "max": 147_500} for i in range(9)]
    # a night away: the gap of 10 hours counts as no play, so the rate stays 50k an hour
    rows += [{"k": "xp", "t": t0 + 8 * 900 + 36_000 + i * 900, "lvl": 50, "xp": 110_000 + i * 12_500, "max": 147_500}
             for i in range(3)]
    rows += [{"k": "rep", "t": t0 + 5, "lvl": 50, "xp": 0}, {"k": "xp", "t": "bad"}]
    got = xp.measured_rate(rows)
    assert got["xp_hour"] == 50_000 and got["hours"] == 2.5
    assert xp.measured_rate(rows[:4]) is None                 # under two hours seen: no rate yet


def test_rested_bar_is_measured_from_his_samples_and_called_when_questing_leaves_it():
    """Dec 18: his priest held 63k rested (half of level 47) while questing spent 6k of it in 37k XP; the bar
    refilled about 22k a day away. The leveling step says so, with the XP it is worth by the raid date."""
    from wowgold import xp
    t0, mx = 1_797_000_000, 129_100
    rows = [{"k": "xp", "t": t0, "lvl": 47, "xp": 6_000, "max": mx, "rest": 10_000},
            # a day away in an inn: +22k rest, the same XP
            {"k": "xp", "t": t0 + 86_400, "lvl": 47, "xp": 6_000, "max": mx, "rest": 32_000},
            # two hours of questing, a sample every 15 minutes: 40k XP, 4k of the rest spent on kills
            *[{"k": "xp", "t": t0 + 86_400 + i * 900, "lvl": 47, "xp": 6_000 + i * 5_000, "max": mx,
               "rest": 32_000 - i * 500} for i in range(1, 9)],
            # samples from before the addon carried the rest are left out
            {"k": "xp", "t": t0 - 3_600, "lvl": 47, "xp": 6_000, "max": mx}]
    got = xp.rested_use(rows)
    assert abs(got["day_frac"] * mx - 22_000) < 1 and got["away_hours"] == 24.0
    assert got["spent"] == 4_000 and got["gained"] == 40_000 and got["play_hours"] == 2.0
    # a bar at the cap does not read as a bar that stopped growing
    capped = [{"k": "xp", "t": t0, "lvl": 47, "xp": 0, "max": mx, "rest": 228_000},
              {"k": "xp", "t": t0 + 86_400, "lvl": 47, "xp": 0, "max": mx, "rest": 232_380}]
    assert xp.rested_use(capped)["day_frac"] is None
    assert xp.rested_use([]) is None

    char = {"level": 47, "xp": 46_000, "xpMax": mx, "xpRested": 28_000}
    levels = [["2026-12-14", 47], ["2026-12-15", 47], ["2026-12-16", 47], ["2026-12-17", 47], ["2026-12-18", 47]]
    lv = P.leveling_status(levels, datetime(2026, 12, 18, 18, tzinfo=timezone.utc), LEVELING, char, rows)
    r = lv["rested"]
    assert r["xp"] == 28_000 and r["day"] == 22_000 and r["spent"] == 4_000
    assert r["to_raid"] == 28_000 + 22_000 * lv["days_left"]
    assert r["cap_days"] == round((xp.REST_CAP * mx - 28_000) / 22_000, 1)
    step = P.leveling_step(lv)
    assert "Rested: 28k XP (22% of a level), and time away adds about 22k a day" in step["detail"]
    assert "spent 4k of it in 40k XP, so start a session with a dungeon" in step["detail"]
    assert "about 578k extra XP by Jan 12" in step["detail"]
    # under a tenth of a level, or no bar synced: no line
    assert P.rested_line({"xp": 5_000, "of_level": 0.04}) is None
    assert P.leveling_status(levels, NOW, LEVELING, {"level": 47, "xp": 0, "xpMax": mx}, rows)["rested"] is None


# Accountant Classic's days for the priest, Dec 14-17, 2026 (minutes online by local hour), as synced
ACCT = {"2026-12-14": {"min": 84, "hours": {"19": 48, "20": 36, "21": 0}},
        "2026-12-15": {"min": 1, "hours": {"21": 1}},
        "2026-12-16": {"min": 76, "hours": {"11": 12, "15": 13, "23": 51}},
        "2026-12-17": {"min": 103, "hours": {"0": 60, "1": 36, "20": 5, "21": 2}}}
DEC18 = datetime(2026, 12, 18, 18, 30, tzinfo=timezone.utc)   # 11:30 am Phoenix, before he plays


def test_played_week_counts_his_logged_in_hours_from_the_hour_accountant_started():
    pw = P.played_week(ACCT, DEC18)
    # 264 minutes from Dec 14 7 pm (the install) to the end of Dec 17: 3.2 days; this morning has no minutes yet
    assert pw["hours"] == 4.4 and pw["days"] == 3.2 and pw["since"] == "2026-12-14"
    assert pw["hours_week"] == 9.6
    # too few days of records: no measured hours (the stated hours stand)
    assert P.played_week(ACCT, datetime(2026, 12, 17, 12, tzinfo=timezone.utc)) is None
    assert P.played_week({}, DEC18) is None and P.played_week(ACCT, None) is None
    # a day he plays counts by the share of it gone by; days outside the 7-day window drop out
    later = {**ACCT, "2026-12-18": {"min": 120, "hours": {"9": 60, "10": 60}}}
    assert P.played_week(later, DEC18)["hours"] == 6.4 and P.played_week(later, DEC18)["days"] == 3.7
    far = P.played_week(ACCT, datetime(2026, 12, 25, 18, 30, tzinfo=timezone.utc))
    assert far["since"] == "2026-12-19" and far["hours"] == 0.0 and far["hours_week"] == 0.0


def test_the_hours_he_actually_plays_set_the_level_60_date_not_the_hours_he_expected():
    cfg = {**LEVELING, "hours_week": [30, 40], "pace_days": 5, "xp_hour": {40: 22500, 50: 28700}}
    levels = [["2026-12-14", 47], ["2026-12-16", 47], ["2026-12-18", 47]]
    char = {"level": 47, "xp": 52_440, "xpMax": 129_100}
    stated = P.leveling_status(levels, DEC18, cfg, char)
    pw = P.played_week(ACCT, DEC18)
    lv = P.leveling_status(levels, DEC18, cfg, char, played=pw)
    assert stated["hours"]["week_from"] == "stated" and stated["on_track"] is True      # Jan 2 at 35 a week
    assert lv["hours"]["week_from"] == "played" and lv["hours"]["week"] == [9.6, 9.6, 9.6]
    assert lv["eta"] > "2027-02-01" and lv["on_track"] is False and lv["played"]["since"] == "2026-12-14"
    # what Jan 12 asks: the hours left over the weeks left, logged in
    assert abs(lv["hours"]["need_week"] - lv["hours"]["left"] / (lv["days_left"] / 7)) < 0.1
    assert 20 < lv["hours"]["need_week"] < 25
    step = P.leveling_step(lv)
    assert "at your 9.6 hours a week" in step["title"]
    assert "logged in about 9.6 hours a week on this character since Dec 14" in step["detail"]
    assert f"the raid week of Jan 12 needs about {lv['hours']['need_week']:g} hours a week (" in step["detail"]
    assert step["detail"].startswith("You were logged in")
    assert "levels a day" not in step["detail"] and "Behind, so leveling comes before gold work." in step["detail"]
    # hours_from: stated keeps what he said
    assert P.leveling_status(levels, DEC18, {**cfg, "hours_from": "stated"}, char, played=pw)["hours"]["week_from"] == "stated"
    # a week with no play logged: no date from hours, behind
    none = P.leveling_status(levels, DEC18, cfg, char, played={**pw, "hours_week": 0.0})
    assert none["hours"]["dates"][1] is None and none["on_track"] is False
    assert "no play logged" in P.leveling_step(none)["title"]


BUDGET_CAPITAL = {**CAPITAL, "reserve_goals": CAPITAL["reserve_goals"] + [
    {"id": "tailoring230", "name": "Tailoring", "gold": 45, "reserve": False, "done": False}],
    "goals": {**CAPITAL["goals"], "tailoring_switch": {"gold": 40},
              "gold": {"week_days": 7, "budget": {"by": "2027-01-12", "lines": [
                  {"id": "training", "name": "class training", "gold": 60, "estimate": True},
                  {"id": "tailoring", "name": "the Tailoring switch", "goal": "tailoring_switch",
                   "done_with": "tailoring230"},
                  {"id": "raid-core", "name": "the raid kit's core", "shopping": "raid-week-1", "groups": ["core"]},
                  {"id": "gone", "name": "a list that is gone", "shopping": "nope"},
                  {"id": "bought", "name": "bought already", "gold": 5, "done": True}]}}}}
SHOPPING = {"lists": [{"id": "raid-week-1", "lines": [
    {"group": "core", "kit": True, "cost": 150_000}, {"group": "core", "kit": True, "cost": 50_000},
    {"group": "core", "kit": True, "cost": 0},                    # held already
    {"group": "extra", "kit": True, "cost": 60_000},              # not in the line's groups
    {"group": "later", "kit": False, "cost": 20_000}]}]}
DEC19 = datetime(2026, 12, 19, 18, 0, tzinfo=timezone.utc)


def test_the_gold_budget_sets_the_raid_dates_buys_against_his_pace_in_order():
    gd = {"have": 102_239, "pace_day": 4_246, "week": 25_477, "since": "2026-12-12", "short": True}
    b = P.budget_status(BUDGET_CAPITAL, gd, SHOPPING, DEC19)
    assert [ln["id"] for ln in b["lines"]] == ["training", "tailoring", "raid-core"]
    assert [ln["gold"] for ln in b["lines"]] == [600_000, 400_000, 200_000] and b["need"] == 1_200_000
    assert b["days_left"] == 24 and b["at_by"] == 102_239 + 4_246 * 24
    assert not any(ln["covered"] for ln in b["lines"]) and b["short"] == 1_200_000 - b["at_by"]
    assert b["more_day"] == -(-b["short"] // 24)
    # the day his pace reaches each running sum
    assert b["lines"][0]["when"] == "2027-04-16"       # 118 days from Dec 19
    gd["budget"] = b
    st = P.gold_step(gd)
    assert st["detail"].startswith("Before Jan 12 your buys come to about 120g: class training 60g (a guess), "
                                   "the Tailoring switch 40g, the raid kit's core 20g. At 42s 46c a day you'll have "
                                   "about 20g by then: not enough for class training yet; all of it needs about ")
    assert site.whole_sentences(st["detail"], 320).startswith("Before Jan 12")
    assert "this pace reaches about 20g" in P.next10_meters({"gold": gd})[0]


def test_the_gold_budget_says_what_it_covers_and_drops_a_goal_once_done():
    done = {**BUDGET_CAPITAL, "reserve_goals": [{**g, "done": True} if g["id"] == "tailoring230" else g
                                                for g in BUDGET_CAPITAL["reserve_goals"]]}
    gd = {"have": 500_000, "pace_day": 10_000}
    b = P.budget_status(done, gd, SHOPPING, DEC19)
    assert [ln["id"] for ln in b["lines"]] == ["training", "raid-core"]
    assert b["lines"][0]["covered"] and not b["lines"][1]["covered"]          # 74g by Jan 12: training, not the kit
    assert b["lines"][0]["when"] == "2026-12-29"
    assert "enough for class training;" in P.budget_line(b)
    rich = P.budget_status(done, {"have": 900_000, "pace_day": None}, SHOPPING, DEC19)
    assert rich["short"] == 0 and P.budget_line(rich).endswith("You have it all now.")
    # no pace (or a falling one): his gold now is what he has by then
    flat = P.budget_status(done, {"have": 100_000, "pace_day": -500}, SHOPPING, DEC19)
    assert flat["at_by"] == 100_000 and all(ln["when"] is None for ln in flat["lines"])
    assert "Your gold hasn't grown this week" in P.budget_line(flat)
    # no budget, no gold reading: nothing
    assert P.budget_status(CAPITAL, gd, SHOPPING, DEC19) is None
    assert P.budget_status(BUDGET_CAPITAL, None, SHOPPING, DEC19) is None


def test_attach_budget_rewrites_only_the_gold_step():
    n10 = {"steps": [{"kind": "ah", "title": "Post"}, {"kind": "gold", "title": "Gold", "detail": "x"}],
           "gold": {"have": 102_239, "pace_day": 4_246, "week": 25_477, "since": "2026-12-12", "short": True}}
    assert P.attach_budget(n10, BUDGET_CAPITAL, SHOPPING, DEC19)["need"] == 1_200_000
    assert n10["steps"][0] == {"kind": "ah", "title": "Post"}
    assert n10["steps"][1]["detail"].startswith("Before Jan 12")
    assert P.attach_budget({"steps": []}, BUDGET_CAPITAL, SHOPPING, DEC19) is None


# ---- Dec 19: the buys come due with the levels, the supplies beyond his kits, what the auction house took
LEVEL_CAPITAL = {**BUDGET_CAPITAL, "goals": {**BUDGET_CAPITAL["goals"], "gold": {"week_days": 7, "budget": {
    "by": "2027-01-12", "lines": [
        {"id": "tailoring", "name": "the Tailoring switch", "goal": "tailoring_switch", "done_with": "tailoring230"},
        {"id": "training", "name": "class training", "estimate": True,
         "levels": {48: 5.6, 50: 14.9, 52: 3.8, 54: 4.0, 56: 8.0, 58: 4.4, 60: 17.0}},
        {"id": "raid-core", "name": "the raid kit's core", "shopping": "raid-week-1", "groups": ["core"],
         "from_level": 58}]}}}}
# level 47, 60 forecast for Feb 19 (62 days out) with 24 days to the raid date: about 39% of the XP left by then
SLOW = {"level": 47, "target": 60, "on_track": False, "done": False, "xp_left": 2_129_211, "eta_days": 62, "days_left": 24}


def test_level_by_is_the_level_his_pace_reaches_by_the_date():
    assert P.level_by(None) is None
    assert P.level_by({**SLOW, "on_track": True}) == 60
    assert P.level_by({**SLOW, "done": True}) == 60
    assert P.level_by(SLOW) == 53                       # 39% of 2.13M XP from 47 (41% in) ends inside 53
    assert P.level_by({**SLOW, "eta_days": None}) == 47  # no forecast date: nothing ahead is promised
    assert P.level_by({**SLOW, "days_left": 62}) == 60


def test_the_gold_budget_counts_only_the_levels_his_pace_reaches():
    gd = {"have": 25_914, "pace_day": -8_475}
    b = P.budget_status(LEVEL_CAPITAL, gd, SHOPPING, DEC19, SLOW)
    assert b["level_by"] == 53
    assert [(ln["id"], ln["name"], ln["gold"]) for ln in b["lines"]] == [
        ("tailoring", "the Tailoring switch", 400_000), ("training", "class training to 52", 243_000)]
    assert b["need"] == 643_000
    assert [(ln["id"], ln["from_level"], ln["gold"]) for ln in b["later"]] == [
        ("training", 54, 334_000), ("raid-core", 58, 200_000)]
    line = P.budget_line(b)
    assert line.startswith("Before Jan 12 your buys come to about 64g: the Tailoring switch 40g, "
                           "class training to 52 24g (a guess).")
    assert line.endswith("Waiting for level 54: class training 33g (a guess). "
                         "Waiting for level 58: the raid kit's core 20g.")
    # on track for 60: every level and the raid kit are due
    fast = P.budget_status(LEVEL_CAPITAL, gd, SHOPPING, DEC19, {**SLOW, "on_track": True})
    assert [ln["name"] for ln in fast["lines"]] == ["the Tailoring switch", "class training to 60", "the raid kit's core"]
    assert fast["later"] == [] and fast["need"] == 400_000 + 577_000 + 200_000
    # a level he has passed is paid: at 50 the 48 and 50 ranks are no longer counted
    at50 = P.budget_status(LEVEL_CAPITAL, gd, SHOPPING, DEC19, {**SLOW, "level": 50, "on_track": True})
    assert at50["lines"][1]["gold"] == 372_000
    # without a leveling forecast everything counts, as before
    plain = P.budget_status(LEVEL_CAPITAL, gd, SHOPPING, DEC19)
    assert [ln["name"] for ln in plain["lines"]] == ["the Tailoring switch", "class training", "the raid kit's core"]
    assert plain["later"] == [] and plain["level_by"] is None


KITS = {"level": 47, "levels": {"priest": 47, "mage": 16}, "kits": [
    {"id": "leveling", "cls": "priest", "lines": [
        {"item": 250332, "name": "Cleric's Elixir", "qty": 2, "lo": 45, "hi": 54},
        {"item": 249870, "name": "Sage's Tea", "qty": 10, "lo": 45, "hi": 60},
        {"item": 20747, "name": "Lesser Mana Oil", "qty": 5, "lo": 40, "hi": 60},
        {"item": 13446, "name": "Major Healing Potion", "qty": 10, "lo": 55, "hi": 60},
        {"item": None, "name": "Renamed Potion", "qty": 5, "lo": 1, "hi": 60}]},
    {"id": "mage", "cls": "mage", "lines": [{"item": 929, "name": "Healing Potion", "qty": 10, "lo": 12, "hi": 30}]}]}
KEPT = [
    {"item": 250332, "name": "Cleric's Elixir", "qty": 6, "value": 36_480, "why": "you can use it at your level"},
    {"item": 6050, "name": "Frost Protection Potion", "qty": 9, "value": 21_606, "why": "you can use it at your level"},
    {"item": 249870, "name": "Sage's Tea", "qty": 4, "value": 4_165, "listed": "First raid week", "why": "your list needs it"},
    {"item": 249870, "name": "Sage's Tea", "qty": 16, "value": 16_659, "why": "you can use it at your level"},
    {"item": 20747, "name": "Lesser Mana Oil", "qty": 12, "value": 16_712, "bought": True, "why": "you bought it on Dec 14"},
    {"item": 4589, "name": "Long Elegant Feather", "qty": 10, "value": 15_675, "bought": True, "why": "you bought it on Dec 13"},
    {"item": 8766, "name": "Morning Glory Dew", "qty": 48, "value": 19_198, "why": "a vendor sells it for 8s: use it"},
    {"item": 6365, "name": "Strong Fishing Pole", "qty": 1, "value": 3_800, "why": "a tool you use"},
    {"item": 929, "name": "Healing Potion", "qty": 10, "value": 722, "why": "you can use it at your level"},
    {"item": 3013, "name": "Scroll of Protection", "qty": 1, "value": 25, "why": "you can use it at your level"}]


def test_spare_supplies_are_what_he_holds_that_no_kit_names():
    sp = P.spare_supplies(KEPT, KITS)
    # owner, Dec 27: "i dont want market alerts to sell consumables im holding for my own use": a kit's goods are his
    # stock, however many he keeps (the bank holds extra on purpose), so only what no kit names is spare
    assert [(x["name"], x["qty"], x["value"]) for x in sp["lines"]] == [("Frost Protection Potion", 9, 21_606)]
    assert sp["value"] == 21_606
    # kit goods at any level, a purchase, vendor water, a tool, a scroll worth 25c: never spare
    assert {"Cleric's Elixir", "Sage's Tea", "Lesser Mana Oil", "Long Elegant Feather", "Morning Glory Dew",
            "Strong Fishing Pole", "Healing Potion", "Scroll of Protection"}.isdisjoint(x["name"] for x in sp["lines"])
    assert P.spare_supplies(KEPT, None) is None and P.spare_supplies(KEPT, {"kits": []}) is None
    assert P.spare_supplies([], KITS) is None
    # at 55 the Cleric's Elixir line has ended, yet he drinks the ones he holds: still not spare
    assert P.spare_supplies(KEPT, {**KITS, "levels": {"priest": 55, "mage": 16}})["lines"][0]["name"] == "Frost Protection Potion"


def test_the_gold_step_names_the_spare_supplies_and_what_the_auction_house_took():
    import pandas as pd
    ev = pd.DataFrame([
        {"e": "sold", "net": 6_845, "deposit": 800, "ts": pd.Timestamp("2026-12-19T02:49Z")},
        {"e": "sold", "net": 1_486, "deposit": 156, "ts": pd.Timestamp("2026-12-19T02:49Z")},
        {"e": "sold", "net": 90_000, "deposit": 0, "ts": pd.Timestamp("2026-12-12T09:59Z")},      # the market day before
        {"e": "buy", "total": 37_800, "ts": pd.Timestamp("2026-12-19T02:44Z")},
        {"e": "post", "total": None, "ts": pd.Timestamp("2026-12-19T02:41Z")}])
    flow = P.auction_flow(ev, "2026-12-12")
    assert flow == {"sold": 7_375, "bought": 37_800, "since": "2026-12-12"}
    assert P.auction_flow(ev.iloc[0:0], "2026-12-12") is None and P.auction_flow(ev, None) is None
    assert P.auction_flow(ev, "2026-12-20") is None
    n10 = {"steps": [{"kind": "gold", "title": "Gold", "detail": "x"}], "leveling": SLOW,
           "gold": {"have": 25_914, "pace_day": -8_475, "week": -50_848, "since": "2026-12-12", "short": True}}
    asked = {**LEVEL_CAPITAL, "goals": {**LEVEL_CAPITAL["goals"], "gold": {"week_days": 7, "budget": {
        **LEVEL_CAPITAL["goals"]["gold"]["budget"], "spare": True}}}}
    b = P.attach_budget(n10, asked, SHOPPING, DEC19, spare=P.spare_supplies(KEPT, KITS), flow=flow)
    assert b["spare"]["value"] == 21_606 and b["level_by"] == 53
    d = n10["steps"][0]["detail"]
    assert "The supplies you hold beyond your kits would sell for about " in d and "(9 Frost Protection Potion)" in d
    assert "Cleric's Elixir" not in d                  # a kit's goods are his own stock, never offered for sale
    assert "Your auctions brought 73s 75c and you bought 3g 78s there." in d
    # what he can act on comes before the lines that wait
    assert d.index("The supplies you hold") < d.index("Waiting for level")
    # no budget in settings: the flow still reaches the gold step
    bare = {"steps": [{"kind": "gold", "title": "Gold", "detail": "x"}],
            "gold": {"have": 25_914, "pace_day": None, "week": 0, "since": "2026-12-12"}}
    assert P.attach_budget(bare, CAPITAL, SHOPPING, DEC19, flow=flow) is None
    assert "you bought 3g 78s there" in bare["steps"][0]["detail"]


def test_a_budget_that_is_not_pressing_gives_the_order_and_no_verdict():
    # owner, Dec 19: gold is a longer term goal, and the supplies he holds are his leveling stock
    calm = {**LEVEL_CAPITAL, "goals": {**LEVEL_CAPITAL["goals"], "gold": {"week_days": 7, "budget": {
        **LEVEL_CAPITAL["goals"]["gold"]["budget"], "pressing": False}}}}
    n10 = {"steps": [{"kind": "gold", "title": "Gold", "detail": "x"}], "leveling": SLOW,
           "gold": {"have": 25_914, "pace_day": -8_475, "week": -50_848, "since": "2026-12-12", "short": True}}
    b = P.attach_budget(n10, calm, SHOPPING, DEC19, spare=P.spare_supplies(KEPT, KITS))
    assert b["pressing"] is False and "spare" not in b
    d = n10["steps"][0]["detail"]
    assert d.startswith("Your next buys, in order: the Tailoring switch 40g, class training to 52 24g (a guess). "
                        "Waiting for level 54: class training 33g (a guess).")
    assert "more a day" not in d and "hasn't grown" not in d and "would sell" not in d and "Before Jan 12" not in d
    assert "Buys before" not in " ".join(P.next10_meters(n10))


def test_a_level_up_sample_with_the_old_xp_bar_adds_no_xp():
    """Dec 20: at a level-up the addon wrote the new level beside the old XP and bar ("48, 123,231 of 129,100"
    between "47, 110,253" and "48, 19,572"). Read as level 48 it added a level of XP never earned, twice that day."""
    from wowgold import xp
    t0 = 1_797_800_000
    rows = [{"t": t0 + i * 600, "lvl": lv, "xp": x, "max": m, "k": "xp"} for i, (lv, x, m) in enumerate([
        (47, 100_000, 129_100), (47, 110_253, 129_100), (48, 123_231, 129_100), (48, 19_572, 135_100),
        (48, 30_000, 135_100), (48, 40_000, 135_100), (48, 50_000, 135_100), (48, 60_000, 135_100),
        (48, 70_000, 135_100), (48, 80_000, 135_100), (48, 90_000, 135_100), (48, 100_000, 135_100),
        (48, 110_000, 135_100)])]
    assert xp.sample_level(48, 129_100) == 47 and xp.sample_level(48, 135_100) == 48 and xp.sample_level(48) == 48
    got = xp.measured_rate(rows)
    true_gain = xp.total(48) + 110_000 - (xp.total(47) + 100_000)
    assert got["xp"] == true_gain                       # 139,100, not a level more
    logged = xp.logged_rate(rows, t0, 4.0)
    assert logged["xp"] == true_gain and round(logged["xp_hour"]) == round(true_gain / 4.0)
    assert xp.logged_rate(rows, t0, 1.0) is None and xp.logged_rate(rows, None, 4.0) is None


def test_the_level_date_counts_xp_and_hours_in_the_same_unit():
    """Dec 20: XP an hour from the stretches that earned XP (AFK left out) times logged-in hours a week (AFK in)
    said Jan 2 and "on track"; the XP he earned in his logged-in hours said Jan 21. Both are logged-in hours now."""
    from wowgold import xp
    now = datetime(2026, 12, 20, 23, tzinfo=timezone.utc)
    start = int(datetime(2026, 12, 14, 7, tzinfo=timezone.utc).timestamp())
    rows, t, x = [], start, 10_000.0
    for _day in range(6):                     # 6 days: 1.5 h of 15-minute samples earning XP, then 1 h AFK unsampled
        for _ in range(7):
            rows.append({"t": t, "lvl": 49, "xp": x, "max": 141_200, "k": "xp"})
            t += 900
            x += 4_000
        t += 86_400 - 7 * 900
    played = {"hours_week": 17.5, "hours": 15.0, "days": 6.0, "since": "2026-12-14", "until": "2026-12-20",
              "start_ts": start}
    levels = [[f"2026-12-{d:02d}", 49] for d in range(14, 21)]
    char = {"level": 49, "xp": x, "xpMax": 141_200}
    lv = P.leveling_status(levels, now, {**LEVELING, "by": "2027-01-12"}, char, rows, played)
    h = lv["hours"]
    gained = (6 * 7 - 1) * 4_000             # every sample after the first, across the days
    assert h["rate"] == "logged" and h["xp_hour"] == round(gained / 15.0)
    assert h["active_xp_hour"] == round(xp.measured_rate(rows)["xp_hour"]) and h["active_xp_hour"] > h["xp_hour"]
    assert 0 < h["active_share"] < 1
    step = P.leveling_step(lv)
    assert "a logged-in hour" in step["detail"] and "earned XP" in step["detail"]
