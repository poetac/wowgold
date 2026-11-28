"""The merchant floor: flips in a snapshot, trusted vendor prices, the weekly refresh, alarms."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

import pandas as pd

from wowgold import anomalies, metadata
from wowgold.collect import write_flips
from wowgold.snapshot import merchant_flips
from wowgold.store import Store


def book(rows):
    return pd.DataFrame(rows, columns=["id", "item", "qty", "unit", "tl", "kind"])


def test_flips_are_the_few_listings_under_the_vendor_price_and_stale_prices_are_suspect():
    df = book([
        (1, 10, 5, 50, "LONG", "c"), (2, 10, 95, 200, "LONG", "c"),      # a real gap: 5 of 100 units under 100c
        (3, 20, 90, 60, "LONG", "c"), (4, 20, 10, 120, "LONG", "c"),     # 90% under the "vendor price": stale
        (5, 30, 50, 99, "LONG", "c"),                                    # 1c under: not worth a click
    ])
    flips, suspect = merchant_flips(df, {10: 100, 20: 100, 30: 100})
    assert list(flips.index) == [10]
    assert flips.loc[10, "units"] == 5 and flips.loc[10, "profit"] == 250 and flips.loc[10, "share"] == 0.05
    assert list(suspect.index) == [20]


def test_client_prices_win_and_only_verified_prices_are_trusted(tmp_path):
    store = Store(tmp_path / "d", tmp_path / "c")
    store.write_json("static/vendor_sell_client.json", {"4390": {"sell": 125, "seen": "2026-11-28T00:00:00+00:00", "by": "Edgarr"}})
    meta = {4390: {"id": 4390, "sell": 500, "source": "wow-classic-items"},
            2447: {"id": 2447, "sell": 10},                                   # Blizzard's API (no offline source)
            2450: {"id": 2450, "sell": 15, "source": "wow-classic-items"}}
    meta = metadata.apply_client_vendor(meta, store)
    assert meta[4390]["sell"] == 125 and meta[4390]["sell_source"] == "addon"
    assert metadata.trusted_vendor(meta) == {4390: 125, 2447: 10}


def test_last_reset_is_the_previous_tuesday_afternoon():
    wed = datetime(2026, 12, 2, 9, 30, tzinfo=timezone.utc)
    assert metadata.last_reset(wed) == datetime(2026, 12, 1, 15, 0, tzinfo=timezone.utc)
    tue_morning = datetime(2026, 12, 1, 14, 0, tzinfo=timezone.utc)
    assert metadata.last_reset(tue_morning) == datetime(2026, 11, 24, 15, 0, tzinfo=timezone.utc)


def test_weekly_refresh_logs_changes_and_appends_only_changed_rows(tmp_path, monkeypatch):
    store = Store(tmp_path / "d", tmp_path / "c")
    store.add_items_meta([{"id": 1, "name": "Iron Grenade", "class_id": 0, "sell": 500},
                          {"id": 2, "name": "Peacebloom", "class_id": 7, "sell": 10}])
    monkeypatch.setattr(metadata, "fetch_items", lambda client, ids: [
        {"id": 1, "name": "Iron Grenade", "class_id": 0, "sell": 125}, {"id": 2, "name": "Peacebloom", "class_id": 7, "sell": 10}])
    now = datetime(2026, 12, 1, 16, 0, tzinfo=timezone.utc)
    rep = metadata.refresh_vendor_prices(None, store, now, limit=10)
    assert rep == {"checked": 2, "changed": 1, "done": True}
    changes = store.read_jsonl("static/vendor_changes.jsonl")
    assert changes[0]["item"] == 1 and changes[0]["old"] == 500 and changes[0]["new"] == 125
    assert store.load_items_meta()[1]["sell"] == 125
    assert len(store.read_jsonl("static/items.jsonl")) == 3          # one changed row appended, not both
    assert metadata.refresh_vendor_prices(None, store, now, limit=10)["checked"] == 0   # done until next reset
    al = anomalies.from_vendor_changes(changes, now + timedelta(hours=1), "2026-12-01")
    assert al and al[0]["type"] == "vendor_change" and "was 5s" in al[0]["headline"]


def test_flips_file_and_alarms(tmp_path):
    store = Store(tmp_path / "d", tmp_path / "c")
    df = book([(1, 10, 40, 50, "LONG", "c"), (2, 10, 960, 200, "LONG", "c")])
    ts = datetime(2026, 11, 28, 3, 0, tzinfo=timezone.utc)
    assert write_flips(store, df, {10: 100}, {10: "Iron Grenade"}, ts, 114) == 1
    doc = store.read_json("state/flips.json")
    f = doc["flips"][0]
    assert f["name"] == "Iron Grenade" and f["buy_under"] == 95 and f["profit"] == 2000
    assert anomalies.fresh_flips(doc, ts + timedelta(hours=1)) and not anomalies.fresh_flips(doc, ts + timedelta(hours=5))
    al = anomalies.from_flips(anomalies.fresh_flips(doc, ts), "2026-11-28", set(), min_profit=1000)
    assert al[0]["type"] == "vendor_arb" and al[0]["numbers"]["profit"] == 2000
    assert not anomalies.from_flips(anomalies.fresh_flips(doc, ts), "2026-11-28", {10}, min_profit=1000)
