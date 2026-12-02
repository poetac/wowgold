"""Friends' auction house sightings (Goblin Scout snapshots): read, check, merge, attribute.

The Blizzard API gives one snapshot of each house an hour. Goblin Scout (addon/WowGoldScout) remembers what a player
saw at the auction house between those snapshots: browsing, searches and Auctionator's Full Scan, each with the
second it was seen. Its file (WowGoldScout.lua, its own SavedVariables, so it holds nothing else) reaches us two
ways, neither of which hands anyone the owner's GitHub token (docs/FRIENDS.md):
  * the owner's Mac sync uploads his own to `sync/<alias>/WowGoldScout.lua` (contributor `owner`);
  * a friend's uploader posts theirs to a Discord webhook made for that friend; Nixxle reads the scans channel and
    knows the friend by the webhook's id (`config/contributors.yaml`), never by a name.

On the data branch (docs/DATA.md):
  contrib/obs/<house>/<YYYY-MM>/<YYYY-MM-DD>.csv   ts, item, min, qty, n, kind, who   (one file per market day)
  state/contrib.json                                files already read (sha), and per contributor what they sent
Raw sightings follow the same rolling 30 days as the hourly rows. What is computed from them is the research's.

Overlap: two friends at the same house in the same minute, or a file sent twice, give the same rows. A row is the
same when (ts, item, kind, who) match, so a file sent twice adds nothing; rows from different friends are all kept
(attribution) and `view()` merges them per time bucket: the lowest price anyone saw, the largest quantity, and how
many contributors saw it. `agreement()` measures each contributor against the hourly API snapshots, so a broken or
made-up upload shows up as a contributor whose prices don't match the house.
"""

from __future__ import annotations

import csv
import hashlib
import io
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

from .luaparse import LuaParseError, parse_savedvariables

OBS_COLUMNS = ["ts", "item", "min", "qty", "n", "kind", "who"]
KINDS = ("full", "browse", "commodity", "item")
STATE = "state/contrib.json"

# Forever has no realms: the "realm" the game names is the ruleset. Each ruleset has an Alliance, a Horde and a
# Blackwater (neutral) house (config/settings.yaml lists the ids). Overridable in config/contributors.yaml.
DEFAULT_HOUSES = {
    "PvP": {"Alliance": 110, "Horde": 113, "neutral": 116},
    "Normal": {"Alliance": 111, "Horde": 114, "neutral": 117},
    "Hardcore": {"Alliance": 112, "Horde": 115, "neutral": 118},
    "RP": {"Alliance": 119, "Horde": 120, "neutral": 121},
    "RP-PvP": {"Alliance": 123, "Horde": 124, "neutral": 125},
}
# where the neutral (Blackwater) auctioneers stand: a sighting made there is the neutral house's, whatever the faction
DEFAULT_NEUTRAL_ZONES = ("Booty Bay", "Gadgetzan", "Everlook")

# what a file may hold before it is refused (Goblin Scout keeps 400 snapshots, 12 of them Full Scans)
MAX_FILE_BYTES = 12 * 2**20
MAX_SNAPSHOTS = 1000
MAX_ROWS_SNAPSHOT = 20000     # a real Full Scan is about 6,000 items
MAX_ROWS_DAY = 100_000        # rows one contributor may add to one house's market day (a dozen Full Scans is ~70k)
MAX_DAY_FILE = 40 * 2**20     # a day file stops growing here (GitHub refuses a file over 100 MB: the push would wedge)
MAX_PRICE = 10**10           # 1,000,000 gold in copper: anything above is a typo or a parked listing's noise
MAX_QTY = 10**7
FUTURE_SLACK = timedelta(minutes=15)   # a friend's clock a little ahead
MAX_AGE = timedelta(days=8)            # Goblin Scout keeps 7 days


# ------------------------------------------------------------------------------------------- config
def load_config(paths) -> dict:
    from .config import load_yaml

    raw = load_yaml(Path(paths.config) / "contributors.yaml", {}) or {}
    return raw if isinstance(raw, dict) else {}


def contributors(cfg: dict) -> list[dict]:
    out = []
    for c in cfg.get("contributors") or []:
        if isinstance(c, dict) and c.get("alias"):
            out.append(c)
    return out


def who_for(cfg: dict, *, webhook_id: str | None = None, user_id: str | None = None) -> str | None:
    """The alias of an active contributor known by their webhook (or Discord user id); None for anyone else."""
    for c in contributors(cfg):
        if c.get("active") is False:
            continue
        if webhook_id and str(c.get("webhook") or "") == str(webhook_id):
            return str(c["alias"])
        if user_id and str(c.get("discord_user") or "") == str(user_id):
            return str(c["alias"])
    return None


DEFAULT_RULESET = "Normal"


def ruleset_for(cfg: dict | None, who: str | None) -> str:
    """The ruleset a contributor plays on: their own `ruleset`, else the file's `default_ruleset`, else Normal."""
    cfg = cfg or {}
    for c in contributors(cfg):
        if who and str(c.get("alias")) == str(who) and c.get("ruleset"):
            return str(c["ruleset"])
    return str(cfg.get("default_ruleset") or DEFAULT_RULESET)


def house_for(realm: Any, faction: Any, zone: Any, cfg: dict | None = None, ruleset: str | None = None) -> int | None:
    """The auction house a sighting belongs to. Forever's client names no realm (GetRealmName() is "" on the owner's
    characters, Dec 2026), so an empty realm means the contributor's ruleset."""
    cfg = cfg or {}
    houses = cfg.get("houses") or DEFAULT_HOUSES
    neutral = set(cfg.get("neutral_zones") or DEFAULT_NEUTRAL_ZONES)
    name = str(realm).strip() if realm is not None else ""
    row = houses.get(name or str(ruleset or DEFAULT_RULESET))
    if not isinstance(row, dict):
        return None
    side = "neutral" if str(zone or "") in neutral else str(faction or "")
    h = row.get(side)
    return int(h) if isinstance(h, int) else None


# ------------------------------------------------------------------------------------------ reading
def _num(v: Any) -> int | None:
    try:
        x = float(v)
    except (TypeError, ValueError, OverflowError):
        return None
    if x != x or not -(2**53) <= x <= 2**53:     # NaN, infinities and numbers no real field holds
        return None
    return int(x)


def parse_file(text: str) -> dict:
    """The WowGoldScoutDB table of a Goblin Scout file ({} when it has none). Raises ValueError on a broken file."""
    try:
        sv = parse_savedvariables(text)
    except (LuaParseError, RecursionError) as exc:
        raise ValueError(f"not a Goblin Scout file ({type(exc).__name__})") from exc
    db = sv.get("WowGoldScoutDB")
    return db if isinstance(db, dict) else {}


def _as_list(v: Any) -> list:
    if isinstance(v, list):
        return v
    if isinstance(v, dict):  # a Lua array with a hole parses as a dict of numbers
        return [v[k] for k in sorted(k for k in v if isinstance(k, (int, float)))]
    return []


def snapshots(db: dict, who: str, now: datetime, cfg: dict | None = None) -> tuple[list[dict], dict]:
    """Checked rows from a Goblin Scout table, and what was refused (reason -> count)."""
    rows: list[dict] = []
    refused: dict[str, int] = {}

    def no(reason: str, n: int = 1) -> None:
        refused[reason] = refused.get(reason, 0) + n

    obs = _as_list(db.get("obs"))
    if len(obs) > MAX_SNAPSHOTS:
        no("too many snapshots", len(obs) - MAX_SNAPSHOTS)
        obs = obs[-MAX_SNAPSHOTS:]
    lo, hi = now - MAX_AGE, now + FUTURE_SLACK
    lo_t, hi_t = lo.timestamp(), hi.timestamp()
    ruleset = ruleset_for(cfg, who)
    mine = {h for h in ((cfg or {}).get("houses") or DEFAULT_HOUSES).get(ruleset, {}).values() if isinstance(h, int)}
    for o in obs:
        if not isinstance(o, dict):
            no("not a snapshot")
            continue
        t = _num(o.get("t"))
        kind = str(o.get("k") or "")
        if t is None or kind not in KINDS:
            no("not a snapshot")
            continue
        if not lo_t <= t <= hi_t:      # compared as numbers first: a huge t can't reach fromtimestamp
            no("too old" if t < lo_t else "in the future")
            continue
        when = datetime.fromtimestamp(t, timezone.utc)
        house = house_for(o.get("r"), o.get("f"), o.get("z"), cfg, ruleset)
        if house is None:
            no("unknown house")       # a fixed reason: the file's own text never becomes a key in the public state
            continue
        if house not in mine:         # a contributor counts on the houses of their own ruleset only
            no("another ruleset's house")
            continue
        d = o.get("d")
        if not isinstance(d, str):
            no("not a snapshot")
            continue
        parts = d.split(";") if d else []
        if len(parts) > MAX_ROWS_SNAPSHOT:
            no("snapshot too large")
            continue
        ts = when.strftime("%Y-%m-%dT%H:%M:%SZ")
        for p in parts:
            f = p.split(":")
            if len(f) != 4:
                no("bad row")
                continue
            item, price, qty, n = (_num(x) for x in f)
            if item is None or not 0 < item < 10**7 or price is None or not 0 < price <= MAX_PRICE \
                    or qty is None or not 0 <= qty <= MAX_QTY or n is None or not 0 <= n <= MAX_QTY:
                no("bad row")
                continue
            rows.append({"house": house, "ts": ts, "item": item, "min": price, "qty": qty, "n": n, "kind": kind,
                         "who": who})
    return rows, refused


# ------------------------------------------------------------------------------------------ storing
def market_day(ts: str, boundary_hour: int = 10) -> str:
    t = datetime.strptime(ts, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)
    return (t - timedelta(hours=boundary_hour)).strftime("%Y-%m-%d")


def obs_path(root: Path, house: int, day: str) -> Path:
    return Path(root) / "contrib" / "obs" / str(house) / day[:7] / f"{day}.csv"


def _read_rows(p: Path) -> list[dict]:
    if not p.exists():
        return []
    with p.open(newline="", encoding="utf-8") as fh:
        return [r for r in csv.DictReader(fh) if r.get("ts")]


def _key(r: dict) -> tuple:
    return (str(r["ts"]), int(r["item"]), str(r["kind"]), str(r["who"]))


def store_rows(store, rows: list[dict], boundary_hour: int = 10, refused: dict | None = None) -> int:
    """Append rows not already stored (same ts, item, kind and contributor), within each contributor's quota for a
    house's market day (MAX_ROWS_DAY) and the day file's size cap. Returns rows added; what the quotas turned away
    is counted in `refused`."""
    refused = refused if refused is not None else {}
    groups: dict[tuple[int, str], list[dict]] = {}
    for r in rows:
        groups.setdefault((r["house"], market_day(r["ts"], boundary_hour)), []).append(r)
    added = 0
    for (house, day), rs in sorted(groups.items()):
        p = obs_path(store.root, house, day)
        if p.exists() and p.stat().st_size > MAX_DAY_FILE:
            refused["day file full"] = refused.get("day file full", 0) + len(rs)
            continue
        old = _read_rows(p)
        have = {_key(r) for r in old}
        per: dict[str, int] = {}
        for r in old:
            per[str(r.get("who"))] = per.get(str(r.get("who")), 0) + 1
        new = []
        for r in sorted(rs, key=lambda r: (r["ts"], r["item"], r["kind"], r["who"])):
            k = _key(r)
            if k in have:
                continue
            if per.get(r["who"], 0) >= MAX_ROWS_DAY:
                refused["over the day's quota"] = refused.get("over the day's quota", 0) + 1
                continue
            have.add(k)
            per[r["who"]] = per.get(r["who"], 0) + 1
            new.append(r)
        if not new:
            continue
        p.parent.mkdir(parents=True, exist_ok=True)
        fresh = not p.exists()
        with p.open("a", newline="", encoding="utf-8") as fh:
            w = csv.DictWriter(fh, fieldnames=OBS_COLUMNS, extrasaction="ignore")
            if fresh:
                w.writeheader()
            w.writerows(new)
        added += len(new)
    return added


def ingest_text(store, text: str, who: str, *, now: datetime | None = None, cfg: dict | None = None,
                source: str = "upload", boundary_hour: int = 10) -> dict:
    """Read one Goblin Scout file sent by `who`: store its sightings, queue its bug reports. Idempotent: the same
    file (by its sha) is read once, and the same row is never stored twice."""
    from . import bugs

    now = now or datetime.now(timezone.utc)
    rep: dict[str, Any] = {"who": who, "rows": 0, "added": 0, "bugs": 0, "refused": {}}
    raw = text.encode("utf-8", "replace")
    if len(raw) > MAX_FILE_BYTES:
        rep["error"] = "file too large"
        _note(store, who, rep, now)
        return rep
    sha = hashlib.sha256(raw).hexdigest()
    state = store.read_json(STATE, {}) or {}
    seen = state.setdefault("files", {})
    if sha in seen:
        rep["duplicate"] = True
        return rep
    try:
        db = parse_file(text)
    except ValueError as exc:
        rep["error"] = str(exc)
        _note(store, who, rep, now)
        return rep
    rows, refused = snapshots(db, who, now, cfg)
    rep["rows"], rep["refused"] = len(rows), refused
    rep["added"] = store_rows(store, rows, boundary_hour, refused)
    rep["snapshots"] = len({(r["ts"], r["kind"]) for r in rows})
    if rows:
        rep["latest"] = max(r["ts"] for r in rows)       # the newest moment the file saw the house
    rep["bugs"] = bugs.add(store, _as_list(db.get("bugs")), who=who, source=source, now=now)
    state = store.read_json(STATE, {}) or {}
    files = state.setdefault("files", {})
    files[sha] = now.strftime("%Y-%m-%dT%H:%MZ")
    # forget shas after 10 days (Goblin Scout drops what is older than 7, so an old file can't come back whole)
    cutoff = (now - timedelta(days=10)).strftime("%Y-%m-%dT%H:%MZ")
    state["files"] = {k: v for k, v in files.items() if v >= cutoff}
    store.write_json(STATE, state)
    _note(store, who, rep, now)
    return rep


def _note(store, who: str, rep: dict, now: datetime) -> None:
    state = store.read_json(STATE, {}) or {}
    w = state.setdefault("who", {}).setdefault(who, {"files": 0, "rows": 0, "snapshots": 0, "refused": {}})
    w["files"] = int(w.get("files", 0)) + 1
    w["rows"] = int(w.get("rows", 0)) + int(rep.get("added", 0))
    w["snapshots"] = int(w.get("snapshots", 0)) + int(rep.get("snapshots", 0))
    w["last"] = now.strftime("%Y-%m-%dT%H:%MZ")
    ref = w.setdefault("refused", {})
    for k, v in (rep.get("refused") or {}).items():
        ref[k] = int(ref.get(k, 0)) + int(v)
    if rep.get("error"):
        w["last_error"] = str(rep["error"])[:200]
    store.write_json(STATE, state)


def ingest_synced(store, cfg: dict | None = None, now: datetime | None = None, boundary_hour: int = 10) -> dict:
    """The owner's own Goblin Scout files, uploaded by the Mac sync next to WowGold.lua."""
    rep: dict[str, Any] = {"files": 0, "added": 0, "bugs": 0, "errors": []}
    from .store import sync_root

    d = sync_root(store)
    for f in sorted(d.glob("*/WowGoldScout.lua")) if d.exists() else []:
        r = ingest_text(store, f.read_text(encoding="utf-8", errors="replace"), "owner", now=now, cfg=cfg,
                        source="sync", boundary_hour=boundary_hour)
        if r.get("duplicate"):
            continue
        rep["files"] += 1
        rep["added"] += r.get("added", 0)
        rep["bugs"] += r.get("bugs", 0)
        if r.get("error"):
            rep["errors"].append(f"{f.parent.name}: {r['error']}")
    return rep


def prune(store, today: str, keep_days: int = 30) -> int:
    """Raw sightings follow the hourly rows' rolling window. Returns files removed."""
    cutoff = (datetime.strptime(today, "%Y-%m-%d") - timedelta(days=keep_days)).strftime("%Y-%m-%d")
    n = 0
    d = Path(store.root) / "contrib" / "obs"
    for p in sorted(d.glob("*/*/*.csv")) if d.exists() else []:
        if p.stem < cutoff:
            p.unlink()
            n += 1
    for sub in sorted(d.glob("*/*"), reverse=True) if d.exists() else []:
        if sub.is_dir() and not any(sub.iterdir()):
            sub.rmdir()
    return n


# ------------------------------------------------------------------------------------------ reading back
def load(store, house: int, days: list[str]):
    import pandas as pd

    frames = [pd.DataFrame(_read_rows(obs_path(store.root, house, d))) for d in days]
    frames = [f for f in frames if not f.empty]
    if not frames:
        return pd.DataFrame(columns=OBS_COLUMNS)
    df = pd.concat(frames, ignore_index=True)
    for c in ("item", "min", "qty", "n"):
        df[c] = pd.to_numeric(df[c], errors="coerce")
    df = df.dropna(subset=["item", "min"])
    df["item"] = df["item"].astype(int)
    df["ts"] = pd.to_datetime(df["ts"], utc=True)
    return df


def view(df, bucket_minutes: int = 15):
    """Sightings merged across contributors: one row per item per time bucket, with the lowest price anyone saw,
    the largest quantity, the sightings and how many contributors they came from."""
    import pandas as pd

    if df is None or df.empty:
        return pd.DataFrame(columns=["bucket", "item", "min", "qty", "sightings", "contributors", "kinds"])
    d = df.copy()
    d["bucket"] = d["ts"].dt.floor(f"{int(bucket_minutes)}min")
    g = d.groupby(["bucket", "item"])
    out = g.agg(min=("min", "min"), qty=("qty", "max"), sightings=("min", "size"), contributors=("who", "nunique"))
    out["kinds"] = g["kind"].agg(lambda s: ",".join(sorted(set(s))))
    return out.reset_index()


def agreement(df, hourly, window_minutes: int = 30):
    """Each contributor against the API: for every sighting within `window_minutes` of an hourly snapshot of the
    same item, the ratio of the friend's lowest price to the snapshot's. A contributor whose median ratio is far
    from 1 (or whose spread is wide) is sending something other than what the house showed."""
    import pandas as pd

    cols = ["who", "matched", "median_ratio", "within_5pct"]
    if df is None or df.empty or hourly is None or hourly.empty:
        return pd.DataFrame(columns=cols)
    h = hourly[["ts", "item", "min"]].copy()
    h["ts"] = pd.to_datetime(h["ts"], utc=True)
    h = h.dropna().sort_values("ts")
    s = df[["ts", "item", "min", "who"]].sort_values("ts")
    m = pd.merge_asof(s, h.rename(columns={"min": "api_min", "ts": "api_ts"}), left_on="ts", right_on="api_ts",
                      by="item", direction="nearest", tolerance=pd.Timedelta(minutes=window_minutes))
    m = m.dropna(subset=["api_min"])
    m = m[m["api_min"] > 0]
    if m.empty:
        return pd.DataFrame(columns=cols)
    m["ratio"] = m["min"] / m["api_min"]
    out = m.groupby("who").agg(matched=("ratio", "size"), median_ratio=("ratio", "median"),
                               within_5pct=("ratio", lambda r: float(((r - 1).abs() <= 0.05).mean())))
    return out.reset_index()


def summary(store, days: int = 7, now: datetime | None = None) -> dict:
    """Who sent what lately: per contributor the files, rows and last upload; per house the sightings a day."""
    now = now or datetime.now(timezone.utc)
    state = store.read_json(STATE, {}) or {}
    out: dict[str, Any] = {"contributors": state.get("who") or {}, "houses": {}}
    d = Path(store.root) / "contrib" / "obs"
    since = (now - timedelta(days=days)).strftime("%Y-%m-%d")
    for p in sorted(d.glob("*/*/*.csv")) if d.exists() else []:
        if p.stem < since:
            continue
        rows = _read_rows(p)
        h = out["houses"].setdefault(p.parent.parent.name, {})
        h[p.stem] = {"rows": len(rows), "contributors": len({r["who"] for r in rows}),
                     "full_scans": len({(r["ts"], r["who"]) for r in rows if r["kind"] == "full"})}
    return out


def sightings_by_who(store, days: int = 7, now: datetime | None = None) -> dict[str, int]:
    """Sightings stored per contributor over the last `days` market days (every house): what each friend added."""
    now = now or datetime.now(timezone.utc)
    since = (now - timedelta(days=days)).strftime("%Y-%m-%d")
    out: dict[str, int] = {}
    d = Path(store.root) / "contrib" / "obs"
    for p in sorted(d.glob("*/*/*.csv")) if d.exists() else []:
        if p.stem < since:
            continue
        for r in _read_rows(p):
            w = str(r.get("who") or "")
            if w:
                out[w] = out.get(w, 0) + 1
    return out


def to_text(rep: dict) -> str:
    buf = io.StringIO()
    who = rep.get("contributors") or {}
    buf.write(f"{len(who)} contributor(s)\n")
    for k, w in sorted(who.items()):
        ref = sum((w.get("refused") or {}).values())
        buf.write(f"  {k}: {w.get('files', 0)} files, {w.get('rows', 0)} rows, last {w.get('last', '?')}"
                  f"{f', {ref} refused' if ref else ''}{', error: ' + w['last_error'] if w.get('last_error') else ''}\n")
    for house, days in sorted((rep.get("houses") or {}).items()):
        buf.write(f"house {house}\n")
        for day, s in sorted(days.items()):
            buf.write(f"  {day}: {s['rows']} rows from {s['contributors']} contributor(s), {s['full_scans']} Full Scans\n")
    return buf.getvalue()
