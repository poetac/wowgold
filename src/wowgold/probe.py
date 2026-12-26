"""A one-off probe of what Blizzard's API offers for Forever, run by hand in GitHub Actions (workflow `probe`).

It answers the questions the data-sources research (Nov 28, 2026) couldn't without the owner's keys: which
endpoints work, which sell-price field is right, how many items the item endpoint misses, whether item sets include
the Tier-0.5-style sets, whether the Hardcore houses have gone live, what the statistics categories are, and whether
Warcraft Logs lists Forever zones. Output is a markdown report (the job summary) and a JSON file of counts, status
codes and field names only: no character names, no gold, no tokens. A few hundred calls, well inside the limits.

    python -m wowgold.probe --out probe.json --summary "$GITHUB_STEP_SUMMARY"
"""

from __future__ import annotations

import argparse
import json
import os
import random
import sys
import time
from collections import Counter
from pathlib import Path

# (label, path, namespace kind, expected status)
ENDPOINTS = [
    ("ruleset index", "/data/wow/ruleset/index", "dynamic", 200),
    ("ruleset 2", "/data/wow/ruleset/2", "dynamic", 200),
    ("auction index (Normal)", "/data/wow/ruleset/2/auctions/", "dynamic", 200),
    ("region index", "/data/wow/region/index", "dynamic", 200),
    ("item classes", "/data/wow/item-class/index", "static", 200),
    ("item sets", "/data/wow/item-set/index", "static", 200),
    ("modified crafting", "/data/wow/modified-crafting/index", "static", 200),
    ("quests", "/data/wow/quest/index", "static", 200),
    ("professions", "/data/wow/profession/index", "static", 200),
    ("item media (Peacebloom)", "/data/wow/media/item/2447", "static", 200),
    ("achievements", "/data/wow/achievement/index", "static", 200),
    ("realm index (expect 404)", "/data/wow/realm/index", "dynamic", 404),
    ("token index (expect 404)", "/data/wow/token/index", "dynamic", 404),
    ("journal instances (expect empty/404)", "/data/wow/journal-instance/index", "static", None),
]
# vendor-price spot checks: item id -> (field, expected copper) from Forever's client tables (build 71139)
SPOT = {4390: ("sell", 125), 2892: ("sell", 0), 252027: ("buy", 125), 247754: ("sell", 5), 2678: ("sell", 1)}
TIER05 = range(226815, 227041)
HARDCORE_HOUSES = (112, 115, 118)


def _ns(client, kind: str) -> str:
    return {"dynamic": client.dynamic_ns, "static": client.static_ns,
            "profile": f"profile-forever-{client.region}"}[kind]


def _status(client, path: str, kind: str, params: dict | None = None):
    t = time.time()
    try:
        r = client.get(path, _ns(client, kind), params=params, retries=2)
        return r.status, r.data, round(time.time() - t, 2)
    except Exception as exc:  # only the exception class: messages can carry URLs
        return exc.__class__.__name__, None, round(time.time() - t, 2)


def endpoint_matrix(client) -> list[dict]:
    out = []
    for label, path, kind, expect in ENDPOINTS:
        st, data, secs = _status(client, path, kind)
        keys = sorted(data.keys())[:12] if isinstance(data, dict) else []
        out.append({"probe": label, "status": st, "expected": expect, "seconds": secs, "keys": keys})
    return out


def sell_price_fields(client, data_root: Path, sample: int = 120) -> dict:
    """Root sell_price vs preview_item.sell_price vs the client tables vs the addon, plus the item endpoint's 404s."""
    from .metadata import VENDOR_CLIENT
    from .store import Store
    from .wago import client_items

    store = Store(data_root, Path(os.environ.get("WOWGOLD_CACHE", "/tmp/probe-cache")))
    db = client_items(store)
    addon = {int(k): int(v.get("sell", -1)) for k, v in (store.read_json(VENDOR_CLIENT, {}) or {}).items()
             if str(k).isdigit()}
    # items seen on the AH lately (daily rows of the primary house), else the client tables' commodities
    ids = set()
    for p in sorted((data_root / "daily" / "114").glob("*.csv"))[-1:]:
        import pandas as pd

        ids |= set(pd.read_csv(p, usecols=["item"])["item"].astype(int).unique())
    if not ids:
        ids = {i for i, r in db.items() if r.get("c") in (0, 5, 7)}
    rng = random.Random(7)
    pick = sorted(set(rng.sample(sorted(ids), min(sample, len(ids)))) | set(SPOT))
    found, missing = 0, Counter()
    agree = Counter()
    spots = {}
    for i in pick:
        st, raw, _ = _status(client, f"/data/wow/item/{i}", "static")
        cls = (db.get(i) or {}).get("c", "?")
        if st != 200 or not isinstance(raw, dict):
            missing[str(cls)] += 1
            continue
        found += 1
        root = raw.get("sell_price")
        prev = ((raw.get("preview_item") or {}).get("sell_price") or {})
        prev = prev.get("value") if isinstance(prev, dict) else prev
        cdb = (db.get(i) or {}).get("s")
        agree["root == client tables"] += int(cdb is not None and root == cdb)
        agree["preview == client tables"] += int(cdb is not None and prev == cdb)
        agree["root == preview"] += int(root == prev)
        if i in addon:
            agree["root == addon"] += int(root == addon[i])
            agree["client tables == addon"] += int(cdb == addon[i])
            agree["addon compared"] += 1
        agree["client tables compared"] += int(cdb is not None)
        if i in SPOT:
            f, want = SPOT[i]
            got = root if f == "sell" else raw.get("purchase_price")
            spots[str(i)] = {"field": f, "expected": want, "api": got, "preview": prev if f == "sell" else None}
    return {"asked": len(pick), "found": found, "missing_by_class": dict(missing), "agreement": dict(agree),
            "spot_checks": spots}


def item_sets(client) -> dict:
    st, data, _ = _status(client, "/data/wow/item-set/index", "static")
    sets = (data or {}).get("item_sets") or [] if isinstance(data, dict) else []
    return {"status": st, "sets": len(sets)}


def tier05_items(client, n: int = 6) -> dict:
    hits = Counter()
    for i in list(TIER05)[:: max(1, len(TIER05) // n)][:n]:
        st, raw, _ = _status(client, f"/data/wow/item/{i}", "static")
        hits[str(st)] += 1
        if st == 200 and isinstance(raw, dict) and raw.get("item_set"):
            hits["with item_set"] += 1
    return dict(hits)


def hardcore(client) -> dict:
    out = {}
    st, data, _ = _status(client, "/data/wow/ruleset/4", "dynamic")
    out["ruleset 4"] = {"status": st, "keys": sorted(data.keys())[:12] if isinstance(data, dict) else []}
    st, data, _ = _status(client, "/data/wow/ruleset/4/auctions/", "dynamic")
    houses = (data or {}).get("auctions") if isinstance(data, dict) else None
    out["ruleset 4 auctions"] = {"status": st, "has auctions field": houses is not None,
                                 "houses": len(houses or [])}
    for h in HARDCORE_HOUSES:
        st, data, _ = _status(client, f"/data/wow/ruleset/4/auctions/{h}", "dynamic")
        out[f"house {h}"] = {"status": st, "auctions": len((data or {}).get("auctions") or []) if isinstance(data, dict) else None}
    return out


def auction_item_fields(client, ruleset: int = 2, house: int = 114, examples: int = 25) -> dict:
    """What an auction's `item` object carries besides its id. The parser keeps the id only; a random suffix ("of the
    Owl") would be in one of the other fields. Field names, how many listings have each, the commonest values, and a
    few whole item objects (item facts: no seller is in the payload)."""
    from collections import Counter

    r = client.auctions(ruleset, house)
    rows = [a for a in (r.data or {}).get("auctions", []) if isinstance(a, dict)] if r.status == 200 else []
    fields: Counter = Counter()
    values: dict[str, Counter] = {}
    seen, out = set(), []
    for a in rows:
        it = a.get("item")
        if not isinstance(it, dict):
            continue
        for k, v in it.items():
            fields[k] += 1
            if k == "id":
                continue
            for x in (v if isinstance(v, list) else [v]):
                values.setdefault(k, Counter())[json.dumps(x, sort_keys=True)] += 1
        shape = tuple(sorted(it))
        if len(it) > 1 and (shape not in seen or len(out) < examples):
            seen.add(shape)
            out.append(it)
    return {"status": r.status, "listings": len(rows), "auction_fields": dict(Counter(k for a in rows for k in a)),
            "item_fields": dict(fields), "values": {k: c.most_common(60) for k, c in values.items()},
            "distinct": {k: len(c) for k, c in values.items()}, "examples": out[:examples + 5]}


def item_search(client) -> dict:
    st, data, _ = _status(client, "/data/wow/search/item", "static", {f"name.{client.locale}": "Peacebloom", "_pageSize": 20})
    res = (data or {}).get("results") or [] if isinstance(data, dict) else []
    names = []
    for r in res:
        n = ((r.get("data") or {}).get("name") or {})
        names.append(n.get(client.locale) if isinstance(n, dict) else n)
    return {"status": st, "results": len(res), "exact": sum(1 for n in names if n == "Peacebloom")}


def recipes(client) -> dict:
    st, idx, _ = _status(client, "/data/wow/profession/index", "static")
    profs = (idx or {}).get("professions") or [] if isinstance(idx, dict) else []
    tailoring = next((p for p in profs if "tailor" in str(p.get("name")).lower()), None)
    if not tailoring:
        return {"status": st, "tailoring": None}
    st, prof, _ = _status(client, f"/data/wow/profession/{tailoring['id']}", "static")
    tiers = (prof or {}).get("skill_tiers") or [] if isinstance(prof, dict) else []
    if not tiers:
        return {"status": st, "tiers": 0}
    st, tier, _ = _status(client, f"/data/wow/profession/{tailoring['id']}/skill-tier/{tiers[0]['id']}", "static")
    cats = (tier or {}).get("categories") or [] if isinstance(tier, dict) else []
    rec = next((r for c in cats for r in c.get("recipes") or []), None)
    fields = []
    if rec:
        st, r, _ = _status(client, f"/data/wow/recipe/{rec['id']}", "static")
        fields = sorted(r.keys()) if isinstance(r, dict) else []
    return {"tiers": len(tiers), "categories": len(cats), "recipe_fields": fields,
            "has skill level": any("skill" in f for f in fields)}


def profile(client, data_root: Path, max_chars: int = 2) -> dict:
    """The owner's own characters (his consent): which profile endpoints answer, and the statistics categories.
    Names come from the synced inventory and are never printed."""
    from .store import Store

    # Forever looks characters up as "first-last" (no realm). The owner can pass his full names in the workflow's
    # `characters` input (PROBE_CHARACTERS); otherwise the synced first names are tried (likely 404).
    chars = [c.strip().lower().replace(" ", "-") for c in os.environ.get("PROBE_CHARACTERS", "").split(",") if c.strip()]
    if not chars:
        inv = Store(data_root, Path("/tmp/probe-cache")).read_json("ledger/inventory.json", {}) or {}
        chars = [str(ch.get("name") or key).lower() for key, ch in (inv.get("chars") or {}).items()]
    out = {"characters tried": 0, "endpoints": {}, "statistics categories": [], "guild": {}}
    for slug in chars[:max_chars]:
        out["characters tried"] += 1
        base = f"/profile/wow/character/{slug}"
        for label, suffix in (("profile", ""), ("professions", "/professions"), ("statistics", "/achievements/statistics"),
                              ("raids", "/encounters/raids"), ("quests completed", "/quests/completed")):
            st, data, _ = _status(client, base + suffix, "profile")
            out["endpoints"].setdefault(label, Counter())[str(st)] += 1
            if label == "statistics" and isinstance(data, dict):
                out["statistics categories"] = sorted({str(c.get("name")) for c in data.get("categories") or []})[:40]
            if label == "profile" and isinstance(data, dict) and isinstance(data.get("guild"), dict) and not out["guild"]:
                g = data["guild"]
                gslug = g.get("name", "").lower().replace(" ", "-")
                st2, roster, _ = _status(client, f"/data/wow/guild/{gslug}/roster", "profile")
                members = (roster or {}).get("members") or [] if isinstance(roster, dict) else []
                fields = sorted(((members[0] or {}).get("character") or {}).keys()) if members else []
                out["guild"] = {"roster status": st2, "members": len(members), "member fields": fields}
    out["endpoints"] = {k: dict(v) for k, v in out["endpoints"].items()}
    return out


def warcraft_logs() -> dict:
    cid, sec = os.environ.get("WCL_CLIENT_ID"), os.environ.get("WCL_CLIENT_SECRET")
    if not (cid and sec):
        return {"skipped": "no WCL_CLIENT_ID / WCL_CLIENT_SECRET"}
    import requests

    out = {}
    for host in ("www", "classic", "fresh"):
        try:
            tok = requests.post(f"https://{host}.warcraftlogs.com/oauth/token", data={"grant_type": "client_credentials"},
                                auth=(cid, sec), timeout=20)
            if tok.status_code != 200:
                out[host] = {"token": tok.status_code}
                continue
            q = "{ worldData { expansions { id name zones { id name } } } }"
            r = requests.post(f"https://{host}.warcraftlogs.com/api/v2/client", json={"query": q}, timeout=30,
                              headers={"Authorization": f"Bearer {tok.json().get('access_token')}"})
            zones = [z.get("name") for e in ((r.json().get("data") or {}).get("worldData") or {}).get("expansions") or []
                     for z in e.get("zones") or []] if r.status_code == 200 else []
            out[host] = {"status": r.status_code, "zones": len(zones),
                         "forever zones": [z for z in zones if z in ("The Barrow Deeps", "Hyjal Summit", "Onyxia's Lair")]}
        except Exception as exc:
            out[host] = {"error": exc.__class__.__name__}
    return out


def to_markdown(rep: dict) -> str:
    lines = ["# Forever API probe", "", f"Run {rep['ran']} (counts and status codes only).", "", "## Endpoints", "",
             "| Probe | Status | Expected | Seconds |", "|---|---|---|---|"]
    for e in rep.get("endpoints", []):
        lines.append(f"| {e['probe']} | {e['status']} | {e['expected'] if e['expected'] is not None else '-'} | {e['seconds']} |")
    for title, key in (("Sell-price fields and item coverage", "items"), ("Item sets", "item_sets"),
                       ("Tier-0.5-style items", "tier05"), ("What an auction says about its item", "auction_item"), ("Hardcore houses", "hardcore"), ("Item search", "search"),
                       ("Recipes", "recipes"), ("Profile endpoints (owner's characters)", "profile"),
                       ("Warcraft Logs", "wcl")):
        lines += ["", f"## {title}", "", "```json", json.dumps(rep.get(key), indent=1, default=str)[:6000], "```"]
    return "\n".join(lines) + "\n"


def main(argv: list[str] | None = None) -> int:
    from datetime import datetime, timezone

    from .blizzard import BlizzardClient

    ap = argparse.ArgumentParser(prog="python -m wowgold.probe")
    ap.add_argument("--out", default="probe.json")
    ap.add_argument("--summary", default=None, help="append the markdown report here (e.g. $GITHUB_STEP_SUMMARY)")
    ap.add_argument("--data", default=os.environ.get("WOWGOLD_DATA", "datastore"))
    ap.add_argument("--skip", default="", help="comma list: items,profile,wcl,...")
    a = ap.parse_args(argv)
    skip = {s.strip() for s in a.skip.split(",") if s.strip()}
    client = BlizzardClient(timeout=45)
    if not client.configured:
        print("BLIZZARD_CLIENT_ID / BLIZZARD_CLIENT_SECRET are not set")
        return 1
    data = Path(a.data)
    rep = {"ran": datetime.now(timezone.utc).isoformat(timespec="seconds")}
    steps = [("endpoints", lambda: endpoint_matrix(client)), ("items", lambda: sell_price_fields(client, data)),
             ("item_sets", lambda: item_sets(client)), ("tier05", lambda: tier05_items(client)),
             ("auction_item", lambda: auction_item_fields(client)), ("hardcore", lambda: hardcore(client)), ("search", lambda: item_search(client)),
             ("recipes", lambda: recipes(client)), ("profile", lambda: profile(client, data)), ("wcl", warcraft_logs)]
    for key, fn in steps:
        if key in skip:
            continue
        try:
            rep[key] = fn()
        except Exception as exc:
            rep[key] = {"error": exc.__class__.__name__}
    Path(a.out).write_text(json.dumps(rep, indent=1, default=str) + "\n", encoding="utf-8")
    if "gear_prices" not in skip:
        import base64
        import gzip

        from . import gearwatch as gw
        cfg = gw.config_dir()
        df = gw.listings(client.auctions(2, 114).data, {i for i, _ in gw.load_watch(cfg)}, gw.load_suffixes(cfg))
        txt = gw.summarize(df).reset_index()[["item", "sfx", "n", "min", "p50"]].to_csv(index=False)
        b = base64.b64encode(gzip.compress(txt.encode())).decode()
        for n in range(0, len(b), 3000):
            print("GEARB64 " + b[n:n + 3000])
    if "auction_item" in rep:      # small, and the job log is easier to reach than the summary
        print("auction_item " + json.dumps(rep["auction_item"], default=str))
    md = to_markdown(rep)
    if a.summary:
        with open(a.summary, "a", encoding="utf-8") as fh:
            fh.write(md)
    else:
        print(md)
    return 0


if __name__ == "__main__":
    sys.exit(main())
