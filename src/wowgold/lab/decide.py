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


def twin_decide(g: dict, book: Book, equity: float, parent_orders: list[dict], items: np.ndarray, groups: dict,
                f: DayFeatures, cache: dict, day: str, rng: np.random.Generator) -> list[dict]:
    """A Murloc twin's day: on the days its parent orders, as many orders (as its own free slots allow), on items
    drawn at random from the parent's own tradable set (group, price band, supply, not already held), with the
    parent's limits, sizes and exits. Twins copy timing and risk, never the choice of items: the honest null."""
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
    held = book.holding()
    if held:
        rows = np.array([r for r in rows if int(items[r]) not in held], dtype=int)
    if not len(rows):
        return []
    pick = rng.choice(len(rows), size=min(slots, len(rows)), replace=False)
    n0 = len(book.orders)
    for k, j in enumerate(pick):
        r = int(rows[int(j)])
        po = parent_orders[k]
        until = po.get("until")
        if fam == "arb":
            book.place(int(items[r]), float(src[r]) * (1 + g["prem"]), equity * g["size"], day, g, until=until, src=True)
            continue
        med = None
        if g.get("target") == "median":
            med = float(f.base(int(g.get("n", 7)))[r])
            med = None if math.isnan(med) else med
        book.place(int(items[r]), float(f.typ[r]) * (1 + g["prem"]), equity * g["size"], day, g, med=med, until=until)
    return book.orders[n0:]
