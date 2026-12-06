"""The item universe: curated items (config/universe.yaml) plus automatic tagging of everything else."""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Iterable

import pandas as pd

from .config import load_yaml

# Retail-style item class ids (Forever shares the modern client's item classes)
CLASS_CONSUMABLE, CLASS_CONTAINER, CLASS_WEAPON, CLASS_ARMOR, CLASS_REAGENT = 0, 1, 2, 4, 5
CLASS_TRADEGOODS, CLASS_RECIPE, CLASS_QUEST, CLASS_MISC = 7, 9, 12, 15

TRADEGOODS_TAGS = {
    1: ["endgame_crafting"],            # parts
    5: ["farm_cloth"],
    6: ["farm_leather"],
    7: ["farm_ore"],
    8: ["farm_fish"],                   # cooking/meat
    9: ["farm_herb"],
    10: ["farm_elemental"],
    12: ["enchanting_mat"],
}
# raid_consumable comes from the curated universe for elixirs (most elixirs are utility: water walking, detect demon)
CONSUMABLE_TAGS = {1: ["potion"], 2: ["elixir"], 3: ["flask", "raid_consumable"],
                   5: ["food"], 6: ["item_enhancement"], 7: ["bandage"], 0: ["device"]}


def norm(name: str) -> str:
    return re.sub(r"\s+", " ", name.replace("’", "'").strip().lower())


@dataclass
class Entry:
    name: str
    tags: set[str]
    note: str = ""
    group: str = ""


# A tag is one lowercase word with underscores (raid_consumable, farm_herb). A tag field with anything else in it is a
# note written one column early ("Fel Crystal | Forever scarce (60); Mister Graphed 50g" made 16 tags such as "Mister",
# "(60);" and "50g" on the market page, Dec 6, 2026): it is read as the note and reported by `wowgold config check`.
TAG_RE = re.compile(r"^[a-z][a-z0-9_]*$")


@dataclass
class Universe:
    entries: list[Entry] = field(default_factory=list)
    caps: dict[str, float] = field(default_factory=dict)  # name -> gold
    by_name: dict[str, Entry] = field(default_factory=dict)
    name_to_ids: dict[str, list[int]] = field(default_factory=dict)
    id_to_entry: dict[int, Entry] = field(default_factory=dict)
    problems: list[str] = field(default_factory=list)      # lines whose tag field is not tags (config check)

    @classmethod
    def load(cls, path: Path) -> "Universe":
        raw = load_yaml(path, {}) or {}
        u = cls(caps={norm(k): float(v) for k, v in (raw.get("caps") or {}).items()})
        for g in raw.get("groups", []) or []:
            gtags = set(g.get("tags", []) or [])
            for line in g.get("items", []) or []:
                parts = [p.strip() for p in str(line).split("|")]
                name = parts[0]
                tags = set(gtags)
                note = parts[2] if len(parts) > 2 else ""
                if len(parts) > 1 and parts[1]:
                    words = parts[1].split()
                    if all(TAG_RE.match(w) for w in words):
                        tags.update(words)
                    else:
                        u.problems.append(f"{name}: '{parts[1]}' is not a list of tags (a note needs an empty tag field "
                                          "first: 'Name | | note')")
                        note = note or parts[1]
                e = Entry(name=name, tags=tags, note=note, group=g.get("id", ""))
                key = norm(name)
                if key in u.by_name:  # merge duplicates across groups
                    u.by_name[key].tags |= e.tags
                    continue
                u.entries.append(e)
                u.by_name[key] = e
        return u

    # ----------------------------------------------------------- resolution
    def resolve(self, meta: dict[int, dict], prefer: Iterable[int] = ()) -> list[str]:
        """Map curated names to item ids using cached metadata. Returns names still unresolved."""
        prefer = set(prefer)
        by_norm: dict[str, list[int]] = {}
        for iid, m in meta.items():
            n = m.get("name")
            if n and not m.get("missing"):
                by_norm.setdefault(norm(n), []).append(int(iid))
        self.name_to_ids.clear()
        self.id_to_entry.clear()
        unresolved = []
        for key, e in self.by_name.items():
            ids = sorted(by_norm.get(key, []), key=lambda i: (i not in prefer, i))
            if not ids:
                unresolved.append(e.name)
                continue
            self.name_to_ids[key] = ids
            for i in ids:
                self.id_to_entry[i] = e
        return unresolved

    def ids(self) -> set[int]:
        return set(self.id_to_entry)

    def cap_copper(self, item_id: int, meta: dict[int, dict]) -> int | None:
        m = meta.get(item_id) or {}
        g = self.caps.get(norm(m.get("name", "")))
        return int(g * 10_000) if g else None

    def tags_for(self, item_id: int, meta: dict[int, dict]) -> set[str]:
        tags = set()
        e = self.id_to_entry.get(item_id)
        if e:
            tags |= e.tags
            tags.add("curated")
        tags |= auto_tags(meta.get(item_id) or {})
        return tags

    def note_for(self, item_id: int) -> str:
        e = self.id_to_entry.get(item_id)
        return e.note if e else ""


def auto_tags(m: dict) -> set[str]:
    tags: set[str] = set()
    cid, sid = m.get("class_id"), m.get("subclass_id")
    q = (m.get("quality") or "").upper()
    req = m.get("req_level") or 0
    if cid == CLASS_CONSUMABLE:
        ctags = CONSUMABLE_TAGS.get(sid, ["consumable"])
        lvl = max(m.get("req_level") or 0, m.get("level") or 0)
        if "raid_consumable" in ctags and lvl and lvl < 45:  # Elixir of Minor Defense is not a raid consumable
            ctags = [t for t in ctags if t != "raid_consumable"] + ["leveling"]
        tags.update(ctags)
    elif cid == CLASS_CONTAINER:
        tags.add("bag")
    elif cid in (CLASS_WEAPON, CLASS_ARMOR):
        tags.add("gear")
        if q in ("RARE", "EPIC", "LEGENDARY") and req >= 55:
            tags.add("pre_raid_bis")
        elif req and req < 55:
            tags.add("leveling")
    elif cid in (CLASS_TRADEGOODS, CLASS_REAGENT):
        tags.update(TRADEGOODS_TAGS.get(sid, ["trade_goods"]))
        ilvl = m.get("level") or 0
        if ilvl and ilvl < 35 and sid in (5, 6, 7, 8, 9):  # cloth, leather, ore, meat/fish, herbs
            # Forever's first weeks: low-level gathering mats rose once the leveling wave moved past their zones
            tags.add("lowlevel_mat")
    elif cid == CLASS_RECIPE:
        tags.add("recipe")
    elif cid == CLASS_MISC and sid in (2, 5):
        tags.add("collectible")
    if q in ("EPIC", "LEGENDARY"):
        tags.add("epic")
    return tags


def compute_tracked(
    settings,
    universe: Universe,
    stats: pd.DataFrame | None,
    daily: pd.DataFrame | None,
    extra_ids: Iterable[int] = (),
) -> list[int]:
    """Items kept at hourly resolution: curated + held/bet items + top turnover + top listed value."""
    cap = int(settings.get("tracking.max_hourly_items", 1500))
    chosen: list[int] = []
    seen: set[int] = set()

    def add(ids: Iterable[int]) -> None:
        for i in ids:
            i = int(i)
            if i not in seen and len(chosen) < cap:
                seen.add(i)
                chosen.append(i)

    add(sorted(extra_ids))
    add(sorted(universe.ids()))
    if daily is not None and not daily.empty:
        recent = daily[daily["day"] >= sorted(daily["day"].unique())[-7:][0]]
        turnover = (recent["mkt_avg"].fillna(0) * recent["sold_lo"].clip(lower=0)).groupby(recent["item"]).sum()
        add(turnover.sort_values(ascending=False).head(int(settings.get("tracking.top_turnover_items", 700))).index)
    if stats is not None and not stats.empty:
        listed = (stats["mkt"] * stats["qty"]).sort_values(ascending=False)
        add(listed.head(int(settings.get("tracking.top_listed_value_items", 300))).index)
    return chosen
