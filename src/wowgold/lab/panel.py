"""The market as the betters see it: one bar per market day per item.

  low   the day's lowest listing (copper)              what a buyer can get
  typ   the day's typical price: the average market value (cheapest 15% of units) on API days, the midpoint of
        the day's lowest prices on Auctionator scan days    what a seller can get
  qty   listings                                       how much a buyer can take
  sold  sales that day when the API measured them (NaN on scan days)

Scan days that only caught expensive listings (auctionator.scan_outliers) are blanked: a strategy must never sell
into a price that wasn't there. Days an item wasn't seen are NaN; the engine fills nothing on them.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone

import numpy as np
import pandas as pd

from .. import farming
from ..auctionator import scan_outliers

COMMODITY = {0, 3, 5, 7}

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
    floor: np.ndarray | None = None        # items x days: the merchant floor (vendor sell price per unit, 0 = unknown
                                           # or not trusted that day)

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
        return Panel(self.days[:k], self.items, self.low[:, :k], self.typ[:, :k], self.qty[:, :k], self.sold[:, :k],
                     self.source[:k], self.groups, None if self.event_days is None else self.event_days[:, :k],
                     self.names, None if self.floor is None else self.floor[:, :k])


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


VERIFIED_SOURCES = (None, "api", "addon")   # Blizzard's item API (no source tag) or the game client via the addon


def merchant_floor(items: np.ndarray, meta: dict[int, dict], typ: np.ndarray, tolerance: float = 0.9,
                   max_share: float = 0.25) -> np.ndarray:
    """items x days: what a vendor pays per unit, where we trust it that day.

    Prices from Blizzard's API or the game client are trusted. Prices from the Classic-era dataset are trusted on a
    day only while the AH hasn't sat under them on more than a quarter of the days seen so far (Forever changed
    vendor prices of many crafted items, and a real gap under a vendor price gets bought out fast)."""
    n, m = typ.shape
    out = np.zeros((n, m))
    for k, i in enumerate(items):
        row = meta.get(int(i)) or {}
        sell = float(row.get("sell") or 0)
        if sell <= 0:
            continue
        if row.get("source") in VERIFIED_SOURCES or row.get("sell_source") == "addon":
            out[k, :] = sell
            continue
        seen = ~np.isnan(typ[k])
        under = seen & (typ[k] < tolerance * sell)
        n_seen = np.cumsum(seen)
        n_under = np.cumsum(under)
        # judged on the days before today (today's gap may be the very opportunity)
        prev_seen = np.concatenate([[0], n_seen[:-1]])
        prev_under = np.concatenate([[0], n_under[:-1]])
        ok = (prev_seen >= 2) & (prev_under <= max_share * prev_seen)
        out[k, ok] = sell
    return out


def build_panel(daily: pd.DataFrame, meta: dict[int, dict], tags: dict[int, set[str]] | None = None,
                calendar=None, priors=None, vendor_ids: set[int] | None = None, must_include: set[int] | None = None,
                min_days: int = 3, min_price: float = 5.0) -> Panel:
    """Build the panel from daily rows (API rollups and Auctionator backfill, DAILY_COLUMNS).

    Days run without gaps from the first to the last day with data (a day nobody looked is all NaN). Items: every
    trade good, consumable, gem and reagent seen on at least `min_days` days at `min_price` or more, plus anything a
    better holds. Which items a better may trade on a given day is decided on that day (signals.DayFeatures)."""
    tags = tags or {}
    vendor_ids = vendor_ids or set()
    must = {int(i) for i in (must_include or set())}
    empty = Panel([], np.array([], dtype=int), *(np.zeros((0, 0)) for _ in range(4)), [])
    if daily is None or daily.empty:
        return empty
    d = daily.copy()
    d["item"] = d["item"].astype(int)
    d["day"] = pd.to_datetime(d["day"]).dt.strftime("%Y-%m-%d")
    for c in ("min_low", "mkt_avg", "qty_avg", "sold_lo"):
        d[c] = pd.to_numeric(d[c], errors="coerce")
    d = d[d["item"].map(lambda i: (meta.get(int(i)) or {}).get("class_id") in COMMODITY) | d["item"].isin(must)]
    d = d[~d["item"].isin(vendor_ids - must)]
    d = d[d["mkt_avg"] > 0]
    if d.empty:
        return empty
    # blank scan days that only caught expensive listings
    scan = d["sold_lo"] == -1
    if scan.any():
        flags = scan_outliers(d[scan].assign(day=pd.to_datetime(d.loc[scan, "day"])))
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
    api = d.assign(api=d["sold_lo"] >= 0).groupby("day")["api"].mean()
    source = [("api" if api[x] > 0.5 else "scan") if x in api.index else "none" for x in days]
    floor = merchant_floor(items, meta, typ)
    return Panel(days, items, low, typ, qty, sold, source, _groups_for(items, meta, tags),
                 _event_days(items, tags, days, calendar, priors),
                 {int(i): (meta.get(int(i)) or {}).get("name") or f"item {int(i)}" for i in items}, floor)
