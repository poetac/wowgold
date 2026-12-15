"""Shopping lists: what he needs by a date, what it costs today, and the day the forecast says is cheapest.

config/shopping.yaml holds the owner's lists. A list has a name, a need-by date and lines (an item, how many, a group
such as core / extra / later). For every line `build` reads today's price from the market view, takes the forecast's
median price day by day up to the day before the need-by date (pipeline.shopping_points: the run's own forecast,
asked again for these few items) and makes a plain call:

  wait      a later day is forecast cheaper, or today's price is a spike (it says until when)
  buy       today's price is at or under the cheapest the forecast sees, or the need-by date is here
  skip      the need-by date is here and today's price is a spike (the owner's rule: don't overpay, go without)
  missing   nothing by that name is on the house today (the line says so until one is listed)
  bound     not on the house and never will be: it binds when picked up (Demonic Rune), or is a quest item
  have      he already holds as many as the line asks for
  listed    a line without a quantity (named, not decided) that is on the house now: priced, counted in no total
  past      its date has passed

Mount first (CLAUDE.md, rule 1): while the goal a list waits for is not done (`after`; by default the goal the War
Chest waits for), no line and no list says "buy", not even on the need-by date. The list still says what it costs
and when the cheap days are; `cheap_now` keeps the call a free purse would get, for the page and the score.

A shopping line is never a wager: no stake, no paper trade, nothing in the War Chest, and nothing here is sent to
Discord or the addon. It is a purchase for use, timed by the forecast, shown on the dashboard.

Every call is scored: once a market day each list's numbers go to learn/shopping/<YYYY-MM>.jsonl (`log_rows`), and
`score` reads them back: what the same goods cost on the day a "wait" call pointed at, against the day it was made.

Prices: `low` is today's lowest listing, `typical` the view's market value (the cheapest 15% of units), and `each`
what a unit of this line costs him now: the lowest listing for the units that stand within 5% of it, the typical
price for the rest. The forecast is of the typical price, which sits a little above the lowest listing, so the
saving it states errs low. A total's likely range is the sum of its lines' ranges: the widest case, every line low
or every line high together. Texts give a forecast to the silver (`_about`); plan.json keeps the copper.
"""

from __future__ import annotations

import math
import re
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Any, Iterable

import pandas as pd

from .config import load_yaml
from .ledger import NEVER_SOLD
from .money import fmt
from .universe import norm

WINDOW = 0.03        # the cheap days: every day whose forecast is within 3% of the cheapest day's
# A spike: today's lowest listing more than this far over where it usually stands. The owner's document of Dec 5
# ("Raid shopping list, bought cheap") says to skip any item more than 25% over its forecast price that day; a list
# can set its own `skip_over`. Measured against the usual lowest listing of the last day (the week's where a day of
# hourly lows is missing), like the plan's sell lines (plan._count_on): the lowest listing an hour after a buyout
# says nothing about what the next days cost.
SKIP_OVER = 0.25
MAX_DAYS = 90        # the day-by-day forecast is asked for at most this far ahead
DUE_GRACE_DAYS = 3   # a "wait" call is scored on the first logged day from the day it pointed at, at most this late
LOG = "learn/shopping"
GROUP_ORDER = ("core", "extra", "later", "watch")
GROUP_WORD = {"extra": "extras", "watch": "watched"}      # a group named in a sentence (the page's own names)


# ------------------------------------------------------------------------------------------------ the config file
def day_of(v: Any) -> date | None:
    """A config date (a YAML date or 'YYYY-MM-DD' text) as a date; None when it is neither."""
    if isinstance(v, datetime):
        return v.date()
    if isinstance(v, date):
        return v
    try:
        return date.fromisoformat(str(v).strip()[:10]) if v is not None else None
    except ValueError:
        return None


def slug(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", str(text).lower()).strip("-") or "list"


def load(path: Path | str) -> list[dict]:
    """The lists of config/shopping.yaml, cleaned for `build`: [{id, name, need_by (date), after, note, skip_over,
    lines: [{name, qty (None: named, not decided), group, need_by (date or None), note}]}]. A list or line that
    configcheck.shopping_errors reports is left out, never a reason to lose the run; a missing file is no lists."""
    raw = load_yaml(path, {}) or {}
    out, seen = [], set()
    lists = raw.get("lists") if isinstance(raw, dict) else None
    for lst in lists if isinstance(lists, list) else []:
        if not isinstance(lst, dict) or not isinstance(lst.get("name"), str) or not lst["name"].strip():
            continue
        need = day_of(lst.get("need_by"))
        lid = slug(lst.get("id") or lst["name"])
        if need is None or lid in seen:
            continue
        lines, names = [], set()
        for ln in lst.get("lines") if isinstance(lst.get("lines"), list) else []:
            if not isinstance(ln, dict) or not isinstance(ln.get("item"), str) or not ln["item"].strip():
                continue
            qty = ln.get("qty")
            if qty is not None and (isinstance(qty, bool) or not isinstance(qty, int) or qty < 1):
                continue
            own = ln.get("need_by")
            if own is not None and day_of(own) is None:
                continue
            if norm(ln["item"]) in names:           # the same good twice: the first line stands
                continue
            names.add(norm(ln["item"]))
            # a date of its own makes a line its own trip; the list's date written out again does not
            lines.append({"name": ln["item"].strip(), "qty": qty, "group": str(ln.get("group") or "core").strip().lower(),
                          "need_by": day_of(own) if day_of(own) != need else None, "note": str(ln.get("note") or "").strip()})
        if not lines:
            continue
        seen.add(lid)
        over = lst.get("skip_over")
        over = float(over) if isinstance(over, (int, float)) and not isinstance(over, bool) and 0 < over <= 5 else SKIP_OVER
        out.append({"id": lid, "name": lst["name"].strip(), "need_by": need,
                    "after": str(lst["after"]).strip() if lst.get("after") else None,
                    "note": str(lst.get("note") or "").strip(), "skip_over": over, "lines": lines})
    return out


def _ids_by_name(meta: dict[int, dict] | None) -> dict[str, list[int]]:
    by: dict[str, list[int]] = {}
    for iid, m in (meta or {}).items():
        n = (m or {}).get("name")
        if n and not m.get("missing"):
            by.setdefault(norm(n), []).append(int(iid))
    return by


def item_ids(lists: list[dict], meta: dict[int, dict] | None) -> set[int]:
    """Every item id a list's names resolve to: the items the day-by-day forecast is asked for (pipeline.shopping_points).
    The hourly tracked set does not add them: a good outside it still reaches the market view from the daily rows,
    which cover every item (a day late at most), and every good on the raid list is curated, so tracked anyway."""
    by = _ids_by_name(meta)
    return {i for lst in lists or [] for ln in lst.get("lines") or [] for i in by.get(norm(ln["name"]), [])}


def keeps(lists: list[dict], meta: dict[int, dict] | None, today: date, settings=None, grace_days: int = 30) -> dict[int, dict]:
    """The goods an open list still buys, so the plan keeps what he holds of them instead of selling it: {item: {qty,
    list}}. Owner, Dec 15 ("push for tailoring faster"): the plan told him to sell 43 Silk to a merchant at 1s 50c and
    post 17 Mageweave the day the Tailoring list buys them at 1s 95c and 5s. A list counts once no goal blocks it
    (waits_for) and until `grace_days` after its date; `qty` is the line's (None for a named line: keep it all)."""
    by = _ids_by_name(meta)
    out: dict[int, dict] = {}
    for lst in lists or []:
        if waits_for(lst, settings) is not None or lst["need_by"] + timedelta(days=grace_days) < today:
            continue
        for ln in lst.get("lines") or []:
            for i in by.get(norm(ln["name"]), []):
                cur = out.get(i)
                qty = ln.get("qty")
                if cur is None:
                    out[i] = {"qty": qty, "list": lst["name"]}
                elif cur["qty"] is not None:
                    cur["qty"] = None if qty is None else cur["qty"] + qty
    return out


def unresolved(lists: list[dict], meta: dict[int, dict] | None) -> list[str]:
    """Names on the lists that match no item in the item table (Forever renamed some Classic goods): reported on the
    page and by `wowgold config check`, never fatal."""
    by = _ids_by_name(meta)
    out = []
    for lst in lists or []:
        for ln in lst.get("lines") or []:
            if not by.get(norm(ln["name"])) and ln["name"] not in out:
                out.append(ln["name"])
    return out


def waits_for(lst: dict, settings) -> dict | None:
    """The goal a list waits for while that goal is not done ({id, name}), else None. The list's `after`, by default
    the goal the War Chest waits for (capital.play_money.paused_until: riding at 40, the owner's "mount first"; it
    opens when riding is bought, with no second condition). A goal the settings do not know blocks too: the safe side
    of rule 1."""
    goals = (settings.get("capital.reserve_goals", []) if settings is not None else []) or []
    gid = lst.get("after") or ((settings.get("capital.play_money", {}) if settings is not None else {}) or {}).get("paused_until")
    if not gid:
        return None
    goal = next((g for g in goals if isinstance(g, dict) and g.get("id") == gid), None)
    if goal is None:
        return {"id": str(gid), "name": str(gid)}
    return None if goal.get("done") else {"id": str(gid), "name": str(goal.get("name") or gid)}


def _goal_word(name: str) -> str:
    low = str(name or "").lower()
    if "riding" in low or "mount" in low:
        return "Riding"
    return re.sub(r"\s*\(.*\)\s*$", "", str(name or "")).strip() or "Your goal"


# ------------------------------------------------------------------------------------------------ prices and paths
def _pos(v: Any) -> float | None:
    try:
        f = float(v)
    except (TypeError, ValueError):
        return None
    return None if math.isnan(f) or math.isinf(f) or f <= 0 else f


def price_now(r, need: int) -> dict | None:
    """Today's price of a view row for someone buying `need` units: {low, typical, each, listed}; None without a
    price. `each`: the units within 5% of the lowest listing (the view's d5) at the lowest, the rest at the typical
    price, so one stray cheap unit does not price eight (betting.is_snipe's worry, from the buyer's side). Without a
    count of units at the low, a lowest listing under 70% of the typical price is taken for a one-off."""
    low, typ = _pos(r.get("min")), _pos(r.get("mkt"))
    if low is None and typ is None:
        return None
    low = low if low is not None else typ
    typ = max(typ if typ is not None else low, low)
    need = max(1, int(need))
    d5 = r.get("d5")
    d5 = None if d5 is None or pd.isna(d5) else max(0.0, float(d5))
    cheap = (need if low >= 0.7 * typ else 0) if d5 is None else min(need, int(d5))
    each = (cheap * low + (need - cheap) * typ) / need
    listed = r.get("qty")
    return {"low": int(round(low)), "typical": int(round(typ)), "each": int(round(each)),
            "listed": None if listed is None or pd.isna(listed) else int(listed)}


def spike_of(r, low: float, over: float = SKIP_OVER) -> dict | None:
    """{usual, x, kind} when today's lowest listing stands more than `over` above where it usually does: the median
    of the last day's hourly lows, or of the week's where a day of them is missing (plan._count_on's measure). `kind`:
    "relist" (one seller bought the bottom and listed it again, analytics.resets) or "jump" (analytics.jumps) when the
    view saw it happen and the price still stands half again over the level before; that level then counts as the
    usual one where it is lower (a relist that has stood for most of a day has moved the day's median up with it)."""
    usual = _pos(r.get("min_med_24h")) or _pos(r.get("min_b50"))
    kind = None
    for name, col in (("relist", "reset_from"), ("jump", "jump_from")):
        before = _pos(r.get(col))
        if before and low >= 1.5 * before:
            kind, usual = name, min(usual, before) if usual else before
            break
    if not usual or low <= (1 + over) * usual:
        return None
    return {"usual": int(round(usual)), "x": round(low / usual, 2), "kind": kind}


_AHEAD = re.compile(r"^\+(\d+)d$")


def paths_from(points: pd.DataFrame | None) -> dict[int, list[tuple[int, int, int, int]]]:
    """{item: [(days ahead, median, p10, p90), ...]} from forecast points: the "+Nd" rows, nearest day first. Event
    peak rows fall between days and are left out."""
    out: dict[int, list] = {}
    if points is None or points.empty:
        return out
    for item, label, med, p10, p90 in zip(points["item"], points["label"], points["median"], points["p10"], points["p90"]):
        m = _AHEAD.match(str(label))
        if not m or _pos(med) is None:
            continue
        lo, hi = _pos(p10) or float(med), _pos(p90) or float(med)
        row = (int(m.group(1)), int(round(med)), int(round(min(lo, med))), int(round(max(hi, med))))
        out.setdefault(int(item), []).append(row)
    for rows in out.values():
        rows.sort()
    return out


def no_edge_from(points: pd.DataFrame | None) -> set[tuple[int, int]]:
    """{(item, days ahead)} of the "+Nd" points the forecast scorecard took the call away from (forecast_scorecard:
    `edge` "none", shown at the baseline, or "moves", whose move is not trusted): no "wait" rests on them."""
    out: set[tuple[int, int]] = set()
    if points is None or points.empty or "edge" not in points:
        return out
    for item, label, e in zip(points["item"], points["label"], points["edge"]):
        m = _AHEAD.match(str(label))
        if m and e in ("none", "moves"):
            out.add((int(item), int(m.group(1))))
    return out


def horizon(lists: list[dict], today: date) -> int:
    """How many days ahead the day-by-day forecast is needed: to the last buy day of the furthest line, at most
    MAX_DAYS; 0 when no line has a day ahead of it."""
    far = 0
    for lst in lists or []:
        for ln in lst.get("lines") or []:
            need = ln.get("need_by") or lst["need_by"]
            far = max(far, (need - timedelta(days=1) - today).days)
    return max(0, min(far, MAX_DAYS))


def _iso(d: date) -> str:
    return d.isoformat()


def _say(d: date | str) -> str:
    d = date.fromisoformat(d) if isinstance(d, str) else d
    return f"{d:%b} {d.day}"


def _about(c: float) -> str:
    """A forecast amount in words: to the silver from 1s up ("about 24s", not "about 23s 78c"). A forecast weeks out
    is not good to the copper; today's prices, read off the house, keep theirs."""
    c = int(round(c))
    return fmt(int(round(c / 100.0)) * 100 if abs(c) >= 100 else c)


def _cheap_days(costs: list[tuple[int, float]]) -> tuple[int, int, int] | None:
    """(first, cheapest, last) of the cheap days in [(days ahead, cost), ...]: the cheapest day (the earliest of
    equals) and the unbroken run of days around it whose cost is within WINDOW of it."""
    if not costs:
        return None
    k = min(range(len(costs)), key=lambda i: (costs[i][1], costs[i][0]))
    top = costs[k][1] * (1 + WINDOW)
    a = b = k
    while a > 0 and costs[a - 1][1] <= top:
        a -= 1
    while b < len(costs) - 1 and costs[b + 1][1] <= top:
        b += 1
    return costs[a][0], costs[k][0], costs[b][0]


# ------------------------------------------------------------------------------------------------ one list
def build(lists: list[dict], view: pd.DataFrame | None, points: pd.DataFrame | None, today: str, settings=None,
          meta: dict[int, dict] | None = None, held: dict[int, int] | None = None) -> dict:
    """Every list, priced and called, for plan.json: {day, lists: [...], unresolved: [names]}.

    `view`: the market view (one row per item on the house). `points`: forecast points with "+Nd" rows for the
    lists' items (forecast.forecast_items). `today`: the market day ('YYYY-MM-DD'); "+Nd" is N market days after it.
    `held`: {item: units he holds in bags, bank and mail, not what he has posted}: a line counts only what is left to
    buy. `settings`: for the goal a list waits for (waits_for).

    A list: {id, name, note, need_by, last_day (the last day to buy: the day before), days_left, blocked ({id, name}
    of the goal it waits for, or None), state (open / past), call (wait / buy / have / none / own / past), cheap_now
    (the call would be "buy" but for the goal), kit, groups, lines, text {headline, detail}}. The kit is every counted
    line due on the list's own date: one trip to the auction house, so its day is the day their sum is cheapest.
    `kit`: {lines, priced, missing, have, now, best_day, best, lo, hi, window [first, last cheap day], last (on the
    last day to buy), saving, no_forecast, weeks [[day, cost, lo, hi], ...]}, costs for what is left to buy. A line
    with a date of its own is its own trip: it has its call and its numbers, and no kit total counts it. `groups`:
    [{group, lines, priced, now, best, lo, hi, day}] with each line at its trip's price (`day`: that trip's day where
    the group has one)."""
    day0 = date.fromisoformat(today)
    by_name = _ids_by_name(meta)
    paths = paths_from(points)
    flat = no_edge_from(points)
    if flat:        # the days the forecast has no edge on leave the path: a "wait" never points at one
        paths = {i: [p for p in rows if (i, p[0]) not in flat] for i, rows in paths.items()}
        no_edge = {i for i, _ in flat if not paths.get(i)}
        paths = {i: rows for i, rows in paths.items() if rows}
    else:
        no_edge = set()
    held = {int(k): int(v) for k, v in (held or {}).items()}
    # goods no one can sell: bind on pickup, quest items (the item data's binding, ledger.NEVER_SOLD)
    bound = {int(i) for i, m in (meta or {}).items() if (m or {}).get("binding") in NEVER_SOLD}
    out = [_build_list(lst, view, paths, day0, waits_for(lst, settings), by_name, held, bound, no_edge)
           for lst in lists or []]
    return {"day": today, "lists": out, "unresolved": unresolved(lists, meta)}


def _pick_id(ids: list[int], view: pd.DataFrame | None) -> int | None:
    """One id for a name: the one on the house (the most units listed when several are), else the lowest id."""
    if not ids:
        return None
    if view is not None and not view.empty:
        on = [i for i in ids if i in view.index]
        if on:
            units = (lambda i: _pos(view.at[i, "qty"]) or 0.0) if "qty" in view.columns else (lambda i: 0.0)
            return max(on, key=lambda i: (units(i), -i))
    return min(ids)


def _point(row, day0: date) -> dict:
    return {"day": _iso(day0 + timedelta(days=row[0])), "each": row[1], "lo": row[2], "hi": row[3]}


def _build_line(ln: dict, lst: dict, view, paths, day0: date, by_name, held, blocked: dict | None,
                bound: set[int] = frozenset(), no_edge: set[int] = frozenset()) -> dict:
    need = ln.get("need_by") or lst["need_by"]
    last = need - timedelta(days=1)                 # the last day to buy: the day before he needs it
    left = (last - day0).days
    item = _pick_id(by_name.get(norm(ln["name"]), []), view)
    counted = ln["qty"] is not None
    have = min(int(ln["qty"]), held.get(item, 0)) if counted and item is not None else 0
    buy = max(0, int(ln["qty"]) - have) if counted else 0
    out = {"item": item, "name": ln["name"], "group": ln["group"], "qty": ln["qty"], "have": have, "buy": buy,
           "need_by": _iso(need), "last_day": _iso(last), "days_left": left, "note": ln["note"],
           "kit": counted and ln.get("need_by") is None}
    if day0 > need:
        return dict(out, call="past", say="Date passed", why=f"Its date ({_say(need)}) has passed.")
    r = view.loc[item] if (item is not None and view is not None and not view.empty and item in view.index) else None
    px = price_now(r, buy or 1) if r is not None else None
    if px is None:
        if item is None:
            return dict(out, call="missing", say="Name not found", why="No item by this name in Forever's item data yet. "
                                                                        "Check the spelling: Forever renamed some goods.")
        if item in bound:       # the house is read first: an item data's binding that is wrong never hides a listing
            return dict(out, call="bound", say="Never on the house",
                        why="It binds when picked up, so no one can sell it on the auction house.")
        return dict(out, call="missing", say="Not listed yet", why="No one has it on the auction house today.")
    out.update(low=px["low"], typical=px["typical"], each=px["each"], cost=buy * px["each"], listed=px["listed"])
    path = [p for p in paths.get(item, []) if 1 <= p[0] <= left]
    best = min(path, key=lambda p: (p[1], p[0])) if path else None
    if path:
        first, _, _ = _cheap_days([(p[0], p[1]) for p in path])
        out.update(best=_point(best, day0), last=_point(path[-1], day0), until=_iso(day0 + timedelta(days=first)), path=path)
        if buy:
            out["saving"] = buy * (px["each"] - best[1])
    spike = spike_of(r, px["low"], lst["skip_over"])
    if spike:
        out["spike"] = spike
    if counted and buy and px["listed"] is not None and px["listed"] < buy:
        out["thin"] = True
    held_words = f" You hold {have} of {ln['qty']}." if counted and 0 < have < ln["qty"] else ""
    thin_words = f" Only {px['listed']} listed: fewer than you need." if out.get("thin") else ""
    spike_words = ""
    if spike:
        how = {"relist": " (one seller bought the cheap ones and listed them again)", "jump": " (it jumped in the last hours)"}
        spike_words = (f"Today's lowest listing ({fmt(px['low'])}) is {spike['x']:.1f}x where it usually stands "
                       f"({fmt(spike['usual'])}){how.get(spike['kind'], '')}: a spike.")
    then = (f"The forecast says about {_about(best[1])}{' each' if buy > 1 else ''} on {_say(day0 + timedelta(days=best[0]))} "
            f"(likely {_about(best[2])} to {_about(best[3])})") if best else ""
    if not counted:
        return dict(out, call="listed", say="Listed now", why=f"On the auction house now at {fmt(px['each'])} each. It has no "
                                                             "quantity in the list yet, so no total counts it.")
    if not buy:
        return dict(out, call="have", say="You have it", why=f"You hold {have}: nothing to buy.")
    if left <= 0:                                   # today is the last day to buy, or the day he needs it
        if spike:
            call, say, why = "skip", "Skip it: a spike", f"{spike_words} Skip it this time rather than overpay."
        else:
            call, say, why = "buy", "Buy now", f"You need it by {_say(need)}: buy it today."
    elif spike:
        call, say, why = "wait", "Not today: a spike", f"{spike_words} Not today." + (f" {then}." if then else "")
    elif best is None and item in no_edge:
        # the forecast scorecard: on this kind of good, this far ahead, the forecast has not beaten "the price stays
        # put", so no day is known to be cheaper than today and nothing is gained by waiting for its dip
        out["no_edge"] = True
        call, say = "buy", "No edge: today's price"
        why = (f"{fmt(px['each'])}{' each' if buy > 1 else ''} today. The forecast has not beaten 'the price stays put' "
               "on this kind of good that far ahead, so no later day is known to be cheaper: buy when it suits you.")
    elif best is None:
        call, say, why = "wait", "Wait", "No forecast for it this run: look again tomorrow."
    elif px["each"] <= best[1]:
        call, say = "buy", "Buy now"
        why = (f"{fmt(px['each'])}{' each' if buy > 1 else ''} today: at or under the cheapest the forecast sees before "
               f"{_say(need)} (about {_about(best[1])} on {_say(day0 + timedelta(days=best[0]))}).")
    else:
        less = out.get("saving") or 0
        call, say = "wait", f"Wait until {_say(out['until'])}"
        why = (f"{fmt(px['each'])}{' each' if buy > 1 else ''} today. {then}: {_about(less)} less"
               + (f" for the {buy}." if buy > 1 else "."))
    if blocked and call == "buy":
        # mount first: the call a free purse would get is kept as a fact (`cheap_now`), never as an instruction, and
        # the need-by date does not change that (until riding is bought his gold goes to riding)
        word = _goal_word(blocked["name"])
        why = (f"You need it by {_say(need)}, and {word.lower()} comes first." if left <= 0
               else f"{why.rstrip('.')}. {word} comes first.")
        call, say = "wait", f"{word} first"
        out["cheap_now"] = True
    return dict(out, call=call, say=say, why=(why + held_words + thin_words).strip())


def _sum(lines: list[dict], pick, qty_key: str = "buy") -> int:
    return int(sum(int(ln.get(qty_key) or 0) * pick(ln) for ln in lines))


def _weeks(path: list[list[int]], day0: date) -> list[list]:
    """The kit's path a week at a time, counted back from its last day: [[day, cost, lo, hi], ...], oldest first."""
    if not path:
        return []
    by = {p[0]: p for p in path}
    last = path[-1][0]
    return [[_iso(day0 + timedelta(days=h)), *by[h][1:]] for h in sorted(range(last, 0, -7)) if h in by]


def _build_list(lst: dict, view, paths, day0: date, blocked: dict | None, by_name, held,
                bound: set[int] = frozenset(), no_edge: set[int] = frozenset()) -> dict:
    need, last = lst["need_by"], lst["need_by"] - timedelta(days=1)
    left = (last - day0).days
    lines = [_build_line(ln, lst, view, paths, day0, by_name, held, blocked, bound, no_edge) for ln in lst["lines"]]
    out = {"id": lst["id"], "name": lst["name"], "note": lst["note"], "need_by": _iso(need), "last_day": _iso(last),
           "days_left": left, "blocked": blocked, "lines": lines}
    live = [ln for ln in lines if ln["call"] != "past"]
    if not live:
        for ln in lines:
            ln.pop("path", None)
        return dict(out, state="past", call="past", kit=None, groups=[],
                    text={"headline": f"Its date ({_say(need)}) has passed.", "detail": ""})
    kit = [ln for ln in live if ln["kit"]]
    costed = [ln for ln in kit if "each" in ln]     # on the house: what he still buys of them is `priced`
    priced = [ln for ln in costed if ln["buy"]]
    k = {"lines": len(kit), "priced": len(costed),
         "missing": len([ln for ln in kit if ln["call"] in ("missing", "bound")]),
         "have": len([ln for ln in kit if ln["call"] == "have"]),
         "now": _sum(priced, lambda ln: ln["each"])}
    # the kit's path: one trip for every line due on the list's date, so the day that counts is the day their sum is
    # cheapest. A priced line without a forecast stays at today's price on every day (counted, not guessed).
    days = sorted({p[0] for ln in priced for p in ln.get("path") or [] if p[0] <= left})
    flat = [ln for ln in priced if not ln.get("path")]
    if days and len(flat) < len(priced):
        at = {id(ln): {p[0]: p for p in ln["path"]} for ln in costed if ln.get("path")}

        def total(h: int, col: int) -> int:
            return int(sum(ln["buy"] * (at[id(ln)][h][col] if h in at.get(id(ln), {}) else ln["each"]) for ln in priced))
        kit_path = [[h, total(h, 1), total(h, 2), total(h, 3)] for h in days]
        first, best, end = _cheap_days([(p[0], p[1]) for p in kit_path])
        on = next(p for p in kit_path if p[0] == best)
        k.update(best_day=_iso(day0 + timedelta(days=best)), best=on[1], lo=on[2], hi=on[3],
                 window=[_iso(day0 + timedelta(days=first)), _iso(day0 + timedelta(days=end))],
                 last=kit_path[-1][1], no_forecast=len(flat), weeks=_weeks(kit_path, day0))
        k["saving"] = k["now"] - k["best"]
        for ln in costed:                           # what each line costs on the kit's day (the one trip)
            p = at.get(id(ln), {}).get(best)
            ln["trip"] = _point(p, day0) if p else {"day": k["best_day"], "each": ln["each"], "lo": ln["each"], "hi": ln["each"]}
    for ln in live:
        if "trip" not in ln and ln.get("best"):     # a line with its own date is its own trip
            ln["trip"] = ln["best"]
    spikes = [ln for ln in priced if ln.get("spike")]
    own = [ln for ln in live if not ln["kit"] and ln["qty"] is not None]
    if not priced:
        call = "have" if kit and k["have"] == len(kit) else "own" if not kit and own else "none"
    elif left <= 0 or ("best" in k and k["now"] <= k["best"]):
        call = "buy"
    else:
        call = "wait"
    cheap_now = call == "buy"
    if blocked and call == "buy":
        call = "wait"

    def rank(g: str) -> tuple:                      # the known groups in their order, then any other by name
        return (GROUP_ORDER.index(g) if g in GROUP_ORDER else len(GROUP_ORDER), g)

    groups = []
    for g in sorted({ln["group"] for ln in live}, key=rank):
        rows = [ln for ln in live if ln["group"] == g]
        cnt = [ln for ln in rows if "each" in ln and ln["buy"]]
        row = {"group": g, "lines": len(rows), "priced": len([ln for ln in rows if "each" in ln]),
               "now": _sum(cnt, lambda ln: ln["each"])}
        if cnt and all(ln.get("trip") for ln in cnt):
            on = {ln["trip"]["day"] for ln in cnt}      # one day where the group is one trip (the kit's, or one line's own)
            row.update(best=_sum(cnt, lambda ln: ln["trip"]["each"]), lo=_sum(cnt, lambda ln: ln["trip"]["lo"]),
                       hi=_sum(cnt, lambda ln: ln["trip"]["hi"]), day=on.pop() if len(on) == 1 else None)
        groups.append(row)
    for ln in lines:                                # the day-by-day rows stay here: the page gets the kit's weeks
        ln.pop("path", None)
    out.update(state="open", call=call, kit=k, groups=groups)
    if cheap_now and blocked:
        out["cheap_now"] = True
    out["text"] = _list_text(out, need, left, spikes)
    return out


def _list_text(lst: dict, need: date, left: int, spikes: list[dict]) -> dict:
    """The list in two short texts: `headline` (the call) and `detail` (what it costs and when it is cheap)."""
    k, blocked, call = lst["kit"], lst["blocked"], lst["call"]
    word = _goal_word(blocked["name"]) if blocked else ""
    first = f"{word} comes first: buy nothing from this list yet." if blocked else ""
    if call == "have":
        return {"headline": "You hold everything on this list.", "detail": ""}
    if call == "own":
        return {"headline": first or "Each line here has its own date.", "detail": ""}
    if call == "none":
        nothing = "Nothing on this list is on the auction house yet."
        return {"headline": first or nothing, "detail": nothing if first else ""}
    bought = {ln["group"] for ln in lst["lines"] if ln["kit"] and ln.get("buy") and "each" in ln}     # the kit's groups
    parts = [f"{GROUP_WORD.get(g['group'], g['group'])} {fmt(g['now'])}" for g in lst["groups"]
             if g["now"] and g["group"] in bought]
    costs = f"What you still need costs about {fmt(k['now'])} today" + (f" ({', '.join(parts)})" if len(parts) > 1 else "") + "."
    its = "its price is" if len(spikes) == 1 else "their prices are"
    skip = f" Leave out {', '.join(ln['name'] for ln in spikes)} today: {its} a spike." if spikes else ""
    if left <= 0:
        head = f"{word} comes first. You need this by {_say(need)}." if blocked else f"Buy now: you need it by {_say(need)}."
        return {"headline": head, "detail": costs + skip}
    if "best" not in k:
        return {"headline": first or "No forecast this run: prices only.", "detail": costs + skip}
    best, (w0, w1) = k["best_day"], k["window"]
    rng = f"(likely {_about(k['lo'])} to {_about(k['hi'])})"
    if lst.get("cheap_now") or call == "buy":
        head = first or f"Buy now: no day before {_say(need)} is forecast cheaper."
        detail = (f"{costs} The forecast sees no cheaper day before {_say(need)}: about {_about(k['best'])} on "
                  f"{_say(best)} {rng}." + skip)
        return {"headline": head, "detail": detail}
    window = f"between {_say(w0)} and {_say(w1)}" if w0 != w1 else f"on {_say(w0)}"
    head = first or f"Wait: buy {window}."
    detail = (f"{costs} The forecast's cheapest day before {_say(need)} is {_say(best)}: about {_about(k['best'])} {rng}, "
              f"{_about(k['saving'])} less."
              + (f" From {_say(w0)} on it is within {WINDOW:.0%} of that." if w0 != best else ""))
    return {"headline": head, "detail": detail + skip}


# ------------------------------------------------------------------------------------------------ keeping score
def log_rows(store, built: dict, made: datetime) -> int:
    """Append today's row of every open list with a price to learn/shopping/<YYYY-MM>.jsonl, once per list per market
    day (the file is read to see what the day already has: a second run, or a union merge of two, adds nothing).
    Costs are for the list's full quantities, whatever he holds, so days compare. A call is the forecast's own: a
    "buy" that riding held back is logged as "buy" with `blocked` beside it. A list whose kit date has passed but
    has a line with a later date of its own still logs that line (no kit costs then). Returns rows appended."""
    day = built.get("day")
    if not day:
        return 0
    rel = f"{LOG}/{day[:7]}.jsonl"
    have = {(r.get("list"), r.get("day")) for r in store.read_jsonl(rel)}
    rows = []
    for lst in built.get("lists") or []:
        if lst.get("state") != "open" or (lst["id"], day) in have:
            continue
        lines = [ln for ln in lst["lines"] if "each" in ln and ln.get("qty")]
        if not lines:
            continue
        kit = [ln for ln in lines if ln["kit"]]
        k = lst["kit"] or {}
        row = {"day": day, "made": made.isoformat(timespec="seconds"), "list": lst["id"], "need_by": lst["need_by"],
               "last_day": lst["last_day"], "call": "buy" if lst.get("cheap_now") else lst["call"],
               "blocked": (lst.get("blocked") or {}).get("id"), "lines": [_log_line(ln) for ln in lines]}
        if kit:
            row["now"] = _sum(kit, lambda ln: ln["each"], "qty")
        if kit and k.get("best_day") and all(ln.get("trip") for ln in kit):
            row.update(best_day=k["best_day"], window=k["window"], best=_sum(kit, lambda ln: ln["trip"]["each"], "qty"),
                       lo=_sum(kit, lambda ln: ln["trip"]["lo"], "qty"), hi=_sum(kit, lambda ln: ln["trip"]["hi"], "qty"),
                       last=_sum(kit, lambda ln: (ln.get("last") or ln["trip"])["each"], "qty"))
        rows.append(row)
    return store.append_jsonl(rel, rows) if rows else 0


def _log_line(ln: dict) -> dict:
    row = {"item": ln["item"], "name": ln["name"], "qty": ln["qty"], "group": ln["group"], "kit": ln["kit"],
           "low": ln["low"], "typ": ln["typical"], "each": ln["each"], "call": "buy" if ln.get("cheap_now") else ln["call"]}
    if ln.get("best"):
        row.update(best_day=ln["best"]["day"], best=ln["best"]["each"], lo=ln["best"]["lo"], hi=ln["best"]["hi"])
    if ln.get("spike"):
        row["spike"] = ln["spike"]["x"]
    return row


def read_log(store, months: int = 12) -> list[dict]:
    """The logged rows, oldest first, one per list per market day (the first written wins)."""
    seen, out = set(), []
    for r in store.read_monthly(LOG, months):
        key = (r.get("list"), r.get("day"))
        if not r.get("list") or not r.get("day") or key in seen or not isinstance(r.get("lines"), list):
            continue
        seen.add(key)
        out.append(r)
    out.sort(key=lambda r: (str(r["day"]), str(r["list"])))
    return out


def _same_goods(then: dict, later: dict) -> tuple[int, int, int] | None:
    """(cost on the earlier day, cost on the later day, lines compared) for the earlier row's kit lines and
    quantities at each day's own prices; only lines priced on both days count. None when none is."""
    px = {ln.get("item"): ln.get("each") for ln in later.get("lines") or [] if isinstance(ln, dict)}
    a = b = n = 0
    for ln in then.get("lines") or []:
        if not isinstance(ln, dict) or not ln.get("kit") or not ln.get("qty") or not ln.get("each") or not px.get(ln.get("item")):
            continue
        a += int(ln["qty"]) * int(ln["each"])
        b += int(ln["qty"]) * int(px[ln["item"]])
        n += 1
    return (a, b, n) if n else None


def score(rows: Iterable[dict], list_id: str) -> dict | None:
    """How one list's earlier "wait" calls did, from its logged rows; None until a second day is logged.

    `so_far`: the same goods on the first day it said wait against the newest day ({since, day, then, now, saved}:
    `saved` above zero means waiting was cheaper). `due`: every "wait" call whose cheapest day has come, scored on the
    first logged day from that day (at most DUE_GRACE_DAYS late): {calls, paid (how many came out cheaper), saved (the
    mean), since (the first of those calls), days (the buy days they were scored on)}. The calls of one list mostly
    point at the same day, so `days` says how many outcomes stand behind them. `text`: one sentence for the page."""
    mine = sorted((r for r in rows if r.get("list") == list_id), key=lambda r: str(r.get("day")))
    waits = [r for r in mine if r.get("call") == "wait"]
    if len(mine) < 2 or not waits:
        return None
    newest = mine[-1]
    out: dict = {"logged": len(mine)}
    first = waits[0]
    if str(first["day"]) < str(newest["day"]):
        cmp_ = _same_goods(first, newest)
        if cmp_:
            out["so_far"] = {"since": first["day"], "day": newest["day"], "then": cmp_[0], "now": cmp_[1],
                             "saved": cmp_[0] - cmp_[1]}
    by_day = {str(r["day"]): r for r in mine}
    days = sorted(by_day)
    scored, buy_days, since = [], set(), None
    for r in waits:
        target = r.get("best_day")
        if not target or str(target) > str(newest["day"]) or str(target) <= str(r["day"]):
            continue
        limit = (date.fromisoformat(str(target)) + timedelta(days=DUE_GRACE_DAYS)).isoformat()
        at = next((d for d in days if str(target) <= d <= limit), None)
        cmp_ = _same_goods(r, by_day[at]) if at else None
        if cmp_:
            scored.append(cmp_[0] - cmp_[1])
            buy_days.add(at)
            since = since or str(r["day"])
    if scored:
        out["due"] = {"calls": len(scored), "paid": sum(1 for x in scored if x > 0),
                      "saved": int(round(sum(scored) / len(scored))), "since": since, "days": sorted(buy_days)}
    out["text"] = _score_text(out)
    return out if out.get("text") else None


def _score_text(sc: dict) -> str:
    due, far = sc.get("due"), sc.get("so_far")
    if due:
        n, paid, avg = due["calls"], due["paid"], due["saved"]
        # the day the goods were priced again: the day the call pointed at, or the first logged day after it
        by = f"by {_say(due['days'][0])}" if len(due["days"]) == 1 else "by the days it pointed at"
        if n == 1:
            head = f"It said wait on {_say(due['since'])}: {by} the same goods cost"
            return f"{head} {fmt(avg)} less." if avg > 0 else f"{head} {fmt(-avg)} more." if avg < 0 else f"{head} the same."
        head = f"It said wait on {n} days: {by} the same goods cost less on {paid} of them"
        return (f"{head}, {fmt(avg)} less on average." if avg > 0 else f"{head}, but {fmt(-avg)} more on average." if avg < 0
                else f"{head}, and the same on average.")
    if far:
        span = f"Since {_say(far['since'])} the same goods went from {fmt(far['then'])} to {fmt(far['now'])}"
        if far["saved"] > 0:
            return f"{span}: waiting has saved {fmt(far['saved'])} so far."
        if far["saved"] < 0:
            return f"{span}: waiting has cost {fmt(-far['saved'])} so far."
        return f"Since {_say(far['since'])} the same goods cost the same: {fmt(far['now'])}."
    return ""
