"""Runs the WowGold addon inside a mocked WoW API (Lua via lupa) and checks what it saves.

This catches syntax errors and logic bugs without the game client. The mock follows the modern (12.x)
API that Forever uses; keep it in sync when the addon starts calling something new.
"""

from pathlib import Path

import pytest

lupa = pytest.importorskip("lupa")
try:  # WoW runs Lua 5.1: test the addon on the same version when lupa ships it
    from lupa.lua51 import LuaRuntime, lua_type
except ImportError:  # pragma: no cover
    from lupa import LuaRuntime, lua_type

from wowgold.luaparse import parse_savedvariables, to_lua

ADDON = Path(__file__).resolve().parents[1] / "addon" / "WowGold"

MOCK = r"""
T = 1764300000
function time() return T end
date = os.date
wipe = function(t) for k in pairs(t) do t[k] = nil end return t end
local function newFrame()
  local f = { scripts = {}, events = {}, shown = false }
  local mt = {}
  mt.__index = function(t, k)
    if k == "RegisterEvent" then return function(self, e) self.events[e] = true end end
    if k == "SetScript" then return function(self, n, fn) self.scripts[n] = fn end end
    if k == "HookScript" then return function(self, n, fn) self.scripts[n] = fn end end
    if k == "Show" then return function(self) self.shown = true end end
    if k == "Hide" then return function(self) self.shown = false end end
    if k == "IsShown" then return function(self) return self.shown end end
    if k == "CreateFontString" then return function() return newFrame() end end
    if k == "SetText" then return function(self, s) self.text_value = s end end
    if k == "AddLine" then return function(self, s) self.lines = self.lines or {}; table.insert(self.lines, s) end end
    if k == "AddDoubleLine" then return function(self, a, b) self.lines = self.lines or {}; table.insert(self.lines, a .. "=" .. b) end end
    if type(k) == "string" and k:match("^%u") then return function() end end
    return nil
  end
  return setmetatable(f, mt)
end
FRAMES = {}
function CreateFrame(kind, name, parent, template) local f = newFrame(); table.insert(FRAMES, f); if name then _G[name] = f end; return f end
UIParent = newFrame()
GameTooltip = newFrame()
DEFAULT_CHAT_FRAME = { AddMessage = function(self, m) PRINTED = (PRINTED or "") .. m .. "\n" end }
SlashCmdList = {}
C_Timer = { After = function(d, fn) fn() end }
Enum = { BagIndex = { ReagentBag = 5 }, TooltipDataType = { Item = 0 } }
TOOLTIP_CB = nil
TooltipDataProcessor = { AddTooltipPostCall = function(kind, fn) TOOLTIP_CB = fn end }
function UnitName() return "Ada" end
function GetRealmName() return "Normal" end
function UnitFactionGroup() return "Horde" end
function UnitClass() return "Priest", "PRIEST" end
function UnitRace() return "Undead", "Scourge" end
function UnitLevel() return 38 end
MONEY = 1234567
function GetMoney() return MONEY end
BAGS = { [0] = { {itemID = 4375, stackCount = 20, hyperlink = "|Hitem:4375::|h[Small Flame Sac]|h"},
                  {itemID = 4375, stackCount = 15, hyperlink = "|Hitem:4375::|h[Small Flame Sac]|h"} },
         [5] = { {itemID = 6359, stackCount = 12, hyperlink = "|Hitem:6359::|h[Firefin Snapper]|h"} } }
BANK = { [-1] = { {itemID = 13468, stackCount = 2, hyperlink = "|Hitem:13468::|h[Black Lotus]|h"} } }
C_Container = {
  GetContainerNumSlots = function(bag) local b = BAGS[bag] or (BANKOPEN and BANK[bag]); return b and #b or 0 end,
  GetContainerItemInfo = function(bag, slot) local b = BAGS[bag] or (BANKOPEN and BANK[bag]); return b and b[slot] end,
}
C_Item = { GetItemID = function(loc) return loc.id end, GetItemNameByID = function(id) return nil end }
OWNED = { {auctionID = 77, itemKey = {itemID = 4375}, itemLink = "|Hitem:4375::|h[Small Flame Sac]|h", quantity = 10, buyoutAmount = 9000, status = 0, timeLeftSeconds = 80000} }
C_AuctionHouse = {
  PostCommodity = function() end, PostItem = function() end, StartCommoditiesPurchase = function() end,
  ConfirmCommoditiesPurchase = function() end, PlaceBid = function() end, CancelAuction = function() end,
  QueryOwnedAuctions = function() end,
  GetNumOwnedAuctions = function() return #OWNED end,
  GetOwnedAuctionInfo = function(i) return OWNED[i] end,
  GetAuctionInfoByID = function(id) return { itemKey = {itemID = 12360}, quantity = 1 } end,
}
function hooksecurefunc(tbl, name, fn)
  local orig = tbl[name]
  tbl[name] = function(...) local r = { orig(...) }; fn(...); return (unpack or table.unpack)(r) end
end
AUCTION_SOLD_MAIL_SUBJECT = "Auction successful: %s"
AUCTION_WON_MAIL_SUBJECT = "Auction won: %s"
AUCTION_EXPIRED_MAIL_SUBJECT = "Auction expired: %s"
AUCTION_REMOVED_MAIL_SUBJECT = "Auction cancelled: %s"
ERR_AUCTION_SOLD_S = "A buyer has been found for your auction of %s."
MAIL = { { sender = "Orgrimmar Auction House", subject = "Auction successful: Small Flame Sac", money = 8550, daysLeft = 29.9, hasItem = false,
           invoice = { "seller", "Small Flame Sac", nil, 0, 9000, 100, 450, 0, 0, 10 } } }
function GetInboxNumItems() return #MAIL end
function GetInboxHeaderInfo(i) local m = MAIL[i]; return nil, nil, m.sender, m.subject, m.money, 0, m.daysLeft, m.hasItem end
function GetInboxItemLink() return nil end
function GetInboxItem() return nil end
function GetInboxInvoiceInfo(i) return (unpack or table.unpack)(MAIL[i].invoice) end
function GetProfessions() return 1, 2, nil, 3, 4 end
PROFS = { {"Herbalism", nil, 150, 225}, {"Skinning", nil, 228, 300}, {"Fishing", nil, 226, 300}, {"Cooking", nil, 228, 300} }
function GetProfessionInfo(i) local p = PROFS[i]; return p[1], p[2], p[3], p[4] end
function FIRE(event, ...) for _, f in ipairs(FRAMES) do if f.events[event] and f.scripts.OnEvent then f.scripts.OnEvent(f, event, ...) end end end
"""


def compile_chunk(lua, src: str, name: str):
    """Compile Lua source on 5.1 (loadstring) or 5.2+ (load)."""
    return lua.eval("function(src, name) return assert((loadstring or load)(src, name)) end")(src, name)


def _load(lua, path, ns):
    src = path.read_text(encoding="utf-8")
    chunk = compile_chunk(lua, src, path.name)
    chunk("WowGold", ns)


def _to_py(obj):
    """Convert a lupa table tree to Python (lists for 1..n arrays)."""
    if lua_type(obj) != "table":
        return obj
    keys = list(obj.keys())
    d = {k: _to_py(obj[k]) for k in keys}
    if d and all(isinstance(k, int) for k in d) and sorted(d) == list(range(1, len(d) + 1)):
        return [d[i] for i in range(1, len(d) + 1)]
    return d


@pytest.fixture()
def wow():
    lua = LuaRuntime(unpack_returned_tuples=True)
    lua.execute(MOCK)
    ns = lua.table()
    for f in ("WowGold_Data.lua", "WowGold.lua", "UI.lua"):
        _load(lua, ADDON / f, ns)
    return lua


def test_addon_records_inventory_and_ah(wow):
    g = wow.globals()
    g.FIRE("ADDON_LOADED", "WowGold")
    g.FIRE("PLAYER_LOGIN")
    g.FIRE("BAG_UPDATE_DELAYED")
    g.BANKOPEN = True
    g.FIRE("BANKFRAME_OPENED")
    g.FIRE("AUCTION_HOUSE_SHOW")
    g.FIRE("OWNED_AUCTIONS_UPDATED")
    # post, buy commodities, buy an item, get the sale mail
    wow.execute("C_AuctionHouse.PostCommodity({id = 4375}, 2, 10, 900)")
    wow.execute("C_AuctionHouse.StartCommoditiesPurchase(6359, 5)")
    g.FIRE("COMMODITY_PRICE_UPDATED", 300, 1500)
    wow.execute("C_AuctionHouse.ConfirmCommoditiesPurchase(6359, 5)")
    g.FIRE("COMMODITY_PURCHASE_SUCCEEDED")
    wow.execute("C_AuctionHouse.PlaceBid(991, 330000)")
    g.FIRE("MAIL_SHOW")
    g.FIRE("MAIL_INBOX_UPDATE")  # same mail again must not log twice
    g.FIRE("CHAT_MSG_SYSTEM", "A buyer has been found for your auction of Small Flame Sac.")
    g.MONEY = 1300000
    g.FIRE("PLAYER_MONEY")
    g.FIRE("PLAYER_LOGOUT")

    db = _to_py(g.WowGoldDB)
    ch = db["chars"]["Ada-Normal"]
    assert ch["money"] == 1300000 and ch["level"] == 38 and ch["faction"] == "Horde"
    assert ch["bags"]["items"][4375] == 35 and ch["bags"]["items"][6359] == 12
    assert ch["bank"]["items"][13468] == 2
    assert ch["auctions"]["list"][0]["unit"] == 900
    assert [p["name"] for p in ch["professions"]][:2] == ["Herbalism", "Skinning"]
    kinds = [e["e"] for e in db["log"]]
    assert kinds.count("sold") == 1, kinds
    assert "post" in kinds and kinds.count("buy") == 2 and "sold_notice" in kinds
    buy = next(e for e in db["log"] if e["e"] == "buy" and e.get("commodity"))
    assert buy["item"] == 6359 and buy["qty"] == 5 and buy["total"] == 1500
    sold = next(e for e in db["log"] if e["e"] == "sold")
    assert sold["item"] == 4375 and sold["net"] == 8550 and sold["qty"] == 10

    # what the client would write -> what the server parses
    text = "WowGoldDB = " + to_lua(db)
    parsed = parse_savedvariables(text)["WowGoldDB"]
    assert parsed["chars"]["Ada-Normal"]["bank"]["items"][13468] == 2


def test_plan_window_and_tooltip(wow, tmp_path):
    g = wow.globals()
    wow.execute("""
      WowGoldData = { dataAsOf = T - 1800, prices = { [4375] = { m = 750, n = 700, q = 500, s = 300, lo = 600, md = 720, hi = 900, c = 52 } },
        forecasts = { [4375] = { b = 950, d = T + 86400 * 10 } }, targets = { [4375] = { t = 900, d = T + 86400 * 9, k = "event", id = "B1" } },
        inventory = { [4375] = { total = 100, where = "Ada bags 60" } },
        plan = { headline = "1 to sell, 1 to buy", minutes = 6, sell = { { i = 4375, n = "Small Flame Sac", q = 30, p = 900, w = "target hit" } },
                 buy = { { i = 6049, n = "Fire Protection Potion", q = 2, p = 4600, t = 6000, w = "event" } }, hold = {}, wild = {}, alerts = { "x" } } }
    """)
    g.FIRE("ADDON_LOADED", "WowGold")
    g.FIRE("PLAYER_LOGIN")
    g.SlashCmdList["WOWGOLD"]("")
    tip = wow.eval("GameTooltip")
    wow.execute("TOOLTIP_CB(GameTooltip, { id = 4375 })")
    lines = list(_to_py(tip.lines))
    assert any("market" in l for l in lines) and any("your target" in l for l in lines) and any("you hold" in l for l in lines)
    assert "Type /wg" in (g.PRINTED or "")


def test_uses_auctionator_when_present(wow):
    """With Auctionator loaded: buys go into its shopping list, clicks search through it, tooltips don't repeat its price."""
    g = wow.globals()
    wow.execute("""
      AUC = { lists = {}, searches = {} }
      Auctionator = { API = { v1 = {
        GetAuctionPriceByItemID = function(caller, id) assert(caller == "WowGold"); if id == 4375 then return 640 end; if id == 6049 then return 4500 end end,
        GetAuctionAgeByItemID = function(caller, id) return 0 end,
        ConvertToSearchString = function(caller, t) return '"' .. t.searchString .. '";;;;;;;;;;' .. tostring(t.maxPrice) .. ';;' .. tostring(t.quantity) end,
        CreateShoppingList = function(caller, name, terms) AUC.lists[name] = terms end,
        MultiSearchExact = function(caller, terms) table.insert(AUC.searches, terms[1]) end,
      } } }
      WowGoldData = { dataAsOf = T - 1800, prices = { [4375] = { m = 750, n = 700, q = 500, s = 300, lo = 600, md = 720, hi = 900, c = 52 } },
        targets = { [4375] = { t = 900, d = T + 86400 * 9, k = "event", id = "B1" } }, inventory = {},
        plan = { headline = "1 to buy", minutes = 3, sell = {}, hold = {}, alerts = {},
                 buy = { { i = 6049, n = "Fire Protection Potion", q = 2, p = 4600, t = 6000, w = "event" } },
                 wild = { { i = 4375, n = "Small Flame Sac", q = 5, p = 650, t = 900, w = "runup" } } } }
    """)
    g.FIRE("ADDON_LOADED", "WowGold")
    g.FIRE("PLAYER_LOGIN")
    g.FIRE("AUCTION_HOUSE_SHOW")
    terms = list(_to_py(wow.eval('AUC.lists["WowGold buys"]')))
    assert len(terms) == 2 and '"Fire Protection Potion"' in terms[0] and "4600" in terms[0] and ";;2" in terms[0]
    # the tooltip compares Auctionator's scan with our market instead of printing a second price
    tip = wow.eval("GameTooltip")
    wow.execute("TOOLTIP_CB(GameTooltip, { id = 4375 })")
    lines = list(_to_py(tip.lines))
    assert any("vs market" in l and "-15%" in l for l in lines), lines
    assert not any("WowGold|r market" in l for l in lines)
    # clicking a plan row searches through Auctionator
    wow.execute("""
      for _, f in ipairs(FRAMES) do
        if rawget(f, "searchName") == "Fire Protection Potion" and f.scripts.OnClick then f.scripts.OnClick(f) end
      end
    """)
    assert list(_to_py(wow.eval("AUC.searches"))) == ["Fire Protection Potion"]
    g.SlashCmdList["WOWGOLD"]("list")
    assert "now has 2 items" in (g.PRINTED or "")


def test_names_new_items_from_the_client(wow):
    """Items the toolkit can't name are looked up with GetItemInfo, a few per tick, retrying uncached ones."""
    g = wow.globals()
    wow.execute("""
      ASKED = {}
      TICKERS = {}
      C_Timer.NewTicker = function(d, fn) local t = { fn = fn, Cancel = function(self) self.cancelled = true end }; table.insert(TICKERS, t); return t end
      GetItemInfo = function(id)
        ASKED[id] = (ASKED[id] or 0) + 1
        if id == 252605 and ASKED[id] == 1 then return nil end  -- not cached on the first ask
        if id == 999999 then return nil end                      -- never answers
        return "Forever Thing " .. id, "link", 3, 60, 55, "Trade Goods", "Elemental", 20, "", 0, 1500, 7, 10, 0
      end
      WowGoldData = { dataAsOf = T, want = { 252605, 252483, 999999 }, plan = {} }
    """)
    g.FIRE("ADDON_LOADED", "WowGold")
    g.FIRE("PLAYER_LOGIN")  # the mock C_Timer.After runs at once, so this queues the wanted ids
    for _ in range(6):
        wow.execute("for _, t in ipairs(TICKERS) do if not t.cancelled then t.fn() end end")
    items = _to_py(wow.eval("WowGoldDB.items"))
    assert items[252605]["n"] == "Forever Thing 252605" and items[252483]["c"] == 7 and items[252483]["sk"] == 20
    assert 999999 not in items and wow.eval("ASKED[999999]") == 4


def test_nudges_for_a_fresh_auctionator_scan_once_a_day(wow):
    g = wow.globals()
    wow.execute("""
      Auctionator = { API = { v1 = { CreateShoppingList = function() end, ConvertToSearchString = function(c, t) return t.searchString end } } }
      WowGoldData = { src = "auctionator", dataAsOf = T - 30 * 3600, plan = { buy = {} } }
    """)
    g.FIRE("ADDON_LOADED", "WowGold")
    g.FIRE("PLAYER_LOGIN")
    g.FIRE("AUCTION_HOUSE_SHOW")
    assert "30 hours old" in (g.PRINTED or "") and "Full Scan" in (g.PRINTED or "")
    wow.execute("PRINTED = ''")
    g.FIRE("AUCTION_HOUSE_SHOW")
    assert "hours old" not in (g.PRINTED or "")


def test_logging_out_keeps_gold_and_bags(wow):
    """Switching characters: at PLAYER_LOGOUT the client reads 0 gold and empty bags. The last good values stay."""
    g = wow.globals()
    g.FIRE("ADDON_LOADED", "WowGold")
    g.FIRE("PLAYER_LOGIN")
    wow.execute("MONEY = 0; BAGS = {}")  # what the client returns while tearing the character down
    g.FIRE("BAG_UPDATE_DELAYED")
    g.FIRE("PLAYER_LOGOUT")
    ch = _to_py(g.WowGoldDB)["chars"]["Ada-Normal"]
    assert ch["money"] == 1234567
    assert ch["bags"]["items"][4375] == 35 and ch["realm"] == "Normal"
