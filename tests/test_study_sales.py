"""research/studies/sales_of_every_item.py on a planted store: two houses, Nov 27 (two hours) to Dec 4, with goods that
sell 1.5 times what is listed, gear and recipes that sell 30% of it, a tracked good with hourly rows that sum to its
daily rows, and Auctionator scan days. The study must read back what was planted, and write nothing into the data."""
import importlib.util
import io
import json
from contextlib import redirect_stdout
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from wowgold.store import DAILY_COLUMNS, HOURLY_COLUMNS

STUDY = Path(__file__).resolve().parents[1] / "research" / "studies" / "sales_of_every_item.py"
HOUSES = [114, 117]
DAYS = ["2026-11-27", "2026-11-28", "2026-11-29", "2026-11-30", "2026-12-01", "2026-12-02", "2026-12-03", "2026-12-04"]
GOODS = list(range(100, 130))       # Trade Goods, 1s to 10s: 150 sold a day of 100 listed
GEAR = list(range(200, 220))        # Armor, 10s to 1g: 3 sold a day of 10 listed
RECIPES = list(range(300, 310))     # Recipes, 1g to 10g: 3 sold a day of 10 listed
TRACKED = 100                       # followed hour by hour on house 114


@pytest.fixture(scope="module")
def study():
    spec = importlib.util.spec_from_file_location("sales_of_every_item", STUDY)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


@pytest.fixture(scope="module")
def planted(tmp_path_factory):
    root = tmp_path_factory.mktemp("ds")
    meta = ([{"id": i, "name": f"Good {i}", "class_id": 7} for i in GOODS] + [{"id": i, "name": f"Boots {i}", "class_id": 4} for i in GEAR]
            + [{"id": i, "name": f"Recipe {i}", "class_id": 9} for i in RECIPES])
    (root / "static").mkdir()
    (root / "static" / "items.jsonl").write_text("\n".join(json.dumps(r) for r in meta) + "\n", encoding="utf-8")
    rng = np.random.default_rng(3)
    for house in HOUSES:
        rows = []
        for day in ("2026-11-20", "2026-11-24"):                    # scan days: no count
            rows += [{"day": day, "item": i, "obs": 1, "min_low": 500, "mkt_avg": 500, "mkt_last": 500, "qty_avg": 100,
                      "sold_lo": -1, "sold_hi": -1, "new_qty": -1, "hours_covered": 0, "sold_sure": -1} for i in GOODS]
        for day in DAYS:
            hours = 2.0 if day == "2026-11-27" else 24.0
            for items, listed, rate, price in ((GOODS, 100, 1.5, 500), (GEAR, 10, 0.3, 5_000), (RECIPES, 10, 0.3, 50_000)):
                for i in items:
                    sold = round(listed * rate * hours / 24 * (1 + rng.normal(0, 0.05))) if i != TRACKED else 144 * hours / 24
                    rows.append({"day": day, "item": i, "obs": 24, "min_low": price, "mkt_avg": price, "mkt_last": price,
                                 "p50_avg": price, "qty_avg": listed, "qty_max": listed, "n_avg": 5, "sold_lo": sold,
                                 "sold_hi": sold, "new_qty": sold, "min_med": price, "d25_avg": listed,
                                 "hours_covered": hours, "sold_sure": round(sold / 5)})
        df = pd.DataFrame(rows).reindex(columns=DAILY_COLUMNS)
        out = root / "daily" / str(house)
        out.mkdir(parents=True)
        for month, g in df.groupby(df["day"].str[:7]):
            g.to_csv(out / f"{month}.csv", index=False, encoding="utf-8")
    # the tracked good's hourly rows: 6 an hour, every hour from the first whole market day to the evening of Dec 5
    ts = pd.date_range("2026-11-28T10:04Z", "2026-12-05T20:04Z", freq="h")
    h = pd.DataFrame({"ts": ts.strftime("%Y-%m-%dT%H:%MZ"), "item": TRACKED, "n": 5, "qty": 100, "min": 500, "mkt": 500,
                      "p10": 500, "p25": 500, "p50": 500, "d5": 40, "d10": 60, "d25": 90, "cost10": 30_000, "sold_lo": 6,
                      "sold_hi": 6, "new_qty": 6, "gap_h": 1.0, "sold_sure": 1}).reindex(columns=HOURLY_COLUMNS)
    for day, g in h.groupby(h["ts"].str[:10]):
        p = root / "hourly" / "114" / day[:7] / f"{day}.csv"
        p.parent.mkdir(parents=True, exist_ok=True)
        g.to_csv(p, index=False, encoding="utf-8")
    return root


@pytest.fixture(scope="module")
def report(study, planted, tmp_path_factory):
    import os
    old = os.environ.get("WOWGOLD_CACHE")
    os.environ["WOWGOLD_CACHE"] = str(tmp_path_factory.mktemp("cache"))
    try:
        return study.run(planted, ranges=True)
    finally:
        if old is None:
            os.environ.pop("WOWGOLD_CACHE")
        else:
            os.environ["WOWGOLD_CACHE"] = old


def _cell(rep, kind, band="all"):
    return next(r for r in rep["rule"] if r["kind"] == kind and r["band"] == band)


def test_the_planted_shares_come_back_with_their_verdicts(report):
    assert report["data"]["new_days"] == ["2026-12-01", "2026-12-02", "2026-12-03", "2026-12-04"]
    assert "2026-11-27" not in report["data"]["days"]                     # two measured hours: not a day
    goods, gear, recipes = _cell(report, "goods"), _cell(report, "gear"), _cell(report, "recipes")
    assert goods["share"] == pytest.approx(1.5, abs=0.03) and goods["verdict"] == "rule too low"
    assert goods["two_way_range"][0] > 0.3 and set(goods["per_day"]) == set(report["data"]["new_days"])
    assert gear["share"] == pytest.approx(0.3, abs=0.02) and recipes["share"] == pytest.approx(0.3, abs=0.02)
    assert _cell(report, "goods", "1s to 10s")["goods"] == len(GOODS)
    assert _cell(report, "gear", "10s to 1g")["goods"] == len(GEAR)
    assert _cell(report, "recipes", "1g to 10g")["goods"] == len(RECIPES)
    assert _cell(report, "trade goods")["goods"] == len(GOODS)
    assert goods["typical"]["median"] == pytest.approx(1.5, abs=0.05) and goods["typical"]["rule_2x_low"] == 1.0
    assert goods["share_sure"] == pytest.approx(0.3, abs=0.02)
    assert [r["house"] for r in report["houses"]] == HOUSES


def test_the_two_counts_agree_on_the_planted_tracked_good(report):
    a = report["one_count"]
    assert a["item_days"] == 7 and a["seen_all_day"] == 7 and a["same_count_all_day"] == 7
    assert a["total_ratio"] == pytest.approx(1.0)
    b = report["one_figure"]
    assert b["window"] == ["2026-11-28", "2026-12-04"] and b["goods"] == 1
    assert b["fill"]["median"] == pytest.approx(1.0) and b["median_day"]["median"] == pytest.approx(1.0)


def test_forward_the_count_says_the_next_day_and_the_guess_does_not(report):
    f = report["forward"]
    assert f["days"] == ["2026-12-01", "2026-12-02", "2026-12-03", "2026-12-04"] and f["houses"] == HOUSES
    assert f["cases"] == 4 * len(HOUSES) * (len(GOODS) + len(GEAR) + len(RECIPES))
    assert f["figures"]["fill"]["sold_per_unit_said"] == pytest.approx(1.0, abs=0.03)
    goods = f["by_kind"]["goods"]
    assert goods["guess"]["sold_per_unit_said"] == pytest.approx(5.0, abs=0.2)       # 150 sold where it said 30
    assert goods["fill"]["error"] < 0.1 < goods["guess"]["error"]
    assert f["by_kind"]["gear"]["guess"]["sold_per_unit_said"] == pytest.approx(1.0, abs=0.1)
    assert f["cut_to_zero"]["cases"] == 0


def test_house_114_as_the_tools_see_it(report):
    assert report["one_more_day"]["goods"] == len(GOODS) + len(GEAR) + len(RECIPES) - 1    # the tracked good left out
    g = report["guess_and_count"]
    assert g["hourly_rows"] == 1 and g["daily_rows"] == len(GOODS) + len(GEAR) + len(RECIPES) - 1 and g["no_count"] == 0
    goods = next(k for k in g["kinds"] if k["kind"] == "goods")
    assert goods["count_sum"] == pytest.approx(5 * goods["guess_sum"], rel=0.05)
    assert goods["guess_2x_low"] == 1.0 and len(g["guess_low"]) == 8


def test_main_reads_the_data_from_the_environment_and_writes_nothing_there(study, planted, tmp_path, monkeypatch):
    monkeypatch.setenv("WOWGOLD_DATA", str(planted))
    monkeypatch.setenv("WOWGOLD_CACHE", str(tmp_path / "cache"))
    before = sorted(p.relative_to(planted) for p in planted.rglob("*"))
    buf = io.StringIO()
    with redirect_stdout(buf):
        assert study.main(["--no-ranges", "--houses", "114", "--out", str(tmp_path / "out.json")]) == 0
    text = buf.getvalue()
    assert "PART 1" in text and "PART 3" in text and "rule too low" not in text      # no ranges: no verdict
    assert json.loads((tmp_path / "out.json").read_text(encoding="utf-8"))["data"]["houses"] == [114]
    assert sorted(p.relative_to(planted) for p in planted.rglob("*")) == before
    monkeypatch.delenv("WOWGOLD_DATA")
    with pytest.raises(SystemExit):
        study.main(["--no-ranges"])
