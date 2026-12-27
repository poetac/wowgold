# ruff: noqa: F811  (pytest fixtures imported from test_addon are parameters here by design)
"""Disenchant, auction or vendor (Loot.lua): the gear tooltip's call and values, the Enchanting skill gate, the
upgrade guard, soulbound pieces kept off the auction house, /gl loot and the merchant reminder."""

import pytest

pytest.importorskip("lupa")

from test_addon import _list, login, wow  # noqa: E402,F401

# A level 47 priest with Enchanting 150; the disenchant outputs at house 114's Dec 13 market prices.
LOOT = r"""
PROFS = { {"Enchanting", nil, 150, 150}, {"Skinning", nil, 228, 300}, {"Fishing", nil, 226, 300}, {"Cooking", nil, 228, 300} }
function UnitLevel() return 47 end
ITEMS = {
  -- id = { name, quality, item level, required level, equip location, sell price, class, subclass, bind }
  [101] = { "Wrist of the Owl", 2, 47, 42, "INVTYPE_WRIST", 2000, 4, 1, 2 },
  [102] = { "Leather Vest of the Monkey", 2, 53, 48, "INVTYPE_CHEST", 3500, 4, 2, 2 },
  [103] = { "Hood of the Eagle", 2, 52, 47, "INVTYPE_HEAD", 3000, 4, 1, 2 },
  [104] = { "Gloves of Healing", 2, 45, 40, "INVTYPE_HAND", 1500, 4, 1, 2 },
  [105] = { "Some Epic Robe", 4, 50, 45, "INVTYPE_ROBE", 9000, 4, 1, 2 },
  [106] = { "Oaken Staff", 2, 47, 42, "INVTYPE_2HWEAPON", 4000, 2, 10, 2 },
  [107] = { "Bound Belt", 2, 47, 42, "INVTYPE_WAIST", 1800, 4, 1, 1 },
  [108] = { "Plate Helm", 2, 60, 55, "INVTYPE_HEAD", 5000, 4, 4, 2 },
  [2447] = { "Peacebloom", 1, 5, 0, "", 5, 7, 9, 0 },
  [201] = { "Worn Wrist", 2, 50, 45, "INVTYPE_WRIST", 1, 4, 1, 1 },
  [202] = { "Worn Hood", 2, 50, 45, "INVTYPE_HEAD", 1, 4, 1, 1 },
  [203] = { "Worn Gloves", 2, 50, 45, "INVTYPE_HAND", 1, 4, 1, 1 },
  [204] = { "Worn Staff", 3, 55, 50, "INVTYPE_2HWEAPON", 1, 2, 10, 1 },
}
local function idOf(x) if type(x) == "number" then return x end; return tonumber(tostring(x):match("item:(%d+)")) end
function GetItemInfo(x)
  local id = idOf(x); local t = ITEMS[id]; if not t then return nil end
  return t[1], "|Hitem:" .. id .. "::|h[" .. t[1] .. "]|h", t[2], t[3], t[4], "Armor", "Cloth", 1, t[5], "icon", t[6], t[7], t[8], t[9]
end
function LINK(id) return "|cff1eff00|Hitem:" .. id .. "::::::::|h[" .. ITEMS[id][1] .. "]|h|r" end
AH = {}
Auctionator = { API = { v1 = {
  GetAuctionPriceByItemID = function(c, id) return AH[id] end,
  GetAuctionPriceByItemLink = function(c, link) return AH[idOf(link)] end,
} } }
WowGoldData = { dataAsOf = T, plan = {}, prices = {
  [10940] = { m = 120 }, [10938] = { m = 199 }, [10939] = { m = 536 }, [10978] = { m = 419 },
  [11083] = { m = 545 }, [10998] = { m = 763 }, [11082] = { m = 2320 }, [11084] = { m = 5986 },
  [11137] = { m = 807 }, [11134] = { m = 944 }, [11135] = { m = 2630 }, [11138] = { m = 1389 }, [11139] = { m = 4074 },
  [11176] = { m = 2194 }, [11174] = { m = 6278 }, [11175] = { m = 18430 }, [11177] = { m = 10157 }, [11178] = { m = 13630 },
  [16204] = { m = 1453 }, [16202] = { m = 12151 }, [16203] = { m = 34291 }, [14343] = { m = 10253 }, [14344] = { m = 21481 },
} }
"""


def setup(wow):
    wow.execute(LOOT)
    g = login(wow)
    wow.execute("""WowGold.Char().gear = { [9] = { i = 201, il = 50 }, [1] = { i = 202, il = 50 }, [10] = { i = 203, il = 50 },
                                           [5] = { i = 201, il = 52 }, [6] = { i = 201, il = 50 }, [16] = { i = 204, il = 55 } }""")
    return g


def tip(wow, item, bound=False):
    lines = "{ { leftText = 'Soulbound' } }" if bound else "{}"
    wow.execute(f"GameTooltip.lines = {{}}; TOOLTIP_CB(GameTooltip, {{ id = {item}, hyperlink = LINK({item}), lines = {lines} }})")
    return [PLAIN(wow, s) for s in _list(wow.eval("GameTooltip.lines"))]


def PLAIN(wow, s):
    return wow.globals().PLAIN(s)


def test_a_green_his_enchanting_can_take_is_disenchanted_with_what_each_way_pays(wow):
    setup(wow)
    # 46-50 green at Forever's observed odds: 84% x1.55 Dream Dust, 14% x1.5 Greater Nether, 2% Large Radiant,
    # less 5%: 66s 50c
    assert tip(wow, 101) == ["GL Disenchant ~66s 50c=vendor 20s"]


def test_forever_has_no_skill_gate_so_a_51_55_green_disenchants_at_150(wow):
    setup(wow)
    # 51-55 green at Forever's observed odds: 73% x3.6 Dream Dust, 24% x1.65 Lesser Eternal, 3% Small Brilliant,
    # less 5%: 1g 3s 41c
    assert tip(wow, 102) == ["GL Disenchant ~1g 3s=vendor 35s"]


def test_greens_from_51_up_use_forevers_observed_odds(wow):
    # Wowhead Forever disenchant lists, Dec 25-26, 2026 (n = 1,561 / 404 / 806): 3% shards, not Classic's 5%
    setup(wow)
    rows = wow.eval("""(function()
        local out = {}
        for _, r in ipairs(WowGold.Loot.GREEN) do
            if r[1] >= 55 then
                local s = r[1] .. ":" .. r[2]
                for i = 3, #r do s = s .. " " .. r[i][1] .. "," .. r[i][2] .. "," .. r[i][3] end
                out[#out + 1] = s
            end
        end
        return table.concat(out, " | ")
    end)()""")
    assert rows == ("55:175 11176,0.73,3.6 16202,0.24,1.65 14343,0.03,1 | "
                    "60:200 16204,0.74,1.55 16203,0.23,1.6 14344,0.03,1 | "
                    "65:225 16204,0.74,3.5 16203,0.22,2.5 14344,0.03,1")
    # a 56-60 green (the plate helm, item level 60): 74% x1.55 Illusion Dust, 23% x1.6 Greater Eternal,
    # 3% Large Brilliant, less 5%: 1g 41s 86c
    assert tip(wow, 108) == ["GL Disenchant ~1g 41s=vendor 50s"]


def test_an_upgrade_is_never_sent_to_be_destroyed(wow):
    setup(wow)
    assert tip(wow, 103)[0].startswith("GL Keep: may be an upgrade=ilvl 52 vs your 50")
    # a plate helm is no upgrade for a priest, and is disenchanted like any other green it can take
    assert not tip(wow, 108)[0].startswith("GL Keep")


def test_auction_wins_only_by_a_clear_margin_and_never_for_a_soulbound_copy(wow):
    setup(wow)
    # 41-45 green disenchants for about 42s 84c; the auction house's 30s is no clear win
    wow.execute("AH[104] = 3000")
    assert tip(wow, 104) == ["GL Disenchant ~42s 84c=AH 28s 50c · vendor 15s"]
    wow.execute("AH[104] = 90000")
    assert tip(wow, 104) == ["GL Auction ~8g 55s=DE 42s 84c · vendor 15s"]
    assert tip(wow, 104, bound=True) == ["GL Disenchant ~42s 84c=vendor 15s"]
    # bind on pickup can't be auctioned either
    wow.execute("AH[107] = 900000")
    assert tip(wow, 107)[0].startswith("GL Disenchant")


def test_weapons_lean_to_essence_and_epics_are_his_call(wow):
    setup(wow)
    # the dust and essence chances swap: 84% x1.5 Greater Nether, 14% x1.55 Dream Dust, 2% Large Radiant: 2g 27s 72c
    assert tip(wow, 106) == ["GL Disenchant ~2g 27s=vendor 40s"]
    assert tip(wow, 105) == ["GL Epic: your call=vendor 90s"]
    # an empty slot makes anything he can wear an upgrade
    wow.execute("WowGold.Char().gear[6] = nil")
    assert tip(wow, 107)[0] == "GL Keep: may be an upgrade=ilvl 47 vs your 0 · DE 66s 50c · vendor 18s"


def test_no_enchanting_means_no_disenchant_and_non_gear_gets_no_line(wow):
    wow.execute(LOOT + 'PROFS = { {"Skinning", nil, 228, 300} }')
    login(wow)
    wow.execute("WowGold.Char().gear = { [9] = { i = 201, il = 50 } }")
    assert tip(wow, 101) == ["GL Vendor ~20s=DE needs Enchanting"]
    assert tip(wow, 2447) == []


def test_what_he_wears_gets_no_line(wow):
    setup(wow)
    wow.execute("C_Item.IsEquippedItem = function(id) return id == 101 end")
    assert tip(wow, 101) == []


def test_the_setting_turns_it_off(wow):
    setup(wow)
    wow.execute("WowGold.Options.Set('lootHint', false)")
    assert tip(wow, 101) == []


def test_gl_loot_sums_up_the_bags_and_a_merchant_names_what_to_disenchant(wow):
    g = setup(wow)
    wow.execute("""BAGS[1] = { {itemID = 101, stackCount = 1, hyperlink = LINK(101)}, {itemID = 102, stackCount = 1, hyperlink = LINK(102)},
                              {itemID = 103, stackCount = 1, hyperlink = LINK(103)}, {itemID = 106, stackCount = 1, hyperlink = LINK(106)},
                              {itemID = 2447, stackCount = 5, hyperlink = LINK(2447)} }""")
    g.PRINTED = ""
    g.SlashCmdList["GOBLINLEDGER"]("loot")
    out = PLAIN(wow, g.PRINTED)
    assert "Loot in your bags: disenchant 3 (~3g 97s), keep 1." in out, out
    assert "Disenchant: Wrist of the Owl, Leather Vest of the Monkey, Oaken Staff" in out and "Keep (may be upgrades): Hood of the Eagle" in out
    assert "Enchanting 150" in out
    g.PRINTED = ""
    g.FIRE("MERCHANT_SHOW")
    out = PLAIN(wow, g.PRINTED)
    assert "Before you sell: disenchant Wrist of the Owl, Leather Vest of the Monkey, Oaken Staff (~3g 97s, a merchant pays 95s)." in out, out
