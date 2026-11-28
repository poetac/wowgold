"""The Gurubashi Arena: hundreds of simulated goblin challengers trade the real market with imaginary gold.

Every market day each challenger settles yesterday's orders and its open positions at that day's prices, is marked
to market, and (on its decision days) places new orders. Every `season_days` a new season starts: the weakest half
of the challengers old enough to judge retire, the top fifth are crowned elites, and their offspring (mutations and
crossovers) plus fresh explorers take the empty places. Murlocs (random entries) and Hoard Keepers (buy-and-hold
baskets) are never replaced: they are the yardsticks. The Trade Princes buy what several of today's top 10% agree on.

Storage on the data branch, `arena/` (docs/LAB.md):
  meta.json            version, seed, days, season, next id
  population.jsonl     who's alive: genome, kind, birth, parents, elite record
  books.csv            cash and running trade stats per challenger
  open.jsonl           open positions and waiting orders
  equity/YYYY-MM.csv   daily equity of every challenger (append-only)
  trades/YYYY-MM.csv   closed trades (append-only)
  retired.jsonl        every retired challenger's final record (append-only)
  seasons.jsonl        one line per season: the murloc line, elites, champion, how last season's picks did
  days.csv             one line per day: murloc band, hoard, princes, champion (append-only)
  last_season.json     fitness and equity at the last season change (to score the next one)
Everything is a pure function of the daily market data and the seed, so a lost state can be rebuilt by replay.
"""

from __future__ import annotations

import csv
import io
import json
import math
from collections import defaultdict
from datetime import date, datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd

from . import evolve as E
from . import genome as G
from .engine import Book, Market, add_days, days_between
from .panel import Panel, build_panel
from .signals import DayFeatures, family_score, ffill, forecast_matrix

VERSION = 1
ROOT = "arena"
DEPOSIT = 0.15      # share of the vendor price a 24h listing loses when it doesn't sell (settings game.fees)
KINDS = ("strategy", "murloc", "hoard", "council")
DEFAULTS = {
    "enabled": True,
    "population": 720,          # strategy challengers (constant from season to season)
    "murlocs": 96,              # random controls
    "bankroll_gold": 100,       # each challenger starts with this much imaginary gold
    "season_days": 7,
    "elite_frac": 0.2,
    "cull_frac": 0.5,
    "explorer_frac": 0.15,
    "crossover_frac": 0.25,
    "min_per_family": 12,
    "min_age": 7,               # days before a challenger can be judged
    "fitness_window": 28,
    "council_top": 0.1,
    "start_min_items": 150,     # the arena opens on the first day with this many tradable items
    "seed": 20261128,
    "keep_days": 150,           # equity history kept in memory (files keep everything)
    "promote": {"min_days": 14, "min_trades": 10, "quantile": 95},
}
BOOK_COLS = ["id", "cash", "trades", "wins", "net", "cost", "dep", "best", "worst", "held_days", "bought"]
TRADE_COLS = ["sell", "id", "family", "group", "item", "buy", "units", "px", "out", "net", "ret", "reason", "days"]
DAY_COLS = ["day", "mode", "alive", "trades", "wins", "open", "m05", "m50", "m95", "hoard", "tp2", "tp3", "tp5",
            "champ", "champ_fit", "luck95", "beat"]


def load_config(path: Path | None) -> dict:
    from ..config import load_yaml

    raw = (load_yaml(path, {}) or {}) if path else {}
    cfg = json.loads(json.dumps(DEFAULTS))
    for k, v in (raw.get("arena") or {}).items():
        if isinstance(v, dict) and isinstance(cfg.get(k), dict):
            cfg[k].update(v)
        else:
            cfg[k] = v
    cfg["promoted"] = list(raw.get("promoted") or [])
    return cfg


def name_of(entry: dict) -> str:
    if entry["g"]["family"] == "council":
        return f"Trade Prince of {entry['g']['v']} votes"
    if entry["g"]["family"] == "index":
        return f"Hoard Keeper of {G.GROUP_WORDS.get(entry['g'].get('group', 'all'), 'anything')}"
    return f"{G.FAMILY_NAMES.get(entry['g']['family'], entry['g']['family'])} #{entry['id']}"


class Arena:
    def __init__(self, store, cfg: dict):
        self.store, self.cfg = store, cfg
        self.root = Path(store.root) / ROOT
        self.meta: dict = {}
        self.pop: dict[int, dict] = {}
        self.books: dict[int, Book] = {}
        self.eq: dict[int, list] = {}
        self.today: dict[int, list] = {}      # orders placed at the latest close
        self.elites_today: list[int] = []
        self._eq_rows: dict[tuple, float] = {}
        self._trades: list[dict] = []
        self._retired: list[dict] = []
        self._seasons: list[dict] = []
        self._days: list[dict] = []
        self._pop_dirty = False
        self._last_season: dict | None = None
        self.bankroll = float(cfg["bankroll_gold"]) * 10_000

    # ================================================================== storage
    @property
    def exists(self) -> bool:
        return bool(self.meta)

    def load(self) -> bool:
        self.meta = self.store.read_json(f"{ROOT}/meta.json", {}) or {}
        if not self.meta or int(self.meta.get("version", 0)) != VERSION:
            self.meta = {}
            return False
        for r in self.store.read_jsonl(f"{ROOT}/population.jsonl"):
            self.pop[int(r["id"])] = r
        bp = self.root / "books.csv"
        if bp.exists():
            for r in csv.DictReader(bp.open(encoding="utf-8")):
                bid = int(r["id"])
                b = Book(cash=float(r["cash"]))
                b.stats = {"trades": int(r["trades"]), "wins": int(r["wins"]), "net": float(r["net"]),
                           "cost": float(r["cost"]), "dep": float(r["dep"]),
                           "best": float(r["best"]) if r["best"] not in ("", "None") else None,
                           "worst": float(r["worst"]) if r["worst"] not in ("", "None") else None,
                           "held_days": int(r["held_days"]), "bought": int(r.get("bought") or 0)}
                self.books[bid] = b
        for r in self.store.read_jsonl(f"{ROOT}/open.jsonl"):
            b = self.books.get(int(r["id"]))
            if b is None:
                continue
            kind = r.pop("kind")
            r.pop("id")
            (b.positions if kind == "p" else b.orders).append(r)
        for bid in self.pop:
            self.books.setdefault(bid, Book(cash=self.bankroll))
            self.eq.setdefault(bid, [])
        edir = self.root / "equity"
        files = sorted(edir.glob("*.csv"))[-6:] if edir.exists() else []
        cutoff = add_days(self.meta.get("last_day") or "2000-01-01", -int(self.cfg["keep_days"]))
        for f in files:
            for r in csv.reader(f.open(encoding="utf-8")):
                if not r or r[0] == "day" or r[0] < cutoff:
                    continue
                bid = int(r[1])
                if bid in self.eq:
                    self.eq[bid].append([r[0], float(r[2])])
        for bid in self.eq:
            self.eq[bid].sort(key=lambda x: x[0])
        self._last_season = self.store.read_json(f"{ROOT}/last_season.json", None)
        last = self.meta.get("last_day")
        self.today = {bid: [o for o in b.orders if o.get("placed") == last] for bid, b in self.books.items()}
        self.today = {k: v for k, v in self.today.items() if v}
        return True

    def save(self) -> None:
        self.root.mkdir(parents=True, exist_ok=True)
        self.store.write_json(f"{ROOT}/meta.json", self.meta)
        if self._pop_dirty or not (self.root / "population.jsonl").exists():
            lines = [json.dumps(self.pop[b], sort_keys=True, separators=(",", ":")) for b in sorted(self.pop)]
            self._atomic(self.root / "population.jsonl", "\n".join(lines) + ("\n" if lines else ""))
        buf = io.StringIO()
        w = csv.writer(buf, lineterminator="\n")
        w.writerow(BOOK_COLS)
        for bid in sorted(self.books):
            s = self.books[bid].stats
            # full precision (repr round-trips exactly): a reload must continue exactly where the last run stopped
            w.writerow([bid, repr(float(self.books[bid].cash)), s["trades"], s["wins"], repr(float(s["net"])),
                        repr(float(s["cost"])), repr(float(s["dep"])), "" if s["best"] is None else repr(float(s["best"])),
                        "" if s["worst"] is None else repr(float(s["worst"])), s["held_days"], int(s.get("bought") or 0)])
        self._atomic(self.root / "books.csv", buf.getvalue())
        rows = []
        for bid in sorted(self.books):
            rows += self.books[bid].to_rows(bid)
        self._atomic(self.root / "open.jsonl", "".join(json.dumps(r, sort_keys=True, separators=(",", ":")) + "\n" for r in rows))
        by_month: dict[str, list] = defaultdict(list)
        for (day, bid), e in sorted(self._eq_rows.items()):
            by_month[day[:7]].append((day, bid, int(round(e))))
        for month, rr in by_month.items():
            self._append_csv(self.root / "equity" / f"{month}.csv", ["day", "id", "eq"], rr)
        tm: dict[str, list] = defaultdict(list)
        for t in self._trades:
            tm[t["sell"][:7]].append([t.get(c, "") for c in TRADE_COLS])
        for month, rr in tm.items():
            self._append_csv(self.root / "trades" / f"{month}.csv", TRADE_COLS, rr)
        if self._retired:
            self.store.append_jsonl(f"{ROOT}/retired.jsonl", self._retired)
        if self._seasons:
            self.store.append_jsonl(f"{ROOT}/seasons.jsonl", self._seasons)
        if self._days:
            self._append_csv(self.root / "days.csv", DAY_COLS, [[d.get(c, "") for c in DAY_COLS] for d in self._days])
        if self._last_season is not None:
            self.store.write_json(f"{ROOT}/last_season.json", self._last_season, indent=None)
        self._eq_rows.clear()
        self._trades.clear()
        self._retired.clear()
        self._seasons.clear()
        self._days.clear()
        self._pop_dirty = False

    def archive(self, name: str) -> None:
        """Move this arena's files into arena/<name>/ (kept for the record) and start empty."""
        import shutil

        dest = self.root / name
        dest.mkdir(parents=True, exist_ok=True)
        for f in list(self.root.iterdir()):
            if f.name == name or (f.is_dir() and f.name.startswith("warmup")):
                continue
            shutil.move(str(f), str(dest / f.name))
        self.meta, self.pop, self.books, self.eq, self.today = {}, {}, {}, {}, {}
        self._last_season = None

    @staticmethod
    def _atomic(path: Path, text: str) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp = path.with_suffix(path.suffix + ".tmp")
        tmp.write_text(text, encoding="utf-8")
        tmp.replace(path)

    @staticmethod
    def _append_csv(path: Path, header: list[str], rows: list) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        new = not path.exists()
        with path.open("a", encoding="utf-8", newline="") as f:
            w = csv.writer(f, lineterminator="\n")
            if new:
                w.writerow(header)
            w.writerows(rows)

    # ================================================================== life
    def held_items(self) -> set[int]:
        return {i for b in self.books.values() for i in b.holding()}

    def _birth(self, kind: str, g: dict, day: str, season: int, parents: list, how: str) -> int:
        bid = int(self.meta["next_id"])
        self.meta["next_id"] = bid + 1
        self.pop[bid] = {"id": bid, "kind": kind, "g": g, "born": day, "season": season, "parents": parents, "how": how}
        self.books[bid] = Book(cash=self.bankroll)
        self.eq[bid] = []
        self._record_eq(bid, day, self.bankroll)
        self._pop_dirty = True
        return bid

    def _record_eq(self, bid: int, day: str, e: float) -> None:
        e = float(round(e))   # whole copper, exactly as saved, so a reloaded arena ranks exactly the same
        h = self.eq.setdefault(bid, [])
        if h and h[-1][0] == day:
            h[-1][1] = e
        else:
            h.append([day, e])
        if len(h) > int(self.cfg["keep_days"]) + 5:
            del h[: len(h) - int(self.cfg["keep_days"])]
        self._eq_rows[(day, bid)] = e

    def create(self, day: str, live_from: str, epoch: str = "scan") -> None:
        cfg = self.cfg
        self.meta = {"version": VERSION, "seed": int(cfg["seed"]), "created": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                     "start": day, "live_from": live_from, "last_day": "", "season": 0, "season_day": day, "next_id": 1,
                     "days": 0, "epoch": epoch}
        rng = np.random.default_rng([int(cfg["seed"]), 0])
        keys: set[str] = set()
        per = max(1, int(cfg["population"]) // len(G.STRATEGY_FAMILIES))
        for fam in G.STRATEGY_FAMILIES:
            n = 0
            while n < per:
                g = G.random_genome(rng, fam)
                if G.key(g) in keys:
                    continue
                keys.add(G.key(g))
                self._birth("strategy", g, day, 0, [], "seed")
                n += 1
        for _ in range(int(cfg["murlocs"])):
            self._birth("murloc", G.random_genome(rng, "random"), day, 0, [], "seed")
        for grp in G.INDEX_GROUPS:
            self._birth("hoard", G.index_genome(grp), day, 0, [], "seed")
        for v in G.COUNCIL_VOTES:
            self._birth("council", G.council_genome(v), day, 0, [], "seed")

    # ------------------------------------------------------------------ fitness helpers
    def _series(self, bid: int, since: str | None = None) -> list[float]:
        return [v for d, v in self.eq.get(bid, []) if since is None or d >= since]

    def fitness_all(self) -> dict[int, float]:
        w = int(self.cfg["fitness_window"])
        return {bid: E.fitness(self._series(bid), w) for bid in self.pop}

    def age(self, bid: int, day: str | None = None) -> int:
        return days_between(self.pop[bid]["born"], day or self.meta.get("last_day") or self.pop[bid]["born"])

    def active(self) -> set[int]:
        """Who has a record: its equity moved at least once (it traded, or holds something marked to market)."""
        out = set()
        for bid in self.pop:
            ser = self._series(bid)
            if len(ser) >= 2 and (max(ser) - min(ser)) > 0:
                out.add(bid)
        return out

    def ids(self, kind: str) -> list[int]:
        return [b for b in sorted(self.pop) if self.pop[b]["kind"] == kind]

    def _rng(self, bid: int, day: str) -> np.random.Generator:
        return np.random.default_rng([int(self.meta["seed"]), int(bid), date.fromisoformat(day).toordinal()])

    # ------------------------------------------------------------------ the day
    def step(self, panel: Panel, t: int, ff: np.ndarray, fc: dict, rowmap: dict) -> None:
        day = panel.days[t]
        floor = panel.floor[:, t] if panel.floor is not None else np.zeros(len(panel.items))
        m = Market(day, panel.typ[:, t], panel.qty[:, t], panel.sold[:, t], ff[:, t], DEPOSIT * floor, rowmap,
                   scan=panel.source[t] == "scan", floor=floor)
        feats = DayFeatures(panel, t, ff, fc)
        trades: list[dict] = []
        for bid in sorted(self.pop):
            e = self.pop[bid]
            b = self.books[bid]
            b.settle(m, trades, {"id": bid, "family": e["g"]["family"], "group": e["g"].get("group", "all")})
            self._record_eq(bid, day, b.mark(m))
        self._trades += trades
        self.meta["last_day"] = day
        self.meta["days"] = int(self.meta.get("days", 0)) + 1
        if days_between(self.meta["season_day"], day) >= int(self.cfg["season_days"]):
            self._new_season(day)
        fit = self.fitness_all()
        strat = [b for b in self.ids("strategy") if self.age(b, day) >= min(3, int(self.cfg["min_age"]))]
        strat.sort(key=lambda b: fit[b], reverse=True)
        k = max(1, int(round(float(self.cfg["council_top"]) * len(strat)))) if strat else 0
        self.elites_today = [b for b in strat[:k] if fit[b] > 0]
        elites = set(self.elites_today)
        cache: dict = {}
        votes: dict[int, list] = defaultdict(list)
        self.today = {}
        for bid in sorted(self.pop):
            e = self.pop[bid]
            if e["kind"] == "council":
                continue
            placed = self._decide(bid, e, panel, feats, cache, day)
            if placed:
                self.today[bid] = placed
                if bid in elites:
                    for o in placed:
                        votes[int(o["item"])].append((bid, e["g"], o))
        for bid in self.ids("council"):
            placed = self._council(bid, self.pop[bid], votes, panel, feats, day)
            if placed:
                self.today[bid] = placed
        self._days.append(self._day_row(day, trades, fit))

    def _base_mask(self, g: dict, panel: Panel, f: DayFeatures, cache: dict) -> np.ndarray:
        k = ("mask", g.get("group", "all"), g.get("pmin", 0), g.get("pmax", 0), g.get("minq", 0))
        if k not in cache:
            m = panel.groups.get(g.get("group", "all"), panel.groups["all"]) & f.eligible
            typ = np.nan_to_num(f.typ)
            if g.get("pmin"):
                m = m & (typ >= g["pmin"])
            if g.get("pmax"):
                m = m & (typ < g["pmax"])
            if g.get("minq"):
                m = m & (np.nan_to_num(f.qty) >= g["minq"])
            cache[k] = m
        return cache[k]

    def _score(self, g: dict, panel: Panel, f: DayFeatures, cache: dict) -> np.ndarray:
        fam = g["family"]
        params = tuple((p, g[p]) for p in sorted(G.FAMILIES.get(fam, {})))
        grp = g.get("group", "all") if fam in ("laggard", "leader") else ""
        k = ("score", fam, params, grp)
        if k not in cache:
            cache[k] = family_score(g, f, panel.groups.get(g.get("group", "all"), panel.groups["all"]))
        return cache[k]

    def _decide(self, bid: int, e: dict, panel: Panel, f: DayFeatures, cache: dict, day: str) -> list[dict]:
        g = e["g"]
        fam = g["family"]
        b = self.books[bid]
        if days_between(e["born"], day) % max(1, int(g.get("every", 1))):
            return []
        equity = self.eq[bid][-1][1] if self.eq.get(bid) else self.bankroll
        mask = self._base_mask(g, panel, f, cache)
        if fam == "index":
            if b.stats.get("bought"):
                return []
            rows = np.where(mask)[0]
            if len(rows) < 5:
                return []
            rows = rows[np.argsort(-f.listed_value()[rows], kind="stable")][: int(g.get("maxpos", 20))]
            each = equity / len(rows)
            n0 = len(b.orders)
            for r in rows:
                b.place(int(panel.items[r]), f.typ[r] * (1 + g["prem"]), each, day, g, index=True)
            b.stats["bought"] = 1
            return b.orders[n0:]
        slots = min(int(g["maxnew"]), int(g["maxpos"]) - b.open_count())
        if slots <= 0:
            return []
        rng = None
        if fam == "random":
            rng = self._rng(bid, day)
            if rng.random() > float(g.get("p", 1)):
                return []
            rows = np.where(mask)[0]
            score = None
        else:
            score = self._score(g, panel, f, cache)
            rows = np.where(mask & ~np.isnan(score))[0]
        if not len(rows):
            return []
        held = b.holding()
        if held:
            rows = np.array([r for r in rows if int(panel.items[r]) not in held], dtype=int)
            if not len(rows):
                return []
        pick = g.get("pick", "strong")
        if pick == "busy":
            rows = rows[np.argsort(-f.listed_value()[rows], kind="stable")]
        elif pick == "cheap":
            rows = rows[np.argsort(f.typ[rows], kind="stable")]
        elif pick == "random" or score is None:
            rng = rng or self._rng(bid, day)
            rows = rows[rng.permutation(len(rows))]
        else:
            rows = rows[np.argsort(-score[rows], kind="stable")]
        n0 = len(b.orders)
        for r in rows[: slots * 3]:
            if len(b.orders) - n0 >= slots:
                break
            typ = float(f.typ[r])
            until = None
            if fam == "event":
                ev = float(f.event_days()[r])
                k = int(math.floor(ev - g["x"]))
                if k < 1:
                    continue
                until = add_days(day, k)
            elif fam == "weekday":
                until = add_days(day, (g["ws"] - g["wb"]) % 7 or 7)
            elif fam == "forecast":
                until = add_days(day, int(g["h"]))
            med = None
            if g.get("target") == "median":
                med = float(f.base(int(g.get("n", 7)))[r])
                med = None if math.isnan(med) else med
            b.place(int(panel.items[r]), typ * (1 + g["prem"]), equity * g["size"], day, g, med=med, until=until)
        return b.orders[n0:]

    def _council(self, bid: int, e: dict, votes: dict, panel: Panel, f: DayFeatures, day: str) -> list[dict]:
        g = e["g"]
        b = self.books[bid]
        slots = min(int(g["maxnew"]), int(g["maxpos"]) - b.open_count())
        if slots <= 0 or not votes:
            return []
        held = b.holding()
        rowmap = {int(i): k for k, i in enumerate(panel.items)}
        cands = [(item, vs) for item, vs in votes.items() if len(vs) >= int(g["v"]) and item not in held]
        cands.sort(key=lambda x: (-len(x[1]), -float(f.listed_value()[rowmap[x[0]]]), x[0]))
        equity = self.eq[bid][-1][1] if self.eq.get(bid) else self.bankroll
        n0 = len(b.orders)
        for item, vs in cands[:slots]:
            gs = [v[1] for v in vs]
            gg = dict(g, tp=float(np.median([x["tp"] for x in gs])), sl=float(np.median([x.get("sl") or 0 for x in gs])),
                      hold=int(np.median([x["hold"] for x in gs])))
            prem = float(np.median([x["prem"] for x in gs]))
            b.place(item, float(f.typ[rowmap[item]]) * (1 + prem), equity * g["size"], day, gg)
        return b.orders[n0:]

    # ------------------------------------------------------------------ seasons
    def _new_season(self, day: str) -> None:
        cfg = self.cfg
        fit = self.fitness_all()
        age = {bid: self.age(bid, day) for bid in self.pop}
        season = int(self.meta.get("season", 0)) + 1
        skill = self._skill(day, fit)
        strategies = [self.pop[b] for b in self.ids("strategy")]
        rng = np.random.default_rng([int(self.meta["seed"]), season])
        living = {G.key(e["g"]) for e in strategies}
        hired = {int(x["id"]) for x in cfg.get("promoted") or [] if x.get("id") is not None}
        act = self.active()
        rank_fit = {b: (f if b in act else -1e6) for b, f in fit.items()}   # a strategy that never trades teaches nothing
        elites, retired, children = E.next_generation(strategies, rank_fit, age, rng, cfg, living, protected=hired)
        elites = [e for e in elites if e["id"] in act]
        for e in elites:
            if not e.get("elite_since"):
                e["elite_since"] = day
                e["elite_eq"] = round(self.eq[e["id"]][-1][1], 1)
                e["elite_trades"] = int(self.books[e["id"]].stats["trades"])
            e["crowned"] = int(e.get("crowned", 0)) + 1
        for e in retired:
            self._retire(e, day, fit.get(e["id"], 0.0), season)
        born = [self._birth("strategy", c["g"], day, season, c["parents"], c["how"]) for c in children]
        luck = E.luck_band([fit[b] for b in self.ids("murloc") if b in act])
        judged = [b for b in self.ids("strategy") if age.get(b, 0) >= int(cfg["min_age"]) and b in act]
        beat = (sum(1 for b in judged if luck["p95"] is not None and fit[b] > luck["p95"]) / len(judged)) if judged else None
        fams: dict[str, dict] = {}
        for b in judged:
            f = self.pop[b]["g"]["family"]
            fams.setdefault(f, {"n": 0, "fits": []})
            fams[f]["n"] += 1
            fams[f]["fits"].append(fit[b])
        fam_out = {f: {"n": v["n"], "median": round(float(np.median(v["fits"])), 3), "best": round(float(max(v["fits"])), 3),
                       "beat": round(sum(1 for x in v["fits"] if luck["p95"] is not None and x > luck["p95"]) / v["n"], 3)}
                   for f, v in sorted(fams.items())}
        champ = elites[0] if elites else None
        self._seasons.append({
            "season": season, "day": day, "mode": self._mode(day), "alive": len(self.ids("strategy")), "born": len(born),
            "retired": len(retired), "luck": luck, "beat": None if beat is None else round(beat, 3),
            "families": fam_out, "skill": skill,
            "elites": [{"id": e["id"], "fit": round(fit[e["id"]], 3)} for e in elites[:30]],
            "champion": None if champ is None else {"id": champ["id"], "name": name_of(champ), "fit": round(fit[champ["id"]], 3),
                                                    "g": champ["g"]},
            "how": {h: sum(1 for c in children if c["how"] == h) for h in ("mutation", "crossover", "explorer", "floor")},
        })
        self._last_season = {"day": day, "season": season, "elites": [e["id"] for e in elites],
                             "fit": {str(b): round(fit[b], 4) for b in self.ids("strategy") if b not in born},
                             "eq": {str(b): round(self.eq[b][-1][1], 1) for b in self.pop if self.eq.get(b)}}
        self.meta["season"] = season
        self.meta["season_day"] = day
        self._pop_dirty = True

    def _skill(self, day: str, fit: dict) -> dict | None:
        """Did last season's elites keep winning? Their return since then vs the murlocs' and everyone's."""
        prev = self._last_season
        if not prev or not prev.get("eq"):
            return None
        eq0 = {int(k): float(v) for k, v in prev["eq"].items()}

        def ret(b):
            if b not in eq0 or not self.eq.get(b) or eq0[b] <= 0:
                return None
            return math.log(max(self.eq[b][-1][1], 1.0) / eq0[b])

        el = [r for r in (ret(b) for b in prev.get("elites", [])) if r is not None]
        mu = [r for r in (ret(b) for b in self.ids("murloc")) if r is not None]
        pf = {int(k): float(v) for k, v in (prev.get("fit") or {}).items()}
        pairs = [(pf[b], ret(b)) for b in self.ids("strategy") if b in pf and ret(b) is not None]
        rho = E.spearman([a for a, _ in pairs], [r for _, r in pairs]) if pairs else None
        if not el or not mu:
            return None
        return {"since": prev["day"], "elites": round(float(np.median(el)), 4), "murlocs": round(float(np.median(mu)), 4),
                "everyone": round(float(np.median([r for _, r in pairs])), 4) if pairs else None,
                "edge": round(float(np.median(el)) - float(np.median(mu)), 4), "rank_corr": None if rho is None else round(rho, 3),
                "n": len(pairs)}

    def _retire(self, e: dict, day: str, fit: float, season: int) -> None:
        bid = e["id"]
        b = self.books.pop(bid)
        series = self._series(bid)
        s = b.stats
        self._retired.append({"id": bid, "g": e["g"], "born": e["born"], "died": day, "season_born": e.get("season", 0),
                              "season_died": season, "days": days_between(e["born"], day), "fit": round(fit, 3),
                              "ret": round(E.total_return(series), 4), "trades": s["trades"], "wins": s["wins"],
                              "net": round(s["net"], 1), "parents": e.get("parents", []), "how": e.get("how", ""),
                              "elite_since": e.get("elite_since")})
        self.pop.pop(bid)
        self.eq.pop(bid, None)
        self._pop_dirty = True

    def _mode(self, day: str) -> str:
        return "live" if day >= (self.meta.get("live_from") or "9999") else "warmup"

    def _day_row(self, day: str, trades: list, fit: dict) -> dict:
        def rel(b):
            return self.eq[b][-1][1] / self.bankroll - 1 if self.eq.get(b) else None

        mur = [rel(b) for b in self.ids("murloc")]
        mur = [x for x in mur if x is not None]
        hoard = next((rel(b) for b in self.ids("hoard") if self.pop[b]["g"].get("group") == "all"), None)
        princes = {int(self.pop[b]["g"]["v"]): rel(b) for b in self.ids("council")}
        act = self.active()
        luck = E.luck_band([fit[b] for b in self.ids("murloc") if b in act])
        judged = [b for b in self.ids("strategy") if self.age(b, day) >= int(self.cfg["min_age"]) and b in act]
        champ = max(judged, key=lambda b: fit[b], default=None)
        beat = (sum(1 for b in judged if luck["p95"] is not None and fit[b] > luck["p95"]) / len(judged)) if judged and luck["p95"] is not None else None

        def r4(x):
            return "" if x is None else round(float(x), 4)

        return {"day": day, "mode": self._mode(day), "alive": len(self.ids("strategy")), "trades": len(trades),
                "wins": sum(1 for t in trades if t["net"] > 0), "open": sum(len(b.positions) for b in self.books.values()),
                "m05": r4(np.percentile(mur, 5)) if mur else "", "m50": r4(np.percentile(mur, 50)) if mur else "",
                "m95": r4(np.percentile(mur, 95)) if mur else "", "hoard": r4(hoard), "tp2": r4(princes.get(2)),
                "tp3": r4(princes.get(3)), "tp5": r4(princes.get(5)), "champ": champ or "",
                "champ_fit": r4(fit[champ]) if champ else "", "luck95": r4(luck["p95"]), "beat": r4(beat)}


# ====================================================================== running it from the pipeline
def tags_for(items, universe, meta) -> dict[int, set[str]]:
    if universe is None:
        return {}
    return {int(i): universe.tags_for(int(i), meta) for i in items}


def start_index(panel: Panel, min_items: int, from_day: str | None = None) -> int | None:
    ff = ffill(panel.typ)
    for t in range(panel.n_days):
        if from_day and panel.days[t] < from_day:
            continue
        if int(DayFeatures(panel, t, ff).eligible.sum()) >= min_items:
            return t
    return None


def load_forecasts(store) -> list[dict]:
    d = Path(store.root) / "learn" / "forecasts"
    rows: list[dict] = []
    for f in sorted(d.glob("*.jsonl"))[-3:] if d.exists() else []:
        rows += store.read_jsonl(str(f.relative_to(store.root)))
    return rows


def run(store, cfg: dict, daily: pd.DataFrame, meta: dict, universe=None, calendar=None, priors=None,
        today: str | None = None, vendor_ids: set[int] | None = None, max_steps: int = 400) -> Arena | None:
    """Step the arena through every completed market day it hasn't seen (days before `today`). Returns the arena
    (loaded, stepped and saved), or None when it's disabled or there isn't enough data to open yet."""
    if not cfg.get("enabled", True):
        return None
    arena = Arena(store, cfg)
    arena.load()
    if daily is None or daily.empty:
        return arena if arena.exists else None
    days = pd.to_datetime(daily["day"]).dt.strftime("%Y-%m-%d")
    done = daily[days < today] if today else daily
    if done.empty:
        return arena if arena.exists else None
    newest = str(pd.to_datetime(done["day"]).max().date())
    has_api = bool((pd.to_numeric(done.get("sold_lo"), errors="coerce") >= 0).any()) if "sold_lo" in done else False
    switch = arena.exists and has_api and arena.meta.get("epoch", "scan") != "api"   # time to leave the warm-up
    if arena.exists and arena.meta.get("last_day") and arena.meta["last_day"] >= newest and not switch:
        return arena
    sample = done["item"].astype(int).unique()
    panel = build_panel(done, meta, tags_for(sample, universe, meta), calendar, priors, vendor_ids,
                        must_include=arena.held_items())
    if not panel.days:
        return arena if arena.exists else None
    fc = forecast_matrix(load_forecasts(store), panel)
    return advance(arena, panel, fc, live_from=today or panel.days[-1], max_steps=max_steps)


def advance(arena: Arena, panel: Panel, fc: dict | None = None, live_from: str | None = None,
            max_steps: int = 400) -> Arena | None:
    """Open the arena if needed, then step it through the panel's days it hasn't seen, and save.

    Auctionator scans and the API measure prices differently (a scan's lowest prices vs the cheapest 15% of units),
    so the switch between them looks like a market move that never happened. An arena opened on scans is a warm-up:
    when the first API day arrives it's archived (arena/warmup/) and a fresh arena opens on that day; the scans
    stay as lookback history for the features."""
    ff = ffill(panel.typ)
    rowmap = {int(i): k for k, i in enumerate(panel.items)}
    first_api = next((d for d, src in zip(panel.days, panel.source) if src == "api"), None)
    if arena.exists and first_api and arena.meta.get("epoch", "scan") != "api":
        arena.archive("warmup")
    if not arena.exists:
        t0 = start_index(panel, int(arena.cfg["start_min_items"]), from_day=first_api)
        if t0 is None:
            return None
        epoch = "api" if first_api and panel.days[t0] >= first_api else "scan"
        arena.create(panel.days[t0], live_from=live_from or panel.days[-1], epoch=epoch)
        first = t0
    else:
        nxt = add_days(arena.meta["last_day"], 1)
        first = next((k for k, d in enumerate(panel.days) if d >= nxt), None)
        if first is None:
            return arena
    for t in range(first, min(panel.n_days, first + max_steps)):
        arena.step(panel, t, ff, fc or {}, rowmap)
    arena.save()
    return arena
    for t in range(first, min(panel.n_days, first + max_steps)):
        arena.step(panel, t, ff, fc, rowmap)
    arena.panel_names = panel.names
    arena.save()
    return arena


# ====================================================================== what the dashboard shows
def _read_days(arena: Arena) -> list[dict]:
    p = arena.root / "days.csv"
    if not p.exists():
        return []
    return list(csv.DictReader(p.open(encoding="utf-8")))


def _recent_trades(arena: Arena, months: int = 2) -> list[dict]:
    d = arena.root / "trades"
    rows: list[dict] = []
    for f in sorted(d.glob("*.csv"))[-months:] if d.exists() else []:
        rows += list(csv.DictReader(f.open(encoding="utf-8")))
    return rows


def _f(x, nd=4):
    try:
        v = float(x)
    except (TypeError, ValueError):
        return None
    return None if math.isnan(v) else round(v, nd)


def _band_for(arena: Arena, k: int, q: float = 95) -> float | None:
    """The murlocs' q-th percentile fitness over their last k days (the bar for a k-day record)."""
    vals = [E.fitness(arena._series(b)[-(k + 1):], k) for b in arena.ids("murloc")]
    return round(float(np.percentile(vals, q)), 3) if len(vals) >= 5 else None


def gladiators(arena: Arena) -> list[dict]:
    """Challengers whose record since they were first crowned beats the murlocs: candidates to be hired."""
    p = arena.cfg["promote"]
    out = []
    last = arena.meta.get("last_day")
    for bid in arena.ids("strategy"):
        e = arena.pop[bid]
        since = e.get("elite_since")
        if not since or not last or days_between(since, last) < int(p["min_days"]):
            continue
        series = arena._series(bid, since)
        k = len(series) - 1
        if k < int(p["min_days"]):
            continue
        post = E.fitness(series, k)
        trades = int(arena.books[bid].stats["trades"]) - int(e.get("elite_trades", 0))
        bar = _band_for(arena, k, float(p.get("quantile", 95)))
        if bar is None or post <= bar or trades < int(p["min_trades"]):
            continue
        out.append({"id": bid, "name": name_of(e), "family": e["g"]["family"], "desc": G.describe(e["g"]), "g": e["g"],
                    "since": since, "days": k, "fit_since": round(post, 3), "bar": round(bar, 3),
                    "ret_since": round(series[-1] / series[0] - 1, 4) if series and series[0] else None, "trades": trades})
    out.sort(key=lambda x: -x["fit_since"])
    return out


def hired_records(arena: Arena) -> list[dict]:
    """Each hired Gladiator's record since you hired it, against the murlocs' median over the same days."""
    out = []
    for h in arena.cfg.get("promoted") or []:
        bid = int(h.get("id", -1))
        rec = {"id": bid, "name": h.get("name"), "hired": h.get("hired"), "status": "ok"}
        if bid not in arena.pop:
            rec["status"] = "gone"
            out.append(rec)
            continue
        series = arena._series(bid, h.get("hired"))
        k = len(series) - 1
        rec.update({"desc": G.describe(arena.pop[bid]["g"]), "days": max(k, 0)})
        if k >= 3:
            vals = [E.fitness(arena._series(b)[-(k + 1):], k) for b in arena.ids("murloc")]
            rec["fit_since"] = round(E.fitness(series, k), 3)
            rec["bar"] = round(float(np.median(vals)), 3) if vals else None
            rec["ret_since"] = round(series[-1] / series[0] - 1, 4) if series[0] else None
            if k >= int(arena.cfg["promote"]["min_days"]) and rec["bar"] is not None and rec["fit_since"] < rec["bar"]:
                rec["status"] = "release"
        out.append(rec)
    return out


def summary(arena: Arena | None, meta: dict, now: datetime | None = None, findings: dict | None = None) -> dict:
    """lab.json for the dashboard (also read by Discord and the addon). `findings`: challenger id -> the id of a
    pending scout report finding that proposes hiring it (so the addon and Discord can offer Hire / Pass)."""
    if arena is None or not arena.exists:
        return {"status": "waiting", "why": "The arena opens once enough days of prices exist (about a week of full scans)."}
    names = {int(i): (m or {}).get("name") or f"item {i}" for i, m in (meta or {}).items()}
    fit = arena.fitness_all()
    last = arena.meta.get("last_day")
    strat = arena.ids("strategy")
    act = arena.active()
    mur = [b for b in arena.ids("murloc") if b in act]
    luck = E.luck_band([fit[b] for b in mur])
    old_enough = [b for b in strat if arena.age(b) >= int(arena.cfg["min_age"])]
    judged = [b for b in old_enough if b in act]          # a record to judge: it has traded
    idle = len(old_enough) - len(judged)

    def card(bid: int) -> dict:
        e = arena.pop[bid]
        s = arena.books[bid].stats
        series = arena._series(bid)
        return {"id": bid, "name": name_of(e), "kind": e["kind"], "family": e["g"]["family"],
                "group": e["g"].get("group", "all"), "desc": G.describe(e["g"]), "fit": round(fit[bid], 3),
                "fitness": round(fit[bid], 3),
                "ret": round(E.total_return(series), 4), "dd": round(E.max_drawdown(series), 4), "days": arena.age(bid),
                "trades": s["trades"], "win": round(s["wins"] / s["trades"], 3) if s["trades"] else None,
                "avg": round(s["net"] / s["cost"], 4) if s["cost"] else None, "open": len(arena.books[bid].positions),
                "beats": bool(luck["p95"] is not None and fit[bid] > luck["p95"] and arena.age(bid) >= int(arena.cfg["min_age"])),
                "crowned": int(e.get("crowned", 0)), "elite_since": e.get("elite_since"), "born": e["born"],
                "how": e.get("how", ""), "parents": e.get("parents", [])}

    ranked = sorted((b for b in strat if b in act), key=lambda b: fit[b], reverse=True)
    leaders = [card(b) for b in ranked[:25]]
    fams = []
    judged_set = set(judged)
    for fam in G.STRATEGY_FAMILIES:
        ids = [b for b in strat if arena.pop[b]["g"]["family"] == fam]
        jd = [b for b in ids if b in judged_set]
        fs = [fit[b] for b in jd]
        tr = sum(arena.books[b].stats["trades"] for b in ids)
        cost = sum(arena.books[b].stats["cost"] for b in ids)
        net = sum(arena.books[b].stats["net"] for b in ids)
        fams.append({"family": fam, "name": G.FAMILY_NAMES[fam], "idea": G.FAMILY_IDEAS[fam], "n": len(ids),
                     "judged": len(jd), "idle": sum(1 for b in ids if b not in act),
                     "median": round(float(np.median(fs)), 3) if fs else None,
                     "best": round(float(max(fs)), 3) if fs else None,
                     "beat": round(sum(1 for x in fs if luck["p95"] is not None and x > luck["p95"]) / len(fs), 3) if fs and luck["p95"] is not None else None,
                     "trades": tr, "avg": round(net / cost, 4) if cost else None})
    fams.sort(key=lambda x: (x["median"] is None, -(x["median"] or 0)))
    groups = []
    for grp in sorted({arena.pop[b]["g"].get("group", "all") for b in judged}):
        fs = [fit[b] for b in judged if arena.pop[b]["g"].get("group", "all") == grp]
        groups.append({"group": grp, "words": G.GROUP_WORDS.get(grp, grp), "n": len(fs), "median": round(float(np.median(fs)), 3)})
    # fitness spread: challengers vs murlocs
    edges = np.linspace(-4, 4, 17)
    def hist(vals):
        v = np.clip(np.asarray(vals, dtype=float), -3.999, 3.999)
        return np.histogram(v, bins=edges)[0].tolist() if len(v) else [0] * (len(edges) - 1)
    days = _read_days(arena)
    curves = {"day": [d["day"] for d in days], "mode": [d["mode"] for d in days],
              **{k: [_f(d.get(k)) for d in days] for k in ("m05", "m50", "m95", "hoard", "tp2", "tp3", "tp5", "luck95", "beat")}}
    champ = ranked[0] if ranked else None
    champ_curve = None
    if champ:
        ser = arena.eq.get(champ, [])
        champ_curve = {"day": [d for d, _ in ser], "ret": [round(v / arena.bankroll - 1, 4) for _, v in ser]}
    seasons = arena.store.read_jsonl(f"{ROOT}/seasons.jsonl")[-12:]
    for s in seasons:
        s.pop("elites", None)
        if s.get("champion"):
            s["champion"].pop("g", None)
    # today's picks: what the leaders and the Trade Princes ordered at the latest close
    picks = []
    top = set(ranked[:10])
    for bid, orders in sorted(arena.today.items()):
        e = arena.pop.get(bid)
        if not e or not (bid in top or e["kind"] == "council"):
            continue
        for o in orders:
            picks.append({"by": name_of(e), "by_id": bid, "kind": e["kind"], "item": int(o["item"]),
                          "name": names.get(int(o["item"]), f"item {o['item']}"), "limit": round(float(o["limit"])),
                          "tp": o.get("tp"), "sl": o.get("sl"), "hold": o.get("hold"), "until": o.get("until")})
    princes = []
    for bid in arena.ids("council"):
        b = arena.books[bid]
        princes.append({**card(bid), "v": arena.pop[bid]["g"]["v"],
                        "positions": [{"item": int(p["item"]), "name": names.get(int(p["item"]), ""), "units": int(p["units"]) - int(p["sold"]),
                                       "px": round(float(p["px"])), "target": round(float(p["target"])), "until": p["until"]}
                                      for p in b.positions]})
    hoards = [card(b) for b in arena.ids("hoard")]
    trades = _recent_trades(arena)
    watch = {str(x) for x in ([champ] if champ else []) + arena.ids("council")}
    recent = [dict(t, name=names.get(int(t["item"]), "")) for t in trades if t["id"] in watch][-40:]
    skill = next((s.get("skill") for s in reversed(seasons) if s.get("skill")), None)
    promoted = arena.cfg.get("promoted") or []
    hired_ids = {int(p.get("id")) for p in promoted if p.get("id") is not None}
    glads = gladiators(arena)
    for gd in glads:
        gd["hired"] = gd["id"] in hired_ids
        if findings and gd["id"] in findings:
            gd["finding"] = findings[gd["id"]]
    return {
        "status": "open", "generated": (now or datetime.now(timezone.utc)).isoformat(timespec="seconds"),
        "as_of": last, "start": arena.meta.get("start"), "live_from": arena.meta.get("live_from"),
        "days": int(arena.meta.get("days", 0)), "season": int(arena.meta.get("season", 0)),
        "next_season": add_days(arena.meta["season_day"], int(arena.cfg["season_days"])) if arena.meta.get("season_day") else None,
        "counts": {"challengers": len(strat), "murlocs": len(arena.ids("murloc")), "hoards": len(arena.ids("hoard")),
                   "princes": len(arena.ids("council")), "ever": int(arena.meta.get("next_id", 1)) - 1,
                   "judged": len(judged), "idle": idle},
        "bankroll": arena.bankroll, "luck": luck,
        "beating": {"n": sum(1 for b in judged if luck["p95"] is not None and fit[b] > luck["p95"]), "of": len(judged),
                    "expected": round(0.05 * len(judged), 1)},
        "skill": skill, "leaders": leaders, "families": fams, "groups": groups,
        "hist": {"edges": edges.tolist(), "challengers": hist([fit[b] for b in judged]), "murlocs": hist([fit[b] for b in mur])},
        "curves": curves, "champion": champ_curve and {**card(champ), **champ_curve},
        "seasons": seasons, "picks": picks[:40], "princes": princes, "hoards": hoards, "recent": recent,
        "gladiators": glads, "promoted": promoted, "hired": hired_records(arena),
        "epoch": arena.meta.get("epoch", "scan"),
        "warmup": (arena.root / "warmup" / "meta.json").exists(),
    }


def gladiator_bets(arena: Arena | None, meta: dict, day: str) -> list[dict]:
    """Today's orders by hired Gladiators, as bets for the wager cards (kind "arena")."""
    if arena is None or not arena.exists:
        return []
    out = []
    names = {int(i): (m or {}).get("name") for i, m in (meta or {}).items()}
    records = {r["id"]: r for r in hired_records(arena)}
    for h in arena.cfg.get("promoted") or []:
        bid = int(h.get("id", -1))
        e = arena.pop.get(bid)
        if not e:
            continue
        s = arena.books[bid].stats
        hr = records.get(bid) or {}
        # its stake weight: how far above the murlocs' median it has stayed since you hired it (neutral until then)
        margin = (hr.get("fit_since") or 0) - (hr.get("bar") or 0) if hr.get("fit_since") is not None else 0.0
        weight = float(min(3.0, max(0.25, 1 + margin / 2)))
        rec = (f"{s['trades']} trades, {s['wins'] / s['trades']:.0%} won, {s['net'] / s['cost']:+.0%} average"
               if s["trades"] and s["cost"] else "no closed trades yet")
        for o in arena.today.get(bid, []):
            limit = float(o["limit"])
            tp = float(o.get("tp") or 0.15)
            hold = int(o.get("hold") or 7)
            out.append({"id": f"arena:{int(o['item'])}:{day}", "kind": "arena", "item": int(o["item"]),
                        "name": names.get(int(o["item"])) or f"item {o['item']}", "entry_max": limit, "qty": 10_000,
                        "target": limit * (1 + tp) / 0.95, "target_date": add_days(day, hold) + "T10:00:00+00:00",
                        "rationale": f"Gladiator {name_of(e)} bought it: {G.describe(e['g'])} Its arena record: {rec}.",
                        "source": name_of(e), "stop": limit * (1 - float(o["sl"])) if o.get("sl") else None,
                        "weight": round(weight, 2),
                        "record": (f"steadiness {hr['fit_since']:.2f} vs the murlocs' {hr['bar']:.2f} since you hired it"
                                   if hr.get("fit_since") is not None and hr.get("bar") is not None else "hired recently: neutral weight")})
    return out
