"""Market view: per-item current state, bands, liquidity and volatility, plus a market-wide price index."""

from __future__ import annotations

from datetime import datetime

import numpy as np
import pandas as pd

from .store import Store


def market_view(hourly: pd.DataFrame, now: datetime | None = None, lookback_days: int = 7) -> pd.DataFrame:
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
    qmin = g["min"].quantile([0.15, 0.50, 0.75]).unstack()
    qmin.columns = ["min_b15", "min_b50", "min_b75"]
    hours = g["ts"].nunique().rename("hours")
    span_days = ((g["ts"].max() - g["ts"].min()).dt.total_seconds() / 86400.0).rename("span_days")
    qty_med = g["qty"].median().rename("qty_med")
    d25_med = g["d25"].median().rename("d25_med") if "d25" in win else pd.Series(dtype="float64", name="d25_med")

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

    # volatility: std of daily log changes of the daily median market value
    daily = h.assign(day=h["ts"].dt.floor("D")).groupby(["item", "day"])["mkt"].median().reset_index()
    daily["lr"] = daily.groupby("item")["mkt"].transform(lambda s: np.log(s.clip(lower=1)).diff())
    vol = daily.groupby("item")["lr"].std().rename("vol_daily")

    v = latest[["n", "qty", "min", "mkt", "p10", "p25", "p50", "d5", "d10", "d25", "cost10"]].copy()
    v["ts"] = last_ts
    v = v.join([q, qmin, hours, span_days, qty_med, d25_med, per_day_lo, per_day_hi, new_day, mkt_24h, mkt_7d, vol], how="left")
    v["chg_24h"] = v["mkt"] / v["mkt_24h"] - 1
    v["chg_7d"] = v["mkt"] / v["mkt_7d"] - 1
    v["sold_day"] = (v["sold_day_lo"] + v["sold_day_hi"]) / 2
    v["turnover_day"] = v["sold_day_lo"].fillna(0) * v["mkt"]
    # where are we in the band? 0 = at the 10th percentile, 1 = at the 90th
    width = (v["b90"] - v["b10"]).replace(0, np.nan)
    v["band_pos"] = ((v["mkt"] - v["b10"]) / width).clip(-1, 2)
    v["data_quality"] = np.select(
        [v["hours"].fillna(0) >= 96, v["hours"].fillna(0) >= 24], ["good", "fair"], default="thin"
    )
    return v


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
    turnover = (d["mkt_avg"] * d["sold_lo"].clip(lower=0)).groupby(d["item"]).sum()
    if turnover.sum() <= 0:
        turnover = (d["mkt_avg"] * d["qty_avg"].fillna(0)).groupby(d["item"]).sum()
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
