"""Recipe graph: craft cost (buy vs make, recursive), margins, and cooldown values."""

from __future__ import annotations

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


def make_cost(item: int, book: PriceBook, by_product: dict[int, list[dict]], names: dict[int, str] | None = None) -> dict | None:
    """What one unit costs to make at today's reagent prices: {cost, recipe, profession, skill, makes, reagents,
    cooldown}, or None when nothing makes it or a reagent has no price. The cheapest recipe wins, and Forever's own
    recipes (Blizzard's API) are taken before Classic's dataset, which Forever changed in places. A wager on a
    crafted item is a wager against everyone who can make it: 500 Thorium Shells were bought at 46c for a card that
    aimed at 88c while two Thorium Bars and a Dense Blasting Powder made 200 of them for about 27c each."""
    rs = by_product.get(int(item)) or []
    own = [r for r in rs if (r.get("source") or "blizzard") != "wow-classic-items"]
    best = None
    for r in own or rs:
        c = recipe_cost(r, book, by_product, 1, frozenset({int(item)}))
        if c is None or c <= 0:
            continue
        per = c / max(1.0, float(r.get("crafted_qty") or 1))
        if best is None or per < best[0]:
            best = (per, r)
    if best is None:
        return None
    per, r = best
    parts = [f"{int(q) if float(q).is_integer() else q} {(names or {}).get(int(i)) or f'item {int(i)}'}" for i, q in r.get("reagents", [])]
    return {"cost": int(round(per)), "recipe": r.get("name"), "profession": r.get("profession"), "skill": r.get("skill"),
            "makes": int(float(r.get("crafted_qty") or 1)), "reagents": ", ".join(parts), "cooldown": is_cooldown_recipe(r)}


def make_words(m: dict | None, fmt, target: float | None = None) -> str:
    """One sentence for a card or a wager: what it costs to make, from what, and how far the target sits above it."""
    if not m or not m.get("cost"):
        return ""
    how = f"{m['reagents']} make {m['makes']}" if m.get("makes", 1) > 1 else str(m.get("reagents") or "")
    who = ", ".join(x for x in (str(m.get("profession") or ""), how) if x)
    out = f"Costs about {fmt(m['cost'])} to make" + (f" ({who})" if who else "") + "."
    if m.get("cooldown"):
        return out + " The recipe has a cooldown, so more can't be made at will."
    if target and target >= 1.5 * m["cost"]:
        out += f" The target is {target / m['cost']:.1f}x that."
    return out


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
        cd_h = cooldown_hours(r)
        per_day = min(sold, 20) if cd_h is None else min(sold, 20, 24 / cd_h)  # a cooldown caps how many you make
        rows.append({
            "recipe_id": r["id"], "recipe": r.get("name"), "profession": r.get("profession"),
            "product": prod, "product_name": (names or {}).get(prod) or r.get("crafted_name"),
            "qty": qty, "cost": round(cost), "sell": round(sell), "profit": round(profit),
            "margin": profit / cost if cost else None, "sold_day": round(sold, 1),
            "profit_day_cap": round(profit * per_day) if profit > 0 else 0,
            "cooldown": cd_h is not None, "cooldown_h": cd_h, "source": r.get("source") or "blizzard", "skill": r.get("skill"),
        })
    df = pd.DataFrame(rows)
    if df.empty:
        return df
    # Most recipes come twice: Blizzard's API has no skill number, the Classic dataset has one, and when their reagents
    # agree the two copies tie on every figure. Ties keep one order, the copy that names its skill first. The default
    # sort let either copy lead depending on every other recipe's figures, and a list that keeps one row per recipe
    # (farming.craft_list) then said "Tailoring 150" or nothing, or lost the recipe from "next", which needs the skill:
    # when the sales of 6,400 goods were filled in on Dec 6, 2026, Robes of Arcana fell off Tailoring's "next" that way.
    df = df.sort_values("skill", na_position="last", kind="stable")
    return df.sort_values("profit_day_cap", ascending=False, kind="stable").reset_index(drop=True)


# Forever's profession cooldowns: about an hour shorter than Classic's (Wowhead's Forever data, reported by
# timesaver.gg on 2026-11-12). Iron to Gold and Mithril to Truesilver dropped to one hour.
COOLDOWN_HOURS = {
    "transmute: arcanite": 47, "transmute: legionite": 47, "mooncloth": 95, "refined deeprock salt": 71,
    "salt shaker": None, "cured rugged hide": 71, "transmute: iron to gold": 1, "transmute: mithril to truesilver": 1,
}
TRANSMUTE_HOURS = 23  # the essence transmutes (Water to Air, Life to Earth, ...)


def cooldown_hours(r: dict) -> float | None:
    """Hours between crafts for a cooldown recipe, None when it has none."""
    n = (r.get("name") or "").lower()
    if n in COOLDOWN_HOURS:
        return COOLDOWN_HOURS[n]
    if n.startswith("transmute"):
        return TRANSMUTE_HOURS
    return None


def is_cooldown_recipe(r: dict) -> bool:
    return cooldown_hours(r) is not None


def cooldown_table(m: pd.DataFrame) -> pd.DataFrame:
    if m is None or m.empty:
        return pd.DataFrame()
    cd = m[m["cooldown"]].copy()
    if cd.empty:
        return cd
    cd["value_per_use"] = cd["profit"]
    cd["value_per_day"] = (cd["profit"] * 24 / cd["cooldown_h"].astype(float)).round()
    return cd.sort_values("value_per_day", ascending=False)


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
