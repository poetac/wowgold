"""What to gather and craft today, for the owner's own professions.

The owner is low on gold and gathers (herbalism, skinning, fishing) more than he trades, so the fastest edge is
knowing which of the things he can farm are worth the most right now, which to hold for an event, and whether a fish
is worth more cooked than raw. Everything here is advice for a human with a few minutes; nothing is automated.

Inputs: the market view (prices, quantities, tags, trends), forecast summaries, item metadata and recipes.
Professions come from the addon sync when it has run, else from settings `owner.professions`. Skill ranks and
character levels ("reach") come from the sync, else settings `owner.reach`; with a known reach, things the owner
can't gather or craft yet are left out, and without one every row says what it needs.
"""

from __future__ import annotations

import re

import pandas as pd

from .money import fmt

GATHERING = ("Herbalism", "Skinning", "Fishing", "Mining")
CRAFTING = ("Cooking", "Tailoring", "Alchemy", "Leatherworking", "Blacksmithing", "Engineering", "Enchanting", "First Aid")
HERB, LEATHER, METAL, MEAT = 9, 6, 7, 8
FISH_WORDS = re.compile(
    r"^(Raw |Oily Blackmouth|Firefin Snapper|Stonescale Eel|Lightning Eel|Deviate Fish|Darkclaw Lobster|Winter Squid|"
    r"Spotted Yellowtail|Rockscale Cod|Big-mouth Clam|Thick-shelled Clam|Small Barnacled Clam|Torn Barnacled Clam|"
    r"Plated Armorfish|Large Raw Mightfish|Nightfin Snapper|Sunscale Salmon)|(Snapper|Eel|Mightfish|Lobster|Squid|Salmon|"
    r"Catfish|Smallfish|Mackerel|Grouper|Trout|Bass|Sagefish|Clam|Armorfish|Yellowtail|Cod)$")


# ---- what the owner can reach. Classic 1.12 numbers: Forever may move a few; the synced skill rank decides.
HERB_SKILL = {
    765: 1, 2447: 1, 2449: 15, 785: 50, 2452: 50, 2450: 70, 3820: 85, 2453: 100, 3355: 115, 3369: 120, 3356: 125,
    3357: 150, 3818: 160, 3821: 170, 3358: 185, 3819: 195, 4625: 205, 8831: 210, 8836: 220, 8838: 230, 8839: 235,
    8845: 245, 8846: 250, 13464: 260, 13463: 270, 13465: 280, 13466: 285, 13467: 290, 13468: 300,
}
# how far above your level a zone can be and still be worth farming (fishing is mostly from the shore)
LEVEL_MARGIN = {"Herbalism": 5, "Mining": 5, "Skinning": 3, "Fishing": 8, "Cloth": 3}


def gather_need(prof: str, item: int, m: dict) -> tuple[int | None, int | None]:
    """(skill needed, zone level) to gather an item; None where unknown. The item level of a raw material follows the
    level of the zone or mob it comes from; level-1 items (special drops) say nothing about the zone."""
    lvl = m.get("level")
    lvl = int(lvl) if isinstance(lvl, (int, float)) and not pd.isna(lvl) and lvl > 1 else None
    if prof == "Herbalism":
        skill = HERB_SKILL.get(item) or (min(300, 5 * lvl) if lvl else None)
    elif prof == "Mining":
        skill = min(300, 5 * lvl) if lvl else None
    elif prof == "Skinning":  # a mob of level L needs skill 1 up to L10, (L-10)*10 up to L20, then 5*L
        skill = None if not lvl else 1 if lvl <= 10 else (lvl - 10) * 10 if lvl <= 20 else min(315, 5 * lvl)
    elif prof == "Fishing":  # lures add 25-100 skill, so a zone needs less than its fish's level suggests
        skill = None if not lvl else max(1, 5 * lvl - 75)
    else:  # cloth: anyone who can kill the mob
        skill = None
    return skill, lvl


def owner_reach(settings, inv: dict | None) -> dict[str, dict]:
    """{profession: {'skill', 'level', 'char', 'source'}}: the best synced rank per profession and that character's
    level, else settings `owner.reach`. 'Cloth' is the highest character level (anyone loots cloth)."""
    out: dict[str, dict] = {}
    top_level, top_char = None, None
    for key, ch in ((inv or {}).get("chars") or {}).items():
        lvl = ch.get("level")
        if isinstance(lvl, (int, float)) and (top_level is None or lvl > top_level):
            top_level, top_char = int(lvl), ch.get("name") or key
        profs = ch.get("professions") or []
        if isinstance(profs, dict):
            profs = list(profs.values())
        for p in profs:
            if not isinstance(p, dict) or not p.get("name"):
                continue
            rank = p.get("rank")
            cur = out.get(p["name"])
            if cur is None or (rank or 0) > (cur.get("skill") or 0):
                out[p["name"]] = {"skill": int(rank) if isinstance(rank, (int, float)) else None,
                                  "level": int(lvl) if isinstance(lvl, (int, float)) else None,
                                  "char": ch.get("name") or key, "source": "synced"}
    if top_level is not None:
        out["Cloth"] = {"skill": None, "level": top_level, "char": top_char, "source": "synced"}
    for name, r in (settings.get("owner.reach", {}) or {}).items():
        if name not in out and isinstance(r, dict) and (r.get("skill") is not None or r.get("level") is not None):
            out[name] = {"skill": r.get("skill"), "level": r.get("level"), "char": None, "source": "settings"}
    return out


def reachable(prof: str, skill_need: int | None, zone: int | None, reach: dict | None) -> bool | None:
    """True/False when the owner's reach for that profession is known, None when it isn't."""
    if not reach:
        return None
    skill, level = reach.get("skill"), reach.get("level")
    if skill is None and level is None:
        return None
    if skill is not None and skill_need is not None and skill < skill_need:
        return False
    if level is not None and zone is not None and zone > level + LEVEL_MARGIN.get(prof, 5):
        return False
    return True


def needs_text(prof: str, skill_need: int | None, zone: int | None) -> str:
    bits = []
    if skill_need and skill_need > 1 and prof != "Cloth":
        bits.append(f"{prof} {skill_need}")
    if zone:
        bits.append(f"level {zone} zones")
    return ", ".join(bits)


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
# leather-subclass items that drop from mobs (or come from raids) instead of being skinned
NOT_SKINNED = re.compile(r"Feather|Murloc Scale|Deviate Scale|Whelp Scale|Salt|Silithid|Chitin|Onyxia|Dreamscale|Primal")
JUNK = 15  # item class "Miscellaneous": junk fish and bloated containers are worth what a vendor pays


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
        return None if NOT_SKINNED.search(name) else "Skinning"
    if sub == CLOTH:
        return "Cloth"
    if sub == METAL and name.endswith(("Ore", "Stone")) and "Bar" not in name:
        return "Mining"
    return None


def _advice(r: pd.Series, f: pd.Series | None, events: dict[str, str], cut: float) -> tuple[str, str, dict]:
    """(code, sentence, details): sell now, hold for an event (details: event, gain, when), or sell as you go."""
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
            return "hold", f"Hold for {events.get(ev, ev)}: forecast {gain:+.0%} around {when}.", {
                "event": events.get(ev, ev), "gain": round(gain, 3), "when": when}
    if chg7 is not None and chg7 <= -0.2:
        return "sell", f"Falling ({chg7:+.0%} in a week): sell what you have.", {}
    if chg7 is not None and chg7 >= 0.2:
        return "rising", f"Rising ({chg7:+.0%} in a week): worth farming now; sell into the climb.", {}
    return "steady", "Steady: sell as you go.", {}


def gather_list(view: pd.DataFrame, fc: pd.DataFrame, meta: dict[int, dict], products: set[int], gather: list[str],
                events: dict[str, str], cut: float = 0.05, per_prof: int = 6,
                reach: dict[str, dict] | None = None) -> dict[str, list[dict]]:
    out: dict[str, list[dict]] = {g: [] for g in gather}
    reach = reach or {}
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
        skill_need, zone = gather_need(prof, item, m)
        ok = reachable(prof, skill_need, zone, reach.get(prof))
        if ok is False:
            continue
        net = mkt * (1 - cut)
        vendor = m.get("sell")
        vendor = float(vendor) if isinstance(vendor, (int, float)) and not pd.isna(vendor) else 0.0
        sales_seen = r.get("sold_day_lo") is not None and not pd.isna(r.get("sold_day_lo"))
        junk = m.get("class_id") == JUNK and not sales_seen  # nobody needs a 22 Pound Catfish: listings aren't sales
        value = vendor if junk else max(net, vendor)
        # value of a farming session: what it's worth, capped by how much the market absorbs in a day
        score = value * (14.0 if junk else min(max(sold, 1.0), 200) ** 0.5)
        f = fc.loc[item] if (fc is not None and not fc.empty and item in fc.index) else None
        code, why, hold = _advice(r, f, events, cut)
        if junk:
            code, why = "vendor", f"Sell to a vendor ({fmt(vendor)} each). AH listings at {fmt(mkt)} haven't been seen selling."
        elif vendor >= net:  # a merchant pays more than the AH after its cut
            code, why = "vendor", f"Sell to a vendor ({fmt(vendor)} each): more than the AH pays after its cut."
        out[prof].append({
            "item": item, "name": name, "net_each": int(round(net)), "vendor_each": int(vendor) or None,
            "listed": int(qty_med), "sold_day_est": round(sold, 1),
            "chg_7d": None if pd.isna(r.get("chg_7d")) else round(float(r.get("chg_7d")), 3),
            "advice": code, "why": why, "needs": needs_text(prof, skill_need, zone), "reach": ok, "score": score,
            **({"hold": hold} if code == "hold" and hold else {}),
        })
    for prof in out:
        out[prof] = sorted(out[prof], key=lambda x: -x["score"])[:per_prof]
        for x in out[prof]:
            x.pop("score", None)
    return out


def can_craft(r: dict, reach: dict[str, dict] | None, known: dict[str, set[str]] | None = None) -> bool:
    """False when the synced (or configured) skill rank is below the recipe's, or when the recipe list for that
    profession was synced and doesn't have it. Unknown reach or skill: True (the row says what it needs)."""
    prof = r.get("profession")
    rr = (reach or {}).get(prof) or {}
    need = r.get("skill")
    if rr.get("skill") is not None and isinstance(need, (int, float)) and not pd.isna(need) and rr["skill"] < need:
        return False
    names = (known or {}).get(prof)
    if names and (r.get("name") or "") not in names and (r.get("crafted_name") or "") not in names:
        return False
    return True


def known_recipes(inv: dict | None) -> dict[str, set[str]]:
    """{profession: learned recipe names} from the addon sync (only professions whose window was opened)."""
    out: dict[str, set[str]] = {}
    for ch in ((inv or {}).get("chars") or {}).values():
        for prof, names in (ch.get("recipes") or {}).items():
            if isinstance(names, dict):
                names = list(names.values())
            out.setdefault(prof, set()).update(n for n in (names or []) if isinstance(n, str))
    return out


def cook_or_sell(view: pd.DataFrame, recipes: list[dict], book, meta: dict[int, dict], craft_profs: list[str],
                 cut: float = 0.05, top: int = 6, gather_profs: list[str] | None = None,
                 reach: dict[str, dict] | None = None, known: dict[str, set[str]] | None = None) -> list[dict]:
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
        prof = _gather_profession(rid, m.get("name") or "", m, set())
        if prof not in own:
            return False
        skill_need, zone = gather_need(prof, rid, m)
        return reachable(prof, skill_need, zone, (reach or {}).get(prof)) is not False
    best: dict[int, dict] = {}
    for r in recipes:
        if r.get("profession") not in craft_profs or not can_craft(r, reach, known):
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


def craft_list(craft: pd.DataFrame, craft_profs: list[str], per_prof: int = 5, reach: dict[str, dict] | None = None,
               known: dict[str, set[str]] | None = None) -> dict[str, list[dict]]:
    out: dict[str, list[dict]] = {p: [] for p in craft_profs}
    if craft is None or craft.empty:
        return out
    c = craft[(craft["profit"] > 0) & (craft["sold_day"] >= 2) & (craft["margin"] >= 0.2)]
    if reach or known:
        ok = [can_craft({"profession": r.profession, "skill": getattr(r, "skill", None), "name": r.recipe,
                         "crafted_name": r.product_name}, reach, known) for r in c.itertuples()]
        c = c[ok]
    for prof in craft_profs:
        sub = c[c["profession"] == prof].sort_values("profit_day_cap", ascending=False).head(per_prof)
        out[prof] = [{"recipe": r.recipe, "product": int(r.product), "product_name": r.product_name,
                      "cost": int(r.cost), "sell": int(r.sell), "profit": int(r.profit), "margin": round(float(r.margin), 3),
                      "makes": float(r.qty), "sold_day_est": float(r.sold_day),
                      "skill": None if pd.isna(getattr(r, "skill", None)) else int(r.skill),
                      "recipe_source": getattr(r, "source", None) or "blizzard"} for r in sub.itertuples()]
    return out


def build(settings, view, fc, meta, recipes, craft, book, synced_profs: set[str], events: dict[str, str],
          inv: dict | None = None) -> dict:
    profs = owner_professions(settings, synced_profs)
    reach = owner_reach(settings, inv)
    known = known_recipes(inv)
    cut = float(settings.get("game.fees.faction_cut", 0.05))
    products = {int(r["crafted_item"]) for r in recipes or [] if r.get("crafted_item")}
    gather = gather_list(view, fc, meta, products, profs["gather"], events, cut, int(settings.get("owner.farm_list_size", 6)), reach)
    crafts = craft_list(craft, profs["craft"], int(settings.get("owner.craft_list_size", 5)), reach, known)
    return {
        "professions": profs,
        "reach": reach,
        "gather": gather,
        "cook_or_sell": cook_or_sell(view, recipes or [], book, meta, profs["craft"], cut,
                                     gather_profs=profs["gather"], reach=reach, known=known) if book is not None else [],
        "crafts": crafts,
        "next": next_unlocks(view, fc, meta, products, craft, profs, events, cut, reach, gather, crafts),
    }


def next_unlocks(view, fc, meta, products, craft, profs, events, cut, reach, gather, crafts, skill_step: int = 50,
                 level_step: int = 8, per_prof: int = 2) -> dict[str, list[dict]]:
    """What a bit more skill (or a few levels) would open up, per profession with a known reach: the best items or
    recipes just out of reach. Shows whether leveling a profession is worth the time."""
    out: dict[str, list[dict]] = {}
    ahead = {p: {**r, "skill": (r["skill"] + skill_step) if r.get("skill") is not None else None,
                 "level": (r["level"] + level_step) if r.get("level") is not None else None}
             for p, r in (reach or {}).items()}
    known_g = [p for p in profs["gather"] if p in (reach or {})]
    if known_g:
        later = gather_list(view, fc, meta, products, known_g, events, cut, 50, ahead)
        for p in known_g:
            rows = [x for x in later.get(p, [])
                    if reachable(p, *gather_need(p, x["item"], meta.get(x["item"]) or {}), reach[p]) is False][:per_prof]
            if rows:
                out[p] = rows
    known_c = [p for p in profs["craft"] if (reach or {}).get(p, {}).get("skill") is not None]
    if known_c and craft is not None and not craft.empty:
        later = craft_list(craft, known_c, 50, ahead, None)  # recipes not learned yet are the point here
        for p in known_c:
            have = {x["recipe"] for x in crafts.get(p, [])}
            rows = [x for x in later.get(p, []) if x["recipe"] not in have and (x.get("skill") or 0) > reach[p]["skill"]]
            if rows:
                out[p] = rows[:per_prof]
    return out


def reconcile_spikes(farm: dict, alerts: list[dict], meta: dict[int, dict]) -> None:
    """Spike alerts on things the owner gathers become farming calls, and one item never gets two opposite calls:
    when today's spike meets a forecast that says hold for an event, both say the same thing, sell half now and
    hold half (a forecast built on top of a one-day spike tends to run high)."""
    gp = set((farm.get("professions") or {}).get("gather") or [])
    rows = {r["item"]: r for rs in (farm.get("gather") or {}).values() for r in rs}
    for a in alerts:
        if a.get("type") != "spike" or not a.get("item"):
            continue
        item = int(a["item"])
        m = meta.get(item) or {}
        prof = _gather_profession(item, m.get("name") or "", m, set())
        if prof not in gp:
            continue
        ratio = (a.get("numbers") or {}).get("ratio")
        spiked = f"Spiked to {ratio:.1f}x its 7-day level today." if ratio else "Spiked today."
        r = rows.get(item)
        if r is not None and r.get("advice") == "hold" and r.get("hold"):
            h = r["hold"]
            rest = (f"hold the rest for {h['event']} (forecast {h['gain']:+.0%} around {h['when']}, though a forecast that "
                    "starts from a spike tends to run high).")
            a["action"] = f"You gather this ({prof}). Sell about half of what you have now and {rest}"
            r["advice"], r["why"] = "split", f"{spiked} Sell half now and {rest}"
        elif r is not None and r.get("advice") == "rising":
            a["action"] = (f"You gather this ({prof}). Sell about half of what you have now and keep farming while it "
                           "lasts; spikes rarely hold more than a few days.")
            r["advice"], r["why"] = "split", f"{spiked} Sell half now and keep farming while it lasts."
        else:
            a["action"] = (f"You can gather this ({prof}): sell what you have now and farm more while the price lasts; "
                           "spikes rarely hold more than a few days.")

