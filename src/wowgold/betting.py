"""Best bets, wild bets, and paper trading.

A *bet* is a concrete suggestion: buy up to Q at <= P, exit at T by date D, because <rationale>.
Every suggestion is paper-traded (learn/paper.jsonl) whether or not you take it, so the system builds
a track record quickly and research updates can tune targets with evidence.
"""

from __future__ import annotations

import math
from datetime import datetime, timedelta, timezone

import numpy as np
import pandas as pd

from . import farming
from .money import fmt


def _size(entry: float, r: pd.Series, per_bet: float, liq_days: float) -> int:
    if entry <= 0:
        return 0
    sold = r.get("sold_day_lo")
    sold = 0.3 * float(r.get("qty_med") or r.get("qty") or 0) if sold is None or pd.isna(sold) else float(sold)
    by_budget = per_bet / entry
    by_liq = sold * liq_days if sold > 0 else 5
    d10 = r.get("d10")
    by_book = max(float(d10), 1) if d10 is not None and not pd.isna(d10) else max(float(r.get("qty") or 0) * 0.2, 1)
    return int(max(0, math.floor(min(by_budget, by_liq, by_book * 1.5))))


def _f(x) -> float | None:
    try:
        v = float(x)
    except (TypeError, ValueError):
        return None
    return None if math.isnan(v) or v <= 0 else v


def sell_anchor(r) -> float | None:
    """The price you could actually sell at now: the usual LOWEST listing, robust to one stray cheap auction.
    Median of today's lowest, the lookback's median lowest and the typical price (the cheapest 15% of units). A lone
    1s Runecloth among 5s ones leaves it at ~5s; a wall of unsold 99c Thorium Shells above 35c sales leaves it at 35c."""
    vals = [v for v in (_f(r.get("min")), _f(r.get("min_b50")), _f(r.get("mkt"))) if v is not None]
    if not vals:
        return None
    return float(np.median(vals))


def is_snipe(r, anchor: float | None, sold: float | None = None) -> bool:
    """Today's lowest is a one-off: far under the usual lowest with only a few units at that price. Bots on a busy
    house take those within minutes, so it's a bargain to grab if you're at the AH now, never a multi-day wager."""
    mn = _f(r.get("min"))
    if not mn or not anchor or mn >= 0.7 * anchor:
        return False
    d5 = _f(r.get("d5"))
    if d5 is None:
        return mn < 0.5 * anchor
    return d5 < max(5.0, 0.1 * float(sold or 0))


def bargains(view: pd.DataFrame, cut: float = 0.05, min_profit: int = 500) -> list[dict]:
    """The one-off cheap listings in the latest snapshot (see is_snipe), worth grabbing only if you're at the AH."""
    out = []
    if view is None or view.empty:
        return out
    for item, r in view.iterrows():
        a = sell_anchor(r)
        sold = r.get("sold_day_lo")
        if not is_snipe(r, a, None if sold is None or pd.isna(sold) else float(sold)):
            continue
        mn = float(r["min"])
        units = int(_f(r.get("d5")) or 1)
        each = a * UNDERCUT_RESALE * (1 - cut) - mn
        if each * units < min_profit:
            continue
        out.append({"item": int(item), "name": r.get("name") or f"item {item}", "units": units, "buy_under": int(round(mn * 1.02)),
                    "usual": int(round(a)), "profit_each": int(round(each)), "profit": int(round(each * units)),
                    "seen": str(r.get("ts")) if r.get("ts") is not None else None})
    return sorted(out, key=lambda x: -x["profit"])[:20]


UNDERCUT_RESALE = 0.97


def generate(
    view: pd.DataFrame,
    fc_summary: pd.DataFrame,
    fc_points: pd.DataFrame,
    settings,
    now: datetime,
    craft: pd.DataFrame | None = None,
    professions: set[str] | None = None,
    budget_left: float | None = None,
    event_names: dict[str, str] | None = None,
    reach: dict[str, dict] | None = None,
    known: dict[str, set[str]] | None = None,
    event_conf: dict[str, str] | None = None,
) -> tuple[list[dict], list[dict]]:
    """Returns (best_bets, wild_bets). Prices in copper. `reach`/`known` (from farming) drop crafts the owner can't
    make yet."""
    if view is None or view.empty:
        return [], []
    b = settings.get("bets", {}) or {}
    pm = settings.get("capital.play_money", {}) or {}
    cut = float(settings.get("game.fees.faction_cut", 0.05))
    per_bet = float(pm.get("max_per_bet_gold", 1.0)) * 10_000
    liq_days = float(settings.get("capital.liquidity_cap_days", 3))
    min_ret = float(b.get("min_expected_return", 0.15))
    min_sold = float(b.get("min_daily_units_sold", 5))
    day = settings.market_day(now) if hasattr(settings, "market_day") else now.strftime("%Y-%m-%d")
    fcs = fc_summary if fc_summary is not None else pd.DataFrame()
    best: list[dict] = []
    wild: list[dict] = []
    trend: list[dict] = []

    for item, r in view.iterrows():
        mn, mkt = float(r.get("min") or 0), float(r.get("mkt") or 0)
        if mn <= 0 or mkt <= 0:
            continue
        name = r.get("name") or f"item {item}"
        tags = set(r.get("tags") or [])
        dq = r.get("data_quality")
        sold = r.get("sold_day_lo")
        estimated_sales = sold is None or pd.isna(sold)
        # no sales history yet (Auctionator backfill only): assume ~30% of listed units turn over per day
        sold = 0.3 * float(r.get("qty_med") or r.get("qty") or 0) if estimated_sales else float(sold)
        conf_data = {"good": 1.0, "fair": 0.7, "backfill": 0.55}.get(dq, 0.4)
        # Entries and targets live in the same space: the LOWEST listing (what you pay, and what you must undercut to
        # sell). The forecast and the bands describe the typical price, so their targets are scaled by anchor / typical.
        anchor = sell_anchor(r) or mn
        snipe = is_snipe(r, anchor, None if estimated_sales else sold)
        low = anchor if snipe else mn          # a one-off cheap listing isn't the price the wager is about
        entry = low * 1.02  # allow paying a hair above the current lowest
        to_low = min(1.5, max(0.2, anchor / mkt))
        f = fcs.loc[item] if (not fcs.empty and item in fcs.index) else None
        # forecast medians are moves from the forecast's own level (a 12-hour median), not from today's price: after
        # a drop (Thorium Shells 99c -> 46c in four hours: level 71c) the absolute peak would book the gap as profit.
        # With forecast.model v2 too: its summary's best_median is the level moved by events, drift and the cost push
        # only (the level model's own fade of a spike or a dip is in best_reversion_part, never an opportunity here)
        fc_level = _num(f.get("level")) if f is not None else None
        fc_to_low = to_low * (mkt / fc_level if fc_level and fc_level > 0 else 1.0)
        vbuy = r.get("vendor_buy")
        if vbuy is not None and not pd.isna(vbuy) and float(vbuy) > 0:
            continue  # an NPC sells it: the vendor price caps any rise, so there is no bet

        # ---- swing: liquid item whose lowest listing sits in the bottom of its 7-day range (of lowest listings)
        b15, b50, b75 = r.get("min_b15"), r.get("min_b50"), r.get("min_b75")
        if b75 is None or pd.isna(b75):
            b15, b50, b75 = r.get("b15"), r.get("b50"), r.get("b75")    # (scan rows: one price per scan)
        qty_med = float(r.get("qty_med") or 0)
        vol = r.get("vol_daily")
        band_ok = (b15 and b75 and not pd.isna(b15) and not pd.isna(b75) and float(b15) > 0
                   and float(b75) / float(b15) <= 2.5)  # a wider band is an erratic thin market, not a range
        chg7 = r.get("chg_7d")
        falling = chg7 is not None and not pd.isna(chg7) and float(chg7) <= -0.25  # a falling knife, not a range
        if f is not None and f.get("drift_week") is not None and not pd.isna(f.get("drift_week")):
            falling = falling or float(f["drift_week"]) <= -0.06
        swing_ok = (bool(r.get("named", True)) and not tags & {"gear", "recipe"} and band_ok and not falling
                    and float(r.get("hours") or 0) >= 72
                    and qty_med >= (50 if estimated_sales else 20)
                    and (vol is None or pd.isna(vol) or float(vol) <= 0.5))
        if swing_ok and not snipe and sold >= min_sold and b50 and not pd.isna(b50) and mn <= float(b15):
            target = float(b50) if pd.isna(b75) else (float(b50) + float(b75)) / 2
            ret = target * (1 - cut) / entry - 1
            if min_ret <= ret <= 1.0:
                qty = _size(entry, r, per_bet, liq_days)
                conf = (round(min(0.55, 0.3 + 0.4 * conf_data), 2) if estimated_sales  # no sales seen yet
                        else round(min(0.9, 0.35 + 0.4 * conf_data + min(sold, 200) / 1000), 2))
                sold_txt = (f"about {sold:.0f} sold a day, estimated from listings" if estimated_sales
                            else f"about {sold:.0f} sold a day")
                best.append(_bet("swing", item, name, day, entry, qty, target, now + timedelta(days=4), ret, conf,
                                 f"Liquid ({sold_txt}) and in the bottom 15% of its 7-day range.",
                                 f"List at {fmt(target)} within a few days; sell sooner if it gets back to the 7-day median.",
                                 f"Wrong if it keeps falling below {fmt(mn * 0.85)}: supply may have shifted.", tags))

        # ---- event hold: forecast says it's worth more around an upcoming event
        if f is not None and f.get("best_median") and f.get("exp_return_best") is not None:
            best_low = float(f["best_median"]) * fc_to_low   # the forecast peak, as a lowest listing from today's
            exp_ret = best_low * (1 - cut) / entry - 1
            drivers = str(f.get("best_drivers") or f.get("drivers") or "")
            b50 = r.get("min_b50") if r.get("min_b50") is not None and not pd.isna(r.get("min_b50")) else r.get("b50")
            chasing = b50 is not None and not pd.isna(b50) and float(b50) > 0 and low > 1.5 * float(b50)
            # already 50%+ over its 7-day median: the run-up has started, and buying the spike is the worst entry
            ev_part = _num(f.get("best_event_part"))
            dr_part = _num(f.get("best_drift_part"))
            # an event bet needs the event to do most of the lifting; a rise that is mostly the slow trend is a
            # trend bet (said as such), not "driven by the Dec 9 raids"
            event_driven = ev_part is None or (ev_part >= 0.05 and ev_part >= 0.5 * (ev_part + max(dr_part or 0.0, 0.0)))
            if (exp_ret >= min_ret and not chasing and sold >= 1 and bool(r.get("named", True)) and not event_driven
                    and dr_part is not None and dr_part >= 0.1 and f.get("best_target")):
                tgt_date = datetime.fromisoformat(f["best_target"])
                why = _trend_text(tags)
                trend.append(_bet("wild-trend", item, name, day, entry, _size(entry, r, per_bet * 0.5, liq_days * 3),
                                  best_low, tgt_date, exp_ret, 0.3,
                                  f"Forecast {fmt(best_low)} by {tgt_date:%b} {tgt_date.day} on a slow trend: {why}.",
                                  "Hold; sell in pieces once it reaches the target.",
                                  "Wrong if the price is lower in four weeks than today.", tags))
            if exp_ret >= min_ret and drivers and sold >= 1 and bool(r.get("named", True)) and not chasing and event_driven:
                pts = fc_points[(fc_points["item"] == item) & (fc_points["label"] == f["best_label"])] if not fc_points.empty else pd.DataFrame()
                p90 = (float(pts["p90"].iloc[0]) if not pts.empty else float(f["best_median"]) * 1.3) * fc_to_low
                p10 = (float(pts["p10"].iloc[0]) if not pts.empty else float(f["best_median"]) * 0.8) * fc_to_low
                prior_conf = f.get("prior_conf")
                prior_conf = 0.3 if prior_conf is None or pd.isna(prior_conf) else float(prior_conf)
                conf = round(min(0.85, 0.15 + 0.25 * conf_data + 0.5 * prior_conf + (0.05 if "curated" in tags else 0)), 2)
                qty = _size(entry, r, per_bet, liq_days)
                tgt_date = datetime.fromisoformat(f["best_target"]) if f.get("best_target") else now + timedelta(days=7)
                unconfirmed = sorted({(event_names or {}).get(d.split(":")[0], d.split(":")[0]) for d in drivers.split(",")
                                      if ":" in d and (event_conf or {}).get(d.split(":")[0]) == "unconfirmed"})
                if unconfirmed:
                    conf = round(conf * 0.7, 2)  # the event itself may not happen in Forever
                bet = _bet("event", item, name, day, entry, qty, best_low, tgt_date, exp_ret, conf,
                           f"Forecast peak {fmt(best_low)} around {tgt_date:%b} {tgt_date.day}, driven by {_drivers_text(drivers, event_names)}."
                           + (f" Forever hasn't confirmed {' or '.join(unconfirmed)} yet." if unconfirmed else ""),
                           f"Sell into the run-up: start listing 1-2 days before {tgt_date:%b} {tgt_date.day}; don't hold past the peak.",
                           f"Wrong if the price hasn't moved up by {(tgt_date - timedelta(days=3)):%b} {(tgt_date - timedelta(days=3)).day}.", tags)
                bet["p10_return"] = round(p10 * (1 - cut) / entry - 1, 3)
                bet["p90_return"] = round(p90 * (1 - cut) / entry - 1, 3)
                bet["events"] = sorted({d.split(":")[0] for d in drivers.split(",") if ":" in d})
                best.append(bet)
                # high upside but low confidence -> also a wild candidate
                if bet["p90_return"] >= 1.0 and conf < 0.5:
                    w = dict(bet, kind="wild-event", id=f"wild-event:{item}:{day}")
                    w["rationale"] = "Upside case doubles or better; " + bet["rationale"]
                    wild.append(w)

        # ---- wild: scarce material far below its Black Market cap. The cap is a ceiling, not a reason to rise: on
        # Nov 27-Dec 13, under 30% of the cap rose in 50% of weeks (research/studies/2026-12-14-card-odds.md);
        # `bets.wild_cap: false` stops these cards (the owner decides)
        cap = r.get("cap")
        if b.get("wild_cap", True) and cap and not pd.isna(cap) and low < float(cap) * 0.3:
            up = float(cap) * 0.9 * (1 - cut) / entry - 1
            qty = _size(entry, r, per_bet * 0.5, liq_days * 3)
            # the target is doubling your money (reachable); the cap is the dream, said once as context
            wild.append(_bet("wild-cap", item, name, day, entry, qty, entry * 2.2, now + timedelta(days=60), up * 0.3,
                             0.2, f"At {low / float(cap):.{1 if low < 0.01 * float(cap) else 0}%} of its {fmt(cap)} Black Market cap (60% of the cap would be "
                                  f"{fmt(float(cap) * 0.6)} each).",
                             "Hold for raid tiers; sell half when it doubles and let the rest ride toward the cap.",
                             "Wrong if supply keeps growing faster than raid demand (watch the 30-day trend).", tags,
                             p90=up))

        # ---- wild: thin book you can reset (few units below a big gap)
        d10, cost10, qty_all = float(r.get("d10") or 0), float(r.get("cost10") or 0), float(r.get("qty") or 0)
        p50 = float(r.get("p50") or 0)
        if sold >= 2 and cost10 and cost10 <= per_bet * 1.5 and p50 >= mn * 1.6 and d10 <= max(5, qty_all * 0.2):
            up = p50 * 0.95 * (1 - cut) / entry - 1
            if up >= 0.4:
                wild.append(_bet("wild-reset", item, name, day, entry, int(d10), p50 * 0.95, now + timedelta(days=3), up * 0.5, 0.3,
                                 f"Only {int(d10)} units sit near the low ({fmt(cost10)} total), then the price jumps to {fmt(p50)}.",
                                 f"Buy the cheap layer and relist near {fmt(p50 * 0.95)}.",
                                 "Wrong if other sellers relist at the old low within a day.", tags, p90=up))

    # ---- craft operations
    if craft is not None and not craft.empty:
        for _, c in craft.head(40).iterrows():
            if c["profit"] <= 0 or not c.get("margin") or c["margin"] < 0.2 or c["sold_day"] < 3:
                continue
            needs = c.get("profession")
            if professions is None or needs not in professions or ((reach or {}).get(needs) or {}).get("skill") is None:
                continue  # a craft you can't make isn't a bet (and until the addon has synced your skills, none is)
            if not farming.can_craft({"profession": needs, "skill": c.get("skill"), "name": c.get("recipe"),
                                      "crafted_name": c.get("product_name")}, reach, known):
                continue  # not at that skill yet, or the recipe isn't learned
            item = int(c["product"])
            skill = c.get("skill")
            skill_txt = f" Needs {needs} {int(skill)}." if skill is not None and not pd.isna(skill) else ""
            cd_h = c.get("cooldown_h")
            cd = (f" Cooldown craft: one every {cd_h / 24:.1f} days." if cd_h and cd_h >= 24 else "") if c.get("cooldown") else ""
            craft_qty = 1 if float(c["cost"]) <= per_bet else 0  # play-money rule: at most 1g of mats per bet
            best.append(_bet("craft", item, c["product_name"] or c["recipe"], day, float(c["cost"]), craft_qty, float(c["sell"]),
                             now + timedelta(days=2), float(c["margin"]), 0.5,
                             f"{c['recipe']} costs {fmt(c['cost'])} in mats and sells for {fmt(c['sell'])} (~{c['sold_day']:.0f}/day)."
                             + skill_txt + cd,
                             "Craft in batches no bigger than one day of sales.", "Wrong if the mats spike.", set(), ))

    def _diversify(ranked: list[dict], n: int, quotas: dict) -> list[dict]:
        """Each bet type the owner chose gets its seats first (event holds would otherwise lose every tie to
        short swing trades), then the rest go by score."""
        picked, used = [], {}
        for x in ranked:
            k = x["kind"]
            if used.get(k, 0) < int(quotas.get(k, 0)) and len(picked) < n:
                picked.append(x)
                used[k] = used.get(k, 0) + 1
        for x in ranked:
            if len(picked) >= n:
                break
            if x not in picked:
                picked.append(x)
        return sorted(picked, key=lambda x: -x["score"])

    def score(x: dict) -> float:
        horizon = max(1.0, (datetime.fromisoformat(x["target_date"]) - now).total_seconds() / 86400)
        liq = 1.0 if x.get("qty", 0) > 0 else 0.3  # can't be bought with play money at current size
        return x["expected_return"] * x["confidence"] * liq / horizon ** 0.3

    for x in best:
        x["score"] = round(score(x), 4)
    for x in wild + trend:
        afford = 1.0 if x.get("qty", 0) > 0 else 0.3
        x["score"] = round(float(x.get("p90_return") or x["expected_return"]) * (1 - x["confidence"]) ** 0.2 * afford, 4)

    best = _diversify(_dedupe(sorted(best, key=lambda x: -x["score"])), int(b.get("best_bets_count", 10)),
                      b.get("kind_quotas") or {"event": 4, "swing": 3, "craft": 2})
    wild += _dedupe(sorted(trend, key=lambda x: -x["score"]))[: int(b.get("trend_bets_count", 2))]  # one thesis, few seats
    in_best = {x["item"] for x in best}
    wild = [x for x in wild if not (x["kind"] == "wild-event" and x["item"] in in_best)]  # same bet, listed once
    wild = _dedupe(sorted(wild, key=lambda x: -x["score"]))[: int(b.get("wild_bets_count", 8))]
    if budget_left is not None:
        _fit_budget(best, budget_left * (1 - float(pm.get("max_wild_fraction", 0.25))))
        _fit_budget(wild, budget_left * float(pm.get("max_wild_fraction", 0.25)))
    return best, wild


def _fit_budget(bets: list[dict], budget: float) -> None:
    left = budget
    for x in bets:
        unit = x["entry_max"]
        q = min(x.get("qty", 0), int(left // unit) if unit > 0 else 0)
        x["qty_in_budget"] = int(max(0, q))
        x["cost_in_budget"] = int(x["qty_in_budget"] * unit)
        left -= x["cost_in_budget"]


def _dedupe(bets: list[dict]) -> list[dict]:
    seen, out = set(), []
    for x in bets:
        if x["item"] in seen:
            continue
        seen.add(x["item"])
        out.append(x)
    return out


TAG_WORDS = {
    "resist_fire": "fire resistance", "resist_frost": "frost resistance", "resist_nature": "nature resistance",
    "resist_shadow": "shadow resistance", "resist_arcane": "arcane resistance", "raid_consumable": "raid consumables",
    "raid_melee": "melee raid buffs", "raid_caster": "caster raid buffs", "raid_healer": "healer raid buffs",
    "raid_tank": "tank raid buffs", "raid_hunter": "hunter raid buffs", "hyjal_raid": "Hyjal-only flasks",
    "enchanting_mat": "enchanting demand", "endgame_crafting": "endgame crafting", "pre_raid_bis": "pre-raid gearing",
    "holiday_winter_veil": "holiday cooking", "dmf_turnin": "Darkmoon turn-ins", "dmf_drop": "Darkmoon hand-ins",
    "pvp_consumable": "PvP demand",
    "bot_heavy": "bot bans", "profession_leveling": "profession leveling", "leveling": "leveling demand",
}


def _num(v) -> float | None:
    try:
        v = float(v)
    except (TypeError, ValueError):
        return None
    return None if math.isnan(v) else v


TREND_TEXT = {  # lifecycle drifts in config/priors.yaml, in words
    "lowlevel_mat": "low-level materials climb for months after launch as gatherers move on (research #04)",
    "scarce_material": "scarce raid materials climb with each raid tier after the first two months (research #06)",
    "collectible": "collectibles creep up as supply dries up",
}


def _trend_text(tags: set[str]) -> str:
    for t, txt in TREND_TEXT.items():
        if t in tags:
            return txt
    return "the item's price trend since launch"


def _drivers_text(drivers: str, names: dict[str, str] | None = None) -> str:
    parts = []
    for d in drivers.split(","):
        if ":" in d:
            ev, tag = d.split(":", 1)
            ev_name = (names or {}).get(ev, ev)
            parts.append(f"{ev_name} ({TAG_WORDS.get(tag, tag.replace('_', ' '))})")
    return " and ".join(parts[:2]) or "the calendar"


def _bet(kind, item, name, day, entry, qty, target, target_date, exp_ret, conf, rationale, exit_plan, invalidation, tags, p90=None) -> dict:
    return {
        "id": f"{kind}:{int(item)}:{day}",
        "kind": kind,
        "item": int(item),
        "name": name,
        "entry_max": int(round(entry)),
        "qty": int(qty),
        "cost": int(round(entry * qty)),
        "target": int(round(target)),
        "target_date": target_date.astimezone(timezone.utc).isoformat() if target_date.tzinfo else target_date.replace(tzinfo=timezone.utc).isoformat(),
        "expected_return": round(float(exp_ret), 3),
        "p90_return": round(float(p90), 3) if p90 is not None else None,
        "confidence": float(conf),
        "rationale": rationale,
        "exit_plan": exit_plan,
        "invalidation": invalidation,
        "tags": sorted(tags) if tags else [],
    }


# ------------------------------------------------------------------- paper trading
PAPER_MONTHS = 6     # monthly files a run reads: paper trades, their settled results and the chances their cards showed.
                     # A trade stays in the record until 60 days after its date and a card runs at most 90 days
                     # (wagers.MAX_HORIZON), so its rows are needed for up to five months after the month it opened in.
RELOG_TARGET = 0.25  # a repeated suggestion is a new claim when its target is more than 25% above or below the target
                     # of every paper trade still running on its idea


def stamps(col: pd.Series) -> pd.Series:
    """A column of ISO times as UTC timestamps, NaT where one can't be read. The paper log mixes times with and
    without fractions of a second (an event's date is a round hour, a swing's is its run's clock): pandas refuses
    such a column unless told the format is ISO."""
    return pd.to_datetime(col, format="ISO8601", utc=True, errors="coerce")


def _active_ideas(store, now: datetime) -> dict[tuple[str, int], list[float]]:
    """(kind, item) -> the targets of its paper trades still running: a suggestion repeated every day is one idea,
    not seven. A target that can't be read is kept as 0 (the trade still runs; no new target can be compared with it)."""
    pdir = store.root / "learn" / "paper"
    out: dict[tuple[str, int], list[float]] = {}
    if not pdir.exists():
        return out
    for f in sorted(pdir.glob("*.jsonl"))[-PAPER_MONTHS:]:
        for r in store.read_jsonl(f.relative_to(store.root).as_posix()):
            try:
                if pd.Timestamp(r["target_date"]) > pd.Timestamp(now):
                    out.setdefault((str(r.get("kind")), int(r["item"])), []).append(_f(r.get("target")) or 0.0)
            except (KeyError, ValueError, TypeError):
                continue
    return out


def _new_terms(target, running: list[float]) -> bool:
    """The suggestion's target is more than RELOG_TARGET above or below the target of every trade still running on
    its idea: a changed claim, not a repeat. A target that can't be read, on either side, never makes one."""
    t = _f(target)
    return t is not None and all(r > 0 and abs(t - r) > RELOG_TARGET * r for r in running)


def paper_log(store, bets: list[dict], now: datetime, day: str | None = None, shown: set[str] | None = None) -> int:
    """Record each suggestion as a paper trade, once: while an earlier paper trade on the same idea (kind + item) is
    still running, a repeat of the suggestion isn't logged again (repeats would count one idea several times).

    Unless its terms changed: a repeat whose target is more than 25% above or below the target of every trade still
    running on the idea is a new claim, logged under its own day's id beside the old one, so that it gets graded too.
    (The Black Market cap trades of Nov 28 aimed at 3g to 30g in 60 days. The cards have since aimed at 2.2 times
    the price, lately at 97 to 100%, and the old trades kept every one of those claims off the record.)
    `shown`: the ids whose card was already shown earlier today (its chance is on the odds log, perhaps for other
    terms). A changed claim waits for its next day's id, so the chance it is graded against is its own card's."""
    day = day or now.strftime("%Y-%m-%d")
    state = store.read_json("state/paper_logged.json", {}) or {}
    if state.get("day") != day:
        state = {"day": day, "ids": []}
    known = set(state["ids"])
    active = _active_ideas(store, now)
    shown = shown or set()
    rows = []
    for x in bets:
        if x["id"] in known or x["entry_max"] <= 0:
            continue
        idea = (str(x["kind"]), int(x["item"]))
        if idea in active and (x["id"] in shown or not _new_terms(x.get("target"), active[idea])):
            continue
        rows.append({"id": x["id"], "kind": x["kind"], "item": x["item"], "name": x["name"], "opened": now.isoformat(),
                     "entry": x["entry_max"], "qty": max(1, x.get("qty", 1)), "target": x["target"],
                     "target_date": x["target_date"], "expected_return": x["expected_return"], "confidence": x["confidence"]})
        known.add(x["id"])
        active.setdefault(idea, []).append(_f(x.get("target")) or 0.0)
    n = store.append_jsonl(f"learn/paper/{now.strftime('%Y-%m')}.jsonl", rows) if rows else 0
    state["ids"] = sorted(known)
    store.write_json("state/paper_logged.json", state)
    return n


PAPER_RULES = 2    # how a paper trade is filled and judged (docs/MODEL.md, "The paper record"). Results settled under the
                   # first rules (before Nov 29, 2026) carry no `rules` field: they stay as scored and are set aside.
FILL_BAND = 0.10   # a buy takes only what was listed within 10% of the lowest listing (the hourly rows' d10 / cost10)


def book_fill(qty, entry: float, low: float, d10, cost10) -> tuple[int, float, bool]:
    """(units, cost per unit, depth known) for a limit buy of `qty` at `entry` while the lowest listing is `low`.

    Only units listed within 10% of the lowest listing AND at or under the limit can be bought, at their average
    price. The hourly record keeps that layer's size (d10) and what all of it costs (cost10); inside it, prices are
    taken to rise evenly, so a limit just over the lowest listing reaches only the bottom of the layer. Without depth
    (Auctionator-scan days, old rows) the whole size fills at the lowest listing: the old rule, flagged by the False."""
    qty = max(1, int(qty or 1))
    try:
        d, c = float(d10), float(cost10)
    except (TypeError, ValueError):
        d, c = float("nan"), float("nan")
    if not (d > 0 and c > 0 and low > 0):
        return qty, min(entry, low), False
    spread = max(c / d, low) - low                       # the layer's average price over the lowest listing
    room = d if spread <= 1e-9 else d * min(1.0, (entry - low) / (2 * spread))
    units = int(max(1, min(qty, math.floor(room))))
    return units, min(entry, low + spread * min(1.0, units / d)), True


def paper_evaluate(store, view: pd.DataFrame, now: datetime, hourly: pd.DataFrame | None = None, cut: float = 0.05,
                   days_back: int = 60, daily: pd.DataFrame | None = None, craftable: set[int] | None = None,
                   freeze: bool = True) -> pd.DataFrame:
    """Mark every paper trade the way a real order would have gone (rules 2, from Nov 29, 2026):

    * filled: only once the lowest listing was at or under the entry after the suggestion (a craft's entry is its
      mats, bought at their cost), and only as many units as were listed within 10% of that lowest listing and under
      the limit (`filled_qty`), at their average price (`book_fill`). Until then it's "waiting"; past its date
      without a fill it's "unfilled" (our entry was never on offer), and an unfilled trade counts for nothing.
    * touched: after the fill, the lowest listing stood at or above the target at the start and the end of an hour in
      which units sold (estimated from consecutive snapshots): the PRICE got there. This is what a card's chance
      claims, and what the odds check grades.
    * hit: the units that sold in such hours cover what the trade bought. A listing at the target is the cheapest on
      the house then, so those sales would have been ours first. One unit sold at the target is not 377 sold there.
    * expired: past its date. What sold at the target counts at the target; the rest closes at 97% of the lowest
      listing around the date (what undercutting it would fetch), after the cut.
    * void: a craft you couldn't have made (`craftable`: the products your synced skills and recipes allow).
    Every row also says whether its date has passed (`matured`, worked out at every read, for frozen results too).
    A hit is known the hour it happens and a miss only at the date, so the record and the odds check count a result
    on its date and not before (`paper_summary`, `wagers.odds_check`): counted as they settle, a group of trades
    younger than its dates shows only its winners. A trade stays in the record until `days_back` days after its date.
    The hourly history is read fresh each run (stateless, nothing volatile committed), so every trade not yet
    settled is judged by these rules for its whole life; settled results are frozen as they were scored. Without
    hourly data (Auctionator-scan days) the day's lowest and average stand in, with no depth and no sales check
    (`weak`).
    """
    pdir = store.root / "learn" / "paper"
    if not pdir.exists():
        return pd.DataFrame()
    rows = []
    for f in sorted(pdir.glob("*.jsonl"))[-PAPER_MONTHS:]:
        rows.extend(store.read_jsonl(f.relative_to(store.root).as_posix()))
    if not rows:
        return pd.DataFrame()
    # results already settled are frozen (learn/paper_closed/): a trade that expired last week keeps last week's result.
    # As many months as of the trades themselves: a hit frozen in the month a trade opened is read as long as the trade
    # is (read without it, the trade would be judged again on the hours still loaded, and a hit could turn into a miss)
    closed: dict[str, dict] = {}
    cdir = store.root / "learn" / "paper_closed"
    if cdir.exists():
        for f in sorted(cdir.glob("*.jsonl"))[-PAPER_MONTHS:]:
            for c in store.read_jsonl(f.relative_to(store.root).as_posix()):
                closed[str(c.get("id"))] = c
    df = pd.DataFrame(rows)
    if "opened" not in df:
        return pd.DataFrame()
    now_ts = pd.Timestamp(now)
    # a trade stays in the record until `days_back` days after its date (after its opening when the date can't be
    # read). Counted from the opening, a 60-day card left the record at the moment its result would have counted.
    began = stamps(df["opened"])
    ends = stamps(df["target_date"]) if "target_date" in df else began
    df = df[began.notna() & (ends.where(ends > began, began) >= now_ts - pd.Timedelta(days=days_back))]
    h = hourly if hourly is not None else pd.DataFrame(columns=["item", "ts", "mkt", "min"])
    by_item = {int(k): g.sort_values("ts") for k, g in h.groupby("item")} if not h.empty else {}
    d_by_item = {}
    if daily is not None and not daily.empty:
        d_by_item = {int(k): g.sort_values("day") for k, g in daily.groupby("item")}
    out, settle = [], []
    for r in df.to_dict("records"):
        if str(r.get("id")) in closed:
            c = closed[str(r["id"])]
            out.append({**r, **{k: c.get(k) for k in ("status", "filled", "mark", "return", "exit", "weak", "cost_unit",
                                                      "rules", "filled_qty", "sold_at_target", "sure_at_target", "touched")}})
            continue
        item = int(r["item"])
        entry, target = float(r["entry"]), float(r["target"])
        mkt = float(view["mkt"].get(item, float("nan"))) if not view.empty and item in view.index else float("nan")
        low = (float(view["min"].get(item, float("nan"))) if not view.empty and "min" in view and item in view.index
               else float("nan"))
        opened = pd.Timestamp(r["opened"])
        try:
            due = pd.Timestamp(r.get("target_date"))
        except (ValueError, TypeError):
            due = pd.NaT
        if pd.isna(due):
            continue                     # a trade whose date can't be read can't be judged (none is written so)
        opened, due = (t if t.tzinfo else t.tz_localize("UTC") for t in (opened, due))
        closes = min(now_ts, due)
        g = by_item.get(item)
        # only snapshots after the suggestion: you could act on it only once you'd seen it
        sub = g[(g["ts"] > opened) & (g["ts"] <= closes)] if g is not None else None
        dg = d_by_item.get(item)
        fill_at, status, exit_px = None, "open", None
        if r.get("kind") == "craft" and craftable is not None and item not in craftable:
            out.append({**r, "status": "void", "mark": None if math.isnan(mkt) else round(mkt), "return": None})
            continue
        # a buy pays the listing it takes, not its limit: the cost is the lowest listing at the fill, at most the entry
        # (event:15414 was booked -61% at its 92s 51c limit while the listing it would have bought was 61s 49c)
        cost = entry
        size = max(1, int(_f(r.get("qty")) or 1))
        units = size                                         # what the buy actually got (book_fill)
        if r.get("kind") == "craft":
            fill_at = opened
        elif sub is not None and not sub.empty:
            f = sub[sub["min"] <= entry]
            fill_at = f["ts"].iloc[0] if not f.empty else None
            if fill_at is not None and float(f["min"].iloc[0]) > 0:
                first = f.iloc[0]
                units, cost, _ = book_fill(size, entry, float(first["min"]), first.get("d10"), first.get("cost10"))
        elif dg is not None:
            # only days that start after the suggestion: the opening day's lowest may have been listed (and bought)
            # hours before it was made (Auctionator days start at 00:00 UTC, market days at 10:00 UTC)
            dd = dg[(dg["day"].astype(str) > opened.strftime("%Y-%m-%d")) & (dg["day"].astype(str) <= closes.strftime("%Y-%m-%d"))]
            lows = pd.to_numeric(dd["min_low" if "min_low" in dd else "mkt_avg"], errors="coerce")
            f = dd[lows <= entry]
            fill_at = pd.Timestamp(str(f["day"].iloc[0]), tz="UTC") if not f.empty else None
            if fill_at is not None and float(lows[f.index[0]]) > 0:
                cost = min(entry, float(lows[f.index[0]]))
        if fill_at is None:
            status = "unfilled" if now_ts >= due else "waiting"
            row = {**r, "status": status, "mark": None if math.isnan(mkt) else round(mkt), "return": None,
                   "rules": PAPER_RULES}
            out.append(row)
            if status == "unfilled" and now_ts >= due + pd.Timedelta(hours=6):
                settle.append(row)
            continue
        hit, weak, touched, sold_t, sure_t = False, False, False, 0, 0
        if sub is not None and not sub.empty:
            after = sub[sub["ts"] > fill_at]
            if not after.empty:
                prev_min = sub["min"].shift(1).reindex(after.index)   # units sold in an hour were listed at its start
                at_target = (prev_min >= target) & (after["min"] >= target)
                if "sold_lo" in after:
                    sold = pd.to_numeric(after["sold_lo"], errors="coerce").fillna(0)
                    touched = bool((at_target & (sold >= 1)).any())
                    sold_t = int(sold[at_target].sum())          # all of it sold at the target or above
                    hit = touched and sold_t >= units
                    if "sold_sure" in after:                     # the part of those sales no cancel can explain
                        sure_t = int(pd.to_numeric(after["sold_sure"], errors="coerce").fillna(0).clip(lower=0)[at_target].sum())
                else:                                            # rows without a sales estimate: the price is all
                    touched = hit = bool(at_target.any())        # that can be checked (a weaker grade)
                    weak, sold_t = True, (units if hit else 0)
        elif dg is not None:
            # no hourly rows: the day's typical lowest (or the day's lowest) must reach the target; a weaker grade
            dd = dg[(dg["day"].astype(str) > fill_at.strftime("%Y-%m-%d")) & (dg["day"].astype(str) <= closes.strftime("%Y-%m-%d"))]
            col = "min_med" if "min_med" in dd else ("min_low" if "min_low" in dd else "mkt_avg")
            hit, weak = bool((pd.to_numeric(dd[col], errors="coerce") >= target).any()), True
            touched, sold_t = hit, (units if hit else 0)
        part = min(1.0, sold_t / units) if units else 0.0        # the share of the size that sold at the target
        last_low = low if not math.isnan(low) else mkt
        if hit:
            status, exit_px = "hit", target
        elif now_ts >= due:
            # expired: closed at the lowest listing around its date (not today's), 97% of it after the cut
            at_due = None
            if g is not None:
                near = g[(g["ts"] >= due - pd.Timedelta(hours=3)) & (g["ts"] <= due + pd.Timedelta(hours=3))]
                if not near.empty:
                    at_due = float(near["min"].median())
            if at_due is None and dg is not None:
                dd = dg[dg["day"].astype(str) == due.strftime("%Y-%m-%d")]
                col = "min_med" if "min_med" in dd else ("min_low" if "min_low" in dd else "mkt_avg")
                vals = pd.to_numeric(dd[col], errors="coerce").dropna() if not dd.empty else pd.Series(dtype=float)
                at_due = float(vals.iloc[0]) if len(vals) else None
            if at_due is None and not math.isnan(last_low):
                at_due = last_low
            # what sold at the target counts at the target; the rest goes at 97% of the lowest listing around the date
            status, exit_px = "expired", (None if at_due is None else part * target + (1 - part) * at_due * 0.97)
        ret = None
        if exit_px:
            ret = exit_px * (1 - cut) / cost - 1
        elif not math.isnan(last_low):
            ret = (part * target + (1 - part) * last_low * 0.97) * (1 - cut) / cost - 1
        row = {**r, "status": status, "filled": pd.Timestamp(fill_at).isoformat(), "weak": weak,
               "mark": None if math.isnan(mkt) else round(mkt), "return": None if ret is None else round(ret, 4),
               "exit": None if exit_px is None else round(exit_px), "cost_unit": round(cost),
               "rules": PAPER_RULES, "filled_qty": int(units), "sold_at_target": int(min(sold_t, units)),
               "sure_at_target": int(min(sure_t, units)), "touched": bool(touched)}
        out.append(row)
        if status == "hit" or (status == "expired" and now_ts >= due + pd.Timedelta(hours=6)):
            settle.append(row)
    if settle and freeze:
        month = pd.Timestamp(now).strftime("%Y-%m")
        store.append_jsonl(f"learn/paper_closed/{month}.jsonl",
                           [{k: x.get(k) for k in ("id", "kind", "item", "status", "filled", "mark", "return", "exit", "weak",
                                                   "cost_unit")}
                            | {k: x[k] for k in ("rules", "filled_qty", "sold_at_target", "sure_at_target", "touched")
                               if x.get(k) is not None}
                            | {"settled": pd.Timestamp(now).isoformat()} for x in settle])
    for row in out:
        row["matured"] = _date_passed(row.get("target_date"), row.get("status"), now_ts)
    return pd.DataFrame(out)


def _date_passed(target_date, status, now_ts: pd.Timestamp) -> bool:
    """Has a paper trade's date passed? Without a date that can be read, only a status that needs the date to have
    passed says so: expired, or never filled."""
    try:
        due = pd.Timestamp(target_date)
    except (ValueError, TypeError):
        due = pd.NaT
    if pd.isna(due):
        return status in ("expired", "unfilled")
    if due.tzinfo is None:
        due = due.tz_localize("UTC")
    return bool((now_ts if now_ts.tzinfo else now_ts.tz_localize("UTC")) >= due)


def matured(paper: pd.DataFrame) -> pd.Series:
    """Per paper trade, True when its date has passed: `paper_evaluate`'s mark. A frame without the mark (or a row
    where it is missing) falls back on the status, as a row without a readable date does: expired or never filled."""
    proven = paper["status"].isin(["expired", "unfilled"])
    if "matured" not in paper:
        return proven
    mark = paper["matured"]
    return mark.where(mark.notna(), proven).astype(bool)


RETURN_CAP = 2.0   # a closed trade counts at most +200% in the averages: one absurd print can't buy a source trust


def paper_summary(paper: pd.DataFrame) -> dict:
    """Hit rates and returns per kind, over trades that actually filled and whose date has passed (`matured`).
    Averages cap each trade at +200%; the median is shown beside them.

    A result counts on the trade's date, not when it settles. A hit settles the hour it happens, a miss only at the
    date, so counting results as they settle shows a group of trades by its winners until the dates pass. Dec 6,
    2026: 34 event cards read "closed, 100% hit, +64%" and not one had reached its date; the swing cards read 66% hit
    where those at their date had 53%. These numbers set a source's stake (`wagers.source_weight`), a card's trust
    and the research finding that moves the swing target. Hits before the date are `early_hits`: they count on
    their date. `count`, `filled`, `unfilled`, `waiting` and `void` are of every trade, as before."""
    if paper is None or paper.empty:
        return {"count": 0}

    def old_rules(g: pd.DataFrame) -> pd.Series:
        """Settled before the fill and hit rules changed (no `rules` stamp): a touch of the target counted as selling
        the whole size there, and the whole size was bought at the single lowest listing."""
        stamp = pd.to_numeric(g["rules"], errors="coerce").fillna(0) if "rules" in g else pd.Series(0, index=g.index)
        return g["status"].isin(["hit", "expired"]) & (stamp < PAPER_RULES)

    def stats(g: pd.DataFrame) -> dict:
        tracked, aside = int(len(g)), g[old_rules(g)]
        g = g[~old_rules(g)]
        done = matured(g)
        c = g[g["status"].isin(["hit", "expired"]) & done]      # the record: filled, and at its date
        early = g[(g["status"] == "hit") & ~done]               # hit before the date: counts on its date
        o = g[g["status"] == "open"]
        rc = c["return"].dropna().clip(upper=RETURN_CAP)
        ro = o["return"].dropna().clip(upper=RETURN_CAP)
        votes = pd.Series(dtype=float)
        if len(c) and "opened" in c:
            vv = c.assign(_r=c["return"].clip(upper=RETURN_CAP),
                          _w=pd.to_datetime(c["opened"].astype(str).str[:10], errors="coerce").dt.strftime("%G-%V"))
            votes = vv.dropna(subset=["_r"]).groupby(["kind", "item", "_w"])["_r"].mean()
        return {
            "count": tracked,
            "old_rules": int(len(aside)),
            "votes": int(len(votes)),
            "vote_mean": round(float(votes.mean()), 4) if len(votes) else None,
            "vote_sd": round(float(votes.std(ddof=1)), 4) if len(votes) > 1 else None,
            "filled": int(g["status"].isin(["hit", "expired", "open"]).sum()),
            "unfilled": int((g["status"] == "unfilled").sum()),
            "waiting": int((g["status"] == "waiting").sum()),
            "void": int((g["status"] == "void").sum()),
            "early_hits": int(len(early)),
            "closed": int(len(c)),
            "hit_rate": round(float((c["status"] == "hit").mean()), 3) if len(c) else None,
            "avg_return_closed": round(float(rc.mean()), 4) if len(rc) else None,
            "median_return_closed": round(float(c["return"].dropna().median()), 4) if len(rc) else None,
            "avg_return_open_mark": round(float(ro.mean()), 4) if len(ro) else None,
        }

    out = stats(paper)
    out["by_kind"] = {k: stats(g) for k, g in paper.groupby("kind")}
    aside = paper[old_rules(paper)]
    if len(aside):
        ra = aside["return"].dropna().clip(upper=RETURN_CAP)
        out["set_aside"] = {"closed": int(len(aside)), "hits": int((aside["status"] == "hit").sum()),
                            "avg_return": round(float(ra.mean()), 4) if len(ra) else None}
    # of the trades whose price got to the target, how many sold their whole size there (the gap the old rules hid).
    # Over every trade, at its date or not: this describes what a touch was worth, it is not a rate of claims that
    # came true and nothing is decided from it (a trade still running can only add to both numbers).
    if "touched" in paper:
        t = paper[paper["touched"].fillna(False).astype(bool) & ~old_rules(paper)]
        if len(t):
            out["touched"] = {"n": int(len(t)), "sold_size": int((t["status"] == "hit").sum())}
            if "sure_at_target" in t and "filled_qty" in t:   # hits that stand on certain sales alone
                hits = t[t["status"] == "hit"]
                out["touched"]["sure"] = int((pd.to_numeric(hits["sure_at_target"], errors="coerce").fillna(0)
                                              >= pd.to_numeric(hits["filled_qty"], errors="coerce").fillna(1)).sum())
    return out
