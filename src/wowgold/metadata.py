"""Item metadata and the recipe graph, fetched from the Forever static API and cached on the data branch."""

from __future__ import annotations

import logging
import threading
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
            return {"id": int(item_id), "missing": True}
        try:
            return normalize_item(raw, client.locale)
        except Exception as exc:
            log.warning("item %s normalize failed: %s", item_id, exc)
            return None

    with ThreadPoolExecutor(max_workers=workers) as ex:
        results = list(ex.map(one, ids))
    return [r for r in results if r]


def update_item_metadata(client: BlizzardClient, store: Store, seen_ids: Iterable[int], limit: int = 600) -> int:
    meta = store.load_items_meta()
    todo = [int(i) for i in seen_ids if int(i) not in meta][:limit]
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


def crawl_recipes(client: BlizzardClient, store: Store, max_recipes: int = 5000) -> int:
    """Walk profession -> skill tier -> recipe. Writes static/recipes.jsonl (append, newest line wins)."""
    known = {int(r["id"]) for r in store.read_jsonl("static/recipes.jsonl") if "id" in r}
    rows: list[dict] = []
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
                    })
                    known.add(rid)
    if rows:
        store.append_jsonl("static/recipes.jsonl", rows)
    return len(rows)


def load_recipes(store: Store) -> list[dict]:
    latest: dict[int, dict] = {}
    for r in store.read_jsonl("static/recipes.jsonl"):
        if "id" in r:
            latest[int(r["id"])] = r
    return list(latest.values())
