#!/usr/bin/env python3
"""The forecast scorecard (Dec 15, 2026): is each forecaster better than "no change" and a weekday baseline, per kind
of good and horizon, on held-out days only? Write-up: research/studies/2026-12-15-forecast-scorecard.md.

Two record sets, both out of sample by construction, scored by the same code (wowgold.forecast_scorecard.build):
  * live: the scored log of house 114 (learn/scores), v2 era only (made from 2026-12-02 09:01 UTC);
  * replay: the step-engine study's stage 1 (research/studies/step_engine.py --stage 1: legacy and v2 with today's
    settings at one origin per market day, Nov 28 to Dec 13, on the seven Normal houses, horizons +1/+3/+7/+14 d),
    with v3 (DEFAULT_OPTS) run here at each origin, calibrated only on its own earlier resolved rows (CAL_LAG).
    The base ("no change") is the 12-hour median at the origin, the actual the median within 3 h of the target.
Baselines, each fitted at a forecast day on rows resolved before it only: no_change (the base, its 10-90 band the
quantiles of the earlier resolved log changes at that horizon) and weekday (no change moved by the kind of good's
day-of-week steps, learned from earlier +1 d changes; the same as no change at +7 and +14 d).

Usage (a copy of the data branch; the stage-1 cache of the step study):
  PYTHONPATH=src python research/studies/forecast_scorecard.py rows --steps /tmp/steps_work --data /tmp/ds_card \\
      --out /tmp/card_work/replay [--jobs 2]          # v3 at every origin, one small frame per house (about 2 min)
  PYTHONPATH=src python research/studies/forecast_scorecard.py report --data /tmp/ds_card --replay /tmp/card_work/replay
Prints the tables of the write-up (aggregates only, no raw rows).
"""
from __future__ import annotations

import argparse
import json
import pickle
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

HOUSES = (114, 111, 113, 116, 117, 120, 124)
HERE = Path(__file__).resolve().parent


def house_rows(house: int, steps: str, data: str, out: str) -> str:
    sys.path.insert(0, str(HERE))
    from step_engine import run_v3
    from wowgold import backtest as bt

    dest = Path(out) / f"rows_h{house}.pkl"
    if dest.exists():
        return str(dest)
    t0 = time.time()
    with open(Path(steps) / f"stage1_h{house}.pkl", "rb") as f:
        st = pickle.load(f)
    env = bt.live_env(house, data=data, cache=str(Path(steps) / f"cache_{house}"))
    v3pts = run_v3(st, env)
    parts = []
    for rec in st["recs"]:
        now = rec["origin"]
        p = rec["points"][["item", "label", "h_days", "median", "p10", "p90", "actual"]].rename(
            columns={"median": "m_v2", "p10": "lo_v2", "p90": "hi_v2"})
        lg = rec["legacy"].rename(columns={"median": "m_legacy", "p10": "lo_legacy", "p90": "hi_legacy"})
        p = p.merge(lg, on=["item", "label"], how="left")
        v = v3pts[now][["item", "label", "median", "p10", "p90"]].rename(
            columns={"median": "m_v3", "p10": "lo_v3", "p90": "hi_v3"})
        p = p.merge(v, on=["item", "label"], how="left")
        p["base"] = rec["level12"].reindex(p["item"].astype(int)).to_numpy(float)
        tags = rec["view"]["tags"] if "tags" in rec["view"] else pd.Series(dtype=object)
        p["tags"] = [tuple(sorted(tags.get(int(i), ()) or ())) for i in p["item"]]
        p["made"] = now
        parts.append(p)
    j = pd.concat(parts, ignore_index=True)
    j = j[(j["actual"] > 0) & (j["base"] > 0)].copy()
    j["house"] = house
    j.to_pickle(dest)
    print(f"house {house}: {len(j)} rows, {time.time() - t0:.0f} s", file=sys.stderr, flush=True)
    return str(dest)


def replay_frame(replay: Path, engine: str) -> pd.DataFrame:
    """The replay rows of one engine in forecast_scorecard.build's columns."""
    parts = []
    for f in sorted(replay.glob("rows_h*.pkl")):
        j = pd.read_pickle(f)
        k = j[[f"m_{engine}", f"lo_{engine}", f"hi_{engine}"]].astype(float)
        ok = (k > 0).all(axis=1)
        j = j[ok]
        parts.append(pd.DataFrame({
            "house": j["house"].to_numpy(), "item": j["item"].astype(int).to_numpy(), "label": j["label"].to_numpy(),
            "h": j["h_days"].astype(float).to_numpy(), "made": pd.to_datetime(j["made"], utc=True).to_numpy(),
            "lm": np.log(j[f"m_{engine}"].astype(float)).to_numpy(),
            "llo": np.log(j[f"lo_{engine}"].astype(float)).to_numpy(),
            "lhi": np.log(j[f"hi_{engine}"].astype(float)).to_numpy(),
            "la": np.log(j["actual"].astype(float)).to_numpy(), "lb": np.log(j["base"].astype(float)).to_numpy(),
            "tags": j["tags"].to_numpy()}))
    df = pd.concat(parts, ignore_index=True)
    df["made"] = pd.to_datetime(df["made"], utc=True)
    df["target"] = df["made"] + pd.to_timedelta(df["h"], unit="D")
    return df


def live_rows(data: str) -> list[dict]:
    rows = []
    for f in sorted((Path(data) / "learn" / "scores").glob("*.jsonl*")):
        import gzip
        op = gzip.open if f.suffix == ".gz" else open
        with op(f, "rt", encoding="utf-8") as fh:
            rows += [json.loads(x) for x in fh if x.strip()]
    return rows


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("stage", choices=("rows", "report"))
    ap.add_argument("--steps", default="/tmp/steps_work")
    ap.add_argument("--data", required=True)
    ap.add_argument("--out", default="/tmp/card_work/replay")
    ap.add_argument("--replay", default="/tmp/card_work/replay")
    ap.add_argument("--jobs", type=int, default=1)
    a = ap.parse_args()
    if a.stage == "rows":
        Path(a.out).mkdir(parents=True, exist_ok=True)
        with ProcessPoolExecutor(max_workers=a.jobs) as ex:
            for r in ex.map(house_rows, HOUSES, [a.steps] * 7, [a.data] * 7, [a.out] * 7):
                print(r)
        return
    report(a)


def matrix(card: dict, title: str) -> None:
    """Verdict per kind of good x horizon (WIS ratio to the better baseline; the point verdict after the slash)."""
    from wowgold import forecast_scorecard as fs
    short = {fs.ADDS: "ADDS", fs.NO_EDGE: "no edge", fs.HARMS: "HARMS", fs.THIN: "thin"}
    cells = {(c["group"], c["h"]): c for c in card["cells"] + card["all"]}
    print(f"\n#### {title} ({card['rows']} rows, forecast days {card.get('first_day')} to {card.get('last_day')})\n")
    print("| kind of good | " + " | ".join(f"+{h}d" for h in fs.HORIZONS) + " |")
    print("|---|" + "---|" * len(fs.HORIZONS))
    for g in ("all",) + fs.GROUP_NAMES:
        out = []
        for h in fs.HORIZONS:
            c = cells.get((g, h))
            if not c or not c.get("n"):
                out.append("-")
                continue
            out.append(f"{short[c['verdict']]} {c.get('ratio', float('nan')):.2f} / pt {short[c['point']['verdict']]}")
        print(f"| {g} | " + " | ".join(out) + " |")


def detail(card: dict, title: str) -> None:
    print(f"\n#### {title}: errors and intervals\n")
    print("| kind | h | n | days | blocks | median abs log err fc / nc | mean abs log err fc / nc | WIS fc / nc / weekday | "
          "inside fc / nc | WIS gap x100 (90%) | point gap x100 (90%) |")
    print("|---|---|---|---|---|---|---|---|---|---|---|")
    for c in card["all"] + card["cells"]:
        if not c.get("n"):
            continue
        r = lambda d: "-" if d.get("lo") is None else f"{100 * d['diff']:+.1f} ({100 * d['lo']:+.1f} to {100 * d['hi']:+.1f})"
        print(f"| {c['group']} | +{c['h']}d | {c['n']} | {c['days']} | {c.get('blocks', '-')} | {c['mdae_fc']:.3f} / {c['mdae_nc']:.3f} | "
              f"{c['mae_fc']:.3f} / {c['mae_nc']:.3f} | {c['wis_fc']:.3f} / {c['wis_nc']:.3f} / {c['wis_ss']:.3f} | "
              f"{100 * c['cov_fc']:.0f}% / {100 * c['cov_nc']:.0f}% | {r(c)} | {r(c['point'])} |")


def dips(d, title: str) -> None:
    """Predicted move (median against the base) against the move that came, per horizon."""
    import pandas as pd
    d = d.assign(pm=d["lm"] - d["lb"], rm=d["la"] - d["lb"])
    d["bin"] = pd.cut(d["pm"], [-9, -0.10, -0.03, 0.03, 0.10, 9],
                      labels=["down >10%", "down 3-10%", "flat", "up 3-10%", "up >10%"])
    print(f"\n#### {title}: does a predicted move come?\n")
    print("| h | predicted | n | forecast days | mean predicted | mean came | median came | same direction |")
    print("|---|---|---|---|---|---|---|---|")
    for (h, b), g in d.groupby(["H", "bin"], observed=True):
        print(f"| +{h}d | {b} | {len(g)} | {g['day'].nunique()} | {g['pm'].mean():+.3f} | {g['rm'].mean():+.3f} | "
              f"{g['rm'].median():+.3f} | {100 * (np.sign(g['rm']) == np.sign(g['pm'])).mean():.0f}% |")


def report(a) -> None:
    from wowgold import forecast_scorecard as fs
    from wowgold.store import Store
    from wowgold.universe import Universe
    import tempfile

    store = Store(Path(a.data), Path(tempfile.mkdtemp(prefix="card_")))
    meta = store.load_items_meta()
    uni = Universe.load(HERE.parent.parent / "config" / "universe.yaml")
    uni.resolve(meta)
    t0 = time.time()
    live = fs.frame_from_scores(live_rows(a.data), lambda i: uni.tags_for(i, meta), model="v2", window_days=None)
    sc = fs.score_rows(fs.with_baselines(live))
    card = fs.build(None, model="v2", scored=sc)
    print(f"live v2: {len(live)} rows, card in {time.time() - t0:.2f} s")
    print(fs.edge_line(card))
    matrix(card, "Live v2, house 114 (learn/scores)")
    detail(card, "Live v2")
    dips(sc, "Live v2")
    replay = Path(a.replay)
    for eng in ("v2", "v3", "legacy"):
        df = replay_frame(replay, eng)
        df["group"] = [fs.group_of(x) for x in df["tags"]]
        sc = fs.score_rows(fs.with_baselines(df.drop(columns=["tags"])))
        c = fs.build(None, model=eng, scored=sc)
        matrix(c, f"Replay {eng}, seven houses")
        if eng != "legacy":
            detail(c, f"Replay {eng}")
        if eng == "v2":
            dips(sc, "Replay v2")
    # the Tailoring reading: cloth goods one by one in the live log
    names = {int(i): (m or {}).get("name") for i, m in meta.items()}
    print("\n#### Live v2, cloth goods one by one\n")
    print("| good | h | forecast days | mean abs % err fc / nc | median abs log err fc / nc | mean signed log err | "
          "mean predicted move |")
    print("|---|---|---|---|---|---|---|")
    for nm in ("Runecloth", "Mageweave Cloth", "Silk Cloth", "Wool Cloth", "Felcloth", "Rune Thread"):
        ids = {i for i, n in names.items() if n == nm}
        g = live[live["item"].isin(ids) & live["own"]]
        for h, gg in g.groupby("label"):
            e, ne = gg["la"] - gg["lm"], gg["la"] - gg["lb"]
            print(f"| {nm} | {h} | {len(gg)} | {100 * np.expm1(e.abs()).mean():.1f}% / {100 * np.expm1(ne.abs()).mean():.1f}% | "
                  f"{e.abs().median():.3f} / {ne.abs().median():.3f} | {e.mean():+.3f} | {(gg['lm'] - gg['lb']).mean():+.3f} |")


if __name__ == "__main__":
    main()
