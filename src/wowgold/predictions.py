"""Long-horizon prediction cards: stated before, frozen, scored once after (research/predictions/README.md).

A card (`research/predictions/<id>.yaml`) asks one question about daily rows: one column, a base window and a target
window of market days, one measure (`log_change` = log(target / base), or `level` = log of the target's copper
price), read absolute or against the house's own price level (`control`). It gives the 10/50/90% quantiles on the
log scale (`level` cards give copper; the grader takes logs). This module loads and checks a card, computes its
values from a data branch, freezes it, scores it with the weighted interval score, and sums up the record.

How a window's value is read, per good and house:
  * a market day is VALID for a house when its coverage is `valid_day.hours_min` or more, and for an item when the
    item was listed in `valid_day.item_obs_min` or more of that day's snapshots (`obs`) with a price in the column.
    Coverage = the hours of the day the house was seen: the day's snapshots (the most `obs` of any item that day),
    never more than `hours_covered` nor 24. `hours_covered` alone can pass 24 (each snapshot counts the gap back to
    the one before, so a day's first snapshot reaches into the day before: 114 had 26.0 on Dec 3) and counts a gap of
    up to 6 h as measured although no price was seen in it (Dec 7: 22 h covered, 15 snapshots).
  * the window's value = the median of the column over the valid days, when there are `min_valid_days` or more;
    a short target window is extended once by `extend_days`, then the good drops out of that house.
  * the control (against: control) is server_lifecycle.rel_changes' control, copied here: on days valid for the
    house, every item with a price on 2 or more days of each window and a median of 20 or more units listed; the
    median of their log changes. Item `obs` is not applied to the control.
  * houses pool as the mean of the house values per good (as LC1 to LC4).

Scoring: WIS on the log scale (backtest.wis, one formula with the backtest's CRPS); the card's score against a
baseline = median over goods of log(WIS_card / WIS_baseline). Baselines: `no_change` (centre = no change, the card's
own spread), `no_change_spread` (centre = no change, +-frozen.baseline_spread; `baseline_spread: auto` is resolved at
freeze by `reference_spread`) and `priors` (what config/priors.yaml and calendar.yaml imply, computed once at freeze
by `priors_quantiles` and never at score time). Verdict against no_change: BEAT (< -0.05), TIE, LOST (> +0.05), or
VOID (reason).

Play calls (`kind: play_call`, scoring.md section 4): advice with an action, a default and named windows, priced on
the same daily rows of one house (`call_prices`), scored in gold by `grade_call`: the counterfactual value against the
default, the regret against the best window in hindsight, and the WIS of the call's ex-ante value forecast.
"""

from __future__ import annotations

import hashlib
import json
import math
import re
import subprocess
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

from .backtest import wis
from .research_stats import t_ppf
from .store import DAILY_COLUMNS, Store
from .universe import norm

GRADER = Path(__file__).resolve()
BASELINES = ("no_change", "no_change_spread", "priors")
NOT_YET = ("analog",)
CALL_RULES = ("buy_timing", "sell_timing")
SELL_CUT = 0.05        # the auction house's cut on a sale
CALL_MARGIN_G = 1.0    # GOOD above +1g against the default, BAD below -1g
CALL_MIN_G = 10.0      # only calls whose ex-ante median is 10g or more are issued (scoring.md section 4)
MARGIN = 0.05          # BEAT below -MARGIN, LOST above +MARGIN (log WIS ratio)
MIN_CLUSTERS = 16      # no record verdict but NOT YET before this many independent windows
# The record's rules (README rule 12; research/studies/2026-12-14-record-rules.md). "v1": the rules of Dec 14, 2026.
# "v2", pending the owner's decision: every card votes against no_change re-centred at the standstill level (a seen
# move earns nothing either way, REDTEAM-2026-12-14b S2), cards sharing a house and a freeze day are one cluster (S3),
# and SKILL SHOWN / NO SKILL are exclusive, with the pooled guard over clusters at the same standstill (S8).
# "v3", pending the owner's decision (research/studies/2026-12-15-record-grid.md): v2's vote and words; cards are one
# cluster when their spans (the base window's first day to the target window's last, its extension included) share
# a market day, whatever their goods and houses (every house and good moves with the game and the calendar, and a
# log change is the sum of the days between its windows); and the card factory's cards (`source: factory`,
# research/predictions/factory.yaml) are a record of their own beside the hand-written cards'. No card's grade
# depends on the rules: only `skill_vote`, `clusters` and `record` read them. The owner said yes to v3 and to the
# weekly factory cards from Jan 11, 2027 (Dec 14, 2026, docs/DECISIONS.md); v1 and v2 stay readable by name.
RECORD_RULES = "v3"
RECORD_RULE_SETS = ("v1", "v2", "v3")
TRACKS = ("hand", "factory")   # v3's two records; v1 and v2 read the hand-written cards only
SPAN_PAD_DAYS = 7              # a score file without `span` (none is written before v3): the target's end + this
CONTROL_MIN_LISTED, CONTROL_MIN_DAYS = 20, 2
PRICE_COLUMNS = [c for c in DAILY_COLUMNS if c not in ("day", "item", "obs", "hours_covered", "sold_sure")]


class CardError(ValueError):
    pass


# ------------------------------------------------------------------ dates
def _day(v) -> str:
    if isinstance(v, datetime):
        v = v.date()
    return date.fromisoformat(str(v)).isoformat()


def _when(v) -> datetime:
    t = v if isinstance(v, datetime) else datetime.fromisoformat(str(v).replace("Z", "+00:00"))
    return t if t.tzinfo else t.replace(tzinfo=timezone.utc)


def day_start(day: str) -> datetime:
    """A market day starts 10:00 UTC."""
    return datetime.fromisoformat(f"{day}T10:00:00+00:00")


def span(a: str, b: str) -> list[str]:
    d0, d1 = date.fromisoformat(a), date.fromisoformat(b)
    return [(d0 + timedelta(days=k)).isoformat() for k in range((d1 - d0).days + 1)]


def _plus(day: str, n: int) -> str:
    return (date.fromisoformat(day) + timedelta(days=n)).isoformat()


# ------------------------------------------------------------------ the card
def load_card(path: Path | str) -> dict:
    card = yaml.safe_load(Path(path).read_text(encoding="utf-8"))
    if not isinstance(card, dict):
        raise CardError(f"{path}: not a mapping")
    return card


def validate(card: dict) -> list[str]:
    """Every problem with a card, in plain words ([] when it is sound)."""
    p: list[str] = []
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]*", str(card.get("id") or "")):
        p.append("id: missing, or not letters, digits, '-', '_' and '.'")
    if card.get("kind", "prediction") == "play_call":
        return p + validate_call(card)
    if card.get("kind", "prediction") != "prediction":
        return p + [f"kind: {card.get('kind')!r} is neither prediction nor play_call"]
    for k in ("question", "reasoning", "decision"):
        if not str(card.get(k) or "").strip():
            p.append(f"{k}: required")
    if card.get("worth_10g") is None:
        p.append("worth_10g: required (yes/no, and why)")
    try:
        _day(card.get("stated"))
        dl = _when(card.get("freeze_deadline"))
        score_on = _day(card.get("score_on"))
    except (TypeError, ValueError):
        return p + ["stated, freeze_deadline, score_on: dates required (freeze_deadline as 2026-12-20T10:00Z)"]
    t = card.get("target")
    if not isinstance(t, dict):
        return p + ["target: required"]
    if not t.get("goods") or not isinstance(t.get("goods"), list):
        p.append("target.goods: a list of in-game names")
    if not t.get("houses") or not all(isinstance(h, int) for h in t.get("houses") or [None]):
        p.append("target.houses: a list of house ids")
    if t.get("column") not in PRICE_COLUMNS:
        p.append(f"target.column: one of {', '.join(PRICE_COLUMNS)}")
    if t.get("window_stat", "median") != "median":
        p.append("target.window_stat: only median")
    if t.get("measure") not in ("log_change", "level"):
        p.append("target.measure: log_change or level")
    if t.get("against") not in ("absolute", "control"):
        p.append("target.against: absolute or control")
    if t.get("measure") == "level" and (t.get("against") != "absolute" or len(t.get("goods") or []) != 1):
        p.append("target.measure level: one good, against absolute")
    vd, mv = t.get("valid_day") or {}, t.get("min_valid_days") or {}
    if not all(isinstance(vd.get(k), (int, float)) for k in ("hours_min", "item_obs_min")):
        p.append("target.valid_day: hours_min and item_obs_min, numbers")
    if not all(isinstance(mv.get(k), int) and mv.get(k) >= 1 for k in ("base", "target")):
        p.append("target.min_valid_days: base and target, whole numbers >= 1")
    if not isinstance(t.get("extend_days", 0), int) or t.get("extend_days", 0) < 0:
        p.append("target.extend_days: a whole number >= 0")
    try:
        b0, b1 = (_day(x) for x in t.get("base_window"))
        t0, t1 = (_day(x) for x in t.get("target_window"))
    except (TypeError, ValueError):
        return p + ["target.base_window and target.target_window: [first day, last day]"]
    if not (b0 <= b1 < t0 <= t1):
        p.append("windows: base first <= base last < target first <= target last")
    if dl < day_start(_plus(b1, 1)):
        p.append("freeze_deadline: before the base window closes")
    if dl >= day_start(t0):
        p.append("freeze_deadline: inside the target window")
    if score_on <= _plus(t1, int(t.get("extend_days", 0) or 0)):
        p.append("score_on: must come after the target window and its extension close")
    if not isinstance(card.get("horizon_days"), (int, float)) or card["horizon_days"] <= 0:
        p.append("horizon_days: a number of days")
    f = card.get("forecast") or {}
    q = [f.get(k) for k in ("q10", "q50", "q90")]
    if not all(isinstance(x, (int, float)) and math.isfinite(x) for x in q):
        p.append("forecast: q10, q50 and q90 are numbers")
    elif not (q[0] <= q[1] <= q[2] and q[0] < q[2]):
        p.append("forecast: q10 <= q50 <= q90 and q10 < q90")
    elif t.get("measure") == "level" and q[0] <= 0:
        p.append("forecast: a level card's quantiles are copper prices above 0")
    if f.get("p_up") is not None and not (isinstance(f["p_up"], (int, float)) and 0 <= f["p_up"] <= 1):
        p.append("forecast.p_up: a probability")
    bl = card.get("baselines") or []
    if not bl or not isinstance(bl, list):
        p.append("baselines: a list (no_change first)")
    for b in bl:
        name = next(iter(b)) if isinstance(b, dict) else b
        if name in NOT_YET:
            p.append(f"baselines: {name} is not implemented yet")
        elif name not in BASELINES:
            p.append(f"baselines: unknown {name!r}")
    if "no_change" not in bl:
        p.append("baselines: no_change is required (the verdict is read against it)")
    if "no_change_spread" in bl or "priors" in bl:
        s = card.get("baseline_spread", (card.get("frozen") or {}).get("baseline_spread"))
        if s != "auto" and (not isinstance(s, (int, float)) or s <= 0):
            p.append("baseline_spread: required by no_change_spread and priors (half-width on the log scale, > 0, "
                     "or auto)")
    return p


def _window(v) -> tuple[str, str]:
    a, b = (_day(x) for x in v)
    if a > b:
        raise ValueError("window ends before it starts")
    return a, b


def call_windows(card: dict) -> dict[str, tuple[str, str]]:
    """A play call's windows by name: call, default, then the alternatives."""
    alts = card.get("alternatives") or {}
    return {"call": _window(card["call_window"]), "default": _window(card["default_window"]),
            **{str(k): _window(v) for k, v in alts.items()}}


def validate_call(card: dict) -> list[str]:
    """A play call's problems (scoring.md section 4): the same dates and freeze rules as a card, one house."""
    p: list[str] = []
    for k in ("call", "default", "reasoning"):
        if not str(card.get(k) or "").strip():
            p.append(f"{k}: required")
    if card.get("value_rule") not in CALL_RULES:
        p.append(f"value_rule: one of {', '.join(CALL_RULES)}")
    q = card.get("quantities")
    if not isinstance(q, dict) or not q or not all(isinstance(v, (int, float)) and v > 0 for v in q.values()):
        p.append("quantities: {item: quantity above 0}")
    if not isinstance(card.get("house"), int):
        p.append("house: one house id")
    if card.get("column", "min_med") not in PRICE_COLUMNS:
        p.append(f"column: one of {', '.join(PRICE_COLUMNS)}")
    vd = card.get("valid_day") or {}
    if not all(isinstance(vd.get(k), (int, float)) for k in ("hours_min", "item_obs_min")):
        p.append("valid_day: hours_min and item_obs_min, numbers")
    if not isinstance(card.get("min_valid_days"), int) or card["min_valid_days"] < 1:
        p.append("min_valid_days: a whole number >= 1 (every window)")
    if not isinstance(card.get("extend_days", 0), int) or card.get("extend_days", 0) < 0:
        p.append("extend_days: a whole number >= 0")
    if card.get("alternatives") is not None and not isinstance(card.get("alternatives"), dict):
        p.append("alternatives: {name: [first day, last day]}")
    elif set(map(str, card.get("alternatives") or {})) & {"call", "default", "base"}:
        p.append("alternatives: call, default and base are the call's own windows, not alternatives' names")
    e = card.get("ex_ante") or {}
    x = [e.get(k) for k in ("q10", "q50", "q90")]
    if not all(isinstance(v, (int, float)) and math.isfinite(v) for v in x):
        p.append("ex_ante: q10, q50 and q90 in gold, numbers")
    elif not (x[0] <= x[1] <= x[2] and x[0] < x[2]):
        p.append("ex_ante: q10 <= q50 <= q90 and q10 < q90")
    elif x[1] < CALL_MIN_G:
        p.append(f"ex_ante.q50: under {CALL_MIN_G:g}g: a plan line, not a call")
    try:
        _day(card.get("stated"))
        dl = _when(card.get("freeze_deadline"))
        score_on, decided = _day(card.get("score_on")), _day(card.get("decision_date"))
        b0, b1 = _window(card.get("base_window"))
        wins = call_windows(card)
    except (TypeError, ValueError, AttributeError, KeyError):
        return p + ["stated, freeze_deadline, score_on, decision_date: dates; base_window, call_window, "
                    "default_window (and each alternative): [first day, last day]"]
    first = min(w[0] for w in wins.values())
    last = _plus(max(w[1] for w in wins.values()), int(card.get("extend_days", 0) or 0))
    if not b1 < decided <= first:
        p.append("dates: base window < decision_date <= every window's first day")
    if dl < day_start(_plus(b1, 1)):
        p.append("freeze_deadline: before the base window closes")
    if dl > day_start(decided):
        p.append("freeze_deadline: after the decision date")
    if score_on <= last:
        p.append("score_on: must come after every window and its extension close")
    if card.get("followed", "unknown") != "unknown":
        p.append("followed: unknown (the grader does not read the addon log yet)")
    return p


def check_card(card: dict) -> dict:
    p = validate(card)
    if p:
        raise CardError("; ".join(p))
    return card


def resolve_goods(names: list, meta: dict[int, dict]) -> dict[str, int]:
    """In-game name -> item id as server_lifecycle.name_ids does (the lowest id where two share a name); a number is
    taken as an id."""
    ids: dict[str, int] = {}
    for i, m in sorted(meta.items()):
        if m.get("name") and not m.get("missing"):
            ids.setdefault(norm(m["name"]), int(i))
    out, unknown = {}, []
    for n in names:
        if isinstance(n, int):
            out[str(n)] = n
        elif norm(str(n)) in ids:
            out[str(n)] = ids[norm(str(n))]
        else:
            unknown.append(str(n))
    if unknown:
        raise CardError(f"unknown item names: {', '.join(unknown)}")
    return out


# ------------------------------------------------------------------ windows
def coverage(d: pd.DataFrame) -> pd.Series:
    """Hours seen per market day of one house: snapshots (most `obs`), capped by `hours_covered` and 24."""
    g = d.groupby("day")
    hc = pd.to_numeric(g["hours_covered"].max(), errors="coerce").fillna(0)
    return np.minimum(np.minimum(g["obs"].max().astype(float), hc), 24.0)


def valid_house_days(d: pd.DataFrame, hours_min: float, column: str = "min_med") -> pd.DataFrame:
    """A house's rows on the days its coverage reaches `hours_min`, priced in `column`."""
    cov = coverage(d)
    ok = set(cov[cov >= hours_min].index)
    return d[d["day"].isin(ok) & (pd.to_numeric(d[column], errors="coerce") > 0)]


def window_value(d: pd.DataFrame, items, days: list[str], column: str, item_obs_min: float,
                 min_days: int) -> dict[int, float]:
    """Median of `column` over a window's valid days per item, for items with `min_days` or more (d: valid house days)."""
    w = d[d["day"].isin(days) & d["item"].isin(list(items)) & (d["obs"] >= item_obs_min)]
    g = w.groupby("item")[column]
    n, med = g.count(), g.median()
    return {int(i): float(med[i]) for i in med.index if n[i] >= min_days}


def window_price(d: pd.DataFrame, days: list[str], column: str = "min_med", min_listed: float = CONTROL_MIN_LISTED,
                 min_days: int = CONTROL_MIN_DAYS) -> pd.Series:
    """server_lifecycle.window_price: the window's median per item, where 2+ days are priced and 20+ units listed."""
    w = d[d["day"].isin(days)]
    g = w.groupby("item")
    p = g[column].median()
    ok = (g[column].count() >= min_days) & (g["qty_avg"].median() >= min_listed)
    return p[ok]


def control_change(d: pd.DataFrame, w0: list[str], w1: list[str], column: str = "min_med") -> float:
    """The house's own price level: the median log change of every item priced in both windows (d: valid days)."""
    ctrl = (np.log(window_price(d, w1, column)) - np.log(window_price(d, w0, column))).dropna()
    return float(ctrl.median()) if len(ctrl) else float("nan")


def house_values(store: Store, card: dict, ids: dict[str, int]) -> dict:
    """Base and target values per house and good from the data branch, the control per house, and what dropped."""
    t = card["target"]
    col, vd, mv = t["column"], t["valid_day"], t["min_valid_days"]
    base = span(*(_day(x) for x in t["base_window"]))
    t0, t1 = (_day(x) for x in t["target_window"])
    target, longer = span(t0, t1), span(t0, _plus(t1, int(t.get("extend_days", 0) or 0)))
    out: dict = {"base": {}, "target": {}, "control": {}, "extended": {}, "short": []}
    for h in t["houses"]:
        d = valid_house_days(store.load_daily(int(h)), vd["hours_min"], col)
        b = window_value(d, ids.values(), base, col, vd["item_obs_min"], mv["base"])
        x = window_value(d, ids.values(), target, col, vd["item_obs_min"], mv["target"])
        if len(longer) > len(target):
            more = window_value(d, ids.values(), longer, col, vd["item_obs_min"], mv["target"])
            for i in set(more) - set(x):
                x[i] = more[i]
                out["extended"].setdefault(str(h), []).append(i)
        out["base"][str(h)], out["target"][str(h)] = b, x
        out["short"] += [f"{n} on {h}: {w} window short" for n, i in ids.items()
                         for w, v in (("base", b), ("target", x)) if i not in v]
        if t["against"] == "control":
            out["control"][str(h)] = control_change(d, base, longer if out["extended"].get(str(h)) else target, col)
    return out


def seen_until(card: dict) -> str:
    """The last market day that had closed when the card was frozen (`frozen.at`; a market day closes 10:00 UTC the
    next day), never before the base window's last day; the base window's last day for a card without `frozen.at`."""
    end = _day(card["target"]["base_window"][1])
    at = (card.get("frozen") or {}).get("at")
    if not at:
        return end
    closed = ((_when(at) - timedelta(hours=10)).date() - timedelta(days=1)).isoformat()
    return max(end, closed)


def standstill_values(store: Store, card: dict, ids: dict[str, int]) -> tuple[str, dict]:
    """The price of each good on its last valid day from the base window's start to the last market day closed at the
    freeze (`seen_until`), per house: what the forecaster saw when the card was frozen. Scored as an outcome it says
    whether a card's verdict needed any move after the freeze. Before Dec 14, 2026 (REDTEAM-2026-12-14b.md S1) it
    read the base window's last valid day, which for a base that ends days before the freeze (Dec 2-6, frozen Dec 14)
    missed the moves the forecaster had watched in between."""
    t = card["target"]
    col, vd = t["column"], t["valid_day"]
    base = span(_day(t["base_window"][0]), seen_until(card))
    out, last = {}, base[0]
    for h in t["houses"]:
        d = valid_house_days(store.load_daily(int(h)), vd["hours_min"], col)
        d = d[d["day"].isin(base) & d["item"].isin(list(ids.values())) & (d["obs"] >= vd["item_obs_min"])]
        d = d.sort_values("day").groupby("item").last()
        out[str(h)] = {int(i): float(v) for i, v in d[col].items()}
        last = max([last, *d["day"].astype(str)])
    return last, out


def require_data(store: Store, houses, day: str, what: str) -> None:
    """Refuse while a house's daily rows end before `day`: a day is written when it closes, so a stale data checkout
    or a day not closed yet would read as days the house was not seen (a window short, a card VOID for good)."""
    short = []
    for h in houses:
        days = store.load_daily(int(h))["day"]
        last = str(days.max()) if len(days) else None
        if last is None or last < day:
            short.append(f"{h} (last day {last})")
    if short:
        raise CardError(f"the data branch ends before {day} on house {', '.join(short)}: {what} reads days not closed "
                        f"or not fetched yet; fetch the data branch, or wait for the day to close")


# ------------------------------------------------------------------ scoring
def coverage_word(q10: float, q90: float, y: float) -> str:
    return "below q10" if y < q10 else "above q90" if y > q90 else "inside"


def verdict(score: float) -> str:
    return "BEAT" if score < -MARGIN else "LOST" if score > MARGIN else "TIE"


def outcomes(card: dict, ids: dict[str, int], base: dict, target: dict, control: dict) -> tuple[dict, dict]:
    """Per good: the measured outcome y and the no-change centre, both on the log scale, pooled over houses as the
    mean of house values. base and target: {house: {item: value}}; control: {house: log change}."""
    t = card["target"]
    ys, centres = {}, {}
    for name, i in ids.items():
        yh, ch = [], []
        for h in map(str, t["houses"]):
            b, x = base.get(h, {}).get(i), target.get(h, {}).get(i)
            c = control.get(h, 0.0) if t["against"] == "control" else 0.0
            if not b or not x or not math.isfinite(c):
                continue
            if t["measure"] == "level":
                yh.append(math.log(x))
                ch.append(math.log(b))
            else:
                yh.append(math.log(x) - math.log(b) - c)
                ch.append(0.0)
        if yh:
            ys[name], centres[name] = float(np.mean(yh)), float(np.mean(ch))
    return ys, centres


def grade(card: dict, ys: dict[str, float], centres: dict[str, float] | None = None) -> dict:
    """Score a card from its per-good outcomes (pure: no data, no files). Goods missing from ys did not score."""
    t, f = card["target"], card["forecast"]
    goods = [str(g) for g in t["goods"]]
    centres = centres or {g: 0.0 for g in ys}
    q = [f["q10"], f["q50"], f["q90"]]
    if t["measure"] == "level":
        q = [math.log(v) for v in q]
    scored = [g for g in goods if g in ys]
    res: dict = {"goods_scored": len(scored), "goods": len(goods)}
    if not scored or 2 * len(scored) < len(goods):
        reason = f"{len(scored)} of {len(goods)} goods scored"
        return {**res, "verdict": "VOID", "reason": reason, "coverage": None, "line": f"VOID ({reason})"}
    fz = card.get("frozen") or {}
    spread = fz.get("baseline_spread", card.get("baseline_spread"))
    per, ratios = {}, {b: [] for b in card["baselines"] if b in BASELINES}
    for g in scored:
        y, c = ys[g], centres[g]
        w = float(wis(*q, y))
        row = {"y": round(y, 6), "wis": round(w, 6), "coverage": coverage_word(q[0], q[2], y)}
        for b in ratios:
            m = c if t["measure"] == "level" else 0.0
            shift = m - q[1]           # 0 when the card's median is no change, so the two WIS are equal exactly
            if b == "no_change":
                bq = tuple(x + shift for x in q)
            elif b == "priors":        # the log changes frozen at freeze, around the base (never recomputed here)
                bq = tuple(m + float(x) for x in fz["priors"][g])
            else:
                bq = (m - spread, m, m + spread)
            wb = float(wis(*bq, y))
            row[f"wis_{b}"] = round(wb, 6)
            ratios[b].append(math.log(w / wb))   # both > 0: q10 < q90 gives every WIS a width term
        if f.get("p_up") is not None:
            row["brier"] = round((f["p_up"] - float(y > c)) ** 2, 6)
        per[g] = row
    res["per_good"] = per
    res["scores"] = {b: float(np.median(v)) for b, v in ratios.items()}
    res["verdict"] = verdict(res["scores"]["no_change"])
    ymed = float(np.median([ys[g] for g in scored]))
    res["coverage"] = coverage_word(q[0], q[2], ymed)
    if f.get("p_up") is not None:
        res["brier"] = float(np.mean([per[g]["brier"] for g in scored]))
    others = "; ".join(f"{b} {v:+.3f}" for b, v in res["scores"].items() if b != "no_change")
    res["line"] = f"{res['verdict']} {res['coverage']} (no_change {res['scores']['no_change']:+.3f}" + \
        (f"; {others})" if others else ")")
    return res


def recentred(card: dict, ys: dict[str, float], still: dict[str, float]) -> dict:
    """Per good scored: the WIS at the outcome y of no_change re-centred at the standstill level s (the price seen at
    the freeze, on the outcome's scale): the card's own band moved so that its median is s, and, where the card
    carries it, no_change_spread around s (s +- frozen.baseline_spread). The record's vote and guard under v2 read
    them (pure: no data, no files; the card's grade never does)."""
    t, f = card["target"], card["forecast"]
    q = [f["q10"], f["q50"], f["q90"]]
    if t["measure"] == "level":
        q = [math.log(v) for v in q]
    fz = card.get("frozen") or {}
    spread = fz.get("baseline_spread", card.get("baseline_spread"))
    out = {}
    for g in (str(x) for x in t["goods"]):
        if g not in ys or g not in still:
            continue
        y, m = ys[g], still[g]
        row = {"y": round(m, 6), "wis_no_change": round(float(wis(*(x - q[1] + m for x in q), y)), 6)}
        if "no_change_spread" in card["baselines"] and isinstance(spread, (int, float)):
            row["wis_no_change_spread"] = round(float(wis(m - spread, m, m + spread, y)), 6)
        out[g] = row
    return out


def score_record(card: dict, ys: dict[str, float], still: dict[str, float], centres: dict[str, float] | None = None,
                 still_day: str | None = None, still_centres: dict[str, float] | None = None) -> dict:
    """The part of a score file the record reads, from per-good outcomes `ys` and standstill outcomes `still` (pure:
    `score` writes it with the data's numbers; the study and the tests call it with simulated ones)."""
    t, fz = card["target"], card.get("frozen") or {}
    g0 = grade(card, still, still_centres if still_centres is not None else centres)
    ids = fz.get("ids") or {}
    return {"id": card["id"], "target_window": [_day(x) for x in t["target_window"]],
            "base_window": [_day(x) for x in t["base_window"]],
            "items": sorted(int(v) for v in ids.values()) if ids else sorted(str(g) for g in t["goods"]),
            "houses": list(t["houses"]), "frozen_at": fz.get("at"), "source": card.get("source", "hand"),
            "span": [_day(t["base_window"][0]), _plus(_day(t["target_window"][1]), int(t.get("extend_days", 0) or 0))],
            "standstill": {"from": still_day or seen_until(card), "verdict": g0["verdict"], "line": g0["line"],
                           "per_good": recentred(card, ys, still)},
            **grade(card, ys, centres)}


def _rules(rules: str | None) -> str:
    r = rules or RECORD_RULES
    if r not in RECORD_RULE_SETS:
        raise ValueError(f"record rules {r!r}: one of {', '.join(RECORD_RULE_SETS)}")
    return r


RECORD_LEVEL = 0.95     # the record's two-sided interval (Dec 14 red team, R10: the t-test is proven conservative to ~8%)


def cluster_t(values, level: float = RECORD_LEVEL) -> dict:
    """The Ibragimov-Mueller t-interval on cluster means (K - 1 degrees of freedom)."""
    v = np.asarray(values, float)
    k = len(v)
    if k < 2:
        return {"k": k, "mean": float(v.mean()) if k else None, "ci": None}
    half = t_ppf(0.5 + level / 2, k - 1) * float(v.std(ddof=1)) / math.sqrt(k)
    return {"k": k, "mean": float(v.mean()), "ci": [float(v.mean() - half), float(v.mean() + half)]}


def skill_vote(s: dict, rules: str | None = None) -> float:
    """A card's vote in the record. v1: its score against no_change, except that a BEAT that standing still at the last
    valid day seen at the freeze (`standstill_values`) also earns counts as 0 (a TIE): the forecaster had already seen
    that move (R8). v2: the median over goods of log(WIS_card / WIS of no_change re-centred at the standstill level),
    so a seen move earns nothing either way (REDTEAM-2026-12-14b S2); a score without the standstill per good (none was
    written before v2) votes as under v1. v3 votes as v2."""
    if _rules(rules) in ("v2", "v3"):
        sp, per = (s.get("standstill") or {}).get("per_good") or {}, s.get("per_good") or {}
        r = [math.log(per[g]["wis"] / sp[g]["wis_no_change"]) for g in per if g in sp]
        if r:
            return float(np.median(r))
    v = float(s["scores"]["no_change"])
    if s["verdict"] == "BEAT" and (s.get("standstill") or {}).get("verdict") == "BEAT":
        return 0.0
    return v


def freeze_day(s: dict) -> str | None:
    """The market day in which a scored card was frozen (`frozen_at`; a market day starts 10:00 UTC)."""
    at = s.get("frozen_at")
    return (_when(at) - timedelta(hours=10)).date().isoformat() if at else None


def card_span(s: dict) -> tuple[str, str]:
    """A scored card's span: the first day of its base window to the last of its target window and extension (the
    days whose moves make its outcome). A score file written before v3 has no `span`: its target window's end plus
    SPAN_PAD_DAYS stands in (longer than any extension, so it can only join more)."""
    if s.get("span"):
        return _day(s["span"][0]), _day(s["span"][1])
    return _day(s["base_window"][0]), _plus(_day(s["target_window"][1]), SPAN_PAD_DAYS)


def _span_groups(scores: list[dict]) -> list[list[int]]:
    """v3: one cluster per run of cards whose spans share a market day (and per track). Sorted by start, a card joins
    the open run when it starts on or before the run's last day: the connected components of the overlap graph."""
    groups: list[list[int]] = []
    for tr in TRACKS:
        idx = sorted((i for i, s in enumerate(scores) if s.get("source", "hand") == tr), key=lambda i: card_span(scores[i]))
        end = None
        for i in idx:
            a, b = card_span(scores[i])
            if end is not None and a <= end:
                groups[-1].append(i)
                end = max(end, b)
            else:
                groups.append([i])
                end = b
    return [sorted(g) for g in groups]


def cluster_groups(scores: list[dict], rules: str | None = None) -> list[list[int]]:
    """The record's clusters as lists of indices into `scores` (`clusters`)."""
    r = _rules(rules)
    if r == "v3":
        return _span_groups(scores)
    v2 = r == "v2"
    parent = list(range(len(scores)))

    def root(i):
        while parent[i] != i:
            i = parent[i]
        return i
    for i, a in enumerate(scores):
        for j in range(i):
            b = scores[j]
            overlap = a["target_window"][0] <= b["target_window"][1] and b["target_window"][0] <= a["target_window"][1]
            shared_good = set(a["items"]) & set(b["items"])
            same_base = a.get("base_window") is not None and a.get("base_window") == b.get("base_window")
            shared_house = set(a["houses"]) & set(b["houses"])
            same_day = v2 and freeze_day(a) is not None and freeze_day(a) == freeze_day(b)
            if overlap and (shared_good or shared_house) or same_base and shared_good and shared_house or \
                    same_day and shared_house:
                parent[root(i)] = root(j)
    groups: dict[int, list[int]] = {}
    for i in range(len(scores)):
        groups.setdefault(root(i), []).append(i)
    return list(groups.values())


def clusters(scores: list[dict], rules: str | None = None) -> list[float]:
    """One window, one vote: cards whose target windows overlap and that share a good or a house are one cluster, and
    so are cards that share a good on a house and the same base window (a base read on a moving day moves them all the
    same way, R6). Under v2 so are cards that share a house and a freeze day (one forecaster, one day, one price
    level: REDTEAM-2026-12-14b S3). Under v3 cards are one cluster when their spans share a market day, whatever their
    goods and houses, and the card factory's cards cluster apart from the hand-written ones (`_span_groups`). A
    cluster is worth the mean of its cards' votes (`skill_vote`)."""
    return [float(np.mean([skill_vote(scores[i], rules) for i in g])) for g in cluster_groups(scores, rules)]


def _binom_range(n: int, p: float) -> list[int]:
    cdf, lo, hi = 0.0, None, n
    for k in range(n + 1):
        cdf += math.comb(n, k) * p ** k * (1 - p) ** (n - k)
        if lo is None and cdf >= 0.05:
            lo = k
        if cdf >= 0.95:
            hi = k
            break
    return [lo or 0, hi]


def pooled_clusters(live: list[dict], groups: list[list[int]]) -> float | None:
    """v2's guard: log(sum over clusters of the cards' mean WIS / the same for no_change_spread re-centred at the
    standstill level), each cluster the mean of its cards that carry the baseline (None when no card does)."""
    num, den = 0.0, 0.0
    for g in groups:
        pairs = []
        for i in g:
            per, sp = live[i].get("per_good") or {}, (live[i].get("standstill") or {}).get("per_good") or {}
            base = {k: (sp.get(k) or {}).get("wis_no_change_spread", per[k].get("wis_no_change_spread"))
                    for k in per}
            if per and all(v is not None for v in base.values()):
                pairs.append((np.mean([r["wis"] for r in per.values()]), np.mean(list(base.values()))))
        if pairs:
            num += float(np.mean([a for a, _ in pairs]))
            den += float(np.mean([b for _, b in pairs]))
    return float(math.log(num / den)) if den > 0 else None


def record(scores: list[dict], rules: str | None = None) -> dict:
    """The record over scored cards: void rate, coverage counts, the cluster t-interval and the record's word, under
    the record's rules (`RECORD_RULES` unless `rules` names a set). The hand-written cards make the record; the card
    factory's (`source: factory`) are read only under v3, as a record of their own under `tracks` (v3 also gives the
    hand-written cards' record there, the same as the top level)."""
    rules = _rules(rules)
    hand = [s for s in scores if s.get("source", "hand") != "factory"]
    out = _record(hand, rules)
    if rules == "v3":
        fac = [s for s in scores if s.get("source", "hand") == "factory"]
        out["tracks"] = {"hand": {k: v for k, v in out.items()}, "factory": _record(fac, rules)}
    return out


def _record(scores: list[dict], rules: str) -> dict:
    live = [s for s in scores if s["verdict"] != "VOID"]
    groups = cluster_groups(live, rules)
    ct = cluster_t([float(np.mean([skill_vote(live[i], rules) for i in g])) for g in groups])
    n = len(live)
    cov = {w: sum(s["coverage"] == w for s in live) for w in ("below q10", "inside", "above q90")}
    pooled = {}
    for b in BASELINES:          # log(sum of each card's mean WIS / the same for the baseline): proper in the band
        pairs = [(np.mean([r["wis"] for r in s["per_good"].values()]),
                  np.mean([r[f"wis_{b}"] for r in s["per_good"].values()])) for s in live
                 if s.get("per_good") and all(f"wis_{b}" in r for r in s["per_good"].values())]
        if pairs:
            pooled[b] = float(math.log(sum(a for a, _ in pairs) / sum(c for _, c in pairs)))
    word, extra = "NOT YET", {}
    if rules in ("v2", "v3"):
        extra["pooled_clusters"] = pooled_clusters(live, groups)
    if ct["k"] >= MIN_CLUSTERS and ct["ci"]:
        lo, hi = ct["ci"]
        if rules == "v1":
            # skill needs both readings: the cluster interval below 0 against no_change (the direction) and the
            # pooled WIS below the fixed-width baseline where the cards carry one (proper in the band's width, R3)
            fixed_ok = pooled.get("no_change_spread", -1.0) < 0
            word = "SKILL SHOWN" if hi < 0 and fixed_ok else "NO SKILL" if lo > -MARGIN else "NOT YET"
        else:
            # exclusive (S8): SKILL SHOWN = interval below 0 and the cluster-pooled WIS below no_change_spread at the
            # standstill level; NO SKILL = interval above -MARGIN and reaching 0; NOT YET otherwise
            fixed_ok = (extra["pooled_clusters"] if extra["pooled_clusters"] is not None else -1.0) < 0
            word = "SKILL SHOWN" if hi < 0 and fixed_ok else "NO SKILL" if lo > -MARGIN and hi >= 0 else "NOT YET"
    still = sum(s["verdict"] == "BEAT" and (s.get("standstill") or {}).get("verdict") == "BEAT" for s in live)
    return {"rules": rules, **extra, "standstill_beats": still, "cards": len(scores), "void": len(scores) - n, "pooled": pooled, "void_rate": round((len(scores) - n) / len(scores), 3)
            if scores else None, "coverage": cov,
            "coverage_expected_90pct": {"below q10": _binom_range(n, 0.1), "inside": _binom_range(n, 0.8),
                                        "above q90": _binom_range(n, 0.1)} if n else None,
            "clusters": ct, "word": word}


# ------------------------------------------------------------------ the baselines' numbers, fixed at freeze
def reference_spread(store: Store, items, houses, horizon_days: float, column: str = "min_med",
                     hours_min: float = 18, item_obs_min: float = 0, until: str | None = None,
                     min_pairs: int = 20, since: str | None = None) -> dict:
    """The reference class's honest width: the symmetric 10/90 half-width, (q90 - q10) / 2, of the log changes of
    these goods over `horizon_days` market days in the archive (daily rows of valid days, every house and good pooled,
    days up to `until`). While the archive is too short for that horizon (fewer than `min_pairs` day pairs), the
    longest shorter horizon h that has them is used and the width is scaled by sqrt(horizon / h), the random walk's
    growth: an assumption, stated in the result (`h_days`, `scale`). Day-to-day changes of daily medians are a little
    noisier than a card's window medians, so the width leans wide. `since`: only days from it (the card factory's
    trailing window, so its band follows the market's current volatility: research/studies/2026-12-15-record-grid.md);
    None, as `freeze` calls it, reads the whole archive."""
    series = []
    for h in houses:
        d = valid_house_days(store.load_daily(int(h)), hours_min, column)
        d = d[d["item"].isin([int(i) for i in items]) & (d["obs"] >= item_obs_min)]
        if until:
            d = d[d["day"] <= until]
        if since:
            d = d[d["day"] >= since]
        for _, g in d.groupby("item"):
            series.append(pd.Series(np.log(pd.to_numeric(g[column]).to_numpy(float)),
                                    index=pd.to_datetime(g["day"])).sort_index())

    def changes(k: int) -> np.ndarray:
        out = [(x.set_axis(x.index - pd.Timedelta(days=k)) - x).dropna().to_numpy() for x in series]
        return np.concatenate(out) if out else np.array([])
    horizon = max(1, int(round(horizon_days)))
    for k in range(horizon, 0, -1):
        ch = changes(k)
        if len(ch) >= min_pairs:
            break
    else:
        raise CardError(f"reference spread: fewer than {min_pairs} day pairs of these goods at any horizon")
    q10, q90 = (float(x) for x in np.quantile(ch, [0.1, 0.9]))
    scale = math.sqrt(horizon_days / k)
    return {"half_width": round((q90 - q10) / 2 * scale, 6), "h_days": k, "scale": round(scale, 4),
            "pairs": int(len(ch)), "q10_h": round(q10, 6), "q90_h": round(q90, 6), "until": until}


def _mid(window) -> datetime:
    a, b = (_day(x) for x in window)
    return day_start(a) + (day_start(_plus(b, 1)) - day_start(a)) / 2


def priors_quantiles(card: dict, ids: dict[str, int], meta: dict[int, dict], config: Path, spread: float) -> dict:
    """What the project's own assumptions imply for each good, from the base window's midpoint to the target's: the
    tag drift of config/priors.yaml (`Priors.weekly_drift`, clamped as the forecast clamps it, early/late switching
    by the weeks since launch, summed day by day) plus the change of the event effect (`item_effect`) between the two
    midpoints, with the events forecast_items would see at each (60 days back, 30 ahead; recurring ones only with
    settings forecast.recurring_events and a prior for their type). The market's own drift is measured, not assumed,
    and is left out. The band: +-sqrt(spread^2 + (1.2816 x band_scale x sd)^2), where spread is the card's frozen
    baseline_spread and sd the forecast's uncertainty of the event effect's change (`effect_change_sd`); the
    forecast's other band terms need an item's live volatility and are replaced by the spread.
    Returns {"priors": {good: [q10, q50, q90]} (log changes), "detail": {...}}; computed once at freeze."""
    from .calendar import Calendar
    from .config import load_yaml
    from .forecast import BAND_SCALE, DAY, Priors, effect_change_sd, event_types_of, item_effect
    from .pipeline import LAUNCH
    from .universe import Universe
    config = Path(config)
    priors, cal = Priors.load(config / "priors.yaml"), Calendar.load(config / "calendar.yaml")
    universe = Universe.load(config / "universe.yaml")
    universe.resolve(meta, prefer=ids.values())
    recurring = bool(((load_yaml(config / "settings.yaml", {}) or {}).get("forecast") or {}).get("recurring_events"))
    t = card["target"]
    t0, t1 = _mid(t["base_window"]), _mid(t["target_window"])

    def events(a: datetime, b: datetime):
        return [e for e in cal.occurrences(a - timedelta(days=60), b + timedelta(days=30), include_recurring=recurring)
                if not e.recurring or any(priors.tag_profiles(x) for x in event_types_of(e))]
    out, detail = {}, {"from": t0.isoformat(), "to": t1.isoformat(), "spread": spread, "band_scale": BAND_SCALE,
                       "priors_sha256": sha256(config / "priors.yaml"),
                       "calendar_sha256": sha256(config / "calendar.yaml"), "goods": {}}
    for name, i in ids.items():
        tags = universe.tags_for(int(i), meta)
        drift, x = 0.0, t0
        while x < t1:
            step = min(t1, x + timedelta(days=1))
            weeks = max(0.0, (x - LAUNCH).total_seconds() / (7 * DAY))
            drift += priors.weekly_drift(tags, weeks) * (step - x).total_seconds() / (7 * DAY)
            x = step
        e0, e1 = item_effect(tags, events(t0, t0), priors, t0)[0], item_effect(tags, events(t1, t1), priors, t1)[0]
        sd = effect_change_sd(tags, events(t0, t1), priors, t0, t1)
        half = math.sqrt(spread ** 2 + (1.2816 * BAND_SCALE * sd) ** 2)
        mu = drift + e1 - e0
        out[name] = [round(mu - half, 6), round(mu, 6), round(mu + half, 6)]
        detail["goods"][name] = {"tags": sorted(tags), "drift": round(drift, 6), "event": round(e1 - e0, 6),
                                 "event_sd": round(sd, 6)}
    return {"priors": out, "detail": detail}


# ------------------------------------------------------------------ freeze, score, summary (the CLI's work)
def sha256(path: Path, raw: bool = False) -> str:
    """The file's sha256 with CRLF line ends read as LF (a Windows checkout rewrites line ends, not the file); raw=True
    hashes the bytes as they are."""
    b = Path(path).read_bytes()
    return hashlib.sha256(b if raw else b.replace(b"\r\n", b"\n")).hexdigest()


def _commit(repo: Path) -> str:
    try:
        return subprocess.run(["git", "-C", str(repo), "rev-parse", "HEAD"], capture_output=True, text=True, encoding="utf-8",
                              check=True).stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        return "unknown"


def _first_hash_commit(pdir: Path, digest: str) -> str | None:
    """When the commit that first added this hash to freeze.sha256 was committed (git's %cI; a PR's squash commit is
    written by GitHub), so a back-dated `frozen.at` shows (R12). None outside a git checkout or when git cannot say."""
    try:
        out = subprocess.run(["git", "-C", str(pdir), "log", f"-S{digest}", "--format=%cI", "--", "freeze.sha256"],
                             capture_output=True, text=True, encoding="utf-8", check=True).stdout.split()
    except (OSError, subprocess.CalledProcessError):
        return None
    return out[-1] if out else None


def _log(pdir: Path, line: str, now: datetime) -> None:
    with (pdir / "LOG.md").open("a", encoding="utf-8") as fh:
        fh.write(f"- {now.date().isoformat()} {line}\n")


def _freeze_checks(path: Path, pdir: Path, card: dict, base_window, now: datetime) -> None:
    if path.parent != pdir or path.name != f"{card['id']}.yaml":
        raise CardError(f"a card is frozen as {pdir}/{card['id']}.yaml")
    if (card.get("frozen") or {}).get("base"):
        raise CardError("already frozen: a card is frozen once (a correction is a new card)")
    b1 = _day(base_window[1])
    if now < day_start(_plus(b1, 1)):
        raise CardError(f"the base window is still open (it closes {day_start(_plus(b1, 1)).isoformat()})")
    if now >= _when(card["freeze_deadline"]):
        raise CardError(f"the freeze deadline {card['freeze_deadline']} has passed: the card is void")


def _write_frozen(path: Path, pdir: Path, fz: dict) -> None:
    with path.open("a", encoding="utf-8") as fh:
        fh.write("\n" + yaml.safe_dump({"frozen": fz}, sort_keys=False, allow_unicode=True))
    with (pdir / "freeze.sha256").open("a", encoding="utf-8") as fh:
        fh.write(f"{sha256(path)}  {path.name}\n")


def freeze(path: Path, pdir: Path, store: Store, now: datetime, repo: Path, config: Path | None = None) -> dict:
    """Write the card's `frozen:` block (ids, base values, grader hash, commit; the resolved baseline_spread and the
    priors baseline's quantiles when the card asks for them, from `config`, default repo/config) and append its
    sha256. Refuses a card already frozen, one whose base window is still open or whose freeze deadline has passed."""
    path, pdir = Path(path).resolve(), Path(pdir).resolve()
    card = check_card(load_card(path))
    if card.get("kind") == "play_call":
        return freeze_call(path, pdir, card, store, now, repo)
    t = card["target"]
    _freeze_checks(path, pdir, card, t["base_window"], now)
    lead = (day_start(_day(t["target_window"][0])) - now).total_seconds() / 86400
    if lead < card["horizon_days"] / 2:
        raise CardError(f"lead {lead:.1f} days is under half the horizon ({card['horizon_days']} days)")
    ids = resolve_goods(t["goods"], store.load_items_meta())
    require_data(store, t["houses"], _day(t["base_window"][1]), "the base window")
    hv = house_values(store, card, ids)
    nobase = [n for n, i in ids.items() if not any(i in v for v in hv["base"].values())]
    if nobase:
        raise CardError(f"base window short for {', '.join(nobase)} on every house: nothing frozen")
    fz = {"at": now.strftime("%Y-%m-%dT%H:%M:%SZ"), "commit": _commit(repo), "grader_sha256": sha256(GRADER),
          "lead_days": round(lead, 2), "ids": ids,
          "base": {n: {int(h): hv["base"][h][i] for h in hv["base"] if i in hv["base"][h]} for n, i in ids.items()}}
    if card.get("baseline_spread") == "auto":
        ref = reference_spread(store, ids.values(), t["houses"], card["horizon_days"], t["column"],
                               t["valid_day"]["hours_min"], t["valid_day"]["item_obs_min"], _day(t["base_window"][1]))
        fz["baseline_spread"], fz["baseline_spread_ref"] = ref["half_width"], ref
    elif card.get("baseline_spread") is not None:
        fz["baseline_spread"] = float(card["baseline_spread"])
    if "priors" in card["baselines"]:
        pq = priors_quantiles(card, ids, store.load_items_meta(), Path(config or Path(repo) / "config"),
                              fz["baseline_spread"])
        fz["priors"], fz["priors_detail"] = pq["priors"], pq["detail"]
    _write_frozen(path, pdir, fz)
    _log(pdir, f"freeze {card['id']}: lead {lead:.0f} days, base {json.dumps(fz['base'])}", now)
    return fz


def score(card_id: str, pdir: Path, store: Store, now: datetime) -> dict:
    """Score a frozen card once and write scores/<id>.json; refuses before score_on, a second time, and a card whose
    file no longer matches freeze.sha256. A base value that moved since the freeze is a data incident: it is
    reported, and the frozen value is the one scored."""
    pdir = Path(pdir)
    path, out = pdir / f"{card_id}.yaml", pdir / "scores" / f"{card_id}.json"
    if out.exists():
        raise CardError(f"{out} exists: a card is scored once")
    card = load_card(path)
    fz = card.get("frozen") or {}
    if not fz.get("base"):
        raise CardError("not frozen: run `wowgold predict freeze` first")
    lines = [ln.split() for ln in (pdir / "freeze.sha256").read_text(encoding="utf-8").splitlines() if ln.strip()]
    known = [h for h, *f in lines if f and f[-1].lstrip("*") == path.name]
    if len(known) != 1 or known[0] not in (sha256(path), sha256(path, raw=True)):
        raise CardError(f"{path.name} does not match freeze.sha256 (one line, written at its freeze): the card was "
                        "edited after its freeze")
    # checked at its freeze; a rule added since is a note, so a newer grader never locks a frozen card out
    card["_notes"] = validate(card)
    if now.date().isoformat() < _day(card["score_on"]):
        raise CardError(f"not before {card['score_on']}")
    if card.get("kind") == "play_call":
        return score_call(card, pdir, out, store, now)
    t = card["target"]
    end = _plus(_day(t["target_window"][1]), int(t.get("extend_days", 0) or 0))
    if now < day_start(_plus(end, 1)):
        raise CardError(f"the target window (and its extension) closes {day_start(_plus(end, 1)).isoformat()}")
    require_data(store, t["houses"], end, "the target window")
    ids = {str(k): int(v) for k, v in fz["ids"].items()}
    hv = house_values(store, card, ids)
    frozen_base = {str(h): {} for h in t["houses"]}
    incidents = []
    for n, i in ids.items():
        for h, v in (fz["base"].get(n) or {}).items():
            frozen_base[str(h)][i] = float(v)
            now_v = hv["base"].get(str(h), {}).get(i)
            if now_v is None or abs(now_v - float(v)) > 1e-9:
                incidents.append(f"{n} on {h}: base {v} at freeze, {now_v} today")
    ys, centres = outcomes(card, ids, frozen_base, hv["target"], hv["control"])
    still_day, still = standstill_values(store, card, ids)
    ys0, c0 = outcomes(card, ids, frozen_base, still, {h: 0.0 for h in hv["control"]})
    notes = card.pop("_notes")
    rec = score_record(card, ys, ys0, centres, still_day, c0)
    g0 = rec["standstill"]
    res = {"id": card_id, "scored_at": now.strftime("%Y-%m-%dT%H:%M:%SZ"), "lead_days": fz.get("lead_days"),
           "target_window": rec["target_window"], "base_window": rec["base_window"],
           "items": sorted(ids.values()), "hash_first_committed": _first_hash_commit(pdir, known[0]),
           "houses": list(t["houses"]), "frozen_at": fz.get("at"), "grader_sha256": sha256(GRADER),
           "grader_sha256_frozen": fz.get("grader_sha256"),
           "extended": hv["extended"], "short": hv["short"], "control": hv["control"],
           "data_incidents": incidents, "validation_notes": notes,
           **{k: v for k, v in rec.items() if k not in ("id", "target_window", "base_window", "items", "houses",
                                                        "frozen_at")}}
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(res, indent=1, sort_keys=False) + "\n", encoding="utf-8")
    note = f"; DATA INCIDENT: {len(incidents)} base values moved" if incidents else ""
    note += "; grader changed since freeze" if res["grader_sha256"] != res["grader_sha256_frozen"] else ""
    if res["verdict"] == "BEAT" == g0["verdict"]:
        note += f"; BEAT also by standing still at {still_day} (the last valid day seen at the freeze): counted as a TIE"
    first = res["hash_first_committed"]
    if first and _when(first) > _when(card["freeze_deadline"]):
        note += f"; its hash line was first committed {first}, after the freeze deadline {card['freeze_deadline']}"
    _log(pdir, f"score {card_id}: {res['line']}{note}", now)
    return res


# ------------------------------------------------------------------ play calls
def call_prices(store: Store, card: dict, ids: dict[str, int], windows: dict[str, tuple[str, str]]) -> dict:
    """Each window's price per good on the call's house: the median of `column` over valid days (as a card's
    window), a short window extended once by `extend_days`. {"prices": {window: {good: copper}}, "extended": [...]}."""
    col, vd = card.get("column", "min_med"), card["valid_day"]
    d = valid_house_days(store.load_daily(int(card["house"])), vd["hours_min"], col)
    out: dict = {"prices": {}, "extended": []}
    for w, (a, b) in windows.items():
        v = window_value(d, ids.values(), span(a, b), col, vd["item_obs_min"], card["min_valid_days"])
        more = int(card.get("extend_days", 0) or 0)
        if more and len(v) < len(ids):
            longer = window_value(d, ids.values(), span(a, _plus(b, more)), col, vd["item_obs_min"],
                                  card["min_valid_days"])
            for i in set(longer) - set(v):
                v[i] = longer[i]
                out["extended"].append(f"{w}: {i}")
        out["prices"][w] = {n: v[i] for n, i in ids.items() if i in v}
    return out


def call_verdict(value_g: float) -> str:
    return "GOOD" if value_g > CALL_MARGIN_G else "BAD" if value_g < -CALL_MARGIN_G else "NEUTRAL"


def grade_call(card: dict, prices: dict[str, dict[str, float]]) -> dict:
    """Score a play call from its windows' prices in copper (pure). A window's value in gold: buy_timing pays
    -sum q x p, sell_timing gets 0.95 x sum q x p. The counterfactual value = value(call) - value(default) (buy:
    sum q (p_default - p_call); sell: 0.95 sum q (p_call - p_default)); the regret = the best window's value in
    hindsight minus the call's (an alternative missing a price drops out of that set); the ex-ante forecast is
    WIS-scored in gold. VOID when the call or the default window misses a good's price."""
    q = {str(k): float(v) for k, v in card["quantities"].items()}
    sign = -1.0 if card["value_rule"] == "buy_timing" else 1.0 - SELL_CUT
    vals = {w: sign * sum(q[g] * pw[g] for g in q) / 10000 for w, pw in prices.items() if all(g in pw for g in q)}
    missing = [w for w in ("call", "default") if w not in vals]
    if missing:
        reason = f"no price for every good in the {' and '.join(missing)} window"
        return {"verdict": "VOID", "reason": reason, "value_g": None, "line": f"VOID ({reason})"}
    cf = vals["call"] - vals["default"]
    best = max(vals, key=lambda w: (vals[w], w == "call"))
    e = card["ex_ante"]
    res = {"values_g": {w: round(v, 4) for w, v in vals.items()}, "value_g": round(cf, 4),
           "regret_g": round(vals[best] - vals["call"], 4), "best": best,
           "wis_g": round(float(wis(e["q10"], e["q50"], e["q90"], cf)), 4),
           "ex_ante_coverage": coverage_word(e["q10"], e["q90"], cf), "verdict": call_verdict(cf)}
    res["line"] = (f"{res['verdict']} {cf:+.2f}g vs default (regret {res['regret_g']:.2f}g, best {best}; ex-ante "
                   f"{e['q50']:+g}g, {res['ex_ante_coverage']}, WIS {res['wis_g']:.2f}g)")
    return res


def freeze_call(path: Path, pdir: Path, card: dict, store: Store, now: datetime, repo: Path) -> dict:
    """Freeze a play call as a card is frozen: the base window's price of every good on its house (all required),
    the grader's hash and the commit. No lead rule: a call is about an action at its decision date."""
    _freeze_checks(path, pdir, card, card["base_window"], now)
    ids = resolve_goods(list(card["quantities"]), store.load_items_meta())
    require_data(store, [card["house"]], _window(card["base_window"])[1], "the base window")
    base = call_prices(store, {**card, "extend_days": 0}, ids, {"base": _window(card["base_window"])})["prices"]["base"]
    short = [n for n in ids if n not in base]
    if short:
        raise CardError(f"base window short for {', '.join(short)}: nothing frozen")
    fz = {"at": now.strftime("%Y-%m-%dT%H:%M:%SZ"), "commit": _commit(repo), "grader_sha256": sha256(GRADER),
          "ids": ids, "base": base}
    _write_frozen(path, pdir, fz)
    _log(pdir, f"freeze {card['id']} (play call): base {json.dumps(base)}", now)
    return fz


def score_call(card: dict, pdir: Path, out: Path, store: Store, now: datetime) -> dict:
    """score()'s play-call half, after its once-only, hash and date checks. `followed` stays unknown: reading his
    purchases from the addon log (a realized value, kept apart from the counterfactual) is a later version's work."""
    wins = call_windows(card)
    end = _plus(max(w[1] for w in wins.values()), int(card.get("extend_days", 0) or 0))
    if now < day_start(_plus(end, 1)):
        raise CardError(f"the last window (and its extension) closes {day_start(_plus(end, 1)).isoformat()}")
    require_data(store, [card["house"]], end, "the call's windows")
    fz = card["frozen"]
    ids = {str(k): int(v) for k, v in fz["ids"].items()}
    cp = call_prices(store, card, ids, {"base": _window(card["base_window"]), **wins})
    now_base = cp["prices"].pop("base")
    incidents = [f"{n}: base {v} at freeze, {now_base.get(n)} today" for n, v in fz["base"].items()
                 if now_base.get(n) is None or abs(now_base[n] - float(v)) > 1e-9]
    res = {"id": card["id"], "kind": "play_call", "scored_at": now.strftime("%Y-%m-%dT%H:%M:%SZ"),
           "grader_sha256": sha256(GRADER), "grader_sha256_frozen": fz.get("grader_sha256"),
           "prices": cp["prices"], "extended": cp["extended"], "data_incidents": incidents,
           "followed": "unknown", "validation_notes": card.pop("_notes"), **grade_call(card, cp["prices"])}
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(res, indent=1, sort_keys=False) + "\n", encoding="utf-8")
    note = f"; DATA INCIDENT: {len(incidents)} base values moved" if incidents else ""
    note += "; grader changed since freeze" if res["grader_sha256"] != res["grader_sha256_frozen"] else ""
    _log(pdir, f"score {card['id']} (play call): {res['line']}{note}", now)
    return res


# ------------------------------------------------------------------ the record
def _when_label(day: str, today: date) -> str:
    d = date.fromisoformat(day)
    return f"{d.strftime('%b')} {d.day}" + (f", {d.year}" if d.year != today.year else "")


def summary(pdir: Path) -> dict:
    """The record over scored cards, the play calls' gold, and what is frozen and waiting (the next score dates)."""
    pdir = Path(pdir)
    sd = pdir / "scores"
    scores = [json.loads(p.read_text(encoding="utf-8")) for p in sorted(sd.glob("*.json"))] if sd.exists() else []
    cards = [s for s in scores if s.get("kind") != "play_call"]
    calls = [s for s in scores if s.get("kind") == "play_call"]
    rows = [{"id": s["id"], "lead_days": s.get("lead_days"), "line": s["line"]} for s in scores]
    frozen, waiting = 0, []
    for p in sorted(pdir.glob("*.yaml")):
        try:
            c = load_card(p)
        except (yaml.YAMLError, CardError):
            continue
        if (c.get("frozen") or {}).get("base"):
            frozen += 1
            if not (sd / f"{c.get('id')}.json").exists():
                waiting.append({"id": c.get("id"), "score_on": _day(c.get("score_on"))})
    live = [s for s in calls if s.get("value_g") is not None]
    fac_scores, fac_frozen = [], 0          # the card factory's months (factory.py), read by record() under v3 only
    for mdir in sorted((pdir / "factory").glob("*")) if (pdir / "factory").is_dir() else []:
        fac_scores += [json.loads(p.read_text(encoding="utf-8")) for p in sorted((mdir / "scores").glob("*.json"))]
        fac_frozen += sum(1 for p in mdir.glob("F*.yaml") if "\nfrozen:" in p.read_text(encoding="utf-8"))
    return {"rows": rows, **record(cards + fac_scores), "frozen": frozen, "scored": len(scores),
            "factory": {"frozen": fac_frozen, "scored": len(fac_scores)},
            "next": sorted(waiting, key=lambda r: (r["score_on"], r["id"]))[:5],
            "calls": {"scored": len(calls), "void": len(calls) - len(live),
                      "value_g": round(sum(s["value_g"] for s in live), 2),
                      "regret_g": round(sum(s["regret_g"] for s in live), 2),
                      "verdicts": {v: sum(s["verdict"] == v for s in live) for v in ("GOOD", "NEUTRAL", "BAD")}}}


def status_line(s: dict, today: date) -> str:
    """summary() as one plain line for docs/STATUS.md (a date in another year than `today` carries its year)."""
    line = f"Predictions: {s['frozen']} frozen, {s['scored']} scored"
    if s["cards"]:
        line += f" ({s['void']} void; record {s['word']})"
    fac = (s.get("tracks") or {}).get("factory")
    if fac is not None and fac["cards"]:
        line += f"; factory {fac['cards']} scored, {fac['clusters']['k']} weeks, {fac['word']}"
    c = s["calls"]
    if c["scored"]:
        line += f"; play calls {c['value_g']:+.2f}g against his defaults over {c['scored']}"
    if s["next"]:
        line += f"; next scored {_when_label(s['next'][0]['score_on'], today)}"
    return line
