"""Thumbs on market alerts (owner, Dec 4-5, 2026): 👍 worth it, 👎 not worth it, 🕒 good but no time.

Each market alert is its own Discord message whose footer names it (`ref <type>:<item>:<market day>`). Nixxle adopts
it as a card, puts the three reactions on it, and logs the owner's taps as labels (learn/alerts/feedback.jsonl, one
row each time his set of reactions on an alert changes). A reply to an alert is a reason ("too small", "I don't own
that"). A label is never a decision: it goes nowhere near the inbox or the config.

The labels train one thing, and only downwards (`gate`): a per-type usefulness score, Beta(prior) updated by his taps
with a 30-day half-life. A type he keeps turning down (at least `min_down` 👎 on `min_days` different market days,
and P(usefulness < 0.35) >= `demote_p`) is demoted: its alerts stay quiet lines on the dashboard, except one in four,
sent as a check ("👍 if you want these back"), so a demoted type can earn its way back (restored under `restore_p`).
A 👎 also mutes that item's alerts of that type for `mute_hours`. The gate never adds an alert, never lowers a floor
and never touches bets or prices; floors move only by a research finding he accepts (rule 5). Ignoring an alert is
not a 👎: no tap, no label.

Also here: the sent-alert log (learn/alerts/sent/<YYYY-MM>.jsonl: what each alert said and was worth when sent, so a
label stays readable after the code changes) and the 30-day summary the dashboard, the plan and `status` show.
"""

from __future__ import annotations

import hashlib
import math
import re
from datetime import datetime, timedelta, timezone

UP, DOWN, CLOCK = "\U0001F44D", "\U0001F44E", "\U0001F552"     # 👍 👎 🕒
EMOJIS = (UP, DOWN, CLOCK)
FEEDBACK = "learn/alerts/feedback.jsonl"
SENT_DIR = "learn/alerts/sent"
GATE_STATE = "state/alert_gate.json"
GATE_LOG = "learn/alerts/gate.jsonl"
WATCH_DAYS = 14             # taps on an alert older than this aren't read (its label is what it was by then)
REF = re.compile(r"\bref ([a-z_]+:\d+:\d{4}-\d{2}-\d{2})\b")
LEGEND = f"{UP} worth it · {DOWN} not worth it · {CLOCK} good, no time · reply to say why"
DEFAULTS = {"enabled": True, "prior": [3, 2], "low": 0.35, "demote_p": 0.65, "restore_p": 0.40, "min_down": 4,
            "min_days": 3, "probe": 0.25, "mute_hours": 72, "half_life_days": 30}
# a reply's words -> a reason code (the first that matches); anything else is "other"
REASONS = (
    ("not_held", ("don't have", "dont have", "do not have", "don't own", "dont own", "not mine", "don't hold",
                  "dont hold", "soulbound", "bound", "equipped", "wearing", "i use", "need it")),
    ("too_small", ("small", "tiny", "cheap", "little", "not worth", "only ", "pennies", "silver")),
    ("too_far", ("far", "travel", "fly", "flight", "trip", "booty bay", "gadgetzan")),
    ("stale", ("gone", "late", "sold out", "already", "too slow", "missed")),
    ("wrong_item", ("never", "don't care", "dont care", "wrong", "irrelevant", "noise", "useless")),
)


def settings_of(settings) -> dict:
    raw = settings.get("alerts.feedback", None) if settings is not None else None
    cfg = dict(DEFAULTS)
    if isinstance(raw, dict):
        cfg.update({k: v for k, v in raw.items() if k in DEFAULTS})
    return cfg


# ------------------------------------------------------------------------------- naming an alert
def uid_of(a: dict, day: str) -> str:
    """The alert's name: its type, item and market day (the anomaly id), the same one the footer carries."""
    aid = str(a.get("id") or "")
    if parse_uid(aid):
        return aid
    return f"{a.get('type') or 'alert'}:{int(a.get('item') or 0)}:{day}"


def parse_uid(uid: str) -> tuple[str, int, str] | None:
    m = re.fullmatch(r"([a-z_]+):(\d+):(\d{4}-\d{2}-\d{2})", str(uid or ""))
    return (m.group(1), int(m.group(2)), m.group(3)) if m else None


def footer(uid: str) -> dict:
    return {"text": f"{LEGEND} · ref {uid}"}


def ref_of(msg: dict) -> str | None:
    """The alert a Discord message is (its embed footer's `ref`), or None for any other message."""
    for e in (msg or {}).get("embeds") or []:
        m = REF.search(str(((e or {}).get("footer") or {}).get("text") or ""))
        if m:
            return m.group(1)
    return None


def is_probe(uid: str, share: float) -> bool:
    """Whether a demoted type's alert still goes out as a check: one in 1/share, fixed by its name (not random, so
    every run agrees)."""
    if share <= 0:
        return False
    h = int(hashlib.sha1(uid.encode()).hexdigest()[:8], 16)
    return (h % 10_000) < share * 10_000


def reason_code(text: str) -> str:
    t = f" {str(text or '').lower()} "
    for code, words in REASONS:
        if any(w in t for w in words):
            return code
    return "other"


# ------------------------------------------------------------------------------- labels
def labels(store) -> dict[str, dict]:
    """The latest tap state per alert ({uid: {up, down, clock, seen_at, reason?}}): reason rows add to the state."""
    out: dict[str, dict] = {}
    for r in store.read_jsonl(FEEDBACK):
        uid = str(r.get("uid") or "")
        if not parse_uid(uid):
            continue
        cur = out.setdefault(uid, {"up": False, "down": False, "clock": False})
        if "reason" in r:
            cur["reason"] = r["reason"]
            continue
        cur.update(up=bool(r.get("up")), down=bool(r.get("down")), clock=bool(r.get("clock")),
                   seen_at=r.get("seen_at") or r.get("at"))
    return out


def verdict(lab: dict) -> int | None:
    """1 useful (👍, or 🕒: right alert, wrong moment), 0 not (👎), None no label or both ways."""
    good = bool(lab.get("up") or lab.get("clock"))
    bad = bool(lab.get("down"))
    if good == bad:
        return None
    return 1 if good else 0


def beta_below(a: float, b: float, x: float, n: int = 4000) -> float:
    """P(p < x) for p ~ Beta(a, b), by the midpoint rule (a, b may be fractional: labels fade with age)."""
    a, b = max(a, 1e-6), max(b, 1e-6)
    lg = math.lgamma(a + b) - math.lgamma(a) - math.lgamma(b)
    tot = below = 0.0
    for i in range(n):
        p = (i + 0.5) / n
        d = math.exp(lg + (a - 1) * math.log(p) + (b - 1) * math.log1p(-p))
        tot += d
        if p < x:
            below += d
    return below / tot if tot else 0.0


def _when(s) -> datetime | None:
    try:
        t = datetime.fromisoformat(str(s).replace("Z", "+00:00"))
    except (TypeError, ValueError):
        return None
    return t if t.tzinfo else t.replace(tzinfo=timezone.utc)


def gate(store, settings, now: datetime, save: bool = True) -> dict:
    """Per alert type: the labels, the usefulness score and whether it is demoted; plus the muted (type, item) pairs.
    The demoted/open state has hysteresis (state/alert_gate.json); every change is logged (learn/alerts/gate.jsonl)."""
    cfg = settings_of(settings)
    out: dict = {"enabled": bool(cfg["enabled"]), "types": {}, "demoted": [], "muted": [], "probe": float(cfg["probe"])}
    if not out["enabled"]:
        return out
    a0, b0 = (float(x) for x in (list(cfg["prior"]) + [3, 2])[:2])
    half = float(cfg["half_life_days"]) or 30.0
    labs = labels(store)
    per: dict[str, dict] = {}
    mute_cut = now - timedelta(hours=float(cfg["mute_hours"]))
    muted = set()
    for uid, lab in labs.items():
        t, item, day = parse_uid(uid)
        v = verdict(lab)
        if v is None:
            continue
        seen = _when(lab.get("seen_at")) or _when(f"{day}T10:00:00+00:00") or now
        w = 0.5 ** (max(0.0, (now - seen).total_seconds() / 86400) / half)
        c = per.setdefault(t, {"up": 0.0, "down": 0.0, "n_up": 0, "n_down": 0, "down_days": set()})
        if v:
            c["up"] += w
            c["n_up"] += 1
        else:
            c["down"] += w
            c["n_down"] += 1
            c["down_days"].add(day)
            if seen >= mute_cut:
                muted.add((t, item))
    old = (store.read_json(GATE_STATE, {}) or {}) if store is not None else {}
    states = dict(old.get("types") or {})
    changes = []
    for t, c in sorted(per.items()):
        a, b = a0 + c["up"], b0 + c["down"]
        p_low = beta_below(a, b, float(cfg["low"]))
        was = (states.get(t) or {}).get("state", "open")
        state = was
        if was != "demoted" and p_low >= float(cfg["demote_p"]) and c["n_down"] >= int(cfg["min_down"]) \
                and len(c["down_days"]) >= int(cfg["min_days"]):
            state = "demoted"
        elif was == "demoted" and p_low < float(cfg["restore_p"]):
            state = "open"
        if state != was:
            changes.append({"at": now.isoformat(timespec="seconds"), "type": t, "from": was, "to": state,
                            "up": c["n_up"], "down": c["n_down"], "p_low": round(p_low, 3)})
            states[t] = {"state": state, "since": now.isoformat(timespec="seconds")}
        out["types"][t] = {"up": c["n_up"], "down": c["n_down"], "useful": round(a / (a + b), 2),
                           "p_low": round(p_low, 3), "state": state}
    out["demoted"] = sorted(t for t, s in states.items() if (s or {}).get("state") == "demoted")
    out["muted"] = sorted([t, i] for t, i in muted)
    if save and store is not None and changes:
        store.append_jsonl(GATE_LOG, changes)
        store.write_json(GATE_STATE, {"types": states})
    out["changes"] = changes
    return out


def apply(loud: list[dict], quiet: list[dict], g: dict, day: str) -> tuple[list[dict], list[dict]]:
    """Move a demoted type's headline alerts (but its probes) and muted items to the quiet lines. Suppress only."""
    if not g or not g.get("enabled"):
        return loud, quiet
    demoted = set(g.get("demoted") or [])
    muted = {(str(t), int(i)) for t, i in g.get("muted") or []}
    keep, moved = [], []
    for a in loud:
        t, item = str(a.get("type") or ""), int(a.get("item") or 0)
        uid = uid_of(a, day)
        if (t, item) in muted:
            moved.append(dict(a, quiet=True, gated="you turned this one down lately"))
        elif t in demoted and not is_probe(uid, float(g.get("probe") or 0)):
            moved.append(dict(a, quiet=True, gated="you've turned down this kind of alert"))
        elif t in demoted:
            keep.append(dict(a, probe=True))
        else:
            keep.append(a)
    return keep, moved + quiet


# ------------------------------------------------------------------------------- what was sent, and the summary
def record_sent(store, alerts: list[dict], now: datetime, day: str, extra: dict | None = None) -> int:
    """One row per alert that reached Discord: what it said and what it was worth then."""
    rows = []
    for a in alerts:
        rows.append({"uid": uid_of(a, day), "at": now.isoformat(timespec="seconds"), "type": a.get("type"),
                     "item": a.get("item"), "name": a.get("name"), "headline": a.get("headline"),
                     "worth": a.get("worth"), "severity": a.get("severity"), "numbers": a.get("numbers") or {},
                     "probe": bool(a.get("probe")), **(extra or {})})
    return store.append_jsonl(f"{SENT_DIR}/{now:%Y-%m}.jsonl", rows) if rows else 0


def sent_rows(store, now: datetime, days: int = 30) -> list[dict]:
    root = store.root / SENT_DIR
    if not root.exists():
        return []
    cut = (now - timedelta(days=days)).isoformat()
    out = []
    for p in sorted(root.glob("*.jsonl"))[-2:]:
        out += [r for r in store.read_jsonl(p.relative_to(store.root).as_posix()) if str(r.get("at") or "") >= cut]
    return out


def summary(store, now: datetime, g: dict | None = None, days: int = 30) -> dict:
    """The last `days` days: alerts sent (each alert once), his taps on them, and the gate's state per type."""
    sent = {}
    for r in sent_rows(store, now, days):
        sent.setdefault(str(r.get("uid")), r)
    labs = labels(store)
    out = {"days": days, "sent": len(sent), "up": 0, "down": 0, "clock": 0, "untapped": 0, "by_type": {}}
    for uid, r in sent.items():
        lab = labs.get(uid) or {}
        t = str(r.get("type") or "?")
        bt = out["by_type"].setdefault(t, {"sent": 0, "up": 0, "down": 0, "clock": 0})
        bt["sent"] += 1
        tapped = False
        for k in ("up", "down", "clock"):
            if lab.get(k):
                out[k] += 1
                bt[k] += 1
                tapped = True
        out["untapped"] += 0 if tapped else 1
    if g:
        out["demoted"] = list(g.get("demoted") or [])
        for t, s in (g.get("types") or {}).items():
            out["by_type"].setdefault(t, {"sent": 0, "up": 0, "down": 0, "clock": 0}).update(
                useful=s.get("useful"), state=s.get("state"))
    return out


def summary_line(s: dict | None) -> str | None:
    """One line for `status`: "Alert taps (30 d): 11 sent · 👍5 👎3 🕒1 · spikes muted"."""
    if not s or not s.get("sent"):
        return None
    line = (f"Alert taps ({s.get('days', 30)} d): {s['sent']} sent · {UP}{s.get('up', 0)} {DOWN}{s.get('down', 0)} "
            f"{CLOCK}{s.get('clock', 0)}")
    if s.get("demoted"):
        line += " · quieted: " + ", ".join(str(t).replace("_", " ") for t in s["demoted"])
    return line
