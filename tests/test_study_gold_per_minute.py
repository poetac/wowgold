"""research/studies/gold_per_minute.py: the absorption cap, a mix's value, the session rates and the mount simulation
on small synthetic inputs (the study's numbers come from the data branch; these check the arithmetic)."""
import importlib.util
import json
from datetime import date, timedelta
from pathlib import Path

import pandas as pd

STUDY = Path(__file__).resolve().parents[1] / "research" / "studies" / "gold_per_minute.py"


def load():
    spec = importlib.util.spec_from_file_location("gold_per_minute", STUDY)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def write_data(root: Path) -> None:
    """Two goods on house 114: a leather the house takes in bulk and a cloth it barely takes; one partial day."""
    (root / "static" / "client").mkdir(parents=True)
    (root / "static" / "client" / "items.jsonl").write_text(
        json.dumps({"id": 4304, "n": "Thick Leather", "c": 7, "sc": 6, "s": 300}) + "\n"
        + json.dumps({"id": 14342, "n": "Mooncloth", "c": 7, "sc": 5, "s": 4000}) + "\n", encoding="utf-8")
    rows = []
    for k, day in enumerate(["2026-11-30", "2026-12-01", "2026-12-02", "2026-12-03"]):
        cov = 12.0 if day == "2026-12-03" else 24.0         # Dec 3 is not a valid day; Nov 30 is before the change
        rows.append({"day": day, "item": 4304, "min_med": 500 + k, "sold_sure": 1000, "sold_lo": 30000,
                     "sold_hi": 40000, "qty_avg": 9000, "hours_covered": cov})
        rows.append({"day": day, "item": 14342, "min_med": 500_000, "sold_sure": 4, "sold_lo": 6, "sold_hi": 8,
                     "qty_avg": 200, "hours_covered": cov})
    (root / "daily" / "114").mkdir(parents=True)
    pd.DataFrame(rows).to_csv(root / "daily" / "114" / "2026-12.csv", index=False)
    (root / "hourly" / "114" / "2026-12").mkdir(parents=True)
    pd.DataFrame([{"ts": "2026-12-02T10:30Z", "item": 4304, "qty": 9000, "min": 500, "d5": 1100},
                  {"ts": "2026-12-02T10:30Z", "item": 14342, "qty": 200, "min": 500_000, "d5": 100}]
                 ).to_csv(root / "hourly" / "114" / "2026-12" / "2026-12-02.csv", index=False)


def test_market_caps_and_net(tmp_path):
    m = load()
    write_data(tmp_path)
    info, ids = m.item_tables(tmp_path)
    mk = m.market(tmp_path, 114, info, ids, sell_through=0.8)
    assert mk.attrs["days"] == ["2026-12-01", "2026-12-02"]          # valid days from Dec 1 only
    lea = mk[mk["good"] == "Thick Leather"].iloc[0]
    # the floor: median of the valid days' min_med; the net: the cut, and the 8-hour deposit on the unsold fifth
    assert lea["floor"] == 501.5
    assert abs(lea["net"] - (501.5 * 0.95 - 0.20 * 300 * 0.2 / 0.8)) < 1e-9
    # the cap: half the certain sales (low) to half the count capped at 4x the certain sales (high)
    assert lea["cap_lo"] == 500 and lea["cap_hi"] == 2000 and lea["d5"] == 1100
    moon = mk[mk["good"] == "Mooncloth"].iloc[0]
    assert moon["cap_lo"] == 2 and moon["cap_hi"] == 3                # the count (6) is under 4x certain: its half
    # a mix: shares of the goods' nets; the cap binds first on the good with the smallest cap per unit a minute
    v = m.mix_value(mk, {"Thick Leather": 0.5, "Mooncloth": 0.5, "Not Listed": 0.5})
    assert abs(v - 0.5 * lea["net"] - 0.5 * moon["net"]) < 1e-9
    assert m.binds_after(mk, {"Thick Leather": 0.5, "Mooncloth": 0.5}, 1.0) == 2 / 0.5


def test_session_rates_and_sale_kinds():
    m = load()
    mk = pd.DataFrame([{"item": 1, "net": 100.0, "kind": "leather"}, {"item": 2, "net": 10.0, "kind": "cloth"}])
    ses = [{"minutes": 100, "change": 5_000, "rest": 2_000, "gains": {1: 10}, "level_from": 44, "level_to": 44},
           {"minutes": 300, "change": 9_000, "rest": 6_000, "gains": {2: 30}, "level_from": 44, "level_to": 45},
           {"minutes": 190, "change": -800_000, "rest": -810_000, "gains": {}, "level_from": 45, "level_to": 45},
           {"minutes": 10, "change": 100, "rest": 100, "gains": {}, "level_from": 45, "level_to": 45}]
    r = m.session_rates({"sessions": ses}, mk)
    assert r["n"] == 2 and r["minutes"] == 400                        # the purchase and the short trip left out
    assert r["quest_pooled"] == 8_000 / 400
    assert abs(r["haul_pooled"] - (1_000 + 300) / 400) < 1e-9
    assert r["haul_by_kind"] == {"leather": 1_000 / 400, "cloth": 300 / 400}
    assert r["levels"] == 1 and r["hours_per_level"] == 600 / 60
    info = {1: {"n": "Raw Nightfin Snapper", "c": 7, "sc": 8}, 2: {"n": "Thick Leather", "c": 7, "sc": 6},
            3: {"n": "Plate", "c": 4, "sc": 4}}
    assert m.sale_kind(1, info, set()) == "gathered: fish"
    assert m.sale_kind(2, info, {2}) == "AH trades (bought, then sold)"
    assert m.sale_kind(3, info, set()) == "gear (greens)" and m.sale_kind(None, info, set()) == "unknown"


def test_mount_simulation():
    m = load()
    d0 = date(2026, 12, 14)
    l60 = d0 + timedelta(days=10)
    # 10g a day, 50g a day from 60; Enchanting on day 1; no Mooncloth, no raid kit
    d, tailor = m.simulate(d0, 0.0, l60, 10.0, 50.0, None, 0.0, 300.0)
    # day 1-9: 90g less 21.5g = 68.5g; day 10 on +50g: 118.5, 168.5, 218.5, 268.5, 318.5 on day 14
    assert d == d0 + timedelta(days=14) and tailor is None
    # Tailoring bought the first day it is affordable inside the two weeks before 60; Mooncloth a week later
    d2, tailor2 = m.simulate(d0, 200.0, l60, 10.0, 50.0, 10.0, 0.0, 10_000.0, horizon=40)
    assert tailor2 == d0 + timedelta(days=1) and d2 is None
    # a raid kit larger than a week's income never reaches the goal
    d3, _ = m.simulate(d0, 0.0, l60, 1.0, 1.0, None, 100.0, 500.0, horizon=200)
    assert d3 is None
