"""A better's book: orders, fills, exits, the AH cut, equity marked to market.

The rules (docs/LAB.md, "Market and fills"):
  * an order placed at the close of day t fills on a later day d (until it expires) when d's typical price is at or
    under its limit, at d's typical price (+3% on Auctionator scan days, whose prices are the lowest listings seen);
    it takes at most 10% of what's listed
  * a position bought on day d can sell from d+1: at its target when the day's typical price reaches it; at 97% of
    the typical price once its stop or its last day is hit (then it keeps selling until it's gone); at most a quarter
    of the day's sales (10% of listings when sales are unknown) per day
  * a listing that doesn't sell loses its deposit (15% of the vendor price); you only list when the market is within
    10% of your target or while selling out; every AH sale pays the 5% cut
  * the merchant floor: a vendor always pays the item's sell price, with no cut and no deposit, so a forced sale and
    the mark never go under it (an item bought under its vendor price is profit the moment it's bought)
  * a day without data for an item does nothing for it; a position with no data a week past its last day is
    written down to 85% of its last price (or the merchant floor)
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from datetime import date, timedelta

import numpy as np

CUT = 0.05
UNDERCUT = 0.97
SCAN_PREMIUM = 0.03
BUY_SHARE = 0.10
SELL_SHARE_SOLD = 0.25
SELL_SHARE_LISTED = 0.10
STALE_DAYS = 7
STALE_HAIRCUT = 0.85
MEDIAN_FAMILIES = ("dip", "drop", "laggard", "flood")


def add_days(day: str, n: int) -> str:
    return (date.fromisoformat(day) + timedelta(days=int(n))).isoformat()


def days_between(a: str, b: str) -> int:
    return (date.fromisoformat(b) - date.fromisoformat(a)).days


@dataclass
class Market:
    """One market day's bar for every panel item."""
    day: str
    typ: np.ndarray
    qty: np.ndarray
    sold: np.ndarray
    ff: np.ndarray            # typical price carried forward (for marking)
    dep: np.ndarray           # deposit lost per unit per unsold day (copper)
    row: dict                 # item id -> panel row
    scan: bool = False
    floor: np.ndarray | None = None   # vendor sell price per unit (copper, 0 = unknown)

    def floor_of(self, r: int | None) -> float:
        if r is None or self.floor is None:
            return 0.0
        f = float(self.floor[r])
        return 0.0 if math.isnan(f) else f

    def price(self, item: int) -> float:
        r = self.row.get(item)
        return float(self.typ[r]) if r is not None else math.nan

    def sell_cap(self, r: int) -> int:
        s, q = self.sold[r], self.qty[r]
        if not math.isnan(s) and s > 0:
            return max(1, int(SELL_SHARE_SOLD * s))
        if not math.isnan(q) and q > 0:
            return max(1, int(SELL_SHARE_LISTED * q))
        return 1


@dataclass
class Book:
    cash: float
    positions: list = field(default_factory=list)   # dicts: item, units, px, cost, buy, target, stop, until, sold, proceeds, closing
    orders: list = field(default_factory=list)      # dicts: item, limit, budget, placed, expires, tp, sl, hold, med, until
    stats: dict = field(default_factory=lambda: {"trades": 0, "wins": 0, "net": 0.0, "cost": 0.0, "dep": 0.0,
                                                 "best": None, "worst": None, "held_days": 0, "bought": 0})

    def holding(self) -> set[int]:
        return {int(p["item"]) for p in self.positions} | {int(o["item"]) for o in self.orders}

    def reserved(self) -> float:
        return float(sum(o["budget"] for o in self.orders))

    def open_count(self) -> int:
        return len(self.positions) + len(self.orders)

    # ------------------------------------------------------------------ the day
    def settle(self, m: Market, trades: list, who: dict) -> None:
        """Exits for positions held overnight, then fills for waiting orders (both at today's bar)."""
        self._exits(m, trades, who)
        self._fills(m)

    def _exits(self, m: Market, trades: list, who: dict) -> None:
        keep = []
        for p in self.positions:
            if p["buy"] >= m.day:          # bought today: can't sell until tomorrow
                keep.append(p)
                continue
            r = m.row.get(int(p["item"]))
            typ = m.typ[r] if r is not None else math.nan
            rem = int(p["units"]) - int(p["sold"])
            floor = m.floor_of(r)
            if math.isnan(typ):
                if p["until"] and days_between(p["until"], m.day) > STALE_DAYS:
                    last = m.ff[r] if r is not None and not math.isnan(m.ff[r]) else p["px"]
                    self._sell(p, rem, last * STALE_HAIRCUT, "stale", floor)
                    self._close(p, m.day, trades, who)
                    continue
                keep.append(p)
                continue
            cap = m.sell_cap(r)
            sold_now = 0
            if not p.get("closing"):
                if p["target"] and typ >= p["target"]:
                    sold_now = min(rem, cap)
                    self._sell(p, sold_now, p["target"], "target", floor)
                elif p["stop"] and typ <= p["stop"]:
                    p["closing"] = "stop"
                elif p["until"] and m.day >= p["until"]:
                    p["closing"] = "time"
                elif floor and float(p["px"]) < floor and typ * UNDERCUT * (1 - CUT) <= floor and p["target"]:
                    p["closing"] = "merchant"      # bought under what a vendor pays, and the AH still pays less: flip it
            if p.get("closing"):
                # a vendor takes any number of units at once; the AH takes what the day's buyers absorb
                n = rem if floor and typ * UNDERCUT * (1 - CUT) <= floor else min(rem, cap)
                sold_now = n
                self._sell(p, n, typ * UNDERCUT, p["closing"], floor)
            # a listing costs its deposit when it doesn't sell; you list when the market is near your price (or
            # while selling out), otherwise the stack waits in your bags for free
            unsold = rem - sold_now
            listed = bool(p.get("closing")) or (p["target"] and typ >= 0.9 * p["target"])
            if unsold > 0 and listed and p["target"] and p.get("closing") != "merchant":
                d = unsold * float(m.dep[r])
                if d > 0:
                    self.cash -= d
                    p["dep"] = p.get("dep", 0.0) + d
                    self.stats["dep"] += d
            if int(p["sold"]) >= int(p["units"]):
                self._close(p, m.day, trades, who)
            else:
                keep.append(p)
        self.positions = keep

    def _sell(self, p: dict, n: int, price: float, reason: str, floor: float = 0.0) -> None:
        """Sell n units on the AH at `price` (pays the cut), or to a merchant at the floor when that pays more."""
        if n <= 0:
            return
        each = float(price) * (1 - CUT)
        if floor and floor > each:
            each, reason = floor, ("merchant" if reason != "merchant" else reason)
        got = n * each
        self.cash += got
        p["sold"] = int(p["sold"]) + int(n)
        p["proceeds"] = float(p["proceeds"]) + got
        p["reason"] = reason

    def _close(self, p: dict, day: str, trades: list, who: dict) -> None:
        net = float(p["proceeds"]) - float(p["cost"]) - float(p.get("dep", 0.0))
        ret = net / float(p["cost"]) if p["cost"] else 0.0
        held = days_between(p["buy"], day)
        s = self.stats
        s["trades"] += 1
        s["wins"] += int(net > 0)
        s["net"] += net
        s["cost"] += float(p["cost"])
        s["held_days"] += held
        s["best"] = ret if s["best"] is None else max(s["best"], ret)
        s["worst"] = ret if s["worst"] is None else min(s["worst"], ret)
        trades.append({**who, "item": int(p["item"]), "buy": p["buy"], "sell": day, "units": int(p["units"]),
                       "px": round(float(p["px"]), 2), "out": round(float(p["proceeds"]) / max(1, int(p["units"])), 2),
                       "net": round(net, 1), "ret": round(ret, 4), "reason": p.get("reason", ""), "days": held})

    def _fills(self, m: Market) -> None:
        keep = []
        for o in self.orders:
            if m.day <= o["placed"]:
                keep.append(o)
                continue
            if m.day > o["expires"]:
                continue
            r = m.row.get(int(o["item"]))
            typ = m.typ[r] if r is not None else math.nan
            if math.isnan(typ) or typ <= 0:
                keep.append(o)
                continue
            price = typ * (1 + SCAN_PREMIUM) if m.scan else typ
            if price > o["limit"]:
                keep.append(o)
                continue
            q = m.qty[r]
            cap = max(1, int(BUY_SHARE * q)) if not math.isnan(q) else 1
            units = min(int(min(o["budget"], self.cash) // price), cap)
            if units < 1:
                continue
            cost = units * price
            self.cash -= cost
            self.positions.append(self._position(o, int(o["item"]), units, price, cost, m.day))
        self.orders = keep

    @staticmethod
    def _position(o: dict, item: int, units: int, price: float, cost: float, day: str) -> dict:
        tp, sl = float(o.get("tp") or 0), float(o.get("sl") or 0)
        if o.get("index"):
            target = 0.0
        elif o.get("med"):
            target = max(price * 1.02 / (1 - CUT), float(o["med"]))
        else:
            target = price * (1 + tp) / (1 - CUT)
        until = add_days(day, int(o["hold"])) if o.get("hold") else ""
        if o.get("until"):
            until = min(until, o["until"]) if until else o["until"]
            until = max(until, add_days(day, 1))
        return {"item": item, "units": units, "px": round(price, 2), "cost": round(cost, 2), "buy": day,
                "target": round(target, 2), "stop": round(price * (1 - sl), 2) if sl else 0.0, "until": until,
                "sold": 0, "proceeds": 0.0, "dep": 0.0, "closing": ""}

    def mark(self, m: Market) -> float:
        """Equity at the close: cash plus open positions at 97% of the carried-forward typical price after the cut,
        never under the merchant floor."""
        eq = self.cash
        for p in self.positions:
            r = m.row.get(int(p["item"]))
            px = m.ff[r] if r is not None and not math.isnan(m.ff[r]) else p["px"]
            each = max(float(px) * UNDERCUT * (1 - CUT), m.floor_of(r))
            eq += (int(p["units"]) - int(p["sold"])) * each
        return float(eq)

    def place(self, item: int, limit: float, budget: float, day: str, g: dict, med: float | None = None,
              until: str | None = None, index: bool = False) -> bool:
        """Queue a buy order; False when the cash isn't there."""
        free = self.cash - self.reserved()
        budget = min(budget, free)
        if budget < limit or limit <= 0:
            return False
        o = {"item": int(item), "limit": round(float(limit), 2), "budget": round(float(budget), 2), "placed": day,
             "expires": add_days(day, int(g.get("patience", 1))), "tp": g.get("tp", 0), "sl": g.get("sl", 0),
             "hold": g.get("hold", 0)}
        if med and g.get("target") == "median" and g.get("family") in MEDIAN_FAMILIES:
            o["med"] = round(float(med), 2)
        if until:
            o["until"] = until
        if index:
            o["index"] = 1
        self.orders.append(o)
        return True

    # ------------------------------------------------------------------ storage
    def to_rows(self, bid: int) -> list[dict]:
        return ([{"id": bid, "kind": "p", **p} for p in self.positions] +
                [{"id": bid, "kind": "o", **o} for o in self.orders])
