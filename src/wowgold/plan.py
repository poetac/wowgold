"""The 10-minute daily plan: what to sell, buy, hold and craft right now, within your capital rules."""

from __future__ import annotations

from datetime import datetime, timedelta

import pandas as pd

from .money import fmt

MAX_SELLS, MAX_BUYS, MAX_ALERTS = 6, 4, 4


def capital_state(settings, gold_copper: int | None, exposure_play: int) -> dict:
    goals = settings.get("capital.reserve_goals", []) or []
    active = next((g for g in goals if g.get("reserve") and not g.get("done")), None)
    reserve = int(float(active["gold"]) * 10_000) if active else 0
    pm = settings.get("capital.play_money", {}) or {}
    budget = int(float(pm.get("budget_gold", 0)) * 10_000) if pm.get("enabled", True) else 0
    safety = int(float(settings.get("capital.safety_buffer_gold", 0) or 0) * 10_000)
    g = gold_copper if gold_copper is not None else None
    free = None if g is None else max(0, g - reserve - safety - max(0, budget - exposure_play))
    # the War Chest can wait for a goal (owner's choice): cards are still paper-traded, nothing is staked
    until = pm.get("paused_until")
    waiting = next((x for x in goals if x.get("id") == until and not x.get("done")), None) if until else None
    paused = {"until": waiting["id"], "name": waiting["name"], "gold": int(float(waiting["gold"]) * 10_000)} if waiting else None
    return {
        "gold": g,
        "reserve_goal": {"name": active["name"], "gold": reserve, "progress": (None if g is None else round(min(1.0, g / reserve), 3)) if reserve else None} if active else None,
        # never more than the gold you actually hold: a 5g War Chest with 3g in your bags is a 3g War Chest
        "play_money": {"budget": budget, "exposure": int(exposure_play), "paused": paused,
                       "available": 0 if paused else max(0, min(budget - int(exposure_play), g if g is not None else budget))},
        "free_for_bets": free,
        "rule": "Mount first: bets never touch the reserve. Play money is a fixed carve-out for learning.",
    }


def build_plan(
    settings,
    now: datetime,
    view: pd.DataFrame,
    fc_summary: pd.DataFrame,
    portfolio: dict,
    best: list[dict],
    wild: list[dict],
    anomalies: list[dict],
    manual_bets: list[dict],
    auto_bets: list[dict],
    cooldowns: list[dict],
    upcoming: list,
    data_ts: datetime | None,
) -> dict:
    cut = float(settings.get("game.fees.faction_cut", 0.05))
    exposure = sum(int(b.get("entry", 0)) * int(b.get("qty", 0)) for b in auto_bets if b.get("status", "open") == "open")
    exposure += sum(int(b.get("entry_copper", 0) or 0) * int(b.get("qty", 0) or 0) for b in manual_bets
                    if b.get("status", "open") == "open" and b.get("play_money"))
    cap = capital_state(settings, portfolio.get("gold") if portfolio.get("positions") or portfolio.get("gold") else None, exposure)
    targets = _targets_by_item(manual_bets, auto_bets)

    sells, holds = [], []
    for p in portfolio.get("positions", []):
        item = p["item"]
        if item not in view.index:
            continue
        r = view.loc[item]
        mn, mkt = float(r.get("min") or 0), float(r.get("mkt") or 0)
        if mn <= 0:
            continue
        sold_day = float(r.get("sold_day_lo") or 0)
        vendor = float(r.get("vendor_sell") or 0)
        f = fc_summary.loc[item] if (fc_summary is not None and not fc_summary.empty and item in fc_summary.index) else None
        tgt = targets.get(item)
        qty = int(p["qty"])
        chunk = max(1, int(min(qty, max(1, sold_day * 0.5)))) if sold_day else min(qty, 5)
        post = _post_price(r)
        if vendor and mkt * (1 - cut) < vendor:
            sells.append(_line(item, p["name"], qty, vendor, "vendor", f"Vendors pay {fmt(vendor)}, more than the AH nets you.", 3))
            continue
        if tgt and mn >= tgt["target"]:
            sells.append(_line(item, p["name"], min(qty, tgt.get("qty") or qty), max(post, tgt["target"]), "bet target hit",
                               f"Bet {tgt['id']} target {fmt(tgt['target'])} reached (lowest is {fmt(mn)}).", 1))
            continue
        if f is not None and f.get("best_median") and f.get("best_target"):
            best_dt = datetime.fromisoformat(f["best_target"])
            upside = float(f["best_median"]) / max(mkt, 1) - 1
            if upside >= 0.12 and best_dt > now + timedelta(days=1):
                holds.append({"item": item, "name": p["name"], "qty": qty, "until": best_dt.isoformat(),
                              "why": f"Forecast {fmt(f['best_median'])} by {best_dt:%b} {best_dt.day} ({upside:+.0%}); start selling a day or two before."})
                continue
            if best_dt <= now + timedelta(days=2) and float(r.get("band_pos") or 0) >= 0.4:
                sells.append(_line(item, p["name"], chunk, post, "peak window",
                                   f"Forecast peak is now ({best_dt:%b} {best_dt.day}); sell in chunks of ~{chunk} so you don't flood the book.", 1))
                continue
        bp = r.get("band_pos")
        if bp is not None and not pd.isna(bp) and float(bp) >= 0.55:
            sells.append(_line(item, p["name"], chunk, post, "good price",
                               f"Upper half of its 7-day range; ~{sold_day:.0f} sell per day.", 2))
        else:
            holds.append({"item": item, "name": p["name"], "qty": qty, "until": (now + timedelta(days=3)).isoformat(),
                          "why": "Price is in the lower part of its range; wait for a better day unless you need the gold."})

    sells.sort(key=lambda x: (x["priority"], -(x["qty"] * x["price"])))
    buys = []
    for b in best:
        q = int(b.get("qty_in_budget", b.get("qty", 0)) or 0)
        if q <= 0:
            continue
        buys.append({"item": b["item"], "name": b["name"], "qty": q, "max_price": b["entry_max"], "kind": b["kind"],
                     "bet_id": b["id"], "target": b["target"], "target_date": b["target_date"], "why": b["rationale"]})
        if len(buys) >= MAX_BUYS:
            break

    crafts = [c for c in cooldowns if c.get("ready")][:4]
    alerts = anomalies[:MAX_ALERTS]
    events = []
    for e in upcoming[:5]:
        days = (e.start - now).total_seconds() / 86400
        events.append({"id": e.id, "name": e.name, "start": e.start.isoformat(), "in_days": round(days, 1),
                       "confidence": e.confidence, "prep": _prep_note(e, days)})
    notes = []
    if data_ts is not None:
        age_h = (now - data_ts).total_seconds() / 3600
        if age_h > 3:
            notes.append(f"Price data is {age_h:.0f}h old; Blizzard's feed may be delayed.")
    if not portfolio.get("positions"):
        notes.append("No inventory synced yet: install the addon and sync so sells and holds use what you actually own.")
    minutes = 2 + len(sells[:MAX_SELLS]) * 1 + len(buys) * 1.5 + len(crafts) * 1
    headline = f"{len(sells[:MAX_SELLS])} to sell, {len(buys)} to buy, {len(crafts)} cooldowns, {len(alerts)} alerts"
    return {
        "generated": now.isoformat(),
        "data_as_of": data_ts.isoformat() if data_ts else None,
        "headline": headline,
        "minutes": round(minutes),
        "capital": cap,
        "sell": sells[:MAX_SELLS],
        "buy": buys,
        "hold": holds[:10],
        "craft": crafts,
        "alerts": alerts,
        "events": events,
        "best_bets": best,
        "wild_bets": wild,
        "notes": notes,
        "posting_tip": "Equal prices sell newest-first in Forever, so matching the lowest price usually beats undercutting by a copper.",
    }


def _post_price(r: pd.Series) -> float:
    mn = float(r.get("min") or 0)
    b25 = r.get("b25")
    if b25 is not None and not pd.isna(b25) and mn < float(b25) * 0.8:
        return float(b25) * 0.98  # the lowest listing is a dump; post near the normal low instead
    return mn


def _line(item, name, qty, price, kind, why, priority) -> dict:
    return {"item": int(item), "name": name, "qty": int(qty), "price": int(round(price)), "kind": kind, "why": why, "priority": priority}


def _targets_by_item(manual: list[dict], auto: list[dict]) -> dict[int, dict]:
    out = {}
    for b in manual:
        if b.get("status", "open") == "open" and b.get("item_id") and b.get("target_copper"):
            out[int(b["item_id"])] = {"id": b.get("id"), "target": int(b["target_copper"]), "qty": b.get("qty")}
    for b in auto:
        if b.get("status", "open") == "open" and b.get("item") and b.get("target"):
            out.setdefault(int(b["item"]), {"id": b.get("suggestion"), "target": int(b["target"]), "qty": b.get("qty")})
    return out


def _prep_note(e, days: float) -> str:
    if e.type == "raid_unlock":
        if days > 10:
            return "Build stock of raid consumables and their mats while prices are calm."
        if days > 3:
            return "Run-up window: keep buying only clear bargains; plan your sell dates."
        if days > -1:
            return "Sell into the rush (raid consumables, fire resistance, Natural flasks); don't buy now."
        return "Post-unlock: prices settle; restock for the weekly raid cycle."
    if e.type == "holiday":
        return "Holiday items and cooking mats get a short bump; more players online."
    if e.type == "darkmoon_faire":
        return "Turn-in items (paws, pelts, gizmos) usually rise during the faire week."
    return e.notes[:140] if e.notes else ""


def discord_brief(plan: dict, site_url: str | None = None) -> dict:
    """Morning brief as a Discord webhook payload."""
    cap = plan["capital"]
    lines = []
    if cap.get("gold") is not None:
        rg = cap.get("reserve_goal") or {}
        lines.append(f"Gold {fmt(cap['gold'])}" + (f" · {rg.get('name')}: {rg.get('progress', 0):.0%}" if rg.get("progress") is not None else ""))
    pm = cap["play_money"]
    lines.append(f"Play money: {fmt(pm['available'])} of {fmt(pm['budget'])} free")
    fields = []
    if plan["sell"]:
        fields.append({"name": "Sell", "value": "\n".join(f"{s['name']} ×{s['qty']} @ {fmt(s['price'])}" for s in plan["sell"][:5])[:1000], "inline": False})
    if plan["buy"]:
        fields.append({"name": "Buy", "value": "\n".join(f"{b['name']} ×{b['qty']} ≤ {fmt(b['max_price'])} → {fmt(b['target'])}" for b in plan["buy"])[:1000], "inline": False})
    if plan["alerts"]:
        fields.append({"name": "Alerts", "value": "\n".join(f"{a['headline']}: {a['action']}" for a in plan["alerts"][:3])[:1000], "inline": False})
    farm = plan.get("farm") or {}
    farm_lines = []
    labels = {"hold": "hold", "rising": "rising", "sell": "sell now", "vendor": "vendor it", "split": "sell half"}
    for prof, rows in (farm.get("gather") or {}).items():
        if rows:
            top = ", ".join(f"{r['name']} {fmt(r.get('vendor_each') if r['advice'] == 'vendor' and r.get('vendor_each') else r['net_each'])}"
                            + (f" ({labels[r['advice']]})" if r["advice"] in labels else "")
                            + (f" [needs {r['needs']}]" if r.get("reach") is None and r.get("needs") else "")
                            for r in rows[:2])
            farm_lines.append(f"{prof}: {top}")
    for c in (farm.get("cook_or_sell") or [])[:1]:
        farm_lines.append(f"Craft it: {c['name']} → {c['product_name']} is worth {fmt(c['crafted_each'])} each vs {fmt(c['raw_each'])} raw")
    if farm_lines:
        fields.append({"name": "Farm today", "value": "\n".join(farm_lines)[:1000], "inline": False})
    if plan["events"]:
        e = plan["events"][0]
        fields.append({"name": "Next event", "value": f"{e['name']} in {e['in_days']:.0f}d: {e['prep']}"[:1000], "inline": False})
    embed = {"title": f"WowGold plan: {plan['headline']} (~{plan['minutes']} min)", "description": "\n".join(lines),
             "fields": fields, "color": 0xC9A227}
    if site_url:
        embed["url"] = site_url
    return {"username": "WowGold", "embeds": [embed]}
