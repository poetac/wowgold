"""research/AGENDA.md, G1: his own listings as known answers for the sales count (research/studies/own_listings.py),
and the per-listing count in snapshot.diff_snapshots it is scored against."""
import importlib.util
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from wowgold.snapshot import diff_snapshots

ROOT = Path(__file__).resolve().parent.parent


@pytest.fixture(scope="module")
def m():
    path = ROOT / "research" / "studies" / "own_listings.py"
    spec = importlib.util.spec_from_file_location("own_listings", path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules["own_listings"] = mod          # its dataclass looks itself up there
    spec.loader.exec_module(mod)
    return mod


def _book(rows):
    return pd.DataFrame(rows, columns=["id", "item", "qty", "unit", "tl", "kind"])


def test_per_listing_counts_add_up_to_each_goods_count():
    """Every unit diff_snapshots puts in sold_lo, sold_hi or sold_sure belongs to one listing of the first snapshot,
    for commodities (a fill, whole listings ahead of it, a short one, a twin) and for gear."""
    prev = _book([
        (1, 7, 5, 90, "LONG", "c"), (2, 7, 20, 100, "VERY_LONG", "c"), (3, 7, 4, 80, "SHORT", "c"),
        (4, 7, 6, 95, "LONG", "c"), (5, 7, 8, 120, "LONG", "c"),
        (10, 9, 1, 5000, "LONG", "i"), (11, 9, 1, 5200, "MEDIUM", "i"), (12, 9, 1, 7000, "LONG", "i"),
        (13, 9, 1, 5100, "LONG", "i"), (20, 8, 3, 50, "LONG", "c"),
    ])
    curr = _book([
        (2, 7, 10, 100, "VERY_LONG", "c"), (30, 7, 6, 95, "VERY_LONG", "c"),     # 4 gone, a twin of it is new
        (13, 9, 1, 5100, "LONG", "i"), (31, 8, 1, 60, "VERY_LONG", "c"),
    ])
    per: dict = {}
    res = diff_snapshots(prev, curr, 1.0, per_listing=per).per_item
    plain = diff_snapshots(prev, curr, 1.0).per_item
    pd.testing.assert_frame_equal(res, plain)                                     # it only measures
    for item, r in res.iterrows():
        ids = prev.loc[prev["item"] == item, "id"]
        got = np.array([per.get(int(i), [0, 0, 0]) for i in ids]).sum(axis=0)
        assert list(got) == [r.sold_lo, r.sold_hi, r.sold_sure], item
    assert per[1] == [5, 5, 0] and per[2] == [10, 10, 10] and per[3] == [0, 4, 0]
    assert per[4] == [6, 6, 0]          # a twin of it came back, but a certain fill behind it: its buyer went through it
    assert 12 in per and per[12] == [0, 1, 0]   # gear dearer than one that stayed: maybe a cancel, only the upper bound


T0 = pd.Timestamp("2026-12-05 09:26", tz="UTC")


def _at(minutes: float) -> float:
    return (T0 + pd.Timedelta(minutes=minutes)).timestamp()


def _write(tmp_path: Path, snaps: list[tuple[str, list]], events: list[dict], names: dict[int, str]) -> tuple[Path, Path]:
    raw, ds = tmp_path / "raw", tmp_path / "ds"
    raw.mkdir()
    (ds / "ledger" / "events").mkdir(parents=True)
    (ds / "static").mkdir()
    for k, (when, rows) in enumerate(snaps):
        d = _book(rows).assign(ts=when)
        d.to_csv(raw / f"raw114_2026-12-0{k}.csv.gz", index=False)
    (ds / "ledger" / "events" / "2026-12.jsonl").write_text("\n".join(json.dumps(e) for e in events) + "\n", encoding="utf-8")
    (ds / "static" / "items.jsonl").write_text("\n".join(json.dumps({"id": i, "name": n}) for i, n in names.items()) + "\n", encoding="utf-8")
    return ds, raw


def _post(minutes, item, qty, unit, dur=2, commodity=True, c="Alt"):
    e = {"t": _at(minutes), "c": c, "e": "post", "item": item, "qty": qty, "unit": unit, "dur": dur}
    return dict(e, commodity=True) if commodity else e


def _ev(minutes, e, c="Alt", **kw):
    return {"t": _at(minutes), "c": c, "e": e, **kw}


@pytest.fixture()
def world(tmp_path):
    """Three snapshots an hour apart (09:26, 10:26, 11:26 UTC) and his log:
    item 7: posted 10:00 (id 110) cheapest, cancelled 11:00; another seller's listing behind it was half bought
    item 8: posted 10:01 with no id logged (found by price), gone by 11:26, a "sold" mail names it
    item 9: a 2-hour post of 09:20 (id 100), its time up at 11:20 (the game's cancel event at that minute)
    item 11: posted 10:02 with no id, and two identical new listings: ambiguous
    item 10: posted 10:03 (id 114), 4 of its 10 bought by 11:26
    item 12: posted 10:04 (id 115), cancelled a minute later: never seen"""
    s0 = [(50, 7, 20, 100, "VERY_LONG", "c"), (100, 9, 2, 40, "MEDIUM", "c"), (60, 12, 5, 9, "LONG", "c")]
    s1 = [(50, 7, 20, 100, "VERY_LONG", "c"), (110, 7, 5, 90, "LONG", "c"), (111, 8, 3, 50, "LONG", "c"),
          (100, 9, 2, 40, "MEDIUM", "c"), (112, 11, 1, 500, "LONG", "i"), (113, 11, 1, 500, "LONG", "i"),
          (114, 10, 10, 20, "LONG", "c"), (60, 12, 5, 9, "LONG", "c")]
    s2 = [(50, 7, 10, 100, "VERY_LONG", "c"), (112, 11, 1, 500, "LONG", "i"), (113, 11, 1, 500, "LONG", "i"),
          (114, 10, 6, 20, "LONG", "c"), (60, 12, 5, 9, "LONG", "c")]
    snaps = [("2026-12-05T09:26Z", s0), ("2026-12-05T10:26Z", s1), ("2026-12-05T11:26Z", s2)]
    events = [
        _post(-6, 9, 2, 40, dur=1), _ev(-6, "posted", id=100),
        _post(34, 7, 5, 90), _ev(34.02, "posted", id=110), _ev(94, "cancelled_now", id=110, asked=True),
        _post(35, 8, 3, 50),
        _post(36, 11, 1, 500, commodity=False),
        _post(37, 10, 10, 20), _ev(37.02, "posted", id=114),
        _post(38, 12, 1, 10), _ev(38.02, "posted", id=115), _ev(39, "cancelled_now", id=115, asked=True),
        _ev(114, "cancelled_now", id=100),                                           # 09:20 + 2 hours: its end
        _ev(150, "sold", subject="Auction successful: Thing (3)", net=140),
        _ev(150, "expired", subject="Auction expired: Other (2)"),
        _ev(151, "sold", item=10, qty=4, subject="Auction successful: Bolt (4)", net=76),
    ]
    return _write(tmp_path, snaps, events, {7: "Wall", 8: "Thing", 9: "Other", 10: "Bolt", 11: "Robe", 12: "Pin"})


def test_his_listings_are_matched_followed_labelled_and_scored(m, world):
    ds, raw = world
    r = m.run(ds, raw, 114)
    assert r["snapshots"] == 3 and r["listings_in_window"] == 6
    assert r["match"] == {"by_id": 3, "by_price": 1, "ambiguous": 1, "not_seen": 1}
    assert r["logged_ids_found_with_their_item_qty_and_price"] == "3 of 3"
    assert r["ends_of_matched"] == {"cancelled": 1, "sold": 1, "expired": 1, "sold_part": 1}
    cases = {c["item"]: c for c in r["cases"]}
    assert set(cases) == {7, 8, 9}
    # cancelled at the front of the book, a certain fill behind it: the count takes it for a sale (the known flaw)
    assert cases[7]["truth"] == "cancelled" and (cases[7]["sold_lo"], cases[7]["sold_hi"], cases[7]["sold_sure"]) == (5, 5, 0)
    assert cases[8]["truth"] == "sold" and (cases[8]["sold_lo"], cases[8]["sold_hi"]) == (3, 3)
    # ran out in the gap with MEDIUM time left: only the upper bound
    assert cases[9]["truth"] == "expired" and (cases[9]["sold_lo"], cases[9]["sold_hi"]) == (0, 2)
    assert all(c["in_bar"] and c["gap_hours"] == 1.0 for c in r["cases"])
    assert r["partial_fills"] == [{"item": 10, "units": 4, "sold_sure": 4, "sold_lo": 4, "sold_hi": 4, "gap_hours": 1.0,
                                   "from": "raw"}]
    assert r["hourly_rows"] == 0 and {c["from"] for c in r["cases"]} == {"raw"}
    b = r["bar"]
    assert (b["cases_in_bar"], b["sold"], b["cancelled_or_expired"], b["cancelled_or_expired_into_sold_lo"]) == (3, 1, 2, 1)
    assert b["verdict"].startswith("not enough cases yet")
    assert "Alt" not in json.dumps(r, default=str)                                   # no character names in the output


def test_a_post_with_identical_new_listings_is_ambiguous_and_never_guessed(m, world):
    ds, raw = world
    events = m.read_events(ds)
    snaps = m.place_snapshots(m.read_snapshots(raw, 114), events)
    xs = m.listings_from_posts(events, {7, 8, 9, 10, 12})
    m.match(xs, snaps, m.id_points(snaps, events))
    robe = next(x for x in xs if x["item"] == 11)
    assert robe["how"] == "ambiguous" and robe["candidates"] == 2 and robe["aid"] is None
    thing = next(x for x in xs if x["item"] == 8)
    assert thing["how"] == "by_price" and thing["aid"] == 111 and thing["newness_checked"]
    # a listing that stood in the snapshot before the post is not his, even at his price
    snaps[0].df = pd.concat([snaps[0].df, _book([(111, 8, 3, 50, "LONG", "c")])], ignore_index=True)
    snaps[0].ids.add(111)
    ys = m.listings_from_posts(events, {8})
    m.match(ys, snaps)
    assert next(x for x in ys if x["item"] == 8)["how"] == "not_seen"


def test_the_id_window_and_a_snapshot_without_a_time(m):
    pts = [(100, T0, True), (200, T0 + pd.Timedelta(hours=2), True), (150, T0 + pd.Timedelta(hours=1), False)]
    assert m.id_window(pts, T0 + pd.Timedelta(minutes=30)) == (100, 200)
    assert m.id_window(pts, T0 + pd.Timedelta(hours=3)) == (200, 2**62)
    clock = m.id_clock([(i, t) for i, t, _ in pts])
    assert clock(150) == T0 + pd.Timedelta(hours=1)
    assert m.id_clock([(1, T0)]) is None


def test_gear_posts_become_one_listing_each_with_their_ids(m):
    t = T0.timestamp()
    ev = pd.DataFrame([
        {"t": t, "c": "Alt", "e": "post", "item": 5, "qty": 3, "unit": 100, "buyout": 300, "dur": 2},
        {"t": t + 1, "c": "Alt", "e": "posted", "id": 901}, {"t": t + 2, "c": "Alt", "e": "posted", "id": 902},
        {"t": t + 3, "c": "Alt", "e": "posted", "id": 903},
        # Auctionator's history repeats the same post: dropped
        {"t": t, "c": "auctionator", "e": "post", "item": 5, "qty": 3, "unit": 300, "source": "auctionator"},
    ])
    ev["ts"] = pd.to_datetime(ev["t"], unit="s", utc=True)
    xs = m.listings_from_posts(ev)
    assert [(x["qty"], x["aid"]) for x in xs] == [(1, 901), (1, 902), (1, 903)]
    assert xs[0]["units"] == {100, 300} and xs[0]["end"] == T0 + pd.Timedelta(hours=8)


def test_the_bar(m):
    def case(truth, lo, hi=None, qty=5, in_bar=True):
        return {"truth": truth, "sold_lo": lo, "sold_hi": qty if hi is None else hi, "qty": qty, "in_bar": in_bar}
    holds = [case("sold", 5)] * 10 + [case("cancelled", 0)] * 8 + [case("expired", 5)] * 2
    assert m.verdict(holds)["verdict"] == "the count holds"
    over = [case("sold", 5)] * 10 + [case("cancelled", 5)] * 6 + [case("expired", 0)] * 4
    assert m.verdict(over)["verdict"].startswith("it overcounts")
    between = [case("sold", 5)] * 10 + [case("cancelled", 5)] * 3 + [case("cancelled", 0)] * 7
    assert m.verdict(between)["verdict"].startswith("neither")
    missed = [case("sold", 5, hi=4)] * 10 + [case("cancelled", 0)] * 10   # a sold unit outside sold_hi
    assert m.verdict(missed)["verdict"].startswith("neither")
    few = [case("sold", 5)] * 18 + [case("cancelled", 0)] * 2 + [case("cancelled", 0, in_bar=False)] * 9
    assert m.verdict(few)["verdict"].startswith("not enough cases yet (20 of 20; 18 sold, 2 cancelled")


# ----------------------------------------------------------------------- his hourly rows (learn/own_listings/)
def _hour(ts, aid, item, before, after, lo=0, hi=0, sure=0, unit=30, tl="LONG"):
    return {"ts": ts, "gap_h": 1.0, "id": aid, "item": item, "kind": "c", "qty_before": before, "qty_after": after,
            "unit": unit, "tl_before": tl, "tl_after": "" if after == 0 else tl, "lo": lo, "hi": hi, "sure": sure}


def test_his_hourly_rows_are_read_back_and_scored_every_hour(m, tmp_path):
    """No raw snapshot holds the hour his listings left: the collector's rows score them. A fill in an hour the raw
    pair also covers is counted once."""
    from wowgold.own_hours import COLUMNS

    raw = tmp_path / "raw"
    ds = tmp_path / "ds"
    raw.mkdir()
    (ds / "ledger" / "events").mkdir(parents=True)
    (ds / "learn" / "own_listings").mkdir(parents=True)
    events = [
        _post(-10, 20, 5, 30), _ev(-9.98, "posted", id=500),
        _post(-9, 21, 2, 40), _ev(-8.98, "posted", id=501),
        _post(-8, 22, 10, 20), _ev(-7.98, "posted", id=502),
        _ev(175, "cancelled_now", id=500, asked=True),             # 12:21, hours before its end: he cancelled it
        _ev(180, "sold", item=21, qty=2, subject="Auction successful: Cog (2)", net=76),
        _ev(181, "sold", item=22, qty=4, subject="Auction successful: Nut (4)", net=76),
    ]
    (ds / "ledger" / "events" / "2026-12.jsonl").write_text("\n".join(json.dumps(e) for e in events) + "\n", encoding="utf-8")
    t1, t2, t3 = "2026-12-05T10:26Z", "2026-12-05T11:26Z", "2026-12-05T12:26Z"
    rows = [_hour(t1, 500, 20, 5, 5), _hour(t1, 501, 21, 2, 2, unit=40), _hour(t1, 502, 22, 10, 10, unit=20),
            _hour(t2, 500, 20, 5, 5), _hour(t2, 501, 21, 2, 2, unit=40), _hour(t2, 502, 22, 10, 6, 4, 4, 4, unit=20),
            _hour(t3, 500, 20, 5, 0, 5, 5, 0), _hour(t3, 501, 21, 2, 0, 2, 2, 0, unit=40),
            _hour(t3, 502, 22, 6, 6, unit=20)]
    pd.DataFrame(rows, columns=COLUMNS).to_csv(ds / "learn" / "own_listings" / "2026-12.csv", index=False)
    # the raw pair of 10:26 and 11:26 also sees the fill of 502
    s1 = [(500, 20, 5, 30, "LONG", "c"), (501, 21, 2, 40, "LONG", "c"), (502, 22, 10, 20, "LONG", "c")]
    s2 = [(500, 20, 5, 30, "LONG", "c"), (501, 21, 2, 40, "LONG", "c"), (502, 22, 6, 20, "LONG", "c")]
    for k, (when, book) in enumerate([("2026-12-05T10:26Z", s1), ("2026-12-05T11:26Z", s2)]):
        _book(book).assign(ts=when).to_csv(raw / f"raw114_2026-12-0{k}.csv.gz", index=False)

    r = m.run(ds, raw, 114)
    assert r["hourly_rows"] == 9 and r["listings_with_hourly_rows"] == 3
    assert r["match"] == {"by_id": 3} and r["logged_ids_found_with_their_item_qty_and_price"] == "3 of 3"
    cases = {c["item"]: c for c in r["cases"]}
    assert set(cases) == {20, 21} and {c["from"] for c in r["cases"]} == {"hourly"}
    assert cases[20]["truth"] == "cancelled" and (cases[20]["sold_lo"], cases[20]["sold_hi"]) == (5, 5)
    assert cases[21]["truth"] == "sold" and cases[21]["sold_lo"] == 2 and cases[21]["in_bar"]
    assert r["partial_fills"] == [{"item": 22, "units": 4, "sold_sure": 4, "sold_lo": 4, "sold_hi": 4, "gap_hours": 1.0,
                                   "from": "hourly"}]
    assert r["bar"]["cancelled_or_expired_into_sold_lo"] == 1 and r["bar"]["sold_into_sold_lo"] == 1
    # without any raw snapshot the rows alone give the same cases
    r2 = m.run(ds, None, 114)
    assert r2["snapshots"] == 0 and [c["item"] for c in r2["cases"]] == [c["item"] for c in r["cases"]]
    assert "Alt" not in json.dumps(r2, default=str)


def _labels(m, tmp_path, events):
    d = tmp_path / "ledger" / "events"
    d.mkdir(parents=True, exist_ok=True)
    (d / "2026-12.jsonl").write_text("\n".join(json.dumps(e) for e in events) + "\n", encoding="utf-8")
    ev = m.read_events(tmp_path)
    listings = m.listings_from_posts(ev)
    m.label(listings, ev, {})
    return listings


def test_the_game_s_cancel_event_is_a_sale_when_its_mail_follows(m, tmp_path):
    """Nov 30: the alt's posts went from his list within a minute of posting (the game's AUCTION_CANCELED, logged
    "cancelled_now") and their sale mails came an hour later. The event fires for a sale, an expiry and a cancel
    alike: these were sales. Labelled "cancelled" until Dec 2, their sale mails were refused."""
    events = [
        _post(0, 30, 1, 2999), _ev(0.02, "posted", id=600), _ev(0.9, "cancelled_now", id=600),
        _post(0.1, 31, 6, 30), _ev(0.12, "posted", id=601), _ev(0.5, "cancelled_now", id=601),
        _post(0.2, 32, 1, 150), _ev(0.22, "posted", id=602), _ev(0.6, "cancelled_now", id=602),     # no mail yet
        _post(0.3, 33, 1, 114), _ev(0.32, "posted", id=603), _ev(0.7, "cancelled_now", id=603, asked=False),
        _post(0.4, 34, 1, 90), _ev(0.42, "posted", id=604), _ev(3, "cancelled_now", id=604, asked=True),
        _post(0.5, 35, 1, 90), _ev(0.52, "posted", id=605), _ev(480.5, "cancelled_now", id=605),   # its 8 hours end
        _ev(84, "sold", item=30, qty=1, net=3100, subject="Auction successful: Bolt"),
        _ev(84, "sold", item=31, qty=6, net=179, subject="Auction successful: Scraps (6)"),
    ]
    listings = _labels(m, tmp_path / "a", events)
    assert {x["item"]: x["end_label"] for x in listings} == {30: "sold", 31: "sold", 32: "sold_or_cancelled", 33: "sold",
                                                             34: "cancelled", 35: "expired"}
    assert {x["item"]: x["sold_units"] for x in listings}[31] == 6
    # an "Auction cancelled" mail settles the open one as a cancel
    back = _labels(m, tmp_path / "b", events + [_ev(1, "cancelled", item=32, qty=1, subject="Auction cancelled: Hide")])
    assert {x["item"]: x["end_label"] for x in back}[32] == "cancelled"


def test_a_post_of_gear_pieces_is_one_listing_a_piece_at_the_buyout(m, tmp_path):
    """Dec 1: 31 writs at 31s each were logged "unit 100, buyout 3100"; the game made 31 auctions of one."""
    events = [dict(_post(0, 40, 3, 1033, commodity=False), buyout=3100)]
    events += [_ev(0.02 + k / 60, "posted", id=700 + k) for k in range(3)]
    listings = _labels(m, tmp_path, events)
    assert [(x["qty"], x["aid"], x["units"]) for x in listings] == [(1, 700, {3100}), (1, 701, {3100}), (1, 702, {3100})]
