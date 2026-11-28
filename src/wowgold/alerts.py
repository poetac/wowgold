"""Discord delivery (webhook) with de-duplication.

Secret: DISCORD_WEBHOOK_URL (repo Settings -> Secrets and variables -> Actions). Without it, alerts are
still computed and shown on the dashboard; nothing is sent.
"""

from __future__ import annotations

import logging
import os
import time
from datetime import datetime, timedelta, timezone

import requests

from .money import fmt

log = logging.getLogger(__name__)

COLORS = {"vendor_arb": 0x2ECC71, "cap_arb": 0x2ECC71, "crash": 0x3498DB, "spike": 0xE67E22, "supply_drop": 0x9B59B6,
          "supply_surge": 0x95A5A6, "cross_house": 0x1ABC9C, "market_move": 0xE74C3C, "target": 0xF1C40F, "health": 0xE74C3C}


class Discord:
    def __init__(self, store, settings, webhook: str | None = None):
        self.store = store
        self.settings = settings
        self.webhook = webhook if webhook is not None else os.environ.get("DISCORD_WEBHOOK_URL", "")
        self.state = store.read_json("state/alerts_sent.json", {}) or {}
        self.sent_now: list[str] = []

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
        for attempt in range(3):
            try:
                r = requests.post(self.webhook, json=payload, timeout=20)
            except requests.RequestException as exc:
                log.warning("discord post failed: %s", exc)
                time.sleep(2)
                continue
            if r.status_code == 429:
                time.sleep(float(r.json().get("retry_after", 2)))
                continue
            if r.status_code >= 300:
                log.warning("discord HTTP %s: %s", r.status_code, r.text[:200])
                return False
            return True
        return False

    def anomalies(self, items: list[dict], site_url: str | None = None) -> int:
        hours = float(self.settings.get("anomalies.realert_hours", 12))
        cap = int(self.settings.get("alerts.max_per_run", 8))
        todo = []
        for a in items:
            key = f"anom:{a['type']}:{a['item']}"
            urgent = a["severity"] >= 0.5 or a["type"] in ("vendor_arb", "cap_arb") or (a.get("numbers") or {}).get("held")
            if urgent and self._fresh(key, hours):
                todo.append((key, a))
        todo = todo[:cap]
        if not todo:
            return 0
        embeds = []
        for key, a in todo:
            embeds.append({"title": a["headline"][:250], "description": f"{a['detail']}\n**Do:** {a['action']}"[:3900],
                           "color": COLORS.get(a["type"], 0x7F8C8D), **({"url": site_url} if site_url else {})})
        ok = True
        for i in range(0, len(embeds), 10):
            ok = self.post({"username": "WowGold", "content": "Market alert" if i == 0 else None, "embeds": embeds[i:i + 10]}) and ok
        if ok:
            for key, _ in todo:
                self._mark(key)
        return len(todo) if ok else 0

    def targets_hit(self, sells: list[dict]) -> int:
        n = 0
        for s in sells:
            if s.get("kind") != "bet target hit":
                continue
            key = f"target:{s['item']}"
            if self._fresh(key, 24) and self.post({"username": "WowGold", "embeds": [{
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
        return self.post({"username": "WowGold", "embeds": [{"title": title, "url": url, "color": 0x5865F2,
                                                              "description": f"{n_findings} findings to review. Tick the ones to incorporate, then close the issue."}]})

    def health(self, message: str, key: str | None = None, hours: float = 12) -> bool:
        """A pipeline problem, at most once per `hours` per kind (pass a stable `key` when the text has numbers)."""
        key = "health:" + (key or message[:40])
        if self._fresh(key, hours) and self.post({"username": "WowGold", "embeds": [{"title": "Pipeline problem", "description": message[:3900], "color": COLORS["health"]}]}):
            self._mark(key)
            return True
        return False

    def save(self) -> None:
        cutoff = datetime.now(timezone.utc) - timedelta(days=14)
        self.state = {k: v for k, v in self.state.items() if datetime.fromisoformat(v) >= cutoff}
        self.store.write_json("state/alerts_sent.json", self.state)
