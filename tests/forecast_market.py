"""The selftest's simulated market as forecast inputs (hourly rows and the market view), for the forecast tests.

Same seed, start and 240 hourly steps as `wowgold selftest`, collected into a temporary store; tags, calendar and
priors are fixed here (not read from config/) so a research update to the real priors does not move the reference."""

from __future__ import annotations

import os
import tempfile
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pandas as pd

from wowgold.calendar import Calendar, Event
from wowgold.forecast import Priors

TAGS = {6049: ["raid_consumable", "resist_fire"], 4375: ["raid_consumable", "resist_fire"],
        13446: ["raid_consumable"], 14047: ["lowlevel_mat"], 15417: ["pre_raid_bis"]}
PRIORS = {
    "event_types": {"raid_unlock": {"tags": {
        "raid_consumable": {"runup": 0.30, "lead_days": 14, "peak_days": -1, "persist": 0.5, "decay_days": 21,
                            "sd": 0.25, "confidence": 0.4},
        "resist_fire": {"runup": 0.33, "lead_days": 14, "peak_days": -1, "persist": 0.4, "decay_days": 21,
                        "sd": 0.35, "confidence": 0.35},
        "pre_raid_bis": {"runup": 0.06, "lead_days": 10, "peak_days": -2, "persist": -1.5, "decay_days": 45,
                         "sd": 0.2, "confidence": 0.3}}}},
    "lifecycle_drift_per_week": {"raid_consumable": {"early": -0.04, "late": 0.0, "switch_weeks_after_launch": 12},
                                 "lowlevel_mat": 0.03, "pre_raid_bis": -0.01},
}
LAUNCH = datetime(2026, 11, 4, tzinfo=timezone.utc)
_CACHE: dict = {}


def calendar() -> Calendar:
    return Calendar([Event(id="raid-test", name="Raid", type="raid_unlock",
                           start=datetime(2026, 12, 9, 15, tzinfo=timezone.utc))], [])


def priors() -> Priors:
    return Priors(PRIORS)


def market() -> tuple[pd.DataFrame, pd.DataFrame, datetime]:
    """(hourly, view, now) of the selftest market (built once per process, ~6 s)."""
    if "m" in _CACHE:
        h, v, now = _CACHE["m"]
        return h.copy(), v.copy(), now
    from wowgold.analytics import market_view
    from wowgold.collect import run_collection
    from wowgold.config import Paths, Settings
    from wowgold.selftest import ITEMS, META, FakeClient, SimMarket
    from wowgold.store import Store

    tmp = Path(tempfile.mkdtemp(prefix="wowgold-fcmarket-"))
    keep = {k: os.environ.get(k) for k in ("WOWGOLD_DATA", "WOWGOLD_CACHE", "WOWGOLD_SITE_OUT")}
    os.environ["WOWGOLD_DATA"], os.environ["WOWGOLD_CACHE"] = str(tmp / "data"), str(tmp / "cache")
    os.environ["WOWGOLD_SITE_OUT"] = str(tmp / "site")
    try:
        paths = Paths()
        paths.ensure()
        settings = Settings.load(paths)
        settings.raw["game"]["houses"]["hourly"] = [114]
        settings.raw["game"]["houses"]["daily_only"] = []
        settings.raw["game"]["houses"]["watch"] = []     # the simulated API answers every house id
        store = Store(paths.data, paths.cache)
        store.add_items_meta(META)
        sim = SimMarket(datetime(2026, 11, 26, 0, tzinfo=timezone.utc))
        client = FakeClient(sim)
        # the collector distrusts a Last-Modified ahead of its clock: it runs on the simulated clock, as the selftest's
        from unittest import mock

        from wowgold import collect as _collect
        with mock.patch.object(_collect, "now_utc", lambda: sim.t + timedelta(minutes=1)):
            for _ in range(24 * 10):
                sim.step()
                run_collection(client, settings, paths, set(ITEMS))
        now = sim.t + timedelta(minutes=20)
        hourly = store.load_hourly(114, days=21, end=now)
    finally:
        for k, val in keep.items():
            if val is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = val
    view = market_view(hourly, lookback_days=7)
    view = view[(view["mkt"] > 0) & (view["min"] > 0)].copy()
    view["tags"] = [TAGS.get(int(i), []) for i in view.index]
    _CACHE["m"] = (hourly, view, now)
    return hourly.copy(), view.copy(), now
