"""The card factory (src/wowgold/factory.py; research/predictions/factory.yaml; README rule 16): deterministic cards
from a rule fixed before the data, frozen through `predictions.freeze`, and a rule that cannot change under a month
that has cards."""
import math
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

import pytest
import yaml

from test_predictions import make_store
from wowgold import factory as fa
from wowgold import hold_sell as HS
from wowgold import predictions as pr

REPO = Path(__file__).resolve().parents[1]
DAYS = [(date(2026, 11, 16) + timedelta(days=i)).isoformat() for i in range(35)]   # Nov 16 to Dec 20


def lift(day, item):
    """Mooncloth falls 2% a day (SELL DAILY), Felcloth rises 1% a day (HOLD), Runecloth stays (NO EDGE)."""
    k = (date.fromisoformat(day) - date(2026, 11, 16)).days
    return {14342: -0.02 * k, 14256: 0.01 * k}.get(item, 0.0)


def rule_file(path: Path, **over) -> Path:
    r = yaml.safe_load((REPO / "research" / "predictions" / "factory.yaml").read_text(encoding="utf-8"))
    r["goods"] = ["Mooncloth", "Felcloth", "Runecloth"]
    r.update(over)
    path.write_text(yaml.safe_dump(r, sort_keys=False), encoding="utf-8")
    return path


def store_at(root: Path, after=None):
    """Seven houses of daily rows; `after(day, item)` adds a change on days after the Dec 14 base only."""
    f = lift if after is None else (lambda d, i: lift(d, i) + (after(d, i) if d > "2026-12-14" else 0.0))
    return make_store(root, DAYS, houses=tuple(HS.HOUSES), lift=f)


def _utc(s):
    return datetime.fromisoformat(s).replace(tzinfo=timezone.utc)


def run(tmp: Path, store, now="2026-12-15T12:00", month="2026-12", rule=None):
    pdir = tmp / "pred"
    pdir.mkdir(parents=True, exist_ok=True)
    rp = rule or rule_file(pdir / "factory.yaml")
    return fa.run(month, pdir, store, _utc(now), REPO, tmp / "config", rp), pdir


def test_the_committed_rule_is_sound_and_its_grid_keeps_each_week_to_itself():
    rule, h = fa.load_rule(REPO / "research" / "predictions" / "factory.yaml")
    # what he gathers: the herbs left on Dec 14, 2026 (Herbalism dropped for Enchanting), before any factory card
    kept, _ = HS.goods_for(["Skinning", "Fishing"])
    assert len(h) == 64 and rule["goods"] == [g for v in kept.values() for g in v]
    starts = fa.periods(rule, "2027-01")
    assert [d.isoformat() for d in starts] == ["2027-01-04", "2027-01-11", "2027-01-18", "2027-01-25"]
    spans = [(fa.windows(rule, d)["base"][0], fa.windows(rule, d)["target"][1]) for d in starts]
    assert all(a[1] < b[0] for a, b in zip(spans, spans[1:]))          # no market day in two periods
    w = fa.windows(rule, starts[0])
    assert w["deadline"] == _utc("2027-01-06T22:00") and w["horizon"] == 5 and w["score_on"] == "2027-01-12"
    # the freeze window passes the hand cards' lead rule: at the deadline the lead is half the horizon
    assert (pr.day_start(w["target"][0]) - w["deadline"]).total_seconds() / 86400 >= w["horizon"] / 2


def test_factory_writes_and_freezes_one_card_per_call(tmp_path):
    rep, pdir = run(tmp_path, store_at(tmp_path / "ds"))
    p = {x["period"]: x for x in rep["periods"]}
    assert p["2026-12-07"]["status"].startswith("missed")
    assert p["2026-12-21"]["status"].startswith("waiting")
    open_ = p["2026-12-14"]
    assert open_["read"] == {"Mooncloth": HS.SELL_DAILY, "Felcloth": HS.HOLD, "Runecloth": HS.NO_EDGE}
    assert open_["frozen"] == ["F2026-12-14-mooncloth", "F2026-12-14-felcloth"] and not open_["refused"]
    mdir = pdir / "factory" / "2026-12"
    c = pr.load_card(mdir / "F2026-12-14-mooncloth.yaml")
    assert c["source"] == "factory" and c["frozen"]["base"]["Mooncloth"]
    assert c["forecast"]["q50"] == pytest.approx(max(-0.3, c["factory"]["drift_week"] * 5 / 7), abs=1e-4)
    assert c["factory"]["drift_week"] == pytest.approx(-0.14, abs=0.01)
    assert pr.validate(c) == []
    assert (mdir / "rule.yaml").read_bytes() == (pdir / "factory.yaml").read_bytes()
    assert len((mdir / "freeze.sha256").read_text(encoding="utf-8").splitlines()) == 2
    log = (mdir / "LOG.md").read_text(encoding="utf-8")
    assert "factory period 2026-12-14: rule" in log and "freeze F2026-12-14-felcloth" in log
    # the hand cards' directory is untouched: no factory card in its freeze.sha256 or LOG.md
    assert not (pdir / "freeze.sha256").exists() and not (pdir / "LOG.md").exists()


def test_factory_is_deterministic_and_reads_nothing_after_the_base_day(tmp_path):
    """The same data and rule give the same files byte for byte; data that differ only after the base day give the
    same cards (the frozen block's time and commit are the run's)."""
    a, pa = run(tmp_path / "a", store_at(tmp_path / "a" / "ds"))
    b, pb = run(tmp_path / "b", store_at(tmp_path / "b" / "ds"))
    c, pc = run(tmp_path / "c", store_at(tmp_path / "c" / "ds", after=lambda d, i: 0.4))
    files = sorted(p.name for p in (pa / "factory" / "2026-12").iterdir())
    assert files == sorted(p.name for p in (pb / "factory" / "2026-12").iterdir())
    for name in files:
        x = (pa / "factory" / "2026-12" / name).read_bytes()
        assert x == (pb / "factory" / "2026-12" / name).read_bytes()
        if name.startswith("F"):
            assert fa._before_frozen(x.decode("utf-8")) == \
                fa._before_frozen((pc / "factory" / "2026-12" / name).read_text(encoding="utf-8"))
    # cards built twice from one store are equal, and the rule's hash is in every one
    rule, h = fa.load_rule(pa / "factory.yaml")
    store = store_at(tmp_path / "d" / "ds")
    one = fa.build(rule, h, date(2026, 12, 14), store, tmp_path / "config")
    assert one == fa.build(rule, h, date(2026, 12, 14), store, tmp_path / "config")
    assert all(x["factory"]["rule_sha256"] == h for x in one[0])


def test_factory_runs_again_without_freezing_twice(tmp_path):
    store = store_at(tmp_path / "ds")
    run(tmp_path, store)
    rep, pdir = run(tmp_path, store, now="2026-12-16T09:00")
    mdir = pdir / "factory" / "2026-12"
    assert len((mdir / "freeze.sha256").read_text(encoding="utf-8").splitlines()) == 2
    assert {x["period"]: x for x in rep["periods"]}["2026-12-14"]["frozen"] == \
        ["F2026-12-14-mooncloth", "F2026-12-14-felcloth"]
    assert (mdir / "LOG.md").read_text(encoding="utf-8").count("factory period 2026-12-14:") == 1
    # after the deadline the period reads closed, and a period that never ran is logged as missed once
    rep, _ = run(tmp_path, store, now="2026-12-17T12:00")
    p = {x["period"]: x for x in rep["periods"]}
    assert p["2026-12-14"]["status"] == "closed: 2 card(s)"
    assert (mdir / "LOG.md").read_text(encoding="utf-8").count("factory period 2026-12-07: missed") == 1


def test_factory_refuses_to_change_a_months_rule_once_its_cards_exist(tmp_path):
    store = store_at(tmp_path / "ds")
    _, pdir = run(tmp_path, store)
    changed = rule_file(pdir / "factory.yaml", forecast={**fa.load_rule(pdir / "factory.yaml")[0]["forecast"],
                                                          "cap": 0.2})
    with pytest.raises(pr.CardError, match="the rule of 2026-12 is fixed"):
        fa.run("2026-12", pdir, store, _utc("2026-12-16T09:00"), REPO, tmp_path / "config", changed)
    assert len((pdir / "factory" / "2026-12" / "freeze.sha256").read_text(encoding="utf-8").splitlines()) == 2
    # a month with no cards yet takes the new rule (and fixes it in turn)
    rep = fa.run("2027-01", pdir, store, _utc("2026-12-16T09:00"), REPO, tmp_path / "config", changed)
    assert all(x["status"].startswith("waiting") for x in rep["periods"])
    # line ends do not change a rule: a CRLF copy of the same rule is the same rule
    crlf = pdir / "factory_crlf.yaml"
    crlf.write_bytes((pdir / "factory" / "2026-12" / "rule.yaml").read_bytes().replace(b"\n", b"\r\n"))
    fa.run("2026-12", pdir, store, _utc("2026-12-16T09:00"), REPO, tmp_path / "config", crlf)


def test_factory_waits_for_the_data_and_refuses_a_bad_rule(tmp_path):
    short = make_store(tmp_path / "short", DAYS[:27], houses=tuple(HS.HOUSES), lift=lift)   # ends Dec 12
    rep, pdir = run(tmp_path, short)
    assert {x["period"]: x for x in rep["periods"]}["2026-12-14"]["status"].startswith("waiting: the data")
    assert not (pdir / "factory" / "2026-12").exists()
    bad = rule_file(tmp_path / "bad.yaml", grid={"anchor": "2026-12-07", "period_days": 7, "base": [0, 0],
                                                  "target": [5, 8], "freeze_hours": 60, "score_after": 2})
    with pytest.raises(pr.CardError, match="span stays inside the period"):
        fa.load_rule(bad)
    with pytest.raises(pr.CardError, match="YYYY-MM"):
        fa.run("2026-1", pdir, short, _utc("2026-12-15T12:00"), REPO, tmp_path / "config", rule_file(pdir / "r.yaml"))


def test_factory_cards_score_and_enter_only_the_v3_record(tmp_path):
    store = store_at(tmp_path / "ds")
    _, pdir = run(tmp_path, store)
    mdir = pdir / "factory" / "2026-12"
    res = pr.score("F2026-12-14-mooncloth", mdir, store, _utc("2026-12-22T12:00"))
    assert res["source"] == "factory" and res["span"] == ["2026-12-14", "2026-12-20"]
    assert res["verdict"] in ("BEAT", "TIE", "LOST") and math.isfinite(res["scores"]["no_change"])
    s = pr.summary(pdir)
    assert s["factory"] == {"frozen": 2, "scored": 1}
    assert s["cards"] == 0                       # v1, the default: the record is the hand-written cards'
    r = pr.record([res], "v3")
    assert r["cards"] == 0 and r["tracks"]["factory"]["cards"] == 1
    assert r["tracks"]["factory"]["clusters"]["k"] == 1


def test_cli_factory_reports_and_refuses(tmp_path, monkeypatch, capsys):
    from wowgold import cli
    store_at(tmp_path / "ds")
    monkeypatch.setenv("WOWGOLD_DATA", str(tmp_path / "ds"))
    monkeypatch.setenv("WOWGOLD_CACHE", str(tmp_path / "cache"))
    pdir = tmp_path / "pred"
    pdir.mkdir()
    rule_file(pdir / "factory.yaml")
    assert cli.main(["predict", "--dir", str(pdir), "factory", "--month", "2027-01"]) == 0
    out = capsys.readouterr().out
    assert out.startswith("factory 2027-01 (rule ") and "2027-01-04: base 2027-01-04..2027-01-04" in out
    assert cli.main(["predict", "--dir", str(pdir), "factory", "--month", "11-2026"]) == 2
    assert "refused: month" in capsys.readouterr().out
