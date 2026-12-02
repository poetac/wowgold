"""His own listings, hour by hour (measurement only; research/AGENDA.md, test G1).

Test G1 scores the sales count against the owner's own listings, the only ones on the house whose seller and end
are both known (his addon logs each post's auction id, the minute each leaves his list, each "sold" and "expired"
mail). The raw release keeps only the first two snapshots of a market day (about 10:26 and 11:26 UTC), and he posts in his
evening for 8 hours, so his listings never left inside that one hour. The hourly collection holds every hour's
previous and current snapshot while it counts sales: this module keeps, for each listing of his in the previous
snapshot, one small row of what that hour did to it and what the sales count put on it.

Only his listings: the ids his addon logged ("posted" events, ledger/events/ on the data branch) on the owner's
house (`game.houses.primary`). His data is public by his choice; no other seller's listing is ever written.

One row per listing of his per counted hour (docs/DATA.md, `learn/own_listings/`): `ts` (the later snapshot),
`gap_h`, `id` (the auction id), `item`, `kind` (c commodity, i item auction), `qty_before`, `qty_after` (0: gone),
`unit` (copper each), `tl_before`, `tl_after` (empty when gone), and `lo, hi, sure`: the units
`snapshot.diff_snapshots` put on that very listing in sold_lo, sold_hi and sold_sure (its `per_listing` count).
"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from pathlib import Path

import pandas as pd

COLUMNS = ["ts", "gap_h", "id", "item", "kind", "qty_before", "qty_after", "unit", "tl_before", "tl_after",
           "lo", "hi", "sure"]
TS_FMT = "%Y-%m-%dT%H:%MZ"
LOOKBACK_H = 50             # the longest listing runs 48 hours: an id logged before that is gone


def path(store, ts: datetime) -> Path:
    return store.root / "learn" / "own_listings" / f"{ts.strftime('%Y-%m')}.csv"


def logged_ids(store, ts: datetime, lookback_h: float = LOOKBACK_H) -> set[int]:
    """The auction ids his addon logged ("posted") in the `lookback_h` hours up to `ts`, from ledger/events/."""
    from .ledger import _event_time

    start = ts - timedelta(hours=lookback_h)
    lo, hi = start.timestamp(), ts.timestamp() + 600
    out: set[int] = set()
    for month in sorted({start.strftime("%Y-%m"), ts.strftime("%Y-%m")}):
        for r in store.read_jsonl(f"ledger/events/{month}.jsonl"):
            if not isinstance(r, dict) or r.get("e") != "posted":
                continue
            t = _event_time(r.get("t"))
            try:
                aid = int(r.get("id"))
            except (TypeError, ValueError):
                continue
            if t is not None and lo <= t <= hi and aid > 0:
                out.add(aid)
    return out


def hour_rows(prev: pd.DataFrame, curr: pd.DataFrame, ids: set[int], per_listing: dict) -> pd.DataFrame:
    """One row per listing of `prev` whose id is in `ids` (module docstring), without ts and gap_h."""
    cols = COLUMNS[2:]
    if prev is None or prev.empty or not ids:
        return pd.DataFrame(columns=cols)
    mine = prev[prev["id"].isin(list(ids))]
    if mine.empty:
        return pd.DataFrame(columns=cols)
    after = curr.drop_duplicates("id").set_index("id") if curr is not None and not curr.empty else pd.DataFrame(columns=["qty", "tl"])
    rows = []
    for r in mine.sort_values("id").itertuples(index=False):
        aid = int(r.id)
        here = aid in after.index
        lo, hi, sure = (per_listing or {}).get(aid, [0, 0, 0])
        rows.append({"id": aid, "item": int(r.item), "kind": str(r.kind), "qty_before": int(r.qty),
                     "qty_after": int(after.at[aid, "qty"]) if here else 0, "unit": int(r.unit),
                     "tl_before": str(r.tl), "tl_after": str(after.at[aid, "tl"]) if here else "",
                     "lo": int(lo), "hi": int(hi), "sure": int(sure)})
    return pd.DataFrame(rows, columns=cols)


def record(store, prev: pd.DataFrame, curr: pd.DataFrame, ts: datetime, gap_h: float, per_listing: dict) -> int:
    """Append one hour's rows to `learn/own_listings/<YYYY-MM>.csv` (an hour already there is skipped). The caller
    passes only a pair the sales count trusted (a fresh baseline) and the `per_listing` dict that count filled.
    Returns rows written."""
    from .fates import _last_stamp

    ts = ts.astimezone(timezone.utc) if ts.tzinfo else ts.replace(tzinfo=timezone.utc)
    stamp = ts.strftime(TS_FMT)
    ids = logged_ids(store, ts)
    if not ids:
        return 0
    rows = hour_rows(prev, curr, ids, per_listing)
    if rows.empty:
        return 0
    p = path(store, ts)
    last = _last_stamp(p)
    if last is not None and last >= stamp:
        return 0
    rows.insert(0, "gap_h", round(float(gap_h), 2))
    rows.insert(0, "ts", stamp)
    store.append_rows(p, rows, COLUMNS)
    return int(len(rows))


def load(root: Path | str, months: list[str] | None = None) -> pd.DataFrame:
    """The rows under <root>/learn/own_listings/ (a data branch copy), plain or gzipped, each (ts, id) once.
    `months` (YYYY-MM) narrows it; None reads every month."""
    d = Path(root) / "learn" / "own_listings"
    files = sorted(d.glob("*.csv*")) if d.exists() else []
    frames = []
    for f in files:
        if f.name.endswith(".tmp") or (months is not None and f.name[:7] not in months):
            continue
        try:
            frames.append(pd.read_csv(f, on_bad_lines="skip", keep_default_na=False, dtype={"tl_after": str}))
        except (pd.errors.EmptyDataError, pd.errors.ParserError, OSError, EOFError):
            continue
    if not frames:
        return pd.DataFrame(columns=COLUMNS)
    df = pd.concat(frames, ignore_index=True).reindex(columns=COLUMNS)
    for c in ("id", "item", "qty_before", "qty_after", "unit", "lo", "hi", "sure"):
        df[c] = pd.to_numeric(df[c], errors="coerce")
    df = df.dropna(subset=["id", "qty_before", "qty_after"]).fillna({c: 0 for c in ("item", "unit", "lo", "hi", "sure")})
    df = df.astype({c: "int64" for c in ("id", "item", "qty_before", "qty_after", "unit", "lo", "hi", "sure")})
    df["gap_h"] = pd.to_numeric(df["gap_h"], errors="coerce")
    return df.drop_duplicates(["ts", "id"], keep="last").sort_values(["ts", "id"]).reset_index(drop=True)
