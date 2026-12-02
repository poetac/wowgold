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
    assert out[0] == ("Goblin Scout: on (version 0.2.0). It remembers the auction house prices you see: "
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
    assert len(out) == 4 and out[0].startswith("Goblin Scout: /scout: what it holds")
    assert any("never reads sellers' names" in ln for ln in out)
    clear(scout)
    g.SlashCmdList["GOBLINSCOUT"]("scna")
    out = plain(scout)
    assert out[0] == 'Goblin Scout: I don\'t know "scna".' and len(out) == 5


def test_paused_shows_at_login_and_in_status(scout):  # noqa: F811
    g = scout.globals()
    g.SlashCmdList["GOBLINSCOUT"]("off")
    clear(scout)
    g.FIRE("PLAYER_LOGIN")
    g.SlashCmdList["GOBLINSCOUT"]("")
    out = plain(scout)
    assert out[0].startswith("Goblin Scout: installed but paused (version 0.2.0, 0 sightings stored).")
    assert out[1] == "Goblin Scout: Paused: nothing new is recorded. /scout on records again."


def test_addon_compartment_prints_and_shows_a_tooltip(scout):  # noqa: F811
    g = scout.globals()
    clear(scout)
    g.GoblinScout_OnAddonCompartmentClick("WowGoldScout", "LeftButton")
    assert plain(scout)[0].startswith("Goblin Scout: Recording.")
    g.GoblinScout_OnAddonCompartmentEnter("WowGoldScout", g.UIParent)
    tip = list(g.GameTooltip.lines.values())
    assert tip[0] == "Goblin Scout 0.2.0" and tip[-1] == "Click: print this in chat."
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
        assert f"function {fn}(" in (SCOUT / "Scout.lua").read_text(encoding="utf-8")
