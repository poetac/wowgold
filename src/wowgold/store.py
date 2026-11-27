"""Storage on the `data` branch (checked out at Paths.data) plus the run cache (Paths.cache).

Design rules (docs/DATA.md):
  * append-only text files, so git's delta compression keeps history small
  * hourly rows only for tracked items (<= tracking.max_hourly_items per house)
  * daily rollups for every item on every collected house
  * big or volatile state (previous snapshot, today's accumulator) lives in the run cache, never in git
"""

from __future__ import annotations

import gzip
import io
import json
import os
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Iterable

import numpy as np
import pandas as pd

HOURLY_COLUMNS = [
    "ts", "item", "n", "qty", "min", "mkt", "p10", "p25", "p50", "d5", "d10", "d25", "cost10",
    "sold_lo", "sold_hi", "new_qty",
]
DAILY_COLUMNS = [
    "day", "item", "obs", "min_low", "mkt_avg", "mkt_last", "p50_avg", "qty_avg", "qty_max", "n_avg",
    "sold_lo", "sold_hi", "new_qty",
]
ACC_COLUMNS = ["obs", "min_low", "mkt_sum", "mkt_last", "p50_sum", "qty_sum", "qty_max", "n_sum", "sold_lo", "sold_hi", "new_qty"]


class Store:
    def __init__(self, data_root: Path, cache_root: Path):
        self.root = Path(data_root)
        self.cache = Path(cache_root)
        self.root.mkdir(parents=True, exist_ok=True)
        self.cache.mkdir(parents=True, exist_ok=True)

    # ------------------------------------------------------------------ json state
    def read_json(self, rel: str, default: Any = None) -> Any:
        p = self.root / rel
        if not p.exists():
            return default
        try:
            return json.loads(p.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            return default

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

    def read_jsonl(self, rel: str) -> list[dict]:
        p = self.root / rel
        if not p.exists():
            return []
        out = []
        with p.open("r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if line:
                    try:
                        out.append(json.loads(line))
                    except json.JSONDecodeError:
                        continue
        return out

    # --------------------------------------------------------------------- hourly
    def hourly_path(self, house: int, ts: datetime) -> Path:
        return self.root / "hourly" / str(house) / ts.strftime("%Y-%m") / f"{ts.strftime('%Y-%m-%d')}.csv"

    def append_hourly(self, house: int, ts: datetime, stats: pd.DataFrame, sales: pd.DataFrame | None) -> int:
        if stats is None or stats.empty:
            return 0
        df = stats.copy()
        if sales is not None and not sales.empty:
            df = df.join(sales[["sold_lo", "sold_hi", "new_qty"]], how="left")
        for c in ("sold_lo", "sold_hi", "new_qty"):
            if c not in df.columns:
                df[c] = -1  # -1 = unknown (no previous snapshot)
            df[c] = df[c].fillna(0).astype(np.int64)
        df = df.reset_index()
        df.insert(0, "ts", ts.strftime("%Y-%m-%dT%H:%MZ"))
        df = df[HOURLY_COLUMNS]
        p = self.hourly_path(house, ts)
        p.parent.mkdir(parents=True, exist_ok=True)
        header = not p.exists()
        df.to_csv(p, mode="a", header=header, index=False)
        return len(df)

    def load_hourly(self, house: int, days: int = 21, items: Iterable[int] | None = None, end: datetime | None = None) -> pd.DataFrame:
        end = end or datetime.now(timezone.utc)
        frames = []
        for i in range(days + 1):
            d = end - timedelta(days=i)
            p = self.hourly_path(house, d)
            if p.exists():
                try:
                    frames.append(pd.read_csv(p))
                except (pd.errors.EmptyDataError, pd.errors.ParserError):
                    continue
        if not frames:
            return pd.DataFrame(columns=HOURLY_COLUMNS)
        df = pd.concat(frames, ignore_index=True)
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
        rows = rows[DAILY_COLUMNS]
        n = 0
        for month, g in rows.groupby(rows["day"].str.slice(0, 7)):
            p = self.root / "daily" / str(house) / f"{month}.csv"
            p.parent.mkdir(parents=True, exist_ok=True)
            g.to_csv(p, mode="a", header=not p.exists(), index=False)
            n += len(g)
        return n

    def load_daily(self, house: int, months: int = 24) -> pd.DataFrame:
        d = self.root / "daily" / str(house)
        if not d.exists():
            return pd.DataFrame(columns=DAILY_COLUMNS)
        files = sorted(d.glob("*.csv"))[-months:]
        frames = []
        for p in files:
            try:
                frames.append(pd.read_csv(p))
            except (pd.errors.EmptyDataError, pd.errors.ParserError):
                continue
        if not frames:
            return pd.DataFrame(columns=DAILY_COLUMNS)
        df = pd.concat(frames, ignore_index=True).drop_duplicates(["day", "item"], keep="last")
        return df.sort_values(["item", "day"]).reset_index(drop=True)

    # ------------------------------------------------- cache: previous snapshot
    def save_prev(self, house: int, df: pd.DataFrame, ts: datetime) -> None:
        p = self.cache / f"prev_{house}.pkl"
        df.to_pickle(p)
        (self.cache / f"prev_{house}.ts").write_text(ts.isoformat())

    def load_prev(self, house: int) -> tuple[pd.DataFrame | None, datetime | None]:
        p = self.cache / f"prev_{house}.pkl"
        t = self.cache / f"prev_{house}.ts"
        if not p.exists() or not t.exists():
            return None, None
        try:
            return pd.read_pickle(p), datetime.fromisoformat(t.read_text().strip())
        except Exception:
            return None, None

    # ---------------------------------------------- cache: today's accumulator
    def accumulate_day(
        self, house: int, day: str, stats: pd.DataFrame, sales: pd.DataFrame | None
    ) -> pd.DataFrame | None:
        """Fold one snapshot into the day's accumulator. Returns closed-day rows when the day rolled over."""
        p = self.cache / f"today_{house}.pkl"
        closed = None
        acc_day, acc = None, None
        if p.exists():
            try:
                acc_day, acc = pd.read_pickle(p)
            except Exception:
                acc_day, acc = None, None
        if acc_day is not None and acc_day != day and acc is not None and not acc.empty:
            closed = finalize_day(acc_day, acc)
            acc = None
        if acc is None or acc_day != day:
            acc = pd.DataFrame(columns=ACC_COLUMNS, dtype="float64")
            acc.index.name = "item"
        s = stats[["min", "mkt", "p50", "qty", "n"]].astype("float64")
        add = pd.DataFrame(index=s.index)
        add["obs"] = 1.0
        add["min_low"] = s["min"]
        add["mkt_sum"] = s["mkt"]
        add["mkt_last"] = s["mkt"]
        add["p50_sum"] = s["p50"]
        add["qty_sum"] = s["qty"]
        add["qty_max"] = s["qty"]
        add["n_sum"] = s["n"]
        if sales is not None and not sales.empty:
            sl = sales.reindex(s.index).fillna(0)
            add["sold_lo"] = sl["sold_lo"].astype("float64")
            add["sold_hi"] = sl["sold_hi"].astype("float64")
            add["new_qty"] = sl["new_qty"].astype("float64")
        else:
            add["sold_lo"] = add["sold_hi"] = add["new_qty"] = 0.0
        if acc.empty:
            acc = add
        else:
            idx = acc.index.union(add.index)
            a = acc.reindex(idx)
            b = add.reindex(idx)
            merged = pd.DataFrame(index=idx)
            for c in ("obs", "mkt_sum", "p50_sum", "qty_sum", "n_sum", "sold_lo", "sold_hi", "new_qty"):
                merged[c] = a[c].fillna(0) + b[c].fillna(0)
            merged["min_low"] = np.fmin(a["min_low"], b["min_low"])
            merged["qty_max"] = np.fmax(a["qty_max"], b["qty_max"])
            merged["mkt_last"] = b["mkt_last"].combine_first(a["mkt_last"])
            acc = merged
        # sales for items that sold out completely this hour are not in stats; add them
        if sales is not None and not sales.empty:
            missing = sales.index.difference(acc.index)
            if len(missing):
                extra = pd.DataFrame(0.0, index=missing, columns=ACC_COLUMNS)
                extra["sold_lo"] = sales.loc[missing, "sold_lo"].astype("float64")
                extra["sold_hi"] = sales.loc[missing, "sold_hi"].astype("float64")
                extra["min_low"] = np.nan
                extra["mkt_last"] = np.nan
                acc = pd.concat([acc, extra])
        acc.index.name = "item"
        pd.to_pickle((day, acc), p)
        return closed

    def flush_day(self, house: int) -> pd.DataFrame | None:
        """Close the current accumulator (used when a run knows the day ended)."""
        p = self.cache / f"today_{house}.pkl"
        if not p.exists():
            return None
        acc_day, acc = pd.read_pickle(p)
        p.unlink()
        return finalize_day(acc_day, acc)

    def append_archive_rows(self, house: int, day: str, rows: pd.DataFrame) -> Path:
        """All-items hourly rows for the long-term archive (uploaded to a release when the day closes)."""
        p = self.cache / f"archive_{house}_{day}.csv.gz"
        buf = io.StringIO()
        rows.to_csv(buf, header=not p.exists(), index=False)
        with gzip.open(p, "at", encoding="utf-8") as f:
            f.write(buf.getvalue())
        return p

    # --------------------------------------------------------- static metadata
    def load_items_meta(self) -> dict[int, dict]:
        meta: dict[int, dict] = {}
        for r in self.read_jsonl("static/items.jsonl"):
            try:
                meta[int(r["id"])] = r
            except (KeyError, ValueError):
                continue
        return meta

    def add_items_meta(self, rows: list[dict]) -> int:
        return self.append_jsonl("static/items.jsonl", rows)


def finalize_day(day: str, acc: pd.DataFrame) -> pd.DataFrame:
    obs = acc["obs"].replace(0, np.nan)
    out = pd.DataFrame(index=acc.index)
    out["day"] = day
    out["obs"] = acc["obs"].fillna(0).astype(np.int64)
    out["min_low"] = acc["min_low"].round()
    out["mkt_avg"] = (acc["mkt_sum"] / obs).round()
    out["mkt_last"] = acc["mkt_last"].round()
    out["p50_avg"] = (acc["p50_sum"] / obs).round()
    out["qty_avg"] = (acc["qty_sum"] / obs).round()
    out["qty_max"] = acc["qty_max"].round()
    out["n_avg"] = (acc["n_sum"] / obs).round(1)
    out["sold_lo"] = acc["sold_lo"].fillna(0).round().astype(np.int64)
    out["sold_hi"] = acc["sold_hi"].fillna(0).round().astype(np.int64)
    out["new_qty"] = acc["new_qty"].fillna(0).round().astype(np.int64)
    out = out.reset_index().rename(columns={"index": "item"})
    return out[DAILY_COLUMNS]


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
