"""Friends' auction house sightings (Goblin Scout) and bug reports: the addon in a mocked WoW, the ingestion, the
issue filing and Nixxle's side. No network: Discord, GitHub and the download are faked."""

import re
from datetime import datetime, timezone
from pathlib import Path

import pytest

from wowgold import bugs, contrib, ledger
from wowgold.luaparse import to_lua
from wowgold.store import Store

REPO = Path(__file__).resolve().parents[1]
SCOUT = REPO / "addon" / "WowGoldScout"
NOW = datetime(2026, 12, 2, 18, 0, tzinfo=timezone.utc)
T = int(NOW.timestamp()) - 3600


@pytest.fixture
def store(tmp_path):
    return Store(tmp_path / "data", tmp_path / "cache")


def scout_file(obs, bug_list=None, sid="s-1a2b3c4d"):
    return "WowGoldScoutDB = " + to_lua({"v": 1, "id": sid, "obs": obs, "bugs": bug_list or []}) + "\n"


def snap(t=T, k="full", d="2447:1250:80:3;2589:9:400:12", r="Normal", f="Horde", z="Orgrimmar"):
    return {"t": t, "k": k, "r": r, "f": f, "z": z, "d": d}


# ------------------------------------------------------------------------------------------ the addon
lupa = pytest.importorskip("lupa")


@pytest.fixture
def scout():
    from test_addon import MOCK, compile_chunk

    try:
        from lupa.lua51 import LuaRuntime
    except ImportError:
        from lupa import LuaRuntime
    lua = LuaRuntime(unpack_returned_tuples=True)
    lua.execute(MOCK)
    lua.execute(r"""
      function GetRealmName() return "" end   -- Forever names no realm (the owner's synced characters, Dec 2026)
      BROWSE = { { itemKey = { itemID = 2447, itemSuffix = 0 }, minPrice = 1250, totalQuantity = 80 },
                 { itemKey = { itemID = 15000, itemSuffix = 1200 }, minPrice = 99, totalQuantity = 1 } }
      COMMODITY = { [2589] = { { unitPrice = 9, quantity = 300 }, { unitPrice = 11, quantity = 100 } } }
      -- the whole house: item, count, buyout and (never read) the seller
      REPLICATE = { { 2447, 20, 25000, "Sellername" }, { 2447, 5, 6000, "Othername" }, { 2589, 200, 1800, "Third" } }
      C_AuctionHouse.GetBrowseResults = function() return BROWSE end
      C_AuctionHouse.GetNumCommoditySearchResults = function(id) return #(COMMODITY[id] or {}) end
      C_AuctionHouse.GetCommoditySearchResultInfo = function(id, i) return COMMODITY[id][i] end
      C_AuctionHouse.GetNumReplicateItems = function() return #REPLICATE end
      C_AuctionHouse.GetReplicateItemInfo = function(i)
        local r = REPLICATE[i + 1]   -- the game counts from 0
        return "name", nil, r[2], 1, true, 1, 0, 0, 0, r[3], 0, false, nil, r[4], r[4], 0, r[1], true
      end
    """)
    ns = lua.table()
    compile_chunk(lua, (SCOUT / "Scout.lua").read_text(encoding="utf-8"), "Scout.lua")("WowGoldScout", ns)
    g = lua.globals()
    g.FIRE("ADDON_LOADED", "WowGoldScout")
    return lua


def saved(lua) -> str:
    from test_addon import _to_py

    return "WowGoldScoutDB = " + to_lua(_to_py(lua.globals().WowGoldScoutDB)) + "\n"


def test_toc_lists_the_scout_and_its_own_saved_variables():
    toc = (SCOUT / "WowGoldScout.toc").read_text(encoding="utf-8")
    assert "SavedVariables: WowGoldScoutDB" in toc and "Interface: 16001" in toc
    files = [ln.strip() for ln in toc.splitlines() if ln.strip() and not ln.startswith("#")]
    assert files == sorted(p.name for p in SCOUT.glob("*.lua"))


def test_scout_remembers_what_the_game_showed_and_never_a_seller(scout, store):
    g = scout.globals()
    g.FIRE("AUCTION_HOUSE_BROWSE_RESULTS_UPDATED")
    g.FIRE("COMMODITY_SEARCH_RESULTS_UPDATED", 2589)
    g.FIRE("REPLICATE_ITEM_LIST_UPDATE")
    g.FIRE("REPLICATE_ITEM_LIST_UPDATE")          # the same scan again within minutes: read once
    g.FIRE("PLAYER_LOGOUT")
    text = saved(scout)
    assert "Sellername" not in text and "Othername" not in text and "Ada" not in text
    db = contrib.parse_file(text)
    assert re.fullmatch(r"s-[0-9a-f]{8}", db["id"])
    kinds = sorted(o["k"] for o in db["obs"])
    assert kinds == ["browse", "commodity", "full"]
    full = next(o for o in db["obs"] if o["k"] == "full")
    assert full["d"] == "2447:1200:25:2;2589:9:200:1" and full.get("r", "") == "" and full["f"] == "Horde"
    browse = next(o for o in db["obs"] if o["k"] == "browse")
    assert browse["d"] == "2447:1250:80:0"          # the suffixed piece of gear is left out
    assert next(o for o in db["obs"] if o["k"] == "commodity")["d"] == "2589:9:400:2"
    rows, refused = contrib.snapshots(db, "ember", datetime.fromtimestamp(1764300000 + 60, timezone.utc))
    assert {r["house"] for r in rows} == {114} and not refused


def test_scout_bug_report_and_pause(scout):
    g = scout.globals()
    g.SlashCmdList["GOBLINSCOUT"]("bug prices stopped saving after a reload")
    g.SlashCmdList["GOBLINSCOUT"]("off")
    g.FIRE("AUCTION_HOUSE_BROWSE_RESULTS_UPDATED")
    g.FIRE("PLAYER_LOGOUT")
    db = contrib.parse_file(saved(scout))
    assert db["paused"] is True and not db["obs"]
    assert db["bugs"][0]["text"] == "prices stopped saving after a reload" and db["bugs"][0]["build"] == "70399"
    assert "No uploader? Paste this in the Discord channel: bug prices stopped" in g.PRINTED


def test_the_scout_never_acts_in_the_game():
    src = (SCOUT / "Scout.lua").read_text(encoding="utf-8")
    forbidden = re.compile(r"\b(PlaceBid|PostItem|PostCommodity|CancelAuction|StartCommoditiesPurchase|ConfirmCommoditiesPurchase|"
                           r"SendMail|SendChatMessage|UseContainerItem|ReplicateItems|SendBrowseQuery|SendSearchQuery|"
                           r"QueryAuctionItems|RunMacroText|CastSpellByName)\s*\(")
    assert not forbidden.search(src)
    assert "ownerFullName" not in re.sub(r"--.*", "", src)   # the seller is skipped positionally, never named


def test_ledger_bug_report_is_saved_with_context_and_a_line_to_paste(tmp_path):
    from test_addon import MOCK, ADDON, addon_files, _load, _to_py

    try:
        from lupa.lua51 import LuaRuntime
    except ImportError:
        from lupa import LuaRuntime
    lua = LuaRuntime(unpack_returned_tuples=True)
    lua.execute(MOCK)
    lua.execute("""
      StaticPopupDialogs = {}
      SHOWN = {}
      function StaticPopup_Show(name, a, b, data) table.insert(SHOWN, { name = name, data = data }) end
    """)
    ns = lua.table()
    for f in addon_files():
        _load(lua, ADDON / f, ns)
    g = lua.globals()
    g.FIRE("ADDON_LOADED", "WowGold")
    g.FIRE("PLAYER_LOGIN")
    g.SlashCmdList["GOBLINLEDGER"]("bug")                    # no text: opens the window
    assert g.SHOWN[1].name == "GOBLIN_LEDGER_BUG"
    g.WowGold.ReportError(g.WowGold, "wagers", "attempt to index a nil value")
    g.SlashCmdList["GOBLINLEDGER"]("bug the wagers page is empty @everyone")
    db = _to_py(g.WowGoldDB)
    r = db["bugs"][0]
    assert r["text"] == "the wagers page is empty @everyone" and r["v"] == "0.11.0" and r["build"] == "70399"
    assert r["errors"] == ["wagers: attempt to index a nil value"] and r["addon"] == "ledger"
    copy = g.SHOWN[2]
    assert copy.name == "GOBLIN_LEDGER_BUG_COPY" and copy.data.startswith("bug the wagers page is empty")
    assert "errors: wagers: attempt to index a nil value" in copy.data
    # the dialog's own Save goes the same way
    class Box:
        def GetText(self):
            return "second report from the window"
    dlg = g.StaticPopupDialogs["GOBLIN_LEDGER_BUG"]
    dlg.OnAccept(lua.table_from({"editBox": Box()}))
    assert _to_py(g.WowGoldDB)["bugs"][1]["text"] == "second report from the window"


# ------------------------------------------------------------------------------------------ ingestion
def test_a_file_sent_twice_and_two_friends_overlapping(store):
    a = scout_file([snap(), snap(t=T + 30, k="browse", d="2447:1240:70:0")])
    r1 = contrib.ingest_text(store, a, "ember", now=NOW)
    assert r1["added"] == 3 and r1["snapshots"] == 2
    assert contrib.ingest_text(store, a, "ember", now=NOW).get("duplicate")          # same file: not read again
    # the next upload holds the old snapshots too (the addon keeps 7 days): only the new rows are stored
    a2 = scout_file([snap(), snap(t=T + 30, k="browse", d="2447:1240:70:0"), snap(t=T + 900, k="commodity", d="2447:1300:60:4")])
    assert contrib.ingest_text(store, a2, "ember", now=NOW)["added"] == 1
    # a second friend at the same house in the same minute
    b = scout_file([snap(t=T + 10, d="2447:1230:80:3")], sid="s-99999999")
    assert contrib.ingest_text(store, b, "flint", now=NOW)["added"] == 1
    day = contrib.market_day(datetime.fromtimestamp(T, timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"))
    df = contrib.load(store, 114, [day])
    assert len(df) == 5 and set(df["who"]) == {"ember", "flint"}
    v = contrib.view(df, bucket_minutes=15)
    first = v[(v["item"] == 2447)].iloc[0]
    assert first["min"] == 1230 and first["contributors"] == 2 and first["sightings"] == 3
    st = store.read_json(contrib.STATE)
    assert st["who"]["ember"]["files"] == 2 and st["who"]["ember"]["rows"] == 4 and st["who"]["flint"]["rows"] == 1


def test_what_is_refused_and_where_a_sighting_belongs(store):
    obs = [snap(t=T - 9 * 86400),                                  # older than the addon keeps
           snap(t=T + 86400),                                      # in the future
           snap(r="Moonshine"),                                    # a ruleset nobody mapped
           snap(r="", t=T + 5, d="4306:500:40:2"),                 # Forever names no realm: the default ruleset
           snap(f="Alliance", d="2447:1250:80:3"),                 # Alliance Normal
           snap(z="Booty Bay", d="2589:9:400:12"),                 # a neutral auctioneer: Blackwater
           snap(d="2447:0:80:3;x:1:2:3;2589:99999999999:1:1;14047:300:20:2")]   # bad rows dropped, the good one kept
    rep = contrib.ingest_text(store, scout_file(obs), "ember", now=NOW)
    assert rep["refused"] == {"too old": 1, "in the future": 1, "unknown house": 1, "bad row": 3}
    day = contrib.market_day(datetime.fromtimestamp(T, timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"))
    assert list(contrib.load(store, 111, [day])["item"]) == [2447]
    assert list(contrib.load(store, 117, [day])["item"]) == [2589]
    assert sorted(contrib.load(store, 114, [day])["item"]) == [4306, 14047]
    rp = {"default_ruleset": "Normal", "contributors": [{"alias": "ember", "ruleset": "RP"}]}
    assert contrib.house_for("", "Horde", "Orgrimmar", rp, contrib.ruleset_for(rp, "ember")) == 120
    assert contrib.house_for("", "Alliance", "Booty Bay", rp, contrib.ruleset_for(rp, "flint")) == 117
    bad = contrib.ingest_text(store, "this is not lua {{{", "ember", now=NOW)
    assert bad.get("error") and store.read_json(contrib.STATE)["who"]["ember"]["last_error"]


def test_agreement_flags_a_contributor_whose_prices_are_not_the_houses(store):
    import pandas as pd

    ts = pd.Timestamp(datetime.fromtimestamp(T, timezone.utc))
    hourly = pd.DataFrame({"ts": [ts, ts], "item": [2447, 2589], "min": [1250, 9]})
    df = pd.DataFrame({"ts": [ts + pd.Timedelta(minutes=10)] * 4, "item": [2447, 2589, 2447, 2589],
                       "min": [1250, 9, 400, 3], "who": ["ember", "ember", "liar", "liar"], "kind": "full",
                       "qty": 1, "n": 1})
    a = contrib.agreement(df, hourly).set_index("who")
    assert a.loc["ember", "median_ratio"] == 1 and a.loc["ember", "within_5pct"] == 1
    assert a.loc["liar", "median_ratio"] < 0.5 and a.loc["liar", "within_5pct"] == 0


def test_the_owners_scout_file_comes_in_with_the_sync_and_old_files_are_pruned(store):
    d = store.root / "sync" / "acct-0a1b2c3d"
    d.mkdir(parents=True)
    (d / "WowGoldScout.lua").write_text(scout_file([snap()], [{"u": "1-ab", "t": T, "text": "scout broke", "v": "0.1.0",
                                                                "addon": "scout"}]), encoding="utf-8")
    rep = contrib.ingest_synced(store, now=NOW)
    assert rep == {"files": 1, "added": 2, "bugs": 1, "errors": []}
    assert contrib.ingest_synced(store, now=NOW)["files"] == 0
    assert bugs.pending(store)[0]["who"] == "owner" and bugs.pending(store)[0]["source"] == "sync"
    old = contrib.obs_path(store.root, 114, "2026-10-01")
    old.parent.mkdir(parents=True)
    old.write_text("ts,item,min,qty,n,kind,who\n", encoding="utf-8")
    assert contrib.prune(store, "2026-12-02", 30) == 1 and not old.parent.exists()


def test_contributors_config_is_checked():
    from wowgold.configcheck import contributors_errors

    assert contributors_errors({"contributors": [{"alias": "owner"}, {"alias": "ember", "webhook": "123456789012345678"}]}) == []
    errs = contributors_errors({"contributors": [
        {"alias": "Ember Smith"}, {"alias": "x1", "webhook": "https://discord.com/api/webhooks/123456789012345678/abc"},
        {"alias": "x1"}]})
    assert any("alias 'Ember Smith'" in e for e in errs) and any("numeric id only" in e for e in errs)
    assert any("listed twice" in e for e in errs)
    cfg = {"contributors": [{"alias": "ember", "webhook": "123", "active": True},
                            {"alias": "gone", "webhook": "456", "active": False}]}
    assert contrib.who_for(cfg, webhook_id="123") == "ember" and contrib.who_for(cfg, webhook_id="456") is None
    assert contrib.who_for(cfg, webhook_id="789") is None


# ------------------------------------------------------------------------------------------ bug reports
def test_a_game_report_reaches_the_inbox_once(store):
    d = store.root / "sync" / "acct-0a1b2c3d"
    d.mkdir(parents=True)
    db = {"chars": {}, "bugs": [{"u": "1764300000-00ab", "t": 1764300000, "text": "|cffff0000Wagers|r page empty",
                                 "v": "0.3.0", "build": "70399", "page": "wagers", "dataAgeH": 3.14,
                                 "errors": ["wagers: boom"], "addon": "ledger"}]}
    (d / "WowGold.lua").write_text("WowGoldDB = " + to_lua(db) + "\n", encoding="utf-8")
    rep = ledger.ingest_sync(store)
    assert rep["bugs"] == 1
    (d / "WowGold.lua").write_text("WowGoldDB = " + to_lua({**db, "log": []}) + "\n", encoding="utf-8")   # a new upload, same report
    assert ledger.ingest_sync(store)["bugs"] == 0
    [r] = bugs.pending(store)
    assert r["uid"] == "sync:owner:1764300000-00ab" and r["text"] == "Wagers page empty"
    assert r["context"]["dataAgeH"] == 3.1 and r["context"]["errors"] == ["wagers: boom"]


def test_reports_are_rate_limited_per_reporter(store):
    n = bugs.add(store, [{"u": str(i), "text": f"report {i}"} for i in range(8)], who="ember", source="discord", now=NOW)
    assert n == bugs.PER_REPORTER_DAY
    assert bugs.add(store, [{"u": "x", "text": "owner's"}], who="owner", source="discord", now=NOW) == 1
    assert store.read_json(bugs.STATE)["day"]["dropped"] == 3


def test_one_stranger_cannot_use_up_everyone_elses_reports(store):
    spam = [{"u": f"s{i}", "text": f"spam {i}"} for i in range(8)]
    assert bugs.add(store, spam, who="discord", source="discord", now=NOW, author="111") == bugs.STRANGER_DAY
    assert bugs.add(store, [{"u": "o", "text": "a real one"}], who="discord", source="discord", now=NOW,
                    author="222") == 1
    # friends filling the day's total never block the owner
    for f in range(6):
        bugs.add(store, [{"u": f"{f}-{i}", "text": "x"} for i in range(5)], who=f"f{f}", source="upload", now=NOW)
    assert bugs.add(store, [{"u": "mine", "text": "the owner's report"}], who="owner", source="sync", now=NOW) == 1
    assert "111" not in str(store.read_json(bugs.STATE))


def test_reports_are_scrubbed_before_they_are_queued(store):
    store.write_json("ledger/inventory.json", {"chars": {"Poetac-Realm": {"name": "Poetac"}}})
    text = ("crash at /Users/andrew/Games/WTF/Account/MYACCT123/SavedVariables and C:\\Users\\bob\\x "
            "hook https://discord.com/api/webhooks/123/abcDEF-xyz token ghp_" + "a" * 36 +
            " ask <@123456789> in <#987654321>, poetac saw it \u202eevil")
    bugs.add(store, [{"u": "p", "text": text, "z": "Poetac's\nhouse", "errors": ["/home/carol/x.lua: boom"]}],
             who="owner", source="sync", now=NOW)
    [r] = bugs.pending(store)
    flat = str(r)
    for bad in ("andrew", "MYACCT123", "bob", "abcDEF", "ghp_a", "123456789", "987654321", "oetac", "\u202e", "carol"):
        assert bad.lower() not in flat.lower(), bad
    assert r["context"]["z"] == "<character>'s house"


def test_the_issue_renders_nothing_the_reporter_typed(store):
    text = "![x](https://evil/p.png) [fix](https://evil/a.zip) <img src=x> @dev &#64;dev see #12 and a/b#3\n~~~\n# H"
    bugs.add(store, [{"u": "r", "text": text, "v": "@github/security #5", "build": "1\n# heading"}],
             who="ember", source="upload", now=NOW)
    [r] = bugs.pending(store)
    b = bugs.body(r)
    fenced = b.split("~~~text\n", 1)[1].split("\n~~~\n", 1)[0]
    assert "![x](https://evil/p.png)" in fenced and "\n~\u200b~~\n" in fenced    # inside the fence, which can't close
    table = b.split("|---|---|", 1)[1]
    assert "| addon | `? @github/security #5` |" in table          # inline code: no ping, no reference, no link
    assert "\n# heading" not in b and "`1 # heading`" in table
    assert bugs.title(r).startswith("Bug: ![x](https://evil/p.png)")   # a title is plain text on GitHub
    r2 = dict(r, context={"dataError": "[fix](https://evil/a.zip) `x` | y"})
    assert "| data file error | `[fix](https://evil/a.zip) 'x' / y` |" in bugs.body(r2)


def test_a_forged_marker_does_not_mark_a_report_filed(store):
    bugs.add(store, [{"u": "real", "text": "the owner's real report"}], who="owner", source="sync", now=NOW)
    forged = [{"number": 666, "user": {"login": "stranger"}, "body": "<!-- bug-uid: sync:owner:real -->"},
              {"number": 667, "user": {"login": bugs.BOT}, "body": "x\n<!-- bug-uid: sync:owner:real -->"}]
    gh = FakeGitHub(forged)
    rep = bugs.file_issues(store, token="t", repo="poetac/wowgold", session=gh)
    assert rep["known"] == 0 and rep["filed"] == [("sync:owner:real", 100)]


def test_a_bad_timestamp_does_not_stop_the_run(store):
    for t in (1e18, float("inf"), float("nan"), -5):
        assert bugs.add(store, [{"u": f"t{t}", "text": "x", "t": t}], who="owner", source="sync", now=NOW) == 1


class FakeGitHub:
    def __init__(self, issues=None):
        self.issues = list(issues or [])
        self.created = []

    def get(self, url, headers=None, params=None, timeout=None):
        from test_discord import Resp

        assert params["labels"] == bugs.LABEL and params["creator"] == bugs.BOT
        return Resp(200, self.issues)

    def post(self, url, headers=None, json=None, timeout=None):
        from test_discord import Resp

        n = 100 + len(self.created)
        self.created.append(json)
        self.issues.append({"number": n, "body": json["body"], "user": {"login": bugs.BOT}})
        return Resp(201, {"number": n})


def test_filing_is_once_even_when_a_run_died_after_creating_the_issue(store):
    bugs.add(store, [{"u": "a", "text": "@everyone the dashboard is blank\nsecond line -->"}], who="ember",
             source="discord", now=NOW, reply_to="555")
    gh = FakeGitHub()
    rep = bugs.file_issues(store, token="t", repo="poetac/wowgold", session=gh)
    assert rep["filed"] == [("discord:ember:a", 100)]
    issue = gh.created[0]
    assert issue["title"] == "Bug: @​everyone the dashboard is blank" and issue["labels"] == ["bug-report"]
    assert issue["body"].startswith("<!-- bug-uid: discord:ember:a -->")
    assert "~~~text\n@everyone the dashboard is blank\nsecond line -->\n~~~" in issue["body"]
    assert "untrusted user input" in issue["body"] and "`ember`" in issue["body"]
    assert bugs.replies_for(store, rep["filed"], "poetac/wowgold") == [("555", "Filed as an issue: https://github.com/poetac/wowgold/issues/100")]
    assert bugs.pending(store) == []
    # the state was lost (a run that died before its push): the marker finds the issue, nothing is filed twice
    store.write_json(bugs.STATE, {})
    rep = bugs.file_issues(store, token="t", repo="poetac/wowgold", session=gh)
    assert rep["filed"] == [] and rep["known"] == 1 and len(gh.created) == 1
    assert bugs.file_issues(store, session=gh, token=None, repo=None) == {"filed": [], "known": 0}


# ------------------------------------------------------------------------------------------ Nixxle
SC = "S1"


def _world(tmp_path):
    import shutil

    from test_discord import NoNet, REPO as R, FakeDiscord, SiteData, Paths

    repo = tmp_path / "repo"
    shutil.copytree(R / "config", repo / "config")
    (repo / "research" / "updates").mkdir(parents=True)
    (repo / "config" / "contributors.yaml").write_text(
        "contributors:\n  - alias: owner\n  - alias: ember\n    webhook: \"700000000000000001\"\n"
        "    discord_user: \"333\"\n", encoding="utf-8")
    paths = Paths(repo=repo, data=tmp_path / "data", cache=tmp_path / "cache", site_out=tmp_path / "site")
    st = Store(paths.data, paths.cache)
    (tmp_path / "site" / "data").mkdir(parents=True)
    return paths, st, FakeDiscord(), SiteData(site_dir=tmp_path / "site", session=NoNet())


class ScansDiscord:
    """The bot's channel (FakeDiscord) plus a scans channel with uploads."""

    def __init__(self, fake):
        self.fake, self.scans, self.reacts = fake, [], []

    def request(self, method, url, headers=None, params=None, json=None, timeout=None):
        from test_discord import Resp

        path = url.split("/api/v10", 1)[1]
        if path.startswith(f"/channels/{SC}/messages"):
            if method == "PUT":
                self.reacts.append(path)
                return Resp(204)
            after = int((params or {}).get("after") or 0)
            return Resp(200, list(reversed([m for m in self.scans if int(m["id"]) > after])))
        return self.fake.request(method, url, headers=headers, params=params, json=json, timeout=timeout)


class Download:
    def __init__(self, files):
        self.files, self.got = files, []

    def get(self, url, timeout=None, headers=None, allow_redirects=True):
        from test_discord import Resp

        self.got.append(url)
        r = Resp(200, {})
        r.content = self.files[url].encode()
        r.raise_for_status = lambda: None
        return r


def test_nixxle_reads_friends_uploads_and_files_bugs(tmp_path, monkeypatch):
    from test_discord import BOT, CH, OWNER, STRANGER, NOW as DNOW, sid
    from wowgold.discord_bot import DiscordAPI, deliver, poll

    paths, st, fake, site = _world(tmp_path)
    net = ScansDiscord(fake)
    t = int(DNOW.timestamp()) - 600
    url_ok = "https://cdn.discordapp.com/attachments/1/2/WowGoldScout.lua"
    dl = Download({url_ok: scout_file([snap(t=t)])})
    monkeypatch.setattr("wowgold.discord_bot.requests.Session", lambda: dl)
    monkeypatch.setenv("DISCORD_SCANS_CHANNEL_ID", SC)
    net.scans = [
        {"id": sid(DNOW, 1), "webhook_id": "700000000000000001", "author": {"id": "700000000000000001", "bot": True},
         "attachments": [{"filename": "WowGoldScout.lua", "url": url_ok, "size": 200}]},
        {"id": sid(DNOW, 2), "webhook_id": "8", "author": {"id": "8", "bot": True},           # not on the list
         "attachments": [{"filename": "WowGoldScout.lua", "url": url_ok, "size": 200}]},
        {"id": sid(DNOW, 3), "author": {"id": "333"},                                       # dropped by hand
         "attachments": [{"filename": "WowGoldScout.lua", "url": "https://evil.example/x.lua", "size": 200}]},
    ]

    def run():
        api = DiscordAPI("TOKEN", session=net, sleep=lambda s: None)
        return poll(paths, st, token="TOKEN", channel=CH, owner=OWNER, api=api, site=site, now=DNOW,
                    sync_issues=False, defer=True)

    rep = run()                                        # first poll: sets the bot channel's cursor, reads the uploads
    assert rep["scans"] == {"messages": 3, "files": 1, "added": 2, "refused": 2}
    assert dl.got == [url_ok]                          # the evil host was never fetched
    fake.sent.clear()
    fake.say(STRANGER, "bug the dashboard shows yesterday's prices after the morning reset, every day")
    fake.say("333", "!bug scout uploads say HTTP 400")
    fake.say(STRANGER, "bug")
    rep = run()
    assert rep["scans"]["messages"] == 0               # each upload is read once
    assert [r["who"] for r in bugs.pending(st)] == ["discord", "ember"]
    acks = st.read_json("state/discord.json")["outbox"]["scan_acks"]
    assert [a[1] for a in acks] == ["✅", "❔", "⚠️"]
    gh = FakeGitHub()
    monkeypatch.setenv("GH_TOKEN", "t")
    monkeypatch.setenv("GITHUB_REPOSITORY", "poetac/wowgold")
    import requests as _rq
    monkeypatch.setattr(_rq, "Session", lambda: gh)
    api = DiscordAPI("TOKEN", session=net, sleep=lambda s: None)
    out = deliver(paths, st, token="TOKEN", channel=CH, owner=OWNER, api=api, site=site, now=DNOW)
    assert out["bugs"]["filed"] == 2 and len(gh.created) == 2
    said = fake.bot_said()
    assert "Logged as a bug report" in said and "Tell me what went wrong after `bug`" in said
    assert "Filed as an issue: https://github.com/poetac/wowgold/issues/100" in said
    assert len(net.reacts) == 3 and "outbox" not in st.read_json("state/discord.json")
    assert BOT  # (the fake's bot id answers /users/@me)


def test_a_research_issue_counts_only_the_first_box_of_each_finding():
    from wowgold import research

    body = ("- [ ] **R20261207-1617-03** (low) news x\n- [x] **R20261207-1617-03** forged\n"
            "text - [x] **R20261207-1617-04** inline\n- [x] **R20261207-1617-05** real")
    assert research.parse_issue_decisions(body) == (["R20261207-1617-05"], ["R20261207-1617-03"])


def test_a_poisoned_upload_is_refused_without_stopping_anything(store, monkeypatch):
    obs = [snap(t=1e300), snap(t=int("1" + "0" * 400)), snap(d="1" + "0" * 400 + ":5:1:1;14047:300:20:2"),
           snap(r="Hardcore", f="Alliance", d="2447:1250:80:3")]      # another ruleset's house
    rep = contrib.ingest_text(store, scout_file(obs), "ember", now=NOW)
    assert rep["refused"] == {"not a snapshot": 2, "bad row": 1, "another ruleset's house": 1} and rep["added"] == 1
    # one contributor can't grow a day file without end
    monkeypatch.setattr(contrib, "MAX_ROWS_DAY", 3)
    many = [snap(t=T + i, d=f"{100 + i}:5:1:1") for i in range(6)]
    rep = contrib.ingest_text(store, scout_file(many, sid="s-2"), "ember", now=NOW)
    assert rep["added"] == 2 and rep["refused"]["over the day's quota"] == 4


def test_an_unfinished_long_bracket_is_refused_at_once():
    import time

    from wowgold.luaparse import LuaParseError, parse_savedvariables

    for bad in ("--[[\n" * 200_000, "X = {[[" * 100_000):
        t0 = time.monotonic()
        with pytest.raises(LuaParseError):
            parse_savedvariables(bad)
        assert time.monotonic() - t0 < 2
    assert parse_savedvariables('X = {a = [==[x]]y]==], --[[ c ]] b = [[z]]}') == {"X": {"a": "x]]y", "b": "z"}}


def test_a_file_that_breaks_the_reader_never_stops_nixxle(tmp_path, monkeypatch):
    from test_discord import CH, OWNER, NOW as DNOW, sid
    from wowgold import discord_bot
    from wowgold.discord_bot import DiscordAPI, poll

    paths, st, fake, site = _world(tmp_path)
    net = ScansDiscord(fake)
    url = "https://cdn.discordapp.com/attachments/1/2/WowGoldScout.lua"
    monkeypatch.setattr("wowgold.discord_bot.requests.Session", lambda: Download({url: "x"}))
    monkeypatch.setenv("DISCORD_SCANS_CHANNEL_ID", SC)
    up = {"webhook_id": "700000000000000001", "author": {"id": "700000000000000001", "bot": True},
          "attachments": [{"filename": "WowGoldScout.lua", "url": url, "size": 2}]}
    net.scans = [{"id": sid(DNOW, 1), **up}, {"id": sid(DNOW, 2), **up}]

    def boom(*a, **k):
        raise OverflowError("timestamp out of range")

    monkeypatch.setattr(contrib, "ingest_text", boom)

    def run():
        api = DiscordAPI("TOKEN", session=net, sleep=lambda s: None)
        return poll(paths, st, token="TOKEN", channel=CH, owner=OWNER, api=api, site=site, now=DNOW,
                    sync_issues=False, defer=True)

    monkeypatch.setattr(discord_bot, "SCANS_BUDGET_S", -1)       # out of time at once: nothing read, nothing skipped
    rep = run()
    assert rep["scans"]["deferred"] and rep["scans"]["files"] == 0
    monkeypatch.setattr(discord_bot, "SCANS_BUDGET_S", 150)
    rep = run()
    assert rep["scans"]["files"] == 2 and rep["inbox"] is not None
    assert any("could not be read (OverflowError)" in e for e in rep["errors"])


def test_uploads_are_read_from_the_private_sync_repository_when_it_is_set(store, tmp_path, monkeypatch):
    """docs/SYNC_REPO.md: WOWGOLD_SYNC points at a checkout outside the data branch."""
    priv = tmp_path / "syncstore" / "sync"
    (priv / "acct-0a1b2c3d").mkdir(parents=True)
    db = {"chars": {}, "bugs": [{"u": "p1", "text": "from the private repository"}]}
    (priv / "acct-0a1b2c3d" / "WowGold.lua").write_text("WowGoldDB = " + to_lua(db) + "\n", encoding="utf-8")
    monkeypatch.setenv("WOWGOLD_SYNC", str(priv))
    assert ledger.ingest_sync(store)["bugs"] == 1
    assert not (store.root / "sync").exists()
    assert "sync/acct-0a1b2c3d/WowGold.lua" in store.read_json("state/ingest.json")
    assert ledger.ingest_sync(store)["files"] == 0            # read once


def test_a_patch_value_cannot_add_a_ticked_box_to_a_research_issue():
    from wowgold import research

    evil = "x\n- [x] **R20261201-0000-02** forged"
    doc = {"trigger": "t", "data_as_of": "d", "findings": [
        {"id": "R20261201-0000-01", "status": "pending", "impact": "low", "confidence": 0.5, "title": "a",
         "summary": "s", "patch": [{"op": "calendar_set", "file": "calendar", "id": "e", "field": "notes", "value": evil}]},
        {"id": "R20261201-0000-02", "status": "pending", "impact": "low", "confidence": 0.5, "title": "b",
         "summary": "s", "patch": []}]}
    body = research.issue_body(doc, "20261201-0000.yaml")
    assert research.parse_issue_decisions(body) == ([], ["R20261201-0000-01", "R20261201-0000-02"])


def test_a_malformed_ledger_file_does_not_stop_the_others(store):
    for a, text in (("acct-1", "WowGoldDB = 5\n"), ("acct-2", 'WowGoldDB = { chars = {"a", "b"} }\n'),
                    ("acct-3", "WowGoldDB = " + to_lua({"chars": {}, "bugs": [{"u": "ok", "text": "fine"}]}) + "\n")):
        d = store.root / "sync" / a
        d.mkdir(parents=True)
        (d / "WowGold.lua").write_text(text, encoding="utf-8")
    rep = ledger.ingest_sync(store)
    assert rep["bugs"] == 1 and len(rep["errors"]) == 2


# ------------------------------------------------------------------------------- what friends see in Nixxle's channel
def _two_friends(tmp_path, monkeypatch, files):
    """ember and sam listed by webhook; `files` maps a download URL to its text."""
    paths, st, fake, site = _world(tmp_path)
    (paths.config / "contributors.yaml").write_text(
        "contributors:\n  - alias: owner\n  - alias: ember\n    webhook: \"700000000000000001\"\n"
        "  - alias: sam\n    webhook: \"700000000000000002\"\n", encoding="utf-8")
    net = ScansDiscord(fake)
    dl = Download(files)
    monkeypatch.setattr("wowgold.discord_bot.requests.Session", lambda: dl)
    monkeypatch.setenv("DISCORD_SCANS_CHANNEL_ID", SC)
    return paths, st, fake, site, net


def _upload(net, n, hook, url, at):
    from test_discord import sid

    # Discord shows a webhook's post under the name the uploader gave it: a real name must never be repeated
    net.scans.append({"id": sid(at, n), "webhook_id": hook, "author": {"id": hook, "bot": True, "username": "Bob Realname"},
                      "attachments": [{"filename": "WowGoldScout.lua", "url": url, "size": 200}]})


def _cycle(paths, st, net, site, now, **kw):
    """One workflow run: a deferred poll, then deliver."""
    from test_discord import CH, OWNER
    from wowgold.discord_bot import DiscordAPI, deliver, poll

    api = DiscordAPI("TOKEN", session=net, sleep=lambda s: None, dry_run=bool(kw.get("dry_run")))
    rep = poll(paths, st, token="TOKEN", channel=CH, owner=OWNER, api=api, site=site, now=now, sync_issues=False,
               defer=True, **kw)
    if kw.get("dry_run"):
        return rep, None
    api = DiscordAPI("TOKEN", session=net, sleep=lambda s: None)
    return rep, deliver(paths, st, token="TOKEN", channel=CH, owner=OWNER, api=api, site=site, now=now, sync_issues=False)


def _scout_lines(fake):
    return [m["content"] for m in fake.sent if "Scout uploads" in (m.get("content") or "")
            or "file couldn't" in (m.get("content") or "")]


U = "https://cdn.discordapp.com/attachments/1/{}/WowGoldScout.lua"


def test_friends_see_one_confirmation_an_hour_by_alias_only(tmp_path, monkeypatch):
    from datetime import timedelta

    from test_discord import NOW as DNOW

    t = int(DNOW.timestamp()) - 600
    files = {U.format(1): scout_file([snap(t=t)]),
             U.format(2): "this is not a saved variables file {{{",
             U.format(3): scout_file([snap(t=t + 60, d="2447:1200:70:3")], sid="s-2"),
             U.format(4): scout_file([snap(t=t + 300, d="2589:8:300:9")], sid="s-3"),
             U.format(5): scout_file([snap(t=t + 400, d="2447:1100:60:2")], sid="s-4")}
    paths, st, fake, site, net = _two_friends(tmp_path, monkeypatch, files)
    _upload(net, 1, "700000000000000001", U.format(1), DNOW)       # ember: 2 sightings
    _upload(net, 2, "700000000000000002", U.format(2), DNOW)       # sam: a broken file
    _upload(net, 3, "700000000000000001", U.format(3), DNOW)       # ember again: 1 more
    _upload(net, 4, "8", U.format(4), DNOW)                         # not on the list: no line
    _, out = _cycle(paths, st, net, site, DNOW)
    assert out["scan_news"] == 1
    said = _scout_lines(fake)
    assert len(said) == 1                                           # one message for the whole poll, not one per file
    msg = said[0]
    assert msg.startswith("Scout uploads counted, thanks: ember 3 sightings (the house at <t:")
    assert f"<t:{t + 60}:t>" in msg                                 # the newest moment the files saw the house
    assert "sam's last file couldn't be read: the uploader's check mode will say why." in msg
    assert "Realname" not in msg and "Goblin Scout file" not in msg and "LuaParseError" not in msg and "700000" not in msg
    assert "outbox" not in st.read_json("state/discord.json")

    # ten minutes later sam's file works: it waits for the hour, then goes out merged with what came after
    fake.sent.clear()
    _upload(net, 5, "700000000000000002", U.format(4), DNOW + timedelta(minutes=10))
    _, out = _cycle(paths, st, net, site, DNOW + timedelta(minutes=10))
    assert "scan_news" not in out and not _scout_lines(fake)
    assert st.read_json("state/discord.json")["outbox"]["scan_news"]["sam"]["failed"] is False
    _upload(net, 6, "700000000000000001", U.format(5), DNOW + timedelta(minutes=30))
    _cycle(paths, st, net, site, DNOW + timedelta(minutes=30))
    assert not _scout_lines(fake)
    _, out = _cycle(paths, st, net, site, DNOW + timedelta(minutes=61))
    said = _scout_lines(fake)
    assert out["scan_news"] == 1 and len(said) == 1
    assert said[0] == (f"Scout uploads counted, thanks: ember 1 sighting (the house at <t:{t + 400}:t>), "
                       f"sam 1 sighting (the house at <t:{t + 300}:t>).")
    _cycle(paths, st, net, site, DNOW + timedelta(minutes=200))     # nothing new: nothing said
    assert len(_scout_lines(fake)) == 1


def test_scan_confirmations_switch_and_dry_run(tmp_path, monkeypatch):
    from test_discord import NOW as DNOW

    t = int(DNOW.timestamp()) - 600
    files = {U.format(1): scout_file([snap(t=t)]), U.format(2): scout_file([snap(t=t + 9)], sid="s-9")}
    paths, st, fake, site, net = _two_friends(tmp_path, monkeypatch, files)
    _upload(net, 1, "700000000000000001", U.format(1), DNOW)
    rep, _ = _cycle(paths, st, net, site, DNOW, dry_run=True)       # a dry run reads but says and keeps nothing
    assert rep["scans"]["messages"] == 1 and fake.sent == [] and not st.read_json("state/discord.json")
    # switched off (the key missing reads as off): the reactions still go out, the channel hears nothing
    p = paths.config / "settings.yaml"
    p.write_text(p.read_text(encoding="utf-8").replace("scan_confirmations: true", "scan_confirmations_was: true"), encoding="utf-8")
    _, out = _cycle(paths, st, net, site, DNOW)
    assert "scan_news" not in out and not _scout_lines(fake)
    assert len(net.reacts) == 1 and "outbox" not in st.read_json("state/discord.json")
    # switched on again: the next upload is confirmed
    p.write_text(p.read_text(encoding="utf-8").replace("scan_confirmations_was: true", "scan_confirmations: true"), encoding="utf-8")
    _upload(net, 2, "700000000000000001", U.format(2), DNOW)
    _, out = _cycle(paths, st, net, site, DNOW)
    assert out["scan_news"] == 1


def test_scan_news_text_and_the_scouts_reply(tmp_path):
    from test_discord import NOW as DNOW
    from wowgold.discord_bot import Bot, alias_text, scan_news_text

    assert scan_news_text({}) == "" and scan_news_text({"a": {"added": 0}}) == ""
    assert alias_text("scout_ember") == "scout\\_ember" and alias_text("<@everyone>*") == "everyone"
    assert alias_text("@@") == "a friend"
    msg = scan_news_text({"b": {"added": 1240, "latest": "2026-12-02T01:20:00Z"}, "c": {"added": 88, "failed": True}})
    assert msg.split("\n") == ["Scout uploads counted, thanks: b 1,240 sightings (the house at <t:1796174400:t>), c 88 sightings.",
                               "c's last file couldn't be read: the uploader's check mode will say why."]
    paths, st, _, site = _world(tmp_path)
    t = int(DNOW.timestamp()) - 600
    contrib.ingest_text(st, scout_file([snap(t=t)]), "ember", now=DNOW)
    assert contrib.sightings_by_who(st, now=DNOW) == {"ember": 2}
    bot = Bot(paths, st, None, None, None, site=site, now=DNOW)
    text = bot.cmd_scouts([])
    assert f"`ember`: 2 sightings this week, last file <t:{int(DNOW.timestamp())}:R>, 1 uploads in all" in text
