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
    shopping list, an old snapshot when `stale`, and no crafting.json (a page whose file is missing must say so, not
    go blank)."""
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
        "shopping": _shopping(now.date()),
    })
    site.write_json(d / "summary.json", {"data_as_of": asof, "data_source": "blizzard", "health": {}, "index": [], "setup": []})
    site.write_json(d / "market.json", {"data_as_of": asof, "data_source": "blizzard", "rows": site.compact_rows([
        {"item": 14047, "name": "Runecloth", "tags": ["cloth"], "min": 1200, "mkt": 1250, "qty": 900, "sold_day_lo": 300,
         "turnover_day": 375000, "chg_7d": -0.02}])})
    for name in ("portfolio", "calendar", "research", "lab", "reagents"):
        site.write_json(d / f"{name}.json", {})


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


PAGES = ["today", "bets", "holdings", "crafting", "market", "arena", "research", "calendar", "status", "item/14047",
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
    for key in ("phone:today", "desk:today", "phone:shopping", "desk:shopping"):   # every number the list shows is a number
        assert not out[key]["bad"], (key, out[key]["bad"])
    assert not any(r["offline"] for r in out.values())               # online: no offline bar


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
