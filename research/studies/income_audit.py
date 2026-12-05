#!/usr/bin/env python3
"""Where his gold comes from and where it leaks: an audit of his own synced records.

The riding outlook reads one number a day, the gold on his characters (state/gold_history.json). That number moves
for many reasons: auction sales, deposits, what he buys to trade, what he buys to play (gear, bags, potions), and
what the log never sees (loot and quest coin, vendor sales and buys, training, repairs, mail between characters).
This script takes the number apart.

  1. Gold over time: every sync of ledger/inventory.json in the data branch's history (--git-repo/--git-ref) gives
     each character's money at its `moneyAt`; the log's money flows between two such points are set against the
     change, and what is left is the part the log cannot see.
  2. His listings: each post (the addon logs item, quantity, unit price and length code, then the game's id for
     each auction it made) is followed to its end. The game's AUCTION_CANCELED event, logged as "cancelled_now",
     fires when one of his auctions leaves his list for ANY reason: a buyer (Nov 30: five of the alt's posts were
     "cancelled" a minute after posting and the sale mails for all five came an hour later), its time running out,
     or a real cancel (that one returns the goods by mail at once as "Auction cancelled"). So: gone at its end is an
     expiry; gone before its end is a sale unless a cancel mail says otherwise or he clicked cancel on it (the
     addon marks those `asked` from Dec 2, 2026); a sale whose mail has not been read
     is money on the way. A deposit is lost on expiry or cancel.
  3. Trading: per good, what he paid, what came back, and what is still held (valued at the lowest listing the
     hourly rows last saw, after the 5% cut), so a purchase that lost money shows.
  4. Stock: what his bags, bank and mailbox hold that the market would buy, at the lowest listing after the cut,
     against what a merchant pays.

Input: --data, a copy of the data branch (ledger/events/*.jsonl, ledger/inventory.json, static/items.jsonl,
static/client/items.jsonl, hourly/<house>/); --archives (optional), a directory of h<house>_<day>.csv.gz hourly
archives (lows for every good, not only the tracked ones); --git-repo and --git-ref (optional), a clone that has the
data branch, for the money history. Prices are copper.

Output: derived numbers only (characters are "main" and "alt" by level; no names of other players exist in his log).

Run:  PYTHONPATH=src python research/studies/income_audit.py --data /tmp/ds --archives /tmp/arch \
          --git-repo . --git-ref origin/data --out /tmp/income.json
"""
from __future__ import annotations

import argparse
import gzip
import json
import re
import subprocess
from collections import defaultdict
from pathlib import Path

import pandas as pd

try:
    from wowgold.ledger import normalize_events
except ImportError:  # pragma: no cover - the script still runs without the package, minus the old-version repairs
    def normalize_events(df):
        return df

CUT = 0.05
POST_HOURS = {1: 2, 2: 8, 3: 24}                 # the addon's length code -> hours (ledger.POST_HOURS)
DEPOSIT_RATE = {2: 0.05, 8: 0.20, 24: 0.60}     # deposit per unit as a share of the merchant price (plan.DEPOSIT_RATE)
AT_END_MIN = 5                                    # gone this close to its end: the game ended it (an expiry)
POSTED_GAP_S = 10                                 # the game's id for a post is logged within seconds of it
MAIL_DELAY_H = 1.0                                # a sale's money reaches the mailbox an hour after the sale
DAY_START_H = 10                                  # a market day starts 10:00 UTC
_SUBJECT = re.compile(r"^[^:]*:\s*(.*?)(?:\s*\((\d+)\))?\s*$")


# ------------------------------------------------------------------------------------------------ input
def read_events(data: Path) -> pd.DataFrame:
    """His addon log (the characters' own rows; Auctionator's post history has no outcomes and is left out),
    repaired as the pipeline reads it, with two more repairs this audit needs:
      * a purchase of gear can be logged twice by the buy hook (once with its item, once without): one per auction id
      * "cancelled_now" with id 0 follows every commodity purchase: not an auction of his"""
    rows = []
    for f in sorted((Path(data) / "ledger" / "events").glob("*.jsonl")):
        rows += [json.loads(line) for line in f.read_text(encoding="utf-8").splitlines() if line.strip()]
    return prepare_events(rows)


def prepare_events(rows: list[dict]) -> pd.DataFrame:
    if not rows:
        return pd.DataFrame(columns=["t", "e", "c", "ts"])
    df = pd.DataFrame(rows)
    for col in ("account", "source", "c"):                     # Auctionator's post history (its "unit" is a stack's price)
        if col in df:
            df = df[df[col].fillna("") != "auctionator"]
    for c in ("item", "qty", "unit", "total", "net", "cut", "deposit", "id", "dur", "subject", "name", "c", "buyout"):
        if c not in df:
            df[c] = None
    df = normalize_events(df.reset_index(drop=True))
    df["ts"] = pd.to_datetime(pd.to_numeric(df["t"]), unit="s", utc=True)
    df = df.sort_values("ts", kind="mergesort").reset_index(drop=True)
    aid = pd.to_numeric(df["id"], errors="coerce")
    buy = df["e"] == "buy"
    keep = ~((df["e"] == "cancelled_now") & ~aid.gt(0))
    gear = df[buy & aid.gt(0)]
    for _, same in gear.groupby([gear["c"], aid[gear.index]]):
        if len(same) > 1:                      # of two rows for one auction keep the one that names the item
            named = same.index[same["item"].notna()]
            keep[same.index] = False
            keep[named[0] if len(named) else same.index[0]] = True
    return df[keep].reset_index(drop=True)


def catalog(data: Path) -> tuple[dict[int, dict], dict[str, int]]:
    """id -> {name, sell, cls} and name -> id, from the static item tables. The game client's own table comes first:
    the older web table has stale merchant prices (Minor Mana Oil 10s there, 5s in the client and at the merchant)."""
    info: dict[int, dict] = {}
    for f in (Path(data) / "static" / "client" / "items.jsonl", Path(data) / "static" / "items.jsonl"):
        if not f.exists():
            continue
        for line in f.read_text(encoding="utf-8").splitlines():
            try:
                r = json.loads(line)
            except ValueError:
                continue
            i = r.get("id")
            if not i:
                continue
            name = r.get("name") or r.get("n")
            sell = r.get("sell", r.get("s"))
            cur = info.setdefault(int(i), {})
            if name and not cur.get("name"):
                cur["name"] = name
            if sell is not None and cur.get("sell") is None:
                cur["sell"] = int(sell)
            if r.get("class") and not cur.get("cls"):
                cur["cls"] = r["class"]
    names = {v["name"]: k for k, v in info.items() if v.get("name")}
    return info, names


def inventory_docs_from_git(repo: Path, ref: str, path: str = "ledger/inventory.json") -> list[dict]:
    """Every committed version of the inventory on `ref` (oldest first)."""
    log = subprocess.run(["git", "-C", str(repo), "log", "--format=%H", ref, "--", path],
                         capture_output=True, text=True, check=True, encoding="utf-8").stdout.split()
    if not log:
        return []
    out = subprocess.run(["git", "-C", str(repo), "cat-file", "--batch"], input="".join(f"{h}:{path}\n" for h in log).encode(),
                         capture_output=True, check=True).stdout
    docs, i = [], 0
    while i < len(out):
        nl = out.index(b"\n", i)
        head = out[i:nl].split()
        if len(head) < 3 or head[1] == b"missing":
            i = nl + 1
            continue
        n = int(head[2])
        try:
            docs.append(json.loads(out[nl + 1:nl + 1 + n]))
        except ValueError:
            pass
        i = nl + 1 + n + 1
    return docs[::-1]


def money_points(docs: list[dict]) -> pd.DataFrame:
    """One row per (character, moneyAt): money in the bags and in the mailbox, level."""
    rows = {}
    for d in docs:
        for key, ch in ((d or {}).get("chars") or {}).items():
            at = ch.get("moneyAt")
            if not at or ch.get("money") is None:
                continue
            mail = ch.get("mail") or {}
            rows[(ch.get("name") or key, int(at))] = {
                "c": ch.get("name") or key, "t": int(at), "money": int(ch["money"]),
                "mail_money": int(mail.get("money") or 0), "level": ch.get("level")}
    df = pd.DataFrame(list(rows.values()), columns=["c", "t", "money", "mail_money", "level"])
    if df.empty:
        return df
    df["ts"] = pd.to_datetime(df["t"], unit="s", utc=True)
    return df.sort_values(["c", "t"]).reset_index(drop=True)


def read_lows(data: Path, archives: Path | None, items: set[int], house: int = 114) -> dict[int, pd.DataFrame]:
    """item -> rows (ts, min, qty) of the hourly lowest listing, from the archives and the tracked hourly rows."""
    frames = []
    if archives:
        for f in sorted(Path(archives).glob(f"h{house}_*.csv.gz")):
            with gzip.open(f, "rt", encoding="utf-8") as fh:
                frames.append(pd.read_csv(fh, usecols=["ts", "item", "min", "qty"]))
    hdir = Path(data) / "hourly" / str(house)
    for f in sorted(hdir.glob("*/*.csv")):
        try:
            frames.append(pd.read_csv(f, usecols=["ts", "item", "min", "qty"]))
        except ValueError:
            continue
    if not frames:
        return {}
    df = pd.concat(frames, ignore_index=True)
    df = df[df["item"].isin(items)].copy()
    df["ts"] = pd.to_datetime(df["ts"], utc=True)
    df = df.drop_duplicates(["ts", "item"]).sort_values("ts")
    return {int(i): g[["ts", "min", "qty"]].reset_index(drop=True) for i, g in df.groupby("item")}


def low_at(lows: dict[int, pd.DataFrame], item: int, t: pd.Timestamp, within_h: float = 3) -> int | None:
    g = lows.get(int(item))
    if g is None or g.empty:
        return None
    before = g[(g["ts"] <= t) & (g["ts"] >= t - pd.Timedelta(hours=within_h))]
    return int(before["min"].iloc[-1]) if len(before) else None


def value_low(lows: dict[int, pd.DataFrame], item: int, now: pd.Timestamp) -> int | None:
    """min(latest low, median low of the last 24 hours): the value red team B kept (WAVE2, selling)."""
    g = lows.get(int(item))
    if g is None or g.empty:
        return None
    g = g[g["ts"] <= now]
    if g.empty:
        return None
    last = g["ts"].iloc[-1]
    if now - last > pd.Timedelta(hours=48):
        return None
    day = g[g["ts"] >= last - pd.Timedelta(hours=24)]
    return int(min(g["min"].iloc[-1], day["min"].median()))


# ------------------------------------------------------------------------------------------------ listings
def deposit(qty: int, sell: int | None, hours: int) -> int:
    """floor(merchant price x quantity x rate), at least 1c (plan.deposit)."""
    return max(1, int(qty * max(0, sell or 0) * DEPOSIT_RATE.get(hours, 0.6)))


def listings(ev: pd.DataFrame, info: dict[int, dict]) -> list[dict]:
    """One entry per post, with the game's ids of the auctions it made."""
    posts = ev[(ev["e"] == "post") & ev["item"].notna()]
    posted = ev[ev["e"] == "posted"]
    used: set = set()
    out = []
    for i, r in posts.iterrows():
        qty = int(r["qty"] or 0)
        if qty <= 0:
            continue
        code = r.get("dur")
        hours = POST_HOURS.get(int(code), 24) if code is not None and pd.notna(code) else 24
        ids, last = [], r["ts"]
        for j, p in posted[(posted["c"] == r["c"]) & (posted["ts"] >= r["ts"])].iterrows():
            if j in used or (p["ts"] - last) > pd.Timedelta(seconds=POSTED_GAP_S):
                if j in used:
                    continue
                break
            used.add(j)
            last = p["ts"]
            ids.append(int(p["id"]))
            if len(ids) >= qty:
                break
        item = int(r["item"])
        sell = (info.get(item) or {}).get("sell")
        commodity = r.get("commodity") is True
        n = 1 if commodity or len(ids) <= 1 else len(ids)          # gear: one auction (and one deposit) a piece
        unit = int(r["unit"] or 0)
        buyout = r.get("buyout")
        if n > 1 and buyout is not None and pd.notna(buyout):
            # the addon logs a gear post's unit as buyout / quantity, but each of its auctions is one piece at the
            # buyout (Dec 1: 31 auctions logged "unit 100, buyout 3100"; the lowest listing an hour on was 31s)
            unit = int(buyout)
        out.append({"c": r["c"], "item": item, "qty": qty, "unit": unit, "hours": hours,
                    "t": r["ts"], "end": r["ts"] + pd.Timedelta(hours=hours), "ids": ids,
                    "commodity": commodity, "deposit": n * deposit(qty // n, sell, hours),
                    "sold": 0, "expired": 0, "cancelled": 0, "net": 0, "gone": [], "mail_deposit": 0})
    return out


def _mail_item(r, names: dict[str, int]) -> tuple[int | None, int]:
    m = _SUBJECT.match(str(r.get("subject") or ""))
    item = r.get("item")
    if (item is None or pd.isna(item)) and m:
        item = names.get(m.group(1))
    qty = r.get("qty")
    if (qty is None or pd.isna(qty) or qty <= 0) and m:
        qty = int(m.group(2) or 1)
    return (int(item) if item is not None and not pd.isna(item) else None), int(qty or 0)


def outcomes(posts: list[dict], ev: pd.DataFrame, names: dict[str, int], now: pd.Timestamp) -> dict:
    """Sets sold/expired/cancelled units on each post from the mails (oldest post first) and the gone events, and
    returns the mails that belong to posts made before the log began (`earlier`)."""
    by_id = {}
    for x in posts:
        for a in x["ids"]:
            by_id[a] = x
    gone = ev[(ev["e"] == "cancelled_now")]
    bought = set(pd.to_numeric(ev.loc[ev["e"] == "buy", "id"], errors="coerce").dropna().astype(int))
    asked = gone["asked"] if "asked" in gone else pd.Series([None] * len(gone), index=gone.index)
    for a, t, mine in zip(pd.to_numeric(gone["id"], errors="coerce"), gone["ts"], asked):
        if pd.notna(a) and int(a) in by_id and int(a) not in bought:
            if pd.api.types.is_bool(mine) and bool(mine):   # he clicked cancel on it (the addon says so from Dec 2, 2026)
                by_id[int(a)]["cancel_clicked"] = by_id[int(a)].get("cancel_clicked", 0) + 1
            else:
                by_id[int(a)]["gone"].append(t)
    earlier = {"sold_mails": 0, "net": 0}
    for _, r in ev[ev["e"].isin(["sold", "expired", "cancelled"])].iterrows():
        item, qty = _mail_item(r, names)
        kind = r["e"]
        cands = [x for x in posts if x["c"] == r["c"] and x["t"] <= r["ts"] and (item is None or x["item"] == item)
                 and x["sold"] + x["expired"] + x["cancelled"] < x["qty"]]
        if kind == "expired":
            cands = [x for x in cands if r["ts"] >= x["end"] - pd.Timedelta(minutes=AT_END_MIN)]
        if item is None or not cands:
            if kind == "sold":
                earlier["sold_mails"] += 1
                earlier["net"] += int(r.get("net") or 0)
            continue
        exact = [x for x in cands if x["qty"] - x["sold"] - x["expired"] - x["cancelled"] == qty]
        left = qty
        for x in (exact or cands):
            take = min(left, x["qty"] - x["sold"] - x["expired"] - x["cancelled"])
            x[kind] += take
            if kind == "sold":
                share = take / qty if qty else 1
                x["net"] += int(round(float(r.get("net") or 0) * share))
                x["mail_deposit"] += int(round(float(r.get("deposit") or 0) * share))
                x.setdefault("sold_mail_at", r["ts"])
            left -= take
            if left <= 0:
                break
    for x in posts:
        done = x["sold"] + x["expired"] + x["cancelled"]
        rest = x["qty"] - done
        x["pending"] = x["expired_unmailed"] = x["open"] = x["unknown"] = 0
        if rest <= 0:
            continue
        clicked = min(rest, x.get("cancel_clicked", 0))           # gear: one piece per auction he cancelled
        if x.get("cancel_clicked") and (x["commodity"] or len(x["ids"]) <= 1):
            clicked = rest                                       # the one auction of the post: all of what is left
        x["cancelled"] += clicked                                # its goods come back by mail; the deposit is lost
        rest -= clicked
        if rest <= 0:
            continue
        early = [t for t in x["gone"] if t < x["end"] - pd.Timedelta(minutes=AT_END_MIN)]
        at_end = [t for t in x["gone"] if t >= x["end"] - pd.Timedelta(minutes=AT_END_MIN)]
        if early and not x["commodity"]:
            n_early = min(rest, len(early) - min(len(early), x["sold"]))
        elif early:
            n_early = rest if not at_end and now >= x["end"] else 0   # a commodity id goes at its last fill
        else:
            n_early = 0
        x["pending"] = n_early                                   # gone before its end, no mail read yet: a sale
        rest -= n_early
        if rest <= 0:
            continue
        if now < x["end"] and not at_end:
            x["open"] = rest
        elif at_end or now >= x["end"]:
            x["expired_unmailed"] = rest
        else:
            x["unknown"] = rest
    return earlier


# ------------------------------------------------------------------------------------------------ money
def flows(ev: pd.DataFrame, posts: list[dict], names: dict[str, int] | None = None) -> pd.DataFrame:
    """Every money movement the log sees, signed copper, at the moment it hits his bags."""
    rows = []
    for x in posts:
        rows.append({"c": x["c"], "ts": x["t"], "kind": "deposit", "amount": -x["deposit"], "item": x["item"]})
    for _, r in ev[ev["e"] == "sold"].iterrows():
        item, _ = _mail_item(r, names or {})
        rows.append({"c": r["c"], "ts": r["ts"], "kind": "sale", "amount": int(r.get("net") or 0), "item": item})
    buys = ev[ev["e"].isin(["buy", "won"])]
    for _, r in buys.iterrows():
        total = r.get("total")
        if total is None or pd.isna(total):
            total = (r.get("unit") or 0) * (r.get("qty") or 0)
        rows.append({"c": r["c"], "ts": r["ts"], "kind": "buy", "amount": -int(total or 0), "item": r.get("item")})
    return pd.DataFrame(rows, columns=["c", "ts", "kind", "amount", "item"])


def reconcile(points: pd.DataFrame, fl: pd.DataFrame) -> list[dict]:
    """Per character, between two money points: the change, what the log explains, and the rest (loot, quests,
    merchants, training, repairs, mail between characters)."""
    out = []
    for c, g in points.groupby("c"):
        g = g.sort_values("t")
        g = g[g["money"] + g["mail_money"] != (g["money"] + g["mail_money"]).shift()]  # only changes
        prev = None
        for _, p in g.iterrows():
            if prev is not None:
                f = fl[(fl["c"] == c) & (fl["ts"] > prev["ts"]) & (fl["ts"] <= p["ts"])]
                change = int(p["money"] + p["mail_money"] - prev["money"] - prev["mail_money"])
                parts = {k: int(v) for k, v in f.groupby("kind")["amount"].sum().items()}
                logged = sum(parts.values())
                out.append({"c": c, "from": prev["ts"], "to": p["ts"], "change": change, "logged": parts,
                            "unlogged": change - logged, "level_from": prev["level"], "level_to": p["level"]})
            prev = p
    return out


def window(points: pd.DataFrame, fl: pd.DataFrame, traded: set, rec: list[dict], alias: dict) -> dict:
    """Between the first and the last money point of each character: the change, split by where it came from.
    A character's first point at zero is taken as unknown (the addon had not read its money yet) and skipped."""
    out = {}
    for c, g in points.sort_values("t").groupby("c"):
        g = g[(g["money"] + g["mail_money"]) > 0] if (g["money"].iloc[0] + g["mail_money"].iloc[0]) == 0 else g
        if len(g) < 2:
            continue
        a, b = g.iloc[0], g.iloc[-1]
        f = fl[(fl["c"] == c) & (fl["ts"] > a["ts"]) & (fl["ts"] <= b["ts"])]
        is_trade = f["item"].isin(traded)
        part = lambda mask, f=f: int(f.loc[mask, "amount"].sum())  # noqa: E731
        un = [r["unlogged"] for r in rec if r["c"] == c and r["from"] >= a["ts"] and r["to"] <= b["ts"]]
        out[alias.get(c, "?")] = {
            "from": a["ts"].isoformat(timespec="minutes"), "to": b["ts"].isoformat(timespec="minutes"),
            "days": round((b["ts"] - a["ts"]).total_seconds() / 86400, 2),
            "change": int(b["money"] + b["mail_money"] - a["money"] - a["mail_money"]),
            "sales_of_his_own_goods": part((f["kind"] == "sale") & ~is_trade),
            "sales_of_goods_bought_to_trade": part((f["kind"] == "sale") & is_trade),
            "buys_to_trade": part((f["kind"] == "buy") & is_trade),
            "buys_to_use": part((f["kind"] == "buy") & ~is_trade),
            "deposits": part(f["kind"] == "deposit"),
            "unlogged_in": sum(u for u in un if u > 0), "unlogged_out": sum(u for u in un if u < 0)}
    return out


def market_day(ts: pd.Timestamp) -> str:
    return (ts - pd.Timedelta(hours=DAY_START_H)).strftime("%Y-%m-%d")


# ------------------------------------------------------------------------------------------------ the audit
def audit(ev: pd.DataFrame, info: dict[int, dict], names: dict[str, int], points: pd.DataFrame,
          inv: dict | None, lows: dict[int, pd.DataFrame], now: pd.Timestamp) -> dict:
    posts = listings(ev, info)
    earlier = outcomes(posts, ev, names, now)
    fl = flows(ev, posts, names)
    rec = reconcile(points, fl) if not points.empty else []

    # characters as main/alt by level, so no name leaves this function
    levels = {}
    for c, ch in ((inv or {}).get("chars") or {}).items():
        levels[ch.get("name") or c] = int(ch.get("level") or 0)
    for c in set(ev["c"].dropna()) | set(points["c"] if not points.empty else []):
        levels.setdefault(c, 0)
    order = sorted(levels, key=lambda c: -levels[c])
    alias = {c: ("main" if k == 0 else "alt" if k == 1 else f"char{k + 1}") for k, c in enumerate(order)}

    # listings
    L = []
    for x in posts:
        low = low_at(lows, x["item"], x["t"])
        lost = (x["expired"] + x["expired_unmailed"] + x["cancelled"]) / x["qty"] * x["deposit"]
        first_gone = min(x["gone"]) if x["gone"] else None
        L.append({"c": alias.get(x["c"], "?"), "item": x["item"], "name": (info.get(x["item"]) or {}).get("name"),
                  "day": market_day(x["t"]), "qty": x["qty"], "unit": x["unit"], "hours": x["hours"],
                  "deposit": x["deposit"], "sold": x["sold"], "pending_sale": x["pending"],
                  "expired": x["expired"] + x["expired_unmailed"], "cancelled": x["cancelled"], "open": x["open"],
                  "net_received": x["net"], "deposit_lost": int(round(lost)),
                  "low_at_post": low, "vs_low": round(x["unit"] / low, 3) if low else None,
                  "hours_to_first_gone": round((first_gone - x["t"]).total_seconds() / 3600, 2) if first_gone is not None else None})
    pending_money = sum(int(p["qty"] and p["pending"] * p["unit"] * (1 - CUT) + p["pending"] / p["qty"] * p["deposit"])
                        for p in posts)
    units = {k: sum(l[k] for l in L) for k in ("qty", "sold", "pending_sale", "expired", "cancelled", "open")}

    # trading: what he bought, by good
    buys = ev[ev["e"].isin(["buy", "won"]) & ev["item"].notna()]
    hold = defaultdict(int)
    for ch in ((inv or {}).get("chars") or {}).values():
        for place in ("bags", "bank"):
            for k, n in ((ch.get(place) or {}).get("items") or {}).items():
                hold[int(k)] += int(n)
        for k, n in ((ch.get("mail") or {}).get("items") or {}).items():
            hold[int(k)] += int(n)
        for a in ((ch.get("auctions") or {}).get("list") or []):
            if isinstance(a, dict) and a.get("item"):
                hold[int(a["item"])] += int(a.get("qty") or 1)
    trades = []
    for item, g in buys.groupby("item"):
        item = int(item)
        tot = pd.to_numeric(g["total"], errors="coerce").fillna(pd.to_numeric(g["unit"], errors="coerce") * pd.to_numeric(g["qty"], errors="coerce"))
        cost, n = int(tot.sum()), int(pd.to_numeric(g["qty"], errors="coerce").sum())
        mine = [x for x in posts if x["item"] == item and x["t"] >= g["ts"].min()]
        back = sum(x["net"] - (x["deposit"] * x["sold"] // x["qty"]) for x in mine)   # sale money less its deposit
        lost_dep = sum(int(round((x["expired"] + x["expired_unmailed"] + x["cancelled"]) / x["qty"] * x["deposit"])) for x in mine)
        pend = sum(int(x["pending"] * x["unit"] * (1 - CUT)) for x in mine)
        sold_n = sum(x["sold"] + x["pending"] for x in mine)
        # what is not sold is held, or on its way back by mail (an expiry not yet read)
        on_way = sum(x["expired_unmailed"] for x in mine)
        left = max(0, min(hold.get(item, 0) + on_way, n - sold_n))
        v = value_low(lows, item, now)
        held_value = int(left * v * (1 - CUT)) if v else None
        series = lows.get(item)
        paid = cost / n if n else 0
        new_good = (series is None or series.empty or (now - series["ts"].min()) < pd.Timedelta(hours=72)
                    or (v is not None and paid > 0 and v > 3 * paid))
        sold_cost = int(round(cost * sold_n / n)) if n else 0
        trades.append({"item": item, "name": (info.get(item) or {}).get("name"), "bought": n, "cost": cost,
                       "posted": bool(mine), "sold": sold_n, "back_net": back + pend, "deposits_lost": lost_dep,
                       # realized: what the sold units brought less what they cost and every lost deposit
                       "realized": (back + pend - lost_dep - sold_cost) if mine else None,
                       "held": left, "held_cost": cost - sold_cost, "held_value_after_cut": held_value,
                       # a good first seen under three days ago, or now listed at over 3x what he paid, has no settled price
                       "held_value_is_a_guess": bool(new_good),
                       "first_buy_day": market_day(g["ts"].min())})
    trades.sort(key=lambda t: t["cost"], reverse=True)
    traded = [t for t in trades if t["posted"]]
    used = [t for t in trades if not t["posted"]]

    # stock that the market would buy
    stock = []
    for item, n in sorted(hold.items()):
        meta = info.get(item) or {}
        v = value_low(lows, item, now)
        sell = meta.get("sell") or 0
        if not v and not sell:
            continue
        stock.append({"item": item, "name": meta.get("name"), "qty": n, "low": v, "merchant": sell,
                      "market_after_cut": int(n * v * (1 - CUT)) if v else None, "merchant_total": n * sell})
    stock.sort(key=lambda s: -(s["market_after_cut"] or s["merchant_total"]))

    # by market day
    days = defaultdict(lambda: defaultdict(int))
    for _, f in fl.iterrows():
        days[market_day(f["ts"])][f["kind"]] += int(f["amount"])
    for l in L:
        days[l["day"]]["deposit_lost"] -= l["deposit_lost"]
    for r in rec:
        days[market_day(r["to"])]["unlogged"] += r["unlogged"]
    by_day = {d: dict(v) for d, v in sorted(days.items())}

    # AH visits: log rows closer than 30 minutes form one visit
    ts = sorted(ev["ts"])
    visits, start, last = [], None, None
    for t in ts:
        if start is None or (t - last) > pd.Timedelta(minutes=30):
            if start is not None:
                visits.append((start, last))
            start = t
        last = t
    if start is not None:
        visits.append((start, last))

    span_days = None
    if not points.empty:
        span_days = (points["ts"].max() - points["ts"].min()).total_seconds() / 86400
    tot = lambda kind: int(fl.loc[fl["kind"] == kind, "amount"].sum()) if not fl.empty else 0  # noqa: E731
    unl = [r["unlogged"] for r in rec]
    summary = {
        "span_days": round(span_days, 2) if span_days else None,
        "gold_first": None, "gold_last": None,
        "sales_net": tot("sale"), "sales_net_of_earlier_posts": earlier["net"],
        "deposits_paid": -tot("deposit"), "deposits_lost": sum(l["deposit_lost"] for l in L),
        "buys_to_trade": sum(t["cost"] for t in traded), "buys_to_use": sum(t["cost"] for t in used),
        "trading_realized": sum(t["realized"] for t in traded if t["realized"] is not None),
        "trading_held_cost": sum(t["held_cost"] for t in traded),
        "money_on_the_way": pending_money,
        "unlogged_in": sum(u for u in unl if u > 0), "unlogged_out": sum(u for u in unl if u < 0),
        "units": units, "ah_visits": len(visits),
    }
    if not points.empty:
        firsts = points.sort_values("t").groupby("c").first()
        lasts = points.sort_values("t").groupby("c").last()
        summary["gold_first"] = int((firsts["money"] + firsts["mail_money"]).sum())
        summary["gold_last"] = int((lasts["money"] + lasts["mail_money"]).sum())
    summary["window"] = window(points, fl, {t["item"] for t in traded}, rec, alias) if not points.empty else {}
    for r in rec:
        r["c"] = alias.get(r["c"], "?")
        r["from"], r["to"] = r["from"].isoformat(timespec="minutes"), r["to"].isoformat(timespec="minutes")
    return {"summary": summary, "by_market_day": by_day, "intervals": rec, "listings": L,
            "trades": traded, "bought_to_use": used, "stock": stock[:40]}


def run(data: Path, archives: Path | None, git_repo: Path | None, git_ref: str, now: str | None, house: int = 114) -> dict:
    ev = read_events(data)
    info, names = catalog(data)
    inv_path = Path(data) / "ledger" / "inventory.json"
    inv = json.loads(inv_path.read_text(encoding="utf-8")) if inv_path.exists() else None
    docs = inventory_docs_from_git(git_repo, git_ref) if git_repo else []
    if inv:
        docs.append(inv)
    points = money_points(docs)
    t_now = pd.Timestamp(now, tz="UTC") if now else max(
        [ev["ts"].max()] + ([points["ts"].max()] if not points.empty else []))
    items = set(int(i) for i in ev["item"].dropna())
    for ch in ((inv or {}).get("chars") or {}).values():
        for place in ("bags", "bank", "mail"):
            items |= {int(k) for k in ((ch.get(place) or {}).get("items") or {})}
    lows = read_lows(data, archives, items, house)
    out = audit(ev, info, names, points, inv, lows, t_now)
    out["now"] = t_now.isoformat(timespec="minutes")
    return out


def g(c) -> str:
    c = int(round(c or 0))
    s = "-" if c < 0 else ""
    c = abs(c)
    return f"{s}{c // 10000}g {c // 100 % 100}s {c % 100}c" if c >= 10000 else f"{s}{c // 100}s {c % 100}c"


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--data", required=True, type=Path, help="a copy of the data branch")
    ap.add_argument("--archives", type=Path, help="a directory of h<house>_<day>.csv.gz hourly archives")
    ap.add_argument("--git-repo", type=Path, help="a clone holding the data branch, for the money history")
    ap.add_argument("--git-ref", default="origin/data")
    ap.add_argument("--now", help="UTC time the audit is read at (default: the last log row or sync)")
    ap.add_argument("--house", type=int, default=114)
    ap.add_argument("--out", type=Path)
    a = ap.parse_args()
    res = run(a.data, a.archives, a.git_repo, a.git_ref, a.now, a.house)
    text = json.dumps(res, indent=1, default=str)
    if a.out:
        a.out.write_text(text, encoding="utf-8")
    s = res["summary"]
    print(f"gold {g(s['gold_first'])} -> {g(s['gold_last'])} over {s['span_days']} days; "
          f"sales {g(s['sales_net'])} (+{g(s['sales_net_of_earlier_posts'])} of posts before the log); "
          f"deposits paid {g(s['deposits_paid'])}, lost {g(s['deposits_lost'])}")
    print(f"bought to trade {g(s['buys_to_trade'])} (realized {g(s['trading_realized'])}, still held at cost {g(s['trading_held_cost'])}); bought to use {g(s['buys_to_use'])}; "
          f"money on the way {g(s['money_on_the_way'])}; unlogged in {g(s['unlogged_in'])}, out {g(s['unlogged_out'])}")
    print(f"units posted {s['units']}")
    for r in res["intervals"]:
        print(f"  {r['c']:5s} {r['from'][5:16]} -> {r['to'][5:16]}  change {g(r['change']):>12s}  logged {r['logged']}  unlogged {g(r['unlogged'])}")


if __name__ == "__main__":
    main()
