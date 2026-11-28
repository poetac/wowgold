"""What a challenger orders at the close of a market day (shared by the live arena and the trials).

The same genome makes the same decisions on the same data whether it trades the live primary house or a replay of
another house or another period: that's what makes the trials' evidence comparable with the live record.
"""

from __future__ import annotations

import math
from typing import Callable

import numpy as np

from . import genome as G
from .engine import Book, add_days, days_between
from .signals import DayFeatures, family_score


def base_mask(g: dict, groups: dict, f: DayFeatures, cache: dict) -> np.ndarray:
    k = ("mask", g.get("group", "all"), g.get("pmin", 0), g.get("pmax", 0), g.get("minq", 0))
    if k not in cache:
        m = groups.get(g.get("group", "all"), groups["all"]) & f.eligible
        if g.get("pmin"):
            m = m & (f.typ0 >= g["pmin"])
        if g.get("pmax"):
            m = m & (f.typ0 < g["pmax"])
        if g.get("minq"):
            m = m & (f.qty0 >= g["minq"])
        cache[k] = m
    return cache[k]


def score(g: dict, groups: dict, f: DayFeatures, cache: dict) -> np.ndarray:
    fam = g["family"]
    params = tuple((p, g[p]) for p in sorted(G.FAMILIES.get(fam, {})))
    grp = g.get("group", "all") if fam in ("laggard", "leader") else ""
    k = ("score", fam, params, grp)
    if k not in cache:
        cache[k] = family_score(g, f, groups.get(g.get("group", "all"), groups["all"]))
    return cache[k]


def decide(g: dict, born: str, book: Book, equity: float, items: np.ndarray, groups: dict, f: DayFeatures,
           cache: dict, day: str, rng_fn: Callable[[], np.random.Generator]) -> list[dict]:
    """Place today's orders for one strategy, murloc or hoard. Returns the orders placed."""
    fam = g["family"]
    if days_between(born, day) % max(1, int(g.get("every", 1))):
        return []
    mask = base_mask(g, groups, f, cache)
    b = book
    if fam == "index":
        if b.stats.get("bought"):
            return []
        rows = np.where(mask)[0]
        if len(rows) < 5:
            return []
        rows = rows[np.argsort(-f.listed_value()[rows], kind="stable")][: int(g.get("maxpos", 20))]
        each = equity / len(rows)
        n0 = len(b.orders)
        for r in rows:
            b.place(int(items[r]), f.typ[r] * (1 + g["prem"]), each, day, g, index=True)
        b.stats["bought"] = 1
        return b.orders[n0:]
    slots = min(int(g["maxnew"]), int(g["maxpos"]) - b.open_count())
    if slots <= 0:
        return []
    if not f.regime(g.get("regime", "any")):
        return []
    rng = None
    if fam == "random":
        rng = rng_fn()
        if rng.random() > float(g.get("p", 1)):
            return []
        rows = np.where(mask)[0]
        sc = None
    else:
        sc = score(g, groups, f, cache)
        rows = np.where(mask & ~np.isnan(sc))[0]
    if not len(rows):
        return []
    held = b.holding()
    if held:
        rows = np.array([r for r in rows if int(items[r]) not in held], dtype=int)
        if not len(rows):
            return []
    pick = g.get("pick", "strong")
    if pick == "busy":
        rows = rows[np.argsort(-f.listed_value()[rows], kind="stable")]
    elif pick == "cheap":
        rows = rows[np.argsort(f.typ[rows], kind="stable")]
    elif pick == "random" or sc is None:
        rng = rng or rng_fn()
        rows = rows[rng.permutation(len(rows))]
    else:
        rows = rows[np.argsort(-sc[rows], kind="stable")]
    src_typ = f.src_typ() if fam == "arb" else None
    n0 = len(b.orders)
    for r in rows[: slots * 3]:
        if len(b.orders) - n0 >= slots:
            break
        typ = float(f.typ[r])
        until = None
        if fam == "event":
            ev = float(f.event_days()[r])
            k = int(math.floor(ev - g["x"]))
            if k < 1:
                continue
            until = add_days(day, k)
        elif fam == "weekday":
            until = add_days(day, (g["ws"] - g["wb"]) % 7 or 7)
        elif fam == "reset":
            until = add_days(day, (g["sd"] - g["bd"]) % 7 or 7)
        elif fam in ("forecast", "ridge"):
            until = add_days(day, int(g["h"]))
        med = None
        if g.get("target") == "median":
            med = float(f.base(int(g.get("n", 7)))[r])
            med = None if math.isnan(med) else med
        if fam == "arb":
            if src_typ is None or math.isnan(float(src_typ[r])):
                continue
            # buy on the source house; the target is set from the price paid there
            b.place(int(items[r]), float(src_typ[r]) * (1 + g["prem"]), equity * g["size"], day, g, until=until, src=True)
            continue
        b.place(int(items[r]), typ * (1 + g["prem"]), equity * g["size"], day, g, med=med, until=until)
    return b.orders[n0:]


MATCH_K = 8


FLOOR_FAR = 3.0     # log(price / vendor price) at or past which a merchant floor no longer matters (20x)


def _match_space(f: DayFeatures, cache: dict) -> np.ndarray:
    """items x 5: standardized log price, log measured sales (recent median), log supply near the lowest price, the
    distance to the merchant floor (log of price over what a vendor pays, capped at FLOOR_FAR; items without a known
    vendor price count as far) and the log of the recent wobble (7-day deviation of daily changes): the
    characteristics that decide how a position fills, marks and exits. A twin shares what any look-alike would
    share, so structural edges (a floor under the price, a wide swing) cancel out of the paired score and only the
    choice among comparable items is left."""
    k = ("match",)
    if k not in cache:
        sm = f.smed(7)
        price = np.clip(f.typ0, 1, None)
        fl = np.nan_to_num(f.floor)
        to_floor = np.where(fl > 0, np.clip(np.log(price / np.where(fl > 0, fl, 1.0)), -1.0, FLOOR_FAR), FLOOR_FAR)
        lv = np.log(f.vol(7))
        el = f.eligible
        ok = el & np.isfinite(lv)
        lv = np.where(np.isfinite(lv), lv, float(np.median(lv[ok])) if ok.any() else 0.0)
        cols = [np.log(price),
                np.log1p(np.where(np.isnan(sm), 0.0, sm)),
                np.log1p(np.nan_to_num(f.depth)),
                to_floor,
                lv]
        X = np.vstack(cols).T
        if el.sum() >= 5:
            mu = X[el].mean(axis=0)
            sd = X[el].std(axis=0)
            sd[sd <= 1e-9] = 1.0
            X = (X - mu) / sd
        cache[k] = X
    return cache[k]


def twin_decide(g: dict, book: Book, equity: float, parent_orders: list[dict], items: np.ndarray, groups: dict,
                f: DayFeatures, cache: dict, day: str, rng: np.random.Generator) -> list[dict]:
    """A Murloc twin's day: on the days its parent orders, as many orders (as its own free slots allow), each on an
    item drawn at random from the MATCH_K items of the parent's tradable set (group, price band, supply, not held, not
    the parent's own picks) most like the parent's pick in price, sales and supply, with the parent's limits, sizes
    and exits. Twins copy timing, risk and the kind of item, never the choice among comparable items: the honest null."""
    n = len(parent_orders)
    if n <= 0:
        return []
    slots = min(n, int(g.get("maxpos", n)) - book.open_count())
    if slots <= 0:
        return []
    fam = g["family"]
    rows = np.where(base_mask(g, groups, f, cache))[0]
    src = f.src_typ() if fam == "arb" else None
    if fam == "arb":
        if src is None:
            return []
        rows = rows[~np.isnan(src[rows])]
    held = book.holding() | {int(o["item"]) for o in parent_orders}
    if held:
        rows = np.array([r for r in rows if int(items[r]) not in held], dtype=int)
    if not len(rows):
        return []
    X = _match_space(f, cache)
    n0 = len(book.orders)
    taken: set[int] = set()
    for k in range(slots):
        po = parent_orders[k]
        pr = int(np.searchsorted(items, int(po["item"])))
        free = np.array([r for r in rows if int(r) not in taken], dtype=int)
        if not len(free):
            break
        same = pr < len(items) and int(items[pr]) == int(po["item"])
        # the same money at risk: no more than what the parent's order can fill (its budget, or a tenth of the supply
        # near the lowest price of its item), so twins never trade more, or less, than the parent could
        budget = equity * g["size"]
        if same:
            lim = float(po["limit"])
            sup = f.depth[pr] if not math.isnan(f.depth[pr]) else f.qty[pr]
            cap = max(1, int(0.10 * sup)) if not math.isnan(sup) else 1
            budget = min(budget, float(po["budget"]), min(float(po["budget"]) // max(lim, 1e-9), cap) * lim)
            pool = free
            if fam != "arb":
                # ...and only look-alikes that can take that money: a tenth of their own supply near the lowest price,
                # at their own limit, covers it. A thinner twin holds less than its parent and pays fewer fees (a
                # placebo with less at risk). With fewer than MATCH_K such items, every look-alike, as before.
                # (Arbitrage buys on the other house: its supply there decides, so it keeps every look-alike.)
                sq = f.depth[free]
                sq = np.where(np.isnan(sq), f.qty[free], sq)
                room = np.maximum(1.0, np.floor(0.10 * np.nan_to_num(sq))) * f.typ0[free] * (1 + g["prem"])
                able = free[room >= budget]
                if len(able) >= MATCH_K:
                    pool = able
            dist = np.sum((X[pool] - X[pr]) ** 2, axis=1)
            near = pool[np.argsort(dist, kind="stable")[:MATCH_K]]
        else:
            near = free
        r = int(near[int(rng.integers(len(near)))])
        taken.add(r)
        until = po.get("until")
        if fam == "arb":
            book.place(int(items[r]), float(src[r]) * (1 + g["prem"]), budget, day, g, until=until, src=True)
            continue
        # the parent's exit as a share of its price: a "back at the median" target sits far above the price of the
        # item the parent picked (it fell) and next to the price of a look-alike that didn't, so a twin recomputing
        # its own median would list at once and every day (deposits) and sell sooner (cuts): a fake edge for the
        # parent. The twin gets the same target relative to its own price.
        med = None
        if po.get("med") and float(po.get("limit") or 0) > 0:
            med = float(f.typ[r]) * float(po["med"]) * (1 + g["prem"]) / float(po["limit"])
        book.place(int(items[r]), float(f.typ[r]) * (1 + g["prem"]), budget, day, g, med=med, until=until)
    return book.orders[n0:]
