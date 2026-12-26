"""Storage on the `data` branch (checked out at Paths.data) plus the run cache (Paths.cache).

Design rules (docs/DATA.md):
  * append-only text files, so git's delta compression keeps history small
  * hourly rows only for tracked items (<= tracking.max_hourly_items per house); the compact houses
    (game.houses.hourly_compact) keep fewer columns, and every house but the primary gzips its closed days
  * daily rollups for every item on every collected house
  * big or volatile state (previous snapshot, today's archive of every snapshot) lives in the run cache, never in
    git; the day's daily rows are computed from that archive when the market day closes
  * no pickles anywhere: a restored cache must never be able to run code
"""

from __future__ import annotations

import gzip
import io
import json
import os
import zlib
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Iterable

import numpy as np
import pandas as pd

def sync_root(store) -> Path:
    """Where the owner's uploads (WowGold.lua, WowGoldScout.lua, Auctionator.lua per account alias) are read from:
    the data branch's sync/ by default, or WOWGOLD_SYNC when they come from the private sync repository
    (docs/SYNC_REPO.md), so they never land on the public data branch."""
    env = os.environ.get("WOWGOLD_SYNC")
    return Path(env) if env else Path(store.root) / "sync"


# Schemas are header-driven: files keep the header they were written with, readers align by column name, and a
# file whose header is older than the code's is upgraded in place (rewritten with the new columns) on its next
# append. New columns only ever go at the end. (A schema change used to make whole files unreadable: F20.)
HOURLY_COLUMNS = [
    "ts", "item", "n", "qty", "min", "mkt", "p10", "p25", "p50", "d5", "d10", "d25", "cost10",
    "sold_lo", "sold_hi", "new_qty",
    "gap_h",        # hours since the snapshot the sales were diffed against (-1: no diff, sales unknown)
    "sold_sure",    # the part of sold_lo no cancel can explain: units taken from a listing still there (from Nov 29,
                    # 2026; blank in older rows, -1 without a diff)
]
# The columns a compact hourly house keeps (game.houses.hourly_compact): what the forecast reads of another house (the
# level, the lowest buyout, supply and the sales estimate with its hours), not the order-book shape. About 60% of a
# full row; readers align by name, so the missing columns read blank.
COMPACT_HOURLY_COLUMNS = ["ts", "item", "n", "qty", "min", "mkt", "d25", "sold_lo", "sold_hi", "new_qty", "gap_h",
                          "sold_sure"]
DAILY_COLUMNS = [
    "day", "item", "obs", "min_low", "mkt_avg", "mkt_last", "p50_avg", "qty_avg", "qty_max", "n_avg",
    "sold_lo", "sold_hi", "new_qty",
    "min_med",        # median of the day's lowest buyouts: the robust price you could sell at
    "d25_avg",        # average units within 25% of the lowest: real supply (totals include parked 99g listings)
    "hours_covered",  # hours of the day whose sales were measured (snapshot gaps <= 6 h); sales are per these hours
    "sold_sure",      # the day's certain sales (units taken from listings still there); -1 where no snapshot of the
                      # day measured them (days before Nov 29, 2026, and scan days)
]
# what a scored forecast keeps (learn/scores/YYYY-MM.jsonl): enough to grade by horizon and to find biases
SCORE_FIELDS = ("item", "label", "h_days", "made", "target", "median", "p10", "p90", "effect", "actual", "actual_from",
                "log_err", "naive_err", "covered", "model")     # model: the engine, on rows logged from Dec 14, 2026
FILE_WARN_BYTES = 40 * 2**20     # health alert: rotate it before GitHub's 50 MiB warning
FILE_BLOCK_BYTES = 90 * 2**20    # refuse to commit: GitHub rejects every push once a file passes 100 MiB
# health alert on the whole working tree (docs/RECOVERY.md "Size"): it peaks near 300 MB a month at today's rate
# (a month of plain daily rows and 30 days of hourly rows); GitHub asks repositories to stay under 1 GB, and a bundle
# backup and a fresh clone get slow well before. Past this the retention settings need a look.
TREE_WARN_BYTES = 600 * 2**20


# The data branch's .gitattributes (written by every run): union merges only for logs that are only ever appended.
DATA_ATTRIBUTES = """\
# Written by the pipeline (store.DATA_ATTRIBUTES). Append-only logs merge by keeping both sides' lines; everything
# else (state files, rewritten arena files) merges normally, so a conflict is a conflict instead of duplicated lines.
inbox/*.jsonl merge=union
ledger/**/*.jsonl merge=union
learn/**/*.jsonl merge=union
static/items.jsonl merge=union
static/recipes.jsonl merge=union
static/vendor_changes.jsonl merge=union
arena/retired.jsonl merge=union
arena/seasons.jsonl merge=union
"""


class Store:
    def __init__(self, data_root: Path, cache_root: Path):
        self.root = Path(data_root)
        self.cache = Path(cache_root)
        self.warnings: list[str] = []   # files read with skipped lines, torn appends (the pipeline reports them)
        self.root.mkdir(parents=True, exist_ok=True)
        self.cache.mkdir(parents=True, exist_ok=True)

    def ensure_attributes(self) -> bool:
        """Keep the data branch's merge rules current. Returns True when the file changed."""
        p = self.root / ".gitattributes"
        if p.exists() and p.read_text(encoding="utf-8") == DATA_ATTRIBUTES:
            return False
        p.write_text(DATA_ATTRIBUTES, encoding="utf-8")
        return True

    # ------------------------------------------------------------------ json state
    def read_json(self, rel: str, default: Any = None) -> Any:
        p = self.root / rel
        if not p.exists():
            return default
        try:
            data = json.loads(p.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, UnicodeDecodeError) as exc:   # fail open, but never quietly (F23)
            self.warnings.append(f"{rel} is unreadable ({type(exc).__name__}): using defaults")
            return default
        # every state file is an object: one that holds a list, a number or a string (a bad merge, a hand edit) is
        # unreadable too, or the first .get() on it stops the step that reads it
        if isinstance(default, dict) and not isinstance(data, dict):
            if data is not None:
                self.warnings.append(f"{rel} is not an object ({type(data).__name__}): using defaults")
            return default
        return data

    def write_json(self, rel: str, data: Any, indent: int | None = 1) -> None:
        p = self.root / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        tmp = p.with_suffix(p.suffix + ".tmp")
        tmp.write_text(json.dumps(data, indent=indent, sort_keys=True, default=_json_default) + "\n", encoding="utf-8")
        os.replace(tmp, p)

    def append_jsonl(self, rel: str, rows: Iterable[dict]) -> int:
        p = self.root / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        n = 0
        with p.open("a", encoding="utf-8") as f:
            for r in rows:
                f.write(json.dumps(r, sort_keys=True, default=_json_default) + "\n")
                n += 1
        return n

    # ------------------------------------------------- monthly logs (never one ever-growing file)
    def append_monthly(self, prefix: str, rows: Iterable[dict], when_key: str) -> int:
        """Append rows to `<prefix>/YYYY-MM.jsonl`, the month taken from each row's `when_key` (an ISO time).
        GitHub refuses files over 100 MiB, so no log may grow forever in one file."""
        by_month: dict[str, list[dict]] = {}
        for r in rows:
            month = str(r.get(when_key) or "")[:7]
            if len(month) != 7 or month[4] != "-":
                month = datetime.now(timezone.utc).strftime("%Y-%m")
            by_month.setdefault(month, []).append(r)
        return sum(self.append_jsonl(f"{prefix}/{m}.jsonl", rs) for m, rs in sorted(by_month.items()))

    def read_monthly(self, prefix: str, months: int = 3) -> list[dict]:
        """Rows of the last `months` monthly files under `prefix` (oldest first)."""
        d = self.root / prefix
        if not d.is_dir():
            return []
        out: list[dict] = []
        for p in self.monthly_files(prefix, months):
            out.extend(self.read_jsonl(p.relative_to(self.root).as_posix()))
        return out

    def monthly_files(self, prefix: str, months: int | None = None) -> list[Path]:
        """The monthly .jsonl files under `prefix`, in either form (a closed month is gzipped to YYYY-MM.jsonl.gz by
        apply_retention), oldest month first; `months` keeps the last N months. A month found in both forms (a late
        append beside its .gz, folded in at the next retention) gives both files, the .gz first."""
        d = self.root / prefix
        if not d.is_dir():
            return []
        files = list(d.glob("*.jsonl")) + list(d.glob("*.jsonl.gz"))
        files.sort(key=lambda p: (p.name.split(".")[0], p.suffix != ".gz"))
        keep = sorted({p.name.split(".")[0] for p in files})
        if months is not None:
            keep = keep[-months:] if months > 0 else []
        keep_set = set(keep)
        return [p for p in files if p.name.split(".")[0] in keep_set]

    def append_scores(self, rows: Iterable[dict]) -> int:
        """Scored forecasts, compact (no driver strings), one file per target month: learn/scores/YYYY-MM.jsonl."""
        keep = [{k: r[k] for k in SCORE_FIELDS if k in r} for r in rows]
        return self.append_monthly("learn/scores", keep, "target")

    def read_scores(self, months: int = 3) -> list[dict]:
        self.migrate_scores()
        return self.read_monthly("learn/scores", months)

    def migrate_scores(self) -> int:
        """One-time move of the old single learn/scores.jsonl into monthly files (compacted). Returns rows moved."""
        old = self.root / "learn" / "scores.jsonl"
        if not old.exists():
            return 0
        rows = self.read_jsonl("learn/scores.jsonl")
        n = self.append_scores(rows)
        old.unlink()
        return n

    def large_files(self, warn_bytes: int = 40 * 2**20) -> list[dict]:
        """Data files at or over `warn_bytes` (GitHub warns at 50 MiB and refuses pushes with a file over 100 MiB)."""
        out = []
        for p in self.root.rglob("*"):
            if ".git" in p.parts or not p.is_file():
                continue
            size = p.stat().st_size
            if size >= warn_bytes:
                out.append({"file": p.relative_to(self.root).as_posix(), "mb": round(size / 2**20, 1)})
        return sorted(out, key=lambda x: -x["mb"])

    def size_bytes(self) -> int:
        """The data branch's working tree, without .git."""
        return sum(p.stat().st_size for p in self.root.rglob("*") if p.is_file() and ".git" not in p.parts)

    def read_jsonl(self, rel: str) -> list[dict]:
        """The JSON objects of a .jsonl (or .jsonl.gz) file, in order. A line that is not a JSON object (a torn
        append, a union merge's half line, a bare `null`, `[...]` or number) is skipped and counted: callers index
        rows by key, so one stray non-object used to crash them. The count is kept in `self.jsonl_skipped[rel]` and
        each such file is named once in `self.warnings` (fail open, never quietly: F23)."""
        p = self.root / rel
        if not p.exists():
            return []
        out: list[dict] = []
        bad = 0
        opener = (lambda: gzip.open(p, "rt", encoding="utf-8")) if p.suffix == ".gz" else (lambda: p.open("r", encoding="utf-8"))
        try:
            with opener() as f:
                for line in f:
                    line = line.strip()
                    if not line:
                        continue
                    try:
                        row = json.loads(line)
                    except json.JSONDecodeError:
                        bad += 1
                        continue
                    if isinstance(row, dict):
                        out.append(row)
                    else:
                        bad += 1
        except (UnicodeDecodeError, EOFError, OSError, zlib.error) as exc:   # a cut-off .gz or a garbled byte
            bad += 1
            msg = f"{rel} ends unreadably ({type(exc).__name__}): kept the {len(out)} rows before it"
            if msg not in self.warnings:
                self.warnings.append(msg)
        if bad:
            skipped = self.__dict__.setdefault("jsonl_skipped", {})
            skipped[rel] = bad
            msg = f"{rel}: skipped {bad} line(s) that are not JSON objects"
            if not any(w.startswith(f"{rel}: skipped ") for w in self.warnings):
                self.warnings.append(msg)
        return out

    # --------------------------------------------------------------------- hourly
    def hourly_path(self, house: int, ts: datetime) -> Path:
        return self.root / "hourly" / str(house) / ts.strftime("%Y-%m") / f"{ts.strftime('%Y-%m-%d')}.csv"

    def append_hourly(self, house: int, ts: datetime, stats: pd.DataFrame, sales: pd.DataFrame | None,
                      gap_h: float | None = None, columns: list[str] | None = None) -> int:
        """Append one snapshot's rows; `columns` (COMPACT_HOURLY_COLUMNS for a compact house) keeps fewer."""
        if stats is None or stats.empty:
            return 0
        df = hourly_rows(stats, sales, ts, gap_h)
        p = self.hourly_path(house, ts)
        self._append_csv(p, df, list(columns) if columns else HOURLY_COLUMNS)
        return len(df)

    def load_hourly(self, house: int, days: int = 21, items: Iterable[int] | None = None, end: datetime | None = None,
                    columns: Iterable[str] | None = None) -> pd.DataFrame:
        """The house's hourly rows of the last `days` days (a closed day may be gzipped: both forms are read). With
        `columns` only those are read (ts and item always), which is what makes six other houses cheap to load."""
        end = end or datetime.now(timezone.utc)
        want = None if columns is None else ["ts", "item"] + [c for c in columns if c not in ("ts", "item")]
        frames = []
        for i in range(days + 1):
            d = end - timedelta(days=i)
            p = self.hourly_path(house, d)
            for q in (p.with_name(p.name + ".gz"), p):
                if q.exists():
                    f = self._read_csv(q, want or HOURLY_COLUMNS, usecols=want)
                    if f is not None and not f.empty:
                        frames.append(f)
        if not frames:
            return pd.DataFrame(columns=want or HOURLY_COLUMNS)
        df = _numbers(pd.concat(frames, ignore_index=True), want or HOURLY_COLUMNS, "ts")
        if items is not None:
            items = set(int(i) for i in items)
            df = df[df["item"].isin(items)]
        df["ts"] = pd.to_datetime(df["ts"], utc=True, format="%Y-%m-%dT%H:%MZ", errors="coerce")
        df = df.dropna(subset=["ts"]).drop_duplicates(["ts", "item"], keep="last").sort_values(["item", "ts"])
        return df.reset_index(drop=True)

    # ---------------------------------------------------------------------- daily
    def daily_path(self, house: int, day: str) -> Path:
        return self.root / "daily" / str(house) / f"{day[:7]}.csv"

    def append_daily(self, house: int, rows: pd.DataFrame) -> int:
        if rows is None or rows.empty:
            return 0
        rows = rows.reindex(columns=DAILY_COLUMNS)
        n = 0
        for month, g in rows.groupby(rows["day"].astype(str).str.slice(0, 7)):
            gz = self.root / "daily" / str(house) / f"{month}.csv.gz"
            if gz.exists():      # a closed, compressed month (a late close or a rebuild): rewrite it compressed
                old = self._read_csv(gz, DAILY_COLUMNS)
                out = g if old is None or old.empty else pd.concat([old, g], ignore_index=True)
                self._write_csv(gz, out.reindex(columns=DAILY_COLUMNS), compression="gzip")
            else:
                self._append_csv(self.root / "daily" / str(house) / f"{month}.csv", g, DAILY_COLUMNS)
            n += len(g)
        return n

    def daily_days(self, house: int, month: str) -> set[str]:
        """The market days that have rows in this house's daily file for `month` (YYYY-MM)."""
        p = self.root / "daily" / str(house) / f"{month}.csv"
        gz = p.with_suffix(".csv.gz")
        src = gz if gz.exists() else p
        if not src.exists():
            return set()
        try:
            return set(pd.read_csv(src, usecols=["day"])["day"].dropna().astype(str))
        except Exception:  # noqa: BLE001  (a torn line, an old header: read it the forgiving way)
            old = self._read_csv(src, DAILY_COLUMNS)
            return set() if old is None or old.empty else set(old["day"].dropna().astype(str))

    def put_daily(self, house: int, rows: pd.DataFrame) -> int:
        """A closed day's rows. Appended, which is the normal close and leaves the file's other lines alone; put in
        place of the day's rows when the file already has that day (a day closed a second time, a repair from the
        release). Closing a day twice never doubles it."""
        if rows is None or rows.empty:
            return 0
        day = rows["day"].astype(str)
        have: set[str] = set()
        for month in sorted(set(day.str.slice(0, 7))):
            have |= self.daily_days(house, month)
        again = day.isin(have)
        return self.replace_daily(house, rows[again]) + self.append_daily(house, rows[~again])

    def replace_daily(self, house: int, rows: pd.DataFrame) -> int:
        """Replace the rows of these days (a rebuild from the archive), keeping every other day."""
        if rows is None or rows.empty:
            return 0
        rows = rows.reindex(columns=DAILY_COLUMNS)
        n = 0
        for month, g in rows.groupby(rows["day"].astype(str).str.slice(0, 7)):
            p = self.root / "daily" / str(house) / f"{month}.csv"
            gz = p.with_suffix(".csv.gz")
            src = gz if gz.exists() else p
            old = self._read_csv(src, DAILY_COLUMNS) if src.exists() else None
            keep = old[~old["day"].astype(str).isin(set(g["day"].astype(str)))] if old is not None and not old.empty else None
            out = g if keep is None or keep.empty else pd.concat([keep, g], ignore_index=True)
            out = out.sort_values(["day", "item"]).reindex(columns=DAILY_COLUMNS)
            self._write_csv(src if src.exists() else p, out, compression="gzip" if src == gz else None)
            n += len(g)
        return n

    # ------------------------------------------------- retention (F08): the data branch must not grow forever
    def apply_retention(self, today: str, hourly_keep_days: int = 60, learn_keep_months: int = 3,
                        gzip_hourly: Iterable[int] = ()) -> dict:
        """Keep the working tree bounded:
        * hourly rows older than `hourly_keep_days` leave git (every item's hourly rows are in the release archive)
        * the hourly days of the houses in `gzip_hourly` (every hourly house but the primary) are gzipped once
          they're over (UTC days before the market day `today`: no snapshot writes to them again; loaders read both)
        * a month of daily rows (and of listing fates, learn/fates/, and own listings) is gzipped once it's over
          (closed months never change; loaders read both)
        * a month of forecasts (learn/forecasts and a shadow's learn/forecasts_<model>: ~34 MB a month, near the 40 MB file warning)
          is gzipped once it's over, like daily rows, and so is a shadow's learn/scores_<model> month; learn/scores
          months older than `learn_keep_months` are gzipped.
          Every reader takes both forms (Store.monthly_files / read_monthly)
        Returns what was done. Idempotent."""
        from datetime import date as _date

        t = _date.fromisoformat(today)
        cutoff = (t - timedelta(days=hourly_keep_days)).isoformat()
        removed = 0
        hdir = self.root / "hourly"
        for p in sorted(hdir.glob("*/*/*.csv*")) if hdir.exists() else []:
            if p.name[:10] < cutoff:
                p.unlink()
                removed += 1
        for p in sorted((self.root / "gear" / "hourly").glob("*/*/*.csv*")):     # the gear watch's raw rows too
            if p.name[:10] < cutoff:
                p.unlink()
        for d in sorted(hdir.glob("*/*")) if hdir.exists() else []:
            if d.is_dir() and not any(d.iterdir()):
                d.rmdir()
        zipped = 0
        for h in sorted({int(x) for x in gzip_hourly}):
            for p in sorted((hdir / str(h)).glob("*/*.csv")) if (hdir / str(h)).exists() else []:
                if p.stem[:10] < today:
                    if p.with_name(p.name + ".gz").exists():   # a late append beside a gzipped day: fold it in
                        old = self._read_csv(p.with_name(p.name + ".gz"), HOURLY_COLUMNS)
                        new = self._read_csv(p, HOURLY_COLUMNS)
                        both = pd.concat([f for f in (old, new) if f is not None], ignore_index=True)
                        cols = [c for c in both.columns if both[c].notna().any() or c in ("ts", "item")]
                        self._write_csv(p.with_name(p.name + ".gz"), both[cols], compression="gzip")
                        p.unlink()
                    else:
                        self._gzip(p)
                    zipped += 1
        this_month = today[:7]
        ddir = self.root / "daily"
        fdir = self.root / "learn" / "fates"      # the hourly listing fates (fates.py): the same rule as daily rows
        odir = self.root / "learn" / "own_listings"   # his own listings hour by hour (own_hours.py): the same rule
        months = ((sorted(ddir.glob("*/*.csv")) if ddir.exists() else []) + (sorted(fdir.glob("*/*.csv")) if fdir.exists() else [])
                  + (sorted(odir.glob("*.csv")) if odir.exists() else []))
        for p in months:
            if p.stem < this_month and t.day >= 3:      # give the month's last day two days to close
                self._gzip(p)
                zipped += 1
        old_month = (t.replace(day=1) - timedelta(days=31 * (learn_keep_months - 1))).strftime("%Y-%m")
        # forecasts are logged under the month they were made in, so a month is never written again once it's over
        # (the 3rd: as for daily rows, a run still finishing the month's last day can't meet its file gone)
        closed = this_month if t.day >= 3 else (t.replace(day=1) - timedelta(days=1)).strftime("%Y-%m")
        for sub, before in (("learn/forecasts", closed), ("learn/forecasts_v2", closed), ("learn/forecasts_v3", closed),
                            ("learn/forecasts_legacy", closed), ("learn/scores", old_month),
                            # a shadow's scores (only ever read by read_monthly): a v3 shadow's month is ~55 MB plain
                            # (research/studies/2026-12-14-v3-shadow-readiness.md), gzipped once it's over
                            ("learn/scores_v2", closed), ("learn/scores_v3", closed), ("learn/scores_legacy", closed)):
            for p in sorted((self.root / sub).glob("*.jsonl")) if (self.root / sub).exists() else []:
                if p.stem < before:
                    self._gzip_jsonl(p)
                    zipped += 1
        return {"hourly_removed": removed, "gzipped": zipped}

    @classmethod
    def _gzip_jsonl(cls, p: Path) -> None:
        """_gzip for an append-only .jsonl: a .gz already beside it (a late append to a closed month) keeps its lines
        and gets the plain file's after them, instead of being overwritten."""
        gz = p.with_name(p.name + ".gz")
        if not gz.exists():
            cls._gzip(p)
            return
        with gzip.open(gz, "rb") as f:
            old = f.read()
        if old and not old.endswith(b"\n"):
            old += b"\n"
        tmp = gz.with_name(gz.name + ".tmp")
        with tmp.open("wb") as raw, gzip.GzipFile(fileobj=raw, mode="wb", compresslevel=9, mtime=0) as dst:
            dst.write(old + p.read_bytes())
        os.replace(tmp, gz)
        p.unlink()

    @staticmethod
    def _gzip(p: Path) -> None:
        gz = p.with_name(p.name + ".gz")
        tmp = gz.with_name(gz.name + ".tmp")
        with p.open("rb") as src, tmp.open("wb") as raw, gzip.GzipFile(fileobj=raw, mode="wb", compresslevel=9, mtime=0) as dst:
            dst.write(src.read())
        os.replace(tmp, gz)
        p.unlink()

    def load_daily(self, house: int, months: int = 24) -> pd.DataFrame:
        d = self.root / "daily" / str(house)
        if not d.exists():
            return pd.DataFrame(columns=DAILY_COLUMNS)
        files = sorted(list(d.glob("*.csv")) + list(d.glob("*.csv.gz")), key=lambda p: p.name.split(".")[0])[-months:]
        frames = []
        for p in files:
            f = self._read_csv(p, DAILY_COLUMNS)
            if f is not None and not f.empty:
                frames.append(f)
        if not frames:
            return pd.DataFrame(columns=DAILY_COLUMNS)
        df = _numbers(pd.concat(frames, ignore_index=True), DAILY_COLUMNS, "day")
        day = pd.to_datetime(df["day"], format="%Y-%m-%d", errors="coerce")
        df = df[day.notna()].drop_duplicates(["day", "item"], keep="last")
        return df.sort_values(["item", "day"]).reset_index(drop=True)

    # ------------------------------------------------- robust CSV (F20)
    def _read_csv(self, p: Path, columns: list[str], usecols: list[str] | None = None) -> pd.DataFrame | None:
        """Read by header; a bad line costs that line (recorded in self.warnings), never the whole file. With
        `usecols` only those columns are read (the ones a file lacks come back blank)."""
        keep = None if usecols is None else set(usecols)
        uc = None if keep is None else (lambda c: c in keep)
        src: Any = p
        try:
            df = pd.read_csv(p, usecols=uc)
        except pd.errors.EmptyDataError:
            return None
        except (pd.errors.ParserError, OSError, EOFError, zlib.error) as exc:
            self.warnings.append(f"{p.relative_to(self.root).as_posix() if p.is_relative_to(self.root) else p.name}: "
                                 f"skipped bad lines ({str(exc)[:120]})")
            if p.suffix == ".gz" and isinstance(exc, (OSError, EOFError, zlib.error)):
                # a gzipped day cut short or garbled (a killed retention pass): the lines before the damage are read;
                # a zlib error used to stop the forecast step, a cut-off file cost the whole day (fuzz, Dec 2, 2026)
                src = io.StringIO(_gz_prefix(p))
            try:
                df = pd.read_csv(src, usecols=uc, on_bad_lines="skip", engine="python")
            except Exception:
                return None
        extra = [c for c in df.columns if c not in columns]
        return df.reindex(columns=list(columns) + extra)

    def _write_csv(self, p: Path, df: pd.DataFrame, compression: str | None = None) -> None:
        p.parent.mkdir(parents=True, exist_ok=True)
        tmp = p.with_name(p.name + ".tmp")
        if compression == "gzip":
            df.to_csv(tmp, index=False, compression={"method": "gzip", "mtime": 0})
        else:
            df.to_csv(tmp, index=False)
        os.replace(tmp, p)

    def append_rows(self, p: Path, df: pd.DataFrame, columns: list[str]) -> None:
        """Append rows to a derived CSV on the data branch under its own header (the torn-line and old-schema care
        of the hourly files). For modules that keep their own files, like fates.record."""
        self._append_csv(Path(p), df, columns)

    def _append_csv(self, p: Path, df: pd.DataFrame, columns: list[str]) -> None:
        """Append rows under the file's own header. A file from an older schema is upgraded (rewritten with the
        new columns, old rows blank there); a torn last line from a crashed run is cut off first."""
        p.parent.mkdir(parents=True, exist_ok=True)
        df = df.reindex(columns=columns)
        if not p.exists() or p.stat().st_size == 0:
            self._write_csv(p, df)
            return
        with p.open("rb") as fh:
            header = fh.readline().decode("utf-8", "replace").rstrip("\r\n").split(",")
            fh.seek(0, os.SEEK_END)
            size = fh.tell()
            fh.seek(max(0, size - 1))
            last = fh.read(1)
        if last != b"\n":                       # a torn last line: drop it before appending after it
            data = p.read_bytes()
            cut = data.rfind(b"\n") + 1
            with p.open("r+b") as fh:
                fh.truncate(cut)
            self.warnings.append(f"{p.name}: dropped a torn last line")
        if header == list(columns):
            df.to_csv(p, mode="a", header=False, index=False)
            return
        if set(columns) <= set(header):          # the file has every column and more (an older, wider schema):
            df.reindex(columns=header).to_csv(p, mode="a", header=False, index=False)   # append under its header
            return
        old = self._read_csv(p, columns)
        merged = df if old is None or old.empty else pd.concat([old, df], ignore_index=True)
        self._write_csv(p, merged.reindex(columns=list(columns) + [c for c in merged.columns if c not in columns]))

    # ------------------------------------------------- cache: previous snapshot (CSV, never pickles: F14)
    def save_prev(self, house: int, df: pd.DataFrame, ts: datetime) -> None:
        p = self.cache / f"prev_{house}.csv.gz"
        tmp = self.cache / f"prev_{house}.csv.gz.tmp"
        df.to_csv(tmp, index=False, compression="gzip")
        os.replace(tmp, p)
        # the time too goes aside first: a torn or empty .ts made load_prev drop the whole baseline
        t = self.cache / f"prev_{house}.ts"
        t_tmp = t.with_name(t.name + ".tmp")
        t_tmp.write_text(ts.isoformat(), encoding="utf-8")
        os.replace(t_tmp, t)

    def load_prev(self, house: int) -> tuple[pd.DataFrame | None, datetime | None]:
        p = self.cache / f"prev_{house}.csv.gz"
        t = self.cache / f"prev_{house}.ts"
        if not p.exists() or not t.exists():
            return None, None   # (an old prev_*.pkl is ignored on purpose: a cache must not run code)
        try:
            return pd.read_csv(p), datetime.fromisoformat(t.read_text(encoding="utf-8").strip())
        except Exception:
            return None, None

    # ---------------------------------------------- the day's archive -> daily rows (F13)
    def archive_path(self, house: int, day: str) -> Path:
        return self.cache / f"archive_{house}_{day}.csv.gz"

    def append_archive_rows(self, house: int, day: str, rows: pd.DataFrame) -> Path:
        """All-items rows of one snapshot (prices and sales), for the long-term archive (uploaded to a release when
        the day closes) and for the day's daily rows, which are computed from it at the close."""
        p = self.archive_path(house, day)
        cols = list(HOURLY_COLUMNS)
        if p.exists():
            # rows go under the header the day's file was started with: a column added to the schema mid-day would
            # give later rows one field more than the header, and the reader skips such lines (a day's sales lost)
            try:
                with gzip.open(p, "rt", encoding="utf-8") as f:
                    head = f.readline().rstrip("\r\n").split(",")
                if "ts" in head and "item" in head:
                    cols = head
            except (OSError, EOFError):
                pass
        old = b""
        if p.exists():
            old = p.read_bytes()
            if not _gzip_complete(old):
                # a torn member at the end (a run killed mid-append before appends were atomic, a full disk):
                # every member after it would be unreadable too, and the day's daily rows read nothing. Keep the
                # complete lines and go on from there.
                text = _gunzip_salvage(old)
                self.warnings.append(f"{p.name}: repaired a torn archive ({len(text.splitlines())} lines kept)")
                old = gzip.compress(text.encode("utf-8"), mtime=0) if text else b""
        buf = io.StringIO()
        rows.reindex(columns=cols).to_csv(buf, header=not old, index=False)
        # one more gzip member, written next to the file and moved over it: a run killed mid-write leaves the
        # archive as it was, never with half a member at its end
        tmp = p.with_name(p.name + ".tmp")
        tmp.write_bytes(old + gzip.compress(buf.getvalue().encode("utf-8"), mtime=0))
        os.replace(tmp, p)
        return p

    def close_days(self, house: int, current_day: str, book_items: set[int] | None = None) -> list[pd.DataFrame]:
        """Daily rows for every archived day of this house before `current_day` not closed yet (normally just
        yesterday). The archive file stays in the cache until archive.upload_closed_days() has uploaded it. With
        `book_items`, that day's order-book shape for those items goes to learn/book/<house>/<day>.csv.gz too."""
        rec_p = self.cache / f"closed_{house}.json"
        try:
            closed = set(json.loads(rec_p.read_text(encoding="utf-8")))
        except (OSError, ValueError):
            closed = set()
        out = []
        for p in sorted(self.cache.glob(f"archive_{house}_*.csv.gz")):
            day = p.name[len(f"archive_{house}_"): -len(".csv.gz")]
            if day >= current_day or day in closed:
                continue
            rows = daily_from_archive(p, day)
            if rows is not None and not rows.empty:
                out.append(rows)
            if book_items:
                try:        # derived extra: a failure here must never cost the day's rows or the snapshot
                    book = book_from_archive(p, day, book_items)
                    if book is not None and not book.empty:
                        dest = self.root / "learn" / "book" / str(house) / f"{day}.csv.gz"
                        dest.parent.mkdir(parents=True, exist_ok=True)
                        tmp = dest.with_name(dest.name + ".tmp")
                        # no timestamp in the gzip header: a day closed again writes the same bytes, not a new
                        # binary for git to keep (Nov 30: three closes of Nov 29, three copies of the file)
                        book.to_csv(tmp, index=False, compression={"method": "gzip", "mtime": 0})
                        os.replace(tmp, dest)
                except Exception as exc:  # noqa: BLE001
                    self.warnings.append(f"book {house} {day}: {type(exc).__name__}")
            closed.add(day)
        if out or closed:
            keep = sorted(closed)[-60:]
            rec_p.write_text(json.dumps(keep), encoding="utf-8")
        return out

    # --------------------------------------------------------- static metadata
    def load_items_meta(self) -> dict[int, dict]:
        """One row per id, the newest line winning, with one exception: a line that only says Blizzard's API has no
        such item ("missing") does not hide what another source knows about it. The older row stays and carries
        `api_missing`, the day the API was asked ("" before lines carried a day). Until Nov 29 the marker won, and
        2,932 items listed on the auction house, nearly all gear the item API does not serve, lost their names: 1,266
        of the Market page's 3,000 rows read "item N" and the owner's Magefist Gloves were "item 12977" on his sell
        list."""
        meta: dict[int, dict] = {}
        for r in self.read_jsonl("static/items.jsonl"):
            try:
                i = int(r["id"])
            except (KeyError, TypeError, ValueError):
                continue
            old = meta.get(i)
            if r.get("missing") and old is not None and old.get("name") and not old.get("missing"):
                meta[i] = {**{k: v for k, v in old.items() if k != "api_missing"}, "api_missing": str(r.get("fetched") or "")}
                continue
            meta[i] = r
        return meta

    def add_items_meta(self, rows: list[dict]) -> int:
        return self.append_jsonl("static/items.jsonl", rows)


def _gz_prefix(p: Path) -> str:
    """The text of a damaged .gz up to its last whole line before the damage ("" when nothing is readable)."""
    out, raw = bytearray(), p.read_bytes()
    d = zlib.decompressobj(31)          # a gzip stream; fed a little at a time, so the damage costs only its own part
    try:
        for k in range(0, len(raw), 1024):
            out += d.decompress(raw[k:k + 1024])
            if d.eof:
                break
    except zlib.error:
        pass
    return bytes(out[: out.rfind(b"\n") + 1]).decode("utf-8", "replace")


def _numbers(df: pd.DataFrame, columns: list[str], key: str) -> pd.DataFrame:
    """Every column of the schema but the time key read as a number, and only rows with a whole item id. A torn line
    (a writer killed mid-append, the next append glued onto it), a merge-conflict marker or a word where a number
    belongs made the whole column text, and the market view's median failed on it; "1e400" or "inf" read as an
    infinite price that no step could round. Such a cell is blank now, as an unknown is everywhere else."""
    df = df.copy()
    for c in columns:
        if c == key or c not in df.columns:
            continue
        if not pd.api.types.is_numeric_dtype(df[c]):
            df[c] = pd.to_numeric(df[c], errors="coerce")
        if pd.api.types.is_float_dtype(df[c]):
            df[c] = df[c].where(np.isfinite(df[c]))
    item = df["item"]
    ok = item.notna() & (item > 0) & (item % 1 == 0)
    if not ok.all():
        df = df[ok]
    df["item"] = df["item"].astype("int64")
    return df


def hourly_rows(stats: pd.DataFrame, sales: pd.DataFrame | None, ts: datetime, gap_h: float | None,
                sold_out: bool = False) -> pd.DataFrame:
    """One snapshot's rows in the hourly schema. Without a sales diff (first snapshot, a gap over 6 hours) the
    sales columns are -1: unknown, never 0. With `sold_out`, items that sold out completely this hour (in the sales
    diff, no longer listed) get a row too, with blank prices: the archive keeps every sale."""
    df = stats.copy()
    has_sales = sales is not None and gap_h is not None and gap_h > 0
    if has_sales and not sales.empty:
        have = [c for c in ("sold_lo", "sold_hi", "new_qty", "sold_sure") if c in sales.columns]
        df = df.join(sales[have], how="outer" if sold_out else "left")
    for c in ("sold_lo", "sold_hi", "new_qty", "sold_sure"):
        if not has_sales or (c == "sold_sure" and c not in sales.columns):   # an estimate without the certain part
            df[c] = -1
        elif c not in df.columns:
            df[c] = 0
        df[c] = df[c].fillna(0).astype(np.int64)
    df["gap_h"] = round(float(gap_h), 2) if has_sales else -1
    df.index.name = "item"
    df = df.reset_index()
    df.insert(0, "ts", ts.strftime("%Y-%m-%dT%H:%MZ"))
    return df.reindex(columns=HOURLY_COLUMNS)


BOOK_COLUMNS = ["day", "item", "obs", "min_high", "n_avg", "p10_avg", "p25_avg", "p50_avg", "d5_avg", "d10_avg",
                "d25_avg", "cost10_avg"]


def _gzip_complete(data: bytes) -> bool:
    """Whether every gzip member in `data` is whole (decompressed a megabyte at a time and thrown away)."""
    pos, n, step = 0, len(data), 1 << 20
    while pos < n:
        d = zlib.decompressobj(16 + zlib.MAX_WBITS)
        i = pos
        try:
            while not d.eof and i < n:
                d.decompress(data[i:i + step])
                i = min(n, i + step)
        except zlib.error:
            return False
        if not d.eof:
            return False
        pos = i - len(d.unused_data)
    return True


def _gunzip_salvage(data: bytes) -> str:
    """The complete lines of a gzip file whose end is torn: every whole member, and the whole lines of the first
    broken one. (Python's gzip, and pandas with it, raise on such a file and return nothing at all.)"""
    out: list[bytes] = []
    pos = 0
    while pos < len(data):
        d = zlib.decompressobj(16 + zlib.MAX_WBITS)
        try:
            out.append(d.decompress(data[pos:]))
        except zlib.error:
            break
        if not d.eof:
            break
        pos = len(data) - len(d.unused_data)
    text = b"".join(out)
    return text[: text.rfind(b"\n") + 1].decode("utf-8", "replace")


def _read_archive(path: Path | str) -> pd.DataFrame | None:
    """A day's archive, forgiving: a torn end costs the torn snapshot, not the day. The same snapshot appended
    twice (a forced re-run, a run whose cache was saved twice) counts once."""
    try:
        a = pd.read_csv(path, compression="gzip", on_bad_lines="skip")
    except pd.errors.EmptyDataError:
        return None
    except (OSError, EOFError, zlib.error):
        try:
            text = _gunzip_salvage(Path(path).read_bytes())
            a = pd.read_csv(io.StringIO(text), on_bad_lines="skip") if text else None
        except (OSError, pd.errors.EmptyDataError):
            return None
        if a is None:
            return None
    if "ts" in a and "item" in a:
        # a forced re-collect of the same snapshot appends a second row with gap 0, so its sales are unknown (-1):
        # where a snapshot repeats, the row that measured sales wins over one that did not
        if "sold_lo" in a:
            measured = pd.to_numeric(a["sold_lo"], errors="coerce").fillna(-1) >= 0
            a = a.assign(_m=measured).sort_values("_m", kind="stable").drop(columns="_m")
        a = a.drop_duplicates(["ts", "item"], keep="last").sort_index()
    return a


def book_from_archive(path: Path | str, day: str, items: set[int] | None = None) -> pd.DataFrame | None:
    """One market day's order-book shape per item, from that day's archive of every snapshot: derived data, kept for
    good after the hourly rows (raw, 30 days) are gone. The day's highest lowest buyout (with min_low/min_med in the
    daily rows: the intraday range), and the averages of the listings count, the quantity-weighted 10th/25th/50th
    percentile prices, the units within 5/10/25% of the lowest and the cost of those within 10%."""
    a = _read_archive(path)
    if a is None or a.empty or "item" not in a:
        return None
    for c in ("qty", "min", "n", "p10", "p25", "p50", "d5", "d10", "d25", "cost10"):
        a[c] = pd.to_numeric(a[c], errors="coerce") if c in a else np.nan
    listed = a[a["qty"].fillna(0) > 0]
    if items is not None:
        listed = listed[listed["item"].isin(list(items))]
    if listed.empty:
        return None
    g = listed.groupby("item")
    out = pd.DataFrame({"obs": g["ts"].nunique(), "min_high": g["min"].max()})
    for c in ("n", "p10", "p25", "p50", "d5", "d10", "d25", "cost10"):
        out[f"{c}_avg"] = g[c].mean()
    out = out.round(1)
    out["obs"] = out["obs"].astype(np.int64)
    out["day"] = day
    out.index.name = "item"
    return out.reset_index().reindex(columns=BOOK_COLUMNS)


def daily_from_archive(path: Path | str, day: str) -> pd.DataFrame | None:
    """A market day's daily rows from its archive (every snapshot of every item): typical prices, the median lowest
    buyout, real supply, and sales over the hours that were actually measured (`hours_covered`)."""
    a = _read_archive(path)
    if a is None or a.empty or "item" not in a:
        return None
    if "gap_h" not in a:   # archived before gap_h existed: each measured snapshot covered about an hour
        a["gap_h"] = np.where(pd.to_numeric(a["sold_lo"], errors="coerce").fillna(-1) >= 0, 1.0, -1.0)
    for c in ("min", "mkt", "p50", "qty", "n", "d25", "sold_lo", "sold_hi", "new_qty", "gap_h", "sold_sure"):
        a[c] = pd.to_numeric(a[c], errors="coerce") if c in a else np.nan
    snaps = a.drop_duplicates("ts")[["ts", "gap_h"]]
    hours = float(snaps.loc[snaps["gap_h"] > 0, "gap_h"].sum())
    listed = a[a["qty"].fillna(0) > 0]
    g = listed.groupby("item")
    # the day's typical prices leave out an hour priced more than 10x the item's median hour: a swept book that left
    # only a joke listing (9,999,999,999c) for an hour put Dense Sharpening Stone's mean market value at 55,555g
    # (house 111, Dec 1); the median hour and the lowest listing are not touched by it
    typical = listed[listed["mkt"] <= 10 * g["mkt"].transform("median")]
    tg = typical.groupby("item")
    out = pd.DataFrame({
        "obs": g["ts"].nunique(),
        "min_low": g["min"].min(),
        "mkt_avg": tg["mkt"].mean(),
        "mkt_last": listed.sort_values("ts").groupby("item")["mkt"].last(),
        "p50_avg": tg["p50"].mean(),
        "qty_avg": g["qty"].mean(),
        "qty_max": g["qty"].max(),
        "n_avg": g["n"].mean(),
        "min_med": g["min"].median(),
        "d25_avg": g["d25"].mean(),
    })
    known = a[a["sold_lo"] >= 0]
    sg = known.groupby("item")
    sales = pd.DataFrame({"sold_lo": sg["sold_lo"].sum(), "sold_hi": sg["sold_hi"].sum(), "new_qty": sg["new_qty"].sum()})
    out = out.join(sales, how="outer")
    if hours <= 0:
        out[["sold_lo", "sold_hi", "new_qty"]] = -1
    else:
        out[["sold_lo", "sold_hi", "new_qty"]] = out[["sold_lo", "sold_hi", "new_qty"]].fillna(0)
    # certain sales: summed over the snapshots that measured them (a day archived before the column existed has none)
    sure = known[known["sold_sure"] >= 0]
    if hours > 0 and len(sure):
        out["sold_sure"] = sure.groupby("item")["sold_sure"].sum().reindex(out.index).fillna(0)
    else:
        out["sold_sure"] = -1
    out["obs"] = out["obs"].fillna(0)
    out["hours_covered"] = round(hours, 2)
    for c in ("min_low", "mkt_avg", "mkt_last", "p50_avg", "qty_avg", "qty_max", "min_med", "d25_avg"):
        out[c] = out[c].round()
    out["n_avg"] = out["n_avg"].round(1)
    for c in ("obs", "sold_lo", "sold_hi", "new_qty", "sold_sure"):
        out[c] = out[c].astype(np.int64)
    out["day"] = day
    out.index.name = "item"
    return out.reset_index().reindex(columns=DAILY_COLUMNS)


def _json_default(o: Any) -> Any:
    if isinstance(o, (np.integer,)):
        return int(o)
    if isinstance(o, (np.floating,)):
        return None if np.isnan(o) else float(o)
    if isinstance(o, (datetime,)):
        return o.isoformat()
    if isinstance(o, (set, frozenset)):
        return sorted(o)
    raise TypeError(f"not JSON serializable: {type(o)}")
