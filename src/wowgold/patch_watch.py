"""Patch watch: Blizzard's own posts checked against the game facts each plan rests on (config/patch_watch.yaml).

Owner's project, Dec 14, 2026: Forever changes under the plans every few days (the Dec 8 crates, the Dec 10 raid
nerfs, the Dec 11 herb cut, the Dec 15 healer tuning), and the weekly research update hears about it days late. This
reads the official feeds (the Forever hotfix thread and the forum blue tracker), splits each new post into lines, and
calls a line a hit when it names one of a fact's terms, the section heading it sits under included ("Priest" above
"Penance base healing increased by 100%"). A post with hits becomes one Discord callout (the plans it touches, each
fact with the line quoted, the files to recheck) and an open entry in state/patch_watch.json, which the daily patch
watch session turns into plan updates on a pull request (docs/PATCH-WATCH.md).

Nothing here edits a plan, a prior or the calendar: those changes are a session's (and the owner's) to make.
Blizzard's news site has no feed and is not scraped; the forum posts carry the same text.
"""

from __future__ import annotations

import html as _html
import re
from datetime import datetime, timedelta, timezone
from email.utils import parsedate_to_datetime
from pathlib import Path

from .config import load_yaml

STATE = "state/patch_watch.json"
MAX_LINES_PER_FACT = 3
MAX_OPEN = 60
_FORUM_POST = re.compile(r"^https?://([^/]+)/(?:[^/]+/)*t/(?:[^/]+/)?(\d+)/(\d+)/?$")


def post_key(link: str) -> str:
    """One name for a forum post whatever its topic's title: Blizzard retitles the hotfix thread to its newest day, so
    post 28 of 2403040 is .../wow-forever-hotfixes-december-17-2026/2403040/28 one day and ...-december-18-2026/... the
    next (Dec 19: an already handled post came back as a new hit and a second Discord callout)."""
    m = _FORUM_POST.match((link or "").strip())
    return f"{m.group(1)}/t/{m.group(2)}/{m.group(3)}" if m else (link or "")


PLAN_NAMES = {"talents": "Talents", "raid_kit": "Raid kit", "raids": "Raids", "professions": "Professions",
              "reputations": "Reputations", "gold": "Gold", "mount": "Mount", "leveling": "Leveling"}


def load(path: Path | str) -> dict:
    cfg = load_yaml(path, {}) or {}
    facts = []
    for f in cfg.get("facts") or []:
        terms = [str(t) for t in f.get("terms") or [] if str(t).strip()]
        if not f.get("id") or not terms:
            continue
        # whole words; a term may carry a little regex ("prayer of (healing|mending)", "mana potions?")
        rx = re.compile(r"(?<![\w'])(" + "|".join(terms) + r")(?![\w'])", re.I)
        facts.append({**f, "terms": terms, "rx": rx})
    cfg["facts"] = facts
    return cfg


def _when(s: str) -> datetime | None:
    if not s:
        return None
    try:
        d = parsedate_to_datetime(s)
    except (TypeError, ValueError):
        try:
            d = datetime.fromisoformat(s.replace("Z", "+00:00"))
        except ValueError:
            return None
    return d if d.tzinfo else d.replace(tzinfo=timezone.utc)


def _is_heading(line: str) -> bool:
    """A section heading of a hotfix post: short, no sentence (Classes, Priest, Hyjal Summit, Anara Chillwind)."""
    return len(line) <= 48 and not line.rstrip().endswith((".", ":", ")")) and len(line.split()) <= 6


def match_post(post: dict, facts: list[dict]) -> list[dict]:
    """[{fact, plan, status, text, affects, lines}] for one post. A line matches with the headings it sits under
    (Classes > Priest, Hyjal Summit > Anara Chillwind), so a class or raid section is read as a whole."""
    title = post.get("title") or ""
    lines = [x.strip() for x in (post.get("summary") or "").split("\n") if x.strip()]
    parent = child = ""
    prev_heading = False
    found: dict[str, list[str]] = {}

    def hit(hay: str, quote: str) -> None:
        for f in facts:
            if f["rx"].search(hay):
                got = found.setdefault(f["id"], [])
                if len(got) < MAX_LINES_PER_FACT and quote[:300] not in got:
                    got.append(quote[:300])

    for ln in lines:
        if _is_heading(ln):
            # a heading right under a heading is its child (Classes > Priest, Hyjal Summit > Anara Chillwind);
            # after content it replaces the child, so Shaman's lines are never read as Priest's
            parent, child = (child, ln) if prev_heading and child else (parent, ln)
            prev_heading = True
            if len(ln.split()) >= 3:          # a short line that may be a change itself
                hit(ln, ln)
            continue
        prev_heading = False
        hit(f"{parent} > {child}\n{ln}", (f"{child}: " if child else "") + ln)
    for f in facts:     # the title alone ("Class Tuning Incoming - Penance ...") counts too
        if f["id"] not in found and f["rx"].search(title):
            found[f["id"]] = [title[:300]]
    by_id = {f["id"]: f for f in facts}
    return [{"fact": k, "plan": by_id[k].get("plan", ""), "status": by_id[k].get("status", ""),
             "text": by_id[k].get("fact", ""), "affects": by_id[k].get("affects") or [], "lines": v}
            for k, v in found.items()]


def check(cfg: dict, store, fetch=None, now: datetime | None = None, force: bool = False) -> dict:
    """Read the feeds, keep new official posts with hits as open entries. Returns {ran, new: [entries], errors}."""
    from .research import parse_feed

    now = now or datetime.now(timezone.utc)
    st = store.read_json(STATE, {}) or {}
    st.setdefault("seen", {})
    st.setdefault("open", [])
    last = _when(st.get("last_check") or "")
    gap = timedelta(minutes=float(cfg.get("min_interval_minutes", 60)))
    if not force and last and now - last < gap:
        return {"ran": False, "new": [], "errors": [], "open": len(st["open"])}
    if fetch is None:
        import requests

        def fetch(url):
            r = requests.get(url, timeout=(10, 30), headers={"User-Agent": "goblin-ledger patch watch (github.com/poetac/wowgold)"})
            r.raise_for_status()
            return r.text
    since = _when(str(cfg.get("checked_through") or "")) or (now - timedelta(days=3))
    new, errors = [], []
    for src in cfg.get("sources") or []:
        url = str(src.get("url") or "")
        if not url:
            continue
        try:
            posts = parse_feed(fetch(url))
        except Exception as exc:      # a dead feed must never break the run
            errors.append(f"{src.get('name') or url}: {exc.__class__.__name__}")
            continue
        if not posts:
            errors.append(f"{src.get('name') or url}: no posts")
            continue
        must = [m.lower() for m in src.get("must_mention") or []]
        for p in posts:
            key = post_key(p.get("link") or "") or p.get("title")
            if not key or key in st["seen"] or p.get("link") in st["seen"]:
                continue
            when = _when(p.get("published") or "")
            if when and when < since:
                continue
            st["seen"][key] = now.isoformat(timespec="seconds")
            hay = f"{p.get('title', '')}\n{p.get('summary', '')}".lower()
            if must and not any(m in hay for m in must):
                continue
            hits = match_post(p, cfg["facts"])
            if not hits:
                continue
            new.append({"title": p.get("title", "")[:200], "link": p.get("link", ""), "source": src.get("name") or url,
                        "published": when.isoformat(timespec="seconds") if when else "",
                        "found": now.isoformat(timespec="seconds"), "hits": hits, "notified": False})
    # a post a session has handled is listed under `handled` in config/patch_watch.yaml: merging its PR closes it
    done = {post_key(str(x)) for x in cfg.get("handled") or []}
    st["open"] = [e for e in st["open"] + new if post_key(e.get("link") or "") not in done][-MAX_OPEN:]
    st["last_check"] = now.isoformat(timespec="seconds")
    st["errors"] = errors
    if len(st["seen"]) > 1500:
        st["seen"] = dict(sorted(st["seen"].items(), key=lambda kv: kv[1])[-1000:])
    store.write_json(STATE, st)
    return {"ran": True, "new": new, "errors": errors, "open": len(st["open"])}


def callout(entry: dict) -> dict:
    """One Discord embed for a post: which plans it touches, each fact with the official line, what to recheck."""
    plans = sorted({h["plan"] for h in entry["hits"]}, key=lambda p: list(PLAN_NAMES).index(p) if p in PLAN_NAMES else 99)
    parts = []
    for h in entry["hits"][:8]:
        was = {"announced": " (announced: is it live now?)", "unconfirmed": " (we had it from a guide)"}.get(h["status"], "")
        quote = "\n".join(f"> {_html.unescape(x)[:220]}" for x in h["lines"][:2])
        parts.append(f"**{PLAN_NAMES.get(h['plan'], h['plan'])}: {h['text'][:160]}**{was}\n{quote}")
    files = sorted({a for h in entry["hits"] for a in h["affects"]})
    more = f"\n_+{len(entry['hits']) - 8} more facts_" if len(entry["hits"]) > 8 else ""
    desc = ("\n\n".join(parts) + more + (f"\n\n**Recheck:** {', '.join(files[:8])}" if files else "")
            + "\nThe daily patch watch session updates these plans on a pull request for your OK.")
    return {"title": f"Patch watch: {entry['title']}"[:250], "url": entry.get("link") or None,
            "description": desc[:3900], "color": 0xE67E22,
            "footer": {"text": f"{', '.join(PLAN_NAMES.get(p, p) for p in plans)} · Blizzard: {entry['source']}"[:200]}}


def notify(store, disc, limit: int = 4) -> int:
    """Post the open entries not yet called out (oldest first, a few a run); mark them notified."""
    st = store.read_json(STATE, {}) or {}
    n = 0
    for e in st.get("open") or []:
        if e.get("notified") or n >= limit:
            continue
        emb = {k: v for k, v in callout(e).items() if v is not None}
        if not disc.post({"username": "Nixxle", "content": "A Blizzard post changes a plan", "embeds": [emb]}):
            break
        e["notified"] = True
        n += 1
    if n:
        store.write_json(STATE, st)
    return n


def close(store, links: list[str]) -> int:
    """A session handled these posts: drop them from the open list."""
    st = store.read_json(STATE, {}) or {}
    before = len(st.get("open") or [])
    drop = {post_key(x) for x in links}
    st["open"] = [e for e in st.get("open") or [] if post_key(e.get("link") or "") not in drop]
    store.write_json(STATE, st)
    return before - len(st["open"])


def stale(cfg: dict, today: datetime | None = None, days: int = 21) -> list[dict]:
    """Facts not read against Blizzard's posts for `days`, and announced facts whose date has passed."""
    today = today or datetime.now(timezone.utc)
    out = []
    for f in cfg.get("facts") or []:
        d = _when(str(f.get("checked") or ""))
        if d is None or today - d > timedelta(days=days):
            out.append({"fact": f["id"], "why": f"not checked since {f.get('checked') or 'never'}"})
        elif f.get("status") == "announced" and d and today - d > timedelta(days=3):
            out.append({"fact": f["id"], "why": "announced, still not confirmed live"})
    return out
