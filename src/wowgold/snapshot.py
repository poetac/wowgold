"""Turn raw auction snapshots into per-item order-book statistics and sales estimates.

Why this matters: the API gives listings, never sales. Sales are inferred from what leaves the book
between two snapshots. Forever's auction house is retail-style:
  * commodities (herbs, ore, cloth, potions...) are bought by quantity, always from the cheapest unit up and,
    at an equal price, from the newest listing first, so units consumed contiguously from the front of the
    book in that order are sales; anything that vanished while a listing ahead of it survived untouched (a
    cheaper one, or a newer one at the same price) must have been cancelled (or expired).
  * gear is listed one per auction; a vanished listing with time left is a sale unless a cheaper
    identical listing survived (buyers take the cheapest), in which case it was probably cancelled, or a new
    listing of the same item appeared (a cancel and repost to change the price), in which case it may be either.
Every estimate is a range [sold_lo, sold_hi]. Inside sold_lo, `sold_sure` is the part no cancel can explain: units
taken out of a commodity listing that is still there (its quantity only ever drops by a purchase). The rest of
sold_lo is whole listings gone from the front of the book with time left: sold, or cancelled by their seller,
and the API cannot say which (a 20,000-unit wall that vanishes from the front counts as 20,000 sold). Part of that
rest is `sold_chain`: whole listings gone AHEAD of a certain fill, which the buyer of that fill went through first
unless their sellers cancelled them inside the hour. `pair_report` measures how much of an estimate rests on
which, from two raw snapshots in a row.

`repost_units` is the part of sold_lo whose whole listing has a twin among the hour's new listings: the same good,
the same quantity, at its price or up to 5% under (`repost_twins`). A seller who cancels and posts again to stand
first in line leaves exactly that mark; so does a farmer who sells a stack of 20 and posts the next one. Measured on
the raw pairs of Nov 29 and 30 (house 114, commodities), the mark is no better than chance: it sits on 11% and 12% of
the whole listings counted into sold_lo, against 16% and 18% of listings partly bought in the same hour (certain
sales) and 25% and 17% of untouched listings at the front of the book. So it is computed, never subtracted from the series, and not stored
in the hourly rows (research/AGENDA.md, S2, says what would change that).
"""

from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np
import pandas as pd

TIME_LEFT_ORDER = {"SHORT": 0, "MEDIUM": 1, "LONG": 2, "VERY_LONG": 3}
PARKED_RATIO = 20.0  # listings priced above 20x the 25th percentile are "parked", excluded from stats

AUCTION_COLUMNS = ["id", "item", "qty", "unit", "tl", "kind"]

STAT_COLUMNS = ["n", "qty", "min", "mkt", "p10", "p25", "p50", "d5", "d10", "d25", "cost10", "n_parked"]


# --------------------------------------------------------------------------- parsing
def _item_id(item: dict | int) -> int:
    if isinstance(item, dict):
        return int(item.get("id", 0))
    if isinstance(item, bool):      # json true/false: not an id (int(True) would be item 1)
        raise TypeError("not an item id")
    return int(item)


def parse_auctions(payload: dict | None, kind: str) -> pd.DataFrame:
    """Normalize an auctions or commodities payload into a DataFrame with AUCTION_COLUMNS.

    kind: "c" for the commodities endpoint, "i" for the item auctions endpoint.
    Unit price: unit_price when present, else buyout / quantity. Bid-only listings are dropped.
    """
    # A payload that is not an object, or whose "auctions" is not a list (a changed API, a proxy's answer), parses
    # to no listings: collect_house then calls the half missing (suspect), instead of the house failing with a crash.
    rows = payload.get("auctions") if isinstance(payload, dict) else None
    if not isinstance(rows, list):
        rows = []
    ids, items, qtys, units, tls = [], [], [], [], []
    for a in rows:
        if not isinstance(a, dict):     # a null or a bare number among the listings costs that entry, not the house
            continue
        try:
            q = int(a.get("quantity", 1) or 1)
            if "unit_price" in a and a["unit_price"]:
                u = int(a["unit_price"])
            elif a.get("buyout"):
                u = int(a["buyout"]) // max(q, 1)
            else:
                continue  # bid-only or malformed
            item = _item_id(a["item"])
            # item 0 is "no id" (an item object without one). A unit price over 2**32 copper is above the game's gold
            # cap (~214,748g) and a quantity over 2**31 is no real listing: kept, either could overflow the int64
            # arrays below (price x quantity) and cost the whole house
            if u <= 0 or q <= 0 or item <= 0 or u >= 2**32 or q >= 2**31:
                continue
            ids.append(int(a["id"]))
            items.append(item)
            qtys.append(q)
            units.append(u)
            # a time_left value Blizzard adds later is "unknown" (NaN, read as not about to expire, as before); passed
            # through as is, pandas deprecates it and a future pandas raises: every listing of the house lost
            tl = str(a.get("time_left", "LONG"))
            tls.append(tl if tl in TIME_LEFT_ORDER else None)
        except (KeyError, TypeError, ValueError):
            continue
    df = pd.DataFrame(
        {
            "id": np.asarray(ids, dtype=np.int64),
            "item": np.asarray(items, dtype=np.int64),
            "qty": np.asarray(qtys, dtype=np.int64),
            "unit": np.asarray(units, dtype=np.int64),
            "tl": pd.Categorical(tls, categories=list(TIME_LEFT_ORDER)),
            "kind": kind,
        }
    )
    return df


def combine(items_df: pd.DataFrame, commodities_df: pd.DataFrame) -> pd.DataFrame:
    df = pd.concat([commodities_df, items_df], ignore_index=True)
    df = df.drop_duplicates("id", keep="first")
    return df


# ------------------------------------------------------------------------ aggregation
def _quantile_price(units: np.ndarray, cum: np.ndarray, total: int, frac: float) -> int:
    target = max(1.0, frac * total)
    idx = int(np.searchsorted(cum, target, side="left"))
    idx = min(idx, len(units) - 1)
    return int(units[idx])


def aggregate(df: pd.DataFrame) -> pd.DataFrame:
    """Per-item order-book stats. Prices in copper. Index: item id."""
    if df.empty:
        return pd.DataFrame(columns=STAT_COLUMNS).astype("int64")
    d = df.sort_values(["item", "unit"], kind="mergesort")
    items = d["item"].to_numpy()
    units = d["unit"].to_numpy()
    qtys = d["qty"].to_numpy()
    starts = np.flatnonzero(np.r_[True, items[1:] != items[:-1]])
    ends = np.r_[starts[1:], len(items)]
    out = np.zeros((len(starts), len(STAT_COLUMNS)), dtype=np.int64)
    for gi, (s, e) in enumerate(zip(starts, ends)):
        u = units[s:e]
        q = qtys[s:e]
        cum = np.cumsum(q)
        total = int(cum[-1])
        p25 = _quantile_price(u, cum, total, 0.25)
        sane = u <= max(p25 * PARKED_RATIO, p25 + 1)
        n_parked = int((~sane).sum())
        if n_parked:
            u, q = u[sane], q[sane]
            cum = np.cumsum(q)
            total = int(cum[-1])
        mn = int(u[0])
        # market value: quantity-weighted mean of the cheapest 15% of units (at least one unit)
        take = max(1, int(math.ceil(total * 0.15)))
        k = int(np.searchsorted(cum, take, side="left"))
        k = min(k, len(u) - 1)
        used_q = q[: k + 1].copy()
        used_q[-1] -= int(cum[k] - take) if cum[k] > take else 0
        mkt = int(round(float((u[: k + 1] * used_q).sum()) / max(1, int(used_q.sum()))))
        p10 = _quantile_price(u, cum, total, 0.10)
        p25 = _quantile_price(u, cum, total, 0.25)
        p50 = _quantile_price(u, cum, total, 0.50)
        d5 = int(q[u <= mn * 1.05].sum())
        m10 = u <= mn * 1.10
        d10 = int(q[m10].sum())
        d25 = int(q[u <= mn * 1.25].sum())
        cost10 = int((u[m10] * q[m10]).sum())
        out[gi] = [e - s, total, mn, mkt, p10, p25, p50, d5, d10, d25, cost10, n_parked]
    res = pd.DataFrame(out, columns=STAT_COLUMNS, index=pd.Index(items[starts], name="item"))
    return res


# --------------------------------------------------------------------------- sales
@dataclass
class DiffResult:
    per_item: pd.DataFrame  # index item: sold_lo, sold_hi, new_qty, cancel_qty, sold_sure, sold_chain, repost_units
    gap_hours: float


def diff_snapshots(prev: pd.DataFrame, curr: pd.DataFrame, gap_hours: float = 1.0, detail: list | None = None,
                   newest_first: bool = True, per_listing: dict | None = None) -> DiffResult:
    """Estimate per-item sales between two snapshots (see module docstring). `detail`, when given, receives one
    (item, qty, unit, time left, how) per listing counted into sold_lo: how is "partial" (still listed with fewer
    units: certain) or "gone" (the whole listing left the front of the book: sold or cancelled).

    `newest_first=False` counts a commodity the way every hourly row before market day Dec 1, 2026 was counted (a
    price level in the order the snapshot gave it, an untouched listing at the fill's price stepped over): kept so
    that an old pair can be recounted as its hourly rows were, and to be removed once nothing needs that.

    `per_listing`, when given, receives {listing id: [lo, hi, sure]}: the units each listing of `prev` added to
    sold_lo, sold_hi and sold_sure (a listing that added nothing is left out). It only measures: a listing whose
    seller and end are known (research/studies/own_listings.py) is scored against it. Not filled by the walk
    before Dec 2026.

    `repost_units` (an added column, nothing else depends on it): the units of sold_lo from whole commodity listings
    gone with a twin among the new listings (`repost_twins`); sold_lo - repost_units is never under sold_sure. 0 in
    the walk before Dec 2026 and for gear."""
    cols = ["sold_lo", "sold_hi", "new_qty", "cancel_qty", "sold_sure", "sold_chain", "repost_units"]
    if prev is None or prev.empty or curr is None or curr.empty:
        return DiffResult(pd.DataFrame(columns=cols, dtype="int64"), gap_hours)

    cur_qty = curr.set_index("id")["qty"]
    p = prev.copy()
    p["qty_c"] = p["id"].map(cur_qty).fillna(0).astype(np.int64)
    p["gone"] = ~p["id"].isin(cur_qty.index)
    p["consumed"] = (p["qty"] - p["qty_c"]).clip(lower=0)

    new = curr[~curr["id"].isin(p["id"])]
    new_qty = new.groupby("item")["qty"].sum()
    new_n = new.groupby("item")["id"].count()
    # relist detection: a vanished listing that reappears with the same quantity AND the same unit price
    # (cancel + repost to refresh the duration). Matching on quantity alone is wrong: stacks of 20 are common.
    new_keys = set(zip(new["item"].to_numpy(), new["qty"].to_numpy(), new["unit"].to_numpy()))

    acc: dict[int, list[int]] = {}
    gone_lo: list[tuple[int, int, int, int]] = []   # (item, qty, unit, units counted into sold_lo): whole listings gone

    touched_items = p.loc[p["consumed"] > 0, "item"].unique()
    # The order a buyer meets the listings in: cheapest first and, at an equal price, the newest first (the highest
    # listing id). Until Nov 30, 2026 a price level was walked in the order the snapshot gave it and an untouched
    # listing at the fill's price was stepped over, so an old listing that vanished behind newer untouched ones
    # counted as sold (28,541 one-copper Sharp Arrows in one hour on Nov 29: all cancelled), and the walk stopped
    # at once where an older listing stayed at the lowest price while newer ones sold (18,872 units missed in that
    # hour). On that hour's raw pair the order held without exception: none of 3,727 listings cheaper than a
    # certain fill survived, all 1,218 newer listings at a fill's price were gone, and 5% of the older ones.
    order = (dict(by=["item", "unit", "id"], ascending=[True, True, False]) if newest_first
             else dict(by=["item", "unit"]))
    book = p[p["item"].isin(touched_items)].sort_values(kind="mergesort", **order)
    for item, full in book.groupby("item", sort=False):
        kind = str(full["kind"].iloc[0])
        lo = hi = cancel = sure = chain = 0
        if kind == "c" and not newest_first:
            lo, hi, cancel, sure = _walk_as_before_dec_2026(item, full, new_keys, detail)
        elif kind == "c":
            # walk the book in that order; consumption is contiguous until the first untouched listing
            filling = True
            ahead = 0       # whole listings gone so far, counted into lo: sales once a certain fill follows them
            again: list = []  # gone, and the same quantity at the same price is among the new listings: in hi so far
            for row in full.itertuples(index=False):
                consumed = int(row.consumed)
                # SHORT (<30m) and MEDIUM (30m-2h) listings can expire before the next hourly snapshot
                may_expire = str(row.tl) in ("SHORT", "MEDIUM")
                if filling:
                    if consumed == 0:
                        filling = False  # a buyer would have taken this one before anything behind it
                        continue
                    if row.gone and may_expire:
                        hi += consumed  # sold or expired: only the upper bound
                        _credit(per_listing, row.id, 0, consumed, 0)
                    elif row.gone and (item, int(row.qty), int(row.unit)) in new_keys:
                        # maybe cancelled and posted again as it was: the upper bound, unless a certain fill
                        # follows. (The mark is weak: on the Nov 29 pair 40% of UNCHANGED listings at a fill's price
                        # had such a twin among the new listings. Stacks of 20 at the going price are common.)
                        hi += consumed
                        again.append((consumed, int(row.unit), str(row.tl), int(row.id)))
                        _credit(per_listing, row.id, 0, consumed, 0)
                    else:
                        lo += consumed
                        hi += consumed
                        _credit(per_listing, row.id, consumed, consumed, 0 if row.gone else consumed)
                        if detail is not None:
                            detail.append((int(item), consumed, int(row.unit), str(row.tl), "gone" if row.gone else "partial"))
                        if row.gone:
                            ahead += consumed
                            gone_lo.append((int(item), int(row.qty), int(row.unit), consumed))
                        else:
                            sure += consumed  # still listed with fewer units: only a purchase does that
                            # and its buyer went through everything ahead of it first, the twins included
                            for units, unit, tl, aid in again:
                                lo += units
                                gone_lo.append((int(item), units, unit, units))
                                _credit(per_listing, aid, units, 0, 0)
                                if detail is not None:
                                    detail.append((int(item), units, unit, tl, "gone"))
                            chain += ahead + sum(a[0] for a in again)
                            filling = False   # a partial fill ends the walk
                else:
                    if consumed and not row.gone:
                        lo += consumed  # partial decrease above the line: unusual but real
                        hi += consumed
                        sure += consumed
                        _credit(per_listing, row.id, consumed, consumed, consumed)
                        if detail is not None:
                            detail.append((int(item), consumed, int(row.unit), str(row.tl), "partial"))
                    elif consumed:
                        cancel += consumed
        else:
            kept_units = full.loc[~full["gone"], "unit"].to_numpy()
            min_kept = kept_units.min() if len(kept_units) else None
            # Re-pricing gear means cancelling it and posting it again: with a new listing of the same item in the
            # same hour, a vanished one may be that, so up to as many vanished listings as there are new ones count
            # only as maybe sold. On Nov 28, three in four hours with a gear "sale" also had a new listing of the
            # same item, and a relist could explain over half of the units (the dearest go first: re-priced down).
            relists = int(new_n.get(item, 0))
            for row in full[full["gone"]].sort_values("unit", ascending=False, kind="mergesort").itertuples(index=False):
                if str(row.tl) == "SHORT":
                    continue  # most likely expired
                if str(row.tl) == "MEDIUM":
                    hi += int(row.qty)
                    _credit(per_listing, row.id, 0, int(row.qty), 0)
                    continue
                if min_kept is not None and min_kept < row.unit:
                    cancel += int(row.qty)
                    hi += int(row.qty)
                    _credit(per_listing, row.id, 0, int(row.qty), 0)
                elif relists > 0:
                    relists -= 1
                    hi += int(row.qty)
                    _credit(per_listing, row.id, 0, int(row.qty), 0)
                else:
                    lo += int(row.qty)
                    hi += int(row.qty)
                    _credit(per_listing, row.id, int(row.qty), int(row.qty), 0)
                    if detail is not None:
                        detail.append((int(item), int(row.qty), int(row.unit), str(row.tl), "gone"))
        acc[int(item)] = [lo, hi, 0, cancel, sure, chain, 0]   # gear is one per auction: nothing about it is ever certain

    for item, q in new_qty.items():
        acc.setdefault(int(item), [0, 0, 0, 0, 0, 0, 0])[2] = int(q)
    if gone_lo:
        g = pd.DataFrame(gone_lo, columns=["item", "qty", "unit", "units"])
        twin = repost_twins(g, new)
        for item, units in g.loc[twin].groupby("item")["units"].sum().items():
            acc[int(item)][6] = int(units)

    if not acc:
        return DiffResult(pd.DataFrame(columns=cols, dtype="int64"), gap_hours)
    res = pd.DataFrame.from_dict(acc, orient="index", columns=cols).astype(np.int64)
    res.index.name = "item"
    return DiffResult(res, gap_hours)


REPOST_BAND = 0.95   # a twin is priced at the listing's price or up to 5% under it


def repost_twins(gone: pd.DataFrame, new: pd.DataFrame, lower: float = REPOST_BAND) -> np.ndarray:
    """For each row of `gone` (item, qty, unit), whether it has a twin among `new` (item, qty, unit): a listing of
    the same item and quantity priced from `lower` times its price up to its price. One new listing is the twin of
    at most one gone one. Within an item and quantity both are taken dearest first and each gone listing gets the
    dearest new one still free in its window: with windows that move with the price this pairs as many as can be
    paired. A split (40 cancelled, two 20s posted) is no twin: only the same quantity counts. Returns a bool array
    in the order of `gone`."""
    if gone is None or not len(gone) or new is None or not len(new):
        return np.zeros(0 if gone is None else len(gone), dtype=bool)
    key = ["item", "qty"]
    g = gone[["item", "qty", "unit"]].astype("int64").reset_index(drop=True)
    g["_row"] = np.arange(len(g))
    n = new[["item", "qty", "unit"]].astype("int64")
    n = n[n.set_index(key).index.isin(g.set_index(key).index)]
    out = np.zeros(len(g), dtype=bool)
    if not len(n):
        return out
    g = g.sort_values(key + ["unit"], ascending=[True, True, False], kind="mergesort")
    n = n.sort_values(key + ["unit"], ascending=[True, True, False], kind="mergesort")
    # both lists walked once, side by side: (item, qty) first, then the price from the dearest down
    gk = list(zip(g["item"].to_numpy().tolist(), g["qty"].to_numpy().tolist()))
    nk = list(zip(n["item"].to_numpy().tolist(), n["qty"].to_numpy().tolist()))
    gu, nu, rows = g["unit"].to_numpy().tolist(), n["unit"].to_numpy().tolist(), g["_row"].to_numpy()
    i = j = 0
    while i < len(gk) and j < len(nk):
        if nk[j] < gk[i]:
            j += 1                      # a new listing of a size nothing left in
        elif nk[j] > gk[i]:
            i += 1
        elif nu[j] > gu[i]:
            j += 1                      # dearer than this one, so dearer than every one left in the group
        elif nu[j] >= lower * gu[i]:
            out[rows[i]] = True
            i += 1
            j += 1
        else:
            i += 1                      # nothing free in its window; a cheaper one may still pair with this new one
    return out


def _credit(per_listing: dict | None, aid, lo: int, hi: int, sure: int) -> None:
    """Add one listing's share of a count to `per_listing` (diff_snapshots), when the caller asked for it."""
    if per_listing is None:
        return
    c = per_listing.setdefault(int(aid), [0, 0, 0])
    c[0] += lo
    c[1] += hi
    c[2] += sure


def _walk_as_before_dec_2026(item, full: pd.DataFrame, new_keys: set, detail: list | None) -> tuple[int, int, int, int]:
    """(sold_lo, sold_hi, cancel, sold_sure) of one commodity as counted until market day Nov 30, 2026: a price level
    in the order the snapshot gave it, and an untouched listing at the fill's price stepped over. Wrong both ways
    (see diff_snapshots); kept to recount an old pair as its hourly rows were counted."""
    lo = hi = cancel = sure = 0
    filling = True
    fill_price = None
    for row in full.itertuples(index=False):
        consumed = int(row.consumed)
        may_expire = str(row.tl) in ("SHORT", "MEDIUM")
        if filling:
            if consumed == 0:
                if fill_price is not None and row.unit == fill_price:
                    continue
                filling = False
                continue
            fill_price = row.unit
            if row.gone and may_expire:
                hi += consumed
            elif row.gone and (item, int(row.qty), int(row.unit)) in new_keys:
                hi += consumed
            else:
                lo += consumed
                hi += consumed
                if detail is not None:
                    detail.append((int(item), consumed, int(row.unit), str(row.tl), "gone" if row.gone else "partial"))
                if not row.gone:
                    sure += consumed
                    filling = False
        else:
            if consumed and not row.gone:
                lo += consumed
                hi += consumed
                sure += consumed
                if detail is not None:
                    detail.append((int(item), consumed, int(row.unit), str(row.tl), "partial"))
            elif consumed:
                cancel += consumed
    return lo, hi, cancel, sure


SIZE_BUCKETS = ((1, 19), (20, 199), (200, 1999), (2000, 10**12))


def repost_groups(prev: pd.DataFrame, curr: pd.DataFrame, per_listing: dict) -> pd.DataFrame:
    """The commodity listings of `prev` in four groups, each with its twin mark (`repost_twins`): `gone_lo` (whole
    listings gone and counted into sold_lo), `partial` (still listed with fewer units: certain sales), `survivor`
    (untouched, at or under the dearest gone_lo price of their good: the front of the book, neither sold nor pulled)
    and `pulled` (gone, counted nowhere, LONG or VERY_LONG time left: cancelled). Columns item, qty, unit, units
    (the units in sold_lo for gone_lo, else the listing's quantity), group, twin. Each group is matched against the
    new listings on its own. `per_listing` is diff_snapshots'."""
    cols = ["item", "qty", "unit", "units", "group", "twin"]
    if prev is None or prev.empty or curr is None or curr.empty:
        return pd.DataFrame(columns=cols)
    p = prev[prev["kind"] == "c"]
    c = curr[curr["kind"] == "c"]
    pl = pd.DataFrame.from_dict(per_listing, orient="index", columns=["lo", "hi", "sure"]) if per_listing else \
        pd.DataFrame(columns=["lo", "hi", "sure"], dtype="int64")
    lo = p["id"].map(pl["lo"]).fillna(0).to_numpy()
    hi = p["id"].map(pl["hi"]).fillna(0).to_numpy()
    sure = p["id"].map(pl["sure"]).fillna(0).to_numpy()
    gone = ~p["id"].isin(c["id"]).to_numpy()
    front = p.loc[gone & (lo > 0)].groupby("item")["unit"].max()
    under_front = (p["unit"] <= p["item"].map(front)).to_numpy()   # NaN (no gone_lo) compares False
    group = np.select([gone & (lo > 0), ~gone & (sure > 0), ~gone & (lo == 0) & (hi == 0) & under_front,
                       gone & (lo == 0) & (hi == 0) & p["tl"].isin(["LONG", "VERY_LONG"]).to_numpy()],
                      ["gone_lo", "partial", "survivor", "pulled"], "")
    keep = group != ""
    out = p.loc[keep, ["item", "qty", "unit"]].astype("int64").reset_index(drop=True)
    out["units"] = np.where(group[keep] == "gone_lo", lo[keep], out["qty"]).astype("int64")
    out["group"] = group[keep]
    new = c[~c["id"].isin(p["id"])]
    out["twin"] = False
    for name in ("gone_lo", "partial", "survivor", "pulled"):   # each group read alone, as if it were the one counted
        at = (out["group"] == name).to_numpy()
        if at.any():
            out.loc[at, "twin"] = repost_twins(out.loc[at], new)
    return out[cols]


def repost_report(prev: pd.DataFrame, curr: pd.DataFrame, per_listing: dict, res: pd.DataFrame | None = None) -> dict:
    """The twin mark of a pair (see pair_report): units of sold_lo with a twin, and the share of listings with one
    in each group of `repost_groups`."""
    g = repost_groups(prev, curr, per_listing)
    out = {"repost_units": int(res["repost_units"].sum()) if res is not None and len(res) else 0,
           "twin_rate": {}, "listings": {}}
    for name in ("gone_lo", "partial", "survivor", "pulled"):
        x = g[g["group"] == name]
        out["listings"][name] = int(len(x))
        out["twin_rate"][name] = round(float(x["twin"].mean()), 3) if len(x) else None
    return out


def pair_report(prev: pd.DataFrame, curr: pd.DataFrame, gap_hours: float = 1.0, top: int = 10) -> dict:
    """What a sales estimate rests on, from two raw snapshots in a row (the two kept each market day).

    Per pair: the units counted as sold for sure (taken from a listing still there), the rest of sold_lo (whole
    listings gone from the bottom), and how much of that rest left in big pieces. A whole listing that vanishes and
    whose exact quantity comes back in the same hour as the item's only new listing of that size, at another
    price, looks like a cancel and repost: those are the "reprice suspects", the estimate's most likely overcount.
    Nothing here knows the truth (the API never reports a sale); it shows how much of the number is beyond doubt.

    `reposts` (research/AGENDA.md, S2): the units of sold_lo whose whole listing has a twin among the new listings
    (`repost_twins`), and how often the same mark sits on listings whose fate is known or bounded: partly bought in
    the hour (certain sales), untouched at the front of the book (neither sold nor pulled), and pulled from behind
    the walk with long time left (cancelled). The mark separates reposts from sales only if it is clearly more
    common on the whole listings counted as sold than on the certain sales."""
    detail: list = []
    per_listing: dict = {}
    res = diff_snapshots(prev, curr, gap_hours, detail, per_listing=per_listing).per_item
    out = {"gap_hours": round(float(gap_hours), 2), "items": int(len(res)),
           "sold_sure": int(res["sold_sure"].sum()) if len(res) else 0,
           "sold_chain": int(res["sold_chain"].sum()) if len(res) else 0,
           "sold_lo": int(res["sold_lo"].sum()) if len(res) else 0,
           "sold_hi": int(res["sold_hi"].sum()) if len(res) else 0}
    out["sure_share"] = round(out["sold_sure"] / out["sold_lo"], 3) if out["sold_lo"] else None
    out["reposts"] = repost_report(prev, curr, per_listing, res)
    d = pd.DataFrame(detail, columns=["item", "qty", "unit", "tl", "how"])
    gone = d[d["how"] == "gone"]
    new = curr[~curr["id"].isin(prev["id"])] if len(curr) and len(prev) else curr.iloc[0:0]
    # one vanished listing and one new listing of the same item with the same quantity (2 or more), at another price
    suspects = gone.iloc[0:0]
    if len(gone) and len(new):
        g1 = gone.groupby(["item", "qty"]).size()
        n1 = new.groupby(["item", "qty"]).size()
        once = g1[g1 == 1].index.intersection(n1[n1 == 1].index)
        if len(once):
            cand = gone.set_index(["item", "qty"]).loc[once].reset_index()
            # the price of the one new listing of each such size. Looked up in a dict: the new listings as a whole
            # repeat (item, quantity) pairs, and .loc on such an index returns a Series, not a number (the first
            # real pair, Nov 29, stopped here)
            nw = new[["item", "qty", "unit"]].astype("int64").set_index(["item", "qty"])["unit"]
            unit_of = nw[nw.index.isin(once)].to_dict()
            cand = cand[[unit_of[(int(i), int(q))] != int(u) for i, q, u in zip(cand["item"], cand["qty"], cand["unit"])]]
            suspects = cand[cand["qty"] >= 2]
    buckets = []
    for lo, hi in SIZE_BUCKETS:
        g = gone[(gone["qty"] >= lo) & (gone["qty"] <= hi)]
        s = suspects[(suspects["qty"] >= lo) & (suspects["qty"] <= hi)]
        buckets.append({"from": lo, "to": None if hi >= 10**12 else hi, "listings": int(len(g)), "units": int(g["qty"].sum()),
                        "reprice_suspects": int(len(s)), "suspect_units": int(s["qty"].sum())})
    out["gone_whole"] = {"listings": int(len(gone)), "units": int(gone["qty"].sum()), "by_size": buckets,
                         "reprice_suspect_units": int(suspects["qty"].sum())}
    if len(res):
        r = res.assign(unsure=res["sold_lo"] - res["sold_sure"]).sort_values("unsure", ascending=False).head(top)
        out["most_unsure"] = [{"item": int(i), "sold_sure": int(x.sold_sure), "sold_lo": int(x.sold_lo), "sold_hi": int(x.sold_hi)}
                              for i, x in r.iterrows() if x.unsure > 0]
    return out


def slim(df: pd.DataFrame) -> pd.DataFrame:
    """The minimal columns kept between runs for diffing (cached, not committed)."""
    return df[["id", "item", "qty", "unit", "tl", "kind"]].copy()


# --------------------------------------------------------------------------- the merchant floor
def merchant_flips(df: pd.DataFrame, vendor: dict[int, int], margin: float = 0.05, min_each: int = 2,
                   suspect_share: float = 0.5) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Listings priced under what a merchant pays for the item: buy them on the AH and sell them to any vendor.

    Returns (flips, suspect). Per item: units and listings under the vendor price (less a margin), the cheapest,
    the vendor price and the profit on all of them. When more than `suspect_share` of the item's listed units sit
    under the "vendor price", the price is probably stale (Forever changes vendor prices; a real gap gets bought
    out within the hour), so the item goes to `suspect` for the addon to check, not to `flips`."""
    cols = ["units", "listings", "cheapest", "vendor", "profit", "share"]
    if df is None or df.empty or not vendor:
        return pd.DataFrame(columns=cols), pd.DataFrame(columns=cols)
    v = df["item"].map(vendor)
    d = df[v.notna()].assign(vendor=v[v.notna()].astype("float64"))
    if d.empty:
        return pd.DataFrame(columns=cols), pd.DataFrame(columns=cols)
    under = (d["unit"] <= d["vendor"] * (1 - margin)) & (d["vendor"] - d["unit"] >= min_each)
    f = d[under]
    if f.empty:
        return pd.DataFrame(columns=cols), pd.DataFrame(columns=cols)
    f = f.assign(gain=(f["vendor"] - f["unit"]) * f["qty"])
    g = f.groupby("item").agg(units=("qty", "sum"), listings=("id", "size"), cheapest=("unit", "min"),
                              vendor=("vendor", "first"), profit=("gain", "sum"))
    g["share"] = g["units"] / d.groupby("item")["qty"].sum().reindex(g.index)
    bad = g["share"] > suspect_share
    return g[~bad].sort_values("profit", ascending=False), g[bad].sort_values("profit", ascending=False)
