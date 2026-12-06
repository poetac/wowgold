"""Fuzzing the analysis half of the pipeline (analyze -> learn -> build_site) on perturbed simulated data.

On Nov 30 a NaN from a day that had just closed stopped three runs and left the dashboard stale for 50 minutes. This
harness looks for the next one before the market finds it: it builds the self test's simulated market once, then
runs the analysis on copies of it with one or more perturbations (an item with a single snapshot, all-NaN prices,
zero quantities, an empty house, a day of one hour, an item that vanishes and returns, huge prices, an empty ledger,
the clock exactly on the day boundary, a different time zone, an item absent from the metadata, names with quotes,
newlines and unicode, torn CSV lines, state files of the wrong shape, earlier runs whose logs the last one scores;
since Dec 2: other houses (full, compact with gzipped days, daily-only) and gzipped days cut short or garbled, the
forecast switches (v2 live or as legacy's shadow, the cross-house offset, the drift, best-target and band settings),
and odd uploads read by the run's own ingest steps). Each run goes through the run's own steps (pipeline.learn too).
Every run must finish with no step error, write an addon file that parses as Lua and whose
payload is strict JSON, and write dashboard JSON that a browser accepts (no NaN/Infinity) with no "NaN", "Infinity",
"undefined", "NaT" or "<NA>" in its text; a module that logged or noted a swallowed exception fails it too, as does
a shadow forecast that failed, a forecast point that is not a finite price inside its band, a NaN in what the run
logged for later runs (learn/, state/), and an addon data file that the addon itself (mocked WoW, lupa) drops a field
of or draws a page of with an error.

The regular tests run every perturbation once, in five combined cases (about 20 s with the shared market). The long
fuzz runs each perturbation on its own and N random combinations of one to four (about 2 s a case):

    WOWGOLD_FUZZ=200 PYTHONPATH=src pytest -q tests/test_fuzz_pipeline.py            # fixed cases + 200 seeded
    WOWGOLD_FUZZ=200 WOWGOLD_FUZZ_SEED=5000 ...                                       # another 200 seeds
    WOWGOLD_FUZZ_SITE=1 ...      # also every dashboard page in headless Chrome (tests/site_smoke.js; ~6 s a case)
A failing case names its seed and perturbations; run_case(base, dir, names, seed) replays it.
"""

from __future__ import annotations

import json
import logging
import os
import random
import re
import shutil
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest import mock

import numpy as np
import pandas as pd
import pytest

from wowgold.store import DAILY_COLUMNS, HOURLY_COLUMNS

SIM_DAYS = 6
BAD_TEXT = re.compile(r"\bNaN\b|\bnan\b|-?Infinity|\binf\b|\bundefined\b|\bNaT\b|<NA>")
EXC_NAME = re.compile(r"\b[A-Z]\w*(Error|Exception)\b")
PRICE_COLS = ["min", "mkt", "p10", "p25", "p50", "cost10"]
NAMES = ['Quote "Sac"', "Back\\slash", "New\nLine", "Tab\tand\rCR", "Ünïcödé Ⓡ 草 \U0001F525", "]==] close", "]]",
         "-- comment", "\x00nul", "'single'", "<script>alert(1)</script>", "x" * 400, ""]


# a few recipes over the simulated goods, so crafting, the reagent watch and make costs run too
RECIPES = [
    {"id": 1, "name": "Fire Protection Potion", "profession": "Alchemy", "skill": 165, "crafted_item": 6049,
     "crafted_qty": 1, "reagents": [[4375, 1], [6372, 1]]},
    {"id": 2, "name": "Arcanite Reaper", "profession": "Blacksmithing", "skill": 300, "crafted_item": 12784,
     "crafted_qty": 1, "reagents": [[12360, 5], [15417, 2]]},
    {"id": 3, "name": "Transmute: Arcanite", "profession": "Alchemy", "skill": 275, "crafted_item": 12360,
     "crafted_qty": 1, "reagents": [[13468, 1], [14047, 2]], "cooldown": 86400},
    {"id": 4, "name": "Major Healing Potion", "profession": "Alchemy", "skill": 275, "crafted_item": 13446,
     "crafted_qty": 1, "reagents": [[13468, 1], [4304, 2]]},
]


# ---------------------------------------------------------------------------------------------------------------- base
def _build_base(root: Path) -> datetime:
    """The self test's simulated market for SIM_DAYS days, collected into root/data (the collector's own files)."""
    from wowgold import collect as _collect, ledger
    from wowgold.collect import run_collection
    from wowgold.selftest import ITEMS, META, FakeClient, SimMarket
    from wowgold.store import Store

    paths = _paths(root)
    paths.ensure()
    settings = _settings(paths)
    store = Store(paths.data, paths.cache)
    store.add_items_meta(META)
    market = SimMarket(datetime(2026, 11, 26, 0, tzinfo=timezone.utc))
    client = FakeClient(market)
    with mock.patch.object(_collect, "now_utc", lambda: market.t + timedelta(minutes=1)):
        for _ in range(24 * SIM_DAYS):
            market.step()
            run_collection(client, settings, paths, set(ITEMS))
    t = int(market.t.timestamp())
    sync = paths.data / "sync" / "acct-fuzz"
    sync.mkdir(parents=True, exist_ok=True)
    sync.joinpath("WowGold.lua").write_text(f"""
WowGoldDB = {{
	["schema"] = 1,
	["chars"] = {{
		["Fuzzpriest"] = {{
			["name"] = "Fuzzpriest", ["faction"] = "Horde", ["level"] = 38, ["money"] = 1250000, ["moneyAt"] = {t},
			["professions"] = {{ {{ ["name"] = "Herbalism", ["rank"] = 150, ["max"] = 225, }}, }},
			["bags"] = {{ ["at"] = {t}, ["items"] = {{ [4375] = 60, [6372] = 20, [15417] = 1, }}, }},
		}},
	}},
	["log"] = {{
		{{ ["t"] = {t - 86400 * 3}, ["c"] = "Fuzzpriest", ["e"] = "buy", ["item"] = 4375, ["qty"] = 40, ["unit"] = 550, ["total"] = 22000, }},
		{{ ["t"] = {t - 3600}, ["c"] = "Fuzzpriest", ["e"] = "sold", ["item"] = 6372, ["qty"] = 10, ["net"] = 3800, }},
	}},
}}
""", encoding="utf-8")
    ledger.ingest_sync(store)
    store.append_jsonl("static/recipes.jsonl", RECIPES)
    store.write_json("static/vendor_prices.json", {"6372": 1000, "4304": 2500, "14047": 0}, indent=None)
    return market.t


def _paths(root: Path):
    from wowgold.config import Paths
    return Paths(data=root / "data", cache=root / "cache", site_out=root / "site")


def _settings(paths):
    from wowgold.config import Settings
    s = Settings.load(paths)
    s.raw["game"]["houses"]["hourly"] = [114]
    s.raw["game"]["houses"]["daily_only"] = []
    s.raw["game"]["houses"]["watch"] = []      # the simulated API answers every house id: nothing to watch for
    return s


@pytest.fixture(scope="module")
def base(tmp_path_factory):
    root = tmp_path_factory.mktemp("fuzzbase")
    end = _build_base(root)
    return root, end


# ------------------------------------------------------------------------------------------------------------ the case
class Case:
    """A copy of the base market whose hourly/daily rows, metadata and ledger a mutation may change."""

    def __init__(self, root: Path, end: datetime, rng: random.Random):
        self.root, self.rng = root, rng
        self.now = end + timedelta(minutes=20)
        self.tz: str | None = None
        self.after_save: list = []                # file-level damage, done to the written CSVs
        self.earlier: list[datetime] = []         # runs before the last one (their state is read by the next)
        self.between: list = []                   # damage done to that state before the last run
        self.other: pd.DataFrame | None = None     # house 117's hourly rows (the other faction), when a mutation adds them
        self.compact: pd.DataFrame | None = None   # house 111's hourly rows, compact columns, closed days gzipped
        self.daily_only: pd.DataFrame | None = None    # house 113's daily rows (a daily-only house)
        self.settings: dict[str, object] = {}      # dotted settings the run overrides (the forecast switches)
        self.data = root / "data"
        self.hourly = pd.concat([pd.read_csv(p) for p in sorted((self.data / "hourly").glob("*/*/*.csv"))],
                                ignore_index=True)
        self.daily = pd.concat([pd.read_csv(p) for p in sorted((self.data / "daily").glob("*/*.csv"))],
                               ignore_index=True)
        for col in HOURLY_COLUMNS[2:]:      # floats, so a mutation may write NaN or inf anywhere
            if col in self.hourly:
                self.hourly[col] = self.hourly[col].astype(float)
        for col in DAILY_COLUMNS[2:]:
            if col in self.daily:
                self.daily[col] = self.daily[col].astype(float)
        self.meta = [json.loads(x) for x in (self.data / "static" / "items.jsonl").read_text(encoding="utf-8").splitlines() if x.strip()]

    # helpers for mutations
    def items(self) -> list[int]:
        return sorted(int(i) for i in self.hourly["item"].unique())

    def pick(self) -> int:
        return self.rng.choice(self.items()) if len(self.hourly) else 4375

    def save(self) -> None:
        for d in ("hourly", "daily"):
            shutil.rmtree(self.data / d, ignore_errors=True)
        h = self.hourly.reindex(columns=HOURLY_COLUMNS)
        if len(h):
            day = pd.to_datetime(h["ts"], utc=True, errors="coerce").dt.strftime("%Y-%m-%d").fillna("2026-11-26")
            for dd, g in h.groupby(day):
                p = self.data / "hourly" / "114" / dd[:7] / f"{dd}.csv"
                p.parent.mkdir(parents=True, exist_ok=True)
                g.to_csv(p, index=False)
        if self.other is not None:
            o = self.other.reindex(columns=HOURLY_COLUMNS)
            day = pd.to_datetime(o["ts"], utc=True, errors="coerce").dt.strftime("%Y-%m-%d").fillna("2026-11-26")
            for dd, g in o.groupby(day):
                p = self.data / "hourly" / "117" / dd[:7] / f"{dd}.csv"
                p.parent.mkdir(parents=True, exist_ok=True)
                g.to_csv(p, index=False)
        if self.compact is not None:
            from wowgold.store import COMPACT_HOURLY_COLUMNS
            o = self.compact.reindex(columns=COMPACT_HOURLY_COLUMNS)
            day = pd.to_datetime(o["ts"], utc=True, errors="coerce").dt.strftime("%Y-%m-%d").fillna("2026-11-26")
            newest = day.max() if len(day) else None
            for dd, g in o.groupby(day):
                p = self.data / "hourly" / "111" / dd[:7] / f"{dd}.csv"
                p.parent.mkdir(parents=True, exist_ok=True)
                if dd == newest:
                    g.to_csv(p, index=False)
                else:       # a closed day of a non-primary house is gzipped (Store.apply_retention)
                    g.to_csv(p.with_name(p.name + ".gz"), index=False, compression={"method": "gzip", "mtime": 0})
        if self.daily_only is not None:
            o = self.daily_only.reindex(columns=DAILY_COLUMNS)
            for m, g in o.groupby(o["day"].astype(str).str[:7]):
                p = self.data / "daily" / "113" / f"{m}.csv"
                p.parent.mkdir(parents=True, exist_ok=True)
                g.to_csv(p, index=False)
        dl = self.daily.reindex(columns=DAILY_COLUMNS)
        if len(dl):
            for m, g in dl.groupby(dl["day"].astype(str).str[:7]):
                p = self.data / "daily" / "114" / f"{m}.csv"
                p.parent.mkdir(parents=True, exist_ok=True)
                g.to_csv(p, index=False)
        (self.data / "static" / "items.jsonl").write_text("".join(json.dumps(r) + "\n" for r in self.meta), encoding="utf-8")
        for f in self.after_save:
            f(self)


def _last_ts(c: Case) -> str:
    return str(c.hourly["ts"].max())


def _clone_item(c: Case, src: int, new: int, rows: pd.DataFrame | None = None) -> None:
    r = (c.hourly[c.hourly["item"] == src] if rows is None else rows).copy()
    r["item"] = new
    c.hourly = pd.concat([c.hourly, r], ignore_index=True)
    d = c.daily[c.daily["item"] == src].copy()
    d["item"] = new
    c.daily = pd.concat([c.daily, d], ignore_index=True)


# ----------------------------------------------------------------------------------------------------------- mutations
def m_single_snapshot(c: Case):
    """A new item seen in one snapshot only (the last one), in the metadata."""
    src = c.pick()
    last = c.hourly[(c.hourly["item"] == src) & (c.hourly["ts"] == _last_ts(c))]
    r = last.copy()
    r["item"] = 900001
    c.hourly = pd.concat([c.hourly, r], ignore_index=True)
    c.meta.append({"id": 900001, "name": "One Shot", "quality": "COMMON", "class_id": 7, "subclass_id": 5, "sell": 10})


def m_all_nan_prices(c: Case):
    """Every price of one item blank (a sold-out row, every hour)."""
    it = c.pick()
    c.hourly.loc[c.hourly["item"] == it, PRICE_COLS] = np.nan
    c.daily.loc[c.daily["item"] == it, ["min_low", "mkt_avg", "mkt_last", "p50_avg", "min_med"]] = np.nan


def m_nan_last_hour(c: Case):
    """The newest hour's prices blank for a few items (sold out at the day close)."""
    last = c.hourly["ts"] == _last_ts(c)
    pick = set(c.rng.sample(c.items(), min(3, len(c.items()))))
    c.hourly.loc[last & c.hourly["item"].isin(pick), PRICE_COLS + ["n", "qty", "d5", "d10", "d25"]] = np.nan


def m_zero_quantities(c: Case):
    it = c.pick()
    c.hourly.loc[c.hourly["item"] == it, ["n", "qty", "d5", "d10", "d25", "sold_lo", "sold_hi", "new_qty", "sold_sure"]] = 0
    c.daily.loc[c.daily["item"] == it, ["qty_avg", "qty_max", "n_avg", "sold_lo", "sold_hi", "new_qty", "d25_avg"]] = 0


def m_zero_prices(c: Case):
    it = c.pick()
    c.hourly.loc[c.hourly["item"] == it, PRICE_COLS] = 0


def m_empty_house(c: Case):
    """No hourly rows at all (the house never answered); the daily rows stay."""
    c.hourly = c.hourly.iloc[0:0]


def m_nothing(c: Case):
    """No rows anywhere: a brand new data branch."""
    c.hourly = c.hourly.iloc[0:0]
    c.daily = c.daily.iloc[0:0]


def m_one_hour_day(c: Case):
    """The newest market day has a single hour."""
    ts = pd.to_datetime(c.hourly["ts"], utc=True)
    day_start = (c.now - timedelta(hours=10)).replace(hour=10, minute=0, second=0, microsecond=0)
    keep = (ts < pd.Timestamp(day_start)) | (ts == pd.Timestamp(day_start))
    c.hourly = c.hourly[keep]
    c.now = day_start + timedelta(minutes=20)


def m_only_one_hour(c: Case):
    """The whole history is one snapshot."""
    c.hourly = c.hourly[c.hourly["ts"] == _last_ts(c)]
    c.daily = c.daily.iloc[0:0]


def m_vanish_return(c: Case):
    """An item missing for two days in the middle, then back."""
    it = c.pick()
    ts = pd.to_datetime(c.hourly["ts"], utc=True)
    mid = ts.min() + (ts.max() - ts.min()) / 2
    gone = (c.hourly["item"] == it) & (ts > mid - pd.Timedelta(hours=24)) & (ts < mid + pd.Timedelta(hours=24))
    c.hourly = c.hourly[~gone]


def m_sold_out_late(c: Case):
    """Two items sold out for the last 30 hours: their rows are there (the sales count), their prices blank."""
    ts = pd.to_datetime(c.hourly["ts"], utc=True)
    late = ts > ts.max() - pd.Timedelta(hours=30)
    for it in c.rng.sample(c.items(), min(2, len(c.items()))):
        c.hourly.loc[late & (c.hourly["item"] == it), PRICE_COLS + ["n", "qty", "d5", "d10", "d25"]] = np.nan


def m_vanished_now(c: Case):
    """An item that was listed all week and is gone from the last 6 hours."""
    it = c.pick()
    ts = pd.to_datetime(c.hourly["ts"], utc=True)
    c.hourly = c.hourly[~((c.hourly["item"] == it) & (ts > ts.max() - pd.Timedelta(hours=6)))]


def m_huge_prices(c: Case):
    it = c.pick()
    mult = c.rng.choice([1e6, 1e9, 1e12])
    c.hourly.loc[c.hourly["item"] == it, PRICE_COLS] = (c.hourly.loc[c.hourly["item"] == it, PRICE_COLS] * mult).round()
    c.daily.loc[c.daily["item"] == it, ["min_low", "mkt_avg", "mkt_last", "p50_avg", "min_med"]] *= mult


def m_inf_prices(c: Case):
    """A torn row: inf and negative prices for one item in a few hours."""
    it = c.pick()
    rows = c.hourly.index[c.hourly["item"] == it]
    for r in c.rng.sample(list(rows), min(4, len(rows))):
        c.hourly.loc[r, c.rng.choice(PRICE_COLS)] = c.rng.choice([np.inf, -np.inf, -5, 1])


def m_spike(c: Case):
    """One item ten times dearer in the last hour, another a tenth."""
    last = c.hourly["ts"] == _last_ts(c)
    a, b = c.rng.sample(c.items(), 2) if len(c.items()) >= 2 else (c.pick(), c.pick())
    c.hourly.loc[last & (c.hourly["item"] == a), PRICE_COLS] *= 10
    c.hourly.loc[last & (c.hourly["item"] == b), PRICE_COLS] = (c.hourly.loc[last & (c.hourly["item"] == b), PRICE_COLS] / 10).round()


def m_empty_ledger(c: Case):
    for p in ("ledger", "sync"):
        shutil.rmtree(c.data / p, ignore_errors=True)


def m_day_boundary(c: Case):
    """The clock exactly on the 10:00 UTC day boundary, with a snapshot stamped at that second."""
    if not len(c.hourly):
        return
    ts = pd.to_datetime(c.hourly["ts"], utc=True)
    b = (ts.max() - pd.Timedelta(hours=10)).floor("D") + pd.Timedelta(hours=10)
    c.hourly = c.hourly[ts <= b]
    c.now = b.to_pydatetime()


def m_dst_clock(c: Case):
    """The owner's zone set to one with daylight saving, the clock on a DST change night."""
    c.tz = c.rng.choice(["America/New_York", "Europe/London", "Australia/Lord_Howe", "Pacific/Kiritimati"])


def m_unknown_item(c: Case):
    """Rows for item ids absent from the metadata."""
    _clone_item(c, c.pick(), 987654)
    _clone_item(c, c.pick(), 2_000_000_001)


def m_weird_names(c: Case):
    """Item names with quotes, newlines, unicode and Lua long-bracket closers (into the addon's Lua and the JSON)."""
    for r in c.meta:
        r["name"] = c.rng.choice(NAMES)


def m_weird_name_new_items(c: Case):
    for k, nm in enumerate(NAMES):
        _clone_item(c, c.pick(), 910000 + k)
        c.meta.append({"id": 910000 + k, "name": nm, "quality": "COMMON", "class_id": 7, "subclass_id": 5, "sell": 5})


def m_missing_sales(c: Case):
    """Sales unknown everywhere (-1) or blank (rows written before the column existed)."""
    if c.rng.random() < 0.5:
        c.hourly[["sold_lo", "sold_hi", "new_qty", "gap_h", "sold_sure"]] = -1
    else:
        c.hourly[["sold_lo", "sold_hi", "new_qty", "gap_h", "sold_sure"]] = np.nan
        c.daily[["sold_lo", "sold_hi", "sold_sure", "hours_covered"]] = np.nan


def m_duplicate_rows(c: Case):
    """A snapshot recorded twice (the same hour's rows again)."""
    c.hourly = pd.concat([c.hourly, c.hourly[c.hourly["ts"] == _last_ts(c)]], ignore_index=True)


def m_daily_only_new_day(c: Case):
    """A daily row for a day after the last hourly one, and one with NaN everywhere."""
    d = c.daily.tail(1).copy()
    d["day"] = (c.now + timedelta(days=1)).strftime("%Y-%m-%d")
    nan = d.copy()
    nan[[x for x in DAILY_COLUMNS if x not in ("day", "item")]] = np.nan
    nan["item"] = 4304
    c.daily = pd.concat([c.daily, d, nan], ignore_index=True)


def m_drop_metadata(c: Case):
    """Metadata for none of the items."""
    c.meta = []


def m_single_item(c: Case):
    it = c.pick()
    c.hourly = c.hourly[c.hourly["item"] == it]
    c.daily = c.daily[c.daily["item"] == it]


def m_stale_clock(c: Case):
    """The run three days after the last snapshot (the Mac slept through a weekend)."""
    c.now = c.now + timedelta(days=3, hours=c.rng.randint(0, 23))


def m_clock_behind(c: Case):
    """The run's clock two hours behind the newest snapshot."""
    c.now = c.now - timedelta(hours=2)


def _events(c: Case) -> list[dict]:
    p = c.data / "ledger" / "events"
    return [json.loads(x) for f in sorted(p.glob("*.jsonl")) for x in f.read_text(encoding="utf-8").splitlines() if x.strip()] if p.exists() else []


def _write_events(c: Case, rows: list[dict]) -> None:
    p = c.data / "ledger" / "events"
    shutil.rmtree(p, ignore_errors=True)
    p.mkdir(parents=True, exist_ok=True)
    by: dict[str, list[dict]] = {}
    for r in rows:
        by.setdefault(datetime.fromtimestamp(int(r["t"]), tz=timezone.utc).strftime("%Y-%m"), []).append(r)
    for m, rs in by.items():
        (p / f"{m}.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rs), encoding="utf-8")


def m_odd_ledger(c: Case):
    """His log with odd rows: zero quantities and prices, items nobody lists, a sale of something never bought, a
    character name with quotes and a newline, a post that never sold, items in his bags with no price anywhere."""
    t = int(c.now.timestamp())
    who = c.rng.choice(NAMES[:6])
    rows = _events(c) + [
        {"c": who, "e": "buy", "item": 4304, "qty": 0, "unit": 0, "total": 0, "t": t - 7200, "key": "f1"},
        {"c": who, "e": "buy", "item": 987001, "qty": 5, "unit": 100, "total": 500, "t": t - 7000, "key": "f2"},
        {"c": who, "e": "won", "item": 12784, "qty": 1, "total": 1, "t": t - 6000, "key": "f3"},
        {"c": who, "e": "sold", "item": 987002, "qty": 3, "net": 0, "t": t - 5000, "key": "f4"},
        {"c": who, "e": "post", "item": 4375, "qty": 20, "unit": 10 ** 12, "t": t - 4000, "key": "f5"},
        {"c": who, "e": "expired", "item": 4375, "qty": 20, "t": t - 300, "key": "f6"},
        {"c": who, "e": "catch", "item": 6372, "qty": 1, "t": t - 200, "key": "f7", "zone": who},
    ]
    _write_events(c, rows)
    invp = c.data / "ledger" / "inventory.json"
    inv = json.loads(invp.read_text(encoding="utf-8")) if invp.exists() else {"chars": {}}
    inv["chars"][who] = {"name": who, "faction": "Horde", "level": 0, "money": 0, "moneyAt": t,
                         "bags": {"at": t, "items": {"987003": 7, "4304": 0, "13468": 10 ** 9}},
                         "professions": [{"name": who, "rank": 0, "max": 0}]}
    invp.parent.mkdir(parents=True, exist_ok=True)
    invp.write_text(json.dumps(inv), encoding="utf-8")


def m_huge_quantities(c: Case):
    it = c.pick()
    c.hourly.loc[c.hourly["item"] == it, ["qty", "d25", "sold_lo", "sold_hi", "new_qty"]] *= 1e9


def m_odd_recipes(c: Case):
    """Recipes that make a loop, use a reagent nobody lists, make zero or a fraction, have no reagents, or name a
    product nobody lists; one with a quote in its name."""
    rows = [
        {"id": 90, "name": 'Loop "A"', "profession": "Alchemy", "skill": 1, "crafted_item": 4375, "crafted_qty": 1,
         "reagents": [[6049, 1]]},
        {"id": 91, "name": "Ghost", "profession": "Alchemy", "skill": 1, "crafted_item": 6372, "crafted_qty": 0,
         "reagents": [[987005, 3]]},
        {"id": 92, "name": "Half", "profession": "Tailoring", "skill": None, "crafted_item": 14047, "crafted_qty": 0.5,
         "reagents": [[4304, 1]]},
        {"id": 93, "name": "Nothing", "profession": "Cooking", "skill": 1, "crafted_item": 15417, "crafted_qty": 1,
         "reagents": []},
        {"id": 94, "name": "Nobody", "profession": "Cooking", "skill": 1, "crafted_item": 987006, "crafted_qty": 1,
         "reagents": [[4304, 0]]},
    ]
    p = c.data / "static" / "recipes.jsonl"
    p.write_text(p.read_text(encoding="utf-8") + "".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")


def m_other_faction(c: Case):
    """The Alliance house collected too: cheaper on some goods, blank on others, missing some, one item only there."""
    o = c.hourly.copy()
    if len(o):
        o.loc[o["item"] == c.pick(), PRICE_COLS] *= 0.5
        o.loc[o["item"] == c.pick(), PRICE_COLS] = np.nan
        o = o[o["item"] != c.pick()]
        extra = o[o["item"] == c.pick()].copy()
        extra["item"] = 987007
        o = pd.concat([o, extra], ignore_index=True)
    c.other = o


def m_partial_nan(c: Case):
    """Holes in single cells (a price kept, its depth or percentiles or sales blank or inf), most in the last hours."""
    if not len(c.hourly):
        return
    ts = pd.to_datetime(c.hourly["ts"], utc=True)
    recent = list(c.hourly.index[ts > ts.max() - pd.Timedelta(hours=30)])
    cols = [x for x in HOURLY_COLUMNS if x not in ("ts", "item")]
    for r in c.rng.sample(recent, min(60, len(recent))):
        c.hourly.loc[r, c.rng.choice(cols)] = c.rng.choice([np.nan, np.nan, np.inf, -1.0, 0.0])
    dcols = [x for x in DAILY_COLUMNS if x not in ("day", "item")]
    for r in c.rng.sample(list(c.daily.index), min(20, len(c.daily))):
        c.daily.loc[r, c.rng.choice(dcols)] = c.rng.choice([np.nan, np.inf, -1.0, 0.0])


def m_inconsistent(c: Case):
    """Rows that contradict themselves: the lowest price above the market price, percentiles out of order,
    more sold than ever listed, depth above the quantity."""
    it = c.pick()
    sel = c.hourly["item"] == it
    c.hourly.loc[sel, "min"] = c.hourly.loc[sel, "mkt"] * 3
    c.hourly.loc[sel, "p10"] = c.hourly.loc[sel, "p50"] * 2
    c.hourly.loc[sel, "sold_lo"] = c.hourly.loc[sel, "qty"] * 50
    c.hourly.loc[sel, "sold_hi"] = 0
    c.hourly.loc[sel, "d25"] = c.hourly.loc[sel, "qty"] * 10


def m_torn_files(c: Case):
    """Damaged CSV text, as a killed writer or a bad merge leaves it: a line cut short with the next one glued on, a
    word where a number belongs, a merge-conflict marker, a line with too many fields, an empty file."""
    def damage(c: Case):
        files = sorted((c.data / "hourly").glob("*/*/*.csv")) + sorted((c.data / "daily").glob("*/*.csv"))
        if not files:
            return
        for f in c.rng.sample(files, min(3, len(files))):
            lines = f.read_text(encoding="utf-8").splitlines()
            if len(lines) < 3:
                continue
            k = c.rng.randrange(1, len(lines))
            kind = c.rng.choice(["cut", "word", "conflict", "wide", "empty", "blank_item"])
            if kind == "cut":
                lines[k] = lines[k][: len(lines[k]) // 2] + lines[min(k + 1, len(lines) - 1)]
            elif kind == "word":
                cells = lines[k].split(",")
                cells[c.rng.randrange(2, len(cells))] = c.rng.choice(["abc", "1.2.3", "--", "None", "1e400", "0x10"])
                lines[k] = ",".join(cells)
            elif kind == "conflict":
                lines[k:k] = ["<<<<<<< HEAD", "=======", ">>>>>>> origin/data"]
            elif kind == "wide":
                lines[k] = lines[k] + ",7,8,9"
            elif kind == "blank_item":
                cells = lines[k].split(",")
                cells[1] = c.rng.choice(["", "x", "-3", "4375.5"])
                lines[k] = ",".join(cells)
            else:
                lines = []
            f.write_text("\n".join(lines) + ("\n" if lines else ""), encoding="utf-8")
    c.after_save.append(damage)


def m_earlier_runs(c: Case):
    """Runs two days and one day before, so the last run reads the forecasts, paper trades and odds they logged and
    scores the ones that came due."""
    c.earlier += [c.now - timedelta(days=2, hours=c.rng.randint(0, 5)), c.now - timedelta(days=1)]


def m_damaged_state(c: Case):
    """State the earlier runs wrote, damaged before the last run: a JSON file of the wrong shape or torn, a JSONL line
    torn or holding a list or a number instead of a row."""
    if not c.earlier:
        c.earlier.append(c.now - timedelta(days=1, hours=2))

    def damage(c: Case):
        jsons = sorted((c.data / "state").glob("*.json")) + sorted((c.data / "ledger").glob("*.json"))
        for f in c.rng.sample(jsons, min(4, len(jsons))):
            f.write_text(c.rng.choice(['[1, 2]', '"text"', "7", "null", "{}", '{"day": null, "ids": 5}', '{"tor']),
                         encoding="utf-8")
        jsonls = sorted(c.data.rglob("*.jsonl"))
        for f in c.rng.sample(jsonls, min(5, len(jsonls))):
            lines = f.read_text(encoding="utf-8").splitlines()
            k = c.rng.randrange(0, len(lines) + 1)
            lines[k:k] = [c.rng.choice(["[1, 2]", "3", '"x"', "null", '{"t": "soon", "item": "x", "qty": null}',
                                        (lines[k - 1][: len(lines[k - 1]) // 2] if k and lines else "{")])]
            f.write_text("\n".join(lines) + "\n", encoding="utf-8")
    c.between.append(damage)


def _other_rows(c: Case, df: pd.DataFrame, price_cols: list[str]) -> pd.DataFrame:
    """Another house's copy of `df`: dearer on one item, blank on another, missing a third, one item only there."""
    o = df.copy()
    if len(o):
        o.loc[o["item"] == c.pick(), price_cols] *= c.rng.choice([0.3, 1.1, 4.0])
        o.loc[o["item"] == c.pick(), price_cols] = np.nan
        o = o[o["item"] != c.pick()]
        extra = o[o["item"] == c.pick()].copy()
        extra["item"] = 987008
        o = pd.concat([o, extra], ignore_index=True)
    return o


def m_compact_house(c: Case):
    """A third hourly house that keeps only the compact columns, its closed days gzipped (Dec 2: all seven houses
    hourly; the forecast's cross-house offset reads them)."""
    c.compact = _other_rows(c, c.hourly, ["min", "mkt"])


def m_daily_only_house(c: Case):
    """A house with daily rows only (the cross-house offset reads a market day's average there), one row all NaN."""
    o = _other_rows(c, c.daily, ["min_low", "mkt_avg", "mkt_last", "p50_avg", "min_med"])
    if len(o):
        nan = o.tail(1).copy()
        nan[[x for x in DAILY_COLUMNS if x not in ("day", "item")]] = np.nan
        o = pd.concat([o, nan], ignore_index=True)
    c.daily_only = o


def m_cross_house(c: Case):
    """forecast.cross_house "offset" with the live model v2 or legacy (v2 then runs as the shadow), and other houses
    to read: an hourly one (full or compact columns) and sometimes a daily-only one."""
    c.settings["forecast.cross_house"] = "offset"
    c.settings["forecast.model"] = c.rng.choice(["v2", "legacy"])
    if c.other is None and c.compact is None:
        m_compact_house(c) if c.rng.random() < 0.5 else m_other_faction(c)
    if c.daily_only is None and c.rng.random() < 0.5:
        m_daily_only_house(c)


def _lua_str(s: str) -> str:
    return '"' + s.replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n").replace("\r", "\\r").replace("\x00", "\\0") + '"'


def m_odd_sync(c: Case):
    """New uploads from the Mac sync, read by the run's ingest steps: an addon file with odd characters, log rows and
    bag counts (strings for numbers, huge and negative numbers, holes), or a torn one; and a Goblin Scout file with
    good sightings on this house now, odd ones (another ruleset, the future, rows of the wrong shape, prices past any
    real one) and bug reports with odd text."""
    t = int(c.now.timestamp())
    who = c.rng.choice(NAMES[:6])
    sync = c.data / "sync" / "acct-fuzz"
    sync.mkdir(parents=True, exist_ok=True)
    if c.rng.random() < 0.25:
        text = c.rng.choice(['WowGoldDB = { ["chars"] = { [1] = ', "WowGoldDB = 5", "", "\x00\xff garbage",
                             'WowGoldDB = { ["chars"] = "x", ["log"] = 7 }'])
    else:
        name = _lua_str(who)
        text = f"""
WowGoldDB = {{
	["schema"] = 1,
	["chars"] = {{
		[{name}] = {{ ["name"] = {name}, ["faction"] = "Horde", ["level"] = "38", ["money"] = -5, ["moneyAt"] = {t},
			["professions"] = {{ {{ ["name"] = {name}, ["rank"] = 1e300, ["max"] = -1, }}, "x", }},
			["bags"] = {{ ["at"] = {t}, ["items"] = {{ [4375] = "ten", [6372] = 1e18, [-1] = 3, [0] = 0, }}, }},
		}},
		["Other"] = {{ ["name"] = "Other", ["level"] = 60, ["money"] = 1e18, ["moneyAt"] = "soon", ["bags"] = 5, }},
	}},
	["log"] = {{
		{{ ["t"] = {t - 600}, ["c"] = {name}, ["e"] = "buy", ["item"] = 4375, ["qty"] = 1e12, ["unit"] = -3, ["total"] = "x", }},
		{{ ["t"] = "later", ["c"] = {name}, ["e"] = "sold", ["item"] = 6372, ["qty"] = 2, ["net"] = 1e300, }},
		{{ ["t"] = {t - 300}, ["e"] = "catch", ["item"] = "fish", ["zone"] = {name}, }},
		{{ ["t"] = {t + 10 ** 9}, ["c"] = {name}, ["e"] = "won", ["item"] = 12784, ["qty"] = 1, ["total"] = 1, }},
		[9] = {{ ["t"] = {t - 100}, ["c"] = {name}, ["e"] = "nothing", }},
	}},
	["vendor"] = {{ [4375] = 1e300, [6372] = "x", [0] = -1, }},
}}
"""
    sync.joinpath("WowGold.lua").write_text(text, encoding="utf-8")
    rows = ";".join(f"{it}:{c.rng.choice([1, 650, 10 ** 10, 10 ** 11, -5])}:{c.rng.choice([0, 20, 10 ** 8])}:3"
                    for it in c.items()[:6]) or "4375:600:20:3"
    obs = [
        {"t": t - 120, "k": "full", "r": "", "f": "Horde", "z": "Orgrimmar", "d": rows},
        {"t": t - 60, "k": "browse", "r": "", "f": "Horde", "z": "Gadgetzan", "d": "4375:700:5:1;bad;1:2:3"},
        {"t": t + 86400 * 30, "k": "full", "r": "", "f": "Horde", "z": "Orgrimmar", "d": "4375:700:5:1"},
        {"t": t - 30, "k": "item", "r": "PvP", "f": "Horde", "z": "Orgrimmar", "d": "4304:1:1:1"},
        {"t": "x", "k": "nope", "d": 5},
    ]
    bugs = [{"text": who + " broke the " + c.rng.choice(NAMES), "u": "b1", "page": who[:20]}, {"text": ""}, "x"]

    def lua_val(v):
        if isinstance(v, dict):
            return "{ " + " ".join(f"[{_lua_str(k)}] = {lua_val(x)}," for k, x in v.items()) + " }"
        if isinstance(v, list):
            return "{ " + " ".join(f"{lua_val(x)}," for x in v) + " }"
        return _lua_str(v) if isinstance(v, str) else str(v)
    sync.joinpath("WowGoldScout.lua").write_text(f"WowGoldScoutDB = {lua_val({'obs': obs, 'bugs': bugs})}\n",
                                                 encoding="utf-8")


def m_legacy_shadow(c: Case):
    """The live forecast legacy and v2 its shadow (forecast.shadow): v2's points are logged and scored apart
    (learn/forecasts_v2, learn/scores_v2) and its scorecard line compares the two."""
    c.settings["forecast.model"] = "legacy"
    c.settings["forecast.shadow"] = "v2"


def m_forecast_switches(c: Case):
    """The owner's other forecast switches at odd values: the clamped drift, the risk-adjusted best target with a
    horizon cap of zero or far past the last horizon, a band scale of zero or large, recurring events either way and
    the reagent cost push on with a horizon of zero days."""
    c.settings["forecast.drift_mode"] = c.rng.choice(["legacy", "clamped"])
    c.settings["forecast.best_target"] = c.rng.choice(["legacy", "risk_adjusted"])
    c.settings["forecast.best_max_days"] = c.rng.choice([0, 0.5, 3, 14, 400])
    c.settings["forecast.band_scale"] = c.rng.choice([0.0, 0.3, 1.0, 5.0])
    c.settings["forecast.recurring_events"] = c.rng.choice([True, False])
    if c.rng.random() < 0.5:
        c.settings["forecast.cost_push"] = {"enabled": True, "horizon_days": c.rng.choice([0, 1, 7, 30])}


def m_torn_gz(c: Case):
    """A gzipped closed day of a compact house cut short or with a garbled byte (a killed retention pass)."""
    if c.compact is None:
        m_compact_house(c)

    def damage(c: Case):
        files = sorted((c.data / "hourly" / "111").glob("*/*.csv.gz"))
        for f in c.rng.sample(files, min(2, len(files))):
            b = bytearray(f.read_bytes())
            if c.rng.random() < 0.5:
                b = b[: max(1, len(b) // c.rng.choice([2, 3, 10]))]
            else:
                for _ in range(3):
                    k = c.rng.randrange(10, len(b)) if len(b) > 10 else 0
                    b[k] ^= 0x5A
            f.write_bytes(bytes(b))
    c.after_save.append(damage)


MUTATIONS = {f.__name__[2:]: f for f in [
    m_single_snapshot, m_all_nan_prices, m_nan_last_hour, m_zero_quantities, m_zero_prices, m_empty_house, m_nothing,
    m_one_hour_day, m_only_one_hour, m_vanish_return, m_vanished_now, m_huge_prices, m_inf_prices, m_spike,
    m_empty_ledger, m_day_boundary, m_dst_clock, m_unknown_item, m_weird_names, m_weird_name_new_items,
    m_missing_sales, m_duplicate_rows, m_daily_only_new_day, m_drop_metadata, m_single_item, m_stale_clock,
    m_clock_behind, m_odd_ledger, m_huge_quantities, m_odd_recipes, m_other_faction, m_partial_nan,
    m_inconsistent, m_torn_files, m_earlier_runs, m_damaged_state, m_sold_out_late, m_compact_house,
    m_daily_only_house, m_cross_house, m_legacy_shadow, m_forecast_switches, m_torn_gz, m_odd_sync]}


# -------------------------------------------------------------------------------------------------------------- runner
def run_case(base, workdir: Path, names: list[str], seed: int = 0) -> list[str]:
    """Copy the base, apply the mutations, run analyze + learn + build_site. Returns the problems found."""
    root, end = base
    if workdir.exists():
        shutil.rmtree(workdir)
    shutil.copytree(root, workdir)
    shutil.rmtree(workdir / "site", ignore_errors=True)
    c = Case(workdir, end, random.Random(seed))
    for n in names:
        MUTATIONS[n](c)
    c.save()
    paths = _paths(workdir)
    settings = _settings(paths)
    houses = settings.raw["game"]["houses"]
    houses["hourly"] = [114] + ([117] if c.other is not None else []) + ([111] if c.compact is not None else [])
    houses["hourly_compact"] = [111] if c.compact is not None else []
    houses["daily_only"] = [113] if c.daily_only is not None else []
    for k, v in c.settings.items():
        *parents, last = k.split(".")
        cur = settings.raw
        for part in parents:
            cur = cur.setdefault(part, {})
        cur[last] = v
    if c.tz:
        settings.raw.setdefault("time", {})["timezone"] = c.tz
    problems: list[str] = []
    for k, now in enumerate(sorted(c.earlier) + [c.now]):
        if k == len(c.earlier):
            for f in c.between:
                f(c)
        logged = _Catch()
        logging.getLogger("wowgold").addHandler(logged)
        try:
            ctx = _analyze(paths, settings, now)
        finally:
            logging.getLogger("wowgold").removeHandler(logged)
        tag = "" if k == len(c.earlier) else f"[run at {now:%m-%d %H:%M}] "
        problems += [tag + p for p in check_outputs(ctx, paths.site_out)]
        problems += [f"{tag}logged: {m}" for m in logged.messages if EXC_NAME.search(m)]
    lua_path = paths.site_out / "addon" / "WowGold_Data.lua"
    if lua_path.exists():
        problems += addon_problems(lua_path.read_text(encoding="utf-8"), c.now)
    if FUZZ_SITE:
        problems += site_problems(paths.site_out)
    return problems


def addon_problems(lua_text: str, now: datetime) -> list[str]:
    """The data file in the addon itself (tests/test_addon.py's mocked WoW, when lupa is installed): no field dropped
    for having the wrong kind, and every page of the in-game ledger drawn (the debug report draws them all, the
    auction house panel open) with no caught UI error. About 0.3 s."""
    try:
        import test_addon as ta
    except Exception:  # noqa: BLE001  (lupa not installed: test_addon skips itself at import)
        return []
    lua = ta.LuaRuntime(unpack_returned_tuples=True)
    lua.execute(ta.MOCK)
    lua.execute(f"T = {int(now.timestamp())}")
    ns = lua.table()
    out = []
    try:
        for f in ta.addon_files():
            if f == "WowGold_Data.lua":
                ta.compile_chunk(lua, lua_text, f)("WowGold", ns)
            else:
                ta._load(lua, ta.ADDON / f, ns)
        lua.execute(ta.AH)
        g = ta.login(lua)
        g.FIRE("AUCTION_HOUSE_SHOW")
        g.SlashCmdList["GOBLINLEDGER"]("debug")
        for page in ("quests", "wagers", "flips", "bags", "arena", "scout"):
            g.SlashCmdList["GOBLINLEDGER"](page)
    except Exception as exc:  # noqa: BLE001
        return [f"addon: {type(exc).__name__}: {str(exc)[:300]}"]
    dropped = ta._list(lua.eval("WowGold.dataDropped"))
    if dropped:
        out.append(f"addon dropped fields of the wrong kind: {dropped[:8]}")
    for e in ta._list(lua.eval("WowGoldDB.uiErrors")):
        out.append(f"addon UI error: {e.get('where')}: {str(e.get('err'))[:200]}")
    rep = ta._to_py(lua.eval("WowGoldDB.uiReport")) or {}
    for line in rep.get("lines") or []:
        if re.search(r"\bnan\b|\binf\b|-?nan\(|1\.#IND|1\.#INF", str(line)):
            out.append(f"addon report: {str(line)[:160]}")
            break
    return out


# the dashboard itself on the fuzzed output (WOWGOLD_FUZZ_SITE=1, needs Node Playwright and Chrome: ~6 s a case)
FUZZ_SITE = os.environ.get("WOWGOLD_FUZZ_SITE", "") not in ("", "0")
SITE_PAGES = ["today", "bets", "holdings", "crafting", "market", "arena", "research", "calendar", "status"]


def site_problems(site_out: Path) -> list[str]:
    """Every page in a headless browser (tests/site_smoke.js), phone and desk, plus three item pages and one item with
    no file: no script error, no page that failed to load, no "undefined"/"NaN"/"Infinity"/"null" in its text."""
    import functools
    import subprocess
    import threading
    from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

    class Quiet(SimpleHTTPRequestHandler):
        def log_message(self, *a):
            pass

    items = sorted((site_out / "data" / "items").glob("*.json"))[:3] if (site_out / "data" / "items").exists() else []
    pages = SITE_PAGES + [f"item/{p.stem}" for p in items] + ["item/987654"]
    httpd = ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Quiet, directory=str(site_out)))
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    try:
        res = subprocess.run(["node", str(Path(__file__).parent / "site_smoke.js"),
                              f"http://127.0.0.1:{httpd.server_address[1]}", ",".join(pages)],
                             capture_output=True, text=True, timeout=300, encoding="utf-8")
    finally:
        httpd.shutdown()
    if res.returncode != 0:
        return [f"site smoke: exit {res.returncode}: {res.stderr[-500:]}"]
    out = json.loads(res.stdout.strip().splitlines()[-1])
    problems = []
    for key, r in out.items():
        if r["errors"]:
            problems.append(f"site {key}: script errors {r['errors'][:3]}")
        if r["h1"].startswith("Couldn't load"):
            problems.append(f"site {key}: page failed to load")
        if r.get("bad"):
            problems.append(f"site {key}: shows {r['bad']}")
    return problems


class _Catch(logging.Handler):
    """Warnings and errors the modules logged: one naming an exception was a crash that something swallowed."""

    def __init__(self):
        super().__init__(logging.WARNING)
        self.messages: list[str] = []

    def emit(self, record):
        m = record.getMessage()
        self.messages.append(f"{record.name}: {m if len(m) < 1500 else m[:300] + ' ... ' + m[-1200:]}")


def _analyze(paths, settings, now: datetime):
    from wowgold import pipeline

    with mock.patch.dict(os.environ, {"WOWGOLD_DATA": str(paths.data), "WOWGOLD_CACHE": str(paths.cache),
                                      "WOWGOLD_SITE_OUT": str(paths.site_out)}):
        ctx = pipeline.load_context(paths, settings)
        ctx.now = now
        from wowgold import contrib, ledger
        with ctx.step("ingest_sync"):          # the run's ingest steps (pipeline.run): a crash is a step error
            ledger.ingest_sync(ctx.store)
        with ctx.step("contrib_ingest"):
            contrib.ingest_synced(ctx.store, contrib.load_config(paths), now, settings.day_boundary_hour)
            contrib.to_text(contrib.summary(ctx.store, days=3, now=now))     # what Nixxle reads back
        pipeline.analyze(ctx)
        pipeline.learn(ctx)         # the run's own learn step (scoring, the shadow model, the archives)
        pipeline.storage_guard(ctx)
        pipeline.build_site(ctx)
    return ctx


def _strict(text: str):
    def bad(x):
        raise ValueError(f"non-finite constant {x}")
    return json.loads(text, parse_constant=bad)


def _bad_strings(o, where: str, out: list[str], allowed: set[str]) -> None:
    if isinstance(o, dict):
        for k, v in o.items():
            _bad_strings(v, f"{where}.{k}", out, allowed)
    elif isinstance(o, list):
        for k, v in enumerate(o):
            _bad_strings(v, f"{where}[{k}]", out, allowed)
    elif isinstance(o, str) and o not in allowed and BAD_TEXT.search(o):
        out.append(f"{where}: {o[:120]!r}")


def check_outputs(ctx, site_out: Path) -> list[str]:
    from wowgold.luaparse import parse_savedvariables
    from wowgold.site import ADDON_RAW, addon_file_is_inert

    problems = [f"step error: {e}" for e in ctx.health["errors"]]
    # a step that swallowed an exception says so in a warning ("flip watch: KeyError"): that is a crash too
    problems += [f"swallowed: {w}" for w in ctx.health.get("warnings") or [] if EXC_NAME.search(str(w))]
    # the shadow forecast never raises: its failure is a note in the health record
    fs = ctx.health.get("forecast_shadow")
    if isinstance(fs, dict) and fs.get("error"):
        problems.append(f"shadow forecast: {fs['error']}")
    # every forecast point (the live model's and the shadow's) a finite positive price inside its own band
    for name, pts in (("forecast", ctx.fc_points), ("shadow", getattr(ctx, "fc_points_shadow", None))):
        if pts is None or not len(pts):
            continue
        v = pts[["p10", "median", "p90"]].astype(float)
        bad = ~np.isfinite(v).all(axis=1) | (v["p10"] <= 0) | (v["p10"] > v["median"] * (1 + 1e-9)) \
            | (v["median"] > v["p90"] * (1 + 1e-9))
        if bad.any():
            r = pts[bad].iloc[0]
            problems.append(f"{name} point out of shape ({int(bad.sum())}): item {r.get('item')} {r.get('label')} "
                            f"p10={r.get('p10')} median={r.get('median')} p90={r.get('p90')}")
    allowed = set(NAMES)
    lua_path = site_out / "addon" / "WowGold_Data.lua"
    if not lua_path.exists():
        problems.append("no addon data file")
    else:
        text = lua_path.read_text(encoding="utf-8")
        if not addon_file_is_inert(text):
            problems.append("addon file is not the inert shape")
        try:
            raw = parse_savedvariables(text)[ADDON_RAW]
            _bad_strings(_strict(raw), "addon", problems, allowed)
        except Exception as exc:  # noqa: BLE001
            problems.append(f"addon file: {type(exc).__name__}: {exc}")
    files = sorted((site_out / "data").rglob("*.json")) if (site_out / "data").exists() else []
    if not (site_out / "data" / "plan.json").exists():
        problems.append("no plan.json")
    for f in files:
        try:
            data = _strict(f.read_text(encoding="utf-8"))
        except Exception as exc:  # noqa: BLE001
            problems.append(f"{f.name}: {type(exc).__name__}: {exc}")
            continue
        _bad_strings(data, f.relative_to(site_out).as_posix(), problems, allowed)
    # what the run logged for later runs (forecasts and their scores, the shadow's too, state): no NaN or Infinity
    # (a torn line a mutation wrote is skipped; only a parsed line holding a non-finite number counts)
    root = ctx.store.root
    for f in sorted(list((root / "learn").rglob("*.json*")) + list((root / "state").glob("*.json"))):
        if f.suffix not in (".json", ".jsonl"):
            continue
        text = f.read_text(encoding="utf-8", errors="replace")
        for k, line in enumerate(text.splitlines() if f.suffix == ".jsonl" else [text]):
            if not re.search(r"NaN|Infinity", line):
                continue
            try:
                _strict(line)
            except json.JSONDecodeError:
                continue
            except ValueError as exc:
                problems.append(f"{f.relative_to(root).as_posix()}:{k + 1}: {exc}")
                break
    return problems


# --------------------------------------------------------------------------------------------------------------- tests
N_RANDOM = int(os.environ.get("WOWGOLD_FUZZ", "0") or 0)
FIRST_SEED = int(os.environ.get("WOWGOLD_FUZZ_SEED", "1000") or 1000)
long_fuzz = pytest.mark.skipif(N_RANDOM <= 0, reason="long fuzz: set WOWGOLD_FUZZ=<random cases>")

# the regular run: every mutation once, in a few combined cases (the shared market plus four runs)
QUICK = [["torn_files", "partial_nan", "inconsistent", "odd_recipes", "odd_ledger", "weird_names", "weird_name_new_items",
          "unknown_item", "other_faction", "dst_clock", "compact_house", "daily_only_house", "cross_house", "torn_gz", "odd_sync"],
         ["nan_last_hour", "all_nan_prices", "zero_quantities", "zero_prices", "single_snapshot", "vanish_return",
          "vanished_now", "huge_prices", "inf_prices", "spike", "missing_sales", "duplicate_rows", "daily_only_new_day",
          "huge_quantities", "day_boundary"],
         ["empty_house", "nothing", "empty_ledger", "drop_metadata", "stale_clock"],
         ["one_hour_day", "only_one_hour", "single_item", "clock_behind"],
         ["earlier_runs", "sold_out_late", "damaged_state", "legacy_shadow", "forecast_switches"]]


@pytest.mark.parametrize("names", QUICK, ids=["damaged", "odd_market", "empty", "one_hour", "later_run"])
def test_fuzz_quick(base, tmp_path, names):
    assert run_case(base, tmp_path / "w", names, seed=7) == []


def test_quick_covers_every_mutation():
    assert {n for case in QUICK for n in case} == set(MUTATIONS)


@long_fuzz
def test_fuzz_unperturbed(base, tmp_path):
    assert run_case(base, tmp_path / "w", []) == []


FIXED = [["single_snapshot"], ["all_nan_prices"], ["nan_last_hour"], ["zero_quantities"], ["zero_prices"],
         ["empty_house"], ["nothing"], ["one_hour_day"], ["only_one_hour"], ["vanish_return", "vanished_now"],
         ["huge_prices"], ["inf_prices"], ["spike"], ["empty_ledger"], ["day_boundary"], ["dst_clock"],
         ["unknown_item"], ["weird_names", "weird_name_new_items"], ["missing_sales"], ["duplicate_rows"],
         ["daily_only_new_day"], ["drop_metadata"], ["single_item"], ["stale_clock"], ["clock_behind"], ["odd_ledger"],
         ["huge_quantities"], ["odd_recipes"], ["odd_recipes", "all_nan_prices", "zero_prices"],
         ["other_faction"], ["other_faction", "empty_house"], ["partial_nan"], ["inconsistent"], ["torn_files"],
         ["earlier_runs"], ["earlier_runs", "damaged_state"], ["earlier_runs", "nan_last_hour", "spike"], ["earlier_runs", "sold_out_late"],
         ["compact_house"], ["daily_only_house"], ["torn_gz"], ["cross_house", "compact_house", "daily_only_house"],
         ["cross_house", "other_faction", "earlier_runs"], ["legacy_shadow", "earlier_runs"], ["forecast_switches"],
         ["legacy_shadow", "forecast_switches", "earlier_runs", "damaged_state"], ["odd_sync"], ["odd_sync", "earlier_runs"]]


@long_fuzz
@pytest.mark.parametrize("names", FIXED, ids=lambda n: "+".join(n))
def test_fuzz_fixed(base, tmp_path, names):
    assert run_case(base, tmp_path / "w", names, seed=1) == []


@long_fuzz
@pytest.mark.parametrize("seed", range(FIRST_SEED, FIRST_SEED + max(N_RANDOM, 0)))
def test_fuzz_random(base, tmp_path, seed):
    rng = random.Random(seed)
    names = rng.sample(sorted(MUTATIONS), rng.randint(1, 4))
    problems = run_case(base, tmp_path / "w", names, seed=seed)
    assert problems == [], f"seed {seed} {names}: {problems}"


# ------------------------------------------------------------------------------------- regressions the fuzz found
def test_torn_hourly_and_daily_lines_cost_only_the_bad_cells(tmp_path):
    """A line cut short with the next one glued on, a word where a number belongs, "1e400", a merge-conflict
    marker and a blank item id made whole columns text (the market view's median then failed) or a price infinite
    (the addon data could not round it). The loaders keep every good row and read the bad cells as blank."""
    from wowgold.store import Store

    store = Store(tmp_path / "data", tmp_path / "cache")
    hdr = ",".join(HOURLY_COLUMNS)
    good = "2026-12-01T05:00Z,4375,30,600,611,636,644,650,679,47,297,620,193174,13,13,66,1.0,13"
    lines = [hdr, good,
             "2026-12-01T06:00Z,4375,30,600,611,6362026-12-01T07:00Z,4375,30,600,611,636,644,650,679,47,297,620,1,1,1,1,1,1",
             "2026-12-01T06:00Z,4304,abc,600,611,636,644,650,679,47,297,620,193174,13,13,66,1.0,13",
             "2026-12-01T06:00Z,6372,30,1e400,611,inf,644,650,679,47,297,620,193174,13,13,66,1.0,13",
             "<<<<<<< HEAD", "=======", ">>>>>>> origin/data",
             "2026-12-01T06:00Z,,30,600,611,636,644,650,679,47,297,620,193174,13,13,66,1.0,13",
             "2026-12-01T06:00Z,x,30,600,611,636,644,650,679,47,297,620,193174,13,13,66,1.0,13"]
    p = store.hourly_path(114, datetime(2026, 12, 1, tzinfo=timezone.utc))
    p.parent.mkdir(parents=True)
    p.write_text("\n".join(lines) + "\n", encoding="utf-8")
    h = store.load_hourly(114, days=1, end=datetime(2026, 12, 1, 12, tzinfo=timezone.utc))
    assert sorted(h["item"].unique()) == [4304, 4375, 6372] and h["item"].dtype == "int64"
    for c in HOURLY_COLUMNS[2:]:
        assert pd.api.types.is_numeric_dtype(h[c]), c
        assert not np.isinf(h[c].astype(float)).any(), c
    assert h.loc[h["item"] == 4304, "n"].isna().all() and h.loc[h["item"] == 4304, "mkt"].eq(636).all()
    assert h.loc[h["item"] == 6372, ["qty", "mkt"]].isna().all().all()

    d = tmp_path / "data" / "daily" / "114"
    d.mkdir(parents=True)
    (d / "2026-12.csv").write_text(",".join(DAILY_COLUMNS) + "\n"
                                   "2026-12-01,4304,24,628,775.0,800,856.0,518.0,643,40.4,611,651,1467,750.0,410.0,24.0,307\n"
                                   "2026-12-01,4375,24,628,1.2.3,800,856.0,518.0,643,40.4,611,651,1467,750.0,410.0,24.0,307\n"
                                   "<<<<<<< HEAD\n"
                                   "2026-12-0,6372,24,628,775.0,800,856.0,518.0,643,40.4,611,651,1467,750.0,410.0,24.0,307\n", encoding="utf-8")
    dl = store.load_daily(114)
    assert list(dl["item"]) == [4304, 4375] and pd.api.types.is_numeric_dtype(dl["mkt_avg"])
    assert dl.loc[dl["item"] == 4375, "mkt_avg"].isna().all()


def test_addon_and_market_rows_survive_an_unknown_quantity_or_infinite_cell():
    """A priced row whose quantity is blank stopped the addon data file (int of NaN); an infinite number stopped the
    market table (int of inf). The unknown is left out instead."""
    from wowgold.luaparse import parse_savedvariables
    from wowgold.site import ADDON_RAW, addon_data, compact_rows

    now = datetime(2026, 12, 2, 12, tzinfo=timezone.utc)
    view = pd.DataFrame({"mkt": [700.0, 900.0], "min": [650.0, 880.0], "qty": [np.nan, 40.0]}, index=[4375, 4304])
    text = addon_data(now, now, view, pd.DataFrame(), {}, [], [], pd.DataFrame(columns=["item", "qty"]), {}, "api")
    prices = json.loads(parse_savedvariables(text)[ADDON_RAW])["prices"]
    assert prices["4375"] == {"m": 700, "n": 650} and prices["4304"]["q"] == 40
    rows = compact_rows([{"item": 1, "name": "A", "mkt": 5.0, "qty": 3, "b90": np.inf, "chg_24h": -np.inf}])
    assert rows == [{"item": 1, "name": "A", "mkt": 5, "qty": 3}]


def test_scoring_skips_a_sold_out_target_and_a_row_without_its_fields(tmp_path):
    """A forecast whose item sold out around its target time (rows there, prices blank) gave a NaN actual, and
    round() stopped the learn step. scored_until was never written, so every later run retried the same window and
    failed again: no forecast was scored any more. A logged row missing its target did the same."""
    from wowgold.forecast import score_forecasts
    from wowgold.store import Store

    store = Store(tmp_path / "d", tmp_path / "c")
    store.append_jsonl("learn/forecasts/2026-11.jsonl", [
        {"item": 1, "target": "2026-11-20T12:00:00+00:00", "median": 100, "p10": 80, "p90": 130, "label": "+1d",
         "made": "2026-11-19T12:00:00+00:00"},
        {"item": 2, "target": "2026-11-20T12:00:00+00:00", "median": 100, "p10": 80, "p90": 130, "label": "+1d",
         "made": "2026-11-19T12:00:00+00:00"},
        {"item": 2, "median": 100}, {"target": "soon", "item": "x"}])
    store.write_json("state/scored_until.json", {"until": "2026-11-18T00:00:00+00:00"})
    ts = pd.to_datetime(["2026-11-19T12:00Z", "2026-11-20T12:00Z"] * 2, utc=True)
    hourly = pd.DataFrame({"ts": ts, "item": [1, 1, 2, 2], "mkt": [100.0, np.nan, 100.0, 120.0]})
    sc = score_forecasts(store, hourly, datetime(2026, 11, 23, tzinfo=timezone.utc), None)
    assert list(sc["item"]) == [2] and sc.iloc[0]["actual"] == 120
    assert store.read_json("state/scored_until.json", {})["until"].startswith("2026-11-22T21:00")


def test_state_files_of_the_wrong_shape_read_as_defaults(tmp_path):
    """A state file holding a list, a number or a string, and a JSONL line that is no row, stopped the step that read
    them (anomalies' flips, storage_guard, crafting's recipes, the bets' paper log) at the first .get()."""
    from wowgold.store import Store

    store = Store(tmp_path / "d", tmp_path / "c")
    for i, text in enumerate(["[1, 2]", '"text"', "7", "null"]):
        (tmp_path / "d" / "state").mkdir(parents=True, exist_ok=True)
        (tmp_path / "d" / "state" / f"s{i}.json").write_text(text, encoding="utf-8")
        assert store.read_json(f"state/s{i}.json", {}) == {}
    assert store.read_json("state/s0.json", None) == [1, 2]   # no default shape asked: as written
    store.write_json("state/ok.json", {"day": "x"})
    assert store.read_json("state/ok.json", {}) == {"day": "x"}
    p = tmp_path / "d" / "static" / "recipes.jsonl"
    p.parent.mkdir(parents=True)
    p.write_text('{"id": 1}\n[1, 2]\n3\nnull\n"x"\n{"id": 2, "na\n{"id": 3}\n', encoding="utf-8")
    assert store.read_jsonl("static/recipes.jsonl") == [{"id": 1}, {"id": 3}]


def test_a_change_from_no_price_is_no_change_and_unknown_sales_never_read_nan():
    """A zero price 24 hours or 7 days back made the change infinite (the addon data could not round it); an item
    whose sales were not measured (under 3 covered hours) read "~nan sell per day" in its crash alert."""
    from wowgold.analytics import market_view
    from wowgold.anomalies import detect
    from wowgold.config import Settings

    ts = pd.date_range("2026-11-20T00:00Z", periods=24 * 8, freq="h")
    h = pd.DataFrame({"ts": ts, "item": 4304, "n": 20, "qty": 100, "min": 700.0, "mkt": 750.0, "p10": 760.0,
                      "p25": 770.0, "p50": 800.0, "d5": 5, "d10": 10, "d25": 50, "cost10": 7000, "sold_lo": 2,
                      "sold_hi": 2, "new_qty": 2, "gap_h": 1.0, "sold_sure": 1})
    h.loc[h["ts"] <= ts[-24], "mkt"] = 0.0
    v = market_view(h, lookback_days=7)
    assert np.isnan(v.loc[4304, "chg_24h"]) and np.isnan(v.loc[4304, "chg_7d"])

    view = pd.DataFrame([{"min": 801.0, "mkt": 900.0, "b50": 8613.0, "min_b50": 8613.0, "d5": 22.0, "qty": 40.0,
                          "qty_med": 40.0, "sold_day_lo": np.nan, "data_quality": "ok", "name": "Thick Leather"}],
                        index=[4304])
    out = detect(view, Settings.load(), {}, None, None, 0, "2026-12-02")
    crash = [a for a in out if a["type"] == "crash"]
    assert crash and "no sales measured yet" in crash[0]["detail"] and "nan" not in crash[0]["detail"]


def test_an_item_sold_out_for_twelve_hours_is_forecast_from_its_view_price():
    """Rows with no price for the last 12 hours gave the item a NaN level, and round() stopped the forecast step for
    every item (the Nov 30 failure's twin, one step earlier)."""
    from wowgold.calendar import Calendar
    from wowgold.forecast import Priors, forecast_items

    now = datetime(2026, 12, 2, 12, tzinfo=timezone.utc)
    view = pd.DataFrame({"mkt": [500.0, 800.0], "min": [490.0, 780.0], "tags": [[], []], "vol_daily": [0.05, 0.05],
                         "hours": [200.0, 200.0], "data_quality": ["good", "good"]}, index=[1, 2])
    ts = pd.date_range(now - timedelta(hours=11), now, freq="h")
    hourly = pd.DataFrame({"ts": list(ts) * 2, "item": [1] * len(ts) + [2] * len(ts),
                           "mkt": [np.nan] * len(ts) + [800.0] * len(ts)})
    summ, pts = forecast_items(view, hourly, Calendar([], []), Priors({}), now, now - timedelta(days=28))
    assert set(pts["item"]) == {1, 2} and pts["median"].notna().all()
    assert abs(pts[(pts["item"] == 1) & (pts["label"] == "+1d")]["median"].iloc[0] - 500) < 25


def test_a_log_row_with_a_word_for_a_number_costs_only_that_field(tmp_path):
    """An upload whose log held "x" for a total, "fish" for an item or 1e300 for a sale stopped the portfolio, bets,
    plan and farming steps (float("x"), "x" > 0, int("fish")). The log loader reads such a field as unknown."""
    from wowgold import farming, ledger
    from wowgold.store import Store

    store = Store(tmp_path / "d", tmp_path / "c")
    now = datetime(2026, 12, 2, 12, tzinfo=timezone.utc)
    t = int(now.timestamp())
    store.append_jsonl("ledger/events/2026-12.jsonl", [
        {"t": t - 600, "c": "A", "e": "buy", "item": 4375, "qty": 4, "unit": 500, "total": "x", "key": "k1"},
        {"t": t - 500, "c": "A", "e": "buy", "item": 4304, "qty": 2, "unit": 100, "total": 200, "key": "k2"},
        {"t": t - 400, "c": "A", "e": "sold", "item": 6372, "qty": 2, "net": 1e300, "key": "k3"},
        {"t": t - 300, "c": "A", "e": "catch", "item": "fish", "zone": "Z", "key": "k4"},
        {"t": t - 200, "c": "A", "e": "catch", "item": 6359, "qty": "two", "zone": "Z", "key": "k5"}])
    ev = ledger.load_events(store)
    assert len(ev) == 5 and ev.loc[ev["e"] == "sold", "net"].isna().all()
    assert ev.loc[ev["key"] == "k1", "total"].isna().all() and ev.loc[ev["key"] == "k2", "total"].iloc[0] == 200
    assert ev.loc[ev["key"] == "k4", "item"].isna().all() and ev.loc[ev["key"] == "k5", "item"].iloc[0] == 6359
    view = pd.DataFrame({"mkt": [600.0, 120.0], "min": [590.0, 110.0]}, index=[4375, 4304])
    ledger.portfolio({"chars": {}}, view, ev, {}, 0.05)
    assert ledger.recent_purchases(ev, [], now)[4304]["cost"] == 200
    ledger.autolink_purchases(store, ev, [])
    farming.catch_stats(ev, now)


def test_a_profession_that_is_not_a_table_is_left_out():
    """An upload whose professions list held a word stopped the farming step (training_prompts read it as a table)."""
    from wowgold import farming, ledger

    merged: dict = {}
    ledger._merge_char(merged, {"name": "A", "level": 38,
                                "professions": [{"name": "Herbalism", "rank": 70, "max": 75}, "x", 5]})
    assert merged["professions"] == [{"name": "Herbalism", "rank": 70, "max": 75}]
    cfg = {"ranks": [{"cap": 75, "level": 1, "name": "Apprentice"}, {"cap": 150, "level": 10, "name": "Journeyman"}]}
    inv = {"chars": {"A": {"name": "A", "level": 38,
                           "professions": {1: {"name": "Herbalism", "rank": 70, "max": 75}, 2: "x", 3: {"rank": 70, "max": 75}}}}}
    assert len(farming.training_prompts(inv, cfg)) == 1


def test_a_damaged_gzipped_day_keeps_its_lines_before_the_damage(tmp_path):
    """A gzipped closed day with a garbled byte stopped the forecast step (zlib.error from the cross-house load), and
    one cut short cost the whole day. The lines before the damage are read; the rest of the house's days stand."""
    import gzip as _gz

    from wowgold.store import Store

    store = Store(tmp_path / "d", tmp_path / "c")
    rows = [f"2026-11-30T{h:02d}:00Z,{it},30,600,611,636,644,650,679,47,297,620,193174,13,13,66,1.0,13"
            for h in range(24) for it in range(1000, 1200)]
    text = (",".join(HOURLY_COLUMNS) + "\n" + "\n".join(rows) + "\n").encode()
    day = store.hourly_path(117, datetime(2026, 11, 30, tzinfo=timezone.utc))
    day.parent.mkdir(parents=True)
    whole = _gz.compress(text, mtime=0)
    end = datetime(2026, 11, 30, 23, tzinfo=timezone.utc)
    k = len(whole) * 3 // 4
    for damaged in (whole[: len(whole) // 2], whole[:k] + bytes(b ^ 0x5A for b in whole[k:k + 3]) + whole[k + 3:]):
        day.with_name(day.name + ".gz").write_bytes(damaged)
        h = store.load_hourly(117, days=1, end=end, columns=["mkt"])
        assert pd.api.types.is_numeric_dtype(h["mkt"]) and 0 < len(h) <= len(rows)
    day.with_name(day.name + ".gz").write_bytes(whole[: len(whole) // 2])
    assert len(store.load_hourly(117, days=1, end=end)) > 0          # a cut-off file: its first part is read
