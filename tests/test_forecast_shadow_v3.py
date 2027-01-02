"""forecast.shadow generalised (Dec 14, 2026): any engine other than the live one runs beside it, logged and scored
under learn/forecasts_<model> and learn/scores_<model>; v3 calibrated on its own scored rows; the live and shadow rows
carry their engine's name; `wowgold forecast shadow-report`. Off unless the owner names a shadow other than the live
engine: the default (v2 beside a live v2) runs nothing and changes no byte of a run."""

import gzip
import shutil
from datetime import timedelta
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from wowgold import pipeline
from wowgold.forecast import (V3_SCORE_FIELDS, forecast_items, log_forecasts, scorecard, score_forecasts,
                              shadow_report, shadow_report_text)
from wowgold.forecast_v3 import fit_calibration, resolved_from_scores

from test_forecast_shadow import MDAY, NOW, _ctx, _files, _hourly


def test_a_v3_shadow_beside_a_live_v2_logs_its_columns_and_learns_from_its_own_scores(tmp_path):
    ctx, store = _ctx(tmp_path)
    fit = {}
    _, live = forecast_items(ctx.view, ctx.hourly, ctx.calendar, ctx.priors, NOW, pipeline.LAUNCH, model="v2", fit=fit)
    log_forecasts(store, live, NOW, {1, 2}, market_day=MDAY, model="v2")
    assert {r["model"] for r in store.read_jsonl("learn/forecasts/2026-12.jsonl")} == {"v2"}
    live_before = {f: (store.root / f).read_bytes() for f in _files(store.root)}

    pipeline.shadow_forecast(ctx, {}, 0.0, model="v3", fit=fit, store=store)
    h = ctx.health["forecast_shadow"]
    assert h["model"] == "v3" and h["points"] > 0 and h["calibration_rows"] == 0 and "error" not in h
    pts = ctx.fc_points_shadow
    assert set(V3_SCORE_FIELDS) <= set(pts.columns)
    # no scored rows yet: the prior band, and the median is v2's own (the shared fit, not a second one)
    m = live.set_index(["item", "label"])["median"]
    assert (pts.set_index(["item", "label"])["median_v2"].reindex(m.index) == m).all()

    # beside a live v2 the shadow takes the live call's v2 instead of running it again: the same points
    ctx_b, _ = _ctx(tmp_path / "b")
    summ = forecast_items(ctx.view, ctx.hourly, ctx.calendar, ctx.priors, NOW, pipeline.LAUNCH, model="v2")[0]
    pipeline.shadow_forecast(ctx_b, {}, 0.0, model="v3", store=store, live=(summ, live))
    pd.testing.assert_frame_equal(ctx_b.fc_points_shadow.reset_index(drop=True), pts.reset_index(drop=True))

    pipeline.learn_shadow(ctx, store, [])
    assert {f: (store.root / f).read_bytes() for f in live_before} == live_before      # the live log untouched
    v3 = store.read_jsonl("learn/forecasts_v3/2026-12.jsonl")
    assert v3 and {r["model"] for r in v3} == {"v3"} and all(r.get("scale") for r in v3)
    assert not (store.root / "learn" / "forecasts_v2").exists()

    # two days later the +1d targets are scored, with v3's columns kept, and they feed v3's calibration
    later = NOW + timedelta(days=2)
    ctx2, _ = _ctx(tmp_path, now=later, hourly=_hourly(later, hours=120))
    score_forecasts(store, ctx2.hourly, later, market_day=MDAY)
    assert {r["model"] for r in store.read_scores(months=2)} == {"v2"}
    pipeline.shadow_forecast(ctx2, {}, 0.0, model="v3", store=store)
    pipeline.learn_shadow(ctx2, store, store.read_scores(months=2))
    sc = store.read_monthly("learn/scores_v3", 2)
    assert sc and {r["model"] for r in sc} == {"v3"} and set(V3_SCORE_FIELDS) <= set(sc[0])
    assert ctx2.forecast_card["shadow"]["model"] == "v3" and ctx2.forecast_card["shadow"]["rows"]
    res = resolved_from_scores(sc)
    assert len(res) == len(sc) and np.isfinite(res["la"]).all()
    later3 = later + timedelta(hours=1)
    ctx3, _ = _ctx(tmp_path, now=later3, hourly=_hourly(later3, hours=120))
    pipeline.shadow_forecast(ctx3, {}, 0.0, model="v3", store=store)
    assert ctx3.health["forecast_shadow"]["calibration_rows"] == fit_calibration(res, later3).n > 0


def test_a_legacy_shadow_beside_v2_has_its_own_namespace(tmp_path):
    ctx, store = _ctx(tmp_path)
    pipeline.shadow_forecast(ctx, {}, 0.0, model="legacy", fit={}, store=store)
    assert ctx.health["forecast_shadow"]["points"] > 0
    pipeline.learn_shadow(ctx, store, [])
    assert set(_files(store.root)) == {"learn/forecasts_legacy/2026-12.jsonl", "state/forecast_log_day_legacy.json",
                                       "state/scored_until_legacy.json"}
    assert {r["model"] for r in store.read_jsonl("learn/forecasts_legacy/2026-12.jsonl")} == {"legacy"}


def test_a_failing_v3_shadow_never_breaks_anything(tmp_path, monkeypatch):
    from wowgold import forecast_v3
    ctx, store = _ctx(tmp_path)
    store.append_monthly("learn/scores_v3", [{"target": "garbage", "scale": "x"}], "target")    # unreadable rows

    def boom(*a, **k):
        raise RuntimeError("v3 broke")

    monkeypatch.setattr(forecast_v3, "apply", boom)
    pipeline.shadow_forecast(ctx, {}, 0.0, model="v3", store=store)
    assert ctx.fc_points_shadow is None and "v3 broke" in ctx.health["forecast_shadow"]["error"]
    pipeline.learn_shadow(ctx, store, [])
    assert "shadow" not in ctx.forecast_card


def test_the_readers_take_the_model_column():
    rows = [{"item": i, "label": "+1d", "h_days": 1.0, "made": f"2026-12-{1 + i % 8:02d}T11:00:00+00:00",
             "log_err": 0.01 * (i % 3 - 1), "naive_err": 0.05, "covered": True, "model": "v2"} for i in range(80)]
    rows += [dict(r, model=None) for r in rows[:5]] + [{k: v for k, v in r.items() if k != "model"} for r in rows[:5]]
    card = scorecard(rows)
    assert card["rows"] and card["rows"][0]["label"] == "+1d"


def _pair_rows(model_err, days=6, items=30, seed=1):
    rng = np.random.default_rng(seed)
    live, sh = [], []
    for d in range(days):
        made = f"2026-12-{d + 1:02d}T11:00:00+00:00"
        for i in range(items):
            for lab, h in (("+1d", 1.0), ("+3d", 3.0)):
                actual = 100 * float(np.exp(rng.normal(0, 0.1)))
                base = {"item": i, "label": lab, "h_days": h, "made": made, "actual": round(actual), "log_err": 0.0}
                live.append(dict(base, median=100, p10=70, p90=140))       # wide
                sh.append(dict(base, median=100, p10=100 * np.exp(-model_err), p90=100 * np.exp(model_err)))
    return live, sh


def test_shadow_report_reads_the_wis_ratio_and_coverage_by_horizon():
    live, sh = _pair_rows(0.13)          # the shadow's band fits the 0.1 log spread; live's is too wide
    rep = shadow_report(live, sh, market_day=MDAY, model="v3", reps=300)
    labels = [r["label"] for r in rep["rows"]]
    assert labels == ["+1d", "+3d", "all"] and rep["n"] == 6 * 30 * 2 and rep["days"] == 6
    for r in rep["rows"]:
        assert r["wis_ratio"] < 1 and r["wis_ratio_range"][0] <= r["wis_ratio"] <= r["wis_ratio_range"][1]
        assert r["covered"] > r["shadow_covered"] > 0.6 and len(r["covered_range"]) == 2
        assert r["shadow_wis"] == pytest.approx(r["wis"] * r["wis_ratio"], rel=1e-3)
    txt = shadow_report_text(rep)
    assert "live vs shadow v3" in txt and "+3d" in txt
    # unpaired rows are left out; no pairs, no rows
    assert shadow_report(live, [], market_day=MDAY)["rows"] == []
    assert "no paired" in shadow_report_text(shadow_report([], sh))


def test_the_shadow_report_command(tmp_path, monkeypatch, capsys):
    from wowgold.cli import main
    from wowgold.store import Store
    monkeypatch.setenv("WOWGOLD_DATA", str(tmp_path / "data"))
    monkeypatch.setenv("WOWGOLD_CACHE", str(tmp_path / "cache"))
    store = Store(tmp_path / "data", tmp_path / "cache")
    live, sh = _pair_rows(0.13)
    now = pd.Timestamp.now(tz="UTC")
    for r in live + sh:                           # recent targets, so the default 28 days read them
        r["target"] = (now - pd.Timedelta(days=1)).isoformat()
    store.append_scores(live)
    store.append_monthly("learn/scores_v3", sh, "target")
    assert main(["forecast", "shadow-report", "--model", "v3"]) == 0
    assert "live vs shadow v3" in capsys.readouterr().out


# ------------------------------------------------------------------------------------------------ the whole run
def _selftest(monkeypatch, shadow, fail_v3=False, model=None):
    """One selftest with the learn step (logging and scoring) and forecast.shadow = `shadow` (None: settings.yaml as
    it is). Returns (the kept output directory, the context)."""
    from wowgold import forecast_v3
    from wowgold.config import Settings
    from wowgold.selftest import main

    real_load, real_analyze = Settings.load, pipeline.analyze
    seen = {}

    def load(*a, **k):
        st = real_load(*a, **k)
        if shadow is not None:
            st.raw.setdefault("forecast", {})["shadow"] = shadow
        if model is not None:
            st.raw.setdefault("forecast", {})["model"] = model
        return st

    def analyze(ctx):
        real_analyze(ctx)
        pipeline.learn(ctx)
        seen["ctx"] = ctx

    with monkeypatch.context() as m:
        m.setattr(Settings, "load", staticmethod(load))
        m.setattr(pipeline, "analyze", analyze)
        if fail_v3:
            m.setattr(forecast_v3, "apply", lambda *a, **k: (_ for _ in ()).throw(RuntimeError("v3 down")))
        for k in ("WOWGOLD_DATA", "WOWGOLD_CACHE", "WOWGOLD_SITE_OUT"):
            m.delenv(k, raising=False)
        m.setenv("WOWGOLD_KEEP_SELFTEST", "1")
        assert main() == 0
    ctx = seen["ctx"]
    return Path(ctx.store.root).parent, ctx


# wall-clock fields: the step timings (summary.json) and the inventory's write time differ between any two runs
_CLOCK = {"seconds", "updated", "forecast_seconds"}   # forecast_seconds: the shopping step's timing (flaky at 0.01 vs 0.02)


def _content(root: Path) -> dict:
    import json
    out = {}
    for p in sorted(root.rglob("*")):
        rel = p.relative_to(root).as_posix()
        if not p.is_file() or rel.startswith("cache/"):
            continue
        b = gzip.decompress(p.read_bytes()) if p.suffix == ".gz" else p.read_bytes()   # the gzip header has a time
        if rel in ("site/data/summary.json", "data/ledger/inventory.json"):
            def strip(x):
                if isinstance(x, dict):
                    return {k: strip(v) for k, v in x.items() if k not in _CLOCK}
                return [strip(v) for v in x] if isinstance(x, list) else x
            b = json.dumps(strip(json.loads(b)), sort_keys=True).encode()
        out[rel] = b
    return out


def test_the_default_changes_no_byte_and_a_v3_shadow_only_adds_its_own(monkeypatch):
    """A shadow that names the live engine (v2 live, shadow v2, as settings.yaml was before Dec 14) writes exactly what shadow off
    writes; `forecast.shadow: v3` adds its own log and state files and the scorecard's shadow line, and changes no
    live byte; a v3 that raises inside the whole run leaves no step error and the same live files."""
    runs = {}
    try:
        for name, shadow, fail in (("default", "v2", False), ("off", False, False), ("v3", "v3", False),
                                   ("v3_down", "v3", True)):
            runs[name] = _selftest(monkeypatch, shadow, fail, model="v2")     # the shadow beside a live v2
        content = {k: _content(root) for k, (root, _) in runs.items()}
        d, off, v3, down = content["default"], content["off"], content["v3"], content["v3_down"]
        assert runs["default"][1].fc_shadow_model is None and "forecast_shadow" not in runs["default"][1].health
        assert d == off
        live = [r for r in runs["default"][1].store.read_jsonl(
            next(iter(sorted(f for f in d if f.startswith("data/learn/forecasts/")))).removeprefix("data/"))]
        assert live and {r["model"] for r in live} == {"v2"}
        assert set(v3) - set(d) == {f for f in v3 if "forecasts_v3/" in f or f.endswith("_v3.json")} != set()
        assert set(d) <= set(v3)
        changed = {f for f in d if d[f] != v3[f]}
        assert changed <= {"site/data/research.json", "site/data/summary.json"}, changed    # the scorecard + health
        assert runs["v3"][1].health["forecast_shadow"]["points"] > 0
        assert "v3 down" in runs["v3_down"][1].health["forecast_shadow"]["error"]
        assert not runs["v3_down"][1].health["errors"]
        assert {f: down[f] for f in d if f not in changed} == {f: d[f] for f in d if f not in changed}
    finally:
        for root, _ in runs.values():
            shutil.rmtree(root, ignore_errors=True)


def test_the_shadow_report_resamples_blocks_of_neighbouring_days():
    from wowgold.forecast import block_weights, shadow_block_days
    rng = np.random.default_rng(0)
    w = block_weights(10, 3, 500, rng)
    assert w.shape == (500, 10) and (w.sum(axis=1) == 10).all()
    assert shadow_block_days(1.0, 20) == 3 and shadow_block_days(7.0, 20) == 7 and shadow_block_days(30.0, 20) == 10
    assert shadow_block_days(1.0, 4) == 2 and shadow_block_days(1.0, 2) == 1
    # a shadow better on the first days and no better later (the days run together): blocks read a wider range
    live, sh = [], []
    for d in range(16):
        made = f"2026-12-{d + 1:02d}T11:00:00+00:00"
        e = 0.13 if d < 8 else 0.4
        for i in range(30):
            actual = round(100 * float(np.exp(rng.normal(0, 0.1))))
            base = {"item": i, "label": "+1d", "h_days": 1.0, "made": made, "actual": actual, "log_err": 0.0}
            live.append(dict(base, median=100, p10=70, p90=140))
            sh.append(dict(base, median=100, p10=100 * np.exp(-e), p90=100 * np.exp(e)))
    iid = shadow_report(live, sh, market_day=MDAY, reps=2000, block_min=1)["rows"][0]
    blk = shadow_report(live, sh, market_day=MDAY, reps=2000)["rows"][0]
    assert iid["block_days"] == 1 and blk["block_days"] == 3 and iid["wis_ratio"] == blk["wis_ratio"]
    wi = iid["wis_ratio_range"][1] - iid["wis_ratio_range"][0]
    wb = blk["wis_ratio_range"][1] - blk["wis_ratio_range"][0]
    assert wb > 1.3 * wi


# ------------------------------------------------------------------------------------------------ v3 as the live engine
def test_a_live_v3_logs_its_columns_and_keeps_v2_as_the_shadow(monkeypatch):
    """forecast.model v3 (research/studies/2027-01-02-forecast-v3-live.md): the whole run with no step error, the
    live log's rows carry the engine's name and v3's columns (its calibration reads them back once scored), and v2
    runs as the shadow in its own namespace."""
    root, ctx = _selftest(monkeypatch, "v2", model="v3")
    try:
        assert not ctx.health["errors"]
        assert ctx.fc_call["model"] == "v3" and "calibration_rows" in ctx.health["forecast_v3"]
        live = [r for f in sorted((Path(ctx.store.root) / "learn" / "forecasts").glob("*.jsonl"))
                for r in ctx.store.read_jsonl(f.relative_to(ctx.store.root).as_posix())]
        assert live and {r["model"] for r in live} == {"v3"} and all(r.get("scale") for r in live)
        assert ctx.fc_shadow_model == "v2" and ctx.health["forecast_shadow"]["points"] > 0
        assert (Path(ctx.store.root) / "learn" / "forecasts_v2").exists()
        assert ctx.forecast_card["edge"]["model"] == "v3"
    finally:
        shutil.rmtree(root, ignore_errors=True)


def test_live_v3_scores_keep_its_columns_and_its_record_reads_the_shadow_days(tmp_path):
    ctx, store = _ctx(tmp_path)
    _, pts = forecast_items(ctx.view, ctx.hourly, ctx.calendar, ctx.priors, NOW, pipeline.LAUNCH, model="v3")
    log_forecasts(store, pts, NOW, {1, 2}, market_day=MDAY, model="v3")
    later = NOW + timedelta(days=2)
    ctx2, _ = _ctx(tmp_path, now=later, hourly=_hourly(later, hours=120))
    score_forecasts(store, ctx2.hourly, later, market_day=MDAY)
    sc = store.read_scores(months=2)
    assert sc and {r["model"] for r in sc} == {"v3"} and set(V3_SCORE_FIELDS) <= set(sc[0])
    # the shadow's older rows join the live ones, each item, horizon and time made once
    old = [dict(r, made="2026-12-01T11:00:00+00:00") for r in sc] + [dict(sc[0])]
    store.append_monthly("learn/scores_v3", old, "target")
    rows = pipeline.v3_rows(store)
    keys = [(r["item"], r["label"], r["made"]) for r in rows]
    assert len(keys) == len(set(keys)) == 2 * len(sc)
    cal = pipeline.v3_calibration(store, later + timedelta(hours=1), health := {})
    assert health["forecast_v3"]["calibration_rows"] == cal.n > 0
