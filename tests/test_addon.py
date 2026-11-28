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


def addon_files(toc: str = "WowGold.toc") -> list[str]:
    """The Lua files the client loads, in TOC order (both TOCs must list the same files)."""
    lines = (ADDON / toc).read_text(encoding="utf-8").splitlines()
    return [ln.strip() for ln in lines if ln.strip() and not ln.startswith("#")]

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
    for f in addon_files():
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
    assert "Type /gl" in (g.PRINTED or "")


def test_uses_auctionator_when_present(wow):
    """With Auctionator loaded: buys go into its shopping list, Quest Log clicks search through it, tooltips don't
    repeat its price."""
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
    terms = list(_to_py(wow.eval('AUC.lists["Goblin Ledger buys"]')))
    assert len(terms) == 2 and '"Fire Protection Potion"' in terms[0] and "4600" in terms[0] and ";;2" in terms[0]
    # the tooltip compares Auctionator's scan with our market instead of printing a second price
    tip = wow.eval("GameTooltip")
    wow.execute("TOOLTIP_CB(GameTooltip, { id = 4375 })")
    lines = list(_to_py(tip.lines))
    assert any("vs market" in l and "-15%" in l for l in lines), lines
    assert not any("Goblin Ledger|r market" in l for l in lines)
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


# --------------------------------------------------------------------------- Goblin Ledger: merchant floor
CLIENT_PRICES = """
  SELL = { [4375] = 1500, [2589] = 13, [6359] = 40, [17202] = 0 }   -- what the client says a merchant pays
  GetItemInfo = function(id)
    local sp = SELL[id]
    if sp == nil then return nil end                                   -- not in the client's cache
    return "Item " .. id, "link", 1, 10, 0, "Trade Goods", "Cloth", 20, "", 0, sp, 7, 5, 0
  end
  Auctionator = { API = { v1 = {
    GetAuctionPriceByItemID = function(caller, id)
      local p = { [4375] = 1200, [2589] = 8, [6359] = 39, [17202] = 5, [9999] = 10 }
      return p[id]
    end,
    GetAuctionAgeByItemID = function() return 0 end,
    ConvertToSearchString = function(c, t) return t.searchString end, CreateShoppingList = function() end } } }
"""


def test_merchant_floor_trusts_the_clients_vendor_price(wow):
    """Flips compare Auctionator's scan with what the game client says a merchant pays; the data file's vendor price
    only counts (as unconfirmed) when the client has never answered. Everything seen is written to WowGoldDB.vendor."""
    g = wow.globals()
    wow.execute(CLIENT_PRICES + """
      WowGoldData = { dataAsOf = T, plan = {}, flips = {
          { i = 2589, n = "Linen Cloth", v = 99, b = 90, u = 40, p = 3000 },  -- stale toolkit price: the client's 13c wins
          { i = 17202, n = "Snowball", v = 50, b = 40, u = 5, p = 100 },      -- the client says a merchant won't buy it
          { i = 9999, n = "Mystery", v = 30, b = 25, u = 3, p = 50 } } }        -- the client doesn't know it yet
    """)
    g.FIRE("ADDON_LOADED", "WowGold")
    g.FIRE("PLAYER_LOGIN")
    by = {r["item"]: r for r in _to_py(wow.eval("WowGold.Merchant.Find()"))}
    assert by[2589]["vendor"] == 13 and by[2589]["gain"] == 5 and not by[2589]["unconfirmed"]
    assert by[4375]["held"] == 35 and by[4375]["vendor"] == 1500 and by[4375]["gain"] == 300  # in the bags
    assert 17202 not in by and 6359 not in by  # unsellable; and 39c vs 40c is inside the 10% margin
    assert by[9999]["unconfirmed"] is True
    lines = [wow.eval("WowGold.Merchant.Describe")(r) for r in wow.eval("WowGold.Merchant.Find()").values()]
    assert any("vendor your 35, don't post them" in l for l in lines)
    assert any("Item 2589: buy on the AH, sell to a merchant: +5c each" in l for l in lines)  # the client's name wins
    assert any("Mystery" in l and "not confirmed in game" in l for l in lines)
    g.FIRE("AUCTION_HOUSE_SHOW")
    printed = g.PRINTED or ""
    assert "Merchant floor: 2 items on the AH" in printed and "vendor those" in printed and "/gl flips" in printed
    wow.execute("TOOLTIP_CB(GameTooltip, { id = 2589 })")
    tip = list(_to_py(wow.eval("GameTooltip.lines")))
    assert any(l.startswith("  Merchant floor=13c") and "AH under the floor!" in l for l in tip), tip
    vendor = _to_py(wow.eval("WowGoldDB.vendor"))
    assert vendor[4375]["p"] == 1500 and vendor[6359]["p"] == 40 and vendor[4375]["c"] == "Ada"  # bag scan
    assert vendor[2589]["p"] == 13 and vendor[17202]["p"] == 0  # data-file candidates; 0 = a merchant won't buy it
    assert 9999 not in vendor


def test_vendor_record_is_capped_keeping_the_newest(wow):
    g = wow.globals()
    wow.execute('GetItemInfo = function(id) return "X", "l", 1, 1, 0, "a", "b", 1, "", 0, 7, 7, 5, 0 end')
    g.FIRE("ADDON_LOADED", "WowGold")
    g.FIRE("PLAYER_LOGIN")
    wow.execute("for id = 100001, 105400 do T = T + 1; WowGold.RecordVendor(id) end")
    v = _to_py(wow.eval("WowGoldDB.vendor"))
    assert 5000 <= len(v) <= 5250
    assert 105400 in v and 100001 not in v and 4375 not in v  # the oldest sightings went first


# --------------------------------------------------------------------------- Goblin Ledger: the Quest Log
QUEST_DATA = """
  WowGoldData = { dataAsOf = T, plan = { headline = "2 quests", minutes = 4,
      wc = { b = 50000, x = 10000, a = 40000 }, goal = { n = "Riding at 40", g = 1200000, pr = 0.1 } },
    wagers = {
      { id = "swing:2447:2026-11-28", k = "swing", i = 2447, n = "Peacebloom", q = 20, e = 1200, c = 24000, t = 1500,
        by = T + 6 * 86400, f = 10, ph = 0.62, up = 4500, dn = -3500, ev = 1200, r = "low", w = "Bottom of its range", src = "forecast" },
      { id = "event:13463:2026-11-28", k = "event", i = 13463, n = "Dreamfoil", q = 5, e = 9000, c = 45000, t = 13000,
        by = T + 10 * 86400, ph = 0.4, up = 16000, dn = -12000, ev = 1000, r = "high", w = "Raids" } },
    scout = { { id = "R20261128-0042-01", t = "Flasks run up before raids", s = "Accepting adds a run-up profile." } },
    arena = { season = 2, murloc = 1.7, top = { { n = "Bargain Hunter #12", d = "Buys herbs on dips", f = 2.4, r = 0.12 } },
              glad = { { id = "R20261128-0042-02", n = "Bargain Hunter #12", d = "Buys herbs on dips" }, { n = "Vulture #7", d = "Buys crashes" } } },
    done = { ["event:13463:2026-11-28"] = "skip" }, doneUids = {} }
  function CLICK(action, target)
    for _, f in ipairs(FRAMES) do
      local a = rawget(f, "act")
      if a and f.shown and f.scripts.OnClick and (a.action == action or (action == "undo" and a.undo)) and a.target == target then
        f.scripts.OnClick(f)
        return true
      end
    end
    return false
  end
  function ROWTEXTS()
    local out = {}
    for _, f in ipairs(FRAMES) do
      local t = rawget(f, "text")
      if type(t) == "table" and f.shown and rawget(t, "text_value") and t.text_value ~= "" then table.insert(out, t.text_value) end
    end
    return out
  end
"""


def test_quest_log_records_decisions(wow):
    g = wow.globals()
    wow.execute(QUEST_DATA)
    g.FIRE("ADDON_LOADED", "WowGold")
    g.FIRE("PLAYER_LOGIN")
    g.SlashCmdList["GOBLINLEDGER"]("wagers")
    texts = list(_to_py(wow.eval("ROWTEXTS()")))
    assert any("Peacebloom|r x20: buy at 12s 0c or less, sell at 15s 0c by" in t for t in texts), texts
    assert any("62% chance" in t and "+45s if it hits" in t and "-35s in a bad case" in t and "expected +12s" in t for t in texts)
    assert any("Dreamfoil" in t and "Skipped" in t for t in texts)  # already decided in Discord: no buttons
    assert not wow.eval('CLICK("place", "event:13463:2026-11-28")')
    sub = wow.eval("GoblinLedgerQuestLog.sub.text_value")
    assert "War Chest 4g 0s free of 5g 0s" in sub and "Riding at 40 10%" in sub
    # place, undo, skip
    assert wow.eval('CLICK("place", "swing:2447:2026-11-28")')
    dec = _to_py(wow.eval("WowGoldDB.decisions"))
    assert len(dec) == 1 and dec[0]["kind"] == "wager" and dec[0]["action"] == "place" and dec[0]["by"] == "Ada"
    assert dec[0]["uid"] == "addon:Ada:1764300000:1"
    assert "Saved. /reload sends it now" in wow.eval("GoblinLedgerQuestLog.status.text_value")
    assert any("Peacebloom" in t and "Placed" in t for t in _to_py(wow.eval("ROWTEXTS()")))
    assert wow.eval('CLICK("undo", "swing:2447:2026-11-28")')
    assert len(_to_py(wow.eval("WowGoldDB.decisions")) or []) == 0
    assert wow.eval('CLICK("skip", "swing:2447:2026-11-28")')
    # scout report and arena
    g.SlashCmdList["WOWGOLD"]("scout")
    assert wow.eval('CLICK("accept", "R20261128-0042-01")')
    g.SlashCmdList["GOBLINLEDGER"]("arena")
    texts = list(_to_py(wow.eval("ROWTEXTS()")))
    assert any("Season 2" in t and "1.70" in t for t in texts) and any("next scout report asks you" in t for t in texts)
    assert wow.eval('CLICK("accept", "R20261128-0042-02")')  # Hire
    dec = _to_py(wow.eval("WowGoldDB.decisions"))
    assert [(d["kind"], d["target"], d["action"]) for d in dec] == [
        ("wager", "swing:2447:2026-11-28", "skip"), ("research", "R20261128-0042-01", "accept"),
        ("research", "R20261128-0042-02", "accept")]
    assert len({d["uid"] for d in dec}) == 3  # all in the same second, still unique
    # a decision from an earlier session can't be undone here (it's already been sent)
    wow.execute("WowGoldDB.decisions[1].uid = 'addon:Ada:1:99'")
    g.SlashCmdList["GOBLINLEDGER"]("wagers")
    assert not wow.eval('CLICK("undo", "swing:2447:2026-11-28")')
    assert any("Peacebloom" in t and "(sent)" in t for t in _to_py(wow.eval("ROWTEXTS()")))
    # once the toolkit lists a decision as processed and it's a day old, the client forgets it
    wow.execute("WowGoldDB.decisions[1].at = T - 2 * 86400")
    assert wow.eval("WowGold:PruneDecisions({ ['addon:Ada:1:99'] = true })") == 1
    # the SavedVariables round trip keeps them
    text = "WowGoldDB = " + to_lua(_to_py(g.WowGoldDB))
    parsed = parse_savedvariables(text)["WowGoldDB"]
    assert [d["target"] for d in parsed["decisions"]] == ["R20261128-0042-01", "R20261128-0042-02"]


def test_quest_log_searches_and_slash_commands(wow):
    g = wow.globals()
    wow.execute(QUEST_DATA + """
      WowGoldData.plan.sell = { { i = 4375, n = "Small Flame Sac", q = 30, p = 900, w = "target hit" } }
      SEARCHED = {}
      Auctionator = { API = { v1 = { MultiSearchExact = function(c, terms) table.insert(SEARCHED, terms[1]) end } } }
    """)
    g.FIRE("ADDON_LOADED", "WowGold")
    g.FIRE("PLAYER_LOGIN")
    g.SlashCmdList["GOBLINLEDGER"]("")
    assert wow.eval("GoblinLedgerQuestLog.shown")
    texts = list(_to_py(wow.eval("ROWTEXTS()")))
    assert any("Small Flame Sac x30" in t for t in texts)
    wow.execute("""
      for _, f in ipairs(FRAMES) do
        if rawget(f, "searchName") == "Small Flame Sac" and f.shown then f.scripts.OnClick(f) end
      end
    """)
    assert list(_to_py(wow.eval("SEARCHED"))) == ["Small Flame Sac"]
    g.SlashCmdList["GOBLINLEDGER"]("")  # toggles closed
    assert not wow.eval("GoblinLedgerQuestLog.shown")
    g.SlashCmdList["GOBLINLEDGER"]("flips")
    assert any("Merchant floor" in t or "merchant floor" in t for t in _to_py(wow.eval("ROWTEXTS()")))
    g.SlashCmdList["GOBLINLEDGER"]("help")
    assert "/gl wagers" in (g.PRINTED or "")


def test_data_file_round_trip_for_the_quest_log(wow, tmp_path):
    """Python writes the Quest Log pages into WowGold_Data.lua; the addon reads them back."""
    import pandas as pd

    from wowgold import site

    plan = {"headline": "1 to buy", "minutes": 3,
            "capital": {"play_money": {"budget": 50000, "exposure": 12000, "available": 38000},
                        "reserve_goal": {"name": "Riding at 40", "gold": 1200000, "progress": 0.25}}}
    wagers = {"generated": "2026-11-28T11:00:00+00:00", "wagers": [
        {"id": "swing:2447:2026-11-28", "kind": "swing", "item": 2447, "name": "Peacebloom", "qty": 20, "entry": 1200,
         "cost": 24000, "target": 1500, "by": "2026-12-04", "floor": 10, "stop": None, "p_hit": 0.6234, "upside": 4500,
         "downside": 3500, "ev": 1200, "risk": "low", "why": "Bottom of its range", "source": "forecast",
         "trust": 47, "p_profit": 0.71, "p_double": 0.08, "p_half": 0.02}]}
    scout = {"findings": [{"id": "R1-01", "title": "Flasks", "summary": "Run-up  before\nraids", "status": "pending"},
                          {"id": "R1-02", "title": "Old", "summary": "", "status": "accepted"}]}
    lab = {"generation": 3, "luck": {"p95": 1.66}, "leaders": [
        {"name": "Bargain Hunter #12", "describe": "Buys herbs on dips", "fitness": 2.41, "ret": 0.12}],
        "promotable": [{"name": "Bargain Hunter #12", "describe": "Buys herbs on dips", "finding": "R1-03"}]}
    flips = {"flips": [{"item": 2589, "name": "Linen Cloth", "buy_under": 11, "vendor": 13, "units": 40, "profit": 200},
                       {"item": 4306, "name": "Silk Cloth", "buy_under": 30, "vendor": 37, "units": 10, "profit": 900}]}
    decided = [{"uid": "discord:1:2:3", "target": "R0-01", "action": "accept"}, {"target": "swing:1:2026-11-20", "action": "skip"}]
    lua_text = site.addon_data(datetime_now(), None, pd.DataFrame(), pd.DataFrame(), plan, [], [], pd.DataFrame(), {},
                               "api", wagers=wagers, scout=scout, lab=lab, flips=flips, decided=decided)
    compile_chunk(wow, lua_text, "WowGold_Data.lua")()
    d = _to_py(wow.eval("WowGoldData"))
    w = d["wagers"][0]
    assert w["ph"] == 0.623 and w["dn"] == -3500 and w["f"] == 10 and "st" not in w and w["by"] == 1796342400  # 2026-12-04 00:00 UTC
    assert [s["id"] for s in d["scout"]] == ["R1-01"] and d["scout"][0]["s"] == "Run-up before raids"
    assert d["arena"] == {"top": [{"n": "Bargain Hunter #12", "d": "Buys herbs on dips", "f": 2.41, "r": 0.12}],
                          "glad": [{"n": "Bargain Hunter #12", "d": "Buys herbs on dips", "id": "R1-03"}],
                          "murloc": 1.66, "season": 3}
    assert [f["i"] for f in d["flips"]] == [4306, 2589]
    assert d["done"] == {"R0-01": "accept", "swing:1:2026-11-20": "skip"} and d["doneUids"] == {"discord:1:2:3": True}
    assert d["plan"]["wc"] == {"b": 50000, "x": 12000, "a": 38000} and d["plan"]["goal"]["pr"] == 0.25
    g = wow.globals()
    g.FIRE("ADDON_LOADED", "WowGold")
    g.FIRE("PLAYER_LOGIN")
    texts = [l["text"] for l in _to_py(wow.eval('WowGold.QuestLog:Lines("wagers")'))]
    assert any("62% chance" in t and "low risk" in t and "trust 47/100" in t for t in texts), texts
    assert any("71% any profit" in t and "8% doubles" in t and "2% halves" in t for t in texts), texts
    # the old pipeline call (no Quest Log arguments) still works and gives empty pages
    plain = site.addon_data(datetime_now(), None, pd.DataFrame(), pd.DataFrame(), {}, [], [], pd.DataFrame(), {})
    assert "wagers = {}" in plain and "done = {}" in plain


def datetime_now():
    from datetime import datetime, timezone

    return datetime(2026, 11, 28, 12, 0, tzinfo=timezone.utc)


def test_decisions_and_vendor_prices_reach_the_data_branch(wow, tmp_path):
    """Click in the Quest Log + hover items -> SavedVariables -> Mac sync upload -> ingest_sync -> inbox + vendor file."""
    import json

    from wowgold import ledger
    from wowgold.store import Store

    g = wow.globals()
    wow.execute(CLIENT_PRICES + QUEST_DATA + """
      WowGoldData.flips = { { i = 2589, n = "Linen Cloth", v = 99, b = 90, u = 40, p = 3000 },
                            { i = 17202, n = "Snowball", v = 50, b = 40, u = 5, p = 100 } }
    """)
    g.FIRE("ADDON_LOADED", "WowGold")
    g.FIRE("PLAYER_LOGIN")  # bags (4375, 6359) and the data file's items (2589, 17202) get their merchant prices
    g.SlashCmdList["GOBLINLEDGER"]("wagers")
    assert wow.eval('CLICK("place", "swing:2447:2026-11-28")')
    g.SlashCmdList["GOBLINLEDGER"]("scout")
    assert wow.eval('CLICK("ignore", "R20261128-0042-01")')
    g.FIRE("PLAYER_LOGOUT")
    store = Store(tmp_path / "data", tmp_path / "cache")
    sv = store.root / "sync" / "acct-test" / "WowGold.lua"
    sv.parent.mkdir(parents=True)
    sv.write_text("WowGoldDB = " + to_lua(_to_py(g.WowGoldDB)) + "\n", encoding="utf-8")
    rep = ledger.ingest_sync(store)
    assert rep["decisions"] == 2 and rep["vendor_new"] == 4
    inbox = store.read_jsonl("inbox/decisions.jsonl")
    assert [(r["kind"], r["target"], r["action"], r["source"], r["by"]) for r in inbox] == [
        ("wager", "swing:2447:2026-11-28", "place", "addon", "Ada"),
        ("research", "R20261128-0042-01", "ignore", "addon", "Ada")]
    assert inbox[0]["uid"] == "addon:Ada:1764300000:1" and inbox[0]["at"] == "2025-11-28T03:20:00+00:00"
    vend = json.loads((store.root / "static" / "vendor_sell_client.json").read_text())
    assert vend["2589"] == {"sell": 13, "seen": "2025-11-28T03:20:00+00:00", "by": "Ada"} and vend["17202"]["sell"] == 0
    # a later sync: the same decisions again (deduped), one new one, a vendor price Forever changed
    wow.execute("T = T + 3600; SELL[2589] = 20")
    g.FIRE("BAG_UPDATE_DELAYED")
    wow.execute('WowGold.RecordVendor(2589)')
    g.SlashCmdList["GOBLINLEDGER"]("arena")
    assert wow.eval('CLICK("ignore", "R20261128-0042-02")')
    sv.write_text("WowGoldDB = " + to_lua(_to_py(g.WowGoldDB)) + "\n", encoding="utf-8")
    rep = ledger.ingest_sync(store)
    assert rep["decisions"] == 1 and rep["vendor_changed"] == 1
    assert len(store.read_jsonl("inbox/decisions.jsonl")) == 3
    vend = json.loads((store.root / "static" / "vendor_sell_client.json").read_text())
    assert vend["2589"]["sell"] == 20 and vend["2589"]["was"] == 13
    # unchanged file: nothing re-ingested
    assert ledger.ingest_sync(store).get("decisions", 0) == 0
