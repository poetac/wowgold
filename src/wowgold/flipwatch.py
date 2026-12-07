"""Merchant-flip watch list: the items that keep getting listed under what a merchant pays.

Every hourly snapshot of the primary house is checked for listings under a trusted merchant price
(snapshot.merchant_flips, called by collect.write_flips). `learn/flips/<house>/<YYYY-MM>.csv` keeps each flip seen
(derived data, kept for good): the snapshot time, the item, the units and listings under the price, the cheapest,
the merchant price and the profit on all of them. A snapshot with no flips leaves one row with item 0, so the
history also says how many times we looked.

The watch list ranks items by gold per look: how often the item was under the floor, times its usual profit. The
addon searches the whole list in Auctionator with one click, each item with the most worth paying, so only flips show
(owner, Nov 28: "only scan items that get frequently listed under value"; an experiment that starts at 1s a flip).

Flips bought in game are tagged by the addon (a "buy" event with flip = true) and sold with its "Sell flips" button
("flip_sold" events); `results` adds them up so the experiment can be judged.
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


def watch_list(store, house: int, now: datetime, min_profit: int = 100, days: float = 14, limit: int = 40) -> list[dict]:
    """Items worth searching: under the merchant floor at least once in the window with at least `min_profit` on
    the table, ranked by gold per look (share of looks it was there x its median profit), then by how recently."""
    h = load(store, house, now, days)
    if h.empty:
        return []
    looks = int(h["ts"].nunique())
    f = h[h["item"] > 0]
    if f.empty or looks == 0:
        return []
    g = f.groupby("item").agg(name=("name", "last"), vendor=("vendor", "last"), seen=("ts", "nunique"),
                              profit=("profit", "median"), best=("profit", "max"), cheapest=("cheapest", "median"),
                              units=("units", "median"), last=("ts", "max"))
    g = g[g["best"] >= min_profit]
    if g.empty:
        return []
    g["rate"] = g["seen"] / looks
    g["per_look"] = g["rate"] * g["profit"]
    g = g.sort_values(["per_look", "last"], ascending=[False, False]).head(limit)
    return [{"item": int(i), "name": str(r["name"]), "vendor": int(r["vendor"]), "seen": int(r["seen"]), "looks": looks,
             "rate": round(float(r["rate"]), 4), "profit": int(r["profit"]), "best": int(r["best"]),
             "cheapest": int(r["cheapest"]), "units": int(r["units"]), "last": str(r["last"]),
             "per_look": round(float(r["per_look"]), 1)} for i, r in g.iterrows()]


def recheck(items: list[dict], meta: dict[int, dict], confirmed: set[int]) -> list[dict]:
    """The watch list at today's merchant prices: an item that a merchant now pays less for than the price that put
    it on the list is dropped (his client gave a lower one, as for Dec 7's camping reagents), and each of the rest
    says whether his own client gave its price (`confirmed`, metadata.client_priced)."""
    out = []
    for w in items or []:
        m = meta.get(int(w["item"])) or {}
        if m.get("sell") is not None and int(m["sell"]) < int(w["vendor"]):
            continue
        out.append(dict(w, confirmed=int(w["item"]) in confirmed))
    return out


def results(events: pd.DataFrame | None) -> dict:
    """The experiment so far, from the addon's events: flips bought (units, cost), sold to a merchant (units, what
    the merchant paid, what those units had cost) and the profit, overall and per item."""
    out = {"bought": 0, "cost": 0, "sold": 0, "paid": 0, "profit": 0, "items": [], "since": None}
    if events is None or events.empty or "e" not in events:
        return out
    ev = events
    flag = ev["flip"] if "flip" in ev else pd.Series(False, index=ev.index)
    buys = ev[(ev["e"] == "buy") & (flag.fillna(False).astype(bool))]
    sold = ev[ev["e"] == "flip_sold"]
    if buys.empty and sold.empty:
        return out

    def num(df, c):
        return pd.to_numeric(df[c], errors="coerce").fillna(0) if c in df else pd.Series(0.0, index=df.index)

    per: dict[int, dict] = {}

    def row(item) -> dict:
        return per.setdefault(int(item), {"item": int(item), "bought": 0, "cost": 0, "sold": 0, "paid": 0, "profit": 0})

    bq, bt, bu = num(buys, "qty"), num(buys, "total"), num(buys, "unit")
    for item, q, total, unit in zip(buys["item"], bq, bt, bu):
        p = row(item)
        p["bought"] += int(q)
        p["cost"] += int(total or unit * q)
    sq, sv, sc = num(sold, "qty"), num(sold, "vendor"), num(sold, "cost")
    for item, q, vendor, cost in zip(sold["item"], sq, sv, sc):
        p = row(item)
        p["sold"] += int(q)
        p["paid"] += int(vendor * q)
        p["profit"] += int(vendor * q - cost)
    items = sorted(per.values(), key=lambda p: -p["profit"])
    for k in ("bought", "cost", "sold", "paid", "profit"):
        out[k] = int(sum(p[k] for p in items))
    out["items"] = items[:20]
    t = pd.to_numeric(pd.concat([buys["t"], sold["t"]]), errors="coerce").dropna()
    if not t.empty:
        out["since"] = datetime.fromtimestamp(float(t.min()), tz=timezone.utc).strftime("%Y-%m-%d")
    return out
