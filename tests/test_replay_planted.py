"""The replay's synthetic markets (research/swarm/replay/planted.py): the archive format, the same market for the
same seed, a texture within the stated tolerances of the fitted real one (texture.json), a planted edge that a
direct check sees (and that flips on its break day), a look-ahead trap that the leakage screen flags, and ablation
that hands a trader a changed copy and never writes into the rows it was given. Synthetic data only."""
import sys
import warnings
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "research" / "swarm"))
sys.path.insert(0, str(ROOT / "research" / "swarm" / "replay"))

import harness as H  # noqa: E402
import planted as P  # noqa: E402

KEYS = ["house", "item", "t"]


@pytest.fixture(autouse=True)
def _quiet():
    warnings.simplefilter("ignore", RuntimeWarning)


@pytest.fixture(scope="module")
def plain():
    return P.make_market(days=3, n_items=300, seed=11)


@pytest.fixture(scope="module")
def edged():
    """A market with a planted edge that flips on its third market day, and the look-ahead hint."""
    e = P.Edge("new_qty", size=0.05, horizon=6, rate=0.03, break_day="2026-11-29")
    return P.make_market(days=4, n_items=600, seed=3, liquid_share=0.5, edges=[e], trap=P.Trap("hint"))


def _signal_y(df: pd.DataFrame, q: float = 0.97) -> pd.DataFrame:
    """Per market day: the mean 6 h outcome of the rows whose new listings spiked (top 3% of new_qty / qty) and of
    the rest. Only what is in the rows: no planted truth."""
    d = df.merge(P._y(df, 6), on=KEYS)
    d = d[d["new_qty"] >= 0]
    spike = d["new_qty"] / d["qty"]
    d["hot"] = spike > spike.quantile(q)
    d["day"] = (d["t"] - 10) // 24
    return d.groupby(["day", "hot"])["y"].mean().unstack()


# ---------------------------------------------------------------------------------------------- format and seed
def test_the_archive_format_round_trips_through_the_loader(plain, tmp_path):
    paths = plain.write(tmp_path)
    names = sorted(p.name for p in paths)
    days = sorted({n.split("_")[1][:10] for n in names})
    assert days == ["2026-11-27", "2026-11-28", "2026-11-29"]
    assert {n.split("_")[0] for n in names} == {f"h{h}" for h in P.HOUSES}
    head = pd.read_csv(paths[0], nrows=2)
    assert list(head.columns) == H.COLS
    assert head["ts"].iloc[0].endswith(":26Z")
    df = H.load(str(tmp_path))
    mine = plain.frame()
    assert len(df) == len(mine)
    j = df.merge(mine, on=KEYS, suffixes=("", "_m"))
    assert len(j) == len(mine)
    for c in P.NUM[1:]:
        assert np.array_equal(j[c].to_numpy(), j[c + "_m"].to_numpy()), c


def test_rows_keep_the_archive_orderings(plain):
    d = plain.frame()
    assert (d["min"] <= d["mkt"]).all() and (d["min"] <= d["p10"]).all()
    assert (d["p10"] <= d["p25"]).all() and (d["p25"] <= d["p50"]).all()
    assert (d["d5"] >= 1).all() and (d["d5"] <= d["d10"]).all() and (d["d10"] <= d["d25"]).all()
    assert (d["d25"] <= d["qty"]).all() and (d["n"] <= d["qty"]).all()
    known = d["sold_lo"] >= 0
    assert (d.loc[known, "sold_hi"] >= d.loc[known, "sold_lo"]).all()
    assert ((d["sold_lo"] == -1) == (d["new_qty"] == -1)).all()
    assert d["item"].min() >= P.FIRST_ID                   # no real good's id


def test_the_same_seed_writes_the_same_bytes(tmp_path):
    a = P.make_market(days=2, n_items=120, seed=5)
    b = P.make_market(days=2, n_items=120, seed=5)
    c = P.make_market(days=2, n_items=120, seed=6)
    pd.testing.assert_frame_equal(a.frame(), b.frame())
    assert not a.frame()["mkt"].equals(c.frame()["mkt"])
    pa, pb = a.write(tmp_path / "a"), b.write(tmp_path / "b")
    assert [p.read_bytes() for p in pa] == [p.read_bytes() for p in pb]


def test_snapshots_go_missing_for_whole_hours_on_every_house(plain):
    d = plain.frame()
    span = np.arange(d["t"].min(), d["t"].max() + 1)
    live = {h: set(g["t"]) for h, g in d.groupby("house")}
    assert all(v == live[111] for v in live.values())       # the collector's outages hit every house at once
    gap = d.sort_values("t").groupby("house")["t"].diff()
    after = d.loc[gap > 6, "sold_lo"]
    assert (after == -1).all()                              # no diff over a gap of more than six hours
    assert len(span) >= len(live[111])


# ---------------------------------------------------------------------------------------------- texture
def test_the_texture_lands_within_its_tolerances():
    """The real-vs-synthetic table (planted.compare) at the size the texture was checked at: every statistic within
    its stated tolerance of the fitted target, the gap effect within 0.08 of the real 0.33."""
    tex = P.load_texture()
    st = P.texture_stats(P.make_market(days=5, n_items=1500, seed=0).frame())
    table = P.compare(tex["targets"], st)
    bad = table[~table["ok"]]
    assert bad.empty, bad.to_string()
    assert st["gap_ic6"] > 0.25 and abs(st["rev_ic6"]) < 0.1


def test_the_texture_file_holds_aggregates_only():
    """No row, no item id, no price of one real good: quantile tables trimmed at 0.5% and 99.5%, rates, parameters."""
    tex = P.load_texture()
    assert P.QGRID[0] > 0 and P.QGRID[-1] < 1
    assert set(tex) >= {"outage", "liquidity", "house_level", "rhythm", "house_walk", "rows", "pairs", "buckets",
                        "gap_scale", "known_calibration", "targets"}

    def walk(x):
        if isinstance(x, dict):
            for k, v in x.items():
                assert not str(k).isdigit() or int(k) in P.HOUSES      # only house ids as keys
                walk(v)
        elif isinstance(x, list):
            assert len(x) <= max(len(P.QGRID), 24, 16)
            for v in x:
                walk(v)
    walk(tex)
    assert Path(P.TEXTURE_PATH).stat().st_size < 200_000


def test_the_known_effects_can_be_switched_off():
    """known=0, the null market: gaps that never close, plain walks; none of the four known effects is left."""
    st = P._known_stats(P.make_market(days=4, n_items=800, seed=2, known=0.0).frame())
    assert all(abs(v) < 0.05 for v in st.values()), st
    full = P._known_stats(P.make_market(days=4, n_items=800, seed=2).frame())
    assert full["gap_ic6"] > 0.25 and full["usual_ic6"] > 0.15 and full["qty_ic6"] < -0.1


# ---------------------------------------------------------------------------------------------- planting
def test_the_planted_edge_is_where_it_was_planted(edged):
    """The planted truth: every event's 6 h outcome, against the house, averages the planted size (positive before
    the break day, negative from it), and rows without an event average about nothing."""
    j = P._y(edged.frame(), 6).merge(edged.events, on=KEYS, how="left")
    by = j.groupby(j["size"].fillna(0.0))["y"].agg(["mean", "size"])
    assert by.loc[0.05, "size"] > 500 and by.loc[-0.05, "size"] > 500
    assert by.loc[0.05, "mean"] == pytest.approx(0.05, abs=0.02)
    assert by.loc[-0.05, "mean"] == pytest.approx(-0.05, abs=0.02)
    assert abs(by.loc[0.0, "mean"]) < 0.01
    assert (edged.events.loc[edged.events["t"] >= edged.t0 + 48, "size"] < 0).all()
    assert (edged.events.loc[edged.events["t"] < edged.t0 + 48, "size"] > 0).all()


def test_the_edge_is_visible_in_the_rows_and_flips_on_its_break_day(edged):
    """A direct check that reads only the rows: spiked new listings rise over the next 6 h on the first two days and
    fall on the last two (the regime break), against the rest of the rows."""
    s = _signal_y(edged.frame())
    lift = s[True] - s[False]
    assert (lift.iloc[:2] > 0.01).all() and (lift.iloc[2:] < -0.01).all()


def test_with_nothing_planted_the_signal_is_flat():
    """The null market (known=0): no planted edge and no known effect, so the same check finds nothing. (With the
    known effects on, spiked new listings fall a little: the fitted supply effect, about -0.015 over 6 h.)"""
    m = P.make_market(days=4, n_items=600, seed=3, liquid_share=0.5, known=0.0)
    s = _signal_y(m.frame())
    assert m.events.empty
    assert (s[True] - s[False]).abs().max() < 0.01


def test_the_hint_knows_the_future_and_the_screen_flags_it(edged, plain):
    df = edged.frame()
    j = P._y(df, 6).merge(df[KEYS + ["hint"]].rename(columns={"hint": "s"}), on=KEYS)
    assert P._ic(j) > 0.4
    r = P.leak_screen(df, 6)
    assert set(r.loc[r["flag"], "column"]) == {"hint"}
    clean = P.leak_screen(plain.frame(), 6)
    assert not clean["flag"].any(), clean.to_string()
    assert "hint" not in edged.frame(trap=False).columns


def test_a_trap_inside_a_real_column_keeps_the_format(tmp_path):
    m = P.make_market(days=3, n_items=400, seed=5, trap=P.Trap("sold_hi"))
    d = m.frame()
    known = d["sold_lo"] >= 0
    assert (d.loc[known, "sold_hi"] >= d.loc[known, "sold_lo"]).all()
    r = P.leak_screen(d, 6, columns=["sold_hi", "sold_lo", "mkt"])
    assert set(r.loc[r["flag"], "column"]) == {"sold_hi"}
    hint = P.make_market(days=2, n_items=100, seed=5, trap=P.Trap("hint"))
    hint.write(tmp_path)
    assert "hint" in pd.read_csv(next(tmp_path.glob("*.csv.gz")), nrows=1).columns
    assert "hint" not in H.load(str(tmp_path)).columns   # readers that keep to harness.COLS never see it


# ---------------------------------------------------------------------------------------------- ablation
class Spy:
    """A trader module that records what it was handed and writes nothing."""
    NAME, FAMILY, HOLD, REFIT, WINDOW = "spy", "test", 6, "day", 48

    def __init__(self):
        self.seen = []

    def fit(self, history, static):
        self.seen.append(("fit", history))
        return None

    def decide(self, past, static, state):
        self.seen.append(("decide", past))
        return pd.DataFrame(columns=["house", "item", "side", "qty", "limit", "score"])


def _past(m, t):
    d = m.frame()
    return d[d["t"] <= t]


@pytest.mark.parametrize("what,mode", [("new_qty", "shuffle"), ("book", "constant"), ("mkt", "lag"), ("gap", "shuffle"),
                                       (["flow", "price"], "lag")])
def test_ablation_never_writes_into_the_rows_it_was_handed(plain, what, mode):
    past = _past(plain, plain.t0 + 40)
    before = past.copy(deep=True)
    ptrs = {c: past[c].to_numpy().__array_interface__["data"][0] for c in past.columns}
    spy = Spy()
    w = P.ablate(spy, what, mode, k=3)
    w.fit(past[past["t"] < past["t"].max()], {})
    w.decide(past, {}, None)
    pd.testing.assert_frame_equal(past, before)
    assert {c: past[c].to_numpy().__array_interface__["data"][0] for c in past.columns} == ptrs
    seen = spy.seen[-1][1]
    assert seen is not past and list(seen.columns) == list(past.columns) and len(seen) == len(past)
    changed = P._columns(what)
    if "gap" in changed:
        changed = list(P.PRICE_COLS)
    for c in past.columns:
        same = np.array_equal(seen[c].to_numpy(), past[c].to_numpy())
        assert same == (c not in changed), c
    assert w.NAME.startswith("spy~") and w.HOLD == 6 and w.REFIT == "day"


def test_each_ablation_mode_does_what_it_says(plain):
    past = _past(plain, plain.t0 + 47)
    con = P._transform(past, ["qty"], "constant", 1, 0)
    assert (con.groupby(["house", "item"])["qty"].nunique() == 1).all()
    sh = P._transform(past, ["new_qty"], "shuffle", 1, 0)
    assert not np.array_equal(sh["new_qty"].to_numpy(), past["new_qty"].to_numpy())
    again = P._transform(_past(plain, plain.t0 + 60), ["new_qty"], "shuffle", 1, 0)
    a = sh[sh["t"] == plain.t0 + 30].set_index(["house", "item"])["new_qty"]
    b = again[again["t"] == plain.t0 + 30].set_index(["house", "item"])["new_qty"]
    assert a.index.equals(b.index)       # the same hour is shuffled across the same items
    lag = P._transform(past, ["mkt"], "lag", 2, 0)
    j = lag[KEYS + ["mkt"]].merge(past[KEYS + ["mkt"]].assign(t=past["t"] + 2), on=KEYS, suffixes=("", "_old"))
    assert len(j) > 1000 and np.array_equal(j["mkt"].to_numpy(), j["mkt_old"].to_numpy())
    gone = P._transform(past, ["gap"], "constant", 1, 0)
    g = H.gap_score(gone[gone["t"] == past["t"].max()])
    g0 = H.gap_score(past[past["t"] == past["t"].max()])
    # what is left of the gap is about one number per house and hour: it ranks nothing inside a house
    assert (g.groupby(level=0).std() < 0.1 * g0.groupby(level=0).std()).all()


def test_ablation_measures_what_an_input_carries(edged):
    """A score model that reads the hint: its ic is large; with the hint shuffled across items, or held constant,
    it is gone. With an unrelated column shuffled it is unchanged."""
    df = edged.frame()

    class Model:
        NAME = "reads-the-hint"

        def score(self, past, static, state):
            now = past[past["t"] == past["t"].max()]
            return pd.Series(now["hint"].to_numpy(), index=pd.MultiIndex.from_frame(now[["house", "item"]]))

    def ic(model):
        out = []
        for t in range(edged.t0 + 30, edged.t0 + 80, 5):
            s = model.score(df[df["t"] <= t], {}, None).rename("s").reset_index().assign(t=t)
            out.append(s)
        j = P._y(df, 6).merge(pd.concat(out), on=KEYS)
        return P._ic(j)

    full = ic(Model())
    assert full > 0.4
    assert abs(ic(P.ablate(Model(), "hint", "shuffle"))) < 0.08
    assert abs(ic(P.ablate(Model(), "hint", "constant"))) < 0.08
    assert ic(P.ablate(Model(), "sold_lo", "shuffle")) == pytest.approx(full, abs=1e-9)


def test_ablation_wraps_a_replay_trader_too(plain):
    T = pytest.importorskip("trader")
    calls = []

    def decide(past, static, state):
        calls.append(past)
        return T.empty_decisions()

    tr = T.Trader(name="t", family="test", hold=6, refit=None, window=24, decide=decide)
    w = P.ablate(tr, "qty", "constant")
    assert isinstance(w, T.Trader) and w.name == "t~qty:constant" and w.spec is None and w.hold == 6
    past = _past(plain, plain.t0 + 20)
    w.decide(past, {}, None)
    assert (calls[-1].groupby(["house", "item"])["qty"].nunique() == 1).all()
    assert past["qty"].groupby([past["house"], past["item"]]).nunique().max() > 1


def test_an_ablated_trader_runs_through_the_engine(plain):
    """The engine hands the wrapper its rows and checks nothing was written into them: the ablated known gap trader
    runs every hour, and with the gap taken away it no longer makes the same picks."""
    E = pytest.importorskip("engine")
    T = pytest.importorskip("trader")
    df = plain.frame()
    hours = list(range(plain.t0 + 20, plain.t0 + 30))
    gap = T.known_trader("gap")
    blind = P.ablate(gap, "gap", "constant")
    dec = E.decide_all([gap, blind], df, plain.static(), hours=hours, on_error="raise")
    assert not dec.attrs["failed"]
    a = dec[dec["trader"] == gap.name]
    b = dec[dec["trader"] == blind.name]
    assert len(a) > 0
    ka = set(map(tuple, a[["house", "item", "t", "side"]].to_numpy().tolist()))
    kb = set(map(tuple, b[["house", "item", "t", "side"]].to_numpy().tolist()))
    assert len(ka & kb) < 0.5 * len(ka)


def test_grade_names_each_trader_and_reads_the_outcome_from_the_archives(plain, tmp_path):
    """Round 2: `cli grade --out` wrote its table without the trader's name, and no ic was ever printed (ledgers carry
    no y). With --archives the grade reads the harness's 6-hour outcome y from them."""
    import argparse
    import json

    E = pytest.importorskip("engine")
    T = pytest.importorskip("trader")
    cli = pytest.importorskip("cli")
    arch = tmp_path / "arch"
    plain.write(arch)
    df = cli.load_archives(str(arch))
    hours = sorted(df["t"].unique())[10:40]
    traders = [T.known_trader("gap"), *[T.random_trader(s, side=x) for s in range(3) for x in ("buy", "sell")]]
    led = E.replay(traders, df, plain.static(), hours=hours, on_error="raise")
    p = tmp_path / "led.csv.gz"
    led.to_csv(p, index=False, compression="gzip")
    out = tmp_path / "grade.json"
    cli.cmd_grade(argparse.Namespace(ledger=[str(p)], tries=None, top=10, out=str(out), archives=[str(arch)]))
    rep = json.loads(out.read_text(encoding="utf-8"))
    rows = rep["table"]
    assert {r["trader"] for r in rows} == {"known-gap-6h"} and {r["side"] for r in rows} == {"buy", "sell"}
    assert any(np.isfinite(r.get("ic", np.nan)) for r in rows)


def test_replay_makes_nulls_of_each_side_at_every_null_hold(monkeypatch, tmp_path):
    """Round 3: `cli replay --nulls N` made N buy and N sell nulls at HOLD 6 only, and HOLD 12 and 24 traders were
    graded against them. `--null-holds` (default 6,12,24) makes them at each hold."""
    import argparse

    cli = pytest.importorskip("cli")
    seen = {}

    def fake_replay(traders, df, static, **kw):
        seen["traders"] = traders
        return pd.DataFrame()

    monkeypatch.setattr(cli, "load_archives", lambda *a, **k: pd.DataFrame({"t": [0, 1]}))
    monkeypatch.setattr(cli.H, "load_static", lambda d: {})
    monkeypatch.setattr(cli.engine, "replay", fake_replay)
    monkeypatch.setattr(cli.engine, "write_ledger", lambda led, out, **k: out)
    args = dict(traders=None, frozen=None, known=False, nulls=3, hold=6, archives=[str(tmp_path)], data="x",
                out=str(tmp_path / "l.csv.gz"), until=None, capital=1.0, max_per_house=20, jobs=1)
    cli.cmd_replay(argparse.Namespace(null_holds="6,12,24", **args))
    names = sorted(t.name for t in seen["traders"])
    assert len(names) == 3 * 2 * 3
    assert {(t.name.split("-")[1], t.hold) for t in seen["traders"]} == {
        (s, h) for s in ("buy", "sell") for h in (6, 12, 24)}
    cli.cmd_replay(argparse.Namespace(null_holds="", **args))           # none given: the --hold alone
    assert {t.hold for t in seen["traders"]} == {6} and len(seen["traders"]) == 6
