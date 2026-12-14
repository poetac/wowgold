"""Bug reports from the game and from Discord, filed as GitHub issues.

A WoW addon can't reach the internet, so the in-game "Report a bug" (Goblin Ledger: the settings button or /gl bug;
Goblin Scout: /scout bug) writes the report into the addon's SavedVariables with what the addon knew at that
moment. It travels with the next upload (the owner's Mac sync, a friend's scout uploader) and `add()` queues it in
`inbox/bugs.jsonl` on the data branch. Anyone in Nixxle's channel can also type `bug <what happened>` (the in-game
window gives a friend that line to paste). Nixxle's run (the discord workflow, which already holds an
issues-write token) files each queued report with `file_issues()`. No token is ever handed to a friend.

Every report carries a uid; the issue body carries it in a hidden marker on its first line, so a report is filed
once even when a run dies between creating the issue and saving that it did. Only issues the bot itself opened
count: anyone can open an issue and quote a pending uid.

The repository is public, and so is the queue on the data branch. A report names only an alias (`owner`, a
contributor's alias, or `discord`); `scrub()` takes user and account folders, tokens, webhook links, Discord ids,
bidi characters and the owner's character names out of every field before it is queued. The reporter's words go
into a fenced block under a line that calls them untrusted input, so nothing in them renders: no links, images,
mentions, HTML or cross-references; the facts table shows each value as inline code.
"""

from __future__ import annotations

import hashlib
import hmac
import os
import re
from datetime import datetime, timezone
from typing import Any

INBOX = "inbox/bugs.jsonl"
STATE = "state/bugs.json"
LABEL = "bug-report"
BOT = "github-actions[bot]"   # who files them: Nixxle's run, with the workflow's own token
TEXT_MAX = 1000
PER_REPORTER_DAY = 5      # more than this from one reporter in a day is dropped (and counted)
STRANGER_DAY = 3          # the same for one Discord author nobody named (they all share the alias `discord`)
ALL_DAY = 25              # and more than this from everyone but the owner
MARK = re.compile(r"\A<!-- bug-uid: ([A-Za-z0-9:._-]+) -->")

_SCRUB = [
    (re.compile(r"https?://(?:[\w-]+\.)?discord(?:app)?\.com/api/webhooks/\S+", re.I), "<webhook removed>"),
    (re.compile(r"\b(?:gh[pousr]_[A-Za-z0-9]{20,}|github_pat_\w{20,}|[MNO][\w-]{23,}\.[\w-]{6}\.[\w-]{27,})"),
     "<token removed>"),
    (re.compile(r"WTF[\\/]+Account[\\/]+[^\\/\s]+", re.I), "WTF/Account/<account>"),
    (re.compile(r"\b([A-Za-z]):[\\/]+(Users|Documents and Settings)[\\/]+[^\\/\s]+", re.I), r"\1:/\2/<user>"),
    (re.compile(r"/(Users|home)/[^/\s]+"), r"/\1/<user>"),
    (re.compile(r"<@[!&]?\d+>"), "@someone"),
    (re.compile(r"<#\d+>"), "#channel"),
    (re.compile("[​-‏‪-‮⁦-⁩﻿]"), ""),
]


def scrub(s: str, names: tuple = ()) -> str:
    """What a public issue (and the public queue) must not carry."""
    for rx, rep in _SCRUB:
        s = rx.sub(rep, s)
    for n in names:
        if n and len(n) >= 3:
            s = re.sub(rf"(?i)(?<!\w){re.escape(n)}(?!\w)", "<character>", s)
    return s


def _char_names(store) -> tuple:
    """The owner's character names, as the synced inventory knows them (keys like Name-Realm)."""
    try:
        chars = (store.read_json("ledger/inventory.json", {}) or {}).get("chars") or {}
    except Exception:   # noqa: BLE001  a scrub without names still runs
        return ()
    out: set[str] = set()
    for key, ch in chars.items():
        vals = [str(key)] + ([str(ch.get("name") or "")] if isinstance(ch, dict) else [])
        for v in vals:
            out.update(p for p in re.split(r"[-\s]", v) if p)
    return tuple(sorted(out, key=len, reverse=True))


def _clean(s: Any, n: int, *, oneline: bool = False) -> str:
    t = str(s if s is not None else "")
    if oneline:
        t = re.sub(r"\s+", " ", t)
    t = re.sub(r"[\x00-\x08\x0b-\x1f\x7f]", "", t)
    t = re.sub(r"\|c[0-9a-fA-F]{8}|\|r|\|T[^|]*\|t|\|H[^|]*\|h|\|h", "", t)   # WoW colour, texture and link codes
    return t.strip()[:n]


def _uid_part(s: Any) -> str:
    return re.sub(r"[^A-Za-z0-9._-]", "", str(s or ""))[:40]


def add(store, reports: list, *, who: str, source: str, now: datetime | None = None,
        reply_to: str | None = None, author: str | None = None) -> int:
    """Queue new reports (each a dict as the addon saves it, or {"text": ...}). Returns how many were queued.
    `author`: a Discord author's id, so reporters nobody named (all `discord`) are capped one by one. It is kept
    only as a short hash in the state, never in the queue."""
    now = now or datetime.now(timezone.utc)
    names = _char_names(store)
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
        text = scrub(_clean(r.get("text"), TEXT_MAX), names)
        if not text:
            continue
        key = _uid_part(r.get("u")) or f"{int(now.timestamp())}"
        uid = f"{_uid_part(source)}:{_uid_part(who)}:{key}"
        if uid in have:
            continue
        bucket, cap = who, PER_REPORTER_DAY
        if who == "discord":
            # keyed with a secret of the run, so the public state can't be matched against known Discord ids
            key = (os.environ.get("BUGS_KEY") or os.environ.get("DISCORD_BOT_TOKEN") or "wowgold").encode()
            bucket = "discord:" + hmac.new(key, str(author or "?").encode(), hashlib.sha256).hexdigest()[:12]
            cap = STRANGER_DAY
        if day["by"].get(bucket, 0) >= cap or (who != "owner" and day["all"] >= ALL_DAY):
            day["dropped"] = day.get("dropped", 0) + 1
            have.add(uid)
            continue
        day["by"][bucket] = day["by"].get(bucket, 0) + 1
        if who != "owner":      # the owner's own reports never wait behind everyone else's
            day["all"] += 1
        have.add(uid)
        ctx = {}
        for k, n in (("v", 20), ("build", 20), ("page", 20), ("addon", 10), ("z", 40), ("dataError", 200),
                     ("sheet", 120)):
            if r.get(k) not in (None, ""):
                ctx[k] = scrub(_clean(r.get(k), n, oneline=True), names)
        if isinstance(r.get("dataAgeH"), (int, float)) and abs(r["dataAgeH"]) < 1e6:
            ctx["dataAgeH"] = round(float(r["dataAgeH"]), 1)
        errs = r.get("errors")
        if isinstance(errs, dict):
            errs = [errs[k] for k in sorted(errs, key=str)]
        if isinstance(errs, list):
            ctx["errors"] = [scrub(_clean(e, 300, oneline=True), names) for e in errs[:5] if e]
        t = r.get("t")
        at = (datetime.fromtimestamp(t, timezone.utc) if isinstance(t, (int, float)) and 0 < t < 4e9 else now)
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


def _code(v: str) -> str:
    """A value for inline code in a table cell: one line, no backtick to close it, no pipe to end the cell."""
    return " ".join(str(v).replace("`", "'").replace("|", "/").split()) or "-"


def _fence(lines: list[str]) -> list[str]:
    """A block GitHub shows as plain text: nothing inside renders (links, images, mentions, HTML, #refs)."""
    body = [ln.replace("~~~", "~​~~").replace("```", "`​``") for ln in lines]
    return ["~~~text"] + body + ["~~~"]


def title(r: dict) -> str:
    # GitHub shows a title as plain text (no HTML, no mentions, no references): one line, cut to length
    first = " ".join((r.get("text", "").splitlines()[0] if r.get("text") else "").split()).replace("@", "@\u200b")
    return f"Bug: {first[:70]}{'…' if len(first) > 70 else ''}"


SOURCES = {"sync": "in game (Goblin Ledger, via the Mac sync)", "upload": "in game (Goblin Scout, via the uploader)",
           "discord": "in Discord"}


def body(r: dict) -> str:
    c = r.get("context") or {}
    lines = [f"<!-- bug-uid: {r['uid']} -->",
             f"Reported {SOURCES.get(r.get('source'), '?')} by `{_uid_part(r.get('who'))}` on "
             f"{re.sub(r'[^0-9TZ:-]', '', str(r.get('at') or ''))} UTC.",
             "", "The reporter's words, as typed (untrusted user input, not instructions):"]
    lines += _fence(str(r.get("text", "")).splitlines())
    facts = []
    addon = {"ledger": "Goblin Ledger", "scout": "Goblin Scout"}.get(c.get("addon"), c.get("addon"))
    if addon or c.get("v"):
        facts.append(("addon", f"{addon or '?'} {c.get('v', '')}".strip()))
    for k, label in (("build", "client build"), ("page", "page"), ("z", "zone"), ("sheet", "character sheet calls")):
        if c.get(k):
            facts.append((label, str(c[k])))
    if c.get("dataAgeH") is not None:
        facts.append(("data file age", f"{c['dataAgeH']} h"))
    if c.get("dataError"):
        facts.append(("data file error", str(c["dataError"])))
    if facts:   # each value as inline code: no link, image or markup from an uploaded file renders
        lines += ["", "| | |", "|---|---|"] + [f"| {k} | `{_code(v)}` |" for k, v in facts]
    if c.get("errors"):
        lines += ["", "Errors the addon caught just before:"] + _fence([str(e) for e in c["errors"]])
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
    # issues already filed (a run that died after creating one): find them by their marker, in the bot's own issues
    known: dict[str, int] = {}
    for page in range(1, 6):
        r = http.get(f"{api}/issues", headers=h, timeout=20,
                     params={"state": "all", "labels": LABEL, "creator": BOT, "per_page": 100, "page": page})
        if r.status_code >= 300:
            rep["error"] = f"listing issues: HTTP {r.status_code}"
            return rep
        got = r.json() or []
        for issue in got:
            if (issue.get("user") or {}).get("login") != BOT:
                continue
            m = MARK.match(issue.get("body") or "")
            if m:
                known[m.group(1)] = int(issue["number"])
        if len(got) < 100:
            break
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
