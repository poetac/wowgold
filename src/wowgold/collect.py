"""One collection run: fetch every configured house, aggregate, estimate sales, persist."""

from __future__ import annotations

import logging
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime

import pandas as pd

from .blizzard import BlizzardClient
from .config import HOUSE_NAMES, Paths, Settings, now_utc
from .snapshot import aggregate, combine, diff_snapshots, merchant_flips, parse_auctions, slim
from .store import HOURLY_COLUMNS, Store

log = logging.getLogger(__name__)

MAX_DIFF_GAP_HOURS = 6.0


def _parse_http_date(value: str | None) -> datetime | None:
    if not value:
        return None
    try:
        dt = parsedate_to_datetime(value)
        return dt.astimezone(timezone.utc) if dt.tzinfo else dt.replace(tzinfo=timezone.utc)
    except (TypeError, ValueError):
        return None


def collect_house(
    client: BlizzardClient, store: Store, settings: Settings, house: int, lm_state: dict, tracked: list[int] | set[int], force: bool = False,
    vendor: dict[int, int] | None = None, names: dict[int, str] | None = None,
) -> dict:
    key = str(house)
    prev_lm = lm_state.get(key, {}) if not force else {}
    ruleset = settings.ruleset_id

    r_items = client.auctions(ruleset, house, if_modified_since=prev_lm.get("auctions"))
    r_comm = client.commodities(ruleset, house, if_modified_since=prev_lm.get("commodities"))
    if r_items.not_modified and r_comm.not_modified:
        return {"house": house, "status": "unchanged"}
    # a full book needs both halves; refetch whichever half said "not modified"
    if r_items.not_modified:
        r_items = client.auctions(ruleset, house)
    if r_comm.not_modified:
        r_comm = client.commodities(ruleset, house)
    if r_items.status == 404 and r_comm.status == 404:
        return {"house": house, "status": "missing"}

    snap_ts = max(
        [t for t in (_parse_http_date(r_items.last_modified), _parse_http_date(r_comm.last_modified)) if t] or [now_utc()]
    ).replace(second=0, microsecond=0)

    prev, prev_ts = store.load_prev(house)
    if prev_ts is not None and prev_ts.tzinfo is None:
        prev_ts = prev_ts.replace(tzinfo=timezone.utc)
    if prev_ts is not None and snap_ts <= prev_ts and not force:
        return {"house": house, "status": "same-snapshot", "ts": snap_ts.isoformat()}

    df = combine(parse_auctions(r_items.data, "i"), parse_auctions(r_comm.data, "c"))
    if df.empty:
        return {"house": house, "status": "empty", "ts": snap_ts.isoformat()}
    stats = aggregate(df)
    n_flips = None
    if vendor and house == settings.primary_house:
        n_flips = write_flips(store, df, vendor, names or {}, snap_ts, house)

    sales = None
    gap = None
    if prev is not None and prev_ts is not None:
        gap = (snap_ts - prev_ts).total_seconds() / 3600.0
        if 0 < gap <= MAX_DIFF_GAP_HOURS:
            sales = diff_snapshots(prev, df, gap).per_item

    day = settings.market_day(snap_ts)
    closed = store.accumulate_day(house, day, stats, sales)
    closed_day = None
    if closed is not None and not closed.empty:
        store.append_daily(house, closed)
        closed_day = str(closed["day"].iloc[0])

    hourly_rows = 0
    if house in settings.hourly_houses:
        if tracked:
            tl = list(tracked)
            if house != settings.primary_house:
                tl = tl[: int(settings.get("tracking.secondary_hourly_items", 300))]
            keep = stats.index.intersection(tl)
        else:  # first run: no tracked set yet, keep the biggest markets so history starts immediately
            keep = (stats["mkt"] * stats["qty"]).sort_values(ascending=False).head(600).index
        hourly_rows = store.append_hourly(house, snap_ts, stats.loc[keep], sales)

    # full-resolution archive row set (all items), uploaded as a release asset when the day closes
    arch = stats.copy()
    if sales is not None and not sales.empty:
        arch = arch.join(sales[["sold_lo", "sold_hi", "new_qty"]], how="left")
    for c in ("sold_lo", "sold_hi", "new_qty"):
        if c not in arch.columns:
            arch[c] = -1
        arch[c] = arch[c].fillna(0).astype("int64")
    arch = arch.reset_index()
    arch.insert(0, "ts", snap_ts.strftime("%Y-%m-%dT%H:%MZ"))
    store.append_archive_rows(house, day, arch[HOURLY_COLUMNS])

    store.save_prev(house, slim(df), snap_ts)
    lm_state[key] = {
        "auctions": r_items.last_modified,
        "commodities": r_comm.last_modified,
        "ts": snap_ts.isoformat(),
    }
    listed_value = int((stats["mkt"] * stats["qty"]).sum())
    return {
        "house": house,
        "name": HOUSE_NAMES.get(house, str(house)),
        "status": "ok",
        "ts": snap_ts.isoformat(),
        "auctions": int(len(df)),
        "items": int(len(stats)),
        "listed_value_copper": listed_value,
        "gap_hours": gap,
        "sales_estimated": sales is not None,
        "hourly_rows": hourly_rows,
        "closed_day": closed_day,
        "flips": n_flips,
        "_stats": stats,  # in-memory only (used by the tracked-set refresh), stripped before writing
    }


def write_flips(store: Store, df: pd.DataFrame, vendor: dict[int, int], names: dict[int, str], ts: datetime,
                house: int, margin: float = 0.05) -> int:
    """state/flips.json: listings under a trusted merchant price in this snapshot (the Quest Log, Discord and the
    addon read it), plus the items whose vendor price the market contradicts (for the addon to check)."""
    flips, suspect = merchant_flips(df, vendor, margin=margin)

    def rows(g: pd.DataFrame, n: int) -> list[dict]:
        out = []
        for item, r in g.head(n).iterrows():
            v = int(r["vendor"])
            out.append({"item": int(item), "name": names.get(int(item)) or f"item {int(item)}", "vendor": v,
                        "buy_under": int(v * (1 - margin)), "units": int(r["units"]), "listings": int(r["listings"]),
                        "cheapest": int(r["cheapest"]), "profit": int(round(float(r["profit"]))),
                        "share": round(float(r["share"]), 3)})
        return out

    store.write_json("state/flips.json", {"generated": now_utc().isoformat(timespec="seconds"), "ts": ts.isoformat(),
                                          "house": house, "margin": margin, "flips": rows(flips, 60),
                                          "suspect": rows(suspect, 60)}, indent=None)
    return int(len(flips))


def run_collection(client: BlizzardClient, settings: Settings, paths: Paths, tracked: set[int], force: bool = False) -> dict:
    from .metadata import apply_client_vendor, trusted_vendor

    store = Store(paths.data, paths.cache)
    lm_state = store.read_json("state/last_modified.json", {}) or {}
    meta = apply_client_vendor(store.load_items_meta(), store)
    vendor = trusted_vendor(meta)
    names = {int(i): m.get("name") for i, m in meta.items() if m.get("name")}
    results = []
    for house in settings.all_houses:
        try:
            res = collect_house(client, store, settings, house, lm_state, tracked, force=force, vendor=vendor, names=names)
        except Exception as exc:  # one bad house must not stop the others
            log.exception("house %s failed", house)
            res = {"house": house, "status": "error", "error": f"{type(exc).__name__}: {exc}"}
        results.append(res)
    store.write_json("state/last_modified.json", lm_state)
    return {"ts": now_utc().isoformat(), "houses": results}


def primary_stats(report: dict, house: int) -> pd.DataFrame | None:
    for r in report.get("houses", []):
        if r.get("house") == house and isinstance(r.get("_stats"), pd.DataFrame):
            return r["_stats"]
    return None


def strip_private(report: dict) -> dict:
    out = dict(report)
    out["houses"] = [{k: v for k, v in h.items() if not k.startswith("_")} for h in report.get("houses", [])]
    return out
