"""The card factory: many small prediction cards a week, written and frozen by a rule fixed before the data
(research/predictions/factory.yaml; research/studies/2026-12-15-record-grid.md; README rule 16).

Why. The record needs 16 independent clusters before it says anything (predictions.MIN_CLUSTERS). Cards are only
independent when no market day lies in two of them (every house and good moves with the game and the calendar), so
the quarter-to-year cards the coach writes give a handful of votes a year, and a first verdict in 2028 or later. A
week-ahead card whose span (base window to target window) stays inside one week is a vote a week: 16 by spring.

What. For each period of the rule's grid (a week: base Monday, target Saturday and Sunday, frozen by Wednesday
22:00 UTC) the factory reads the coach's sell-or-hold call (`hold_sell.assess` on the base day, the seven Normal
houses, the raid goods and openings as the coach reads them) for every good the rule lists, and writes one card per
good the rule calls (SELL DAILY or HOLD; `forecast.calls`): its median the primary house's weekly drift carried over
the horizon (within +-cap), its band the half-width of the good's own changes over that horizon up to the base day
on the seven Normal houses in the last `band_days` days (`predictions.reference_spread`, a trailing window: the band follows the market's
current volatility, without which the record's false positives run at 4-6% instead of 2.5%), scored against
no_change with that band. Then it runs `predictions.freeze` on it.
Every number comes from daily rows up to the base day, so the same data and rule give the same cards, byte for byte
(the `frozen:` block's time and commit aside).

Pre-registration. The rule file is copied into the month's directory (`factory/<YYYY-MM>/rule.yaml`) with its first
card, and every card carries the rule's sha256. While a month has cards, a factory.yaml that differs from that copy
is refused: a new rule starts with a new month. Goods without a call, and periods missed (no run inside the freeze
window) or short of data, are written in the month's LOG.md, so what was not frozen is on the record too.

Files: `research/predictions/factory/<YYYY-MM>/` holds the month's cards (`F<period start>-<good>.yaml`), its own
freeze.sha256, LOG.md and scores/ (score a card with `wowgold predict --dir <that directory> score <id>`).
`predictions.record` reads them as a record of their own under RECORD_RULES v3 only.
"""

from __future__ import annotations

import hashlib
import re
from datetime import date, datetime, timedelta
from pathlib import Path

import yaml

from . import hold_sell as HS
from . import predictions as pr
from .store import Store

FACTORY_DIR = "factory"
RULE_FILE = "rule.yaml"
RULE_KEYS = ("version", "rule", "houses", "column", "valid_day", "min_valid_days", "grid", "forecast", "goods")


def rule_bytes(path: Path) -> bytes:
    """The rule file's bytes with line ends read as LF (a checkout on Windows hashes the same)."""
    return Path(path).read_bytes().replace(b"\r\n", b"\n")


def load_rule(path: Path) -> tuple[dict, str]:
    """The rule (checked) and its sha256."""
    raw = rule_bytes(path)
    rule = yaml.safe_load(raw.decode("utf-8"))
    problems = check_rule(rule)
    if problems:
        raise pr.CardError(f"{path}: " + "; ".join(problems))
    return rule, hashlib.sha256(raw).hexdigest()


def check_rule(rule) -> list[str]:
    if not isinstance(rule, dict):
        return ["not a mapping"]
    p = [f"{k}: required" for k in RULE_KEYS if k not in rule]
    if p:
        return p
    if rule["rule"] != "sell_or_hold":
        p.append("rule: only sell_or_hold")
    g = rule["grid"] or {}
    try:
        a = date.fromisoformat(str(g["anchor"]))
        n, b, t = int(g["period_days"]), [int(x) for x in g["base"]], [int(x) for x in g["target"]]
        if not (0 <= b[0] <= b[1] < t[0] <= t[1] < n):
            p.append("grid: 0 <= base first <= base last < target first <= target last < period_days (a period's "
                     "span stays inside the period, so no two periods share a market day)")
        if a.weekday() != 0 and n % 7 == 0:
            p.append("grid.anchor: a Monday")
        float(g["freeze_hours"])
        int(g["score_after"])
    except (KeyError, TypeError, ValueError):
        p.append("grid: anchor (a date), period_days, base [first, last], target [first, last], freeze_hours, "
                 "score_after")
    f = rule["forecast"] or {}
    if f.get("centre") != "drift" or f.get("band") != "reference_spread":
        p.append("forecast: centre drift, band reference_spread")
    if not set(f.get("calls") or []) <= {HS.SELL_DAILY, HS.HOLD} or not f.get("calls"):
        p.append(f"forecast.calls: some of {HS.SELL_DAILY}, {HS.HOLD}")
    if not rule["goods"] or not all(isinstance(x, str) for x in rule["goods"]):
        p.append("goods: a list of in-game names")
    if not rule["houses"] or not all(isinstance(h, int) for h in rule["houses"]):
        p.append("houses: a list of house ids (the first is the cards' house)")
    return p


def _month(month: str) -> tuple[date, date]:
    if not re.fullmatch(r"\d{4}-\d{2}", str(month)):
        raise pr.CardError(f"month {month!r}: YYYY-MM")
    first = date.fromisoformat(f"{month}-01")
    nxt = (first.replace(day=28) + timedelta(days=4)).replace(day=1)
    return first, nxt


def periods(rule: dict, month: str) -> list[date]:
    """The grid's periods that start in `month` (their first market day)."""
    g = rule["grid"]
    first, nxt = _month(month)
    a, n = date.fromisoformat(str(g["anchor"])), int(g["period_days"])
    k = max(0, -(-(first - a).days // n))
    out = []
    while a + timedelta(days=k * n) < nxt:
        out.append(a + timedelta(days=k * n))
        k += 1
    return out


def windows(rule: dict, start: date) -> dict:
    """A period's base and target windows, freeze deadline, score day and horizon."""
    g = rule["grid"]
    d = lambda k: (start + timedelta(days=int(k))).isoformat()   # noqa: E731
    b, t = g["base"], g["target"]
    deadline = pr.day_start(start.isoformat()) + timedelta(hours=float(g["freeze_hours"]))
    return {"base": [d(b[0]), d(b[1])], "target": [d(t[0]), d(t[1])],
            "base_closes": pr.day_start(d(int(b[1]) + 1)), "deadline": deadline,
            "score_on": d(int(t[1]) + int(g["score_after"])), "horizon": int(t[0]) - int(b[1])}


def slug(name: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")


def _band(store: Store, item: int, house: int, horizon: int, rule: dict, until: str) -> float | None:
    vd, f = rule["valid_day"], rule["forecast"]
    since = (date.fromisoformat(until) - timedelta(days=int(f["band_days"]) - 1)).isoformat() \
        if f.get("band_days") else None
    try:
        hs = HS.HOUSES if f.get("band_houses") == "all" else [house]
        ref = pr.reference_spread(store, [item], hs, horizon, rule["column"], vd["hours_min"],
                                  vd["item_obs_min"], until, since=since)
    except pr.CardError:
        return None
    hw = float(ref["half_width"])
    return min(max(hw, float(f.get("band_min", 0.0))), float(f.get("band_max", 10.0))) if hw > 0 else None


def build(rule: dict, rule_hash: str, start: date, store: Store, config_dir: Path) -> tuple[list[dict], dict]:
    """The period's cards (as dicts, in the rule's goods order) and what was read: {good: call or the reason it made
    no card}. Pure in the data up to the period's base day and the config."""
    from .calendar import Calendar
    from .call_record import raid_ids
    w = windows(rule, start)
    house = int(rule["houses"][0])
    as_of = date.fromisoformat(w["base"][1])
    meta = store.load_items_meta()
    try:
        events = Calendar.load(Path(config_dir) / "calendar.yaml").events
    except (OSError, KeyError, ValueError, TypeError, yaml.YAMLError):
        events = []
    houses = [house] + [h for h in HS.HOUSES if h != house]
    daily = {h: store.load_daily(h) for h in houses}
    a = HS.assess(daily, meta, as_of, house, events, raid_ids(meta, Path(config_dir)),
                  goods={"factory": list(rule["goods"])})
    rows = {r["good"]: r for r in a["rows"]}
    f = rule["forecast"]
    cap = float(f.get("cap", 1.0))
    cards, read = [], {}
    for good in rule["goods"]:
        r = rows.get(good)
        if r is None:
            read[good] = "not in the item meta"
            continue
        if r["call"] not in f["calls"]:
            read[good] = r["call"]
            continue
        hw = _band(store, int(r["item"]), house, w["horizon"], rule, w["base"][1])
        if hw is None:
            read[good] = "no reference spread"
            continue
        q50 = round(max(-cap, min(cap, float(r["drift"]) * w["horizon"] / 7)), 4)
        hw = round(hw, 4)
        read[good] = r["call"]
        b0, b1, t0, t1 = (date.fromisoformat(x) for x in (*w["base"], *w["target"]))
        cards.append({
            "id": f"F{start.isoformat()}-{slug(good)}",
            "source": "factory",
            "factory": {"rule_sha256": rule_hash, "period": start.isoformat(), "call": r["call"],
                        "drift_week": round(float(r["drift"]), 4), "t": round(float(r["t"]), 2),
                        "days": int(r["n_days"]), "houses_measured": int(r["houses"]), "houses_down": int(r["h_down"])},
            "stated": w["base"][1],
            "freeze_deadline": w["deadline"].strftime("%Y-%m-%dT%H:%MZ"),
            "event": "none (a factory card: the week's sell-or-hold call)",
            "question": f"{good} on {house}: the median of {t0:%b} {t0.day}-{t1.day} against {b0:%b} {b0.day}"
                        f"{'' if b0 == b1 else f'-{b1.day}'} (log change)?",
            "target": {"goods": [good], "houses": [house], "column": rule["column"],
                       "base_window": [b0, b1], "target_window": [t0, t1], "window_stat": "median",
                       "measure": "log_change", "against": "absolute", "valid_day": dict(rule["valid_day"]),
                       "min_valid_days": dict(rule["min_valid_days"]), "extend_days": 0},
            "horizon_days": w["horizon"],
            "forecast": {"q10": round(q50 - hw, 4), "q50": q50, "q90": round(q50 + hw, 4)},
            "reasoning": f"The coach's sell-or-hold call on {as_of.isoformat()} ({r['call']}): {house}'s drift "
                         f"{r['drift']:+.3f} a week over {r['n_days']} valid days, {r['h_down']} of {r['houses']} "
                         f"houses falling; the median carries the drift {w['horizon']} days (within +-{cap}), the "
                         f"band is +-{hw} (the 10/90 half-width of {w['horizon']}-day changes of this good on "
                         f"{'the seven Normal houses' if f.get('band_houses') == 'all' else house} in the "
                         f"{f.get('band_days', 'all')} days to the base day). Written by the factory's rule {rule_hash[:12]}, not by hand.",
            "baselines": ["no_change"],
            "decision": "Sell each day or hold this good this week (the coach's call); the card is one vote in the "
                        "factory's record of those calls.",
            "worth_10g": "no: one of the week's factory cards, a vote in the record, not a decision of its own",
            "score_on": date.fromisoformat(w["score_on"]),
        })
    return cards, read


def card_text(card: dict) -> str:
    return yaml.safe_dump(card, sort_keys=False, allow_unicode=True, width=120)


def _before_frozen(text: str) -> str:
    return text.split("\nfrozen:", 1)[0].rstrip("\n") + "\n"


def run(month: str, pdir: Path, store: Store, now: datetime, repo: Path, config_dir: Path,
        rule_path: Path | None = None) -> dict:
    """Write and freeze the month's cards that are due (a period whose base window has closed and whose freeze
    deadline has not passed); report every period of the month. Idempotent: a card already frozen is left alone, an
    unfrozen one whose text is the rule's is frozen, one whose text differs (the data under it changed) is reported
    and left. Refuses a rule that differs from the month's copy."""
    pdir = Path(pdir)
    rule_path = Path(rule_path or pdir / "factory.yaml")
    rule, rule_hash = load_rule(rule_path)
    mdir = pdir / FACTORY_DIR / month
    fixed = mdir / RULE_FILE
    if fixed.exists() and rule_bytes(fixed) != rule_bytes(rule_path):
        raise pr.CardError(f"the rule of {month} is fixed (its copy {fixed}, sha256 "
                           f"{hashlib.sha256(rule_bytes(fixed)).hexdigest()[:12]}): {rule_path} differs. A month's "
                           "rule never changes once its cards exist; a new rule starts with a new month")
    existing = {p.stem for p in mdir.glob("F*.yaml")} if mdir.exists() else set()
    log = (mdir / "LOG.md").read_text(encoding="utf-8") if (mdir / "LOG.md").exists() else ""
    out = {"month": month, "rule_sha256": rule_hash, "dir": str(mdir), "periods": []}
    house = int(rule["houses"][0])
    for start in periods(rule, month):
        w = windows(rule, start)
        mine = sorted(c for c in existing if c.startswith(f"F{start.isoformat()}-"))
        rep = {"period": start.isoformat(), "base": w["base"], "target": w["target"],
               "freeze_by": w["deadline"].strftime("%Y-%m-%dT%H:%MZ"), "frozen": [], "refused": {}}
        out["periods"].append(rep)
        if now < w["base_closes"]:
            rep["status"] = f"waiting: the base closes {w['base_closes'].strftime('%Y-%m-%dT%H:%MZ')}"
            continue
        if now >= w["deadline"]:
            seen = mine or f"factory period {start.isoformat()}:" in log
            rep["status"] = f"closed: {len(mine)} card(s)" if seen else "missed: no run inside the freeze window"
            if not seen and mdir.exists():
                _note(mdir, f"factory period {start.isoformat()}: missed (no run before {rep['freeze_by']})", now)
            continue
        days = store.load_daily(house)["day"]
        if not len(days) or str(days.max()) < w["base"][1]:
            rep["status"] = f"waiting: the data branch ends {days.max() if len(days) else None}"
            continue
        cards, read = build(rule, rule_hash, start, store, config_dir)
        rep["read"] = read
        mdir.mkdir(parents=True, exist_ok=True)
        if not fixed.exists():
            fixed.write_bytes(rule_bytes(rule_path))
        calls = {k: sum(v == k for v in read.values()) for k in sorted(set(read.values()))}
        _note(mdir, f"factory period {start.isoformat()}: rule {rule_hash[:12]}, {len(cards)} card(s) of "
                    f"{len(rule['goods'])} goods; read {calls}", now)
        for c in cards:
            path, text = mdir / f"{c['id']}.yaml", card_text(c)
            if path.exists():
                have = path.read_text(encoding="utf-8")
                if "\nfrozen:" in have:
                    rep["frozen"].append(c["id"])
                    continue
                if _before_frozen(have) != text:
                    rep["refused"][c["id"]] = "an unfrozen card from an earlier run differs (the data changed)"
                    continue
            else:
                path.write_text(text, encoding="utf-8")
            try:
                pr.freeze(path, mdir, store, now, repo, config_dir)
                rep["frozen"].append(c["id"])
            except pr.CardError as exc:
                rep["refused"][c["id"]] = str(exc)
                path.unlink()
        rep["status"] = f"open: {len(rep['frozen'])} frozen, {len(rep['refused'])} refused"
    return out


def _note(mdir: Path, line: str, now: datetime) -> None:
    text = (mdir / "LOG.md").read_text(encoding="utf-8") if (mdir / "LOG.md").exists() else ""
    if line.split(":")[0] + ":" in text:      # one line per period
        return
    if not text:
        (mdir / "LOG.md").write_text("# Factory log\n\nOne dated line per period, freeze and score, written by "
                                     "`wowgold predict`. Never edited.\n\n", encoding="utf-8")
    pr._log(mdir, line, now)


def report_text(rep: dict) -> str:
    lines = [f"factory {rep['month']} (rule {rep['rule_sha256'][:12]}), {rep['dir']}"]
    for p in rep["periods"]:
        lines.append(f"  {p['period']}: base {p['base'][0]}..{p['base'][1]}, target {p['target'][0]}.."
                     f"{p['target'][1]}, freeze by {p['freeze_by']}: {p['status']}")
        for cid in p["frozen"]:
            lines.append(f"    frozen {cid}")
        for cid, why in p["refused"].items():
            lines.append(f"    refused {cid}: {why}")
    return "\n".join(lines)

