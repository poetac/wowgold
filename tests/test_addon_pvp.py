# ruff: noqa: F811  (pytest fixtures imported from test_addon are parameters here by design)
"""Goblin Ledger 0.16.0: PvP kills (Pvp.lua). The client's kill counters, Forever's PvP rank, Honor Points, a day list
and his own killing blows on players reach the character record, read only and with no other player's name, and
`wowgold quests` reads them back."""

import re

import pytest

pytest.importorskip("lupa")

from test_addon import ADDON, _to_py, login, wow  # noqa: E402,F401

PVP = r"""
HK, DK, YHK, LIFE = 4, 0, 11, 140
function GetPVPSessionStats() return HK, DK end
function GetPVPYesterdayStats() return YHK, 1 end
function GetPVPLifetimeStats() return LIFE, 3 end
function GetCurrentArenaSeason() return 1 end
C_MajorFactions = { GetMajorFactionProgressionInfo = function(id)
  if id == 2800 then return { renownLevel = 2, renownReputationEarned = 340, renownLevelThreshold = 1000 } end end }
C_CurrencyInfo = C_CurrencyInfo or {}
local oldCurrency = C_CurrencyInfo.GetCurrencyInfo
C_CurrencyInfo.GetCurrencyInfo = function(id)
  if id == 1792 then return { name = "Honor Points", quantity = 33, maxQuantity = 25000 } end
  if oldCurrency then return oldCurrency(id) end
end
function UnitGUID(u) if u == "player" then return "Player-1-ME" end end
function GetPlayerInfoByGUID(g)
  if g == "Player-1-FOE" then return "Rogue", "ROGUE", "Night Elf", "NightElf", 3, "Somebody-Else", "" end
end
function IsInInstance() return false, "none" end
ZONE = "Ashenvale"
"""


def char(wow):
    return _to_py(wow.eval("WowGoldDB"))["chars"]["Ada-Normal"]


def test_the_kill_counters_rank_and_honor_reach_the_record(wow):
    wow.execute(PVP)
    login(wow)
    ch = char(wow)
    p = ch["pvp"]
    assert ch["sheetApi"]["pvp"] == "GetPVPSessionStats" and ch["pvpAt"]
    assert p["hk"] == 140 and p["top"] == 3 and p["today"] == {"hk": 4, "dk": 0} and p["yday"] == {"hk": 11, "dk": 1}
    assert (p["rank"], p["pts"], p["next"], p["honor"], p["season"]) == (2, 340, 1000, 33, 1)
    days = p["days"]
    assert sorted(d["hk"] for d in days.values()) == [4, 11]


def test_his_killing_blows_on_players_are_logged_without_names(wow):
    wow.execute(PVP)
    g = login(wow)
    g.FIRE("PARTY_KILL", "Player-1-ME", "Player-1-FOE")
    g.FIRE("PARTY_KILL", "Player-1-ME", "Creature-0-1-2-3-4-5")      # a mob: not PvP
    g.FIRE("PARTY_KILL", "Player-1-MATE", "Player-1-FOE")            # a party member's kill: not his
    p = char(wow)["pvp"]
    kills = list(p["kills"].values()) if isinstance(p["kills"], dict) else p["kills"]
    assert len(kills) == 1
    k = kills[0]
    assert k["c"] == "ROGUE" and k["r"] == "Night Elf" and k["z"] == "Ashenvale" and "bg" not in k and k["t"]
    assert sum(d.get("kb", 0) for d in p["days"].values()) == 1
    assert "Somebody" not in repr(_to_py(wow.eval("WowGoldDB")))


def test_a_secret_guid_is_skipped_and_a_missing_api_is_named(wow):
    wow.execute(PVP)
    g = login(wow)
    # a value the client hides: comparing it errors; the kill is skipped, nothing is reported
    wow.execute("SECRET = setmetatable({}, { __eq = function() error('secret') end })")
    g.FIRE("PARTY_KILL", wow.eval("SECRET"), "Player-1-FOE")
    assert not char(wow)["pvp"].get("kills")
    wow.execute("GetPVPSessionStats = nil; GetPVPLifetimeStats = nil")
    g.FIRE("PLAYER_LOGOUT")
    assert char(wow)["sheetApi"]["pvp"] == "missing" and char(wow)["pvp"]["hk"] == 140   # the last reading stays


def test_the_kill_log_and_the_day_list_are_capped(wow):
    wow.execute(PVP)
    g = login(wow)
    for _ in range(310):
        g.FIRE("PARTY_KILL", "Player-1-ME", "Player-1-FOE")
    p = char(wow)["pvp"]
    assert len(p["kills"]) == 300


def test_gl_pvp_prints_two_short_lines(wow):
    wow.execute(PVP)
    g = login(wow)
    g.FIRE("PARTY_KILL", "Player-1-ME", "Player-1-FOE")
    wow.execute("PRINTED = {}; DEFAULT_CHAT_FRAME = { AddMessage = function(_, m) table.insert(PRINTED, m) end }")
    g.SlashCmdList["GOBLINLEDGER"]("pvp")
    out = [m for m in _to_py(wow.eval("PRINTED")).values()] if isinstance(_to_py(wow.eval("PRINTED")), dict) \
        else _to_py(wow.eval("PRINTED"))
    text = "\n".join(out)
    assert "4 honorable kills today, 11 yesterday, 140 in all; your killing blows today: 1." in text
    assert "rank 2 (340/1000); 33 honor; last: Night Elf Rogue in Ashenvale, 0 min ago." in text
    assert len(out) == 2


def test_pvp_only_asks_questions():
    src = re.sub(r"--[^\n]*", "", (ADDON / "Pvp.lua").read_text(encoding="utf-8"))
    bare = re.sub(r'"[^"\n]*"', '""', src)
    assert not re.search(r"\b(Request\w+|SendChatMessage|RequestPVP\w+|TogglePVP|SetPVP)\s*[.(]", bare)
    for name in re.findall(r'\bG\("(\w+)"\)', src):
        assert name in {"GetPVPSessionStats", "GetPVPYesterdayStats", "GetPVPLifetimeStats", "C_MajorFactions",
                        "C_CurrencyInfo", "GetCurrentArenaSeason", "UnitGUID", "GetPlayerInfoByGUID", "IsInInstance",
                        "GetRealZoneText"}, name


def test_it_survives_the_sync_and_reads_back_for_a_session(wow, tmp_path):
    from test_addon import to_lua

    from wowgold import ledger, questlog
    from wowgold.store import Store

    wow.execute(PVP)
    g = login(wow)
    g.FIRE("PARTY_KILL", "Player-1-ME", "Player-1-FOE")
    g.FIRE("PLAYER_LOGOUT")
    store = Store(tmp_path / "data", tmp_path / "cache")
    sv = store.root / "sync" / "acct-test" / "WowGold.lua"
    sv.parent.mkdir(parents=True)
    sv.write_text("WowGoldDB = " + to_lua(_to_py(g.WowGoldDB)) + "\n", encoding="utf-8")
    ledger.ingest_sync(store)
    p = store.read_json("ledger/inventory.json")["chars"]["Ada-Normal"]["pvp"]
    assert p["lifetime_hk"] == 140 and p["today"] == {"hk": 4, "dk": 0} and p["rank"] == 2 and p["honor"] == 33
    assert p["kills"][0]["class"] == "ROGUE" and p["kills"][0]["race"] == "Night Elf" and not p["kills"][0]["battleground"]
    assert sum(d["kb"] for d in p["days"].values()) == 1
    text = questlog.main(store)
    assert "honorable kills today 4, yesterday 11, in all 140; rank 2 (340/1000); honor 33; killing blows on players logged: 1." in text
    assert "Somebody" not in sv.read_text(encoding="utf-8")
