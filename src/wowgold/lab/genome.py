"""Strategy families, their parameter grids, random genomes, mutation and crossover.

A genome is a flat dict: {"family": "dip", "n": 7, "k": 2.0, "group": "herbs", "tp": 0.15, ...}. Every value comes
from a fixed grid, so mutation can step to a neighbouring value and two genomes are equal when their dicts are.
"""

from __future__ import annotations

import json

import numpy as np

from .panel import GROUPS

# What each family looks at. Lookbacks are market days; prices are compared on the day's typical price.
FAMILIES: dict[str, dict[str, list]] = {
    # mean reversion: today sits k robust deviations under the median of the previous n days
    "dip": {"n": [3, 5, 7, 10, 14], "k": [1.0, 1.5, 2.0, 2.5, 3.0]},
    # short-term reversal: the price fell by more than d over the last w days
    "drop": {"w": [1, 2, 3], "d": [0.08, 0.12, 0.18, 0.25, 0.35]},
    # cross-sectional reversal: the worst q of the group over n days
    "laggard": {"n": [3, 5, 7, 14], "q": [0.05, 0.1, 0.2]},
    # time-series momentum: the price rose by more than m over n days
    "trend": {"n": [2, 3, 5, 7, 10], "m": [0.05, 0.1, 0.2, 0.3, 0.5]},
    # cross-sectional momentum: the best q of the group over n days
    "leader": {"n": [3, 5, 7, 14], "q": [0.05, 0.1, 0.2]},
    # breakout: today clears the high of the previous n days by b
    "breakout": {"n": [5, 7, 10, 14], "b": [0.0, 0.03, 0.08, 0.15]},
    # scarcity: listings fell under s of their n-day median while the price moved less than mv
    "scarce": {"n": [5, 7, 10, 14], "s": [0.3, 0.45, 0.6, 0.75], "mv": [0.03, 0.08, 0.15]},
    # flood: listings rose over f times their n-day median and the price fell by more than d
    "flood": {"n": [5, 7, 10], "f": [1.5, 2.0, 3.0], "d": [0.1, 0.2, 0.3]},
    # demand: sales (API days) rose over r times their n-day median while the price moved less than mv
    "demand": {"n": [3, 5, 7], "r": [1.5, 2.0, 3.0], "mv": [0.03, 0.08, 0.15]},
    # event run-up: an event that lifts the item's tags (priors) starts in d1..d2 days; out x days before it
    "event": {"d1": [1, 2, 4, 7], "d2": [5, 10, 15, 25], "x": [0, 1, 3]},
    # weekly cycle: buy at the close of weekday wb, sell on weekday ws (0 = Monday)
    "weekday": {"wb": [0, 1, 2, 3, 4, 5, 6], "ws": [0, 1, 2, 3, 4, 5, 6]},
    # the toolkit's own forecast promises more than f over h days (only where a forecast was logged)
    "forecast": {"f": [0.03, 0.06, 0.1, 0.15, 0.25], "h": [3, 7]},
    # the merchant floor: the price is within f of what a vendor pays (under it when f < 0): little left to lose
    "floor": {"f": [-0.2, -0.1, 0.0, 0.1, 0.25, 0.5]},
}
STRATEGY_FAMILIES = tuple(FAMILIES)
CONTROL_FAMILIES = ("random", "index")
META_FAMILIES = ("council",)
RANDOM_PARAMS = {"p": [0.3, 0.6, 1.0]}
COUNCIL_VOTES = (2, 3, 5)
INDEX_GROUPS = ("all", "herbs", "leather", "cloth", "metal", "raid", "enchanting", "consumable")

# Shared by every non-meta better: what it trades, how it sizes, how it gets out.
COMMON: dict[str, list] = {
    "group": [g for g in GROUPS],
    "pmin": [0, 50, 500, 2000, 10000],                    # copper: 0, 50c, 5s, 20s, 1g
    "pmax": [500, 5000, 20000, 100000, 0],                 # copper; 0 = no ceiling
    "minq": [5, 20, 60, 200],                              # listings
    "tp": [0.05, 0.1, 0.15, 0.25, 0.4, 0.6, 1.0],          # take profit, after the cut
    "sl": [0.1, 0.2, 0.35, 0.5, 0],                        # stop loss; 0 = none
    "hold": [2, 3, 5, 7, 10, 14, 21],                      # longest hold, days
    "prem": [-0.05, 0.0, 0.03, 0.08],                      # buy limit vs today's typical price
    "size": [0.03, 0.06, 0.1, 0.2],                        # share of equity per bet
    "maxpos": [3, 6, 10, 20],                              # open bets at most
    "every": [1, 1, 2, 3, 7],                              # decide every N days (1 twice: daily is common)
    "maxnew": [1, 2, 3, 5],                                # new bets per decision at most
    "patience": [1, 2, 3],                                 # days an unfilled order waits
    "pick": ["strong", "busy", "cheap", "random"],         # which candidates first
    "target": ["fixed", "median"],                         # sell at +tp, or back at the median (if higher)
}
GENE_ORDER = ["family"] + sorted({k for f in FAMILIES.values() for k in f} | set(RANDOM_PARAMS) | {"v"}) + list(COMMON)


def key(g: dict) -> str:
    return json.dumps(g, sort_keys=True, separators=(",", ":"))


def _valid(g: dict) -> dict:
    """Fix combinations that make no sense (a ceiling under the floor, an event window that ends before it starts)."""
    if g.get("pmax") and g.get("pmin", 0) and g["pmax"] <= g["pmin"]:
        g["pmax"] = 0
    if g.get("family") == "event" and g["d2"] <= g["d1"]:
        g["d2"] = next(v for v in FAMILIES["event"]["d2"] if v > g["d1"])
    if g.get("family") == "weekday" and g["ws"] == g["wb"]:
        g["ws"] = (g["wb"] + 2) % 7
    if g.get("family") == "weekday":
        g["hold"] = max(g["hold"], 7)            # the weekday is the exit; hold is only a backstop
    if g.get("family") == "forecast":
        g["hold"] = max(g["hold"], int(g["h"]))
    return g


def random_genome(rng: np.random.Generator, family: str | None = None) -> dict:
    fam = family or str(rng.choice(STRATEGY_FAMILIES))
    grid = RANDOM_PARAMS if fam == "random" else FAMILIES[fam]
    g: dict = {"family": fam}
    for k, vals in grid.items():
        g[k] = vals[int(rng.integers(len(vals)))]
    for k, vals in COMMON.items():
        g[k] = vals[int(rng.integers(len(vals)))]
    return _valid(g)


def index_genome(group: str) -> dict:
    """Buy an equal-weight basket of the group's 20 biggest markets on day one and hold it: the market's own drift."""
    return {"family": "index", "group": group, "pmin": 0, "pmax": 0, "minq": 20, "size": 0.05, "maxpos": 20,
            "maxnew": 20, "patience": 3, "prem": 0.03, "every": 1, "pick": "busy", "tp": 0, "sl": 0, "hold": 0,
            "target": "fixed"}


def council_genome(v: int) -> dict:
    """Buy what at least v of today's top 10% bought; exits are the median of theirs."""
    return {"family": "council", "v": int(v), "group": "all", "pmin": 0, "pmax": 0, "minq": 5, "size": 0.08,
            "maxpos": 10, "maxnew": 3, "patience": 1, "prem": 0.03, "every": 1, "pick": "strong", "tp": 0.15,
            "sl": 0.35, "hold": 7, "target": "fixed"}


def _grid(fam: str, k: str) -> list | None:
    if k in COMMON:
        return COMMON[k]
    if fam == "random":
        return RANDOM_PARAMS.get(k)
    return FAMILIES.get(fam, {}).get(k)


def mutate(g: dict, rng: np.random.Generator, n_genes: int | None = None) -> dict:
    """Change 1-3 genes: half the time step to a neighbouring grid value, otherwise draw a new one."""
    out = dict(g)
    fam = out["family"]
    # sorted: a genome read back from disk has its keys in another order, and the same seed must breed the same child
    genes = sorted(k for k in out if k != "family" and _grid(fam, k))
    n = n_genes or int(rng.integers(1, 4))
    for k in rng.choice(genes, size=min(n, len(genes)), replace=False):
        vals = _grid(fam, str(k))
        cur = out[k]
        try:
            i = vals.index(cur)
        except ValueError:
            i = int(rng.integers(len(vals)))
        if rng.random() < 0.5 and len(vals) > 1:
            j = min(max(i + (1 if rng.random() < 0.5 else -1), 0), len(vals) - 1)
            if j == i:
                j = i - 1 if i > 0 else i + 1
        else:
            j = int(rng.integers(len(vals)))
        out[k] = vals[j]
    return _valid(out)


def crossover(a: dict, b: dict, rng: np.random.Generator) -> dict:
    """Each gene from either parent (same family)."""
    if a["family"] != b["family"]:
        return dict(a)
    out = {"family": a["family"]}
    for k in sorted(a):
        if k == "family":
            continue
        out[k] = a[k] if (k not in b or rng.random() < 0.5) else b[k]
    return _valid(out)


# ------------------------------------------------------------------ plain words (for the dashboard and findings)
GROUP_WORDS = {
    "all": "anything", "herbs": "herbs", "leather": "leather", "cloth": "cloth", "metal": "ore, bars and stone",
    "fish": "fish and meat", "elemental": "elementals", "enchanting": "enchanting materials",
    "raid": "raid consumables", "leveling": "leveling materials", "consumable": "consumables",
}
# The Gurubashi Arena's cast (docs/LAB.md). Plain-words descriptions come from describe().
FAMILY_NAMES = {
    "dip": "Bargain Hunter", "drop": "Vulture", "laggard": "Bottom Feeder", "trend": "Windrider",
    "leader": "Frontrunner", "breakout": "Gatecrasher", "scarce": "Prospector", "flood": "Tidecaller",
    "demand": "Rumormonger", "event": "Quartermaster", "weekday": "Timekeeper", "forecast": "Darkmoon Seer",
    "floor": "Pawnbroker", "random": "Murloc", "index": "Hoard Keeper", "council": "Trade Princes",
}
FAMILY_IDEAS = {
    "dip": "buys dips under the recent median", "drop": "catches sharp one-to-three-day crashes",
    "laggard": "backs the group's worst performers", "trend": "rides prices that are rising",
    "leader": "chases the group's best performers", "breakout": "buys new highs",
    "scarce": "buys when listings dry up before the price moves", "flood": "buys after a flood of listings sinks the price",
    "demand": "buys when sales jump before the price moves", "event": "buys ahead of raids and holidays",
    "weekday": "trades the weekly cycle", "forecast": "follows the Ledger's own forecast",
    "floor": "buys at or under what a merchant pays", "random": "flips a coin (the luck line)",
    "index": "holds the biggest markets (the market's drift)", "council": "copies what the top 10% agree on",
}
WEEKDAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]


def _money(c: float) -> str:
    c = float(c)
    if c >= 10_000:
        return f"{c / 10_000:g}g"
    if c >= 100:
        return f"{c / 100:g}s"
    return f"{c:g}c"


def _pct(x: float) -> str:
    return f"{x * 100:.0f}%"


def describe(g: dict) -> str:
    """One plain sentence: what it buys, when, and how it gets out."""
    f = g["family"]
    what = GROUP_WORDS.get(g.get("group", "all"), g.get("group", "anything"))
    if f == "index":
        return f"Holds the 20 biggest markets in {what} from day one, equal weights (the market's own drift)."
    if f == "council":
        return f"Buys what at least {g['v']} of today's top 10% challengers bought; sells at their median target, stop and hold."
    when = {
        "dip": lambda: f"when the price sits {g['k']:g} deviations under its {g['n']}-day median",
        "drop": lambda: f"after the price fell {_pct(g['d'])} in {g['w']} day{'s' if g['w'] > 1 else ''}",
        "laggard": lambda: f"(the worst {_pct(g['q'])} over {g['n']} days)",
        "trend": lambda: f"after the price rose {_pct(g['m'])} in {g['n']} days",
        "leader": lambda: f"(the best {_pct(g['q'])} over {g['n']} days)",
        "breakout": lambda: f"when the price clears its {g['n']}-day high" + (f" by {_pct(g['b'])}" if g['b'] else ""),
        "scarce": lambda: f"when listings drop under {_pct(g['s'])} of their {g['n']}-day median and the price hasn't moved {_pct(g['mv'])}",
        "flood": lambda: f"when listings jump {g['f']:g}x and the price falls {_pct(g['d'])}",
        "demand": lambda: f"when sales jump {g['r']:g}x their {g['n']}-day median and the price hasn't moved {_pct(g['mv'])}",
        "event": lambda: f"{g['d1']}-{g['d2']} days before an event that lifts it",
        "weekday": lambda: f"at the close of {WEEKDAYS[g['wb']]}",
        "forecast": lambda: f"when our forecast promises {_pct(g['f'])} in {g['h']} days",
        "floor": lambda: (f"when the AH price is {_pct(-g['f'])} under what a merchant pays" if g["f"] < 0 else
                          "at or under what a merchant pays" if g["f"] == 0 else
                          f"within {_pct(g['f'])} of what a merchant pays"),
        "random": lambda: "at random (a control: what luck looks like)",
    }[f]()
    band = ""
    if g.get("pmin") or g.get("pmax"):
        lo, hi = g.get("pmin") or 0, g.get("pmax") or 0
        band = (f" priced {_money(lo)}-{_money(hi)}" if lo and hi else f" over {_money(lo)}" if lo else f" under {_money(hi)}")
    if f == "weekday":
        out = f"sells on {WEEKDAYS[g['ws']]}"
    elif g.get("target") == "median" and f in ("dip", "drop", "laggard", "flood"):
        out = "sells when the price is back at its median (at least +2% after the cut)"
    else:
        out = f"sells at +{_pct(g['tp'])}"
    if g.get("sl"):
        out += f", stops out at -{_pct(g['sl'])}"
    if f == "event":
        out += f", gets out {g['x']} day{'s' if g['x'] != 1 else ''} before the event" if g["x"] else ", gets out when it starts"
    out += f", gives up after {g['hold']} days"
    return f"Buys {what}{band} {when}; {out}."
