"""The gear watch: the pieces players look for, by the hour, each random suffix apart.

Owner, Dec 26, 2026: "I also want the top 10 items any player might want for that slot per level tracked. We need our
eyes on that data more than any other gear". `config/gear_watch.csv` is that list: every tradeable piece that ranks in
the first ten of its slot for some class setup at some level from 1 to 60 (`uses`: in how many of those lists, `best`:
its best place). It is made outside the pipeline, from Forever's item stats and a simulator (docs/DATA.md "gear/").

**Random suffixes.** An auction of Blizzard's item endpoint names its suffix: `item.bonus_lists` holds one id of the
range below ("of Healing" 12735, "of the Tiger" 12727; `config/gear_suffixes.csv`). Read Dec 26, 2026 on house 114:
52,828 of 176,564 listings carry one. The rest of the pipeline keys a listing by its base item, so its price of
"Councillor's Pants" is the cheapest of every suffix; here each suffix has its own rows.

Files on the data branch, for the primary house only:
- `gear/hourly/<house>/<YYYY-MM>/<YYYY-MM-DD>.csv` (UTC days, 30 days like every raw row, gzipped once over): one row
  per item and suffix **when it changed** since the snapshot before; the first snapshot of a day writes all of them, so
  a day reads on its own. A row with item 0 marks each snapshot (its `n`: the watched listings in all).
- `gear/daily/<house>/<YYYY-MM>.csv` (kept for good, derived): one row a day per item and suffix.

`gone` counts the listings that left since the snapshot before and could not have run out (their time left was not
SHORT): bought or cancelled, the API does not say which. Nothing here feeds the forecast, the alerts or the bets.
"""

from __future__ import annotations

import csv
import os
import zlib
from datetime import datetime, timedelta, timezone
from functools import lru_cache
from pathlib import Path

import pandas as pd

HOURLY_COLUMNS = ["ts", "item", "sfx", "n", "min", "p50", "new", "gone"]
DAILY_COLUMNS = ["day", "item", "sfx", "hours", "snapshots", "min_low", "min_med", "n_avg", "new", "gone"]
TS_FMT = "%Y-%m-%dT%H:%MZ"
MAX_GAP_H = 6.0         # a longer gap between snapshots: what came and went in it is unknown (blank)
WATCH_FILE = "gear_watch.csv"
SUFFIX_FILE = "gear_suffixes.csv"


# ------------------------------------------------------------------------------------------------ the list
def config_dir() -> Path:
    from .config import Paths

    return Paths().config


def load_watch(cfg: Path) -> dict[tuple[int, int], dict]:
    """(item, suffix id or 0) -> {uses, best, req, slot} from config/gear_watch.csv; {} without the file.

    The file is read once until it changes (30,000 lines, asked for at every snapshot); callers do not edit the dict."""
    p = Path(cfg) / WATCH_FILE
    try:
        st = p.stat()
    except FileNotFoundError:
        return {}
    return _read_watch(p, st.st_mtime_ns, st.st_size)


@lru_cache(maxsize=2)
def _read_watch(p: Path, mtime_ns: int, size: int) -> dict[tuple[int, int], dict]:
    with p.open(encoding="utf-8", newline="") as fh:
        return {(int(r["item"]), int(r["sfx"])): {"uses": int(r["uses"]), "best": int(r["best"]),
                                                  "req": int(r["req"]), "slot": r["slot"]} for r in csv.DictReader(fh)}


def load_suffixes(cfg: Path) -> dict[int, str]:
    p = Path(cfg) / SUFFIX_FILE
    if not p.exists():
        return {}
    with p.open(encoding="utf-8", newline="") as fh:
        return {int(r["sfx"]): r["name"] for r in csv.DictReader(fh)}


# ------------------------------------------------------------------------------------------------ a snapshot
def suffix_of(item: object, suffixes: set[int] | dict[int, str]) -> int:
    """The random suffix an auction's item object names, or 0."""
    b = item.get("bonus_lists") if isinstance(item, dict) else None
    for x in b if isinstance(b, list) else []:
        if isinstance(x, int) and x in suffixes:
            return x
    return 0


def listings(payload: dict | None, items: set[int], suffixes: set[int] | dict[int, str]) -> pd.DataFrame:
    """The watched pieces' listings with a buyout: id, item, sfx, unit, tl."""
    rows = payload.get("auctions") if isinstance(payload, dict) else None
    out = []
    for a in rows if isinstance(rows, list) else []:
        try:
            it = a["item"]
            i = int(it["id"])
            if i not in items or not a.get("buyout"):
                continue
            q = max(1, int(a.get("quantity", 1) or 1))
            out.append((int(a["id"]), i, suffix_of(it, suffixes), int(a["buyout"]) // q, str(a.get("time_left", ""))))
        except (KeyError, TypeError, ValueError):
            continue
    return pd.DataFrame(out, columns=["id", "item", "sfx", "unit", "tl"])


def summarize(df: pd.DataFrame) -> pd.DataFrame:
    """n, min and p50 (the median listing's price) per (item, sfx)."""
    g = df.groupby(["item", "sfx"])["unit"]
    return pd.DataFrame({"n": g.size(), "min": g.min(), "p50": g.quantile(0.5, interpolation="lower")})


def rows_for(prev: pd.DataFrame | None, curr: pd.DataFrame, full: bool, counted: bool = True) -> pd.DataFrame:
    """The rows this snapshot writes. `prev` None: nothing to compare with, everything is written and new/gone stay
    blank. `full`: write unchanged pieces too (a day's first snapshot). `counted` False: the gap was too long for
    new/gone to mean anything."""
    now = summarize(curr)
    if prev is None:
        out = now.assign(new=None, gone=None)
    else:
        was = summarize(prev)
        out = now.reindex(now.index.union(was.index))
        out["n"] = out["n"].fillna(0)
        same = (out["n"] == was["n"].reindex(out.index)) & (out["min"] == was["min"].reindex(out.index))
        if counted:
            ids, old = set(curr["id"]), set(prev["id"])
            new = curr[~curr["id"].isin(old)].groupby(["item", "sfx"]).size()
            left = prev[~prev["id"].isin(ids) & (prev["tl"] != "SHORT")].groupby(["item", "sfx"]).size()
            out["new"] = new.reindex(out.index).fillna(0)
            out["gone"] = left.reindex(out.index).fillna(0)
            same &= (out["new"] == 0) & (out["gone"] == 0)
        else:
            out["new"] = out["gone"] = None
        if not full:
            out = out[~same]
    out = out.reset_index()
    for c in ("n", "min", "p50", "new", "gone"):
        out[c] = pd.to_numeric(out[c]).astype("Int64")
    return out


# ------------------------------------------------------------------------------------------------ files
def hourly_path(store, house: int, day: str) -> Path:
    return store.root / "gear" / "hourly" / str(house) / day[:7] / f"{day}.csv"


def daily_path(store, house: int, day: str) -> Path:
    return store.root / "gear" / "daily" / str(house) / f"{day[:7]}.csv"


def _load_prev(store, house: int) -> tuple[pd.DataFrame | None, datetime | None]:
    p = store.cache / f"gear_prev_{house}.csv.gz"
    try:
        df = pd.read_csv(p, dtype={"tl": str}, keep_default_na=False)
        ts = datetime.strptime(str(df["ts"].iloc[0]), TS_FMT).replace(tzinfo=timezone.utc)
        return df.drop(columns="ts"), ts
    except Exception:       # noqa: BLE001  no cache, or a damaged one: start afresh
        return None, None


def _save_prev(store, house: int, df: pd.DataFrame, ts: datetime) -> None:
    p = store.cache / f"gear_prev_{house}.csv.gz"
    tmp = p.with_name(p.name + ".tmp")
    df.assign(ts=ts.strftime(TS_FMT)).to_csv(tmp, index=False, compression="gzip")
    os.replace(tmp, p)


def record(store, house: int, payload: dict, ts: datetime, cfg: Path | None = None, keep_days: int = 30) -> int | None:
    """Write this snapshot's rows, close days that are over, drop raw days past `keep_days`. Rows written; None when
    there is no list.

    The previous listings live in the run cache, the rows on the data branch, and either can be the older one after a
    failed run. A snapshot the files already have is not written again, and a cache that is not exactly the files'
    last snapshot (or was made with another list) is not compared with: prices are then written whole, `new` and
    `gone` stay blank."""
    cfg = cfg or config_dir()
    watch, suffixes = load_watch(cfg), load_suffixes(cfg)
    if not watch:
        return None
    curr = listings(payload, {i for i, _ in watch}, suffixes)
    if curr.empty:
        return 0
    sig = zlib.crc32(repr(sorted({i for i, _ in watch})).encode())
    prev, prev_ts = _load_prev(store, house)
    state, last = current(store, house)
    stamp = ts.strftime(TS_FMT)
    if last is not None and stamp <= last:      # already in the files
        if stamp == last:
            _save_prev(store, house, curr.assign(sig=sig), ts)
        return 0
    if prev is None or last != prev_ts.strftime(TS_FMT) or "sig" not in prev or int(prev["sig"].iloc[0]) != sig:
        prev, prev_ts = None, None
    day = ts.strftime("%Y-%m-%d")
    p = hourly_path(store, house, day)
    gap = None if prev_ts is None else (ts - prev_ts).total_seconds() / 3600
    out = rows_for(prev, curr, full=not p.exists(), counted=gap is not None and gap <= MAX_GAP_H)
    if prev is None and p.exists():             # what the day's file still shows but is no longer listed
        away = state.set_index(["item", "sfx"]).index.difference(curr.set_index(["item", "sfx"]).index)
        out = pd.concat([out, away.to_frame(index=False).assign(n=0)], ignore_index=True)
    mark = pd.DataFrame([{"item": 0, "sfx": 0, "n": len(curr)}])
    out = pd.concat([mark, out], ignore_index=True).reindex(columns=HOURLY_COLUMNS[1:])
    out.insert(0, "ts", ts.strftime(TS_FMT))
    store.append_rows(p, out, HOURLY_COLUMNS)
    _save_prev(store, house, curr.assign(sig=sig), ts)
    close_days(store, house, day, keep_days)
    return len(out)


def day_rows(df: pd.DataFrame, day: str) -> pd.DataFrame:
    """One UTC day's hourly rows as daily rows. A piece keeps its last written price until a row changes it, so a row
    counts for every snapshot up to its next one: `snapshots` of `hours` (the day's snapshots) had it listed, `min_med`
    is the median lowest price over those."""
    stamps = sorted(df["ts"].unique())
    at = {t: n for n, t in enumerate(stamps)}
    out = []
    for (item, sfx), g in df[df["item"] != 0].sort_values("ts").groupby(["item", "sfx"], sort=True):
        pos = [at[t] for t in g["ts"]] + [len(stamps)]
        prices, listed = [], 0
        for n, (cnt, low) in enumerate(zip(g["n"], g["min"])):
            span = pos[n + 1] - pos[n]
            if cnt and cnt > 0 and low == low:
                prices += [int(low)] * span
                listed += int(cnt) * span
        if not prices:
            continue
        prices.sort()
        out.append({"day": day, "item": int(item), "sfx": int(sfx), "hours": len(stamps), "snapshots": len(prices),
                    "min_low": prices[0], "min_med": prices[(len(prices) - 1) // 2],
                    "n_avg": round(listed / len(stamps), 2), "new": int(g["new"].fillna(0).sum()),
                    "gone": int(g["gone"].fillna(0).sum())})
    return pd.DataFrame(out, columns=DAILY_COLUMNS)


def close_days(store, house: int, today: str, keep_days: int = 30) -> list[str]:
    """Daily rows from every finished plain day, which is then gzipped; raw days older than `keep_days` go."""
    done = []
    root = store.root / "gear" / "hourly" / str(house)
    cutoff = (datetime.strptime(today, "%Y-%m-%d") - timedelta(days=keep_days)).strftime("%Y-%m-%d")
    for p in sorted(root.glob("*/*.csv")):
        day = p.stem
        if day >= today:
            continue
        rows = day_rows(pd.read_csv(p), day)
        d = daily_path(store, house, day)
        have = set(pd.read_csv(d, usecols=["day"])["day"].astype(str)) if d.exists() else set()
        if day not in have and not rows.empty:
            store.append_rows(d, rows, DAILY_COLUMNS)
        store._gzip(p)
        done.append(day)
    if int(today[8:]) >= 3:
        for p in (store.root / "gear" / "daily" / str(house)).glob("*.csv"):
            if p.stem < today[:7]:
                store._gzip(p)
    drop_old(store, cutoff)
    return done


def drop_old(store, cutoff: str) -> int:
    """Raw gear rows of days before `cutoff` leave the tree (Store.apply_retention calls it too, so the 30 days hold
    when nothing is being recorded)."""
    old = [p for p in (store.root / "gear" / "hourly").glob("*/*/*.csv*") if p.name[:10] < cutoff]
    for p in old:
        p.unlink()
    return len(old)


# ------------------------------------------------------------------------------------------------ reading
def current(store, house: int) -> tuple[pd.DataFrame, str | None]:
    """Each watched piece as the newest day's rows leave it: item, sfx, n, min, p50, ts (its last change); and the
    newest snapshot's time."""
    files = sorted((store.root / "gear" / "hourly" / str(house)).glob("*/*.csv*"), key=lambda p: p.name[:10])
    if not files:
        return pd.DataFrame(columns=["item", "sfx", "n", "min", "p50", "ts"]), None
    df = pd.read_csv(files[-1])
    last = str(df["ts"].max())
    df = df[df["item"] != 0].sort_values("ts").drop_duplicates(["item", "sfx"], keep="last")
    return df[df["n"] > 0][["item", "sfx", "n", "min", "p50", "ts"]].reset_index(drop=True), last


def usual(store, house: int, days: int = 14) -> pd.DataFrame:
    """The median daily `min_med` of the last `days` daily days, how many of them listed it (`days`), and listings
    gone a day (`gone_day`), per (item, sfx)."""
    files = sorted((store.root / "gear" / "daily" / str(house)).glob("*.csv*"))[-2:]
    if not files:
        return pd.DataFrame(columns=["item", "sfx", "usual", "days", "gone_day"])
    d = pd.concat([pd.read_csv(p) for p in files], ignore_index=True)
    keep = sorted(d["day"].unique())[-days:]
    g = d[d["day"].isin(keep)].groupby(["item", "sfx"])
    return pd.DataFrame({"usual": g["min_med"].median(), "days": g.size(),
                         "gone_day": g["gone"].sum() / len(keep)}).reset_index()


def table(store, house: int, cfg: Path | None = None, names: dict[int, str] | None = None) -> tuple[pd.DataFrame, str | None]:
    """What is listed now, joined to the list (uses, best, req, slot), its names and its usual price."""
    cfg = cfg or config_dir()
    watch, sfx = load_watch(cfg), load_suffixes(cfg)
    cur, ts = current(store, house)
    w = pd.DataFrame([{"item": k[0], "sfx": k[1], **v} for k, v in watch.items()],
                     columns=["item", "sfx", "uses", "best", "req", "slot"])
    t = cur.merge(w, on=["item", "sfx"], how="inner").merge(usual(store, house), on=["item", "sfx"], how="left")
    t["ratio"] = t["min"] / t["usual"]
    t["name"] = [f"{(names or {}).get(int(i)) or i}{' ' + sfx[int(s)] if int(s) in sfx else ''}" for i, s in zip(t["item"], t["sfx"])]
    return t.sort_values(["uses", "item", "sfx"], ascending=[False, True, True]).reset_index(drop=True), ts
