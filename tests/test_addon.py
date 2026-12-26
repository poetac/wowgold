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
NOOP = function() end
function PLAIN(s)
  if type(s) ~= "string" then return "" end
  s = s:gsub("|T[^|]*GoldIcon[^|]*|t", "g"):gsub("|T[^|]*SilverIcon[^|]*|t", "s"):gsub("|T[^|]*CopperIcon[^|]*|t", "c")
  s = s:gsub("|T.-|t", ""):gsub("|c%x%x%x%x%x%x%x%x", ""):gsub("|r", "")
  return s
end
-- widgets: every object records what the addon did to it (size, points, text, values, scripts, visibility)
local M = {}
-- any other widget method is a no-op; child keys (CloseButton, Inset, Tabs...) and template mixin methods are nil unless
-- a template adds them, as in the game
local VERBS = { "Set", "Get", "Is", "Enable", "Disable", "Register", "Unregister", "Create", "Start", "Stop", "Clear",
  "Lock", "Unlock", "Raise", "Lower", "Adjust", "Add", "Can", "Has" }
local MIXIN = { SetTitle = true, SetPortraitToAsset = true, SetBackdrop = true, SetBackdropColor = true,
  SetBackdropBorderColor = true, SetTitleOffsets = true, GetTextWidth = true }
local meta = { __index = function(t, k)
  local m = M[k]
  if m ~= nil then return m end
  if type(k) == "string" and not MIXIN[k] then
    for _, v in ipairs(VERBS) do if k:sub(1, #v) == v and k:sub(#v + 1, #v + 1):match("%u") then return NOOP end end
  end
  return nil
end }
FRAMES = {}
local function new(kind, name, parent)
  local f = setmetatable({ kind = kind, name = name, parent = parent, scripts = {}, events = {}, shown = true,
    points = {}, scale = 1, alpha = 1 }, meta)
  table.insert(FRAMES, f)
  if name then _G[name] = f end
  return f
end
function M:GetName() return self.name end
function M:GetParent() return self.parent end
function M:SetParent(p) self.parent = p end
function M:GetObjectType() return self.kind end
function M:SetScript(n, fn) self.scripts[n] = fn end
function M:GetScript(n) return self.scripts[n] end
function M:HookScript(n, fn)
  local old = self.scripts[n]
  if old then self.scripts[n] = function(...) old(...); fn(...) end else self.scripts[n] = fn end
end
function M:RegisterEvent(e) self.events[e] = true end
function M:UnregisterEvent(e) self.events[e] = nil end
function M:Show() if not self.shown then self.shown = true; if self.scripts.OnShow then self.scripts.OnShow(self) end end end
function M:Hide() if self.shown then self.shown = false; if self.scripts.OnHide then self.scripts.OnHide(self) end end end
function M:SetShown(v) if v then self:Show() else self:Hide() end end
function M:IsShown() return self.shown end
function M:IsVisible() local f = self; while f do if not f.shown then return false end; f = f.parent end; return true end
function M:SetSize(w, h) self.w, self.h = w, h end
function M:SetWidth(w) self.w = w end
function M:SetHeight(h) self.h = h end
function M:GetWidth() return self.w or 0 end
function M:GetHeight() return self.h or 0 end
function M:GetSize() return self.w or 0, self.h or 0 end
function M:SetPoint(point, a, b, c, d)
  local rel, relPoint, x, y
  if type(a) == "number" then x, y = a, b
  elseif a ~= nil then
    rel = a
    if type(b) == "string" then relPoint, x, y = b, c, d elseif type(b) == "number" then x, y = b, c end
  end
  if type(rel) == "string" then rel = _G[rel] end
  table.insert(self.points, { point, rel or self.parent, relPoint or point, x or 0, y or 0 })
end
function M:ClearAllPoints() self.points = {} end
function M:SetAllPoints(rel)
  self.points = { { "TOPLEFT", rel or self.parent, "TOPLEFT", 0, 0 }, { "BOTTOMRIGHT", rel or self.parent, "BOTTOMRIGHT", 0, 0 } }
end
function M:GetPoint(i) local p = self.points[i or 1]; if p then return p[1], p[2], p[3], p[4], p[5] end end
function M:GetNumPoints() return #self.points end
function M:GetLeft() return self.rect and self.rect[1] end
function M:GetBottom() return self.rect and self.rect[2] end
function M:GetRight() return self.rect and (self.rect[1] + self.rect[3]) end
function M:GetTop() return self.rect and (self.rect[2] + self.rect[4]) end
function M:GetCenter() if self.rect then return self.rect[1] + self.rect[3] / 2, self.rect[2] + self.rect[4] / 2 end end
function M:SetScale(s) self.scale = s end
function M:GetScale() return self.scale end
function M:GetEffectiveScale() local s, f = 1, self; while f do s = s * (f.scale or 1); f = f.parent end; return s end
function M:SetAlpha(a) self.alpha = a end
function M:GetAlpha() return self.alpha end
function M:SetFrameStrata(s) self.strata = s end
function M:GetFrameStrata() return self.strata or "MEDIUM" end
function M:SetFrameLevel(l) self.level = l end
function M:GetFrameLevel() return self.level or 1 end
function M:SetID(i) self.id = i end
function M:GetID() return self.id or 0 end
function M:SetText(s) self.text_value = s; local t = rawget(self, "Text"); if t then t.text_value = s end end
function M:GetText() return self.text_value end
function M:SetFormattedText(fmt, ...) self:SetText(string.format(fmt, ...)) end
function M:GetStringWidth()
  local per = (type(self.font) == "string" and self.font:find("Small")) and 5 or 6
  return #PLAIN(self.text_value or "") * per
end
function M:IsTruncated() return (self.w or 0) > 0 and self:GetStringWidth() > self.w end
function M:SetFontObject(f) self.font = f end
function M:SetTextColor(r, g, b) self.rgb = { r, g, b } end
function M:SetTexture(t) self.texture = t end
function M:GetTexture() return self.texture end
function M:SetColorTexture(r, g, b, a) self.color = { r, g, b, a } end
function M:SetStatusBarColor(r, g, b) self.barColor = { r, g, b } end
function M:CreateTexture(name) return new("Texture", name, self) end
function M:CreateFontString(name, layer, inherits) local fs = new("FontString", name, self); fs.font = inherits; return fs end
function M:SetMinMaxValues(a, b)
  self.minv, self.maxv = a, b
  if self.value then self.value = math.max(a, math.min(b, self.value)) end
end
function M:GetMinMaxValues() return self.minv or 0, self.maxv or 1 end
function M:SetValue(v)
  local lo, hi = self:GetMinMaxValues()
  v = math.max(lo, math.min(hi, v))
  local old = self.value
  self.value = v
  if old ~= v and self.scripts.OnValueChanged then self.scripts.OnValueChanged(self, v, true) end
end
function M:GetValue() return self.value or 0 end
function M:GetThumbTexture() local t = rawget(self, "thumb") or new("Texture", nil, self); self.thumb = t; return t end
function M:Enable() self.disabled = false end
function M:Disable() self.disabled = true end
function M:IsEnabled() return not self.disabled end
function M:SetEnabled(v) self.disabled = not v end
function M:Click(button) if self.scripts.OnClick and not self.disabled then self.scripts.OnClick(self, button or "LeftButton") end end
function M:LockHighlight() self.locked = true end
function M:UnlockHighlight() self.locked = false end
function M:SetChecked(v) self.checked = v and true or false end
function M:GetChecked() return self.checked end
function M:AddLine(s) self.lines = self.lines or {}; table.insert(self.lines, s) end
function M:AddDoubleLine(a, b) self.lines = self.lines or {}; table.insert(self.lines, a .. "=" .. b) end
function M:SetOwner(o) self.owner = o; self.lines = {} end
function M:IsOwned(o) return self.owner == o end
-- templates the Mainline FrameXML has (the client checks them with C_XMLUtil.GetTemplateInfo)
TEMPLATES = {}
local function titled(f)
  f.TitleContainer = new("Frame", nil, f)
  f.TitleContainer.TitleText = f.TitleContainer:CreateFontString()
  f.SetTitle = function(self, t) self.TitleContainer.TitleText:SetText(t) end
  f.NineSlice = new("Frame", nil, f)
end
TEMPLATES.BackdropTemplate = function(f)
  f.SetBackdrop = function(self, b) self.backdrop = b end
  f.SetBackdropColor = NOOP
  f.SetBackdropBorderColor = NOOP
end
TEMPLATES.UIPanelButtonTemplate = function(f) f.Text = f:CreateFontString() end
TEMPLATES.UIPanelCloseButton = function(f) f.scripts.OnClick = function(self) self:GetParent():Hide() end end
TEMPLATES.UIPanelCloseButtonDefaultAnchors = TEMPLATES.UIPanelCloseButton
TEMPLATES.InsetFrameTemplate = function(f) f.Bg = f:CreateTexture() end
TEMPLATES.DefaultPanelTemplate = function(f) titled(f); f.Bg = f:CreateTexture() end
TEMPLATES.ButtonFrameTemplate = function(f)
  titled(f)
  f.PortraitContainer = new("Frame", nil, f)
  f.PortraitContainer.portrait = f.PortraitContainer:CreateTexture()
  f.SetPortraitToAsset = function(self, t) self.PortraitContainer.portrait:SetTexture(t) end
  f.CloseButton = CreateFrame("Button", f.name and (f.name .. "CloseButton") or nil, f, "UIPanelCloseButton")
  f.Inset = CreateFrame("Frame", nil, f, "InsetFrameTemplate")
end
TEMPLATES.PanelTabButtonTemplate = function(f)
  f.Text = f:CreateFontString()
  f.GetTextWidth = function(self) return self.Text:GetStringWidth() end
  f.Left, f.Right, f.Middle = f:CreateTexture(), f:CreateTexture(), f:CreateTexture()
  local p = f.parent
  if p then p.Tabs = rawget(p, "Tabs") or {}; table.insert(p.Tabs, f) end
end
TEMPLATES.UICheckButtonTemplate = function(f) f.Text = f:CreateFontString() end
function CreateFrame(kind, name, parent, template)
  local f = new(kind, name, parent)
  for t in tostring(template or ""):gmatch("[^,%s]+") do
    local fn = TEMPLATES[t]
    if not fn then error('Couldn\'t find inherited node "' .. t .. '"') end
    fn(f)
  end
  return f
end
C_XMLUtil = { GetTemplateInfo = function(name)
  if NO_TEMPLATES and name ~= "BackdropTemplate" then return nil end
  if TEMPLATES[name] then return { type = "Frame", width = 0, height = 0 } end
  return nil
end }
function PanelTemplates_SetNumTabs(frame, n) frame.numTabs = n end
function PanelTemplates_SetTab(frame, id)
  frame.selectedTab = id
  for i, t in ipairs(frame.Tabs or {}) do t.selected = (i == id); if i == id then t:Disable() else t:Enable() end end
end
function PanelTemplates_TabResize(tab, padding, absolute, minW, maxW)
  local w = tab.Text:GetStringWidth() + 20 + (padding or 0)
  if minW and w < minW then w = minW end
  if maxW and w > maxW then w = maxW end
  tab:SetWidth(w)
end
UISpecialFrames = {}
UIParent = new("Frame", "UIParent", nil)
UIParent.rect = { 0, 0, 1600, 900 }
UIParent.w, UIParent.h = 1600, 900
GameTooltip = new("GameTooltip", "GameTooltip", UIParent)
GameTooltip.shown = false
GameTooltip.SetText = function(self, s) self.lines = { s } end
GameTooltip.SetItemByID = function(self, id)
  self.item = id
  self.lines = { "item:" .. id }
  if TOOLTIP_CB then TOOLTIP_CB(self, { id = id }) end
end
Minimap = new("Frame", "Minimap", UIParent)
Minimap.w, Minimap.h = 140, 140
Minimap.rect = { 1440, 740, 140, 140 }
CURSOR = { 1510, 880 }
function GetCursorPosition() return CURSOR[1], CURSOR[2] end
SHIFT = false
function IsShiftKeyDown() return SHIFT end
LINKED = nil
function HandleModifiedItemClick(link) if SHIFT then LINKED = link; return true end return false end
SOUNDS = {}
SOUNDKIT = { IG_SPELLBOOK_OPEN = 829, IG_SPELLBOOK_CLOSE = 830, IG_CHARACTER_INFO_TAB = 841, LOOT_WINDOW_COIN_SOUND = 120,
  U_CHAT_SCROLL_BUTTON = 1115, IG_MAINMENU_OPTION_CHECKBOX_ON = 856, IG_MAINMENU_OPTION_CHECKBOX_OFF = 857 }
function PlaySound(id) table.insert(SOUNDS, id) end
RELOADS = 0
C_UI = { Reload = function() RELOADS = RELOADS + 1 end }
function GetBuildInfo() return "1.60.1", "70399", "Nov 3 2026", 16001 end
function GetItemIcon(id) return "icon:" .. id end
Settings = {
  RegisterCanvasLayoutCategory = function(frame, name) local c = { frame = frame, name = name, ID = 77 }; c.GetID = function(self) return self.ID end; SETTINGS_CAT = c; return c end,
  RegisterAddOnCategory = function(c) SETTINGS_ADDON = c end,
  OpenToCategory = function(id) SETTINGS_OPENED = id end,
}
DEFAULT_CHAT_FRAME = { AddMessage = function(self, m) PRINTED = (PRINTED or "") .. m .. "\n" end }
SlashCmdList = {}
TIMERS = {}
C_Timer = { After = function(d, fn) fn() end,
  NewTimer = function(d, fn) local t = { d = d, fn = fn, Cancel = function(self) self.cancelled = true end }; table.insert(TIMERS, t); return t end }
function RUN_TIMERS() local list = TIMERS; TIMERS = {}; for _, t in ipairs(list) do if not t.cancelled then t.fn() end end end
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
-- GetInboxInvoiceInfo: invoiceType, itemName, playerName, bid, buyout, deposit, consignment, moneyDelay, etaHour, etaMin,
-- count, commerceAuction. The mail's money is the sale + the deposit back - the cut.
MAIL = { { sender = "Orgrimmar Auction House", subject = "Auction successful: Small Flame Sac", money = 8650, daysLeft = 29.9, hasItem = false,
           invoice = { "seller", "Small Flame Sac", nil, 0, 9000, 100, 450, 0, 0, 0, 10, true } } }
function GetInboxNumItems() return #MAIL end
function GetInboxHeaderInfo(i) local m = MAIL[i]; return nil, nil, m.sender, m.subject, m.money, 0, m.daysLeft, m.hasItem end
-- attachments: MAIL[i].items = { { id = 6889, count = 80, name = "Small Egg" } } (GetInboxItem: name, itemID, texture, count)
function GetInboxItemLink(i, a)
  local it = MAIL[i] and MAIL[i].items and MAIL[i].items[a]
  return it and ("|cffffffff|Hitem:" .. it.id .. "::::::::|h[" .. (it.name or "x") .. "]|h|r") or nil
end
function GetInboxItem(i, a)
  local it = MAIL[i] and MAIL[i].items and MAIL[i].items[a]
  if it then return it.name, it.id, nil, it.count end
  return nil
end
function GetInboxInvoiceInfo(i) return (unpack or table.unpack)(MAIL[i].invoice) end
-- fishing: the loot window of a catch (LOOT = { { id = 6522, name = "Deviate Fish", qty = 1 } }) and where you stand
LOOT, FISHING_LOOT, ZONE, SUBZONE = {}, false, "The Barrens", "Lushwater Oasis"
ERR_FISH_ESCAPED = "Your fish got away!"
function IsFishingLoot() return FISHING_LOOT end
function GetNumLootItems() return #LOOT end
function GetLootSlotLink(i) local l = LOOT[i]; return l and l.id and ("|cffffffff|Hitem:" .. l.id .. "::::::::|h[" .. l.name .. "]|h|r") or nil end
function GetLootSlotInfo(i) local l = LOOT[i]; return nil, l.name, l.qty, nil, 1, false end
-- where loot comes from (GetLootSourceInfo: guid, quantity per source) and the spells you finish
LOOT_SOURCE = nil
function GetLootSourceInfo(i) if LOOT_SOURCE then return LOOT_SOURCE, 1 end end
SPELLS = { [2366] = "Herb Gathering", [8613] = "Skinning", [2575] = "Mining", [3365] = "Opening", [9999] = "Herb Gathering",
  [585] = "Smite" }
function GetSpellInfo(id) return SPELLS[id] end
-- level, XP and reputations (GetFactionInfo's Classic return order; the folded city is only known by id)
XP, XPMAX, RESTED = 41000, 61000, 3000
function UnitXP() return XP end
function UnitXPMax() return XPMAX end
function GetXPExhaustion() return RESTED end
FACTIONS = { { name = "Horde", header = true }, { name = "Undercity", id = 68, s = 6, lo = 9000, hi = 21000, v = 12500 },
             { name = "Orgrimmar", id = 76, s = 5, lo = 3000, hi = 9000, v = 4100 } }
FOLDED = { [530] = { name = "Darkspear Trolls", s = 4, lo = 0, hi = 3000, v = 900 } }
function GetNumFactions() return #FACTIONS end
function GetFactionInfo(i) local f = FACTIONS[i]
  return f.name, "", f.s, f.lo, f.hi, f.v, false, false, f.header or false, false, not f.header, false, false, f.id end
function GetFactionInfoByID(id)
  for _, f in ipairs(FACTIONS) do if f.id == id then return f.name, "", f.s, f.lo, f.hi, f.v end end
  local f = FOLDED[id]; if f then return f.name, "", f.s, f.lo, f.hi, f.v end
end
C_QuestLog = { GetTitleForQuestID = function(id) return id == 1 and "Lost in Battle" or nil end }
function GetRealZoneText() return ZONE end
function GetSubZoneText() return SUBZONE end
function GetProfessions() return 1, 2, nil, 3, 4 end
PROFS = { {"Herbalism", nil, 150, 225}, {"Skinning", nil, 228, 300}, {"Fishing", nil, 226, 300}, {"Cooking", nil, 228, 300} }
function GetProfessionInfo(i) local p = PROFS[i]; return p[1], p[2], p[3], p[4] end
function FIRE(event, ...) for _, f in ipairs(FRAMES) do if f.events[event] and f.scripts.OnEvent then f.scripts.OnEvent(f, event, ...) end end end
-- test helpers: what a list shows (plain text), and clicking a shown button
function ROWS(list) local out = {}; for _, r in ipairs(list:Visible()) do table.insert(out, WowGold.W.RowPlain(r.data)) end; return out end
function LEDGER() return ROWS(WowGold.QuestLog.list) end
function PANEL() return ROWS(WowGold.AHPanel.list) end
function CLICK(action, target)
  for _, f in ipairs(FRAMES) do
    local a = rawget(f, "act")
    if a and f:IsVisible() and f.scripts.OnClick and not f.disabled then
      local hit = (action == "undo" and a.undo and a.target == target) or (action == "search" and a.search == target)
        or (a.action == action and a.target == target)
      if hit then f.scripts.OnClick(f); return true end
    end
  end
  return false
end
function ROW(list, needle)
  for _, r in ipairs(list:Visible()) do
    if WowGold.W.RowPlain(r.data):find(needle, 1, true) then return r end
  end
end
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


def _arr(obj):
    """A Lua array as a Python list, shallow (for lists of frames, which point back at their parents)."""
    out, i = [], 1
    while obj is not None and obj[i] is not None:
        out.append(obj[i])
        i += 1
    return out


def _list(obj):
    v = _to_py(obj)
    if v is None or v == {}:
        return []
    return list(v.values()) if isinstance(v, dict) else list(v)


@pytest.fixture()
def wow():
    lua = LuaRuntime(unpack_returned_tuples=True)
    lua.execute(MOCK)
    ns = lua.table()
    for f in addon_files():
        _load(lua, ADDON / f, ns)
    return lua


def login(wow, initial=True):
    g = wow.globals()
    g.FIRE("ADDON_LOADED", "WowGold")
    g.FIRE("PLAYER_LOGIN")
    g.FIRE("PLAYER_ENTERING_WORLD", initial, not initial)
    return g


def test_toc_lists_every_lua_file_and_both_tocs_agree():
    files = addon_files()
    assert files == addon_files("WowGold_Forever.toc")
    on_disk = sorted(p.name for p in ADDON.glob("*.lua"))
    assert sorted(files) == on_disk
    assert files[:3] == ["WowGold_Data.lua", "WowGold.lua", "Widgets.lua"]
    toc = (ADDON / "WowGold.toc").read_text(encoding="utf-8")
    for field in ("AddonCompartmentFunc: GoblinLedger_OnAddonCompartmentClick", "SavedVariables: WowGoldDB", "Interface: 16001"):
        assert field in toc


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
    g.FIRE("AUCTION_CANCELED", 991)   # the client fires this for an auction you bought out: not a cancel
    g.FIRE("AUCTION_CANCELED", 77)    # one of yours: a cancel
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
    assert ch["bags"]["slots"] == 3 and ch["bags"]["free"] == 0          # the plan warns when bags are nearly full
    assert ch["bank"]["items"][13468] == 2
    assert ch["auctions"]["list"][0]["unit"] == 900
    assert [p["name"] for p in ch["professions"]][:2] == ["Herbalism", "Skinning"]
    kinds = [e["e"] for e in db["log"]]
    assert kinds.count("sold") == 1, kinds
    assert "post" in kinds and kinds.count("buy") == 2 and "sold_notice" in kinds
    # six gear purchases on Nov 28 each logged a "cancelled" row a second later: only auction 77 was a cancel
    assert [e["id"] for e in db["log"] if e["e"] == "cancelled_now"] == [77]
    buy = next(e for e in db["log"] if e["e"] == "buy" and e.get("commodity"))
    assert buy["item"] == 6359 and buy["qty"] == 5 and buy["total"] == 1500
    sold = next(e for e in db["log"] if e["e"] == "sold")
    assert sold["item"] == 4375 and sold["net"] == 8650 and sold["qty"] == 10 and sold["gross"] == 9000
    assert sold["count"] == 10 and sold["commodity"] is True

    # what the client would write -> what the server parses
    text = "WowGoldDB = " + to_lua(db)
    parsed = parse_savedvariables(text)["WowGoldDB"]
    assert parsed["chars"]["Ada-Normal"]["bank"]["items"][13468] == 2


def test_the_cancel_event_says_whether_you_clicked_cancel(wow):
    """Nov 30: AUCTION_CANCELED came for the alt's posts a minute after posting, and their sale mails followed: the
    game fires it when an auction leaves your list for any reason. The addon marks the ones you clicked cancel on."""
    g = login(wow)
    g.FIRE("AUCTION_HOUSE_SHOW")
    g.FIRE("AUCTION_CANCELED", 501)                         # a buyer took it
    wow.execute("C_AuctionHouse.CancelAuction(502)")
    g.FIRE("AUCTION_CANCELED", 502)                         # you cancelled it
    g.FIRE("AUCTION_CANCELED", 502)                         # the same id again later: not your click any more
    wow.execute("C_AuctionHouse.CancelAuction(503)")
    g.T = g.T + 3600
    g.FIRE("AUCTION_CANCELED", 503)                         # an hour after a click that did nothing: not a cancel
    db = _to_py(g.WowGoldDB)
    rows = [(e["id"], e["asked"]) for e in db["log"] if e["e"] == "cancelled_now"]
    assert rows == [(501, False), (502, True), (502, False), (503, False)]
    assert [e["id"] for e in db["log"] if e["e"] == "cancel"] == [502, 503]


def test_the_auction_house_s_notice_of_a_sale_is_logged(wow):
    g = login(wow)
    wow.execute("Enum.AuctionHouseNotification = { BidPlaced = 0, AuctionRemoved = 1, AuctionWon = 2, AuctionOutbid = 3, "
                "AuctionSold = 4, AuctionExpired = 5 }")
    g.FIRE("AUCTION_HOUSE_SHOW_FORMATTED_NOTIFICATION", 4, "A buyer has been found for your auction of Writ.", 77)
    g.FIRE("AUCTION_HOUSE_SHOW_FORMATTED_NOTIFICATION", 3, "You have been outbid on Writ.")
    db = _to_py(g.WowGoldDB)
    notes = [e for e in db["log"] if e["e"] == "ah_notice"]
    assert [(e["kind"], e.get("id")) for e in notes] == [("sold", 77)]


def test_a_post_of_gear_logs_one_auction_a_piece_at_the_buyout(wow):
    """Dec 1: 31 writs listed at 31s each were logged "unit 100, buyout 3100". Each auction is one piece at the
    buyout; only an item that stacks makes one auction of the stack."""
    g = login(wow)
    wow.execute("C_Item.GetItemMaxStackSizeByID = function(id) if id == 264121 then return 1 elseif id == 555 then return 20 end end")
    wow.execute("C_AuctionHouse.PostItem({id = 264121}, 2, 31, 3000, 3100)")
    wow.execute("C_AuctionHouse.PostItem({id = 555}, 2, 5, 400, 500)")
    wow.execute("C_AuctionHouse.PostItem({id = 777}, 2, 2, 400, 900)")   # the client doesn't know it yet: gear
    wow.execute("C_AuctionHouse.PostItem({id = 888}, 2, 1, 400, 900)")
    db = _to_py(g.WowGoldDB)
    posts = {e["item"]: e for e in db["log"] if e["e"] == "post"}
    assert (posts[264121]["qty"], posts[264121]["auctions"], posts[264121]["unit"], posts[264121]["buyout"]) == (31, 31, 3100, 3100)
    assert (posts[555]["auctions"], posts[555]["unit"]) == (1, 100)
    assert (posts[777]["auctions"], posts[777]["unit"]) == (2, 900)
    assert (posts[888]["auctions"], posts[888]["unit"]) == (1, 900)


def test_a_sale_is_logged_once_when_you_take_the_money(wow):
    """F11: the key used to include the mail's money, which drops to 0 once taken, so every sale logged twice. And
    Forever puts the stack size in a price field: the sale comes from money + cut - deposit, the quantity from the
    subject's "(N)" when the invoice count is empty."""
    g = wow.globals()
    wow.execute("""
      MAIL = { { sender = "Orgrimmar Auction House", subject = "Auction successful: Swiftness Potion (10)", money = 4544,
                 daysLeft = 29.97, hasItem = false, invoice = { "seller", "Swiftness Potion", nil, 4730, 10, 50, 236, 0, 0, 0, 0 } } }
    """)
    g.FIRE("ADDON_LOADED", "WowGold")
    g.FIRE("PLAYER_LOGIN")
    g.FIRE("MAIL_SHOW")
    wow.execute("MAIL[1].money = 0; T = T + 2")           # you took the gold; the mail stays (its invoice too)
    g.FIRE("MAIL_INBOX_UPDATE")
    wow.execute("T = T + 1790; MAIL[1].daysLeft = 29.97 - 1790 / 86400")  # later: the arrival works out the same
    g.FIRE("MAIL_SHOW")
    sold = [e for e in _to_py(g.WowGoldDB)["log"] if e["e"] == "sold"]
    assert len(sold) == 1, sold
    assert sold[0]["qty"] == 10 and sold[0]["gross"] == 4730 and sold[0]["net"] == 4544 and sold[0]["name"] == "Swiftness Potion"
    # a mail an older version logged (its key had the money in it) isn't logged again after the update
    wow.execute("""
      WowGoldDB.log = {}
      MAIL = { { sender = "x", subject = "Auction successful: Kingsblood (2)", money = 0, daysLeft = 29.5, hasItem = false,
                 invoice = { "seller", "Kingsblood", nil, 0, 0, 12, 13, 0, 0, 0, 2 } } }
      local arrived = math.floor((time() - math.floor((30 - 29.5) * 86400)) / 1800)
      WowGoldDB.mailSeen[string.format("%s|%d|%d", MAIL[1].subject, 0, arrived)] = time()
    """)
    g.FIRE("MAIL_SHOW")
    assert not [e for e in _list(wow.eval("WowGoldDB.log")) if e["e"] == "sold"]


def test_fishing_catches_are_logged_with_where_you_stood(wow):
    """The fishing advice came from a guide's table. The addon now notes each catch and each fish that got away, with
    the zone and subzone, so the toolkit can measure his own waters and his own pace. It only reads the loot window."""
    g = wow.globals()
    g.FIRE("ADDON_LOADED", "WowGold")
    g.FIRE("PLAYER_LOGIN")
    wow.execute('FISHING_LOOT = true; LOOT = { { id = 6522, name = "Deviate Fish", qty = 1 } }')
    g.FIRE("LOOT_OPENED", True)
    wow.execute('T = T + 21; LOOT = { { id = 6358, name = "Oily Blackmouth", qty = 2 }, { name = "8 Copper" } }')
    g.FIRE("LOOT_OPENED", True)
    wow.execute("T = T + 19")
    g.FIRE("UI_ERROR_MESSAGE", 50, "Your fish got away!")
    g.FIRE("UI_ERROR_MESSAGE", 51, "You are too far away.")
    # a mob's loot is not a catch
    wow.execute('T = T + 30; FISHING_LOOT = false; LOOT = { { id = 2589, name = "Linen Cloth", qty = 3 } }')
    g.FIRE("LOOT_OPENED", True)
    log = [e for e in _list(wow.eval("WowGoldDB.log")) if e["e"] in ("catch", "fish_away")]
    assert [(e["e"], e.get("item"), e.get("qty"), e["zone"], e["sub"]) for e in log] == [
        ("catch", 6522, 1, "The Barrens", "Lushwater Oasis"), ("catch", 6358, 2, "The Barrens", "Lushwater Oasis"),
        ("fish_away", None, None, "The Barrens", "Lushwater Oasis")]
    assert log[1]["t"] - log[0]["t"] == 21
    # open water with no subzone name
    wow.execute('SUBZONE = ""; FISHING_LOOT = true; LOOT = { { id = 6522, name = "Deviate Fish", qty = 1 } }')
    g.FIRE("LOOT_OPENED", True)
    assert "sub" not in _list(wow.eval("WowGoldDB.log"))[-1]


def test_every_loot_window_is_logged_with_where_it_came_from(wow):
    """Land gathering was assumed (nodes per 10 minutes, herbs per node). Every loot window now goes into
    WowGoldDB.loot with its items, zone and source: the spell just finished says herb, ore or skin; the loot's own
    GUID says creature, container or object; fishing says so itself. The fishing catch log is unchanged."""
    g = login(wow)
    def loot(dt, lua_setup, spell=None):
        wow.execute(f"T = T + {dt}")
        if spell:
            g.FIRE("UNIT_SPELLCAST_SUCCEEDED", "player", "Cast-1", spell)
        wow.execute(lua_setup)
        g.FIRE("LOOT_OPENED", True)
        g.FIRE("LOOT_CLOSED")
    loot(0, 'LOOT = { { id = 2447, name = "Peacebloom", qty = 3 }, { id = 249399, name = "Frilled Lichen", qty = 1 } }; '
         'LOOT_SOURCE = "GameObject-0-1-2-3-1617-0000"', 2366)
    loot(40, 'LOOT = { { id = 2318, name = "Light Leather", qty = 1 } }; LOOT_SOURCE = "Creature-0-1-2-3-2959-0001"', 8613)
    # a corpse with no skinning cast: a creature's loot; a Smite (not a gathering spell) changes nothing
    g.FIRE("UNIT_SPELLCAST_SUCCEEDED", "player", "Cast-2", 585)
    loot(20, 'LOOT = { { id = 2589, name = "Linen Cloth", qty = 2 } }; LOOT_SOURCE = "Creature-0-1-2-3-2959-0002"')
    # a cast older than the window doesn't count; another player's cast never does
    g.FIRE("UNIT_SPELLCAST_SUCCEEDED", "player", "Cast-3", 2575)
    g.FIRE("UNIT_SPELLCAST_SUCCEEDED", "target", "Cast-4", 2366)
    loot(10, 'LOOT = { { id = 2770, name = "Copper Ore", qty = 2 } }; LOOT_SOURCE = "GameObject-0-1-2-3-1731-0003"')
    loot(5, 'LOOT = { { id = 5523, name = "Small Barnacled Clam", qty = 1 } }; LOOT_SOURCE = "Item-0-1-2-3"')
    loot(5, 'LOOT = { { id = 2770, name = "Copper Ore", qty = 1 } }; LOOT_SOURCE = nil', 9999)   # known by its name
    loot(5, 'FISHING_LOOT = true; LOOT = { { id = 6522, name = "Deviate Fish", qty = 1 } }')
    rows = _list(wow.eval("WowGoldDB.loot"))
    assert [r["src"] for r in rows] == ["herb", "skinning", "creature", "object", "container", "herb", "fishing"]
    assert [(i["i"], i["q"]) for i in rows[0]["items"]] == [(2447, 3), (249399, 1)]
    assert (rows[0]["zone"], rows[0]["sub"], rows[0]["c"], rows[0]["lvl"]) == ("The Barrens", "Lushwater Oasis", "Ada", 38)
    assert rows[1]["t"] - rows[0]["t"] == 40
    # a corpse (looted or skinned) carries its creature's NPC id, so a boss's kills are counted with or without a drop
    assert [r.get("npc") for r in rows] == [None, 2959, 2959, None, None, None, None]
    # the fishing catch log still gets its own rows
    catches = [e for e in _list(wow.eval("WowGoldDB.log")) if e["e"] == "catch"]
    assert [(e["item"], e["qty"]) for e in catches] == [(6522, 1)]


def test_gold_changes_are_logged_with_a_reason_and_coin_joins_its_loot(wow):
    """Every change of gold: how much, the balance after, and why (the window open at the time, or the quest just
    turned in). Coin in a loot window is added to that window's row. Selling a bag at a merchant is one row."""
    g = login(wow)
    assert _list(wow.eval("WowGoldDB.money")) == []                      # login only sets the baseline
    wow.execute('LOOT = { { id = 2589, name = "Linen Cloth", qty = 1 } }; LOOT_SOURCE = "Creature-0-1-2-3-4-5"')
    g.FIRE("LOOT_OPENED", True)
    wow.execute("MONEY = MONEY + 37")
    g.FIRE("PLAYER_MONEY")
    g.FIRE("LOOT_CLOSED")
    wow.execute("T = T + 60")
    g.FIRE("MERCHANT_SHOW")
    for _ in range(3):
        wow.execute("T = T + 2; MONEY = MONEY + 100")
        g.FIRE("PLAYER_MONEY")
    wow.execute("T = T + 2; MONEY = MONEY - 50")                          # a repair is still the merchant
    g.FIRE("PLAYER_MONEY")
    g.FIRE("MERCHANT_CLOSED")
    wow.execute("T = T + 30")
    g.FIRE("QUEST_TURNED_IN", 1, 2450, 1500)
    wow.execute("MONEY = MONEY + 1500")
    g.FIRE("PLAYER_MONEY")
    wow.execute("T = T + 30")
    g.FIRE("MAIL_SHOW")
    wow.execute("MONEY = MONEY + 8650")
    g.FIRE("PLAYER_MONEY")
    g.FIRE("MAIL_CLOSED")
    wow.execute("T = T + 30; MONEY = MONEY - 200")
    g.FIRE("PLAYER_MONEY")
    rows = _list(wow.eval("WowGoldDB.money"))
    assert [(r["why"], r["d"]) for r in rows] == [("loot", 37), ("merchant", 250), ("quest", 1500), ("mail", 8650),
                                                  ("other", -200)]
    assert rows[1]["n"] == 4 and rows[-1]["m"] == 1234567 + 37 + 250 + 1500 + 8650 - 200
    assert _list(wow.eval("WowGoldDB.loot"))[-1]["coin"] == 37
    # switching characters: the client reads 0 gold while tearing down; that is no spend
    wow.execute("T = T + 30; MONEY = 0")
    g.FIRE("PLAYER_MONEY")
    assert len(_list(wow.eval("WowGoldDB.money"))) == len(rows)
    q = _list(wow.eval("WowGoldDB.quests"))
    assert [(r["q"], r["title"], r["xp"], r["money"], r["lvl"]) for r in q] == [(1, "Lost in Battle", 2450, 1500, 38)]


def test_dungeon_journal_runs_are_copied_without_other_players(wow):
    """Dungeon Journal's run log (another addon's per-character SavedVariables) is copied into WowGoldDB.runs: the
    run's time, kill XP, coin and merchant value, never its party or loot rolls; its dungeon quest ids go on the
    character. A loading screen takes an XP sample, so dungeon time and questing time split at the door."""
    wow.execute("""
    ForeverDungeonJournalCharacterDB = { rpgQuests = { [1109] = true, [96988] = true }, runLog = { nextID = 3, runs = {
      { id = 1, dungeon = "Razorfen Downs", created = 1000, endedAt = 3910, completed = true, closed = true,
        money = 11696, itemValue = 28672, otherXP = 40, deaths = 0,
        party = { ["Someone-Realm"] = "PRIEST" }, exits = { { t = 2000, back = 2100, why = "released" } },
        kills = { { m = "Death's Head Geomancer", t = 1010, x = 300 }, { m = "Boar", t = 1020, x = 200 },
                  { t = 1030 }, { m = "Amnennar", t = 3900, x = 900, loot = { { w = "Someone", n = 27, id = 5 } } } } },
      { id = 2, dungeon = "Zul'Farrak", created = 5000, lastSeen = 5600, kills = {} } } } }
    """)
    g = login(wow)
    runs = _list(wow.eval("WowGoldDB.runs"))
    assert [r["dg"] for r in runs] == ["Razorfen Downs", "Zul'Farrak"]
    r = runs[0]
    assert (r["c"], r["id"], r["t"], r["t1"], r["kills"], r["kxp"], r["oxp"], r["coin"], r["iv"], r["away"], r["done"]) == \
        ("Ada", 1, 1000, 3910, 3, 1400, 40, 11696, 28672, 100, True)
    assert set(r) <= {"c", "id", "dg", "t", "t1", "done", "open", "kills", "kxp", "oxp", "coin", "iv", "away", "deaths"}
    assert runs[1]["open"] is True and runs[1]["t1"] == 5600
    assert sorted(_list(wow.eval("WowGoldDB.chars['Ada-Normal'].dungeonQuests"))) == [1109, 96988]
    # copied again at the next loading screen, replacing this character's rows (no duplicates)
    n = len([x for x in _list(wow.eval("WowGoldDB.progress")) if x["k"] == "xp"])
    g.FIRE("PLAYER_ENTERING_WORLD", False, False)
    assert len(_list(wow.eval("WowGoldDB.runs"))) == 2
    assert len([x for x in _list(wow.eval("WowGoldDB.progress")) if x["k"] == "xp"]) == n + 1
    # without the journal nothing breaks and nothing is written
    wow.execute("ForeverDungeonJournalCharacterDB = nil")
    g.FIRE("PLAYER_LOGOUT")
    assert len(_list(wow.eval("WowGoldDB.runs"))) == 2
    assert _list(wow.eval("WowGoldDB.uiErrors")) == []


def test_restedxp_levels_are_copied_as_numbers(wow):
    """RestedXP's per-level record (/played at start and end, its local dates, XP by zone) becomes CHAR.levelLog;
    its comms table is never read."""
    wow.execute("""
    local clock = time
    time = function(d) if d then return os.time(d) end return clock() end   -- the game's time() takes a date table too
    RXPCComms = { players = { ["Someone"] = { secret = true } } }
    RXPCTrackingData = { profiles = { ["Ada Normal"] = { levels = { [44] = {
        timestamp = { started = 593215, finished = 620822,
                      dateStarted = { year = 2026, month = 12, monthDay = 12, hour = 9, minute = 5 },
                      dateFinished = { year = 2026, month = 12, monthDay = 13, hour = 15, minute = 39 } },
        mobs = { ["Feralas"] = { xp = 50996, count = 180 } },
        quests = { ["Feralas"] = { [2980] = 3862, [7730] = 4017 }, ["Tanaris"] = { [3520] = 3862 } } },
      [45] = { timestamp = { started = 620823 } } } } } }
    """)
    login(wow)
    ll = _to_py(wow.eval("WowGoldDB.chars['Ada-Normal'].levelLog"))
    row = ll[44]
    assert (row["s"], row["f"], row["mob"], row["quest"]) == (593215, 620822, {"Feralas": 50996},
                                                              {"Feralas": 7879, "Tanaris": 3862})
    assert row["wf"] - row["ws"] == (24 + 6) * 3600 + 34 * 60
    assert ll[45]["s"] == 620823 and ll[45].get("f") is None
    assert "Someone" not in repr(_to_py(wow.eval("WowGoldDB")))
    # RestedXP's dates are the realm's clock: a realm an hour ahead of this computer has that hour taken off
    before = row["ws"]
    wow.execute("""
    C_DateAndTime = C_DateAndTime or {}
    C_DateAndTime.GetCurrentCalendarTime = function()
        local d = os.date("*t", time() + 3600)
        return { year = d.year, month = d.month, monthDay = d.day, hour = d.hour, minute = d.min }
    end
    WowGold:CopyLevelLog()
    """)
    after = _to_py(wow.eval("WowGoldDB.chars['Ada-Normal'].levelLog"))[44]["ws"]
    assert before - after == 3600


def test_level_xp_and_reputation_reach_the_character_record(wow):
    """Riding needs level 40 and costs less at Honored with his city: the character record carries level, XP and
    every reputation (a folded city header is read by id), and WowGoldDB.progress keeps samples for a pace."""
    g = login(wow)
    ch = _to_py(g.WowGoldDB)["chars"]["Ada-Normal"]
    assert (ch["level"], ch["xp"], ch["xpMax"], ch["xpRested"]) == (38, 41000, 61000, 3000)
    assert ch["reps"][68] == {"n": "Undercity", "s": 6, "v": 12500, "lo": 9000, "hi": 21000}
    assert ch["reps"][530]["n"] == "Darkspear Trolls" and set(ch["reps"]) == {68, 76, 530}
    prog = _list(wow.eval("WowGoldDB.progress"))
    assert [r["k"] for r in prog].count("xp") == 1 and {r["f"] for r in prog if r["k"] == "rep"} == {68, 76, 530}
    # XP from a kill five minutes later updates the record but is too soon for a sample; fifteen minutes is not
    wow.execute("T = T + 300; XP = 41500")
    g.FIRE("PLAYER_XP_UPDATE", "player")
    assert _to_py(g.WowGoldDB)["chars"]["Ada-Normal"]["xp"] == 41500
    assert [r["k"] for r in _list(wow.eval("WowGoldDB.progress"))].count("xp") == 1
    wow.execute("T = T + 900; XP = 45000")
    g.FIRE("PLAYER_XP_UPDATE", "player")
    assert [r["xp"] for r in _list(wow.eval("WowGoldDB.progress")) if r["k"] == "xp"] == [41000, 45000]
    # a reputation that moves within its standing waits half an hour; a new standing is sampled at once
    n = len(_list(wow.eval("WowGoldDB.progress")))
    wow.execute("FACTIONS[3].v = 4200")
    g.FIRE("UPDATE_FACTION")
    assert len(_list(wow.eval("WowGoldDB.progress"))) == n
    wow.execute("FACTIONS[3].v = 9100; FACTIONS[3].s = 6")
    g.FIRE("UPDATE_FACTION")
    last = _list(wow.eval("WowGoldDB.progress"))[-1]
    assert (last["k"], last["f"], last["s"], last["v"]) == ("rep", 76, 6, 9100)


def test_income_logs_are_capped_and_a_broken_one_is_replaced(wow):
    """Each income log keeps its newest rows only, and one that isn't a table at login (a damaged file) starts over."""
    wow.execute('WowGoldDB = { loot = "oops", money = 5, quests = { { t = 1, q = 9 } } }')
    g = login(wow)
    assert _list(wow.eval("WowGoldDB.loot")) == [] and _list(wow.eval("WowGoldDB.money")) == []
    assert len(_list(wow.eval("WowGoldDB.quests"))) == 1                 # a good table is kept
    wow.execute('LOOT = { { id = 2589, name = "Linen Cloth", qty = 1 } }; LOOT_SOURCE = "Creature-0-1-2-3-4-5"')
    for _ in range(2510):
        g.FIRE("LOOT_OPENED", True)
        wow.execute("T = T + 1")
    rows = _list(wow.eval("WowGoldDB.loot"))
    assert len(rows) == 2500 and rows[-1]["t"] - rows[0]["t"] == 2499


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


def test_bags_say_what_is_soulbound(wow):
    """Dec 4: Sage's Stave (worn, so soulbound) made an alert to sell it. The scan counts soulbound units per item
    (the client's isBound) and says it read them (boundv), so the pipeline can leave them out of what he can sell."""
    g = wow.globals()
    wow.execute("""BAGS[1] = { {itemID = 15934, stackCount = 1, hyperlink = "|Hitem:15934::|h[Sage's Stave]|h", isBound = true},
                              {itemID = 4375, stackCount = 3, hyperlink = "|Hitem:4375::|h[Small Flame Sac]|h"} }""")
    g.FIRE("ADDON_LOADED", "WowGold")
    g.FIRE("PLAYER_LOGIN")
    g.FIRE("BAG_UPDATE_DELAYED")
    g.FIRE("PLAYER_LOGOUT")
    ch = _to_py(g.WowGoldDB)["chars"]["Ada-Normal"]
    assert ch["bags"]["items"][15934] == 1 and ch["bags"]["items"][4375] == 38
    assert ch["bags"]["bound"] == {15934: 1} and ch["bags"]["boundv"] == 1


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


def test_checks_the_merchant_price_of_every_item_it_is_sent_in_the_background(wow):
    """Dec 7: five flip alerts were built on the game data files' 2g 50s for camping reagents a merchant pays 50s for.
    After login the addon asks the client for the merchant price of every item in WowGoldData.vc (a few per tick),
    records each in WowGoldDB.vendor, writes down one the server answers later (GET_ITEM_INFO_RECEIVED), and skips
    one it priced in the last 20 hours. GetItemInfo only reads."""
    g = wow.globals()
    wow.execute("""
      ASKED = {}
      TICKERS = {}
      C_Timer.NewTicker = function(d, fn) local t = { fn = fn, Cancel = function(self) self.cancelled = true end }; table.insert(TICKERS, t); return t end
      LATE = { [273131] = true }
      GetItemInfo = function(id)
        ASKED[id] = (ASKED[id] or 0) + 1
        if LATE[id] then return nil end                          -- not cached: the server answers later
        if id == 999999 then return nil end                      -- never answers
        local sell = ({ [273125] = 5000, [2589] = 13, [17202] = 0 })[id] or 7
        return "Thing " .. id, "link", 1, 1, 0, "a", "b", 20, "", 0, sell, 7, 5, 0
      end
      WowGoldData = { dataAsOf = T, plan = {}, vc = { 273125, 273131, 2589, 17202, 999999, 4306, 4306 } }
    """)
    g.FIRE("ADDON_LOADED", "WowGold")
    wow.execute("WowGoldDB.vendor = { [4306] = { p = 150, t = T - 3600, c = 'Ada' } }")   # priced an hour ago
    g.FIRE("PLAYER_LOGIN")   # the mock C_Timer.After runs at once: the walk starts
    for _ in range(6):
        wow.execute("for _, t in ipairs(TICKERS) do if not t.cancelled then t.fn() end end")
    v = _to_py(wow.eval("WowGoldDB.vendor"))
    assert v[273125]["p"] == 5000 and v[2589]["p"] == 13 and v[17202]["p"] == 0   # 0: a merchant won't buy it
    assert 273131 not in v and 999999 not in v and wow.eval("ASKED[999999]") == 4
    assert not wow.eval("ASKED[4306]")                                            # priced within 20 hours
    # the server's answer arrives: written down at once
    wow.execute("LATE[273131] = nil")
    g.FIRE("GET_ITEM_INFO_RECEIVED", 273131, True)
    assert _to_py(wow.eval("WowGoldDB.vendor"))[273131]["p"] == 7
    # an item nobody asked about isn't recorded on arrival
    g.FIRE("GET_ITEM_INFO_RECEIVED", 555, True)
    assert 555 not in _to_py(wow.eval("WowGoldDB.vendor"))
    # a second walk the same day asks nothing again
    wow.execute("ASKED = {}")
    assert wow.eval("WowGold:CheckVendorPrices()") == 1                           # only the one never answered
    for _ in range(6):
        wow.execute("for _, t in ipairs(TICKERS) do if not t.cancelled then t.fn() end end")
    assert set(_to_py(wow.eval("ASKED")) or {}) == {999999}
    # without a list nothing happens
    wow.execute("WowGoldData.vc = nil")
    assert wow.eval("WowGold:CheckVendorPrices()") == 0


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


# --------------------------------------------------------------------------- the data file: inert JSON
def test_data_file_is_inert_json_the_addon_decodes(wow):
    """F14: the data file is one long string of JSON; the addon decodes it with its own reader (nothing runs). Item ids
    come back as number keys, unicode escapes as UTF-8, and a tampered file fails safe."""
    import json

    import pandas as pd

    from wowgold import site

    plan = {"headline": "1 to buy", "minutes": 3, "sell": [], "buy": [], "hold": [], "wild_bets": [], "alerts": []}
    text = site.addon_data(datetime_now(), None, pd.DataFrame(), pd.DataFrame(), plan, [], [], pd.DataFrame(), {}, "api",
                           wagers=[{"id": "x:1", "kind": "swing", "item": 4375, "name": "Sac ]==] — \"q\"", "qty": 2,
                                    "entry": 100, "target": 150, "by": "2026-12-08", "p_hit": 0.5}])
    assert site.addon_file_is_inert(text)
    assert "WowGoldDataRaw = [===[" in text   # the payload holds "]==]", so the bracket level went up
    # running the file only sets one string
    env = wow.eval("function(src) local env = {}; local f = assert((loadstring or load)(src)); if setfenv then setfenv(f, env) end; f(); return env end")(text)
    keys = list(env.keys())
    assert keys == ["WowGoldDataRaw"] and lua_type(env["WowGoldDataRaw"]) is None  # a Python str
    g = wow.globals()
    g.WowGoldDataRaw = env["WowGoldDataRaw"]
    d = _to_py(wow.eval("WowGold.Data()"))
    assert d["wagers"][0]["n"] == "Sac ]==] — \"q\"" and d["wagers"][0]["i"] == 4375
    assert d["wagers"][0]["by"] == 1796731200   # 2026-12-08 12:00 UTC: Dec 8 everywhere
    assert wow.eval("WowGoldDataRaw") is None and d["plan"]["headline"] == "1 to buy"
    assert wow.eval("WowGold.W.When(1796731200)") == "Dec 8"
    assert wow.eval("WowGold.W.When(1796688000)") == "Dec 8"   # an older file's 00:00 UTC is the same day
    # number keys, escapes, nesting, null, booleans, exponents: the same answer as Python's json
    sample = {"prices": {"4375": {"m": 750, "c": -12.5}}, "s": "a\\b\n\té\U0001F600", "l": [1, [2, [3]], True, False],
              "e": 1.5e-3, "z": None, "neg": -0}
    raw = json.dumps(sample, ensure_ascii=True)
    out = _to_py(wow.eval("WowGold.Json.Decode")(raw))
    assert out["prices"][4375]["m"] == 750 and out["prices"][4375]["c"] == -12.5
    assert out["s"] == "a\\b\n\té\U0001F600" and out["l"] == [1, [2, [3]], True, False] and abs(out["e"] - 0.0015) < 1e-12
    assert "z" not in out
    for bad in ('{"a":1', '{"a":1} os.exit()', '{"a":\\u0041}', "", "[1,]", '{"a" 1}', "[" * 40 + "]" * 40):
        assert wow.eval("WowGold.Json.Decode")(bad)[0] is None, bad
    # a broken file: the addon says so once and runs on empty data
    g.WowGoldData = None
    g.WowGoldDataRaw = '{"plan": '
    login(wow)
    assert "couldn't read its data file" in (g.PRINTED or "")
    assert _to_py(wow.eval("WowGold.Data().plan")) == {}


def test_to_lua_handles_numpy_and_refuses_unknown_types():
    import numpy as np

    from wowgold.luaparse import to_lua as tl

    assert tl(np.int64(2447)) == "2447" and tl(np.bool_(False)) == "false" and tl(np.float64(1.5)) == "1.5"
    assert "[7] = true" in tl({np.int64(7): np.bool_(True)})
    with pytest.raises(TypeError):
        tl(object())
    from wowgold import site

    with pytest.raises(TypeError):
        site.addon_file({"x": object()})


# --------------------------------------------------------------------------- Goblin Ledger: merchant floor
CLIENT_PRICES_NO_BAGS = """
  Auctionator = { API = { v1 = { GetAuctionPriceByItemID = function() return nil end } } }
"""
CLIENT_PRICES = """
  SELL = { [4375] = 1500, [2589] = 13, [6359] = 40, [17202] = 0 }   -- what the client says a merchant pays
  GetItemInfo = function(id)
    local sp = SELL[id]
    if sp == nil then return nil end                                   -- not in the client's cache
    return "Item " .. id, "|Hitem:" .. id .. "::|h[Item " .. id .. "]|h", 1, 10, 0, "Trade Goods", "Cloth", 20, "", 0, sp, 7, 5, 0
  end
  AUC = { searches = {}, lists = {} }
  Auctionator = { API = { v1 = {
    GetAuctionPriceByItemID = function(caller, id)
      local p = { [4375] = 1200, [2589] = 8, [6359] = 39, [17202] = 5, [9999] = 10 }
      return p[id]
    end,
    GetAuctionAgeByItemID = function() return 0 end,
    MultiSearchExact = function(caller, terms) table.insert(AUC.searches, table.concat(terms, "|")) end,
    ConvertToSearchString = function(c, t) return t.searchString .. ";" .. tostring(t.maxPrice) .. ";" .. tostring(t.quantity) end,
    CreateShoppingList = function(c, name, terms) AUC.lists[name] = terms end } } }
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
    login(wow)
    by = {r["item"]: r for r in _list(wow.eval("WowGold.Merchant.Find()"))}
    assert by[2589]["vendor"] == 13 and by[2589]["gain"] == 5 and not by[2589]["unconfirmed"]
    assert by[4375]["held"] == 35 and by[4375]["vendor"] == 1500 and by[4375]["gain"] == 300  # in the bags
    assert 17202 not in by and 6359 not in by  # unsellable; and 39c vs 40c is inside the 10% margin
    assert by[9999]["unconfirmed"] is True
    lines = [wow.eval("WowGold.Merchant.Describe")(r) for r in wow.eval("WowGold.Merchant.Find()").values()]
    assert any("vendor your 35, don't post them" in l for l in lines)
    assert any("Item 2589: buy on the AH, sell to a merchant: +5c each" in l for l in lines)  # the client's name wins
    assert any("Mystery" in l and "not confirmed in game" in l for l in lines)
    # with the auction house panel on (the default) the flips are on the panel's Flips tab, not in chat
    g.FIRE("AUCTION_HOUSE_SHOW")
    assert "Merchant floor:" not in (g.PRINTED or "")
    wow.execute("WowGold.AHPanel:SetTab('flips')")
    panel = _list(wow.eval("PANEL()"))
    assert any(l.startswith("## ") and "Merchant flips" in l for l in panel), panel
    assert any("Item 4375" in l and "vendor your 35" in l for l in panel) and not any("Mystery" in l for l in panel)
    # without the panel, chat gets the summary
    g.FIRE("AUCTION_HOUSE_CLOSED")
    wow.execute("WowGold.Options.Set('ahPanel', false); PRINTED = ''")
    g.FIRE("AUCTION_HOUSE_SHOW")
    printed = g.PRINTED or ""
    assert "Merchant floor: 2 items on the AH" in printed and "vendor those" in printed and "/gl flips" in printed
    # the tooltip: one line (market) or, here, the merchant floor warning
    wow.execute("GameTooltip.lines = {}; TOOLTIP_CB(GameTooltip, { id = 2589 })")
    tip = _list(wow.eval("GameTooltip.lines"))
    assert tip == ["  Merchant floor 13c=AH under it: vendor, don't post"], tip
    vendor = _to_py(wow.eval("WowGoldDB.vendor"))
    assert vendor[4375]["p"] == 1500 and vendor[6359]["p"] == 40 and vendor[4375]["c"] == "Ada"  # bag scan
    assert vendor[2589]["p"] == 13 and vendor[17202]["p"] == 0  # data-file candidates; 0 = a merchant won't buy it
    assert 9999 not in vendor


def test_vendor_record_is_capped_keeping_the_newest(wow):
    g = wow.globals()
    wow.execute('GetItemInfo = function(id) return "X", "l", 1, 1, 0, "a", "b", 1, "", 0, 7, 7, 5, 0 end')
    g.FIRE("ADDON_LOADED", "WowGold")
    g.FIRE("PLAYER_LOGIN")
    wow.execute("for id = 100001, 110400 do T = T + 1; WowGold.RecordVendor(id) end")
    v = _to_py(wow.eval("WowGoldDB.vendor"))
    assert 10000 <= len(v) <= 10250      # every item on the market (about 7,500 on Dec 7) fits
    assert 110400 in v and 100001 not in v and 4375 not in v  # the oldest sightings went first


# --------------------------------------------------------------------------- Goblin Ledger: the ledger window
QUEST_DATA = """
  WowGoldData = { dataAsOf = T, generated = T - 60, plan = { headline = "2 quests", minutes = 4,
      wc = { b = 50000, x = 10000, a = 40000 }, goal = { n = "Apprentice riding + first mount (level 40)", s = "Riding (40)", g = 1200000, pr = 0.1 },
      oc = { v = "too early", g = 3, n = 20 },
      sell = { { i = 4375, n = "Small Flame Sac", q = 30, p = 900, w = "Forecast peak is now; sell in chunks so you don't flood the book." } },
      farm = { { g = "Skinning", i = 4304, n = "Thick Leather", a = "sell", p = 700 } },
      alerts = { "Rune of Opening spiked to 5.0x its 7-day median: You hold 3: list some now at 5c." } },
    wagers = {
      { id = "swing:2447:2026-11-28", k = "swing", i = 2447, n = "Peacebloom", q = 20, e = 1200, c = 24000, t = 1500,
        by = T + 6 * 86400, f = 10, ph = 0.62, up = 4500, dn = -3500, ev = 1200, r = "low", w = "Bottom of its range", src = "forecast", tr = 44, pf = 0.35 },
      { id = "event:13463:2026-11-28", k = "event", i = 13463, n = "Dreamfoil", q = 5, e = 9000, c = 45000, t = 13000,
        by = T + 10 * 86400, ph = 0.4, up = 16000, dn = 0, ev = 1000, r = "high", w = "Raids", tr = 38 },
      { id = "wild-cap:2772:2026-11-28", k = "wild-cap", i = 2772, n = "Iron Ore", q = 3, e = 500, c = 1500, t = 1100,
        by = T + 40 * 86400, ph = 0.2, up = 1800, dn = -400, ev = 100, tr = 35, ut = 5 },
      { id = "swing:8836:2026-11-28", k = "swing", i = 8836, n = "Arthas' Tears", q = 0, e = 1605, t = 3140, ph = 0.04, up = 1378, dn = -498, ev = 88, tr = 40 } },
    scout = { { id = "R20261128-0042-01", t = "Flasks run up before raids", s = "Accepting adds a run-up profile.",
                c = { "priors event_types.raid_unlock.tags.flask.runup: 0.3 → 0.2" } } },
    arena = { season = 2, murloc = 1.7, top = { { n = "Bargain Hunter #12", d = "Buys herbs on dips", f = 2.4, r = 0.12 } },
              glad = { { id = "R20261128-0042-02", n = "Bargain Hunter #12", d = "Buys herbs on dips" }, { n = "Vulture #7", d = "Buys crashes" } } },
    done = { ["event:13463:2026-11-28"] = "skip" }, doneUids = {} }
"""


def test_ledger_window_looks_native_and_remembers_itself(wow):
    g = wow.globals()
    wow.execute(QUEST_DATA)
    login(wow)
    g.SlashCmdList["GOBLINLEDGER"]("")
    f = wow.eval("GoblinLedgerQuestLog")
    assert f.shown and f.template == "ButtonFrameTemplate" and f.strata == "HIGH"
    # it opens where the game's own windows do (left), not over your character, on a parchment page in dark ink
    assert list(f.points[1].values())[0] == "TOPLEFT" and f.points[1][4] == 16 and f.points[1][5] == -116
    assert _to_py(wow.eval("GoblinLedgerQuestLog.inset.page.color")) == pytest.approx([0.93, 0.85, 0.66, 1])
    row = wow.eval("WowGold.QuestLog.list:Visible()[2]")
    assert max(_to_py(row.text.rgb)) < 0.2 and max(_to_py(row.sub.rgb)) < 0.4
    assert wow.eval("GoblinLedgerQuestLog.TitleContainer.TitleText.text_value") == "Goblin Ledger"
    assert "Coin_01" in wow.eval("GoblinLedgerQuestLog.PortraitContainer.portrait.texture")
    assert "GoblinLedgerQuestLog" in _list(wow.eval("UISpecialFrames"))   # Escape closes it
    tabs = _arr(wow.eval("GoblinLedgerQuestLog.Tabs"))
    assert [PLAIN(wow, t.text_value) for t in tabs] == ["Quests", "Wagers (2)", "Flips", "Bags", "Arena (1)", "Scout (1)"]
    assert wow.eval("GoblinLedgerQuestLog.selectedTab") == 1 and wow.eval("GoblinLedgerQuestLog.numTabs") == 6
    # the header: the mount fund bar (live gold, less the War Chest's free 4g), the War Chest, the data age, the headline
    assert wow.eval("GoblinLedgerQuestLog.goal.value") == pytest.approx((1234567 - 40000) / 1200000)
    assert PLAIN(wow, wow.eval("GoblinLedgerQuestLog.goal.text.text_value")) == "Riding (40) 119g 45s / 120g"
    assert PLAIN(wow, wow.eval("GoblinLedgerQuestLog.chest.text_value")) == "War Chest (play money) 4g free"
    assert wow.eval("GoblinLedgerQuestLog.age.text_value") == "data fresh"
    # tabs switch pages and the choice is remembered
    tabs_lua = wow.eval("GoblinLedgerQuestLog.Tabs")
    tabs_lua[2].scripts.OnClick(tabs_lua[2])
    assert wow.eval("WowGold.QuestLog.tab") == "wagers" and wow.eval("GoblinLedgerQuestLog.selectedTab") == 2
    assert wow.eval("WowGoldDB.ui.tab") == "wagers"
    # moving and resizing are saved; Escape-closing and reopening goes back to the same place and page
    wow.execute("""
      local f = GoblinLedgerQuestLog
      f:ClearAllPoints(); f:SetPoint("TOPLEFT", UIParent, "TOPLEFT", 120, -80); f:SetSize(700, 520)
      f.scripts.OnDragStop(f)
      f:Hide()
    """)
    assert _to_py(wow.eval("WowGoldDB.ui.frames.ledger")) == ["TOPLEFT", "TOPLEFT", 120, -80, 700, 520]
    g.SlashCmdList["GOBLINLEDGER"]("")
    assert wow.eval("GoblinLedgerQuestLog.shown") and wow.eval("WowGold.QuestLog.tab") == "wagers"
    # scale from the settings
    g.SlashCmdList["GOBLINLEDGER"]("scale 1.2")
    assert wow.eval("GoblinLedgerQuestLog.scale") == pytest.approx(1.2)
    assert 829 in _list(wow.eval("SOUNDS"))   # the page-turn sound of a book opening


def PLAIN(wow, s):
    return wow.eval("PLAIN")(s)


def test_a_hold_reaches_the_game_with_its_warning(wow):
    """The plan's hold lines carry their warning after the target: the Thorium Shells line says its 1s 23c target looks
    out of reach, the eggs' line names his other wager. The data file cut every hold at 120 characters, so the game
    showed neither ("... Today's forecast onl")."""
    import pandas as pd

    from wowgold import site

    shells = ("Your wager: hold for 1s 23c by Dec 8 (the lowest listing is 30c now). Post them when it gets there. "
              "Today's forecast only reaches about 35c: that target looks out of reach, so post them at the lowest "
              "listing in its last days rather than hold past it.")
    eggs = ("Your wager: hold for 4s 50c by Dec 23 (the lowest listing is 1s 50c now). Post them when it gets there. "
            "Your other wager on it aims at 5s 51c by Dec 17: this one comes first.")
    # a wager he decided to sell is a sell line as long as a hold: it too arrives whole (sell lines were cut at 160)
    leaving = ("You decided to sell this wager on Nov 28. You paid 46c each: at 35c it nets 13c less each (-63s 75c in all). "
               "Post all 500. List for 8 h (deposit 10s, back when it sells). The lowest listing has been 44c or more half "
               "the time this week: if this is a dip, posting once it passes nets about 42s 75c more.")
    plan = {"headline": "1 to sell", "minutes": 2, "buy": [], "wild_bets": [], "alerts": [],
            "sell": [{"item": 2589, "name": "Linen Cloth", "qty": 500, "price": 35, "kind": "wager exit", "why": leaving, "hours": 8}],
            "hold": [{"item": 15997, "name": "Thorium Shells", "qty": 500, "why": shells, "short": True},
                     {"item": 6889, "name": "Small Egg", "qty": 80, "why": eggs}]}
    text = site.addon_data(datetime_now(), None, pd.DataFrame(), pd.DataFrame(), plan, [], [], pd.DataFrame(), {}, "api")
    assert site.addon_file_is_inert(text)
    env = wow.eval("function(src) local env = {}; local f = assert((loadstring or load)(src)); if setfenv then setfenv(f, env) end; f(); return env end")(text)
    wow.globals().WowGoldDataRaw = env["WowGoldDataRaw"]
    hold = _to_py(wow.eval("WowGold.Data()"))["plan"]["hold"]
    assert [h["i"] for h in hold] == [15997, 6889]
    assert hold[0]["w"] == shells and "out of reach" in hold[0]["w"]
    assert hold[1]["w"] == eggs and "other wager on it aims at 5s 51c" in hold[1]["w"]
    sell = _to_py(wow.eval("WowGold.Data()"))["plan"]["sell"]
    assert len(leaving) > 160 and sell[0]["w"] == leaving and sell[0]["h"] == 8
    # a line longer than a row holds ends with its last whole sentence, never mid-word
    long = leaving + " The lowest listing jumped from about 44c 3 hours ago. After such a jump (seven houses, Nov 28) nothing sold at " \
                     "the new price in six hours half the time or more, and the lowest listing typically ended near 57c."
    assert len(long) > 480 and site.whole_sentences(long, 480) == leaving + " The lowest listing jumped from about 44c 3 hours ago."
    assert site.whole_sentences("short.", 480) == "short." and site.whole_sentences(None, 480) == ""
    cut = site.whole_sentences("the addon now looks for the lowest listing " * 10, 60)
    assert cut == "the addon now looks for the lowest listing the addon now…" and len(cut) <= 60
    assert len(site.addon_mine([{"item": 1, "qty": 1}] * 30)) == 30   # grouped in the addon; don't drop wagers here
    assert site.whole_sentences("x" * 500, 480) == "x" * 479 + "…" and site.whole_sentences("One. " + "y" * 500, 480) == "One."


def test_quests_page_order_and_the_next_ten_minutes(wow):
    """P-07 / P-24: "Your next 10 minutes" first, then Sell, Farm today, Wagers to place (the staked cards), the rest;
    alerts folded to one line. The login summary comes from the same steps."""
    g = wow.globals()
    wow.execute(QUEST_DATA + """
      WowGoldData.plan.n10 = { m = 10, steps = {
          { k = "ah", t = "Post 6 items at the auction house", d = "Thick Armor Kit, Swiftness Potion and 4 more.", m = 2, g = 2900,
            items = { { i = 8173, n = "Thick Armor Kit", q = 1, p = 1486 }, { i = 2459, n = "Swiftness Potion", q = 1, p = 450 } } },
          { k = "farm", t = "Skin Thick Leather in Desolace", d = "About 7s each.", m = 8, g = 4200 } },
        riding = { g = 1000000, h = 140000, e = 12, p = 70000 } }
      MONEY = 180000   -- 18g on him; the War Chest's free 4g is play money, so 14g counts toward riding
    """)
    login(wow)
    lines = [PLAIN(wow, l) for l in _list(wow.eval("WowGold.SummaryLines()"))]
    assert lines[0].startswith("riding 14g / 100g (~13 days) · today: post 6 items at the auction house (~29s), skin Thick Leather"), lines
    assert len(lines) == 2 and lines[1] == "Also: 2 wagers to decide, 2 scout findings. /gl"
    printed = (g.PRINTED or "").strip().splitlines()
    assert len(printed) == 2 and "riding 14g / 100g" in printed[0]
    # the riding step isn't repeated after the line's own riding part (Nov 28: "riding 10g 18s / 90g · today: herb
    # Grave Moss, riding: 10g 18s of 90g")
    wow.execute("""
      WowGoldData.plan.n10.steps = { WowGoldData.plan.n10.steps[2],
        { k = "riding", t = "Riding: 14g of 100g", d = "86g to go.", m = 0 } }
    """)
    one = [PLAIN(wow, l) for l in _list(wow.eval("WowGold.SummaryLines()"))][0]
    assert one.count("iding") == 1 and one.startswith("riding 14g / 100g (~13 days) · today: skin Thick Leather in Desolace (~42s)"), one
    wow.execute("""
      WowGoldData.plan.n10.steps = {
          { k = "ah", t = "Post 6 items at the auction house", d = "Thick Armor Kit, Swiftness Potion and 4 more.", m = 2, g = 2900,
            items = { { i = 8173, n = "Thick Armor Kit", q = 1, p = 1486 }, { i = 2459, n = "Swiftness Potion", q = 1, p = 450 } } },
          { k = "farm", t = "Skin Thick Leather in Desolace", d = "About 7s each.", m = 8, g = 4200 } }
    """)
    rows = [wow.eval("WowGold.W.RowPlain")(r) for r in _arr(wow.eval('WowGold.QuestLog:Lines("quests")'))]
    heads = [r for r in rows if r.startswith("## ")]
    assert [h.split(" | ")[0] for h in heads] == ["## Your next 10 minutes", "## Sell", "## Farm today", "## Wagers to place",
                                                 "## Long shots", "## Alerts"], heads
    assert rows[1].startswith("1. Post 6 items at the auction house  2 min | Thick Armor Kit, Swiftness Potion and 4 more. | ~29s | [Search]")
    assert rows[3].startswith("Riding: 14g of 100g | about 13 days at this week's pace (7g a day) | 14%")
    # the staked cards, with the card's quantity; Dreamfoil was skipped in Discord, Arthas' Tears has no stake
    buys = rows[rows.index(next(h for h in heads if "Wagers to place" in h)) + 1:]
    assert buys[0].startswith("Peacebloom x20 | sell at 15s by ") and not any("Dreamfoil" in r or "Arthas" in r for r in rows)
    assert rows[-1].startswith("## Alerts | 1")     # folded: one line
    # Search on the auction house step searches all its items in Auctionator
    wow.execute(CLIENT_PRICES)
    g.FIRE("AUCTION_HOUSE_SHOW")
    g.SlashCmdList["GOBLINLEDGER"]("quests")
    assert wow.eval('CLICK("searchall", nil)') is False
    wow.execute("""
      for _, f in ipairs(FRAMES) do
        local a = rawget(f, "act")
        if a and a.searchAll and f:IsVisible() then f.scripts.OnClick(f) break end
      end
    """)
    assert _list(wow.eval("AUC.searches"))[-1] == "Thick Armor Kit|Swiftness Potion"


def test_with_the_gold_in_hand_riding_comes_first_and_says_what_stands_in_the_way(wow):
    """Mount first: once the gold is there the riding row leads "Your next 10 minutes" and says what is left to do:
    reach the level the goal names, or get the gold onto one character."""
    wow.execute(QUEST_DATA + """
      WowGoldData.plan.n10 = { m = 10, steps = { { k = "farm", t = "Skin Thick Leather in Desolace", d = "About 7s each.", m = 8, g = 4200 } },
        riding = { g = 1000000, h = 990000, e = 1, p = 70000 } }
      MONEY = 1060000   -- 106g on him; the War Chest's free 4g is play money, so 102g counts toward riding
    """)
    login(wow)

    def riding_rows():
        rows = [wow.eval("WowGold.W.RowPlain")(r) for r in _arr(wow.eval('WowGold.QuestLog:Lines("quests")'))]
        return rows, [r for r in rows if r.startswith("Riding: ")]

    rows, riding = riding_rows()   # the mock's character is level 38; the goal says level 40
    assert rows[1] == riding[0] and len(riding) == 1
    assert riding[0].startswith("Riding: 102g of 100g | you have the gold; riding opens at level 40 (Ada is 38): keep it for the trainer | 100%")
    wow.execute("UnitLevel = function() return 40 end; WowGold.Char().level = 40")
    _, riding = riding_rows()
    assert "you have the gold: buy it at the riding trainer" in riding[0]
    # the gold is on two characters: neither can pay alone
    wow.execute("""MONEY = 640000; WowGoldDB.chars["Alt-Realm"] = { name = "Alt", level = 20, money = 500000 }""")
    _, riding = riding_rows()
    assert "you have the gold across your characters: mail it to the one who trains first" in riding[0]
    # not there yet: the row stays under the steps, with the days to go
    wow.execute("""MONEY = 340000; WowGoldDB.chars["Alt-Realm"] = nil""")
    rows, riding = riding_rows()
    assert rows[1].startswith("1. Skin Thick Leather") and riding[0].startswith("Riding: 30g of 100g | about 10 days")
    # the riding outlook's range, when the sync carries one (n10.riding e10/e50/e90, lv), replaces the pace line
    wow.execute("WowGoldData.plan.n10.riding.e10 = 5; WowGoldData.plan.n10.riding.e50 = 9; "
                "WowGoldData.plan.n10.riding.e90 = 20; WowGoldData.plan.n10.riding.lv = 4")
    _, riding = riding_rows()
    day = lambda n: wow.eval(f'(function() local t = date("*t", time() + {n} * 86400); '
                             f'return ({{"Jan","Feb","Mar","Apr","May","Jun","Jul","Aug","Sep","Oct","Nov","Dec"}})[t.month] .. " " .. t.day end)()')
    assert f"about {day(9)} ({day(5)} to {day(20)}); level 40 in about 4 days" in riding[0]


LEVEL_DATA = """
  WowGoldData.plan.goal = nil
  WowGoldData.plan.n10 = { m = 10, steps = {
      { k = "leveling", t = "Level 44 of 60", d = "0.61 a day.", m = 0 },
      { k = "gold", t = "Gold: 123g", d = "+12g this week.", m = 0 },
      { k = "farm", t = "Skin Thick Leather in Desolace", d = "About 7s each.", m = 8, g = 4200 } },
    lv = { l = 44, t = 60, b = date("%Y-%m-%d", T + 31 * 86400), p = 61, n = 52, e = 26, d = 31, o = 1 },
    gd = { h = 1000000, w = 120000, p = 17000, s = date("%Y-%m-%d", T - 6 * 86400) } }
  MONEY = 1234567
  UnitLevel = function() return 44 end
"""


def _day(wow, n):
    return wow.eval(f'(function() local t = date("*t", time() + {n} * 86400); '
                    f'return ({{"Jan","Feb","Mar","Apr","May","Jun","Jul","Aug","Sep","Oct","Nov","Dec"}})[t.month] .. " " .. t.day end)()')


def test_after_riding_the_ledger_leads_with_leveling_and_gold(wow):
    """Dec 12: riding bought. No reserve goal and no n10.riding: "Your next 10 minutes" opens with the level against 60
    by the first raid week (live level), then the gold row; the header bar is the level; the login line leads with the
    level and the week's gold; nothing says "Mount" or "riding"."""
    g = wow.globals()
    wow.execute(QUEST_DATA + LEVEL_DATA)
    login(wow)
    rows = [wow.eval("WowGold.W.RowPlain")(r) for r in _arr(wow.eval('WowGold.QuestLog:Lines("quests")'))]
    by, eta, since = _day(wow, 31), _day(wow, 26), _day(wow, -6)
    assert rows[0].startswith("## Your next 10 minutes")
    assert rows[1].startswith(f"Level 44 of 60 | about {eta} at your pace; {by} needs 0.52 a day | 16 to go"), rows[1]
    assert rows[2].startswith(f"Gold: 123g 45s · +12g this week | about 1g 70s a day since {since}"), rows[2]
    # the synced leveling and gold steps aren't repeated under the live rows
    assert rows[3].startswith("1. Skin Thick Leather in Desolace") and not any(r.startswith("1. Level") for r in rows)
    assert not any("iding" in r or "ount" in r for r in rows if not r.startswith("## "))
    # the header: the level bar
    g.SlashCmdList["GOBLINLEDGER"]("quests")
    assert wow.eval("GoblinLedgerQuestLog.goal:IsShown()")
    assert PLAIN(wow, wow.eval("GoblinLedgerQuestLog.goal.text.text_value")) == f"Level 44 / 60 · raid {by}"
    assert wow.eval("GoblinLedgerQuestLog.goal.value") == pytest.approx(44 / 60)
    tip = [PLAIN(wow, x) for x in _list(wow.eval(
        "(function() GameTooltip.lines = {}; local b = GoblinLedgerQuestLog.goal; b.scripts.OnEnter(b); return GameTooltip.lines end)()"))]
    assert not any("Mount" in t or "riding" in t.lower() for t in tip), tip
    assert any("0.61 levels a day" in t for t in tip) and any("On track" in t for t in tip), tip
    # the login line
    lines = [PLAIN(wow, x) for x in _list(wow.eval("WowGold.SummaryLines()"))]
    assert lines[0].startswith(f"level 44 of 60 by ~{eta} · +12g this week · today: skin Thick Leather in Desolace (~42s)"), lines
    assert "iding" not in lines[0]
    # the minimap tooltip: the level and the week's gold, no mount fund
    mm = [PLAIN(wow, x) for x in _list(wow.eval(
        "(function() GameTooltip.lines = {}; local b = GoblinLedgerMinimapButton; b.scripts.OnEnter(b); return GameTooltip.lines end)()"))]
    assert f"Level=44 / 60 by ~{eta}" in mm and "Gold this week=+12g" in mm, mm
    # a level up since the sync: the live level, and the numbers worked out again from the 15 levels left
    wow.execute("UnitLevel = function() return 45 end")
    rows = [wow.eval("WowGold.W.RowPlain")(r) for r in _arr(wow.eval('WowGold.QuestLog:Lines("quests")'))]
    assert rows[1].startswith(f"Level 45 of 60 | about {_day(wow, 25)} at your pace; {by} needs 0.48 a day | 15 to go"), rows[1]
    # behind the pace the raid week needs: said, in the row and the tooltip
    wow.execute("WowGoldData.plan.n10.lv.p = 30; UnitLevel = function() return 44 end")
    rows = [wow.eval("WowGold.W.RowPlain")(r) for r in _arr(wow.eval('WowGold.QuestLog:Lines("quests")'))]
    assert f"at your pace (behind); {by} needs 0.52 a day" in rows[1], rows[1]
    # Dec 14: the date at the hours a week he plays, counted in XP: the row says the hours, the tooltip the hours left
    wow.execute("WowGoldData.plan.n10.lv.p = 61; WowGoldData.plan.n10.lv.h = 48; WowGoldData.plan.n10.lv.w = 35;"
                "WowGoldData.plan.n10.lv.x = 48461; WowGoldData.plan.n10.lv.m = 0")
    rows = [wow.eval("WowGold.W.RowPlain")(r) for r in _arr(wow.eval('WowGold.QuestLog:Lines("quests")'))]
    assert rows[1].startswith(f"Level 44 of 60 | about {eta} at 35 h a week; {by} needs 0.52 a day"), rows[1]
    g.SlashCmdList["GOBLINLEDGER"]("quests")
    g.SlashCmdList["GOBLINLEDGER"]("quests")
    tip = [PLAIN(wow, x) for x in _list(wow.eval(
        "(function() GameTooltip.lines = {}; local b = GoblinLedgerQuestLog.goal; b.scripts.OnEnter(b); return GameTooltip.lines end)()"))]
    assert any(t.startswith("About 48 hours of play left at 48k XP an hour (a guide's") for t in tip), tip
    # a level up since the sync: the synced hours are for the old level, so the row falls back to the pace
    wow.execute("UnitLevel = function() return 45 end")
    rows = [wow.eval("WowGold.W.RowPlain")(r) for r in _arr(wow.eval('WowGold.QuestLog:Lines("quests")'))]
    assert "at 35 h a week" in rows[1] and "Level 45 of 60" in rows[1], rows[1]
    wow.execute("WowGoldData.plan.n10.lv.h = nil; WowGoldData.plan.n10.lv.w = nil; UnitLevel = function() return 44 end")
    # level 60: done
    wow.execute("UnitLevel = function() return 60 end")
    rows = [wow.eval("WowGold.W.RowPlain")(r) for r in _arr(wow.eval('WowGold.QuestLog:Lines("quests")'))]
    assert rows[1].startswith(f"Level 60 of 60 | level 60 reached; the first raid week starts {by}"), rows[1]
    assert [PLAIN(wow, x) for x in _list(wow.eval("WowGold.SummaryLines()"))][0].startswith("level 60 of 60 reached · +12g")
    # with a reserve goal again (a future one), the bar is the goal's, as before
    wow.execute('WowGoldData.plan.goal = { n = "Epic mount (level 60)", s = "Epic (60)", g = 10000000, pr = 0.1 }')
    g.SlashCmdList["GOBLINLEDGER"]("quests")
    g.SlashCmdList["GOBLINLEDGER"]("quests")
    assert PLAIN(wow, wow.eval("GoblinLedgerQuestLog.goal.text.text_value")).startswith("Epic (60) ")


def test_leveling_and_gold_rows_cope_with_missing_keys_and_keep_the_riding_path(wow):
    """Any key of n10.lv / n10.gd may be missing; a data file with only n10.riding (a future reserve goal) still gets
    the riding row and line, and the leveling row joins it without taking the login line's lead."""
    wow.execute(QUEST_DATA + """
      WowGoldData.plan.n10 = { m = 10, steps = {}, lv = { t = 60 }, gd = { w = -5000 } }
      UnitLevel = function() return 44 end
    """)
    login(wow)
    rows = [wow.eval("WowGold.W.RowPlain")(r) for r in _arr(wow.eval('WowGold.QuestLog:Lines("quests")'))]
    assert rows[1].startswith("Level 44 of 60 | no pace yet | 16 to go"), rows
    assert rows[2].startswith("Gold: 123g 45s · -50s this week"), rows
    # a broken lv (the data file's shape check drops it) shows nothing rather than throwing
    wow.execute('WowGoldData.plan.n10.lv = "soon"')
    rows = [wow.eval("WowGold.W.RowPlain")(r) for r in _arr(wow.eval('WowGold.QuestLog:Lines("quests")'))]
    assert not any(r.startswith("Level ") for r in rows)
    # riding present: its row and the "riding ..." login line stay as they were
    wow.execute(LEVEL_DATA + """
      WowGoldData.plan.goal = { n = "Apprentice riding + first mount (level 40)", s = "Riding (40)", g = 1200000, pr = 0.1 }
      WowGoldData.plan.n10.riding = { g = 1000000, h = 140000, e = 12, p = 70000 }
      MONEY = 180000
    """)
    rows = [wow.eval("WowGold.W.RowPlain")(r) for r in _arr(wow.eval('WowGold.QuestLog:Lines("quests")'))]
    assert any(r.startswith("Riding: 14g of 100g") for r in rows) and rows[1].startswith("Level 44 of 60")
    lines = [PLAIN(wow, x) for x in _list(wow.eval("WowGold.SummaryLines()"))]
    assert lines[0].startswith("riding 14g / 100g (~13 days) · today: skin Thick Leather"), lines


def test_old_data_says_so_in_the_ledger_and_at_the_auction_house(wow):
    """A plan from three days ago reads like today's unless something says otherwise: the header's age turns orange,
    the Quests page names the day and leads with a warning, and the auction house panel says to check the prices."""
    g = wow.globals()
    wow.execute(CLIENT_PRICES + QUEST_DATA + AH + "WowGoldData.dataAsOf = T - 3 * 86400; WowGoldData.generated = T - 3 * 86400")
    login(wow)
    g.SlashCmdList["GOBLINLEDGER"]("quests")
    rows = _list(wow.eval("LEDGER()"))
    assert rows[0] == "This plan is 3d old: prices have moved since. Is the Mac sync running?"
    strip = wow.eval("WowGold.QuestLog.meta.strip")
    assert PLAIN(wow, strip) == "Today's quests  · plan from " + wow.eval('date("%b ", T - 3 * 86400)') + \
        str(int(wow.eval('date("%d", T - 3 * 86400)'))) + " " + wow.eval('date("%H:%M", T - 3 * 86400)')
    assert "ff9a40" in wow.eval("GoblinLedgerQuestLog.age.text_value") and PLAIN(wow, wow.eval("GoblinLedgerQuestLog.age.text_value")) == "data 3d old"
    g.FIRE("AUCTION_HOUSE_SHOW")
    assert _list(wow.eval("ROWS(WowGold.AHPanel.list)"))[0] == "Prices are 3d old: check Auctionator's before you buy."
    # fresh data: none of it
    wow.execute("WowGoldData.dataAsOf = T - 600; WowGoldData.generated = T - 600")
    g.FIRE("AUCTION_HOUSE_CLOSED")
    g.FIRE("AUCTION_HOUSE_SHOW")
    assert not any("old" in r for r in _list(wow.eval("ROWS(WowGold.AHPanel.list)")))
    g.SlashCmdList["GOBLINLEDGER"]("quests")
    assert not _list(wow.eval("LEDGER()"))[0].startswith("This plan is")
    assert PLAIN(wow, wow.eval("WowGold.QuestLog.meta.strip")) == "Today's quests  · plan from " + wow.eval('date("%H:%M", T - 600)')


def test_the_headline_drops_empty_counts_and_the_war_chest_never_reads_dash_free(wow):
    """Dec 2, the owner's minimap tooltip: "6 to sell, 0 to buy, 0 cooldowns, 0 alerts" and "War Chest — free" while
    the War Chest waits for riding."""
    wow.execute(QUEST_DATA + """
      WowGoldData.plan.headline = "6 to sell, 0 to buy, 0 cooldowns, 0 alerts"
      WowGoldData.plan.wc = { b = 50000, x = 5534, a = 0, s = 0, p = { u = "riding40", n = "Apprentice riding (level 40)", g = 900000, s = "riding" } }
    """)
    login(wow)
    tip = lambda: [PLAIN(wow, x) for x in _list(wow.eval(  # noqa: E731
        "(function() GameTooltip.lines = {}; local b = GoblinLedgerMinimapButton; b.scripts.OnEnter(b); return GameTooltip.lines end)()"))]
    lines = tip()
    assert lines[1] == "6 to sell (~4 min)" and "War Chest=opens after riding" in lines
    wow.execute("WowGoldData.plan.wc.p = nil")
    assert "War Chest=all in use" in tip()
    wow.globals().SlashCmdList["GOBLINLEDGER"]("")
    assert PLAIN(wow, wow.eval("GoblinLedgerQuestLog.chest.text_value")) == "War Chest (play money) all in use"
    assert wow.eval("GoblinLedgerQuestLog.headline.text_value") == "6 to sell (~4 min)"
    wow.execute('WowGoldData.plan.headline = "0 to sell, 0 to buy"')
    assert wow.eval("WowGold.Headline()") == "Nothing to do on the market today"
    # stale data: the tooltip asks about the sync
    wow.execute("WowGoldData.dataAsOf = T - 2 * 86400")
    assert "Data=2d old: is the Mac sync running?" in tip()


def test_the_riding_goal_never_counts_the_free_war_chest(wow):
    """The War Chest's first day, rehearsed (Dec 6: riding at 40 bought, the chest open, riding at 60 the goal). The
    dashboard and Nixxle said "Riding: 10g 48s of 1,100g" (plan.riding_fund leaves the free play money out); the
    minimap tooltip, the login line and the Quest Log row counted all 14g 47s. One fund on every screen."""
    wow.execute(QUEST_DATA + """
      WowGoldData.plan.goal = { n = "Journeyman riding + epic mount (level 60)", s = "Riding (60)", g = 11000000, pr = 0.01 }
      WowGoldData.plan.wc = { b = 50000, x = 10136, a = 39864, s = 0 }
      WowGoldData.plan.n10 = { m = 10, steps = {}, riding = { g = 11000000, h = 104875, p = 7861, e = 1386 } }
      MONEY = 144739
    """)
    login(wow)
    tip = lambda: [PLAIN(wow, x) for x in _list(wow.eval(  # noqa: E731
        "(function() GameTooltip.lines = {}; local b = GoblinLedgerMinimapButton; b.scripts.OnEnter(b); return GameTooltip.lines end)()"))]
    assert wow.eval("WowGold.GoalInfo().have") == 104875 and wow.eval("WowGold.QuestLog.Riding().have") == 104875
    assert "Riding (60)=10g 48s / 1100g (1%)" in tip() and "War Chest=3g 98s free" in tip()
    rows = [wow.eval("WowGold.W.RowPlain")(r) for r in _arr(wow.eval('WowGold.QuestLog:Lines("quests")'))]
    assert any(r.startswith("Riding: 10g 48s of 1100g") for r in rows)
    # a War Chest buy made since the sync came out of the chest: the riding fund stays where it was
    wow.execute("""table.insert(WowGoldDB.log, { t = T, e = "buy", item = 2447, qty = 7, unit = 1200, total = 8400 })
                   MONEY = 144739 - 8400""")
    assert wow.eval("WowGold.ChestInfo().left") == 39864 - 8400 and wow.eval("WowGold.GoalInfo().have") == 104875
    # while the chest waits for a goal it holds nothing, so all his gold counts (as today, saving for riding at 40)
    wow.execute("""WowGoldData.plan.wc = { b = 50000, x = 10136, a = 0, s = 0, p = { u = "riding40", n = "Riding (level 40)", g = 900000, s = "riding" } }
                   MONEY = 144739""")
    assert wow.eval("WowGold.GoalInfo().have") == 144739 and wow.eval("WowGold.QuestLog.Riding().have") == 144739


def test_a_sell_line_a_merchant_beats_says_vendor_them(wow):
    """The plan said to post Small Flame Sacs at 9s while the Flips page said a merchant pays 15s for the same 35: the
    client's own vendor price (the ground truth; Forever changed some) now overrides "post them" on the sell line."""
    g = wow.globals()
    wow.execute(CLIENT_PRICES + QUEST_DATA + AH + """
      table.insert(WowGoldData.plan.sell, { i = 2589, n = "Linen Cloth", q = 40, p = 14, w = "Post them." })   -- 14c, 13c at a merchant
      table.insert(WowGoldData.plan.sell, { i = 6359, n = "Wildvine", q = 12, p = 80, w = "Post them." })      -- 80c, 40c at a merchant
      table.insert(WowGoldData.plan.sell, { i = 3355, n = "Wild Steelbloom", q = 5, p = 900 })                 -- the client hasn't said
    """)
    login(wow)
    g.SlashCmdList["GOBLINLEDGER"]("quests")
    rows = _list(wow.eval("LEDGER()"))
    sac = next(r for r in rows if r.startswith("Item 4375 x30"))
    assert sac == ("Item 4375 x30 | A merchant pays 15s each, more than the auction house after its cut: sell them to a merchant."
                   " Forecast peak is now; sell in chunks so you don't flood the book. | merchant 15s")
    linen = next(r for r in rows if r.startswith("Item 2589 x40"))
    assert "as much as the auction house after its cut" in linen and linen.endswith("| merchant 13c")   # 14c less 5% is 13c
    assert next(r for r in rows if r.startswith("Item 6359 x12")).endswith("| 80c each")
    assert next(r for r in rows if "x5" in r and "3355" in r or "Steelbloom" in r).endswith("| 9s each")
    g.FIRE("AUCTION_HOUSE_SHOW")
    panel = _list(wow.eval("PANEL()"))
    assert "Item 4375 x30 | a merchant pays 15s: vendor them | 9s | [Search]" in panel
    assert "Item 6359 x12 | 80c | [Search]" in panel


def test_wager_page_numbers_first_sections_sorting_and_decisions(wow):
    g = wow.globals()
    wow.execute(QUEST_DATA)
    login(wow)
    wow.execute("WowGold.UI().collapsed.w_watch = false")   # Watching opens folded; open it to read it
    g.SlashCmdList["GOBLINLEDGER"]("wagers")
    rows = _list(wow.eval("LEDGER()"))
    assert rows[0].startswith("Odds check: too early (3 of 20 wagers graded so far).")
    assert rows[1] == "## Wagers to place | 2"
    pb = next(r for r in rows if "Peacebloom" in r)
    assert pb.startswith("trust 44 · 62% · +45s / bad week -35s · expected +12s | Peacebloom x20  buy max 12s, sell 15s by ")
    assert "not on offer now (35%)" in pb and pb.endswith("[Place] [Skip]")
    dream = next(r for r in rows if "Dreamfoil" in r)
    assert "bad week no loss" in dream and dream.endswith("| Skipped")        # zero says so; skipped in Discord
    ore = next(r for r in rows if "Iron Ore" in r)
    assert "odds untested past 5 days" in ore and "untested" not in pb   # 40 days out: past what the backtest graded
    assert "## Long shots | 1" in rows and "## Watching | 1" in rows and any("Arthas' Tears" in r and r.endswith("watching") for r in rows)
    meta = wow.eval("WowGold.QuestLog.meta.strip")
    # the Dreamfoil card was skipped in Discord: it stays listed and stakes nothing (the dashboard's "Staked on today's
    # cards" leaves it out too; rehearsal of Dec 6: "4 staked for 1g 88s" in the game over 1g 36s on the dashboard)
    assert PLAIN(wow, meta) == "2 staked for 2g 55s · expected +13s · 2 to decide"
    # sort by chance, then trust
    assert PLAIN(wow, wow.eval("GoblinLedgerQuestLog.sort.text_value")) == "Sort: expected gold"
    wow.execute("GoblinLedgerQuestLog.sort.scripts.OnClick(GoblinLedgerQuestLog.sort)")
    assert wow.eval("WowGoldDB.ui.sort.wagers") == "ph"
    # place, undo, skip; a skip takes it off Auctionator's list at once
    wow.execute(CLIENT_PRICES)
    g.FIRE("AUCTION_HOUSE_SHOW")
    assert any(t.startswith("Peacebloom;") for t in _list(wow.eval('AUC.lists["Goblin Ledger buys"]')))
    assert wow.eval('CLICK("place", "swing:2447:2026-11-28")')
    dec = _list(wow.eval("WowGoldDB.decisions"))
    assert len(dec) == 1 and dec[0]["kind"] == "wager" and dec[0]["action"] == "place" and dec[0]["by"] == "Ada"
    assert "Saved. /reload sends it now" in wow.eval("GoblinLedgerQuestLog.status.text_value")
    assert wow.eval("GoblinLedgerQuestLog.send.shown")
    assert any("Peacebloom" in r and r.endswith("Placed | [Undo]") for r in _list(wow.eval("LEDGER()")))
    assert wow.eval('CLICK("undo", "swing:2447:2026-11-28")')
    assert not _list(wow.eval("WowGoldDB.decisions"))
    assert wow.eval('CLICK("skip", "swing:2447:2026-11-28")')
    assert not any(t.startswith("Peacebloom;") for t in _list(wow.eval('AUC.lists["Goblin Ledger buys"]')))
    wow.execute("GoblinLedgerQuestLog.send.scripts.OnClick(GoblinLedgerQuestLog.send)")
    assert wow.eval("RELOADS") == 1


def test_scout_and_arena_decisions_and_the_round_trip(wow):
    g = wow.globals()
    wow.execute(QUEST_DATA)
    login(wow)
    g.SlashCmdList["WOWGOLD"]("scout")
    assert wow.eval('CLICK("accept", "R20261128-0042-01")')
    g.SlashCmdList["GOBLINLEDGER"]("arena")
    rows = _list(wow.eval("LEDGER()"))
    assert any("edge +2.40" in r for r in rows) and any("next scout report" in r for r in rows)
    assert PLAIN(wow, wow.eval("WowGold.QuestLog.meta.strip")) == "Season 2 · the murloc line 1.70: beat it or it's luck"
    assert wow.eval('CLICK("accept", "R20261128-0042-02")')  # Hire
    assert any(r.endswith("Hired | [Undo]") for r in _list(wow.eval("LEDGER()")))
    dec = _list(wow.eval("WowGoldDB.decisions"))
    assert [(d["kind"], d["target"], d["action"]) for d in dec] == [
        ("research", "R20261128-0042-01", "accept"), ("research", "R20261128-0042-02", "accept")]
    assert len({d["uid"] for d in dec}) == 2
    # a decision from an earlier session can't be undone here (it's already been sent)
    wow.execute("WowGoldDB.decisions[1].uid = 'addon:Ada:1:99'")
    g.SlashCmdList["GOBLINLEDGER"]("scout")
    assert not wow.eval('CLICK("undo", "R20261128-0042-01")')
    assert any(r.endswith("Accepted (sent)") for r in _list(wow.eval("LEDGER()")))
    # once the toolkit lists a decision as processed and it's a day old, the client forgets it
    wow.execute("WowGoldDB.decisions[1].at = T - 2 * 86400")
    assert wow.eval("WowGold:PruneDecisions({ ['addon:Ada:1:99'] = true })") == 1
    text = "WowGoldDB = " + to_lua(_to_py(g.WowGoldDB))
    parsed = parse_savedvariables(text)["WowGoldDB"]
    assert [d["target"] for d in parsed["decisions"]] == ["R20261128-0042-02"]
    # after a /reload: one line about decisions on their way, no summary
    wow.execute("PRINTED = ''")
    g.FIRE("PLAYER_LOGIN")
    g.FIRE("PLAYER_ENTERING_WORLD", False, True)
    assert (g.PRINTED or "").strip() == "|cffc9a227Goblin Ledger|r 1 decision saved for the toolkit: the Mac sync uploads it within a minute or two."


def test_no_text_is_cut_off_and_long_lists_scroll(wow):
    """Every shown string fits its width (wrapping where needed), in the ledger and the narrow auction house panel; a
    long page only builds the rows that fit and scrolls by whole rows."""
    g = wow.globals()
    wow.execute(QUEST_DATA + """
      local long = "Forecast peak 12s 2c around Dec 22, driven by Winter Veil (winter veil cooking). Forever hasn't confirmed Winter Veil yet."
      WowGoldData.plan.sell = {}
      for i = 1, 60 do table.insert(WowGoldData.plan.sell, { i = 5000 + i, n = "Very Long Item Name Number " .. i, q = 10 + i, p = 12345 + i, w = long }) end
      function FITS(fs, bad)
        if fs.shown and fs.text_value and fs.text_value ~= "" and (fs.w or 0) > 0 then
          local lines = fs.wrapLines or 1
          if fs:GetStringWidth() > fs.w * lines then table.insert(bad, PLAIN(fs.text_value) .. " @" .. fs.w .. "x" .. lines) end
        end
      end
      function CUT(list, extra)
        local bad = {}
        for _, r in ipairs(list:Visible()) do
          for _, fs in ipairs({ r.text, r.sub, r.right }) do FITS(fs, bad) end
        end
        for _, fs in ipairs(extra or {}) do FITS(fs, bad) end
        return bad
      end
    """)
    login(wow)
    g.SlashCmdList["GOBLINLEDGER"]("quests")
    lst = wow.eval("WowGold.QuestLog.list")
    for tab in ("quests", "wagers", "flips", "bags", "arena", "scout"):
        g.SlashCmdList["GOBLINLEDGER"](tab)
        header = "{ GoblinLedgerQuestLog.strip, GoblinLedgerQuestLog.chest, GoblinLedgerQuestLog.headline }"
        assert _list(wow.eval(f"CUT(WowGold.QuestLog.list, {header})")) == [], tab
    g.SlashCmdList["GOBLINLEDGER"]("quests")
    n_rows = len(_list(wow.eval('WowGold.QuestLog:Lines("quests")')))
    assert n_rows > 60 and wow.eval("#WowGold.QuestLog.list.pool") < 20 and lst.scroll.shown
    first = _list(wow.eval("LEDGER()"))[0]
    lst.frame.scripts.OnMouseWheel(lst.frame, -1)
    assert lst.first == 4 and _list(wow.eval("LEDGER()"))[0] != first
    lst.scroll.SetValue(lst.scroll, 9999)
    assert lst.first == lst.MaxFirst(lst) and _list(wow.eval("LEDGER()"))[-1].startswith("## Alerts")
    # the narrow panel wraps instead of cutting
    wow.execute(CLIENT_PRICES + "AuctionHouseFrame = CreateFrame('Frame', 'AuctionHouseFrame', UIParent); AuctionHouseFrame.rect = { 16, 258, 800, 538 }; AuctionHouseFrame:SetSize(800, 538)")
    g.FIRE("AUCTION_HOUSE_SHOW")
    assert _list(wow.eval("CUT(WowGold.AHPanel.list, { GoblinLedgerAHPanel.chest })")) == []
    # buying spends the War Chest: the longer line still fits
    wow.execute("WowGoldDB.log = { { e = 'buy', item = 2447, total = 22000, t = T } }; WowGold.AHPanel:Refresh()")
    assert _list(wow.eval("CUT(WowGold.AHPanel.list, { GoblinLedgerAHPanel.chest })")) == []
    # the long warnings fit too: old data, a sell line a merchant beats, riding with the gold in hand
    wow.execute("""
      WowGoldData.dataAsOf = T - 3 * 86400; WowGoldData.generated = T - 3 * 86400
      table.insert(WowGoldData.plan.sell, 1, { i = 4375, n = "Small Flame Sac", q = 30, p = 900, w = "Post them." })
      WowGoldData.plan.n10 = { m = 10, steps = {}, riding = { g = 100000, h = 990000 } }
      WowGold.AHPanel:Refresh()
    """)
    assert _list(wow.eval("PANEL()"))[0].startswith("Prices are 3d old")
    assert _list(wow.eval("CUT(WowGold.AHPanel.list, { GoblinLedgerAHPanel.chest })")) == []
    g.SlashCmdList["GOBLINLEDGER"]("quests")
    lst.scroll.SetValue(lst.scroll, 0)
    rows = _list(wow.eval("LEDGER()"))
    assert rows[0].startswith("This plan is 3d old") and rows[2].startswith("Riding: ")
    assert _list(wow.eval("CUT(WowGold.QuestLog.list, { GoblinLedgerQuestLog.strip, GoblinLedgerQuestLog.age })")) == []


def test_empty_pages_say_what_to_expect(wow):
    g = wow.globals()
    wow.execute("WowGoldData = { dataAsOf = 0, plan = {} }")
    login(wow)
    expect = {"quests": "No quests right now", "wagers": "No wagers today", "flips": "Auctionator isn't loaded",
              "bags": "Item ", "arena": "hasn't reported yet", "scout": "No scout report findings"}
    for tab, words in expect.items():
        g.SlashCmdList["GOBLINLEDGER"](tab)
        rows = _list(wow.eval("LEDGER()"))
        if tab == "bags":   # the bags were scanned at login: they show even with no data file
            assert any("35 / " in r for r in rows), rows
            continue
        assert len(rows) == 1 and rows[0].startswith("(empty) ") and words in rows[0], (tab, rows)
    lines = [PLAIN(wow, l) for l in _list(wow.eval("WowGold.SummaryLines()"))]
    assert lines == ["Nothing to do today. No data yet: is the Mac sync running? /gl"]


def test_bags_page_values_what_every_character_holds(wow):
    g = wow.globals()
    wow.execute(CLIENT_PRICES + """
      WowGoldData = { dataAsOf = T, plan = { sell = { { i = 6359, n = "Firefin Snapper", q = 12, p = 45, w = "peak" } } },
        prices = { [4375] = { m = 1000 }, [6359] = { m = 45 } } }
      WowGoldDB = { chars = { ["Glas-Normal"] = { name = "Glas", money = 50000, bags = { items = { [4375] = 5 } }, bank = { items = { [2589] = 20 } } } } }
    """)
    login(wow)
    g.SlashCmdList["GOBLINLEDGER"]("bags")
    rows = _list(wow.eval("LEDGER()"))
    # a merchant pays more than the market for 4375 (15s vs 10s) and 2589 (13c vs Auctionator's 8c): vendor them
    assert rows[0].startswith("Item 4375  vendor it | 40 / 10s / 4g"), rows
    assert any(r.startswith("Item 6359  sell | 12 / 45c / 5s 40c") for r in rows)
    assert any(r.startswith("Item 2589  vendor it | 20 / 8c / 1s 60c") for r in rows)  # Auctionator's price when we track none
    strip = PLAIN(wow, wow.eval("WowGold.QuestLog.meta.strip"))
    assert strip == "3 kinds on Ada, Glas · ~4g 7s at market · 6g 7s at a merchant", strip
    hdr = wow.eval("GoblinLedgerQuestLog.cols")
    assert hdr.shown and [c.text_value for c in _arr(hdr.cols)] == ["Count", "Each", "Total"]
    wow.execute("GoblinLedgerQuestLog.sort.scripts.OnClick(GoblinLedgerQuestLog.sort)")   # by count
    assert [r.split(" | ")[1].split(" / ")[0] for r in _list(wow.eval("LEDGER()"))] == ["40", "20", "12"]
    wow.execute("GoblinLedgerQuestLog.sort.scripts.OnClick(GoblinLedgerQuestLog.sort)")   # by name
    assert PLAIN(wow, wow.eval("GoblinLedgerQuestLog.sort.text_value")) == "Sort: name"
    assert [r.split("  ")[0] for r in _list(wow.eval("LEDGER()"))] == ["Item 2589", "Item 4375", "Item 6359"]


def test_bags_page_values_at_the_lowest_listing_like_the_dashboard(wow):
    """The dashboard's Bags page values what he holds at the lowest listing (what posting today fetches); the addon's
    Bags tab still used the typical price, so his 80 Small Eggs read 2s 64c each in game and 1s 50c on the dashboard."""
    g = wow.globals()
    wow.execute(CLIENT_PRICES + """
      WowGoldData = { dataAsOf = T, plan = { hold = { { i = 6889, n = "Small Egg", q = 80, w = "Your wager" } } },
        prices = { [6889] = { m = 264, n = 150 }, [15997] = { m = 45, n = 30 }, [6359] = { m = 45, n = 60 } } }
      WowGoldDB = { chars = { ["Glas-Normal"] = { name = "Glas", money = 50000,
        bags = { items = { [6889] = 80, [6359] = 2 } }, mail = { items = { [15997] = 500 } } } } }
    """)
    login(wow)
    g.SlashCmdList["GOBLINLEDGER"]("bags")
    rows = _list(wow.eval("LEDGER()"))
    assert "item 15997 | 500 / 30c / 1g 50s" in rows, rows        # (the mock client has no names for them)
    assert "item 6889  hold | 80 / 1s 50c / 1g 20s" in rows, rows
    # a lowest listing above the typical price: the typical price (the bags scan at login adds the mock's 12)
    assert "Item 6359 | 14 / 45c / 6s 30c" in rows, rows


# --------------------------------------------------------------------------- the auction house panel
AH = """
  AuctionHouseFrame = CreateFrame("Frame", "AuctionHouseFrame", UIParent)
  AuctionHouseFrame.rect = { 16, 258, 800, 538 }
  AuctionHouseFrame:SetSize(800, 538)
"""


def GoblinLedgerAHPanel_tab(wow):
    return (PLAIN(wow, wow.eval("GoblinLedgerAHPanel.tabBuy.text_value")), PLAIN(wow, wow.eval("GoblinLedgerAHPanel.tabFlips.text_value")))


def test_auction_house_panel_docks_and_lists_buys_flips_and_sells(wow):
    g = wow.globals()
    wow.execute(CLIENT_PRICES + QUEST_DATA + AH + """
      WowGoldData.flips = { { i = 2589, n = "Linen Cloth", v = 13, b = 11, u = 40, p = 200 } }
    """)
    login(wow)
    g.FIRE("AUCTION_HOUSE_SHOW")
    f = wow.eval("GoblinLedgerAHPanel")
    assert f.shown and f.template == "DefaultPanelTemplate" and f.side == "right"
    pt = f.points[1]
    assert pt[1] == "TOPLEFT" and wow.eval("GoblinLedgerAHPanel.points[1][2] == AuctionHouseFrame") and pt[3] == "TOPRIGHT" and f.h == 538
    assert PLAIN(wow, wow.eval("GoblinLedgerAHPanel.chest.text_value")) == "War Chest (play money): 4g left"
    rows = _list(wow.eval("PANEL()"))
    # the Buy & sell tab opens first: buys and sells, no flips
    assert wow.eval("WowGold.AHPanel.Tab()") == "buy" and GoblinLedgerAHPanel_tab(wow) == ("Buy & sell", "Flips (2)")
    assert rows[0] == "## Buy today | 2" and rows[1].startswith("Peacebloom x20 | max 12s, sell 15s by ")
    assert rows[1].endswith("[Search]") and any("Iron Ore x3  long shot" in r for r in rows)
    assert "## Sell today | 1" in rows and not any("flip" in r.lower() for r in rows)
    assert wow.eval("GoblinLedgerAHPanel.flips.shown") is False
    # Search buttons look it up in Auctionator; Search all sends the tab's items together
    assert wow.eval('CLICK("search", "Peacebloom")')
    assert _list(wow.eval("AUC.searches")) == ["Peacebloom"]
    wow.execute("GoblinLedgerAHPanel.all.scripts.OnClick(GoblinLedgerAHPanel.all)")
    assert _list(wow.eval("AUC.searches"))[-1] == "Peacebloom|Iron Ore"
    # the Flips tab: the merchant flips and the Search flips button, remembered for the next visit
    wow.execute("GoblinLedgerAHPanel.tabFlips.scripts.OnClick(GoblinLedgerAHPanel.tabFlips)")
    rows = _list(wow.eval("PANEL()"))
    assert wow.eval("WowGold.AHPanel.Tab()") == "flips" and wow.eval("GoblinLedgerAHPanel.tabFlips.disabled")
    assert "## Merchant flips | 2" in rows and any(r.startswith("Item 2589 | AH 8c -> merchant 13c | +5c | [Search]") for r in rows)
    assert not any(r.startswith("## Buy today") or r.startswith("## Sell today") for r in rows)
    assert wow.eval("GoblinLedgerAHPanel.flips.shown") and not wow.eval("GoblinLedgerAHPanel.restock.shown")
    wow.execute("GoblinLedgerAHPanel.all.scripts.OnClick(GoblinLedgerAHPanel.all)")
    assert _list(wow.eval("AUC.searches"))[-1] == "Item 4375|Item 2589"   # flips by gold each
    wow.execute("GoblinLedgerAHPanel.tabBuy.scripts.OnClick(GoblinLedgerAHPanel.tabBuy)")
    # buying today's buys spends the War Chest live (from the log), and the panel says so
    wow.execute("C_AuctionHouse.StartCommoditiesPurchase(2447, 20)")
    g.FIRE("COMMODITY_PRICE_UPDATED", 1100, 22000)
    wow.execute("C_AuctionHouse.ConfirmCommoditiesPurchase(2447, 20)")
    g.FIRE("COMMODITY_PURCHASE_SUCCEEDED")
    assert PLAIN(wow, wow.eval("GoblinLedgerAHPanel.chest.text_value")) == "War Chest: 1g 80s left, 2g 20s spent"
    # the close button hides it for this visit; /gl panel brings it back; closing the AH hides it
    wow.execute("GoblinLedgerAHPanel.close.scripts.OnClick(GoblinLedgerAHPanel.close)")
    assert not wow.eval("GoblinLedgerAHPanel.shown")
    g.SlashCmdList["GOBLINLEDGER"]("panel")
    assert wow.eval("GoblinLedgerAHPanel.shown")
    g.FIRE("AUCTION_HOUSE_CLOSED")
    assert not wow.eval("GoblinLedgerAHPanel.shown")


def test_auction_house_panel_goes_left_when_the_right_has_no_room_and_knows_the_classic_frame(wow):
    g = wow.globals()
    wow.execute(QUEST_DATA + """
      AuctionFrame = CreateFrame("Frame", "AuctionFrame", UIParent)
      AuctionFrame.rect = { 600, 258, 840, 447 }
      AuctionFrame:SetSize(840, 447)
    """)
    login(wow)
    g.FIRE("AUCTION_HOUSE_SHOW")
    f = wow.eval("GoblinLedgerAHPanel")
    assert f.side == "left" and f.points[1][1] == "TOPRIGHT" and wow.eval("GoblinLedgerAHPanel.points[1][2] == AuctionFrame") and f.h == 447


def test_big_merchant_flip_gets_a_toast_once_per_visit(wow):
    g = wow.globals()
    wow.execute(CLIENT_PRICES + AH + """
      SELL[2589] = 1500
      WowGoldData = { dataAsOf = T, plan = {}, flips = { { i = 2589, n = "Linen Cloth", v = 1500, b = 1300, u = 40, p = 9000 } } }
    """)
    login(wow)
    g.FIRE("AUCTION_HOUSE_SHOW")
    t = wow.eval("GoblinLedgerToast")
    assert t.shown and PLAIN(wow, t.title.text_value) == "Merchant floor: Item 2589"
    assert PLAIN(wow, t.line.text_value) == "AH 8c, a merchant pays 15s: +14s 92c each"
    assert 120 in _list(wow.eval("SOUNDS"))
    wow.execute("RUN_TIMERS()")      # it goes away on its own
    assert not t.shown
    wow.execute("WowGold.AHPanel:Refresh()")   # redrawing the panel (search results, gold) doesn't toast again
    assert not wow.eval("GoblinLedgerToast.shown")
    g.FIRE("AUCTION_HOUSE_CLOSED")
    g.FIRE("AUCTION_HOUSE_SHOW")     # a new visit
    assert wow.eval("GoblinLedgerToast.shown")
    wow.execute("GoblinLedgerAHPanel.close.scripts.OnClick(GoblinLedgerAHPanel.close)")
    wow.execute("GoblinLedgerToast.scripts.OnClick(GoblinLedgerToast, 'LeftButton')")   # the panel's Flips tab, back open
    assert wow.eval("WowGold.AHPanel.Tab()") == "flips" and wow.eval("GoblinLedgerAHPanel.shown")
    assert "## Merchant flips | 2" in _list(wow.eval("PANEL()"))
    # small flips don't toast (the bags' 35 at +50c each is 17s 50c in all)
    wow.execute("SELL[2589] = 13; SELL[4375] = 1250")
    g.FIRE("AUCTION_HOUSE_CLOSED")
    g.FIRE("AUCTION_HOUSE_SHOW")
    assert not wow.eval("GoblinLedgerToast.shown")


FLIPS = """
  SELL[5530] = 125; SELL[4306] = 1500; SELL[6889] = 4
  WowGoldData = { dataAsOf = T, plan = {}, fwc = { mp = 100, m = 0.05 }, fwr = { b = 0, s = 0, p = 0, d = "" },
    fw = { { i = 5530, n = "Blinding Powder", v = 125, r = 0.6, g = 270, k = 3, c = 80 },
           { i = 4306, n = "Silk Cloth", v = 999, r = 0.2, g = 1014, k = 1, c = 900 },     -- the client's 15s wins
           { i = 17202, n = "Snowball", v = 50, r = 0.2, g = 100, k = 1, c = 5 } } }      -- a merchant won't buy it
  AUC.advanced = {}
  Auctionator.API.v1.MultiSearchAdvanced = function(c, terms) table.insert(AUC.advanced, terms) end
  SOLD_SLOTS = {}
  C_Container.UseContainerItem = function(bag, slot)
    table.insert(SOLD_SLOTS, bag .. ":" .. slot); table.remove(BAGS[bag], slot)
  end
  RESULTS = { [5530] = { { unitPrice = 90, quantity = 3 }, { unitPrice = 118, quantity = 2 }, { unitPrice = 119, quantity = 9 } } }
  C_AuctionHouse.GetNumCommoditySearchResults = function(id) return RESULTS[id] and #RESULTS[id] or 0 end
  C_AuctionHouse.GetCommoditySearchResultInfo = function(id, i) return RESULTS[id][i] end
  MerchantFrame = CreateFrame("Frame", "MerchantFrame", UIParent); MerchantFrame:Hide()
"""
MY_BAGS = """BAGS[1] = { {itemID = 5530, stackCount = 12, hyperlink = "x"}, {itemID = 5530, stackCount = 5, hyperlink = "x"},
                       {itemID = 6889, stackCount = 80, hyperlink = "x"} }"""


def test_search_flips_looks_up_the_watch_list_capped_at_the_merchant_price(wow):
    """One click on the panel's tall button: every watch item in one Auctionator search, each capped at the client's
    merchant price less 5%, so whatever shows is a flip. The commodity results say how many to buy."""
    g = wow.globals()
    wow.execute(CLIENT_PRICES + AH + FLIPS)
    login(wow)
    g.FIRE("AUCTION_HOUSE_SHOW")
    wow.execute("WowGold.AHPanel:SetTab('flips')")
    b = wow.eval("GoblinLedgerAHPanel.flips")
    assert PLAIN(wow, b.text_value) == "Search flips: 2 items" and not b.disabled and b.h == 36
    assert _list(wow.eval("AUC.advanced")) == []                       # nothing searched until you click
    wow.execute("GoblinLedgerAHPanel.flips.scripts.OnClick(GoblinLedgerAHPanel.flips)")
    terms = _to_py(wow.eval("AUC.advanced"))[0]
    assert terms == [{"searchString": "Item 5530", "isExact": True, "maxPrice": 118},
                     {"searchString": "Item 4306", "isExact": True, "maxPrice": 1425}]
    assert PLAIN(wow, wow.eval("GoblinLedgerAHPanel.status.text_value")).startswith("Searching 2 watch items in Auctionator")
    g.FIRE("COMMODITY_SEARCH_RESULTS_UPDATED", 5530)
    assert PLAIN(wow, wow.eval("GoblinLedgerAHPanel.status.text_value")) == "Item 5530: 5 under 1s 18c. Buy 5."
    # an empty watch list: the button says so and stays off
    wow.execute("WowGoldData.fw = {}; WowGold.AHPanel:Refresh()")
    assert PLAIN(wow, b.text_value) == "Search flips: none to watch yet" and b.disabled


def test_flip_lots_are_sold_with_one_click_and_nothing_else_is(wow):
    """A purchase under the merchant price becomes a flip lot (and its log row says flip). At a merchant the Sell
    flips button sells those stacks on your click only: never on opening the merchant, never your own stock."""
    g = wow.globals()
    wow.execute(CLIENT_PRICES + AH + FLIPS)
    login(wow)
    # bought 5 Blinding Powder at 90c (a flip) and 80 Small Eggs at 1s 85c (a wager: above the 4c merchant price)
    for item, qty, unit in ((5530, 5, 90), (6889, 80, 185)):
        wow.execute(f"C_AuctionHouse.StartCommoditiesPurchase({item}, {qty})")
        g.FIRE("COMMODITY_PRICE_UPDATED", unit, unit * qty)
        wow.execute(f"C_AuctionHouse.ConfirmCommoditiesPurchase({item}, {qty})")
        g.FIRE("COMMODITY_PURCHASE_SUCCEEDED")
    buys = [e for e in _list(wow.eval("WowGoldDB.log")) if e["e"] == "buy"]
    assert [(e["item"], e.get("flip"), e.get("vendor")) for e in buys] == [(5530, True, 125), (6889, None, None)]
    assert _to_py(wow.eval("WowGoldDB.flipLots"))[5530]["q"] == 5
    # the trial in plain words: what the toolkit counted, and what still waits for a merchant
    assert wow.eval("WowGold.Flips.TrialText()") == "5 wait in your bags for any merchant (Sell flips)."
    wow.execute("WowGoldData.fwr = { b = 11, s = 0, p = 0 }")
    assert wow.eval("WowGold.Flips.TrialText()") == "Flip trial: 11 bought, none sold yet. 5 wait in your bags for any merchant (Sell flips)."
    wow.execute("WowGoldData.fwr = { b = 11, s = 6, p = 420 }")
    assert PLAIN(wow, wow.eval("WowGold.Flips.TrialText()")).startswith("Flip trial: +4s 20c from 6 sold. 5 wait")
    wow.execute("WowGoldData.fwr = nil")
    # the mail brought them: one stack of 5; your own 12 in another slot stay (bigger than the lot)
    wow.execute(MY_BAGS)
    wow.execute("MerchantFrame:Show()")
    g.FIRE("MERCHANT_SHOW")
    btn = wow.eval("WowGold.Flips.ButtonFrame()")
    assert btn.shown and PLAIN(wow, btn.text_value) == "Sell flips: 5 for +1s 75c"
    assert _list(wow.eval("SOLD_SLOTS")) == []                        # opening the merchant sells nothing
    wow.execute("WowGold.Flips.ButtonFrame().scripts.OnClick(WowGold.Flips.ButtonFrame())")
    assert _list(wow.eval("SOLD_SLOTS")) == ["1:2"]                   # only the lot's stack
    sold = [e for e in _list(wow.eval("WowGoldDB.log")) if e["e"] == "flip_sold"]
    assert [(e["item"], e["qty"], e["vendor"], e["cost"]) for e in sold] == [(5530, 5, 125, 450)]
    assert _to_py(wow.eval("WowGoldDB.flipLots")) in ({}, [], None)
    assert not btn.shown and "Sold 5 flips to the merchant: about +1s 75c." in (g.PRINTED or "")
    wow.execute("WowGold.Flips.ButtonFrame().scripts.OnClick(WowGold.Flips.ButtonFrame())")   # again: nothing left
    assert _list(wow.eval("SOLD_SLOTS")) == ["1:2"]
    # away from a merchant nothing sells
    wow.execute("WowGold.Flips.Lots()[5530] = { q = 12, c = 1000 }; MerchantFrame:Hide()")
    g.FIRE("MERCHANT_CLOSED")
    assert wow.eval("WowGold.Flips.Sell()") == (0, 0) and _list(wow.eval("SOLD_SLOTS")) == ["1:2"]


def test_paused_war_chest_offers_no_wagers_but_keeps_the_cards(wow):
    """The owner paused the War Chest until riding: every card shows as watching, nothing to buy or decide, and every
    surface says the War Chest opens after riding while the training dummy keeps learning."""
    g = wow.globals()
    wow.execute(CLIENT_PRICES + QUEST_DATA + AH + """
      WowGoldData.plan.wc = { b = 50000, x = 0, a = 0, p = { u = "riding40", n = "Apprentice riding + first mount (level 40)", g = 900000, s = "riding" } }
    """)
    login(wow)
    wow.execute("WowGold.UI().collapsed.w_watch = false")   # Watching opens folded; open it to read it
    assert _list(wow.eval("WowGold.BuyList()")) == [] and wow.eval('WowGold.QuestLog.Badge("wagers")') == 0
    g.SlashCmdList["GOBLINLEDGER"]("wagers")
    rows = _list(wow.eval("LEDGER()"))
    assert rows[0] == "War Chest opens after riding; the training dummy keeps learning."
    assert not any("[Place]" in r for r in rows) and any("Peacebloom" in r and r.endswith("watching") for r in rows)
    assert not wow.eval('CLICK("place", "swing:2447:2026-11-28")')
    assert PLAIN(wow, wow.eval("GoblinLedgerQuestLog.chest.text_value")) == "War Chest opens after riding"
    assert PLAIN(wow, wow.eval("WowGold.QuestLog.meta.strip")) == "4 cards on the training dummy · nothing staked: the War Chest is waiting"
    quests = [W_PLAIN(wow, r) for r in _arr(wow.eval('WowGold.QuestLog:Lines("quests")'))]
    assert "Wagers: War Chest opens after riding; the training dummy keeps learning." in quests
    assert not any(q.startswith("## Wagers to place") or q.startswith("## Long shots") for q in quests)
    assert not any("decide" in PLAIN(wow, l) for l in _list(wow.eval("WowGold.SummaryLines()")))
    g.FIRE("AUCTION_HOUSE_SHOW")
    # the panel says it once, above its tabs, not again in the list
    assert not any("War Chest" in r for r in _list(wow.eval("PANEL()")))
    assert PLAIN(wow, wow.eval("GoblinLedgerAHPanel.chest.text_value")) == "War Chest opens after riding"
    assert wow.eval('AUC.lists["Goblin Ledger buys"]') is None   # nothing went into Auctionator's list


def test_your_own_wagers_lead_the_wagers_page_with_what_you_paid(wow):
    """Nov 28: he had bought 80 Small Eggs and 500 Thorium Shells for two cards he placed, and the Wagers page showed
    neither: only today's re-issued egg card marked "Placed" beside numbers he never clicked."""
    g = wow.globals()
    wow.execute(CLIENT_PRICES + QUEST_DATA + AH + """
      WowGoldData.plan.wc = { b = 50000, x = 37846, a = 0, p = { u = "riding40", n = "Apprentice riding + first mount (level 40)", g = 900000, s = "riding" } }
      WowGoldData.plan.hold = { { i = 6889, n = "Small Egg", q = 80, w = "Your wager (80, paid 1s 86c each): hold for 4s 50c by Dec 23, today's estimate (55%)." } }
      WowGoldData.mine = {
        { i = 15997, n = "Thorium Shells", q = 500, qb = 500, c = 23000, o = 1, tm = "p", now = 42, g = -3050, be = 49, t = 88,
          by = 1796731200, ph = 0.443, im = 500, mb = 1798372800 },
        { i = 6889, n = "Small Egg", q = 80, qb = 80, c = 14846, o = 1, tm = "p", now = 254, g = 4458, be = 196, t = 1066,
          by = 1797940800, ph = 0.154 },
        { i = 3173, n = "Bear Meat", q = 0, qb = 40, c = 400, o = 0, tm = "l", sq = 30, sn = 510, rz = 210, un = 10 } }
      table.insert(WowGoldData.wagers, { id = "event:6889:2026-11-29", k = "event", i = 6889, n = "Small Egg", q = 0, e = 259,
        t = 917, by = 1797508800, ph = 0.168, up = 612, dn = -85, ev = 173, tr = 40, dc = "place", hq = 80, hc = 14846 })
    """)
    login(wow)
    wow.execute("WowGold.UI().collapsed.w_watch = false")   # Watching opens folded; open it to read it
    g.SlashCmdList["GOBLINLEDGER"]("wagers")
    rows = _list(wow.eval("LEDGER()"))
    assert rows[0] == "## Your wagers | 2"
    # paid to the copper (the mail's Amount Paid), the gain at today's lowest listing, the card as he placed it
    assert rows[1] == ("Thorium Shells x500  paid 2g 30s | lowest 42c · break even 49c · you placed 44% of 88c by Dec 8"
                       " · in the mail until Dec 27 | -30s 50c now")
    assert rows[2] == "Small Egg x80  paid 1g 48s 46c | lowest 2s 54c · break even 1s 96c · you placed 15% of 10s 66c by Dec 22 | +44s 58c now"
    assert rows[3] == "## Settled | 1"
    assert rows[4] == "Bear Meat x40  settled | paid 4s · sold 30 for 5s 10c after the cut · 10 left your bags unsold | +2s 10c"
    # the plan's advice and the mail's deadline are a hover away
    tip = [PLAIN(wow, t) for t in _list(wow.eval('ROW(WowGold.QuestLog.list, "Small Egg x80").data.detail'))]
    assert tip[0].startswith("Your wager (80, paid 1s 86c each): hold for 4s 50c by Dec 23")
    assert "Paid 1g 48s 46c for 80 (1s 86c each): the Amount Paid on its auction mail." in tip
    shells = [PLAIN(wow, t) for t in _list(wow.eval('ROW(WowGold.QuestLog.list, "Thorium Shells x500").data.detail'))]
    assert any(t.startswith("500 are in your mail. An auction's mail is deleted when it runs out (Dec 27)") for t in shells)
    # today's card for the eggs is an estimate for what he holds: no "Placed", no buttons, not on the buy list
    egg = next(r for r in rows if r.startswith("trust 40"))
    assert "Small Egg  today's estimate: 9s 17c by Dec 17" in egg and egg.endswith("| yours x80") and "Placed" not in egg
    assert PLAIN(wow, wow.eval("WowGold.QuestLog.meta.strip")) == "2 of yours open: 3g 78s 46c in, +14s 8c now · 5 cards on the training dummy"
    # with no cards at all his wagers still show
    wow.execute("WowGoldData.wagers = {}; WowGold.QuestLog:Render(true)")
    rows = _list(wow.eval("LEDGER()"))
    assert rows[0] == "## Your wagers | 2" and not any(r.startswith("(empty)") for r in rows)


def test_purchases_for_the_same_card_are_one_wager(wow):
    """Dec 2: twelve Craftsman's Writs bought one at a time filled the Wagers page with twelve identical lines."""
    g = wow.globals()
    lots = ",".join(f"{{ i = 264078, n = \"Craftsman's Writ\", q = 1, qb = 1, c = {c}, o = 1, tm = \"l\", now = 447,"
                    f" g = {425 - c}, be = {be}, t = 23750, by = 1796385600, im = 1, mb = 1798718400 }}"
                    for c, be in ((348, 367), (348, 367), (233, 246)))
    wow.execute(CLIENT_PRICES + QUEST_DATA + AH + f"""
      WowGoldData.mine = {{ {lots},
        {{ i = 6889, n = "Small Egg", q = 80, qb = 80, c = 14846, o = 1, tm = "p", now = 254, g = 4458, be = 196, t = 1066 }} }}
    """)
    login(wow)
    g.SlashCmdList["GOBLINLEDGER"]("wagers")
    rows = _list(wow.eval("LEDGER()"))
    assert rows[0] == "## Your wagers | 2"
    assert rows[1] == ("Craftsman's Writ x3  paid 9s 29c | lowest 4s 47c · break even 3s 27c · target 2g 37s by Dec 4"
                       " · in the mail until Dec 31 | +3s 46c now")
    assert rows[2].startswith("Small Egg x80  paid 1g 48s 46c | lowest 2s 54c · break even 1s 96c · you placed 10s 66c")
    tip = [PLAIN(wow, t) for t in _list(wow.eval('ROW(WowGold.QuestLog.list, "Writ x3").data.detail'))]
    assert "Paid 9s 29c for 3 in 3 purchases (2s 33c to 3s 48c each): the Amount Paid on their auction mails." in tip
    assert any(t.startswith("The target is the card's for this item when you bought it") for t in tip)
    assert any(t.startswith("3 are in your mail.") for t in tip)
    assert PLAIN(wow, wow.eval("WowGold.QuestLog.meta.strip")).startswith("2 of yours open: 1g 57s 75c in, +48s 4c now")


def test_a_card_you_hold_is_never_offered_again(wow):
    g = wow.globals()
    wow.execute(CLIENT_PRICES + QUEST_DATA + AH + """
      WowGoldData.wagers[1].hq = 20; WowGoldData.wagers[1].hc = 24000
    """)
    login(wow)
    assert not any(b["i"] == 2447 for b in _list(wow.eval("WowGold.BuyList()")))
    g.SlashCmdList["GOBLINLEDGER"]("wagers")
    pb = next(r for r in _list(wow.eval("LEDGER()")) if "Peacebloom" in r)
    assert pb.endswith("| yours x20") and "[Place]" not in pb


def test_placing_a_wager_keeps_the_numbers_its_card_showed(wow):
    """Cards are re-issued with new numbers every run: the click records the ones he agreed to."""
    g = wow.globals()
    wow.execute(CLIENT_PRICES + QUEST_DATA)
    login(wow)
    g.SlashCmdList["GOBLINLEDGER"]("wagers")
    assert wow.eval('CLICK("place", "swing:2447:2026-11-28")')
    d = _list(wow.eval("WowGoldDB.decisions"))[0]
    t = wow.eval("T")
    assert d["terms"] == {"e": 1200, "t": 1500, "by": t + 6 * 86400, "ph": 0.62, "q": 20}
    assert wow.eval('CLICK("undo", "swing:2447:2026-11-28")') and wow.eval('CLICK("skip", "swing:2447:2026-11-28")')
    assert "terms" not in _list(wow.eval("WowGoldDB.decisions"))[0]          # a skip has no terms to keep
    # junk is never stored
    wow.execute('WowGold:Decide("wager", "x:1:2026-11-28", "place", { e = "12", t = 5, by = {}, ph = 0.5 })')
    assert _list(wow.eval("WowGoldDB.decisions"))[-1]["terms"] == {"t": 5, "ph": 0.5}
    wow.execute('WowGold:Decide("wager", "x:2:2026-11-28", "place", { e = 12 })')
    assert "terms" not in _list(wow.eval("WowGoldDB.decisions"))[-1]


def test_the_mail_scan_notes_when_each_items_mail_runs_out(wow):
    g = wow.globals()
    wow.execute("""
      MAIL = {
        { sender = "Orgrimmar Auction House", subject = "Auction won: Small Egg (80)", money = 0, daysLeft = 29.4, hasItem = true,
          items = { { id = 6889, count = 80, name = "Small Egg" } }, invoice = { "buyer", "Small Egg", nil, 0, 14846, 0, 0, 0, 0, 0, 80, true } },
        { sender = "Glas", subject = "eggs", money = 0, daysLeft = 3.5, hasItem = true,
          items = { { id = 6889, count = 5, name = "Small Egg" }, { id = 2589, count = 20, name = "Linen Cloth" } }, invoice = {} } }
    """)
    g.FIRE("ADDON_LOADED", "WowGold")
    g.FIRE("PLAYER_LOGIN")
    g.FIRE("MAIL_SHOW")
    mail = _to_py(wow.eval("WowGoldDB.chars")) 
    mail = next(iter(mail.values()))["mail"]
    t = wow.eval("T")
    assert mail["items"] == {6889: 85, 2589: 20}
    # the earliest of the mails that hold it
    assert mail["expires"] == {6889: t + int(3.5 * 86400), 2589: t + int(3.5 * 86400)}


def test_bargains_sit_next_to_the_merchant_flips(wow):
    g = wow.globals()
    wow.execute(CLIENT_PRICES + QUEST_DATA + AH + """
      local old = Auctionator.API.v1.GetAuctionPriceByItemID
      Auctionator.API.v1.GetAuctionPriceByItemID = function(c, id) if id == 2772 then return 480 end; return old(c, id) end
      WowGoldData.plan.bg = {
        { i = 2772, n = "Iron Ore", u = 12, b = 500, us = 1100, pe = 560, p = 6720, at = T - 7200 },
        { i = 3575, n = "Iron Bar", u = 2, b = 900, us = 1800, pe = 800, p = 1600 } }
      WowGoldData.wagers = {}
      SELL[4375] = 1250   -- no merchant flip in the bags today
    """)
    login(wow)
    g.FIRE("AUCTION_HOUSE_SHOW")
    wow.execute("WowGold.AHPanel:SetTab('flips')")
    rows = _list(wow.eval("PANEL()"))
    i = rows.index("## Bargains: grab now if listed | 2")
    assert rows[i + 1].startswith("Iron Ore x12 | under 5s (usually 11s) · listed now | +5s 60c | [Search]"), rows[i + 1]
    assert rows[i + 2].startswith("Iron Bar x2 | under 9s (usually 18s) | +8s | [Search]")
    assert not any(r.startswith("## Merchant flips") for r in rows)   # 15s vs 12s50c is inside the 10% margin
    # a big bargain Auctionator sees listed under its price gets the toast when no flip does
    t = wow.eval("GoblinLedgerToast")
    assert t.shown and PLAIN(wow, t.title.text_value) == "Bargain: Iron Ore"
    wow.execute("GoblinLedgerAHPanel.all.scripts.OnClick(GoblinLedgerAHPanel.all)")
    assert _list(wow.eval("AUC.searches"))[-1] == "Iron Ore|Iron Bar"
    g.SlashCmdList["GOBLINLEDGER"]("flips")
    page = _list(wow.eval("LEDGER()"))
    assert page[0] == "## Bargains: grab now if listed | 2" and page[-1].startswith("(empty) Nothing under the merchant floor")
    assert "seen 2h ago" in page[1] and "listed now at 4s 80c" in page[1]


# --------------------------------------------------------------------------- minimap, compartment, keys, settings
def test_minimap_button_drags_round_the_edge_and_opens_things(wow):
    g = wow.globals()
    wow.execute(QUEST_DATA)
    login(wow)
    b = wow.eval("GoblinLedgerMinimapButton")
    assert b.shown and wow.eval("GoblinLedgerMinimapButton.parent == Minimap") and b.w == 31
    p = b.points[1]
    assert p[1] == "CENTER" and wow.eval("GoblinLedgerMinimapButton.points[1][2] == Minimap")
    import math
    assert math.hypot(p[4], p[5]) == pytest.approx(75, abs=0.5)    # on the edge (radius 70 + 5)
    # drag: the angle follows the cursor (straight up from the minimap's centre: 90 degrees)
    wow.execute("""
      local b = GoblinLedgerMinimapButton
      b.scripts.OnDragStart(b)
      CURSOR = { 1510, 900 }
      b.scripts.OnUpdate(b)
      b.scripts.OnDragStop(b)
    """)
    assert wow.eval("WowGoldDB.ui.minimap.angle") == pytest.approx(90)
    assert b.scripts.OnUpdate is None
    p = b.points[1]
    assert p[4] == pytest.approx(0, abs=0.01) and p[5] == pytest.approx(75)
    # click toggles the ledger, right-click opens the settings
    b.scripts.OnClick(b, "LeftButton")
    assert wow.eval("GoblinLedgerQuestLog.shown")
    b.scripts.OnClick(b, "LeftButton")
    assert not wow.eval("GoblinLedgerQuestLog.shown")
    b.scripts.OnClick(b, "RightButton")
    assert wow.eval("SETTINGS_OPENED") == 77
    # the tooltip is the day at a glance
    b.scripts.OnEnter(b)
    tip = [PLAIN(wow, l) for l in _list(wow.eval("GameTooltip.lines"))]
    assert tip[0] == "Goblin Ledger" and "Riding (40)=119g 45s / 120g (100%)" in tip and "War Chest=4g free" in tip
    assert "Drag: move this button" in tip
    # hiding it from the settings
    g.SlashCmdList["GOBLINLEDGER"]("minimap")
    assert not b.shown and wow.eval("WowGoldDB.ui.minimap.hide") is True
    # the addon compartment and the key bindings call the same things
    g.GoblinLedger_OnAddonCompartmentClick("WowGold", "LeftButton")
    assert wow.eval("GoblinLedgerQuestLog.shown")
    g.GoblinLedger_Toggle("flips")
    assert wow.eval("WowGold.QuestLog.tab") == "flips"
    g.GoblinLedger_OnAddonCompartmentEnter("WowGold", wow.eval("UIParent"))
    assert PLAIN(wow, _list(wow.eval("GameTooltip.lines"))[0]) == "Goblin Ledger"


def test_bindings_xml_names_functions_that_exist(wow):
    import xml.etree.ElementTree as ET

    root = ET.parse(ADDON / "Bindings.xml").getroot()
    binds = root.findall("Binding")
    assert [b.get("name") for b in binds] == ["GOBLINLEDGER_TOGGLE", "GOBLINLEDGER_WAGERS", "GOBLINLEDGER_FLIPS", "GOBLINLEDGER_AHPANEL"]
    assert binds[0].get("header") == "GOBLINLEDGER" and all(b.get("category") == "ADDONS" for b in binds)
    g = login(wow)
    assert g.BINDING_HEADER_GOBLINLEDGER == "Goblin Ledger"
    for b in binds:
        assert g["BINDING_NAME_" + b.get("name")]
        wow.execute(b.text.strip())    # each binding's script runs
    assert wow.eval("GoblinLedgerQuestLog") is not None


def test_settings_page_registers_and_its_switches_work(wow):
    g = wow.globals()
    login(wow)
    cat = wow.eval("SETTINGS_ADDON")
    assert cat is not None and cat.name == "Goblin Ledger" and wow.eval("SETTINGS_ADDON.frame == GoblinLedgerOptions")
    checks = wow.eval("GoblinLedgerOptions.checks")
    assert sorted(checks.keys()) == sorted(["ahPanel", "toast", "ledgerAtAH", "login", "tooltip", "lootHint", "rewardHint", "nudges", "minimap"])
    assert checks.ahPanel.checked and not checks.ledgerAtAH.checked
    wow.execute("local c = GoblinLedgerOptions.checks.tooltip; c.checked = false; c.scripts.OnClick(c)")
    assert wow.eval("WowGoldDB.ui.tooltip") is False
    wow.execute("WowGoldData = { prices = { [4375] = { m = 750 } }, plan = {} }; GameTooltip.lines = {}; TOOLTIP_CB(GameTooltip, { id = 4375 })")
    assert not _list(wow.eval("GameTooltip.lines"))
    wow.execute("GoblinLedgerOptions.plus.scripts.OnClick(GoblinLedgerOptions.plus)")
    assert wow.eval("WowGoldDB.ui.scale") == pytest.approx(1.05)
    g.SlashCmdList["GOBLINLEDGER"]("options")
    assert wow.eval("SETTINGS_OPENED") == 77


def test_settings_page_without_the_settings_api_becomes_a_window(wow):
    g = wow.globals()
    wow.execute("Settings = nil")
    login(wow)
    g.SlashCmdList["GOBLINLEDGER"]("options")
    assert wow.eval("WowGold.Options.registered") == "window" and wow.eval("GoblinLedgerOptions.shown")
    assert "GoblinLedgerOptions" in _list(wow.eval("UISpecialFrames"))


def test_login_summary_is_two_lines_once_per_login(wow):
    g = wow.globals()
    wow.execute(QUEST_DATA + "MONEY = 1234567 + 40000")      # the War Chest's free 4g never counts toward riding
    login(wow)
    printed = (g.PRINTED or "").strip().splitlines()
    assert [PLAIN(wow, l) for l in printed] == [
        "Goblin Ledger Riding (40): 123g 45s saved. You can afford it!",
        "Goblin Ledger Today (~4 min): sell 1, buy 2, decide 2 wagers, 2 scout findings, 1 alert. /gl"], printed
    wow.execute("PRINTED = ''")
    g.FIRE("PLAYER_ENTERING_WORLD", False, False)    # a loading screen: nothing
    assert not g.PRINTED
    wow.execute("WowGold.Options.Set('login', false)")
    g.FIRE("PLAYER_LOGIN")
    g.FIRE("PLAYER_ENTERING_WORLD", True, False)
    assert not g.PRINTED


def test_tooltip_adds_two_lines_at_most(wow):
    wow.execute(QUEST_DATA + """
      WowGoldData.prices = { [2447] = { m = 1300, c = 52 }, [4375] = { m = 750 } }
      WowGoldData.forecasts = { [4375] = { b = 950, d = T + 86400 * 10 } }
      WowGoldData.targets = { [4375] = { t = 900, d = 1796731200 } }
    """)
    login(wow)
    wow.execute("GameTooltip.lines = {}; TOOLTIP_CB(GameTooltip, { id = 2447 })")
    tip = _list(wow.eval("GameTooltip.lines"))
    assert len(tip) == 2 and tip[0] == "|cffc9a227Goblin Ledger|r market=13s (+5% 24h)" and tip[1].startswith("  Wager=buy max 12s, sell 15s by ")
    wow.execute("GameTooltip.lines = {}; TOOLTIP_CB(GameTooltip, { id = 4375 })")
    tip = _list(wow.eval("GameTooltip.lines"))
    assert tip == ["|cffc9a227Goblin Ledger|r market=7s 50c", "  Your target=9s by Dec 8"], tip
    wow.execute("GameTooltip.lines = {}; TOOLTIP_CB(GameTooltip, { id = 1 })")
    assert not _list(wow.eval("GameTooltip.lines"))


def test_rows_link_items_and_show_their_tooltips(wow):
    g = wow.globals()
    wow.execute(CLIENT_PRICES + QUEST_DATA)
    login(wow)
    g.SlashCmdList["GOBLINLEDGER"]("quests")
    r = wow.eval('ROW(WowGold.QuestLog.list, "Item 4375 x30")')
    r.scripts.OnEnter(r)
    tip = _list(wow.eval("GameTooltip.lines"))
    assert tip[0] == "item:4375" and any("Forecast peak is now" in l for l in tip) and "Shift-click: link it in chat." in tip
    wow.execute("SHIFT = true")
    r.scripts.OnClick(r, "LeftButton")
    assert wow.eval("LINKED") == "|Hitem:4375::|h[Item 4375]|h"
    # a plain click searches when the auction house is open, else says to open it
    wow.execute("SHIFT = false")
    r.scripts.OnClick(r, "LeftButton")
    assert _list(wow.eval("AUC.searches")) == ["Small Flame Sac"]
    # folding a section is remembered
    h = wow.eval('ROW(WowGold.QuestLog.list, "## Sell")')
    h.scripts.OnClick(h, "LeftButton")
    assert wow.eval("WowGoldDB.ui.collapsed.q_sell") is True
    assert not any("Item 4375 x30" in l for l in _list(wow.eval("LEDGER()")))


def test_works_without_the_blizzard_templates(wow):
    """An older or stripped client: no template is found, every window still builds from plain frames."""
    g = wow.globals()
    wow.execute(QUEST_DATA + AH + "NO_TEMPLATES = true")
    login(wow)
    g.SlashCmdList["GOBLINLEDGER"]("wagers")
    f = wow.eval("GoblinLedgerQuestLog")
    assert f.shown and f.template == "BackdropTemplate" and f.titleText.text_value == "Goblin Ledger"
    assert len(_arr(wow.eval("GoblinLedgerQuestLog.tabButtons"))) == 6 and any("Peacebloom" in r for r in _list(wow.eval("LEDGER()")))
    g.FIRE("AUCTION_HOUSE_SHOW")
    assert wow.eval("GoblinLedgerAHPanel.shown") and _list(wow.eval("PANEL()"))
    missing = _to_py(wow.eval("WowGold.W.missing"))
    assert missing.get("ButtonFrameTemplate") and missing.get("PanelTabButtonTemplate")


def test_debug_report_describes_every_screen_for_the_sync(wow):
    g = wow.globals()
    wow.execute(QUEST_DATA + AH)
    login(wow)
    g.FIRE("AUCTION_HOUSE_SHOW")
    g.SlashCmdList["GOBLINLEDGER"]("debug")
    rep = _to_py(wow.eval("WowGoldDB.uiReport"))
    lines = rep["lines"]
    assert lines[0] == "Goblin Ledger 0.12.0 on client 1.60.1 (build 70399, interface 16001)"
    assert any(l.startswith("templates used: ") and "ButtonFrameTemplate" not in l for l in lines)  # the ledger isn't open yet
    for section in ("== login summary", "== quests: ", "== wagers: ", "== flips: ", "== bags: ", "== arena: ", "== scout: ", "== auction house panel"):
        assert any(l.startswith(section) for l in lines), section
    assert any("auction house panel: true, side right" in l for l in lines)
    assert all(len(l) <= 220 for l in lines) and len(lines) <= 420
    assert "Wrote a" in (g.PRINTED or "")
    # a page that breaks is caught, reported and kept for the sync
    wow.execute(CLIENT_PRICES_NO_BAGS)
    wow.execute("WowGold.Merchant.Find = function() error('boom') end; WowGold.W.missing = {}")
    g.SlashCmdList["GOBLINLEDGER"]("flips")
    errs = _list(wow.eval("WowGoldDB.uiErrors"))
    assert errs and errs[-1]["where"].startswith("ledger:") and "boom" in errs[-1]["err"]
    assert "Something went wrong" in wow.eval("GoblinLedgerQuestLog.status.text_value")
    g.SlashCmdList["GOBLINLEDGER"]("dump wagers")
    assert "wagers (" in (g.PRINTED or "")


def test_the_addon_only_adds_its_own_globals(wow):
    lua = LuaRuntime(unpack_returned_tuples=True)
    lua.execute(MOCK)
    before = set(lua.globals().keys())
    ns = lua.table()
    for f in addon_files():
        _load(lua, ADDON / f, ns)
    g = lua.globals()
    g.FIRE("ADDON_LOADED", "WowGold")
    g.FIRE("PLAYER_LOGIN")
    g.FIRE("PLAYER_ENTERING_WORLD", True, False)
    g.SlashCmdList["GOBLINLEDGER"]("")
    added = set(lua.globals().keys()) - before
    allowed = {"WowGold", "WowGoldDB", "SLASH_GOBLINLEDGER1", "SLASH_GOBLINLEDGER2", "SLASH_WOWGOLD1", "SLASH_WOWGOLD2",
               "GoblinLedger_OnAddonCompartmentClick", "GoblinLedger_OnAddonCompartmentEnter", "GoblinLedger_OnAddonCompartmentLeave",
               "GoblinLedger_Toggle", "GoblinLedger_ToggleAHPanel", "BINDING_HEADER_GOBLINLEDGER", "BINDING_NAME_GOBLINLEDGER_TOGGLE",
               "BINDING_NAME_GOBLINLEDGER_WAGERS", "BINDING_NAME_GOBLINLEDGER_FLIPS", "BINDING_NAME_GOBLINLEDGER_AHPANEL",
               "GoblinLedgerQuestLog", "GoblinLedgerQuestLogCloseButton", "GoblinLedgerQuestLogList", "GoblinLedgerQuestLogListScrollBar",
               "GoblinLedgerMinimapButton", "GoblinLedgerOptions", "WowGoldData",
               "PRINTED", "SETTINGS_ADDON", "SETTINGS_CAT", "TOOLTIP_CB"}   # the last four are the mock's own
    allowed |= {f"GoblinLedgerQuestLogTab{i}" for i in range(1, 7)}
    assert added <= allowed, added - allowed


def test_never_acts_in_the_game(wow):
    """Rule 3: nothing in the addon calls a function that buys, posts, cancels, bids or sends. The one exception is
    selling flip lots to a merchant inside the click on "Sell flips" (Flips.lua's F.Sell, owner Nov 28)."""
    import re

    forbidden = re.compile(r"\b(PlaceBid|PostItem|PostCommodity|CancelAuction|StartCommoditiesPurchase|ConfirmCommoditiesPurchase|"
                           r"SendMail|SendChatMessage|PickupContainerItem|UseContainerItem|TakeInboxMoney|TakeInboxItem|"
                           r"DeleteInboxItem|AutoLootMailItem|BuyMerchantItem|RunMacroText|CastSpellByName|"
                           r"EquipItemByName|PickupInventoryItem|UseInventoryItem|AutoEquipCursorItem|LearnTalent|"
                           r"LearnPreviewTalents|RepairAllItems)\s*\(")
    for f in addon_files():
        src = (ADDON / f).read_text(encoding="utf-8")
        if f == "Flips.lua":   # exactly one sale call, in F.Sell, which only the button's OnClick calls
            assert src.count("UseContainerItem(") == 1 and "C_Container.UseContainerItem(p.bag, p.slot)" in src
            sell = src[src.index("function F.Sell()"):src.index("\nend\n", src.index("function F.Sell()"))]
            assert "C_Container.UseContainerItem(p.bag, p.slot)" in sell
            calls = [m.start() for m in re.finditer(r"F\.Sell\(\)", src) if not src[:m.start()].endswith("function ")]
            onclick = src.index('button:SetScript("OnClick", WG.Guard("sell flips", function()')
            assert len(calls) == 1 and onclick < calls[0] < onclick + 120   # called from the button's click, nowhere else
            src = src.replace("C_Container.UseContainerItem(p.bag, p.slot)", "")
        for m in forbidden.finditer(src):
            line = src[:m.start()].count("\n") + 1
            # the hooks only observe these (hooksecurefunc(C_AuctionHouse, "PostItem", ...) never calls them)
            pytest.fail(f"{f}:{line} calls {m.group(1)}")


def test_data_file_round_trip_for_the_quest_log(wow, tmp_path):
    """Python writes the Quest Log pages into WowGold_Data.lua; the addon reads them back."""
    import pandas as pd

    from wowgold import site

    plan = {"headline": "1 to buy", "minutes": 3,
            "bargains": [{"item": 2772, "name": "Iron Ore", "units": 12, "buy_under": 500, "usual": 1100, "profit_each": 560,
                          "profit": 6720, "seen": "2026-11-28 10:00:00+00:00"}, {"item": 9, "name": "Nope", "profit": 0}],
            "capital": {"play_money": {"budget": 50000, "exposure": 12000, "available": 38000,
                                       "paused": {"until": "riding40", "name": "Apprentice riding + first mount (level 40)", "gold": 900000}},
                        "reserve_goal": {"name": "Apprentice riding + first mount (level 40)", "gold": 1200000, "progress": 0.25}},
            "war_chest": {"staked": 9216, "odds_check": {"graded": 25, "needed": 20, "verdict": "too optimistic", "said": 0.5,
                                                         "happened": 0.31, "bins": []}},
            "buy": [{"item": 15997, "name": "Thorium Shells", "qty": 256, "max_price": 36, "target": 117, "why": "raids"},
                    {"item": 1, "name": "Nothing", "qty": 0, "max_price": 1, "target": 2, "why": "zero"}],
            "wild_bets": [{"item": 2, "name": "Stranglevine", "qty_in_budget": 0, "entry_max": 1474, "target": 3243, "rationale": "x"}],
            "next10": {"minutes": 10, "steps": [{"kind": "ah", "title": "Post 6 items", "detail": "Thick  Armor\nKit", "minutes": 2,
                                                 "gold": 2900, "items": [{"item": 8173, "name": "Thick Armor Kit", "qty": 1, "price": 1486}]},
                                                {"kind": "riding", "title": "Riding", "gold": None}],
                       "riding": {"goal": 1000000, "have": 140000, "eta_days": 12.4, "pace_day": None}}}
    wagers = {"generated": "2026-11-28T11:00:00+00:00", "wagers": [
        {"id": "swing:2447:2026-11-28", "kind": "swing", "item": 2447, "name": "Peacebloom", "qty": 20, "entry": 1200,
         "cost": 24000, "target": 1500, "by": "2026-12-04", "floor": 10, "stop": None, "p_hit": 0.6234, "upside": 4500,
         "downside": 3500, "ev": 1200, "risk": "low", "why": "Bottom of its range", "source": "forecast",
         "trust": 47, "p_profit": 0.71, "p_double": 0.08, "p_half": 0.02, "p_fill": 0.351, "decision": "skipped",
         "p_hit_given_fill": 0.81, "downside_if_bought": 4100, "anchor": 1190, "small": True, "per": "unit",
         "events": ["raid_reset", "winter_veil"]}]}
    scout = {"findings": [{"id": "R1-01", "title": "Flasks", "summary": "Run-up  before\nraids", "status": "pending",
                           "patch": [{"op": "set", "file": "config/priors.yaml", "path": "event_types.raid_unlock.tags.flask.runup",
                                      "old": 0.3, "value": 0.2}, {"op": "note", "text": "x"}]},
                          {"id": "R1-02", "title": "Old", "summary": "", "status": "accepted"}]}
    lab = {"generation": 3, "luck": {"p95": 1.66}, "leaders": [
        {"name": "Bargain Hunter #12", "describe": "Buys herbs on dips", "fitness": 2.41, "ret": 0.12}],
        "promotable": [{"name": "Bargain Hunter #12", "describe": "Buys herbs on dips", "finding": "R1-03"}]}
    flips = {"flips": [{"item": 2589, "name": "Linen Cloth", "buy_under": 11, "vendor": 13, "units": 40, "profit": 200,
                        "cheapest": 8, "listings": 3, "seen": "2026-11-28T10:00:00+00:00"},
                       {"item": 4306, "name": "Silk Cloth", "buy_under": 30, "vendor": 37, "units": 10, "profit": 900}]}
    decided = [{"uid": "discord:1:2:3", "target": "R0-01", "action": "accept"}, {"target": "swing:1:2026-11-20", "action": "skip"}]
    lua_text = site.addon_data(datetime_now(), None, pd.DataFrame(), pd.DataFrame(), plan, [], [], pd.DataFrame(), {},
                               "api", wagers=wagers, scout=scout, lab=lab, flips=flips, decided=decided)
    assert site.addon_file_is_inert(lua_text)
    compile_chunk(wow, lua_text, "WowGold_Data.lua")()
    d = _to_py(wow.eval("WowGold.Data()"))
    assert _list(wow.eval("WowGold.dataDropped")) == []      # every field the toolkit writes has the kind the addon expects
    w = d["wagers"][0]
    assert w["ph"] == 0.623 and w["dn"] == -3500 and w["f"] == 10 and "st" not in w and w["by"] == 1796385600  # Dec 4 12:00 UTC
    assert w["pf"] == 0.351 and w["dc"] == "skip" and w["pg"] == 0.81 and w["db"] == -4100 and w["an"] == 1190
    assert w["sm"] is True and w["pu"] is True and w["evs"] == ["raid_reset", "winter_veil"]
    assert [s["id"] for s in d["scout"]] == ["R1-01"] and d["scout"][0]["s"] == "Run-up before raids"
    assert d["scout"][0]["c"] == ["priors event_types.raid_unlock.tags.flask.runup: 0.3 → 0.2"]   # what accepting changes
    assert d["arena"] == {"top": [{"n": "Bargain Hunter #12", "d": "Buys herbs on dips", "f": 2.41, "r": 0.12}],
                          "glad": [{"n": "Bargain Hunter #12", "d": "Buys herbs on dips", "id": "R1-03"}],
                          "murloc": 1.66, "season": 3}
    assert [f["i"] for f in d["flips"]] == [4306, 2589]
    assert d["flips"][1]["c"] == 8 and d["flips"][1]["l"] == 3 and d["flips"][1]["at"] == 1795860000
    assert d["done"] == {"R0-01": "accept", "swing:1:2026-11-20": "skip"} and d["doneUids"] == {"discord:1:2:3": True}
    p = d["plan"]
    assert p["wc"] == {"b": 50000, "x": 12000, "a": 38000, "s": 9216, "p": {"u": "riding40", "n": "Apprentice riding + first mount (level 40)",
                                                                           "g": 900000, "s": "riding"}}
    assert p["goal"]["pr"] == 0.25 and p["goal"]["s"] == "Riding (40)"
    assert p["bg"] == [{"i": 2772, "n": "Iron Ore", "u": 12, "b": 500, "us": 1100, "pe": 560, "p": 6720, "at": 1795860000}]
    assert p["oc"] == {"v": "too optimistic", "g": 25, "n": 20, "s": 0.5, "h": 0.31}
    assert [b["n"] for b in p["buy"]] == ["Thorium Shells"] and p["wild"] in ({}, [])     # zero-quantity rows dropped
    assert p["n10"]["steps"][0] == {"k": "ah", "t": "Post 6 items", "d": "Thick Armor Kit", "m": 2, "g": 2900,
                                     "items": [{"i": 8173, "n": "Thick Armor Kit", "q": 1, "p": 1486}]}
    assert p["n10"]["steps"][1] == {"k": "riding", "t": "Riding", "d": ""} and p["n10"]["riding"] == {"g": 1000000, "h": 140000, "e": 12.4}
    login(wow)
    wow.execute("WowGold.UI().collapsed.w_watch = false")   # Watching opens folded; open it to read it
    texts = [W_PLAIN(wow, r) for r in _arr(wow.eval('WowGold.QuestLog:Lines("wagers")'))]
    assert texts[0] == "War Chest opens after riding; the training dummy keeps learning."
    assert texts[1].startswith("Odds check: too optimistic. The cards said 50%, 31% happened (25 graded).")
    # no stake (paused): per-unit numbers, the bad week once bought, decided in Discord
    assert any(t.startswith("trust 47 · 62% · per unit +45s / bad week -41s · expected +12s") and t.endswith("Skipped") for t in texts), texts
    # the skip came on the card: nothing to buy, and the old plan list doesn't stand in for the card
    assert _list(wow.eval("WowGold.BuyList()")) == []
    # the old pipeline call (no Quest Log arguments) still works and gives empty pages
    plain = site.addon_data(datetime_now(), None, pd.DataFrame(), pd.DataFrame(), {}, [], [], pd.DataFrame(), {})
    assert '"wagers":[]' in plain and '"done":{}' in plain


def W_PLAIN(wow, row):
    return wow.eval("WowGold.W.RowPlain")(row)


def test_an_old_table_data_file_still_loads(wow):
    """The transition: a WowGold_Data.lua from before this version (a Lua table) still works."""
    wow.execute('WowGoldData = { dataAsOf = T, plan = { headline = "old file", sell = {} } }')
    login(wow)
    assert wow.eval("WowGold.Data().plan.headline") == "old file"


def every_screen(wow):
    """Open every page, the auction house panel, the minimap tooltip, item tooltips, the merchant and the mail, and
    return what went into WowGoldDB.uiErrors (each screen catches its own errors and logs them there)."""
    g = wow.globals()
    g.FIRE("AUCTION_HOUSE_SHOW")
    for tab in ("quests", "wagers", "flips", "bags", "arena", "scout"):
        g.SlashCmdList["GOBLINLEDGER"](tab)
    g.SlashCmdList["GOBLINLEDGER"]("debug")
    wow.execute("""
      local b = GoblinLedgerMinimapButton
      if b and b.scripts.OnEnter then b.scripts.OnEnter(b) end
      for _, id in ipairs({ 2447, 4375, 13463, 2772, 1 }) do GameTooltip.lines = {}; TOOLTIP_CB(GameTooltip, { id = id }) end
      WowGold.SummaryLines()
    """)
    for ev in ("AUCTION_HOUSE_CLOSED", "MERCHANT_SHOW", "MERCHANT_CLOSED", "MAIL_SHOW", "BAG_UPDATE_DELAYED", "PLAYER_MONEY"):
        g.FIRE(ev)
    return _list(wow.eval("WowGoldDB.uiErrors"))


def test_a_data_file_with_fields_of_the_wrong_kind_breaks_no_screen(wow):
    """A newer, older or broken generator may send a string where a number goes or a number where a list goes. The
    addon drops such a field once, when it reads the file (every screen copes with a missing one), keeps the rest,
    and says what it dropped in the debug report."""
    wow.execute(CLIENT_PRICES + QUEST_DATA + AH + """
      local d = WowGoldData
      d.done = 5; d.arena = 5; d.scout = "x"; d.fwc = 5; d.fwr = 5
      d.wagers[1].n = {}; d.wagers[1].up = "x"; d.wagers[1].evs = "raid"; d.wagers[2].tr = {}
      table.insert(d.wagers, "not a card")
      d.plan.goal.s = {}; d.plan.oc.g = "x"
      d.plan.sell = { "junk", { i = 4375, n = "Small Flame Sac", q = "x", p = 900, w = {} } }
      d.plan.n10 = { m = 10, steps = 5, riding = { g = "a lot" } }
      d.plan.alerts = { "Rune spiked: list some", 7 }
      d.prices = { [2447] = "cheap", [4375] = { m = 750 } }
      d.mine = { { i = 1, n = {}, q = 1, c = 100, o = 1, im = {} } }
    """)
    login(wow)
    assert every_screen(wow) == []
    d = _to_py(wow.eval("WowGold.Data()"))
    assert "done" not in d and "arena" not in d and "scout" not in d and 2447 not in d["prices"]
    assert len(d["wagers"]) == 4 and "n" not in d["wagers"][0] and d["wagers"][1]["n"] == "Dreamfoil"   # the rest kept
    assert d["plan"]["sell"] == [{"i": 4375, "n": "Small Flame Sac", "p": 900}]
    assert d["plan"]["alerts"] == ["Rune spiked: list some"]
    assert d["plan"]["goal"]["n"].startswith("Apprentice riding") and "s" not in d["plan"]["goal"]
    rep = _to_py(wow.eval("WowGoldDB.uiReport.lines"))
    dropped = next(line for line in rep if line.startswith("data fields dropped (wrong kind): "))
    assert "data.wagers[5] (string)" in dropped
    assert "data.done (number)" in _list(wow.eval("WowGold.dataDropped"))
    # the pages still show what was good
    g = wow.globals()
    g.SlashCmdList["GOBLINLEDGER"]("quests")
    rows = _list(wow.eval("LEDGER()"))
    assert any(r.startswith("Item 4375 x0 | ") for r in rows) and "Dreamfoil x5" in " ".join(rows)
    assert not any(r.startswith("## Your next 10 minutes") for r in rows)   # nothing left in it: no empty section


def test_a_damaged_saved_variables_file_starts_that_part_afresh(wow):
    """WowGoldDB is the addon's own file, but an older version or a hand edit can leave a part of the wrong kind."""
    wow.execute(CLIENT_PRICES + QUEST_DATA + AH + """
      WowGoldDB = { log = "x", decisions = 5, items = 5, mailSeen = "x", flipLots = 3, vendor = "x",
                    chars = { ["Old-Realm"] = 5, ["Alt-Realm"] = { name = 5, bags = { items = { [2447] = 3 } } } },
                    ui = { scale = "big", minimap = 4, collapsed = "x" } }
    """)
    login(wow)
    assert every_screen(wow) == []
    for k in ("log", "decisions", "items", "mailSeen", "flipLots", "vendor"):
        assert wow.eval(f"type(WowGoldDB.{k})") == "table", k
    assert wow.eval('WowGoldDB.chars["Old-Realm"]') is None and wow.eval("WowGoldDB.ui.scale") == 1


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
    login(wow)  # bags (4375, 6359) and the data file's items (2589, 17202) get their merchant prices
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
    vend = json.loads((store.root / "static" / "vendor_sell_client.json").read_text(encoding="utf-8"))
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
    vend = json.loads((store.root / "static" / "vendor_sell_client.json").read_text(encoding="utf-8"))
    assert vend["2589"]["sell"] == 20 and vend["2589"]["was"] == 13
    # unchanged file: nothing re-ingested
    assert ledger.ingest_sync(store).get("decisions", 0) == 0


def test_income_logs_and_progress_reach_the_data_branch(wow, tmp_path):
    """Loot, gold, quests, XP and reputation -> SavedVariables -> ingest_sync -> ledger/<log>/YYYY-MM.jsonl (each row
    once, however often it is uploaded) and the character record (level, XP, reputations) for the riding ETA."""
    from wowgold import farming, ledger
    from wowgold.store import Store

    g = login(wow)
    for i in range(3):
        wow.execute(f'T = T + 60; LOOT = {{ {{ id = 2447, name = "Peacebloom", qty = {i + 1} }} }}; '
                    'LOOT_SOURCE = "GameObject-0-1-2-3-1617-0000"')
        g.FIRE("UNIT_SPELLCAST_SUCCEEDED", "player", "Cast-1", 2366)
        g.FIRE("LOOT_OPENED", True)
        g.FIRE("LOOT_CLOSED")
    g.FIRE("QUEST_TURNED_IN", 1, 2450, 1500)
    wow.execute("MONEY = MONEY + 1500")
    g.FIRE("PLAYER_MONEY")
    g.FIRE("PLAYER_LOGOUT")
    store = Store(tmp_path / "data", tmp_path / "cache")
    sv = store.root / "sync" / "acct-test" / "WowGold.lua"
    sv.parent.mkdir(parents=True)
    sv.write_text("WowGoldDB = " + to_lua(_to_py(g.WowGoldDB)) + "\n", encoding="utf-8")
    rep = ledger.ingest_sync(store)
    assert (rep["new_loot"], rep["new_money"], rep["new_quests"]) == (3, 1, 1) and rep["new_progress"] == 4
    loot = ledger.load_income(store, "loot")
    assert list(loot["src"]) == ["herb"] * 3 and loot["items"].iloc[2] == [{"i": 2447, "q": 3}]
    assert ledger.load_income(store, "money")[["why", "d"]].values.tolist() == [["quest", 1500]]
    ch = store.read_json("ledger/inventory.json")["chars"]["Ada-Normal"]
    assert (ch["level"], ch["xp"], ch["xpMax"], ch["xpRested"]) == (38, 41000, 61000, 3000)
    assert ch["reps"]["68"] == {"name": "Undercity", "standing": 6, "value": 12500, "min": 9000, "max": 21000}
    # uploaded again with one more node: only the new row is added; an older upload can't take the XP back
    wow.execute("T = T + 60; XP = 50000")
    g.FIRE("UNIT_SPELLCAST_SUCCEEDED", "player", "Cast-1", 2366)
    g.FIRE("LOOT_OPENED", True)
    g.FIRE("PLAYER_XP_UPDATE", "player")
    newer = "WowGoldDB = " + to_lua(_to_py(g.WowGoldDB)) + "\n"
    older = sv.read_text(encoding="utf-8")
    sv.write_text(newer, encoding="utf-8")
    assert ledger.ingest_sync(store)["new_loot"] == 1 and len(ledger.load_income(store, "loot")) == 4
    sv.write_text(older, encoding="utf-8")
    ledger.ingest_sync(store)
    assert store.read_json("ledger/inventory.json")["chars"]["Ada-Normal"]["xp"] == 50000
    # the loot log reads straight into the yield measurement
    ys = farming.yield_stats(ledger.load_income(store, "loot"), None, {})
    assert ys["activities"]["herb"]["nodes"] == 4 and ys["activities"]["herb"]["units_per_node"] == 2.25   # 1+2+3+3


def test_the_odds_line_says_what_too_early_is_waiting_for(wow):
    """A wager is graded on its date, and "too early" has three reasons: too few wagers graded, too few weeks they
    opened in, or the days not settling it. The line names the one that holds (the toolkit sends the weeks as w, wn)."""
    import pandas as pd

    from wowgold import site

    login(wow)

    def line(oc: dict) -> str:
        plan = {"headline": "x", "war_chest": {"odds_check": {"needed": 50, "weeks_needed": 4, "bins": [], **oc}}}
        text = site.addon_data(datetime_now(), None, pd.DataFrame(), pd.DataFrame(), plan, [], [], pd.DataFrame(), {}, "api")
        compile_chunk(wow, text, "WowGold_Data.lua")()
        assert wow.eval("WowGold.Data().plan.oc.v") == oc["verdict"]
        assert _list(wow.eval("WowGold.dataDropped")) == []          # w and wn are fields the addon expects
        return wow.eval("WowGold.W.Plain(WowGold.QuestLog.OddsLine())")

    early = {"verdict": "too early", "waiting": 83, "early_hits": 26}
    assert line({**early, "graded": 3, "weeks": 1}) == "Odds check: too early (3 of 50 wagers graded so far)."
    assert line({**early, "graded": 0, "weeks": 0}) == "Odds check: too early (0 of 50 wagers graded so far)."
    assert line({**early, "graded": 60, "weeks": 2}) == "Odds check: too early (60 wagers graded, from 2 of the 4 weeks it takes)."
    assert line({**early, "graded": 60, "weeks": 5, "z": 4.8, "said": 0.3, "happened": 0.58}) == \
        "Odds check: too early (60 wagers graded, the days do not settle it yet)."
    assert line({"verdict": "too cautious", "graded": 60, "weeks": 5, "said": 0.3, "happened": 0.7}) == \
        "Odds check: too cautious. The cards said 30%, 70% happened (60 graded). Read the chances as a bit higher."
    assert _to_py(wow.eval("WowGold.Data().plan.oc")) == {"v": "too cautious", "g": 60, "n": 50, "s": 0.3, "h": 0.7, "w": 5, "wn": 4}
    # a data file from before the weeks were sent says less, and nothing wrong
    wow.execute('WowGoldData = { dataAsOf = T, plan = { headline = "x", oc = { v = "too early", g = 60, n = 50 } } }')
    assert wow.eval("WowGold.W.Plain(WowGold.QuestLog.OddsLine())") == "Odds check: too early (60 wagers graded so far)."
    # a week count of the wrong kind is dropped by the data check before the line compares it
    wow.execute('WowGoldData = { dataAsOf = T, plan = { headline = "x", oc = { v = "too early", g = 60, n = 50, w = "two", wn = 4 } } }')
    assert wow.eval("WowGold.W.Plain(WowGold.QuestLog.OddsLine())") == "Odds check: too early (60 wagers graded so far)."
    assert _list(wow.eval("WowGold.dataDropped")) == ["data.plan.oc.w (string)"]


def test_arena_and_scout_tabs_show_only_when_something_waits(wow):
    """Owner, Dec 26: "Clean up the in game addon ui". The Arena and Scout tabs hide while they hold nothing to decide;
    /gl arena and /gl scout still open them, and the tab shows while it is open."""
    g = wow.globals()
    wow.execute(QUEST_DATA + "WowGoldData.scout = {}; WowGoldData.arena = { glad = {} }")
    login(wow)
    g.SlashCmdList["GOBLINLEDGER"]("quests")
    shown = {t: wow.eval(f"WowGold.QuestLog.TabShown('{t}')") for t in ("quests", "wagers", "flips", "bags", "arena", "scout")}
    assert shown == {"quests": True, "wagers": True, "flips": True, "bags": True, "arena": False, "scout": False}
    assert not wow.eval("GoblinLedgerQuestLog.tabButtons[5].shown") and not wow.eval("GoblinLedgerQuestLog.tabButtons[6].shown")
    g.SlashCmdList["GOBLINLEDGER"]("scout")
    assert wow.eval("GoblinLedgerQuestLog.tabButtons[6].shown") and not wow.eval("GoblinLedgerQuestLog.tabButtons[5].shown")
    g.SlashCmdList["GOBLINLEDGER"]("quests")
    wow.execute("WowGoldData.scout = { { id = 'f1', t = 'a finding' } }; WowGold.QuestLog:Render()")
    assert wow.eval("GoblinLedgerQuestLog.tabButtons[6].shown")
