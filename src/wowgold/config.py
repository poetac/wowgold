"""Configuration and repository paths.

Two working trees matter:
  repo root (main branch): code, config/, ledger/bets.yaml, research/, docs/
  data root (data branch, usually checked out at ./datastore): collected history and synced addon data
"""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

import yaml

REPO_ROOT = Path(__file__).resolve().parents[2]


def load_yaml(path: Path | str, default: Any = None) -> Any:
    p = Path(path)
    if not p.exists():
        return default
    with p.open("r", encoding="utf-8") as f:
        data = yaml.safe_load(f)
    return default if data is None else data


def dump_yaml(path: Path | str, data: Any) -> None:
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    with p.open("w", encoding="utf-8") as f:
        yaml.safe_dump(data, f, sort_keys=False, allow_unicode=True, width=110)


@dataclass
class Paths:
    repo: Path = REPO_ROOT
    data: Path = field(default_factory=lambda: Path(os.environ.get("WOWGOLD_DATA", REPO_ROOT / "datastore")))
    cache: Path = field(default_factory=lambda: Path(os.environ.get("WOWGOLD_CACHE", REPO_ROOT / ".cache" / "state")))
    site_out: Path = field(default_factory=lambda: Path(os.environ.get("WOWGOLD_SITE_OUT", REPO_ROOT / "_site")))

    @property
    def config(self) -> Path:
        return self.repo / "config"

    @property
    def research(self) -> Path:
        return self.repo / "research"

    @property
    def ledger(self) -> Path:
        return self.repo / "ledger"

    def ensure(self) -> None:
        for p in (self.data, self.cache, self.site_out):
            p.mkdir(parents=True, exist_ok=True)


@dataclass
class Settings:
    raw: dict
    # Launch houses that have opened: hardcore.activate reads them from state/hardcore.json on the data branch at the
    # start of a run. Never set from settings.yaml: a house opens when the watch sees a market in it.
    opened: list[int] = field(default_factory=list)

    @classmethod
    def load(cls, paths: Paths | None = None) -> "Settings":
        paths = paths or Paths()
        return cls(load_yaml(paths.config / "settings.yaml", {}))

    def get(self, dotted: str, default: Any = None) -> Any:
        cur: Any = self.raw
        for part in dotted.split("."):
            if not isinstance(cur, dict) or part not in cur:
                return default
            cur = cur[part]
        return cur

    # convenience accessors
    @property
    def region(self) -> str:
        return self.get("game.region", "us")

    @property
    def ruleset_id(self) -> int:
        return int(self.get("game.ruleset_id", 2))

    @property
    def primary_house(self) -> int:
        return int(self.get("game.houses.primary", 114))

    @property
    def watch_houses(self) -> list[int]:
        """Houses that are not open yet (game.houses.watch: the Hardcore ruleset's three). hardcore.py looks at them
        and collects each from the run that first sees a market in it. Never the primary; an empty list is "off".
        Every analysed house list reads this one, so a slip in it (a word, a list written as text) is skipped here,
        never a run that cannot start: `wowgold config check` names it."""
        v = self.get("game.houses.watch", []) or []
        out: list[int] = []
        for h in v if isinstance(v, list) else []:
            if isinstance(h, bool) or not isinstance(h, (int, float, str)) or not str(h).strip().isdigit():
                continue
            if int(h) != self.primary_house and int(h) not in out:
                out.append(int(h))
        return out

    @property
    def launch_houses(self) -> list[int]:
        """Watch houses that have opened: collected every hour like a compact house, read by no analysis. A house
        stays one only while it is in game.houses.watch: that list keeps it out of every analysis."""
        return [h for h in self.watch_houses if h in self.opened]

    @property
    def hourly_houses(self) -> list[int]:
        """The hourly houses the analysis reads. The cross-house prices and the forecast pool them, so a watch house
        is never one of them, whatever the lists say: a brand-new economy's prices are not the Normal houses'."""
        watch = self.watch_houses
        return [int(h) for h in self.get("game.houses.hourly", [114]) if int(h) not in watch]

    @property
    def compact_hourly_houses(self) -> list[int]:
        """Hourly houses that keep only the compact columns (store.COMPACT_HOURLY_COLUMNS); never the primary. A launch
        house is always one of them."""
        out = [int(h) for h in self.get("game.houses.hourly_compact", []) or [] if int(h) != self.primary_house]
        return out + [h for h in self.launch_houses if h not in out]

    @property
    def gzip_hourly_houses(self) -> list[int]:
        """Houses whose closed hourly days are gzipped (Store.apply_retention): every one but the primary, whose plain
        daily CSVs other tools read by path."""
        return [h for h in self.hourly_collected if h != self.primary_house]

    @property
    def daily_only_houses(self) -> list[int]:
        watch = self.watch_houses
        return [int(h) for h in self.get("game.houses.daily_only", []) if int(h) not in watch]

    @property
    def all_houses(self) -> list[int]:
        """The houses the analysis reads, in fetch order (the primary first). No watch house is ever in this list:
        the collector's own list is collected_houses."""
        seen: list[int] = []
        for h in self.hourly_houses + self.daily_only_houses:
            if h not in seen:
                seen.append(h)
        return seen

    @property
    def hourly_collected(self) -> list[int]:
        """Every house that keeps hourly rows: the hourly houses, then the launch houses that have opened."""
        return self.hourly_houses + self.launch_houses

    @property
    def collected_houses(self) -> list[int]:
        """Every house the collector fetches, in fetch order: the houses the analysis reads, then the launch houses
        that have opened. Collection, archives and retention go by this list; every analysis goes by all_houses."""
        return self.all_houses + self.launch_houses

    def cut_for_house(self, house: int) -> float:
        neutral = {116, 117, 118, 121, 125}
        return float(self.get("game.fees.neutral_cut", 0.15) if house in neutral else self.get("game.fees.faction_cut", 0.05))

    @property
    def day_boundary_hour(self) -> int:
        return int(self.get("time.day_boundary_utc_hour", 10))

    def market_day(self, ts: datetime) -> str:
        """The market day (YYYY-MM-DD) a UTC timestamp belongs to."""
        if ts.tzinfo is None:
            ts = ts.replace(tzinfo=timezone.utc)
        return (ts.astimezone(timezone.utc) - timedelta(hours=self.day_boundary_hour)).strftime("%Y-%m-%d")


HOUSE_NAMES = {
    110: "Alliance PvP", 111: "Alliance Normal", 112: "Alliance Hardcore", 119: "Alliance RP", 123: "Alliance RP-PvP",
    113: "Horde PvP", 114: "Horde Normal", 115: "Horde Hardcore", 120: "Horde RP", 124: "Horde RP-PvP",
    116: "Blackwater PvP", 117: "Blackwater Normal", 118: "Blackwater Hardcore", 121: "Blackwater RP", 125: "Blackwater RP-PvP",
}


def now_utc() -> datetime:
    return datetime.now(timezone.utc)
