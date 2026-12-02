"""Causal walk-forward backtest of the price forecast (wowgold.backtest; the interface for variants is in its
docstring).

Example (the five development houses; never the holdout houses unless the orchestrating session says so):

    PYTHONPATH=src python -I research/forecast/backtest.py --archives /tmp/arch --data /tmp/datastore \
        --houses 111 113 116 117 120 --out /tmp/bt/baseline

writes <out>.json (scores, no raw rows) and <out>.md (the tables). Add a variant with
`--variant path/to/file.py:function[=name]` (repeatable).
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from wowgold import backtest as bt


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--archives", required=True, help="directory of h<house>_<day>.csv.gz files")
    ap.add_argument("--data", default=None, help="a copy of the data branch (metadata, daily rows, hourly extension)")
    ap.add_argument("--houses", type=int, nargs="+", default=[111, 113, 116, 117, 120])
    ap.add_argument("--horizons", type=float, nargs="+", default=list(bt.DEFAULT_HORIZONS), help="days")
    ap.add_argument("--forecasters", nargs="+", default=None, help=f"default: all built in {sorted(bt.REGISTRY)}")
    ap.add_argument("--variant", action="append", default=[], help="module:function[=name] or file.py:function[=name]")
    ap.add_argument("--step-h", type=float, default=6.0)
    ap.add_argument("--warmup-h", type=float, default=24.0)
    ap.add_argument("--min-presence", type=float, default=0.8)
    ap.add_argument("--min-sold", type=float, default=0.0, help="sales (sold_lo) needed in the warm-up hours")
    ap.add_argument("--universe", choices=["liquid", "tracked"], default="liquid",
                    help="tracked: also limit to the data branch's state/tracked.json items (the live forecast's set)")
    ap.add_argument("--max-items", type=int, default=None)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--window-h", type=float, default=1.0, help="target = median over +- this many hours")
    ap.add_argument("--target", choices=["mkt", "min"], default="mkt")
    ap.add_argument("--no-extend", action="store_true", help="do not append the data branch's later hourly rows")
    ap.add_argument("--holdout", type=int, nargs="*", default=list(bt.HOLDOUT),
                    help="houses never read as cross-house reference prices on a dev run (default: 114 124)")
    ap.add_argument("--exam", action="store_true",
                    help="the exam run that scores the holdout: its houses may be references to each other")
    ap.add_argument("--processes", type=int, default=None)
    ap.add_argument("--reps", type=int, default=400, help="bootstrap replicates")
    ap.add_argument("--out", required=True, help="output path stem: writes <out>.json and <out>.md")
    a = ap.parse_args(argv)
    if not a.exam and set(a.houses) & set(a.holdout):
        ap.error(f"houses {sorted(set(a.houses) & set(a.holdout))} are the holdout: scored only with --exam")

    res = bt.run(a.houses, a.archives, processes=a.processes, reps=a.reps, horizons=tuple(a.horizons),
                 forecasters=a.forecasters, variants=a.variant, data=a.data, extend=not a.no_extend, step_h=a.step_h,
                 warmup_h=a.warmup_h, min_presence=a.min_presence, max_items=a.max_items, seed=a.seed,
                 window_h=a.window_h, target=a.target, min_sold=a.min_sold,
                 universe=a.universe, holdout=tuple(a.holdout), exam=a.exam)
    res.pop("_rows", None)
    out = Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.with_suffix(".json").write_text(json.dumps(res, indent=1, default=str), encoding="utf-8")
    md = bt.markdown(res)
    out.with_suffix(".md").write_text(md, encoding="utf-8")
    print(md)
    print(f"{res['seconds']}s; per house: " + ", ".join(f"{i['house']}: {i['seconds']}s" for i in res["houses"]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
