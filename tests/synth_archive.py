"""A synthetic market shaped like the hourly archives (`h<house>_<day>.csv.gz`), with effects planted at known sizes.

Nothing here is real data: every row comes from a seeded generator, so the research scorers can be checked against
answers known in advance (research/AGENDA.md, rule 7). An item's log market value on a house, hour by hour, is

    its own level + the house's level + the house's drift + the item's common move + its gap + hourly noise

The gap is the item's distance from the same item on the other houses. On `close_share` of the items it is an AR(1)
that closes `close_6h` of itself in 6 hours, on average, from any hour; on the rest it is a fixed offset (it never
closes). The hourly noise is independent from hour to hour, so a move made of noise comes back by itself, as on the
real houses. `day_shift` adds a per-day change to the share that closes (the day effect the item-only ranges miss).
"""
from __future__ import annotations

import gzip
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd

EPOCH = pd.Timestamp("2026-11-01")
COLS = ["ts", "item", "n", "qty", "min", "mkt", "p10", "p25", "p50", "d5", "d10", "d25", "cost10", "sold_lo",
        "sold_hi", "new_qty"]


@dataclass
class Market:
    houses: list[int]
    items: np.ndarray            # item ids
    start: pd.Timestamp          # the first hour (a market day's 10:00 UTC)
    logp: np.ndarray             # [house, item, hour] log market value, after rounding to whole copper
    gap: np.ndarray              # [house, item, hour] the planted gap (log)
    closing: np.ndarray          # [item] True where the gap closes
    t0: int                      # the first hour as hours since 2026-11-01 (the harness's t)

    def frame(self) -> pd.DataFrame:
        """Every row as one long table (house, item, hour index k, mkt in copper)."""
        H, I, T = self.logp.shape
        hh, ii, kk = np.meshgrid(np.arange(H), np.arange(I), np.arange(T), indexing="ij")
        return pd.DataFrame({"house": np.array(self.houses)[hh.ravel()], "item": self.items[ii.ravel()],
                             "k": kk.ravel(), "mkt": np.exp(self.logp.ravel()).round().astype(np.int64)})


def make_market(houses=(111, 113, 114, 116, 117), n_items=80, days=2, seed=0, close_share=0.1, close_6h=0.25,
                gap_sd=0.15, noise_sd=0.03, item_walk_sd=0.01, house_walk_sd=0.004, day_shift_sd=0.0,
                start="2026-11-27 10:00") -> Market:
    rng = np.random.default_rng(seed)
    H, I, T = len(houses), n_items, 24 * days
    items = np.arange(2000, 2000 + I)
    level = rng.uniform(np.log(500), np.log(200_000), I)                      # 5s to 20g
    house_level = rng.normal(0, 0.05, H)
    house_walk = np.cumsum(rng.normal(0, house_walk_sd, (H, T)), axis=1)
    item_walk = np.cumsum(rng.normal(0, item_walk_sd, (I, T)), axis=1)
    closing = np.zeros(I, dtype=bool)
    closing[rng.choice(I, max(1, int(round(close_share * I))), replace=False)] = True
    gap = np.empty((H, I, T))
    gap[:, :, 0] = rng.normal(0, gap_sd, (H, I))
    day_rate = np.clip(close_6h + rng.normal(0, day_shift_sd, days), 0.0, 0.95)
    for k in range(1, T):
        rho = (1 - day_rate[k // 24]) ** (1 / 6)
        shock = rng.normal(0, gap_sd * np.sqrt(1 - rho ** 2), (H, I))
        gap[:, :, k] = np.where(closing[None, :], rho * gap[:, :, k - 1] + shock, gap[:, :, k - 1])
    noise = rng.normal(0, noise_sd, (H, I, T))
    lp = level[None, :, None] + house_level[:, None, None] + house_walk[:, None, :] + item_walk[None, :, :] + gap + noise
    lp = np.log(np.maximum(np.exp(lp).round(), 1.0))                         # whole copper, as stored
    t0 = int((pd.Timestamp(start) - EPOCH).total_seconds() // 3600)
    return Market(list(houses), items, pd.Timestamp(start), lp, gap, closing, t0)


def write_archives(m: Market, directory: Path, seed: int = 0) -> list[Path]:
    """One `h<house>_<day>.csv.gz` per house and market day, every column of the real archives filled in.
    Each snapshot is stamped 26 minutes past its hour, as the collector's are."""
    rng = np.random.default_rng(seed + 7919)
    directory.mkdir(parents=True, exist_ok=True)
    f = m.frame()
    f["ts"] = (m.start + pd.to_timedelta(f["k"], unit="h") + pd.Timedelta(minutes=26)).dt.strftime("%Y-%m-%dT%H:%M:%SZ")
    n = len(f)
    mkt = f["mkt"].to_numpy()
    f["n"] = rng.integers(12, 40, n)
    f["qty"] = rng.integers(60, 400, n)
    f["min"] = np.maximum((mkt * 0.96).round(), 1).astype(np.int64)
    for c, x in (("p10", 1.02), ("p25", 1.08), ("p50", 1.2)):
        f[c] = (mkt * x).round().astype(np.int64)
    f["d5"], f["d10"], f["d25"] = rng.integers(5, 15, n), rng.integers(15, 30, n), rng.integers(30, 60, n)
    f["cost10"] = (mkt * 10 * 1.01).round().astype(np.int64)
    f["sold_lo"] = rng.integers(1, 4, n)
    f["sold_hi"] = f["sold_lo"] + rng.integers(0, 3, n)
    f["new_qty"] = rng.integers(0, 20, n)
    f["day"] = (m.start + pd.to_timedelta(f["k"] // 24, unit="D")).dt.strftime("%Y-%m-%d")
    out = []
    for (house, day), g in f.groupby(["house", "day"]):
        p = directory / f"h{house}_{day}.csv.gz"
        with gzip.open(p, "wt", encoding="utf-8") as fh:
            g[COLS].to_csv(fh, index=False)
        out.append(p)
    return out
