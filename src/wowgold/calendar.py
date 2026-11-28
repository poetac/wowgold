"""Event calendar: dated content events plus recurring ones (weekly reset, Darkmoon Faire)."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

from .config import load_yaml

WEEKDAYS = ["monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday"]


def _dt(v) -> datetime | None:
    if v is None:
        return None
    if isinstance(v, datetime):
        return v if v.tzinfo else v.replace(tzinfo=timezone.utc)
    if isinstance(v, date):
        return datetime(v.year, v.month, v.day, tzinfo=timezone.utc)
    s = str(v).replace("Z", "+00:00")
    d = datetime.fromisoformat(s)
    return d if d.tzinfo else d.replace(tzinfo=timezone.utc)


@dataclass
class Event:
    id: str
    name: str
    type: str
    start: datetime
    end: datetime | None = None
    confidence: str = "estimated"
    emphasis: dict = field(default_factory=dict)
    also_types: list = field(default_factory=list)
    window_days: int = 0
    tier: int | None = None
    notes: str = ""
    source: str = ""
    recurring: bool = False
    short: str = ""

    def to_dict(self) -> dict:
        return {
            "id": self.id, "name": self.name, "type": self.type, "start": self.start.isoformat(),
            "end": self.end.isoformat() if self.end else None, "confidence": self.confidence,
            "emphasis": self.emphasis, "window_days": self.window_days, "notes": self.notes,
            "source": self.source, "recurring": self.recurring, "short": self.short,
        }


@dataclass
class Calendar:
    events: list[Event]
    recurring: list[dict]

    @classmethod
    def load(cls, path: Path) -> "Calendar":
        raw = load_yaml(path, {}) or {}
        evs = []
        for e in raw.get("events", []) or []:
            evs.append(Event(
                id=e["id"], name=e.get("name", e["id"]), type=e.get("type", "other"), start=_dt(e["start"]),
                end=_dt(e.get("end")), confidence=e.get("confidence", "estimated"), emphasis=e.get("emphasis") or {},
                also_types=e.get("also_types") or [], window_days=int(e.get("window_days", 0) or 0), tier=e.get("tier"),
                notes=(e.get("notes") or "").strip(), source=e.get("source", ""), short=e.get("short", ""),
            ))
        return cls(sorted(evs, key=lambda x: x.start), raw.get("recurring", []) or [])

    def occurrences(self, start: datetime, end: datetime, include_recurring: bool = True) -> list[Event]:
        out = [e for e in self.events if e.start <= end and (e.end or e.start) >= start]
        if include_recurring:
            for r in self.recurring:
                out.extend(self._expand(r, start, end))
        return sorted(out, key=lambda x: x.start)

    def upcoming(self, now: datetime, days: int = 60, include_recurring: bool = False) -> list[Event]:
        return [e for e in self.occurrences(now - timedelta(days=1), now + timedelta(days=days), include_recurring)
                if (e.end or e.start) >= now]

    def _expand(self, r: dict, start: datetime, end: datetime) -> list[Event]:
        out: list[Event] = []
        t = r.get("type", "other")
        if t == "weekly_reset":
            wd = WEEKDAYS.index(r.get("weekday", "tuesday"))
            hour = int(r.get("utc_hour", 15))
            d = start.date()
            while datetime(d.year, d.month, d.day, tzinfo=timezone.utc) <= end:
                if d.weekday() == wd:
                    s = datetime(d.year, d.month, d.day, hour, tzinfo=timezone.utc)
                    if start <= s <= end:
                        out.append(Event(f"{r['id']}-{d.isoformat()}", r.get("name", "Weekly reset"), t, s,
                                         confidence=r.get("confidence", "estimated"), recurring=True))
                d += timedelta(days=1)
        elif t == "darkmoon_faire":
            y, m = start.year, start.month
            while datetime(y, m, 1, tzinfo=timezone.utc) <= end:
                first = date(y, m, 1)
                if r.get("rule") == "monday_after_first_saturday":
                    # Forever's client calendar (Holidays rows 263/264): the Monday after the month's first
                    # Saturday. Differs from the Friday rule only in months that start on a Saturday (May 2027: 3rd)
                    saturday = first + timedelta(days=(5 - first.weekday()) % 7)
                    monday = saturday + timedelta(days=2)
                elif r.get("rule") == "monday_after_first_friday":
                    # Forever's schedule (it ran Nov 9-16): the Monday after the month's first Friday
                    friday = first + timedelta(days=(4 - first.weekday()) % 7)
                    monday = friday + timedelta(days=3)
                else:   # the old Classic guess: the month's first Monday
                    monday = first + timedelta(days=(0 - first.weekday()) % 7)
                s = datetime(monday.year, monday.month, monday.day, int(r.get("utc_hour", 10)), tzinfo=timezone.utc)
                e = s + timedelta(days=int(r.get("days", 7)))
                if e >= start and s <= end:
                    out.append(Event(f"{r['id']}-{y}-{m:02d}", r.get("name", "Darkmoon Faire"), t, s, e,
                                     confidence=r.get("confidence", "unconfirmed"), recurring=True))
                m += 1
                if m > 12:
                    y, m = y + 1, 1
        return out
