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


def _headers() -> dict:
    return {
        "Authorization": f"Bearer {os.environ['GITHUB_TOKEN']}",
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
    }


def available() -> bool:
    return bool(os.environ.get("GITHUB_TOKEN") and os.environ.get("GITHUB_REPOSITORY"))


def _release_for(month: str) -> dict:
    repo = os.environ["GITHUB_REPOSITORY"]
    tag = f"archive-{month}"
    r = requests.get(f"{API}/repos/{repo}/releases/tags/{tag}", headers=_headers(), timeout=30)
    if r.status_code == 200:
        return r.json()
    body = {
        "tag_name": tag,
        "name": f"Market archive {month}",
        "body": "Hourly snapshots of every item on every collected house, one gzip CSV per house per market day. "
        "Columns: see docs/DATA.md (hourly schema).",
        "draft": False,
        "prerelease": False,
    }
    r = requests.post(f"{API}/repos/{repo}/releases", headers=_headers(), json=body, timeout=30)
    r.raise_for_status()
    return r.json()


def upload_closed_days(cache_dir: Path, current_days: dict[int, str]) -> list[str]:
    """Upload archive files for days that are no longer current, then delete them locally."""
    if not available():
        return []
    uploaded = []
    for p in sorted(Path(cache_dir).glob("archive_*_*.csv.gz")):
        _, house, day = p.name[: -len(".csv.gz")].split("_", 2)
        if current_days.get(int(house)) == day:
            continue  # still accumulating
        try:
            rel = _release_for(day[:7])
            name = f"h{house}_{day}.csv.gz"
            existing = {a["name"] for a in rel.get("assets", [])}
            if name not in existing:
                url = rel["upload_url"].split("{")[0] + f"?name={name}"
                with p.open("rb") as f:
                    r = requests.post(url, headers={**_headers(), "Content-Type": "application/gzip"}, data=f, timeout=300)
                r.raise_for_status()
            uploaded.append(name)
            p.unlink()
        except Exception as exc:
            log.warning("archive upload failed for %s: %s", p.name, exc)
    return uploaded
