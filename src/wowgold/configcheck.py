"""`wowgold config check`: load every config file with the real loaders and check the types that matter.

Run in CI and by every workflow before it commits a config change (Nixxle's decisions, research-apply), because
a commit made with GITHUB_TOKEN starts no CI run: a wrongly typed value would otherwise first show up as a crashed
pipeline (docs/RUNBOOK.md).
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from .config import Paths, load_yaml


def _num(v: Any) -> bool:
    return isinstance(v, (int, float)) and not isinstance(v, bool)


def check(paths: Paths | None = None) -> list[str]:
    paths = paths or Paths()
    cfg = paths.config
    errors: list[str] = []

    def guard(name: str, fn) -> Any:
        try:
            return fn()
        except Exception as exc:  # report every broken file, not just the first
            errors.append(f"{name}: {type(exc).__name__}: {exc}")
            return None

    raw = guard("config/settings.yaml", lambda: load_yaml(cfg / "settings.yaml", {}) or {})
    if isinstance(raw, dict):
        errors += settings_errors(raw)
    elif raw is not None:
        errors.append("config/settings.yaml: not a mapping")

    from .calendar import Calendar
    from .forecast import Priors
    from .universe import Universe

    guard("config/universe.yaml", lambda: Universe.load(cfg / "universe.yaml"))
    cal = guard("config/calendar.yaml", lambda: Calendar.load(cfg / "calendar.yaml"))
    if cal is not None:
        from datetime import datetime, timedelta, timezone

        now = datetime.now(timezone.utc)
        guard("config/calendar.yaml (occurrences)", lambda: cal.occurrences(now - timedelta(days=30), now + timedelta(days=240)))
    guard("config/priors.yaml", lambda: Priors.load(cfg / "priors.yaml"))
    if (cfg / "lab.yaml").exists():
        from .lab import arena as lab_arena

        guard("config/lab.yaml", lambda: lab_arena.load_config(cfg / "lab.yaml"))
    if (cfg / "routes").exists():
        from .leveling import load_routes

        guard("config/routes/", lambda: load_routes(cfg / "routes"))
    if (cfg / "scout_wagers.yaml").exists():
        errors += scout_errors(guard("config/scout_wagers.yaml", lambda: load_yaml(cfg / "scout_wagers.yaml", {}) or {}))
    return errors


def settings_errors(raw: dict) -> list[str]:
    out = []
    g = lambda dotted: _get(raw, dotted)  # noqa: E731
    for key in ("game.houses.primary", "game.ruleset_id", "time.day_boundary_utc_hour"):
        if g(key) is not None and not isinstance(g(key), int):
            out.append(f"settings: {key} must be a whole number, not {g(key)!r}")
    for key in ("game.houses.hourly", "game.houses.daily_only"):
        v = g(key)
        if v is not None and (not isinstance(v, list) or not all(isinstance(x, int) for x in v)):
            out.append(f"settings: {key} must be a list of auction house ids")
    for key in ("game.fees.faction_cut", "game.fees.neutral_cut"):
        v = g(key)
        if v is not None and (not _num(v) or not 0 <= v < 1):
            out.append(f"settings: {key} must be a fraction between 0 and 1")
    for key, allowed in (("forecast.drift_mode", ("legacy", "clamped")), ("forecast.best_target", ("legacy", "risk_adjusted"))):
        v = g(key)
        if v is not None and v not in allowed:
            out.append(f"settings: {key} must be one of {', '.join(allowed)}, not {v!r}")
    v = g("forecast.best_max_days")
    if v is not None and (not _num(v) or v < 1):
        out.append(f"settings: forecast.best_max_days must be a number of days (1 or more), not {v!r}")
    pm = g("capital.play_money") or {}
    if not isinstance(pm, dict):
        out.append("settings: capital.play_money must be a mapping")
        pm = {}
    for k in ("budget_gold", "max_per_bet_gold", "max_wild_fraction"):
        if k in pm and (not _num(pm[k]) or pm[k] < 0):
            out.append(f"settings: capital.play_money.{k} must be a number of 0 or more, not {pm[k]!r}")
    if _num(pm.get("max_wild_fraction")) and pm["max_wild_fraction"] > 1:
        out.append("settings: capital.play_money.max_wild_fraction is a fraction (at most 1)")
    goals = g("capital.reserve_goals")
    if goals is not None:
        if not isinstance(goals, list):
            out.append("settings: capital.reserve_goals must be a list")
        else:
            for i, goal in enumerate(goals):
                if not isinstance(goal, dict) or not goal.get("id") or not _num(goal.get("gold")):
                    out.append(f"settings: capital.reserve_goals[{i}] needs an id and a number of gold")
                elif "done" in goal and not isinstance(goal["done"], bool):
                    out.append(f"settings: capital.reserve_goals[{i}].done must be true or false")
    return out


def scout_errors(raw: Any) -> list[str]:
    if raw is None:
        return []
    out = []
    ws = (raw or {}).get("wagers") if isinstance(raw, dict) else None
    if ws is None:
        return out
    if not isinstance(ws, list):
        return ["config/scout_wagers.yaml: wagers must be a list"]
    for i, w in enumerate(ws):
        if not isinstance(w, dict) or not w.get("id") or not w.get("item"):
            out.append(f"scout_wagers[{i}]: needs an id and an item")
            continue
        for k in ("buy_below_gold", "target_gold", "expected_gold", "max_qty"):
            if k in w and w[k] is not None and not _num(w[k]):
                out.append(f"scout_wagers[{i}] ({w['id']}): {k} must be a number")
    return out


def _get(raw: dict, dotted: str) -> Any:
    cur: Any = raw
    for part in dotted.split("."):
        if not isinstance(cur, dict) or part not in cur:
            return None
        cur = cur[part]
    return cur


def check_site(site_dir: Path | str) -> list[str]:
    """What's missing or broken in a built site: never deploy one of those over the last good dashboard."""
    import json

    d = Path(site_dir)
    problems = []
    for rel in ("index.html", "app.js", "data/plan.json", "data/summary.json", "addon/WowGold_Data.lua"):
        p = d / rel
        if not p.exists() or p.stat().st_size == 0:
            problems.append(f"{rel} is missing")
    for rel in ("data/plan.json", "data/summary.json", "data/market.json"):
        p = d / rel
        if p.exists() and p.stat().st_size:
            try:
                json.loads(p.read_text(encoding="utf-8"))
            except ValueError as exc:
                problems.append(f"{rel} isn't valid JSON ({exc})")
    lua = d / "addon" / "WowGold_Data.lua"
    if lua.exists() and lua.stat().st_size:
        head = lua.read_bytes()[:400].decode("utf-8", "replace")
        if "WowGoldData" not in head and "Generated by wowgold" not in head:
            problems.append("addon/WowGold_Data.lua doesn't look like the addon's data file")
    return problems
