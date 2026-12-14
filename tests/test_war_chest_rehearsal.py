"""The day the War Chest opens, rehearsed on the self test's simulated market (tests/war_chest_rehearsal.py runs the
same day on a copy of the real data branch). The owner types `mount done` to Nixxle (a fake Discord), the pipeline
runs, he taps cards, and the rehearsal's own checks compare every screen: the plan, the dashboard's files, the addon's
data as the game shows it, Nixxle's cards and answers, the brief. Nothing leaves the machine (`offline`).

The simulated market has few cards worth a stake, so the staged world plants scout wagers on its goods (the price
heads to about 3x by Dec 8, believed with high confidence) and shows a stake of any size (min_expected_gold 0). Every
other limit is the real settings' (config/settings.yaml, capital.play_money)."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from unittest import mock

import pytest
import war_chest_rehearsal as R

PLANTED = """\
wagers:
  - {id: planted-runecloth, item: Runecloth, target_gold: 0.6, expected_gold: 0.75, peak: '2026-12-08',
     by: '2026-12-10', confidence: high, max_qty: 40, why: planted for the rehearsal, status: open}
  - {id: planted-thick-leather, item: Thick Leather, target_gold: 0.2, expected_gold: 0.25, peak: '2026-12-08',
     by: '2026-12-10', confidence: high, max_qty: 40, why: planted for the rehearsal, status: open}
  - {id: planted-swiftness, item: Swiftness Potion, target_gold: 0.1, expected_gold: 0.125, peak: '2026-12-08',
     by: '2026-12-10', confidence: high, max_qty: 60, why: planted for the rehearsal, status: open}
  - {id: planted-flame-sac, item: Small Flame Sac, target_gold: 0.15, expected_gold: 0.19, peak: '2026-12-08',
     by: '2026-12-10', confidence: high, max_qty: 60, why: planted for the rehearsal, status: open}
"""


def build_market(root):
    """(data branch, clock): the self test's ten simulated days of house 114 and its character, level 40 the day he
    trains riding, synced and read in, as a data branch the rehearsal copies (under `root`)."""
    from wowgold import collect, ledger
    from wowgold.config import Paths, Settings
    from wowgold.selftest import ITEMS, META, FakeClient, SimMarket
    from wowgold.store import Store

    paths = Paths(data=root / "data", cache=root / "cache", site_out=root / "site")
    paths.ensure()
    settings = Settings.load(paths)
    settings.raw["game"]["houses"]["hourly"] = [114]
    settings.raw["game"]["houses"]["daily_only"] = []
    store = Store(paths.data, paths.cache)
    store.add_items_meta(META)
    sim = SimMarket(datetime(2026, 11, 26, 0, tzinfo=timezone.utc))
    client = FakeClient(sim)
    # the collector distrusts a Last-Modified ahead of its clock: it runs on the simulated clock, as the selftest's
    with mock.patch.object(collect, "now_utc", lambda: sim.t + timedelta(minutes=1)):
        for _ in range(24 * 10):
            sim.step()
            collect.run_collection(client, settings, paths, set(ITEMS))
    sync = paths.data / "sync" / "acct-selftest"
    sync.mkdir(parents=True, exist_ok=True)
    t = int(sim.t.timestamp())
    sync.joinpath("WowGold.lua").write_text(f"""
WowGoldDB = {{
	["schema"] = 1,
	["chars"] = {{
		["Testpriest"] = {{
			["name"] = "Testpriest", ["faction"] = "Horde", ["level"] = 40, ["money"] = 1250000, ["moneyAt"] = {t},
			["professions"] = {{ {{ ["name"] = "Herbalism", ["rank"] = 150, ["max"] = 225, }}, }},
			["bags"] = {{ ["at"] = {t}, ["items"] = {{ [4375] = 60, [6372] = 20, [15417] = 1, }}, }},
		}},
	}},
	["log"] = {{
		{{ ["t"] = {t - 86400 * 3}, ["c"] = "Testpriest", ["e"] = "buy", ["item"] = 4375, ["qty"] = 40, ["unit"] = 550, ["total"] = 22000, }},
	}},
}}
""", encoding="utf-8")
    ledger.ingest_sync(store)
    return paths.data, sim.t + timedelta(minutes=20)


@pytest.fixture(scope="module")
def market(tmp_path_factory):
    return build_market(tmp_path_factory.mktemp("war-chest-market"))


def plant(paths, store) -> None:
    """The staged repository's settings and scout wagers (a throwaway copy: config/ itself is never written)."""
    from wowgold.research import _dump_rt, _load_rt

    f = paths.config / "settings.yaml"
    raw = _load_rt(f)
    raw["game"]["houses"]["hourly"] = [114]                      # the simulated market has one house
    raw["capital"]["play_money"]["min_expected_gold"] = 0        # its goods are cheap: show a stake of any size
    # the day before, whatever config/ says by the time this runs: riding at 40 not bought, the War Chest waiting
    raw["capital"]["play_money"]["paused_until"] = "riding40"
    for g in raw["capital"]["reserve_goals"]:
        if g.get("id") == "riding40":
            g["done"] = False
    _dump_rt(f, raw)
    (paths.config / "scout_wagers.yaml").write_text(PLANTED, encoding="utf-8")


def _cards(day: dict) -> list[dict]:
    return list((day.get("state_wagers") or {}).get("wagers") or [])


def test_today_the_war_chest_waits_and_no_screen_offers_a_stake(market, tmp_path):
    data, now = market
    with R.offline():
        r = R.Rehearsal(data, tmp_path / "world", now, prepare=plant)
        r.set_character(gold=12, level=40)
        r.run()
        day = r.day()
    assert R.check(day) == []
    assert (day["plan"]["capital"]["play_money"] or {}).get("paused")
    assert {c["id"] for c in _cards(day)} >= {"scout:planted-runecloth", "scout:planted-thick-leather"}
    assert not any(c.get("qty") for c in _cards(day)) and not day["cards"]
    assert "War Chest=opens after" in " | ".join(day["game"].get("tooltip") or [])


def test_mount_done_opens_the_war_chest_within_its_limits_on_every_screen(market, tmp_path):
    data, now = market
    with R.offline():
        r = R.Rehearsal(data, tmp_path / "world", now, prepare=plant)
        r.set_character(gold=12, level=40)
        reply = r.say("mount done")
        r.run()
        day = r.day()
    goals = {g.get("id"): g for g in day["settings"].get("capital.reserve_goals", [])}
    assert reply.endswith(": done") and goals["riding40"]["done"] is True       # his own words, applied by the inbox
    assert R.check(day) == []
    pm = day["plan"]["capital"]["play_money"]
    assert not pm.get("paused") and pm["available"] > 0
    staked = [c for c in _cards(day) if c.get("qty")]
    assert len(staked) >= 2                                      # the planted wagers carry real stakes now
    # untried sources: a quarter of the 5g a wager at most (tryout; 1g until Dec 14)
    assert all(c["stake"] <= 12_500 for c in staked if c["kind"] == "scout")
    assert day["first_cards"] == min(len(staked), 5)             # Nixxle posted each one for him to place or skip


def test_a_tap_on_one_card_leaves_every_other_card_as_it_was(market, tmp_path):
    """Under 5g (90s on his characters the day he trains riding) the War Chest is what he has, and each card's stake
    is a share of it. Placing one card must not size the cards a second time out of what is left (the placed card
    included, so its stake counted twice): here a posted Small Flame Sac ×2 fell to ×1; on Dec 6's real cards a
    posted Bauxite ×7 fell to ×0, and placing it then would have recorded "Placed wager Bauxite ×0"."""
    data, now = market
    with R.offline():
        r = R.Rehearsal(data, tmp_path / "world", now, prepare=plant)
        r.set_character(gold=0.9, level=40)
        r.say("mount done")
        r.run()
        first = (r.store.read_json("state/wagers.json", {}) or {}).get("wagers") or []
        assert sum(1 for c in first if c.get("qty")) >= 3
        r.tap(1, "✅")
        r.tap(2, "❌")
        r.run()
        day = r.day()
    assert day["before"] and R.check(day) == []
    decided = {c["id"]: c.get("decision") for c in _cards(day) if c.get("decision")}
    assert sorted(decided.values()) == ["placed", "skipped"]
    assert day["plan"]["capital"]["play_money"]["available"] == 9_000         # all he has: the riding fund is 0c
