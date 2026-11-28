"""Dashboard data (JSON for the static site) and the addon data file (Lua)."""

from __future__ import annotations

import json
import math
import shutil
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd

from .luaparse import to_lua


def _clean(o):
    if isinstance(o, dict):
        return {str(k): _clean(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)):
        return [_clean(v) for v in o]
    if isinstance(o, (np.integer,)):
        return int(o)
    if isinstance(o, (np.floating, float)):
        f = float(o)
        return None if (math.isnan(f) or math.isinf(f)) else round(f, 6)
    if isinstance(o, (pd.Timestamp, datetime)):
        return o.isoformat()
    if isinstance(o, set):
        return sorted(o)
    return o


def write_json(path: Path, data) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(_clean(data), separators=(",", ":"), default=str), encoding="utf-8")


def copy_static(src: Path, out: Path) -> None:
    out.mkdir(parents=True, exist_ok=True)
    for p in src.rglob("*"):
        if p.is_file():
            dest = out / p.relative_to(src)
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(p, dest)


def market_table(view: pd.DataFrame, fc_summary: pd.DataFrame) -> list[dict]:
    if view is None or view.empty:
        return []
    cols = ["name", "quality", "tags", "min", "mkt", "qty", "n", "sold_day_lo", "sold_day_hi", "turnover_day", "chg_24h",
            "chg_7d", "band_pos", "b10", "b50", "b90", "vol_daily", "data_quality", "cap", "vendor_sell", "d10", "cost10"]
    v = view[[c for c in cols if c in view.columns]].copy()
    if fc_summary is not None and not fc_summary.empty:
        v = v.join(fc_summary[["best_label", "best_median", "best_target", "exp_return_best", "drivers"]], how="left")
    v = v.reset_index().rename(columns={"index": "item"})
    return v.to_dict("records")


def compact_rows(rows: list[dict], limit: int = 3000) -> list[dict]:
    """The market table for the dashboard: named or valuable items only, biggest markets first, no empty fields,
    whole copper. Keeps the file small enough for a phone."""
    def value(r):
        try:
            return float(r.get("mkt") or 0) * float(r.get("qty") or 0)
        except (TypeError, ValueError):
            return 0.0
    keep = [r for r in rows if (not str(r.get("name") or "").startswith("item ") or value(r) >= 10_000) and (r.get("qty") or 0) >= 1]
    keep.sort(key=value, reverse=True)
    out = []
    for r in keep[:limit]:
        c = {}
        for k, v in r.items():
            if v is None or (isinstance(v, float) and v != v) or v == [] or v == "":
                continue
            if k in ("min", "mkt", "qty", "b10", "b50", "b90", "vendor_sell", "cap", "best_median", "turnover_day", "d10", "cost10",
                     "sold_day_lo", "sold_day_hi", "n") and isinstance(v, (int, float)):
                v = int(round(v))
            elif isinstance(v, float):
                v = round(v, 3)
            c[k] = v
        out.append(c)
    return out


def item_payload(item: int, hourly: pd.DataFrame, daily: pd.DataFrame, points: pd.DataFrame, view_row: dict | None,
                 bw_hourly: pd.DataFrame | None = None) -> dict:
    h = hourly[hourly["item"] == item][["ts", "min", "mkt", "qty", "sold_lo", "sold_hi"]].copy() if not hourly.empty else pd.DataFrame()
    if not h.empty:
        h["ts"] = h["ts"].dt.strftime("%Y-%m-%dT%H:%MZ")
    d = daily[daily["item"] == item][["day", "min_low", "mkt_avg", "qty_avg", "sold_lo", "sold_hi"]] if not daily.empty else pd.DataFrame()
    f = points[points["item"] == item] if not points.empty else pd.DataFrame()
    bw = None
    if bw_hourly is not None and not bw_hourly.empty:
        b = bw_hourly[bw_hourly["item"] == item][["ts", "min", "mkt", "qty"]].copy()
        if not b.empty:
            b["ts"] = b["ts"].dt.strftime("%Y-%m-%dT%H:%MZ")
            bw = b.to_dict("list")
    return {
        "item": int(item),
        "view": view_row,
        "hourly": h.to_dict("list") if not h.empty else {},
        "daily": d.to_dict("list") if not d.empty else {},
        "forecast": f.to_dict("records") if not f.empty else [],
        "blackwater": bw,
    }


# ------------------------------------------------------------------------- addon data: Quest Log pages
def _num(v) -> float | None:
    try:
        f = float(v)
    except (TypeError, ValueError):
        return None
    return None if math.isnan(f) or math.isinf(f) else f


def _int(v) -> int | None:
    f = _num(v)
    return None if f is None else int(round(f))


def _epoch_utc(v) -> int:
    """Unix seconds for a date or datetime (naive values are UTC); 0 when unknown."""
    if v is None or v == "":
        return 0
    if isinstance(v, (int, float)) and not isinstance(v, bool):
        return int(v)
    if isinstance(v, datetime):
        dt = v
    else:
        try:
            dt = datetime.fromisoformat(str(v).replace("Z", "+00:00"))
        except ValueError:
            return 0
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return int(dt.timestamp())


def addon_wagers(cards, limit: int = 12) -> list[dict]:
    """Wager cards (copper ints, p_hit 0..1) in the addon's compact keys. The bad case is always <= 0."""
    if isinstance(cards, dict):
        cards = cards.get("wagers")
    out = []
    for c in cards or []:
        if not isinstance(c, dict) or not c.get("id") or _int(c.get("item")) is None:
            continue
        item = _int(c["item"])
        w = {"id": str(c["id"]), "k": str(c.get("kind") or ""), "i": item, "n": str(c.get("name") or f"item {item}")[:60],
             "q": _int(c.get("qty")) or 0, "e": _int(c.get("entry")) or 0, "c": _int(c.get("cost")) or 0,
             "t": _int(c.get("target")) or 0, "by": _epoch_utc(c.get("by")), "up": _int(c.get("upside")) or 0,
             "dn": -abs(_int(c.get("downside")) or 0), "ev": _int(c.get("ev")) or 0,
             "w": str(c.get("why") or "")[:220], "src": str(c.get("source") or "")[:60]}
        for key, src in (("f", "floor"), ("st", "stop")):
            v = _int(c.get(src))
            if v:
                w[key] = v
        ph = _num(c.get("p_hit"))
        if ph is not None:
            w["ph"] = round(min(1.0, max(0.0, ph)), 3)
        if c.get("risk"):
            w["r"] = str(c["risk"])
        if c.get("trust") is not None and _int(c.get("trust")) is not None:
            w["tr"] = _int(c["trust"])
        for key, src in (("pp", "p_profit"), ("pd", "p_double"), ("pv", "p_half")):
            v = _num(c.get(src))
            if v is not None:
                w[key] = round(min(1.0, max(0.0, v)), 3)
        out.append(w)
    return out[:limit]


def addon_scout(findings, limit: int = 10) -> list[dict]:
    """Scout report findings still waiting for a decision: {id, t: title, s: summary}."""
    if isinstance(findings, dict):
        findings = findings.get("findings")
    out = []
    for f in findings or []:
        if not isinstance(f, dict) or not f.get("id") or f.get("status") not in (None, "pending"):
            continue
        out.append({"id": str(f["id"]), "t": str(f.get("title") or f["id"])[:120], "s": " ".join(str(f.get("summary") or "").split())[:300]})
    return out[:limit]


def addon_arena(lab) -> dict:
    """The Gurubashi Arena for the addon: top 5 challengers, Gladiators awaiting hire, the murloc line, the season."""
    if not isinstance(lab, dict) or not lab:
        return {}
    def desc(e):
        return str(e.get("desc") or e.get("describe") or e.get("description") or "")[:200]
    top = []
    for e in (lab.get("leaders") or lab.get("top") or [])[:5]:
        if not isinstance(e, dict):
            continue
        t = {"n": str(e.get("name") or e.get("id") or "?")[:60], "d": desc(e)}
        fit, ret = _num(e.get("fitness")), _num(e.get("ret") if e.get("ret") is not None else e.get("return"))
        if fit is not None:
            t["f"] = round(fit, 3)
        if ret is not None:
            t["r"] = round(ret, 4)
        top.append(t)
    glad = []
    for e in (lab.get("gladiators") or lab.get("promotable") or [])[:5]:
        if not isinstance(e, dict):
            continue
        g = {"n": str(e.get("name") or e.get("id") or "?")[:60], "d": desc(e)}
        fid = e.get("finding") or e.get("finding_id")
        if fid:
            g["id"] = str(fid)
        glad.append(g)
    out = {"top": top, "glad": glad}
    luck = lab.get("luck") if isinstance(lab.get("luck"), dict) else {}
    murloc = _num(lab.get("murloc") if lab.get("murloc") is not None else luck.get("p95"))
    if murloc is not None:
        out["murloc"] = round(murloc, 3)
    season = lab.get("season") if lab.get("season") is not None else lab.get("generation")
    if _int(season) is not None:
        out["season"] = _int(season)
    return out


def addon_flips(flips, limit: int = 40) -> list[dict]:
    """Merchant flips seen by the API: {i, n, v: vendor price, b: buy under, u: units seen, p: profit}."""
    if isinstance(flips, dict):
        flips = flips.get("flips")
    out = []
    for f in flips or []:
        if not isinstance(f, dict) or _int(f.get("item")) is None:
            continue
        v = _int(f.get("vendor"))
        if not v or v <= 0:
            continue
        out.append({"i": _int(f["item"]), "n": str(f.get("name") or "")[:60], "v": v, "b": _int(f.get("buy_under")) or v,
                    "u": _int(f.get("units")) or 0, "p": _int(f.get("profit")) or 0})
    out.sort(key=lambda x: -x["p"])
    return out[:limit]


def addon_done(decided, limit: int = 300) -> tuple[dict, dict]:
    """Decisions the toolkit already processed: ({target: action}, {uid: true}), newest kept."""
    done, uids = {}, {}
    if isinstance(decided, dict):
        rows = [{"target": k, "action": v if isinstance(v, str) else None} for k, v in decided.items()]
    else:
        rows = [d if isinstance(d, dict) else {"target": d} for d in (decided or [])]
    for d in rows[-limit:]:
        t = d.get("target")
        if t:
            done[str(t)] = str(d["action"]) if d.get("action") else True
        if d.get("uid"):
            uids[str(d["uid"])] = True
    return done, uids


def addon_data(now: datetime, data_ts: datetime | None, view: pd.DataFrame, fc_summary: pd.DataFrame, plan: dict,
               manual_bets: list[dict], auto_bets: list[dict], inventory_rows: pd.DataFrame, meta: dict[int, dict],
               source: str | None = None, *, wagers=None, scout=None, lab=None, flips=None, decided=None) -> str:
    """The addon's WowGold_Data.lua. Quest Log pages (all optional): `wagers` wager cards (list, or {"wagers": [...]}),
    `scout` pending research findings (list, or an update dict with "findings"), `lab` the Arena summary dict,
    `flips` merchant flips (list, or {"flips": [...]}), `decided` processed decisions ({target: action} or a list of
    {"uid", "target", "action"})."""
    def epoch(dt) -> int:
        if dt is None:
            return 0
        if isinstance(dt, str):
            dt = datetime.fromisoformat(dt)
        return int(dt.timestamp())

    prices = {}
    if view is not None and not view.empty:
        for item, r in view.iterrows():
            entry = {"m": int(r["mkt"]), "n": int(r["min"]), "q": int(r["qty"])}
            for k, src in (("s", "sold_day_lo"), ("lo", "b10"), ("md", "b50"), ("hi", "b90")):
                val = r.get(src)
                if val is not None and not pd.isna(val):
                    entry[k] = int(round(float(val)))
            c = r.get("chg_24h")
            if c is not None and not pd.isna(c):
                entry["c"] = int(round(float(c) * 1000))
            prices[int(item)] = entry
    forecasts = {}
    if fc_summary is not None and not fc_summary.empty:
        for item, f in fc_summary.iterrows():
            if f.get("best_median") and f.get("exp_return_best") is not None and abs(float(f["exp_return_best"])) >= 0.05:
                forecasts[int(item)] = {"b": int(f["best_median"]), "d": epoch(f["best_target"])}
    targets = {}
    for b in manual_bets:
        if b.get("status", "open") == "open" and b.get("item_id") and b.get("target_copper"):
            targets[int(b["item_id"])] = {"t": int(b["target_copper"]), "d": epoch(str(b.get("target_date"))) if b.get("target_date") else 0,
                                          "k": b.get("kind", "manual"), "id": str(b.get("id", ""))}
    for b in auto_bets:
        if b.get("status", "open") == "open" and b.get("item"):
            targets.setdefault(int(b["item"]), {"t": int(b["target"]), "d": epoch(b["target_date"]), "k": b.get("kind", "auto"),
                                                "id": str(b.get("suggestion", ""))})
    inv = {}
    if inventory_rows is not None and not inventory_rows.empty:
        for item, g in inventory_rows.groupby("item"):
            where = ", ".join(f"{r.char} {r.container} {r.qty}" for r in g.itertuples())
            inv[int(item)] = {"total": int(g["qty"].sum()), "where": where[:200]}
    p = {
        "headline": plan.get("headline", ""),
        "minutes": plan.get("minutes", 0),
        "sell": [{"i": s["item"], "n": s["name"], "q": s["qty"], "p": s["price"], "w": s["why"][:120]} for s in plan.get("sell", [])],
        "buy": [{"i": b["item"], "n": b["name"], "q": b["qty"], "p": b["max_price"], "t": b["target"], "w": b["why"][:120]} for b in plan.get("buy", [])],
        "hold": [{"i": h["item"], "n": h["name"], "q": h["qty"], "w": h["why"][:120]} for h in plan.get("hold", [])],
        "wild": [{"i": w["item"], "n": w["name"], "q": w.get("qty_in_budget", w.get("qty", 0)), "p": w["entry_max"], "t": w["target"], "w": w["rationale"][:120]} for w in plan.get("wild_bets", [])[:5]],
        "alerts": [f"{a['headline']}: {a['action']}"[:200] for a in plan.get("alerts", [])],
        "farm": [{"g": prof, "i": r["item"], "n": r["name"], "a": r["advice"],
                  "p": r.get("vendor_each") if r["advice"] == "vendor" and r.get("vendor_each") else r["net_each"],
                  **({"nd": r["needs"]} if r.get("reach") is None and r.get("needs") else {})}
                 for prof, rows in ((plan.get("farm") or {}).get("gather") or {}).items() for r in rows[:3]],
        "craft": [{"i": c["item"], "n": c["name"], "pn": c["product_name"], "r": c["raw_each"], "c": c["crafted_each"], "pr": c["profession"]}
                  for c in ((plan.get("farm") or {}).get("cook_or_sell") or [])[:3]],
    }
    cap = plan.get("capital") or {}
    pm = cap.get("play_money") or {}
    if pm.get("budget") is not None:
        p["wc"] = {"b": _int(pm.get("budget")) or 0, "x": _int(pm.get("exposure")) or 0, "a": _int(pm.get("available")) or 0}
    goal = cap.get("reserve_goal") or {}
    if goal.get("name"):
        p["goal"] = {"n": str(goal["name"])[:60], "g": _int(goal.get("gold")) or 0, "pr": _num(goal.get("progress")) or 0.0}
    # items on the market we can't name yet (new in Forever): the addon asks the game client for them
    want = []
    if view is not None and not view.empty and "named" in view:
        unnamed = view[~view["named"].astype(bool)]
        if not unnamed.empty:
            value = (unnamed["mkt"].astype(float) * unnamed["qty"].astype(float)).sort_values(ascending=False)
            want = [int(i) for i in value.index[:1500]]
    data = {
        "schema": 1,
        "generated": epoch(now),
        "src": source or "",
        "want": want,
        "dataAsOf": epoch(data_ts),
        "prices": prices,
        "forecasts": forecasts,
        "targets": targets,
        "inventory": inv,
        "plan": p,
        "wagers": addon_wagers(wagers),
        "scout": addon_scout(scout),
        "arena": addon_arena(lab),
        "flips": addon_flips(flips),
    }
    data["done"], data["doneUids"] = addon_done(decided)
    return "-- Generated by wowgold (github.com/poetac/wowgold). Do not edit: the Mac sync replaces it.\nWowGoldData = " + to_lua(data) + "\n"
