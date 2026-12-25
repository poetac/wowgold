"""Goblin Scout as a friend meets it: the login line, /scout and /scout help, the addon compartment, the upload status
the uploader leaves for the game, and a saved file that cannot grow past one Discord upload. The addon runs in the
mocked WoW of test_addon.py (the `scout` fixture of test_contrib.py)."""

import re

import pytest

pytest.importorskip("lupa")

from test_contrib import saved, scout  # noqa: E402,F401  (the fixture)

from wowgold import contrib  # noqa: E402


def lines(lua) -> list[str]:
    return [ln for ln in (lua.globals().PRINTED or "").splitlines() if ln]


def plain(lua) -> list[str]:
    return [re.sub(r"\|c[0-9a-f]{8}|\|r", "", ln) for ln in lines(lua)]


def clear(lua):
    lua.globals().PRINTED = ""


def test_one_login_line_says_it_is_on(scout):  # noqa: F811
    g = scout.globals()
    clear(scout)
    g.FIRE("PLAYER_LOGIN")
    g.FIRE("PLAYER_LOGIN")
    out = plain(scout)
    assert len(out) == 1
    assert out[0] == ("Goblin Scout: on (version 0.3.1). It remembers the auction house prices you see: "
                      "0 sightings stored. /scout for more.")


def test_status_counts_this_session_and_the_stored_file(scout):  # noqa: F811
    g = scout.globals()
    g.FIRE("AUCTION_HOUSE_BROWSE_RESULTS_UPDATED")
    g.FIRE("COMMODITY_SEARCH_RESULTS_UPDATED", 2589)
    clear(scout)
    g.SlashCmdList["GOBLINSCOUT"]("")
    out = plain(scout)
    assert out[0] == "Goblin Scout: Recording. This session: 0 sightings (0 prices)."
    assert out[1].startswith("Goblin Scout: Stored: nothing yet.")
    assert "Goblin Scout: 2 prices just seen are stored when you close the auction house." in out
    assert any("Uploads: none seen on this computer yet" in ln for ln in out)
    assert out[-1] == "Goblin Scout: /scout help lists the commands."

    g.FIRE("AUCTION_HOUSE_CLOSED")
    clear(scout)
    g.SlashCmdList["GOBLINSCOUT"]("status")
    out = plain(scout)
    assert out[0] == "Goblin Scout: Recording. This session: 2 sightings (2 prices)."
    assert re.fullmatch(r"Goblin Scout: Stored: 2 sightings, from \w{3} \d\d \d\d:\d\d to \w{3} \d\d \d\d:\d\d "
                        r"\(the last just now\)\.", out[1])
    assert not any("just seen" in ln or "saved file" in ln for ln in out)


def test_status_reads_what_the_uploader_left(scout):  # noqa: F811
    g = scout.globals()
    scout.execute("GoblinScoutUpload = { t = T - 7200, ok = true, bytes = 12345, note = 'sent' }")
    clear(scout)
    g.SlashCmdList["GOBLINSCOUT"]("")
    assert "Goblin Scout: Last upload: 2 h ago, sent fine (12 KB)." in plain(scout)

    scout.execute("GoblinScoutUpload = { t = T - 600, ok = false, note = 'link_off' }")
    clear(scout)
    g.SlashCmdList["GOBLINSCOUT"]("")
    assert any(ln.startswith("Goblin Scout: Last upload try 10 min ago failed: Discord refused the upload link")
               for ln in plain(scout))
    assert scout.eval("GoblinScout.LoginLine()").endswith("The last upload failed: /scout says why.")

    # a note the addon doesn't know, or one that isn't a plain word, is never printed as it came
    scout.execute("GoblinScoutUpload = { t = T - 60, ok = false, note = '|cffff0000evil|r' }")
    clear(scout)
    g.SlashCmdList["GOBLINSCOUT"]("")
    assert any("failed: unknown error; it tries again every 10 minutes." in ln for ln in plain(scout))
    assert "evil" not in (g.PRINTED or "")


def test_help_and_an_unknown_command(scout):  # noqa: F811
    g = scout.globals()
    clear(scout)
    g.SlashCmdList["GOBLINSCOUT"]("help")
    out = plain(scout)
    assert len(out) == 6 and out[0].startswith("Goblin Scout: /scout: what it holds")
    assert any("never reads sellers' names" in ln for ln in out)
    clear(scout)
    g.SlashCmdList["GOBLINSCOUT"]("scna")
    out = plain(scout)
    assert out[0] == 'Goblin Scout: I don\'t know "scna".' and len(out) == 7


def test_paused_shows_at_login_and_in_status(scout):  # noqa: F811
    g = scout.globals()
    g.SlashCmdList["GOBLINSCOUT"]("off")
    clear(scout)
    g.FIRE("PLAYER_LOGIN")
    g.SlashCmdList["GOBLINSCOUT"]("")
    out = plain(scout)
    assert out[0].startswith("Goblin Scout: installed but paused (version 0.3.1, 0 sightings stored).")
    assert out[1] == "Goblin Scout: Paused: nothing new is recorded. /scout on records again."


def test_addon_compartment_prints_and_shows_a_tooltip(scout):  # noqa: F811
    g = scout.globals()
    clear(scout)
    g.GoblinScout_OnAddonCompartmentClick("WowGoldScout", "LeftButton")
    assert plain(scout)[0].startswith("Goblin Scout: Recording.")
    g.GoblinScout_OnAddonCompartmentEnter("WowGoldScout", g.UIParent)
    tip = list(g.GameTooltip.lines.values())
    assert tip[0] == "Goblin Scout 0.3.1" and tip[-1] == "Click: print this in chat."
    assert not any(str(t).startswith("/scout") for t in tip)
    g.GoblinScout_OnAddonCompartmentLeave()
    assert not g.GameTooltip.shown


def test_the_saved_file_stays_under_its_cap(scout):  # noqa: F811
    """A friend who plays for weeks with a huge house: the file is cut to the newest sightings within MAX_BYTES (far
    under Discord's 10 MB), and nothing older than KEEP_DAYS survives a login."""
    g = scout.globals()
    S = g.GoblinScout
    row = ";".join(f"{i}:{1000 + i}:20:3" for i in range(2000, 3500))          # 1500 items, about 25 KB
    scout.execute(f"""
      local DB = WowGoldScoutDB
      DB.obs = {{}}
      DB.obs[1] = {{ t = T - 8 * 86400, k = "browse", d = "2447:1:1:0", n = 1 }}   -- too old
      for i = 1, 600 do
        table.insert(DB.obs, {{ t = T - 3600 + i, k = (i % 50 == 0) and "full" or "browse", z = "Orgrimmar",
                               d = "{row}", n = 1500 }})
      end
      for i = 1, 40 do table.insert(DB.bugs, {{ u = tostring(i), t = T, text = string.rep("x", 1000) }}) end
    """)
    S.InitDB()
    db = g.WowGoldScoutDB
    n = len(db.obs)
    assert 0 < n <= S.MAX_OBS and len(db.bugs) == S.MAX_BUGS
    assert db.obs[n].t == g.T - 3600 + 600                     # the newest is kept
    assert all(db.obs[i].t < db.obs[i + 1].t for i in range(1, n))
    assert S.Bytes() <= S.MAX_BYTES + 25_000
    text = saved(scout)
    assert len(text.encode()) <= S.MAX_BYTES * 1.1 < contrib.MAX_FILE_BYTES
    fulls = sum(1 for i in range(1, n + 1) if db.obs[i].k == "full")
    assert fulls <= S.MAX_FULL

    clear(scout)
    g.SlashCmdList["GOBLINSCOUT"]("")
    assert any("The saved file is about" in ln and "of its 3.0 MB cap" in ln for ln in plain(scout))


def test_a_full_scan_that_breaks_halfway_is_not_stuck(scout):  # noqa: F811
    g = scout.globals()
    scout.execute("""
      BROKEN = true
      local real = C_AuctionHouse.GetReplicateItemInfo
      C_AuctionHouse.GetReplicateItemInfo = function(i)
        if BROKEN and i == 1 then error("the list changed") end
        return real(i)
      end
    """)
    g.FIRE("REPLICATE_ITEM_LIST_UPDATE")
    assert not g.GoblinScout.reading
    scout.execute("BROKEN = false; T = T + 301")
    g.FIRE("REPLICATE_ITEM_LIST_UPDATE")
    db = contrib.parse_file(saved(scout))
    assert [o["k"] for o in db["obs"]] == ["full"]
    assert g.GoblinScout.session.snaps == 1


def test_the_shipped_upload_file_says_nothing():
    from test_contrib import SCOUT

    src = (SCOUT / "Upload.lua").read_text(encoding="utf-8")
    code = [ln for ln in src.splitlines() if ln.strip() and not ln.startswith("--")]
    assert code == ["GoblinScoutUpload = nil"]
    toc = (SCOUT / "WowGoldScout.toc").read_text(encoding="utf-8")
    for fn in ("GoblinScout_OnAddonCompartmentClick", "GoblinScout_OnAddonCompartmentEnter",
               "GoblinScout_OnAddonCompartmentLeave"):
        assert f": {fn}" in toc
        src = (SCOUT / "Scout.lua").read_text(encoding="utf-8")
        assert f"function {fn}(" in src or f"\n{fn} = S.Guard(" in src   # guarded: an error never reaches the game


# ------------------------------------------------------------------------------------------ prices it gives back
def strip(s) -> str:
    return re.sub(r"\|c[0-9a-f]{8}|\|r", "", str(s))


# Linen Cloth (2589) seen on five market days, newest two hours ago; one day somebody dumped it at 50c.
HISTORY = """
  WowGoldScoutDB.obs = {
    { t = T - 4 * 86400, k = "full",   d = "2589:50:900:3;2447:1250:80:3", n = 2 },
    { t = T - 3 * 86400, k = "browse", d = "2589:470:200:0", n = 1 },
    { t = T - 2 * 86400, k = "browse", d = "2589:500:200:0", n = 1 },
    { t = T - 86400 - 60, k = "commodity", d = "2589:520:200:4", n = 1 },
    { t = T - 86400, k = "commodity", d = "2589:480:200:4", n = 1 },
    { t = T - 7200, k = "browse", d = "2589:449:150:0", n = 1 },
  }
  GoblinScout.InitDB()
"""


def tip_lines(lua, item):
    """A new hover: the game clears the tooltip (OnTooltipCleared) and shows the item."""
    lua.execute("GameTooltip.lines = {}; if GameTooltip.scripts.OnTooltipCleared then "
                "GameTooltip.scripts.OnTooltipCleared(GameTooltip) end")
    lua.execute(f"TOOLTIP_CB(GameTooltip, {{ id = {item} }})")
    return [strip(t) for t in (lua.eval("GameTooltip.lines") or {}).values()]


def test_tooltip_shows_the_lowest_seen_and_the_usual_price(scout):  # noqa: F811
    scout.execute(HISTORY)
    assert tip_lines(scout, 2589) == ["Scout: lowest seen 4s 49c (2 h ago)", "  usual 4s 70c over 5 days"]
    # coin-colored letters, like the game's money
    raw = scout.eval("GameTooltip.lines[1]")
    assert "4|cffc3cad6s|r 49|cffcf8a55c|r" in raw and "|cffc9a227Scout|r" in raw
    # seen on one day only: no usual price yet
    assert tip_lines(scout, 2447) == ["Scout: lowest seen 12s 50c (4 days ago)"]
    assert scout.eval("GoblinScout.Money(1234567)") == "123|cffe0b443g|r 45|cffc3cad6s|r"
    assert strip(scout.eval("GoblinScout.Money(7)")) == "7c" and scout.eval("GoblinScout.Money(0)") == "—"


def test_tooltip_line_is_added_once_per_tooltip(scout):  # noqa: F811
    g = scout.globals()
    scout.execute(HISTORY)
    assert list(g.GoblinScout.tooltipHooks.values()) == ["TooltipDataProcessor", "OnTooltipSetItem"]
    scout.execute("""
      GameTooltip.GetItem = function() return "Linen Cloth", "|cffffffff|Hitem:2589::::::::|h[Linen Cloth]|h|r" end
      GameTooltip.lines = {}
      TOOLTIP_CB(GameTooltip, { id = 2589 })
      TOOLTIP_CB(GameTooltip, { id = 2589 })                 -- the game reports the item again
      GameTooltip.scripts.OnTooltipSetItem(GameTooltip)      -- and the older hook fires as well
    """)
    assert len([t for t in g.GameTooltip.lines.values() if "Scout" in t]) == 1
    assert len(g.GameTooltip.lines) == 2
    # the tooltip is cleared and shows the item again (a new hover): the line comes back, once
    scout.execute("GameTooltip.scripts.OnTooltipCleared(GameTooltip); GameTooltip.lines = {}; TOOLTIP_CB(GameTooltip, { id = 2589 })")
    assert len(g.GameTooltip.lines) == 2
    # another item on the same tooltip gets its own line
    assert tip_lines(scout, 2447) == ["Scout: lowest seen 12s 50c (4 days ago)"]


def test_items_never_seen_get_no_line_and_price_says_so(scout):  # noqa: F811
    g = scout.globals()
    scout.execute(HISTORY)
    assert tip_lines(scout, 4375) == []
    scout.execute("GameTooltip.lines = {}; TOOLTIP_CB(GameTooltip, nil); TOOLTIP_CB(GameTooltip, { id = 'x' })")
    assert not list(g.GameTooltip.lines.values())
    clear(scout)
    g.SlashCmdList["GOBLINSCOUT"]("price |cffffffff|Hitem:4375::::::::|h[Small Flame Sac]|h|r")
    assert plain(scout) == ["Goblin Scout: Small Flame Sac: not seen at the auction house in the last 7 days."]


def test_the_tips_switch_is_saved_and_defaults_on(scout):  # noqa: F811
    g = scout.globals()
    scout.execute(HISTORY)
    assert g.WowGoldScoutDB.tips is True
    clear(scout)
    g.SlashCmdList["GOBLINSCOUT"]("tips off")
    assert g.WowGoldScoutDB.tips is False and plain(scout)[0].startswith("Goblin Scout: tooltips off")
    assert tip_lines(scout, 2589) == []
    g.GoblinScout.InitDB()                                    # a /reload keeps it off
    assert g.WowGoldScoutDB.tips is False and tip_lines(scout, 2589) == []
    clear(scout)
    g.SlashCmdList["GOBLINSCOUT"]("tips")
    assert plain(scout) == ["Goblin Scout: tooltips are off. /scout tips on shows the lowest price you saw on items."]
    g.SlashCmdList["GOBLINSCOUT"]("tips ON")
    assert g.WowGoldScoutDB.tips is True and len(tip_lines(scout, 2589)) == 2
    # /scout price works whatever the switch says
    g.SlashCmdList["GOBLINSCOUT"]("tips off")
    clear(scout)
    g.SlashCmdList["GOBLINSCOUT"]("price 2589")
    assert plain(scout)[0].endswith(": lowest seen 4s 49c (2 h ago); usual 4s 70c over 5 days.")
    clear(scout)
    g.SlashCmdList["GOBLINSCOUT"]("help")
    assert any("/scout tips off" in ln for ln in plain(scout)) and any("/scout price" in ln for ln in plain(scout))


def test_price_finds_links_ids_and_names(scout):  # noqa: F811
    g = scout.globals()
    scout.execute(HISTORY)
    scout.execute("""
      GetItemInfo = function(x)
        if x == "Linen Cloth" or x == 2589 then return "Linen Cloth", "|cffffffff|Hitem:2589::::::::|h[Linen Cloth]|h|r" end
      end
    """)
    want = "Goblin Scout: Linen Cloth: lowest seen 4s 49c (2 h ago); usual 4s 70c over 5 days."
    for arg in ("|cffffffff|Hitem:2589::::::::|h[Linen Cloth]|h|r", "Linen Cloth", "2589", "  #2589 "):
        clear(scout)
        g.SlashCmdList["GOBLINSCOUT"]("price " + arg)
        assert plain(scout) == [want], arg
    clear(scout)
    g.SlashCmdList["GOBLINSCOUT"]("price Peacebloom")
    assert plain(scout)[0].startswith('Goblin Scout: I can\'t find "Peacebloom". Shift-click the item')
    clear(scout)
    g.SlashCmdList["GOBLINSCOUT"]("price")
    assert plain(scout)[0].startswith("Goblin Scout: Which item?")


def test_a_hover_reads_an_index_not_the_saved_file(scout):  # noqa: F811
    """The index is built once, on the first hover; what is seen later joins it without a rebuild, and prices just
    seen (not stored until the auction house closes) already show."""
    g = scout.globals()
    S = g.GoblinScout
    scout.execute(HISTORY)
    assert S.indexBuilds is None                               # nothing is read at login
    for _ in range(50):
        tip_lines(scout, 2589)
    assert S.indexBuilds == 1
    scout.execute("COMMODITY = { [2589] = { { unitPrice = 401, quantity = 20 } } }")
    g.FIRE("COMMODITY_SEARCH_RESULTS_UPDATED", 2589)
    assert tip_lines(scout, 2589)[0] == "Scout: lowest seen 4s 1c (just now)"
    g.FIRE("AUCTION_HOUSE_CLOSED")
    scout.execute("T = T + 600")
    assert tip_lines(scout, 2589)[0] == "Scout: lowest seen 4s 1c (10 min ago)"
    g.FIRE("REPLICATE_ITEM_LIST_UPDATE")                       # a Full Scan: 2447 at 25000 / 20 and 6000 / 5
    assert tip_lines(scout, 2447)[0] == "Scout: lowest seen 12s (just now)"
    assert S.indexBuilds == 1
    S.InitDB()                                                 # a /reload starts a fresh one
    tip_lines(scout, 2589)
    assert S.indexBuilds == 2


@pytest.mark.parametrize("old", [
    # Scout 0.1: no tips, no bugs, and a snapshot or two the addon can't read
    'WowGoldScoutDB = { v = 1, id = "s-00ff00ff", addon = "0.1.0", obs = { { t = T - 3600, k = "browse", '
    'd = "2589:449:10:0;junk;:5:;2447:0:1:0" }, "x", { t = "soon", d = "2589:1:1:1" }, { t = T - 60, k = "item" } } }',
    # Scout 0.2.0: a paused install with bugs and no tips key
    'WowGoldScoutDB = { v = 1, id = "s-12345678", addon = "0.2.0", paused = true, bugs = {}, obs = { { t = T - 3600, '
    'k = "full", d = "2589:449:10:3", n = 1, a = 1 } } }',
    'WowGoldScoutDB = {}',
    'WowGoldScoutDB = nil',
    'WowGoldScoutDB = { obs = "broken", tips = "yes" }',
])
def test_old_and_empty_saved_files(scout, old):  # noqa: F811
    g = scout.globals()
    scout.execute(old)
    g.GoblinScout.InitDB()
    db = g.WowGoldScoutDB
    assert db.tips is True and db.addon == "0.3.1"
    lines = tip_lines(scout, 2589)
    if "449" in old:
        assert lines == ["Scout: lowest seen 4s 49c (60 min ago)"]
    else:
        assert lines == []
    assert tip_lines(scout, 2447) == []                        # a zero price is never shown
    clear(scout)
    g.SlashCmdList["GOBLINSCOUT"]("price 2589")
    assert len(plain(scout)) == 1


def test_scout_and_goblin_ledger_share_a_tooltip():
    """Both addons in one client, each with its own post-call: each adds its own lines once, in load order."""
    from test_addon import ADDON, MOCK, QUEST_DATA, _load, addon_files, compile_chunk, login
    from test_contrib import SCOUT

    try:
        from lupa.lua51 import LuaRuntime
    except ImportError:  # pragma: no cover
        from lupa import LuaRuntime
    lua = LuaRuntime(unpack_returned_tuples=True)
    lua.execute(MOCK)
    lua.execute("""
      CALLS = {}
      TooltipDataProcessor.AddTooltipPostCall = function(kind, fn) table.insert(CALLS, fn) end
      TOOLTIP_CB = function(tip, data) for _, fn in ipairs(CALLS) do fn(tip, data) end end
    """)
    ns = lua.table()
    for f in addon_files():
        _load(lua, ADDON / f, ns)
    compile_chunk(lua, (SCOUT / "Scout.lua").read_text(encoding="utf-8"), "Scout.lua")("WowGoldScout", lua.table())
    lua.execute(QUEST_DATA + "WowGoldData.prices = { [2589] = { m = 500 } }")
    login(lua)
    lua.globals().FIRE("ADDON_LOADED", "WowGoldScout")
    lua.execute(HISTORY)
    tip = tip_lines(lua, 2589)
    assert tip == ["Goblin Ledger market=5s", "Scout: lowest seen 4s 49c (2 h ago)", "  usual 4s 70c over 5 days"]
    lua.execute("TOOLTIP_CB(GameTooltip, { id = 2589 })")      # reported again: Scout adds nothing more
    tip = [strip(t) for t in lua.eval("GameTooltip.lines").values()]
    assert sum(1 for t in tip if t.startswith("Scout:")) == 1


def test_a_client_without_tooltip_data_uses_the_older_hooks():
    """No TooltipDataProcessor: GameTooltip and ItemRefTooltip (a link clicked in chat) are hooked by OnTooltipSetItem."""
    from test_addon import MOCK, compile_chunk
    from test_contrib import SCOUT

    try:
        from lupa.lua51 import LuaRuntime
    except ImportError:  # pragma: no cover
        from lupa import LuaRuntime
    lua = LuaRuntime(unpack_returned_tuples=True)
    lua.execute(MOCK)
    lua.execute("""
      TooltipDataProcessor = nil
      ItemRefTooltip = CreateFrame("GameTooltip", "ItemRefTooltip", UIParent)
      ItemRefTooltip.GetItem = function() return "Linen Cloth", "|cffffffff|Hitem:2589::::::::|h[Linen Cloth]|h|r" end
    """)
    compile_chunk(lua, (SCOUT / "Scout.lua").read_text(encoding="utf-8"), "Scout.lua")("WowGoldScout", lua.table())
    g = lua.globals()
    g.FIRE("ADDON_LOADED", "WowGoldScout")
    lua.execute(HISTORY)
    assert list(g.GoblinScout.tooltipHooks.values()) == ["OnTooltipSetItem", "OnTooltipSetItem"]
    lua.execute("ItemRefTooltip.scripts.OnTooltipSetItem(ItemRefTooltip); ItemRefTooltip.scripts.OnTooltipSetItem(ItemRefTooltip)")
    assert [strip(t) for t in g.ItemRefTooltip.lines.values()] == ["Scout: lowest seen 4s 49c (2 h ago)",
                                                                    "  usual 4s 70c over 5 days"]


# ------------------------------------------------------------------------------- the game's addon meter (0.3.1)
# The game times every addon each frame and warns about one that takes too long; on Dec 20, 2026 the owner's Scout
# was found disabled on both characters. These run the work the way the game does: timers wait for a later frame and
# a clock that moves 1 ms each time it is read.
SLOW_GAME = """
  FRAME_QUEUE, MS = {}, 0
  function debugprofilestop() MS = MS + 1; return MS end
  C_Timer.After = function(d, fn) table.insert(FRAME_QUEUE, fn) end
  function NEXT_FRAME()
    local q = FRAME_QUEUE; FRAME_QUEUE = {}
    for _, fn in ipairs(q) do fn() end
    return #q
  end
  function RUN_FRAMES() local n = 0; while NEXT_FRAME() > 0 do n = n + 1 end; return n end
  BROWSE_READS = 0
  local real = C_AuctionHouse.GetBrowseResults
  C_AuctionHouse.GetBrowseResults = function() BROWSE_READS = BROWSE_READS + 1; return real() end
"""


def test_a_browse_list_arriving_in_pages_is_read_once_a_slice_per_frame(scout):  # noqa: F811
    g = scout.globals()
    scout.execute(SLOW_GAME)
    scout.execute("""
      BROWSE = {}
      for i = 1, 3000 do BROWSE[i] = { itemKey = { itemID = 1000 + i, itemSuffix = 0 }, minPrice = 100 + i,
                                       totalQuantity = 5 } end
    """)
    for _ in range(30):                        # the list arrives in pages: one event per page
        g.FIRE("AUCTION_HOUSE_BROWSE_RESULTS_ADDED")
    g.FIRE("AUCTION_HOUSE_BROWSE_RESULTS_UPDATED")
    assert g.BROWSE_READS == 0                 # nothing read inside the events themselves
    frames = g.RUN_FRAMES()
    assert g.BROWSE_READS == 1                 # 0.3.0 read the whole list at every page
    assert frames >= 3000 // g.GoblinScout.CHUNK
    g.FIRE("AUCTION_HOUSE_CLOSED")
    db = contrib.parse_file(saved(scout))
    assert [o["n"] for o in db["obs"]] == [3000]


def test_a_full_scan_and_the_price_index_never_take_a_whole_frame(scout):  # noqa: F811
    g = scout.globals()
    S = g.GoblinScout
    scout.execute(SLOW_GAME)
    scout.execute("""
      REPLICATE = {}
      for i = 1, 5000 do REPLICATE[i] = { 1000 + (i % 700), 1, 100 + i, "x" } end
      READS, MOST = 0, 0
      local real = C_AuctionHouse.GetReplicateItemInfo
      C_AuctionHouse.GetReplicateItemInfo = function(i) READS = READS + 1; return real(i) end
      local next_frame = NEXT_FRAME
      function NEXT_FRAME() READS = 0; local n = next_frame(); MOST = math.max(MOST, READS); return n end
    """)
    g.FIRE("REPLICATE_ITEM_LIST_UPDATE")       # the first slice runs in the event
    assert g.READS <= S.CHUNK and S.reading
    g.RUN_FRAMES()
    assert not S.reading and g.MOST <= S.CHUNK
    assert S.session.snaps == 1

    # a /reload: the index is built over several frames, and a hover meanwhile shows what it has so far
    S.InitDB()
    S.INDEX_ROWS = 50
    g.FIRE("PLAYER_LOGIN")
    assert S.indexBuilds is None               # not during the loading screen
    g.NEXT_FRAME()                             # ten seconds later
    assert S.indexBuilds == 1 and not S.indexReady
    g.RUN_FRAMES()
    assert S.indexReady and S.indexBuilds == 1
    assert tip_lines(scout, 1001)[0].startswith("Scout: lowest seen")


def test_status_says_what_the_games_addon_meter_reads(scout):  # noqa: F811
    g = scout.globals()
    g.SlashCmdList["GOBLINSCOUT"]("")
    assert not any("addon meter" in ln for ln in plain(scout))      # a client without one: no line
    scout.execute("""
      Enum = Enum or {}
      Enum.AddOnProfilerMetric = { RecentAverageTime = 1, PeakTime = 4 }
      C_AddOnProfiler = { GetAddOnMetric = function(name, m)
        assert(name == "WowGoldScout"); return m == 1 and 0.034 or 2.6 end }
    """)
    clear(scout)
    g.SlashCmdList["GOBLINSCOUT"]("")
    assert ("Goblin Scout: The game's addon meter: 0.03 ms a frame lately, 3 ms at its worst this session."
            in plain(scout))
