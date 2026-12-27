"""Auctionator import: CBOR price database, posting history, backfill into the daily schema."""

from __future__ import annotations

import struct
from datetime import date, datetime, timezone

import numpy as np
import pandas as pd

from wowgold import auctionator as A
from wowgold.store import Store


def _cbor(x) -> bytes:
    def head(mt: int, n: int) -> bytes:
        if n < 24:
            return bytes([mt << 5 | n])
        if n < 256:
            return bytes([mt << 5 | 24, n])
        if n < 65536:
            return bytes([mt << 5 | 25]) + struct.pack(">H", n)
        return bytes([mt << 5 | 26]) + struct.pack(">I", n)

    if x is True:
        return b"\xf5"
    if isinstance(x, int):
        return head(0, x) if x >= 0 else head(1, -1 - x)
    if isinstance(x, float):
        return b"\xfb" + struct.pack(">d", x)
    if isinstance(x, str):
        e = x.encode()
        return head(3, len(e)) + e
    if isinstance(x, list):
        return head(4, len(x)) + b"".join(_cbor(v) for v in x)
    if isinstance(x, dict):
        return head(5, len(x)) + b"".join(_cbor(k) + _cbor(v) for k, v in x.items())
    raise TypeError(x)


def _lua_bytes(b: bytes) -> str:
    out = []
    for c in b:
        ch = chr(c)
        out.append(ch if 32 <= c < 127 and ch not in '"\\' else f"\\{c:03d}")
    return '"' + "".join(out) + '"'


DB = {
    # Small Flame Sac: three days; day 2521 had a lower low
    "4375": {"m": 540, "h": {"2520": 600, "2521": 620, "2522": 560}, "l": {"2521": 500}, "a": {"2520": 900, "2521": 950, "2522": 1000}},
    # a gear item in two variants: cheapest wins, quantities add up
    "gr:15935:of the Sorcerer": {"m": 9000, "h": {"2522": 9000}, "l": [], "a": {"2522": 2}},
    "gr:15935:of the Owl": {"m": 7000, "h": {"2522": 7000}, "l": [], "a": {"2522": 1}},
    "suffixes": True,
    "version": 2,
}


def _write(tmp_path, posts_extra: str = "") -> str:
    p = tmp_path / "Auctionator.lua"
    p.write_text(
        "AUCTIONATOR_SAVEDVARS = {\n[\"TimeOfLastBrowseScan\"] = 1795815574,\n}\n"
        "AUCTIONATOR_PRICE_DATABASE = {\n[\"__dbversion\"] = 8,\n[\"PvE Horde\"] = " + _lua_bytes(_cbor(DB)) + ",\n}\n"
        "AUCTIONATOR_POSTING_HISTORY = {\n[\"4375\"] = {\n{\n[\"price\"] = 610,\n[\"quantity\"] = 20,\n[\"time\"] = 1795800000,\n},\n},\n"
        "[\"gr:15935:of the Sorcerer\"] = {\n{\n[\"price\"] = 9500,\n[\"quantity\"] = 1,\n[\"time\"] = 1795801000,\n},\n},\n" + posts_extra + "}\n",
        encoding="latin-1")
    return str(p)


def test_decode_and_daily_rows(tmp_path):
    sections = A.read_sections(_write(tmp_path))
    assert A.realm_keys(sections) == ["PvE Horde"]
    rows = A.daily_rows(A.price_db(sections))
    assert A.day_to_date(2522) == date(2026, 11, 27)
    sac = rows[rows["item"] == 4375].set_index("day")
    assert list(sac.index) == ["2026-11-25", "2026-11-26", "2026-11-27"]
    assert sac.loc["2026-11-26", "min_low"] == 500 and sac.loc["2026-11-26", "min_high"] == 620
    assert sac.loc["2026-11-27", "last"] == 540 and sac.loc["2026-11-27", "qty"] == 1000
    gear = rows[rows["item"] == 15935].iloc[0]
    assert gear["min_low"] == 7000 and gear["qty"] == 3


def test_import_is_idempotent_and_backfills(tmp_path):
    store = Store(tmp_path / "data", tmp_path / "cache")
    f = _write(tmp_path)
    rep = A.import_file(store, f, today=date(2026, 11, 27))
    assert rep["items"] == 2 and rep["days"] == 3 and rep["new_posts"] == 2
    assert A.import_file(store, f, today=date(2026, 11, 27))["new_posts"] == 0
    posts = store.read_jsonl("ledger/events/2026-11.jsonl")
    assert {p["item"] for p in posts} == {4375, 15935} and all(p["source"] == "auctionator" for p in posts)

    daily = A.as_daily(A.load_backfill(store))
    sac = daily[daily["item"] == 4375].set_index("day")
    assert sac.loc["2026-11-26", "mkt_avg"] == 560  # midpoint of 500 and 620
    assert (daily["sold_lo"] == -1).all()

    view = A.daily_view(daily, datetime(2026, 11, 27, 18, tzinfo=timezone.utc))
    assert view.loc[4375, "data_quality"] == "backfill" and view.loc[4375, "mkt"] == 540
    assert abs(view.loc[4375, "chg_24h"] - (540 / 560 - 1)) < 1e-9


def test_backfill_rescales_to_our_level_and_skips_our_days(tmp_path):
    store = Store(tmp_path / "data", tmp_path / "cache")
    A.import_file(store, _write(tmp_path), today=date(2026, 11, 27))
    ours = pd.DataFrame([{"day": "2026-11-27", "item": 4375, "mkt_avg": 616.0}])  # 10% above Auctionator's midpoint
    daily = A.as_daily(A.load_backfill(store), ours)
    sac = daily[daily["item"] == 4375].set_index("day")
    assert "2026-11-27" not in sac.index  # our own row wins
    assert sac.loc["2026-11-26", "mkt_avg"] == round(560 * 1.1)


def test_addon_logged_posts_are_not_doubled(tmp_path):
    store = Store(tmp_path / "data", tmp_path / "cache")
    store.append_jsonl("ledger/events/2026-11.jsonl", [
        {"t": 1795800030, "c": "Poetac-Normal", "e": "post", "item": 4375, "qty": 20, "unit": 610, "key": "x"}])
    A.import_file(store, _write(tmp_path), today=date(2026, 11, 27))
    posts = [p for p in store.read_jsonl("ledger/events/2026-11.jsonl") if p.get("source") == "auctionator"]
    assert [p["item"] for p in posts] == [15935]


def _scan_days(n_items=40, days=16, weekly=-0.10, partial=None):
    """Daily backfill rows: every item falls `weekly` a week; `partial` day only scanned 5 items at 3x price."""
    rows = []
    for k in range(days):
        day = (pd.Timestamp("2026-11-08") + pd.Timedelta(days=k)).date().isoformat()
        for i in range(n_items):
            if partial is not None and k == partial and i >= 5:
                continue
            px = 1000 * (1 + i / 10) * (1 + weekly) ** (k / 7) * (3 if (partial is not None and k == partial) else 1)
            rows.append({"day": day, "item": 1000 + i, "obs": 1, "min_low": px, "mkt_avg": px, "mkt_last": px,
                         "p50_avg": float("nan"), "qty_avg": 100, "qty_max": 100, "n_avg": float("nan"),
                         "sold_lo": -1, "sold_hi": -1, "new_qty": -1})
    return pd.DataFrame(rows)


def test_market_index_uses_scans_but_not_partial_ones():
    import math

    from wowgold.analytics import index_drift_per_week, market_index
    d = _scan_days(weekly=-0.08, partial=9)
    assert market_index(d).empty  # hourly days only: nothing yet
    ix = market_index(d, include_backfill=True)
    assert "2026-11-17" not in set(ix["day"])  # the 5-item scan is left out instead of tripling the index
    weeks = (pd.Timestamp(ix["day"].iloc[-1]) - pd.Timestamp(ix["day"].iloc[0])).days / 7
    assert abs(ix["index"].iloc[-1] / 100 - 0.92 ** weeks) < 0.01
    assert abs(index_drift_per_week(ix) - 0.5 * math.log(0.92)) < 0.001  # half the trend
    assert index_drift_per_week(market_index(_scan_days(weekly=-0.3), include_backfill=True)) == -0.05  # capped


def test_research_offers_scan_based_drift_once():
    from wowgold import research

    class S(dict):
        def get(self, k, default=None):
            return super().get(k, default)

    d = _scan_days(weekly=-0.15)
    f = research.find_market_drift(d, S())
    assert len(f) == 1 and f[0]["patch"][0]["path"] == "forecast.drift_from_backfill" and f[0]["patch"][0]["value"] is True
    assert "-15% a week" in f[0]["summary"] or "-16% a week" in f[0]["summary"]
    assert research.find_market_drift(d, S({"forecast.drift_from_backfill": True})) == []
    assert research.find_market_drift(_scan_days(weekly=-0.01), S()) == []  # flat enough: nothing to decide


def test_one_off_partial_scans_do_not_stretch_the_range():
    # Icecap on Horde Normal: ~12s, with two scans that only caught expensive listings (44s and 35s)
    prices = {"2026-11-13": 2044, "2026-11-15": 2954, "2026-11-16": 1198, "2026-11-17": 4394, "2026-11-18": 1156,
              "2026-11-20": 1221, "2026-11-22": 1316, "2026-11-23": 1185, "2026-11-25": 3548, "2026-11-27": 1260}
    rows = [{"day": dday, "item": 13467, "obs": 1, "min_low": p, "mkt_avg": p, "mkt_last": p, "p50_avg": float("nan"),
             "qty_avg": 1200, "qty_max": 1200, "n_avg": float("nan"), "sold_lo": -1, "sold_hi": -1, "new_qty": -1}
            for dday, p in prices.items()]
    d = pd.DataFrame(rows)
    flags = A.scan_outliers(d.assign(day=pd.to_datetime(d["day"])))
    assert set(d.loc[flags, "day"]) == {"2026-11-17", "2026-11-25"}
    v = A.daily_view(d, datetime(2026, 11, 27, 20, tzinfo=timezone.utc)).loc[13467]
    assert v["b90"] < 1400 and v["vol_daily"] < 0.3  # was ~2900 and ~1.1 with the spikes in
    assert v["mkt"] == 1260
    # the latest day is never dropped: a spike today still reaches the alerts
    d2 = pd.concat([d, d.iloc[[-1]].assign(day="2026-11-28", mkt_avg=4000, mkt_last=4000, min_low=4000)])
    v2 = A.daily_view(d2, datetime(2026, 11, 28, 20, tzinfo=timezone.utc)).loc[13467]
    assert v2["mkt"] == 4000


def test_index_does_not_jump_where_scans_hand_over_to_hourly_days():
    from wowgold.analytics import market_index
    scans = _scan_days(weekly=0.0, days=10)
    hourly = scans[scans["day"] >= "2026-11-15"].copy()
    hourly["day"] = (pd.to_datetime(hourly["day"]) + pd.Timedelta(days=10)).dt.date.astype(str)
    hourly = hourly.assign(obs=24, sold_lo=50, sold_hi=60, new_qty=40, mkt_avg=hourly["mkt_avg"] * 1.2)  # value > lowest
    ix = market_index(pd.concat([scans, hourly], ignore_index=True), include_backfill=True)
    assert ix["index"].max() <= 100.5 and ix["index"].min() >= 99.5  # flat market, no 20% step at the switch


def test_a_sold_out_items_day_row_without_a_price_is_not_its_price():
    """Nov 30: the first day closed by the clock wrote rows like (Nov 29, obs 0, no price, 1 sold) for items whose
    last listing sold at the day's first snapshot. The daily view took that row as "now", the forecast rounded a
    NaN, and every run failed. The newest PRICED day is the item's price; an item priced only long ago drops out."""
    rows = []
    for day, mkt in (("2026-11-27", 800), ("2026-11-28", 820)):
        rows.append(dict(day=day, item=2144, obs=15, min_low=mkt, mkt_avg=mkt, mkt_last=mkt, qty_avg=1, sold_lo=0))
        rows.append(dict(day=day, item=765, obs=24, min_low=100, mkt_avg=100, mkt_last=100, qty_avg=50, sold_lo=5))
    rows.append(dict(day="2026-11-29", item=2144, obs=0, min_low=np.nan, mkt_avg=np.nan, mkt_last=np.nan, qty_avg=np.nan, sold_lo=1))
    rows.append(dict(day="2026-11-29", item=765, obs=24, min_low=110, mkt_avg=110, mkt_last=110, qty_avg=40, sold_lo=6))
    rows.append(dict(day="2026-11-20", item=999, obs=10, min_low=50, mkt_avg=50, mkt_last=50, qty_avg=5, sold_lo=0))
    rows.append(dict(day="2026-11-29", item=999, obs=0, min_low=np.nan, mkt_avg=np.nan, mkt_last=np.nan, qty_avg=np.nan, sold_lo=1))
    v = A.daily_view(pd.DataFrame(rows), datetime(2026, 11, 30, 10, 5, tzinfo=timezone.utc))
    assert v.loc[2144, "mkt"] == 820 and v.loc[765, "mkt"] == 110
    assert 999 not in v.index
    assert v["mkt"].notna().all() and v["min"].notna().all()



def test_chunked_price_database_is_read(tmp_path):
    """Auctionator since late Nov 2026 stores a realm as {serialized = true, "<cbor>", "<cbor>", ...}: every chunk is
    read and merged (it was taken for a plain table, and 17 days of uploads imported nothing)."""
    a = {k: v for k, v in DB.items() if k == "4375"}
    b = {k: v for k, v in DB.items() if k.startswith("gr:")}
    p = tmp_path / "Auctionator.lua"
    p.write_text(
        "AUCTIONATOR_PRICE_DATABASE = {\n[\"__dbversion\"] = 8,\n[\"PvE Horde\"] = {\n"
        + _lua_bytes(_cbor(a)) + ",\n" + _lua_bytes(_cbor(b)) + ",\n[\"serialized\"] = true,\n},\n}\n",
        encoding="latin-1")
    rows = A.daily_rows(A.price_db(A.read_sections(str(p))))
    assert set(rows["item"]) == {4375, 15935}
    rep = A.import_file(Store(tmp_path / "data", tmp_path / "cache"), p, today=date(2026, 11, 28))
    assert rep["days"] == 3 and "warning" not in rep


def test_a_database_read_as_no_prices_is_said(tmp_path):
    p = tmp_path / "Auctionator.lua"
    p.write_text("AUCTIONATOR_PRICE_DATABASE = {\n[\"PvE Horde\"] = {\n[\"something\"] = {\n[\"new\"] = 1,\n},\n},\n}\n",
                 encoding="latin-1")
    rep = A.import_file(Store(tmp_path / "data", tmp_path / "cache"), p, today=date(2026, 11, 28))
    assert "format may have changed" in rep["warning"]


def test_a_suffix_piece_with_a_plain_key_is_not_counted_twice():
    """Dec 26: Auctionator keeps a suffix piece under a plain key (all suffixes together) and once per suffix
    (`gr:<item>:<n>`). Adding them up counted each unit twice (Dec 24: the backfill's units were 2.2 times ours on
    1,618 suffix bases and 0.9 times on the rest). The plain key's units are the item's; the price is still the
    cheapest of all keys, in any key order."""
    plain = {"864": {"m": 9713, "h": {"2550": 9713}, "l": [], "a": {"2550": 66}}}
    sfx = {"gr:864:11": {"m": 9713, "h": {"2550": 9713}, "l": [], "a": {"2550": 40}},
           "gr:864:38": {"m": 29300, "h": {"2550": 29300}, "l": {"2550": 9500}, "a": {"2550": 26}}}
    for db in ({**plain, **sfx}, {**sfx, **plain}):
        row = A.daily_rows(db).iloc[0]
        assert row["item"] == 864 and row["qty"] == 66
        assert row["min_low"] == 9500 and row["min_high"] == 9713 and row["last"] == 9713
    # no plain key that day: the suffix keys' units still add up
    assert A.daily_rows(sfx).iloc[0]["qty"] == 66
    # the plain key covers only the days it has: on another day the suffix units add up
    sfx["gr:864:11"]["h"]["2549"] = 9800
    sfx["gr:864:11"]["a"]["2549"] = 5
    rows = A.daily_rows({**plain, **sfx}).set_index("day")
    assert rows.loc[A.day_to_date(2549).isoformat(), "qty"] == 5 and rows.loc[A.day_to_date(2550).isoformat(), "qty"] == 66


SUFFIX_DB = {
    "864": {"m": 9713, "h": {"2550": 9713, "2549": 9800}, "l": [], "a": {"2550": 66, "2549": 5}},
    "gr:864:11": {"m": 9713, "h": {"2550": 9713, "2549": 9800}, "l": [], "a": {"2550": 40, "2549": 5}},
    "gr:864:38": {"m": 29300, "h": {"2550": 29300}, "l": {"2550": 9500}, "a": {"2550": 26}},
    "gr:15935:of the Sorcerer": {"m": 9500, "h": {"2550": 9500}, "l": [], "a": {"2550": 1}},
    "4375": {"m": 540, "h": {"2550": 540}, "l": [], "a": {"2550": 300}},
    "gr:864:": {"m": 99999, "h": {"2550": 99999}, "l": [], "a": {}},       # no suffix part: not a suffix row
    "gr:864:12": {"m": 5, "h": {"junk": 5, "2550": "x"}, "l": [], "a": {}},  # garbled days drop, not the file
}


def _write_db(tmp_path, db, name="Auctionator.lua") -> str:
    p = tmp_path / name
    p.write_text("AUCTIONATOR_PRICE_DATABASE = {\n[\"__dbversion\"] = 8,\n[\"PvE Horde\"] = " + _lua_bytes(_cbor(db))
                 + ",\n}\n", encoding="latin-1")
    return str(p)


def test_suffix_rows_keep_each_suffix_apart():
    """Dec 26 (owner's yes, Dec 25): one row a suffix a day beside the per-base rows, so "of the Wolf" can be told
    from "of the Defender". The suffix is the key's third part as text; plain keys are not suffix rows."""
    d50, d49 = A.day_to_date(2550).isoformat(), A.day_to_date(2549).isoformat()
    rows = A.suffix_rows(SUFFIX_DB)
    assert list(rows.columns) == ["day", "item", "suffix", "min_low", "min_high", "qty"]
    assert [tuple(r) for r in rows.itertuples(index=False)] == [
        (d49, 864, "11", 9800, 9800, 5),
        (d50, 864, "11", 9713, 9713, 40), (d50, 864, "38", 9500, 29300, 26),
        (d50, 15935, "of the Sorcerer", 9500, 9500, 1)]
    assert A.suffix_rows({"4375": SUFFIX_DB["4375"]}).empty
    assert A.suffix_from_key("gr:864:38") == (864, "38") and A.suffix_from_key("864") is None
    assert A.suffix_from_key("gr:x:38") is None and A.suffix_from_key("p:864:38") is None


def test_suffix_names_are_the_measured_seven_and_the_rest_are_numbers():
    assert A.SUFFIX_NAMES == {4: "of the Owl", 6: "of the Whale", 11: "of the Wolf", 16: "of Stamina",
                              17: "of Strength", 30: "of the Sorcerer", 38: "of the Defender"}
    assert A.suffix_label("38") == "of the Defender" and A.suffix_label(4) == "of the Owl"
    assert A.suffix_label("12") == "suffix 12" and A.suffix_label("of the Sorcerer") == "of the Sorcerer"
    assert A.suffix_values("12") == {"12"}
    assert A.suffix_values("30") == {"30", "of the Sorcerer"}
    assert A.suffix_values("owl") == A.suffix_values("Of The Owl") == {"4", "of the Owl"}
    assert A.suffix_values("stamina") == {"16", "of Stamina"}
    try:
        A.suffix_values("monkey")
    except ValueError as exc:
        assert "4 = of the Owl" in str(exc)
    else:
        raise AssertionError("an unmeasured name must not be guessed")


def test_import_writes_suffix_days_and_the_bases_and_leaves_the_base_rows_alone(tmp_path):
    store = Store(tmp_path / "data", tmp_path / "cache")
    d50, d49 = A.day_to_date(2550), A.day_to_date(2549)
    rep = A.import_file(store, _write_db(tmp_path, SUFFIX_DB), today=d50)
    assert (rep["suffix_rows"], rep["suffix_items"], rep["suffix_files_written"]) == (4, 2, 2)
    sdir = A.suffix_dir(store)
    assert sdir == A.backfill_dir(store) / "suffix"
    text = (sdir / f"{d50.isoformat()}.csv").read_text(encoding="utf-8")
    assert text.splitlines() == ["item,suffix,min_low,min_high,qty", "864,11,9713,9713,40", "864,38,9500,29300,26",
                                 "15935,of the Sorcerer,9500,9500,1"]
    assert store.read_json("static/suffix_items.json") == [864, 15935]
    # the per-base day file is what it was before suffix rows existed: one row an item, the plain key's units
    base = A.load_backfill(store)
    assert set(base.columns) >= {"day", "item", "min_low", "min_high", "qty", "last"} and "suffix" not in base.columns
    row = base[(base["day"] == d50.isoformat()) & (base["item"] == 864)].iloc[0]
    assert (row["min_low"], row["min_high"], row["qty"]) == (9500, 9713, 66)
    assert len(base[base["day"] == d50.isoformat()]) == 3          # 864, 4375, 15935: the suffix folder is not a day
    # read back as text suffixes, the newest days first when asked
    back = A.load_suffixes(store)
    assert list(back.columns) == A.SUFFIX_COLUMNS and len(back) == 4 and set(back["suffix"]) == {"11", "38", "of the Sorcerer"}
    assert set(A.load_suffixes(store, last=1)["day"]) == {d50.isoformat()}
    # a second import of the same file changes nothing in a recent day
    assert A.import_file(store, _write_db(tmp_path, SUFFIX_DB), today=d50)["suffix_rows"] == 4
    assert (sdir / f"{d50.isoformat()}.csv").read_text(encoding="utf-8") == text

    # later: a closed day only gains the pairs it lacks, a recent day's pairs are replaced, the bases only grow
    later = {"gr:864:11": {"m": 1, "h": {"2549": 1, "2550": 9000}, "l": [], "a": {"2549": 9, "2550": 41}},
             "gr:864:6": {"m": 7000, "h": {"2549": 7000}, "l": [], "a": {"2549": 2}},
             "gr:1207:4": {"m": 9900, "h": {"2550": 9900}, "l": [], "a": {"2550": 3}}}
    rep = A.import_file(store, _write_db(tmp_path, later, "Later.lua"), today=A.day_to_date(2551))
    assert rep["suffix_files_written"] == 2
    old = A.load_suffixes(store).set_index(["day", "item", "suffix"])
    assert old.loc[(d49.isoformat(), 864, "11"), "min_low"] == 9800       # closed: kept as first written
    assert old.loc[(d49.isoformat(), 864, "6"), "min_low"] == 7000        # closed: gained
    assert old.loc[(d50.isoformat(), 864, "11"), "min_low"] == 9000       # yesterday: replaced
    assert old.loc[(d50.isoformat(), 864, "38"), "min_low"] == 9500       # yesterday: a pair the new file lacks stays
    assert store.read_json("static/suffix_items.json") == [864, 1207, 15935]
    assert not list(sdir.glob("*.tmp"))


def test_a_file_without_suffix_pieces_writes_no_suffix_files(tmp_path):
    store = Store(tmp_path / "data", tmp_path / "cache")
    rep = A.import_file(store, _write_db(tmp_path, {"4375": SUFFIX_DB["4375"]}), today=A.day_to_date(2550))
    assert rep["items"] == 1 and rep["suffix_rows"] == 0 and rep["suffix_files_written"] == 0
    assert not A.suffix_dir(store).exists() and store.read_json("static/suffix_items.json", None) is None
    assert A.load_suffixes(store).empty and list(A.load_suffixes(store).columns) == A.SUFFIX_COLUMNS


def test_a_torn_suffix_day_is_written_again(tmp_path):
    store = Store(tmp_path / "data", tmp_path / "cache")
    d50 = A.day_to_date(2550)
    sdir = A.suffix_dir(store)
    sdir.mkdir(parents=True)
    (sdir / f"{d50.isoformat()}.csv").write_text("item,suf", encoding="utf-8")
    A.import_file(store, _write_db(tmp_path, SUFFIX_DB), today=A.day_to_date(2560))
    assert len(A.load_suffixes(store, last=1)) == 3
