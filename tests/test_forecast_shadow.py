"""forecast.shadow: v2 runs beside the live legacy model, logged and scored under its own paths only."""

from datetime import datetime, timedelta, timezone
from types import SimpleNamespace

import numpy as np
import pandas as pd
import pytest

from wowgold import pipeline
from wowgold.calendar import Calendar
from wowgold.forecast import Priors, forecast_items, log_forecasts, score_forecasts, shadow_scorecard
from wowgold.store import Store

NOW = datetime(2026, 12, 2, 15, tzinfo=timezone.utc)


def MDAY(t):        # like Settings.market_day: wants a datetime, not a string
    assert t.tzinfo is not None
    return (pd.Timestamp(t) - pd.Timedelta(hours=10)).strftime("%Y-%m-%d")


def _hourly(now: datetime, hours: int = 96) -> pd.DataFrame:
    rng = np.random.default_rng(3)
    rows = []
    for item, base in ((1, 100.0), (2, 2000.0)):
        for k in range(hours):
            p = base * float(np.exp(rng.normal(0, 0.05)))
            rows.append({"ts": pd.Timestamp(now) - pd.Timedelta(hours=hours - k), "item": item, "mkt": p, "min": p,
                         "qty": 10, "n": 2})
    return pd.DataFrame(rows)


def _ctx(tmp_path, now=NOW, hourly=None):
    view = pd.DataFrame([dict(mkt=100.0, min=100.0, tags=[], vol_daily=0.10, hours=200.0, data_quality="good"),
                         dict(mkt=2000.0, min=2000.0, tags=[], vol_daily=0.10, hours=200.0, data_quality="good")],
                        index=[1, 2])
    store = Store(tmp_path / "d", tmp_path / "c")
    settings = SimpleNamespace(market_day=MDAY)
    universe = SimpleNamespace(ids=lambda: [1, 2])
    ctx = SimpleNamespace(view=view, hourly=_hourly(now) if hourly is None else hourly, calendar=Calendar([], []),
                          priors=Priors({}), now=now, health={"steps": {}, "errors": []}, fc_points_shadow=None,
                          settings=settings, universe=universe, best=[], wild=[], daily=None, forecast_card={})
    return ctx, store


def _files(root):
    return sorted(str(p.relative_to(root)) for p in root.rglob("*") if p.is_file())


def test_the_live_model_is_v3_with_a_v2_shadow_and_is_checked():
    from pathlib import Path

    from wowgold.config import load_yaml
    from wowgold.configcheck import settings_errors

    raw = load_yaml(Path(__file__).resolve().parents[1] / "config" / "settings.yaml", {})
    # v2 live Dec 2, 2026 - Jan 2, 2027 (v3 its shadow from Dec 14); v3 live from Jan 2 on his card, v2 its shadow
    assert raw["forecast"]["model"] == "v3" and raw["forecast"]["shadow"] == "v2"
    assert raw["forecast"]["scorecard_fallback"] == "harms"
    assert not settings_errors(raw)
    assert not settings_errors({"forecast": {"shadow": False}})          # YAML reads a bare off as false
    assert not settings_errors({"forecast": {"shadow": "v3"}}) and not settings_errors({"forecast": {"shadow": "legacy"}})
    assert len(settings_errors({"forecast": {"shadow": "v4"}})) == 1


def test_namespace_defaults_keep_the_live_paths(tmp_path):
    """ns="" writes exactly what the functions wrote before; "_v2" writes only under its own names."""
    ctx, store = _ctx(tmp_path)
    _, pts = forecast_items(ctx.view, ctx.hourly, ctx.calendar, ctx.priors, NOW, NOW - timedelta(days=28))
    assert log_forecasts(store, pts, NOW, market_day=MDAY) > 0
    assert _files(store.root) == ["learn/forecasts/2026-12.jsonl", "state/forecast_log_day.json"]
    before = {f: (store.root / f).read_bytes() for f in _files(store.root)}
    assert log_forecasts(store, pts, NOW, market_day=MDAY, ns="_v2") > 0
    assert {f: (store.root / f).read_bytes() for f in before} == before
    assert set(_files(store.root)) - set(before) == {"learn/forecasts_v2/2026-12.jsonl", "state/forecast_log_day_v2.json"}


def test_shadow_off_runs_nothing(tmp_path, monkeypatch):
    ctx, store = _ctx(tmp_path)
    called = []
    monkeypatch.setattr(pipeline, "forecast_items", lambda *a, **k: called.append(1))
    pipeline.learn_shadow(ctx, store, [])                 # no shadow points: nothing logged, scored or shown
    assert not called and _files(tmp_path) == [] and ctx.forecast_card == {} and "forecast_shadow" not in ctx.health


def test_shadow_on_logs_and_scores_v2_and_leaves_the_live_log_alone(tmp_path):
    ctx, store = _ctx(tmp_path)
    _, live = forecast_items(ctx.view, ctx.hourly, ctx.calendar, ctx.priors, NOW, pipeline.LAUNCH)
    log_forecasts(store, live, NOW, {1, 2}, market_day=MDAY)
    live_before = {f: (store.root / f).read_bytes() for f in _files(store.root)}
    pipeline.shadow_forecast(ctx, {}, 0.0)
    assert ctx.health["forecast_shadow"]["points"] > 0 and "error" not in ctx.health["forecast_shadow"]
    pipeline.learn_shadow(ctx, store, [])
    assert {f: (store.root / f).read_bytes() for f in live_before} == live_before
    v2 = store.read_jsonl("learn/forecasts_v2/2026-12.jsonl")
    assert v2 and {r["label"] for r in v2} == {r["label"] for r in store.read_jsonl("learn/forecasts/2026-12.jsonl")}
    n = len(v2)
    pipeline.learn_shadow(ctx, store, [])                 # once per market day
    assert len(store.read_jsonl("learn/forecasts_v2/2026-12.jsonl")) == n

    # two days later the +1d targets have actuals: both logs are scored, each into its own files
    later = NOW + timedelta(days=2)
    ctx2, _ = _ctx(tmp_path, now=later, hourly=_hourly(later, hours=96))
    ctx2.fc_points_shadow = ctx.fc_points_shadow
    sc = score_forecasts(store, ctx2.hourly, later, market_day=MDAY)
    assert len(sc) > 0
    recent = store.read_scores(months=2)
    pipeline.learn_shadow(ctx2, store, recent)
    assert ctx2.health["forecast_shadow"]["scored"] > 0
    assert store.read_json("state/scored_until_v2.json")["until"]
    assert len(store.read_monthly("learn/scores_v2", 2)) == ctx2.health["forecast_shadow"]["scored"]
    assert len(store.read_scores(months=2)) == len(recent)            # the live scores are not touched
    rows = ctx2.forecast_card["shadow"]["rows"]
    assert rows and rows[0]["label"] == "+1d" and rows[0]["n"] == 2
    assert {"miss", "shadow_miss", "covered", "shadow_covered", "shadow_skill"} <= set(rows[0])


def test_a_failing_shadow_never_breaks_the_run(tmp_path, monkeypatch):
    ctx, store = _ctx(tmp_path)

    def boom(*a, **k):
        raise ValueError("v2 broke")

    monkeypatch.setattr(pipeline, "forecast_items", boom)
    pipeline.shadow_forecast(ctx, {}, 0.0)
    assert ctx.fc_points_shadow is None and "v2 broke" in ctx.health["forecast_shadow"]["error"]
    ctx.fc_points_shadow = pd.DataFrame([{"item": 1, "label": "+1d"}])   # malformed points: logging fails
    monkeypatch.setattr(pipeline, "log_forecasts", boom)
    pipeline.learn_shadow(ctx, store, [])
    assert "v2 broke" in ctx.health["forecast_shadow"]["error"] and "shadow" not in ctx.forecast_card


def test_the_selftest_survives_a_failing_v2(monkeypatch):
    """A v2 that raises inside the whole analysis: no step error, the live forecast stands."""
    from wowgold.config import Settings

    real_load = Settings.load

    def load(*a, **k):
        st = real_load(*a, **k)
        st.raw.setdefault("forecast", {})["model"] = "legacy"       # the shadow only runs beside legacy
        st.raw["forecast"]["shadow"] = "v2"                        # the v2 shadow is the one this test breaks
        return st

    monkeypatch.setattr(Settings, "load", staticmethod(load))
    real = pipeline.forecast_items
    seen = {}

    def fi(*a, **k):
        if k.get("model") == "v2":
            raise RuntimeError("shadow down")
        return real(*a, **k)

    real_analyze = pipeline.analyze

    def analyze(ctx):
        real_analyze(ctx)
        seen["health"] = ctx.health

    monkeypatch.setattr(pipeline, "forecast_items", fi)
    monkeypatch.setattr(pipeline, "analyze", analyze)
    for k in ("WOWGOLD_DATA", "WOWGOLD_CACHE", "WOWGOLD_SITE_OUT", "WOWGOLD_KEEP_SELFTEST"):
        monkeypatch.delenv(k, raising=False)          # main() sets them; monkeypatch puts them back
    from wowgold.selftest import main
    assert main() == 0
    assert "shadow down" in seen["health"]["forecast_shadow"]["error"]


def test_shadow_scorecard_pairs_on_item_label_and_made_day():
    def row(item, label, made, err, cov=True):
        return {"item": item, "label": label, "h_days": 1.0, "made": made, "log_err": err, "naive_err": 0.2, "covered": cov}

    live = [row(1, "+1d", "2026-12-01T12:00:00+00:00", 0.2), row(2, "+1d", "2026-12-01T12:00:00+00:00", 0.4),
            row(3, "+1d", "2026-12-01T12:00:00+00:00", 0.9)]                       # item 3 has no shadow: unpaired
    shadow = [row(1, "+1d", "2026-12-01T20:00:00+00:00", 0.1), row(2, "+1d", "2026-12-02T03:00:00+00:00", 0.2, False)]
    card = shadow_scorecard(live, shadow, market_day=MDAY)
    (r,) = card["rows"]
    assert r["n"] == 2 and card["n"] == 2 and r["days"] == 1
    assert r["shadow_skill"] == pytest.approx(1 - 0.15 / 0.3, abs=1e-3)
    assert r["covered"] == 1.0 and r["shadow_covered"] == 0.5
    assert shadow_scorecard(live, [], market_day=MDAY)["rows"] == []


def test_the_selftest_with_the_shadow_off_never_runs_v2(monkeypatch):
    """forecast.shadow off: the analysis runs the live model only, exactly as before the shadow existed."""
    from wowgold.config import Settings

    real_load, real_fi, real_analyze = Settings.load, pipeline.forecast_items, pipeline.analyze
    models, seen = [], {}

    def load(*a, **k):
        st = real_load(*a, **k)
        st.raw.setdefault("forecast", {})["shadow"] = False         # a bare `off` in YAML
        st.raw["forecast"]["model"] = "legacy"                      # the shadow only runs beside legacy
        return st

    def fi(*a, **k):
        models.append(k.get("model"))
        return real_fi(*a, **k)

    def analyze(ctx):
        real_analyze(ctx)
        seen["ctx"] = ctx

    monkeypatch.setattr(Settings, "load", staticmethod(load))
    monkeypatch.setattr(pipeline, "forecast_items", fi)
    monkeypatch.setattr(pipeline, "analyze", analyze)
    for k in ("WOWGOLD_DATA", "WOWGOLD_CACHE", "WOWGOLD_SITE_OUT", "WOWGOLD_KEEP_SELFTEST"):
        monkeypatch.delenv(k, raising=False)
    from wowgold.selftest import main
    assert main() == 0
    # The main call and, when the simulated market lists a shopping-list good, the shopping step's call: legacy only
    assert models and set(models) == {"legacy"} and seen["ctx"].fc_points_shadow is None
    assert "forecast_shadow" not in seen["ctx"].health
