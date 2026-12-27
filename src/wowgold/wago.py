"""Forever's own client tables, from wago.tools' public exports (product `wowf`).

What they give us, per client build, for 99.75% of the commodities on Horde Normal's auction house: every item's
vendor sell price (the merchant floor), its buy price, name, quality, class, item level, required level and skill,
binding and item set. Kept as a dated history, so a vendor-price change is caught the day its build ships (Iron
Grenade 5s -> 1s 25c on Nov 13; on Nov 25 the rogue poisons dropped to 0 and Gustberry Juice's buy price went from
25c to 1s 25c, neither announced), and so the ~450 items Forever added get names before anyone hovers them in game.

Files (data branch):
  static/client/items.jsonl      one row per item per build where something we track changed (the first build is a
                                 full baseline); the newest row per id is the item as the latest client has it
  static/client/new_items.jsonl  items that first appeared in a build (datamined, unconfirmed: research material)
  static/client/cooldowns.json   profession cooldowns we rely on, as the client states them
  static/vendor_changes.jsonl    vendor sell-price changes between builds (source "client-db"); buy-price changes
                                 use old_buy/new_buy so the merchant-floor alerts only read sell changes
  state/wago.json                the last build seen and when we checked

Terms (checked Nov 28, 2026): wago.tools' robots.txt and llms.txt allow automated use of /api/ and
/db2/{table}/csv only. We pin exact versions, download each table once per new build (kept in the run cache, not
git), pause between tables, send an identifying User-Agent, and store derived facts with credit, never raw tables.
Game data (c) Blizzard Entertainment; extracted by wago.tools. Never run datamining tools on the owner's Mac
(Blizzard EULA 1.C.6): this module only reads a third party's published exports.

Run: `python -m wowgold.wago sync` (once per collect run is plenty: one small JSON call unless a build is new).
"""

from __future__ import annotations

import csv
import io
import json
import logging
import os
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Callable, Iterable

log = logging.getLogger(__name__)

BASE = "https://wago.tools"
PRODUCT = "wowf"
USER_AGENT = "goblin-ledger/1.0 (+https://github.com/poetac/wowgold; one player's auction-house notebook)"
FOREVER_LAUNCH = "2026-11-04"          # backfill builds from launch day, so price changes carry their real dates
STATE = "state/wago.json"
ITEMS = "static/client/items.jsonl"
NEW_ITEMS = "static/client/new_items.jsonl"
COOLDOWNS = "static/client/cooldowns.json"
VENDOR_CHANGES = "static/vendor_changes.jsonl"
VENDOR_CAPS = "static/vendor_prices.json"
CREDIT = "Game data (c) Blizzard Entertainment; client tables extracted by wago.tools"

# profession cooldowns the toolkit relies on (crafting.COOLDOWN_HOURS): spell id -> recipe name
COOLDOWN_SPELLS = {18560: "mooncloth", 17187: "transmute: arcanite", 19566: "salt shaker"}

# compact row keys: n name, s sell, p buy (per vendor stack), vs vendor stack (if > 1), q quality, c class,
# sc subclass, it inventory type, st max stack, il item level, rl required level, bd binding, set item set,
# rs/rr required skill line and rank, nv 1 when a merchant won't buy it at all (NO_VENDOR_VALUE, below)
_FIELDS = ("n", "s", "p", "vs", "q", "c", "sc", "it", "st", "il", "rl", "bd", "set", "rs", "rr", "nv")
_DEFAULTS = {"vs": 1, "it": 0, "st": 1, "rl": 0, "bd": 0, "set": 0, "rs": 0, "rr": 0, "nv": 0}
# ItemSparse Flags_1 bit 0x1000 (ITEM_FLAG2_NO_VENDOR_VALUE): a merchant refuses the item whatever SellPrice says, and
# the client's GetItemInfo still returns that SellPrice. Dec 27, 2026: Blinding Powder reads 1s 25c in the tables and
# in his client, a merchant would not take the one he bought at 90c, and 17 flip alerts had claimed up to 4g on it.
# 312 items carry the bit with a SellPrice above 0 (build 1.60.1.71619): the rogue poisons, the Creeping
# Pain/Anguish/Torment poisons, every enchanting dust, essence and shard, Nexus Crystal, Elementium Bar.
NO_VENDOR_VALUE = 0x1000
# rows carry nv since ROW_FORMAT 2: a store at an older format re-reads its current build once to learn it
ROW_FORMAT = 2

Fetch = Callable[[str], bytes]


# ------------------------------------------------------------------------------------------------ fetching
def http_fetch(url: str, timeout: tuple[float, float] = (10.0, 120.0)) -> bytes:
    """GET with an identifying User-Agent. Raises on HTTP errors (the caller retries on the next run)."""
    import requests

    r = requests.get(url, timeout=timeout, headers={"User-Agent": USER_AGENT, "Accept-Encoding": "gzip"})
    r.raise_for_status()
    return r.content


def table_url(table: str, version: str) -> str:
    return f"{BASE}/db2/{table}/csv?version={version}"


def build_number(version: str) -> int:
    try:
        return int(str(version).rsplit(".", 1)[-1])
    except ValueError:
        return 0


def _iso(created_at: str | None) -> str | None:
    """wago's '2026-11-25 19:13:07' (UTC) -> ISO 8601 with offset."""
    if not created_at:
        return None
    try:
        return datetime.strptime(str(created_at), "%Y-%m-%d %H:%M:%S").replace(tzinfo=timezone.utc).isoformat()
    except ValueError:
        return str(created_at)


def latest_build(fetch: Fetch) -> dict:
    d = json.loads(fetch(f"{BASE}/api/builds/{PRODUCT}/latest"))
    if not isinstance(d, dict) or not d.get("version"):
        raise ValueError("unexpected /api/builds/wowf/latest response")
    return {"version": str(d["version"]), "created_at": _iso(d.get("created_at"))}


def builds_since(fetch: Fetch, since_iso: str | None = None, after_version: str | None = None) -> list[dict]:
    """Forever's live builds, oldest first: created on/after `since_iso` (a date) or newer than `after_version`."""
    d = json.loads(fetch(f"{BASE}/api/builds"))
    rows = (d or {}).get(PRODUCT) or []
    out = []
    floor = build_number(after_version) if after_version else 0
    for b in rows:
        if not isinstance(b, dict) or not b.get("version") or b.get("is_bgdl"):
            continue
        created = _iso(b.get("created_at")) or ""
        if since_iso and created[:10] < since_iso[:10]:
            continue
        if floor and build_number(b["version"]) <= floor:
            continue
        out.append({"version": str(b["version"]), "created_at": created or None})
    out.sort(key=lambda b: build_number(b["version"]))
    return out


# ------------------------------------------------------------------------------------------------ parsing
def _int(v, default: int = 0) -> int:
    try:
        return int(float(v))
    except (TypeError, ValueError):
        return default


def _rows(src: bytes | str | Path) -> Iterable[dict]:
    if isinstance(src, Path):
        f = src.open("r", encoding="utf-8", newline="")
    else:
        f = io.StringIO(src.decode("utf-8") if isinstance(src, bytes) else src, newline="")
    with f:
        yield from csv.DictReader(f)


def parse_itemsparse(src: bytes | str | Path) -> dict[int, dict]:
    """ItemSparse CSV -> {id: compact row without class fields}."""
    out: dict[int, dict] = {}
    for r in _rows(src):
        i = _int(r.get("ID"), -1)
        if i <= 0:
            continue
        out[i] = {"n": (r.get("Display_lang") or "").strip(), "s": _int(r.get("SellPrice")), "p": _int(r.get("BuyPrice")),
                  "vs": _int(r.get("VendorStackCount"), 1) or 1, "q": _int(r.get("OverallQualityID")),
                  "it": _int(r.get("InventoryType")), "st": _int(r.get("Stackable"), 1) or 1, "il": _int(r.get("ItemLevel")),
                  "rl": _int(r.get("RequiredLevel")), "bd": _int(r.get("Bonding")), "set": _int(r.get("ItemSet")),
                  "rs": _int(r.get("RequiredSkill")), "rr": _int(r.get("RequiredSkillRank")),
                  "nv": 1 if (_int(r.get("Flags_1")) & NO_VENDOR_VALUE) else 0}
    return out


def parse_item(src: bytes | str | Path) -> dict[int, tuple[int, int]]:
    """Item CSV -> {id: (class id, subclass id)}."""
    out = {}
    for r in _rows(src):
        i = _int(r.get("ID"), -1)
        if i > 0:
            out[i] = (_int(r.get("ClassID"), -1), _int(r.get("SubclassID"), -1))
    return out


def parse_cooldowns(src: bytes | str | Path, spells: Iterable[int] = COOLDOWN_SPELLS) -> dict[int, float]:
    """SpellCooldowns CSV -> {spell id: hours} for the given spells (the longer of the spell and category timers)."""
    want = {int(s) for s in spells}
    out: dict[int, float] = {}
    for r in _rows(src):
        sid = _int(r.get("SpellID"), -1)
        if sid in want:
            ms = max(_int(r.get("RecoveryTime")), _int(r.get("CategoryRecoveryTime")))
            if ms > 0:
                out[sid] = max(out.get(sid, 0.0), round(ms / 3_600_000, 2))
    return out


def compact(sparse: dict[int, dict], classes: dict[int, tuple[int, int]]) -> dict[int, dict]:
    """Join ItemSparse with Item's classes; drop fields at their defaults to keep the files small."""
    out = {}
    for i, r in sparse.items():
        c, sc = classes.get(i, (-1, -1))
        row = dict(r, c=c, sc=sc)
        out[i] = {k: v for k, v in row.items() if _DEFAULTS.get(k, object()) != v}
    return out


def _same(a: dict, b: dict) -> bool:
    return all(a.get(k, _DEFAULTS.get(k)) == b.get(k, _DEFAULTS.get(k)) for k in _FIELDS)


def diff(prev: dict[int, dict], cur: dict[int, dict]) -> tuple[list[int], list[int], list[tuple[int, str, int, int]]]:
    """(changed or new ids, new ids, price changes [(id, field, old, new)]) between two builds' compact rows."""
    changed, new, prices = [], [], []
    for i, r in cur.items():
        p = prev.get(i)
        if p is None:
            changed.append(i)
            if prev:
                new.append(i)
            continue
        if not _same(p, r):
            changed.append(i)
            for f in ("s", "p"):
                if p.get(f, 0) != r.get(f, 0):
                    prices.append((i, f, int(p.get(f, 0)), int(r.get(f, 0))))
    return sorted(changed), sorted(new), sorted(prices)


# ------------------------------------------------------------------------------------------------ the store
_CACHE: dict[str, tuple[float, int, dict[int, dict]]] = {}


def client_items(store) -> dict[int, dict]:
    """The newest client-table row per item id (with `b`, the build number it came from). Cached per file version."""
    p = Path(store.root) / ITEMS
    if not p.exists():
        return {}
    st = p.stat()
    key = str(p)
    hit = _CACHE.get(key)
    if hit and hit[0] == st.st_mtime and hit[1] == st.st_size:
        return hit[2]
    out: dict[int, dict] = {}
    for r in store.read_jsonl(ITEMS):
        try:
            out[int(r["id"])] = r
        except (KeyError, TypeError, ValueError):
            continue
    _CACHE[key] = (st.st_mtime, st.st_size, out)
    return out


def current_build(store) -> dict:
    return store.read_json(STATE, {}) or {}


def _download(fetch: Fetch, cache_dir: Path, table: str, version: str) -> Path:
    """One table for one build, kept in the run cache (reused, never re-requested for the same build)."""
    cache_dir.mkdir(parents=True, exist_ok=True)
    p = cache_dir / f"{table}-{version}.csv"
    if p.exists() and p.stat().st_size > 0:
        return p
    data = fetch(table_url(table, version))
    head = data[:200].lstrip()
    if head.startswith(b"{") or not head:  # {"errors": "Table not found."} or an empty body: not a CSV
        raise ValueError(f"{table} {version}: no CSV ({head[:60]!r})")
    tmp = p.with_suffix(".part")
    tmp.write_bytes(data)
    tmp.replace(p)
    return p


def sync(store, cache_dir: Path | str, now: datetime | None = None, fetch: Fetch | None = None,
         backfill_since: str | None = FOREVER_LAUNCH, min_interval_minutes: float = 30, pause: float = 2.0,
         force: bool = False) -> dict:
    """Check for a new Forever client build; on one, read its tables and record what changed. Cheap otherwise.

    The first run backfills every live build since launch (one ItemSparse download each, about 5 MB), so the
    history of vendor-price changes starts dated. Price changes found while backfilling carry their build's date as
    `seen`, so they don't fire the 36-hour merchant-floor alerts; changes in a newly shipped build carry `now`."""
    now = now or datetime.now(timezone.utc)
    fetch = fetch or http_fetch
    cache = Path(cache_dir) / "wago"
    state = current_build(store)
    if not force and state.get("checked"):
        try:
            age = (now - datetime.fromisoformat(state["checked"])).total_seconds() / 60
        except ValueError:
            age = 1e9
        if age < min_interval_minutes:
            return {"status": "skipped", "build": state.get("build"), "why": "checked recently"}
    latest = latest_build(fetch)
    old_format = bool(state.get("build")) and int(state.get("row_format") or 1) < ROW_FORMAT
    if state.get("build") == latest["version"] and not force and not old_format:
        state["checked"] = now.isoformat(timespec="seconds")
        _check_test_builds(fetch, state, now)
        store.write_json(STATE, state)
        return {"status": "unchanged", "build": latest["version"]}
    if state.get("build") == latest["version"]:
        todo = [latest]       # forced, or rows of an older format: read the current build again
    elif state.get("build"):
        todo = builds_since(fetch, after_version=state["build"]) or [latest]
    elif backfill_since:
        todo = builds_since(fetch, since_iso=backfill_since) or [latest]
    else:
        todo = [latest]
    if todo[-1]["version"] != latest["version"]:
        todo.append(latest)
    newest = todo[-1]
    # classes (Item table) rarely change: read them once, from the newest build
    classes = parse_item(_download(fetch, cache, "Item", newest["version"]))
    prev = {i: {k: v for k, v in r.items() if k not in ("id", "b")} for i, r in client_items(store).items()}
    rows_out, changes_out, new_out = [], [], []
    seen_live = now.isoformat(timespec="seconds")
    for k, b in enumerate(todo):
        time.sleep(pause if k else 0)
        sparse = parse_itemsparse(_download(fetch, cache, "ItemSparse", b["version"]))
        cur = compact(sparse, classes)
        changed, new, prices = diff(prev, cur)
        bn = build_number(b["version"])
        live = b is newest and bool(state.get("build"))  # a build that shipped since our last look
        seen = seen_live if live else (b.get("created_at") or seen_live)
        rows_out += [{"id": i, "b": bn, **cur[i]} for i in changed]
        for i, f, old, new_v in prices:
            name = cur[i].get("n") or prev.get(i, {}).get("n")
            rec = {"item": i, "name": name, "field": "sell" if f == "s" else "buy", "build": b["version"],
                   "build_created": b.get("created_at"), "seen": seen, "source": "client-db"}
            if f == "s":
                rec.update(old=old, new=new_v)
            else:  # per vendor stack, as the client states it
                rec.update(old_buy=old, new_buy=new_v, vendor_stack=int(cur[i].get("vs", 1)))
            changes_out.append(rec)
        new_out += [{"id": i, "name": cur[i].get("n"), "il": cur[i].get("il"), "q": cur[i].get("q"), "c": cur[i].get("c"),
                     "sc": cur[i].get("sc"), "set": cur[i].get("set", 0), "build": b["version"],
                     "build_created": b.get("created_at"), "seen": seen} for i in new]
        prev = {**prev, **cur}
    if rows_out:
        store.append_jsonl(ITEMS, rows_out)
    if changes_out:
        store.append_jsonl(VENDOR_CHANGES, changes_out)
    if new_out:
        store.append_jsonl(NEW_ITEMS, new_out)
    caps = correct_vendor_caps(store, prev)
    cd = {}
    try:
        cd = parse_cooldowns(_download(fetch, cache, "SpellCooldowns", newest["version"]))
        store.write_json(COOLDOWNS, {"build": newest["version"], "spells": {str(k): v for k, v in sorted(cd.items())},
                                     "names": {str(k): COOLDOWN_SPELLS[k] for k in sorted(cd)}, "credit": CREDIT})
    except Exception as exc:  # optional table: never fail the sync for it
        log.warning("wago cooldowns skipped: %s", exc.__class__.__name__)
    _prune(cache, keep=newest["version"])
    state = {"build": newest["version"], "created_at": newest.get("created_at"), "checked": seen_live,
             "builds_read": [b["version"] for b in todo], "credit": CREDIT, "row_format": ROW_FORMAT,
             **{k: state[k] for k in ("test_builds", "test_checked") if k in state}}
    _check_test_builds(fetch, state, now)
    store.write_json(STATE, state)
    return {"status": "new build", "build": newest["version"], "builds_read": len(todo), "rows": len(rows_out),
            "price_changes": len(changes_out), "new_items": len(new_out), "caps_corrected": caps,
            "cooldowns": {COOLDOWN_SPELLS[k]: v for k, v in cd.items()}}


def test_products(builds: dict) -> dict[str, dict]:
    """Forever products on wago.tools other than the live one (a test realm, a beta): product -> its newest build.
    A test realm entry appeared in the Battle.net launcher on Nov 30, 2026; its product name on wago.tools is not
    known yet, so any product whose name starts with the live one's counts."""
    out = {}
    for product, rows in (builds or {}).items():
        if not isinstance(product, str) or product == PRODUCT or not product.startswith(PRODUCT) or not isinstance(rows, list):
            continue
        live = [b for b in rows if isinstance(b, dict) and b.get("version") and not b.get("is_bgdl")]
        if live:
            b = max(live, key=lambda b: build_number(str(b["version"])))
            out[product] = {"version": str(b["version"]), "created_at": _iso(b.get("created_at"))}
    return out


def _check_test_builds(fetch: Fetch, state: dict, now: datetime, every_hours: float = 24) -> None:
    """Once a day, note Forever's test builds in the state (research's forever_watch reports a new one). One call to
    /api/builds; a failure is logged and never stops the sync."""
    try:
        last = datetime.fromisoformat(str(state.get("test_checked")))
        if (now - last).total_seconds() < every_hours * 3600:
            return
    except ValueError:
        pass
    try:
        state["test_builds"] = test_products(json.loads(fetch(f"{BASE}/api/builds")))
    except Exception as exc:  # optional: never fail the sync for it
        log.warning("wago test builds skipped: %s", exc.__class__.__name__)
        return
    state["test_checked"] = now.isoformat(timespec="seconds")


def correct_vendor_caps(store, rows: dict[int, dict]) -> int:
    """static/vendor_prices.json lists items an NPC sells (a vendor caps their AH price), per unit, from the Classic
    dataset. The client states Forever's base price per vendor stack: use it (per unit) for the items already listed.
    Items not listed stay out: ItemSparse alone doesn't say whether any NPC sells an item."""
    caps = store.read_json(VENDOR_CAPS, {}) or {}
    if not caps:
        return 0
    n = 0
    for k, old in list(caps.items()):
        r = rows.get(_int(k, -1))
        if not r or int(r.get("p", 0)) <= 0:
            continue
        unit = int(round(int(r["p"]) / max(1, int(r.get("vs", 1)))))
        if unit > 0 and unit != int(old):
            caps[k] = unit
            n += 1
    if n:
        store.write_json(VENDOR_CAPS, caps, indent=None)
    return n


def _prune(cache: Path, keep: str) -> None:
    """Keep only the newest build's tables in the run cache."""
    if not cache.exists():
        return
    for p in cache.glob("*.csv"):
        if not p.stem.endswith(keep):
            try:
                p.unlink()
            except OSError:
                pass


def check_cooldowns(store, known: dict[str, float | None]) -> list[str]:
    """Mismatches between the client's cooldowns and the hours the toolkit uses (crafting.COOLDOWN_HOURS)."""
    d = store.read_json(COOLDOWNS, {}) or {}
    out = []
    for sid, hours in (d.get("spells") or {}).items():
        name = COOLDOWN_SPELLS.get(int(sid))
        mine = known.get(name) if name else None
        if name and mine is not None and abs(float(mine) - float(hours)) >= 1:
            out.append(f"{name}: the client says {hours:g} h, the toolkit uses {mine:g} h")
    return out


# ------------------------------------------------------------------------------------------------ cli
def main(argv: list[str] | None = None) -> int:
    import argparse

    from .config import Paths
    from .store import Store

    ap = argparse.ArgumentParser(prog="python -m wowgold.wago", description=__doc__.split("\n\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("sync", help="check for a new Forever client build and record what changed")
    s.add_argument("--force", action="store_true", help="re-read the latest build even if it was seen")
    s.add_argument("--no-backfill", action="store_true", help="on a first run, read only the latest build")
    a = ap.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    from .config import Settings

    paths = Paths()
    cfg = (Settings.load(paths).get("sources.wago", {}) or {})
    if not cfg.get("enabled", True):
        print(json.dumps({"status": "disabled"}))
        return 0
    store = Store(paths.data, paths.cache)
    try:
        res = sync(store, paths.cache, force=a.force, min_interval_minutes=float(cfg.get("min_interval_minutes", 30)),
                   backfill_since=None if a.no_backfill else str(cfg.get("backfill_since") or FOREVER_LAUNCH))
    except Exception as exc:  # a wago outage must never break collection; say what failed, not the URL internals
        print(json.dumps({"status": "error", "error": exc.__class__.__name__}))
        return 0 if os.environ.get("WAGO_SOFT_FAIL", "1") == "1" else 1
    print(json.dumps(res))
    return 0


if __name__ == "__main__":
    sys.exit(main())
