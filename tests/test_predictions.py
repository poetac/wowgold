"""The prediction-card grader's self-tests (research/predictions/README.md; scoring.md section 2): known answers
before any card is frozen."""
import hashlib
import importlib.util
import json
import math
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
import yaml

from wowgold import predictions as pr
from wowgold.backtest import _errors, wis
from wowgold.store import DAILY_COLUMNS, Store

STUDIES = Path(__file__).resolve().parents[1] / "research" / "studies"
GOODS = {14342: "Mooncloth", 14256: "Felcloth", 14047: "Runecloth"}
CONTROL = list(range(900000, 900060))


def _utc(s):
    return datetime.fromisoformat(s).replace(tzinfo=timezone.utc)


def make_store(root: Path, days, houses=(114, 111), lift=None, thin=(), seed=3):
    """Daily rows for three goods and 60 control commodities. lift(day, item) -> log change from the base level;
    days in `thin` were seen in 8 snapshots only (the Mac slept)."""
    rng = np.random.default_rng(seed)
    (root / "static").mkdir(parents=True, exist_ok=True)
    meta = [{"id": i, "name": n} for i, n in GOODS.items()] + [{"id": i, "name": f"Control {i}"} for i in CONTROL]
    (root / "static" / "items.jsonl").write_text("\n".join(json.dumps(m) for m in meta) + "\n", encoding="utf-8")
    for h in houses:
        rows = []
        for day in days:
            hours = 8 if day in thin else 24
            for i in list(GOODS) + CONTROL:
                base = 4000 + (i % 97) * 50
                p = round(base * math.exp((lift(day, i) if lift else 0.0) + rng.normal(0, 0.01)))
                qty = 5 if i % 10 == 3 else 200        # some control goods too thin for the control
                rows.append({"day": day, "item": i, "obs": hours, "min_low": p, "mkt_avg": p, "mkt_last": p,
                             "p50_avg": p, "qty_avg": qty, "qty_max": qty, "n_avg": 9, "sold_lo": 1, "sold_hi": 2,
                             "new_qty": 1, "min_med": p, "d25_avg": 50, "hours_covered": float(hours) + 2,
                             "sold_sure": 1})
        df = pd.DataFrame(rows).reindex(columns=DAILY_COLUMNS)
        out = root / "daily" / str(h)
        out.mkdir(parents=True, exist_ok=True)
        for month, g in df.groupby(df["day"].str[:7]):
            g.to_csv(out / f"{month}.csv", index=False)
    return Store(root, root / "cache")


def card(**over):
    c = {"id": "P2026-12-test", "stated": "2026-12-14", "freeze_deadline": "2026-12-20T10:00Z",
         "question": "Where will cloth trade?", "reasoning": "reference class first",
         "target": {"goods": ["Mooncloth", "Felcloth", "Runecloth"], "houses": [114, 111], "column": "min_med",
                    "base_window": ["2026-12-11", "2026-12-13"], "target_window": ["2027-01-10", "2027-01-14"],
                    "window_stat": "median", "measure": "log_change", "against": "absolute",
                    "valid_day": {"hours_min": 18, "item_obs_min": 12}, "min_valid_days": {"base": 2, "target": 4},
                    "extend_days": 2},
         "horizon_days": 28, "forecast": {"q10": -0.2, "q50": 0.0, "q90": 0.2, "p_up": 0.5},
         "baselines": ["no_change", "no_change_spread"], "baseline_spread": 0.3,
         "decision": "buy before or after", "worth_10g": "yes", "score_on": "2027-01-18"}
    for k, v in over.items():
        if k in c["target"]:
            c["target"][k] = v
        else:
            c[k] = v
    return c


def write(pdir: Path, c: dict) -> Path:
    pdir.mkdir(parents=True, exist_ok=True)
    (pdir / "freeze.sha256").touch()
    p = pdir / f"{c['id']}.yaml"
    p.write_text(yaml.safe_dump(c, sort_keys=False), encoding="utf-8")
    return p


DAYS = pr.span("2026-12-08", "2026-12-13") + pr.span("2027-01-08", "2027-01-17")


# ------------------------------------------------------------------ WIS
def test_wis_hand_worked_cases():
    # outside: |y-m| = 0.5, IS = 0.4 + 10 * 0.3 = 3.4 -> 0.5/3 + 3.4/15
    assert wis(-0.2, 0.0, 0.2, 0.5) == pytest.approx(0.5 / 3 + 3.4 / 15)
    # inside: 0.05/3 + 0.2/15 = 0.03
    assert wis(-0.1, 0.0, 0.1, 0.05) == pytest.approx(0.03)
    # below: |y-m| = 0.3, IS = 0.2 + 10 * 0.2 = 2.2
    assert wis(-0.1, 0.0, 0.1, -0.3) == pytest.approx(0.3 / 3 + 2.2 / 15)


def test_perfect_forecast_scores_wis_zero():
    assert wis(0.17, 0.17, 0.17, 0.17) == 0.0


def test_backtest_crps_is_the_same_formula():
    r = pd.DataFrame({"actual": [120.0, 80.0], "median": [100.0, 100.0], "p10": [90.0, 90.0], "p90": [110.0, 110.0]})
    e = _errors(r)
    want = [wis(math.log(90), math.log(100), math.log(110), math.log(a)) for a in (120.0, 80.0)]
    assert e["crps"].tolist() == pytest.approx(want, abs=0, rel=1e-15)


# ------------------------------------------------------------------ the card's score
def test_no_change_card_scores_exactly_zero_against_no_change():
    c = card()
    res = pr.grade(c, {"Mooncloth": 0.31, "Felcloth": -0.07, "Runecloth": 0.02})
    assert res["scores"]["no_change"] == 0.0
    assert res["verdict"] == "TIE"


def test_order_of_goods_does_not_change_the_result():
    ys = {"Mooncloth": 0.31, "Felcloth": -0.07, "Runecloth": 0.12}
    a = pr.grade(card(forecast={"q10": -0.1, "q50": 0.1, "q90": 0.3}), ys)
    b = pr.grade(card(forecast={"q10": -0.1, "q50": 0.1, "q90": 0.3}, goods=["Runecloth", "Mooncloth", "Felcloth"]),
                 dict(reversed(list(ys.items()))))
    assert a["scores"] == b["scores"] and a["verdict"] == b["verdict"] == "BEAT"
    assert a["coverage"] == "inside"


def test_verdicts_coverage_and_brier():
    c = card(forecast={"q10": 0.3, "q50": 0.5, "q90": 0.7, "p_up": 0.9})
    res = pr.grade(c, {"Mooncloth": -0.4, "Felcloth": -0.3, "Runecloth": -0.5})
    assert res["verdict"] == "LOST" and res["coverage"] == "below q10"
    assert res["brier"] == pytest.approx(0.81)
    assert res["line"].startswith("LOST below q10 (no_change +")


def test_under_half_the_goods_is_void():
    res = pr.grade(card(), {"Mooncloth": 0.1})
    assert res["verdict"] == "VOID" and res["line"] == "VOID (1 of 3 goods scored)"


def test_level_card_scores_on_log_copper_around_the_base():
    c = card(goods=["Mooncloth"], measure="level", forecast={"q10": 40000, "q50": 50000, "q90": 60000})
    assert not pr.validate(c)
    # no change from a 50000c base, forecast centred on it: exactly 0
    res = pr.grade(c, {"Mooncloth": math.log(50000)}, {"Mooncloth": math.log(50000)})
    assert res["scores"]["no_change"] == 0.0 and res["coverage"] == "inside"


# ------------------------------------------------------------------ the card's schema
def test_validate_names_each_problem():
    assert pr.validate(card()) == []
    c = card(forecast={"q10": 0.2, "q50": 0.0, "q90": None}, decision="", baselines=["analog"],
             target_window=["2026-12-12", "2026-12-14"])
    p = " | ".join(pr.validate(c))
    for want in ("decision: required", "forecast:", "analog is not implemented yet", "no_change is required",
                 "windows:", "freeze_deadline: inside the target window"):
        assert want in p


# ------------------------------------------------------------------ the control, against server_lifecycle
def test_control_matches_server_lifecycle_rel_changes(tmp_path, monkeypatch):
    days = pr.span("2026-12-01", "2026-12-20")
    thin = {"2026-12-02", "2026-12-17"}
    store = make_store(tmp_path / "ds", days, thin=thin,
                       lift=lambda d, i: (0.15 if i % 3 == 0 else -0.05) * (d >= "2026-12-15"))
    monkeypatch.setenv("WOWGOLD_DATA", str(tmp_path / "ds"))
    spec = importlib.util.spec_from_file_location("server_lifecycle", STUDIES / "server_lifecycle.py")
    sl = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(sl)
    monkeypatch.setattr(sl, "HOUSES", [114, 111])
    w0, w1 = pr.span("2026-12-01", "2026-12-03"), pr.span("2026-12-16", "2026-12-18")
    want = sl.rel_changes(store, {"cloth": set(GOODS)}, w0, w1, None).groupby("house")["control"].first()
    for h in (114, 111):
        got = pr.control_change(pr.valid_house_days(store.load_daily(h), 12), w0, w1)
        assert got == want[h]
        assert abs(got) > 0.01                        # the planted mix moved the level


# ------------------------------------------------------------------ freeze and score, end to end
@pytest.fixture
def world(tmp_path):
    store = make_store(tmp_path / "ds", DAYS, lift=lambda d, i: 0.2 * (d >= "2027-01-01" and i in GOODS))
    pdir = tmp_path / "pred"
    return store, pdir, write(pdir, card(forecast={"q10": 0.0, "q50": 0.15, "q90": 0.3}))


def test_freeze_then_score_once(world):
    store, pdir, path = world
    fz = pr.freeze(path, pdir, store, _utc("2026-12-14T12:00"), Path("."))
    assert set(fz["base"]["Mooncloth"]) == {114, 111} and fz["ids"]["Mooncloth"] == 14342
    assert (pdir / "freeze.sha256").read_text(encoding="utf-8").split() == [pr.sha256(path), path.name]
    with pytest.raises(pr.CardError, match="already frozen"):
        pr.freeze(path, pdir, store, _utc("2026-12-14T12:00"), Path("."))
    with pytest.raises(pr.CardError, match="not before"):
        pr.score("P2026-12-test", pdir, store, _utc("2027-01-17T12:00"))
    res = pr.score("P2026-12-test", pdir, store, _utc("2027-01-18T12:00"))
    assert res["per_good"]["Mooncloth"]["y"] == pytest.approx(0.2, abs=0.02)
    assert res["verdict"] == "BEAT" and res["coverage"] == "inside" and not res["data_incidents"]
    assert json.loads((pdir / "scores" / "P2026-12-test.json").read_text(encoding="utf-8"))["line"] == res["line"]
    assert "score P2026-12-test: BEAT" in (pdir / "LOG.md").read_text(encoding="utf-8")
    with pytest.raises(pr.CardError, match="scored once"):
        pr.score("P2026-12-test", pdir, store, _utc("2027-01-19T12:00"))
    s = pr.summary(pdir)
    assert s["cards"] == 1 and s["word"] == "NOT YET"


def test_freeze_refuses_after_the_deadline_and_before_the_base_closes(world):
    store, pdir, path = world
    with pytest.raises(pr.CardError, match="deadline"):
        pr.freeze(path, pdir, store, _utc("2026-12-20T10:00"), Path("."))
    with pytest.raises(pr.CardError, match="still open"):
        pr.freeze(path, pdir, store, _utc("2026-12-14T09:00"), Path("."))
    assert (pdir / "freeze.sha256").read_text(encoding="utf-8") == ""


def test_score_refuses_an_edited_card_and_flags_a_rewritten_base(world):
    store, pdir, path = world
    pr.freeze(path, pdir, store, _utc("2026-12-14T12:00"), Path("."))
    path.write_text(path.read_text(encoding="utf-8").replace("q50: 0.15", "q50: 0.2"), encoding="utf-8")
    with pytest.raises(pr.CardError, match="freeze.sha256"):
        pr.score("P2026-12-test", pdir, store, _utc("2027-01-18T12:00"))
    path.write_text(path.read_text(encoding="utf-8").replace("q50: 0.2", "q50: 0.15"), encoding="utf-8")
    f = store.root / "daily" / "114" / "2026-12.csv"
    d = pd.read_csv(f)
    d.loc[d["item"] == 14342, "min_med"] *= 2
    d.to_csv(f, index=False)
    res = pr.score("P2026-12-test", pdir, store, _utc("2027-01-18T12:00"))
    assert res["data_incidents"] and res["data_incidents"][0].startswith("Mooncloth on 114")
    assert res["per_good"]["Mooncloth"]["y"] == pytest.approx(0.2, abs=0.02)   # the frozen base is scored


def test_a_short_target_window_is_extended_then_void(tmp_path):
    thin = set(pr.span("2027-01-10", "2027-01-17"))          # every target day and the extension too
    store = make_store(tmp_path / "ds", DAYS, thin=thin)
    pdir = tmp_path / "pred"
    path = write(pdir, card())
    pr.freeze(path, pdir, store, _utc("2026-12-14T12:00"), Path("."))
    res = pr.score("P2026-12-test", pdir, store, _utc("2027-01-18T12:00"))
    assert res["verdict"] == "VOID" and res["line"] == "VOID (0 of 3 goods scored)"
    assert pr.summary(pdir)["void"] == 1

    store2 = make_store(tmp_path / "ds2", DAYS, thin=set(pr.span("2027-01-11", "2027-01-13")))
    pdir2 = tmp_path / "pred2"
    path2 = write(pdir2, card())
    pr.freeze(path2, pdir2, store2, _utc("2026-12-14T12:00"), Path("."))
    res2 = pr.score("P2026-12-test", pdir2, store2, _utc("2027-01-18T12:00"))
    assert res2["verdict"] != "VOID" and res2["extended"]                  # 2 days + 2 extension days = 4


# ------------------------------------------------------------------ the record
def _scored(i, s, window=None):
    w = window or [f"2027-{1 + i // 28:02d}-{1 + i % 28:02d}"] * 2
    return {"id": f"c{i}", "verdict": pr.verdict(s), "coverage": "inside", "scores": {"no_change": s},
            "target_window": w, "items": [i], "houses": [100 + i]}



@pytest.fixture
def v1_rules(monkeypatch):
    """These tests read the record under v1, the rules they were written for (the default is v3 since Dec 14)."""
    monkeypatch.setattr(pr, "RECORD_RULES", "v1")


@pytest.mark.usefixtures("v1_rules")
def test_record_says_not_yet_below_sixteen_clusters():
    assert pr.record([_scored(i, -0.5 - 0.01 * i) for i in range(15)])["word"] == "NOT YET"
    r = pr.record([_scored(i, -0.5 - 0.01 * i) for i in range(16)])
    assert r["word"] == "SKILL SHOWN" and r["clusters"]["k"] == 16
    assert pr.record([_scored(i, 0.3 + 0.01 * i) for i in range(16)])["word"] == "NO SKILL"


@pytest.mark.usefixtures("v1_rules")
def test_overlapping_windows_on_shared_goods_are_one_cluster():
    a, b = _scored(1, -0.2, ["2027-03-01", "2027-03-07"]), _scored(2, -0.4, ["2027-03-05", "2027-03-09"])
    b["items"] = a["items"]
    assert pr.clusters([a, b]) == [pytest.approx(-0.3)]
    c = _scored(3, 0.1, ["2027-03-08", "2027-03-09"])
    assert len(pr.clusters([a, c])) == 2


# ------------------------------------------------------------------ baselines fixed at freeze: priors, auto spread
def write_config(root: Path, drift: float) -> Path:
    """A config with one tag drift (Mooncloth's), no events."""
    root.mkdir(parents=True, exist_ok=True)
    (root / "priors.yaml").write_text(yaml.safe_dump({"lifecycle_drift_per_week": {"cloth_test": drift}}),
                                      encoding="utf-8")
    (root / "calendar.yaml").write_text("events: []\n", encoding="utf-8")
    (root / "universe.yaml").write_text(yaml.safe_dump({"groups": [{"id": "g", "items": ["Mooncloth | cloth_test"]}]}),
                                        encoding="utf-8")
    (root / "settings.yaml").write_text("forecast: {recurring_events: false}\n", encoding="utf-8")
    return root


def test_priors_baseline_is_frozen_and_never_recomputed(tmp_path):
    store = make_store(tmp_path / "ds", DAYS, lift=lambda d, i: 0.2 * (d >= "2027-01-01" and i in GOODS))
    pdir = tmp_path / "pred"
    path = write(pdir, card(baselines=["no_change", "priors"], forecast={"q10": 0.0, "q50": 0.15, "q90": 0.3}))
    cfg = write_config(tmp_path / "config", -0.05)
    fz = pr.freeze(path, pdir, store, _utc("2026-12-14T12:00"), Path("."), config=cfg)
    # base midpoint Dec 12 22:00, target midpoint Jan 12 22:00: 31 days of -5% a week; no events, so +-spread
    d = -0.05 * 31 / 7
    assert fz["priors"]["Mooncloth"] == pytest.approx([d - 0.3, d, d + 0.3], abs=1e-6)
    assert fz["priors"]["Felcloth"] == pytest.approx([-0.3, 0.0, 0.3])
    assert fz["priors_detail"]["goods"]["Mooncloth"]["tags"] == ["cloth_test", "curated"]
    write_config(tmp_path / "config", -0.5)                 # the assumptions change after the freeze
    res = pr.score("P2026-12-test", pdir, store, _utc("2027-01-18T12:00"))
    y = res["per_good"]["Mooncloth"]["y"]
    assert res["per_good"]["Mooncloth"]["wis_priors"] == pytest.approx(wis(d - 0.3, d, d + 0.3, y), abs=1e-6)
    assert res["scores"]["priors"] < 0 and "priors" in res["line"]


def test_priors_baseline_needs_a_spread():
    assert "baseline_spread: required" in " ".join(pr.validate(card(baselines=["no_change", "priors"],
                                                                     baseline_spread=None)))
    assert pr.validate(card(baselines=["no_change", "priors"], baseline_spread="auto")) == []


def test_reference_spread_scales_a_short_archive_by_sqrt_horizon(tmp_path):
    store = make_store(tmp_path / "ds", DAYS, lift=lambda d, i: 0.02 * int(d[-2:]) * (i in GOODS))
    # Dec 8-13: 6 days x 3 goods x 2 houses; lag k gives 6 x (6 - k) pairs, so 20 pairs reach lag 2 and no further
    r = pr.reference_spread(store, GOODS, [114, 111], 28, until="2026-12-13")
    assert (r["h_days"], r["pairs"], r["scale"]) == (2, 24, round(math.sqrt(14), 4))
    assert 0.02 < r["q10_h"] < r["q90_h"] < 0.06           # the planted +0.04 every two days, and the noise
    assert r["half_width"] == pytest.approx((r["q90_h"] - r["q10_h"]) / 2 * math.sqrt(14), abs=1e-6)
    r2 = pr.reference_spread(store, GOODS, [114, 111], 2, until="2026-12-13")
    assert r2["scale"] == 1.0 and r2["half_width"] == pytest.approx((r["q90_h"] - r["q10_h"]) / 2, abs=1e-6)
    with pytest.raises(pr.CardError, match="day pairs"):
        pr.reference_spread(store, [14342], [114], 28, until="2026-12-13")


def test_auto_spread_is_resolved_at_freeze(tmp_path):
    store = make_store(tmp_path / "ds", DAYS)
    pdir = tmp_path / "pred"
    path = write(pdir, card(baseline_spread="auto"))
    fz = pr.freeze(path, pdir, store, _utc("2026-12-14T12:00"), Path("."))
    assert fz["baseline_spread"] == fz["baseline_spread_ref"]["half_width"] > 0
    assert fz["baseline_spread_ref"]["until"] == "2026-12-13"
    res = pr.score("P2026-12-test", pdir, store, _utc("2027-01-18T12:00"))
    assert "no_change_spread" in res["scores"]


# ------------------------------------------------------------------ play calls
def call(**over):
    c = {"id": "C2027-01-cloth", "kind": "play_call", "stated": "2026-12-14", "freeze_deadline": "2026-12-20T10:00Z",
         "call": "buy the cloth Jan 8-10", "default": "buy it the week of the raid, Jan 14-16 (his habit)",
         "reasoning": "the raid week lifts cloth", "decision_date": "2027-01-08", "house": 114, "column": "min_med",
         "valid_day": {"hours_min": 18, "item_obs_min": 12}, "min_valid_days": 2,
         "base_window": ["2026-12-11", "2026-12-13"], "call_window": ["2027-01-08", "2027-01-10"],
         "default_window": ["2027-01-14", "2027-01-16"], "alternatives": {"mid": ["2027-01-11", "2027-01-13"]},
         "quantities": {"Mooncloth": 30, "Felcloth": 20}, "value_rule": "buy_timing",
         "ex_ante": {"q10": 5, "q50": 10, "q90": 20}, "score_on": "2027-01-18"}
    c.update(over)
    return c


def test_play_call_value_and_regret_hand_worked():
    prices = {"call": {"Mooncloth": 400000, "Felcloth": 20000}, "default": {"Mooncloth": 500000, "Felcloth": 25000},
              "mid": {"Mooncloth": 350000, "Felcloth": 22000}}
    c = call(quantities={"Mooncloth": 2, "Felcloth": 10}, ex_ante={"q10": 5, "q50": 15, "q90": 30})
    # buy: call -100g, default -125g, mid -92g -> +25g against the default; mid was 8g better
    r = pr.grade_call(c, prices)
    assert (r["value_g"], r["regret_g"], r["best"], r["verdict"]) == (25.0, 8.0, "mid", "GOOD")
    assert r["wis_g"] == pytest.approx(10 / 3 + 25 / 15, abs=1e-4) and r["ex_ante_coverage"] == "inside"
    # sell: 0.95 x (100 - 125) = -23.75g; the default was best
    s = pr.grade_call({**c, "value_rule": "sell_timing"}, prices)
    assert (s["value_g"], s["regret_g"], s["best"], s["verdict"]) == (-23.75, 23.75, "default", "BAD")
    assert s["wis_g"] == pytest.approx(38.75 / 3 + (25 + 10 * 28.75) / 15, abs=1e-4)
    assert pr.grade_call(c, {**prices, "call": {"Mooncloth": 400000}})["verdict"] == "VOID"
    assert pr.grade_call(c, {**prices, "mid": {}})["regret_g"] == 0.0            # a short alternative drops out
    assert pr.call_verdict(0.9) == "NEUTRAL"


def test_play_call_validation():
    assert pr.validate(call()) == []
    p = " | ".join(pr.validate(call(value_rule="hold", ex_ante={"q10": 1, "q50": 5, "q90": 9},
                                    call_window=["2027-01-07", "2027-01-09"], followed="yes", house=None)))
    for want in ("value_rule:", "ex_ante.q50: under 10g", "every window's first day", "followed: unknown", "house:"):
        assert want in p


def test_play_call_freeze_score_once_and_summary(tmp_path, capsys):
    store = make_store(tmp_path / "ds", DAYS, lift=lambda d, i: 0.2 * (d >= "2027-01-14" and i in GOODS))
    pdir = tmp_path / "pred"
    path = write(pdir, call())
    fz = pr.freeze(path, pdir, store, _utc("2026-12-14T12:00"), Path("."))
    assert set(fz["base"]) == {"Mooncloth", "Felcloth"} and fz["ids"]["Felcloth"] == 14256
    pr.freeze(write(pdir, card()), pdir, store, _utc("2026-12-14T12:00"), Path("."))
    with pytest.raises(pr.CardError, match="not before"):
        pr.score("C2027-01-cloth", pdir, store, _utc("2027-01-17T12:00"))
    res = pr.score("C2027-01-cloth", pdir, store, _utc("2027-01-18T12:00"))
    # 30 x 0.815g + 20 x 0.87g = 41.85g of cloth, 22% dearer in the default window
    assert res["value_g"] == pytest.approx(41.85 * (math.exp(0.2) - 1), rel=0.03)
    assert res["verdict"] == "GOOD" and res["regret_g"] < 0.5 and res["followed"] == "unknown"
    assert "score C2027-01-cloth (play call): GOOD" in (pdir / "LOG.md").read_text(encoding="utf-8")
    with pytest.raises(pr.CardError, match="scored once"):
        pr.score("C2027-01-cloth", pdir, store, _utc("2027-01-19T12:00"))
    s = pr.summary(pdir)
    assert (s["frozen"], s["scored"], s["cards"]) == (2, 1, 0)
    assert s["calls"]["value_g"] == round(res["value_g"], 2) and s["calls"]["verdicts"]["GOOD"] == 1
    assert s["next"] == [{"id": "P2026-12-test", "score_on": "2027-01-18"}]
    line = pr.status_line(s, pr.date(2026, 12, 14))
    assert line == (f"Predictions: 2 frozen, 1 scored; play calls {s['calls']['value_g']:+.2f}g against his defaults "
                    "over 1; next scored Jan 18, 2027")
    assert pr.status_line(s, pr.date(2027, 1, 2)).endswith("next scored Jan 18")
    from wowgold.cli import main
    assert main(["predict", "--dir", str(pdir), "summary", "--line"]) == 0
    assert capsys.readouterr().out.startswith("Predictions: 2 frozen, 1 scored")


# ------------------------------------------------------------------ red team, Dec 14 (research/predictions/REDTEAM-2026-12-14.md)
def test_score_refuses_while_the_data_branch_ends_before_the_window(tmp_path):
    """R1: a stale data checkout (or a day not closed yet) must not VOID a card forever."""
    store = make_store(tmp_path / "ds", DAYS)
    pdir = tmp_path / "pred"
    path = write(pdir, card())
    pr.freeze(path, pdir, store, _utc("2026-12-14T12:00"), Path("."))
    stale = make_store(tmp_path / "stale", [d for d in DAYS if d <= "2027-01-12"])
    with pytest.raises(pr.CardError, match="data branch ends"):
        pr.score("P2026-12-test", pdir, stale, _utc("2027-01-18T12:00"))
    assert not (pdir / "scores").exists()
    assert pr.score("P2026-12-test", pdir, store, _utc("2027-01-18T12:00"))["verdict"] != "VOID"


def test_freeze_refuses_while_the_data_branch_ends_before_the_base_window(tmp_path):
    store = make_store(tmp_path / "ds", [d for d in DAYS if d <= "2026-12-12"])
    pdir = tmp_path / "pred"
    path = write(pdir, card())
    with pytest.raises(pr.CardError, match="data branch ends"):
        pr.freeze(path, pdir, store, _utc("2026-12-14T12:00"), Path("."))
    assert (pdir / "freeze.sha256").read_text(encoding="utf-8") == ""


def test_freeze_refuses_a_good_with_no_base_on_any_house(tmp_path):
    """R5: a good frozen without a base can never score; it would only push the card toward VOID."""
    store = make_store(tmp_path / "ds", DAYS)
    for h in (114, 111):
        f = store.root / "daily" / str(h) / "2026-12.csv"
        d = pd.read_csv(f)
        d[d["item"] != 14256].to_csv(f, index=False)          # no Felcloth in December
    pdir = tmp_path / "pred"
    path = write(pdir, card())
    with pytest.raises(pr.CardError, match="Felcloth"):
        pr.freeze(path, pdir, store, _utc("2026-12-14T12:00"), Path("."))


def test_score_reads_the_freeze_line_not_a_later_one(world):
    """R2: an edited card with a second hash line appended by hand is still an edited card."""
    store, pdir, path = world
    pr.freeze(path, pdir, store, _utc("2026-12-14T12:00"), Path("."))
    path.write_text(path.read_text(encoding="utf-8").replace("q50: 0.15", "q50: 0.2"), encoding="utf-8")
    with (pdir / "freeze.sha256").open("a", encoding="utf-8") as fh:
        fh.write(f"{pr.sha256(path)}  {path.name}\n")
    with pytest.raises(pr.CardError, match="freeze.sha256"):
        pr.score("P2026-12-test", pdir, store, _utc("2027-01-18T12:00"))


def test_a_crlf_checkout_of_a_frozen_card_still_matches(world):
    """R6: Windows' autocrlf rewrites line ends, not the card."""
    store, pdir, path = world
    pr.freeze(path, pdir, store, _utc("2026-12-14T12:00"), Path("."))
    path.write_bytes(path.read_bytes().replace(b"\n", b"\r\n"))
    assert pr.score("P2026-12-test", pdir, store, _utc("2027-01-18T12:00"))["verdict"] == "BEAT"


def test_a_newer_rule_does_not_lock_out_a_frozen_card(world, monkeypatch):
    """R4: a card validated at its freeze is scored by the rules it was frozen under; a newer rule is a note."""
    store, pdir, path = world
    pr.freeze(path, pdir, store, _utc("2026-12-14T12:00"), Path("."))
    real = pr.validate
    monkeypatch.setattr(pr, "validate", lambda c: real(c) + ["a field added in 2027: required"])
    res = pr.score("P2026-12-test", pdir, store, _utc("2027-01-18T12:00"))
    assert res["verdict"] == "BEAT" and res["validation_notes"] == ["a field added in 2027: required"]


def test_a_play_call_alternative_cannot_take_a_reserved_name():
    """R7: an alternative named call, default or base replaced that window silently."""
    for name in ("call", "default", "base"):
        assert any("alternatives:" in p for p in pr.validate(call(alternatives={name: ["2027-01-11", "2027-01-13"]})))


@pytest.mark.usefixtures("v1_rules")
def test_record_reports_the_pooled_wis_ratio():
    """R3: the median of per-card log ratios rewards a narrow band; the ratio of summed WIS is the proper companion."""
    a = {**_scored(1, -0.5), "per_good": {"x": {"wis": 0.1, "wis_no_change": 0.2, "wis_no_change_spread": 0.4}}}
    b = {**_scored(2, 0.2), "per_good": {"y": {"wis": 0.3, "wis_no_change": 0.2, "wis_no_change_spread": 0.2},
                                         "z": {"wis": 0.5, "wis_no_change": 0.2, "wis_no_change_spread": 0.2}}}
    r = pr.record([a, b])
    assert r["pooled"]["no_change"] == pytest.approx(math.log((0.1 + 0.4) / (0.2 + 0.2)))
    assert r["pooled"]["no_change_spread"] == pytest.approx(math.log((0.1 + 0.4) / (0.4 + 0.2)))


def test_score_flags_a_beat_that_standing_still_would_also_earn(tmp_path):
    """R8: a base window that straddles a fall gives a falling card its BEAT with no move after the freeze. The score
    says what the card would get had every good stayed at its last valid base day."""
    store = make_store(tmp_path / "ds", DAYS, lift=lambda d, i: -0.3 * (d >= "2026-12-12" and i in GOODS))
    pdir = tmp_path / "pred"
    path = write(pdir, card(base_window=["2026-12-11", "2026-12-12"], min_valid_days={"base": 2, "target": 4},
                            forecast={"q10": -0.4, "q50": -0.15, "q90": 0.1}))
    pr.freeze(path, pdir, store, _utc("2026-12-14T12:00"), Path("."))
    res = pr.score("P2026-12-test", pdir, store, _utc("2027-01-18T12:00"))
    assert res["verdict"] == "BEAT" and res["per_good"]["Mooncloth"]["y"] == pytest.approx(-0.15, abs=0.02)
    # frozen Dec 14 12:00: Dec 13 had closed, and it is the last day he saw (the same -0.3 as Dec 12)
    assert res["standstill"]["from"] == "2026-12-13" and res["standstill"]["verdict"] == "BEAT"
    assert "BEAT also by standing still" in (pdir / "LOG.md").read_text(encoding="utf-8")


@pytest.mark.usefixtures("v1_rules")
def test_standstill_reads_what_was_seen_at_the_freeze_not_the_base_end(tmp_path):
    """REDTEAM-2026-12-14b S1: a base that ends days before the freeze (Dec 2-6, frozen Dec 14) hid the moves the
    forecaster watched in between; standing still is read at the last market day closed at the freeze."""
    store = make_store(tmp_path / "ds", DAYS, lift=lambda d, i: -0.3 * (d >= "2026-12-11" and i in GOODS))
    pdir = tmp_path / "pred"
    path = write(pdir, card(base_window=["2026-12-08", "2026-12-10"], min_valid_days={"base": 3, "target": 4},
                            forecast={"q10": -0.55, "q50": -0.3, "q90": -0.05}))
    pr.freeze(path, pdir, store, _utc("2026-12-14T04:47"), Path("."))
    res = pr.score("P2026-12-test", pdir, store, _utc("2027-01-18T12:00"))
    assert res["verdict"] == "BEAT"
    # Dec 13 closes Dec 14 10:00, after the freeze: Dec 12 is the last day seen, already -0.3
    assert res["standstill"]["from"] == "2026-12-12" and res["standstill"]["verdict"] == "BEAT"
    assert pr.skill_vote(res) == 0.0


def test_seen_until_is_the_last_market_day_closed_at_the_freeze():
    c = card(base_window=["2026-12-02", "2026-12-06"])
    assert pr.seen_until(c) == "2026-12-06"                                       # not frozen: the base's end
    assert pr.seen_until({**c, "frozen": {"at": "2026-12-14T04:47:14Z"}}) == "2026-12-12"
    assert pr.seen_until({**c, "frozen": {"at": "2026-12-14T10:00:00Z"}}) == "2026-12-13"
    assert pr.seen_until({**c, "frozen": {"at": "2026-12-06T12:00:00Z"}}) == "2026-12-06"   # never before the base


@pytest.mark.usefixtures("v1_rules")
def test_cards_sharing_a_good_house_and_base_are_one_vote_across_windows():
    """R6: the nine first cards share one base window; a base read on a moving day moves them all the same way."""
    a, b = _scored(1, -0.2, ["2027-03-01", "2027-03-07"]), _scored(2, -0.4, ["2027-09-06", "2027-09-12"])
    assert len(pr.clusters([a, b])) == 2
    b["items"], b["houses"] = a["items"], a["houses"]
    assert len(pr.clusters([a, b])) == 2                              # no base window recorded: windows decide
    a["base_window"] = b["base_window"] = ["2026-12-11", "2026-12-12"]
    assert pr.clusters([a, b]) == [pytest.approx(-0.3)]
    b["houses"] = [999]
    assert len(pr.clusters([a, b])) == 2                              # a shared good on another house is another vote


@pytest.mark.usefixtures("v1_rules")
def test_a_beat_that_standing_still_also_earns_is_not_skill():
    """R8: such a BEAT votes 0 (a TIE) in the record, and the record counts them."""
    cards = [{**_scored(i, -0.5), "standstill": {"verdict": "BEAT"}} for i in range(16)]
    r = pr.record(cards)
    assert r["standstill_beats"] == 16 and r["clusters"]["mean"] == pytest.approx(0.0) and r["word"] != "SKILL SHOWN"
    assert pr.skill_vote({**_scored(1, 0.3), "standstill": {"verdict": "BEAT"}}) == pytest.approx(0.3)   # losses count


@pytest.mark.usefixtures("v1_rules")
def test_skill_needs_the_pooled_fixed_width_reading_too():
    """R3: a record of narrow bands can beat no_change card by card and still lose to a fixed width."""
    def c(i):
        return {**_scored(i, -0.5 - 0.01 * i), "per_good": {"x": {"wis": 0.3, "wis_no_change": 0.5,
                                                                  "wis_no_change_spread": 0.2}}}
    r = pr.record([c(i) for i in range(16)])
    assert r["clusters"]["ci"][1] < 0 and r["pooled"]["no_change_spread"] > 0 and r["word"] == "NOT YET"


def test_the_record_interval_is_95_percent():
    """R10: wider than the 90% it was."""
    v = [-0.1, -0.3, 0.05, -0.2, -0.15]
    assert pr.cluster_t(v)["ci"][0] < pr.cluster_t(v, level=0.9)["ci"][0]
    assert pr.RECORD_LEVEL == 0.95


# ------------------------------------------------------------------ the record's rules, v1 (default) and v2 (pending)
# research/studies/2026-12-14-record-rules.md; REDTEAM-2026-12-14b.md S2, S3, S8
CARDS = Path(__file__).resolve().parents[1] / "research" / "predictions"
FROZEN_GRADES = "fc5e42f42f0b7f22a03001004f54725d578a1ce49fe510f259ef6175b9c73e2a"   # grader 80878d1's, same draws


def _dec14_cards() -> list[dict]:
    """The 15 cards frozen on Dec 14, 2026, the set these pinned draws were made for (later cards join other tests)."""
    cards = [pr.load_card(p) for p in sorted(CARDS.glob("P2026-12-*.yaml"))]
    return [c for c in cards if str(c["frozen"]["at"]).startswith("2026-12-14")]


def _rounded(x):
    if isinstance(x, float):
        return round(x, 9)
    if isinstance(x, dict):
        return {k: _rounded(v) for k, v in x.items()}
    if isinstance(x, list):
        return [_rounded(v) for v in x]
    return x


def _ruled(i, ys, still, at="2026-12-14T04:47:00Z", window=None, house=None, **fc):
    """A scored one-good card from an outcome and a standstill outcome (log change), through `score_record`."""
    w = window or [f"2027-{1 + i // 28:02d}-{1 + i % 28:02d}"] * 2
    c = card(id=f"c{i}", goods=["Mooncloth"], houses=[house or 100 + i], target_window=w,
             forecast=fc or {"q10": -0.3, "q50": 0.0, "q90": 0.3},
             frozen={"at": at, "ids": {"Mooncloth": 1000 + i}, "baseline_spread": 0.3})
    return pr.score_record(c, {"Mooncloth": ys}, {"Mooncloth": still})


def test_record_rules_default_to_v3_and_name_a_known_set():
    assert pr.RECORD_RULES == "v3" and pr.record([])["rules"] == "v3"   # the owner's yes, Dec 14, 2026
    assert pr.record([], rules="v1")["rules"] == "v1"
    assert pr.record([], rules="v2")["rules"] == "v2"
    assert pr.record([], rules="v3")["rules"] == "v3"
    with pytest.raises(ValueError, match="record rules"):
        pr.record([], rules="v4")


def test_no_frozen_card_grade_changes_under_either_rule_set(monkeypatch):
    """The 15 frozen cards, 200 simulated outcome sets each: grade() is the committed grader's (80878d1) under v1 and
    under v2, and the grade inside the record's row is grade() itself."""
    cards = _dec14_cards()
    assert len(cards) == 15
    for rules in pr.RECORD_RULE_SETS:
        monkeypatch.setattr(pr, "RECORD_RULES", rules)
        rng, h = np.random.default_rng(1214), hashlib.sha256()
        for c in cards:
            goods = [str(g) for g in c["target"]["goods"]]
            for _ in range(200):
                ys = {g: float(rng.normal(c["forecast"]["q50"], 0.8)) for g in goods if rng.random() > 0.15}
                g = pr.grade(c, ys)
                h.update(json.dumps(_rounded(g), sort_keys=True).encode())
                if ys:
                    row = pr.score_record(c, ys, {k: 0.0 for k in ys})
                    assert {k: row[k] for k in g} == g
        assert h.hexdigest() == FROZEN_GRADES


def test_v2_vote_is_symmetric_where_v1_zeroes_only_a_beat():
    """S2: a card centred on the move it saw (standstill at -0.3, his median -0.3) earns nothing either way under v2;
    under v1 a BEAT is zeroed and a LOST keeps its score."""
    lucky = {"q10": -0.6, "q50": -0.3, "q90": 0.0}
    beat, lost = _ruled(1, -0.3, -0.3, **lucky), _ruled(2, 0.3, -0.3, **lucky)
    assert beat["verdict"] == "BEAT" and beat["standstill"]["verdict"] == "BEAT" and lost["verdict"] == "LOST"
    assert pr.skill_vote(beat, "v1") == 0.0 and pr.skill_vote(lost, "v1") > 0.05
    assert pr.skill_vote(beat, "v2") == pytest.approx(0.0) and pr.skill_vote(lost, "v2") == pytest.approx(0.0)
    # with no move seen the two votes are the same number
    quiet = _ruled(3, 0.2, 0.0, q10=-0.1, q50=0.2, q90=0.5)
    assert pr.skill_vote(quiet, "v2") == pytest.approx(pr.skill_vote(quiet, "v1"), abs=1e-4)   # WIS kept to 6 places
    # a score written without the standstill per good votes as under v1
    old = {k: v for k, v in beat.items() if k != "standstill"} | {"standstill": {"verdict": "BEAT"}}
    assert pr.skill_vote(old, "v2") == 0.0


def test_v2_counts_one_cluster_per_house_and_freeze_day():
    """S3: cards frozen on one market day on one house share a forecaster, a day and a price level."""
    a, b = _ruled(1, 0.1, 0.0, house=114), _ruled(2, -0.1, 0.0, house=114)
    assert len(pr.clusters([a, b], "v1")) == 2 and len(pr.clusters([a, b], "v2")) == 1
    later = _ruled(3, 0.1, 0.0, house=114, at="2026-12-14T10:00:00Z")      # market day Dec 14, not Dec 13
    other = _ruled(4, 0.1, 0.0, house=111)
    assert len(pr.clusters([a, later, other], "v2")) == 3
    assert pr.freeze_day(a) == "2026-12-13" and pr.freeze_day(later) == "2026-12-14"


def test_v2_bands_are_exclusive():
    """S8: an interval inside (-0.05, 0) met both v1 definitions; v2 says SKILL SHOWN only below 0 and NO SKILL only
    above -0.05 and reaching 0."""
    def rec(votes, guard_wis):
        rows = []
        for i, v in enumerate(votes):
            r = {**_scored(i, v), "frozen_at": f"2026-12-{1 + i % 28:02d}T12:00:00Z", "houses": [114],
                 "per_good": {"x": {"wis": 0.3, "wis_no_change_spread": 0.3}},
                 "standstill": {"verdict": "TIE", "per_good": {"x": {"y": 0.0, "wis_no_change": 0.3 / math.exp(v),
                                                                     "wis_no_change_spread": guard_wis}}}}
            rows.append(r)
        return rows
    inside = [-0.025 + 0.002 * (i - 8) for i in range(16)]                 # mean -0.025, interval in (-0.05, 0)
    assert pr.record(rec(inside, 0.4), "v2")["word"] == "SKILL SHOWN"
    assert pr.record(rec(inside, 0.2), "v2")["word"] == "NOT YET"         # the guard fails: not NO SKILL either
    assert pr.record(rec(inside, 0.2), "v1")["word"] == "NO SKILL"        # v1's reading of the same overlap
    around = [0.0 + 0.004 * (i - 8) for i in range(16)]
    r = pr.record(rec(around, 0.4), "v2")
    assert r["clusters"]["ci"][0] > -0.05 and r["clusters"]["ci"][1] >= 0 and r["word"] == "NO SKILL"
    assert r["pooled_clusters"] == pytest.approx(math.log(0.3 / 0.4))


def test_v2_guard_pools_over_clusters_at_the_standstill_level():
    """S8: pooled WIS against no_change_spread re-centred at what was seen, each cluster weighted once."""
    a, b = _ruled(1, -0.3, -0.3, house=114), _ruled(2, -0.3, -0.3, house=114)   # one cluster under v2
    c = _ruled(3, 0.2, 0.0, house=111)
    wa = (a["per_good"]["Mooncloth"]["wis"] + b["per_good"]["Mooncloth"]["wis"]) / 2
    sa = (a["standstill"]["per_good"]["Mooncloth"]["wis_no_change_spread"]
          + b["standstill"]["per_good"]["Mooncloth"]["wis_no_change_spread"]) / 2
    want = math.log((wa + c["per_good"]["Mooncloth"]["wis"])
                    / (sa + c["standstill"]["per_good"]["Mooncloth"]["wis_no_change_spread"]))
    assert pr.record([a, b, c], "v2")["pooled_clusters"] == pytest.approx(want)
    assert "pooled_clusters" not in pr.record([a, b, c], "v1")


def test_score_writes_what_v2_reads(tmp_path):
    """score() records the freeze time and, per good, the WIS of the baselines re-centred at the standstill level."""
    store = make_store(tmp_path / "ds", DAYS, lift=lambda d, i: -0.3 * (d >= "2026-12-12" and i in GOODS))
    pdir = tmp_path / "pred"
    path = write(pdir, card(base_window=["2026-12-11", "2026-12-12"], min_valid_days={"base": 2, "target": 4},
                            forecast={"q10": -0.4, "q50": -0.15, "q90": 0.1}))
    pr.freeze(path, pdir, store, _utc("2026-12-14T12:00"), Path("."))
    res = pr.score("P2026-12-test", pdir, store, _utc("2027-01-18T12:00"))
    assert res["frozen_at"] == "2026-12-14T12:00:00Z"
    sp = res["standstill"]["per_good"]["Mooncloth"]
    y, s = res["per_good"]["Mooncloth"]["y"], sp["y"]
    assert s == pytest.approx(-0.15, abs=0.02)                 # Dec 13 against a Dec 11-12 base (0 and -0.3)
    assert sp["wis_no_change"] == pytest.approx(wis(s - 0.25, s, s + 0.25, y), abs=1e-6)
    assert sp["wis_no_change_spread"] == pytest.approx(wis(s - 0.3, s, s + 0.3, y), abs=1e-6)
    want = np.median([math.log(res["per_good"][g]["wis"] / res["standstill"]["per_good"][g]["wis_no_change"])
                      for g in res["per_good"]])
    assert pr.skill_vote(res, "v1") == 0.0 and pr.skill_vote(res, "v2") == pytest.approx(want)


# ------------------------------------------------------------------ v3: spans and the factory's own record
def _spanned(i, base, target, house=114, source=None, vote=-1, ext=0):
    """A scored one-good card with the given base and target windows (it beats no_change for vote < 0, else loses)."""
    c = card(id=f"s{i}", goods=["Mooncloth"], houses=[house], base_window=list(base), target_window=list(target),
             extend_days=ext, forecast={"q10": -0.15, "q50": 0.15, "q90": 0.45},
             frozen={"at": f"{base[1]}T12:00:00Z", "ids": {"Mooncloth": 1000 + i}, "baseline_spread": 0.3})
    if source:
        c["source"] = source
    y = (0.15 if vote < 0 else -0.3) + 0.002 * (i % 7)
    return pr.score_record(c, {"Mooncloth": y}, {"Mooncloth": 0.0})


def test_v3_joins_cards_whose_spans_share_a_market_day_whatever_their_goods_and_houses():
    a = _spanned(1, ["2027-01-04", "2027-01-04"], ["2027-01-09", "2027-01-10"])
    b = _spanned(2, ["2027-01-08", "2027-01-08"], ["2027-02-01", "2027-02-07"], house=111)    # starts inside a's
    c = _spanned(3, ["2027-01-11", "2027-01-11"], ["2027-01-16", "2027-01-17"], house=120)    # inside b's
    d = _spanned(4, ["2027-03-01", "2027-03-01"], ["2027-03-06", "2027-03-07"])
    assert a["span"] == ["2027-01-04", "2027-01-10"] and a["source"] == "hand"
    assert len(pr.cluster_groups([a, b, c, d], "v2")) == 4      # no shared good, house, base or freeze day
    assert sorted(map(sorted, pr.cluster_groups([a, b, c, d], "v3"))) == [[0, 1, 2], [3]]
    # weeks that touch only end to start are apart; the extension is part of the span
    e = _spanned(5, ["2027-01-11", "2027-01-11"], ["2027-01-16", "2027-01-17"])
    assert len(pr.cluster_groups([a, e], "v3")) == 2
    a3 = _spanned(6, ["2027-01-04", "2027-01-04"], ["2027-01-09", "2027-01-10"], ext=3)
    assert a3["span"][1] == "2027-01-13" and len(pr.cluster_groups([a3, e], "v3")) == 1
    # a score file without `span` (written before v3) stands in its target's end plus SPAN_PAD_DAYS
    old = {k: v for k, v in a.items() if k not in ("span", "source")}
    assert pr.card_span(old) == ("2027-01-04", "2027-01-17") and len(pr.cluster_groups([old, e], "v3")) == 1


def test_v3_keeps_the_factory_a_record_of_its_own_and_v1_v2_ignore_it():
    weeks = [(f"2027-{1 + i // 4:02d}-{1 + 7 * (i % 4):02d}", f"2027-{1 + i // 4:02d}-{6 + 7 * (i % 4):02d}")
             for i in range(16)]
    fac = [_spanned(10 + i, [w0, w0], [w1, w1], source="factory") for i, (w0, w1) in enumerate(weeks)]
    long_hand = _spanned(99, ["2026-12-12", "2026-12-12"], ["2027-06-01", "2027-06-07"])
    r3 = pr.record(fac + [long_hand], "v3")
    assert r3["cards"] == 1 and r3["clusters"]["k"] == 1 and r3["tracks"]["hand"]["cards"] == 1
    f = r3["tracks"]["factory"]
    assert f["cards"] == 16 and f["clusters"]["k"] == 16 and f["word"] == "SKILL SHOWN"
    # the long hand card spans every factory week: in one record they would be one cluster
    assert len(pr.cluster_groups([dict(s, source="hand") for s in fac] + [long_hand], "v3")) == 1
    for rules in ("v1", "v2"):
        r = pr.record(fac + [long_hand], rules)
        assert r["cards"] == 1 and "tracks" not in r
    assert pr.record([long_hand], "v1") == {k: v for k, v in pr.record(fac + [long_hand], "v1").items()}


def test_v3_reads_the_15_frozen_cards_as_one_cluster_and_votes_as_v2():
    cards = _dec14_cards()
    rng = np.random.default_rng(1215)
    rows = []
    for c in cards:
        goods = [str(g) for g in c["target"]["goods"]]
        rows.append(pr.score_record(c, {g: float(rng.normal(0, 0.5)) for g in goods},
                                    {g: float(rng.normal(0, 0.15)) for g in goods}))
    assert [len(pr.cluster_groups(rows, r)) for r in ("v1", "v2", "v3")] == [7, 1, 1]
    assert all(pr.skill_vote(s, "v3") == pr.skill_vote(s, "v2") for s in rows)
    assert all(s["source"] == "hand" for s in rows)
    r2, r3 = pr.record(rows, "v2"), pr.record(rows, "v3")
    assert {k: v for k, v in r3.items() if k not in ("rules", "tracks")} == \
        {k: v for k, v in r2.items() if k != "rules"}
    assert r3["tracks"]["factory"]["cards"] == 0 and r3["tracks"]["factory"]["word"] == "NOT YET"
