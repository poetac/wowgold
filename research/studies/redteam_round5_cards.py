#!/usr/bin/env python3
"""Red team of the six round-5 prediction cards and of the record's vote (Dec 14, 2026; research/predictions/
REDTEAM-2026-12-14b.md). Derived numbers only; never edits a card.

1. Standstill on the real data: each frozen card graded as if every good had stayed at (a) the base window's last
   valid day (the grader before this red team) and (b) the last valid day closed at the freeze (`seen_until`).
2. VOID risk: per card good on its house, the share of the house's valid days (18 h+) on which the good was listed
   in 12+ snapshots, and the median units listed, Nov 28 to the last closed day; and the house's own valid-day rate.
3. Band width against what the goods already did: the 80% band (q90 - q10) beside the widest log range of the
   good's daily `min_med` on the house over the API days and the largest 7-day log change.
4. The vote's asymmetry, simulated: a forecaster with no skill beyond what he saw between the base and the freeze
   (his median is the seen level; the outcome is the seen level plus noise). His fair vote is 0. The record's vote
   (a BEAT that standing still also earns votes 0, a LOST keeps its score) and the symmetric alternative (no_change
   re-centred at the seen level) are compared.

Run: WOWGOLD_DATA=/tmp/ds_rt7 WOWGOLD_CACHE=/tmp/ds_rt7_cache python research/studies/redteam_round5_cards.py
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent.parent / "src"))

ROUND5 = ["high-herbs-q1", "leather-q2", "disenchant-q2", "felcloth-q3", "fire-protection-q3", "black-lotus-y1"]


def main() -> None:
    from wowgold import predictions as pr
    from wowgold.backtest import wis
    from wowgold.config import Paths
    from wowgold.store import Store

    p = Paths()
    store = Store(p.data, p.cache)
    pdir = HERE.parent / "predictions"
    cards = sorted(pdir.glob("P2026-12-*.yaml"))

    print("## 1. Standstill: base end against what was seen at the freeze\n")
    print("| card | base | frozen at | standstill day (old) | verdict (old) | seen until | verdict (new) | line (new) |")
    print("|---|---|---|---|---|---|---|---|")
    for path in cards:
        c = pr.load_card(path)
        fz = c.get("frozen") or {}
        if not fz.get("base"):
            continue
        ids = {str(k): int(v) for k, v in fz["ids"].items()}
        base = {str(h): {} for h in c["target"]["houses"]}
        for n, i in ids.items():
            for h, v in (fz["base"].get(n) or {}).items():
                base[str(h)][i] = float(v)
        old = dict(c)
        old["frozen"] = {k: v for k, v in fz.items() if k != "at"}       # seen_until falls back to the base's end
        d_old, s_old = pr.standstill_values(store, old, ids)
        d_new, s_new = pr.standstill_values(store, c, ids)
        zero = {str(h): 0.0 for h in c["target"]["houses"]}
        g_old = pr.grade(c, *pr.outcomes(c, ids, base, s_old, zero))
        g_new = pr.grade(c, *pr.outcomes(c, ids, base, s_new, zero))
        bw = c["target"]["base_window"]
        print(f"| {c['id'][9:]} | {pr._day(bw[0])[5:]}..{pr._day(bw[1])[5:]} | {str(fz.get('at'))[:16]} | {d_old[5:]} "
              f"| {g_old['verdict']} | {d_new[5:]} | {g_new['verdict']} | {g_new['line']} |")

    print("\n## 2. VOID risk on the card's house (Nov 28 to the last closed day)\n")
    print("| card | good | house valid days | good listed 12+ on them | median listed | widest range (log) "
          "| largest 7-day change | band q90-q10 |")
    print("|---|---|---|---|---|---|---|---|")
    for path in cards:
        c = pr.load_card(path)
        if not any(c["id"].endswith(x) for x in ROUND5):
            continue
        fz = c["frozen"]
        f = c["forecast"]
        for h in c["target"]["houses"]:
            raw = store.load_daily(int(h))
            raw["day"] = raw["day"].astype(str)
            raw = raw[raw["day"] >= "2026-11-28"]
            cov = pr.coverage(raw)
            valid = sorted(cov[cov >= 18].index)
            d = raw[raw["day"].isin(valid)]
            for n, i in fz["ids"].items():
                s = d[d["item"] == int(i)].sort_values("day")
                ok = s[s["obs"] >= 12]
                lp = np.log(ok.set_index("day")["min_med"].astype(float))
                lp.index = pd.to_datetime(lp.index)
                full = lp.reindex(pd.date_range(lp.index.min(), lp.index.max())) if len(lp) else lp
                ch7 = (full - full.shift(7)).abs().max() if len(lp) else float("nan")
                rng = float(lp.max() - lp.min()) if len(lp) else float("nan")
                print(f"| {c['id'][9:]} | {n} | {len(valid)} of {len(cov[cov.index >= '2026-11-28'])} | {len(ok)} of "
                      f"{len(valid)} | {s['qty_avg'].median():.0f} | {rng:.2f} | {ch7:.2f} | {f['q90'] - f['q10']:.2f} |")

    print("\n## 3b. The base the forecaster chose, against the other one (each card's forecast graded at what he saw)\n")
    print("Outcome = the good's level on Dec 12 (the last closed day) and on market day Dec 13 so far (median of the")
    print("hourly lowest listings, provisional), against a base of Dec 2-6 (median of valid days) or of Dec 12.\n")
    print("| card | chosen base | at Dec 12, base Dec 2-6 | at Dec 12, base Dec 12 | at Dec 13 (prov.), base Dec 2-6 "
          "| at Dec 13 (prov.), base Dec 12 |")
    print("|---|---|---|---|---|---|")
    hr = store.load_hourly(114, days=3, columns=["min"])
    hr["mday"] = (pd.to_datetime(hr["ts"], utc=True) - pd.Timedelta(hours=10)).dt.date.astype(str)
    d13 = hr[(hr["mday"] == "2026-12-13") & (hr["min"] > 0)].groupby("item")["min"].median()
    d = pr.valid_house_days(store.load_daily(114), 18)
    d["day"] = d["day"].astype(str)
    for path in cards:
        c = pr.load_card(path)
        if not any(c["id"].endswith(x) for x in ROUND5):
            continue
        ids = {str(k): int(v) for k, v in c["frozen"]["ids"].items()}
        b26 = pr.window_value(d, ids.values(), pr.span("2026-12-02", "2026-12-06"), "min_med", 12, 5)
        b12 = pr.window_value(d, ids.values(), ["2026-12-12"], "min_med", 12, 1)
        cells = []
        for out in (b12, d13.to_dict()):
            for base in (b26, b12):
                ys = {n: math.log(out[i] / base[i]) for n, i in ids.items() if i in out and i in base}
                g = pr.grade(c, ys)
                cells.append(f"{g['verdict']} ({g['scores']['no_change']:+.2f})" if g["verdict"] != "VOID" else "VOID")
        bw = c["target"]["base_window"]
        print(f"| {c['id'][9:]} | {pr._day(bw[0])[5:]}..{pr._day(bw[1])[5:]} | {cells[0]} | {cells[1]} | {cells[2]} "
              f"| {cells[3]} |")

    print("\n## 3c. Do the six cards move together? Day-to-day log changes on 114 of each card's goods (their mean),")
    print("over consecutive valid days Nov 28 to the last closed day, and of the house's price level (every good with")
    print("20+ listed, median)\n")
    d = d.sort_values("day")
    piv = d.pivot_table(index="day", columns="item", values="min_med", aggfunc="first")
    piv = piv[[x for x in piv.columns]]
    days = list(piv.index)
    consec = [b for a, b in zip(days, days[1:]) if (pd.Timestamp(b) - pd.Timestamp(a)).days == 1]
    lch = np.log(piv).diff().loc[consec]
    listed = d.pivot_table(index="day", columns="item", values="qty_avg", aggfunc="first").median() >= 20
    level = lch[listed[listed].index.intersection(lch.columns)].median(axis=1)
    groups = {}
    for path in cards:
        c = pr.load_card(path)
        if any(c["id"].endswith(x) for x in ROUND5):
            ids = [int(v) for v in c["frozen"]["ids"].values()]
            groups[c["id"][9:]] = lch[[i for i in ids if i in lch.columns]].mean(axis=1)
    g = pd.DataFrame(groups)
    g["house level"] = level
    cm = g.corr()
    print("| | " + " | ".join(cm.columns) + " |")
    print("|---|" + "---|" * len(cm.columns))
    for r in cm.index:
        print(f"| {r} | " + " | ".join(f"{cm.loc[r, c2]:+.2f}" for c2 in cm.columns) + " |")
    off = cm.drop(index="house level", columns="house level").to_numpy()
    print(f"\n{len(consec)} day pairs; median pairwise correlation among the six: "
          f"{np.median(off[np.triu_indices(len(off), 1)]):+.2f}")

    print("\n## 4. The vote's asymmetry (simulation, 8,000 cards per row, 500 records of 16)\n")
    print("A forecaster who saw a move s between the base and the freeze centres on s + skill x eps, where the outcome")
    print("is s + eps (skill 0: no skill beyond what he saw). His fair vote is the score against no_change re-centred")
    print("at s (standing still at what he saw), band for band.\n")
    print("| seen move sd | outcome noise sd | half band | skill | standstill BEAT | mean vote (record's rule) "
          "| mean fair vote | 16-cluster records: NO SKILL (record's rule) | NO SKILL (fair) | SKILL SHOWN (record's rule) "
          "| SKILL SHOWN (fair) |")
    print("|---|---|---|---|---|---|---|---|---|---|---|")
    rng = np.random.default_rng(7)

    def word(v, k=16):
        v = v[: (len(v) // k) * k].reshape(-1, k)
        m = v.mean(axis=1)
        half = pr.t_ppf(0.5 + pr.RECORD_LEVEL / 2, k - 1) * v.std(axis=1, ddof=1) / math.sqrt(k)
        return float(((m - half) > -pr.MARGIN).mean()), float(((m + half) < 0).mean())

    for ss, ns, hb, sk in [(0.10, 0.30, 0.45, 0.0), (0.15, 0.40, 0.45, 0.0), (0.25, 0.40, 0.50, 0.0),
                           (0.15, 0.40, 0.45, 0.3), (0.15, 0.40, 0.45, 0.5), (0.0, 0.40, 0.45, 0.3)]:
        n = 8000
        s = rng.normal(0, ss, n)
        eps = rng.normal(0, ns, n)
        y = s + eps
        c = s + sk * eps

        def lr(centre, ref, out, hb=hb):
            return math.log(float(wis(centre - hb, centre, centre + hb, out)) / float(wis(ref - hb, ref, ref + hb, out)))
        sc = np.array([lr(a, 0.0, b) for a, b in zip(c, y)])
        st = np.array([lr(a, 0.0, b) for a, b in zip(c, s)])
        fair = np.array([lr(a, r, b) for a, r, b in zip(c, s, y)])
        vote = np.where((sc < -pr.MARGIN) & (st < -pr.MARGIN), 0.0, sc)
        ns_rule, sk_rule = word(vote)
        ns_fair, sk_fair = word(fair)
        print(f"| {ss:.2f} | {ns:.2f} | {hb:.2f} | {sk:.1f} | {(st < -pr.MARGIN).mean():.0%} | {vote.mean():+.3f} "
              f"| {fair.mean():+.3f} | {ns_rule:.0%} | {ns_fair:.0%} | {sk_rule:.0%} | {sk_fair:.0%} |")


if __name__ == "__main__":
    main()
