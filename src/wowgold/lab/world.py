"""The markets the arena trades: one House per auction house with enough data (docs/LAB.md, "Parallel arenas").

Every house gets its own price panel, its own cut (5% on the faction houses, 15% on the goblin houses), and the links
some strategies need: the other side of the counter for arbitrage (Horde Normal buys on Blackwater Normal), pairs of
items that should keep a steady price ratio (ore and its bar, cloth and its bolt, herbs of one tier), and recipes (the
cost of a crafted good's materials). The live arena trades the primary house; the trials replay every house.
"""

from __future__ import annotations

import warnings
from dataclasses import dataclass, field

import numpy as np

from ..config import HOUSE_NAMES
from .engine import Market
from .panel import MIN_DAYS, Panel
from .signals import ffill

NEUTRAL = {116, 117, 118, 121, 125}
NEUTRAL_DEPOSIT = 5.0    # Blackwater's deposit is five times a faction house's (docs/API_NOTES.md, "AH rules")
DAY_DEPOSIT = 0.60       # share of the vendor price an unsold day costs (plan.DEPOSIT_RATE[24]); the Arena takes it
                         # from settings game.fees.deposit_fraction_24h (arena.build_world)
# Where an arbitrage buys for a home house: the goblin house of the same ruleset (a Horde or Alliance player can use
# it), and for a goblin house the Horde house of its ruleset.
ARB_SOURCE = {114: 117, 111: 117, 113: 116, 110: 116, 120: 121, 119: 121, 124: 125, 123: 125, 117: 114, 116: 113,
              121: 120, 125: 124}
PAIR_GROUPS = ("herbs", "leather", "cloth", "metal", "elemental", "enchanting", "fish")


@dataclass
class House:
    id: int
    panel: Panel
    cut: float
    ff: np.ndarray = None                       # typical price carried forward (items x days)
    rowmap: dict = field(default_factory=dict)  # item id -> row
    src: int | None = None                      # the house an arbitrage buys on
    src_rows: np.ndarray | None = None          # home row -> source row (-1: not traded there)
    src_days: np.ndarray | None = None          # home day -> source day (-1: no data that day)
    src_panel: Panel | None = None
    pair_a: np.ndarray = field(default_factory=lambda: np.zeros(0, dtype=int))   # pairs: rows a, b and their kind
    pair_b: np.ndarray = field(default_factory=lambda: np.zeros(0, dtype=int))
    pair_kind: list = field(default_factory=list)                                # "convert" or "subst"
    pair_nbr: list = field(default_factory=list)   # same-kind pairs: (row, candidate rows nearest by level first)
    recipe_prod: np.ndarray = field(default_factory=lambda: np.zeros(0, dtype=int))  # recipes: product row
    recipe_R: np.ndarray | None = None          # recipes x items: reagent units per crafted unit (AH reagents)
    recipe_vendor: np.ndarray = field(default_factory=lambda: np.zeros(0))       # copper of vendor reagents per unit
    cache: dict = field(default_factory=dict)

    def __post_init__(self):
        if self.ff is None:
            self.ff = ffill(self.panel.typ)
        if not self.rowmap:
            self.rowmap = {int(i): k for k, i in enumerate(self.panel.items)}

    @property
    def name(self) -> str:
        return HOUSE_NAMES.get(self.id, str(self.id))

    @property
    def neutral(self) -> bool:
        return self.id in NEUTRAL

    @property
    def first_api(self) -> int | None:
        return next((k for k, s in enumerate(self.panel.source) if s == "api"), None)

    def first_data(self) -> int | None:
        return next((k for k, s in enumerate(self.panel.source) if s != "none"), None)

    def epoch_of(self, t: int) -> str:
        fa = self.first_api
        return "api" if fa is not None and t >= fa else "scan"

    def segments(self, upto: int | None = None) -> list[tuple[str, int, int]]:
        """(epoch, first, last) index ranges that never mix price sources: the scan days before the first API day,
        then everything from it (a day without data inside a segment belongs to it)."""
        n = self.panel.n_days if upto is None else min(self.panel.n_days, upto + 1)
        if n <= 0:
            return []
        fd = self.first_data()
        if fd is None or fd >= n:
            return []
        fa = self.first_api
        if fa is None or fa >= n:
            return [("scan", fd, n - 1)]
        out = [("scan", fd, fa - 1)] if fa > fd else []
        out.append(("api", fa, n - 1))
        return out

    def admitted(self, t: int) -> np.ndarray:
        """Items in the tradable universe by the close of day t (MIN_DAYS API days at 5c or more): every item the live
        arena's panel held that day. Whatever is built over the whole item set (the market's move, recipes, pairs,
        the other side of the counter) reads only these, so a replay made later, when more items have been admitted,
        decides exactly what the live arena decided."""
        g = self.panel.good
        if g is None or t < 0 or t >= g.shape[1]:
            return np.zeros(len(self.panel.items), dtype=bool)
        return g[:, t] >= MIN_DAYS

    def pairs_live(self, t: int) -> np.ndarray:
        """Which pairs exist at the close of day t: both items admitted, and a same-kind pair only when one item is
        among the other's two nearest admitted items by level (the rule _pairs describes, applied to that day's
        universe)."""
        n = len(self.pair_a)
        if not n:
            return np.zeros(0, dtype=bool)
        adm = self.admitted(t)
        key = ("pairs_live", adm.tobytes())
        if key not in self.cache:
            active = adm[self.pair_a] & adm[self.pair_b]
            subst = np.array([k == "subst" for k in self.pair_kind], dtype=bool)
            if subst.any():
                top: set[tuple[int, int]] = set()
                for k, cands in self.pair_nbr:
                    if not adm[k]:
                        continue
                    took = 0
                    for k2 in cands:
                        if adm[k2]:
                            top.add((min(k, k2), max(k, k2)))
                            took += 1
                            if took == 2:
                                break
                near = np.array([(int(a), int(b)) in top for a, b in zip(self.pair_a, self.pair_b)], dtype=bool)
                active &= ~subst | near
            self.cache[key] = active
        return self.cache[key]

    def recipes_live(self, t: int) -> np.ndarray:
        """Recipes that exist at the close of day t: the product and every AH reagent admitted (the live arena's
        panel had only those)."""
        if self.recipe_R is None or not len(self.recipe_prod):
            return np.zeros(0, dtype=bool)
        k = ("recipes_live", t)
        if k not in self.cache:
            adm = self.admitted(t)
            need = self.recipe_R > 0
            self.cache[k] = adm[self.recipe_prod] & ~(need & ~adm[None, :]).any(axis=1)
        return self.cache[k]

    def market(self, t: int, deposit: float) -> Market:
        p = self.panel
        floor = p.floor[:, t] if p.floor is not None else np.zeros(len(p.items))
        rate = deposit * (NEUTRAL_DEPOSIT if self.neutral else 1.0)
        m = Market(p.days[t], p.typ[:, t], p.qty[:, t], p.sold[:, t], self.ff[:, t], rate * floor, self.rowmap,
                   scan=p.source[t] == "scan", floor=floor, cut=self.cut,
                   depth=None if p.depth is None else p.depth[:, t], sold_ref=self.sold_ref(t))
        alt = self.src_bar(t)
        if alt is not None:
            m.alt_typ, m.alt_qty = alt
        return m

    def sold_ref(self, t: int) -> np.ndarray:
        """Per item: the median of its measured daily sales over the previous 7 days (NaN: none measured)."""
        k = ("sref", t)
        if k not in self.cache:
            w = self.panel.sold[:, max(0, t - 7): t]
            with warnings.catch_warnings():
                warnings.simplefilter("ignore", RuntimeWarning)
                self.cache[k] = np.nanmedian(w, axis=1) if w.shape[1] else np.full(len(self.panel.items), np.nan)
        return self.cache[k]

    def group_index(self) -> dict[str, np.ndarray]:
        """Per item group, the market's own move each day: the equal-weight mean log change of the group's items
        traded on both days (clipped at +-100%), no costs. A challenger's drift-neutral excess return is its return
        minus its exposure times this. Value k only reads days k-1 and k."""
        if "gidx" not in self.cache:
            p = self.panel
            typ = p.typ
            m = typ.shape[1]
            out = {g: np.zeros(m) for g in p.groups}
            if m > 1:
                with np.errstate(invalid="ignore", divide="ignore"):
                    lr = np.log(np.clip(typ[:, 1:], 1, None)) - np.log(np.clip(typ[:, :-1], 1, None))
                good = p.good if p.good is not None else np.cumsum(np.nan_to_num(typ) >= 5, axis=1)
                ok = ~np.isnan(lr) & (typ[:, :-1] >= 5) & (good[:, :-1] >= 3)
                lr = np.clip(np.where(ok, lr, 0.0), -1.0, 1.0)
                for g, mask in p.groups.items():
                    okg = ok & mask[:, None]
                    n = okg.sum(axis=0)
                    tot = (lr * okg).sum(axis=0)
                    out[g][1:] = np.where(n >= 5, tot / np.maximum(n, 1), np.nan)
                allv = out["all"]
                allv[np.isnan(allv)] = 0.0
                for g in out:
                    if g != "all":
                        v = out[g]
                        bad = np.isnan(v)
                        v[bad] = allv[bad]
            self.cache["gidx"] = out
        return self.cache["gidx"]

    def src_bar(self, t: int):
        """The source house's typical price and supply near its lowest price (listings when that isn't known) on home
        day t, aligned to home rows (None: no source)."""
        if self.src_panel is None or self.src_days is None or t >= len(self.src_days):
            return None
        ts = int(self.src_days[t])
        if ts < 0:
            return None
        k = ("src", t)
        if k not in self.cache:
            ok = self.src_rows >= 0
            sg = self.src_panel.good
            if sg is not None:
                # listed on the source house long enough to be in its universe that day (as the live arena saw it)
                ok = ok & (sg[np.maximum(self.src_rows, 0), ts] >= MIN_DAYS)
            typ = np.full(len(self.panel.items), np.nan)
            qty = np.full(len(self.panel.items), np.nan)
            typ[ok] = self.src_panel.typ[self.src_rows[ok], ts]
            # supply near the lowest price there, as at home (total listings include parked 99g stacks)
            sq = self.src_panel.qty[self.src_rows[ok], ts]
            if self.src_panel.depth is not None:
                dq = self.src_panel.depth[self.src_rows[ok], ts]
                sq = np.where(np.isnan(dq), sq, dq)
            qty[ok] = sq
            self.cache[k] = (typ, qty)
        return self.cache[k]

    def index_returns(self) -> np.ndarray:
        """The market's own daily move: the median log change of items seen on both days (5c or more) and admitted
        by day k-1. Value k only reads days k-1 and k."""
        if "idx" not in self.cache:
            typ = self.panel.typ
            m = typ.shape[1]
            out = np.zeros(m)
            if m > 1:
                with np.errstate(invalid="ignore", divide="ignore"):
                    lr = np.log(np.clip(typ[:, 1:], 1, None)) - np.log(np.clip(typ[:, :-1], 1, None))
                good = self.panel.good if self.panel.good is not None else np.cumsum(np.nan_to_num(typ) >= 5, axis=1)
                # admitted by the day before (as group_index): an item admitted later never moves an earlier day
                ok = ~np.isnan(lr) & (typ[:, 1:] >= 5) & (typ[:, :-1] >= 5) & (good[:, :-1] >= MIN_DAYS)
                for k in range(m - 1):
                    v = lr[ok[:, k], k]
                    out[k + 1] = float(np.median(v)) if len(v) >= 10 else 0.0
            self.cache["idx"] = out
        return self.cache["idx"]

    def craft_cost(self, t: int) -> np.ndarray:
        """Per item: the cheapest recipe's material cost per crafted unit at the close of day t (NaN: not crafted
        from materials we can price). AH reagents at their carried-forward price, vendor reagents at the vendor's."""
        k = ("craft", t)
        if k not in self.cache:
            out = np.full(len(self.panel.items), np.nan)
            if self.recipe_R is not None and len(self.recipe_prod):
                px = self.ff[:, t]
                need = self.recipe_R > 0
                missing = (need & np.isnan(px)[None, :]).any(axis=1) | ~self.recipes_live(t)
                cost = np.nan_to_num(self.recipe_R) @ np.nan_to_num(px) + self.recipe_vendor
                cost[missing] = np.nan
                ok = ~np.isnan(cost) & (cost > 0)
                order = np.argsort(-cost[ok], kind="stable")      # write the dearest first, cheapest wins
                rows = self.recipe_prod[ok][order]
                out[rows] = cost[ok][order]
            self.cache[k] = out
        return self.cache[k]


@dataclass
class World:
    primary: int
    houses: dict[int, House]
    fc: dict = field(default_factory=dict)      # forecast matrices for the primary house (signals.forecast_matrix)
    scan: House | None = None                   # the primary's Auctionator scan days (the warm-up's market)
    deposit: float = DAY_DEPOSIT                # an unsold day's deposit, share of vendor price (5x on Blackwater)

    @property
    def home(self) -> House:
        return self.houses[self.primary]

    def truncated(self, day: str) -> "World":
        """The world as it looked at the close of `day` (for tests of look-ahead)."""
        out = {}
        for h, hx in self.houses.items():
            ks = [k for k, d in enumerate(hx.panel.days) if d <= day]
            if ks:
                out[h] = _truncate_house(hx, ks[-1])
        for h, hx in out.items():
            if hx.src is not None and hx.src in out:
                _link_source(hx, out[hx.src])
            else:
                hx.src_panel = hx.src_rows = hx.src_days = None
        fc = {k: v[:, : out[self.primary].panel.n_days] for k, v in self.fc.items()} if self.primary in out else {}
        scan = None
        if self.scan is not None:
            ks = [k for k, d in enumerate(self.scan.panel.days) if d <= day]
            scan = _truncate_house(self.scan, ks[-1]) if ks else None
        return World(self.primary, out, fc, scan, self.deposit)


def _truncate_house(hx: House, t: int) -> House:
    p = hx.panel.truncated(t)
    return House(hx.id, p, hx.cut, hx.ff[:, : t + 1], dict(hx.rowmap), hx.src, None, None, None,
                 hx.pair_a, hx.pair_b, list(hx.pair_kind), list(hx.pair_nbr), hx.recipe_prod, hx.recipe_R,
                 hx.recipe_vendor)


def _link_source(hx: House, src: House) -> None:
    """Align the source house to the home house: rows by item, days by date."""
    hx.src, hx.src_panel = src.id, src.panel
    hx.src_rows = np.array([src.rowmap.get(int(i), -1) for i in hx.panel.items], dtype=int)
    pos = {d: k for k, d in enumerate(src.panel.days)}
    hx.src_days = np.array([pos.get(d, -1) for d in hx.panel.days], dtype=int)
    hx.cache = {k: v for k, v in hx.cache.items() if not (isinstance(k, tuple) and k and k[0] == "src")}


def _pairs(panel: Panel, meta: dict[int, dict], recipes: list[dict]) -> tuple[np.ndarray, np.ndarray, list, list]:
    """Items that should keep a steady price ratio: a material and what one recipe turns it into (ore and its bar,
    cloth and its bolt), and same-kind items of nearly the same level (herbs of one tier), two nearest each. Every
    same-kind pair within 5 levels is listed, with each item's candidates nearest first: which of them exist on a day
    (the two nearest among items admitted by then) is decided that day (House.pairs_live), so an item admitted later
    never changes an earlier day's pairs."""
    rows = {int(i): k for k, i in enumerate(panel.items)}
    seen: set[tuple[int, int]] = set()
    a, b, kind = [], [], []
    for r in recipes:
        reg = r.get("reagents") or []
        if len(reg) != 1:
            continue
        try:
            src, out = int(reg[0][0]), int(r.get("crafted_item") or 0)
        except (TypeError, ValueError, IndexError):
            continue
        if src in rows and out in rows and src != out:
            key = (min(rows[src], rows[out]), max(rows[src], rows[out]))
            if key not in seen:
                seen.add(key)
                a.append(rows[src])
                b.append(rows[out])
                kind.append("convert")
    by_kind: dict[tuple, list] = {}
    for g in PAIR_GROUPS:
        mask = panel.groups.get(g)
        if mask is None:
            continue
        for k in np.where(mask)[0]:
            m = meta.get(int(panel.items[k])) or {}
            lvl = m.get("level")
            if lvl is None:
                continue
            by_kind.setdefault((g, m.get("class_id"), m.get("subclass_id")), []).append((int(lvl), int(k)))
    nbr: list[tuple[int, list[int]]] = []
    for members in by_kind.values():
        members.sort()
        for lv, k in members:
            near = sorted((abs(lv - l2), k2) for l2, k2 in members if k2 != k and abs(lv - l2) <= 5)
            nbr.append((k, [k2 for _, k2 in near]))
            for _, k2 in near:
                key = (min(k, k2), max(k, k2))
                if key not in seen:
                    seen.add(key)
                    a.append(key[0])
                    b.append(key[1])
                    kind.append("subst")
    return np.array(a, dtype=int), np.array(b, dtype=int), kind, nbr


def _recipes(panel: Panel, recipes: list[dict], vendor_cost: dict[int, float]):
    """Recipes whose product the panel trades and whose reagents are all priced (on the AH or at a vendor)."""
    rows = {int(i): k for k, i in enumerate(panel.items)}
    prod, R, ven = [], [], []
    n = len(panel.items)
    for r in recipes:
        try:
            out = int(r.get("crafted_item") or 0)
            q_out = float(r.get("crafted_qty") or 1) or 1.0
        except (TypeError, ValueError):
            continue
        if out not in rows:
            continue
        reg = r.get("reagents") or []
        if not reg:
            continue
        vec = np.zeros(n)
        vcost = 0.0
        ok = True
        for x in reg:
            try:
                i, q = int(x[0]), float(x[1])
            except (TypeError, ValueError, IndexError):
                ok = False
                break
            if i in vendor_cost:
                vcost += q * float(vendor_cost[i])
            elif i in rows:
                vec[rows[i]] += q
            else:
                ok = False
                break
        if not ok or (vec.sum() == 0 and vcost == 0) or vec[rows[out]] > 0:
            continue
        prod.append(rows[out])
        R.append(vec / q_out)
        ven.append(vcost / q_out)
    if not prod:
        return np.zeros(0, dtype=int), None, np.zeros(0)
    return np.array(prod, dtype=int), np.vstack(R), np.array(ven)


def make_house(house: int, panel: Panel, cut: float, meta: dict | None = None, recipes: list[dict] | None = None,
               vendor_cost: dict[int, float] | None = None) -> House:
    hx = House(house, panel, cut)
    if meta is not None or recipes:
        hx.pair_a, hx.pair_b, hx.pair_kind, hx.pair_nbr = _pairs(panel, meta or {}, recipes or [])
    if recipes:
        hx.recipe_prod, hx.recipe_R, hx.recipe_vendor = _recipes(panel, recipes, vendor_cost or {})
    return hx


def make_world(primary: int, houses: dict[int, House], fc: dict | None = None, scan: House | None = None,
               deposit: float | None = None) -> World:
    for h, hx in houses.items():
        src = ARB_SOURCE.get(h)
        if src is not None and src in houses:
            _link_source(hx, houses[src])
    return World(primary, houses, fc or {}, scan, DAY_DEPOSIT if deposit is None else float(deposit))
