"""Profession leveling path, priced from the latest auction data: `wowgold profession <name>`.

What the owner asked for (Dec 14): the addons and guides that show "the exact cost to level a profession right now
from auction house prices", built on our own data. This module finds the cheapest way from a skill to a target for
a profession described in `config/professions/<name>.yaml` and prices it from the newest hourly snapshots.

The model, per skill point s:
- A recipe gives a point with chance 1 below its yellow skill, (grey - s) / (grey - yellow) from yellow to grey, and
  0 at grey (the community formula used by every Classic leveling calculator; it reproduces timesaver.gg's craft
  counts to within a craft). Expected crafts for a point = 1 / chance; for a band of points, the sum.
- A point's cost = the recipe's reagent cost (each reagent at the cheaper of the auction house, a merchant, or a
  craft from the profession's own recipes) less what the made item sells to a merchant (or, with `--disenchant`, what it
  disenchants into when that is more), divided by the chance.
- Tools (Enchanting's rods) are crafted once, in order, and a recipe that needs one is closed until it is made. The
  dynamic program carries the number of tools made as its state, so a rod is made at the skill that pays best.
- Trainer trips: the home city's trainers can be visited any time; a far trainer (Sun Rock Retreat, Uldaman) teaches
  a recipe only at a visit made at or after its learn skill. The search tries 1 to 3 visits to each far stop and
  reports what each extra trip saves, so the owner can weigh a trip against its gold.
- A recipe on a long profession cooldown (Mooncloth's 95 hours, the transmutes; `crafting.cooldown_hours`) is no
  leveling step and is not used to make a reagent: its output is priced as bought. (Dec 19: the Tailoring path made
  73 Mooncloth in a row for 249-295, which the cooldown makes take most of a year.)
- A one-time recipe fee is charged once; a recipe whose fee costs more than it saves is dropped (greedy, re-run).
- Sources. By default the plan uses what anyone can get: trainer recipes, vendor patterns and traded drops
  (`auction`). A pattern that drops (`drop`), comes from a quest (`quest`), costs Merchant's Favor (`favor`), sits
  behind a reputation (`reputation`, with the standing in `requires`) or has no known source (`unknown`) is left out
  unless he already knows the recipe or `--sources` names the kind: the plan can't assume he has it (Dec 26: the
  Silithus and Hyjal patterns were planned as plain vendor buys while he was Neutral).

Prices: the median of the lowest listing over the last 24 hours of hourly snapshots on the primary house (falling
back to the last full market day's `min_med`), and the 14-day change of the daily `min_med` for "buy now or later".
Merchant goods use static/vendor_prices.json. Bags and bank of the character with the profession come off the list.

Crafts that sell (Dec 19): the path prices a craft at what a merchant pays for it. `auction_crafts` lists, beside
it, the recipes whose product sells on the auction house for more than its materials after the 5% cut, with the
whole market's sales a day, so a step that pays for itself there (Enchanting's wands) is not sold to a merchant.
It is a list to read: the search still counts merchant prices only, because a few sales a day can't take a whole
step's crafts.

Advice for a human: nothing here buys, crafts or clicks anything.
"""

from __future__ import annotations

import json
import math
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta, timezone
from itertools import combinations
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from .config import load_yaml
from .crafting import cooldown_hours

C = 10_000
INF = float("inf")
Z90 = 1.2816          # one-sided 90%: the crafts a step takes with bad luck, for the buy quantity
RISE = 0.10           # a 14-day change above this reads "rising: buy now"; below -RISE "falling: buy when needed"
DEFAULT_TRIP_G = 1.0  # a far trip is worth taking when it saves at least this much (the owner's 1g alert floor)
MAX_COOLDOWN_H = 2    # a recipe on a longer cooldown (Mooncloth 95 h, the transmutes) can't be crafted dozens of times in a
#                       row: it is no leveling step and no cheap source of a reagent; its output is bought instead
AH_CUT = 0.05         # the auction house keeps this share of a sale
SELLS_MIN_A_DAY = 2.0  # a craft is listed as selling only when the whole market moves at least this many a day
SELLS_MIN_GAIN = 0.10  # ... and it clears its materials by at least this share after the cut
DE_TABLE = "research/tailoring-2026-12-14/data/forever_disenchant_observed.json"
DE_MIN_SAMPLE = 30     # disenchants seen before a craft's disenchant value is trusted
SELLS_DAYS = 3         # full market days the sales and the untracked product's price are read over
STAY_CRAFTS = 40      # two visits to one trainer with at most this many crafts between are one trip: he crafts there
#                       (an enchant casts in about 5 s, so 40 crafts is a few minutes beside the trainer)


# ----------------------------------------------------------------------------------------------- the profession
@dataclass
class Recipe:
    name: str
    orange: int
    yellow: int
    green: int
    grey: int
    source: str
    fee: int | None
    tool: str | None
    reagents: dict[str, float]
    makes: str | None = None
    makes_qty: float = 1.0
    where: str | None = None
    faction: str | None = None
    tool_guess: bool = False
    pattern: str | None = None
    stop: str | None = None
    requires: str | None = None   # the standing or quest a pattern's tooltip asks for (text: the plan can't check it)

    @property
    def on_cooldown(self) -> bool:
        """True for a recipe with a profession cooldown too long to level on (MAX_COOLDOWN_H)."""
        h = cooldown_hours({"name": self.name})
        return h is not None and h > MAX_COOLDOWN_H

    @property
    def learn(self) -> int:
        """The skill a recipe can be learned at. Apprentice recipes listed at 5 are learned at 1 (Classic's rule)."""
        return 1 if self.orange <= 5 else self.orange

    def chance(self, s: int) -> float:
        if s < self.learn:
            return 0.0
        if s < self.yellow:
            return 1.0
        if s >= self.grey:
            return 0.0
        return (self.grey - s) / max(self.grey - self.yellow, 1)


@dataclass
class Profession:
    name: str
    cap: int
    ranks: list[dict]
    trainers: dict[str, list[dict]]
    tools: list[tuple[str, str]]      # [(key, recipe/item name)] in crafting order
    recipes: list[Recipe]
    sources: list[str] = field(default_factory=list)

    def recipe(self, name: str) -> Recipe | None:
        return next((r for r in self.recipes if r.name == name), None)

    def tool_index(self, key: str | None) -> int:
        """0 for no tool; i + 1 for the i-th tool."""
        if not key:
            return 0
        for i, (k, _) in enumerate(self.tools):
            if k == key:
                return i + 1
        raise ValueError(f"unknown tool {key!r}")


def load_profession(path: Path | str) -> Profession:
    d = load_yaml(path, {}) or {}
    recipes = []
    for row in d.get("recipes") or []:
        name, o, y, g, x, src, fee, tool, reag = row[:9]
        extra = row[9] if len(row) > 9 else {}
        recipes.append(Recipe(str(name), int(o), int(y), int(g), int(x), str(src), None if fee is None else int(fee),
                              tool, {str(k): float(v) for k, v in (reag or {}).items()}, extra.get("makes"),
                              float(extra.get("qty", 1)), extra.get("where"), extra.get("faction"),
                              bool(extra.get("tool_guess")), extra.get("pattern"), extra.get("stop"),
                              str(extra["requires"]) if extra.get("requires") else None))
    tools = [(str(k), str(v)) for k, v in (d.get("tools") or {}).items()]
    return Profession(str(d["profession"]), int(d.get("cap", 300)), list(d.get("ranks") or []),
                      dict(d.get("trainers") or {}), tools, recipes, list(d.get("sources") or []))


# ------------------------------------------------------------------------------------------------------- prices
@dataclass
class Price:
    copper: float | None
    src: str                    # ah | vendor | craft | none
    item: int | None = None
    d25: float | None = None    # units listed within 25% of the lowest (real supply)
    change14: float | None = None
    how: str | None = None      # the recipe, when crafting it is cheaper


def name_index(meta: dict[int, dict]) -> dict[str, list[int]]:
    out: dict[str, list[int]] = {}
    for i, m in (meta or {}).items():
        n = (m or {}).get("name")
        if n and not m.get("missing"):
            out.setdefault(n.lower(), []).append(int(i))
    return out


class Market:
    """Prices for named goods on one house, read from the data branch once."""

    def __init__(self, hourly: pd.DataFrame, daily: pd.DataFrame, meta: dict[int, dict], vendor: dict,
                 now: datetime, window_h: int = 24):
        self.meta, self.vendor, self.now = meta, {str(k): float(v) for k, v in (vendor or {}).items()}, now
        self.ids = name_index(meta)
        # item id -> [[material id, chance, average count, sample], ...]: set by `--disenchant` for an enchanter
        self.disenchant: dict[int, list] = {}
        self.latest: dict[int, dict] = {}
        self.data_ts: datetime | None = None
        if hourly is not None and not hourly.empty:
            h = hourly[hourly["ts"] > pd.Timestamp(now) - pd.Timedelta(hours=window_h)]
            if not h.empty:
                self.data_ts = h["ts"].max().to_pydatetime()
                last = h.sort_values("ts").groupby("item").tail(1).set_index("item")
                med = h.groupby("item")["min"].median()
                for i, p in med.items():
                    row = last.loc[i]
                    self.latest[int(i)] = {"min": float(p), "qty": float(row.get("qty") or 0),
                                           "d25": float(row.get("d25")) if pd.notna(row.get("d25")) else None}
        self.daily = daily if daily is not None else pd.DataFrame()
        self._day_px: dict[int, pd.Series] = {}
        self._day_sales: dict[int, float] = {}
        if not self.daily.empty:
            full = self.daily[pd.to_numeric(self.daily["hours_covered"], errors="coerce").fillna(0) >= 12]
            px = pd.to_numeric(full["min_med"], errors="coerce")
            full = full.assign(px=px.where(px > 0))
            for i, grp in full.groupby("item"):
                self._day_px[int(i)] = grp.set_index("day")["px"].dropna().sort_index()
            if "sold_lo" in full.columns:
                last = sorted(full["day"].unique())[-SELLS_DAYS:]
                recent = full[full["day"].isin(last)]
                sold = pd.to_numeric(recent["sold_lo"], errors="coerce").clip(lower=0).fillna(0)
                hours = pd.to_numeric(recent["hours_covered"], errors="coerce").fillna(0)
                tot = pd.DataFrame({"item": recent["item"], "sold": sold, "hours": hours}).groupby("item").sum()
                # a day the good was not listed has no row: its hours still count, with no sale
                span = float(recent.groupby("day")["hours_covered"].max().sum())
                self._day_sales = {int(i): float(r.sold) / span * 24 for i, r in tot.iterrows()} if span else {}

    def _pick(self, name: str) -> int | None:
        ids = self.ids.get(name.lower()) or []
        if not ids:
            return None
        listed = [i for i in ids if i in self.latest]
        if listed:
            return max(listed, key=lambda i: self.latest[i]["qty"])
        return min(ids)

    def change14(self, item: int) -> float | None:
        s = self._day_px.get(item)
        if s is None or len(s) < 4:
            return None
        end = date.fromisoformat(s.index[-1])
        b = s.tail(3).median()
        old = s[[date.fromisoformat(d) <= end - timedelta(days=14) for d in s.index]]
        if not len(old):
            return None
        a = old.tail(3).median()
        return float(b / a - 1) if a and b else None

    def price(self, name: str) -> Price:
        item = self._pick(name)
        if item is None:
            return Price(None, "none")
        ah, d25 = None, None
        if item in self.latest:
            ah, d25 = self.latest[item]["min"], self.latest[item]["d25"]
        elif item in self._day_px and len(self._day_px[item]):
            ah = float(self._day_px[item].iloc[-1])
        vend = self.vendor.get(str(item))
        ch = self.change14(item)
        if vend and (ah is None or vend <= ah):
            return Price(vend, "vendor", item, d25, ch)
        if ah:
            return Price(ah, "ah", item, d25, ch)
        return Price(None, "none", item, d25, ch)

    def ah_price(self, name: str) -> tuple[int | None, float | None]:
        """What a good lists for on the auction house (never a merchant's price): the 24-hour median of its lowest
        listing, or for a good outside the hourly list the median of its last full days, so one lone listing on
        one day does not set it."""
        item = self._pick(name)
        if item is None:
            return None, None
        if item in self.latest:
            return item, self.latest[item]["min"]
        s = self._day_px.get(item)
        if s is not None and len(s):
            return item, float(s.tail(SELLS_DAYS).median())
        return item, None

    def sales_a_day(self, item: int | None) -> float | None:
        """Units the whole market sold a day over the last full days (the daily rows' lower count), None unread."""
        return self._day_sales.get(item) if item is not None else None

    def sell_to_vendor(self, name: str) -> float:
        item = self._pick(name)
        return float(((self.meta.get(item) or {}).get("sell") or 0)) if item is not None else 0.0

    def _ah_by_id(self, item: int) -> float | None:
        if item in self.latest:
            return self.latest[item]["min"]
        s = self._day_px.get(item)
        return float(s.tail(SELLS_DAYS).median()) if s is not None and len(s) else None

    def disenchant_value(self, name: str) -> float | None:
        """What one of a craft disenchants into, at the auction house after the cut, from the observed counts.
        None when the table has no row for it, the sample is thin or a material has no price."""
        item = self._pick(name)
        rows = self.disenchant.get(item) if item is not None else None
        if not rows or min(int(r[3]) for r in rows) < DE_MIN_SAMPLE:
            return None
        total = 0.0
        for mat, chance, count, _ in rows:
            px = self._ah_by_id(int(mat))
            if px is None:
                return None
            total += float(chance) * float(count) * px * (1 - AH_CUT)
        return total

    def craft_value(self, name: str) -> tuple[float, str]:
        """What a finished craft is worth to him and how: a merchant, or disenchanted when that pays more."""
        vend, de = self.sell_to_vendor(name), self.disenchant_value(name)
        return (de, "disenchant") if de is not None and de > vend else (vend, "merchant")

    def merchant_cost(self, name: str) -> float | None:
        """A pattern's merchant price (the Formula item's `buy`)."""
        item = self._pick(name)
        b = (self.meta.get(item) or {}).get("buy") if item is not None else None
        return float(b) if b else None


def unit_costs(prof: Profession, market: Market) -> dict[str, Price]:
    """Every reagent's cheapest unit: buy (AH or merchant) or craft it with the profession (one level deep)."""
    names = {m for r in prof.recipes for m in r.reagents} | {r.makes for r in prof.recipes if r.makes}
    out = {n: market.price(n) for n in names if n}
    for r in prof.recipes:
        if not r.makes or r.makes not in out or r.name in {t for _, t in prof.tools} or r.on_cooldown:
            continue
        parts = [out.get(m) or market.price(m) for m in r.reagents]
        if any(p.copper is None for p in parts):
            continue
        per = sum(p.copper * q for p, q in zip(parts, r.reagents.values())) / max(r.makes_qty, 1)
        cur = out[r.makes]
        if cur.copper is None or per < cur.copper:
            out[r.makes] = Price(per, "craft", cur.item, cur.d25, cur.change14, r.name)
    return out


def auction_crafts(prof: Profession, costs: dict[str, Price], market: Market, setup: Setup,
                   top: int = 10) -> list[dict]:
    """Recipes up to the target whose product sells on the auction house for more than its materials.

    One row a recipe: materials a unit (the path's own unit costs), the auction price, what is left after the cut,
    the whole market's sales a day and whether a craft still gives skill at his start. Kept: a gain of at least
    SELLS_MIN_GAIN of the materials and SELLS_MIN_A_DAY sales a day, so a lone high listing is not a market.
    Ranked by gain x sales a day (the gold the whole market pays for that craft's work in a day)."""
    tools = {t for _, t in prof.tools}
    rows = []
    for r in prof.recipes:
        if not r.makes or r.name in tools or r.on_cooldown or r.learn >= setup.target:
            continue
        if r.name not in setup.known and ((r.faction and r.faction != setup.faction)
                                          or r.source not in (*setup.sources, "vendor")):
            continue
        parts = [costs.get(m) for m in r.reagents]
        if any(p is None or p.copper is None for p in parts):
            continue
        cost = sum(p.copper * q for p, q in zip(parts, r.reagents.values())) / max(r.makes_qty, 1)
        item, ah = market.ah_price(r.makes)
        sales = market.sales_a_day(item)
        if not ah or not cost or sales is None or sales < SELLS_MIN_A_DAY:
            continue
        gain = ah * (1 - AH_CUT) - cost
        if gain < SELLS_MIN_GAIN * cost:
            continue
        rows.append({"recipe": r.name, "makes": r.makes, "learn": r.learn, "grey": r.grey, "source": r.source,
                     "stop": r.stop, "known": r.name in setup.known, "requires": r.requires, "cost": cost, "ah": ah, "gain": gain,
                     "sales": sales, "points": r.chance(max(setup.start, r.learn)) > 0})
    rows.sort(key=lambda x: -x["gain"] * x["sales"])
    return rows[:top]


# ---------------------------------------------------------------------------------------------------- the search
@dataclass
class Setup:
    start: int
    target: int
    faction: str = "horde"
    level: int | None = None
    sources: tuple[str, ...] = ("trainer", "vendor", "auction")
    known: frozenset[str] = frozenset()     # recipes he already knows (any source counts)
    tools_have: int = 0                     # tools already made, in order
    exclude: frozenset[str] = frozenset()
    vendor_stops: frozenset[str] = frozenset()   # vendors off the trainer trips worth a detour (by stop name)
    cap_now: int | None = None              # his current skill cap (the addon's `max`): ranks above it are paid


def trainer_for(prof: Profession, faction: str, r: Recipe) -> dict | None:
    """The first trainer that teaches a recipe: `teaches_to` is the highest learn skill a trainer teaches, so a
    recipe learned at a rank's cap belongs to that rank's trainer. Dec 26: with `<` Enchant Boots - Minor Speed and
    Enchant Gloves - Strength (learned at 225) were sent to Annora in Uldaman, though the Expert trainers teach them
    (Wowhead Forever spell 13890) and he knows Minor Speed at a cap of 225."""
    for t in sorted(prof.trainers.get(faction) or [], key=lambda t: t["teaches_to"]):
        if r.learn <= int(t["teaches_to"]):
            return t
    return None


def home_stop(prof: Profession, faction: str) -> str:
    ts = sorted(prof.trainers.get(faction) or [], key=lambda t: t["teaches_to"])
    return ts[0]["stop"] if ts else "home"


def far_stops(prof: Profession, faction: str) -> list[dict]:
    """The trainers that are a trip, in skill order: {stop, teaches_to, rank (trained there), window (lo, hi): the
    skills a first visit must fall in to train that rank before the previous cap stops the skill}."""
    home = home_stop(prof, faction)
    ranks = sorted(prof.ranks, key=lambda r: int(r["cap"]))
    out = []
    for t in sorted(prof.trainers.get(faction) or [], key=lambda t: t["teaches_to"]):
        if t["stop"] == home or t["stop"] in [o["stop"] for o in out]:
            continue
        rk = next((r for r in ranks if int(r["cap"]) == int(t["teaches_to"])), None)
        prev = max([int(r["cap"]) for r in ranks if int(r["cap"]) < int(t["teaches_to"])] or [1])
        lo = int(rk["at"]) if rk else prev
        out.append({"stop": t["stop"], "teaches_to": int(t["teaches_to"]), "rank": rk, "window": (lo, prev)})
    return out


def rank_for_cap(prof: Profession, s: int) -> dict | None:
    """The rank needed to raise skill s to s + 1."""
    for rk in sorted(prof.ranks, key=lambda r: r["cap"]):
        if s < int(rk["cap"]):
            return rk
    return None


class Search:
    """Expected-cost dynamic program over (skill, tools made) for a set of trainer visits."""

    def __init__(self, prof: Profession, costs: dict[str, Price], market: Market, setup: Setup):
        self.prof, self.costs, self.market, self.setup = prof, costs, market, setup
        self.home = home_stop(prof, setup.faction)
        self.far = far_stops(prof, setup.faction)
        self.tool_names = [n for _, n in prof.tools]
        S = prof.cap + 1
        rows, self.usable = [], []
        for r in prof.recipes:
            if not self._allowed(r):
                continue
            c = self.recipe_cost(r)
            if c is None:
                continue
            if r.makes and r.name in self.tool_names:   # extra copies of a tool are sold
                c -= self.market.craft_value(r.makes)[0] * r.makes_qty
            ch = np.array([self.points(r, s) for s in range(S)])
            with np.errstate(divide="ignore"):
                per = np.where(ch > 0, c / np.maximum(ch, 1e-9), INF)
            rows.append(per)
            self.usable.append(r)
        self.per_point = np.array(rows) if rows else np.zeros((0, S))
        self.tool_of = np.array([prof.tool_index(r.tool) for r in self.usable])
        # makes_tool[j]: the tool's 0-based order when recipe j makes one, else -1. A second copy is an ordinary
        # craft (sold to a merchant); the first is the tool itself, a state change.
        self.makes_tool = np.array([self.tool_names.index(r.name) if r.name in self.tool_names else -1
                                    for r in self.usable])
        self.tool_row = {int(t): j for j, t in enumerate(self.makes_tool) if t >= 0}

    def _allowed(self, r: Recipe) -> bool:
        st = self.setup
        if r.name in st.exclude or r.on_cooldown:
            return False
        if r.name in st.known:
            return True
        if r.source not in st.sources:
            return False
        if r.faction and r.faction != st.faction:
            return False
        # a vendor off the trainer trips is a detour he asks for; so is a vendor behind a standing (`reputation`),
        # which is offered only when --sources names it: the plan can't see his standing (Recipe.requires is text)
        if r.source in ("vendor", "reputation") and r.stop \
                and r.stop not in {self.home, *[f["stop"] for f in self.far]} and r.stop not in st.vendor_stops:
            return False
        return True

    def points(self, r: Recipe, s: int) -> float:
        """Expected skill points one craft of r gives at skill s, counting the reagents the plan crafts for it.

        A Linen Bag takes 3 Bolts of Linen Cloth; when the plan makes those bolts (the reagent's cheapest source is
        the profession's own recipe), each bolt is a craft that can raise the skill too. Dec 23: leaving them out
        made the 1-65 step about 175 bags and 1,850 Linen, while the owner reached the wool recipes with most of
        his Linen left. Only one level deep, like unit_costs.
        """
        pts = r.chance(s)
        for m, q in r.reagents.items():
            p = self.costs.get(m)
            if p is None or p.src != "craft" or not p.how:
                continue
            sub = self.prof.recipe(p.how)
            if sub is None or sub.on_cooldown:
                continue
            pts += q / max(sub.makes_qty, 1) * sub.chance(s)
        return pts

    def recipe_cost(self, r: Recipe) -> float | None:
        """Copper per craft: reagents less what the made item sells to a merchant (tools are kept, not sold)."""
        total = 0.0
        for m, q in r.reagents.items():
            p = self.costs.get(m)
            if p is None or p.copper is None:
                return None
            total += p.copper * q
        if r.makes and r.name not in self.tool_names:
            total -= self.market.craft_value(r.makes)[0] * r.makes_qty
        return total

    def learn_from(self, r: Recipe, visits: dict[str, list[int]]) -> int | None:
        """The first skill a recipe is usable at under these visits (None: never on this plan)."""
        st = self.setup
        if r.name in st.known:
            return 1
        if r.source == "trainer":
            t = trainer_for(self.prof, st.faction, r)
            if t is None:
                return None
            if t["stop"] == self.home:
                return r.learn
            # a far trainer teaches it at a visit at or after its learn skill; the last trainer teaches every rank
            opts = [v for v in visits.get(t["stop"], []) if v >= r.learn]
            last = self.far[-1]["stop"] if self.far else None
            if last and last != t["stop"]:
                opts += [v for v in visits.get(last, []) if v >= r.learn]
            return min(opts) if opts else None
        if r.stop and r.stop in visits:   # a vendor at a trainer stop: bought on the first visit, learned at skill
            vs = visits.get(r.stop) or []
            return max(r.learn, min(vs)) if vs else None
        return r.learn

    def cap_ok(self, visits: dict[str, list[int]]) -> np.ndarray:
        """ok[s]: the plan has trained the rank that lets skill s rise (and his level allows it)."""
        S = self.prof.cap + 1
        ok = np.zeros(S, dtype=bool)
        lvl = self.setup.level
        for s in range(S):
            rk = rank_for_cap(self.prof, s)
            if rk is None or (lvl is not None and lvl < int(rk.get("level") or 0)):
                continue
            f = next((f for f in self.far if f["rank"] is rk), None)
            if f is None:
                ok[s] = True
                continue
            # trained at its own stop, or at a later far stop (the last trainer teaches every rank: assumption)
            later = [g["stop"] for g in self.far if g["teaches_to"] >= f["teaches_to"]]
            ok[s] = any(int(rk["at"]) <= v <= s for st in later for v in visits.get(st, []))
        return ok

    def run(self, visits: dict[str, list[int]]) -> dict | None:
        st, prof = self.setup, self.prof
        T, K = st.target, len(prof.tools)
        avail = np.array([self.learn_from(r, visits) or 10**6 for r in self.usable])
        cap = self.cap_ok(visits)
        S = prof.cap + 1
        n = len(self.usable)
        if n == 0:
            return None
        # best ordinary craft per (skill, tools made): recipes open by then, their tool made, a tool's spare copy
        opened = avail[:, None] <= np.arange(S)[None, :]
        best_c = np.full((S, K + 1), INF)
        best_j = np.zeros((S, K + 1), dtype=int)
        for k in range(K + 1):
            usable = ((self.tool_of <= k) & (self.makes_tool < 0)) | ((self.makes_tool >= 0) & (self.makes_tool < k))
            vals = np.where(opened & usable[:, None], self.per_point, INF)
            best_j[:, k] = np.argmin(vals, axis=0)
            best_c[:, k] = vals[best_j[:, k], np.arange(S)]
        tool_cost = {k: (self.recipe_cost(self.usable[j]) or 0.0) for k, j in self.tool_row.items()}
        E = np.full((T + 1, K + 1), INF)
        choice: dict[tuple[int, int], tuple[str, int]] = {}
        E[T, :] = 0.0
        for s in range(T - 1, st.start - 1, -1):
            if not cap[s]:
                continue
            for k in range(K, -1, -1):
                best, how = INF, None
                c = best_c[s, k]
                if c < INF and E[s + 1, k] < INF:
                    best, how = c + E[s + 1, k], ("craft", int(best_j[s, k]))
                jj = self.tool_row.get(k)
                if k < K and jj is not None and avail[jj] <= s and self.tool_of[jj] <= k:
                    p = self.usable[jj].chance(s)
                    cost = tool_cost[k]
                    if p >= 1:
                        v = cost + E[s + 1, k + 1]
                    elif p > 0:
                        v = cost + p * E[s + 1, k + 1] + (1 - p) * E[s, k + 1]
                    else:
                        v = cost + E[s, k + 1]
                    if v < best:
                        best, how = v, ("tool", jj)
                E[s, k] = best
                if how:
                    choice[(s, k)] = how
        k0 = min(st.tools_have, K)
        if E[st.start, k0] == INF:
            return None
        path, s, k = [], st.start, k0
        guard = 0
        while s < T and guard < 2000:
            guard += 1
            kind, j = choice[(s, k)]
            r = self.usable[j]
            p = r.chance(s) if kind == "tool" else self.points(r, s)
            if kind == "tool":
                path.append({"skill": s, "recipe": r.name, "chance": p, "crafts": 1.0, "var": 0.0,
                             "cost": tool_cost[k], "tool": True})
                k += 1
                if p >= 0.5:
                    s += 1
                continue
            path.append({"skill": s, "recipe": r.name, "chance": min(p, 1.0), "crafts": 1 / p,
                         "var": max(1 - p, 0.0) / p ** 2,
                         "cost": float(self.per_point[j, s]), "tool": False})
            s += 1
        return {"expected": float(E[st.start, k0]), "path": path, "visits": visits}


def fees_of(prof: Profession, market: Market, setup: Setup, used: set[str]) -> tuple[float, list[dict], int]:
    """(copper, [{recipe, fee, how}], fees not listed) for the recipes a plan uses that he doesn't know yet."""
    total, rows, unknown = 0.0, [], 0
    for name in sorted(used):
        r = prof.recipe(name)
        if r is None or name in setup.known:
            continue
        fee = r.fee
        if r.source in ("vendor", "reputation") and r.pattern:
            mp = market.merchant_cost(r.pattern)
            fee = int(mp) if mp else fee
        if r.source == "auction" and r.pattern:   # a traded world drop: today's listing is the fee
            _, px = market.ah_price(r.pattern)
            fee = int(px) if px else None
        if fee is None or (r.source in ("vendor", "reputation") and not fee):
            unknown += 1
            rows.append({"recipe": name, "fee": None, "source": r.source})
            continue
        total += fee
        rows.append({"recipe": name, "fee": fee, "source": r.source})
    return total, rows, unknown


def plan_total(prof, market, setup, res) -> tuple[float, float, list[dict], int]:
    used = {p["recipe"] for p in res["path"]}
    fee, rows, unknown = fees_of(prof, market, setup, used)
    return res["expected"] + fee, fee, rows, unknown


def search(prof: Profession, costs: dict[str, Price], market: Market, setup: Setup,
           max_visits: int = 3, trip_g: float = DEFAULT_TRIP_G) -> dict:
    """The cheapest plan for each number of far trips, and the one to take (an extra trip must save trip_g gold).

    1. A free plan (every far stop visited at every useful skill) names the recipes worth having.
    2. Every schedule is tried jointly: each far stop's first visit inside its rank window, then up to max_visits - 1
       more at the learn skills of those recipes. The last trainer teaches every recipe and rank (assumption).
    3. On the chosen schedule, a recipe whose fee costs more than it saves is dropped (greedy, re-run)."""
    base = Search(prof, costs, market, setup)
    far = [f for f in base.far if f["window"][0] < setup.target and f["teaches_to"] > setup.start]
    teach: dict[str, set[int]] = {f["stop"]: set() for f in far}
    for r in base.usable:
        t = trainer_for(prof, setup.faction, r)
        if r.name in setup.known:
            continue
        for f in far:
            mine = (t is not None and t["stop"] == f["stop"]) or r.stop == f["stop"] \
                or (f is far[-1] and r.source == "trainer" and t is not None and t["stop"] != base.home)
            if mine and f["window"][0] <= r.learn < setup.target:
                teach[f["stop"]].add(r.learn)
    # a far trainer is a trip only when the climb needs its rank or it teaches a recipe on the way: 200 to 225 in
    # Tailoring needs no Artisan trip to Tarren Mill (Dec 19)
    far = [f for f in far if f["rank"] is None or f["window"][1] < setup.target or teach[f["stop"]]]
    if not far:
        sc, res, base, setup = _prune_fees(prof, costs, market, setup, base, {})
        return {"visits": {}, "options": [], "trips": 0, "result": res, "search": base, "setup": setup, "total": sc}
    free = {f["stop"]: sorted(teach[f["stop"]] | {max(f["window"][0], setup.start)}) for f in far}
    fr = base.run(free)
    useful: dict[str, set[int]] = {f["stop"]: set() for f in far}
    if fr is not None:
        for name in {p["recipe"] for p in fr["path"]}:
            r = prof.recipe(name)
            for f in far:
                if r is not None and r.learn in teach[f["stop"]]:
                    useful[f["stop"]].add(r.learn)

    def schedules(f: dict) -> list[list[int]]:
        lo, hi = f["window"]
        lo = max(lo, setup.start)
        firsts = sorted({v for v in teach[f["stop"]] | {lo} if lo <= v <= max(hi, lo)})
        out = []
        for first in firsts:
            rest = sorted(v for v in useful[f["stop"]] if v > first)
            for n in range(0, max_visits):
                out += [[first, *more] for more in combinations(rest, n)]
        return out

    def score(v: dict[str, list[int]], srch: Search) -> tuple[float, dict | None]:
        r = srch.run(v)
        if r is None:
            return INF, None
        return plan_total(prof, market, setup, r)[0], r

    best_by_trips: dict[int, tuple[float, dict[str, list[int]]]] = {}
    lists = [schedules(f) for f in far]

    def walk(i: int, cur: dict[str, list[int]]) -> None:
        if i == len(far):
            sc, r = score(cur, base)
            n = physical_trips(cur, r["path"]) if r else sum(len(v) for v in cur.values())
            nv = sum(len(v) for v in cur.values())
            old = best_by_trips.get(n)
            # cheaper wins; within a copper, fewer visits win
            if old is None or sc < old[0] - 1 or (abs(sc - old[0]) <= 1 and nv < sum(len(v) for v in old[1].values())):
                best_by_trips[n] = (sc, {k: list(v) for k, v in cur.items()})
            return
        for sch in lists[i]:
            cur[far[i]["stop"]] = sch
            walk(i + 1, cur)
        cur.pop(far[i]["stop"], None)

    walk(0, {})
    feasible = sorted(n for n, (sc, _) in best_by_trips.items() if sc < INF)
    if not feasible:
        return {"visits": {}, "options": [], "trips": 0, "result": None, "search": base, "setup": setup, "total": INF}
    pick = feasible[0]
    for n in feasible[1:]:
        if best_by_trips[pick][0] - best_by_trips[n][0] >= trip_g * C:
            pick = n
    visits = best_by_trips[pick][1]
    sc, res, base, setup = _prune_fees(prof, costs, market, setup, base, visits)
    options = [{"trips": n, "total": best_by_trips[n][0], "visits": best_by_trips[n][1]} for n in feasible]
    return {"visits": visits, "options": options, "trips": pick, "result": res, "search": base, "setup": setup,
            "total": sc}


def physical_trips(visits: dict[str, list[int]], path: list[dict]) -> int:
    """Trips he travels: a visit to a stop he left at most STAY_CRAFTS crafts earlier is the same trip (he stays and
    crafts beside the trainer until the next recipe opens)."""
    crafts_at = {}
    total = 0.0
    for p in path:
        crafts_at[p["skill"]] = total
        total += p["crafts"]
    n = 0
    for vs in visits.values():
        vs = sorted(vs)
        n += 1
        for a, b in zip(vs, vs[1:]):
            between = crafts_at.get(b, total) - crafts_at.get(a, 0.0)
            if between > STAY_CRAFTS:
                n += 1
    return n


def _prune_fees(prof, costs, market, setup, base, visits):
    """Drop, one at a time, a recipe whose one-time fee costs more than it saves on these visits."""
    def score(srch, st):
        r = srch.run(visits)
        return (INF, None) if r is None else (plan_total(prof, market, st, r)[0], r)

    exclude = set(setup.exclude)
    sc, res = score(base, setup)
    improved = True
    while improved and res is not None:
        improved = False
        _, _, rows, _ = plan_total(prof, market, setup, res)
        for row in sorted(rows, key=lambda r: -(r["fee"] or 0)):
            if not row["fee"]:
                continue
            trial = Setup(**{**setup.__dict__, "exclude": frozenset(exclude | {row["recipe"]})})
            s2 = Search(prof, costs, market, trial)
            sc2, r2 = score(s2, trial)
            if sc2 < sc - 1:
                exclude.add(row["recipe"])
                base, sc, res, setup = s2, sc2, r2, trial
                improved = True
                break
    return sc, res, base, setup


# -------------------------------------------------------------------------------------------------- the plan
def steps_of(path: list[dict]) -> list[dict]:
    """Consecutive points on one recipe become a step: {from, to, recipe, crafts, crafts90, cost}."""
    out: list[dict] = []
    for p in path:
        if out and out[-1]["recipe"] == p["recipe"] and not p["tool"] and not out[-1]["tool"]:
            st = out[-1]
            st["to"] = p["skill"] + 1
            st["crafts"] += p["crafts"]
            st["var"] += p["var"]
            st["cost"] += p["cost"]
            st["min_chance"] = min(st["min_chance"], p["chance"])
        else:
            out.append({"from": p["skill"], "to": p["skill"] + (1 if (not p["tool"] or p["chance"] >= 0.5) else 0),
                        "recipe": p["recipe"], "crafts": p["crafts"], "var": p["var"], "cost": p["cost"],
                        "tool": p["tool"], "min_chance": p["chance"]})
    for st in out:
        st["crafts90"] = st["crafts"] + Z90 * math.sqrt(st["var"])
    return out


def build_plan(prof: Profession, market: Market, setup: Setup, held: dict[str, int] | None = None,
               max_visits: int = 3, trip_g: float = DEFAULT_TRIP_G) -> dict:
    costs = unit_costs(prof, market)
    found = search(prof, costs, market, setup, max_visits, trip_g)
    res, srch, setup = found["result"], found["search"], found["setup"]
    if res is None:
        return {"ok": False, "why": "no path: a rank, a rod or a priced reagent is missing", "setup": setup}
    visits = dict(found["visits"])
    opts = [dict(o) for o in found["options"]]
    for o in opts:   # the chosen schedule's total is the one after its fee-heavy recipes were dropped
        if o["trips"] == found["trips"]:
            o["total"] = found["total"]
    trips = {"chosen": found["trips"], "options": opts}
    total, fee, fee_rows, fee_unknown = plan_total(prof, market, setup, res)
    # vendor recipes off the route: what a detour to each would save on these trainer visits
    detours = []
    on = {srch.home, *visits}
    for stop in sorted({r.stop for r in prof.recipes if r.source == "vendor" and r.stop and r.stop not in on
                        and (not r.faction or r.faction == setup.faction) and r.learn < setup.target}):
        trial = Setup(**{**setup.__dict__, "vendor_stops": frozenset(setup.vendor_stops | {stop})})
        r2 = Search(prof, costs, market, trial).run(visits)
        if r2 is None:
            continue
        t2 = plan_total(prof, market, trial, r2)[0]
        used = sorted({p["recipe"] for p in r2["path"]} & {r.name for r in prof.recipes if r.stop == stop})
        # only what the vendor sells to anyone: a pattern behind a standing at the same stop is not an offer
        detours.append({"stop": stop, "saves": total - t2 if used else 0.0, "recipes": used,
                        "offers": sorted(r.name for r in prof.recipes if r.stop == stop and r.source == "vendor"
                                         and r.learn < setup.target)})
    steps = steps_of(res["path"])
    by_recipe = {r.name: r for r in prof.recipes}
    # materials per step (a leg = the steps between two trainer stops). Items the plan makes and later uses (bolts,
    # Motes) go into a pool that later steps draw from before anything is bought; what is left is sold at the end.
    stops = sorted({(v, stop) for stop, vs in visits.items() for v in vs})
    held = dict(held or {})
    need: dict[str, dict] = {}
    reagent_names = {m for st in steps for m in by_recipe[st["recipe"]].reagents}
    pool: dict[str, float] = {}

    def unit(m: str) -> float:
        p = market.price(m) if costs[m].src == "craft" else costs[m]
        return p.copper or 0.0

    for st in steps:
        r = by_recipe[st["recipe"]]
        leg = sum(1 for v, _ in stops if v <= st["from"])
        st["leg"] = leg
        st["mats"], exp = {}, {}
        for m, q in r.reagents.items():
            w90, wx = q * st["crafts90"], q * st["crafts"]
            take = min(pool.get(m, 0.0), wx)
            if take > 0:
                pool[m] -= take
                w90, wx = w90 * (wx - take) / wx, wx - take
            if wx <= 1e-9:
                continue
            p = costs[m]
            parts = ([(m2, q2 / max(by_recipe[p.how].makes_qty, 1)) for m2, q2 in by_recipe[p.how].reagents.items()]
                     if p.src == "craft" and p.how else [(m, 1.0)])
            for m2, k in parts:
                st["mats"][m2] = st["mats"].get(m2, 0) + w90 * k
                exp[m2] = exp.get(m2, 0) + wx * k
        st["sells"], st["sells_how"] = 0.0, "merchant"
        if r.makes and r.name not in srch.tool_names:
            made = st["crafts"] * r.makes_qty
            if r.makes in reagent_names:
                pool[r.makes] = pool.get(r.makes, 0.0) + made
            else:
                each, how = market.craft_value(r.makes)
                st["sells"], st["sells_how"] = each * made, how
        st["cost"] = sum(unit(m2) * a for m2, a in exp.items())
        for m2, amt in st["mats"].items():
            row = need.setdefault(m2, {"name": m2, "qty": 0.0, "exp": 0.0, "first_leg": leg, "first_skill": st["from"]})
            row["qty"] += amt
            row["exp"] += exp.get(m2, 0.0)
    surplus = {m: left for m, left in pool.items() if left > 0.5}
    surplus_sells = sum(market.craft_value(m)[0] * left for m, left in surplus.items())
    shopping = []
    for m, row in need.items():
        p = market.price(m) if costs[m].src == "craft" else costs[m]
        q = math.ceil(row["qty"] - 1e-9)
        have = min(int(held.get(m, 0)), q)
        buy = q - have
        ch = p.change14
        rising, falling = ch is not None and ch > RISE, ch is not None and ch < -RISE
        if row["first_leg"] == 0:
            when = "now"
        elif rising:
            when = f"now: rising, needed at {row['first_skill']}"
        elif falling:
            when = f"at {row['first_skill']}: falling"
        else:
            when = f"any time before {row['first_skill']}"
        timing = "rising" if rising else ("falling" if falling else "steady")
        shopping.append({"name": m, "qty": q, "have": have, "buy": buy, "price": p.copper, "src": p.src,
                         "first_skill": row["first_skill"],
                         "cost": (p.copper or 0) * buy, "d25": p.d25, "change14": ch, "timing": timing,
                         "leg": row["first_leg"], "when": when, "thin": bool(p.d25 is not None and buy > p.d25)})
    shopping.sort(key=lambda r: (r["leg"], -r["cost"]))
    # only the ranks the climb needs: 200 to 225 stays under Expert's cap, so Artisan is not paid for it (Dec 19)
    needed = {rank_for_cap(prof, s)["name"] for s in range(setup.start, setup.target) if rank_for_cap(prof, s)}
    if setup.cap_now:   # a rank is still to pay when his cap is below its cap (at 150 of 150, Expert is due)
        ranks = [rk for rk in prof.ranks if int(rk["cap"]) > setup.cap_now and rk["name"] in needed]
    else:
        ranks = [rk for rk in prof.ranks if rk["name"] in needed
                 and not (setup.start > int(rk["at"]) and setup.start > 1)]
    rank_total = float(sum(int(rk["fee"]) for rk in ranks))
    mats = sum(unit(m) * row["exp"] for m, row in need.items())
    sell_back = sum(st["sells"] for st in steps) + surplus_sells
    net = mats - sell_back
    return {
        "ok": True, "profession": prof.name, "setup": setup, "steps": steps, "shopping": shopping,
        "visits": visits, "trips": trips, "fees": fee_rows, "fee_total": fee, "fee_unknown": fee_unknown,
        "ranks": ranks, "rank_total": rank_total, "mats_expected": mats, "surplus": surplus,
        "sell_back": sell_back, "net_mats": net,
        "sold_how": "disenchanted or sold to a merchant" if market.disenchant else "sold to a merchant", "dp_expected": res["expected"],
        "total": net + fee + rank_total, "crafts": sum(st["crafts"] for st in steps),
        "crafts90": sum(st["crafts90"] for st in steps), "buy_total": sum(r["cost"] for r in shopping),
        "detours": detours, "data_ts": market.data_ts, "auction_crafts": auction_crafts(prof, costs, market, setup),
        "stops": _stops(prof, setup, visits, steps, by_recipe, ranks, srch),
        # recipes on the path he does not know yet whose pattern asks for a standing or a quest
        "requires": {st["recipe"]: by_recipe[st["recipe"]].requires for st in steps
                     if by_recipe[st["recipe"]].requires and st["recipe"] not in setup.known},
    }


def _stops(prof, setup, visits, steps, by_recipe, ranks, srch) -> list[dict]:
    """What to learn where: the home trainer at each new recipe, each far visit with its rank and recipes."""
    home = srch.home
    used = []
    for st in steps:
        if st["recipe"] not in used:
            used.append(st["recipe"])
    first_use = {}
    for st in steps:
        first_use.setdefault(st["recipe"], st["from"])
    out: dict[tuple[int, str], dict] = {}
    for name in used:
        r = by_recipe[name]
        if name in setup.known:
            continue
        lf = srch.learn_from(r, visits)
        if r.source == "trainer":
            t = trainer_for(prof, setup.faction, r)
            stop = t["stop"] if t else "?"
            if stop != home:
                vs = sorted(v for v in visits.get(stop, []) if v >= r.learn)
                last = srch.far[-1]["stop"] if srch.far else None
                alt = sorted(v for v in visits.get(last, []) if v >= r.learn) if last and last != stop else []
                choices = [(v, stop) for v in vs] + [(v, last) for v in alt]
                at, stop = min(choices) if choices else (lf, stop)
            else:
                at = r.learn
        else:
            stop = r.stop or (r.where or r.source)
            at = r.learn
        key = (at if stop != home else at, stop)
        row = out.setdefault(key, {"skill": at, "stop": stop, "learn": [], "rank": None})
        row["learn"].append(name)
    for stop, vs in visits.items():
        for v in vs:
            out.setdefault((v, stop), {"skill": v, "stop": stop, "learn": [], "rank": None})
    for rk in ranks:
        at = int(rk["at"])
        far = [(k, row) for k, row in out.items() if row["stop"] != home and row["skill"] >= at
               and row["skill"] < int(rk["cap"])]
        if int(rk["at"]) >= 125 and far:   # Expert and Artisan are trained on the first far visit that reaches them
            k, row = min(far, key=lambda kr: kr[0][0])
            row["rank"] = rk["name"]
        else:
            row = out.setdefault((max(at, setup.start), home), {"skill": max(at, setup.start), "stop": home,
                                                                   "learn": [], "rank": None})
            row["rank"] = rk["name"]
    return [out[k] for k in sorted(out, key=lambda k: (k[0], k[1]))]


# ----------------------------------------------------------------------------------------------------- render
def g(c: float | None) -> str:
    if c is None:
        return "?"
    c = int(round(c))
    gold, rest = divmod(abs(c), C)
    s, cu = divmod(rest, 100)
    sign = "-" if c < 0 else ""
    if gold:
        return f"{sign}{gold}g {s}s" if s else f"{sign}{gold}g"
    if s:
        return f"{sign}{s}s {cu}c" if cu and s < 10 else f"{sign}{s}s"
    return f"{sign}{cu}c"


def render(plan: dict, title: str | None = None) -> str:
    if not plan.get("ok"):
        return f"No plan: {plan.get('why')}\n"
    st: Setup = plan["setup"]
    L = []
    when = plan["data_ts"].strftime("%b %d %H:%M UTC") if plan["data_ts"] else "the last full market day"
    L.append(f"# {title or plan['profession']} {st.start} to {st.target}, priced {when}")
    L.append("")
    L.append(f"**Total: {g(plan['total'])}** = materials {g(plan['net_mats'])} (after "
             f"{g(plan['sell_back'])} of crafts {plan.get('sold_how') or 'sold to a merchant'}) + recipes {g(plan['fee_total'])}"
             + (f" ({plan['fee_unknown']} fees not listed)" if plan['fee_unknown'] else "")
             + f" + ranks {g(plan['rank_total'])}. About {round(plan['crafts'])} crafts "
             f"({round(plan['crafts90'])} with bad luck). Cash to buy everything on the list: {g(plan['buy_total'])}.")
    L.append("")
    trips = plan["trips"]
    if trips["options"]:
        L.append("## Trainer trips (far stops; the home city's trainer is any time)")
        for o in trips["options"]:
            where = "; ".join(f"{stop} at {', '.join(map(str, vs))}" for stop, vs in o["visits"].items())
            where += "" if sum(len(v) for v in o["visits"].values()) == o["trips"] else \
                "; visits a few crafts apart are one trip: craft beside the trainer"
            mark = " **(this plan)**" if o["trips"] == trips["chosen"] else ""
            L.append(f"- {o['trips']} trips: {g(o['total'] + plan['rank_total'])} ({where}){mark}")
        L.append(f"An extra trip is taken only when it saves {DEFAULT_TRIP_G:g}g or more (the other totals are before "
                 "dropping recipes whose fee costs more than they save, so they can read a little high).")
        L.append("")
    L.append("## Stops: what to learn where")
    L.append("| at skill | where | train | learn |")
    L.append("|---|---|---|---|")
    for s in plan["stops"]:
        if not s["learn"] and not s["rank"]:
            continue
        L.append(f"| {s['skill']} | {s['stop']} | {s['rank'] or ''} | {', '.join(s['learn'])} |")
    L.append("")
    L.append("## Steps")
    L.append("| skill | craft | crafts (bad luck) | materials bought | note |")
    L.append("|---|---|---|---|---|")
    for s in plan["steps"]:
        note = []
        if s["tool"]:
            note.append("tool: craft one, keep it in your bags")
        if s["min_chance"] < 1 and not s["tool"]:
            note.append(f"turns yellow; last point {round(s['min_chance'] * 100)}% a craft")
        if s["sells"]:
            note.append(f"disenchant the crafts and sell the dust and shards: {g(s['sells'])}"
                        if s.get("sells_how") == "disenchant" else f"sell the crafts to a merchant: {g(s['sells'])}")
        L.append(f"| {s['from']}-{s['to']} | {s['recipe']} | {math.ceil(s['crafts'] - 1e-9)} "
                 f"({math.ceil(s['crafts90'] - 1e-9)}) | {g(s['cost'])} | {'; '.join(note)} |")
    if plan.get("surplus"):
        L.append("")
        L.append("Made on the way and used by later steps (not bought): what is left at the end is sold to a merchant: "
                 + ", ".join(f"{round(v)} {k}" for k, v in plan["surplus"].items()) + ".")
    if plan.get("auction_crafts"):
        L.append("")
        L.append("## Crafts that sell on the auction house")
        L.append("The steps above count a craft at a merchant's price. These sell for more than their materials "
                 f"after the {round(AH_CUT * 100)}% cut. Sales a day are the whole market's over the last "
                 f"{SELLS_DAYS} full days (listings that left the bottom of the book: sold, or pulled by the seller). "
                 "For gear and wands, one item an auction, nothing tells a sale from a pulled listing, so the "
                 "count is an upper bound and the real sales are unknown until one of yours sells (Dec 27 check). "
                 "List a few a day, not a step's worth; the deposit is not counted.")
        L.append("")
        L.append("| craft | learn | materials | sells for | left after the cut | left the house a day (sold or pulled) | skill |")
        L.append("|---|---|---|---|---|---|---|")
        for a in plan["auction_crafts"]:
            how = "known" if a["known"] else (a["source"] + (f", {a['stop']}" if a["source"] == "vendor" and a["stop"]
                                                               else ""))
            if a.get("requires"):
                how += f"; needs {a['requires']}"
            L.append(f"| {a['makes']} | {a['learn']} ({how}) | {g(a['cost'])} | {g(a['ah'])} | {g(a['gain'])} | "
                     f"{a['sales']:.0f} | {'gives points' if a['points'] else 'grey'} |")
    L.append("")
    legs: dict[int, float] = {}
    for r in plan["shopping"]:
        legs[r["leg"]] = legs.get(r["leg"], 0) + r["cost"]
    # the same boundaries build_plan counts legs with (one per visit, a skill twice when two stops share it)
    bounds = sorted(v for vs in plan["visits"].values() for v in vs)

    def leg_name(leg: int) -> str:
        lo = bounds[leg - 1] if 0 < leg <= len(bounds) else None
        hi = bounds[leg] if leg < len(bounds) else None
        return ("now" if lo is None else f"from {lo}") + (f" to {hi}" if hi is not None else "")

    L.append("## Shopping list (quantities cover bad luck; leftovers resell)")
    L.append("Cash by leg: " + "; ".join(f"{leg_name(leg)}: {g(c)}" for leg, c in sorted(legs.items())) + ".")
    L.append("")
    L.append("| buy | qty | have | unit | cost | where | 14-day | when |")
    L.append("|---|---|---|---|---|---|---|---|")
    for r in plan["shopping"]:
        ch = f"{r['change14'] * 100:+.0f}%" if r["change14"] is not None else ""
        where = {"ah": "AH", "vendor": "merchant"}.get(r["src"], r["src"]) + (" (thin)" if r["thin"] else "")
        L.append(f"| {r['name']} | {r['buy']} | {r['have'] or ''} | {g(r['price'])} | {g(r['cost'])} | {where} | "
                 f"{ch} | {r['when']} |")
    L.append("")
    if plan.get("detours"):
        L.append("## Vendor recipes off the route")
        for d in plan["detours"]:
            if d["recipes"] and d["saves"] >= DEFAULT_TRIP_G * C:
                L.append(f"- **{d['stop']}**: {', '.join(d['recipes'])} would save {g(d['saves'])}: worth the detour "
                         f"if you pass by.")
            else:
                L.append(f"- {d['stop']}: {', '.join(d['offers'])}: saves {g(max(d['saves'], 0))}, not worth a trip.")
        L.append("")
    needs = plan.get("requires") or {}
    if needs:
        L.append("Needs a standing or a quest the plan can't check: "
                 + "; ".join(f"{k}: {v}" for k, v in needs.items()) + ".")
    if plan["fees"]:
        L.append("Recipe fees: " + "; ".join(f"{f['recipe']} {g(f['fee']) if f['fee'] is not None else 'not listed'}"
                                             for f in plan["fees"]) + ".")
        L.append("Ranks: " + "; ".join(f"{rk['name']} {g(int(rk['fee']))} (at {rk['at']}, level {rk['level']})"
                                     for rk in plan["ranks"]) + ".")
    return "\n".join(L) + "\n"


# --------------------------------------------------------------------------------------------------- the CLI
def pick_char(inv: dict, prof_name: str, which: str | None = None) -> dict:
    """The character to plan for: `which` = "main" (highest level), "alt" (the others' highest), or a name; by default
    the highest character that has the profession, else the main."""
    chars = [c for c in ((inv or {}).get("chars") or {}).values() if isinstance(c, dict)]
    chars.sort(key=lambda c: -int(c.get("level") or 0))
    if not chars:
        return {}
    if which == "main":
        return chars[0]
    if which == "alt":
        return chars[1] if len(chars) > 1 else {}
    if which:
        return next((c for c in chars if str(c.get("name") or "").lower() == which.lower()), {})
    return next((c for c in chars if _skill(c, prof_name) is not None), chars[0])


def _skill(ch: dict, prof_name: str, key: str = "rank") -> int | None:
    profs = ch.get("professions") or []
    if isinstance(profs, dict):
        profs = list(profs.values())
    for p in profs:
        if isinstance(p, dict) and p.get("name") == prof_name:
            return int(p.get(key) or 1)
    return None


def _held(ch: dict, meta: dict[int, dict]) -> dict[str, int]:
    """Bags + bank of one character: {name: count}."""
    out: dict[str, int] = {}
    for where in ("bags", "bank"):
        for i, n in (((ch or {}).get(where) or {}).get("items") or {}).items():
            name = (meta.get(int(i)) or {}).get("name")
            if name:
                out[name] = out.get(name, 0) + int(n)
    return out


def main(name: str, start: int | None = None, target: int | None = None, level: int | None = None,
         house: int | None = None, faction: str | None = None, out: str | None = None, json_out: str | None = None,
         sources: str | None = None, max_visits: int = 3, trip_g: float = DEFAULT_TRIP_G,
         detours: list[str] | None = None, char: str | None = None, disenchant: bool = False) -> int:
    from .config import Paths, Settings
    from .store import Store
    paths = Paths()
    f = paths.config / "professions" / f"{name.lower()}.yaml"
    if not f.exists():
        print(f"no profession file {f}")
        return 2
    prof = load_profession(f)
    store = Store(paths.data, paths.cache)
    s = Settings.load(paths)
    house = house or int(s.get("houses.primary", 114) or 114)
    meta = store.load_items_meta()
    inv = store.read_json("ledger/inventory.json", {}) or {}
    ch = pick_char(inv, prof.name, char)
    held = _held(ch, meta)
    skill = _skill(ch, prof.name)
    # recipes he knows: only a character that has the profession (the addon also records profession windows he only
    # looked at, such as another player's link)
    known = frozenset((ch.get("recipes") or {}).get(prof.name) or []) if skill is not None else frozenset()
    tools_have = 0
    for _, tname in prof.tools:
        if held.get(tname):
            tools_have += 1
        else:
            break
    now = datetime.now(timezone.utc)
    hourly = store.load_hourly(house, days=2, columns=["min", "qty", "d25"])
    daily = store.load_daily(house, months=2)
    market = Market(hourly, daily, meta, store.read_json("static/vendor_prices.json", {}) or {}, now)
    if disenchant:   # an enchanter's crafts: the observed Forever disenchant counts, kept with the Dec 14 study
        table = json.loads((paths.repo / DE_TABLE).read_text(encoding="utf-8"))
        market.disenchant = {int(k): v for k, v in table.items()}
    setup = Setup(start=start or skill or 1, target=target or prof.cap,
                  faction=(faction or str(ch.get("faction") or "horde")).lower(),
                  level=level if level is not None else (int(ch["level"]) if ch.get("level") else None),
                  sources=tuple((sources or "trainer,vendor,auction").split(",")), known=known, tools_have=tools_have,
                  vendor_stops=frozenset(detours or []),
                  cap_now=_skill(ch, prof.name, "max") if skill is not None and not start else None)
    plan = build_plan(prof, market, setup, held, max_visits, trip_g)
    text = render(plan)
    if out:
        Path(out).parent.mkdir(parents=True, exist_ok=True)
        Path(out).write_text(text, encoding="utf-8")
        print(f"wrote {out}")
    else:
        print(text, end="")
    if json_out:
        Path(json_out).write_text(json.dumps(_jsonable(plan), indent=1, default=str), encoding="utf-8")
    return 0 if plan.get("ok") else 1


def _jsonable(plan: dict) -> Any:
    p = dict(plan)
    p["setup"] = {k: (sorted(v) if isinstance(v, frozenset) else v) for k, v in p["setup"].__dict__.items()}
    return p
