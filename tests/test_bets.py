"""The owner's real wagers, recorded as he made them (the Nov 28 reevaluation).

His first two wagers were checked against the game's mail: 80 Small Eggs for 1g 48s 46c and 500 Thorium Shells for
2g 30s. The log had both purchases to the copper; the books built on it did not: the egg cost was rounded down to a
per-unit price, both bets carried targets he never clicked (the latest suggestion logged for the item, not the card he
placed), and no screen showed what he held, paid, or stood to gain."""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

import pandas as pd

from wowgold import inbox, ledger, pipeline, site
from wowgold.money import fmt
from wowgold.store import Store

REPO = Path(__file__).resolve().parents[1]
NOW = datetime(2026, 11, 28, 21, 0, tzinfo=timezone.utc)
T_EGGS, T_SHELLS = 1795848314, 1795848398          # 06:45:14 and 06:46:38 UTC on Nov 28
EVENTS = [
    {"c": "Main", "e": "buy", "item": 6889, "key": "b-eggs", "qty": 80, "t": T_EGGS, "total": 14846, "unit": 185},
    {"c": "Main", "e": "buy", "item": 15997, "key": "b-shells", "qty": 500, "t": T_SHELLS, "total": 23000, "unit": 46},
]
# what autolink wrote on Nov 28: the latest suggestion logged for each item, at the rounded per-unit price
AUTOBETS = [
    {"event_key": "b-eggs", "item": 6889, "name": "Small Egg", "qty": 80, "entry": 185, "target": 450,
     "target_date": "2026-12-23T15:00:00+00:00", "suggestion": "scout:winter-veil-eggs", "kind": "scout",
     "opened": "2026-11-28T06:45:14+00:00", "status": "open"},
    {"event_key": "b-shells", "item": 15997, "name": "Thorium Shells", "qty": 500, "entry": 46, "target": 123,
     "target_date": "2026-12-08T15:00:00+00:00", "suggestion": "event:15997:2026-11-27", "kind": "event",
     "opened": "2026-11-28T06:46:38+00:00", "status": "open"},
]
# his two Place clicks, a few seconds after each purchase (no terms: the addon didn't send them yet)
DECISIONS = [
    {"wager": "event:6889:2026-11-28", "action": "place", "at": "2026-11-28T06:45:40+00:00", "source": "addon", "uid": "u1"},
    {"wager": "event:15997:2026-11-28", "action": "place", "at": "2026-11-28T06:46:50+00:00", "source": "addon", "uid": "u2"},
    {"wager": "event:8838:2026-11-28", "action": "skip", "at": "2026-11-28T06:47:00+00:00", "source": "addon", "uid": "u3"},
]
INV = {"chars": {"Main": {"name": "Main", "mail": {"items": {"6889": 80, "15997": 500}}}}}
VIEW = pd.DataFrame.from_dict({6889: dict(name="Small Egg", min=254, mkt=282),
                               15997: dict(name="Thorium Shells", min=42, mkt=44)}, orient="index")


def _store(tmp_path, events=EVENTS, autobets=AUTOBETS):
    store = Store(tmp_path / "data", tmp_path / "cache")
    store.append_jsonl("ledger/events/2026-11.jsonl", events)
    store.append_jsonl("ledger/autobets.jsonl", autobets)
    return store


def _bets(tmp_path, inv=INV, decisions=DECISIONS, **kw):
    store = _store(tmp_path, **kw)
    ev = ledger.load_events(store)
    legacy = ledger.load_placed_terms(REPO / "ledger" / "placed_terms.yaml")
    return ledger.open_auto_bets(ledger.load_autobets(store, ev, decisions, legacy), inv), ev


def test_a_bet_costs_what_the_mail_says_and_carries_the_card_he_placed(tmp_path):
    bets, _ = _bets(tmp_path)
    eggs, shells = (next(b for b in bets if b["item"] == i) for i in (6889, 15997))
    # the mail's Amount Paid, not 80 x the rounded 1s 85c (46c short)
    assert ledger.bet_cost(eggs) == 14846 and ledger.bet_cost(shells) == 23000
    assert ledger.exposure(bets) == 37846
    # the card he clicked, with the terms it showed then (ledger/placed_terms.yaml for these first two)
    assert (eggs["suggestion"], eggs["kind"], eggs["target"], eggs["target_date"], eggs["p_hit"]) == \
        ("event:6889:2026-11-28", "event", 1066, "2026-12-22", 0.154)
    assert (shells["suggestion"], shells["target"], shells["target_date"], shells["p_hit"]) == \
        ("event:15997:2026-11-28", 88, "2026-12-08", 0.443)
    assert eggs["terms"] == shells["terms"] == "placed" and eggs["card_entry"] == 194
    # with half the shells sold, the half still held costs half
    half, _ = _bets(tmp_path / "half", inv={"chars": {"Main": {"name": "Main", "bags": {"items": {"6889": 80, "15997": 250}}}}})
    assert ledger.exposure(half) == 14846 + 11500


def test_without_a_placed_card_a_purchase_stays_linked_to_its_suggestion(tmp_path):
    bets, _ = _bets(tmp_path, decisions=[])
    eggs = next(b for b in bets if b["item"] == 6889)
    assert eggs["suggestion"] == "scout:winter-veil-eggs" and eggs["target"] == 450 and "terms" not in eggs
    assert ledger.bet_cost(eggs) == 14846          # the real cost needs no decision
    # a Place a week earlier, or on another item, is not this purchase's card
    far = [{"wager": "event:6889:2026-11-20", "action": "place", "at": "2026-11-20T06:45:40+00:00"},
           {"wager": "event:15997:2026-11-28", "action": "place", "at": "2026-11-28T06:45:40+00:00"}]
    assert ledger.placed_decision(eggs, far) is None
    # a skip is never the card he placed
    assert ledger.placed_decision(eggs, [dict(DECISIONS[0], action="skip")]) is None


def test_terms_sent_with_the_click_win_and_only_sane_numbers_pass():
    bet = dict(AUTOBETS[0])
    d = [dict(DECISIONS[0], terms={"entry": 200, "target": 900, "by": "2026-12-20", "p_hit": 0.2, "qty": 40})]
    got = ledger._with_placed(bet, d, {"event:6889:2026-11-28": {"target": 1066}})
    assert (got["target"], got["target_date"], got["p_hit"], got["card_qty"]) == (900, "2026-12-20", 0.2, 40)
    # the addon sends the day as an epoch; junk in a SavedVariables file is dropped
    assert ledger.clean_terms({"target": 88, "by": 1796731200, "p_hit": 0.443, "entry": 47}) == \
        {"entry": 47, "target": 88, "p_hit": 0.443, "by": "2026-12-08"}
    assert ledger.clean_terms({"target": "88"}) is None and ledger.clean_terms({"entry": 5}) is None
    assert ledger.clean_terms({"target": 88, "p_hit": 7, "qty": -3, "by": "soon"}) == {"target": 88}
    assert ledger.clean_terms("target=88") is None


def test_the_bet_book_shows_paid_now_and_break_even(tmp_path):
    bets, ev = _bets(tmp_path)
    book = ledger.bet_book(bets, VIEW, 0.05, INV, ev, NOW, ZoneInfo("America/Phoenix"))
    shells, eggs = book
    assert (shells["name"], shells["qty"], shells["cost"], shells["each"]) == ("Thorium Shells", 500, 23000, 46.0)
    assert (eggs["cost"], eggs["each"]) == (14846, 185.6)
    # sold at the lowest listing, after the 5% cut
    assert eggs["value"] == round(254 * 80 * 0.95) and eggs["gain"] == eggs["value"] - 14846 > 0
    assert shells["gain"] == round(42 * 500 * 0.95) - 23000 < 0
    # the first price that pays back the cost after the cut
    assert eggs["breakeven"] == 196 and shells["breakeven"] == 49
    assert 196 * 80 * 0.95 >= 14846 > 195 * 80 * 0.95
    assert (eggs["target"], eggs["by"], eggs["p_hit"], eggs["terms"]) == (1066, "2026-12-22", 0.154, "placed")
    # still in the mailbox: auction mail runs out 30 days after the purchase, on the owner's calendar (06:45 UTC on
    # Dec 28 is the evening of Dec 27 in Phoenix)
    assert (eggs["in_mail"], eggs["mail_by"]) == (80, "2026-12-27")
    # the addon's own reading of the mail wins when it has one
    inv = {"chars": {"Main": {"name": "Main", "mail": {"items": {"6889": 80}, "expires": {"6889": 1798000000}},
                              "bags": {"items": {"15997": 500}}}}}
    b2 = ledger.bet_book(ledger.open_auto_bets(bets, inv), VIEW, 0.05, inv, ev, NOW, ZoneInfo("America/Phoenix"))
    assert next(r for r in b2 if r["item"] == 6889)["mail_by"] == "2026-12-22"
    assert "mail_by" not in next(r for r in b2 if r["item"] == 15997)          # out of the mail: nothing to warn about


def test_a_sold_wager_settles_with_what_it_brought(tmp_path):
    sold = [
        # 300 shells sold in two lots after the purchase; a sale from before it is not this wager's
        {"c": "Main", "e": "sold", "item": 15997, "key": "s0", "qty": 100, "t": T_SHELLS - 3600, "net": 9000, "name": "Thorium Shells"},
        {"c": "Main", "e": "sold", "item": 15997, "key": "s1", "qty": 200, "t": T_SHELLS + 86400, "net": 10000, "name": "Thorium Shells"},
        # read from its mail with no item id: matched by name
        {"c": "Main", "e": "sold", "key": "s2", "qty": 100, "t": T_SHELLS + 2 * 86400, "net": 5500, "name": "Thorium Shells"},
    ]
    inv = {"chars": {"Main": {"name": "Main", "bags": {"items": {"6889": 80, "15997": 200}}}}}
    bets, ev = _bets(tmp_path, inv=inv, events=EVENTS + sold)
    shells = next(b for b in ledger.bet_results(bets, ev) if b["item"] == 15997)
    assert (shells["qty"], shells["sold_qty"], shells["sold_net"], shells["unaccounted"]) == (200, 300, 15500, 0)
    assert shells["realized"] == 15500 - 300 * 46          # +17s on the 300 sold
    row = next(r for r in ledger.bet_book(bets, VIEW, 0.05, inv, ev, NOW) if r["item"] == 15997)
    assert row["open"] and row["cost"] == 200 * 46 and row["sold_qty"] == 300 and row["realized"] == 1700
    # all gone: 300 sold, 200 with no sale logged (used, or sold to a merchant)
    gone = {"chars": {"Main": {"name": "Main", "bags": {"items": {"6889": 80}}}}}
    bets, ev = _bets(tmp_path / "gone", inv=gone, events=EVENTS + sold)
    row = next(r for r in ledger.bet_book(bets, VIEW, 0.05, gone, ev, NOW) if r["item"] == 15997)
    assert not row["open"] and (row["cost"], row["sold_qty"], row["unaccounted"], row["realized"]) == (23000, 300, 200, 1700)
    assert ledger.exposure(bets) == 14846
    words = ledger.bet_words(row, fmt)
    assert "settled" in words and "sold 300 for 1g 55s" in words and "+17s" in words and "200 left your bags unsold" in words
    # a settled wager leaves the book after a while
    late = datetime(2027, 2, 1, tzinfo=timezone.utc)
    assert [r["item"] for r in ledger.bet_book(bets, VIEW, 0.05, gone, ev, late)] == [6889]


def test_a_sale_mails_deposit_refund_is_not_profit(tmp_path):
    """Audit, Dec 15: an "Auction successful" mail pays the price after the cut AND hands back the listing's deposit
    (net = gross - cut + deposit). The deposit was his own gold, paid at the post, so a wager's sale brought the net
    less that deposit. Counted as proceeds, his wagers' realized profit read 15s 69c too high on Dec 14."""
    sold = [{"c": "Main", "e": "sold", "item": 15997, "key": "s1", "qty": 200, "t": T_SHELLS + 86400, "net": 10050,
             "cut": 526, "deposit": 50, "invoice": "seller", "name": "Thorium Shells"}]
    inv = {"chars": {"Main": {"name": "Main", "bags": {"items": {"6889": 80, "15997": 300}}}}}
    bets, ev = _bets(tmp_path, inv=inv, events=EVENTS + sold)
    shells = next(b for b in ledger.bet_results(bets, ev) if b["item"] == 15997)
    assert (shells["sold_qty"], shells["sold_net"]) == (200, 10000)
    assert shells["realized"] == 10000 - 200 * 46


def test_what_he_posted_is_on_the_auction_house_not_lost(tmp_path):
    """Nov 30, 10:26 am: he posted 80 eggs at 4s 49c and 500 shells at 30c. The addon's list of his auctions was read
    when the auction house opened and written again, empty, when it closed, so the next plan said both wagers were
    settled with their units "left your bags with no sale logged". His own post log knows better."""
    t0 = 1796059600                                              # Nov 30, 17:26:40 UTC
    posts = [
        {"c": "Main", "e": "post", "item": 15997, "key": "p1", "qty": 500, "unit": 30, "dur": 2, "t": t0, "commodity": True},
        {"c": "Main", "e": "posted", "id": 9001, "key": "p1b", "t": t0 + 1},
        {"c": "Main", "e": "post", "item": 6889, "key": "p2", "qty": 80, "unit": 449, "dur": 2, "t": t0 + 30, "commodity": True},
        {"c": "Main", "e": "posted", "id": 9002, "key": "p2b", "t": t0 + 31},
        # an old listing that ran out before the mailbox was last read: the mail scan is the truth about it
        {"c": "Main", "e": "post", "item": 6889, "key": "p0", "qty": 40, "unit": 300, "dur": 1, "t": t0 - 86400},
    ]
    empty = {"chars": {"Main": {"name": "Main", "bags": {"at": t0 - 60, "items": {}}, "mail": {"at": t0 - 120, "items": {}},
                               "auctions": {"at": t0 + 90, "list": []}}}}
    store = _store(tmp_path, events=EVENTS + posts)
    ev = ledger.load_events(store)
    now = datetime.fromtimestamp(t0 + 3600, timezone.utc)
    inv = ledger.with_posted_auctions(empty, ev, now)
    assert empty["chars"]["Main"]["auctions"]["list"] == []                         # the synced file is not touched
    up = ledger.listed_units(inv)
    assert up[15997] == {"qty": 500, "unit": 30, "until": "2026-12-01T01:26+00:00"} and up[6889]["qty"] == 80 and up[6889]["unit"] == 449
    legacy = ledger.load_placed_terms(REPO / "ledger" / "placed_terms.yaml")
    bets = ledger.open_auto_bets(ledger.load_autobets(store, ev, DECISIONS, legacy), inv)
    book = {r["item"]: r for r in ledger.bet_book(bets, VIEW, 0.05, inv, ev, now, ZoneInfo("America/Phoenix"))}
    eggs = book[6889]
    assert eggs["open"] and (eggs["qty"], eggs["listed"], eggs["listed_unit"]) == (80, 80, 449) and "unaccounted" not in eggs
    assert eggs["listed_until_text"] == "Nov 30, 6:27 pm"                          # in his own time (Phoenix)
    words = ledger.bet_words(eggs, fmt)
    assert "All on the auction house at 4s 49c until Nov 30, 6:27 pm." in words and "sell list" not in words
    # the plan has no line for what is already listed
    from wowgold import plan as P

    class S(dict):
        def get(self, k, default=None):
            cur = self
            for part in k.split("."):
                if not isinstance(cur, dict) or part not in cur:
                    return default
                cur = cur[part]
            return cur

    pf = ledger.portfolio(inv, VIEW, ev, {}, 0.05)
    assert {p["item"]: p["listed"] for p in pf["positions"]} == {6889: 80, 15997: 500}
    s = S({"game": {"fees": {"faction_cut": 0.05}}})
    plan = P.build_plan(s, now, VIEW.assign(band_pos=0.5, sold_day_lo=float("nan"), vendor_sell=4, vendor_buy=float("nan")),
                        pd.DataFrame(), pf, [], [], [], [], bets, [], [], now, meta={}, level=37)
    assert plan["sell"] == [] and plan["hold"] == []
    # 200 shells sell: 300 stay listed. A cancel he asked for takes its listing out.
    more = [{"c": "Main", "e": "sold", "item": 15997, "key": "s9", "qty": 200, "t": t0 + 1800, "net": 5700, "name": "Thorium Shells"},
            {"c": "Main", "e": "cancelled_now", "id": 9002, "key": "c9", "t": t0 + 2000, "asked": True}]
    ev2 = ledger.load_events(_store(tmp_path / "b", events=EVENTS + posts + more))
    up = ledger.listed_units(ledger.with_posted_auctions(empty, ev2, now))
    assert up[15997]["qty"] == 300 and 6889 not in up
    # the same event without his click is a buyer taking part of the stack (it fires once per buyer): still listed
    more[1] = dict(more[1], asked=False)
    ev3 = ledger.load_events(_store(tmp_path / "c", events=EVENTS + posts + more))
    assert ledger.listed_units(ledger.with_posted_auctions(empty, ev3, now))[6889]["qty"] == 80
    # after the eight hours: on its way back until the mailbox has been read; then the mail scan decides
    late = datetime.fromtimestamp(t0 + 9 * 3600, timezone.utc)
    assert ledger.listed_units(ledger.with_posted_auctions(empty, ev, late))[6889]["qty"] == 80
    read = {"chars": {"Main": dict(empty["chars"]["Main"], mail={"at": t0 + 9 * 3600 - 60, "items": {"6889": 80}})}}
    assert ledger.listed_units(ledger.with_posted_auctions(read, ev, late)) == {}
    # what the addon's own list already shows is not counted twice
    seen = {"chars": {"Main": dict(empty["chars"]["Main"], auctions={"at": t0 + 90, "list": [{"id": 9002, "item": 6889, "qty": 80, "unit": 449}]})}}
    assert ledger.listed_units(ledger.with_posted_auctions(seen, ev, now))[6889]["qty"] == 80


def test_a_listing_the_house_no_longer_shows_was_bought(tmp_path):
    """Nov 30: he posted 80 Small Eggs at 4s 49c at 10:27 am (17:27 UTC) for eight hours. The 18:26 UTC snapshot
    showed the lowest egg at 4s 80c. A snapshot holds every auction of the house, so his was gone: bought, an hour
    in. The plan would have called them listed until 6:27 pm and "on the way back" after it, until he opened the
    mailbox. The shells stand at the lowest price (30c): that says nothing, and they stay listed."""
    t_shells, t_eggs = 1796059575, 1796059626                                   # 17:26:15 and 17:27:06 UTC
    posts = [
        {"c": "Main", "e": "post", "item": 15997, "key": "p1", "qty": 500, "unit": 30, "dur": 2, "t": t_shells, "commodity": True},
        {"c": "Main", "e": "posted", "id": 9001, "key": "p1b", "t": t_shells + 1},
        {"c": "Main", "e": "post", "item": 6889, "key": "p2", "qty": 80, "unit": 449, "dur": 2, "t": t_eggs, "commodity": True},
        {"c": "Main", "e": "posted", "id": 9002, "key": "p2b", "t": t_eggs + 1},
    ]
    bare = {"chars": {"Main": {"name": "Main", "bags": {"at": t_eggs + 60, "items": {}}, "mail": {"at": t_shells - 600, "items": {}},
                              "auctions": {"at": t_eggs + 70, "list": []}}}}
    store = _store(tmp_path, events=EVENTS + posts)
    ev = ledger.load_events(store)
    now = datetime(2026, 11, 30, 18, 40, tzinfo=timezone.utc)
    listed = ledger.with_posted_auctions(bare, ev, now)

    def rows(*r):
        return pd.DataFrame([{"ts": pd.Timestamp(ts, tz="UTC"), "item": i, "min": m} for ts, i, m in r])

    lows = rows(("2026-11-30 17:26", 6889, 400), ("2026-11-30 17:26", 15997, 30),      # drawn before the posts
                ("2026-11-30 18:26", 6889, 480), ("2026-11-30 18:26", 15997, 30))
    inv = ledger.gone_from_the_house(listed, lows, now)
    ch = inv["chars"]["Main"]
    assert [(a["item"], a["qty"]) for a in ch["auctions"]["list"]] == [(15997, 500)]         # the shells: still listed
    assert ch["sold_seen"] == [{"item": 6889, "qty": 80, "unit": 449, "posted": "2026-11-30T17:27:06+00:00",
                                "at": "2026-11-30T18:26+00:00", "low": 480}]
    assert len(listed["chars"]["Main"]["auctions"]["list"]) == 2 and "sold_seen" not in listed["chars"]["Main"]   # input kept
    legacy = ledger.load_placed_terms(REPO / "ledger" / "placed_terms.yaml")
    bets = ledger.open_auto_bets(ledger.load_autobets(store, ev, DECISIONS, legacy), inv)
    book = {r["item"]: r for r in ledger.bet_book(bets, VIEW, 0.05, inv, ev, now, ZoneInfo("America/Phoenix"))}
    eggs, shells = book[6889], book[15997]
    assert shells["open"] and shells["listed"] == 500 and "sold_seen" not in shells
    assert not eggs["open"] and eggs["sold_qty"] == 80 and eggs["unaccounted"] == 0
    assert eggs["sold_net"] == round(80 * 449 * 0.95) == 34124 and eggs["realized"] == 34124 - 14846
    assert eggs["sold_seen"] == {"qty": 80, "unit": 449, "low": 480, "at": "2026-11-30T18:26+00:00", "at_text": "11:26 am"}
    words = ledger.bet_words(eggs, fmt)
    assert "settled. Paid 1g 48s 46c (1s 86c each), sold 80 for 3g 41s 24c after the cut: +1g 92s." in words
    assert ("Sold by the look of the auction house: at 11:26 am the lowest listing stood at 4s 80c, above your 4s 49c, "
            "so yours was gone. The mail will say for certain.") in words
    assert ledger.exposure(bets) == 23000                                                     # the shells only
    # too soon after the post, after the listing's end, at his own price, or an item with no row: nothing is said
    later = datetime(2026, 12, 1, 2, 0, tzinfo=timezone.utc)
    for quiet in (rows(("2026-11-30 17:40", 6889, 480)), rows(("2026-12-01 01:28", 6889, 480)),
                  rows(("2026-11-30 18:26", 6889, 449)), rows(("2026-11-30 18:26", 2589, 480))):
        assert "sold_seen" not in ledger.gone_from_the_house(listed, quiet, later)["chars"]["Main"]
    # once the mail has been read the sale is an event of its own: the post is used up and nothing is said twice
    sale = [{"c": "Main", "e": "sold", "item": 6889, "key": "s9", "qty": 80, "net": 34124, "t": t_eggs + 7000}]
    store2 = _store(tmp_path / "after", events=EVENTS + posts + sale)
    ev2 = ledger.load_events(store2)
    inv2 = ledger.gone_from_the_house(ledger.with_posted_auctions(bare, ev2, now), lows, now)
    assert "sold_seen" not in inv2["chars"]["Main"]
    bets2 = ledger.open_auto_bets(ledger.load_autobets(store2, ev2, DECISIONS, legacy), inv2)
    eggs2 = {r["item"]: r for r in ledger.bet_book(bets2, VIEW, 0.05, inv2, ev2, now)}[6889]
    assert eggs2["sold_qty"] == 80 and eggs2["sold_net"] == 34124 and "sold_seen" not in eggs2


def test_the_game_s_cancel_event_is_a_sale_until_a_mail_says_otherwise(tmp_path):
    """Nov 30: the alt posted five goods and the game's AUCTION_CANCELED came for four of them within a minute; the
    sale mails came an hour later. The event fires when an auction leaves his list for any reason: those listings were
    sold, not cancelled. A stack of 4 sold 2 at a time (one event per buyer). Before the mail is read an older row
    says "sold or cancelled"; a row of the addon from Dec 2 says whether he clicked cancel."""
    t = 1796074431                                                              # Nov 30, 21:33:51 UTC
    ev = [{"c": "Alt", "e": "post", "item": 4339, "key": "a1", "qty": 1, "unit": 2999, "dur": 2, "t": t, "commodity": True},
          {"c": "Alt", "e": "posted", "id": 906, "key": "a1b", "t": t + 1},
          {"c": "Alt", "e": "post", "item": 4305, "key": "a2", "qty": 4, "unit": 895, "dur": 2, "t": t + 7, "commodity": True},
          {"c": "Alt", "e": "posted", "id": 173, "key": "a2b", "t": t + 8},
          {"c": "Alt", "e": "cancelled_now", "id": 173, "key": "g1", "t": t + 14},
          {"c": "Alt", "e": "cancelled_now", "id": 906, "key": "g2", "t": t + 55}]
    inv = {"chars": {"Alt": {"name": "Alt", "mail": {"at": t - 600, "items": {}}, "auctions": {"at": t - 600, "list": []}}}}
    now = datetime.fromtimestamp(t + 1800, timezone.utc)
    got = ledger.with_posted_auctions(inv, ledger.load_events(_store(tmp_path / "a", events=ev)), now)
    assert ledger.listed_units(got) == {4305: {"qty": 4, "unit": 895, "until": "2026-12-01T05:33+00:00"}}
    assert got["chars"]["Alt"]["gone_unmailed"] == [{"item": 4339, "qty": 1, "unit": 2999, "posted": "2026-11-30T21:33:51+00:00",
                                                     "at": "2026-11-30T21:34+00:00", "status": "sold or cancelled"}]
    # the addon of Dec 2 knows he did not click cancel: a sale
    ev2 = [dict(e, asked=False) if e["e"] == "cancelled_now" else e for e in ev]
    got2 = ledger.with_posted_auctions(inv, ledger.load_events(_store(tmp_path / "b", events=ev2)), now)
    assert got2["chars"]["Alt"]["gone_unmailed"][0]["status"] == "sold"
    # the mailbox read after the sale's mail was due: the mail scan has said what it was, nothing is left waiting
    read = {"chars": {"Alt": dict(inv["chars"]["Alt"], mail={"at": t + 2 * 3600, "items": {}})}}
    later = datetime.fromtimestamp(t + 2 * 3600 + 60, timezone.utc)
    assert "gone_unmailed" not in ledger.with_posted_auctions(read, ledger.load_events(_store(tmp_path / "e", events=ev)),
                                                             later)["chars"]["Alt"]
    # the mails: the bar's sale and half of the stack; nothing is left waiting, the other half is still listed
    mails = [{"c": "Alt", "e": "sold", "item": 4339, "key": "m1", "qty": 1, "net": 3100, "t": t + 5078},
             {"c": "Alt", "e": "sold", "item": 4305, "key": "m2", "qty": 2, "net": 1941, "t": t + 5078}]
    got3 = ledger.with_posted_auctions(inv, ledger.load_events(_store(tmp_path / "c", events=ev + mails)),
                                       datetime.fromtimestamp(t + 5100, timezone.utc))
    assert ledger.listed_units(got3) == {4305: {"qty": 2, "unit": 895, "until": "2026-12-01T05:33+00:00"}}
    assert "gone_unmailed" not in got3["chars"]["Alt"]
    # the event at a listing's end is the game ending it: on its way back by mail, not sold
    end = [dict(ev[0]), dict(ev[1]), {"c": "Alt", "e": "cancelled_now", "id": 906, "key": "g9", "t": t + 8 * 3600}]
    got4 = ledger.with_posted_auctions(inv, ledger.load_events(_store(tmp_path / "d", events=end)),
                                       datetime.fromtimestamp(t + 8 * 3600 + 60, timezone.utc))
    assert ledger.listed_units(got4)[4339]["qty"] == 1 and "gone_unmailed" not in got4["chars"]["Alt"]


def test_a_post_of_several_pieces_of_gear_is_one_auction_a_piece_at_the_buyout(tmp_path):
    """Dec 1: 31 writs listed at 31s each were logged "unit 100, buyout 3100" (the buyout over the pieces). The game
    made 31 auctions, each one piece at the buyout. Read as logged, every snapshot showed the lowest writ above his
    "1s" and called them bought at once."""
    t = 1796165778                                                              # Dec 1, 22:56:18 UTC
    ev = [{"c": "Main", "e": "post", "item": 264121, "key": "w", "qty": 3, "unit": 1033, "buyout": 3100, "dur": 2, "t": t}]
    ev += [{"c": "Main", "e": "posted", "id": 800 + k, "key": f"w{k}", "t": t + 1 + k} for k in range(3)]
    # a non-commodity stack that made one auction keeps the buyout over the stack
    ev += [{"c": "Main", "e": "post", "item": 999, "key": "s", "qty": 5, "unit": 100, "buyout": 500, "dur": 2, "t": t + 60},
           {"c": "Main", "e": "posted", "id": 900, "key": "s1", "t": t + 61}]
    loaded = ledger.load_events(_store(tmp_path, events=ev))
    posts = loaded[loaded["e"] == "post"].set_index("item")
    assert (posts.at[264121, "unit"], posts.at[264121, "auctions"]) == (3100, 3)
    assert (posts.at[999, "unit"], posts.at[999, "auctions"]) == (100, 1)
    # a row of the addon from Dec 2 already says it: kept as it is
    assert ledger.gear_post(3, 3100, 3100, None, 3) == (3, 3100)
    assert ledger.gear_post(3, 1033, 3100, None, None) == (3, 3100)
    assert ledger.gear_post(20, 30, None, True, None) == (1, 30)
    inv = {"chars": {"Main": {"name": "Main", "mail": {"at": t - 600, "items": {}}, "auctions": {"at": t - 600, "list": []}}}}
    now = datetime.fromtimestamp(t + 3600, timezone.utc)
    listed = ledger.with_posted_auctions(inv, loaded, now)
    assert ledger.listed_units(listed)[264121] == {"qty": 3, "unit": 3100, "until": "2026-12-02T06:56+00:00"}
    assert len([a for a in listed["chars"]["Main"]["auctions"]["list"] if a["item"] == 264121]) == 3
    lows = pd.DataFrame([{"ts": pd.Timestamp("2026-12-01 23:56", tz="UTC"), "item": 264121, "min": 3100}])
    assert "sold_seen" not in ledger.gone_from_the_house(listed, lows, now)["chars"]["Main"]   # his own 31s is the low
    # one writ bought before its end: two stay listed
    one = ev + [{"c": "Main", "e": "cancelled_now", "id": 801, "key": "g", "t": t + 900}]
    got = ledger.with_posted_auctions(inv, ledger.load_events(_store(tmp_path / "b", events=one)), now)
    assert ledger.listed_units(got)[264121]["qty"] == 2
    assert [(g["qty"], g["unit"]) for g in got["chars"]["Main"]["gone_unmailed"]] == [(1, 3100)]


def test_one_line_says_a_wager_the_same_way_everywhere(tmp_path):
    bets, ev = _bets(tmp_path)
    eggs = next(r for r in ledger.bet_book(bets, VIEW, 0.05, INV, ev, NOW, ZoneInfo("America/Phoenix")) if r["item"] == 6889)
    assert ledger.bet_words(eggs, fmt) == (
        "Small Egg ×80: paid 1g 48s 46c (1s 86c each). Lowest listing 2s 54c: +44s 58c if sold now. Break-even 1s 96c. "
        "You placed: 15% chance of 10s 66c by Dec 22. In your mail until Dec 27: take them out before then.")


def test_a_place_click_keeps_the_terms_its_card_showed(tmp_path):
    store = Store(tmp_path / "data", tmp_path / "cache")
    store.write_json("state/wagers.json", {"wagers": [
        {"id": "event:15997:2026-11-28", "item": 15997, "entry": 47, "target": 88, "by": "2026-12-08", "p_hit": 0.443, "qty": 213},
        {"id": "event:6889:2026-11-28", "item": 6889, "entry": 194, "target": 1066, "by": "2026-12-22", "p_hit": 0.154, "qty": 51}]})
    # from the addon: the click's own numbers (the card on file may already be a newer issue)
    n = ledger._merge_decisions(store, [{"uid": "addon:Main:1795848400:1", "kind": "wager", "target": "event:6889:2026-11-28",
                                         "action": "place", "at": 1795848400, "by": "Main",
                                         "terms": {"e": 190, "t": 1000, "by": 1797940800, "ph": 0.2, "q": 40}}])
    assert n == 1 and inbox.load(store)[0]["terms"] == {"entry": 190, "target": 1000, "qty": 40, "p_hit": 0.2, "by": "2026-12-22"}
    # from Discord: no terms on the tick, so the card as it stands is stamped on it
    inbox.append(store, [{"uid": "discord:1", "source": "discord", "kind": "wager", "target": "event:15997:2026-11-28",
                          "action": "place", "at": "2026-11-28T06:46:50+00:00", "by": "owner"},
                         {"uid": "discord:2", "source": "discord", "kind": "wager", "target": "event:15997:2026-11-28",
                          "action": "skip", "at": "2026-11-28T07:00:00+00:00", "by": "owner"}])
    for d in inbox.pending(store):
        inbox._wager(store, d, NOW)
    log = {r["uid"]: r for r in store.read_jsonl(inbox.WAGER_LOG)}
    assert log["addon:Main:1795848400:1"]["terms"]["target"] == 1000 and log["addon:Main:1795848400:1"]["terms_from"] == "click"
    assert log["discord:1"]["terms"] == {"entry": 47, "target": 88, "qty": 213, "p_hit": 0.443, "by": "2026-12-08"}
    assert log["discord:1"]["terms_from"] == "card"
    assert "terms" not in log["discord:2"]                 # a skip has nothing to keep
    # and the ledger scores the purchase against those, with no terms file
    store.append_jsonl("ledger/events/2026-11.jsonl", EVENTS)
    store.append_jsonl("ledger/autobets.jsonl", AUTOBETS)
    bets = ledger.load_autobets(store, ledger.load_events(store), store.read_jsonl(inbox.WAGER_LOG), {})
    assert {b["item"]: (b["target"], b.get("terms")) for b in bets} == {6889: (1000, "placed"), 15997: (88, "placed")}


def test_todays_estimates_come_from_the_cards_and_their_folded_twins():
    cards = [{"id": "event:6889:2026-11-28", "item": 6889, "kind": "event", "target": 917, "by": "2026-12-17", "p_hit": 0.168,
              "also": [{"kind": "scout", "target": 450, "p_hit": 0.548, "by": "2026-12-23"}]},
             {"id": "swing:2589:2026-11-28", "item": 2589, "kind": "swing", "target": 30, "by": "2026-12-01"}]
    est = pipeline.card_estimates(cards)
    assert [(e["item"], e["kind"], e["target"], e["p_hit"]) for e in est] == [(6889, "event", 917, 0.168), (6889, "scout", 450, 0.548)]
    # an estimate is read by someone who holds the item: where a card knows the holder's chance (the price gets to
    # the target from today's price), that is the one passed on, for the card and for its folded twins
    cards[0].update(p_reach=0.31)
    cards[0]["also"][0].update(p_hit=0.124, p_reach=0.905)
    assert [e["p_hit"] for e in pipeline.card_estimates(cards)] == [0.31, 0.905]


def test_the_addon_file_carries_his_wagers_and_marks_the_cards_he_holds(tmp_path):
    bets, ev = _bets(tmp_path)
    book = ledger.bet_book(bets, VIEW, 0.05, INV, ev, NOW, ZoneInfo("America/Phoenix"))
    mine = site.addon_mine(book)
    eggs = next(m for m in mine if m["i"] == 6889)
    assert (eggs["q"], eggs["c"], eggs["o"], eggs["tm"], eggs["now"], eggs["be"], eggs["t"], eggs["ph"], eggs["im"]) == \
        (80, 14846, 1, "p", 254, 196, 1066, 0.154, 80)
    assert eggs["g"] == book[1]["gain"]
    # days are 12:00 UTC, so the game shows the same day everywhere
    assert eggs["by"] % 86400 == 43200 and datetime.fromtimestamp(eggs["mb"], tz=timezone.utc).strftime("%m-%d") == "12-27"
    assert site.addon_mine(None) == [] and site.addon_mine([{"name": "no item"}]) == []
    # a card on an item he holds carries what he holds (the addon shows "yours", not Place)
    card = {"id": "event:6889:2026-11-29", "kind": "event", "item": 6889, "name": "Small Egg", "qty": 0, "entry": 259,
            "target": 917, "by": "2026-12-17", "p_hit": 0.168, "decision": "placed", "held": {"qty": 80, "cost": 14846}}
    w = site.addon_wagers([card, dict(card, id="event:1:2026-11-29", item=1, held=None)])
    assert (w[0]["hq"], w[0]["hc"]) == (80, 14846) and "hq" not in w[1]
    # the game shows the holder's chance on that card and drops "not on offer now"; a card he doesn't hold is as before
    scout = dict(card, id="scout:winter-veil-small-egg", kind="scout", entry=240, target=450, p_hit=0.124, p_fill=0.15,
                 p_hit_given_fill=0.827, p_reach=0.905)
    w = site.addon_wagers([scout, dict(scout, id="scout:other", item=1, held=None)])
    assert w[0]["ph"] == 0.905 and "pf" not in w[0] and "pg" not in w[0]
    assert (w[1]["ph"], w[1]["pf"], w[1]["pg"]) == (0.124, 0.15, 0.827)


def test_what_he_just_bought_is_never_on_the_sell_list(tmp_path):
    """Nov 28, an hour after he bought gear for his characters, the plan's first step was "Post 6 items at the auction
    house: item 1929, item 12996, item 9395 x2..." with the reason "you're saving for riding": the Band of
    Purification he had paid 84s 99c for, at 75s 46c. A purchase that is neither a wager nor a flip is his business:
    the plan says what he paid and what posting would net, and leaves it."""
    from wowgold import plan as P

    t = 1795901054                                           # 21:24 UTC on Nov 28
    gear = [
        {"c": "Main", "e": "buy", "id": 1, "item": 12996, "key": "g1", "qty": 1, "t": t, "total": 8499, "unit": 8499},
        {"c": "Main", "e": "won", "item": 12996, "key": "g1w", "qty": 1, "t": t + 170, "total": 8499, "name": "Band of Purification"},
        {"c": "Main", "e": "buy", "id": 2, "item": 286978, "key": "g2", "qty": 1, "t": t + 50, "total": 3298, "unit": 3298},
        {"c": "Main", "e": "won", "item": 286978, "key": "g2w", "qty": 1, "t": t + 170, "total": 3298, "name": "Rotmender's Garb"},
        {"c": "Main", "e": "buy", "id": 3, "item": 9395, "key": "g3", "qty": 1, "t": t + 70, "total": 3000, "unit": 3000},
        {"c": "Main", "e": "buy", "id": 4, "item": 9395, "key": "g4", "qty": 1, "t": t + 72, "total": 3000, "unit": 3000},
        # a merchant flip and an old purchase are not "bought to use"
        {"c": "Main", "e": "buy", "id": 5, "item": 2589, "key": "f1", "qty": 10, "t": t + 80, "total": 100, "unit": 10, "flip": True},
        {"c": "Main", "e": "buy", "id": 6, "item": 4306, "key": "o1", "qty": 5, "t": t - 40 * 86400, "total": 500, "unit": 100},
    ]
    store = _store(tmp_path, events=EVENTS + gear)
    ev = ledger.load_events(store)
    now = datetime(2026, 11, 28, 21, 47, tzinfo=timezone.utc)
    bets = ledger.load_autobets(store, ev, DECISIONS, {})
    bought = ledger.recent_purchases(ev, bets, now)
    assert set(bought) == {12996, 286978, 9395}            # not the wagers (eggs, shells), the flip, or the old one
    assert bought[9395] == {"qty": 2, "cost": 6000, "at": "2026-11-28T21:25+00:00", "name": None, "each": 3000.0}
    assert bought[12996]["name"] == "Band of Purification" and bought[12996]["each"] == 8499.0
    # the "Auction won" mail names the item even though its row is dropped as the purchase's twin
    assert ledger.event_names(ev)[286978] == "Rotmender's Garb" and sorted(ev["e"]).count("won") == 0
    inv = {"chars": {"Alt": {"name": "Alt", "bags": {"items": {"12996": 1, "286978": 1, "9395": 2, "1929": 1}}}}}
    view = pd.DataFrame.from_dict({
        12996: dict(name="item 12996", min=7546, mkt=7546, band_pos=0.4, sold_day_lo=2.0, vendor_sell=900, vendor_buy=float("nan")),
        286978: dict(name="item 286978", min=5619, mkt=5619, band_pos=0.7, sold_day_lo=2.0, vendor_sell=600, vendor_buy=float("nan")),
        9395: dict(name="item 9395", min=3077, mkt=3077, band_pos=0.4, sold_day_lo=2.0, vendor_sell=400, vendor_buy=float("nan")),
        1929: dict(name="item 1929", min=7836, mkt=7836, band_pos=0.4, sold_day_lo=2.0, vendor_sell=900, vendor_buy=float("nan")),
    }, orient="index")
    pf = ledger.portfolio(inv, view, ev, {}, 0.05)
    names = {p["item"]: p["name"] for p in pf["positions"]}
    assert names[12996] == "Band of Purification" and names[286978] == "Rotmender's Garb" and names[1929] == "item 1929"

    class S(dict):
        def get(self, k, default=None):
            cur = self
            for part in k.split("."):
                if not isinstance(cur, dict) or part not in cur:
                    return default
                cur = cur[part]
            return cur

    s = S({"game": {"fees": {"faction_cut": 0.05}},
           "capital": {"reserve_goals": [{"id": "riding40", "name": "Riding", "gold": 90, "reserve": True, "done": False}]}})
    p = P.build_plan(s, now, view, pd.DataFrame(), pf, [], [], [], [], [], [], [], now, meta={}, level=37, bought=bought)
    assert [x["item"] for x in p["sell"]] == [1929]          # only what he didn't just buy (his old trousers)
    kept = {k["item"]: k for k in p["kept"]}
    assert kept[12996]["why"] == "you bought it on Nov 28 for 84s 99c; posting it today would net 71s 69c, 13s 30c less"
    assert kept[9395]["why"] == "you bought it on Nov 28 for 30s each; posting it today would net 29s 23c each, 77c less" and kept[9395]["qty"] == 2
    assert kept[286978]["why"] == "you bought it on Nov 28 for 32s 98c; posting it today would net 53s 38c, 20s 40c more"
    # three weeks on they are ordinary goods again
    later = P.build_plan(s, now, view, pd.DataFrame(), pf, [], [], [], [], [], [], [], now, meta={}, level=37,
                         bought=ledger.recent_purchases(ev, bets, datetime(2026, 12, 25, tzinfo=timezone.utc)))
    assert {x["item"] for x in later["sell"]} == {12996, 286978, 9395, 1929}


def test_a_wager_he_decided_to_sell_is_sold_not_held(tmp_path):
    """Nov 28: "Ok I'll sell asap" (the shells). Until they sold, the plan kept saying "hold for 88c by Dec 8". His
    decision is recorded in ledger/exits.yaml; the plan then lists the units to sell at today's price and says what
    that nets against what he paid, and nothing holds them, not even the same wager's card re-issued tomorrow."""
    from wowgold import plan as P

    store = _store(tmp_path)
    ev = ledger.load_events(store)
    legacy = ledger.load_placed_terms(REPO / "ledger" / "placed_terms.yaml")
    exits = ledger.load_exits(REPO / "ledger" / "exits.yaml")
    assert exits["event:15997"]["decided"] == "2026-11-28"
    bets = ledger.open_auto_bets(ledger.load_autobets(store, ev, DECISIONS, legacy, exits), INV)
    shells, eggs = (next(b for b in bets if b["item"] == i) for i in (15997, 6889))
    assert shells["exit"] == "2026-11-28" and "exit" not in eggs
    assert ledger.exposure(bets) == 37846                       # still his money until they sell

    class S(dict):
        def get(self, k, default=None):
            cur = self
            for part in k.split("."):
                if not isinstance(cur, dict) or part not in cur:
                    return default
                cur = cur[part]
            return cur

    s = S({"game": {"fees": {"faction_cut": 0.05}},
           "capital": {"reserve_goals": [{"id": "riding40", "name": "Riding", "gold": 90, "reserve": True, "done": False}]}})
    view = pd.DataFrame.from_dict({
        6889: dict(name="Small Egg", min=200, mkt=357, band_pos=0.6, sold_day_lo=float("nan"), vendor_sell=4, vendor_buy=float("nan")),
        15997: dict(name="Thorium Shells", min=44, mkt=44, band_pos=0.5, sold_day_lo=float("nan"), vendor_sell=10, vendor_buy=float("nan")),
    }, orient="index")
    pf = ledger.portfolio(INV, view, ev, {}, 0.05)
    reissued = {"id": "event:15997:2026-11-29", "item": 15997, "target": 60, "by": "2026-12-08", "decision": "placed"}
    p = P.build_plan(s, NOW, view, pd.DataFrame(), pf, [], [], [], [], bets, [], [], NOW, meta={}, level=37, placed=[reissued])
    assert [h["item"] for h in p["hold"]] == [6889]            # the eggs are still held
    line = next(x for x in p["sell"] if x["item"] == 15997)
    assert (line["qty"], line["price"], line["kind"]) == (500, 44, "wager exit")
    assert line["why"].startswith("You decided to sell this wager on Nov 28. You paid 46c each: at 44c it nets 4c less each "
                                  "(-21s in all). Post all 500.")
    assert "half the time" not in line["why"]                  # nothing known about where the low usually sits
    # the lowest listing is 35c now and was 44c or more half the week: the line says what waiting out the dip is worth
    dip = view.copy()
    dip.loc[15997, "min"], dip.loc[15997, "mkt"] = 35, 40
    dip["min_b50"] = [float("nan"), 44.0]
    pd_ = P.build_plan(s, NOW, dip, pd.DataFrame(), ledger.portfolio(INV, dip, ev, {}, 0.05), [], [], [], [], bets, [], [], NOW,
                       meta={}, level=37)
    line = next(x for x in pd_["sell"] if x["item"] == 15997)
    assert line["price"] == 35 and "at 35c it nets 13c less each (-63s 75c in all). Post all 500." in line["why"]
    assert line["why"].endswith("The lowest listing has been 44c or more half the time this week: if this is a dip, "
                                "posting once it passes nets about 42s 75c more.")
    # the price to match is a fresh jump (analytics.jumps): the line says what followed such jumps where it was
    # measured, and the price stays the lowest listing. Nov 29: "Small Egg x80 at 9s 45c", three hours after the
    # lowest listing stood at 4s 15c, with nothing on the line to say that such a post mostly sits.
    up = view.copy()
    up.loc[15997, "min"], up.loc[15997, "mkt"] = 90, 90
    up["jump_from"], up["jump_age_h"] = [float("nan"), 44.0], [float("nan"), 3.0]
    pu = P.build_plan(s, NOW, up, pd.DataFrame(), ledger.portfolio(INV, up, ev, {}, 0.05), [], [], [], [], bets, [], [], NOW,
                      meta={}, level=37)
    line = next(x for x in pu["sell"] if x["item"] == 15997)
    assert line["price"] == 90 and line["why"].endswith(
        " The lowest listing jumped from about 44c 3 hours ago. After such a jump (seven houses, Nov 28) nothing sold at the new "
        "price in six hours half the time or more, and the price typically ended near 57c. This may sit; a "
        "lower price did no better.")
    assert len(line["why"]) <= 480 and len(P._jump_words(up.loc[15997], 90.0)) < 250     # the addon's rows carry 480
    assert P._jump_words(up.loc[15997], 60.0) == ""             # the price to post is back under 1.5x the old level
    # a buyout and relist on a good the jump rule does not cover (few listings, few sales): the line says what
    # followed relists. Nov 30: a pair of trousers "at 4g 95s 99c, about 19 sell a day", an hour after the relist.
    rel = view.copy()
    rel["reset_from"], rel["reset_age_h"] = [float("nan"), 44.0], [float("nan"), 1.0]
    words = P._jump_words(rel.loc[15997], 90.0)
    assert words == (" The lowest listing is one seller's relist: it stood near 44c an hour ago. After such relists (seven "
                     "houses, Nov 28 and 29) nothing sold at the new price in the first hour four times in five, and a third "
                     "were back near the old price within six hours. This may sit.")
    assert P._jump_words(rel.loc[15997], 60.0) == "" and P._jump_words(rel.loc[6889], 900.0) == ""
    both = up.copy()
    both["reset_from"], both["reset_age_h"] = [float("nan"), 30.0], [float("nan"), 2.0]
    assert "jumped from about 44c" in P._jump_words(both.loc[15997], 90.0)     # a measured jump keeps its own sentence
    assert P._jump_words(up.loc[6889], 200.0) == "" and P._jump_words(view.loc[15997], 90.0) == ""
    assert "jumped from about 44c within the last hour." in P._jump_words(pd.Series({"jump_from": 44.0, "jump_age_h": 0.0}), 90.0)
    assert "jumped from about 44c an hour ago." in P._jump_words(pd.Series({"jump_from": 44.0, "jump_age_h": 1.0}), 90.0)
    row = next(r for r in ledger.bet_book(bets, view, 0.05, INV, ev, NOW) if r["item"] == 15997)
    assert row["exit"] == "2026-11-28" and "You decided to sell (Nov 28): it is on today's sell list." in ledger.bet_words(row, fmt)
    # without the exit the same plan holds them
    held = ledger.open_auto_bets(ledger.load_autobets(store, ev, DECISIONS, legacy, {}), INV)
    p2 = P.build_plan(s, NOW, view, pd.DataFrame(), pf, [], [], [], [], held, [], [], NOW, meta={}, level=37)
    assert sorted(h["item"] for h in p2["hold"]) == [6889, 15997] and not [x for x in p2["sell"] if x["item"] == 15997]


def test_a_crafted_items_wager_says_what_it_costs_to_make():
    """He bought 500 Thorium Shells at 46c for a card that aimed at 88c. Two Thorium Bars and a Dense Blasting Powder
    made 200 of them for about 27c each, and no screen said so: a wager on a crafted item is a wager against everyone
    who can make it."""
    from wowgold import crafting
    from wowgold.discord_bot import wager_line

    view = pd.DataFrame({"mkt": [2439.0, 549.0, 40.0, 300.0], "min": [2400.0, 540.0, 38.0, 290.0]}, index=[12359, 15992, 15997, 3577])
    book = crafting.PriceBook(view, {}, [], {})
    forever = {"id": 11239, "name": "Thorium Shells", "profession": "Engineering", "crafted_item": 15997, "crafted_qty": 200.0,
               "reagents": [[12359, 2], [15992, 1]], "skill": 285}
    classic = dict(forever, id=-159970, source="wow-classic-items", reagents=[[12359, 1]])       # Classic's, cheaper: not used
    transmute = {"id": 5, "name": "Transmute: Iron to Gold", "profession": "Alchemy", "crafted_item": 3577, "crafted_qty": 1.0,
                 "reagents": [[12359, 1]]}
    unpriced = {"id": 6, "name": "Mystery", "profession": "Alchemy", "crafted_item": 99, "crafted_qty": 1.0, "reagents": [[98, 1]]}
    by = crafting.index_recipes([forever, classic, transmute, unpriced])
    names = {12359: "Thorium Bar", 15992: "Dense Blasting Powder"}
    made = crafting.make_cost(15997, book, by, names)
    assert made == {"cost": 27, "recipe": "Thorium Shells", "profession": "Engineering", "skill": 285, "makes": 200,
                    "reagents": "2 Thorium Bar, 1 Dense Blasting Powder", "cooldown": False}        # (2 x 2439 + 549) / 200
    assert crafting.make_cost(99, book, by, names) is None and crafting.make_cost(6889, book, by, names) is None
    assert crafting.make_cost(3577, book, by, names)["cooldown"] is True
    assert crafting.make_words(made, fmt, 88) == ("Costs about 27c to make (Engineering, 2 Thorium Bar, 1 Dense Blasting "
                                                  "Powder make 200). The target is 3.3x that.")
    assert crafting.make_words(made, fmt, 35) == "Costs about 27c to make (Engineering, 2 Thorium Bar, 1 Dense Blasting Powder make 200)."
    assert crafting.make_words(crafting.make_cost(3577, book, by, names), fmt, 9999).endswith(
        "The recipe has a cooldown, so more can't be made at will.")
    assert crafting.make_words(None, fmt) == ""
    # his wager's line and a card's say it
    row = {"item": 15997, "name": "Thorium Shells", "qty": 500, "qty_bought": 500, "cost": 23000, "each": 46.0, "open": True,
           "target": 88, "by": "2026-12-08", "p_hit": 0.443, "terms": "placed", "now": 34, "gain": -6850, "breakeven": 49,
           "make": made}
    assert "Break-even 49c. You placed: 44% chance of 88c by Dec 8. Costs about 27c to make." in ledger.bet_words(row, fmt)
    card = {"name": "Thorium Shells", "entry": 47, "target": 88, "by": "2026-12-08", "p_hit": 0.443, "upside": 37,
            "downside": -12, "ev": 3, "make": made}
    assert wager_line(card).endswith("Costs about 27c to make (Engineering, 2 Thorium Bar, 1 Dense Blasting Powder make 200). "
                                     "The target is 3.3x that.")


def test_the_long_shots_he_holds_are_counted_by_themselves():
    """The quarter of the chest that long shots share includes the ones he holds (rehearsal of Dec 6: 59s 68c in a
    fish and a writ, both wild-reset): the pipeline hands this sum to the stake sizing."""
    bets = [{"item": 1, "kind": "wild-reset", "qty": 31, "cost": 434},
            {"item": 2, "kind": "wild-reset", "qty": 21, "cost": 5_534},
            {"item": 3, "kind": "swing", "qty": 8, "cost": 2_328},
            {"item": 4, "kind": "wild-cap", "qty": 5, "cost": 900, "status": "closed"}]
    assert ledger.exposure(bets) == 434 + 5_534 + 2_328
    assert ledger.exposure(bets, wild_only=True) == 434 + 5_534
