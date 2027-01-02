"""The hourly pipeline: ingest -> collect -> analyze -> forecast -> bets -> anomalies -> plan -> alerts -> site.

Every step is isolated: a failure is recorded in state/health.json and the remaining steps still run, so
the dashboard and plan stay up even when Blizzard's feed or one module misbehaves.
"""

from __future__ import annotations

import logging
import os
import time
import traceback
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

import numpy as np
import pandas as pd

from . import anomalies as anomalies_mod
from . import (alert_feedback, archive, auctionator, betting, consumables, crafting, farming, kind_odds, ledger, leveling,
               plan as plan_mod, shopping,
               site, wagers)
from . import coach_discord, own_hours, selling
from .alerts import Discord
from .analytics import (JUMP_COLUMNS, RESET_COLUMNS, attach_meta, commodity_ids, index_drift_per_week, intraday_week, market_index,
                        market_view)
from .blizzard import BlizzardClient
from .calendar import Calendar
from .collect import primary_stats, run_collection, strip_private
from .config import Paths, Settings, now_utc
from .forecast import BAND_SCALE, Priors, forecast_items, log_forecasts, score_forecasts
from .forecast import scorecard as forecast_scorecard
from .forecast import shadow_scorecard
from .lab import arena as lab_arena
from .metadata import (apply_client_vendor, client_priced, crawl_recipes, load_recipes, refresh_vendor_prices,
                       resolve_names_via_search, trusted_vendor, update_item_metadata)
from .store import Store
from .universe import Universe, compute_tracked, norm

log = logging.getLogger(__name__)
LAUNCH = datetime(2026, 11, 4, 22, 0, tzinfo=timezone.utc)


@dataclass
class Context:
    paths: Paths
    settings: Settings
    store: Store
    now: datetime
    universe: Universe
    calendar: Calendar
    priors: Priors
    meta: dict = field(default_factory=dict)
    unresolved: list = field(default_factory=list)
    inv: dict = field(default_factory=dict)
    hourly: pd.DataFrame = field(default_factory=pd.DataFrame)
    daily: pd.DataFrame = field(default_factory=pd.DataFrame)
    view: pd.DataFrame = field(default_factory=pd.DataFrame)
    bw_hourly: pd.DataFrame = field(default_factory=pd.DataFrame)
    bw_view: pd.DataFrame = field(default_factory=pd.DataFrame)
    fc_summary: pd.DataFrame = field(default_factory=pd.DataFrame)
    fc_points: pd.DataFrame = field(default_factory=pd.DataFrame)
    recipes: list = field(default_factory=list)
    craft: pd.DataFrame = field(default_factory=pd.DataFrame)
    book: object = None
    farm: dict = field(default_factory=dict)
    index: pd.DataFrame = field(default_factory=pd.DataFrame)
    events: pd.DataFrame = field(default_factory=pd.DataFrame)
    portfolio: dict = field(default_factory=dict)
    manual_bets: list = field(default_factory=list)
    auto_bets: list = field(default_factory=list)
    best: list = field(default_factory=list)
    wild: list = field(default_factory=list)
    anomalies: list = field(default_factory=list)
    paper: pd.DataFrame = field(default_factory=pd.DataFrame)
    paper_summary: dict = field(default_factory=dict)
    plan: dict = field(default_factory=dict)
    lab: dict = field(default_factory=dict)
    coach: dict | None = None                           # the coach build of this run (coach_discord.build), shared
    vendor_check: list = field(default_factory=list)    # items whose merchant price the addon asks his client for
    clock: dict | None = None    # the market clock: buy, sell or neutral time by kind of good (clock.py)
    wagers: list = field(default_factory=list)
    forecast_card: dict = field(default_factory=dict)
    fc_points_shadow: pd.DataFrame | None = None     # forecast.shadow: the shadow model's points, logged and scored only
    fc_shadow_model: str | None = None   # ... and its engine (legacy, v2, v3): the log's namespace learn/forecasts_<model>
    fc_call: dict | None = None      # the forecast step's own arguments and fit: shopping_points asks it again by the day
    fc_points_raw: pd.DataFrame | None = None   # forecast.scorecard_fallback: the live points as made (logged, scored)
    fc_edge: dict | None = None      # ... the scorecard and base prices the fallback used (shopping_points applies it too)
    war_chest: dict = field(default_factory=dict)
    window_bets: list | None = None  # capital.link placed_only: the bets the 72-hour window would link (unplaced_line)
    arena: object = None
    data_ts: datetime | None = None
    health: dict = field(default_factory=lambda: {"steps": {}, "errors": []})

    def step(self, name: str):
        return _Step(self, name)


class _Step:
    def __init__(self, ctx: Context, name: str):
        self.ctx, self.name = ctx, name

    def __enter__(self):
        self.t0 = datetime.now(timezone.utc)
        return self

    def __exit__(self, exc_type, exc, tb):
        dt = (datetime.now(timezone.utc) - self.t0).total_seconds()
        ok = exc_type is None
        self.ctx.health["steps"][self.name] = {"ok": ok, "seconds": round(dt, 2)}
        if not ok:
            msg = f"{self.name}: {exc_type.__name__}: {exc}"
            log.error("%s\n%s", msg, "".join(traceback.format_exception(exc_type, exc, tb))[-2000:])
            self.ctx.health["errors"].append(msg)
        return True  # swallow: keep the pipeline going


def load_context(paths: Paths | None = None, settings: Settings | None = None) -> Context:
    paths = paths or Paths()
    paths.ensure()
    settings = settings or Settings.load(paths)
    store = Store(paths.data, paths.cache)
    from . import hardcore

    hardcore.activate(settings, store)    # launch houses that have opened: collected, archived and kept; never analysed
    ctx = Context(
        paths=paths, settings=settings, store=store, now=now_utc(),
        universe=Universe.load(paths.config / "universe.yaml"),
        calendar=Calendar.load(paths.config / "calendar.yaml"),
        priors=Priors.load(paths.config / "priors.yaml"),
    )
    ctx.meta = apply_client_vendor(store.load_items_meta(), store)
    ctx.unresolved = ctx.universe.resolve(ctx.meta)
    ctx.inv = _inventory(store, ctx.now)
    return ctx


def _inventory(store, now) -> dict:
    """The synced inventory, with his listings as his own post log knows them (ledger.with_posted_auctions)."""
    inv = store.read_json("ledger/inventory.json", {"chars": {}}) or {"chars": {}}
    try:
        return ledger.with_posted_auctions(inv, ledger.load_events(store), now)
    except Exception as exc:   # noqa: BLE001  the post log is a help, never a reason to lose the inventory
        log.warning("inventory: the post log could not be read into the listings (%s)", type(exc).__name__)
        return inv


def with_daily_rows(v: pd.DataFrame, dv: pd.DataFrame | None) -> pd.DataFrame:
    """The market view from hourly rows (`v`, analytics.market_view) with the items it does not describe, or not for
    a day yet ("thin"), taken from the daily view (`dv`, auctionator.daily_view). An item with a day or more of hourly
    rows keeps its row as it is, its sales count included."""
    if dv is None or dv.empty:
        return v
    if "min_b75" not in dv and "b75" in dv:
        dv = dv.assign(min_b75=dv["b75"])        # scan rows have one price per scan: their range is the lowest's range
    thin = set(v.index[v["data_quality"] == "thin"]) if not v.empty else set()
    add = dv[~dv.index.isin(v.index) | dv.index.isin(thin)] if not v.empty else dv
    # A thin hourly history still knows the market NOW better than the last Auctionator scan: keep the scan's
    # history (bands, volatility) but take the current prices and depth from the newest API snapshot, so the
    # forecast (which starts from the API level) and the bets (which buy at the current lowest) agree.
    now_cols = [c for c in ("n", "qty", "min", "mkt", "p10", "p25", "p50", "d5", "d10", "d25", "cost10")
                if not v.empty and c in v.columns]
    both = add.index.intersection(v.index) if not v.empty else add.index[:0]
    if len(both) and now_cols:
        add = add.copy()
        for c in now_cols:
            add.loc[both, c] = v.loc[both, c]
        if "ts" in add.columns and "ts" in v.columns:
            # and so were they seen: a bargain's "seen" (betting.bargains, the one reader) said the last daily row's
            # day for a listing of the newest snapshot (Waylaid Crate: Journeyman Ore, Dec 6: "seen" Dec 4 for a 40c
            # listing of 00:04 UTC that day). The view's column mixes both kinds of time already.
            add["ts"] = add["ts"].astype(object)
            add.loc[both, "ts"] = v.loc[both, "ts"]
        for c in RESET_COLUMNS + JUMP_COLUMNS:     # a relist or a jump in the last hours is news from the API too
            if c in v.columns:
                add.loc[both, c] = v.loc[both, c]
        if {"b10", "b90", "mkt"} <= set(add.columns):
            width = (add.loc[both, "b90"] - add.loc[both, "b10"]).replace(0, np.nan)
            add.loc[both, "band_pos"] = ((add.loc[both, "mkt"] - add.loc[both, "b10"]) / width).clip(-1, 2)
        if {"turnover_day", "sold_day_lo", "mkt"} <= set(add.columns):
            # gold traded a day is the sales at the lower of the usual and the latest price (market_view), and the
            # latest price is now the newest snapshot's, put in just above
            now_gold = (add.loc[both, "sold_day_lo"].fillna(0) * add.loc[both, "mkt"]).fillna(0.0)
            add.loc[both, "turnover_day"] = np.minimum(add.loc[both, "turnover_day"].fillna(0.0), now_gold)
        add.loc[both, "now_from"] = "api"
        if "hours" in v.columns:                  # the real hourly snapshots behind this item so far
            add.loc[both, "snap_hours"] = v.loc[both, "hours"].astype(float)
    return pd.concat([v[~v.index.isin(add.index)] if not v.empty else v, add])


def _selling_record(ctx: Context) -> dict | None:
    """His own selling record for the Bags page (selling.record): every auction the addon logged and how it ended,
    read with the house's hourly rows of his auction ids and its lows where the log has no word yet."""
    s = ctx.settings
    try:
        return selling.record(
            ctx.events, ctx.now, names={int(i): m["name"] for i, m in ctx.meta.items() if m.get("name")},
            vendor=trusted_vendor(ctx.meta), lows=ctx.hourly, hours=own_hours.load(ctx.store.root), inv=ctx.inv,
            tz=ZoneInfo(s.get("time.timezone", "America/Phoenix")), cut=float(s.get("game.fees.faction_cut", 0.05)))
    except Exception as exc:   # noqa: BLE001  a look back at his own posts, never a reason to lose the plan
        log.warning("selling record: could not be read from the log (%s)", type(exc).__name__)
        ctx.health.setdefault("warnings", []).append(f"selling record: {type(exc).__name__}")
        return None


def advice_rows(hourly: pd.DataFrame, tracked: list | None, cap: int) -> pd.DataFrame:
    """A secondary house's hourly rows limited to the first `cap` items of the ordered tracked list: the set the
    live advice read while those houses kept only that many (tracking.secondary_advice_items). Without a tracked
    list (a first run) the rows are kept as they are."""
    if hourly is None or hourly.empty or not tracked:
        return hourly
    head = {int(i) for i in list(tracked)[:max(int(cap), 0)]}
    return hourly[hourly["item"].astype("int64").isin(head)].reset_index(drop=True)


def odds_logged(store, day: str) -> set[str]:
    """The ids whose card was shown earlier on this market day (their chances are on the odds log)."""
    logged = store.read_json("state/odds_logged.json", {}) or {}
    ids = logged.get("ids") if logged.get("day") == day else None
    return {str(i) for i in ids} if isinstance(ids, list) else set()


def peer_hourly(store, s: Settings, house: int, now: datetime) -> dict:
    """The other houses' last day of hourly prices, for the cross-house view: the hourly houses the analysis reads
    (Settings.hourly_houses). A launch house (an opened Hardcore house, hardcore.py) is collected but is never one of
    them: a brand-new economy's prices say nothing about what an item is worth on the houses that are a month old."""
    others = {}
    for h in s.hourly_houses:
        if h != house:
            try:
                others[h] = store.load_hourly(h, days=1, end=now, columns=["mkt", "n", "qty"])
            except Exception as exc:   # noqa: BLE001  one house's file must not stop the run
                log.warning("cross_house: house %s could not be read (%s)", h, type(exc).__name__)
    return others


def forecast_others(store, s: Settings, house: int, days: int, now: datetime) -> dict:
    """The other houses' prices for the forecast's cross-house offset, from what the data branch keeps: hourly rows
    for the hourly houses and daily rows (a market day's average, known at its close) for the daily-only ones and
    for the items an hourly house does not keep by the hour. Settings.all_houses: never a launch house."""
    from .levelmodel import others_from_daily

    others = {}
    for h in s.all_houses:
        if h == house:
            continue
        dd = others_from_daily(store.load_daily(h, months=2), s.day_boundary_hour)
        if h in s.hourly_houses:     # hourly rows for the items it keeps hourly, daily rows for the rest
            hr = store.load_hourly(h, days=days, end=now, columns=["mkt"])   # all the offset reads
            others[h] = (hr, 3)
            dd = dd[~dd["item"].isin(set(hr["item"].unique()))] if not hr.empty else dd
            if not dd.empty:
                others[f"{h}-daily"] = (dd, 36)
        else:
            others[h] = (dd, 36)
    return others


def analyze(ctx: Context) -> None:
    s, store = ctx.settings, ctx.store
    house = s.primary_house
    days = int(s.get("tracking.history_days_for_signals", 21))
    with ctx.step("load_history"):
        ctx.hourly = store.load_hourly(house, days=days, end=ctx.now)
        # what he posted and the house no longer shows was bought (ledger.gone_from_the_house): before any step
        # reads what he holds
        try:
            ctx.inv = ledger.gone_from_the_house(ctx.inv, ctx.hourly, ctx.now)
        except Exception as exc:   # noqa: BLE001  a help, never a reason to lose the inventory
            log.warning("inventory: the house's lows could not be read against his listings (%s)", type(exc).__name__)
        ctx.daily = store.load_daily(house, months=24)
        # Auctionator backfill (the owner's own scans since launch) fills days our collector didn't see
        bf = auctionator.as_daily(auctionator.load_backfill(store), ctx.daily)
        if not bf.empty:
            ctx.daily = (bf if ctx.daily.empty else pd.concat([ctx.daily, bf], ignore_index=True)).sort_values(["item", "day"]).reset_index(drop=True)
            ctx.health["backfill_rows"] = int(len(bf))
        if 117 in s.hourly_houses:
            # the Blackwater view (anomalies, item pages) stays on the items it had before every house went hourly
            # (tracking.secondary_advice_items of the ordered tracked list); the rest feed only the forecast
            ctx.bw_hourly = advice_rows(store.load_hourly(117, days=7, end=ctx.now),
                                        (store.read_json("state/tracked.json", {}) or {}).get("items"),
                                        int(s.get("tracking.secondary_advice_items", 300)))
        if not ctx.hourly.empty:
            ctx.data_ts = ctx.hourly["ts"].max().to_pydatetime()
            ctx.health["data_source"] = "api"
        elif bf is not None and not bf.empty:
            # no API data yet: the data is as fresh as the owner's last Auctionator scan
            st = store.read_json("state/auctionator.json", {}) or {}
            if st.get("last_scan"):
                ctx.data_ts = datetime.fromtimestamp(int(st["last_scan"]), tz=timezone.utc)
            else:  # no scan time recorded: the end of the newest backfill day
                last = pd.Timestamp(str(bf["day"].max())).tz_localize("UTC") + pd.Timedelta(hours=23, minutes=59)
                ctx.data_ts = last.to_pydatetime()
            ctx.health["data_source"] = "auctionator"
    with ctx.step("market_view"):
        v = market_view(ctx.hourly, lookback_days=int(s.get("bets.swing_lookback_days", 7)), day_boundary_hour=s.day_boundary_hour)
        # an item without hourly history (not tracked, or not for a day yet) is described from its daily rows: the
        # Auctionator backfill, and since Nov 27 the house's own daily rows, which carry its measured sales
        v = with_daily_rows(v, auctionator.daily_view(ctx.daily, ctx.now))
        if not v.empty and {"mkt", "min"} <= set(v.columns):
            # A row without a price cannot be forecast, planned or sent to the addon. One slipping through stopped
            # every run after the Nov 29 day close (three sold-out items). Count them, so a jump is noticed.
            unpriced = ~(v["mkt"] > 0) | ~(v["min"] > 0)
            if unpriced.any():
                ctx.health["view_unpriced_dropped"] = int(unpriced.sum())
                v = v[~unpriced]
        ctx.view = attach_meta(v, ctx.meta, ctx.universe)
        vendor = store.read_json("static/vendor_prices.json", {}) or {}
        if not ctx.view.empty:
            ctx.view["vendor_buy"] = [float(vendor.get(str(int(i)), np.nan)) for i in ctx.view.index]
        if not ctx.bw_hourly.empty:
            ctx.bw_view = market_view(ctx.bw_hourly, lookback_days=7, day_boundary_hour=s.day_boundary_hour)
        ctx.index = market_index(ctx.daily, include_backfill=True, eligible=commodity_ids(ctx.meta))  # dashboard
    with ctx.step("cross_house"):
        # the other houses' price beside every item (research H7, Supported Dec 5): shown on the market and item
        # pages and in a sell line's words; it changes a sell call only under the owner's selling.cross_house
        if not ctx.view.empty and not ctx.hourly.empty:
            from . import crosshouse
            peers = crosshouse.peer_view(ctx.hourly, peer_hourly(store, s, house, ctx.now), ctx.hourly["ts"].max())
            ctx.view = crosshouse.attach(ctx.view, peers)
            ctx.health["cross_house_items"] = int(len(peers))
    with ctx.step("forecast"):
        # the market-wide drift comes from hourly API days; Auctionator days count only if the owner accepted that
        # (research finding "market drift from the backfill" sets forecast.drift_from_backfill)
        src = (ctx.index if s.get("forecast.drift_from_backfill", False)
               else market_index(ctx.daily, eligible=commodity_ids(ctx.meta)))
        drift = index_drift_per_week(src) or 0.0
        ctx.health["market_drift_week"] = round(drift, 4)
        cp = s.get("forecast.cost_push", {}) or {}
        catch = None
        if cp.get("enabled"):   # off until the owner accepts the reagent study (research finding cost_push)
            from . import costpush
            catch = costpush.forecast_catch_up(costpush.run(
                ctx.daily, load_recipes(store), store.read_json("static/vendor_prices.json", {}) or {}, ctx.meta, {}, set(),
                ctx.now, s).get("watch"), int(cp.get("horizon_days", 7)))
        # forecast v2 (forecast.model, the owner's switch; "legacy" by default) and its cross-house offset
        # (forecast.cross_house): the other houses' prices come from what the data branch keeps, hourly rows for the
        # hourly houses and daily rows (a market day's average, known at its close) for the daily-only ones
        fc_model = str(s.get("forecast.model", "legacy"))
        fc_cross = s.get("forecast.cross_house", "off")
        fc_cross = "off" if fc_cross in (None, False) else str(fc_cross)     # YAML reads a bare off as false
        # forecast.shadow (default v2): an engine other than the live one (legacy, v2, v3) also runs on the same
        # inputs and its points are only logged and scored (learn/forecasts_<model>, learn/scores_<model>), so real
        # scores decide a switch. The shadow naming the live engine runs nothing (v2 beside a live v2: the default)
        fc_shadow = s.get("forecast.shadow", "v2")
        fc_shadow = "off" if fc_shadow in (None, False) else str(fc_shadow)
        shadow_model = fc_shadow if fc_shadow in SHADOW_MODELS and fc_shadow != fc_model else None
        others = None
        if (fc_model in ("v2", "v3") or shadow_model in ("v2", "v3")) and fc_cross == "offset":
            others = forecast_others(store, s, house, days, ctx.now)
        v2_opts = v2_options(s.get("forecast.v2"), ctx.health)   # v2's own switches (defaults = v2 as of Dec 2)
        # one set of arguments for the live call, the shadow and the shopping lists' day-by-day path (shopping_points:
        # the same forecast asked again for a few items, with the level model this call fits)
        kw = dict(band_scale=float(s.get("forecast.band_scale", BAND_SCALE)), catch_up=catch,
                  recurring=bool(s.get("forecast.recurring_events", False)),
                  drift_mode=str(s.get("forecast.drift_mode", "legacy")),
                  best_target=str(s.get("forecast.best_target", "legacy")),
                  best_max_days=float(s.get("forecast.best_max_days", 14)),
                  cross_house=fc_cross, others=others, v2_opts=v2_opts)
        if fc_model == "v3":    # live v3 (the owner's switch): its band calibrated on its own resolved forecasts
            kw["v3_calib"] = v3_calibration(store, ctx.now, ctx.health)
        call = {"kw": kw, "drift": drift, "model": fc_model, "fit": {}}
        ctx.fc_summary, ctx.fc_points = forecast_items(ctx.view, ctx.hourly, ctx.calendar, ctx.priors, ctx.now, LAUNCH, drift,
                                                       model=fc_model, fit=call["fit"], **kw)
        ctx.fc_call = call
        if ctx.fc_summary is not None and ctx.fc_summary.attrs.get("levelmodel"):
            ctx.health["forecast_v2"] = ctx.fc_summary.attrs["levelmodel"]
        if shadow_model:
            kw_sh = {k: v for k, v in kw.items() if k != "v3_calib"}
            shadow_forecast(ctx, kw_sh, drift, model=shadow_model, fit=call["fit"], store=store,
                            live=(ctx.fc_summary, ctx.fc_points) if fc_model == "v2" else None)
        # the forecast scorecard (forecast_scorecard.py): where the live engine has not beaten "no change" on a kind of
        # good and horizon, he sees the better baseline there and no call acts on its move; the raw points are logged
        edge_fallback(ctx, store, fc_model)
    with ctx.step("crafting"):
        ctx.recipes = load_recipes(store)
        if ctx.recipes and not ctx.view.empty:
            vendor = [i for i in ctx.universe.ids() if "vendor_reagent" in ctx.universe.id_to_entry[i].tags]
            book = crafting.PriceBook(ctx.view, ctx.meta, vendor, store.read_json("static/vendor_prices.json", {}) or {})
            ctx.book = book
            names = {int(i): m.get("name") for i, m in ctx.meta.items()}
            ctx.craft = crafting.margins(ctx.recipes, book, float(s.get("game.fees.faction_cut", 0.05)), names)
    with ctx.step("reagents"):
        # Reagent watch (costpush.py): every recipe mapped both ways; a product whose reagents got dearer while it
        # lagged may catch up, and the herbs/skins/fish you gather may follow a product that jumped. The study on
        # our own history says how much of that is real (shown with the list; in forecasts only once accepted).
        from . import costpush
        gather = set(farming.owner_professions(s, ledger.profession_names(ctx.inv))["gather"])
        tags = {int(i): set(e.tags) for i, e in ctx.universe.id_to_entry.items()}
        ctx.reagents = costpush.run(ctx.daily, ctx.recipes or load_recipes(store),
                                    store.read_json("static/vendor_prices.json", {}) or {}, ctx.meta, tags, gather, ctx.now, s)
    with ctx.step("portfolio"):
        ctx.events = ledger.load_events(store)
        ctx.portfolio = ledger.portfolio(ctx.inv, ctx.view, ctx.events, ctx.meta, float(s.get("game.fees.faction_cut", 0.05)))
        name_to_id = {k: v[0] for k, v in ctx.universe.name_to_ids.items()}
        name_to_id.update({norm(m["name"]): int(i) for i, m in ctx.meta.items() if m.get("name") and norm(m["name"]) not in name_to_id})
        ctx.manual_bets = ledger.load_manual_bets(ctx.paths.ledger / "bets.yaml", name_to_id)
        # what is still in each auto-linked bet: selling its units closes it (they never closed before, so every
        # purchase stayed War Chest exposure forever); a purchase and its "Auction won" mail count once
        ctx.auto_bets = load_bets(ctx)
    with ctx.step("bets"):
        cap = plan_mod.capital_state(s, ctx.portfolio.get("gold") if ctx.inv.get("chars") else None,
                                     ledger.exposure(ctx.auto_bets))
        owner = farming.owner_professions(s, ledger.profession_names(ctx.inv))
        profs = set(owner["gather"]) | set(owner["craft"]) or None
        names = {e.id: (e.short or e.name) for e in ctx.calendar.events}
        ctx.best, ctx.wild = betting.generate(ctx.view, ctx.fc_summary, ctx.fc_points, s, ctx.now, ctx.craft, profs,
                                              budget_left=cap["play_money"]["available"], event_names=names,
                                              reach=farming.owner_reach(s, ctx.inv), known=farming.known_recipes(ctx.inv),
                                              event_conf={e.id: e.confidence for e in ctx.calendar.events})
        if s.get("bets.paper_trade_all_suggestions", True):
            betting.paper_log(store, ctx.best + ctx.wild, ctx.now, s.market_day(ctx.now),
                              shown=odds_logged(store, s.market_day(ctx.now)))
        reach, known = farming.owner_reach(s, ctx.inv), farming.known_recipes(ctx.inv)
        craftable = set()
        if ctx.craft is not None and not ctx.craft.empty and profs:
            for c in ctx.craft.to_dict("records"):
                need = c.get("profession")
                if need in profs and (reach.get(need) or {}).get("skill") is not None and farming.can_craft(
                        {"profession": need, "skill": c.get("skill"), "name": c.get("recipe"),
                         "crafted_name": c.get("product_name")}, reach, known):
                    craftable.add(int(c["product"]))
        ctx.paper = betting.paper_evaluate(store, ctx.view, ctx.now, ctx.hourly, float(s.get("game.fees.faction_cut", 0.05)),
                                           daily=ctx.daily, craftable=craftable)
        ctx.paper_summary = betting.paper_summary(ctx.paper)
        if not ctx.events.empty:
            ledger.autolink_purchases(store, ctx.events, ctx.paper.to_dict("records") if not ctx.paper.empty else [])
            ctx.auto_bets = load_bets(ctx)
    with ctx.step("arena"):
        # the Gurubashi Arena steps once per completed market day (cheap otherwise: it just loads its state)
        cfg = lab_arena.load_config(ctx.paths.config / "lab.yaml")
        vendor_ids = {int(k) for k in (store.read_json("static/vendor_prices.json", {}) or {})}
        ar = lab_arena.run(store, cfg, ctx.daily, ctx.meta, ctx.universe, ctx.calendar, ctx.priors,
                           today=s.market_day(ctx.now), vendor_ids=vendor_ids, settings=s)
        from .research import pending_by_type
        hire = {int(f["evidence"]["id"]): f["id"] for f in pending_by_type(ctx.paths.research, "lab_promote")
                if (f.get("evidence") or {}).get("id") is not None}
        ctx.arena = ar
        ctx.lab = lab_arena.summary(ar, ctx.meta, ctx.now, findings=hire,
                                    api_days=_api_days(ctx.daily, s.market_day(ctx.now)), today=s.market_day(ctx.now))
        if ar is not None and ar.exists:
            ctx.health["arena"] = {"day": ar.meta.get("last_day"), "season": ar.meta.get("season"),
                                   "challengers": len(ar.ids("strategy")), "houses": ar.meta.get("houses"),
                                   "timing": ar.meta.get("timing")}
    with ctx.step("wagers"):
        # wager cards: chance, upside, downside and expected gold from simulated weeks; stakes from the War Chest
        exposure = ledger.exposure(ctx.auto_bets)
        decisions = store.read_jsonl("ledger/wager_decisions.jsonl")
        cap = plan_mod.capital_state(s, ctx.portfolio.get("gold") if ctx.inv.get("chars") else None, exposure)
        # wagers already running count against capital.play_money.max_open_bets
        running = {int(b.get("item") or 0) for b in ctx.auto_bets if b.get("status", "open") == "open"}
        running |= {int(b.get("item_id") or 0) for b in ctx.manual_bets
                    if b.get("status", "open") == "open" and b.get("play_money")}
        cap.setdefault("play_money", {})["open_bets"] = len(running - {0})
        # the long shots he holds are part of the quarter of the chest long shots share (max_wild_fraction)
        cap["play_money"]["open_wild"] = ledger.exposure(ctx.auto_bets, wild_only=True)
        # what he holds a wager on: a card on it is today's estimate for it, not a card to place again. It takes no
        # new stake (one gold a wager is one gold an item), so every screen says what he holds instead of "buy"
        mine: dict[int, dict] = {}
        for b in ctx.auto_bets:
            if b.get("status", "open") == "open" and b.get("item") and int(b.get("qty") or 0) > 0:
                h = mine.setdefault(int(b["item"]), {"qty": 0, "cost": 0})
                h["qty"] += int(b["qty"])
                h["cost"] += ledger.bet_cost(b)
        skipped = wagers.skipped_keys(decisions, ctx.now)      # no part of "all staked wagers together"
        records = (ctx.paper_summary or {}).get("by_kind") or {}
        name_to_id = {k: v[0] for k, v in ctx.universe.name_to_ids.items()}
        name_to_id.update({norm(m["name"]): int(i) for i, m in ctx.meta.items() if m.get("name") and norm(m["name"]) not in name_to_id})
        extra = wagers.scout_bets(ctx.paths.config / "scout_wagers.yaml", ctx.view, name_to_id, ctx.now)
        extra += lab_arena.gladiator_bets(ctx.arena, ctx.meta, s.market_day(ctx.now))
        # items you gather yourself are farm quests, not wagers to buy (farming decides what you can gather)
        gather = None
        try:
            gather = gathered_items(ctx)
            ctx.health["gatherable"] = len(gather)
        except Exception as exc:  # noqa: BLE001 - a farming hiccup must not stop the wagers
            log.warning("gatherable_ids failed: %s", type(exc).__name__)
            ctx.health.setdefault("warnings", []).append(
                f"wagers: gathered items unknown ({type(exc).__name__}): wagers may buy what you farm")
        out: dict = {}
        # sized once, the cards he placed and has not bought among the rest: together they stay within what is free,
        # and a tap moves no other card. (Until Dec 6 a placement sized every card again out of what was left after
        # its stake, the placed card included, so its stake counted twice: a Bauxite ×7 Nixxle had posted fell to ×0.)
        # the craft-cost guard (capital.play_money.guards, arena audit P2) needs what each card's good costs to make
        made = (craft_costs(ctx, [b.get("item") for b in ctx.best + ctx.wild + extra])
                if wagers.stake_guards(s).get("max_entry_over_craft") else None)
        odds = []
        odir = store.root / "learn" / "odds"
        # as many months as the paper trades are read for: a card is graded on its date, up to two months after it
        # was shown, and stays graded as long as its trade stays in the record
        for f in sorted(odir.glob("*.jsonl"))[-betting.PAPER_MONTHS:] if odir.exists() else []:
            odds += store.read_jsonl(f.relative_to(store.root).as_posix())
        # honest odds per kind (wagers.kind_odds): the paper record of the cards the simulation in use made so far
        kfit = None
        ko = kind_odds.settings_of(s)
        if ko.get("enabled"):
            try:
                kv = kind_odds.votes(kind_odds.graded(ctx.paper, odds, clock=wagers.clock_in_use(s)[0]))
                kfit = kind_odds.fit(kv, float(ko["prior_votes"]), int(ko["min_votes"]))
            except Exception as exc:  # noqa: BLE001 - a bad record must not stop the wagers: the raw chances stand
                log.warning("kind_odds fit failed: %s", type(exc).__name__)
                ctx.health.setdefault("warnings", []).append(f"wagers: odds per kind not fitted ({type(exc).__name__})")
        cards = wagers.build(ctx.best + ctx.wild, ctx.view, ctx.fc_points, ctx.meta, s, ctx.now, cap, records,
                             trusted_vendor(ctx.meta), extra, ctx.fc_summary, exclude=gather, out=out, held=mine,
                             skipped=skipped, craft_costs=made, kind_fit=kfit)
        if kfit:
            kinfo = {"pooled": kfit["pooled"], "kinds": kfit["kinds"], "cap": ko["cap"],
                                       "fill_haircut": ko["fill_haircut"]}
        wagers.apply_decisions(cards, decisions, ctx.now)
        # what he sees: one card per item (every card is still paper-traded and graded below); a card that rides
        # along under `also` takes no stake and no max_open_bets slot he never sees
        ctx.wagers = wagers.one_card_per_item(cards)
        shown = {c["id"] for c in ctx.wagers}
        for c in cards:
            if c["id"] not in shown and c.get("qty"):
                c["qty"], c["stake"], c["cost"] = 0, 0, 0
        # a card he placed and has not bought is still free gold (Today, `status` and the game say so), counted once
        # among the staked cards
        ctx.war_chest = wagers.war_chest(ctx.wagers, cap, records, out.get("joint"))
        unplaced = unplaced_line(ctx)
        if unplaced:
            ctx.war_chest["unplaced"] = unplaced
        # keep score of the odds: every card's claims, logged once a day, graded when its paper trade reaches its date
        day = s.market_day(ctx.now)
        seen = odds_logged(store, day)
        if s.get("bets.paper_trade_all_suggestions", True):
            betting.paper_log(store, wagers.paper_rows(cards, day), ctx.now, day, shown=seen)
        rows = [r for r in wagers.odds_rows(cards, day) if r["id"] not in seen]
        if rows:
            store.append_jsonl(f"learn/odds/{ctx.now.strftime('%Y-%m')}.jsonl", rows)
            store.write_json("state/odds_logged.json", {"day": day, "ids": sorted(seen | {r["id"] for r in rows})})
            odds += rows
        if kfit:
            ctx.war_chest["kind_odds"] = kinfo
        ctx.war_chest["odds_check"] = wagers.odds_check(ctx.paper, odds, clock=out.get("clock"))
        store.write_json("state/wagers.json", {"generated": ctx.now.isoformat(timespec="seconds"),
                                               "war_chest": ctx.war_chest, "wagers": ctx.wagers[:20]}, indent=None)
    with ctx.step("anomalies"):
        held = {}
        # only what he could sell: not soulbound, bind-on-pickup or quest items, and not gear that may be bound
        # (bind-on-equip gear before the addon reports binding: Sage's Stave, worn, was a "spike" alert on Dec 4)
        h = ledger.holdings(ctx.inv, ctx.meta, sellable=True)
        if not h.empty:
            h = h[~h["bound_unknown"]]
            # what is already posted is not stock to sell into a spike (Fel-Tainted Flesh, Dec 4: alerted 11 minutes
            # after he had listed both)
            h = h[h["container"] != "auctions"]
            held = h.groupby("item")["qty"].sum().to_dict()
            # the consumables on his kits are his own stock, never stock to sell (owner, Dec 27: "i dont want market
            # alerts to sell consumables im holding for my own use"): no "you hold N: list some now" for them
            own = consumables.own_items(consumables.load(ctx.paths.config / "consumables.yaml"), ctx.meta)
            held = {i: q for i, q in held.items() if int(i) not in own}
        idx_change = None
        if not ctx.view.empty and "chg_24h" in ctx.view:
            liquid = ctx.view[(ctx.view["sold_day_lo"].fillna(0) >= 20)]
            if "sold_from" in liquid:
                # the goods followed hour by hour only, as before Dec 6, 2026: their change is the newest snapshot
                # against 24 hours earlier. A good described from its daily rows (which have counted its sales since
                # then) compares its last two closed market days, up to a day and a half old
                liquid = liquid[liquid["sold_from"] != "daily"]
            if len(liquid) >= 20:
                idx_change = float(liquid["chg_24h"].median())
        ctx.anomalies = anomalies_mod.detect(ctx.view, s, held, ctx.bw_view, idx_change,
                                             int(float(s.get("capital.play_money.budget_gold", 5)) * 10_000),
                                             ctx.now.strftime("%Y-%m-%d"),
                                             merchant=store.read_json("static/vendor_prices.json", {}) or {})
        # vendor prices Blizzard just changed. Merchant flips are no longer alerted or shown (owner, Dec 27, "Remove
        # flips entirely": 1-3% of them were still listed an hour later, analysis/flip-speed); collect still records them
        flips_doc = store.read_json("state/flips.json", {}) or {}
        confirmed = client_priced(ctx.meta)
        day = ctx.now.strftime("%Y-%m-%d")
        ctx.anomalies += anomalies_mod.from_vendor_changes(store.read_jsonl("static/vendor_changes.jsonl")[-200:], ctx.now, day)
        ctx.health["merchant_check"] = anomalies_mod.merchant_check(ctx.anomalies, confirmed,
                                                                    anomalies_mod.fresh_suspect(flips_doc, ctx.now))
        # what the addon asks his client for after login: what he holds, the market (and the snapshot's suspect prices)
        ctx.vendor_check = site.addon_vendor_check(flips_doc, ledger.holdings(ctx.inv), ctx.view, ctx.meta)
        ctx.anomalies.sort(key=lambda a: -a["severity"])
    with ctx.step("plan"):
        cds = ledger.cooldowns(ctx.inv, ctx.now)
        upcoming = ctx.calendar.upcoming(ctx.now, days=30)
        level = max((int(ch.get("level") or 0) for ch in (ctx.inv.get("chars") or {}).values()), default=0) or None
        # wagers you placed count as open bets: what you hold for one is held for its target, never sold early
        placed = [c for c in ctx.wagers or [] if c.get("decision") == "placed"]
        bought = ledger.recent_purchases(ctx.events, ctx.auto_bets, ctx.now)
        # what an open shopping list still buys is kept, not sold (owner, Dec 15: gold goes to the Tailoring switch)
        try:
            keep = shopping.keeps(shopping.load(ctx.paths.config / "shopping.yaml"), ctx.meta,
                                  date.fromisoformat(s.market_day(ctx.now)), s)
        except Exception as exc:  # noqa: BLE001
            keep = {}
            ctx.health.setdefault("warnings", []).append(f"shopping keeps: {type(exc).__name__}")
        ctx.plan = plan_mod.build_plan(s, ctx.now, ctx.view, ctx.fc_summary, ctx.portfolio, ctx.best, ctx.wild, ctx.anomalies,
                                       ctx.manual_bets, ctx.auto_bets, cds, upcoming, ctx.data_ts, meta=ctx.meta, level=level,
                                       placed=placed, estimates=card_estimates(ctx.wagers),
                                       bought=bought, for_lists=keep)
        # what his auction house buys that are neither flips nor wagers cost a day (the last 21 days): the riding
        # study of Dec 5 found 7g 44s of them in six days, more than his questing netted, the biggest lever on riding
        ctx.plan["use_spend_day"] = int(round(sum(int(b.get("cost") or 0) for b in bought.values()) / 21))
        # his real wagers, the same rows on every screen: held, paid (the mail's Amount Paid), the card he placed, now
        ctx.plan["my_wagers"] = ledger.bet_book(ctx.auto_bets, ctx.view, float(s.get("game.fees.faction_cut", 0.05)),
                                                ctx.inv, ctx.events, ctx.now,
                                                ZoneInfo(s.get("time.timezone", "America/Phoenix")))
        since = scoreboard_since(s)
        if since:
            # the reset's weekly scoreboard (Dec 11; arena audit P4): realized per wager and week, beside doing nothing
            ctx.plan["wager_scoreboard"] = ledger.wager_scoreboard(
                ctx.auto_bets, ctx.events, ctx.inv, ctx.now, since, float(s.get("game.fees.faction_cut", 0.05)),
                int(s.get("capital.goals.gold.week_days", 7) or 7), ctx.plan["my_wagers"])
        # his trading record (Dec 14, "play stock market trader"): every buy on a card's tip, placed or not, in real
        # gold, apart from the paper record (ledger.trading_record)
        ctx.plan["trading_record"] = trading_record(ctx)
        # a crafted item's card and wager say what it costs to make today: makers answer a high price with supply
        if ctx.recipes and ctx.book is not None:
            by_product = crafting.index_recipes(ctx.recipes)
            names = {int(i): m.get("name") for i, m in ctx.meta.items() if m.get("name")}
            for row in list(ctx.wagers or []) + list(ctx.plan["my_wagers"]):
                if row.get("item") and int(row["item"]) in by_product:
                    made = crafting.make_cost(int(row["item"]), ctx.book, by_product, names)
                    if made:
                        row["make"] = made
        ctx.plan["wagers"] = ctx.wagers[:12]
        # one source of truth: the Quest Log's buys, the Auctionator list, `quests` and the brief come from the cards
        ctx.plan["buy"], ctx.plan["wild"] = plan_mod.buys_from_cards(ctx.wagers)
        ctx.plan["minutes"] = plan_mod.errand_minutes(ctx.plan)
        ctx.plan["selling"] = _selling_record(ctx)
        ctx.plan["war_chest"] = ctx.war_chest
    with ctx.step("farming"):
        events = {e.id: (e.short or e.name) for e in ctx.calendar.events}
        raid = next((e for e in ctx.calendar.upcoming(ctx.now, days=45) if e.type == "raid_unlock"), None)
        ctx.farm = farming.build(s, ctx.view, ctx.fc_summary, ctx.meta, ctx.recipes, ctx.craft, ctx.book,
                                 ledger.profession_names(ctx.inv), events, ctx.inv,
                                 cfg=farming.load_gathering(ctx.paths.config / "gathering.yaml"), now=ctx.now,
                                 raid_day=raid.start if raid else None, log=ctx.events,
                                 loot=ledger.load_income(ctx.store, "loot"))
        ctx.plan["farm"] = ctx.farm
        # one call per item: spikes on things you gather become farming calls, then alerts split into headlines
        # (worth alerts.floor_gold or more to you) and quiet lines
        every = ctx.plan.get("alerts", []) + ctx.plan.get("quiet_alerts", [])
        farming.reconcile_spikes(ctx.farm, every, ctx.meta)
        planned = {x["item"] for x in ctx.plan.get("sell", []) + ctx.plan.get("hold", [])}
        paused = bool(((ctx.plan.get("capital") or {}).get("play_money") or {}).get("paused"))
        ctx.plan["alerts"], ctx.plan["quiet_alerts"] = plan_mod.split_alerts(
            every, planned, paused, floor=int(ctx.plan.get("alert_floor") or plan_mod.ALERT_WORTH),
            kept=plan_mod.supplies(ctx.plan.get("kept") or []),
            held_floor=ctx.plan.get("alert_floor_held"), leveling=ctx.plan.get("alert_mode") == "leveling")
        # his 👍/👎 on past alerts (alert_feedback): a kind of alert he keeps turning down, or an item he just turned
        # down, goes to the quiet lines. It only ever quiets; floors move by research finding.
        try:
            gate = alert_feedback.gate(store, s, ctx.now)
            ctx.plan["alerts"], ctx.plan["quiet_alerts"] = alert_feedback.apply(
                ctx.plan["alerts"], ctx.plan["quiet_alerts"], gate, ctx.now.strftime("%Y-%m-%d"))
            ctx.plan["alert_feedback"] = alert_feedback.summary(store, ctx.now, gate)
        except Exception as exc:  # noqa: BLE001  the taps are a refinement: never a reason to lose the plan
            log.warning("alert feedback: %s", type(exc).__name__)
            ctx.health.setdefault("warnings", []).append(f"alert feedback: {type(exc).__name__}")
        # every headline alert says where its numbers come from and how sure they are; one on an input that is not
        # verified (an old snapshot, a merchant price his client never gave, no sales measured) stays a quiet line
        ctx.plan["alerts"], ctx.plan["quiet_alerts"] = anomalies_mod.attach_evidence(
            ctx.plan["alerts"], ctx.plan["quiet_alerts"], ctx.view, ctx.data_ts, ctx.now, client_priced(ctx.meta),
            ctx.meta, ZoneInfo(s.get("time.timezone", "America/Phoenix")))
        ctx.plan["quiet_alerts"] = ctx.plan["quiet_alerts"][:8]
        ctx.plan["headline"] = plan_mod.headline_of(ctx.plan)
        if ctx.fc_edge:     # one plain line: where the forecast beats "no change", where it shows today's price
            from .forecast_scorecard import edge_line
            ctx.plan["forecast_edge"] = edge_line(ctx.fc_edge["card"])
        # profession routes priced at today's market (e.g. the Mage's Tailoring to Mooncloth)
        ctx.plan["leveling"] = leveling.build(leveling.load_routes(ctx.paths.config / "routes"), ctx.farm.get("reach") or {},
                                              ctx.farm["professions"]["craft"], ctx.view, ctx.meta,
                                              store.read_json("static/vendor_prices.json", {}) or {},
                                              float(s.get("game.fees.faction_cut", 0.05)), inv=ctx.inv or None)
        # your next 10 minutes: the spine of every surface (dashboard, Nixxle, brief, addon)
        ctx.plan["bag_space"] = farming.bag_space(ctx.inv)
        day = s.market_day(ctx.now)
        lv_name, lv_char = plan_mod.leveling_char(ctx.inv)
        ctx.plan["next10"] = plan_mod.next10(ctx.plan, plan_mod.track_gold(store, ctx.inv, day),
                                             levels=plan_mod.track_level(store, ctx.inv, day),
                                             riding_cfg=s.get("capital.riding_forecast", {}) or {},
                                             capital_cfg=s.get("capital", {}) or {}, char=lv_char,
                                             progress=plan_mod.xp_samples(ledger.load_income(store, "progress"), lv_name),
                                             played=plan_mod.played_week(plan_mod.played_days(store, lv_name), ctx.now,
                                                                         tz=ZoneInfo(s.get("time.timezone", "America/Phoenix"))))
    with ctx.step("shopping"):
        # After next10 on purpose: a shopping line is a purchase for use, timed by the forecast. It is on the dashboard
        # only: not in the next 10 minutes, the brief, Nixxle's messages or the addon, and never a wager.
        lists = shopping.load(ctx.paths.config / "shopping.yaml")
        if lists:
            day = s.market_day(ctx.now)
            ids = shopping.item_ids(lists, ctx.meta)
            t0 = time.perf_counter()
            points = shopping_points(ctx, ids, shopping.horizon(lists, date.fromisoformat(day)))
            took = time.perf_counter() - t0
            hold = ledger.holdings(ctx.inv)
            hold = hold[hold["container"] != "auctions"]        # what he posted is for sale, not for the raid
            held = {int(i): int(q) for i, q in hold.groupby("item")["qty"].sum().items()}
            built = shopping.build(lists, ctx.view, points, day, s, ctx.meta, held)
            ctx.plan["shopping"] = built
            # the raid date's gold budget on the gold scoreboard: it prices the raid kit from the lists just built
            plan_mod.attach_budget(ctx.plan.get("next10"), s.get("capital", {}) or {}, built, ctx.now)
            ctx.health["shopping"] = {"lists": len(built["lists"]), "lines": sum(len(x["lines"]) for x in built["lists"]),
                                      "unresolved": len(built["unresolved"]), "forecast_points": int(len(points)),
                                      "forecast_seconds": round(took, 2)}
    with ctx.step("consumables"):
        # The kits he carries, by level (config/consumables.yaml): the addon's auction house panel shows the lines for
        # the level it sees beside what the character carries; the Shopping page shows them all. No call, no wager.
        kits = consumables.load(ctx.paths.config / "consumables.yaml")
        if kits:
            _, lv = plan_mod.leveling_char(ctx.inv)
            level = int(lv["level"]) if lv and str(lv.get("level") or "").isdigit() else None
            built = consumables.build(kits, ctx.view, ctx.meta, level, consumables.class_levels(ctx.inv))
            ctx.plan["consumables"] = built
            ctx.health["consumables"] = {"kits": len(built["kits"]), "unresolved": len(built["unresolved"])}
    with ctx.step("gold_budget"):
        # The raid date's gold budget on the gold scoreboard, after the lists and the kits on purpose: it prices the
        # raid kit from the lists, names the supplies he holds beyond his kits, and says what the auction house
        # brought and took over the scoreboard's days.
        n10 = ctx.plan.get("next10") or {}
        gd = n10.get("gold") or {}
        plan_mod.attach_budget(n10, s.get("capital", {}) or {}, ctx.plan.get("shopping"), ctx.now,
                               spare=plan_mod.spare_supplies(ctx.plan.get("kept"), ctx.plan.get("consumables")),
                               flow=plan_mod.auction_flow(ctx.events, gd.get("since"),
                                                          s.day_boundary_hour))


def shopping_points(ctx: Context, items: set[int], days: int) -> pd.DataFrame:
    """The run's own forecast asked again for `items` only, one point a day from +1d to +`days`d: the price path of
    the shopping lists (shopping.build). The forecast step's arguments and the level model it fitted are used again
    (ctx.fc_call), so a day here is the number the main call would give for that day. The main call stays at its
    five horizons: every item by the day would cost it minutes. Empty when the forecast step did not finish."""
    call = ctx.fc_call
    if not call or not items or days < 1 or ctx.view is None or ctx.view.empty:
        return pd.DataFrame()
    _, pts = forecast_items(ctx.view, ctx.hourly, ctx.calendar, ctx.priors, ctx.now, LAUNCH, call["drift"],
                            horizons=tuple(range(1, int(days) + 1)), model=call["model"], only={int(i) for i in items},
                            fit=call["fit"], **call["kw"])
    e = getattr(ctx, "fc_edge", None)
    if pts is not None and e:
        from . import forecast_scorecard as fsc
        pts = fsc.apply_points(pts, e["card"], e["base"], e["tags_of"], ctx.now, mode=e["mode"])
    return pts if pts is not None else pd.DataFrame()


def edge_base(hourly: pd.DataFrame, now: datetime, summary: pd.DataFrame | None = None) -> dict[int, float]:
    """No change's point for every item: the median mkt of the 3 hours up to `now` (the scorer's stayed-put price,
    forecast.score_forecasts), else the forecast's own level (the 12-hour median)."""
    out: dict[int, float] = {}
    if summary is not None and not summary.empty and "level" in summary:
        out.update({int(i): float(v) for i, v in summary["level"].items() if v is not None and not pd.isna(v) and v > 0})
    if hourly is not None and not hourly.empty and {"ts", "item", "mkt"} <= set(hourly.columns):
        t = pd.Timestamp(now)
        h = hourly[(hourly["ts"] > t - pd.Timedelta(hours=3)) & (hourly["ts"] <= t) & (hourly["mkt"] > 0)]
        out.update({int(i): float(v) for i, v in h.groupby("item")["mkt"].median().items()})
    return out


def v3_rows(store, months: int = 2) -> list[dict]:
    """Every scored v3 forecast: the shadow's (learn/scores_v3, from Dec 14, 2026) and the live log's rows marked
    model v3 (once forecast.model is v3), one row per item, horizon and time made."""
    seen, out = set(), []
    live = [r for r in store.read_scores(months=months) if r.get("model") == "v3"]
    for r in live + list(store.read_monthly("learn/scores_v3", months)):
        k = (r.get("item"), r.get("label"), r.get("made"))
        if k not in seen:
            seen.add(k)
            out.append(r)
    return out


def v3_calibration(store, now: datetime, health: dict | None = None):
    """forecast_v3's calibration at `now` from every resolved v3 forecast (v3_rows); the prior's before any."""
    from . import forecast_v3
    cal = forecast_v3.fit_calibration(forecast_v3.resolved_from_scores(v3_rows(store)), now)
    if health is not None:
        health["forecast_v3"] = {"calibration_rows": int(cal.n)}
    return cal


def edge_card(store, settings, now: datetime, universe, meta: dict, model: str = "v2", ns: str = "") -> dict:
    """The scorecard of one engine from its scored log of the last WINDOW_DAYS days (forecast_scorecard.build). A
    live v3 also reads its shadow days (learn/scores_v3), so its record does not start again at the switch; the
    baselines read prices only, so every item, horizon and time made counts once (the v3 row where both exist)."""
    from . import forecast_scorecard as fsc
    rows = store.read_scores(months=2) if not ns else store.read_monthly(f"learn/scores{ns}", 2)
    if model == "v3" and not ns:
        v3 = v3_rows(store)
        have = {(r.get("item"), r.get("label"), r.get("made")) for r in v3}
        rows = v3 + [r for r in rows if (r.get("item"), r.get("label"), r.get("made")) not in have]
    df = fsc.frame_from_scores(rows, lambda i: universe.tags_for(i, meta), model=model, now=now)
    return fsc.build(df, model=model, now=now)


def edge_fallback(ctx: Context, store, model: str) -> None:
    """forecast.scorecard_fallback (on by default: true / no_edge; harms; off): the live points and summary under the
    scorecard (forecast_scorecard.apply_points / apply_summary). The card is the last learn step's
    (state/forecast_scorecard.json), built here once when there is none. Never fails the run."""
    from . import forecast_scorecard as fsc
    mode = fsc.mode_of(ctx.settings.get("forecast.scorecard_fallback", True))
    ctx.health["forecast_edge"] = {"mode": mode}
    if mode == "off" or ctx.fc_points is None or ctx.fc_points.empty:
        return
    try:
        t0 = time.perf_counter()
        card = store.read_json(fsc.STATE, None)
        if not isinstance(card, dict) or card.get("model") != model:
            card = edge_card(store, ctx.settings, ctx.now, ctx.universe, ctx.meta or {}, model=model)
        meta = ctx.meta or {}
        tags_of = (lambda i: ctx.universe.tags_for(i, meta))
        base = edge_base(ctx.hourly, ctx.now, ctx.fc_summary)
        pts = fsc.apply_points(ctx.fc_points, card, base, tags_of, ctx.now, mode=mode)
        if pts is not ctx.fc_points and pts is not None and "edge" in pts:
            ctx.fc_points_raw = ctx.fc_points
            ctx.fc_points = pts
            ctx.fc_summary = fsc.apply_summary(ctx.fc_summary, pts)
            ctx.fc_edge = {"card": card, "base": base, "tags_of": tags_of, "mode": mode}
            e = pts["edge"].value_counts().to_dict()
            ctx.health["forecast_edge"].update({"fallback_points": int(e.get("none", 0)),
                                                "moves_off_points": int(e.get("moves", 0)),
                                                "points": int(len(pts))})
        ctx.health["forecast_edge"]["seconds"] = round(time.perf_counter() - t0, 3)
    except Exception as exc:  # noqa: BLE001
        ctx.health["forecast_edge"]["error"] = f"{type(exc).__name__}: {exc}"[:300]


def learn_shopping(ctx: Context) -> None:
    """The shopping lists' score: log each open list once per market day (learn/shopping) and put what its earlier
    "wait" calls came to beside it for the page. A derived extra: never raises."""
    built = (ctx.plan or {}).get("shopping")
    if not isinstance(built, dict) or not built.get("lists"):
        return
    try:
        logged = shopping.log_rows(ctx.store, built, ctx.now)
        rows = shopping.read_log(ctx.store)
        for lst in built["lists"]:
            sc = shopping.score(rows, lst["id"])
            if sc:
                lst["score"] = sc
        ctx.health.setdefault("shopping", {})["logged"] = logged
    except Exception as exc:  # noqa: BLE001
        log.warning("shopping log: %s", type(exc).__name__)
        ctx.health.setdefault("warnings", []).append(f"shopping log: {type(exc).__name__}")


def v2_options(raw, health: dict | None = None) -> dict:
    """settings forecast.v2 as forecast_items takes it. A non-mapping, an unknown switch or a bad value (a hand edit
    configcheck has not seen) never stops the run: the defaults apply and health["forecast_v2_settings"] says why."""
    from .levelmodel import options

    try:
        if raw is not None and not isinstance(raw, dict):
            raise ValueError(f"forecast.v2 must be a mapping of switches, not {type(raw).__name__}")
        opts = dict(raw or {})
        options(opts)
        return opts
    except ValueError as exc:
        if health is not None:
            health["forecast_v2_settings"] = f"{exc}; the defaults are used"[:300]
        log.warning("forecast.v2 ignored: %s", exc)
        return {}


SHADOW_MODELS = ("legacy", "v2", "v3")     # what forecast.shadow may name (configcheck accepts these and off)


def shadow_forecast(ctx: Context, kw: dict, drift: float, model: str = "v2", fit: dict | None = None,
                    store=None, live: tuple | None = None) -> None:
    """forecast.shadow: run the engine `model` on the live forecast's inputs (`kw`: forecast_items' keyword arguments
    but the model). Its points go to ctx.fc_points_shadow, to be logged and scored only. `fit`: the live call's fit
    dict, so a v3 shadow beside a live v2 reuses v2's level model instead of fitting it again. A v3 shadow is
    calibrated on the last days of its own scored rows (`store`'s learn/scores_v3; the prior's band before any has
    resolved, or without a store). `live`: the live v2 call's (summary, points) on the same `kw`, which a v3 shadow
    takes as its v2 instead of running v2 again (forecast_items(model="v3") is v2 then forecast_v3.apply: the same
    points, about 9 s less on the live house). Never raises: a failure is recorded in ctx.health["forecast_shadow"] and the live
    forecast stands."""
    ctx.fc_shadow_model = model
    try:
        extra, info = {}, {}
        if model == "v3":
            from . import forecast_v3
            cal = None
            if store is not None:
                cal = v3_calibration(store, ctx.now)
                info["calibration_rows"] = int(cal.n)
            extra["v3_calib"] = cal
        if model == "v3" and live is not None and live[0] is not None and live[1] is not None:
            from . import forecast_v3
            _, pts = forecast_v3.apply(ctx.view, ctx.hourly, ctx.calendar, ctx.priors, ctx.now, live[0], live[1],
                                       calib=extra["v3_calib"], recurring=bool(kw.get("recurring", False)))
        else:
            if fit is not None and model in ("v2", "v3"):
                extra["fit"] = fit
            _, pts = forecast_items(ctx.view, ctx.hourly, ctx.calendar, ctx.priors, ctx.now, LAUNCH, drift,
                                    model=model, **kw, **extra)
        ctx.fc_points_shadow = pts
        ctx.health["forecast_shadow"] = {"model": model, "points": int(len(pts)) if pts is not None else 0, **info}
    except Exception as exc:  # noqa: BLE001
        ctx.fc_points_shadow = None
        ctx.health["forecast_shadow"] = {"model": model, "error": f"{type(exc).__name__}: {exc}"[:300]}


def learn_shadow(ctx: Context, store, recent: list[dict]) -> None:
    """forecast.shadow: log the shadow's points once per market day (learn/forecasts_<model>), score them like the
    live ones (learn/scores_<model>) and put the paired comparison beside the forecast scorecard (`recent`: the live
    model's scores of the last 28 days). Nothing when no shadow ran; never raises."""
    if ctx.fc_points_shadow is None:
        return
    s = ctx.settings
    model = getattr(ctx, "fc_shadow_model", None) or "v2"
    ns = f"_{model}"
    try:
        log_forecasts(store, ctx.fc_points_shadow, ctx.now, set(ctx.universe.ids()) | {b["item"] for b in ctx.best + ctx.wild},
                      market_day=s.market_day, ns=ns, model=model)
        sv = score_forecasts(store, ctx.hourly, ctx.now, ctx.daily, market_day=s.market_day, ns=ns)
        recent_sh = [r for r in store.read_monthly(f"learn/scores{ns}", 2)
                     if str(r.get("target", "")) >= (ctx.now - timedelta(days=28)).isoformat()]
        ctx.forecast_card["shadow"] = shadow_scorecard(recent, recent_sh, market_day=s.market_day, model=model)
        ctx.health.setdefault("forecast_shadow", {"model": model})["scored"] = int(len(sv))
    except Exception as exc:  # noqa: BLE001
        ctx.health.setdefault("forecast_shadow", {"model": model})["error"] = f"{type(exc).__name__}: {exc}"[:300]


def learn(ctx: Context) -> None:
    """The run's learn step: log today's forecasts, score the ones that came due, refresh the scorecard (and the
    shadow model's), archive the intraday curve and the resets. One function so the fuzz harness runs the same step."""
    s, store = ctx.settings, ctx.store
    with ctx.step("learn"):
        # the points as the engine made them: a fallen-back point is still scored as the forecast's own
        raw = ctx.fc_points_raw if ctx.fc_points_raw is not None else ctx.fc_points
        log_forecasts(store, raw, ctx.now, set(ctx.universe.ids()) | {b["item"] for b in ctx.best + ctx.wild},
                      market_day=s.market_day, model=(ctx.fc_call or {}).get("model"))
        sc = score_forecasts(store, ctx.hourly, ctx.now, ctx.daily, market_day=s.market_day)
        ctx.health["scored"] = int(len(sc))
        sst = store.read_json("state/scored_until.json", {}) or {}
        ctx.health["scoring_pending"] = len(sst.get("pending") or [])                 # waiting for an actual
        ctx.health["unscored_no_data"] = int((sst.get("unscored") or {}).get("total", 0))   # expired without one
        recent = [r for r in store.read_scores(months=2)
                  if str(r.get("target", "")) >= (ctx.now - timedelta(days=28)).isoformat()]
        ctx.forecast_card = forecast_scorecard(recent)
        try:        # per kind of good: which assumptions cost accuracy (a derived extra: never fails the run)
            from .forecast import scorecard_by_tag
            meta = ctx.meta or {}
            ctx.forecast_card["by_tag"] = scorecard_by_tag(recent, lambda i: ctx.universe.tags_for(i, meta),
                                                           market_day=s.market_day)
        except Exception as exc:  # noqa: BLE001
            ctx.health.setdefault("warnings", []).append(f"scorecard by tag: {type(exc).__name__}")
        learn_shadow(ctx, store, recent)
        learn_edge(ctx, store)
        try:        # a derived extra: never fails the run
            wrote = archive_intraday(store, ctx.hourly, ctx.now, s.primary_house, int(s.get("time.day_boundary_utc_hour", 10)))
            if wrote:
                ctx.health["intraday"] = wrote
        except Exception as exc:  # noqa: BLE001
            ctx.health.setdefault("warnings", []).append(f"intraday archive: {type(exc).__name__}")
        try:        # a derived extra: never fails the run
            n_resets = archive_resets(store, ctx.hourly, s.primary_house)
            if n_resets:
                ctx.health["resets"] = n_resets
        except Exception as exc:  # noqa: BLE001
            ctx.health.setdefault("warnings", []).append(f"reset archive: {type(exc).__name__}")
        try:        # a derived extra, rebuilt once a day: never fails the run
            from . import clock
            ctx.clock = clock.refresh(store, s, ctx.meta or {}, ctx.now)
        except Exception as exc:  # noqa: BLE001
            ctx.health.setdefault("warnings", []).append(f"market clock: {type(exc).__name__}")
        learn_shopping(ctx)


def learn_edge(ctx: Context, store) -> None:
    """The forecast scorecard, kept fresh every run from the scored logs: the live engine's (state/
    forecast_scorecard.json, which the next run's fallback reads) and the shadow's, both on the Research page
    (forecast_card["edge"], ["edge_shadow"]). A derived extra: never fails the run."""
    from . import forecast_scorecard as fsc
    try:
        t0 = time.perf_counter()
        model = str((ctx.fc_call or {}).get("model") or ctx.settings.get("forecast.model", "legacy"))
        card = edge_card(store, ctx.settings, ctx.now, ctx.universe, ctx.meta or {}, model=model)
        store.write_json(fsc.STATE, card)
        ctx.forecast_card["edge"] = dict(card, line=fsc.edge_line(card),
                                         mode=fsc.mode_of(ctx.settings.get("forecast.scorecard_fallback", True)))
        sh = getattr(ctx, "fc_shadow_model", None)
        if sh and sh != model:
            sc = edge_card(store, ctx.settings, ctx.now, ctx.universe, ctx.meta or {}, model=sh, ns=f"_{sh}")
            ctx.forecast_card["edge_shadow"] = dict(sc, line=fsc.edge_line(sc))
        ctx.health.setdefault("forecast_edge", {})["scorecard"] = {"rows": int(card.get("rows", 0)),
                                                                   "seconds": round(time.perf_counter() - t0, 3)}
    except Exception as exc:  # noqa: BLE001
        ctx.health.setdefault("warnings", []).append(f"forecast scorecard: {type(exc).__name__}")


def setup_checklist(ctx: Context) -> list[dict]:
    """What the owner still has to do for the toolkit to run on its own (shown on the dashboard)."""
    h = ctx.health
    inv_chars = (ctx.inv or {}).get("chars") or {}
    st = ctx.store.read_json("state/auctionator_files.json", {}) or {}
    return [
        {"id": "api", "done": h.get("data_source") == "api" or isinstance(h.get("collect"), dict),
         "what": "Blizzard API keys (two repository secrets)", "why": "hourly prices for every item, real sales, names for new items"},
        {"id": "discord", "done": bool(os.environ.get("DISCORD_WEBHOOK_URL")),
         "what": "Discord webhook (repository secret)", "why": "morning plan, alerts and research pings on your phone"},
        {"id": "sync", "done": bool(inv_chars),
         "what": "Mac sync token + install-agent.sh", "why": "your holdings, sales and gold flow in; the in-game plan refreshes itself"},
        {"id": "auctionator", "done": bool(st),
         "what": "Auctionator uploads from the Mac sync", "why": "your scans keep the backfill fresh (Auctionator forgets after 21 days)"},
        nixxle_step(ctx.store),
    ]


def nixxle_step(store) -> dict:
    """The Discord bot: done once it has said hello in your channel; otherwise its latest diagnosis says why not."""
    ds = store.read_json("state/discord.json", {}) or {}
    diag = next((e.split("diagnosis: ", 1)[1] for e in reversed(ds.get("errors") or []) if "diagnosis: " in e), None)
    done = bool(ds.get("greeted"))
    why = "steer from your phone: commands and \u2705/\u274c on wager cards and scout reports"
    if not done and diag:
        why = f"not working yet: {diag}"
    elif not done and not ds:
        why += " (needs the DISCORD_BOT_TOKEN, DISCORD_CHANNEL_ID and DISCORD_OWNER_ID secrets)"
    return {"id": "nixxle", "done": done, "optional": True, "what": "Nixxle, the Discord bot", "why": why}


def degraded(ctx: Context) -> list[str]:
    """Steps that failed this run: their part of the plan is missing, so every surface says so instead of 'go fish'."""
    return sorted(k for k, v in (ctx.health.get("steps") or {}).items() if not v.get("ok"))


def coach_build(ctx: Context) -> dict:
    """The coach build for his local day, made once a run and shared by the Discord coach and the Coach tab."""
    if ctx.coach is None:
        local = ctx.now.astimezone(ZoneInfo(ctx.settings.get("time.timezone", "America/Phoenix")))
        ctx.coach = coach_discord.build(ctx.store, ctx.settings, ctx.paths, local.date(), inv=ctx.inv or None,
                                        now=ctx.now)
    return ctx.coach


def build_site(ctx: Context) -> None:
    out = ctx.paths.site_out
    # the addon's data file first, in its own step: a later failure must not leave the game without it (F29)
    with ctx.step("site_addon"):
        from .research import pending_by_type
        decided = [{"uid": d.get("uid"), "target": d.get("target"), "action": d.get("action")}
                   for d in ctx.store.read_jsonl("inbox/decisions.jsonl")[-300:]]
        plan = dict(ctx.plan or {})
        plan["degraded"] = degraded(ctx)
        lua = site.addon_data(ctx.now, ctx.data_ts, ctx.view, ctx.fc_summary, plan, ctx.manual_bets, ctx.auto_bets,
                              ledger.holdings(ctx.inv), ctx.meta, ctx.health.get("data_source"),
                              wagers=ctx.wagers, scout=pending_by_type(ctx.paths.research, None), lab=ctx.lab,
                              decided=decided, vendor_check=ctx.vendor_check, clock=ctx.clock)
        (out / "addon").mkdir(parents=True, exist_ok=True)
        tmp = out / "addon" / "WowGold_Data.lua.tmp"
        tmp.write_text(lua, encoding="utf-8")
        os.replace(tmp, out / "addon" / "WowGold_Data.lua")
    with ctx.step("site"):
        site.copy_static(ctx.paths.repo / "site", out)
        d = out / "data"
        site.write_json(d / "plan.json", {**(ctx.plan or {}), "degraded": degraded(ctx)})
        try:        # a derived extra: never fails the site
            resets = site.resets_table(ctx.store.root, ctx.settings.primary_house, ctx.now, ctx.view, ctx.meta)
        except Exception as exc:  # noqa: BLE001
            ctx.health.setdefault("warnings", []).append(f"resets table: {type(exc).__name__}")
            resets = []
        site.write_json(d / "market.json", {"generated": ctx.now, "data_as_of": ctx.data_ts, "data_source": ctx.health.get("data_source"),
                                             "rows": site.compact_rows(site.market_table(ctx.view, ctx.fc_summary)),
                                             "resets": resets})
        site.write_json(d / "portfolio.json", {
            "generated": ctx.now, "portfolio": ctx.portfolio, "manual_bets": ctx.manual_bets, "auto_bets": ctx.auto_bets,
            "paper_summary": ctx.paper_summary,
            "paper": ctx.paper.sort_values("opened", ascending=False).head(150).to_dict("records") if not ctx.paper.empty else [],
            "cooldowns": ledger.cooldowns(ctx.inv, ctx.now), "professions": ledger.professions(ctx.inv),
        })
        craft = ctx.craft.head(150).to_dict("records") if not ctx.craft.empty else []
        site.write_json(d / "crafting.json", {"generated": ctx.now, "margins": craft,
                                               "cooldowns": crafting.cooldown_table(ctx.craft).to_dict("records") if not ctx.craft.empty else []})
        site.write_json(d / "lab.json", ctx.lab or {"status": "waiting"})
        # the Coach tab (coach_site.py): the same build as `wowgold coach` and the Discord coach, made once a run
        try:        # a derived extra: never fails the site
            from . import coach_site
            site.write_json(d / "coach.json", coach_site.payload(coach_build(ctx), ctx.store, ctx.meta, ctx.settings,
                                                                  generated=ctx.now))
        except Exception as exc:  # noqa: BLE001
            log.warning("coach page: %s", type(exc).__name__)
            ctx.health.setdefault("warnings", []).append(f"coach page: {type(exc).__name__}")
        site.write_json(d / "reagents.json", getattr(ctx, "reagents", None) or {"watch": [], "your_mats": [], "study": {"verdict": "no data"}})
        site.write_json(d / "calendar.json", {"events": [e.to_dict() for e in ctx.calendar.occurrences(ctx.now - timedelta(days=30), ctx.now + timedelta(days=240))],
                                               "priors": ctx.priors.raw})
        site.write_json(d / "summary.json", {
            "generated": ctx.now, "data_as_of": ctx.data_ts, "data_source": ctx.health.get("data_source"),
            "health": ctx.health, "index": ctx.index.tail(120).to_dict("records") if not ctx.index.empty else [],
            "tracked_items": int(len(ctx.view)), "unresolved_names": ctx.unresolved[:80], "meta_items": len(ctx.meta),
            "anomalies": ctx.anomalies, "version": "0.1.0", "setup": setup_checklist(ctx), "degraded": degraded(ctx),
            "coverage": ctx.health.get("coverage"),
        })
        # research: latest update + decisions tail
        from .research import latest_update, load_update
        lu = latest_update(ctx.paths.research)
        decisions = []
        dpath = ctx.paths.research / "decisions.jsonl"
        if dpath.exists():
            import json as _j
            # a torn or hand-mangled line is skipped and noted: it used to stop the site step here, before the
            # research page and every item page were written
            for line in dpath.read_text(encoding="utf-8", errors="replace").splitlines():
                if not line.strip():
                    continue
                try:
                    row = _j.loads(line)
                except ValueError:
                    ctx.health.setdefault("warnings", []).append("research/decisions.jsonl: an unreadable line was skipped")
                    continue
                if isinstance(row, dict):
                    decisions.append(row)
            decisions = decisions[-100:]
        site.write_json(d / "research.json", {"latest": (site._clean(dict(load_update(lu))) if lu else None),
                                               "latest_name": lu.name if lu else None, "decisions": decisions,
                                               "forecasts": ctx.forecast_card or {"rows": [], "verdict": "too early", "n": 0}})
        # per-item pages: curated, held, bets, anomalies, top movers
        featured = set(ctx.universe.ids()) & set(ctx.view.index)
        featured |= {p["item"] for p in ctx.portfolio.get("positions", [])} & set(ctx.view.index)
        featured |= {b["item"] for b in ctx.best + ctx.wild}
        featured |= {a["item"] for a in ctx.anomalies if a["item"]}
        # what the shopping lists link to
        featured |= {ln["item"] for lst in (ctx.plan.get("shopping") or {}).get("lists") or [] for ln in lst.get("lines") or []
                     if ln.get("item") is not None} & set(ctx.view.index)
        if not ctx.view.empty:
            featured |= set(ctx.view.sort_values("turnover_day", ascending=False).head(150).index)
            value = (ctx.view["mkt"].astype(float) * ctx.view["qty"].astype(float)).sort_values(ascending=False)
            featured |= set(value.head(500).index)  # the biggest markets by gold listed
        vt = {r["item"]: r for r in site.market_table(ctx.view, ctx.fc_summary)}
        for item in sorted(featured)[:1200]:
            site.write_json(d / "items" / f"{int(item)}.json",
                            site.item_payload(int(item), ctx.hourly, ctx.daily, ctx.fc_points, vt.get(int(item)), ctx.bw_hourly))


def coverage(ctx: Context) -> dict:
    """How complete the data is, in one line for the brief and the Status page (F06): snapshots on the primary house
    in the last 24 hours, houses that answered at the last collection, this run's errors, the data branch's size."""
    snaps = 0
    if ctx.hourly is not None and not ctx.hourly.empty:
        recent = ctx.hourly[ctx.hourly["ts"] >= pd.Timestamp(ctx.now) - pd.Timedelta(hours=24)]
        snaps = int(recent["ts"].nunique())
    rep = ctx.health.get("collect") if isinstance(ctx.health.get("collect"), dict) else ctx.health.get("collect_last") or {}
    houses = rep.get("houses") or []
    ok = sum(1 for h in houses if h.get("status") in ("ok", "unchanged", "same-snapshot"))
    mb = round(ctx.store.size_bytes() / 2**20)
    errors = len(ctx.health.get("errors") or [])
    text = (f"{snaps}/24 snapshots" + (f" · {ok}/{len(houses)} houses" if houses else "") +
            f" · {errors} error{'s' if errors != 1 else ''} · data {mb} MB")
    return {"snapshots_24h": snaps, "houses_ok": ok, "houses": len(houses), "errors": errors, "data_mb": mb, "text": text}


def storage_guard(ctx: Context) -> None:
    """No data file may approach GitHub's 100 MiB limit (one such file blocks every push after it): warn at 40 MiB,
    refuse to commit at 90 MiB (the collect workflow reads `block_commit`)."""
    from .store import FILE_BLOCK_BYTES, FILE_WARN_BYTES, TREE_WARN_BYTES

    with ctx.step("coverage"):
        ctx.health["coverage"] = coverage(ctx)
        mb = ctx.health["coverage"].get("data_mb") or 0
        if mb * 2**20 >= TREE_WARN_BYTES:
            ctx.health["tree_large_mb"] = mb
    with ctx.step("storage_guard"):
        moved = ctx.store.migrate_scores()
        if moved:
            ctx.health["migrated_scores"] = moved
        ctx.health["retention"] = ctx.store.apply_retention(
            ctx.settings.market_day(ctx.now), int(ctx.settings.get("tracking.hourly_keep_days", 30)),
            gzip_hourly=ctx.settings.gzip_hourly_houses)
        from . import contrib

        gone = contrib.prune(ctx.store, ctx.settings.market_day(ctx.now),
                             int(ctx.settings.get("tracking.hourly_keep_days", 30)))
        if gone:
            ctx.health["retention"]["contrib_files"] = gone
        # API item and recipe facts: one line per id, nothing from the API older than 30 days (once a day)
        st = ctx.store.read_json("state/compact_static.json", {}) or {}
        day = ctx.settings.market_day(ctx.now)
        if st.get("day") != day:
            from .metadata import compact_static
            try:
                ctx.health["static_compacted"] = compact_static(ctx.store, ctx.now.strftime("%Y-%m-%d"))
                ctx.store.write_json("state/compact_static.json", {"day": day})
            except Exception as exc:  # noqa: BLE001 - retried next run; never blocks the rest of storage_guard
                ctx.health.setdefault("warnings", []).append(f"static compaction: {type(exc).__name__}")
        if ctx.store.warnings:
            ctx.health["storage_warnings"] = ctx.store.warnings[-20:]
        big = ctx.store.large_files(FILE_WARN_BYTES)
        if big:
            ctx.health["large_files"] = big
            blocked = [b for b in big if b["mb"] * 2**20 >= FILE_BLOCK_BYTES]
            if blocked:
                ctx.health["block_commit"] = [b["file"] for b in blocked]
                ctx.health["errors"].append("storage: " + ", ".join(f"{b['file']} is {b['mb']} MB" for b in blocked)
                                            + " (GitHub refuses files over 100 MB): not committing until it's rotated")


def send_alerts(ctx: Context, site_url: str | None) -> None:
    with ctx.step("alerts"):
        disc = Discord(ctx.store, ctx.settings)
        if not disc.enabled:
            ctx.health["alerts"] = "discord not configured"
            return
        # only alerts worth his time reach his phone: the Quest Log's headline alerts (alerts.floor_gold or more to
        # him), never the quiet lines (an unconfirmed Classic vendor price, a 14c spike)
        day = ctx.now.strftime("%Y-%m-%d")
        n = disc.anomalies(ctx.plan.get("alerts") or [], site_url, day=day)
        if disc.sent_alerts:
            # what each alert said and was worth when it went out: his taps on it stay readable after the code moves on
            alert_feedback.record_sent(ctx.store, disc.sent_alerts, ctx.now, day,
                                       extra={"mode": ctx.plan.get("alert_mode"), "floor": ctx.plan.get("alert_floor"),
                                              "floor_held": ctx.plan.get("alert_floor_held")})
        # a sell target is about the house now, like any market alert: not on a snapshot over 90 minutes old
        fresh = ctx.data_ts is not None and (ctx.now - ctx.data_ts) <= timedelta(minutes=anomalies_mod.MAX_ALERT_DATA_MIN)
        if fresh:
            n += disc.targets_hit(ctx.plan.get("sell", []), int(ctx.plan.get("alert_floor_held") or 0))
        tz = ZoneInfo(ctx.settings.get("time.timezone", "America/Phoenix"))
        local = ctx.now.astimezone(tz)
        if local.hour >= int(ctx.settings.get("time.daily_brief_local_hour", 7)):
            if disc.daily_brief(plan_mod.discord_brief(ctx.plan, site_url), local.strftime("%Y-%m-%d")):
                n += 1
        # the coach (owner, Dec 14: "as active as it can be useful"): its daily card, and hourly callouts on a change
        try:
            n += coach_discord.send(disc, ctx.store, ctx.settings, ctx.paths, ctx.now, site_url, inv=ctx.inv or None,
                                    r=coach_build(ctx))
        except Exception as exc:   # the coach never stops the alerts or the run
            log.warning("coach discord: %s", type(exc).__name__)
            ctx.health.setdefault("warnings", []).append(f"coach discord: {type(exc).__name__}")
        # stale data is a problem only for the API collector; Auctionator data is as fresh as the owner's last scan
        # (the addon nudges for a scan at the AH instead)
        for b in ctx.health.get("large_files") or []:
            disc.health(f"Data file {b['file']} is {b['mb']} MB. GitHub warns at 50 MB and refuses any push with a file "
                        "over 100 MB: it needs rotating (ask a Claude session).", key=f"large:{b['file']}", hours=24)
        if ctx.health.get("tree_large_mb"):
            disc.health(f"The data branch's files add up to {ctx.health['tree_large_mb']} MB. GitHub asks repositories "
                        "to stay under 1 GB: the retention settings need a look (docs/RECOVERY.md, ask a Claude "
                        "session).", key="tree_large", hours=168)
        stale_h = float(ctx.settings.get("alerts.stale_hours", 4))
        if ctx.health.get("data_source") == "api" and ctx.data_ts and (ctx.now - ctx.data_ts) > timedelta(hours=stale_h):
            disc.health(f"No new auction snapshot for {(ctx.now - ctx.data_ts).total_seconds() / 3600:.0f} hours.",
                        key="stale_snapshot")
        disc.save()
        ctx.health["alerts_sent"] = n


class _budgeted:
    """Inside a step: the Blizzard time budget ran out. Not an error (the next run carries on): noted in health."""

    def __init__(self, ctx: "Context", name: str, exc_type: type):
        self.ctx, self.name, self.exc_type = ctx, name, exc_type

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        if exc_type is not None and issubclass(exc_type, self.exc_type):
            self.ctx.health.setdefault("budget", []).append(self.name)
            return True
        return False


class FatalError(Exception):
    """The run couldn't even start (a broken config file): health.json says why, nothing is deployed."""


def _fail_early(exc: Exception) -> None:
    """A config or context failure before any step ran: leave a health.json that says why (the Status page and
    Nixxle read it) and tell Discord, instead of a crash that deploys an empty dashboard (F07)."""
    from .alerts import Discord, redact

    msg = redact(f"The pipeline couldn't start: {type(exc).__name__}: {exc}")[:900]
    log.error("%s\n%s", msg, traceback.format_exc()[-3000:])
    try:
        paths = Paths()
        store = Store(paths.data, paths.cache)
        prev = store.read_json("state/health.json", {}) or {}
        store.write_json("state/health.json", {**{k: v for k, v in prev.items() if k in ("collect", "coverage")},
                                               "errors": [msg], "fatal": True, "steps": {},
                                               "finished": now_utc().isoformat()})
        disc = Discord(store, Settings({}))
        if disc.enabled:
            disc.health(msg + "\nRun `wowgold config check` (or ask a Claude session) to see what's wrong.", key="fatal", hours=3)
            disc.save()
    except Exception:  # the report itself must never hide the original error
        log.exception("could not record the failure")


def gathered_items(ctx: Context) -> set[int]:
    """Items the owner gathers himself (his synced professions at his skill and level, plus their scarce bonus
    drops): a wager to buy one of these is the wrong advice. (The call once passed its arguments out of order, raised
    every run and was swallowed, so no gathered item was ever left out.)"""
    return set(farming.gatherable_ids(ctx.settings, ctx.view, ctx.meta, ctx.inv,
                                      synced_profs=set(ledger.profession_names(ctx.inv)),
                                      cfg=farming.load_gathering(ctx.paths.config / "gathering.yaml")))


def archive_intraday(store, hourly: pd.DataFrame | None, now: datetime, house: int, day_hour: int = 10) -> str | None:
    """Once a week, the last complete ISO week's intraday profile (analytics.intraday_week) into
    learn/intraday/<house>/<YYYY>-W<ww>.csv.gz: derived data, kept for good, so hour-of-day patterns outlive the
    hourly rows (raw, 30 days). Returns the file written, or None."""
    monday = (now - timedelta(days=now.weekday())).replace(hour=0, minute=0, second=0, microsecond=0)
    start, end = monday - timedelta(days=7), monday
    iso = start.isocalendar()
    rel = f"learn/intraday/{house}/{iso[0]}-W{iso[1]:02d}.csv.gz"
    path = Path(store.root) / rel
    if path.exists() or now < end + timedelta(hours=1):
        return None
    df = intraday_week(hourly, start, end, day_hour)
    if df.empty:
        return None
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    df.to_csv(tmp, index=False, compression="gzip")
    os.replace(tmp, path)
    return rel


def load_bets(ctx) -> list[dict]:
    """The owner's purchase-linked bets, each with its real cost and the card he placed for it (the terms at the
    click: from the decision itself, or ledger/placed_terms.yaml for the first two), and what is still held."""
    store, s = ctx.store, ctx.settings
    # capital.link (arena audit P1): "window", any purchase a card named in the 72 hours before it, or "placed_only",
    # only a card he placed; capital.play_money.show_limit (P3): each purchase carries its card's limit
    per_bet = int(float(s.get("capital.play_money.max_per_bet_gold", 1.0)) * 10_000)
    limits = ledger.card_limits(store) if s.get("capital.play_money.show_limit", False) is True else None
    decisions = store.read_jsonl("ledger/wager_decisions.jsonl")
    terms = ledger.load_placed_terms(ctx.paths.ledger / "placed_terms.yaml")
    exits = ledger.load_exits(ctx.paths.ledger / "exits.yaml")
    link = ledger.link_mode(s)
    bets = ledger.load_autobets(store, ctx.events, decisions, terms, exits,
                                link=link, max_per_bet=per_bet, limits=limits)
    # placed_only (red team Dec 14c, F21): the buys the 72-hour window would have made wagers, kept to list the ones
    # he bought on a card's tip without Place (the War Chest's line; nothing counts them otherwise)
    ctx.window_bets = (ledger.load_autobets(store, ctx.events, decisions, terms, exits, link="window")
                       if link == "placed_only" else None)
    return ledger.open_auto_bets(bets, ctx.inv)


def trading_record(ctx) -> dict:
    """ledger.trading_record over every buy a card named in the 72 hours before it (the window link), each with its
    card's limit; under capital.link: placed_only the buys a placed card matches are told from the others."""
    limits = ledger.card_limits(ctx.store)
    if ctx.window_bets is not None:
        bets = ledger.open_auto_bets(ctx.window_bets, ctx.inv)
        placed = {b.get("event_key") for b in ctx.auto_bets or [] if b.get("event_key")}
    else:
        bets, placed = [dict(b) for b in ctx.auto_bets or []], None
    for b in bets:
        lim = b.get("card_limit") or b.get("card_entry") or limits.get(str(b.get("suggestion")))
        if lim:
            b["card_limit"] = int(lim)
    return ledger.trading_record(bets, placed, ctx.events, ctx.inv, ctx.view,
                                 float(ctx.settings.get("game.fees.faction_cut", 0.05)), ctx.now)


def unplaced_line(ctx) -> dict | None:
    """The War Chest's "bought on a card's tip without Place" (ledger.unplaced_tips) under capital.link: placed_only;
    None in the window mode, where those buys are wagers already."""
    if ctx.window_bets is None:
        return None
    s = ctx.settings
    pm = s.get("capital.play_money", {}) or {}
    u = ledger.unplaced_tips(ctx.window_bets, ctx.auto_bets, ctx.now, 7,
                             int(float(pm.get("max_per_bet_gold", 1.0)) * 10_000),
                             int(float(pm.get("budget_gold", 0) or 0) * 10_000) or None,
                             {int(c["item"]) for c in ctx.wagers or [] if c.get("item")})
    if u:
        u["tz"] = str(s.get("time.timezone", "America/Phoenix"))
    return u


def craft_costs(ctx, items) -> dict[int, int]:
    """{item: what one costs to make at today's reagent prices} for the craft-cost stake guard
    (capital.play_money.guards.max_entry_over_craft): the cheapest recipe whose every reagent the market prices."""
    if not ctx.recipes or ctx.book is None:
        return {}
    by_product = crafting.index_recipes(ctx.recipes)
    out = {}
    for i in {int(x) for x in items if x}:
        if i in by_product:
            made = crafting.make_cost(i, ctx.book, by_product)
            if made and made.get("cost"):
                out[i] = int(made["cost"])
    return out


def scoreboard_since(s) -> str | None:
    """The day the weekly wager scoreboard counts from (capital.play_money.scoreboard): its `since` when given, else
    the day play money reopened (the goal it waited for, `paused_until`, its `done_on`)."""
    v = s.get("capital.play_money.scoreboard", False)
    if isinstance(v, dict) and v.get("since"):
        return str(v["since"])[:10]
    if v is not True and not isinstance(v, dict):
        return None
    until = s.get("capital.play_money.paused_until")
    goal = next((g for g in s.get("capital.reserve_goals", []) or [] if g.get("id") == until), None) if until else None
    return str(goal.get("done_on"))[:10] if goal and goal.get("done_on") else None


def card_estimates(cards: list[dict] | None) -> list[dict]:
    """Today's event and scout cards as estimates {id, item, kind, target, by, p_hit}, including the ones folded
    under another card of the same item (`also`). Estimates are read by someone who holds the item, so their chance
    is the holder's (`p_reach`: the price reaches the target from today's price), not the card's "a new buy at its
    entry fills and then hits"."""
    out = []
    for c in cards or []:
        if not c.get("item"):
            continue
        rows = [c] + [dict(a, id=f"{a.get('kind')}:{c['item']}", item=c["item"]) for a in c.get("also") or []]
        for r in rows:
            if str(r.get("kind")) in ("event", "scout") and r.get("target"):
                p = r.get("p_reach") if r.get("p_reach") is not None else r.get("p_hit")
                out.append({"id": r.get("id"), "item": int(c["item"]), "kind": r.get("kind"), "target": r.get("target"),
                            "by": r.get("by"), "p_hit": p})
    return out


def tracked_needs_choosing(state: dict, day: str, stats_now: pd.DataFrame | None) -> bool:
    """Choose the day's tracked set again? On a new market day; and when the stored set was chosen without the
    inputs that pick most of it (this run's listings, the daily rows) and this run has the listings."""
    if state.get("day") != day or not state.get("items"):
        return True
    return not state.get("complete") and stats_now is not None and not stats_now.empty


def collect_trouble(report: dict, s: Settings) -> tuple[str | None, str | None]:
    """(error, warning) for a collection report. The run has an error when the primary house, or three of the houses
    the analysis reads, could not be collected. A launch house (an opened Hardcore house) in trouble is a warning
    on the Status page and never an error: an extra house must not fail the run that took the primary's snapshot."""
    bad = [h for h in report.get("houses", []) if h.get("status") in ("error", "suspect")]
    late = [h for h in bad if h.get("house") in s.launch_houses]
    bad = [h for h in bad if h not in late]
    words = lambda hs: "; ".join(   # noqa: E731
        f"{h.get('house')} {h.get('status')}: {h.get('error') or h.get('why') or ''}".strip() for h in hs)
    error = "collect: " + words(bad) if any(h.get("house") == s.primary_house for h in bad) or len(bad) >= 3 else None
    return error, ("collect, Hardcore houses: " + words(late)) if late else None


def close_finished_days(store, houses: list[int], today: str, primary: int, tracked: list[int] | None) -> dict[str, list[str]]:
    """Daily rows for every archived market day before `today` that a house has not closed yet (Store.close_days),
    whatever the house's snapshots are doing. collect_house closes a day when the house's first snapshot of the next
    day arrives; that is too late when the archive step, which goes by the clock, has already uploaded and deleted
    the file. Returns {house: [days closed]} for the health report."""
    out: dict[str, list[str]] = {}
    book = {int(i) for i in tracked or []}
    for h in houses:
        for rows in store.close_days(int(h), today, book_items=(book or None) if int(h) == int(primary) else None):
            store.put_daily(int(h), rows)            # appended; replaced when the day is there: never doubled
            out.setdefault(str(h), []).append(str(rows["day"].iloc[0]))
    return out


def archive_resets(store, hourly: pd.DataFrame | None, house: int) -> int:
    """Every buyout-and-relist seen in the loaded hourly rows, with how fast it unwound (analytics.reset_events),
    into learn/resets/<house>/<YYYY-MM>.csv: derived data, kept for good, for the study of which items get reset and
    how long resets hold (research/history/patterns.md #12). Events still in the loaded window are rewritten as their
    outcomes fill in; older ones stay as they were. Returns how many events the window holds."""
    from .analytics import RESET_EVENT_COLUMNS, reset_events

    ev = reset_events(hourly)
    if ev.empty:
        return 0
    ev = ev.assign(ts=pd.to_datetime(ev["ts"], utc=True).dt.strftime("%Y-%m-%dT%H:%MZ"))
    for month, part in ev.groupby(ev["ts"].str[:7]):
        path = Path(store.root) / "learn" / "resets" / str(house) / f"{month}.csv"
        old = pd.read_csv(path) if path.exists() else pd.DataFrame(columns=RESET_EVENT_COLUMNS)
        keys = set(zip(part["item"].astype(int), part["ts"]))
        keep = old[[(int(i), str(t)) not in keys for i, t in zip(old["item"], old["ts"])]] if len(old) else old
        merged = pd.concat([keep, part], ignore_index=True)[RESET_EVENT_COLUMNS].sort_values(["ts", "item"])
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp = path.with_name(path.name + ".tmp")
        merged.to_csv(tmp, index=False)
        os.replace(tmp, path)
    return int(len(ev))


def _api_days(daily: pd.DataFrame | None, today: str) -> int:
    """Completed market days whose rows mostly come from Blizzard's API (not the Auctionator backfill)."""
    if daily is None or daily.empty or "day" not in daily.columns or "sold_lo" not in daily.columns:
        return 0
    days = pd.to_datetime(daily["day"]).dt.strftime("%Y-%m-%d")
    keep = days < str(today)
    if not keep.any():
        return 0
    api = pd.to_numeric(daily.loc[keep, "sold_lo"], errors="coerce") >= 0     # the arena's own rule (lab/panel.py)
    share = api.groupby(days[keep]).mean()
    return int((share > 0.5).sum())


def run(force: bool = False, collect: bool = True, alerts: bool = True, site_url: str | None = None,
        collect_only: bool = False) -> Context:
    """The whole pipeline. collect_only stops after collection (the workflow commits the new snapshot before it
    analyzes, so a slow or failing analysis never costs the data: F12)."""
    try:
        ctx = load_context()
    except Exception as exc:
        _fail_early(exc)
        raise FatalError(str(exc)) from exc
    s, store = ctx.settings, ctx.store
    store.ensure_attributes()
    with ctx.step("ingest_sync"):
        rep = ledger.ingest_sync(store)
        ctx.health["ingest"] = rep
        # an upload that could not be read is kept for the next sync and the step itself succeeds: the Status page
        # still says which file and why, so a sync that keeps failing does not go unseen
        for e in rep.get("errors") or []:
            ctx.health.setdefault("warnings", []).append(f"sync upload not read: {e}")
        if rep.get("rebuilt"):
            ctx.health.setdefault("warnings", []).append("ledger/inventory.json was unreadable: rebuilt from every upload")
        if rep.get("events_skipped"):
            ctx.health.setdefault("warnings", []).append(
                f"sync: {rep['events_skipped']} log rows with an unreadable time were left out")
    with ctx.step("contrib_ingest"):   # the owner's own Goblin Scout sightings (friends' come through Nixxle)
        from . import contrib

        crep = contrib.ingest_synced(store, contrib.load_config(ctx.paths), ctx.now,
                                     int(s.get("time.day_boundary_utc_hour", 10)))
        if crep.get("files") or crep.get("errors"):
            ctx.health["contrib"] = crep
    with ctx.step("auctionator_import"):
        st = store.read_json("state/auctionator_files.json", {}) or {}
        from .store import sync_root

        sd = sync_root(store)
        files = sorted(sd.glob("*/Auctionator.lua")) if sd.exists() else []
        files += sorted(ctx.paths.cache.glob("auctionator/*.lua")) if ctx.paths.cache.exists() else []  # release-asset downloads
        for f in files:
            sha = ledger._sha(f)
            if st.get(f.name + ":" + f.parent.name) != sha:
                # one file at a time: a half-uploaded one (the game still writing it) must not keep the other
                # accounts' scans out; it is not marked done, so the next run reads it again
                try:
                    rep = auctionator.import_file(store, f)
                except Exception as exc:  # noqa: BLE001
                    log.warning("auctionator: %s/%s failed: %s", f.parent.name, f.name, exc)
                    ctx.health.setdefault("warnings", []).append(
                        f"Auctionator file {f.parent.name}/{f.name} not read: {type(exc).__name__}: {str(exc)[:160]}")
                    continue
                ctx.health["auctionator"] = rep
                if rep.get("warning"):
                    ctx.health.setdefault("warnings", []).append(f"Auctionator file {f.parent.name}: {rep['warning']}")
                st[f.name + ":" + f.parent.name] = sha
        present = {f.name + ":" + f.parent.name for f in files}
        st = {k: v for k, v in st.items() if k in present}      # retired uploads (old account aliases) are forgotten
        store.write_json("state/auctionator_files.json", st)
        ctx.inv = _inventory(store, ctx.now)
    # names the ingest just took from the addon reach this run's screens (a run without collect has no metadata step
    # to reload them, and its market page kept "item N" until the next collect)
    ctx.meta = apply_client_vendor(store.load_items_meta(), store)
    ctx.unresolved = ctx.universe.resolve(ctx.meta)
    client = BlizzardClient(region=s.region, locale=s.get("game.locale", "en_US"),
                            dynamic_ns=s.get("game.namespace_dynamic"), static_ns=s.get("game.namespace_static"))
    if collect and client.configured:
        tracked_state = store.read_json("state/tracked.json", {}) or {}
        tracked = [int(i) for i in tracked_state.get("items", [])]  # ordered: held/bets, curated, turnover, listed
        held_ids = set(ledger.holdings(ctx.inv)["item"].astype(int)) if ctx.inv.get("chars") else set()
        if not tracked:
            tracked = sorted(held_ids) + sorted(ctx.universe.ids() - held_ids)
        report = {}
        from .blizzard import BudgetExceeded

        client.budget(float(s.get("collect.time_budget_s", 360)))     # every house within ~6 minutes
        with ctx.step("collect"):
            report = run_collection(client, s, ctx.paths, tracked, force=force)
            ctx.health["collect"] = strip_private(report)
            error, warning = collect_trouble(report, s)
            if error:
                ctx.health["errors"].append(error)
            if warning:
                ctx.health.setdefault("warnings", []).append(warning)
        client.budget(float(s.get("collect.metadata_budget_s", 180)))
        with ctx.step("metadata"), _budgeted(ctx, "metadata", BudgetExceeded):
            stats = primary_stats(report, s.primary_house)
            seen = list(stats.sort_values("cost10", ascending=False).index) if stats is not None else []
            n_meta = update_item_metadata(client, store, seen, int(s.get("tracking.metadata_fetch_per_run", 600)))
            # Blizzard changes vendor prices at weekly resets: re-read them (a few hundred items per run) and log changes
            wr = s.get("time.weekly_reset", {}) or {}
            ctx.health["vendor_refresh"] = refresh_vendor_prices(client, store, ctx.now, 400, wr.get("weekday", "tuesday"),
                                                                 int(wr.get("utc_hour", 15)))
            ctx.meta = apply_client_vendor(store.load_items_meta(), store)
            ctx.unresolved = ctx.universe.resolve(ctx.meta, prefer=seen)
            if ctx.unresolved:
                res = resolve_names_via_search(client, store, ctx.unresolved)
                ctx.health["name_search"] = {"found": len(res["found"]), "missing": len(res["missing"])}
                ctx.meta = apply_client_vendor(store.load_items_meta(), store)
                ctx.unresolved = ctx.universe.resolve(ctx.meta, prefer=seen)
            ctx.health["metadata_added"] = n_meta
        with ctx.step("tracked_set"):
            day = s.market_day(ctx.now)
            stats_now = primary_stats(report, s.primary_house)
            # A set chosen without this run's listings (a run that found no new snapshot) or without daily rows
            # holds only the curated items: Nov 28's first run after 10:00 UTC chose 376 items, not ~1,300, for the
            # whole day. Such a set is chosen again by the next run that has both.
            if tracked_needs_choosing(tracked_state, day, stats_now):
                daily = store.load_daily(s.primary_house, months=2)
                bet_ids = {int(b["item"]) for b in store.read_jsonl("ledger/autobets.jsonl") if b.get("item")}
                items = compute_tracked(s, ctx.universe, stats_now, daily, held_ids | bet_ids)
                complete = stats_now is not None and not stats_now.empty and daily is not None and not daily.empty
                store.write_json("state/tracked.json", {"day": day, "items": items, "complete": complete}, indent=None)
                ctx.health["tracked"] = len(items)
        client.budget(float(s.get("collect.recipes_budget_s", 180)))
        with ctx.step("recipes"), _budgeted(ctx, "recipes", BudgetExceeded):
            st = store.read_json("state/recipes.json", {}) or {}
            last = st.get("crawled")
            if not last or ctx.now - datetime.fromisoformat(last) > timedelta(days=7):
                n = crawl_recipes(client, store, max_recipes=3000)
                store.write_json("state/recipes.json", {"crawled": ctx.now.isoformat(), "added": n})
                ctx.health["recipes_added"] = n
        with ctx.step("archive"):
            today = s.market_day(ctx.now)
            # A market day ends by the clock, not when a house's next snapshot happens to arrive. Close every
            # house's finished days into daily rows here, after this run's snapshots and BEFORE the archives are
            # uploaded and deleted; and fetch back an archive that was uploaded before its day was closed.
            # every collected house, the opened launch houses too: their days close and upload like the others'
            restored = archive.restore_unclosed(ctx.paths.cache, list(s.collected_houses), today)
            if restored:
                ctx.health["archive_restored"] = restored
            closed_now = close_finished_days(store, list(s.collected_houses), today, s.primary_house, tracked)
            if closed_now:
                ctx.health["days_closed"] = closed_now
            current = {h: today for h in s.collected_houses}
            ctx.health["archived"] = archive.upload_closed_days(ctx.paths.cache, current)
            pruned = archive.prune_old(s.market_day(ctx.now), int(s.get("tracking.archive_keep_days", 30)))
            if pruned:
                ctx.health["archive_pruned"] = len(pruned)
        client.budget(None)
    elif collect:
        ctx.health["collect"] = "skipped: BLIZZARD_CLIENT_ID/SECRET not set"
    if not isinstance(ctx.health.get("collect"), dict):
        last = store.read_json("state/collect_report.json", None)
        if isinstance(last, dict):     # analyze-only: the Status page still shows the last collection (F30)
            ctx.health["collect_last"] = last
    if collect_only:
        ctx.health["finished"] = now_utc().isoformat()
        ctx.health["started"] = ctx.now.isoformat()
        ctx.health["phase"] = "collect"
        store.write_json("state/health.json", ctx.health)
        return ctx
    analyze(ctx)
    learn(ctx)
    storage_guard(ctx)
    if alerts:
        send_alerts(ctx, site_url)
    build_site(ctx)
    ctx.health["finished"] = now_utc().isoformat()
    ctx.health["started"] = ctx.now.isoformat()
    store.write_json("state/health.json", ctx.health)
    return ctx
