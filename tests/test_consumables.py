"""Consumables kits by level: config/consumables.yaml, the data file's `cons`, and the addon's auction house panel."""

from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd
import pytest

from wowgold import configcheck, consumables, site

sys.path.insert(0, str(Path(__file__).parent))
from test_addon import AH, CLIENT_PRICES, PLAIN, _list, login, wow  # noqa: E402,F401

REPO = Path(__file__).resolve().parents[1]

YAML = """
kits:
  - id: dungeon
    name: Dungeon kit
    class: priest
    per: 5 runs
    lines:
      - {item: Sage Tea, qty: 10, from: 45, note: Your drink}
      - {item: Mana Potion, qty: 10, to: 54, note: Everyday}
      - {item: Big Mana Potion, qty: 5, from: 55}
      - {item: Cleric Elixir, qty: 2, optional: true}
      - {item: Smart Elixir, to: 59}
      - {item: Nowhere Potion, qty: 3}
      - {item: Cheap Scroll, qty: 5, tier: 1, note: Ranked above the rest}
  - id: raid
    name: Raid nights
    class: priest
    list: raid-week-1
    from: 60
"""
SHOP = """
lists:
  - id: raid-week-1
    name: First raid week
    need_by: 2027-01-12
    lines:
      - {item: Big Mana Potion, qty: 8, group: core}
      - {item: Cleric Elixir, qty: 4, group: extra}
      - {item: Rune, group: watch}
"""
META = {1: {"name": "Sage Tea"}, 2: {"name": "Mana Potion"}, 3: {"name": "Big Mana Potion"}, 4: {"name": "Cleric Elixir"},
        5: {"name": "Smart Elixir"}, 6: {"name": "Rune"}}


def _kits(tmp_path):
    (tmp_path / "consumables.yaml").write_text(YAML, encoding="utf-8")
    (tmp_path / "shopping.yaml").write_text(SHOP, encoding="utf-8")
    return consumables.load(tmp_path / "consumables.yaml")


def test_kits_load_with_levels_and_the_raid_kit_comes_from_the_shopping_list(tmp_path):
    kits = _kits(tmp_path)
    d = {k["id"]: k for k in kits}
    lines = {ln["name"]: ln for ln in d["dungeon"]["lines"]}
    assert (lines["Sage Tea"]["lo"], lines["Sage Tea"]["hi"]) == (45, 60)
    assert (lines["Mana Potion"]["lo"], lines["Mana Potion"]["hi"]) == (1, 54)
    assert lines["Smart Elixir"]["optional"] and lines["Smart Elixir"]["qty"] is None     # as needed
    # tier order, the file's order within a tier: the tier 1 line comes first, the optional ones (tier 4) last
    assert [ln["name"] for ln in consumables.at_level(d["dungeon"], 47)][:3] == ["Cheap Scroll", "Sage Tea", "Mana Potion"]
    assert [ln["tier"] for ln in d["dungeon"]["lines"]] == [1, 2, 2, 2, 2, 4, 4]
    assert lines["Cleric Elixir"]["tier"] == 4 and lines["Smart Elixir"]["tier"] == 4
    assert "Big Mana Potion" in [ln["name"] for ln in consumables.at_level(d["dungeon"], 55)]
    assert "Mana Potion" not in [ln["name"] for ln in consumables.at_level(d["dungeon"], 55)]
    # the raid kit: the list's lines with a quantity, from 60, extras optional; the watched Rune is left out
    raid = [(ln["name"], ln["qty"], ln["lo"], ln["optional"]) for ln in d["raid"]["lines"]]
    assert raid == [("Big Mana Potion", 8, 60, False), ("Cleric Elixir", 4, 60, True)]
    assert [ln["tier"] for ln in d["raid"]["lines"]] == [1, 3]


def test_build_prices_lines_and_the_addon_gets_only_resolved_items(tmp_path):
    kits = _kits(tmp_path)
    view = pd.DataFrame({"min": [30, 500], "mkt": [32, 520], "qty": [400, 90], "min_med_24h": [29, 480]}, index=[1, 2])
    inv = {"chars": {"Edgarr": {"class": "PRIEST", "level": 47}, "Glas": {"class": "MAGE", "level": "16"}, "X": "junk"}}
    built = consumables.build(kits, view, META, 47, consumables.class_levels(inv))
    assert built["unresolved"] == ["Cheap Scroll", "Nowhere Potion"] and built["level"] == 47
    assert built["levels"] == {"priest": 47, "mage": 16} and built["tiers"]["1"] == "Need"
    tea = built["kits"][0]["lines"][1]
    assert (tea["item"], tea["now"], tea["usual"]) == (1, 30, 29)
    cons = consumables.addon(built)
    assert [k["k"] for k in cons] == ["dungeon", "raid"] and cons[0]["c"] == "priest"
    names = [ln["n"] for ln in cons[0]["l"]]
    assert "Nowhere Potion" not in names
    first = cons[0]["l"][0]
    assert first == {"i": 1, "n": "Sage Tea", "a": 45, "b": 60, "w": "Your drink", "q": 10, "t": 2, "u": 29}
    smart = next(ln for ln in cons[0]["l"] if ln["n"] == "Smart Elixir")
    assert "q" not in smart and smart["o"] == 1 and smart["t"] == 4
    # into the data file: `cons` next to the plan
    lua = site.addon_data(pd.Timestamp("2026-12-14", tz="UTC").to_pydatetime(), None, view, pd.DataFrame(),
                          {"consumables": built}, [], [], pd.DataFrame(), META)
    assert site.addon_file_is_inert(lua) and '"cons":[{"k":"dungeon"' in lua


@pytest.mark.parametrize("bad, words", [
    ({"kits": [{"name": "K", "lines": [{"item": "X", "qty": 0}]}]}, "qty must be a whole number"),
    ({"kits": [{"name": "K", "lines": [{"item": "X", "from": 61}]}]}, "from must be a level"),
    ({"kits": [{"name": "K", "lines": [{"item": "X", "from": 50, "to": 40}]}]}, "from (50) is above to (40)"),
    ({"kits": [{"name": "K", "class": "bard", "lines": [{"item": "X"}]}]}, "class must be one of"),
    ({"kits": [{"name": "K", "list": "nope"}]}, "list must be a list id"),
    ({"kits": [{"name": "K"}]}, "needs lines"),
    ({"kits": [{"name": "K", "lines": [{"item": "X", "tier": 5}]}]}, "tier must be one of"),
])
def test_config_check_names_a_bad_kit(bad, words):
    errs = configcheck.consumables_errors(bad, {"raid-week-1"})
    assert errs and words in errs[0], errs


def test_the_repository_kits_pass_the_check_and_follow_the_levels():
    raw = consumables.load_yaml(REPO / "config" / "consumables.yaml", {})
    assert configcheck.consumables_errors(raw, {"raid-week-1"}) == []
    kits = {k["id"]: k for k in consumables.load(REPO / "config" / "consumables.yaml")}
    at = {lvl: [ln["name"] for ln in consumables.at_level(kits["leveling"], lvl)] for lvl in (47, 49, 55, 60)}
    assert at[47][:3] == ["Major Healing Potion", "Lobster Stew", "Sage's Tea"]     # need first
    assert "Major Mana Potion" not in at[47] and "Major Mana Potion" in at[49]
    # Dec 25 rework (owner: the best he can use, fewer kinds): the Greater elixirs replace the Lesser ones at 55
    assert at[55][0] == "Major Healing Potion" and "Lesser Mageblood Elixir" in at[49]
    assert "Lesser Mageblood Elixir" not in at[55] and "Cleric's Elixir" not in at[55]
    # owner, Dec 25: only the strongest Cleric's elixir he can drink, never the Lesser as a cheaper stand-in
    assert "Cleric's Elixir" in at[49] and all("Lesser Cleric's Elixir" not in at[lvl] for lvl in at)
    # the strongest potion he can drink is the line; the weaker one stays only as "drink what you hold" (tier 4)
    lv53 = {ln["name"]: ln for ln in consumables.at_level(kits["leveling"], 53)}
    assert lv53["Major Mana Potion"]["qty"] == 10 and lv53["Major Healing Potion"]["qty"] == 5
    assert lv53["Superior Mana Potion"]["optional"] and lv53["Superior Healing Potion"]["optional"]
    assert "Greater Mageblood Elixir" in at[55] and "Greater Cleric's Elixir" in at[55]
    assert "Sweetpaw Jam" in at[55] and "Bat Hachee" not in at[55] and "Wicked Smoothie" not in at[55]
    assert "Elixir of Greater Intellect" not in at[60]
    for kit in kits.values():                       # every line ranked, the file kept in rank order
        tiers = [ln["tier"] for ln in kit["lines"]]
        assert tiers == sorted(tiers) and all(ln["optional"] == (ln["tier"] == 4) or kit["id"] == "raid" for ln in kit["lines"])
    raid = {ln["name"] for ln in kits["raid"]["lines"]}
    assert {"Major Mana Potion", "Dark Rune"} <= raid and all(ln["lo"] == 60 for ln in kits["raid"]["lines"])


def test_the_mage_kit_follows_the_alt_from_16_to_60():
    kits = {k["id"]: k for k in consumables.load(REPO / "config" / "consumables.yaml")}
    mage = kits["mage"]
    assert mage["cls"] == "mage"
    at = {lvl: consumables.at_level(mage, lvl) for lvl in (16, 25, 35, 46, 60)}
    names = {lvl: [ln["name"] for ln in lines] for lvl, lines in at.items()}
    # a mage has no heal: a healing potion is always the first line, and its upgrade takes over
    assert names[16][0] == "Healing Potion" and names[25][0] == "Greater Healing Potion"
    assert names[35][0] == "Superior Healing Potion" and names[60][0] == "Major Healing Potion"
    for lvl, lines in at.items():                   # one healing potion, one mana potion, one staff imbue at each level
        assert sum("Healing Potion" in n for n in names[lvl]) == 1, lvl
        assert sum(n.endswith("Mana Potion") and ln["tier"] == 1 for n, ln in zip(names[lvl], lines)) == 1, lvl
        assert sum(n.startswith("Scroll of Imbue") for n in names[lvl]) == 1, lvl
        assert [ln["tier"] for ln in lines] == sorted(ln["tier"] for ln in lines)
    assert "Scroll of Imbue Flame" in names[25] and "Scroll of Imbue Greater Flame" in names[46]
    assert "Rune of Teleportation" not in names[16] and "Rune of Teleportation" in names[25]
    assert "Arcane Powder" in names[60] and "Arcane Powder" not in names[46]
    # no Intellect elixir: Arcane Intellect covers it; no drink: he conjures water
    assert not any("Intellect" in n and "Elixir" in n for lvl in names for n in names[lvl])


# --------------------------------------------------------------------------- in the game
KIT_DATA = """
  WowGoldData = { dataAsOf = T, generated = T - 60, plan = {},
    prices = { [9001] = { m = 520, n = 500 }, [6359] = { m = 32, n = 30 }, [9002] = { m = 15000, n = 14500 } },
    cons = {
      { k = "dungeon", n = "Dungeon kit", c = "priest", p = "5 runs", l = {
          { i = 6359, n = "Sage's Tea", q = 10, a = 45, b = 60, w = "Your drink", u = 29 },
          { i = 9001, n = "Greater Mana Potion", q = 10, a = 1, b = 54, w = "Everyday", u = 480 },
          { i = 9002, n = "Greater Mageblood Elixir", q = 5, a = 55, b = 60, w = "20 mp5", u = 14000 },
          { i = 9003, n = "Cleric's Elixir", q = 2, a = 45, b = 60, o = 1, w = "Hardest runs" } } },
      { k = "mage", n = "Mage kit", c = "mage", l = { { i = 9004, n = "Arcane Powder", q = 20, a = 1, b = 60 } } } } }
  function UnitLevel() return LEVEL end
  LEVEL = 47
"""


def _panel(lua):
    return _list(lua.eval("PANEL()"))


def test_the_auction_house_panel_shows_the_kit_for_your_level_against_your_bags(wow):  # noqa: F811
    g = wow.globals()
    wow.execute(CLIENT_PRICES + AH + KIT_DATA)
    login(wow)
    g.FIRE("AUCTION_HOUSE_SHOW")
    rows = _panel(wow)
    assert "## Dungeon kit, 5 runs | 1 short" in rows, rows
    assert not any("Mage kit" in r for r in rows)                        # another class's kit
    tea = next(r for r in rows if r.startswith("Item 6359"))                 # the bags hold 12 Firefin (id 6359)
    assert tea.endswith("30c each | 12/10"), tea
    mana = next(r for r in rows if r.startswith("Item 9001") or r.startswith("Greater Mana"))
    assert mana == "Greater Mana Potion | buy 10 · 5s each | 0/10 | [Search]", mana
    assert any(r.startswith("Cleric's Elixir | optional · buy 2 | 0/2") for r in rows), rows
    assert not any("Mageblood" in r for r in rows)
    # the Auctionator list holds what is missing (not the optional line), capped 25% over the usual price
    assert _list(wow.eval('AUC.lists["Goblin Ledger consumables"]')) == ["Greater Mana Potion;600;10"]
    # Search all looks the missing ones up too
    wow.execute("GoblinLedgerAHPanel.all.scripts.OnClick(GoblinLedgerAHPanel.all)")
    assert "Greater Mana Potion" in _list(wow.eval("AUC.searches"))[-1]
    # a buy at the auction house counts at once (it waits in the mail)
    wow.execute("C_AuctionHouse.StartCommoditiesPurchase(9001, 4)")
    g.FIRE("COMMODITY_PRICE_UPDATED", 500, 2000)
    wow.execute("C_AuctionHouse.ConfirmCommoditiesPurchase(9001, 4)")
    g.FIRE("COMMODITY_PURCHASE_SUCCEEDED")
    wow.execute("WowGold.AHPanel:Refresh()")
    assert "Greater Mana Potion | buy 6 · 5s each | 4/10 | [Search]" in _panel(wow)
    # the tooltip says what the kit wants
    lines = _list(wow.eval("WowGold.TooltipLines(9001)"))
    assert any(ln[0].strip() == "Consumables" and ln[1] == "carry 10, you have 4" for ln in lines), lines


def test_the_kit_swaps_lines_at_a_new_level_and_a_mage_sees_none(wow):  # noqa: F811
    g = wow.globals()
    wow.execute(CLIENT_PRICES + AH + KIT_DATA + "LEVEL = 55")
    login(wow)
    g.FIRE("AUCTION_HOUSE_SHOW")
    rows = _panel(wow)
    assert any(r.startswith("Greater Mageblood Elixir | buy 5 · 1g 45s each | 0/5") for r in rows), rows
    assert not any(r.startswith("Greater Mana Potion") for r in rows)
    g.SlashCmdList["GOBLINLEDGER"]("kit")
    assert "Consumables to buy for level 55, from need to nice to have" in g.PRINTED and "Greater Mageblood Elixir x5" in g.PRINTED
    wow.execute('function UnitClass() return "Mage", "MAGE" end; WowGold.AHPanel:Refresh()')
    rows = _panel(wow)
    assert "## Mage kit | 1 short" in rows and not any("Dungeon" in r for r in rows)


def test_each_line_says_its_rank_from_need_to_probably_not(wow):  # noqa: F811
    g = wow.globals()
    ranked = (KIT_DATA.replace('w = "Everyday", u = 480 }', 'w = "Everyday", u = 480, t = 1 }')
              .replace('o = 1, w = "Hardest runs" }', 'o = 1, t = 4, w = "Hardest runs" }'))
    wow.execute(CLIENT_PRICES + AH + ranked)
    login(wow)
    g.FIRE("AUCTION_HOUSE_SHOW")
    rows = _panel(wow)
    assert "Greater Mana Potion | Need · buy 10 · 5s each | 0/10 | [Search]" in rows, rows
    assert any(r.startswith("Cleric's Elixir | Probably don't need · buy 2 | 0/2") for r in rows), rows
    tea = next(r for r in rows if r.startswith("Item 6359"))                 # no rank in the file: as before
    assert "Need" not in tea and "optional" not in tea, tea
    g.SlashCmdList["GOBLINLEDGER"]("kit")
    assert "Need: Greater Mana Potion x10" in g.PRINTED


def test_no_kits_in_the_data_file_changes_nothing(wow):  # noqa: F811
    g = wow.globals()
    wow.execute(CLIENT_PRICES + AH + "WowGoldData = { dataAsOf = T, plan = {} }")
    login(wow)
    g.FIRE("AUCTION_HOUSE_SHOW")
    assert not any("kit" in r.lower() for r in _panel(wow))
    assert wow.eval('AUC.lists["Goblin Ledger consumables"]') is None
    g.SlashCmdList["GOBLINLEDGER"]("kit")
    assert "No consumables kit" in g.PRINTED


RESTOCK = """
  WowGoldData = { dataAsOf = T, generated = T - 60, plan = {},
    prices = { [9005] = { m = 5200, n = 5000 }, [9001] = { m = 520, n = 500 }, [9006] = { m = 990, n = 900 } },
    cons = { { k = "leveling", n = "Leveling kit", c = "priest", p = "5 runs + questing", l = {
        { i = 9005, n = "Superior Healing Potion", q = 10, a = 1, b = 54, u = 4000 },
        { i = 9001, n = "Greater Mana Potion", q = 10, a = 1, b = 60, u = 480 },
        { i = 9006, n = "Wicked Smoothie", q = 10, a = 45, b = 60, u = 800 } } } } }
  function UnitLevel() return 47 end
  AUC.advanced = {}
  Auctionator.API.v1.MultiSearchAdvanced = function(c, terms) table.insert(AUC.advanced, terms) end
"""


def _budget_row(lua):
    return next(r for r in _list(lua.eval("PANEL()")) if r.startswith("Restock budget"))


def _restock(lua):
    return lua.eval("GoblinLedgerAHPanel.restock")


def test_restock_works_down_the_list_within_the_budget_one_click_a_line(wow):  # noqa: F811
    g = wow.globals()
    wow.execute(CLIENT_PRICES + AH + RESTOCK)
    login(wow)
    g.FIRE("AUCTION_HOUSE_SHOW")
    b = _restock(wow)
    assert b.shown and b.text_value == "Restock: Superior Healing Potion x10" and not b.disabled
    assert _budget_row(wow) == "Restock budget: no limit | 3 of 3 to buy fit, 6g 40s | [-1g] [+1g]"
    # one click: the next line, searched in Auctionator capped 25% over its usual price
    wow.execute("GoblinLedgerAHPanel.restock.scripts.OnClick(GoblinLedgerAHPanel.restock, 'LeftButton')")
    adv = _list(wow.eval("AUC.advanced"))[-1]
    assert [(t["searchString"], t["maxPrice"]) for t in map(dict, (x.items() for x in _list(adv)))] == [("Superior Healing Potion", 5000)]
    assert PLAIN(wow, wow.eval("GoblinLedgerAHPanel.status.text_value")) == \
        "Buy 10 Superior Healing Potion at up to 50s each. Right-click Restock to skip it."
    # bought: the button moves on
    wow.execute("""C_AuctionHouse.StartCommoditiesPurchase(9005, 10)""")
    g.FIRE("COMMODITY_PRICE_UPDATED", 5000, 50000)
    wow.execute("C_AuctionHouse.ConfirmCommoditiesPurchase(9005, 10)")
    g.FIRE("COMMODITY_PURCHASE_SUCCEEDED")
    wow.execute("WowGold.AHPanel:Refresh()")
    assert _restock(wow).text_value == "Restock: Greater Mana Potion x10"
    # a budget: the top lines that fit; the first that doesn't ends the run
    wow.execute("WowGold.Consumables.SetBudget(5000)")
    assert _budget_row(wow) == "Restock budget: 50s | 1 of 2 to buy fit, 50s · 1 wait | [-1g] [+1g]"
    wow.execute("WowGold.Consumables.SetBudget(500)")
    assert _restock(wow).text_value == "Restock: done within budget" and _restock(wow).disabled
    wow.execute("WowGold.Consumables.SetBudget(0)")
    # right-click skips a line until the auction house closes
    wow.execute("GoblinLedgerAHPanel.restock.scripts.OnClick(GoblinLedgerAHPanel.restock, 'RightButton')")
    assert _restock(wow).text_value == "Restock: Wicked Smoothie x10"
    assert "Skipped Greater Mana Potion" in PLAIN(wow, wow.eval("GoblinLedgerAHPanel.status.text_value"))
    g.FIRE("AUCTION_HOUSE_CLOSED")
    g.FIRE("AUCTION_HOUSE_SHOW")
    assert _restock(wow).text_value == "Restock: Greater Mana Potion x10"
    # /gl kit budget 2 sets it in gold; the chat list says what is over it
    g.SlashCmdList["GOBLINLEDGER"]("kit budget 0.6")
    assert wow.eval("WowGold.UI().kitBudget") == 6000                 # 60s: the Greater Mana fits, not the Smoothie
    g.SlashCmdList["GOBLINLEDGER"]("kit")
    assert "Wicked Smoothie x10  (9s each)  - over budget" in PLAIN(wow, g.PRINTED)


def test_the_budget_buttons_step_a_gold_and_past_the_total_mean_no_limit(wow):  # noqa: F811
    g = wow.globals()
    wow.execute(CLIENT_PRICES + AH + RESTOCK)
    login(wow)
    g.FIRE("AUCTION_HOUSE_SHOW")
    wow.execute("""for _, r in ipairs(WowGold.AHPanel.list:Visible()) do
      if r.data.actions and r.data.actions[1].label == "-1g" then r.data.actions[1].run() end end""")
    assert wow.eval("WowGold.UI().kitBudget") == 60000                # 6g 40s in all: down to 6g
    wow.execute("""for _, r in ipairs(WowGold.AHPanel.list:Visible()) do
      if r.data.actions and r.data.actions[2] and r.data.actions[2].label == "+1g" then r.data.actions[2].run() end end""")
    assert wow.eval("WowGold.UI().kitBudget") == 70000
    wow.execute("""for _, r in ipairs(WowGold.AHPanel.list:Visible()) do
      if r.data.actions and r.data.actions[2] and r.data.actions[2].label == "+1g" then r.data.actions[2].run() end end""")
    assert wow.eval("WowGold.UI().kitBudget") is None                 # past the total: no limit


def test_every_good_a_kit_names_is_his_own_stock_for_the_market_alerts(tmp_path):
    # owner, Dec 27: "i dont want market alerts to sell consumables im holding for my own use"
    kits = _kits(tmp_path)
    own = consumables.own_items(kits, {**META, 7: {"name": "Mana Potion"}, 8: {"name": "Unrelated Ore"}})
    assert own == {1, 2, 3, 4, 5, 7}       # every level, optional lines, the raid kit; both ids named Mana Potion
    assert consumables.own_items([], META) == set() and consumables.own_items(kits, None) == set()
    # the repository's kits name the Wizard Oil that drew a "you hold 3: list some now" spike alert on Dec 28
    real = consumables.own_items(consumables.load(REPO / "config" / "consumables.yaml"), {20750: {"name": "Wizard Oil"}})
    assert real == {20750}
