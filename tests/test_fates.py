"""Listing fates (fates.py): each fate on hand-made books, and the collect hook's rules."""
from __future__ import annotations

import shutil
from datetime import datetime, timedelta, timezone

import pandas as pd

from wowgold import fates
from wowgold.fates import COUNTS, KEYS, listing_fates, summary
from wowgold.store import Store

from test_collect_robust import _Client, _setup


def _book(rows):
    """rows: (id, item, qty, unit, tl, kind)"""
    return pd.DataFrame(rows, columns=["id", "item", "qty", "unit", "tl", "kind"])


def _fate_of(cells: pd.DataFrame, **key) -> pd.Series:
    m = pd.Series(True, index=cells.index)
    for k, v in key.items():
        m &= cells[k] == v
    return cells[m][COUNTS].sum()


def test_every_fate_on_one_commodity_book():
    # item 7, the buyers' order: 100 (id 12, newest first), 100 (id 11), 104 (id 13), 110 (id 10), 300 (id 14)
    prev = _book([
        (10, 7, 5, 110, "LONG", "c"),        # behind the walk, untouched; a new listing posted at 100: passed
        (11, 7, 20, 100, "LONG", "c"),       # second in line, partly bought: partial (and the walk ends here)
        (12, 7, 10, 100, "VERY_LONG", "c"),  # first in line, gone: taken
        (13, 7, 4, 104, "LONG", "c"),        # gone from behind the walk, long-dated: pulled
        (14, 7, 3, 300, "SHORT", "c"),       # gone from behind the walk, short-dated: lapsed
        (20, 8, 6, 50, "LONG", "c"),         # item 8: nothing happened, nothing new: stood
    ])
    curr = _book([
        (10, 7, 5, 110, "LONG", "c"),
        (11, 7, 12, 100, "LONG", "c"),
        (20, 8, 6, 50, "LONG", "c"),
        (30, 7, 8, 100, "VERY_LONG", "c"),   # born: matched the lowest, first in line now
        (31, 7, 2, 95, "VERY_LONG", "c"),    # born: under the lowest
    ])
    c = listing_fates(prev, curr, fresh_above=11)
    assert list(c.columns) == KEYS + COUNTS
    s = summary(c)
    assert (s["n"], s["units"]) == (6, 48)
    assert (s["taken_n"], s["taken_u"]) == (1, 10)
    assert (s["partial_n"], s["partial_u"]) == (1, 8)          # 20 -> 12: the units taken
    assert (s["pulled_n"], s["pulled_u"]) == (1, 4)
    assert (s["lapsed_n"], s["lapsed_u"]) == (1, 3)
    assert (s["passed_n"], s["passed_u"]) == (1, 5)
    assert (s["stood_n"], s["stood_u"]) == (1, 6)
    assert (s["born_n"], s["born_u"]) == (2, 10)
    # the cells: id 12 was first in line at the lowest and fresh (above 11); id 11 second and old
    assert _fate_of(c, band="eq1", pos="1", age="fresh")["taken_n"] == 1
    assert _fate_of(c, band="eq1", pos="2-5", age="old")["partial_n"] == 1
    assert _fate_of(c, band="le1.05", pos="2-5", age="fresh")["pulled_n"] == 1     # 104 against 100
    assert _fate_of(c, band="gt2", pos="*", age="*")["lapsed_n"] == 1              # deep bands are pooled
    assert _fate_of(c, band="le1.2", pos="2-5", age="old")["passed_n"] == 1        # 110: within 1.2x
    # born: the one under the lowest is first in the new book; the matched one second (95 goes first)
    assert _fate_of(c, band="lt1", pos="1")["born_n"] == 1
    assert _fate_of(c, band="eq1", pos="2-5")["born_n"] == 1
    # every listing ends in exactly one fate
    assert sum(s[f"{f}_n"] for f in fates.FATES) == s["n"]


def test_a_newer_listing_at_the_same_price_is_ahead_but_an_older_one_is_not():
    prev = _book([(5, 7, 10, 100, "LONG", "c"), (9, 7, 10, 100, "LONG", "c")])
    newer = _book([(5, 7, 10, 100, "LONG", "c"), (9, 7, 10, 100, "LONG", "c"), (12, 7, 1, 100, "LONG", "c")])
    assert summary(listing_fates(prev, newer))["passed_n"] == 2
    dearer = _book([(5, 7, 10, 100, "LONG", "c"), (9, 7, 10, 100, "LONG", "c"), (12, 7, 1, 101, "LONG", "c")])
    s = summary(listing_fates(prev, dearer))
    assert (s["passed_n"], s["stood_n"]) == (0, 2)
    c = listing_fates(prev, dearer)
    assert (c[c["n"] > 0]["age"] == "?").all()                            # no line to date them by


def test_an_untouched_listing_at_the_front_ends_the_walk():
    """Buyers take the newest at the lowest first: when that one stands, anything gone behind it was pulled."""
    prev = _book([(5, 7, 10, 100, "LONG", "c"), (9, 7, 10, 100, "LONG", "c")])
    curr = _book([(9, 7, 10, 100, "LONG", "c")])
    s = summary(listing_fates(prev, curr))
    assert (s["taken_n"], s["pulled_n"], s["stood_n"]) == (0, 1, 1)


def test_gear_is_one_listing_one_unit_and_empty_books_give_no_cells():
    prev = _book([(1, 50, 1, 900, "LONG", "i"), (2, 50, 1, 1000, "LONG", "i")])
    curr = _book([(2, 50, 1, 1000, "LONG", "i")])
    c = listing_fates(prev, curr)
    assert set(c["kind"]) == {"i"} and summary(c)["taken_n"] == 1 and summary(c)["stood_n"] == 1
    assert listing_fates(prev, prev.iloc[0:0]).empty and listing_fates(None, curr).empty


# ----------------------------------------------------------------------------- the collect hook
def _fates_rows(paths, house=114) -> pd.DataFrame:
    return fates.load(Store(paths.data, paths.cache), house, sorted({datetime.now(timezone.utc).strftime("%Y-%m"),
                      (datetime.now(timezone.utc) - timedelta(days=1)).strftime("%Y-%m")}))


def test_collect_records_an_hour_of_fates_once(tmp_path):
    from wowgold.collect import run_collection

    paths, settings = _setup(tmp_path)
    t0 = datetime.now(timezone.utc).replace(second=0, microsecond=0) - timedelta(hours=3)
    rep = run_collection(_Client(t0), settings, paths, {2447})["houses"][0]
    assert rep["fates"] is None                                   # a first snapshot: nothing to diff against
    rep = run_collection(_Client(t0 + timedelta(hours=1), n=35), settings, paths, {2447})["houses"][0]
    assert rep["fates"] and rep["fates"] > 0
    rows = _fates_rows(paths)
    assert set(rows["ts"]) == {(t0 + timedelta(hours=1)).strftime("%Y-%m-%dT%H:%MZ")}
    assert (rows["gap_h"] == 1.0).all() and int(rows["n"].sum()) == 80 and set(rows["age"]) <= {"?", "*"}
    # the next hour knows which listings were posted in the hour before its baseline (here: none, all are dated old)
    run_collection(_Client(t0 + timedelta(hours=2), n=30), settings, paths, {2447})
    rows = _fates_rows(paths)
    assert rows["ts"].nunique() == 2 and set(rows[rows["ts"] == rows["ts"].max()]["age"]) <= {"old", "*"}
    # a forced re-collect of the same snapshot adds nothing
    before = len(rows)
    run_collection(_Client(t0 + timedelta(hours=2), n=30), settings, paths, {2447}, force=True)
    assert len(_fates_rows(paths)) == before


def test_no_fates_from_a_stale_baseline_or_the_same_snapshot(tmp_path):
    from wowgold.collect import run_collection

    paths, settings = _setup(tmp_path)
    t0 = datetime.now(timezone.utc).replace(second=0, microsecond=0) - timedelta(hours=3)
    run_collection(_Client(t0), settings, paths, {2447})
    saved = tmp_path / "cache_t0"
    shutil.copytree(paths.cache, saved)
    run_collection(_Client(t0 + timedelta(hours=1), n=35), settings, paths, {2447})
    n1 = len(_fates_rows(paths))
    shutil.rmtree(paths.cache)
    shutil.copytree(saved, paths.cache)                     # an older baseline than the data branch has
    rep = run_collection(_Client(t0 + timedelta(hours=1), n=35), settings, paths, {2447})["houses"][0]
    assert rep["status"] == "same-snapshot" and len(_fates_rows(paths)) == n1
    rep = run_collection(_Client(t0 + timedelta(hours=2), n=30), settings, paths, {2447})["houses"][0]
    assert rep["baseline"] == "stale" and rep["fates"] is None and len(_fates_rows(paths)) == n1


def test_a_broken_fates_count_never_costs_the_snapshot(tmp_path, monkeypatch):
    from wowgold.collect import run_collection

    paths, settings = _setup(tmp_path)
    t0 = datetime.now(timezone.utc).replace(second=0, microsecond=0) - timedelta(hours=2)
    run_collection(_Client(t0), settings, paths, {2447})

    def boom(*a, **k):
        raise ValueError("bad book")

    monkeypatch.setattr(fates, "listing_fates", boom)
    rep = run_collection(_Client(t0 + timedelta(hours=1), n=35), settings, paths, {2447})
    h = rep["houses"][0]
    assert h["status"] == "ok" and h["sales_estimated"] is True and h["fates"] is None
    assert any("fates 114" in w for w in rep["warnings"])
    assert Store(paths.data, paths.cache).load_prev(114)[1] is not None


def test_closed_months_of_fates_are_gzipped_and_still_read(tmp_path):
    st = Store(tmp_path / "d", tmp_path / "c")
    p = st.root / "learn" / "fates" / "114" / "2026-11.csv"
    row = pd.DataFrame([{"ts": "2026-11-30T23:26Z", "gap_h": 1.0, "kind": "c", "band": "eq1", "pos": "1", "age": "old",
                         **{k: 1 for k in COUNTS}}])
    st.append_rows(p, row, fates.COLUMNS)
    st.apply_retention("2026-12-03")
    assert not p.exists() and p.with_name("2026-11.csv.gz").exists()
    assert len(fates.load(st, 114, ["2026-11"])) == 1
