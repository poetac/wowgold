"""Forever watch: the goods and changes Classic never had, found in our own data every research run.

The curated list (config/universe.yaml) and the priors were first written from Classic, Season of Discovery and the
Anniversary realms. Forever diverges: about 450 new items, renamed ones, new materials that appear only when content
opens (Malleable Essence of Nature after the Dec 9 raids), recipes and merchants changed by hotfix. The owner asked
on Dec 5, 2026 that the list not miss "key things that weren't in classic or changes that drastically make classic
decisions outdated". These findings look for that every run, from what we collect, not from guides:

  forever_only       goods Classic never had (no line in the Classic dataset) that trade every day and are not on
                     the list, from a lower bar than the general scouting report (`new_mover`, 20g a day), because a
                     new good starts small. Unnamed ones are listed by id so they are seen, not dropped.
  first_listing      an item seen on the auction house for the first time: curated goods still waiting for their
                     first listing (the raid materials), and Forever-only goods. The first run takes the baseline.
  new_client_items   tradeable items added by a new client build (wago.tools' exports, static/client/new_items.jsonl):
                     what the next content brings, before it lists.
  classic_name_shift a curated name that meant one item in Classic and another in Forever (Forever renamed item 3825
                     "Elixir of Lesser Fortitude", and "Elixir of Fortitude" is now a new item, 250334): the line's
                     tags and notes were written for the Classic item and need a look.
  test_build         a Forever test realm build on wago.tools (a PTR in the launcher was reported Nov 30): the next
                     patch's items can be read there before they ship.

Nothing here changes the list by itself: `universe_add` patches are proposals; the owner decides (CLAUDE.md rule 5).
State: state/forever_watch.json (ids ever seen on the market, the new-item rows already reported).
"""

from __future__ import annotations

import re

from typing import Iterable

import pandas as pd

from .universe import Universe, norm

STATE = "state/forever_watch.json"
CLASSIC_SOURCE = "wow-classic-items"
CLASSIC_MAX_ID = 24283          # the last item id of the Classic 1.12 client; ids above are Forever's (or SoD's, reused)
FOREVER_ONLY_GOLD = 5           # gold traded a day: a quarter of new_mover's bar
FOREVER_ONLY_HOURS = 24
FOREVER_ONLY_DAYS = 1           # daily rows count as this many days of hours
FIRST_LISTING_MAX = 40
# client item classes worth a look when a build adds them: consumable, container, gem, reagent, trade goods, recipe,
# quest items that trade (turn-ins), miscellaneous (pets, mounts, boxes)
TRADEABLE_CLASSES = {0, 1, 3, 5, 7, 9, 15}
TEST_NAMES = ("qatest", "qa test", "test ", "[ph]", "deprecated", "monster -", "unused", "zzold", "zzz")
GOODS_TAGS = {"potion", "elixir", "flask", "food", "item_enhancement", "bandage", "device", "consumable", "bag",
              "trade_goods", "endgame_crafting", "enchanting_mat", "lowlevel_mat", "farm_cloth", "farm_leather",
              "farm_ore", "farm_fish", "farm_herb", "farm_elemental", "reagent", "container"}


def _finding(kind: str, title: str, summary: str, evidence: dict, patch: list[dict], confidence: float,
             impact: str) -> dict:
    return {"type": kind, "title": title, "summary": summary, "evidence": evidence, "patch": patch,
            "confidence": round(float(confidence), 2), "impact": impact, "status": "pending"}


def classic_rows(store) -> dict[int, dict]:
    """The Classic dataset's line per item (static/items.jsonl, source wow-classic-items)."""
    out: dict[int, dict] = {}
    for r in store.read_jsonl("static/items.jsonl"):
        if r.get("source") == CLASSIC_SOURCE:
            try:
                out[int(r["id"])] = r
            except (KeyError, TypeError, ValueError):
                continue
    return out


def is_forever_only(item: int, classic: dict[int, dict] | set[int]) -> bool:
    """No Classic line for the id. With no Classic dataset at all, the id range decides."""
    if classic:
        return int(item) not in classic
    return int(item) > CLASSIC_MAX_ID


def _tags(r) -> set[str]:
    t = r.get("tags")
    return set(t) if isinstance(t, (list, set, tuple)) else set()


def _num(v) -> float:
    x = pd.to_numeric(pd.Series([v]), errors="coerce").fillna(0).iloc[0]
    return float(x)


# ------------------------------------------------------------------------------------------- forever_only
def daily_gold(daily: pd.DataFrame | None, days: int = 7) -> pd.Series:
    """Gold (copper) traded a day per item over the last `days` market days of the daily rows: the day's low sales
    count at its median lowest price. The daily rows cover every item on the house. Until Dec 6, 2026 the market
    view's turnover covered only the items in hourly tracking, and an item that dropped out of it read 0 there
    (Superior Spellblasting Potion, Dec 5: about 77g a day in the daily rows, 0 in the view). The view now carries
    the same daily counts (auctionator.daily_sales: the sales over the measured hours with one big day cut, at the
    usual price), and this plain average of the days stays as the second reading: find_forever_only takes the
    larger, so a good with one big day is still seen."""
    if daily is None or daily.empty or not {"day", "item", "sold_lo"} <= set(daily.columns):
        return pd.Series(dtype="float64")
    d = daily[["day", "item", "sold_lo"] + [c for c in ("min_med", "min_low") if c in daily.columns]].copy()
    d["day"] = d["day"].astype(str)
    last = sorted(d["day"].unique())[-days:]
    d = d[d["day"].isin(last)]
    price = pd.to_numeric(d.get("min_med"), errors="coerce") if "min_med" in d else pd.Series(float("nan"), index=d.index)
    if "min_low" in d:
        price = price.fillna(pd.to_numeric(d["min_low"], errors="coerce"))
    d["g"] = pd.to_numeric(d["sold_lo"], errors="coerce").clip(lower=0).fillna(0) * price.fillna(0)
    return d.groupby("item")["g"].sum() / max(1, len(last))


def find_forever_only(view: pd.DataFrame, classic: dict[int, dict] | set[int], known: set[str] | None = None,
                      vendor: dict | None = None, skip_prefixes: Iterable[str] = (), min_gold: float = FOREVER_ONLY_GOLD,
                      top: int = 30, daily: pd.DataFrame | None = None) -> list[dict]:
    """Forever-only goods traded every day, not on the curated list. Gear and recipes are left out (their sales count
    is mostly relisting, see research.find_new_movers), and so are goods a merchant sells. Items without a name are
    reported by id in the evidence, never patched. The gold a day is the larger of the view's and the daily rows'."""
    if view is None or view.empty or "turnover_day" not in view:
        return []
    from_daily = daily_gold(daily)
    known, vendor = known or set(), vendor or {}
    skip = tuple(str(x) for x in skip_prefixes if x)
    named, unnamed = [], []
    for item, r in view.iterrows():
        tags = _tags(r)
        if "curated" in tags or tags & {"gear", "recipe"} or not is_forever_only(int(item), classic):
            continue
        if str(int(item)) in vendor:
            continue
        gold = max(_num(r.get("turnover_day")), float(from_daily.get(int(item), 0) or 0)) / 10_000
        hours = max(_num(r.get("hours")), 24.0 * FOREVER_ONLY_DAYS if int(item) in from_daily.index else 0)
        if gold < min_gold or hours < FOREVER_ONLY_HOURS:
            continue
        name = r.get("name")
        has_name = bool(r.get("named", True)) and isinstance(name, str) and bool(name) and not name.startswith("item ")
        if not has_name:
            unnamed.append((gold, int(item)))
            continue
        if norm(name) in known or name.startswith(skip):
            continue
        named.append((gold, int(item), name, sorted(tags & GOODS_TAGS) or sorted(tags)[:4]))
    out = []
    named.sort(key=lambda x: (-x[0], x[1]))
    unnamed.sort(key=lambda x: (-x[0], x[1]))
    if named:
        rows = named[:top]
        lead = ", ".join(n for _, _, n, _ in rows[:3]) + (f" and {len(rows) - 3} more" if len(rows) > 3 else "")
        patch = [{"op": "universe_add", "group": "forever_new",
                  "line": f"{n} | {' '.join(t)} | Forever-only (not in Classic); found by the Forever watch at about "
                          f"{g:.0f}g a day".replace("|  |", "| |")}
                 for g, _, n, t in rows]
        out.append(_finding(
            "forever_only", f"Forever-only goods trading daily, not on the list ({len(rows)}): {lead}",
            f"Goods Classic never had (no Classic line for the id) that traded {min_gold:g}g a day or more and are not "
            "on the curated list. Accepting adds them with their automatic tags under forever_new; a session gives "
            "them real tags (what demand drives them) from the patch notes.",
            {"items": {n: {"gold_day": round(g, 1), "item": i} for g, i, n, _ in rows}}, patch, 0.5, "medium"))
    if unnamed:
        out.append(_finding(
            "forever_only", f"{len(unnamed)} Forever-only items trade daily and have no name yet",
            "Neither Blizzard's item API, the client tables nor the addon has named them (most are gear, which a name "
            "then leaves out). The addon asks the game "
            "client for every unnamed item on the market (WowGoldData.want) at login: a /reload in game and the next "
            "sync names them. Accepting does nothing.",
            {"items": {str(i): round(g, 1) for g, i in unnamed[:top]}},
            [{"op": "note", "text": "name the unnamed Forever goods (addon sync)"}], 0.35, "low"))
    return out


# ------------------------------------------------------------------------------------------- first_listing
def find_first_listings(view: pd.DataFrame, universe: Universe, classic: dict[int, dict] | set[int], state: dict,
                        now_iso: str) -> list[dict]:
    """Items on the market today that were never seen before. Updates state["seen"] (ids ever seen, as a sorted list)."""
    if view is None or view.empty:
        return []
    ids = {int(i) for i in view.index}
    first_run = "seen" not in state
    seen = set(int(i) for i in state.get("seen") or [])
    new = ids - seen
    state["seen"] = sorted(seen | ids)
    state["seen_updated"] = now_iso
    if first_run or not new:
        return []
    curated, forever = [], []
    for i in sorted(new):
        r = view.loc[i]
        name = r.get("name") if isinstance(r.get("name"), str) else f"item {i}"
        tags = _tags(r)
        price = _num(r.get("mkt") if "mkt" in r else r.get("min_low"))
        rec = {"item": i, "name": name, "price_g": round(price / 10_000, 2) if price else None}
        if "curated" in tags:
            curated.append(rec)
        elif is_forever_only(i, classic) and not tags & {"gear"}:
            forever.append(rec)
    out = []
    if curated:
        lead = ", ".join(r["name"] for r in curated[:4]) + (f" and {len(curated) - 4} more" if len(curated) > 4 else "")
        out.append(_finding(
            "first_listing", f"First listings of goods on the list: {lead}",
            "Goods on the curated list that had never been listed on any house we collect until this week: a new "
            "source opened (a raid, a recipe, a hotfix). Their forecast has no history yet; the event priors carry it. "
            "Accepting does nothing.",
            {"items": curated[:FIRST_LISTING_MAX]}, [{"op": "note", "text": "first listings: " + lead}], 0.6, "medium"))
    if forever:
        lead = ", ".join(r["name"] for r in forever[:4]) + (f" and {len(forever) - 4} more" if len(forever) > 4 else "")
        out.append(_finding(
            "first_listing", f"Forever-only goods listed for the first time ({len(forever)}): {lead}",
            "Items Classic never had, on the market for the first time. Most are thin; the ones that keep trading come "
            "back as forever_only findings with a patch. Accepting does nothing.",
            {"items": forever[:FIRST_LISTING_MAX]}, [{"op": "note", "text": "new Forever goods: " + lead}], 0.4, "low"))
    return out


# ------------------------------------------------------------------------------------------- new_client_items
def _is_test_name(name: str) -> bool:
    n = name.lower()
    return any(n.startswith(t) or t in n for t in TEST_NAMES)


def find_new_client_items(new_rows: list[dict], state: dict, top: int = 60) -> list[dict]:
    """Tradeable items a client build added since the last report (static/client/new_items.jsonl)."""
    done = set(str(x) for x in state.get("reported_builds") or [])
    builds: dict[str, list[dict]] = {}
    for r in new_rows:
        b = str(r.get("build") or "")
        if not b or b in done:
            continue
        builds.setdefault(b, []).append(r)
    first_run = "reported_builds" not in state
    state["reported_builds"] = sorted(done | set(builds))
    if first_run or not builds:      # the builds before the watch existed were read by the sessions of Nov
        return []
    out = []
    for b, rows in sorted(builds.items()):
        keep = [r for r in rows if isinstance(r.get("name"), str) and r["name"]
                and int(r.get("c", -1)) in TRADEABLE_CLASSES and not _is_test_name(r["name"])]
        if not keep:
            continue
        keep.sort(key=lambda r: (-int(r.get("q") or 0), -int(r.get("il") or 0), r["name"]))
        names = [r["name"] for r in keep]
        lead = ", ".join(names[:4]) + (f" and {len(names) - 4} more" if len(names) > 4 else "")
        out.append(_finding(
            "new_client_items", f"Build {b} adds {len(keep)} tradeable items: {lead}",
            "Datamined from Forever's client tables (wago.tools), not announced: what the next content may bring. A "
            "session reads the patch notes, puts the ones that will trade on the list with real tags (an external "
            "finding), and marks the rest. Accepting does nothing.",
            {"build": b, "created": rows[0].get("build_created"),
             "items": [{"item": int(r["id"]), "name": r["name"], "class": r.get("c"), "subclass": r.get("sc"),
                        "quality": r.get("q"), "ilvl": r.get("il")} for r in keep[:top]]},
            [{"op": "note", "text": f"review the items of build {b}"}], 0.5, "medium"))
    return out


# ------------------------------------------------------------------------------------------- classic_name_shift
def find_classic_name_shifts(universe: Universe, meta: dict[int, dict], classic: dict[int, dict]) -> list[dict]:
    """Curated names whose Classic item carries another name in Forever. The curated line resolves by name, so it now
    follows Forever's item of that name (or none), while its tags and notes may describe the Classic one.

    A line whose note names the Forever item it now follows ("item 250334") has been checked and is left out: the
    same six lines came back in every update from Dec 16 on, accepted or not, since accepting changed nothing."""
    if not classic:
        return []
    by_name: dict[str, list[int]] = {}
    for i, r in meta.items():
        n = r.get("name")
        if isinstance(n, str) and n and r.get("source") != CLASSIC_SOURCE:
            by_name.setdefault(norm(n), []).append(int(i))
    classic_by_name: dict[str, list[int]] = {}
    for i, r in classic.items():
        if isinstance(r.get("name"), str):
            classic_by_name.setdefault(norm(r["name"]), []).append(i)
    rows = []
    for e in universe.entries:
        k = norm(e.name)
        for ci in classic_by_name.get(k, []):
            now = (meta.get(ci) or {}).get("name")
            if not isinstance(now, str) or not now or norm(now) == k or (meta.get(ci) or {}).get("source") == CLASSIC_SOURCE:
                continue
            if any(re.search(rf"\bitem {i}\b", e.note or "") for i in by_name.get(k, [])):
                continue        # checked: the note says which Forever item the line means
            rows.append({"line": e.name, "classic_item": ci, "forever_name_of_that_item": now,
                         "forever_items_with_this_name": sorted(by_name.get(k, [])), "note": e.note[:120]})
    if not rows:
        return []
    lead = ", ".join(f"{r['line']} (Classic item {r['classic_item']} is now {r['forever_name_of_that_item']})" for r in rows[:2])
    return [_finding(
        "classic_name_shift", f"{len(rows)} curated names mean a different item in Forever: {lead}",
        "Forever renamed these Classic items, and some names now belong to a new item. The curated line follows the "
        "name, so its tags and note may describe the Classic item. A session checks each line (and adds the Classic "
        "item under its Forever name when it still matters), then writes the Forever item's id in the line's note "
        "(\"item 250334\"), which takes the line off this list. Accepting does nothing.",
        {"lines": rows[:40]}, [{"op": "note", "text": "check curated lines whose Classic item was renamed"}], 0.5, "medium")]


# ------------------------------------------------------------------------------------------- test_build
def find_test_builds(wago_state: dict, state: dict) -> list[dict]:
    """A Forever test-realm build on wago.tools that was not reported yet (wago.sync records them daily)."""
    tests = wago_state.get("test_builds") or {}
    done = state.setdefault("reported_test_builds", [])
    out = []
    for product, b in sorted(tests.items()):
        v = str((b or {}).get("version") or "")
        if not v or f"{product}:{v}" in done:
            continue
        done.append(f"{product}:{v}")
        out.append(_finding(
            "test_build", f"A Forever test build is up: {product} {v}",
            "wago.tools lists a Forever product other than the live one (a test realm or beta). Its client tables "
            "show the next patch's items and changes before they ship: a session can read them on wago.tools "
            "(wowgold.wago, product set by hand) and file what matters as external findings. Accepting does nothing.",
            {"product": product, "version": v, "created": (b or {}).get("created_at")},
            [{"op": "note", "text": f"read test build {product} {v}"}], 0.5, "medium"))
    return out


# ------------------------------------------------------------------------------------------- all of it
def find_all(ctx: dict, known: set[str], vendor: dict, skip_prefixes: Iterable[str] = ()) -> list[dict]:
    """Every Forever-watch finding for one research run; reads and writes state/forever_watch.json."""
    store = ctx["store"]
    state = store.read_json(STATE, {}) or {}
    classic = classic_rows(store)
    now = ctx["now"].isoformat(timespec="seconds") if hasattr(ctx.get("now"), "isoformat") else str(ctx.get("now"))
    out: list[dict] = []
    out += find_forever_only(ctx.get("view"), classic, known=known, vendor=vendor, skip_prefixes=skip_prefixes,
                             daily=ctx.get("daily"))
    out += find_first_listings(ctx.get("view"), ctx["universe"], classic, state, now)
    out += find_new_client_items(store.read_jsonl("static/client/new_items.jsonl"), state)
    out += find_classic_name_shifts(ctx["universe"], ctx.get("meta") or {}, classic)
    out += find_test_builds(store.read_json("state/wago.json", {}) or {}, state)
    store.write_json(STATE, state)
    return out
