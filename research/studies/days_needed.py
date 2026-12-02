#!/usr/bin/env python3
"""How many market days each reading needs before its range can say something (research/AGENDA.md, rule 7).

The studies' 90% ranges resample whole items with the days held fixed. With two days the day is the unit that
repeats least, so this script takes the per-day readings already written in the agenda's Log and asks the plainer
question: if the next days scatter around the same mean as these did, how many days until a range built on days
alone excludes zero, until a test at 90% would find the mean four times in five, and until the range is no wider
than the width written beside each reading?

The inputs are the public per-day point estimates from the Log (Nov 28 and Nov 29); no archive is read. Two days
give one difference, so the spread itself is rough: the column "if the days scatter twice as much" shows how much
the answer leans on it. Nothing here changes a bar: Supported still needs five full days (the bars), whatever this
prints. Report only.

    PYTHONPATH=src python research/studies/days_needed.py
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))

from wowgold.research_stats import days_needed  # noqa: E402

# (id, what the number is, the unit printed, per-day readings from the Log, the range width worth having, note)
READINGS = [
    ("H7", "share of a cross-house gap closed in about 15 hours", "%", (28.0, 33.0), 10.0,
     "Nov 28 alone 28% (25% to 32%), Nov 29 alone 33% (29% to 37%)"),
    ("H5", "price change by night after the listed quantity rose 10% in the morning", "% lower", (0.8, 1.0), 0.5,
     "Nov 28 alone 0.8%; Nov 29 is not in the Log by itself: 1.0 is inferred from both days' 0.9%"),
    ("H1", "a recipe 10% dearer, in the product's price (plain)", "%", (3.4, 5.3), 2.0,
     "the plain figure; it differed by day"),
    ("H1c", "the same, noise-corrected", "%", (6.5, 6.8), 2.0, "the steady one"),
    ("B1", "share of the Alliance house's 6-hour move seen on house 114 next", "%", (5.0, 1.0), 4.0,
     "the middle 12 hours of each day"),
]


def fmt(n) -> str:
    return "more than a year" if n is None else str(n)


def main() -> None:
    print("Days needed, from the per-day readings in research/AGENDA.md's Log (90% ranges on days alone)\n")
    for rid, what, unit, per_day, width, note in READINGS:
        r = days_needed(per_day, width=width)
        wide = days_needed([r["mean"] + 2 * (v - r["mean"]) for v in per_day], width=width)
        lo, hi = r["range_now"]
        print(f"{rid}: {what}")
        print(f"  per day {', '.join(f'{v:g}' for v in per_day)} {unit} ({note})")
        print(f"  mean {r['mean']:.2f}, day-to-day spread {r['sd']:.2f}; range on days alone now {lo:.1f} to {hi:.1f}; "
              f"smallest effect two days can find: {r['mde_now']:.1f}")
        print(f"  days until the range excludes zero: {fmt(r['to_exclude_zero'])} "
              f"(if the days scatter twice as much: {fmt(wide['to_exclude_zero'])}); "
              f"until a test finds it 4 times in 5: {fmt(r['for_power'])} ({fmt(wide['for_power'])}); "
              f"until the range is {width:g} wide: {fmt(r['to_width'])} ({fmt(wide['to_width'])})\n")


if __name__ == "__main__":
    main()
