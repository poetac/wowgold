"""Long-term archive: one gzip CSV per house per market day, attached to a monthly GitHub release.

Only runs inside GitHub Actions (needs GITHUB_TOKEN and GITHUB_REPOSITORY). The hourly all-items rows are
too big for git over years, but cheap as release assets. Tag: archive-YYYY-MM.
"""

from __future__ import annotations

import logging
import os
from pathlib import Path

import requests

log = logging.getLogger(__name__)
API = "https://api.github.com"
DEFAULT_BRANCH = "main"     # where a re-published archive's tag is recreated


def _headers() -> dict:
    return {
        "Authorization": f"Bearer {os.environ['GITHUB_TOKEN']}",
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
    }


def available() -> bool:
    return bool(os.environ.get("GITHUB_TOKEN") and os.environ.get("GITHUB_REPOSITORY"))


def _republish(repo: str, rel: dict) -> dict:
    """GitHub turns a release into a hidden draft when its tag is deleted (the owner deletes tags after a history
    rewrite), and keeps its files. Publishing it again recreates the tag on the default branch's current head."""
    r = requests.patch(f"{API}/repos/{repo}/releases/{rel['id']}", headers=_headers(), timeout=(10, 30),
                       json={"tag_name": rel["tag_name"], "target_commitish": DEFAULT_BRANCH, "draft": False})
    r.raise_for_status()
    log.info("archive: re-published %s (its tag had been deleted)", rel["tag_name"])
    return r.json()


def _release_for(month: str, raw: bool = False) -> dict:
    repo = os.environ["GITHUB_REPOSITORY"]
    tag = f"{'raw' if raw else 'archive'}-{month}"
    r = requests.get(f"{API}/repos/{repo}/releases/tags/{tag}", headers=_headers(), timeout=(10, 30))
    if r.status_code == 200:
        return r.json()
    listed = requests.get(f"{API}/repos/{repo}/releases?per_page=100", headers=_headers(), timeout=(10, 30))
    if listed.status_code == 200:   # drafts are listed only here (the token can push)
        for rel in listed.json():
            if rel.get("draft") and rel.get("tag_name") == tag:
                return _republish(repo, rel)
    body = {
        "tag_name": tag,
        "name": f"{'Raw snapshots' if raw else 'Market archive'} {month}",
        "body": ("The first snapshot of each market day on the primary house, every auction as listed (for repairs: "
                 "`wowgold rebuild-daily`)." if raw else
                 "Hourly snapshots of every item on every collected house, one gzip CSV per house per market day. "
                 "Columns: see docs/DATA.md (hourly schema)."),
        "draft": False,
        "prerelease": False,
    }
    r = requests.post(f"{API}/repos/{repo}/releases", headers=_headers(), json=body, timeout=(10, 30))
    r.raise_for_status()
    return r.json()


def closed_days(cache_dir: Path, house: int) -> set[str]:
    """The market days Store.close_days has turned into daily rows for this house (its record in the run cache)."""
    import json

    try:
        return set(json.loads((Path(cache_dir) / f"closed_{house}.json").read_text(encoding="utf-8")))
    except (OSError, ValueError):
        return set()


def restore_unclosed(cache_dir: Path, houses: list[int], today: str, days_back: int = 2) -> list[str]:
    """Bring a finished day's archive back from its release when it was uploaded (and deleted here) before the house's
    day was closed into daily rows, so the close can still happen. Nov 29, 2026: the first run after 10:00 UTC
    uploaded all seven Nov 28 archives while houses 111, 113 and 114 had no snapshot of the new day yet; their Nov 28
    never got daily rows. Looks back `days_back` finished days and calls the API only when one of them is missing."""
    if not available():
        return []
    from datetime import date as _date, timedelta as _td

    cache_dir = Path(cache_dir)
    want = []
    for back in range(1, days_back + 1):
        day = (_date.fromisoformat(today) - _td(days=back)).isoformat()
        for h in houses:
            if day not in closed_days(cache_dir, h) and not (cache_dir / f"archive_{h}_{day}.csv.gz").exists():
                want.append((int(h), day))
    if not want:
        return []
    repo, restored, assets = os.environ["GITHUB_REPOSITORY"], [], {}
    for month in sorted({d[:7] for _, d in want}):
        try:
            r = requests.get(f"{API}/repos/{repo}/releases/tags/archive-{month}", headers=_headers(), timeout=(10, 30))
            if r.status_code == 200:
                assets.update({a["name"]: a for a in r.json().get("assets", [])})
        except Exception as exc:
            log.warning("archive restore: listing %s failed: %s", month, type(exc).__name__)
    for h, day in want:
        a = assets.get(f"h{h}_{day}.csv.gz")
        if not a:
            continue        # never archived (a day before the API, or a house that was not collected)
        dest = cache_dir / f"archive_{h}_{day}.csv.gz"
        try:
            r = requests.get(f"{API}/repos/{repo}/releases/assets/{a['id']}", timeout=(10, 120),
                             headers={**_headers(), "Accept": "application/octet-stream"})
            r.raise_for_status()
            tmp = dest.with_name(dest.name + ".tmp")
            tmp.write_bytes(r.content)
            os.replace(tmp, dest)
            restored.append(dest.name)
        except Exception as exc:
            log.warning("archive restore failed for h%s_%s: %s", h, day, type(exc).__name__)
    return restored


def upload_closed_days(cache_dir: Path, current_days: dict[int, str]) -> list[str]:
    """Upload archive files for days that are no longer current, then delete them locally. An all-items archive
    whose day has not been closed into daily rows yet stays where it is: the daily rows come from it."""
    if not available():
        return []
    uploaded = []
    files = (sorted(Path(cache_dir).glob("archive_*_*.csv.gz")) + sorted(Path(cache_dir).glob("raw_*_*.csv.gz"))
             + sorted(Path(cache_dir).glob("raw2_*_*.csv.gz")))
    prefix = {"archive": "h", "raw": "raw", "raw2": "rawb"}     # raw2: the day's second snapshot (collect.save_raw_snapshot)
    for p in files:
        kind, house, day = p.name[: -len(".csv.gz")].split("_", 2)
        if current_days.get(int(house)) == day:
            continue  # still accumulating
        if kind == "archive" and day not in closed_days(cache_dir, int(house)):
            log.warning("archive: %s is not closed into daily rows yet; kept", p.name)
            continue
        try:
            rel = _release_for(day[:7], raw=kind != "archive")
            name = f"{prefix[kind]}{house}_{day}.csv.gz"
            existing = {a["name"] for a in rel.get("assets", [])}
            if name not in existing:
                url = rel["upload_url"].split("{")[0] + f"?name={name}"
                with p.open("rb") as f:
                    r = requests.post(url, headers={**_headers(), "Content-Type": "application/gzip"}, data=f, timeout=(10, 120))
                r.raise_for_status()
            uploaded.append(name)
            p.unlink()
        except Exception as exc:
            log.warning("archive upload failed for %s: %s", p.name, type(exc).__name__)
    return uploaded


def prune_old(today: str, keep_days: int = 30) -> list[str]:
    """Delete archive assets (hourly all-items files and raw snapshots) older than `keep_days`, and releases left
    empty. Blizzard's API terms ask that data from the API be refreshed or deleted within 30 days; the owner chose
    (Nov 28) to keep the raw snapshots on a rolling 30 days and keep for good only what we compute from them (daily
    summaries, forecasts and their scores, the paper record, the Arena, research findings)."""
    if not available():
        return []
    from datetime import date as _date, timedelta as _td

    cutoff = (_date.fromisoformat(today) - _td(days=keep_days)).isoformat()
    repo = os.environ["GITHUB_REPOSITORY"]
    deleted: list[str] = []
    try:
        r = requests.get(f"{API}/repos/{repo}/releases?per_page=100", headers=_headers(), timeout=(10, 30))
        r.raise_for_status()
        releases = r.json()
    except Exception as exc:
        log.warning("archive prune: listing releases failed: %s", type(exc).__name__)
        return deleted
    for rel in releases:
        tag = str(rel.get("tag_name") or "")
        if not (tag.startswith("archive-") or tag.startswith("raw-")):
            continue    # only our own archives (never the owner's Auctionator uploads)
        left = 0
        for a in rel.get("assets") or []:
            name = str(a.get("name") or "")
            day = name.rsplit("_", 1)[-1][:10]
            if len(day) == 10 and day < cutoff:
                try:
                    d = requests.delete(f"{API}/repos/{repo}/releases/assets/{a['id']}", headers=_headers(), timeout=(10, 30))
                    if d.status_code in (204, 404):
                        deleted.append(name)
                        continue
                except Exception as exc:
                    log.warning("archive prune: deleting %s failed: %s", name, type(exc).__name__)
            left += 1
        if left == 0 and tag[-7:] < today[:7]:      # an empty release of a closed month
            try:
                requests.delete(f"{API}/repos/{repo}/releases/{rel['id']}", headers=_headers(), timeout=(10, 30))
                requests.delete(f"{API}/repos/{repo}/git/refs/tags/{tag}", headers=_headers(), timeout=(10, 30))
            except Exception as exc:
                log.warning("archive prune: deleting release %s failed: %s", tag, type(exc).__name__)
        elif left and rel.get("draft"):              # its tag was deleted: bring the files back into view
            try:
                _republish(repo, rel)
            except Exception as exc:
                log.warning("archive prune: re-publishing %s failed: %s", tag, type(exc).__name__)
    return deleted
