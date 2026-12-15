"""Buying today's wager cards from the auction house panel (WagerBuy.lua, Goblin Ledger 0.7.0): one button down the
cards, each searched in Auctionator capped at its limit, and the buy places the wager."""

from __future__ import annotations

import sys
from pathlib import Path

from wowgold import inbox, ledger
from wowgold.store import Store

sys.path.insert(0, str(Path(__file__).parent))
from test_addon import AH, CLIENT_PRICES, PLAIN, QUEST_DATA, _list, _to_py, login, wow  # noqa: E402,F401

ADV = """
  AUC.advanced = {}
  Auctionator.API.v1.MultiSearchAdvanced = function(c, terms) table.insert(AUC.advanced, terms) end
"""


def _button(lua):
    return lua.eval("GoblinLedgerAHPanel.wagers")


def _status(lua):
    return PLAIN(lua, lua.eval("GoblinLedgerAHPanel.status.text_value"))


def _click(lua, button="LeftButton"):
    lua.execute(f"GoblinLedgerAHPanel.wagers.scripts.OnClick(GoblinLedgerAHPanel.wagers, '{button}')")


def _buy(lua, item, qty, unit):
    g = lua.globals()
    lua.execute(f"C_AuctionHouse.StartCommoditiesPurchase({item}, {qty})")
    g.FIRE("COMMODITY_PRICE_UPDATED", unit, unit * qty)
    lua.execute(f"C_AuctionHouse.ConfirmCommoditiesPurchase({item}, {qty})")
    g.FIRE("COMMODITY_PURCHASE_SUCCEEDED")


def _decisions(lua):
    return [_to_py(d) for d in _list(lua.eval("WowGoldDB.decisions"))]


def _rows(lua):
    return [PLAIN(lua, r) for r in _list(lua.eval("PANEL()"))]


def _start(lua):
    g = lua.globals()
    lua.execute(CLIENT_PRICES + QUEST_DATA + AH + ADV)
    login(lua)
    g.FIRE("AUCTION_HOUSE_SHOW")
    return g


def test_one_button_searches_each_card_capped_at_its_limit_and_the_buy_places_it(wow):  # noqa: F811
    _start(wow)
    b = _button(wow)
    # Peacebloom x20 at 12s or less: the stake is 2g 40s (Dreamfoil was skipped on Discord)
    assert b.shown and not b.disabled and PLAIN(wow, b.text_value) == "Wager: Peacebloom x20, 2g 40s"
    _click(wow)
    term = _list(wow.eval("AUC.advanced"))[-1][0]
    assert term == {"searchString": "Peacebloom", "isExact": True, "maxPrice": 1200, "quantity": 20}
    assert _status(wow) == "Buy 20 Peacebloom at up to 12s each (2g 40s). Buying it places the wager."
    assert _decisions(wow) == []
    # a part of it: placed at once, with the card's terms; the button stays on what is left
    _buy(wow, 2447, 8, 1100)
    [d] = _decisions(wow)
    assert d["kind"] == "wager" and d["target"] == "swing:2447:2026-11-28" and d["action"] == "place" and d["via"] == "buy"
    assert d["terms"] == {"e": 1200, "t": 1500, "by": wow.eval("T") + 6 * 86400, "ph": 0.62, "q": 20}
    assert _status(wow) == "Placed: Peacebloom, bought 8. 12 more to the card's 20."
    assert PLAIN(wow, b.text_value) == "Wager: Peacebloom x12, 1g 44s"
    assert any(r.startswith("Peacebloom 8/20") for r in _rows(wow)), _rows(wow)
    # the rest: one Place is enough (the toolkit links every buy of the card to it); the button moves on
    _buy(wow, 2447, 12, 1150)
    assert len(_decisions(wow)) == 1
    assert _status(wow) == "Bought 12 Peacebloom for your wager. Next: Iron Ore."
    assert PLAIN(wow, b.text_value) == "Wager: Iron Ore x3, 15s"
    # paying over the card's limit is said plainly
    _click(wow)
    _buy(wow, 2772, 3, 650)
    assert _status(wow) == "Placed: Iron Ore, bought 3. Paid 6s 50c each, over the card's 5s."
    assert PLAIN(wow, b.text_value) == "Wagers: all bought today" and b.disabled
    # the War Chest counts it all
    assert PLAIN(wow, wow.eval("GoblinLedgerAHPanel.chest.text_value")) == "War Chest: 1g 54s left, 2g 45s spent"


def test_a_buy_without_the_panels_search_asks_place_or_skip_on_its_row(wow):  # noqa: F811
    _start(wow)
    _buy(wow, 2447, 5, 1100)                         # bought from somewhere else: maybe Mageweave for tailoring
    assert _decisions(wow) == []
    assert _status(wow) == "Bought 5 Peacebloom, a wager card's item: Place it on its row if it is a wager. 15 more to the card's 20."
    row = next(r for r in _rows(wow) if r.startswith("Peacebloom"))
    assert "bought, not placed" in row and row.endswith("[Place]"), row
    wow.execute("""
      for _, r in ipairs(WowGold.AHPanel.list:Visible()) do
        if r.data and r.data.actions and r.data.actions[1].label == "Place" then r.data.actions[1].run() end
      end
      WowGold.AHPanel:Refresh()""")
    [d] = _decisions(wow)
    assert d["action"] == "place" and d["via"] == "ask" and d["terms"]["e"] == 1200
    assert _status(wow) == "Placed: Peacebloom."
    assert not any("not placed" in r for r in _rows(wow))


def test_skip_on_the_wagers_page_makes_it_a_plain_purchase_and_the_card_leaves(wow):  # noqa: F811
    _start(wow)
    _buy(wow, 2772, 3, 500)
    assert any(r.startswith("Iron Ore 3/3") and r.endswith("[Place]") for r in _rows(wow)), _rows(wow)
    wow.execute("WowGold:Decide('wager', 'wild-cap:2772:2026-11-28', 'skip'); WowGold.AHPanel:Refresh()")
    assert not any(r.startswith("Iron Ore") for r in _rows(wow))
    assert "Iron Ore" not in PLAIN(wow, _button(wow).text_value)


def test_the_rows_search_is_the_capped_one_and_right_click_passes_over_a_card_for_the_visit(wow):  # noqa: F811
    g = _start(wow)
    assert wow.eval('CLICK("search", "Iron Ore")')
    term = _list(wow.eval("AUC.advanced"))[-1][0]
    assert term["searchString"] == "Iron Ore" and term["maxPrice"] == 500
    _buy(wow, 2772, 3, 480)
    assert _decisions(wow)[0]["via"] == "buy"
    _click(wow, "RightButton")
    assert _status(wow) == "Passed over Peacebloom for this visit."
    assert PLAIN(wow, _button(wow).text_value) == "Wagers: the rest passed over" and _button(wow).disabled
    g.FIRE("AUCTION_HOUSE_CLOSED")
    g.FIRE("AUCTION_HOUSE_SHOW")
    assert PLAIN(wow, _button(wow).text_value) == "Wager: Peacebloom x20, 2g 40s"
    # a new visit forgets what was searched: buying Peacebloom now asks
    _buy(wow, 2447, 2, 1000)
    assert len(_decisions(wow)) == 1


def test_without_an_advanced_search_it_still_searches_and_says_the_cap_is_on_him(wow):  # noqa: F811
    g = wow.globals()
    wow.execute(CLIENT_PRICES + QUEST_DATA + AH)
    login(wow)
    g.FIRE("AUCTION_HOUSE_SHOW")
    _click(wow)
    assert _list(wow.eval("AUC.searches")) == ["Peacebloom"]
    assert "can't cap the search: pay no more than the limit" in _status(wow)


def test_no_button_while_the_war_chest_waits_or_with_no_cards(wow):  # noqa: F811
    g = wow.globals()
    wow.execute(CLIENT_PRICES + QUEST_DATA + AH + ADV + "WowGoldData.plan.wc.p = { s = 'riding' }")
    login(wow)
    g.FIRE("AUCTION_HOUSE_SHOW")
    assert not _button(wow).shown
    _buy(wow, 2447, 5, 1100)
    assert _decisions(wow) == []


def test_the_toolkit_keeps_how_a_wager_was_placed(tmp_path):
    store = Store(tmp_path / "data", tmp_path / "cache")
    n = ledger._merge_decisions(store, [
        {"uid": "addon:Main:1795848400:1", "kind": "wager", "target": "swing:2447:2026-11-28", "action": "place",
         "at": 1795848400, "by": "Main", "via": "buy", "terms": {"e": 1200, "t": 1500, "q": 20}},
        {"uid": "addon:Main:1795848401:2", "kind": "wager", "target": "swing:2772:2026-11-28", "action": "skip",
         "at": 1795848401, "by": "Main", "via": "buy"},
        {"uid": "addon:Main:1795848402:3", "kind": "wager", "target": "swing:2773:2026-11-28", "action": "place",
         "at": 1795848402, "by": "Main", "via": "elsewhere", "terms": {"e": 1, "t": 2}}])
    assert n == 3
    rows = {r["uid"]: r for r in inbox.load(store)}
    assert rows["addon:Main:1795848400:1"]["via"] == "buy"
    assert "via" not in rows["addon:Main:1795848401:2"] and "via" not in rows["addon:Main:1795848402:3"]
