"""The dashboard's data contract (site.py) and a headless smoke test of the page itself (site/app.js).

The smoke test needs Node with Playwright and Chromium; it is skipped where they are missing."""
from __future__ import annotations

import functools
import json
import re
import shutil
import subprocess
import threading
from datetime import datetime, timedelta, timezone
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import pandas as pd
import pytest

from wowgold import shopping, site

ROOT = Path(__file__).resolve().parents[1]
SITE = ROOT / "site"


def test_market_rows_carry_only_what_the_page_reads():
    rows = [
        {"item": 1, "name": "Runecloth", "quality": "COMMON", "tags": ["curated", "cloth"], "min": 2172.4, "mkt": 2300.0,
         "qty": 500.0, "n": 40, "sold_day_lo": 120.6, "sold_day_hi": 150, "turnover_day": 260000.2, "chg_24h": -0.0123456,
         "chg_7d": float("nan"), "band_pos": 0.4, "b10": 2000, "vendor_sell": 100, "d10": 3, "cost10": 9000,
         "best_label": "raids+2d", "best_median": 2500.7, "best_target": "2026-12-09T10:00:00+00:00",
         "exp_return_best": 0.0871, "drivers": "raids"},
        {"item": 2, "name": "item 2", "min": 1, "mkt": 1, "qty": 1},           # unnamed and worth nothing: dropped
        {"item": 3, "name": "Linen Cloth", "tags": ["curated"], "min": 10, "mkt": 12, "qty": 0},  # nothing listed: dropped
    ]
    out = site.compact_rows(rows)
    assert [r["item"] for r in out] == [1]
    r = out[0]
    assert set(r) <= set(site.MARKET_FIELDS)
    assert r["tags"] == ["cloth"] and r["best_target"] == "2026-12-09"
    assert r["min"] == 2172 and r["best_median"] == 2501 and isinstance(r["sold_day_lo"], int)
    assert r["chg_24h"] == -0.012 and "chg_7d" not in r                  # NaN is left out, floats rounded
    # every field the Market page and the item fallback read is still there
    js = (SITE / "app.js").read_text(encoding="utf-8")
    for k in ("min", "mkt", "qty", "chg_24h", "chg_7d", "sold_day_lo", "band_pos", "best_median", "best_target", "turnover_day"):
        assert k in site.MARKET_FIELDS and f"r.{k}" in js


def test_every_file_the_page_loads_is_written_by_the_pipeline():
    js = (SITE / "app.js").read_text(encoding="utf-8")
    asked = set(re.findall(r'load\("([a-z_]+)"\)', js))
    written = set(re.findall(r'd / "([a-z_]+)\.json"', (ROOT / "src" / "wowgold" / "pipeline.py").read_text(encoding="utf-8")))
    assert asked and asked <= written, asked - written
    assert "load(`items/" in js and 'd / "items"' in (ROOT / "src" / "wowgold" / "pipeline.py").read_text(encoding="utf-8")


def test_index_references_exist():
    html = (SITE / "index.html").read_text(encoding="utf-8")
    for ref in re.findall(r'(?:src|href)="([^"#:]+)"', html):
        assert (SITE / ref).exists(), ref
    # one script, no inline handlers: everything the page does is in app.js
    assert html.count("<script") == 1 and not re.search(r"\son[a-z]+=", html)


def test_write_json_cleans_numbers(tmp_path):
    import numpy as np
    p = tmp_path / "x.json"
    site.write_json(p, {"a": np.int64(3), "b": float("nan"), "c": float("inf"), "d": {1: np.float32(0.5)}})
    assert json.loads(p.read_text(encoding="utf-8")) == {"a": 3, "b": None, "c": None, "d": {"1": 0.5}}


# ---------------------------------------------------------------------------------------------- headless smoke test
def _playwright() -> bool:
    if not shutil.which("node"):
        return False
    try:
        return subprocess.run(["node", "-e", "require.resolve('playwright')"], capture_output=True, timeout=20).returncode == 0
    except (OSError, subprocess.SubprocessError):
        return False


def _iso(dt):
    return dt.isoformat(timespec="seconds")


# The paper record and the odds check as a run writes them (betting.paper_summary, wagers.odds_check): three wagers at
# their date, more of them before it, and an earlier model's cards kept apart.
PAPER_SUMMARY = {
    "count": 14, "old_rules": 2, "votes": 5, "vote_mean": 0.12, "vote_sd": 0.4, "filled": 9, "unfilled": 1, "waiting": 2,
    "void": 0, "early_hits": 3, "closed": 5, "hit_rate": 0.6, "avg_return_closed": 0.12, "median_return_closed": 0.2,
    "avg_return_open_mark": -0.04, "set_aside": {"closed": 2, "hits": 2, "avg_return": 0.9},
    "touched": {"n": 7, "sold_size": 6, "sure": 2},
    "by_kind": {
        "swing": {"count": 9, "old_rules": 2, "votes": 5, "vote_mean": 0.12, "vote_sd": 0.4, "filled": 6, "unfilled": 1,
                  "waiting": 0, "void": 0, "early_hits": 1, "closed": 5, "hit_rate": 0.6, "avg_return_closed": 0.12,
                  "median_return_closed": 0.2, "avg_return_open_mark": None},
        "event": {"count": 5, "old_rules": 0, "votes": 0, "vote_mean": None, "vote_sd": None, "filled": 3, "unfilled": 0,
                  "waiting": 2, "void": 0, "early_hits": 2, "closed": 0, "hit_rate": None, "avg_return_closed": None,
                  "median_return_closed": None, "avg_return_open_mark": -0.04}}}
ODDS_CHECK = {
    "graded": 3, "needed": 50, "weeks": 1, "weeks_needed": 4, "days": 1, "days_needed": 5, "verdict": "too early",
    "bins": [{"from": 0.0, "to": 0.2, "n": 3, "said": 0.0, "happened": 0.0, "low": 0.0, "high": 0.47}], "waiting": 83,
    "early_hits": 26, "clock": "hourly", "trades": 3, "said": 0.0, "happened": 0.0, "z": 0.0, "day_gap_mean": 0.0,
    "day_gap_range": None, "brier": 0.0, "brier_base": 0.0, "by_kind": {"wild-reset": {"n": 3, "said": 0.0, "happened": 0.0}},
    "once_bought": {"graded": 2, "said": 0.0, "happened": 0.0}, "size_sold": {"got_there": 0, "sold": 0},
    "earlier_model": {"clock": "daily", "graded": 87, "said": 0.116, "happened": 0.494, "waiting": 74, "early_hits": 43}}


def _shopping(today) -> dict:
    """A raid list as shopping.build makes it (the page reads the real shape): a line to wait for, one riding holds
    back, one that binds when picked up, one not on the house, a line with its own date, a watched line, and a score."""
    meta = {14047: {"name": "Runecloth"}, 2589: {"name": "Linen Cloth"}, 12662: {"name": "Demonic Rune", "binding": "ON_ACQUIRE"},
            14256: {"name": "Felcloth"}, 14342: {"name": "Mooncloth"}}
    view = pd.DataFrame.from_dict({14047: dict(min=1200, mkt=1250, d5=40, qty=900, min_med_24h=1200),
                                   2589: dict(min=10, mkt=12, d5=200, qty=900, min_med_24h=10),
                                   14342: dict(min=30000, mkt=31000, d5=3, qty=5, min_med_24h=29000)}, orient="index")
    path = {14047: lambda d: 1250 - 20 * d, 2589: lambda d: 12 + d}
    points = pd.DataFrame([{"item": i, "label": f"+{d}d", "median": f(d), "p10": 0.8 * f(d), "p90": 1.4 * f(d)}
                           for i, f in path.items() for d in range(1, 30)])
    line = {"group": "core", "need_by": None, "note": ""}
    lst = {"id": "raid", "name": "First raid week", "need_by": today + timedelta(days=12), "after": "riding40",
           "note": "Two nights.", "skip_over": shopping.SKIP_OVER, "lines": [
               {**line, "name": "Runecloth", "qty": 8}, {**line, "name": "Linen Cloth", "qty": 4, "group": "extra"},
               {**line, "name": "Demonic Rune", "qty": 2},
               {**line, "name": "Felcloth", "qty": 3, "group": "later", "need_by": today + timedelta(days=26), "note": "Later."},
               {**line, "name": "Mooncloth", "qty": None, "group": "watch"}]}
    built = shopping.build([lst], view, points, today.isoformat(), None, meta)
    days = [(today - timedelta(days=n)).isoformat() for n in (3, 0)]
    rows = [{"day": d, "list": "raid", "call": "wait", "lines": [{"item": 14047, "kit": True, "qty": 8, "each": e}]}
            for d, e in zip(days, (1300, 1200))]
    built["lists"][0]["score"] = shopping.score(rows, "raid")
    return built


def _fixture_site(dst: Path, stale: bool) -> None:
    """The real static files plus a small, hand-written data set: a plan with steps, two purchases of one card, a
    shopping list, an old snapshot when `stale`, a paper record with wagers at and before their date, and no
    crafting.json (a page whose file is missing must say so, not go blank)."""
    site.copy_static(SITE, dst)
    now = datetime.now(timezone.utc)
    asof = _iso(now - timedelta(hours=7 if stale else 0.5))
    d = dst / "data"
    buy = {"item": 14047, "name": "Runecloth", "qty": 5, "qty_bought": 5, "cost": 5000, "each": 1000.0, "wager": "swing:14047:x",
           "kind": "swing", "target": 1500, "by": (now + timedelta(days=3)).date().isoformat(), "terms": "linked",
           "open": True, "now": 1200, "value": 5700, "gain": 700, "breakeven": 1053}
    site.write_json(d / "plan.json", {
        "data_as_of": asof, "capital": {"play_money": {"paused": True}},
        "next10": {"steps": [{"kind": "sell", "title": "Post 2 items at the auction house", "minutes": 2, "gold": 98700,
                              "detail": "Runecloth x5, Linen Cloth x20."}]},
        "sell": [{"item": 14047, "name": "Runecloth", "qty": 5, "price": 1200, "why": "Sell now."}],
        "my_wagers": [buy, {**buy, "cost": 4000, "each": 800.0, "gain": 1700, "breakeven": 842}],
        "events": [{"name": "Raids unlock", "confidence": "confirmed", "start": (now + timedelta(days=4)).date().isoformat(), "in_days": 4}],
        "war_chest": {"odds_check": ODDS_CHECK},
        "shopping": _shopping(now.date()),
    })
    trade = {"kind": "swing", "item": 14047, "name": "Runecloth", "entry": 1000, "target": 1500, "qty": 5, "rules": 2,
             "filled_qty": 5, "sold_at_target": 5, "return": 0.42}
    site.write_json(d / "portfolio.json", {"paper_summary": PAPER_SUMMARY, "paper": [
        {**trade, "id": "swing:14047:a", "opened": _iso(now - timedelta(days=1)), "target_date": _iso(now + timedelta(days=3)),
         "status": "hit", "matured": False},                                              # hit early: not counted yet
        {**trade, "id": "swing:14047:b", "opened": _iso(now - timedelta(days=6)), "target_date": _iso(now - timedelta(days=2)),
         "status": "hit", "matured": True}]})
    site.write_json(d / "summary.json", {"data_as_of": asof, "data_source": "blizzard", "health": {}, "index": [], "setup": []})
    site.write_json(d / "market.json", {"data_as_of": asof, "data_source": "blizzard", "rows": site.compact_rows([
        {"item": 14047, "name": "Runecloth", "tags": ["cloth"], "min": 1200, "mkt": 1250, "qty": 900, "sold_day_lo": 300,
         "turnover_day": 375000, "chg_7d": -0.02}])})
    for name in ("calendar", "research", "lab", "reagents"):
        site.write_json(d / f"{name}.json", {})
    site.write_json(d / "coach.json", {
        "as_of": now.date().isoformat(), "price_day": now.date().isoformat(), "synced": None,
        "todo": [{"key": "coach:train:46", "kind": "train", "title": "Level 46: train your healing ranks",
                  "text": "**Do:** train Greater Heal 2 (1g 70s).\nCan wait: Smite 7."}],
        "calls": ["Rugged Leather falls 10%+ a week: sell it each day you log in."],
        "glance": [{"id": "gold", "label": "Gold", "value": "25.1g", "sub": "+9.3g a day this week"}],
        "sections": [
            {"id": "sell-or-hold", "title": "Sell or hold (house 114)", "group": "do",
             "md": "- **Sell each day you log in**: Rugged Leather 14s <img src=x onerror=alert(1)>.\n  (a note)"},
            {"id": "goals", "title": "Goals", "group": "goals", "md": "| income | no raid |\n|---|---|\n| 7-day | Mar 29 |"},
            {"id": "next-90-days", "title": "Next 90 days", "group": "more", "md": "- Dec 15: Feast of Winter Veil"}],
        "footnote": "Prices: daily median."})


@pytest.fixture
def served(tmp_path):
    servers = []

    def serve(stale=False):
        root = tmp_path / ("stale" if stale else "fresh")
        _fixture_site(root, stale)
        httpd = ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(_Quiet, directory=str(root)))
        threading.Thread(target=httpd.serve_forever, daemon=True).start()
        servers.append(httpd)
        return f"http://127.0.0.1:{httpd.server_address[1]}"
    yield serve
    for s in servers:
        s.shutdown()


class _Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *a):  # noqa: D401
        pass


PAGES = ["coach", "coach/goals", "today", "bets", "holdings", "crafting", "market", "arena", "research", "calendar", "status", "item/14047",
         "shopping"]


@pytest.mark.skipif(not _playwright(), reason="Node Playwright not installed")
@pytest.mark.parametrize("stale", [False, True])
def test_every_page_renders_without_errors(served, stale):
    base = served(stale)
    res = subprocess.run(["node", str(ROOT / "tests" / "site_smoke.js"), base, ",".join(PAGES)],
                         capture_output=True, text=True, timeout=240, encoding="utf-8")
    if res.returncode == 2 and "Executable doesn't exist" in res.stderr:
        pytest.skip("Chromium for Playwright not installed")
    assert res.returncode == 0, res.stderr
    out = json.loads(res.stdout.strip().splitlines()[-1])
    for key, r in out.items():
        assert not r["errors"], (key, r["errors"])
        assert r["h1"].strip() and r["text"] > 40, (key, r)
        assert not r["sideways"], f"{key} scrolls sideways"
        assert r["stale"] is stale, (key, r)                       # the amber bar on every page, only when old
    assert out["phone:crafting"]["h1"] == "This page has no data yet"   # its file is missing: said, not blank
    # two purchases for one card read as one wager
    assert out["desk:bets"]["h1"].startswith("1 wager of yours open")
    assert out["phone:item/14047"]["h1"] == "Runecloth"              # no chart file: the market row stands in
    assert out["phone:shopping"]["h1"] == "Shopping lists"
    assert out["phone:coach"]["h1"] == "Coach: do next" == out["desk:coach/goals"]["h1"]
    for key in ("phone:today", "desk:today", "phone:shopping", "desk:shopping"):   # every number the list shows is a number
        assert not out[key]["bad"], (key, out[key]["bad"])
    assert not any(r["offline"] for r in out.values())               # online: no offline bar
    assert not any(r["bad"] for r in out.values()), {k: r["bad"] for k, r in out.items() if r["bad"]}


def _say(base: str, tmp_path: Path, cases: list) -> list[dict]:
    """What the page's own functions write for hand-made data (site_smoke.js --say)."""
    path = tmp_path / "cases.json"
    path.write_text(json.dumps(cases), encoding="utf-8")
    res = subprocess.run(["node", str(ROOT / "tests" / "site_smoke.js"), base, "--say", str(path)],
                         capture_output=True, text=True, timeout=240, encoding="utf-8")
    if res.returncode == 2 and "Executable doesn't exist" in res.stderr:
        pytest.skip("Chromium for Playwright not installed")
    assert res.returncode == 0, res.stderr
    out = json.loads(res.stdout.strip().splitlines()[-1])
    assert not out["errors"], out["errors"]
    return out["said"]


@pytest.mark.skipif(not _playwright(), reason="Node Playwright not installed")
def test_the_odds_line_reads_right_in_every_state(served, tmp_path):
    """A wager is graded on its date. The line says how many have reached it and what "too early" still waits for (it
    used to read "156 of 50 wagers graded so far over at least 4 weeks")."""
    graded = {"graded": 60, "needed": 50, "weeks": 5, "weeks_needed": 4, "days": 6, "days_needed": 5, "clock": "hourly",
              "said": 0.3, "happened": 0.58, "z": 4.79, "day_gap_mean": 0.006, "day_gap_range": [-0.27, 0.29], "bins": [],
              "waiting": 12, "early_hits": 0, "once_bought": {"graded": 50, "said": 0.4, "happened": 0.6},
              "size_sold": {"got_there": 30, "sold": 28}}
    before = {"graded": 156, "needed": 50, "weeks": 2, "weeks_needed": 4, "verdict": "too early", "said": 0.318,
              "happened": 0.699, "z": 13.52, "bins": []}                 # a wagers.json written before this change
    said = _say(served(False), tmp_path, [
        ["oddsCheck", ODDS_CHECK],
        ["oddsCheck", {"graded": 0, "needed": 50, "weeks": 0, "weeks_needed": 4, "verdict": "too early", "bins": [],
                       "waiting": 1, "early_hits": 1}],
        ["oddsCheck", {**graded, "verdict": "too early", "weeks": 2}],
        ["oddsCheck", {**graded, "verdict": "too early"}],
        ["oddsCheck", {**graded, "verdict": "honest so far", "happened": 0.32, "z": 0.4, "day_gap_mean": 0.02,
                       "day_gap_range": [-0.05, 0.09], "waiting": 0}],
        ["oddsCheck", {**graded, "verdict": "too optimistic", "said": 0.7, "happened": 0.3, "z": -6.8, "days": 4,
                       "day_gap_mean": -0.4, "day_gap_range": None}],
        ["oddsCheck", {**graded, "verdict": "too cautious", "happened": 0.7, "day_gap_mean": 0.4, "day_gap_range": [0.326, 0.474]}],
        ["oddsCheck", before],
        ["oddsCheck", None],
    ])
    forty = ' Then it shows whether "40% chance" really hits about 40% of the time.'
    assert said[0] == {"tag": "p", "summary": None, "text": (
        "Odds check: too early. 3 of the 50 wagers it needs have reached their date, and they must come from at least 4"
        " different weeks." + forty + " 83 more are before their date, 26 of them already at the target: they count on"
        " their date. The earlier model, which looked at the price once a day, is kept apart: its 87 wagers at their date"
        " said 12%, and 49% happened.")}
    assert said[1]["text"] == (
        "Odds check: too early. 0 of the 50 wagers it needs have reached their date, and they must come from at least 4"
        " different weeks." + forty + " 1 is before its date, already at the target: it counts on its date.")
    assert said[2]["summary"] == "Odds check: too early, the graded wagers come from too few weeks (60 graded)"
    assert "They opened in 2 weeks and it takes 4: one week's wagers rise and fall together." in said[2]["text"]
    assert said[3]["summary"] == "Odds check: too early to say, the days do not settle it yet (60 graded)"
    assert said[3]["text"] == (
        "60 wagers have reached their date. The cards said 30% on average; 58% happened. One vote per item and week, so a"
        " wager shown every day counts once. Counted one by one the cards look too cautious, but one day's wagers rise and"
        " fall together and the days do not settle it yet. Day by day the gap (happened minus said) averages +1 point over"
        " 6 days of wagers (90% range −27 to +29). Once bought: said 40%, happened 60%. Of 30 whose price got there, 28"
        " sold the whole size at the target. 12 more are before their date: they count on their date.")
    assert said[4]["summary"] == "Odds check: honest so far (60 graded)"
    assert "averages +2 points over 6 days of wagers (90% range −5 to +9)." in said[4]["text"]
    assert "look too" not in said[4]["text"] and "before their date" not in said[4]["text"]
    assert said[5]["summary"] == "Odds check: too optimistic: trust the chances less (60 graded)"
    assert "averages −40 points over 4 days of wagers; it takes 5 days to give a range." in said[5]["text"]
    assert said[6]["summary"] == "Odds check: too cautious: they hit more than they say (60 graded)"
    assert "averages +40 points over 6 days of wagers (90% range +33 to +47)." in said[6]["text"]
    assert said[7]["summary"] == "Odds check: too early, the graded wagers come from too few weeks (156 graded)"
    assert said[7]["text"].startswith("156 wagers have reached their date. The cards said 32% on average; 70% happened.")
    assert said[8] == {"text": None}
    for s in said[:8]:
        assert not re.search(r"undefined|NaN|null|\[object", (s["summary"] or "") + s["text"]), s


@pytest.mark.skipif(not _playwright(), reason="Node Playwright not installed")
def test_the_paper_record_says_what_it_counts(served, tmp_path):
    said = _say(served(False), tmp_path, [
        ["paperLede", {"count": 0}],
        ["paperLede", {"count": 306, "filled": 229, "waiting": 48, "unfilled": 13, "void": 6, "closed": 100, "hit_rate": 0.47,
                       "early_hits": 73, "set_aside": {"closed": 10, "hits": 10}}],
        ["paperLede", {"count": 12, "filled": 9, "waiting": 3, "unfilled": 0, "void": 0, "closed": 0, "hit_rate": None,
                       "early_hits": 4}],
        ["paperLede", {"count": 1, "filled": 1, "waiting": 0, "closed": 1, "hit_rate": 1.0, "early_hits": 1,
                       "set_aside": {"closed": 1, "hits": 1}}],
        ["paperLede", {"count": 5, "filled": 3, "waiting": 2, "closed": 0, "hit_rate": None}],     # a file from before
    ])
    assert [s["text"] for s in said] == [
        "Starts filling in after the first day of suggestions.",
        "306 suggestions tracked: 229 bought at their price, 48 waiting for it, 13 never got it, 6 void (crafts you couldn't"
        " make). 100 of the bought ones have reached their date: 47% hit the target. 73 more hit early and count on their"
        " date. 10 earlier results are set aside (below).",
        "12 suggestions tracked: 9 bought at their price, 3 waiting for it. None of the bought ones has reached its date yet."
        " 4 hit early and count on their date.",
        "1 suggestion tracked: 1 bought at their price, 0 waiting for it. 1 of the bought ones has reached its date: 100% hit"
        " the target (too few to tell). 1 more hit early and counts on its date. 1 earlier result is set aside (below).",
        "5 suggestions tracked: 3 bought at their price, 2 waiting for it. None of the bought ones has reached its date yet.",
    ]


# ---------------------------------------------------------------------------------------------- offline (site/sw.js)
def test_copy_static_names_the_shell_cache_after_its_files(tmp_path):
    src = tmp_path / "src"
    shutil.copytree(SITE, src)
    site.copy_static(src, tmp_path / "a")
    v1 = re.search(r'const VERSION = "([0-9a-f]{12})";', (tmp_path / "a" / "sw.js").read_text(encoding="utf-8"))
    assert v1, "the deployed worker carries the shell's hash"
    assert site.SW_VERSION_LINE in (src / "sw.js").read_text(encoding="utf-8")           # the source keeps its placeholder
    site.copy_static(src, tmp_path / "b")
    assert site.shell_version(src) == v1.group(1)                         # same files, same cache
    assert v1.group(0) in (tmp_path / "b" / "sw.js").read_text(encoding="utf-8")
    (src / "app.js").write_text((src / "app.js").read_text(encoding="utf-8") + "\n// changed\n", encoding="utf-8")
    assert site.shell_version(src) != v1.group(1)                         # a changed script, a new cache


def test_manifest_and_shell_files_exist():
    man = json.loads((SITE / "manifest.webmanifest").read_text(encoding="utf-8"))
    assert man["name"] == "Goblin Ledger" and man["display"] == "standalone" and man["start_url"].startswith("./")
    assert man["theme_color"] == man["background_color"] == "#121726"       # the page token (docs/DESIGN.md)
    sizes = {i["sizes"] for i in man["icons"]}
    assert {"192x192", "512x512"} <= sizes and any(i.get("purpose") == "maskable" for i in man["icons"])
    for i in man["icons"]:
        p = SITE / i["src"]
        assert p.exists() and p.stat().st_size < 12000, i["src"]          # small, committed
    sw = (SITE / "sw.js").read_text(encoding="utf-8")
    shell = re.search(r"SHELL_FILES = \[(.*?)\]", sw, re.S).group(1)
    for rel in re.findall(r'"([^"]+)"', shell):
        assert rel == "./" or (SITE / rel).exists(), rel
    # relative paths only: the site lives under /wowgold/ on GitHub Pages
    js = (SITE / "app.js").read_text(encoding="utf-8")
    assert 'register("sw.js")' in js and '"/' not in shell
    assert "const SW_ENABLED = true;" in js                              # the global switch, on by default
    html = (SITE / "index.html").read_text(encoding="utf-8")
    assert 'rel="manifest"' in html and 'rel="apple-touch-icon"' in html and 'id="offline"' in html


@pytest.mark.skipif(not _playwright(), reason="Node Playwright not installed")
def test_offline_shows_the_saved_copy_then_the_newest(served, tmp_path):
    """Online, then no signal (the saved copy under the blue bar), then a newer run and the signal back, then ?sw=off.
    WOWGOLD_OFFLINE_SHOT=<path.png> saves a phone screenshot of the offline page."""
    import os

    base = served(False)
    shot = os.environ.get("WOWGOLD_OFFLINE_SHOT", "")
    res = subprocess.run(["node", str(ROOT / "tests" / "site_smoke.js"), base, "--offline", str(tmp_path / "fresh")]
                         + ([shot] if shot else []), capture_output=True, text=True, timeout=240, encoding="utf-8")
    if res.returncode == 2 and "Executable doesn't exist" in res.stderr:
        pytest.skip("Chromium for Playwright not installed")
    assert res.returncode == 0, res.stderr
    out = json.loads(res.stdout.strip().splitlines()[-1])
    for key in ("first", "online", "offline", "offlineBets", "back", "backReload"):
        r = out[key]
        assert not r["errors"], (key, r["errors"])
        assert r["h1"].strip() and len(r["text"]) > 40 and not r["sideways"], (key, r["h1"])
        assert r["offline"] is key.startswith("offline"), (key, r["offlineText"])
        assert not r["stale"], key                                      # the blue bar, not the amber one
    assert re.match(r"Offline: showing what was saved at \d{1,2}:\d\d [ap]m\.", out["offline"]["offlineText"]), out["offline"]
    assert "Post 2 items" in out["offline"]["text"]
    assert out["offlineBets"]["h1"].startswith("1 wager of yours open")
    assert "Newer step" in out["back"]["text"] and "Newer step" in out["backReload"]["text"]
    off = out["off"]
    assert off["regs"] == 0 and off["caches"] == [] and off["remembered"] == "off" and "sw=" not in off["url"], off
    assert not off["errors"], off["errors"]
