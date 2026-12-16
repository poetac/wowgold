# ruff: noqa: F811  (pytest fixtures imported from test_addon are parameters here by design)
"""Goblin Ledger and Goblin Scout never throw a Lua error in the game.

A Lua error pops a dialog mid-play, and an error in a handler that records purchases, sales or mail loses the row the
whole ledger depends on. These tests feed both addons what the real client can hand them (nil from an uncached item,
an empty realm, mail without attachments, a battle pet cage, an Auctionator of another version, an old or broken
SavedVariables file, events before the addon has loaded) and run deferred work (timers, hooks, clicks, slash
commands) outside the event handler's protection, as the game does. An error is recorded where /gl debug and the bug
report see it, and said once in chat: never thrown, never hidden."""

import pytest

pytest.importorskip("lupa")

from test_addon import AH, CLIENT_PRICES, FLIPS, QUEST_DATA, _list, _to_py, login, wow  # noqa: E402,F401
from test_contrib import scout  # noqa: E402,F401

# The game runs C_Timer callbacks later, outside the event handler that scheduled them (the mock runs them at once).
DEFERRED = """
  LATER = {}
  C_Timer.After = function(d, fn) table.insert(LATER, fn) end
  C_Timer.NewTicker = function(d, fn) local t = { fn = fn, Cancel = function(self) self.cancelled = true end }
    table.insert(LATER, function() if not t.cancelled then fn() end end); return t end
  function RUN_LATER() local list = LATER; LATER = {}; for _, fn in ipairs(list) do fn() end end
"""


def errors(wow):
    return _list(wow.eval("WowGoldDB.uiErrors"))


def where(wow):
    return [e["where"] for e in errors(wow)]


def test_a_broken_hook_never_reaches_the_game_and_is_recorded(wow):
    """The purchase hooks run inside the game's own C_AuctionHouse calls: an error there must not surface."""
    g = login(wow)
    g.PRINTED = ""
    wow.execute("WowGold.Log = function() error('disk full') end")
    wow.execute("C_AuctionHouse.PostCommodity({id = 4375}, 2, 10, 900)")      # would raise without the guard
    wow.execute("C_AuctionHouse.PlaceBid(991, 330000)")
    assert where(wow) == ["PostCommodity", "PlaceBid"]
    assert "disk full" in errors(wow)[0]["err"]
    # said once in chat, so it isn't hidden, with the way to report it
    printed = g.PRINTED or ""
    assert printed.count("caught an error") == 1 and "/gl bug" in printed


def test_deferred_work_is_guarded_like_the_events(wow):
    """Timers run after the handler returned: the bag rescan, the login look, the item-name ticker, the redraw."""
    wow.execute(DEFERRED + """
      WowGoldData = { dataAsOf = T, want = { 252605 }, plan = {} }
      GetItemInfo = function() error("client hiccup") end
    """)
    g = login(wow)
    wow.execute("C_Container.GetContainerItemInfo = function() error('bag gone') end")
    g.FIRE("BAG_UPDATE_DELAYED")
    for _ in range(3):
        wow.execute("RUN_LATER()")    # raised out of the timer before
    w = where(wow)
    assert any(x.startswith("timer") for x in w), w
    # the bag scan works again once the client does
    wow.execute("C_Container.GetContainerItemInfo = function(bag, slot) local b = BAGS[bag]; return b and b[slot] end")
    g.FIRE("BAG_UPDATE_DELAYED")
    wow.execute("RUN_LATER()")
    assert _to_py(wow.eval('WowGoldDB.chars["Ada-Normal"].bags.items'))[4375] == 35


def test_the_auction_house_panel_opens_on_a_later_frame_without_throwing(wow):
    wow.execute(CLIENT_PRICES + QUEST_DATA + AH + DEFERRED)
    g = login(wow)
    wow.execute("WowGold.AHPanel.BigFlip = function() error('bad flip') end")
    g.FIRE("AUCTION_HOUSE_SHOW")
    wow.execute("RUN_LATER()")
    assert "timer:ahpanel" in where(wow)


def test_slash_commands_clicks_and_keys_never_throw(wow):
    g = login(wow)
    wow.execute("GetProfessions = function() error('no professions yet') end")
    g.SlashCmdList["GOBLINLEDGER"]("scan")
    for arg in ("scale", "scale x", "scale 1e999", "scale -5", "dump nothing", "bug", "  ", "WAGERS", "unknown thing"):
        g.SlashCmdList["GOBLINLEDGER"](arg)
    g.SlashCmdList["GOBLINLEDGER"](None)
    assert wow.eval("WowGoldDB.ui.scale") == 0.6
    assert "slash" in where(wow)
    # the key bindings and the addon compartment call into the windows
    wow.execute("WowGold.QuestLog.Toggle = function() error('window broke') end")
    wow.execute('GoblinLedger_Toggle("wagers"); GoblinLedger_OnAddonCompartmentClick("WowGold", "LeftButton")')
    assert where(wow).count("binding") == 1 and where(wow).count("compartment") == 1


def test_a_row_button_click_that_breaks_is_recorded(wow):
    wow.execute(CLIENT_PRICES + QUEST_DATA + AH)
    g = login(wow)
    g.SlashCmdList["GOBLINLEDGER"]("wagers")
    wow.execute("WowGold.Decide = function() error('decide broke') end")
    wow.execute("""
      for _, f in ipairs(FRAMES) do
        local a = rawget(f, 'act')
        if a and a.action == 'place' and f:IsVisible() and f.scripts.OnClick then f.scripts.OnClick(f); break end
      end
    """)
    assert "click" in where(wow)


def test_a_realm_the_game_names_only_sometimes_is_one_character(wow):
    """Forever's GetRealmName() answers "" at times: the character was saved as "Ada" and, in a session that got the
    realm, as "Ada-Normal". Twice the gold would count toward the mount. The realm-less entry is folded in."""
    wow.execute("""
      WowGoldDB = { chars = {
        Ada = { name = "Ada", money = 500000, moneyAt = T - 50, bags = { at = T - 50, items = { [2589] = 3 } },
                note = "newer" },
        ["Ada-Normal"] = { name = "Ada", realm = "Normal", money = 400000, moneyAt = T - 100, mail = { at = T - 100, items = {} },
                note = "older" },
        Bo = { name = "Bo", money = 7 } } }
    """)
    g = login(wow)
    chars = _to_py(g.WowGoldDB)["chars"]
    assert "Ada" not in chars and "Bo" in chars                 # Bo has no twin: left as he is
    ada = chars["Ada-Normal"]
    assert ada["mail"]["at"] == 1764300000 - 100              # kept from the realm entry
    assert ada["note"] == "newer"                              # other fields from the entry read last
    assert ada["money"] == 1234567                             # live gold, once
    assert wow.eval("WowGold.TotalGold()") == 1234567 + 7
    # and a session where the realm reads "" uses the entry that has one, instead of starting a second
    wow.execute('function GetRealmName() return "" end')
    wow.execute("WowGold.InitDB()")
    assert sorted(_to_py(g.WowGoldDB)["chars"]) == ["Ada-Normal", "Bo"]


def test_events_before_the_addon_loaded_are_safe(wow):
    g = wow.globals()
    for ev in ("PLAYER_MONEY", "BAG_UPDATE_DELAYED", "MAIL_SHOW", "COMMODITY_PURCHASE_SUCCEEDED", "LOOT_OPENED",
               "AUCTION_HOUSE_SHOW", "AUCTION_HOUSE_CLOSED", "MERCHANT_SHOW", "PLAYER_LEVEL_UP", "TRADE_SKILL_SHOW",
               "CHAT_MSG_SYSTEM", "GET_ITEM_INFO_RECEIVED", "PLAYER_LOGOUT"):
        g.FIRE(ev)
    assert _list(wow.eval("WowGold.errors")) == []
    login(wow)
    assert errors(wow) == []


def test_login_without_a_working_addon_loaded_still_records(wow):
    """If ADDON_LOADED failed halfway (the character not set up), PLAYER_LOGIN sets it up instead of failing."""
    g = wow.globals()
    wow.execute("local real = UnitClass; UnitClass = function() error('not yet') end; REAL_UNITCLASS = real")
    g.FIRE("ADDON_LOADED", "WowGold")
    wow.execute("UnitClass = REAL_UNITCLASS")
    g.FIRE("PLAYER_LOGIN")
    assert wow.eval('WowGoldDB.chars["Ada-Normal"].class') == "PRIEST"
    assert wow.eval('WowGoldDB.chars["Ada-Normal"].bags ~= nil')


def test_odd_mail_is_read_without_errors(wow):
    """Mail with hasItem but no attachment links, no money, no subject, no days left, an invoice of nils; a seen-mail
    memory from an older version holding non-numbers when it is pruned."""
    wow.execute("""
      MAIL = {
        { sender = "x", subject = nil, money = nil, daysLeft = nil, hasItem = true, invoice = {} },
        { sender = "AH", subject = "Auction won: Linen Cloth", money = 0, daysLeft = nil, hasItem = 1,
          items = { { id = 2589, count = nil, name = "Linen Cloth" } }, invoice = { "buyer", nil, nil, nil, nil } },
        { sender = "AH", subject = "Auction successful: Small Flame Sac (5)", money = 0, daysLeft = 3, hasItem = false,
          invoice = { "seller", "Small Flame Sac", nil, nil, nil, nil, nil, nil, nil, nil, nil, nil } },
      }
      GetInboxItemLink = function(i, a)
        local it = MAIL[i] and MAIL[i].items and MAIL[i].items[a]
        return it and ("|Hitem:" .. it.id .. "::|h[" .. it.name .. "]|h") or nil
      end
    """)
    g = login(wow)
    seen = {f"k{i}": i for i in range(3100)}
    seen.update({"bad": "x", "worse": True})
    g.WowGoldDB.mailSeen = wow.table_from(seen)
    g.FIRE("MAIL_SHOW")
    assert errors(wow) == []
    kinds = [e["e"] for e in _list(wow.eval("WowGoldDB.log"))]
    assert kinds.count("won") == 1 and kinds.count("sold") == 1
    assert _to_py(wow.eval('WowGoldDB.chars["Ada-Normal"].mail.items'))[2589] == 1
    assert wow.eval("WowGoldDB.mailSeen.bad") is None   # pruned, not compared


def test_a_battle_pet_cage_is_not_a_free_slot(wow):
    wow.execute("""BAGS = { [0] = { {itemID = 4375, stackCount = 20, hyperlink = "|Hitem:4375::|h[Small Flame Sac]|h"},
                                    {stackCount = 1, hyperlink = "|Hbattlepet:39:1:3:151:10:12:0|h[Cat]|h"} } }""")
    login(wow)
    bags = _to_py(wow.eval('WowGoldDB.chars["Ada-Normal"].bags'))
    assert bags["slots"] == 2 and bags["free"] == 0 and bags["items"] == {4375: 20}


def test_an_auctionator_of_another_version_breaks_no_screen(wow):
    """Prices that aren't numbers, functions that throw, a v1 table missing what we call."""
    from test_addon import every_screen

    wow.execute(CLIENT_PRICES + QUEST_DATA + AH + """
      Auctionator.API.v1.GetAuctionPriceByItemID = function(c, id) return id == 4375 and "12s" or { 1 } end
      Auctionator.API.v1.GetAuctionAgeByItemID = function() return "old" end
      Auctionator.API.v1.MultiSearchExact = function() error("signature changed") end
      Auctionator.API.v1.CreateShoppingList = nil
    """)
    login(wow)
    assert wow.eval("WowGold.AuctionatorPrice(4375)") is None
    assert every_screen(wow) == []
    wow.execute("Auctionator = { API = 5 }")
    assert every_screen(wow) == []
    wow.execute("Auctionator = nil")
    assert every_screen(wow) == []


def test_the_item_names_memory_is_capped(wow):
    wow.execute("WowGoldDB = { items = {} }; for i = 1, 4200 do WowGoldDB.items[i] = { n = 'x', at = i } end")
    login(wow)
    items = _to_py(wow.eval("WowGoldDB.items"))
    assert len(items) == wow.eval("WowGold.ITEMS_CAP") and 4200 in items and 1 not in items


def test_a_data_file_from_a_newer_toolkit_says_so(wow):
    """Version skew: a data file whose schema is newer than this addon reads what it can and says to update."""
    wow.execute("""WowGoldDataRaw = '{"schema": 9, "dataAsOf": ' .. T .. ', "plan": {"headline": "new"}}'""")
    g = login(wow)
    wow.execute("WowGold:WriteReport()")
    assert wow.eval("WowGold.Data().plan.headline") == "new"
    rep = " ".join(_list(wow.eval("WowGoldDB.uiReport.lines")))
    assert "schema 9" in rep
    assert "newer than this addon" in (g.PRINTED or "")


def test_a_truncated_data_file_is_reported_once_and_breaks_nothing(wow):
    from test_addon import every_screen

    wow.execute("""WowGoldDataRaw = '{"schema": 1, "dataAsOf": 17643, "plan": {"headl'""")
    g = login(wow)
    assert every_screen(wow) == [] or where(wow) == ["data file"]
    assert (g.PRINTED or "").count("couldn't read its data file") == 1


def test_sell_flips_waits_out_combat(wow):
    """Selling is a click of yours at the merchant; in combat the game would block it, so the click says why."""
    g = wow.globals()
    wow.execute(CLIENT_PRICES + AH + FLIPS + """
      BAGS[1] = { {itemID = 5530, stackCount = 5, hyperlink = "x"} }
      COMBAT = true
      function InCombatLockdown() return COMBAT end
    """)
    login(wow)
    wow.execute("WowGold.Flips.Lots()[5530] = { q = 5, c = 450 }; MerchantFrame:Show()")
    g.FIRE("MERCHANT_SHOW")
    g.PRINTED = ""
    wow.execute("WowGold.Flips.ButtonFrame().scripts.OnClick(WowGold.Flips.ButtonFrame())")
    assert _list(wow.eval("SOLD_SLOTS")) == [] and "combat" in (g.PRINTED or "")
    g.COMBAT = False
    wow.execute("WowGold.Flips.ButtonFrame().scripts.OnClick(WowGold.Flips.ButtonFrame())")
    assert _list(wow.eval("SOLD_SLOTS")) == ["1:1"]


# ------------------------------------------------------------------------------------------------- Goblin Scout
def test_scout_keeps_the_errors_it_catches_and_says_so(scout):  # noqa: F811
    g = scout.globals()
    g.FIRE("ADDON_LOADED", "WowGoldScout")
    g.PRINTED = ""
    scout.execute("C_AuctionHouse.GetBrowseResults = function() error('changed') end")
    g.FIRE("AUCTION_HOUSE_BROWSE_RESULTS_UPDATED")
    g.FIRE("AUCTION_HOUSE_BROWSE_RESULTS_UPDATED")
    errs = _list(scout.eval("WowGoldScoutDB.errs"))
    assert len(errs) == 2 and errs[0]["where"] == "AUCTION_HOUSE_BROWSE_RESULTS_UPDATED" and "changed" in errs[0]["err"]
    assert (g.PRINTED or "").count("caught an error") == 1
    g.PRINTED = ""
    g.SlashCmdList["GOBLINSCOUT"]("")
    assert "2 errors caught" in (g.PRINTED or "")
    # a bug report carries the last of them
    g.SlashCmdList["GOBLINSCOUT"]("bug prices stopped")
    bug = _list(scout.eval("WowGoldScoutDB.bugs"))[-1]
    assert "changed" in " ".join(bug["errors"])


def test_scout_errors_are_capped_and_slash_never_throws(scout):  # noqa: F811
    g = scout.globals()
    g.FIRE("ADDON_LOADED", "WowGoldScout")
    scout.execute("C_AuctionHouse.GetBrowseResults = function() error('changed') end")
    for _ in range(40):
        g.FIRE("AUCTION_HOUSE_BROWSE_RESULTS_UPDATED")
    assert len(_list(scout.eval("WowGoldScoutDB.errs"))) == scout.eval("GoblinScout.MAX_ERRS")
    scout.execute("GoblinScout.Status = function() error('status broke') end")
    g.SlashCmdList["GOBLINSCOUT"]("")
    g.SlashCmdList["GOBLINSCOUT"](None)
    assert _list(scout.eval("WowGoldScoutDB.errs"))[-1]["where"] == "slash"


def test_a_secret_chat_string_is_skipped(wow):
    """Dec 10, 2026: the client handed CHAT_MSG_SYSTEM a secret string ("attempt to index local 'msg' (a secret string
    value ...)", twelve times in one evening). A secret can't be read: it is skipped, with no error and no row."""
    g = login(wow)
    sale = "A buyer has been found for your auction of Small Flame Sac."
    wow.execute('SECRETS = {}; function issecretvalue(v) return SECRETS[v] == true end')
    wow.execute(f'SECRETS["{sale}"] = true')
    before = len(_list(wow.eval("WowGoldDB.log")))
    g.FIRE("CHAT_MSG_SYSTEM", sale)
    g.FIRE("UI_ERROR_MESSAGE", 0, sale)
    assert errors(wow) == [] and len(_list(wow.eval("WowGoldDB.log"))) == before
    wow.execute("SECRETS = {}")
    g.FIRE("CHAT_MSG_SYSTEM", sale)              # an ordinary string still logs the notice
    assert [e["e"] for e in _list(wow.eval("WowGoldDB.log"))][-1] == "sold_notice"
