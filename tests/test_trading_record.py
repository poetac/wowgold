"""His trading record (ledger.trading_record, Dec 14): every buy on a card's tip, placed or not, scored in real gold
apart from the paper record: paid against the card's limit, sold after the cut, banked, on the shelf, win rate."""

from __future__ import annotations

import pandas as pd

from test_audit_switches import (AUTOBETS, INV, NOW, PLACED_EGGS, T_EGGS, T_FEATHER_2, _store)
from wowgold import ledger
from wowgold.money import fmt


def _record(tmp_path, sales=(), inv=INV, view=None):
    store = _store(tmp_path)
    if sales:
        store.append_jsonl("ledger/events/2026-12.jsonl", list(sales))
    ev = ledger.load_events(store)
    window = ledger.load_autobets(store, ev, [PLACED_EGGS], {}, None, link="window", limits=ledger.card_limits(store))
    placed = {b["event_key"] for b in ledger.load_autobets(store, ev, [PLACED_EGGS], {}, None, link="placed_only")}
    bets = ledger.open_auto_bets(window, inv)
    if view is None:
        view = pd.DataFrame.from_dict({4589: {"min": 2300}, 6889: {"min": 200}}, orient="index")
    return ledger.trading_record(bets, placed, ev, inv, view, 0.05, NOW)


def test_one_row_per_card_with_what_he_paid_against_its_limit(tmp_path):
    rec = _record(tmp_path)
    by = {t["key"]: t for t in rec["trades"]}
    assert set(by) == {"swing:4589", "event:6889"}
    f = by["swing:4589"]
    # two buys on one card are one trade; the card said 14s 27c or less
    assert (f["buys"], f["bought"], f["paid"], f["limit"]) == (2, 20, 16119 + 20870, 1427)
    assert f["over_limit"] == (16119 - 14270) + (20870 - 14270)
    assert f["over_pct"] == round(100 * ((16119 + 20870) / 20 / 1427 - 1))
    assert not f["placed"] and by["event:6889"]["placed"]
    # all held: open, worth today's lowest listing after the cut
    assert f["result"] == "open" and f["unrealized"] == round(2300 * 20 * 0.95) - (16119 + 20870)
    assert rec["totals"]["settled"] == 0 and rec["totals"]["win_rate"] is None
    assert rec["placed"]["trades"] == 1 and rec["tip"]["trades"] == 1


def test_sales_bank_the_result_and_settled_trades_score_wins_and_losses(tmp_path):
    sales = [
        # all 80 eggs sold Dec 1 for 3s 50c each gross; the mail carries the deposit back, which is not profit
        {"c": "Main", "e": "sold", "item": 6889, "key": "s-e", "qty": 80, "t": T_EGGS + 3 * 86400,
         "gross": 28000, "cut": 1400, "deposit": 300, "net": 26900},
        # 10 feathers sold for 23,000 gross: 21,850 after the cut, the deposit out
        {"c": "Main", "e": "sold", "item": 4589, "key": "s-f", "qty": 10, "t": T_FEATHER_2 + 12 * 3600,
         "gross": 23000, "cut": 1150, "deposit": 1060, "net": 22910},
    ]
    inv = {"chars": {"Main": {"name": "Main", "bags": {"items": {"4589": 10}}}}}
    rec = _record(tmp_path, sales, inv)
    by = {t["key"]: t for t in rec["trades"]}
    eggs, f = by["event:6889"], by["swing:4589"]
    assert (eggs["result"], eggs["sold_net"], eggs["realized"]) == ("win", 26600, 26600 - 14846)
    # held units go to the oldest buy, so the 10 sold are the second buy's 20s 87c
    assert (f["result"], f["sold_qty"], f["realized"], f["held"]) == ("open", 10, 21850 - 20870, 10)
    tot = rec["totals"]
    assert (tot["wins"], tot["losses"], tot["win_rate"]) == (1, 0, 1.0)
    assert tot["realized"] == eggs["realized"] + f["realized"] and tot["net"] == tot["realized"] + tot["unrealized"]
    assert tot["best"]["name"] == "Small Egg"
    lines = ledger.record_words(rec, fmt)
    assert lines[0].startswith("2 trades · 1W 0L (100% win rate) · banked +")
    assert any(x.startswith("Slippage: ") for x in lines)
    assert any("without Place" in x for x in lines)
    assert any(x.startswith("• Small Egg ×80") and "✅" in x for x in lines)


def test_a_trade_used_up_without_a_sale_is_no_win_and_no_loss(tmp_path):
    inv = {"chars": {"Main": {"name": "Main", "bags": {"items": {"4589": 20}}}}}      # the eggs are gone, none sold
    rec = _record(tmp_path, inv=inv)
    eggs = next(t for t in rec["trades"] if t["key"] == "event:6889")
    assert (eggs["result"], eggs["gone"], eggs["realized"]) == ("gone", 80, 0)
    assert rec["totals"]["settled"] == 0
    assert any("used or gone without a sale" in x.lower() for x in ledger.record_words(rec, fmt))


def test_no_buys_no_record():
    assert ledger.record_words(ledger.trading_record([], None, None, None, None), fmt) == []
    assert AUTOBETS      # the fixtures are shared with the audit switches
