#!/usr/bin/env python3
"""Red team of rounds 7-9 (Dec 15, 2026): the record's clusters on the 15 frozen cards under RECORD_RULES v1 and v2,
and how long 16 clusters take at the pace of card writing; per-card grades under v1 and v2 on random outcomes.

Write-up: research/studies/2026-12-15-redteam-rounds-7-9.md (R12-R14). Reads only research/predictions/*.yaml (the
frozen cards); no data branch. Simulated outcomes only.

Run: PYTHONPATH=src python research/studies/redteam_r79_record.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "src"))

from wowgold import predictions as pr  # noqa: E402


def future(rows: list[dict], horizons: list[int], rng, sims: int = 40) -> dict:
    """The day the record first holds MIN_CLUSTERS clusters of SCORED cards under v1 and v2 (cluster_groups as
    implemented: overlapping target windows on a shared house merge under both, a shared house and freeze day too
    under v2), when from Jan 4, 2027 a card is written on 114 at each freeze day, its horizon drawn from the frozen
    cards' (a 7-day target window ending there). Scenarios: freeze days a month x cards per freeze day."""
    from datetime import date, timedelta
    out = {}
    for per_month, per_day in ((1, 2), (2, 1), (4, 1)):
        res = {"v1": [], "v2": []}
        for _ in range(sims):
            cards = [dict(r, scored_on=pr._when(r["target_window"][1]).date() + timedelta(days=1)) for r in rows]
            d0 = date(2027, 1, 4)
            k = 0
            for m in range(36):
                for j in range(per_month):
                    fd = d0 + timedelta(days=int(30.4 * m + j * 30.4 / per_month))
                    for _c in range(per_day):
                        h = int(rng.choice(horizons))
                        end = fd + timedelta(days=h)
                        k += 1
                        cards.append({"target_window": [(end - timedelta(days=6)).isoformat(), end.isoformat()],
                                      "base_window": [fd.isoformat(), fd.isoformat()], "items": [10_000_000 + k],
                                      "houses": [114], "frozen_at": f"{fd.isoformat()}T12:00:00Z",
                                      "scored_on": end + timedelta(days=1)})
            days = [date(2027 + m // 12, m % 12 + 1, 1) for m in range(1, 60)]   # month starts
            for rules in ("v1", "v2"):
                hit = None
                for d in days:
                    live = [c for c in cards if c["scored_on"] <= d]
                    if len(pr.cluster_groups(live, rules)) >= pr.MIN_CLUSTERS:
                        hit = d
                        break
                res[rules].append(hit)
        out[f"{per_month} freeze day(s) a month, {per_day} card(s) each"] = {
            r: (str(sorted(v)[len(v) // 2]) if all(v) else f"{sum(x is None for x in v)} of {len(v)} never by 2031")
            for r, v in res.items()}
    return out


def main() -> int:
    cards = [pr.load_card(p) for p in sorted((REPO / "research" / "predictions").glob("P2026-12-*.yaml"))]
    rng = np.random.default_rng(20261215)
    rows, same = [], 0
    for c in cards:
        goods = [str(g) for g in c["target"]["goods"]]
        for _ in range(200):
            ys = {g: float(rng.normal(c["forecast"]["q50"], 0.6)) for g in goods}
            still = {g: float(rng.normal(0, 0.15)) for g in goods}
            a = {}
            for rules in ("v1", "v2"):
                pr.RECORD_RULES = rules
                a[rules] = json.dumps(pr.score_record(c, ys, still), sort_keys=True)
            pr.RECORD_RULES = "v1"
            same += a["v1"] == a["v2"]
        rows.append(pr.score_record(c, ys, still))
    out = {"cards": len(cards), "score_files_identical_under_v1_and_v2": f"{same} of {len(cards) * 200}"}
    for rules in ("v1", "v2"):
        g = pr.cluster_groups(rows, rules)
        out[rules] = {"clusters": len(g), "sizes": sorted((len(x) for x in g), reverse=True)}
    out["freeze_days"] = sorted({pr.freeze_day(r) for r in rows})
    out["houses"] = sorted({h for r in rows for h in r["houses"]})
    # 16 clusters under v2: one per (house, freeze day). At k freeze days a month (one house), 16 - current more
    # freeze days; then the last card must also be scored (its horizon).
    have = out["v2"]["clusters"]
    horizons = sorted((pr._when(c["target"]["target_window"][1]) - pr._when(c["frozen"]["at"])).days for c in cards)
    out["horizon_days_median"] = float(np.median(horizons))
    out["months_to_16_v2"] = {f"{k} freeze day(s) a month": round((pr.MIN_CLUSTERS - have) / k, 1) for k in (1, 2)}
    out["first_verdict_day"] = future(rows, horizons, rng)
    print(json.dumps(out, indent=1, default=str))
    return 0


if __name__ == "__main__":
    sys.exit(main())
