"""The coach page (coach.py) on a small synthetic data branch: the numbers, the callouts, and missing inputs."""
import json
from datetime import date, timedelta
from pathlib import Path

import pandas as pd
import yaml

from wowgold import coach
from wowgold.config import Settings
from wowgold.store import DAILY_COLUMNS, Store

ITEMS = {1: "Major Mana Potion", 2: "Dark Rune", 3: "Greater Cleric's Elixir", 4: "Mooncloth", 5: "Felcloth",
         6: "Large Brilliant Shard", 7: "Soul Dust"}
PRICE = {1: 20_000, 2: 10_000, 3: 5_000, 4: 400_000, 5: 5_000, 6: 20_000, 7: 500}   # copper
DAYS = [(date(2026, 11, 20) + timedelta(days=i)).isoformat() for i in range(23)]       # Nov 20 .. Dec 12


def settings() -> Settings:
    return Settings({"game": {"houses": {"primary": 114, "hourly": [114, 111]}},
                     "capital": {"reserve_goals": [{"id": "riding60", "gold": 900, "list_gold": 1000}],
                                 "goals": {"tailoring_switch": {"gold": 40, "to_skill": 230}}}})


def write_daily(root: Path, house: int, price=lambda day, i: PRICE[i]) -> None:
    rows = [{"day": d, "item": i, "obs": 24, "min_low": price(d, i), "mkt_avg": price(d, i), "mkt_last": price(d, i),
             "p50_avg": price(d, i), "qty_avg": 50, "qty_max": 50, "n_avg": 5, "sold_lo": 1, "sold_hi": 2,
             "new_qty": 1, "min_med": price(d, i), "d25_avg": 10, "hours_covered": 24.0, "sold_sure": 1}
            for d in DAYS for i in ITEMS]
    df = pd.DataFrame(rows).reindex(columns=DAILY_COLUMNS)
    out = root / "daily" / str(house)
    out.mkdir(parents=True, exist_ok=True)
    for month, grp in df.groupby(df["day"].str[:7]):
        grp.to_csv(out / f"{month}.csv", index=False)


def make(tmp_path: Path, gold=None, price=None, profs=None):
    root, cfg, pdir = tmp_path / "data", tmp_path / "config", tmp_path / "pred"
    (root / "state").mkdir(parents=True)
    (root / "static").mkdir(parents=True)
    (root / "ledger").mkdir(parents=True)
    (root / "static" / "items.jsonl").write_text(
        "".join(json.dumps({"id": i, "name": n}) + "\n" for i, n in ITEMS.items()), encoding="utf-8")
    # 10g on Dec 1, +2g a day, a 30g riding purchase on Dec 10
    pts = gold if gold is not None else [[f"2026-12-{d:02d}", 100_000 + 20_000 * (d - 1) - (300_000 if d >= 10 else 0)]
                                         for d in range(1, 14)]
    (root / "state" / "gold_history.json").write_text(json.dumps({"points": pts}), encoding="utf-8")
    (root / "state" / "level_history.json").write_text(
        json.dumps({"points": [["2026-12-01", 38], ["2026-12-07", 41], ["2026-12-13", 44]]}), encoding="utf-8")
    inv = {"updated": "2026-12-13T05:00:00+00:00", "chars": {"a": {"level": 44, "professions": profs if profs is not None
           else [{"name": "Enchanting", "rank": 1, "max": 75}, {"name": "Skinning", "rank": 273, "max": 300}]},
           "b": {"level": 16, "professions": [{"name": "Tailoring", "rank": 126, "max": 150}]}}}
    (root / "ledger" / "inventory.json").write_text(json.dumps(inv), encoding="utf-8")
    for h in (114, 111):
        write_daily(root, h, price or (lambda d, i, h=h: PRICE[i] * (2 if h == 111 else 1)))
    cfg.mkdir()
    (cfg / "shopping.yaml").write_text(yaml.safe_dump({"lists": [{"id": "raid-week-1", "name": "First raid week",
        "need_by": "2027-01-12", "lines": [
            {"item": "Major Mana Potion", "qty": 8, "group": "core"},
            {"item": "Dark Rune", "qty": 4, "group": "core"},
            {"item": "Greater Cleric's Elixir", "qty": 4, "group": "extra"},
            {"item": "Mooncloth", "qty": 1, "group": "later", "need_by": "2027-01-26"}]}]}), encoding="utf-8")
    (cfg / "calendar.yaml").write_text(yaml.safe_dump({"events": [
        {"id": "wv", "name": "Feast of Winter Veil", "type": "holiday", "start": "2026-12-15T14:00:00Z",
         "end": "2027-01-02T14:00:00Z", "confidence": "estimated"},
        {"id": "far", "name": "Far away", "type": "holiday", "start": "2027-06-01T00:00:00Z"}]}), encoding="utf-8")
    pdir.mkdir()
    card = {"id": "P2026-12-x", "decision": "Whether to stock ahead. More words here.", "score_on": "2027-03-11",
            "frozen": {"at": "2026-12-14"}}
    (pdir / "P2026-12-x.yaml").write_text(yaml.safe_dump(card), encoding="utf-8")
    (pdir / "P2026-12-y.yaml").write_text(yaml.safe_dump({**card, "id": "P2026-12-y"}), encoding="utf-8")
    (pdir / "P2026-12-draft.yaml").write_text(yaml.safe_dump({"id": "P2026-12-draft", "decision": "d"}),
                                             encoding="utf-8")
    (pdir / "freeze.sha256").write_text("ab  P2026-12-x.yaml\ncd  P2026-12-y.yaml\n", encoding="utf-8")
    (pdir / "scores").mkdir()
    (pdir / "scores" / "P2026-12-y.json").write_text(json.dumps({"line": "BEAT inside (no_change -0.200)"}),
                                                     encoding="utf-8")
    return Store(root, tmp_path / "cache"), cfg, pdir


def run(tmp_path, as_of=date(2026, 12, 14), **kw):
    store, cfg, pdir = make(tmp_path, **kw)
    r = coach.build(store, settings(), cfg, pdir, as_of)
    return r, coach.render(r)


def test_numbers_and_no_callouts(tmp_path, monkeypatch):
    monkeypatch.setattr(coach, "ENCHANT_ENDGAME", ["Large Brilliant Shard"])
    r, text = run(tmp_path)
    assert r["gold"] == 100_000 + 20_000 * 12 - 300_000
    # pace: +2g a day, the -28g day (a purchase) counted as 0
    assert r["pace"][7]["per_day"] == 20_000 * 6 / 7
    assert r["pace"][7]["skipped"] == 20_000 - 300_000
    assert abs(r["pace"][21]["per_day"] - 20_000 * 11 / 12) < 1e-6
    assert r["level"] == 44 and abs(r["level_pace"][21]["per_day"] - 0.5) < 1e-9
    # counted in XP (Dec 14): 0.5 levels a day in the 30s-40s is 52 days to 60, not the straight line's 32
    assert r["level_eta"][21] == date(2026, 12, 13) + timedelta(days=52)
    assert r["price_day"] == "2026-12-12"
    assert r["kit_core"] == 8 * 20_000 + 4 * 10_000 and r["kit_extra"] == 4 * 5_000
    assert r["kit_range"]["lo_h"] == 114 and r["kit_range"]["hi"] == 2 * r["kit_core"]
    assert r["kit_median"] == r["kit_core"]
    assert r["moon"] == 0.95 * 400_000 - 2 * 5_000 and r["moon_trend"] == 0
    assert r["enchant"]["endgame"]["change"] == 0
    # one of thirteen leveling goods priced: under half of the group, so no group change
    assert r["enchant"]["leveling"]["n"] == 1 and r["enchant"]["leveling"]["change"] is None
    assert [c["id"] for c in r["cards"]] == ["P2026-12-x", "P2026-12-y"] and r["unfrozen"] == 1
    assert r["cards"][0]["decision"] == "Whether to stock ahead." and r["cards"][0]["status"] == "open"
    assert r["cards"][1]["status"].startswith("scored: BEAT")
    assert [e.id for e in r["events"]] == ["wv"]
    assert r["callouts"] == [] and coach.NO_CALLS in text
    assert "**Epic mount** (900g, 1,000g before the Honored discount)." in text
    assert "**Tailoring trigger (40g, to 230)**" in text
    assert "leveling unknown (1 of 13)" in text
    assert len(text.splitlines()) <= 60


def test_mount_and_trigger_dates():
    d0 = date(2026, 12, 13)
    assert coach.reach_day(d0, 100 * 10_000, 135 * 10_000, 5 * 10_000) == d0 + timedelta(days=7)
    assert coach.reach_day(d0, 140 * 10_000, 135 * 10_000, None) is None
    assert coach.reach_day(d0, 140 * 10_000, 135 * 10_000, 0) == d0
    # a kit that costs more than a week's income: never
    assert coach.reach_day(d0, 0, 1000 * 10_000, 10_000, kit=8 * 10_000, raid_start=d0) == "never"
    # the kit is paid on Tuesdays from the raid start only
    no_kit = coach.reach_day(d0, 0, 100 * 10_000, 10 * 10_000)
    kit = coach.reach_day(d0, 0, 100 * 10_000, 10 * 10_000, kit=30 * 10_000, raid_start=date(2026, 12, 15))
    assert kit > no_kit


def test_callouts_fire(tmp_path):
    # 140g saved and a kit that halved on the last day
    cheap = lambda d, i: PRICE[i] // 2 if d == DAYS[-1] else PRICE[i]   # noqa: E731
    r, text = run(tmp_path, gold=[["2026-12-01", 1_000_000], ["2026-12-13", 1_400_000]], price=cheap)
    assert len(r["callouts"]) == 2
    assert r["callouts"][0].startswith("Tailoring trigger reached: 140.0g")
    assert "Raid kit is 50% under its 30-day median" in r["callouts"][1]
    assert "No big calls" not in text
    # Tailoring already on the main: no trigger call
    r2, _ = run(tmp_path / "b", gold=[["2026-12-01", 1_000_000], ["2026-12-13", 1_400_000]],
                profs=[{"name": "Tailoring", "rank": 1, "max": 75}])
    assert not any("Tailoring" in c for c in r2["callouts"])


def test_missing_data_says_unknown(tmp_path):
    root, cfg, pdir = tmp_path / "empty", tmp_path / "nocfg", tmp_path / "nopred"
    r = coach.build(Store(root, tmp_path / "cache"), Settings({}), cfg, pdir, date(2026, 12, 14))
    text = coach.render(r)
    assert r["gold"] is None and r["pace"][7] is None and r["kit_core"] is None and r["moon"] is None
    assert r["callouts"] == [] and coach.NO_CALLS in text
    assert "Gold: **unknown**" in text and "Level: **unknown**" in text
    assert "Core **unknown**" in text and "Mooncloth cooldown: unknown" in text
    assert "Professions: unknown" in text and "No frozen cards" in text
    assert "| his 21-day pace (unknown) | unknown | unknown |" in text
    assert "has no gold: the fallback is used." in text


def test_as_of_cuts_the_history(tmp_path):
    r, _ = run(tmp_path, as_of=date(2026, 12, 5))
    assert r["gold_day"] == date(2026, 12, 5) and r["price_day"] == "2026-12-05"


def test_cli(tmp_path, monkeypatch):
    from wowgold import cli
    store, cfg, pdir = make(tmp_path)
    monkeypatch.setattr(coach, "Paths", lambda: type("P", (), {"data": store.root, "cache": tmp_path / "c",
                                                                "config": cfg, "research": tmp_path / "res"})())
    monkeypatch.setattr(coach.Settings, "load", classmethod(lambda cls, paths=None: settings()))
    out = tmp_path / "page.md"
    assert cli.main(["coach", "--out", str(out), "--as-of", "2026-12-14"]) == 0
    assert out.read_text(encoding="utf-8").startswith("# Coach, Dec 14, 2026")
    assert cli.main(["coach", "--as-of", "nope"]) == 2


def test_sell_or_hold_section(tmp_path, monkeypatch):
    # Rugged Leather (a good he gathers) falling 19% a week on five houses: a line and a callout
    monkeypatch.setitem(ITEMS, 8, "Rugged Leather")
    monkeypatch.setitem(PRICE, 8, 140_000)
    fall = lambda d, i: int(PRICE[i] * (0.97 ** DAYS.index(d)) if i == 8 else PRICE[i])  # noqa: E731
    store, cfg, pdir = make(tmp_path, price=fall)
    for h in (113, 116, 117):
        write_daily(store.root, h, fall)
    r = coach.build(store, settings(), cfg, pdir, date(2026, 12, 14))
    text = coach.render(r)
    hs = {x["good"]: x for x in r["hold_sell"]["rows"]}
    assert hs["Rugged Leather"]["call"] == "SELL DAILY" and hs["Rugged Leather"]["houses"] == 5
    assert "## Sell or hold (house 114, 14 valid days, Nov 29 to Dec 12)" in text
    assert "- **Sell each day you log in**: Rugged Leather" in text and "falling on 5 of 5 houses" in text
    assert r["callouts"] == ["Rugged Leather falls 10%+ a week on 5+ of the 7 Normal houses: "
                             "sell it each day you log in, never hold."]
    assert r["callouts"][0] in text


def test_goal_day_added_back():
    """The day a reserve goal was bought keeps the rest of its income (riding, Dec 12, 2026: -58.4g with a 90g goal
    is +31.6g of income); a drop on any other day still counts 0, and a drop larger than the goal's price too."""
    d = [date(2026, 12, 10) + timedelta(days=i) for i in range(4)]
    pts = [(d[0], 600_000), (d[1], 660_000), (d[2], 76_000), (d[3], 136_000)]
    buy = {d[2]: 900_000}
    p = coach.saving_pace(pts, 7, buy)
    assert p["per_day"] == (60_000 + (76_000 - 660_000 + 900_000) + 60_000) / 3
    assert p["added_back"] == 900_000 and p["skipped"] == 0
    p0 = coach.saving_pace(pts, 7)
    assert p0["per_day"] == 120_000 / 3 and p0["skipped"] == 76_000 - 660_000
    # the goal cost less than the drop: not read as income, the drop counts 0 as before
    p1 = coach.saving_pace(pts, 7, {d[2]: 300_000})
    assert p1["per_day"] == 120_000 / 3 and p1["added_back"] == 0
    # counted from the purchase on (the week's pace, as the brief's scoreboard): the saving before it is left out
    assert coach.saving_pace(pts, 7, buy, since=d[2]) is None          # one day since: too short for a pace
    pts5 = pts + [(d[3] + timedelta(days=i), 136_000 + 10_000 * i) for i in range(1, 4)]
    p3 = coach.saving_pace(pts5, 7, buy, since=d[2])
    assert p3["per_day"] == (136_000 + 30_000 - 76_000) / 4 and p3["added_back"] == 0
    # only goals marked done with a day and a price
    goals = [{"id": "riding40", "gold": 90, "done": True, "done_on": "2026-12-12"},
             {"id": "riding60", "gold": 1100, "done": False},
             {"id": "x", "gold": "a lot", "done": True, "done_on": "2026-12-01"},
             {"id": "y", "gold": 50, "done": True}]
    assert coach.goal_purchases(goals) == {date(2026, 12, 12): 900_000}


def test_income_at_60_starts_at_60():
    """reach_day's `then`: the first income until its day, the second from it."""
    d0 = date(2026, 12, 13)
    one = coach.reach_day(d0, 0, 100 * 10_000, 10_000, then=(d0 + timedelta(days=10), 20 * 10_000))
    assert one == d0 + timedelta(days=14)          # 9 days at 1g, then 20g a day: 9 + 5 x 20 = 109g on day 14
    assert coach.reach_day(d0, 0, 100 * 10_000, 10_000, then=(d0, 20 * 10_000)) == d0 + timedelta(days=5)


def test_mount_cases_phase_in_the_income_at_60(tmp_path):
    r, text = run(tmp_path)
    cs = {c["name"]: c for c in r["cases"]}
    ph = cs["his pace, then assumed at 60"]
    assert ph["then"] == (r["level_eta"][7], coach.AT60_INCOME_G * 10_000)
    assert ph["per_day"] == r["pace"][7]["per_day"]
    # the at-60 income from the level-60 day is later than it would be from today, and earlier than never earning it
    today = coach.reach_day(r["gold_day"], r["gold"], coach.EPIC_MOUNT_GOLD * 10_000, coach.AT60_INCOME_G * 10_000)
    assert today < ph["no_raid"] < cs["his 7-day pace"]["no_raid"]
    assert "then 20.0g/day" in text


def test_the_page_and_discord_say_the_leveling_bars_date(tmp_path):
    """Dec 14 (the cross-check): the page said 60 on Jan 7-16 while the bar said Dec 24. Both read
    plan.leveling_status now: the hours he plays first, his own pace beside it, both counted in XP."""
    from wowgold import coach_discord
    store, cfg, pdir = make(tmp_path)
    s = Settings({**settings().raw, "capital": {**settings().raw["capital"], "goals": {"leveling": {
        "target_level": 60, "by": "2027-01-12", "hours_week": [30, 40], "pace_days": 5}}}})
    r = coach.build(store, s, cfg, pdir, date(2026, 12, 14))
    lv = r["leveling"]
    assert lv["basis"] == "hours" and lv["level"] == 44
    late, mid, early = (date.fromisoformat(x) for x in lv["hours"]["dates"])
    text = coach.render(r)
    assert f"60 about **{coach.say_short(mid)}** at 35 hours a week" in text
    assert f"({coach.say_short(early)} at 40, {coach.say_short(late)} at 30)" in text and "At his own pace instead" in text
    desc = coach_discord.card(r, store, {}, s)["embeds"][0]["description"]
    line = next(x for x in desc.split("\n") if x.startswith("**Level**"))
    assert f"60 around {coach.say(mid)} at 35 hours a week" in line and "at this week's pace" in line


def test_the_kit_median_starts_after_a_supply_change(tmp_path):
    """Dec 20: the Dec 17 herb hotfix doubled herb yields; a 30-day median of pre-hotfix days called the raid kit
    "35% cheap, buy two weeks" every day of the new normal. The median now starts the market day after it."""
    from wowgold.coach import kit_shift
    cal = tmp_path / "calendar.yaml"
    cal.write_text("events:\n  - id: herbs\n    name: herbs doubled\n    short: the herb hotfix\n"
                   "    type: respawn_change\n    start: '2026-12-18T01:00:00Z'\n"
                   "  - id: other\n    name: a raid nerf\n    type: market_rule\n    start: '2026-12-19T18:00:00Z'\n",
                   encoding="utf-8")
    assert kit_shift(cal, "2026-11-20", "2026-12-19") == {"from": "2026-12-18", "what": "the herb hotfix"}
    assert kit_shift(cal, "2026-12-18", "2026-12-19") is None          # already inside the window's start
    assert kit_shift(cal, "2026-11-20", "2026-12-16") is None          # not yet happened
    assert kit_shift(tmp_path / "missing.yaml", "2026-11-20", "2026-12-19") is None
