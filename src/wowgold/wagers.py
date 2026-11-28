"""Wager cards: for every suggested bet, the chance it hits, the gold it makes, the gold a bad week costs, and what
it's worth on average, from 2,000 simulated weeks of prices that follow the forecast.

The simulation (per card, seeded by its id so the numbers don't jitter between runs):
  * the price's median path runs through the forecast's medians (+1d, +3d, +7d and event peaks)
  * around it, a random walk (the part of the spread that grows with time) plus one uncertainty about the level the
    price settles at (the part that doesn't), both read off the forecast's 10%-90% ranges, and a small daily wobble
  * exits: the target (sold at the target, minus the 5% cut); an optional stop; at the wager's date the rest is sold
    at 97% of the price after the cut, never under the merchant floor (a vendor always pays its price)

Stakes come from the War Chest (play money), sized by each wager's edge and by its source's record on the training
dummy (paper trades): sources that keep hitting get bigger stakes, new or losing ones get small tryouts. Mount first
still holds (the War Chest is play money only) and so do the play-money caps.
"""

from __future__ import annotations

import hashlib
import math
from datetime import datetime, timedelta, timezone

import numpy as np
import pandas as pd

from .money import fmt

N_PATHS = 2000
MIN_EDGE = 0.05      # a wager gets a stake only if it's expected to make at least 5% of what it costs
MAX_HORIZON = 90     # days simulated at most
CUT = 0.05
UNDERCUT = 0.97
Z90 = 1.2816


def _seed(key: str) -> int:
    return int(hashlib.sha256(key.encode()).hexdigest()[:12], 16)


def price_model(item: int, s0: float, fc_points: pd.DataFrame | None, view_row: dict | None, now: datetime,
                horizon: int) -> tuple[np.ndarray, float, float, np.ndarray]:
    """(median path for days 0..horizon, daily random-walk sd, daily noise sd, the same path without the event
    effects) from the forecast points."""
    pts: list[tuple[float, float, float, float, float]] = []
    if fc_points is not None and not fc_points.empty:
        p = fc_points[fc_points["item"] == item]
        for r in p.itertuples():
            try:
                h = float(r.h_days)
                med, lo, hi = float(r.median), float(r.p10), float(r.p90)
                eff = float(getattr(r, "effect", 0.0) or 0.0)
            except (TypeError, ValueError, AttributeError):
                continue
            if h > 0 and med > 0 and lo > 0 and hi > lo:
                pts.append((h, med, lo, hi, 0.0 if math.isnan(eff) else eff))
    pts.sort()
    days = np.arange(horizon + 1, dtype=float)
    if pts:
        hs = np.array([0.0] + [x[0] for x in pts])
        lm = np.array([math.log(s0)] + [math.log(x[1]) for x in pts])
        path = np.exp(np.interp(days, hs, lm))       # flat beyond the last point
        ef = np.array([pts[0][4] if pts[0][0] <= 1.5 else 0.0] + [x[4] for x in pts])
        flat = np.exp(np.interp(days, hs, lm - (ef - ef[0])))   # what's left if the events do nothing
        sds = [(h, (math.log(hi) - math.log(lo)) / (2 * Z90)) for h, _, lo, hi, _ in pts]
        near = [x for x in sds if x[0] <= 1.5]
        far = [x for x in sds if x[0] >= 3]
        if near and far:
            (h1, s1), (h2, s2) = near[0], far[-1]
            rw2 = max((s2 ** 2 - s1 ** 2) / max(h2 - h1, 1e-6), 0.0)
            rw = min(math.sqrt(rw2), 0.08)
            noise = math.sqrt(max(s1 ** 2 - rw ** 2 * h1, 0.0005))
        else:
            h, sd = sds[-1]
            rw = min(sd / math.sqrt(max(h, 1.0)), 0.08)
            noise = math.sqrt(max(sd ** 2 - rw ** 2 * h, 0.0005))
    else:
        vol = float((view_row or {}).get("vol_daily") or 0.08)
        vol = min(max(vol, 0.02), 0.8)
        rw, noise = min(vol, 0.08), math.sqrt(max(vol ** 2 - min(vol, 0.08) ** 2, 0.0005))
        path = np.full(horizon + 1, s0)
        flat = path
    return path, rw, noise, flat


def simulate(key: str, entry: float, target: float, path: np.ndarray | list, rw: float, noise: float, floor: float = 0.0,
             stop: float | None = None, n: int = N_PATHS, fill_ratio: float | None = None) -> dict:
    """Per-unit outcomes of a limit buy at `entry` that then follows the exits. Returns shares and per-unit profits.
    `path` is one median path, or a list of (path, weight): a mixture of futures (e.g. "the launch pattern repeats"
    with the weight you believe it, the forecast otherwise); each simulated week follows one of them.
    The buy fills only when the lowest listing (the simulated price x `fill_ratio`, today's lowest / typical) is at
    or under the entry: at once if it already is, otherwise on the first day it gets there, or never. A week that
    never fills makes and loses nothing; the chances are of the whole wager (it fills AND hits)."""
    rng = np.random.default_rng(_seed(key))
    mix = path if isinstance(path, list) else [(path, 1.0)]
    h = len(mix[0][0]) - 1
    w = np.array([max(float(x[1]), 0.0) for x in mix])
    w = w / w.sum() if w.sum() > 0 else np.full(len(mix), 1 / len(mix))
    which = rng.choice(len(mix), size=n, p=w)
    med = np.stack([np.asarray(x[0], dtype=float)[1:] for x in mix])[which]
    walk = np.cumsum(rng.normal(0, rw, (n, h)), axis=1)
    # the forecast's non-compounding spread is uncertainty about the LEVEL the price settles at (forecast.py), so
    # each simulated path draws it once (reached gradually over the first days); day-to-day wobble is small
    level = rng.normal(0, noise, (n, 1)) * np.minimum(1.0, np.arange(1, h + 1) / 3.0)[None, :]
    wobble = rng.normal(0, min(0.03, noise / 3), (n, h))
    prices = med * np.exp(walk + level + wobble)
    ratio = float(min(max(fill_ratio, 0.3), 1.0)) if fill_ratio and fill_ratio > 0 else 1.0
    s0 = float(np.asarray(mix[0][0], dtype=float)[0])
    if s0 * ratio <= entry * 1.0001:
        fill_day = np.full(n, -1)                              # on offer now
    else:
        can = prices * ratio <= entry
        fill_day = np.where(can.any(axis=1), can.argmax(axis=1), h)
    filled = fill_day < h
    live = np.arange(h)[None, :] > fill_day[:, None]          # the days after the buy
    hit_m = (prices >= target) & live
    hit_day = np.where(hit_m.any(axis=1), hit_m.argmax(axis=1), h)
    if stop:
        stop_m = (prices <= stop) & live
        stop_day = np.where(stop_m.any(axis=1), stop_m.argmax(axis=1), h)
    else:
        stop_day = np.full(n, h)
    exit_day = np.minimum(np.minimum(hit_day, stop_day), h - 1)
    px_exit = prices[np.arange(n), exit_day]
    forced = np.maximum(px_exit * UNDERCUT * (1 - CUT), floor)
    hit = filled & (hit_day <= np.minimum(stop_day, h - 1))
    out = np.where(hit, target * (1 - CUT), forced)
    profit = np.where(filled, out - entry, 0.0)
    # milestones on the way (the market's offer at some point after the buy, after the cut / the merchant floor)
    seen = np.where(live, prices, np.nan)
    with np.errstate(all="ignore"):
        best = np.nanmax(np.where(live.any(axis=1)[:, None], seen, entry), axis=1) * (1 - CUT)
        worst = np.maximum(np.nanmin(np.where(live.any(axis=1)[:, None], seen, entry), axis=1) * UNDERCUT * (1 - CUT), floor)
    res = {"p_fill": float(filled.mean()), "p_hit": float(hit.mean()), "p_loss": float((profit < 0).mean()),
           "mean": float(profit.mean()), "p10": float(np.percentile(profit, 10)), "p01": float(np.percentile(profit, 1)),
           "p90": float(np.percentile(profit, 90)),
           "median_exit_day": int(np.median(exit_day[filled])) + 1 if filled.any() else h,
           "p_profit": float((profit > 0).mean()), "p_double": float((filled & (best >= 2 * entry)).mean()),
           "p_half": float((filled & (worst <= 0.5 * entry)).mean())}
    if len(mix) > 1:
        res["p_hit_each"] = [float(hit[which == k].mean()) if (which == k).any() else None for k in range(len(mix))]
    return res


PRIOR_WORDS = {"scout": "launch pattern", "event": "event prior", "wild-event": "event prior", "wild-cap": "Black Market cap thesis",
               "wild-trend": "slow-trend thesis", "swing": "7-day range", "arena": "Gladiator's record"}


def trust(card: dict, view_row: dict, record: dict | None, belief: float | None) -> tuple[int, list[str]]:
    """0-100: how much these numbers deserve to be believed, and why. Four parts:
    prices (how much history: API hours, Auctionator scan days), liquidity (sales a day), the assumption (how tested
    the thesis behind the forecast is) and the record (this kind of wager on the training dummy)."""
    why = []
    dq = (view_row or {}).get("data_quality")
    hours = float((view_row or {}).get("hours") or 0)
    data = {"good": 30, "fair": 22, "backfill": 14}.get(dq, 8)
    if dq in ("good", "fair") and hours:
        data = min(30, 12 + hours / 8)
    why.append({"good": f"{hours / 24:.0f} days of hourly prices", "fair": f"{hours:.0f} hours of hourly prices",
                "backfill": "a few weeks of your Auctionator scans"}.get(dq, "thin price history"))
    sold = (view_row or {}).get("sold_day_lo")
    est = sold is None or (isinstance(sold, float) and math.isnan(sold))
    if est:
        q = float((view_row or {}).get("qty_med") or (view_row or {}).get("qty") or 0)
        sold_v, liq = 0.3 * q, 0.6
    else:
        sold_v, liq = float(sold), 1.0
    liq_pts = liq * 20 * min(1.0, math.log10(1 + sold_v) / math.log10(201))
    why.append(f"{'about ' if est else ''}{sold_v:,.0f} sold a day{' (estimated from listings)' if est else ''}")
    kind = card["kind"]
    if belief is not None:
        assume = 30 * belief
        why.append(f"{PRIOR_WORDS.get(kind, 'assumption')} believed {belief:.0%}")
    else:
        assume = {"swing": 16, "arena": 18}.get(kind, 12)
        why.append(PRIOR_WORDS.get(kind, "statistical"))
    if record and record.get("closed"):
        n = int(record["closed"])
        r = float(record.get("avg_return_closed") or 0)
        rec = 10 * min(1.0, n / 20) + 10 * min(1.0, max(0.0, 0.5 + 2 * r)) * min(1.0, n / 10)
        why.append(f"{n} closed on the training dummy ({r:+.0%})")
    else:
        rec = 0.0
        why.append("no record yet")
    return int(round(min(100, data + liq_pts + assume + rec))), why


def _risk(downside: float, cost: float) -> str:
    if cost <= 0:
        return "low"
    x = -downside / cost
    return "low" if x <= 0.1 else "medium" if x <= 0.3 else "high"


# ---------------------------------------------------------------------------------------------- stakes
def source_weight(record: dict | None) -> tuple[float, str]:
    """How much the War Chest trusts a source of wagers, from its closed training-dummy (paper) trades.
    Shrunk toward neutral: 10 imaginary break-even trades are added to every record."""
    if not record or not record.get("closed"):
        return 0.5, "new: a small tryout stake until it has a record"
    n = int(record["closed"])
    r = float(record.get("avg_return_closed") or 0.0)
    shrunk = r * n / (n + 10)
    w = float(min(3.0, max(0.25, 1 + 3 * shrunk)))
    hr = record.get("hit_rate")
    words = f"{n} closed on the training dummy" + (f", {hr:.0%} hit" if hr is not None else "") + f", {r:+.0%} average"
    return w, words


def size_stakes(cards: list[dict], available: int, max_per_bet: int, wild_cap: int, records: dict) -> None:
    """Split the War Chest across the positive wagers by edge x source weight (capped per wager and for wild ones).
    Writes stake, qty and the gold numbers (per-unit results x qty) into each card."""
    pos = [c for c in cards if c["_unit"]["mean"] >= MIN_EDGE * c["entry"] and not c.get("waiting")]
    scores = {}
    for c in pos:
        if c.get("weight_hint"):   # a hired Gladiator brings its own record from the Arena
            w, why = float(c["weight_hint"]), c.get("record_hint") or "its Arena record"
        else:
            w, why = source_weight(records.get(c["kind"]))
        c["source_weight"], c["source_record"] = round(w, 2), why
        scores[c["id"]] = w * c["_unit"]["mean"] / max(c["entry"], 1)
    total = sum(scores.values())
    wild_used = 0
    for c in cards:
        stake = 0
        if c["id"] in scores and total > 0 and available > 0:
            stake = min(max_per_bet, available * scores[c["id"]] / total)
            if c.get("source_weight", 1) < 1:          # a tryout: at most a quarter of a full stake
                stake = min(stake, 0.25 * max_per_bet)
            if c["kind"].startswith("wild"):
                stake = min(stake, max(0, wild_cap - wild_used))
                wild_used += stake
        qty = int(stake // max(c["entry"], 1))
        qty = min(qty, int(c.get("max_qty") or qty))
        u = c.pop("_unit")
        c["qty"] = qty
        c["cost"] = int(qty * c["entry"])
        c["stake"] = c["cost"]
        q = max(qty, 1)                                 # show the numbers for one unit when the stake rounds to zero
        c["per"] = "wager" if qty else "unit"
        c["upside"] = int(round(q * (c["target"] * (1 - CUT) - c["entry"])))
        c["downside"] = int(round(q * min(u["p10"], 0.0)))
        c["very_bad"] = int(round(q * min(u["p01"], 0.0)))
        c["ev"] = int(round(q * u["mean"]))
        c["p_hit"] = round(u["p_hit"], 3)
        c["p_fill"] = round(u.get("p_fill", 1.0), 3)
        c["p_loss"] = round(u["p_loss"], 3)
        c["typical_days"] = u["median_exit_day"]
        c["risk"] = _risk(c["downside"], q * c["entry"])
        c["worst"] = int(round(q * (c["floor"] - c["entry"]))) if c.get("floor") else None
        c["p_profit"] = round(u["p_profit"], 3)
        c["p_double"] = round(u["p_double"], 3)
        c["p_half"] = round(u["p_half"], 3)
        belief = c.get("event_belief")
        if c["kind"] == "scout":
            belief = CONFIDENCE.get(str(c.get("confidence") or "medium"), 0.5)
        c["trust"], c["trust_why"] = trust(c, c.pop("_view", {}) or {}, records.get(c["kind"]), belief)


# ---------------------------------------------------------------------------------------------- cards
def card_from_bet(b: dict, view: pd.DataFrame, fc_points: pd.DataFrame | None, meta: dict, now: datetime,
                  trusted: dict[int, int], prior_conf: dict | None = None) -> dict | None:
    item = int(b["item"])
    entry = float(b.get("entry_max") or b.get("entry") or 0)
    target = float(b.get("target") or 0)
    if entry <= 0 or target <= entry:
        return None
    r = view.loc[item].to_dict() if view is not None and item in view.index else {}
    s0 = float(r.get("mkt") or entry)
    try:
        by = datetime.fromisoformat(str(b.get("target_date")))
    except (TypeError, ValueError):
        by = now + timedelta(days=7)
    if by.tzinfo is None:
        by = by.replace(tzinfo=timezone.utc)
    horizon = int(min(MAX_HORIZON, max(1, math.ceil((by - now).total_seconds() / 86_400))))
    floor = float(trusted.get(item, 0))
    path, rw, noise, flat = price_model(item, s0, fc_points, r, now, horizon)
    stop = float(b["stop"]) if b.get("stop") else None
    lo, typ = r.get("min"), r.get("mkt")
    fill_ratio = (float(lo) / float(typ) if lo is not None and typ is not None and not pd.isna(lo) and not pd.isna(typ)
                  and float(typ) > 0 and float(lo) > 0 else None)
    th = b.get("thesis") if isinstance(b.get("thesis"), dict) else None
    event_c = None
    if not th and float(np.max(np.abs(np.log(path / flat)))) > 0.02:
        # the forecast leans on an event prior: believe it only as much as the prior's confidence, otherwise the
        # event does nothing (a prior that's never been tested shouldn't make a wager look riskless)
        event_c = float((prior_conf or {}).get(item, 0.4) or 0.4)
        event_c = min(max(event_c, 0.1), 0.85)
        path = [(path, event_c), (flat, 1 - event_c)]
    if th and th.get("expected"):
        # the scout's thesis: the price heads to `expected` by its peak date (log-linear), believed with `confidence`
        try:
            peak = datetime.fromisoformat(str(th.get("peak") or by.isoformat()))
        except ValueError:
            peak = by
        if peak.tzinfo is None:
            peak = peak.replace(tzinfo=timezone.utc)
        k = max(1.0, min(float(horizon), (peak - now).total_seconds() / 86_400))
        days = np.arange(horizon + 1, dtype=float)
        thesis_path = s0 * (float(th["expected"]) / s0) ** np.minimum(days / k, 1.0)
        c = float(th.get("confidence", 0.5))
        u = simulate(str(b["id"]), entry, target, [(thesis_path, c), (path, 1 - c)], rw, noise, floor, stop,
                     fill_ratio=fill_ratio)
        u["p_hit_if_right"], u["p_hit_forecast"] = (u.get("p_hit_each") or [None, None])[:2]
    else:
        u = simulate(str(b["id"]), entry, target, path, rw, noise, floor, stop, fill_ratio=fill_ratio)
        if event_c is not None:
            u["p_hit_if_right"], u["p_hit_forecast"] = (u.get("p_hit_each") or [None, None])[:2]
    listed = r.get("qty")
    max_qty = int(b.get("qty") or 0)
    if listed is not None and not pd.isna(listed) and float(listed) > 0:
        max_qty = min(max_qty or 10**9, max(1, int(0.1 * float(listed))))   # at most a tenth of what's listed
    why = b.get("rationale") or b.get("why") or ""
    return {"id": str(b["id"]), "kind": b.get("kind", "bet"), "item": item, "name": b.get("name") or f"item {item}",
            "entry": int(round(entry)), "target": int(round(target)), "by": by.date().isoformat(), "horizon": horizon,
            "floor": int(floor) if floor else 0, "stop": int(stop) if stop else None, "max_qty": max_qty,
            "p_hit_if_right": u.get("p_hit_if_right"), "p_hit_forecast": u.get("p_hit_forecast"),
            "confidence": (th or {}).get("confidence_label"), "sources": b.get("sources") or [],
            "waiting": bool(b.get("waiting")), "weight_hint": b.get("weight"), "record_hint": b.get("record"),
            "why": why, "exit_plan": b.get("exit_plan", ""), "invalidation": b.get("invalidation", ""),
            "source": b.get("source") or b.get("kind", "forecast"), "tags": b.get("tags", []),
            "event_belief": event_c, "_view": r,
            "model": {"rw": round(rw, 4), "noise": round(noise, 4),
                      "median_by": int(round((path[0][0] if isinstance(path, list) else path)[-1]))}, "_unit": u}


def build(bets: list[dict], view: pd.DataFrame, fc_points: pd.DataFrame | None, meta: dict, settings, now: datetime,
          capital: dict, records: dict, trusted: dict[int, int], extra: list[dict] | None = None,
          fc_summary: pd.DataFrame | None = None) -> list[dict]:
    """Wager cards for the suggested bets (and any extra ones: scout wagers, hired Gladiators), sized from the War
    Chest. Sorted: staked wagers by expected gold, then the rest."""
    pm = settings.get("capital.play_money", {}) or {}
    max_per_bet = int(float(pm.get("max_per_bet_gold", 1.0)) * 10_000)
    budget = int(float(pm.get("budget_gold", 5)) * 10_000)
    wild_cap = int(budget * float(pm.get("max_wild_fraction", 0.25)))
    available = int(((capital or {}).get("play_money") or {}).get("available", budget))
    prior_conf = {}
    if fc_summary is not None and not fc_summary.empty and "prior_conf" in fc_summary:
        prior_conf = {int(i): float(v) for i, v in fc_summary["prior_conf"].dropna().items()}
    cards = []
    seen = set()
    for b in list(bets) + list(extra or []):
        if str(b.get("id")) in seen:
            continue
        c = card_from_bet(b, view, fc_points, meta, now, trusted, prior_conf)
        if c:
            cards.append(c)
            seen.add(c["id"])
    size_stakes(cards, available, max_per_bet, wild_cap, records)
    cards.sort(key=lambda c: (-(c["qty"] > 0), -c["ev"]))
    for c in cards:
        c["headline"] = headline(c)
    return cards


def headline(c: dict) -> str:
    chance = f"{c['p_hit']:.0%} chance"
    if c.get("p_fill", 1.0) < 0.9:
        chance += f" (the price comes down to yours in {c['p_fill']:.0%} of simulated weeks)"
    if c["qty"]:
        return (f"Buy {c['qty']} {c['name']} at {fmt(c['entry'])} or less, sell at {fmt(c['target'])} by {c['by']}: "
                f"{chance}, +{fmt(c['upside'])} if it hits, {fmt(c['downside'])} in a bad week, {fmt(c['ev'])} expected.")
    return (f"{c['name']}: {chance} of {fmt(c['target'])} by {c['by']} (per unit +{fmt(c['upside'])} / "
            f"{fmt(c['downside'])}); no stake: {'the War Chest is spent' if c.get('source_weight') else 'no edge'}.")


# ---------------------------------------------------------------------------------------------- scout wagers
CONFIDENCE = {"low": 0.25, "medium": 0.5, "high": 0.7}


def scout_bets(path, view: pd.DataFrame, name_to_id: dict[str, int], now: datetime) -> list[dict]:
    """Early wagers from past launches (config/scout_wagers.yaml): bets the pattern argues for, believed with the
    confidence given there. They become wager cards like any other; you place or skip each one."""
    from .config import load_yaml
    from .universe import norm

    raw = load_yaml(path, {}) or {}
    out = []
    for w in raw.get("wagers") or []:
        st = w.get("status")
        if st is False or str(st).strip().lower() in ("done", "off", "retired", "false", "no"):
            continue   # (YAML reads a bare `off` as false)
        item = w.get("item")
        iid = int(item) if isinstance(item, int) or str(item).isdigit() else name_to_id.get(norm(str(item)))
        if not iid or view is None or iid not in view.index:
            continue
        try:
            by = datetime.fromisoformat(str(w["by"])).replace(tzinfo=timezone.utc)
        except (KeyError, ValueError):
            continue
        if by <= now:
            continue
        r = view.loc[iid]
        mn = float(r.get("min") or 0)
        if mn <= 0:
            continue
        buy_below = int(round(float(w.get("buy_below_gold", 0)) * 10_000)) or None
        entry = mn * 1.02
        conf_label = str(w.get("confidence", "medium"))
        card = {"id": f"scout:{w['id']}", "kind": "scout", "item": iid, "name": r.get("name") or str(item),
                "entry_max": min(entry, buy_below) if buy_below else entry, "qty": int(w.get("max_qty") or 10_000),
                "target": float(w["target_gold"]) * 10_000, "target_date": by.isoformat(),
                "rationale": str(w.get("why", "")).strip(), "source": "scout report",
                "sources": list(w.get("sources") or []),
                "thesis": {"expected": float(w.get("expected_gold") or w["target_gold"]) * 10_000,
                           "peak": str(w.get("peak") or w["by"]), "confidence": CONFIDENCE.get(conf_label, 0.5),
                           "confidence_label": conf_label},
                "waiting": bool(buy_below and entry > buy_below)}
        if card["waiting"]:
            card["rationale"] += f" Waiting: buy only under {fmt(buy_below)} (now {fmt(mn)})."
        out.append(card)
    return out


def apply_decisions(cards: list[dict], decisions: list[dict], now: datetime, days: int = 3) -> list[dict]:
    """Mark each card with your latest decision (placed / skipped, from Discord or the addon). A decision follows a
    wager re-issued under a new day's id (same kind and item) for `days` days. Returns the placed cards still open."""
    latest: dict[str, dict] = {}
    for d in decisions:
        wid = str(d.get("wager") or "")
        parts = wid.split(":")
        if len(parts) < 2:
            continue
        try:
            at = datetime.fromisoformat(str(d.get("at")).replace("Z", "+00:00"))
        except ValueError:
            continue
        if at.tzinfo is None:
            at = at.replace(tzinfo=timezone.utc)
        if (now - at).days > days:
            continue
        key = ":".join(parts[:2])
        if key not in latest or at >= latest[key]["_at"]:
            latest[key] = {**d, "_at": at}
    placed = []
    for c in cards:
        d = latest.get(":".join(str(c["id"]).split(":")[:2]))
        if d:
            c["decision"] = "placed" if d.get("action") == "place" else "skipped"
            c["decided_at"] = d["_at"].isoformat(timespec="minutes")
            if c["decision"] == "placed":
                placed.append(c)
    return placed


def war_chest(cards: list[dict], capital: dict, records: dict) -> dict:
    """What the dashboard shows about the War Chest: what's free, what the cards would stake, and each source's
    record and weight."""
    pm = (capital or {}).get("play_money") or {}
    by: dict[str, dict] = {}
    for c in cards:
        k = c["kind"]
        e = by.setdefault(k, {"kind": k, "cards": 0, "staked": 0, "ev": 0})
        e["cards"] += 1
        e["staked"] += int(c.get("stake") or 0)
        e["ev"] += int(c.get("ev") or 0) if c.get("qty") else 0
    for k, e in by.items():
        w, why = source_weight(records.get(k))
        e["weight"], e["record"] = round(w, 2), why
    return {"budget": int(pm.get("budget", 0)), "exposure": int(pm.get("exposure", 0)), "available": int(pm.get("available", 0)),
            "staked": sum(int(c.get("stake") or 0) for c in cards), "sources": sorted(by.values(), key=lambda e: -e["staked"])}


# ---------------------------------------------------------------------------------------------- keeping score of the odds
# Every card's odds are logged the first time it is shown each day (learn/odds/), and every card is a paper trade on
# the training dummy (learn/paper/). When the paper trade closes, the odds are graded: of the wagers we called
# "about 40%", did about 40% hit? One vote per idea and week, so a wager re-issued daily isn't counted seven times.
_BINS = [(0.0, 0.2), (0.2, 0.4), (0.4, 0.6), (0.6, 0.8), (0.8, 1.01)]
MIN_GRADED = 20


def log_key(card_id: str, day: str) -> str:
    """Card ids from the bet generator end with their day; scout and Arena ids don't, so the day is added."""
    tail = str(card_id).rsplit(":", 1)[-1]
    return str(card_id) if len(tail) == 10 and tail[4] == "-" and tail[7] == "-" else f"{card_id}:{day}"


def odds_rows(cards: list[dict], day: str) -> list[dict]:
    """What each card claimed (compact: the paper trade under the same id holds the item, prices and dates)."""
    out = []
    for c in cards:
        if c.get("p_hit") is None:
            continue
        r = {"id": log_key(c["id"], day), "p_hit": c["p_hit"], "p_profit": c.get("p_profit"), "p_double": c.get("p_double"),
             "p_half": c.get("p_half"), "trust": c.get("trust"), "qty": int(c.get("qty") or 0), "ev": c.get("ev")}
        if c.get("decision"):
            r["decision"] = c["decision"]
        out.append(r)
    return out


def paper_rows(cards: list[dict], day: str) -> list[dict]:
    """Scout and Arena cards as paper trades (the bet generator's own suggestions are logged in the bets step)."""
    out = []
    for c in cards:
        if c["kind"] not in ("scout", "arena"):
            continue
        end = datetime.fromisoformat(str(c["by"])).replace(tzinfo=timezone.utc) + timedelta(hours=23, minutes=59)
        cost = max(int(c["entry"]), 1)
        out.append({"id": log_key(c["id"], day), "kind": c["kind"], "item": int(c["item"]), "name": c["name"],
                    "entry_max": int(c["entry"]), "qty": max(1, int(c.get("qty") or 1)), "target": int(c["target"]),
                    "target_date": end.isoformat(), "expected_return": round(float(c.get("ev") or 0) / (cost * max(1, int(c.get("qty") or 1))), 4),
                    "confidence": c.get("p_hit")})
    return out


def odds_check(paper: pd.DataFrame | None, odds: list[dict]) -> dict:
    """How honest the cards' chances have been: closed paper trades graded against the chance their card showed."""
    if paper is None or paper.empty or not odds:
        return {"graded": 0, "needed": MIN_GRADED, "verdict": "too early", "bins": []}
    shown = pd.DataFrame(odds).drop_duplicates("id", keep="first").set_index("id")
    closed = paper[paper["status"].isin(["hit", "expired"])]
    closed = closed[closed["id"].isin(shown.index)]
    if closed.empty:
        return {"graded": 0, "needed": MIN_GRADED, "verdict": "too early", "bins": []}
    g = pd.DataFrame({"kind": closed["kind"].values, "item": closed["item"].astype(int).values,
                      "week": pd.to_datetime(closed["opened"].astype(str).str[:10]).dt.strftime("%G-%V").values,
                      "p": shown.loc[closed["id"], "p_hit"].astype(float).values,
                      "y": (closed["status"] == "hit").astype(float).values})
    v = g.groupby(["kind", "item", "week"], as_index=False)[["p", "y"]].mean()     # one vote per idea and week
    n = int(len(v))
    brier = float(((v["p"] - v["y"]) ** 2).mean())
    base = float(v["y"].mean())
    bins = []
    for lo, hi in _BINS:
        b = v[(v["p"] >= lo) & (v["p"] < hi)]
        if len(b):
            bins.append({"from": lo, "to": min(hi, 1.0), "n": int(len(b)), "said": round(float(b["p"].mean()), 3),
                         "happened": round(float(b["y"].mean()), 3)})
    said, happened = float(v["p"].mean()), base
    by_kind = {k: {"n": int(len(x)), "said": round(float(x["p"].mean()), 3), "happened": round(float(x["y"].mean()), 3)}
               for k, x in v.groupby("kind")}
    if n < MIN_GRADED:
        verdict = "too early"
    elif happened < said - 0.1:
        verdict = "too optimistic"
    elif happened > said + 0.1:
        verdict = "too cautious"
    else:
        verdict = "honest so far"
    return {"graded": n, "trades": int(len(g)), "needed": MIN_GRADED, "verdict": verdict, "said": round(said, 3),
            "happened": round(happened, 3), "brier": round(brier, 4),
            "brier_base": round(float(((base - v["y"]) ** 2).mean()), 4), "bins": bins, "by_kind": by_kind}
