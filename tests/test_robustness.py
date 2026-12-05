"""Bad input from the owner's side (half-uploaded SavedVariables, odd numbers, torn files, wrong config values):
each degrades to a visible warning and never stops the files, steps or runs that are fine."""

from __future__ import annotations

import json
import math
from datetime import date

import pytest

from test_backfill_pipeline import datastore  # noqa: F401  the fixture: a datastore of Auctionator days only
from wowgold import auctionator as A
from wowgold import ledger
from wowgold.luaparse import LuaParseError, parse_savedvariables, to_lua
from wowgold.store import Store

T0 = 1_795_800_000          # 2026-11-27 23:20 UTC, Unix seconds


# ------------------------------------------------------------------------------------------- the Lua reader
def test_numbers_that_are_not_finite_read_as_floats_not_as_a_broken_file():
    db = parse_savedvariables('X = {a = inf, b = -inf, c = nan, d = -nan, e = -nan(ind), f = 1.#INF, g = -1.#IND, '
                              'inf = 2, info = "x", h = -0x10, i = 1e+20}')["X"]
    assert db["a"] == math.inf and db["b"] == -math.inf and db["f"] == math.inf
    assert all(math.isnan(db[k]) for k in ("c", "d", "e", "g"))
    assert db["inf"] == 2 and db["info"] == "x" and db["h"] == -16 and db["i"] == 1e20


def test_every_way_the_reader_fails_is_a_LuaParseError():
    with pytest.raises(LuaParseError):
        parse_savedvariables("X = {[{}] = 1}")                       # a table as a key
    with pytest.raises(LuaParseError):
        parse_savedvariables("X = " + "{" * 5000 + "}" * 5000)       # nested deeper than the reader goes
    src = "WowGoldDB = " + to_lua({"chars": {"Ada": {"money": 5, "bags": {"at": T0, "items": {"4375": 3}}}},
                                   "log": [{"t": T0, "e": "sold", "subject": 'a "b" c'}]}) + "\nOther = {1, 2}\n"
    for n in range(len(src) - 1):                                    # an upload cut anywhere
        try:
            parse_savedvariables(src[:n])
        except LuaParseError:
            pass


# ---------------------------------------------------------------------------------------------- ingestion
def _upload(store: Store, account: str, db: dict) -> None:
    p = store.root / "sync" / account / "WowGold.lua"
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text("WowGoldDB = " + to_lua(db) + "\n", encoding="utf-8")


def _char(name, realm="PvE", money=100, bags=None, at=T0):
    return {"name": name, "realm": realm, "money": money, "moneyAt": at, "level": 30,
            "bags": {"at": at, "items": bags or {"4375": 3}}}


def test_one_bad_log_row_or_number_does_not_keep_a_whole_upload_out(tmp_path):
    store = Store(tmp_path / "data", tmp_path / "cache")
    ch = _char("Ada", bags={"4375": 3, "2589": "lots", "2447": -4})
    ch["level"] = "NAN"
    ch["cooldowns"] = {"Mooncloth": "soon", "Transmute": T0 + 3600}
    ch["auctions"] = {"at": T0, "list": {1: {"item": 4375, "qty": 2, "unit": 500}, 3: {"item": 2589, "qty": "x"},
                                         4: {"qty": 1}}}
    _upload(store, "a", {"chars": {"Ada-PvE": ch},
                         "log": [{"t": T0, "e": "buy", "item": 4375, "qty": 1, "total": 50},
                                 {"t": "soon", "e": "buy"}, {"t": T0 * 1000, "e": "buy"}, {"t": "INF", "e": "x"}],
                         "vendor": {"4375": {"p": 12, "t": T0, "c": "Ada"}, "2589": {"p": 3, "t": T0 * 1000}}})
    # nan and inf come in through the reader, as the game writes them
    p = store.root / "sync" / "a" / "WowGold.lua"
    p.write_text(p.read_text(encoding="utf-8").replace('"NAN"', "-nan").replace('"INF"', "inf"), encoding="utf-8")
    rep = ledger.ingest_sync(store)
    assert rep["errors"] == [] and rep["files"] == 1 and rep["new_events"] == 1 and rep["events_skipped"] == 3
    assert "level" not in store.read_json("ledger/inventory.json")["chars"]["Ada-PvE"]      # nan: no level, not a crash
    inv = store.read_json("ledger/inventory.json")
    ada = inv["chars"]["Ada-PvE"]
    assert ada["bags"]["items"] == {"4375": 3} and ada["money"] == 100
    assert ada["cooldowns"] == {"Transmute": T0 + 3600}
    assert ada["auctions"]["list"] == [{"item": 4375, "qty": 2, "unit": 500}, {"item": 2589}]
    assert set(json.loads((store.root / "static" / "vendor_sell_client.json").read_text(encoding="utf-8"))) == {"4375"}
    # every step that reads the inventory can count it
    assert ledger.holdings(inv)["qty"].sum() == 3 + 2 + 1 and ledger.total_gold(inv) == 100


def test_an_upload_that_fails_half_way_leaves_nothing_half_merged(tmp_path, monkeypatch):
    store = Store(tmp_path / "data", tmp_path / "cache")
    _upload(store, "a", {"chars": {"Ada-PvE": _char("Ada")}})
    _upload(store, "b", {"chars": {"Bo-PvE": _char("Bo")}, "vendor": {"1": {"p": 1, "t": T0}}})
    real = ledger._merge_vendor

    def boom(store_, vendor):
        if vendor:
            raise AttributeError("something nobody foresaw")
        return real(store_, vendor)

    monkeypatch.setattr(ledger, "_merge_vendor", boom)
    rep = ledger.ingest_sync(store)
    assert len(rep["errors"]) == 1 and "sync/b/WowGold.lua" in rep["errors"][0]
    assert set(store.read_json("ledger/inventory.json")["chars"]) == {"Ada-PvE"}   # not half of b
    assert set(store.read_json("state/ingest.json")) == {"sync/a/WowGold.lua"}       # b is read again next time
    monkeypatch.setattr(ledger, "_merge_vendor", real)
    ledger.ingest_sync(store)
    assert set(store.read_json("ledger/inventory.json")["chars"]) == {"Ada-PvE", "Bo-PvE"}


def test_a_half_uploaded_file_keeps_the_last_good_inventory(tmp_path):
    store = Store(tmp_path / "data", tmp_path / "cache")
    _upload(store, "a", {"chars": {"Ada-PvE": _char("Ada", money=100)}})
    ledger.ingest_sync(store)
    p = store.root / "sync" / "a" / "WowGold.lua"
    p.write_text(p.read_text(encoding="utf-8").replace("100", "200")[:-30], encoding="utf-8")        # the game was still writing it
    rep = ledger.ingest_sync(store)
    assert len(rep["errors"]) == 1 and "LuaParseError" in rep["errors"][0]
    assert store.read_json("ledger/inventory.json")["chars"]["Ada-PvE"]["money"] == 100


def test_an_unreadable_inventory_is_rebuilt_from_every_upload(tmp_path):
    store = Store(tmp_path / "data", tmp_path / "cache")
    _upload(store, "a", {"chars": {"Ada-PvE": _char("Ada")}})
    _upload(store, "b", {"chars": {"Bo-PvE": _char("Bo")}})
    ledger.ingest_sync(store)
    (store.root / "ledger" / "inventory.json").write_text('{"chars": {"Ada-PvE": {"mon', encoding="utf-8")     # torn
    rep = ledger.ingest_sync(store)
    assert rep["rebuilt"] and rep["files"] == 2       # neither upload changed, both are read again
    assert set(store.read_json("ledger/inventory.json")["chars"]) == {"Ada-PvE", "Bo-PvE"}


def test_an_empty_realm_neither_wipes_a_known_one_nor_counts_a_character_twice(tmp_path):
    store = Store(tmp_path / "data", tmp_path / "cache")
    old = _char("Ada", realm="", money=100, bags={"4375": 3}, at=T0)              # GetRealmName() said ""
    new = _char("Ada", realm="PvE", money=150, bags={"4375": 5}, at=T0 + 600)
    new["bank"] = {"at": T0 + 600, "items": {"13468": 1}}
    old["mail"] = {"at": T0 + 900, "items": {"2447": 7}, "money": 40}               # read later, in the other entry
    _upload(store, "a", {"chars": {"Ada": old, "Ada-PvE": new, "Bo-PvE": _char("Bo"), "Bo-Other": _char("Bo"),
                                   "Bo": _char("Bo", realm="")}})
    rep = ledger.ingest_sync(store)
    assert rep["chars_folded"] == 1
    inv = store.read_json("ledger/inventory.json")
    assert set(inv["chars"]) == {"Ada-PvE", "Bo-PvE", "Bo-Other", "Bo"}            # two realms: nothing to say which
    ada = inv["chars"]["Ada-PvE"]
    assert ada["realm"] == "PvE" and ada["money"] == 150 and ada["bags"]["items"] == {"4375": 5}
    assert ada["mail"]["items"] == {"2447": 7} and ada["bank"]["items"] == {"13468": 1}
    # a later upload with the realm empty again leaves the known one
    merged = dict(ada)
    ledger._merge_char(merged, {"name": "Ada", "realm": "", "level": 31})
    assert merged["realm"] == "PvE" and merged["level"] == 31


def test_the_event_log_reader_leaves_out_rows_it_cannot_place_in_time(tmp_path):
    store = Store(tmp_path / "data", tmp_path / "cache")
    store.append_jsonl("ledger/events/2026-11.jsonl", [
        {"t": T0, "e": "buy", "item": 4375, "qty": 1, "total": 50, "key": "a"},
        {"t": "later", "e": "buy", "item": 4375, "qty": 1, "key": "b"},
        {"t": 1e20, "e": "sold", "item": 4375, "qty": 1, "key": "c"},
        {"e": "sold", "key": "d"}])
    (store.root / "ledger" / "events" / "2026-11.jsonl").open("a", encoding="utf-8").write('[1, 2]\n')
    ev = ledger.load_events(store)
    assert list(ev["key"]) == ["a"] and str(ev["ts"].iloc[0])[:10] == "2026-11-27"


def test_a_client_item_with_text_for_numbers_has_no_price_rather_than_a_wrong_type():
    from wowgold.metadata import client_item, trusted_vendor

    row = client_item(4375, {"n": "Small Flame Sac", "sp": "12", "sk": "lots", "il": math.nan, "el": ""})
    assert row["sell"] is None and row["stack"] is None and row["stackable"] is False and row["level"] is None
    assert trusted_vendor({4375: dict(row, sell_source="addon")}) == {}


# ---------------------------------------------------------------------------------------------- Auctionator
def _auctionator(tmp_path, db: dict | None = None, realm: str = "PvE Horde", cut: int = 0) -> str:
    from test_auctionator import DB, _cbor, _lua_bytes

    blob = _cbor(db if db is not None else DB)
    blob = blob[:-cut] if cut else blob
    p = tmp_path / f"Auctionator-{realm.replace(' ', '')}-{cut}.lua"
    p.write_text("AUCTIONATOR_SAVEDVARS = {\n[\"TimeOfLastBrowseScan\"] = 1795815574,\n}\n"
                 f"AUCTIONATOR_PRICE_DATABASE = {{\n[\"__dbversion\"] = 8,\n[\"{realm}\"] = " + _lua_bytes(blob) + ",\n}\n"
                 "AUCTIONATOR_POSTING_HISTORY = {\n[\"4375\"] = {\n{\n[\"price\"] = 610,\n[\"quantity\"] = 20,\n"
                 "[\"time\"] = 1795800000,\n},\n{\n[\"price\"] = 1,\n[\"time\"] = \"soon\",\n},\n},\n}\n", encoding="latin-1")
    return str(p)


def test_a_cut_short_price_database_is_one_named_error(tmp_path):
    with pytest.raises(ValueError, match="cut short"):
        A.price_db(A.read_sections(_auctionator(tmp_path, cut=7)))


def test_garbled_entries_drop_their_day_not_the_import(tmp_path):
    db = {"4375": {"m": 540, "h": {"2520": 600, "x": 1, "2521": "dear"}, "l": {"2520": None}, "a": {"2520": math.nan}},
          "2447": {"m": 40, "h": {"2522": 40}}}
    rows = A.daily_rows(db)
    assert sorted(zip(rows["item"], rows["day"], rows["min_low"], rows["qty"])) == [
        (2447, "2026-11-27", 40, 0), (4375, "2026-11-25", 600, 0)]
    posts = A.posting_events(A.read_sections(_auctionator(tmp_path)))
    assert [p["t"] for p in posts] == [1795800000]


def test_another_realm_name_is_said_out_loud(tmp_path):
    store = Store(tmp_path / "data", tmp_path / "cache")
    rep = A.import_file(store, _auctionator(tmp_path, realm=" Horde"), today=date(2026, 11, 27))
    assert rep["items"] == 0 and "no prices for 'PvE Horde'" in rep["warning"]


def test_a_torn_backfill_day_is_neither_read_as_prices_nor_kept(tmp_path):
    store = Store(tmp_path / "data", tmp_path / "cache")
    A.import_file(store, _auctionator(tmp_path), today=date(2026, 11, 27))
    day = A.backfill_dir(store) / "2026-11-26.csv"
    good = day.read_text(encoding="utf-8")
    day.write_text(good + "93\n4402,\n", encoding="utf-8")                  # a run stopped mid-write left half a row
    bf = A.load_backfill(store)
    assert set(bf.loc[bf["day"] == "2026-11-26", "item"]) == {4375}
    A.as_daily(bf)                                         # used to raise on the row with no price
    day.write_text("item,min_low\x00\x00", encoding="utf-8")
    A.import_file(store, _auctionator(tmp_path), today=date(2026, 11, 27))
    assert day.read_text(encoding="utf-8") == good and not list(A.backfill_dir(store).glob("*.tmp"))


# ---------------------------------------------------------------------------------------------- the whole run
def test_the_run_reads_what_it_can_and_says_what_it_could_not(datastore, tmp_path):  # noqa: F811
    """A half-uploaded WowGold.lua and a half-uploaded Auctionator.lua on one account, good files on another: the
    good ones are read, the run has no errors, and its warnings name the two files."""
    from wowgold import pipeline as P

    data, site = datastore
    store = Store(data, tmp_path / "cache")
    _upload(store, "good", {"chars": {"Ada-PvE": _char("Ada")}})
    _upload(store, "torn", {"chars": {"Bo-PvE": _char("Bo")}})
    torn = data / "sync" / "torn" / "WowGold.lua"
    torn.write_text(torn.read_text(encoding="utf-8")[:-40], encoding="utf-8")
    (data / "sync" / "good" / "Auctionator.lua").write_text(open(_auctionator(tmp_path), encoding="latin-1").read(),
                                                             encoding="latin-1")
    (data / "sync" / "torn" / "Auctionator.lua").write_text(open(_auctionator(tmp_path, cut=7), encoding="latin-1").read(),
                                                             encoding="latin-1")
    ctx = P.run(collect=False, alerts=False)
    assert ctx.health["errors"] == [], ctx.health["errors"]
    assert ctx.health["steps"]["ingest_sync"]["ok"] and ctx.health["steps"]["auctionator_import"]["ok"]
    warn = " | ".join(ctx.health.get("warnings") or [])
    assert "sync/torn/WowGold.lua" in warn and "torn/Auctionator.lua" in warn
    assert set(store.read_json("state/auctionator_files.json")) == {"Auctionator.lua:good"}   # torn: read again
    assert ctx.health["auctionator"]["items"] == 2 and "Ada-PvE" in ctx.inv["chars"]
    summary = json.loads((site / "data" / "summary.json").read_text(encoding="utf-8"))
    assert summary["health"]["warnings"]


# ---------------------------------------------------------------------------------------------- config
def test_config_check_names_values_that_would_stop_a_step():
    from wowgold.configcheck import settings_errors

    errs = settings_errors({"time": {"timezone": "America/Phoenx", "daily_brief_local_hour": 25,
                                     "weekly_reset": {"weekday": "tuesdy", "utc_hour": "15"}},
                            "flips": {"min_profit": "1s"}, "tracking": {"hourly_keep_days": 30}})
    text = " | ".join(errs)
    assert "time.timezone" in text and "daily_brief_local_hour is an hour" in text
    assert "weekly_reset.weekday" in text and "weekly_reset.utc_hour must be a number" in text
    assert "flips.min_profit must be a number" in text and "hourly_keep_days" not in text
    assert settings_errors({"time": {"timezone": "America/Phoenix"}}) == []
