"""The Hardcore watch: notice the hour the Hardcore auction houses open, and collect them from that hour.

Blizzard serves only a house's current snapshot, so a new economy's first days can never be fetched later. The
Hardcore ruleset has no date yet (config/calendar.yaml `hardcore-launch`): the collector looks for itself.

  * `game.houses.watch` lists the houses that are not open yet (Hardcore: 115 Horde, 112 Alliance, 118 Blackwater).
  * `watch()` runs at the end of a collection, after every other house is fetched and its state is written. Once per
    snapshot hour (`game.houses.watch_every_hours`) it asks each closed house for its two halves: two requests a
    house, one attempt each, a few hundred bytes while nothing is listed. The runs in between ask nothing.
  * A house opens when one snapshot shows `game.houses.watch_min_auctions` (100) auctions or more. Fewer is written
    down and nothing else happens, however long it lasts: a test listing or a glitch is not a market, and a real
    opening passes 100 within its first hours (the smallest house collected lists over 17,000 auctions a half). Once
    one house has opened the others follow at their first auction: the ruleset is live, and the Blackwater book may
    stay thin for days.
  * An opened house is in `state/hardcore.json`. From that same run it goes through collect.collect_house like every
    other compact house, starting with the snapshot the look already holds. `activate()` reads the file at the start
    of every later run, so nobody edits settings.yaml.
  * The health check tells the owner once (`announcement`, sent by health.notify), and the next research update
    proposes the observed date for the calendar (`find_launch`; the owner decides).

An opened house is collected, archived and kept like the others and is read by no analysis: Settings.all_houses and
hourly_houses, which the cross-house prices, the forecast and the Arena pool, never hold a watch house.
"""

from __future__ import annotations

import json
import logging
import math
import time
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

from .config import HOUSE_NAMES

log = logging.getLogger(__name__)

STATE = "state/hardcore.json"
REPORT = "state/collect_report.json"   # its `watch` entry is the last look, carried from run to run
EVENT_ID = "hardcore-launch"           # the calendar event the finding sets
MIN_AUCTIONS = 100       # the bar when settings.yaml gives none
SEEN_KEEP = 48           # looks that saw something, kept per house until it opens
LOOK_SECONDS = 30.0      # a look that has taken this long asks no further house (the next look does)
LOOK_MARGIN_S = 60.0     # no look when less than this is left of the run's time for Blizzard calls
ANNOUNCE_DAYS = 7        # the opening is put to Discord for this many days (alerts_sent.json keeps a key 14)


def _ts(v) -> datetime | None:
    try:
        t = datetime.fromisoformat(str(v).replace("Z", "+00:00"))
    except (TypeError, ValueError):
        return None
    return t.astimezone(timezone.utc) if t.tzinfo else t.replace(tzinfo=timezone.utc)


def _number(settings, key: str, default: float) -> float:
    """A watch setting, 1 or more. A slip in settings.yaml (a word, a zero) falls back to the default here, so it
    cannot switch the looks off; `wowgold config check` names it."""
    raw = settings.get(key, default)
    try:
        v = float(raw)
    except (TypeError, ValueError):
        return default
    return v if math.isfinite(v) and v >= 1 and not isinstance(raw, bool) else default


def load(store) -> dict:
    """state/hardcore.json: {houses: {id: {first_seen, opened, n_items, n_comm, seen, blips}}, opened, first_seen, bar}.
    The file does not exist until a watch house shows an auction."""
    st = store.read_json(STATE, {}) or {}
    if not isinstance(st.get("houses"), dict):
        st["houses"] = {}
    return st


def opened_houses(state: dict) -> list[int]:
    return sorted(int(h) for h, v in (state.get("houses") or {}).items()
                  if str(h).isdigit() and isinstance(v, dict) and v.get("opened"))


def activate(settings, store) -> list[int]:
    """The houses that opened in an earlier run become part of this one (Settings.launch_houses). Every run calls it
    at its start (pipeline.load_context, collect.run_collection, restore.refill), so it never raises: a file it
    cannot read costs the Hardcore houses that run, never the run."""
    try:
        settings.opened = opened_houses(load(store))
    except Exception as exc:  # noqa: BLE001
        log.warning("%s not read: %s", STATE, type(exc).__name__)
        settings.opened = []
    return settings.launch_houses


# ----------------------------------------------------------------------------------------------- the look
def _reference(settings, lm_state: dict, now: datetime) -> datetime:
    """The newest snapshot the collector has of the houses it analyses: a look belongs to a snapshot hour."""
    stamps = [_ts(v.get("ts")) for h, v in (lm_state or {}).items()
              if isinstance(v, dict) and str(h).isdigit() and int(h) in settings.all_houses]
    stamps = [t for t in stamps if t and t <= now]
    return max(stamps) if stamps else now


def _due(settings, last: dict | None, ref: datetime) -> bool:
    """At most one look per snapshot hour: none until the newest snapshot is `watch_every_hours` (less half an hour:
    snapshots are not exactly an hour apart) newer than the one the last look followed."""
    before = _ts((last or {}).get("snapshot"))
    if before is None:
        return True
    every = _number(settings, "game.houses.watch_every_hours", 1.0)
    return ref - before >= timedelta(hours=every) - timedelta(minutes=30)


def watch(client, store, settings, lm_state: dict, results: list[dict], collect, now: datetime) -> dict | None:
    """One look at the watch houses that are not open yet, at the end of a collection run (collect.run_collection).
    `collect(house, fetched)` is the run's own guarded collect_house call; a house that opens is collected with it
    and its result appended to `results`. Returns the report's `watch` entry: the last look and what each house
    answered (None when the watch is off or every house is open)."""
    from .blizzard import BudgetExceeded
    from .collect import _count, snapshot_time

    pending = [h for h in settings.watch_houses if h not in settings.opened]
    if not pending:
        return None
    last = (store.read_json(REPORT, {}) or {}).get("watch")
    last = {k: v for k, v in last.items() if k != "opened"} if isinstance(last, dict) else None
    ref = _reference(settings, lm_state, now)
    deadline = getattr(client, "deadline", None)
    if not _due(settings, last, ref) or (deadline is not None and deadline - time.monotonic() < LOOK_MARGIN_S):
        return last            # no look this run: the last one stays in the report

    entry: dict = {"looked": now.isoformat(timespec="seconds"), "snapshot": ref.isoformat(timespec="seconds"), "houses": {}}
    answers: dict[int, tuple] = {}
    # a look cut short (slow answers, the run's time) is not repeated before the next snapshot hour, and the next one
    # starts with the house it did not reach: one slow house cannot keep the others from ever being looked at
    start = (last or {}).get("next")
    if start in pending:
        pending = pending[pending.index(start):] + pending[:pending.index(start)]
    started = time.monotonic()
    for house in pending:
        if time.monotonic() - started > LOOK_SECONDS:
            entry.update(stopped="slow answers", next=house)
            break
        try:
            r_items = client.auctions(settings.ruleset_id, house, retries=1)
            r_comm = client.commodities(settings.ruleset_id, house, retries=1)
        except BudgetExceeded:
            entry.update(stopped="time budget", next=house)
            break
        except Exception as exc:  # noqa: BLE001  a house that is not open may answer anything: never the run's problem
            entry["houses"][str(house)] = {"error": f"{type(exc).__name__}: {str(exc)[:120]}"}
            continue
        n_items, n_comm = _count(r_items), _count(r_comm)     # None: that half answered 404
        entry["houses"][str(house)] = {"n_items": n_items, "n_comm": n_comm}
        answers[house] = (r_items, r_comm, n_items, n_comm)

    state = load(store)
    houses = state["houses"]
    bar = int(_number(settings, "game.houses.watch_min_auctions", MIN_AUCTIONS))
    changed, sightings = False, {}
    for house, (r_items, r_comm, n_items, n_comm) in answers.items():
        hs = houses.get(str(house))
        hs = hs if isinstance(hs, dict) else {}
        n = (n_items or 0) + (n_comm or 0)
        if n <= 0:
            if hs.get("first_seen"):      # what was listed is gone again: it was a blip, and the count starts over
                del hs["first_seen"]
                hs["blips"] = int(hs.get("blips") or 0) + 1
                houses[str(house)] = hs
                changed = True
            continue
        snap = snapshot_time(r_items, r_comm, now)
        line = [snap.strftime("%Y-%m-%dT%H:%MZ"), n_items, n_comm]
        seen = [x for x in hs.get("seen") or [] if isinstance(x, list) and x]
        if not seen or seen[-1] != line:          # one line per snapshot, however many looks meet it
            hs["seen"] = (seen + [line])[-SEEN_KEEP:]
            changed = True
        if not _ts(hs.get("first_seen")):
            hs["first_seen"] = snap.isoformat()
            changed = True
        houses[str(house)] = hs
        sightings[house] = (snap, n >= bar)       # a market: enough auctions in one snapshot
    # once one house is a market the ruleset is live, and every house with an auction opens
    live = bool(opened_houses(state)) or any(market for _, market in sightings.values())
    opening = list(sightings) if live else []
    for house in opening:
        houses[str(house)].update(opened=sightings[house][0].isoformat(), n_items=answers[house][2],
                                  n_comm=answers[house][3])
        changed = True
    if opening:
        stamps = lambda key: [t for t in (_ts(houses[str(h)].get(key)) for h in opening) if t]   # noqa: E731
        state.setdefault("opened", min(stamps("opened")).isoformat())
        state.setdefault("first_seen", min(stamps("first_seen")).isoformat())
        state["bar"] = bar
    if changed:
        store.write_json(STATE, state)    # before any row is written: from here on every run collects these houses
    if opening:
        settings.opened = opened_houses(state)
        for house in opening:
            log.warning("house %s (%s) has opened: collected from this run on", house, HOUSE_NAMES.get(house, "?"))
            results.append(collect(house, answers[house][:2]))
        entry["opened"] = opening
    return entry


# ----------------------------------------------------------------------------------- what the owner is told
def status(store, settings=None, now: datetime | None = None) -> dict | None:
    """The watch as the health check reports it (None: off, and nothing was ever seen)."""
    now = now or datetime.now(timezone.utc)
    state = load(store)
    houses = state["houses"]
    watching = getattr(settings, "watch_houses", None)
    if watching is None:      # a bare report, no settings given: go by the file
        watching = [int(h) for h in houses if str(h).isdigit()]
    if not watching and not houses:
        return None
    last = (store.read_json(REPORT, {}) or {}).get("watch")
    # a house taken off the watch list is not collected any more, whatever the file says
    opened = {str(h): houses[str(h)]["opened"] for h in opened_houses(state) if h in watching}
    first = _ts(state.get("opened"))
    bar = state.get("bar") or (int(_number(settings, "game.houses.watch_min_auctions", MIN_AUCTIONS))
                               if settings is not None else MIN_AUCTIONS)
    return {
        "open": opened,
        "closed": [h for h in watching if str(h) not in opened],
        "opened": state.get("opened") if opened else None,
        "first_seen": state.get("first_seen") if opened else None,
        "last_look": last.get("looked") if isinstance(last, dict) else None,
        # a house that shows auctions under the bar: its last look as [snapshot, item auctions, commodities]
        "seen": {h: v["seen"][-1] for h, v in sorted(houses.items())
                 if isinstance(v, dict) and v.get("first_seen") and not v.get("opened") and _line(v.get("seen"))},
        "bar": bar,
        "announce": bool(opened and first and now - first < timedelta(days=ANNOUNCE_DAYS)),
    }


def _line(seen) -> bool:
    """Whether a house's `seen` list ends in a whole line: [snapshot, item auctions, commodities]."""
    return isinstance(seen, list) and bool(seen) and isinstance(seen[-1], list) and len(seen[-1]) == 3


def _names(houses) -> str:
    parts = [f"{HOUSE_NAMES.get(int(h), 'House').replace(' Hardcore', '')} ({int(h)})" for h in houses]
    return " and ".join(filter(None, [", ".join(parts[:-1]), parts[-1]])) if parts else "no house"


def text(st: dict) -> str:
    """One line for the health report."""
    if st["open"]:
        line = f"Hardcore: {_names(st['open'])} collected since {st['opened']}"
        return line + (f"; not open yet: {_names(st['closed'])}" if st["closed"] else "")
    if not st["closed"]:
        return "Hardcore watch: off (game.houses.watch is empty)"
    line = f"Hardcore watch: {_names(st['closed'])} not open (last look {st['last_look'] or '-'})"
    for h, (snap, n_items, n_comm) in st["seen"].items():
        line += f"; house {h} showed {(n_items or 0) + (n_comm or 0)} auctions at {snap}, under the bar of {st['bar']}"
    return line


def announcement(st: dict, tz: str = "America/Phoenix") -> tuple[str, str, str] | None:
    """(key, title, message) of the one Discord message about the opening, or None when there is nothing to say.
    The key is the opening itself, so the message is sent once however many checks see it (health.notify)."""
    opened = _ts(st.get("opened"))
    if not st.get("announce") or opened is None or not st.get("open"):
        return None
    local = opened.astimezone(ZoneInfo(tz)).strftime("%I:%M %p").lstrip("0").lower()
    n = len(st["open"])
    msg = (f"The Hardcore auction houses have opened. {_names(st['open'])} {'is' if n == 1 else 'are'} being collected "
           f"every hour from {opened:%H:%M} UTC on {opened:%b} {opened.day} ({local} your time).")
    first = _ts(st.get("first_seen"))
    if first and first < opened:
        msg += f" The first auctions were seen at {first:%H:%M} UTC on {first:%b} {first.day}."
    if st.get("closed"):
        msg += (f" {_names(st['closed'])} {'has' if len(st['closed']) == 1 else 'have'} no auctions yet and will "
                "start with the first one.")
    msg += (" They are a separate economy: your plan and the forecast do not read them."
            " The next research update will ask you to put this date on the calendar.")
    return f"watch:hardcore_open:{st['opened']}", "Hardcore has opened", msg


# --------------------------------------------------------------------------------------- the research finding
def _turned_down(decisions_path, patch: list[dict]) -> bool:
    """Whether the owner already said no to this very change (research/decisions.jsonl): it is not asked again."""
    if decisions_path is None or not decisions_path.exists():
        return False
    want = json.dumps(patch, sort_keys=True, default=str)
    for line in decisions_path.read_text(encoding="utf-8").splitlines():
        try:
            rec = json.loads(line)
        except json.JSONDecodeError:
            continue
        if isinstance(rec, dict) and rec.get("status") == "ignored" and \
                json.dumps(rec.get("patch") or [], sort_keys=True, default=str) == want:
            return True
    return False


def find_launch(ctx: dict) -> list[dict]:
    """After an opening: one finding that sets the calendar's `hardcore-launch` to the hour the first auctions were
    seen, confirmed. Nothing while the calendar already says so, and nothing once the owner has turned it down.
    It keeps no memory of its own: the calendar and the decision log are the memory."""
    state = load(ctx["store"])
    first = _ts(state.get("first_seen")) or _ts(state.get("opened"))
    opened = _ts(state.get("opened"))
    if first is None or opened is None:
        return []
    start = first.astimezone(timezone.utc).replace(minute=0, second=0, microsecond=0)
    value = start.strftime("%Y-%m-%dT%H:%M:%SZ")
    cal = ctx.get("calendar")
    ev = next((e for e in (cal.events if cal is not None else []) if e.id == EVENT_ID), None)
    if ev is None:
        patch = [{"op": "calendar_add", "event": {
            "id": EVENT_ID, "name": "Hardcore ruleset launches", "short": "the Hardcore launch", "type": "hardcore_launch",
            "start": value, "confidence": "confirmed"}}]
        was = "The calendar has no Hardcore launch."
    else:
        patch = []
        if ev.start != start:
            patch.append({"op": "calendar_set", "id": EVENT_ID, "field": "start", "value": value})
        if ev.confidence != "confirmed":
            patch.append({"op": "calendar_set", "id": EVENT_ID, "field": "confidence", "value": "confirmed"})
        if ev.window_days:
            patch.append({"op": "calendar_set", "id": EVENT_ID, "field": "window_days", "value": 0})
        was = (f"The calendar has the launch on {ev.start:%b} {ev.start.day}, {ev.start.year}"
               + (f", give or take {ev.window_days} days" if ev.window_days else "") + f" ({ev.confidence}).")
    paths = ctx.get("paths")
    if not patch or _turned_down(paths.research / "decisions.jsonl" if paths is not None else None, patch):
        return []
    houses = {h: {k: v.get(k) for k in ("first_seen", "opened", "n_items", "n_comm")}
              for h, v in sorted(state["houses"].items()) if isinstance(v, dict) and v.get("opened")}
    return [{
        "type": "hardcore_launch",
        "title": f"Hardcore opened on {start:%b} {start.day}: put the date on the calendar",
        "summary": (f"The collector first saw auctions on the Hardcore houses at {first:%Y-%m-%d %H:%M} UTC and has "
                    f"collected them every hour since {opened:%Y-%m-%d %H:%M} UTC. They opened before that first "
                    "look: within the hour if the collector was running, earlier if it was not. "
                    f"{was} Accepting sets it to {start:%b} {start.day}, {start.year} at {start:%H:%M} UTC, "
                    "confirmed, so the forecast's Hardcore effect on leveling goods counts from the real day."),
        "evidence": {"event": EVENT_ID, "first_seen": state.get("first_seen"), "opened": state.get("opened"),
                     "bar": state.get("bar"), "houses": houses},
        "patch": patch, "confidence": 0.9, "impact": "medium", "status": "pending",
    }]
