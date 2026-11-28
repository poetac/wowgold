"""The market as the betters see it: one bar per market day per item.

  low    the day's lowest listing (copper)              what a buyer can get
  typ    the day's typical price: the average market value (cheapest 15% of units) on API days, the midpoint of
         the day's lowest prices on Auctionator scan days    what a seller can get
  qty    listings (parked listings excluded)
  depth  units near the lowest price (the rollups' d25 when they carry it; listings otherwise): what supply really is
  sold   sales that day when the API measured them over enough of the day (NaN: unknown)
  api    which cells came from Blizzard's API (the rest are Auctionator scans)

Built causally (docs/LAB.md, "No peeking"): a cell is cleaned only with days before it, an item is admitted on a day
only once it has enough days of history by then, and a merchant price is used only where Blizzard's API or the game
client confirmed it, as of that day. So the panel the live arena saw on a day is the panel a replay sees.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone

import numpy as np
import pandas as pd

from .. import farming

COMMODITY = {0, 3, 5, 7}
MIN_OBS = 12          # snapshots an API day needs before its sales count (collection follows the Mac's awake hours)
MIN_DAYS = 3          # days seen at MIN_PRICE or more before an item can be traded
MIN_PRICE = 5.0
DEPTH_COLS = ("d25_avg", "depth_avg", "depth")
HOURS_COLS = ("hours_covered", "hours")

GROUPS = ("all", "herbs", "leather", "cloth", "metal", "fish", "elemental", "enchanting", "raid", "leveling",
          "consumable")


@dataclass
class Panel:
    days: list[str]                     # market days, ISO dates
    items: np.ndarray                   # item ids
    low: np.ndarray                     # items x days
    typ: np.ndarray
    qty: np.ndarray
    sold: np.ndarray
    source: list[str]                   # per day: "api", "scan" (Auctionator) or "none"
    groups: dict[str, np.ndarray] = field(default_factory=dict)   # group -> bool mask over items
    event_days: np.ndarray | None = None   # items x days: days until the next event that moves the item (NaN none)
    names: dict[int, str] = field(default_factory=dict)
    floor: np.ndarray | None = None        # items x days: the merchant floor (vendor sell price per unit, 0 = none)
    depth: np.ndarray | None = None        # items x days: units near the lowest price (None: use qty)
    api: np.ndarray | None = None          # items x days: True where the cell came from the API
    good: np.ndarray | None = None         # items x days: days seen at MIN_PRICE or more, up to and including that day

    def __post_init__(self):
        if self.good is None and self.typ is not None and self.typ.size:
            self.good = np.cumsum(np.nan_to_num(self.typ) >= MIN_PRICE, axis=1)

    @property
    def n_days(self) -> int:
        return len(self.days)

    def day_index(self, day: str) -> int | None:
        try:
            return self.days.index(day)
        except ValueError:
            return None

    def truncated(self, upto: int) -> "Panel":
        """The panel as it looked at the close of day `upto` (for tests of look-ahead)."""
        k = upto + 1
        cut = lambda a: None if a is None else a[:, :k]
        return Panel(self.days[:k], self.items, self.low[:, :k], self.typ[:, :k], self.qty[:, :k], self.sold[:, :k],
                     self.source[:k], self.groups, cut(self.event_days), self.names, cut(self.floor), cut(self.depth),
                     cut(self.api), cut(self.good))


def _groups_for(items: np.ndarray, meta: dict[int, dict], tags: dict[int, set[str]]) -> dict:
    g = {name: np.zeros(len(items), dtype=bool) for name in GROUPS}
    g["all"][:] = True
    for k, i in enumerate(items):
        m = meta.get(int(i)) or {}
        t = tags.get(int(i), set())
        cls, sub, name = m.get("class_id"), m.get("subclass_id"), m.get("name") or ""
        if cls == 7 and sub == 9 or "farm_herb" in t:
            g["herbs"][k] = True
        if cls == 7 and sub == 6 or "farm_leather" in t:
            g["leather"][k] = True
        if cls == 7 and sub == 5 or "farm_cloth" in t:
            g["cloth"][k] = True
        if cls == 7 and sub == 7 or "farm_ore" in t:
            g["metal"][k] = True
        if farming._is_fish(name, m) or "farm_fish" in t:
            g["fish"][k] = True
        if cls == 7 and sub == 10 or "farm_elemental" in t:
            g["elemental"][k] = True
        if cls == 7 and sub == 12 or "enchanting_mat" in t:
            g["enchanting"][k] = True
        if t & {"raid_consumable", "raid_tank", "raid_caster", "raid_healer", "raid_melee", "raid_hunter"} or \
                any(x.startswith("resist_") for x in t):
            g["raid"][k] = True
        if t & {"lowlevel_mat", "profession_leveling", "leveling"}:
            g["leveling"][k] = True
        if cls == 0:
            g["consumable"][k] = True
    return g


def _event_days(items: np.ndarray, tags: dict[int, set[str]], days: list[str], calendar, priors) -> np.ndarray:
    """Days from each market day to the next event whose priors move one of the item's tags upward."""
    out = np.full((len(items), len(days)), np.nan)
    if calendar is None or priors is None or not days:
        return out
    from ..forecast import event_types_of

    d0 = datetime.fromisoformat(days[0]).replace(tzinfo=timezone.utc)
    d1 = datetime.fromisoformat(days[-1]).replace(tzinfo=timezone.utc) + timedelta(days=90)
    events = []
    for e in calendar.occurrences(d0 - timedelta(days=1), d1, include_recurring=False):
        up: set[str] = set()
        for et in event_types_of(e):
            for tag, p in priors.tag_profiles(et).items():
                if getattr(p, "runup", 0) and p.runup > 0:
                    up.add(tag)
        if up:
            events.append((e.start, up))
    if not events:
        return out
    # a market day closes at 10:00 UTC the next day; "days to the event" are counted from that close
    close = np.array([(datetime.fromisoformat(d).replace(tzinfo=timezone.utc) + timedelta(days=1, hours=10)).timestamp()
                      for d in days])
    by_tagset: dict[frozenset, np.ndarray] = {}
    for k, i in enumerate(items):
        t = frozenset(tags.get(int(i), set()))
        if not t:
            continue
        if t not in by_tagset:
            starts = np.array(sorted({s.timestamp() for s, up in events if t & up}))
            if len(starts) == 0:
                by_tagset[t] = np.full(len(days), np.nan)
            else:
                j = np.searchsorted(starts, close, side="right")
                nxt = np.where(j < len(starts), starts[np.minimum(j, len(starts) - 1)], np.nan)
                by_tagset[t] = (nxt - close) / 86_400
        out[k] = by_tagset[t]
    return out


def verified(row: dict) -> bool:
    """A merchant price we trust outright (metadata.VERIFIED_VENDOR_SOURCES: the owner's game client via the addon,
    Forever's client tables, Blizzard's item API). Classic-era dataset prices are a soft floor at most: never here."""
    from ..metadata import VERIFIED_VENDOR_SOURCES, vendor_trust

    return vendor_trust(row) in VERIFIED_VENDOR_SOURCES


def merchant_floor(items: np.ndarray, meta: dict[int, dict], days: list[str], changes: list[dict] | None = None) -> np.ndarray:
    """items x days: what a vendor pays per unit, as of each day, where the price is verified (`verified`).

    Prices only the Classic-era dataset gives are never a floor (Forever changed many vendor prices; a stale one would
    let the arena "sell to a merchant" at a price no vendor pays). A price change logged by the weekly refresh
    (static/vendor_changes.jsonl) applies from the day it was seen: earlier days keep the old price."""
    n, m = len(items), len(days)
    out = np.zeros((n, m))
    by_item: dict[int, list] = {}
    for c in changes or []:
        try:
            by_item.setdefault(int(c["item"]), []).append((str(c["seen"])[:10], float(c.get("old") or 0), float(c.get("new") or 0)))
        except (KeyError, TypeError, ValueError):
            continue
    day_arr = np.array(days)
    for k, i in enumerate(items):
        row = meta.get(int(i)) or {}
        sell = float(row.get("sell") or 0)
        if sell <= 0 or not verified(row):
            continue
        out[k, :] = sell
        for seen, old, _new in sorted(by_item.get(int(i), []), reverse=True):
            out[k, day_arr < seen] = old
    return out


def causal_scan_flags(d: pd.DataFrame, k: float = 3.0, floor: float = 0.35) -> pd.Series:
    """True for scan days whose price sits far above the item's previous scan days (log distance over the median of
    the previous five above k robust deviations of the earlier distances, and above `floor`): a scan that caught only
    a few expensive listings. Only days before a cell are used, so the live arena and a replay blank the same cells."""
    if d.empty:
        return pd.Series(dtype=bool)
    s = d.sort_values(["item", "day"])
    lp = np.log(s["mkt_avg"].astype(float).clip(lower=1))
    g = lp.groupby(s["item"])
    med = g.transform(lambda x: x.shift(1).rolling(5, min_periods=3).median())
    dev = lp - med
    mad = dev.abs().groupby(s["item"]).transform(lambda x: x.shift(1).expanding(min_periods=3).median()) * 1.4826
    flag = (dev > np.maximum(k * mad.fillna(0), floor)) & med.notna()
    return flag.reindex(d.index).fillna(False).astype(bool)


def build_panel(daily: pd.DataFrame, meta: dict[int, dict], tags: dict[int, set[str]] | None = None,
                calendar=None, priors=None, vendor_ids: set[int] | None = None, must_include: set[int] | None = None,
                min_days: int = MIN_DAYS, min_price: float = MIN_PRICE, vendor_changes: list[dict] | None = None) -> Panel:
    """Build the panel from daily rows (API rollups and Auctionator backfill, DAILY_COLUMNS).

    Days run without gaps from the first to the last day with data (a day nobody looked is all NaN). Items: every
    trade good, consumable, gem and reagent seen on at least `min_days` days at `min_price` or more, plus anything a
    better holds (a superset: which items may be traded on a day is decided causally that day, signals.DayFeatures)."""
    tags = tags or {}
    vendor_ids = vendor_ids or set()
    must = {int(i) for i in (must_include or set())}
    empty = Panel([], np.array([], dtype=int), *(np.zeros((0, 0)) for _ in range(4)), [])
    if daily is None or daily.empty:
        return empty
    d = daily.copy()
    d["item"] = d["item"].astype(int)
    d["day"] = pd.to_datetime(d["day"]).dt.strftime("%Y-%m-%d")
    for c in ("min_low", "mkt_avg", "qty_avg", "sold_lo", "obs") + DEPTH_COLS + HOURS_COLS:
        if c in d:
            d[c] = pd.to_numeric(d[c], errors="coerce")
    d = d[d["item"].map(lambda i: (meta.get(int(i)) or {}).get("class_id") in COMMODITY) | d["item"].isin(must)]
    d = d[~d["item"].isin(vendor_ids - must)]
    d = d[d["mkt_avg"] > 0]
    if d.empty:
        return empty
    d["api"] = d["sold_lo"] >= 0
    # sales count only when the API watched enough of the day
    # (the hours whose sales were measured when the rollup says so; older rollups: the number of snapshots)
    by_obs = (d["obs"] >= MIN_OBS) if "obs" in d else pd.Series(True, index=d.index)
    hours = next((c for c in HOURS_COLS if c in d), None)
    enough = (d[hours] >= 12).where(d[hours].notna(), by_obs) if hours else by_obs
    d.loc[d["api"] & ~enough.astype(bool), "sold_lo"] = np.nan
    # blank scan days that only caught expensive listings (judged on earlier days only)
    scan = ~d["api"]
    if scan.any():
        flags = causal_scan_flags(d[scan])
        d = d.drop(index=flags[flags].index)
    good = d[d["mkt_avg"] >= min_price].groupby("item")["day"].nunique()
    keep = set(good[good >= min_days].index) | (must & set(d["item"]))
    d = d[d["item"].isin(keep)]
    if d.empty:
        return empty
    first, last = pd.Timestamp(d["day"].min()), pd.Timestamp(d["day"].max())
    days = [x.strftime("%Y-%m-%d") for x in pd.date_range(first, last, freq="D")]
    items = np.array(sorted(keep), dtype=int)

    def grid(col: str) -> np.ndarray:
        p = d.pivot_table(index="item", columns="day", values=col, aggfunc="last")
        return p.reindex(index=items, columns=days).to_numpy(dtype=float, copy=True)

    low, typ, qty, sold = grid("min_low"), grid("mkt_avg"), grid("qty_avg"), grid("sold_lo")
    sold[sold < 0] = np.nan
    low = np.where(np.isnan(low), typ, np.fmin(low, typ))
    dcol = next((c for c in DEPTH_COLS if c in d and d[c].notna().any()), None)
    depth = grid(dcol) if dcol else None
    if depth is not None:
        # days whose rollups predate the near-the-lowest supply column count all listings (never mixed within a day)
        none = np.isnan(depth).all(axis=0)
        depth[:, none] = qty[:, none]
    api = grid("api")
    api = np.where(np.isnan(api), False, api > 0.5)
    n_api = api.sum(axis=0)
    n_any = (~np.isnan(typ)).sum(axis=0)
    source = ["api" if n_api[k] > 0.5 * n_any[k] else "scan" if n_any[k] else "none" for k in range(len(days))]
    floor = merchant_floor(items, meta, days, vendor_changes)
    return Panel(days, items, low, typ, qty, sold, source, _groups_for(items, meta, tags),
                 _event_days(items, tags, days, calendar, priors),
                 {int(i): (meta.get(int(i)) or {}).get("name") or f"item {int(i)}" for i in items}, floor, depth, api)


def by_source(p: Panel, which: str) -> Panel | None:
    """Only the API cells (which="api"; scan cells NaN, so features never mix the two measurements), or only the
    Auctionator scan cells before the first API day (which="scan", the warm-up's market)."""
    if p.api is None or not p.days:
        return p if which == "api" else None
    keep = p.api if which == "api" else ~p.api
    if which == "scan":
        fa = next((k for k, s in enumerate(p.source) if s == "api"), None)
        n = p.n_days if fa is None else fa
        if n <= 0:
            return None
        p = p.truncated(n - 1)
        keep = keep[:, :n]
    nan = lambda a: None if a is None else np.where(keep, a, np.nan)
    typ = nan(p.typ)
    if not np.any(~np.isnan(typ)):
        return None
    src = ["none" if not np.any(~np.isnan(typ[:, k])) else which for k in range(p.n_days)]
    api = keep.copy() if which == "api" else np.zeros_like(keep)
    return Panel(p.days, p.items, nan(p.low), typ, nan(p.qty), nan(p.sold), src, p.groups, p.event_days, p.names,
                 p.floor, nan(p.depth), api)
