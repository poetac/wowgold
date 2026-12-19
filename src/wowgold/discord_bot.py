"""Nixxle, the goblin bookkeeper: two-way Discord steering by REST polling (no server to host).

Every poll (GitHub Actions, every ~5 minutes):
  1. read the channel's new messages and answer commands (`help`, `status`, `wagers`, `accept 01`, ...)
  2. read ✅/❌ reactions by the owner on the cards Nixxle posted (wagers, scout report findings)
  3. turn commands and reactions into decisions in the inbox, apply every pending decision (also the ones the
     in-game addon sent), and say what happened
  4. post a card for each new wager and each new pending scout report finding, with ✅/❌ to tap

Secrets (env): DISCORD_BOT_TOKEN, DISCORD_CHANNEL_ID, DISCORD_OWNER_ID. Only the owner's user id may change
anything; anyone in the channel may ask read-only questions or report a bug (`bug ...`, filed as a GitHub issue).
Optional: DISCORD_SCANS_CHANNEL_ID, where friends' Goblin Scout uploaders post their files (docs/FRIENDS.md); a file
counts only from a webhook or user listed in config/contributors.yaml. Nothing here touches the game.
State: data branch `state/discord.json`. See docs/DISCORD.md.
"""

from __future__ import annotations

import logging
import math
import os
import re
import time
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Callable
from urllib.parse import quote, urlparse

import requests

from . import bugs, contrib, inbox
from .crafting import make_words
from .ledger import record_words, unplaced_words
from . import alert_feedback
from .money import fmt
from .plan import waits_word

log = logging.getLogger(__name__)

API = "https://discord.com/api/v10"
SITE_DATA = "https://poetac.github.io/wowgold/data/"
STATE = "state/discord.json"
YES, NO = "✅", "❌"
DISCORD_EPOCH_MS = 1420070400000
CARD_DAYS = 21               # stop watching a card's reactions after this many days
WAGER_REPEAT_DAYS = 3        # the same kind of wager on the same item is posted at most once in this many days
MAX_WAGER_CARDS_DAY = 8
MAX_CARDS_POLL = 5
COLOR_WAGER, COLOR_SCOUT, COLOR_NOTE = 0xC9A227, 0x5865F2, 0x2ECC71
OWNER_LABEL = "owner"        # who decided, in the public logs (the owner's Discord id stays in the secret)
USER_AGENT = "DiscordBot (https://github.com/poetac/wowgold, 1.0) GoblinLedger"
SCAN_NEWS_EVERY = timedelta(hours=1)   # at most one "Scout uploads counted" message in Nixxle's channel an hour


SCANS_BUDGET_S = 150    # seconds of a run the scans channel may take (the job has 8 minutes)


class DiscordError(Exception):
    pass


# ------------------------------------------------------------------------------- REST client
class DiscordAPI:
    """The few REST calls Nixxle needs, with Discord's rate limits respected (429 retry_after) and transient
    errors retried. Raises DiscordError when a call can't be completed; callers never let it crash a poll."""

    def __init__(self, token: str, session=None, sleep: Callable[[float], None] = time.sleep, retries: int = 3,
                 dry_run: bool = False, budget_s: float = 150.0, clock: Callable[[], float] = time.monotonic):
        self.token = token
        self.http = session or requests.Session()
        self.sleep = sleep
        self.retries = retries
        self.dry_run = dry_run
        self.calls = 0
        self.clock = clock
        self.deadline = clock() + budget_s   # the workflow has 8 minutes; Discord gets at most this much of it
        self.failures = 0                    # consecutive calls that failed after their retries
        self.down = False

    def _req(self, method: str, path: str, *, params: dict | None = None, json: Any = None) -> Any:
        if self.dry_run and method != "GET":
            log.info("dry run: %s %s %s", method, path, (json or "") if not isinstance(json, dict) else list(json))
            return {"id": "0"} if method == "POST" else None
        if self.down or self.clock() > self.deadline:
            raise DiscordError(f"{method} {path}: skipped, Discord isn't answering this run")
        headers = {"Authorization": f"Bot {self.token}", "User-Agent": USER_AGENT}
        last = ""
        for attempt in range(self.retries + 1):
            self.calls += 1
            try:
                r = self.http.request(method, API + path, headers=headers, params=params, json=json, timeout=20)
            except requests.RequestException as exc:
                last = f"{type(exc).__name__}: {exc}"
                self.sleep(min(2 ** attempt, 8))
                continue
            if r.status_code == 429:
                try:
                    wait = float((r.json() or {}).get("retry_after", 1))
                except (ValueError, TypeError, AttributeError):
                    try:
                        wait = float(r.headers.get("Retry-After", 1) or 1)
                    except (TypeError, ValueError):
                        wait = 1.0
                last = f"rate limited ({wait:.1f}s)"
                # a long block (a global limit, a temporary ban) or one past the run's budget isn't waited out: the
                # next poll tries again, and the outbox keeps what wasn't said
                if wait > 30 or self.clock() + wait > self.deadline:
                    self.down = True
                    break
                self.sleep(max(wait, 0.1))
                continue
            if r.status_code >= 500:
                last = f"HTTP {r.status_code}"
                self.sleep(min(2 ** attempt, 8))
                continue
            self.failures = 0
            if r.status_code == 401:
                self.down = True     # a revoked or wrong token: every other call this run would fail the same way
            if r.status_code >= 300:
                raise DiscordError(f"{method} {path}: HTTP {r.status_code} {str(getattr(r, 'text', ''))[:200]}")
            if r.status_code == 204 or not getattr(r, "content", b"x"):
                return None
            try:
                return r.json()
            except ValueError:
                return None
        self.failures += 1
        if self.failures >= 3:
            self.down = True  # three calls in a row failed: stop for this run, the next poll tries again
        raise DiscordError(f"{method} {path}: {last or 'failed'}")

    def guilds(self) -> list[dict]:
        return self._req("GET", "/users/@me/guilds") or []

    def me(self) -> dict:
        return self._req("GET", "/users/@me") or {}

    def latest(self, channel: str, limit: int = 1) -> list[dict]:
        return sorted(_messages(self._req("GET", f"/channels/{channel}/messages", params={"limit": limit})), key=_sid)

    def messages_after(self, channel: str, after: str, pages: int = 5) -> list[dict]:
        """Messages newer than `after`, oldest first (Discord returns pages newest-first)."""
        out: list[dict] = []
        cur = str(after)
        for _ in range(pages):
            batch = _messages(self._req("GET", f"/channels/{channel}/messages", params={"after": cur, "limit": 100}))
            if not batch:
                break
            batch = sorted(batch, key=_sid)
            out.extend(batch)
            cur = batch[-1]["id"]
            if len(batch) < 100:
                break
        return out

    def message(self, channel: str, mid: str) -> dict | None:
        return self._req("GET", f"/channels/{channel}/messages/{mid}")

    def send(self, channel: str, content: str | None = None, embeds: list[dict] | None = None,
             reply_to: str | None = None) -> dict:
        """Post a message. Nothing in it pings anyone (allowed_mentions: a command's echo or an item name could say
        @everyone). Content over Discord's 2,000-character cap goes as several messages, split at line breaks, the
        first one the reply; embeds are cut to Discord's limits. Each message carries a nonce from its text, so a
        retry Discord already took (a timeout after it posted) isn't posted twice. Returns the first message."""
        chunks = note_chunks(content) if content and len(content) > CONTENT_MAX else ([content] if content else [None])
        first: dict = {}
        for i, chunk in enumerate(chunks):
            body: dict[str, Any] = {"allowed_mentions": {"parse": []}}
            if chunk:
                body["content"] = chunk
            if embeds and i == len(chunks) - 1:
                body["embeds"] = [fit_embed(e) for e in embeds[:10]]
            if reply_to and i == 0:
                body["message_reference"] = {"message_id": str(reply_to), "fail_if_not_exists": False}
            if "content" not in body and "embeds" not in body:
                continue
            body["nonce"], body["enforce_nonce"] = _nonce(channel, reply_to, i, body), True
            out = self._req("POST", f"/channels/{channel}/messages", json=body) or {}
            first = first or out
        return first

    def edit(self, channel: str, mid: str, embeds: list[dict]) -> None:
        self._req("PATCH", f"/channels/{channel}/messages/{mid}",
                  json={"embeds": [fit_embed(e) for e in embeds[:10]], "allowed_mentions": {"parse": []}})

    def react(self, channel: str, mid: str, emoji: str) -> None:
        self._req("PUT", f"/channels/{channel}/messages/{mid}/reactions/{quote(emoji)}/@me")

    def reactors(self, channel: str, mid: str, emoji: str) -> list[dict]:
        return self._req("GET", f"/channels/{channel}/messages/{mid}/reactions/{quote(emoji)}", params={"limit": 100}) or []


def _fingerprint(state: dict) -> str:
    import json

    return json.dumps({k: v for k, v in state.items() if k != "last_change"}, sort_keys=True, default=str)


CONTENT_MAX = 2000
# Discord's embed limits (a message over any of them is refused with a 400, and the card or reply is lost)
EMBED_LIMITS = {"title": 256, "description": 4096, "footer": 2048, "author": 256, "field_name": 256, "field_value": 1024,
                "fields": 25, "total": 6000}


def _clip(s: str, n: int) -> str:
    """At most n characters, line breaks kept (unlike `_cut`, which makes one line)."""
    return s if len(s) <= n else s[: n - 1].rstrip() + "…"


def fit_embed(e: dict) -> dict:
    """An embed cut to Discord's limits, the description shortened last so the total stays under 6,000."""
    if not isinstance(e, dict):
        return {}
    L = EMBED_LIMITS
    e = dict(e)
    if e.get("title"):
        e["title"] = _clip(str(e["title"]), L["title"])
    if e.get("description"):
        e["description"] = _clip(str(e["description"]), L["description"])
    if isinstance(e.get("footer"), dict) and e["footer"].get("text"):
        e["footer"] = {**e["footer"], "text": _clip(str(e["footer"]["text"]), L["footer"])}
    if isinstance(e.get("author"), dict) and e["author"].get("name"):
        e["author"] = {**e["author"], "name": _clip(str(e["author"]["name"]), L["author"])}
    if isinstance(e.get("fields"), list):
        e["fields"] = [{**f, "name": _clip(str(f.get("name") or "-"), L["field_name"]),
                        "value": _clip(str(f.get("value") or "-"), L["field_value"])}
                       for f in e["fields"][:L["fields"]] if isinstance(f, dict)]
    size = sum(len(str(x)) for x in (e.get("title") or "", (e.get("footer") or {}).get("text") or "",
                                       (e.get("author") or {}).get("name") or ""))
    size += sum(len(f["name"]) + len(f["value"]) for f in e.get("fields") or [])
    if e.get("description") and size + len(e["description"]) > L["total"]:
        e["description"] = _clip(e["description"], max(L["total"] - size, 1))
    return e


def _nonce(channel: str, reply_to: str | None, part: int, body: dict) -> str:
    """At most 25 characters, the same for the same message: Discord drops a second post with an enforced nonce it
    saw in the last few minutes (a POST that timed out after Discord had taken it, then retried)."""
    import hashlib
    import json as _json

    h = hashlib.sha256(_json.dumps([channel, reply_to, part, body.get("content"), body.get("embeds")],
                                   sort_keys=True, default=str).encode()).hexdigest()
    return h[:25]


def _messages(batch: Any) -> list[dict]:
    """A page of messages without what can't be one (Discord's answer is data: an error object, a message without an
    id or author). A malformed message is skipped, never a crash that re-reads the channel every run."""
    if not isinstance(batch, list):
        return []
    out = []
    for m in batch:
        if isinstance(m, dict) and str(m.get("id", "")).isdigit():
            if not isinstance(m.get("author"), dict):
                m = {**m, "author": {}}
            if not isinstance(m.get("content"), str):
                m = {**m, "content": ""}
            out.append(m)
    return out


def _sid(m: dict) -> int:
    try:
        return int(m.get("id", 0))
    except (TypeError, ValueError):
        return 0


def snowflake_time(sid: str | int) -> datetime:
    return datetime.fromtimestamp(((int(sid) >> 22) + DISCORD_EPOCH_MS) / 1000, tz=timezone.utc)


# ------------------------------------------------------------------------------- dashboard data
class SiteData:
    """The dashboard's public JSON (plan, summary, research, lab), from a local site build or GitHub Pages."""

    def __init__(self, site_dir=None, base_url: str = SITE_DATA, session=None):
        self.site_dir = site_dir
        self.base = base_url.rstrip("/") + "/"
        self.http = session or requests
        self._cache: dict[str, dict] = {}

    def get(self, name: str) -> dict:
        if name in self._cache:
            return self._cache[name]
        data: dict = {}
        if self.site_dir:
            import json
            from pathlib import Path

            for p in (Path(self.site_dir) / "data" / name, Path(self.site_dir) / name):
                if p.exists():
                    try:
                        data = json.loads(p.read_text(encoding="utf-8")) or {}
                    except ValueError:
                        data = {}
                    break
        if not data:
            try:
                r = self.http.get(self.base + name, timeout=15)
                if r.status_code == 200:
                    data = r.json() or {}
            except (requests.RequestException, ValueError):
                data = {}
        self._cache[name] = data if isinstance(data, dict) else {}
        return self._cache[name]


# ------------------------------------------------------------------------------- formatting
def loss(c: float | int | None) -> str:
    """A bad week: 'no loss' when it loses nothing (a dash read like missing data)."""
    if c is not None and int(round(float(c))) == 0:
        return "no loss"
    return signed(c)


def signed(c: float | int | None) -> str:
    """Money as the game writes it, signed; zero is a dash (a "+0.00g bad week" reads as a gain)."""
    if c is None:
        return "?"
    c = int(round(float(c)))
    if c == 0:
        return "—"
    return ("+" if c > 0 else "−") + fmt(abs(c))


def pct(p: float | None) -> str:
    """Half rounds up, as on the dashboard and in the addon (Python's own rounding made 84.5% "84%" here, "85%" there)."""
    return "?" if p is None else f"{math.floor(float(p) * 100 + 0.5)}%"


def short_date(s: str | None) -> str:
    if not s:
        return "?"
    try:
        d = datetime.fromisoformat(str(s).replace("Z", "+00:00"))
    except ValueError:
        try:
            d = datetime.combine(date.fromisoformat(str(s)[:10]), datetime.min.time())
        except ValueError:
            return str(s)[:10]
    return f"{d:%b} {d.day}"


def _cut(s: str, n: int) -> str:
    s = " ".join(str(s or "").split())
    return s if len(s) <= n else s[: n - 1].rstrip() + "…"


REPLY_MAX = 1900    # Discord takes 2,000 characters a message; the rest is headroom


def _fit(lines: list[str], more: str = "", limit: int = REPLY_MAX, keep_last: int = 0) -> str:
    """Lines joined into one reply under Discord's cap, cut only between whole lines. When lines have to go, the
    reply says how many and where the rest is (`more`), and the last `keep_last` lines (what to type next) stay."""
    lines = [str(x) for x in lines]
    tail = lines[len(lines) - keep_last:] if keep_last else []
    body = lines[: len(lines) - keep_last] if keep_last else lines
    if len("\n".join(lines)) <= limit:
        return "\n".join(lines)
    kept: list[str] = []
    for i, line in enumerate(body):
        dropped = len(body) - i
        note = f"…and {dropped} more line{'s' if dropped != 1 else ''}" + (f": {more}" if more else ".")
        if len("\n".join(kept + [line, note] + tail)) > limit:
            if not kept:          # one giant first line: cut it, it's all there is
                kept.append(_cut(line, max(limit - len("\n".join([note] + tail)) - 2, 40)))
                dropped -= 1
                note = (f"…and {dropped} more line{'s' if dropped != 1 else ''}" + (f": {more}" if more else ".")
                        if dropped else "")
            return "\n".join(kept + ([note] if note else []) + tail)[:limit]
        kept.append(line)
    return "\n".join(kept + tail)[:limit]


_SUMMED = ("qty", "qty_bought", "cost", "gain", "value", "in_mail", "listed", "sold_qty", "realized", "sold_net",
           "unaccounted")
_AVERAGED = ("each", "breakeven")     # per unit: the merged row's is the average weighted by quantity


def alias_text(a: Any) -> str:
    """A contributor's alias as it may appear in a public message: letters, digits and a few marks, no markdown."""
    t = re.sub(r"[^A-Za-z0-9 ._-]", "", str(a or ""))[:24].strip()
    return t.replace("_", "\\_") or "a friend"


def _unix(ts: Any) -> int | None:
    """Seconds since 1970 for the times contrib.py writes (2026-12-02T18:20:05Z or 2026-12-02T18:20Z)."""
    for f in ("%Y-%m-%dT%H:%M:%SZ", "%Y-%m-%dT%H:%MZ"):
        try:
            return int(datetime.strptime(str(ts), f).replace(tzinfo=timezone.utc).timestamp())
        except ValueError:
            continue
    return None


def scan_news_text(news: dict) -> str:
    """The one message friends see about their uploads: who counted and how much, by alias only (Discord shows the
    time in each reader's own clock), and a plain line for an alias whose last file couldn't be read. Never an
    error's text: that stays in the private scans channel's reaction and the uploader's check mode."""
    counted = sorted(((a, n) for a, n in news.items() if int(n.get("added") or 0) > 0),
                     key=lambda kv: (-int(kv[1]["added"]), str(kv[0])))
    parts = []
    for a, n in counted[:12]:
        k = int(n["added"])
        t = _unix(n.get("latest"))
        parts.append(f"{alias_text(a)} {k:,} sighting{'' if k == 1 else 's'}" + (f" (the house at <t:{t}:t>)" if t else ""))
    lines = ["Scout uploads counted, thanks: " + ", ".join(parts) + "."] if parts else []
    for a, n in sorted(news.items()):
        if n.get("failed"):
            lines.append(f"{alias_text(a)}'s last file couldn't be read: the uploader's check mode will say why.")
    return "\n".join(lines)


def merge_alike(rows: list[dict]) -> list[dict]:
    """Bet-book rows on the same card that differ only in their amounts (21 writs bought one at a time, at a few
    different prices) as one row: amounts added up, the price paid and the break-even averaged by quantity, so
    `wagers` reads "×21" once instead of a screenful of the same sentence."""
    loose = set(_SUMMED) | set(_AVERAGED) | {"opened"}
    out: list[dict] = []
    index: dict[str, int] = {}
    for r in rows:
        key = repr((sorted((k, repr(v)) for k, v in r.items() if k not in loose),
                    [isinstance(r.get(k), (int, float)) for k in _SUMMED + _AVERAGED]))
        if key not in index:
            index[key] = len(out)
            out.append(dict(r))
            continue
        m = out[index[key]]
        w_old, w_new = float(m.get("qty_bought") or m.get("qty") or 0), float(r.get("qty_bought") or r.get("qty") or 0)
        for k in _AVERAGED:
            if isinstance(r.get(k), (int, float)) and w_old + w_new > 0:
                m[k] = (m[k] * w_old + r[k] * w_new) / (w_old + w_new)
        for k in _SUMMED:
            if isinstance(r.get(k), (int, float)):
                m[k] = m[k] + r[k]
        m["merged"] = m.get("merged", 1) + 1
    for m in out:
        if m.get("merged") and isinstance(m.get("breakeven"), float):
            m["breakeven"] = int(round(m["breakeven"]))     # copper, as everywhere
    return out


def holder_chance(c: dict):
    """A card's chance for someone who holds the item: the price reaches the target from today's price (`p_reach`).
    The card's own chance is "a new buy at its entry fills and then hits"."""
    return c.get("p_reach") if c.get("p_reach") is not None else c.get("p_hit")


def wager_line(c: dict) -> str:
    mine = bool((c.get("held") or {}).get("qty"))
    if mine:   # he holds it: the buy is behind him, so the card says where the price is expected and how likely
        line = (f"Yours ×{c['held']['qty']}: today's estimate {fmt(c.get('target'))} by {short_date(c.get('by'))}\n"
                f"Chance it gets there from today's price {pct(holder_chance(c))}")
    else:
        line = (f"Buy ≤ {fmt(c.get('entry'))} · sell at {fmt(c.get('target'))} by {short_date(c.get('by'))}\n"
                f"Chance {pct(c.get('p_hit'))} · up {signed(c.get('upside'))} · down {loss(c.get('downside'))} · "
                f"expected {signed(c.get('ev'))}")
    if c.get("trust") is not None:
        line += (f"\nTrust {c['trust']}/100" if mine else
                 f"\nTrust {c['trust']}/100 · any profit {pct(c.get('p_profit'))} · doubles {pct(c.get('p_double'))} · "
                 f"halves {pct(c.get('p_half'))}")
    if not mine and (c.get("p_fill") if c.get("p_fill") is not None else 1.0) < 0.9:
        line += f"\nNot on offer now: the price comes down to yours in {pct(c.get('p_fill'))} of simulated weeks"
    if c.get("also"):
        other = "; ".join(f"{a.get('kind') or 'another card'} {pct(holder_chance(a) if mine else a.get('p_hit'))} for {fmt(a.get('target'))}"
                          + (f" by {short_date(a.get('by'))}" if a.get("by") else "") for a in c["also"])
        line += f"\nAlso seen for this item: {other}. Every one is paper-traded."
    if c.get("untested"):
        line += f"\nOdds untested past {c.get('graded_horizon') or 5} days"
    made = make_words(c.get("make"), fmt, c.get("target"))
    if made:
        line += f"\n{made}"
    return line


def wager_embed(c: dict, outcome: str | None = None) -> dict:
    risk = c.get("risk")
    lines = [wager_line(c)]
    if c.get("floor"):
        lines.append(f"Merchant floor {fmt(c['floor'])} each" + (f" · stop {fmt(c['stop'])}" if c.get("stop") else ""))
    elif c.get("stop"):
        lines.append(f"Stop {fmt(c['stop'])}")
    if c.get("why"):
        lines.append(_cut(c["why"], 180))
    lines.append(outcome or f"Tap {YES} to place it (you'll buy at the price above), {NO} to skip it. "
                            "Either way I keep score.")
    qty = f" ×{c['qty']}" if int(c.get("qty") or 0) > 0 else ""     # no "×0": it reads as "buy none"
    title = f"Wager: {c.get('name') or c.get('item')}{qty}" + (f" ({risk} risk)" if risk else "")
    return {"title": _cut(title, 250), "description": "\n".join(lines)[:4000], "color": COLOR_WAGER,
            "footer": {"text": str(c.get("id"))}}


def _change_words(patch: list[dict]) -> str:
    """The config change a finding would make, in a few words (the research module's summary when it has one)."""
    try:
        from .research import patch_summary  # added by the guardrails work; optional
    except ImportError:
        patch_summary = None
    out = []
    for op in patch[:3]:
        if patch_summary is not None:
            try:
                out.append(str(patch_summary(op)))
                continue
            except Exception:  # noqa: BLE001 - a summary is a nicety; fall back to our own words
                pass
        kind = op.get("op")
        if kind == "set":
            out.append(f"{'.'.join(str(op.get('path', '')).split('.')[-2:])} {op.get('old')} → {op.get('value')}")
        elif kind == "universe_tag":
            out.append(f"tag {op.get('name')} {', '.join(op.get('add') or [])}")
        elif kind == "universe_add":
            out.append(f"track {str(op.get('line', '')).split('|')[0].strip()}")
        elif kind == "scout_add":
            out.append(f"scout wager on {(op.get('wager') or {}).get('item')}")
        elif kind != "note":
            out.append(str(kind))
    more = f" (+{len(patch) - 3} more)" if len(patch) > 3 else ""
    return "; ".join(out) + more if out else ""     # exact paths, as on the GitHub issue (no "_" -> " ")


def finding_label(fid: str, among: list[str] | None = None) -> str:
    """`#01`, the number `accept 01` takes. When another waiting finding (`among`, from another scout report) has the
    same number, the report's time goes in front (`#1753-01`), which `accept 1753-01` takes too."""
    m = re.match(r"^R\d{8}-(\d{4})-(\w+)$", fid or "")
    if not m:
        return fid
    if among and any(o != fid and str(o).lower().endswith("-" + m.group(2).lower()) for o in among):
        return f"#{m.group(1)}-{m.group(2)}"
    return f"#{m.group(2)}"


def finding_embed(f: dict, outcome: str | None = None) -> dict:
    """A scout finding to tap. It shows the exact config change (research.patch_summary): the title and summary
    of a web-sourced finding are only words, and ✅ applies the patch."""
    change = _change_words(f.get("patch") or [])
    lines = [f"**{_cut(f.get('title'), 240)}**", _cut(f.get("summary"), 420)]
    if change:
        lines.append(f"Changes: {_cut(change, 600)}")
    lines += [f"Impact {f.get('impact') or '?'} · confidence {pct(f.get('confidence'))}",
              outcome or f"Tap {YES} to make this change, {NO} to ignore it."]
    return {"title": f"Scout report {finding_label(f['id'])}", "description": "\n".join(lines)[:4000],
            "color": COLOR_SCOUT, "footer": {"text": f["id"]}}


# ------------------------------------------------------------------------------- commands
CHANGING = {"accept", "ignore", "place", "skip", "warchest", "maxwager", "goal", "mount", "confirm"}
ALIASES = {
    "help": "help", "h": "help", "?": "help", "commands": "help",
    "status": "status", "ledger": "status",
    "quests": "quests", "quest": "quests", "questlog": "quests", "plan": "quests",
    "today": "today", "next": "today", "10": "today", "now": "today",
    "wagers": "wagers", "wager": "wagers", "bets": "wagers",
    "record": "record", "trades": "record", "pnl": "record", "tape": "record",
    "flips": "flips", "flip": "flips", "merchant": "flips",
    "arena": "arena", "gurubashi": "arena",
    "alerts": "alerts", "alert": "alerts", "taps": "alerts",
    "report": "report", "scout": "report", "findings": "report", "reports": "report",
    "accept": "accept", "need": "accept", "yes": "accept", "hire": "accept",
    "ignore": "ignore", "pass": "ignore", "no": "ignore",
    "place": "place", "skip": "skip",
    "warchest": "warchest", "war": "warchest", "chest": "warchest",
    "maxwager": "maxwager", "maxbet": "maxwager", "perwager": "maxwager",
    "goal": "goal", "goals": "goal", "mount": "mount",
    "confirm": "confirm",
    "bug": "bug", "bugs": "bug", "bugreport": "bug",
    "scouts": "scouts", "contributors": "scouts", "scans": "scouts",
    "ask": "ask",
}
HELP = (
    "**Nixxle, your goblin bookkeeper.** Type one word, with or without `!`:\n"
    "`today` your next 10 minutes\n"
    "`status` gold, leveling, the goal you save for, War Chest (play money), what's waiting on you\n"
    "`quests` the whole Quest Log: steps, sell batch, cooldowns, alerts\n"
    "`wagers` your wagers, then today's wager cards by number\n"
    "`record` your trading record in real gold: wins, losses, banked, on the shelf, every trade\n"
    "`flips` merchant flips: auction listings under what a merchant pays\n"
    "`arena` the Gurubashi Arena's best trading rules so far\n"
    "`report` scout findings waiting on you (`report 2` for the next page)\n"
    "`alerts` what reaches you, and your 👍/👎 on market alerts so far\n"
    "`scouts` who sent Goblin Scout sightings lately\n"
    "`bug <what went wrong>` files a public GitHub issue\n"
    "**Changes (only you):**\n"
    "`accept 01` / `ignore 01` a scout finding by its number in `report` (`accept 01 03` for several)\n"
    "`place 2` / `skip 2` a wager card by its number in `wagers`\n"
    "`hire <finding id>` a Gladiator from the arena\n"
    "`warchest 5` / `maxwager 1` the War Chest budget and the most in one wager, in gold\n"
    "`goal done riding40` / `mount done` a savings goal reached (`goal` lists them)\n"
    "`ask <any question>` in plain English, when it's switched on\n"
    f"Or tap {YES} (yes) / {NO} (no) on my cards, and 👍 / 👎 / 🕒 (good, no time) on a market alert; a reply to an "
    "alert says why. I check every few minutes, around the clock."
)
FRIEND_HELP = (
    "**I'm Nixxle, the boss's goblin bookkeeper.** I keep his auction house ledger. You can look, and help:\n"
    "`bug <what went wrong>` reports a problem with Goblin Scout or anything here. It becomes a public GitHub "
    "issue that names you only by your alias, so leave names out\n"
    "`scouts` who sent auction house sightings lately\n"
    "`flips` merchant flips on his auction house right now\n"
    "`arena` the Gurubashi Arena's best trading rules so far\n"
    "`today` `status` `quests` `wagers` `report` his own plan and numbers, read-only\n"
    "Sending sightings with Goblin Scout: <https://github.com/poetac/wowgold/blob/main/docs/FRIENDS.md>\n"
    "Only the boss can change anything, and nothing I do touches the game."
)
NOT_BOSS = "Only the boss can change the ledger. `help` shows what you can do here; `bug <what went wrong>` reports a problem."
FRIEND_PREFIX = "*The boss's ledger, read-only:*"
OWNERS_VIEW = {"today", "status", "quests", "wagers", "record", "report", "alerts"}   # replies written to the owner ("your gold")


def parse_command(text: str, bot_id: str | None = None) -> tuple[str, list[str]] | None:
    """(command, args) or None. `!cmd`, a mention of the bot, or a short message starting with a command word."""
    t = (text or "").strip()
    if not t:
        return None
    explicit = False
    if bot_id:
        mention = re.match(rf"^<@!?{re.escape(str(bot_id))}>\s*", t)
        if mention:
            t, explicit = t[mention.end():], True
    if t.startswith("!"):
        t, explicit = t[1:].strip(), True
    words = t.split()
    if not words:
        return ("help", []) if explicit else None
    head = words[0].lower().rstrip(":,.?!")
    if head == "war" and len(words) > 1 and words[1].lower() == "chest":
        words = ["warchest"] + words[2:]
        head = "warchest"
    cmd = ALIASES.get(head)
    if cmd is None:
        return ("unknown", words) if explicit else None
    if not explicit and len(words) > 6 and cmd not in ("bug", "ask"):
        return None  # a chat sentence that happens to start with "status" (a bug report or a question is long on purpose)
    return cmd, words[1:]


def command_text(msg: dict) -> str:
    """What follows the command word in a message, as typed (a mention or `!` in front is dropped)."""
    content = re.sub(r"^<@!?\d+>\s*", "", (msg.get("content") or "").strip()).lstrip("!").strip()
    parts = content.split(None, 1)
    return parts[1].lstrip(":").strip() if len(parts) > 1 else ""


class Bot:
    """Command handling and cards. `poll()` drives it."""

    def __init__(self, paths, store, api: DiscordAPI | None, channel: str | None, owner: str | None,
                 site: SiteData | None = None, now: datetime | None = None, settings_raw: dict | None = None):
        self.paths, self.store, self.api, self.channel, self.owner = paths, store, api, channel, owner
        self.site = site or SiteData()
        self.now = now or datetime.now(timezone.utc)
        self.state = store.read_json(STATE, {}) or {}
        self._loaded = _fingerprint(self.state)
        self.state.setdefault("version", 1)
        self.state.setdefault("cards", {})
        self.state.setdefault("posted", {})
        self.state.setdefault("recent", {})
        self.state.setdefault("daily", {})
        self.errors: list[str] = []
        self._settings = settings_raw
        self._findings: list[dict] | None = None

    # ---- data
    def settings_raw(self) -> dict:
        if self._settings is None:
            from .config import load_yaml

            self._settings = load_yaml(self.paths.config / "settings.yaml", {}) or {}
        return self._settings

    def wagers(self) -> list[dict]:
        return list((self.store.read_json("state/wagers.json", {}) or {}).get("wagers") or [])

    def flips(self) -> list[dict]:
        return list((self.store.read_json("state/flips.json", {}) or {}).get("flips") or [])

    def findings(self) -> list[dict]:
        if self._findings is None:
            self._findings = inbox.pending_findings(self.paths.research)
        return self._findings

    def refresh(self) -> None:
        """Forget cached findings (the inbox just changed their status)."""
        self._findings = None

    # ---- read-only answers
    def cmd_help(self, args) -> str:
        return HELP

    def answer(self, cmd: str, args: list[str], author: str | None = None) -> str:
        """A read-only command's reply for whoever asked. Friends share the server now: they get their own `help`,
        and replies written to the owner ("your gold", "your next 10 minutes") say whose ledger it is."""
        friend = bool(self.owner) and author is not None and str(author) != str(self.owner)
        if friend and cmd == "help":
            return FRIEND_HELP
        text = getattr(self, f"cmd_{cmd}")(args)
        if friend and cmd in OWNERS_VIEW:
            text = _fit([FRIEND_PREFIX] + text.split("\n"), more="the dashboard has the rest.")
        return text

    def _prices_age(self, plan: dict, summ: dict) -> str | None:
        asof = summ.get("data_as_of") or plan.get("data_as_of")
        if not asof:
            return None
        try:
            age = (self.now - datetime.fromisoformat(str(asof).replace("Z", "+00:00"))).total_seconds() / 3600
        except ValueError:
            return None
        src = {"api": "", "auctionator": " (your Auctionator scans)"}.get(summ.get("data_source"), "")
        old = " They should update every hour: `health` says what stopped." if age > 3 else ""
        return f"Prices are {age:.0f} h old{src}.{old}" if age >= 1 else f"Prices are fresh{src}."

    @staticmethod
    def _riding_line(plan: dict) -> str | None:
        n10 = plan.get("next10") or {}
        r = n10.get("riding") or {}
        if not r.get("goal"):
            return None
        if r.get("have") is None:
            return f"Riding: {fmt(r['goal'])} to save; your gold shows up after the next addon sync."
        pct_ = min(100, round(100 * r["have"] / r["goal"]))
        eta = f", about {r['eta_days']} days at this week's pace" if r.get("eta_days") else ""
        return f"Riding: {fmt(r['have'])} of {fmt(r['goal'])} ({pct_}%){eta}."

    def cmd_today(self, args) -> str:
        """Your next 10 minutes: the same steps as the dashboard hero and the addon's first lines."""
        plan = self.site.get("plan.json")
        if not plan:
            return "The dashboard didn't answer just now: try again in a minute."
        from .plan import next10_meters, next10_text

        lines = (["**Your next 10 minutes**"] + (next10_text(plan.get("next10")) or ["Nothing urgent today. Go fish."])
                 + next10_meters(plan.get("next10")))
        held = [h for h in plan.get("hold") or [] if str(h.get("why") or "").startswith("Your wager")]
        if held:
            # his open wagers, so a 10-minute check-in also says what he's sitting on and until when
            lines.append("**Holding:** " + "; ".join(
                f"{h.get('name')} ×{h.get('qty')}" + (" (target out of reach)" if h.get("short") else
                                                     f" (until {short_date(h.get('until'))})" if h.get("until") else "")
                for h in held[:4]))
        age = self._prices_age(plan, self.site.get("summary.json"))
        if age and "old" in age and "fresh" not in age:
            lines.append(age)
        return _fit(lines, more="the dashboard has the rest.")

    def cmd_status(self, args) -> str:
        plan = self.site.get("plan.json")
        summ = self.site.get("summary.json")
        cap = plan.get("capital") or {}
        lines = ["**Nixxle's ledger**"]
        if not plan and not summ:
            lines.append("The dashboard didn't answer just now, so this is from the config only.")
        g = cap.get("gold")
        if plan:
            lines.append(f"Gold on your characters: {fmt(g)}" if g is not None else "Gold: no character synced yet.")
            ride = self._riding_line(plan)
            if ride:
                lines.append(ride)
            else:
                # no reserve goal open (riding bought Dec 12): the goals of Dec 13, leveling first, then gold
                from .plan import next10_meters
                lines += next10_meters(plan.get("next10"))
        pm = cap.get("play_money") or {}
        if pm.get("paused"):
            book = merge_alike([r for r in plan.get("my_wagers") or [] if r.get("open", True)])   # one per card
            lines.append(f"War Chest (play money): opens after {waits_word(pm['paused'])}. Every wager is paper-traded meanwhile."
                         + (f" {fmt(pm.get('exposure'))} is in {len(book)} wager{'s' if len(book) != 1 else ''} of yours: `wagers`"
                            if book and pm.get("exposure") else ""))
        elif pm:
            lines.append(f"War Chest (play money): {fmt(pm.get('available'))} free of {fmt(pm.get('budget'))}"
                         + (f" ({fmt(pm.get('exposure'))} riding on wagers)" if pm.get("exposure") else ""))
        else:
            pmc = (self.settings_raw().get("capital") or {}).get("play_money") or {}
            if pmc:
                lines.append(f"War Chest (play money): {pmc.get('budget_gold')}g, at most {pmc.get('max_per_bet_gold')}g a wager")
        rec = record_words(plan.get("trading_record"), fmt, signed, max_trades=0) if plan else []
        if rec:
            lines.append(f"Trading record: {rec[0]} · `record`")
        # capital.link placed_only: buys on a card's tip without Place, which nothing else counts (F21)
        lines += unplaced_words((plan.get("war_chest") or {}).get("unplaced"), fmt)
        age = self._prices_age(plan, summ)
        if age:
            lines.append(age)
        if plan.get("alert_floor"):
            # what reaches this channel: the floor (owner, Dec 4-5) and, until 60, leveling mode
            held = plan.get("alert_floor_held")
            lines.append(f"Alerts: worth {fmt(plan['alert_floor'])}+ to you"
                         + (f" ({fmt(held)}+ to sell what you hold)" if held and held < plan["alert_floor"] else "")
                         + ("; leveling mode until 60: buy ideas stay on the dashboard" if plan.get("alert_mode") == "leveling" else ""))
        taps = alert_feedback.summary_line(plan.get("alert_feedback"))
        if taps:
            lines.append(taps + " · `alerts`")
        nf = len(self.findings())
        nw = len([c for c in self.wagers() if int(c.get("qty") or 0) > 0 and not c.get("decision")])
        lines.append(f"Waiting on you: {nf} scout finding{'s' if nf != 1 else ''}, {nw} wager card{'s' if nw != 1 else ''}"
                     + (" · `report` / `wagers`" if nf or nw else ""))
        if (plan.get("next10") or {}).get("steps"):
            lines.append("Your next 10 minutes: `today`")
        return "\n".join(lines)

    def cmd_quests(self, args) -> str:
        plan = self.site.get("plan.json")
        if not plan:
            return "No Quest Log yet: the dashboard hasn't published a plan."
        from .plan import next10_meters, next10_text

        lines = (["**Quest Log: your next 10 minutes**"] + (next10_text(plan.get("next10")) or ["Nothing urgent today."])
                 + next10_meters(plan.get("next10")))
        b = plan.get("sell_batch") or {}
        sells = plan.get("sell") or []
        if sells:
            lines.append(f"**Sell:** {b.get('text') or ''}".rstrip())
            # a trip under the floor is one line: its sells wait for his next time in town (the dashboard lists them)
            for x in sells[:4] if b.get("clears", True) else []:
                lines.append(f"• {x['name']} ×{x['qty']} @ {fmt(x['price'])}" + (" (vendor)" if x.get("kind") == "vendor" else ""))
            if b.get("clears", True) and len(sells) > 4:
                lines.append(f"• …and {len(sells) - 4} more on the dashboard")
        buys = (plan.get("buy") or []) + (plan.get("wild") or [])
        if buys:
            lines.append("**Wagers you'd stake (optional):**")
            for w in buys[:4]:
                lines.append(f"• {w['name']} ×{w['qty']} ≤ {fmt(w['max_price'])} → {fmt(w['target'])}")
        for c in (plan.get("craft") or [])[:2]:
            lines.append(f"• Cooldown ready: {c.get('recipe') or c.get('name') or 'a craft'}")
        for a in (plan.get("alerts") or [])[:3]:
            lines.append(f"• Alert: {_cut(a.get('headline'), 90)}: {_cut(a.get('action'), 80)}")
        quiet = plan.get("quiet_alerts") or []
        if quiet:
            fl = fmt(int(plan.get("alert_floor") or 10_000))
            lines.append(f"({len(quiet)} minor alert{'s' if len(quiet) != 1 else ''} worth under {fl} each: see the dashboard)")
        return _fit(lines, more="the dashboard has the rest.")

    def cmd_wagers(self, args) -> str:
        ws = self.wagers()
        plan = self.site.get("plan.json")
        # his real wagers first: what he holds, what the mail says he paid, where it stands, the card he placed
        from .ledger import bet_words

        book = list((plan or {}).get("my_wagers") or [])
        rec = record_words((plan or {}).get("trading_record"), fmt, signed, max_trades=0)
        score = ["**Your trading record** (real gold; `record` for every trade)"] + rec[:1] if rec else []
        # the same purchase made one at a time is one line; open wagers before settled ones
        rows = sorted(merge_alike(book), key=lambda r: not r.get("open", True))
        mine = score + (["**Your wagers**"] + [f"• {bet_words(r, fmt, signed)}" for r in rows[:6]] if rows else [])
        if len(rows) > 6:
            mine.append(f"…and {len(rows) - 6} more of yours on the dashboard.")
        if not ws:
            return _fit(mine, more="the dashboard has the rest.") if mine else \
                "No wager cards right now. I'll post one when the numbers are worth it."
        paused = (((plan.get("capital") or {}).get("play_money") or {}).get("paused")) if plan else None
        staked = "no new stakes" if any(r.get("open", True) for r in book) else "nothing is staked"
        lines = mine + ["**Wager cards**" + (f" (paper only until {waits_word(paused)}: {staked})" if paused else "")]
        for i, c in enumerate(ws[:8], 1):
            bad = c.get("downside_if_bought", c.get("downside"))
            # no stake (the War Chest waits): no "×0", which reads as "buy none"; your decision shows like in the addon
            qty = f" ×{c['qty']}" if int(c.get("qty") or 0) > 0 else ""
            mark = {"placed": " (placed)", "skipped": " (skipped)"}.get(c.get("decision") or "", "")
            if (c.get("held") or {}).get("qty"):     # a wager on it is already his: the card is today's estimate
                lines.append(f"**{i}. {c.get('name')}** (yours ×{c['held']['qty']}): today's estimate {fmt(c.get('target'))} "
                             f"by {short_date(c.get('by'))} · {pct(holder_chance(c))} chance it gets there from today's price")
                continue
            lines.append(f"**{i}. {c.get('name')}{qty}**{mark}: buy ≤ {fmt(c.get('entry'))}, sell {fmt(c.get('target'))} "
                         f"by {short_date(c.get('by'))} · {pct(c.get('p_hit'))} chance · if it hits {signed(c.get('upside'))} · "
                         f"bad week {loss(bad)} · expected {signed(c.get('ev'))}")
        lines.append("`place 1` or `skip 1` (or tap the card)." if not paused else
                     "The training dummy (the paper record) keeps score of all of them.")
        return _fit(lines, more="the dashboard has the rest.", keep_last=1)

    def cmd_record(self, args) -> str:
        """His trading record (ledger.trading_record): every buy on a card's tip, in real gold, apart from the paper
        record: the scoreline, best and worst, slippage over the cards' limits, then each trade, newest first."""
        lines = record_words((self.site.get("plan.json") or {}).get("trading_record"), fmt, signed, max_trades=10)
        if not lines:
            return "No trades yet. Buy what a wager card names and it lands here by itself, scored in real gold."
        return _fit(["**Your trading record** (real gold, after the 5% cut)"] + lines
                    + ["The training dummy (paper record) grades the cards; this grades your trades."],
                    more="the dashboard has the rest.", keep_last=1)

    def cmd_flips(self, args) -> str:
        # the ones at a price his own game client gave come first; the rest are marked (Dec 7: five flips on the data
        # files' 2g 50s weren't there)
        fl = sorted(self.flips(), key=lambda f: (f.get("confirmed") is False, -(f.get("profit") or 0)))
        if not fl:
            lines = ["No merchant flips in the last snapshot: everything's above the merchant floor."]
        else:
            lines = ["**Merchant flips** (buy on the AH, sell to any merchant)"]
            for f in fl[:8]:
                if f.get("confirmed") is False:     # no gold figure on a price nobody has confirmed
                    lines.append(f"• {f.get('name')}: the game's data files say a merchant pays {fmt(f.get('vendor'))}"
                                 f" · {f.get('units', '?')} seen · *unconfirmed*")
                    continue
                lines.append(f"• {f.get('name')}: buy under {fmt(f.get('buy_under'))}, merchant pays {fmt(f.get('vendor'))}"
                             f" · {f.get('units', '?')} seen · up to {fmt(f.get('profit'))}")
            if any(f.get("confirmed") is False for f in fl[:8]):
                lines.append("*Unconfirmed*: your game client hasn't priced it yet (the addon asks it after you log in), "
                             "and the data files miss server changes. Hover one at a merchant before you buy any.")
            lines.append("They go fast: check the AH before you count on one.")
        fw = (self.site.get("plan.json") or {}).get("flip_watch") or {}
        items = fw.get("items") or []
        if items:
            top = ", ".join(f"{x.get('name')} ({round(100 * float(x.get('rate') or 0))}% of looks, ~{fmt(x.get('profit'))})"
                            for x in items[:3])
            lines.append(f"**Watch list**: {len(items)} item{'s' if len(items) != 1 else ''} for *Search flips* at the AH. "
                         f"Most often: {top}.")
        res = fw.get("results") or {}
        if res.get("bought") or res.get("sold"):
            made = int(res.get("profit") or 0)
            # zero money is never "0c profit": it reads like a result, and nothing has been sold yet
            gain = f"{fmt(made)} profit" if made > 0 else f"{fmt(-made)} lost" if made < 0 else "no profit yet"
            lines.append(f"**Experiment** since {short_date(res.get('since'))}: {res.get('bought', 0)} bought, "
                         f"{res.get('sold', 0)} sold to merchants, {gain}.")
        return _fit(lines, more="the dashboard has the rest.")

    def cmd_arena(self, args) -> str:
        lab = self.site.get("lab.json")
        leaders = lab.get("leaders") or lab.get("top") or []
        if not leaders:
            if lab.get("status") == "waiting" and lab.get("why"):
                return "The Gurubashi Arena is closed for now: " + _cut(str(lab["why"]), 300)
            return "The Gurubashi Arena hasn't finished its first season yet."
        lines = ["**Gurubashi Arena: top challengers**"]
        for i, b in enumerate(leaders[:5], 1):
            fit, ret = b.get("fitness"), b.get("ret")
            nums = []
            if isinstance(fit, (int, float)):
                nums.append(f"edge {fit:+.2f} over its twins")
            if isinstance(ret, (int, float)):
                nums.append(f"{ret * 100:+.1f}%")
            desc = _cut(b.get("desc") or b.get("describe") or "", 110)
            lines.append(f"{i}. **{b.get('name', '?')}**" + (f" ({', '.join(nums)})" if nums else "") + (f": {desc}" if desc else ""))
        luck = lab.get("luck") or {}
        if luck.get("p95") is not None:
            lines.append(f"Murloc line: {luck['p95']:+.2f} (95% of twins trading look-alike items at random score under it)")
        gl = lab.get("gladiators") or lab.get("promotable") or []
        if gl:
            lines.append(f"{len(gl)} Gladiator{'s' if len(gl) != 1 else ''} awaiting hire: see `report`.")
        return _fit(lines, more="the dashboard has the rest.")

    def cmd_alerts(self, args) -> str:
        """What reaches this channel, and his taps on market alerts so far (read-only)."""
        plan = self.site.get("plan.json")
        if not plan:
            return "The dashboard didn't answer just now: try again in a minute."
        lines = ["**Market alerts**"]
        if plan.get("alert_floor"):
            held = plan.get("alert_floor_held")
            lines.append(f"Sent when worth {fmt(plan['alert_floor'])}+ to you"
                         + (f", {fmt(held)}+ to sell what you hold" if held and held < plan["alert_floor"] else "") + ".")
        if plan.get("alert_mode") == "leveling":
            lines.append("Leveling mode until 60: crashes and Blackwater ideas stay on the dashboard.")
        s = plan.get("alert_feedback") or {}
        if not s.get("sent"):
            lines.append(f"No market alert in the last {s.get('days', 30)} days yet. Tap 👍 / 👎 / 🕒 on the next one.")
        else:
            lines.append(alert_feedback.summary_line(s) or "")
            for t, b in sorted((s.get("by_type") or {}).items(), key=lambda kv: -kv[1].get("sent", 0)):
                if not b.get("sent") and not b.get("state"):
                    continue
                state = " · quieted (1 in 4 still comes, as a check)" if b.get("state") == "demoted" else ""
                lines.append(f"• {t.replace('_', ' ')}: {b.get('sent', 0)} sent, 👍{b.get('up', 0)} 👎{b.get('down', 0)} "
                             f"🕒{b.get('clock', 0)}{state}")
        lines.append("👎 mutes that item for 3 days; about five 👎 on three days quiet a kind of alert. Nothing you tap "
                     "adds alerts or changes a floor (those come as findings for you to accept). Taps and reasons are "
                     "public, like the rest of the ledger.")
        return _fit(lines)

    def cmd_report(self, args) -> str:
        """Waiting findings, the weightiest first (high impact, then confidence), a page at a time so a long report
        is never cut off at Discord's 2,000 characters: `report`, `report 2`, ..."""
        fs = self.findings()
        if not fs:
            return "No scout findings waiting for you."
        weight = {"high": 0, "medium": 1, "low": 2, "review": 3}
        fs = sorted(fs, key=lambda f: (weight.get(str(f.get("impact")), 4), -float(f.get("confidence") or 0)))
        per = 7
        pages = max(1, (len(fs) + per - 1) // per)
        page = int(args[0]) if args and str(args[0]).isdigit() else 1
        page = min(max(page, 1), pages)
        lines = [f"**Scout report: waiting on you** ({len(fs)}, the weightiest first"
                 + (f"; page {page} of {pages}" if pages > 1 else "") + ")"]
        ids = [f["id"] for f in fs]
        shown = fs[(page - 1) * per: page * per]
        for f in shown:
            lines.append(f"**{finding_label(f['id'], ids)}** {_cut(f['title'], 100)} ({f['impact']}, {pct(f['confidence'])})")
            change = _change_words(f.get("patch") or [])
            if change:
                lines.append(f"   changes: {_cut(change, 110)}")
        if page < pages:
            lines.append(f"More: `report {page + 1}`.")
        # the example uses numbers that are on this page, so it can be typed as it stands
        refs = [finding_label(f["id"], ids).lstrip("#") for f in shown[:2]]
        lines.append(f"Type `accept {refs[0]}` or `ignore {refs[0]}`"
                     + (f"; several at once: `accept {' '.join(refs)}`." if len(refs) > 1 else "."))
        return _fit(lines, more=f"`report {page + 1}`" if page < pages else "", keep_last=1)

    def cmd_scouts(self, args) -> str:
        rep = contrib.summary(self.store, days=3, now=self.now)
        who = rep.get("contributors") or {}
        if not who:
            return ("No auction house sightings yet. Friends who want to help: Goblin Scout and its uploader, "
                    "<https://github.com/poetac/wowgold/blob/main/docs/FRIENDS.md>")
        week = contrib.sightings_by_who(self.store, days=7, now=self.now)
        lines = ["**Goblin Scout: who sent sightings**"]
        for k, w in sorted(who.items(), key=lambda kv: str(kv[1].get("last", "")), reverse=True)[:15]:
            ref = sum((w.get("refused") or {}).values())
            t = _unix(w.get("last"))
            last = f"last file <t:{t}:R>" if t else "no file yet"
            lines.append(f"`{k}`: {week.get(k, 0):,} sightings this week, {last}, {w.get('files', 0)} uploads in all"
                         + (f", {ref:,} rows refused" if ref else ""))
        for house, days in sorted((rep.get("houses") or {}).items()):
            rows = sum(d["rows"] for d in days.values())
            full = sum(d["full_scans"] for d in days.values())
            lines.append(f"House {house}, last 3 days: {rows:,} prices, {full} Full Scans")
        return _fit(lines)

    def bug_report(self, msg: dict, dry_run: bool = False) -> str:
        """`bug <text>` from anyone in the channel: queued for a GitHub issue under an alias, never a name."""
        content = (msg.get("content") or "").strip()
        content = re.sub(r"^<@!?\d+>\s*", "", content).lstrip("!").strip()
        text = content.split(None, 1)[1].strip() if len(content.split(None, 1)) > 1 else ""
        text = text.lstrip(":").strip()
        if len(text) < 8:
            return "Tell me what went wrong after `bug`, e.g. `bug the wagers page is empty after a reload`."
        author = str((msg.get("author") or {}).get("id") or "")
        if self.owner and author == str(self.owner):
            who = OWNER_LABEL
        else:
            who = contrib.who_for(contrib.load_config(self.paths), user_id=author) or "discord"
        if dry_run:
            return "(dry run) would log a bug report"
        n = bugs.add(self.store, [{"text": text, "u": msg.get("id")}], who=who, source="discord", now=self.now,
                     reply_to=str(msg.get("id") or ""), author=author)
        if not n:
            return "I already have that one, or today's reports are full up. It's in the queue either way."
        signed_as = "" if who == OWNER_LABEL else f" Issues are public: this one is signed `{who}`, never your name."
        return "Logged as a bug report. I'll reply here with the GitHub issue once it's filed (a few minutes)." + signed_as

    def read_scans(self, scans_channel: str, dry_run: bool = False, session=None) -> dict:
        """Friends' Goblin Scout files posted in the scans channel (by their uploader's webhook, or dropped by hand
        by a listed user). Each file is read once; the message gets a reaction when it counted."""
        rep: dict[str, Any] = {"messages": 0, "files": 0, "added": 0, "refused": 0}
        cfg = contrib.load_config(self.paths)
        cur = self.state.get("scans_cursor") or "0"
        msgs = self.api.messages_after(scans_channel, cur)
        http = session or requests.Session()
        acks = []
        started = time.monotonic()
        news: dict[str, dict] = {}         # alias -> what this poll counted for them (the public confirmation)
        for m in msgs:
            # a run always ends in time to save: what's left waits for the next one (the cursor stays before it)
            if time.monotonic() - started > SCANS_BUDGET_S:
                rep["deferred"] = True
                break
            self.state["scans_cursor"] = m["id"]
            atts = [a for a in m.get("attachments") or [] if str(a.get("filename", "")).lower().endswith((".lua", ".txt"))]
            if not atts:
                continue
            rep["messages"] += 1
            author = m.get("author") or {}
            who = contrib.who_for(cfg, webhook_id=m.get("webhook_id"),
                                  user_id=None if m.get("webhook_id") else author.get("id"))
            if not who:
                rep["refused"] += 1
                acks.append([m["id"], "❔"])          # not on the list: config/contributors.yaml
                continue
            ok = False
            for a in atts[:3]:
                url = str(a.get("url") or "")
                host = (urlparse(url).hostname or "").lower()
                if urlparse(url).scheme != "https" or host not in ("cdn.discordapp.com", "media.discordapp.net") \
                        or int(a.get("size") or 0) > contrib.MAX_FILE_BYTES:
                    rep["refused"] += 1
                    news.setdefault(who, {"added": 0})["failed"] = True
                    continue
                if dry_run:
                    ok = True
                    continue
                try:
                    r = http.get(url, timeout=30, headers={"User-Agent": USER_AGENT}, allow_redirects=False)
                    r.raise_for_status()
                    text = r.content[:contrib.MAX_FILE_BYTES + 1].decode("utf-8", "replace")
                except requests.RequestException as exc:
                    self.errors.append(f"scans: download failed ({type(exc).__name__})")
                    continue
                try:
                    res = contrib.ingest_text(self.store, text, who, now=self.now, cfg=cfg, source="upload",
                                              boundary_hour=self._boundary())
                except Exception as exc:   # noqa: BLE001  one bad file never stops the run (decisions wait behind it)
                    self.errors.append(f"scans: a file from {who} could not be read ({type(exc).__name__})")
                    res = {"error": type(exc).__name__}
                rep["files"] += 1
                rep["added"] += res.get("added", 0)
                ok = ok or not res.get("error")
                if not res.get("duplicate"):    # a file sent twice changes nothing, so it says nothing
                    n = news.setdefault(who, {"added": 0})
                    n["failed"] = bool(res.get("error"))
                    n["added"] += int(res.get("added") or 0)
                    if res.get("latest") and str(res["latest"]) > str(n.get("latest") or ""):
                        n["latest"] = str(res["latest"])
            acks.append([m["id"], YES if ok else "⚠️"])
        if acks and not dry_run:
            box = self.state.setdefault("outbox", {})
            box["scan_acks"] = (list(box.get("scan_acks") or []) + acks)[-100:]
        if news and not dry_run and self.scan_confirmations():
            self._queue_scan_news(news)
        return rep

    def scan_confirmations(self) -> bool:
        """config/settings.yaml `discord.scan_confirmations`: off unless it says true."""
        d = self.settings_raw().get("discord")
        return isinstance(d, dict) and d.get("scan_confirmations") is True

    def _queue_scan_news(self, news: dict) -> None:
        """Add this poll's counts to the outbox's pending confirmation (merged until it's posted)."""
        box = self.state.setdefault("outbox", {})
        pend = {str(k): dict(v) for k, v in (box.get("scan_news") or {}).items() if isinstance(v, dict)}
        for who, n in news.items():
            cur = pend.setdefault(who, {"added": 0})
            cur["added"] = int(cur.get("added") or 0) + int(n.get("added") or 0)
            if "failed" in n:
                cur["failed"] = bool(n["failed"])       # the last file decides
            if n.get("latest") and str(n["latest"]) > str(cur.get("latest") or ""):
                cur["latest"] = n["latest"]
        box["scan_news"] = dict(list(pend.items())[-40:])

    def flush_scan_news(self, box: dict) -> bool:
        """Post the pending confirmation in Nixxle's channel: one message, at most one an hour. True when sent.
        A Discord error propagates and leaves it pending."""
        news = box.get("scan_news") or {}
        if not news:
            return False
        if not self.scan_confirmations() or self.api is None or not self.channel:
            box["scan_news"] = {}
            return False
        last = self.state.get("scan_news_at")
        if last:
            try:
                if self.now - datetime.fromisoformat(str(last)) < SCAN_NEWS_EVERY:
                    return False
            except (TypeError, ValueError):
                pass
        text = scan_news_text(news)
        if text:
            self.api.send(self.channel, text)
            self.state["scan_news_at"] = self.now.isoformat()
        box["scan_news"] = {}
        return bool(text)

    def _boundary(self) -> int:
        try:
            return int(((self.settings_raw().get("time") or {}).get("day_boundary_utc_hour")) or 10)
        except (TypeError, ValueError):
            return 10

    def cmd_unknown(self, args) -> str:
        """A word Nixxle doesn't know, said to it on purpose (`!word` or a mention): the nearest command, if any."""
        import difflib

        word = str(args[0]).lower().replace("`", "").strip("*_:,.?!") if args else ""
        near = difflib.get_close_matches(word, list(ALIASES), n=1, cutoff=0.7) if len(word) >= 2 else []
        if near:
            cmd = ALIASES[near[0]]
            return f"Never heard of `{_cut(word, 30)}`. Did you mean `{cmd}`? `help` lists everything I answer."
        return "Never heard of that one. `help` lists everything I answer; the usual ones are `today`, `status` and `wagers`."

    # ---- decisions
    def resolve_finding(self, ref: str) -> str | None:
        ref = ref.strip().lstrip("#")
        if re.match(r"^[Rr]\d{8}-\d{4}-\w+$", ref):
            return "R" + ref[1:]
        if re.match(r"^\d{1,2}[a-z]?$", ref, re.I):
            suffix = ref.lower()
            suffix = suffix.zfill(2) if suffix.isdigit() else suffix.zfill(3)
            hits = [f["id"] for f in self.findings() if f["id"].lower().endswith("-" + suffix)]
            if len(hits) > 1:
                # two scout reports both have a #04: a bare number must not pick one silently
                raise AmbiguousFinding(hits)
            return hits[0] if hits else None
        if re.match(r"^\d{4}-\w+$", ref):        # `1753-01`: the label `report` shows when two reports share #01
            suffix = "-" + ref.lower()
            hits = [f["id"] for f in self.findings() if f["id"].lower().endswith(suffix)]
            if len(hits) > 1:
                raise AmbiguousFinding(hits)
            return hits[0] if hits else None
        return None

    def resolve_wager(self, ref: str) -> str | None:
        ws = self.wagers()
        ref = ref.strip().lstrip("#")
        if ref.isdigit() and 1 <= int(ref) <= len(ws):
            return str(ws[int(ref) - 1].get("id"))
        if ":" in ref:
            return ref
        return None

    def decisions_for(self, cmd: str, args: list[str], msg: dict) -> tuple[list[dict], list[str]]:
        """Inbox decisions for a changing command, plus problems to tell the owner. Only the owner's messages get here
        (`_poll` checks), and the decision says "owner", never the Discord user id: the inbox, the wager log and
        research/decisions.jsonl are public, and DISCORD_OWNER_ID is a secret."""
        who = OWNER_LABEL
        at = snowflake_time(msg["id"]) if msg.get("id") else self.now
        base = str(msg.get("id", "0"))
        out, problems = [], []

        def add(kind, target, action, value=None, **extra):
            out.append({**inbox.make("discord", who, kind, target, action, value=value, at=at, n=f"{base}{len(out) or ''}"),
                        **extra})

        confirmed = False
        if cmd == "confirm":   # `confirm warchest 20`: the same command, said twice on purpose
            if not args or ALIASES.get(args[0].lower()) not in ("warchest", "maxwager"):
                problems.append("Confirm what? `confirm warchest 20` after I ask for it.")
                return out, problems
            cmd, args, confirmed = ALIASES[args[0].lower()], args[1:], True

        if cmd in ("accept", "ignore", "place", "skip"):
            if not args:
                problems.append(f"{cmd} what? Give a number or an id (`report` / `wagers` list them).")
            for ref in args:
                explicit_finding = bool(re.match(r"^[Rr]\d{8}-\d{4}-\w+$", ref.strip().lstrip("#")))
                if cmd in ("accept", "ignore") and ":" not in ref or explicit_finding:
                    try:
                        fid = self.resolve_finding(ref)
                    except AmbiguousFinding as amb:
                        problems.append(f"#{ref.lstrip('#')} is in more than one scout report: say which, "
                                        + " or ".join(f"`{cmd} {x}`" for x in amb.ids[:3]) + ".")
                        continue
                    if fid:
                        add("research", fid, "accept" if cmd in ("accept", "place") else "ignore")
                    elif explicit_finding:
                        problems.append(f"No scout finding `{ref}`.")
                    else:
                        problems.append(f"No scout finding #{ref.lstrip('#')} waiting" +
                                        (f"; for wagers say `{'place' if cmd == 'accept' else 'skip'} {ref}`." if self.wagers() else "."))
                    continue
                wid = self.resolve_wager(ref)
                if wid:
                    add("wager", wid, "place" if cmd in ("accept", "place") else "skip")
                else:
                    problems.append(f"No wager `{ref}` (`wagers` lists them).")
        elif cmd in ("warchest", "maxwager"):
            key = "capital.play_money.budget_gold" if cmd == "warchest" else "capital.play_money.max_per_bet_gold"
            if not args:
                pm = (self.settings_raw().get("capital") or {}).get("play_money") or {}
                problems.append(f"War Chest is {pm.get('budget_gold', '?')}g, at most {pm.get('max_per_bet_gold', '?')}g a wager. "
                                "`warchest 10` or `maxwager 2` changes it.")
            else:
                try:
                    v = inbox.check_setting(key, args[0], self.settings_raw(), gold_copper=inbox.owner_gold(self.store),
                                            confirmed=confirmed)
                    if confirmed:
                        add("setting", key, "set", v, confirmed=True)
                    else:
                        add("setting", key, "set", v)
                except inbox.DecisionError as exc:
                    problems.append(str(exc))
        elif cmd in ("goal", "mount"):
            if cmd == "mount":
                args = ["done", "riding40"] if not args or args[0].lower() in ("done", "bought") else ["open", "riding40"]
            goals = (self.settings_raw().get("capital") or {}).get("reserve_goals") or []
            if len(args) < 2 or args[0].lower() not in ("done", "open", "undo"):
                problems.append("Goals: " + ", ".join(f"`{g.get('id')}` {g.get('name')} ({'done' if g.get('done') else 'open'})"
                                                      for g in goals) + ". `goal done <id>` or `goal open <id>`.")
            else:
                key = f"capital.reserve_goals.{args[1]}.done"
                try:
                    v = inbox.check_setting(key, args[0].lower() == "done", self.settings_raw())
                    add("setting", key, "set", v)
                except inbox.DecisionError as exc:
                    problems.append(str(exc))
        return out, problems

    # ---- cards
    def _open_cards(self) -> dict[str, dict]:
        cutoff = (self.now - timedelta(days=CARD_DAYS)).isoformat()
        return {mid: c for mid, c in self.state["cards"].items()
                if not c.get("decided") and not c.get("closed") and str(c.get("posted", "")) >= cutoff}

    def post_cards(self, limit: int = MAX_CARDS_POLL) -> int:
        """Post cards for new wagers and new pending scout findings (with ✅/❌ added). Stops at the first failure:
        if one post can't get through, the next ones won't either."""
        if not self.api or not self.channel or getattr(self, "locked_out", False):
            return 0
        n = 0
        today = self.now.date().isoformat()
        placed = self._recently_placed()
        for f in self.findings():
            if n >= limit:
                break
            key = f"research:{f['id']}"
            if key in self.state["posted"]:
                continue
            if self._post_card(key, "research", f["id"], finding_embed(f)):
                n += 1
        for c in self.wagers():
            if n >= limit or self.state["daily"].get(today, 0) >= MAX_WAGER_CARDS_DAY:
                break
            if not c.get("qty") or c.get("decision"):
                continue  # only wagers the War Chest would stake, and not ones already decided in the game
            key = f"wager:{c.get('id')}"
            dedupe = f"{c.get('kind')}:{c.get('item')}"
            last = self.state["recent"].get(dedupe)
            if key in self.state["posted"] or (last and last >= (self.now.date() - timedelta(days=WAGER_REPEAT_DAYS - 1)).isoformat()):
                continue
            if dedupe in placed:
                continue  # you already placed this one; no second card for the same item
            if self._post_card(key, "wager", str(c.get("id")), wager_embed(c), same=dedupe):
                self.state["recent"][dedupe] = today
                self.state["daily"][today] = self.state["daily"].get(today, 0) + 1
                n += 1
        return n

    def _recently_placed(self, days: int = 14) -> set[str]:
        """kind:item of wagers the owner placed in the last `days` days (wager ids are kind:item:day)."""
        cutoff = (self.now - timedelta(days=days)).isoformat()
        out = set()
        for r in self.store.read_jsonl(inbox.WAGER_LOG):
            if r.get("action") == "place" and str(r.get("at", "")) >= cutoff:
                parts = str(r.get("wager", "")).split(":")
                if len(parts) >= 2:
                    out.add(":".join(parts[:2]))
        return out

    def _post_card(self, key: str, kind: str, target: str, embed: dict, same: str | None = None) -> bool:
        try:
            m = self.api.send(self.channel, embeds=[embed])
            mid = str(m.get("id") or "")
            if not mid:
                return False
            self.state["posted"][key] = mid
            self.state["cards"][mid] = {"kind": kind, "target": target, "posted": self.now.isoformat()}
            if same:
                self.state["cards"][mid]["same"] = same
            for e in (YES, NO):
                self.api.react(self.channel, mid, e)
            return True
        except DiscordError as exc:
            self.errors.append(f"posting {key}: {exc}")
            self.locked_out = True
            return False

    def reaction_decisions(self) -> list[dict]:
        """Decisions from the owner's ✅/❌ on open cards (the bot's own reaction counts once, so only cards with a
        count above one are asked who reacted)."""
        if not self.api or not self.channel or not self.owner:
            return []
        cards = {mid: c for mid, c in self._open_cards().items() if c.get("kind") != "alert"}   # alerts: labels
        if not cards:
            return []
        recent = self._recent_messages()
        out = []
        # cards older than the last 100 messages are fetched one by one, 20 a poll, taking turns (F32): every open
        # card gets looked at within a few polls, not just the newest 20
        ordered = sorted(cards.items(), key=lambda kv: kv[1].get("posted", ""), reverse=True)
        older = [mid for mid, _ in ordered if mid not in recent]
        turn = set()
        if older:
            start = int(self.state.get("react_turn", 0)) % len(older)
            turn = set((older[start:] + older[:start])[:20])
            self.state["react_turn"] = (start + 20) % max(len(older), 1)
        for mid, card in ordered:
            msg = recent.get(mid)
            if msg is None:
                if mid not in turn:
                    continue
                try:
                    msg = self.api.message(self.channel, mid)
                except DiscordError as exc:
                    if "HTTP 404" in str(exc):
                        card["closed"] = "deleted"
                    else:
                        self.errors.append(f"reading card {mid}: {exc}")
                    continue
            counts = {(r.get("emoji") or {}).get("name"): int(r.get("count") or 0) for r in (msg or {}).get("reactions") or []}
            votes = {}
            for e in (YES, NO):
                if counts.get(e, 0) >= 2 or (counts.get(e, 0) >= 1 and not self._bot_reacted(msg, e)):
                    try:
                        users = self.api.reactors(self.channel, mid, e)
                    except DiscordError as exc:
                        self.errors.append(f"reading reactions on {mid}: {exc}")
                        continue
                    votes[e] = any(str(u.get("id")) == str(self.owner) for u in users)
            yes, no = votes.get(YES, False), votes.get(NO, False)
            if yes == no:
                continue  # nothing, or both: wait for the owner to make up their mind
            kind = card["kind"]
            action = ({"research": "accept", "wager": "place"} if yes else {"research": "ignore", "wager": "skip"})[kind]
            out.append(inbox.make("discord", OWNER_LABEL, kind, card["target"], action, at=snowflake_time(mid),
                                  n=f"{mid}{'y' if yes else 'n'}"))
            card["pending_uid"] = out[-1]["uid"]
            card["pending_action"] = action
        return out

    def _recent_messages(self) -> dict[str, dict]:
        """The channel's last 100 messages, read once a poll (cards' reactions, alerts to adopt)."""
        if getattr(self, "_recent", None) is None:
            try:
                self._recent = {m["id"]: m for m in self.api.latest(self.channel, 100)}
            except DiscordError as exc:
                self.errors.append(f"reading recent messages: {exc}")
                return {}
        return self._recent

    def adopt_alerts(self) -> int:
        """Market alerts the webhook posted (their footer says `ref <alert>`) become cards with 👍 👎 🕒 on them,
        watched for alert_feedback.WATCH_DAYS. Run when Nixxle speaks (deliver), not while it decides."""
        if not self.api or not self.channel or getattr(self, "locked_out", False):
            return 0
        n = 0
        cutoff = self.now - timedelta(days=alert_feedback.WATCH_DAYS)
        for mid, msg in self._recent_messages().items():
            if mid in self.state["cards"] or not msg.get("webhook_id"):
                continue
            uid = alert_feedback.ref_of(msg)
            if not uid or snowflake_time(mid) < cutoff:
                continue
            self.state["cards"][mid] = {"kind": "alert", "target": uid, "posted": snowflake_time(mid).isoformat()}
            n += 1
            try:
                for e in alert_feedback.EMOJIS:
                    if not self._bot_reacted(msg, e):
                        self.api.react(self.channel, mid, e)
            except DiscordError as exc:
                self.errors.append(f"reacting to alert {mid}: {exc}")
                break
        return n

    def alert_labels(self, dry_run: bool = False) -> int:
        """The owner's 👍 👎 🕒 on market alerts, as labels (learn/alerts/feedback.jsonl): one row each time his set of
        reactions on an alert changes, taking one back included. Never a decision. Older alerts than the last 100
        messages are read 10 a poll, taking turns."""
        if not self.api or not self.channel or not self.owner:
            return 0
        cutoff = (self.now - timedelta(days=alert_feedback.WATCH_DAYS)).isoformat()
        cards = {mid: c for mid, c in self.state["cards"].items()
                 if c.get("kind") == "alert" and str(c.get("posted", "")) >= cutoff}
        if not cards:
            return 0
        recent = self._recent_messages()
        older = sorted(mid for mid in cards if mid not in recent)
        turn = set()
        if older:
            start = int(self.state.get("alert_turn", 0)) % len(older)
            turn = set((older[start:] + older[:start])[:10])
            self.state["alert_turn"] = (start + 10) % max(len(older), 1)
        rows = []
        for mid, card in cards.items():
            msg = recent.get(mid)
            if msg is None:
                if mid not in turn:
                    continue
                try:
                    msg = self.api.message(self.channel, mid)
                except DiscordError as exc:
                    if "HTTP 404" in str(exc):
                        card["posted"] = "0"          # deleted: stop watching it
                    else:
                        self.errors.append(f"reading alert {mid}: {exc}")
                    continue
            counts = {(r.get("emoji") or {}).get("name"): int(r.get("count") or 0) for r in (msg or {}).get("reactions") or []}
            seen = {e: counts.get(e, 0) for e in alert_feedback.EMOJIS}
            if seen == card.get("counts") and "label" in card:
                continue                              # nothing moved since the last poll: no reactor lookups
            label = {}
            for key, e in zip(("up", "down", "clock"), alert_feedback.EMOJIS):
                c = counts.get(e, 0)
                if c >= 2 or (c >= 1 and not self._bot_reacted(msg, e)):
                    try:
                        users = self.api.reactors(self.channel, mid, e)
                    except DiscordError as exc:
                        self.errors.append(f"reading reactions on alert {mid}: {exc}")
                        label = None
                        break
                    label[key] = any(str(u.get("id")) == str(self.owner) for u in users)
                else:
                    label[key] = False
            if label is None:
                continue
            card["counts"] = seen
            if label == card.get("label") or (not any(label.values()) and "label" not in card):
                card["label"] = label
                continue
            card["label"] = label
            rows.append({"uid": card["target"], "mid": mid, "seen_at": self.now.isoformat(timespec="seconds"), **label})
        if rows and not dry_run:
            self.store.append_jsonl(alert_feedback.FEEDBACK, rows)
        return len(rows)

    def alert_reason(self, msg: dict, dry_run: bool = False) -> str | None:
        """The owner's reply to a market alert: a reason with his label ("too small", "I don't own that"). The reply
        Nixxle gives, or None when the message isn't a reply to an alert of his."""
        ref = str((msg.get("message_reference") or {}).get("message_id") or "")
        card = self.state["cards"].get(ref) if ref else None
        author = str((msg.get("author") or {}).get("id") or "")
        if not card or card.get("kind") != "alert" or not self.owner or author != str(self.owner):
            return None
        from .alerts import redact

        text = redact(_clip(str(msg.get("content") or ""), 140))
        code = alert_feedback.reason_code(text)
        if not dry_run:
            self.store.append_jsonl(alert_feedback.FEEDBACK, [{"uid": card["target"], "mid": ref, "reason": code,
                                                              "text": text, "at": snowflake_time(msg["id"]).isoformat()}])
        words = {"too_small": "too small", "not_held": "not yours to sell", "too_far": "too far",
                 "stale": "gone by the time you saw it", "wrong_item": "not an item you care about"}.get(code, "noted as is")
        return f"📝 Noted: {words}. Tap 👎 on it too if you'd rather not see alerts like it."

    @staticmethod
    def _bot_reacted(msg: dict, emoji: str) -> bool:
        return any((r.get("emoji") or {}).get("name") == emoji and r.get("me") for r in (msg or {}).get("reactions") or [])

    def settle_cards(self, report: dict) -> None:
        """Edit cards whose decision went through; close cards decided elsewhere or gone stale."""
        results = {r["uid"]: (bucket, r["msg"]) for bucket in ("applied", "skipped", "failed") for r in report.get(bucket) or []}
        done = (self.store.read_json(inbox.STATE, {}) or {}).get("done") or {}
        for mid, card in self.state["cards"].items():  # outcome edits that failed last time (Discord was down)
            if card.get("edit_pending") and self.api and self.channel:
                self._edit_outcome(mid, card, card["edit_pending"])
        pending_ids = {f["id"] for f in self.findings()}
        wager_ids = {str(c.get("id")) for c in self.wagers()}
        for mid, card in self.state["cards"].items():
            if card.get("decided") or card.get("closed"):
                continue
            uid = card.get("pending_uid")
            outcome = None
            if uid and (uid in results or uid in done):
                bucket, msg = results.get(uid) or ("applied" if done[uid].get("ok") else "failed", done[uid].get("msg", ""))
                action = card.pop("pending_action", "")
                card.pop("pending_uid", None)
                if bucket == "failed":
                    outcome = f"⚠️ Couldn't do that: {_cut(msg, 150)}"
                    card["closed"] = "failed"
                else:
                    card["decided"] = action or "decided"
                    outcome = {"accept": f"{YES} Accepted. Logged in the ledger.", "ignore": f"{NO} Ignored. Logged.",
                               "place": f"{YES} Placed. I'll keep score of it.",
                               "skip": f"{NO} Skipped."}.get(action, "Logged.")
            elif card["kind"] == "research" and card["target"] not in pending_ids:
                card["closed"] = "decided elsewhere"
                outcome = self._decided_elsewhere(card["target"])
            elif card["kind"] == "wager" and card["target"] not in wager_ids:
                # the same wager, re-issued today under a new id: the card follows it (and shows today's numbers)
                newer = next((c for c in self.wagers() if card.get("same") and f"{c.get('kind')}:{c.get('item')}" == card["same"]), None)
                if newer is not None:
                    card["target"] = str(newer.get("id"))
                    self.state["posted"][f"wager:{card['target']}"] = mid
                    if self.api and self.channel:
                        try:
                            self.api.edit(self.channel, mid, [wager_embed(newer)])
                        except DiscordError as exc:
                            self.errors.append(f"editing card {mid}: {exc}")
                else:
                    card["closed"] = "expired"
            if outcome and self.api and self.channel:
                self._edit_outcome(mid, card, outcome)

    def _edit_outcome(self, mid: str, card: dict, outcome: str) -> None:
        embed = None
        if card["kind"] == "research":
            f = next((x for x in self._all_findings() if x["id"] == card["target"]), None)
            embed = finding_embed(f, outcome) if f else None
        else:
            c = next((x for x in self.wagers() if str(x.get("id")) == card["target"]), None)
            embed = wager_embed(c, outcome) if c else None
        if not embed:
            card.pop("edit_pending", None)
            return
        try:
            self.api.edit(self.channel, mid, [embed])
            card.pop("edit_pending", None)
        except DiscordError as exc:
            card["edit_pending"] = outcome
            self.errors.append(f"editing card {mid}: {exc}")

    def _decided_elsewhere(self, fid: str) -> str:
        """How a finding got decided without its card: from research/decisions.jsonl (newest record wins)."""
        import json

        rec = None
        path = self.paths.research / "decisions.jsonl"
        if path.exists():
            for line in path.read_text(encoding="utf-8").splitlines()[-400:]:
                try:
                    r = json.loads(line)
                except ValueError:
                    continue
                if r.get("id") == fid:
                    rec = r
        if not rec:
            return "Decided elsewhere."
        by = str(rec.get("decided_by") or "")
        where = "by command" if "(Discord)" in by else "in the game" if "(game)" in by else "on GitHub"
        return {"accepted": f"{YES} Accepted {where}.", "ignored": f"{NO} Ignored {where}."}.get(rec.get("status"), f"Decided {where}.")

    def _all_findings(self) -> list[dict]:
        from .research import load_update

        out = []
        updates = self.paths.research / "updates"
        for p in sorted(updates.glob("*.yaml"), reverse=True)[:6] if updates.exists() else []:
            try:
                for f in (load_update(p) or {}).get("findings") or []:
                    out.append({"id": str(f.get("id")), "title": str(f.get("title", "")), "summary": str(f.get("summary", "")),
                                "impact": str(f.get("impact", "")), "confidence": float(f.get("confidence") or 0),
                                "patch": [dict(op) for op in f.get("patch") or [] if hasattr(op, "keys")]})
            except Exception:
                continue
        return out

    def save(self) -> None:
        cutoff = (self.now - timedelta(days=CARD_DAYS + 9)).isoformat()
        self.state["cards"] = {k: v for k, v in self.state["cards"].items() if str(v.get("posted", "")) >= cutoff}
        keep = set(self.state["cards"])
        self.state["posted"] = {k: v for k, v in self.state["posted"].items() if v in keep or k.startswith("research:")}
        old = (self.now.date() - timedelta(days=14)).isoformat()
        self.state["recent"] = {k: v for k, v in self.state["recent"].items() if v >= old}
        self.state["daily"] = {k: v for k, v in self.state["daily"].items() if k >= old}
        # at most 3 lines a poll, and nothing already in the trail (timestamps aside): an outage repeating the
        # same failures doesn't rewrite the state, so it doesn't commit every five minutes
        errs = list(dict.fromkeys(self.errors))
        if len(errs) > 3:
            errs = errs[:2] + ["…and more Discord calls failed (see the workflow log)"]
        from .alerts import redact

        errs = [redact(e) for e in errs]                  # the data branch is public: no ids, URLs or tokens
        trail = [redact(t) for t in (self.state.get("errors") or [])]
        known = {t.split(" ", 2)[-1] for t in trail}
        for e in errs:
            if e not in known:
                trail.append(f"{self.now:%m-%d %H:%M} {e}")
                known.add(e)
        self.state["errors"] = trail[-10:]
        if _fingerprint(self.state) == self._loaded:
            return  # nothing happened: no commit every five minutes
        self.state["last_change"] = self.now.isoformat()
        self.store.write_json(STATE, self.state)


# ------------------------------------------------------------------------------- the poll
def poll(paths, store, *, token: str | None = None, channel: str | None = None, owner: str | None = None,
         site: SiteData | None = None, api: DiscordAPI | None = None, now: datetime | None = None,
         dry_run: bool = False, sync_issues: bool = True, defer: bool = False) -> dict:
    """One round: commands, reactions, the inbox (Discord + game decisions), new cards. Never raises on Discord
    trouble; problems are in the returned report and in state/discord.json. Without a bot token it still applies
    the decisions waiting in the inbox (the addon's).

    defer=True (the workflow): decide and apply, but say nothing yet. The replies, card edits, new cards and GitHub
    issue ticks wait in state/discord.json's outbox until `deliver()`, which the workflow runs only after both the
    config change (main) and the inbox state (data) are pushed: nobody is told "Accepted" before it's durable."""
    token = token if token is not None else os.environ.get("DISCORD_BOT_TOKEN", "")
    channel = channel if channel is not None else os.environ.get("DISCORD_CHANNEL_ID", "")
    owner = owner if owner is not None else os.environ.get("DISCORD_OWNER_ID", "")
    if api is None and token:
        api = DiscordAPI(token, dry_run=dry_run)
    talk = bool(api and channel)
    bot = Bot(paths, store, api if talk else None, channel or None, owner or None, site=site, now=now)
    rep: dict[str, Any] = {"discord": talk, "messages": 0, "commands": 0, "decisions": 0, "cards": 0}
    start_cursor = bot.state.get("cursor")
    try:
        _poll(bot, rep, api, channel, owner, dry_run, sync_issues and not defer, defer)
    except Exception as exc:  # a bug must not lose the cards: save what we have, report it
        log.exception("discord poll failed")
        bot.errors.append(f"{type(exc).__name__}: {exc}")
        # ...and must not lose the owner's commands either (F32): read them again next time (uids come from message
        # ids, so a command already in the inbox isn't added twice)
        if start_cursor is not None:
            bot.state["cursor"] = start_cursor
    rep["errors"] = list(bot.errors)
    if not dry_run:
        bot.save()
    return rep


def diagnose_access(api: DiscordAPI) -> str:
    """Why Discord says "Missing Access": the bot isn't in a server yet, or it can't see this channel. (Counts only:
    the run log is public, so no server names.)"""
    try:
        n = len(api.guilds())
    except DiscordError as exc:
        return f"diagnosis: couldn't list the bot's servers ({exc})"
    if n == 0:
        return ("diagnosis: Nixxle isn't in any server yet. Finish the invite: Developer Portal > OAuth2 > URL Generator, "
                "tick 'bot' and the permissions, open the generated link, pick your server, Authorize.")
    return (f"diagnosis: Nixxle is in {n} server(s) but can't see this channel. Either DISCORD_CHANNEL_ID is a channel in "
            "another server, or the channel is private: Edit Channel > Permissions > Add members or roles > Nixxle, "
            "allow View Channel, Send Messages, Read Message History, Add Reactions and Embed Links.")


class AmbiguousFinding(Exception):
    def __init__(self, ids: list[str]):
        super().__init__(", ".join(ids))
        self.ids = ids


NOTES_MAX_AGE_DAYS = 3


def note_chunks(text: str, limit: int = 1900) -> list[str]:
    """A note split into Discord messages at paragraph (then line) breaks, each under the 2,000-character cap."""
    out: list[str] = []
    cur = ""
    for para in text.strip().split("\n\n"):
        pieces = [para] if len(para) <= limit else para.split("\n")
        for piece in pieces:
            while len(piece) > limit:          # one very long line: hard cut
                if cur:
                    out.append(cur)
                    cur = ""
                out.append(piece[:limit])
                piece = piece[limit:]
            sep = "\n\n" if piece is para else "\n"
            if cur and len(cur) + len(sep) + len(piece) > limit:
                out.append(cur)
                cur = piece
            else:
                cur = f"{cur}{sep}{piece}" if cur else piece
    if cur:
        out.append(cur)
    return out


def pending_notes(repo: Path, posted: set[str] | list[str], now: datetime) -> list[tuple[str, str]]:
    """Notes a Claude session left for the owner (docs/notes/YYYY-MM-DD-*.md) that Nixxle hasn't posted yet. Only
    notes from the last few days, so a new install doesn't replay old ones."""
    d = Path(repo) / "docs" / "notes"
    out = []
    for p in sorted(d.glob("*.md")) if d.exists() else []:
        m = re.match(r"(\d{4}-\d{2}-\d{2})", p.name)
        if not m or p.name in set(posted):
            continue
        try:
            age = (now.date() - date.fromisoformat(m.group(1))).days
        except ValueError:
            continue
        if 0 <= age <= NOTES_MAX_AGE_DAYS and p.is_file():
            out.append((p.name, p.read_text(encoding="utf-8", errors="replace")))
    return out


def deliver(paths, store, *, token: str | None = None, channel: str | None = None, owner: str | None = None,
            site: SiteData | None = None, api: DiscordAPI | None = None, now: datetime | None = None,
            sync_issues: bool = True) -> dict:
    """Say what a deferred poll decided (its outbox), now that the decisions are pushed: replies, the summary,
    card outcomes, new cards, and the research-update issue ticks. What can't be sent stays for the next run."""
    token = token if token is not None else os.environ.get("DISCORD_BOT_TOKEN", "")
    channel = channel if channel is not None else os.environ.get("DISCORD_CHANNEL_ID", "")
    owner = owner if owner is not None else os.environ.get("DISCORD_OWNER_ID", "")
    if api is None and token:
        api = DiscordAPI(token)
    talk = bool(api and channel)
    bot = Bot(paths, store, api if talk else None, channel or None, owner or None, site=site, now=now)
    box = bot.state.get("outbox") or {}
    rep: dict[str, Any] = {"replies": 0, "cards": 0, "issues": None}
    decided = list(box.get("decided") or [])
    if decided and sync_issues:
        try:
            rep["issues"] = inbox.sync_research_issues(paths, decided)
            box["decided"] = []
        except Exception as exc:  # best effort: the decisions are already applied, pushed and logged
            log.warning("issue sync failed: %s", type(exc).__name__)
            bot.errors.append(f"issue sync: {type(exc).__name__}")
    if sync_issues:
        try:
            filed = bugs.file_issues(store)
            rep["bugs"] = {k: v for k, v in filed.items() if k != "filed"} | {"filed": len(filed.get("filed") or [])}
            if filed.get("error"):
                bot.errors.append(f"bug issues: {filed['error']}")
            owed = bugs.replies_for(store, filed.get("filed") or [])
            if owed and talk:
                box["replies"] = list(box.get("replies") or []) + [list(x) for x in owed]
        except Exception as exc:  # best effort: the reports stay queued for the next run
            log.warning("bug filing failed: %s", type(exc).__name__)
            bot.errors.append(f"bug issues: {type(exc).__name__}")
    scans = os.environ.get("DISCORD_SCANS_CHANNEL_ID", "")
    acks = [list(x) for x in box.get("scan_acks") or []]
    if talk and scans and acks:
        try:
            while acks:
                api.react(scans, acks[0][0], acks[0][1])
                acks.pop(0)
        except DiscordError as exc:
            bot.errors.append(f"scan reactions: {exc}")
    box["scan_acks"] = acks if (talk and scans) else []
    if talk and not getattr(bot, "locked_out", False):
        replies = [tuple(x) for x in box.get("replies") or [] if isinstance(x, (list, tuple)) and len(x) == 2]
        try:
            # A reply already in the channel isn't said again: when a run answered and then failed to push its state
            # (or was cut off by the timeout), the outbox on the data branch still holds the reply.
            said = answered_in_channel(api, channel, [m for m, _ in replies], bot.state.get("bot_id"))
            if said:
                rep["already_said"] = sum(1 for m, _ in replies if m in said)
                replies = [(m, t) for m, t in replies if m not in said]
            while replies:
                mid, text = replies[0]
                api.send(channel, text, reply_to=mid or None)
                replies.pop(0)
                rep["replies"] += 1
            if box.get("summary"):
                api.send(channel, "**Ledger updated**\n" + "\n".join(box["summary"]))
                box["summary"] = []
            if bot.flush_scan_news(box):
                rep["scan_news"] = 1
            bot.settle_cards(box.get("report") or {})
            box["report"] = {}
            rep["cards"] = bot.post_cards()
            rep["alerts_adopted"] = bot.adopt_alerts()
            posted = list(bot.state.get("notes_posted") or [])
            for name, text in pending_notes(paths.repo, posted, bot.now):
                for chunk in note_chunks(text):
                    api.send(channel, chunk)
                posted.append(name)
                bot.state["notes_posted"] = posted[-50:]
                rep["notes"] = rep.get("notes", 0) + 1
        except DiscordError as exc:
            bot.errors.append(f"replying: {exc}")
        except Exception as exc:  # a bug must not lose what was already said: unsaved, every run would say it again
            log.exception("deliver failed")
            bot.errors.append(f"delivering: {type(exc).__name__}")
        box["replies"] = [list(x) for x in replies]
    elif not talk:
        box["replies"], box["summary"], box["report"], box["scan_news"] = [], [], {}, {}
    if any(box.get(k) for k in ("replies", "summary", "report", "decided", "scan_acks", "scan_news")):
        bot.state["outbox"] = box
    else:
        bot.state.pop("outbox", None)
    rep["errors"] = list(bot.errors)
    bot.save()
    return rep


def answered_in_channel(api: DiscordAPI, channel: str, mids: list, bot_id: str | None) -> set[str]:
    """The message ids among `mids` that Nixxle has already replied to (Discord itself is the record that survives a
    failed push). One or two reads, only when replies are waiting; a failed read answers "none" (a rare repeat beats
    a lost answer)."""
    ids = sorted({str(m) for m in mids if m and str(m).isdigit()}, key=int)
    if not ids or not bot_id:
        return set()
    try:
        msgs = api.messages_after(channel, ids[0], pages=2)
    except DiscordError:
        return set()
    return {str((m.get("message_reference") or {}).get("message_id")) for m in msgs
            if str((m.get("author") or {}).get("id")) == str(bot_id) and isinstance(m.get("message_reference"), dict)} & set(ids)


def _outbox_merge(bot: "Bot", replies: list, summary: list, report: dict, decided: list) -> None:
    box = bot.state.setdefault("outbox", {})
    box["replies"] = list(box.get("replies") or []) + [[m, t] for m, t in replies]
    box["summary"] = (list(box.get("summary") or []) + list(summary))[-30:]
    old = box.get("report") or {}
    box["report"] = {k: list(old.get(k) or []) + list(report.get(k) or []) for k in ("applied", "skipped", "failed")}
    box["decided"] = list(box.get("decided") or []) + list(decided)


def _poll(bot: Bot, rep: dict, api: DiscordAPI | None, channel: str, owner: str, dry_run: bool, sync_issues: bool,
          defer: bool = False) -> None:
    talk = bot.api is not None
    queue: list[tuple[str, str, Any]] = []      # (message id, "text" | "ask" | "decide", payload), in channel order
    decisions: list[dict] = []
    if talk:
        try:
            me = api.me()
            bot_id = str(me.get("id") or bot.state.get("bot_id") or "")
            bot.state["bot_id"] = bot_id
            if not bot.state.get("cursor"):
                last = api.latest(channel, 1)
                bot.state["cursor"] = last[-1]["id"] if last else "0"
                if not bot.state.get("greeted"):
                    api.send(channel, "Nixxle here, your goblin bookkeeper. Ledger's open: type `help` to see what I do. "
                                      f"Tap {YES}/{NO} on my cards to decide.")
                    bot.state["greeted"] = True
                msgs = []
            else:
                msgs = api.messages_after(channel, bot.state["cursor"])
            for m in msgs:                      # _messages() dropped anything without an id or an author
                bot.state["cursor"] = m["id"]
                author = m.get("author") or {}
                if author.get("bot") or str(author.get("id")) == bot_id:
                    continue
                rep["messages"] += 1
                said = bot.alert_reason(m, dry_run)   # a reply to a market alert says why ("no, too small" included)
                if said:
                    rep["reasons"] = rep.get("reasons", 0) + 1
                    queue.append((m["id"], "text", said))
                    continue
                parsed = parse_command(m.get("content", ""), bot_id)
                if not parsed:
                    continue
                rep["commands"] += 1
                cmd, args = parsed
                if cmd == "bug":
                    try:
                        queue.append((m["id"], "text", bot.bug_report(m, dry_run)))
                    except Exception as exc:
                        log.exception("bug report failed")
                        bot.errors.append(f"bug: {type(exc).__name__}: {exc}")
                        queue.append((m["id"], "text", "Something jammed in my gears logging that. Try again later."))
                elif cmd == "ask":
                    # Ask Nixxle (ask.py): owner only, because every question costs real money
                    if not owner or str(author.get("id")) != str(owner):
                        queue.append((m["id"], "text", "Only the boss can ask me free-form questions (each one costs "
                                                       "real coin). `help` lists what anyone can ask."))
                    else:
                        try:
                            from . import ask

                            queue.append((m["id"], "text", ask.handle(bot, command_text(m), dry_run=dry_run)))
                        except Exception as exc:
                            log.exception("ask failed")
                            bot.errors.append(f"ask: {type(exc).__name__}")
                            queue.append((m["id"], "text", "Something jammed in my gears on that one. Logged it."))
                elif cmd not in CHANGING:
                    queue.append((m["id"], "ask", (cmd, args, str(author.get("id") or ""))))
                elif not owner:
                    queue.append((m["id"], "text", "I only take orders from the boss, and I don't know who that is yet. "
                                                   "Set the GitHub secret `DISCORD_OWNER_ID` (Discord: Developer Mode → "
                                                   "right-click your name → Copy User ID)."))
                elif str(author.get("id")) != str(owner):
                    queue.append((m["id"], "text", NOT_BOSS))
                else:
                    try:
                        ds, problems = bot.decisions_for(cmd, args, m)
                    except Exception as exc:
                        log.exception("command %s failed", cmd)
                        ds, problems = [], [f"Something jammed in my gears ({type(exc).__name__}). Logged it."]
                        bot.errors.append(f"{cmd}: {type(exc).__name__}: {exc}")
                    decisions.extend(ds)
                    queue.append((m["id"], "decide", ([d["uid"] for d in ds], problems)))
        except DiscordError as exc:
            bot.errors.append(f"reading messages: {exc}")
            if "50001" in str(exc) or "Missing Access" in str(exc):
                bot.errors.append(diagnose_access(api))
                bot.locked_out = True
        if not getattr(bot, "locked_out", False):
            decisions.extend(bot.reaction_decisions())
            rep["labels"] = bot.alert_labels(dry_run)
        scans = os.environ.get("DISCORD_SCANS_CHANNEL_ID", "")
        if scans and not getattr(bot, "locked_out", False):
            try:
                rep["scans"] = bot.read_scans(scans, dry_run)
            except DiscordError as exc:
                bot.errors.append(f"reading scans: {exc}")

    if decisions and not dry_run:
        inbox.append(bot.store, decisions)
    rep["decisions"] = len(decisions)
    if dry_run:
        report = {"applied": [], "failed": [], "skipped": [], "pending": inbox.pending(bot.store) + decisions}
    else:
        report = inbox.process(bot.paths, bot.store, now=bot.now, sync_issues=sync_issues)
    rep["inbox"] = {k: v for k, v in report.items() if k in ("applied", "failed", "skipped", "issues", "pending")}
    bot.refresh()
    if not talk:
        if defer and not dry_run and report.get("decided"):
            _outbox_merge(bot, [], [], {}, report["decided"])
        return

    by_uid = {r["uid"]: (b, r) for b in ("applied", "skipped", "failed") for r in report.get(b) or []}
    marks = {"applied": YES, "skipped": "▫️", "failed": "⚠️"}
    answered: set[str] = set()
    replies: list[tuple[str, str]] = []
    for mid, kind, payload in queue:
        if kind == "text":
            replies.append((mid, payload))
        elif kind == "ask":
            cmd, args, author = payload
            try:
                replies.append((mid, bot.answer(cmd, args, author)))
            except Exception as exc:
                log.exception("command %s failed", cmd)
                bot.errors.append(f"{cmd}: {type(exc).__name__}: {exc}")
                replies.append((mid, f"Something jammed in my gears ({type(exc).__name__}). Logged it."))
        else:
            uids, problems = payload
            lines = []
            for u in uids:
                if u in by_uid:
                    b, r = by_uid[u]
                    answered.add(u)
                    lines.append(f"{marks[b]} {r['msg']}")
                elif dry_run:
                    lines.append(f"(dry run) would decide {u}")
            lines += [f"⚠️ {p}" for p in problems]
            replies.append((mid, "\n".join(lines) or "Nothing to do."))
    card_uids = {c.get("pending_uid") for c in bot.state["cards"].values() if c.get("pending_uid")}
    others = {k: [r for r in report.get(k) or [] if r["uid"] not in answered and r["uid"] not in card_uids]
              for k in ("applied", "skipped", "failed")}
    lines = inbox.summary_lines(others)
    if defer and not dry_run:
        _outbox_merge(bot, replies, lines, {k: report.get(k) or [] for k in ("applied", "skipped", "failed")},
                      report.get("decided") or [])
        return
    try:
        for mid, text in replies:
            api.send(channel, text, reply_to=mid)
        if lines:
            api.send(channel, "**Ledger updated**\n" + "\n".join(lines))
        bot.settle_cards(report)
        rep["cards"] = bot.post_cards()
        rep["alerts_adopted"] = bot.adopt_alerts()
    except DiscordError as exc:
        bot.errors.append(f"replying: {exc}")
