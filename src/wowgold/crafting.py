"""Recipe graph: craft cost (buy vs make, recursive), margins, and cooldown values."""

from __future__ import annotations

import math
from typing import Iterable

import pandas as pd

MAX_DEPTH = 3


class PriceBook:
    """Prices used for crafting decisions (copper)."""

    def __init__(self, view: pd.DataFrame, meta: dict[int, dict], vendor_ids: Iterable[int] = (),
                 vendor_prices: dict | None = None):
        self.mkt = view["mkt"].to_dict() if not view.empty else {}
        self.minp = view["min"].to_dict() if not view.empty else {}
        sold = {}
        if not view.empty and "sold_day_lo" in view:
            for i, r in view.iterrows():
                v = r.get("sold_day_lo")
                if v is None or pd.isna(v):  # Auctionator backfill: no sales seen, assume ~30% of listings turn over
                    v = 0.3 * float(r.get("qty_med") or r.get("qty") or 0)
                sold[i] = float(v)
        self.sold_day = sold
        self.meta = meta
        self.vendor = {int(i) for i in vendor_ids}
        self.vendor_prices = {int(k): float(v) for k, v in (vendor_prices or {}).items()}

    def buy_price(self, item: int) -> float | None:
        ah = self.mkt.get(item)
        vend = self.vendor_prices.get(item)
        if vend is None and item in self.vendor:
            vend = (self.meta.get(item) or {}).get("buy")
        options = [p for p in (ah, vend) if p]
        return float(min(options)) if options else None

    def sell_price(self, item: int) -> float | None:
        p = self.mkt.get(item)
        return float(p) if p else None


def index_recipes(recipes: list[dict]) -> dict[int, list[dict]]:
    by_product: dict[int, list[dict]] = {}
    for r in recipes:
        if r.get("crafted_item"):
            by_product.setdefault(int(r["crafted_item"]), []).append(r)
    return by_product


def unit_cost(item: int, book: PriceBook, by_product: dict[int, list[dict]], depth: int = 0, seen: frozenset = frozenset()) -> tuple[float | None, str]:
    """Cheapest way to get one unit: buy it, or craft it from reagents (recursive)."""
    buy = book.buy_price(item)
    best, how = buy, "buy" if buy is not None else "none"
    if depth < MAX_DEPTH and item in by_product and item not in seen:
        for r in by_product[item]:
            c = recipe_cost(r, book, by_product, depth + 1, seen | {item})
            if c is None:
                continue
            per = c / max(1, float(r.get("crafted_qty") or 1))
            if best is None or per < best:
                best, how = per, f"craft:{r['id']}"
    return best, how


def recipe_cost(r: dict, book: PriceBook, by_product: dict[int, list[dict]], depth: int = 0, seen: frozenset = frozenset()) -> float | None:
    total = 0.0
    for rid, qty in r.get("reagents", []):
        c, _ = unit_cost(int(rid), book, by_product, depth, seen)
        if c is None:
            return None
        total += c * qty
    return total


def margins(recipes: list[dict], book: PriceBook, cut: float = 0.05, names: dict[int, str] | None = None) -> pd.DataFrame:
    by_product = index_recipes(recipes)
    rows = []
    for r in recipes:
        prod = r.get("crafted_item")
        if not prod:
            continue
        prod = int(prod)
        sell = book.sell_price(prod)
        if sell is None:
            continue
        cost = recipe_cost(r, book, by_product)
        if cost is None or cost <= 0:
            continue
        qty = float(r.get("crafted_qty") or 1)
        net = sell * (1 - cut) * qty
        profit = net - cost
        sold = float(book.sold_day.get(prod, 0) or 0)
        rows.append({
            "recipe_id": r["id"], "recipe": r.get("name"), "profession": r.get("profession"),
            "product": prod, "product_name": (names or {}).get(prod) or r.get("crafted_name"),
            "qty": qty, "cost": round(cost), "sell": round(sell), "profit": round(profit),
            "margin": profit / cost if cost else None, "sold_day": round(sold, 1),
            "profit_day_cap": round(profit * min(sold, 20)) if profit > 0 else 0,
            "cooldown": is_cooldown_recipe(r), "source": r.get("source") or "blizzard", "skill": r.get("skill"),
        })
    df = pd.DataFrame(rows)
    if df.empty:
        return df
    return df.sort_values("profit_day_cap", ascending=False).reset_index(drop=True)


def is_cooldown_recipe(r: dict) -> bool:
    n = (r.get("name") or "").lower()
    return n.startswith("transmute") or n in {"mooncloth", "cured rugged hide", "refined deeprock salt"} or "cooldown" in n


def cooldown_table(m: pd.DataFrame) -> pd.DataFrame:
    if m is None or m.empty:
        return pd.DataFrame()
    cd = m[m["cooldown"]].copy()
    if cd.empty:
        return cd
    cd["value_per_use"] = cd["profit"]
    return cd.sort_values("value_per_use", ascending=False)


def reagent_uses(recipes: list[dict]) -> dict[int, list[int]]:
    """reagent item -> crafted items that use it (for derived demand tags)."""
    uses: dict[int, set[int]] = {}
    for r in recipes:
        prod = r.get("crafted_item")
        if not prod:
            continue
        for rid, _ in r.get("reagents", []):
            uses.setdefault(int(rid), set()).add(int(prod))
    return {k: sorted(v) for k, v in uses.items()}
