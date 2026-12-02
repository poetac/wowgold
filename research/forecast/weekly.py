"""The forecast backtest, re-run every week on the archives as they grow, and the forward test of the frozen models.

Two modes:

* **dev** (default): the walk-forward backtest (wowgold.backtest) on the development houses 111 113 116 117 120, for
  engine (legacy), engine_v2, engine_v2_x, naive_last and naive_med24 at +0.25, 0.5, 1, 2, 3, 5 and 7 days (a horizon
  is scored only from origins whose target time the data has reached), origins every 6 hours, the tracked items, each
  origin seeing the hourly history the live run loads (`tracking.history_days_for_signals` days). Writes
  `weekly/<date>.md` and `<date>.json` (scores only, no rows) and one line in `weekly/LOG.md`. The holdout houses are
  never touched here.
* **forward** (`--forward`): houses 114 and 124 (the holdout), scored ONLY on origin market days later than the
  freeze date of each model in `frozen.json`, with that model's code and config as they were at its freeze commit
  (extracted with `git archive`; the harness of that commit, told to forecast only at those days' origins). A later
  day is held out by nature for a model frozen before it, like the swarm's later days. Every (model, house, origin
  day, horizon) is scored once, when every origin of the day has its target, and recorded in `weekly/forward.json`;
  a later run never scores it again. The exam itself (the holdout's days before the freeze) is a separate, deliberate
  run that each frozen model sits once (research/forecast/backtest.py --exam).

Archives: `--download DIR` fetches every `h<house>_<day>.csv.gz` asset of the `archive-YYYY-MM` releases into DIR (a
new or empty directory) with the token in GH_TOKEN or GITHUB_TOKEN; `--archives DIR` uses files already there.
`--data` is a copy of the data branch (tracked items, item metadata, daily rows, and the hourly rows after the
archive's end that give the last days their targets).

    python -I research/forecast/weekly.py --download /tmp/arch_wk --data datastore
    python -I research/forecast/weekly.py --archives /tmp/arch_wk --data datastore --forward

Run with `python -I` (archives are downloaded files): this script puts its own checkout's src/ first on the path.
"""

from __future__ import annotations

import argparse
import json
import math
import os
import re
import subprocess
import sys
import tempfile
import time
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
HERE = ROOT / "research" / "forecast"
OUT = HERE / "weekly"
FROZEN = HERE / "frozen.json"
DEV_HOUSES = (111, 113, 116, 117, 120)
FORWARD_HOUSES = (114, 124)
FORECASTERS = ("engine", "engine_v2", "engine_v2_x", "naive_last", "naive_med24")
HORIZONS = (0.25, 0.5, 1.0, 2.0, 3.0, 5.0, 7.0)
STEP_H = 6.0
WINDOW_H = 1.0
DAY_HOUR = 10                       # a market day starts 10:00 UTC
ASSET_RE = re.compile(r"^h(\d{3})_(\d{4}-\d{2}-\d{2})\.csv\.gz$")
TAG_RE = re.compile(r"^archive-\d{4}-\d{2}$")
MAX_ASSET = 64 * 1024 * 1024        # an archive day is ~3.5 MB; anything far bigger is not one of ours
API = "https://api.github.com"


def _use_src(src: Path) -> None:
    os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
    os.environ.setdefault("OMP_NUM_THREADS", "1")
    sys.path.insert(0, str(src))


# ------------------------------------------------------------------------------------------------ archives
def download_archives(dest: Path | str, repo: str, token: str, get=None) -> list[str]:
    """Every h<house>_<day>.csv.gz asset of the archive-YYYY-MM releases of `repo`, into `dest` (created; must be
    empty). `get` is requests.get (a stand-in in the tests). Returns the file names written."""
    if get is None:
        import requests
        get = requests.get
    dest = Path(dest)
    if dest.exists() and any(dest.iterdir()):
        raise SystemExit(f"{dest} is not empty: downloads go into a new, empty directory")
    dest.mkdir(parents=True, exist_ok=True)
    hdr = {"Authorization": f"Bearer {token}", "Accept": "application/vnd.github+json",
           "X-GitHub-Api-Version": "2022-11-28"}

    def pages(url: str):
        page = 1
        while True:
            r = get(f"{url}{'&' if '?' in url else '?'}per_page=100&page={page}", headers=hdr, timeout=(10, 60))
            r.raise_for_status()
            batch = r.json()
            if not batch:
                return
            yield from batch
            if len(batch) < 100:
                return
            page += 1

    written = []
    for rel in pages(f"{API}/repos/{repo}/releases"):
        if not TAG_RE.match(str(rel.get("tag_name") or "")):
            continue
        for a in pages(f"{API}/repos/{repo}/releases/{int(rel['id'])}/assets"):
            name = str(a.get("name") or "")
            if not ASSET_RE.match(name) or name in written:
                continue
            if int(a.get("size") or 0) > MAX_ASSET:
                print(f"skipped {name}: {a.get('size')} bytes", file=sys.stderr)
                continue
            r = get(f"{API}/repos/{repo}/releases/assets/{int(a['id'])}", timeout=(10, 300),
                    headers={**hdr, "Accept": "application/octet-stream"})
            r.raise_for_status()
            body = r.content
            if len(body) > MAX_ASSET or body[:2] != b"\x1f\x8b":
                print(f"skipped {name}: not a gzip file of a sane size", file=sys.stderr)
                continue
            tmp = dest / (name + ".part")
            tmp.write_bytes(body)
            os.replace(tmp, dest / name)
            written.append(name)
    return sorted(written)


def archive_days(archives: Path | str, house: int) -> list[str]:
    """The market days of `house` in the archive directory (one closed day per file)."""
    out = []
    for p in Path(archives).glob(f"h{int(house)}_*.csv.gz"):
        m = ASSET_RE.match(p.name)
        if m and int(m.group(1)) == int(house):
            out.append(m.group(2))
    return sorted(out)


def _last_ts(path: Path):
    import pandas as pd
    ts = pd.read_csv(path, usecols=["ts"])["ts"]
    return pd.to_datetime(ts, utc=True, format="%Y-%m-%dT%H:%MZ", errors="coerce").max()


def data_end(archives: Path | str, house: int, data: Path | str | None):
    """The last snapshot time `house` has: its last archive day, or the data branch's hourly rows after it."""
    files = sorted(Path(archives).glob(f"h{int(house)}_*.csv.gz"))
    if not files:
        return None
    end = _last_ts(files[-1])
    d = Path(data) / "hourly" / str(int(house)) if data else None
    if d is not None and d.exists():
        ext = sorted(d.glob("*/*.csv"))
        if ext:
            e = _last_ts(ext[-1])
            if e == e and e > end:
                end = e
    return end


def day_end(day: str) -> datetime:
    """When market day `day` closes (10:00 UTC the next calendar day)."""
    return datetime.combine(date.fromisoformat(day) + timedelta(days=1), datetime.min.time(),
                            tzinfo=timezone.utc) + timedelta(hours=DAY_HOUR)


# ------------------------------------------------------------------------------------------------ the forward test
def load_frozen(path: Path | str = FROZEN) -> list[dict]:
    return list((json.loads(Path(path).read_text(encoding="utf-8")) or {}).get("models") or [])


def load_ledger(path: Path | str) -> dict:
    p = Path(path)
    if not p.exists():
        return {"scored": [], "runs": []}
    led = json.loads(p.read_text(encoding="utf-8")) or {}
    led.setdefault("scored", [])
    led.setdefault("runs", [])
    return led


def _key(model: str, house: int, day: str, h: float) -> tuple:
    return (str(model), int(house), str(day), round(float(h), 4))


def scored_keys(ledger: dict) -> set[tuple]:
    return {_key(e["model"], e["house"], e["day"], e["h"]) for e in ledger.get("scored", [])}


def eligible(model: dict, houses, days_by_house: dict, end_by_house: dict, ledger: dict,
             horizons=HORIZONS) -> dict[int, dict[str, list[float]]]:
    """{house: {origin market day: [horizons]}} not scored yet for `model`: market days strictly later than its
    freeze date, closed in the archives, and every origin of the day with its target (the day's close + h within the
    target window of the data's last snapshot, the harness's own test for an origin). Nothing on or before the freeze
    date, ever."""
    frozen = str(model["frozen"])[:10]
    done = scored_keys(ledger)
    out: dict[int, dict[str, list[float]]] = {}
    for house in houses:
        end = end_by_house.get(int(house))
        if end is None:
            continue
        for day in days_by_house.get(int(house), []):
            if day <= frozen:
                continue
            hz = [float(h) for h in horizons
                  if day_end(day) + timedelta(days=float(h)) <= end + timedelta(hours=WINDOW_H)
                  and _key(model["name"], house, day, h) not in done]
            if hz:
                out.setdefault(int(house), {})[day] = hz
    return out


def frozen_tree(commit: str, dest: Path) -> Path:
    """The model's src/ and config/ as they were at `commit`, extracted into `dest` (fetched first when a shallow
    checkout does not have it)."""
    if not re.fullmatch(r"[0-9a-f]{7,40}", commit):
        raise ValueError(f"not a commit: {commit!r}")
    git = ["git", "-C", str(ROOT)]
    if subprocess.run(git + ["cat-file", "-e", f"{commit}^{{commit}}"], capture_output=True).returncode != 0:
        subprocess.run(git + ["fetch", "-q", "--depth=1", "origin", commit], check=True)
    dest.mkdir(parents=True, exist_ok=True)
    tar = dest / "tree.tar"
    with open(tar, "wb") as f:
        subprocess.run(git + ["archive", "--format=tar", commit, "src", "config"], check=True, stdout=f)
    subprocess.run(["tar", "-xf", str(tar), "-C", str(dest)], check=True)
    tar.unlink()
    return dest


def _worker(spec_path: str) -> int:
    """Runs in a child process with the frozen tree's src/ first on the path: walks one house, forecasting only at
    the origins of the listed market days, and writes the rows as csv (a scratch file, never committed)."""
    spec = json.loads(Path(spec_path).read_text(encoding="utf-8"))
    src = Path(spec["src"]).resolve()
    _use_src(src)
    import pandas as pd
    import wowgold
    from wowgold import backtest as fb
    if not Path(wowgold.__file__).resolve().is_relative_to(src):
        raise SystemExit(f"the frozen tree was not imported: {wowgold.__file__}")
    days = set(spec["days"])
    walk = fb.origins
    fb.origins = lambda *a, **k: [o for o in walk(*a, **k) if fb.market_day(o) in days]
    hd = spec.get("history_days")
    if hd is not None:
        def windowed(fn):
            def g(hist, view, now, horizons, env):
                return fn(hist[hist["ts"] >= now.floor("D") - pd.Timedelta(days=float(hd))], view, now, horizons, env)
            return g
        for name in list(fb.REGISTRY):
            fb.REGISTRY[name] = windowed(fb.REGISTRY[name])
    res = fb.run_house(int(spec["house"]), spec["archives"], horizons=tuple(spec["horizons"]),
                       forecasters=list(spec["forecasters"]), data=spec["data"], step_h=STEP_H, window_h=WINDOW_H,
                       universe="tracked", exam=True)
    rows = res["rows"]
    if not rows.empty:
        rows = rows[rows["day"].isin(days)]
    rows.to_csv(spec["out"], index=False)
    Path(spec["out"] + ".info.json").write_text(json.dumps(res["info"], default=str), encoding="utf-8")
    return 0


def run_frozen(model: dict, plan: dict[int, dict[str, list[float]]], archives, data, history_days, tmp: Path):
    """Rows of the frozen model's forecasters (and the baselines) on the planned days, one child process per house."""
    import pandas as pd
    tree = frozen_tree(model["commit"], tmp / "tree")
    procs, outs = [], []
    fcs = list(dict.fromkeys(list(model["forecasters"]) + list(model.get("baselines") or [])))
    for house, days in plan.items():
        out = str(tmp / f"rows_{house}.csv")
        spec = {"src": str(tree / "src"), "house": house, "days": sorted(days), "archives": str(archives),
                "data": str(data), "forecasters": fcs,
                "horizons": sorted({h for hz in days.values() for h in hz}), "history_days": history_days,
                "out": out}
        sp = tmp / f"spec_{house}.json"
        sp.write_text(json.dumps(spec), encoding="utf-8")
        procs.append(subprocess.Popen([sys.executable, "-I", str(Path(__file__).resolve()), "_worker", str(sp)],
                                      cwd=str(tmp)))
        outs.append((house, out))
    if any(p.wait() != 0 for p in procs):
        raise SystemExit("a forward worker failed")
    frames, infos = [], []
    for house, out in outs:
        f = pd.read_csv(out)
        if not f.empty:
            f["origin"] = pd.to_datetime(f["origin"], utc=True)
            frames.append(f)
        infos.append(json.loads(Path(out + ".info.json").read_text(encoding="utf-8")))
    rows = pd.concat(frames, ignore_index=True) if frames else pd.DataFrame()
    return rows, infos


def keep_planned(rows, plan: dict[int, dict[str, list[float]]], frozen_date: str):
    """Only the planned (house, day, horizon) rows; refuses any row on or before the freeze date."""
    if rows is None or rows.empty:
        return rows
    ok = {(int(hs), d, round(float(h), 4)) for hs, days in plan.items() for d, hz in days.items() for h in hz}
    k = list(zip(rows["house"].astype(int), rows["day"].astype(str), rows["h"].astype(float).round(4)))
    rows = rows[[x in ok for x in k]].reset_index(drop=True)
    if not rows.empty and (rows["day"].astype(str) <= str(frozen_date)[:10]).any():
        raise SystemExit("a forward row falls on or before the freeze date: refusing to score it")
    return rows


def day_summaries(rows, bt, ref: str = "naive_last") -> list[dict]:
    """One entry per (house, origin day, horizon): each forecaster's scores, with the sums that pool across days
    (paired |error| against naive_last, CRPS and coverage counts)."""
    import numpy as np
    r = bt._errors(rows)
    out = []
    for (house, day, h), g in r.groupby(["house", "day", "h"], sort=True):
        refr = g[g["forecaster"] == ref]
        fc = {}
        for f, gg in g.groupby("forecaster", sort=False):
            s = bt._summ(gg, refr if f != ref else None)
            k = ["house", "origin", "item", "h"]
            j = gg[k + ["ae"]].merge(refr[k + ["ae"]], on=k, suffixes=("", "_ref"))
            s["sum_ae"] = round(float(gg["ae"].sum()), 4)
            s["sum_ae_paired"] = round(float(j["ae"].sum()), 4)
            s["sum_ae_ref"] = round(float(j["ae_ref"].sum()), 4)
            c = gg["cov"].dropna()
            s["sum_cov"] = int(c.sum())
            s["sum_crps"] = round(float(np.nansum(gg["crps"])), 4)
            fc[str(f)] = s
        out.append({"house": int(house), "day": str(day), "h": float(h), "forecasters": fc})
    return out


def pooled_from_ledger(ledger: dict, model: str) -> list[dict]:
    """Every scored day of `model` so far, pooled per forecaster and horizon from the sums (means, not medians)."""
    acc: dict[tuple, dict] = {}
    for e in ledger.get("scored", []):
        if e["model"] != model:
            continue
        for f, s in e["forecasters"].items():
            a = acc.setdefault((float(e["h"]), f), {"n": 0, "sum_ae": 0.0, "pa": 0.0, "pr": 0.0, "n_int": 0,
                                                    "cov": 0, "crps": 0.0, "days": set()})
            a["n"] += s["n"]
            a["sum_ae"] += s["sum_ae"]
            a["pa"] += s.get("sum_ae_paired", 0.0)
            a["pr"] += s.get("sum_ae_ref", 0.0)
            a["n_int"] += s.get("n_int", 0)
            a["cov"] += s.get("sum_cov", 0)
            a["crps"] += s.get("sum_crps", 0.0)
            a["days"].add((e["house"], e["day"]))
    out = []
    for (h, f), a in sorted(acc.items()):
        out.append({"h": h, "forecaster": f, "house_days": len(a["days"]), "n": a["n"],
                    "mae": round(a["sum_ae"] / a["n"], 4) if a["n"] else None,
                    "mae_skill": round(1 - a["pa"] / a["pr"], 4) if a["pr"] > 0 and f != "naive_last" else None,
                    "coverage": round(a["cov"] / a["n_int"], 3) if a["n_int"] else None,
                    "crps": round(a["crps"] / a["n_int"], 4) if a["n_int"] else None})
    return out


def _f(v, nd=3):
    return "" if v is None or (isinstance(v, float) and not math.isfinite(v)) else (
        f"{v:.{nd}f}" if isinstance(v, float) else str(v))


def forward(archives, data, out_dir: Path, today: str, history_days, frozen_path=FROZEN, reps: int = 400,
            runner=None) -> dict:
    """The forward test of every frozen model. `runner` replaces run_frozen in the tests."""
    import wowgold.backtest as bt
    out_dir.mkdir(parents=True, exist_ok=True)
    lpath = out_dir / "forward.json"
    ledger = load_ledger(lpath)
    days = {h: archive_days(archives, h) for h in FORWARD_HOUSES}
    ends = {h: data_end(archives, h, data) for h in FORWARD_HOUSES}
    summary = {"date": today, "models": []}
    md = [f"# Forward test, {today}", "",
          "Houses 114 and 124 (the holdout), scored only on origin market days later than each model's freeze, with "
          "the model's code at its freeze commit. Each (model, house, day, horizon) is scored once (forward.json).", ""]
    log_lines = []
    runner = runner or run_frozen
    for model in load_frozen(frozen_path):
        plan = eligible(model, FORWARD_HOUSES, days, ends, ledger)
        last = {h: (d[-1] if d else None) for h, d in days.items()}
        ends_s = {h: (e.strftime("%Y-%m-%dT%H:%MZ") if e is not None else None) for h, e in ends.items()}
        info = {"model": model["name"], "commit": model["commit"], "frozen": model["frozen"],
                "archive_last_day": last, "data_end": ends_s,
                "planned": {str(h): {d: hz for d, hz in v.items()} for h, v in plan.items()}}
        if not plan:
            info["scored"] = 0
            md += [f"## {model['name']} (frozen {model['frozen']}, {model['commit'][:8]})", "",
                   f"No origin day later than {model['frozen']} has its targets yet (last archive day per house "
                   f"{last}; data ends {ends_s}).", ""]
            log_lines.append(f"- {today} forward {model['name']}: nothing to score (no closed origin day after "
                             f"{model['frozen']} with its targets; archives end {max(v for v in last.values() if v) if any(last.values()) else 'n/a'})")
            summary["models"].append(info)
            continue
        with tempfile.TemporaryDirectory(prefix="wowgold_fwd_") as tmp:
            rows, infos = runner(model, plan, archives, data, history_days, Path(tmp))
        rows = keep_planned(rows, plan, model["frozen"])
        if rows is None or rows.empty:
            info["scored"] = 0
            log_lines.append(f"- {today} forward {model['name']}: planned {sum(len(v) for v in plan.values())} "
                             "house-days, no rows came back (nothing recorded)")
            summary["models"].append(info)
            continue
        entries = day_summaries(rows, bt)
        stamp = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%MZ")
        done = scored_keys(ledger)
        new = []
        for e in entries:
            k = _key(model["name"], e["house"], e["day"], e["h"])
            if k in done:
                raise SystemExit(f"{k} is already scored: a forward day is never scored twice")
            new.append({"model": model["name"], "commit": model["commit"], "scored_at": stamp, **e})
        ledger["scored"].extend(new)
        ledger["runs"].append({"date": today, "model": model["name"], "entries": len(new)})
        sc = bt.score(rows, reps=reps)
        res = {"config": {"houses": sorted(plan), "horizons": sorted({e["h"] for e in entries}), "step_h": STEP_H,
                          "window_h": WINDOW_H, "target": "mkt", "universe": "tracked", "forward": model["name"]},
               "houses": infos, "scores": sc}
        info["scored"] = len(new)
        info["scores"] = sc
        pooled = pooled_from_ledger(ledger, model["name"])
        info["pooled_all_days"] = pooled
        md += [f"## {model['name']} (frozen {model['frozen']}, {model['commit'][:8]})", "",
               "Newly scored: " + ", ".join(f"{e['house']} {e['day']} +{e['h']:g}d" for e in entries), "",
               "### Every forward day so far (pooled from forward.json; means, so MAE skill not median skill)", "",
               "| h | forecaster | house-days | n | MAE | MAE skill vs naive_last | coverage | CRPS |",
               "|---|---|---|---|---|---|---|---|"]
        md += [f"| {p['h']:g} | {p['forecaster']} | {p['house_days']} | {p['n']} | {_f(p['mae'])} | "
               f"{_f(p['mae_skill'])} | {_f(p['coverage'])} | {_f(p['crps'], 4)} |" for p in pooled]
        md += ["", "### This run's rows", "", bt.markdown(res).split("\n", 2)[2]]
        main_f = model["forecasters"][0]
        bits = []
        for p in pooled:
            if p["forecaster"] == main_f:
                bits.append(f"+{p['h']:g}d MAE skill {_f(p['mae_skill'])} ({p['house_days']} house-days)")
        log_lines.append(f"- {today} forward {model['name']}: scored {len(new)} (house, day, horizon); "
                         f"{main_f} so far: " + "; ".join(bits))
        summary["models"].append(info)
    ledger_text = json.dumps(ledger, indent=1, default=str)
    lpath.write_text(ledger_text + "\n", encoding="utf-8")
    if any(m.get("scored") for m in summary["models"]):
        p = _free(out_dir / f"{today}-forward.md")
        p.write_text("\n".join(md) + "\n", encoding="utf-8")
        p.with_suffix(".json").write_text(json.dumps(summary, indent=1, default=str) + "\n", encoding="utf-8")
        summary["report"] = p.name
    _log(out_dir, log_lines)
    summary["log"] = log_lines
    return summary


def _free(p: Path) -> Path:
    """`p`, or p-2, p-3... when a report of that name exists (a forward report is never overwritten)."""
    if not p.exists() and not p.with_suffix(".json").exists():
        return p
    i = 2
    while True:
        q = p.with_name(f"{p.stem}-{i}{p.suffix}")
        if not q.exists() and not q.with_suffix(".json").exists():
            return q
        i += 1


def _log(out_dir: Path, lines: list[str]) -> None:
    if not lines:
        return
    p = out_dir / "LOG.md"
    head = "" if p.exists() else ("# Weekly forecast backtest: one line per run\n\n"
                                  "dev = houses 111 113 116 117 120 (miss = median |error|; skill vs naive_last "
                                  "[95% CI]); forward = houses 114 and 124 on days after a model's freeze "
                                  "(forward.json).\n\n")
    with open(p, "a", encoding="utf-8") as f:
        f.write(head + "\n".join(lines) + "\n")


# ------------------------------------------------------------------------------------------------ dev
ROW_BUDGET = 5_000_000      # scored rows held at once: 15M (a month, every tracked item) peaked at 8.9 GB in scoring
MIN_ITEMS = 150


def item_cap(n_days: int, n_houses: int, budget: int = ROW_BUDGET, horizons=HORIZONS,
             forecasters=FORECASTERS) -> int | None:
    """Items per house that keep the scored rows within `budget` (origins every 6 h over `n_days` archive days, every
    horizon and forecaster), or None when every tracked item fits (about 1,100 per house). The sample is fixed by
    the seed, so the same items come back week after week while they stay liquid."""
    origins = max(int(n_days * 24 / STEP_H), 1)
    cap = int(budget / max(n_houses * origins * len(horizons) * len(forecasters), 1))
    return None if cap >= 1500 else max(cap, MIN_ITEMS)


def dev(archives, data, out_dir: Path, today: str, history_days, processes: int | None = None,
        reps: int = 400, houses=DEV_HOUSES, horizons=HORIZONS, forecasters=FORECASTERS,
        budget: int = ROW_BUDGET) -> dict:
    import wowgold.backtest as bt
    if set(houses) & set(bt.HOLDOUT):
        raise SystemExit(f"houses {sorted(set(houses) & set(bt.HOLDOUT))} are the holdout: never on a dev run")
    t0 = time.time()
    n_days = max((len(archive_days(archives, h)) for h in houses), default=0)
    cap = item_cap(n_days, len(houses), budget, horizons, forecasters)
    res = bt.run(list(houses), archives, processes=processes, reps=reps, horizons=tuple(horizons),
                 forecasters=list(forecasters), data=data, step_h=STEP_H, window_h=WINDOW_H, universe="tracked",
                 history_days=history_days, max_items=cap, seed=0)
    res.pop("_rows", None)
    sc = res["scores"]
    got = sorted({p["h"] for p in sc["pooled"]})
    missing = [h for h in horizons if float(h) not in got]
    odays = sorted({d["day"] for d in sc["by_day"]})
    res["weekly"] = {"date": today, "origin_days": odays, "horizons_scored": got, "horizons_without_targets": missing,
                     "archive_days": {str(h): archive_days(archives, h) for h in houses},
                     "history_days": history_days, "max_items": cap, "wall_seconds": round(time.time() - t0, 1)}
    out_dir.mkdir(parents=True, exist_ok=True)
    md = [f"# Weekly forecast backtest, {today} (development houses)", "",
          f"Origin market days {odays[0] if odays else '-'} to {odays[-1] if odays else '-'} ({len(odays)}); "
          f"horizons scored {', '.join(f'{h:g}' for h in got)}d"
          + (f"; no targets yet for {', '.join(f'{h:g}' for h in missing)}d" if missing else "")
          + f". History per origin: {history_days} days (the live run's window). "
          + (f"Items: a fixed random sample of {cap} tracked items per house (seed 0), to stay within "
             f"{budget:,} scored rows. " if cap else "Items: every tracked liquid item. ")
          + f"Run time {res['weekly']['wall_seconds']}s.",
          "", bt.markdown(res).split("\n", 2)[2]]
    (out_dir / f"{today}.md").write_text("\n".join(md), encoding="utf-8")
    (out_dir / f"{today}.json").write_text(json.dumps(res, indent=1, default=str) + "\n", encoding="utf-8")
    _log(out_dir, [dev_line(res)])
    return res


def dev_line(res: dict) -> str:
    """The run in one line: per horizon, engine_v2's miss and its skill vs naive_last with the bootstrap interval."""
    w, sc = res["weekly"], res["scores"]
    pooled = {(p["forecaster"], p["h"]): p for p in sc["pooled"]}
    boot = {(b["a"], b["b"], b["h"]): b for b in sc["bootstrap"]}
    bits = []
    for h in w["horizons_scored"]:
        v2, nl, lg = pooled.get(("engine_v2", h)), pooled.get(("naive_last", h)), pooled.get(("engine", h))
        if not v2 or not nl:
            continue
        b = boot.get(("engine_v2", "naive_last", h))
        ci = f" [{b['skill_ci95'][0]:+.2f}, {b['skill_ci95'][1]:+.2f}]" if b and b.get("skill_ci95") else ""
        bits.append(f"+{h:g}d v2 {v2['miss_pct']:.1f}% / last {nl['miss_pct']:.1f}%"
                    + (f" / legacy {lg['miss_pct']:.1f}%" if lg else "") + f", skill {v2.get('skill', 0):+.3f}{ci}")
    days = w["origin_days"]
    span = f"{days[0]}..{days[-1]} ({len(days)} days)" if days else "no origin days"
    tail = f"; no targets yet for +{', +'.join(f'{h:g}' for h in w['horizons_without_targets'])}d" \
        if w["horizons_without_targets"] else ""
    return f"- {w['date']} dev: origins {span}; " + "; ".join(bits) + tail + f" ([{w['date']}.md]({w['date']}.md))"


# ------------------------------------------------------------------------------------------------ main
def _history_days(repo: Path) -> int:
    from wowgold.config import load_yaml
    s = load_yaml(repo / "config" / "settings.yaml", {}) or {}
    return int(((s.get("tracking") or {}).get("history_days_for_signals")) or 21)


def main(argv: list[str] | None = None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    if argv[:1] == ["_worker"]:
        return _worker(argv[1])
    _use_src(ROOT / "src")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--archives", help="a directory of h<house>_<day>.csv.gz files already downloaded")
    g.add_argument("--download", help="download the archive releases into this new, empty directory first")
    ap.add_argument("--data", required=True, help="a copy of the data branch (read only)")
    ap.add_argument("--download-only", action="store_true", help="with --download: stop after the download")
    ap.add_argument("--forward", action="store_true", help="the forward test of the frozen models (114 and 124)")
    ap.add_argument("--date", default=datetime.now(timezone.utc).strftime("%Y-%m-%d"), help="the report's date")
    ap.add_argument("--out-dir", default=str(OUT))
    ap.add_argument("--repo", default=os.environ.get("GITHUB_REPOSITORY", "poetac/wowgold"))
    ap.add_argument("--processes", type=int, default=2, help="houses walked at once (the runner has 2 cores)")
    ap.add_argument("--reps", type=int, default=400, help="bootstrap replicates")
    ap.add_argument("--houses", type=int, nargs="+", default=list(DEV_HOUSES),
                    help="dev mode: a subset of the development houses (never 114 or 124)")
    ap.add_argument("--row-budget", type=int, default=ROW_BUDGET,
                    help="dev mode: sample items per house so the scored rows stay under this (memory)")
    ap.add_argument("--history-days", type=float, default=None,
                    help="days of hourly history per origin (default: tracking.history_days_for_signals)")
    a = ap.parse_args(argv)
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", a.date):
        ap.error("--date is YYYY-MM-DD")
    archives = a.archives
    if a.download:
        token = os.environ.get("GH_TOKEN") or os.environ.get("GITHUB_TOKEN")
        if not token:
            ap.error("--download needs GH_TOKEN or GITHUB_TOKEN")
        names = download_archives(a.download, a.repo, token)
        print(f"downloaded {len(names)} archive files into {a.download}")
        archives = a.download
        if a.download_only:
            return 0
    if not any(Path(archives).glob("h*_*.csv.gz")):
        ap.error(f"no archive files in {archives}")
    hd = a.history_days if a.history_days is not None else _history_days(ROOT)
    out_dir = Path(a.out_dir)
    if a.forward:
        s = forward(archives, a.data, out_dir, a.date, hd, reps=a.reps)
        print("\n".join(s["log"]))
    else:
        if not set(a.houses) <= set(DEV_HOUSES):
            ap.error(f"dev houses only: {list(DEV_HOUSES)}")
        res = dev(archives, a.data, out_dir, a.date, hd, processes=a.processes, reps=a.reps, houses=a.houses,
                  budget=a.row_budget)
        print(dev_line(res))
    return 0


if __name__ == "__main__":
    sys.exit(main())
