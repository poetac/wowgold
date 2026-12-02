"""research/studies/income_audit.py: his gold taken apart on a tiny made-up ledger whose every copper is known."""
import importlib.util
import sys
from pathlib import Path

import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parent.parent
T0 = 1_796_000_000                 # a made-up moment, seconds


@pytest.fixture(scope="module")
def m():
    path = ROOT / "research" / "studies" / "income_audit.py"
    spec = importlib.util.spec_from_file_location("income_audit", path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules["income_audit"] = mod
    spec.loader.exec_module(mod)
    return mod


INFO = {1: {"name": "Cloth", "sell": 100}, 2: {"name": "Gloves", "sell": 50}, 3: {"name": "Potion", "sell": 10},
        4: {"name": "Herb", "sell": 20}}
NAMES = {v["name"]: k for k, v in INFO.items()}


def ledger():
    """Main: buys 10 Cloth at 2s (a commodity: the game also fires a cancel with id 0), posts them at 3s for 8 h
    (deposit 10 x 100 x 0.2 = 200), they sell (mail: 3000 - 150 cut + 200 deposit = 3050). Posts 2 Gloves at 5s
    (gear: two auctions, deposit 10 each): one is gone a minute later (a sale, its mail not read yet), the other at
    its end (an expiry). Buys a Potion for 30c, logged twice by the buy hook. Posts 5 Herbs before the log's first
    mail of an older sale. Alt: nothing logged; its money rises (loot)."""
    h = 3600
    return [
        {"c": "Main", "e": "buy", "item": 1, "qty": 10, "unit": 200, "total": 2000, "commodity": True, "t": T0 + 60},
        {"c": "Main", "e": "cancelled_now", "id": 0, "t": T0 + 61},
        {"c": "Main", "e": "post", "item": 1, "qty": 10, "unit": 300, "dur": 2, "commodity": True, "t": T0 + 120},
        {"c": "Main", "e": "posted", "id": 500, "t": T0 + 121},
        {"c": "Main", "e": "cancelled_now", "id": 500, "t": T0 + 2 * h},
        {"c": "Main", "e": "sold", "name": "Cloth", "subject": "Auction successful: Cloth (10)", "qty": 0,
         "net": 3050, "cut": 150, "deposit": 200, "invoice": "seller", "t": T0 + 3 * h},
        {"c": "Main", "e": "post", "item": 2, "qty": 2, "unit": 500, "dur": 2, "t": T0 + 4 * h},
        {"c": "Main", "e": "posted", "id": 601, "t": T0 + 4 * h + 1},
        {"c": "Main", "e": "posted", "id": 602, "t": T0 + 4 * h + 2},
        {"c": "Main", "e": "cancelled_now", "id": 601, "t": T0 + 4 * h + 60},
        {"c": "Main", "e": "cancelled_now", "id": 602, "t": T0 + 12 * h},
        {"c": "Main", "e": "buy", "item": 3, "qty": 1, "unit": 30, "total": 30, "id": 700, "t": T0 + 5 * h},
        {"c": "Main", "e": "buy", "qty": 1, "unit": 30, "total": 30, "id": 700, "t": T0 + 5 * h + 1},
        {"c": "Main", "e": "cancelled_now", "id": 700, "t": T0 + 5 * h + 1},
        {"account": "auctionator", "c": "auctionator", "source": "auctionator", "e": "post", "item": 2, "qty": 2,
         "unit": 1000, "t": T0 + 4 * h},
    ]


def points(m):
    h = 3600
    docs = [
        {"chars": {"Main": {"name": "Main", "level": 30, "money": 10_000, "moneyAt": T0}}},
        {"chars": {"Main": {"name": "Main", "level": 30, "money": 10_000 - 2000 - 200 + 3050, "moneyAt": T0 + 3 * h},
                   "Alt": {"name": "Alt", "level": 10, "money": 500, "moneyAt": T0}}},
        {"chars": {"Main": {"name": "Main", "level": 30, "money": 10_850 - 20 - 30 + 77, "moneyAt": T0 + 13 * h},
                   "Alt": {"name": "Alt", "level": 10, "money": 800, "moneyAt": T0 + 13 * h}}},
    ]
    return m.money_points(docs)


def test_events_drop_the_twins_and_the_commodity_cancel(m):
    ev = m.prepare_events(ledger())
    assert len(ev[ev["e"] == "buy"]) == 2                             # the potion once, the cloth once
    assert int(ev.loc[(ev["e"] == "buy") & (ev["id"] == 700), "item"].iloc[0]) == 3   # the row that names it
    assert not ((ev["e"] == "cancelled_now") & (ev["id"] == 0)).any()
    assert "auctionator" not in set(ev["c"])


def test_deposits_and_outcomes(m):
    ev = m.prepare_events(ledger())
    posts = m.listings(ev, INFO)
    cloth, gloves = posts
    assert cloth["deposit"] == 200 and gloves["deposit"] == 2 * 10 and gloves["ids"] == [601, 602]
    m.outcomes(posts, ev, NAMES, pd.Timestamp(T0 + 13 * 3600, unit="s", tz="UTC"))
    assert cloth["sold"] == 10 and cloth["net"] == 3050
    assert gloves["pending"] == 1                                      # gone a minute in: a sale on its way
    assert gloves["expired_unmailed"] == 1                             # gone at its end: an expiry


def test_reconcile_leaves_only_what_the_log_cannot_see(m):
    ev = m.prepare_events(ledger())
    posts = m.listings(ev, INFO)
    m.outcomes(posts, ev, NAMES, pd.Timestamp(T0 + 13 * 3600, unit="s", tz="UTC"))
    rec = m.reconcile(points(m), m.flows(ev, posts, NAMES))
    main = [r for r in rec if r["c"] == "Main"]
    assert [r["unlogged"] for r in main] == [0, 77]                    # 77c of loot in the second stretch
    assert main[0]["logged"] == {"buy": -2000, "deposit": -200, "sale": 3050}
    alt = [r for r in rec if r["c"] == "Alt"]
    assert [r["unlogged"] for r in alt] == [300]


def test_audit_summary(m):
    ev = m.prepare_events(ledger())
    inv = {"chars": {"Main": {"name": "Main", "level": 30, "bags": {"items": {"3": 1}}},
                     "Alt": {"name": "Alt", "level": 10}}}
    lows = {1: pd.DataFrame({"ts": [pd.Timestamp(T0 - 5 * 86400, unit="s", tz="UTC")], "min": [290], "qty": [50]})}
    res = m.audit(ev, INFO, NAMES, points(m), inv, lows, pd.Timestamp(T0 + 13 * 3600, unit="s", tz="UTC"))
    s = res["summary"]
    assert s["deposits_paid"] == 220 and s["deposits_lost"] == 10      # the expired glove's deposit
    assert s["money_on_the_way"] == int(500 * 0.95 + 10)               # the sold glove: price less cut, plus its deposit
    assert s["buys_to_trade"] == 2000 and s["buys_to_use"] == 30
    assert s["trading_realized"] == 3050 - 200 - 2000
    w = s["window"]["main"]
    assert w["change"] == w["sales_of_goods_bought_to_trade"] + w["buys_to_trade"] + w["buys_to_use"] + w["deposits"] \
        + w["sales_of_his_own_goods"] + w["unlogged_in"] + w["unlogged_out"]
    assert {r["c"] for r in res["intervals"]} == {"main", "alt"}       # no character names leave the audit
    assert s["units"] == {"qty": 12, "sold": 10, "pending_sale": 1, "expired": 1, "cancelled": 0, "open": 0}


def test_a_cancel_he_clicked_is_a_cancel(m):
    """From Dec 2, 2026 the addon marks the game's cancel event `asked` when he clicked cancel on that auction: then
    it is not a sale on its way but goods coming back, and the deposit is lost."""
    rows = [dict(r, asked=True) if r.get("id") == 601 and r["e"] == "cancelled_now" else r for r in ledger()]
    ev = m.prepare_events(rows)
    posts = m.listings(ev, INFO)
    m.outcomes(posts, ev, NAMES, pd.Timestamp(T0 + 13 * 3600, unit="s", tz="UTC"))
    gloves = posts[1]
    assert gloves["pending"] == 0 and gloves["cancelled"] == 1 and gloves["expired_unmailed"] == 1
