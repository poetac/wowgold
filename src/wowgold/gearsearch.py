"""`wowgold gear-search`: gear and weapons listed on the auction house, by slot, type, level and name.

The hourly snapshots follow the tracked list (about 1,440 goods, 280 of them gear); a question like "leather for a
level 38 rogue" is about the other 4,700 pieces listed on a day (measured Dec 18-24, 2026: 4,940-4,990 pieces of gear
among the 7,620-7,680 items of a market day on house 114). They are already collected: `daily/<house>/<YYYY-MM>.csv` holds every
item of every market day (its lowest and median lowest buyout, units, snapshots seen), and the owner's Auctionator
scans (`backfill/auctionator/`) hold every item of each day he scanned, the day in progress included. This module
joins those rows to the item table (class, subclass, slot, required level, quality) and answers from them. It reads
only; it fetches nothing and writes nothing.

What it cannot say, and says so in its output:
- **Random suffixes.** A row is keyed by the base item, as Blizzard's auction API and our files are: the price of
  "Bandit Boots" is the cheapest of every "of the Monkey", "of the Whale", ... listed. `suffix` marks the items
  seen with one in Auctionator's database when that list is given (`suffix_items`); for those the price is a floor,
  the wanted suffix is found in the game (Auctionator's search shows each one).
- **Stats.** The item table carries no stats (no Agility, no healing): the list is by slot, type and level, and the
  stats are read from the tooltip.
- **A scan's units.** `backfill/` adds Auctionator's plain key to its suffix keys, so a suffix piece's units from a
  scan read about twice what is listed (Dec 24, 2026: 2.2 times our own count on 1,618 such pieces, 0.9 on the rest).
- **Now.** A daily row is written when its market day closes (10:00 UTC), a scan row when he last scanned: every line
  carries its day, and listings change every hour.
"""

from __future__ import annotations

from typing import Any, Iterable

import pandas as pd

from .money import fmt

CHEAP = 0.80        # today at or under this share of the usual price: cheap today
DEAR = 1.25         # at or over this share: dear today
USUAL_DAYS = 7      # market days behind the "usual" price (the median of the days' median lowest buyouts)
# item ids seen with a random suffix. Nothing writes this file yet: Auctionator's database keys such a piece
# "gr:<item>:<suffix>" and auctionator.import_file could list the items when it reads them.
SUFFIX_FILE = "static/suffix_items.json"
QUALITIES = ["POOR", "COMMON", "UNCOMMON", "RARE", "EPIC", "LEGENDARY"]

# The item table has three spellings of a slot (API "HEAD", client "INVTYPE_HEAD", the open dataset "Head").
_SLOT = {
    "HEAD": "head", "NECK": "neck", "SHOULDER": "shoulder", "CLOAK": "back", "BACK": "back", "CHEST": "chest",
    "ROBE": "chest", "BODY": "shirt", "SHIRT": "shirt", "TABARD": "tabard", "WRIST": "wrist", "HAND": "hands",
    "HANDS": "hands", "WAIST": "waist", "LEGS": "legs", "FEET": "feet", "FINGER": "finger", "TRINKET": "trinket",
    "WEAPON": "one-hand", "ONE-HAND": "one-hand", "WEAPONMAINHAND": "main-hand", "MAIN HAND": "main-hand",
    "WEAPONOFFHAND": "off-hand", "OFF HAND": "off-hand", "2HWEAPON": "two-hand", "TWOHWEAPON": "two-hand",
    "TWO-HAND": "two-hand", "RANGED": "ranged", "RANGEDRIGHT": "ranged", "THROWN": "ranged", "SHIELD": "shield",
    "HOLDABLE": "held", "HELD IN OFF-HAND": "held", "RELIC": "relic",
}
_ARMOR = {"cloth": "cloth", "leather": "leather", "mail": "mail", "plate": "plate", "shield": "shield",
          "shields": "shield", "miscellaneous": "misc", "idol": "relic", "libram": "relic", "totem": "relic",
          "cosmetic": "cosmetic"}
_WEAPON = {
    "dagger": "dagger", "daggers": "dagger", "sword": "sword", "one-handed swords": "sword",
    "two-handed swords": "sword", "axe": "axe", "one-handed axes": "axe", "two-handed axes": "axe", "mace": "mace",
    "one-handed maces": "mace", "two-handed maces": "mace", "staff": "staff", "staves": "staff",
    "polearm": "polearm", "polearms": "polearm", "fist weapon": "fist", "fist weapons": "fist", "bow": "bow",
    "bows": "bow", "gun": "gun", "guns": "gun", "crossbow": "crossbow", "crossbows": "crossbow",
    "thrown": "thrown", "wand": "wand", "wands": "wand", "fishing pole": "fishing pole",
    "fishing poles": "fishing pole", "miscellaneous": "misc",
}


def slot_of(inv_type: Any) -> str | None:
    s = str(inv_type or "").upper().replace("INVTYPE_", "").strip()
    return _SLOT.get(s)


def classify(row: dict | None) -> dict | None:
    """A row of the item table as a piece of gear: {kind: armor|weapon, type, slot, req, ilvl, quality, name}; None
    for anything that is not worn or wielded (or whose slot the table does not give)."""
    if not isinstance(row, dict) or row.get("missing"):
        return None
    cls = str(row.get("class") or "")
    slot = slot_of(row.get("inv_type"))
    sub = str(row.get("subclass") or "").lower()
    if cls == "Armor":
        typ = _ARMOR.get(sub)
    elif cls == "Weapon":
        typ = _WEAPON.get(sub)
    else:
        return None
    if slot is None or typ is None or not row.get("name"):
        return None
    if typ == "shield":
        slot = "shield"
    return {"kind": cls.lower(), "type": typ, "slot": slot, "req": _int(row.get("req_level")),
            "ilvl": _int(row.get("level")), "quality": str(row.get("quality") or "").upper(), "name": str(row["name"])}


def _int(v: Any) -> int:
    try:
        return int(v)
    except (TypeError, ValueError):
        return 0


def gear_table(meta: dict[int, dict]) -> pd.DataFrame:
    """Every piece of gear the item table knows: item, name, kind, type, slot, req, ilvl, quality."""
    rows = []
    for i, r in meta.items():
        g = classify(r)
        if g:
            rows.append({"item": int(i), **g})
    cols = ["item", "name", "kind", "type", "slot", "req", "ilvl", "quality"]
    return pd.DataFrame(rows, columns=cols)


def latest_rows(daily: pd.DataFrame, scans: pd.DataFrame | None = None, usual_days: int = USUAL_DAYS) -> pd.DataFrame:
    """One row per item: its newest price and where it is from.

    `daily` is the house's daily rows (store.load_daily), `scans` the Auctionator backfill (auctionator.load_backfill)
    or None. An item's price is its row of the newest daily day (`min_med`, the median of the day's lowest buyouts;
    `low` the day's lowest), unless a scan day is newer: then the scan's latest minimum, marked `scan`. `usual` is the
    median `min_med` of the `usual_days` daily days before that row's day, `days` how many of them listed the item,
    `hist` every daily day that ever did."""
    cols = ["item", "day", "src", "price", "low", "units", "obs", "usual", "days", "hist"]
    if daily is None or daily.empty:
        return pd.DataFrame(columns=cols)
    d = daily[["day", "item", "obs", "min_low", "min_med", "mkt_avg", "d25_avg", "qty_avg"]].copy()
    d["day"] = d["day"].astype(str)
    d["price"] = d["min_med"].where(d["min_med"].notna() & (d["min_med"] > 0), d["mkt_avg"])
    d = d[d["price"].notna() & (d["price"] > 0)]
    days = sorted(d["day"].unique())
    if not days:
        return pd.DataFrame(columns=cols)
    last = days[-1]
    window = days[-(usual_days + 1):-1]
    w = d[d["day"].isin(window)].groupby("item")["price"]
    out = d[d["day"] == last].set_index("item")
    out = pd.DataFrame({"day": last, "src": "daily", "price": out["price"], "low": out["min_low"],
                        "units": out["d25_avg"].where(out["d25_avg"].notna(), out["qty_avg"]), "obs": out["obs"]})
    if scans is not None and not scans.empty:
        s = scans.copy()
        s["day"] = s["day"].astype(str)
        newer = sorted(x for x in s["day"].unique() if x > last)
        if newer:
            sd = s[s["day"] == newer[-1]].drop_duplicates("item").set_index("item")
            p = sd["last"].where(sd["last"].notna() & (sd["last"] > 0), sd["min_low"]).astype(float)
            scan = pd.DataFrame({"day": newer[-1], "src": "scan", "price": p, "low": sd["min_low"].astype(float),
                                 "units": sd["qty"].astype(float), "obs": 0})
            scan = scan[scan["price"] > 0]
            out = pd.concat([scan, out[~out.index.isin(scan.index)]])
            window = days[-usual_days:]
            w = d[d["day"].isin(window)].groupby("item")["price"]
    out["usual"] = w.median().reindex(out.index)
    out["days"] = w.count().reindex(out.index).fillna(0).astype(int)
    out["hist"] = d.groupby("item")["day"].nunique().reindex(out.index).fillna(0).astype(int)
    out.index.name = "item"
    return out.reset_index()[cols]


def search(meta: dict[int, dict], daily: pd.DataFrame, scans: pd.DataFrame | None = None, *,
           slot: Iterable[str] | None = None, type: Iterable[str] | None = None, kind: str | None = None,
           min_level: int = 0, max_level: int = 60, quality: str | None = "UNCOMMON", name: str | None = None,
           max_price: int | None = None, suffix_items: Iterable[int] | None = None, sort: str = "level",
           top: int | None = 40) -> list[dict]:
    """The gear listed on the newest day that fits: required level `min_level`..`max_level`, `quality` or better,
    the slots and types named (None: any), `name` contained in the item's name, at most `max_price` copper.

    Rows carry item, name, kind, type, slot, req, ilvl, quality, day, src, price, low, units, obs, usual, days, hist,
    `vs` (price / usual, None without a usual price), `note` (cheap / dear / "" by CHEAP and DEAR) and `suffix` (True
    when the item is in `suffix_items`: the price is then the cheapest of all its suffixes). Sorted by `sort`:
    "level" (highest required level first, then cheapest), "price" or "discount" (furthest under its usual price)."""
    g = gear_table(meta)
    if g.empty:
        return []
    slots = {s.lower() for s in slot} if slot else None
    types = {t.lower() for t in type} if type else None
    g = g[(g["req"] >= int(min_level)) & (g["req"] <= int(max_level))]
    if kind:
        g = g[g["kind"] == kind.lower()]
    if slots:
        g = g[g["slot"].isin(slots)]
    if types:
        g = g[g["type"].isin(types)]
    if quality:
        q = str(quality).upper()
        if q not in QUALITIES:
            raise ValueError(f"quality {quality!r}: one of {', '.join(x.lower() for x in QUALITIES)}")
        g = g[g["quality"].isin(QUALITIES[QUALITIES.index(q):])]
    if name:
        g = g[g["name"].str.contains(str(name), case=False, regex=False)]
    rows = g.merge(latest_rows(daily, scans), on="item", how="inner")
    if max_price is not None:
        rows = rows[rows["price"] <= int(max_price)]
    if rows.empty:
        return []
    rows["vs"] = (rows["price"] / rows["usual"]).where(rows["usual"] > 0)
    rows["note"] = ""
    rows.loc[rows["vs"] <= CHEAP, "note"] = "cheap"
    rows.loc[rows["vs"] >= DEAR, "note"] = "dear"
    sfx = {int(i) for i in suffix_items} if suffix_items is not None else set()
    rows["suffix"] = rows["item"].isin(sfx)
    if sort == "price":
        rows = rows.sort_values(["price", "item"])
    elif sort == "discount":
        rows = rows.sort_values(["vs", "price", "item"], na_position="last")
    else:
        rows = rows.sort_values(["req", "price", "item"], ascending=[False, True, True])
    if top:
        rows = rows.head(int(top))
    out = []
    for r in rows.to_dict("records"):
        r["vs"] = None if pd.isna(r["vs"]) else round(float(r["vs"]), 2)
        r["usual"] = None if pd.isna(r["usual"]) else float(r["usual"])
        out.append(r)
    return out


def report(rows: list[dict], house: int = 114, suffix_known: bool = False) -> str:
    """The rows as text. Every line names its day; the footer says what a price here is and is not."""
    if not rows:
        return "No gear listed that fits (the daily file holds every item listed on its newest market day)."
    days = sorted({(r["day"], r["src"]) for r in rows})
    head = ", ".join(f"{d} ({'his Auctionator scan' if s == 'scan' else 'market day, closed 10:00 UTC the day after'})"
                     for d, s in days)
    lines = [f"Gear listed on house {house}: {head}. Listings change every hour: check in the game before buying.",
             f"{'req':>3} {'item':<34} {'slot':<9} {'type':<8} {'q':<4} {'price':>10} {'usual':>10} {'days':>4} "
             f"{'units':>5}  note"]
    for r in rows:
        note = " ".join(x for x in (r["note"], "any suffix" if r.get("suffix") else "",
                                    "scan" if r["src"] == "scan" else "") if x)
        lines.append(f"{r['req']:>3} {r['name'][:34]:<34} {r['slot']:<9} {r['type']:<8} {r['quality'][:4].lower():<4} "
                     f"{fmt(r['price']):>10} {fmt(r['usual']) if r['usual'] else '-':>10} {r['days']:>4} "
                     f"{r['units']:>5.0f}  {note}")
    lines.append("price: the median of the day's lowest buyouts (a scan: his last scan's lowest). usual: the median of "
                 f"the {USUAL_DAYS} market days before; days: how many of them listed it.")
    lines.append("A piece with a random suffix (of the Monkey, of the Whale, ...) is one item here: its price is the "
                 "cheapest of any suffix"
                 + (" ('any suffix' marks them)." if suffix_known else
                    "; the item table does not say which pieces have one.")
                 + " Stats are not in the item table: read the tooltip.")
    return "\n".join(lines)
