#!/usr/bin/env python3
"""The next weeks' events turned into hold-or-sell numbers for goods he gathers or makes himself.

For each good in a list (a CSV he or a session writes: name, units he expects to have, optionally the event to sell
into), on one house:

  today      the usual low: the median hourly lowest listing over the last 24 hours of data (the daily rows'
             min_med of the last market day when the good has no hourly rows)
  floor      the merchant's price (static item data with the client's vendor table): what an unsold unit is worth
  sales/day  the median of the daily rows' sold_lo (units that left the book and were counted as sold, lower bound)
             over the last market days; "absorbable" is a tenth of that over the selling window, the most one seller
             should put in without being the market
  lift       Faire drop hand-ins (tag dmf_drop): November's measured day-3 multiple of the merchant price for that
             good (research/history/analogs.yaml, event_studies_2026_11; the group's median where the good was not
             measured), taken at half its height for the central case (the trade is crowded: speculators hold stock
             bought at the merchant floor, research lab notes of Nov 29-Dec 1) and at full height for the upside.
             Every other good: the accepted priors (config/priors.yaml through wowgold.forecast.item_effect, the
             forecast's own function, unchanged), the best day in the horizon against today:
             exp(effect(best day) - effect(now)) - 1, with the prior's sd for the range.
  extra      per unit, holding to the best day instead of selling today: 0.95 x (target - today). The deposit of
             the later listing is paid either way and comes back when it sells.
  worst      per unit, if the lift does not come: Faire drops go back to the merchant price (November: back at it by
             the last day), so worst = floor - 0.95 x today - the deposit of a failed listing; other goods fall by
             1.28 sd of the prior (at least 0.25 in log, a stated assumption for three weeks of ordinary noise), never
             under the floor.
  rank       units (capped at absorbable) x extra. A negative extra reads "sell now".

Nothing here changes a model or a prior: it reads them. Derived numbers only; prices are copper.

Run (a copy of the data branch, never the branch itself):
  WOWGOLD_DATA=/tmp/ds python research/studies/event_plan.py --goods goods.csv [--now 2026-12-02T12:00Z] [--days 21]
goods.csv: name,units[,event]   (event: an event id or type from config/calendar.yaml to restrict the lift to)
"""
from __future__ import annotations

import argparse
import csv
import math
import sys
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
sys.path.insert(0, str(ROOT / "src"))

CUT = 0.05
SHARE_OF_SALES = 0.10      # absorbable: a tenth of a day's counted sales, per day of the window
FAIRE_CENTRAL = 0.5        # the crowded Faire: half November's height for the central case
NOISE_LOG = 0.25           # three weeks of ordinary noise when a prior's sd is smaller (stated assumption)
Z = 1.28                   # the 10% / 90% points of a normal


@dataclass
class Row:
    name: str
    units: int
    today: float
    floor: float
    sales_day: float
    window_days: float
    sell_on: str
    target: float
    upside: float
    worst_price: float
    deposit_unit: float
    basis: str

    @property
    def absorbable(self) -> int:
        return absorbable(self.sales_day, self.window_days)

    @property
    def extra_unit(self) -> float:
        return (1 - CUT) * (self.target - self.today)

    @property
    def worst_unit(self) -> float:
        return worst_unit(self.today, self.worst_price, self.deposit_unit)

    @property
    def held(self) -> int:
        return min(self.units, self.absorbable) if self.extra_unit > 0 else self.units

    def totals(self) -> tuple[float, float, float]:
        """(expected extra, upside extra, worst) in copper for the units he would hold."""
        n = self.held
        return n * self.extra_unit, n * (1 - CUT) * (self.upside - self.today), n * self.worst_unit


# ------------------------------------------------------------------------------------------------ pure parts
def faire_target(floor: float, multiple: float, height: float) -> float:
    """The day-2-to-3 price: the merchant price times November's multiple at a share of its height. A good already
    above it is not expected to climb further (the target is not raised to today's price)."""
    return floor * (1.0 + height * max(0.0, multiple - 1.0))


def prior_gain(effects: list[float], now_effect: float) -> tuple[int, float]:
    """(index of the best day, exp gain against now) from the prior's daily effects (log)."""
    if not effects:
        return 0, 0.0
    i = max(range(len(effects)), key=lambda k: effects[k])
    return i, math.exp(effects[i] - now_effect) - 1.0


def worst_unit(today: float, worst_price: float, deposit_unit: float) -> float:
    """What holding loses per unit against selling today when the lift does not come."""
    return (1 - CUT) * worst_price - (1 - CUT) * today - deposit_unit if worst_price > 0 else -(1 - CUT) * today


def absorbable(sales_day: float, window_days: float) -> int:
    return int(max(0.0, sales_day) * SHARE_OF_SALES * max(1.0, window_days))


def prior_worst(today: float, floor: float, sd: float) -> float:
    return max(floor, today * math.exp(-Z * max(sd, NOISE_LOG)))


def read_goods(path: Path) -> list[dict]:
    with open(path, newline="", encoding="utf-8") as f:
        rows = [r for r in csv.DictReader(f) if (r.get("name") or "").strip() and not r["name"].startswith("#")]
    return [{"name": r["name"].strip(), "units": int(float(r.get("units") or 0)),
             "event": (r.get("event") or "").strip()} for r in rows]


# ------------------------------------------------------------------------------------------------ data parts
def faire_multiples() -> tuple[dict[str, float], float]:
    import yaml
    a = yaml.safe_load((ROOT / "research" / "history" / "analogs.yaml").read_text(encoding="utf-8"))
    def find(o):
        if isinstance(o, dict):
            if "darkmoon_faire_2026_11_09" in o:
                return o["darkmoon_faire_2026_11_09"]
            for v in o.values():
                r = find(v)
                if r:
                    return r
        if isinstance(o, list):
            for v in o:
                r = find(v)
                if r:
                    return r
        return None
    f = find(a) or {}
    drops = f.get("drops_day3_vs_nov8") or {}
    return dict(drops.get("ratio_by_item") or {}), float((f.get("drops_x_merchant_price") or {}).get("day3", 1.76))


def build(goods: list[dict], now: datetime | None, days: int, house: int) -> tuple[list[Row], datetime]:
    from wowgold import plan as P
    from wowgold.config import Paths
    from wowgold.forecast import event_types_of, item_effect
    from wowgold.pipeline import load_context

    ctx = load_context(Paths())
    meta, uni, st = ctx.meta, ctx.universe, ctx.store
    by_name = {}
    for i, m in meta.items():
        n = (m.get("name") or "").lower()
        if n and (n not in by_name or i < by_name[n]):
            by_name[n] = i
    hourly = st.load_hourly(house, days=3, end=now)
    if now is None:
        now = hourly["ts"].max().to_pydatetime() if not hourly.empty else datetime.now(timezone.utc)
    hourly = hourly[(hourly["ts"] <= now) & (hourly["ts"] > now - timedelta(hours=24)) & (hourly["min"] > 0)]
    daily = st.load_daily(house)
    daily = daily[daily["day"].astype(str) < now.strftime("%Y-%m-%d")]
    last_days = sorted(daily["day"].astype(str).unique())[-4:]
    daily = daily[daily["day"].astype(str).isin(last_days)]
    events = ctx.calendar.occurrences(now - timedelta(days=30), now + timedelta(days=days + 1))
    ratios, ratio_default = faire_multiples()
    faire = [e for e in events if e.type == "darkmoon_faire" and e.start > now - timedelta(days=3)]

    rows = []
    for g in goods:
        item = by_name.get(g["name"].lower())
        if item is None:
            print(f"  not found: {g['name']}", file=sys.stderr)
            continue
        m = meta.get(item) or {}
        floor = float(m.get("sell") or 0)
        h = hourly[hourly["item"] == item]
        d = daily[daily["item"] == item].sort_values("day")
        if len(h):
            today = float(h["min"].median())
        elif len(d) and d["min_med"].notna().any():
            today = float(d["min_med"].dropna().iloc[-1])
        else:
            print(f"  no price: {g['name']}", file=sys.stderr)
            continue
        sales_day = float(d["sold_lo"].median()) if len(d) else 0.0
        tags = uni.tags_for(item, meta)
        ev = [e for e in events if not g["event"] or g["event"] in (e.id, e.type) or g["event"] in event_types_of(e)]
        if "dmf_drop" in tags and faire and (not g["event"] or g["event"] in ("darkmoon_faire", faire[0].id)):
            e = faire[0]
            mult = float(ratios.get(m.get("name"), ratio_default))
            target = faire_target(floor, mult, FAIRE_CENTRAL)
            upside = faire_target(floor, mult, 1.0)
            sell_on = e.start + timedelta(days=1)
            window = 2.0
            worst_price = floor
            basis = f"Faire Nov x{mult:.2f} merchant, central at half height"
        else:
            now_eff = item_effect(tags, ev, ctx.priors, now)[0]
            daily_eff, sds = [], []
            for k in range(days + 1):
                eff, sd, _ = item_effect(tags, ev, ctx.priors, now + timedelta(days=k))
                daily_eff.append(eff)
                sds.append(sd)
            k, gain = prior_gain(daily_eff, now_eff)
            sd = sds[k]
            target = today * (1 + gain)
            upside = today * math.exp(math.log1p(gain) + Z * sd)
            sell_on = now + timedelta(days=k)
            window = 3.0
            worst_price = prior_worst(today, floor, sd)
            drivers = item_effect(tags, ev, ctx.priors, sell_on)[2]
            basis = "prior " + (", ".join(drivers) if drivers and gain > 1e-4 else "none (no lift in the horizon)")
        hours = P.listing_hours(target, floor)
        dep = P.deposit(1, floor, hours) if floor > 0 else 1
        rows.append(Row(g["name"], g["units"], today, floor, sales_day, window, f"{sell_on:%b %d}", target, upside,
                        worst_price, float(dep), basis))
    return rows, now


def render(rows: list[Row], now: datetime) -> str:
    from wowgold.money import fmt
    out = [f"Event plan from {now:%Y-%m-%d %H:%M} UTC (house prices are the usual low; copper shown as g s c)", "",
           "| good | units | today | floor | sell on | target (up) | extra/unit | worst/unit | sales/day | absorb | "
           "expected | worst | basis |",
           "|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for r in sorted(rows, key=lambda r: -r.totals()[0]):
        e, up, w = r.totals()
        out.append(f"| {r.name} | {r.held}/{r.units} | {fmt(r.today)} | {fmt(r.floor)} | {r.sell_on} | {fmt(r.target)} "
                   f"({fmt(r.upside)}) | {fmt(r.extra_unit)} | {fmt(r.worst_unit)} | {r.sales_day:.0f} | {r.absorbable} | "
                   f"{fmt(e)} | {fmt(w)} | {r.basis} |")
    out += ["", "units: held/expected (held is capped at absorbable when holding pays). A negative extra: sell now."]
    return "\n".join(out)


def main(argv=None) -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--goods", required=True, type=Path)
    ap.add_argument("--now", default=None)
    ap.add_argument("--days", type=int, default=21)
    ap.add_argument("--house", type=int, default=114)
    a = ap.parse_args(argv)
    now = datetime.strptime(a.now, "%Y-%m-%dT%H:%MZ").replace(tzinfo=timezone.utc) if a.now else None
    rows, now = build(read_goods(a.goods), now, a.days, a.house)
    print(render(rows, now))


if __name__ == "__main__":
    main()
