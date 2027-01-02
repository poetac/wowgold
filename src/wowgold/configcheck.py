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
    "flips.margin",
    "selling.vendor_below_x", "owner.farm_list_size", "owner.craft_list_size",
    "bets.swing_lookback_days", "bets.sell_band_quantile", "bets.buy_band_quantile",
    "anomalies.realert_hours", "alerts.max_per_run", "alerts.gold_level", "forecast.band_scale",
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

    uni = guard("config/universe.yaml", lambda: Universe.load(cfg / "universe.yaml"))
    if uni is not None:
        errors += [f"config/universe.yaml: {p}" for p in uni.problems]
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
    if (cfg / "spike_model.yaml").exists():
        errors += spike_errors(guard("config/spike_model.yaml", lambda: load_yaml(cfg / "spike_model.yaml", {}) or {}))
    if (cfg / "contributors.yaml").exists():
        errors += contributors_errors(guard("config/contributors.yaml",
                                            lambda: load_yaml(cfg / "contributors.yaml", {}) or {}))
    if (cfg / "shopping.yaml").exists():
        goals = _get(raw, "capital.reserve_goals") if isinstance(raw, dict) else None
        goals = {str(g["id"]) for g in goals if isinstance(g, dict) and g.get("id")} if isinstance(goals, list) else None
        errors += shopping_errors(guard("config/shopping.yaml", lambda: load_yaml(cfg / "shopping.yaml", {}) or {}), goals)
    if (cfg / "consumables.yaml").exists():
        lists = None
        if (cfg / "shopping.yaml").exists():
            sraw = guard("config/shopping.yaml", lambda: load_yaml(cfg / "shopping.yaml", {}) or {})
            lists = {str(x.get("id") or x.get("name")) for x in (sraw or {}).get("lists") or [] if isinstance(x, dict)}
        errors += consumables_errors(guard("config/consumables.yaml", lambda: load_yaml(cfg / "consumables.yaml", {}) or {}),
                                     lists)
    if (cfg / "income60.yaml").exists():
        from .income60 import problems as income60_problems
        raw60 = guard("config/income60.yaml", lambda: load_yaml(cfg / "income60.yaml", {}) or {})
        errors += [f"config/income60.yaml: {p}" for p in income60_problems(raw60 or {})]
    return errors


def shopping_errors(raw: Any, goals: set[str] | None = None) -> list[str]:
    """config/shopping.yaml: a list needs a name, a need-by date and lines; a line needs an item name, and where it has
    them a whole quantity of 1 or more and a date of its own. `after` must be a goal in capital.reserve_goals (`goals`:
    their ids, where the settings could be read): a typo there would hold the list back for good. shopping.load leaves
    out the list or line reported here, so a run goes on without it. A name that matches no item is no error: see
    `notes`."""
    if raw is None:
        return []
    where = "config/shopping.yaml"
    if not isinstance(raw, dict):
        return [f"{where}: not a mapping"]
    lists = raw.get("lists")
    if lists is None:
        return []
    if not isinstance(lists, list):
        return [f"{where}: lists must be a list"]
    from .shopping import day_of, slug
    from .universe import norm

    out, seen = [], set()
    for i, lst in enumerate(lists):
        if not isinstance(lst, dict) or not lst.get("name") or not isinstance(lst["name"], str):
            out.append(f"{where}: lists[{i}] needs a name")
            continue
        at = f"{where}: lists[{i}] ({lst['name']})"
        if day_of(lst.get("need_by")) is None:
            out.append(f"{at}: need_by must be a date like 2027-01-12, not {lst.get('need_by')!r}")
        lid = slug(lst.get("id") or lst["name"])
        if lid in seen:
            out.append(f"{at}: the id {lid!r} is used twice")
        seen.add(lid)
        if lst.get("after") is not None and goals is not None and str(lst["after"]) not in goals:
            out.append(f"{at}: after must be a goal in settings capital.reserve_goals "
                       f"({', '.join(sorted(goals)) or 'none set'}), not {lst['after']!r}")
        over = lst.get("skip_over")
        if over is not None and (not _num(over) or not 0 < over <= 5):
            out.append(f"{at}: skip_over is a fraction over the usual price (0.25 = 25%), not {over!r}")
        lines = lst.get("lines")
        if not isinstance(lines, list) or not lines:
            out.append(f"{at}: needs lines (item, qty)")
            continue
        names = set()
        for j, ln in enumerate(lines):
            if not isinstance(ln, dict) or not isinstance(ln.get("item"), str) or not ln["item"].strip():
                out.append(f"{at}: lines[{j}] needs an item name")
                continue
            what = f"{at}: {ln['item']}"
            if norm(ln["item"]) in names:
                out.append(f"{what}: listed twice (put the two quantities in one line)")
            names.add(norm(ln["item"]))
            qty = ln.get("qty")
            if qty is not None and (isinstance(qty, bool) or not isinstance(qty, int) or qty < 1):
                out.append(f"{what}: qty must be a whole number of 1 or more, not {qty!r} (leave it out to only watch the item)")
            if ln.get("need_by") is not None and day_of(ln["need_by"]) is None:
                out.append(f"{what}: need_by must be a date like 2027-01-26, not {ln['need_by']!r}")
            if ln.get("group") is not None and not isinstance(ln["group"], str):
                out.append(f"{what}: group must be a word (core, extra, later, watch), not {ln['group']!r}")
    return out


def consumables_errors(raw: Any, lists: set[str] | None = None) -> list[str]:
    """config/consumables.yaml: a kit needs a name and lines (or a shopping list's id in `list`, which must be one of
    `lists` where shopping.yaml could be read); `class` a class's English name; a line an item name, a whole quantity
    of 1 or more where it has one, a `min` from 1 up to its qty where it has one, levels from 1 to 60 with `from` not above `to`, and a tier from 1 (need) to 4 (probably
    don't need) where it has one, a `slot` and a `spec` from consumables.SLOTS and SPECS where it has them. consumables.load leaves out
    what is reported here."""
    if raw is None:
        return []
    where = "config/consumables.yaml"
    if not isinstance(raw, dict):
        return [f"{where}: not a mapping"]
    kits = raw.get("kits")
    if kits is None:
        return []
    if not isinstance(kits, list):
        return [f"{where}: kits must be a list"]
    from .consumables import CLASSES, MAX_LEVEL, SLOTS, SPECS, TIERS
    from .shopping import slug
    from .universe import norm

    def level(v) -> bool:
        return v is None or (isinstance(v, int) and not isinstance(v, bool) and 1 <= v <= MAX_LEVEL)

    out, seen = [], set()
    for i, kit in enumerate(kits):
        if not isinstance(kit, dict) or not isinstance(kit.get("name"), str) or not kit["name"].strip():
            out.append(f"{where}: kits[{i}] needs a name")
            continue
        at = f"{where}: kits[{i}] ({kit['name']})"
        kid = slug(kit.get("id") or kit["name"])
        if kid in seen:
            out.append(f"{at}: the id {kid!r} is used twice")
        seen.add(kid)
        if kit.get("class") is not None and str(kit["class"]).strip().lower() not in CLASSES:
            out.append(f"{at}: class must be one of {', '.join(sorted(CLASSES))}, not {kit['class']!r}")
        for key in ("from", "to"):
            if not level(kit.get(key)):
                out.append(f"{at}: {key} must be a level from 1 to {MAX_LEVEL}, not {kit[key]!r}")
        if kit.get("list") is not None:
            if lists is not None and str(kit["list"]) not in lists:
                out.append(f"{at}: list must be a list id in config/shopping.yaml ({', '.join(sorted(lists)) or 'none'}), "
                           f"not {kit['list']!r}")
            continue
        lines = kit.get("lines")
        if not isinstance(lines, list) or not lines:
            out.append(f"{at}: needs lines (item, qty) or a shopping list in `list`")
            continue
        names = set()
        for j, ln in enumerate(lines):
            if not isinstance(ln, dict) or not isinstance(ln.get("item"), str) or not ln["item"].strip():
                out.append(f"{at}: lines[{j}] needs an item name")
                continue
            what = f"{at}: {ln['item']}"
            qty = ln.get("qty")
            if qty is not None and (isinstance(qty, bool) or not isinstance(qty, int) or qty < 1):
                out.append(f"{what}: qty must be a whole number of 1 or more, not {qty!r} (leave it out for 'as needed')")
            mn = ln.get("min")
            if mn is not None and (isinstance(mn, bool) or not isinstance(mn, int) or mn < 1):
                out.append(f"{what}: min must be a whole number of 1 or more, not {mn!r}")
            elif mn is not None and not (isinstance(qty, int) and not isinstance(qty, bool) and mn <= qty):
                out.append(f"{what}: min ({mn}) needs a qty at or above it (qty is what a restock buys back up to)")
            bad = False
            for key in ("from", "to"):
                if not level(ln.get(key)):
                    out.append(f"{what}: {key} must be a level from 1 to {MAX_LEVEL}, not {ln[key]!r}")
                    bad = True
            lo = ln.get("from") or kit.get("from") or 1
            hi = ln.get("to") or kit.get("to") or MAX_LEVEL
            if not bad and level(lo) and level(hi) and lo > hi:
                out.append(f"{what}: from ({lo}) is above to ({hi})")
            tier = ln.get("tier")
            if tier is not None and (isinstance(tier, bool) or tier not in TIERS):
                out.append(f"{what}: tier must be one of {', '.join(f'{k} ({v})' for k, v in TIERS.items())}, not {tier!r}")
            for key, allowed in (("slot", SLOTS), ("spec", SPECS)):
                v = ln.get(key)
                if v is not None and str(v).strip().lower() not in allowed:
                    out.append(f"{what}: {key} must be one of {', '.join(sorted(allowed))}, not {v!r}")
            key = (norm(ln["item"]), lo, hi)
            if key in names:
                out.append(f"{what}: listed twice for the same levels")
            names.add(key)
    return out


def notes(paths: Paths | None = None) -> list[str]:
    """What `wowgold config check` says without failing: names on the shopping lists and consumable kits that match no item in the item
    table (static/items.jsonl on the data branch), where a table is at hand. Forever renamed some Classic goods and a
    name can be right before its item was ever listed, so this is never an error. (The curated universe's own
    unmatched names are reported by the run: health `unresolved_names` and a research finding.)"""
    paths = paths or Paths()
    out: list[str] = []
    try:
        from . import shopping

        from . import consumables

        lists = shopping.load(paths.config / "shopping.yaml")
        kits = consumables.load(paths.config / "consumables.yaml")
        if not (lists or kits) or not (paths.data / "static" / "items.jsonl").exists():
            return out
        from .metadata import apply_client_vendor
        from .store import Store

        store = Store(paths.data, paths.cache)
        meta = apply_client_vendor(store.load_items_meta(), store)      # the names a run sees (pipeline.load_context)
        for name in shopping.unresolved(lists, meta) if meta else []:
            out.append(f"config/shopping.yaml: no item is called {name!r} in the item table yet (a renamed good, a typo, "
                       "or one no house has listed). Its line says so on the page until one is.")
        for name in consumables.unresolved(kits, meta) if meta else []:
            out.append(f"config/consumables.yaml: no item is called {name!r} in the item table yet: the addon leaves the "
                       "line out until one is.")
    except Exception:  # noqa: BLE001  a note is a help: the check's verdict never depends on it
        return out
    return out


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
    for key in ("game.houses.hourly", "game.houses.daily_only", "game.houses.hourly_compact", "game.houses.watch"):
        v = g(key)
        if v is not None and (not isinstance(v, list) or not all(isinstance(x, int) for x in v)):
            out.append(f"settings: {key} must be a list of auction house ids")
    # The Hardcore watch (hardcore.py). A watch house is collected once it opens and read by no analysis, so one
    # that an analysed list names too is a slip either way; a mistyped id would be asked every hour and never open.
    watch = g("game.houses.watch")
    if isinstance(watch, list) and all(isinstance(x, int) for x in watch):
        from .config import HOUSE_NAMES

        for h in watch:
            if h not in HOUSE_NAMES:
                out.append(f"settings: game.houses.watch: {h} is not an auction house id")
            if h == g("game.houses.primary"):
                out.append(f"settings: game.houses.watch lists the primary house {h}: it is never watched")
                continue
            for key in ("game.houses.hourly", "game.houses.daily_only"):
                if isinstance(g(key), list) and h in g(key):
                    out.append(f"settings: house {h} is in game.houses.watch and in {key}: a watch house is collected "
                               "when it opens and no analysis reads it, so it belongs in one list only")
    for key in ("game.houses.watch_min_auctions", "game.houses.watch_every_hours"):
        v = g(key)
        if v is not None and (not _num(v) or v < 1):
            out.append(f"settings: {key} must be a number, 1 or more, not {v!r}")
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
    v = g("alerts.mode")
    if v is not None and str(v).lower() not in ("auto", "leveling", "gold"):
        out.append(f"settings: alerts.mode must be auto, leveling or gold, not {v!r}")
    for key in ("alerts.floor_gold", "alerts.floor_held_gold"):
        # level -> gold from that level up ({1: 1.0, 60: 10.0})
        v = g(key)
        if v is not None and (not isinstance(v, dict) or not v
                              or not all(isinstance(k, int) and _num(x) and x >= 0 for k, x in v.items())):
            out.append(f"settings: {key} must map a level to gold, like {{1: 1.0, 60: 10.0}}, not {v!r}")
    for key in ("game.fees.faction_cut", "game.fees.neutral_cut"):
        v = g(key)
        if v is not None and (not _num(v) or not 0 <= v < 1):
            out.append(f"settings: {key} must be a fraction between 0 and 1")
    for key, allowed in (("forecast.drift_mode", ("legacy", "clamped")), ("forecast.best_target", ("legacy", "risk_adjusted")),
                         ("forecast.model", ("legacy", "v2", "v3")), ("forecast.cross_house", ("off", "offset")),
                         ("forecast.shadow", ("off", "legacy", "v2", "v3"))):
        v = g(key)
        if key in ("forecast.cross_house", "forecast.shadow") and v is False:     # YAML reads a bare off as false
            continue
        if v is not None and v not in allowed:
            out.append(f"settings: {key} must be one of {', '.join(allowed)}, not {v!r}")
    v = g("forecast.scorecard_fallback")      # forecast_scorecard.mode_of: true = no_edge, false = off
    if v is not None and v not in (True, False, "no_edge", "harms", "off"):
        out.append(f"settings: forecast.scorecard_fallback must be true, false, no_edge, harms or off, not {v!r}")
    if g("selling.cross_house") not in (None, True, False):
        out.append(f"settings: selling.cross_house must be true or false, not {g('selling.cross_house')!r}")
    if g("forecast.cross_house") == "offset" and g("forecast.model") not in ("v2", "v3"):
        out.append("settings: forecast.cross_house offset works with forecast.model v2 or v3 only (it is ignored on legacy)")
    v2 = g("forecast.v2")
    if v2 is not None:
        from .levelmodel import OPT_VALUES
        if not isinstance(v2, dict):
            out.append("settings: forecast.v2 must be a mapping of v2's switches")
            v2 = {}
        for k, v in v2.items():
            v = {False: "off", True: "on"}.get(v, v) if isinstance(v, bool) else v    # YAML reads a bare off as false
            if k not in OPT_VALUES:
                out.append(f"settings: forecast.v2.{k} is not a switch (known: {', '.join(sorted(OPT_VALUES))})")
            elif v not in OPT_VALUES[k]:
                out.append(f"settings: forecast.v2.{k} must be one of {', '.join(OPT_VALUES[k])}, not {v!r}")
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
    clock = g("wagers.sim_clock")
    if clock is not None and clock not in ("daily", "hourly"):
        out.append(f"settings: wagers.sim_clock must be daily or hourly, not {clock!r}")
    hn = g("wagers.hourly_noise")
    if hn is not None and hn not in ("inherited", "fitted"):
        out.append(f"settings: wagers.hourly_noise must be inherited or fitted, not {hn!r}")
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


def spike_errors(raw: Any) -> list[str]:
    """config/spike_model.yaml (research/forecast/fit_spikes.py): q_levels increasing in [0, 1]; per bucket, chances in
    [0, 1], positive half-lives, size quantiles (log excess, positive) as long as the levels and not decreasing.
    wagers.load_spikes refuses a file with any of these errors (the hourly clock then falls back to the daily one)."""
    if raw is None:
        return []
    where = "config/spike_model.yaml"
    if not isinstance(raw, dict) or not isinstance(raw.get("buckets"), dict) or not raw["buckets"]:
        return [f"{where}: needs a mapping of buckets"]
    out = []
    levels = raw.get("q_levels")
    if not isinstance(levels, list) or not levels or not all(_num(x) for x in levels):
        out.append(f"{where}: q_levels must be a list of numbers")
        levels = []
    elif any(not 0 <= x <= 1 for x in levels) or any(y <= x for x, y in zip(levels, levels[1:])):
        out.append(f"{where}: q_levels must be increasing levels in [0, 1]")
    for name, b in raw["buckets"].items():
        if not isinstance(b, dict):
            out.append(f"{where}: bucket {name} is not a mapping")
            continue
        nsd = b.get("noise_sd_hour")
        if nsd is not None and (not _num(nsd) or nsd <= 0):
            out.append(f"{where}: {name}.noise_sd_hour must be a positive number")
        rho = b.get("noise_rho_hour")
        if rho is not None and (not _num(rho) or not 0 <= rho < 1):
            out.append(f"{where}: {name}.noise_rho_hour must be in [0, 1)")
        for part in ("spike", "dip"):
            j = b.get(part)
            if j is None:
                continue
            if not isinstance(j, dict) or not _num(j.get("p_hour")) or not 0 <= j["p_hour"] <= 1:
                out.append(f"{where}: {name}.{part}.p_hour must be a chance")
                continue
            if not _num(j.get("half_life_h")) or j["half_life_h"] <= 0:
                out.append(f"{where}: {name}.{part}.half_life_h must be a positive number of hours")
            q = j.get("size_q")
            if q is not None and (not isinstance(q, list) or len(q) != len(levels) or not all(_num(x) for x in q)
                                  or any(x <= 0 for x in q) or any(y < x for x, y in zip(q, q[1:]))):
                out.append(f"{where}: {name}.{part}.size_q must be {len(levels)} positive, non-decreasing numbers")
        for k, v in (b.get("p_sale_hour") or {}).items():
            if not _num(v) or not 0 <= v <= 1:
                out.append(f"{where}: {name}.p_sale_hour.{k} must be a chance")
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
