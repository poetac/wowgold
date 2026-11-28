"""The stress lab: made-up weeks built from real ones, to find strategies that blow up (docs/LAB.md, "Stress").

Each path keeps the real house's last two weeks (so every lookback is real), then invents `days` more: whole real
days of price changes, listings and sales are drawn in random blocks (the stationary bootstrap, Politis & Romano
1994) so items keep moving together the way they did, scaled by calm and stormy spells (a two-state Markov chain),
with the shocks a real market throws at you: a group of items crashing (the size and frequency taken from the
house's own worst days) and listing floods. The candidates trade every path with fresh imaginary gold.

The stress lab only raises flags (a deep drawdown in a bad path, gold lost in many paths). It never picks winners:
made-up markets reward whatever the generator assumes.
"""

from __future__ import annotations

from datetime import date, timedelta

import numpy as np

from .panel import Panel
from .trials import Cell, run_cells
from .world import House, World

SHOCK_GROUPS = ("herbs", "leather", "cloth", "metal", "raid", "consumable", "enchanting", "elemental")


def _calibrate(hx: House, t_end: int, hist: int) -> dict:
    lo = max(1, t_end - hist)
    idx = hx.index_returns()[lo: t_end + 1]
    worst = float(np.quantile(idx, 0.05)) if len(idx) >= 10 else -0.05
    return {"crash_size": float(np.clip(-3 * worst, 0.2, 0.6)), "crash_p": 1 / 21, "flood_p": 1 / 14}


def synthetic_house(hx: House, t_end: int, days: int, rng: np.random.Generator, hist: int = 42, keep: int = 14,
                    block: float = 4.0) -> House | None:
    p = hx.panel
    lo = max(1, t_end - hist)
    if t_end - lo < 10:
        return None
    cal = _calibrate(hx, t_end, hist)
    with np.errstate(invalid="ignore", divide="ignore"):
        lr = np.log(np.clip(hx.ff[:, lo: t_end + 1], 1, None))
    ch = np.diff(lr, axis=1)                                   # items x (t_end - lo): real daily changes
    seen = ~np.isnan(p.typ[:, lo + 1: t_end + 1])
    nd = ch.shape[1]
    k0 = max(0, t_end - keep + 1)
    n_items = len(p.items)
    L = (t_end - k0 + 1) + days
    typ = np.full((n_items, L), np.nan)
    qty = np.full((n_items, L), np.nan)
    sold = np.full((n_items, L), np.nan)
    typ[:, : t_end - k0 + 1] = p.typ[:, k0: t_end + 1]
    qty[:, : t_end - k0 + 1] = p.qty[:, k0: t_end + 1]
    sold[:, : t_end - k0 + 1] = p.sold[:, k0: t_end + 1]
    level = np.log(np.clip(hx.ff[:, t_end], 1, None))
    j = int(rng.integers(nd))
    storm = False
    for k in range(days):
        if k == 0 or rng.random() < 1 / block:          # a new block starts at a random real day
            j = int(rng.integers(nd))
        else:
            j = (j + 1) % nd
        if rng.random() < (0.15 if not storm else 0.3):
            storm = not storm
        scale = 1.8 if storm else 0.8
        step = np.nan_to_num(ch[:, j]) * scale
        q = p.qty[:, lo + 1 + j].copy()
        if rng.random() < cal["crash_p"]:
            g = SHOCK_GROUPS[int(rng.integers(len(SHOCK_GROUPS)))]
            m = p.groups.get(g, np.zeros(n_items, dtype=bool))
            step = step + np.where(m, np.log(1 - cal["crash_size"] * rng.uniform(0.5, 1.0)), 0.0)
        if rng.random() < cal["flood_p"]:
            g = SHOCK_GROUPS[int(rng.integers(len(SHOCK_GROUPS)))]
            m = p.groups.get(g, np.zeros(n_items, dtype=bool))
            step = step + np.where(m, np.log(0.8), 0.0)
            q = np.where(m, q * 3, q)
        level = level + step
        col = t_end - k0 + 1 + k
        typ[:, col] = np.where(seen[:, j], np.exp(level), np.nan)
        qty[:, col] = q
        sold[:, col] = p.sold[:, lo + 1 + j]
    d0 = date.fromisoformat(p.days[k0])
    dlist = [(d0 + timedelta(days=i)).isoformat() for i in range(L)]
    floor = None if p.floor is None else np.repeat(p.floor[:, t_end: t_end + 1], L, axis=1)
    low = np.where(np.isnan(typ), np.nan, typ * 0.97)
    sp = Panel(dlist, p.items, low, np.round(typ, 2), qty, sold, ["api"] * L, p.groups, None, p.names, floor)
    return House(-1, sp, hx.cut, pair_a=hx.pair_a, pair_b=hx.pair_b, pair_kind=list(hx.pair_kind), pair_nbr=list(hx.pair_nbr),
                 recipe_prod=hx.recipe_prod, recipe_R=hx.recipe_R, recipe_vendor=hx.recipe_vendor)


def stress_test(world: World, t_end: int, entrants: list[tuple[int, dict]], seed: int, season: int, bankroll: float,
                deposit: float, paths: int = 6, days: int = 21, reset_weekday: int = 1) -> dict[int, dict]:
    """Per entrant: drawdowns and returns over `paths` made-up futures of the primary house."""
    home = world.home
    rng = np.random.default_rng([int(seed), int(season), 9191])
    per: dict[int, list] = {}
    for k in range(paths):
        sh = synthetic_house(home, t_end, days, rng)
        if sh is None:
            return {}
        sh.id = -(k + 1)
        w = World(sh.id, {sh.id: sh})
        start = sh.panel.n_days - days - 1
        cell = Cell(k, sh.id, "api", start, sh.panel.n_days - 1, "stress")
        runs = run_cells(w, entrants, [cell], seed=int(seed) * 7 + season * 31 + k, bankroll=bankroll,
                         deposit=deposit, reset_weekday=reset_weekday)
        for (cid, gid, k2), run in runs.items():
            if k2:
                continue
            s = run.summary()
            per.setdefault(gid, []).append((s["dd"], s["ret"], float(np.min(run.eq) / run.eq[0] - 1), s["trades"]))
    out = {}
    for gid, rows in per.items():
        dd = np.array([r[0] for r in rows])
        ret = np.array([r[1] for r in rows])
        low = np.array([r[2] for r in rows])
        out[gid] = {"paths": len(rows), "dd90": round(float(np.quantile(dd, 0.9)), 4),
                    "ret50": round(float(np.median(ret)), 4), "lose": round(float(np.mean(ret < 0)), 3),
                    "ruin": round(float(np.mean(low < -0.3)), 3), "trades": int(sum(r[3] for r in rows))}
    return out


def fragile(s: dict | None, dd_limit: float = 0.35, ruin_limit: float = 0.2) -> bool:
    return bool(s) and (s.get("dd90", 0) > dd_limit or s.get("ruin", 0) > ruin_limit)

