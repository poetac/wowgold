"""The Gurubashi Arena (src/wowgold/lab): fills, exits, the merchant floor, seasons, determinism, no look-ahead."""

from __future__ import annotations

import json
import math
from datetime import date, timedelta

import numpy as np
import pytest

from wowgold.lab import arena as A
from wowgold.lab import evolve as E
from wowgold.lab import genome as G
from wowgold.lab.engine import CUT, UNDERCUT, Book, Market
from wowgold.lab.panel import GROUPS, Panel, merchant_floor
from wowgold.lab.signals import DayFeatures, family_score, ffill
from wowgold.store import Store


# ---------------------------------------------------------------------------- a synthetic market
def synth_panel(n_items: int = 80, n_days: int = 40, seed: int = 7) -> Panel:
    rng = np.random.default_rng(seed)
    days = [(date(2026, 11, 1) + timedelta(days=k)).isoformat() for k in range(n_days)]
    base = rng.uniform(50, 20_000, n_items)
    steps = rng.normal(0, 0.06, (n_items, n_days))
    steps[: n_items // 4] += 0.01                         # a rising quarter
    walk = np.cumsum(steps, axis=1)
    # a mean-reverting quarter
    mr = slice(n_items // 4, n_items // 2)
    walk[mr] = rng.normal(0, 0.12, (n_items // 4, n_days))
    typ = np.round(base[:, None] * np.exp(walk))
    qty = np.round(rng.uniform(30, 800, (n_items, 1)) * np.exp(rng.normal(0, 0.3, (n_items, n_days))))
    sold = np.round(qty * rng.uniform(0.1, 0.4, (n_items, n_days)))
    typ[rng.random((n_items, n_days)) < 0.05] = np.nan    # days an item wasn't seen
    low = np.round(typ * 0.95)
    items = np.arange(1000, 1000 + n_items)
    groups = {g: np.zeros(n_items, dtype=bool) for g in GROUPS}
    groups["all"][:] = True
    for k, g in enumerate(["herbs", "leather", "cloth", "metal"]):
        groups[g][k::4] = True
    groups["raid"][::5] = True
    floor = np.zeros((n_items, n_days))
    floor[::7] = (base[::7] * 0.6)[:, None]               # some items have a merchant floor
    return Panel(days, items, low, typ, qty, sold, ["api"] * n_days, groups, None,
                 {int(i): f"Item {i}" for i in items}, floor)


def small_cfg(**over) -> dict:
    cfg = A.load_config(None)
    cfg.update({"population": 120, "murlocs": 24, "min_per_family": 4, "start_min_items": 20})
    cfg.update(over)
    return cfg


def run_arena(tmp_path, panel: Panel, cfg: dict | None = None, name: str = "d") -> A.Arena:
    store = Store(tmp_path / name, tmp_path / (name + "_c"))
    ar = A.Arena(store, cfg or small_cfg())
    ar.load()
    A.advance(ar, panel, {}, live_from=panel.days[-1])
    return ar


def bar(day="2026-11-02", typ=100.0, qty=100.0, sold=40.0, floor=0.0, dep=0.0, scan=False) -> Market:
    return Market(day, np.array([typ]), np.array([qty]), np.array([sold]), np.array([typ]), np.array([dep]),
                  {7: 0}, scan=scan, floor=np.array([floor]))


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
    assert trades[0]["net"] == pytest.approx(10 * 100 * 1.2 / (1 - CUT) * (1 - CUT) - 1_000, rel=1e-3)
    # stop: sells at 97% of the price, after the cut
    b.place(7, limit=200, budget=1_000, day="2026-11-03", g=GENE)
    b.settle(bar("2026-11-04", typ=100), trades, {})
    b.settle(bar("2026-11-05", typ=70), trades, {})
    assert trades[-1]["reason"] == "stop"
    assert trades[-1]["out"] == pytest.approx(70 * UNDERCUT * (1 - CUT), rel=1e-3)
    # time: the hold runs out
    b.place(7, limit=200, budget=1_000, day="2026-11-05", g=dict(GENE, sl=0, hold=2))
    b.settle(bar("2026-11-06", typ=100), trades, {})
    b.settle(bar("2026-11-07", typ=100), trades, {})
    assert b.positions
    b.settle(bar("2026-11-08", typ=100), trades, {})
    assert trades[-1]["reason"] == "time"


def test_merchant_floor_caps_losses_and_flips_buys_under_it():
    trades = []
    b = Book(cash=10_000)
    b.place(7, limit=200, budget=1_000, day="2026-11-01", g=GENE)
    b.settle(bar("2026-11-02", typ=100, floor=90), trades, {})
    m = bar("2026-11-03", typ=20, floor=90)                   # the AH crashes under the vendor price
    assert b.mark(m) == pytest.approx(b.cash + 10 * 90)       # marked at the floor, not at the crash
    b.settle(m, trades, {})
    assert trades[-1]["reason"] == "merchant" and trades[-1]["out"] == pytest.approx(90)
    # bought under the floor: sold to the merchant the next day for a profit
    b.place(7, limit=200, budget=1_000, day="2026-11-03", g=GENE)
    b.settle(bar("2026-11-04", typ=50, floor=90), trades, {})
    b.settle(bar("2026-11-05", typ=50, floor=90), trades, {})
    assert trades[-1]["reason"] == "merchant" and trades[-1]["net"] > 0


def test_deposits_only_when_listed():
    b = Book(cash=10_000)
    b.place(7, limit=200, budget=1_000, day="2026-11-01", g=dict(GENE, tp=1.0, sl=0, hold=30))
    b.settle(bar("2026-11-02", typ=100, dep=3), [], {})
    b.settle(bar("2026-11-03", typ=100, dep=3), [], {})       # far from the +100% target: in the bags, free
    assert b.stats["dep"] == 0
    target = b.positions[0]["target"]
    b.settle(bar("2026-11-04", typ=target * 0.95, dep=3), [], {})   # near the target: listed, didn't sell
    assert b.stats["dep"] == pytest.approx(10 * 3)


# ---------------------------------------------------------------------------- genomes and fitness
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
    a, b = G.random_genome(rng, "dip"), G.random_genome(rng, "dip")
    c = G.crossover(a, b, rng)
    assert all(c[k] in (a[k], b[k]) for k in a)


def test_fitness_rewards_steady_gains_and_idlers_score_zero():
    steady = [100 * 1.01 ** k for k in range(20)]
    lucky = [100] * 18 + [130, 131]
    assert E.fitness(steady) > E.fitness(lucky) > 0
    assert E.fitness([100] * 20) == 0
    assert E.max_drawdown([100, 120, 90, 130]) == pytest.approx(0.25)


def test_signals_never_read_later_days():
    panel = synth_panel()
    ff = ffill(panel.typ)
    cut = panel.truncated(25)
    for fam in G.STRATEGY_FAMILIES:
        g = G.random_genome(np.random.default_rng(3), fam)
        full = family_score(g, DayFeatures(panel, 25, ff), panel.groups["all"])
        part = family_score(g, DayFeatures(cut, 25, ffill(cut.typ)), cut.groups["all"])
        np.testing.assert_array_equal(np.isnan(full), np.isnan(part))
        np.testing.assert_allclose(np.nan_to_num(full), np.nan_to_num(part))


def test_untrusted_merchant_floor_is_dropped_when_the_market_disagrees():
    typ = np.array([[50.0, 50, 50, 50, 50, 50], [120, 118, 60, 121, 119, 122]])
    meta = {1: {"sell": 100, "source": "wow-classic-items"}, 2: {"sell": 100, "source": "wow-classic-items"},
            3: {"sell": 100}}
    fl = merchant_floor(np.array([1, 2]), meta, typ)
    assert fl[0, 2:].sum() == 0                     # always under the "vendor price": the price is stale
    assert fl[1, 2] == 100 and fl[1, 5] == 100      # one dip under it: still trusted (a real flip)
    assert merchant_floor(np.array([3]), meta, typ[:1])[0].tolist() == [100] * 6   # API price: trusted


# ---------------------------------------------------------------------------- the arena
def test_arena_runs_seasons_and_keeps_its_yardsticks(tmp_path):
    panel = synth_panel()
    ar = run_arena(tmp_path, panel)
    assert ar.meta["last_day"] == panel.days[-1]
    assert ar.meta["season"] >= 3
    assert len(ar.ids("strategy")) == 120
    assert len(ar.ids("murloc")) == 24 and len(ar.ids("hoard")) == len(G.INDEX_GROUPS) and len(ar.ids("council")) == 3
    seasons = ar.store.read_jsonl("arena/seasons.jsonl")
    assert len(seasons) == ar.meta["season"] and 12 <= seasons[-1]["luck"]["n"] <= 24   # murlocs that traded
    assert any(s.get("skill") for s in seasons[1:])
    retired = ar.store.read_jsonl("arena/retired.jsonl")
    assert retired and all(r["g"]["family"] in G.STRATEGY_FAMILIES for r in retired)
    trades = (ar.root / "trades").glob("*.csv")
    assert sum(1 for f in trades for _ in f.open()) > 50
    s = A.summary(ar, {int(i): {"name": f"Item {i}"} for i in panel.items})
    assert s["status"] == "open" and s["leaders"] and s["families"] and len(s["curves"]["day"]) == ar.meta["days"]
    json.dumps(s)  # the dashboard can read it


def test_arena_is_deterministic(tmp_path):
    panel = synth_panel()
    a = run_arena(tmp_path, panel, name="a")
    b = run_arena(tmp_path, panel, name="b")
    for f in ("population.jsonl", "books.csv", "open.jsonl", "days.csv"):
        assert (a.root / f).read_text() == (b.root / f).read_text(), f


def test_arena_never_peeks_at_later_days(tmp_path):
    """Stepping day by day as the data arrives gives exactly the same arena as stepping the whole history at once."""
    panel = synth_panel(n_days=30)
    whole = run_arena(tmp_path, panel, name="whole")
    store = Store(tmp_path / "inc", tmp_path / "inc_c")
    ar = A.Arena(store, small_cfg())
    for t in range(12, panel.n_days):
        ar = A.Arena(store, small_cfg())
        ar.load()
        A.advance(ar, panel.truncated(t), {}, live_from=panel.days[-1])
    for f in ("population.jsonl", "books.csv", "open.jsonl", "days.csv", "seasons.jsonl"):
        assert (whole.root / f).read_text() == (ar.root / f).read_text(), f


def test_saved_arena_loads_back(tmp_path):
    panel = synth_panel(n_days=24)
    ar = run_arena(tmp_path, panel)
    again = A.Arena(ar.store, ar.cfg)
    assert again.load()
    assert set(again.pop) == set(ar.pop)
    for bid in ar.pop:
        assert again.books[bid].cash == pytest.approx(ar.books[bid].cash, abs=0.01)
        assert len(again.books[bid].positions) == len(ar.books[bid].positions)
        assert again.eq[bid][-1][1] == pytest.approx(ar.eq[bid][-1][1], abs=1)
    assert math.isclose(sum(E.fitness(again._series(b)) for b in again.pop),
                        sum(E.fitness(ar._series(b)) for b in ar.pop), rel_tol=1e-3)


def test_the_scan_warmup_is_archived_when_api_days_arrive(tmp_path):
    """Scans and the API measure prices differently: an arena never mixes them. The scan arena is kept as a warm-up
    and a fresh one opens on the first API day."""
    panel = synth_panel(n_days=36)
    panel.source = ["scan"] * 25 + ["api"] * 11
    store = Store(tmp_path / "d", tmp_path / "c")
    ar = A.Arena(store, small_cfg())
    A.advance(ar, panel.truncated(24), {}, live_from=panel.days[24])
    assert ar.meta["epoch"] == "scan" and ar.meta["last_day"] == panel.days[24]
    ar = A.Arena(store, small_cfg())
    ar.load()
    A.advance(ar, panel, {}, live_from=panel.days[-1])
    assert ar.meta["epoch"] == "api" and ar.meta["start"] == panel.days[25] and ar.meta["last_day"] == panel.days[-1]
    assert (ar.root / "warmup" / "meta.json").exists() and (ar.root / "warmup" / "days.csv").exists()
    days = (ar.root / "days.csv").read_text().splitlines()
    assert days[1].startswith(panel.days[25])          # the new arena's record starts on the first API day
    again = A.Arena(store, small_cfg())
    assert again.load() and again.meta["epoch"] == "api"
    assert A.summary(again, {})["warmup"] is True
