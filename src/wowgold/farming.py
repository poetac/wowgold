"""What to gather and craft today, for the owner's own professions.

The owner is low on gold and gathers (herbalism, skinning, fishing) more than he trades, so the fastest edge is
knowing which of the things he can farm are worth the most right now, which to hold for an event, and whether a fish
is worth more cooked than raw. Everything here is advice for a human with a few minutes; nothing is automated.

Inputs: the market view (prices, quantities, tags, trends), forecast summaries, item metadata and recipes.
Professions come from the addon sync when it has run, else from settings `owner.professions`.
"""

from __future__ import annotations

import math
import re

import pandas as pd

GATHERING = ("Herbalism", "Skinning", "Fishing", "Mining")
CRAFTING = ("Cooking", "Tailoring", "Alchemy", "Leatherworking", "Blacksmithing", "Engineering", "Enchanting", "First Aid")
HERB, LEATHER, METAL, MEAT = 9, 6, 7, 8
FISH_WORDS = re.compile(
    r"^(Raw |Oily Blackmouth|Firefin Snapper|Stonescale Eel|Lightning Eel|Deviate Fish|Darkclaw Lobster|Winter Squid|"
    r"Spotted Yellowtail|Rockscale Cod|Big-mouth Clam|Thick-shelled Clam|Small Barnacled Clam|Torn Barnacled Clam|"
    r"Plated Armorfish|Large Raw Mightfish|Nightfin Snapper|Sunscale Salmon)|(Snapper|Eel|Mightfish|Lobster|Squid|Salmon|"
    r"Catfish|Smallfish|Mackerel|Grouper|Trout|Bass|Sagefish|Clam|Armorfish|Yellowtail|Cod)$")


def owner_professions(settings, synced: set[str]) -> dict[str, list[str]]:
    """{'gather': [...], 'craft': [...], 'source': 'synced'|'settings'}"""
    if synced:
        names, source = set(synced), "synced"
    else:
        p = settings.get("owner.professions", {}) or {}
        names, source = set((p.get("main") or []) + (p.get("alt") or [])), "settings"
    return {"gather": [g for g in GATHERING if g in names], "craft": [c for c in CRAFTING if c in names], "source": source}


def _is_fish(name: str, m: dict) -> bool:
    if (m.get("class_id") == 0) or not name:  # cooked food is a consumable; raw fish is a trade good
        return False
    return bool(FISH_WORDS.search(name))


CLOTH = 5
NOT_RAW = ("Cured ", "Refined ", "Enchanted ", "Bolt of ", "Recipe: ", "Pattern: ", "Plans: ", "Formula: ", "Schematic: ")


def _gather_profession(item: int, name: str, m: dict, tags: set[str]) -> str | None:
    """Which gathering profession produces this raw item (cloth: everyone loots it)."""
    cls, sub = m.get("class_id"), m.get("subclass_id")
    if name.startswith(NOT_RAW):
        return None
    if _is_fish(name, m):
        return "Fishing"
    if cls not in (7, None):  # trade goods only; recipes reuse subclass numbers for professions
        return None
    if sub == HERB or (cls is None and "farm_herb" in tags):
        return "Herbalism"
    if sub == LEATHER or (cls is None and "farm_leather" in tags):
        return "Skinning"
    if sub == CLOTH:
        return "Cloth"
    if sub == METAL and name.endswith(("Ore", "Stone")) and "Bar" not in name:
        return "Mining"
    return None


def _advice(r: pd.Series, f: pd.Series | None, events: dict[str, str], cut: float) -> tuple[str, str]:
    """(code, sentence): sell now, hold for an event, or sell as you go."""
    mkt = float(r.get("mkt") or 0)
    chg7 = r.get("chg_7d")
    chg7 = None if chg7 is None or pd.isna(chg7) else float(chg7)
    if f is not None and f.get("best_median") and mkt > 0:
        gain = float(f["best_median"]) / mkt - 1
        label = str(f.get("best_label") or "")
        if gain >= 0.15 and not label.startswith("+"):
            mm = re.match(r"^(.*?)([+-]\d+d)$", label)
            ev = mm.group(1) if mm else label
            when = pd.Timestamp(f["best_target"]).strftime("%b %d").replace(" 0", " ").replace(" ", "\u00a0") if f.get("best_target") else ""
            return "hold", f"Hold for {events.get(ev, ev)}: forecast {gain:+.0%} around {when}."
    if chg7 is not None and chg7 <= -0.2:
        return "sell", f"Falling ({chg7:+.0%} in a week): sell what you have."
    if chg7 is not None and chg7 >= 0.2:
        return "rising", f"Rising ({chg7:+.0%} in a week): worth farming now; sell into the climb."
    return "steady", "Steady: sell as you go."


def gather_list(view: pd.DataFrame, fc: pd.DataFrame, meta: dict[int, dict], products: set[int], gather: list[str],
                events: dict[str, str], cut: float = 0.05, per_prof: int = 6) -> dict[str, list[dict]]:
    out: dict[str, list[dict]] = {g: [] for g in gather}
    if view is None or view.empty or not gather:
        return out
    for item, r in view.iterrows():
        item = int(item)
        name = str(r.get("name") or "")
        if not bool(r.get("named", True)) or item in products:  # crafted things aren't gathered
            continue
        vb = r.get("vendor_buy")
        if vb is not None and not pd.isna(vb) and float(vb) > 0:
            continue
        m = meta.get(item) or {}
        tags = set(r.get("tags") or [])
        prof = _gather_profession(item, name, m, tags)
        if prof not in out:
            continue
        mkt = float(r.get("mkt") or 0)
        qty_med = float(r.get("qty_med") or r.get("qty") or 0)
        sold = r.get("sold_day_lo")
        sold = 0.3 * qty_med if sold is None or pd.isna(sold) else float(sold)
        if mkt <= 0 or qty_med < 10:
            continue
        net = mkt * (1 - cut)
        # value of a farming session: what it's worth, capped by how much the market absorbs in a day
        score = net * min(max(sold, 1.0), 200) ** 0.5
        f = fc.loc[item] if (fc is not None and not fc.empty and item in fc.index) else None
        code, why = _advice(r, f, events, cut)
        out[prof].append({
            "item": item, "name": name, "net_each": int(round(net)), "listed": int(qty_med),
            "sold_day_est": round(sold, 1), "chg_7d": None if pd.isna(r.get("chg_7d")) else round(float(r.get("chg_7d")), 3),
            "advice": code, "why": why, "score": score,
        })
    for prof in out:
        out[prof] = sorted(out[prof], key=lambda x: -x["score"])[:per_prof]
        for x in out[prof]:
            x.pop("score", None)
    return out


def cook_or_sell(view: pd.DataFrame, recipes: list[dict], book, meta: dict[int, dict], craft_profs: list[str],
                 cut: float = 0.05, top: int = 6, gather_profs: list[str] | None = None) -> list[dict]:
    """For things you gather yourself: is it worth more turned into something (by a profession you have) than sold raw?"""
    if view is None or view.empty or not recipes:
        return []
    own = set(gather_profs or []) | {"Cloth"}
    products = {int(r["crafted_item"]) for r in recipes if r.get("crafted_item")}
    vendor = getattr(book, "vendor_prices", {}) or {}

    def gathered(rid: int) -> bool:
        if rid in products or rid in vendor:  # made or bought from an NPC, not gathered
            return False
        m = meta.get(rid) or {}
        return _gather_profession(rid, m.get("name") or "", m, set()) in own
    best: dict[int, dict] = {}
    for r in recipes:
        if r.get("profession") not in craft_profs:
            continue
        prod = int(r.get("crafted_item") or 0)
        sell = book.sell_price(prod) if prod else None
        if not sell:
            continue
        sold = float(book.sold_day.get(prod, 0) or 0)
        if sold < 2:  # nobody buys it: cooking it doesn't help
            continue
        out_value = sell * (1 - cut) * float(r.get("crafted_qty") or 1)
        reagents = r.get("reagents") or []
        for rid, n in reagents:
            rid = int(rid)
            raw = book.sell_price(rid)
            if not raw or rid not in view.index or not gathered(rid):
                continue
            others = 0.0
            ok = True
            for oid, on in reagents:
                if int(oid) == rid:
                    continue
                p = book.buy_price(int(oid))
                if p is None:
                    ok = False
                    break
                others += p * on
            if not ok:
                continue
            per_unit_crafted = (out_value - others) / max(n, 1)
            per_unit_raw = raw * (1 - cut)
            gain = per_unit_crafted / per_unit_raw - 1 if per_unit_raw > 0 else 0
            cur = best.get(rid)
            if gain > 0.15 and (cur is None or per_unit_crafted > cur["crafted_each"]):
                best[rid] = {
                    "item": rid, "name": (meta.get(rid) or {}).get("name") or f"item {rid}",
                    "product": prod, "product_name": r.get("crafted_name") or (meta.get(prod) or {}).get("name"),
                    "profession": r.get("profession"), "skill": r.get("skill"),
                    "makes": float(r.get("crafted_qty") or 1), "uses": int(n), "recipe_source": r.get("source") or "blizzard",
                    "raw_each": int(round(per_unit_raw)), "crafted_each": int(round(per_unit_crafted)),
                    "gain": round(gain, 3), "product_sold_day_est": round(sold, 1),
                }
    return sorted(best.values(), key=lambda x: -(x["crafted_each"] - x["raw_each"]))[:top]


def craft_list(craft: pd.DataFrame, craft_profs: list[str], per_prof: int = 5) -> dict[str, list[dict]]:
    out: dict[str, list[dict]] = {p: [] for p in craft_profs}
    if craft is None or craft.empty:
        return out
    c = craft[(craft["profit"] > 0) & (craft["sold_day"] >= 2) & (craft["margin"] >= 0.2)]
    for prof in craft_profs:
        sub = c[c["profession"] == prof].sort_values("profit_day_cap", ascending=False).head(per_prof)
        out[prof] = [{"recipe": r.recipe, "product": int(r.product), "product_name": r.product_name,
                      "cost": int(r.cost), "sell": int(r.sell), "profit": int(r.profit), "margin": round(float(r.margin), 3),
                      "makes": float(r.qty), "sold_day_est": float(r.sold_day),
                      "recipe_source": getattr(r, "source", None) or "blizzard"} for r in sub.itertuples()]
    return out


def build(settings, view, fc, meta, recipes, craft, book, synced_profs: set[str], events: dict[str, str]) -> dict:
    profs = owner_professions(settings, synced_profs)
    cut = float(settings.get("game.fees.faction_cut", 0.05))
    products = {int(r["crafted_item"]) for r in recipes or [] if r.get("crafted_item")}
    return {
        "professions": profs,
        "gather": gather_list(view, fc, meta, products, profs["gather"], events, cut,
                              int(settings.get("owner.farm_list_size", 6))),
        "cook_or_sell": cook_or_sell(view, recipes or [], book, meta, profs["craft"], cut,
                                     gather_profs=profs["gather"]) if book is not None else [],
        "crafts": craft_list(craft, profs["craft"], int(settings.get("owner.craft_list_size", 5))),
    }
