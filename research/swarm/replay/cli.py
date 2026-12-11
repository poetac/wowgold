#!/usr/bin/env python3
"""The replay from the command line (research/swarm/replay/SPEC.md).

    PYTHONPATH=src python research/swarm/replay/cli.py replay --traders <file or dir> [...] --archives DIR \\
        --data /tmp/ds --out LEDGER.csv.gz [--nulls 50] [--null-holds 6,12,24] [--frozen <dir of harness models>] \\
        [--jobs 4] [--until T]
    PYTHONPATH=src python research/swarm/replay/cli.py grade --ledger LEDGER.csv.gz [...] [--tries N] [--out report.json]

`replay` runs every trader through every hour of the archives and writes the settled ledger (it refuses to overwrite
one); `--nulls N` adds N random buy and N random sell null traders at each hold of `--null-holds` (default 6,12,24).
`grade` reads one or more ledgers and prints the promotion report side by side: the random null traders (names
"null-...") of each side and HOLD set the bar of that side's candidates of that hold (the nearest hold when theirs has
none), `--tries` is the true count of variants tried (the deflated score needs it), `--archives` adds the 6-hour
outcome y (the ic). The report also prints the deflated score on daily bars and the capital each trader deploys.

`load_archives` is `harness.load` plus `sold_sure` (fills.py reads it) and one guard: a row whose lowest listing is
a placeholder price (1,000,000g or more, e.g. a lone 9,999,999,999c listing left after a sweep) is not a market and is
dropped, so neither a trader nor the fill simulator reads it as one.
"""
from __future__ import annotations

import argparse
import glob
import json
import os
import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd

_HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(_HERE), str(_HERE.parent)]

import engine  # noqa: E402
import harness as H  # noqa: E402
import stats  # noqa: E402
import trader as T  # noqa: E402

PLACEHOLDER_COPPER = 1_000_000 * 10_000   # 1,000,000 gold


def load_archives(*dirs: str, until: int | None = None) -> pd.DataFrame:
    """harness.load with sold_sure kept (NaN where the file predates it) and placeholder rows dropped."""
    parts = []
    for d in dirs:
        for p in sorted(glob.glob(os.path.join(d, "h*_*.csv.gz"))):
            m = re.search(r"h(\d+)_", os.path.basename(p))
            head = pd.read_csv(p, nrows=0).columns
            cols = H.COLS + (["sold_sure"] if "sold_sure" in head else [])
            f = pd.read_csv(p, usecols=cols)
            f["house"] = np.int16(m.group(1))
            ts = pd.to_datetime(f["ts"], utc=True).dt.tz_localize(None)
            f["t"] = ((ts - H.EPOCH).dt.total_seconds() // 3600).astype(np.int32)
            parts.append(f.drop(columns="ts"))
    if not parts:
        raise SystemExit(f"no archives in {dirs}")
    df = pd.concat(parts, ignore_index=True)
    if "sold_sure" not in df:
        df["sold_sure"] = np.nan
    df = df[(df["mkt"] > 0) & (df["min"] < PLACEHOLDER_COPPER)].drop_duplicates(["house", "item", "t"], keep="last")
    if until is not None:
        df = df[df["t"] < until]
    for c in df.columns:
        if c not in ("house", "t"):
            df[c] = df[c].astype(np.int32 if c == "item" else np.float32)
    return df.sort_values(["house", "t", "item"]).reset_index(drop=True)


def _trader_files(paths: list[str]) -> list[str]:
    out = []
    for p in paths:
        out += sorted(glob.glob(os.path.join(p, "**", "*.py"), recursive=True)) if os.path.isdir(p) else [p]
    return [p for p in out if not os.path.basename(p).startswith("_")]


def _holds(text: str | None, default: int) -> list[int]:
    """The null traders' holds from "6,12,24" (empty or None: the --hold)."""
    hs = sorted({int(x) for x in str(text or "").replace(" ", "").split(",") if x})
    if any(not 1 <= h <= 24 for h in hs):
        raise SystemExit(f"--null-holds must be hours 1..24, got {text!r}")
    return hs or [default]


def cmd_replay(a) -> None:
    traders = [T.load_trader(p) for p in _trader_files(a.traders or [])]
    for p in _trader_files(a.frozen or []):
        traders.append(T.from_score_model(p, hold=a.hold))
    if a.known:
        traders += [T.known_trader("gap", hold=a.hold), T.known_trader("rev", hold=a.hold)]
    # the luck baselines, one side each and one set per HOLD: every side of a candidate is graded against nulls of
    # that side and of its own hold (round 3: the nulls held 6 hours only). The seeds are the same at every hold, so
    # the nulls of two holds draw the same goods and differ by the hold alone.
    for h in _holds(a.null_holds, a.hold):
        traders += [T.random_trader(s, hold=h, side="buy") for s in range(a.nulls)]
        traders += [T.random_trader(s, hold=h, side="sell") for s in range(a.nulls)]
    names = [t.name for t in traders]
    dup = {n for n in names if names.count(n) > 1}
    if dup:
        raise SystemExit(f"two traders share a NAME: {sorted(dup)}")
    df = load_archives(*a.archives, until=a.until)
    static = H.load_static(a.data)
    print(f"{len(traders)} traders, {len(df):,} rows, hours {int(df.t.min())}..{int(df.t.max())}", file=sys.stderr)
    led = engine.replay(traders, df, static, capital=a.capital, max_per_house=a.max_per_house, jobs=a.jobs,
                        on_error="skip")
    path = engine.write_ledger(led, a.out, traders=traders, extra={"archives": [os.path.basename(x) for x in a.archives],
                                                                   "until": a.until})
    failed = led.attrs.get("failed")
    print(f"wrote {path}: {len(led):,} decisions" + (f"; failed: {failed}" if failed else ""))


def add_outcome(led: pd.DataFrame, archives: list[str], h: int = 6) -> pd.DataFrame:
    """The ledger with `y` (harness.outcomes: the market value's h-hour move against the house's median) for the
    rows that have one, read from the archives at grade time (the ledger carries no outcome)."""
    df = load_archives(*archives)
    o = H.outcomes(df, h)[["house", "item", "t", "y"]]
    led = led.drop(columns=["y"], errors="ignore")
    return led.merge(o, on=["house", "item", "t"], how="left")


def cmd_grade(a) -> None:
    led = pd.concat([pd.read_csv(p) for p in a.ledger], ignore_index=True)
    if a.archives:
        led = add_outcome(led, a.archives)
    nulls = sorted(n for n in led["trader"].unique() if str(n).startswith("null-"))
    rep = stats.promotion_report(led, null_traders=nulls, n_trials=a.tries, top=a.top)
    for line in rep["lines"]:
        print(line)
    tab = rep["table"].rename_axis("trader").reset_index()
    tab = tab[["side", "trader"] + [c for c in tab.columns if c not in ("side", "trader")]]
    with pd.option_context("display.width", 250, "display.max_columns", 40):
        for sd, g in tab.groupby("side", sort=False):
            print(f"\n[{sd}]")
            print(g.drop(columns="side").head(a.top).to_string(index=False))
    if a.out:
        summ = rep["summary"]
        Path(a.out).write_text(json.dumps({"lines": rep["lines"], "table": tab.to_dict("records"),
                                           "summary": summ.rename_axis("trader").reset_index().to_dict("records")},
                                          default=float, indent=1), encoding="utf-8")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("replay")
    r.add_argument("--traders", nargs="*", help="trader files or directories")
    r.add_argument("--frozen", nargs="*", help="harness score models, run through the adapter")
    r.add_argument("--known", action="store_true", help="add the two known effects as traders")
    r.add_argument("--nulls", type=int, default=50,
                   help="random null traders of each side and hold (N buy and N sell at every --null-holds)")
    r.add_argument("--null-holds", dest="null_holds", default="6,12,24",
                   help="the holds the nulls are made at, comma-separated (default 6,12,24)")
    r.add_argument("--hold", type=int, default=6, help="HOLD for adapted, known and null traders")
    r.add_argument("--archives", nargs="+", required=True)
    r.add_argument("--data", default="/tmp/ds")
    r.add_argument("--out", required=True)
    r.add_argument("--until", type=int, help="drop rows at or after this hour (t)")
    r.add_argument("--capital", type=float, default=engine.CAPITAL)
    r.add_argument("--max-per-house", dest="max_per_house", type=int, default=engine.MAX_PER_HOUSE)
    r.add_argument("--jobs", type=int, default=1)
    g = sub.add_parser("grade")
    g.add_argument("--ledger", nargs="+", required=True)
    g.add_argument("--tries", type=int, help="every variant tried, the deflated score's trial count")
    g.add_argument("--top", type=int, default=25)
    g.add_argument("--out")
    g.add_argument("--archives", nargs="*", help="archives to read the 6-hour outcome y from (for the ic)")
    a = ap.parse_args()
    {"replay": cmd_replay, "grade": cmd_grade}[a.cmd](a)


if __name__ == "__main__":
    main()
