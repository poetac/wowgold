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


def test_flips_file_is_still_written(tmp_path):
    """Flips are no longer alerted (owner, Dec 27): the snapshot still writes them, for the record."""
    store = Store(tmp_path / "d", tmp_path / "c")
    df = book([(1, 10, 40, 50, "LONG", "c"), (2, 10, 960, 200, "LONG", "c")])
    ts = datetime(2026, 11, 28, 3, 0, tzinfo=timezone.utc)
    assert write_flips(store, df, {10: 100}, {10: "Iron Grenade"}, ts, 114) == 1
    doc = store.read_json("state/flips.json")
    f = doc["flips"][0]
    assert f["name"] == "Iron Grenade" and f["buy_under"] == 95 and f["profit"] == 2000
    assert anomalies.fresh_flips(doc, ts + timedelta(hours=1)) and not anomalies.fresh_flips(doc, ts + timedelta(hours=5))


# --------------------------------------------------------------------------- the flip record (flipwatch)
def _flips(rows):
    import pandas as pd
    return pd.DataFrame([{"units": u, "listings": n, "cheapest": c, "vendor": v, "profit": p, "share": 0.1}
                         for _, u, n, c, v, p in rows], index=[r[0] for r in rows])


def test_each_look_is_kept(tmp_path):
    """Every snapshot's flips go to learn/flips (a look with none leaves an item-0 row, so we know how often we
    looked): the record that measured how long a flip lasts (Dec 27)."""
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
    assert len(flipwatch.load(st, 114, t0 + timedelta(hours=5))) == 7          # 5 flips and 2 empty looks


# --------------------------------------------------------------------------- whose merchant price (Dec 7)
# Five flip alerts on camping reagents new in Forever claimed about 53g: the game's data files and Blizzard's item API
# priced them at 2g 50s, his own game client says a merchant pays 50s.
SCREAMS, FINGER, ESSENCE, RUNECLOTH = 273131, 273125, 273129, 14047


def test_the_snapshot_says_which_flips_his_client_priced(tmp_path):
    store = Store(tmp_path / "d", tmp_path / "c")
    df = book([(1, SCREAMS, 237, 4_000, "LONG", "c"), (2, SCREAMS, 9_000, 30_000, "LONG", "c"),
               (3, RUNECLOTH, 20, 250, "LONG", "c"), (4, RUNECLOTH, 980, 900, "LONG", "c")])
    ts = datetime(2026, 12, 7, 22, 4, tzinfo=timezone.utc)
    names = {SCREAMS: "Bottled Screams", RUNECLOTH: "Runecloth"}
    assert write_flips(store, df, {SCREAMS: 25_000, RUNECLOTH: 400}, names, ts, 114, confirmed={RUNECLOTH}) == 2
    doc = store.read_json("state/flips.json")
    assert {f["item"]: f["confirmed"] for f in doc["flips"]} == {SCREAMS: False, RUNECLOTH: True}
    write_flips(store, df, {SCREAMS: 25_000, RUNECLOTH: 400}, names, ts, 114)
    assert all("confirmed" not in f for f in store.read_json("state/flips.json")["flips"])   # not known: not marked


def test_the_addon_is_sent_every_item_to_price_flips_first_then_his_bags_then_the_market():
    from wowgold import site

    view = pd.DataFrame({"mkt": [100, 5_000, 300, 10], "qty": [10, 100, 1_000, 5]}, index=[2589, 4306, 14047, 15301])
    inv = pd.DataFrame({"item": [4375, 2589], "qty": [35, 4]})
    doc = {"flips": [{"item": 15301, "profit": 9}, {"item": SCREAMS, "profit": 982_000}],
           "suspect": [{"item": ESSENCE, "profit": 351_511}]}
    meta = {4306: {"sell": 150, "sell_source": "addon"}, 14047: {"sell": 400, "sell_source": "client-db"},
            2589: {"sell": 13, "source": "wow-classic-items"}}
    vc = site.addon_vendor_check(doc, inv, view, meta)
    # flips by profit, the suspect, his bags, the market his client hasn't priced (by gold traded), then the rest
    assert vc == [SCREAMS, 15301, ESSENCE, 4375, 2589, 14047, 4306]
    assert site.addon_vendor_check(doc, inv, view, meta, limit=3) == [SCREAMS, 15301, ESSENCE]
    assert site.addon_vendor_check(None, None, pd.DataFrame(), None) == []
    plan = {"headline": "", "minutes": 0, "sell": [], "buy": [], "hold": [], "alerts": []}
    text = site.addon_data(datetime(2026, 12, 7, tzinfo=timezone.utc), None, pd.DataFrame(), pd.DataFrame(), plan, [],
                           [], pd.DataFrame(), {}, "api", vendor_check=vc)
    assert f'"vc":[{SCREAMS},15301,{ESSENCE},4375,2589,14047,4306]' in text
