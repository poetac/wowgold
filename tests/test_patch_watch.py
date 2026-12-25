"""The patch watch (patch_watch.py): Blizzard's posts against the facts the plans rest on."""

from datetime import datetime, timezone
from pathlib import Path

from wowgold import patch_watch as pw
from wowgold.config import REPO_ROOT
from wowgold.store import Store

NOW = datetime(2026, 12, 16, 3, 0, tzinfo=timezone.utc)

# The Dec 15 tuning as a hotfix-thread post would carry it (shape of the forum RSS: HTML in the description)
HOTFIX = """<rss><channel>
<item><title>WoW: Forever Hotfixes - December 15, 2026</title><link>https://us.forums.blizzard.com/en/wow/t/x/2403040/24</link>
<pubDate>Wed, 16 Dec 2026 01:10:00 +0000</pubDate>
<description>&lt;h2&gt;Classes&lt;/h2&gt;&lt;h3&gt;Priest&lt;/h3&gt;&lt;ul&gt;
&lt;li&gt;Penance base healing increased by 100%.&lt;/li&gt;
&lt;li&gt;Soul Warding mana discount to Power Word: Shield increased to 60% (was 15%).&lt;/li&gt;&lt;/ul&gt;
&lt;h3&gt;Shaman&lt;/h3&gt;&lt;ul&gt;&lt;li&gt;Riptide cooldown reduced to 8 seconds (was 12).&lt;/li&gt;&lt;/ul&gt;
&lt;h2&gt;Professions&lt;/h2&gt;&lt;h3&gt;Tailoring&lt;/h3&gt;&lt;ul&gt;
&lt;li&gt;The cooldown on Mooncloth has been reduced to 72 hours.&lt;/li&gt;&lt;/ul&gt;</description></item>
<item><title>WoW: Forever Hotfixes - December 10, 2026</title><link>https://us.forums.blizzard.com/en/wow/t/x/2403040/23</link>
<pubDate>Fri, 11 Dec 2026 02:13:00 +0000</pubDate><description>Barrow Deeps: all enemies' melee damage reduced by 25%.</description></item>
</channel></rss>"""

TRACKER = """<rss><channel>
<item><title>Retail Class Tuning</title><link>https://us.forums.blizzard.com/en/wow/t/1/1</link>
<pubDate>Tue, 15 Dec 2026 20:00:00 +0000</pubDate><description>Priest: Penance damage reduced.</description></item>
</channel></rss>"""


def _cfg():
    """The real fact list, wound back to the morning of Dec 15 (the tuning announced, not live) so the tests keep
    their scenario when a patch watch session moves checked_through and confirms facts."""
    cfg = pw.load(REPO_ROOT / "config" / "patch_watch.yaml")
    cfg["checked_through"] = "2026-12-15T01:09:30Z"
    cfg["handled"] = []
    for f in cfg["facts"]:
        if f["id"] in ("penance-healing", "soul-warding", "power-infusion"):
            f["status"] = "announced"
            f["checked"] = "2026-12-15"
    return cfg


def _store(tmp_path: Path) -> Store:
    return Store(tmp_path / "data", tmp_path / "cache")


def _fetch(url):
    return HOTFIX if "2403040" in url else TRACKER


def test_the_config_loads_and_every_fact_has_a_plan_status_and_terms():
    cfg = _cfg()
    assert len(cfg["facts"]) >= 25
    ids = [f["id"] for f in cfg["facts"]]
    assert len(ids) == len(set(ids))
    for f in cfg["facts"]:
        assert f["plan"] in pw.PLAN_NAMES, f["id"]
        assert f["status"] in ("confirmed", "unconfirmed", "announced"), f["id"]
        assert f["fact"] and f["source"] and f["affects"], f["id"]
        if f["status"] in ("confirmed", "announced") and str(f["source"]).startswith("http"):
            assert "blizzard" in f["source"] or "warcrafttavern" in f["source"], f["id"]


def test_a_line_is_read_with_its_section_so_shaman_lines_are_not_priest_lines():
    from wowgold.research import parse_feed
    post = parse_feed(HOTFIX)[0]
    hits = {h["fact"]: h for h in pw.match_post(post, _cfg()["facts"])}
    assert "penance-healing" in hits and "soul-warding" in hits and "mooncloth" in hits
    assert hits["penance-healing"]["lines"] == ["Priest: Penance base healing increased by 100%."]
    assert all("Riptide" not in x for x in hits["priest-class"]["lines"])
    assert hits["mooncloth"]["plan"] == "professions"


def test_check_keeps_new_posts_after_checked_through_skips_old_and_other_games(tmp_path):
    st = _store(tmp_path)
    rep = pw.check(_cfg(), st, fetch=_fetch, now=NOW)
    assert rep["ran"] and not rep["errors"]
    assert [e["title"] for e in rep["new"]] == ["WoW: Forever Hotfixes - December 15, 2026"]   # Dec 10 is before
    again = pw.check(_cfg(), st, fetch=_fetch, now=NOW)            # within the hour: no fetch at all
    assert not again["ran"]
    later = pw.check(_cfg(), st, fetch=_fetch, now=NOW.replace(hour=5))
    assert later["ran"] and not later["new"] and later["open"] == 1  # seen: not called out twice


def test_a_dead_feed_is_reported_not_raised(tmp_path):
    def bad(url):
        raise ConnectionError("x")
    rep = pw.check(_cfg(), _store(tmp_path), fetch=bad, now=NOW)
    assert rep["ran"] and len(rep["errors"]) == 2 and not rep["new"]


def test_callout_names_the_plans_quotes_blizzard_and_lists_files(tmp_path):
    st = _store(tmp_path)
    pw.check(_cfg(), st, fetch=_fetch, now=NOW)

    class D:
        sent = []

        def post(self, payload):
            self.sent.append(payload)
            return True

    d = D()
    assert pw.notify(st, d) == 1 and pw.notify(st, d) == 0       # once per post
    emb = d.sent[0]["embeds"][0]
    assert emb["title"].startswith("Patch watch: WoW: Forever Hotfixes")
    assert "> Priest: Penance base healing increased by 100%." in emb["description"]
    assert "announced: is it live now?" in emb["description"]
    assert "config/income60.yaml" in emb["description"]
    assert "Talents" in emb["footer"]["text"] and "Professions" in emb["footer"]["text"]
    assert pw.close(st, ["https://us.forums.blizzard.com/en/wow/t/x/2403040/24"]) == 1


def test_stale_flags_announced_facts_left_unconfirmed():
    out = {x["fact"]: x["why"] for x in pw.stale(_cfg(), today=datetime(2026, 12, 20, tzinfo=timezone.utc))}
    assert out.get("penance-healing", "").startswith("announced")
    assert "mooncloth" not in out


def test_a_post_listed_as_handled_drops_out_at_the_next_check(tmp_path):
    st = _store(tmp_path)
    cfg = _cfg()
    pw.check(cfg, st, fetch=_fetch, now=NOW)
    cfg["handled"] = ["https://us.forums.blizzard.com/en/wow/t/x/2403040/24"]
    assert pw.check(cfg, st, fetch=_fetch, now=NOW.replace(hour=5))["open"] == 0


def test_a_retitled_thread_does_not_bring_a_handled_post_back(tmp_path):
    """Dec 19: Blizzard renamed the hotfix thread to its newest day and post 28 came back under the new title's link."""
    st = _store(tmp_path)
    cfg = _cfg()
    pw.check(cfg, st, fetch=_fetch, now=NOW)
    retitled = HOTFIX.replace("/t/x/2403040/24", "/t/wow-forever-hotfixes-december-16-2026/2403040/24")
    rep = pw.check(cfg, st, fetch=lambda url: retitled if "2403040" in url else TRACKER, now=NOW.replace(hour=5))
    assert not rep["new"] and rep["open"] == 1                     # the same post, not a second callout
    cfg["handled"] = ["https://us.forums.blizzard.com/en/wow/t/wow-forever-hotfixes-december-15-2026/2403040/24"]
    assert pw.check(cfg, st, fetch=_fetch, now=NOW.replace(hour=7))["open"] == 0
    assert pw.post_key("https://us.forums.blizzard.com/en/wow/t/2403040/24") == "us.forums.blizzard.com/t/2403040/24"
