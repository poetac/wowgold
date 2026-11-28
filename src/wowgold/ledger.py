"""Your side of the market: addon sync ingestion, inventory across characters, transactions, bets, portfolio.

Sources:
  data branch  sync/<account>/WowGold.lua   raw SavedVariables uploaded by the Mac sync (see mac/)
  data branch  ledger/inventory.json         merged latest inventory per character and container
  data branch  ledger/events/YYYY-MM.jsonl   de-duplicated AH/mail events logged by the addon
  data branch  ledger/autobets.jsonl         purchases that matched a suggestion (auto-linked bets)
  data branch  inbox/decisions.jsonl         decisions clicked in the addon's Quest Log (and sent from Discord)
  data branch  static/vendor_sell_client.json  merchant prices as the game client reports them (the ground truth)
  main branch  ledger/bets.yaml              bets you record by hand (thesis, target, play money flag)
"""

from __future__ import annotations

import hashlib
import json
import logging
import os
import re
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd

from .config import load_yaml
from .luaparse import LuaParseError, parse_savedvariables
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


def ingest_sync(store: Store) -> dict:
    """Parse every changed SavedVariables upload and merge it into inventory + events."""
    sync_dir = store.root / "sync"
    state = store.read_json("state/ingest.json", {}) or {}
    inv = store.read_json("ledger/inventory.json", {"chars": {}}) or {"chars": {}}
    report = {"files": 0, "chars": 0, "new_events": 0, "errors": []}
    if not sync_dir.exists():
        return report
    for f in sorted(sync_dir.glob("*/WowGold.lua")):
        sha = _sha(f)
        rel = str(f.relative_to(store.root))
        if state.get(rel) == sha:
            continue
        try:
            db = parse_savedvariables(f.read_text(encoding="utf-8", errors="replace")).get("WowGoldDB") or {}
        except (LuaParseError, RecursionError, ValueError) as exc:
            report["errors"].append(f"{rel}: {type(exc).__name__}: {str(exc)[:200]}")
            continue
        account = f.parent.name
        report["files"] += 1
        try:
            for key, ch in (db.get("chars") or {}).items():
                if not isinstance(ch, dict):
                    continue
                merged = inv["chars"].setdefault(str(key), {})
                merged.pop("account", None)      # never stored: an account alias is the Mac's business
                _merge_char(merged, ch)
                report["chars"] += 1
            report["new_events"] += _merge_events(store, db.get("log") or [], account)
            report["items_named"] = report.get("items_named", 0) + _merge_client_items(store, db.get("items"))
            report["decisions"] = report.get("decisions", 0) + _merge_decisions(store, db.get("decisions"))
            new, changed = _merge_vendor(store, db.get("vendor"))
            report["vendor_new"] = report.get("vendor_new", 0) + new
            report["vendor_changed"] = report.get("vendor_changed", 0) + changed
        except (ValueError, TypeError, OverflowError, KeyError, RecursionError) as exc:  # one bad file can't stop the others
            report["errors"].append(f"{rel}: {type(exc).__name__}: {str(exc)[:200]}")
            continue
        state[rel] = sha
    # uploads that are gone (an account alias retired by the Mac sync) leave no trace in the ingest state
    state = {k: v for k, v in state.items() if (store.root / k).exists()}
    inv["updated"] = datetime.now(timezone.utc).isoformat()
    store.write_json("ledger/inventory.json", inv)
    store.write_json("state/ingest.json", state)
    report["aliases_scrubbed"] = scrub_aliases(store)
    return report


_ALIAS = re.compile(r"^acct-[0-9a-f]{8}$")


def scrub_aliases(store: Store) -> int:
    """Remove the old per-account alias from the event log and the inventory (it was an unsalted hash of the WoW
    account folder's name, so it could be reversed; nothing reads it). Idempotent; returns files rewritten."""
    n = 0
    d = store.root / "ledger" / "events"
    for f in sorted(d.glob("*.jsonl")) if d.exists() else []:
        rel = str(f.relative_to(store.root))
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
        try:
            at = int(float(d.get("at") or 0))
        except (TypeError, ValueError):
            continue
        if at <= 0:
            continue
        by = str(d.get("by") or "?")
        uid = str(d.get("uid") or "")
        if not _ADDON_UID.match(uid):
            uid = f"addon:{by}:{at}:{n}"
        rows.append({"uid": uid, "source": "addon", "at": datetime.fromtimestamp(at, tz=timezone.utc).isoformat(),
                     "kind": kind, "target": str(target), "action": action, "by": by})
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
        try:
            item, price, t = int(k), int(e.get("p")), int(float(e.get("t")))
        except (TypeError, ValueError):
            continue
        if item <= 0 or price < 0 or t <= 0:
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
    """Names the addon got from the game client. They replace offline (Classic dataset) entries, never API ones."""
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
        if not isinstance(c, dict) or not c.get("n"):
            continue
        cur = meta.get(i)
        if cur is None or (cur.get("source") == "wow-classic-items") or (cur.get("source") == "client" and cur.get("name") != c.get("n")):
            rows.append(client_item(i, c))
    return store.add_items_meta(rows) if rows else 0


def _merge_char(merged: dict, ch: dict) -> None:
    for k in ("name", "realm", "faction", "class", "race", "level"):
        if ch.get(k) is not None:
            merged[k] = ch[k]
    if (ch.get("moneyAt") or 0) >= (merged.get("moneyAt") or 0) and ch.get("money") is not None:
        merged["money"], merged["moneyAt"] = int(ch["money"]), ch.get("moneyAt") or 0
    for k in ("professions", "recipes"):
        if ch.get(k):
            merged[k] = ch[k]
    if ch.get("cooldowns"):
        cds = merged.setdefault("cooldowns", {})
        cds.update(ch["cooldowns"])
    for c in CONTAINERS:
        new = ch.get(c)
        if not isinstance(new, dict):
            continue
        if (new.get("at") or 0) >= ((merged.get(c) or {}).get("at") or 0):
            if c == "auctions":
                merged[c] = {"at": new.get("at"), "list": new.get("list") or []}
            else:
                items = new.get("items") or {}
                if isinstance(items, list):  # empty Lua table parses as list
                    items = {}
                merged[c] = {"at": new.get("at"), "items": {str(k): int(v) for k, v in items.items()},
                             **({"money": int(new.get("money") or 0)} if c == "mail" else {}),
                             **({k: int(new[k]) for k in ("slots", "free") if isinstance(new.get(k), (int, float))}
                                if c == "bags" else {})}


def _merge_events(store: Store, events: list, account: str) -> int:
    if not isinstance(events, list):
        events = list(events.values()) if isinstance(events, dict) else []
    by_month: dict[str, list[dict]] = {}
    for e in events:
        if not isinstance(e, dict) or "t" not in e:
            continue
        e = dict(e)
        e["key"] = _event_key(e)
        month = datetime.fromtimestamp(float(e["t"]), tz=timezone.utc).strftime("%Y-%m")
        by_month.setdefault(month, []).append(e)
    n = 0
    for month, evs in by_month.items():
        rel = f"ledger/events/{month}.jsonl"
        known = {r.get("key") for r in store.read_jsonl(rel)}
        fresh = [e for e in evs if e["key"] not in known]
        # keep order and drop duplicates within the batch
        seen, uniq = set(), []
        for e in sorted(fresh, key=lambda x: x["t"]):
            if e["key"] not in seen:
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
        rows.extend(store.read_jsonl(str(f.relative_to(store.root))))
    if not rows:
        return pd.DataFrame()
    df = normalize_events(pd.DataFrame(rows))
    twins = df.attrs.get("won_twins", [])
    df["ts"] = pd.to_datetime(df["t"], unit="s", utc=True)
    df = df.sort_values("ts").reset_index(drop=True)
    df.attrs["won_twins"] = twins
    return df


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


def load_autobets(store: Store, events: pd.DataFrame | None) -> list[dict]:
    """Purchases linked to suggestions, without the ones linked from a duplicate "Auction won" invoice."""
    twins = set((events.attrs.get("won_twins") if events is not None else None) or [])
    return [b for b in store.read_jsonl("ledger/autobets.jsonl") if b.get("event_key") not in twins]


_SUBJECT_QTY = re.compile(r"\((\d+)\)\s*$")
def normalize_events(df: pd.DataFrame) -> pd.DataFrame:
    """Repair what older addon versions logged wrong (F11), at read time (the log itself is append-only):
    * a sale was logged twice: once with its money, again with net 0 after the money was taken
    * its quantity was 0 (the stack size is in the subject: "Auction successful: Kingsblood (2)")
    * its "gross" was the stack size; the real gross is net + cut - deposit (what the buyer paid)
    * a purchase was logged twice: once by the buy hook ("buy") and again by its "Auction won" mail ("won")"""
    if df is None or df.empty or "e" not in df:
        return df
    df = df.copy()
    # a purchase logged twice: at the AH and again from its "Auction won" mail (won_twins)
    twins_won = won_twins(df)
    if twins_won:
        df = df[~((df["e"] == "won") & df["key"].isin(twins_won))]
    df.attrs["won_twins"] = sorted(twins_won)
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
    return df


# ------------------------------------------------------------------------------ holdings
def holdings(inv: dict) -> pd.DataFrame:
    """Rows: char, container, item, qty."""
    rows = []
    for key, ch in (inv.get("chars") or {}).items():
        for c in ("bags", "bank", "mail"):
            for item, q in ((ch.get(c) or {}).get("items") or {}).items():
                rows.append({"char": ch.get("name") or key, "container": c, "item": int(item), "qty": int(q)})
        for a in (ch.get("auctions") or {}).get("list") or []:
            if isinstance(a, dict) and a.get("item"):
                rows.append({"char": ch.get("name") or key, "container": "auctions", "item": int(a["item"]), "qty": int(a.get("qty") or 1)})
    return pd.DataFrame(rows, columns=["char", "container", "item", "qty"])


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
            except (TypeError, ValueError):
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
    """A purchase of an item suggested in the last 72h becomes a tracked bet (data branch)."""
    if events is None or events.empty:
        return 0
    buys = events[events["e"].isin(["buy", "won"])]
    if buys.empty:
        return 0
    known = {r["event_key"] for r in store.read_jsonl("ledger/autobets.jsonl")}
    sugg = pd.DataFrame(suggestions_log) if suggestions_log else pd.DataFrame()
    rows = []
    for e in buys.itertuples(index=False):
        if e.key in known or pd.isna(getattr(e, "item", None)):
            continue
        if sugg.empty:
            continue
        cand = sugg[(sugg["item"] == int(e.item)) & (pd.to_datetime(sugg["opened"]) <= e.ts) &
                    (pd.to_datetime(sugg["opened"]) >= e.ts - pd.Timedelta(hours=window_hours))]
        if cand.empty:
            continue
        s = cand.iloc[-1]
        unit = getattr(e, "unit", None)
        if (unit is None or pd.isna(unit)) and getattr(e, "total", None) and getattr(e, "qty", None):
            unit = float(e.total) / max(1, float(e.qty))
        rows.append({"event_key": e.key, "suggestion": s["id"], "kind": s["kind"], "item": int(e.item), "name": s.get("name"),
                     "opened": e.ts.isoformat(), "qty": int(getattr(e, "qty", 1) or 1), "entry": int(unit or 0),
                     "target": int(s["target"]), "target_date": s["target_date"], "play_money": True})
    return store.append_jsonl("ledger/autobets.jsonl", rows) if rows else 0


# --------------------------------------------------------------------------- portfolio
def portfolio(inv: dict, view: pd.DataFrame, events: pd.DataFrame, meta: dict[int, dict], cut: float = 0.05) -> dict:
    h = holdings(inv)
    positions = []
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
            name = (meta.get(int(item)) or {}).get("name") or f"item {item}"
            basis = cost.get(int(item))
            value = px * qty * (1 - cut) if px else None
            positions.append({
                "item": int(item), "name": name, "qty": int(qty), "where": where.get(item, {}),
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
            unit = getattr(e, "unit", None)
            if unit is None or pd.isna(unit):
                total = getattr(e, "total", None)
                unit = float(total) / qty if total and not pd.isna(total) else None
            if unit:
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
