#!/usr/bin/env python3
"""Sales of every item: how far was "30% of what is listed sells a day" from the count?

Until Dec 6, 2026 the tools knew the sales a day of the goods house 114 follows hour by hour (about 1,100 of some
7,500 on the house) and guessed the rest: 30% of the listed quantity sells a day. The guess sized bets and set the
swing gate's confidence, gave a craft's and a gathered good's sales a day, cut the plan's chunks and set a wager's
trust words. The daily rows have counted every item's sales on every collected house since Nov 27
(store.daily_from_archive: the hourly estimate summed over the day's measured hours), and auctionator.daily_sales now
gives the tools that count. This script puts the guess beside the count and checks what the fill rests on.

Part 1, the guess against the count. A measurement of the rule the fill replaced, not a test of an idea. It was
written after an earlier draft's first numbers were seen, so it claims nothing as stated in advance.
  unit      one good on one house on one closed market day with 12 or more measured hours, listed that day
  compared  the day's count scaled to 24 hours (sold_lo x 24 / hours_covered) with the day's mean listed quantity
            (qty_avg). The rule says the first is 0.30 of the second
  reading   per kind and price band: units counted sold over units listed (a ratio of sums: the share). The per-day
            reading is that share on each market day. 90% ranges (research/AGENDA.md rules 4 and 7,
            research_stats.day_cluster_ci): goods resampled; goods and days resampled together; a t-interval on the
            per-day shares. A good on seven houses is one good: its rows are summed by day first
  verdict   the rule is off in a cell when the goods-and-days range and the t-interval both leave 0.30 outside
  beside    the typical good (the median over a house's goods of its own sold over listed) and the share of goods
            the rule misses by two times or more each way; the share with the certain sales (sold_sure) and with
            the high count (sold_hi)
  days      market days counted the current way (Dec 1, 2026 on; collect.NEWEST_FIRST_FROM) carry the reading; the
            days before stand beside it and are never pooled with it
  bands     the good's usual lowest listing: the median of its days' min_med on all houses
  kinds     goods (every class but Weapon, Armor and Recipe), gear (Weapon, Armor), recipes; Trade Goods and
            Consumable on their own

Part 2, what the fill rests on.
  (a) one count: on the goods house 114 follows hour by hour, per good and market day, the hourly rows' sales summed
      against the daily row
  (b) one figure: auctionator.daily_sales against analytics.market_view on the same seven market days and goods
      (the fill; the same without its cut of one big day; the median day, which an earlier draft used)
  (c) forward, as the tools use it: every market day from Dec 1 on, on every house, against the figure the tools had
      the day before (auctionator.daily_view on the seven days before it), beside the guess they had then
  (d) one more day: the figures on house 114 with the last market day and without it, on the goods described from
      daily rows: how many cross 5 and 20 a day (20 is the market page's liquid filter)

Part 3, house 114 as the tools see it now: for the goods the market view describes from daily rows
(pipeline.with_daily_rows), the guess (30% of the week's median listed quantity) against the count, by kind and price
band, and the goods where the two differ most.

What the count is: a commodity's units a buyer takes cheapest first; a whole listing gone from the front of the book
counts as sold, though its seller may have cancelled it. Gear and recipes are one auction each, and a listing that
left with time on the clock counts as sold: none of that is certain (their sold_sure is 0).

Derived numbers only: the script prints tables, and with --out writes them as JSON to a path outside the repository.
It writes nothing into the data directory (the store's cache goes to WOWGOLD_CACHE). No outside prices.

Run:  PYTHONPATH=src python research/studies/sales_of_every_item.py --data /tmp/ds      (or WOWGOLD_DATA=/tmp/ds)
"""
from __future__ import annotations

import argparse
import json
import os
from datetime import datetime, timedelta, timezone
from pathlib import Path

import numpy as np
import pandas as pd

from wowgold import analytics, auctionator
from wowgold.collect import NEWEST_FIRST_FROM
from wowgold.research_stats import day_cluster_ci
from wowgold.store import Store

RULE = 0.30
MIN_HOURS = auctionator.SALES_MIN_HOURS
NEW_FROM = NEWEST_FIRST_FROM.strftime("%Y-%m-%d")       # market days counted the current way
DAY_START = 10                                          # a market day starts 10:00 UTC
LIQUID = 20                                             # the market page's liquid filter: 20 or more sold a day
BANDS = [("under 1s", 0, 100), ("1s to 10s", 100, 1_000), ("10s to 1g", 1_000, 10_000), ("1g to 10g", 10_000, 100_000),
         ("10g to 100g", 100_000, 1_000_000), ("100g and over", 1_000_000, float("inf"))]
GEAR_CLASSES, RECIPE_CLASS, TRADE_CLASSES, CONSUMABLE_CLASS = {2, 4}, 9, {5, 7}, 0
KINDS = ("goods", "gear", "recipes")
MAX_CELLS = 6e7           # draws x rows of one range: the weight matrices stay under half a gigabyte each


# --- the rows -----------------------------------------------------------------------------------------------------
def houses_in(data: Path) -> list[int]:
    """Every house with daily rows in the data directory."""
    d = Path(data) / "daily"
    return sorted(int(p.name) for p in d.iterdir() if p.is_dir() and p.name.isdigit()) if d.exists() else []


def item_days(store: Store, houses: list[int], min_hours: float = MIN_HOURS) -> pd.DataFrame:
    """One row per good, house and measured market day: the count scaled to 24 hours (`sold`, `hi`, `sure`), the
    day's mean listed quantity, its median lowest listing, and whether the day is counted the current way. Scan days
    (no count) and days under `min_hours` measured hours are left out."""
    frames = []
    for house in houses:
        d = store.load_daily(house)
        if d is None or d.empty:
            continue
        lo = pd.to_numeric(d["sold_lo"], errors="coerce")
        hours = pd.to_numeric(d["hours_covered"], errors="coerce")
        keep = (lo >= 0) & (hours >= min_hours)
        d, lo, hours = d[keep], lo[keep], hours[keep]
        scale = 24.0 / hours
        hi = pd.to_numeric(d["sold_hi"], errors="coerce")
        sure = pd.to_numeric(d["sold_sure"], errors="coerce") if "sold_sure" in d else pd.Series(np.nan, index=d.index)
        low = pd.to_numeric(d["min_med"], errors="coerce") if "min_med" in d else pd.Series(np.nan, index=d.index)
        frames.append(pd.DataFrame({
            "house": house, "item": d["item"].astype(int), "day": d["day"].astype(str).str[:10],
            "sold": lo * scale, "hi": hi.where(hi >= lo, lo) * scale, "sure": sure.where(sure >= 0) * scale,
            "listed": pd.to_numeric(d["qty_avg"], errors="coerce"),
            "low": low.where(low > 0).fillna(pd.to_numeric(d["min_low"], errors="coerce")), "hours": hours}))
    if not frames:
        return pd.DataFrame(columns=["house", "item", "day", "sold", "hi", "sure", "listed", "low", "hours", "new"])
    out = pd.concat(frames, ignore_index=True)
    out["new"] = out["day"] >= NEW_FROM
    return out


def kind_of(meta: dict[int, dict], item: int) -> str:
    c = (meta.get(int(item)) or {}).get("class_id")
    return "gear" if c in GEAR_CLASSES else "recipes" if c == RECIPE_CLASS else "goods"


def band_of(price: float) -> str | None:
    if price is None or not np.isfinite(price) or price <= 0:
        return None
    return next(name for name, lo, hi in BANDS if lo <= price < hi)


def label(rows: pd.DataFrame, meta: dict[int, dict]) -> pd.DataFrame:
    """The rows with each good's kind, class and price band (its usual lowest listing over all houses and days)."""
    usual = rows[rows["low"] > 0].groupby("item")["low"].median()
    items = pd.Index(rows["item"].unique())
    kinds = pd.Series([kind_of(meta, i) for i in items], index=items, dtype=object)
    classes = pd.Series([(meta.get(int(i)) or {}).get("class_id") for i in items], index=items, dtype=object)
    return rows.assign(kind=rows["item"].map(kinds), cls=rows["item"].map(classes),
                       band=rows["item"].map(usual.map(band_of)))


# --- part 1: the guess against the count ------------------------------------------------------------------------------
def share_stat(sold, listed):
    """units sold / units listed over weighted rows, for research_stats.day_cluster_ci."""
    a, b = np.asarray(sold, dtype=float), np.asarray(listed, dtype=float)

    def f(W: np.ndarray) -> np.ndarray:
        with np.errstate(divide="ignore", invalid="ignore"):
            return (W @ a) / (W @ b)
    return f


def share(rows: pd.DataFrame, col: str = "sold", ranges: bool = True) -> dict | None:
    """The pooled share of the listed quantity that `col` says sold a day, with its per-day readings and ranges.
    The same good on several houses is one good: its rows are summed by day first."""
    r = rows[(rows["listed"] > 0) & rows[col].notna()]
    if r.empty:
        return None
    g = r.groupby(["item", "day"], as_index=False)[[col, "listed"]].sum()
    out = {"share": float(g[col].sum() / g["listed"].sum()), "goods": int(g["item"].nunique()), "days": int(g["day"].nunique()),
           "item_days": int(len(r)), "per_day": {d: float(x[col].sum() / x["listed"].sum()) for d, x in g.groupby("day")}}
    if ranges:
        reps = int(min(600, max(100, MAX_CELLS // max(1, len(g)))))
        ci = day_cluster_ci(g["item"].to_numpy(), g["day"].to_numpy(), share_stat(g[col], g["listed"]), reps=reps)
        out.update({k: ci[k] for k in ("item_range", "two_way_range", "t_range")})
    return out


def verdict(s: dict | None, rule: float = RULE) -> str:
    """Off only when the goods-and-days range and the t-interval on the days both leave the rule outside."""
    if not s or not s.get("two_way_range") or not s.get("t_range"):
        return "not read"
    outside = [r[1] < rule or r[0] > rule for r in (s["two_way_range"], s["t_range"])]
    if not all(outside):
        return "not shown"
    return "rule too high" if s["share"] < rule else "rule too low"


def typical(rows: pd.DataFrame, rule: float = RULE) -> dict | None:
    """A house's good as the unit: its own sold over listed across its days; the median good, and how many goods the
    rule misses by two times or more (it says twice the count or more, or half the count or less)."""
    r = rows[rows["listed"] > 0]
    if r.empty:
        return None
    g = r.groupby(["house", "item"])[["sold", "listed"]].sum()
    x = g["sold"] / g["listed"]
    return {"goods": int(len(x)), "median": float(x.median()), "q25": float(x.quantile(0.25)), "q75": float(x.quantile(0.75)),
            "none_sold": float((x == 0).mean()), "rule_2x_high": float((x <= rule / 2).mean()),
            "rule_2x_low": float((x >= rule * 2).mean())}


def rule_table(rows: pd.DataFrame, ranges: bool = True) -> list[dict]:
    """Per kind and price band, on the days counted the current way, with the earlier days beside."""
    cells = [(k, None, rows[rows["kind"] == k]) for k in KINDS]
    cells += [(k, b, rows[(rows["kind"] == k) & (rows["band"] == b)]) for k in KINDS for b, _, _ in BANDS]
    cells += [("trade goods", None, rows[rows["cls"].isin(TRADE_CLASSES)]),
              ("consumables", None, rows[rows["cls"] == CONSUMABLE_CLASS])]
    out = []
    for kind, band, sub in cells:
        new, old = sub[sub["new"]], sub[~sub["new"]]
        s = share(new, ranges=ranges)
        if s is None:
            continue
        sure, hi, before = share(new, "sure", False), share(new, "hi", False), share(old, ranges=False)
        out.append({"kind": kind, "band": band or "all", **s, "verdict": verdict(s) if ranges else "not read",
                    "typical": typical(new), "share_sure": sure and sure["share"], "share_hi": hi and hi["share"],
                    "before": before and {"share": before["share"], "per_day": before["per_day"]}})
    return out


def by_house(rows: pd.DataFrame) -> list[dict]:
    """The pooled share house by house (days counted the current way): does one house carry the reading?"""
    new = rows[rows["new"] & (rows["listed"] > 0)]
    out = []
    for house, sub in new.groupby("house"):
        row = {"house": int(house), "item_days": int(len(sub))}
        for k in KINDS:
            x = sub[sub["kind"] == k]
            row[k] = float(x["sold"].sum() / x["listed"].sum()) if x["listed"].sum() > 0 else None
        out.append(row)
    return out


# --- part 2: what the fill rests on -----------------------------------------------------------------------------------
def market_day(ts: pd.Series) -> pd.Series:
    return (ts - pd.Timedelta(hours=DAY_START)).dt.floor("D").dt.strftime("%Y-%m-%d")


def measured_days(daily: pd.DataFrame, min_hours: float = MIN_HOURS) -> list[str]:
    """The house's market days with a count over `min_hours` measured hours or more."""
    lo = pd.to_numeric(daily["sold_lo"], errors="coerce")
    hours = pd.to_numeric(daily["hours_covered"], errors="coerce")
    days = daily.loc[(lo >= 0) & (hours >= min_hours), "day"].astype(str).str[:10]
    return sorted(days.unique())


def one_count(hourly: pd.DataFrame, daily: pd.DataFrame, days: list[str]) -> dict | None:
    """(a) Per good and market day, the hourly rows' sales summed against the daily row. On a good seen in every
    snapshot of the day the two are the same sum; the daily row also has the hour that sold a good out, which leaves
    no hourly row."""
    if hourly is None or hourly.empty or daily is None or daily.empty:
        return None
    h = hourly[hourly["sold_lo"] >= 0].assign(day=lambda x: market_day(x["ts"]))
    h = h[h["day"].isin(days)]
    hd = h.groupby(["item", "day"]).agg(h_lo=("sold_lo", "sum"), h_rows=("ts", "nunique")).reset_index()
    snaps = h.groupby("day")["ts"].nunique()
    d = daily.assign(day=daily["day"].astype(str).str[:10], d_lo=pd.to_numeric(daily["sold_lo"], errors="coerce"))
    d = d[d["day"].isin(days) & (d["d_lo"] >= 0)]
    j = hd.merge(d[["day", "item", "d_lo"]], on=["day", "item"])
    if j.empty:
        return None
    full = j[j["h_rows"] >= j["day"].map(snaps)]
    return {"item_days": int(len(j)), "seen_all_day": int(len(full)),
            "same_count_all_day": int((full["h_lo"] == full["d_lo"]).sum()),
            "daily_more": float((j["d_lo"] > j["h_lo"]).mean()), "daily_less": float((j["d_lo"] < j["h_lo"]).mean()),
            "total_ratio": float(j["d_lo"].sum() / j["h_lo"].sum()) if j["h_lo"].sum() > 0 else None}


def figures(daily: pd.DataFrame, last_day) -> pd.DataFrame:
    """The figures over the seven market days that end with `last_day`: the fill (auctionator.daily_sales), the same
    without its cut, and the median day (the measured days' median, days without a row at 0)."""
    days = auctionator.sales_days(daily, last_day)
    if days is None:
        return pd.DataFrame(columns=["fill", "uncut", "median_day"])
    lo, _, _ = days
    return pd.DataFrame({"fill": auctionator.daily_sales(daily, last_day)["sold_day_lo"],
                         "uncut": auctionator.daily_sales(daily, last_day, top_x=None)["sold_day_lo"],
                         "median_day": lo.median(axis=1)})


def ratio_summary(x: pd.Series, y: pd.Series) -> dict:
    """x over y on the goods where both are above 0: the median ratio, its spread, and how often within 20% or 2x."""
    ok = (x > 0) & (y > 0)
    r = np.log(x[ok] / y[ok])
    if r.empty:
        return {"goods": 0}
    return {"goods": int(len(r)), "median": float(np.exp(r.median())), "q25": float(np.exp(r.quantile(0.25))),
            "q75": float(np.exp(r.quantile(0.75))), "p05": float(np.exp(r.quantile(0.05))),
            "p95": float(np.exp(r.quantile(0.95))), "within_20pct": float((r.abs() < np.log(1.2)).mean()),
            "within_2x": float((r.abs() < np.log(2)).mean()),
            "rank_corr": float(x[ok].rank().corr(y[ok].rank())) if len(r) >= 3 else None,
            "total_ratio": float(x[ok].sum() / y[ok].sum())}


def one_figure(hourly: pd.DataFrame, daily: pd.DataFrame, last_day: str) -> dict | None:
    """(b) The hourly view's sales a day over the seven market days that end with `last_day` against the figures
    from the daily rows over the same days, on the goods that have both. The view counts the hours a good was listed
    (it has rows only then), the daily figure every measured hour: on a good listed now and then it reads lower."""
    if hourly is None or hourly.empty:
        return None
    end = pd.Timestamp(last_day, tz="UTC") + pd.Timedelta(days=1, hours=DAY_START)
    h = hourly[(hourly["ts"] >= end - pd.Timedelta(days=7)) & (hourly["ts"] < end)]
    v = analytics.market_view(h, lookback_days=7, day_boundary_hour=DAY_START)
    if v.empty:
        return None
    f = figures(daily, last_day)
    both = f.join(v["sold_day_lo"].rename("hourly"), how="inner").dropna(subset=["hourly"])
    out = {"window": [str((pd.Timestamp(last_day) - pd.Timedelta(days=6)).date()), last_day], "goods": int(len(both))}
    cuts = [0, 1, 3, 10, 30, 100, 1000, np.inf]
    for col in ("fill", "uncut", "median_day"):
        b = both.dropna(subset=[col])
        res = ratio_summary(b[col], b["hourly"])
        res["zero_here_only"] = int(((b[col] == 0) & (b["hourly"] > 0)).sum())
        res["zero_hourly_only"] = int(((b[col] > 0) & (b["hourly"] == 0)).sum())
        ok = b[(b[col] > 0) & (b["hourly"] > 0)]
        r = np.log(ok[col] / ok["hourly"])
        res["by_sales"] = [{"sold_a_day": f"{lo:g} to {hi:g}", "goods": int(len(x)), "median": float(np.exp(x.median()))}
                           for (lo, hi), x in ((k, r[(ok["hourly"] >= k[0]) & (ok["hourly"] < k[1])])
                                               for k in zip(cuts[:-1], cuts[1:])) if len(x)]
        out[col] = res
    return out


def forward(daily: pd.DataFrame, house: int, meta: dict[int, dict]) -> pd.DataFrame:
    """(c) Every market day from Dec 1 on with a count, against what the tools had the day before: the daily view's
    figure over the seven days before it (the fill), the same without the cut, the median day, and the guess (30% of
    the week's median listed quantity, as betting, crafting and farming computed it). A good without a row that day
    sold 0. One row per good the view described the day before."""
    days = measured_days(daily)
    recs = []
    for t in [d for d in days if d >= NEW_FROM]:
        prev = pd.Timestamp(t) - pd.Timedelta(days=1)
        v = auctionator.daily_view(daily, prev.to_pydatetime().replace(tzinfo=timezone.utc))
        if v.empty or "sold_day_lo" not in v:
            continue
        v = v[v["sold_day_lo"].notna()]
        f = figures(daily, prev)
        today = auctionator.sales_days(daily, pd.Timestamp(t), lookback_days=1)
        actual = today[0].iloc[:, 0] if today is not None else pd.Series(dtype="float64")
        qty = v["qty_med"].where(v["qty_med"] > 0, v["qty"]).fillna(0.0)
        recs.append(pd.DataFrame({
            "house": house, "day": t, "item": v.index.astype(int), "fill": v["sold_day_lo"].to_numpy(),
            "uncut": f["uncut"].reindex(v.index).to_numpy(), "median_day": f["median_day"].reindex(v.index).to_numpy(),
            "guess": RULE * qty.to_numpy(), "actual": actual.reindex(v.index).fillna(0.0).to_numpy()}))
    if not recs:
        return pd.DataFrame(columns=["house", "day", "item", "fill", "uncut", "median_day", "guess", "actual", "kind"])
    out = pd.concat(recs, ignore_index=True)
    items = out["item"].unique()
    out["kind"] = out["item"].map(dict(zip(items, (kind_of(meta, i) for i in items))))
    return out


def score(pred: pd.Series, actual: pd.Series) -> dict:
    """How a figure said the next day: the log error with one unit of slack (error: its mean size; bias: its mean,
    above 0 when the figure runs high), the total sold per unit the figure said (on all goods, and on the goods it
    put at 5 or more a day), and at the liquid line: of the goods put at 20 or more, the share whose day reached it,
    and of the days that reached it, the share the figure had put there."""
    ok = pred.notna()
    p, y = pred[ok].astype(float), actual[ok].astype(float)
    if p.empty:
        return {"cases": 0}
    lg = np.log((p + 1) / (y + 1))
    at5, at20, y20 = p >= 5, p >= LIQUID, y >= LIQUID
    return {"cases": int(len(p)), "error": float(lg.abs().mean()), "bias": float(lg.mean()),
            "sold_per_unit_said": float(y.sum() / p.sum()) if p.sum() > 0 else None,
            "sold_per_unit_said_5": float(y[at5].sum() / p[at5].sum()) if p[at5].sum() > 0 else None,
            "put_at_20": int(at20.sum()), "reached_20_of_put": float(y20[at20].mean()) if at20.any() else None,
            "put_of_reached_20": float(at20[y20].mean()) if y20.any() else None,
            "twice_or_more": float((p > 2 * y + 1).mean()), "half_or_less": float((p < 0.5 * y - 1).mean())}


def forward_table(fw: pd.DataFrame) -> dict:
    """The forward reading: every figure on every case, the fill and the guess by kind, and the fill day by day."""
    if fw.empty:
        return {}
    out = {"cases": int(len(fw)), "houses": sorted(int(h) for h in fw["house"].unique()), "days": sorted(fw["day"].unique()),
           "figures": {c: score(fw[c], fw["actual"]) for c in ("fill", "uncut", "median_day", "guess")},
           "by_kind": {k: {c: score(g[c], g["actual"]) for c in ("fill", "guess")} for k, g in fw.groupby("kind")},
           "per_day": {d: {c: score(g[c], g["actual"])["sold_per_unit_said"] for c in ("fill", "guess")}
                       for d, g in fw.groupby("day")}}
    # what the cut does: the goods it sets to 0 (they sold on one day of three or more) and the goods it lowers
    out["cut_to_zero"] = cut_cases(fw[(fw["fill"] == 0) & (fw["uncut"] > 0)])
    out["cut_lowered"] = cut_cases(fw[(fw["fill"] > 0) & (fw["fill"] < fw["uncut"] - 1e-9)])
    return out


def cut_cases(c: pd.DataFrame) -> dict:
    """Cases the cut changed: what the figure said with and without it, what the next day sold, and the log error of
    each, in all and by the uncut figure."""
    def one(g: pd.DataFrame) -> dict:
        return {"cases": int(len(g)), "uncut_said": float(g["uncut"].sum()), "fill_said": float(g["fill"].sum()),
                "sold": float(g["actual"].sum()), "sold_any": float((g["actual"] > 0).mean()) if len(g) else None,
                "error_fill": score(g["fill"], g["actual"]).get("error"), "error_uncut": score(g["uncut"], g["actual"]).get("error")}
    out = one(c)
    out["by_uncut"] = [{"uncut": f"{lo:g} to {hi:g}", **one(g)} for lo, hi in ((0, 1), (1, 5), (5, 20), (20, np.inf))
                       if len(g := c[(c["uncut"] >= lo) & (c["uncut"] < hi)])]
    return out


def one_more_day(daily: pd.DataFrame, last_day: str, skip: set[int]) -> dict | None:
    """(d) The figures with the last market day and without it, on the goods not in `skip` (followed hour by hour):
    how many cross 5 and 20 a day, and the mean size of the change (log, one unit of slack)."""
    days = measured_days(daily)
    if last_day not in days or days.index(last_day) == 0:
        return None
    a, b = figures(daily, last_day), figures(daily, days[days.index(last_day) - 1])
    a, b = a[~a.index.isin(skip)], b[~b.index.isin(skip)]
    both = a.join(b, rsuffix="_before", how="inner")
    out = {"goods": int(len(both))}
    for col in ("fill", "uncut", "median_day"):
        x, y = both[col], both[col + "_before"]
        out[col] = {"cross_5": int(((x >= 5) != (y >= 5)).sum()), "cross_20": int(((x >= LIQUID) != (y >= LIQUID)).sum()),
                    "change": float(np.log((x + 1) / (y + 1)).abs().mean()), "zero": float((x == 0).mean()),
                    "at_20": int((x >= LIQUID).sum())}
    return out


# --- part 3: house 114 as the tools see it ----------------------------------------------------------------------------
def guess_and_count(view: pd.DataFrame, meta: dict[int, dict], bands: dict[int, str], top: int = 8) -> dict | None:
    """The goods the market view describes from daily rows: what the guess said (30% of the week's median listed
    quantity) and what the count says, by kind and price band."""
    if view is None or view.empty or "sold_from" not in view:
        return None
    v = view[view["sold_from"] == "daily"].copy()
    if v.empty:
        return None
    v["guess"] = RULE * v["qty_med"].where(v["qty_med"] > 0, v["qty"]).fillna(0.0)
    v["kind"] = [kind_of(meta, i) for i in v.index]
    v["band"] = [bands.get(int(i)) or "no price" for i in v.index]
    v["name"] = [(meta.get(int(i)) or {}).get("name") or f"item {i}" for i in v.index]

    def cell(g: pd.DataFrame) -> dict:
        c = g["sold_day_lo"]
        return {"goods": int(len(g)), "guess_sum": float(g["guess"].sum()), "count_sum": float(c.sum()),
                "guess_median": float(g["guess"].median()), "count_median": float(c.median()), "count_zero": int((c == 0).sum()),
                "guess_20": int((g["guess"] >= LIQUID).sum()), "count_20": int((c >= LIQUID).sum()),
                "guess_5": int((g["guess"] >= 5).sum()), "count_5": int((c >= 5).sum()),
                "guess_2x_high": float((g["guess"] >= 2 * c).mean()), "guess_2x_low": float((g["guess"] <= 0.5 * c).mean())}
    out = {"view_rows": int(len(view)), "daily_rows": int(len(v)), "no_count": int(view["sold_day_lo"].isna().sum()),
           "hourly_rows": int((view["sold_from"] == "hourly").sum()),
           "kinds": [{"kind": k, "band": "all", **cell(g)} for k, g in v.groupby("kind")],
           "bands": [{"kind": k, "band": b, **cell(g)} for (k, b), g in v.groupby(["kind", "band"])],
           "guess_low": [], "guess_high": []}
    goods = v[v["kind"] == "goods"]
    diff = goods["sold_day_lo"] - goods["guess"]
    for key, idx in (("guess_low", diff.sort_values(ascending=False).head(top).index),
                     ("guess_high", diff.sort_values().head(top).index)):
        out[key] = [{"name": v.at[i, "name"], "guess": round(float(v.at[i, "guess"]), 1),
                     "count": round(float(v.at[i, "sold_day_lo"]), 1)} for i in idx]
    return out


def house_view(hourly: pd.DataFrame, daily: pd.DataFrame, now: datetime) -> pd.DataFrame:
    """The market view the pipeline builds for a house: the hourly view, with the goods it does not describe (or not
    for a day yet) from the daily rows."""
    from wowgold.pipeline import with_daily_rows    # the pipeline's own merge (a heavy import: only here)
    v = analytics.market_view(hourly, lookback_days=7, day_boundary_hour=DAY_START) if hourly is not None else pd.DataFrame()
    return with_daily_rows(v, auctionator.daily_view(daily, now))


# --- printing ---------------------------------------------------------------------------------------------------------
def pct(x, digits: int = 0) -> str:
    return "-" if x is None or not np.isfinite(x) else f"{100 * x:.{digits}f}%"


def rng(r) -> str:
    return "-" if not r else f"{pct(r[0])} to {pct(r[1])}"


def num(x, digits: int = 2) -> str:
    return "-" if x is None or not np.isfinite(x) else f"{x:.{digits}f}"


def print_report(rep: dict) -> None:
    d = rep["data"]
    print(f"Houses {d['houses']}; measured market days {d['days']}; counted the current way from {NEW_FROM}: {d['new_days']}.")
    print(f"{d['item_days']:,} good-days with a count ({d['listed_item_days']:,} listed that day), {d['goods']:,} goods.\n")
    print("PART 1. Of what is listed, the share counted sold a day (days counted the current way). The rule says 30%.")
    print(f"{'kind':12s} {'price band':14s} {'goods':>6s} {'share':>7s}  {'goods resampled':17s} {'goods and days':17s} "
          f"{'t on the days':17s} {'certain':>8s} {'high':>7s} {'typical good':>13s} {'rule 2x high':>13s} {'rule 2x low':>12s} "
          f"{'before Dec 1':>13s}  verdict")
    for r in rep["rule"]:
        t = r["typical"] or {}
        print(f"{r['kind']:12s} {r['band']:14s} {r['goods']:6d} {pct(r['share']):>7s}  {rng(r.get('item_range')):17s} "
              f"{rng(r.get('two_way_range')):17s} {rng(r.get('t_range')):17s} {pct(r['share_sure']):>8s} {pct(r['share_hi']):>7s} "
              f"{pct(t.get('median')):>13s} {pct(t.get('rule_2x_high')):>13s} {pct(t.get('rule_2x_low')):>12s} "
              f"{pct((r['before'] or {}).get('share')):>13s}  {r['verdict']}")
    print("\nThe same share day by day (the per-day reading):")
    for r in rep["rule"]:
        if r["band"] == "all":
            before = ((r["before"] or {}).get("per_day") or {}).items()
            print(f"  {r['kind']:12s} " + "  ".join(f"{k[5:]} {pct(v)}" for k, v in sorted(r["per_day"].items()))
                  + "   | before: " + "  ".join(f"{k[5:]} {pct(v)}" for k, v in sorted(before)))
    print("\nHouse by house (days counted the current way):")
    for r in rep["houses"]:
        print(f"  house {r['house']}: " + ", ".join(f"{k} {pct(r[k])}" for k in KINDS) + f"  ({r['item_days']:,} good-days)")

    print(f"\nPART 2. What the fill rests on (house {rep['house']} where hourly rows are needed).")
    a = rep.get("one_count")
    if a:
        print(f"(a) One count: {a['item_days']:,} good-days with both. Seen in every snapshot of the day: {a['seen_all_day']:,}, "
              f"the same count on {a['same_count_all_day']:,}. Over all of them the daily row is larger on {pct(a['daily_more'], 1)}, "
              f"smaller on {pct(a['daily_less'], 1)}; daily total over hourly total {num(a['total_ratio'], 4)}.")
    b = rep.get("one_figure")
    if b:
        print(f"(b) One figure, market days {b['window'][0]} to {b['window'][1]}, {b['goods']:,} goods with both. "
              "Daily figure over the hourly view's:")
        for col, words in (("fill", "the fill"), ("uncut", "without the cut"), ("median_day", "the median day")):
            x = b[col]
            if not x.get("goods"):
                continue
            print(f"  {words:16s} {x['goods']:5d} goods above 0 in both: median {num(x['median'], 3)}, half between {num(x['q25'], 3)} "
                  f"and {num(x['q75'], 3)}, 90% between {num(x['p05'], 3)} and {num(x['p95'], 3)}, within 20% {pct(x['within_20pct'], 1)}, "
                  f"within 2x {pct(x['within_2x'], 1)}, rank correlation {num(x['rank_corr'], 3)}, totals {num(x['total_ratio'], 3)}; "
                  f"0 here only {x['zero_here_only']}, 0 in the view only {x['zero_hourly_only']}")
            print("      by the view's sales a day: " + "; ".join(f"{s['sold_a_day']}: {num(s['median'])} ({s['goods']})" for s in x["by_sales"]))
    f = rep.get("forward")
    if f:
        print(f"(c) Forward: {f['cases']:,} cases (a good on a house on a day), houses {f['houses']}, days {f['days']}.")
        for col, words in (("fill", "the fill"), ("uncut", "without the cut"), ("median_day", "the median day"),
                           ("guess", "the 30% guess")):
            x = f["figures"][col]
            print(f"  {words:16s} error {num(x['error'], 3)}, bias {x['bias']:+.3f}; sold per unit said {num(x['sold_per_unit_said'])} "
                  f"(at 5+ a day {num(x['sold_per_unit_said_5'])}); put at 20+: {x['put_at_20']:,}, of them reached 20 "
                  f"{pct(x['reached_20_of_put'])}; of the days at 20+, put there {pct(x['put_of_reached_20'])}; said twice the day "
                  f"or more {pct(x['twice_or_more'])}, half or less {pct(x['half_or_less'])}")
        for k, x in f["by_kind"].items():
            fi, gu = x["fill"], x["guess"]
            print(f"  {k:8s} {fi['cases']:7,d} cases: fill error {num(fi['error'], 3)} bias {fi['bias']:+.3f} sold per unit said "
                  f"{num(fi['sold_per_unit_said'])}; guess error {num(gu['error'], 3)} bias {gu['bias']:+.3f} sold per unit said "
                  f"{num(gu['sold_per_unit_said'])}")
        print("  sold per unit said, day by day: " + "; ".join(
            f"{k[5:]} fill {num(v['fill'])} guess {num(v['guess'])}" for k, v in f["per_day"].items()))
        for key, words in (("cut_to_zero", "set to 0 (one day of sales in the window)"), ("cut_lowered", "lowered, not to 0")):
            c = f[key]
            if not c.get("cases"):
                continue
            print(f"  goods the cut {words}: {c['cases']:,} cases; said {c['fill_said']:,.0f} a day in all, uncut "
                  f"{c['uncut_said']:,.0f}; the next day sold {c['sold']:,.0f}, any sale on {pct(c['sold_any'])}; error "
                  f"{num(c['error_fill'], 3)} with the cut, {num(c['error_uncut'], 3)} without")
            for b in c["by_uncut"]:
                print(f"      uncut {b['uncut']:9s} a day: {b['cases']:6,d} cases, said {b['fill_said']:10,.0f} (uncut {b['uncut_said']:10,.0f}), "
                      f"sold {b['sold']:10,.0f}, any sale {pct(b['sold_any'])}, error {num(b['error_fill'], 3)} / {num(b['error_uncut'], 3)}")
    m = rep.get("one_more_day")
    if m:
        print(f"(d) One more day, house {rep['house']}, {m['goods']:,} goods described from daily rows:")
        for col, words in (("fill", "the fill"), ("uncut", "without the cut"), ("median_day", "the median day")):
            x = m[col]
            print(f"  {words:16s} crossed 5 a day {x['cross_5']}, crossed 20 {x['cross_20']}; mean change {num(x['change'], 3)}; "
                  f"at 0 {pct(x['zero'])}; at 20+ {x['at_20']}")
    g = rep.get("guess_and_count")
    if g:
        print(f"\nPART 3. House {rep['house']} as the tools see it: {g['view_rows']:,} goods in the view, {g['hourly_rows']:,} counted "
              f"from hourly rows, {g['daily_rows']:,} from daily rows, {g['no_count']} with no count (the 30% fallback).")
        print(f"{'kind':8s} {'price band':14s} {'goods':>6s} {'guess/day':>10s} {'count/day':>10s} {'median guess':>13s} "
              f"{'median count':>13s} {'count 0':>8s} {'20+ guess':>10s} {'20+ count':>10s} {'5+ guess':>9s} {'5+ count':>9s} "
              f"{'guess 2x high':>14s} {'guess 2x low':>13s}")
        for r in g["kinds"] + g["bands"]:
            print(f"{r['kind']:8s} {r['band']:14s} {r['goods']:6d} {r['guess_sum']:10,.0f} {r['count_sum']:10,.0f} "
                  f"{r['guess_median']:13.1f} {r['count_median']:13.1f} {r['count_zero']:8d} {r['guess_20']:10d} {r['count_20']:10d} "
                  f"{r['guess_5']:9d} {r['count_5']:9d} {pct(r['guess_2x_high']):>14s} {pct(r['guess_2x_low']):>13s}")
        for key, words in (("guess_low", "goods the guess put lowest against the count"), ("guess_high", "goods the guess put highest")):
            print(f"  {words}: " + "; ".join(f"{x['name']} {x['guess']:,.0f} against {x['count']:,.0f}" for x in g[key]))


# --- the run ----------------------------------------------------------------------------------------------------------
def newest_hourly(data: Path, house: int) -> datetime | None:
    """The end of the newest calendar day with hourly rows for the house (the data copy's now, not the clock's)."""
    files = sorted((Path(data) / "hourly" / str(house)).glob("*/*.csv*"), key=lambda p: p.name.split(".")[0])
    if not files:
        return None
    return datetime.fromisoformat(files[-1].name.split(".")[0]).replace(hour=23, minute=59, tzinfo=timezone.utc)


def run(data: Path, houses: list[int] | None = None, house: int = 114, ranges: bool = True) -> dict:
    store = Store(Path(data), Path(os.environ.get("WOWGOLD_CACHE", "/tmp/wowgold-study-cache")))
    houses = houses or houses_in(Path(data))
    meta = store.load_items_meta()
    rows = label(item_days(store, houses), meta)
    days = sorted(rows["day"].unique())
    bands = rows.drop_duplicates("item").set_index("item")["band"].dropna().to_dict()
    rep = {"house": house,
           "data": {"houses": houses, "days": days, "new_days": [d for d in days if d >= NEW_FROM], "item_days": int(len(rows)),
                    "listed_item_days": int((rows["listed"] > 0).sum()), "goods": int(rows["item"].nunique())},
           "rule": rule_table(rows, ranges=ranges), "houses": by_house(rows)}
    fw = []
    for h in houses:
        daily = store.load_daily(h)
        if daily is not None and not daily.empty:
            fw.append(forward(daily, h, meta))
    rep["forward"] = forward_table(pd.concat(fw, ignore_index=True)) if fw else {}
    if house in houses:
        daily = store.load_daily(house)
        mdays = measured_days(daily)
        last = mdays[-1] if mdays else None
        end = (datetime.fromisoformat(last) + timedelta(days=1, hours=DAY_START)).replace(tzinfo=timezone.utc) if last else None
        newest_end = newest_hourly(Path(data), house)
        hourly = store.load_hourly(house, days=10, end=end) if end and newest_end else pd.DataFrame()
        # what the pipeline sees now: the last seven days of hourly rows, the open market day included
        newest = store.load_hourly(house, days=8, end=newest_end) if newest_end else pd.DataFrame()
        window = [d for d in mdays if last and d > str((pd.Timestamp(last) - pd.Timedelta(days=7)).date())]
        rep["one_count"] = one_count(hourly, daily, window)
        rep["one_figure"] = one_figure(hourly, daily, last) if last else None
        tracked = set()
        if not newest.empty:
            nv = analytics.market_view(newest, lookback_days=7, day_boundary_hour=DAY_START)
            tracked = set(nv.index[nv["data_quality"] != "thin"]) if not nv.empty else set()
        rep["one_more_day"] = one_more_day(daily, last, tracked) if last else None
        now = newest["ts"].max().to_pydatetime() if not newest.empty else end
        if now is not None:
            rep["guess_and_count"] = guess_and_count(house_view(newest if not newest.empty else None, daily, now), meta, bands)
            rep["now"] = str(now)
    return rep


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--data", default=os.environ.get("WOWGOLD_DATA"), help="the data directory (a copy of the data branch); "
                    "default: WOWGOLD_DATA")
    ap.add_argument("--houses", help="comma-separated house ids (default: every house with daily rows)")
    ap.add_argument("--house", type=int, default=114, help="the house whose hourly goods and view are read (default 114)")
    ap.add_argument("--no-ranges", action="store_true", help="skip the resampled ranges (fast)")
    ap.add_argument("--out", help="also write the numbers as JSON to this file (outside the repository)")
    a = ap.parse_args(argv)
    if not a.data:
        ap.error("give --data or set WOWGOLD_DATA")
    houses = [int(x) for x in a.houses.split(",")] if a.houses else None
    rep = run(Path(a.data), houses, a.house, ranges=not a.no_ranges)
    print_report(rep)
    if a.out:
        Path(a.out).write_text(json.dumps(rep, indent=1, default=str), encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
