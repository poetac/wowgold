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
    def hourly_houses(self) -> list[int]:
        return [int(h) for h in self.get("game.houses.hourly", [114])]

    @property
    def compact_hourly_houses(self) -> list[int]:
        """Hourly houses that keep only the compact columns (store.COMPACT_HOURLY_COLUMNS); never the primary."""
        return [int(h) for h in self.get("game.houses.hourly_compact", []) or [] if int(h) != self.primary_house]

    @property
    def gzip_hourly_houses(self) -> list[int]:
        """Hourly houses whose closed days are gzipped (Store.apply_retention): every one but the primary, whose plain
        daily CSVs other tools read by path."""
        return [h for h in self.hourly_houses if h != self.primary_house]

    @property
    def daily_only_houses(self) -> list[int]:
        return [int(h) for h in self.get("game.houses.daily_only", [])]

    @property
    def all_houses(self) -> list[int]:
        seen: list[int] = []
        for h in self.hourly_houses + self.daily_only_houses:
            if h not in seen:
                seen.append(h)
        return seen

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
