"""The gear watch: suffixes read from the auction, change-only hourly rows, daily rows that weigh by the hour."""

import csv
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pandas as pd
import pytest

from wowgold import gearwatch as gw
from wowgold.store import Store

HEAL, TIGER = 12735, 12727
T0 = datetime(2026, 12, 26, 1, 10, tzinfo=timezone.utc)
REPO = Path(__file__).resolve().parents[1]


def auc(i, item, buyout, sfx=0, tl="LONG", **kw):
    it = {"id": item, "modifiers": [{"type": 28, "value": 5251}]}
    if sfx:
        it["bonus_lists"] = [sfx]
    return {"id": i, "item": it, "buyout": buyout, "quantity": 1, "time_left": tl, **kw}


@pytest.fixture
def env(tmp_path):
    cfg = tmp_path / "config"
    cfg.mkdir()
    (cfg / gw.WATCH_FILE).write_text("item,sfx,uses,best,req,slot\n10101,12735,40,1,53,Legs\n14148,0,9,2,48,Back\n", encoding="utf-8")
    (cfg / gw.SUFFIX_FILE).write_text("sfx,name\n12735,of Healing\n12727,of the Tiger\n", encoding="utf-8")
    st = Store(tmp_path / "data", tmp_path / "cache")
    st.root.mkdir(exist_ok=True)
    st.cache.mkdir(exist_ok=True)
    return st, cfg


def rec(env, ts, *auctions):
    st, cfg = env
    return gw.record(st, 114, {"auctions": list(auctions)}, ts, cfg)


def day(env, d="2026-12-26"):
    p = gw.hourly_path(env[0], 114, d)
    return pd.read_csv(p if p.exists() else p.with_name(p.name + ".gz"))


def test_suffix_of_reads_only_known_ids():
    s = {HEAL: "of Healing"}
    assert gw.suffix_of({"id": 1, "bonus_lists": [99, HEAL]}, s) == HEAL
    assert gw.suffix_of({"id": 1, "bonus_lists": [99]}, s) == 0
    assert gw.suffix_of({"id": 1}, s) == gw.suffix_of(7, s) == gw.suffix_of({"bonus_lists": None}, s) == 0


def test_listings_skip_bids_strangers_and_malformed():
    rows = [auc(1, 10101, 500, HEAL), auc(2, 555, 9), {"id": 3, "item": {"id": 10101}, "bid": 5}, None, {"id": 4}]
    d = gw.listings({"auctions": rows}, {10101}, {HEAL})
    assert d.to_dict("records") == [{"id": 1, "item": 10101, "sfx": HEAL, "unit": 500, "tl": "LONG"}]
    assert gw.listings(None, {1}, set()).empty


def test_each_suffix_apart_and_only_changes_written(env):
    a, b, c = auc(1, 10101, 30000, HEAL), auc(2, 10101, 9000, TIGER), auc(3, 14148, 700)
    assert rec(env, T0, a, b, c) == 4                                   # the mark and three pieces
    assert rec(env, T0 + timedelta(hours=1), a, b, c) == 1              # nothing changed: the mark alone
    # the healing pair is undercut, the tiger pair is bought, the cloak's listing ran out (SHORT)
    c2 = auc(3, 14148, 700, tl="SHORT")
    rec(env, T0 + timedelta(hours=2), a, b, c2)
    rec(env, T0 + timedelta(hours=3), a, auc(4, 10101, 25000, HEAL))
    d = day(env)
    last = d[d["ts"] == "2026-12-26T04:10Z"].set_index(["item", "sfx"])
    assert last.loc[(10101, HEAL), ["n", "min", "p50", "new", "gone"]].tolist() == [2, 25000, 25000, 1, 0]
    assert last.loc[(10101, TIGER), ["n", "gone"]].tolist() == [0, 1]
    assert last.loc[(14148, 0), ["n", "gone"]].tolist() == [0, 0]       # it could have run out: not counted as gone
    assert last.loc[(0, 0), "n"] == 2
    cur, ts = gw.current(env[0], 114)
    assert ts == "2026-12-26T04:10Z" and cur[["item", "sfx", "min"]].values.tolist() == [[10101, HEAL, 25000]]


def test_a_long_gap_leaves_new_and_gone_blank(env):
    rec(env, T0, auc(1, 14148, 700))
    rec(env, T0 + timedelta(hours=9), auc(2, 14148, 600))
    r = day(env).query("item == 14148").iloc[-1]
    assert r["min"] == 600 and pd.isna(r["new"]) and pd.isna(r["gone"])


def test_day_closes_into_weighted_daily_rows(env):
    a = auc(1, 10101, 30000, HEAL)
    for h in range(3):
        rec(env, T0 + timedelta(hours=h), a)                            # 30000 for three snapshots
    rec(env, T0 + timedelta(hours=3), auc(2, 10101, 10000, HEAL))       # 10000 for one, then gone for one
    rec(env, T0 + timedelta(hours=4), auc(9, 14148, 5))
    nxt = T0 + timedelta(days=1)
    rec(env, nxt, a)
    st = env[0]
    assert not gw.hourly_path(st, 114, "2026-12-26").exists() and len(day(env))
    d = pd.read_csv(gw.daily_path(st, 114, "2026-12-26")).set_index(["item", "sfx"])
    x = d.loc[(10101, HEAL)]
    assert (x["hours"], x["snapshots"], x["min_low"], x["min_med"], x["n_avg"]) == (5, 4, 10000, 30000, 0.8)
    assert (x["new"], x["gone"]) == (1, 2)
    # a new day's first snapshot writes every piece even when nothing changed
    assert (10101, HEAL) in set(map(tuple, day(env, "2026-12-27")[["item", "sfx"]].values.tolist()))
    # closing twice adds nothing, and raw days past the 30 go while daily rows stay
    gw.close_days(st, 114, "2026-12-27")
    assert len(pd.read_csv(gw.daily_path(st, 114, "2026-12-26"))) == len(d)
    gw.close_days(st, 114, "2027-02-15")
    m = gw.daily_path(st, 114, "2026-12-26")
    assert not list((st.root / "gear" / "hourly").glob("*/*/*.csv*"))
    assert not m.exists() and len(pd.read_csv(m.with_name(m.name + ".gz"))) == len(d) + 1      # a closed month, gzipped


def test_retention_drops_raw_gear_days_even_when_nothing_is_recorded(env):
    rec(env, T0, auc(1, 14148, 700))
    env[0].apply_retention("2027-02-15", hourly_keep_days=30)
    assert not list((env[0].root / "gear" / "hourly").glob("*/*/*.csv*"))


def test_a_repeated_or_older_snapshot_is_not_written_twice(env):
    cache = env[0].cache / "gear_prev_114.csv.gz"
    a, b = auc(1, 14148, 700), auc(2, 14148, 600)
    rec(env, T0, a)
    old = cache.read_bytes()
    rec(env, T0 + timedelta(hours=1), b)            # one gone, one new
    cache.write_bytes(old)                          # the run died before its cache was saved
    assert rec(env, T0 + timedelta(hours=1), b) == 0
    rec(env, T0 + timedelta(hours=2), b)
    assert day(env).query("item == 14148")[["new", "gone"]].fillna(0).sum().tolist() == [1, 1]
    cache.write_bytes(old)                          # an older cache restored later: not compared with
    rec(env, T0 + timedelta(hours=3), b)
    assert day(env).query("item == 14148")[["new", "gone"]].fillna(0).sum().tolist() == [1, 1]


def test_a_commit_that_failed_does_not_leave_old_prices(env):
    st = env[0]
    rec(env, T0, auc(1, 14148, 700), auc(5, 10101, 900, HEAL))
    p = gw.hourly_path(st, 114, "2026-12-26")
    was = p.read_bytes()
    rec(env, T0 + timedelta(hours=1), auc(2, 14148, 60))
    p.write_bytes(was)                              # the hour's commit was lost, its cache was not
    rec(env, T0 + timedelta(hours=2), auc(2, 14148, 60))
    cur, _ = gw.current(st, 114)
    assert cur[["item", "min"]].values.tolist() == [[14148, 60]]


def test_a_changed_list_is_not_read_as_trades(env):
    st, cfg = env
    x = [auc(1, 14148, 700), auc(2, 555, 50)]
    rec(env, T0, *x)
    (cfg / gw.WATCH_FILE).write_text("item,sfx,uses,best,req,slot\n555,0,9,2,48,Back\n", encoding="utf-8")
    rec(env, T0 + timedelta(hours=1), *x)
    d = day(env)
    assert d[["new", "gone"]].fillna(0).to_numpy().sum() == 0
    assert gw.current(st, 114)[0]["item"].tolist() == [555]


def test_table_joins_list_names_and_usual(env):
    st, cfg = env
    for k in range(4):
        rec(env, T0 + timedelta(days=k), auc(10 + k, 10101, 30000 if k < 3 else 12000, HEAL), auc(50 + k, 10101, 5, TIGER))
    t, _ = gw.table(st, 114, cfg, {10101: "Councillor's Pants"})
    assert t["name"].tolist() == ["Councillor's Pants of Healing"]      # the tiger pair is not on the list
    assert t.iloc[0]["usual"] == 30000 and t.iloc[0]["days"] == 3 and t.iloc[0]["ratio"] == pytest.approx(0.4)


def test_no_list_and_damaged_cache(env):
    st, cfg = env
    (st.cache / "gear_prev_114.csv.gz").write_bytes(b"not gzip")
    assert rec(env, T0, auc(1, 14148, 700)) == 2
    (cfg / gw.WATCH_FILE).unlink()
    assert rec(env, T0 + timedelta(hours=1), auc(1, 14148, 700)) is None


def test_the_committed_list_is_sound():
    sfx = gw.load_suffixes(REPO / "config")
    watch = gw.load_watch(REPO / "config")
    assert sfx[12735] == "of Healing" and sfx[12727] == "of the Tiger"
    assert len(watch) > 3000 and all(s == 0 or s in sfx for _, s in watch)
    assert all(1 <= w["best"] <= 10 and w["uses"] >= 1 and 1 <= w["req"] <= 60 for w in watch.values())
    with (REPO / "config" / gw.WATCH_FILE).open(encoding="utf-8") as fh:
        rows = list(csv.DictReader(fh))
    assert len(rows) == len(watch)
