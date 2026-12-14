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
own spread) and `no_change_spread` (centre = no change, +-frozen.baseline_spread). Verdict against no_change: BEAT
(< -0.05), TIE, LOST (> +0.05), or VOID (reason). Play calls (`kind: play_call`) are recognised but not graded yet.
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
BASELINES = ("no_change", "no_change_spread")
NOT_YET = ("priors", "analog")
MARGIN = 0.05          # BEAT below -MARGIN, LOST above +MARGIN (log WIS ratio)
MIN_CLUSTERS = 16      # no record verdict but NOT YET before this many independent windows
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
        return p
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
    if "no_change_spread" in bl:
        s = card.get("baseline_spread", (card.get("frozen") or {}).get("baseline_spread"))
        if not isinstance(s, (int, float)) or s <= 0:
            p.append("baseline_spread: required by no_change_spread (half-width on the log scale, > 0)")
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
    spread = (card.get("frozen") or {}).get("baseline_spread", card.get("baseline_spread"))
    per, ratios = {}, {b: [] for b in card["baselines"] if b in BASELINES}
    for g in scored:
        y, c = ys[g], centres[g]
        w = float(wis(*q, y))
        row = {"y": round(y, 6), "wis": round(w, 6), "coverage": coverage_word(q[0], q[2], y)}
        for b in ratios:
            m = c if t["measure"] == "level" else 0.0
            shift = m - q[1]           # 0 when the card's median is no change, so the two WIS are equal exactly
            bq = tuple(x + shift for x in q) if b == "no_change" else (m - spread, m, m + spread)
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


def cluster_t(values, level: float = 0.9) -> dict:
    """The Ibragimov-Mueller t-interval on cluster means (K - 1 degrees of freedom)."""
    v = np.asarray(values, float)
    k = len(v)
    if k < 2:
        return {"k": k, "mean": float(v.mean()) if k else None, "ci": None}
    half = t_ppf(0.5 + level / 2, k - 1) * float(v.std(ddof=1)) / math.sqrt(k)
    return {"k": k, "mean": float(v.mean()), "ci": [float(v.mean() - half), float(v.mean() + half)]}


def clusters(scores: list[dict]) -> list[float]:
    """One window, one vote: cards whose target windows overlap and that share a good or a house are one cluster,
    worth the mean of their scores against no_change."""
    parent = list(range(len(scores)))

    def root(i):
        while parent[i] != i:
            i = parent[i]
        return i
    for i, a in enumerate(scores):
        for j in range(i):
            b = scores[j]
            overlap = a["target_window"][0] <= b["target_window"][1] and b["target_window"][0] <= a["target_window"][1]
            if overlap and (set(a["items"]) & set(b["items"]) or set(a["houses"]) & set(b["houses"])):
                parent[root(i)] = root(j)
    groups: dict[int, list[float]] = {}
    for i, s in enumerate(scores):
        groups.setdefault(root(i), []).append(s["scores"]["no_change"])
    return [float(np.mean(v)) for v in groups.values()]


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


def record(scores: list[dict]) -> dict:
    """The record over scored cards: void rate, coverage counts, the cluster t-interval and the record's word."""
    live = [s for s in scores if s["verdict"] != "VOID"]
    ct = cluster_t(clusters(live))
    n = len(live)
    cov = {w: sum(s["coverage"] == w for s in live) for w in ("below q10", "inside", "above q90")}
    word = "NOT YET"
    if ct["k"] >= MIN_CLUSTERS and ct["ci"]:
        word = "SKILL SHOWN" if ct["ci"][1] < 0 else "NO SKILL" if ct["ci"][0] > -MARGIN else "NOT YET"
    return {"cards": len(scores), "void": len(scores) - n, "void_rate": round((len(scores) - n) / len(scores), 3)
            if scores else None, "coverage": cov,
            "coverage_expected_90pct": {"below q10": _binom_range(n, 0.1), "inside": _binom_range(n, 0.8),
                                        "above q90": _binom_range(n, 0.1)} if n else None,
            "clusters": ct, "word": word}


# ------------------------------------------------------------------ freeze, score, summary (the CLI's work)
def sha256(path: Path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def _commit(repo: Path) -> str:
    try:
        return subprocess.run(["git", "-C", str(repo), "rev-parse", "HEAD"], capture_output=True, text=True, encoding="utf-8",
                              check=True).stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        return "unknown"


def _log(pdir: Path, line: str, now: datetime) -> None:
    with (pdir / "LOG.md").open("a", encoding="utf-8") as fh:
        fh.write(f"- {now.date().isoformat()} {line}\n")


def freeze(path: Path, pdir: Path, store: Store, now: datetime, repo: Path) -> dict:
    """Write the card's `frozen:` block (ids, base values, grader hash, commit) and append its sha256. Refuses a card
    already frozen, one whose base window is still open or whose freeze deadline has passed."""
    path, pdir = Path(path).resolve(), Path(pdir).resolve()
    card = check_card(load_card(path))
    if card.get("kind") == "play_call":
        raise CardError("play calls are not implemented yet")
    if path.parent != pdir or path.name != f"{card['id']}.yaml":
        raise CardError(f"a card is frozen as {pdir}/{card['id']}.yaml")
    if (card.get("frozen") or {}).get("base"):
        raise CardError("already frozen: a card is frozen once (a correction is a new card)")
    t = card["target"]
    b1 = _day(t["base_window"][1])
    if now < day_start(_plus(b1, 1)):
        raise CardError(f"the base window is still open (it closes {day_start(_plus(b1, 1)).isoformat()})")
    if now >= _when(card["freeze_deadline"]):
        raise CardError(f"the freeze deadline {card['freeze_deadline']} has passed: the card is void")
    lead = (day_start(_day(t["target_window"][0])) - now).total_seconds() / 86400
    if lead < card["horizon_days"] / 2:
        raise CardError(f"lead {lead:.1f} days is under half the horizon ({card['horizon_days']} days)")
    ids = resolve_goods(t["goods"], store.load_items_meta())
    hv = house_values(store, card, ids)
    fz = {"at": now.strftime("%Y-%m-%dT%H:%M:%SZ"), "commit": _commit(repo), "grader_sha256": sha256(GRADER),
          "lead_days": round(lead, 2), "ids": ids,
          "base": {n: {int(h): hv["base"][h][i] for h in hv["base"] if i in hv["base"][h]} for n, i in ids.items()}}
    if card.get("baseline_spread") is not None:
        fz["baseline_spread"] = float(card["baseline_spread"])
    with path.open("a", encoding="utf-8") as fh:
        fh.write("\n" + yaml.safe_dump({"frozen": fz}, sort_keys=False, allow_unicode=True))
    digest = sha256(path)
    with (pdir / "freeze.sha256").open("a", encoding="utf-8") as fh:
        fh.write(f"{digest}  {path.name}\n")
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
    if card.get("kind") == "play_call":
        raise CardError("play calls are not implemented yet: nothing scored")
    check_card(card)
    fz = card.get("frozen") or {}
    if not fz.get("base"):
        raise CardError("not frozen: run `wowgold predict freeze` first")
    lines = [ln.split() for ln in (pdir / "freeze.sha256").read_text(encoding="utf-8").splitlines() if ln.strip()]
    known = [h for h, *f in lines if f and f[-1].lstrip("*") == path.name]
    if not known or known[-1] != sha256(path):
        raise CardError(f"{path.name} does not match freeze.sha256: the card was edited after its freeze")
    if now.date().isoformat() < _day(card["score_on"]):
        raise CardError(f"not before {card['score_on']}")
    t = card["target"]
    end = _plus(_day(t["target_window"][1]), int(t.get("extend_days", 0) or 0))
    if now < day_start(_plus(end, 1)):
        raise CardError(f"the target window (and its extension) closes {day_start(_plus(end, 1)).isoformat()}")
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
    res = {"id": card_id, "scored_at": now.strftime("%Y-%m-%dT%H:%M:%SZ"), "lead_days": fz.get("lead_days"),
           "target_window": [_day(x) for x in t["target_window"]], "items": sorted(ids.values()),
           "houses": list(t["houses"]), "grader_sha256": sha256(GRADER), "grader_sha256_frozen": fz.get("grader_sha256"),
           "extended": hv["extended"], "short": hv["short"], "control": hv["control"],
           "data_incidents": incidents, **grade(card, ys, centres)}
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(res, indent=1, sort_keys=False) + "\n", encoding="utf-8")
    note = f"; DATA INCIDENT: {len(incidents)} base values moved" if incidents else ""
    note += "; grader changed since freeze" if res["grader_sha256"] != res["grader_sha256_frozen"] else ""
    _log(pdir, f"score {card_id}: {res['line']}{note}", now)
    return res


def summary(pdir: Path) -> dict:
    sd = Path(pdir) / "scores"
    scores = [json.loads(p.read_text(encoding="utf-8")) for p in sorted(sd.glob("*.json"))] if sd.exists() else []
    rows = [{"id": s["id"], "lead_days": s.get("lead_days"), "line": s["line"]} for s in scores]
    return {"rows": rows, **record(scores)}
