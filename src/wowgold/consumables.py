"""Consumables: the kits he carries, by level (config/consumables.yaml), for the addon and the dashboard.

A kit is a list of goods with how many to carry, each line for a range of levels: the Greater Mana Potion line ends at
54 and the Greater Mageblood line starts at 55, so a kit read at a level is the list for that level. A kit may name a
shopping list (config/shopping.yaml) instead of lines: the raid kit is the raid list's lines with a quantity, so that
list keeps one source.

`build` resolves each name to an item (shopping's rule: the id on the house, else the lowest) and prices it at today's
lowest listing and where that usually stands (the median of the last day's hourly lows, shopping.spike_of's measure).
The addon reads the level and what the character carries in the game, so the file holds every line with its levels;
the addon picks the lines for the level it sees and counts bags, bank and mail. Nothing here is a wager or a call:
the shopping lists time the raid buys, this says what a kit holds.

Mount first (CLAUDE.md rule 1) is the shopping lists' business: the raid kit shows the quantities only. A kit spends
pocket money on what he uses, the way he already buys water.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pandas as pd

from . import shopping
from .config import load_yaml
from .universe import norm

MAX_LEVEL = 60
# How much a line matters, from "need this" to "probably don't need this" (owner, Dec 18: "always rank by value").
# A kit's lines are kept in tier order (the file's order within a tier), so the panel, the Restock button and the
# Auctionator list work down from tier 1. Tier 4 is optional: shown apart, never counted as missing or restocked.
TIERS = {1: "Need", 2: "Worth it", 3: "Nice to have", 4: "Probably don't need"}


def default_min(qty: int | None) -> int | None:
    """Where a line has no `min`: half its restock level, rounded up (a storeroom's reorder point; owner, Dec 27: "a
    min qty on hand and a restock value similar to how a storeroom manages inventory")."""
    return None if not qty else (qty + 1) // 2
# What a line does once you use it, for the addon's kit check (KitCheck.lua; owner, Dec 27: "remind me which consumes to
# take on which cooldown (separate for holy vs shadow)"). One buff of each slot counts at a time: a second elixir of the
# same kind replaces the first (research/priest/notes-2026-12-25-minmax/16-sim-talents-consumables.md 4.1), so the
# check asks "is a buff of this slot up?", whichever line gave it. Potions share one 2-minute cooldown (category 4,
# same note, rule 7): the "potion" slot is one cooldown for every potion. "camp" is the camping features' shared
# 1-hour cooldown (the Fish Bowl's tooltip). A line with no slot (water, a tent for someone else) is not checked.
SLOTS = {
    "food": "Well Fed",
    "oil": "weapon oil",
    "camp": "camp (1-hour cooldown, shared by every camp feature)",
    "potion": "potion (2-minute cooldown, shared by every potion)",
    "elixir-heal": "healing elixir",
    "elixir-mp5": "mana regeneration elixir",
    "elixir-int": "Intellect elixir",
    "elixir-crit": "crit elixir",
    "elixir-armor": "armor elixir",
    "elixir-health": "health elixir",
    "elixir-spell": "spell damage elixir",
    "elixir-shadow": "Shadow damage elixir",
    "rum": "rum (its own group: stacks with food, elixirs and Fortitude)",
}
# The talent trees a line can be for (`spec`, left out: every spec). The addon compares it with the tree holding the
# most points in the active talent group.
SPECS = {"holy", "shadow", "discipline", "arcane", "fire", "frost"}
CLASSES = {"warrior", "paladin", "hunter", "rogue", "priest", "shaman", "mage", "warlock", "druid"}


def _level(v: Any) -> int | None:
    if isinstance(v, bool) or not isinstance(v, int) or not 1 <= v <= MAX_LEVEL:
        return None
    return v


def _tier(v: Any) -> int | None:
    return v if isinstance(v, int) and not isinstance(v, bool) and v in TIERS else None


def load(path: Path | str, shopping_path: Path | str | None = None) -> list[dict]:
    """The kits of config/consumables.yaml, cleaned: [{id, name, cls, per, note, lines: [{name, qty, min, lo, hi,
    optional, tier, note}]}] (`qty` is the restock level, `min` the least to keep on hand: a line asks to be bought
    only under its min, then back up to its qty), each kit's lines in tier order (stable). A kit or line that configcheck.consumables_errors reports is left out; a missing file is no
    kits. A kit with `list` takes that shopping list's lines with a quantity (`shopping_path`, by default beside this
    file), each from the kit's own `from`."""
    path = Path(path)
    raw = load_yaml(path, {}) or {}
    kits = raw.get("kits") if isinstance(raw, dict) else None
    lists = None
    out, seen = [], set()
    for kit in kits if isinstance(kits, list) else []:
        if not isinstance(kit, dict) or not isinstance(kit.get("name"), str) or not kit["name"].strip():
            continue
        kid = shopping.slug(kit.get("id") or kit["name"])
        if kid in seen:
            continue
        cls = str(kit.get("class") or "").strip().lower() or None
        if cls is not None and cls not in CLASSES:
            continue
        lo0, hi0 = _level(kit.get("from")), _level(kit.get("to"))
        src = kit.get("lines")
        if kit.get("list"):
            if lists is None:
                lists = {x["id"]: x for x in shopping.load(Path(shopping_path) if shopping_path else path.with_name("shopping.yaml"))}
            lst = lists.get(shopping.slug(kit["list"]))
            src = [{"item": ln["name"], "qty": ln["qty"], "note": ln["note"], "optional": ln["group"] != "core",
                    "tier": 1 if ln["group"] == "core" else 3}
                   for ln in (lst or {}).get("lines") or [] if ln.get("qty")]
        lines, names = [], set()
        for ln in src if isinstance(src, list) else []:
            if not isinstance(ln, dict) or not isinstance(ln.get("item"), str) or not ln["item"].strip():
                continue
            qty = ln.get("qty")
            if qty is not None and (isinstance(qty, bool) or not isinstance(qty, int) or qty < 1):
                continue
            mn = ln.get("min")
            if mn is not None and (isinstance(mn, bool) or not isinstance(mn, int) or mn < 1 or not qty or mn > qty):
                continue
            mn = mn if mn is not None else default_min(qty)
            lo = _level(ln.get("from")) or lo0 or 1
            hi = _level(ln.get("to")) or hi0 or MAX_LEVEL
            if ln.get("from") is not None and _level(ln["from"]) is None or ln.get("to") is not None and _level(ln["to"]) is None:
                continue
            if lo > hi:
                continue
            key = (norm(ln["item"]), lo, hi)
            if key in names:
                continue
            names.add(key)
            tier = _tier(ln.get("tier"))
            if ln.get("tier") is not None and tier is None:
                continue
            optional = bool(ln.get("optional")) or qty is None or tier == 4
            tier = tier or (4 if optional else 2)
            slot = str(ln.get("slot") or "").strip().lower() or None
            spec = str(ln.get("spec") or "").strip().lower() or None
            if slot is not None and slot not in SLOTS or spec is not None and spec not in SPECS:
                continue
            lines.append({"name": ln["item"].strip(), "qty": qty, "min": mn, "lo": lo, "hi": hi, "optional": optional or tier == 4,
                          "tier": tier, "note": str(ln.get("note") or "").strip(), "slot": slot, "spec": spec})
        lines.sort(key=lambda x: x["tier"])
        if not lines:
            continue
        seen.add(kid)
        out.append({"id": kid, "name": kit["name"].strip(), "cls": cls, "per": str(kit.get("per") or "").strip(),
                    "note": str(kit.get("note") or "").strip(), "lines": lines})
    return out


def unresolved(kits: list[dict], meta: dict[int, dict] | None) -> list[str]:
    """Names in the kits that match no item in the item table: reported by `wowgold config check`, never fatal."""
    by = shopping._ids_by_name(meta)
    out: list[str] = []
    for kit in kits or []:
        for ln in kit["lines"]:
            if not by.get(norm(ln["name"])) and ln["name"] not in out:
                out.append(ln["name"])
    return out


def own_items(kits: list[dict], meta: dict[int, dict] | None) -> set[int]:
    """Every item any kit names, at any level, optional lines included: his own stock (owner, Dec 27: "i dont want
    market alerts to sell consumables im holding for my own use"). The market alerts leave these out of what he holds,
    so a spike or a supply change never tells him to sell them. Every id a name resolves to counts."""
    by = shopping._ids_by_name(meta)
    return {int(i) for kit in kits or [] for ln in kit["lines"] for i in by.get(norm(ln["name"]), [])}


def class_levels(inv: dict | None) -> dict[str, int]:
    """{class: the highest level of his characters of that class} from the ledger's inventory (the addon's `class`,
    e.g. "PRIEST", lower-cased): the page marks each class's kit at that level."""
    out: dict[str, int] = {}
    for ch in ((inv or {}).get("chars") or {}).values():
        if not isinstance(ch, dict):
            continue
        cls = str(ch.get("class") or "").strip().lower()
        raw = ch.get("level")
        lv = _level(int(raw)) if isinstance(raw, str) and raw.isdigit() else _level(raw)
        if cls in CLASSES and lv:
            out[cls] = max(out.get(cls, 0), lv)
    return out


def at_level(kit: dict, level: int) -> list[dict]:
    """The kit's lines for a level (the addon does the same in the game: Consumables.lua)."""
    return [ln for ln in kit["lines"] if ln["lo"] <= level <= ln["hi"]]


def build(kits: list[dict], view: pd.DataFrame | None, meta: dict[int, dict] | None, level: int | None = None,
          levels: dict[str, int] | None = None) -> dict:
    """{kits: [{id, name, cls, per, note, lines: [{item, name, qty, lo, hi, optional, tier, note, now, usual}]}],
    unresolved, level, levels, tiers}: every line with its item id and today's prices (copper; None where the house
    has none). A name with no item stays on the page and is left out of the addon (it has nothing to count). `level` is
    the leveling character's level where the run knows it; `levels` the highest level of each class he plays (the mage
    alt's kit is marked at the mage's level): the page marks the lines for them."""
    by = shopping._ids_by_name(meta)
    out = []
    for kit in kits or []:
        lines = []
        for ln in kit["lines"]:
            iid = shopping._pick_id(by.get(norm(ln["name"]), []), view)
            now = usual = None
            if iid is not None and view is not None and not view.empty and iid in view.index:
                r = view.loc[iid]
                p = shopping.price_now(r, ln["qty"] or 1)
                if p:
                    now = p["low"]
                    u = shopping._pos(r.get("min_med_24h")) or shopping._pos(r.get("min_b50"))
                    usual = int(round(u)) if u else None
            lines.append({**ln, "item": iid, "now": now, "usual": usual})
        out.append({**{k: v for k, v in kit.items() if k != "lines"}, "lines": lines})
    return {"kits": out, "unresolved": unresolved(kits, meta), "level": level, "levels": dict(levels or {}),
            "tiers": {str(k): v for k, v in TIERS.items()}}


def addon(built: dict | None) -> list[dict]:
    """The kits for WowGold_Data.lua (`cons`), short keys: {k id, n name, c class, p per, w note, l: [{i item, n name,
    q qty (restock to), m min (the least on hand), a from, b to, o optional, t tier, w note, u usual, s slot, sp spec}]}.
    Only lines with an item. Today's price is the file's own
    `prices`; `u` caps what the addon's Auctionator list pays (25% over, the raid list's spike rule)."""
    out = []
    for kit in (built or {}).get("kits") or []:
        lines = []
        for ln in kit.get("lines") or []:
            if ln.get("item") is None:
                continue
            e = {"i": int(ln["item"]), "n": ln["name"][:60], "a": ln["lo"], "b": ln["hi"], "w": ln["note"][:120]}
            if ln.get("qty"):
                e["q"] = int(ln["qty"])
                e["m"] = int(ln.get("min") or default_min(ln["qty"]))
            if ln.get("optional"):
                e["o"] = 1
            if ln.get("tier"):
                e["t"] = int(ln["tier"])
            if ln.get("usual"):
                e["u"] = int(ln["usual"])
            if ln.get("slot"):
                e["s"] = ln["slot"]
            if ln.get("spec"):
                e["sp"] = ln["spec"]
            lines.append(e)
        if lines:
            k = {"k": kit["id"][:30], "n": kit["name"][:40], "p": kit.get("per", "")[:40], "w": kit.get("note", "")[:120], "l": lines}
            if kit.get("cls"):
                k["c"] = kit["cls"]
            out.append(k)
    return out
