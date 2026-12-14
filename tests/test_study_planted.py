"""research/studies/reagents_and_products.py, test X1 (H7: a price out of line with the other houses comes back),
run on synthetic archives with the gap's closing planted (tests/synth_archive.py; research/AGENDA.md, rule 7)."""
import importlib.util
import sys
import warnings
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import synth_archive as S  # noqa: E402

from wowgold.research_stats import day_cluster_ci, slope_stat  # noqa: E402

HOUSES = (111, 113, 114, 116, 117)


@pytest.fixture(scope="module")
def rp():
    path = Path(__file__).resolve().parents[1] / "research" / "studies" / "reagents_and_products.py"
    spec = importlib.util.spec_from_file_location("reagents_and_products", path)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    warnings.simplefilter("ignore")
    return m


def _direct(m) -> float:
    """The same design written out independently on the generator's own prices: window means of the state (hours
    0-5), base (6-8) and outcome (20-23), each against the item's median over the houses, centred within house and
    day, slope through the origin."""
    xs, ys = [], []
    for day in range(m.logp.shape[2] // 24):
        k = 24 * day
        s, b, o = (m.logp[:, :, k + a:k + z].mean(2) for a, z in ((0, 6), (6, 9), (20, 24)))
        x, y = s - np.median(s, 0), (o - b) - np.median(o - b, 0)
        xs.append((x - x.mean(1, keepdims=True)).ravel())
        ys.append((y - y.mean(1, keepdims=True)).ravel())
    x, y = np.concatenate(xs), np.concatenate(ys)
    return float(x @ y / (x @ x))


def _x1(rp, tmp_path, **kw):
    m = S.make_market(houses=HOUSES, n_items=60, days=3, **kw)
    d = tmp_path / f"arch{kw.get('seed', 0)}"
    S.write_archives(m, d, seed=kw.get("seed", 0))
    return m, rp.load_archives(str(d))


@pytest.mark.parametrize("seed", [0, 1])
def test_x1_recovers_a_planted_closing(rp, tmp_path, seed):
    """Every gap closes 25% in 6 hours from any hour: from the state window to the outcome window that is about
    40% of what the state shows. The study's slope must agree with the independent calculation."""
    m, F = _x1(rp, tmp_path, seed=seed, close_share=1.0)
    rev = rp.test_realms(F)["same day"]["reversion"]
    slope, hi = rev["slope"]["x"], rev["range90"]["x"][1]
    assert slope == pytest.approx(_direct(m), abs=0.03)
    assert -0.5 < slope < -0.3 and hi < -0.2
    assert rev["days"] == 3


def test_x1_reports_nothing_when_no_gap_closes(rp, tmp_path):
    """Gaps that never close: the 90% range covers zero in about nine runs of ten."""
    cover, slopes = 0, []
    for seed in range(12):
        _, F = _x1(rp, tmp_path, seed=100 + seed, close_share=0.0)
        rev = rp.test_realms(F)["same day"]["reversion"]
        lo, hi = rev["range90"]["x"]
        cover += lo <= 0 <= hi
        slopes.append(rev["slope"]["x"])
    assert cover >= 9
    assert abs(np.mean(slopes)) < 0.02


def test_x1_item_ranges_are_too_narrow_when_the_day_matters(rp, tmp_path):
    """The share that closes moves from day to day. The study's item range is set by the items alone; the
    two-way range of research_stats counts the days and is wider."""
    m, F = _x1(rp, tmp_path, seed=7, close_share=1.0, day_shift_sd=0.15)
    L = F[(F["n"] >= rp.LIQ_N) & (F["qS"] >= rp.LIQ_QTY)].copy()
    o = F[["house", "day", "item", "pO"]].rename(columns={"pO": "o"})
    u = L.merge(o, on=["house", "day", "item"], how="left")
    u = u.assign(x=rp.rel(u, np.log(u["pS"]), ("item", "day")), d=rp.rel(u, np.log(u["o"]) - np.log(u["pB"]), ("item", "day")))
    d, X, Y = rp._design(u, "d", ["x"], "item")
    r = day_cluster_ci(d["item"].to_numpy(), d["day"].to_numpy(), slope_stat(X[:, 0], Y), reps=400)
    study = rp.test_realms(F)["same day"]["reversion"]
    assert r["estimate"] == pytest.approx(study["slope"]["x"], abs=1e-3)
    width = {k: r[k][1] - r[k][0] for k in ("item_range", "two_way_range", "t_range")}
    assert width["item_range"] == pytest.approx(study["range90"]["x"][1] - study["range90"]["x"][0], rel=0.35)
    assert width["two_way_range"] > 1.5 * width["item_range"]
    assert width["t_range"] > 1.5 * width["item_range"]
    assert max(r["per_day"].values()) - min(r["per_day"].values()) > width["item_range"]


def _day_file(d: Path, house: int, day: str, hours, price=100) -> None:
    """One house's market day with snapshots at the given hours of the market day (0 = 10:00 UTC), two items."""
    import pandas as pd
    t0 = pd.Timestamp(day) + pd.Timedelta(hours=10, minutes=29)
    rows = [{"ts": (t0 + pd.Timedelta(hours=k)).strftime("%Y-%m-%dT%H:%MZ"), "item": it, "n": 9, "qty": 50,
             "mkt": price * it, "sold_lo": 0, "new_qty": 0} for k in hours for it in (1, 2)]
    pd.DataFrame(rows).to_csv(d / f"h{house}_{day}.csv.gz", index=False)


def test_x7_sale_day_may_be_a_partial_day_with_its_outcome_window_whole(rp, tmp_path):
    """Market day Dec 13 lost hours 0-5 but kept 20-23: its O prices serve as X7's sale day (AGENDA X7, Dec 14
    evening). A full day, or a partial day missing an hour of O, does not; load_archives still skips every partial."""
    _day_file(tmp_path, 114, "2026-12-13", range(6, 24), price=120)          # 18 hours, O whole
    _day_file(tmp_path, 114, "2026-12-12", [h for h in range(24) if h != 21])  # 23 hours: a full day
    _day_file(tmp_path, 117, "2026-12-13", [h for h in range(5, 24) if h != 22])  # partial, O missing an hour
    o = rp.load_outcome_days(str(tmp_path))
    assert set(map(tuple, o[["house", "item"]].to_numpy())) == {(114, 1), (114, 2)}
    assert sorted(o["pO"]) == [120, 240] and (o["day"].dt.strftime("%Y-%m-%d") == "2026-12-13").all()
    assert set(rp.load_archives(str(tmp_path))["day"].dt.strftime("%Y-%m-%d")) == {"2026-12-12"}
