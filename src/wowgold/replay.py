"""Replay the coach's Discord callouts over the collected history and score each one in hindsight (owner, Dec 14).

Owner, Dec 13-14: "so far most of the discord notifications haven't been actionable ... I'd be happy with hourly
updates if they were actually valuable." `wowgold replay` answers, for any rule, before it ships: how many messages a
day he would have had, which were right in hindsight, what following each was worth, and what the rules missed.

How a replay runs (`run`):
- **The clock.** One check an hour, at :30 UTC, from `start` to `end`. A check runs only when a snapshot of the
  primary house is under 90 minutes old (MAX_DATA_AGE): nothing ran on the real clock while no heartbeat ran either.
- **What the rules see at a check (`AsOf`)**: the hourly snapshots up to that hour, the daily rows of the market
  days already closed (a market day starts 10:00 UTC and is read once it has ended), his gold and level history up to
  the day before, and his inventory: the synced `ledger/inventory.json` as it stood at that hour (read from the data
  branch's own git history, Dec 12 on) or, before the first synced copy, a stand-in made only of the goods his log
  shows him posting in the next 72 hours (PROXY_HOURS: he held them by then; it has no professions). Nothing later
  than the check is read, except that stand-in, which the report counts apart.
- **The rules** are coach_discord's: `coach_discord.callouts` on `coach.build` of the last closed market day, with
  the check's gold, level, inventory and snapshots. Each state goes out once (its key kept 14 days), at most
  `coach.discord_max_per_check` a check, and the coach card once a local day from `coach.discord_hour`: as `send` does.
- **The score (`score`)**, from the data after the check, as strict as the spike audit (2 of 34 held three hours):
  - `sell_now` (sell this good at this price now): right only if the lowest listing stayed at 98% of the called
    price or more for HOLD_HOURS from the next snapshot, with sales counted on the book meanwhile. Worth: that price
    against the alternative (what his log shows he got for it within 7 days, else the price 7 days on), times his
    units, less the 5% cut.
  - `sell_trend` (sell on every trip, it is falling): right if the good's price is lower 7 days on (3 at least,
    else unscored). Worth: the fall times his units, less the cut.
  - `buy` (buy this good now): right if the price was still there an hour on (the next snapshot at 105% of it or
    less) and no cheaper by 5% in the next 72 hours. Worth: the next 7 days' median less the price paid, times units.
  - `step` (train ranks, buy a profession stage) and `state` (a goal reached, a kit cheap): right if still true 24
    hours on. Worth: a step's `saves` (gold he need not spend), else none: the time it saves is not priced.
  - Noise: wrong, unscorable, or right but worth under NOISE_COPPER (50s, the held-stock floor of the market alerts).
- **Missed (`missed`)**: hindsight, not a rule. Hours when he held a good (synced inventory, or the stand-in) and a
  listing at the lowest price then would have passed the `sell_now` test and paid NOISE_COPPER or more over what he
  got, with no callout on that good in the 6 hours before; and his buys that were 20% or more over a price that stood
  (the `buy` test) in the 72 hours before, for his units. Both read the best hour with hindsight: an upper bound.

Nothing here posts, writes to the data branch, or changes config. `wowgold replay --out FILE` writes the report.
"""

from __future__ import annotations

import json
import subprocess
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Callable
from zoneinfo import ZoneInfo

import pandas as pd

from . import coach, coach_discord, ledger
from .config import Paths, Settings
from .store import Store

C = coach.C
MARKET_DAY_START_H = 10
MAX_DATA_AGE = timedelta(minutes=90)
CHECK_MINUTE = 30
PROXY_HOURS = 72
HOLD_HOURS = 3
HOLD_PRICE = 0.98
BUY_STILL = 1.05
BUY_BETTER = 0.95
BUY_LOOK_H = 72
TREND_DAYS = 7
TREND_MIN_DAYS = 3
STATE_HOURS = 24
NOISE_COPPER = 5_000
CUT = 0.95
KEEP_DAYS = 14
MISSED_QUIET_H = 6
MISSED_BUY_OVER = 0.20
HOURLY_COLS = ["ts", "item", "min", "qty", "sold_lo", "d10"]


def market_day(t: datetime) -> date:
    return (t - timedelta(hours=MARKET_DAY_START_H)).date()


# ------------------------------------------------------------------------------------------------- the history
@dataclass
class History:
    """Everything a replay reads, loaded once."""
    store: Store
    settings: Settings
    paths: Paths
    house: int
    meta: dict
    hourly: pd.DataFrame                       # primary house, HOURLY_COLS, ts as UTC datetimes
    events: list[dict]                         # his own log (purchases, posts, sales), oldest first
    inv_versions: list[tuple[datetime, dict]]  # synced inventory, oldest first
    gold: dict = field(default_factory=dict)
    level: dict = field(default_factory=dict)
    alerts: list[dict] = field(default_factory=list)   # the market alerts that went out (learn/alerts/sent)
    merchant: dict = field(default_factory=dict)       # item -> what a merchant paid him (the addon's vendor log)
    by_item: dict = field(default_factory=dict)
    snaps: list = field(default_factory=list)

    def __post_init__(self):
        h = self.hourly
        self.by_item = {int(i): g.set_index("ts").sort_index() for i, g in h.groupby("item")} if not h.empty else {}
        self.snaps = sorted(h["ts"].unique()) if not h.empty else []

    def last_snap(self, t: datetime) -> datetime | None:
        i = _bisect(self.snaps, t)
        return self.snaps[i - 1] if i else None

    def item_rows(self, item: int, t0: datetime, t1: datetime) -> pd.DataFrame:
        g = self.by_item.get(int(item))
        if g is None:
            return pd.DataFrame(columns=HOURLY_COLS[2:], index=pd.DatetimeIndex([], tz="UTC", name="ts"))
        return g[(g.index >= t0) & (g.index <= t1)]

    def inventory_at(self, t: datetime) -> tuple[dict, str]:
        """(inventory, "synced" | "proxy"): the last synced copy at or before t, else the posted-goods stand-in."""
        best = None
        for at, inv in self.inv_versions:
            if at <= t:
                best = inv
            else:
                break
        if best is not None:
            return best, "synced"
        return self.proxy_inventory(t), "proxy"

    def proxy_inventory(self, t: datetime) -> dict:
        t0, t1 = t.timestamp(), (t + timedelta(hours=PROXY_HOURS)).timestamp()
        items: dict[str, int] = {}
        for e in self.events:
            if e.get("e") == "post" and e.get("item") and t0 < float(e.get("t") or 0) <= t1:
                items[str(int(e["item"]))] = items.get(str(int(e["item"])), 0) + int(e.get("qty") or 0)
        return {"chars": {"proxy": {"name": "proxy", "bags": {"items": items}}}, "proxy": True}


def _bisect(xs: list, t) -> int:
    lo, hi = 0, len(xs)
    while lo < hi:
        mid = (lo + hi) // 2
        if xs[mid] <= t:
            lo = mid + 1
        else:
            hi = mid
    return lo


def _utc(v) -> datetime:
    return pd.Timestamp(v).to_pydatetime().astimezone(timezone.utc)


def git_versions(data_root: Path, rel: str = "ledger/inventory.json", step: timedelta = timedelta(minutes=50)
                 ) -> list[tuple[datetime, dict]]:
    """The data branch's own history of one file, at most one copy per `step` (oldest first); [] outside git."""
    try:
        out = subprocess.run(["git", "-C", str(data_root), "log", "--format=%H %ct", "HEAD", "--", rel],
                             capture_output=True, text=True, timeout=60, check=True).stdout
    except (OSError, subprocess.SubprocessError):
        return []
    commits = [(datetime.fromtimestamp(int(ct), timezone.utc), h) for h, ct in
               (ln.split() for ln in out.splitlines() if ln.strip())]
    commits.sort()
    keep, last = [], None
    for at, h in commits:
        if last is None or at - last >= step or (at, h) == commits[-1]:
            keep.append((at, h))
            last = at
    res = []
    for at, h in keep:
        try:
            txt = subprocess.run(["git", "-C", str(data_root), "show", f"{h}:{rel}"], capture_output=True,
                                 text=True, timeout=60, check=True).stdout
            res.append((at, json.loads(txt)))
        except (OSError, subprocess.SubprocessError, ValueError):
            continue
    return res


def read_events(store: Store) -> list[dict]:
    rows = []
    d = store.root / "ledger" / "events"
    for p in sorted(d.glob("*.jsonl")) if d.is_dir() else []:
        for ln in p.read_text(encoding="utf-8").splitlines():
            try:
                e = json.loads(ln)
            except ValueError:
                continue
            if isinstance(e, dict) and e.get("source") != "auctionator" and e.get("t"):
                rows.append(e)
    return sorted(rows, key=lambda e: float(e["t"]))


def read_merchant(store: Store) -> dict[int, int]:
    """What a merchant pays for each good, as his own client saw it (the addon's vendor log, every synced account)."""
    from . import luaparse
    out: dict[int, int] = {}
    for p in sorted((store.root / "sync").glob("*/WowGold.lua")) if (store.root / "sync").is_dir() else []:
        try:
            db = luaparse.parse_savedvariables(p.read_text(encoding="utf-8", errors="replace")).get("WowGoldDB") or {}
        except Exception:   # an unreadable copy leaves the alerts' vendor claims unchecked, never stops the replay
            continue
        for k, v in (db.get("vendor") or {}).items():
            try:
                out[int(k)] = int((v or {}).get("p"))
            except (TypeError, ValueError, AttributeError):
                continue
    return out


def load(store: Store, settings: Settings, paths: Paths, start: datetime, end: datetime,
         inv_versions: list | None = None) -> History:
    house = settings.primary_house
    days = (end - start).days + 10
    h = store.load_hourly(house, days=days, end=end, columns=[c for c in HOURLY_COLS if c not in ("ts", "item")])
    if not h.empty:
        h = h[(h["ts"] >= pd.Timestamp(start - timedelta(days=8))) & (h["ts"] <= pd.Timestamp(end + timedelta(days=8)))]
    return History(store=store, settings=settings, paths=paths, house=house, meta=store.load_items_meta(),
                   hourly=h.reset_index(drop=True), events=read_events(store),
                   inv_versions=inv_versions if inv_versions is not None else git_versions(store.root),
                   gold=store.read_json("state/gold_history.json", {}) or {},
                   level=store.read_json("state/level_history.json", {}) or {},
                   alerts=[a for a in store.read_monthly("learn/alerts/sent", months=3)
                           if start.isoformat() <= str(a.get("at")) <= end.isoformat()],
                   merchant=read_merchant(store))


# ------------------------------------------------------------------------------------------------- the store as of t
class AsOf:
    """A Store that reads only what was known at `t` (see the module's docstring)."""

    def __init__(self, hist: History, t: datetime, inv: dict):
        self._h, self.t, self._inv = hist, t, inv
        self.closed = (market_day(t) - timedelta(days=1)).isoformat()
        self._daily: dict[int, pd.DataFrame] = {}

    def __getattr__(self, name):
        return getattr(self._h.store, name)

    def read_json(self, rel: str, default: Any = None) -> Any:
        if rel == "ledger/inventory.json":
            return self._inv
        if rel in ("state/gold_history.json", "state/level_history.json"):
            raw = self._h.gold if "gold" in rel else self._h.level
            pts = [p for p in (raw or {}).get("points") or [] if str(p[0])[:10] < market_day(self.t).isoformat()]
            return {**raw, "points": pts}
        return self._h.store.read_json(rel, default)

    def load_daily(self, house: int, months: int = 24) -> pd.DataFrame:
        if house not in self._daily:
            d = self._h.store.load_daily(house, months=months)
            self._daily[house] = d[d["day"] <= self.closed] if not d.empty else d
        return self._daily[house]

    def load_hourly(self, house: int, days: int = 21, items=None, end: datetime | None = None, columns=None):
        end = min(end or self.t, self.t)
        d = self._h.store.load_hourly(house, days=days, items=items, end=end, columns=columns)
        return d[d["ts"] <= pd.Timestamp(end)] if not d.empty else d


# ------------------------------------------------------------------------------------------------- the replay
@dataclass
class Sent:
    at: datetime
    key: str
    title: str
    text: str
    claim: dict
    inv_source: str
    verdict: str = ""
    worth: float | None = None
    why: str = ""


def checks(start: datetime, end: datetime) -> list[datetime]:
    t = start.replace(minute=CHECK_MINUTE, second=0, microsecond=0)
    if t < start:
        t += timedelta(hours=1)
    out = []
    while t <= end:
        out.append(t)
        t += timedelta(hours=1)
    return out


def run(hist: History, start: datetime, end: datetime,
        rules: Callable[[dict, Any, dict, Settings], list[dict]] | None = None,
        progress: Callable[[str], None] | None = None, page: Callable | None = None) -> dict:
    """Replay the callouts hour by hour. `rules` defaults to coach_discord.callouts (the shipped rules); `page`, the
    day's coach page from the store as of then, to coach.build."""
    rules = rules or coach_discord.callouts
    page = page or (lambda st, day: coach.build(st, s, hist.paths.config, hist.paths.research / "predictions", day))
    s = hist.settings
    tz = ZoneInfo(s.get("time.timezone", "America/Phoenix"))
    cap = int(s.get("coach.discord_max_per_check", 4))
    card_hour = int(s.get("coach.discord_hour", 8))
    state: dict[str, datetime] = {}
    sent: list[Sent] = []
    cards: list[datetime] = []
    live = 0
    built: dict[str, dict] = {}
    for t in checks(start, end):
        snap = hist.last_snap(t)
        if snap is None or t - _utc(snap) > MAX_DATA_AGE:
            continue
        live += 1
        inv, src = hist.inventory_at(t)
        st = AsOf(hist, t, inv)
        if st.closed not in built:
            if progress:
                progress(f"building the coach as of {st.closed}")
            built[st.closed] = page(st, date.fromisoformat(st.closed))
        r = dict(built[st.closed])
        _tick_inputs(r, st, inv, src, hist, t)
        local = t.astimezone(tz)
        if local.hour >= card_hour and not any(c.astimezone(tz).date() == local.date() for c in cards):
            cards.append(t)
        state = {k: v for k, v in state.items() if t - v < timedelta(days=KEEP_DAYS)}
        n = 0
        for c in rules(r, st, hist.meta, s):
            if c["key"] in state or n >= cap:
                continue
            state[c["key"]] = t
            sent.append(Sent(t, c["key"], c["title"], c["text"], dict(c.get("claim") or {}), src))
            n += 1
    for x in sent:
        score(hist, x)
    return {"start": start, "end": end, "checks": len(checks(start, end)), "live": live, "sent": sent,
            "cards": cards, "missed": missed(hist, start, end, sent), "alerts": score_alerts(hist)}


def _tick_inputs(r: dict, st: AsOf, inv: dict, src: str, hist: History, t: datetime) -> None:
    """The check's own gold, level, inventory, prices and snapshots on top of the day's coach page."""
    r["_inv"], r["_inv_source"], r["_now"], r["_config"] = inv, src, t, hist.paths.config
    r["_px"] = coach.Prices(st, hist.meta, date.fromisoformat(st.closed))
    r["_hourly"] = hist.hourly[(hist.hourly["ts"] <= pd.Timestamp(t))
                               & (hist.hourly["ts"] > pd.Timestamp(t - timedelta(days=8)))]
    if src == "synced":
        r["gold"] = float(ledger.total_gold(inv))
        mains = coach.professions(inv)
        r["chars"] = mains
        if mains and mains[0]["level"] is not None:
            r["level"] = mains[0]["level"]
        r["main_tailor"] = bool(mains and any(n == "Tailoring" for n, _, _ in mains[0]["profs"]))


# ------------------------------------------------------------------------------------------------- scoring
def _first_after(g: pd.DataFrame, t: datetime) -> pd.DataFrame:
    return g[g.index > pd.Timestamp(t)]


def holds(hist: History, item: int, price: float, t: datetime, hours: float = HOLD_HOURS) -> tuple[bool | None, str]:
    """Would a listing at `price` posted after t have sold: the lowest listing at HOLD_PRICE x price or more for
    `hours` from the next snapshot, with sales counted meanwhile. None: too few snapshots after t to tell."""
    g = hist.item_rows(item, t, t + timedelta(hours=hours + 1.5))
    g = _first_after(g, t)
    if g.empty:
        return None, "no snapshot after it"
    t0 = g.index[0]
    w = g[g.index <= t0 + pd.Timedelta(hours=hours)]
    if (w.index[-1] - t0) < pd.Timedelta(hours=hours - 0.5) or len(w) < hours:
        return None, "too few snapshots to tell"
    lo = float(w["min"].min())
    sold = float(w["sold_lo"].sum())
    if lo < HOLD_PRICE * price:
        return False, f"the lowest listing fell to {coach_discord.g(lo)} within {hours}h"
    if sold <= 0:
        return False, "nothing sold meanwhile"
    return True, f"held {coach_discord.g(lo)}+ for {hours}h, {sold:.0f} units sold meanwhile"


def daily_price(hist: History, item: int, day: date) -> float | None:
    g = hist.by_item.get(int(item))
    if g is None:
        return None
    t0 = pd.Timestamp(datetime(day.year, day.month, day.day, MARKET_DAY_START_H, tzinfo=timezone.utc))
    w = g[(g.index >= t0) & (g.index < t0 + pd.Timedelta(days=1))]["min"]
    return float(w.median()) if len(w) >= 6 else None


def realized(hist: History, item: int, t: datetime, days: int = 7) -> float | None:
    """His own unit price for this good, sold within `days` after t (gross per unit, from his mail)."""
    name = (hist.meta.get(int(item)) or {}).get("name")
    if not name:
        return None
    t0, t1 = t.timestamp(), (t + timedelta(days=days)).timestamp()
    tot = q = 0.0
    for e in hist.events:
        if e.get("e") == "sold" and t0 <= float(e["t"]) <= t1 and _base(e.get("name")) == name and e.get("qty"):
            tot += float(e.get("gross") or 0)
            q += float(e["qty"])
    return tot / q if q else None


def _base(n: str | None) -> str:
    n = str(n or "")
    return n.rsplit(" (", 1)[0] if n.endswith(")") and " (" in n else n


def later_price(hist: History, item: int, t: datetime) -> tuple[float | None, int]:
    """The good's daily price TREND_DAYS on (or the latest at TREND_MIN_DAYS or more): (price, days on)."""
    last = market_day(_utc(hist.snaps[-1])) - timedelta(days=1) if hist.snaps else None
    for k in range(TREND_DAYS, TREND_MIN_DAYS - 1, -1):
        d = market_day(t) + timedelta(days=k)
        if last is not None and d > last:
            continue
        p = daily_price(hist, item, d)
        if p is not None:
            return p, k
    return None, 0


def score(hist: History, x: Sent) -> None:
    c, kind = x.claim, x.claim.get("kind")
    if kind == "sell_now":
        ok, why = holds(hist, c["item"], c["price"], x.at)
        alt = realized(hist, c["item"], x.at)
        alt_src = "what he got"
        if alt is None:
            alt, _ = later_price(hist, c["item"], x.at)
            alt_src = "the price 7 days on"
        x.verdict = "unscored" if ok is None else ("right" if ok else "wrong")
        x.worth = (c["price"] - alt) * c.get("qty", 0) * CUT if ok and alt is not None else (0.0 if ok else None)
        x.why = why + (f"; against {alt_src}, {coach_discord.g(alt)}" if alt is not None else "")
    elif kind == "sell_trend":
        p1, k = later_price(hist, c["item"], x.at)
        p0 = c.get("price")
        if p1 is None or not p0:
            x.verdict, x.why = "unscored", "no price far enough on"
        else:
            x.verdict = "right" if p1 < p0 else "wrong"
            x.worth = (p0 - p1) * c.get("qty", 0) * CUT
            x.why = f"{coach_discord.g(p0)} then, {coach_discord.g(p1)} {k} days on"
    elif kind == "buy":
        x.verdict, x.worth, x.why = _score_buy(hist, c["item"], c["price"], c.get("qty", 0), x.at)
    elif kind in ("step", "state"):
        x.verdict, x.why = "right", "a step to take" if kind == "step" else "a state reached"
        if c.get("rule") == "enchant":
            gold_later = _gold_at(hist, x.at + timedelta(hours=STATE_HOURS))
            if gold_later is not None and c.get("cost") and gold_later < c["cost"]:
                x.verdict, x.why = "wrong", f"a day on he had {coach_discord.g(gold_later)}, under the cost"
        x.worth = float(c.get("saves") or 0) if x.verdict == "right" else None
    else:
        x.verdict, x.why = "unscored", "the rule makes no claim the data can check"


def _score_buy(hist: History, item: int, price: float, qty: int, t: datetime) -> tuple[str, float | None, str]:
    g = _first_after(hist.item_rows(item, t, t + timedelta(hours=BUY_LOOK_H)), t)
    if g.empty:
        return "unscored", None, "no snapshot after it"
    nxt = float(g["min"].iloc[0])
    if nxt > BUY_STILL * price:
        return "wrong", None, f"gone within the hour: next lowest {coach_discord.g(nxt)}"
    lo = float(g["min"].min())
    if lo < BUY_BETTER * price:
        return "wrong", None, f"{coach_discord.g(lo)} within {BUY_LOOK_H}h: waiting paid"
    w = hist.item_rows(item, t, t + timedelta(days=7))["min"]
    med = float(w.median()) if len(w) else price
    return "right", (med - price) * qty, f"the next 7 days' median {coach_discord.g(med)}"


def _gold_at(hist: History, t: datetime) -> float | None:
    inv, src = hist.inventory_at(t)
    return float(ledger.total_gold(inv)) if src == "synced" else None


# ------------------------------------------------------------------------------------------------- sent alerts
def score_alerts(hist: History) -> list[Sent]:
    """The market alerts that really went out (learn/alerts/sent), scored like the callouts:
    - a spike (sell what you hold): `sell_now` at the alert's lowest listing, for the units he held then;
    - a vendor flip (buy, sell to a merchant): right only if a merchant paid him the alert's vendor price or more
      (his own vendor log) and the listing was still there at the next snapshot. Worth: the merchant's price less the
      listing's, for the units he could pay for with the gold he had that day.
    Other kinds are counted, not scored."""
    out = []
    for a in hist.alerts:
        n = a.get("numbers") or {}
        try:
            at = datetime.fromisoformat(str(a["at"]))
            item = int(a["item"])
        except (KeyError, TypeError, ValueError):
            continue
        kind = str(a.get("kind") or a.get("type") or "")
        x = Sent(at, f"alert:{kind}:{item}", str(a.get("headline") or ""), "", {"rule": f"alert {kind}"}, "-")
        if kind == "spike" and n.get("min"):
            x.claim.update(kind="sell_now", item=item, price=float(n["min"]) - 1, qty=int(n.get("held") or 0))
            score(hist, x)
        elif kind == "vendor_arb" and n.get("min") and n.get("vendor"):
            x.claim.update(kind="flip", item=item, price=float(n["min"]), vendor=float(n["vendor"]))
            x.verdict, x.worth, x.why = _score_flip(hist, item, float(n["min"]), float(n["vendor"]),
                                                    int(n.get("units") or 0), at)
        else:
            x.verdict, x.why = "unscored", "a kind this replay does not score"
        out.append(x)
    return out


def _score_flip(hist: History, item: int, price: float, vendor: float, units: int, t: datetime):
    paid = hist.merchant.get(int(item))
    if paid is None:
        return "unscored", None, "no merchant price in his own log"
    pts = coach._points(hist.gold, market_day(t))
    gold = pts[-1][1] if pts else None
    can = units if gold is None else min(units, int(gold // price))
    if paid < vendor * 0.95:
        return "wrong", (paid - price) * can, (f"the alert said a merchant pays {coach_discord.g(vendor)}; "
                                               f"one paid him {coach_discord.g(paid)} (worth: {can} units, as many "
                                               f"as his gold bought)")
    g = _first_after(hist.item_rows(item, t, t + timedelta(hours=3)), t)
    if g.empty:
        return "unscored", None, "no snapshot after it"
    if float(g["min"].iloc[0]) > BUY_STILL * price:
        return "wrong", None, f"gone at the next snapshot (lowest {coach_discord.g(float(g['min'].iloc[0]))})"
    return "right", (paid - price) * can, (f"still listed an hour on; a merchant pays {coach_discord.g(paid)}; "
                                           f"{can} of {units} units within his gold")


# ------------------------------------------------------------------------------------------------- candidate rules
# Rules tested here before any ships (`wowgold replay --with dip,sell_window`). Each takes what the shipped rules
# take and returns callouts with a claim. Neither shipped: their replay of Nov 28 to Dec 14 is in
# research/studies/2026-12-14-callout-replay.md.
DIP_DROP = 0.25          # the lowest listing this far under the median of the last 7 days' hourly lows
SPIKE_RISE = 0.25        # the lowest listing this far over it
CONFIRM = 2              # on this many snapshots in a row (one alone is the spike the audit warned of)
BASE_MIN_DAYS = 3        # the median needs snapshots spanning this many days


def _base_and_last(hourly: pd.DataFrame, item: int, t: datetime) -> tuple[float, pd.DataFrame] | None:
    g = hourly[hourly["item"] == item].sort_values("ts")
    if len(g) < CONFIRM + 10 or g["ts"].iloc[-1] < pd.Timestamp(t - MAX_DATA_AGE):
        return None
    if g["ts"].iloc[-1] - g["ts"].iloc[0] < pd.Timedelta(days=BASE_MIN_DAYS):
        return None
    return float(g["min"].iloc[:-CONFIRM].median()), g.iloc[-CONFIRM:]


def plan_needs(r: dict, meta: dict) -> dict[int, int]:
    """What the plan will buy: the Enchanting route to 250 and the raid kit's core and extra lines."""
    by_name: dict[str, int] = {}
    hourly = r.get("_hourly")
    listed = set(hourly["item"].unique()) if hourly is not None and not hourly.empty else set()
    for i, m in (meta or {}).items():
        if (m or {}).get("name") and int(i) in listed:
            by_name.setdefault(m["name"], int(i))
    need: dict[int, int] = {}
    for st in coach_discord.ENCHANT_STAGES:
        if st.get("from_level"):
            continue
        for n, q in st["mats"]:
            if n in by_name:
                need[by_name[n]] = need.get(by_name[n], 0) + q
    from . import shopping
    try:
        lists = shopping.load(Path(Paths().config) / "shopping.yaml")
    except (OSError, ValueError, KeyError):
        lists = []
    for ln in (lists[0]["lines"] if lists else []):
        if ln.get("qty") and ln.get("group") in ("core", "extra") and ln["name"] in by_name:
            need[by_name[ln["name"]]] = need.get(by_name[ln["name"]], 0) + int(ln["qty"])
    return need


def rule_dip(r: dict, store, meta: dict, settings) -> list[dict]:
    """Candidate: a good the plan will buy, listed DIP_DROP under its 7-day median on CONFIRM snapshots."""
    hourly, t = r.get("_hourly"), r.get("_now")
    if hourly is None or hourly.empty or t is None:
        return []
    out = []
    for item, q in plan_needs(r, meta).items():
        b = _base_and_last(hourly, item, t)
        if not b or not b[0] or not (b[1]["min"] <= (1 - DIP_DROP) * b[0]).all():
            continue
        p = float(b[1]["min"].iloc[-1])
        qq = min(q, int(b[1]["d10"].iloc[-1] or 0))
        name = (meta.get(item) or {}).get("name", item)
        out.append({"key": f"cand:dip:{item}:{market_day(t)}", "title": f"{name} is cheap: buy {qq}",
                    "text": f"{coach_discord.g(p)}, {1 - p / b[0]:.0%} under its 7-day median",
                    "claim": {"rule": "dip (candidate)", "kind": "buy", "item": item, "price": p, "qty": qq}})
    return out


def rule_sell_window(r: dict, store, meta: dict, settings) -> list[dict]:
    """Candidate: a good he holds, listed SPIKE_RISE over its 7-day median on CONFIRM snapshots, with sales."""
    hourly, t = r.get("_hourly"), r.get("_now")
    if hourly is None or hourly.empty or t is None:
        return []
    try:
        h = ledger.holdings(r.get("_inv") or {}, meta, sellable=True)
    except (KeyError, TypeError, ValueError):
        return []
    if h.empty:
        return []
    out = []
    for item, q in h[h["container"] != "auctions"].groupby("item")["qty"].sum().items():
        b = _base_and_last(hourly, int(item), t)
        if not b or not b[0] or not (b[1]["min"] >= (1 + SPIKE_RISE) * b[0]).all():
            continue
        if float(hourly[hourly["item"] == item]["sold_lo"].tail(3).sum()) <= 0:
            continue
        p = float(b[1]["min"].iloc[-1]) - 1
        if p * q < NOISE_COPPER:
            continue
        name = (meta.get(int(item)) or {}).get("name", item)
        out.append({"key": f"cand:sell:{item}:{market_day(t)}", "title": f"Sell your {name} now",
                    "text": f"{coach_discord.g(p)}, {p / b[0] - 1:.0%} over its 7-day median",
                    "claim": {"rule": "sell window (candidate)", "kind": "sell_now", "item": int(item),
                              "price": p, "qty": int(q)}})
    return out


CANDIDATES: dict[str, Callable] = {"dip": rule_dip, "sell_window": rule_sell_window}


def rules_with(names: list[str], shipped: bool = True) -> Callable:
    fns = [CANDIDATES[n] for n in names]

    def rules(r, store, meta, settings):
        out = coach_discord.callouts(r, store, meta, settings) if shipped else []
        for f in fns:
            out.extend(f(r, store, meta, settings))
        return out
    return rules


# ------------------------------------------------------------------------------------------------- missed
def missed(hist: History, start: datetime, end: datetime, sent: list[Sent]) -> list[dict]:
    """The best hour per good he held for a sale the rules didn't call, and his buys over a price that stood."""
    out = []
    called: dict[int, list[datetime]] = {}
    for x in sent:
        if x.claim.get("item"):
            called.setdefault(int(x.claim["item"]), []).append(x.at)
    sellable_cache: dict[int, bool] = {}
    best: dict[int, dict] = {}
    for t in checks(start, end):
        snap = hist.last_snap(t)
        if snap is None or t - _utc(snap) > MAX_DATA_AGE:
            continue
        inv, src = hist.inventory_at(t)
        try:
            h = ledger.holdings(inv, hist.meta, sellable=True)
        except (KeyError, TypeError, ValueError):
            continue
        if h.empty:
            continue
        qty = h[h["container"] != "auctions"].groupby("item")["qty"].sum()
        for item, q in qty.items():
            item = int(item)
            if sellable_cache.setdefault(item, item in hist.by_item) is False:
                continue
            g = hist.item_rows(item, t - timedelta(hours=1.5), t)
            if g.empty:
                continue
            p = float(g["min"].iloc[-1]) - 1
            if p * q < NOISE_COPPER:
                continue
            if any(timedelta(0) <= t - c <= timedelta(hours=MISSED_QUIET_H) for c in called.get(item, [])):
                continue
            ok, why = holds(hist, item, p, t)
            if not ok:
                continue
            alt = realized(hist, item, t)
            src_alt = "what he got within 7 days"
            if alt is None:
                alt, _ = later_price(hist, item, t)
                src_alt = "the price 7 days on"
            if alt is None:
                continue
            gain = (p - alt) * q * CUT
            if gain >= NOISE_COPPER and gain > best.get(item, {}).get("worth", 0):
                best[item] = {"kind": "sell", "at": t, "item": item, "name": _name(hist, item), "qty": int(q),
                              "price": p, "alt": alt, "alt_src": src_alt, "worth": gain, "inv_source": src, "why": why}
    out.extend(best.values())
    for e in hist.events:
        if e.get("e") != "buy" or not e.get("item") or not (start.timestamp() <= float(e["t"]) <= end.timestamp()):
            continue
        item, q, unit = int(e["item"]), int(e.get("qty") or 0), float(e.get("unit") or 0)
        at = datetime.fromtimestamp(float(e["t"]), timezone.utc)
        g = hist.item_rows(item, at - timedelta(hours=BUY_LOOK_H), at)
        if g.empty or not unit:
            continue
        for ts, row in g.iterrows():
            p = float(row["min"])
            if p > (1 - MISSED_BUY_OVER) * unit or float(row.get("d10") or 0) < q:
                continue
            nxt = _first_after(hist.item_rows(item, _utc(ts), _utc(ts) + timedelta(hours=2)), _utc(ts))
            if nxt.empty or float(nxt["min"].iloc[0]) > BUY_STILL * p:
                continue
            gain = (unit - p) * q
            if gain >= NOISE_COPPER:
                out.append({"kind": "buy", "at": _utc(ts), "bought_at": at, "item": item, "name": _name(hist, item),
                            "qty": q, "price": p, "alt": unit, "alt_src": "what he paid", "worth": gain,
                            "why": "listed, still there an hour on"})
            break
    return sorted(out, key=lambda m: -m["worth"])


def _name(hist: History, item: int) -> str:
    return (hist.meta.get(int(item)) or {}).get("name") or str(item)


# ------------------------------------------------------------------------------------------------- report
def summary(res: dict) -> dict:
    sent = res["sent"]
    by: dict[str, dict] = {}
    for x in sent:
        r = x.claim.get("rule") or x.key.split(":")[1]
        b = by.setdefault(r, {"sent": 0, "right": 0, "wrong": 0, "unscored": 0, "noise": 0, "worth": 0.0})
        b["sent"] += 1
        b[x.verdict if x.verdict in ("right", "wrong") else "unscored"] += 1
        if is_noise(x):
            b["noise"] += 1
        if x.verdict == "right" and x.worth:
            b["worth"] += x.worth
    days = max(1.0, (res["end"] - res["start"]).total_seconds() / 86400)
    return {"rules": by, "per_day": len(sent) / days, "cards": len(res["cards"]), "days": days,
            "noise": sum(is_noise(x) for x in sent), "useful": sum(not is_noise(x) for x in sent)}


def is_noise(x: Sent) -> bool:
    if x.verdict != "right":
        return True
    if x.claim.get("kind") in ("sell_now", "sell_trend", "buy"):
        return (x.worth or 0) < NOISE_COPPER
    return False


def render(res: dict, label: str = "the shipped rules") -> str:
    g = coach_discord.g
    sm = summary(res)
    tz = ZoneInfo("America/Phoenix")
    L = [f"# Callout replay: {label}", "",
         f"{res['start']:%b %d %H:%M} to {res['end']:%b %d %H:%M} UTC: {res['checks']} hourly checks, {res['live']} "
         f"with a snapshot under 90 minutes old. Callouts sent: {len(res['sent'])} ({sm['per_day']:.1f} a day), "
         f"plus {sm['cards']} daily cards. Useful: {sm['useful']}; noise: {sm['noise']}.", "",
         "| rule | sent | right | wrong | unscored | noise | worth when right |", "|---|---|---|---|---|---|---|"]
    for r, b in sorted(sm["rules"].items(), key=lambda kv: -kv[1]["sent"]):
        L.append(f"| {r} | {b['sent']} | {b['right']} | {b['wrong']} | {b['unscored']} | {b['noise']} | {g(b['worth'])} |")
    per_day: dict[date, int] = {}
    for x in res["sent"]:
        d = x.at.astimezone(tz).date()
        per_day[d] = per_day.get(d, 0) + 1
    if per_day:
        L += ["", "Callouts by day (Phoenix): " + ", ".join(f"{d:%b %d} {n}" for d, n in sorted(per_day.items())) + "."]
    L += ["", "## Every callout", ""]
    for x in res["sent"]:
        w = f", worth {g(x.worth)}" if x.worth is not None else ""
        L.append(f"- {x.at.astimezone(tz):%b %d %I %p} **{x.title}** ({x.inv_source} inventory): **{x.verdict}**{w}. "
                 f"{x.why}.")
    L += ["", "## Missed (hindsight: the best hour, an upper bound)", ""]
    ms = res["missed"]
    if not ms:
        L.append("Nothing worth 50s or more.")
    for m in ms[:25]:
        when = m["at"].astimezone(tz)
        if m["kind"] == "sell":
            L.append(f"- {when:%b %d %I %p}: sell {m['qty']} {m['name']} at {g(m['price'])} ({m['inv_source']} "
                     f"inventory); {m['alt_src']}: {g(m['alt'])}. Worth {g(m['worth'])}. {m['why']}.")
        else:
            L.append(f"- {when:%b %d %I %p}: {m['name']} at {g(m['price'])} for his {m['qty']}; he paid {g(m['alt'])} "
                     f"on {m['bought_at'].astimezone(tz):%b %d}. Worth {g(m['worth'])}.")
    if len(ms) > 25:
        L.append(f"- and {len(ms) - 25} more.")
    tot = sum(m["worth"] for m in ms)
    L += ["", f"Missed in all: {g(tot)} at best over {sm['days']:.1f} days ({g(tot / sm['days'])} a day)."]
    al = res.get("alerts") or []
    if al:
        right = [x for x in al if x.verdict == "right"]
        L += ["", "## The market alerts that went out, scored the same way", "",
              f"{len(al)} alerts: {len(right)} right (worth {g(sum(x.worth or 0 for x in right))}), "
              f"{sum(x.verdict == 'wrong' for x in al)} wrong, {sum(x.verdict == 'unscored' for x in al)} unscored.", ""]
        for x in al:
            w = f", worth {g(x.worth)}" if x.worth is not None else ""
            L.append(f"- {x.at.astimezone(tz):%b %d %I %p} {x.title}: **{x.verdict}**{w}. {x.why}.")
    return "\n".join(L) + "\n"


def main(start: str | None, end: str | None, out: str | None = None, quiet: bool = False,
         with_rules: str | None = None, only: bool = False) -> int:
    paths = Paths()
    store = Store(paths.data, paths.cache)
    settings = Settings.load(paths)
    now = datetime.now(timezone.utc)
    t1 = datetime.fromisoformat(end).replace(tzinfo=timezone.utc) if end else now
    t0 = datetime.fromisoformat(start).replace(tzinfo=timezone.utc) if start else t1 - timedelta(days=14)
    hist = load(store, settings, paths, t0, t1)
    names = [n.strip() for n in (with_rules or "").split(",") if n.strip()]
    bad = [n for n in names if n not in CANDIDATES]
    if bad:
        print(f"--with: unknown rule {', '.join(bad)} (known: {', '.join(CANDIDATES)})")
        return 2
    rules = rules_with(names, shipped=not only) if names or only else None
    label = ("the shipped rules" if not only else "") + ("" if not names else
                                                         (" and " if not only else "") + ", ".join(names))
    res = run(hist, t0, t1, rules=rules, progress=None if quiet else (lambda m: print(m, flush=True)))
    text = render(res, label=label or "the shipped rules")
    if out:
        Path(out).parent.mkdir(parents=True, exist_ok=True)
        Path(out).write_text(text, encoding="utf-8")
        print(f"wrote {out}")
    else:
        print(text, end="")
    return 0
