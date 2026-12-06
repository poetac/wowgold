"""His selling record (src/wowgold/selling.py, the Bags page's "Your selling record") on planted logs.

Every row here is made up: the shapes are the addon's (post, posted, cancel, cancelled_now, the mails) and
Auctionator's imported posting history, the items, names, characters and prices are not his."""
from __future__ import annotations

import functools
import importlib.util
import json
import shutil
import subprocess
import sys
import threading
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from types import SimpleNamespace
from zoneinfo import ZoneInfo

import pandas as pd
import pytest

from wowgold import ledger, selling, site
from wowgold.own_hours import COLUMNS as HOUR_COLUMNS
from wowgold.store import Store

ROOT = Path(__file__).resolve().parents[1]
T0 = pd.Timestamp("2026-12-10 03:00", tz="UTC")          # Dec 9, 8 pm in Phoenix
PHX = ZoneInfo("America/Phoenix")
NAMES = {9001: "Test Bolt", 9002: "Test Herb", 9003: "Test Boots", 9004: "Test Ore", 9005: "Test Potion",
         9006: "Test Hide", 9007: "Test Fish", 9008: "Test Gem", 9009: "Test Ring", 9010: "Test Stone",
         9011: "Test Dust", 9012: "Test Scroll", 9050: "Old Thing", 9051: "Old Other", 9099: "Test Thread"}


def at(minutes: float) -> float:
    return (T0 + pd.Timedelta(minutes=minutes)).timestamp()


def ts(minutes: float) -> pd.Timestamp:
    return T0 + pd.Timedelta(minutes=minutes)


def post(minutes, item, qty, unit, c="Main", dur=2, commodity=True, buyout=None):
    row = {"t": at(minutes), "c": c, "e": "post", "item": item, "qty": qty, "unit": unit, "dur": dur}
    if commodity:
        row["commodity"] = True
    if buyout is not None:
        row["buyout"] = buyout
    return row


def ev(minutes, e, c="Main", **kw):
    return {"t": at(minutes), "c": c, "e": e, **kw}


def sale(minutes, item, qty, unit, c="Main", deposit=0, cut=0.05):
    """A "sold" mail as the addon logs it: the money is what the buyer paid less the cut, plus the deposit back."""
    gross = qty * unit
    fee = int(round(gross * cut))
    return ev(minutes, "sold", c, item=item, name=NAMES.get(item), qty=qty, gross=gross, cut=fee, deposit=deposit,
              net=gross - fee + deposit, invoice="seller", subject=f"Auction successful: {NAMES.get(item)} ({qty})")


def back(minutes, kind, item, qty, c="Main"):
    word = {"expired": "Auction expired", "cancelled": "Auction cancelled"}[kind]
    return ev(minutes, kind, c, item=item, name=NAMES.get(item), qty=qty, subject=f"{word}: {NAMES.get(item)} ({qty})")


def theirs(minutes, item, qty, unit):
    """A row of Auctionator's posting history as the sync imports it."""
    return {"t": at(minutes), "c": "auctionator", "e": "post", "item": item, "qty": qty, "unit": unit, "source": "auctionator"}


def load(tmp_path: Path, rows: list[dict]) -> pd.DataFrame:
    """The log as the pipeline reads it (ledger.load_events: repaired, with `ts` and the names it carries)."""
    d = tmp_path / "data" / "ledger" / "events"
    d.mkdir(parents=True, exist_ok=True)
    (d / "2026-12.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")
    return ledger.load_events(Store(tmp_path / "data", tmp_path / "cache"))


def inventory(**read_at) -> dict:
    """Each character's mailbox last read at the given minutes after T0."""
    return {"chars": {f"{c}-Realm": {"name": c, "mail": {"at": at(m)}} for c, m in read_at.items()}}


def hour_row(minutes, aid, item, before, after, unit, tl="LONG", kind="c"):
    return {"ts": ts(minutes).strftime("%Y-%m-%dT%H:%MZ"), "gap_h": 1.0, "id": aid, "item": item, "kind": kind,
            "qty_before": before, "qty_after": after, "unit": unit, "tl_before": tl, "tl_after": "" if after == 0 else tl,
            "lo": 0, "hi": 0, "sure": 0}


# ------------------------------------------------------------------------------------------------ the planted world
EARLIER = [
    # Auctionator's history from before the addon logged anything: three posts, and their ends waiting in the mail
    theirs(-5 * 1440, 9050, 4, 250), theirs(-4 * 1440, 9051, 2, 900), theirs(-3 * 1440, 9001, 5, 90),
    sale(-1440, 9050, 4, 250), sale(-1440 + 1, 9001, 5, 90), back(-1440 + 2, "expired", 9051, 2),
]

WORLD = EARLIER + [
    # A: sold, its mail three hours later. Auctionator repeats the post (two clicks added into one row)
    post(0, 9001, 5, 100), ev(0.02, "posted", id=1001), theirs(0.1, 9001, 10, 100), sale(180, 9001, 5, 100, deposit=10),
    # B: 4 of 10 sold, the other 6 ran out
    post(1, 9002, 10, 50), ev(1.02, "posted", id=1002), sale(120, 9002, 4, 50, deposit=8), back(482, "expired", 9002, 6),
    # C: two pieces of gear (the old addon's row: unit the buyout over the pieces), both out of time at their end;
    # the two identical mails left one row
    post(2, 9003, 2, 150, commodity=False, buyout=300), ev(2.02, "posted", id=1003), ev(2.04, "posted", id=1004),
    ev(482, "cancelled_now", id=1003), ev(482.01, "cancelled_now", id=1004), back(540, "expired", 9003, 1),
    # D: he cancelled it: his click, the game's event with the wrong id (Dec 4, 2026: 114), the mail
    post(3, 9004, 3, 70), ev(3.02, "posted", id=1005), ev(5, "cancel", id=1005), ev(5.02, "cancelled_now", id=114),
    back(5.15, "cancelled", 9004, 3),
    # L: a buyer took it 30 s after posting; the mailbox was read since and no mail row came (logged once, or lost)
    post(240, 9012, 1, 300), ev(240.02, "posted", id=1014), ev(240.5, "cancelled_now", id=1014),
    # G: no word, its time ran out after the mailbox was last read
    post(300, 9007, 1, 60), ev(300.02, "posted", id=1008),
    # H: no word, and the mailbox was read after its end
    post(30, 9008, 1, 80), ev(30.02, "posted", id=1009),
    # J: the house showed it with under 30 minutes left, then not at all
    post(360, 9010, 1, 30), ev(360.02, "posted", id=1012),
    # E: a buyer 20 s after posting, the alt's mailbox not read since
    post(1200, 9005, 1, 900, c="Alt"), ev(1200.02, "posted", "Alt", id=1006), ev(1200.33, "cancelled_now", "Alt", id=1006),
    # I: the house lost its id with hours still to run
    post(1170, 9009, 1, 500, c="Alt", commodity=False, buyout=500), ev(1170.02, "posted", "Alt", id=1010),
    # K: the lowest listing stood above his price while it still had time
    post(1180, 9011, 5, 20, c="Alt"), ev(1180.02, "posted", "Alt", id=1013),
    # an Auctionator row the addon has no post for (posted where the addon did not run), and its sale
    theirs(370, 9099, 3, 10), sale(600, 9099, 3, 10),
    # F: still up
    post(1680, 9006, 2, 40), ev(1680.02, "posted", id=1007),
]
HOURS = pd.DataFrame([
    hour_row(1226, 1010, 9009, 1, 1, 500, kind="i"), hour_row(1286, 1010, 9009, 1, 0, 500, kind="i"),
    hour_row(816, 1012, 9010, 1, 1, 30, tl="MEDIUM"), hour_row(876, 1012, 9010, 1, 0, 30, tl="SHORT"),
], columns=HOUR_COLUMNS)
LOWS = pd.DataFrame([
    {"ts": ts(1190), "item": 9011, "min": 25},           # 10 minutes after the post: may predate it, says nothing
    {"ts": ts(1245), "item": 9011, "min": 25},           # his 20c listing is gone
    {"ts": ts(-30), "item": 9001, "min": 100},
])
NOW = ts(1800)
VENDOR = {9003: 100, 9004: 50, 9002: 10}


@pytest.fixture()
def world(tmp_path):
    return load(tmp_path, WORLD)


def build(events, now=NOW, **kw):
    args = dict(names=NAMES, vendor=VENDOR, lows=LOWS, hours=HOURS, inv=inventory(Main=600, Alt=1140), tz=PHX)
    args.update(kw)
    return selling.record(events, now, **args)


def test_each_kind_of_end_from_the_log_and_the_house(world):
    mine, over = selling.auctions(world, NOW, names=NAMES, hours=HOURS, lows=LOWS, inv=inventory(Main=600, Alt=1140))
    fate = {(x["item"], x["aid"]): (x["fate"], x["by"]) for x in mine}
    assert fate == {
        (9001, 1001): ("sold", "log"), (9002, 1002): ("part", "log"), (9003, 1003): ("expired", "log"),
        (9003, 1004): ("expired", "log"), (9004, 1005): ("cancelled", "log"), (9012, 1014): ("sold", "log"),
        (9007, 1008): ("pending", "log"), (9008, 1009): ("unknown", "log"), (9010, 1012): ("expired", "house"),
        (9005, 1006): ("sold", "log"), (9009, 1010): ("sold", "house"), (9011, 1013): ("sold", "house"),
        (9006, 1007): ("up", "log")}
    x = {x["aid"]: x for x in mine}
    assert x[1002]["units"] == 4 and x[1003]["qty"] == x[1004]["qty"] == 1 and x[1003]["unit"] == 300
    assert x[1006]["wait"] == pytest.approx(19.8) and x[1006]["exact"] and x[1006]["waiting"]
    assert x[1014]["exact"] and not x[1014]["waiting"] and not x[1014]["paid"]     # read since: its mail is lost
    assert x[1013]["wait"] == 65 * 60 and not x[1013]["exact"]     # the snapshot 10 minutes after the post said nothing
    assert x[1010]["wait"] == 116 * 60                              # the first snapshot without its id
    # the mails of the earlier posts fit none of these auctions, not even the sale of the same item a day before
    # and the sale of a post the addon did not log fits none either
    assert sorted((m["kind"], m["item"]) for m in over) == [("expired", 9051), ("sold", 9001), ("sold", 9050), ("sold", 9099)]


def test_the_record_counts_auctions_from_the_first_post_the_addon_logged(world):
    r = build(world)
    assert r["since_day"] == "2026-12-09" and r["since"] == "2026-12-10T03:00:00+00:00"
    assert r["auctions"] == 13 and r["posts"] == 12                 # C: one post, two auctions
    assert r["ends"] == {"sold": 5, "part": 1, "expired": 3, "cancelled": 1, "up": 1, "pending": 1, "unknown": 1}
    assert r["by_house"] == 3
    # after the cut: what the buyers paid less the house's 5%, the deposits that came back are not income
    assert r["sales"] == 2 and r["earned"] == (500 - 25) + (200 - 10)
    # sold with no mail yet: three on the alt (mailbox not read since); the one read since is not money to come
    assert r["unpaid"] == {"auctions": 4, "waiting": 3, "owed": int(900 * 0.95) + int(500 * 0.95) + int(100 * 0.95)}
    # deposits: B's 6 that ran out at its own mail's rate (2c a piece), C at the rule (20% of 1s), D (20% of 3 x 50c)
    assert r["deposits"] == {"lost": 12 + 20 + 20 + 30, "known": 4, "unsold": 5}
    assert r["speed"] == {"n": 6, "minute": 2, "hour": 3, "median": 3540, "exact": 2}
    assert [b["item"] for b in r["best"]] == [9001, 9002] and [s["item"] for s in r["stuck"]] == [9003, 9010]
    assert r["mostly"] is None                                      # no item stands behind most of what ran out
    assert r["through_day"] == "2026-12-11"
    # left out: Auctionator's three earlier posts (its repeat of A is no post of its own), their ends in the mail before
    # the first logged post, and the sale of a later post the addon did not log
    out = r["left_out"]
    assert (out["posts"], out["first_day"], out["last_day"]) == (3, "2026-12-04", "2026-12-06")
    assert (out["sales"], out["earned"], out["expired"]) == (2, (1000 - 50) + (450 - 22), 1)
    assert (out["stray"], out["stray_earned"]) == (1, 30 - 2)
    assert out["unlogged"] == 1                                     # its later row the addon has no post for


def test_the_old_line_read_every_post_row_against_every_sale(world):
    """The record this replaced counted 305 post rows (Auctionator's history, and from Nov 28 the same posts again)
    against the sales logged since Nov 28: here 17 rows and 5 sales."""
    posts = int((world["e"] == "post").sum())
    sold = int(((world["e"] == "sold") & (pd.to_numeric(world["net"], errors="coerce") > 0)).sum())
    assert (posts, sold) == (17, 5)
    r = build(world)
    assert r["auctions"] == 13 and r["sales"] == 2 and r["left_out"]["sales"] == 2


def test_auctionator_repeats_are_dropped_and_a_stopped_post_keeps_its_own_ids(tmp_path):
    """Dec 4, 2026: 7 writs posted, stopped after 3; the other 4 posted 8 seconds later. Auctionator's history added
    both clicks into one row of 11. The game's ids say 7 auctions, not 11 or 18."""
    rows = [post(0, 9003, 7, 1, commodity=False, buyout=7)] + [ev(k / 60, "posted", id=2000 + k) for k in (1, 2, 3)]
    rows += [post(8 / 60, 9003, 4, 1, commodity=False, buyout=7)] + [ev((8 + k) / 60, "posted", id=2010 + k) for k in range(4)]
    rows += [theirs(8 / 60, 9003, 11, 7)]
    events = load(tmp_path, rows)
    xs = selling.listings_from_posts(events)
    assert [(x["post"], x["aid"], x["qty"], x["unit"]) for x in xs] == [
        (0, 2001, 1, 7), (0, 2002, 1, 7), (0, 2003, 1, 7), (1, 2010, 1, 7), (1, 2011, 1, 7), (1, 2012, 1, 7), (1, 2013, 1, 7)]
    r = build(events, now=ts(60), lows=None, hours=None)
    assert r["auctions"] == 7 and r["posts"] == 2 and r["ends"]["up"] == 7
    assert r["left_out"]["posts"] == 0 and r["left_out"]["unlogged"] == 0


def test_a_post_with_no_ids_is_one_auction_per_piece_asked(tmp_path):
    rows = [post(0, 9001, 20, 100), post(1, 9003, 3, 100, commodity=False, buyout=300)]
    xs = selling.listings_from_posts(load(tmp_path, rows))
    assert [(x["item"], x["qty"], x["aid"]) for x in xs] == [(9001, 20, None), (9003, 1, None), (9003, 1, None), (9003, 1, None)]


def test_an_empty_log_or_one_without_posts_has_no_record(tmp_path):
    assert selling.record(None, NOW) is None
    assert selling.record(pd.DataFrame(), NOW) is None
    assert build(load(tmp_path, [sale(0, 9001, 5, 100)])) is None


def test_only_auctionator_s_history_is_named_and_never_counted(tmp_path):
    r = build(load(tmp_path, EARLIER))
    assert r["auctions"] == 0 and r["since"] is None and "ends" not in r
    assert r["left_out"]["posts"] == 3 and r["left_out"]["first_day"] == "2026-12-04"
    assert r["left_out"]["sales"] == 2


def test_a_late_cancel_click_and_a_sale_that_fits_no_post(tmp_path):
    """A one-piece auction a buyer took is sold even when he clicked cancel on it afterwards (the click came too
    late); a sale mail whose price fits no counted auction is left over, not set against one at another price."""
    rows = [post(0, 9005, 1, 900), ev(0.02, "posted", id=3001), ev(1, "cancelled_now", id=3001), ev(2, "cancel", id=3001),
            post(10, 9001, 5, 100), ev(10.02, "posted", id=3002), sale(100, 9001, 5, 140)]
    r = build(load(tmp_path, rows), now=ts(2000), lows=None, hours=None, inv=inventory(Main=1000))
    mine, over = selling.auctions(load(tmp_path, rows), ts(2000), names=NAMES, inv=inventory(Main=1000))
    assert [x["fate"] for x in mine] == ["sold", "unknown"]
    assert [(m["kind"], m["gross"]) for m in over] == [("sold", 700)]
    assert r["ends"]["sold"] == 1 and r["left_out"]["stray"] == 1 and r["left_out"]["sales"] == 0


def test_one_item_behind_most_of_what_ran_out_is_named(tmp_path):
    """Dec 1-4, 2026: 44 of the 49 auctions that ran out were one writ. The rest of the record is said without it."""
    rows = []
    for k in range(6):                                              # six pieces of gear, all out of time
        rows += [post(k, 9003, 1, 300, commodity=False, buyout=300), ev(k + 0.02, "posted", id=4000 + k),
                 ev(k + 480, "cancelled_now", id=4000 + k)]
    rows += [post(10, 9001, 1, 100), ev(10.02, "posted", id=4100), ev(10.5, "cancelled_now", id=4100),
             post(11, 9002, 1, 50), ev(11.02, "posted", id=4101), ev(491, "cancelled_now", id=4101)]
    r = build(load(tmp_path, rows), now=ts(2000), lows=None, hours=None, inv=inventory(Main=1000))
    assert r["ends"]["expired"] == 7 and r["ends"]["sold"] == 1
    assert r["mostly"] == {"item": 9003, "name": "Test Boots", "expired": 6, "known": 2, "sold": 1}


def test_price_against_the_lowest_listing_is_shown_only_with_enough_cases(tmp_path):
    def plant(n_under, n_at, n_above, sold_each):
        rows, lows = [], []
        k = 0
        for group, n, ratio in (("under", n_under, 0.9), ("at", n_at, 1.0), ("above", n_above, 1.2)):
            for j in range(n):
                item, m = 9100 + k, 60 * k
                rows += [post(m, item, 1, int(100 * ratio)), ev(m + 0.02, "posted", id=5000 + k)]
                end = m + 1 if j < sold_each[group] else m + 480        # a buyer a minute in, or its end
                rows += [ev(end, "cancelled_now", id=5000 + k)]
                lows.append({"ts": ts(m - 20), "item": item, "min": 100})
                k += 1
        return rows, pd.DataFrame(lows)
    rows, lows = plant(10, 6, 8, {"under": 8, "at": 3, "above": 2})
    r = build(load(tmp_path / "a", rows), now=ts(3000), lows=lows, hours=None, inv=inventory(Main=3000))
    assert r["by_price"]["show"] and r["by_price"]["cases"] == 24
    assert r["by_price"]["groups"] == {"under": {"n": 10, "sold": 8}, "at": {"n": 6, "sold": 3}, "above": {"n": 8, "sold": 2}}
    assert r["by_hours"] == {"groups": {"8": {"n": 24, "sold": 13}}, "cases": 24, "show": False}   # one length: nothing to compare
    rows, lows = plant(4, 4, 4, {"under": 2, "at": 2, "above": 2})
    r = build(load(tmp_path / "b", rows), now=ts(3000), lows=lows, hours=None, inv=inventory(Main=3000))
    assert not r["by_price"]["show"]


def test_the_shared_reading_is_the_study_s(tmp_path):
    """research/studies/own_listings.py (G1) labels the same listings with the same reading of the log."""
    path = ROOT / "research" / "studies" / "own_listings.py"
    spec = importlib.util.spec_from_file_location("own_listings", path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules["own_listings"] = mod
    spec.loader.exec_module(mod)
    assert mod.label is selling.label and mod.listings_from_posts is selling.listings_from_posts


def test_the_pipeline_step_reads_the_context_and_never_loses_the_plan(tmp_path, world):
    from wowgold import pipeline

    class S(dict):
        def get(self, k, default=None):
            return default

    ctx = SimpleNamespace(settings=S(), events=world, now=NOW.to_pydatetime(), hourly=LOWS, inv=inventory(Main=600, Alt=1140),
                          meta={i: {"name": n} for i, n in NAMES.items()}, store=SimpleNamespace(root=tmp_path), health={})
    r = pipeline._selling_record(ctx)
    assert r["auctions"] == 13 and r["since_day"] == "2026-12-09"
    ctx.meta = None                                                 # a broken input: a warning, no record, no crash
    assert pipeline._selling_record(ctx) is None and ctx.health["warnings"] == ["selling record: AttributeError"]


# ------------------------------------------------------------------------------------------------ the Bags page
def _playwright() -> bool:
    if not shutil.which("node"):
        return False
    try:
        return subprocess.run(["node", "-e", "require.resolve('playwright')"], capture_output=True, timeout=20).returncode == 0
    except (OSError, subprocess.SubprocessError):
        return False


class _Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *a):  # noqa: D401
        pass


def _serve(root: Path, plan: dict):
    site.copy_static(ROOT / "site", root)
    d = root / "data"
    site.write_json(d / "plan.json", dict(plan, data_as_of=NOW.isoformat()))
    site.write_json(d / "portfolio.json", {"portfolio": {"positions": [], "gold": 0}})
    site.write_json(d / "summary.json", {"data_as_of": NOW.isoformat(), "health": {}, "index": [], "setup": []})
    httpd = ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(_Quiet, directory=str(root)))
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    return httpd


def _look(tmp_path: Path, name: str, plan: dict) -> dict:
    httpd = _serve(tmp_path / name, plan)
    try:
        res = subprocess.run(["node", str(ROOT / "tests" / "selling_page.js"), f"http://127.0.0.1:{httpd.server_address[1]}"],
                             capture_output=True, text=True, timeout=240, encoding="utf-8")
    finally:
        httpd.shutdown()
    if res.returncode == 2 and "Executable doesn't exist" in res.stderr:
        pytest.skip("Chromium for Playwright not installed")
    assert res.returncode == 0, res.stderr
    return json.loads(res.stdout.strip().splitlines()[-1])


@pytest.mark.skipif(not _playwright(), reason="Node Playwright not installed")
def test_the_bags_page_says_what_is_counted_and_since_when(tmp_path, world):
    rec = build(world)
    out = _look(tmp_path, "full", {"selling": rec})
    for kind in ("phone", "desk"):
        r = out[kind]
        assert r["shown"] and not r["errors"] and not r["sideways"], (kind, r)
        text = " ".join(r["text"])
        assert text.startswith("Since Dec 9 the addon has logged 13 auctions of yours (12 posts): 5 sold, 1 sold in part, "
                               "3 ran out, you cancelled 1, 1 is still up and 2 have no known end yet."), text
        assert "At least 2 of the 6 that sold went within a minute of posting." in text
        assert "Your sales brought 6s65c after the cut, 3 more sold that your mail has not shown yet (about 14s25c), " \
               "and the 5 that did not sell cost 82c in deposits (known for 4 of them)." in text
        assert "Counted to Dec 11, the newest entry in the log; 3 ends come from the auction house's hourly snapshots" in text
        assert "1 sale has no mail in the log." in text
        assert "Not counted: 3 earlier posts in Auctionator's history (Dec 4 to Dec 6), from before the addon logged your " \
               "posts, and 2 sales that were in your mail by then (13s78c)." in text
        assert "1 sale in your mail fits no auction the addon logged (28c), so not counted either." in text
        assert "1 later post is only in Auctionator's history" in text
        assert "price at the lowest listing" not in text.lower()                      # the old canned advice is gone
        assert r["rows"] == [["Test Bolt", "1", "1", "0", "4s75c"], ["Test Herb", "1", "1", "0", "1s90c"],
                             ["Test Boots", "2", "0", "2", "-"], ["Test Stone", "1", "0", "1", "-"]]
    empty = _look(tmp_path, "empty", {"selling": build(load(tmp_path / "ev", EARLIER))})["phone"]
    assert empty["text"] == ["Nothing to count yet: the addon has not logged an auction of yours. There are 3 earlier "
                             "posts in Auctionator's history (Dec 4 to Dec 6), but the log does not say how they ended."]
    # no history of Auctionator's, a sale mail read before the first logged post
    rows = [sale(-100, 9001, 5, 90), post(0, 9001, 1, 100), ev(0.02, "posted", id=1)]
    mail = _look(tmp_path, "mail", {"selling": build(load(tmp_path / "ev2", rows))})["desk"]
    assert "Not counted: 1 sale that was in your mail before the addon logged your first post (4s28c)." in " ".join(mail["text"])
    assert not _look(tmp_path, "none", {"selling": None})["desk"]["shown"]
