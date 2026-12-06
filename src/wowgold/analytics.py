"""Market view: per-item current state, bands, liquidity and volatility, plus a market-wide price index."""

from __future__ import annotations

from datetime import datetime

import numpy as np
import pandas as pd

from .store import Store


VOL_MIN_HOURS = 6      # a market day needs this many snapshots of an item for its median to enter the volatility


def daily_vol(hourly: pd.DataFrame, last_ts, day_boundary_hour: int = 10, min_hours: int = VOL_MIN_HOURS) -> pd.Series:
    """Per item: the std of the day-to-day log changes of each closed MARKET day's median market value.

    Market days start at `day_boundary_hour` UTC (settings: time.day_boundary_utc_hour), like every other day in the
    code. The market day `last_ts` falls in is still open and left out (its median is a few hours of one end of the
    daily cycle), and so is a day where the item was seen in fewer than `min_hours` snapshots. Until Dec 2, 2026 this
    used UTC calendar days, the open day included, over all loaded days rather than the lookback window."""
    if hourly is None or hourly.empty:
        return pd.Series(dtype="float64")
    shift = pd.Timedelta(hours=day_boundary_hour)
    day = (hourly["ts"] - shift).dt.floor("D")
    open_day = (pd.Timestamp(last_ts) - shift).floor("D")
    h = hourly.assign(day=day)[day < open_day]
    if h.empty:
        return pd.Series(dtype="float64")
    g = h.groupby(["item", "day"])["mkt"]
    daily = g.median().where(g.count() >= min_hours).dropna().reset_index()
    daily = daily.sort_values(["item", "day"])
    daily["lr"] = daily.groupby("item")["mkt"].transform(lambda s: np.log(s.clip(lower=1)).diff())
    # a change across a missing day is two days' move: scale it like auctionator.daily_view does for scan gaps
    gaps = daily.groupby("item")["day"].diff().dt.total_seconds() / 86400.0
    daily["lr"] = daily["lr"] / np.sqrt(gaps.clip(lower=1))
    return daily.groupby("item")["lr"].std()


def daily_vol_utc(hourly: pd.DataFrame) -> pd.Series:
    """Per item: the std of the day-to-day log changes of each UTC calendar day's median market value, over every row
    given, the open day included: the volatility before the Dec 2, 2026 audit. The legacy forecast keeps reading it
    (`vol_daily_legacy`): in the backtest the audit's `daily_vol` left the legacy bands narrower (it needs three closed
    market days) and their coverage fell from 0.67 to 0.45 at +6 h (docs/MODEL.md, "Forecast v2")."""
    if hourly is None or hourly.empty:
        return pd.Series(dtype="float64")
    daily = hourly.assign(day=hourly["ts"].dt.floor("D")).groupby(["item", "day"])["mkt"].median().reset_index()
    daily["lr"] = daily.groupby("item")["mkt"].transform(lambda s: np.log(s.clip(lower=1)).diff())
    return daily.groupby("item")["lr"].std()


def market_view(hourly: pd.DataFrame, now: datetime | None = None, lookback_days: int = 7,
                day_boundary_hour: int = 10) -> pd.DataFrame:
    """One row per item from hourly history (copper prices)."""
    if hourly is None or hourly.empty:
        return pd.DataFrame()
    now = now or hourly["ts"].max()
    h = hourly.copy()
    last_ts = h["ts"].max()
    latest = h[h["ts"] == last_ts].set_index("item")

    win = h[h["ts"] >= last_ts - pd.Timedelta(days=lookback_days)]
    g = win.groupby("item")
    q = g["mkt"].quantile([0.10, 0.15, 0.25, 0.50, 0.75, 0.90]).unstack()
    q.columns = ["b10", "b15", "b25", "b50", "b75", "b90"]
    qmin = g["min"].quantile([0.15, 0.25, 0.50, 0.75]).unstack()
    qmin.columns = ["min_b15", "min_b25", "min_b50", "min_b75"]
    hours = g["ts"].nunique().rename("hours")
    span_days = ((g["ts"].max() - g["ts"].min()).dt.total_seconds() / 86400.0).rename("span_days")
    qty_med = g["qty"].median().rename("qty_med")
    d25_med = g["d25"].median().rename("d25_med") if "d25" in win else pd.Series(dtype="float64", name="d25_med")
    # the usual lowest listing of the last day: the median of its hourly lows, where six or more snapshots saw the
    # good (fewer says little: scan days only, or a good that comes and goes). What he gets for a good is a lowest
    # listing at some later hour, and this reads it better than the latest price does (farming._price).
    day_lows = win[win["ts"] > last_ts - pd.Timedelta(hours=24)].groupby("item")["min"]
    min_med_24h = day_lows.median().where(day_lows.count() >= 6).rename("min_med_24h")

    # sales per day = sales over the hours they were measured in: a row's sales cover its gap since the snapshot it
    # was diffed against (gap_h; rows from before gap_h existed covered about an hour). Counting rows instead
    # overstated liquidity up to 6x after gaps (F10/Q14). Under 3 measured hours, the rate is unknown.
    sales = win[win["sold_lo"] >= 0]
    gap = pd.to_numeric(sales["gap_h"], errors="coerce") if "gap_h" in sales else pd.Series(np.nan, index=sales.index)
    sales = sales.assign(_h=gap.where(gap > 0, 1.0).fillna(1.0))
    sg = sales.groupby("item")
    sold_lo = sg["sold_lo"].sum()
    sold_hi = sg["sold_hi"].sum()
    covered = sg["_h"].sum()
    hrs = covered.where(covered >= 3)
    per_day_lo = (sold_lo / hrs * 24).rename("sold_day_lo")
    per_day_hi = (sold_hi / hrs * 24).rename("sold_day_hi")
    new_day = (sg["new_qty"].sum() / hrs * 24).rename("new_day")

    def ago(hours_back: float) -> pd.Series:
        target = last_ts - pd.Timedelta(hours=hours_back)
        sub = h[(h["ts"] <= target) & (h["ts"] >= target - pd.Timedelta(hours=6))]
        if sub.empty:
            return pd.Series(dtype="float64")
        idx = sub.groupby("item")["ts"].idxmax()
        return sub.loc[idx].set_index("item")["mkt"]

    mkt_24h = ago(24).rename("mkt_24h")
    mkt_7d = ago(24 * 7).rename("mkt_7d")

    vol = daily_vol(win, last_ts, day_boundary_hour).rename("vol_daily")
    vol_legacy = daily_vol_utc(h).rename("vol_daily_legacy")

    v = latest[["n", "qty", "min", "mkt", "p10", "p25", "p50", "d5", "d10", "d25", "cost10"]].copy()
    v["ts"] = last_ts
    v = v.join([q, qmin, hours, span_days, qty_med, d25_med, min_med_24h, per_day_lo, per_day_hi, new_day, mkt_24h, mkt_7d, vol, vol_legacy,
                resets(h, last_ts), jumps(h, last_ts)], how="left")
    v["chg_24h"] = v["mkt"] / v["mkt_24h"].where(v["mkt_24h"] > 0) - 1   # no price then (blank or 0): no change
    v["chg_7d"] = v["mkt"] / v["mkt_7d"].where(v["mkt_7d"] > 0) - 1
    v["sold_day"] = (v["sold_day_lo"] + v["sold_day_hi"]) / 2
    # where the count comes from: these hourly rows, or (auctionator.daily_view) the item's daily rows; None = unknown
    v["sold_from"] = np.where(v["sold_day_lo"].notna(), "hourly", None)
    # gold traded a day: the sales at the window's median price, or at the latest price when that is lower. The latest
    # price alone turned a buyout and relist into trade (Fused Wiring: "3,792g a day" on Nov 29, 32g the day before).
    steady = v["b50"].where(v["b50"] > 0, v["mkt"])
    v["turnover_day"] = v["sold_day_lo"].fillna(0) * np.minimum(steady, v["mkt"])
    # where are we in the band? 0 = at the 10th percentile, 1 = at the 90th
    width = (v["b90"] - v["b10"]).replace(0, np.nan)
    v["band_pos"] = ((v["mkt"] - v["b10"]) / width).clip(-1, 2)
    v["snap_hours"] = v["hours"]     # real hourly snapshots (a scan-based view row has `hours` = scan days x 24)
    v["data_quality"] = np.select(
        [v["hours"].fillna(0) >= 96, v["hours"].fillna(0) >= 24], ["good", "fair"], default="thin"
    )
    return v


RESET_COLUMNS = ["reset_ts", "reset_min", "reset_from", "reset_bought", "reset_age_h"]


def resets(hourly: pd.DataFrame, last_ts, hours: float = 24) -> pd.DataFrame:
    """The latest buyout-and-relist per item in the last `hours`: one seller buys the cheap supply and lists it all
    again at one much higher price. The snapshot right after shows the bottom of the book bought (at least a quarter
    of what was listed), a book of mostly new listings (60%+) at a single price level, and a lowest price at least
    double the one before. Liquid items fall back within hours as others undercut (Nov 28: Wild Steelbloom 69c,
    6s 80c, 2s 30c, 1s in two hours; Stonescale Eel 1s 74c, 14s 80c, 7s 22c), so a reset is a reason neither to
    buy nor to farm. A ban wave looks different: listings vanish but what is left is old, not new."""
    hs = _reset_frame(hourly)
    if hs is None:
        return pd.DataFrame(columns=RESET_COLUMNS)
    hit, pmin, _ = _reset_hits(hs)
    rs = hs.assign(reset_from=pmin)[hit & (hs["ts"] > last_ts - pd.Timedelta(hours=hours))]
    if rs.empty:
        return pd.DataFrame(columns=RESET_COLUMNS)
    rs = rs.groupby("item").tail(1).set_index("item")
    rs = rs.rename(columns={"ts": "reset_ts", "min": "reset_min", "sold_lo": "reset_bought"})
    rs["reset_age_h"] = (last_ts - rs["reset_ts"]).dt.total_seconds() / 3600     # hours before the newest snapshot
    return rs[RESET_COLUMNS]


_RESET_NEED = ["ts", "item", "n", "qty", "min", "p50", "sold_lo", "new_qty"]

JUMP_COLUMNS = ["jump_ts", "jump_min", "jump_from", "jump_age_h"]
JUMP_UP, JUMP_HELD, JUMP_HOURS = 1.8, 1.5, 6.0


def jumps(hourly: pd.DataFrame | None, last_ts, hours: float = JUMP_HOURS) -> pd.DataFrame:
    """The latest jump of the lowest listing per item in the last `hours` that the newest snapshot still shows.

    A jump: the lowest listing 1.8x or more its level of the three hourly snapshots before (their median,
    `jump_from`), on an item that had 5+ listings and 20+ units the hour before and sold 20+ units in a usual hour
    (the median of up to six hourly snapshots before, at least three of them measured). Looser than a reset on
    purpose: a bottom layer bought over two hours is no reset (Small Eggs, three times on Nov 28-29) and looks the
    same to a seller. It is the definition research/studies/relists_and_dumps.py measured (plan._jump_words says
    what followed). Only where those four snapshots are hourly: after a night without snapshots a jump can't be told
    from a day's drift. Not when the newest lowest listing is back under 1.5x `jump_from`."""
    need = ["ts", "item", "n", "qty", "min", "sold_lo"]
    empty = pd.DataFrame(columns=JUMP_COLUMNS)
    if hourly is None or hourly.empty or not set(need) <= set(hourly.columns):
        return empty
    h = hourly.loc[hourly["ts"] > last_ts - pd.Timedelta(hours=hours + 8), need].sort_values(["item", "ts"]).reset_index(drop=True)
    if h.empty:
        return empty
    for c in ("n", "qty", "min", "sold_lo"):
        h[c] = pd.to_numeric(h[c], errors="coerce")
    by = h.groupby("item")
    base = by["min"].transform(lambda s: s.shift(1).rolling(3, min_periods=3).median())
    usual = h["sold_lo"].where(h["sold_lo"] >= 0).groupby(h["item"]).transform(lambda s: s.shift(1).rolling(6, min_periods=3).median())
    span = (h["ts"] - by["ts"].shift(3)).dt.total_seconds() / 3600           # this snapshot and the three before it
    hit = ((h["min"] >= JUMP_UP * base) & (by["min"].shift(1) < JUMP_HELD * base) & (by["n"].shift(1) >= 5)
           & (by["qty"].shift(1) >= 20) & (base > 0) & (usual >= 20) & (span <= 4.5)
           & (h["ts"] > last_ts - pd.Timedelta(hours=hours)))
    ev = h.assign(jump_from=base)[hit.fillna(False).astype(bool)]
    if ev.empty:
        return empty
    ev = ev.groupby("item").tail(1).set_index("item").rename(columns={"ts": "jump_ts", "min": "jump_min"})
    newest = h[h["ts"] == last_ts].set_index("item")["min"]
    ev = ev[(newest.reindex(ev.index) >= JUMP_HELD * ev["jump_from"]).fillna(False)]
    ev["jump_age_h"] = (last_ts - ev["jump_ts"]).dt.total_seconds() / 3600      # hours before the newest snapshot
    return ev[JUMP_COLUMNS]


def _reset_frame(hourly: pd.DataFrame | None) -> pd.DataFrame | None:
    if hourly is None or hourly.empty or not set(_RESET_NEED) <= set(hourly.columns):
        return None
    return hourly[_RESET_NEED].sort_values(["item", "ts"]).reset_index(drop=True)


def _reset_hits(hs: pd.DataFrame) -> tuple[pd.Series, pd.Series, pd.Series]:
    """Which rows are the snapshot right after a buyout-and-relist (see resets()), with the lowest price and the
    quantity listed in the snapshot before."""
    by = hs.groupby("item")
    pmin, pqty, pn = by["min"].shift(1), by["qty"].shift(1), by["n"].shift(1)
    sold = pd.to_numeric(hs["sold_lo"], errors="coerce")
    fresh = pd.to_numeric(hs["new_qty"], errors="coerce")
    hit = ((hs["min"] >= 2 * pmin) & (pn >= 3) & (sold >= 5) & (sold >= 0.25 * pqty) & (fresh >= 0.6 * hs["qty"])
           & (hs["p50"] <= 1.05 * hs["min"]))
    return hit.fillna(False).astype(bool), pmin, pqty


RESET_EVENT_COLUMNS = ["ts", "item", "before", "relist", "bought", "listed_before", "listed",
                       "min_1h", "min_6h", "min_24h", "hours_to_half", "hours_to_normal"]


def reset_events(hourly: pd.DataFrame | None) -> pd.DataFrame:
    """Every buyout-and-relist in `hourly`, with how fast it unwound: the lowest price about 1, 6 and 24 hours later,
    and the hours until the lowest was back halfway (before + half the jump) and back to normal (1.5x before).
    Outcomes not seen yet are empty; derived data, kept for good (pipeline.archive_resets)."""
    hs = _reset_frame(hourly)
    if hs is None:
        return pd.DataFrame(columns=RESET_EVENT_COLUMNS)
    hit, pmin, pqty = _reset_hits(hs)
    if not hit.any():
        return pd.DataFrame(columns=RESET_EVENT_COLUMNS)
    ev = hs[hit].assign(before=pmin[hit], listed_before=pqty[hit])
    out = []
    later_by_item = {i: g for i, g in hs[hs["item"].isin(ev["item"].unique())].groupby("item")}

    def near(dt: pd.Series, mins: pd.Series, target: float, lo: float, hi: float) -> float:
        ok = (dt >= lo) & (dt <= hi)
        if not ok.any():
            return np.nan
        return float(mins[ok].iloc[int(np.argmin(np.abs(dt[ok].to_numpy() - target)))])

    def first(dt: pd.Series, cond: pd.Series) -> float:
        return float(dt[cond].iloc[0]) if cond.any() else np.nan

    for r in ev.itertuples(index=False):
        g = later_by_item[r.item]
        g = g[g["ts"] > r.ts]
        dt = (g["ts"] - r.ts).dt.total_seconds() / 3600
        mins = g["min"].astype(float)
        before, relist = float(r.before), float(r.min)
        out.append({"ts": r.ts, "item": int(r.item), "before": int(before), "relist": int(relist),
                    "bought": int(r.sold_lo), "listed_before": int(r.listed_before), "listed": int(r.qty),
                    "min_1h": near(dt, mins, 1, 0.5, 2), "min_6h": near(dt, mins, 6, 4, 8),
                    "min_24h": near(dt, mins, 24, 20, 28),
                    "hours_to_half": first(dt, mins <= before + 0.5 * (relist - before)),
                    "hours_to_normal": first(dt, mins <= 1.5 * before)})
    return pd.DataFrame(out, columns=RESET_EVENT_COLUMNS)


def hour_of_week_profile(hourly: pd.DataFrame, min_days: int = 14) -> pd.DataFrame:
    """Median log deviation of each item's market value by hour of week (only with enough history)."""
    if hourly.empty:
        return pd.DataFrame()
    span = (hourly["ts"].max() - hourly["ts"].min()).days
    if span < min_days:
        return pd.DataFrame()
    h = hourly[["item", "ts", "mkt"]].copy()
    h["lm"] = np.log(h["mkt"].clip(lower=1))
    h["dev"] = h["lm"] - h.groupby("item")["lm"].transform(lambda s: s.rolling(48, min_periods=12, center=True).median())
    h["how"] = h["ts"].dt.dayofweek * 24 + h["ts"].dt.hour
    return h.groupby(["item", "how"])["dev"].median().unstack()


INTRADAY_COLUMNS = ["scope", "key", "dev", "sold", "new", "n"]


def intraday_week(hourly: pd.DataFrame, start: datetime, end: datetime, day_hour: int = 10,
                  top_items: int = 300, min_obs: int = 24) -> pd.DataFrame:
    """One week's intraday profile, kept for good after the hourly rows (raw, 30 days) are gone.

    Per liquid item (the `top_items` most sold, each seen at least `min_obs` times) and UTC hour of day: `dev`, the
    median log distance of the lowest buyout from that item's median lowest buyout of the same market day (below 0:
    a cheaper hour to buy, above: a better hour to sell); `sold` and `new`, units sold and newly listed per hour
    (sales only where a diff was measured); `n`, snapshots. The market as a whole ("market") by hour of week
    (dow*24 + hour, Monday 0): the same median deviation pooled over liquid items, and units sold and listed per
    hour summed over them. Keys: "h00".."h23" for items, "w000".."w167" for the market."""
    empty = pd.DataFrame(columns=INTRADAY_COLUMNS)
    if hourly is None or hourly.empty:
        return empty
    h = hourly[["ts", "item", "min", "sold_lo", "new_qty", "gap_h"]].copy()
    h["ts"] = pd.to_datetime(h["ts"], utc=True)
    h = h[(h["ts"] >= pd.Timestamp(start)) & (h["ts"] < pd.Timestamp(end))]
    h["min"] = pd.to_numeric(h["min"], errors="coerce")
    h = h[h["min"] > 0]
    if h.empty:
        return empty
    h["mday"] = (h["ts"] - pd.Timedelta(hours=day_hour)).dt.floor("D")
    h["lmin"] = np.log(h["min"])
    h["dev"] = h["lmin"] - h.groupby(["item", "mday"])["lmin"].transform("median")
    gap = pd.to_numeric(h["gap_h"], errors="coerce")
    sold = pd.to_numeric(h["sold_lo"], errors="coerce")
    new = pd.to_numeric(h["new_qty"], errors="coerce")
    ok = (gap > 0) & (sold >= 0)
    h["sold"] = np.where(ok, sold / gap.where(gap > 0), np.nan)
    h["new"] = np.where((gap > 0) & (new >= 0), new / gap.where(gap > 0), np.nan)
    obs = h.groupby("item").size()
    rate = h.groupby("item")["sold"].mean().fillna(0)
    liquid = rate[obs.reindex(rate.index).fillna(0) >= min_obs].sort_values(ascending=False).head(top_items).index
    h = h[h["item"].isin(liquid)]
    if h.empty:
        return empty
    h["hour"] = h["ts"].dt.hour
    per = h.groupby(["item", "hour"]).agg(dev=("dev", "median"), sold=("sold", "mean"), new=("new", "mean"),
                                         n=("dev", "size")).reset_index()
    per["scope"] = per["item"].astype(int).astype(str)
    per["key"] = per["hour"].map(lambda x: f"h{int(x):02d}")
    h["how"] = h["ts"].dt.dayofweek * 24 + h["hour"]
    snap = h.groupby("ts").agg(sold=("sold", "sum"), new=("new", "sum"), how=("how", "first"))
    mk = h.groupby("how").agg(dev=("dev", "median")).join(
        snap.groupby("how").agg(sold=("sold", "mean"), new=("new", "mean"), n=("sold", "size"))).reset_index()
    mk["scope"] = "market"
    mk["key"] = mk["how"].map(lambda x: f"w{int(x):03d}")
    out = pd.concat([per[INTRADAY_COLUMNS], mk[INTRADAY_COLUMNS]], ignore_index=True)
    for c in ("dev", "sold", "new"):
        out[c] = out[c].astype(float).round(4)
    return out


COMMODITY_CLASSES = {0, 3, 5, 7}  # consumables, gems, reagents, trade goods: what the index tracks


def commodity_ids(meta: dict[int, dict] | None) -> set[int] | None:
    """Items the market index may use: commodities, not gear or recipes (a 40,000g War Hammer listing that never
    sells would otherwise be the index's heaviest member). None when there is no metadata to decide with."""
    if not meta:
        return None
    return {int(i) for i, m in meta.items() if (m or {}).get("class_id") in COMMODITY_CLASSES}


def market_index(daily: pd.DataFrame, min_obs: int = 12, top_n: int = 150, include_backfill: bool = False,
                 min_items: int = 5, eligible: set[int] | None = None) -> pd.DataFrame:
    """Chained turnover-weighted index of liquid items (base 100 on the first day).

    Hourly-derived days need `min_obs` snapshots. With `include_backfill`, daily rows imported from Auctionator scans
    (one observation, sales unknown: sold_lo == -1) count too, but only on days whose scan covered at least half
    the usual basket: a partial scan of a few items would move the index on composition alone."""
    empty = pd.DataFrame(columns=["day", "index", "n_items"])
    if daily is None or daily.empty:
        return empty
    keep = daily["obs"] >= min_obs
    if include_backfill:
        keep |= daily["sold_lo"] == -1
    d = daily[keep & (daily["mkt_avg"] > 0)].copy()
    if eligible is not None:
        d = d[d["item"].astype(int).isin(eligible)]
    if d.empty:
        return empty
    # weights from each item's median price over the days, not each day's: one hour in which a swept book left only a
    # joke listing (9,999,999,999c, house 111 on Dec 2, 04:00 UTC) put a day's mean market value at 55,555g, gave that
    # one item more than half the weight and so made the weighted median its own move (the index x1,000,000 for a day)
    typical = d.groupby("item")["mkt_avg"].median()
    turnover = d["sold_lo"].clip(lower=0).groupby(d["item"]).sum() * typical
    if turnover.sum() <= 0:
        turnover = d["qty_avg"].fillna(0).groupby(d["item"]).sum() * typical
    basket = set(turnover.sort_values(ascending=False).head(top_n).index)
    d = d[d["item"].isin(basket)]
    if include_backfill:
        per_day = d.groupby("day")["item"].nunique()
        full = per_day[per_day >= max(min_items, 0.5 * float(per_day.median()))].index
        d = d[d["day"].isin(full)]
    d = d.sort_values(["item", "day"])
    # scan days move by the day's lowest price (a scan can miss cheap listings, which inflates the day's highest
    # minimum and so the midpoint); hourly days by market value. No change is counted across the two kinds.
    scan = d["sold_lo"] == -1
    price = np.where(scan & (d["min_low"] > 0), d["min_low"], d["mkt_avg"]).astype(float)
    d["lr"] = pd.Series(np.log(price), index=d.index).groupby(d["item"]).diff()
    d.loc[scan.astype(int).groupby(d["item"]).diff().fillna(0) != 0, "lr"] = np.nan
    d["w"] = d["item"].map(turnover).fillna(0)
    rows = []
    level = 100.0
    for day, g in d.groupby("day"):
        g = g.dropna(subset=["lr"])
        if len(g) >= 5:
            # weighted median of log changes is robust to a few items spiking
            g = g.sort_values("lr")
            cw = g["w"].cumsum()
            med = float(g.loc[cw >= cw.iloc[-1] / 2, "lr"].iloc[0])
            level *= float(np.exp(med))
        rows.append({"day": day, "index": round(level, 3), "n_items": int(len(g))})
    return pd.DataFrame(rows)


def index_drift_per_week(index: pd.DataFrame, days: int = 15) -> float | None:
    """Half the index's log change per week over its last `days` calendar days (the forecast's market drift),
    capped at -5%..+3% a week; None with fewer than 8 index days."""
    if index is None or len(index) < 8:
        return None
    ix = index.copy()
    ix["day"] = pd.to_datetime(ix["day"])
    last = ix[ix["day"] >= ix["day"].max() - pd.Timedelta(days=days - 1)]
    if len(last) < 2:
        return None
    weeks = max(1.0, (last["day"].iloc[-1] - last["day"].iloc[0]).days / 7)
    return float(np.clip(0.5 * np.log(last["index"].iloc[-1] / last["index"].iloc[0]) / weeks, -0.05, 0.03))


def load_primary_history(store: Store, house: int, days: int) -> pd.DataFrame:
    return store.load_hourly(house, days=days)


def attach_meta(view: pd.DataFrame, meta: dict[int, dict], universe) -> pd.DataFrame:
    if view.empty:
        return view
    v = view.copy()
    v["named"] = [bool(meta.get(int(i), {}).get("name")) for i in v.index]
    v["name"] = [meta.get(int(i), {}).get("name") or f"item {i}" for i in v.index]
    v["quality"] = [meta.get(int(i), {}).get("quality") for i in v.index]
    v["vendor_sell"] = [meta.get(int(i), {}).get("sell") or 0 for i in v.index]
    v["meta_source"] = [meta.get(int(i), {}).get("source") or ("blizzard" if int(i) in meta else None) for i in v.index]
    # where the merchant price came from: "addon" = the game client reported it (the ground truth)
    v["sell_source"] = [meta.get(int(i), {}).get("sell_source") for i in v.index]
    v["tags"] = [sorted(universe.tags_for(int(i), meta)) for i in v.index]
    v["cap"] = [universe.cap_copper(int(i), meta) for i in v.index]
    v["note"] = [universe.note_for(int(i)) for i in v.index]
    return v
