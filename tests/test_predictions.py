"""The prediction-card grader's self-tests (research/predictions/README.md; scoring.md section 2): known answers
before any card is frozen."""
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
    c = card(forecast={"q10": 0.2, "q50": 0.0, "q90": None}, decision="", baselines=["priors"],
             target_window=["2026-12-12", "2026-12-14"])
    p = " | ".join(pr.validate(c))
    for want in ("decision: required", "forecast:", "priors is not implemented yet", "no_change is required",
                 "windows:", "freeze_deadline: inside the target window"):
        assert want in p


def test_play_call_is_recognised_and_not_scored(tmp_path):
    c = {"id": "C2027-01-kit", "kind": "play_call", "call": "buy early"}
    assert pr.validate(c) == []
    pdir = tmp_path / "pred"
    write(pdir, c)
    with pytest.raises(pr.CardError, match="not implemented yet"):
        pr.score("C2027-01-kit", pdir, make_store(tmp_path / "ds", DAYS[:3]), _utc("2027-02-01T12:00"))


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


def test_record_says_not_yet_below_sixteen_clusters():
    assert pr.record([_scored(i, -0.5 - 0.01 * i) for i in range(15)])["word"] == "NOT YET"
    r = pr.record([_scored(i, -0.5 - 0.01 * i) for i in range(16)])
    assert r["word"] == "SKILL SHOWN" and r["clusters"]["k"] == 16
    assert pr.record([_scored(i, 0.3 + 0.01 * i) for i in range(16)])["word"] == "NO SKILL"


def test_overlapping_windows_on_shared_goods_are_one_cluster():
    a, b = _scored(1, -0.2, ["2027-03-01", "2027-03-07"]), _scored(2, -0.4, ["2027-03-05", "2027-03-09"])
    b["items"] = a["items"]
    assert pr.clusters([a, b]) == [pytest.approx(-0.3)]
    c = _scored(3, 0.1, ["2027-03-08", "2027-03-09"])
    assert len(pr.clusters([a, c])) == 2
