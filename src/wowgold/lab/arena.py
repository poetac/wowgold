"""The Gurubashi Arena: hundreds of simulated goblin challengers trade the real market with imaginary gold.

Every market day each challenger settles yesterday's orders and its open positions at that day's prices on the
primary house, is marked to market, and (on its decision days) places new orders: the live record. Every
`season_days` a season ends and the challengers are judged on clean evidence, not on the live record:

  trials     every challenger and three Murloc twins (same days, same sizes, same exits, random items) start again
             with fresh imaginary gold on every auction house with data, over the latest weeks and over periods
             drawn from the history (trials.py); only the choice of items separates a challenger from its twins
  score      theta: the per-day Sharpe of its excess over its twins, pooled over houses and periods (random effects),
             then shrunk toward its family's (empirical Bayes): a short or lucky record moves little
  luck       the same statistic for a twin against the other twins (the placebo), centred and scaled on the bulk of
             the challengers (Efron's empirical null); p-values, a Benjamini-Hochberg watch list, the share with an
             edge (Storey; Barras-Scaillet-Wermers) and placebo bands for every headline
  forward    the prediction test: last season's scores against the week that followed, on every house, from flat
             books, against the twins and against a placebo (stats.py; docs/LAB.md, "Can it see the future yet?")
  selection  age layers, at most a third retired, NSGA-II within layers, protected niche-archive members and
             Gladiator candidates (evolve.py); births from the operator bandit (hall.py)
  Gladiators the top candidates by theta each season are replayed forward from their crowning day with 19 twins on
             every house; an anytime-valid e-value (testing by betting) and e-BH decide who may be hired

Murlocs (random entries) and Hoard Keepers (buy-and-hold baskets) live in the arena as yardsticks for the live record.
Trade Princes copy the elites (votes, or fixed-share Hedge weights). Nothing here touches the game or real gold.

Storage on the data branch, `arena/` (docs/LAB.md, "Storage"):
  meta.json            version, seed, days, season, next id, houses, library versions
  population.jsonl     who's alive: genome, kind, birth, parents, score, mutation rates (rewritten at seasons)
  books.csv, open.csv  cash and running trade stats; open positions and waiting orders (rewritten daily)
  equity/YYYY-MM.csv   daily equity and exposure on the primary house (append-only; d = day of month)
  trades/YYYY-MM.csv   closed trades on the primary house (append-only)
  trials/sNNNN.csv.gz  every (cell, challenger) result of a season's trials (written once)
  retired/sNNNN.jsonl.gz  who retired that season, with their last record (written once)
  seasons.jsonl        one line per season: the scoreboard (append-only)
  days.csv             one line per day (append-only)
  last_season.json, gladiators.json, archive.json, hall.json   state rewritten at season changes
  v1/                  the first arena (version 1), kept for the record
Everything is a pure function of the daily market data, the seed and the library versions, so a lost state can be
rebuilt by replay.
"""

from __future__ import annotations

import csv
import gzip
import io
import json
import math
import time
from collections import Counter, defaultdict
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

import numpy as np
import pandas as pd

from ..plan import DEPOSIT_RATE
from . import evolve as E
from . import genome as G
from . import hall as H
from . import qd
from . import stats as S
from . import surrogate as SU
from .decide import decide
from .engine import CUT, Book, add_days, days_between
from .panel import Panel, build_panel, by_source
from .signals import DayFeatures, ffill, forecast_matrix
from .stress import fragile, stress_test
from .trials import Cell, evidence, forward_cells, paired, plan_cells, run_cells, trial_rows, write_log
from .world import NEUTRAL, World, make_house, make_world

VERSION = 2
ROOT = "arena"
# share of the vendor price a listing up for a day loses when it doesn't sell: Forever keeps Classic's rule, 5% / 20% /
# 60% for 2 / 8 / 24 h (plan.DEPOSIT_RATE, matched to the owner's deposit mails), so a full day costs the 24 h rate
# whichever duration is used; Blackwater charges five times as much (world.NEUTRAL_DEPOSIT, docs/API_NOTES.md).
# The day's rate comes from settings game.fees.deposit_fraction_24h (world.deposit); this is the default without it.
DEPOSIT = DEPOSIT_RATE[24]
KINDS = ("strategy", "murloc", "hoard", "council")
DEFAULTS = {
    "enabled": True,
    "population": 720,          # strategy challengers (constant from season to season)
    "murlocs": 96,              # random-entry yardsticks for the live record
    "bankroll_gold": 100,       # each challenger starts with this much imaginary gold
    "season_days": 7,
    "elite_frac": 0.2,
    "cull_frac": 0.33,          # at most a third of the judged retire each season
    "min_per_family": 12,
    "min_age": 7,               # days before a challenger can be judged
    "min_trades": 8,            # closed trades (over a season's trials) before it can be judged
    "min_exposure": 0.02,       # average share of its gold invested, over its trials
    "fitness_window": 28,
    "council_top": 0.1,
    "start_min_items": 150,     # the arena opens on the first day with this many tradable items...
    "min_api_days": 7,          # ...and at least this many days of Blizzard API prices
    "seed": 20261128,
    "keep_days": 150,           # equity history kept in memory (files keep everything)
    "history_days": 150,        # how far back the trials may look (days)
    "houses": None,             # which houses (None: every house in settings.yaml, primary first)
    "min_house_days": 8,        # a house joins the trials once it has this many days of data
    "trials": {"days": 21, "min_days": 7, "past": 1, "twins": 3},
    "fdr": 0.10,
    "stress": {"paths": 6, "days": 21, "top": 40, "dd": 0.35, "ruin": 0.2},
    "surrogate": {"history_seasons": 26, "min_cv": 0.05},
    "hedge": {"experts": 20, "share": 1 / 14},
    "promote": {"twins": 19, "alpha": 0.10, "per_season": 5, "min_days": 21, "min_trades": 10, "expire_days": 84,
                "year_alpha": 0.10},    # the chance of any false Gladiator in a year, with no edge anywhere
    "max_seconds": 900,         # one run stops stepping after this long (the next run carries on)
}
BOOK_COLS = ["id", "cash", "trades", "wins", "net", "cost", "dep", "best", "worst", "held_days", "bought"]
TRADE_COLS = ["d", "id", "item", "days", "units", "px", "out", "net", "ret", "reason"]
DAY_COLS = ["day", "alive", "trades", "wins", "open", "m05", "m50", "m95", "hoard", "tp2", "tp3", "tp5",
            "th", "champ", "champ_score", "exposure"]
OPEN_INT = ("item", "units", "sold", "hold", "src", "index")
OPEN_FLOAT = ("px", "cost", "target", "stop", "proceeds", "dep", "limit", "budget", "tp", "sl", "med")
OPEN_STR = ("buy", "until", "closing", "reason", "ready", "placed", "expires")
OPEN_COLS = ["id", "kind"] + list(OPEN_INT) + list(OPEN_FLOAT) + list(OPEN_STR)
POS_DEFAULTS = {"until": "", "closing": "", "sold": 0, "proceeds": 0.0, "dep": 0.0, "stop": 0.0, "target": 0.0}
SQRT_W = math.sqrt(28)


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
    f = entry["g"]["family"]
    if f == "council":
        return f"Trade Prince of {entry['g']['v']} votes"
    if f == "hedge":
        return "Trade Prince of the Scales"
    if f == "index":
        return f"Hoard Keeper of {G.GROUP_WORDS.get(entry['g'].get('group', 'all'), 'anything')}"
    return f"{G.FAMILY_NAMES.get(f, f)} #{entry['id']}"


def _r(x, nd=4):
    try:
        v = float(x)
    except (TypeError, ValueError):
        return None
    return None if (math.isnan(v) or math.isinf(v)) else round(v, nd)


def lib_versions() -> dict:
    return {"numpy": np.__version__, "pandas": pd.__version__}


class Arena:
    def __init__(self, store, cfg: dict):
        self.store, self.cfg = store, cfg
        self.root = Path(store.root) / ROOT
        self.meta: dict = {}
        self.pop: dict[int, dict] = {}
        self.books: dict[int, Book] = {}
        self.eq: dict[int, list] = {}         # [day, equity, exposure (per mille)]
        self.today: dict[int, list] = {}      # orders placed at the latest close
        self.hedge_weights: dict = {}
        self._eq_rows: dict[tuple, tuple] = {}
        self._trades: list[dict] = []
        self._retired: list[dict] = []
        self._seasons: list[dict] = []
        self._days: list[dict] = []
        self._pop_dirty = False
        self._last_season: dict | None = None
        self._glad: dict | None = None
        self._archive: dict = {}
        self._hall: dict = {}
        self._state_dirty = False
        self.bankroll = float(cfg["bankroll_gold"]) * 10_000
        self.cut = CUT
        self.reset_weekday = int(cfg.get("reset_weekday", 1))
        self.migrated = False

    # ================================================================== storage
    @property
    def exists(self) -> bool:
        return bool(self.meta)

    def load(self) -> bool:
        self.meta = self.store.read_json(f"{ROOT}/meta.json", {}) or {}
        if self.meta and int(self.meta.get("version", 0)) < VERSION:
            self.migrate_v1()
        if not self.meta or int(self.meta.get("version", 0)) != VERSION:
            self.meta = {}
            return False
        self.cut = float(self.meta.get("cut", CUT))
        for r in self.store.read_jsonl(f"{ROOT}/population.jsonl"):
            self.pop[int(r["id"])] = r
        bp = self.root / "books.csv"
        if bp.exists():
            for r in csv.DictReader(bp.open(encoding="utf-8")):
                bid = int(r["id"])
                b = Book(cash=float(r["cash"]), cut=self.cut)
                b.stats = {"trades": int(r["trades"]), "wins": int(r["wins"]), "net": float(r["net"]),
                           "cost": float(r["cost"]), "dep": float(r["dep"]),
                           "best": float(r["best"]) if r["best"] not in ("", "None") else None,
                           "worst": float(r["worst"]) if r["worst"] not in ("", "None") else None,
                           "held_days": int(r["held_days"]), "bought": int(r.get("bought") or 0)}
                self.books[bid] = b
        op = self.root / "open.csv"
        if op.exists():
            for r in csv.DictReader(op.open(encoding="utf-8")):
                b = self.books.get(int(r["id"]))
                if b is None:
                    continue
                d = {}
                for k in OPEN_INT:
                    if r.get(k, "") != "":
                        d[k] = int(r[k])
                for k in OPEN_FLOAT:
                    if r.get(k, "") != "":
                        d[k] = float(r[k])
                for k in OPEN_STR:
                    if r.get(k, "") != "":
                        d[k] = r[k]
                if r["kind"] == "p":
                    for k, v in POS_DEFAULTS.items():
                        d.setdefault(k, v)
                    b.positions.append(d)
                else:
                    b.orders.append(d)
        for bid in self.pop:
            self.books.setdefault(bid, Book(cash=self.bankroll, cut=self.cut))
            self.eq.setdefault(bid, [])
        edir = self.root / "equity"
        files = sorted(edir.glob("*.csv"))[-7:] if edir.exists() else []
        cutoff = add_days(self.meta.get("last_day") or "2000-01-01", -int(self.cfg["keep_days"]))
        for f in files:
            month = f.stem
            for r in csv.reader(f.open(encoding="utf-8")):
                if not r or r[0] == "d":
                    continue
                day = f"{month}-{int(r[0]):02d}"
                if day < cutoff:
                    continue
                bid = int(r[1])
                if bid in self.eq:
                    self.eq[bid].append([day, float(r[2]), int(r[3]) if len(r) > 3 and r[3] != "" else 0])
        for bid in self.eq:
            self.eq[bid].sort(key=lambda x: x[0])
        self._last_season = self.store.read_json(f"{ROOT}/last_season.json", None)
        self._glad = self.store.read_json(f"{ROOT}/gladiators.json", None)
        self._archive = self.store.read_json(f"{ROOT}/archive.json", {}) or {}
        self._hall = self.store.read_json(f"{ROOT}/hall.json", {}) or {}
        last = self.meta.get("last_day")
        self.today = {bid: [o for o in b.orders if o.get("placed") == last] for bid, b in self.books.items()}
        self.today = {k: v for k, v in self.today.items() if v}
        return True

    def migrate_v1(self) -> None:
        """Version 1 arenas are kept for the record in arena/v1/ (nothing is deleted); a new one opens."""
        import shutil

        dest = self.root / "v1"
        if dest.exists():
            n = 2
            while (self.root / f"v1-{n}").exists():
                n += 1
            dest = self.root / f"v1-{n}"
        dest.mkdir(parents=True, exist_ok=True)
        for f in list(self.root.iterdir()):
            if f == dest or f.name.startswith("v1"):
                continue
            shutil.move(str(f), str(dest / f.name))
        self.meta = {}
        self.migrated = True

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
        buf = io.StringIO()
        w = csv.writer(buf, lineterminator="\n")
        w.writerow(OPEN_COLS)
        for bid in sorted(self.books):
            b = self.books[bid]
            for kind, rows in (("p", b.positions), ("o", b.orders)):
                for d in rows:
                    out = [bid, kind]
                    for k in OPEN_INT:
                        out.append("" if d.get(k) in (None, "") else int(d[k]))
                    for k in OPEN_FLOAT:
                        out.append("" if d.get(k) in (None, "") else repr(float(d[k])))
                    for k in OPEN_STR:
                        out.append(d.get(k) or "")
                    w.writerow(out)
        self._atomic(self.root / "open.csv", buf.getvalue())
        by_month: dict[str, list] = defaultdict(list)
        for (day, bid), (e, ex) in sorted(self._eq_rows.items()):
            by_month[day[:7]].append((int(day[8:10]), bid, int(round(e)), int(ex)))
        for month, rr in by_month.items():
            self._append_csv(self.root / "equity" / f"{month}.csv", ["d", "id", "eq", "ex"], rr)
        tm: dict[str, list] = defaultdict(list)
        for t in self._trades:
            tm[t["sell"][:7]].append([int(t["sell"][8:10]), t["id"], t["item"], t["days"], t["units"], t["px"],
                                      t["out"], t["net"], t["ret"], t["reason"]])
        for month, rr in tm.items():
            self._append_csv(self.root / "trades" / f"{month}.csv", TRADE_COLS, rr)
        if self._retired:
            by_season: dict[int, list] = defaultdict(list)
            for r in self._retired:
                by_season[int(r.get("season_died", 0))].append(r)
            for sn, rows in by_season.items():
                self._write_gz_jsonl(self.root / "retired" / f"s{sn:04d}.jsonl.gz", rows)
        if self._seasons:
            self.store.append_jsonl(f"{ROOT}/seasons.jsonl", self._seasons)
        if self._days:
            self._append_csv(self.root / "days.csv", DAY_COLS, [[d.get(c, "") for c in DAY_COLS] for d in self._days])
        if self._state_dirty:
            if self._last_season is not None:
                self.store.write_json(f"{ROOT}/last_season.json", self._last_season, indent=None)
            if self._glad is not None:
                self.store.write_json(f"{ROOT}/gladiators.json", self._glad, indent=None)
            self.store.write_json(f"{ROOT}/archive.json", self._archive, indent=None)
            self.store.write_json(f"{ROOT}/hall.json", self._hall, indent=None)
        self._eq_rows.clear()
        self._trades.clear()
        self._retired.clear()
        self._seasons.clear()
        self._days.clear()
        self._pop_dirty = False
        self._state_dirty = False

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

    @staticmethod
    def _write_gz_jsonl(path: Path, rows: list[dict]) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        old = b""
        if path.exists():
            with gzip.open(path, "rb") as fh:
                old = fh.read()
        data = old + "".join(json.dumps(r, sort_keys=True, separators=(",", ":")) + "\n" for r in rows).encode("utf-8")
        tmp = path.with_suffix(path.suffix + ".tmp")
        with open(tmp, "wb") as fh:
            with gzip.GzipFile(filename="", mode="wb", fileobj=fh, mtime=0, compresslevel=9) as gz:
                gz.write(data)
        tmp.replace(path)

    def read_retired(self, since_season: int = 0) -> list[dict]:
        out = []
        d = self.root / "retired"
        if not d.exists():
            return out
        for f in sorted(d.glob("s*.jsonl.gz")):
            try:
                sn = int(f.name[1:5])
            except ValueError:
                continue
            if sn < since_season:
                continue
            with gzip.open(f, "rt", encoding="utf-8") as fh:
                out += [json.loads(line) for line in fh if line.strip()]
        return out

    # ================================================================== life
    def held_items(self) -> set[int]:
        return {i for b in self.books.values() for i in b.holding()}

    def _birth(self, kind: str, g: dict, day: str, season: int, parents: list, how: str, sa: dict | None = None,
               pred: float | None = None) -> int:
        bid = int(self.meta["next_id"])
        self.meta["next_id"] = bid + 1
        e = {"id": bid, "kind": kind, "g": g, "born": day, "season": season, "parents": parents, "how": how}
        if kind == "strategy":
            e["sa"] = sa or dict(G.SA_DEFAULT)
        if pred is not None:
            e["pred"] = round(float(pred), 5)
        self.pop[bid] = e
        self.books[bid] = Book(cash=self.bankroll, cut=self.cut)
        self.eq[bid] = []
        self._record_eq(bid, day, self.bankroll, 0)
        self._pop_dirty = True
        return bid

    def _record_eq(self, bid: int, day: str, e: float, ex: int) -> None:
        e = float(round(e))   # whole copper and per-mille exposure, exactly as saved: a reload ranks the same
        h = self.eq.setdefault(bid, [])
        if h and h[-1][0] == day:
            h[-1][1], h[-1][2] = e, int(ex)
        else:
            h.append([day, e, int(ex)])
        if len(h) > int(self.cfg["keep_days"]) + 5:
            del h[: len(h) - int(self.cfg["keep_days"])]
        self._eq_rows[(day, bid)] = (e, int(ex))

    def create(self, day: str, live_from: str, cut: float = CUT, houses: list | None = None) -> None:
        cfg = self.cfg
        self.cut = float(cut)
        self.meta = {"version": VERSION, "seed": int(cfg["seed"]), "created": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                     "start": day, "live_from": live_from, "last_day": "", "season": 0, "season_day": day, "next_id": 1,
                     "days": 0, "epoch": "api", "cut": self.cut, "crowned_ever": 0, "judged_ever": 0,
                     "houses": houses or [], "libs": lib_versions()}
        rng = np.random.default_rng([int(cfg["seed"]), 0])
        keys: set[str] = set()
        fams = list(G.STRATEGY_FAMILIES)
        per = max(1, int(cfg["population"]) // len(fams))
        plan = [f for f in fams for _ in range(per)]
        k = 0
        while len(plan) < int(cfg["population"]):
            plan.append(fams[k % len(fams)])
            k += 1
        for fam in plan:
            for _ in range(200):
                g = G.random_genome(rng, fam)
                if G.key(g) not in keys:
                    break
            keys.add(G.key(g))
            self._birth("strategy", g, day, 0, [], "seed")
        for _ in range(int(cfg["murlocs"])):
            self._birth("murloc", G.random_genome(rng, "random"), day, 0, [], "seed")
        for grp in G.INDEX_GROUPS:
            self._birth("hoard", G.index_genome(grp), day, 0, [], "seed")
        for v in G.COUNCIL_VOTES:
            self._birth("council", G.council_genome(v), day, 0, [], "seed")
        self._birth("council", G.hedge_genome(), day, 0, [], "seed")

    # ------------------------------------------------------------------ helpers
    def _series(self, bid: int, since: str | None = None) -> list[float]:
        return [v for d, v, _ in self.eq.get(bid, []) if since is None or d >= since]

    def fitness_all(self) -> dict[int, float]:
        w = int(self.cfg["fitness_window"])
        return {bid: E.fitness(self._series(bid), w) for bid in self.pop}

    def age(self, bid: int, day: str | None = None) -> int:
        return days_between(self.pop[bid]["born"], day or self.meta.get("last_day") or self.pop[bid]["born"])

    def active(self) -> set[int]:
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

    def score_of(self, bid: int) -> float | None:
        """The selection score on the steadiness scale: theta x sqrt(28) (the 28-day t-statistic of excess over its
        twins that its shrunk edge would give), after the first season."""
        v = self.pop.get(bid, {}).get("theta")
        return None if v is None else float(v) * SQRT_W

    def live_excess(self, world: World, bid: int, since: str | None = None) -> list[tuple[str, float]]:
        """Daily drift-neutral excess log returns of a challenger's live record on the primary house."""
        e = self.pop.get(bid)
        ser = [x for x in self.eq.get(bid, []) if since is None or x[0] >= since]
        if not e or len(ser) < 2:
            return []
        hx = world.home
        gidx = hx.group_index()
        R = gidx.get(e["g"].get("group", "all"), gidx["all"])
        out = []
        for (d0, e0, x0), (d1, e1, _) in zip(ser[:-1], ser[1:]):
            t = hx.panel.day_index(d1)
            r = math.log(max(e1, 1.0) / max(e0, 1.0))
            out.append((d1, r - (x0 / 1000) * (float(np.nan_to_num(R[t])) if t is not None else 0.0)))
        return out

    # ------------------------------------------------------------------ the day
    def step(self, world: World, t: int) -> None:
        hx = world.home
        p = hx.panel
        day = p.days[t]
        m = hx.market(t, world.deposit)
        trades: list[dict] = []
        for bid in sorted(self.pop):
            e = self.pop[bid]
            b = self.books[bid]
            b.settle(m, trades, {"id": bid, "family": e["g"]["family"], "group": e["g"].get("group", "all")})
            inv = b.invested(m)
            eq = b.cash + inv
            self._record_eq(bid, day, eq, int(round(1000 * inv / eq)) if eq > 0 else 0)
        self._trades += trades
        self.meta["last_day"] = day
        self.meta["days"] = int(self.meta.get("days", 0)) + 1
        if days_between(self.meta["season_day"], day) >= int(self.cfg["season_days"]):
            self._new_season(world, t)
        council = set((self._last_season or {}).get("council") or [])
        if not council:     # before the first season: the hot hand of the live record
            fit = self.fitness_all()
            strat = sorted((b for b in self.ids("strategy") if self.age(b, day) >= 3), key=lambda b: (fit[b], -b), reverse=True)
            k = max(1, int(round(float(self.cfg["council_top"]) * len(strat)))) if strat else 0
            council = {b for b in strat[:k] if fit[b] > 0}
        feats = DayFeatures(p, t, hx.ff, world.fc, hx, self.reset_weekday)
        cache: dict = {}
        votes: dict[int, list] = defaultdict(list)
        self.today = {}
        for bid in sorted(self.pop):
            e = self.pop[bid]
            if e["kind"] == "council":
                continue
            b = self.books[bid]
            equity = self.eq[bid][-1][1] if self.eq.get(bid) else self.bankroll
            placed = decide(e["g"], e["born"], b, equity, p.items, p.groups, feats, cache, day,
                            lambda bid=bid: self._rng(bid, day))
            if placed:
                self.today[bid] = placed
                if bid in council:
                    for o in placed:
                        votes[int(o["item"])].append((bid, e["g"], o))
        for bid in self.ids("council"):
            e = self.pop[bid]
            placed = (self._hedge(bid, e, world, feats, day) if e["g"]["family"] == "hedge"
                      else self._council(bid, e, votes, p, feats, day))
            if placed:
                self.today[bid] = placed
        self._days.append(self._day_row(day, trades))

    def _council(self, bid: int, e: dict, votes: dict, panel: Panel, f: DayFeatures, day: str) -> list[dict]:
        g = e["g"]
        b = self.books[bid]
        slots = min(int(g["maxnew"]), int(g["maxpos"]) - b.open_count())
        if slots <= 0 or not votes:
            return []
        held = b.holding()
        rowmap = {int(i): k for k, i in enumerate(panel.items)}
        cands = [(item, vs) for item, vs in votes.items() if len(vs) >= int(g["v"]) and item not in held and item in rowmap
                 and not any(v[2].get("src") for v in vs)]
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

    def hedge_weights_now(self, world: World) -> dict:
        """Fixed-share Hedge with the AdaHedge step size (Herbster & Warmuth 1998; de Rooij et al. 2014) over this
        season's experts (the top challengers by theta, hired Gladiators) and cash, from their daily drift-neutral
        excess returns since the season began: loss = (0.2 - clip(x, -0.2, 0.2)) / 0.4."""
        ls = self._last_season or {}
        hired = [int(x["id"]) for x in self.cfg.get("promoted") or [] if x.get("id") is not None]
        experts = [int(x) for x in (ls.get("experts") or []) + hired if int(x) in self.pop]
        experts = list(dict.fromkeys(experts))
        if not experts:
            return {}
        since = ls.get("day")
        xs = {x: dict(self.live_excess(world, x, since)) for x in experts}
        days = sorted({d for v in xs.values() for d in v if d > (since or "")})
        names = experts + ["cash"]
        N = len(names)
        w = np.full(N, 1.0 / N)
        Delta, alpha = 0.0, float(self.cfg["hedge"]["share"])
        for d in days:
            loss = np.array([(0.2 - min(0.2, max(-0.2, xs[x].get(d, 0.0)))) / 0.4 for x in experts] + [0.5])
            eta = math.log(N) / Delta if Delta > 1e-12 else 50.0
            eta = min(eta, 50.0)
            h = float(w @ loss)
            lm = float(loss.min())
            mix = lm - math.log(float(w @ np.exp(-eta * (loss - lm)))) / eta
            Delta += max(0.0, h - mix)
            w = w * np.exp(-eta * (loss - lm))
            w = w / w.sum()
            w = (1 - alpha) * w + alpha / N
        return {n: float(v) for n, v in zip(names, w)}

    def _hedge(self, bid: int, e: dict, world: World, f: DayFeatures, day: str) -> list[dict]:
        g = e["g"]
        b = self.books[bid]
        panel = world.home.panel
        w = self.hedge_weights_now(world)
        self.hedge_weights = w
        self.meta["hedge"] = {str(k): round(v, 4) for k, v in sorted(w.items(), key=lambda kv: -kv[1])[:12]}
        slots = min(int(g["maxnew"]), int(g["maxpos"]) - b.open_count())
        if slots <= 0 or not w:
            return []
        rowmap = {int(i): k for k, i in enumerate(panel.items)}
        held = b.holding()
        cand: dict[int, list] = defaultdict(list)
        for x, wx in w.items():
            if x == "cash":
                continue
            for o in self.today.get(x, []):
                if not o.get("src") and int(o["item"]) in rowmap and int(o["item"]) not in held:
                    cand[int(o["item"])].append((wx, self.pop[x]["g"], o))
        if not cand:
            return []
        ranked = sorted(cand.items(), key=lambda kv: (-sum(v[0] for v in kv[1]), -float(f.listed_value()[rowmap[kv[0]]]), kv[0]))

        def wmed(vals: list[tuple[float, float]]) -> float:
            vals = sorted(vals, key=lambda x: x[1])
            tot = sum(v[0] for v in vals)
            acc = 0.0
            for wt, v in vals:
                acc += wt
                if acc >= tot / 2:
                    return float(v)
            return float(vals[-1][1])

        equity = self.eq[bid][-1][1] if self.eq.get(bid) else self.bankroll
        n0 = len(b.orders)
        for item, vs in ranked[:slots]:
            if sum(v[0] for v in vs) < 0.15:
                continue
            gg = dict(g, tp=wmed([(v[0], v[1]["tp"]) for v in vs]), sl=wmed([(v[0], v[1].get("sl") or 0) for v in vs]),
                      hold=int(wmed([(v[0], v[1]["hold"]) for v in vs])))
            prem = wmed([(v[0], v[1]["prem"]) for v in vs])
            b.place(item, float(f.typ[rowmap[item]]) * (1 + prem), equity * g["size"], day, gg)
        return b.orders[n0:]

    # ------------------------------------------------------------------ seasons
    def _new_season(self, world: World, t: int) -> None:
        cfg = self.cfg
        hx = world.home
        day = hx.panel.days[t]
        seed = int(self.meta["seed"])
        season = int(self.meta.get("season", 0)) + 1
        t0 = time.time()
        strat = self.ids("strategy")
        age = {b: self.age(b, day) for b in strat}
        rng = np.random.default_rng([seed, season])
        tc = cfg["trials"]
        K = int(tc["twins"])

        # ---- the forward test of last season's picks (before anything changes)
        forward = self._forward(world, day)

        # ---- trials: everyone and its twins, fresh gold, every house, the latest weeks and past periods
        cells = plan_cells(world, day, season, seed, days=int(tc["days"]), min_days=int(tc["min_days"]),
                           past=int(tc["past"]), horizon=int(cfg["history_days"]))
        hoard_all = next((b for b in self.ids("hoard") if self.pop[b]["g"].get("group") == "all"), None)
        entrants = [(b, self.pop[b]["g"]) for b in strat] + ([(hoard_all, self.pop[hoard_all]["g"])] if hoard_all else [])
        runs = run_cells(world, entrants, cells, seed=seed * 1000 + season, bankroll=self.bankroll, deposit=world.deposit,
                         reset_weekday=self.reset_weekday, twins=K)
        pairs = paired(runs, cells, K)
        ev, pl = evidence(cells, pairs)
        kinds = {b: "strategy" for b in strat}
        fams = {b: self.pop[b]["g"]["family"] for b in strat}
        log_bytes = write_log(self.root / "trials" / f"s{season:04d}.csv.gz", trial_rows(cells, pairs, kinds, fams)) if cells else 0
        t_trials = time.time() - t0

        # ---- judged: old enough, enough trades and exposure in its trials
        judged = [b for b in strat if age[b] >= int(cfg["min_age"]) and b in ev and ev[b]["trades"] >= int(cfg["min_trades"])
                  and ev[b]["exposure"] >= float(cfg["min_exposure"])]
        jset = set(judged)
        self.meta["judged_ever"] = int(self.meta.get("judged_ever", 0)) + sum(1 for b in judged if not self.pop[b].get("judged"))
        for b in strat:
            e = self.pop[b]
            for k in ("theta", "theta_sd", "pedge", "p", "watch", "front", "houses", "cons", "ev", "score", "above"):
                e.pop(k, None)
            if b in ev:
                v = ev[b]
                e["ev"] = {"est": round(v["est"], 6), "var": round(v["var"], 8), "t": round(v["t"], 3), "cells": v["cells"],
                           "n": v["n"], "trades": v["trades"], "exposure": round(v["exposure"], 4), "dd": round(v["dd"], 4),
                           "cons": round(v["cons"], 3), "i2": round(v["i2"], 3)}
                e["houses"] = {str(h): round(x, 4) for h, x in sorted(v["houses"].items())}
            if b in jset:
                e["judged"] = int(e.get("judged", 0)) + 1

        # ---- the score: empirical-Bayes theta by family, and the same for the placebo (the luck line)
        famof = {b: self.pop[b]["g"]["family"] for b in judged}
        post = S.eb_shrink({b: ev[b]["est"] for b in judged}, {b: ev[b]["var"] for b in judged}, famof)
        post_p = S.eb_shrink({b: pl[b]["est"] for b in judged if b in pl}, {b: pl[b]["var"] for b in judged if b in pl}, famof)
        for b, (mu, sd, w) in post.items():
            e = self.pop[b]
            e["theta"] = round(mu, 6)
            e["theta_sd"] = round(sd, 6)
            e["pedge"] = round(float(S.norm_cdf(mu / sd)) if sd > 0 else (1.0 if mu > 0 else 0.0), 4)
        theta = {b: post[b][0] for b in judged if b in post}
        # the luck line compares like with like: raw pooled scores against the raw scores of twins scored as if
        # they were challengers (shrinking pulls placebo scores to ~0 and real ones toward family means)
        raw = {b: ev[b]["est"] * SQRT_W for b in judged}
        raw_p = {b: pl[b]["est"] * SQRT_W for b in judged if b in pl}
        luck = E.luck_band(list(raw_p.values()))
        for b in judged:
            self.pop[b]["score"] = round(raw[b], 4)

        # ---- luck tests: calibrated p-values against the placebo, the watch list, the share with an edge
        tested = [b for b in judged if b in pl]
        pv = S.calibrated_pvalues([ev[b]["t"] for b in tested], [pl[b]["t"] for b in tested]) if tested else np.zeros(0)
        watch = S.bh(np.nan_to_num(pv, nan=1.0), float(cfg["fdr"])) if len(pv) else np.zeros(0, dtype=bool)
        for b, p_, w_ in zip(tested, pv, watch):
            if np.isfinite(p_):
                self.pop[b]["p"] = float(f"{p_:.3g}")
            self.pop[b]["watch"] = bool(w_)
        prng = np.random.default_rng([seed, season, 61])
        null_t = [pl[b]["t"] for b in tested]
        shares = S.bsw(pv, [ev[b]["t"] for b in tested], float(np.median(null_t)) if null_t else 0.0) if len(pv) >= 10 else None
        band = S.placebo_band(list(raw_p.values()), prng)
        # above the luck line: a raw score over the twins' 95th percentile AND a calibrated p-value under 5%
        pmap = {b: p_ for b, p_ in zip(tested, pv)}
        above = [b for b in judged if luck["p95"] is not None and raw[b] > luck["p95"] and pmap.get(b, 1.0) < 0.05]
        for b in judged:
            self.pop[b]["above"] = b in set(above)

        # ---- overfitting: does the best of the past stay good? (over days in the primary's latest weeks; over markets)
        prim = next((c for c in cells if c.house == world.primary and c.label == "recent"), None)
        pbo_d = pbo_m = None
        if prim is not None:
            cols = [b for b in tested if (prim.cid, b) in pairs]
            if len(cols) >= 10:
                M = np.vstack([pairs[(prim.cid, b)]["d"] for b in cols]).T
                pbo_d = S.pbo_cscv(M, S=4 if M.shape[0] < 56 else 8)
        if len(cells) >= 4 and len(tested) >= 10:
            P = np.zeros((len(cells), len(tested)))
            for i, c in enumerate(cells):
                for j, b in enumerate(tested):
                    v = pairs.get((c.cid, b))
                    if v is not None:
                        st = S.series_stats(v["d"])
                        P[i, j] = st["sr"] if st else 0.0
            pbo_m = S.pbo_cells(P, np.random.default_rng([seed, season, 31]))

        # ---- the champion: how much of its record survives counting every strategy tried
        champ_rec = self._champion(cells, pairs, theta, post_p, tested)

        # ---- select: crown per age layer, retire softly (NSGA-II within layers), protect the archive and candidates
        hired = {int(x["id"]) for x in cfg.get("promoted") or [] if x.get("id") is not None}
        glad_ids = {int(c) for c, v in ((self._glad or {}).get("cands") or {}).items() if v.get("status") == "testing"}
        entries = []
        for b in judged:
            e = self.pop[b]
            c = qd.cell_of(e["g"], ev[b]["trades"], ev[b]["held"], ev[b]["n"]) if age[b] >= 14 else None
            e["cell"] = c
            if c:
                entries.append({"id": b, "g": e["g"], "cell": c, "score": theta[b], "sa": e.get("sa")})
        self._archive = qd.update(self._archive, entries, season)
        protected = hired | qd.champions(self._archive) | glad_ids
        jrows = [{"id": b, "g": self.pop[b]["g"], "theta": theta[b], "pedge": self.pop[b]["pedge"], "age": age[b],
                  "cons": ev[b]["cons"], "dd": ev[b]["dd"], "sa": self.pop[b].get("sa")} for b in judged]
        idle = [{"id": b, "g": self.pop[b]["g"], "age": age[b]} for b in strat if b not in jset and age[b] >= int(cfg["min_age"])]
        fam_count = Counter(self.pop[b]["g"]["family"] for b in strat)
        elites, retired = E.select(jrows, idle, cfg, protected, fam_count)
        for j in elites:
            e = self.pop[j["id"]]
            if not e.get("elite_since"):
                e["elite_since"] = day
                e["elite_trades"] = int(self.books[j["id"]].stats["trades"])
                self.meta["crowned_ever"] = int(self.meta.get("crowned_ever", 0)) + 1
            e["crowned"] = int(e.get("crowned", 0)) + 1

        # ---- learn from the whole hall of record: rewards for the operators, TPE, EDA, the surrogate
        hist = self.read_retired(season - int(cfg["surrogate"]["history_seasons"]))
        rows = [{"g": self.pop[b]["g"], "theta": theta[b], "season": season, "days": age[b], "id": b} for b in judged]
        rows += [{"g": r["g"], "theta": float(r["theta"]), "season": int(r.get("theta_season", r.get("season_died", 0))),
                  "days": int(r.get("days", 0)), "id": r["id"]} for r in hist if r.get("theta") is not None]
        rows = H.season_adjusted(rows)
        hall = dict(self._hall or {})
        results = []
        by_layer: dict[int, list[int]] = defaultdict(list)
        for b in judged:
            by_layer[E.layer(age[b])].append(b)
        for L, bs in by_layer.items():
            vals = sorted(theta[b] for b in bs)
            for b in bs:
                e = self.pop[b]
                if age[b] >= 14 and not e.get("rewarded") and e.get("how") in H.OPS:
                    pct = (np.searchsorted(vals, theta[b], side="left") + 0.5) / len(vals)
                    results.append((e["how"], bool(pct > 0.5)))
                    e["rewarded"] = 1
        hall["ops"] = H.reward(hall.get("ops") or {}, results)
        hall["eda"] = H.eda_update(hall.get("eda") or {}, [j["g"] for j in elites])
        sur_info, proposals = self._surrogate(rows, judged, ev, theta, elites, season, seed, hist)
        ops = [o for o in H.OPS if o != "surrogate" or proposals]
        n_new = max(0, int(cfg["population"]) - (len(strat) - len(retired)))
        counts = H.allocate(hall["ops"], n_new, np.random.default_rng([seed, season, 5]), ops)
        self._hall = hall

        # ---- breed
        for j in retired:
            self._retire(self.pop[j["id"]], day, season)
        living = {G.key(self.pop[b]["g"]) for b in self.ids("strategy")}
        taboo = {G.key(r["g"]) for r in hist[-3000:]}
        elite_rows = [j for j in elites if j["id"] in self.pop]
        children = E.breed(n_new, elite_rows, rng, cfg, living | taboo, Counter(self.pop[b]["g"]["family"] for b in self.ids("strategy")),
                           counts, rows, hall["eda"], self._archive, proposals)
        born = [self._birth("strategy", c["g"], day, season, c["parents"], c["how"], c.get("sa"), c.get("pred"))
                for c in children]

        # ---- Gladiators: candidates replayed forward from their crowning with 19 twins; e-values and e-BH
        glad = self._gladiators(world, t, season, elites, theta)

        # ---- the stress lab (flags only)
        st_cfg = cfg["stress"]
        ranked = sorted(judged, key=lambda b: (-theta[b], b))
        cand = [b for b in ranked[: int(st_cfg["top"])] if b in self.pop]
        cand += [int(c) for c, v in (glad.get("cands") or {}).items() if v.get("status") in ("testing", "passed")
                 and int(c) in self.pop and int(c) not in cand]
        cand += [b for b in sorted(hired) if b in self.pop and b not in cand]
        st = stress_test(world, t, [(b, self.pop[b]["g"]) for b in cand], seed, season, self.bankroll, world.deposit,
                         paths=int(st_cfg["paths"]), days=int(st_cfg["days"]), reset_weekday=self.reset_weekday) if cand else {}
        n_frag = 0
        for b in self.ids("strategy"):
            self.pop[b].pop("stress", None)
        for b, s in st.items():
            if b in self.pop:
                s = dict(s, fragile=fragile(s, float(st_cfg["dd"]), float(st_cfg["ruin"])))
                n_frag += int(s["fragile"])
                self.pop[b]["stress"] = s

        # ---- the season's record
        fam_out = {}
        for b in judged:
            f = self.pop[b]["g"]["family"] if b in self.pop else famof[b]
            d = fam_out.setdefault(f, {"n": 0, "scores": [], "watch": 0, "cons": []})
            d["n"] += 1
            d["scores"].append(raw[b])
            d.setdefault("above", 0)
            d["above"] += int(b in set(above))
            d["watch"] += int(bool((self.pop.get(b) or {}).get("watch")))
            d["cons"].append(ev[b]["cons"])
        fam_out = {f: {"n": v["n"], "median": round(float(np.median(v["scores"])), 3), "best": round(float(max(v["scores"])), 3),
                       "beat": round(v.get("above", 0) / v["n"], 3),
                       "watch": v["watch"], "consistency": round(float(np.median(v["cons"])), 3)}
                   for f, v in sorted(fam_out.items())}
        houses_out = self._houses_record(world, cells, runs, pairs, strat, hoard_all)
        edges = np.linspace(-4, 4, 17)
        hist_c = np.histogram(np.clip(list(raw.values()), -3.999, 3.999), bins=edges)[0].tolist() if raw else []
        hist_p = np.histogram(np.clip(list(raw_p.values()), -3.999, 3.999), bins=edges)[0].tolist() if raw_p else []
        sa_all = [self.pop[b].get("sa", G.SA_DEFAULT) for b in self.ids("strategy")]
        sa_el = [j.get("sa") or G.SA_DEFAULT for j in elites]
        champ = ranked[0] if ranked else None
        self._seasons.append({
            "season": season, "day": day, "alive": len(self.ids("strategy")), "born": len(born), "retired": len(retired),
            "judged": len(judged), "idle": len(idle), "luck": luck, "families": fam_out,
            "champion": None if champ is None else {"id": champ, "name": f"{G.FAMILY_NAMES.get(famof[champ], famof[champ])} #{champ}",
                                                    "score": _r(theta[champ] * SQRT_W, 3), "g": (self.pop.get(champ) or {}).get("g")},
            "how": {h: sum(1 for c in children if c["how"] == h) for h in H.OPS + ("floor",)},
            "ops": {o: list(v) for o, v in (hall.get("ops") or {}).items()}, "counts": counts,
            "tests": {"tested": len(tested), "watch": int(np.sum(watch)) if len(watch) else 0, "fdr": float(cfg["fdr"]),
                      "above": len(above), "expected": round(0.05 * len(judged), 1), "band": band, "shares": shares},
            "forward": forward, "pbo": {"days": pbo_d, "markets": pbo_m}, "champion_test": champ_rec,
            "cells": [{"cid": c.cid, "house": c.house, "label": c.label, "start": c.start_day, "end": c.end_day, "days": c.days}
                      for c in cells],
            "houses": houses_out, "surrogate": sur_info, "hist": {"challengers": hist_c, "placebo": hist_p},
            "archive": {"cells": len(self._archive), "possible": qd.CELLS_POSSIBLE,
                        "members": sum(len(v) for v in self._archive.values())},
            "evolution": {"m_all": _r(np.median([x.get("m", 1.5) for x in sa_all]), 3) if sa_all else None,
                          "j_all": _r(np.median([x.get("j", 0.5) for x in sa_all]), 3) if sa_all else None,
                          "m_elite": _r(np.median([x.get("m", 1.5) for x in sa_el]), 3) if sa_el else None,
                          "j_elite": _r(np.median([x.get("j", 0.5) for x in sa_el]), 3) if sa_el else None},
            "stress": {"tested": len(st), "fragile": n_frag},
            "gladiators": {"testing": sum(1 for v in (glad.get("cands") or {}).values() if v.get("status") == "testing"),
                           "passed": sum(1 for v in (glad.get("cands") or {}).values() if v.get("status") == "passed"),
                           "new": glad.get("new", 0)},
            "cost": {"trial_books": len(runs), "log_bytes": log_bytes},
        })
        # timings vary from run to run: kept in meta, never in the replayable record
        self.meta["timing"] = {"season": season, "seconds": round(time.time() - t0, 1), "trials": round(t_trials, 1)}
        k_exp = int(cfg["hedge"]["experts"])
        alive_ranked = [b for b in ranked if b in self.pop]
        self._last_season = {"day": day, "season": season, "elites": [j["id"] for j in elites],
                             "council": alive_ranked[: max(1, int(round(float(cfg["council_top"]) * len(alive_ranked))))] if alive_ranked else [],
                             "experts": alive_ranked[:k_exp],
                             "ranked": [{"id": b, "theta": round(theta[b], 6), "g": (self.pop.get(b) or {}).get("g") or
                                         next((r["g"] for r in self._retired if r["id"] == b), None)} for b in ranked]}
        self.meta["season"] = season
        self.meta["season_day"] = day
        self.meta["houses"] = sorted(world.houses)
        self._pop_dirty = True
        self._state_dirty = True

    def _surrogate(self, rows, judged, ev, theta, elites, season, seed, hist) -> tuple[dict, list[dict]]:
        """The surrogate (a Bayesian linear regression over genome features, surrogate.py): its cross-validated rank
        correlation is reported as "does the hall of record know anything?"; it proposes explorers by expected
        improvement only once that correlation clears `min_cv`."""
        info: dict = {"n": len(rows)}
        Xs, ys, vs = [], [], []
        for b in judged:
            Xs.append(SU.features(self.pop[b]["g"]))
            ys.append(ev[b]["est"])
            vs.append(ev[b]["var"])
        for r in hist:
            if r.get("est") is not None and r.get("var"):
                Xs.append(SU.features(r["g"]))
                ys.append(float(r["est"]))
                vs.append(float(r["var"]))
        if len(ys) < 50:
            return info, []
        X, y, v = np.vstack(Xs), np.array(ys), np.array(vs)
        sur = SU.Surrogate().fit(X, y, v)
        if not sur.ready:
            return info, []
        cv = sur.cross_check(X, y, v, np.random.default_rng([seed, season, 77]))
        info.update({"n": len(ys), "alpha": sur.alpha, "noise": sur.s2, "cv_rank_corr": _r(cv, 3)})
        effects = sur.m.copy()
        names = sorted(SU.SPACE, key=lambda k: SU.SPACE[k])
        top = sorted(((names[i], float(effects[i])) for i in range(1, len(names))), key=lambda x: -abs(x[1]))[:10]
        info["effects"] = [{"gene": n, "effect": round(e, 4)} for n, e in top]
        if cv is None or cv < float(self.cfg["surrogate"]["min_cv"]):
            return info, []
        best = max((theta[b] for b in judged), default=0.0)
        taboo = {G.key(r["g"]) for r in hist[-3000:]}
        props = SU.propose(sur, np.random.default_rng([seed, season, 78]), 40, best, [j["g"] for j in elites], taboo)
        info["proposed"] = len(props)
        return info, [{"g": g, "pred": mu} for g, ei, mu, sd in props]

    def _forward(self, world: World, day: str) -> dict | None:
        """The prediction test: last season's ranking against the week that followed, replayed from flat books on
        every house with twins. IC = Spearman of last season's theta with the week's mean excess over twins, per house
        and pooled (Fisher z, random effects); the elites' excess over their twins (HAC t); the same for the
        placebo (a twin scored as if it were the challenger)."""
        prev = self._last_season or {}
        ranked = [r for r in prev.get("ranked") or [] if r.get("g")]
        if not prev.get("day") or len(ranked) < 10:
            return None
        cells = forward_cells(world, prev["day"], day)
        if not cells:
            return None
        K = int(self.cfg["trials"]["twins"])
        ents = [(int(r["id"]), r["g"]) for r in ranked]
        runs = run_cells(world, ents, cells, seed=int(self.meta["seed"]) * 1000 + 500 + int(prev.get("season", 0)),
                         bankroll=self.bankroll, deposit=world.deposit, reset_weekday=self.reset_weekday, twins=K)
        pairs = paired(runs, cells, K)
        th = {int(r["id"]): float(r["theta"]) for r in ranked}
        elites = set(int(x) for x in prev.get("elites") or [])
        per_house, zs, vz, zp, vzp = {}, [], [], [], []
        el_days, el_pl = [], []
        for c in cells:
            gs = [g for g in th if (c.cid, g) in pairs]
            if len(gs) < 10:
                continue
            fwd = [float(np.mean(pairs[(c.cid, g)]["d"])) for g in gs]
            fpl = [float(np.mean(pairs[(c.cid, g)]["p"])) for g in gs if pairs[(c.cid, g)]["p"] is not None]
            ic = E.spearman([th[g] for g in gs], fwd)
            icp = E.spearman([th[g] for g in gs if pairs[(c.cid, g)]["p"] is not None], fpl) if len(fpl) >= 10 else None
            per_house[str(c.house)] = {"ic": _r(ic, 3), "placebo": _r(icp, 3), "n": len(gs)}
            if ic is not None:
                zs.append(math.atanh(max(-0.999, min(0.999, ic))))
                vz.append(1 / max(len(gs) - 3, 1))
            if icp is not None:
                zp.append(math.atanh(max(-0.999, min(0.999, icp))))
                vzp.append(1 / max(len(gs) - 3, 1))
            eg = [g for g in gs if g in elites]
            if eg:
                el_days += list(np.mean(np.vstack([pairs[(c.cid, g)]["d"] for g in eg]), axis=0))
                pp = [pairs[(c.cid, g)]["p"] for g in eg if pairs[(c.cid, g)]["p"] is not None]
                if pp:
                    el_pl += list(np.mean(np.vstack(pp), axis=0))
        pool = S.dl_pool(zs, vz)
        poolp = S.dl_pool(zp, vzp)
        es = S.series_stats(el_days) if len(el_days) >= 3 else None
        ep = S.series_stats(el_pl) if len(el_pl) >= 3 else None
        return {"since": prev["day"], "season": prev.get("season"), "houses": per_house,
                "ic": _r(math.tanh(pool["mu"]), 4) if pool else None, "ic_z": _r(pool["mu"], 5) if pool else None,
                "ic_var": _r(pool["var"], 6) if pool else None, "i2": _r(pool["i2"], 3) if pool else None,
                "ic_placebo": _r(math.tanh(poolp["mu"]), 4) if poolp else None,
                "houses_pos": sum(1 for v in per_house.values() if (v["ic"] or 0) > 0), "houses_n": len(per_house),
                "elite_excess": _r(es["mean"], 6) if es else None, "elite_t": _r(es["t"], 3) if es else None,
                "elite_n": es["n"] if es else 0, "placebo_t": _r(ep["t"], 3) if ep else None,
                "elite_sum": _r(float(np.sum(el_days)), 6) if el_days else None, "elite_sq": _r(float(np.sum(np.square(el_days))), 8) if el_days else None}

    def _champion(self, cells, pairs, theta, post_p, tested) -> dict | None:
        """Is the champion more than the luckiest of everything tried? Deflated Sharpe ratio (centred on the
        placebo, at the effective number of strategies and at all ever judged), the Harvey-Liu haircut, and the
        minimum track record length (how many more days until we'd know)."""
        if not theta:
            return None
        champ = max(theta, key=lambda b: (theta[b], -b))
        d = np.concatenate([pairs[(c.cid, champ)]["d"] for c in cells if (c.cid, champ) in pairs]) if cells else np.zeros(0)
        if len(d) < 10:
            return None
        sd = float(np.std(d, ddof=1))
        sr = float(np.mean(d)) / sd if sd > 0 else 0.0
        z = (d - d.mean()) / (d.std() or 1)
        g3, g4 = float(np.mean(z ** 3)), float(np.mean(z ** 4))
        srs = []
        for b in tested:
            dd = [pairs[(c.cid, b)]["d"] for c in cells if (c.cid, b) in pairs]
            if dd:
                x = np.concatenate(dd)
                s = float(np.std(x, ddof=1))
                if s > 0:
                    srs.append(float(np.mean(x)) / s)
        V = float(np.var(srs, ddof=1)) if len(srs) >= 3 else 1 / len(d)
        c0 = float(np.median([v[0] for v in post_p.values()])) if post_p else 0.0
        prim = [c for c in cells if c.label == "recent"][:1]
        n_eff = None
        if prim:
            top = sorted(theta, key=lambda b: -theta[b])[:100]
            cols = [pairs[(prim[0].cid, b)]["d"] for b in top if (prim[0].cid, b) in pairs]
            if len(cols) >= 2:
                n_eff = S.effective_trials(np.vstack(cols).T)
        n_all = int(self.meta.get("judged_ever", 0)) + len(theta)
        out = {"id": champ, "sr": round(sr, 4), "days": len(d)}
        for label, n in (("neff", n_eff or len(theta)), ("all", n_all)):
            sr0 = c0 + S.expected_max_sr(V, max(1.0, float(n)))
            out[f"dsr_{label}"] = _r(S.deflated_sharpe(d, sr0), 3)
            out[f"n_{label}"] = round(float(n), 1)
        t_adj, hc = S.haircut(sr * math.sqrt(len(d)), n_all)
        out.update({"t": round(sr * math.sqrt(len(d)), 3), "t_haircut": round(t_adj, 3), "haircut": round(hc, 3),
                    "min_trl": _r(S.min_trl(sr, g3, g4), 1)})
        return out

    def _houses_record(self, world: World, cells, runs, pairs, strat, hoard_all) -> dict:
        """Per house, from its latest-weeks cell: the challengers against their twins, and the hoard."""
        out = {}
        for c in cells:
            if c.label != "recent":
                continue
            hx = world.houses[c.house]
            srs, pls = [], []
            for b in strat:
                v = pairs.get((c.cid, b))
                if v is None:
                    continue
                st = S.series_stats(v["d"])
                sp = S.series_stats(v["p"]) if v["p"] is not None else None
                if st:
                    srs.append(st["t"])
                if sp:
                    pls.append(sp["t"])
            band = E.luck_band(pls)
            hr = runs.get((c.cid, hoard_all, 0)) if hoard_all is not None else None
            out[str(c.house)] = {"name": hx.name, "cut": hx.cut, "start": c.start_day, "end": c.end_day, "days": c.days,
                                 "items": int(len(hx.panel.items)), "traded": len(srs),
                                 "placebo_p95": band["p95"], "median": _r(np.median(srs), 3) if srs else None,
                                 "above": _r(sum(1 for x in srs if band["p95"] is not None and x > band["p95"]) / len(srs), 3) if srs else None,
                                 "hoard": _r(hr.summary()["ret"], 4) if hr is not None else None}
        return out

    def _gladiators(self, world: World, t: int, season: int, elites: list[dict], theta: dict) -> dict:
        """Anytime-valid Gladiator tests (docs/LAB.md, "Gladiators"). Each season the top `per_season` new elites by
        theta (an in-sample pick that saw nothing after its crowning) become candidates. Each candidate is replayed
        from flat books from its crowning day, on every house, with 19 twins; each day it scores u = 2 x (share of
        twins it beat) - 1, averaged over houses; a bettor stakes against "no edge" with a stake chosen from past
        days only (stats.betting_e). Its wealth is an e-value valid however often anyone looks; e-BH across the
        season's list decides who passes. A candidate tested for `expire_days` without passing expires; retired
        candidates keep being tested (no survivorship)."""
        p = self.cfg["promote"]
        hx = world.home
        day = hx.panel.days[t]
        st = dict(self._glad or {})
        cands = {str(k): dict(v) for k, v in (st.get("cands") or {}).items()}
        # every id ever listed: a strategy is tested once (listing it again after it expired would test one idea twice)
        tested = {int(x) for x in st.get("tested") or []} | {int(v["id"]) for v in cands.values()}
        # the level this season's list is tested at: a yearly budget for false hires spent a season at a time, with
        # LOND's reward for passes (Javanmard & Montanari 2018; e-LOND, Xu & Ramdas 2024). With no edge anywhere the
        # chance of any false Gladiator in a year stays under year_alpha, however many seasons run
        year_alpha = float(p.get("year_alpha", DEFAULTS["promote"]["year_alpha"]))
        passed_year = sum(1 for v in cands.values() if v.get("status") == "passed" and v.get("passed")
                          and days_between(v["passed"], day) < 365)
        level = min(float(p["alpha"]), year_alpha * int(self.cfg["season_days"]) / 365.0 * (1 + passed_year))
        new = 0
        fresh = [j for j in sorted(elites, key=lambda j: (-j["theta"], j["id"]))
                 if str(j["id"]) not in cands and int(j["id"]) not in tested]
        for j in fresh[: int(p["per_season"])]:
            cands[str(j["id"])] = {"id": j["id"], "g": j["g"], "since": day, "season": season, "theta": round(j["theta"], 6),
                                   "status": "testing", "e": 1.0, "level": round(level, 8)}
            tested.add(int(j["id"]))
            new += 1
        testing = {k: v for k, v in cands.items() if v["status"] in ("testing", "passed") and v["since"] < day}
        K = int(p["twins"])
        seed = int(self.meta["seed"])
        for since in sorted({v["since"] for v in testing.values()}):
            group = {k: v for k, v in testing.items() if v["since"] == since}
            cells = []
            for h in sorted(world.houses):
                hxx = world.houses[h]
                a, b = hxx.panel.day_index(since), hxx.panel.day_index(day)
                if a is None or b is None or b - a < 2 or hxx.epoch_of(a) != "api":
                    continue
                cells.append(Cell(len(cells), h, "api", a, b, "ghost", since, day))
            if not cells:
                continue
            ents = [(int(v["id"]), v["g"]) for v in group.values()]
            runs = run_cells(world, ents, cells, seed=seed * 1000 + 700 + int(next(iter(group.values()))["season"]),
                             bankroll=self.bankroll, deposit=world.deposit, reset_weekday=self.reset_weekday, twins=K)
            for k, v in group.items():
                gid = int(v["id"])
                us: dict[int, list[float]] = defaultdict(list)
                trades, pos_houses, houses = 0, 0, 0
                for c in cells:
                    r0 = runs.get((c.cid, gid, 0))
                    tws = [runs.get((c.cid, gid, j)) for j in range(1, K + 1)]
                    if r0 is None or any(x is None for x in tws):
                        continue
                    trades += int(r0.stats.get("trades", 0))
                    xs = np.vstack([x.x for x in tws])
                    beat = (xs < r0.x[None, :]).mean(axis=0) + 0.5 * (xs == r0.x[None, :]).mean(axis=0)
                    for i, u in enumerate(2 * beat - 1):
                        us[i].append(float(u))
                    houses += 1
                    pos_houses += int(float(np.sum(r0.x - xs.mean(axis=0))) > 0)
                ubar = [round(float(np.mean(us[i])), 6) for i in sorted(us)]
                # the bettor's record is written once: days already scored keep the score they had when they were
                # new (a later replay can differ when the item data, vendor prices, the calendar or the logged
                # forecasts were revised since), and only the days after them are added. Ville's bound is for one
                # path watched as it grows, never for a path recomputed at every look
                kept = [float(x) for x in v.get("u") or []]
                ubar = kept + ubar[len(kept):] if len(ubar) > len(kept) else kept
                W = S.betting_e(ubar)
                v.update({"e": round(W[-1], 4) if W else 1.0, "e_max": round(max(W), 4) if W else 1.0, "days": len(ubar),
                          "trades": trades, "houses": houses, "pos_houses": pos_houses, "checked": day, "u": ubar})
        # e-BH per season list, then the other requirements
        lists: dict[int, list[str]] = defaultdict(list)
        for k, v in cands.items():
            lists[int(v["season"])].append(k)
        for sn, ks in lists.items():
            es = [float(cands[k].get("e", 1.0)) for k in ks]
            # the list's level, set when it was drawn (lists drawn before the yearly budget: the season's alpha)
            lv = min(float(cands[k].get("level") or p["alpha"]) for k in ks)
            ok = S.ebh(es, lv)
            n_rej = int(np.sum(ok))
            # the bar e-BH set this week: K / (level k*) for k* passes in a list of K
            bar = len(ks) / (lv * n_rej) if n_rej else None
            for k, rej in zip(ks, ok):
                v = cands[k]
                if v["status"] != "testing":
                    continue
                enough = (v.get("days", 0) >= int(p["min_days"]) and v.get("trades", 0) >= int(p["min_trades"])
                          and v.get("houses", 0) > 0 and v.get("pos_houses", 0) * 2 > v.get("houses", 0))
                v["ebh"] = bool(rej)
                if rej and enough:
                    v["status"] = "passed"
                    v["passed"] = day
                    v["bar"] = round(bar, 3)
                elif days_between(v["since"], day) > int(p["expire_days"]):
                    v["status"] = "expired"
        for k, v in cands.items():
            v["alive"] = int(v["id"]) in self.pop
        # keep the record compact: expired ones older than 10 weeks drop out
        cands = {k: v for k, v in cands.items()
                 if not (v["status"] == "expired" and days_between(v["since"], day) > int(p["expire_days"]) + 28)}
        out = {"day": day, "season": season, "cands": cands, "new": new, "alpha": float(p["alpha"]), "twins": K,
               "year_alpha": year_alpha, "level": round(level, 8), "tested": sorted(tested)}
        self._glad = out
        return out

    def _retire(self, e: dict, day: str, season: int) -> None:
        bid = e["id"]
        b = self.books.pop(bid)
        series = self._series(bid)
        s = b.stats
        ev = e.get("ev") or {}
        self._retired.append({"id": bid, "kind": e["kind"], "g": e["g"], "born": e["born"], "died": day,
                              "season_born": e.get("season", 0), "season_died": season, "days": days_between(e["born"], day),
                              "ret": round(E.total_return(series), 4), "trades": s["trades"], "wins": s["wins"],
                              "net": round(s["net"], 1), "parents": e.get("parents", []), "how": e.get("how", ""),
                              "elite_since": e.get("elite_since"), "theta": e.get("theta"), "theta_season": season,
                              "est": ev.get("est"), "var": ev.get("var"), "cell": e.get("cell"), "sa": e.get("sa"),
                              "pred": e.get("pred")})
        self.pop.pop(bid)
        self.eq.pop(bid, None)
        self._pop_dirty = True

    def _day_row(self, day: str, trades: list) -> dict:
        def rel(b):
            return self.eq[b][-1][1] / self.bankroll - 1 if self.eq.get(b) else None

        mur = [rel(b) for b in self.ids("murloc")]
        mur = [x for x in mur if x is not None]
        hoard = next((rel(b) for b in self.ids("hoard") if self.pop[b]["g"].get("group") == "all"), None)
        princes = {self.pop[b]["g"].get("v", "h"): rel(b) for b in self.ids("council")}
        strat = self.ids("strategy")
        scored = [b for b in strat if self.pop[b].get("theta") is not None]
        champ = max(scored, key=lambda b: (self.pop[b]["theta"], -b), default=None)
        ex = [self.eq[b][-1][2] / 1000 for b in strat if self.eq.get(b)]

        def r4(x):
            return "" if x is None else round(float(x), 4)

        return {"day": day, "alive": len(strat), "trades": len(trades),
                "wins": sum(1 for t in trades if t["net"] > 0), "open": sum(len(b.positions) for b in self.books.values()),
                "m05": r4(np.percentile(mur, 5)) if mur else "", "m50": r4(np.percentile(mur, 50)) if mur else "",
                "m95": r4(np.percentile(mur, 95)) if mur else "", "hoard": r4(hoard), "tp2": r4(princes.get(2)),
                "tp3": r4(princes.get(3)), "tp5": r4(princes.get(5)), "th": r4(princes.get("h")), "champ": champ or "",
                "champ_score": r4(self.score_of(champ)) if champ else "", "exposure": r4(np.mean(ex)) if ex else ""}


# ====================================================================== building the world from the data
def tags_for(items, universe, meta) -> dict[int, set[str]]:
    if universe is None:
        return {}
    return {int(i): universe.tags_for(int(i), meta) for i in items}


def start_index(panel: Panel, min_items: int, min_api_days: int = 1) -> int | None:
    """The first day with `min_api_days` API days so far and `min_items` tradable items."""
    ff = ffill(panel.typ)
    n_api = 0
    for t in range(panel.n_days):
        n_api += int(panel.source[t] == "api")
        if n_api < min_api_days:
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


def _house_list(cfg: dict, settings, primary: int) -> list[int]:
    hs = cfg.get("houses")
    if not hs and settings is not None:
        hs = settings.all_houses
    hs = [int(h) for h in (hs or [primary])]
    return [primary] + [h for h in hs if h != primary]


def build_world(store, cfg: dict, primary_daily: pd.DataFrame, meta: dict, universe=None, calendar=None, priors=None,
                today: str | None = None, vendor_ids: set[int] | None = None, settings=None,
                must_include: set[int] | None = None, other_daily: dict | None = None) -> World | None:
    """Every house with enough API data: the primary from `primary_daily` (its API rollups; its Auctionator scans
    become world.scan), the others from their daily rollups (or `other_daily`, for tests). Days on or after `today`
    are left out."""
    from ..metadata import load_recipes

    primary = int(settings.primary_house) if settings is not None else int(cfg.get("primary", 114))
    horizon = int(cfg["history_days"]) + 35
    first = (date.fromisoformat(today) - timedelta(days=horizon)).isoformat() if today else None
    try:
        recipes = load_recipes(store)
    except Exception:  # pragma: no cover - a broken recipes file must not stop the arena
        recipes = []
    vendor_cost = {int(k): float(v) for k, v in (store.read_json("static/vendor_prices.json", {}) or {}).items()}
    changes = store.read_jsonl("static/vendor_changes.jsonl")

    def cut_of(h):
        if settings is not None:
            return float(settings.cut_for_house(h))
        return 0.15 if h in NEUTRAL else 0.05

    def prep(d):
        if d is None or d.empty:
            return d
        days = pd.to_datetime(d["day"]).dt.strftime("%Y-%m-%d")
        keep = pd.Series(True, index=d.index)
        if today:
            keep &= days < today
        if first:
            keep &= days >= first
        return d[keep]

    houses, scan = {}, None
    hlist = _house_list(cfg, settings, primary)
    if other_daily is not None and not cfg.get("houses") and settings is None:
        hlist = [primary] + sorted(int(h) for h in other_daily if int(h) != primary)
    for h in hlist:
        if h == primary:
            d = prep(primary_daily)
        elif other_daily is not None:
            d = prep(other_daily.get(h))
        else:
            months = int(math.ceil(horizon / 30)) + 1
            d = prep(store.load_daily(h, months=months))
        if d is None or d.empty:
            continue
        sample = d["item"].astype(int).unique()
        full = build_panel(d, meta, tags_for(sample, universe, meta), calendar, priors, vendor_ids,
                           must_include=(must_include if h == primary else None), vendor_changes=changes)
        if not full.days:
            continue
        api = by_source(full, "api")
        if h == primary:
            sp = by_source(full, "scan")
            if sp is not None:
                scan = make_house(h, sp, cut_of(h), meta, recipes, vendor_cost)
        if api is None:
            continue
        n_data = sum(1 for s in api.source if s != "none")
        if h != primary and n_data < int(cfg["min_house_days"]):
            continue
        houses[h] = make_house(h, api, cut_of(h), meta, recipes, vendor_cost)
    if primary not in houses:
        return None
    w = make_world(primary, houses, scan=scan, deposit=deposit_rate(settings))
    w.fc = forecast_matrix(load_forecasts(store), houses[primary].panel)
    return w


def deposit_rate(settings=None) -> float:
    """The share of the vendor price an unsold day costs: settings game.fees.deposit_fraction_24h (the owner's
    setting, the game rule 0.60 since Nov 28), else plan.DEPOSIT_RATE[24]. Blackwater pays five times it."""
    v = settings.get("game.fees.deposit_fraction_24h", None) if settings is not None else None
    try:
        v = float(v)
    except (TypeError, ValueError):
        return DEPOSIT
    return v if 0.0 <= v <= 1.0 else DEPOSIT


def run(store, cfg: dict, daily: pd.DataFrame, meta: dict, universe=None, calendar=None, priors=None,
        today: str | None = None, vendor_ids: set[int] | None = None, max_steps: int = 400, settings=None,
        other_daily: dict | None = None) -> Arena | None:
    """Step the arena through every completed market day it hasn't seen (days before `today`). Returns the arena
    (loaded, stepped and saved), or None when it's disabled or there isn't enough data to open yet."""
    if not cfg.get("enabled", True):
        return None
    arena = Arena(store, cfg)
    arena.load()            # a version 1 arena is moved to arena/v1/ here
    if daily is None or daily.empty:
        return arena if arena.exists else None
    days = pd.to_datetime(daily["day"]).dt.strftime("%Y-%m-%d")
    done = daily[days < today] if today else daily
    if done.empty:
        return arena if arena.exists else None
    newest = str(pd.to_datetime(done["day"]).max().date())
    if arena.exists and arena.meta.get("last_day") and arena.meta["last_day"] >= newest:
        return arena
    world = build_world(store, cfg, done, meta, universe, calendar, priors, today, vendor_ids, settings,
                        must_include=arena.held_items(), other_daily=other_daily)
    if world is None:
        return arena if arena.exists else None
    return advance(arena, world, live_from=today or world.home.panel.days[-1], max_steps=max_steps)


def advance(arena: Arena, world: World, live_from: str | None = None, max_steps: int = 400) -> Arena | None:
    """Open the arena if needed (on Blizzard API prices only, once `min_api_days` exist), then step it through the
    primary panel's days it hasn't seen, and save."""
    hx = world.home
    panel = hx.panel
    if not arena.exists:
        t0 = start_index(panel, int(arena.cfg["start_min_items"]), int(arena.cfg["min_api_days"]))
        if t0 is None:
            return None
        arena.create(panel.days[t0], live_from=live_from or panel.days[-1], cut=hx.cut, houses=sorted(world.houses))
        first = t0
    else:
        libs = lib_versions()
        if arena.meta.get("libs") and arena.meta["libs"] != libs:
            changed = arena.meta.setdefault("libs_changed", [])
            if not changed or changed[-1].get("to") != libs:
                changed.append({"day": arena.meta.get("last_day"), "from": arena.meta["libs"], "to": libs})
            arena.meta["libs"] = libs
        nxt = add_days(arena.meta["last_day"], 1)
        first = next((k for k, d in enumerate(panel.days) if d >= nxt), None)
        if first is None:
            return arena
    t_start = time.time()
    for t in range(first, min(panel.n_days, first + max_steps)):
        arena.step(world, t)
        if time.time() - t_start > float(arena.cfg.get("max_seconds", 900)):
            break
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
        month = f.stem
        for r in csv.DictReader(f.open(encoding="utf-8")):
            r["sell"] = f"{month}-{int(r['d']):02d}"
            rows.append(r)
    return rows


def gladiators(arena: Arena) -> list[dict]:
    """Candidates that passed: a scout report proposes hiring them (the owner decides). The fields find_lab_promotions
    reads (fit_since, bar, days, trades, since, ret_since) are filled from the candidate's forward replay: ln of its
    e-value and ln of the e-BH bar it cleared (K / (level k*) for k* passes in its list of K, at the level the list
    was drawn with: about 2,600 for one pass of five under the yearly budget, 50 for lists drawn before it; 1/alpha
    only for passes recorded before the bar was kept)."""
    out = []
    for k, v in sorted(((arena._glad or {}).get("cands") or {}).items(), key=lambda kv: -float(kv[1].get("e", 1))):
        if v.get("status") != "passed":
            continue
        g = v["g"]
        out.append({"id": int(v["id"]), "name": f"{G.FAMILY_NAMES.get(g['family'], g['family'])} #{v['id']}",
                    "family": g["family"], "desc": G.describe(g), "g": g, "since": v["since"], "days": v.get("days", 0),
                    "trades": v.get("trades", 0), "e": v.get("e"), "fit_since": _r(math.log(max(float(v.get("e", 1)), 1e-9)), 3),
                    "bar": _r(math.log(float(v.get("bar") or 1 / float((arena._glad or {}).get("alpha", 0.1)))), 3),
                    "ret_since": None,
                    "houses": v.get("houses"), "pos_houses": v.get("pos_houses"), "alive": v.get("alive"),
                    "passed": v.get("passed")})
    return out


def contenders(arena: Arena) -> list[dict]:
    out = []
    for k, v in sorted(((arena._glad or {}).get("cands") or {}).items(), key=lambda kv: -float(kv[1].get("e", 1))):
        if v.get("status") != "testing":
            continue
        g = v["g"]
        out.append({"id": int(v["id"]), "name": f"{G.FAMILY_NAMES.get(g['family'], g['family'])} #{v['id']}",
                    "family": g["family"], "desc": G.describe(g), "since": v["since"], "days": v.get("days", 0),
                    "trades": v.get("trades", 0), "e": v.get("e"), "e_max": v.get("e_max"), "houses": v.get("houses"),
                    "pos_houses": v.get("pos_houses"), "alive": v.get("alive"), "theta": v.get("theta")})
    return out


def hired_records(arena: Arena) -> list[dict]:
    """Each hired Gladiator's live record since you hired it, against the live murlocs' median over the same days."""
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
        cand = ((arena._glad or {}).get("cands") or {}).get(str(bid)) or {}
        rec["e"] = cand.get("e")
        if k >= 3:
            vals = [E.fitness(arena._series(b)[-(k + 1):], k) for b in arena.ids("murloc")]
            rec["fit_since"] = round(E.fitness(series, k), 3)
            rec["bar"] = round(float(np.median(vals)), 3) if vals else None
            rec["ret_since"] = round(series[-1] / series[0] - 1, 4) if series[0] else None
            if k >= 21 and rec["bar"] is not None and rec["fit_since"] < rec["bar"]:
                rec["status"] = "release"
        out.append(rec)
    return out


def _scoreboard(seasons: list[dict]) -> dict:
    """The weekly report, "can it see the future yet?" (docs/LAB.md): the same eight numbers every season, each with
    its luck band, and a verdict by fixed rules."""
    rows = []
    zs, vz, el_sum, el_sq, el_n = [], [], 0.0, 0.0, 0
    houses_seen = set()
    for s in seasons:
        f = s.get("forward") or {}
        t = s.get("tests") or {}
        pb = s.get("pbo") or {}
        ch = s.get("champion_test") or {}
        if f.get("ic_z") is not None and f.get("ic_var"):
            zs.append(float(f["ic_z"]))
            vz.append(float(f["ic_var"]))
            houses_seen |= {h for h, v in (f.get("houses") or {}).items() if v.get("ic") is not None}
        if f.get("elite_sum") is not None:
            el_sum += float(f["elite_sum"])
            el_sq += float(f["elite_sq"] or 0)
            el_n += int(f.get("elite_n") or 0)
        sh = t.get("shares") or {}
        rows.append({"season": s.get("season"), "day": s.get("day"), "ic": f.get("ic"), "ic_placebo": f.get("ic_placebo"),
                     "houses_pos": f.get("houses_pos"), "houses_n": f.get("houses_n"), "elite_t": f.get("elite_t"),
                     "placebo_t": f.get("placebo_t"), "plus": sh.get("plus"), "minus": sh.get("minus"),
                     "above": t.get("above"), "judged": s.get("judged"), "band": t.get("band"), "watch": t.get("watch"),
                     "pbo_days": (pb.get("days") or {}).get("pbo"), "pbo_markets": (pb.get("markets") or {}).get("pbo"),
                     "dsr": ch.get("dsr_neff"), "dsr_all": ch.get("dsr_all"), "min_trl": ch.get("min_trl"),
                     "haircut": ch.get("haircut"), "gladiators": (s.get("gladiators") or {}).get("passed"),
                     "cells": len(s.get("cells") or []), "houses": len(s.get("houses") or {})})
    pool = S.dl_pool(zs, vz) if zs else None
    ic = math.tanh(pool["mu"]) if pool else None
    ic_t = pool["mu"] / math.sqrt(pool["var"]) if pool and pool["var"] > 0 else None
    el_mean = el_sum / el_n if el_n else None
    el_var = (el_sq / el_n - el_mean ** 2) if el_n else None
    el_t = el_mean / math.sqrt(el_var / el_n) if el_n and el_var and el_var > 0 else None
    latest = rows[-1] if rows else {}
    n_seasons = len(zs)
    yes1 = bool(ic is not None and ic >= 0.03 and (ic_t or 0) >= 2 and n_seasons >= 6 and len(houses_seen) >= 4)
    yes2 = bool(el_t is not None and el_t >= 2)
    pbo_ok = latest.get("pbo_days") is not None and latest["pbo_days"] <= 0.3
    band = latest.get("band") or {}
    pi_ok = latest.get("plus") is not None and band.get("p95") is not None and latest["plus"] > band["p95"]
    if yes1 and yes2 and pbo_ok and pi_ok:
        verdict, word = "yes", "Yes, a little: last season's picks keep beating their twins, on most houses."
    elif yes1 or yes2:
        verdict, word = "some", "Some signs, not proof yet: " + ("its rankings predict the next week" if yes1 else "its elites beat their twins") + "."
    else:
        verdict, word = "no", "Not yet. The honest default: an answer takes about 6-8 seasons of evidence."
    return {"rows": rows[::-1], "seasons": n_seasons, "ic": _r(ic, 4), "ic_t": _r(ic_t, 2),
            "i2": _r(pool["i2"], 3) if pool else None, "houses": len(houses_seen), "elite_t": _r(el_t, 2),
            "elite_days": el_n, "verdict": verdict, "words": word,
            "rule": "Yes needs: pooled IC at least 0.03 with t at least 2 over 6+ seasons and 4+ houses; elites beating their "
                    "twins with t at least 2; PBO at most 0.3; the share with an edge above its placebo band."}


def summary(arena: Arena | None, meta: dict, now: datetime | None = None, findings: dict | None = None,
            api_days: int | None = None, today: str | None = None) -> dict:
    """lab.json for the dashboard (also read by Discord and the addon). `findings`: challenger id -> the id of a
    pending scout report finding that proposes hiring it (so the addon and Discord can offer Hire / Pass).
    `api_days`: completed market days of Blizzard API prices so far (for the opening date while it waits), and
    `today` the current market day they were counted before (the opening day is counted from it: a run before the
    day boundary still belongs to yesterday's market day)."""
    if arena is None or not arena.exists:
        need = int(DEFAULTS["min_api_days"])
        why = "The arena opens once a week of Blizzard API prices exists (the scan warm-up measured scan noise)."
        if api_days is not None and now is not None:
            left = max(1, need - int(api_days))
            base = datetime.fromisoformat(today) if today else now
            when = (base + timedelta(days=left)).strftime("%b %d").replace(" 0", " ")
            why = (f"The arena opens after {need} full days of Blizzard API prices: {int(api_days)} so far, so about "
                   f"{when}. (Its warm-up on your Auctionator scans mostly measured scan noise.)")
        return {"status": "waiting", "version": VERSION, "why": why}
    names = {int(i): (m or {}).get("name") or f"item {i}" for i, m in (meta or {}).items()}
    fit = arena.fitness_all()
    strat = arena.ids("strategy")
    mur = arena.ids("murloc")
    act = arena.active()
    pooled = any(arena.pop[b].get("score") is not None for b in strat)
    seasons_all = arena.store.read_jsonl(f"{ROOT}/seasons.jsonl")
    latest = seasons_all[-1] if seasons_all else {}
    luck_live = E.luck_band([fit[b] for b in mur if b in act])
    luck = latest.get("luck") if pooled and latest.get("luck") else luck_live
    score = {b: (arena.pop[b].get("score") if pooled else fit[b]) for b in strat}
    judged = [b for b in strat if score[b] is not None and (pooled or b in act) and arena.age(b) >= int(arena.cfg["min_age"])]

    def card(bid: int) -> dict:
        e = arena.pop[bid]
        s = arena.books[bid].stats
        series = arena._series(bid)
        sc = score.get(bid) if bid in score else fit[bid]
        ev = e.get("ev") or {}
        return {"id": bid, "name": name_of(e), "kind": e["kind"], "family": e["g"]["family"],
                "group": e["g"].get("group", "all"), "desc": G.describe(e["g"]),
                "fit": _r(sc, 3), "fitness": _r(sc, 3), "live_fit": round(fit[bid], 3), "basis": "twins" if pooled else "live",
                "theta": e.get("theta"), "pedge": e.get("pedge"), "layer": E.layer(arena.age(bid)),
                "ret": round(E.total_return(series), 4), "dd": round(E.max_drawdown(series), 4), "days": arena.age(bid),
                "trades": s["trades"], "win": round(s["wins"] / s["trades"], 3) if s["trades"] else None,
                "avg": round(s["net"] / s["cost"], 4) if s["cost"] else None, "open": len(arena.books[bid].positions),
                "beats": bool(e.get("above")) if pooled else bool(luck.get("p95") is not None and sc is not None and sc > luck["p95"]),
                "expected": _r(arena.score_of(bid), 3),
                "p": e.get("p"), "watch": e.get("watch"), "consistency": ev.get("cons"), "trial_trades": ev.get("trades"),
                "exposure": ev.get("exposure"), "houses": e.get("houses"), "stress": e.get("stress"), "how": e.get("how", ""),
                "parents": e.get("parents", []), "crowned": int(e.get("crowned", 0)), "elite_since": e.get("elite_since"),
                "born": e["born"], "sa": e.get("sa")}

    order_key = (lambda b: (-(arena.pop[b].get("theta") if arena.pop[b].get("theta") is not None else -1e9), b)) if pooled else \
        (lambda b: (-(score[b] if score[b] is not None else -1e9), b))
    ranked = sorted(judged, key=order_key)
    # the leaderboard: at least 5 trades in its trials, and clones (the same genome) folded into one row
    leaders, seen_g = [], {}
    for b in ranked:
        e = arena.pop[b]
        if int((e.get("ev") or {}).get("trades", arena.books[b].stats["trades"])) < 5:
            continue
        # a clone: the same plain-words strategy with the same record (genes that make no difference to it)
        k = (G.describe(e["g"]), _r(score[b], 3), int((e.get("ev") or {}).get("trades", 0)))
        if k in seen_g:
            seen_g[k]["clones"] = seen_g[k].get("clones", 0) + 1
            continue
        c = card(b)
        seen_g[k] = c
        leaders.append(c)
        if len(leaders) >= 25:
            break
    fams = []
    jset = set(judged)
    for fam in G.STRATEGY_FAMILIES:
        ids = [b for b in strat if arena.pop[b]["g"]["family"] == fam]
        jd = [b for b in ids if b in jset]
        fs = [score[b] for b in jd]
        tr = sum(arena.books[b].stats["trades"] for b in ids)
        cost = sum(arena.books[b].stats["cost"] for b in ids)
        net = sum(arena.books[b].stats["net"] for b in ids)
        cons = [arena.pop[b]["ev"]["cons"] for b in jd if arena.pop[b].get("ev")]
        fams.append({"family": fam, "name": G.FAMILY_NAMES[fam], "idea": G.FAMILY_IDEAS[fam], "n": len(ids),
                     "judged": len(jd), "idle": len(ids) - len(jd),
                     "median": round(float(np.median(fs)), 3) if fs else None, "best": round(float(max(fs)), 3) if fs else None,
                     "beat": round(sum(1 for b in jd if arena.pop[b].get("above")) / len(jd), 3) if jd and pooled else None,
                     "watch": sum(1 for b in jd if arena.pop[b].get("watch")),
                     "consistency": round(float(np.median(cons)), 3) if cons else None,
                     "trades": tr, "avg": round(net / cost, 4) if cost else None})
    fams.sort(key=lambda x: (x["median"] is None, -(x["median"] or 0)))
    groups = []
    for grp in sorted({arena.pop[b]["g"].get("group", "all") for b in judged}):
        fs = [score[b] for b in judged if arena.pop[b]["g"].get("group", "all") == grp]
        if fs:
            groups.append({"group": grp, "words": G.GROUP_WORDS.get(grp, grp), "n": len(fs), "median": round(float(np.median(fs)), 3)})
    edges = np.linspace(-4, 4, 17)

    def hist(vals):
        v = np.clip(np.asarray([x for x in vals if x is not None], dtype=float), -3.999, 3.999)
        return np.histogram(v, bins=edges)[0].tolist() if len(v) else [0] * (len(edges) - 1)

    days = _read_days(arena)
    lf = arena.meta.get("live_from") or "9999"
    curves = {"day": [d["day"] for d in days], "mode": ["live" if d["day"] >= lf else "replay" for d in days],
              **{k: [_r(d.get(k)) for d in days] for k in ("m05", "m50", "m95", "hoard", "tp2", "tp3", "tp5", "th", "exposure")}}
    champ = ranked[0] if ranked else None
    champ_curve = None
    if champ:
        ser = arena.eq.get(champ, [])
        champ_curve = {"day": [d for d, _, _ in ser], "ret": [round(v / arena.bankroll - 1, 4) for _, v, _ in ser]}
    seasons = [dict(s) for s in seasons_all[-12:]]
    for s in seasons:
        if s.get("champion"):
            s["champion"] = {k: v for k, v in s["champion"].items() if k != "g"}
    picks = []
    top = set(ranked[:10])
    for bid, orders in sorted(arena.today.items()):
        e = arena.pop.get(bid)
        if not e or not (bid in top or e["kind"] == "council"):
            continue
        for o in orders:
            picks.append({"by": name_of(e), "by_id": bid, "kind": e["kind"], "item": int(o["item"]),
                          "name": names.get(int(o["item"]), f"item {o['item']}"), "limit": round(float(o["limit"])),
                          "tp": o.get("tp"), "sl": o.get("sl"), "hold": o.get("hold"), "until": o.get("until"),
                          "where": "goblin AH" if o.get("src") else "home"})
    princes = []
    hw = arena.hedge_weights or {(int(k) if k != "cash" else k): float(v) for k, v in (arena.meta.get("hedge") or {}).items()}
    for bid in arena.ids("council"):
        b = arena.books[bid]
        pr = {**card(bid), "v": arena.pop[bid]["g"].get("v"),
              "positions": [{"item": int(p["item"]), "name": names.get(int(p["item"]), ""), "units": int(p["units"]) - int(p["sold"]),
                             "px": round(float(p["px"])), "target": round(float(p["target"])), "until": p["until"]}
                            for p in b.positions]}
        if arena.pop[bid]["g"]["family"] == "hedge":
            pr["experts"] = [{"id": x, "name": name_of(arena.pop[x]) if x in arena.pop else "cash", "w": round(w, 3)}
                             for x, w in sorted(hw.items(), key=lambda kv: -kv[1])[:8] if x == "cash" or x in arena.pop]
        princes.append(pr)
    hoards = [card(b) for b in arena.ids("hoard")]
    trades = _recent_trades(arena)
    watch = {str(x) for x in ([champ] if champ else []) + arena.ids("council")}
    recent = [dict(t, name=names.get(int(t["item"]), "")) for t in trades if t["id"] in watch][-40:]
    promoted = arena.cfg.get("promoted") or []
    hired_ids = {int(p.get("id")) for p in promoted if p.get("id") is not None}
    glads = gladiators(arena)
    for gd in glads:
        gd["hired"] = gd["id"] in hired_ids
        if findings and gd["id"] in findings:
            gd["finding"] = findings[gd["id"]]
    tests = latest.get("tests") or {}
    arch = qd.summary(arena._archive) if arena._archive else None
    if arch:
        arch["heat"] = qd.heat(arena._archive)
    return {
        "status": "open", "version": VERSION, "generated": (now or datetime.now(timezone.utc)).isoformat(timespec="seconds"),
        "as_of": arena.meta.get("last_day"), "start": arena.meta.get("start"), "live_from": arena.meta.get("live_from"),
        "days": int(arena.meta.get("days", 0)), "season": int(arena.meta.get("season", 0)),
        "next_season": add_days(arena.meta["season_day"], int(arena.cfg["season_days"])) if arena.meta.get("season_day") else None,
        "counts": {"challengers": len(strat), "murlocs": len(mur), "hoards": len(arena.ids("hoard")),
                   "princes": len(arena.ids("council")), "ever": int(arena.meta.get("next_id", 1)) - 1,
                   "judged": len(judged), "idle": len(strat) - len(judged), "families": len(G.STRATEGY_FAMILIES),
                   "houses": len(arena.meta.get("houses") or []), "crowned_ever": int(arena.meta.get("crowned_ever", 0)),
                   "judged_ever": int(arena.meta.get("judged_ever", 0)), "twins": int(arena.cfg["trials"]["twins"])},
        "bankroll": arena.bankroll, "basis": "twins" if pooled else "live", "luck": luck, "luck_live": luck_live,
        "beating": {"n": sum(1 for b in judged if arena.pop[b].get("above")) if pooled else
                    sum(1 for b in judged if luck.get("p95") is not None and score[b] > luck["p95"]),
                    "of": len(judged), "expected": round(0.05 * len(judged), 1), "band": tests.get("band"),
                    "watch": tests.get("watch"), "shares": tests.get("shares"), "fdr": float(arena.cfg["fdr"])},
        "skill": latest.get("forward"), "leaders": leaders, "families": fams, "groups": groups,
        "hist": {"edges": edges.tolist(), "challengers": (latest.get("hist") or {}).get("challengers") or hist([score[b] for b in judged]),
                 "murlocs": (latest.get("hist") or {}).get("placebo") or [], "placebo_p95": luck.get("p95")},
        "curves": curves, "champion": champ_curve and {**card(champ), **champ_curve},
        "seasons": seasons, "picks": picks[:40], "princes": princes, "hoards": hoards, "recent": recent,
        "gladiators": glads, "contenders": contenders(arena), "promoted": promoted, "hired": hired_records(arena),
        "epoch": "api", "warmup": (arena.root / "warmup" / "meta.json").exists(),
        "v1": (arena.root / "v1" / "meta.json").exists(),
        "houses": latest.get("houses") or {}, "cells": latest.get("cells") or [], "tests": tests,
        "pbo": latest.get("pbo"), "champion_test": latest.get("champion_test"), "surrogate": latest.get("surrogate"),
        "archive": arch, "evolution": {"how": latest.get("how"), "ops": latest.get("ops"), **(latest.get("evolution") or {})} if latest else None,
        "stress": latest.get("stress"), "scoreboard": _scoreboard(seasons_all),
        "cost": {**(latest.get("cost") or {}), **(arena.meta.get("timing") or {})},
        "libs": arena.meta.get("libs"), "libs_changed": arena.meta.get("libs_changed"),
    }


def gladiator_bets(arena: Arena | None, meta: dict, day: str) -> list[dict]:
    """Today's orders by hired Gladiators, as bets for the wager cards (kind "arena"). Each carries the order's real
    exits and the Gladiator's own trade record (its closed live trades, shrunk toward zero), so a card can be built
    from what the Gladiator actually does; the forecast is only a second opinion."""
    if arena is None or not arena.exists:
        return []
    out = []
    names = {int(i): (m or {}).get("name") for i, m in (meta or {}).items()}
    trades = _recent_trades(arena, months=3)
    for h in arena.cfg.get("promoted") or []:
        bid = int(h.get("id", -1))
        e = arena.pop.get(bid)
        if not e:
            continue
        s = arena.books[bid].stats
        rets = np.array([float(t["ret"]) for t in trades if str(t["id"]) == str(bid)])
        n = len(rets)
        k0 = 10.0                                  # prior strength: ten break-even trades
        mean = float(rets.sum() / (n + k0)) if n else 0.0
        win = float((np.sum(rets > 0) + 0.5 * k0) / (n + k0)) if n else 0.5
        dist = {"n": n, "mean": round(mean, 4), "p_win": round(win, 3),
                "p10": round(float(np.quantile(rets, 0.1)), 4) if n >= 5 else None,
                "p90": round(float(np.quantile(rets, 0.9)), 4) if n >= 5 else None}
        e_val = (((arena._glad or {}).get("cands") or {}).get(str(bid)) or {}).get("e")
        weight = float(min(2.0, max(0.25, 1 + 4 * mean))) if n >= 10 else 0.5
        rec = (f"{s['trades']} trades, {s['wins'] / s['trades']:.0%} won, {s['net'] / s['cost']:+.0%} average"
               if s["trades"] and s["cost"] else "no closed trades yet")
        for o in arena.today.get(bid, []):
            if o.get("src"):
                continue        # bought on the goblin auction house: not a wager on the home house
            limit = float(o["limit"])
            tp = float(o.get("tp") or 0.15)
            hold = int(o.get("hold") or 7)
            target = float(o["med"]) if o.get("med") else limit * (1 + tp) / 0.95
            by = o.get("until") or add_days(day, hold)
            out.append({"id": f"arena:{int(o['item'])}:{day}", "kind": "arena", "item": int(o["item"]),
                        "name": names.get(int(o["item"])) or f"item {o['item']}", "entry_max": limit, "qty": 10_000,
                        "target": target, "target_date": by + "T10:00:00+00:00",
                        "rationale": f"Gladiator {name_of(e)} bought it: {G.describe(e['g'])} Its arena record: {rec}.",
                        "source": name_of(e), "stop": limit * (1 - float(o["sl"])) if o.get("sl") else None,
                        "exit": {"target": round(target, 2), "until": by, "median": bool(o.get("med")),
                                 "stop": round(limit * (1 - float(o["sl"])), 2) if o.get("sl") else None},
                        "own": dist, "e": e_val, "weight": round(weight, 2),
                        "record": (f"evidence {e_val:,.0f} to 1 that it beats its twins; {n} closed live trades, "
                                   f"{mean:+.1%} a trade on average (after shrinking)"
                                   if e_val is not None else f"{n} closed live trades, {mean:+.1%} a trade on average (after shrinking)")})
    return out
