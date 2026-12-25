"""Your side of the market: addon sync ingestion, inventory across characters, transactions, bets, portfolio.

Sources:
  data branch  sync/<account>/WowGold.lua   raw SavedVariables uploaded by the Mac sync (see mac/)
  data branch  ledger/inventory.json         merged latest inventory per character and container (+ level, XP, reputations)
  data branch  ledger/events/YYYY-MM.jsonl   de-duplicated AH/mail events logged by the addon
  data branch  ledger/{loot,money,quests,progress}/YYYY-MM.jsonl  his income logs (every loot window, gold change,
                                             quest turned in, level/XP and reputation sample), de-duplicated
  data branch  ledger/autobets.jsonl         purchases that matched a suggestion (auto-linked bets)
  data branch  ledger/wager_decisions.jsonl  wager cards the owner placed or skipped, with the card's terms at the click
  main branch  ledger/placed_terms.yaml      the terms of cards placed before the click carried them (Nov 28)
  data branch  inbox/decisions.jsonl         decisions clicked in the addon's Quest Log (and sent from Discord)
  data branch  static/vendor_sell_client.json  merchant prices as the game client reports them (the ground truth)
  main branch  ledger/bets.yaml              bets you record by hand (thesis, target, play money flag)
"""

from __future__ import annotations

import copy
import hashlib
import json
import logging
import math
import os
import re
from datetime import datetime, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

import numpy as np
import pandas as pd

from . import questlog as questlog_mod
from .config import load_yaml
from .luaparse import LuaParseError, parse_savedvariables
from .money import exact as exact_money
from .money import gold as to_copper
from .store import Store

log = logging.getLogger(__name__)
CONTAINERS = ("bags", "bank", "mail", "auctions")
INBOX = "inbox/decisions.jsonl"
DECISION_ACTIONS = {"research": {"accept", "ignore"}, "wager": {"place", "skip"}}
_ADDON_UID = re.compile(r"^addon:[^:]+:\d+:\d+$")
VENDOR_CLIENT = "static/vendor_sell_client.json"
VENDOR_RESEEN_DAYS = 7  # an unchanged price only refreshes "seen" weekly, so the file doesn't churn on every sync


# ----------------------------------------------------------------------------- ingestion
def _sha(p: Path) -> str:
    return hashlib.sha1(p.read_bytes()).hexdigest()


def _event_key(e: dict) -> str:
    parts = [str(e.get(k, "")) for k in ("t", "c", "e", "item", "qty", "unit", "total", "id", "subject")]
    return hashlib.sha1("|".join(parts).encode()).hexdigest()[:16]


# The addon's income logs (WowGoldDB.loot, .money, .quests, .progress) -> ledger/<folder>/YYYY-MM.jsonl. Each is
# kept apart from the auction log so a day of grinding can't crowd purchases and sales out of it.
# The rule _merge_client_items names items by. Raise it when the rule changes: uploads the ingest already read (their
# sha unchanged) are read once more for names only, so a fix reaches items named before it and not only those of his
# next upload. 2 (Dec 5): the API's "missing" line no longer blocks the addon's names.
NAMES_RULE = 2

INCOME = {"loot": "loot", "money": "money", "quests": "quests", "progress": "progress", "runs": "runs"}
# `runs` (addon 0.9.0): dungeon runs copied from Dungeon Journal's run log, numbers only (sessions.py reads them). A run
# still open is uploaded again as it grows; sessions.load_runs keeps the latest copy of each.


def _row_key(e: dict) -> str:
    """An income row's identity: the whole row (a loot window's items included), so a row uploaded twice is kept once."""
    return hashlib.sha1(json.dumps({k: v for k, v in e.items() if k != "key"}, sort_keys=True, default=str).encode()).hexdigest()[:16]


def _clean_income(kind: str, rows) -> list[dict]:
    """Rows as the addon wrote them, with anything malformed dropped: a loot window's items become [{i, q}] of ints."""
    if isinstance(rows, dict):
        rows = [rows[k] for k in sorted(rows, key=str)]
    out = []
    for r in rows if isinstance(rows, list) else []:
        if not isinstance(r, dict) or not isinstance(r.get("t"), (int, float)) or isinstance(r.get("t"), bool):
            continue
        r = dict(r)
        if kind == "loot":
            items = r.get("items") or []
            if isinstance(items, dict):
                items = [items[k] for k in sorted(items)]
            r["items"] = [{"i": int(x["i"]), "q": int(x.get("q") or 1)} for x in items
                          if isinstance(x, dict) and isinstance(x.get("i"), (int, float)) and not isinstance(x.get("i"), bool)]
        out.append(r)
    return out


def ingest_sync(store: Store) -> dict:
    """Parse every changed SavedVariables upload and merge it into inventory + events."""
    from .store import sync_root

    sync_dir = sync_root(store)
    state = store.read_json("state/ingest.json", {}) or {}
    if not isinstance(state, dict):
        state = {}
    report = {"files": 0, "chars": 0, "new_events": 0, "errors": []}
    inv = store.read_json("ledger/inventory.json", None)
    if not isinstance(inv, dict) or not isinstance(inv.get("chars"), dict):
        # The inventory is made from the uploads. Gone or unreadable (a torn write, a bad merge on the data branch),
        # it is made again from every one of them: skipping the unchanged ones would leave their characters out of
        # it for good, and his gold and holdings would read low with nothing to say why.
        if state:
            report["rebuilt"] = True
        state, inv = {}, {"chars": {}}
    if not sync_dir.exists():
        return report
    names_state = store.read_json("state/ingest_names.json", {}) or {}
    stale_names = not isinstance(names_state, dict) or names_state.get("rule") != NAMES_RULE
    for f in sorted(sync_dir.glob("*/WowGold.lua")):
        sha = _sha(f)
        rel = f"sync/{f.parent.name}/{f.name}"      # the same key wherever the uploads are read from
        if state.get(rel) == sha:
            if stale_names:
                report["items_named"] = report.get("items_named", 0) + _rename_from(store, f, report)
            continue
        try:
            db = parse_savedvariables(f.read_text(encoding="utf-8", errors="replace")).get("WowGoldDB") or {}
        except (LuaParseError, RecursionError, ValueError) as exc:
            # a file the Mac uploaded while the game was still writing it: tried again next sync (its sha is not
            # recorded), and the inventory keeps what the last good upload said
            report["errors"].append(f"{rel}: {type(exc).__name__}: {str(exc)[:200]}")
            continue
        if not isinstance(db, dict) or not isinstance(db.get("chars") or {}, dict):
            report["errors"].append(f"{rel}: not a Goblin Ledger table")
            continue
        account = f.parent.name
        report["files"] += 1
        ver = db.get("addonVersion")
        if isinstance(ver, str) and re.fullmatch(r"\d+(\.\d+){0,3}", ver) and \
                (_finite(db.get("writtenAt")) or 0) >= (_finite(inv.get("addon_written")) or 0):
            # the version of the addon that wrote the newest upload: the coach says when it is behind
            inv["addon_version"], inv["addon_written"] = ver, _finite(db.get("writtenAt")) or 0
        questlog_mod.merge_flight_times(inv, db)
        # characters merge into a copy, kept only when the whole file went in: a file that fails half way must not
        # leave half of its characters in the inventory
        chars = copy.deepcopy(inv["chars"])
        try:
            raw_chars = db.get("chars") or {}
            for key, ch in (raw_chars.items() if isinstance(raw_chars, dict) else []):
                if not isinstance(ch, dict):
                    continue
                merged = chars.setdefault(str(key), {})
                merged.pop("account", None)      # never stored: an account alias is the Mac's business
                _merge_char(merged, ch, _finite(db.get("writtenAt")))
                report["chars"] += 1
            report["new_events"] += _merge_events(store, db.get("log") or [], account, stats=report)
            for kind, folder in INCOME.items():
                n = _merge_events(store, _clean_income(kind, db.get(kind)), account, folder=folder, keyfn=_row_key,
                                  stats=report)
                report[f"new_{kind}"] = report.get(f"new_{kind}", 0) + n
            report["items_named"] = report.get("items_named", 0) + _merge_client_items(store, db.get("items"))
            report["decisions"] = report.get("decisions", 0) + _merge_decisions(store, db.get("decisions"))
            from . import bugs

            reports = db.get("bugs")
            if isinstance(reports, dict):
                reports = [reports[k] for k in sorted(reports)]
            report["bugs"] = report.get("bugs", 0) + bugs.add(store, reports or [], who="owner", source="sync")
            new, changed = _merge_vendor(store, db.get("vendor"))
            report["vendor_new"] = report.get("vendor_new", 0) + new
            report["vendor_changed"] = report.get("vendor_changed", 0) + changed
        except Exception as exc:  # noqa: BLE001  one bad file can't stop the others; it is reported, not dropped
            log.warning("ingest: %s failed: %s", rel, exc)
            report["errors"].append(f"{rel}: {type(exc).__name__}: {str(exc)[:200]}")
            continue
        inv["chars"] = chars
        state[rel] = sha
    for f in sorted(sync_dir.glob("*/Accountant_Classic.lua")):
        rel = f"sync/{f.parent.name}/{f.name}"
        sha = _sha(f)
        if state.get(rel) == sha:
            continue
        try:
            n_tx, n_days = ingest_accountant(store, f.read_text(encoding="utf-8", errors="replace"))
        except (LuaParseError, RecursionError, ValueError) as exc:
            report["errors"].append(f"{rel}: {type(exc).__name__}: {str(exc)[:200]}")
            continue
        report["accountant_tx"] = report.get("accountant_tx", 0) + n_tx
        report["accountant_days"] = report.get("accountant_days", 0) + n_days
        state[rel] = sha
    folded = fold_realmless(inv["chars"])
    if folded:
        report["chars_folded"] = folded
    # uploads that are gone (an account alias retired by the Mac sync) leave no trace in the ingest state
    state = {k: v for k, v in state.items()
             if not k.startswith("sync/") or (sync_dir / k[len("sync/"):]).exists()}
    inv["updated"] = datetime.now(timezone.utc).isoformat()
    store.write_json("ledger/inventory.json", inv)
    store.write_json("state/ingest.json", state)
    if stale_names:
        store.write_json("state/ingest_names.json", {"rule": NAMES_RULE})
    report["aliases_scrubbed"] = scrub_aliases(store)
    return report


ACCOUNTANT_DAYS = "ledger/accountant_days.json"
ACCOUNTANT_KEYS = ("t", "c", "k", "a", "z", "s", "n")


def _acct_char(v) -> str:
    """Accountant Classic's character key ("PvE (US)|Name-Realm" or "Name-Realm") -> the name alone."""
    return str(v or "").split("|")[-1].split("-")[0]


def ingest_accountant(store: Store, text: str) -> tuple[int, int]:
    """Accountant Classic's ledger (synced as `Accountant_Classic.lua`; docs/DATA.md) -> (transactions added, days
    written).

    - `Accountant_ClassicHistory.recent`: one row per change of gold, by kind (`k`: QUEST, LOOT, MERCH, REPAIRS, TAXI,
      TRAIN, AH, MAIL, TRADE, ...; `a` signed copper, `z` the map id, `s` the subzone, `n` items sold at once), kept
      once each in `ledger/accountant/<YYYY-MM>.jsonl` with the character's name only.
    - `Accountant_ClassicHistory.chars[*].days`: per day of the game client's calendar (his local day), gold in and
      out by kind and the minutes online in each hour (`h[hour].m`), the newest upload of a day winning, in
      `ACCOUNTANT_DAYS`: {name: {YYYY-MM-DD: {min, hours {hour: minutes}, kinds {kind: [in, out]}}}}.
    Never kept: the GUID, the server and realm, the warband. Nothing here is acted on in the game."""
    sv = parse_savedvariables(text)
    hist = sv.get("Accountant_ClassicHistory") or {}
    if not isinstance(hist, dict):
        return 0, 0
    recent = hist.get("recent") or []
    if isinstance(recent, dict):
        recent = [recent[k] for k in sorted(recent)]
    rows = []
    for r in recent if isinstance(recent, list) else []:
        if not isinstance(r, dict) or _finite(r.get("a")) is None or not isinstance(r.get("k"), str):
            continue
        row = {k: r[k] for k in ACCOUNTANT_KEYS if k in r and k != "c"}
        row["c"] = _acct_char(r.get("c"))
        rows.append(row)
    n_tx = _merge_events(store, rows, "accountant", folder="accountant", keyfn=_row_key)
    days = store.read_json(ACCOUNTANT_DAYS, {}) or {}
    if not isinstance(days, dict):
        days = {}
    n_days = 0
    chars = hist.get("chars") or {}
    for key, ch in (chars.items() if isinstance(chars, dict) else []):
        if not isinstance(ch, dict) or not isinstance(ch.get("days"), dict):
            continue
        name = _acct_char(ch.get("name") or key)
        mine = days.setdefault(name, {})
        for dkey, d in ch["days"].items():
            ds = str(dkey)
            if not (len(ds) == 8 and ds.isdigit()) or not isinstance(d, dict):
                continue
            hours = {}
            for hk, hv in (d.get("h") or {}).items() if isinstance(d.get("h"), dict) else []:
                m = _finite(hv.get("m")) if isinstance(hv, dict) else None
                if m is not None and str(hk).isdigit():
                    hours[str(int(hk))] = int(m)
            kinds = {k: [int(_finite(v.get("i")) or 0), int(_finite(v.get("o")) or 0)]
                     for k, v in d.items() if isinstance(k, str) and k.isupper() and isinstance(v, dict)}
            rec = {"min": sum(hours.values()), "hours": hours, "kinds": kinds}
            day = f"{ds[:4]}-{ds[4:6]}-{ds[6:]}"
            if mine.get(day) != rec:
                mine[day] = rec
                n_days += 1
    if n_days:
        store.write_json(ACCOUNTANT_DAYS, days)
    return n_tx, n_days


def load_accountant(store: Store, months: int = 3) -> pd.DataFrame:
    """Accountant Classic's transactions (`ingest_accountant`), oldest first, with `ts` (UTC)."""
    d = store.root / "ledger" / "accountant"
    if not d.exists():
        return pd.DataFrame()
    rows = []
    for f in sorted(d.glob("*.jsonl"))[-months:]:
        rows.extend(store.read_jsonl(f.relative_to(store.root).as_posix()))
    if not rows:
        return pd.DataFrame()
    df = pd.DataFrame(rows)
    df["ts"] = pd.to_datetime(pd.to_numeric(df["t"], errors="coerce"), unit="s", utc=True)
    return df.dropna(subset=["ts"]).sort_values("ts").reset_index(drop=True)


def _rename_from(store: Store, f: Path, report: dict) -> int:
    """Names only, from an upload the ingest already read under an older NAMES_RULE. A file that does not parse is
    reported and skipped: its names come with his next upload."""
    try:
        db = parse_savedvariables(f.read_text(encoding="utf-8", errors="replace")).get("WowGoldDB") or {}
        return _merge_client_items(store, db.get("items")) if isinstance(db, dict) else 0
    except Exception as exc:  # noqa: BLE001  names are a nicety: never a reason to stop the ingest
        report["errors"].append(f"sync/{f.parent.name}/{f.name} (names): {type(exc).__name__}: {str(exc)[:200]}")
        return 0


def fold_realmless(chars: dict) -> int:
    """One character under two keys: "Ada" and "Ada-PvE". The addon keys a character by name and realm, and by name
    alone when the game's GetRealmName() answers "" (Forever's has): a session that got the realm makes a second
    entry for the same character, and every bag, listing and copper of his would count twice. The realm-less entry
    is folded into the only entry with that name and a realm (container by container, the newer read wins). A name
    with entries on two realms is left alone: nothing says which one it was. Returns entries folded."""
    n = 0
    for key in [k for k in chars if "-" not in str(k)]:
        twins = [k for k in chars if str(k).startswith(f"{key}-")]
        if len(twins) != 1 or not isinstance(chars.get(key), dict) or not isinstance(chars.get(twins[0]), dict):
            continue
        a, b = chars.pop(key), chars[twins[0]]
        old, new = (a, b) if _char_stamp(a) <= _char_stamp(b) else (b, a)
        merged = copy.deepcopy(old)
        _merge_char(merged, new, _finite(new.get("profsAt")) or _finite(new.get("savedAt")))
        if b.get("realm"):
            merged["realm"] = b["realm"]
        chars[twins[0]] = merged
        n += 1
    return n


def _char_stamp(ch: dict) -> float:
    """The newest read in a merged character: its gold's time or any container's."""
    stamps = [_finite(ch.get("moneyAt")), _finite(ch.get("savedAt"))] + [_finite((ch.get(c) or {}).get("at")) for c in CONTAINERS
                                             if isinstance(ch.get(c), dict)]
    return max([t for t in stamps if t is not None], default=0.0)


_ALIAS = re.compile(r"^acct-[0-9a-f]{8}$")


def scrub_aliases(store: Store) -> int:
    """Remove the old per-account alias from the event log and the inventory (it was an unsalted hash of the WoW
    account folder's name, so it could be reversed; nothing reads it). Idempotent; returns files rewritten."""
    n = 0
    d = store.root / "ledger" / "events"
    for f in sorted(d.glob("*.jsonl")) if d.exists() else []:
        rel = f.relative_to(store.root).as_posix()
        rows = store.read_jsonl(rel)
        if not any(_ALIAS.match(str(r.get("account", ""))) for r in rows):
            continue
        for r in rows:
            if _ALIAS.match(str(r.get("account", ""))):
                r.pop("account")
        tmp = f.with_suffix(".jsonl.tmp")
        tmp.write_text("".join(json.dumps(r, sort_keys=True) + "\n" for r in rows), encoding="utf-8")
        os.replace(tmp, f)
        n += 1
    inv = store.read_json("ledger/inventory.json", None)
    if isinstance(inv, dict) and any("account" in (c or {}) for c in (inv.get("chars") or {}).values()):
        for c in inv["chars"].values():
            if isinstance(c, dict):
                c.pop("account", None)
        store.write_json("ledger/inventory.json", inv)
        n += 1
    return n


def _append_inbox(store: Store, rows: list[dict]) -> int:
    """Append decisions to the shared inbox (data branch inbox/decisions.jsonl), skipping uids already there."""
    from .inbox import append

    return append(store, rows) if rows else 0


def _merge_decisions(store: Store, decisions) -> int:
    """Quest Log clicks from the addon (WowGoldDB.decisions) -> inbox rows. Unknown kinds/actions are dropped."""
    if isinstance(decisions, dict):  # a Lua array with holes parses as a dict
        decisions = [decisions[k] for k in sorted(decisions, key=lambda k: float(k) if str(k).lstrip("-").isdigit() else 0)]
    if not isinstance(decisions, list):
        return 0
    rows = []
    for n, d in enumerate(decisions, 1):
        if not isinstance(d, dict):
            continue
        kind, action, target = d.get("kind"), d.get("action"), d.get("target")
        if kind not in DECISION_ACTIONS or action not in DECISION_ACTIONS[kind] or not target:
            continue
        at = _event_time(d.get("at"))      # nan, inf or milliseconds would stop the whole file
        if at is None:
            continue
        at = int(at)
        by = str(d.get("by") or "?")
        uid = str(d.get("uid") or "")
        if not _ADDON_UID.match(uid):
            uid = f"addon:{by}:{at}:{n}"
        row = {"uid": uid, "source": "addon", "at": datetime.fromtimestamp(at, tz=timezone.utc).isoformat(),
               "kind": kind, "target": str(target), "action": action, "by": by}
        t = d.get("terms")
        if kind == "wager" and isinstance(t, dict):
            # what the card showed when he clicked (the addon's own numbers): e entry, t target, by, ph chance, q size
            terms = clean_terms({"entry": t.get("e"), "target": t.get("t"), "by": t.get("by"), "p_hit": t.get("ph"),
                                 "qty": t.get("q")})
            if terms:
                row["terms"] = terms
        if kind == "wager" and action == "place" and d.get("via") in ("buy", "ask"):
            # how the addon placed it: "buy", by buying through its auction house wager search; "ask", from the
            # row's Place after a buy of the card's item (WagerBuy.lua)
            row["via"] = d["via"]
        rows.append(row)
    return _append_inbox(store, rows)


def _iso_seconds(v) -> float:
    try:
        dt = datetime.fromisoformat(str(v).replace("Z", "+00:00"))
    except (TypeError, ValueError):
        return 0.0
    return (dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)).timestamp()


def _merge_vendor(store: Store, vendor) -> tuple[int, int]:
    """Merchant prices the game client reported (WowGoldDB.vendor[id] = {p, t, c}) -> static/vendor_sell_client.json
    as {"<id>": {"sell", "seen", "by"}} (+ "was" when the price changed). Newest wins. Returns (new, changed)."""
    if not isinstance(vendor, dict) or not vendor:
        return 0, 0
    cur = store.read_json(VENDOR_CLIENT, {}) or {}
    new = changed = touched = 0
    for k, e in vendor.items():
        if not isinstance(e, dict):
            continue
        item, price, t = _count(k), _count(e.get("p")), _event_time(e.get("t"))
        if not item or price is None or t is None:
            continue
        key = str(item)
        row = {"sell": price, "seen": datetime.fromtimestamp(t, tz=timezone.utc).isoformat(timespec="seconds"),
               "by": str(e.get("c") or "?")}
        old = cur.get(key)
        if not isinstance(old, dict):
            cur[key] = row
            new += 1
            continue
        old_t = _iso_seconds(old.get("seen"))
        if t <= old_t:
            continue
        if old.get("sell") != price:
            cur[key] = {**row, "was": old.get("sell")}
            changed += 1
        elif t - old_t >= VENDOR_RESEEN_DAYS * 86400:
            cur[key] = {**row, **({"was": old["was"]} if "was" in old else {})}
            touched += 1
    if new or changed or touched:
        _write_vendor_client(store, cur)
    return new, changed


def _write_vendor_client(store: Store, data: dict) -> None:
    """One item per line (sorted by id) so the data branch diffs stay small."""
    p = store.root / VENDOR_CLIENT
    p.parent.mkdir(parents=True, exist_ok=True)
    keys = sorted(data, key=lambda k: int(k) if str(k).isdigit() else 0)
    body = ",\n".join(f"{json.dumps(str(k))}: {json.dumps(data[k], sort_keys=True, separators=(',', ':'))}" for k in keys)
    tmp = p.with_suffix(p.suffix + ".tmp")
    tmp.write_text("{\n" + body + "\n}\n" if keys else "{}\n", encoding="utf-8")
    os.replace(tmp, p)


def _merge_client_items(store: Store, items) -> int:
    """Names the addon got from the game client. They replace offline (Classic dataset) entries and lines that carry
    no name (the API's "missing" marker), never API ones.

    Until Dec 5 a "missing" line counted as known: the item API has none of Forever's new gear, so it said "missing"
    first, and every name the addon later read for those items was dropped. 219 items the addon had named (about
    7,300g a day traded on house 114, the Forever-only gear and recipes the scouting reports could not see) stayed
    "item N" on every screen."""
    from .metadata import client_item

    if not isinstance(items, dict) or not items:
        return 0
    meta = store.load_items_meta()
    rows = []
    for k, c in items.items():
        try:
            i = int(k)
        except (TypeError, ValueError):
            continue
        if not isinstance(c, dict) or not isinstance(c.get("n"), str) or not c["n"].strip():
            continue
        cur = meta.get(i)
        if (cur is None or not cur.get("name") or cur.get("source") == "wow-classic-items"
                or (cur.get("source") == "client" and cur.get("name") != c.get("n"))):
            rows.append(client_item(i, c))
    return store.add_items_meta(rows) if rows else 0


def _finite(v) -> float | None:
    """A real number from the addon's file (an int, a float, or digits as text), or None: never a bool, nan or inf."""
    if isinstance(v, bool):
        return None
    if isinstance(v, str):
        try:
            v = float(v.strip())
        except ValueError:
            return None
    if isinstance(v, (int, float)) and math.isfinite(v):
        return float(v)
    return None


def _count(v) -> int | None:
    """A whole number of 0 or more (copper, units, a time), or None for anything else."""
    f = _finite(v)
    return int(f) if f is not None and f >= 0 else None


XP_KEYS = ("xp", "xpMax", "xpRested")


def _ids(d) -> dict:
    """A Lua table keyed by numbers ({[1] = ...}, or a list when its keys run 1..n) as {int: value}."""
    if isinstance(d, list):
        return {i + 1: v for i, v in enumerate(d) if v is not None}
    if isinstance(d, dict):
        return {int(k): v for k, v in d.items() if isinstance(k, int) or (isinstance(k, str) and k.isdigit())}
    return {}


def _sheet_gear(raw) -> dict:
    out = {}
    for slot, g in _ids(raw).items():
        if not isinstance(g, dict) or _count(g.get("i")) is None or not 1 <= slot <= 19:
            continue
        row = {"item": _count(g["i"])}
        if isinstance(g.get("n"), str) and g["n"].strip():
            row["name"] = g["n"][:80]
        for k, name in (("e", "enchant"), ("h", "healing"), ("il", "ilvl"), ("q", "quality"), ("d", "dur"),
                        ("dm", "dur_max")):
            if _count(g.get(k)) is not None:
                row[name] = _count(g[k])
        out[str(slot)] = row
    return out


def _sheet_talents(raw) -> dict | None:
    if not isinstance(raw, dict):
        return None
    trees = []
    for _, t in sorted(_ids(raw.get("tabs")).items()):
        if not isinstance(t, dict):
            continue
        ranks = t.get("r") if isinstance(t.get("r"), dict) else {}
        trees.append({"name": str(t.get("n") or "?")[:40], "points": _count(t.get("p")) or 0,
                      "ranks": {str(k)[:60]: _count(v) for k, v in ranks.items() if _count(v)}})
    if not trees:
        return None
    out = {"trees": trees, "free": _count(raw.get("free")), "spent": sum(t["points"] for t in trees)}
    if isinstance(raw.get("specs"), (dict, list)):
        # Forever's two talent groups (addon 0.11.0, Traits.lua): each with its own trees and export string
        from .questlog import clean_specs

        specs = clean_specs(raw["specs"], lambda spec: _sheet_talents({k: v for k, v in spec.items() if k != "specs"}))
        if specs:
            out["specs"], out["active"] = specs, _count(raw.get("g"))
    return out


def _sheet_currency(raw) -> dict:
    out = {}
    for cid, c in _ids(raw).items():
        if isinstance(c, dict) and _count(c.get("q")) is not None:
            out[str(cid)] = {"name": str(c.get("n") or "")[:60] or None, "quantity": _count(c["q"]),
                             **({"max": _count(c["m"])} if _count(c.get("m")) else {})}
    return out


def _sheet_legacy(raw) -> dict | None:
    """Legacy points (addon 0.9.2): earned on the account, the points that exist, unspent and spent on this
    character, and what each of the three trees holds."""
    if not isinstance(raw, dict):
        return None
    out = {name: _count(raw.get(k)) for k, name in (("e", "earned"), ("max", "max"), ("q", "unspent"), ("s", "spent"))
           if _count(raw.get(k)) is not None}
    trees = {str(t): _count(v) for t, v in _ids(raw.get("t")).items() if _count(v) is not None}
    if trees:
        out["trees"] = trees
    return out or None


ACH_MAX, ACH_MISSING_MAX = 2500, 60


def _ach_day(v) -> str | None:
    """The addon's "year-month-day" as the client gives it (the year as 26 or 2026) -> YYYY-MM-DD."""
    m = re.fullmatch(r"(\d{1,4})-(\d{1,2})-(\d{1,2})", v) if isinstance(v, str) else None
    if not m:
        return None
    y, mo, d = (int(x) for x in m.groups())
    y += 2000 if y < 100 else 0
    return f"{y:04d}-{mo:02d}-{d:02d}" if 1 <= mo <= 12 and 1 <= d <= 31 else None


def _sheet_ach(raw) -> dict | None:
    """Achievements (addon 0.9.2): {cats {id: {name, parent}}, list {id: {name, cat, done (on the account), mine
    (earned by this character), points (Legacy points), on, criteria [done, total], missing [{name, have, need}]}}}."""
    if not isinstance(raw, dict):
        return None
    cats = {}
    for cid, c in _ids(raw.get("cats")).items():
        if isinstance(c, dict):
            cats[str(cid)] = {"name": str(c.get("n") or "")[:60] or None,
                              **({"parent": int(_finite(c["p"]))} if _finite(c.get("p")) is not None else {})}
    rows = {}
    for aid, a in sorted(_ids(raw.get("a")).items())[:ACH_MAX]:
        if not isinstance(a, dict):
            continue
        row: dict = {"name": str(a.get("n") or "")[:80] or None, "done": bool(_count(a.get("d"))),
                     "mine": bool(_count(a.get("me")))}
        if _count(a.get("c")) is not None:
            row["cat"] = _count(a["c"])
        if _count(a.get("lp")):
            row["points"] = _count(a["lp"])
        if _ach_day(a.get("on")):
            row["on"] = _ach_day(a["on"])
        k = a.get("k")
        k = [k.get(1, k.get("1")), k.get(2, k.get("2"))] if isinstance(k, dict) else k
        if isinstance(k, list) and len(k) == 2 and all(_count(x) is not None for x in k):
            row["criteria"] = [_count(k[0]), _count(k[1])]
        missing = []
        for _, m in sorted(_ids(a.get("m")).items())[:ACH_MISSING_MAX]:
            if isinstance(m, dict) and isinstance(m.get("n"), str) and m["n"].strip():
                missing.append({"name": m["n"][:80], **({"have": _count(m.get("q")) or 0, "need": _count(m["r"])}
                                                        if _count(m.get("r")) else {})})
        if missing:
            row["missing"] = missing
        rows[str(aid)] = row
    return {"cats": cats, "list": rows} if rows else None


def _sheet_explored(raw) -> dict:
    """Explored zones (addon 0.9.2): {zone map id: {name, areas uncovered on its map}}."""
    out = {}
    for mid, z in _ids(raw).items():
        if isinstance(z, dict) and _count(z.get("o")) is not None:
            out[str(mid)] = {"name": str(z.get("n") or "")[:60] or None, "areas": _count(z["o"])}
    return out


SHEET = {"gear": _sheet_gear, "talents": _sheet_talents, "currency": _sheet_currency, "legacy": _sheet_legacy,
         "ach": _sheet_ach, "explored": _sheet_explored}


def _merge_sheet(merged: dict, ch: dict) -> None:
    """The character sheet (addon 0.4.0, Character.lua): gear, talents and currencies, and from 0.9.2 Legacy points,
    achievements and explored zones, each as of its own time (gearAt, talentsAt, currencyAt, legacyAt, achAt,
    exploredAt), the newest reading winning. sheetApi says which client calls answered."""
    for k, clean in SHEET.items():
        at = _finite(ch.get(f"{k}At"))
        if at is None or at < (_finite(merged.get(f"{k}At")) or 0) or ch.get(k) is None:
            continue
        v = clean(ch[k])
        if v:
            merged[k], merged[f"{k}At"] = v, at
    api = ch.get("sheetApi")
    if isinstance(api, dict):
        merged["sheetApi"] = {str(k): str(v)[:60] for k, v in api.items() if isinstance(v, str)}


def _merge_char(merged: dict, ch: dict, written: float | None = None) -> None:
    """One character's upload into its merged entry. The file is text that a half-finished write (or a hand) can get
    wrong, so every number is checked: a bad one is left out, never the whole character or the whole file.

    `written`: the file's writtenAt, the time the game last saved it (at logout or /reload: the game writes addon data
    at no other time, so a save can be hours older than the upload). It is kept as `savedAt`, the newest save that
    reached this character, and it gates the readings that carry no time of their own (level, professions,
    recipes): with two uploads (the Mac's and the PC's copies of one account), the older save never takes them back.
    Dec 14: a save from before a session showed Enchanting 120 when he was at 150, and nothing said it was old."""
    for k in ("name", "realm", "faction", "class", "race"):
        # an empty name or realm says nothing (Forever's GetRealmName() has answered ""): it never replaces one
        # already known
        if isinstance(ch.get(k), str) and ch[k].strip():
            merged[k] = ch[k]
    written = written if written and written > 0 else None
    if written is not None and written >= (_finite(merged.get("savedAt")) or 0):
        merged["savedAt"] = written
    # a reading without a time of its own is as old as its save: an older save (or one without writtenAt, after a
    # newer one) never replaces it
    fresh = (written or 0) >= (_finite(merged.get("profsAt")) or 0)
    level = _count(ch.get("level"))
    level_at = _finite(ch.get("xpAt")) or written or 0
    if level is not None and level_at >= (_finite(merged.get("levelAt")) or 0):
        merged["level"] = level
        if level_at:
            merged["levelAt"] = level_at
    money, money_at = _count(ch.get("money")), _finite(ch.get("moneyAt")) or 0
    if money is not None and money_at >= (_finite(merged.get("moneyAt")) or 0):
        merged["money"], merged["moneyAt"] = money, (ch.get("moneyAt") if money_at else 0)
    # level and XP as of xpAt; reputations as of repsAt ({faction id: {n name, s standing 1-8, v value, lo, hi}}):
    # the newest reading wins, so an older upload can't take them back
    if isinstance(ch.get("xpAt"), (int, float)) and ch["xpAt"] >= (merged.get("xpAt") or 0):
        for k in XP_KEYS:
            if isinstance(ch.get(k), (int, float)) and not isinstance(ch.get(k), bool):
                merged[k] = int(ch[k])
            else:
                merged.pop(k, None)
        merged["xpAt"] = ch["xpAt"]
    reps = ch.get("reps")
    if isinstance(reps, dict) and isinstance(ch.get("repsAt"), (int, float)) and ch["repsAt"] >= (merged.get("repsAt") or 0):
        merged["reps"] = {str(int(k)): {"name": r.get("n"), "standing": int(r["s"]), "value": int(r["v"]),
                                        **({"min": int(r["lo"])} if isinstance(r.get("lo"), (int, float)) else {}),
                                        **({"max": int(r["hi"])} if isinstance(r.get("hi"), (int, float)) else {})}
                          for k, r in reps.items()
                          if isinstance(k, (int, float)) or str(k).isdigit()
                          if isinstance(r, dict) and isinstance(r.get("s"), (int, float)) and isinstance(r.get("v"), (int, float))}
        merged["repsAt"] = ch["repsAt"]
    _merge_sheet(merged, ch)
    questlog_mod.merge(merged, ch)      # the quest log and the rest of the character (addon 0.11.0)
    # the trainers' windows he opened (addon 0.10.0, Trainer.lua): the newer reading of each trainer wins
    from .training import merge as merge_trainers
    merge_trainers(merged, ch.get("trainers"))
    for k in ("professions", "recipes"):
        if ch.get(k) and fresh:
            merged[k] = ch[k]
    if fresh and written and ch.get("professions"):
        merged["profsAt"] = written
    dq = ch.get("dungeonQuests")
    if isinstance(dq, dict):
        dq = list(dq.values())
    if isinstance(dq, list) and dq:
        # the dungeon quests Dungeon Journal knows he has done (ids): a turn-in with one of these is a dungeon's quest
        merged["dungeonQuests"] = sorted({int(q) for q in dq if isinstance(q, (int, float)) and not isinstance(q, bool)})
    ll, ll_at = ch.get("levelLog"), _finite(ch.get("levelLogAt"))
    if isinstance(ll, (dict, list)) and ll_at is not None and ll_at >= (_finite(merged.get("levelLogAt")) or 0):
        # RestedXP's per-level record (addon 0.9.0): /played seconds at the level's start and end, XP by zone
        def zones(v):
            return {str(z)[:60]: int(x) for z, x in (v.items() if isinstance(v, dict) else [])
                    if _finite(x) is not None}
        rows = ll.items() if isinstance(ll, dict) else enumerate(ll, 1)
        merged["levelLog"] = {str(int(k)): {"s": _finite(v.get("s")), "f": _finite(v.get("f")),
                                            "ws": _finite(v.get("ws")), "wf": _finite(v.get("wf")), "mob": zones(v.get("mob")),
                                            "quest": zones(v.get("quest"))}
                              for k, v in rows if isinstance(v, dict) and (isinstance(k, int) or str(k).isdigit())}
        merged["levelLogAt"] = ll_at
    if isinstance(merged.get("professions"), (list, dict)):
        # a list of tables (a Lua array with a hole parses as a dict): anything else in it is left out, as the
        # readers below do (farming.training_prompts read a word there as a table and stopped the farming step)
        profs = merged["professions"]
        merged["professions"] = [p for p in (profs.values() if isinstance(profs, dict) else profs) if isinstance(p, dict)]
    elif "professions" in merged:
        merged.pop("professions")
    if merged.get("professions") and isinstance(merged.get("recipes"), dict):
        # recipes under a profession he doesn't have: someone else's window (a link in chat, an NPC crafter) that an
        # addon before 0.4.0 read as his, or a profession dropped since (an alt showed 78 Enchanting recipes, Dec 14)
        mine = {p.get("name") for p in merged["professions"]}
        merged["recipes"] = {k: v for k, v in merged["recipes"].items() if k in mine}
    if isinstance(ch.get("cooldowns"), dict):
        cds = merged.setdefault("cooldowns", {})
        cds.update({r: t for r, t in ch["cooldowns"].items() if _finite(t) is not None})
    for c in CONTAINERS:
        new = ch.get(c)
        if not isinstance(new, dict):
            continue
        if (_finite(new.get("at")) or 0) < (_finite((merged.get(c) or {}).get("at")) or 0):
            continue
        if c == "auctions":
            lst = new.get("list") or []
            if isinstance(lst, dict):     # a Lua array with holes parses as a dict
                lst = list(lst.values())
            merged[c] = {"at": new.get("at"), "list": [a for a in map(_auction, lst) if a]}
            continue
        items = new.get("items") or {}
        if not isinstance(items, dict):  # an empty Lua table parses as a list
            items = {}
        counts = {str(k): _count(v) for k, v in items.items()}
        merged[c] = {"at": new.get("at"), "items": {k: v for k, v in counts.items() if v is not None},
                     **({"money": _count(new.get("money")) or 0} if c == "mail" else {}),
                     **({k: _count(new[k]) for k in ("slots", "free") if _count(new.get(k)) is not None}
                        if c == "bags" else {})}
        if c in ("bags", "bank") and new.get("boundv"):
            # soulbound units (the addon reads the client's isBound): kept, never sold. An empty Lua table is a list.
            bound = new.get("bound") if isinstance(new.get("bound"), dict) else {}
            merged[c]["bound"] = {str(k): n for k, n in ((k, _count(v)) for k, v in bound.items()) if n}
        exp = new.get("expires") if c == "mail" else None
        if isinstance(exp, dict):   # when each item's mail runs out (an auction's mail is deleted then)
            merged[c]["expires"] = {str(k): _count(v) for k, v in exp.items() if _count(v)}


def _auction(a) -> dict | None:
    """One of his listings as the addon read it, its numbers checked; None when it names no item."""
    if not isinstance(a, dict) or not _count(a.get("item")):
        return None
    out = dict(a, item=_count(a["item"]))
    for k in ("qty", "unit", "buyout", "bid"):
        if k in out:
            v = _count(out[k])
            if v is None:
                out.pop(k)
            else:
                out[k] = v
    return out


# A logged time must be Unix seconds in a sane range. One in milliseconds, a negative or a non-finite one cannot be
# placed in a month, and a single such row used to stop the whole file (its characters and every later event) on
# every sync.
_T_MIN, _T_MAX = 1_000_000_000, 4_102_444_800    # 2001 to 2100
# the log fields the addon writes as numbers (WowGold.lua WG:Log and its callers; Flips.lua)
_EVENT_NUMBERS = ("item", "qty", "unit", "total", "net", "gross", "cut", "deposit", "bid", "buyout", "count", "vendor",
                  "cost", "dur", "delay")


def _event_time(v) -> float | None:
    t = _finite(v)
    return t if t is not None and _T_MIN <= t < _T_MAX else None


def _merge_events(store: Store, events: list, account: str, stats: dict | None = None, folder: str = "events",
                  keyfn=None) -> int:
    if not isinstance(events, list):
        events = list(events.values()) if isinstance(events, dict) else []
    keyfn = keyfn or _event_key
    by_month: dict[str, list[tuple[float, dict]]] = {}
    skipped = 0
    for e in events:
        if not isinstance(e, dict) or "t" not in e:
            continue
        t = _event_time(e["t"])
        if t is None:
            skipped += 1
            continue
        e = dict(e)                                  # its "t" stays as written: the key is made from it
        e["key"] = keyfn(e)
        month = datetime.fromtimestamp(t, tz=timezone.utc).strftime("%Y-%m")
        by_month.setdefault(month, []).append((t, e))
    if skipped:
        log.warning("ingest: %d log rows with an unreadable time were left out", skipped)
        if stats is not None:
            stats["events_skipped"] = stats.get("events_skipped", 0) + skipped
    n = 0
    for month, evs in by_month.items():
        rel = f"ledger/{folder}/{month}.jsonl"
        known = {r.get("key") for r in store.read_jsonl(rel) if isinstance(r, dict)}
        # keep order and drop duplicates within the batch
        seen, uniq = set(), []
        for _, e in sorted(evs, key=lambda x: x[0]):
            if e["key"] not in known and e["key"] not in seen:
                seen.add(e["key"])
                uniq.append(e)
        n += store.append_jsonl(rel, uniq)
    return n


def load_events(store: Store, months: int = 6) -> pd.DataFrame:
    d = store.root / "ledger" / "events"
    if not d.exists():
        return pd.DataFrame()
    rows = []
    for f in sorted(d.glob("*.jsonl"))[-months:]:
        rows.extend(store.read_jsonl(f.relative_to(store.root).as_posix()))
    if not rows:
        return pd.DataFrame()
    raw = pd.DataFrame([r for r in rows if isinstance(r, dict)])
    if raw.empty or "t" not in raw:
        return pd.DataFrame()
    # a row whose time can't be read (hand-edited, or logged before ingest checked) is left out: it must not be the
    # reason every step that reads the log fails
    t = pd.to_numeric(raw["t"], errors="coerce")
    ok = t.notna() & (t >= _T_MIN) & (t < _T_MAX)
    if not ok.all():
        log.warning("events: %d rows with an unreadable time left out", int((~ok).sum()))
        raw = raw[ok].assign(t=t[ok]).reset_index(drop=True)
        if raw.empty:
            return pd.DataFrame()
    # the addon writes these fields as numbers: one written otherwise (a hand-edited or damaged upload: "x" for a
    # total, "fish" for an item, 1e300) is read as unknown, as a missing field is. A word there stopped the portfolio,
    # bets, plan and farming steps (float("x"), "x" > 0, int("fish"); fuzz, Dec 2, 2026)
    for c in _EVENT_NUMBERS:
        if c in raw and raw[c].dtype == object:
            raw[c] = pd.to_numeric(raw[c], errors="coerce")
        if c in raw and pd.api.types.is_float_dtype(raw[c]):
            raw[c] = raw[c].where(raw[c].abs() < 1e15)       # inf, and numbers no field of a real row holds
    # names the log knows, read before the duplicate "Auction won" rows are dropped (they are the ones with a name)
    names = {}
    if "item" in raw and "name" in raw:
        named = raw[raw["item"].notna() & raw["name"].notna()]
        names = {int(i): str(n) for i, n in zip(named["item"], named["name"]) if isinstance(n, str) and n}
    df = normalize_events(raw)
    twins, repeats = df.attrs.get("won_twins", []), df.attrs.get("repeat_buys", [])
    df["ts"] = pd.to_datetime(df["t"], unit="s", utc=True)
    df = df.sort_values("ts").reset_index(drop=True)
    df.attrs["won_twins"] = twins
    df.attrs["repeat_buys"] = repeats
    df.attrs["names"] = names
    return df


def load_income(store: Store, kind: str, months: int = 3) -> pd.DataFrame:
    """One of his income logs (`INCOME`: loot, money, quests, progress), oldest first, with `ts` (UTC)."""
    d = store.root / "ledger" / INCOME[kind]
    if not d.exists():
        return pd.DataFrame()
    rows = []
    for f in sorted(d.glob("*.jsonl"))[-months:]:
        rows.extend(store.read_jsonl(f.relative_to(store.root).as_posix()))
    if not rows:
        return pd.DataFrame()
    df = pd.DataFrame(rows)
    df["ts"] = pd.to_datetime(pd.to_numeric(df["t"], errors="coerce"), unit="s", utc=True)
    return df.dropna(subset=["ts"]).sort_values("ts").reset_index(drop=True)


def repeat_buys(df: pd.DataFrame) -> list:
    """Index labels of "buy" rows that repeat an auction already logged as bought by the same character. The addon's
    PlaceBid hook logs each click, and one auction can be bought only once: a second click on it (the listing already
    his, or gone, so its item often reads empty) is not a second purchase. Dec 17: 39 such rows since Nov 28, 29 of
    them with no item; Lesser Mana Oil on Dec 14 read 17 bought for 2g 37s when 14 reached his bags (one auction
    logged three times). The row kept is the first, and one that names its item before one that doesn't."""
    if df is None or df.empty or "e" not in df or "id" not in df:
        return []
    b = df[(df["e"] == "buy") & df["id"].notna()]
    if b.empty:
        return []
    order = b.assign(_t=pd.to_numeric(b.get("t"), errors="coerce"), _noitem=b["item"].isna() if "item" in b else True)
    order = order.sort_values(["_t", "_noitem"], kind="stable")
    who = order["c"].astype(str) if "c" in order else pd.Series("", index=order.index)
    dup = pd.DataFrame({"c": who, "id": order["id"].astype(str)}, index=order.index).duplicated(keep="first")
    return list(order.index[dup.to_numpy()])


def won_twins(df: pd.DataFrame, hours: int = 30 * 24) -> set:
    """Keys of "Auction won" mail invoices that repeat a purchase the addon already logged at the auction house.
    Forever's AH logs a commodity buy when you click and then mails an invoice for the same units, so counting both
    doubled his purchases (Nov 28: 500 Thorium Shells and 80 Small Eggs became two wagers each, and the War Chest's
    exposure 7g 56s instead of 3g 78s). A twin has the same character, item, quantity and total and is read within
    `hours` after the buy (an "Auction won" mail can wait 30 days in the mailbox); each buy absorbs one invoice. An
    invoice with no logged buy (a bid won later) still counts."""
    if df is None or df.empty or "e" not in df or "key" not in df:
        return set()
    t = pd.to_numeric(df.get("t"), errors="coerce")
    buys: dict[tuple, list[float]] = {}
    for i, r in df[df["e"] == "buy"].iterrows():
        k = (r.get("c"), r.get("item"), r.get("qty"), r.get("total"))
        buys.setdefault(k, []).append(float(t[i]))
    out = set()
    for i, r in df[df["e"] == "won"].sort_values("t").iterrows():
        ts = buys.get((r.get("c"), r.get("item"), r.get("qty"), r.get("total"))) or []
        hit = next((b for b in sorted(ts) if 0 <= float(t[i]) - b <= hours * 3600), None)
        if hit is not None:
            ts.remove(hit)
            out.add(r["key"])
    return out


def wager_key(wid) -> str:
    """A wager without its day: `event:15997:2026-11-28` and its re-issue `event:15997:2026-11-29` are one wager (the
    kind and item, or the scout id, the way wagers.apply_decisions matches a decision to a re-issued card)."""
    return ":".join(str(wid or "").split(":")[:2])


def _wager_item(wid) -> int | None:
    """The item of a card id shaped kind:item:day (event:6889:2026-11-28); None for scout and Gladiator ids."""
    parts = str(wid or "").split(":")
    return int(parts[1]) if len(parts) >= 2 and parts[1].isdigit() else None


def _ts(v) -> pd.Timestamp | None:
    try:
        t = pd.Timestamp(str(v))
    except (TypeError, ValueError):
        return None
    if pd.isna(t):
        return None
    return t.tz_localize("UTC") if t.tzinfo is None else t.tz_convert("UTC")


def load_placed_terms(path: Path) -> dict[str, dict]:
    """ledger/placed_terms.yaml on main: {wager id: {entry, target, by, p_hit}} for cards placed before the click
    carried its own terms (the first two wagers, Nov 28)."""
    raw = load_yaml(path, {}) or {}
    return {str(k): dict(v) for k, v in (raw.get("placed") or {}).items() if isinstance(v, dict)}


def load_exits(path: Path) -> dict[str, dict]:
    """ledger/exits.yaml on main: {wager id: {decided, note}} for wagers the owner decided to close early. Matched to
    a bet by its wager without the day, like a placed decision."""
    raw = load_yaml(path, {}) or {}
    return {wager_key(k): dict(v, wager=str(k)) for k, v in (raw.get("exits") or {}).items() if isinstance(v, dict)}


def clean_terms(t) -> dict | None:
    """A card's terms as shown at the click: {entry, target, by (YYYY-MM-DD), p_hit, qty}. Only sane numbers pass (the
    addon's SavedVariables are a text file anyone can edit)."""
    if not isinstance(t, dict):
        return None
    out = {}
    for k in ("entry", "target", "qty"):
        v = t.get(k)
        if isinstance(v, (int, float)) and not isinstance(v, bool) and 0 < v < 10 ** 9:
            out[k] = int(round(v))
    p = t.get("p_hit")
    if isinstance(p, (int, float)) and not isinstance(p, bool) and 0 <= p <= 1:
        out["p_hit"] = round(float(p), 3)
    by = t.get("by")
    if isinstance(by, (int, float)) and not isinstance(by, bool) and by > 10 ** 9:
        by = datetime.fromtimestamp(float(by), tz=timezone.utc).strftime("%Y-%m-%d")
    if isinstance(by, str) and re.match(r"^\d{4}-\d{2}-\d{2}", by):
        out["by"] = by[:10]
    return out if out.get("target") else None


def placed_decision(bet: dict, decisions: list[dict] | None, before_h: float = 72, after_h: float = 24) -> dict | None:
    """The card the owner placed for this purchase: a 'place' decision on a card of the same item (or on the same
    scout wager), clicked from 72 hours before the purchase to a day after it; the nearest one in time. He buys
    first and clicks Place a few seconds later, or places a card and buys the next day."""
    when = _ts(bet.get("opened"))
    if when is None or not decisions:
        return None
    best, gap = None, None
    for d in decisions:
        if d.get("action") != "place":
            continue
        wid = d.get("wager")
        if _wager_item(wid) != int(bet.get("item") or 0) and wager_key(wid) != wager_key(bet.get("suggestion")):
            continue
        at = _ts(d.get("at"))
        if at is None:
            continue
        h = (at - when).total_seconds() / 3600
        if -before_h <= h <= after_h and (gap is None or abs(h) < gap):
            best, gap = d, abs(h)
    return best


def _with_placed(bet: dict, decisions: list[dict] | None, legacy: dict[str, dict] | None) -> dict:
    """The bet with the card he placed: its id and, when they are known, the terms that card showed at the click
    (target, date, chance). Without a placed card it stays linked to the suggestion it matched."""
    d = placed_decision(bet, decisions)
    if d is None:
        return bet
    b = dict(bet, suggestion=str(d.get("wager")), placed_at=d.get("at"))
    kind = str(d.get("wager") or "").split(":")[0]
    if kind:
        b["kind"] = kind
    terms = clean_terms(d.get("terms")) or clean_terms((legacy or {}).get(str(d.get("wager"))))
    if terms:
        b["target"], b["terms"] = terms["target"], "placed"
        if terms.get("by"):
            b["target_date"] = terms["by"]
        for k, src in (("p_hit", "p_hit"), ("card_entry", "entry"), ("card_qty", "qty")):
            if terms.get(src) is not None:
                b[k] = terms[src]
    return b


LINK_MODES = ("window", "placed_only")


def link_mode(settings) -> str:
    """capital.link: which purchases are play-money wagers. "window" (the default, as since Nov 28): any purchase of
    an item a card named in the 72 hours before it. "placed_only": only a purchase he placed a card for (Place in
    the addon or ✅ on Discord, both in ledger/wager_decisions.jsonl); any other purchase is a plain purchase
    (ledger.recent_purchases: shown with what he paid, never told to sell at a loss). Arena audit, Dec 14, P1."""
    v = str((settings.get("capital.link", "window") if hasattr(settings, "get") else None) or "window").strip()
    return v if v in LINK_MODES else "window"


def card_limits(store: Store, months: int = 6) -> dict[str, int]:
    """{card id: the card's "buy at X or less"} from the paper log (learn/paper: `entry`, or `entry_max` for scout and
    Arena cards): the limit a purchase linked to that card is graded against (arena audit P3)."""
    out: dict[str, int] = {}
    pdir = store.root / "learn" / "paper"
    if not pdir.exists():
        return out
    for f in sorted(pdir.glob("*.jsonl"))[-months:]:
        for r in store.read_jsonl(f.relative_to(store.root).as_posix()):
            v = r.get("entry", r.get("entry_max"))
            if r.get("id") and isinstance(v, (int, float)) and not isinstance(v, bool) and v > 0:
                out.setdefault(str(r["id"]), int(round(float(v))))
    return out


def load_autobets(store: Store, events: pd.DataFrame | None, decisions: list[dict] | None = None,
                  legacy_terms: dict[str, dict] | None = None, exits: dict[str, dict] | None = None,
                  link: str = "window", max_per_bet: int | None = None,
                  limits: dict[str, int] | None = None) -> list[dict]:
    """Purchases linked to suggestions, without the ones linked from a duplicate "Auction won" invoice. Each carries
    what it really cost (`cost`: the purchase's total, the "Amount Paid" of its mail; rows from before Nov 28 kept
    only a per-unit price rounded down, 46c short on 80 Small Eggs) and, with `decisions`, the card the owner placed
    for it with the terms that card showed at the click (the first two bets were linked to whichever suggestion had
    been logged last, with other targets than the cards he clicked).

    `link` (capital.link, `link_mode`): "placed_only" keeps only the purchases a placed card matches; the others are
    plain purchases. There the buys of one placed card are one wager (`wager_id`, the card and its click): each of
    them carries the wager's `wager_cost` and `wager_buys`, and `over_cap`, what the wager took over `max_per_bet`
    (the 1g a wager may take: 20 writ rows for one card were 20 wagers to the cap; audit A8).
    `limits` ({card id: limit}, `card_limits`; None: off): each purchase gets `card_limit`, the "buy at X or less" of
    the card it is linked to (the terms at the click for a card he placed): arena audit P3."""
    # a duplicate "Auction won" invoice, or a second click on an auction already logged as bought (repeat_buys)
    twins = set((events.attrs.get("won_twins") if events is not None else None) or [])
    twins |= set((events.attrs.get("repeat_buys") if events is not None else None) or [])
    totals = {}
    if events is not None and not events.empty and "key" in events and "total" in events:
        tot = pd.to_numeric(events["total"], errors="coerce")
        totals = {k: float(v) for k, v in zip(events["key"], tot) if pd.notna(v) and v > 0}
    out = []
    for b in store.read_jsonl("ledger/autobets.jsonl"):
        if b.get("event_key") in twins:
            continue
        b = dict(b)
        if b.get("cost") is None and b.get("event_key") in totals:
            b["cost"] = int(round(totals[b["event_key"]]))
        if b.get("terms") != "placed":
            b = _with_placed(b, decisions, legacy_terms)
        if link == "placed_only":
            if not b.get("placed_at") and b.get("terms") != "placed":
                continue        # no card he placed: a plain purchase (recent_purchases), not play money
            b["wager_id"] = f"{wager_key(b.get('suggestion'))}@{str(b.get('placed_at') or b.get('opened') or '')[:19]}"
        if limits is not None:
            lim = b.get("card_entry") or limits.get(str(b.get("suggestion")))
            if lim:
                b["card_limit"] = int(lim)
        ex = (exits or {}).get(wager_key(b.get("suggestion")))
        if ex:      # he decided to close it early (ledger/exits.yaml): no longer held for its target
            b["exit"] = str(ex.get("decided") or "")[:10] or True
        out.append(b)
    if link == "placed_only":
        groups: dict[str, list[dict]] = {}
        for b in out:
            groups.setdefault(b["wager_id"], []).append(b)
        for bs in groups.values():
            total = sum(int(round(float(b["cost"]))) if b.get("cost") is not None else bet_cost(b) for b in bs)
            for b in bs:
                b["wager_cost"], b["wager_buys"] = total, len(bs)
                if max_per_bet is not None and total > max_per_bet:
                    b["over_cap"] = total - int(max_per_bet)
    return out


PLACE_AFTER_H = 24      # placed_decision: a Place clicked up to a day after a buy still links it


def unplaced_tips(window_bets: list[dict], placed_bets: list[dict], now: datetime, days: int = 7,
                  max_per_bet: int | None = None, budget: int | None = None,
                  card_items: set[int] | None = None) -> dict | None:
    """Under capital.link: placed_only, the buys of the last `days` that the 72-hour window would have linked to a card
    but no card he placed matches (red team Dec 14c, F21): bought on a card's tip without clicking Place. They are
    plain purchases now, counted nowhere against the 1g a wager may take or the War Chest, so this lists them for him
    to place or let go. `window_bets`: load_autobets with link="window"; `placed_bets`: the same with "placed_only".

    {days, buys, cost, cards: [{card, kind, item, name, buys, qty, cost, first, last, cap, cap_used, over_cap,
    of_budget, place_until}]}, one entry per card (the window's link: a re-issued card is one), newest first; None when
    there are none. `cap_used` / `over_cap`: the part of `max_per_bet` that card's buys would have used as one wager
    and what they took over it; `of_budget`: their share of `budget`. `place_until`: while the existing Place (the
    addon's button or ✅ on Discord, on a card of the same item among today's, `card_items`) still links the latest
    of them (placed_decision: up to a day after a buy); None once that has passed or no card of the item is shown."""
    placed = {b.get("event_key") for b in placed_bets or [] if b.get("event_key")}
    end = pd.Timestamp(now)
    since = end - pd.Timedelta(days=days)
    groups: dict[str, dict] = {}
    for b in sorted(window_bets or [], key=lambda b: str(b.get("opened") or "")):
        at = _ts(b.get("opened"))
        if b.get("event_key") in placed or at is None or at < since or at > end:
            continue
        cost = (int(round(float(b["cost"]))) if b.get("cost") is not None
                else int(b.get("entry", 0) or 0) * int(b.get("qty") or 0))
        key = wager_key(b.get("suggestion")) or f"item:{b.get('item')}"
        g = groups.setdefault(key, {"card": "", "kind": b.get("kind"), "item": b.get("item"), "name": b.get("name"),
                                    "buys": 0, "qty": 0, "cost": 0, "first": at.isoformat(timespec="minutes")})
        g["buys"] += 1
        g["qty"] += int(b.get("qty") or 0)
        g["cost"] += cost
        g["last"] = at.isoformat(timespec="minutes")
        g["card"] = str(b.get("suggestion") or "")            # the newest card it was linked to
    if not groups:
        return None
    cards = []
    for g in groups.values():
        if max_per_bet:
            g["cap"] = int(max_per_bet)
            g["cap_used"], g["over_cap"] = min(g["cost"], g["cap"]), max(0, g["cost"] - g["cap"])
        if budget:
            g["of_budget"] = round(g["cost"] / int(budget), 3)
        until = _ts(g["last"]) + pd.Timedelta(hours=PLACE_AFTER_H)
        shown = card_items is None or int(g.get("item") or 0) in card_items
        g["place_until"] = until.isoformat(timespec="minutes") if until > end and shown else None
        cards.append(g)
    cards.sort(key=lambda g: g["last"], reverse=True)
    return {"days": days, "buys": sum(g["buys"] for g in cards), "cost": sum(g["cost"] for g in cards), "cards": cards}


def unplaced_words(u: dict | None, fmt, when=None) -> list[str]:
    """The War Chest's line about buys made on a card's tip without Place (unplaced_tips) in words: a head line, then
    one line per card. `when(iso)` writes a time in the owner's zone (default: the UTC minute as it is)."""
    if not u or not u.get("cards"):
        return []
    if when is None:
        tz = u.get("tz")

        def when(v) -> str:      # the owner's time when the line carries his zone, else UTC
            t = _ts(v)
            if t is None:
                return str(v)
            try:
                t = t.tz_convert(ZoneInfo(tz)) if tz else t
            except (KeyError, ValueError):
                tz_label = " UTC"
            else:
                tz_label = "" if tz else " UTC"
            return t.strftime("%b %d, %I:%M %p").replace(" 0", " ").replace("AM", "am").replace("PM", "pm") + tz_label
    n = u["buys"]
    out = [f"Bought on a card's tip without Place (last {u['days']} days): {n} buy{'s' if n != 1 else ''}, "
           f"{exact_money(u['cost'])}. Not counted as wagers: they use none of the War Chest or of the cap on one wager."]
    for g in u["cards"]:
        s = (f"{g.get('name') or 'item ' + str(g.get('item'))} ×{g['qty']}: {exact_money(g['cost'])} in {g['buys']} "
             f"buy{'s' if g['buys'] != 1 else ''}, card {g['card']}")
        if g.get("cap"):
            s += (f"; as one wager {exact_money(g['over_cap'])} over the {fmt(g['cap'])} cap" if g.get("over_cap")
                  else f"; as one wager {fmt(g['cap_used'])} of the {fmt(g['cap'])} cap")
        if g.get("of_budget") is not None:
            s += f", {round(g['of_budget'] * 100)}% of the War Chest"
        s += "."
        if g.get("place_until"):
            s += (f" Place on today's card for it before {when(g['place_until'])} makes the buys of the day before "
                  "your click a wager; otherwise they stay plain purchases.")
        out.append(s)
    return out


def recent_purchases(events: pd.DataFrame | None, auto_bets: list[dict] | None, now: datetime, days: int = 21) -> dict[int, dict]:
    """What he bought at the auction house in the last `days` that is neither a wager's nor a merchant flip's: gear
    for a character, a recipe, something to resell his own way. {item: {qty, cost, each, at, name}}. The plan never
    tells him to sell these for less than he paid (Nov 28: an hour after he bought a Band of Purification for 84s 99c
    its first step was "post it at 75s 46c: you're saving for riding")."""
    out: dict[int, dict] = {}
    if events is None or events.empty or "e" not in events or "ts" not in events:
        return out
    wagers = {b.get("event_key") for b in auto_bets or [] if b.get("event_key")}
    ev = events[events["e"].isin(["buy", "won"]) & (events["ts"] >= pd.Timestamp(now) - pd.Timedelta(days=days))]
    for r in ev.sort_values("ts").itertuples(index=False):
        item, q = getattr(r, "item", None), getattr(r, "qty", None)
        if item is None or pd.isna(item) or q is None or pd.isna(q) or q <= 0:
            continue
        flip = getattr(r, "flip", None)
        if getattr(r, "key", None) in wagers or (flip is not None and not pd.isna(flip) and bool(flip)):
            continue
        total, unit = getattr(r, "total", None), getattr(r, "unit", None)
        cost = float(total) if total is not None and not pd.isna(total) and total > 0 else (
            float(unit) * int(q) if unit is not None and not pd.isna(unit) else None)
        if cost is None:
            continue
        b = out.setdefault(int(item), {"qty": 0, "cost": 0.0, "at": None, "name": None})
        b["qty"] += int(q)
        b["cost"] += cost
        b["at"] = r.ts.isoformat(timespec="minutes")
    names = event_names(events)
    for item, b in out.items():
        b["each"] = round(b["cost"] / b["qty"], 1)
        b["cost"] = int(round(b["cost"]))
        b["name"] = names.get(item)
    return out


def event_names(events: pd.DataFrame | None) -> dict[int, str]:
    """Item names the event log knows (an "Auction won" or "Auction successful" mail names its item): for items the
    item table can't name yet, so the plan says "Band of Purification", not "item 12996"."""
    if events is None or events.empty:
        return {}
    out = dict(events.attrs.get("names") or {})
    if "item" in events and "name" in events:
        ev = events[events["item"].notna() & events["name"].notna()]
        out.update({int(i): str(n) for i, n in zip(ev["item"], ev["name"]) if isinstance(n, str) and n})
    return out


def bet_cost(b: dict) -> int:
    """What the units still in a bet cost: the purchase's real total, pro rata once some are sold; entry x quantity
    for a row that has no total."""
    qty = int(b.get("qty") or 0)
    bought = int(b.get("qty_bought") or qty or 0)
    cost = b.get("cost")
    if cost is None or bought <= 0:
        return int(b.get("entry", 0) or 0) * qty
    return int(round(float(cost) * qty / bought))


def exposure(auto_bets: list[dict], wild_only: bool = False) -> int:
    """War Chest gold in open bets: what their remaining units cost. `wild_only`: in the long shots among them (a
    kind that starts with "wild"), which share a quarter of the chest with the new long shots."""
    return sum(bet_cost(b) for b in auto_bets if b.get("status", "open") == "open"
               and (not wild_only or str(b.get("kind") or "").startswith("wild")))


MAIL_DAYS = 30      # an "Auction won" mail waits this long; it is deleted then, not returned (it has no sender)


def bet_results(auto_bets: list[dict], events: pd.DataFrame | None, seen: list[dict] | None = None,
                cut: float = 0.05, fills: bool = False) -> list[dict]:
    """Each bet with what its sold units brought: `sold_qty`, `sold_net` (after the cut), `sold_last` and `realized`
    (that net less the units' share of the cost). Wants the bets from open_auto_bets (`qty` still held, `qty_bought`).
    Held units go to an item's oldest bet first, and what he gathered himself sells first, so the units gone from a
    bet are matched to the latest sales of the item since it opened, newest bet first. Units gone with no sale
    logged (used, sold to a merchant, mailed away) are `unaccounted`: nobody knows what they brought.

    `seen` (seen_sales): listings the house's snapshots show gone before their time. Until the mail is read they
    count as sold at the price he asked, after the cut; `sold_seen` says how many of a bet's sold units are of that
    kind, with the snapshot's minute and its lowest listing.

    `fills`: each bet also gets `fills`, its matched sales as [(time, units, net each)] (the weekly scoreboard)."""
    out = [dict(b) for b in auto_bets]
    seen = [s for s in seen or [] if s.get("item") and s.get("qty") and s.get("unit") and _ts(s.get("at")) is not None]
    if (events is None or events.empty or "e" not in events) and not seen:
        return out
    sold = events[events["e"] == "sold"] if events is not None and not events.empty and "e" in events else pd.DataFrame()
    if sold.empty and not seen:
        return out
    sales: dict[int, list[list]] = {}     # per item: its sales, newest first: [ts, units left, net each, seen or None]

    def sales_of(b: dict) -> list[list]:
        item, name = int(b["item"]), str(b.get("name") or "")
        if item not in sales:
            ids = pd.to_numeric(sold.get("item"), errors="coerce") if "item" in sold else pd.Series(dtype=float)
            hit = ids == item
            if name and "name" in sold:       # a sale read from its mail may know only the name
                hit = hit | (ids.isna() & (sold["name"].astype(str) == name))
            rows = []
            for r in (sold[hit].sort_values("ts", ascending=False).itertuples(index=False) if len(sold) else []):
                q, net = getattr(r, "qty", None), getattr(r, "net", None)
                if q is None or pd.isna(q) or q <= 0 or net is None or pd.isna(net):
                    continue
                # the sale's mail carries the listing's deposit back (net = gross - cut + deposit, normalize_events):
                # that is his own gold, paid when he posted, not what the sale brought
                dep = pd.to_numeric(getattr(r, "deposit", None), errors="coerce")
                net = float(net) - (float(dep) if pd.notna(dep) and dep > 0 else 0.0)
                rows.append([r.ts, int(q), net / int(q), None])
            rows += [[_ts(s["at"]), int(s["qty"]), float(s["unit"]) * (1 - cut), s] for s in seen if int(s["item"]) == item]
            sales[item] = sorted(rows, key=lambda x: x[0], reverse=True)
        return sales[item]

    for b in sorted(out, key=lambda b: str(b.get("opened") or ""), reverse=True):
        try:
            item, bought, held = int(b.get("item") or 0), int(b.get("qty_bought") or 0), int(b.get("qty") or 0)
        except (TypeError, ValueError):
            continue
        gone = bought - held
        opened = _ts(b.get("opened"))
        if not item or gone <= 0 or opened is None:
            continue
        got, net, last, by_house = 0, 0.0, None, None
        each_sale = []
        for row in sales_of(b):
            if got >= gone or row[0] < opened:
                break
            take = min(gone - got, row[1])
            if take <= 0:
                continue
            row[1] -= take
            got, net = got + take, net + take * row[2]
            if fills:
                each_sale.append((row[0], take, row[2]))
            last = last or row[0]
            if row[3] is not None:
                by_house = by_house or {"qty": 0, "unit": int(row[3]["unit"]), "low": row[3].get("low"), "at": row[3]["at"]}
                by_house["qty"] += take
        b["sold_qty"], b["sold_net"], b["unaccounted"] = got, int(round(net)), gone - got
        if fills:
            b["fills"] = each_sale
        if by_house:
            b["sold_seen"] = by_house
        if last is not None:
            b["sold_last"] = last.isoformat(timespec="minutes")
        cost = b.get("cost")
        each = float(cost) / bought if cost is not None and bought > 0 else float(b.get("entry") or 0)
        b["realized"] = int(round(net - each * got))
    return out


def _mail_expiry(inv: dict | None, item: int, opened, tz=None) -> tuple[int, str | None]:
    """Units of an item sitting in mail, and the day that mail runs out (the owner's date): what the addon read on
    the mail itself when it did, else `opened` + 30 days (bought commodities are mailed at once)."""
    units, stamps = 0, []
    for ch in ((inv or {}).get("chars") or {}).values():
        mail = ch.get("mail") or {}
        q = (mail.get("items") or {}).get(str(item), (mail.get("items") or {}).get(item))
        if q:
            units += int(q)
            t = (mail.get("expires") or {}).get(str(item))
            if isinstance(t, (int, float)) and t > 0:
                stamps.append(pd.Timestamp(float(t), unit="s", tz="UTC"))
    if units <= 0:
        return 0, None
    when = min(stamps) if stamps else None
    if when is None:
        o = _ts(opened)
        when = o + pd.Timedelta(days=MAIL_DAYS) if o is not None else None
    if when is None:
        return units, None
    return units, (when.tz_convert(tz) if tz is not None else when).strftime("%Y-%m-%d")


def bet_book(auto_bets: list[dict], view: pd.DataFrame | None, cut: float = 0.05, inv: dict | None = None,
             events: pd.DataFrame | None = None, now: datetime | None = None, tz=None, closed_days: int = 45) -> list[dict]:
    """The owner's real wagers, one row each, for every screen that shows them: what he holds, what he paid (the
    mail's Amount Paid), the card he placed with its terms at the click, where it stands at today's lowest listing
    after the cut, what the units already sold brought, and for units still in the mail the day that mail runs out.
    A wager whose units are all gone stays for `closed_days` as a settled row with its result."""
    rows = []
    for b in bet_results(auto_bets, events, seen_sales(inv), cut):
        if not b.get("item"):
            continue
        item, qty = int(b["item"]), int(b.get("qty") or 0)
        bought = int(b.get("qty_bought") or qty)
        is_open = b.get("status", "open") == "open" and qty > 0
        opened = _ts(b.get("opened"))
        if not is_open:
            last = _ts(b.get("sold_last")) or opened
            if b.get("status") not in ("closed", "open") or bought <= 0 or now is None or last is None:
                continue
            if (pd.Timestamp(now) - last).days > closed_days:
                continue
        cost = bet_cost(b) if is_open else int(round(float(b["cost"]))) if b.get("cost") is not None else int(b.get("entry") or 0) * bought
        units = qty if is_open else bought
        low = None
        if view is not None and not view.empty and item in view.index and "min" in view:
            v = view.at[item, "min"]
            low = float(v) if pd.notna(v) and v > 0 else None
        value = int(round(low * qty * (1 - cut))) if (low and is_open) else None
        by = str(b.get("target_date") or "")[:10] or None
        row = {
            "item": item, "name": b.get("name") or f"item {item}", "qty": qty, "qty_bought": bought,
            "cost": cost, "each": round(cost / units, 1) if units else None, "opened": b.get("opened"),
            "wager": b.get("suggestion"), "kind": b.get("kind"), "target": int(b["target"]) if b.get("target") else None,
            "by": by, "p_hit": b.get("p_hit"), "terms": b.get("terms") or "linked", "open": is_open,
            **({"exit": b["exit"]} if b.get("exit") else {}),
            "now": int(round(low)) if low else None, "value": value, "gain": None if value is None else value - cost,
            "breakeven": int(math.ceil(cost / (units * (1 - cut)))) if units else None,
        }
        if b.get("card_limit"):
            # what he paid each against the card's "buy at X or less" (capital.play_money.show_limit, audit P3): the
            # paper record grades the card at its limit, so a buy over it is his trade, not the card's
            row["limit"] = int(b["card_limit"])
            paid = float(b["cost"]) / bought if b.get("cost") is not None and bought > 0 else float(b.get("entry") or 0)
            if paid > row["limit"] + 1:
                row["over_limit"] = int(round(100 * (paid / row["limit"] - 1)))
        for k in ("wager_id", "wager_cost", "wager_buys", "over_cap"):
            if b.get(k) is not None:
                row[k] = b[k]
        if b.get("sold_qty") or b.get("unaccounted"):
            row.update(sold_qty=int(b.get("sold_qty") or 0), sold_net=int(b.get("sold_net") or 0),
                       realized=int(b.get("realized") or 0), unaccounted=int(b.get("unaccounted") or 0))
            if b.get("sold_last"):
                row["sold_last"] = b["sold_last"]
            if b.get("sold_seen"):
                # not in the mail yet: the house's snapshots show the listing gone before its time
                sv = dict(b["sold_seen"])
                at = _ts(sv.get("at"))
                if at is not None:
                    at = at.tz_convert(tz) if tz is not None else at
                    sv["at_text"] = f"{at.hour % 12 or 12}:{at.minute:02d} {'am' if at.hour < 12 else 'pm'}"
                row["sold_seen"] = sv
        if is_open:
            in_mail, mail_by = _mail_expiry(inv, item, b.get("opened"), tz)
            if in_mail and mail_by:
                row["in_mail"], row["mail_by"] = min(in_mail, qty), mail_by
            up = listed_units(inv).get(item)
            if up and up["qty"] > 0:
                row["listed"] = min(int(up["qty"]), qty)
                if up.get("unit"):
                    row["listed_unit"] = int(up["unit"])
                if up.get("until"):
                    row["listed_until"] = up["until"]
                    end = _ts(up["until"])
                    if end is not None:                      # in his own time, for every screen that words the row
                        end = end.tz_convert(tz) if tz is not None else end
                        row["listed_until_text"] = (f"{end:%b} {end.day}, {end.hour % 12 or 12}:{end.minute:02d} "
                                                    f"{'am' if end.hour < 12 else 'pm'}")
        rows.append(row)
    rows.sort(key=lambda r: (not r["open"], -r["cost"]))
    return rows


def wager_scoreboard(auto_bets: list[dict], events: pd.DataFrame | None, inv: dict | None, now: datetime,
                     since, cut: float = 0.05, week_days: int = 7, book: list[dict] | None = None,
                     day_hour: int = 10) -> dict:
    """The weekly scoreboard of the Dec 11 reset (arena audit P4; capital.play_money.scoreboard): one row per wager
    and week, from `since` (a day; weeks start at the market day's hour, 10:00 UTC), with what the units sold that
    week realized from the mail (after the cut, the deposit refund out: bet_results) and "doing nothing" beside it:
    0, the play money left unspent keeps its gold. One card is one wager (`wager_id` under capital.link:
    placed_only, else the card without its day). The newest week also says what the units still held would bring
    at today's lowest listing after the cut (`book`, bet_book's rows): not realized, said apart.
    {since, weeks: [{from, to, rows: [{wager, name, bought, sold_qty, realized, nothing}], bought, realized,
    nothing}], realized, nothing, held_gain, held_cost}; the weeks newest first."""
    t0 = _ts(since)
    if t0 is None:
        return {}
    start = t0.normalize() + pd.Timedelta(hours=day_hour)
    end = pd.Timestamp(now)
    end = end.tz_localize("UTC") if end.tzinfo is None else end.tz_convert("UTC")
    step = pd.Timedelta(days=max(1, int(week_days)))
    n = max(1, int(math.ceil((end - start) / step))) if end > start else 1
    weeks = [{"from": (start + i * step).isoformat(), "to": min(start + (i + 1) * step, end).isoformat(),
              "rows": {}} for i in range(n)]

    def week_of(ts) -> dict | None:
        t = _ts(ts)
        if t is None or t < start or t > end:
            return None
        return weeks[min(n - 1, int((t - start) / step))]

    for b in bet_results(auto_bets, events, seen_sales(inv), cut, fills=True):
        if not b.get("item"):
            continue
        key = str(b.get("wager_id") or wager_key(b.get("suggestion")) or b.get("item"))
        bought = int(b.get("qty_bought") or b.get("qty") or 0)
        cost = b.get("cost")
        each = float(cost) / bought if cost is not None and bought > 0 else float(b.get("entry") or 0)
        name = b.get("name") or f"item {b['item']}"
        w = week_of(b.get("opened"))
        if w is not None:
            r = w["rows"].setdefault(key, {"wager": key, "name": name, "bought": 0, "sold_qty": 0, "realized": 0.0})
            r["bought"] += int(round(float(cost))) if cost is not None else int(round(each * bought))
        for ts, q, net_each in b.get("fills") or []:
            w = week_of(ts)
            if w is None:
                continue
            r = w["rows"].setdefault(key, {"wager": key, "name": name, "bought": 0, "sold_qty": 0, "realized": 0.0})
            r["sold_qty"] += int(q)
            r["realized"] += q * (float(net_each) - each)
    out_weeks = []
    for w in weeks:
        rows = sorted(w["rows"].values(), key=lambda r: (-abs(r["realized"]), r["wager"]))
        for r in rows:
            r["realized"], r["nothing"] = int(round(r["realized"])), 0
        out_weeks.append({"from": w["from"], "to": w["to"], "rows": rows, "bought": sum(r["bought"] for r in rows),
                          "realized": sum(r["realized"] for r in rows), "nothing": 0})
    held = [r for r in book or [] if r.get("open") and r.get("gain") is not None]
    return {"since": start.isoformat(), "weeks": out_weeks[::-1], "realized": sum(w["realized"] for w in out_weeks),
            "nothing": 0, "held_gain": sum(int(r["gain"]) for r in held), "held_cost": sum(int(r["cost"]) for r in held)}


def scoreboard_words(sb: dict | None, fmt, signed=None) -> list[str]:
    """The weekly scoreboard as plain lines (Discord, the brief): one per week, its wagers' realized results beside
    "doing nothing", then what is still held at today's lowest listing, apart."""
    def gain(c: int) -> str:
        return signed(c) if signed else ("+" if c >= 0 else "-") + fmt(abs(c))

    if not sb or not sb.get("weeks"):
        return []
    out = []
    for w in sb["weeks"]:
        t = _ts(w["from"])
        head = f"Week of {t:%b} {t.day}" if t is not None else "Week"
        parts = [f"{r['name']} {gain(int(r['realized']))}" for r in w["rows"] if r.get("sold_qty")]
        spent = f", {fmt(int(w['bought']))} put in" if w.get("bought") else ""
        out.append(f"{head}: realized {gain(int(w['realized']))}" + (f" ({', '.join(parts)})" if parts else "")
                   + f"{spent}; doing nothing: {gain(0)}.")
    if sb.get("held_cost"):
        out.append(f"Still held: {gain(int(sb['held_gain']))} at today's lowest listings after the cut (not realized).")
    return out


def trading_record(bets: list[dict], placed: set[str] | None, events: pd.DataFrame | None, inv: dict | None,
                   view: pd.DataFrame | None, cut: float = 0.05, now: datetime | None = None) -> dict:
    """His real trading record: every buy he made on a card's tip, one row per card (the buys of one card, re-issues
    included, are one trade: `wager_key`), scored in real gold and kept apart from the paper record. Owner, Dec 14:
    play money is "a fun way to play stock market trader"; this is his tape.

    `bets`: purchases linked to a card in the 72 hours before them (load_autobets with link="window", then
    open_auto_bets, so `qty` is what is still held), with `card_limit` when known. `placed`: the event keys of the buys
    a card he placed matches (capital.link: placed_only); those trades are `placed`, the others `tip` (bought on the
    card's tip without Place). None: every buy counts as placed (the window mode, where they all are wagers).

    Per trade: what he paid (the mail's Amount Paid) and each, the card's "buy at X or less" and what he paid over it
    (`over_limit`, copper over the limit across its buys, and `over_pct` on the average), what the sold units brought
    after the cut (bet_results: the deposit refund out), `realized`, and for units still held what they would bring at
    today's lowest listing after the cut (`unrealized`, apart). Units gone with no sale logged (used, turned in,
    mailed away) are `gone`: their cost is in neither result. A trade is `settled` when nothing is held; it is a win
    when its realized result is above 0, and a trade whose units all went without a sale is no win and no loss.

    {trades: [...], newest first, totals: {trades, open, settled, wins, losses, win_rate, realized, unrealized, net,
    paid, over_limit, over_trades, best, worst}, placed: {...}, tip: {...}} (placed/tip: the same totals for each
    side)."""
    rows = bet_results(bets, events, seen_sales(inv), cut)
    groups: dict[str, list[dict]] = {}
    for b in rows:
        if not b.get("item"):
            continue
        key = wager_key(b.get("suggestion")) or f"item:{b.get('item')}"
        groups.setdefault(key, []).append(b)
    trades = []
    for key, bs in groups.items():
        bs.sort(key=lambda b: str(b.get("opened") or ""))
        item = int(bs[0]["item"])
        low = None
        if view is not None and not view.empty and item in view.index and "min" in view:
            v = view.at[item, "min"]
            low = float(v) if pd.notna(v) and v > 0 else None
        t = {"key": key, "item": item, "name": next((b.get("name") for b in bs if b.get("name")), None) or f"item {item}",
             "kind": bs[-1].get("kind"), "card": str(bs[-1].get("suggestion") or ""), "buys": len(bs),
             "first": bs[0].get("opened"), "last": bs[-1].get("opened"), "bought": 0, "paid": 0, "held": 0,
             "held_cost": 0, "sold_qty": 0, "sold_net": 0, "realized": 0, "gone": 0, "over_limit": 0,
             "placed": placed is None or any(b.get("event_key") in placed for b in bs)}
        limits = [int(b["card_limit"]) for b in bs if b.get("card_limit")]
        targets = [int(b["target"]) for b in bs if b.get("target")]
        for b in bs:
            bought = int(b.get("qty_bought") or b.get("qty") or 0)
            cost = int(round(float(b["cost"]))) if b.get("cost") is not None else int(b.get("entry") or 0) * bought
            t["bought"] += bought
            t["paid"] += cost
            t["held"] += int(b.get("qty") or 0) if b.get("status", "open") == "open" else 0
            t["held_cost"] += bet_cost(b) if b.get("status", "open") == "open" else 0
            t["sold_qty"] += int(b.get("sold_qty") or 0)
            t["sold_net"] += int(b.get("sold_net") or 0)
            t["realized"] += int(b.get("realized") or 0)
            held = int(b.get("qty") or 0) if b.get("status", "open") == "open" else 0
            t["gone"] += max(0, bought - held - int(b.get("sold_qty") or 0))     # bet_results skips a log with no sale
            if b.get("card_limit") and bought:
                t["over_limit"] += max(0, cost - int(b["card_limit"]) * bought)
        t["each"] = round(t["paid"] / t["bought"], 1) if t["bought"] else None
        if limits:
            t["limit"] = min(limits)
            if t["each"] and t["each"] > t["limit"] + 1:
                t["over_pct"] = int(round(100 * (t["each"] / t["limit"] - 1)))
        if targets:
            t["target"] = targets[-1]
        t["now"] = int(round(low)) if low else None
        t["unrealized"] = int(round(low * t["held"] * (1 - cut))) - t["held_cost"] if (low and t["held"]) else 0
        t["settled"] = t["held"] <= 0
        if t["settled"] and t["sold_qty"] > 0:
            t["result"] = "win" if t["realized"] > 0 else "loss"
        elif t["settled"]:
            t["result"] = "gone"
        else:
            t["result"] = "open"
        trades.append(t)
    trades.sort(key=lambda t: str(t.get("last") or ""), reverse=True)

    def totals(ts: list[dict]) -> dict:
        won = [t for t in ts if t["result"] == "win"]
        lost = [t for t in ts if t["result"] == "loss"]
        done = won + lost
        out = {"trades": len(ts), "open": sum(1 for t in ts if not t["settled"]), "settled": len(done),
               "wins": len(won), "losses": len(lost), "win_rate": round(len(won) / len(done), 3) if done else None,
               "realized": sum(t["realized"] for t in ts), "unrealized": sum(t["unrealized"] for t in ts),
               "paid": sum(t["paid"] for t in ts), "over_limit": sum(t["over_limit"] for t in ts),
               "over_trades": sum(1 for t in ts if t["over_limit"] > 0)}
        out["net"] = out["realized"] + out["unrealized"]
        scored = [t for t in ts if t["sold_qty"] > 0]
        if scored:
            best, worst = max(scored, key=lambda t: t["realized"]), min(scored, key=lambda t: t["realized"])
            out["best"] = {"name": best["name"], "realized": best["realized"]}
            if worst is not best:
                out["worst"] = {"name": worst["name"], "realized": worst["realized"]}
        return out

    out = {"trades": trades, "totals": totals(trades)}
    if placed is not None:
        out["placed"] = totals([t for t in trades if t["placed"]])
        out["tip"] = totals([t for t in trades if not t["placed"]])
    if now is not None:
        out["as_of"] = pd.Timestamp(now).isoformat(timespec="minutes")
    return out


def record_words(rec: dict | None, fmt, signed=None, max_trades: int = 6) -> list[str]:
    """The trading record in plain lines (Discord, the brief): the scoreline, best and worst, what he paid over the
    cards' limits, then one line per trade, newest first. Real gold only: the paper record is said elsewhere."""
    def gain(c: int) -> str:
        return signed(c) if signed else ("+" if c >= 0 else "-") + fmt(abs(c))

    if not rec or not rec.get("trades"):
        return []
    tot = rec["totals"]
    n = tot["trades"]
    score = (f"{tot['wins']}W {tot['losses']}L" + (f" ({round(100 * tot['win_rate'])}% win rate)" if tot.get("win_rate") is not None else "")
             if tot["settled"] else "no trade closed yet")
    out = [f"{n} trade{'s' if n != 1 else ''} · {score} · banked {gain(tot['realized'])}"
           + (f" · on the shelf {gain(tot['unrealized'])} if sold now" if tot["open"] else "")
           + f" · net {gain(tot['net'])}"]
    bw = []
    if tot.get("best"):
        bw.append(f"Best: {tot['best']['name']} {gain(tot['best']['realized'])}")
    if tot.get("worst"):
        bw.append(f"Worst: {tot['worst']['name']} {gain(tot['worst']['realized'])}")
    if bw:
        out.append(". ".join(bw) + ".")
    if tot.get("over_limit"):
        k = tot["over_trades"]
        out.append(f"Slippage: {fmt(tot['over_limit'])} paid over the cards' limits on {k} trade{'s' if k != 1 else ''}.")
    tip = rec.get("tip") or {}
    if tip.get("trades"):
        out.append(f"{tip['trades']} of them without Place (net {gain(tip['net'])}): scored here, outside the War Chest.")
    for t in rec["trades"][:max_trades]:
        lim = ""
        if t.get("limit"):
            lim = (f", {t['over_pct']}% over the {fmt(t['limit'])} limit" if t.get("over_pct")
                   else f", within the {fmt(t['limit'])} limit")
        head = f"{t['name']} ×{t['bought']}: paid {fmt(round(t['each'] or 0))} each{lim}"
        if t["result"] in ("win", "loss"):
            body = f"sold {t['sold_qty']} for {fmt(t['sold_net'])} after the cut: {gain(t['realized'])} {'✅' if t['result'] == 'win' else '❌'}"
        elif t["result"] == "gone":
            body = "used or gone without a sale"
        else:
            parts = []
            if t["sold_qty"]:
                parts.append(f"sold {t['sold_qty']} so far: {gain(t['realized'])}")
            parts.append(f"{t['held']} held" + (f", {gain(t['unrealized'])} at today's lowest listing" if t.get("now") else ""))
            body = "; ".join(parts)
        if t.get("gone") and t["result"] != "gone":
            body += f"; {t['gone']} used or gone without a sale"
        out.append(f"• {head}. {body[0].upper() + body[1:]}." + ("" if t["placed"] else " (no Place)"))
    if len(rec["trades"]) > max_trades:
        out.append(f"…and {len(rec['trades']) - max_trades} more on the dashboard.")
    return out


def seen_words(r: dict, fmt) -> str:
    """The sentence for sold units nobody has taken from the mail yet (bet_book's `sold_seen`), for every screen."""
    sv = r.get("sold_seen") or {}
    if not sv.get("qty") or not sv.get("unit"):
        return ""
    some = "" if int(sv["qty"]) >= int(r.get("sold_qty") or 0) else f"{sv['qty']} of them "
    when = f" at {sv['at_text']}" if sv.get("at_text") else ""
    low = f" stood at {fmt(sv['low'])}," if sv.get("low") else " stood"
    return (f" Sold {some}by the look of the auction house:{when} the lowest listing{low} above your "
            f"{fmt(sv['unit'])}, so yours was gone. The mail will say for certain.")


def limit_words(r: dict, fmt) -> str:
    """", N% over the card's limit of X": a bet-book row bought above its card's "buy at X or less" (audit P3)."""
    if not r.get("over_limit") or not r.get("limit"):
        return ""
    return f", {int(r['over_limit'])}% over the card's limit of {fmt(int(r['limit']))}"


def cap_words(r: dict, fmt) -> str:
    """The buys of one placed card are one wager (capital.link: placed_only): what they took over the per-wager cap."""
    if not r.get("over_cap") or not r.get("wager_cost"):
        return ""
    buys = int(r.get("wager_buys") or 1)
    cap = int(r["wager_cost"]) - int(r["over_cap"])
    return (f" One wager{f' of {buys} buys' if buys > 1 else ''}, {exact_money(int(r['wager_cost']))} in all: "
            f"{fmt(int(r['over_cap']))} over the {fmt(cap)} a wager may take.")


def bet_words(r: dict, fmt, signed=None, tz=None) -> str:
    """One plain line for a bet-book row (Discord, the brief): what he holds and paid (to the copper, as the mail
    says it), where it stands, the card."""
    def day(v) -> str:
        t = _ts(v)
        return f"{t:%b} {t.day}" if t is not None else str(v or "")

    def gain(c: int) -> str:
        return signed(c) if signed else ("+" if c >= 0 else "-") + fmt(abs(c))

    def when(v) -> str:                      # a listing's end, in the owner's time when the caller gave a zone
        t = _ts(v)
        if t is None:
            return str(v or "")
        t = t.tz_convert(tz) if tz is not None else t
        return f"{t:%b} {t.day}, {t.hour % 12 or 12}:{t.minute:02d} {'am' if t.hour < 12 else 'pm'}"

    head = f"{r['name']} ×{r['qty'] if r.get('open') else r['qty_bought']}"
    each = f" ({fmt(round(r['each']))} each)" if r.get("each") else ""
    if not r.get("open"):
        left = f"; {r['unaccounted']} left your bags unsold" if r.get("unaccounted") else ""
        return (f"{head}: settled. Paid {exact_money(r['cost'])}{each}{limit_words(r, fmt)}, sold {r.get('sold_qty', 0)} for "
                f"{exact_money(r.get('sold_net', 0))} after the cut: {gain(int(r.get('realized') or 0))}{left}."
                + cap_words(r, fmt) + seen_words(r, fmt))
    out = f"{head}: paid {exact_money(r['cost'])}{each}{limit_words(r, fmt)}." + cap_words(r, fmt)
    if r.get("now") is not None and r.get("gain") is not None:
        out += f" Lowest listing {fmt(r['now'])}: {gain(int(r['gain']))} if sold now."
    if r.get("breakeven"):
        out += f" Break-even {fmt(r['breakeven'])}."
    if r.get("target"):
        p = r.get("p_hit")
        shot = f"{round(100 * float(p))}% chance of " if isinstance(p, (int, float)) and 0 <= p <= 1 else ""
        card = "You placed" if r.get("terms") == "placed" else "Linked to"
        out += f" {card}: {shot}{fmt(r['target'])}" + (f" by {day(r['by'])}" if r.get("by") else "") + "."
    if (r.get("make") or {}).get("cost"):
        out += f" Costs about {fmt(r['make']['cost'])} to make."
    up = int(r.get("listed") or 0)
    if up:
        some = "All" if up >= int(r.get("qty") or 0) else str(up)
        out += (f" {some} on the auction house" + (f" at {fmt(r['listed_unit'])}" if r.get("listed_unit") else "")
                + (f" until {r.get('listed_until_text') or when(r['listed_until'])}" if r.get("listed_until") else "") + ".")
    if r.get("exit") and up < int(r.get("qty") or 0):
        out += " You decided to sell" + (f" ({day(r['exit'])})" if isinstance(r["exit"], str) else "") + ": it is on today's sell list."
    if r.get("sold_qty"):
        out += f" Sold {r['sold_qty']} so far: {gain(int(r.get('realized') or 0))}." + seen_words(r, fmt)
    if r.get("mail_by"):
        out += f" In your mail until {day(r['mail_by'])}: take them out before then."
    return out


_SUBJECT_QTY = re.compile(r"\((\d+)\)\s*$")
def normalize_events(df: pd.DataFrame) -> pd.DataFrame:
    """Repair what older addon versions logged wrong (F11), at read time (the log itself is append-only):
    * a sale was logged twice: once with its money, again with net 0 after the money was taken
    * its quantity was 0 (the stack size is in the subject: "Auction successful: Kingsblood (2)")
    * its "gross" was the stack size; the real gross is net + cut - deposit (what the buyer paid)
    * a purchase was logged twice: once by the buy hook ("buy") and again by its "Auction won" mail ("won")
    * one auction was logged as bought more than once: the buy hook logs every click (repeat_buys)
    * a post of several pieces of gear logged its unit as the buyout over the pieces (repair_gear_posts)"""
    if df is None or df.empty or "e" not in df:
        return df
    df = df.copy()
    again = repeat_buys(df)
    repeats = sorted(str(k) for k in df.loc[again, "key"]) if again and "key" in df else []
    if again:
        df = df.drop(index=again)
    df.attrs["repeat_buys"] = repeats
    # a purchase logged twice: at the AH and again from its "Auction won" mail (won_twins)
    twins_won = won_twins(df)
    if twins_won:
        df = df[~((df["e"] == "won") & df["key"].isin(twins_won))]
    df.attrs["won_twins"] = sorted(twins_won)
    df.attrs["repeat_buys"] = repeats
    df = repair_gear_posts(df)
    sold = df["e"] == "sold"
    if not sold.any():
        return df
    for c in ("net", "cut", "deposit", "qty", "gross"):
        if c not in df:
            df[c] = np.nan
    net = pd.to_numeric(df["net"], errors="coerce")
    # the net-0 twin of a paid sale (same character and subject, within a day): drop it
    paid = df[sold & (net > 0)]
    twins = set()
    if not paid.empty and "subject" in df:
        keyed = {}
        for i, r in paid.iterrows():
            keyed.setdefault((r.get("c"), r.get("subject")), []).append(float(r["t"]))
        for i, r in df[sold & (net.fillna(0) == 0)].iterrows():
            ts = keyed.get((r.get("c"), r.get("subject"))) or []
            if any(abs(float(r["t"]) - t) <= 86_400 for t in ts):
                twins.add(i)
    df = df.drop(index=list(twins))
    sold = df["e"] == "sold"
    qty = pd.to_numeric(df["qty"], errors="coerce")
    if "subject" in df:
        from_subject = df["subject"].astype(str).str.extract(_SUBJECT_QTY)[0]
        from_subject = pd.to_numeric(from_subject, errors="coerce").fillna(1)
        df.loc[sold & ~(qty > 0), "qty"] = from_subject[sold & ~(qty > 0)]
    net = pd.to_numeric(df["net"], errors="coerce")
    cut = pd.to_numeric(df["cut"], errors="coerce").fillna(0)
    dep = pd.to_numeric(df["deposit"], errors="coerce").fillna(0)
    fix = sold & (net > 0) & (df.get("invoice", pd.Series("seller", index=df.index)).fillna("seller") == "seller")
    df.loc[fix, "gross"] = (net + cut - dep)[fix]
    df.attrs["won_twins"] = sorted(twins_won)
    df.attrs["repeat_buys"] = repeats
    return df


# ------------------------------------------------------------------------------ his own listings
# The addon logs the game's code for a listing's length. Forever's lengths are 2, 8 and 24 hours (Nov 30: the
# deposits of three posts logged with code 2 matched the 8-hour rate to the copper).
POST_HOURS = {1: 2, 2: 8, 3: 24}
MAIL_BACK_DAYS = 30      # an unsold listing comes back by mail and waits there this long


AT_END_MIN = 5           # a listing that leaves his list this close to its end was ended by the game: an expiry
POSTED_GAP_S = 10        # the game's id for each auction a post made is logged within seconds of the one before
MAIL_DELAY_H = 1         # a sale's money reaches the mailbox an hour after the sale; a cancel's goods at once


def _num(v) -> float | None:
    try:
        v = float(v)
    except (TypeError, ValueError):
        return None
    return None if math.isnan(v) else v


def gear_post(qty, unit, buyout, commodity, auctions, n_ids: int | None = None) -> tuple[int, int | None]:
    """(auctions, unit) of one "post" row: how many auctions it made and the price of one piece.

    A post of gear (PostItem; anything not a commodity) with a quantity over 1 makes one auction per piece, each at
    the full buyout: Dec 1, 31 Craftsman's Writs listed at 31s each made 31 auction ids and were logged "unit 100,
    buyout 3100". Rows the addon writes from Dec 2, 2026 carry `auctions` and a right unit and are kept as they are.
    An older row is repaired unless its post made exactly one auction id (`n_ids`, the "posted" rows that followed
    it): that is one auction of a stack, whose unit the buyout over the stack was right for."""
    q = int(_num(qty) or 0)
    u = _num(unit)
    b = _num(buyout)
    a = _num(auctions)
    if a is not None and a >= 1:
        return int(a), None if u is None else int(u)
    if commodity is True or q <= 1 or b is None or b <= 0 or n_ids == 1:
        return 1, None if u is None else int(u)
    return q, int(b)


def repair_gear_posts(df: pd.DataFrame) -> pd.DataFrame:
    """Every "post" row with `auctions` and the unit price of one piece (gear_post), the log read as it is."""
    if df is None or df.empty or "e" not in df or "buyout" not in df:
        return df
    posts = df.index[df["e"] == "post"]
    if not len(posts):
        return df
    df = df.copy()
    if "auctions" not in df:
        df["auctions"] = np.nan
    t = pd.to_numeric(df["t"], errors="coerce")
    made_t = t[df["e"] == "posted"]
    who = df["c"] if "c" in df else pd.Series([None] * len(df), index=df.index)
    for i in posts:
        r = df.loc[i]
        n_ids = None
        if len(made_t):
            n, last = 0, t[i]
            for tt in made_t[(who[made_t.index] == who[i]) & (made_t >= t[i])].sort_values():
                if tt - last > POSTED_GAP_S:
                    break
                n, last = n + 1, tt
            n_ids = n or None
        if _num(r.get("buyout")) is None and _num(r.get("auctions")) is None and r.get("commodity") is not True:
            continue                         # not the addon's gear row (Auctionator's post history): nothing to say
        n, unit = gear_post(r.get("qty"), r.get("unit"), r.get("buyout"), r.get("commodity"), r.get("auctions"), n_ids)
        df.at[i, "auctions"] = n
        if unit is not None:
            df.at[i, "unit"] = unit
    return df


def gone_events(events: pd.DataFrame | None) -> pd.DataFrame:
    """The game's AUCTION_CANCELED for his own auctions, as the addon logs it ("cancelled_now"): `c`, `id`, `ts`,
    `asked`. Despite its name the game fires it whenever one of his auctions leaves his list: a buyer took it (Nov
    30: five of the alt's posts went a minute after posting and the sale mails for all five came an hour later; on
    Nov 28 a Thick Armor Kit), its time ran out (Dec 2: 31 writs went at the minute their eight hours ended), a
    commodity auction sold in part (it fires once per buyer), or he cancelled it. Since Dec 2, 2026 the addon says
    which were his own cancels (`asked` true: he clicked cancel on that auction id) and which not (`asked` false);
    an older row cannot say (`asked` None). Purchases fire it too: the addon leaves out the auctions he bought, and a
    commodity purchase logs id 0, which is not an auction of his."""
    cols = ["c", "id", "ts", "asked"]
    if events is None or events.empty or "e" not in events:
        return pd.DataFrame(columns=cols)
    g = events[events["e"] == "cancelled_now"]
    if g.empty or "id" not in g:
        return pd.DataFrame(columns=cols)
    ts = g["ts"] if "ts" in g else pd.to_datetime(pd.to_numeric(g["t"], errors="coerce"), unit="s", utc=True)
    asked = g["asked"] if "asked" in g else pd.Series([None] * len(g), index=g.index)
    flag = pd.Series([bool(a) if isinstance(a, (bool, np.bool_)) else None for a in asked], index=g.index, dtype=object)
    out = pd.DataFrame({"c": g["c"] if "c" in g else None, "id": pd.to_numeric(g["id"], errors="coerce"), "ts": ts,
                        "asked": flag}, index=g.index)
    return out[out["id"].gt(0)].reset_index(drop=True)


def gone_end(asked, at, end) -> str:
    """What one gone event of a whole listing says before any mail: "cancelled" (he asked), "expired" (at its end),
    "sold" (the addon knows he did not cancel it), or "sold_or_cancelled" (an older row: the mail will say; a
    cancel's "Auction cancelled" mail comes at once, a sale's money an hour later)."""
    if asked is True:
        return "cancelled"
    if end is not None and at is not None and at >= end - pd.Timedelta(minutes=AT_END_MIN):
        return "expired"
    return "sold" if asked is False else "sold_or_cancelled"


def with_posted_auctions(inv: dict | None, events: pd.DataFrame | None, now: datetime | None) -> dict:
    """The inventory with his listings as his own post log knows them, wherever the addon's list of his auctions
    misses them. The addon reads that list when the auction house opens and when it closes without asking the game
    again in between, so what he posts in a visit is missing from it: on Nov 30, 80 Small Eggs and 500 Thorium Shells
    posted at 10:26 am read "left your bags with no sale logged" and both wagers showed as settled.

    A post counts as listed until its time runs out, less what was sold or expired since (its mails). A post of N
    pieces of gear is N auctions of one piece at the buyout each (gear_post). An auction the game says left his list
    (gone_events) is not listed: one he cancelled comes back by mail; one gone before its end is in
    `gone_unmailed` with `status` "sold" or, for rows of the addon before Dec 2, 2026, "sold or cancelled" until the
    mailbox is read after its mail was due (the event fires for sales too: Nov 30). A commodity auction of several units goes in parts, one
    event per buyer, so it stays listed less its mails until it has had an event per unit. After its time it counts
    as on its way back by mail until the mailbox has been read (a mail scan newer than the listing's end shows what
    came back, and then that scan is the truth). Each added entry carries `unit` (one piece), `until` and
    `source: "post log"`; nothing the addon itself listed is changed or counted twice."""
    inv = inv or {"chars": {}}
    if events is None or events.empty or now is None or "e" not in events or not inv.get("chars"):
        return inv
    ev = events
    if "ts" not in ev:
        ev = ev.assign(ts=pd.to_datetime(ev["t"], unit="s", utc=True))
    now = pd.Timestamp(now)
    now = now.tz_localize("UTC") if now.tzinfo is None else now.tz_convert("UTC")
    posts = ev[(ev["e"] == "post") & ev["item"].notna() & (ev["ts"] > now - pd.Timedelta(days=MAIL_BACK_DAYS + 2))]
    if posts.empty:
        return inv
    out = dict(inv, chars={k: dict(v) for k, v in inv["chars"].items()})

    def col(df: pd.DataFrame, name: str):
        return df[name] if name in df else pd.Series([None] * len(df), index=df.index)

    for key, ch in out["chars"].items():
        name = ch.get("name") or key
        mine = posts[col(posts, "c") == name].sort_values("ts")
        if mine.empty:
            continue
        own = ev[col(ev, "c") == name]
        names = dict(ev.attrs.get("names") or {})                      # item id -> name, as load_events read the log
        made = own[own["e"] == "posted"].sort_values("ts")           # the auction id of each post, logged right after it
        gone: dict[int, list] = {}                                     # auction id -> its gone events [(ts, asked)]
        for g in gone_events(own).itertuples(index=False):
            gone.setdefault(int(g.id), []).append((g.ts, g.asked))
        mail_at = float(((ch.get("mail") or {}).get("at")) or 0)
        used: set = set()
        left: dict[int, float] = {}                                    # sold and expired units not yet set against a post
        rows, ended = [], []
        for r in mine.itertuples(index=False):
            item, qty = int(r.item), int(getattr(r, "qty", 0) or 0)
            if qty <= 0:
                continue
            code = getattr(r, "dur", None)
            hours = POST_HOURS.get(int(code), 24) if code is not None and not pd.isna(code) else 24
            end = r.ts + pd.Timedelta(hours=hours)
            ids, last = [], r.ts                                       # one id per auction the post made
            for j, p in made[(made["ts"] >= r.ts) & ~made.index.isin(used)].iterrows():
                if p["ts"] - last > pd.Timedelta(seconds=POSTED_GAP_S) or len(ids) >= qty:
                    break
                used.add(j)
                last = p["ts"]
                ids.append(p.get("id"))
            n, unit = gear_post(qty, getattr(r, "unit", None), getattr(r, "buyout", None), getattr(r, "commodity", None),
                                getattr(r, "auctions", None), len(ids) or None)
            n = max(1, min(n, qty))
            for k in range(n):
                aq = qty // n + (1 if k < qty % n else 0)              # the pieces of this one auction
                if item not in left:
                    same = col(own, "item") == item
                    if names.get(item):                                # a mail read by its subject may know only the name
                        same = same | (col(own, "item").isna() & (col(own, "name").astype(str) == names[item]))
                    done = own[own["e"].isin(["sold", "expired"]) & same & (own["ts"] >= r.ts)]
                    left[item] = float(pd.to_numeric(col(done, "qty"), errors="coerce").fillna(0).sum())
                take = min(aq, left[item])                             # oldest post first, its mails before its events
                left[item] -= take
                aq -= int(take)
                if aq <= 0:
                    continue
                aid = _num(ids[k]) if k < len(ids) else None
                went = gone.get(int(aid), []) if aid else []
                whole = aq == 1 or n > 1 or len(went) >= aq             # one event per buyer: a stack can go in parts
                if any(a is True for _, a in went):
                    continue                                           # he cancelled it: the goods come back by mail
                if went and whole:
                    at, asked = went[-1]
                    status = gone_end(asked, at, end)
                    if status != "expired":                            # sold, or sold or cancelled: the mail will say
                        if mail_at >= (at + pd.Timedelta(hours=MAIL_DELAY_H)).timestamp():
                            continue                                   # the mailbox was read after its mail was due
                        ended.append({"item": item, "qty": aq, "unit": unit, "posted": r.ts.isoformat(timespec="seconds"),
                                      "at": at.isoformat(timespec="minutes"), "status": status.replace("_", " ")})
                        continue
                if now > end and mail_at >= end.timestamp():
                    continue                                           # ended, and the mailbox has been read since
                rows.append({"item": item, "qty": aq, "unit": unit,
                             "posted": r.ts.isoformat(timespec="seconds"), "until": end.isoformat(timespec="minutes"),
                             "source": "post log"})
        if ended:
            ch["gone_unmailed"] = ended
        if not rows:
            continue
        have = (ch.get("auctions") or {}).get("list") or []
        seen: dict[int, int] = {}
        for a in have:
            if isinstance(a, dict) and a.get("item"):
                seen[int(a["item"])] = seen.get(int(a["item"]), 0) + int(a.get("qty") or 1)
        add = []
        for row in rows:                                               # only what the addon's own list does not show
            cover = min(row["qty"], seen.get(row["item"], 0))
            seen[row["item"]] = seen.get(row["item"], 0) - cover
            if row["qty"] - cover > 0:
                add.append(dict(row, qty=row["qty"] - cover))
        if add:
            ch["auctions"] = {"at": (ch.get("auctions") or {}).get("at"), "list": list(have) + add}
    return out


GONE_WAIT_MIN = 15   # a snapshot this soon after a post may have been drawn before it


def gone_from_the_house(inv: dict | None, lows: pd.DataFrame | None, now: datetime | None) -> dict:
    """The inventory with the listings that are no longer on the auction house taken out of his auctions and put
    in `sold_seen`. A snapshot holds every auction of the house, his included. So when, after he posted at a price
    and before that listing's time was up, a snapshot shows the item's lowest listing ABOVE his price, his listing
    was not there: it was bought (or he cancelled it away from the addon; the mail says which). Nov 30: 80 Small
    Eggs posted at 4s 49c at 10:27 am; at 11:26 am the lowest egg stood at 4s 80c.

    Only listings the post log added qualify (their price and their minute are known), only snapshots at least
    GONE_WAIT_MIN minutes after the post and no later than the listing's end, and only an item with a row in that
    snapshot (no row means the item is not tracked hourly, not that it is gone). A listing at the lowest price or
    above it says nothing: part of it may be sold, none of it, or all of it and another seller stands there.
    `lows`: hourly rows of his house with `ts`, `item`, `min`."""
    if not (inv or {}).get("chars") or lows is None or len(lows) == 0 or now is None:
        return inv or {"chars": {}}
    need = {"ts", "item", "min"}
    if not need <= set(lows.columns):
        return inv
    now = pd.Timestamp(now)
    now = now.tz_localize("UTC") if now.tzinfo is None else now.tz_convert("UTC")
    out = dict(inv, chars={k: dict(v) for k, v in inv["chars"].items()})
    for ch in out["chars"].values():
        have = (ch.get("auctions") or {}).get("list") or []
        keep, gone = [], []
        for a in have:
            posted, until = (_ts(a.get(k)) if isinstance(a, dict) else None for k in ("posted", "until"))
            if not isinstance(a, dict) or a.get("source") != "post log" or not a.get("unit") or posted is None or until is None:
                keep.append(a)
                continue
            w = lows[(lows["item"] == int(a["item"])) & (lows["ts"] >= posted + pd.Timedelta(minutes=GONE_WAIT_MIN))
                     & (lows["ts"] <= min(until, now)) & (lows["min"] > int(a["unit"]))]
            if w.empty:
                keep.append(a)
                continue
            first = w.sort_values("ts").iloc[0]
            gone.append({"item": int(a["item"]), "qty": int(a.get("qty") or 1), "unit": int(a["unit"]),
                         "posted": a["posted"], "at": pd.Timestamp(first["ts"]).isoformat(timespec="minutes"),
                         "low": int(first["min"])})
        if gone:
            ch["auctions"] = {"at": (ch.get("auctions") or {}).get("at"), "list": keep}
            ch["sold_seen"] = list(ch.get("sold_seen") or []) + gone
    return out


def seen_sales(inv: dict | None) -> list[dict]:
    """Every listing of his that the house's snapshots show gone before its time (gone_from_the_house)."""
    return [dict(s) for ch in ((inv or {}).get("chars") or {}).values() for s in ch.get("sold_seen") or [] if isinstance(s, dict)]


def listed_units(inv: dict | None) -> dict[int, dict]:
    """What he has on the auction house, per item: units, and for the listings whose price is known the lowest ask
    and the latest end."""
    out: dict[int, dict] = {}
    for ch in ((inv or {}).get("chars") or {}).values():
        for a in (ch.get("auctions") or {}).get("list") or []:
            if not isinstance(a, dict) or not a.get("item"):
                continue
            d = out.setdefault(int(a["item"]), {"qty": 0, "unit": None, "until": None})
            d["qty"] += int(a.get("qty") or 1)
            if a.get("unit"):
                d["unit"] = int(a["unit"]) if d["unit"] is None else min(d["unit"], int(a["unit"]))
            if a.get("until"):
                d["until"] = max(str(d["until"] or ""), str(a["until"]))
    return out


# ------------------------------------------------------------------------------ holdings
# Bindings that can never be sold on the auction house (bound on pickup, quest items)
NEVER_SOLD = {"ON_ACQUIRE", "QUEST"}


def holdings(inv: dict, meta: dict[int, dict] | None = None, sellable: bool = False) -> pd.DataFrame:
    """Rows: char, container, item, qty. `sellable`: only what he could sell: soulbound units (the addon's `bound`
    counts) and items that bind on pickup or are quest items (`meta` binding) are left out. A bind-on-equip piece of
    gear in a container the addon has not yet read binding for stays in, marked `bound_unknown` (it may be worn:
    Sage's Stave, Dec 4, alerted as a spike to sell)."""
    rows = []
    meta = meta or {}
    for key, ch in (inv.get("chars") or {}).items():
        for c in ("bags", "bank", "mail"):
            box = ch.get(c) or {}
            bound = box.get("bound") or {}
            for item, q in (box.get("items") or {}).items():
                q = int(q)
                m = meta.get(int(item)) or {}
                unknown = False
                if sellable:
                    if m.get("binding") in NEVER_SOLD:
                        continue
                    q -= int(bound.get(str(item)) or 0)
                    unknown = (c != "mail" and "bound" not in box and m.get("binding") == "ON_EQUIP"
                               and bool(m.get("equippable")))
                if q > 0:
                    rows.append({"char": ch.get("name") or key, "container": c, "item": int(item), "qty": q,
                                 **({"bound_unknown": True} if unknown else {})})
        for a in (ch.get("auctions") or {}).get("list") or []:
            if isinstance(a, dict) and a.get("item"):
                rows.append({"char": ch.get("name") or key, "container": "auctions", "item": int(a["item"]), "qty": int(a.get("qty") or 1)})
    df = pd.DataFrame(rows, columns=["char", "container", "item", "qty", "bound_unknown"])
    df["bound_unknown"] = df["bound_unknown"].fillna(False).astype(bool)
    return df


def total_gold(inv: dict) -> int:
    total = 0
    for ch in (inv.get("chars") or {}).values():
        total += int(ch.get("money") or 0)
        total += int((ch.get("mail") or {}).get("money") or 0)
    return total


def professions(inv: dict) -> dict[str, list[dict]]:
    out = {}
    for key, ch in (inv.get("chars") or {}).items():
        profs = ch.get("professions") or []
        if isinstance(profs, dict):
            profs = list(profs.values())
        out[ch.get("name") or key] = [p for p in profs if isinstance(p, dict)]
    return out


def profession_names(inv: dict) -> set[str]:
    return {p.get("name") for ps in professions(inv).values() for p in ps if p.get("name")}


def cooldowns(inv: dict, now: datetime) -> list[dict]:
    out = []
    for key, ch in (inv.get("chars") or {}).items():
        for recipe, ready in (ch.get("cooldowns") or {}).items():
            try:
                ready_dt = datetime.fromtimestamp(float(ready), tz=timezone.utc)
            except (TypeError, ValueError, OverflowError, OSError):     # 1e20 or inf: no date, not a failed plan
                continue
            out.append({"char": ch.get("name") or key, "recipe": recipe, "ready_at": ready_dt.isoformat(),
                        "ready": ready_dt <= now})
    return sorted(out, key=lambda x: x["ready_at"])


# ------------------------------------------------------------------------------- bets
def load_manual_bets(path: Path, name_to_id: dict[str, int]) -> list[dict]:
    raw = load_yaml(path, {}) or {}
    out = []
    for b in raw.get("bets", []) or []:
        b = dict(b)
        item = b.get("item")
        if isinstance(item, str):
            from .universe import norm
            b["item_id"] = name_to_id.get(norm(item))
        else:
            b["item_id"] = item
        for k in ("entry", "target", "exit_price"):
            if b.get(k) is not None:
                b[k + "_copper"] = parse_price(b[k])
        out.append(b)
    return out


def parse_price(v) -> int:
    """'1g 20s', '35s', '0.35g', 3500 (copper), 0.35 (gold) -> copper. Text without a unit follows the same rule as a
    YAML number: a whole number is copper, a decimal is gold (`wowgold bet add --entry 600` stores the text '600',
    which used to read as 600g, 10,000 times the 600c that bets.yaml documents)."""
    if isinstance(v, bool):
        raise ValueError(f"not a price: {v!r}")
    if isinstance(v, int):
        return v
    if isinstance(v, float):
        return to_copper(v)
    s = str(v).strip().lower().replace(",", "")
    if s.isdigit():
        return int(s)
    total = 0.0
    unit_map = {"g": 10_000, "s": 100, "c": 1}
    matched = False
    import re
    for qty, unit in re.findall(r"([\d.]+)\s*([gsc])", s):
        total += float(qty) * unit_map[unit]
        matched = True
    if matched:
        return int(round(total))
    return to_copper(float(s))


def open_auto_bets(auto_bets: list[dict], inv: dict | None) -> list[dict]:
    """Auto-linked bets with what is still in them. A bet is open while its units are still held (bags, bank, mail or
    listed on the AH); selling them closes it and frees its War Chest money. Held units go to an item's oldest bet
    first, so a purchase logged twice can't be counted twice. `qty` becomes the units still held (`qty_bought` keeps
    the purchase). Without a synced inventory nothing can be said, so every bet stays as it was."""
    if not (inv or {}).get("chars"):
        return [dict(b) for b in auto_bets]
    h = holdings(inv)
    left = {int(k): int(v) for k, v in h.groupby("item")["qty"].sum().items()} if not h.empty else {}
    out = []
    for b in sorted(auto_bets, key=lambda b: str(b.get("opened") or "")):
        b = dict(b)
        try:
            item, bought = int(b.get("item") or 0), int(b.get("qty") or 0)
        except (TypeError, ValueError):
            out.append(b)
            continue
        take = min(bought, max(0, left.get(item, 0)))
        left[item] = left.get(item, 0) - take
        b["qty_bought"], b["qty"] = bought, take
        if b.get("status", "open") == "open":
            b["status"] = "open" if take > 0 else "closed"
        out.append(b)
    return out


def autolink_purchases(store: Store, events: pd.DataFrame, suggestions_log: list[dict], window_hours: int = 72) -> int:
    """A purchase of an item suggested in the last 72h becomes a tracked bet (data branch), with what it cost in
    all (`cost`, the mail's Amount Paid; `entry` is that per unit, rounded). load_autobets adds the card he placed."""
    if events is None or events.empty:
        return 0
    buys = events[events["e"].isin(["buy", "won"])]
    if buys.empty:
        return 0
    known = {r["event_key"] for r in store.read_jsonl("ledger/autobets.jsonl")}
    sugg = pd.DataFrame(suggestions_log) if suggestions_log else pd.DataFrame()
    if sugg.empty or "opened" not in sugg:
        return 0
    # the paper log's times are ISO text with or without fractions of a second (a run on a whole second writes none),
    # and pandas refuses such a column unless told the format is ISO. A time it can't read matches no purchase.
    opened = pd.to_datetime(sugg["opened"], format="ISO8601", utc=True, errors="coerce")
    rows = []
    for e in buys.itertuples(index=False):
        if e.key in known or pd.isna(getattr(e, "item", None)):
            continue
        cand = sugg[(sugg["item"] == int(e.item)) & (opened <= e.ts) & (opened >= e.ts - pd.Timedelta(hours=window_hours))]
        if cand.empty:
            continue
        s = cand.iloc[-1]
        qty = int(getattr(e, "qty", 1) or 1)
        unit, total = getattr(e, "unit", None), getattr(e, "total", None)
        if total is not None and not pd.isna(total) and float(total) > 0:
            cost = int(round(float(total)))            # commodities fill across price levels: the total is the truth
        else:
            cost = int(round(float(unit) * qty)) if unit is not None and not pd.isna(unit) else 0
        rows.append({"event_key": e.key, "suggestion": s["id"], "kind": s["kind"], "item": int(e.item), "name": s.get("name"),
                     "opened": e.ts.isoformat(), "qty": qty, "entry": int(round(cost / max(1, qty))), "cost": cost,
                     "target": int(s["target"]), "target_date": s["target_date"], "play_money": True})
    return store.append_jsonl("ledger/autobets.jsonl", rows) if rows else 0


# --------------------------------------------------------------------------- portfolio
def portfolio(inv: dict, view: pd.DataFrame, events: pd.DataFrame, meta: dict[int, dict], cut: float = 0.05) -> dict:
    h = holdings(inv, meta, sellable=True)    # soulbound, bind-on-pickup and quest items are not his to sell
    positions = []
    known = event_names(events)
    if not h.empty:
        agg = h.groupby("item")["qty"].sum()
        where = h.groupby("item").apply(lambda g: {f"{r.char}:{r.container}": int(r.qty) for r in g.itertuples()}, include_groups=False)
        cost = _fifo_cost(events)
        for item, qty in agg.items():
            mkt = float(view["mkt"].get(item)) if (not view.empty and item in view.index) else None
            low = (float(view["min"].get(item)) if ("min" in view and not view.empty and item in view.index
                                                    and pd.notna(view["min"].get(item)) and view["min"].get(item) > 0) else None)
            # what posting it today would fetch: the lowest listing (the plan matches it), not the typical price
            # (Small Egg showed a +64s gain at 2s 80c typical while selling at the 1s 90c lowest lost money)
            px = min(x for x in (mkt, low) if x) if (mkt or low) else None
            name = (meta.get(int(item)) or {}).get("name") or known.get(int(item)) or f"item {item}"
            basis = cost.get(int(item))
            value = px * qty * (1 - cut) if px else None
            positions.append({
                "item": int(item), "name": name, "qty": int(qty), "where": where.get(item, {}),
                "listed": sum(int(q) for k, q in (where.get(item, {}) or {}).items() if str(k).endswith(":auctions")),
                "mkt": round(mkt) if mkt else None, "price": round(px) if px else None,
                "value": round(value) if value else None,
                "basis_unit": round(basis) if basis else None,
                "unrealized": round(value - basis * qty) if (value and basis) else None,
            })
    positions.sort(key=lambda p: -(p["value"] or 0))
    realized = _realized(events)
    return {
        "gold": total_gold(inv),
        "inventory_value": int(sum(p["value"] or 0 for p in positions)),
        "positions": positions,
        "realized": realized,
    }


def _fifo_cost(events: pd.DataFrame) -> dict[int, float]:
    """Average unit cost of what is still held from AH purchases (simple FIFO over buy/sell)."""
    if events is None or events.empty or "e" not in events:
        return {}
    lots: dict[int, list[list[float]]] = {}
    for e in events.itertuples(index=False):
        item = getattr(e, "item", None)
        if item is None or pd.isna(item):
            continue
        item = int(item)
        qty = int(getattr(e, "qty", 0) or 0)
        if e.e in ("buy", "won") and qty > 0:
            total = getattr(e, "total", None)
            unit = float(total) / qty if total is not None and not pd.isna(total) and float(total) > 0 else getattr(e, "unit", None)
            if unit is not None and not pd.isna(unit) and unit:
                lots.setdefault(item, []).append([qty, float(unit)])
        elif e.e == "sold" and qty > 0 and item in lots:
            left = qty
            while left > 0 and lots[item]:
                take = min(left, lots[item][0][0])
                lots[item][0][0] -= take
                left -= take
                if lots[item][0][0] <= 0:
                    lots[item].pop(0)
    out = {}
    for item, ls in lots.items():
        q = sum(l[0] for l in ls)
        if q > 0:
            out[item] = sum(l[0] * l[1] for l in ls) / q
    return out


def _realized(events: pd.DataFrame) -> dict:
    if events is None or events.empty or "e" not in events:
        return {"sales_net": 0, "purchases": 0, "deposits_lost": 0}
    sold = events[events["e"] == "sold"]
    buys = events[events["e"].isin(["buy", "won"])]
    sales_net = int(sold.get("net", pd.Series(dtype=float)).fillna(0).sum()) if not sold.empty else 0
    purchases = 0
    if not buys.empty:
        tot = buys.get("total", pd.Series(dtype=float))
        purchases = int(tot.fillna(0).sum())
    return {"sales_net": sales_net, "purchases": purchases}
