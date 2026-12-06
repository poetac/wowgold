"""Refill a data branch from the release archives after it was lost, emptied or restored from an older backup.

The data branch is the only place most of the project's state lives. Two copies outside it can bring it back
(docs/RECOVERY.md):
  * the newest `derived-YYYY-MM-DD.bundle` on a `backup-YYYY-MM` release: the whole tree as it was that day, without
    `hourly/` (raw rows are not kept in backups);
  * the `archive-YYYY-MM` releases: every item's hourly rows on every collected house for the last 30 days, one gzip
    CSV per house per market day (`h<house>_<day>.csv.gz`).

`refill()` puts back what the archives can rebuild, on top of whatever tree is there (the restored bundle, or
nothing): the tracked items' hourly rows of the last `hourly_keep_days` days, the daily rows of every archived day
the tree lacks, the primary house's order-book shape (`learn/book/`) and its weekly intraday profiles
(`learn/intraday/`) where they are missing. It never replaces a row that is already there (a repair of rows that are
there is `wowgold rebuild-daily`), so running it twice changes nothing. What no archive holds (forecasts made and
decisions taken after the backup, flips, the owner's uploads) is listed in the report, not invented.
"""

from __future__ import annotations

import gzip
import os
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pandas as pd

from .store import COMPACT_HOURLY_COLUMNS, HOURLY_COLUMNS, Store, _read_archive, book_from_archive, daily_from_archive

# what a refill can never bring back: it was never in an archive (docs/RECOVERY.md)
NOT_IN_ARCHIVES = [
    "forecasts made and scored after the backup (learn/forecasts, learn/scores): a forecast remade now would know the answer",
    "the paper record, odds log and Arena steps after the backup (learn/paper, learn/odds, arena/)",
    "wager decisions, inbox decisions and bug reports after the backup (ledger/wager_decisions.jsonl, inbox/)",
    "merchant flips after the backup (learn/flips: read from whole auction lists, which are not archived)",
    "addon events after the backup that the addon's log (6,000 lines) no longer holds: the next sync re-reads the rest",
]


def _archive_files(folder: Path) -> list[tuple[int, str, Path]]:
    out = []
    for p in sorted(Path(folder).glob("h*_*.csv.gz")):
        stem = p.name[1: -len(".csv.gz")]
        house, _, day = stem.partition("_")
        if house.isdigit() and len(day) == 10:
            out.append((int(house), day, p))
    return out


def _intlike(df: pd.DataFrame) -> pd.DataFrame:
    """Whole-number columns back to integers (a blank anywhere makes pandas read the column as floats, and the
    restored file would then read 123.0 where the original read 123)."""
    for c in df.columns:
        if c == "ts" or not pd.api.types.is_float_dtype(df[c]):
            continue
        v = df[c].dropna()
        if len(v) and (v == v.round()).all():
            df[c] = df[c].astype("Int64")
    return df


def _tracked(store: Store) -> list[int] | None:
    items = (store.read_json("state/tracked.json", {}) or {}).get("items")
    return [int(i) for i in items] if items else None


def refill(store: Store, settings, archives: Path, now: datetime | None = None, dry_run: bool = False) -> dict:
    """Put back what the archive files in `archives` can rebuild (see the module docstring). Returns a report."""
    now = now or datetime.now(timezone.utc)
    today = settings.market_day(now)
    keep_days = int(settings.get("tracking.hourly_keep_days", 30))
    cutoff = (datetime.fromisoformat(today) - timedelta(days=keep_days)).date().isoformat()
    primary = settings.primary_house
    from . import hardcore
    from .collect import OWN_MARKETS

    hardcore.activate(settings, store)       # the launch houses that have opened get their hourly rows back too
    hourly_houses = set(settings.hourly_collected)
    launch = set(settings.launch_houses)
    compact = set(settings.compact_hourly_houses)
    gz_houses = set(settings.gzip_hourly_houses)
    tracked = _tracked(store)
    secondary = int(settings.get("tracking.secondary_hourly_items", 300))
    rep: dict = {"archives": 0, "hourly_files": [], "hourly_rows": 0, "daily_days": {}, "book_days": [],
                 "intraday": [], "skipped_old": 0, "tracked": len(tracked) if tracked else None,
                 "not_restorable": NOT_IN_ARCHIVES}
    if tracked is None:
        rep["warning"] = ("state/tracked.json is missing: no hourly rows refilled (the next run chooses the tracked set; "
                          "restore the backup bundle first, it holds the file)")
    files = _archive_files(archives)
    rep["archives"] = len(files)
    pending: dict[Path, list[pd.DataFrame]] = {}
    for house, day, path in files:
        if day >= today:
            continue                                    # an open day: the collector is still writing it
        # daily rows: only days the tree lacks (a day that is there was closed from the same archive)
        if day not in store.daily_days(house, day[:7]):
            rows = daily_from_archive(path, day)
            if rows is not None and not rows.empty:
                rep["daily_days"].setdefault(house, []).append(day)
                if not dry_run:
                    store.put_daily(house, rows)
        # the primary's order-book shape of the tracked items
        if house == primary and tracked:
            dest = store.root / "learn" / "book" / str(house) / f"{day}.csv.gz"
            if not dest.exists():
                book = book_from_archive(path, day, set(tracked))
                if book is not None and not book.empty:
                    rep["book_days"].append(day)
                    if not dry_run:
                        dest.parent.mkdir(parents=True, exist_ok=True)
                        tmp = dest.with_name(dest.name + ".tmp")
                        book.to_csv(tmp, index=False, compression={"method": "gzip", "mtime": 0})
                        os.replace(tmp, dest)
        # hourly rows: the tracked items (the primary's whole list, the head of it elsewhere), listed ones only (the
        # archive also has a blank-priced row for an item that sold out, which the hourly file never had)
        if house not in hourly_houses or not tracked:
            continue
        want = tracked if house == primary else tracked[:secondary]
        a = _read_archive(path)
        if a is None or a.empty:
            continue
        a = a[pd.to_numeric(a.get("qty"), errors="coerce").notna()]
        keep = a["item"].isin(want)
        if house in launch:      # as collect_house writes them: each snapshot's biggest markets of the house itself too
            value = pd.to_numeric(a["mkt"], errors="coerce") * pd.to_numeric(a["qty"], errors="coerce")
            keep |= value.groupby(a["ts"].astype(str)).rank(method="first", ascending=False) <= OWN_MARKETS
        a = a[keep]
        cols = COMPACT_HOURLY_COLUMNS if house in compact else HOURLY_COLUMNS
        a = a.reindex(columns=cols)
        for date, g in a.groupby(a["ts"].astype(str).str.slice(0, 10)):
            if date < cutoff:
                rep["skipped_old"] += 1
                continue
            p = store.root / "hourly" / str(house) / date[:7] / f"{date}.csv"
            pending.setdefault(p, []).append(g)
    for p, parts in sorted(pending.items()):
        house = int(p.parent.parent.name)
        cols = COMPACT_HOURLY_COLUMNS if house in compact else HOURLY_COLUMNS
        new = pd.concat(parts, ignore_index=True)
        gz = p.with_name(p.name + ".gz")
        old_frames = [f for f in (store._read_csv(q, cols) for q in (gz, p) if q.exists()) if f is not None]
        old = pd.concat(old_frames, ignore_index=True) if old_frames else None
        have = set() if old is None or old.empty else set(zip(old["ts"].astype(str), old["item"].astype(int)))
        new = new[[k not in have for k in zip(new["ts"].astype(str), new["item"].astype(int))]]
        if new.empty:
            continue
        out = new if old is None or old.empty else pd.concat([old, new], ignore_index=True)
        out = _intlike(out.sort_values(["ts", "item"], kind="stable").reset_index(drop=True))
        rep["hourly_files"].append(p.relative_to(store.root).as_posix())
        rep["hourly_rows"] += len(new)
        if dry_run:
            continue
        closed = p.stem < today
        if gz.exists() or (house in gz_houses and closed):
            store._write_csv(gz, out, compression="gzip")
            if p.exists():
                p.unlink()
        else:
            store._write_csv(p, out)
    # the weekly intraday profiles of the primary house, for every complete week the refilled rows cover
    if pending and not dry_run:
        from .pipeline import archive_intraday

        day_hour = int(settings.get("time.day_boundary_utc_hour", 10))
        dates = sorted(p.stem for p in pending if int(p.parent.parent.name) == primary)
        if dates:
            first = datetime.fromisoformat(dates[0]).replace(tzinfo=timezone.utc)
            # a week earlier: each step writes the week after `monday`, so the first refilled day's own week is
            # written by the step that starts the Monday before it
            monday = (first - timedelta(days=first.weekday() + 7)).replace(hour=0, minute=0, second=0, microsecond=0)
            while monday + timedelta(days=14) <= now:
                at = monday + timedelta(days=14, hours=2)      # the run after the week following `monday` ended
                hourly = store.load_hourly(primary, days=16, end=at)
                rel = archive_intraday(store, hourly, at, primary, day_hour) if not hourly.empty else None
                if rel:
                    rep["intraday"].append(rel)
                monday += timedelta(days=7)
    rep["hourly_files"] = sorted(rep["hourly_files"])
    rep["daily_days"] = {str(h): sorted(d) for h, d in sorted(rep["daily_days"].items())}
    rep["book_days"] = sorted(rep["book_days"])
    return rep


def _is_gzip(p: Path) -> bool:
    with open(p, "rb") as f:
        return f.read(2) == b"\x1f\x8b"


def check_archives(folder: Path) -> list[str]:
    """Problems with downloaded archive files (not gzip, unreadable), before anything is written."""
    bad = []
    for _, _, p in _archive_files(folder):
        try:
            if not _is_gzip(p):
                bad.append(f"{p.name}: not a gzip file")
                continue
            with gzip.open(p, "rt", encoding="utf-8") as f:
                head = f.readline().strip().split(",")
            if "ts" not in head or "item" not in head:
                bad.append(f"{p.name}: no ts/item header")
        except (OSError, EOFError, UnicodeDecodeError) as exc:
            bad.append(f"{p.name}: {type(exc).__name__}")
    return bad
