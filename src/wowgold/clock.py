"""The market clock: is now a time to buy, a time to sell, or neither? (owner, Dec 27, 2026: "wait to buy all of our
consumables and gear until the low trend times and sell all of the items we gather at the peak times ... I would like
an indicator of [whether] you are currently playing during a buy time or a sell time or a neutral time").

Measured from house 114's own hourly rows (the last four weeks), per kind of good:
  - each tracked good's price every hour (`mkt`: what the cheapest units cost) against its own 7-day centred median
    (log), so a steady slide (herb goods after the Dec 17 hotfix) or a climb does not read as an hour of the day;
  - the kind's pattern = an hour-of-day profile plus a day-of-week profile (Phoenix time), each the mean deviation
    over its goods weighted by the gold the good trades a day (`sold_sure` x price: a flask counts for more than a
    bread). Gear has no sales count (one item an auction), so its goods count equally, and only gear with three
    listings or more is read;
  - a cell of the week (168 hours) is LOW when the pattern puts it at least `threshold` under the good's week, HIGH
    when at least that over.
Every kind is checked out of sample before it shows: each complete week is left out in turn, the pattern is built from
the others, and the left-out week's prices are read at the LOW (buy) or HIGH (sell) hours against all its hours. A kind
shows only when its side came out right in all but one left-out week and by at least `min_gain` at the median;
otherwise it is "unknown" and the addon says so rather than guess (owner's word for this indicator: "if a pattern
doesn't hold for a group, say neutral or unknown"). Study and numbers: research/studies/2026-12-27-buy-sell-clock.md.
"""
from __future__ import annotations

import logging
from datetime import datetime, timedelta, timezone

import numpy as np
import pandas as pd

log = logging.getLogger(__name__)

# kind -> (label, side, test on the item's metadata). "buy": what he buys (a LOW hour is a buy time); "sell": what he
# gathers or makes and sells (a HIGH hour is a sell time). Herbs and leather are no longer his trades (he dropped
# Herbalism Dec 14 and Skinning Dec 23), so they are not read.
CONSUMABLE_SUBCLASSES = {"Potions", "Elixirs", "Flasks", "Food & Drink", "Scrolls", "Other", "Bandages"}
KINDS: dict[str, tuple[str, str]] = {
    "consumables": ("Consumables", "buy"),
    "gear": ("Gear", "buy"),
    "cloth": ("Cloth and Mooncloth", "sell"),
    "fish": ("Fish and meat", "sell"),
    "enchanting": ("Enchanting mats", "sell"),
}
WEEK = 168


def kind_of(meta: dict | None) -> str | None:
    m = meta or {}
    c, s = m.get("class"), m.get("subclass")
    if c == "Consumable" and s in CONSUMABLE_SUBCLASSES:
        return "consumables"
    if c in ("Armor", "Weapon"):
        return "gear"
    if c == "Trade Goods":
        return {"Cloth": "cloth", "Cooking": "fish", "Enchanting": "enchanting"}.get(s)
    return None


def deviations(hourly: pd.DataFrame, meta: dict[int, dict], tz_hours: int = -7, min_rows: int = 200,
               min_sold_day: float = 5.0, min_listings: float = 5.0, min_gear_listings: float = 3.0) -> pd.DataFrame:
    """Per good and snapshot: `dv`, log price against the good's 7-day centred median; with its kind, its weight
    (gold a day; 1 for gear), its local hour, weekday and ISO week. Goods too thin to read are left out."""
    cols = ["item", "ts", "dv", "kind", "w", "hr", "dow", "wk"]
    if hourly is None or hourly.empty:
        return pd.DataFrame(columns=cols)
    h = hourly[[c for c in ("ts", "item", "n", "min", "mkt", "sold_sure", "gap_h") if c in hourly]].copy()
    h["kind"] = [kind_of(meta.get(int(i))) for i in h["item"]]
    h = h[h["kind"].notna()]
    for c in ("n", "min", "mkt", "sold_sure", "gap_h"):
        if c in h:
            h[c] = pd.to_numeric(h[c], errors="coerce")
    h = h[(h["mkt"] > 0) & (h["min"] > 0)]
    if h.empty:
        return pd.DataFrame(columns=cols)
    ok = (h["gap_h"] > 0) & (h["sold_sure"] >= 0) if "sold_sure" in h else pd.Series(False, index=h.index)
    g = h.assign(ss=h["sold_sure"].where(ok), hrs=h["gap_h"].where(ok)).groupby("item")
    st = pd.DataFrame({"rows": g.size(), "n": g["n"].median(), "kind": g["kind"].first(),
                       "sold_day": g["ss"].sum() / g["hrs"].sum().replace(0, np.nan) * 24, "px": g["min"].median()})
    st["sold_day"] = st["sold_day"].fillna(0)
    gear = st["kind"] == "gear"
    keep = (st["rows"] >= min_rows) & np.where(gear, st["n"] >= min_gear_listings,
                                               (st["n"] >= min_listings) & (st["sold_day"] >= min_sold_day))
    st = st[keep]
    st["w"] = np.where(st["kind"] == "gear", 1.0, st["sold_day"] * st["px"] / 1e4)
    h = h[h["item"].isin(st.index)].sort_values(["item", "ts"])
    out = []
    for item, x in h.groupby("item", sort=False):
        s = pd.Series(np.log(x["mkt"].astype(float).values), index=pd.DatetimeIndex(x["ts"]))
        ref = s.rolling("169h", center=True, min_periods=min(100, len(s))).median()
        out.append(pd.DataFrame({"item": item, "ts": s.index, "dv": s.values - ref.values}))
    if not out:
        return pd.DataFrame(columns=cols)
    d = pd.concat(out, ignore_index=True).dropna(subset=["dv"])
    d["kind"] = d["item"].map(st["kind"])
    d["w"] = d["item"].map(st["w"])
    local = d["ts"].dt.tz_convert(timezone(timedelta(hours=tz_hours)))
    d["hr"], d["dow"] = local.dt.hour, local.dt.dayofweek
    iso = local.dt.isocalendar()
    d["wk"] = (iso["year"].astype(int) * 100 + iso["week"].astype(int)).values
    return d[cols]


def _profile(d: pd.DataFrame, by: str) -> pd.Series:
    """The weighted mean deviation of a kind's goods by `by` (each good's own mean first), centred on zero."""
    p = d.groupby(["item", by])["dv"].mean().unstack()
    w = d.groupby("item")["w"].first().reindex(p.index).fillna(0) + 1e-9
    v = p.mul(w, axis=0).sum() / p.notna().mul(w, axis=0).sum()
    v = v.reindex(range(24 if by == "hr" else 7))
    return (v - v.mean()).fillna(0.0)


def week_scores(d: pd.DataFrame) -> np.ndarray:
    """168 local hours of the week (Monday 0:00 first): hour-of-day profile + day-of-week profile."""
    hp, dp = _profile(d, "hr"), _profile(d, "dow")
    return np.array([dp[i // 24] + hp[i % 24] for i in range(WEEK)])


def holdout(d: pd.DataFrame, threshold: float) -> list[dict]:
    """Each complete week left out in turn: the LOW and HIGH hours from the other weeks, read on the left-out week as
    the weighted mean of each good's deviation at those hours minus its deviation over all the week's hours."""
    res = []
    hours = d.groupby("wk")["ts"].agg(lambda s: s.dt.floor("h").nunique())
    for wk in [w for w, n in hours.items() if n >= 120]:          # a week with at least 120 of its 168 hours read
        tr, te = d[d["wk"] != wk], d[d["wk"] == wk].copy()
        if tr["wk"].nunique() < 2:
            continue
        sc = week_scores(tr)
        te["s"] = sc[te["dow"] * 24 + te["hr"]]
        base = te.groupby("item")["dv"].mean()
        w = te.groupby("item")["w"].first()
        r = {"week": int(wk)}
        for side, mask in (("low", te["s"] <= -threshold), ("high", te["s"] >= threshold)):
            m = te[mask].groupby("item")["dv"].mean()
            if m.empty:
                r[side] = None
                continue
            diff = (m - base.reindex(m.index))
            ww = w.reindex(m.index)
            r[side] = round(float((diff * ww).sum() / ww.sum()), 4)
        res.append(r)
    return res


def build(hourly: pd.DataFrame, meta: dict[int, dict], now: datetime, tz_hours: int = -7, threshold: float = 0.02,
          min_gain: float = 0.01) -> dict:
    """The clock for the addon and the screens: per kind, 168 scores (tenths of a percent) by UTC hour of the week
    (Monday 00:00 UTC first), its side, whether it passed the held-out weeks, and what they showed."""
    d = deviations(hourly, meta, tz_hours)
    kinds = []
    for key, (label, side) in KINDS.items():
        x = d[d["kind"] == key]
        entry = {"k": key, "n": label, "side": side, "goods": int(x["item"].nunique()), "ok": False}
        if x["wk"].nunique() >= 3 and entry["goods"] >= 3:
            sc = week_scores(x)
            ho = holdout(x, threshold)
            pick = "low" if side == "buy" else "high"
            vals = [h[pick] for h in ho if h.get(pick) is not None]
            right = [v for v in vals if (v < 0 if side == "buy" else v > 0)]
            med = float(np.median(vals)) if vals else 0.0
            entry["ok"] = bool(len(vals) >= 2 and len(right) >= len(vals) - 1 and abs(med) >= min_gain
                               and (med < 0 if side == "buy" else med > 0))
            entry["held"] = f"{len(right)} of {len(vals)}"
            entry["gain"] = round(med, 4)
            entry["weeks"] = ho
            # local hour of the week -> UTC hour of the week: local = UTC + tz_hours
            utc = np.empty(WEEK)
            for i in range(WEEK):
                utc[(i - tz_hours) % WEEK] = sc[i]
            entry["s"] = [int(round(v * 1000)) for v in utc]
            entry["hours"] = [round(float(v), 4) for v in _profile(x, "hr")]
            entry["days"] = [round(float(v), 4) for v in _profile(x, "dow")]
        kinds.append(entry)
    since = d["ts"].min() if not d.empty else None
    return {"asof": now.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%MZ"),
            "since": since.strftime("%Y-%m-%dT%H:%MZ") if since is not None else None,
            "tz": tz_hours, "t": int(round(threshold * 1000)), "kinds": kinds}


def refresh(store, settings, meta: dict[int, dict], now: datetime, house: int | None = None) -> dict | None:
    """The stored clock (learn/clock/<house>.json), rebuilt from the last `clock.days` days of hourly rows when it is a
    day old or missing. Returns it (None when there is nothing to read)."""
    house = house or settings.primary_house
    rel = f"learn/clock/{house}.json"
    old = store.read_json(rel, None)
    if old and old.get("asof"):
        try:
            at = datetime.strptime(old["asof"], "%Y-%m-%dT%H:%MZ").replace(tzinfo=timezone.utc)
            if now - at < timedelta(hours=float(settings.get("market_clock.rebuild_hours", 20))):
                return old
        except ValueError:
            pass
    hourly = store.load_hourly(house, days=int(settings.get("market_clock.days", 28)), end=now,
                               columns=["n", "min", "mkt", "sold_sure", "gap_h"])
    if hourly is None or hourly.empty:
        return old
    out = build(hourly, meta, now, tz_hours=int(settings.get("market_clock.tz_hours", -7)),
                threshold=float(settings.get("market_clock.threshold", 0.02)), min_gain=float(settings.get("market_clock.min_gain", 0.01)))
    store.write_json(rel, out)
    return out


def addon_clock(clock: dict | None) -> dict | None:
    """The addon's short form: {t threshold, k: [{k, n, side, s: 168 scores}]} with only the kinds that passed;
    the kinds that did not are named in `u` so the addon can say "unknown" for them."""
    if not clock or not clock.get("kinds"):
        return None
    ok = [{"k": k["k"], "n": k["n"], "side": k["side"], "s": k["s"], "g": int(round(abs(k.get("gain", 0)) * 1000))}
          for k in clock["kinds"] if k.get("ok") and k.get("s")]
    return {"t": int(clock.get("t", 20)), "asof": clock.get("asof"), "k": ok,
            "u": [k["n"] for k in clock["kinds"] if not k.get("ok")]}


def describe(clock: dict | None) -> list[str]:
    """Plain lines for `wowgold clock`: per kind, the held-out result and its cheapest and dearest hours and days."""
    if not clock:
        return ["No market clock yet: it needs three weeks of hourly rows."]
    days = "Mon Tue Wed Thu Fri Sat Sun".split()
    lines = [f"Market clock as of {clock.get('asof')} (rows since {clock.get('since')}); a cell is low or high at "
             f"{clock.get('t', 20) / 10:.1f}% from the good's week."]

    def hr(h):
        return f"{(h % 12) or 12} {'am' if h < 12 else 'pm'}"

    for k in clock["kinds"]:
        if "hours" not in k:
            lines.append(f"- {k['n']} ({k['side']}): too little data ({k['goods']} goods).")
            continue
        hp, dp = np.array(k["hours"]), np.array(k["days"])
        lo, hi = np.argsort(hp)[:4], np.argsort(hp)[-4:][::-1]
        lines.append(f"- {k['n']} ({k['side']} side, {k['goods']} goods): {'SHOWN' if k['ok'] else 'unknown (not shown)'};"
                     f" held-out weeks right {k.get('held')}, median {k.get('gain', 0) * 100:+.1f}%")
        lines.append(f"    cheapest hours {', '.join(hr(int(h)) for h in sorted(lo))}; dearest {', '.join(hr(int(h)) for h in sorted(hi))}"
                     f" (range {hp.min() * 100:+.1f}% to {hp.max() * 100:+.1f}%)")
        lines.append("    days " + " ".join(f"{days[i]} {dp[i] * 100:+.1f}%" for i in range(7)))
    return lines
