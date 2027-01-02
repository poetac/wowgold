"""Item metadata and the recipe graph, fetched from the Forever static API and cached on the data branch."""

from __future__ import annotations

import logging
import threading
from datetime import datetime, timezone
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from typing import Iterable

import requests

from .blizzard import BlizzardClient, localized
from .store import Store

log = logging.getLogger(__name__)


def normalize_item(raw: dict, locale: str = "en_US") -> dict:
    preview = raw.get("preview_item") or {}
    binding = (preview.get("binding") or {}).get("type")
    q = raw.get("quality") or {}
    cls = raw.get("item_class") or {}
    sub = raw.get("item_subclass") or {}
    inv = raw.get("inventory_type") or {}
    return {
        "id": int(raw["id"]),
        "name": localized(raw.get("name"), locale),
        "quality": q.get("type"),
        "level": raw.get("level"),
        "req_level": raw.get("required_level"),
        "class_id": cls.get("id"),
        "class": localized(cls.get("name"), locale),
        "subclass_id": sub.get("id"),
        "subclass": localized(sub.get("name"), locale),
        "inv_type": inv.get("type"),
        "buy": raw.get("purchase_price"),
        "sell": raw.get("sell_price"),
        "binding": binding,
        "equippable": raw.get("is_equippable"),
        "stackable": raw.get("is_stackable"),
    }


def fetch_items(client: BlizzardClient, ids: Iterable[int], workers: int = 8) -> list[dict]:
    ids = list(ids)
    if not ids:
        return []
    today = _today()
    token = client.token()
    local = threading.local()

    def one(item_id: int) -> dict | None:
        if not hasattr(local, "c"):
            c = BlizzardClient(client.client_id, client.client_secret, client.region, client.locale,
                               client.dynamic_ns, client.static_ns, session=requests.Session())
            c._token, c._token_expiry = token, client._token_expiry
            local.c = c
        try:
            raw = local.c.item(item_id)
        except Exception as exc:  # keep going; a missing item is retried next run
            log.warning("item %s failed: %s", item_id, exc)
            return None
        if not raw:
            return {"id": int(item_id), "missing": True, "fetched": today}
        try:
            return {**normalize_item(raw, client.locale), "fetched": today}
        except Exception as exc:
            log.warning("item %s normalize failed: %s", item_id, exc)
            return None

    with ThreadPoolExecutor(max_workers=workers) as ex:
        results = list(ex.map(one, ids))
    return [r for r in results if r]


# Blizzard's API terms ask that API data be refreshed or deleted within 30 days: facts fetched from the API carry the
# day they were fetched; they're refreshed after REFRESH_DAYS (while the item is still traded) and dropped after
# KEEP_DAYS (compact_static), where the client tables and the open dataset take over. Lines from before the
# fetched date existed count as fetched on API_START (the first day the API secrets existed).
REFRESH_DAYS, KEEP_DAYS, API_START = 25, 30, "2026-11-27"


def _today() -> str:
    from datetime import datetime, timezone

    return datetime.now(timezone.utc).strftime("%Y-%m-%d")


def is_api_row(r: dict) -> bool:
    """A line that came from Blizzard's API (the open dataset and the game client mark their own source)."""
    return not r.get("source")


def fetched_day(r: dict) -> str:
    return str(r.get("fetched") or API_START)[:10]


def _days_ago(day: str, n: int) -> str:
    from datetime import date, timedelta

    return (date.fromisoformat(day) - timedelta(days=n)).isoformat()


def api_said_missing(row: dict, since: str) -> bool:
    """The API was asked for this item after `since` and had none (Store.load_items_meta keeps the older row and
    marks it `api_missing`). Asking again before the refresh is due would add a line a run for nothing."""
    return "api_missing" in row and (str(row["api_missing"])[:10] or API_START) > since


def update_item_metadata(client: BlizzardClient, store: Store, seen_ids: Iterable[int], limit: int = 600,
                         today: str | None = None) -> int:
    meta = store.load_items_meta()
    seen_ids = [int(i) for i in seen_ids]
    due = _days_ago(today or _today(), REFRESH_DAYS)
    # unknown items first; then items only described by offline sources (Forever may have changed them), unless the
    # API said in the last REFRESH_DAYS that it has no such item; then API facts about to pass 30 days (refreshed
    # while the item is still traded)
    todo = [i for i in seen_ids if i not in meta]
    todo += [i for i in seen_ids if i in meta and meta[i].get("source") in ("wow-classic-items", "client")
             and not api_said_missing(meta[i], due)]
    todo += [i for i in seen_ids if i in meta and is_api_row(meta[i]) and fetched_day(meta[i]) <= due]
    todo = list(dict.fromkeys(todo))[:limit]
    if not todo:
        return 0
    rows = fetch_items(client, todo)
    return store.add_items_meta(rows)


def resolve_names_via_search(client: BlizzardClient, store: Store, names: list[str], limit: int = 120) -> dict:
    """Look up curated names that are not on the AH yet. Remembers misses for a week to save calls."""
    from datetime import datetime, timedelta, timezone

    from .universe import norm

    misses = store.read_json("state/unresolved_names.json", {}) or {}
    now = datetime.now(timezone.utc)
    todo = []
    for n in names:
        last = misses.get(n)
        if last and now - datetime.fromisoformat(last) < timedelta(days=7):
            continue
        todo.append(n)
    found_rows, found, missing = [], [], []
    for n in todo[:limit]:
        try:
            results = client.item_search(n)
        except Exception as exc:
            log.warning("search %r failed: %s", n, exc)
            continue
        hits = []
        for res in results:
            d = res.get("data") or {}
            if norm(str(localized(d.get("name"), client.locale) or "")) == norm(n):
                d = dict(d)
                d["name"] = localized(d.get("name"), client.locale)
                for k in ("item_class", "item_subclass", "inventory_type", "quality"):
                    if isinstance(d.get(k), dict) and isinstance(d[k].get("name"), dict):
                        d[k] = dict(d[k], name=localized(d[k]["name"], client.locale))
                hits.append(normalize_item(d, client.locale))
        if hits:
            found_rows.extend(hits)
            found.append(n)
            misses.pop(n, None)
        else:
            missing.append(n)
            misses[n] = now.isoformat()
    if found_rows:
        store.add_items_meta(found_rows)
    store.write_json("state/unresolved_names.json", misses)
    return {"found": found, "missing": missing}


def crawl_recipes(client: BlizzardClient, store: Store, max_recipes: int = 5000, today: str | None = None) -> int:
    """Walk profession -> skill tier -> recipe. Writes static/recipes.jsonl (append, newest line wins). API recipes
    fetched more than REFRESH_DAYS ago are fetched again (Blizzard's 30-day rule); rows are written every 100, so a
    crawl that runs out of time keeps what it fetched and the next one carries on."""
    today = today or _today()
    due = _days_ago(today, REFRESH_DAYS)
    latest: dict[int, dict] = {}
    for r in store.read_jsonl("static/recipes.jsonl"):
        if "id" in r:
            latest[int(r["id"])] = r
    known = {i for i, r in latest.items() if not is_api_row(r) or fetched_day(r) > due}
    rows: list[dict] = []
    written = 0
    index = client.profession_index()
    for prof in index.get("professions", []):
        pid = prof.get("id")
        pname = localized(prof.get("name"), client.locale)
        detail = client.profession(pid)
        for tier in detail.get("skill_tiers", []) or []:
            tid = tier.get("id")
            tdetail = client.skill_tier(pid, tid)
            for cat in tdetail.get("categories", []) or []:
                cname = localized(cat.get("name"), client.locale)
                for rec in cat.get("recipes", []) or []:
                    rid = int(rec["id"])
                    if rid in known or len(rows) >= max_recipes:
                        continue
                    r = client.recipe(rid)
                    if not r:
                        continue
                    crafted = r.get("crafted_item") or r.get("alliance_crafted_item") or r.get("horde_crafted_item") or {}
                    cq = r.get("crafted_quantity") or {}
                    qty = cq.get("value") or cq.get("minimum") or 1
                    reagents = []
                    for rg in r.get("reagents", []) or []:
                        rr = rg.get("reagent") or {}
                        if rr.get("id"):
                            reagents.append([int(rr["id"]), int(rg.get("quantity", 1))])
                    rows.append({
                        "id": rid,
                        "name": localized(r.get("name"), client.locale),
                        "profession": pname,
                        "profession_id": pid,
                        "tier": localized(tier.get("name"), client.locale),
                        "category": cname,
                        "crafted_item": crafted.get("id"),
                        "crafted_name": localized(crafted.get("name"), client.locale),
                        "crafted_qty": qty,
                        "reagents": reagents,
                        "fetched": today,
                    })
                    known.add(rid)
                    if len(rows) - written >= 100:
                        store.append_jsonl("static/recipes.jsonl", rows[written:])
                        written = len(rows)
    if len(rows) > written:
        store.append_jsonl("static/recipes.jsonl", rows[written:])
    return len(rows)


def compact_static(store: Store, today: str | None = None) -> dict:
    """Keep one line per id in static/items.jsonl and static/recipes.jsonl (the newest), and drop facts from
    Blizzard's API older than KEEP_DAYS: the newest line from another source (client tables, the open dataset) takes
    over, else the id is dropped until it's fetched again. Returns {file: {"lines": before, "kept": after,
    "expired": n}}; files are rewritten only when something changes."""
    import json
    import os

    cutoff = _days_ago(today or _today(), KEEP_DAYS)
    out = {}
    for rel in ("static/items.jsonl", "static/recipes.jsonl"):
        p = store.root / rel
        if not p.exists():
            continue
        lines = store.read_jsonl(rel)
        newest: dict[int, dict] = {}
        other: dict[int, dict] = {}
        for r in lines:
            try:
                i = int(r["id"])
            except (KeyError, TypeError, ValueError):
                continue
            newest[i] = r
            if not is_api_row(r):
                other[i] = r
        keep, expired = [], 0
        for i, r in newest.items():
            if is_api_row(r) and fetched_day(r) < cutoff:
                expired += 1
                if i in other:
                    keep.append(other[i])
                continue
            if is_api_row(r) and i in other:
                keep.append(other[i])      # kept underneath (newest line wins), the fallback when the API line expires
            keep.append(r)
        if len(keep) != len(lines) or expired:
            tmp = p.with_name(p.name + ".tmp")
            with tmp.open("w", encoding="utf-8") as f:
                for r in keep:
                    f.write(json.dumps(r, sort_keys=True) + "\n")
            os.replace(tmp, p)
        out[rel] = {"lines": len(lines), "kept": len(keep), "expired": expired}
    return out


def load_recipes(store: Store) -> list[dict]:
    latest: dict[int, dict] = {}
    for r in store.read_jsonl("static/recipes.jsonl"):
        if "id" in r:
            latest[int(r["id"])] = r
    return list(latest.values())


# --------------------------------------------------------------------------- offline sources (no Blizzard API needed)
_CLASS_IDS = {"Consumable": 0, "Container": 1, "Weapon": 2, "Gem": 3, "Armor": 4, "Reagent": 5, "Projectile": 6,
              "Trade Goods": 7, "Recipe": 9, "Quiver": 11, "Quest": 12, "Key": 13, "Miscellaneous": 15}
_SUBCLASS_IDS = {
    0: {"Consumable": 0, "Potion": 1, "Elixir": 2, "Flask": 3, "Scroll": 4, "Food & Drink": 5, "Item Enhancement": 6,
        "Bandage": 7, "Other": 8},
    1: {"Bag": 0, "Soul Bag": 1, "Herb Bag": 2, "Enchanting Bag": 3, "Engineering Bag": 4, "Gem Bag": 5,
        "Mining Bag": 6, "Leatherworking Bag": 7},
    7: {"Trade Goods": 0, "Parts": 1, "Explosives": 2, "Devices": 3, "Jewelcrafting": 4, "Cloth": 5, "Leather": 6,
        "Metal & Stone": 7, "Meat": 8, "Herb": 9, "Elemental": 10, "Other": 11, "Enchanting": 12, "Materials": 13,
        "Armor Enchantment": 14, "Weapon Enchantment": 15},
    9: {"Book": 0, "Leatherworking": 1, "Tailoring": 2, "Engineering": 3, "Blacksmithing": 4, "Cooking": 5,
        "Alchemy": 6, "First Aid": 7, "Enchanting": 8, "Fishing": 9, "Jewelcrafting": 10},
    15: {"Junk": 0, "Reagent": 1, "Pet": 2, "Companion Pets": 2, "Holiday": 3, "Other": 4, "Mount": 5},
}
_QUALITY = {"Poor": "POOR", "Common": "COMMON", "Uncommon": "UNCOMMON", "Rare": "RARE", "Epic": "EPIC",
            "Legendary": "LEGENDARY", "Heirloom": "HEIRLOOM"}
CLIENT_QUALITY = {0: "POOR", 1: "COMMON", 2: "UNCOMMON", 3: "RARE", 4: "EPIC", 5: "LEGENDARY", 6: "ARTIFACT", 7: "HEIRLOOM"}
CLIENT_BINDING = {1: "ON_ACQUIRE", 2: "ON_EQUIP", 3: "ON_USE", 4: "QUEST"}
KEEP_CLASSES = {"Consumable", "Container", "Reagent", "Trade Goods", "Recipe", "Miscellaneous", "Projectile", "Quiver"}


def _classic_item(raw: dict) -> dict:
    cid = _CLASS_IDS.get(raw.get("class"))
    labels = [str(t.get("label", "")) for t in raw.get("tooltip") or [] if isinstance(t, dict)]
    stack = next((int(l.split(":")[1]) for l in labels if l.startswith("Max Stack:") and l.split(":")[1].strip().isdigit()), None)
    binding = ("ON_ACQUIRE" if any(l == "Binds when picked up" for l in labels)
               else "ON_EQUIP" if any(l == "Binds when equipped" for l in labels)
               else "ON_USE" if any(l == "Binds when used" for l in labels)
               else "QUEST" if any(l == "Quest Item" for l in labels) else None)
    return {
        "id": int(raw["itemId"]), "name": raw.get("name"), "quality": _QUALITY.get(raw.get("quality")),
        "level": raw.get("itemLevel"), "req_level": raw.get("requiredLevel"),
        "class_id": cid, "class": raw.get("class"),
        "subclass_id": _SUBCLASS_IDS.get(cid, {}).get(raw.get("subclass")), "subclass": raw.get("subclass"),
        "inv_type": raw.get("slot"), "buy": raw.get("vendorPrice"), "sell": raw.get("sellPrice"), "binding": binding,
        "equippable": cid in (2, 4), "stackable": (stack or 1) > 1 if stack is not None else None,
        "stack": stack, "phase": raw.get("contentPhase"), "source": "wow-classic-items",
    }


def import_classic_items(store: Store, path: Path | str, market_ids: set[int] | None = None) -> dict:
    """Import names, classes, vendor prices and recipes from the open `wow-classic-items` dataset (npm, MIT).

    Forever reuses Classic item ids for old items, so this names ~80% of what is on the auction house before the
    Blizzard API runs. Keeps trade goods, consumables, recipes and containers, plus any item seen on the market.
    Items already described by the Blizzard API are left alone."""
    import json

    raw = json.loads(Path(path).read_text(encoding="utf-8"))
    market_ids = market_ids or set()
    have = {int(m["id"]): m for m in store.read_jsonl("static/items.jsonl") if "id" in m}
    by_id = {int(r["itemId"]): r for r in raw if "itemId" in r}
    keep = {i for i, r in by_id.items() if r.get("class") in KEEP_CLASSES} | (market_ids & set(by_id))
    for i in list(keep):  # reagents of anything we keep
        for cb in by_id[i].get("createdBy") or []:
            keep.update(int(rg["itemId"]) for rg in cb.get("reagents") or [] if int(rg["itemId"]) in by_id)
    new = [_classic_item(by_id[i]) for i in sorted(keep) if i not in have]
    if new:
        store.append_jsonl("static/items.jsonl", new)
    # vendor-sold items (the dataset only gives a vendor price when an NPC sells the item): a vendor caps the price
    vendor = {str(i): int(r["vendorPrice"]) for i, r in by_id.items() if r.get("vendorPrice")}
    old_vendor = store.read_json("static/vendor_prices.json", {}) or {}
    store.write_json("static/vendor_prices.json", {**vendor, **old_vendor}, indent=None)
    # recipes, with synthetic negative ids so they never collide with Blizzard recipe ids
    known = {(r.get("crafted_item"), r.get("profession")) for r in store.read_jsonl("static/recipes.jsonl")}
    rows = []
    for i in sorted(keep):
        for k, cb in enumerate(by_id[i].get("createdBy") or []):
            prof = cb.get("category")
            if (i, prof) in known or not cb.get("reagents"):
                continue
            amt = cb.get("amount") or [1, 1]
            rows.append({
                "id": -(i * 10 + k), "name": by_id[i].get("name"), "profession": prof, "profession_id": None,
                "tier": "Classic", "category": None, "crafted_item": i, "crafted_name": by_id[i].get("name"),
                "crafted_qty": (float(amt[0]) + float(amt[-1])) / 2, "skill": cb.get("requiredSkill"),
                "recipe_items": cb.get("recipes") or [],
                "reagents": [[int(rg["itemId"]), int(rg.get("amount", 1))] for rg in cb["reagents"]],
                "source": "wow-classic-items",
            })
            known.add((i, prof))
    if rows:
        store.append_jsonl("static/recipes.jsonl", rows)
    return {"items_added": len(new), "recipes_added": len(rows), "dataset_items": len(by_id)}


def client_item(item_id: int, c: dict) -> dict:
    """An item described by the WowGold addon from the game client's GetItemInfo (names Forever's new items).

    Its numbers come from a text file and are checked here: a price or stack size that isn't a whole number of 0
    or more becomes None (a text "sp" once reached the merchant floor, where `p > 0` raised in every step after)."""
    def num(v):
        if isinstance(v, bool) or not isinstance(v, (int, float)) or v != v or v in (float("inf"), float("-inf")) or v < 0:
            return None
        return int(v)

    def text(v):
        return v if isinstance(v, str) and v else None

    stack = num(c.get("sk"))
    return {
        "id": int(item_id), "name": text(c.get("n")), "quality": CLIENT_QUALITY.get(c.get("q")), "level": num(c.get("il")),
        "req_level": num(c.get("ml")), "class_id": num(c.get("c")), "class": text(c.get("ct")), "subclass_id": num(c.get("s")),
        "subclass": text(c.get("st")), "inv_type": text(c.get("el")), "buy": None, "sell": num(c.get("sp")),
        "binding": CLIENT_BINDING.get(c.get("b")), "equippable": bool(text(c.get("el"))),
        "stackable": (stack or 1) > 1, "stack": stack, "source": "client",
    }


# --------------------------------------------------------------------------- the merchant floor
VENDOR_CLIENT = "static/vendor_sell_client.json"
VENDOR_CHANGES = "static/vendor_changes.jsonl"
COMMODITY_CLASSES = (0, 3, 5, 7)
# Who says what a merchant pays, most trusted first:
#   addon      the owner's game client (GetItemInfo, live, hotfixes included): static/vendor_sell_client.json, or
#              items the addon described (items.jsonl source "client")
#   client-db  Forever's client tables by build (wago.tools exports; hotfixed prices arrive 2-3 days later)
#   api        Blizzard's item API (about half of Forever's items return 404 there)
#   dataset    the Classic-era dataset: 10% of its prices are wrong for Forever, so a soft floor only
VENDOR_TRUST = ("addon", "client-db", "api", "dataset")
VERIFIED_VENDOR_SOURCES = ("addon", "client-db", "api")


def vendor_trust(row: dict | None) -> str | None:
    """Where an item row's merchant price comes from (one of VENDOR_TRUST), None without a price."""
    if not row or row.get("missing") or row.get("sell") is None:
        return None
    ss = row.get("sell_source")
    if ss in VENDOR_TRUST:
        return ss
    src = row.get("source")
    if src == "client":
        return "addon"
    if src in (None, "api"):
        return "api"
    if src == "client-db":
        return "client-db"
    return "dataset"


def _seen(v) -> datetime | None:
    try:
        t = datetime.fromisoformat(str(v).replace("Z", "+00:00"))
    except (TypeError, ValueError):
        return None
    return t if t.tzinfo else t.replace(tzinfo=timezone.utc)


def apply_client_db(meta: dict[int, dict], store: Store) -> dict[int, dict]:
    """Overlay Forever's client tables (static/client/items.jsonl, see wago.py) on the item rows: names, quality and
    classes for items nothing else describes (Forever's new ids), and the merchant price over the API and the
    dataset. The owner's game client (addon) still wins; apply_client_vendor applies it after this."""
    from .wago import client_items, current_build

    db = client_items(store)
    if not db:
        return meta
    build = current_build(store).get("build")
    for i, r in db.items():
        row = meta.get(i)
        sell = int(r.get("s", 0))
        # A line that only says the item API has no such item ({"id", "missing": True}, about half of Forever's new
        # ids) describes nothing: the client tables' row replaces it, and the API's answer stays as `api_missing`
        # (as Store.load_items_meta does for older rows). Until Dec 31, 2026 the name was filled in but "missing"
        # stayed, and every reader that skips missing rows (the universe, shopping lists, the coach) skipped it: the
        # Dec 28 update called the six Letters of Recommendation, Drums of Glory and four more "not in Forever" and
        # proposed removing them, while the same update showed them trading daily (R20261228-2209-12).
        api_missing = None
        if row is not None and row.get("missing") and not row.get("name") and r.get("n"):
            api_missing, row = str(row.get("fetched") or ""), None
        if row is None:
            q = r.get("q")
            meta[i] = {"id": i, "name": r.get("n") or None, "quality": CLIENT_QUALITY.get(q) if q is not None else None,
                       "level": r.get("il"), "req_level": r.get("rl", 0), "class_id": r.get("c"),
                       "subclass_id": r.get("sc"), "buy": int(r.get("p", 0)) // max(1, int(r.get("vs", 1))),
                       "sell": sell, "binding": CLIENT_BINDING.get(r.get("bd", 0)), "equippable": bool(r.get("it", 0)),
                       "stackable": int(r.get("st", 1)) > 1, "stack": int(r.get("st", 1)), "source": "client-db",
                       "sell_source": "client-db", "sell_build": build}
            if api_missing is not None:
                meta[i]["api_missing"] = api_missing
            continue
        row = dict(row)
        if not row.get("name") and r.get("n"):
            row["name"] = r["n"]
        for k, v in (("class_id", r.get("c")), ("subclass_id", r.get("sc"))):
            if row.get(k) is None and v is not None and v >= 0:
                row[k] = v
        if not row.get("quality") and r.get("q") is not None:
            row["quality"] = CLIENT_QUALITY.get(r["q"])
        # the client tables are a full dated snapshot: they beat the API, the dataset and the addon's one-off item
        # lookups (items.jsonl rows from the addon carry no date); a hovered price (vendor_sell_client.json) is
        # applied after this and wins unless it is older than the build
        if row.get("sell") is not None and row.get("sell") != sell:
            row["sell_was"] = row.get("sell")
        row["sell"] = sell
        row["sell_source"] = "client-db"
        row["sell_build"] = build
        meta[i] = row
    return meta


def table_changes(store: Store) -> dict[int, datetime]:
    """When Forever's client tables last changed each item's merchant price (static/vendor_changes.jsonl, source
    "client-db": the later of the build's date and the day we saw it)."""
    out: dict[int, datetime] = {}
    for c in store.read_jsonl(VENDOR_CHANGES):
        if c.get("source") != "client-db" or c.get("field", "sell") != "sell":
            continue
        try:
            i = int(c["item"])
        except (KeyError, TypeError, ValueError):
            continue
        t = max((x for x in (_seen(c.get("build_created")), _seen(c.get("seen"))) if x), default=None)
        if t and (i not in out or t > out[i]):
            out[i] = t
    return out


def apply_client_vendor(meta: dict[int, dict], store: Store) -> dict[int, dict]:
    """The merchant floor, by trust: Forever's client tables over the API and the dataset (apply_client_db), then
    the prices the owner's game client reported (synced by the addon) over everything, unless the client tables
    changed that item's price after his client gave it (a build he hasn't logged in on since).

    Until Dec 7 any newer build beat an older price from his client, changed or not. A price fixed on the server
    (a hotfix) never reaches the tables, so each new build would bring the tables' old price back over his client's
    for up to a week (the sync refreshes an unchanged price weekly): the five camping reagents of Dec 7 would have
    come back at 2g 50s with the next build."""
    meta = apply_client_db(meta, store)
    changed_at = table_changes(store)
    client = store.read_json(VENDOR_CLIENT, {}) or {}
    if not isinstance(client, dict):     # this runs before any step: a wrong shape here would stop every run
        client = {}
    for k, e in client.items():
        try:
            i, p = int(k), int(e["sell"])
        except (KeyError, TypeError, ValueError, OverflowError):
            continue
        row = dict(meta.get(i) or {"id": i})
        seen, changed = _seen(e.get("seen")), changed_at.get(i)
        if row.get("sell_source") == "client-db" and changed and seen and seen < changed and row.get("sell") != p:
            row["addon_sell"] = p           # given before a build changed it: the build is newer
            meta[i] = row
            continue
        row["sell"] = p
        row["sell_source"] = "addon"
        row["sell_seen"] = e.get("seen")
        meta[i] = row
    return apply_no_vendor(meta, store)


def apply_no_vendor(meta: dict[int, dict], store: Store) -> dict[int, dict]:
    """Items a merchant won't buy at all (the client tables' NO_VENDOR_VALUE flag, `nv` in wago.py) have no merchant
    floor, whatever price the tables, the API, the dataset or his own client give: GetItemInfo still returns the
    table's SellPrice for them. Dec 27, 2026: Blinding Powder, 1s 25c by every source, refused by a merchant; 17 flip
    alerts had told him to buy it under that. The price given is kept as `sell_was`."""
    from .wago import client_items

    for i, r in client_items(store).items():
        if not r.get("nv"):
            continue
        row = dict(meta.get(i) or {"id": i})
        if row.get("sell"):
            row["sell_was"] = row["sell"]
        row["sell"] = 0
        row["sell_source"] = "client-db"
        row["no_vendor"] = True
        meta[i] = row
    return meta


def client_priced(meta: dict[int, dict]) -> set[int]:
    """Items whose merchant price is the one his own game client gave (vendor_trust "addon"): the only prices a
    merchant flip reaches his phone on. Forever's client tables and the item API agree with his client on about 99%
    of the items both price (Dec 7: 740 of 750 and 679 of 687), but not always where it counts: on Dec 7 both read
    2g 50s for five camping reagents new in Forever, a merchant paid far less, and five flip alerts claimed about
    53g that wasn't there."""
    return {int(i) for i, m in meta.items() if vendor_trust(m) == "addon"}


def trusted_vendor(meta: dict[int, dict]) -> dict[int, int]:
    """Merchant prices we trust outright (VERIFIED_VENDOR_SOURCES: the game client, Forever's client tables,
    Blizzard's item API). A price of 0 means no merchant floor."""
    out = {}
    for i, m in meta.items():
        p = m.get("sell") or 0
        if p > 0 and vendor_trust(m) in VERIFIED_VENDOR_SOURCES:
            out[int(i)] = int(p)
    return out


def soft_vendor(meta: dict[int, dict]) -> dict[int, int]:
    """Prices only the Classic-era dataset gives (about 10% are wrong for Forever): a soft floor at most, e.g. mark
    at the market and treat the merchant price as an upside option, never as a guaranteed exit."""
    out = {}
    for i, m in meta.items():
        p = m.get("sell") or 0
        if p > 0 and vendor_trust(m) == "dataset":
            out[int(i)] = int(p)
    return out


def last_reset(now: datetime, weekday: str = "tuesday", hour: int = 15) -> datetime:
    from datetime import timedelta

    days = ["monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday"]
    wd = days.index(weekday)
    t = now.astimezone(timezone.utc).replace(minute=0, second=0, microsecond=0)
    back = (t.weekday() - wd) % 7
    cand = (t - timedelta(days=back)).replace(hour=hour)
    return cand if cand <= now else cand - timedelta(days=7)


def refresh_vendor_prices(client: BlizzardClient, store: Store, now: datetime, limit: int = 400,
                          weekday: str = "tuesday", hour: int = 15) -> dict:
    """After each weekly reset, re-read Blizzard's item data for every commodity with a vendor price (a few hundred
    per run) and log what changed in static/vendor_changes.jsonl. Only changed rows are appended to items.jsonl."""
    reset = last_reset(now, weekday, hour)
    st = store.read_json("state/vendor_refresh.json", {}) or {}
    if st.get("reset") != reset.isoformat():
        st = {"reset": reset.isoformat(), "pos": 0, "changed": 0}
    meta = store.load_items_meta()
    ids = sorted(i for i, m in meta.items()
                 if m.get("class_id") in COMMODITY_CLASSES and (m.get("sell") or 0) > 0 and not m.get("missing")
                 and "api_missing" not in m)
    pos = int(st.get("pos", 0))
    todo = ids[pos: pos + limit]
    if not todo:
        return {"checked": 0, "changed": 0, "done": True}
    rows = fetch_items(client, todo)
    changed, changes = [], []
    for r in rows:
        if r.get("missing"):
            continue
        old = meta.get(int(r["id"])) or {}
        if any(r.get(k) != old.get(k) for k in ("sell", "buy", "name")):
            changed.append(r)
            if old.get("source") in (None, "api") and r.get("sell") != old.get("sell"):
                changes.append({"item": int(r["id"]), "name": r.get("name"), "old": old.get("sell"), "new": r.get("sell"),
                                "seen": now.isoformat(timespec="seconds"), "source": "api"})
    if changed:
        store.add_items_meta(changed)
    if changes:
        store.append_jsonl(VENDOR_CHANGES, changes)
    st["pos"] = pos + len(todo)
    st["changed"] = int(st.get("changed", 0)) + len(changes)
    store.write_json("state/vendor_refresh.json", st, indent=None)
    return {"checked": len(todo), "changed": len(changes), "done": st["pos"] >= len(ids)}
