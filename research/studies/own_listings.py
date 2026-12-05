#!/usr/bin/env python3
"""His own listings as known answers for the sales count (research/AGENDA.md, test G1).

The sales count (src/wowgold/snapshot.py, diff_snapshots) sees listings, never sales. When a whole listing leaves the
book it cannot tell a sale from a cancel or an expiry. His listings are the only ones on the house whose seller and
end are both known: the addon logs each post (item, quantity, unit price, length code), the auction id the game gave
it ("posted", a second later), the minute each of his auctions left his list ("cancelled_now", after the game's
AUCTION_CANCELED, which fires for a sale, an expiry and a cancel alike; from Dec 2, 2026 marked `asked` when he
clicked cancel), and each "sold", "expired" and "cancelled" mail.

This script
  1. finds each of his posts in the raw snapshots: by its logged id where there is one (the game's id is the API's:
     a listing of Nov 28 sits in the raw snapshots under the id the addon logged), otherwise as a NEW listing in the
     first snapshot after the post with the same item, quantity and unit price and the time left the post's length
     implies. Several such listings make the post ambiguous: it is counted as such and never guessed;
  2. follows the id through the later snapshots to the pair it is gone from;
  3. labels its end from his log (label): expired (the game's event at its end, or an "expired" mail), sold (the
     "sold" mails of that item, oldest post first, or an event before its end he did not ask for), cancelled (an
     event he asked for, or a "cancelled" mail), sold_or_cancelled (an event before its end from the addon before
     Dec 2, 2026 with no mail yet: not scored);
  4. puts beside it what diff_snapshots (the walk from market day Dec 1) counted for that very listing in sold_sure,
     sold_lo and sold_hi (its `per_listing` count), and scores the bar written in AGENDA.md before any number.

Input: --data, a copy of the data branch (its ledger/events/*.jsonl, and learn/own_listings/: every counted hour's
row for each listing of his, written by the hourly collection from Dec 2026, src/wowgold/own_hours.py), and --raw
(optional once those rows exist), a directory of raw snapshot files
(raw<house>_<day>.csv.gz and rawb<house>_<day>.csv.gz from the monthly raw-YYYY-MM releases, columns id, item, qty,
unit, tl, kind, ts; a file holding several values of ts, such as an hourly listing file a future collector might
keep, is read as one snapshot per ts). A file without ts (the first raw files, before Nov 29) gets its time from the
ids: ids grow with time, and his logged ids and the other snapshots' newest ids say when each was made.

A listing of his with hourly rows is scored from them (the hour it left, and what the count put on it then); the raw
snapshots score only the listings and fills those rows do not cover.

Output: a small JSON of derived counts (no rows of the snapshots, no character names) and a printed summary.

Run:  PYTHONPATH=src python research/studies/own_listings.py --data /tmp/ds --raw /tmp/raw --out /tmp/g1.json
"""
from __future__ import annotations

import argparse
import json
import re
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
import pandas as pd

from wowgold.ledger import AT_END_MIN, POST_HOURS, gone_end, gone_events, normalize_events
from wowgold.own_hours import COLUMNS as HOUR_COLUMNS, load as load_hours
from wowgold.snapshot import diff_snapshots

BAR_GAP_HOURS = 1.5         # a pair further apart than this is reported, not scored (the count is made hourly)
NEED_CASES, NEED_EACH = 20, 5
CANCEL_HOLDS, CANCEL_OVER, SOLD_HOLDS = 0.25, 0.50, 0.75
DUP_POST_S = 60             # an Auctionator post row this close to the addon's own row of the same item is the same post
POSTED_GAP_S = 10           # the game's id for a post is logged within seconds of it
TL_HOURS = (("SHORT", 0.0, 0.5), ("MEDIUM", 0.5, 2.0), ("LONG", 2.0, 12.0), ("VERY_LONG", 12.0, 1e9))
_SUBJECT = re.compile(r"^[^:]*:\s*(.*?)(?:\s*\((\d+)\))?\s*$")


# ------------------------------------------------------------------------------------------------ input
@dataclass
class Snap:
    label: str
    ts: pd.Timestamp | None
    df: pd.DataFrame
    estimated: bool = False
    ids: set = field(default_factory=set)


def read_events(data: Path) -> pd.DataFrame:
    """His addon log, repaired as the pipeline reads it (ledger.normalize_events), with `ts`."""
    rows = []
    for f in sorted((Path(data) / "ledger" / "events").glob("*.jsonl")):
        rows += [json.loads(line) for line in f.read_text(encoding="utf-8").splitlines() if line.strip()]
    if not rows:
        return pd.DataFrame(columns=["t", "e", "ts"])
    df = normalize_events(pd.DataFrame(rows))
    df["ts"] = pd.to_datetime(pd.to_numeric(df["t"]), unit="s", utc=True)
    return df.sort_values("ts", kind="mergesort").reset_index(drop=True)


def item_names(data: Path | None, events: pd.DataFrame) -> dict[str, int]:
    """Item name -> id, from static/items.jsonl and the names his log knows (mail rows often carry only a subject)."""
    out: dict[str, int] = {}
    f = Path(data) / "static" / "items.jsonl" if data else None
    if f and f.exists():
        for line in f.read_text(encoding="utf-8").splitlines():
            try:
                r = json.loads(line)
            except ValueError:
                continue
            if r.get("name") and r.get("id"):
                out[str(r["name"])] = int(r["id"])
    if "name" in events and "item" in events:
        for n, i in zip(events["name"], events["item"]):
            if isinstance(n, str) and n and pd.notna(i):
                out[n] = int(i)
    return out


def read_snapshots(raw: Path, house: int | None = None) -> list[Snap]:
    """Every snapshot in the directory: one per file, or one per distinct ts in a file that holds several."""
    snaps = []
    pat = re.compile(r"^(?:raw|rawb|h|listings)?(\d+)?_")
    for f in sorted(Path(raw).glob("*.csv*")):
        m = pat.match(f.name)
        if house is not None and m and m.group(1) and int(m.group(1)) != house:
            continue
        df = pd.read_csv(f)
        if not {"id", "item", "qty", "unit", "tl"} <= set(df.columns):
            continue                                     # an hourly price file, not listings
        if "kind" not in df:
            df["kind"] = "c"
        df = df.astype({"id": "int64", "item": "int64", "qty": "int64", "unit": "int64"})
        ts = pd.to_datetime(df["ts"], utc=True, errors="coerce") if "ts" in df else pd.Series(pd.NaT, index=df.index)
        if ts.notna().any():
            for t, part in df.groupby(ts, sort=True):
                snaps.append(Snap(f"{f.name}@{t:%Y-%m-%dT%H:%M}", pd.Timestamp(t), part.drop(columns="ts").reset_index(drop=True)))
        else:
            snaps.append(Snap(f.name, None, df.drop(columns="ts", errors="ignore")))
    for s in snaps:
        s.ids = set(s.df["id"].to_numpy().tolist())
    return snaps


def id_clock(points: list[tuple[int, pd.Timestamp]]):
    """When an auction id was made, from (id, time) pairs known to belong together: ids grow with time. Linear
    between the known points, flat beyond them. None when fewer than two points are known."""
    pts = sorted((int(i), pd.Timestamp(t).value) for i, t in points if i and t is not None and pd.notna(t))
    if len(pts) < 2:
        return None
    ids = np.array([p[0] for p in pts], dtype=float)
    ns = np.maximum.accumulate(np.array([p[1] for p in pts], dtype=float))
    return lambda i: pd.Timestamp(int(np.interp(float(i), ids, ns)), tz="UTC")


def id_points(snaps: list[Snap], events: pd.DataFrame) -> list[tuple[int, pd.Timestamp, bool]]:
    """(id, time, exact) pairs: every id the addon logged at its post (made at that time, exact), and each timed
    snapshot's newest id (made by that time)."""
    pts = [(max(s.ids), s.ts, False) for s in snaps if s.ts is not None and not s.estimated and s.ids]
    if "e" in events and "id" in events:
        posted = events[(events["e"] == "posted") & pd.to_numeric(events["id"], errors="coerce").gt(0)]
        pts += [(int(i), t, True) for i, t in zip(posted["id"], posted["ts"])]
    return pts


def id_window(points: list[tuple[int, pd.Timestamp, bool]], t: pd.Timestamp, slack_min: float = 10) -> tuple[int, int]:
    """The ids a listing made at time t can have: above every id known to exist before it, under every id known to
    be made after it."""
    slack = pd.Timedelta(minutes=slack_min)
    lo = max([i for i, w, _ in points if w < t - slack], default=0)
    hi = min([i for i, w, exact in points if exact and w > t + slack], default=2**62)
    return lo, hi


def place_snapshots(snaps: list[Snap], events: pd.DataFrame) -> list[Snap]:
    """Give a snapshot without a time the time its newest id was made, and put all of them in time order."""
    clock = id_clock([(i, t) for i, t, _ in id_points(snaps, events)])
    for s in snaps:
        if s.ts is None and clock is not None and s.ids:
            s.ts, s.estimated = clock(max(s.ids)), True
    return sorted([s for s in snaps if s.ts is not None], key=lambda s: s.ts)


# ------------------------------------------------------------------------------------------------ his posts
def listings_from_posts(events: pd.DataFrame, commodities: set | None = None) -> list[dict]:
    """One entry per auction his posts made: a commodity post is one listing; a post of N pieces of gear is N
    listings of one. Each carries the auction id the game logged for it when there is one. The addon marks a
    commodity post; Auctionator's post history does not, so for its rows an item the snapshots list as a commodity
    (`commodities`) is one."""
    if events.empty or "e" not in events:
        return []
    ev = events
    col = lambda df, c: df[c] if c in df else pd.Series([None] * len(df), index=df.index)  # noqa: E731
    posts = ev[(ev["e"] == "post") & col(ev, "item").notna() & col(ev, "unit").notna()]
    own = posts[col(posts, "source").fillna("") != "auctionator"]
    # Auctionator's post history repeats posts the addon logged itself: keep the addon's row
    keep = []
    for i, r in posts.iterrows():
        if r.get("source") == "auctionator":
            near = own[(own["item"] == r["item"]) & ((own["ts"] - r["ts"]).abs() <= pd.Timedelta(seconds=DUP_POST_S))]
            if len(near):
                continue
        keep.append(i)
    posts = posts.loc[keep]
    posted = ev[ev["e"] == "posted"].copy()
    posted["aid"] = pd.to_numeric(col(posted, "id"), errors="coerce")
    used: set = set()
    out = []
    for k, r in enumerate(posts.itertuples(index=False)):
        qty = int(getattr(r, "qty", 0) or 0)
        if qty <= 0:
            continue
        flag = getattr(r, "commodity", None)
        commodity = bool(flag) if flag is not None and not (isinstance(flag, float) and np.isnan(flag)) else False
        commodity = commodity or int(r.item) in (commodities or set())
        source = "auctionator" if getattr(r, "source", None) == "auctionator" else "addon"
        char = getattr(r, "c", None)
        code = getattr(r, "dur", None)
        hours = POST_HOURS.get(int(code)) if code is not None and pd.notna(code) else None
        end = r.ts + pd.Timedelta(hours=hours) if hours else None
        made = getattr(r, "auctions", None)                # the auctions the post made (ledger.repair_gear_posts)
        n = 1 if commodity or qty == 1 else (int(made) if made is not None and pd.notna(made) and made >= 1 else qty)
        each = qty if n == 1 else 1
        units = {int(r.unit)}
        buyout = getattr(r, "buyout", None)
        if not commodity and buyout is not None and pd.notna(buyout):
            units.add(int(buyout))                # an auction of gear is listed at its buyout
        ids: list[int] = []
        if source == "addon":
            last = r.ts
            mine = posted[(col(posted, "c") == char) & ~posted.index.isin(used)]
            for j, p in mine[mine["ts"] >= r.ts].iterrows():
                if len(ids) >= n or (p["ts"] - last) > pd.Timedelta(seconds=POSTED_GAP_S):
                    break
                used.add(j)
                last = p["ts"]
                ids.append(int(p["aid"]) if pd.notna(p["aid"]) and p["aid"] > 0 else 0)
        for x in range(n):
            out.append({"post": k, "char": char, "source": source,
                        "item": int(r.item), "qty": each, "units": units, "t": r.ts, "end": end,
                        "aid": ids[x] if x < len(ids) and ids[x] else None})
    return out


def _tl_ok(tl: str, remaining_h: float, tol_h: float) -> bool:
    for name, lo, hi in TL_HOURS:
        if name == tl:
            return lo - tol_h <= remaining_h <= hi + tol_h
    return False


def match(listings: list[dict], snaps: list[Snap], points: list | None = None) -> None:
    """Set each listing's `how` (by_id, by_price, ambiguous, not_seen, no_snapshot_in_its_time) and `aid`.
    `points` (id_points) narrow a price match to the ids that can have been made at the post's time."""
    taken = {x["aid"] for x in listings if x["aid"]}
    for x in listings:
        after = [k for k, s in enumerate(snaps) if s.ts > x["t"] and (x["end"] is None or s.ts < x["end"])]
        if x["aid"]:
            x["how"] = "by_id" if any(x["aid"] in s.ids for s in snaps) else ("not_seen" if after else "no_snapshot_in_its_time")
            continue
        if not after:
            x["how"] = "no_snapshot_in_its_time"
            continue
        k = after[0]
        s = snaps[k]
        d = s.df[(s.df["item"] == x["item"]) & (s.df["qty"] == x["qty"]) & s.df["unit"].isin(list(x["units"]))]
        d = d[~d["id"].isin(taken)]
        if points:
            lo, hi = id_window(points, x["t"])
            d = d[(d["id"] > lo) & (d["id"] < hi)]
        x["newness_checked"] = k > 0 and snaps[k - 1].ts <= x["t"]
        if x["newness_checked"]:
            d = d[~d["id"].isin(snaps[k - 1].ids)]
        tol = 3.0 if s.estimated else 0.25
        if x["end"] is not None:
            rem = (x["end"] - s.ts).total_seconds() / 3600
            d = d[[_tl_ok(str(t), rem, tol) for t in d["tl"]]]
        else:
            d = d[d["tl"].astype(str).isin(["LONG", "VERY_LONG"])]
        if len(d) == 1:
            x["aid"], x["how"] = int(d["id"].iloc[0]), "by_price"
            taken.add(x["aid"])
        else:
            x["how"] = "ambiguous" if len(d) > 1 else "not_seen"
            x["candidates"] = int(len(d))


def follow(x: dict, snaps: list[Snap]) -> None:
    """Where the matched listing was seen, the pair it is gone from, and any pair with a partial fill."""
    x["seen"], x["gone_pair"], x["fills"] = [], None, []
    if not x.get("aid"):
        return
    qty_at = []
    for k, s in enumerate(snaps):
        hit = s.df.loc[s.df["id"] == x["aid"], "qty"]
        qty_at.append(int(hit.iloc[0]) if len(hit) else None)
    seen = [k for k, q in enumerate(qty_at) if q is not None]
    x["seen"] = seen
    if not seen:
        return
    for k in range(seen[0], len(snaps) - 1):
        if qty_at[k] is None:
            continue
        if qty_at[k + 1] is None:
            x["gone_pair"] = (k, k + 1)
            return
        if qty_at[k + 1] < qty_at[k]:
            x["fills"].append((k, k + 1, qty_at[k] - qty_at[k + 1]))


# ------------------------------------------------------------------------------------------------ his log's answer
def label(listings: list[dict], events: pd.DataFrame, names: dict[str, int]) -> None:
    """Each listing's end from his log: `end_label` sold, sold_part, cancelled, expired, sold_or_cancelled or
    unknown, `sold_units`.

    The game's cancel event ("cancelled_now", ledger.gone_events) fires whenever an auction leaves his list: a sale
    (Nov 30: the alt's posts went a minute after posting and their sale mails followed), its end, or a cancel. So it
    dates the end and the mails say what it was: at the listing's end it is an expiry; before it, a cancel only when
    he clicked cancel (`asked`, rows from Dec 2, 2026) or an "Auction cancelled" mail says so, a sale when a sale
    mail says so or the addon knows he did not cancel. An older row before any mail is "sold_or_cancelled", which
    the score leaves out. Before Dec 2, 2026 this labelled every early event "cancelled" and refused its sale mail:
    G1's labels were wrong until then."""
    for x in listings:
        x.update(end_label="unknown", sold_units=0, back_units=0, cancelled_at=None)
    if events.empty or "e" not in events:
        return
    by_id = {x["aid"]: x for x in listings if x.get("aid")}
    for g in gone_events(events).itertuples(index=False):
        x = by_id.get(int(g.id))
        if x is None or x["cancelled_at"] is not None:
            continue
        x["cancelled_at"] = g.ts
        x["end_label"] = gone_end(g.asked, g.ts, x["end"])
    mails = events[events["e"].isin(["sold", "expired", "cancelled"])]
    for r in mails.itertuples(index=False):
        item = getattr(r, "item", None)
        qty = getattr(r, "qty", None)
        m = _SUBJECT.match(str(getattr(r, "subject", "") or ""))
        if (item is None or pd.isna(item)) and m:
            item = names.get(m.group(1))
        if (qty is None or pd.isna(qty) or qty <= 0) and m:
            qty = int(m.group(2) or 1)
        if item is None or pd.isna(item) or not qty:
            continue
        item, qty, kind = int(item), int(qty), r.e
        cand = [x for x in listings if x["item"] == item and x["t"] <= r.ts
                and (x["source"] == "auctionator" or x["char"] == r.c)
                and x["sold_units"] + x["back_units"] < x["qty"]
                and (kind != "sold" or x["end_label"] != "cancelled")
                and (kind == "sold" or x["end"] is None or r.ts >= x["end"] - pd.Timedelta(minutes=AT_END_MIN) or kind == "cancelled")]
        exact = [x for x in cand if x["qty"] - x["sold_units"] - x["back_units"] == qty]
        for x in (exact or cand):                              # the oldest post first
            take = min(qty, x["qty"] - x["sold_units"] - x["back_units"])
            if kind == "sold":
                x["sold_units"] += take
            else:
                x["back_units"] += take
                if x["end_label"] in ("unknown", "sold_or_cancelled") or kind == "cancelled":
                    x["end_label"] = "expired" if kind == "expired" else "cancelled"
            qty -= take
            if qty <= 0:
                break
    for x in listings:
        if x["end_label"] in ("cancelled", "expired") and x["cancelled_at"] is not None:
            continue
        if x["sold_units"] >= x["qty"]:
            x["end_label"] = "sold"
        elif x["sold_units"] > 0:
            x["end_label"] = "sold_part"


# ------------------------------------------------------------------------------------------------ the score
def counted(snaps: list[Snap], pair: tuple[int, int], item: int, aid: int, cache: dict) -> list[int]:
    """[sold_lo, sold_hi, sold_sure] diff_snapshots put on one listing of a pair. The count of a good depends only
    on that good's listings, so each pair is cut to the item first (keeping one row of the second snapshot when the
    good has none left there: an empty snapshot counts nothing)."""
    key = (pair, item)
    if key not in cache:
        a, b = snaps[pair[0]], snaps[pair[1]]
        gap = (b.ts - a.ts).total_seconds() / 3600
        per: dict = {}
        second = b.df[b.df["item"] == item]
        if second.empty:
            second = b.df.iloc[:1]
        diff_snapshots(a.df[a.df["item"] == item], second, gap, per_listing=per)
        cache[key] = per
    return list(cache[key].get(int(aid), [0, 0, 0]))


def score(listings: list[dict], snaps: list[Snap]) -> dict:
    cache: dict = {}
    cases, fills = [], []
    for x in listings:
        h = x.get("hourly")
        covered = set(h["ts"]) if h is not None else set()
        gone = h[h["qty_after"] == 0] if h is not None else None
        if gone is not None and len(gone):
            r = gone.iloc[0]
            gap = float(r["gap_h"])
            cases.append({"item": x["item"], "qty": int(r["qty_before"]), "truth": x["end_label"], "tl": str(r["tl_before"]),
                          "gap_hours": round(gap, 2), "estimated_time": False, "in_bar": gap <= BAR_GAP_HOURS,
                          "sold_lo": int(r["lo"]), "sold_hi": int(r["hi"]), "sold_sure": int(r["sure"]), "from": "hourly"})
        elif x.get("gone_pair"):
            k, j = x["gone_pair"]
            gap = (snaps[j].ts - snaps[k].ts).total_seconds() / 3600
            lo, hi, sure = counted(snaps, (k, j), x["item"], x["aid"], cache)
            q = int(snaps[k].df.loc[snaps[k].df["id"] == x["aid"], "qty"].iloc[0])
            tl = str(snaps[k].df.loc[snaps[k].df["id"] == x["aid"], "tl"].iloc[0])
            cases.append({"item": x["item"], "qty": q, "truth": x["end_label"], "tl": tl, "gap_hours": round(gap, 2),
                          "estimated_time": bool(snaps[k].estimated or snaps[j].estimated),
                          "in_bar": gap <= BAR_GAP_HOURS and not (snaps[k].estimated or snaps[j].estimated),
                          "sold_lo": lo, "sold_hi": hi, "sold_sure": sure, "from": "raw"})
        if h is not None:
            for r in h[(h["qty_after"] > 0) & (h["qty_after"] < h["qty_before"])].itertuples(index=False):
                fills.append({"item": x["item"], "units": int(r.qty_before - r.qty_after), "sold_sure": int(r.sure),
                              "sold_lo": int(r.lo), "sold_hi": int(r.hi), "gap_hours": round(float(r.gap_h), 2),
                              "from": "hourly"})
        for k, j, units in x.get("fills") or []:
            if f"{snaps[j].ts:%Y-%m-%dT%H:%MZ}" in covered:
                continue                                   # that hour is in his hourly rows already
            lo, hi, sure = counted(snaps, (k, j), x["item"], x["aid"], cache)
            fills.append({"item": x["item"], "units": int(units), "sold_sure": sure, "sold_lo": lo, "sold_hi": hi,
                          "gap_hours": round((snaps[j].ts - snaps[k].ts).total_seconds() / 3600, 2), "from": "raw"})
    return {"cases": cases, "partial_fills": fills, "bar": verdict(cases)}


def verdict(cases: list[dict]) -> dict:
    """The bar of AGENDA.md G1, on the whole listings that left inside a pair at most BAR_GAP_HOURS apart."""
    inb = [c for c in cases if c["in_bar"]]
    sold = [c for c in inb if c["truth"] == "sold"]
    back = [c for c in inb if c["truth"] in ("cancelled", "expired")]
    out = {"cases_in_bar": len(inb), "sold": len(sold), "cancelled_or_expired": len(back),
           "cancelled_or_expired_into_sold_lo": sum(c["sold_lo"] > 0 for c in back),
           "sold_into_sold_lo": sum(c["sold_lo"] > 0 for c in sold),
           "sold_units": sum(c["qty"] for c in sold), "sold_units_inside_sold_hi": sum(min(c["sold_hi"], c["qty"]) for c in sold)}
    a = out["cancelled_or_expired_into_sold_lo"] / len(back) if back else None
    b = out["sold_into_sold_lo"] / len(sold) if sold else None
    out["share_cancel_counted_sold"] = None if a is None else round(a, 3)
    out["share_sold_counted_sold"] = None if b is None else round(b, 3)
    if len(inb) < NEED_CASES or len(sold) < NEED_EACH or len(back) < NEED_EACH:
        out["verdict"] = f"not enough cases yet ({len(inb)} of {NEED_CASES}; {len(sold)} sold, {len(back)} cancelled or expired, {NEED_EACH} of each needed)"
    elif a >= CANCEL_OVER:
        out["verdict"] = "it overcounts: read sold_lo as an upper bound where whole listings leave (a finding for the owner)"
    elif a < CANCEL_HOLDS and b >= SOLD_HOLDS and out["sold_units_inside_sold_hi"] == out["sold_units"]:
        out["verdict"] = "the count holds"
    else:
        out["verdict"] = "neither: between the bars"
    return out


def attach_hours(listings: list[dict], hours: pd.DataFrame) -> int:
    """Give each listing with a logged id its hourly rows (`hourly`, in time order); such a listing is found by its
    id even where no raw snapshot holds it. Returns how many listings have rows."""
    if hours is None or hours.empty:
        return 0
    by_id = {int(k): g.sort_values("ts").reset_index(drop=True) for k, g in hours.groupby("id")}
    n = 0
    for x in listings:
        g = by_id.get(int(x["aid"])) if x.get("aid") else None
        if g is not None:
            x["hourly"] = g
            x["how"] = "by_id"
            n += 1
    return n


def run(data: Path, raw: Path | None, house: int | None = 114) -> dict:
    events = read_events(data)
    snaps = place_snapshots(read_snapshots(raw, house), events) if raw else []
    # the hourly rows are kept on his house only (game.houses.primary)
    hours = load_hours(data) if house in (None, 114) else pd.DataFrame(columns=HOUR_COLUMNS)
    commodities = {int(i) for s in snaps for i in s.df.loc[s.df["kind"] == "c", "item"].unique()}
    if not hours.empty:
        commodities |= {int(i) for i in hours.loc[hours["kind"] == "c", "item"].unique()}
    listings = listings_from_posts(events, commodities)
    spans = [(snaps[0].ts, snaps[-1].ts)] if snaps else []
    if not hours.empty:
        hts = pd.to_datetime(hours["ts"], utc=True)
        spans.append((hts.min() - pd.Timedelta(hours=float(hours["gap_h"].max())), hts.max()))
    if spans:
        first, last = min(a for a, _ in spans), max(b for _, b in spans)
        listings = [x for x in listings if (x["end"] or x["t"] + pd.Timedelta(hours=48)) > first and x["t"] < last]
    else:
        listings = []
    match(listings, snaps, id_points(snaps, events))
    for x in listings:
        follow(x, snaps)
    with_hours = attach_hours(listings, hours)
    label(listings, events, item_names(data, events))
    checked = [x for x in listings if x["how"] == "by_id"]
    id_agrees = 0
    for x in checked:
        k = x["seen"][0] if x.get("seen") else None
        if k is not None:
            row = snaps[k].df[snaps[k].df["id"] == x["aid"]].iloc[0]
            id_agrees += int(row["item"] == x["item"] and row["qty"] <= x["qty"] and int(row["unit"]) in x["units"])
        elif x.get("hourly") is not None:
            row = x["hourly"].iloc[0]
            id_agrees += int(row["item"] == x["item"] and row["qty_before"] <= x["qty"] and int(row["unit"]) in x["units"])
    hows = pd.Series([x["how"] for x in listings], dtype="object")
    out = {
        "snapshots": len(snaps),
        "hourly_rows": int(len(hours)), "listings_with_hourly_rows": with_hours,
        "snapshot_times": [{"at": s.ts.isoformat(timespec="minutes"), "estimated": s.estimated} for s in snaps],
        "posts_in_window": len({x["post"] for x in listings}), "listings_in_window": len(listings),
        "match": {k: int(v) for k, v in hows.value_counts().items()},
        "logged_ids_found_with_their_item_qty_and_price": f"{id_agrees} of {len(checked)}",
        "ends_of_matched": {k: int(v) for k, v in pd.Series([x["end_label"] for x in listings if x["how"] in ("by_id", "by_price")],
                                                             dtype="object").value_counts().items()},
        "still_listed_at_the_last_snapshot": sum(1 for x in listings if x.get("seen") and x["seen"][-1] == len(snaps) - 1),
    }
    out.update(score(listings, snaps))
    return out


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--data", required=True, type=Path, help="a copy of the data branch")
    ap.add_argument("--raw", type=Path, help="a directory of raw snapshot files (outside the repository); optional "
                    "where learn/own_listings/ of --data covers the window")
    ap.add_argument("--house", type=int, default=114)
    ap.add_argument("--out", type=Path)
    a = ap.parse_args()
    res = run(a.data, a.raw, a.house)
    text = json.dumps(res, indent=1, default=str)
    if a.out:
        a.out.write_text(text, encoding="utf-8")
    print(f"snapshots: {res['snapshots']} ({sum(s['estimated'] for s in res['snapshot_times'])} timed from their ids); "
          f"hourly rows of his listings: {res['hourly_rows']} ({res['listings_with_hourly_rows']} listings)")
    print(f"his posts in their window: {res['posts_in_window']} ({res['listings_in_window']} listings); match: {res['match']}")
    print(f"logged ids found with the logged item, quantity and price: {res['logged_ids_found_with_their_item_qty_and_price']}")
    print(f"ends of the matched listings: {res['ends_of_matched']}")
    for c in res["cases"]:
        print(f"  [{c['from']}] gone in a pair {c['gap_hours']}h apart{' (time from ids)' if c['estimated_time'] else ''}: {c['qty']} units, "
              f"{c['tl']}, truth {c['truth']}; counted sure {c['sold_sure']}, lo {c['sold_lo']}, hi {c['sold_hi']}"
              f"{'' if c['in_bar'] else ' (outside the bar)'}")
    for f in res["partial_fills"]:
        print(f"  partial fill: {f['units']} units sold for sure; counted sure {f['sold_sure']}")
    print(f"G1: {res['bar']['verdict']}")


if __name__ == "__main__":
    main()
