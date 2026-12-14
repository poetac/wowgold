"""Consumables kits by level: config/consumables.yaml, the data file's `cons`, and the addon's auction house panel."""

from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd
import pytest

from wowgold import configcheck, consumables, site

sys.path.insert(0, str(Path(__file__).parent))
from test_addon import AH, CLIENT_PRICES, _list, login, wow  # noqa: E402,F401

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
    assert [ln["name"] for ln in consumables.at_level(d["dungeon"], 47)][:2] == ["Sage Tea", "Mana Potion"]
    assert "Big Mana Potion" in [ln["name"] for ln in consumables.at_level(d["dungeon"], 55)]
    assert "Mana Potion" not in [ln["name"] for ln in consumables.at_level(d["dungeon"], 55)]
    # the raid kit: the list's lines with a quantity, from 60, extras optional; the watched Rune is left out
    raid = [(ln["name"], ln["qty"], ln["lo"], ln["optional"]) for ln in d["raid"]["lines"]]
    assert raid == [("Big Mana Potion", 8, 60, False), ("Cleric Elixir", 4, 60, True)]


def test_build_prices_lines_and_the_addon_gets_only_resolved_items(tmp_path):
    kits = _kits(tmp_path)
    view = pd.DataFrame({"min": [30, 500], "mkt": [32, 520], "qty": [400, 90], "min_med_24h": [29, 480]}, index=[1, 2])
    built = consumables.build(kits, view, META, 47)
    assert built["unresolved"] == ["Nowhere Potion"] and built["level"] == 47
    tea = built["kits"][0]["lines"][0]
    assert (tea["item"], tea["now"], tea["usual"]) == (1, 30, 29)
    cons = consumables.addon(built)
    assert [k["k"] for k in cons] == ["dungeon", "raid"] and cons[0]["c"] == "priest"
    names = [ln["n"] for ln in cons[0]["l"]]
    assert "Nowhere Potion" not in names
    first = cons[0]["l"][0]
    assert first == {"i": 1, "n": "Sage Tea", "a": 45, "b": 60, "w": "Your drink", "q": 10, "u": 29}
    smart = next(ln for ln in cons[0]["l"] if ln["n"] == "Smart Elixir")
    assert "q" not in smart and smart["o"] == 1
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
])
def test_config_check_names_a_bad_kit(bad, words):
    errs = configcheck.consumables_errors(bad, {"raid-week-1"})
    assert errs and words in errs[0], errs


def test_the_repository_kits_pass_the_check_and_follow_the_levels():
    raw = consumables.load_yaml(REPO / "config" / "consumables.yaml", {})
    assert configcheck.consumables_errors(raw, {"raid-week-1"}) == []
    kits = {k["id"]: k for k in consumables.load(REPO / "config" / "consumables.yaml")}
    at = {lvl: [ln["name"] for ln in consumables.at_level(kits["leveling"], lvl)] for lvl in (47, 49, 55, 60)}
    assert at[47][:3] == ["Superior Healing Potion", "Lesser Mageblood Elixir", "Lesser Mana Oil"]     # the page's order
    assert "Major Mana Potion" not in at[47] and "Major Mana Potion" in at[49]
    assert at[55][:2] == ["Major Healing Potion", "Greater Mageblood Elixir"] and "Lesser Mageblood Elixir" not in at[55]
    assert "Sweetpaw Jam" in at[55] and "Bat Hachee" not in at[55]
    assert "Elixir of Greater Intellect" not in at[60]
    raid = {ln["name"] for ln in kits["raid"]["lines"]}
    assert {"Major Mana Potion", "Dark Rune"} <= raid and all(ln["lo"] == 60 for ln in kits["raid"]["lines"])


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
    assert "Consumables to buy for level 55:" in g.PRINTED and "Greater Mageblood Elixir x5" in g.PRINTED
    wow.execute('function UnitClass() return "Mage", "MAGE" end; WowGold.AHPanel:Refresh()')
    rows = _panel(wow)
    assert "## Mage kit | 1 short" in rows and not any("Dungeon" in r for r in rows)


def test_no_kits_in_the_data_file_changes_nothing(wow):  # noqa: F811
    g = wow.globals()
    wow.execute(CLIENT_PRICES + AH + "WowGoldData = { dataAsOf = T, plan = {} }")
    login(wow)
    g.FIRE("AUCTION_HOUSE_SHOW")
    assert not any("kit" in r.lower() for r in _panel(wow))
    assert wow.eval('AUC.lists["Goblin Ledger consumables"]') is None
    g.SlashCmdList["GOBLINLEDGER"]("kit")
    assert "No consumables kit" in g.PRINTED
