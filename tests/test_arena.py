"""The Gurubashi Arena v2 (src/wowgold/lab): fills, exits, the merchant floor, Murloc twins, the honest null, seasons,
determinism, no look-ahead (rebuilding the world from the data each day), and storage."""

from __future__ import annotations

import gzip
import json
from datetime import date, timedelta

import numpy as np
import pandas as pd
import pytest

from wowgold.lab import arena as A
from wowgold.lab import genome as G
from wowgold.lab import hall as H
from wowgold.lab import qd
from wowgold.lab import stats as S
from wowgold.lab.engine import CUT, UNDERCUT, Book, Market
from wowgold.lab.panel import GROUPS, Panel, build_panel, by_source, causal_scan_flags, merchant_floor
from wowgold.lab.signals import DayFeatures, family_score, ffill
from wowgold.lab.trials import Cell, evidence, paired, run_cells
from wowgold.lab.world import make_house, make_world
from wowgold.store import DAILY_COLUMNS, Store

SUB = {"herbs": 9, "leather": 6, "cloth": 5, "metal": 7}


# ---------------------------------------------------------------------------- a synthetic market, as daily rollups
def synth_market(houses=(114, 117, 111), n_items=80, n_days=36, seed=7, scan_days=0, drift=0.0, start=date(2026, 11, 1)):
    """Daily rollups for several houses that share the game's moves (a common factor), each with its own players
    (a house factor and its own noise). Blackwater (117) trades a little cheaper. The primary's first `scan_days`
    days are Auctionator scan rows (no sales)."""
    rng = np.random.default_rng(seed)
    days = [(start + timedelta(days=k)).isoformat() for k in range(n_days)]
    items = np.arange(2000, 2000 + n_items)
    base = rng.uniform(80, 30_000, n_items)
    common = np.cumsum(rng.normal(drift, 0.02, n_days))
    meta = {}
    kinds = list(SUB)
    for k, i in enumerate(items):
        kind = kinds[k % 4]
        meta[int(i)] = {"id": int(i), "name": f"Item {i}", "class_id": 7, "subclass_id": SUB[kind], "level": 10 + (k // 4) % 30,
                        "sell": int(base[k] * 0.4) if k % 6 == 0 else 0}
    out = {}
    for h in houses:
        hr = np.random.default_rng([seed, h])
        house = np.cumsum(hr.normal(0, 0.01, n_days))
        idio = np.cumsum(hr.normal(0, 0.05, (n_items, n_days)), axis=1)
        lvl = 0.92 if h == 117 else 1.0
        typ = base[:, None] * lvl * np.exp(common[None, :] + house[None, :] + idio)
        qty = np.round(hr.uniform(30, 900, (n_items, 1)) * np.exp(hr.normal(0, 0.3, (n_items, n_days))))
        sold = np.round(qty * hr.uniform(0.05, 0.4, (n_items, n_days)))
        rows = []
        for k, i in enumerate(items):
            for t, d in enumerate(days):
                if hr.random() < 0.04:
                    continue
                scan = h == houses[0] and t < scan_days
                p = round(float(typ[k, t]), 2)
                rows.append({"day": d, "item": int(i), "obs": np.nan if scan else 24, "min_low": round(p * 0.95),
                             "mkt_avg": p, "mkt_last": p, "p50_avg": p, "qty_avg": float(qty[k, t]), "qty_max": float(qty[k, t]),
                             "n_avg": 5.0, "sold_lo": -1 if scan else float(sold[k, t]), "sold_hi": -1 if scan else float(sold[k, t]),
                             "new_qty": -1 if scan else float(qty[k, t] * 0.1)})
        out[h] = pd.DataFrame(rows, columns=DAILY_COLUMNS)
    return out, meta, days


def small_cfg(**over) -> dict:
    cfg = A.load_config(None)
    cfg.update({"population": 96, "murlocs": 16, "min_per_family": 3, "start_min_items": 20, "min_api_days": 5,
                "min_house_days": 5, "history_days": 60})
    cfg["trials"] = {"days": 10, "min_days": 5, "past": 1, "twins": 3}
    cfg["promote"] = dict(cfg["promote"], twins=5, per_season=4, min_days=7, min_trades=3)
    cfg["stress"] = dict(cfg["stress"], paths=2, top=10, days=10)
    for k, v in over.items():
        cfg[k] = v
    return cfg


def run_market(tmp_path, data, meta, days, cfg=None, name="d", upto=None) -> A.Arena | None:
    store = Store(tmp_path / name, tmp_path / (name + "_c"))
    today = (date.fromisoformat(upto or days[-1]) + timedelta(days=1)).isoformat()
    primary = next(iter(data))
    return A.run(store, cfg or small_cfg(), data[primary], meta, today=today,
                 other_daily={h: d for h, d in data.items() if h != primary})


def bar(day="2026-11-02", typ=100.0, qty=100.0, sold=40.0, floor=0.0, dep=0.0, scan=False, sold_ref=None) -> Market:
    return Market(day, np.array([typ]), np.array([qty]), np.array([sold]), np.array([typ]), np.array([dep]),
                  {7: 0}, scan=scan, floor=np.array([floor]),
                  sold_ref=None if sold_ref is None else np.array([sold_ref]))


GENE = {"family": "dip", "n": 5, "k": 2.0, "patience": 1, "tp": 0.2, "sl": 0.2, "hold": 5, "target": "fixed"}


# ---------------------------------------------------------------------------- the book
def test_order_fills_at_next_days_price_only_under_the_limit():
    b = Book(cash=10_000)
    assert b.place(7, limit=105, budget=1_000, day="2026-11-01", g=GENE)
    b.settle(bar("2026-11-02", typ=110), [], {})
    assert not b.positions and b.orders                      # 110 > limit: waits
    b.settle(bar("2026-11-03", typ=101), [], {})              # past patience (1 day): dropped
    assert not b.positions and not b.orders
    b.place(7, limit=105, budget=1_000, day="2026-11-03", g=GENE)
    b.settle(bar("2026-11-04", typ=100), [], {})
    (p,) = b.positions
    assert p["px"] == 100 and p["units"] == 10 and b.cash == pytest.approx(9_000)
    assert p["target"] == pytest.approx(100 * 1.2 / (1 - CUT), rel=1e-3)


def test_buys_at_most_a_tenth_of_the_listings_and_pays_a_premium_on_scan_days():
    b = Book(cash=1_000_000)
    b.place(7, limit=200, budget=100_000, day="2026-11-01", g=GENE)
    b.settle(bar("2026-11-02", typ=100, qty=50, scan=True), [], {})
    (p,) = b.positions
    assert p["units"] == 5 and p["px"] == pytest.approx(103)


def test_target_stop_time_and_never_same_day():
    trades = []
    b = Book(cash=10_000)
    b.place(7, limit=200, budget=1_000, day="2026-11-01", g=GENE)
    b.settle(bar("2026-11-02", typ=100), trades, {})
    b.settle(bar("2026-11-02", typ=500), trades, {})          # same day: no sale
    assert b.positions and not trades
    b.settle(bar("2026-11-03", typ=200), trades, {"id": 1})
    assert not b.positions and trades[0]["reason"] == "target"
    b.place(7, limit=200, budget=1_000, day="2026-11-03", g=GENE)
    b.settle(bar("2026-11-04", typ=100), trades, {})
    b.settle(bar("2026-11-05", typ=70), trades, {})
    assert trades[-1]["reason"] == "stop"
    assert trades[-1]["out"] == pytest.approx(70 * UNDERCUT * (1 - CUT), rel=1e-3)


def test_a_day_with_no_sales_sells_nothing_on_the_ah():
    """Q13: sold == 0 on an API day means no buyer came. Unknown sales use the recent measured rate."""
    trades = []
    b = Book(cash=100_000)
    b.place(7, limit=200, budget=5_000, day="2026-11-01", g=dict(GENE, sl=0))
    b.settle(bar("2026-11-02", typ=100, qty=500), trades, {})
    b.settle(bar("2026-11-03", typ=200, qty=500, sold=0), trades, {})
    assert not trades and b.positions[0]["sold"] == 0             # at the target, but nobody bought
    b.settle(bar("2026-11-04", typ=200, qty=500, sold=float("nan"), sold_ref=8), trades, {})
    assert b.positions and b.positions[0]["sold"] == 2            # a quarter of the recent measured sales


def test_merchant_floor_caps_losses_and_flips_buys_under_it():
    trades = []
    b = Book(cash=10_000)
    b.place(7, limit=200, budget=1_000, day="2026-11-01", g=GENE)
    b.settle(bar("2026-11-02", typ=100, floor=90), trades, {})
    m = bar("2026-11-03", typ=20, floor=90)
    assert b.mark(m) == pytest.approx(b.cash + 10 * 90)
    b.settle(m, trades, {})
    assert trades[-1]["reason"] == "merchant" and trades[-1]["out"] == pytest.approx(90)


def test_arbitrage_buys_on_the_source_and_sells_at_home_after_the_trip():
    b = Book(cash=100_000)
    g = {"family": "arb", "g": 0.06, "prem": 0.0, "size": 0.1, "patience": 1, "tp": 0.1, "sl": 0, "hold": 7, "target": "fixed"}
    b.place(7, limit=80, budget=5_000, day="2026-11-01", g=g, src=True)
    m = bar("2026-11-02", typ=120, qty=100)
    m.alt_typ, m.alt_qty = np.array([80.0]), np.array([400.0])
    b.settle(m, [], {})
    (p,) = b.positions
    assert p["px"] == 80 and p["units"] == 40 and p["ready"] == "2026-11-04"   # bought on the goblin AH
    trades = []
    b.settle(bar("2026-11-03", typ=200, qty=100), trades, {})
    assert not trades                                                      # still on its way
    b.settle(bar("2026-11-04", typ=200, qty=100), trades, {})
    assert b.positions[0]["sold"] == 10 and b.positions[0]["reason"] == "target"   # a quarter of the day's 40 sales


# ---------------------------------------------------------------------------- the panel: causal
def test_merchant_floor_trusts_verified_prices_as_of_each_day():
    meta = {1: {"sell": 100, "source": "wow-classic-items"}, 2: {"sell": 100}, 3: {"sell": 100, "source": "client-db"},
            4: {"sell": 100, "sell_source": "addon", "source": "wow-classic-items"}}
    days = ["2026-11-01", "2026-11-02", "2026-11-03"]
    changes = [{"item": 2, "old": 60, "new": 100, "seen": "2026-11-02T16:00:00+00:00"}]
    fl = merchant_floor(np.array([1, 2, 3, 4]), meta, days, changes)
    assert fl[0].tolist() == [0, 0, 0]                 # dataset only: never a floor
    assert fl[1].tolist() == [60, 100, 100]            # the old price until the change was seen
    assert fl[2].tolist() == [100] * 3 and fl[3].tolist() == [100] * 3


def test_scan_cleaning_uses_only_earlier_days():
    d = pd.DataFrame({"item": [1] * 8, "day": [f"2026-11-0{k}" for k in range(1, 9)],
                      "mkt_avg": [100, 101, 99, 100, 300, 100, 102, 400]})
    f = causal_scan_flags(d)
    assert bool(f.iloc[4]) and bool(f.iloc[7])         # spikes, the last day included (live and replay agree)
    g = causal_scan_flags(d.iloc[:5])
    assert bool(g.iloc[4]) == bool(f.iloc[4])


def test_api_cells_never_mix_with_scans():
    data, meta, days = synth_market(houses=(114,), n_days=20, scan_days=8)
    full = build_panel(data[114], meta)
    api = by_source(full, "api")
    scan = by_source(full, "scan")
    assert api.source[:8] == ["none"] * 8 and api.source[8] == "api"
    assert np.isnan(api.typ[:, :8]).all() and not np.isnan(api.typ[:, 8:]).all()
    assert scan.n_days == 8 and np.isnan(scan.sold).all()


def test_sales_need_enough_snapshots():
    data, meta, days = synth_market(houses=(114,), n_days=10)
    d = data[114].copy()
    d.loc[d["day"] == days[0], "obs"] = 5            # the Mac was awake for five snapshots that day
    p = build_panel(d, meta)
    assert np.isnan(p.sold[:, 0]).all() and not np.isnan(p.sold[:, 1]).all()


def test_items_are_admitted_causally():
    data, meta, days = synth_market(houses=(114,), n_days=12)
    p = build_panel(data[114], meta)
    f = DayFeatures(p, 1, ffill(p.typ))
    assert not f.eligible.any()                        # two days of history: nobody tradable yet


# ---------------------------------------------------------------------------- genomes and signals
def test_genomes_are_valid_and_mutation_stays_on_the_grid():
    rng = np.random.default_rng(1)
    for fam in G.STRATEGY_FAMILIES:
        g = G.random_genome(rng, fam)
        assert g["family"] == fam
        for _ in range(20):
            g = G.mutate(g, rng)
            for k, v in g.items():
                grid = G._grid(fam, k)
                if grid:
                    assert v in grid, (fam, k, v)
        assert G.describe(g).startswith("Buys ")


def _recipes(items):
    return [{"crafted_item": int(items[k]), "crafted_qty": 1, "reagents": [[int(items[k + 1]), 2], [int(items[k + 2]), 1]]}
            for k in range(0, min(len(items) - 2, 60), 3)]


def test_signals_never_read_later_days():
    data, meta, days = synth_market(n_days=30)
    p = build_panel(data[114], meta)
    hx = make_house(114, p, 0.05, meta, _recipes(p.items), {})
    cut = p.truncated(22)
    hx2 = make_house(114, cut, 0.05, meta, _recipes(cut.items), {})
    for fam in G.STRATEGY_FAMILIES:
        for seed in range(3):
            g = G.random_genome(np.random.default_rng(seed), fam)
            full = family_score(g, DayFeatures(p, 22, hx.ff, {}, hx), p.groups["all"])
            part = family_score(g, DayFeatures(cut, 22, hx2.ff, {}, hx2), cut.groups["all"])
            np.testing.assert_array_equal(np.isnan(full), np.isnan(part), err_msg=fam)
            np.testing.assert_allclose(np.nan_to_num(full), np.nan_to_num(part), err_msg=fam)


def test_reagent_watch_families():
    """Cost push (Alchemist): materials 30% dearer in 3 days, the good flat -> buy the good. Demand pull (Herbalist):
    the good 30% up in 3 days, a material flat -> buy the material."""
    n_days = 10
    dd = [(date(2026, 11, 1) + timedelta(days=k)).isoformat() for k in range(n_days)]
    items = np.array([501, 502, 503])                       # the good, material A (x2), material B (x1)
    typ = np.vstack([np.full(n_days, 300.0), np.full(n_days, 100.0), np.full(n_days, 100.0)])
    typ[1, 6:] = 130.0                                      # A dearer from day 6: cost 300 -> 360 (+20%)
    qty = np.full((3, n_days), 500.0)
    groups = {g: np.ones(3, dtype=bool) for g in GROUPS}
    p = Panel(dd, items, typ * 0.97, typ, qty, qty * 0.1, ["api"] * n_days, groups, None, {}, np.zeros((3, n_days)))
    rec = [{"crafted_item": 501, "crafted_qty": 1, "reagents": [[502, 2], [503, 1]]}]
    hx = make_house(114, p, 0.05, None, rec, {})
    g = dict(G.random_genome(np.random.default_rng(0), "costpush"), k=3, r=0.15, mv=0.05)
    sc = family_score(g, DayFeatures(p, 8, hx.ff, {}, hx), groups["all"])
    assert sc[0] > 0.15 and np.isnan(sc[1:]).all()
    # the rise must already show the day before: on day 6 alone it doesn't count
    assert np.isnan(family_score(g, DayFeatures(p, 6, hx.ff, {}, hx), groups["all"])).all()
    typ2 = np.vstack([np.full(n_days, 300.0), np.full(n_days, 100.0), np.full(n_days, 100.0)])
    typ2[0, 6:] = 400.0                                     # the good jumps 33%, its materials don't
    p2 = Panel(dd, items, typ2 * 0.97, typ2, qty, qty * 0.1, ["api"] * n_days, groups, None, {}, np.zeros((3, n_days)))
    hx2 = make_house(114, p2, 0.05, None, rec, {})
    g2 = dict(G.random_genome(np.random.default_rng(0), "pull"), k=3, j=0.25, mv=0.05, sh=0.25)
    sc2 = family_score(g2, DayFeatures(p2, 8, hx2.ff, {}, hx2), groups["all"])
    assert np.isnan(sc2[0]) and sc2[1] > 0.25 and sc2[2] > 0.25
    assert np.isnan(family_score(dict(g2, sh=0.5), DayFeatures(p2, 8, hx2.ff, {}, hx2), groups["all"])[2])   # B: 1/3 of the cost


# ---------------------------------------------------------------------------- twins and the null
def _null_world(seed: int, drift: float, n_items=200, n_days=40):
    rng = np.random.default_rng(seed)
    dd = [(date(2026, 10, 1) + timedelta(days=k)).isoformat() for k in range(n_days)]
    base = np.exp(rng.uniform(np.log(500), np.log(50_000), n_items))
    common = np.cumsum(rng.normal(drift, 0.01, n_days))
    typ = np.exp(np.log(base)[:, None] + common[None, :] + np.cumsum(rng.normal(0, 0.05, (n_items, n_days)), axis=1))
    qty = np.round(rng.uniform(30, 3000, (n_items, 1)) * np.exp(rng.normal(0, 0.3, (n_items, n_days))))
    sold = np.round(qty * rng.uniform(0.05, 0.3, (n_items, n_days)))
    typ[rng.random((n_items, n_days)) < 0.05] = np.nan
    groups = {g: np.zeros(n_items, dtype=bool) for g in GROUPS}
    groups["all"][:] = True
    for j, g in enumerate(GROUPS[1:]):
        groups[g][j::10] = True
    p = Panel(dd, np.arange(10_000, 10_000 + n_items), typ * 0.97, typ, qty, sold, ["api"] * n_days, groups, None, {},
              np.zeros((n_items, n_days)))
    return make_world(114, {114: make_house(114, p, 0.05)})


def test_twins_copy_timing_and_size_but_not_the_items():
    w = _null_world(1, 0.0)
    rng = np.random.default_rng(3)
    ents = [(i, G.random_genome(rng, f)) for i, f in enumerate(["dip", "trend", "weekday", "drop", "laggard"] * 4)]
    cells = [Cell(0, 114, "api", 8, 28)]
    runs = run_cells(w, ents, cells, seed=1, bankroll=1_000_000, deposit=0.15, twins=3)
    pairs = paired(runs, cells, 3)
    assert pairs
    for (cid, gid), v in pairs.items():
        r0, tw = v["run"], v["twins"]
        for t in tw:
            assert abs(t.stats["trades"] - r0.stats["trades"]) <= max(4, 0.5 * r0.stats["trades"])
        assert len(v["d"]) == 20 and (v["p"] is None or len(v["p"]) == 20)


def test_houses_in_parallel_give_the_same_runs():
    data, meta, days = synth_market(n_days=24)
    hs = {h: make_house(h, by_source(build_panel(d, meta), "api"), 0.05, meta, [], {}) for h, d in data.items()}
    w = make_world(114, hs)
    rng = np.random.default_rng(2)
    ents = [(i, G.random_genome(rng)) for i in range(12)]
    cells = [Cell(i, h, "api", 8, 22) for i, h in enumerate(sorted(hs))]
    a = run_cells(w, ents, cells, seed=3, bankroll=1_000_000, deposit=0.15, twins=3, workers=1)
    b = run_cells(w, ents, cells, seed=3, bankroll=1_000_000, deposit=0.15, twins=3, workers=2)
    assert a.keys() == b.keys()
    for k in a:
        np.testing.assert_array_equal(a[k].eq, b[k].eq)
        np.testing.assert_array_equal(a[k].x, b[k].x)
        assert a[k].stats == b[k].stats


def test_the_luck_line_holds_on_markets_with_no_edge():
    """The red team's acceptance test (Q01/Q02/Q05): on random-walk markets falling, flat or rising, challengers
    judged against their twins 'beat luck' about 5% of the time and the FDR watch list stays (nearly) empty."""
    shares, watch = [], []
    for drift in (-0.01, 0.0, 0.01):
        for seed in range(2):
            w = _null_world(seed, drift)
            rng = np.random.default_rng(seed)
            fams = [f for f in G.STRATEGY_FAMILIES if f not in ("arb", "forecast", "event", "undercost", "mats", "pairs")]
            ents = [(i, G.random_genome(rng, fams[i % len(fams)])) for i in range(150)]
            cells = [Cell(0, 114, "api", 8, 23), Cell(1, 114, "api", 24, 39)]
            runs = run_cells(w, ents, cells, seed=seed, bankroll=1_000_000, deposit=0.15, twins=3)
            ev, pl = evidence(cells, paired(runs, cells, 3))
            ids = [g for g in ev if ev[g]["trades"] >= 6 and g in pl]
            pv = S.calibrated_pvalues([ev[g]["t"] for g in ids], [pl[g]["t"] for g in ids])
            shares.append(float(np.mean(pv < 0.05)))
            watch.append(int(S.bh(pv, 0.1).sum()))
    assert np.mean(shares) < 0.09, shares
    # BH at q = 0.1: under no edge at all a run finds anything at most about 10% of the time (in clusters when it does)
    assert sum(1 for w_ in watch if w_) <= 2, watch


# ---------------------------------------------------------------------------- statistics
def test_statistics_behave():
    rng = np.random.default_rng(0)
    assert S.bh(np.array([0.01, 0.04, 0.03, 0.005, 0.2, 0.5]), 0.1).tolist() == [True, True, True, True, False, False]
    assert S.ebh([50, 12, 3, 1, 0.5], 0.1).tolist() == [True, False, False, False, False]
    null = [max(S.betting_e(list(2 * rng.random(40) - 1))) for _ in range(300)]
    assert np.mean(np.array(null) >= 10) <= 0.1                         # Ville: at most alpha
    assert S.min_trl(0.2) == pytest.approx(70, abs=1)
    p = S.dl_pool([0.1, 0.2, 0.05], [0.01, 0.02, 0.015])
    assert 0.05 < p["mu"] < 0.2
    F = np.array([[1, 1], [0, 0], [2, 0], [0, 2]])
    order, front, _ = S.nsga_order(F)
    assert front.tolist() == [0, 1, 0, 0]
    assert S.pbo_cscv(rng.normal(0, 0.01, (28, 100)))["pbo"] > 0.2


def test_tpe_learns_from_the_hall():
    rng = np.random.default_rng(1)
    rows = []
    for i in range(200):
        g = G.random_genome(rng, "dip")
        rows.append({"g": g, "theta": (0.1 if g["group"] == "herbs" else 0.0) + rng.normal(0, 0.01), "season": 1, "days": 20})
    rows = H.season_adjusted(rows)
    picks = [H.tpe_propose(rows, "dip", rng, set()) for _ in range(30)]
    assert sum(p["group"] == "herbs" for p in picks) >= 15
    alloc = H.allocate({"mutation": [9, 1], "explorer": [1, 9]}, 100, rng, list(H.OPS))
    assert sum(alloc.values()) == 100 and min(alloc.values()) >= 9 and max(alloc.values()) <= 51


def test_archive_keeps_niches():
    a = qd.update({}, [{"id": i, "g": {"family": "dip", "group": "herbs"}, "cell": "herbs:h0f0", "score": i / 10} for i in range(6)], 1)
    assert [m["id"] for m in a["herbs:h0f0"]] == [5, 4, 3, 2]
    assert qd.champions(a) == {2, 3, 4, 5}


# ---------------------------------------------------------------------------- the arena
def test_arena_runs_on_every_house_and_keeps_its_yardsticks(tmp_path):
    data, meta, days = synth_market(n_days=36)
    ar = run_market(tmp_path, data, meta, days)
    assert ar is not None and ar.meta["last_day"] == days[-1]
    assert ar.meta["season"] >= 3 and sorted(ar.meta["houses"]) == [111, 114, 117]
    assert len(ar.ids("strategy")) == 96 and len(ar.ids("murloc")) == 16 and len(ar.ids("council")) == 4
    seasons = ar.store.read_jsonl("arena/seasons.jsonl")
    assert len(seasons) == ar.meta["season"]
    s = seasons[-1]
    assert {c["house"] for c in s["cells"]} == {111, 114, 117}
    assert s["judged"] > 0 and s["tests"]["tested"] > 0
    assert any(x.get("forward") for x in seasons[1:])                       # the prediction test ran
    assert (ar.root / "trials" / f"s{s['season']:04d}.csv.gz").exists()
    lab = A.summary(ar, meta)
    assert lab["status"] == "open" and lab["leaders"] and lab["families"] and lab["scoreboard"]["rows"]
    for key in ("name", "desc", "fitness", "ret"):
        assert key in lab["leaders"][0]
    assert lab["luck"]["p95"] is not None and isinstance(lab["season"], int)
    json.dumps(lab)


def test_arena_is_deterministic(tmp_path):
    data, meta, days = synth_market(n_days=30)
    a = run_market(tmp_path, data, meta, days, name="a")
    b = run_market(tmp_path, data, meta, days, name="b")
    for f in ("population.jsonl", "books.csv", "open.csv", "days.csv", "seasons.jsonl", "gladiators.json", "hall.json"):
        assert (a.root / f).read_text(encoding="utf-8") == (b.root / f).read_text(encoding="utf-8"), f


def test_arena_rebuilt_from_the_data_each_day_equals_one_replay(tmp_path):
    """Q04: production sees, each day, a world built from the data up to that day. Rebuilding it from daily[day <= D]
    every day (saving and reloading in between) must give exactly the arena one replay of the history gives."""
    data, meta, days = synth_market(n_days=28, scan_days=3)
    whole = run_market(tmp_path, data, meta, days, name="whole")
    for D in days[2:]:
        part = {h: d[d["day"] <= D] for h, d in data.items()}
        run_market(tmp_path, part, meta, days, name="inc", upto=D)
    inc = A.Arena(Store(tmp_path / "inc", tmp_path / "inc_c"), small_cfg())
    assert inc.load()
    for f in ("population.jsonl", "books.csv", "open.csv", "days.csv", "seasons.jsonl", "last_season.json",
              "gladiators.json", "archive.json", "hall.json"):
        assert (whole.root / f).read_text(encoding="utf-8") == (inc.root / f).read_text(encoding="utf-8"), f
    for f in sorted((whole.root / "trials").glob("*.gz")):
        assert gzip.decompress(f.read_bytes()) == gzip.decompress((inc.root / "trials" / f.name).read_bytes())


def test_version_1_arena_is_kept_and_a_new_one_opens(tmp_path):
    data, meta, days = synth_market(n_days=20)
    store = Store(tmp_path / "d", tmp_path / "c")
    (tmp_path / "d" / "arena" / "warmup").mkdir(parents=True)
    store.write_json("arena/meta.json", {"version": 1, "last_day": "2026-11-26"})
    (tmp_path / "d" / "arena" / "days.csv").write_text("day\n", encoding="utf-8")
    ar = A.run(store, small_cfg(), data[114], meta, today="2026-11-21", other_daily={h: data[h] for h in (117, 111)})
    assert (tmp_path / "d" / "arena" / "v1" / "meta.json").exists() and (tmp_path / "d" / "arena" / "v1" / "warmup").exists()
    assert ar is not None and ar.meta["version"] == 2


def test_the_arena_waits_for_api_prices(tmp_path):
    data, meta, days = synth_market(houses=(114,), n_days=20, scan_days=18)
    store = Store(tmp_path / "d", tmp_path / "c")
    assert A.run(store, small_cfg(), data[114], meta, today="2026-11-21") is None
    assert A.summary(None, meta)["status"] == "waiting"


def test_storage_stays_small(tmp_path):
    data, meta, days = synth_market(n_days=36)
    ar = run_market(tmp_path, data, meta, days)
    appended = sum(f.stat().st_size for d in ("equity", "trades", "trials", "retired") for f in (ar.root / d).glob("*"))
    appended += (ar.root / "seasons.jsonl").stat().st_size + (ar.root / "days.csv").stat().st_size
    per_day = appended / len(days)
    assert per_day < 40_000, per_day                      # small config; see docs/LAB.md for the full-size numbers


def test_a_waiting_arena_says_when_it_opens():
    from datetime import datetime, timezone

    import pandas as pd

    from wowgold.lab.arena import summary
    from wowgold.pipeline import _api_days

    daily = pd.DataFrame({"day": ["2026-11-26", "2026-11-26", "2026-11-27", "2026-11-27", "2026-11-28"],
                          "item": [1, 2, 1, 2, 1], "sold_lo": [-1, None, 3, 0, 5]})
    assert _api_days(daily, "2026-11-28") == 1                  # the 28th isn't complete; the 26th was scans
    lab = summary(None, {}, datetime(2026, 11, 28, 12, tzinfo=timezone.utc), api_days=1)
    assert lab["status"] == "waiting" and "1 so far, so about Dec 4" in lab["why"]
    assert _api_days(pd.DataFrame(columns=["day", "item", "sold_lo"]), "2026-11-28") == 0


# ---------------------------------------------------------------------------- the future never reaches the past
def _future_market(cut=19, n_days=30, fut_seed=0):
    """synth_market plus what only later days can tell: 40 items seen at 5c or more on two days before day `cut` (so
    not tradable yet) and admitted after it (some are reagents of recipes, some pair partners of older items by kind
    and level), a dozen home items that reach the goblin house only later, and every price after `cut` redrawn."""
    data, meta, days = synth_market(houses=(114, 117, 111), n_items=80, n_days=n_days, seed=5)
    rng = np.random.default_rng([5, 99])
    frng = np.random.default_rng([5, 1000 + fut_seed])
    late = list(range(5000, 5040))
    for k, i in enumerate(late):
        meta[i] = {"id": i, "name": f"Late {i}", "class_id": 7, "subclass_id": SUB[list(SUB)[k % 4]],
                   "level": 10 + (k // 4) % 30, "sell": 0}

    def row(d, i, p):
        return {"day": d, "item": int(i), "obs": 24, "min_low": round(p * 0.95), "mkt_avg": round(p, 2), "mkt_last": p,
                "p50_avg": p, "qty_avg": 200.0, "qty_max": 200.0, "n_avg": 5.0, "sold_lo": 20.0, "sold_hi": 20.0,
                "new_qty": 5.0}
    out = {}
    for h, df in data.items():
        extra = []
        for i in late:
            base = float(rng.uniform(200, 5000))
            extra += [row(days[cut - 6], i, base), row(days[cut - 5], i, base * 1.6)]
            extra += [row(days[t], i, base * float(frng.uniform(0.5, 2))) for t in range(cut + 2, n_days)]
        df = pd.concat([df, pd.DataFrame(extra)], ignore_index=True)
        if h == 117:
            keep = (~df["item"].isin(range(2000, 2012)) | df["day"].isin([days[cut - 6], days[cut - 5]])
                    | (df["day"] > days[cut + 1]))
            df = df[keep]
        fut = df["day"] > days[cut]
        df.loc[fut, "mkt_avg"] = df.loc[fut, "mkt_avg"] * frng.uniform(0.3, 3.0, int(fut.sum()))
        out[h] = df.reset_index(drop=True)
    recipes = [{"id": 1, "crafted_item": 2000, "crafted_qty": 1, "reagents": [[5000, 2]]},
               {"id": 2, "crafted_item": 2001, "crafted_qty": 1, "reagents": [[5001, 1], [2002, 1]]},
               {"id": 3, "crafted_item": 5002, "crafted_qty": 1, "reagents": [[2003, 3]]}]
    return out, meta, days, recipes


def _world_from(root, data, meta, recipes, upto=None, changes=()):
    root.mkdir(parents=True, exist_ok=True)
    (root / "static").mkdir(exist_ok=True)
    (root / "static" / "recipes.jsonl").write_text("".join(json.dumps(r) + "\n" for r in recipes), encoding="utf-8")
    (root / "static" / "vendor_changes.jsonl").write_text("".join(json.dumps(r) + "\n" for r in changes), encoding="utf-8")
    part = {h: (d if upto is None else d[d["day"] <= upto]) for h, d in data.items()}
    today = None if upto is None else (date.fromisoformat(upto) + timedelta(days=1)).isoformat()
    return A.build_world(Store(root, root / "_c"), small_cfg(), part[114], meta, today=today,
                         other_daily={h: v for h, v in part.items() if h != 114})


def _every_family(n=4):
    out = []
    for fam in G.STRATEGY_FAMILIES:
        for s in range(n):
            g = G.random_genome(np.random.default_rng([s, 7]), fam)
            g["regime"] = ("any", "up", "down", "calm")[s % 4]
            out.append((len(out), g))
    return out


def _ghost_scores(runs, cells, gid, twins):
    us: dict[int, list] = {}
    for c in cells:
        r0, tw = runs[(c.cid, gid, 0)], [runs[(c.cid, gid, j)] for j in range(1, twins + 1)]
        xs = np.vstack([x.x for x in tw])
        beat = (xs < r0.x[None, :]).mean(axis=0) + 0.5 * (xs == r0.x[None, :]).mean(axis=0)
        for i, u in enumerate(2 * beat - 1):
            us.setdefault(i, []).append(float(u))
    return [float(np.mean(us[i])) for i in sorted(us)]


def test_the_future_never_changes_past_decisions_or_scores(tmp_path):
    """Look-ahead, end to end. Trials, the forward test and the Gladiators replay past days on a world built from
    every day collected since. Cells that end on day D must give exactly the books, trial evidence and Gladiator
    scores they give on a world built from the days up to D, whatever came later: other prices, new items, items
    admitted only later (reagents, pair partners, late goblin-house listings) and a vendor price change seen later."""
    cut = 19
    data, meta, days, recipes = _future_market(cut)
    later, _, _, _ = _future_market(cut, fut_seed=1)
    D = days[cut]
    now, fut = json.loads(json.dumps(meta)), json.loads(json.dumps(meta))
    now, fut = {int(k): v for k, v in now.items()}, {int(k): v for k, v in fut.items()}
    for m, sell in ((now, 40), (fut, 25)):
        m[2006].update(sell=sell, sell_source="client-db")
    change = [{"item": 2006, "field": "sell", "old": 40, "new": 25, "seen": days[cut + 3] + "T02:00:00+00:00",
               "source": "client-db"}]
    w_now = _world_from(tmp_path / "now", data, now, recipes, upto=D)
    w_fut = _world_from(tmp_path / "fut", later, fut, recipes, changes=change)
    assert len(w_fut.home.panel.items) > len(w_now.home.panel.items)        # the later world knows more items
    ents = _every_family()
    out = {}
    for name, w in (("now", w_now), ("fut", w_fut)):
        cells = [Cell(i, h, "api", 8, w.houses[h].panel.day_index(D)) for i, h in enumerate(sorted(w.houses))]
        runs = run_cells(w, ents, cells, seed=3, bankroll=1_000_000, deposit=A.DEPOSIT, twins=3, workers=1)
        ghosts = run_cells(w, ents[::5], cells, seed=4, bankroll=1_000_000, deposit=A.DEPOSIT, twins=5, workers=1)
        out[name] = (runs, evidence(cells, paired(runs, cells, 3)),
                     {g: S.betting_e(_ghost_scores(ghosts, cells, g, 5)) for g, _ in ents[::5]})
        for h in sorted(w.houses):
            hx = w.houses[h]
            t = hx.panel.day_index(D)
            by_item = lambda v, hx=hx, h=h: {int(i): float(x) for i, x in zip(hx.panel.items, np.nan_to_num(v, nan=-1.0))
                                             if int(i) in w_now.houses[h].rowmap}
            src = hx.src_bar(t)
            out[name] += ({"idx": hx.index_returns()[: t + 1].tolist(), "craft": by_item(hx.craft_cost(t)),
                           "src": None if src is None else by_item(src[0])},)
    (ra, ea, ga, *ha), (rb, eb, gb, *hb) = out["now"], out["fut"]
    changed = [k for k in ra if not (np.array_equal(ra[k].eq, rb[k].eq) and np.array_equal(ra[k].x, rb[k].x)
                                     and ra[k].stats == rb[k].stats)]
    assert not changed, f"{len(changed)} of {len(ra)} books changed by later days, e.g. {changed[:3]}"
    assert ea == eb and ga == gb
    assert ha == hb                       # the market's move, recipe costs and the goblin house's prices on day D
    # pairs that exist on D are the same in both worlds (the later items join later)
    for h in w_now.houses:
        A_, B_ = w_now.houses[h], w_fut.houses[h]
        t = A_.panel.day_index(D)
        pa = {(int(A_.panel.items[a]), int(A_.panel.items[b])) for a, b, on in zip(A_.pair_a, A_.pair_b, A_.pairs_live(t)) if on}
        pb = {(int(B_.panel.items[a]), int(B_.panel.items[b])) for a, b, on in zip(B_.pair_a, B_.pair_b, B_.pairs_live(t)) if on}
        assert pa == pb and pa


def test_random_draws_do_not_depend_on_where_the_panel_starts():
    """The panel's first day moves once the history passes history_days + 35 days, and a Gladiator's ghost is
    replayed every season: its twins (and its own random picks) must draw the same items on the same days."""
    data, meta, days = synth_market(houses=(114,), n_days=64, seed=9)
    full = by_source(build_panel(data[114], meta), "api")
    later = by_source(build_panel(data[114][data[114]["day"] >= days[3]], meta), "api")
    ents = [(i, dict(G.random_genome(np.random.default_rng([i, 3]), f), pick="random"))
            for i, f in enumerate(["dip", "trend", "weekday", "drop", "scarce", "breakout"] * 3)]
    res = []
    for p in (full, later):
        w = make_world(114, {114: make_house(114, p, 0.05, meta, [], {})})
        a, b = p.day_index(days[52]), p.day_index(days[63])
        res.append(run_cells(w, ents, [Cell(0, 114, "api", a, b, "ghost", days[52], days[63])], seed=5,
                             bankroll=1_000_000, deposit=A.DEPOSIT, twins=3, workers=1))
    assert res[0].keys() == res[1].keys() and any(r.stats.get("trades") for r in res[0].values())
    for k in res[0]:
        np.testing.assert_array_equal(res[0][k].eq, res[1][k].eq, err_msg=str(k))


def test_gladiator_scores_are_written_once(tmp_path):
    """The e-value is a bettor's wealth along one path: a day's score, once recorded, is never recomputed (later
    revisions of item data, vendor prices, the calendar or logged forecasts would otherwise redraw the path at every
    weekly look). Only the days after the recorded ones are added."""
    data, meta, days = synth_market(n_days=30)
    ar = run_market(tmp_path, data, meta, days)
    store = Store(tmp_path / "d", tmp_path / "d_c")
    world = A.build_world(store, ar.cfg, data[114], meta, other_daily={h: data[h] for h in (117, 111)})
    t = world.home.panel.day_index(days[-1])
    since = days[-12]
    g = G.random_genome(np.random.default_rng(1), "dip")
    ar._glad = {"cands": {"9999": {"id": 9999, "g": g, "since": since, "season": 1, "theta": 0.1, "status": "testing",
                                   "e": 1.0, "u": [0.9, 0.9, 0.9, 0.9]}}}
    out = ar._gladiators(world, t, 9, [], {})["cands"]["9999"]
    assert out["u"][:4] == [0.9, 0.9, 0.9, 0.9] and out["days"] == len(out["u"]) == 11
    assert out["e"] == round(S.betting_e(out["u"])[-1], 4)


def test_deposits_follow_the_game_rule():
    """A listing up for a day that doesn't sell loses 60% of the vendor price (5% / 20% / 60% for 2 / 8 / 24 h,
    plan.DEPOSIT_RATE), five times that on Blackwater."""
    from wowgold.plan import DEPOSIT_RATE

    assert A.DEPOSIT == DEPOSIT_RATE[24]
    data, meta, days = synth_market(houses=(114, 117), n_days=12)
    for h, mult in ((114, 1.0), (117, 5.0)):
        p = by_source(build_panel(data[h], meta), "api")
        p.floor[:] = 10.0
        m = make_house(h, p, 0.05).market(5, A.DEPOSIT)
        np.testing.assert_allclose(m.dep, 10.0 * DEPOSIT_RATE[24] * mult)


def test_the_arena_charges_the_deposit_the_settings_say():
    """game.fees.deposit_fraction_24h is the owner's setting (0.60, the game rule, since Nov 28): the world the Arena
    trades in carries it, replays and truncated copies keep it, and a missing or broken value falls back to the
    game rule."""
    from wowgold.config import Settings
    from wowgold.lab.world import make_world

    assert A.deposit_rate(Settings({"game": {"fees": {"deposit_fraction_24h": 0.6}}})) == 0.6
    assert A.deposit_rate(Settings({"game": {"fees": {"deposit_fraction_24h": 0.3}}})) == 0.3
    assert A.deposit_rate(Settings({"game": {"fees": {"deposit_fraction_24h": "x"}}})) == A.DEPOSIT
    assert A.deposit_rate(Settings({"game": {"fees": {"deposit_fraction_24h": 7}}})) == A.DEPOSIT
    assert A.deposit_rate(None) == A.DEPOSIT == 0.6
    data, meta, days = synth_market(houses=(114, 117), n_days=12)
    houses = {h: make_house(h, by_source(build_panel(data[h], meta), "api"), 0.05) for h in (114, 117)}
    w = make_world(114, houses, deposit=0.3)
    assert w.deposit == 0.3 and w.truncated(w.home.panel.days[5]).deposit == 0.3
    assert make_world(114, houses).deposit == 0.6


def test_a_passed_gladiator_reports_the_bar_it_cleared(tmp_path, monkeypatch):
    """e-BH over a season's list of five at alpha 0.1: a lone pass needs e >= 50, not 1/alpha = 10. The scout
    report's "it needed N to 1" (research.find_lab_promotions) must say the bar that was cleared."""
    import math

    from wowgold.lab.trials import Run
    from wowgold.research import find_lab_promotions

    data, meta, days = synth_market(n_days=30)
    ar = run_market(tmp_path, data, meta, days)
    world = A.build_world(Store(tmp_path / "d", tmp_path / "d_c"), ar.cfg, data[114], meta,
                          other_daily={h: data[h] for h in (117, 111)})
    t = world.home.panel.day_index(days[-1])

    def ghosts(world, ents, cells, seed, bankroll, deposit, reset_weekday=1, twins=0, **kw):
        out = {}
        for c in cells:
            for gid, _ in ents:
                x = np.full(c.days, 0.01 if gid == 9000 else -0.01)          # 9000 beats every twin every day
                out[(c.cid, gid, 0)] = Run(np.ones(c.days + 1), np.zeros(c.days + 1), {"trades": 20}, x)
                for j in range(1, twins + 1):
                    out[(c.cid, gid, j)] = Run(np.ones(c.days + 1), np.zeros(c.days + 1), {"trades": 20}, np.zeros(c.days))
        return out
    monkeypatch.setattr(A, "run_cells", ghosts)
    ar.cfg["promote"] = dict(ar.cfg["promote"], per_season=5, min_days=21, min_trades=10, alpha=0.1)
    g = G.random_genome(np.random.default_rng(1), "dip")
    ar._glad = {"cands": {str(9000 + j): {"id": 9000 + j, "g": g, "since": days[-23], "season": 1, "theta": 0.1,
                                          "status": "testing", "e": 1.0} for j in range(5)}}
    out = ar._gladiators(world, t, 9, [], {})["cands"]
    assert out["9000"]["status"] == "passed" and out["9000"]["bar"] == 50.0
    assert all(out[str(9000 + j)]["status"] == "testing" for j in range(1, 5))
    glads = A.gladiators(ar)
    assert glads[0]["bar"] == round(math.log(50), 3)
    finding = find_lab_promotions({"status": "open", "gladiators": glads, "promoted": [], "hired": []})[0]
    assert "(it needed 50 to 1)" in finding["summary"]


def test_the_opening_date_counts_from_the_market_day():
    """A run at 05:00 UTC still belongs to the previous market day (they start at 10:00 UTC): with no API day
    complete yet, the arena opens when the seventh one closes, the same date a run later that day shows."""
    from datetime import datetime, timezone

    early = A.summary(None, {}, datetime(2026, 11, 28, 5, tzinfo=timezone.utc), api_days=0, today="2026-11-27")
    later = A.summary(None, {}, datetime(2026, 11, 28, 12, tzinfo=timezone.utc), api_days=1, today="2026-11-28")
    assert "about Dec 4" in early["why"] and "about Dec 4" in later["why"]


def test_arbitrage_buys_at_most_a_tenth_of_the_source_houses_supply_near_its_lowest_price():
    """An arbitrage order is capped like any other: 10% of the units near the lowest price on the house it buys on
    (d25), not of every listing there (which counts parked 99g stacks)."""
    data, meta, days = synth_market(houses=(114, 117), n_days=12)
    for h in data:
        data[h]["d25_avg"] = data[h]["qty_avg"] / 20
    hs = {h: make_house(h, by_source(build_panel(d, meta), "api"), 0.05, meta, [], {}) for h, d in data.items()}
    w = make_world(114, hs)
    home, src = w.home, w.houses[117]
    t = 6
    typ, sup = home.src_bar(t)
    rows = [k for k, i in enumerate(home.panel.items) if not np.isnan(typ[k])]
    assert rows
    for k in rows:
        r = src.rowmap[int(home.panel.items[k])]
        assert sup[k] == src.panel.depth[r, t] and sup[k] < src.panel.qty[r, t]


def test_twins_share_the_merchant_floor_and_the_swing_of_the_parents_pick():
    """A twin is drawn from look-alikes that also sit near a merchant floor and swing as much: a floor under the price
    or a wide swing is what any comparable item shares, not a choice. (Review, Nov 28: on markets with no edge,
    Pawnbrokers and median-exit Vultures beat twins that had neither.)"""
    from wowgold.lab.decide import MATCH_K, _match_space

    n, m, t = 60, 20, 19
    days = [(date(2026, 11, 1) + timedelta(days=k)).isoformat() for k in range(m)]
    rng = np.random.default_rng(0)
    swing = np.arange(n) >= 50                       # rows 50-59: wide swings and a vendor floor under the price
    steps = np.cumsum(rng.normal(0, 1, (n, m)) * np.where(swing, 0.15, 0.01)[:, None], axis=1)
    typ = 1000.0 * np.exp(steps - steps[:, t:t + 1])  # every item at 1000 on day t: same price, sales and supply
    floor = np.zeros((n, m))
    floor[swing] = 950.0
    qty = np.full((n, m), 500.0)
    groups = {g: np.ones(n, dtype=bool) for g in GROUPS}
    p = Panel(days, np.arange(7000, 7000 + n), typ * 0.97, typ, qty, qty / 10, ["api"] * m, groups, None, {}, floor)
    X = _match_space(DayFeatures(p, t, ffill(typ), {}, None), {})
    d = np.sum((X - X[50]) ** 2, axis=1)
    d[50] = np.inf
    assert set(np.argsort(d, kind="stable")[:MATCH_K].tolist()) <= set(range(51, 60))


def test_twins_copy_the_parents_target_as_a_share_of_its_price():
    """A "back at the median" target sits far above the price on an item that just fell, and next to the price on a
    look-alike that didn't: a twin recomputing its own median would list at once and every day (deposits) and sell
    sooner (cuts), handing its parent a fake edge. A twin gets the parent's target relative to its own price."""
    from wowgold.lab.decide import decide, twin_decide

    w = _null_world(4, 0.0)
    hx = w.home
    p = hx.panel
    g = dict(G.random_genome(np.random.default_rng(2), "drop"), target="median", w=1, d=0.05, n=7, maxnew=5, maxpos=10,
             every=1, regime="any", pick="strong", group="all", pmin=0, pmax=0, minq=0)
    ratios = []
    for t in range(10, 39):
        f = DayFeatures(p, t, hx.ff, {}, hx)
        cache: dict = {}
        placed = decide(g, p.days[0], Book(cash=1_000_000), 1_000_000, p.items, p.groups, f, cache, p.days[t],
                        lambda: np.random.default_rng(1))
        for po in (o for o in placed if o.get("med")):
            tw = twin_decide(g, Book(cash=1_000_000), 1_000_000, [po], p.items, p.groups, f, cache, p.days[t],
                             np.random.default_rng(3))
            ratios += [(po["med"] / po["limit"], o["med"] / o["limit"]) for o in tw]
    assert ratios and max(r for r, _ in ratios) > 1.1               # some parents' items fell far under their median
    for parent, twin in ratios:
        assert twin == pytest.approx(parent, rel=1e-3)


def test_false_hires_are_budgeted_over_the_year_and_a_strategy_is_tested_once(tmp_path, monkeypatch):
    """Each season's list is tested at a level spent from a yearly budget (year_alpha 0.1: a season's share of it,
    doubled after a pass in the last year, as LOND does), so with no edge anywhere the chance of any false Gladiator
    in a year stays under 10% however many seasons run: a lone pass of five needs e >= 5 / (0.1 x 7/365), about
    2,600, where one list alone needed 50. A strategy once listed is never listed again."""
    from wowgold.lab.trials import Run

    data, meta, days = synth_market(n_days=30)
    ar = run_market(tmp_path, data, meta, days)
    world = A.build_world(Store(tmp_path / "d", tmp_path / "d_c"), ar.cfg, data[114], meta,
                          other_daily={h: data[h] for h in (117, 111)})

    def ghosts(world, ents, cells, seed, bankroll, deposit, reset_weekday=1, twins=0, **kw):
        out = {}
        for c in cells:
            for gid, _ in ents:
                x = np.zeros(c.days)
                x[:12] = 0.01 if gid == 9000 else 0.0      # 9000 beats every twin on its first 12 days: e = 1.5^10
                out[(c.cid, gid, 0)] = Run(np.ones(c.days + 1), np.zeros(c.days + 1), {"trades": 20}, x)
                for j in range(1, twins + 1):
                    out[(c.cid, gid, j)] = Run(np.ones(c.days + 1), np.zeros(c.days + 1), {"trades": 20}, np.zeros(c.days))
        return out
    monkeypatch.setattr(A, "run_cells", ghosts)
    ar.cfg["promote"] = dict(ar.cfg["promote"], per_season=5, min_days=21, min_trades=10, alpha=0.1, year_alpha=0.1)
    g = G.random_genome(np.random.default_rng(1), "dip")
    ar._glad = {"tested": [8000]}                                   # listed in an earlier year
    elites = [{"id": 8000, "g": g, "theta": 2.0}] + [{"id": 9000 + j, "g": g, "theta": 1.0 - j / 10} for j in range(5)]
    out = ar._gladiators(world, world.home.panel.day_index(days[-23]), 1, elites, {})
    assert "8000" not in out["cands"] and len(out["cands"]) == 5 and 8000 in out["tested"]
    base = 0.1 * 7 / 365
    assert out["cands"]["9000"]["level"] == pytest.approx(base, rel=1e-6)
    out = ar._gladiators(world, world.home.panel.day_index(days[-1]), 2, [], {})
    v = out["cands"]["9000"]
    assert 50 < v["e"] < 5 / base and v["status"] == "testing"     # enough for one list's 50, not for the year's bar
    # a pass in the last year earns the next list twice the level (LOND)
    ar._glad["cands"]["7000"] = {"id": 7000, "g": g, "since": days[0], "season": 0, "status": "passed",
                                 "passed": days[-3], "e": 3000.0, "level": base}
    out = ar._gladiators(world, world.home.panel.day_index(days[-1]), 3, [{"id": 9100, "g": g, "theta": 1.0}], {})
    assert out["cands"]["9100"]["level"] == pytest.approx(2 * base, rel=1e-6)
    assert A.summary(ar, meta)["status"] == "open"                 # the dashboard reads the new state as before


def test_twins_are_drawn_from_look_alikes_that_can_take_the_parents_money():
    """A twin's buy is capped twice: by the money its parent's order could fill and by a tenth of its own item's
    supply. Drawn from thinner look-alikes it holds less than its parent and pays fewer fees, so twins are drawn
    only from look-alikes whose supply near the lowest price covers the parent's money (every look-alike when fewer
    than MATCH_K do). Review, Nov 28: challengers held 1.44 times their twins' exposure on a null market."""
    from wowgold.lab.decide import twin_decide

    n, m, t = 60, 12, 11
    days = [(date(2026, 11, 1) + timedelta(days=k)).isoformat() for k in range(m)]
    rng = np.random.default_rng(1)
    price = np.concatenate([[1000.0], np.full(10, 1000.0), np.full(20, 1150.0), np.exp(rng.uniform(5, 9, 29))])
    depth = np.concatenate([[1000.0], np.full(10, 950.0), np.full(20, 1000.0), np.exp(rng.uniform(2, 8, 29))])
    typ = np.repeat(price[:, None], m, axis=1)
    dep = np.repeat(depth[:, None], m, axis=1)
    groups = {g: np.ones(n, dtype=bool) for g in GROUPS}
    p = Panel(days, np.arange(8000, 8000 + n), typ * 0.97, typ, dep, dep / 10, ["api"] * m, groups, None, {},
              np.zeros((n, m)), dep)
    f = DayFeatures(p, t, ffill(typ), {}, None)
    g = dict(G.random_genome(np.random.default_rng(0), "dip"), size=0.2, maxpos=10, prem=0.03, group="all",
             target="fixed", pmin=0, pmax=0, minq=0)
    po = {"item": 8000, "limit": 1030.0, "budget": 2_000_000.0}      # it can fill 100 units: 103,000 copper
    picks = set()
    for s in range(20):
        tw = twin_decide(g, Book(cash=10_000_000), 10_000_000, [po], p.items, p.groups, f, {}, days[t],
                         np.random.default_rng(s))
        picks |= {int(o["item"]) - 8000 for o in tw}
    assert picks and picks <= set(range(11, 31))      # the deep ones; rows 1-10 (95 units at most) are nearer but thin
