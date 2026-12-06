"""The day the War Chest opens, rehearsed end to end on a copy of the data branch. Nothing leaves the machine.

The War Chest (play money) waits for riding (`capital.play_money.paused_until: riding40`). The day the owner says
`mount done` real gold is proposed for the first time: wager cards with stakes in Discord, buys in the Quest Log, the
plan's wagers. This script runs that day on real data and compares every screen:

  1. a throwaway repository (copies of config/, ledger/ and research/) and a throwaway copy of the data branch;
  2. the owner's own command, `mount done`, typed to Nixxle (a fake Discord: tests/test_discord.py) and applied by the
     inbox, so the settings file changes the way it will on the day;
  3. the pipeline's own run (`wowgold run --no-collect`), with the webhook's posts recorded instead of sent;
  4. Nixxle again: the cards it posts, and `status`, `today`, `quests`, `wagers`;
  5. the addon's data file read by the addon itself (the mocked game client of tests/test_addon.py);
  6. the checks (`check`): the play-money limits, and one story on every screen.

    PYTHONPATH=src python tests/war_chest_rehearsal.py --data /tmp/dsc --out /tmp/war_chest/open
    ... --gold 3 --level 60      # what he holds and his level on the day (default: as synced)
    ... --place 1 --skip 2       # then tap a card's ✅ / ❌ and run once more (same market, same clock)
    ... --keep-paused            # today as it is: the War Chest still waiting
    ... --json /tmp/war_chest/open.json     # everything the screens showed, to read

It exits 1 and lists the problems when a check fails. It refuses every network connection (`offline`) and reads no
credential. tests/test_war_chest_rehearsal.py runs the same steps on the self test's simulated market in CI.
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import socket
import sys
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest import mock

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(Path(__file__).resolve().parent))      # the fakes live beside this file (test_discord, test_addon)

SECRETS = ("GH_TOKEN", "GITHUB_TOKEN", "GITHUB_REPOSITORY", "DISCORD_WEBHOOK_URL", "DISCORD_BOT_TOKEN",
           "DISCORD_CHANNEL_ID", "DISCORD_OWNER_ID", "DISCORD_SCANS_CHANNEL_ID", "BLIZZARD_CLIENT_ID",
           "BLIZZARD_CLIENT_SECRET", "ANTHROPIC_API_KEY")
WEBHOOK = "https://discord.invalid/api/webhooks/0/rehearsal"     # never resolved: `offline` refuses every connection


class Offline(RuntimeError):
    """Something tried to open a network connection during a rehearsal."""


@contextmanager
def offline():
    """No socket connects and no name is looked up while this is open, and no credential is in the environment: a
    rehearsal must not reach Discord, GitHub or Blizzard even by a bug (a session's own environment may hold a GitHub
    token). The webhook's address is a made-up one, so alerts.Discord thinks it can post; `recorded` catches the posts."""
    def refuse(*a, **k):
        raise Offline("a rehearsal is offline: no network connection may be opened")

    env = {k: os.environ.pop(k) for k in SECRETS if k in os.environ}
    os.environ["DISCORD_WEBHOOK_URL"] = WEBHOOK
    with mock.patch.object(socket.socket, "connect", refuse), mock.patch.object(socket.socket, "connect_ex", refuse), \
            mock.patch.object(socket, "create_connection", refuse), mock.patch.object(socket, "getaddrinfo", refuse):
        try:
            yield
        finally:
            os.environ.pop("DISCORD_WEBHOOK_URL", None)
            os.environ.update(env)


class _Posted:
    status_code, text = 204, ""

    def json(self):
        return {}


@contextmanager
def recorded():
    """The webhook's posts (the morning brief, market alerts, target hits, health), kept instead of sent."""
    from wowgold import alerts

    sent: list[dict] = []

    def post(url, json=None, timeout=None, **kw):
        sent.append(json or {})
        return _Posted()

    with mock.patch.object(alerts.requests, "post", post):
        yield sent


# ------------------------------------------------------------------------------------------------ staging
def stage(data: Path, out: Path, repo: Path = REPO):
    """(paths, store) of a throwaway world under `out`: the repository's config/, ledger/ and research/ copied (the
    owner's command rewrites config/settings.yaml and logs to research/decisions.jsonl), its site/ linked, and a
    fresh copy of the data branch."""
    from wowgold.config import Paths
    from wowgold.store import Store

    if out.exists():
        shutil.rmtree(out)
    (out / "repo").mkdir(parents=True)
    for d in ("config", "ledger", "research"):
        shutil.copytree(repo / d, out / "repo" / d)
    # the repo's research updates waiting on the owner would take Nixxle's first posts (five a look) ahead of the
    # wager cards, so the day would depend on whether an update is open: the rehearsal starts with none pending
    shutil.rmtree(out / "repo" / "research" / "updates", ignore_errors=True)
    (out / "repo" / "research" / "updates").mkdir()
    (out / "repo" / "site").symlink_to(repo / "site", target_is_directory=True)
    shutil.copytree(data, out / "data", ignore=shutil.ignore_patterns(".git"), symlinks=True)
    paths = Paths(repo=out / "repo", data=out / "data", cache=out / "cache", site_out=out / "site")
    paths.ensure()
    return paths, Store(paths.data, paths.cache)


def set_character(store, gold: float | None = None, level: int | None = None) -> dict:
    """What he holds and his level on the day, written into the copy's synced inventory: `gold` is the total on his
    characters (the highest character holds what the others do not), `level` the highest character's."""
    inv = store.read_json("ledger/inventory.json", {"chars": {}}) or {"chars": {}}
    chars = [c for c in (inv.get("chars") or {}).values() if isinstance(c, dict)]
    if not chars:
        return {}
    main = max(chars, key=lambda c: int(c.get("level") or 0))
    if level is not None:
        main["level"] = int(level)
    if gold is not None:
        want = int(round(float(gold) * 10_000))
        for c in chars:
            if c is not main:
                c["money"] = min(int(c.get("money") or 0), want)
                want -= c["money"]
            (c.get("mail") or {}).pop("money", None)
        main["money"] = max(0, want)
    store.write_json("ledger/inventory.json", inv)
    return {"gold": sum(int(c.get("money") or 0) for c in chars), "level": int(main.get("level") or 0)}


# ------------------------------------------------------------------------------------------------ the day
def run_pipeline(paths, now: datetime | None = None, alerts: bool = True):
    """`wowgold run --no-collect` on the staged world: the run's own steps, with its paths and (optionally) its clock
    replaced. Returns (the run's context, what the webhook would have posted)."""
    from wowgold import pipeline

    load = pipeline.load_context
    patches = [mock.patch.object(pipeline, "load_context", lambda: load(paths))]
    if now is not None:
        patches.append(mock.patch.object(pipeline, "now_utc", lambda: now))
    with recorded() as sent:
        for p in patches:
            p.start()
        try:
            ctx = pipeline.run(collect=False, alerts=alerts)
        finally:
            for p in reversed(patches):
                p.stop()
    return ctx, sent


class Nixxle:
    """The owner's Discord channel, faked: what he types and taps, and everything Nixxle says back."""

    def __init__(self, paths, store, now: datetime):
        import test_discord as T

        self.T, self.paths, self.store, self.now = T, paths, store, now
        self.fake = T.FakeDiscord()
        self.step = 0

    def poll(self) -> list[dict]:
        """One workflow run. Returns the messages Nixxle sent in it."""
        from wowgold.discord_bot import DiscordAPI, SiteData, poll

        self.step += 1
        before = len(self.fake.sent)
        api = DiscordAPI("TOKEN", session=self.fake, sleep=lambda s: None)
        site = SiteData(site_dir=self.paths.site_out, session=self.T.NoNet())
        self.report = poll(self.paths, self.store, token="TOKEN", channel=self.T.CH, owner=self.T.OWNER, api=api, site=site,
                           now=self.now + timedelta(minutes=self.step), sync_issues=False)
        return self.fake.sent[before:]

    def say(self, text: str) -> str:
        """The owner types `text`; Nixxle's reply."""
        mid = self.fake.say(self.T.OWNER, text, at=self.now + timedelta(minutes=self.step, seconds=30))
        out = [m for m in self.poll() if m.get("reply_to") == mid]
        return "\n".join(m.get("content") or "" for m in out)

    def tap(self, message_id: str, emoji: str) -> list[dict]:
        self.fake.react(message_id, emoji, self.T.OWNER)
        return self.poll()

    def cards(self) -> list[dict]:
        """Wager cards in the channel: {id, title, text, message}."""
        return [{"id": (e.get("footer") or {}).get("text"), "title": e.get("title"), "text": e.get("description"), "message": m["id"]}
                for m in self.fake.sent for e in m.get("embeds") or [] if str(e.get("title") or "").startswith("Wager:")]


def addon_json(site_out: Path) -> dict:
    """The addon data file's payload (WowGold_Data.lua holds one JSON string)."""
    import re

    text = (site_out / "addon" / "WowGold_Data.lua").read_text(encoding="utf-8")
    m = re.search(r"WowGoldDataRaw = \[(=+)\[(.*)\]\1\]", text, flags=re.S)
    return json.loads(m.group(2)) if m else {}


def in_game(site_out: Path, now: datetime, gold: int = 0) -> dict:
    """What the game shows from the data file: the addon itself, run in the mocked client of tests/test_addon.py.
    {} when lupa (the Lua runtime) is not installed."""
    try:
        import test_addon as A
    except Exception:      # noqa: BLE001  lupa missing: the Python-side checks still run
        return {}
    lua = A.LuaRuntime(unpack_returned_tuples=True)
    lua.execute(A.MOCK)
    ns = lua.table()
    for f in A.addon_files():
        if f != "WowGold_Data.lua":
            A._load(lua, A.ADDON / f, ns)
        else:
            A.compile_chunk(lua, (site_out / "addon" / "WowGold_Data.lua").read_text(encoding="utf-8"), f)()
    lua.execute(f"T = {int(now.timestamp())}; MONEY = {int(gold)}")      # one character holds all his gold
    g = A.login(lua)
    plain = lua.eval("PLAIN")

    def lines(page: str) -> list[str]:
        return [A.W_PLAIN(lua, r) for r in A._arr(lua.eval(f'WowGold.QuestLog:Lines("{page}")'))]

    tip = [plain(x) for x in A._list(lua.eval(
        "(function() GameTooltip.lines = {}; local b = GoblinLedgerMinimapButton; b.scripts.OnEnter(b); return GameTooltip.lines end)()"))]
    g.SlashCmdList["GOBLINLEDGER"]("wagers")
    out = {"buy_list": A._list(lua.eval("WowGold.BuyList()")), "quests": lines("quests"), "wagers": lines("wagers"),
           "tooltip": tip, "headline": lua.eval("WowGold.Headline()"),
           "goal": A._to_py(lua.eval("WowGold.GoalInfo()")), "riding": A._to_py(lua.eval("WowGold.QuestLog.Riding()")),
           "chest_info": A._to_py(lua.eval("WowGold.ChestInfo()")), "todo": A._to_py(lua.eval("WowGold.TodoCounts()")),
           "chest": plain(lua.eval("GoblinLedgerQuestLog.chest.text_value")),
           "strip": plain(lua.eval("WowGold.QuestLog.meta.strip")),
           "login": [plain(x) for x in (g.PRINTED or "").strip().splitlines()],
           "dropped": A._list(lua.eval("WowGold.dataDropped")), "errors": A._list(lua.eval("WowGoldDB.uiErrors"))}
    g.FIRE("AUCTION_HOUSE_SHOW")
    out["ah_panel"] = A._list(lua.eval("PANEL()"))
    out["ah_chest"] = plain(lua.eval("GoblinLedgerAHPanel.chest.text_value"))
    return out


class Rehearsal:
    """One staged world and the day acted out in it, a step at a time (open it inside `offline()`):

        r = Rehearsal(data, out, now)        # a throwaway repository and data copy
        r.say("mount done")                  # the owner's words to Nixxle, applied by the inbox
        r.run()                              # the pipeline's run, then Nixxle posts the new cards
        r.tap(1, "✅"); r.run()              # a card placed, and the next run (same market, same clock)
        day = r.day()                        # every screen, for `check`
    """

    def __init__(self, data: Path, out: Path, now: datetime | None = None, repo: Path = REPO, prepare=None):
        self.now = now or datetime.now(timezone.utc)
        self.paths, self.store = stage(data, out, repo)
        if prepare:
            prepare(self.paths, self.store)
        # the brief goes out once a Phoenix day: let this day's be written again, so the rehearsal shows it
        sent = self.store.read_json("state/alerts_sent.json", {}) or {}
        self.store.write_json("state/alerts_sent.json", {k: v for k, v in sent.items() if not k.startswith("brief:")})
        self.nix = Nixxle(self.paths, self.store, self.now)
        self.nix.poll()                                      # the channel as it stood: nothing new to read
        self.who: dict = {}
        self.said: dict[str, str] = {}
        self.hook: list[dict] = []
        self.runs, self.first_cards, self.ctx = 0, 0, None
        self.at: datetime | None = None                      # the last run's clock
        self.before: tuple[datetime, dict] | None = None     # (clock, {card id: (qty, stake)}) when he first tapped

    def set_character(self, gold: float | None = None, level: int | None = None) -> dict:
        self.who = set_character(self.store, gold, level)
        return self.who

    def say(self, text: str) -> str:
        self.said[text] = self.nix.say(text)
        return self.said[text]

    def run(self, minutes: int = 0, alerts: bool = True):
        """The pipeline's run `minutes` after the rehearsal's clock, then Nixxle's next look (it posts the cards)."""
        at = self.now + timedelta(minutes=minutes)
        self.ctx, hook = run_pipeline(self.paths, at, alerts)
        self.at = at
        self.hook += hook
        self.nix.now = max(self.nix.now, at)
        posted = self.nix.poll()
        if not self.runs:
            self.first_cards = sum(1 for m in posted for e in m.get("embeds") or [] if str(e.get("title") or "").startswith("Wager:"))
        self.runs += 1
        return self.ctx

    def tap(self, card: int, emoji: str) -> None:
        """Tap ✅ or ❌ on the card Nixxle posted `card`-th (from 1)."""
        if self.before is None and self.at is not None:      # the cards as they stood before his first decision
            cards = (self.store.read_json("state/wagers.json", {}) or {}).get("wagers") or []
            self.before = (self.at, {c["id"]: (int(c.get("qty") or 0), int(c.get("stake") or 0)) for c in cards})
        self.nix.tap(self.nix.cards()[card - 1]["message"], emoji)

    def day(self) -> dict:
        """Everything every screen shows after the last run. `before`: the cards before his taps, when the last run
        had the same market and clock (nothing in this rehearsal collects, so the clock is all that could move)."""
        from wowgold.config import Settings

        for cmd in ("status", "today", "quests", "wagers", "alerts"):
            self.say(cmd)
        site = self.paths.site_out
        plan = json.loads((site / "data" / "plan.json").read_text(encoding="utf-8"))
        gold = int((plan.get("capital") or {}).get("gold") or 0)
        health = self.ctx.health if self.ctx is not None else {}
        before = self.before[1] if self.before and self.before[0] == self.at else None
        return {"paths": self.paths, "store": self.store, "who": self.who, "now": self.now, "runs": self.runs,
                "before": before,
                "errors": list(health.get("errors") or []), "warnings": list(health.get("warnings") or []),
                "settings": Settings.load(self.paths), "plan": plan,
                "portfolio": json.loads((site / "data" / "portfolio.json").read_text(encoding="utf-8")),
                "state_wagers": self.store.read_json("state/wagers.json", {}) or {}, "addon": addon_json(site),
                "game": in_game(site, self.now, gold), "nixxle": dict(self.said), "cards": self.nix.cards(),
                "first_cards": self.first_cards, "channel": list(self.nix.fake.sent), "webhook": list(self.hook)}


def rehearse(data: Path, out: Path, gold: float | None = None, level: int | None = None, now: datetime | None = None,
             place: tuple[int, ...] = (), skip: tuple[int, ...] = (), open_chest: bool = True, repo: Path = REPO) -> dict:
    """The whole day in one call (the command line's way). Returns every screen after the last run (`Rehearsal.day`)."""
    with offline():
        r = Rehearsal(data, out, now, repo)
        r.set_character(gold, level)
        if open_chest:
            r.say("mount done")
        r.run()
        if place or skip:
            for i in place:
                r.tap(i, "✅")
            for i in skip:
                r.tap(i, "❌")
            r.run()            # the same market and clock: a card he did not touch must not move
        return r.day()


# ------------------------------------------------------------------------------------------------------------ the checks
def _money(copper) -> str:
    from wowgold.money import fmt

    return fmt(int(copper or 0))


def check(day: dict) -> list[str]:
    """What is wrong with the day, in words ([] when it holds): the play-money limits (capital.play_money), and one
    story on every screen: the plan, the dashboard's files, the addon's data as the game shows it, Nixxle, the brief."""
    bad: list[str] = []

    def want(ok, text: str) -> None:
        if not ok:
            bad.append(text)

    s, plan, game, addon = day["settings"], day["plan"], day.get("game") or {}, day.get("addon") or {}
    cap = plan.get("capital") or {}
    pm = cap.get("play_money") or {}
    wc = plan.get("war_chest") or {}
    cfg = s.get("capital.play_money", {}) or {}
    budget = int(float(cfg.get("budget_gold", 0)) * 10_000)
    per_bet = int(float(cfg.get("max_per_bet_gold", 1.0)) * 10_000)
    wild_cap = int(budget * float(cfg.get("max_wild_fraction", 0.25)))
    event_cap = int(budget * float(cfg.get("max_event_fraction", 0.4)))
    max_open = cfg.get("max_open_bets")
    cards = list((day.get("state_wagers") or {}).get("wagers") or [])
    mine_now = [c for c in cards if int(c.get("qty") or 0) > 0 and c.get("decision") != "skipped"]     # his to buy
    todo = [c for c in mine_now if not c.get("decision")]
    paused = pm.get("paused")
    gold = cap.get("gold")
    for e in day.get("errors") or []:
        bad.append(f"the run reported an error: {e}")

    # ---- the purse
    want(pm.get("budget") == budget, f"the War Chest is {_money(pm.get('budget'))}, the settings say {_money(budget)}")
    free = int(pm.get("available") or 0)
    held = int(pm.get("exposure") or 0)
    if paused:
        want(free == 0, f"the War Chest waits for {paused.get('name')} but shows {_money(free)} free")
        want(not mine_now, f"the War Chest waits but {len(mine_now)} cards carry a stake")
    else:
        want(free <= max(0, budget - held), f"free {_money(free)} is more than the chest less what he holds ({_money(budget - held)})")
        want(gold is None or free <= int(gold), f"free {_money(free)} is more than the gold he has ({_money(gold)})")
    want((wc.get("exposure"), wc.get("available"), wc.get("budget")) == (pm.get("exposure"), pm.get("available"), pm.get("budget")),
         f"the Wagers page's chest {wc.get('exposure')}/{wc.get('available')}/{wc.get('budget')} is not Today's "
         f"{pm.get('exposure')}/{pm.get('available')}/{pm.get('budget')} (in wagers / free / budget, copper)")
    staked = sum(int(c.get("stake") or 0) for c in mine_now)
    want(wc.get("staked") == staked, f"'staked on today's cards' says {_money(wc.get('staked'))}, his cards add up to {_money(staked)}")

    # ---- the limits
    for c in cards:
        q, stake = int(c.get("qty") or 0), int(c.get("stake") or 0)
        want(stake == q * int(c.get("entry") or 0), f"{c.get('name')}: stake {stake} is not {q} x {c.get('entry')}")
        want(stake <= per_bet, f"{c.get('name')}: stake {_money(stake)} is over the {_money(per_bet)} a wager")
        want(not (q and c.get("waiting")), f"{c.get('name')}: staked while its scout wager waits")
        want(not (q and (c.get("held") or {}).get("qty")), f"{c.get('name')}: a new stake on something he already holds a wager on")
    want(staked <= free, f"his cards stake {_money(staked)}, the War Chest has {_money(free)} free")
    # a tap is his decision on one card: on the same market and clock, no card's stake moves because of it (Dec 6:
    # placing one card sized it a second time out of what was left, and a card already posted at ×7 fell to ×0)
    for c in cards:
        was = (day.get("before") or {}).get(c["id"])
        now_ = (int(c.get("qty") or 0), int(c.get("stake") or 0))
        want(was is None or tuple(was) == now_,
             f"{c.get('name')}: ×{was[0] if was else 0} ({_money(was[1] if was else 0)}) before his taps, ×{now_[0]} "
             f"({_money(now_[1])}) after, on the same market")
    book = [r for r in plan.get("my_wagers") or [] if r.get("open", True)]
    wild_held = sum(int(r.get("cost") or 0) for r in book if str(r.get("kind") or "").startswith("wild"))
    wild_new = sum(int(c.get("stake") or 0) for c in mine_now if str(c.get("kind") or "").startswith("wild"))
    want(not wild_new or wild_new + wild_held <= wild_cap,
         f"long shots: {_money(wild_new)} on cards and {_money(wild_held)} held is over the quarter ({_money(wild_cap)})")
    by_event: dict[str, int] = {}
    for c in mine_now:
        for ev in (c.get("events") or [])[:1]:
            by_event[ev] = by_event.get(ev, 0) + int(c.get("stake") or 0)
    for ev, v in by_event.items():
        want(v <= event_cap + per_bet // 20, f"{_money(v)} rides on one event ({ev}), over its share ({_money(event_cap)})")
    if max_open is not None:
        running = {int(r.get("item") or 0) for r in book} - {0}
        new = {int(c.get("item") or 0) for c in mine_now} - running
        want(not new or len(running) + len(new) <= int(max_open),
             f"{len(running)} wagers held and {len(new)} cards staked is over {max_open} open wagers")

    # ---- one story: the plan's buys are the cards
    buys = list(plan.get("buy") or []) + list(plan.get("wild") or [])
    key = lambda rows, f: sorted((int(r[f[0]]), int(r[f[1]]), int(r[f[2]]), int(r[f[3]])) for r in rows)  # noqa: E731
    want(key(buys, ("item", "qty", "max_price", "target")) == key(mine_now, ("item", "qty", "entry", "target")),
         "the plan's buys are not the staked cards he has not skipped")
    shown = {c["id"]: c for c in plan.get("wagers") or []}
    for c in cards[:len(shown)]:
        o = shown.get(c["id"])
        want(o is not None and all(o.get(k) == c.get(k) for k in ("qty", "entry", "target", "stake", "decision")),
             f"{c.get('name')}: the dashboard's card is not the one Nixxle reads")
    head = str(plan.get("headline") or "")
    want(f", {len(buys)} to buy," in head, f"the headline says '{head}', the cards give {len(buys)} to buy")

    # ---- the addon's data file and what the game shows from it
    ap = addon.get("plan") or {}
    if addon:
        awc = ap.get("wc") or {}
        want((awc.get("b"), awc.get("x"), awc.get("a")) == (pm.get("budget"), pm.get("exposure"), pm.get("available")),
             f"the addon's War Chest {awc} is not the plan's")
        want(awc.get("s") is None or awc.get("s") == wc.get("staked"), "the addon's staked sum is not the plan's")
        want(bool(awc.get("p")) == bool(paused), "the addon and the plan disagree on whether the War Chest waits")
        want(key(list(ap.get("buy") or []) + list(ap.get("wild") or []), ("i", "q", "p", "t")) == key(buys, ("item", "qty", "max_price", "target")),
             "the addon's buys are not the plan's")
        aw = {w["id"]: w for w in addon.get("wagers") or []}
        for c in (plan.get("wagers") or []):
            w = aw.get(c["id"])
            want(w is not None and (w.get("q"), w.get("e"), w.get("t")) == (int(c.get("qty") or 0), c.get("entry"), c.get("target")),
                 f"{c.get('name')}: the addon's card is not the dashboard's")
    if game:
        want(not game.get("errors") and not game.get("dropped"), f"the addon dropped data or reported errors: {game.get('errors')} {game.get('dropped')}")
        top = {c["id"] for c in plan.get("wagers") or []}
        expect = [] if paused else key([c for c in mine_now if c["id"] in top], ("item", "qty", "entry", "target"))
        want(key(game.get("buy_list") or [], ("i", "q", "p", "t")) == expect, "the game's buy list is not the staked cards he has not skipped")
        tip = " | ".join(game.get("tooltip") or [])
        if paused:
            want("War Chest=opens after" in tip, f"the minimap tooltip does not say the War Chest waits: {tip}")
        else:
            words = "all in use" if free <= 0 else f"{_money(free)} free"
            want(f"War Chest={words}" in tip, f"the minimap tooltip does not say 'War Chest={words}': {tip}")
        fund = ((plan.get("next10") or {}).get("riding") or {}).get("have")
        live = (game.get("riding") or {}).get("have")
        want(fund is None or live is None or not gold or int(live) == int(fund),
             f"riding fund: the game counts {_money(live)}, the plan {_money(fund)}")
        want(int((game.get("todo") or {}).get("wagers") or 0) == (0 if paused else len([c for c in todo if c["id"] in top])),
             f"the game says {(game.get('todo') or {}).get('wagers')} wagers to decide, the cards say {len(todo)}")

    # ---- Nixxle: the cards it posted, and what it answers
    said = day.get("nixxle") or {}
    posted = {c["id"]: c for c in day.get("cards") or []}
    if paused:
        want(not posted or day.get("runs", 1) > 1, f"Nixxle posted {len(posted)} wager cards while the War Chest waits")
    else:
        want(all(i in {c["id"] for c in cards} for i in posted), "Nixxle posted a card that is not in the day's cards")
        if day.get("runs") == 1:
            want(len(posted) == min(len(todo), 5), f"Nixxle posted {len(posted)} cards, {len(todo)} wait for a decision (5 a look)")
            for c in todo:
                card = posted.get(c["id"])
                want(card is None or (f"×{c['qty']}" in card["title"] and f"Buy ≤ {_money(c['entry'])}" in card["text"]
                                      and f"sell at {_money(c['target'])}" in card["text"]),
                     f"{c.get('name')}: Nixxle's card does not carry the card's quantity and prices")
    status = said.get("status") or ""
    if status and gold is not None:
        line = ("War Chest (play money): opens after" if paused else
                f"War Chest (play money): {_money(free)} free of {_money(budget)}")
        want(line in status, f"`status` does not say '{line}'")
    quests = said.get("quests") or ""
    if quests:
        want(("Wagers you'd stake" in quests) == bool(buys), "`quests` and the plan disagree on whether there is a wager to stake")
        for b in buys[:4]:
            row = f"• {b['name']} ×{b['qty']} ≤ {_money(b['max_price'])} → {_money(b['target'])}"
            want(row in quests, f"`quests` does not list '{row}'")

    # ---- the webhook: the brief and the market alerts
    leveling = plan.get("alert_mode") == "leveling"
    for post in day.get("webhook") or []:
        for e in post.get("embeds") or []:
            title, fields = str(e.get("title") or ""), {f.get("name"): f.get("value") for f in e.get("fields") or []}
            if "today's quests" in title:
                staking = next((v for k, v in fields.items() if str(k).startswith("Wagers you'd stake")), None)
                want(not (staking and (leveling or paused)), "the brief lists wagers to stake in leveling mode or while the chest waits")
                desc = str(e.get("description") or "")
                if not paused and "War Chest (play money)" in desc and day.get("runs") == 1:
                    want(f"War Chest (play money): {_money(free)} of {_money(budget)} free" in desc, "the brief's War Chest line is not the plan's")
            if post.get("content") == "Market alert" and (leveling or paused):
                want(not any(w in str(e.get("description")) for w in ("Buy up to", "Buy from Mister Graphed")),
                     f"a buy idea reached Discord in leveling mode or while the chest waits: {title}")
    return bad


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--data", required=True, type=Path, help="a copy of the data branch (read only: it is copied again)")
    ap.add_argument("--out", required=True, type=Path, help="a directory to build the throwaway world in (replaced)")
    ap.add_argument("--gold", type=float, help="gold on his characters on the day (default: as synced)")
    ap.add_argument("--level", type=int, help="his highest character's level on the day (default: as synced)")
    ap.add_argument("--now", help="the run's clock, ISO UTC (default: now)")
    ap.add_argument("--place", type=int, action="append", default=[], help="tap ✅ on Nixxle's Nth wager card, then run again")
    ap.add_argument("--skip", type=int, action="append", default=[], help="tap ❌ on Nixxle's Nth wager card, then run again")
    ap.add_argument("--keep-paused", action="store_true", help="do not say `mount done`: today as it is")
    ap.add_argument("--json", type=Path, help="also write everything the screens showed to this file")
    a = ap.parse_args(argv)
    now = datetime.fromisoformat(a.now).astimezone(timezone.utc) if a.now else None
    day = rehearse(a.data, a.out, a.gold, a.level, now, tuple(a.place), tuple(a.skip), not a.keep_paused)
    if a.json:
        keep = {k: v for k, v in day.items() if k not in ("paths", "store", "settings", "now")}
        a.json.write_text(json.dumps(keep, indent=1, default=str, ensure_ascii=False), encoding="utf-8")
    problems = check(day)
    print(json.dumps({"who": day["who"], "errors": day["errors"], "cards": len(day["cards"]), "problems": problems}, indent=1,
                     ensure_ascii=False))
    return 1 if problems else 0


if __name__ == "__main__":
    raise SystemExit(main())
