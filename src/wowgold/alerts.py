"""Discord delivery (webhook) with de-duplication.

Secret: DISCORD_WEBHOOK_URL (repo Settings -> Secrets and variables -> Actions). Without it, alerts are
still computed and shown on the dashboard; nothing is sent.
"""

from __future__ import annotations

import logging
import os
import re
import time
from datetime import datetime, timedelta, timezone

import requests

from .money import fmt

log = logging.getLogger(__name__)

# Logs of a public repo's Actions runs are public, and GitHub masks only a secret's exact value: an exception that
# quotes part of the webhook URL (requests puts the path in "Max retries exceeded with url: ...") would leak it.
_REDACT = [
    (re.compile(r"(?:https?://)?(?:[\w-]+\.)*discord(?:app)?\.com/api/(?:v\d+/)?webhooks/[\w/-]+"), "<discord webhook>"),
    (re.compile(r"/api/(?:v\d+/)?webhooks/[\w/-]+"), "/api/webhooks/<redacted>"),
    (re.compile(r"\b(?:ghp|gho|ghs|ghu|ghr|github_pat)_[A-Za-z0-9_]{10,}"), "<github token>"),
    (re.compile(r"\b[MNO][A-Za-z\d_-]{20,}\.[\w-]{5,7}\.[\w-]{25,}"), "<discord token>"),
    (re.compile(r"(?i)\b(bearer|bot|token)\s+[\w.\-]{16,}"), r"\1 <redacted>"),
    (re.compile(r"\b\d{17,20}\b"), "<id>"),          # Discord snowflakes: channel, user and message ids
]


def redact(text: object) -> str:
    """The text with webhook URLs, tokens and Discord ids replaced, safe for a public log or the data branch."""
    out = str(text)
    for rx, rep in _REDACT:
        out = rx.sub(rep, out)
    return out


COLORS = {"vendor_arb": 0x2ECC71, "cap_arb": 0x2ECC71, "crash": 0x3498DB, "spike": 0xE67E22, "supply_drop": 0x9B59B6,
          "supply_surge": 0x95A5A6, "cross_house": 0x1ABC9C, "market_move": 0xE74C3C, "target": 0xF1C40F, "health": 0xE74C3C}


class Discord:
    def __init__(self, store, settings, webhook: str | None = None):
        self.store = store
        self.settings = settings
        self.webhook = webhook if webhook is not None else os.environ.get("DISCORD_WEBHOOK_URL", "")
        self.state = store.read_json("state/alerts_sent.json", {}) or {}
        self.sent_now: list[str] = []
        self.sent_alerts: list[dict] = []

    @property
    def enabled(self) -> bool:
        return bool(self.webhook) and bool(self.settings.get("alerts.discord", True))

    def _fresh(self, key: str, hours: float) -> bool:
        last = self.state.get(key)
        if not last:
            return True
        return datetime.now(timezone.utc) - datetime.fromisoformat(last) >= timedelta(hours=hours)

    def _mark(self, key: str) -> None:
        self.state[key] = datetime.now(timezone.utc).isoformat()
        self.sent_now.append(key)

    def post(self, payload: dict) -> bool:
        if not self.enabled:
            return False
        # Nothing Nixxle posts may ping anyone: item names, issue titles and error texts are not ours to trust.
        payload = {**payload, "allowed_mentions": {"parse": []}}
        for _attempt in range(3):
            try:
                r = requests.post(self.webhook, json=payload, timeout=(10, 20))
            except requests.RequestException as exc:
                log.warning("discord post failed: %s", type(exc).__name__)   # never the text: it quotes the URL
                time.sleep(2)
                continue
            if r.status_code == 429:
                try:
                    wait = float((r.json() or {}).get("retry_after", 2))
                except ValueError:
                    wait = 2.0
                if wait > 30:      # a long block (a ban, a global limit): give up now, the next run tries again
                    log.warning("discord rate limited for %.0fs: not waiting", wait)
                    return False
                time.sleep(max(wait, 0.1))
                continue
            if r.status_code >= 500:   # Discord down for a moment: retry, then let the next run try
                log.warning("discord HTTP %s", r.status_code)
                time.sleep(2)
                continue
            if r.status_code >= 300:
                log.warning("discord HTTP %s: %s", r.status_code, redact(r.text[:200]))
                return False
            return True
        return False

    def anomalies(self, items: list[dict], site_url: str | None = None, day: str | None = None) -> int:
        """The plan's headline alerts, each its own message (so a 👍/👎 belongs to one alert): its footer names it
        (`ref <type>:<item>:<day>`, alert_feedback), and Nixxle puts the three reactions on it. `self.sent_alerts`
        keeps what went out, for the sent log."""
        from .alert_feedback import footer, uid_of

        hours = float(self.settings.get("anomalies.realert_hours", 12))
        cap = int(self.settings.get("alerts.max_per_run", 8))
        day = day or datetime.now(timezone.utc).strftime("%Y-%m-%d")
        todo = []
        for a in items:
            key = f"anom:{a['type']}:{a['item']}"
            urgent = a["severity"] >= 0.5 or a["type"] in ("vendor_arb", "cap_arb") or (a.get("numbers") or {}).get("held")
            if urgent and self._fresh(key, hours):
                todo.append((key, a))
        todo = todo[:cap]
        n = 0
        for key, a in todo:
            check = ("\n_Nixxle is checking: you've turned down this kind of alert. "
                     "👍 if you want these back._") if a.get("probe") else ""
            ev = "".join(f"\n• {x}" for x in a.get("evidence") or [])
            conf = f"\n**Confidence:** {a['confidence']}" if a.get("confidence") else ""
            evidence = f"\n**Evidence:**{ev}{conf}" if ev or conf else ""
            embed = {"title": a["headline"][:250],
                     "description": f"{a['detail']}\n**Do:** {a['action']}{check}{evidence}"[:3900],
                     "color": COLORS.get(a["type"], 0x7F8C8D), "footer": footer(uid_of(a, day)),
                     **({"url": site_url} if site_url else {})}
            if not self.post({"username": "Nixxle", "content": "Market alert", "embeds": [embed]}):
                break      # Discord is down or limiting: the rest wait for the next run
            self._mark(key)
            self.sent_alerts.append(a)
            n += 1
        return n

    def targets_hit(self, sells: list[dict], floor: int = 0) -> int:
        """A wager's target reached: one message per item a day, when selling now makes at least `floor` over what he
        paid (the plan's `gain`; the floor for selling what he holds). Under it the sell line is in the plan only."""
        n = 0
        for s in sells:
            if s.get("kind") != "bet target hit":
                continue
            if floor and s.get("gain") is not None and int(s["gain"]) < floor:
                continue
            key = f"target:{s['item']}"
            if self._fresh(key, 24) and self.post({"username": "Nixxle", "embeds": [{
                    "title": f"Sell target hit: {s['name']}", "color": COLORS["target"],
                    "description": f"{s['why']}\nList ×{s['qty']} at {fmt(s['price'])}."}]}):
                self._mark(key)
                n += 1
        return n

    def daily_brief(self, payload: dict, local_day: str) -> bool:
        key = f"brief:{local_day}"
        if key in self.state:
            return False
        if self.post(payload):
            self._mark(key)
            return True
        return False

    def research_ready(self, title: str, url: str, n_findings: int) -> bool:
        return self.post({"username": "Nixxle", "embeds": [{"title": title, "url": url, "color": 0x5865F2,
                                                              "description": f"{n_findings} findings to review. Tick the ones to incorporate, then close the issue."}]})

    def health(self, message: str, key: str | None = None, hours: float = 12) -> bool:
        """A pipeline problem, at most once per `hours` per kind (pass a stable `key` when the text has numbers)."""
        key = "health:" + (key or message[:40])
        if self._fresh(key, hours) and self.post({"username": "Nixxle", "embeds": [{"title": "Pipeline problem", "description": message[:3900], "color": COLORS["health"]}]}):
            self._mark(key)
            return True
        return False

    def once(self, key: str, title: str, message: str, color: int = COLORS["health"]) -> bool:
        """A message sent at most once per key (an episode: a gap, a failing streak), however many runs see it."""
        if key in self.state:
            return False
        if self.post({"username": "Nixxle", "embeds": [{"title": title[:250], "description": message[:3900], "color": color}]}):
            self._mark(key)
            return True
        return False

    def save(self) -> None:
        cutoff = datetime.now(timezone.utc) - timedelta(days=14)
        self.state = {k: v for k, v in self.state.items() if datetime.fromisoformat(v) >= cutoff}
        self.store.write_json("state/alerts_sent.json", self.state)
