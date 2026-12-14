"""The Arena and the War Chest, audited (research/studies/2026-12-15-arena-audit.md).

Reads a COPY of the data branch (never the worktree itself) and prints derived numbers only: shares, medians,
intervals, counts, and the owner's own wagers (his record, public by design). No other player's data: the Arena's
books are imaginary, and its trades are aggregated here by family and exit reason.

    PYTHONPATH=src python research/studies/arena_audit.py --data /tmp/ds_arena --cache /tmp/ds_arena_c
"""

from __future__ import annotations

import argparse
import csv
import json
import math
import statistics as st
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path

import numpy as np


def _read_csv(p: Path) -> list[dict]:
    with open(p, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def _jsonl(p: Path) -> list[dict]:
    if not p.exists():
        return []
    with open(p, encoding="utf-8") as f:
        return [json.loads(x) for x in f if x.strip()]


def t_interval(v: list[float], z: float = 1.96) -> tuple[float, float, float] | None:
    if len(v) < 2:
        return None
    m, s = st.mean(v), st.stdev(v)
    h = z * s / math.sqrt(len(v))
    return m, m - h, m + h


def wilson(k: int, n: int, z: float = 1.96) -> tuple[float, float] | None:
    if n == 0:
        return None
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return c - h, c + h


def arena_record(root: Path) -> dict:
    a = root / "arena"
    pop = {int(d["id"]): d for d in _jsonl(a / "population.jsonl")}
    eq = defaultdict(list)
    for f in sorted((a / "equity").glob("*.csv")):
        for r in _read_csv(f):
            eq[int(r["id"])].append((int(r["d"]), float(r["eq"])))
    meta = json.loads((a / "meta.json").read_text(encoding="utf-8"))
    ret = {}
    for bid, ser in eq.items():
        ser.sort()
        ret[bid] = ser[-1][1] / ser[0][1] - 1 if ser and ser[0][1] > 0 else 0.0
    by_kind = defaultdict(list)
    for bid, r in ret.items():
        by_kind[(pop.get(bid) or {}).get("kind", "?")].append(r)
    out = {"meta": {k: meta.get(k) for k in ("start", "live_from", "last_day", "season", "judged_ever", "crowned_ever")},
           "days": meta.get("days"), "kinds": {}}
    for k, v in by_kind.items():
        v = sorted(v)
        out["kinds"][k] = {"n": len(v), "median": round(float(np.median(v)), 4), "p05": round(float(np.percentile(v, 5)), 4),
                           "p95": round(float(np.percentile(v, 95)), 4), "max": round(max(v), 4),
                           "share_up": round(sum(1 for x in v if x > 0) / len(v), 3),
                           "share_flat": round(sum(1 for x in v if x == 0) / len(v), 3)}
    # multiple testing: how many of the 720 challengers beat the murlocs' 95th percentile (random entries under the
    # same rules), against the 5% that luck alone gives. (The best challenger's own number is not a test: the best of
    # 720 is expected to stand out.)
    strat = [ret[b] for b in ret if (pop.get(b) or {}).get("kind") == "strategy"]
    mur = [ret[b] for b in ret if (pop.get(b) or {}).get("kind") == "murloc"]
    if strat and mur:
        mp95 = float(np.percentile(mur, 95))
        k, n = sum(1 for x in strat if x > mp95), len(strat)
        # one-sided binomial tail P(X >= k | n, 0.05)
        p = sum(math.comb(n, j) * 0.05 ** j * 0.95 ** (n - j) for j in range(k, n + 1))
        out["above_murloc_p95"] = {"n": k, "of": n, "expected": round(0.05 * n, 1), "p": round(p, 3),
                                   "best": round(max(strat), 4), "murloc_best": round(max(mur), 4)}
    # per family: the members' median return (members share data and are not independent: no interval is claimed)
    fam = defaultdict(list)
    for b, r in ret.items():
        e = pop.get(b) or {}
        if e.get("kind") == "strategy":
            fam[e["g"]["family"]].append(r)
    out["families"] = {f: {"n": len(v), "median": round(float(np.median(v)), 4), "up": sum(1 for x in v if x > 0)}
                       for f, v in sorted(fam.items(), key=lambda kv: -float(np.median(kv[1])))}
    # trades: closed trades by exit reason, their mean return with a t interval
    tr = []
    for f in sorted((a / "trades").glob("*.csv")):
        tr += _read_csv(f)
    by_reason = defaultdict(list)
    for r in tr:
        by_reason[r["reason"]].append(float(r["ret"]))
    allr = [float(r["ret"]) for r in tr]
    out["trades"] = {"n": len(tr), "wins": sum(1 for x in allr if x > 0),
                     "mean_ret": [round(x, 4) for x in (t_interval(allr) or ())],
                     "by_reason": {k: {"n": len(v), "mean": round(st.mean(v), 4)} for k, v in sorted(by_reason.items())}}
    books = _read_csv(a / "books.csv")
    out["books"] = {"cost": round(sum(float(b["cost"]) for b in books)), "net": round(sum(float(b["net"]) for b in books)),
                    "deposits": round(sum(float(b["dep"]) for b in books))}
    seasons = _jsonl(a / "seasons.jsonl")
    out["seasons"] = [{"season": s.get("season"), "day": s.get("day"), "cells": len(s.get("cells") or []),
                       "judged": s.get("judged"), "idle": s.get("idle")} for s in seasons]
    g = json.loads((a / "gladiators.json").read_text(encoding="utf-8"))
    out["gladiators"] = {"candidates": len(g.get("cands") or {}), "tested": len(g.get("tested") or []),
                         "level": g.get("level")}
    return out


def deposit_coverage(store, root: Path) -> dict:
    """The Arena charges a deposit of 60% of the VERIFIED vendor price for each unsold listed day; an item whose vendor
    price comes only from the Classic-era dataset lists for free. Of the items its challengers traded, how many?"""
    from wowgold.lab.panel import verified

    meta = store.load_items_meta()
    items = set()
    for f in sorted((root / "arena" / "trades").glob("*.csv")):
        items |= {int(r["item"]) for r in _read_csv(f)}
    for r in _read_csv(root / "arena" / "open.csv"):
        if r.get("item"):
            items.add(int(float(r["item"])))
    c = Counter()
    for i in items:
        row = meta.get(i) or {}
        sell = float(row.get("sell") or 0)
        c["verified" if sell > 0 and verified(row) else ("dataset_only" if sell > 0 else "no_price")] += 1
    return {"items": len(items), **c}


def war_chest(store, root: Path, repo: Path, now: datetime) -> dict:
    from wowgold import ledger

    ev = ledger.load_events(store)
    inv = store.read_json("ledger/inventory.json", {}) or {}
    bets = ledger.load_autobets(store, ev, store.read_jsonl("ledger/wager_decisions.jsonl"),
                                ledger.load_placed_terms(repo / "ledger" / "placed_terms.yaml"),
                                ledger.load_exits(repo / "ledger" / "exits.yaml"))
    ob = ledger.open_auto_bets(bets, inv)
    book = ledger.bet_book(ob, None, 0.05, inv, ev, now)
    paper = {}
    for f in sorted((root / "learn" / "paper").glob("*.jsonl")):
        for r in _jsonl(f):
            paper.setdefault(r["id"], r)
    closed = {}
    for f in sorted((root / "learn" / "paper_closed").glob("*.jsonl")):
        for r in _jsonl(f):
            closed[r["id"]] = r
    rows = []
    for b in sorted(ob, key=lambda x: str(x.get("opened"))):
        card = dict(paper.get(str(b.get("suggestion"))) or {})
        if b.get("card_entry"):                  # the card he placed, with its terms at the click
            card["entry"] = b["card_entry"]
        cost, n = ledger.bet_cost(dict(b, qty=b.get("qty_bought"))), int(b.get("qty_bought") or 0)
        rows.append({"opened": str(b.get("opened"))[:16], "name": b.get("name"), "kind": b.get("kind"), "units": n,
                     "paid_each": round(cost / n) if n else None, "card_limit": card.get("entry"),
                     "card_target": card.get("target"), "terms": b.get("terms") or "linked",
                     "over_limit": bool(card.get("entry") and n and cost / n > float(card["entry"]) + 1),
                     "over_1g": cost > 10_000, "paper": (closed.get(str(b.get("suggestion"))) or {}).get("return"),
                     "paper_status": (closed.get(str(b.get("suggestion"))) or {}).get("status")})
    # deposits refunded in the sale mails of each wager's item since it opened (an upper bound: not every such sale is
    # matched to the wager). bet_results took the mail's money, which
    # carries the listing's deposit back, as the sale's proceeds
    sold = ev[ev["e"] == "sold"] if not ev.empty else ev
    dep_in_sales = 0
    for b in ob:
        s = sold[(sold["item"] == int(b["item"])) & (sold["ts"] >= ledger._ts(b["opened"]))] if len(sold) else sold
        dep_in_sales += int(s["deposit"].fillna(0).sum()) if len(s) and "deposit" in s else 0
    return {"exposure": ledger.exposure(ob), "exposure_wild": ledger.exposure(ob, wild_only=True),
            "bets": rows, "book": [{k: r.get(k) for k in ("name", "qty", "qty_bought", "cost", "open", "sold_qty",
                                                          "sold_net", "realized", "unaccounted")} for r in book],
            "deposits_in_item_sale_mails_upper_bound": dep_in_sales}


def paper_record(root: Path, since: str, now: str) -> dict:
    """Paper trades opened on or after `since`, settled under the current rules, by kind: hits, mean return and a t
    interval. A trade's result counts at its date (the record's own rule)."""
    opened = {}
    for f in sorted((root / "learn" / "paper").glob("*.jsonl")):
        for r in _jsonl(f):
            opened.setdefault(r["id"], r)
    closed = {}
    for f in sorted((root / "learn" / "paper_closed").glob("*.jsonl")):
        for r in _jsonl(f):
            closed[r["id"]] = r
    out = {}
    by = defaultdict(list)
    for i, r in opened.items():
        # a hit settles the hour it happens and a miss only at the date: only trades whose date has passed count
        if str(r.get("opened", ""))[:10] < since or str(r.get("target_date", ""))[:19] > now[:19]:
            continue
        c = closed.get(i)
        by[r.get("kind")].append(c)
    for k, cs in sorted(by.items()):
        done = [c for c in cs if c and c.get("status") in ("hit", "expired") and c.get("rules")]
        rets = [min(2.0, float(c["return"])) for c in done if c.get("return") is not None]
        hits = sum(1 for c in done if c["status"] == "hit")
        out[k] = {"opened": len(cs), "settled": len(done), "hits": hits, "hit_ci": wilson(hits, len(done)),
                  "unfilled": sum(1 for c in cs if c and c.get("status") == "unfilled"),
                  "mean_ret": [round(x, 3) for x in (t_interval(rets) or ())],
                  "median_units": (st.median([int(c.get("filled_qty") or 0) for c in done]) if done else None)}
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", required=True)
    ap.add_argument("--cache", required=True)
    ap.add_argument("--repo", default=".")
    ap.add_argument("--now", default="2026-12-14T08:00:00+00:00")
    ap.add_argument("--since", default="2026-12-12")
    a = ap.parse_args()
    from wowgold.store import Store

    root = Path(a.data)
    store = Store(root, Path(a.cache))
    now = datetime.fromisoformat(a.now).astimezone(timezone.utc)
    rep = {"arena": arena_record(root), "deposit_coverage": deposit_coverage(store, root),
           "war_chest": war_chest(store, root, Path(a.repo), now), "paper_since": paper_record(root, a.since, now.isoformat()),
           "paper_all": paper_record(root, "2026-11-29", now.isoformat())}
    print(json.dumps(rep, indent=1, default=str))


if __name__ == "__main__":
    main()
