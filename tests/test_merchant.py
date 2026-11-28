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


# --------------------------------------------------------------------------- the flip watch list (flipwatch)
def _flips(rows):
    import pandas as pd
    return pd.DataFrame([{"units": u, "listings": n, "cheapest": c, "vendor": v, "profit": p, "share": 0.1}
                         for _, u, n, c, v, p in rows], index=[r[0] for r in rows])


def test_each_look_is_kept_and_the_watch_list_ranks_by_gold_per_look(tmp_path):
    """Every snapshot's flips go to learn/flips (a look with none leaves an item-0 row, so we know how often we
    looked); the watch list ranks by how often an item was under the floor times its usual profit."""
    from datetime import datetime, timedelta, timezone

    import pandas as pd

    from wowgold import flipwatch
    from wowgold.store import Store

    st = Store(tmp_path / "d", tmp_path / "c")
    t0 = datetime(2026, 11, 28, 3, 26, tzinfo=timezone.utc)
    names = {4306: "Silk Cloth", 5530: "Blinding Powder", 6242: "Blue Linen Robe", 2589: "Linen Cloth"}
    looks = [[(5530, 5, 1, 100, 125, 125)], [], [(5530, 4, 1, 50, 125, 300), (6242, 1, 1, 40, 1975, 1935)],
             [(5530, 6, 2, 80, 125, 270), (2589, 3, 1, 10, 13, 9)], []]
    for h, rows in enumerate(looks):
        assert flipwatch.record(st, _flips(rows), names, t0 + timedelta(hours=h), 114) == max(1, len(rows))
    assert flipwatch.record(st, _flips(looks[0]), names, t0, 114) == 0          # the same snapshot again: skipped
    f = tmp_path / "d" / "learn" / "flips" / "114" / "2026-11.csv"
    h = pd.read_csv(f)
    assert h["ts"].nunique() == 5 and (h["item"] == 0).sum() == 2
    now = t0 + timedelta(hours=5)
    w = flipwatch.watch_list(st, 114, now, min_profit=100)
    assert [x["name"] for x in w] == ["Blue Linen Robe", "Blinding Powder"]   # Linen Cloth's 9c is under 1s
    robe, powder = w
    assert (robe["seen"], robe["looks"], robe["rate"], robe["profit"]) == (1, 5, 0.2, 1935)
    assert (powder["seen"], powder["profit"], powder["per_look"]) == (3, 270, 162.0)
    assert flipwatch.watch_list(st, 114, now, min_profit=100, limit=1)[0]["name"] == "Blue Linen Robe"
    assert flipwatch.watch_list(st, 114, now + timedelta(days=15)) == []      # all older than the window
    assert [x["name"] for x in flipwatch.watch_list(st, 114, now, min_profit=5)][-1] == "Linen Cloth"


def test_the_flip_experiment_adds_up_what_was_bought_and_sold():
    import pandas as pd

    from wowgold import flipwatch

    ev = pd.DataFrame([
        {"e": "buy", "item": 5530, "qty": 5, "unit": 100, "total": 500, "flip": True, "t": 1795900000},
        {"e": "buy", "item": 6889, "qty": 80, "unit": 185, "total": 14800, "t": 1795800000},     # a wager, not a flip
        {"e": "flip_sold", "item": 5530, "qty": 5, "vendor": 125, "cost": 500, "t": 1795900500},
        {"e": "buy", "item": 4306, "qty": 10, "unit": 40, "total": 400, "flip": True, "t": 1795901000},
    ])
    r = flipwatch.results(ev)
    assert (r["bought"], r["cost"], r["sold"], r["paid"], r["profit"]) == (15, 900, 5, 625, 125)
    assert r["items"][0]["item"] == 5530 and r["since"] == "2026-11-28"
    assert flipwatch.results(pd.DataFrame([{"e": "buy", "item": 1, "qty": 1, "t": 1}]))["bought"] == 0
    assert flipwatch.results(None)["profit"] == 0


def test_the_watch_list_reaches_the_addon_data_file():
    from wowgold import site

    d = site.addon_flip_watch({"items": [{"item": 5530, "name": "Blinding Powder", "vendor": 125, "rate": 0.6, "profit": 270,
                                          "seen": 3, "cheapest": 80}, {"item": 1, "name": "no price", "vendor": 0}],
                               "min_profit": 100, "margin": 0.05,
                               "results": {"bought": 15, "sold": 5, "profit": 125, "since": "2026-11-28"}})
    assert d["fw"] == [{"i": 5530, "n": "Blinding Powder", "v": 125, "r": 0.6, "g": 270, "k": 3, "c": 80}]
    assert d["fwc"] == {"mp": 100, "m": 0.05} and d["fwr"] == {"b": 15, "s": 5, "p": 125, "d": "2026-11-28"}
    assert site.addon_flip_watch(None) == {}
