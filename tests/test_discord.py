"""Nixxle (two-way Discord) and the decision inbox. No network: Discord and GitHub are faked."""

import json
import re
import shutil
from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib.parse import unquote

import pytest

from wowgold import inbox
from wowgold.config import Paths
from wowgold.discord_bot import DiscordAPI, DiscordError, SiteData, parse_command, poll, snowflake_time
from wowgold.store import Store

REPO = Path(__file__).resolve().parents[1]
OWNER, STRANGER, BOT, CH = "111", "222", "999", "C1"
NOW = datetime(2026, 11, 28, 18, 0, tzinfo=timezone.utc)


def sid(ts: datetime, n: int = 0) -> str:
    """A Discord snowflake for a time (so uids and cards line up with real ids)."""
    return str(((int(ts.timestamp() * 1000) - 1420070400000) << 22) + n)


class Resp:
    def __init__(self, status=200, data=None, headers=None):
        self.status_code, self._data, self.headers = status, data, headers or {}
        self.content = b"" if data is None else b"x"
        self.text = json.dumps(data) if data is not None else ""

    def json(self):
        if self._data is None:
            raise ValueError("no body")
        return self._data


def _key(m: dict) -> int:
    """A message's id as a number; a malformed one (a test plants a few) sorts first."""
    try:
        return int(m.get("id"))
    except (TypeError, ValueError):
        return 0


class FakeDiscord:
    """Just enough of Discord's REST API: one channel, messages, reactions, edits, a rate limit on demand."""

    def __init__(self):
        self.messages: list[dict] = []
        self.sent: list[dict] = []
        self.edits: list[tuple[str, dict]] = []
        self.reactions: dict[tuple[str, str], list[str]] = {}
        self.limit_next = 0
        self.n = 0

    def say(self, author: str, content: str, at: datetime = NOW) -> str:
        self.n += 1
        mid = sid(at, self.n)
        self.messages.append({"id": mid, "content": content, "author": {"id": author}, "reactions": []})
        return mid

    def react(self, mid: str, emoji: str, user: str) -> None:
        self.reactions.setdefault((mid, emoji), []).append(user)
        for m in self.messages:
            if m["id"] == mid:
                rs = {r["emoji"]["name"]: r for r in m["reactions"]}
                r = rs.get(emoji) or {"emoji": {"name": emoji}, "count": 0, "me": False}
                r["count"] += 1
                r["me"] = r["me"] or user == BOT
                if emoji not in rs:
                    m["reactions"].append(r)

    def request(self, method, url, headers=None, params=None, json=None, timeout=None):
        assert headers["Authorization"] == "Bot TOKEN"
        if self.limit_next:
            self.limit_next -= 1
            return Resp(429, {"retry_after": 0.25, "global": False})
        path = url.split("/api/v10", 1)[1]
        parts = [unquote(p) for p in path.strip("/").split("/")]
        if path == "/users/@me":
            return Resp(200, {"id": BOT, "bot": True})
        if parts[:3] == ["channels", CH, "messages"] and len(parts) == 3:
            if method == "GET":
                ms = sorted(self.messages, key=_key)
                if params and params.get("after"):
                    ms = [m for m in ms if _key(m) > int(params["after"])][: params.get("limit", 50)]
                else:
                    ms = ms[-int((params or {}).get("limit", 50)):]
                return Resp(200, list(reversed(ms)))  # newest first, like Discord
            self.n += 1
            # a new message is newer than every other one, as in Discord (a reply comes after its command)
            mid = str(max([int(sid(NOW, 5000 + self.n))] + [_key(x) + 1 for x in self.messages]))
            m = {"id": mid, "content": (json or {}).get("content"), "embeds": (json or {}).get("embeds") or [],
                 "author": {"id": BOT, "bot": True}, "reactions": [], "reply_to": ((json or {}).get("message_reference") or {}).get("message_id"),
                 "message_reference": (json or {}).get("message_reference"), "nonce": (json or {}).get("nonce")}
            self.messages.append(m)
            self.sent.append(m)
            return Resp(200, m)
        if parts[:3] == ["channels", CH, "messages"] and len(parts) == 4:
            m = next((x for x in self.messages if x["id"] == parts[3]), None)
            if method == "PATCH":
                self.edits.append((parts[3], json))
                return Resp(200, m)
            return Resp(200, m) if m else Resp(404, {"message": "Unknown Message"})
        if parts[:3] == ["channels", CH, "messages"] and parts[4] == "reactions":
            mid, emoji = parts[3], parts[5]
            if method == "PUT":
                self.react(mid, emoji, BOT)
                return Resp(204)
            return Resp(200, [{"id": u} for u in self.reactions.get((mid, emoji), [])])
        return Resp(404, {"message": f"no route {method} {path}"})

    def bot_said(self) -> str:
        return "\n".join((m.get("content") or "") + " ".join(e.get("description", "") + e.get("title", "") for e in m["embeds"])
                         for m in self.sent)


@pytest.fixture
def world(tmp_path):
    repo = tmp_path / "repo"
    shutil.copytree(REPO / "config", repo / "config")
    (repo / "research" / "updates").mkdir(parents=True)
    from wowgold.research import _yaml
    doc = {"created": "2026-11-28T16:00:00+00:00", "trigger": "weekly", "findings": [
        {"id": "R20261128-1600-01", "type": "runup_check", "title": "Fire protection runs up before raids", "summary": "s1",
         "evidence": {}, "confidence": 0.5, "impact": "medium", "status": "pending",
         "patch": [{"op": "set", "file": "config/priors.yaml", "path": "event_types.raid_unlock.tags.resist_fire.runup", "value": 0.6}]},
        {"id": "R20261128-1600-02", "type": "calendar_check", "title": "Confirm Winter Veil", "summary": "s2", "evidence": {},
         "confidence": 0.4, "impact": "low", "status": "pending",
         "patch": [{"op": "calendar_set", "id": "winter-veil-2026", "field": "confidence", "value": "confirmed"}]},
        {"id": "R20261128-1600-03", "type": "new_mover", "title": "Third", "summary": "s3", "evidence": {}, "confidence": 0.4,
         "impact": "low", "status": "pending", "patch": [{"op": "note"}]},
    ]}
    with (repo / "research" / "updates" / "20261128-1600.yaml").open("w", encoding="utf-8") as fh:
        _yaml.dump(doc, fh)
    paths = Paths(repo=repo, data=tmp_path / "data", cache=tmp_path / "cache", site_out=tmp_path / "site")
    store = Store(paths.data, paths.cache)
    store.write_json("state/wagers.json", {"generated": NOW.isoformat(), "wagers": [
        {"id": "swing:2447:2026-11-28", "kind": "swing", "item": 2447, "name": "Peacebloom", "qty": 20, "entry": 1250,
         "cost": 25000, "target": 1500, "by": "2026-12-05", "floor": 10, "stop": 1000, "p_hit": 0.62, "upside": 12000,
         "downside": -3500, "ev": 4200, "risk": "low", "why": "Liquid and at the bottom of its range.", "source": "forecast"},
        {"id": "event:13463:2026-11-28", "kind": "event", "item": 13463, "name": "Dreamfoil", "qty": 10, "entry": 9000,
         "cost": 90000, "target": 13000, "by": "2026-12-09", "floor": 100, "stop": None, "p_hit": 0.41, "upside": 33500,
         "downside": -20000, "ev": 2100, "risk": "medium", "why": "Raid run-up.", "source": "forecast"},
    ]})
    store.write_json("state/flips.json", {"generated": NOW.isoformat(), "flips": [
        {"item": 2589, "name": "Linen Cloth", "buy_under": 9, "vendor": 13, "units": 40, "profit": 160}]})
    site = tmp_path / "site" / "data"
    site.mkdir(parents=True)
    (site / "plan.json").write_text(json.dumps({
        "headline": "1 to sell, 1 to buy, 0 cooldowns, 0 alerts", "minutes": 5, "data_as_of": "2026-11-28T16:00:00+00:00",
        "capital": {"gold": 119800, "reserve_goal": {"name": "Riding at 40", "gold": 1200000, "progress": 0.1},
                    "play_money": {"budget": 50000, "exposure": 18000, "available": 32000}},
        "sell": [{"name": "Light Leather", "qty": 40, "price": 75}], "buy": [{"name": "Peacebloom", "qty": 20, "max_price": 1250, "target": 1500}],
        "flip_watch": {"items": [{"name": "Blinding Powder", "rate": 0.6, "profit": 270}], "min_profit": 100, "margin": 0.05,
                       "results": {"bought": 15, "sold": 5, "profit": 125, "since": "2026-11-28"}},
        "craft": [], "alerts": [], "alert_floor": 10000, "alert_floor_held": 5000, "alert_mode": "leveling"}), encoding="utf-8")
    (site / "summary.json").write_text(json.dumps({"data_as_of": "2026-11-28T16:00:00+00:00", "data_source": "api"}), encoding="utf-8")
    (site / "lab.json").write_text(json.dumps({"leaders": [
        {"name": "Bargain Hunter #12", "desc": "Buys herbs on dips.", "fitness": 2.4, "ret": 0.061}], "luck": {"p95": 1.7}}), encoding="utf-8")
    return {"paths": paths, "store": store, "fake": FakeDiscord(), "site": SiteData(site_dir=tmp_path / "site", session=NoNet())}


class NoNet:
    """Tests never reach GitHub Pages: a dashboard file that isn't on disk is simply missing."""

    def get(self, url, timeout=None):
        return Resp(404, {"message": "not here"})


def run(w, owner=OWNER, now=NOW, **kw):
    """One workflow run: a fresh client each time, like production."""
    api = DiscordAPI("TOKEN", session=w["fake"], sleep=lambda s: None)
    return poll(w["paths"], w["store"], token="TOKEN", channel=CH, owner=owner, api=api, site=w["site"], now=now,
                sync_issues=False, **kw)


def finding_status(w, fid):
    from wowgold.research import load_update
    doc = load_update(w["paths"].research / "updates" / "20261128-1600.yaml")
    return next(f["status"] for f in doc["findings"] if f["id"] == fid)


def unpause(w):
    """These tests are about changing the War Chest: lift the owner's pause (it waits for riding in the real config)."""
    p = w["paths"].config / "settings.yaml"
    p.write_text("\n".join(l for l in p.read_text(encoding="utf-8").splitlines() if "paused_until:" not in l) + "\n", encoding="utf-8")


def reopen_riding(w):
    """Riding was bought Dec 12 (riding40 done in the real config) and the War Chest waits for the Tailoring switch since
    Dec 15: these tests are about the War Chest while it waits for riding, so the copy marks riding40 open again and
    points the pause at it."""
    p = w["paths"].config / "settings.yaml"
    text, n = re.subn(r"(- id: riding40\n(?:[ \t]+[^\n]*\n)*?[ \t]+)done: true", r"\1done: false", p.read_text(encoding="utf-8"), count=1)
    assert n == 1
    text, n = re.subn(r"paused_until: \S+", "paused_until: riding40", text, count=1)
    assert n == 1
    p.write_text(text, encoding="utf-8")


def warm(w):
    """First poll: sets the cursor, greets, posts cards. Returns after clearing what was sent."""
    run(w)
    w["fake"].sent.clear()


# ----------------------------------------------------------------------------- parsing
def test_parse_command():
    assert parse_command("!help") == ("help", [])
    assert parse_command("status?") == ("status", [])
    assert parse_command("accept 01 03") == ("accept", ["01", "03"])
    assert parse_command("War chest 10g") == ("warchest", ["10g"])
    assert parse_command(f"<@{BOT}> wagers", BOT) == ("wagers", [])
    assert parse_command("hire R20261128-1600-01") == ("accept", ["R20261128-1600-01"])
    assert parse_command("mount done") == ("mount", ["done"])
    assert parse_command("pass 2") == ("ignore", ["2"])
    assert parse_command("hello there") is None
    assert parse_command("status of the raid is that we all wiped twice on the dragon") is None
    assert parse_command("!dance") == ("unknown", ["dance"])
    assert parse_command("") is None


def test_snowflake_time_roundtrip():
    assert abs((snowflake_time(sid(NOW)) - NOW).total_seconds()) < 0.01


# ----------------------------------------------------------------------------- first poll, cards, state
def test_first_poll_greets_and_posts_cards_once(world):
    w, fake = world, world["fake"]
    fake.say(OWNER, "!status")        # history from before the bot existed is not answered
    rep = run(w)
    said = fake.bot_said()
    assert "Nixxle here" in said and "Confirm Winter Veil" in said and "Peacebloom" in said
    assert rep["cards"] == 5           # 3 findings + 2 wagers, capped at 5 a poll
    st = w["store"].read_json("state/discord.json")
    assert st["cursor"] and len(st["cards"]) == 5
    card = next(m for m in fake.sent if m["embeds"] and "Peacebloom" in m["embeds"][0]["title"])
    assert "Chance 62%" in card["embeds"][0]["description"] and "up +1g 20s" in card["embeds"][0]["description"]
    assert fake.reactions[(card["id"], "✅")] == [BOT] and fake.reactions[(card["id"], "❌")] == [BOT]
    fake.sent.clear()
    rep = run(w)                       # nothing new: nothing said, nothing posted again
    assert rep["cards"] == 0 and fake.sent == [] and rep["commands"] == 0
    before = (w["paths"].data / "state" / "discord.json").read_text(encoding="utf-8")
    run(w)                             # (the cursor has moved past Nixxle's own posts) idle: the state isn't rewritten
    assert (w["paths"].data / "state" / "discord.json").read_text(encoding="utf-8") == before


# ----------------------------------------------------------------------------- commands
def test_status_without_the_dashboard(world, tmp_path):
    w, fake = world, world["fake"]
    warm(w)
    w["site"] = SiteData(site_dir=tmp_path / "nowhere", session=NoNet())
    fake.say(OWNER, "status")
    run(w)
    said = fake.bot_said()
    assert "didn't answer" in said and "War Chest (play money): 25g, at most 5.0g a wager" in said and "no character" not in said


def test_the_quest_log_keeps_a_trip_under_the_floor_to_one_line(world, tmp_path):
    """A town trip worth less than the floor for selling what he holds isn't today's errand: `quests` says what it
    comes to in one line and doesn't list the sells (the dashboard and the Quest Log in game do)."""
    w, fake = world, world["fake"]
    p = tmp_path / "site" / "data" / "plan.json"
    plan = json.loads(p.read_text(encoding="utf-8"))
    plan["sell_batch"] = {"count": 1, "posts": 1, "vendor": 0, "gold": 2850, "minutes": 1, "floor": 5000, "clears": False,
                          "text": "Not worth a trip yet: about 28s 50c in all; a trip is worth it from 50s. "
                                  "Post 1 item next time you're in town."}
    p.write_text(json.dumps(plan), encoding="utf-8")
    warm(w)
    fake.say(OWNER, "quests")
    run(w)
    said = fake.bot_said()
    assert "**Sell:** Not worth a trip yet: about 28s 50c in all" in said and "Light Leather ×40" not in said


def test_read_only_commands_answer_anyone(world):
    w, fake = world, world["fake"]
    warm(w)
    for text in ("status", "!quests", "wagers", "flips", "arena", "report", "!help"):
        fake.say(STRANGER, text)
    rep = run(w)
    assert rep["commands"] == 7
    said = fake.bot_said()
    assert "Gold on your characters: 11g 98s" in said and "War Chest (play money): 3g 20s free of 5g" in said
    assert "Alerts: worth 1g+ to you (50s+ to sell what you hold); leveling mode until 60" in said
    assert "Light Leather ×40" in said and "Quest Log: your next 10 minutes" in said
    assert "1. Peacebloom ×20" in said and "62%" in said
    assert "Linen Cloth: buy under 9c, merchant pays 13c" in said
    assert "**Watch list**: 1 item for *Search flips* at the AH. Most often: Blinding Powder (60% of looks, ~2s 70c)." in said
    assert "**Experiment** since Nov 28: 15 bought, 5 sold to merchants, 1s 25c profit." in said
    assert "Bargain Hunter #12" in said and "Murloc line: +1.70" in said
    assert "#01" in said and "Fire protection" in said
    assert all(m["reply_to"] for m in fake.sent)


def test_changing_commands_are_owner_only(world):
    w, fake = world, world["fake"]
    warm(w)
    fake.say(STRANGER, "accept 01")
    run(w)
    assert "Only the boss" in fake.bot_said()
    assert finding_status(w, "R20261128-1600-01") == "pending"
    assert inbox.load(w["store"]) == []


def test_without_owner_id_changes_are_refused(world):
    w, fake = world, world["fake"]
    run(w, owner="")
    fake.sent.clear()
    fake.say(OWNER, "accept 01")
    run(w, owner="")
    assert "DISCORD_OWNER_ID" in fake.bot_said()
    assert finding_status(w, "R20261128-1600-01") == "pending"


def test_accept_and_ignore_by_command(world):
    w, fake = world, world["fake"]
    warm(w)
    fake.say(OWNER, "accept 01")
    fake.say(OWNER, "ignore R20261128-1600-02 07")
    rep = run(w)
    assert finding_status(w, "R20261128-1600-01") == "accepted"
    assert finding_status(w, "R20261128-1600-02") == "ignored"
    assert finding_status(w, "R20261128-1600-03") == "pending"   # one decision never ignores the rest
    said = fake.bot_said()
    assert "Accepted R20261128-1600-01" in said and "Ignored R20261128-1600-02" in said and "#07" in said
    assert "runup: 0.6" in (w["paths"].config / "priors.yaml").read_text(encoding="utf-8")
    recs = [json.loads(x) for x in (w["paths"].research / "decisions.jsonl").read_text(encoding="utf-8").splitlines()]
    assert {r["id"] for r in recs} == {"R20261128-1600-01", "R20261128-1600-02"}
    assert all("(Discord)" in r["decided_by"] for r in recs)
    assert len(rep["inbox"]["applied"]) == 2
    # the cards for those findings get closed with the outcome
    st = w["store"].read_json("state/discord.json")
    closed = [mid for mid, c in st["cards"].items() if c["kind"] == "research" and c.get("closed")]
    assert len(closed) == 2
    edits = " ".join(e["embeds"][0]["description"] for mid, e in fake.edits if mid in closed)
    assert "Accepted by command" in edits and "Ignored by command" in edits


def test_place_and_skip_wagers(world):
    w, fake = world, world["fake"]
    warm(w)
    fake.say(OWNER, "place 1")
    fake.say(OWNER, "skip event:13463:2026-11-28")
    fake.say(OWNER, "place 9")
    run(w)
    log = w["store"].read_jsonl("ledger/wager_decisions.jsonl")
    assert [(r["wager"], r["action"]) for r in log] == [("swing:2447:2026-11-28", "place"), ("event:13463:2026-11-28", "skip")]
    said = fake.bot_said()
    assert "Placed wager Peacebloom ×20" in said and "No wager `9`" in said


def test_warchest_and_goals(world):
    w, fake = world, world["fake"]
    unpause(w)
    warm(w)
    fake.say(OWNER, "warchest 5000")
    fake.say(OWNER, "war chest 15")
    fake.say(OWNER, "goal done nope")
    fake.say(OWNER, "goal done dualspec40")      # riding40 is done in the real config since Dec 12
    run(w)
    said = fake.bot_said()
    assert "between 0 and 1000" in said and "no reserve goal 'nope'" in said
    cfg = (w["paths"].config / "settings.yaml").read_text(encoding="utf-8")
    assert "budget_gold: 15" in cfg and "# Play money: a fixed carve-out" in cfg   # comments survive
    from wowgold.config import load_yaml
    s = load_yaml(w["paths"].config / "settings.yaml")
    assert next(g for g in s["capital"]["reserve_goals"] if g["id"] == "riding40")["done"] is True
    assert next(g for g in s["capital"]["reserve_goals"] if g["id"] == "dualspec40")["done"] is True
    recs = [json.loads(x) for x in (w["paths"].research / "decisions.jsonl").read_text(encoding="utf-8").splitlines()]
    assert {r["type"] for r in recs} == {"setting"} and len(recs) == 2
    assert any(r["patch"][0].get("old") == 25 and r["patch"][0].get("value") == 15 for r in recs)   # 25g since Dec 14


# ----------------------------------------------------------------------------- reactions
def test_reactions_decide_cards(world):
    w, fake = world, world["fake"]
    warm(w)
    st = w["store"].read_json("state/discord.json")
    by_target = {c["target"]: mid for mid, c in st["cards"].items()}
    fake.react(by_target["R20261128-1600-03"], "❌", OWNER)
    fake.react(by_target["swing:2447:2026-11-28"], "✅", OWNER)
    fake.react(by_target["R20261128-1600-01"], "✅", STRANGER)          # not the boss: ignored
    both = by_target["event:13463:2026-11-28"]
    fake.react(both, "✅", OWNER)
    fake.react(both, "❌", OWNER)                                       # both: wait for a clear answer
    run(w)
    assert finding_status(w, "R20261128-1600-03") == "ignored"
    assert finding_status(w, "R20261128-1600-01") == "pending"
    log = w["store"].read_jsonl("ledger/wager_decisions.jsonl")
    assert [(r["wager"], r["action"]) for r in log] == [("swing:2447:2026-11-28", "place")]
    edited = {mid for mid, _ in fake.edits}
    assert by_target["R20261128-1600-03"] in edited and by_target["swing:2447:2026-11-28"] in edited
    st = w["store"].read_json("state/discord.json")
    assert st["cards"][by_target["swing:2447:2026-11-28"]]["decided"] == "place"
    # the same reactions seen again add nothing
    n = len(inbox.load(w["store"]))
    run(w)
    assert len(inbox.load(w["store"])) == n and len(w["store"].read_jsonl("ledger/wager_decisions.jsonl")) == 1


def test_cards_and_the_report_show_the_exact_change_a_finding_makes(world):
    """✅ applies the patch, so the card and `report` show it (research.patch_summary), not only the finding's words."""
    w, fake = world, world["fake"]
    run(w)
    change = "priors event_types.raid_unlock.tags.resist_fire.runup: (unset) → 0.6"
    card = next(m for m in fake.sent if m["embeds"] and m["embeds"][0]["footer"]["text"] == "R20261128-1600-01")
    assert change in card["embeds"][0]["description"]
    winter = next(m for m in fake.sent if m["embeds"] and m["embeds"][0]["footer"]["text"] == "R20261128-1600-02")
    assert "calendar winter-veil-2026: confidence → confirmed" in winter["embeds"][0]["description"]
    fake.sent.clear()
    fake.say(OWNER, "report")
    run(w)
    said = fake.bot_said()
    assert "changes:" in said and change in said


def test_the_owners_discord_id_never_reaches_the_public_logs(world):
    """DISCORD_OWNER_ID is a secret and the data branch, research/decisions.jsonl and the wager log are public: a
    decision by command or by reaction is recorded as the owner's, without the id."""
    w, fake = world, world["fake"]
    real = "180000000000000001"                       # an 18-digit id, like a real one
    run(w, owner=real)
    fake.sent.clear()
    st = w["store"].read_json("state/discord.json")
    by_target = {c["target"]: mid for mid, c in st["cards"].items()}
    fake.say(real, "accept 01")
    fake.say(real, "skip 2")
    fake.react(by_target["R20261128-1600-03"], "❌", real)
    fake.react(by_target["swing:2447:2026-11-28"], "✅", real)
    run(w, owner=real)
    assert finding_status(w, "R20261128-1600-01") == "accepted" and finding_status(w, "R20261128-1600-03") == "ignored"
    log = {r["wager"]: r for r in w["store"].read_jsonl("ledger/wager_decisions.jsonl")}
    assert log["swing:2447:2026-11-28"]["action"] == "place" and log["event:13463:2026-11-28"]["action"] == "skip"
    assert {d["by"] for d in inbox.load(w["store"])} == {"owner"}
    leaks = [str(p) for root in (w["paths"].data, w["paths"].research) for p in root.rglob("*")
             if p.is_file() and real in p.read_text(errors="ignore", encoding="utf-8")]
    assert leaks == []
    recs = [json.loads(x) for x in (w["paths"].research / "decisions.jsonl").read_text(encoding="utf-8").splitlines()]
    assert {r["decided_by"] for r in recs} == {"owner (Discord)"}


def test_game_decisions_are_applied_without_discord(world):
    w = world
    inbox.append(w["store"], [{"uid": "addon:Edgarr:1764340000:1", "source": "addon", "at": NOW.isoformat(), "kind": "research",
                               "target": "R20261128-1600-02", "action": "accept", "by": "Edgarr"}])
    rep = poll(w["paths"], w["store"], token="", channel="", owner="", site=w["site"], now=NOW, sync_issues=False)
    assert rep["discord"] is False and finding_status(w, "R20261128-1600-02") == "accepted"
    rec = json.loads((w["paths"].research / "decisions.jsonl").read_text(encoding="utf-8").splitlines()[-1])
    assert rec["decided_by"] == "Edgarr (game)"


def test_game_decisions_are_announced(world):
    w, fake = world, world["fake"]
    warm(w)
    inbox.append(w["store"], [{"uid": "addon:Edgarr:1764340000:1", "source": "addon", "at": NOW.isoformat(), "kind": "wager",
                               "target": "swing:2447:2026-11-28", "action": "place", "by": "Edgarr"}])
    run(w)
    assert "Ledger updated" in fake.bot_said() and "(from the game)" in fake.bot_said()


# ----------------------------------------------------------------------------- inbox
def test_inbox_dedupes_and_processes_once(world):
    w = world
    d = inbox.make("discord", OWNER, "research", "R20261128-1600-01", "accept", at=NOW, n="m1")
    assert inbox.append(w["store"], [d, dict(d)]) == 1
    assert inbox.append(w["store"], [d]) == 0
    r1 = inbox.process(w["paths"], w["store"], now=NOW, sync_issues=False)
    r2 = inbox.process(w["paths"], w["store"], now=NOW, sync_issues=False)
    assert len(r1["applied"]) == 1 and r2 == {"applied": [], "failed": [], "skipped": [], "decided": []}
    # a second decision on an already-decided finding is a no-op
    inbox.append(w["store"], [inbox.make("discord", OWNER, "research", "R20261128-1600-01", "ignore", at=NOW, n="m2")])
    r3 = inbox.process(w["paths"], w["store"], now=NOW, sync_issues=False)
    assert "already accepted" in r3["skipped"][0]["msg"] and finding_status(w, "R20261128-1600-01") == "accepted"


def test_inbox_rejects_bad_decisions(world):
    w = world
    inbox.append(w["store"], [
        {"uid": "discord:1:1:a", "source": "discord", "kind": "research", "target": "R20990101-0000-01", "action": "accept"},
        {"uid": "discord:1:1:b", "source": "discord", "kind": "wager", "target": "x:1:2", "action": "accept"},
        {"uid": "discord:1:1:c", "source": "pigeon", "kind": "wager", "target": "x:1:2", "action": "place"},
        {"uid": "discord:1:1:d", "source": "discord", "kind": "setting", "target": "game.fees.faction_cut", "action": "set", "value": 0},
    ])
    rep = inbox.process(w["paths"], w["store"], now=NOW, sync_issues=False)
    msgs = [r["msg"] for r in rep["failed"]]
    assert len(msgs) == 4 and "no scout report" in msgs[0] and "not 'accept'" in msgs[1] and "pigeon" in msgs[2]
    assert "can't be changed" in msgs[3]
    assert "faction_cut: 0.05" in (w["paths"].config / "settings.yaml").read_text(encoding="utf-8")


def test_setting_validation():
    raw = {"capital": {"reserve_goals": [{"id": "riding40"}], "play_money": {"budget_gold": 5, "max_per_bet_gold": 1}}}
    assert inbox.check_setting("capital.play_money.budget_gold", "7.5g", raw) == 7.5
    assert inbox.check_setting("capital.play_money.max_per_bet_gold", "2", raw) == 2
    assert inbox.check_setting("capital.reserve_goals.riding40.done", "done", raw) is True
    for key, val in (("capital.play_money.budget_gold", "-1"), ("capital.play_money.budget_gold", "lots"),
                     ("capital.play_money.max_per_bet_gold", 500), ("capital.reserve_goals.riding60.done", True),
                     ("capital.reserve_goals.riding40.done", "maybe"), ("bets.best_bets_count", 3)):
        with pytest.raises(inbox.DecisionError):
            inbox.check_setting(key, val, raw)
    # the War Chest is play money: never more than the gold you have, and a big change must be said twice
    with pytest.raises(inbox.DecisionError, match="14.01g on your characters"):
        inbox.check_setting("capital.play_money.budget_gold", "20", raw, gold_copper=140_081)
    with pytest.raises(inbox.NeedsConfirmation, match="confirm warchest 12"):
        inbox.check_setting("capital.play_money.budget_gold", "12", raw, gold_copper=140_081)
    assert inbox.check_setting("capital.play_money.budget_gold", "12", raw, gold_copper=140_081, confirmed=True) == 12
    with pytest.raises(inbox.NeedsConfirmation):
        inbox.check_setting("capital.play_money.budget_gold", "2", raw)            # less than half: also confirm
    with pytest.raises(inbox.DecisionError, match="bigger than the War Chest"):
        inbox.check_setting("capital.play_money.max_per_bet_gold", "6", raw)


# ----------------------------------------------------------------------------- REST client
def test_rate_limit_is_respected():
    fake = FakeDiscord()
    slept = []
    api = DiscordAPI("TOKEN", session=fake, sleep=slept.append)
    fake.limit_next = 2
    assert api.me()["id"] == BOT
    assert slept == [0.25, 0.25] and api.calls == 3
    fake.limit_next = 10
    with pytest.raises(DiscordError):
        api.me()
    # three calls in a row that fail: the client stops trying for the rest of the run
    fake.limit_next = 1000
    for _ in range(3):
        with pytest.raises(DiscordError):
            api.me()
    n = api.calls
    with pytest.raises(DiscordError, match="isn't answering"):
        api.me()
    assert api.calls == n
    # and it never spends more than its time budget
    t = [0.0]
    late = DiscordAPI("TOKEN", session=FakeDiscord(), sleep=lambda s: None, budget_s=10, clock=lambda: t[0])
    assert late.me()["id"] == BOT
    t[0] = 11
    with pytest.raises(DiscordError, match="isn't answering"):
        late.me()


def test_discord_outage_does_not_crash_the_poll(world):
    w, fake = world, world["fake"]
    warm(w)
    fake.limit_next = 1000                       # Discord answers nothing but 429s
    inbox.append(w["store"], [{"uid": "addon:Glas:1:1", "source": "addon", "at": NOW.isoformat(), "kind": "research",
                               "target": "R20261128-1600-03", "action": "accept", "by": "Glas"}])
    rep = run(w)
    assert rep["errors"] and finding_status(w, "R20261128-1600-03") == "accepted"   # the inbox still moved
    assert w["store"].read_json("state/discord.json")["errors"]
    run(w)
    before = (w["paths"].data / "state" / "discord.json").read_text(encoding="utf-8")
    run(w)                                       # the same outage again: no new state to commit
    assert (w["paths"].data / "state" / "discord.json").read_text(encoding="utf-8") == before
    fake.limit_next = 0                          # Discord is back: the card that couldn't be edited gets its outcome
    run(w)
    st = w["store"].read_json("state/discord.json")
    assert not any(c.get("edit_pending") for c in st["cards"].values())
    assert any("Accepted in the game" in e["embeds"][0]["description"] for _, e in fake.edits)


def test_dry_run_changes_nothing(world):
    w, fake = world, world["fake"]
    warm(w)
    before = json.dumps(w["store"].read_json("state/discord.json"), sort_keys=True)
    fake.say(OWNER, "accept 01")
    api = DiscordAPI("TOKEN", session=fake, sleep=lambda s: None, dry_run=True)
    rep = poll(w["paths"], w["store"], token="TOKEN", channel=CH, owner=OWNER, api=api, site=w["site"], now=NOW,
               dry_run=True, sync_issues=False)
    assert rep["decisions"] == 1 and finding_status(w, "R20261128-1600-01") == "pending"
    assert fake.sent == [] and json.dumps(w["store"].read_json("state/discord.json"), sort_keys=True) == before


# ----------------------------------------------------------------------------- GitHub issue sync
class FakeGitHub:
    def __init__(self, body):
        self.issue = {"number": 7, "body": body, "state": "open"}
        self.calls = []

    def get(self, url, headers=None, params=None, timeout=None):
        self.calls.append(("GET", url))
        return Resp(200, [self.issue] if self.issue["state"] == "open" else [])

    def patch(self, url, headers=None, json=None, timeout=None):
        self.calls.append(("PATCH", url, json))
        self.issue.update(json)
        return Resp(200, self.issue)

    def post(self, url, headers=None, json=None, timeout=None):
        self.calls.append(("POST", url, json))
        return Resp(201, {})


def test_issue_sync_ticks_and_closes(world):
    w = world
    from wowgold.research import issue_body, load_update
    upd = w["paths"].research / "updates" / "20261128-1600.yaml"
    gh = FakeGitHub(issue_body(load_update(upd), upd.name))
    inbox.append(w["store"], [inbox.make("discord", OWNER, "research", "R20261128-1600-01", "accept", at=NOW, n="a"),
                              inbox.make("discord", OWNER, "research", "R20261128-1600-02", "ignore", at=NOW, n="b")])
    rep = inbox.process(w["paths"], w["store"], now=NOW, sync_issues=False)
    decided = [{"update": upd.name, "id": r["target"], "status": "accepted" if r["action"] == "accept" else "ignored"}
               for r in rep["applied"]]
    out = inbox.sync_research_issues(w["paths"], decided, token="T", repo="poetac/wowgold", session=gh)
    assert out == {"edited": [7], "closed": []}
    assert "- [x] **R20261128-1600-01**" in gh.issue["body"] and "~~**R20261128-1600-02**~~" in gh.issue["body"]
    from wowgold.research import parse_issue_decisions
    acc, ign = parse_issue_decisions(gh.issue["body"])
    assert acc == ["R20261128-1600-01"] and ign == ["R20261128-1600-03"]   # closing it later can't undo #02
    inbox.append(w["store"], [inbox.make("discord", OWNER, "research", "R20261128-1600-03", "accept", at=NOW, n="c")])
    inbox.process(w["paths"], w["store"], now=NOW, sync_issues=False)
    out = inbox.sync_research_issues(w["paths"], [{"update": upd.name, "id": "R20261128-1600-03", "status": "accepted"}],
                                     token="T", repo="poetac/wowgold", session=gh)
    assert out["closed"] == [7] and gh.issue["state"] == "closed"
    assert inbox.sync_research_issues(w["paths"], decided, token=None, repo=None) == {"skipped": "no GitHub token"}


def test_wager_cards_follow_reissued_wagers_and_are_not_reposted_after_placing(world):
    w, fake = world, world["fake"]
    warm(w)
    st = w["store"].read_json("state/discord.json")
    card = next(mid for mid, c in st["cards"].items() if c["target"] == "swing:2447:2026-11-28")
    # the next day the same swing comes back with a new id and new numbers
    ws = w["store"].read_json("state/wagers.json")
    ws["wagers"][0] = dict(ws["wagers"][0], id="swing:2447:2026-11-29", target=1550)
    w["store"].write_json("state/wagers.json", ws)
    rep = run(w)
    st = w["store"].read_json("state/discord.json")
    assert st["cards"][card]["target"] == "swing:2447:2026-11-29" and not st["cards"][card].get("closed")
    assert rep["cards"] == 0 and any(mid == card and "15s 50c" in e["embeds"][0]["description"] for mid, e in fake.edits)
    fake.react(card, "✅", OWNER)
    run(w)
    log = w["store"].read_jsonl("ledger/wager_decisions.jsonl")
    assert [r["wager"] for r in log] == ["swing:2447:2026-11-29"]
    # days later the same item is suggested again: no new card while the placed wager is fresh
    ws["wagers"][0] = dict(ws["wagers"][0], id="swing:2447:2026-12-03")
    w["store"].write_json("state/wagers.json", ws)
    later = run(w, now=datetime(2026, 12, 3, 18, 0, tzinfo=timezone.utc))
    assert later["cards"] == 0


def test_maxwager_and_short_help(world):
    w, fake = world, world["fake"]
    unpause(w)
    warm(w)
    fake.say(OWNER, "maxwager 2")
    fake.say(OWNER, "!juggle")
    run(w)
    assert "max_per_bet_gold: 2" in (w["paths"].config / "settings.yaml").read_text(encoding="utf-8")
    assert "Never heard of that one" in fake.bot_said()


def test_missing_access_is_diagnosed():
    from wowgold.discord_bot import DiscordError, diagnose_access

    class Stub:
        def __init__(self, guilds):
            self._g = guilds

        def guilds(self):
            if isinstance(self._g, Exception):
                raise self._g
            return self._g

    assert "isn't in any server" in diagnose_access(Stub([]))
    assert "in 1 server(s) but can't see this channel" in diagnose_access(Stub([{"id": "1", "name": "secret"}]))
    assert "secret" not in diagnose_access(Stub([{"id": "1", "name": "secret"}]))   # public logs: no names
    assert "couldn't list" in diagnose_access(Stub(DiscordError("HTTP 401")))


def test_only_staked_undecided_wagers_get_cards():
    from wowgold.discord_bot import Bot

    class FakeAPI:
        def __init__(self):
            self.sent = []

        def send(self, channel, content=None, embeds=None):
            self.sent.append(embeds[0]["title"])
            return {"id": str(len(self.sent))}

        def react(self, *a):
            pass

    class FakeStore:
        def read_jsonl(self, rel):
            return []

    bot = Bot.__new__(Bot)
    bot.api, bot.channel, bot.store = FakeAPI(), "1", FakeStore()
    from datetime import datetime, timezone
    bot.now = datetime(2026, 11, 28, 12, tzinfo=timezone.utc)
    bot.state = {"posted": {}, "cards": {}, "recent": {}, "daily": {}}
    bot.errors = []
    bot.findings = lambda: []
    bot.wagers = lambda: [{"id": "swing:1:2026-11-28", "kind": "swing", "item": 1, "name": "A", "qty": 0},
                          {"id": "swing:2:2026-11-28", "kind": "swing", "item": 2, "name": "B", "qty": 5, "decision": "placed"},
                          {"id": "swing:3:2026-11-28", "kind": "swing", "item": 3, "name": "C", "qty": 7}]
    assert bot.post_cards() == 1 and bot.api.sent[0].startswith("Wager: C")


def test_a_big_war_chest_change_needs_confirming(world):
    w, fake = world, world["fake"]
    unpause(w)                                   # 25g since Dec 14: 60 is more than double
    warm(w)
    fake.say(OWNER, "warchest 60")
    run(w)
    said = fake.bot_said()
    assert "confirm warchest 60" in said
    cfg = (w["paths"].config / "settings.yaml").read_text(encoding="utf-8")
    assert "budget_gold: 60" not in cfg
    fake.say(OWNER, "confirm warchest 60", at=NOW + timedelta(minutes=5))
    run(w, now=NOW + timedelta(minutes=6))
    cfg = (w["paths"].config / "settings.yaml").read_text(encoding="utf-8")
    gold = inbox.owner_gold(w["store"])
    if gold is not None and gold < 600_000:
        assert "budget_gold: 60" not in cfg and "on your characters" in fake.bot_said()
    else:
        assert "budget_gold: 60" in cfg


def test_deferred_poll_says_nothing_until_delivered(world):
    from wowgold.discord_bot import deliver

    w, fake = world, world["fake"]
    warm(w)
    fake.say(OWNER, "accept 01", at=NOW + timedelta(minutes=1))
    api = DiscordAPI("TOKEN", session=fake, sleep=lambda s: None)
    rep = poll(w["paths"], w["store"], token="TOKEN", channel=CH, owner=OWNER, api=api, site=w["site"],
               now=NOW + timedelta(minutes=2), sync_issues=False, defer=True)
    assert rep["inbox"]["applied"] and finding_status(w, "R20261128-1600-01") == "accepted"
    assert not fake.sent                                   # nothing said before the pushes
    st = w["store"].read_json("state/discord.json")
    assert st["outbox"]["replies"] and st["outbox"]["decided"]
    out = deliver(w["paths"], w["store"], token="TOKEN", channel=CH, owner=OWNER, api=api, site=w["site"],
                  now=NOW + timedelta(minutes=3), sync_issues=False)
    assert out["replies"] == 1 and "Accepted" in fake.bot_said()
    st = w["store"].read_json("state/discord.json")
    assert "outbox" not in st or not st["outbox"].get("replies")


def test_reapply_restores_main_after_a_reset(world):
    from wowgold.research import _yaml, load_update

    w, fake = world, world["fake"]
    warm(w)
    fake.say(OWNER, "accept 01", at=NOW + timedelta(minutes=1))
    rep = run(w, now=NOW + timedelta(minutes=2))
    uid = rep["inbox"]["applied"][0]["uid"]
    # main was reset to the remote (push conflict): the finding is pending again, the done map still says applied
    upd = w["paths"].research / "updates" / "20261128-1600.yaml"
    doc = load_update(upd)
    for f in doc["findings"]:
        f["status"] = "pending"
    with upd.open("w", encoding="utf-8") as fh:
        _yaml.dump(doc, fh)
    res = inbox.reapply(w["paths"], w["store"], [uid])
    assert [r["uid"] for r in res["applied"]] == [uid] and finding_status(w, "R20261128-1600-01") == "accepted"
    assert inbox.reapply(w["paths"], w["store"], [uid])["skipped"]      # idempotent


def test_the_war_chest_waits_for_riding():
    raw = {"capital": {"reserve_goals": [{"id": "riding40", "name": "Apprentice riding", "done": False}],
                       "play_money": {"budget_gold": 5, "max_per_bet_gold": 1, "paused_until": "riding40"}}}
    for key in ("capital.play_money.budget_gold", "capital.play_money.max_per_bet_gold"):
        with pytest.raises(inbox.DecisionError, match="mount done"):
            inbox.check_setting(key, "3", raw)
    raw["capital"]["reserve_goals"][0]["done"] = True
    assert inbox.check_setting("capital.play_money.budget_gold", "6", raw) == 6


def test_warchest_while_paused_points_to_mount_done(world):
    w, fake = world, world["fake"]
    reopen_riding(w)
    warm(w)
    fake.say(OWNER, "warchest 10", at=NOW + timedelta(minutes=1))
    run(w, now=NOW + timedelta(minutes=2))
    assert "mount done" in fake.bot_said() and "waits for" in fake.bot_said()
    assert "paused_until: riding40" in (w["paths"].config / "settings.yaml").read_text(encoding="utf-8")


def test_a_crash_mid_poll_reads_the_commands_again(world, monkeypatch):
    from wowgold import discord_bot

    w, fake = world, world["fake"]
    warm(w)
    before = w["store"].read_json("state/discord.json")["cursor"]
    fake.say(OWNER, "accept 01", at=NOW + timedelta(minutes=1))

    def boom(*a, **k):
        raise RuntimeError("a bug")

    monkeypatch.setattr(discord_bot.inbox, "append", boom)
    rep = run(w, now=NOW + timedelta(minutes=2))
    assert rep["errors"] and w["store"].read_json("state/discord.json")["cursor"] == before
    monkeypatch.undo()
    rep = run(w, now=NOW + timedelta(minutes=3))
    assert rep["inbox"]["applied"] and finding_status(w, "R20261128-1600-01") == "accepted"

def test_today_leads_with_the_next_ten_minutes_and_money_reads_like_the_game():
    from wowgold.discord_bot import Bot, signed

    class Site:
        def get(self, name):
            if name == "plan.json":
                return {"next10": {"minutes": 9, "steps": [
                    {"kind": "ah", "title": "Post your Thick Armor Kit", "detail": "×1 at 14s 86c.", "minutes": 1, "gold": 1412},
                    {"kind": "farm", "title": "Herb Grave Moss in Desolace", "detail": "From Shadowprey Village.", "minutes": 8, "gold": 3803},
                    {"kind": "riding", "title": "Riding: 14g of 90g", "detail": "75g 99s to go.", "minutes": 0, "gold": None}],
                    "riding": {"goal": 900000, "have": 140081, "eta_days": 30, "pace_day": 25000}},
                    "capital": {"gold": 140081, "play_money": {"paused": {"until": "riding40"}, "available": 0, "budget": 50000}},
                    "data_as_of": "2026-11-28T04:26:00+00:00"}
            return {"data_source": "api", "data_as_of": "2026-11-28T04:26:00+00:00"}

    class Store:
        def read_json(self, path, default=None):
            return {"wagers": [{"name": "A", "qty": 3}, {"name": "B", "qty": 0}, {"name": "C", "qty": 2, "decision": "placed"}]} \
                if path == "state/wagers.json" else default

    b = Bot.__new__(Bot)
    b.site, b.store, b.now, b._findings, b._settings = Site(), Store(), datetime(2026, 11, 28, 12, tzinfo=timezone.utc), [], {}
    today = b.cmd_today([])
    assert today.startswith("**Your next 10 minutes**") and "1. **Post your Thick Armor Kit**" in today and "≈ 38s 3c" in today
    status = b.cmd_status([])
    assert "Riding: 14g of 90g (16%), about 30 days" in status
    assert "War Chest (play money): opens after riding" in status and "1 wager card" in status   # staked, undecided only
    assert "Prices are 8 h old" in status and "`health` says what stopped" in status
    assert signed(0) == "—" and signed(-1623) == "−16s 23c" and signed(19200) == "+1g 92s"


def test_a_sessions_note_is_posted_once_split_under_the_cap(world):
    from wowgold.discord_bot import deliver, note_chunks, pending_notes

    w, fake = world, world["fake"]
    warm(w)
    notes = w["paths"].repo / "docs" / "notes"
    notes.mkdir(parents=True)
    body = "**Overnight**\n\n" + "\n\n".join(f"Paragraph {i}: " + "word " * 60 for i in range(12))
    (notes / "2026-11-28-overnight.md").write_text(body, encoding="utf-8")
    (notes / "2026-11-01-old.md").write_text("an old note that must not replay", encoding="utf-8")
    assert [n for n, _ in pending_notes(w["paths"].repo, [], NOW)] == ["2026-11-28-overnight.md"]
    chunks = note_chunks(body)
    assert len(chunks) > 1 and all(len(c) <= 1900 for c in chunks) and chunks[0].startswith("**Overnight**")
    assert " ".join(chunks).count("Paragraph") == 12
    api = DiscordAPI("TOKEN", session=fake, sleep=lambda s: None)
    out = deliver(w["paths"], w["store"], token="TOKEN", channel=CH, owner=OWNER, api=api, site=w["site"],
                  now=NOW + timedelta(minutes=3), sync_issues=False)
    assert out.get("notes") == 1 and "Paragraph 11" in fake.bot_said() and "old note" not in fake.bot_said()
    n = len(fake.sent)
    deliver(w["paths"], w["store"], token="TOKEN", channel=CH, owner=OWNER, api=api, site=w["site"],
            now=NOW + timedelta(minutes=8), sync_issues=False)
    assert len(fake.sent) == n                                  # posted once


def test_wagers_while_paused_say_no_quantity_mark_your_decision_and_round_like_the_dashboard():
    """Nov 28: every card read "Savory Turtle Stew ×0" (buy none?) and 84% where the dashboard and addon said 85%;
    the egg wager placed in the addon wasn't marked."""
    from wowgold.discord_bot import Bot, pct

    class Site:
        def get(self, name):
            return {"capital": {"play_money": {"paused": {"until": "riding40"}}}} if name == "plan.json" else {}

    class Store:
        def read_json(self, path, default=None):
            return {"wagers": [
                {"name": "Savory Turtle Stew", "qty": 0, "entry": 2099, "target": 3389, "by": "2026-12-08", "p_hit": 0.845,
                 "upside": 1121, "downside_if_bought": 0, "ev": 931},
                {"name": "Small Egg", "qty": 0, "entry": 194, "target": 624, "by": "2026-12-17", "p_hit": 0.151,
                 "upside": 399, "downside_if_bought": -76, "ev": 91, "decision": "placed"},
                {"name": "Peacebloom", "qty": 20, "entry": 36, "target": 64, "by": "2026-12-02", "p_hit": 0.3,
                 "upside": 25, "downside_if_bought": -4, "ev": 12}]} if path == "state/wagers.json" else default

    b = Bot.__new__(Bot)
    b.site, b.store, b.now, b._findings, b._settings = Site(), Store(), datetime(2026, 11, 28, 12, tzinfo=timezone.utc), [], {}
    lines = b.cmd_wagers([]).splitlines()
    assert lines[1].startswith("**1. Savory Turtle Stew**: buy ≤ 20s 99c") and "85% chance" in lines[1]
    assert lines[2].startswith("**2. Small Egg** (placed): ") and "×" not in lines[2]
    assert lines[3].startswith("**3. Peacebloom ×20**: ")
    assert [pct(p) for p in (0.845, 0.835, 0.62, 0.004, 1)] == ["85%", "84%", "62%", "0%", "100%"]


def test_wagers_lead_with_what_he_holds_and_paid():
    """Nov 28: `wagers` said "paper only until riding: nothing is staked" while 3g 78s 46c sat in two wagers of his,
    and marked today's egg card "(placed)" beside numbers he never clicked."""
    from wowgold.discord_bot import Bot

    book = [
        {"item": 15997, "name": "Thorium Shells", "qty": 500, "qty_bought": 500, "cost": 23000, "each": 46.0, "open": True,
         "target": 88, "by": "2026-12-08", "p_hit": 0.443, "terms": "placed", "now": 42, "gain": -3050, "breakeven": 49},
        {"item": 6889, "name": "Small Egg", "qty": 80, "qty_bought": 80, "cost": 14846, "each": 185.6, "open": True,
         "target": 1066, "by": "2026-12-22", "p_hit": 0.154, "terms": "placed", "now": 254, "gain": 4458, "breakeven": 196,
         "in_mail": 80, "mail_by": "2026-12-27"}]
    plan = {"capital": {"gold": 101834, "play_money": {"paused": {"until": "riding40"}, "exposure": 37846}}, "my_wagers": book}

    class Site:
        def get(self, name):
            return plan if name == "plan.json" else {}

    cards = [{"name": "Small Egg", "qty": 0, "entry": 240, "target": 450, "by": "2026-12-23", "p_hit": 0.124, "p_fill": 0.15,
              "p_reach": 0.905, "upside": 187, "downside_if_bought": -85, "ev": 23, "decision": "placed", "trust": 52,
              "held": {"qty": 80, "cost": 14846}, "also": [{"kind": "event", "target": 1021, "p_hit": 0.03, "p_reach": 0.165,
                                                             "by": "2026-12-17"}]}]

    class Store:
        def read_json(self, path, default=None):
            return {"wagers": cards} if path == "state/wagers.json" else default

    b = Bot.__new__(Bot)
    b.site, b.store, b.now, b._findings, b._settings = Site(), Store(), datetime(2026, 11, 28, 21, tzinfo=timezone.utc), [], {}
    lines = b.cmd_wagers([]).splitlines()
    assert lines[0] == "**Your wagers**"
    assert lines[1] == ("• Thorium Shells ×500: paid 2g 30s (46c each). Lowest listing 42c: −30s 50c if sold now. "
                        "Break-even 49c. You placed: 44% chance of 88c by Dec 8.")
    assert lines[2] == ("• Small Egg ×80: paid 1g 48s 46c (1s 86c each). Lowest listing 2s 54c: +44s 58c if sold now. "
                        "Break-even 1s 96c. You placed: 15% chance of 10s 66c by Dec 22. In your mail until Dec 27: take "
                        "them out before then.")
    assert lines[3] == "**Wager cards** (paper only until riding: no new stakes)"
    # a card on what he holds says the holder's chance (the price gets there from today's price: 91%), never the
    # card's own "a new buy at 2s 40c fills and hits" (12%), which falls as the price climbs toward the target
    assert lines[4] == ("**1. Small Egg** (yours ×80): today's estimate 4s 50c by Dec 23 · 91% chance it gets there "
                        "from today's price")
    from wowgold.discord_bot import wager_line
    assert wager_line(cards[0]) == ("Yours ×80: today's estimate 4s 50c by Dec 23\nChance it gets there from today's price 91%\n"
                                    "Trust 52/100\nAlso seen for this item: event 17% for 10s 21c by Dec 17. Every one is "
                                    "paper-traded.")
    new = dict(cards[0], held=None)
    assert "Chance 12%" in wager_line(new) and "Not on offer now: the price comes down to yours in 15%" in wager_line(new)
    assert "event 3% for 10s 21c" in wager_line(new)
    assert "3g 78s is in 2 wagers of yours: `wagers`" in b.cmd_status([])
    # no cards today: his wagers still answer
    cards.clear()
    assert b.cmd_wagers([]).splitlines()[0] == "**Your wagers**"
    plan["my_wagers"] = []
    assert b.cmd_wagers([]).startswith("No wager cards right now")


def test_a_bad_note_or_a_bug_in_deliver_never_repeats_what_was_said(world, monkeypatch):
    """deliver() runs after the decisions are pushed. If anything but Discord itself failed in it (a note that isn't
    UTF-8, a bug), nothing was saved and every run sent the same replies and cards again, every five minutes."""
    from wowgold import discord_bot
    from wowgold.discord_bot import deliver

    w, fake = world, world["fake"]

    def api():
        return DiscordAPI("TOKEN", session=fake, sleep=lambda s: None)

    def once(**kw):
        return deliver(w["paths"], w["store"], token="TOKEN", channel=CH, owner=OWNER, api=api(), site=w["site"],
                       now=NOW, sync_issues=False, **kw)

    poll(w["paths"], w["store"], token="TOKEN", channel=CH, owner=OWNER, api=api(), site=w["site"], now=NOW,
         sync_issues=False, defer=True)
    once()
    fake.sent.clear()
    fake.say(OWNER, "status")
    poll(w["paths"], w["store"], token="TOKEN", channel=CH, owner=OWNER, api=api(), site=w["site"], now=NOW,
         sync_issues=False, defer=True)
    notes = w["paths"].repo / "docs" / "notes"
    notes.mkdir(parents=True)
    (notes / "2026-11-28-latin1.md").write_bytes(b"Caf\xe9 au lait: a note saved as Latin-1\n")
    replies = []
    for _ in range(3):
        once()
        replies.append(sum(1 for m in fake.sent if m.get("reply_to")))
    assert replies == [1, 1, 1]
    assert sum("au lait" in (m.get("content") or "") for m in fake.sent) == 1     # posted once, readable
    # a bug after the replies went out: recorded, and what was said is still saved
    fake.say(OWNER, "wagers", at=NOW + timedelta(minutes=1))     # after Nixxle's own posts (the cursor)
    poll(w["paths"], w["store"], token="TOKEN", channel=CH, owner=OWNER, api=api(), site=w["site"], now=NOW,
         sync_issues=False, defer=True)
    monkeypatch.setattr(discord_bot.Bot, "settle_cards", lambda self, report: 1 / 0)
    rep = once()
    assert any("ZeroDivisionError" in e for e in rep["errors"])
    n = sum(1 for m in fake.sent if m.get("reply_to"))
    once()
    assert sum(1 for m in fake.sent if m.get("reply_to")) == n == 2


def test_a_bare_number_in_two_scout_reports_asks_which(world):
    from wowgold.research import _yaml

    w, fake = world, world["fake"]
    doc = {"created": "2026-11-28T17:00:00+00:00", "trigger": "session", "findings": [
        {"id": "R20261128-1700-01", "type": "external", "title": "Another first finding", "summary": "s", "evidence": {},
         "confidence": 0.5, "impact": "low", "status": "pending", "patch": [{"op": "note"}]}]}
    with (w["paths"].research / "updates" / "20261128-1700.yaml").open("w", encoding="utf-8") as fh:
        _yaml.dump(doc, fh)
    warm(w)
    fake.say(OWNER, "accept 01", at=NOW + timedelta(minutes=1))
    run(w, now=NOW + timedelta(minutes=2))
    said = fake.bot_said()
    assert "more than one scout report" in said and "R20261128-1700-01" in said and "R20261128-1600-01" in said
    assert finding_status(w, "R20261128-1600-01") == "pending"           # nothing decided on a guess


def test_today_names_the_wagers_he_is_holding(world):
    w = world
    warm(w)
    site = w["site"]
    plan = dict(site.get("plan.json") or {}, hold=[
        {"item": 6889, "name": "Small Egg", "qty": 80, "until": "2026-12-23T23:59:00+00:00",
         "why": "Your wager: hold for 4s 50c by Dec 23 (the lowest listing is 1s 50c now). Post them when it gets there."},
        {"item": 15997, "name": "Thorium Shells", "qty": 500, "until": "2026-12-08T15:00:00+00:00", "short": True,
         "why": "Your wager: hold for 1s 23c by Dec 8 ... out of reach"},
        {"item": 1, "name": "Peacebloom", "qty": 5, "why": "Near the bottom of its 7-day range"}])
    from wowgold.discord_bot import Bot

    class S:
        def get(self, name):
            return plan if name == "plan.json" else site.get(name)

    bot = Bot(w["paths"], w["store"], None, None, None, site=S(), now=NOW)
    out = bot.cmd_today([])
    assert "**Holding:** Small Egg ×80 (until Dec 23); Thorium Shells ×500 (target out of reach)" in out
    assert "Peacebloom" not in out.split("**Holding:**")[1]


def test_report_pages_the_weightiest_findings_first_under_the_cap(world):
    from wowgold.research import _yaml

    w = world
    fs = [{"id": f"R20261128-1800-{i:02d}", "type": "external", "title": f"Finding number {i} " + "word " * 20,
           "summary": "s", "evidence": {}, "confidence": 0.3 + i / 100, "impact": "high" if i == 9 else "low",
           "status": "pending", "patch": [{"op": "set", "file": "config/priors.yaml", "path": f"a.b{i}", "value": i}]}
          for i in range(1, 19)]
    with (w["paths"].research / "updates" / "20261128-1800.yaml").open("w", encoding="utf-8") as fh:
        _yaml.dump({"created": "2026-11-28T18:00:00+00:00", "trigger": "session", "findings": fs}, fh)
    from wowgold.discord_bot import Bot

    bot = Bot(w["paths"], w["store"], None, None, None, site=w["site"], now=NOW)
    first = bot.cmd_report([])
    assert len(first) <= 1900 and "page 1 of 3" in first and "`report 2`" in first
    assert first.index("Finding number 9") < first.index("Finding number 18")   # the high-impact one leads
    last = bot.cmd_report(["3"])
    assert "page 3 of 3" in last and "`report 4`" not in last


def test_long_replies_are_split_never_ping_and_embeds_fit_discords_limits():
    from wowgold.discord_bot import fit_embed

    fake = FakeDiscord()
    api = DiscordAPI("TOKEN", session=fake, sleep=lambda s: None)
    target = fake.say(STRANGER, "wagers")
    text = "@everyone " + "\n".join(f"line {i} " + "x" * 60 for i in range(80))      # ~5,500 characters
    api.send(CH, text, reply_to=target)
    assert len(fake.sent) == 3 and all(len(m["content"]) <= 2000 for m in fake.sent)
    assert fake.sent[0]["reply_to"] == target and not any(m["reply_to"] for m in fake.sent[1:])
    assert "".join(m["content"] for m in fake.sent).replace("\n", "") == text.replace("\n", "")
    assert len({m["nonce"] for m in fake.sent}) == 3 and all(len(m["nonce"]) <= 25 for m in fake.sent)
    big = {"title": "t" * 300, "description": "d\n" * 5000, "fields": [{"name": "n", "value": "v" * 2000}] * 30}
    e = fit_embed(big)
    assert len(e["title"]) == 256 and len(e["fields"]) == 25 and all(len(f["value"]) <= 1024 for f in e["fields"])
    total = len(e["title"]) + len(e["description"]) + sum(len(f["name"]) + len(f["value"]) for f in e["fields"])
    assert total <= 6000 or len(e["description"]) <= 1
    assert "\n" in fit_embed({"description": "a\nb"})["description"]                  # line breaks survive


def test_every_post_and_edit_turns_mentions_off():
    seen = []

    class Spy(FakeDiscord):
        def request(self, method, url, headers=None, params=None, json=None, timeout=None):
            if method in ("POST", "PATCH"):
                seen.append(json)
            return super().request(method, url, headers=headers, params=params, json=json, timeout=timeout)

    fake = Spy()
    api = DiscordAPI("TOKEN", session=fake, sleep=lambda s: None)
    m = api.send(CH, "hi @everyone <@&123>", embeds=[{"title": "x"}])
    api.edit(CH, m["id"], [{"title": "y"}])
    assert len(seen) == 2 and all(b["allowed_mentions"] == {"parse": []} for b in seen)


def test_a_malformed_message_is_skipped_not_a_crash(world):
    w, fake = world, world["fake"]
    warm(w)
    fake.messages.append({"id": "not-a-snowflake", "content": "status"})
    fake.messages.append({"id": sid(NOW + timedelta(minutes=1), 1), "content": None, "author": None})
    fake.messages.append({"id": sid(NOW + timedelta(minutes=1), 2), "content": {"x": 1}, "author": {"id": STRANGER}})
    asked = fake.say(STRANGER, "status", at=NOW + timedelta(minutes=2))
    rep = run(w, now=NOW + timedelta(minutes=3))
    assert not rep["errors"] and rep["commands"] == 1
    assert w["store"].read_json("state/discord.json")["cursor"] == asked     # read past the bad ones, once


def test_a_revoked_token_or_a_long_rate_limit_stops_the_run_early():
    class Revoked(FakeDiscord):
        def request(self, *a, **k):
            self.n += 1
            return Resp(401, {"message": "401: Unauthorized", "code": 0})

    fake = Revoked()
    api = DiscordAPI("TOKEN", session=fake, sleep=lambda s: None)
    with pytest.raises(DiscordError, match="401"):
        api.me()
    with pytest.raises(DiscordError, match="isn't answering"):
        api.me()
    assert fake.n == 1

    class Banned(FakeDiscord):
        def request(self, *a, **k):
            self.n += 1
            return Resp(429, {"retry_after": 900, "global": True})

    slept = []
    fake = Banned()
    api = DiscordAPI("TOKEN", session=fake, sleep=slept.append)
    with pytest.raises(DiscordError, match="rate limited"):
        api.me()
    assert slept == [] and fake.n == 1 and api.down


def test_a_reply_already_in_the_channel_is_not_said_again_after_a_failed_push(world):
    from wowgold.discord_bot import deliver

    w, fake = world, world["fake"]
    warm(w)
    fake.say(STRANGER, "status", at=NOW + timedelta(minutes=1))
    api = DiscordAPI("TOKEN", session=fake, sleep=lambda s: None)
    poll(w["paths"], w["store"], token="TOKEN", channel=CH, owner=OWNER, api=api, site=w["site"],
         now=NOW + timedelta(minutes=2), sync_issues=False, defer=True)
    state = w["paths"].data / "state" / "discord.json"
    pushed = state.read_text(encoding="utf-8")                     # what the data branch holds after "Push the inbox state"
    kw = dict(token="TOKEN", channel=CH, owner=OWNER, api=api, site=w["site"], sync_issues=False)
    assert deliver(w["paths"], w["store"], now=NOW + timedelta(minutes=3), **kw)["replies"] == 1
    state.write_text(pushed, encoding="utf-8")                       # "Push what was said" failed: the next run starts from this
    out = deliver(w["paths"], w["store"], now=NOW + timedelta(minutes=8), **kw)
    assert out["replies"] == 0 and out["already_said"] == 1
    assert sum(1 for m in fake.sent if m["reply_to"]) == 1
    assert not (w["store"].read_json("state/discord.json").get("outbox") or {}).get("replies")


# ----------------------------------------------------------------------------- what a reader sees (Dec 2 review)
def test_long_replies_are_cut_between_lines_and_keep_what_to_type():
    from wowgold.discord_bot import REPLY_MAX, _fit

    lines = ["**Head**"] + [f"• line {i} " + "word " * 40 for i in range(30)] + ["`place 1` or `skip 1`"]
    out = _fit(lines, more="the dashboard has the rest.", keep_last=1)
    assert len(out) <= REPLY_MAX and out.endswith("`place 1` or `skip 1`")
    kept = out.splitlines()
    assert all(k in lines or k.startswith("…and ") for k in kept)        # no line is cut in the middle
    assert any(k.startswith("…and ") and k.endswith("the dashboard has the rest.") for k in kept)
    assert _fit(["short", "reply"]) == "short\nreply"
    one = _fit(["x" * 5000, "tail"])
    assert len(one) <= REPLY_MAX and one.splitlines()[-1] == "…and 1 more line."


def test_the_same_purchase_made_twenty_times_is_one_line():
    """Dec 2: 21 writs bought one at a time on one card filled `wagers` with the same sentence until Discord's cap
    cut the reply mid-number ("expected +3s ") and the cards after it were lost."""
    from wowgold.discord_bot import Bot, merge_alike

    writ = {"item": 264078, "name": "Craftsman's Writ: Golden Scale Gauntlets", "qty": 1, "qty_bought": 1, "cost": 348,
            "each": 348.0, "wager": "wild-reset:264078:2026-12-01", "target": 23750, "by": "2026-12-04", "terms": "linked",
            "open": True, "now": 447, "value": 425, "gain": 77, "breakeven": 367, "in_mail": 1, "mail_by": "2026-12-31"}
    cheap = dict(writ, cost=232, each=232.0, value=425, gain=193, breakeven=245)
    book = [dict(writ, opened=f"2026-12-01T2{i % 10}:00:00+00:00") for i in range(14)] + [dict(cheap) for _ in range(7)]
    book.append({"item": 15997, "name": "Thorium Shells", "qty": 0, "qty_bought": 500, "cost": 23000, "each": 46.0,
                 "open": False, "sold_qty": 500, "sold_net": 15250, "realized": -7750})
    merged = merge_alike(book)
    assert len(merged) == 2
    w = merged[0]
    assert w["qty"] == 21 and w["cost"] == 14 * 348 + 7 * 232 and w["in_mail"] == 21 and w["gain"] == 14 * 77 + 7 * 193
    assert round(w["each"], 2) == round((14 * 348 + 7 * 232) / 21, 2) and w["breakeven"] == round((14 * 367 + 7 * 245) / 21)
    other = dict(writ, wager="other:1:2026-12-01")
    assert merge_alike([writ, other]) == [writ, other]
    assert book[0]["qty"] == 1                                               # the plan's own rows are left alone

    cards = [{"name": f"Item {i}", "qty": 0, "entry": 3155, "target": 5515, "by": "2026-12-09", "p_hit": 0.18,
              "upside": 2084, "downside_if_bought": -784, "ev": 524} for i in range(8)]
    plan = {"capital": {"gold": 128500, "play_money": {"paused": {"until": "riding40"}, "exposure": 5534}}, "my_wagers": book}

    class Site:
        def get(self, name):
            return plan if name == "plan.json" else {}

    class Store:
        def read_json(self, path, default=None):
            return {"wagers": cards} if path == "state/wagers.json" else default

    b = Bot.__new__(Bot)
    b.site, b.store, b.now, b._findings, b._settings = Site(), Store(), datetime(2026, 12, 2, 2, tzinfo=timezone.utc), [], {}
    out = b.cmd_wagers([])
    assert len(out) <= 1900 and out.count("Craftsman's Writ") == 1
    assert "Craftsman's Writ: Golden Scale Gauntlets ×21: paid" in out
    assert "**8. Item 7**" in out and out.endswith("keeps score of all of them.")
    assert "is in 1 wager of yours" in b.cmd_status([])                 # one card, not 21


def test_help_lists_every_command_and_friends_get_their_own():
    from wowgold.discord_bot import ALIASES, FRIEND_HELP, HELP, NOT_BOSS, Bot

    for cmd in set(ALIASES.values()) - {"confirm", "help"}:          # confirm is asked for when it's needed
        assert f"`{cmd}" in HELP, cmd
    assert "·" not in HELP and len(HELP) < 1900
    assert "`bug" in FRIEND_HELP and "`scouts`" in FRIEND_HELP
    assert "accept" not in FRIEND_HELP and "warchest" not in FRIEND_HELP
    assert "alias" in FRIEND_HELP and "<https://" in FRIEND_HELP          # public issue, signed by alias; no link preview
    assert "Nice try" not in NOT_BOSS and "`help`" in NOT_BOSS

    class Site:
        def get(self, name):
            return {"capital": {"gold": 128500}} if name == "plan.json" else {}

    class Store:
        def read_json(self, path, default=None):
            return default

    b = Bot.__new__(Bot)
    b.site, b.store, b.now, b._findings, b._settings = Site(), Store(), datetime(2026, 12, 2, 2, tzinfo=timezone.utc), [], {}
    b.owner = OWNER
    assert b.answer("help", [], OWNER) == HELP and b.answer("help", [], STRANGER) == FRIEND_HELP
    assert b.answer("status", [], STRANGER).startswith("*The boss's ledger, read-only:*\n**Nixxle's ledger**")
    assert b.answer("status", [], OWNER).startswith("**Nixxle's ledger**")
    b.owner = None                                       # no owner set yet: everyone is treated as him
    assert b.answer("help", [], STRANGER) == HELP


def test_friends_in_the_channel_get_friend_replies(world):
    w, fake = world, world["fake"]
    warm(w)
    fake.say(STRANGER, "help")
    fake.say(STRANGER, "place 1")
    fake.say(OWNER, "!stauts")
    run(w)
    said = [m["content"] for m in fake.sent]
    assert any(s.startswith("**I'm Nixxle, the boss's goblin bookkeeper.**") for s in said)
    assert any(s.startswith("Only the boss can change the ledger.") for s in said)
    assert any("Did you mean `status`?" in s for s in said)


def test_report_labels_say_which_report_when_two_share_a_number():
    from wowgold.discord_bot import Bot, finding_label

    ids = ["R20261130-1753-01", "R20261130-1530-01", "R20261130-1530-02"]
    assert finding_label(ids[0]) == "#01" and finding_label(ids[0], ids) == "#1753-01"
    assert finding_label(ids[2], ids) == "#02"
    b = Bot.__new__(Bot)
    b._findings = [{"id": i, "title": f"t{i}", "summary": "", "impact": "low", "confidence": 0.5, "patch": []} for i in ids]
    out = b.cmd_report([])
    assert "**#1753-01**" in out and "**#1530-01**" in out and "**#02**" in out
    assert out.splitlines()[-1].startswith("Type `accept ") and "accept 04" not in out
    assert b.resolve_finding("1753-01") == ids[0] and b.resolve_finding("#1530-01") == ids[1]
    assert b.resolve_finding("02") == ids[2] and b.resolve_finding("1200-01") is None


def test_cards_say_what_a_tap_does_and_never_buy_none():
    from wowgold.discord_bot import finding_embed, wager_embed

    c = {"id": "event:11404:2026-12-01", "kind": "event", "name": "Evil Bat Eye", "qty": 0, "entry": 3155, "target": 5515,
         "by": "2026-12-09", "p_hit": 0.18, "upside": 2084, "downside": -784, "ev": 524, "risk": "medium"}
    e = wager_embed(c)
    assert e["title"] == "Wager: Evil Bat Eye (medium risk)" and e["footer"]["text"] == "event:11404:2026-12-01"
    assert e["description"].splitlines()[-1].startswith("Tap ✅ to place it")
    assert wager_embed(dict(c, qty=3))["title"] == "Wager: Evil Bat Eye ×3 (medium risk)"
    f = finding_embed({"id": "R20261130-1753-01", "title": "Eggs", "summary": "s", "impact": "medium", "confidence": 0.6})
    assert f["description"].splitlines()[-1] == "Tap ✅ to make this change, ❌ to ignore it."
    assert finding_embed({"id": "R20261130-1753-01", "title": "Eggs"}, "✅ Accepted.")["description"].endswith("✅ Accepted.")


def test_flip_trial_with_nothing_sold_and_the_amount_said_once():
    from wowgold.discord_bot import Bot
    from wowgold.plan import next10_text

    plan = {"flip_watch": {"results": {"since": "2026-12-01", "bought": 11, "sold": 0, "profit": 0}}}

    class Site:
        def get(self, name):
            return plan if name == "plan.json" else {}

    class Store:
        def read_json(self, path, default=None):
            return default

    b = Bot.__new__(Bot)
    b.site, b.store = Site(), Store()
    assert "**Experiment** since Dec 1: 11 bought, 0 sold to merchants, no profit yet." in b.cmd_flips([])
    steps = {"steps": [{"title": "Post 6 items", "detail": "Cerulean Dye ×7: about 10g 95s.", "minutes": 3, "gold": 109500},
                       {"title": "Herb", "detail": "From the village.", "minutes": 7, "gold": 4104}]}
    one, two = next10_text(steps)
    assert one.count("10g 95s") == 1 and "≈" not in one and "≈ 41s 4c" in two


def test_a_friends_bug_report_says_it_is_public_and_signed_by_alias(world):
    from wowgold.discord_bot import Bot

    w = world
    b = Bot(w["paths"], w["store"], None, None, OWNER, site=w["site"], now=NOW)
    said = b.bug_report({"id": "5", "content": "bug the scout file never got a tick", "author": {"id": STRANGER}})
    assert said.startswith("Logged as a bug report.") and "signed `discord`, never your name" in said
    mine = b.bug_report({"id": "6", "content": "bug the wagers reply was cut short", "author": {"id": OWNER}})
    assert "signed" not in mine


# ----------------------------------------------------------------------------- 👍/👎 on market alerts
def _alert(fake, uid="spike:264121:2026-11-28", at=NOW - timedelta(minutes=10)) -> str:
    """A market alert as the webhook posts it: Nixxle's name, an embed whose footer names the alert."""
    fake.n += 1
    mid = sid(at, fake.n)
    fake.messages.append({"id": mid, "content": "Market alert", "author": {"id": "WEBHOOK", "bot": True}, "webhook_id": "W1",
                          "embeds": [{"title": "Craftsman's Writ spiked", "footer": {"text": f"👍 worth it · ref {uid}"}}],
                          "reactions": []})
    return mid


def _unreact(fake, mid, emoji, user):
    fake.reactions[(mid, emoji)].remove(user)
    m = next(x for x in fake.messages if x["id"] == mid)
    r = next(r for r in m["reactions"] if r["emoji"]["name"] == emoji)
    r["count"] -= 1


def test_market_alerts_get_thumbs_and_his_taps_become_labels_not_decisions(world):
    from wowgold import alert_feedback as AF

    w, fake = world, world["fake"]
    warm(w)
    mid = _alert(fake)
    rep = run(w)
    assert rep["alerts_adopted"] == 1
    assert [fake.reactions.get((mid, e)) for e in AF.EMOJIS] == [[BOT], [BOT], [BOT]]   # one tap each on his phone
    card = json.loads((w["store"].root / "state" / "discord.json").read_text(encoding="utf-8"))["cards"][mid]
    assert card["kind"] == "alert" and card["target"] == "spike:264121:2026-11-28"
    assert run(w)["alerts_adopted"] == 0                                                 # once

    fake.react(mid, AF.DOWN, STRANGER)                     # a friend's tap is not his
    assert run(w)["labels"] == 0
    fake.react(mid, AF.DOWN, OWNER)
    rep = run(w)
    assert rep["labels"] == 1 and rep["decisions"] == 0    # a label, never a decision
    rows = w["store"].read_jsonl(AF.FEEDBACK)
    assert rows[-1]["uid"] == "spike:264121:2026-11-28" and rows[-1]["down"] and not rows[-1]["up"]
    assert run(w)["labels"] == 0                           # nothing moved: no new row, no reactor lookups
    _unreact(fake, mid, AF.DOWN, OWNER)                    # he takes it back
    fake.react(mid, AF.UP, OWNER)
    assert run(w)["labels"] == 1
    lab = AF.labels(w["store"])["spike:264121:2026-11-28"]
    assert lab["up"] and not lab["down"]
    assert not inbox.pending(w["store"])


def test_a_reply_to_an_alert_is_a_reason(world):
    from wowgold import alert_feedback as AF

    w, fake = world, world["fake"]
    warm(w)
    mid = _alert(fake)
    run(w)
    fake.sent.clear()
    fake.n += 1
    rid = sid(NOW + timedelta(minutes=1), fake.n)        # after everything the bot has said
    fake.messages.append({"id": rid, "content": "no, way too small for the trip", "author": {"id": OWNER},
                          "message_reference": {"message_id": mid}, "reactions": []})
    rep = run(w)
    assert rep["reasons"] == 1 and rep["decisions"] == 0   # "no" here is not the `ignore` command
    row = [r for r in w["store"].read_jsonl(AF.FEEDBACK) if "reason" in r][-1]
    assert row["reason"] == "too_small" and row["uid"] == "spike:264121:2026-11-28"
    assert "📝 Noted: too small" in fake.bot_said()
    fake.n += 1
    fake.messages.append({"id": sid(NOW + timedelta(minutes=2), fake.n), "content": "why is this here", "author": {"id": STRANGER},
                          "message_reference": {"message_id": mid}, "reactions": []})
    assert "reasons" not in run(w)                         # only his replies count


def test_the_alerts_command_says_what_reaches_him_and_his_taps(world):
    w, fake = world, world["fake"]
    p = w["site"].site_dir / "data" / "plan.json"
    plan = json.loads(p.read_text(encoding="utf-8"))
    plan["alert_feedback"] = {"days": 30, "sent": 4, "up": 1, "down": 3, "clock": 0, "untapped": 0, "demoted": ["spike"],
                              "by_type": {"spike": {"sent": 3, "up": 0, "down": 3, "clock": 0, "state": "demoted"},
                                          "vendor_arb": {"sent": 1, "up": 1, "down": 0, "clock": 0}}}
    p.write_text(json.dumps(plan), encoding="utf-8")
    warm(w)
    fake.say(OWNER, "alerts")
    fake.say(OWNER, "status")
    run(w)
    said = fake.bot_said()
    assert "Sent when worth 1g+ to you, 50s+ to sell what you hold." in said
    assert "• spike: 3 sent, 👍0 👎3 🕒0 · quieted (1 in 4 still comes, as a check)" in said
    assert "Alert taps (30 d): 4 sent · 👍1 👎3 🕒0 · quieted: spike · `alerts`" in said
