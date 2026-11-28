"""The whole pipeline on Auctionator backfill only (no Blizzard API data): today's real situation."""

from __future__ import annotations

import json
import math
from datetime import date, timedelta

import pytest


@pytest.fixture()
def datastore(tmp_path, monkeypatch):
    data, cache, site = tmp_path / "data", tmp_path / "cache", tmp_path / "site"
    monkeypatch.setenv("WOWGOLD_DATA", str(data))
    monkeypatch.setenv("WOWGOLD_CACHE", str(cache))
    monkeypatch.setenv("WOWGOLD_SITE_OUT", str(site))
    bf = data / "backfill" / "auctionator" / "pve-horde"
    bf.mkdir(parents=True)
    items = {  # id: (name, class, subclass, level, base price, listed)
        13467: ("Icecap", 7, 9, 55, 3000, 400),
        2447: ("Peacebloom", 7, 9, 5, 40, 900),
        8170: ("Rugged Leather", 7, 6, 50, 2000, 600),
        13888: ("Darkclaw Lobster", 7, 8, 55, 500, 300),
        13933: ("Lobster Stew", 0, 5, 55, 1500, 200),
        6049: ("Fire Protection Potion", 0, 1, 48, 800, 300),
        4402: ("Small Flame Sac", 7, 11, 40, 900, 1200),
        13468: ("Black Lotus", 7, 9, 60, 70000, 280),
        252605: (None, None, None, None, 1900000, 25),  # new in Forever: no name yet
    }
    start = date(2026, 11, 8)
    for k in range(20):
        day = start + timedelta(days=k)
        rows = ["item,min_low,min_high,qty,last"]
        for i, (_, _, _, _, p, q) in items.items():
            wobble = 1 + 0.15 * math.sin(k + i % 7)
            trend = (1.03 ** k) if i == 2447 else (0.98 ** k)
            px = int(p * wobble * trend)
            rows.append(f"{i},{int(px * 0.95)},{px},{q},{px if k == 19 else ''}")
        (bf / f"{day.isoformat()}.csv").write_text("\n".join(rows) + "\n")
    static = data / "static"
    static.mkdir(parents=True)
    with (static / "items.jsonl").open("w") as fh:
        for i, (n, c, sc, lvl, _, _) in items.items():
            if n:
                fh.write(json.dumps({"id": i, "name": n, "class_id": c, "subclass_id": sc, "level": lvl, "quality": "COMMON",
                                     "source": "wow-classic-items"}) + "\n")
    (static / "recipes.jsonl").write_text(json.dumps({
        "id": -139330, "name": "Lobster Stew", "profession": "Cooking", "crafted_item": 13933, "crafted_name": "Lobster Stew",
        "crafted_qty": 1, "reagents": [[13888, 1], [2678, 1]], "source": "wow-classic-items"}) + "\n")
    (static / "vendor_prices.json").write_text(json.dumps({"2678": 2}))
    (data / "state").mkdir()
    (data / "state" / "auctionator.json").write_text(json.dumps({"last_scan": 1795815574}))
    return data, site


def test_pipeline_runs_on_backfill_alone(datastore):
    from wowgold import pipeline as P

    data, site = datastore
    ctx = P.run(collect=False, alerts=False)
    assert ctx.health.get("errors") == [], ctx.health.get("errors")
    assert ctx.health.get("data_source") == "auctionator" and ctx.data_ts is not None
    assert {"Icecap", "Peacebloom"} <= set(ctx.view["name"])
    assert (ctx.view["data_quality"] == "backfill").all()
    farm = ctx.plan["farm"]
    assert farm["professions"]["source"] == "settings"
    assert "Icecap" in {r["name"] for r in farm["gather"]["Herbalism"]}
    assert farm["gather"]["Fishing"] and farm["gather"]["Fishing"][0]["name"] == "Darkclaw Lobster"
    assert any(c["name"] == "Darkclaw Lobster" for c in farm["cook_or_sell"])
    # the dashboard and the addon file are built
    market = json.loads((site / "data" / "market.json").read_text())
    assert market["data_source"] == "auctionator" and market["rows"]
    assert (site / "data" / "items" / "13467.json").exists()
    lua = (site / "addon" / "WowGold_Data.lua").read_text()
    assert 'src = "auctionator"' in lua and "252605" in lua  # the unnamed item is in the want list
