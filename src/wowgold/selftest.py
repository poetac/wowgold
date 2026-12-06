"""End-to-end self test on a simulated market (no Blizzard API needed).

Simulates ~10 days of hourly snapshots for a handful of items with a realistic commodity order book
(sales from the bottom, new listings, cancellations, expiries, a pre-raid run-up for fire items and a
crash/spike), runs every pipeline stage, and checks the outputs. Used by CI and by future sessions to
verify changes: `wowgold selftest`.
"""

from __future__ import annotations

import json
import math
import os
import random
import shutil
import tempfile
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from email.utils import format_datetime
from pathlib import Path

from .blizzard import ApiResponse

ITEMS = {
    # id: (name, base copper, daily sales, kind)
    13468: ("Black Lotus", 100_000, 120, "c"),
    4375: ("Small Flame Sac", 600, 400, "c"),
    6049: ("Fire Protection Potion", 4_500, 150, "c"),
    6372: ("Swiftness Potion", 400, 900, "c"),
    12360: ("Arcanite Bar", 330_000, 40, "c"),
    13446: ("Major Healing Potion", 9_000, 300, "c"),
    14047: ("Runecloth", 2_500, 2500, "c"),
    4304: ("Thick Leather", 800, 600, "c"),
    15417: ("Devilsaur Leather", 60_000, 30, "c"),
    12784: ("Arcanite Reaper", 1_800_000, 1, "i"),
}
META = [
    {"id": 13468, "name": "Black Lotus", "quality": "UNCOMMON", "class_id": 7, "subclass_id": 9, "sell": 1000},
    {"id": 4375, "name": "Small Flame Sac", "quality": "COMMON", "class_id": 7, "subclass_id": 11, "sell": 150},
    {"id": 6049, "name": "Fire Protection Potion", "quality": "COMMON", "class_id": 0, "subclass_id": 1, "sell": 300},
    {"id": 6372, "name": "Swiftness Potion", "quality": "COMMON", "class_id": 0, "subclass_id": 1, "sell": 50},
    {"id": 12360, "name": "Arcanite Bar", "quality": "UNCOMMON", "class_id": 7, "subclass_id": 7, "sell": 10000},
    {"id": 13446, "name": "Major Healing Potion", "quality": "COMMON", "class_id": 0, "subclass_id": 1, "sell": 1000},
    {"id": 14047, "name": "Runecloth", "quality": "COMMON", "class_id": 7, "subclass_id": 5, "sell": 400},
    {"id": 4304, "name": "Thick Leather", "quality": "COMMON", "class_id": 7, "subclass_id": 6, "sell": 900},
    {"id": 15417, "name": "Devilsaur Leather", "quality": "UNCOMMON", "class_id": 7, "subclass_id": 6, "sell": 2000},
    {"id": 12784, "name": "Arcanite Reaper", "quality": "EPIC", "class_id": 2, "subclass_id": 1, "req_level": 58, "sell": 100000},
]


@dataclass
class Listing:
    id: int
    item: int
    qty: int
    unit: int
    expires: datetime


class SimMarket:
    def __init__(self, start: datetime, seed: int = 7):
        self.rng = random.Random(seed)
        self.t = start
        self.next_id = 1_000_000
        self.book: list[Listing] = []
        self.raid = datetime(2026, 12, 9, 15, tzinfo=timezone.utc)
        for item in ITEMS:
            for _ in range(25):
                self._post(item)

    def price_level(self, item: int) -> float:
        name, base, _, _ = ITEMS[item]
        days_to_raid = (self.raid - self.t).total_seconds() / 86400
        bump = 0.0
        if name in ("Small Flame Sac", "Fire Protection Potion") and days_to_raid < 14:
            bump = 0.45 * max(0.0, (14 - days_to_raid) / 14) ** 1.5
        drift = -0.01 * (self.t - datetime(2026, 11, 20, tzinfo=timezone.utc)).days / 7
        hour = self.t.hour
        cycle = 0.04 * math.sin((hour - 2) / 24 * 2 * math.pi)  # evenings pricier
        return base * math.exp(bump + drift + cycle)

    def _post(self, item: int, qty: int | None = None, price_mult: float | None = None) -> None:
        level = self.price_level(item)
        mult = price_mult if price_mult is not None else math.exp(self.rng.gauss(0.05, 0.08))
        kind = ITEMS[item][3]
        q = 1 if kind == "i" else (qty or self.rng.choice([1, 5, 10, 20, 20, 40]))
        dur = self.rng.choice([2, 8, 24, 24])
        self.book.append(Listing(self.next_id, item, q, max(1, int(level * mult)), self.t + timedelta(hours=dur)))
        self.next_id += 1

    def step(self) -> None:
        self.t += timedelta(hours=1)
        self.book = [l for l in self.book if l.expires > self.t]
        for item, (_, _, sales_day, kind) in ITEMS.items():
            demand = self.rng.poisson(sales_day / 24) if hasattr(self.rng, "poisson") else int(max(0, self.rng.gauss(sales_day / 24, math.sqrt(sales_day / 24 + 1))))
            ls = sorted([l for l in self.book if l.item == item], key=lambda l: (l.unit, -l.id))
            for l in ls:  # buyers take the cheapest first; newest first at equal price
                if demand <= 0:
                    break
                take = min(demand, l.qty)
                l.qty -= take
                demand -= take
            self.book = [l for l in self.book if l.qty > 0]
            n_new = max(1, int(self.rng.gauss(sales_day / 24 / 8 + 1, 1)))
            for _ in range(n_new):
                self._post(item)
            if self.rng.random() < 0.05 and ls:  # a cancellation somewhere up the book
                victim = ls[-1]
                self.book = [l for l in self.book if l.id != victim.id]
        # scripted anomalies near the end: a Thick Leather dump far below vendor price, a Devilsaur spike
        self.steps = getattr(self, "steps", 0) + 1
        if self.steps == 236:
            for _ in range(6):
                self._post(4304, qty=20, price_mult=0.3)
            self.book = [l for l in self.book if l.item != 15417]
            self._post(15417, qty=2, price_mult=3.5)

    def payloads(self) -> tuple[ApiResponse, ApiResponse]:
        lm = format_datetime(self.t, usegmt=True)
        comm, items = [], []
        tl = lambda l: "SHORT" if (l.expires - self.t) < timedelta(minutes=30) else "MEDIUM" if (l.expires - self.t) < timedelta(hours=2) else "LONG" if (l.expires - self.t) < timedelta(hours=12) else "VERY_LONG"
        for l in self.book:
            if ITEMS[l.item][3] == "c":
                comm.append({"id": l.id, "item": {"id": l.item}, "quantity": l.qty, "unit_price": l.unit, "time_left": tl(l)})
            else:
                items.append({"id": l.id, "item": {"id": l.item}, "quantity": 1, "buyout": l.unit, "time_left": tl(l)})
        return (ApiResponse(200, {"auctions": items}, lm, "sim://items"), ApiResponse(200, {"auctions": comm}, lm, "sim://comm"))


class FakeClient:
    configured = True

    def __init__(self, market: SimMarket):
        self.m = market
        self._cache = None

    def auctions(self, ruleset, house, if_modified_since=None):
        self._cache = self.m.payloads()
        if if_modified_since and if_modified_since == self._cache[0].last_modified:
            return ApiResponse(304, None, if_modified_since, "sim")
        return self._cache[0]

    def commodities(self, ruleset, house, if_modified_since=None):
        c = self._cache or self.m.payloads()
        if if_modified_since and if_modified_since == c[1].last_modified:
            return ApiResponse(304, None, if_modified_since, "sim")
        return c[1]


def main() -> int:
    from .collect import run_collection
    from .config import Paths, Settings
    from .pipeline import analyze, build_site, load_context
    from .store import Store

    tmp = Path(tempfile.mkdtemp(prefix="wowgold-selftest-"))
    os.environ["WOWGOLD_DATA"] = str(tmp / "data")
    os.environ["WOWGOLD_CACHE"] = str(tmp / "cache")
    os.environ["WOWGOLD_SITE_OUT"] = str(tmp / "site")
    paths = Paths()
    paths.ensure()
    settings = Settings.load(paths)
    settings.raw["game"]["houses"]["hourly"] = [114]
    settings.raw["game"]["houses"]["daily_only"] = []
    settings.raw["game"]["houses"]["watch"] = []    # the simulated API answers every house id: nothing to watch for
    store = Store(paths.data, paths.cache)
    store.add_items_meta(META)
    start = datetime(2026, 11, 26, 0, tzinfo=timezone.utc)
    market = SimMarket(start)
    client = FakeClient(market)
    tracked = set(ITEMS)
    # the collector distrusts a Last-Modified ahead of its clock, so it runs on the simulated clock: ten fixed days
    # from Nov 26 would otherwise sit in the future until Dec 6 and every snapshot past "now" would be redated
    from unittest import mock

    from . import collect as _collect
    with mock.patch.object(_collect, "now_utc", lambda: market.t + timedelta(minutes=1)):
        for _ in range(24 * 10):
            market.step()
            run_collection(client, settings, paths, tracked)
    # a fake addon upload so the ledger path is exercised
    sync = paths.data / "sync" / "acct-selftest"
    sync.mkdir(parents=True, exist_ok=True)
    t = int(market.t.timestamp())
    sync.joinpath("WowGold.lua").write_text(f"""
WowGoldDB = {{
	["schema"] = 1,
	["chars"] = {{
		["Testpriest"] = {{
			["name"] = "Testpriest", ["faction"] = "Horde", ["level"] = 38, ["money"] = 1250000, ["moneyAt"] = {t},
			["professions"] = {{ {{ ["name"] = "Herbalism", ["rank"] = 150, ["max"] = 225, }}, }},
			["bags"] = {{ ["at"] = {t}, ["items"] = {{ [4375] = 60, [6372] = 20, [15417] = 1, }}, }},
			["bank"] = {{ ["at"] = {t}, ["items"] = {{ [4375] = 40, }}, }},
		}},
	}},
	["log"] = {{
		{{ ["t"] = {t - 86400 * 3}, ["c"] = "Testpriest", ["e"] = "buy", ["item"] = 4375, ["qty"] = 40, ["unit"] = 550, ["total"] = 22000, }},
		{{ ["t"] = {t - 3600}, ["c"] = "Testpriest", ["e"] = "sold", ["item"] = 6372, ["qty"] = 10, ["net"] = 3800, }},
	}},
}}
""", encoding="utf-8")
    from . import ledger
    rep = ledger.ingest_sync(store)
    ctx = load_context(paths, settings)
    ctx.now = market.t + timedelta(minutes=20)
    analyze(ctx)
    build_site(ctx)
    errors = list(ctx.health["errors"])
    # the health check reads the collector's own files: ten unbroken simulated days have no missed hour and no alert
    from . import health
    hr = health.report(store, settings, now=ctx.now)
    checks = {
        "health_sees_every_hour": hr["status"] != "alert" and any(d["closed"] for d in hr["market_days"])
        and all(d["missed"] == 0 for d in hr["market_days"] if d["closed"]),
        "hourly_rows": len(ctx.hourly) > 1000,
        "view_items": len(ctx.view) >= 8,
        "sales_estimated": float(ctx.view["sold_day_lo"].fillna(0).sum()) > 0,
        "forecast_rows": len(ctx.fc_points) > 0,
        "fire_items_forecast_up": bool(ctx.fc_summary.loc[6049, "best_median"] > ctx.fc_summary.loc[6049, "level"]) if 6049 in ctx.fc_summary.index else False,
        "plan_built": bool(ctx.plan.get("headline")),
        "anomalies_found": len(ctx.anomalies) > 0,
        "vendor_arb_found": any(a["type"] == "vendor_arb" for a in ctx.anomalies),
        "positions": len(ctx.portfolio.get("positions", [])) >= 2,
        "ingest": rep["files"] == 1 and rep["new_events"] == 2,
        "site_files": (paths.site_out / "data" / "plan.json").exists() and (paths.site_out / "addon" / "WowGold_Data.lua").exists(),
        "no_step_errors": not errors,
    }
    sold_est = {i: (round(float(ctx.view.at[i, "sold_day_lo"] or 0)), round(float(ctx.view.at[i, "sold_day_hi"] or 0))) for i in ctx.view.index}
    true_sales = {i: v[2] for i, v in ITEMS.items()}
    report = {"checks": checks, "errors": errors, "tmp": str(tmp), "plan": ctx.plan.get("headline"),
              "best": [(b["name"], b["kind"], b["expected_return"]) for b in ctx.best][:6],
              "wild": [(b["name"], b["kind"]) for b in ctx.wild][:6],
              "anomalies": [a["headline"] for a in ctx.anomalies][:6],
              "sales_est_vs_true": {ITEMS[i][0]: (sold_est.get(i), true_sales[i]) for i in ITEMS if i in sold_est}}
    print(json.dumps(report, indent=1, default=str))
    ok = all(checks.values())
    if ok and not os.environ.get("WOWGOLD_KEEP_SELFTEST"):
        shutil.rmtree(tmp, ignore_errors=True)
    return 0 if ok else 1
