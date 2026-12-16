#!/usr/bin/env python3
"""The Dec 9 raid unlock in market days, through its first full week (Dec 9 to Dec 15), on seven houses.

Question (Dec 16, 2026, the scheduled raid study): for every tag of config/priors.yaml `event_types.raid_unlock`,
what did the run-up (to market day Dec 8), the peak and the first raid week (market days Dec 9 to Dec 15) do to
prices and to supply, and what was left at the week's end; how does that compare with the priors as they stand
today (after the Dec 15 decisions on the Dec 14 event study). Write-up: research/studies/2026-12-16-raid-unlock-week.md.

This adds to research/studies/2026-12-14-raid-unlock-event.md (hourly, 24-hour bins anchored at the unlock, read to
day 4): the same control and member rules (src/wowgold/event_study.py), read on the API's daily rollups so that the
week after the unlock (to day 6) is in, and with the supply beside the price.

Data: `daily/<house>/` of the data branch (the API collector's market-day rollups; a market day starts 10:00 UTC).
Price: `min_med` (the median over the day's snapshots of the lowest listing). Supply: `qty_avg` (units listed, the
mean over the day's snapshots). A house-day counts with `hours_covered` >= 12; the others are named and left out.

Base: market days Nov 28 to Nov 30 (the first full API days; Nov 27 holds 2 hours; Nov 25-26 exist only as
Auctionator scans, another source with another price definition, so they are not mixed in). A good's path on a
house is log(price on the day / its base median) less the control's median path on that house and day; supply
likewise with log(qty). A tag's path is the median over its liquid goods; houses are replicates (es.across, the
interval widened by the design effect with rho from the days before Dec 6).

Read per tag (pooled: the mean over houses):
  runup   Dec 8 (the last day before the unlock)        peak  the highest day Dec 1..Dec 15 and its size
  wk      the mean of Dec 9..Dec 15 (the first week)    end   the mean of Dec 13..Dec 15 (what stuck)
  kept    end / peak                                     prior_end  the prior's level at day 5, less its base value

Run: WOWGOLD_DATA=/tmp/ds python research/studies/raid_unlock_week.py [--out file.json]
"""
from __future__ import annotations

import argparse
import json
import math
import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "src"))

from wowgold import event_study as es  # noqa: E402
from wowgold.universe import Universe  # noqa: E402

HOUSES = [111, 113, 114, 116, 117, 120, 124]
UNLOCK_DAY = pd.Timestamp("2026-12-09")
BASE = [pd.Timestamp(d) for d in ("2026-11-28", "2026-11-29", "2026-11-30")]
FIRST, LAST = pd.Timestamp("2026-11-28"), pd.Timestamp("2026-12-15")
MIN_HOURS = 12
OTHER_EVENTS = {"dmf_turnin", "dmf_drop", "holiday_winter_veil", "winter_veil_cooking"}


def load_daily(data: Path) -> pd.DataFrame:
    frames = []
    for h in HOUSES:
        for f in sorted((data / "daily" / str(h)).glob("2026-1[12].csv*")):
            d = pd.read_csv(f, usecols=["day", "item", "min_med", "qty_avg", "hours_covered"])
            d["house"] = h
            frames.append(d)
    d = pd.concat(frames, ignore_index=True)
    d["day"] = pd.to_datetime(d["day"])
    return d[(d.day >= FIRST) & (d.day <= LAST)]


def k(day: pd.Timestamp) -> int:
    return int((day - UNLOCK_DAY).days)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", type=Path)
    a = ap.parse_args()
    data = Path(os.environ.get("WOWGOLD_DATA", "datastore"))
    from wowgold.store import Store
    store = Store(str(data), os.environ.get("WOWGOLD_CACHE", "/tmp/wg-cache"))
    meta = store.load_items_meta()
    uni = Universe.load(REPO / "config" / "universe.yaml")
    uni.resolve(meta)
    pri = yaml.safe_load(open(REPO / "config" / "priors.yaml"))["event_types"]["raid_unlock"]["tags"]
    cal = yaml.safe_load(open(REPO / "config" / "calendar.yaml"))
    ev = next(e for e in cal["events"] if e.get("id") == "raids-dec9")
    emph = ev.get("emphasis") or {}
    start = pd.Timestamp(ev["start"])
    ru = set(pri)
    name = {int(i): (m.get("name") or "") for i, m in meta.items()}
    stack = {int(i): bool(m.get("stackable", True)) for i, m in meta.items()}
    tagc: dict[int, set] = {}

    def tg(i):
        if i not in tagc:
            tagc[i] = set(uni.tags_for(int(i), meta)) if int(i) in meta else set()
        return tagc[i]

    d = load_daily(data)
    cover = d.groupby(["house", "day"])["hours_covered"].max().unstack("day")
    bad = {(h, day) for h in cover.index for day in cover.columns if not (cover.loc[h, day] >= MIN_HOURS)}
    out = {"made": pd.Timestamp.now(tz="UTC").isoformat(timespec="minutes"), "unlock": str(start),
           "short_days": sorted(f"{h} {day.date()}" for h, day in bad),
           "hours_114": {str(day.date()): float(cover.loc[114, day]) for day in cover.columns}}
    print("unlock (config/calendar.yaml):", start, "= market day", UNLOCK_DAY.date())
    print("house-days under", MIN_HOURS, "hours (left out):", out["short_days"] or "none")
    d = d[[(h, day) not in bad for h, day in zip(d.house, d.day)]]
    d = d[(d.min_med > 0) & (d.qty_avg > 0)]
    d["k"] = d.day.map(k)
    price = d.pivot_table(index=["house", "item"], columns="k", values="min_med")
    qty = d.pivot_table(index=["house", "item"], columns="k", values="qty_avg")
    bk = [k(b) for b in BASE]
    ok = price[bk].notna().sum(axis=1) >= 2
    price, qty = price[ok], qty.reindex(price[ok].index)
    yp = np.log(price.div(price[bk].median(axis=1), axis=0))
    yq = np.log(qty.div(qty[bk].median(axis=1), axis=0))
    bq = qty[bk].median(axis=1)
    pre = [c for c in yp.columns if c < 0]

    ctrl_p, ctrl_q, nctrl = {}, {}, {}
    for h in HOUSES:
        if h not in yp.index.get_level_values(0):
            continue
        yh, bqh = yp.loc[h], bq.loc[h]
        full = yh[pre].notna().all(axis=1)
        ids = [i for i in yh.index if full.loc[i] and bqh.get(i, 0) >= es.CONTROL_MIN_QTY
               and es.control_good(meta.get(int(i)), tg(i), name.get(int(i), ""), ru | OTHER_EVENTS)]
        ctrl_p[h], ctrl_q[h], nctrl[h] = yh.loc[ids].median(), yq.loc[h].loc[ids].median(), len(ids)
    out["control_goods"] = nctrl
    out["control_path_114"] = {int(c): round(float(v), 4) for c, v in ctrl_p[114].items()}
    print("control goods a house:", nctrl)
    print("control (114), log vs base:", " ".join(f"{c}:{v:+.2f}" for c, v in ctrl_p[114].items() if c >= -8))

    def prior_level(p: dict, tag: str, x: float) -> float:
        e = float(emph.get(tag, 1.0))
        cur = es.profile_curve(p["runup"] * e, p["lead_days"], p["peak_days"], p["persist"], p["decay_days"],
                               [x] + [b + 0.5 - 23 / 24 for b in bk])
        return float(cur[0] - np.mean(cur[1:]))

    # a market day's middle is 22:00 UTC, an hour before the unlock's clock time: x = k - 1/24
    rows, tags_out = [], {}
    for tag in pri:
        paths_p, paths_q, ns = {}, {}, {}
        for h in ctrl_p:
            ids = [i for i in yp.loc[h].index if tag in tg(i)]
            ids = [i for i in ids if (bq.loc[h].get(i, 0) >= es.MEMBER_MIN_QTY if stack.get(int(i), True)
                                      else bq.loc[h].get(i, 0) >= 1)]
            ids = [i for i in ids if yp.loc[h].loc[i].reindex([-1, 0]).notna().any()]
            if len(ids) < 3:
                continue
            paths_p[h] = (yp.loc[h].loc[ids] - ctrl_p[h]).median()
            paths_q[h] = (yq.loc[h].loc[ids] - ctrl_q[h]).median()
            ns[h] = len(ids)
        if len(paths_p) < 3:
            continue
        rho = es.house_rho(paths_p, min(pre), -3)

        def read(paths, fn, rho=rho):
            return es.across([fn(s) for s in paths.values()], rho)

        def peak(s):
            w = s.reindex(range(-8, 7))
            return float(w.max())

        def peak_day(s):
            return float(s.reindex(range(-8, 7)).idxmax())

        r = {"goods_114": ns.get(114), "houses": len(paths_p), "rho": round(rho, 2) if np.isfinite(rho) else None}
        for key, fn in (("runup", lambda s: s.get(-1, np.nan)), ("peak", peak), ("peak_day", peak_day),
                        ("wk", lambda s: s.reindex(range(0, 7)).mean()),
                        ("end", lambda s: s.reindex(range(4, 7)).mean())):
            r[key] = read(paths_p, fn)
        for key, fn in (("q_runup", lambda s: s.get(-1, np.nan)), ("q_wk", lambda s: s.reindex(range(0, 7)).mean()),
                        ("q_end", lambda s: s.reindex(range(4, 7)).mean())):
            r[key] = read(paths_q, fn)
        p = pri[tag]
        r["prior"] = {kk: p[kk] for kk in ("runup", "lead_days", "peak_days", "persist", "decay_days", "sd")}
        r["prior_emphasis"] = float(emph.get(tag, 1.0))
        r["prior_runup_dec8"] = prior_level(p, tag, -1 - 1 / 24)
        r["prior_peak"] = prior_level(p, tag, p["peak_days"])
        r["prior_end"] = prior_level(p, tag, 5 - 1 / 24)
        pooled = pd.DataFrame(paths_p).median(axis=1)
        r["pooled_path"] = {int(c): round(float(v), 4) for c, v in pooled.items()}
        r["pooled_supply"] = {int(c): round(float(v), 4) for c, v in pd.DataFrame(paths_q).median(axis=1).items()}
        tags_out[tag] = r
        rows.append(tag)
    out["tags"] = tags_out

    def f(x):
        return "  n/a" if x is None or not np.isfinite(x) else f"{math.expm1(x) * 100:+.0f}%"

    def ci(s):
        if s.get("n", 0) < 3:
            return "n/a"
        return f"{f(s['mean'])} ({f(s['lo_deff'])}..{f(s['hi_deff'])})"

    print("\n== tags: mean over houses (90% widened by the design effect), against the control; prior beside")
    print(f"{'tag':<17} {'n114':>4} {'h':>2} {'Dec 8':>22} {'pk day':>6} {'peak':>6} {'week':>22} {'Dec 13-15':>22}"
          f" {'kept':>5} | {'prior: Dec 8':>8} {'peak':>6} {'end':>6} | supply Dec 8 / week / end")
    for tag in rows:
        r = tags_out[tag]
        kept = (r["end"]["mean"] / r["peak"]["mean"]) if r["peak"].get("mean", 0) > 0.02 else float("nan")
        r["kept"] = kept
        print(f"{tag:<17} {r['goods_114'] or 0:>4} {r['houses']:>2} {ci(r['runup']):>22} {r['peak_day'].get('median', np.nan):>6.0f}"
              f" {f(r['peak'].get('mean')):>6} {ci(r['wk']):>22} {ci(r['end']):>22} {kept:>5.2f} | "
              f"{f(r['prior_runup_dec8']):>8} {f(r['prior_peak']):>6} {f(r['prior_end']):>6} | "
              f"{f(r['q_runup'].get('mean'))} / {f(r['q_wk'].get('mean'))} / {f(r['q_end'].get('mean'))}")
    print("\n== pooled paths (median of houses), market days Dec 1..Dec 15")
    print(f"{'tag':<17} " + " ".join(f"{(UNLOCK_DAY + pd.Timedelta(days=c)).strftime('%d'):>5}" for c in range(-8, 7)))
    for tag in rows:
        pth = tags_out[tag]["pooled_path"]
        print(f"{tag:<17} " + " ".join(f"{f(pth.get(c)):>5}" for c in range(-8, 7)))
    # The Dec 11 alchemy hotfix, read over the week (analogs.yaml alchemy_hotfix_2026_12_11 read one day each side):
    # the goods it named against raid-tagged goods it did not name, market day Dec 10 (before) to Dec 13-15 (after).
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import raid_unlock_event as rue  # noqa: E402  (the Dec 14 study's lists of named goods)
    groups = {"herbs it cut": rue.DEC11_HERBS, "products it changed": rue.DEC11_PRODUCTS,
              "crate adds (Dark Rune, Death Lotus)": {"Dark Rune", "Death Lotus"}}
    unnamed = lambda i: bool(tg(i) & ru) and name.get(int(i), "") not in rue.HOTFIX_NAMED  # noqa: E731
    print("\n== Dec 11 hotfix over the week: Dec 13-15 less Dec 10, against raid goods it did not name"
          " (mean over houses, 90% t)")
    hot = {}
    for g, names in list(groups.items()) + [("raid goods not named (reference)", None)]:
        vals, step0, nn = [], [], []
        for h in ctrl_p:
            yh = yp.loc[h]
            ids = [i for i in yh.index if (unnamed(i) if names is None else name.get(int(i), "") in names)
                   and bq.loc[h].get(i, 0) >= (es.MEMBER_MIN_QTY if names is None else 3)]
            ref = [i for i in yh.index if unnamed(i) and bq.loc[h].get(i, 0) >= es.MEMBER_MIN_QTY]
            if not ids:
                continue
            ch = (yh.loc[ids].reindex(columns=[4, 5, 6]).mean(axis=1) - yh.loc[ids].get(1)).median()
            cr = (yh.loc[ref].reindex(columns=[4, 5, 6]).mean(axis=1) - yh.loc[ref].get(1)).median()
            st = (yh.loc[ids].get(3) - yh.loc[ids].get(1)).median() - (yh.loc[ref].get(3) - yh.loc[ref].get(1)).median()
            vals.append(ch - (cr if names is not None else 0.0))
            step0.append(st)
            nn.append(len(ids))
        s = es.across(vals, 0.0)
        s0 = es.across(step0, 0.0)
        hot[g] = {"goods_a_house": int(np.median(nn)), "week": s, "dec12": s0}
        print(f"{g:<38} n {int(np.median(nn)):>3}  Dec 12: {ci(s0):>22}  Dec 13-15: {ci(s):>22}")
    out["dec11_hotfix_week"] = hot

    # His kit in gold on house 114, market days (the Dec 14 study's assumption: a Holy priest's two nights a week)
    print("\n== the kit on 114 (8 Major Mana Potion, 4 Greater Mageblood Elixir, 4 Dark Rune, 4 Sage's Tea), gold")
    ids = {n: i for i, n in name.items() if n in rue.KIT}
    p114 = price.loc[114]
    kit = {}
    for c in sorted(p114.columns):
        tot = sum(rue.KIT[n] * p114.get(c, pd.Series(dtype=float)).get(i, np.nan) for n, i in ids.items())
        if np.isfinite(tot):
            kit[str((UNLOCK_DAY + pd.Timedelta(days=int(c))).date())] = round(tot / 1e4, 1)
    print(" ".join(f"{d[5:]}:{v}" for d, v in kit.items()))
    out["kit_114"] = kit
    if a.out:
        a.out.write_text(json.dumps(out, indent=1, default=float), encoding="utf-8")


if __name__ == "__main__":
    main()
