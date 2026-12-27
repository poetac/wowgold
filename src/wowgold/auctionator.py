"""Use Auctionator instead of rebuilding it.

Auctionator (installed in the owner's client) already scans the auction house and keeps a per-item daily price
history in its SavedVariables. We import it as a backfill source (history from launch, before our collector ran)
and import its posting history into the ledger. In game, the WowGold addon pushes the plan into an Auctionator
shopping list through Auctionator's public API (see addon/WowGold/WowGold.lua).

File: WTF/Account/<account>/SavedVariables/Auctionator.lua
  AUCTIONATOR_PRICE_DATABASE = { __dbversion = 8, ["PvE Horde"] = <CBOR bytes as a Lua string>, ... }
    decoded: { "<itemID>" | "gr:<itemID>:<n>" : { m = latest min, h = {day: highest min that day},
               l = {day: lowest min that day, only when different}, a = {day: quantity available} } }
    "gr:<itemID>:<n>" is one random suffix of a gear piece: <n> is an index of the suffix name (older files spell
    the name, "gr:15935:of the Sorcerer"), not an item level. Measured Dec 25, 2026 from his own posts matched to
    his mail: 4 = of the Owl, 6 = of the Whale, 11 = of the Wolf, 16 = of Stamina, 17 = of Strength, 38 = of the
    Defender; the other 45 seen are not named yet (research/gaps-2026-12-25/gear.md). A suffix piece is also kept
    under its plain "<itemID>" key, all suffixes together: its price is the cheapest suffix on 93.5% of item-days
    and its quantity is the piece's total. We fold every key into the base item, and since Dec 26, 2026 (owner's
    yes, Dec 25) also keep one row a suffix a day (`suffix_rows`, `backfill/.../suffix/<day>.csv`) and the list of
    suffix bases (`static/suffix_items.json`).
    day = days since 2020-01-01 (Auctionator's epoch), e.g. 2522 = 2026-11-27. Prices in copper.
  AUCTIONATOR_POSTING_HISTORY = { ["<itemID>" | "gr:<itemID>:<suffix>"] = { {price=, quantity=, time=epoch}, ... } }
"Normal" ruleset shows up as realm "PvE" in Forever, so Horde Normal is "PvE Horde".

Auctionator keeps only PRICE_HISTORY_DAYS (default 21) days and prunes the rest, so anything we don't import within
three weeks is gone. Its "min" is the single cheapest listing, which sits a little below our "mkt" (the cheapest 15%
of units); once both sources cover the same days, `as_daily` rescales the backfill per item to our level.
"""

from __future__ import annotations

import os
import struct
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

import numpy as np
import pandas as pd

from .luaparse import parse_savedvariables
from .store import DAILY_COLUMNS, Store

EPOCH = date(2020, 1, 1)
DEFAULT_REALM_KEY = "PvE Horde"


def day_to_date(day: int | str) -> date:
    return EPOCH + timedelta(days=int(day))


# --------------------------------------------------------------------------------------- CBOR
def decode_cbor(b: bytes, i: int = 0):
    """Minimal CBOR decoder (RFC 8949 subset used by WoW's C_EncodingUtil.SerializeCBOR)."""
    ib = b[i]
    mt, ai = ib >> 5, ib & 0x1F
    i += 1
    if mt == 7:
        if ai == 20:
            return False, i
        if ai == 21:
            return True, i
        if ai in (22, 23):
            return None, i
        if ai == 25:
            return struct.unpack(">e", b[i:i + 2])[0], i + 2
        if ai == 26:
            return struct.unpack(">f", b[i:i + 4])[0], i + 4
        if ai == 27:
            return struct.unpack(">d", b[i:i + 8])[0], i + 8
        raise ValueError(f"CBOR simple value {ai} at {i}")
    if ai < 24:
        val = ai
    elif ai == 24:
        val, i = b[i], i + 1
    elif ai == 25:
        val, i = struct.unpack(">H", b[i:i + 2])[0], i + 2
    elif ai == 26:
        val, i = struct.unpack(">I", b[i:i + 4])[0], i + 4
    elif ai == 27:
        val, i = struct.unpack(">Q", b[i:i + 8])[0], i + 8
    else:
        raise ValueError(f"indefinite-length CBOR not supported (at {i})")
    if mt == 0:
        return val, i
    if mt == 1:
        return -1 - val, i
    if mt == 2:
        return b[i:i + val].decode("latin-1"), i + val
    if mt == 3:
        return b[i:i + val].decode("utf-8", "replace"), i + val
    if mt == 4:
        out = []
        for _ in range(val):
            x, i = decode_cbor(b, i)
            out.append(x)
        return out, i
    if mt == 5:
        out = {}
        for _ in range(val):
            k, i = decode_cbor(b, i)
            v, i = decode_cbor(b, i)
            out[k] = v
        return out, i
    if mt == 6:
        return decode_cbor(b, i)
    raise ValueError(f"CBOR major type {mt}")


# ------------------------------------------------------------------------------------ reading
def read_sections(path: Path | str, names: tuple[str, ...] = ("AUCTIONATOR_SAVEDVARS", "AUCTIONATOR_PRICE_DATABASE",
                                                             "AUCTIONATOR_POSTING_HISTORY")) -> dict:
    txt = Path(path).read_text(encoding="latin-1")
    out = {}
    for name in names:
        s = txt.find(name + " = ")
        if s < 0:
            continue
        e = txt.find("\nAUCTIONATOR_", s + len(name))
        out.update(parse_savedvariables(txt[s:e if e > 0 else len(txt)]))
    return out


def price_db(sections: dict, realm_key: str = DEFAULT_REALM_KEY) -> dict:
    dbs = sections.get("AUCTIONATOR_PRICE_DATABASE")
    raw = dbs.get(realm_key) if isinstance(dbs, dict) else None
    if raw is None:
        return {}
    if isinstance(raw, dict) and raw.get("serialized") is True:
        # Auctionator since late Nov 2026 splits a realm's CBOR into chunks of ~10,000 items:
        # {"serialized" = true, "<cbor>", "<cbor>", ...} (the strings are the table's array part, keys 1..n). This
        # was read as a plain table of six strings, so every upload from Nov 28 to Dec 15 imported no prices at all
        # and said nothing (backfill/ stopped at Nov 27).
        out: dict = {}
        for k in sorted(k for k in raw if isinstance(k, int)):
            obj = _decode_chunk(raw[k], realm_key)
            if isinstance(obj, dict):
                out.update(obj)
        return out
    if isinstance(raw, dict):  # older Auctionator versions store plain tables
        return raw
    obj = _decode_chunk(raw, realm_key)
    return obj if isinstance(obj, dict) else {}


def _decode_chunk(raw, realm_key: str):
    if not isinstance(raw, str):
        raise ValueError(f"Auctionator's price database for {realm_key!r} is a {type(raw).__name__}, not CBOR text")
    try:
        obj, _ = decode_cbor(raw.encode("latin-1"))
    except (IndexError, struct.error, RecursionError, UnicodeError) as exc:
        # bytes cut short (a file uploaded while the game wrote it): one error the caller can name, not an IndexError
        raise ValueError(f"Auctionator's price database for {realm_key!r} is cut short or garbled ({type(exc).__name__})") from exc
    return obj


def realm_keys(sections: dict) -> list[str]:
    dbs = sections.get("AUCTIONATOR_PRICE_DATABASE")
    return [k for k in dbs if not str(k).startswith("__")] if isinstance(dbs, dict) else []


def daily_rows(db: dict) -> pd.DataFrame:
    """One row per item per Auctionator day: min_low, min_high (highest observed min), qty, last (latest min).

    A gear piece with random suffixes has a plain key and one key a suffix: the cheapest price of all of them
    wins, and the quantity is the plain key's when the day has one (it already holds every suffix; adding the
    suffix keys to it counted each unit twice until Dec 26), else the suffix keys' sum."""
    acc: dict[tuple[int, int], list] = {}   # (item, day) -> [low, high, qty, last, qty is a plain key's]
    for key, v in db.items():
        if not isinstance(v, dict):
            continue
        item = item_id_from_key(key)
        if item is None:
            continue  # pets etc.
        plain = not str(key).startswith("gr:")
        h = v.get("h") or {}
        if not isinstance(h, dict):
            continue
        low = v.get("l") if isinstance(v.get("l"), dict) else {}
        avail = v.get("a") if isinstance(v.get("a"), dict) else {}
        # a day that isn't a number or a price that isn't one (a garbled entry) drops that day, not the whole file
        days = {d: _day(d) for d in h}
        last_day = max((d for d in days.values() if d is not None), default=None)
        for key_d, hi in h.items():
            d = days[key_d]
            hi = _price(hi)
            if d is None or hi is None:
                continue
            lo = _price(low.get(str(d), low.get(d, hi)))
            lo = hi if lo is None else lo
            q = _price(avail.get(str(d), avail.get(d, 0))) or 0
            k = (item, d)
            cur = acc.get(k)
            last = _price(v.get("m")) if d == last_day else None
            if cur is None:
                acc[k] = [lo, hi, q, last, plain]
            else:  # several keys of one item (gear suffixes): cheapest wins
                cur[0] = min(cur[0], lo)
                cur[1] = min(cur[1], hi)
                if plain:            # the plain key holds the piece's total: it replaces what the suffixes added
                    cur[2], cur[4] = q, True
                elif not cur[4]:     # suffix keys add up only while no plain key gave the total
                    cur[2] += q
                if last is not None:
                    cur[3] = last if cur[3] is None else min(cur[3], last)
    if not acc:
        return pd.DataFrame(columns=["day", "item", "min_low", "min_high", "qty", "last"])
    rows = [(day_to_date(d).isoformat(), item, int(v[0]), int(v[1]), int(v[2]), v[3]) for (item, d), v in acc.items()]
    df = pd.DataFrame(rows, columns=["day", "item", "min_low", "min_high", "qty", "last"])
    return df.sort_values(["day", "item"]).reset_index(drop=True)


def _day(d) -> int | None:
    """An Auctionator day number (days since 2020-01-01), or None for anything that isn't a plausible one."""
    try:
        n = int(float(d))
    except (TypeError, ValueError, OverflowError):
        return None
    return n if 0 < n < 40_000 else None


def _price(v) -> int | None:
    """Copper or a quantity: a finite number of 0 or more, or None."""
    if isinstance(v, bool) or not isinstance(v, (int, float)) or not np.isfinite(v) or v < 0:
        return None
    return int(v)


def item_id_from_key(key) -> int | None:
    key = str(key)
    if key.isdigit():
        return int(key)
    if key.startswith("gr:"):
        try:
            return int(key.split(":")[1])
        except (IndexError, ValueError):
            return None
    return None


# Auctionator's suffix numbers and the names they stand for: measured from his own posts; the rest unknown.
# Each pair is one of his posts (AUCTIONATOR_POSTING_HISTORY, keyed "gr:<item>:<n>") matched to the name on the
# mail of the same auction, Dec 25, 2026; 30 from an older key of the same item that spells the name
# (research/gaps-2026-12-25/gear.md row 6). 52 numbers were seen that day: the other 45 print as "suffix <n>".
SUFFIX_NAMES: dict[int, str] = {
    4: "of the Owl",
    6: "of the Whale",
    11: "of the Wolf",
    16: "of Stamina",
    17: "of Strength",
    30: "of the Sorcerer",
    38: "of the Defender",
}
SUFFIX_COLUMNS = ["day", "item", "suffix", "min_low", "min_high", "qty"]
SUFFIX_ITEMS_FILE = "static/suffix_items.json"   # the item ids seen with a random suffix (gearsearch reads it)


def suffix_from_key(key) -> tuple[int, str] | None:
    """("gr:864:38") -> (864, "38"); an older key that spells the name gives (15935, "of the Sorcerer"). None for
    a plain key, a pet or a key without a suffix part."""
    parts = str(key).split(":", 2)
    if len(parts) != 3 or parts[0] != "gr" or not parts[2].strip():
        return None
    try:
        return int(parts[1]), parts[2].strip()
    except ValueError:
        return None


def suffix_label(suffix) -> str:
    """A suffix as text: its name when the number is one of the measured ones ("of the Owl"), a spelled key as it
    is, else "suffix 12"."""
    s = str(suffix).strip()
    if s.isdigit():
        return SUFFIX_NAMES.get(int(s), f"suffix {int(s)}")
    return s


def suffix_values(text) -> set[str]:
    """What `--suffix` names, as the values of the suffix column that fit: a number ("12"), or a known name in any
    case, with or without "of the" ("of the Owl", "owl"). A number with a known name also fits the older keys that
    spell it, and a name fits its number. Raises ValueError for a name that is not one of the measured ones."""
    t = str(text).strip()
    if t.isdigit():
        n = int(t)
        return {str(n)} | ({SUFFIX_NAMES[n]} if n in SUFFIX_NAMES else set())

    def bare(x: str) -> str:
        x = x.lower().strip()
        for lead in ("of the ", "of "):
            if x.startswith(lead):
                return x[len(lead):]
        return x

    hit = {n: name for n, name in SUFFIX_NAMES.items() if bare(name) == bare(t)}
    if not hit:
        known = ", ".join(f"{n} = {name}" for n, name in sorted(SUFFIX_NAMES.items()))
        raise ValueError(f"suffix {text!r}: a number, or one of the names measured so far ({known}); the other "
                         "numbers have no name yet")
    return {str(n) for n in hit} | set(hit.values())


def suffix_rows(db: dict) -> pd.DataFrame:
    """One row per random suffix of a gear piece per Auctionator day: day, item, suffix, min_low, min_high, qty.

    `suffix` is the key's third part as text: Auctionator's number of the suffix name ("38"), or the name itself in
    older keys. Plain keys are left out (daily_rows has them); the day rules are daily_rows' own."""
    rows = []
    for key, v in db.items():
        ks = suffix_from_key(key)
        if ks is None or not isinstance(v, dict):
            continue
        h = v.get("h") or {}
        if not isinstance(h, dict):
            continue
        low = v.get("l") if isinstance(v.get("l"), dict) else {}
        avail = v.get("a") if isinstance(v.get("a"), dict) else {}
        for key_d, hi in h.items():
            d, hi = _day(key_d), _price(hi)
            if d is None or hi is None:
                continue
            lo = _price(low.get(str(d), low.get(d, hi)))
            lo = hi if lo is None else lo
            q = _price(avail.get(str(d), avail.get(d, 0))) or 0
            rows.append((day_to_date(d).isoformat(), ks[0], ks[1], min(lo, hi), hi, q))
    df = pd.DataFrame(rows, columns=SUFFIX_COLUMNS)
    if df.empty:
        return df
    # two spellings of one key (a number as text and as a number) are one suffix: cheapest price, most units
    df = df.groupby(["day", "item", "suffix"], as_index=False).agg(min_low=("min_low", "min"), min_high=("min_high", "min"),
                                                                 qty=("qty", "max"))
    return df.sort_values(["day", "item", "suffix"]).reset_index(drop=True)


def posting_events(sections: dict) -> list[dict]:
    out = []
    hist = sections.get("AUCTIONATOR_POSTING_HISTORY")
    for key, posts in (hist.items() if isinstance(hist, dict) else []):
        item = item_id_from_key(key)
        if item is None:
            continue
        if isinstance(posts, dict):
            posts = list(posts.values())
        if not isinstance(posts, list):
            continue
        for p in posts:
            if not isinstance(p, dict):
                continue
            t = _price(p.get("time"))
            if not t:                    # a post without a readable time can't be placed in the log
                continue
            out.append({"t": t, "c": "auctionator", "e": "post", "item": item,
                        "qty": _price(p.get("quantity")) or 1, "unit": _price(p.get("price")) or 0, "source": "auctionator"})
    return sorted(out, key=lambda e: e["t"])


def drop_logged_by_addon(store: Store, events: list[dict], window_s: int = 180) -> list[dict]:
    """Our addon logs posts too (from its hooks); keep an Auctionator post only if the addon didn't log the same one."""
    if not events:
        return events
    months = {datetime.fromtimestamp(e["t"], tz=timezone.utc).strftime("%Y-%m") for e in events}
    ours = []
    for m in months:
        for r in store.read_jsonl(f"ledger/events/{m}.jsonl"):
            if isinstance(r, dict) and r.get("e") == "post" and r.get("source") != "auctionator":
                try:
                    ours.append((int(r.get("item") or 0), int(r.get("qty") or 0), int(r.get("unit") or 0),
                                 int(float(r.get("t") or 0))))
                except (TypeError, ValueError, OverflowError):
                    continue             # a row it can't compare is no reason to keep Auctionator's posts out
    if not ours:
        return events
    keep = []
    for e in events:
        dup = any(i == e["item"] and q == e["qty"] and abs(u - e["unit"]) <= 1 and abs(t - e["t"]) <= window_s
                  for i, q, u, t in ours)
        if not dup:
            keep.append(e)
    return keep


# ------------------------------------------------------------------------------------ storage
def backfill_dir(store: Store, realm_key: str = DEFAULT_REALM_KEY) -> Path:
    return store.root / "backfill" / "auctionator" / realm_key.lower().replace(" ", "-")


def suffix_dir(store: Store, realm_key: str = DEFAULT_REALM_KEY) -> Path:
    return backfill_dir(store, realm_key) / "suffix"


def _write_suffix_days(store: Store, rows: pd.DataFrame, realm_key: str, recent: str) -> int:
    """`suffix/<day>.csv` beside the day files, by the same rule: a closed day only gains the (item, suffix) pairs
    it lacks, today and yesterday are replaced pair by pair; each file whole or not at all. Returns files written."""
    if rows.empty:
        return 0
    out_dir = suffix_dir(store, realm_key)
    out_dir.mkdir(parents=True, exist_ok=True)
    written = 0
    for day, g in rows.groupby("day"):
        p = out_dir / f"{day}.csv"
        g = g.drop(columns=["day"])
        old = _read_suffix_day(p)
        if old is not None and not old.empty:
            mine = pd.MultiIndex.from_frame(g[["item", "suffix"]])
            theirs = pd.MultiIndex.from_frame(old[["item", "suffix"]])
            if day < recent:
                g = g[~mine.isin(theirs)]
                if g.empty:
                    continue
                g = pd.concat([old, g], ignore_index=True)
            else:
                g = pd.concat([old[~theirs.isin(mine)], g], ignore_index=True)
        tmp = p.with_name(p.name + ".tmp")
        g.sort_values(["item", "suffix"]).to_csv(tmp, index=False, encoding="utf-8")
        os.replace(tmp, p)
        written += 1
    return written


def _read_suffix_day(p: Path) -> pd.DataFrame | None:
    """A suffix day file (item, suffix, min_low, min_high, qty) with usable rows, or None (missing or torn)."""
    if not p.exists():
        return None
    try:
        old = pd.read_csv(p, dtype={"suffix": str}, encoding="utf-8")
    except (pd.errors.EmptyDataError, pd.errors.ParserError, UnicodeDecodeError):
        return None
    if not {"item", "suffix", "min_low", "min_high"} <= set(old.columns):
        return None
    for c in ("item", "min_low", "min_high", "qty"):
        old[c] = pd.to_numeric(old[c], errors="coerce") if c in old else 0
    old = old[old["item"].notna() & old["suffix"].notna() & old["min_low"].notna() & old["min_high"].notna()]
    old = old.assign(qty=old["qty"].fillna(0)).astype({"item": int, "min_low": int, "min_high": int, "qty": int})
    return old[["item", "suffix", "min_low", "min_high", "qty"]]


def load_suffixes(store: Store, realm_key: str = DEFAULT_REALM_KEY, last: int | None = None) -> pd.DataFrame:
    """The per-suffix rows of his scans: day, item, suffix, min_low, min_high, qty (the newest `last` scan days
    when given). Empty when nothing was written yet (the files start with the first import after Dec 26, 2026,
    which also writes the days Auctionator still held, about three weeks back)."""
    d = suffix_dir(store, realm_key)
    files = sorted(d.glob("*.csv")) if d.exists() else []
    frames = []
    for p in (files[-last:] if last else files):
        f = _read_suffix_day(p)
        if f is None or f.empty:
            continue
        f.insert(0, "day", p.stem)
        frames.append(f)
    return pd.concat(frames, ignore_index=True) if frames else pd.DataFrame(columns=SUFFIX_COLUMNS)


def import_file(store: Store, path: Path | str, realm_key: str = DEFAULT_REALM_KEY, today: date | None = None) -> dict:
    """Write one CSV per Auctionator day (closed days are written once; today's is refreshed) and import posts.
    Gear with random suffixes also gets `suffix/<day>.csv` (one row a suffix) and `static/suffix_items.json` (the
    bases), by the same day rule; the per-base day files are as they were."""
    from .ledger import _merge_events  # local import: ledger imports store

    sections = read_sections(path)
    realms = realm_keys(sections)
    db = price_db(sections, realm_key)
    rows = daily_rows(db)
    out_dir = backfill_dir(store, realm_key)
    out_dir.mkdir(parents=True, exist_ok=True)
    today = today or datetime.now(timezone.utc).date()
    recent = (today - timedelta(days=1)).isoformat()
    written = 0
    for day, g in rows.groupby("day"):
        p = out_dir / f"{day}.csv"
        g = g.drop(columns=["day"])
        old = _read_day(p)
        if old is not None:
            if day < recent:
                # a closed day only gains items another account saw; existing rows stay as they are
                g = g[~g["item"].isin(old["item"])]
                if g.empty:
                    continue
                g = pd.concat([old, g], ignore_index=True)
            else:
                # today and yesterday are still filling in: this file's rows replace its items
                g = pd.concat([old[~old["item"].isin(g["item"])], g], ignore_index=True)
        # written whole or not at all: a run stopped mid-write left a torn file that load_backfill read as rows
        # with no item, and every later run's history step stopped on it
        tmp = p.with_name(p.name + ".tmp")
        g.sort_values("item").to_csv(tmp, index=False)
        os.replace(tmp, p)
        written += 1
    sfx = suffix_rows(db)
    sfx_written = _write_suffix_days(store, sfx, realm_key, recent)
    if not sfx.empty:
        # the bases only ever grow: a piece seen once with a suffix is a suffix piece
        had = store.read_json(SUFFIX_ITEMS_FILE, None)
        had = {int(i) for i in had if isinstance(i, int) and not isinstance(i, bool)} if isinstance(had, list) else set()
        bases = had | {int(i) for i in sfx["item"].unique()}
        if bases != had:
            store.write_json(SUFFIX_ITEMS_FILE, sorted(bases), indent=None)
    n_posts = _merge_events(store, drop_logged_by_addon(store, posting_events(sections)), "auctionator")
    sv = sections.get("AUCTIONATOR_SAVEDVARS")
    last_scan = _price(sv.get("TimeOfLastBrowseScan")) if isinstance(sv, dict) else None
    st = store.read_json("state/auctionator.json", {}) or {}
    if last_scan and last_scan > int(st.get("last_scan") or 0):
        st["last_scan"] = last_scan
    if not rows.empty:
        st["last_day"] = str(rows["day"].max())
    store.write_json("state/auctionator.json", st)
    out = {"realms": realms, "items": int(rows["item"].nunique()) if not rows.empty else 0,
           "days": int(rows["day"].nunique()) if not rows.empty else 0, "files_written": written, "new_posts": n_posts,
           "suffix_rows": int(len(sfx)), "suffix_items": int(sfx["item"].nunique()) if not sfx.empty else 0,
           "suffix_files_written": sfx_written}
    if realm_key in realms and rows.empty and db:
        # a database this file has but no day of prices read from it: a format this reader doesn't know (the chunked
        # one went unnoticed for 17 days)
        out["warning"] = (f"{len(db)} entries for {realm_key!r} but no daily prices read from them: Auctionator's "
                          "format may have changed (auctionator.price_db)")
    if realms and realm_key not in realms:
        # Auctionator names its realm from the game; a new name (Forever's realm reads "" at times, and a ruleset
        # rename would do the same) means this file holds no prices for us: say so instead of importing nothing
        out["warning"] = f"no prices for {realm_key!r} in this file (it has {', '.join(map(str, realms[:5]))})"
    return out


def _read_day(p: Path) -> pd.DataFrame | None:
    """A backfill day file with its item and price columns usable, or None when there is none to keep (missing, or
    torn: the import writes the day again from the file)."""
    if not p.exists():
        return None
    try:
        old = pd.read_csv(p)
    except (pd.errors.EmptyDataError, pd.errors.ParserError, UnicodeDecodeError):
        return None
    if not {"item", "min_low", "min_high"} <= set(old.columns):
        return None
    for c in ("item", "min_low", "min_high", "qty"):
        old[c] = pd.to_numeric(old[c], errors="coerce") if c in old else 0
    # a torn last line reads as a row with no price: as_daily would turn it into numbers, so it is left out
    old = old[old["item"].notna() & old["min_low"].notna() & old["min_high"].notna()]
    return old.assign(qty=old["qty"].fillna(0)).astype({"item": int, "min_low": int, "min_high": int, "qty": int})


def load_backfill(store: Store, realm_key: str = DEFAULT_REALM_KEY) -> pd.DataFrame:
    d = backfill_dir(store, realm_key)
    if not d.exists():
        return pd.DataFrame(columns=["day", "item", "min_low", "min_high", "qty", "last"])
    frames = []
    for p in sorted(d.glob("*.csv")):
        f = _read_day(p)
        if f is None or f.empty:
            continue
        f.insert(0, "day", p.stem)
        frames.append(f)
    return pd.concat(frames, ignore_index=True) if frames else pd.DataFrame(columns=["day", "item", "min_low", "min_high", "qty", "last"])


def as_daily(backfill: pd.DataFrame, ours: pd.DataFrame | None = None) -> pd.DataFrame:
    """Backfill rows in the daily rollup schema (sales unknown = -1), minus the days our collector already has.

    The day's level is the midpoint of Auctionator's lowest and highest minimum. Where our own rollups overlap,
    each item's backfill is rescaled by the median ratio of our mkt_avg to that midpoint (clipped to 0.8-1.5)."""
    if backfill is None or backfill.empty:
        return pd.DataFrame(columns=DAILY_COLUMNS)
    b = backfill.copy()
    b["item"] = b["item"].astype(int)
    b["day"] = b["day"].astype(str)
    b["mid"] = (b["min_low"].astype(float) + b["min_high"].astype(float)) / 2
    # Days where only a sliver of the usual quantity was seen are partial looks (a quick search after a buyout,
    # a scan cut short): their minimum says little about the market, so they are dropped.
    qmed = b.groupby("item")["qty"].transform("median")
    b = b[~((qmed >= 8) & (b["qty"] < 0.25 * qmed))]
    scale = pd.Series(dtype="float64")
    if ours is not None and not ours.empty:
        o = ours[["day", "item", "mkt_avg"]].copy()
        o["day"] = o["day"].astype(str)
        o["item"] = o["item"].astype(int)
        both = b.merge(o, on=["day", "item"], how="inner")
        both = both[(both["mid"] > 0) & (both["mkt_avg"] > 0)]
        if not both.empty:
            scale = (both["mkt_avg"] / both["mid"]).groupby(both["item"]).median().clip(0.8, 1.5)
        have = set(zip(o["day"], o["item"]))
        b = b[[(d, i) not in have for d, i in zip(b["day"], b["item"])]]
        if b.empty:
            return pd.DataFrame(columns=DAILY_COLUMNS)
    k = b["item"].map(scale).fillna(1.0)
    last = b["last"].astype(float).fillna(b["mid"]) if "last" in b else b["mid"]
    out = pd.DataFrame({
        "day": b["day"], "item": b["item"], "obs": 1, "min_low": (b["min_low"] * k).round(),
        "mkt_avg": (b["mid"] * k).round(), "mkt_last": (last * k).round(), "p50_avg": np.nan,
        "qty_avg": b["qty"], "qty_max": b["qty"], "n_avg": np.nan, "sold_lo": -1, "sold_hi": -1, "new_qty": -1,
        # a scan day's lowest buyouts range over [min_low, min_high]: their midpoint stands in for the median
        "min_med": (b["mid"] * k).round(), "d25_avg": np.nan, "hours_covered": 0.0, "sold_sure": -1,
    })
    return out.reindex(columns=DAILY_COLUMNS).reset_index(drop=True)


def scan_outliers(d: pd.DataFrame, k: float = 3.0, floor: float = 0.35) -> pd.Series:
    """True for scan days whose price sits far above the item's neighbouring days (log distance over a centered
    5-day median above k robust deviations and above `floor`): a scan that caught only a few expensive listings.
    Only upward: a scan can miss the cheap listings, but a cheap price it saw was really there. The latest day is
    never flagged (nothing after it to compare with), so alerts still see today."""
    if d.empty:
        return pd.Series(dtype=bool)
    s = d.sort_values(["item", "day"])
    lp = np.log(s["mkt_avg"].astype(float).clip(lower=1))
    med = lp.groupby(s["item"]).transform(lambda x: x.rolling(5, center=True, min_periods=3).median())
    dev = lp - med
    mad = dev.abs().groupby(s["item"]).transform("median") * 1.4826
    flag = (dev > np.maximum(k * mad, floor)) & (s["day"] < s.groupby("item")["day"].transform("max"))
    return flag.reindex(d.index).fillna(False).astype(bool)


SALES_MIN_HOURS = 12.0   # a market day's count enters only with this many measured hours: under 12 is a partial day
                         # (docs/DATA.md: the Mac slept), and scaling a few hours to 24 reads the hour of day, not the day
SALES_TOP_DAY_X = 2.0    # one market day counts at most this many times the item's next-best day (3 days or more)
JOKE_PRICE_X = 10.0      # a typical price over this many times the week's lowest daily low is a joke listing left
                         # after a sweep (9,999,999,999c), not a price: the line store.daily_from_archive draws per hour
SALES_COLUMNS = ["sold_day_lo", "sold_day_hi", "sold_days", "sold_hours"]


def daily_sales(daily: pd.DataFrame | None, last_day, lookback_days: int = 7, min_hours: float = SALES_MIN_HOURS,
                top_x: float | None = SALES_TOP_DAY_X) -> pd.DataFrame:
    """Units sold a day per item, measured, from the daily rows of the API era. Since Nov 27, 2026 every item on the
    house has a row per market day it was listed or sold (store.daily_from_archive: the hourly sales estimate summed
    over the day's measured hours), where the hourly view (analytics.market_view) only knows the tracked items. The two
    are one count: on house 114, Nov 28 to Dec 4, the daily row equals the tracked rows' sum on every item and day the
    good was in every snapshot (6,218 of 6,218), and is larger only by the sales of an hour that sold the good out,
    which the tracked rows have no row for.

    The figure is the hourly view's: the sales of the lookback's market days over their measured hours, times 24.
      - a day with under `min_hours` measured hours is left out, and so is every row without a count (an Auctionator
        scan day says -1 and 0 hours: unknown, never 0);
      - a measured day without a row for the item is a day it was neither listed nor sold: 0, from the item's first
        measured day on (a good first listed two days ago has two days behind it, not seven);
      - one day cannot carry the week: with three days or more behind the figure, the item's best day counts at most
        `top_x` times its next-best day (None: no cut). A wall that leaves the front of the book in one day (bought
        out, or cancelled: both count as sold) would otherwise lift a good for a week (Wool Bandage on house 114:
        3,445 on Dec 4, 283 on its next-best day; 680 a day averaged, 250 cut). A good that sold on one day of three
        or more reads 0: on the day after, about two in three of those sold nothing. On the goods the hourly view
        follows, the cut changes nearly nothing: against the view's own figure for the same seven market days the
        median ratio is 1.000 with it and without (research/studies/2026-12-06-sales-of-every-item.md).

    Returns sold_day_lo, sold_day_hi (the same figure of the days' upper counts, never under sold_day_lo), sold_days
    (measured days behind the figure) and sold_hours (their measured hours), indexed by item. An item without a
    measured row in the lookback is absent: its sales stay unknown."""
    days = sales_days(daily, last_day, lookback_days, min_hours)
    if days is None:
        return pd.DataFrame(columns=SALES_COLUMNS, dtype="float64")
    lo, hi, hours = days
    res = pd.DataFrame(index=lo.index)
    res["sold_day_lo"] = capped_rate(lo.to_numpy(), hours.to_numpy(), top_x)
    res["sold_day_hi"] = np.maximum(capped_rate(hi.to_numpy(), hours.to_numpy(), top_x), res["sold_day_lo"])
    res["sold_days"] = lo.notna().sum(axis=1).astype(float)
    res["sold_hours"] = hours.sum(axis=1)
    return res[SALES_COLUMNS]


def sales_days(daily: pd.DataFrame | None, last_day, lookback_days: int = 7, min_hours: float = SALES_MIN_HOURS
               ) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame] | None:
    """The market days behind daily_sales, item by day: the low and the high count of each measured day scaled to 24
    hours (NaN on a day before the item's first count, 0 on a later day without a row), and the day's measured hours
    (0 where the day is not counted). None when the lookback has no measured day."""
    if daily is None or daily.empty or not {"day", "item", "sold_lo", "hours_covered"} <= set(daily.columns):
        return None
    lo = pd.to_numeric(daily["sold_lo"], errors="coerce")
    hi = pd.to_numeric(daily["sold_hi"], errors="coerce") if "sold_hi" in daily else lo
    d = pd.DataFrame({"day": pd.to_datetime(daily["day"]), "item": pd.to_numeric(daily["item"], errors="coerce"),
                      "lo": lo, "hi": hi.where(hi >= lo, lo), "hours": pd.to_numeric(daily["hours_covered"], errors="coerce")})
    d = d[(d["lo"] >= 0) & (d["hours"] > 0) & d["item"].notna()]
    if d.empty:
        return None
    d["item"] = d["item"].astype("int64")
    first = d.groupby("item")["day"].min()          # the item's first day with a count: no row before it
    last_day = pd.Timestamp(last_day)
    w = d[(d["day"] > last_day - pd.Timedelta(days=lookback_days)) & (d["day"] <= last_day) & (d["hours"] >= min_hours)]
    if w.empty:
        return None
    w = w.drop_duplicates(["item", "day"], keep="last")
    day_hours = w.groupby("day")["hours"].max().sort_index()         # the house's measured hours, day by day
    items = pd.Index(np.sort(w["item"].unique()), name="item")
    counted = first.reindex(items).to_numpy()[:, None] <= day_hours.index.to_numpy()[None, :]
    hours = pd.DataFrame(np.where(counted, day_hours.to_numpy()[None, :], 0.0), index=items, columns=day_hours.index)
    rates = []
    for col in ("lo", "hi"):
        per_day = (w[col] * 24.0 / w["hours"]).groupby([w["item"], w["day"]]).sum().unstack("day")
        rates.append(per_day.reindex(index=items, columns=day_hours.index).fillna(0.0).where(counted))
    return rates[0], rates[1], hours


def capped_rate(rate: np.ndarray, hours: np.ndarray, top_x: float | None = SALES_TOP_DAY_X, min_days: int = 3) -> np.ndarray:
    """Per row (an item): the hours-weighted mean of its days' rates a day (NaN: a day not counted), with its best day
    cut to `top_x` times its next-best day when `min_days` or more days are counted (top_x None: never cut). Uncut,
    it is the sales over the measured hours times 24, as analytics.market_view has it."""
    rate = np.asarray(rate, dtype=float)
    hours = np.asarray(hours, dtype=float)
    if rate.size == 0:
        return np.zeros(len(rate))
    n = np.sum(~np.isnan(rate), axis=1)
    order = np.argsort(np.where(np.isnan(rate), -np.inf, rate), axis=1, kind="stable")
    rows = np.arange(len(rate))
    best = np.nan_to_num(rate[rows, order[:, -1]])
    second = np.nan_to_num(rate[rows, order[:, -2]]) if rate.shape[1] >= 2 else np.zeros(len(rate))
    cut = best if top_x is None else np.where(n >= min_days, np.minimum(best, top_x * second), best)
    r = np.nan_to_num(rate)
    r[rows, order[:, -1]] = cut
    total = hours.sum(axis=1)
    with np.errstate(invalid="ignore", divide="ignore"):
        return np.where(total > 0, (r * hours).sum(axis=1) / total, np.nan)


def daily_view(daily: pd.DataFrame, now: datetime, lookback_days: int = 7) -> pd.DataFrame:
    """A market view from daily rows only: what describes an item the house does not follow hour by hour, or not for
    a day yet. Its sales a day are measured where the item has daily rows of the API era in the lookback
    (daily_sales; `sold_from` reads "daily", as analytics.market_view's read "hourly") and unknown (NaN) where it has
    only Auctionator scan days: the tools then fall back to "30% of what is listed sells a day" and say the figure is
    estimated. Until Dec 6, 2026 every count here was unknown, so that guess stood for some 6,400 goods a day."""
    if daily is None or daily.empty:
        return pd.DataFrame()
    d = daily.copy()
    d["day"] = pd.to_datetime(d["day"])
    for c in ("mkt_avg", "mkt_last", "qty_avg", "min_low"):
        d[c] = pd.to_numeric(d[c], errors="coerce")
    d["item"] = d["item"].astype(int)
    d = d[d["day"] <= pd.Timestamp(now.date())]
    if d.empty:
        return pd.DataFrame()
    last_day = d["day"].max()
    full = d
    d = d[~scan_outliers(d)]  # one-off partial scans would stretch the 7-day range and the volatility
    win = d[d["day"] > last_day - pd.Timedelta(days=lookback_days)]
    g = win.groupby("item")
    q = g["mkt_avg"].quantile([0.10, 0.15, 0.25, 0.50, 0.75, 0.90]).unstack()
    q.columns = ["b10", "b15", "b25", "b50", "b75", "b90"]
    # the newest day that has a price: a day's close also writes a row for an item whose last listing sold at the
    # day's first snapshot (a sale and no observation), and that row says nothing about what it costs
    priced = full[full["mkt_last"].notna() & (full["mkt_last"] > 0)]
    latest = priced.sort_values("day").groupby("item").tail(1).set_index("item")
    latest = latest[latest["day"] >= last_day - pd.Timedelta(days=2)]  # stale items drop out
    v = pd.DataFrame(index=latest.index)
    v["min"] = latest["mkt_last"].astype(float)
    v["mkt"] = latest["mkt_last"].astype(float)
    v["qty"] = latest["qty_avg"].astype(float)
    v["n"] = np.nan
    for c in ("p10", "p25", "p50", "d5", "d10", "d25", "cost10"):
        v[c] = np.nan
    v["ts"] = last_day
    v = v.join(q, how="left")
    v["min_b15"] = v["b15"]
    v["min_b25"] = v["b25"]
    v["min_b50"] = v["b50"]
    v["qty_med"] = g["qty_avg"].median()
    v["hours"] = g["day"].nunique() * 24
    v["snap_hours"] = 0.0      # real hourly snapshots: none (pipeline fills them in where the API has the item)
    v["span_days"] = g["day"].nunique()
    sales = daily_sales(full, last_day, lookback_days)
    for c in SALES_COLUMNS:
        v[c] = pd.to_numeric(sales[c], errors="coerce").reindex(v.index)
    v["sold_from"] = np.where(v["sold_day_lo"].notna(), "daily", None)
    v["new_day"] = np.nan

    def ago(n: int, slack: int = 3) -> pd.Series:
        # the latest kept scan at least n days back (scans skip days, and dropped spikes leave gaps)
        sub = d[(d["day"] <= last_day - pd.Timedelta(days=n)) & (d["day"] >= last_day - pd.Timedelta(days=n + slack))]
        return sub.sort_values("day").groupby("item")["mkt_avg"].last() if not sub.empty else pd.Series(dtype="float64")

    v["mkt_24h"] = ago(1)
    v["mkt_7d"] = ago(7)
    def robust_vol(g: pd.DataFrame) -> float:
        # per-day log change, scaled for gaps between scanned days; MAD so one odd day can't dominate
        g = g.sort_values("day")
        lp = np.log(g["mkt_avg"].clip(lower=1).to_numpy(dtype=float))
        gaps = np.diff(g["day"].to_numpy()).astype("timedelta64[D]").astype(float)
        if len(lp) < 3:
            return np.nan
        r = np.diff(lp) / np.sqrt(np.clip(gaps, 1, None))
        return float(1.4826 * np.median(np.abs(r - np.median(r))))

    v["vol_daily"] = d.groupby("item")[["day", "mkt_avg"]].apply(robust_vol)
    v["chg_24h"] = v["mkt"] / v["mkt_24h"].where(v["mkt_24h"] > 0) - 1   # no price then (blank or 0): no change
    v["chg_7d"] = v["mkt"] / v["mkt_7d"].where(v["mkt_7d"] > 0) - 1
    v["sold_day"] = (v["sold_day_lo"] + v["sold_day_hi"]) / 2
    # gold traded a day, as the hourly view has it: the sales at the window's median price, or at the latest price
    # when that is lower. Neither may be a joke listing: a swept book can leave one 9,999,999,999c listing as a day's
    # last price, and on an item with a day or two of rows the median is no guard (house 117, Nov 29: a pair of
    # boots at 9g a day earlier, 10,000,000g for most of that day). The price is capped at JOKE_PRICE_X times the
    # lowest of the window's daily lows (each the median of that day's lowest listings): one honest day is enough.
    steady = v["b50"].where(v["b50"] > 0, v["mkt"])
    price = np.minimum(steady, v["mkt"])
    if "min_med" in win:
        low = pd.to_numeric(win["min_med"], errors="coerce")
        week_low = low.where(low > 0).groupby(win["item"]).min().reindex(v.index)
        price = price.where(~(price > JOKE_PRICE_X * week_low), JOKE_PRICE_X * week_low)
    v["turnover_day"] = (v["sold_day_lo"].fillna(0) * price).fillna(0.0)
    width = (v["b90"] - v["b10"]).replace(0, np.nan)
    v["band_pos"] = ((v["mkt"] - v["b10"]) / width).clip(-1, 2)
    v["data_quality"] = "backfill"
    return v
