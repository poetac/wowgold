"""One collection run: fetch every configured house, aggregate, estimate sales, persist."""

from __future__ import annotations

import logging
import os
from datetime import datetime, timedelta, timezone
from email.utils import parsedate_to_datetime

import pandas as pd

from .blizzard import BlizzardClient
from .config import HOUSE_NAMES, Paths, Settings, now_utc
from .snapshot import aggregate, combine, diff_snapshots, merchant_flips, parse_auctions, slim
from .store import COMPACT_HOURLY_COLUMNS, Store
from .store import hourly_rows as hourly_store_rows

log = logging.getLogger(__name__)

MAX_DIFF_GAP_HOURS = 6.0
# Sales of stackable goods are counted the way a buyer meets the listings (cheapest first, newest first at an equal
# price: snapshot.diff_snapshots) from the first snapshot of market day Dec 1, 2026. The hours before were counted
# the old way, and Nov 30's stay so: a market day is counted one way from end to end.
NEWEST_FIRST_FROM = datetime(2026, 12, 1, 10, 0, tzinfo=timezone.utc)


def counts_newest_first(snap_ts: datetime) -> bool:
    """Whether a snapshot's sales are counted the corrected way (see NEWEST_FIRST_FROM)."""
    if snap_ts.tzinfo is None:
        snap_ts = snap_ts.replace(tzinfo=timezone.utc)
    return snap_ts >= NEWEST_FIRST_FROM
SUSPECT_SHARE = 0.5     # a half with fewer than half of its previous auctions is suspect...
SUSPECT_RUNS = 3        # ...until it stays that way for this many snapshots (then it's the new normal)
# ...but only a half that had this many. A house that has just opened (the Hardcore watch) lists a few hundred
# auctions that swing by more than half in an hour, and a half of 3 item auctions bought out would cost the hour of
# its 900 commodities. A broken half of a house this small miscounts few listings. Every house collected before the
# watch lists over 17,000 auctions a half (Dec 6, 2026), so none of them is affected.
SUSPECT_MIN = 1000
FUTURE_SKEW_MIN = 10    # a Last-Modified further ahead of our clock than this is not believed (see snapshot_time)
OWN_MARKETS = 600       # a house with no tracked list of its own keeps this many of its biggest markets by the hour


def _count(r) -> int | None:
    """Auctions in one half of a snapshot, or None when it wasn't fetched (404 / not modified / an error)."""
    if r is None or getattr(r, "status", 200) == 404 or r.data is None:
        return None
    a = r.data.get("auctions") if isinstance(r.data, dict) else None
    return len(a) if isinstance(a, list) else 0


def suspect_reason(n_items: int | None, n_comm: int | None, prev: dict) -> str | None:
    """Why this snapshot looks broken, or None. Compared with the previous good snapshot's counts; a half that had
    fewer than SUSPECT_MIN auctions is not judged."""
    for name, n, key in (("item auctions", n_items, "n_items"), ("commodities", n_comm, "n_comm")):
        try:
            before = int(prev.get(key) or 0)
        except (TypeError, ValueError):     # a damaged count: nothing to compare with
            continue
        if before < SUSPECT_MIN:
            continue
        if n is None or n == 0:
            return f"{name} missing or empty (had {before})"
        if n < SUSPECT_SHARE * before:
            return f"{name} fell from {before} to {n}"
    return None


def save_raw_snapshot(store: Store, house: int, day: str, df: pd.DataFrame, snap_ts: datetime | None = None) -> None:
    """The first two snapshots of each market day, every auction as listed, with the time each was taken (uploaded
    with the archive as raw<house>_<day>.csv.gz and rawb<house>_<day>.csv.gz, on the same rolling 30 days). One is
    for repairs: the hourly and daily rows are derived from snapshots. Two in a row are what the sales estimate is
    made from (snapshot.diff_snapshots compares a snapshot with the one before), so a pair lets the estimate be
    checked and its rules tested on real listings: did a wall that vanished come back at another price (a cancel),
    or did it sell? With one snapshot a day (until Nov 28) nobody could tell."""
    first, second = store.cache / f"raw_{house}_{day}.csv.gz", store.cache / f"raw2_{house}_{day}.csv.gz"
    p = first if not first.exists() else second if not second.exists() else None
    if p is None:
        return
    tmp = p.with_name(p.name + ".tmp")
    try:
        out = df.assign(ts=snap_ts.strftime("%Y-%m-%dT%H:%MZ")) if snap_ts is not None else df
        # written aside and moved into place: a run killed mid-write (the step's 10-minute cap) left a torn file
        # that, existing, was never written again and went to the release unreadable
        out.to_csv(tmp, index=False, compression="gzip")
        os.replace(tmp, p)
    except Exception as exc:  # a repair aid must never stop a collection
        log.warning("raw snapshot not saved: %s", type(exc).__name__)
        tmp.unlink(missing_ok=True)


def _parse_http_date(value: str | None) -> datetime | None:
    if not value:
        return None
    try:
        dt = parsedate_to_datetime(value)
        return dt.astimezone(timezone.utc) if dt.tzinfo else dt.replace(tzinfo=timezone.utc)
    except (TypeError, ValueError):
        return None


def snapshot_time(r_items, r_comm, now: datetime) -> datetime:
    """When a snapshot was taken: the newer Last-Modified of its two halves, to the minute; `now` when neither has one.
    A Last-Modified ahead of our clock (a skewed server, a garbled header) would become the house's newest snapshot
    time: every real snapshot after it would be "same-snapshot" and skipped until the clock caught up, and its rows
    would go to a future market day. Such a stamp is not believed; the snapshot is dated now."""
    stamps = [t for t in (_parse_http_date(r_items.last_modified), _parse_http_date(r_comm.last_modified)) if t]
    stamps = [t for t in stamps if t <= now + timedelta(minutes=FUTURE_SKEW_MIN)]
    return max(stamps or [now]).replace(second=0, microsecond=0)


def biggest_markets(stats: pd.DataFrame, n: int = OWN_MARKETS) -> pd.Index:
    """The `n` items with the most gold listed in this snapshot."""
    return (stats["mkt"] * stats["qty"]).sort_values(ascending=False).head(n).index


def collect_house(
    client: BlizzardClient, store: Store, settings: Settings, house: int, lm_state: dict, tracked: list[int] | set[int], force: bool = False,
    vendor: dict[int, int] | None = None, names: dict[int, str] | None = None, fetched: tuple | None = None,
    confirmed: set[int] | None = None,
) -> dict:
    """`fetched`: the two answers (item auctions, commodities) when the caller already holds this snapshot. The
    Hardcore watch has just downloaded a house the moment it sees it open: asking again would only risk losing it.
    `confirmed`: items whose merchant price his own game client gave (metadata.client_priced), marked on the flips."""
    key = str(house)
    prev_lm = lm_state.get(key, {}) if not force else {}
    if not isinstance(prev_lm, dict):     # a hand-edited or damaged entry: start this house afresh, don't fail it forever
        prev_lm = {}
    ruleset = settings.ruleset_id

    r_items, r_comm = fetched or (client.auctions(ruleset, house, if_modified_since=prev_lm.get("auctions")),
                                  client.commodities(ruleset, house, if_modified_since=prev_lm.get("commodities")))
    if r_items.not_modified and r_comm.not_modified:
        return {"house": house, "status": "unchanged"}
    # a full book needs both halves; refetch whichever half said "not modified"
    if r_items.not_modified:
        r_items = client.auctions(ruleset, house)
    if r_comm.not_modified:
        r_comm = client.commodities(ruleset, house)
    if r_items.status == 404 and r_comm.status == 404:
        return {"house": house, "status": "missing"}
    # a half that's missing or empty (maintenance, a broken endpoint) would turn every listing in it into a "sale":
    # the house is suspect, nothing is diffed or recorded, and the previous snapshot stays the baseline (F09)
    n_items, n_comm = _count(r_items), _count(r_comm)
    why = suspect_reason(n_items, n_comm, prev_lm)
    if why:
        try:
            streak = int(prev_lm.get("suspect_n", 0) or 0) + 1
        except (TypeError, ValueError):
            streak = 1
        if streak < SUSPECT_RUNS:
            lm_state[key] = {**prev_lm, "suspect_n": streak}
            return {"house": house, "status": "suspect", "why": why, "items_half": n_items, "commodities_half": n_comm}
        log.warning("house %s: %s for %d snapshots in a row; accepting the new level", house, why, streak)

    now = now_utc()
    snap_ts = snapshot_time(r_items, r_comm, now)

    prev, prev_ts = store.load_prev(house)
    if prev_ts is not None and prev_ts.tzinfo is None:
        prev_ts = prev_ts.replace(tzinfo=timezone.utc)
    if prev_ts is not None and prev_ts > now + timedelta(minutes=FUTURE_SKEW_MIN):
        log.warning("house %s: previous snapshot dated %s, in the future; not used as the baseline", house, prev_ts)
        prev, prev_ts = None, None      # a cache stamped before the guard above existed heals on the next snapshot
    if prev_ts is not None and snap_ts <= prev_ts and not force:
        return {"house": house, "status": "same-snapshot", "ts": snap_ts.isoformat()}
    # The previous snapshot lives in the Actions cache, state/last_modified.json on the data branch. When a run
    # committed a snapshot but its cache was not saved (a failed or timed-out step, a cache service error), the next
    # run restores an older baseline than the one the data branch already has rows for. Diffing against it would
    # count the sales up to that newer snapshot a second time. Such a baseline is not diffed against: this snapshot's
    # sales are unknown (-1, a gap, never zero) and it becomes the new baseline.
    baseline = "none" if prev is None else "ok"
    try:
        recorded = datetime.fromisoformat(str(prev_lm.get("ts"))) if prev_lm.get("ts") else None
    except ValueError:
        recorded = None
    if recorded is not None and recorded.tzinfo is None:
        recorded = recorded.replace(tzinfo=timezone.utc)
    if recorded is not None and snap_ts <= recorded and not force:
        # the data branch already has rows for this snapshot (a stale cache, an old stamp served again): appending it
        # again with unknown sales would hide the sales already measured for it
        return {"house": house, "status": "same-snapshot", "ts": snap_ts.isoformat()}
    if prev_ts is not None and recorded is not None and recorded > prev_ts + timedelta(minutes=1):
        log.warning("house %s: the cached snapshot (%s) is older than the last recorded one (%s); not diffed",
                    house, prev_ts.isoformat(), recorded.isoformat())
        store.warnings.append(f"house {house}: stale cached baseline ({prev_ts:%Y-%m-%dT%H:%MZ}), sales unknown")
        prev, baseline = None, "stale"

    df = combine(parse_auctions(r_items.data, "i"), parse_auctions(r_comm.data, "c"))
    if df.empty:
        return {"house": house, "status": "empty", "ts": snap_ts.isoformat()}
    stats = aggregate(df)
    n_flips = None
    if vendor and house == settings.primary_house:
        try:    # a derived extra (state/flips.json): a bug in it must never cost the primary house its snapshot
            n_flips = write_flips(store, df, vendor, names or {}, snap_ts, house, confirmed=confirmed)
        except Exception as exc:  # noqa: BLE001
            log.warning("flips not written: %s", type(exc).__name__)
            store.warnings.append(f"flips {house}: {type(exc).__name__}")

    sales = None
    gap = None
    per_listing = None
    if prev is not None and prev_ts is not None:
        gap = (snap_ts - prev_ts).total_seconds() / 3600.0
        if 0 < gap <= MAX_DIFF_GAP_HOURS:
            # on his house, each listing's share of the count too (for own_hours: only his listings are kept)
            per_listing = {} if house == settings.primary_house else None
            sales = diff_snapshots(prev, df, gap, newest_first=counts_newest_first(snap_ts),
                                   per_listing=per_listing).per_item
    diff_gap = gap if sales is not None else None
    n_fates = None
    if sales is not None:
        # listing fates (fates.py): counts only, from the same pair the sales count trusted; never from a stale or
        # missing baseline. A derived extra: a bug in it must never cost a house its snapshot.
        try:
            from .fates import record as record_fates
            n_fates = record_fates(store, house, prev, df, prev_ts, snap_ts, gap)
        except Exception as exc:  # noqa: BLE001
            log.warning("listing fates not written: %s", type(exc).__name__)
            store.warnings.append(f"fates {house}: {type(exc).__name__}")
    n_own = None
    if sales is not None and per_listing is not None:
        # his own listings hour by hour (own_hours.py, AGENDA G1): only the auction ids his addon logged, from the
        # same trusted pair. A derived extra like the fates: a bug in it must never cost the house its snapshot.
        try:
            from .own_hours import record as record_own
            n_own = record_own(store, prev, df, snap_ts, gap, per_listing)
        except Exception as exc:  # noqa: BLE001
            log.warning("own listings not written: %s", type(exc).__name__)
            store.warnings.append(f"own listings {house}: {type(exc).__name__}")

    n_gear = None
    if house == settings.primary_house and isinstance(r_items.data, dict):
        # the gear watch (gearwatch.py): the pieces players look for, each random suffix apart, from this snapshot's
        # own payload (the parsed listings keep no suffix). A derived extra like the fates.
        try:
            from .gearwatch import record as record_gear
            n_gear = record_gear(store, house, r_items.data, snap_ts,
                                 keep_days=int(settings.get("tracking.hourly_keep_days", 30)))
        except Exception as exc:  # noqa: BLE001
            log.warning("gear watch not written: %s", type(exc).__name__)
            store.warnings.append(f"gear watch {house}: {type(exc).__name__}")

    day = settings.market_day(snap_ts)
    closed_day = None
    # yesterday's archive -> its daily rows (F13); on the primary house also the tracked items' order-book shape
    book = {int(i) for i in tracked} if (tracked and house == settings.primary_house) else None
    for rows in store.close_days(house, day, book_items=book):
        store.put_daily(house, rows)             # appended; replaced when the day is there (a repair): never doubled
        closed_day = str(rows["day"].iloc[0])

    hourly_rows = 0
    if house in settings.hourly_collected:
        primary = house == settings.primary_house
        if tracked:
            # the tracked set is ordered (state/tracked.json), so a cap keeps its head; the primary keeps it whole
            # (tracking.max_hourly_items caps the set itself), every other hourly house the first
            # tracking.secondary_hourly_items of it
            tl = list(tracked)
            if not primary:
                tl = tl[: int(settings.get("tracking.secondary_hourly_items", 300))]
            keep = stats.index.intersection(tl)
            if house in settings.launch_houses:
                # The tracked list was chosen on the primary house, a different and older economy. A house that has
                # just opened also keeps its own biggest markets: every item while it lists fewer than OWN_MARKETS.
                keep = keep.union(biggest_markets(stats))
        else:  # first run: no tracked set yet, keep the biggest markets so history starts immediately
            keep = biggest_markets(stats)
        compact = not primary and house in settings.compact_hourly_houses
        hourly_rows = store.append_hourly(house, snap_ts, stats.loc[keep], sales, diff_gap,
                                          columns=COMPACT_HOURLY_COLUMNS if compact else None)

    # full-resolution archive (all items, every sale including sold-out items): the day's daily rows come from it at
    # the close, and it's uploaded as a release asset afterwards
    store.append_archive_rows(house, day, hourly_store_rows(stats, sales, snap_ts, diff_gap, sold_out=True))
    if house == settings.primary_house:
        save_raw_snapshot(store, house, day, df, snap_ts)

    store.save_prev(house, slim(df), snap_ts)
    lm_state[key] = {
        "auctions": r_items.last_modified,
        "commodities": r_comm.last_modified,
        "ts": snap_ts.isoformat(),
        "n_items": n_items,
        "n_comm": n_comm,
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
        "fates": n_fates,           # cells of listing fates written for the hour (None: not counted)
        "gear_rows": n_gear,        # rows the gear watch wrote for the hour (None: not his house, or no list)
        "own_listings": n_own,      # rows of his own listings written for the hour (None: not his house, not counted)
        "baseline": baseline,       # none (first snapshot / cache lost), stale (cache older than the data), ok
        "_stats": stats,  # in-memory only (used by the tracked-set refresh), stripped before writing
    }


def write_flips(store: Store, df: pd.DataFrame, vendor: dict[int, int], names: dict[int, str], ts: datetime,
                house: int, margin: float = 0.05, confirmed: set[int] | None = None) -> int:
    """state/flips.json: listings under a trusted merchant price in this snapshot (the Quest Log, Discord and the
    addon read it), plus the items whose vendor price the market contradicts (for the addon to check). With
    `confirmed` (the items his own game client priced) each row says whether its price is his client's: Nixxle and
    the dashboard mark the others unconfirmed (Dec 7: five flips on the data files' 2g 50s weren't there)."""
    flips, suspect = merchant_flips(df, vendor, margin=margin)
    try:        # every look is kept for the watch list (flipwatch); a derived extra that never fails the snapshot
        from .flipwatch import record
        record(store, flips, names, ts, house)
    except Exception as exc:  # noqa: BLE001
        log.warning("flip history: %s", type(exc).__name__)

    def rows(g: pd.DataFrame, n: int) -> list[dict]:
        out = []
        for item, r in g.head(n).iterrows():
            v = int(r["vendor"])
            out.append({"item": int(item), "name": names.get(int(item)) or f"item {int(item)}", "vendor": v,
                        "buy_under": int(v * (1 - margin)), "units": int(r["units"]), "listings": int(r["listings"]),
                        "cheapest": int(r["cheapest"]), "profit": int(round(float(r["profit"]))),
                        "share": round(float(r["share"]), 3)})
            if confirmed is not None:
                out[-1]["confirmed"] = int(item) in confirmed
        return out

    store.write_json("state/flips.json", {"generated": now_utc().isoformat(timespec="seconds"), "ts": ts.isoformat(),
                                          "house": house, "margin": margin, "flips": rows(flips, 60),
                                          "suspect": rows(suspect, 60)}, indent=None)
    return int(len(flips))


def run_collection(client: BlizzardClient, settings: Settings, paths: Paths, tracked: set[int], force: bool = False) -> dict:
    from .metadata import apply_client_vendor, client_priced, trusted_vendor

    store = Store(paths.data, paths.cache)
    lm_state = store.read_json("state/last_modified.json", {}) or {}
    if not isinstance(lm_state, dict):   # valid JSON of the wrong shape: every run would fail at .get() (F23's cousin)
        store.warnings.append("state/last_modified.json is not an object: starting it afresh")
        lm_state = {}
    meta = apply_client_vendor(store.load_items_meta(), store)
    vendor = trusted_vendor(meta)
    confirmed = client_priced(meta)
    names = {int(i): m.get("name") for i, m in meta.items() if m.get("name")}
    from . import hardcore
    from .blizzard import BudgetExceeded

    results = []
    out_of_time = False

    def collect(house: int, fetched: tuple | None = None) -> dict:
        nonlocal out_of_time
        if out_of_time:
            return {"house": house, "status": "skipped", "why": "time budget"}
        try:
            return collect_house(client, store, settings, house, lm_state, tracked, force=force, vendor=vendor,
                                 names=names, fetched=fetched, confirmed=confirmed)
        except BudgetExceeded:  # the API is slow today: keep what we have, the next run fetches the rest
            out_of_time = True
            return {"house": house, "status": "skipped", "why": "time budget"}
        except Exception as exc:  # one bad house must not stop the others
            log.exception("house %s failed", house)
            return {"house": house, "status": "error", "error": f"{type(exc).__name__}: {str(exc)[:200]}"}

    for house in settings.all_houses:           # the houses the analysis reads, the primary first
        results.append(collect(house))
    # The Hardcore houses come after every other house, and the others' state is written first: a slow or failing
    # Hardcore fetch costs them nothing. Houses that opened in an earlier run are collected like the rest; the ones
    # still closed get one cheap look per snapshot hour (hardcore.watch), and a house that opens is collected at once.
    store.write_json("state/last_modified.json", lm_state)
    watch = None
    try:
        hardcore.activate(settings, store)
        for house in settings.launch_houses:
            results.append(collect(house))
        if not out_of_time:
            watch = hardcore.watch(client, store, settings, lm_state, results, collect, now_utc())
    except Exception as exc:  # noqa: BLE001  the watch is an extra: it must never cost the run its snapshots
        log.exception("hardcore watch failed")
        store.warnings.append(f"hardcore watch: {type(exc).__name__}: {str(exc)[:160]}")
    store.write_json("state/last_modified.json", lm_state)
    report = {"ts": now_utc().isoformat(), "houses": results}
    if watch:               # the last look at the houses that are not open yet (the health check shows it)
        report["watch"] = watch
    if store.warnings:      # this Store is not the pipeline's: its warnings travel in the report (health "collect")
        report["warnings"] = store.warnings[-20:]
    store.write_json("state/collect_report.json", strip_private(report))   # the Status page between collections
    return report


def primary_stats(report: dict, house: int) -> pd.DataFrame | None:
    for r in report.get("houses", []):
        if r.get("house") == house and isinstance(r.get("_stats"), pd.DataFrame):
            return r["_stats"]
    return None


def strip_private(report: dict) -> dict:
    out = dict(report)
    out["houses"] = [{k: v for k, v in h.items() if not k.startswith("_")} for h in report.get("houses", [])]
    return out
