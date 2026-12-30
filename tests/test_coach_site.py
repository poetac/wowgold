"""The Coach tab's data (coach_site.py): the page cut into sections in the do / goals / more order, the to-do list,
and the tiles."""
from datetime import date

from wowgold import coach, coach_site
from wowgold.config import Settings

from test_coach_discord import META, FakeStore, r_of

C = 10_000

MD = """# Coach, Dec 14, 2026

## Calls
- Sell the leather.

## Goals
- Gold: **25.1g**.
  (a note)

| income | no raid |
|---|---|
| 7-day | Mar 29, 2027 |

## Raid kit (First raid week), house 114, 2026-12-12
- Core **23.3g**.

## A section added later
- Something new.

## Sell or hold (house 114, 12 valid days)
- **Sell each day you log in**: Rugged Leather 14s.

## Healing gear (level 46)
- Buy the wand.

## Empty

## Next 90 days
- Dec 15 to Jan 2: Feast of Winter Veil (estimated)

_Prices: daily median of the hourly lowest listing._
"""


def test_sections_order_groups_and_footnote():
    secs, foot = coach_site.sections(MD)
    assert [(s["id"], s["group"]) for s in secs] == [
        ("healing-gear", "do"), ("sell-or-hold", "do"), ("goals", "goals"), ("raid-kit", "more"),
        ("next-90-days", "more"), ("a-section-added-later", "more")]
    assert foot == "Prices: daily median of the hourly lowest listing."
    goals = next(s for s in secs if s["id"] == "goals")
    assert "| 7-day | Mar 29, 2027 |" in goals["md"] and "  (a note)" in goals["md"]
    assert all("Calls" not in s["title"] for s in secs)                 # shown as `calls`, not as a section
    assert all("_Prices" not in s["md"] for s in secs)


def test_sections_ids_stay_unique():
    secs, _ = coach_site.sections("## Goals\n- a\n\n## Goals\n- b\n")
    assert [s["id"] for s in secs] == ["goals", "goals-2"]


def test_todo_leads_with_training_and_shows_the_enchanting_gap():
    store = FakeStore()
    r = r_of(gold=2 * C)                     # under the first stage's cost (every material at 1s): a step, not a call
    items = coach_site.todo(r, store, META, Settings({}))
    kinds = [x["kind"] for x in items]
    assert kinds[0] == "train" and "enchant" in kinds
    ench = next(x for x in items if x["kind"] == "enchant")
    assert ench["key"].endswith(":saving") and "to go" in ench["text"]
    assert kinds == sorted(kinds, key=["train", "enchant", "sell", "goal", "card"].index)


def test_todo_affordable_stage_is_one_item():
    r = r_of(gold=500 * C)
    items = coach_site.todo(r, FakeStore(), META, Settings({}))
    ench = [x for x in items if x["kind"] == "enchant"]
    assert len(ench) == 1 and "affordable" in ench[0]["title"]


def test_glance_tiles_without_the_income_plan():
    r = r_of(gold_day=date(2026, 12, 13), raid_ready={"raid_start": date(2027, 1, 12)}, kit_full=30 * C,
             trigger={7: (date(2026, 12, 25), None)},
             cases=[{"name": "his 7-day pace", "per_day": 9 * C, "no_raid": date(2027, 3, 29)}])
    tiles = {t["id"]: t for t in coach_site.glance(r)}
    assert tiles["gold"]["value"] == "25.0g" and "a day this week" in tiles["gold"]["sub"]
    assert tiles["level"]["value"] == "46" and tiles["level"]["sub"] == "60 by Dec 30"
    assert tiles["mount"]["date"] == "2027-03-29"
    assert tiles["tailoring"]["value"] == "Dec 25" and f"{coach.TAILORING_TRIGGER_G}g" in tiles["tailoring"]["sub"]
    assert tiles["raid"]["sub"].startswith("in 29 days")


def test_glance_shows_no_raid_date_until_one_is_set():
    """The kit's pricing horizon (r["raid_start"]) is not a raid night (owner, Dec 28: "No rush to first raid")."""
    t = next(x for x in coach_site.glance(r_of(raid_start=date(2027, 2, 9), kit_full=30 * C)) if x["id"] == "raid")
    assert t["label"] == "Raid kit" and t["sub"] == "no raid night set" and t["date"] is None


def test_glance_follows_the_goal_numbers_when_the_build_carries_them():
    r = r_of(trigger_gold=95, gold=100 * C, trigger={7: (None, None)})
    t = next(x for x in coach_site.glance(r) if x["id"] == "tailoring")
    assert t["value"] == "reached" and "95g" in t["sub"]


def test_payload_is_plain_json(monkeypatch):
    r = r_of(gold_day=date(2026, 12, 13))
    monkeypatch.setattr(coach, "render", lambda _r: MD)
    p = coach_site.payload(r, FakeStore(), META, Settings({}))
    import json
    json.dumps(p)                            # no dates, frames or price objects left in it
    assert p["as_of"] == "2026-12-14" and p["todo"] and p["sections"][0]["group"] == "do"


def test_the_gold_tile_says_when_a_big_spend_was_left_out():
    """Dec 16: the tile said "+6.8g a day" beside the plan's "+91s since Dec 12": the tile leaves big buys out."""
    from wowgold import coach_site
    tile = coach_site.glance({"gold": 85_886, "pace": {7: {"per_day": 68_000, "skipped": -177_168}}})[0]
    assert tile["sub"] == "+6.8g a day this week, earned (a 17.7g spend left out)"
    plain = coach_site.glance({"gold": 85_886, "pace": {7: {"per_day": 68_000, "skipped": 0.0}}})[0]
    assert plain["sub"] == "+6.8g a day this week"
