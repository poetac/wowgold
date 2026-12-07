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


# --------------------------------------------------------------------------- whose merchant price (Dec 7)
# Five flip alerts on camping reagents new in Forever claimed about 53g: the game's data files and Blizzard's item API
# priced them at 2g 50s, his own game client says a merchant pays 50s.
SCREAMS, FINGER, ESSENCE, RUNECLOTH = 273131, 273125, 273129, 14047


def test_a_flip_alert_needs_his_own_clients_merchant_price():
    meta = {SCREAMS: {"sell": 25_000, "sell_source": "client-db"},                       # the data files' price
            RUNECLOTH: {"sell": 400, "sell_source": "addon"},                            # his client's price
            FINGER: {"sell": 5_000, "sell_source": "addon"}}                             # his client gave 50s since
    confirmed = metadata.client_priced(meta)
    assert confirmed == {RUNECLOTH, FINGER}
    flips = [{"item": SCREAMS, "name": "Bottled Screams", "vendor": 25_000, "buy_under": 23_750, "units": 237,
              "listings": 30, "cheapest": 4_000, "profit": 982_000},
             {"item": FINGER, "name": "Lich's Index Finger", "vendor": 25_000, "buy_under": 23_750, "units": 164,
              "listings": 20, "cheapest": 6_000, "profit": 633_230},
             {"item": RUNECLOTH, "name": "Runecloth", "vendor": 400, "buy_under": 380, "units": 20, "listings": 2,
              "cheapest": 250, "profit": 2_500}]
    kept = anomalies.confirm_flips(flips, meta, confirmed)
    # the finger's flip was on 2g 50s, which his client has since contradicted: gone (the next snapshot counts it at 50s)
    assert [(f["item"], f["confirmed"]) for f in kept] == [(SCREAMS, False), (RUNECLOTH, True)]
    alerts = anomalies.from_flips(kept, "2026-12-07", set(), min_profit=2_000)
    # a market-view alert on an item his client priced, but most of whose listings sit under that price now
    alerts.append({"type": "vendor_arb", "item": ESSENCE, "name": "Essence of Anarchy", "headline": "Essence of Anarchy "
                   "listed under its vendor price", "action": "Buy and vendor.", "severity": 0.9,
                   "numbers": {"vendor": 25_000, "profit": 351_511}})
    assert anomalies.merchant_check(alerts, confirmed | {ESSENCE}, {ESSENCE}) == 2
    by = {a["item"]: a for a in alerts}
    screams = by[SCREAMS]
    assert screams["quiet"] and screams["worth"] == 0 and screams["unconfirmed"]
    assert screams["headline"].endswith("(unconfirmed)")
    assert screams["action"].startswith("Unconfirmed: 2g 50s comes from the game's data files, and your game client "
                                        "hasn't priced it yet")
    assert by[ESSENCE]["action"].startswith("Most of its listings sit under 2g 50s")
    assert not by[RUNECLOTH].get("quiet") and not by[RUNECLOTH].get("unconfirmed")
    # quiet and worth nothing: never a headline alert, so never a Discord push
    from wowgold.plan import split_alerts
    loud, quiet = split_alerts(alerts, set(), floor=100)
    assert [a["item"] for a in loud] == [RUNECLOTH] and {a["item"] for a in quiet} == {SCREAMS, ESSENCE}


def test_the_snapshot_says_which_flips_his_client_priced_and_nixxle_marks_the_rest(tmp_path):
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
    write_flips(store, df, {SCREAMS: 25_000, RUNECLOTH: 400}, names, ts, 114, confirmed={RUNECLOTH})

    from wowgold.discord_bot import Bot

    class Site:
        def get(self, name):
            return {}

    b = Bot.__new__(Bot)
    b.site, b.store = Site(), store
    said = b.cmd_flips([])
    lines = said.splitlines()
    runecloth = next(i for i, l in enumerate(lines) if l.startswith("• Runecloth"))
    screams = next(i for i, l in enumerate(lines) if l.startswith("• Bottled Screams"))
    assert runecloth < screams and "unconfirmed" not in lines[runecloth] and "up to" in lines[runecloth]
    assert lines[screams] == "• Bottled Screams: the game's data files say a merchant pays 2g 50s · 237 seen · *unconfirmed*"
    assert "*Unconfirmed*: your game client hasn't priced it yet" in said


def test_the_watch_list_drops_an_item_a_merchant_now_pays_less_for():
    from wowgold import flipwatch

    items = [{"item": SCREAMS, "name": "Bottled Screams", "vendor": 25_000}, {"item": RUNECLOTH, "name": "Runecloth",
                                                                               "vendor": 400},
             {"item": 5530, "name": "Blinding Powder", "vendor": 125}]
    meta = {SCREAMS: {"sell": 5_000, "sell_source": "addon"}, RUNECLOTH: {"sell": 400, "sell_source": "addon"},
            5530: {"sell": 150, "sell_source": "client-db"}}       # raised since: still worth a look
    out = flipwatch.recheck(items, meta, {SCREAMS, RUNECLOTH})
    assert [(w["item"], w["confirmed"]) for w in out] == [(RUNECLOTH, True), (5530, False)]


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
