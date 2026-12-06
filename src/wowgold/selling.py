"""His own selling record: every auction his addon logged, from the click that posted it to its end.

`record` builds plan.json's `selling` (the Bags page). Its unit is one auction (one post, where the game logged no
id for it), counted from the first post the addon logged itself: only from then are both sides in the log, what he
posted and how it ended. Auctionator's older posting history is named, never counted.

One auction's life in the log (ledger/events on the data branch, docs/DATA.md), and how far each link held in his
log of Nov 28 to Dec 4, 2026:

  post           his click: item, quantity, unit price and the game's code for the length (the PostCommodity and
                 PostItem hooks). Auctionator's posting history is imported as "post" rows too (`source:
                 auctionator`, back to Nov 6): it adds the clicks of one visit into one row and carries no character,
                 length or id, and from Nov 28 it repeats posts the addon logged itself (3 of its rows). Its rows
                 make no auction here.
  posted         the game's AUCTION_HOUSE_AUCTION_CREATED a second later: the auction's id. A post of N pieces of
                 gear makes N auctions, one id a second. The ids are the game's own count of what a click made: on
                 Dec 4 a post of 7 writs was stopped after 3 and the other 4 posted again, so three clicks that say
                 17 writs made 13 auctions (6 + 3 + 4 ids; 18 of his 31 writs were still in the mail). All 36 of his
                 posts had their ids: 76 auctions, 76 ids.
  cancel         his click on Cancel, with the auction's id (the CancelAuction hook). One by Dec 4.
  cancelled_now  the game's AUCTION_CANCELED while he is online (ledger.gone_events): an auction left his list.
                 It is no count of cancels: of 75 rows, 18 carry id 0 (each beside a commodity he bought), 6 the id
                 of an auction he had just bought out, and his one cancel came with id 114 instead of the auction's.
                 The other 50 are on 46 of his own auctions: 32 at the minute their time ran out (expiries) and 18
                 before (a buyer each time: every one whose mail was read since has a sale mail, 9 of 9). A stack
                 bought by two buyers fires twice. Rows from Dec 2, 2026 carry `asked` (he clicked cancel on it).
  sold, expired, cancelled   the mails, logged when he opens the mailbox. A "sold" row carries what the buyer paid,
                 the cut and the deposit that came back, so its price says which auction it was. Two limits: a
                 sale's money comes an hour after the sale, and the addon logs identical mails that arrive within
                 the same half hour once (Dec 2: 31 writs ran out together and left one "expired" row).

Where the log is silent the house's hourly snapshots speak: his own auction ids hour by hour (own_hours: gone with
time still to run is bought, shown with under 30 minutes left and then gone ran out) and, for every auction, the
lowest listing of its item standing above his price (ledger.gone_from_the_house's rule: his listing is no longer
there).

`listings_from_posts` and `label` are the one reading of that log: research/studies/own_listings.py (test G1)
scores the sales count against the same listings and labels.
"""

from __future__ import annotations

import math
import re
from datetime import datetime
from zoneinfo import ZoneInfo

import pandas as pd

from .ledger import (AT_END_MIN, GONE_WAIT_MIN, MAIL_DELAY_H, POST_HOURS, POSTED_GAP_S, event_names, gone_end,
                     gone_events)

DUP_POST_S = 60          # an Auctionator post row this close to the addon's own row of the same item is the same post
LONGEST_H = 48           # no listing runs longer: a post whose length the log lost has ended by then
LOW_MAX_AGE_MIN = 90     # the house's lowest listing "when he posted": its last hourly snapshot, at most this old
SAME_LISTING_MIN = 30    # posts of one item at one price this close together are one decision (a stopped post
                         # finished, a cancel posted again): counted once where prices are compared
AT_LOW = 0.01            # a price within 1% of the lowest listing is "at" it (his Auctionator undercuts by 0)
NEED_CASES, NEED_EACH = 20, 5   # a comparison is shown from this many known cases, with this many in two groups
TOP_ITEMS = 3
_SUBJECT = re.compile(r"^[^:]*:\s*(.*?)(?:\s*\((\d+)\))?\s*$")
MAILS = ("sold", "expired", "cancelled")


def _col(df: pd.DataFrame, name: str) -> pd.Series:
    return df[name] if name in df else pd.Series([None] * len(df), index=df.index)


def _number(v) -> float | None:
    try:
        v = float(v)
    except (TypeError, ValueError):
        return None
    return None if math.isnan(v) or math.isinf(v) else v


def _with_ts(events: pd.DataFrame) -> pd.DataFrame:
    if "ts" in events:
        return events
    return events.assign(ts=pd.to_datetime(pd.to_numeric(events["t"], errors="coerce"), unit="s", utc=True))


def _theirs(df: pd.DataFrame) -> pd.Series:
    """Rows imported from Auctionator's history, not logged by the addon."""
    return _col(df, "source").fillna("") == "auctionator"


# ------------------------------------------------------------------------------------------------ his posts
def _post_ids(own: pd.DataFrame, posted: pd.DataFrame, want: dict) -> dict:
    """The auction ids the game logged for each of his own post rows, in order (row index -> ids).

    An id belongs to the post before it, within POSTED_GAP_S of that post or of its id before. One logged in the
    same second as the next post is that next post's, unless the earlier post has none yet (its own id, a second
    late). So a post of several pieces that he stopped keeps only the ids it made, and the post that finished the
    job keeps its own (Dec 4: 7 writs, 3 ids, then 4 writs, 4 ids)."""
    out: dict = {}
    gap = pd.Timedelta(seconds=POSTED_GAP_S)
    for who in own["c"].dropna().unique():
        mine = own[own["c"] == who]
        made = posted[posted["c"] == who].sort_values(["ts", "aid"], kind="mergesort")
        ids_at = list(zip(made["ts"], made["aid"]))
        times = list(mine["ts"])
        j = 0
        for k, (i, t) in enumerate(zip(mine.index, times)):
            nxt = next((x for x in times[k + 1:] if x > t), None)
            ids, last = [], t
            while j < len(ids_at) and ids_at[j][0] < t:
                j += 1                                     # an id with no post before it: the log lost its post
            while j < len(ids_at) and len(ids) < want[i]:
                at, aid = ids_at[j]
                if at - last > gap or (nxt is not None and (at > nxt or (at == nxt and ids))):
                    break
                ids.append(int(aid) if pd.notna(aid) and aid > 0 else 0)
                last = at
                j += 1
            out[i] = ids
    return out


def _repeats(posts: pd.DataFrame) -> list:
    """The rows of Auctionator's post history that repeat a post the addon logged itself: the same item within
    DUP_POST_S of the addon's row. (Auctionator adds the clicks of one visit into one row, so its quantity is not
    the post's: Dec 4, 20 Kingsblood for two posts of 10.)"""
    theirs = _theirs(posts)
    own = posts[~theirs]
    near = pd.Timedelta(seconds=DUP_POST_S)
    return [i for i, r in posts[theirs].iterrows()
            if ((own["item"] == r["item"]) & ((own["ts"] - r["ts"]).abs() <= near)).any()]


def listings_from_posts(events: pd.DataFrame, commodities: set | None = None) -> list[dict]:
    """One entry per auction his posts made: a commodity post is one listing; a post of N pieces of gear is N
    listings of one. Each carries the auction id the game logged for it when there is one (`aid`), and a post with
    logged ids made as many auctions as it has ids (_post_ids). The addon marks a commodity post; Auctionator's post
    history does not, so for its rows an item the snapshots list as a commodity (`commodities`) is one.

    `events` is the log as ledger.load_events reads it (repaired, with `ts`). Entries: `post` (the post's number),
    `char`, `source` (addon, auctionator), `item`, `qty` (pieces in this auction), `unit` (the price of one piece),
    `units` (the prices a snapshot can show it at), `commodity`, `t`, `end` (None when the length is not logged),
    `hours`."""
    if events is None or events.empty or "e" not in events:
        return []
    ev = _with_ts(events)
    posts = ev[(ev["e"] == "post") & _col(ev, "item").notna() & _col(ev, "unit").notna()].sort_values("ts", kind="mergesort")
    if posts.empty:
        return []
    posts = posts.drop(index=_repeats(posts))               # Auctionator's copy of a post the addon logged itself

    shape: dict = {}                                       # row index -> (commodity, auctions asked for, quantity)
    for i, r in posts.iterrows():
        qty = int(_number(r.get("qty")) or 0)
        commodity = r.get("commodity") is True or bool(_number(r.get("commodity"))) or int(r["item"]) in (commodities or set())
        made = _number(r.get("auctions"))                  # the auctions the click asked for (ledger.repair_gear_posts)
        n = 1 if commodity or qty <= 1 else (int(made) if made is not None and made >= 1 else qty)
        shape[i] = (commodity, n, qty)
    posted = ev[ev["e"] == "posted"].assign(aid=lambda d: pd.to_numeric(_col(d, "id"), errors="coerce"))
    own = posts[~_theirs(posts)]
    ids_of = _post_ids(own.assign(c=_col(own, "c")), posted.assign(c=_col(posted, "c")), {i: shape[i][1] for i in own.index})

    out = []
    for k, (i, r) in enumerate(posts.iterrows()):
        commodity, asked, qty = shape[i]
        if qty <= 0:
            continue
        source = "auctionator" if r.get("source") == "auctionator" else "addon"
        char = r.get("c") if isinstance(r.get("c"), str) else None
        code = _number(r.get("dur"))
        hours = POST_HOURS.get(int(code)) if code is not None else None
        end = r["ts"] + pd.Timedelta(hours=hours) if hours else None
        ids = ids_of.get(i, []) if source == "addon" else []
        n = len(ids) if 0 < len(ids) < asked else asked     # with ids, the game's count; without, the click's
        each = qty if asked == 1 else 1
        units = {int(r["unit"])}
        buyout = _number(r.get("buyout"))
        if not commodity and buyout is not None:
            units.add(int(buyout))                         # an auction of gear is listed at its buyout
        unit = int(buyout) if not commodity and asked > 1 and buyout is not None else int(r["unit"])
        for x in range(n):
            out.append({"post": k, "char": char, "source": source, "item": int(r["item"]), "qty": each, "unit": unit,
                        "units": units, "commodity": commodity, "t": r["ts"], "end": end, "hours": hours,
                        "aid": ids[x] if x < len(ids) and ids[x] else None})
    return out


# ------------------------------------------------------------------------------------------------ his log's answer
def _name_id(name, names: dict[str, int]) -> int | None:
    """The item a mail names. Gear with a random suffix is mailed under its full name ("Pillager's Boots of the
    Knight") while the item is "Pillager's Boots": a name the table lacks is tried without its last " of ..."."""
    if not isinstance(name, str) or not name:
        return None
    if name in names:
        return int(names[name])
    base = name[:name.rfind(" of ")] if " of " in name else None
    return int(names[base]) if base and base in names else None


def _buyers(x: dict) -> list:
    """When the game said this auction left his list because somebody bought from it: its events before its end
    that he did not ask for. An event of the addon before Dec 2, 2026 cannot say whether he asked; one before his
    click on Cancel was a buyer, one from the click on is the cancel."""
    stop = x.get("clicked")
    return [t for t, asked in x.get("gone") or [] if asked is not True and (stop is None or t < stop)
            and gone_end(asked, t, x["end"]) != "expired"]


def label(listings: list[dict], events: pd.DataFrame, names: dict[str, int], strict_price: bool = False) -> list[dict]:
    """Each listing's end from his log: `end_label` sold, sold_part, cancelled, expired, sold_or_cancelled or
    unknown, `sold_units`, `back_units`, and what it was read from: `gone` (the game's events on its id, [(when,
    asked)]), `cancelled_at` (the first of them), `clicked` (his click on Cancel) and `mails` (the mail rows set
    against it). Returns the mail rows that fit no listing.

    The game's cancel event ("cancelled_now", ledger.gone_events) fires whenever an auction leaves his list: a sale
    (Nov 30: the alt's posts went a minute after posting and their sale mails followed), its end, or a cancel. So it
    dates the end and the mails say what it was: at the listing's end it is an expiry; before it, a cancel only when
    he clicked cancel (`asked`, rows from Dec 2, 2026; the "cancel" row of his click for older ones) or an "Auction
    cancelled" mail says so, a sale when a sale mail says so or the addon knows he did not cancel. An older row
    before any mail is "sold_or_cancelled".

    A mail goes to a listing of that item and character posted before it, with units still open: for a sale the
    listing whose price is what the buyer paid, then the one whose open units are the mail's, one the game saw a
    buyer on, the oldest. With `strict_price` a sale whose price fits none of them is left over: it belongs to a
    post the listings do not hold (the record counts the addon's own posts only)."""
    for x in listings:
        x.update(end_label="unknown", sold_units=0, back_units=0, cancelled_at=None, gone=[], clicked=None, mails=[])
    if events is None or events.empty or "e" not in events:
        return []
    ev = _with_ts(events)
    by_id = {x["aid"]: x for x in listings if x.get("aid")}
    for r in ev[ev["e"] == "cancel"].sort_values("ts", kind="mergesort").itertuples(index=False):
        aid = _number(getattr(r, "id", None))
        x = by_id.get(int(aid)) if aid else None
        if x is not None and x["clicked"] is None:
            x["clicked"] = r.ts
    for g in gone_events(ev).sort_values("ts", kind="mergesort").itertuples(index=False):
        x = by_id.get(int(g.id))
        if x is None:
            continue
        x["gone"].append((g.ts, g.asked))
        if x["cancelled_at"] is None:
            x["cancelled_at"] = g.ts
            x["end_label"] = gone_end(g.asked, g.ts, x["end"])
    for x in listings:
        if x["clicked"] is not None and x["end_label"] in ("unknown", "sold_or_cancelled") and not _buyers(x):
            x["end_label"] = "cancelled"                   # the older addon's event could not say he asked: his click does
            x["cancelled_at"] = x["cancelled_at"] or x["clicked"]

    def left(x: dict) -> int:
        return x["qty"] - x["sold_units"] - x["back_units"]

    over = []
    at_end = pd.Timedelta(minutes=AT_END_MIN)
    for r in ev[ev["e"].isin(MAILS)].sort_values("ts", kind="mergesort").itertuples(index=False):
        kind, who = r.e, getattr(r, "c", None)
        item, qty = _number(getattr(r, "item", None)), _number(getattr(r, "qty", None))
        m = _SUBJECT.match(str(getattr(r, "subject", "") or ""))
        if item is None and m:
            item = _name_id(m.group(1), names)
        if item is None:
            item = _name_id(getattr(r, "name", None), names)
        if (qty is None or qty <= 0) and m:
            qty = int(m.group(2) or 1)
        gross, cut = _number(getattr(r, "gross", None)), _number(getattr(r, "cut", None))
        mail = {"kind": kind, "ts": r.ts, "char": who, "item": None if item is None else int(item),
                "name": getattr(r, "name", None) if isinstance(getattr(r, "name", None), str) else None,
                "qty": int(qty or 0), "gross": gross, "cut": cut, "deposit": _number(getattr(r, "deposit", None))}
        if item is None or not qty or qty <= 0:
            over.append(mail)
            continue
        item, qty = int(item), int(qty)
        cand = [x for x in listings if x["item"] == item and x["t"] <= r.ts
                and (x["source"] == "auctionator" or x["char"] == who) and left(x) > 0
                and (kind != "sold" or x["end_label"] != "cancelled" or _buyers(x))
                and (kind != "expired" or x["end"] is None or r.ts >= x["end"] - at_end)]
        if kind == "sold" and gross and gross > 0:
            won = _number(getattr(r, "buyout", None))      # a mail of gear names the buyout the auction had
            fits = [x for x in cand if any(abs(u * qty - gross) < max(qty, 1) for u in x["units"])
                    or (not x.get("commodity") and won in x["units"] and gross <= won)]
            if fits or strict_price:
                cand = fits
        if strict_price:
            cand = [x for x in cand if left(x) >= qty]     # one mail, one auction
        cand.sort(key=lambda x: (left(x) != qty, not any(t <= r.ts for t in _buyers(x)) if kind == "sold" else False, x["t"]))
        if not cand:
            over.append(mail)
            continue
        for x in cand:
            take = min(qty, left(x))
            x["mails"].append(dict(mail, qty=take))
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
    return over


# ------------------------------------------------------------------------------------------------ the house's word
def _house_rows(hours: pd.DataFrame | None) -> dict[int, dict]:
    """What the house's hourly snapshots saw of each auction id of his (own_hours rows): `left` (the first snapshot
    without it), `tl` (the time left the snapshot before showed) and `fills` ([(snapshot, units)] bought while it
    stayed listed)."""
    if hours is None or len(hours) == 0 or not {"ts", "id", "qty_before", "qty_after"} <= set(hours.columns):
        return {}
    h = hours.assign(at=pd.to_datetime(hours["ts"], utc=True, errors="coerce")).dropna(subset=["at"]).sort_values("at", kind="mergesort")
    out: dict[int, dict] = {}
    for aid, g in h.groupby("id"):
        gone = g[g["qty_after"] <= 0]
        part = g[(g["qty_after"] > 0) & (g["qty_after"] < g["qty_before"])]
        out[int(aid)] = {"left": gone["at"].iloc[0] if len(gone) else None,
                         "tl": str(gone["tl_before"].iloc[0]) if len(gone) and "tl_before" in gone else "",
                         "fills": [(t, int(a - b)) for t, a, b in zip(part["at"], part["qty_before"], part["qty_after"])]}
    return out


def _gone_by_price(mine: list[dict], lows: pd.DataFrame | None, now: pd.Timestamp) -> list:
    """For each auction, the first hourly snapshot that shows the lowest listing of its item above his price while
    its time still ran: his listing was no longer there (ledger.gone_from_the_house's rule, which the inventory
    applies to the listings still open; here to every auction of the record). Only snapshots GONE_WAIT_MIN after
    the post (one drawn sooner may predate it) and, where the length is not logged, within the shortest length."""
    out: list = [None] * len(mine)
    if lows is None or len(lows) == 0 or not {"ts", "item", "min"} <= set(lows.columns):
        return out
    ts = lows["ts"] if pd.api.types.is_datetime64_any_dtype(lows["ts"]) else pd.to_datetime(lows["ts"], utc=True, errors="coerce")
    near = lows.assign(ts=ts)[lows["item"].isin({x["item"] for x in mine})]
    by_item = {int(i): g.sort_values("ts", kind="mergesort") for i, g in near.groupby("item")}
    wait, shortest = pd.Timedelta(minutes=GONE_WAIT_MIN), pd.Timedelta(hours=min(POST_HOURS.values()))
    for k, x in enumerate(mine):
        g = by_item.get(x["item"])
        if g is None:
            continue
        stop = min(x["end"] if x["end"] is not None else x["t"] + shortest, now)
        w = g[(g["ts"] >= x["t"] + wait) & (g["ts"] <= stop) & (g["min"] > x["unit"])]
        out[k] = w["ts"].iloc[0] if len(w) else None
    return out


# ------------------------------------------------------------------------------------------------ the record
def _settle(x: dict, now: pd.Timestamp, house: dict, priced: pd.Timestamp | None, read_at: pd.Timestamp | None) -> None:
    """How one auction ended: `fate` sold, part (some of it sold, the rest ran out or was cancelled), expired,
    cancelled, up, pending (its time is over and the mailbox has not been read since) or unknown (read since, and
    nothing says), `units` (pieces known sold, None when the log cannot say how many), `by` (log, or house where only
    the house's snapshots say), `paid` (a sale mail for every piece sold), `waiting` (sold, and the mailbox has not
    been read since its money can have come) and `wait` (seconds to its first buyer; `exact` from the game's event,
    otherwise the latest it can have been).

    His log first: a mail for every piece, his cancel, an "expired" mail or the game's event at its end, the game's
    event before its end. Every auction that left his list early without a click and whose mail was read since was
    a sale (9 of 9 by Dec 4), so such an auction counts as sold before its mail is read. Where the log is silent,
    the house: an auction its snapshots showed with under 30 minutes left and then not at all ran out; one gone
    while it still had time, by its id or by the lowest listing standing above his price (`priced`), was bought
    (a cancel is a click the log holds)."""
    q, s, end, until = x["qty"], x["sold_units"], x["end"], x["until"]
    buyers = _buyers(x)
    kinds = {m["kind"] for m in x["mails"]}
    hv = house.get(x["aid"]) or {}
    left, fills = hv.get("left"), hv.get("fills") or []
    early = left is not None and end is not None and left < end       # gone from the house with time still to run
    whole = q == 1 or len(buyers) >= q or early or priced is not None
    cancel = x["clicked"] is not None or "cancelled" in kinds or any(a is True for _, a in x["gone"])
    ran_out = "expired" in kinds or any(a is not True and gone_end(a, t, end) == "expired" for t, a in x["gone"])
    by, units = "log", None
    if s >= q:
        fate, units = "sold", q
    elif buyers and q == 1:
        fate, units = "sold", 1                            # its one piece found a buyer: a later click came too late
    elif cancel or ran_out:
        fate, units = ("part", s or None) if s or buyers else ("cancelled" if cancel else "expired", 0)
    elif buyers:
        fate, units = "sold", q if whole else (s or None)
    elif left is not None and not early and hv.get("tl") == "SHORT":
        bought = max(s, sum(u for _, u in fills))
        fate, units, by = ("part", bought, "house") if bought else ("expired", 0, "house")
    elif early or priced is not None:
        fate, units, by = "sold", q, "house"
    elif now < until:
        fate, units = "up", s
    elif s:
        fate, units = "sold", s                            # part of it by mail; nothing says how the rest ended
    elif read_at is None or read_at < until + pd.Timedelta(hours=MAIL_DELAY_H):
        fate = "pending"
    else:
        fate = "unknown"
    wait, exact = None, False
    if fate in ("sold", "part") or s:
        paid_at = [m["ts"] for m in x["mails"] if m["kind"] == "sold"]
        if buyers:
            wait, exact = (buyers[0] - x["t"]).total_seconds(), True
        else:
            first = [t for t, _ in fills[:1]] + ([left] if early else []) + ([priced] if priced is not None else [])
            # a sale's money is in the mailbox an hour after the sale: the mail was read at least that much later
            first += [min(min(paid_at) - pd.Timedelta(hours=MAIL_DELAY_H), until)] if paid_at else []
            if first:
                wait = max(0.0, (min(first) - x["t"]).total_seconds())
    found = fate in ("sold", "part")
    paid = found and units is not None and s >= units
    # the last word of a sale: its money is in the mailbox an hour later, so a mailbox read before that cannot
    # have shown it. Read since and still no mail row: the log lost it (identical mails are logged once)
    heard = max(buyers) if buyers else left if early else priced
    waiting = found and not paid and (read_at is None or heard is None or read_at < heard + pd.Timedelta(hours=MAIL_DELAY_H))
    x.update(fate=fate, units=units, by=by, wait=wait, exact=exact, paid=paid, waiting=waiting)


def _earned(mail: dict) -> int:
    """What a sale brought after the cut: what the buyer paid less the house's cut. The deposit that comes back
    with it was his own money (the old record counted the mail's money, deposit and all)."""
    return int(round((mail.get("gross") or 0) - (mail.get("cut") or 0))) if mail.get("kind") == "sold" else 0


def _deposits(auctions: list[dict], vendor: dict | None) -> None:
    """Each auction's `deposit`, where it is known: what his own sale mails of that item returned per piece at
    that length, else the game's rule on the merchant price (plan.deposit: it matched all 22 of his sale mails whose
    item has a trusted merchant price by Dec 4, to the copper). `lost`: the deposit of the pieces that did not
    sell (a cancel keeps the deposit too)."""
    from .plan import DEPOSIT_RATE, deposit

    own: dict[tuple, float] = {}
    for x in auctions:
        for m in x["mails"]:
            if m["kind"] == "sold" and m.get("deposit") is not None and m["qty"] > 0 and x["hours"]:
                own.setdefault((x["item"], x["hours"]), m["deposit"] / m["qty"])
    for x in auctions:
        rate = own.get((x["item"], x["hours"]))
        price = (vendor or {}).get(x["item"])
        if rate is not None:
            dep = int(rate * x["qty"])
        elif price and x["hours"] in DEPOSIT_RATE:
            dep = deposit(x["qty"], float(price), x["hours"])
        else:
            dep = None
        x["deposit"] = dep
        unsold = x["qty"] if x["fate"] in ("expired", "cancelled") else (
            x["qty"] - x["units"] if x["fate"] == "part" and x["units"] is not None else None)
        x["lost"] = None if dep is None or unsold is None else int(dep * unsold / x["qty"])


def _decisions(auctions: list[dict]) -> list[dict]:
    """His posts as decisions to list an item at a price: posts of one item at one price by one character within
    SAME_LISTING_MIN of each other are one (the 13 writs of Dec 4 went up in three clicks). `outcome`: sold when a
    piece of it sold, unsold when all of it ran out, None while open or when he cancelled all of it himself."""
    out: list[dict] = []
    last: dict[tuple, dict] = {}
    near = pd.Timedelta(minutes=SAME_LISTING_MIN)
    for x in sorted(auctions, key=lambda x: x["t"]):
        key = (x["char"], x["item"], x["unit"])
        d = last.get(key)
        if d is None or x["t"] - d["last"] > near:
            d = {"item": x["item"], "unit": x["unit"], "t": x["t"], "hours": x["hours"], "auctions": []}
            out.append(d)
            last[key] = d
        d["auctions"].append(x)
        d["last"] = x["t"]
    for d in out:
        fates = {x["fate"] for x in d["auctions"]}
        d["outcome"] = ("sold" if fates & {"sold", "part"} else
                        "unsold" if fates <= {"expired", "cancelled"} and "expired" in fates else None)
    return out


def _compare(groups: dict) -> dict | None:
    """{group: {n, sold}} with `show`: whether there are enough known cases to put side by side."""
    known = {k: v for k, v in groups.items() if v["n"]}
    if not known:
        return None
    total = sum(v["n"] for v in known.values())
    return {"groups": known, "cases": total,
            "show": total >= NEED_CASES and sum(v["n"] >= NEED_EACH for v in known.values()) >= 2}


def _by_price(decisions: list[dict], lows: pd.DataFrame | None) -> dict | None:
    """Sold and unsold decisions by where his price stood against the house's lowest listing in its last hourly
    snapshot before the post (at most LOW_MAX_AGE_MIN old): under it, at it (within AT_LOW) or above it. The
    snapshot can be an hour old and gear with a random suffix shares one item id, so this is a rough position."""
    if lows is None or len(lows) == 0 or not {"ts", "item", "min"} <= set(lows.columns):
        return None
    groups = {k: {"n": 0, "sold": 0} for k in ("under", "at", "above")}
    age = pd.Timedelta(minutes=LOW_MAX_AGE_MIN)
    mine = lows[lows["item"].isin({d["item"] for d in decisions})]
    for d in decisions:
        if d["outcome"] is None:
            continue
        w = mine[(mine["item"] == d["item"]) & (mine["ts"] <= d["t"]) & (mine["ts"] >= d["t"] - age)]
        low = _number(w.sort_values("ts")["min"].iloc[-1]) if len(w) else None
        if not low or low <= 0:
            continue
        x = d["unit"] / low
        g = groups["under" if x < 1 - AT_LOW else "at" if x <= 1 + AT_LOW else "above"]
        g["n"] += 1
        g["sold"] += d["outcome"] == "sold"
    return _compare(groups)


def _by_hours(decisions: list[dict]) -> dict | None:
    groups: dict = {}
    for d in decisions:
        if d["outcome"] is not None and d["hours"]:
            g = groups.setdefault(str(d["hours"]), {"n": 0, "sold": 0})
            g["n"] += 1
            g["sold"] += d["outcome"] == "sold"
    return _compare(groups)


def _utc(v) -> pd.Timestamp:
    t = pd.Timestamp(v)
    return t.tz_localize("UTC") if t.tzinfo is None else t.tz_convert("UTC")


def _iso(t) -> str | None:
    return None if t is None or pd.isna(t) else pd.Timestamp(t).isoformat(timespec="seconds")


def _mail_read(inv: dict | None, ev: pd.DataFrame) -> dict:
    """Character -> the last time its mailbox was read: the addon's own scan (inventory `mail.at`), or the newest
    mail row of that character where the inventory has none."""
    read: dict = {}
    chars = (inv or {}).get("chars") if isinstance(inv, dict) else None
    for ch in (chars.values() if isinstance(chars, dict) else []):
        mail = ch.get("mail") if isinstance(ch, dict) else None
        at = _number(mail.get("at")) if isinstance(mail, dict) else None
        if at and isinstance(ch.get("name"), str):
            read[ch["name"]] = pd.Timestamp(at, unit="s", tz="UTC")
    mails = ev[ev["e"].isin(MAILS + ("won",))]
    for who, t in mails.groupby(_col(mails, "c"), sort=False)["ts"].max().items():
        read[who] = max(read.get(who, t), t)
    return read


def auctions(events: pd.DataFrame | None, now: datetime, *, names: dict[int, str] | None = None,
             hours: pd.DataFrame | None = None, lows: pd.DataFrame | None = None,
             inv: dict | None = None) -> tuple[list[dict], list[dict]]:
    """(every auction the addon's own posts made, each with its end (_settle) and `name`; the mail rows that fit
    none of them). Auctionator's rows make no auction here. `hours`: own_hours rows; `lows`: the house's hourly
    rows (ts, item, min); `inv`: the inventory (when each mailbox was last read)."""
    if events is None or getattr(events, "empty", True) or "e" not in events:
        return [], []
    ev = _with_ts(events)
    mine = [x for x in listings_from_posts(ev) if x["source"] == "addon"]
    known = event_names(ev)                                # the names his own log carries (a suffix and all)
    table: dict[str, int] = {}
    for x in mine:
        x["name"] = known.get(x["item"]) or (names or {}).get(x["item"])
        for name in ((names or {}).get(x["item"]), known.get(x["item"])):
            if isinstance(name, str) and name:
                table[name] = x["item"]
    over = label(mine, ev, table, strict_price=True)
    now = _utc(now)
    for x in mine:
        # the latest it can end: its length, or the longest there is where the log lost the length
        x["until"] = x["end"] if x["end"] is not None else x["t"] + pd.Timedelta(hours=LONGEST_H)
    house = _house_rows(hours)
    priced = _gone_by_price(mine, lows, now)
    read = _mail_read(inv, ev)
    for x, p in zip(mine, priced):
        _settle(x, now, house, p, read.get(x["char"]))
    return mine, over


def _items(mine: list[dict]) -> list[dict]:
    """Per item: auctions, sold (in whole or in part), expired, cancelled, open (up or no known end), units known
    sold, earned after the cut (its sale mails), lost (deposits of what did not sell)."""
    rows: dict[int, dict] = {}
    for x in mine:
        it = rows.setdefault(x["item"], {"item": x["item"], "name": x["name"] or f"item {x['item']}", "auctions": 0,
                                         "sold": 0, "expired": 0, "cancelled": 0, "open": 0, "units": 0, "earned": 0,
                                         "lost": 0})
        it["auctions"] += 1
        it["sold" if x["fate"] in ("sold", "part") else x["fate"] if x["fate"] in ("expired", "cancelled") else "open"] += 1
        it["units"] += x["units"] or 0
        it["earned"] += sum(_earned(m) for m in x["mails"])
        it["lost"] += x["lost"] or 0
    return list(rows.values())


def record(events: pd.DataFrame | None, now: datetime, *, names: dict[int, str] | None = None,
           vendor: dict[int, int] | None = None, lows: pd.DataFrame | None = None, hours: pd.DataFrame | None = None,
           inv: dict | None = None, tz: ZoneInfo | None = None, cut: float = 0.05) -> dict | None:
    """His selling record for plan.json (`selling`): every auction the addon logged, how it ended, what the sales
    brought after the cut, the deposits the unsold ones cost, how fast the sold ones went, and per item what sold
    best and what did not sell at all. None when the log has no post at all.

    Counted from the first post the addon logged itself (`since`): from then both the posts and their ends are in
    the log. `left_out` names what is not counted: Auctionator's posting history from before (`posts`), the mails
    read before then (`sales`, `earned`, `expired`: the ends of those older posts), the sale mails since that fit no
    counted auction (`stray`) and Auctionator's later rows the addon has no post for (`unlogged`).

    `names`: item id -> name; `vendor`: trusted merchant prices (for deposits); `lows`: the house's hourly rows (ts,
    item, min); `hours`: own_hours rows; `inv`: the inventory (when each mailbox was last read); `tz`: the owner's,
    for the days; `cut`: the house's share of a sale, for money still in the mail."""
    if events is None or getattr(events, "empty", True) or "e" not in events:
        return None
    ev = _with_ts(events)
    posts = ev[ev["e"] == "post"]
    if posts.empty:
        return None
    theirs = _theirs(posts)
    start = posts.loc[~theirs, "ts"].min() if (~theirs).any() else None
    other = theirs & ~posts.index.isin(_repeats(posts))    # Auctionator's rows that are no copy of an addon post
    before = posts[other] if start is None else posts[other & (posts["ts"] < start)]

    def day(t) -> str | None:
        return None if t is None or pd.isna(t) else pd.Timestamp(t).tz_convert(tz or "UTC").strftime("%Y-%m-%d")

    if lows is not None and len(lows) and "ts" in lows and not pd.api.types.is_datetime64_any_dtype(lows["ts"]):
        lows = lows.assign(ts=pd.to_datetime(lows["ts"], utc=True, errors="coerce"))
    mine, over = auctions(ev, now, names=names, hours=hours, lows=lows, inv=inv)
    earlier = [m for m in over if start is None or m["ts"] < start]
    stray = [m for m in over if m["kind"] == "sold" and start is not None and m["ts"] >= start]
    out: dict = {"since": _iso(start), "since_day": day(start), "auctions": len(mine),
                 "left_out": {"posts": int(len(before)), "first_day": day(before["ts"].min() if len(before) else None),
                              "last_day": day(before["ts"].max() if len(before) else None),
                              # the mails read before his first logged post: the ends of older posts (11 sales and 3
                              # expiries, read on the evening of Nov 27, 2026)
                              "sales": sum(1 for m in earlier if m["kind"] == "sold"),
                              "earned": sum(_earned(m) for m in earlier),
                              "expired": sum(1 for m in earlier if m["kind"] == "expired"),
                              # sale mails from then on that fit no counted auction: a post the log lacks (posted
                              # where the addon did not run), or a price that fits none of his (none by Dec 4)
                              "stray": len(stray), "stray_earned": sum(_earned(m) for m in stray),
                              # Auctionator rows from `since` on that repeat no post of the addon (posted without it)
                              "unlogged": 0 if start is None else int((other & (posts["ts"] >= start)).sum())}}
    if not mine:
        return out                                         # only Auctionator's history: nothing has both sides

    _deposits(mine, vendor)
    ends = {k: 0 for k in ("sold", "part", "expired", "cancelled", "up", "pending", "unknown")}
    for x in mine:
        ends[x["fate"]] += 1
    sold = [x for x in mine if x["fate"] in ("sold", "part")]
    unsold = [x for x in mine if x["fate"] in ("expired", "cancelled", "part")]
    waits = sorted(x["wait"] for x in sold if x["wait"] is not None)
    unpaid = [x for x in sold if not x["paid"]]
    waiting = [x for x in unpaid if x["waiting"]]
    owed = [int(x["unit"] * (x["units"] - x["sold_units"]) * (1 - cut)) for x in waiting if x["units"] is not None]
    rows = _items(mine)
    # what did not sell: items with nothing sold, the most auctions run out first, then what cost the most
    stuck = sorted((r for r in rows if r["expired"] and not r["sold"]), key=lambda r: (-r["expired"], -r["lost"], r["name"]))
    top = stuck[0] if stuck else None
    mostly = None
    if top and top["expired"] >= NEED_EACH and 2 * top["expired"] >= ends["expired"]:
        # one item behind most of what ran out: the rest of his record without it
        rest = [x for x in mine if x["item"] != top["item"] and x["fate"] in ("sold", "part", "expired", "cancelled")]
        mostly = {"item": top["item"], "name": top["name"], "expired": top["expired"], "known": len(rest),
                  "sold": sum(1 for x in rest if x["fate"] in ("sold", "part"))}
    decisions = _decisions(mine)
    newest = ev.loc[~_theirs(ev), "ts"].max()
    out.update({
        "posts": len({x["post"] for x in mine}),
        "through": _iso(newest), "through_day": day(newest),
        "ends": ends,
        # of those ends, the ones only the house's snapshots know (the log had no word)
        "by_house": sum(1 for x in mine if x["by"] == "house"),
        "earned": sum(_earned(m) for x in mine for m in x["mails"]),
        "sales": sum(1 for x in mine for m in x["mails"] if m["kind"] == "sold"),
        # sold by the game's word or the house's with no sale mail in the log: `waiting` of them because the mailbox
        # has not been read since (`owed`: what those should bring after the cut, where the pieces are known)
        "unpaid": {"auctions": len(unpaid), "waiting": len(waiting), "owed": sum(owed)},
        "deposits": {"lost": sum(x["lost"] or 0 for x in unsold), "known": sum(1 for x in unsold if x["lost"] is not None),
                     "unsold": len(unsold)},
        # seconds from the post to the first buyer: `minute` and `hour` count the sold auctions known to have found
        # one that fast, `median` is the time half of them were under (an upper bound: `exact` of `n` are to the
        # second, from the game's event; the rest are the latest the log and the house allow)
        "speed": None if not waits else {"n": len(waits), "minute": sum(w <= 60 for w in waits),
                                         "hour": sum(w <= 3600 for w in waits),
                                         "median": int(waits[(len(waits) - 1) // 2]),
                                         "exact": sum(1 for x in sold if x["exact"])},
        "best": sorted((r for r in rows if r["earned"] > 0), key=lambda r: (-r["earned"], r["name"]))[:TOP_ITEMS],
        "stuck": stuck[:TOP_ITEMS],
        "mostly": mostly,
        "items": len(rows),
        "by_price": _by_price(decisions, lows),
        "by_hours": _by_hours(decisions),
    })
    return out
