"""The Forever watch (forever_watch.py): goods and changes Classic never had, found in our own data."""

from datetime import datetime, timezone

import pandas as pd

from wowgold import forever_watch as fw
from wowgold.universe import Universe


def _view(rows):
    v = pd.DataFrame(rows).set_index("item")
    for c in ("turnover_day", "hours", "mkt"):
        if c not in v:
            v[c] = 0.0
    if "named" not in v:
        v["named"] = True
    return v


def _uni(lines):
    import tempfile
    from pathlib import Path

    p = Path(tempfile.mkdtemp()) / "u.yaml"
    p.write_text("groups:\n  - id: g\n    items:\n" + "".join(f'      - "{x}"\n' for x in lines), encoding="utf-8")
    return Universe.load(p)


CLASSIC = {13446: {"id": 13446, "name": "Major Healing Potion"}, 3825: {"id": 3825, "name": "Elixir of Fortitude"}}


def test_forever_only_reads_the_daily_rows_and_skips_gear_curated_known_and_merchant_goods():
    view = _view([
        {"item": 250936, "name": "Superior Spellblasting Potion", "tags": ["potion"]},     # dropped out of hourly
        {"item": 287033, "name": "Furbolg Berserker's Boots", "tags": ["gear"], "turnover_day": 9e6, "hours": 100},
        {"item": 13446, "name": "Major Healing Potion", "tags": ["potion"], "turnover_day": 9e6, "hours": 100},
        {"item": 260803, "name": "EZ-Thro Grenade", "tags": ["device"], "turnover_day": 9e6, "hours": 100},
        {"item": 270000, "name": "Curated Thing", "tags": ["curated"], "turnover_day": 9e6, "hours": 100},
        {"item": 270001, "name": "Vendor Thing", "tags": ["food"], "turnover_day": 9e6, "hours": 100},
        {"item": 270002, "name": "item 270002", "named": False, "tags": [], "turnover_day": 9e5, "hours": 100},
        {"item": 270003, "name": "Thin Thing", "tags": ["food"], "turnover_day": 1e4, "hours": 100},
    ])
    daily = pd.DataFrame([{"day": f"2026-12-0{d}", "item": 250936, "sold_lo": 140, "min_med": 6000.0} for d in range(1, 8)])
    out = fw.find_forever_only(view, CLASSIC, known={"ez-thro grenade"}, vendor={"270001": 50}, daily=daily)
    named = next(f for f in out if f["patch"][0]["op"] == "universe_add")
    assert list(named["evidence"]["items"]) == ["Superior Spellblasting Potion"]
    assert named["evidence"]["items"]["Superior Spellblasting Potion"]["gold_day"] == 84.0
    assert named["patch"][0]["group"] == "forever_new" and "Forever-only" in named["patch"][0]["line"]
    unnamed = next(f for f in out if f["patch"][0]["op"] == "note")
    assert unnamed["evidence"]["items"] == {"270002": 90.0}


def test_without_a_classic_dataset_the_id_range_decides():
    assert fw.is_forever_only(250000, {}) and not fw.is_forever_only(13446, {})
    assert not fw.is_forever_only(250000, {250000}) and fw.is_forever_only(13446, {1})


def test_first_listings_take_a_baseline_then_report_curated_and_forever_only_goods():
    uni = _uni(["Malleable Essence of Nature"])
    state: dict = {}
    first = _view([{"item": 13446, "name": "Major Healing Potion", "tags": ["potion"]}])
    assert fw.find_first_listings(first, uni, CLASSIC, state, "t0") == [] and state["seen"] == [13446]
    later = _view([
        {"item": 13446, "name": "Major Healing Potion", "tags": ["potion"]},
        {"item": 290001, "name": "Malleable Essence of Nature", "tags": ["curated", "enchanting_mat"], "mkt": 2e5},
        {"item": 290002, "name": "New Forever Food", "tags": ["food"], "mkt": 500},
        {"item": 290003, "name": "New Forever Boots", "tags": ["gear"]},
        {"item": 12000, "name": "Old Classic Thing", "tags": []},
    ])
    out = fw.find_first_listings(later, uni, CLASSIC | {12000: {"id": 12000}}, state, "t1")
    assert [f["evidence"]["items"][0]["name"] for f in out] == ["Malleable Essence of Nature", "New Forever Food"]
    assert out[0]["evidence"]["items"][0]["price_g"] == 20.0 and out[0]["impact"] == "medium"
    assert fw.find_first_listings(later, uni, CLASSIC, state, "t2") == []           # never twice


def test_new_client_items_skip_the_builds_before_the_watch_and_test_items():
    old = [{"id": 1, "name": "Old", "c": 0, "build": "1.60.1.70840"}]
    state: dict = {}
    assert fw.find_new_client_items(old, state) == [] and state["reported_builds"] == ["1.60.1.70840"]
    rows = old + [
        {"id": 2, "name": "Malleable Essence of Nature", "c": 7, "q": 3, "il": 60, "build": "1.60.2.72000"},
        {"id": 3, "name": "QATest +1000 Spell Dmg Ring", "c": 4, "build": "1.60.2.72000"},
        {"id": 4, "name": "Tier Helm", "c": 4, "build": "1.60.2.72000"},              # gear: the market shows it
        {"id": 5, "name": "Monster - Sword", "c": 0, "build": "1.60.2.72000"},
    ]
    out = fw.find_new_client_items(rows, state)
    assert len(out) == 1 and [x["name"] for x in out[0]["evidence"]["items"]] == ["Malleable Essence of Nature"]
    assert fw.find_new_client_items(rows, state) == []


def test_a_curated_name_whose_classic_item_was_renamed_is_flagged():
    uni = _uni(["Elixir of Fortitude", "Major Healing Potion"])
    meta = {3825: {"id": 3825, "name": "Elixir of Lesser Fortitude"}, 250334: {"id": 250334, "name": "Elixir of Fortitude"},
            13446: {"id": 13446, "name": "Major Healing Potion"}}
    out = fw.find_classic_name_shifts(uni, meta, CLASSIC)
    assert len(out) == 1
    line = out[0]["evidence"]["lines"][0]
    assert line["line"] == "Elixir of Fortitude" and line["classic_item"] == 3825
    assert line["forever_name_of_that_item"] == "Elixir of Lesser Fortitude" and line["forever_items_with_this_name"] == [250334]
    # a note that names the Forever item says the line was checked: it stays off the list (another id does not)
    checked = _uni(["Elixir of Fortitude | raid_tank | Forever item 250334; Classic's 3825 is now Elixir of Lesser Fortitude"])
    assert fw.find_classic_name_shifts(checked, meta, CLASSIC) == []
    assert len(fw.find_classic_name_shifts(_uni(["Elixir of Fortitude | raid_tank | not item 2503341"]), meta, CLASSIC)) == 1


def test_the_shipped_list_has_no_unchecked_renamed_lines_among_the_six_of_dec_16():
    """The six lines of research update 20261216-2024 were checked on Dec 19: each note names its Forever item."""
    from pathlib import Path

    uni = Universe.load(Path(__file__).resolve().parents[1] / "config" / "universe.yaml")
    notes = {e.name: e.note for e in uni.entries}
    for name, item in (("Elixir of Fortitude", 250334), ("Major Troll's Blood Elixir", 20004), ("Elixir of Greater Defense", 13445),
                       ("Discolored Healing Potion", 247240), ("Elixir of Defense", 8951), ("Plated Armorfish", 286152)):
        assert f"item {item}" in notes[name], name


def test_test_builds_are_found_on_wago_and_reported_once():
    from wowgold import wago

    builds = {"wowf": [{"version": "1.60.1.71309"}], "wowf_ptr": [{"version": "1.61.0.72001"}, {"version": "1.61.0.72100"}],
              "wow_classic": [{"version": "1.15.8.1"}]}
    tests = wago.test_products(builds)
    assert tests == {"wowf_ptr": {"version": "1.61.0.72100", "created_at": None}}
    state: dict = {}
    out = fw.find_test_builds({"test_builds": tests}, state)
    assert len(out) == 1 and "1.61.0.72100" in out[0]["title"]
    assert fw.find_test_builds({"test_builds": tests}, state) == []


def test_the_test_build_check_runs_once_a_day_and_never_breaks_the_sync():
    from wowgold import wago

    now = datetime(2026, 12, 5, 12, tzinfo=timezone.utc)
    calls = []

    def fetch(url):
        calls.append(url)
        return '{"wowf_x": [{"version": "1.61.0.1"}]}'

    state: dict = {}
    wago._check_test_builds(fetch, state, now)
    assert state["test_builds"] == {"wowf_x": {"version": "1.61.0.1", "created_at": None}}
    wago._check_test_builds(fetch, state, now)
    assert len(calls) == 1

    def broken(url):
        raise OSError("down")

    s2: dict = {}
    wago._check_test_builds(broken, s2, now)
    assert "test_builds" not in s2


def test_find_all_keeps_its_memory_in_the_state(tmp_path):
    from wowgold.store import Store

    store = Store(tmp_path / "d", tmp_path / "c")
    store.append_jsonl("static/items.jsonl", [{"id": 13446, "name": "Major Healing Potion", "source": "wow-classic-items"}])
    ctx = {"store": store, "view": _view([{"item": 13446, "name": "Major Healing Potion", "tags": ["potion"]}]),
           "universe": _uni(["Major Healing Potion"]), "meta": {}, "now": datetime(2026, 12, 5, tzinfo=timezone.utc)}
    assert fw.find_all(ctx, set(), {}) == []
    st = store.read_json(fw.STATE)
    assert st["seen"] == [13446] and st["reported_builds"] == []


def test_the_addon_names_items_the_api_said_it_does_not_have(tmp_path):
    """Dec 5: 219 Forever items the addon had named stayed "item N": the API's "missing" line counted as known."""
    from wowgold.ledger import _merge_client_items
    from wowgold.store import Store

    store = Store(tmp_path / "d", tmp_path / "c")
    store.append_jsonl("static/items.jsonl", [{"id": 287033, "missing": True, "fetched": "2026-11-28"},
                                              {"id": 5, "name": "API Name", "fetched": "2026-11-28"}])
    n = _merge_client_items(store, {287033: {"n": "Furbolg Berserker's Boots", "c": 4, "q": 3},
                                    5: {"n": "Addon Name", "c": 0}})
    meta = store.load_items_meta()
    assert n == 1 and meta[287033]["name"] == "Furbolg Berserker's Boots" and meta[287033]["source"] == "client"
    assert meta[5]["name"] == "API Name"                                                 # the API still wins


def test_a_names_fix_reaches_uploads_the_ingest_already_read(tmp_path):
    """Dec 5: the fix above runs when an upload is ingested, and his last upload had been read before it: 96 goods
    on the market page stayed "item N" until his next play session. A new NAMES_RULE reads every upload once more
    for names only, and only once."""
    from wowgold import ledger
    from wowgold.luaparse import to_lua
    from wowgold.store import Store

    store = Store(tmp_path / "d", tmp_path / "c")
    store.append_jsonl("static/items.jsonl", [{"id": 287033, "missing": True, "fetched": "2026-11-28"}])
    p = store.root / "sync" / "acct-1" / "WowGold.lua"
    p.parent.mkdir(parents=True)
    p.write_text("WowGoldDB = " + to_lua({"chars": {}, "items": {287033: {"n": "Furbolg Berserker's Boots", "c": 4}}})
                 + "\n", encoding="utf-8")
    store.write_json("state/ingest.json", {"sync/acct-1/WowGold.lua": ledger._sha(p)})   # read under the old rule
    store.write_json("ledger/inventory.json", {"chars": {}})
    rep = ledger.ingest_sync(store)
    assert rep["files"] == 0 and rep["items_named"] == 1                       # names only: nothing else read again
    assert store.load_items_meta()[287033]["name"] == "Furbolg Berserker's Boots"
    assert store.read_json("state/ingest_names.json") == {"rule": ledger.NAMES_RULE}
    assert ledger.ingest_sync(store).get("items_named", 0) == 0                # once


def test_the_client_tables_name_items_the_api_said_it_does_not_have(tmp_path):
    """Dec 28: the six Letters of Recommendation, Drums of Glory and four more traded daily, yet the update called
    them "not in Forever" (R20261228-2209-12): the client tables filled in the name and the API's "missing" stayed."""
    from wowgold.metadata import apply_client_db, apply_client_vendor
    from wowgold.store import Store

    store = Store(tmp_path / "d", tmp_path / "c")
    store.append_jsonl("static/items.jsonl", [{"id": 268605, "missing": True, "fetched": "2026-12-19"},
                                              {"id": 5, "name": "API Name", "fetched": "2026-12-19"}])
    store.append_jsonl("static/client/items.jsonl", [
        {"b": 71619, "c": 15, "id": 268605, "il": 1, "n": "Letter of Recommendation: Alchemy", "q": 5, "s": 0, "sc": 4},
        {"b": 71619, "c": 0, "id": 5, "n": "Client Name", "q": 1, "s": 10, "sc": 0}])
    meta = apply_client_db(store.load_items_meta(), store)
    row = meta[268605]
    assert row["name"] == "Letter of Recommendation: Alchemy" and not row.get("missing")
    assert row["api_missing"] == "2026-12-19" and row["source"] == "client-db" and row["class_id"] == 15
    assert meta[5]["name"] == "API Name"                                                 # the API's name still wins
    uni = _uni(["Letter of Recommendation: Alchemy"])
    assert uni.resolve(apply_client_vendor(store.load_items_meta(), store)) == []
    assert uni.ids() == {268605}
