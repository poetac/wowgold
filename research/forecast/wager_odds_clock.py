"""The wager cards' two clocks graded on the hourly archives: settings `wagers.sim_clock` daily (one simulated look a
day, the shipped model) vs hourly (wagers.simulate_hourly: the lowest listing hour by hour with the fitted sell-out
spikes and dips), each with the legacy forecast's band and with forecast v2's band (forecast_items(model="v2") points
feed the card's spread the same way). Development houses only (111 113 116 117 120; never 114/124).

The replay is research/forecast/wager_odds.py's (read its docstring): origins every 6 h from 24 h of history, view,
drift and forecast built causally, synthetic cases like calibrate.make_cases (entry at today's lowest x1.02 or a limit
at 80/90% of the usual lowest, target x1.05..x2.0, H = 1 or 2 days), every case graded once with wager_odds.grade
(hit "touched" = the live odds check's rule, betting.paper_evaluate). Here every case gets four cards (clock x band),
on the same entry and target. Daily cards go through calibrate.calibrated_unit (the shipped maps, as wagers.build
does); hourly cards skip the maps (they were fitted on the daily clock), and their raw daily twins are kept too.

The spike model is fitted CAUSALLY for the grade: for each test house, fit_spikes.fit on the OTHER four development
houses with snapshots before --spike-until only (leave one house out and a time split). The scores are given on all
origins and on the origins at or after --spike-until (out of time and out of house).

    PYTHONPATH=src python -I research/forecast/wager_odds_clock.py --archives /tmp/arch --data /tmp/datastore \
        --out /tmp/wager_clock [--spike-until 2026-11-30T07:00Z]

Writes <out>.json and <out>.md (scores only).
"""

from __future__ import annotations

import argparse
import json
import sys
import tempfile
import time
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import fit_spikes  # noqa: E402
import wager_odds as wo  # noqa: E402

HOLDOUT = {114, 124}
DEV = (111, 113, 116, 117, 120)
VARIANTS = ("daily_legacy", "hourly_legacy", "daily_v2", "hourly_v2")
CHANCES = ("hit", "fill", "profit", "double")


def double_cut(mins: np.ndarray, times: np.ndarray, i0: int, end: np.datetime64, entry: float) -> float:
    """The card's own definition of a double: filled, and some later hour's lowest listing after the 5% cut reaches 2x
    the entry (wager_odds.grade's `double` has no cut)."""
    win = np.where((times > times[i0]) & (times <= end))[0]
    if mins[i0] <= entry:
        fpos = i0
    else:
        f = win[np.nan_to_num(mins[win], nan=np.inf) <= entry]
        if not len(f):
            return 0.0
        fpos = int(f[0])
    after = win[win > fpos]
    cur = mins[after]
    return float(np.isfinite(cur).any() and np.nanmax(cur) * 0.95 >= 2 * entry)


def run_house(house: int, archives: str, data: str, spikes: dict, horizons=(1, 2), step_h: float = 6.0,
              warmup_h: float = 24.0, per_item: int = 2, seed: int = 7, hourly_noise: str = "inherited") -> dict:
    from wowgold import backtest as bt
    from wowgold import betting, wagers
    from wowgold import calibrate as C
    from wowgold.forecast import forecast_items
    from wowgold.metadata import trusted_vendor

    if int(house) in HOLDOUT:
        raise SystemExit(f"house {house} is a holdout house")
    t0 = time.time()
    hourly = bt.load_house(house, archives, data)
    a_end = bt.archive_end(archives, house)
    only = {int(i) for i in json.loads((Path(data) / "state" / "tracked.json").read_text(encoding="utf-8")).get("items", [])}
    items = bt.select_items(hourly[hourly["ts"] <= a_end], warmup_h, 0.8, None, seed, 0.0, only)
    full = hourly[hourly["item"].isin(set(items))].reset_index(drop=True)
    del hourly
    env = bt.live_env(house, data, cache=tempfile.mkdtemp(prefix="woc_"))
    kw = wo._fc_kwargs(env)
    trusted = trusted_vendor(env.meta)
    pos = full[full["min"] > 0]
    mins_w = pos.pivot_table(index="ts", columns="item", values="min", aggfunc="last").sort_index()
    times_idx = mins_w.index
    sold_w = full.pivot_table(index="ts", columns="item", values="sold_lo", aggfunc="last").reindex(
        index=times_idx, columns=mins_w.columns)
    sure_w = (full.pivot_table(index="ts", columns="item", values="sold_sure", aggfunc="last", dropna=False)
              .reindex(index=times_idx, columns=mins_w.columns)) if "sold_sure" in full else None
    times = times_idx.tz_convert(None).to_numpy()
    last_ts = times_idx.max()
    orgs = bt.origins(full[full["ts"] <= a_end], warmup_h, step_h)
    rng = np.random.default_rng(seed * 1000 + int(house))
    col = {int(c): k for k, c in enumerate(mins_w.columns)}
    M, S = mins_w.to_numpy(float), sold_w.to_numpy(float)
    SS = sure_w.to_numpy(float) if sure_w is not None else np.full_like(M, np.nan)
    cases = []
    for now in orgs:
        hist = full[full["ts"] <= now]
        view = env.build_view(hist)
        drift = env.market_drift(now)
        now_dt = pd.Timestamp(now).to_pydatetime()
        fcs = {}
        for band, model in (("legacy", "legacy"), ("v2", "v2")):
            summ, pts = forecast_items(view, hist, env.calendar, env.priors, now_dt, env.launch, drift,
                                       **{**kw, "model": model})
            if pts is None or pts.empty:
                continue
            levels = ({int(i): float(v) for i, v in summ["level"].dropna().items() if float(v) > 0}
                      if "level" in summ else {})
            pconf = ({int(i): float(v) for i, v in summ["prior_conf"].dropna().items()}
                     if "prior_conf" in summ else {})
            fcs[band] = (pts, levels, pconf)
        if len(fcs) < 2:
            continue
        i0 = int(times_idx.get_indexer([now])[0])
        if i0 < 0:
            continue
        hz = [int(H) for H in horizons if now + pd.Timedelta(days=H) <= last_ts + pd.Timedelta(minutes=30)]
        if not hz:
            continue
        common = [int(i) for i in view.index if int(i) in col]
        for item in common:
            r = view.loc[item]
            cls = C.item_class(env.meta.get(int(item)), r.to_dict())
            if cls == "gear" and rng.random() < 0.75:
                continue
            a = betting.sell_anchor(r) or float(r["min"])
            for k in range(per_item):
                H = int(rng.choice(hz))
                if rng.random() < 0.6:
                    kind, entry = "at", float(r["min"]) * 1.02
                else:
                    kind, entry = "below", float(a) * float(rng.choice([0.8, 0.9]))
                tm = float(rng.choice(wo.TARGETS))
                bet = {"id": f"wo:{house}:{item}:{now:%m%d%H}:{k}", "kind": "swing", "item": int(item),
                       "entry_max": entry, "target": entry * tm, "target_date": (now + pd.Timedelta(days=H)).isoformat(),
                       "qty": 10}
                rec, ok = {}, True
                for band, (pts, levels, pconf) in fcs.items():
                    for clock in ("daily", "hourly"):
                        card = wagers.card_from_bet(bet, view, pts, env.meta, now_dt, trusted, pconf, None, levels,
                                                    holder=False, clock=clock, spikes=spikes,
                                                    hourly_noise=hourly_noise)
                        if not card or card["snipe"]:
                            ok = False
                            break
                        raw = dict(card["_unit"])
                        u = C.calibrated_unit(card["_unit"], card)
                        v = f"{clock}_{band}"
                        for m in CHANCES:
                            rec[f"p_{m}:{v}"] = float(u.get(f"p_{m}", 1.0 if m == "fill" else np.nan))
                            rec[f"raw_{m}:{v}"] = float(raw.get(f"p_{m}", 1.0 if m == "fill" else np.nan))
                        rec["entry"], rec["target"] = card["entry"], card["target"]
                        rec["floor"], rec["cls"] = float(card.get("floor") or 0), card["class"]
                    if not ok:
                        break
                if not ok:
                    continue
                end = np.datetime64((now + pd.Timedelta(days=H)).tz_convert(None))
                c = col[item]
                g = wo.grade(M[:, c], S[:, c], times, i0, end, float(rec["entry"]), float(rec["target"]), H,
                             rec["floor"], SS[:, c])
                if g is None:
                    continue
                y2 = double_cut(M[:, c], times, i0, end, float(rec["entry"]))
                cases.append({"house": int(house), "origin": now, "end": now + pd.Timedelta(days=H), "item": item,
                              "H": H, "kind": kind, "tm": tm, "min0": float(M[i0, c]),
                              "sold_day": float(r.get("sold_day_lo") or 0), **rec,
                              **{f"y_{k2}": v2 for k2, v2 in g.items()}, "y_double_cut": y2})
    return {"cases": pd.DataFrame(cases), "info": {"house": int(house), "items": len(items), "origins": len(orgs),
                                                   "seconds": round(time.time() - t0, 1)}}


def _worker(kw):
    houses = [h for h in DEV if h != kw["house"]]
    spikes = fit_spikes.fit(kw.pop("archives_fit"), houses, kw.pop("spike_until"))
    out = run_house(spikes=spikes, **kw)
    out["info"]["spikes"] = {"houses": spikes["houses"], "to": spikes["data_to"],
                             **{b: {"p_spike": x["spike"]["p_hour"], "hl": x["spike"]["half_life_h"]}
                                for b, x in spikes["buckets"].items()}}
    return out


GRADES = {"hit": ("y_hit", "touched (live rule)"), "hit_d": ("y_hit_d", "daily looks"),
          "fill": ("y_fill", "touched, limits only"), "profit": ("y_profit", "touched"),
          "double": ("y_double_cut", "after the cut (card's definition)"), "double_nocut": ("y_double", "no cut")}


def evaluate(df: pd.DataFrame) -> dict:
    res = {}
    for gname, (ycol, _) in GRADES.items():
        m = gname.split("_")[0]
        g = df[df["kind"] == "below"] if m == "fill" else df
        g = g.dropna(subset=[ycol])
        y = g[ycol].to_numpy(float)
        r = {"base": wo.scores(np.full(len(y), y.mean()), y)}
        for v in VARIANTS:
            r[v] = wo.scores(g[f"p_{m}:{v}"], y)
            if v.startswith("daily"):
                r[v + "_raw"] = wo.scores(g[f"raw_{m}:{v}"], y)
            r[v + "_deciles"] = wo.deciles(g[f"p_{m}:{v}"].to_numpy(float), y)
        r["ci_hourly_minus_daily_legacy"] = wo.cluster_ci(g, f"p_{m}:hourly_legacy", f"p_{m}:daily_legacy", ycol)
        r["ci_hourly_minus_daily_v2"] = wo.cluster_ci(g, f"p_{m}:hourly_v2", f"p_{m}:daily_v2", ycol)
        r["ci_hourly_v2_minus_hourly_legacy"] = wo.cluster_ci(g, f"p_{m}:hourly_v2", f"p_{m}:hourly_legacy", ycol)
        r["by_H"] = {int(H): {v: wo.scores(x[f"p_{m}:{v}"], x[ycol]) for v in ("daily_legacy", "hourly_legacy", "hourly_v2")}
                     for H, x in g.groupby("H")}
        r["by_tm"] = {str(k): {v: wo.scores(x[f"p_{m}:{v}"], x[ycol]) for v in ("daily_legacy", "hourly_legacy", "hourly_v2")}
                      for k, x in g.groupby("tm")}
        liq = pd.cut(g["sold_day"], [-1, 3, 30, np.inf], labels=["thin", "mid", "liquid"], right=False)
        r["by_liquidity"] = {str(k): {v: wo.scores(x[f"p_{m}:{v}"], x[ycol]) for v in ("daily_legacy", "hourly_legacy", "hourly_v2")}
                             for k, x in g.groupby(liq, observed=True)}
        r["by_house"] = {int(k): {v: wo.scores(x[f"p_{m}:{v}"], x[ycol]) for v in ("daily_legacy", "hourly_legacy")}
                         for k, x in g.groupby("house")}
        res[gname] = r
    return res


def _row(name, s):
    return (f"| {name} | {s.get('n', 0)} | {s.get('said', '')} | {s.get('happened', '')} | {s.get('brier', '')} | "
            f"{s.get('bss', '')} | {s.get('logloss', '')} | {s.get('logloss_base', '')} |")


def markdown(res: dict) -> str:
    L = ["# Wager odds: daily vs hourly clock, legacy vs v2 band (dev houses)", "",
         f"Cases {res['n_cases']} (test origins >= {res['config']['spike_until']}: {res['n_test']}). "
         "Spike model fitted per test house on the other four dev houses before the cut.", ""]
    for part in ("all", "test"):
        ev = res["eval"][part]
        L += [f"## {'All origins' if part == 'all' else 'Out of time: origins at or after the spike cut'}", "",
              "| chance (grade) / model | n | said | happened | Brier | BSS | log loss | ll base |",
              "|---|---|---|---|---|---|---|---|"]
        for gname, r in ev.items():
            L.append(_row(f"**{gname}** ({GRADES[gname][1]}) base rate", r["base"]))
            for v in VARIANTS:
                L.append(_row(f"{gname} {v}", r[v]))
                if v + "_raw" in r:
                    L.append(_row(f"{gname} {v} (raw, no map)", r[v + "_raw"]))
        L += ["", "Brier differences, 95% CI (house-item x origin-day bootstrap):", ""]
        for gname, r in ev.items():
            L.append(f"- {gname}: hourly-daily (legacy) {r['ci_hourly_minus_daily_legacy']}; hourly-daily (v2) "
                     f"{r['ci_hourly_minus_daily_v2']}; hourly v2 - hourly legacy {r['ci_hourly_v2_minus_hourly_legacy']}")
        for gname in ("hit", "double", "fill", "profit"):
            for v in ("daily_legacy", "hourly_legacy", "hourly_v2"):
                L += ["", f"Reliability ({part}), {gname}, {v}:", "", "| p from | to | n | said | happened |", "|---|---|---|---|---|"]
                L += [f"| {d['from']} | {d['to']} | {d['n']} | {d['said']} | {d['happened']} |" for d in ev[gname][v + "_deciles"]]
        for gname in ("hit", "double"):
            for split in ("by_H", "by_tm", "by_liquidity", "by_house"):
                L += ["", f"{gname} {split} ({part}):", "", "| group / model | n | said | happened | Brier | BSS | ll | ll base |",
                      "|---|---|---|---|---|---|---|---|"]
                for k, d in ev[gname][split].items():
                    for v, s in d.items():
                        L.append(_row(f"{k} {v}", s))
    L += ["", "Per house: " + json.dumps(res["houses"], default=str), ""]
    return "\n".join(L) + "\n"


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--archives", required=True)
    ap.add_argument("--data", required=True)
    ap.add_argument("--houses", type=int, nargs="+", default=list(DEV))
    ap.add_argument("--horizons", type=int, nargs="+", default=[1, 2])
    ap.add_argument("--spike-until", default="2026-11-30T07:00Z")
    ap.add_argument("--processes", type=int, default=4)
    ap.add_argument("--hourly-noise", choices=["inherited", "fitted"], default="inherited",
                    help="the hourly clock's wobble: the forecast band's (inherited) or the archives' (fitted)")
    ap.add_argument("--out", required=True)
    ap.add_argument("--cases", default=None)
    a = ap.parse_args(argv)
    if HOLDOUT & set(a.houses) or not set(a.houses) <= set(DEV):
        ap.error("development houses only: 111 113 116 117 120")
    jobs = [dict(house=h, archives=a.archives, archives_fit=a.archives, data=a.data, horizons=tuple(a.horizons),
                 spike_until=a.spike_until, hourly_noise=a.hourly_noise) for h in a.houses]
    if a.processes > 1 and len(jobs) > 1:
        import multiprocessing as mp
        method = "fork" if "fork" in mp.get_all_start_methods() else "spawn"   # spawn: Windows
        with mp.get_context(method).Pool(min(a.processes, len(jobs))) as pool:
            out = pool.map(_worker, jobs)
    else:
        out = [_worker(j) for j in jobs]
    df = pd.concat([o["cases"] for o in out if not o["cases"].empty], ignore_index=True)
    if a.cases:
        df.to_pickle(a.cases)
    cut = pd.Timestamp(a.spike_until)
    test = df[df["origin"] >= cut]
    res = {"config": vars(a), "houses": [o["info"] for o in out], "n_cases": int(len(df)), "n_test": int(len(test)),
           "eval": {"all": evaluate(df), "test": evaluate(test)}}
    Path(a.out + ".json").write_text(json.dumps(res, indent=1, default=str), encoding="utf-8")
    Path(a.out + ".md").write_text(markdown(res), encoding="utf-8")
    print(markdown(res)[:6000])
    return 0


if __name__ == "__main__":
    sys.exit(main())
