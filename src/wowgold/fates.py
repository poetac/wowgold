"""Listing fates: what happened to every listing between two hourly snapshots, as counts (measurement only).

Each collection holds the previous snapshot (every auction with its id) and the new one, and the sales count
(snapshot.diff_snapshots) reads them and keeps only its per-item totals. Only the first two raw snapshots of each
market day are kept (on house 114), so anything about how posting goes (does a listing matched at the lowest price
sell first, how soon is a post undercut, how often do sellers pull their listings) rested on one raw hour a day.
This module keeps that hour's answer for every hour on every collected house, as counts in a few dozen cells: no
listing, price or item id is stored (docs/DATA.md, `learn/fates/`).

A listing of the earlier snapshot ends the hour in exactly one of six fates. The book of each good is walked the
way a buyer meets it (cheapest first and, at an equal price, the newest listing first: the highest id), as the
sales count walks it:
  taken    gone, in the run of listings at the front of the walk that were all touched (up to and including the
           first one that is still there with fewer units): what the sales count calls sold, or sold-or-expired
  partial  still there with fewer units: somebody bought part of it (only a purchase does that)
  pulled   gone from behind the walk with LONG or VERY_LONG time left: cancelled by its seller
  lapsed   gone from behind the walk with SHORT or MEDIUM time left (under 2 hours): expired, or cancelled
  passed   untouched, and a listing posted in the hour now stands ahead of it in the buyers' order (priced under
           it, or at its price: the newer one goes first): matched or undercut
  stood    untouched, and nothing new ahead of it
Listings posted in the hour are counted as `born`, in the cell their price and place in the new book put them in.

A cell is (kind, band, pos, age):
  kind  c (commodity: bought by quantity) or i (an item auction: gear, one per listing)
  band  the price against the good's lowest listing in the earlier snapshot: lt1 (under it: only a new listing can
        be), eq1 (at it), le1.05, le1.2, le2, gt2; `none` for a new listing of a good that had none
  pos   place in the buyers' order of its own snapshot: 1, 2-5, 6+
  age   fresh (posted in the hour before the earlier snapshot), old, or ? (not known: the snapshot before that was
        not seen); a born listing is fresh
Listings dearer than 1.2 times the lowest are pooled (pos and age `*`): nobody buys there within the hour, and
the file stays small (about 40 cells an hour on the largest house; docs/DATA.md).
"""

from __future__ import annotations

import json
import os
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd


FATES = ("taken", "partial", "pulled", "lapsed", "passed", "stood")
KEYS = ["kind", "band", "pos", "age"]
COUNTS = ["n", "units"] + [f"{f}_{x}" for f in FATES for x in ("n", "u")] + ["born_n", "born_u"]
COLUMNS = ["ts", "gap_h"] + KEYS + COUNTS
TS_FMT = "%Y-%m-%dT%H:%MZ"
BAND_EDGES = ((1.05, "le1.05"), (1.2, "le1.2"), (2.0, "le2"))
POS_EDGES = ((1, "1"), (5, "2-5"))
DEEP = ("le2", "gt2")    # bands pooled over pos and age


def _band(unit: np.ndarray, low: np.ndarray) -> np.ndarray:
    out = np.full(len(unit), "gt2", dtype=object)
    ok = ~np.isnan(low)
    r = np.where(ok, unit / np.where(ok, low, 1.0), np.nan)
    for edge, name in reversed(BAND_EDGES):
        out[ok & (r <= edge)] = name
    out[ok & (unit == low)] = "eq1"
    out[ok & (unit < low)] = "lt1"
    out[~ok] = "none"
    return out


def _pos(rank: np.ndarray) -> np.ndarray:
    out = np.full(len(rank), "6+", dtype=object)
    for edge, name in reversed(POS_EDGES):
        out[rank <= edge] = name
    return out


def _cells(kind: np.ndarray, band: np.ndarray, pos: np.ndarray, age) -> pd.DataFrame:
    """The cell keys of some listings; the deep bands pooled over pos and age."""
    deep = np.isin(band, DEEP)
    pos = np.array(pos, dtype=object)
    age = np.full(len(band), age, dtype=object) if isinstance(age, str) else np.array(age, dtype=object)
    pos[deep] = "*"
    age[deep] = "*"
    return pd.DataFrame({"kind": kind, "band": band, "pos": pos, "age": age})


def _buyers_order(df: pd.DataFrame) -> pd.DataFrame:
    """The listings sorted the way a buyer meets them, with their 1-based place in their good's book (`rank`)."""
    d = df.sort_values(["item", "unit", "id"], ascending=[True, True, False], kind="mergesort").reset_index(drop=True)
    d["rank"] = d.groupby("item", sort=False).cumcount().to_numpy() + 1
    return d


def listing_fates(prev: pd.DataFrame, curr: pd.DataFrame, fresh_above: int | None = None) -> pd.DataFrame:
    """One hour's listing fates as counts per cell (module docstring): columns KEYS + COUNTS, cells with nothing in
    them left out. `fresh_above` is the highest listing id of the snapshot before `prev` (ids only grow): listings
    of `prev` above it were posted in that hour. Without it their age is `?`."""
    if prev is None or curr is None or prev.empty or curr.empty:
        return pd.DataFrame(columns=KEYS + COUNTS)
    cols = ["id", "item", "qty", "unit", "tl", "kind"]
    p = _buyers_order(prev[cols])
    c = curr[cols]
    cur_qty = c.set_index("id")["qty"]
    qty_c = p["id"].map(cur_qty)
    gone = qty_c.isna().to_numpy()
    qty_c = qty_c.fillna(0).to_numpy(dtype=np.int64)
    qty = p["qty"].to_numpy(dtype=np.int64)
    part = ~gone & (qty_c < qty)
    untouched = ~gone & ~part
    # the walk stops at the first listing still there, untouched or partly taken (a partial fill ends it)
    stop = (~gone).astype(np.int64)
    before = p.assign(_s=stop).groupby("item", sort=False)["_s"].cumsum().to_numpy() - stop
    front = before == 0
    born = c[~c["id"].isin(p["id"])]
    born_min = born.groupby("item")["unit"].min()
    bmin = p["item"].map(born_min).to_numpy(dtype=float)
    passed = untouched & ~np.isnan(bmin) & (bmin <= p["unit"].to_numpy())

    fate = np.full(len(p), "stood", dtype=object)
    fate[passed] = "passed"
    fate[part] = "partial"
    short = p["tl"].astype(str).isin(("SHORT", "MEDIUM")).to_numpy()
    fate[gone & ~front & ~short] = "pulled"
    fate[gone & ~front & short] = "lapsed"
    fate[gone & front] = "taken"

    low = p.groupby("item", sort=False)["unit"].transform("min").to_numpy(dtype=float)
    if fresh_above is None:
        age = np.full(len(p), "?", dtype=object)
    else:
        age = np.where(p["id"].to_numpy() > int(fresh_above), "fresh", "old").astype(object)
    # the units each listing had when the hour began (a partly taken one: what was taken is in its own fate)
    cells = _cells(p["kind"].astype(str).to_numpy(), _band(p["unit"].to_numpy(dtype=float), low),
                   _pos(p["rank"].to_numpy()), age).assign(fate=fate, q=np.where(part, qty - qty_c, qty))
    cells["one"] = 1
    whole = cells.assign(q=qty).groupby(KEYS, sort=True)[["one", "q"]].sum().rename(columns={"one": "n", "q": "units"})
    by = cells.groupby(KEYS + ["fate"], sort=True)[["one", "q"]].sum().unstack("fate", fill_value=0)
    out = whole
    for f in FATES:
        n = by[("one", f)] if ("one", f) in by.columns else 0
        u = by[("q", f)] if ("q", f) in by.columns else 0
        out[f"{f}_n"] = n
        out[f"{f}_u"] = u

    if len(born):
        b = _buyers_order(c)
        b = b[~b["id"].isin(p["id"])]
        plow = p.groupby("item")["unit"].min()
        blow = b["item"].map(plow).to_numpy(dtype=float)
        bc = _cells(b["kind"].astype(str).to_numpy(), _band(b["unit"].to_numpy(dtype=float), blow),
                    _pos(b["rank"].to_numpy()), "fresh").assign(born_n=1, born_u=b["qty"].to_numpy(dtype=np.int64))
        out = out.join(bc.groupby(KEYS, sort=True)[["born_n", "born_u"]].sum(), how="outer")
    else:
        out["born_n"] = 0
        out["born_u"] = 0
    out = out.reindex(columns=COUNTS).fillna(0).astype(np.int64).reset_index()
    return out[KEYS + COUNTS]


def summary(cells: pd.DataFrame) -> dict:
    """Totals of one or more hours' cells: listings and units at the start, each fate, and listings posted."""
    if cells is None or cells.empty:
        return {k: 0 for k in COUNTS}
    return {k: int(cells[k].sum()) for k in COUNTS}


# ------------------------------------------------------------------------------------- recording (collect_house)
def path(store, house: int, ts: datetime) -> Path:
    return store.root / "learn" / "fates" / str(house) / f"{ts.strftime('%Y-%m')}.csv"


def _age_state(store, house: int) -> Path:
    return store.cache / f"fates_{house}.json"


def _last_stamp(p: Path, tail: int = 1 << 16) -> str | None:
    """The newest `ts` in a fates file, read from its end only (rows go in in time order)."""
    if not p.exists():
        return None
    with p.open("rb") as fh:
        fh.seek(0, os.SEEK_END)
        size = fh.tell()
        fh.seek(max(0, size - tail))
        lines = fh.read().decode("utf-8", "replace").splitlines()
    stamps = [ln.split(",", 1)[0] for ln in lines if len(ln) > 17 and ln[:2] == "20" and ln[4] == "-"]
    return max(stamps) if stamps else None


def record(store, house: int, prev: pd.DataFrame, curr: pd.DataFrame, prev_ts: datetime, ts: datetime,
           gap_h: float) -> int:
    """Append one hour's cells to `learn/fates/<house>/<YYYY-MM>.csv` (an hour already there is skipped) and keep
    the id line that dates the next hour's listings (run cache, `fates_<house>.json`). Returns rows written.
    The caller passes only a pair the sales count trusted: a fresh baseline at most six hours old."""
    ts = ts.astimezone(timezone.utc) if ts.tzinfo else ts.replace(tzinfo=timezone.utc)
    prev_ts = prev_ts.astimezone(timezone.utc) if prev_ts.tzinfo else prev_ts.replace(tzinfo=timezone.utc)
    stamp, prev_stamp = ts.strftime(TS_FMT), prev_ts.strftime(TS_FMT)
    sp = _age_state(store, house)
    fresh_above = None
    try:
        st = json.loads(sp.read_text(encoding="utf-8")) if sp.exists() else {}
        if isinstance(st, dict) and st.get("ts") == prev_stamp and isinstance(st.get("floor"), int):
            fresh_above = st["floor"]
    except (OSError, ValueError):
        pass
    # the next hour's "fresh" listings are those above the highest id of this hour's earlier snapshot
    tmp = sp.with_name(sp.name + ".tmp")
    tmp.write_text(json.dumps({"ts": stamp, "floor": int(prev["id"].max())}), encoding="utf-8")
    os.replace(tmp, sp)

    p = path(store, house, ts)
    last = _last_stamp(p)
    if last is not None and last >= stamp:
        return 0
    cells = listing_fates(prev, curr, fresh_above)
    if cells.empty:
        return 0
    cells.insert(0, "gap_h", round(float(gap_h), 2))
    cells.insert(0, "ts", stamp)
    store.append_rows(p, cells, COLUMNS)
    return int(len(cells))


def load(store, house: int, months: list[str]) -> pd.DataFrame:
    """The cells of these months (YYYY-MM) of one house, plain or gzipped, each hour once."""
    frames = []
    for m in months:
        base = store.root / "learn" / "fates" / str(house) / f"{m}.csv"
        for f in (base.with_name(base.name + ".gz"), base):
            if f.exists():
                try:
                    frames.append(pd.read_csv(f))
                except (pd.errors.EmptyDataError, pd.errors.ParserError, OSError, EOFError):
                    continue
    if not frames:
        return pd.DataFrame(columns=COLUMNS)
    return pd.concat(frames, ignore_index=True).drop_duplicates(["ts"] + KEYS, keep="last").reset_index(drop=True)
