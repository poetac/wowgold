"""Dashboard data (JSON for the static site) and the addon data file (Lua)."""

from __future__ import annotations

import hashlib
import json
import math
import re
import shutil
from datetime import date, datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd

from .consumables import addon as consumables_addon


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


SW_VERSION_LINE = 'const VERSION = "dev";'


def shell_version(src: Path) -> str:
    """A short hash of every static file: the service worker's cache is named after it, so a deploy that changes the
    page, its style, script or icons installs a new cache (and deletes the old one); a data-only deploy does not."""
    h = hashlib.sha256()
    for p in sorted(q for q in Path(src).rglob("*") if q.is_file()):
        h.update(p.relative_to(src).as_posix().encode() + b"\0" + p.read_bytes() + b"\0")
    return h.hexdigest()[:12]


def copy_static(src: Path, out: Path) -> None:
    out.mkdir(parents=True, exist_ok=True)
    for p in src.rglob("*"):
        if p.is_file():
            dest = out / p.relative_to(src)
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(p, dest)
    sw = out / "sw.js"
    if sw.exists():
        text = sw.read_text(encoding="utf-8")
        if SW_VERSION_LINE in text:
            sw.write_text(text.replace(SW_VERSION_LINE, f'const VERSION = "{shell_version(src)}";', 1), encoding="utf-8")


def resets_table(root, house: int, now, view: pd.DataFrame | None, meta: dict | None, days: int = 7) -> list[dict]:
    """The last `days` of buyouts-and-relists (learn/resets/, analytics.reset_events) for the Market page, newest
    first, each with today's lowest listing beside it."""
    from pathlib import Path

    base = Path(root) / "learn" / "resets" / str(house)
    if not base.exists():
        return []
    frames = [pd.read_csv(f) for f in sorted(base.glob("*.csv"))[-2:]]
    ev = pd.concat(frames, ignore_index=True) if frames else pd.DataFrame()
    if ev.empty:
        return []
    ts = pd.to_datetime(ev["ts"], utc=True, errors="coerce")
    ev = ev.assign(when=ts)[ts >= pd.Timestamp(now).tz_convert("UTC") - pd.Timedelta(days=days)]
    out = []
    for r in ev.sort_values("when", ascending=False).itertuples(index=False):
        item = int(r.item)
        name = None
        if view is not None and not view.empty and item in view.index:
            name = view.at[item, "name"] if "name" in view.columns else None
            low = view.at[item, "min"]
        else:
            low = None
        name = name or (meta or {}).get(item, {}).get("name") or f"item {item}"
        row = {"ts": r.when.strftime("%Y-%m-%dT%H:%MZ"), "item": item, "name": name, "before": int(r.before),
               "relist": int(r.relist), "bought": int(r.bought), "now": None if low is None or pd.isna(low) else int(low)}
        for k in ("hours_to_half", "hours_to_normal"):
            v = getattr(r, k)
            row[k] = None if v is None or pd.isna(v) else float(v)
        out.append(row)
    return out


def market_table(view: pd.DataFrame, fc_summary: pd.DataFrame) -> list[dict]:
    if view is None or view.empty:
        return []
    cols = ["name", "quality", "tags", "min", "mkt", "qty", "n", "sold_day_lo", "sold_day_hi", "turnover_day", "chg_24h",
            "chg_7d", "band_pos", "b10", "b50", "b90", "vol_daily", "data_quality", "cap", "vendor_sell", "d10", "cost10",
            "peer_mkt", "peer_houses", "peer_gap"]
    v = view[[c for c in cols if c in view.columns]].copy()
    if fc_summary is not None and not fc_summary.empty:
        v = v.join(fc_summary[["best_label", "best_median", "best_target", "exp_return_best", "drivers"]], how="left")
    v = v.reset_index().rename(columns={"index": "item"})
    return v.to_dict("records")


# What the Market page (site/app.js viewMarket, and viewItem's fallback for items without a chart) reads from a row.
# Everything else stays on the item pages: market.json is the one big file a phone downloads.
MARKET_FIELDS = ("item", "name", "tags", "min", "mkt", "qty", "sold_day_lo", "turnover_day", "chg_24h", "chg_7d",
                 "band_pos", "best_median", "best_target", "exp_return_best", "peer_mkt", "peer_gap")
_WHOLE = {"min", "mkt", "qty", "best_median", "turnover_day", "sold_day_lo", "peer_mkt"}


def compact_rows(rows: list[dict], limit: int = 3000) -> list[dict]:
    """The market table for the dashboard: named or valuable items only, biggest markets first, only the fields the
    page shows, no empty fields, whole copper, forecast days as dates. Keeps the file small enough for a phone."""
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
        for k in MARKET_FIELDS:
            v = r.get(k)
            if k == "tags" and isinstance(v, (list, tuple)):
                v = [t for t in v if t != "curated"]          # every tracked item has it; the page hides it
            if v is None or (isinstance(v, (float, np.floating)) and not math.isfinite(v)) or (isinstance(v, (list, tuple, str)) and len(v) == 0):
                continue
            if k in _WHOLE and isinstance(v, (int, float, np.integer, np.floating)):
                v = int(round(float(v)))
            elif k == "best_target":
                v = str(v)[:10]                                # the page shows the day only
            elif isinstance(v, (float, np.floating)):
                v = round(float(v), 3)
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
    """Unix seconds for a date or datetime (naive values are UTC); 0 when unknown.

    A plain date (a day, no time: "2026-12-08", or a date object) is that day at 12:00 UTC, so the game shows the same
    day in any time zone from UTC-12 to UTC+11 (midnight UTC is the evening before in Phoenix)."""
    if v is None or v == "":
        return 0
    if isinstance(v, (int, float)) and not isinstance(v, bool):
        return int(v)
    if isinstance(v, datetime):
        dt = v
    elif isinstance(v, date):
        dt = datetime(v.year, v.month, v.day, 12, tzinfo=timezone.utc)
    else:
        text = str(v).strip()
        try:
            dt = datetime.fromisoformat(text.replace("Z", "+00:00"))
        except ValueError:
            return 0
        if re.fullmatch(r"\d{4}-\d{2}-\d{2}", text):
            dt = dt.replace(hour=12, tzinfo=timezone.utc)
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return int(dt.timestamp())


def _day_epoch(v) -> int:
    """A deadline day for the addon: like _epoch_utc, and a value at exactly 00:00 UTC (a day stored as a timestamp)
    also moves to 12:00 UTC, so "by Dec 8" never shows as Dec 7 in game."""
    t = _epoch_utc(v)
    if t and t % 86400 == 0:
        t += 43200
    return t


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
             "t": _int(c.get("target")) or 0, "by": _day_epoch(c.get("by")), "up": _int(c.get("upside")) or 0,
             "dn": -abs(_int(c.get("downside")) or 0), "ev": _int(c.get("ev")) or 0,
             "w": whole_sentences(c.get("why"), 220), "src": str(c.get("source") or "")[:60]}
        for key, src in (("f", "floor"), ("st", "stop")):
            v = _int(c.get(src))
            if v:
                w[key] = v
        held = c.get("held")
        mine = isinstance(held, dict) and (_int(held.get("qty")) or 0) > 0
        # on a card for something he holds the chance is the holder's (the price gets to the target from today's
        # price); the card's own "a new buy at its entry fills and hits" falls as the price climbs toward the target
        ph = _num(c.get("p_reach")) if mine and _num(c.get("p_reach")) is not None else _num(c.get("p_hit"))
        if ph is not None:
            w["ph"] = round(min(1.0, max(0.0, ph)), 3)
        if c.get("risk"):
            w["r"] = str(c["risk"])
        if c.get("trust") is not None and _int(c.get("trust")) is not None:
            w["tr"] = _int(c["trust"])
        if c.get("decision") in ("placed", "skipped"):  # decided anywhere (Discord, the addon), even under an older id
            w["dc"] = "place" if c["decision"] == "placed" else "skip"
        if mine:
            # he already holds a wager on this item: the card is today's estimate for it, not one to place again
            w["hq"], w["hc"] = _int(held["qty"]), _int(held.get("cost")) or 0
        for key, src in (("pp", "p_profit"), ("pd", "p_double"), ("pv", "p_half"), ("pf", "p_fill"), ("pg", "p_hit_given_fill")):
            if mine and key in ("pf", "pg"):
                continue                            # "not on offer now" is about a buy he has no need to make
            v = _num(c.get(src))
            if v is not None:
                w[key] = round(min(1.0, max(0.0, v)), 3)
        db = _int(c.get("downside_if_bought"))
        if db is not None:
            w["db"] = -abs(db)                      # a bad week once you've bought: <= 0
        an = _int(c.get("anchor"))
        if an:
            w["an"] = an                            # the price the card reads the market at (today's lowest, robustly)
        if c.get("small"):
            w["sm"] = True                          # a stake too small to be worth the trip
        if c.get("untested"):
            w["ut"] = _int(c.get("graded_horizon")) or 5   # odds untested past this many days (docs/MODEL.md)
        if c.get("per") == "unit":
            w["pu"] = True                          # no stake: the gold numbers are for one unit
        evs = [str(e)[:40] for e in (c.get("events") or []) if e][:3]
        if evs:
            w["evs"] = evs
        out.append(w)
    return out[:limit]


def addon_mine(book, limit: int = 40) -> list[dict]:
    """The owner's real wagers (ledger.bet_book rows) in the addon's compact keys: i item, n name, q held, qb bought,
    c cost of what is held, o 1 open / 0 settled, now lowest listing, g gain if sold now, be break-even, t/by/ph the
    card's target, day and chance, tm "p" (the card he placed, terms at the click) or "l" (linked to a suggestion),
    sq/sn/rz units sold, their net and the result, un units gone unsold, im/mb units in the mail and its last day."""
    out = []
    for r in book or []:
        if not isinstance(r, dict) or _int(r.get("item")) is None:
            continue
        m = {"i": _int(r["item"]), "n": str(r.get("name") or "")[:60], "q": _int(r.get("qty")) or 0,
             "qb": _int(r.get("qty_bought")) or 0, "c": _int(r.get("cost")) or 0, "o": 1 if r.get("open") else 0,
             "tm": "p" if r.get("terms") == "placed" else "l"}
        for key, src in (("now", "now"), ("g", "gain"), ("be", "breakeven"), ("t", "target"), ("sq", "sold_qty"),
                         ("sn", "sold_net"), ("rz", "realized"), ("un", "unaccounted"), ("im", "in_mail")):
            v = _int(r.get(src))
            if v is not None:
                m[key] = v
        ph = _num(r.get("p_hit"))
        if ph is not None:
            m["ph"] = round(min(1.0, max(0.0, ph)), 3)
        for key, src in (("by", "by"), ("mb", "mail_by")):
            if r.get(src) and _day_epoch(r[src]):
                m[key] = _day_epoch(r[src])
        out.append(m)
    return out[:limit]


def addon_next10(n10) -> dict:
    """"Your next 10 minutes" for the Quest Log's first section: {m: minutes, steps: [{k: kind, t: title, d: detail,
    m: minutes, g: gold, items: [{i, n, q, p}]}], riding: {g: goal, h: have (copper), e: days to go, p: gold a day,
    e10, e50, e90: P10/P50/P90 days to riding, lv: P50 days to the level riding needs (0 once there)},
    lv: {l: level, t: target level, b: by ("YYYY-MM-DD"), p: levels a day x100, n: levels a day the date needs x100,
    e: days to the target at his pace, d: days left to `b`, o: 1 on track / 0 behind},
    gd: {h: gold now (copper), w: change this week (copper), p: copper a day, s: the day the week counts from}}.
    The goal meters (lv, gd) are there once no reserve goal is open; a key is left out when unknown."""
    if not isinstance(n10, dict):
        return {}
    steps = []
    for st in (n10.get("steps") or [])[:5]:
        if not isinstance(st, dict) or not st.get("title"):
            continue
        e = {"k": str(st.get("kind") or "")[:12], "t": " ".join(str(st["title"]).split())[:140],
             "d": whole_sentences(" ".join(str(st.get("detail") or "").split()), 320)}
        m, g = _int(st.get("minutes")), _int(st.get("gold"))
        if m:
            e["m"] = m
        if g is not None:
            e["g"] = g
        items = []
        for it in (st.get("items") or [])[:12]:
            if isinstance(it, dict) and _int(it.get("item")) is not None:
                items.append({"i": _int(it["item"]), "n": str(it.get("name") or "")[:60], "q": _int(it.get("qty")) or 0,
                              "p": _int(it.get("price")) or 0})
        if items:
            e["items"] = items
        steps.append(e)
    out = {"m": _int(n10.get("minutes")) or 0, "steps": steps}
    r = n10.get("riding")
    if isinstance(r, dict):
        rr = {}
        for key, src in (("g", "goal"), ("h", "have"), ("p", "pace_day")):
            v = _int(r.get(src))
            if v is not None:
                rr[key] = v
        eta = _num(r.get("eta_days"))
        if eta is not None:
            rr["e"] = round(eta, 1)
        # the riding outlook (riding.py): P10/P50/P90 days to riding and the P50 days to the level it needs; a key is
        # left out when unknown or later than the outlook's horizon (a year)
        o = r.get("outlook") if isinstance(r.get("outlook"), dict) else {}
        for key, src in (("e10", "p10"), ("e50", "p50"), ("e90", "p90")):
            v = _int(o.get(src))
            if v is not None:
                rr[key] = v
        lv = _int((o.get("level") or {}).get("p50")) if isinstance(o.get("level"), dict) else None
        if lv is not None:
            rr["lv"] = lv
        if rr:
            out["riding"] = rr
    lv = n10.get("leveling")
    if isinstance(lv, dict) and _int(lv.get("level")) is not None:
        m = {"l": _int(lv["level"])}
        for key, src in (("t", "target"), ("d", "days_left"), ("e", "eta_days")):
            if _int(lv.get(src)) is not None:
                m[key] = _int(lv[src])
        for key, src in (("p", "pace_day"), ("n", "need_day")):
            v = _num(lv.get(src))
            if v is not None:
                m[key] = int(round(v * 100))
        if lv.get("by") and re.fullmatch(r"\d{4}-\d{2}-\d{2}", str(lv["by"])):
            m["b"] = str(lv["by"])
        if isinstance(lv.get("on_track"), bool):
            m["o"] = 1 if lv["on_track"] else 0
        hrs = lv.get("hours") if isinstance(lv.get("hours"), dict) else {}
        if _num(hrs.get("left")) is not None and lv.get("basis") == "hours":
            m["h"] = int(round(_num(hrs["left"])))                       # hours of play left
            wk = hrs.get("week") or []
            if len(wk) == 3 and _num(wk[1]) is not None:
                m["w"] = int(round(_num(wk[1])))                         # at this many hours a week
            if _int(hrs.get("xp_hour")) is not None:
                m["x"] = _int(hrs["xp_hour"])                            # XP an hour
            m["m"] = 1 if hrs.get("rate") in ("measured", "played") else 0  # his own rate, or the guide's
        out["lv"] = m
    gd = n10.get("gold")
    if isinstance(gd, dict) and _int(gd.get("have")) is not None:
        m = {"h": _int(gd["have"]), "w": _int(gd.get("week")) or 0}
        if _int(gd.get("pace_day")) is not None:
            m["p"] = _int(gd["pace_day"])
        if gd.get("since") and re.fullmatch(r"\d{4}-\d{2}-\d{2}", str(gd["since"])):
            m["s"] = str(gd["since"])
        out["gd"] = m
    return out if (steps or out.get("riding") or out.get("lv") or out.get("gd")) else {}


def addon_scout(findings, limit: int = 20) -> list[dict]:
    """Scout report findings still waiting for a decision: {id, t: title, s: summary, c: the exact config changes
    (research.patch_summary, up to 4 lines)}, so accepting in the game shows what it changes, as Discord does."""
    from .research import patch_summary

    if isinstance(findings, dict):
        findings = findings.get("findings")
    out = []
    for f in findings or []:
        if not isinstance(f, dict) or not f.get("id") or f.get("status") not in (None, "pending"):
            continue
        row = {"id": str(f["id"]), "t": str(f.get("title") or f["id"])[:120], "s": whole_sentences(" ".join(str(f.get("summary") or "").split()), 300)}
        ops = [op for op in (f.get("patch") or []) if isinstance(op, dict) and op.get("op") != "note"]
        if ops:
            lines = [patch_summary(op)[:140] for op in ops[:4]]
            if len(ops) > 4:
                lines.append(f"…and {len(ops) - 4} more")
            row["c"] = lines
        out.append(row)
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
    if lab.get("status") == "waiting" and lab.get("why"):
        out["why"] = str(lab["why"])[:200]
    luck = lab.get("luck") if isinstance(lab.get("luck"), dict) else {}
    murloc = _num(lab.get("murloc") if lab.get("murloc") is not None else luck.get("p95"))
    if murloc is not None:
        out["murloc"] = round(murloc, 3)
    season = lab.get("season") if lab.get("season") is not None else lab.get("generation")
    if _int(season) is not None:
        out["season"] = _int(season)
    return out


def addon_flip_watch(fw, limit: int = 40) -> dict:
    """The flip watch list for "Search flips" (flipwatch.watch_list): fw = [{i, n, v: merchant price, r: share of
    looks it was under the floor, g: usual profit, k: times seen, c: usual cheapest}], fwc = {mp: min profit, m: margin},
    fwr = the experiment so far {b: units bought, s: sold, p: profit, d: since}."""
    if not isinstance(fw, dict):
        return {}
    items = []
    for f in (fw.get("items") or [])[:limit]:
        i, v = _int(f.get("item")), _int(f.get("vendor"))
        if not i or not v or v <= 0:
            continue
        items.append({"i": i, "n": str(f.get("name") or "")[:60], "v": v, "r": round(float(f.get("rate") or 0), 3),
                      "g": _int(f.get("profit")) or 0, "k": _int(f.get("seen")) or 0, "c": _int(f.get("cheapest")) or 0})
    res = fw.get("results") or {}
    return {"fw": items, "fwc": {"mp": _int(fw.get("min_profit")) or 100, "m": float(fw.get("margin") or 0.05)},
            "fwr": {"b": _int(res.get("bought")) or 0, "s": _int(res.get("sold")) or 0, "p": _int(res.get("profit")) or 0,
                    "d": str(res.get("since") or "")}}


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
        e = {"i": _int(f["item"]), "n": str(f.get("name") or "")[:60], "v": v, "b": _int(f.get("buy_under")) or v,
             "u": _int(f.get("units")) or 0, "p": _int(f.get("profit")) or 0}
        for key, src in (("c", "cheapest"), ("l", "listings")):
            x = _int(f.get(src))
            if x:
                e[key] = x
        if f.get("seen"):
            e["at"] = _epoch_utc(f["seen"])
        out.append(e)
    out.sort(key=lambda x: -x["p"])
    return out[:limit]


def addon_vendor_check(flips_doc, inv, view, meta: dict[int, dict] | None = None, limit: int = 8000) -> list[int]:
    """Items whose merchant price the addon asks his game client for after login (WowGoldData.vc), in this order: the
    latest snapshot's flips and suspect items (a flip alert waits for his client's price, anomalies.merchant_check),
    what he holds, then every item on the market, those his client hasn't priced first (Forever's client tables don't
    list about 1,300 of them, mostly gear priced by the Classic dataset alone) and by the gold traded in each. The
    addon skips one it priced in the last 20 hours, so the first login of a day checks each about once."""
    from .metadata import vendor_trust

    meta = meta or {}
    out, seen = [], set()

    def add(i) -> None:
        i = _int(i)
        if i and i > 0 and i not in seen:
            seen.add(i)
            out.append(i)

    doc = flips_doc if isinstance(flips_doc, dict) else {}
    for key in ("flips", "suspect"):
        for f in sorted((f for f in doc.get(key) or [] if isinstance(f, dict)), key=lambda f: -(_int(f.get("profit")) or 0)):
            add(f.get("item"))
    if inv is not None and not getattr(inv, "empty", True) and "item" in inv:
        for i in inv["item"]:
            add(i)
    if view is not None and not view.empty and {"mkt", "qty"} <= set(view.columns):
        value = (pd.to_numeric(view["mkt"], errors="coerce").fillna(0)
                 * pd.to_numeric(view["qty"], errors="coerce").fillna(0)).sort_values(ascending=False, kind="stable")
        mine = [int(i) for i in value.index if vendor_trust(meta.get(int(i))) == "addon"]
        done = set(mine)
        for i in [int(i) for i in value.index if int(i) not in done] + mine:
            add(i)
    return out[:limit]


def addon_short_goal(name: str) -> str:
    """A goal's name short enough for a progress bar: "Apprentice riding + first mount (level 40)" -> "Riding (40)"."""
    low = name.lower()
    level = re.search(r"level\s*(\d+)", low)
    lvl = f" ({level.group(1)})" if level else ""
    for word, label in (("riding", "Riding"), ("mount", "Mount"), ("dual spec", "Dual spec"), ("specialization", "Dual spec")):
        if word in low:
            return label + lvl
    return re.sub(r"\s*\(.*\)\s*$", "", name)[:24] or "Goal"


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


def whole_sentences(text, n: int) -> str:
    """`text` when it fits in n characters, otherwise the whole sentences of it that do: the addon's rows have a size
    limit, and half a sentence reads as a bug in the game ("... back when it s"). A first sentence longer than n is
    cut at its last whole word before n and ends in an ellipsis."""
    text = str(text or "")
    if len(text) <= n:
        return text
    end = text.rfind(". ", 0, n + 1)
    if end > 0:
        return text[: end + 1]
    cut = text.rfind(" ", 0, n)                  # no sentence fits: end on a whole word, marked as cut
    return (text[:cut] if cut > n // 2 else text[: n - 1]).rstrip(",;:") + "…"


def addon_data(now: datetime, data_ts: datetime | None, view: pd.DataFrame, fc_summary: pd.DataFrame, plan: dict,
               manual_bets: list[dict], auto_bets: list[dict], inventory_rows: pd.DataFrame, meta: dict[int, dict],
               source: str | None = None, *, wagers=None, scout=None, lab=None, flips=None, decided=None,
               flip_watch=None, vendor_check=None, clock=None) -> str:
    """The addon's WowGold_Data.lua. Quest Log pages (all optional): `wagers` wager cards (list, or {"wagers": [...]}),
    `scout` pending research findings (list, or an update dict with "findings"), `lab` the Arena summary dict,
    `flips` merchant flips (list, or {"flips": [...]}), `decided` processed decisions ({target: action} or a list of
    {"uid", "target", "action"}), `vendor_check` the items whose merchant price the addon asks his client for
    (addon_vendor_check), `clock` the market clock (clock.build: buy, sell or neutral time by kind of good)."""
    def epoch(dt) -> int:
        if dt is None or (isinstance(dt, float) and math.isnan(dt)):
            return 0
        if isinstance(dt, pd.Timestamp):
            dt = dt.to_pydatetime()
        return _epoch_utc(dt)

    prices = {}
    if view is not None and not view.empty:
        for item, r in view.iterrows():
            # an unknown quantity (a blank cell beside a price) is left out, never a reason to lose the file
            entry = {"m": int(r["mkt"]), "n": int(r["min"]), "q": _int(r.get("qty"))}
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
                forecasts[int(item)] = {"b": int(f["best_median"]), "d": _day_epoch(f["best_target"])}
    targets = {}
    for b in manual_bets:
        if b.get("status", "open") == "open" and b.get("item_id") and b.get("target_copper"):
            targets[int(b["item_id"])] = {"t": int(b["target_copper"]), "d": _day_epoch(str(b.get("target_date"))) if b.get("target_date") else 0,
                                          "k": b.get("kind", "manual"), "id": str(b.get("id", ""))}
    for b in auto_bets:
        if b.get("status", "open") == "open" and b.get("item"):
            targets.setdefault(int(b["item"]), {"t": int(b["target"]), "d": _day_epoch(b["target_date"]), "k": b.get("kind", "auto"),
                                                "id": str(b.get("suggestion", ""))})
    inv = {}
    if inventory_rows is not None and not inventory_rows.empty:
        for item, g in inventory_rows.groupby("item"):
            where = ", ".join(f"{r.char} {r.container} {r.qty}" for r in g.itertuples())
            inv[int(item)] = {"total": int(g["qty"].sum()), "where": where[:200]}
    p = {
        "headline": plan.get("headline", ""),
        "minutes": plan.get("minutes", 0),
        # a sell line ends with how long to list and the deposit, and a wager he is closing says what it nets: 160
        # characters cut both mid-word in the game ("... back when it s")
        "sell": [dict({"i": s["item"], "n": s["name"], "q": s["qty"], "p": s["price"], "w": whole_sentences(s["why"], 480)},
                      **({"h": int(s["hours"])} if s.get("hours") else {})) for s in plan.get("sell", [])],
        "buy": [{"i": b["item"], "n": b["name"], "q": b["qty"], "p": b["max_price"], "t": b["target"], "w": b["why"][:120]}
                for b in plan.get("buy", []) if (b.get("qty") or 0) > 0],
        # a hold's warning comes after its target (the Thorium Shells line says its 1s 23c target looks out of reach
        # at character 123; the eggs name their other wager at 104): 120 characters cut both off in the game
        "hold": [{"i": h["item"], "n": h["name"], "q": h["qty"], "w": whole_sentences(h["why"], 480)} for h in plan.get("hold", [])],
        "wild": [{"i": w["item"], "n": w["name"], "q": w.get("qty", 0), "p": w.get("max_price", w.get("entry_max")), "t": w["target"],
                  "w": (w.get("why") or w.get("rationale") or "")[:120]}
                 for w in (plan.get("wild") or [])[:5] if (w.get("qty") or 0) > 0],
        "alerts": [whole_sentences(f"{a['headline']}: {a['action']}", 200) for a in plan.get("alerts", [])],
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
        paused = pm.get("paused")
        if isinstance(paused, dict) and paused.get("until"):
            # the War Chest waits for a goal: nothing is staked, the training dummy keeps learning
            name = str(paused.get("name") or paused["until"])
            p["wc"]["p"] = {"u": str(paused["until"])[:40], "n": name[:60], "g": _int(paused.get("gold")) or 0,
                            "s": re.sub(r"\s*\(.*\)\s*$", "", addon_short_goal(name)).lower()}
    bargains = []
    for b in (plan.get("bargains") or [])[:20]:
        if isinstance(b, dict) and _int(b.get("item")) is not None and (_int(b.get("profit")) or 0) > 0:
            e = {"i": _int(b["item"]), "n": str(b.get("name") or "")[:60], "u": _int(b.get("units")) or 1,
                 "b": _int(b.get("buy_under")) or 0, "us": _int(b.get("usual")) or 0, "pe": _int(b.get("profit_each")) or 0,
                 "p": _int(b.get("profit")) or 0}
            if b.get("seen") and _epoch_utc(b["seen"]):
                e["at"] = _epoch_utc(b["seen"])
            bargains.append(e)
    if bargains:
        p["bg"] = bargains
    goal = cap.get("reserve_goal") or {}
    if goal.get("name"):
        name = str(goal["name"])
        p["goal"] = {"n": name[:60], "s": addon_short_goal(name), "g": _int(goal.get("gold")) or 0,
                     "pr": _num(goal.get("progress")) or 0.0}
    n10 = addon_next10(plan.get("next10"))
    if n10:
        p["n10"] = n10
    chest = plan.get("war_chest") or {}
    if "wc" in p and _int(chest.get("staked")) is not None:
        p["wc"]["s"] = _int(chest.get("staked"))
    un = chest.get("unplaced") if isinstance(chest.get("unplaced"), dict) else None
    if "wc" in p and un and _int(un.get("buys")):
        # capital.link placed_only (F21): buys on a card's tip without Place, which the chest does not count
        p["wc"]["np"] = {"n": _int(un["buys"]), "c": _int(un.get("cost")) or 0, "d": _int(un.get("days")) or 7}
    oc = chest.get("odds_check")
    if isinstance(oc, dict) and oc.get("verdict"):
        p["oc"] = {"v": str(oc["verdict"])[:30], "g": _int(oc.get("graded")) or 0, "n": _int(oc.get("needed")) or 0}
        for key, src in (("s", "said"), ("h", "happened")):
            x = _num(oc.get(src))
            if x is not None:
                p["oc"][key] = round(x, 3)
        # the weeks the graded wagers opened in and how many it takes: "too early" then says what it waits for
        for key, src in (("w", "weeks"), ("wn", "weeks_needed")):
            if _int(oc.get(src)) is not None:
                p["oc"][key] = _int(oc.get(src))
    # items on the market we can't name yet (new in Forever): the addon asks the game client for them
    want = []
    if view is not None and not view.empty and "named" in view:
        unnamed = view[~view["named"].astype(bool)]
        if not unnamed.empty:
            value = (unnamed["mkt"].astype(float) * unnamed["qty"].astype(float)).sort_values(ascending=False)
            want = [int(i) for i in value.index[:1500]]
    # what he holds comes first: the plan named his own gear "item 12977" on the dashboard and in Discord
    held = [int(i) for i in inv if not (meta.get(int(i)) or {}).get("name")]
    want = held + [i for i in want if i not in set(held)]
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
        "mine": addon_mine(plan.get("my_wagers")),
        "scout": addon_scout(scout),
        "arena": addon_arena(lab),
        "flips": addon_flips(flips),
        "vc": [int(i) for i in vendor_check or []],
    }
    cons = consumables_addon(plan.get("consumables"))
    if cons:
        data["cons"] = cons
    from .clock import addon_clock
    ck = addon_clock(clock)
    if ck:
        data["clock"] = ck
    data.update(addon_flip_watch(flip_watch))
    data["done"], data["doneUids"] = addon_done(decided)
    return addon_file(data)


ADDON_RAW = "WowGoldDataRaw"


def addon_file(data: dict) -> str:
    """The data file as inert text: one Lua long string holding JSON, which the addon decodes with its own small JSON
    reader (no code runs). The bracket level is one the payload never contains, so the string can't be closed early."""
    payload = json.dumps(_json_safe(data), separators=(",", ":"), ensure_ascii=False, allow_nan=False)
    level = 2
    while f"]{'=' * level}]" in payload:
        level += 1
    eq = "=" * level
    return ("-- Generated by wowgold (github.com/poetac/wowgold). Do not edit: the Mac sync replaces it.\n"
            "-- Inert: a single string of JSON that Goblin Ledger decodes; nothing in it runs.\n"
            f"{ADDON_RAW} = [{eq}[{payload}]{eq}]\n")


def addon_file_is_inert(text: str) -> bool:
    """True when the text is exactly the generated shape: comment lines, then one `WowGoldDataRaw = [==[...]==]` whose
    closing bracket appears only at the end (the Mac sync can refuse anything else). The game's Lua ends a short
    comment at a carriage return too and reads `--[[...]]` as a long comment that code may follow, so neither a CR
    (or NUL) anywhere nor a comment line starting `--[` passes (mac/wowgold-sync.sh `inert` is the same check)."""
    if "\r" in text or "\x00" in text:
        return False
    m = re.fullmatch(r"(?:--(?!\[)[^\n]*\n)*" + ADDON_RAW + r" = \[(=+)\[(.*)\]\1\]\n?", text, flags=re.S)
    return bool(m) and f"]{m.group(1)}]" not in m.group(2)


def _json_safe(o):
    """Plain JSON types only (numpy scalars converted, NaN/inf dropped); unknown types raise."""
    if isinstance(o, dict):
        out = {}
        for k, v in o.items():
            if type(k).__module__ == "numpy":
                k = k.item()
            v = _json_safe(v)
            if v is not None:
                out[str(k) if not isinstance(k, bool) else str(k).lower()] = v
        return out
    if isinstance(o, (list, tuple)):
        return [_json_safe(v) for v in o if v is not None]
    if isinstance(o, (bool, np.bool_)):
        return bool(o)
    if isinstance(o, (int, np.integer)):
        return int(o)
    if isinstance(o, (float, np.floating)):
        f = float(o)
        return None if (math.isnan(f) or math.isinf(f)) else round(f, 6)
    if o is None or isinstance(o, str):
        return o
    raise TypeError(f"addon data: can't write {type(o).__name__} (convert it first)")
