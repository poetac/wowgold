"""Forever's client tables (wago.tools exports), the merchant-floor trust order, and the news watcher's feeds."""

from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone

import pytest

from wowgold import metadata as M
from wowgold import wago as W
from wowgold.store import Store

SPARSE_HEAD = ("ID,Display_lang,SellPrice,BuyPrice,VendorStackCount,OverallQualityID,InventoryType,Stackable,ItemLevel,"
               "RequiredLevel,Bonding,ItemSet,RequiredSkill,RequiredSkillRank\n")


def sparse(rows: list[tuple]) -> bytes:
    return (SPARSE_HEAD + "".join(",".join(str(x) for x in r) + "\n" for r in rows)).encode()


ITEM = b"ID,ClassID,SubclassID\n4390,7,2\n2892,0,8\n252027,0,5\n2447,7,9\n289081,0,2\n17,4,4\n"
COOLDOWNS = b"ID,DifficultyID,CategoryRecoveryTime,RecoveryTime,StartRecoveryTime,AuraSpellID,SpellID\n1,0,342000000,0,0,0,18560\n2,0,0,169200000,0,0,17187\n"

# launch build: Iron Grenade sells for 5s, Deadly Poison 30c, Gustberry Juice costs 25c a stack of 5
B1 = sparse([(4390, "Iron Grenade", 500, 2000, 1, 1, 0, 20, 43, 0, 0, 0, 0, 0),
             (2892, "Deadly Poison", 30, 120, 1, 1, 0, 20, 30, 30, 0, 0, 0, 0),
             (252027, "Gustberry Juice", 5, 25, 5, 1, 0, 20, 5, 1, 0, 0, 0, 0),
             (2447, "Peacebloom", 10, 40, 1, 1, 0, 20, 5, 0, 0, 0, 0, 0),
             (17, "Martin Fury", 1, 5, 1, 1, 4, 1, 1, 1, 1, 0, 0, 0)])
# Nov 13: the grenade's price is cut; nothing else changes
B2 = sparse([(4390, "Iron Grenade", 125, 2000, 1, 1, 0, 20, 43, 0, 0, 0, 0, 0),
             (2892, "Deadly Poison", 30, 120, 1, 1, 0, 20, 30, 30, 0, 0, 0, 0),
             (252027, "Gustberry Juice", 5, 25, 5, 1, 0, 20, 5, 1, 0, 0, 0, 0),
             (2447, "Peacebloom", 10, 40, 1, 1, 0, 20, 5, 0, 0, 0, 0, 0),
             (17, "Martin Fury", 1, 5, 1, 1, 4, 1, 1, 1, 1, 0, 0, 0)])
# Nov 25 (shipped after our first look): poisons sell for 0, the juice costs more, a new elixir appears
B3 = sparse([(4390, "Iron Grenade", 125, 2000, 1, 1, 0, 20, 43, 0, 0, 0, 0, 0),
             (2892, "Deadly Poison", 0, 120, 1, 1, 0, 20, 30, 30, 0, 0, 0, 0),
             (252027, "Gustberry Juice", 6, 125, 5, 1, 0, 20, 5, 1, 0, 0, 0, 0),
             (2447, "Peacebloom", 10, 40, 1, 1, 0, 20, 5, 0, 0, 0, 0, 0),
             (17, "Martin Fury", 1, 5, 1, 1, 4, 1, 1, 1, 1, 0, 0, 0),
             (289081, "Elixir of Endless Wisdom", 250, 1000, 1, 2, 0, 20, 50, 45, 0, 0, 171, 250)])

BUILDS = [{"product": "wowf", "version": "1.60.1.70790", "created_at": "2026-11-04 20:00:00", "is_bgdl": False},
          {"product": "wowf", "version": "1.60.1.70600", "created_at": "2026-10-20 20:00:00", "is_bgdl": False},
          {"product": "wowf", "version": "1.60.1.70938", "created_at": "2026-11-13 18:00:00", "is_bgdl": False},
          {"product": "wowf", "version": "1.60.1.70950", "created_at": "2026-11-14 18:00:00", "is_bgdl": True}]


class FakeWago:
    """Serves the allowed wago.tools routes from memory and counts requests (so we know we're polite)."""

    def __init__(self):
        self.latest = BUILDS[2]
        self.builds = list(BUILDS)
        self.tables = {("ItemSparse", "1.60.1.70790"): B1, ("ItemSparse", "1.60.1.70938"): B2,
                       ("ItemSparse", "1.60.1.71139"): B3}
        self.calls: list[str] = []

    def __call__(self, url: str) -> bytes:
        self.calls.append(url)
        assert url.startswith(W.BASE + "/api/") or "/csv?version=" in url  # robots.txt: /api/ and /db2/*/csv only
        if url.endswith("/api/builds/wowf/latest"):
            return json.dumps({k: v for k, v in self.latest.items() if k != "is_bgdl"}).encode()
        if url.endswith("/api/builds"):
            return json.dumps({"wowf": self.builds, "wow": [{"version": "12.1.5.70961"}]}).encode()
        table = url.split("/db2/")[1].split("/")[0]
        version = url.split("version=")[1]
        if table == "Item":
            return ITEM
        if table == "SpellCooldowns":
            return COOLDOWNS
        return self.tables[(table, version)]


@pytest.fixture
def store(tmp_path):
    return Store(tmp_path / "data", tmp_path / "cache")


def test_first_sync_backfills_launch_builds_and_dates_the_changes(store, tmp_path):
    fake = FakeWago()
    store.write_json("static/vendor_prices.json", {"252027": 4, "2447": 999})   # Classic-era guesses, per unit
    now = datetime(2026, 11, 20, 12, tzinfo=timezone.utc)
    res = W.sync(store, tmp_path / "cache", now=now, fetch=fake, pause=0)
    assert res["status"] == "new build" and res["builds_read"] == 2              # pre-launch and bgdl builds skipped
    rows = store.read_jsonl(W.ITEMS)
    assert len(rows) == 5 + 1                                                     # baseline + the grenade's change
    latest = W.client_items(store)
    assert latest[4390]["s"] == 125 and latest[4390]["b"] == 70938 and latest[4390]["c"] == 7
    ch = store.read_jsonl(W.VENDOR_CHANGES)
    assert ch == [{"item": 4390, "name": "Iron Grenade", "field": "sell", "old": 500, "new": 125, "build": "1.60.1.70938",
                   "build_created": "2026-11-13T18:00:00+00:00", "seen": "2026-11-13T18:00:00+00:00",
                   "source": "client-db"}]                                         # backfilled: dated by the build
    assert store.read_jsonl(W.NEW_ITEMS) == []                                    # the baseline isn't "new"
    caps = store.read_json("static/vendor_prices.json")
    assert caps == {"252027": 5, "2447": 40}                                       # per unit: 25c a stack of 5
    assert store.read_json(W.COOLDOWNS)["spells"] == {"17187": 47.0, "18560": 95.0}
    assert store.read_json(W.STATE)["build"] == "1.60.1.70938"
    assert all("ItemSparse-1.60.1.70790" not in p.name for p in (tmp_path / "cache" / "wago").glob("*"))  # pruned

    # a few minutes later: no request at all; an hour later: one small call, no table downloads
    n = len(fake.calls)
    assert W.sync(store, tmp_path / "cache", now=now + timedelta(minutes=5), fetch=fake)["status"] == "skipped"
    assert len(fake.calls) == n
    assert W.sync(store, tmp_path / "cache", now=now + timedelta(hours=1), fetch=fake)["status"] == "unchanged"
    assert len(fake.calls) == n + 1


def test_a_new_build_logs_floor_changes_as_news_and_new_items(store, tmp_path):
    fake = FakeWago()
    W.sync(store, tmp_path / "cache", now=datetime(2026, 11, 20, tzinfo=timezone.utc), fetch=fake, pause=0)
    fake.latest = {"product": "wowf", "version": "1.60.1.71139", "created_at": "2026-11-25 19:13:07"}
    fake.builds.append({**fake.latest, "is_bgdl": False})
    now = datetime(2026, 11, 26, 3, tzinfo=timezone.utc)
    res = W.sync(store, tmp_path / "cache", now=now, fetch=fake, pause=0)
    assert res["builds_read"] == 1 and res["price_changes"] == 3 and res["new_items"] == 1
    ch = [c for c in store.read_jsonl(W.VENDOR_CHANGES) if c["build"] == "1.60.1.71139"]
    poison = next(c for c in ch if c["item"] == 2892)
    assert poison["old"] == 30 and poison["new"] == 0 and poison["seen"] == now.isoformat(timespec="seconds")
    juice_buy = next(c for c in ch if c["item"] == 252027 and c["field"] == "buy")
    assert "old" not in juice_buy and juice_buy["old_buy"] == 25 and juice_buy["new_buy"] == 125   # alerts read sell only
    new = store.read_jsonl(W.NEW_ITEMS)
    assert [n["id"] for n in new] == [289081] and new[0]["name"] == "Elixir of Endless Wisdom"

    # the merchant-floor alert sees the poison's lost floor, not the juice's buy price
    from wowgold.anomalies import from_vendor_changes
    alerts = from_vendor_changes(store.read_jsonl(W.VENDOR_CHANGES), now, "2026-11-26")
    assert {a["item"] for a in alerts} == {2892, 252027}                            # sell changes of this build only
    assert all("Merchants now pay" in a["headline"] for a in alerts)


def test_trust_order_addon_then_client_tables_then_api_then_dataset(store, tmp_path):
    fake = FakeWago()
    W.sync(store, tmp_path / "cache", now=datetime(2026, 11, 20, 12, tzinfo=timezone.utc), fetch=fake, pause=0)
    fake.latest = {"product": "wowf", "version": "1.60.1.71139", "created_at": "2026-11-25 19:13:07"}
    fake.builds.append({**fake.latest, "is_bgdl": False})
    W.sync(store, tmp_path / "cache", now=datetime(2026, 11, 26, tzinfo=timezone.utc), fetch=fake, pause=0)
    meta = {
        4390: {"id": 4390, "name": "Iron Grenade", "sell": 500, "source": "wow-classic-items"},   # stale dataset
        2892: {"id": 2892, "name": "Deadly Poison", "sell": 30},                                  # API, before the change
        2447: {"id": 2447, "name": "Peacebloom", "sell": 10, "source": "wow-classic-items"},
        17: {"id": 17, "name": "Martin Fury", "sell": 1},
        999: {"id": 999, "name": "Old Thing", "sell": 77, "source": "wow-classic-items"},         # only the dataset
    }
    # the owner hovered Peacebloom after the newest build (wins); the grenade before the Nov 13 build cut its price
    # (that build wins); Martin Fury before the newest build, which didn't change it: the server's price (a hotfix
    # the tables never had) stays his client's (Dec 7: five camping reagents the tables still price at 2g 50s)
    store.write_json(M.VENDOR_CLIENT, {"2447": {"sell": 11, "seen": "2026-11-27T05:00:00+00:00"},
                                       "4390": {"sell": 499, "seen": "2026-11-10T05:00:00+00:00"},
                                       "17": {"sell": 0, "seen": "2026-11-20T05:00:00+00:00"}})
    meta = M.apply_client_vendor(meta, store)
    assert (meta[2447]["sell"], M.vendor_trust(meta[2447])) == (11, "addon")
    assert (meta[4390]["sell"], M.vendor_trust(meta[4390])) == (125, "client-db") and meta[4390]["addon_sell"] == 499
    assert (meta[17]["sell"], M.vendor_trust(meta[17])) == (0, "addon")
    assert M.client_priced(meta) == {2447, 17}
    assert meta[2892]["sell"] == 0 and meta[2892]["sell_was"] == 30                 # the poison's floor is gone
    assert meta[289081]["name"] == "Elixir of Endless Wisdom" and meta[289081]["quality"] == "UNCOMMON"  # named
    assert meta[289081]["class_id"] == 0 and meta[289081]["subclass_id"] == 2
    trusted = M.trusted_vendor(meta)
    assert trusted[4390] == 125 and trusted[2447] == 11 and 2892 not in trusted and 999 not in trusted
    assert M.soft_vendor(meta) == {999: 77}
    assert M.vendor_trust({"id": 1, "sell": 5, "source": "client"}) == "addon"    # the addon's own item lookups


def test_items_a_merchant_refuses_have_no_floor_even_when_his_client_prices_them(store, tmp_path):
    """Dec 27: Blinding Powder reads 1s 25c in the client tables and in his client (GetItemInfo), but carries
    ItemSparse's NO_VENDOR_VALUE flag and a merchant won't take it. A store synced before the flag was read learns
    it from its current build once, with no false "price changed" news."""
    head = SPARSE_HEAD.rstrip("\n") + ",Flags_1\n"

    def flagged(nv: int) -> bytes:
        return (head + f"5530,Blinding Powder,125,500,1,1,0,20,34,0,0,0,0,0,{nv}\n"
                "5140,Flash Powder,6,25,1,1,0,20,20,0,0,0,0,0,24580\n"
                "3371,Empty Vial,1,4,1,1,0,20,1,0,0,0,0,0,-2147459068\n").encode()

    assert W.parse_itemsparse(flagged(28676))[5530]["nv"] == 1            # 0x7004: the flag
    assert W.parse_itemsparse(flagged(24580))[5530]["nv"] == 0            # 0x6004: Flash Powder's, no flag
    assert W.parse_itemsparse(flagged(0))[3371]["nv"] == 0                # a negative Flags_1 without the bit

    fake = FakeWago()
    fake.tables[("ItemSparse", "1.60.1.70938")] = flagged(0)
    fake.builds = [BUILDS[2]]
    t0 = datetime(2026, 12, 22, tzinfo=timezone.utc)
    W.sync(store, tmp_path / "cache", now=t0, fetch=fake, pause=0)
    st = store.read_json(W.STATE)
    st.pop("row_format")                                                  # as a store synced before Dec 27
    store.write_json(W.STATE, st)
    fake.tables[("ItemSparse", "1.60.1.70938")] = flagged(28676)
    for p in (tmp_path / "cache" / "wago").glob("ItemSparse-*"):        # (the real table always had the column)
        p.unlink()
    res = W.sync(store, tmp_path / "cache", now=t0 + timedelta(days=5), fetch=fake, pause=0)
    assert res["builds_read"] == 1 and res["rows"] == 1 and res["price_changes"] == 0
    assert W.client_items(store)[5530]["nv"] == 1 and store.read_json(W.STATE)["row_format"] == W.ROW_FORMAT
    assert W.sync(store, tmp_path / "cache", now=t0 + timedelta(days=6), fetch=fake)["status"] == "unchanged"

    store.write_json(M.VENDOR_CLIENT, {"5530": {"sell": 125, "seen": "2026-12-22T22:08:49+00:00"},
                                       "5140": {"sell": 6, "seen": "2026-12-22T22:08:49+00:00"}})
    meta = M.apply_client_vendor({5530: {"id": 5530, "name": "Blinding Powder", "sell": 125}}, store)
    assert meta[5530]["sell"] == 0 and meta[5530]["sell_was"] == 125 and meta[5530]["no_vendor"]
    assert 5530 not in M.trusted_vendor(meta) and 5530 not in M.client_priced(meta)
    assert M.trusted_vendor(meta)[5140] == 6


def test_wago_failures_never_write_partial_state(store, tmp_path):
    fake = FakeWago()
    fake.tables.pop(("ItemSparse", "1.60.1.70938"))
    with pytest.raises(KeyError):
        W.sync(store, tmp_path / "cache", now=datetime(2026, 11, 20, tzinfo=timezone.utc), fetch=fake, pause=0)
    assert not (store.root / W.ITEMS).exists() and store.read_json(W.STATE) is None

    def not_found(url):
        return b'{"errors":"Table not found."}' if "/db2/" in url else fake(url)
    with pytest.raises(ValueError):
        W.sync(store, tmp_path / "cache2", now=datetime(2026, 11, 20, tzinfo=timezone.utc), fetch=not_found, pause=0)


def test_cooldown_check_flags_drift():
    class S:
        root = None

        def read_json(self, rel, d=None):
            return {"spells": {"18560": 95.0, "17187": 47.0}}
    assert W.check_cooldowns(S(), {"mooncloth": 95, "transmute: arcanite": 47}) == []
    assert W.check_cooldowns(S(), {"mooncloth": 92}) == ["mooncloth: the client says 95 h, the toolkit uses 92 h"]


def test_news_watcher_per_feed_rules_and_empty_feeds(tmp_path):
    from wowgold.research import find_news, parse_feed

    hotfix = """<?xml version="1.0"?><rss><channel><title>WoW: Forever Hotfixes</title>
      <item><title>WoW: Forever Hotfixes - November 25, 2026</title>
        <link>https://us.forums.blizzard.com/en/wow/t/x/2403040/16</link><pubDate>Wed, 25 Nov 2026 23:25:08 +0000</pubDate>
        <description>&lt;p&gt;&lt;strong&gt;November 25, 2026&lt;/strong&gt;&lt;/p&gt;&lt;ul&gt;&lt;li&gt;Hurricane now lands its final hit.&lt;/li&gt;
        &lt;li&gt;Desolace - The centaurs in Magram Village now respawn more quickly.&lt;/li&gt;
        &lt;li&gt;Unerring Purpose can now be sold to vendors for more than 2 copper.&lt;/li&gt;&lt;/ul&gt;</description></item>
    </channel></rss>"""
    tag = """<rss><channel><item><title>Seed Hybridizer returns with a chance of failure</title>
      <link>https://wt/1</link><description>Herbalism seeds for Forever</description></item></channel></rss>"""
    empty = "<rss><channel><title>nothing here</title></channel></rss>"
    items = parse_feed(hotfix)
    assert items[0]["link"].endswith("/16") and "Magram Village" in items[0]["summary"]

    class S:
        def get(self, k, d=None):
            return {"research.news_feeds": [{"url": "hotfix", "forever_only": True, "all_posts": True},
                                            {"url": "tag", "forever_only": True}, "empty", "dead"],
                    "research.news_must_mention": ["forever"]}.get(k, d)

    def fetch(url):
        if url == "dead":
            raise OSError("no route")
        return {"hotfix": hotfix, "tag": tag, "empty": empty}[url]

    store = Store(tmp_path / "d", tmp_path / "c")
    out = find_news(S(), store, fetch=fetch)
    hot = next(f for f in out if "Hotfixes - November 25" in f["title"])
    lines = hot["evidence"]["lines"]
    assert any("respawn" in x for x in lines) and any("vendors" in x for x in lines)
    assert not any("Hurricane" in x for x in lines)                       # class tuning isn't an economy line
    assert any("Seed Hybridizer" in f["title"] for f in out)              # tag feed: "Forever" not needed in the title
    titles = [f["title"] for f in out]
    assert any("could not be read" in t for t in titles) and any("returned no posts" in t for t in titles)
    status = store.read_json("state/news_feeds.json")
    assert status["empty"]["status"] == "empty" and status["dead"]["status"] == "error" and status["hotfix"]["items"] == 1


def test_probe_reports_counts_without_names(tmp_path, monkeypatch):
    from types import SimpleNamespace

    from wowgold import probe as P

    data = tmp_path / "data"
    st = Store(data, tmp_path / "c")
    st.append_jsonl(W.ITEMS, [{"id": 4390, "b": 71139, "n": "Iron Grenade", "s": 125, "p": 2000, "c": 7, "sc": 2},
                              {"id": 2447, "b": 71139, "n": "Peacebloom", "s": 10, "p": 40, "c": 7, "sc": 9}])
    st.write_json("ledger/inventory.json", {"chars": {"Edgarr": {"name": "Edgarr"}}})

    class Client:
        region, locale = "us", "en_US"
        dynamic_ns, static_ns = "dynamic-forever-us", "static-forever-us"

        def get(self, path, namespace, params=None, retries=2):
            if path.startswith("/data/wow/item/"):
                i = int(path.rsplit("/", 1)[1])
                if i == 2447:
                    return SimpleNamespace(status=404, data=None)
                return SimpleNamespace(status=200, data={"id": i, "sell_price": 125, "purchase_price": 125,
                                                         "preview_item": {"sell_price": {"value": 125}}})
            if path.endswith("/realm/index") or path.endswith("/token/index"):
                return SimpleNamespace(status=404, data=None)
            if path.startswith("/profile/"):
                return SimpleNamespace(status=404, data=None)
            return SimpleNamespace(status=200, data={"item_sets": [1, 2], "auctions": [], "results": []})

    c = Client()
    ep = P.endpoint_matrix(c)
    assert {e["probe"]: e["status"] for e in ep}["realm index (expect 404)"] == 404
    items = P.sell_price_fields(c, data, sample=5)
    assert items["found"] >= 1 and items["missing_by_class"].get("7", 0) == 1
    assert items["spot_checks"]["4390"] == {"field": "sell", "expected": 125, "api": 125, "preview": 125}
    monkeypatch.setenv("PROBE_CHARACTERS", "Edgarr-Allan")
    prof = P.profile(c, data)
    assert prof["characters tried"] == 1 and prof["endpoints"]["profile"] == {"404": 1}
    md = P.to_markdown({"ran": "now", "endpoints": ep, "items": items, "profile": prof})
    assert "edgarr" not in md.lower() and "Iron Grenade" not in md       # counts and codes only
