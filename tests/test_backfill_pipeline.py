"""The whole pipeline on Auctionator backfill only (no Blizzard API data): today's real situation."""

from __future__ import annotations

import json
import math
from datetime import date, timedelta

import pytest


@pytest.fixture()
def datastore(tmp_path, monkeypatch):
    data, cache, site = tmp_path / "data", tmp_path / "cache", tmp_path / "site"
    monkeypatch.setenv("WOWGOLD_DATA", str(data))
    monkeypatch.setenv("WOWGOLD_CACHE", str(cache))
    monkeypatch.setenv("WOWGOLD_SITE_OUT", str(site))
    bf = data / "backfill" / "auctionator" / "pve-horde"
    bf.mkdir(parents=True)
    items = {  # id: (name, class, subclass, level, base price, listed)
        13467: ("Icecap", 7, 9, 55, 3000, 400),
        2447: ("Peacebloom", 7, 9, 5, 40, 900),
        8170: ("Rugged Leather", 7, 6, 50, 2000, 600),
        13888: ("Darkclaw Lobster", 7, 8, 55, 500, 300),
        13933: ("Lobster Stew", 0, 5, 55, 1500, 200),
        6049: ("Fire Protection Potion", 0, 1, 48, 800, 300),
        4402: ("Small Flame Sac", 7, 11, 40, 900, 1200),
        13468: ("Black Lotus", 7, 9, 60, 70000, 280),
        252605: (None, None, None, None, 1900000, 25),  # new in Forever: no name yet
    }
    start = date(2026, 11, 8)
    for k in range(20):
        day = start + timedelta(days=k)
        rows = ["item,min_low,min_high,qty,last"]
        for i, (_, _, _, _, p, q) in items.items():
            wobble = 1 + 0.15 * math.sin(k + i % 7)
            trend = (1.03 ** k) if i == 2447 else (0.98 ** k)
            px = int(p * wobble * trend)
            rows.append(f"{i},{int(px * 0.95)},{px},{q},{px if k == 19 else ''}")
        (bf / f"{day.isoformat()}.csv").write_text("\n".join(rows) + "\n", encoding="utf-8")
    static = data / "static"
    static.mkdir(parents=True)
    with (static / "items.jsonl").open("w", encoding="utf-8") as fh:
        for i, (n, c, sc, lvl, _, _) in items.items():
            if n:
                fh.write(json.dumps({"id": i, "name": n, "class_id": c, "subclass_id": sc, "level": lvl, "quality": "COMMON",
                                     "source": "wow-classic-items"}) + "\n")
    (static / "recipes.jsonl").write_text(json.dumps({
        "id": -139330, "name": "Lobster Stew", "profession": "Cooking", "crafted_item": 13933, "crafted_name": "Lobster Stew",
        "crafted_qty": 1, "reagents": [[13888, 1], [2678, 1]], "source": "wow-classic-items"}) + "\n", encoding="utf-8")
    (static / "vendor_prices.json").write_text(json.dumps({"2678": 2}), encoding="utf-8")
    (data / "state").mkdir()
    (data / "state" / "auctionator.json").write_text(json.dumps({"last_scan": 1795815574}), encoding="utf-8")
    return data, site


def test_pipeline_runs_on_backfill_alone(datastore):
    from wowgold import pipeline as P

    data, site = datastore
    ctx = P.run(collect=False, alerts=False)
    assert ctx.health.get("errors") == [], ctx.health.get("errors")
    assert ctx.health.get("data_source") == "auctionator" and ctx.data_ts is not None
    # the wagers step really asks farming what he gathers himself (a swallowed TypeError once skipped it)
    assert "gatherable" in ctx.health and not ctx.health.get("warnings"), ctx.health.get("warnings")
    assert {"Icecap", "Peacebloom"} <= set(ctx.view["name"])
    assert (ctx.view["data_quality"] == "backfill").all()
    farm = ctx.plan["farm"]
    assert farm["professions"]["source"] == "settings"
    # his settings name no Herbalism since Dec 25 (dropped Dec 14), so no herb list; fishing is what he still gathers
    assert "Herbalism" not in farm["gather"] and "Skinning" not in farm["gather"]
    assert farm["gather"]["Fishing"] and farm["gather"]["Fishing"][0]["name"] == "Darkclaw Lobster"
    assert any(c["name"] == "Darkclaw Lobster" for c in farm["cook_or_sell"])
    # the dashboard and the addon file are built
    market = json.loads((site / "data" / "market.json").read_text(encoding="utf-8"))
    assert market["data_source"] == "auctionator" and market["rows"]
    assert (site / "data" / "items" / "13467.json").exists()
    lua = (site / "addon" / "WowGold_Data.lua").read_text(encoding="utf-8")
    assert '"src":"auctionator"' in lua and "252605" in lua  # the unnamed item is in the want list


@pytest.mark.parametrize("war_chest_open", [True, False])
def test_addon_loads_the_generated_data_file(datastore, monkeypatch, war_chest_open):
    """The file the pipeline writes for the game loads in the mocked client and drives the plan, tooltip,
    Auctionator shopping list and name resolver without a Lua error. While the War Chest waits for riding (the
    owner's setting), nothing is staked, so nothing goes on the shopping list."""
    pytest.importorskip("lupa")

    import test_addon as A
    from test_addon import LuaRuntime
    from wowgold import config as C
    from wowgold import pipeline as P

    if war_chest_open:   # as if riding were bought: the War Chest opens
        orig = C.Settings.get

        def get(self, key, default=None):
            v = orig(self, key, default)
            if key == "capital.play_money" and isinstance(v, dict):
                v = {k: x for k, x in v.items() if k != "paused_until"}
            return v

        monkeypatch.setattr(C.Settings, "get", get)
    data, site = datastore
    P.run(collect=False, alerts=False)
    lua = LuaRuntime(unpack_returned_tuples=True)
    lua.execute(A.MOCK)
    lua.execute("""
      AUC = { lists = {} }
      Auctionator = { API = { v1 = {
        GetAuctionPriceByItemID = function(caller, id) return nil end, GetAuctionAgeByItemID = function() return nil end,
        ConvertToSearchString = function(caller, t) return t.searchString end,
        CreateShoppingList = function(caller, name, terms) AUC.lists[name] = terms end, MultiSearchExact = function() end } } }
      ASKED = {}
      TICKERS = {}
      C_Timer.NewTicker = function(d, fn) local t = { fn = fn, Cancel = function(self) self.cancelled = true end }; table.insert(TICKERS, t); return t end
      GetItemInfo = function(id) ASKED[id] = true; return "Thing " .. id, "link", 2, 60, 55, "Trade Goods", "Herb", 20, "", 0, 100, 7, 9, 0 end
    """)
    ns = lua.table()
    generated = site / "addon" / "WowGold_Data.lua"
    A.compile_chunk(lua, generated.read_text(encoding="utf-8"), generated.name)()
    for f in A.addon_files():
        if f != "WowGold_Data.lua":  # the generated file was loaded above
            A._load(lua, A.ADDON / f, ns)
    g = lua.globals()
    assert lua.eval("WowGold.Data().src") == "auctionator"   # the inert JSON string, decoded
    g.FIRE("ADDON_LOADED", "WowGold")
    g.FIRE("PLAYER_LOGIN")
    g.FIRE("PLAYER_ENTERING_WORLD", True, False)
    g.FIRE("AUCTION_HOUSE_SHOW")
    g.SlashCmdList["WOWGOLD"]("")
    for _ in range(3):
        lua.execute("for _, t in ipairs(TICKERS) do if not t.cancelled then t.fn() end end")
    assert "/gl" in (g.PRINTED or "")   # the login summary
    lua.execute("TOOLTIP_CB(GameTooltip, { id = 13467 })")  # Icecap
    lines = list(A._to_py(lua.eval("GameTooltip.lines")) or [])
    assert any("market" in l for l in lines), lines
    assert lua.eval("ASKED[252605]")  # the unnamed Forever item was looked up in the client
    assert A._to_py(lua.eval("WowGoldDB.items"))[252605]["n"] == "Thing 252605"
    # today's buys (the staked cards you haven't skipped) went into Auctionator's shopping list, nothing else
    buyable = {b["n"] for b in A._list(lua.eval("WowGold.BuyList()"))}
    listed = list(A._to_py(lua.eval('AUC.lists["Goblin Ledger buys"]')) or [])
    if war_chest_open:
        assert set(listed) == buyable             # exactly today's staked buys (none here may clear the 20s bar)
    else:
        assert not buyable and not listed         # paused until riding: nothing to buy
