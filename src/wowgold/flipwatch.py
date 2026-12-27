"""Merchant-flip watch list: the items that keep getting listed under what a merchant pays.

Every hourly snapshot of the primary house is checked for listings under a trusted merchant price
(snapshot.merchant_flips, called by collect.write_flips). `learn/flips/<house>/<YYYY-MM>.csv` keeps each flip seen
(derived data, kept for good): the snapshot time, the item, the units and listings under the price, the cheapest,
the merchant price and the profit on all of them. A snapshot with no flips leaves one row with item 0, so the
history also says how many times we looked.

Until Dec 27 this fed a watch list, the addon's "Search flips" and "Sell flips", and flip alerts. The owner removed
them all (Dec 27, "Remove flips entirely"): a real flip was still listed one hour later 1-3% of the time, so no
alert reached him in time. The record is kept so the question can be measured again.
"""
from __future__ import annotations

from datetime import datetime, timedelta, timezone

import pandas as pd

COLUMNS = ["ts", "item", "name", "vendor", "cheapest", "units", "listings", "profit"]
TS_FMT = "%Y-%m-%dT%H:%MZ"


def _path(store, house: int, month: str):
    return store.root / "learn" / "flips" / str(house) / f"{month}.csv"


def record(store, flips: pd.DataFrame, names: dict[int, str], ts: datetime, house: int) -> int:
    """Append one snapshot's flips (merchant_flips' trusted list, not the suspect one). Returns rows written; a
    snapshot already recorded is skipped."""
    ts = ts.astimezone(timezone.utc) if ts.tzinfo else ts.replace(tzinfo=timezone.utc)
    stamp = ts.strftime(TS_FMT)
    path = _path(store, house, ts.strftime("%Y-%m"))
    if path.exists():
        try:
            seen = set(pd.read_csv(path, usecols=["ts"])["ts"].astype(str))
        except (ValueError, KeyError, pd.errors.EmptyDataError):
            seen = set()
        if stamp in seen:
            return 0
    rows = []
    for item, r in (flips if flips is not None else pd.DataFrame()).iterrows():
        rows.append({"ts": stamp, "item": int(item), "name": str(names.get(int(item)) or f"item {int(item)}")[:60],
                     "vendor": int(r["vendor"]), "cheapest": int(r["cheapest"]), "units": int(r["units"]),
                     "listings": int(r["listings"]), "profit": int(round(float(r["profit"])))})
    if not rows:
        rows = [{"ts": stamp, "item": 0, "name": "", "vendor": 0, "cheapest": 0, "units": 0, "listings": 0, "profit": 0}]
    path.parent.mkdir(parents=True, exist_ok=True)
    new = not path.exists()
    pd.DataFrame(rows, columns=COLUMNS).to_csv(path, mode="a", header=new, index=False)
    return len(rows)


def load(store, house: int, now: datetime, days: float = 14) -> pd.DataFrame:
    """The flips seen in the last `days`, with the item-0 rows that mark empty looks."""
    now = now.astimezone(timezone.utc) if now.tzinfo else now.replace(tzinfo=timezone.utc)
    start = now - timedelta(days=days)
    months = sorted({start.strftime("%Y-%m"), now.strftime("%Y-%m")})
    frames = []
    for m in months:
        p = _path(store, house, m)
        if p.exists():
            try:
                frames.append(pd.read_csv(p))
            except (pd.errors.EmptyDataError, pd.errors.ParserError):
                continue
    if not frames:
        return pd.DataFrame(columns=COLUMNS)
    h = pd.concat(frames, ignore_index=True)
    when = pd.to_datetime(h["ts"], format=TS_FMT, utc=True, errors="coerce")
    return h[(when >= start) & (when <= now)].reset_index(drop=True)
