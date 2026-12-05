"""Trials: fresh-book replays of many genomes over (house, period) cells (docs/LAB.md, "Trials").

The live arena gives each challenger one record: the primary house, from its birth on, with positions it chose
weeks ago. Trials give it many clean ones: every season, every living challenger starts again with fresh imaginary
gold on every house with data, over the latest weeks and over periods drawn from the history so far. Same rules,
same fills, same costs; nothing a cell sees is later than the season's last day.

Every challenger runs with Murloc twins: copies of itself that order on exactly the same days, as many items, with
the same limits, sizes and exits, but pick the items at random from the same tradable set. Twins match a
challenger's exposure, turnover and costs, so the only thing left between them is the choice of items: the paired
excess (challenger minus twins) is zero on average when the choice carries no information, in a falling market
or a rising one. Twin against twin is the placebo: what the same statistic looks like with no edge at all.

Returns are drift-neutral: a day's log return minus the exposure at the previous close times the move of the
genome's item group (world.House.group_index), so holding a group that moved isn't counted as skill.

The trial log (`arena/trials/sNNNN.csv.gz`, one per season, written once) keeps every (cell, challenger) result.
"""

from __future__ import annotations

import csv
import gzip
import io
import math
from dataclasses import dataclass, field

import numpy as np

from . import stats as S
from .decide import decide, twin_decide
from .engine import Book, add_days
from .signals import DayFeatures

NO_TWINS = ("random", "index")


@dataclass
class Cell:
    cid: int
    house: int
    epoch: str
    start: int          # panel index of the first close (decisions start here)
    end: int            # panel index of the last close settled
    label: str = "recent"
    start_day: str = ""
    end_day: str = ""
    gids: list | None = None   # entrants (None: everyone)

    @property
    def days(self) -> int:
        return self.end - self.start


@dataclass
class Run:
    eq: np.ndarray                         # equity at each close from start to end (start = bankroll)
    inv: np.ndarray                        # marked value of open positions at each close
    stats: dict = field(default_factory=dict)
    x: np.ndarray | None = None            # drift-neutral daily excess log returns (len = days)

    @property
    def active(self) -> bool:
        return bool(self.stats.get("trades")) or bool(np.any(self.inv > 0))

    @property
    def exposure(self) -> float:
        e = self.inv / np.maximum(self.eq, 1.0)
        return float(np.mean(e[:-1])) if len(e) > 1 else 0.0

    def summary(self) -> dict:
        eq = np.clip(self.eq, 1.0, None)
        r = np.diff(np.log(eq)) if len(eq) > 1 else np.zeros(0)
        x = self.x if self.x is not None else r
        cum = np.concatenate([[0.0], np.cumsum(x)])
        peak = np.maximum.accumulate(cum)
        s = self.stats
        return {"n": len(r), "ret": float(eq[-1] / eq[0] - 1) if len(eq) else 0.0,
                "xsum": float(np.sum(x)) if len(x) else 0.0, "dd": float(np.max(1 - np.exp(cum - peak))) if len(cum) else 0.0,
                "trades": int(s.get("trades", 0)), "wins": int(s.get("wins", 0)), "held": int(s.get("held_days", 0)),
                "cost": float(s.get("cost", 0.0)), "net": float(s.get("net", 0.0)), "exposure": self.exposure,
                "active": self.active}


_JOB: tuple | None = None


def _ordinal(day: str) -> int:
    from datetime import date

    return date.fromisoformat(day).toordinal()


def _run_house(world, hx, hc: list[Cell], ent: dict, seed: int, bankroll: float, deposit: float, reset_weekday: int,
               twins: int) -> dict[tuple[int, int, int], Run]:
    out: dict[tuple[int, int, int], Run] = {}
    hc = sorted(hc, key=lambda c: c.cid)
    fc = world.fc if hx.id == world.primary else {}
    books: dict[tuple[int, int, int], Book] = {}
    eqs: dict[tuple, list] = {}
    invs: dict[tuple, list] = {}
    members = {c.cid: [gid for gid in (c.gids if c.gids is not None else list(ent)) if gid in ent] for c in hc}
    ntw = {gid: (0 if ent[gid]["family"] in NO_TWINS else int(twins)) for gid in ent}
    for c in hc:
        for gid in members[c.cid]:
            for k in range(ntw[gid] + 1):
                books[(c.cid, gid, k)] = Book(cash=float(bankroll), cut=hx.cut)
                eqs[(c.cid, gid, k)] = [float(bankroll)]
                invs[(c.cid, gid, k)] = [0.0]
    t_lo = min(c.start for c in hc)
    t_hi = max(c.end for c in hc)
    items = hx.panel.items
    groups = hx.panel.groups
    c_key = {c.cid: (int(hx.id) % 2**32, _ordinal(hx.panel.days[c.start])) for c in hc}
    for t in range(t_lo, t_hi + 1):
        active = [c for c in hc if c.start <= t <= c.end]
        if not active:
            continue
        day = hx.panel.days[t]
        day_key = _ordinal(day)
        m = hx.market(t, deposit) if any(t > c.start for c in active) else None
        f = DayFeatures(hx.panel, t, hx.ff, fc, hx, reset_weekday) if any(t < c.end for c in active) else None
        cache: dict = {}
        sink: list = []
        for c in active:
            born = hx.panel.days[c.start]
            for gid in members[c.cid]:
                g = ent[gid]
                placed = []
                for k in range(ntw[gid] + 1):
                    key = (c.cid, gid, k)
                    b = books[key]
                    if t > c.start:
                        b.settle(m, sink, {})
                        inv = b.invested(m)
                        eqs[key].append(float(round(b.cash + inv)))
                        invs[key].append(float(round(inv)))
                    if t < c.end:
                        # random draws keyed by the house and calendar days, never by panel positions or the cell's
                        # place in a list: the panel's first day moves once history passes the window, and a
                        # Gladiator's ghost is replayed every season, so its twins must draw the same items each time
                        rng_fn = (lambda gid=gid, h0=c_key[c.cid], k=k, dk=day_key:
                                  np.random.default_rng([int(seed), *h0, int(gid), int(k), dk]))
                        if k == 0:
                            placed = decide(g, born, b, eqs[key][-1], items, groups, f, cache, day, rng_fn)
                        elif placed:
                            twin_decide(g, b, eqs[key][-1], placed, items, groups, f, cache, day, rng_fn())
                sink.clear()
    gidx = hx.group_index()
    for c in hc:
        for gid in members[c.cid]:
            R = gidx.get(ent[gid].get("group", "all"), gidx["all"])
            Rw = np.nan_to_num(R[c.start + 1: c.end + 1])
            for k in range(ntw[gid] + 1):
                key = (c.cid, gid, k)
                eq = np.asarray(eqs[key], dtype=float)
                inv = np.asarray(invs[key], dtype=float)
                r = np.diff(np.log(np.clip(eq, 1.0, None)))
                e = inv[:-1] / np.maximum(eq[:-1], 1.0)
                out[key] = Run(eq, inv, dict(books[key].stats), r - e * Rw)
    return out


def _house_job(h: int):
    world, houses, by_house, ent, args = _JOB
    return _run_house(world, houses[h], by_house[h], ent, *args)


def workers_for(n_houses: int, work: int) -> int:
    """Worker processes for a batch: WOWGOLD_ARENA_WORKERS (0 or unset: one per core, at most one per house; 1: none),
    and none for small batches."""
    import os

    want = int(os.environ.get("WOWGOLD_ARENA_WORKERS", "0") or 0)
    if want == 1 or n_houses < 2 or work < 200_000:
        return 1
    return max(1, min(want or (os.cpu_count() or 1), n_houses))


def run_cells(world, entrants: list[tuple[int, dict]], cells: list[Cell], seed: int, bankroll: float,
              deposit: float, reset_weekday: int = 1, twins: int = 0, house_of=None,
              workers: int | None = None) -> dict[tuple[int, int, int], Run]:
    """Replay each entrant (gid, genome) in each cell with a fresh book, with `twins` Murloc twins for every
    strategy. Returns {(cid, gid, k): Run}, k = 0 the entrant itself, 1..twins its twins. Houses are independent, so
    they run in parallel worker processes when the batch is large (the results are identical either way)."""
    global _JOB
    houses = house_of or world.houses
    by_house: dict[int, list[Cell]] = {}
    for c in cells:
        if c.house in houses and c.end > c.start:
            by_house.setdefault(c.house, []).append(c)
    ent = {gid: g for gid, g in entrants}
    order = sorted(by_house)
    work = sum((c.end - c.start) for cs in by_house.values() for c in cs) * len(ent) * (1 + int(twins))
    n = workers if workers is not None else workers_for(len(order), work)
    args = (seed, bankroll, deposit, reset_weekday, twins)
    out: dict[tuple[int, int, int], Run] = {}
    import multiprocessing as mp

    # The workers read the season from _JOB, which only a forked worker inherits: where there is no fork (Windows),
    # the houses run one after the other (the same runs, in the same order).
    if n > 1 and len(order) > 1 and "fork" in mp.get_all_start_methods():
        _JOB = (world, houses, by_house, ent, args)
        try:
            with mp.get_context("fork").Pool(min(n, len(order))) as pool:
                for part in pool.map(_house_job, order, chunksize=1):
                    out.update(part)
        finally:
            _JOB = None
        return out
    for h in order:
        out.update(_run_house(world, houses[h], by_house[h], ent, *args))
    return out


# ------------------------------------------------------------------ which cells a season runs
def plan_cells(world, day: str, season: int, seed: int, days: int = 21, min_days: int = 7, past: int = 2,
               lookback: int = 7, horizon: int | None = None) -> list[Cell]:
    """The season's cells: the latest `days` on every house with data, plus `past` periods drawn from the history
    so far (within `horizon` days), each on every house that has it. Only API days: the primary's Auctionator scans
    measure prices differently and are never mixed in (world.scan is the warm-up's market, not evidence)."""
    cells: list[Cell] = []
    rng = np.random.default_rng([int(seed), int(season), 4242])
    home = world.home
    t_home = home.panel.day_index(day)
    if t_home is None:
        return cells
    floor_day = add_days(day, -int(horizon)) if horizon else None

    def windows_for(hx, t_end):
        out = []
        fd = hx.first_data()
        if fd is None or t_end is None:
            return out
        for epoch, i0, i1 in hx.segments(t_end):
            if epoch != "api":
                continue
            lo = max(i0, fd + lookback)
            if floor_day:
                fl = next((k for k, d in enumerate(hx.panel.days) if d >= floor_day), lo)
                lo = max(lo, fl)
            if i1 - lo >= min_days:
                out.append((epoch, lo, i1))
        return out

    cid = 0
    for h in sorted(world.houses):
        hx = world.houses[h]
        t = hx.panel.day_index(day)
        if t is None:
            continue
        segs = windows_for(hx, t)
        if not segs or segs[-1][2] != t:
            continue
        epoch, lo, hi = segs[-1]
        s = max(lo, hi - days)
        if hi - s < min_days:
            continue
        cells.append(Cell(cid, h, epoch, s, hi, "recent", hx.panel.days[s], hx.panel.days[hi]))
        cid += 1
    starts = []
    for epoch, lo, hi in windows_for(home, t_home):
        top = min(hi, t_home - days - 1) if hi == t_home else hi
        w = min(days, top - lo)
        if w < min_days:
            continue
        for s in range(lo, top - w + 1):
            starts.append((epoch, s, w))
    if starts and past > 0:
        pick = rng.choice(len(starts), size=min(past, len(starts)), replace=False)
        for j in sorted(int(x) for x in pick):
            epoch, s, w = starts[j]
            d0, d1 = home.panel.days[s], home.panel.days[s + w]
            for h in sorted(world.houses):
                hx = world.houses[h]
                a, b = hx.panel.day_index(d0), hx.panel.day_index(d1)
                if a is None or b is None:
                    continue
                if not any(lo <= a and b <= hi for e, lo, hi in windows_for(hx, hx.panel.day_index(day))):
                    continue
                cells.append(Cell(cid, h, epoch, a, b, "past", d0, d1))
                cid += 1
    return cells


def forward_cells(world, d0: str, d1: str, cid0: int = 1000) -> list[Cell]:
    """Cells over (d0, d1] on every house with both days: last season's picks judged on the week after."""
    out = []
    for h in sorted(world.houses):
        hx = world.houses[h]
        a, b = hx.panel.day_index(d0), hx.panel.day_index(d1)
        if a is None or b is None or b - a < 3 or hx.epoch_of(a) != "api":
            continue
        out.append(Cell(cid0 + len(out), h, "api", a, b, "forward", d0, d1))
    return out


# ------------------------------------------------------------------ evidence
def paired(runs: dict, cells: list[Cell], twins: int) -> dict[tuple[int, int], dict]:
    """Per (cell, genome): the daily paired excess d = x - mean(x of the reference twins) and its placebo
    d' = x(last twin) - mean(x of the same reference twins), where the genome traded in that cell (an idle cell says
    nothing). With 3 twins the placebo is built exactly like the real statistic (one book against the mean of the
    same two others), so under "no edge" the two have the same distribution, spread and all."""
    out = {}
    if twins < 1:
        return out
    cids = {c.cid for c in cells}
    for (cid, gid, k), run in runs.items():
        if k != 0 or cid not in cids or run.x is None or not run.active:
            continue
        tw = [runs.get((cid, gid, j)) for j in range(1, twins + 1)]
        if any(t is None for t in tw):
            continue
        xs = np.vstack([t.x for t in tw])
        if twins >= 3:
            ref = xs[:-1].mean(axis=0)
            d, pl = run.x - ref, xs[-1] - ref
        elif twins == 2:
            d, pl = run.x - xs.mean(axis=0), xs[0] - xs[1]
        else:
            d, pl = run.x - xs[0], None
        out[(cid, gid)] = {"d": d, "p": pl, "run": run, "twins": tw}
    return out


def cell_s0(cells: list[Cell], pairs: dict) -> dict[int, float | None]:
    """Each cell's typical placebo deviation: the prior for the moderated variance of its records."""
    s0 = {}
    for c in cells:
        sds = [float(np.std(v["p"], ddof=1)) for (cid, _), v in pairs.items()
               if cid == c.cid and v["p"] is not None and len(v["p"]) > 2]
        s0[c.cid] = float(np.median(sds)) if sds else None
    return s0


def evidence(cells: list[Cell], pairs: dict, d0: float = 6.0, min_days: int = 5) -> tuple[dict, dict]:
    """Per genome, pooled over its active cells (random effects): the per-day Sharpe of its paired excess (est, var),
    per house, consistency (the share of houses where it beat its twins), trades, exposure, the worst drawdown of
    its excess, and the same for its placebo. Moderated by the cell's typical placebo deviation."""
    by_cid = {c.cid: c for c in cells}
    s0 = cell_s0(cells, pairs)
    per: dict[int, list] = {}
    for (cid, gid), v in sorted(pairs.items()):
        c = by_cid[cid]
        if len(v["d"]) < min_days:
            continue
        st = S.series_stats(v["d"], s0[cid], d0)
        sp = S.series_stats(v["p"], s0[cid], d0) if v["p"] is not None else None
        if st is None:
            continue
        per.setdefault(gid, []).append((c, st, sp, v["run"].summary()))
    ev, pl = {}, {}
    for gid, rows in per.items():
        pool = S.dl_pool([r[1]["sr"] for r in rows], [r[1]["var"] for r in rows])
        if pool is None:
            continue
        houses: dict[int, list] = {}
        for c, st, sp, sm in rows:
            houses.setdefault(c.house, []).append(st)
        hs = {}
        for h, sts in houses.items():
            ph = S.dl_pool([x["sr"] for x in sts], [x["var"] for x in sts])
            hs[h] = ph["mu"] if ph else 0.0
        ev[gid] = {"est": pool["mu"], "var": pool["var"], "tau2": pool["tau2"], "i2": pool["i2"], "cells": len(rows),
                   "n": sum(r[1]["n"] for r in rows), "houses": hs,
                   "cons": float(np.mean([v > 0 for v in hs.values()])) if hs else 0.0,
                   "trades": sum(r[3]["trades"] for r in rows), "held": sum(r[3]["held"] for r in rows),
                   "wins": sum(r[3]["wins"] for r in rows), "exposure": float(np.mean([r[3]["exposure"] for r in rows])),
                   "dd": max(r[3]["dd"] for r in rows), "ret": float(np.mean([r[3]["ret"] for r in rows])),
                   "t": pool["mu"] / math.sqrt(pool["var"]) if pool["var"] > 0 else 0.0}
        sps = [r[2] for r in rows if r[2] is not None]
        if sps:
            pp = S.dl_pool([x["sr"] for x in sps], [x["var"] for x in sps])
            if pp:
                pl[gid] = {"est": pp["mu"], "var": pp["var"], "t": pp["mu"] / math.sqrt(pp["var"]) if pp["var"] > 0 else 0.0}
    return ev, pl


# ------------------------------------------------------------------ the trial log
TRIAL_COLS = ["cell", "house", "epoch", "label", "start", "days", "id", "kind", "family", "sr_x1000", "t_x100",
              "placebo_x1000", "xsum_bp", "ret_bp", "dd_bp", "trades", "wins", "held", "exposure_pm"]


def trial_rows(cells: list[Cell], pairs: dict, kinds: dict[int, str], fams: dict[int, str]) -> list[list]:
    by_cid = {c.cid: c for c in cells}
    rows = []
    for (cid, gid), v in sorted(pairs.items()):
        c = by_cid.get(cid)
        if c is None:
            continue
        st = S.series_stats(v["d"])
        sp = S.series_stats(v["p"]) if v["p"] is not None else None
        sm = v["run"].summary()
        rows.append([c.cid, c.house, c.epoch, c.label, c.start_day, c.days, gid, kinds.get(gid, ""), fams.get(gid, ""),
                     int(round((st["sr"] if st else 0) * 1000)), int(round((st["t"] if st else 0) * 100)),
                     "" if sp is None else int(round(sp["sr"] * 1000)), int(round(sm["xsum"] * 10_000)),
                     int(round(sm["ret"] * 10_000)), int(round(sm["dd"] * 10_000)), sm["trades"], sm["wins"],
                     sm["held"], int(round(sm["exposure"] * 1000))])
    return rows


def write_log(path, rows: list[list]) -> int:
    """Write one season's trial log (gzip CSV, written once; mtime fixed so the bytes are reproducible)."""
    buf = io.StringIO()
    w = csv.writer(buf, lineterminator="\n")
    w.writerow(TRIAL_COLS)
    w.writerows(rows)
    data = buf.getvalue().encode("utf-8")
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    with open(tmp, "wb") as fh:
        with gzip.GzipFile(filename="", mode="wb", fileobj=fh, mtime=0, compresslevel=9) as gz:
            gz.write(data)
    tmp.replace(path)
    return path.stat().st_size


def read_log(path) -> list[dict]:
    with gzip.open(path, "rt", encoding="utf-8") as fh:
        return list(csv.DictReader(fh))
