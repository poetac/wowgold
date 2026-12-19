"""Unit tests for the pieces that are easy to get subtly wrong. Run: pytest -q"""

from datetime import datetime, timedelta, timezone
from pathlib import Path
import shutil

import pandas as pd
import pytest

from wowgold.money import fmt
from wowgold.snapshot import aggregate, diff_snapshots, parse_auctions
from wowgold.luaparse import parse_savedvariables, to_lua
from wowgold.forecast import Profile, profile_effect
from wowgold.calendar import Calendar
from wowgold.ledger import parse_price

REPO = Path(__file__).resolve().parents[1]


def comm(rows):
    return parse_auctions({"auctions": [
        {"id": i, "item": {"id": it}, "quantity": q, "unit_price": u, "time_left": tl} for i, it, q, u, tl in rows]}, "c")


def test_fmt():
    assert fmt(0) == "0c"
    assert fmt(57) == "57c"
    assert fmt(1234) == "12s 34c"
    assert fmt(123456) == "12g 34s"
    assert fmt(10_000) == "1g"


def test_parse_price():
    assert parse_price("1g 20s") == 12_000
    assert parse_price("35s") == 3_500
    assert parse_price(0.35) == 3_500
    assert parse_price(250) == 250


def test_aggregate_basic_and_parked():
    df = comm([(1, 7, 10, 100, "LONG"), (2, 7, 10, 110, "LONG"), (3, 7, 80, 120, "LONG"), (4, 7, 1, 999_999, "LONG")])
    s = aggregate(df).loc[7]
    assert s["min"] == 100
    assert s["qty"] == 100            # parked listing excluded
    assert s["n_parked"] == 1
    assert s["mkt"] == 103            # cheapest 15 units: 10 at 100 + 5 at 110
    assert s["d10"] == 20


def test_market_value_weighting():
    df = comm([(1, 7, 10, 100, "LONG"), (2, 7, 10, 110, "LONG"), (3, 7, 80, 200, "LONG")])
    s = aggregate(df).loc[7]
    assert s["mkt"] == round((10 * 100 + 5 * 110) / 15)


def test_diff_commodity_fill_line():
    prev = comm([(1, 7, 10, 100, "LONG"), (2, 7, 10, 105, "LONG"), (3, 7, 10, 110, "LONG"), (4, 7, 10, 200, "LONG")])
    # buyers took all of #1, half of #2; #4 (above the line) vanished -> cancelled, not sold
    curr = comm([(2, 7, 5, 105, "LONG"), (3, 7, 10, 110, "LONG")])
    d = diff_snapshots(prev, curr).per_item.loc[7]
    assert d["sold_lo"] == 15
    assert d["sold_hi"] == 15
    assert d["cancel_qty"] == 10


def test_buyers_take_the_cheapest_first_and_the_newest_first_at_an_equal_price():
    """Nov 29, the first raw pair: 28,541 one-copper Sharp Arrows "sold" in an hour were old listings that vanished
    behind newer untouched ones at the same price (cancelled: no buyer could have reached them), and 18,872 units
    were missed where an older listing stayed at the lowest price while newer ones at that price sold. The walk now
    follows the buyer: cheapest first, then the highest listing id."""
    # an old wall at 1c vanishes; two newer listings at 1c are untouched: a cancel, not a sale
    prev = comm([(1, 7, 9000, 1, "LONG"), (5, 7, 500, 1, "LONG"), (9, 7, 800, 1, "VERY_LONG"), (3, 7, 50, 2, "LONG")])
    walls = comm([(5, 7, 500, 1, "LONG"), (9, 7, 800, 1, "VERY_LONG"), (3, 7, 50, 2, "LONG")])
    d = diff_snapshots(prev, walls).per_item.loc[7]
    assert (d["sold_lo"], d["sold_hi"], d["sold_sure"], d["cancel_qty"]) == (0, 0, 0, 9000)
    # the hours before market day Dec 1, 2026 were counted the old way and can be recounted so
    before = diff_snapshots(prev, walls, newest_first=False).per_item.loc[7]
    assert (before["sold_lo"], before["cancel_qty"], before["sold_chain"]) == (9000, 0, 0)
    from wowgold.collect import counts_newest_first
    assert not counts_newest_first(datetime(2026, 12, 1, 9, 26, tzinfo=timezone.utc))      # Nov 30's last snapshot
    assert counts_newest_first(datetime(2026, 12, 1, 10, 26, tzinfo=timezone.utc)) and counts_newest_first(datetime(2026, 12, 1, 10, 26))
    # the newest at 1c is bought into (certain), the old wall behind it vanishes: still a cancel
    d = diff_snapshots(prev, comm([(5, 7, 500, 1, "LONG"), (9, 7, 300, 1, "VERY_LONG"), (3, 7, 50, 2, "LONG")])).per_item.loc[7]
    assert (d["sold_lo"], d["sold_sure"], d["sold_chain"], d["cancel_qty"]) == (500, 500, 0, 9000)
    # the two newer listings at the lowest price sell and the oldest one stays: 1,300 left the front (missed before)
    d = diff_snapshots(prev, comm([(1, 7, 9000, 1, "LONG"), (3, 7, 50, 2, "LONG")])).per_item.loc[7]
    assert (d["sold_lo"], d["sold_hi"], d["sold_sure"], d["sold_chain"], d["cancel_qty"]) == (1300, 1300, 0, 0, 0)
    # whole listings gone ahead of a certain fill: the buyer of that fill went through them first
    prev = comm([(1, 8, 10, 100, "LONG"), (2, 8, 10, 105, "LONG"), (4, 8, 10, 105, "LONG"), (3, 8, 10, 110, "LONG")])
    d = diff_snapshots(prev, comm([(2, 8, 4, 105, "LONG"), (3, 8, 10, 110, "LONG")])).per_item.loc[8]
    assert (d["sold_lo"], d["sold_sure"], d["sold_chain"]) == (26, 6, 20)     # 10 at 100, the newer 10 at 105, 6 of the older
    # no fill in sight: gone from the front is still "sold or cancelled", and nothing of it is chain
    d = diff_snapshots(prev, comm([(2, 8, 10, 105, "LONG"), (3, 8, 10, 110, "LONG")])).per_item.loc[8]
    assert (d["sold_lo"], d["sold_sure"], d["sold_chain"]) == (20, 0, 0)
    # a gone listing whose quantity and price show up again among the new listings is only "maybe sold", unless a
    # certain fill follows it: then its buyer went through it too (stacks of 10 at the going price are common)
    twin = comm([(2, 8, 4, 105, "LONG"), (3, 8, 10, 110, "LONG"), (20, 8, 10, 100, "VERY_LONG")])
    d = diff_snapshots(prev, twin).per_item.loc[8]
    assert (d["sold_lo"], d["sold_hi"], d["sold_sure"], d["sold_chain"]) == (26, 26, 6, 20)
    d = diff_snapshots(prev, comm([(2, 8, 10, 105, "LONG"), (3, 8, 10, 110, "LONG"), (20, 8, 10, 100, "VERY_LONG")])).per_item.loc[8]
    assert (d["sold_lo"], d["sold_hi"], d["sold_chain"]) == (10, 20, 0)          # no fill: the twin stays in the upper bound
    # a listing that could have expired is never more than "maybe", fill or no fill, and the walk goes on past it
    short = comm([(1, 8, 10, 100, "SHORT"), (2, 8, 10, 105, "LONG"), (4, 8, 10, 105, "LONG"), (3, 8, 10, 110, "LONG")])
    d = diff_snapshots(short, comm([(2, 8, 4, 105, "LONG"), (3, 8, 10, 110, "LONG")])).per_item.loc[8]
    assert (d["sold_lo"], d["sold_hi"], d["sold_sure"], d["sold_chain"]) == (16, 26, 6, 10)


def test_diff_expiry_is_ambiguous():
    prev = comm([(1, 7, 10, 100, "SHORT"), (2, 7, 10, 105, "LONG")])
    curr = comm([(2, 7, 10, 105, "LONG")])
    d = diff_snapshots(prev, curr).per_item.loc[7]
    assert d["sold_lo"] == 0 and d["sold_hi"] == 10


def test_diff_new_listings_counted():
    prev = comm([(1, 7, 10, 100, "LONG")])
    curr = comm([(1, 7, 10, 100, "LONG"), (9, 7, 20, 99, "VERY_LONG")])
    d = diff_snapshots(prev, curr).per_item.loc[7]
    assert d["new_qty"] == 20 and d["sold_lo"] == 0


def gear(rows):
    return parse_auctions({"auctions": [
        {"id": i, "item": {"id": it}, "quantity": 1, "buyout": u, "time_left": tl} for i, it, u, tl in rows]}, "i")


def test_gear_reposted_at_a_new_price_is_only_maybe_sold():
    """Re-pricing gear is a cancel and a repost: a vanished helm with a new helm listed the same hour may be either.
    Nov 28: three in four hours with a gear 'sale' also had a new listing of the same item."""
    prev = gear([(1, 12640, 170_000, "LONG"), (2, 12640, 180_000, "LONG"), (3, 22383, 800_000, "VERY_LONG")])
    curr = gear([(2, 12640, 180_000, "LONG"), (9, 12640, 160_000, "VERY_LONG")])      # #1 gone, a cheaper helm posted
    d = diff_snapshots(prev, curr).per_item
    assert (d.loc[12640, "sold_lo"], d.loc[12640, "sold_hi"]) == (0, 1)
    assert (d.loc[22383, "sold_lo"], d.loc[22383, "sold_hi"]) == (1, 1)       # nothing new: a sale, as before
    two = gear([(9, 12640, 160_000, "VERY_LONG")])                               # both old helms gone, one new
    d2 = diff_snapshots(prev, two).per_item.loc[12640]
    assert (d2["sold_lo"], d2["sold_hi"]) == (1, 2)


def test_luaparse_roundtrip():
    text = """
WowGoldDB = {
	["schema"] = 1,
	["chars"] = {
		["Ada"] = { ["money"] = 12345, ["bags"] = { ["items"] = { [13468] = 5, }, }, },
	},
	["log"] = {
		{ ["t"] = 1764200000, ["e"] = "buy", ["note"] = "a \\"quoted\\" word", }, -- [1]
	},
	["flag"] = true,
	["nothing"] = nil,
}
"""
    db = parse_savedvariables(text)["WowGoldDB"]
    assert db["chars"]["Ada"]["bags"]["items"][13468] == 5
    assert db["log"][0]["note"] == 'a "quoted" word'
    assert db["flag"] is True
    back = parse_savedvariables("X = " + to_lua({"a": [1, 2, {"b": "c"}], 5: 1.5}))["X"]
    assert back["a"][2]["b"] == "c" and back[5] == 1.5


def test_profile_shape():
    p = Profile(runup=0.3, lead_days=14, peak_days=-1, persist=0.5, decay_days=21, sd=0.2, confidence=0.4)
    assert profile_effect(p, -20) == 0
    assert 0 < profile_effect(p, -8) < 0.3
    assert profile_effect(p, -1) == pytest.approx(0.3)
    assert profile_effect(p, 40) == pytest.approx(0.15)


def test_calendar_recurring():
    cal = Calendar.load(REPO / "config" / "calendar.yaml")
    start = datetime(2026, 12, 1, tzinfo=timezone.utc)
    occ = cal.occurrences(start, start + timedelta(days=14))
    resets = [e for e in occ if e.type == "weekly_reset"]
    assert len(resets) == 2 and all(e.start.weekday() == 1 for e in resets)
    assert any(e.id == "raids-dec9" for e in occ)


def test_research_apply_patches(tmp_path):
    from wowgold.research import apply_update, _yaml
    repo = tmp_path / "repo"
    shutil.copytree(REPO / "config", repo / "config")
    (repo / "research" / "updates").mkdir(parents=True)
    upd = repo / "research" / "updates" / "t.yaml"
    doc = {"created": "x", "trigger": "test", "findings": [
        {"id": "R1", "type": "runup_check", "title": "t", "summary": "s", "evidence": {}, "confidence": 0.5, "impact": "low",
         "status": "pending", "patch": [{"op": "set", "file": "config/priors.yaml", "path": "event_types.raid_unlock.tags.resist_fire.runup", "value": 0.6}]},
        {"id": "R2", "type": "derived_tag", "title": "t2", "summary": "s", "evidence": {}, "confidence": 0.5, "impact": "low",
         "status": "pending", "patch": [{"op": "universe_tag", "name": "Fire Oil", "add": ["hyjal_raid"]}]},
        {"id": "R3", "type": "new_mover", "title": "t3", "summary": "s", "evidence": {}, "confidence": 0.5, "impact": "low",
         "status": "pending", "patch": [{"op": "universe_add", "group": "auto_promoted", "line": "Test Item | farm_ore | note"}]},
    ]}
    with upd.open("w", encoding="utf-8") as fh:
        _yaml.dump(doc, fh)
    res = apply_update(repo, upd, ["R1", "R2"], None)
    assert res["applied"] == ["R1", "R2"] and res["ignored"] == ["R3"]
    pri = (repo / "config" / "priors.yaml").read_text(encoding="utf-8")
    assert "runup: 0.6" in pri and "# Priors:" in pri          # comment preserved
    uni = (repo / "config" / "universe.yaml").read_text(encoding="utf-8")
    assert "Fire Oil | endgame_crafting hyjal_raid" in uni or "hyjal_raid" in uni
    assert "Test Item" not in uni
    assert (repo / "research" / "decisions.jsonl").read_text(encoding="utf-8").count("\n") == 3


def test_issue_roundtrip():
    from wowgold.research import issue_body, parse_issue_decisions
    doc = {"trigger": "t", "findings": [{"id": "R20261127-0000-01", "impact": "low", "confidence": 0.5, "title": "a", "summary": "b", "status": "pending", "patch": []},
                                       {"id": "R20261127-0000-02", "impact": "low", "confidence": 0.5, "title": "c", "summary": "d", "status": "pending", "patch": []}]}
    body = issue_body(doc, "u.yaml").replace("- [ ] **R20261127-0000-02**", "- [x] **R20261127-0000-02**")
    acc, ign = parse_issue_decisions(body)
    assert acc == ["R20261127-0000-02"] and ign == ["R20261127-0000-01"]


def test_selftest_end_to_end():
    from wowgold.selftest import main
    assert main() == 0


def test_news_watcher_filters_and_remembers(tmp_path):
    from wowgold.research import find_news, parse_feed
    from wowgold.store import Store

    rss = """<?xml version="1.0"?><rss><channel>
      <item><title>WoW Forever Hotfixes for November 30: Auction House deposit</title><link>https://x/1</link><pubDate>Mon</pubDate></item>
      <item><title>Retail patch notes</title><link>https://x/2</link></item>
      <item><title>WoW Forever cosmetic contest winners</title><link>https://x/3</link></item>
    </channel></rss>"""
    atom = """<feed xmlns="http://www.w3.org/2005/Atom"><entry><title>Forever raid tuning: Hyjal Summit</title>
      <link href="https://y/1"/><updated>2026-11-30</updated></entry></feed>"""
    assert [i["link"] for i in parse_feed(atom)] == ["https://y/1"]

    class S:
        def get(self, k, d=None):
            return {"research.news_feeds": ["a", "b", "dead"], "research.news_must_mention": ["forever"]}.get(k, d)

    def fetch(url):
        if url == "dead":
            raise OSError("no route")
        return rss if url == "a" else atom

    store = Store(tmp_path / "d", tmp_path / "c")
    out = find_news(S(), store, fetch=fetch)
    titles = [f["title"] for f in out]
    assert any("November 30" in t for t in titles) and any("Hyjal" in t for t in titles)
    assert not any("Retail" in t or "cosmetic" in t for t in titles)
    assert any("could not be read" in t for t in titles)
    again = find_news(S(), store, fetch=fetch)  # already seen: only the dead-feed note remains
    assert [f["title"] for f in again] == [t for t in titles if "could not be read" in t]


def test_pending_findings_are_not_proposed_twice(tmp_path):
    from wowgold.research import _patch_key, _pending_patches

    d = tmp_path / "updates"
    d.mkdir()
    (d / "a.yaml").write_text(
        "findings:\n"
        "  - {id: R1, status: pending, patch: [{op: calendar_set, id: x, field: confidence, value: confirmed}]}\n"
        "  - {id: R2, status: accepted, patch: [{op: note, text: done}]}\n", encoding="utf-8")
    keys = _pending_patches(d)
    assert _patch_key({"patch": [{"op": "calendar_set", "id": "x", "field": "confidence", "value": "confirmed"}]}) in keys
    assert _patch_key({"patch": [{"op": "note", "text": "done"}]}) not in keys


def test_forecasts_and_paper_trades_score_from_daily_rows(tmp_path):
    """Before hourly data exists (Auctionator backfill), forecasts and paper trades still get scored."""
    from datetime import datetime, timezone


    from wowgold.betting import paper_evaluate
    from wowgold.forecast import score_forecasts
    from wowgold.store import Store

    store = Store(tmp_path / "d", tmp_path / "c")
    store.append_jsonl("learn/forecasts/2026-11.jsonl", [
        {"item": 1, "target": "2026-11-20T12:00:00+00:00", "median": 100, "p10": 80, "p90": 130, "label": "+3d"}])
    store.write_json("state/scored_until.json", {"until": "2026-11-18T00:00:00+00:00"})
    daily = pd.DataFrame([{"day": "2026-11-20", "item": 1, "mkt_avg": 110.0, "min_low": 96.0},
                          {"day": "2026-11-22", "item": 1, "mkt_avg": 150.0, "min_low": 141.0}])
    sc = score_forecasts(store, pd.DataFrame(), datetime(2026, 11, 23, tzinfo=timezone.utc), daily)
    assert len(sc) == 1 and sc.iloc[0]["actual"] == 110 and sc.iloc[0]["actual_from"] == "daily" and bool(sc.iloc[0]["covered"])

    store.append_jsonl("learn/paper/2026-11.jsonl", [
        {"item": 1, "opened": "2026-11-19T10:00:00+00:00", "entry": 100, "target": 140, "target_date": "2026-11-30T00:00:00+00:00", "kind": "swing"}])
    view = pd.DataFrame({"mkt": [120.0]}, index=[1])
    p = paper_evaluate(store, view, datetime(2026, 11, 23, tzinfo=timezone.utc), pd.DataFrame(), daily=daily)
    assert p.iloc[0]["status"] == "hit"


def test_paper_trades_fill_only_at_prices_that_were_on_offer(tmp_path):
    """The training dummy can't buy below the market or sell to nobody: an entry that never showed up is unfilled,
    a lone overpriced listing is not a hit, and one absurd return can't dominate a source's record."""
    from datetime import datetime, timezone

    from wowgold.betting import paper_evaluate, paper_summary
    from wowgold.store import Store

    store = Store(tmp_path / "d", tmp_path / "c")
    rows = [
        {"id": "a", "item": 1, "kind": "swing", "opened": "2026-11-20T10:00:00+00:00", "entry": 100, "target": 140, "target_date": "2026-11-22T10:00:00+00:00"},
        {"id": "b", "item": 2, "kind": "swing", "opened": "2026-11-20T10:00:00+00:00", "entry": 100, "target": 140, "target_date": "2026-11-24T10:00:00+00:00"},
        {"id": "c", "item": 3, "kind": "swing", "opened": "2026-11-20T10:00:00+00:00", "entry": 100, "target": 140, "target_date": "2026-11-24T10:00:00+00:00"},
        {"id": "d", "item": 4, "kind": "craft", "opened": "2026-11-20T10:00:00+00:00", "entry": 100, "target": 5000, "target_date": "2026-11-22T10:00:00+00:00"},
    ]
    store.append_jsonl("learn/paper/2026-11.jsonl", rows)
    ts = pd.date_range("2026-11-20T11:00Z", periods=24, freq="h")     # snapshots after the suggestion
    hourly = pd.concat([
        pd.DataFrame({"item": 1, "ts": ts, "min": 120.0, "mkt": 125.0, "sold_lo": 5}),             # never at 100
        pd.DataFrame({"item": 2, "ts": ts, "min": [95.0] + [150.0] * 23, "mkt": 150.0, "sold_lo": 0}),   # nobody buys
        pd.DataFrame({"item": 3, "ts": ts, "min": [95.0] + [150.0] * 23, "mkt": 150.0, "sold_lo": 3}),   # sells
        pd.DataFrame({"item": 4, "ts": ts, "min": 9000.0, "mkt": 9000.0, "sold_lo": 1}),            # a lucky craft
    ], ignore_index=True)
    view = pd.DataFrame({"mkt": [125.0, 150.0, 150.0, 9000.0], "min": [120.0, 150.0, 150.0, 9000.0]}, index=[1, 2, 3, 4])
    p = paper_evaluate(store, view, datetime(2026, 11, 23, tzinfo=timezone.utc), hourly).set_index("id")
    assert p.loc["a", "status"] == "unfilled" and pd.isna(p.loc["a", "return"])
    assert p.loc["b", "status"] == "open"          # filled at 95, but a 150 listing nobody buys isn't a hit
    assert p.loc["c", "status"] == "hit"
    # bought the 95c listing its 1s limit reached, not at the limit: (140 x 0.95) / 95 - 1
    assert p.loc["c", "cost_unit"] == 95 and p.loc["c", "return"] == round(140 * 0.95 / 95 - 1, 4)
    assert p.loc["d", "status"] == "hit" and p.loc["d", "return"] > 40
    s = paper_summary(p.reset_index())
    # c hit a day before its date: it counts on its date, not yet (b, bought beside it, is still open)
    sw = s["by_kind"]["swing"]
    assert (sw["unfilled"], sw["closed"], sw["early_hits"], sw["hit_rate"]) == (1, 0, 1, None)
    assert s["by_kind"]["craft"]["avg_return_closed"] == 2.0      # capped: one print can't buy trust


def test_event_bets_skip_items_that_already_spiked():
    """An item already 50%+ over its 7-day median isn't an event buy: the run-up has started."""
    from datetime import datetime, timezone

    import pandas as pd

    from wowgold import betting

    class S(dict):
        def get(self, k, default=None):
            cur = self
            for part in k.split("."):
                if not isinstance(cur, dict) or part not in cur:
                    return default
                cur = cur[part]
            return cur

    now = datetime(2026, 11, 28, tzinfo=timezone.utc)
    base = dict(name="Firebloom", mkt=1200, qty=1500, qty_med=1500, sold_day_lo=200.0, b10=1000, b15=1050, b25=1100, b50=1200,
                b75=1300, b90=1400, hours=200, vol_daily=0.1, chg_7d=0.0, band_pos=0.5, tags=["curated"], named=True)
    view = pd.DataFrame.from_dict({4625: dict(base, min=1200), 4626: dict(base, min=4700, mkt=4700, band_pos=2.0)}, orient="index")
    fc = pd.DataFrame({"best_median": [2000.0, 7000.0], "best_label": ["raids-dec9-1d"] * 2, "best_target": ["2026-12-08T00:00:00+00:00"] * 2,
                       "exp_return_best": [0.5, 0.4], "drivers": ["raids-dec9:fire"] * 2, "prior_conf": [0.5, 0.5]}, index=[4625, 4626])
    s = S({"bets": {"min_expected_return": 0.1}, "capital": {"play_money": {"max_per_bet_gold": 1.0}}, "game": {"fees": {"faction_cut": 0.05}}})
    best, _ = betting.generate(view, fc, pd.DataFrame(), s, now)
    events = {b["item"] for b in best if b["kind"] == "event"}
    assert 4625 in events and 4626 not in events


def test_declined_tags_are_not_proposed_again(tmp_path):
    import json

    from wowgold.research import declined_tags, find_derived_tags
    from wowgold.universe import Universe

    (tmp_path / "universe.yaml").write_text(
        "groups:\n"
        "  - {id: pots, tags: [raid_consumable], items: ['Elixir of Frost Power | resist_frost']}\n"
        "  - {id: herbs, tags: [farm_herb], items: ['Wintersbite', 'Dreamfoil']}\n", encoding="utf-8")
    u = Universe.load(tmp_path / "universe.yaml")
    meta = {1: {"name": "Elixir of Frost Power"}, 2: {"name": "Wintersbite"}, 3: {"name": "Dreamfoil"}}
    u.resolve(meta)
    recipes = [{"crafted_item": 1, "reagents": [[2, 1], [3, 1]]}]
    both = find_derived_tags(recipes, u, meta)
    assert {op["name"] for f in both for op in f["patch"]} == {"Wintersbite", "Dreamfoil"}
    dec = tmp_path / "decisions.jsonl"
    dec.write_text(json.dumps({"status": "ignored", "patch": [{"op": "universe_tag", "name": "Wintersbite", "add": ["raid_consumable"]}]}) + "\n"
                   + json.dumps({"status": "accepted", "patch": [{"op": "universe_tag", "name": "Dreamfoil", "add": ["resist_frost"]}]}) + "\n", encoding="utf-8")
    declined = declined_tags(dec)
    assert declined == {("wintersbite", "raid_consumable")}
    again = find_derived_tags(recipes, u, meta, declined=declined)
    adds = {op["name"]: op["add"] for f in again for op in f["patch"]}
    assert adds["Wintersbite"] == ["resist_frost"]  # only the turned-down tag is dropped
    assert "raid_consumable" in adds["Dreamfoil"]


def test_an_inherited_tag_is_not_handed_down_the_recipe_tree(tmp_path):
    """Nov 30: Dark Iron Bar was accepted as the reagent of a raid consumable in the morning, and the next update
    proposed Dark Iron Ore as "a reagent of a consumable with that demand driver". One step, not the whole tree."""
    import json

    from wowgold.research import find_derived_tags, inherited_tags
    from wowgold.universe import Universe

    (tmp_path / "universe.yaml").write_text(
        "groups:\n"
        "  - {id: bombs, tags: [raid_consumable], items: ['Dark Iron Bomb']}\n"
        "  - {id: metal, tags: [], items: ['Dark Iron Bar | raid_consumable', 'Dark Iron Ore']}\n", encoding="utf-8")
    u = Universe.load(tmp_path / "universe.yaml")
    meta = {1: {"name": "Dark Iron Bomb"}, 2: {"name": "Dark Iron Bar"}, 3: {"name": "Dark Iron Ore"}}
    u.resolve(meta)
    recipes = [{"crafted_item": 1, "reagents": [[2, 1]]}, {"crafted_item": 2, "reagents": [[3, 8]]}]
    assert {op["name"] for f in find_derived_tags(recipes, u, meta) for op in f["patch"]} == {"Dark Iron Ore"}   # the cascade
    dec = tmp_path / "decisions.jsonl"
    dec.write_text(json.dumps({"status": "accepted", "type": "derived_tag",
                               "patch": [{"op": "universe_tag", "name": "Dark Iron Bar", "add": ["raid_consumable"]}]}) + "\n"
                   + json.dumps({"status": "accepted", "type": "external",
                                 "patch": [{"op": "universe_tag", "name": "Dark Iron Bomb", "add": ["raid_consumable"]}]}) + "\n", encoding="utf-8")
    got = inherited_tags(dec)
    assert got == {("dark iron bar", "raid_consumable")}          # a tag given by hand or by another kind of finding hands on
    assert find_derived_tags(recipes, u, meta, inherited=got) == []


def test_ignored_findings_rest_for_two_weeks(tmp_path):
    from datetime import datetime, timezone

    from wowgold.research import _patch_key, _recently_ignored

    d = tmp_path / "updates"
    d.mkdir()
    (d / "a.yaml").write_text(
        "findings:\n"
        "  - {id: R1, status: ignored, decided_at: '2026-11-28T03:00:00+00:00', patch: [{op: calendar_set, id: wv, field: confidence, value: confirmed}]}\n"
        "  - {id: R2, status: ignored, decided_at: '2026-11-01T03:00:00+00:00', patch: [{op: note, text: old}]}\n", encoding="utf-8")
    keys = _recently_ignored(d, datetime(2026, 12, 5, tzinfo=timezone.utc))
    assert _patch_key({"patch": [{"op": "calendar_set", "id": "wv", "field": "confidence", "value": "confirmed"}]}) in keys
    assert _patch_key({"patch": [{"op": "note", "text": "old"}]}) not in keys
    assert not _recently_ignored(d, datetime(2026, 12, 13, tzinfo=timezone.utc))  # 15 days on: ask again


def test_scouting_reports_are_goods_only_grouped_and_asked_once(tmp_path):
    """Nov 29: the weekly update asked "Track X?" fifteen times, one item each. Seven were gear and two were recipe
    scrolls whose "gold traded" was relisting (every one its own auction), and the same items came back each run
    because the memory of what was asked keyed on a line that carried the day's figure. Now: goods only, not what a
    merchant sells, a day of snapshots behind the figure, one finding per kind, and a name asked once."""
    import json

    from wowgold.research import added_names, asked_adds, find_new_movers
    from wowgold.universe import Universe

    def row(name, gold, tags, hours=120, named=True):
        return {"name": name, "turnover_day": gold * 10_000, "sold_day_lo": 10.0, "hours": hours, "tags": tags, "named": named}

    view = pd.DataFrame.from_dict({
        1: row("Brain Hacker", 2707, ["epic", "gear", "pre_raid_bis"]),
        2: row("Plans: Lionheart Helm", 1440, ["epic", "recipe"]),
        3: row("Golem Heart", 52, []),
        4: row("Arcanite Rod", 673, ["enchanting_mat"]),
        5: row("Sewing Machine", 598, ["consumable"]),
        6: row("Crystal Vial", 900, ["trade_goods"]),            # a merchant sells it
        7: row("Dreamfoil", 5000, ["curated", "farm_herb"]),
        8: row("Mithril Casing", 12, ["endgame_crafting"]),       # under 20g a day
        9: row("Viridian Dye", 248, ["trade_goods"], hours=6),     # six hours of snapshots
        10: row("Cerulean Dye", 177, ["trade_goods"]),            # asked before, not decided yet
        11: row("item 279999", 400, [], named=False),
        12: row("Runecloth Bag", 121, ["bag"]),
        13: row("Guardian Stone", 311, ["farm_ore"]),
    }, orient="index")
    found = find_new_movers(view, Universe(), vendor={"6": 20}, known={"cerulean dye"})
    assert [f["title"] for f in found] == [
        "Traded every day and not on the list: consumables (1): Sewing Machine",
        "Traded every day and not on the list: bags (1): Runecloth Bag",
        "Traded every day and not on the list: crafting materials (2): Arcanite Rod, Guardian Stone",
        "Traded every day and not on the list: other goods (1): Golem Heart"]
    lines = [op["line"] for f in found for op in f["patch"]]
    assert all(op["op"] == "universe_add" and op["group"] == "auto_promoted" for f in found for op in f["patch"])
    assert "Arcanite Rod | enchanting_mat | promoted automatically: about 673g a day traded" in lines
    assert "Golem Heart | | promoted automatically: about 52g a day traded" in lines
    assert added_names(found) == {"sewing machine", "runecloth bag", "arcanite rod", "guardian stone", "golem heart"}
    # what a finding asked about is not asked again while it waits, nor after a no
    d = tmp_path / "updates"
    d.mkdir()
    (d / "a.yaml").write_text(
        "findings:\n"
        "  - {id: R1, status: pending, patch: [{op: universe_add, group: auto_promoted, line: 'Fused Wiring | endgame_crafting | promoted automatically: ~3792g/day traded'}]}\n"
        "  - {id: R4, status: accepted, patch: [{op: universe_add, group: x, line: 'Golem Heart | endgame_crafting'}]}\n", encoding="utf-8")
    dec = tmp_path / "decisions.jsonl"
    dec.write_text(json.dumps({"id": "R2", "status": "ignored", "patch": [{"op": "universe_add", "group": "boe_epics", "line": "Krol Blade | world_drop"}]}) + "\n"
                   + json.dumps({"id": "R4", "status": "accepted", "patch": [{"op": "universe_add", "group": "x", "line": "Golem Heart | endgame_crafting"}]}) + "\n", encoding="utf-8")
    assert asked_adds(d) == {"fused wiring"}
    assert asked_adds(d, dec) == {"fused wiring", "krol blade"}
    assert find_new_movers(view, Universe(), vendor={"6": 20}, known=added_names(found) | {"cerulean dye"}) == []
    # a family the owner keeps off the list (settings: research.scout_skip_prefixes)
    writs = pd.DataFrame.from_dict({1: row("Craftsman's Writ: Mithril Spurs", 143, ["consumable"]), 2: row("Sewing Machine", 598, ["consumable"])},
                                   orient="index")
    assert [op["line"].split(" |")[0] for f in find_new_movers(writs, Universe(), skip_prefixes=["Craftsman's Writ:"]) for op in f["patch"]] == ["Sewing Machine"]


def test_a_rise_from_the_trend_is_not_called_an_event_bet():
    """Peacebloom's forecast rises to Feb because low-level mats trend up, not because of the Dec 9 raids."""
    from datetime import datetime, timezone

    import pandas as pd

    from wowgold import betting

    class S(dict):
        def get(self, k, default=None):
            cur = self
            for part in k.split("."):
                if not isinstance(cur, dict) or part not in cur:
                    return default
                cur = cur[part]
            return cur

    now = datetime(2026, 11, 28, tzinfo=timezone.utc)
    row = dict(name="Peacebloom", min=74, mkt=74, qty=900, qty_med=900, sold_day_lo=300.0, b10=60, b15=65, b25=68, b50=74,
               b75=80, b90=90, hours=200, vol_daily=0.1, chg_7d=0.2, band_pos=0.5, tags=["lowlevel_mat", "farm_herb"], named=True)
    view = pd.DataFrame.from_dict({2447: row}, orient="index")
    fc = pd.DataFrame({"best_median": [97.0], "best_label": ["hardcore-launch+14d"], "best_target": ["2027-02-03T00:00:00+00:00"],
                       "exp_return_best": [0.31], "drivers": ["raids-dec9:farm_herb"], "best_drivers": ["raids-dec9:farm_herb"],
                       "best_event_part": [0.0], "best_drift_part": [0.27], "prior_conf": [0.5]}, index=[2447])
    s = S({"bets": {"min_expected_return": 0.1}, "capital": {"play_money": {"max_per_bet_gold": 1.0}}, "game": {"fees": {"faction_cut": 0.05}}})
    best, wild = betting.generate(view, fc, pd.DataFrame(), s, now, event_names={"raids-dec9": "the Dec 9 raids"})
    assert not [b for b in best if b["kind"] == "event"]
    trend = [w for w in wild if w["kind"] == "wild-trend"]
    assert trend and "slow trend" in trend[0]["rationale"] and "raids" not in trend[0]["rationale"]


def test_forecast_scorecard_compares_with_standing_still():
    import numpy as np

    from wowgold.forecast import scorecard

    rng = np.random.default_rng(1)
    rows = []
    for i in range(60):
        naive = rng.normal(0, 0.10)                       # the price moved about 10% a week
        rows.append({"label": "+7d", "h_days": 7.0, "log_err": naive * 0.5, "naive_err": naive, "covered": abs(naive) < 0.15})
    for i, r in enumerate(rows):
        r["made"] = f"2026-11-{10 + i % 10:02d}T00:25:00+00:00"      # ten forecast days
    sc = scorecard(rows)
    assert sc["verdict"] == "beats standing still" and sc["rows"][0]["skill"] > 0.4
    one_day = [{**r, "made": "2026-11-10T00:25:00+00:00"} for r in rows]
    assert scorecard(one_day)["verdict"] == "too early"          # one day's forecasts share one market move
    assert 0.0 < sc["rows"][0]["miss"] < sc["rows"][0]["naive_miss"]
    assert scorecard([])["verdict"] == "too early"


def test_darkmoon_faire_follows_forevers_schedule():
    from datetime import datetime, timezone

    from wowgold.calendar import Calendar

    cal = Calendar([], [{"id": "darkmoon-faire", "type": "darkmoon_faire", "rule": "monday_after_first_friday", "days": 7}])
    occ = cal.occurrences(datetime(2026, 11, 1, tzinfo=timezone.utc), datetime(2027, 3, 31, tzinfo=timezone.utc))
    starts = sorted(e.start.date().isoformat() for e in occ if e.type == "darkmoon_faire")
    assert starts[:2] == ["2026-11-09", "2026-12-07"] and "2027-02-08" in starts and "2027-03-08" in starts


def test_darkmoon_faire_saturday_rule_matches_forevers_client_calendar():
    """Forever's client Holidays table: the Monday after the month's first Saturday. It differs from the Friday rule
    only when a month starts on a Saturday (May 2027: May 3, not May 10)."""
    from datetime import datetime, timezone

    from wowgold.calendar import Calendar

    def starts(rule):
        cal = Calendar([], [{"id": "darkmoon-faire", "type": "darkmoon_faire", "rule": rule, "days": 7}])
        occ = cal.occurrences(datetime(2026, 11, 1, tzinfo=timezone.utc), datetime(2027, 6, 30, tzinfo=timezone.utc))
        return sorted(e.start.date().isoformat() for e in occ if e.type == "darkmoon_faire")

    sat = starts("monday_after_first_saturday")
    assert sat == ["2026-11-09", "2026-12-07", "2027-01-04", "2027-02-08", "2027-03-08", "2027-04-05", "2027-05-03",
                   "2027-06-07"]
    fri = starts("monday_after_first_friday")
    assert [a for a, b in zip(sat, fri) if a != b] == ["2027-05-03"]


def test_recurring_calendar_ops_are_validated():
    from wowgold.research import patch_summary, validate_op

    ok = {"op": "calendar_set_recurring", "id": "darkmoon-faire", "field": "rule", "value": "monday_after_first_saturday"}
    assert validate_op(ok) is None
    assert "every time" in patch_summary(ok) and "first saturday" in patch_summary(ok)
    assert validate_op(dict(ok, value="whenever")) is not None          # only rules the calendar knows
    assert validate_op(dict(ok, field="type", value="holiday")) is not None
    assert validate_op(dict(ok, id="../x")) is not None


def test_the_weekly_intraday_profile_outlives_the_hourly_rows(tmp_path):
    """Derived data kept for good: per liquid item and UTC hour, how far the lowest buyout sits from its market-day
    median and how much sells; the market by hour of week. Written once, after the ISO week ends."""
    from datetime import datetime, timedelta, timezone

    import numpy as np
    import pandas as pd

    from wowgold.analytics import intraday_week
    from wowgold.pipeline import archive_intraday
    from wowgold.store import Store

    start = datetime(2026, 11, 23, tzinfo=timezone.utc)          # Monday of ISO week 48
    rows = []
    for k in range(7 * 24):
        ts = start + timedelta(hours=k)
        cheap = ts.hour in (6, 7, 8)                               # item 1 is cheapest early in the (UTC) morning
        rows.append({"ts": ts, "item": 1, "min": 90 if cheap else 100, "sold_lo": 4, "new_qty": 6, "gap_h": 1})
        rows.append({"ts": ts, "item": 2, "min": 50, "sold_lo": 1 if ts.hour >= 12 else 0, "new_qty": 1, "gap_h": 1})
        rows.append({"ts": ts, "item": 3, "min": 10, "sold_lo": -1, "new_qty": -1, "gap_h": -1})   # no diff measured
    hourly = pd.DataFrame(rows)
    out = intraday_week(hourly, start, start + timedelta(days=7), min_obs=24)
    one = out[(out["scope"] == "1")].set_index("key")
    assert one.loc["h07", "dev"] < -0.09 and abs(one.loc["h15", "dev"]) < 1e-9 and one.loc["h07", "n"] == 7
    assert one.loc["h07", "sold"] == 4 and one.loc["h07", "new"] == 6
    two = out[(out["scope"] == "2")].set_index("key")
    assert two.loc["h13", "sold"] == 1 and two.loc["h03", "sold"] == 0
    mk = out[out["scope"] == "market"].set_index("key")
    assert len(mk) == 168 and mk.loc["w000", "sold"] == 4          # Monday 00 UTC: items 1 and 2 (item 3 unknown)
    assert np.isnan(out[out["scope"] == "3"]["sold"]).all()

    store = Store(tmp_path / "data", tmp_path / "cache")
    early = datetime(2026, 11, 30, 0, 30, tzinfo=timezone.utc)
    assert archive_intraday(store, hourly, early, 114) is None     # the week has only just ended
    now = datetime(2026, 11, 30, 3, tzinfo=timezone.utc)
    rel = archive_intraday(store, hourly, now, 114)
    assert rel == "learn/intraday/114/2026-W48.csv.gz" and (tmp_path / "data" / rel).exists()
    assert archive_intraday(store, hourly, now, 114) is None        # once
    back = pd.read_csv(tmp_path / "data" / rel)
    assert set(back["scope"].astype(str)) >= {"1", "2", "market"}


def test_one_auction_clicked_twice_is_one_purchase(tmp_path):
    """Dec 17: the buy hook logs every click, so one auction read as two or three purchases (Lesser Mana Oil on Dec 14:
    17 bought for 2g 37s, 14 in his bags), the later clicks often with no item. One auction id, one purchase."""
    from wowgold import ledger
    from wowgold.store import Store

    store = Store(tmp_path / "data", tmp_path / "cache")
    t0 = 1797_000_000
    store.append_jsonl("ledger/events/2026-12.jsonl", [
        {"c": "Main", "e": "buy", "item": None, "key": "n1", "qty": 1, "t": t0, "total": 1394, "id": 7},
        {"c": "Main", "e": "buy", "item": 20747, "key": "a1", "qty": 1, "t": t0, "total": 1394, "id": 7},
        {"c": "Main", "e": "buy", "item": 20747, "key": "a2", "qty": 1, "t": t0 + 2, "total": 1394, "id": 7},
        {"c": "Main", "e": "buy", "item": 20747, "key": "b1", "qty": 1, "t": t0 + 5, "total": 1394, "id": 8},
        {"c": "Alt", "e": "buy", "item": 20747, "key": "c1", "qty": 1, "t": t0 + 9, "total": 1394, "id": 8},
        {"c": "Main", "e": "buy", "item": 13443, "key": "m1", "qty": 3, "t": t0 + 20, "total": 21894, "commodity": True},
    ])
    ev = ledger.load_events(store)
    assert sorted(ev["key"]) == ["a1", "b1", "c1", "m1"] and ev.attrs["repeat_buys"] == ["a2", "n1"]
    # a wager linked to the repeated click is not a second wager
    store.append_jsonl("ledger/autobets.jsonl", [{"event_key": k, "item": 20747, "qty": 1, "entry": 1394, "target": 2000}
                                                 for k in ("a1", "a2")])
    assert [b["event_key"] for b in ledger.load_autobets(store, ev)] == ["a1"]


def test_a_purchase_and_its_auction_won_mail_count_once(tmp_path):
    """Nov 28: Forever logs a commodity buy at the AH and mails an "Auction won" invoice for the same units; both were
    counted, so 500 Thorium Shells and 80 Small Eggs became two wagers each and the exposure doubled."""
    from wowgold import ledger
    from wowgold.store import Store

    store = Store(tmp_path / "data", tmp_path / "cache")
    t0 = 1795848314
    store.append_jsonl("ledger/events/2026-11.jsonl", [
        {"c": "Main", "e": "buy", "item": 6889, "key": "b1", "qty": 80, "t": t0, "total": 14846, "unit": 185},
        {"c": "Main", "e": "won", "item": 6889, "key": "w1", "qty": 80, "t": t0 + 411, "total": 14846, "name": "Small Egg"},
        # a second, real purchase of the same size the next day has its own buy: its invoice is a twin of that one
        {"c": "Main", "e": "buy", "item": 6889, "key": "b2", "qty": 80, "t": t0 + 86_400, "total": 14846, "unit": 185},
        {"c": "Main", "e": "won", "item": 6889, "key": "w2", "qty": 80, "t": t0 + 86_500, "total": 14846},
        # a bid won with no buy logged (or another character's) still counts
        {"c": "Main", "e": "won", "item": 2589, "key": "w3", "qty": 20, "t": t0 + 600, "total": 200},
        {"c": "Alt", "e": "won", "item": 6889, "key": "w4", "qty": 80, "t": t0 + 700, "total": 14846},
    ])
    ev = ledger.load_events(store)
    assert sorted(ev["key"]) == ["b1", "b2", "w3", "w4"] and ev.attrs["won_twins"] == ["w1", "w2"]
    assert ledger._realized(ev)["purchases"] == 14846 * 3 + 200
    store.append_jsonl("ledger/autobets.jsonl", [{"event_key": k, "item": 6889, "qty": 80, "entry": 185, "target": 450}
                                                 for k in ("b1", "w1")])
    assert [b["event_key"] for b in ledger.load_autobets(store, ev)] == ["b1"]


def test_bags_value_holdings_at_the_lowest_listing_a_sale_would_fetch():
    import pandas as pd

    from wowgold.ledger import portfolio

    inv = {"chars": {"Edgarr-Normal": {"name": "Edgarr", "bags": {"at": 1, "items": {"6889": 80}}}}}
    view = pd.DataFrame({"mkt": [280.0], "min": [190.0]}, index=[6889])
    events = pd.DataFrame([{"t": 1, "e": "buy", "c": "Edgarr", "item": 6889, "qty": 80, "unit": 185, "total": 14800, "key": "k"}])
    pos = portfolio(inv, view, events, {6889: {"name": "Small Egg"}})["positions"][0]
    assert pos["price"] == 190 and pos["value"] == round(190 * 80 * 0.95)      # not the 2s 80c typical price
    assert pos["unrealized"] is None or pos["unrealized"] < 0                   # selling today loses a little


def test_api_item_and_recipe_facts_are_refreshed_within_25_days_and_expire_after_30(tmp_path):
    """Blizzard's API terms: API data refreshed or deleted within 30 days. Lines from the API carry their fetch day;
    the open dataset and the client tables keep theirs underneath as the fallback."""
    from wowgold import metadata
    from wowgold.store import Store

    store = Store(tmp_path / "d", tmp_path / "c")
    store.append_jsonl("static/items.jsonl", [
        {"id": 1, "name": "Peacebloom", "source": "wow-classic-items"},
        {"id": 1, "name": "Peacebloom", "sell": 5, "fetched": "2026-12-01"},            # API, newer
        {"id": 2, "name": "New Thing", "fetched": "2026-12-01"},                         # API only
        {"id": 3, "name": "Old API line"},                                               # no date: API_START
        {"id": 3, "name": "Old API line", "source": "client"},
    ])
    rep = metadata.compact_static(store, "2026-12-20")                                 # nothing past 30 days yet
    assert rep["static/items.jsonl"] == {"lines": 5, "kept": 4, "expired": 0}
    assert store.load_items_meta()[1]["sell"] == 5                                      # the API line still wins
    rep = metadata.compact_static(store, "2027-01-05")                                 # Dec 1 + 30 days < Jan 5
    meta = store.load_items_meta()
    assert rep["static/items.jsonl"]["expired"] == 2 and 2 not in meta                 # expired, no fallback: gone
    assert meta[1].get("source") == "wow-classic-items" and meta[3]["source"] == "client"

    class Fake:
        locale, client_id, client_secret, region, dynamic_ns, static_ns, _token_expiry = "en_US", "", "", "us", "", "", 0

    calls = []
    store2 = Store(tmp_path / "d2", tmp_path / "c2")
    store2.append_jsonl("static/items.jsonl", [{"id": 7, "name": "A", "fetched": "2026-11-28"},
                                              {"id": 8, "name": "B", "fetched": "2026-12-20"}])
    orig = metadata.fetch_items
    metadata.fetch_items = lambda client, ids: calls.append(list(ids)) or []
    try:
        metadata.update_item_metadata(Fake(), store2, [7, 8], today="2026-12-24")       # 7 is 26 days old
    finally:
        metadata.fetch_items = orig
    assert calls == [[7]]


def test_an_item_the_api_does_not_know_keeps_what_another_source_knows(tmp_path):
    """Nov 29: "item 12977 x1 at 97s 90c" on the owner's sell list. The open dataset knows Magefist Gloves; the item
    API was asked because the gloves were listed, had no such item, and the line saying so ("missing") was the
    newest and won. 2,932 items had lost their names that way, 1,266 of the Market page's 3,000 rows. The older row
    now stays, marked with the day the API was asked, and the API is not asked again until the refresh is due."""
    from wowgold import metadata
    from wowgold.store import Store
    from wowgold.universe import Entry, Universe, norm

    store = Store(tmp_path / "d", tmp_path / "c")
    gloves = {"id": 12977, "name": "Magefist Gloves", "class": "Armor", "sell": 355, "source": "wow-classic-items"}
    store.append_jsonl("static/items.jsonl", [
        gloves, {"id": 12977, "missing": True, "fetched": "2026-11-28"},
        {"id": 1929, "name": "Silk-threaded Trousers", "source": "client"}, {"id": 1929, "missing": True},   # no day yet
        {"id": 5, "missing": True, "fetched": "2026-11-28"},                                  # nobody knows it
        {"id": 6, "name": "Old Name", "source": "wow-classic-items"}, {"id": 6, "missing": True, "fetched": "2026-11-28"},
        {"id": 6, "name": "Forever Name", "sell": 9, "fetched": "2026-11-29"},                 # the API has it after all
        {"id": 7, "missing": True, "fetched": "2026-11-28"}, {"id": 7, "name": "Late Row", "source": "wow-classic-items"},
    ])
    meta = store.load_items_meta()
    assert meta[12977] == {**gloves, "api_missing": "2026-11-28"} and meta[1929]["name"] == "Silk-threaded Trousers"
    assert meta[1929]["api_missing"] == "" and meta[5] == {"id": 5, "missing": True, "fetched": "2026-11-28"}
    assert meta[6]["name"] == "Forever Name" and "api_missing" not in meta[6]             # a real answer wins
    assert meta[7]["name"] == "Late Row" and "api_missing" not in meta[7]
    assert metadata.vendor_trust(meta[12977]) is not None and metadata.vendor_trust(meta[5]) is None
    uni = Universe()                                                                       # curated names resolve again
    uni.by_name = {norm(n): Entry(n, {"gear"}) for n in ("Magefist Gloves", "Nobody Knows It")}
    assert uni.resolve(meta) == ["Nobody Knows It"] and uni.ids() == {12977}

    class Fake:
        locale, client_id, client_secret, region, dynamic_ns, static_ns, _token_expiry = "en_US", "", "", "us", "", "", 0

    calls = []
    orig = metadata.fetch_items
    metadata.fetch_items = lambda client, ids: calls.append(list(ids)) or []
    try:
        # asked on Nov 28 (and before days were recorded): not again the next day; 7's dataset row is newer than its
        # marker, so it is asked once more; 99 is new
        metadata.update_item_metadata(Fake(), store, [12977, 1929, 5, 6, 7, 99], today="2026-11-29")
        # 26 days on the refresh is due for all of them
        metadata.update_item_metadata(Fake(), store, [12977, 1929], today="2026-12-24")
    finally:
        metadata.fetch_items = orig
    assert calls == [[99, 7], [12977, 1929]]
    # the file keeps both lines through the daily compaction, and the item its name
    rep = metadata.compact_static(store, "2026-11-30")
    assert rep["static/items.jsonl"]["expired"] == 0 and store.load_items_meta()[12977]["name"] == "Magefist Gloves"


def test_a_recurring_calendar_change_drops_the_comment_that_described_the_old_value(tmp_path):
    import shutil
    from pathlib import Path

    from wowgold.research import _apply_op

    repo = tmp_path / "repo"
    shutil.copytree(Path(__file__).resolve().parents[1] / "config", repo / "config")
    _apply_op(repo, {"op": "calendar_set_recurring", "id": "darkmoon-faire", "field": "rule",
                     "value": "monday_after_first_saturday"})
    text = (repo / "config" / "calendar.yaml").read_text(encoding="utf-8")
    line = next(x for x in text.splitlines() if "monday_after_first_saturday" in x)
    assert "Friday" not in line and line.strip() == "rule: monday_after_first_saturday"
    from wowgold.calendar import Calendar  # noqa: F401  (the file still loads)
    import yaml
    assert yaml.safe_load(text)["recurring"]


def test_a_paper_trade_buys_what_was_listed_and_sells_what_was_bought(tmp_path):
    """Nov 28: the training dummy's first ten results were ten hits, +97% on average. One of them bought 377 Firefin
    Snapper at the single lowest listing and "sold" all 377 at 44c because the lowest listing stood there for an hour
    in which a few units sold. Rules 2: a buy takes only what was listed within 10% of the lowest listing and under
    its limit, at that layer's price; a hit needs the units that sold at the target to cover what was bought; what
    sold there counts at the target and the rest at the going price. Results settled under the first rules stay on
    file as scored and are left out of the record."""
    from datetime import datetime, timezone

    from wowgold.betting import PAPER_RULES, book_fill, paper_evaluate, paper_summary
    from wowgold.store import Store
    from wowgold.wagers import odds_check

    # the buy: 400 units within 10% of a 20c lowest listing cost 8,400c (21c on average)
    assert book_fill(377, 30, 20.0, 400, 8400) == (377, 20 + 1 * 377 / 400, True)      # deep enough: most of the layer
    units, cost, deep = book_fill(377, 21, 20.0, 400, 8400)                            # a limit 1c over the low
    assert (units, deep) == (200, True) and cost == 20.5                               # reaches the layer's lower half
    assert book_fill(50, 20, 20.0, 400, 8400)[0] == 1                                  # a limit AT the low: one unit is sure
    assert book_fill(50, 25, 20.0, 400, 8000) == (50, 20.0, True)                      # the whole layer sits at the low
    assert book_fill(377, 30, 20.0, None, None) == (377, 20.0, False)                  # no depth known: the old rule
    assert book_fill(None, 30, 20.0, 5, 105)[0] == 1

    store = Store(tmp_path / "d", tmp_path / "c")
    base = {"kind": "event", "opened": "2026-11-20T10:00:00+00:00", "entry": 30, "target": 44}
    store.append_jsonl("learn/paper/2026-11.jsonl", [
        dict(base, id="big", item=1, qty=377, target_date="2026-11-22T10:00:00+00:00"),     # 8 sell at the target
        dict(base, id="small", item=2, qty=11, target_date="2026-11-22T10:00:00+00:00"),    # 11 wanted, 12 sell there
        dict(base, id="thin", item=3, qty=264, target_date="2026-11-22T10:00:00+00:00"),    # only 15 were on offer
        dict(base, id="late", item=1, qty=377, target_date="2026-11-30T10:00:00+00:00", kind="swing"),   # still running
        dict(base, id="old", item=4, qty=377, target_date="2026-11-21T10:00:00+00:00"),     # settled under rules 1
    ])
    store.append_jsonl("learn/paper_closed/2026-11.jsonl", [
        {"id": "old", "kind": "event", "item": 4, "status": "hit", "filled": "2026-11-20T11:00:00+00:00", "mark": 44,
         "return": 1.2, "exit": 44, "weak": False, "cost_unit": 19, "settled": "2026-11-21T00:00:00+00:00"}])
    ts = pd.date_range("2026-11-20T11:00Z", periods=60, freq="h")
    def book(item, d10, cost10, sold_at_target):
        mins = [20.0] + [46.0] * 3 + [26.0] * 56             # bought at 20c, three hours at 46c, back to 26c
        sold = [0, 0] + sold_at_target + [50] * 56           # sales in the two hours that began and ended at 46c
        return pd.DataFrame({"item": item, "ts": ts, "min": mins, "mkt": mins, "d10": d10, "cost10": cost10, "sold_lo": sold})
    hourly = pd.concat([book(1, 400, 8400, [5, 3]), book(2, 400, 8400, [7, 5]), book(3, 15, 300, [9, 9])], ignore_index=True)
    # how much of each hour's sales is certain (units taken from a listing still there): item 2's all are, item 3's
    # 18 came from whole listings that left the book, which a cancel would explain too
    hourly["sold_sure"] = [s if i == 2 else 0 for i, s in zip(hourly["item"], hourly["sold_lo"])]
    view = pd.DataFrame({"mkt": [26.0] * 4, "min": [26.0] * 4}, index=[1, 2, 3, 4])
    now = datetime(2026, 11, 23, tzinfo=timezone.utc)
    p = paper_evaluate(store, view, now, hourly).set_index("id")
    # 377 bought near 21c; the price got there, 8 sold there: not a hit. At its date the other 369 go at 97% of 26c.
    big = p.loc["big"]
    assert (big["status"], bool(big["touched"]), big["filled_qty"], big["sold_at_target"], big["rules"]) == ("expired", True, 377, 8, PAPER_RULES)
    cost = 20 + 377 / 400
    exit_px = (8 * 44 + 369 * 26 * 0.97) / 377
    assert big["cost_unit"] == round(cost) and big["return"] == round(exit_px * 0.95 / cost - 1, 4) and big["return"] < 0.2
    # 11 bought, 12 sold at the target: a hit at the target
    small = p.loc["small"]
    assert (small["status"], small["filled_qty"], small["sold_at_target"]) == ("hit", 11, 11)
    assert small["return"] == round(44 * 0.95 / (20 + 11 / 400) - 1, 4)
    # 264 wanted, 15 on offer: 15 bought, and 18 sold at the target: a hit, on the size it could really get
    thin = p.loc["thin"]
    assert (thin["status"], thin["filled_qty"], thin["sold_at_target"]) == ("hit", 15, 15)
    # still running: marked with what sold at the target at the target and the rest at today's lowest
    late = p.loc["late"]
    assert late["status"] == "open" and late["return"] == round((8 * 44 + 369 * 26 * 0.97) / 377 * 0.95 / cost - 1, 4)
    # settled under the first rules: kept as scored, with no stamp
    assert p.loc["old", "status"] == "hit" and p.loc["old", "return"] == 1.2 and pd.isna(p.loc["old", "rules"])
    # the new results are frozen with their stamp and what happened
    frozen = {c["id"]: c for c in store.read_jsonl("learn/paper_closed/2026-11.jsonl")}
    assert frozen["big"]["rules"] == PAPER_RULES and frozen["big"]["sold_at_target"] == 8 and frozen["big"]["touched"] is True
    assert "rules" not in frozen["old"] and "late" not in frozen
    # the record: the old result is set aside; of three whose price got there and are settled, two sold their size
    s = paper_summary(p.reset_index())
    ev = s["by_kind"]["event"]
    assert (ev["count"], ev["old_rules"], ev["closed"], ev["hit_rate"], ev["votes"]) == (4, 1, 3, round(2 / 3, 3), 3)
    assert s["set_aside"] == {"closed": 1, "hits": 1, "avg_return": 1.2}
    # big, small, thin and the one still running got there; two sold their size, one of them on certain sales alone
    assert s["touched"] == {"n": 4, "sold_size": 2, "sure": 1}
    assert (p.loc["small", "sure_at_target"], p.loc["thin", "sure_at_target"]) == (11, 0)
    # the odds check grades what a card claims, the price getting there: 4 of 4 (old and new), though 2 of the 3
    # settled under the new rules sold their size
    odds = [{"id": i, "p_hit": 0.5, "p_fill": 1.0} for i in ("big", "small", "thin", "old")]
    oc = odds_check(p.reset_index(), odds, min_votes=1, min_weeks=1)
    assert oc["happened"] == 1.0 and oc["size_sold"] == {"got_there": 3, "sold": 2}


def test_certain_sales_are_units_taken_from_a_listing_that_is_still_there():
    """The review's "Thorium Shells: 19,474 sold in an hour" was one wall leaving the bottom of the book: sold, or
    cancelled by its seller, and the API cannot say. A listing that is still there with fewer units can only have been
    bought from. `sold_sure` counts only that; the rest of sold_lo is whole listings gone with time left."""
    from wowgold.snapshot import pair_report

    prev = comm([(1, 7, 19474, 44, "VERY_LONG"), (2, 7, 500, 45, "LONG"), (3, 7, 800, 46, "LONG"),      # shells
                 (4, 8, 100, 300, "LONG"), (5, 8, 60, 310, "LONG"),                                    # eggs
                 (6, 9, 37, 50, "LONG"), (7, 9, 200, 60, "LONG")])                                     # a repriced lot
    # shells: the wall is gone and 120 of the 500 behind it were bought; eggs: 40 taken from the cheapest, still listed;
    # item 9: the 37 at 50c are gone and exactly 37 are new at 58c (a cancel and repost at another price?)
    curr = comm([(2, 7, 380, 45, "LONG"), (3, 7, 800, 46, "LONG"), (4, 8, 60, 300, "LONG"), (5, 8, 60, 310, "LONG"),
                 (7, 9, 200, 60, "LONG"), (30, 9, 37, 58, "VERY_LONG"), (31, 7, 2000, 47, "VERY_LONG")])
    d = diff_snapshots(prev, curr).per_item
    assert (d.loc[7, "sold_sure"], d.loc[7, "sold_lo"], d.loc[7, "sold_hi"]) == (120, 19594, 19594)
    assert (d.loc[8, "sold_sure"], d.loc[8, "sold_lo"]) == (40, 40)
    assert (d.loc[9, "sold_sure"], d.loc[9, "sold_lo"]) == (0, 37)
    assert (d["sold_sure"] <= d["sold_lo"]).all() and (d["sold_lo"] <= d["sold_hi"]).all()
    # gear is one per auction: nothing about it is ever certain
    g = diff_snapshots(gear([(1, 12640, 170_000, "LONG")]), gear([(2, 22383, 5, "LONG")])).per_item
    assert (g.loc[12640, "sold_lo"], g.loc[12640, "sold_sure"]) == (1, 0)
    # the report on a pair: what is beyond doubt, what left whole and in what sizes, and what looks like a reprice
    rep = pair_report(prev, curr, 1.0)
    assert (rep["sold_sure"], rep["sold_lo"], rep["sure_share"]) == (160, 19671, round(160 / 19671, 3))
    gone = rep["gone_whole"]
    assert (gone["listings"], gone["units"], gone["reprice_suspect_units"]) == (2, 19511, 37)
    sizes = {(b["from"], b["to"]): (b["listings"], b["units"], b["suspect_units"]) for b in gone["by_size"]}
    assert sizes[(20, 199)] == (1, 37, 37) and sizes[(2000, None)] == (1, 19474, 0) and sizes[(1, 19)] == (0, 0, 0)
    assert rep["most_unsure"][0] == {"item": 7, "sold_sure": 120, "sold_lo": 19594, "sold_hi": 19594}
    # real snapshots repeat (item, quantity) among their new listings; the first real pair (Nov 29) stopped the report
    more = pd.concat([curr, comm([(32, 7, 2000, 48, "VERY_LONG")])], ignore_index=True)
    assert pair_report(prev, more, 1.0)["gone_whole"]["reprice_suspect_units"] == 37
    # empty or first snapshots: an empty report, no error
    empty = pair_report(prev.iloc[0:0], curr, 1.0)
    assert empty["sold_lo"] == 0 and empty["sure_share"] is None and empty["gone_whole"]["units"] == 0


def test_reposts_are_whole_listings_gone_with_a_twin_posted_in_the_hour():
    """research/AGENDA.md, S2. A seller who cancels a listing and posts the same quantity again at its price or just
    under (to stand first in line) leaves a twin among the new listings; `repost_units` counts the units of sold_lo
    with such a twin. An added column: sold_lo and the rest stay as they were, and sold_lo - repost_units >= sold_sure."""
    from wowgold.snapshot import pair_report, repost_twins

    prev = comm([(1, 7, 20, 100, "VERY_LONG"), (2, 7, 20, 120, "LONG"), (3, 7, 40, 130, "LONG")])
    # pure sale: the 20 at 100 left the front and nothing like it was posted
    d = diff_snapshots(prev, comm([(2, 7, 20, 120, "LONG"), (3, 7, 40, 130, "LONG")])).per_item.loc[7]
    assert (d["sold_lo"], d["repost_units"]) == (20, 0)
    # pure cancel and repost a copper under: the same count as before, and all of it has a twin
    d = diff_snapshots(prev, comm([(2, 7, 20, 120, "LONG"), (3, 7, 40, 130, "LONG"), (9, 7, 20, 99, "VERY_LONG")])).per_item.loc[7]
    assert (d["sold_lo"], d["sold_sure"], d["repost_units"]) == (20, 0, 20)
    # posted again dearer, or more than 5% under: no twin
    for unit in (101, 94):
        d = diff_snapshots(prev, comm([(2, 7, 20, 120, "LONG"), (3, 7, 40, 130, "LONG"), (9, 7, 20, unit, "VERY_LONG")])).per_item.loc[7]
        assert (d["sold_lo"], d["repost_units"]) == (20, 0)
    # mixed: both 20s left the front, 6 of the 40 were bought (certain), one new 20 at 118: one twin, for the 20 at 120
    curr = comm([(3, 7, 34, 130, "LONG"), (9, 7, 20, 118, "VERY_LONG")])
    d = diff_snapshots(prev, curr).per_item.loc[7]
    assert (d["sold_lo"], d["sold_sure"], d["sold_chain"], d["repost_units"]) == (46, 6, 40, 20)
    assert d["sold_lo"] - d["repost_units"] >= d["sold_sure"]
    # a split is no twin: the 40 is gone and two 20s were posted under it
    prev2 = comm([(1, 8, 40, 100, "LONG"), (2, 8, 10, 150, "LONG")])
    d = diff_snapshots(prev2, comm([(2, 8, 10, 150, "LONG"), (5, 8, 20, 99, "VERY_LONG"), (6, 8, 20, 99, "VERY_LONG")])).per_item.loc[8]
    assert (d["sold_lo"], d["repost_units"]) == (40, 0)
    # one new listing is the twin of one gone listing at most
    g = pd.DataFrame({"item": [7, 7, 7], "qty": [20, 20, 20], "unit": [100, 100, 50]})
    n = pd.DataFrame({"item": [7, 7], "qty": [20, 20], "unit": [99, 49]})
    assert repost_twins(g, n).tolist() == [True, False, True]
    assert repost_twins(g, n.iloc[0:0]).tolist() == [False] * 3 and len(repost_twins(g.iloc[0:0], n)) == 0
    # the old walk and gear carry the column too, at 0; an empty diff has it
    assert diff_snapshots(prev, curr, newest_first=False).per_item.loc[7, "repost_units"] == 0
    g = diff_snapshots(gear([(1, 12640, 170_000, "LONG")]), gear([(2, 12640, 160_000, "VERY_LONG")])).per_item
    assert g.loc[12640, "repost_units"] == 0
    assert "repost_units" in diff_snapshots(prev.iloc[0:0], curr).per_item.columns
    # the pair report reads the same mark on listings whose fate is known: partly bought (certain sales), untouched
    # at the front, pulled from behind
    rep = pair_report(prev, curr, 1.0)["reposts"]
    assert rep["repost_units"] == 20 and rep["listings"] == {"gone_lo": 2, "partial": 1, "survivor": 0, "pulled": 0}
    assert rep["twin_rate"]["gone_lo"] == 0.5 and rep["twin_rate"]["partial"] == 0.0 and rep["twin_rate"]["survivor"] is None
    # the hourly rows keep their columns: the mark is computed, not stored (S2 says what would change that)
    from wowgold.store import HOURLY_COLUMNS
    assert "repost_units" not in HOURLY_COLUMNS


def test_the_repost_study_reads_raw_pairs_with_its_controls(tmp_path):
    """research/studies/reposts.py (AGENDA S2): per day the twin mark on gone_lo against certain sales, by kind and
    price band, the S2c check, and a pair whose snapshots are not an hour apart left out."""
    import importlib.util
    import json as _json

    path = Path(__file__).resolve().parent.parent / "research" / "studies" / "reposts.py"
    spec = importlib.util.spec_from_file_location("reposts", path)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    raw, data = tmp_path / "raw", tmp_path / "ds"
    (data / "static").mkdir(parents=True)
    raw.mkdir()
    (data / "static" / "items.jsonl").write_text(_json.dumps({"id": 7, "class": "Trade Goods", "subclass": "Herb"}) + "\n", encoding="utf-8")
    prev = comm([(1, 7, 20, 100, "VERY_LONG"), (2, 7, 20, 120, "LONG"), (3, 7, 40, 130, "LONG"), (4, 7, 20, 500, "LONG")])
    curr = comm([(3, 7, 34, 130, "LONG"), (9, 7, 20, 118, "VERY_LONG"), (10, 7, 40, 129, "VERY_LONG")])
    for day, (t1, t2) in {"2026-12-01": ("10:26", "11:26"), "2026-12-02": ("10:26", "11:26"), "2026-12-03": ("10:26", "20:26")}.items():
        prev.assign(ts=f"{day}T{t1}Z").to_csv(raw / f"raw114_{day}.csv.gz", index=False, compression="gzip")
        curr.assign(ts=f"{day}T{t2}Z").to_csv(raw / f"rawb114_{day}.csv.gz", index=False, compression="gzip")
    rep = m.report(raw, data, 114)
    assert sorted(rep["days"]) == ["2026-12-01", "2026-12-02"] and rep["skipped"] == [{"day": "2026-12-03", "gap_hours": 10.0}]
    d = rep["days"]["2026-12-01"]
    assert (d["sold_lo"], d["sold_sure"], d["repost_units"]) == (46, 6, 20)
    assert d["listings"] == {"gone_lo": 2, "partial": 1, "survivor": 0, "pulled": 1}
    assert d["twin_rate"]["gone_lo"] == 0.5 and d["twin_rate"]["partial"] == 1.0     # the 40 has a twin at 129
    assert rep["s2c_breaches"] == 0
    assert rep["s2a_gone_minus_partial"]["estimate"] == pytest.approx(-0.5)
    assert rep["s2b_by_band"]["1-9s"] == {"sold_lo_whole_units": 80, "marked_share": 0.5}        # two days pooled
    assert rep["s2b_by_kind"] == {}                                                 # under 2,000 units: not listed


def test_the_sales_check_command_reads_a_days_two_raw_files(tmp_path, capsys):
    from wowgold.cli import main

    a = comm([(1, 7, 19474, 44, "VERY_LONG"), (2, 7, 500, 45, "LONG")]).assign(ts="2026-11-29T10:26Z")
    b = comm([(2, 7, 380, 45, "LONG")]).assign(ts="2026-11-29T11:26Z")
    a.to_csv(tmp_path / "raw114_2026-11-29.csv.gz", index=False, compression="gzip")
    b.to_csv(tmp_path / "rawb114_2026-11-29.csv.gz", index=False, compression="gzip")
    assert main(["sales-check", "--first", str(tmp_path / "raw114_2026-11-29.csv.gz"),
                 "--second", str(tmp_path / "rawb114_2026-11-29.csv.gz")]) == 0
    out = capsys.readouterr().out
    assert "1.0 h between the snapshots" in out and "counted as sold: 19,594 units" in out
    assert "certain (taken from a listing still there): 120 = 1%" in out
    assert "whole listings gone from the bottom (sold or cancelled): 19,474 units in 1 listings" in out
    assert main(["sales-check", "--first", str(tmp_path / "rawb114_2026-11-29.csv.gz"),
                 "--second", str(tmp_path / "raw114_2026-11-29.csv.gz")]) == 2      # the wrong way round


def test_the_run_up_tests_rule_is_the_one_written_down_before_the_raids():
    """research/AGENDA.md, E1 (stated Nov 30, 2026; scored after Dec 8): does a rise already made count against an
    event's lift? The rule that turns the slopes into a verdict was fixed before any outcome existed; this keeps it
    fixed, and checks the slope on goods made to follow each answer."""
    import importlib.util

    import numpy as np

    path = Path(__file__).resolve().parent.parent / "research" / "studies" / "run_up_before_the_raids.py"
    spec = importlib.util.spec_from_file_location("run_up_before_the_raids", path)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    m.REPS = 300
    rng = np.random.default_rng(1)
    x = rng.normal(0.05, 0.3, 200)
    anchored = m.boot_slope(x, 0.3 - x + rng.normal(0, 0.1, 200), np.random.default_rng(2))     # what was made is gone
    as_now = m.boot_slope(x, 0.2 + rng.normal(0, 0.1, 200), np.random.default_rng(3))           # the rest comes anyway
    assert -1.1 < anchored["slope"] < -0.9 and anchored["slope_hi90"] < -0.25 and anchored["top_minus_bottom_third"] < -0.4
    assert abs(as_now["slope"]) < 0.1 and -0.25 < as_now["slope_lo90"] and as_now["slope_hi90"] < 0.25
    under = {"hi90": -0.2}
    assert m.verdict(anchored, as_now, under).startswith("anchor")
    assert m.verdict(anchored, anchored, {"hi90": 0.1}).startswith("every good comes back")   # raid or not: no anchor
    assert m.verdict(as_now, as_now, {"hi90": 0.1}).startswith("dropped")
    wide = dict(as_now, slope=-0.3, slope_lo90=-0.7, slope_hi90=0.1)
    assert m.verdict(wide, as_now, {"hi90": 0.1}).startswith("undecided")
    # x is frozen: 409 goods, three groups, and the file is not written twice
    frozen = pd.read_csv(m.FROZEN, keep_default_na=False)
    assert frozen["group"].value_counts().to_dict() == {"raid": 186, "control": 139, "raid_later": 84}
    assert m.BASE_DAYS == ["2026-11-22", "2026-11-23", "2026-11-24", "2026-11-25"] and str(m.PEAK_END) == "2026-12-08 15:00:00+00:00"


def test_the_buyers_order_check_counts_what_a_second_raw_pair_must_show():
    """research/AGENDA.md, S1: the sales count walks a good cheapest first and newest first at an equal price. The
    check behind it (0 of 3,727, 1,218 of 1,218, 155 of 2,946 on the Nov 29 pair) is a script with its bar written
    before a second pair existed."""
    import importlib.util

    path = Path(__file__).resolve().parent.parent / "research" / "studies" / "buyers_order.py"
    spec = importlib.util.spec_from_file_location("buyers_order", path)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    row = lambda i, item, qty, unit, tl="VERY_LONG": {"id": i, "item": item, "qty": qty, "unit": unit, "tl": tl}  # noqa: E731
    first = pd.DataFrame([row(1, 7, 20, 90), row(2, 7, 20, 100), row(3, 7, 20, 100), row(4, 7, 20, 100),
                          row(5, 7, 20, 100, "SHORT"), row(6, 7, 20, 100), row(9, 7, 20, 120)])
    # a buyer took the 90s, the newest two at 100 (ids 6 and 4... 4 in part), and nothing dearer or older
    second = pd.DataFrame([row(2, 7, 20, 100), row(3, 7, 20, 100), row(4, 7, 5, 100), row(9, 7, 20, 120)])
    r = m.check(first, second)
    assert r["goods_with_a_certain_fill"] == 1 and (r["cheaper_listings"], r["cheaper_unchanged"]) == (1, 0)
    assert (r["newer_at_the_fills_price"], r["newer_gone"]) == (2, 2)             # ids 5 and 6
    assert (r["older_long_dated_at_the_fills_price"], r["older_gone"]) == (2, 0)  # ids 2 and 3 stand
    assert r["verdict"] == "the order holds"
    # the other way round (the oldest went, the newest stands, a cheaper one untouched): the order does not hold
    wrong = pd.DataFrame([row(1, 7, 20, 90), row(4, 7, 5, 100), row(5, 7, 20, 100, "SHORT"), row(6, 7, 20, 100), row(9, 7, 20, 120)])
    w = m.check(first, wrong)
    assert w["cheaper_unchanged"] == 1 and w["newer_gone"] == 0 and w["older_gone"] == 2 and w["verdict"].startswith("the order does not hold")
    assert m.check(first, first) == {"goods_with_a_certain_fill": 0}



def test_what_resetters_made_bounds_the_cost_and_keeps_the_rule_written_before_the_numbers():
    """research/AGENDA.md, F2 (stated in full Nov 30, 2026, before its numbers): what did the people who buy out a
    good and relist it make? The cost of what they bought is not in the hourly rows, so the study bounds it from
    the book's columns; the bounds must hold the true cost of any book. The accounting and the rule that turns two
    readings into a verdict are fixed here as they were written down."""
    import importlib.util
    import math

    import numpy as np

    path = Path(__file__).resolve().parent.parent / "research" / "studies" / "what_resetters_made.py"
    spec = importlib.util.spec_from_file_location("what_resetters_made", path)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    assert (m.LEVEL, m.HOURS, m.THIN, m.MIN_RESETS, m.MIN_HOURS_BEFORE, m.DEPOSIT_24H) == (0.9, 24, 20.0, 30, 6, 0.60)

    # the bounds hold the true cost of the cheapest units of any book, and are exact where the columns are
    rng = np.random.default_rng(3)
    widths = []
    for _ in range(400):
        n = int(rng.integers(3, 30))
        base = int(rng.integers(20, 5000))
        unit = (base * rng.choice([1.0, 1.0, 1.03, 1.08, 1.2, 1.6, 2.5, 4.0], n) * rng.uniform(1.0, 1.04, n)).astype(int)
        qty = rng.integers(1, 40, n)
        stats = aggregate(pd.DataFrame({"item": 7, "unit": unit, "qty": qty})).loc[7]
        total = int(stats["qty"])
        bought = int(rng.integers(max(1, total // 4), total + 1))
        left, true, dearest = bought, 0, 0
        for i in np.argsort(unit, kind="stable"):
            take = min(left, int(qty[i]))
            if take:
                true, left, dearest = true + take * int(unit[i]), left - take, int(unit[i])
        low, high = m.cost_bounds(stats.to_dict(), bought, max(2 * int(unit.min()), dearest))
        assert low - 1 <= true <= high + 1, (low, true, high)
        widths.append(high / low)
    assert np.median(widths) < 1.5                                            # tight enough to be worth having
    flat = aggregate(pd.DataFrame({"item": 7, "unit": [100, 100, 104, 300], "qty": [5, 5, 10, 20]})).loc[7].to_dict()
    assert m.cost_bounds(flat, 20, 300) == (2040.0, 2040.0)                    # all within 10% of the lowest: exact
    assert m.cost_bounds(flat, 0, 300) == (0.0, 0.0)
    # ten more: all that is known of them is that they stood over the 25% band and cost no more than he relisted at
    assert m.cost_bounds(flat, 30, 300) == (2040.0 + 10 * 125, 2040.0 + 10 * 300)

    # what sold: bought 10 and relisted at 100. Four go in the next hour; in the one after three more go and
    # somebody is under 90, which ends it: the hour began at his level (kind) and did not end there (harsh)
    snaps = {k: 1.0 for k in range(30)} | {0: 0.0}
    rows = {5: (100.0, 10.0), 6: (100.0, 4.0), 7: (80.0, 3.0), 8: (100.0, 50.0)}
    f = m.follow(rows, snaps, 5, 100.0, 10.0, 0.5, 24)
    assert (f["kind_units"], f["kind_paid"], f["harsh_units"], f["harsh_paid"], f["fell"]) == (7.0, 700.0, 2.0, 200.0, 2)
    assert math.isnan(f["final"]) and f["blind"] == 0
    assert m.follow(rows, {k: 1.0 for k in range(20)}, 5, 100.0, 10.0, 1.0, 24) is None       # not seen to the end
    assert m.follow(rows, snaps, 5, 100.0, 10.0, 1.0, 6)["harsh_units"] == 4.0
    sold_out = m.follow({5: (100.0, 10.0), 6: (math.nan, 25.0)}, snaps, 5, 100.0, 10.0, 1.0, 24)   # the book emptied
    assert (sold_out["kind_units"], sold_out["harsh_units"], sold_out["fell"]) == (10.0, 10.0, None)
    blind = m.follow(rows, snaps | {6: 0.0}, 5, 100.0, 10.0, 1.0, 24)                # an hour whose sales were not counted
    assert (blind["kind_units"], blind["blind"]) == (3.0, 1)
    # F2b: he follows the market down while a sale still pays. With a break-even of 60 the hour that began at 80 counts
    # too, at 80, and the walk does not stop; with a break-even of 85 that hour is under water and only the first two count
    down = m.follow(rows, snaps, 5, 100.0, 10.0, 0.5, 24, level=60.0, stop=False)
    assert (down["kind_units"], down["kind_paid"], down["fell"]) == (10.0, 4 * 100 + 3 * 100 + 3 * 80, None)
    assert (down["harsh_units"], down["harsh_paid"]) == (2 + 1.5 + 6.5, 2 * 100 + 1.5 * 100 + 6.5 * 80)
    # the harsh reading of F2b pays the lower end of the hour: what he cancelled to post again lower was no sale at 100
    low_end = m.follow(rows, snaps, 5, 100.0, 10.0, 0.5, 24, level=60.0, stop=False, low_end=True)
    assert (low_end["harsh_paid"], low_end["kind_paid"]) == (2 * 100 + 1.5 * 80 + 6.5 * 80, down["kind_paid"])
    dear = m.follow(rows, snaps, 5, 100.0, 10.0, 0.5, 24, level=85.0, stop=False)
    assert (dear["kind_units"], dear["harsh_units"], dear["fell"]) == (7.0, 2.0, 2)
    assert (m.FLOOR_X, m.SHAPED_ON) == (1.05, "2026-11-28")
    # what it ended at: seven sold at 100 less the cut, three left at the 50 he paid (less the cut) and a deposit
    assert m.result(700.0, 7.0, 500.0, 10.0, math.nan, 0.05, 6.0) == pytest.approx(665 + 142.5 - 18 - 500)
    assert m.result(700.0, 7.0, 500.0, 10.0, 30.0, 0.05, 6.0) == pytest.approx(665 + 85.5 - 18 - 500)   # the market is lower
    assert m.result(700.0, 7.0, 500.0, 10.0, 400.0, 0.05, 6.0) == pytest.approx(665 + 142.5 - 18 - 500)  # never his own price
    assert m.result(0.0, 0.0, 500.0, 10.0, math.nan, 0.05, 6.0) == pytest.approx(-25 - 60)     # nothing sold: cut and deposit
    assert m.speed_before({1: (50.0, 2.0), 3: (50.0, 4.0)}, snaps, 7) == pytest.approx(24.0)   # 6 units in 6 measured hours
    assert m.speed_before({1: (50.0, 2.0)}, snaps, 6) is None                                 # five hours say too little

    # the rule for the verdict
    def day(n, kind, kind_won, harsh, harsh_won):
        return {"resets": n, "kind": {"median": kind, "won": kind_won}, "harsh": {"median": harsh, "won": harsh_won}}

    good, bad, between = day(40, 0.3, 0.7, 0.1, 0.6), day(40, -0.05, 0.3, -0.2, 0.2), day(40, 0.3, 0.7, -0.1, 0.4)
    houses = {111: 0.1, 113: 0.1, 114: 0.1, 116: 0.1, 117: 0.1, 120: 0.1, 124: -0.1}
    assert m.verdict({"a": good, "b": good}, good, houses) == "it pays"
    assert m.verdict({"a": good, "b": good}, good, houses | {114: -0.1}) == "undecided"        # his own house has to agree
    assert m.verdict({"a": good, "b": good}, good, houses | {111: -0.1}) == "undecided"        # and six of the seven
    assert m.verdict({"a": bad, "b": bad}, bad, houses) == "it does not pay"
    assert m.verdict({"a": good, "b": bad}, between, houses) == "undecided"
    assert m.verdict({"a": between, "b": between}, between, houses) == "undecided"             # kind above zero, harsh under
    assert m.verdict({"a": bad}, bad, houses) == "a first reading on one market day of resets, leaning: it does not pay"
    assert m.verdict({"a": good, "b": day(12, 0.3, 0.7, 0.1, 0.6)}, good, houses).startswith("a first reading")
    assert m.verdict({"a": day(12, 0.3, 0.7, 0.1, 0.6)}, {"resets": 0}, {}) == "too few resets of thin goods to say"

    # end to end on a made-up house: a good that sells one unit every other hour is bought out at hour 8 and relisted at 2.4x
    def snap(k, low, sold, new, book=((50, 10), (52, 10), (60, 10), (100, 10))):
        s = aggregate(pd.DataFrame({"item": 7, "unit": [u for u, _ in book], "qty": [q for _, q in book]})).loc[7].to_dict()
        s.update(ts=f"2026-11-28T{10 + k:02d}:26Z" if k < 14 else f"2026-11-29T{k - 14:02d}:26Z", item=7, sold_lo=sold, new_qty=new,
                 gap_h=1.0 if k else -1.0)
        assert s["min"] == low
        return s

    frame = pd.DataFrame([snap(k, 50, k % 2, 0) for k in range(8)]
                         + [snap(8, 120, 30, 30, ((120, 30), (125, 10)))]
                         + [snap(k, 120, 2 if k < 12 else 0, 0, ((120, 30), (125, 10))) for k in range(9, 34)])
    frame["ts"] = pd.to_datetime(frame["ts"], utc=True)
    frame["k"] = ((frame["ts"] - frame["ts"].min()).dt.total_seconds() / 3600).round().astype(int)
    events, seen = m.house_events(frame, 114, {7: 10.0})
    assert seen == {"snapshots": 34, "resets": 1, "no_book_the_hour_before": 0} and len(events) == 1
    e = events[0]
    assert (e["day"], e["bought"], e["listings_before"], e["jump"]) == ("2026-11-28", 30.0, 4.0, 2.4)
    assert e["speed"] == pytest.approx(24 * 4 / 7)                               # four units in seven measured hours
    # he paid 500 + 520 + 600 = 1,620: the two layers within 10% are known (1,020), the third only as 55 to 62.5 a unit
    assert (e["cost_low"], e["cost_high"]) == (1020 + 10 * 55, 1020 + 10 * 62.5)
    assert (e["kind_units_24"], e["harsh_units_24"]) == (6.0, 6 * 0.75)          # 30 of the 40 listed afterwards were his
    kind = (6 * 120 * 0.95 + 24 * (1570 / 30) * 0.95 - math.floor(24 * 0.6 * 10) - 1570) / 1570
    harsh = (4.5 * 120 * 0.95 + 25.5 * (1645 / 30) * 0.95 - math.floor(25.5 * 0.6 * 10) - 1645) / 1645
    assert e["kind_24"] == pytest.approx(kind) and e["harsh_24"] == pytest.approx(harsh) and math.isnan(e["fell_24"])
    assert e["kind_6"] == pytest.approx(kind)                                    # all six sold in the first three hours
    assert e["floor"] is False and e["kind_down_24"] == pytest.approx(kind)       # bought at 5.2x the merchant's 10c
    assert m.house_events(frame, 114, {7: 51.0})[0][0]["floor"] is True           # a merchant paying 51c: a floor sweep
    assert m.study(pd.DataFrame(events))["thin_goods_24h"]["verdict"] == "too few resets of thin goods to say"
