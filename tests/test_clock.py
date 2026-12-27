"""The market clock (clock.py): buy, sell or neutral time by kind of good, its held-out check, and the data file's
`clock` field (the addon's Clock.lua reads it)."""

from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone

import numpy as np
import pandas as pd

from wowgold import clock, site


META = {i: {"name": f"Potion {i}", "class": "Consumable", "subclass": "Potions"} for i in range(1, 7)}
META.update({i: {"name": f"Fish {i}", "class": "Trade Goods", "subclass": "Cooking"} for i in range(11, 17)})
START = datetime(2026, 11, 30, 7, 0, tzinfo=timezone.utc)      # Monday 00:00 in Phoenix


def _hourly(weeks: int = 4, seed: int = 1) -> pd.DataFrame:
    """Potions dear 6-9 pm Phoenix and on Tuesday to Thursday, cheap 11 am-3 pm and on Saturday; fish pure noise."""
    rng = np.random.default_rng(seed)
    rows = []
    for h in range(weeks * 168):
        ts = START + timedelta(hours=h)
        local = ts - timedelta(hours=7)
        hr, dow = local.hour, local.weekday()
        pot = 0.05 if 18 <= hr <= 21 else (-0.03 if 11 <= hr <= 15 else 0.0)
        pot += {1: 0.04, 2: 0.05, 3: 0.03, 5: -0.06}.get(dow, 0.0)
        for i in META:
            eff = pot if i < 10 else 0.0
            px = int(10000 * (1 + i / 10) * np.exp(eff + rng.normal(0, 0.01 if i < 10 else 0.04)))
            rows.append({"ts": ts.strftime("%Y-%m-%dT%H:%MZ"), "item": i, "n": 20, "min": px, "mkt": px,
                         "sold_sure": 5, "gap_h": 1.0})
    h = pd.DataFrame(rows)
    h["ts"] = pd.to_datetime(h["ts"], utc=True, format="%Y-%m-%dT%H:%MZ")
    return h


def test_a_real_pattern_shows_and_noise_stays_unknown():
    now = START + timedelta(days=28)
    c = clock.build(_hourly(), META, now)
    k = {x["k"]: x for x in c["kinds"]}
    assert k["consumables"]["ok"] and k["consumables"]["held"].endswith("of 4")
    assert k["consumables"]["gain"] < -0.03                  # the left-out weeks' buy hours were cheaper
    assert not k["fish"]["ok"]                               # no pattern: unknown, never a guess
    assert not k["gear"]["ok"] and "s" not in k["gear"]      # no goods of that kind at all
    s = k["consumables"]["s"]
    assert len(s) == 168
    # Wednesday 7 pm Phoenix is Thursday 02:00 UTC: cell 3*24+2, dear; Saturday 1 pm Phoenix is Saturday 20:00 UTC, cheap
    assert s[3 * 24 + 2] >= 60 and s[5 * 24 + 20] <= -60
    a = clock.addon_clock(c)
    assert [x["k"] for x in a["k"]] == ["consumables"] and "Fish and meat" in a["u"] and a["t"] == 20
    lines = clock.describe(c)
    assert any("Consumables" in ln and "SHOWN" in ln for ln in lines)
    assert any("Fish and meat" in ln and "unknown" in ln for ln in lines)


def test_too_little_history_shows_nothing():
    c = clock.build(_hourly(weeks=2), META, START + timedelta(days=14))
    assert not any(x["ok"] for x in c["kinds"])
    assert clock.addon_clock(c)["k"] == []
    assert clock.build(pd.DataFrame(), META, START)["kinds"][0]["ok"] is False


def test_the_kinds_of_goods():
    assert clock.kind_of({"class": "Consumable", "subclass": "Flasks"}) == "consumables"
    assert clock.kind_of({"class": "Armor", "subclass": "Cloth"}) == "gear"
    assert clock.kind_of({"class": "Trade Goods", "subclass": "Cloth"}) == "cloth"
    assert clock.kind_of({"class": "Trade Goods", "subclass": "Enchanting"}) == "enchanting"
    assert clock.kind_of({"class": "Trade Goods", "subclass": "Herb"}) is None     # not his trade any more
    assert clock.kind_of(None) is None


def test_refresh_keeps_a_fresh_clock_and_rebuilds_a_stale_one(tmp_path):
    class S:
        primary_house = 114

        def get(self, k, d=None):
            return d

    class Store:
        def __init__(self):
            self.files, self.loads = {}, 0

        def read_json(self, rel, default=None):
            return self.files.get(rel, default)

        def write_json(self, rel, data, indent=1):
            self.files[rel] = json.loads(json.dumps(data))

        def load_hourly(self, house, days=21, end=None, columns=None):
            self.loads += 1
            return _hourly()

    st, now = Store(), START + timedelta(days=28)
    c = clock.refresh(st, S(), META, now)
    assert st.loads == 1 and st.files["learn/clock/114.json"]["asof"] == c["asof"]
    clock.refresh(st, S(), META, now + timedelta(hours=5))
    assert st.loads == 1                                     # less than a day old: kept
    clock.refresh(st, S(), META, now + timedelta(hours=21))
    assert st.loads == 2


def test_the_data_file_carries_the_clock():
    c = clock.build(_hourly(), META, START + timedelta(days=28))
    text = site.addon_data(START, START, pd.DataFrame(), pd.DataFrame(), {}, [], [], pd.DataFrame(), {}, clock=c)
    assert site.addon_file_is_inert(text)
    payload = json.loads(text.split("[==[", 1)[1].rsplit("]==]", 1)[0])
    assert payload["clock"]["k"][0]["k"] == "consumables" and len(payload["clock"]["k"][0]["s"]) == 168
    none = site.addon_data(START, START, pd.DataFrame(), pd.DataFrame(), {}, [], [], pd.DataFrame(), {})
    assert '"clock"' not in none
