"""Bug reports from the game and from Discord, filed as GitHub issues.

A WoW addon can't reach the internet, so the in-game "Report a bug" (Goblin Ledger: the settings button or /gl bug;
Goblin Scout: /scout bug) writes the report into the addon's SavedVariables with what the addon knew at that
moment. It travels with the next upload (the owner's Mac sync, a friend's scout uploader) and `add()` queues it in
`inbox/bugs.jsonl` on the data branch. Anyone in Nixxle's channel can also type `bug <what happened>` (the in-game
window gives a friend that line to paste). Nixxle's run (the discord workflow, which already holds an
issues-write token) files each queued report with `file_issues()`. No token is ever handed to a friend.

Every report carries a uid; the issue body carries it in a hidden marker, so a report is filed once even when a
run dies between creating the issue and saving that it did. The repository is public: a report names only an alias
(`owner`, a contributor's alias, or `discord`), mentions are defused, and the text is quoted, never rendered as
the issue's own markdown.
"""

from __future__ import annotations

import os
import re
from datetime import datetime, timezone
from typing import Any

INBOX = "inbox/bugs.jsonl"
STATE = "state/bugs.json"
LABEL = "bug-report"
TEXT_MAX = 1000
PER_REPORTER_DAY = 5      # more than this from one reporter in a day is dropped (and counted)
ALL_DAY = 25              # and more than this from everyone
MARK = re.compile(r"<!-- bug-uid: ([A-Za-z0-9:._-]+) -->")


def _clean(s: Any, n: int) -> str:
    t = str(s if s is not None else "")
    t = re.sub(r"[\x00-\x08\x0b-\x1f\x7f]", "", t)
    t = re.sub(r"\|c[0-9a-fA-F]{8}|\|r|\|T[^|]*\|t|\|H[^|]*\|h|\|h", "", t)   # WoW colour, texture and link codes
    return t.strip()[:n]


def _uid_part(s: Any) -> str:
    return re.sub(r"[^A-Za-z0-9._-]", "", str(s or ""))[:40]


def add(store, reports: list, *, who: str, source: str, now: datetime | None = None,
        reply_to: str | None = None) -> int:
    """Queue new reports (each a dict as the addon saves it, or {"text": ...}). Returns how many were queued."""
    now = now or datetime.now(timezone.utc)
    have = {r.get("uid") for r in store.read_jsonl(INBOX)}
    today = now.strftime("%Y-%m-%d")
    state = store.read_json(STATE, {}) or {}
    day = state.get("day") or {}
    if day.get("date") != today:
        day = {"date": today, "by": {}, "all": 0, "dropped": 0}
    new = []
    for r in reports or []:
        if not isinstance(r, dict):
            continue
        text = _clean(r.get("text"), TEXT_MAX)
        if not text:
            continue
        key = _uid_part(r.get("u")) or f"{int(now.timestamp())}"
        uid = f"{_uid_part(source)}:{_uid_part(who)}:{key}"
        if uid in have:
            continue
        if day["by"].get(who, 0) >= PER_REPORTER_DAY or day["all"] >= ALL_DAY:
            day["dropped"] = day.get("dropped", 0) + 1
            have.add(uid)
            continue
        day["by"][who] = day["by"].get(who, 0) + 1
        day["all"] += 1
        have.add(uid)
        ctx = {}
        for k, n in (("v", 20), ("build", 20), ("page", 20), ("addon", 10), ("z", 40), ("dataError", 200)):
            if r.get(k) not in (None, ""):
                ctx[k] = _clean(r.get(k), n)
        if isinstance(r.get("dataAgeH"), (int, float)):
            ctx["dataAgeH"] = round(float(r["dataAgeH"]), 1)
        errs = r.get("errors")
        if isinstance(errs, dict):
            errs = [errs[k] for k in sorted(errs)]
        if isinstance(errs, list):
            ctx["errors"] = [_clean(e, 300) for e in errs[:5] if e]
        t = r.get("t")
        at = (datetime.fromtimestamp(t, timezone.utc) if isinstance(t, (int, float)) and t > 0 else now)
        row = {"uid": uid, "at": at.strftime("%Y-%m-%dT%H:%MZ"), "who": who, "source": source, "text": text,
               "context": ctx}
        if reply_to:
            row["reply_to"] = str(reply_to)
        new.append(row)
    state["day"] = day
    store.write_json(STATE, state)
    if new:
        store.append_jsonl(INBOX, new)
    return len(new)


def pending(store) -> list[dict]:
    filed = (store.read_json(STATE, {}) or {}).get("filed") or {}
    return [r for r in store.read_jsonl(INBOX) if r.get("uid") and r["uid"] not in filed]


def _defuse(s: str) -> str:
    """Text that can't ping anyone, close our marker or break out of its quote."""
    s = s.replace("@", "@​").replace("<!--", "&lt;!--").replace("-->", "--&gt;")
    return s


def title(r: dict) -> str:
    first = _defuse(r.get("text", "").splitlines()[0] if r.get("text") else "")
    return f"Bug: {first[:70]}{'…' if len(first) > 70 else ''}"


SOURCES = {"sync": "in game (Goblin Ledger, via the Mac sync)", "upload": "in game (Goblin Scout, via the uploader)",
           "discord": "in Discord"}


def body(r: dict) -> str:
    c = r.get("context") or {}
    lines = [f"<!-- bug-uid: {r['uid']} -->",
             f"Reported {SOURCES.get(r.get('source'), r.get('source', '?'))} by `{_uid_part(r.get('who'))}` on {r.get('at')} UTC.",
             ""]
    lines += ["> " + _defuse(ln) if ln else ">" for ln in str(r.get("text", "")).splitlines()]
    facts = []
    addon = {"ledger": "Goblin Ledger", "scout": "Goblin Scout"}.get(c.get("addon"), c.get("addon"))
    if addon or c.get("v"):
        facts.append(("addon", f"{addon or '?'} {c.get('v', '')}".strip()))
    for k, label in (("build", "client build"), ("page", "page"), ("z", "zone")):
        if c.get(k):
            facts.append((label, _defuse(str(c[k]))))
    if c.get("dataAgeH") is not None:
        facts.append(("data file age", f"{c['dataAgeH']} h"))
    if c.get("dataError"):
        facts.append(("data file error", _defuse(c["dataError"])))
    if facts:
        lines += ["", "| | |", "|---|---|"] + [f"| {k} | {v.replace('|', '/')} |" for k, v in facts]
    if c.get("errors"):
        lines += ["", "Errors the addon caught just before:", "```"] + [e.replace("```", "'''") for e in c["errors"]] + ["```"]
    lines += ["", "_Filed by Nixxle from a bug report (docs/FRIENDS.md). The reporter is named by alias only._"]
    return "\n".join(lines)[:60000]


def file_issues(store, *, token: str | None = None, repo: str | None = None, session=None, limit: int = 10) -> dict:
    """File the queued reports as GitHub issues. Needs GH_TOKEN/GITHUB_TOKEN and GITHUB_REPOSITORY (Actions);
    without them it files nothing. Returns {"filed": [(uid, number)], "known": n, "error": ...}."""
    rows = pending(store)
    rep: dict[str, Any] = {"filed": [], "known": 0}
    if not rows:
        return rep
    token = token or os.environ.get("GH_TOKEN") or os.environ.get("GITHUB_TOKEN")
    repo = repo or os.environ.get("GITHUB_REPOSITORY")
    if not token or not repo:
        rep["skipped"] = "no GitHub token"
        return rep
    import requests

    http = session or requests.Session()
    h = {"Authorization": f"Bearer {token}", "Accept": "application/vnd.github+json"}
    api = f"https://api.github.com/repos/{repo}"
    # issues already filed (a run that died after creating one): find them by their marker
    known: dict[str, int] = {}
    r = http.get(f"{api}/issues", headers=h, params={"state": "all", "labels": LABEL, "per_page": 100}, timeout=20)
    if r.status_code >= 300:
        rep["error"] = f"listing issues: HTTP {r.status_code}"
        return rep
    for issue in r.json() or []:
        for m in MARK.finditer(issue.get("body") or ""):
            known[m.group(1)] = int(issue["number"])
    state = store.read_json(STATE, {}) or {}
    filed = state.setdefault("filed", {})
    for row in rows[:limit]:
        uid = row["uid"]
        if uid in known:
            filed[uid] = known[uid]
            rep["known"] += 1
            continue
        resp = http.post(f"{api}/issues", headers=h, timeout=20,
                         json={"title": title(row), "body": body(row), "labels": [LABEL]})
        if resp.status_code >= 300:
            rep["error"] = f"creating an issue: HTTP {resp.status_code}"
            break
        num = int((resp.json() or {}).get("number") or 0)
        filed[uid] = num
        rep["filed"].append((uid, num))
    store.write_json(STATE, state)
    return rep


def replies_for(store, filed: list, repo: str | None = None) -> list[tuple[str, str]]:
    """Discord replies owed for reports typed in the channel: (message id, text with the issue's link)."""
    repo = repo or os.environ.get("GITHUB_REPOSITORY") or "poetac/wowgold"
    by_uid = {r["uid"]: r for r in store.read_jsonl(INBOX)}
    out = []
    for uid, num in filed:
        r = by_uid.get(uid) or {}
        if r.get("reply_to") and num:
            out.append((r["reply_to"], f"Filed as an issue: https://github.com/{repo}/issues/{num}"))
    return out
