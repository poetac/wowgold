"""`wowgold config check`: load every config file with the real loaders and check the types that matter.

Run in CI and by every workflow before it commits a config change (Nixxle's decisions, research-apply), because
a commit made with GITHUB_TOKEN starts no CI run: a wrongly typed value would otherwise first show up as a crashed
pipeline (docs/RUNBOOK.md).
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from .config import Paths, load_yaml


WEEKDAYS = ("monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday")
# settings read as numbers somewhere in the pipeline (grep: int(s.get / float(s.get)
NUMERIC_SETTINGS = (
    "time.daily_brief_local_hour", "time.weekly_reset.utc_hour",
    "tracking.max_hourly_items", "tracking.secondary_hourly_items", "tracking.top_turnover_items",
    "tracking.top_listed_value_items", "tracking.metadata_fetch_per_run", "tracking.history_days_for_signals",
    "tracking.hourly_keep_days", "tracking.archive_keep_days",
    "capital.safety_buffer_gold", "capital.liquidity_cap_days",
    "collect.time_budget_s", "collect.metadata_budget_s", "collect.recipes_budget_s",
    "flips.min_profit", "flips.margin", "flips.watch_days", "flips.watch_max",
    "selling.vendor_below_x", "owner.farm_list_size", "owner.craft_list_size",
    "bets.swing_lookback_days", "bets.sell_band_quantile", "bets.buy_band_quantile",
    "anomalies.realert_hours", "anomalies.min_flip_gold", "alerts.max_per_run", "forecast.band_scale",
)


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
    if (cfg / "contributors.yaml").exists():
        errors += contributors_errors(guard("config/contributors.yaml",
                                            lambda: load_yaml(cfg / "contributors.yaml", {}) or {}))
    return errors


def contributors_errors(raw: Any) -> list[str]:
    """Aliases unique and plain; a webhook is its id alone (a pasted URL would publish the token that posts)."""
    import re

    if raw is None:
        return []
    if not isinstance(raw, dict):
        return ["config/contributors.yaml: not a mapping"]
    out, seen = [], set()
    for i, c in enumerate(raw.get("contributors") or []):
        where = f"config/contributors.yaml: contributors[{i}]"
        if not isinstance(c, dict) or not isinstance(c.get("alias"), str):
            out.append(f"{where}: needs an alias")
            continue
        if not re.fullmatch(r"[a-z0-9][a-z0-9-]{1,30}", c["alias"]):
            out.append(f"{where}: alias {c['alias']!r} must be lower-case letters, digits and dashes")
        if c["alias"] in seen:
            out.append(f"{where}: alias {c['alias']!r} is listed twice")
        seen.add(c["alias"])
        for k in ("webhook", "discord_user"):
            v = c.get(k)
            if v is not None and not re.fullmatch(r"\d{15,22}", str(v)):
                out.append(f"{where}: {k} must be the numeric id only (never the webhook's URL or token)")
    names = set((raw.get("houses") or {}).keys()) or {"PvP", "Normal", "Hardcore", "RP", "RP-PvP"}
    for i, c in enumerate(raw.get("contributors") or []):
        if isinstance(c, dict) and c.get("ruleset") is not None and str(c["ruleset"]) not in names:
            out.append(f"config/contributors.yaml: contributors[{i}]: ruleset {c['ruleset']!r} is not under houses")
    if raw.get("default_ruleset") is not None and str(raw["default_ruleset"]) not in names:
        out.append(f"config/contributors.yaml: default_ruleset {raw['default_ruleset']!r} is not under houses")
    houses = raw.get("houses")
    if houses is not None and not (isinstance(houses, dict) and all(
            isinstance(v, dict) and all(isinstance(x, int) for x in v.values()) for v in houses.values())):
        out.append("config/contributors.yaml: houses must map a ruleset to {Alliance, Horde, neutral: house id}")
    return out


def settings_errors(raw: dict) -> list[str]:
    out = []
    g = lambda dotted: _get(raw, dotted)  # noqa: E731
    for key in ("game.houses.primary", "game.ruleset_id", "time.day_boundary_utc_hour"):
        if g(key) is not None and not isinstance(g(key), int):
            out.append(f"settings: {key} must be a whole number, not {g(key)!r}")
    for key in ("game.houses.hourly", "game.houses.daily_only", "game.houses.hourly_compact"):
        v = g(key)
        if v is not None and (not isinstance(v, list) or not all(isinstance(x, int) for x in v)):
            out.append(f"settings: {key} must be a list of auction house ids")
    # every other setting the pipeline reads through int() or float(): a value written as text ("5g", "two")
    # would first show up as a failed step, or as a run that could not start
    for key in NUMERIC_SETTINGS:
        v = g(key)
        if v is not None and not _num(v):
            out.append(f"settings: {key} must be a number, not {v!r}")
    for key in ("time.day_boundary_utc_hour", "time.daily_brief_local_hour", "time.weekly_reset.utc_hour"):
        v = g(key)
        if _num(v) and not 0 <= v <= 23:
            out.append(f"settings: {key} is an hour of the day (0 to 23), not {v!r}")
    for key in ("time.weekly_reset.weekday",):
        v = g(key)
        if v is not None and str(v).lower() not in WEEKDAYS:
            out.append(f"settings: {key} must be a day of the week (monday to sunday), not {v!r}")
    tz = g("time.timezone")
    if tz is not None:
        from zoneinfo import ZoneInfo

        try:
            ZoneInfo(str(tz))
        except Exception:  # noqa: BLE001  ZoneInfoNotFoundError, or a malformed key (ValueError)
            out.append(f"settings: time.timezone must be a time zone name like America/Phoenix, not {tz!r}")
    for key in ("game.fees.faction_cut", "game.fees.neutral_cut"):
        v = g(key)
        if v is not None and (not _num(v) or not 0 <= v < 1):
            out.append(f"settings: {key} must be a fraction between 0 and 1")
    for key, allowed in (("forecast.drift_mode", ("legacy", "clamped")), ("forecast.best_target", ("legacy", "risk_adjusted")),
                         ("forecast.model", ("legacy", "v2")), ("forecast.cross_house", ("off", "offset")),
                         ("forecast.shadow", ("off", "v2"))):
        v = g(key)
        if key in ("forecast.cross_house", "forecast.shadow") and v is False:     # YAML reads a bare off as false
            continue
        if v is not None and v not in allowed:
            out.append(f"settings: {key} must be one of {', '.join(allowed)}, not {v!r}")
    if g("forecast.cross_house") == "offset" and g("forecast.model") != "v2":
        out.append("settings: forecast.cross_house offset works with forecast.model v2 only (it is ignored on legacy)")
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
    ask = g("discord.ask")
    if ask is not None:
        if not isinstance(ask, dict):
            out.append("settings: discord.ask must be a mapping")
        else:
            if "enabled" in ask and not isinstance(ask["enabled"], bool):
                out.append("settings: discord.ask.enabled must be true or false")
            for k, lo, hi in (("max_questions_per_day", 0, 200), ("max_tokens", 1024, 64000), ("max_tool_rounds", 0, 12)):
                if k in ask and (not isinstance(ask[k], int) or isinstance(ask[k], bool) or not lo <= ask[k] <= hi):
                    out.append(f"settings: discord.ask.{k} must be a whole number from {lo} to {hi}")
            if "effort" in ask and ask["effort"] not in ("low", "medium", "high", "xhigh", "max"):
                out.append("settings: discord.ask.effort must be low, medium, high, xhigh or max")
            if "model" in ask and not (isinstance(ask["model"], str) and ask["model"].startswith("claude-")):
                out.append("settings: discord.ask.model must be a Claude model id (claude-...)")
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
