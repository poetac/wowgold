"""Raid readiness (raid_ready.py, config/raid_ready.yaml): the plan file, the Watchers' weeks, the Drakefire chain."""
import json
import shutil
from datetime import date
from pathlib import Path

import pandas as pd

from wowgold import coach, raid_ready

from test_coach import make, settings

ROOT = Path(__file__).resolve().parents[1]


def plan():
    return raid_ready.load(ROOT / "config" / "raid_ready.yaml")


def test_real_plan_loads_clean():
    p, chain, bad = plan()
    assert bad == []
    assert len(chain) == 15 and chain[0].q == 98325 and chain[0].lead_in and chain[-1].q == 6602
    assert {r["id"] for r in p["raids"]} == {"hyjal", "barrow", "onyxia"}


def test_load_skips_bad_steps(tmp_path):
    f = tmp_path / "r.yaml"
    f.write_text("chain:\n  - {q: 1, name: A}\n  - {name: B}\n  - {q: x, name: C}\n  - {q: 1, name: D}\n",
                 encoding="utf-8")
    _, chain, bad = raid_ready.load(f)
    assert [s.name for s in chain] == ["A", "D"]
    assert len(bad) == 3


def test_watchers_weeks_from_standing():
    raid = {"faction": "The Watchers", "need": 6, "boss_rep": 770, "bosses": 5, "trash_cap": 5}
    never = raid_ready.watchers(raid, {}, synced=True)
    assert never["met"] is False and never["weeks"] == 2          # 6,000 from Friendly at 3,850 a week
    near = raid_ready.watchers(raid, {"1": {"name": "The Watchers", "standing": 5, "value": 7000}}, True)
    assert near["weeks"] == 1 and near["standing"] == "Friendly"
    done = raid_ready.watchers(raid, {"1": {"name": "The Watchers", "standing": 6, "value": 9500}}, True)
    assert done["ready"] and done["weeks"] is None
    unknown = raid_ready.watchers(raid, None, synced=False)
    assert unknown["value"] is None and unknown["weeks"] is None


def test_chain_progress_from_turn_ins():
    p, chain, _ = plan()
    log = pd.DataFrame([{"c": "Me", "q": 4903}, {"c": "Me", "q": 4941}, {"c": "Alt", "q": 4974}, {"c": "Me", "q": "x"}])
    done = raid_ready.done_quests(log, "Me")
    assert done == {4903, 4941}
    r = raid_ready.assess(p, chain, 56, {}, done, date(2027, 1, 1))
    ch = r["chain"]
    assert ch["done"] == 3 and ch["next"].q == 4974 and ch["can_start"]     # the lead-in counts with Warlord's Command
    text = "\n".join(raid_ready.lines(r))
    assert "3 of 15 done; next, now: For The Horde!" in text and "(UBRS group)" in text
    assert "about Jan 1" in text
    low = raid_ready.lines(raid_ready.assess(p, chain, 47, {}, set()))
    assert any("next, at 55: Blood and Thunder" in ln for ln in low)
    full = raid_ready.lines(raid_ready.assess(p, chain, 60, {}, {s.q for s in chain}))
    assert any("Drakefire Amulet chain: done" in ln for ln in full) and full[0].startswith("- Level 60")


def test_coach_page_has_the_section(tmp_path):
    store, cfg, pdir = make(tmp_path)
    shutil.copy(ROOT / "config" / "raid_ready.yaml", cfg / "raid_ready.yaml")
    inv = json.loads((store.root / "ledger" / "inventory.json").read_text(encoding="utf-8"))
    inv["chars"]["a"]["reps"] = {"76": {"name": "Orgrimmar", "standing": 6, "value": 12000}}
    (store.root / "ledger" / "inventory.json").write_text(json.dumps(inv), encoding="utf-8")
    r = coach.build(store, settings(), cfg, pdir, date(2026, 12, 14))
    assert r["raid_ready"]["chain"]["done"] == 0
    text = coach.render(r)
    assert "## Raid readiness" in text and "The Watchers: not met yet (Neutral)" in text


def test_coach_page_without_plan(tmp_path):
    store, cfg, pdir = make(tmp_path)
    r = coach.build(store, settings(), cfg, pdir, date(2026, 12, 14))
    assert r["raid_ready"] is None and "## Raid readiness" not in coach.render(r)
