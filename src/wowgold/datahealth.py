"""Can today's numbers be trusted? One line for the screens he already reads (the Coach tab, the coach page, the
Discord coach card), saying how old each input is and when one is too old or too thin to lean on.

Why (data audit, Dec 15, 2026: docs/notes/data-audit-2026-12-15.md): every input the coach reads can go stale or
thin without a word on the page that shows it.
- **Prices.** Snapshots stop while nothing starts the collector (Dec 13: 3 to 9 am Phoenix, a 9-hour hole, found only
  by a daily study). Discord's health alert says so at the time; the coach's prices and sales counts said nothing.
- **His character save.** The game writes addon data only at logout and /reload, so his skills, bags, gold and level
  are as of his last logout, however recently the file was uploaded. The page said "synced today" from the upload
  time (Dec 14: Enchanting 120 on the page, 150 in game).
- **The addon.** An older copy in game records less (the coach already says "Update Goblin Ledger" in its Character
  section; here it is one short word on the line too).

`build()` reads only what the run already has: the primary house's snapshot times (health.report), the merged
inventory and the repository's addon version. It never raises: an input it cannot read is left off the line.
"""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfo

SAVE_WARN_HOURS = 24.0     # a save older than a day: a day he played is likely missing from it
PRICE_WARN_HOURS = 4.0     # health.STALE_HOURS: two hours before a gap loses its sales
THIN_DAY_MISSED = 4        # a closed market day missing this many hours or more is said (sales and coverage thin)


def _f(v) -> float | None:
    try:
        x = float(v)
    except (TypeError, ValueError):
        return None
    return x if x == x and x > 0 else None


def save_time(inv: dict | None) -> datetime | None:
    """When the game last saved the main character's data: its `savedAt` (the upload's writtenAt, ledger.ingest),
    else the newest upload's writtenAt, else the newest reading in it (gold, XP, a bag). None without a sync."""
    from .character import main_char

    inv = inv if isinstance(inv, dict) else {}
    ch = main_char(inv) or {}
    stamps = [_f(ch.get("savedAt"))]
    if stamps[0] is None:
        stamps = [_f(inv.get("addon_written"))]
    if stamps[0] is None:
        stamps = [_f(ch.get(k)) for k in ("moneyAt", "xpAt", "repsAt", "gearAt")] + [
            _f((ch.get(c) or {}).get("at")) for c in ("bags", "bank") if isinstance(ch.get(c), dict)]
    stamps = [t for t in stamps if t is not None]
    return datetime.fromtimestamp(max(stamps), tz=timezone.utc) if stamps else None


def _ago(h: float) -> str:
    if h < 1:
        return f"{max(1, round(h * 60))} min"
    if h < 48:
        return f"{h:.0f} h"
    return f"{h / 24:.0f} days"


def _when(t: datetime, tz: str) -> str:
    lt = t.astimezone(ZoneInfo(tz))
    return f"{lt.strftime('%b')} {lt.day}, {lt.strftime('%I:%M %p').lstrip('0').lower()}"


def build(store, settings=None, now: datetime | None = None, inv: dict | None = None,
          repo: Path | None = None) -> dict[str, Any]:
    """{"status": "ok" | "warn", "items": [{"key", "ok", "text"}], "line": str, "save_at", "save_age_h"}."""
    now = now or datetime.now(timezone.utc)
    get = settings.get if settings is not None else (lambda k, d=None: d)
    tz = str(get("time.timezone", "America/Phoenix"))
    items: list[dict] = []

    # 1. prices: the newest snapshot of the primary house, and the last closed market day's hours
    try:
        from . import health

        rep = health.report(store, settings, now)
        age = (rep.get("snapshot") or {}).get("primary_age_h")
        warn_h = float(get("alerts.stale_hours", PRICE_WARN_HOURS))
        if age is not None:
            ok = age < warn_h
            items.append({"key": "prices", "ok": ok,
                          "text": f"prices {_ago(age)} old" if ok else
                          f"no new prices for {_ago(age)} (collection stopped: the Status tab says why)"})
        last = next((d for d in rep.get("market_days") or [] if d.get("closed")), None)
        if last:
            got = last["hours"] - last["missed"]
            ok = last["missed"] < THIN_DAY_MISSED and not last["sales_lost"]
            md = datetime.strptime(last["day"], "%Y-%m-%d")
            text = f"market day {md.strftime('%b')} {md.day}: {got} of {last['hours']} hours collected"
            if not ok:
                text += (f", a {last['longest_gap_h']:g}-hour hole: its sales are not counted" if last["sales_lost"]
                         else ": sales counts run thin")
            items.append({"key": "market_day", "ok": ok, "text": text})
    except Exception:  # noqa: BLE001  the line is a nicety: a missing input is left off it
        pass

    # 2. his character save: as old as his last logout or /reload
    if inv is None:
        try:
            inv = store.read_json("ledger/inventory.json", {}) or {}
        except Exception:  # noqa: BLE001
            inv = {}
    saved = save_time(inv)
    save_age = max(0.0, round((now - saved).total_seconds() / 3600, 1)) if saved else None
    if saved is not None:
        warn = float(get("health.save_warn_hours", SAVE_WARN_HOURS))
        ok = save_age < warn
        items.append({"key": "save", "ok": ok,
                      "text": f"character save {_ago(save_age)} old (written at logout or /reload)" if ok else
                      f"character save {_ago(save_age)} old: skills, level, gold and bags are as of "
                      f"{_when(saved, tz)}. If you played since, /reload or log out so the sync picks it up"})
    elif (inv or {}).get("chars") is not None:
        items.append({"key": "save", "ok": False, "text": "no character save synced yet"})

    # 3. the addon in game against the repository's
    try:
        from . import character

        have = (inv or {}).get("addon_version")
        cur = character.addon_version(repo) if repo is not None else None
        if have and cur and character._ver(have) < character._ver(cur):
            items.append({"key": "addon", "ok": False,
                          "text": f"Goblin Ledger {have} in game, {cur} current (it records less until updated)"})
    except Exception:  # noqa: BLE001
        pass

    status = "ok" if all(i["ok"] for i in items) else "warn"
    line = ("Data: " + "; ".join(i["text"] for i in items) + ".") if items else ""
    return {"status": status, "items": items, "line": line,
            "save_at": saved.isoformat(timespec="minutes") if saved else None, "save_age_h": save_age}
