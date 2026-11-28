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
    # arbitrage: selling at home (after its cut) beats buying on the goblin auction house by g
    "arb": {"g": [0.03, 0.06, 0.1, 0.2, 0.35]},
    # matched pairs: the price ratio of an ore and its bar (convert) or two same-tier items (subst) sits z
    # deviations off its n-day median: buy the cheap side
    "pairs": {"n": [7, 10, 14, 21], "z": [1.5, 2.0, 2.5, 3.0], "pk": ["convert", "subst", "both"]},
    # a crafted good selling at m or more under (m < 0) or within m of what its materials cost
    "undercost": {"m": [-0.3, -0.2, -0.1, 0.0, 0.1]},
    # the materials of goods that sold at least m over their material cost on each of the last n days
    "mats": {"m": [0.25, 0.5, 1.0, 2.0], "n": [1, 3, 7]},
    # cost push (the Reagent watch, costpush.py): a crafted good whose materials got r dearer over k days (at most
    # double, and already up the day before, so one odd scan can't do it) while it moved less than mv itself:
    # crafting stops paying, crafters stop, supply thins and the good may catch up
    "costpush": {"k": [3, 5, 7], "r": [0.1, 0.15, 0.25, 0.4], "mv": [0.05, 0.1]},
    # demand pull: a crafted good jumped j or more over k days (already up the day before) while a material worth at
    # least sh of its material cost moved less than mv: buy the material before the crafters bid it up
    "pull": {"k": [3, 5, 7], "j": [0.15, 0.25, 0.4], "mv": [0.05, 0.1], "sh": [0.1, 0.25, 0.5]},
    # volatility squeeze: the ns-day wobble is under s of the nl-day wobble and the price clears its ns-day high by b
    "squeeze": {"ns": [3, 5], "nl": [14, 21], "s": [0.3, 0.5, 0.7], "b": [0.0, 0.03, 0.08]},
    # oscillator: n-day relative strength under lo (oversold)
    "rsi": {"n": [5, 7, 14], "lo": [15, 20, 25, 30, 35]},
    # the weekly reset: bd days from reset day (negative = before), when listings are under s of a week earlier;
    # sells sd days after the reset
    "reset": {"bd": [-3, -2, -1, 0, 1], "sd": [0, 1, 2, 3], "s": [0.6, 0.8, 1.0, 1.5]},
    # learned: a ridge regression over the 17 learned features, fitted each Monday on the last L days with
    # outcomes h days later (penalty lam per sample); buys predictions of at least thr over the market
    "ridge": {"h": [1, 3, 5, 7], "L": [14, 21, 28, 42], "lam": [0.1, 1.0, 10.0], "thr": [0.0, 0.01, 0.03, 0.06]},
}
STRATEGY_FAMILIES = tuple(FAMILIES)
LEARNED_FAMILIES = ("ridge",)
CONTROL_FAMILIES = ("random", "index")
META_FAMILIES = ("council", "hedge")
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
    "regime": ["any", "any", "any", "up", "down", "calm"],  # trade only in this market mood ("any" most often)
}
GENE_ORDER = ["family"] + sorted({k for f in FAMILIES.values() for k in f} | set(RANDOM_PARAMS) | {"v"}) + list(COMMON)


def key(g: dict) -> str:
    return json.dumps(g, sort_keys=True, separators=(",", ":"))


def _valid(g: dict) -> dict:
    """Fix combinations that make no sense (a ceiling under the floor, an event window that ends before it starts)."""
    if g.get("pmax") and g.get("pmin", 0) and g["pmax"] <= g["pmin"]:
        g["pmax"] = 0
    fam = g.get("family")
    if fam == "event" and g["d2"] <= g["d1"]:
        g["d2"] = next(v for v in FAMILIES["event"]["d2"] if v > g["d1"])
    if fam == "weekday" and g["ws"] == g["wb"]:
        g["ws"] = (g["wb"] + 2) % 7
    if fam in ("weekday", "reset"):
        g["hold"] = max(g["hold"], 7)            # the weekday is the exit; hold is only a backstop
    if fam == "forecast":
        g["hold"] = max(g["hold"], int(g["h"]))
    if fam == "ridge":
        g["hold"] = max(g["hold"], int(g["h"]))
        if g["L"] <= g["h"] + 7:
            g["L"] = next(v for v in FAMILIES["ridge"]["L"] if v > g["h"] + 7)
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


def hedge_genome(eta: float = 0.5) -> dict:
    """Online expert aggregation: fixed-share Hedge weights (AdaHedge step size) over the top challengers, hired
    Gladiators and cash, from their daily drift-neutral excess returns; buys what the heaviest experts ordered."""
    return {"family": "hedge", "eta": float(eta), "group": "all", "pmin": 0, "pmax": 0, "minq": 5, "size": 0.08,
            "maxpos": 10, "maxnew": 3, "patience": 1, "prem": 0.03, "every": 1, "pick": "strong", "tp": 0.15,
            "sl": 0.35, "hold": 7, "target": "fixed"}


def _grid(fam: str, k: str) -> list | None:
    if k in COMMON:
        return COMMON[k]
    if fam == "random":
        return RANDOM_PARAMS.get(k)
    return FAMILIES.get(fam, {}).get(k)


def mutate(g: dict, rng: np.random.Generator, n_genes: int | None = None, jump: float = 0.5) -> dict:
    """Change some genes (1-3, or n_genes): with probability 1 - jump step to a neighbouring grid value, otherwise
    draw a new one."""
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
        if rng.random() >= jump and len(vals) > 1:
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


# ------------------------------------------------------------------ self-adaptive mutation (Schwefel/Beyer ES style)
SA_DEFAULT = {"m": 1.5, "j": 0.5}
SA_TAU = 0.3


def sa_child(parents: list[dict], rng: np.random.Generator) -> dict:
    """A child's own mutation strength: the parents' (geometric mean), perturbed log-normally. `m` is the expected
    number of genes a mutation changes, `j` the chance a changed gene jumps anywhere instead of to a neighbour."""
    ps = [p for p in parents if p] or [SA_DEFAULT]
    m = float(np.exp(np.mean([np.log(max(0.5, float(p.get("m", 1.5)))) for p in ps])))
    jl = float(np.mean([np.log(max(1e-3, float(p.get("j", 0.5)))) - np.log(max(1e-3, 1 - float(p.get("j", 0.5)))) for p in ps]))
    m = float(np.clip(m * np.exp(SA_TAU * rng.normal()), 0.5, 4.0))
    jl = jl + SA_TAU * rng.normal()
    j = float(np.clip(1 / (1 + np.exp(-jl)), 0.05, 0.95))
    return {"m": round(m, 3), "j": round(j, 3)}


def sa_genes(sa: dict, rng: np.random.Generator) -> int:
    return 1 + int(rng.poisson(max(0.0, float(sa.get("m", 1.5)) - 1.0)))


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
    "floor": "Pawnbroker", "arb": "Smuggler", "pairs": "Haggler", "undercost": "Tinker", "mats": "Supplier",
    "costpush": "Alchemist", "pull": "Herbalist",
    "squeeze": "Stormcaller", "rsi": "Soothsayer", "reset": "Provisioner", "ridge": "Gnomish Engineer",
    "random": "Murloc", "index": "Hoard Keeper", "council": "Trade Princes",
    "hedge": "Trade Prince of the Scales",
}
FAMILY_IDEAS = {
    "dip": "buys dips under the recent median", "drop": "catches sharp one-to-three-day crashes",
    "laggard": "backs the group's worst performers", "trend": "rides prices that are rising",
    "leader": "chases the group's best performers", "breakout": "buys new highs",
    "scarce": "buys when listings dry up before the price moves", "flood": "buys after a flood of listings sinks the price",
    "demand": "buys when sales jump before the price moves", "event": "buys ahead of raids and holidays",
    "weekday": "trades the weekly cycle", "forecast": "follows the Ledger's own forecast",
    "floor": "buys at or under what a merchant pays",
    "arb": "buys on the goblin auction house what sells for more at home",
    "pairs": "buys the cheap side of a matched pair (ore and bar, cloth and bolt, same-tier herbs)",
    "undercost": "buys crafted goods selling under the cost of their materials",
    "mats": "buys the materials of goods that sell far above their cost",
    "costpush": "buys crafted goods whose materials got dearer while they stayed flat (cost push)",
    "pull": "buys the materials of crafted goods that jumped, before the materials follow (demand pull)",
    "squeeze": "buys the first move after a quiet spell", "rsi": "buys what has fallen day after day",
    "reset": "trades the weekly raid reset when supply runs short",
    "ridge": "a straight-line model of 17 signals, refitted every week",
    "random": "flips a coin (the luck line)", "index": "holds the biggest markets (the market's drift)",
    "council": "copies what the top 10% agree on", "hedge": "follows the elites that keep earning (exponential weights)",
}
WEEKDAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
REGIME_WORDS = {"up": "only while the market is rising", "down": "only while the market is falling",
                "calm": "only while the market is calm"}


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
    if f == "hedge":
        return ("Weighs this season's elites by what they keep earning (exponential weights, updated daily) and buys "
                "what the heaviest of them ordered today; sells at their median target, stop and hold.")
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
        "arb": lambda: f"on the goblin auction house when selling it at home pays {_pct(g['g'])} more after the cut",
        "pairs": lambda: (f"when its price against its {'bar or bolt' if g['pk'] == 'convert' else 'same-tier twin' if g['pk'] == 'subst' else 'match'}"
                          f" is {g['z']:g} deviations cheap vs the {g['n']}-day median"),
        "undercost": lambda: (f"when it sells {_pct(-g['m'])} under the cost of its materials" if g["m"] < 0 else
                              "when it sells at or under the cost of its materials" if g["m"] == 0 else
                              f"when it sells within {_pct(g['m'])} of the cost of its materials"),
        "mats": lambda: f"(materials of goods that sold {_pct(g['m'])} over their cost for {g['n']} day{'s' if g['n'] > 1 else ''})",
        "costpush": lambda: (f"when its materials got {_pct(g['r'])} dearer in {g['k']} days while it moved less than "
                             f"{_pct(g['mv'])} (crafting stops paying)"),
        "pull": lambda: (f"(materials worth {_pct(g['sh'])}+ of a crafted good that jumped {_pct(g['j'])} in {g['k']} days, "
                         f"before they move {_pct(g['mv'])})"),
        "squeeze": lambda: f"when its {g['ns']}-day wobble is under {_pct(g['s'])} of its {g['nl']}-day wobble and the price breaks out",
        "rsi": lambda: f"when its {g['n']}-day strength is under {g['lo']} (oversold)",
        "reset": lambda: (f"{abs(g['bd'])} day{'s' if abs(g['bd']) != 1 else ''} {'before' if g['bd'] < 0 else 'after'} the weekly reset"
                          if g["bd"] else "on reset day") + (f" when listings are under {_pct(g['s'])} of a week earlier" if g["s"] < 1.5 else ""),
        "ridge": lambda: f"when a straight-line model fitted on the last {g['L']} days predicts {_pct(g['thr'])} over the market in {g['h']} days",
        "random": lambda: "at random (a control: what luck looks like)",
    }[f]()
    band = ""
    if g.get("pmin") or g.get("pmax"):
        lo, hi = g.get("pmin") or 0, g.get("pmax") or 0
        band = (f" priced {_money(lo)}-{_money(hi)}" if lo and hi else f" over {_money(lo)}" if lo else f" under {_money(hi)}")
    if f == "weekday":
        out = f"sells on {WEEKDAYS[g['ws']]}"
    elif f == "reset":
        out = f"sells {g['sd']} day{'s' if g['sd'] != 1 else ''} after the reset" if g["sd"] else "sells on reset day"
    elif g.get("target") == "median" and f in ("dip", "drop", "laggard", "flood", "pairs", "rsi"):
        out = "sells when the price is back at its median (at least +2% after the cut)"
    else:
        out = f"sells at +{_pct(g['tp'])}"
    if g.get("sl"):
        out += f", stops out at -{_pct(g['sl'])}"
    if f == "event":
        out += f", gets out {g['x']} day{'s' if g['x'] != 1 else ''} before the event" if g["x"] else ", gets out when it starts"
    out += f", gives up after {g['hold']} days"
    mood = REGIME_WORDS.get(g.get("regime", "any"), "")
    return f"Buys {what}{band} {when}{(', ' + mood) if mood else ''}; {out}."
