"""The decision inbox: the owner's decisions from Discord and from the in-game addon, applied in one place.

Data branch
  inbox/decisions.jsonl          append-only, one decision per line (schema below); Discord and the addon write here
  state/inbox.json               {"done": {uid: {"at", "ok", "msg"}}}: what was already processed
  ledger/wager_decisions.jsonl   wagers the owner placed or skipped (the pipeline reads this)
Main branch (the workflow that runs `process` commits these)
  research/updates/*.yaml        finding status, through research.apply_update
  research/decisions.jsonl       every decision with who decided and where
  config/settings.yaml           the few settings the owner may change by command (comments preserved)

A decision:
  {"uid": "<source>:<who>:<unix>:<n>", "source": "discord"|"addon", "at": "<iso utc>",
   "kind": "research"|"wager"|"setting", "target": "<finding id | wager id | setting key>",
   "action": "accept"|"ignore"|"place"|"skip"|"set", "value": <optional>, "by": "owner" (Discord) | "<character>"}
(Discord decisions never carry the Discord user id: these files are public; only the owner can decide there.)

Every handler is idempotent: a decision seen twice (two workflows, a lost state file) changes nothing the second time.
"""

from __future__ import annotations

import json
import logging
import os
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

log = logging.getLogger(__name__)

INBOX = "inbox/decisions.jsonl"
STATE = "state/inbox.json"
WAGER_LOG = "ledger/wager_decisions.jsonl"

ACTIONS = {"research": {"accept", "ignore"}, "wager": {"place", "skip"}, "setting": {"set"}}
SOURCES = {"discord", "addon"}
# owner-changeable settings: key -> (type, low, high)
NUMERIC_SETTINGS = {
    "capital.play_money.budget_gold": (0.0, 1000.0),
    "capital.play_money.max_per_bet_gold": (0.0, 100.0),
}
GOAL_DONE = re.compile(r"^capital\.reserve_goals\.([A-Za-z0-9_-]+)\.done$")
FINDING_ID = re.compile(r"^R(\d{8}-\d{4})-\w+$")
WHERE = {"discord": "Discord", "addon": "game"}


class DecisionError(Exception):
    """A decision that can't be applied (unknown id, bad value). Recorded as failed, never retried."""


class NeedsConfirmation(DecisionError):
    """A big change (the War Chest more than doubled or halved): the owner must say it again with `confirm`."""


BUDGET_KEY = "capital.play_money.budget_gold"
PER_BET_KEY = "capital.play_money.max_per_bet_gold"


def owner_gold(store) -> int | None:
    """Copper on all synced characters (ledger/inventory.json), or None before the addon has synced."""
    if store is None:
        return None
    chars = ((store.read_json("ledger/inventory.json", {}) or {}).get("chars") or {}).values()
    vals = [c.get("money") for c in chars if isinstance(c, dict) and isinstance(c.get("money"), (int, float))]
    return int(sum(vals)) if vals else None


def now_iso(now: datetime | None = None) -> str:
    return (now or datetime.now(timezone.utc)).astimezone(timezone.utc).isoformat()


def make(source: str, by: str, kind: str, target: str, action: str, value: Any = None, at: datetime | None = None,
         n: str | int = 0) -> dict:
    """Build a decision. `n` keeps uids unique (Discord uses the message id, so re-reading a message adds nothing)."""
    at = at or datetime.now(timezone.utc)
    d = {"uid": f"{source}:{by}:{int(at.timestamp())}:{n}", "source": source, "at": now_iso(at), "kind": kind,
         "target": str(target), "action": action, "by": str(by)}
    if value is not None:
        d["value"] = value
    return d


def validate(d: dict) -> str | None:
    """Why a decision is malformed, or None."""
    for k in ("uid", "source", "kind", "target", "action"):
        if not d.get(k):
            return f"missing {k}"
    if d["source"] not in SOURCES:
        return f"unknown source {d['source']!r}"
    if d["kind"] not in ACTIONS:
        return f"unknown kind {d['kind']!r}"
    if d["action"] not in ACTIONS[d["kind"]]:
        return f"{d['kind']} decisions are {'/'.join(sorted(ACTIONS[d['kind']]))}, not {d['action']!r}"
    return None


# ------------------------------------------------------------------------------- storage
def load(store) -> list[dict]:
    return store.read_jsonl(INBOX)


def append(store, decisions: list[dict]) -> int:
    """Append decisions not seen before (by uid). Returns how many were added."""
    have = {d.get("uid") for d in load(store)}
    new = []
    for d in decisions:
        if d.get("uid") and d["uid"] not in have:
            have.add(d["uid"])
            new.append(d)
    return store.append_jsonl(INBOX, new) if new else 0


def _state(store) -> dict:
    st = store.read_json(STATE, {}) or {}
    st.setdefault("done", {})
    return st


def pending(store) -> list[dict]:
    done = _state(store)["done"]
    rows = [d for d in load(store) if d.get("uid") and d["uid"] not in done]
    return sorted(rows, key=lambda d: (str(d.get("at", "")), d["uid"]))


# ------------------------------------------------------------------------------- research
def find_update(research_dir: Path, finding_id: str) -> tuple[Path, dict, dict] | None:
    """(update file, update doc, finding) for a finding id; the id's stamp names the file, else scan all."""
    from .research import load_update

    updates = Path(research_dir) / "updates"
    if not updates.exists():
        return None
    m = FINDING_ID.match(finding_id)
    files = [updates / f"{m.group(1)}.yaml"] if m and (updates / f"{m.group(1)}.yaml").exists() else []
    files += [p for p in sorted(updates.glob("*.yaml"), reverse=True) if p not in files]
    for p in files:
        try:
            doc = load_update(p) or {}
        except Exception:
            continue
        for f in doc.get("findings") or []:
            if str(f.get("id", "")).upper() == finding_id.upper():
                return p, doc, f
    return None


def pending_findings(research_dir: Path, limit: int = 50) -> list[dict]:
    """Pending findings, newest update first: {id, update, type, title, summary, impact, confidence}."""
    from .research import load_update

    out = []
    updates = Path(research_dir) / "updates"
    for p in sorted(updates.glob("*.yaml"), reverse=True) if updates.exists() else []:
        try:
            doc = load_update(p) or {}
        except Exception:
            continue
        for f in doc.get("findings") or []:
            if f.get("status") == "pending":
                out.append({"id": str(f.get("id")), "update": p.name, "type": str(f.get("type", "")),
                            "title": str(f.get("title", "")), "summary": str(f.get("summary", "")),
                            "impact": str(f.get("impact", "")), "confidence": float(f.get("confidence") or 0),
                            "patch": [dict(op) for op in f.get("patch") or [] if hasattr(op, "keys")]})
        if len(out) >= limit:
            break
    return out[:limit]


def _research(paths, d: dict) -> tuple[str, dict | None]:
    from .research import apply_update

    fid = str(d["target"]).strip()
    found = find_update(paths.research, fid)
    if not found:
        raise DecisionError(f"no scout report has a finding {fid}")
    upd, _doc, f = found
    fid = str(f["id"])
    if f.get("status") != "pending":
        return f"{fid} was already {f.get('status')}", None
    accept = d["action"] == "accept"
    where = WHERE.get(d.get("source"), d.get("source"))
    res = apply_update(paths.repo, upd, [fid] if accept else [], [] if accept else [fid],
                       reason=f"decided in {where}", decided_by=f"{d.get('by', 'owner')} ({where})")
    if res["errors"]:
        raise DecisionError("; ".join(res["errors"]))
    verb = "Accepted" if accept else "Ignored"
    return f"{verb} {fid}: {f.get('title', '')}", {"update": upd.name, "id": fid, "status": "accepted" if accept else "ignored"}


# ------------------------------------------------------------------------------- wagers
def _wager(store, d: dict, now: datetime) -> str:
    wid = str(d["target"]).strip()
    already = [r for r in store.read_jsonl(WAGER_LOG) if r.get("uid") == d["uid"]]
    cards = (store.read_json("state/wagers.json", {}) or {}).get("wagers") or []
    card = next((c for c in cards if str(c.get("id")) == wid), None)
    if not already:
        from .ledger import clean_terms

        row = {"wager": wid, "action": d["action"], "at": d.get("at") or now_iso(now),
               "source": d.get("source"), "by": d.get("by"), "uid": d["uid"]}
        # a placed wager keeps the terms of the card as he saw it: the click's own (the addon sends them), else the
        # card as it stands now (a Discord tick lands within minutes). Cards are re-issued with new numbers every
        # run, so without this a bet could only be scored against whatever the card says later.
        terms, origin = clean_terms(d.get("terms")), "click"
        if terms is None and card is not None:
            terms, origin = clean_terms({k: card.get(k) for k in ("entry", "target", "by", "p_hit", "qty")}), "card"
        if d["action"] == "place" and terms:
            row["terms"], row["terms_from"] = terms, origin
        if d["action"] == "place" and d.get("via") in ("buy", "ask"):
            row["via"] = d["via"]
        store.append_jsonl(WAGER_LOG, [row])
    name = f"{card.get('name')} ×{card.get('qty')}" if card else wid
    return f"{'Placed' if d['action'] == 'place' else 'Skipped'} wager {name}"


# ------------------------------------------------------------------------------- settings
def _goal_ids(raw: dict) -> list[str]:
    return [str(g.get("id")) for g in ((raw.get("capital") or {}).get("reserve_goals") or []) if g.get("id")]


def check_setting(key: str, value: Any, raw_settings: dict, gold_copper: int | None = None, confirmed: bool = False) -> Any:
    """The validated value for an owner-changeable setting, or DecisionError (NeedsConfirmation for a War Chest that
    more than doubles or halves). The War Chest is play money: it can't be more than the gold on your characters."""
    if key in NUMERIC_SETTINGS:
        lo, hi = NUMERIC_SETTINGS[key]
        try:
            v = float(str(value).strip().rstrip("gG"))
        except ValueError:
            raise DecisionError(f"{key} needs a number of gold, not {value!r}") from None
        if not lo <= v <= hi:
            raise DecisionError(f"{key} must be between {lo:g} and {hi:g} gold")
        cap = (raw_settings or {}).get("capital") or {}
        pm = cap.get("play_money") or {}
        until = pm.get("paused_until")
        waiting = next((g for g in cap.get("reserve_goals") or [] if str(g.get("id")) == str(until) and not g.get("done")),
                       None) if until else None
        if waiting:
            say = "When you've bought it, say `mount done`" if str(until) == "riding40" else \
                f"When it's done, say `goal done {until}`"
            raise DecisionError(f"The War Chest waits for {waiting.get('name') or until}: no real stakes until then, and "
                                f"every wager is still paper-traded on the training dummy. {say} and the War Chest opens.")
        if key == BUDGET_KEY:
            if gold_copper is not None and v * 10_000 > gold_copper:
                raise DecisionError(f"You have {gold_copper / 10_000:.2f}g on your characters, so the War Chest can't be "
                                    f"{v:g}g (it's play money, and riding comes first).")
            try:
                old = float(pm.get("budget_gold", 0) or 0)
            except (TypeError, ValueError):
                old = 0.0
            if not confirmed and v != old and (old <= 0 or v > 2 * old or v < old / 2):
                raise NeedsConfirmation(f"That changes the War Chest from {old:g}g to {v:g}g. "
                                        f"Say `confirm warchest {v:g}` if you mean it.")
        if key == PER_BET_KEY:
            try:
                budget = float(pm.get("budget_gold", 0) or 0)
            except (TypeError, ValueError):
                budget = 0.0
            if budget and v > budget:
                raise DecisionError(f"A wager can't be bigger than the War Chest ({budget:g}g).")
        return int(v) if v == int(v) else round(v, 2)
    m = GOAL_DONE.match(key)
    if m:
        if m.group(1) not in _goal_ids(raw_settings):
            raise DecisionError(f"no reserve goal {m.group(1)!r} (goals: {', '.join(_goal_ids(raw_settings)) or 'none'})")
        if isinstance(value, bool):
            return value
        s = str(value).strip().lower()
        if s in ("true", "yes", "done", "1", "on"):
            return True
        if s in ("false", "no", "open", "0", "off", "undo"):
            return False
        raise DecisionError(f"{key} is true or false, not {value!r}")
    raise DecisionError(f"{key} can't be changed from {WHERE.get('discord')} or the game")


def _setting(paths, d: dict, store=None) -> str:
    from .research import _dump_rt, _load_rt, _plain

    key = str(d["target"]).strip()
    p = paths.config / "settings.yaml"
    data = _load_rt(p)
    value = check_setting(key, d.get("value"), _plain_settings(data), gold_copper=owner_gold(store),
                          confirmed=bool(d.get("confirmed")))
    m = GOAL_DONE.match(key)
    if m:
        goal = next(g for g in data["capital"]["reserve_goals"] if str(g.get("id")) == m.group(1))
        old = bool(goal.get("done", False))
        if old == value:
            return f"Goal {m.group(1)} was already {'done' if value else 'open'}"
        goal["done"] = value
        patch = [{"op": "goal_done", "file": "config/settings.yaml", "id": m.group(1), "value": value, "old": old}]
        title = f"Reserve goal {goal.get('name', m.group(1))}: {'done' if value else 'open again'}"
    else:
        cur = data
        parts = key.split(".")
        for k in parts[:-1]:
            if k not in cur or cur[k] is None:
                cur[k] = {}
            cur = cur[k]
        old = cur.get(parts[-1])
        if old is not None and float(old) == float(value):
            return f"{key} was already {value:g}"
        cur[parts[-1]] = value
        patch = [{"op": "set", "file": "config/settings.yaml", "path": key, "value": value, "old": old}]
        title = f"{key}: {old} -> {value}"
    _dump_rt(p, data)
    where = WHERE.get(d.get("source"), d.get("source"))
    rec = {"id": f"S-{d['uid']}", "status": "accepted", "type": "setting", "title": title, "decided_at": now_iso(),
           "decided_by": f"{d.get('by', 'owner')} ({where})", "reason": f"owner command in {where}", "patch": patch,
           "update": None, "source": d.get("source")}
    dec = paths.research / "decisions.jsonl"
    dec.parent.mkdir(parents=True, exist_ok=True)
    with dec.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(_plain(rec)) + "\n")
    return title


def _plain_settings(data) -> dict:
    from .research import _plain

    return _plain(dict(data)) if data else {}


# ------------------------------------------------------------------------------- processing
def process(paths, store, now: datetime | None = None, sync_issues: bool = True) -> dict:
    """Apply every pending decision. Returns {"applied": [...], "failed": [...], "skipped": [...]}, each
    entry {"uid", "source", "kind", "target", "action", "msg"}."""
    now = now or datetime.now(timezone.utc)
    st = _state(store)
    report: dict[str, list] = {"applied": [], "failed": [], "skipped": []}
    decided: list[dict] = []
    for d in pending(store):
        row = {k: d.get(k) for k in ("uid", "source", "kind", "target", "action", "by")}
        bad = validate(d)
        try:
            if bad:
                raise DecisionError(bad)
            if d["kind"] == "research":
                msg, info = _research(paths, d)
                if info:
                    decided.append(info)
                bucket = "applied" if info else "skipped"
            elif d["kind"] == "wager":
                msg, bucket = _wager(store, d, now), "applied"
            else:
                msg = _setting(paths, d, store)
                bucket = "skipped" if " already " in msg else "applied"
        except DecisionError as exc:
            msg, bucket = str(exc), "failed"
        except Exception as exc:  # a bug must not wedge the inbox: record it and move on
            log.exception("inbox decision %s failed", d.get("uid"))
            msg, bucket = f"{type(exc).__name__}: {exc}", "failed"
        report[bucket].append({**row, "msg": msg})
        st["done"][d["uid"]] = {"at": now_iso(now), "ok": bucket != "failed", "msg": msg[:300]}
    store.write_json(STATE, st)
    report["decided"] = decided
    if decided and sync_issues:
        try:
            report["issues"] = sync_research_issues(paths, decided)
        except Exception as exc:  # best effort: the decision is already applied and logged
            log.warning("issue sync failed: %s", exc)
            report["issues"] = {"error": str(exc)}
    return report


def reapply(paths, store, uids: list[str]) -> dict:
    """Apply these decisions' main-branch effects again (research findings, settings), ignoring the done map: used
    when a push to main conflicted and the checkout was reset to the remote. Handlers are idempotent, so anything
    already on main is reported as already done."""
    want = set(uids)
    out: dict[str, list] = {"applied": [], "skipped": [], "failed": []}
    for d in load(store):
        if d.get("uid") not in want or d.get("kind") not in ("research", "setting"):
            continue
        try:
            if d["kind"] == "research":
                msg, info = _research(paths, d)
                bucket = "applied" if info else "skipped"
            else:
                msg = _setting(paths, d, store)
                bucket = "skipped" if " already " in msg else "applied"
        except DecisionError as exc:
            msg, bucket = str(exc), "failed"
        out[bucket].append({"uid": d["uid"], "msg": msg})
    return out


# ------------------------------------------------------------------------------- GitHub issue sync
def sync_research_issues(paths, decided: list[dict], token: str | None = None, repo: str | None = None,
                         session=None) -> dict:
    """Keep the research-update issue honest after a Discord/game decision: tick accepted findings, strike ignored
    ones, and close the issue once nothing is pending (closing re-runs research-apply, which then finds nothing left
    to do). Needs GH_TOKEN/GITHUB_TOKEN and GITHUB_REPOSITORY (set in Actions); otherwise does nothing."""
    import requests

    from .research import load_update

    token = token or os.environ.get("GH_TOKEN") or os.environ.get("GITHUB_TOKEN")
    repo = repo or os.environ.get("GITHUB_REPOSITORY")
    if not token or not repo or not decided:
        return {"skipped": "no GitHub token"}
    http = session or requests.Session()
    h = {"Authorization": f"Bearer {token}", "Accept": "application/vnd.github+json"}
    api = f"https://api.github.com/repos/{repo}"
    r = http.get(f"{api}/issues", headers=h, params={"state": "open", "labels": "research-update", "per_page": 50}, timeout=20)
    if r.status_code >= 300:
        return {"error": f"HTTP {r.status_code}"}
    by_update: dict[str, list[dict]] = {}
    for x in decided:
        by_update.setdefault(x["update"], []).append(x)
    edited, closed = [], []
    for issue in r.json() or []:
        body = issue.get("body") or ""
        for name, rows in by_update.items():
            if f"`{name}`" not in body:
                continue
            new = body
            for x in rows:
                fid = re.escape(x["id"])
                if x["status"] == "accepted":
                    new = re.sub(rf"- \[ \] \*\*{fid}\*\*", f"- [x] **{x['id']}**", new)
                else:
                    new = re.sub(rf"- \[ \] \*\*{fid}\*\*", f"- [ ] ~~**{x['id']}**~~ (ignored)", new)
            if new != body:
                http.patch(f"{api}/issues/{issue['number']}", headers=h, json={"body": new}, timeout=20)
                edited.append(issue["number"])
            try:
                doc = load_update(paths.research / "updates" / name) or {}
            except Exception:
                continue
            if not any(f.get("status") == "pending" for f in doc.get("findings") or []):
                http.post(f"{api}/issues/{issue['number']}/comments", headers=h, timeout=20,
                          json={"body": "Every finding is decided (from Discord or the game), so I'm closing this. "
                                        "The decisions are in research/decisions.jsonl."})
                http.patch(f"{api}/issues/{issue['number']}", headers=h, json={"state": "closed"}, timeout=20)
                closed.append(issue["number"])
    return {"edited": edited, "closed": closed}


def summary_lines(report: dict, max_lines: int = 12) -> list[str]:
    """Plain lines for a reply: what was applied, skipped, failed."""
    out = []
    for bucket, mark in (("applied", "✅"), ("skipped", "▫️"), ("failed", "⚠️")):
        for r in report.get(bucket) or []:
            src = " (from the game)" if r.get("source") == "addon" else ""
            out.append(f"{mark} {r['msg']}{src}")
    if len(out) > max_lines:
        out = out[:max_lines] + [f"…and {len(out) - max_lines} more"]
    return out
