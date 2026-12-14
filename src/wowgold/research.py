"""Market research updates: evidence -> findings -> you accept or ignore -> config patches.

Flow (docs/RUNBOOK.md):
  1. `wowgold research run` (weekly in CI, on demand from GitHub Actions, or inside a Claude session) writes
     research/updates/<stamp>.yaml with findings. Each finding carries evidence and an exact patch.
  2. You decide: tick findings in the GitHub issue and close it, or answer in a Claude session.
  3. `wowgold research apply` applies accepted patches to config/*.yaml (comments preserved), marks the rest
     ignored, and appends every decision to research/decisions.jsonl.
Claude sessions add `external` findings (patch notes, hotfixes, news) in the same format.
"""

from __future__ import annotations

import json
import math
import os
import re
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
from ruamel.yaml import YAML

from .calendar import Calendar
from .forecast import Priors, item_effect
from .universe import Universe, norm

_yaml = YAML()
_yaml.preserve_quotes = True
_yaml.width = 120
_yaml.indent(mapping=2, sequence=4, offset=2)  # the config files' "  - item" style, so patches don't reformat them
# config round-trips: never wrap (a wrapped flow mapping is unreadable); config/ was normalized once with this
_cfg_yaml = YAML()
_cfg_yaml.preserve_quotes = True
_cfg_yaml.width = 4096
_cfg_yaml.indent(mapping=2, sequence=4, offset=2)


def _flowify(value):
    """Small dicts and lists of scalars stay one line in the config (like the existing tag profiles and level ranges)."""
    from ruamel.yaml.comments import CommentedMap, CommentedSeq

    if isinstance(value, dict):
        m = CommentedMap((k, _flowify(v)) for k, v in value.items())
        if all(not isinstance(v, (dict, list)) for v in value.values()):
            m.fa.set_flow_style()
        return m
    if isinstance(value, list):
        seq = CommentedSeq(_flowify(v) for v in value)
        if all(not isinstance(v, (dict, list)) for v in value):
            seq.fa.set_flow_style()
        return seq
    return value


# ------------------------------------------------------------------------- finding builders
def _finding(kind: str, title: str, summary: str, evidence: dict, patch: list[dict], confidence: float, impact: str) -> dict:
    return {"type": kind, "title": title, "summary": summary, "evidence": evidence, "patch": patch,
            "confidence": round(float(confidence), 2), "impact": impact, "status": "pending"}


def find_unresolved(unresolved: list[str]) -> list[dict]:
    if not unresolved:
        return []
    return [_finding(
        "unresolved_names", f"{len(unresolved)} curated names don't match any Forever item",
        "These names in config/universe.yaml were not found in the Forever item database. They may be renamed or not in "
        "Forever. Accepting removes them so the universe stays clean (you can re-add the right name later).",
        {"names": unresolved[:60]}, [{"op": "universe_remove", "name": n} for n in unresolved[:60]], 0.6, "low")]


NEW_MOVER_GOLD = 20      # gold traded a day before an item is worth a line on the list
NEW_MOVER_HOURS = 24     # measured hours behind the estimate before it is believed
NEW_MOVER_KINDS = (
    ("consumables", {"potion", "elixir", "flask", "food", "item_enhancement", "bandage", "device", "consumable"}),
    ("bags", {"bag"}),
    ("crafting materials", {"trade_goods", "endgame_crafting", "enchanting_mat", "lowlevel_mat", "farm_cloth", "farm_leather",
                            "farm_ore", "farm_fish", "farm_herb", "farm_elemental"}),
)


def find_new_movers(view: pd.DataFrame, universe: Universe, vendor: dict | None = None, known: set[str] | None = None,
                    skip_prefixes: list[str] | None = None, top: int = 40) -> list[dict]:
    """Goods that trade every day and are not on the curated list: one finding per kind of item, not one per item.

    Gear and recipe scrolls are left out. Each is its own auction, and the hourly estimate counts a listing that leaves
    as sold, so their "gold traded" is mostly relisting (Brain Hacker, Nov 29: nine "sold" a day at 254g). Goods a
    merchant sells are left out too: demand cannot move their price. `known` holds the names a finding already
    proposed and the owner has not decided, or turned down: they are not asked about again (the old key was the
    whole line, which carried the day's figure, so every run asked again). `skip_prefixes` (settings:
    research.scout_skip_prefixes) names families the owner keeps off the list, such as "Craftsman's Writ:"."""
    if view is None or view.empty or "turnover_day" not in view:
        return []
    known, vendor = known or set(), vendor or {}
    skip = tuple(str(x) for x in skip_prefixes or [] if x)
    found = []
    for item, r in view.iterrows():
        tags = set(r["tags"] if isinstance(r["tags"], (list, set, tuple)) else [])
        name = r.get("name")
        if "curated" in tags or tags & {"gear", "recipe"} or not isinstance(name, str) or not name:
            continue
        if ("named" in r and not r["named"]) or norm(name) in known or str(int(item)) in vendor or name.startswith(skip):
            continue
        # the hours behind the estimate: the item's hourly snapshots, or for a count from the daily rows
        # (auctionator.daily_sales) the measured hours of its days, not the days it has a price for
        behind = r.get("sold_hours") if r.get("sold_from") == "daily" else r.get("hours")
        gold, hours = (pd.to_numeric(pd.Series([r["turnover_day"], behind]), errors="coerce").fillna(0)).tolist()
        gold /= 10_000
        if gold < NEW_MOVER_GOLD or hours < NEW_MOVER_HOURS:
            continue
        kind = next((k for k, kt in NEW_MOVER_KINDS if tags & kt), "other goods")
        found.append((gold, int(item), name, sorted(tags), kind, float(r.get("sold_day_lo") or 0)))
    found.sort(key=lambda x: (-x[0], x[1]))
    out = []
    for kind in [k for k, _ in NEW_MOVER_KINDS] + ["other goods"]:
        rows = [x for x in found[:top] if x[4] == kind]
        if not rows:
            continue
        names = [x[2] for x in rows]
        lead = ", ".join(names[:3]) + (f" and {len(names) - 3} more" if len(names) > 3 else "")
        patch = [{"op": "universe_add", "group": "auto_promoted",
                  "line": f"{n} | {' '.join(tags)} | promoted automatically: about {g:.0f}g a day traded".replace("|  |", "| |")}
                 for g, _, n, tags, _, _ in rows]
        out.append(_finding(
            "new_mover", f"Traded every day and not on the list: {kind} ({len(rows)}): {lead}",
            f"Goods that traded {NEW_MOVER_GOLD}g a day or more over the last week (sales at the week's median price, or at "
            "the latest price when that is lower) and are not on the curated list. Accepting adds them with their "
            "automatic tags only; a session can give them real tags. Gear and recipes are not proposed: their sales "
            "estimate counts relistings.",
            {"items": {n: {"gold_day": round(g, 1), "sold_day": round(sold, 1), "item": i} for g, i, n, _, _, sold in rows}},
            patch, 0.55, "medium" if kind != "other goods" else "low"))
    return out


def added_names(findings: list[dict]) -> set[str]:
    """Item names (normalised) that the findings' `universe_add` lines would put on the list."""
    out: set[str] = set()
    for f in findings or []:
        for op in f.get("patch") or []:
            if isinstance(op, dict) and op.get("op") == "universe_add":
                out.add(norm(str(op.get("line") or "").split("|")[0]))
    return out - {""}


def asked_adds(updates_dir: Path, decisions_path: Path | None = None) -> set[str]:
    """Names a `universe_add` already proposed: in a finding that still waits for a decision, or in one the owner
    turned down (research/decisions.jsonl, like `declined_tags`). The scouting report does not ask about them
    again; a session can still bring a name back with a reason."""
    asked: list[dict] = []
    for p in sorted(updates_dir.glob("*.yaml")) if updates_dir.exists() else []:
        try:
            doc = _yaml.load(p.read_text(encoding="utf-8")) or {}
        except Exception:
            continue
        asked += [f for f in doc.get("findings") or [] if f.get("status") == "pending"]
    if decisions_path is not None and decisions_path.exists():
        for line in decisions_path.read_text(encoding="utf-8").splitlines():
            try:
                rec = json.loads(line)
            except json.JSONDecodeError:
                continue
            if isinstance(rec, dict) and rec.get("status") == "ignored":
                asked.append(rec)
    return added_names(asked)


def declined_tags(decisions_path: Path) -> set[tuple[str, str]]:
    """(item name, tag) pairs the owner turned down in an earlier update: never proposed again."""
    out: set[tuple[str, str]] = set()
    if not decisions_path.exists():
        return out
    for line in decisions_path.read_text(encoding="utf-8").splitlines():
        try:
            rec = json.loads(line)
        except json.JSONDecodeError:
            continue
        if rec.get("status") != "ignored":
            continue
        for op in rec.get("patch") or []:
            if op.get("op") == "universe_tag":
                out |= {(norm(op.get("name") or ""), t) for t in op.get("add") or []}
            elif op.get("op") == "universe_add":
                parts = [x.strip() for x in str(op.get("line") or "").split("|")]
                if len(parts) > 1:
                    out |= {(norm(parts[0]), t) for t in parts[1].split()}
    return out


def inherited_tags(decisions_path: Path) -> set[tuple[str, str]]:
    """(item name, tag) pairs an item carries because an accepted derived-tag finding gave them to it. Such a tag is
    one step from the consumable already and is not handed on."""
    out: set[tuple[str, str]] = set()
    if not decisions_path.exists():
        return out
    for line in decisions_path.read_text(encoding="utf-8").splitlines():
        try:
            rec = json.loads(line)
        except json.JSONDecodeError:
            continue
        if rec.get("status") != "accepted" or rec.get("type") != "derived_tag":
            continue
        for op in rec.get("patch") or []:
            if op.get("op") == "universe_tag":
                out |= {(norm(op.get("name") or ""), t) for t in op.get("add") or []}
            elif op.get("op") == "universe_add":
                parts = [x.strip() for x in str(op.get("line") or "").split("|")]
                if len(parts) > 1:
                    out |= {(norm(parts[0]), t) for t in parts[1].split()}
    return out


def find_derived_tags(recipes: list[dict], universe: Universe, meta: dict[int, dict],
                      vendor: dict | None = None, group_over: int = 8,
                      declined: set[tuple[str, str]] | None = None,
                      inherited: set[tuple[str, str]] | None = None) -> list[dict]:
    """Reagents of tagged consumables inherit demand tags (e.g. Fire Oil from Fire Protection Potion). Tags the owner
    already turned down for an item (`declined`) are not proposed again, and a tag an item itself inherited
    (`inherited`) is not handed on to its own reagents: one step, not the whole recipe tree. (Nov 30, 2026: hours
    after Dark Iron Bar was accepted as a raid consumable's reagent, Dark Iron Ore was proposed as "a reagent of a
    consumable"; accepting that would have proposed the next level the day after.)"""
    declined = declined or set()
    inherited = inherited or set()
    inherit = {"resist_fire", "resist_frost", "resist_nature", "resist_shadow", "resist_arcane", "raid_consumable", "hyjal_raid"}
    proposals: dict[str, set[str]] = {}
    for r in recipes:
        prod = r.get("crafted_item")
        if not prod or int(prod) not in universe.id_to_entry:
            continue
        entry = universe.id_to_entry[int(prod)]
        ptags = {t for t in entry.tags & inherit if (norm(entry.name), t) not in inherited}
        resists = {t for t in ptags if t.startswith("resist_")}
        if len(resists) > 2:
            ptags = ptags - resists  # chromatic flasks / all-school potions say nothing about one boss's school
        if not ptags:
            continue
        for rid, _ in r.get("reagents", []):
            m = meta.get(int(rid)) or {}
            name = m.get("name")
            if not name or "vendor" in str(m.get("class", "")).lower():
                continue
            if vendor and str(int(rid)) in vendor:
                continue  # vials, threads, spices: an NPC sells them, demand can't move their price
            have = universe.by_name.get(norm(name))
            own = have.tags if have else set()
            give = ptags - {t for t in ptags if t.startswith("resist_")} if "scarce_material" in own else ptags
            missing = {t for t in give - own if (norm(name), t) not in declined}
            if missing:
                proposals.setdefault(name, set()).update(missing)
    def patch_for(name, tags):
        if norm(name) in universe.by_name:
            return [{"op": "universe_tag", "name": name, "add": sorted(tags)}]
        return [{"op": "universe_add", "group": "derived_reagents", "line": f"{name} | {' '.join(sorted(tags))} | reagent of a tagged consumable"}]

    items = sorted(proposals.items())
    if len(items) > group_over:
        # one decision instead of dozens; a session can split it if only some should be accepted
        return [_finding("derived_tag", f"{len(items)} reagents should inherit their consumables' demand tags",
                         "Each is a reagent of a consumable with a demand driver (raid use or a resistance), so it should "
                         "move with it. Accepting tags them all; ask a session to accept only some.",
                         {"reagents": {n: sorted(t) for n, t in items}},
                         [op for n, t in items for op in patch_for(n, t)], 0.45, "low")]
    return [_finding("derived_tag", f"{name} should carry {', '.join(sorted(tags))}",
                     "It is a reagent of a consumable with that demand driver, so it should move with it.",
                     {"reagent": name, "tags": sorted(tags)}, patch_for(name, tags), 0.5, "low") for name, tags in items]


def find_runup_checks(view: pd.DataFrame, hourly: pd.DataFrame, calendar: Calendar, priors: Priors, now: datetime,
                      min_items: int = 4) -> list[dict]:
    """Before an event: is the observed run-up of each tag ahead of or behind the prior so far?"""
    out = []
    if view is None or view.empty or hourly is None or hourly.empty:
        return out
    for e in calendar.upcoming(now, days=21):
        profiles = priors.tag_profiles(e.type)
        for tag, p in profiles.items():
            start = e.start + timedelta(days=p.peak_days - p.lead_days)
            if now < start + timedelta(days=2) or p.runup == 0:
                continue  # run-up hasn't started long enough to judge
            items = [i for i in view.index if tag in set(view.at[i, "tags"])]
            if len(items) < min_items:
                continue
            base = hourly[(hourly["item"].isin(items)) & (hourly["ts"].between(pd.Timestamp(start) - pd.Timedelta(days=3), pd.Timestamp(start)))]
            if base.empty:
                continue
            b = base.groupby("item")["mkt"].median()
            cur = view.loc[b.index, "mkt"].astype(float)
            obs = np.log(cur.clip(lower=1) / b.clip(lower=1))
            observed = float(obs.median())
            expected = float(np.median([item_effect({tag}, [e], priors, now)[0] for _ in [0]]))
            if abs(expected) < 0.02:
                continue
            ratio = observed / expected
            if 0.5 <= ratio <= 1.8:
                continue
            new_runup = round(p.runup * max(0.3, min(2.5, 0.5 + 0.5 * ratio)), 3)
            out.append(_finding(
                "runup_check",
                f"{tag.replace('_', ' ')} is running {'ahead of' if ratio > 1 else 'behind'} our {e.name.split(' - ')[0]} assumption",
                f"Median move of {len(b)} {tag} items since the run-up began: {math.expm1(observed):+.0%} vs {math.expm1(expected):+.0%} "
                f"expected by now. Accepting moves the assumed bump from {math.expm1(p.runup):+.0%} to {math.expm1(new_runup):+.0%} "
                "(halfway toward what the data shows).",
                {"event": e.id, "tag": tag, "items": len(b), "observed_log": round(observed, 4), "expected_log": round(expected, 4)},
                [{"op": "set", "file": "config/priors.yaml", "path": f"event_types.{e.type}.tags.{tag}.runup", "value": new_runup, "old": p.runup}],
                min(0.8, 0.3 + 0.05 * len(b)), "high" if len(b) >= 8 else "medium"))
    return out


EVENT_STUDY_LOOKBACK_DAYS = 45   # events that started this long ago or less are studied (their window may be closed)


def _event_prior_path(priors: Priors, event_type: str, tag: str) -> tuple[str, dict, float]:
    """(path prefix in config/priors.yaml, the raw tag entry, the scale the type applies) of a tag of a type: its
    own entry, or the one it inherits (a content patch's raid tags are raid_unlock's, scaled by `scale`)."""
    spec = priors.types.get(event_type) or {}
    scale = float(spec.get("scale", 1.0))
    if tag in (spec.get("tags") or {}):
        return f"event_types.{event_type}.tags.{tag}", dict(spec["tags"][tag]), scale
    parent = spec.get("inherit")
    if parent and tag in ((priors.types.get(parent) or {}).get("tags") or {}):
        return f"event_types.{parent}.tags.{tag}", dict(priors.types[parent]["tags"][tag]), scale
    return f"event_types.{event_type}.tags.{tag}", {}, scale


def _studied_params(updates_dir: Path) -> set[tuple[str, str, str]]:
    """(event, tag, parameter) already proposed by an event study in an earlier update, whatever was decided: one
    event is measured once per parameter, so a later run cannot move the same prior again on the same evidence."""
    out: set[tuple[str, str, str]] = set()
    for p in sorted(updates_dir.glob("*.yaml")) if updates_dir and updates_dir.exists() else []:
        try:
            doc = _yaml.load(p.read_text(encoding="utf-8")) or {}
        except Exception:
            continue
        for f in doc.get("findings") or []:
            if f.get("type") != "event_study":
                continue
            ev = f.get("evidence") or {}
            for op in f.get("patch") or []:
                out.add((str(ev.get("event")), str(ev.get("tag")), str(op.get("path", "")).rsplit(".", 1)[-1]))
    return out


def _pending_paths(updates_dir: Path) -> dict[str, str]:
    """{config path: finding id} for every op of a still pending finding of any type (an external finding written by
    a session included). An event study does not propose a path one of them already patches: two pending values for
    one path would be applied in whatever order the owner accepts them, the last silently winning (red team of
    Dec 15, 2026, R7: the Dec 9 raids' timing was pending from R20261214-0945-05 when the finder first ran)."""
    out: dict[str, str] = {}
    for p in sorted(updates_dir.glob("*.yaml")) if updates_dir and updates_dir.exists() else []:
        try:
            doc = _yaml.load(p.read_text(encoding="utf-8")) or {}
        except Exception:
            continue
        for f in doc.get("findings") or []:
            if f.get("status") != "pending":
                continue
            for op in f.get("patch") or []:
                if op.get("path"):
                    out.setdefault(str(op["path"]), str(f.get("id")))
    return out


def _round_param(name: str, v: float) -> float | int:
    if name == "lead_days":
        return int(max(0, round(v)))
    if name == "peak_days":
        r = round(v * 2) / 2
        return int(r) if float(r).is_integer() else r
    if name == "decay_days":
        return int(max(1, round(v)))
    return round(float(v), 2)


def event_study_proposals(study: dict, priors: Priors, event_type: str, done: set | None = None,
                          pending: dict | None = None) -> list[dict]:
    """The findings of one event study (event_study.study_event): per tag, the parameters whose houses' interval
    excludes the prior, each moved toward the measurement by the evidence (event_study.shrink). `pending`: config
    paths a pending finding already patches (`_pending_paths`), left alone."""
    from . import event_study as es

    out = []
    done = done or set()
    pending = pending or {}
    for tag, t in study.get("tags", {}).items():
        p, emph, res = t["prior"], t["emphasis"], t["group"]
        m = es.measured_params(res)
        if "runup" not in m:
            continue
        path, raw, scale = _event_prior_path(priors, event_type, tag)
        ratio = scale * emph                       # measured runup = raw runup x scale x emphasis
        prior_eff = {"runup": p.runup * emph, "lead_days": p.lead_days, "peak_days": p.peak_days,
                     "decay_days": p.decay_days, "persist": p.persist}
        ru = m["runup"]
        has_bump = abs(ru["point"]) >= es.MIN_RUNUP and (ru["lo"] > 0 or ru["hi"] < 0)
        desc = res["across"]
        last = t["window"][1]
        rows, ops = {}, []
        post_runup = prior_eff["runup"]
        for name in es.PARAMS:
            if name not in m:
                continue
            q = m[name]
            prior = prior_eff[name]
            sd = {"runup": p.sd * emph}.get(name, es.TIMING_SD.get(name, 0.3))
            # decay is measured and shrunk in log days (measured_params gives its point and interval in logs);
            # persist through the level it keeps (runup x persist), whose sd is the runup's
            if name == "decay_days":
                prior_s, meas_s, shown = math.log(max(prior, 0.5)), q["point"], math.exp(q["point"])
            elif name == "persist":
                prior_s, meas_s, shown, sd = prior_eff["runup"] * prior, q["kept"], q["point"], p.sd * emph
            else:
                prior_s, meas_s, shown = prior, q["point"], q["point"]
            lo_s, hi_s = q["lo"], q["hi"]
            excludes = (prior_s < lo_s and meas_s > prior_s) or (prior_s > hi_s and meas_s < prior_s)
            post, w = es.shrink(prior_s, meas_s, q["se"], sd)
            why = None
            if name != "runup" and not has_bump:
                why = "no bump to time (the runup's interval holds 0)"
            elif name == "persist":
                peak_m, decay_m = m.get("peak_days", {}).get("point"), m.get("decay_days", {}).get("point")
                if peak_m is None or decay_m is None or last < peak_m + math.exp(decay_m) + 1:
                    why = "not identified: too few days after the fitted decay"
                elif abs(post_runup) < es.MIN_RUNUP:
                    why = "the runup it would be a share of is too small"
                elif post_runup * prior_eff["runup"] < 0:
                    # persist is the kept level's share of the bump: across a sign change of the bump the share
                    # flips meaning (pre_raid_bis, Dec 15: -1.5 would have become +2.5 for about the same kept level)
                    why = "the runup changes sign: a share of it is not comparable with the prior's"
            elif name == "decay_days":
                # a decay that runs to the window's end is censored: the window stops at MAX_WINDOW or the next
                # event, and any longer decay fits about as well (red team Dec 15, R8)
                peak_m = (m.get("peak_days") or {}).get("point", prior_eff["peak_days"])
                if last < peak_m + math.exp(q["point"]) + 1:
                    why = "not identified: the fitted decay runs to the window's end"
            elif name == "lead_days":
                # the run-up starts at peak - lead; a start inside or before the base bins is censored: the base is
                # read on the rise itself, and every longer lead fits about as well (red team Dec 15, R6)
                peak_m = (m.get("peak_days") or {}).get("point", prior_eff["peak_days"])
                if peak_m - q["point"] < t["window"][0] + 3:
                    why = "not identified: the fitted run-up starts inside or before the base days"
            if name == "decay_days":
                value = math.exp(post)
            elif name == "persist":
                value = post / post_runup if abs(post_runup) >= es.MIN_RUNUP else prior
            elif name == "runup":
                value = post / ratio if ratio else post
            else:
                value = post
            value = _round_param(name, value)
            old = _plain(raw.get(name, getattr(p, name) / (ratio if name == "runup" and ratio else 1)))
            back = (lambda v: math.exp(v)) if name == "decay_days" else (lambda v: v)
            row = {"measured": round(float(shown), 3), "lo90": round(float(back(lo_s)), 3),
                   "hi90": round(float(back(hi_s)), 3), "prior": round(float(prior), 3), "weight": round(float(w), 2)}
            if name == "persist":
                row.update({"kept_measured": round(float(meas_s), 3), "kept_prior": round(float(prior_s), 3),
                            "note": "lo90/hi90 are the kept level's (runup x persist)"})
            held = next((fid for pp, fid in pending.items() if f"{path}.{name}" == pp or
                         f"{path}.{name}".startswith(pp + ".")), None)    # the path, or a whole entry above it
            if held and excludes and not why:
                why = f"a pending finding ({held}) already proposes it"
            if excludes and not why and (study["event"], tag, name) not in done:
                if value != old:
                    row["proposed"] = value
                    ops.append({"op": "set", "file": "config/priors.yaml", "path": f"{path}.{name}", "value": value,
                                "old": old})
                    if name == "runup":
                        post_runup = post
                else:
                    row["not_proposed"] = "moved toward the data, it rounds to the prior"
            elif why:
                row["not_proposed"] = why
            elif not excludes:
                row["not_proposed"] = "the interval holds the prior"
            else:
                row["not_proposed"] = "proposed in an earlier update"
            rows[name] = row
        if not ops:
            continue
        n_eff = float(ru["n_eff"])
        pk, pb = desc.get("peak") or {}, desc.get("peak_bin") or {}
        changed = ", ".join(f"{o['path'].rsplit('.', 1)[-1]} {o['old']} to {o['value']}" for o in ops)
        out.append(_finding(
            "event_study",
            f"{study.get('name') or study['event']}: {tag.replace('_', ' ')} peaked {math.expm1(pk.get('mean', 0)):+.0%} "
            f"on day {pb.get('median', float('nan')):g} (prior {math.expm1(prior_eff['runup']):+.0%} on day "
            f"{p.peak_days:g})",
            f"Measured on {ru['n']} houses ({n_eff:.1f} effective; one event, so the houses replicate the market's "
            f"noise, not the event) against level {es.CONTROL_MIN_LEVEL}+ trade goods with no event tag, bins "
            f"{t['window'][0]} to {last} around the start. The profile fitted to each house gives runup "
            f"{ru['point']:+.2f} ({ru['lo']:+.2f} to {ru['hi']:+.2f}), lead {m.get('lead_days', {}).get('point', float('nan')):g} "
            f"days, peak day {m.get('peak_days', {}).get('point', float('nan')):g}, decay "
            f"{math.exp(m['decay_days']['point']) if 'decay_days' in m else float('nan'):.0f} days. Only the parameters whose 90% interval "
            f"excludes the prior are proposed, each moved toward the measurement by at most half (weight "
            f"sd^2 / (2 sd^2 + se^2)): {changed}.",
            {"event": study["event"], "tag": tag, "houses": int(ru["n"]), "n_eff": round(n_eff, 1),
             "rho": round(float(res["rho"]), 2) if math.isfinite(res["rho"]) else None,
             "goods_per_house": int(np.median(list(res["n_items"].values()))),
             "control_goods_per_house": int(np.median(list(study["control_n"].values()))),
             "window_bins": list(t["window"]), "base_bins": list(study["base_bins"]),
             "peak_log": round(float(pk.get("mean", float("nan"))), 3),
             "peak_lo90": round(float(pk.get("lo_deff", float("nan"))), 3),
             "peak_hi90": round(float(pk.get("hi_deff", float("nan"))), 3),
             "peak_bin_median": pb.get("median"), "emphasis": emph, "params": rows,
             "method": "src/wowgold/event_study.py"},
            ops, min(0.7, 0.25 + 0.05 * n_eff), "high" if any(o["path"].endswith("runup") for o in ops) else "medium"))
    return out


def find_event_studies(store, calendar: Calendar, priors: Priors, universe: Universe, meta: dict, now: datetime,
                       houses: list[int] | None = None, updates_dir: Path | None = None,
                       lookback_days: int = EVENT_STUDY_LOOKBACK_DAYS, after_peak: int = 2,
                       events: list[str] | None = None) -> list[dict]:
    """After an event: measure each tag's response on every Normal house (src/wowgold/event_study.py, the method of
    research/studies/2026-12-14-raid-unlock-event.md) and propose the profile parameters the data reject.

    Every dated event of the calendar that started in the last `lookback_days` days is read; a tag once its window
    has closed (event_study.tag_window_close: the decay, the prior's or the fitted one, plus a margin; red team of
    Dec 15, R8): one event is proposed once per parameter, so the reading must be the full one. The pre-window comes
    from the hourly API rows (the data branch keeps 30 days), from the API's daily rows where those are gone; never
    from Auctionator scans."""
    from . import event_study as es

    out: list[dict] = []
    if store is None:
        return out
    houses = [int(h) for h in (houses or [114])]
    end = pd.Timestamp(now)
    done = _studied_params(updates_dir) if updates_dir else set()
    pending = _pending_paths(updates_dir) if updates_dir else {}
    meta = meta or {}
    stack = {int(i): bool(m.get("stackable", True)) for i, m in meta.items()}
    cache: dict[int, set] = {}

    def tags_of(i):
        if i not in cache:
            cache[i] = set(universe.tags_for(int(i), meta)) if universe is not None else set()
        return cache[i]

    for e in calendar.occurrences(now - timedelta(days=lookback_days), now, include_recurring=False):
        if events is not None and e.id not in events:
            continue
        profiles = es._event_profiles(priors, e)
        if not profiles or e.start > now:
            continue
        start = pd.Timestamp(e.start)
        first = min(-12, int(math.floor(min(p.peak_days - p.lead_days for p in profiles.values()))) - 3)
        panel = es.load_panel_store(store, houses, start, first, end)
        daily = {h: store.load_daily(h, months=3) for h in houses}   # the pre-window where hourly rows are gone
        st = es.study_event(panel, e, calendar, priors, tags_of, meta, stack, end, daily=daily, after_peak=after_peak)
        st["name"] = e.short or e.name.split(" - ")[0]
        if not st.get("tags"):
            continue
        out += event_study_proposals(st, priors, e.type, done, pending)
    return out


def forecast_day_blocks(per_day: pd.Series, h_days: float, level: float = 0.9) -> dict:
    """The mean of a horizon's per-forecast-day errors and a `level` interval for it that counts how many
    independent observations the days hold (REDTEAM 2026-12-14b, F2).

    Forecasts made on consecutive days at horizon h share h - 1 days of the same market path, and the day errors were
    autocorrelated even at +1 day (lag-1 +0.47 to +0.65 on the data branch, Dec 14, 2026). So the days are cut into
    blocks of ceil(h) consecutive calendar days from the first forecast day (a day with no forecast leaves its slot
    empty), each block's days averaged, and the t-interval taken over the block means; when those are still
    positively autocorrelated at lag 1, their count is cut to the effective n = B (1 - rho) / (1 + rho) (never above
    B, at least 1) and the t-quantile reads df = n_eff - 1. `per_day`: index 'YYYY-MM-DD', the day's median error.
    Returns {mean, lo, hi, days, blocks, block_days, rho, n_eff}; lo / hi None under two blocks."""
    from .research_stats import t_ppf

    d = per_day.dropna().sort_index()
    k = max(1, int(math.ceil(float(h_days) - 1e-9)))
    out = {"mean": float(d.mean()) if len(d) else float("nan"), "lo": None, "hi": None, "days": int(len(d)),
           "blocks": 0, "block_days": k, "rho": None, "n_eff": 0.0}
    if d.empty:
        return out
    t = pd.to_datetime(pd.Index(d.index.astype(str)))
    slot = ((t - t.min()).days // k).to_numpy()
    blocks = d.groupby(slot).mean()
    out["mean"] = float(blocks.mean())        # one center: the gate, the interval and the patch all read it
    B = len(blocks)
    out["blocks"] = B
    out["n_eff"] = float(B)
    if B < 2:
        return out
    v = blocks.to_numpy(float)
    rho = 0.0
    if B >= 3 and float(np.var(v)) > 0:
        c = v - v.mean()
        rho = float(np.dot(c[1:], c[:-1]) / np.dot(c, c))
        out["rho"] = round(rho, 3)
    n_eff = B * (1 - rho) / (1 + rho) if rho > 0 else float(B)
    n_eff = min(float(B), max(1.0, n_eff))
    out["n_eff"] = round(n_eff, 2)
    if n_eff < 2:
        return out
    hw = t_ppf(0.5 + level / 2, max(1, int(math.floor(n_eff)) - 1)) * float(v.std(ddof=1)) / math.sqrt(n_eff)
    out["lo"], out["hi"] = out["mean"] - hw, out["mean"] + hw
    return out


def find_forecast_bias(store, min_n: int = 30, min_days: int = 7, day_boundary_hour: int = 10,
                       min_blocks: int = 3) -> list[dict]:
    """A horizon whose forecasts run steadily low or high: the mean of the per-forecast-day median errors (taken by
    blocks of the horizon's length) at least 0.08 (log) from zero and its 90% interval clear of zero, on at least
    `min_days` forecast days that make at least `min_blocks` blocks (forecast_day_blocks).

    The forecasts of one day share that day's market move: a thousand items on two days are two observations. Before
    Dec 14, 2026 this counted rows (`min_n` only) and took its confidence from them, so the 14-day forecasts of three
    days whose targets all fell in the raid fortnight (made Nov 28-30, targets Dec 12-14) read "14-day forecasts run 9%
    low" at confidence 0.8 (R20261213-1946-01; research/studies/2026-12-14-forecast-calibration.md). Until the red
    team's F2 and F3 (2026-12-14-redteam-hold-sell.md) the days were then counted as independent although h-day
    forecasts of consecutive days overlap, and the size gate read the median of the days while the interval was
    around their mean (and called "the 90% range of the daily errors"); now one center, the mean, with the blocks."""
    scores = store.read_scores(months=3)
    if len(scores) < min_n:
        return []
    df = pd.DataFrame(scores)
    if not {"log_err", "made", "h_days"} <= set(df.columns):
        return []
    df["log_err"] = pd.to_numeric(df["log_err"], errors="coerce")
    df = df.dropna(subset=["log_err", "made", "h_days"])
    made = pd.to_datetime(df["made"].astype(str), utc=True, errors="coerce")
    df = df.assign(day=(made - pd.Timedelta(hours=day_boundary_hour)).dt.strftime("%Y-%m-%d")).dropna(subset=["day"])
    out = []
    for h, g in df.groupby("h_days"):
        if len(g) < min_n:
            continue
        per_day = g.groupby("day")["log_err"].median()
        days = len(per_day)
        if days < max(min_days, 2):
            continue
        st = forecast_day_blocks(per_day, float(h))
        if st["blocks"] < max(min_blocks, 2) or st["lo"] is None:
            continue
        bias, lo, hi = st["mean"], st["lo"], st["hi"]
        cover = float(g["covered"].astype(bool).mean()) if "covered" in g else float("nan")
        if abs(bias) >= 0.08 and (lo > 0 or hi < 0):
            out.append(_finding(
                "forecast_bias", f"{h:g}-day forecasts run {'low' if bias > 0 else 'high'} by {abs(math.expm1(bias)):.0%}",
                f"The median error of each forecast day over {days} days ({len(g)} scored forecasts), averaged in "
                f"{st['blocks']} blocks of {st['block_days']} days (overlapping forecasts share a market path; about "
                f"{st['n_eff']:g} independent): mean {bias:+.3f} log, 90% interval of that mean {lo:+.3f} to {hi:+.3f}. "
                f"{cover:.0%} landed inside the 10-90% band (target: 80%). Accepting adds a correction to the "
                "default drift.",
                {"h_days": h, "n": len(g), "days": days, "mean_log_err": round(bias, 4),
                 "median_day_log_err": round(float(per_day.median()), 4),
                 "mean_range": [round(lo, 4), round(hi, 4)], "blocks": st["blocks"], "block_days": st["block_days"],
                 "n_eff": st["n_eff"], "rho": st["rho"], "coverage": round(cover, 3)},
                [{"op": "set", "file": "config/priors.yaml", "path": "lifecycle_drift_per_week.default",
                  "value": round(bias / max(h, 1) * 7 * 0.5, 4), "old": None}],
                min(0.8, 0.3 + st["n_eff"] / 30), "medium"))
    return out


def find_market_drift(daily: pd.DataFrame, settings, meta: dict | None = None) -> list[dict]:
    """Forecasts ignore the market-wide trend until 8 days of hourly API data exist. When the index from Auctionator
    scans shows a clear trend, offer to use it now."""
    from .analytics import commodity_ids, index_drift_per_week, market_index

    if settings.get("forecast.drift_from_backfill", False) or daily is None or daily.empty:
        return []
    eligible = commodity_ids(meta)
    if index_drift_per_week(market_index(daily, eligible=eligible)) is not None:  # hourly days already drive it
        return []
    ix = market_index(daily, include_backfill=True, eligible=eligible)
    drift = index_drift_per_week(ix)
    if drift is None or abs(drift) < 0.02:
        return []
    first, last = ix.iloc[0], ix.iloc[-1]
    recent = ix[pd.to_datetime(ix["day"]) >= pd.to_datetime(ix["day"]).max() - pd.Timedelta(days=14)]
    span = max(1.0, (pd.Timestamp(recent["day"].iloc[-1]) - pd.Timestamp(recent["day"].iloc[0])).days / 7)
    weekly = math.expm1(math.log(recent["index"].iloc[-1] / recent["index"].iloc[0]) / span)  # the index itself
    return [_finding(
        "market_drift", f"Market drift from your Auctionator scans: forecasts would add {drift:+.1%} a week",
        f"The market index (the {int(last['n_items'])} most-listed trade goods and consumables, scans that covered at least half of them) went "
        f"from 100 on {first['day']} to {last['index']:.0f} on {last['day']}, about {weekly:+.0%} a week lately. "
        "Forecasts add half of the market's trend (capped at -5%..+3% a week) but only from hourly API days, so today "
        "they assume a flat market. Accepting uses the scan-based index until the API takes over.",
        {"index": [{"day": str(r.day), "index": float(r.index), "n": int(r.n_items)} for r in recent.itertuples()],
         "drift_week": round(drift, 4)},
        [{"op": "set", "file": "config/settings.yaml", "path": "forecast.drift_from_backfill", "value": True, "old": False}],
        min(0.7, 0.3 + 0.05 * len(recent)), "medium")]


def find_track_record(paper_summary: dict, settings) -> list[dict]:
    out = []
    by = (paper_summary or {}).get("by_kind") or {}
    sw = by.get("swing") or {}
    if (sw.get("closed") or 0) >= 15 and sw.get("hit_rate") is not None:
        hr = sw["hit_rate"]
        cur = float(settings.get("bets.sell_band_quantile", 0.6))
        if hr < 0.3:
            out.append(_finding("track_record", f"Swing bets hit their target only {hr:.0%} of the time",
                                "Targets look too ambitious. Accepting lowers the swing sell target toward the median.",
                                sw, [{"op": "set", "file": "config/settings.yaml", "path": "bets.sell_band_quantile",
                                      "value": round(max(0.5, cur - 0.05), 2), "old": cur}], 0.6, "medium"))
        elif hr > 0.75:
            out.append(_finding("track_record", f"Swing bets hit {hr:.0%} of targets: room to aim higher",
                                "Accepting raises the swing sell target a notch.",
                                sw, [{"op": "set", "file": "config/settings.yaml", "path": "bets.sell_band_quantile",
                                      "value": round(min(0.8, cur + 0.05), 2), "old": cur}], 0.5, "low"))
    return out


def find_lab_promotions(lab: dict | None) -> list[dict]:
    """The Gurubashi Arena's Gladiators: challengers whose record since they were first crowned (days they hadn't seen
    when they were picked) beats the murlocs. Accepting hires one: its picks become wagers with a stake of the War
    Chest. Hired ones whose record since hiring falls under the murlocs' median are proposed for release."""
    if not lab or lab.get("status") != "open":
        return []
    out = []
    hired = {int(p["id"]): p for p in lab.get("promoted") or [] if p.get("id") is not None}
    for g in lab.get("gladiators") or []:
        if g["id"] in hired:
            continue
        margin = float(g["fit_since"]) - float(g["bar"])
        conf = min(0.8, 0.4 + 0.1 * margin + 0.01 * int(g["trades"]))
        ret = g.get("ret_since")
        made = f", {ret:+.1%} of its imaginary gold" if isinstance(ret, (int, float)) else ""
        # Arena v2: fit_since is ln(e) of its forward test, bar is ln(1/alpha): the evidence it needed
        odds, need = math.exp(min(float(g["fit_since"]), 50.0)), math.exp(min(float(g["bar"]), 50.0))
        out.append(_finding(
            "lab_promote", f"Hire Gladiator {g['name']}: its picks passed a {g['days']}-day forward test",
            f"{g['desc']} After it was picked on {g['since']}, the arena kept testing it on days it had never seen: "
            f"{g['trades']} closed trades in {g['days']} days{made}. The evidence against luck reached {odds:,.0f} to 1 "
            f"(it needed {need:,.0f} to 1). Hiring it gives its picks a stake of your War Chest, sized by its record "
            "and still inside the play-money caps. You can release it at any time.",
            {k: g.get(k) for k in ("id", "name", "family", "since", "days", "fit_since", "bar", "ret_since", "trades")},
            [{"op": "lab_promote", "file": "config/lab.yaml",
              "gladiator": {"id": int(g["id"]), "name": g["name"], "since": g["since"], "g": g["g"]}}],
            conf, "medium"))
    for h in lab.get("hired") or []:
        if h.get("status") == "release":
            out.append(_finding(
                "lab_release", f"Release Gladiator {h['name']}: under the murlocs' median since you hired it",
                f"Since {h.get('hired')} its score against its twins was {h.get('fit_since', 0):+.2f}, under the "
                f"challengers' median of {h.get('bar', 0):+.2f}: its picks lost their edge. Releasing it stops its wagers.",
                {k: h.get(k) for k in ("id", "name", "hired", "days", "fit_since", "bar", "ret_since")},
                [{"op": "lab_release", "file": "config/lab.yaml", "id": int(h["id"])}], 0.6, "medium"))
    return out


def _model_refit(store, now: datetime) -> dict | None:
    """When the live odds check says the wager chances drifted from what happened, propose refitting the model
    (calibrate.find_refit; the owner decides)."""
    if store is None:
        return None
    try:
        from .calibrate import find_refit
        odds = ((store.read_json("state/wagers.json", {}) or {}).get("war_chest") or {}).get("odds_check")
        f = find_refit(odds, now)
    except Exception:    # a research update never fails on this check
        return None
    if not f:
        return None
    return _finding(f["type"], f["title"], f["summary"], f.get("evidence") or {}, f.get("patch") or [],
                    float(f.get("confidence") or 0.5), f.get("impact") or "medium")


YIELD_WORDS = {"nodes_per_10min": "herb nodes per 10 minutes", "herbs_per_node": "herbs a node",
               "skins_per_10min": "skins per 10 minutes", "leather_per_skin": "leather a skin"}


def find_measured_yields(stats: dict | None) -> list[dict]:
    """His own gathering against the assumed yields (farming.yield_stats over the addon's loot log). A measurement is
    put to the owner only once its activity has farming.MIN_SESSIONS sessions and the assumed value lies outside the
    measurement's 90% range; accepting writes his number into config/gathering.yaml (`yields`, or a scarce
    material's `rate`). Until then the plan keeps the assumed numbers and only shows his beside them. Fishing's pace
    is left out: the fishing plan already uses his own (catch_stats)."""
    out = []
    for c in (stats or {}).get("compare") or []:
        field = c.get("field")
        if field not in YIELD_WORDS or not c.get("enough") or not c.get("differs") or c.get("measured") is None:
            continue
        new = round(float(c["measured"]), 2)
        lo, hi = c["range"]
        n = int(c.get("sessions") or 0)
        out.append(_finding(
            "measured_yield", f"Your own {YIELD_WORDS[field]}: {new:g}, not the assumed {c['assumed']:g}",
            f"Measured from your own loot log over {n} sessions: {new:g} {YIELD_WORDS[field]} (90% range {lo:g} to "
            f"{hi:g}), where config/gathering.yaml assumes {c['assumed']:g}. Accepting makes the farming loops count "
            "your number instead of the estimate.",
            {k: c.get(k) for k in ("activity", "field", "assumed", "measured", "range", "sessions")},
            [{"op": "gathering_yield", "file": "config/gathering.yaml", "field": field, "value": new, "old": c["assumed"]}],
            0.7 if n >= 10 else 0.5, "medium"))
    for c in (stats or {}).get("scarce") or []:
        if not c.get("enough") or not c.get("differs") or c.get("rate") is None:
            continue
        lo, hi = c["range"]
        rate = round(float(c["rate"]), 3)
        out.append(_finding(
            "measured_yield", f"{c['name']} dropped from {rate:.1%} of your windows, not the assumed {float(c['assumed']):.0%}",
            f"Measured from your own loot log: {c['drops']} of {c['windows']} {c['activity']} windows that could hold it, "
            f"over {c['sessions']} sessions (90% range {lo:.1%} to {hi:.1%}). Accepting sets its rate in "
            "config/gathering.yaml, so the bonus a node or a skin is worth counts your number.",
            {k: c.get(k) for k in ("name", "activity", "windows", "drops", "rate", "range", "sessions", "assumed")},
            [{"op": "gathering_set", "file": "config/gathering.yaml", "name": c["name"], "field": "rate", "value": rate}],
            0.6 if c["sessions"] >= 10 else 0.4, "low"))
    return out


def _measured_yields(ctx: dict) -> list[dict]:
    """find_measured_yields on the loot log in the store, priced at the view (no log, no finding)."""
    store, paths = ctx.get("store"), ctx.get("paths")
    if store is None or paths is None:
        return []
    from . import farming, ledger

    loot = ledger.load_income(store, "loot")
    if loot.empty:
        return []
    cfg = farming.load_gathering(paths.config / "gathering.yaml")
    cut = float(ctx["settings"].get("game.fees.faction_cut", 0.05))
    return find_measured_yields(farming.yield_stats(loot, ctx.get("view"), ctx.get("meta") or {}, cfg, cut, ctx.get("now")))


def find_calendar_checks(calendar: Calendar, now: datetime) -> list[dict]:
    out = []
    for e in calendar.upcoming(now, days=21):
        if e.confidence in ("unconfirmed", "estimated", "announced"):
            out.append(_finding("calendar_check", f"Confirm: {e.name} ({e.start:%b %d})",
                                f"Confidence is '{e.confidence}'. A Claude session can verify it against Blizzard news; "
                                "accepting marks it confirmed.",
                                {"event": e.id, "start": e.start.isoformat()},
                                [{"op": "calendar_set", "id": e.id, "field": "confidence", "value": "confirmed"}], 0.3, "low"))
    return out


def find_cap_pressure(view: pd.DataFrame) -> list[dict]:
    out = []
    if view is None or view.empty:
        return out
    for item, r in view.iterrows():
        cap = r.get("cap")
        if cap and not pd.isna(cap) and float(r["mkt"]) >= 0.6 * float(cap):
            out.append(_finding("cap_pressure", f"{r['name']} is at {float(r['mkt']) / float(cap):.0%} of its Black Market cap",
                                "Upside from here is limited; Mister Graphed will sell unlimited at the cap. Hold only for a quick spike.",
                                {"item": int(item), "mkt": float(r["mkt"]), "cap": float(cap)}, [], 0.7, "medium"))
    return out


NEWS_ECONOMY_WORDS = ("auction", "hotfix", "profession", "gold", "deposit", "black market", "raid", "ban", "vendor",
                      "price", "economy", "patch notes", "recipe", "drop rate", "respawn", "herb", "ore", "flask",
                      "resistance", "darkmoon", "winter veil", "hardcore", "roadmap", "maintenance")


import re as _re

# whole words only: "ore" must not match inside "forever"
_ECON_RE = _re.compile(r"\b(" + "|".join(_re.escape(w) for w in NEWS_ECONOMY_WORDS) + r")(e?s)?\b")


def parse_feed(xml_text: str) -> list[dict]:
    """RSS 2.0 or Atom -> [{title, link, published, summary}]. Tolerates namespaces and missing fields. `summary` is
    the post's text (description / content / summary) with the HTML tags turned into line breaks."""
    import html as _html
    import xml.etree.ElementTree as ET

    try:
        root = ET.fromstring(xml_text)
    except ET.ParseError:
        return []
    out = []
    for el in root.iter():
        tag = el.tag.split("}")[-1]
        if tag not in ("item", "entry"):
            continue
        rec = {"title": "", "link": "", "published": "", "summary": ""}
        for ch in el:
            t = ch.tag.split("}")[-1]
            if t == "title":
                rec["title"] = " ".join((ch.text or "").split())   # one line: a title can't add a checkbox
            elif t == "link":
                rec["link"] = (ch.get("href") or ch.text or "").strip() or rec["link"]
            elif t in ("pubDate", "published", "updated") and not rec["published"]:
                rec["published"] = (ch.text or "").strip()
            elif t in ("description", "content", "summary", "encoded") and len(ch.text or "") > len(rec["summary"]):
                body = _re.sub(r"<\s*(br|/li|/p|/h\d|/div|/tr)[^>]*>", "\n", ch.text or "", flags=_re.I)
                body = _html.unescape(_re.sub(r"<[^>]+>", " ", body))
                lines = [_re.sub(r"\s+", " ", x).strip() for x in body.split("\n")]
                rec["summary"] = "\n".join(x for x in lines if x)[:20000]
        if rec["title"]:
            out.append(rec)
    return out


# words that make a line of a post worth quoting as evidence (hotfix notes are mostly class tuning)
_LINE_RE = _re.compile(r"\b(" + "|".join(_re.escape(w) for w in NEWS_ECONOMY_WORDS + (
    "spawn", "respawn", "drop", "drops", "dungeon", "loot", "merchant", "sell", "sold", "cooldown", "reagent", "craft",
    "crafting", "stack", "mail", "bank", "bag", "seed", "transmute", "fishing", "skinning", "herbalism", "mining",
    "cooking", "tailoring", "alchemy", "enchanting", "leatherworking", "blacksmithing", "engineering", "bind-on-pickup",
    "soulbound", "copper", "silver", "reputation")) + r")(e?s)?\b", _re.I)


def find_news(settings, store, fetch=None, max_items: int = 10) -> list[dict]:
    """New posts from the feeds in settings research.news_feeds whose titles mention Forever and an economy word.
    Nothing is patched: these are prompts for a Claude session (or you) to read and turn into real findings.

    A feed is a URL, or {url, forever_only, all_posts, match_summary, words}: `forever_only` drops the "mentions
    Forever" test (a Forever tag feed), `all_posts` drops the economy-word test too (the hotfix thread: every post
    matters), `match_summary` looks for both in the post text as well as the title (the blue tracker), `words`
    replaces the economy words (e.g. API changes). Economy lines from the post text become the evidence. Feeds that
    can't be read, or parse to no posts at all (a dead feed that still answers), are reported, never silent; each
    feed's status is kept in state/news_feeds.json."""
    import xml.etree.ElementTree as ET

    feeds = settings.get("research.news_feeds", []) or []
    if not feeds:
        return []
    must = [w.lower() for w in (settings.get("research.news_must_mention", ["forever"]) or [])]
    if fetch is None:
        import requests

        def fetch(url):
            r = requests.get(url, timeout=(10, 30), headers={"User-Agent": "goblin-ledger news (github.com/poetac/wowgold)"})
            r.raise_for_status()
            return r.text
    seen = store.read_json("state/news_seen.json", {}) or {}
    status = store.read_json("state/news_feeds.json", {}) or {}
    now = datetime.now(timezone.utc).isoformat(timespec="seconds")
    hits, errors, empty = [], [], []
    for spec in feeds:
        f = spec if isinstance(spec, dict) else {"url": spec}
        url = str(f.get("url") or "")
        if not url:
            continue
        words = _re.compile(r"\b(" + "|".join(_re.escape(str(w)) for w in f["words"]) + r")", _re.I) if f.get("words") else _ECON_RE
        try:
            text = fetch(url)
            items = parse_feed(text)
        except Exception as exc:  # a dead feed must never break the update
            errors.append(f"{url}: {exc.__class__.__name__}")
            status[url] = {"status": "error", "error": exc.__class__.__name__, "checked": now}
            continue
        if not items:
            try:
                ET.fromstring(text)
                kind = "empty"
            except ET.ParseError:
                kind = "unreadable"
            (empty if kind == "empty" else errors).append(f"{url}: {'no posts' if kind == 'empty' else 'not RSS/Atom'}")
            status[url] = {"status": kind, "items": 0, "checked": now}
            continue
        status[url] = {"status": "ok", "items": len(items), "checked": now}
        for it in items:
            key = it["link"] or it["title"]
            t = it["title"].lower()
            hay = (t + "\n" + it.get("summary", "").lower()) if f.get("match_summary") else t
            if key in seen:
                continue
            if must and not f.get("forever_only") and not any(m in hay for m in must):
                continue
            # a Forever-only or mixed feed may also show its economy relevance in the post text (broader words)
            body = it.get("summary", "") if (f.get("forever_only") or f.get("match_summary")) and not f.get("words") else ""
            if not f.get("all_posts") and not words.search(hay) and not (body and _LINE_RE.search(body)):
                continue
            seen[key] = now
            lines = [x[:200] for x in (it.get("summary") or "").split("\n") if _LINE_RE.search(x) and len(x) > 12][:8]
            hits.append({**it, "feed": url, "lines": lines})
    if len(seen) > 2000:  # keep the state file small
        seen = dict(sorted(seen.items(), key=lambda kv: kv[1])[-1500:])
    store.write_json("state/news_seen.json", seen)
    store.write_json("state/news_feeds.json", status)
    out = [_finding("news", f"News to review: {h['title'][:110]}",
                    "A post that may change the economy (hotfix, profession, AH or raid change). Read it; if it changes "
                    "an assumption, a session turns it into an external finding with a patch. Accepting this does nothing.",
                    {"link": h["link"], "published": h["published"], "feed": h["feed"], "lines": h["lines"]},
                    [{"op": "note", "text": h["link"]}], 0.3, "review") for h in hits[:max_items]]
    if errors:
        out.append(_finding("news", f"{len(errors)} news feeds could not be read",
                            "Check the URLs in config/settings.yaml research.news_feeds.", {"errors": errors[:10]},
                            [{"op": "note", "text": "fix news feed URLs"}], 0.3, "low"))
    if empty:
        out.append(_finding("news", f"{len(empty)} news feeds returned no posts",
                            "They answer but list nothing (a moved or dead feed looks like this). Check the URLs in "
                            "config/settings.yaml research.news_feeds.", {"feeds": empty[:10]},
                            [{"op": "note", "text": "replace empty news feeds"}], 0.3, "low"))
    return out


# ------------------------------------------------------------------------------ run/apply
def run_update(ctx: dict, trigger: str = "manual") -> Path:
    """ctx keys: paths, settings, view, hourly, daily, calendar, priors, universe, unresolved, recipes, meta,
    paper_summary, store, now."""
    now: datetime = ctx["now"]
    findings: list[dict] = []
    findings += find_runup_checks(ctx["view"], ctx["hourly"], ctx["calendar"], ctx["priors"], now)
    # each event's tags measured on every Normal house once its window closed (event_study.py)
    if ctx.get("event_studies", True):
        try:
            findings += find_event_studies(ctx.get("store"), ctx["calendar"], ctx["priors"], ctx.get("universe"),
                                           ctx.get("meta") or {}, now, houses=ctx["settings"].get("game.houses.hourly"),
                                           updates_dir=ctx["paths"].research / "updates")
        except Exception as exc:  # noqa: BLE001 (a measurement that cannot run must not stop the update)
            print(f"event studies skipped: {type(exc).__name__}: {exc}")
    # unannounced shocks: goods moving at the same hour on most Normal houses, proposed as calendar entries (shocks.py)
    if ctx.get("market_shocks", True):
        try:
            findings += __import__("wowgold.shocks", fromlist=["find_market_shocks"]).find_market_shocks(ctx)
        except Exception as exc:  # noqa: BLE001 (a measurement that cannot run must not stop the update)
            print(f"market shocks skipped: {type(exc).__name__}: {exc}")
    findings += find_forecast_bias(ctx["store"])
    findings += find_market_drift(ctx.get("daily"), ctx["settings"], ctx.get("meta"))
    findings += find_track_record(ctx.get("paper_summary") or {}, ctx["settings"])
    vendor = ctx["store"].read_json("static/vendor_prices.json", {}) or {}
    cooldown = int(ctx["settings"].get("research.ignored_cooldown_days", 14))
    findings += find_new_movers(ctx["view"], ctx["universe"], vendor=vendor,
                                known=asked_adds(ctx["paths"].research / "updates", ctx["paths"].research / "decisions.jsonl")
                                | added_names(ctx.get("external") or []),
                                skip_prefixes=ctx["settings"].get("research.scout_skip_prefixes", []) or [])
    # Goods and changes Classic never had (forever_watch.py): a lower bar than the scouting report, first listings,
    # new client builds, renamed Classic items, test builds. Names the scouting report just proposed are not repeated.
    if ctx.get("forever_watch", True):
        from . import forever_watch

        findings += forever_watch.find_all(
            ctx, known=asked_adds(ctx["paths"].research / "updates", ctx["paths"].research / "decisions.jsonl")
            | added_names(ctx.get("external") or []) | added_names(findings), vendor=vendor,
            skip_prefixes=ctx["settings"].get("research.scout_skip_prefixes", []) or [])
    findings += find_derived_tags(ctx.get("recipes") or [], ctx["universe"], ctx["meta"], vendor=vendor,
                                  declined=declined_tags(ctx["paths"].research / "decisions.jsonl"),
                                  inherited=inherited_tags(ctx["paths"].research / "decisions.jsonl"))
    findings += find_cap_pressure(ctx["view"])
    findings += find_lab_promotions(ctx.get("lab"))
    refit = _model_refit(ctx.get("store"), now)
    if refit:
        findings.append(refit)
    findings += find_calendar_checks(ctx["calendar"], now)
    # the hour the Hardcore houses opened, as the collector saw it (hardcore.py): the calendar's date, for the owner
    if ctx.get("hardcore_launch", True):
        try:
            from . import hardcore

            findings += hardcore.find_launch(ctx)
        except Exception as exc:  # noqa: BLE001 (a watch file that cannot be read must not stop the update)
            print(f"hardcore launch skipped: {type(exc).__name__}: {exc}")
    findings += _measured_yields(ctx)
    findings += __import__("wowgold.research_costpush", fromlist=["find_cost_push"]).find_cost_push(ctx)
    # the lifecycle drifts of priors.yaml against what each tag's goods did on the API's days (tag_drift.py, test D1)
    if ctx.get("tag_drift", True):
        try:
            findings += __import__("wowgold.tag_drift", fromlist=["find_tag_drift"]).find_tag_drift(ctx)
        except Exception as exc:  # noqa: BLE001 (a measurement that cannot run must not stop the update)
            print(f"tag drift skipped: {type(exc).__name__}: {exc}")
    # Until Forever's new items have names (API or the addon's client lookup), "unresolved" mostly means "not named
    # yet", and removing those curated names would throw away the Forever-specific universe.
    view = ctx.get("view")
    unnamed = int((~view["named"].astype(bool)).sum()) if view is not None and not view.empty and "named" in view else 0
    if unnamed <= 25:
        findings += find_unresolved(ctx.get("unresolved") or [])
    if ctx.get("news", True):
        findings += find_news(ctx["settings"], ctx["store"])
    for f in ctx.get("external") or []:
        findings.append({**f, "type": "external", "status": "pending"})
    min_conf = float(ctx["settings"].get("research.min_confidence_to_propose", 0.3))
    findings = [f for f in findings if f["confidence"] >= min_conf]
    # don't ask again about a change that is still waiting for a decision in an earlier update
    pending = _pending_patches(ctx["paths"].research / "updates")
    recent = _recently_ignored(ctx["paths"].research / "updates", now, days=cooldown)
    findings = [f for f in findings if f.get("type") == "external" or _patch_key(f) not in pending | recent]
    stamp = now.strftime("%Y%m%d-%H%M")
    for i, f in enumerate(findings, 1):
        f["id"] = f"R{stamp}-{i:02d}"
    doc = {"created": now.isoformat(), "trigger": trigger, "data_as_of": ctx.get("data_as_of"), "findings": findings}
    out = ctx["paths"].research / "updates" / f"{stamp}.yaml"
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open("w", encoding="utf-8") as fh:
        _yaml.dump(doc, fh)
    return out


def _patch_key(f: dict) -> str:
    return json.dumps(f.get("patch") or [], sort_keys=True, default=str)


def _recently_ignored(updates_dir: Path, now: datetime, days: int = 14) -> set[str]:
    """Patches the owner ignored in the last `days` days: a data finding isn't asked again that soon."""
    keys: set[str] = set()
    cutoff = now - pd.Timedelta(days=days)
    for p in sorted(updates_dir.glob("*.yaml")) if updates_dir.exists() else []:
        try:
            doc = _yaml.load(p.read_text(encoding="utf-8")) or {}
        except Exception:
            continue
        for f in doc.get("findings") or []:
            if f.get("status") != "ignored" or not f.get("patch") or not f.get("decided_at"):
                continue
            try:
                when = datetime.fromisoformat(str(f["decided_at"]))
            except ValueError:
                continue
            if when >= cutoff:
                keys.add(_patch_key(f))
    return keys


def _pending_patches(updates_dir: Path) -> set[str]:
    keys: set[str] = set()
    for p in sorted(updates_dir.glob("*.yaml")) if updates_dir.exists() else []:
        try:
            doc = _yaml.load(p.read_text(encoding="utf-8")) or {}
        except Exception:
            continue
        for f in doc.get("findings") or []:
            if f.get("status") == "pending" and f.get("patch"):
                keys.add(_patch_key(f))
    return keys


def pending_by_type(research_dir: Path, kind: str | None) -> list[dict]:
    """Findings still waiting for your decision, newest update first (all types when kind is None)."""
    out = []
    for p in sorted((research_dir / "updates").glob("*.yaml"), reverse=True) if (research_dir / "updates").exists() else []:
        try:
            doc = _yaml.load(p.read_text(encoding="utf-8")) or {}
        except Exception:
            continue
        for f in doc.get("findings") or []:
            if f.get("status") == "pending" and (kind is None or f.get("type") == kind):
                out.append(_plain(dict(f)))
    return out


def load_update(path: Path) -> dict:
    with Path(path).open("r", encoding="utf-8") as fh:
        return _yaml.load(fh)


def latest_update(research_dir: Path) -> Path | None:
    files = sorted((research_dir / "updates").glob("*.yaml"))
    return files[-1] if files else None


def apply_update(repo: Path, update_path: Path, accept: list[str], ignore: list[str] | None = None, reason: str = "",
                 decided_by: str = "you") -> dict:
    doc = load_update(update_path)
    accept = set(accept or [])
    ignore = set(ignore) if ignore is not None else {f["id"] for f in doc["findings"]} - accept
    now = datetime.now(timezone.utc).isoformat()
    applied, skipped, errors = [], [], []
    for f in doc["findings"]:
        if f.get("status") != "pending":
            continue
        if f["id"] in accept:
            snap = _config_snapshot(repo)   # a finding is all or nothing: a refused op undoes the ones before it
            try:
                for op in f.get("patch") or []:
                    _apply_op(repo, op)
                f["status"] = "accepted"
                applied.append(f["id"])
            except Exception as exc:
                _config_restore(repo, snap)
                f["status"] = "error"
                errors.append(f"{f['id']}: {exc}")
        elif f["id"] in ignore:
            f["status"] = "ignored"
            skipped.append(f["id"])
        else:
            continue
        f["decided_at"] = now
        rec = {"id": f["id"], "status": f["status"], "type": f["type"], "title": f["title"], "decided_at": now,
               "decided_by": decided_by, "reason": reason, "patch": f.get("patch") or [], "update": update_path.name}
        with (repo / "research" / "decisions.jsonl").open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(_plain(rec)) + "\n")
    with Path(update_path).open("w", encoding="utf-8") as fh:
        _yaml.dump(doc, fh)
    return {"applied": applied, "ignored": skipped, "errors": errors}


def _config_snapshot(repo: Path) -> dict[Path, bytes]:
    """Every file under config/ (about 80 KB), so a finding whose later op fails can be undone exactly."""
    d = Path(repo) / "config"
    return {p: p.read_bytes() for p in d.rglob("*") if p.is_file()} if d.exists() else {}


def _config_restore(repo: Path, snap: dict[Path, bytes]) -> None:
    d = Path(repo) / "config"
    for p in [p for p in d.rglob("*") if p.is_file()] if d.exists() else []:
        if p not in snap:
            p.unlink()                  # created by the failed finding (scout_wagers.yaml on its first wager)
    for p, b in snap.items():
        if not p.exists() or p.read_bytes() != b:
            p.write_bytes(b)


def _plain(o: Any) -> Any:
    if isinstance(o, dict):
        return {str(k): _plain(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)):
        return [_plain(v) for v in o]
    return o


def _load_rt(path: Path):
    with path.open("r", encoding="utf-8") as fh:
        return _cfg_yaml.load(fh)


def _dump_rt(path: Path, data) -> None:
    with path.open("w", encoding="utf-8") as fh:
        _cfg_yaml.dump(data, fh)


# ------------------------------------------------------------------------- what a patch may touch (F05)
# A finding's patch is applied when the owner taps accept on a phone or in the game, where only its title shows,
# and external findings come from web research that can be prompt-injected. So every op is checked: only these
# files, only paths inside config/, values of a sane type, and never the two rules that only the owner's own
# commands change (Rule 1 mount-first reserves, Rule 2 play money).
OPS = {"set", "universe_add", "universe_remove", "universe_tag", "calendar_set", "calendar_add", "lab_promote",
       "lab_release", "scout_add", "scout_set", "calendar_set_recurring", "gathering_set", "fishing_water",
       "fishing_set", "gathering_yield", "note"}
SET_FILES = {"config/priors.yaml", "config/calendar.yaml", "config/universe.yaml", "config/lab.yaml",
             "config/settings.yaml", "config/scout_wagers.yaml"}
OP_FILES = {"lab_promote": {"config/lab.yaml"}, "lab_release": {"config/lab.yaml"},
            "scout_add": {"config/scout_wagers.yaml"}, "scout_set": {"config/scout_wagers.yaml"},
            "gathering_set": {"config/gathering.yaml"}, "fishing_water": {"config/gathering.yaml"},
            "fishing_set": {"config/gathering.yaml"}, "gathering_yield": {"config/gathering.yaml"}}
PROTECTED_SETTINGS = ("capital.reserve_goals", "capital.play_money")
CALENDAR_FIELDS = {"confidence", "start", "end", "window_days", "notes", "name", "short", "type", "tags"}
RECURRING_FIELDS = {"rule", "confidence", "notes", "days", "weekday", "utc_hour", "name"}
RECURRING_RULES = {"first_monday", "monday_after_first_friday", "monday_after_first_saturday"}
GATHERING_FIELDS = {"rate", "rate_range", "max_char_level", "min_skill", "mob_levels", "from", "notes"}
# the assumed yields in config/gathering.yaml `yields` a measurement of his own may replace (find_measured_yields)
YIELD_FIELDS = {"herbs_per_node", "leather_per_skin", "nodes_per_10min", "skins_per_10min", "casts_per_10min"}
SCOUT_FIELDS = {"status", "buy_below_gold", "target_gold", "expected_gold", "peak", "by", "confidence", "max_qty", "why"}
# a fishing water (config/gathering.yaml fishing.waters): where, what skill it takes, and the share of landed casts
# each fish makes up
WATER_FIELDS = {"id", "zone", "where", "base", "levels", "min_skill", "clean_skill", "catch", "guarded", "night", "note",
                "travel", "confidence", "sources"}
FISHING_FIELDS = {"lures", "seasonal"}
_DOTTED = re.compile(r"^[A-Za-z0-9_-]+(\.[A-Za-z0-9_-]+)*$")
_IDENT = re.compile(r"^[A-Za-z0-9_-]{1,80}$")


def _scalar(v: Any) -> bool:
    return v is None or isinstance(v, (bool, int, float)) or (isinstance(v, str) and len(v) <= 500)


def _small(v: Any, depth: int = 0) -> bool:
    """Scalars, or small lists/maps of them (a tag profile), nothing deeper than three levels."""
    if _scalar(v):
        return True
    if depth >= 3:
        return False
    if isinstance(v, list):
        return len(v) <= 200 and all(_small(x, depth + 1) for x in v)
    if isinstance(v, dict):
        return len(v) <= 50 and all(isinstance(k, str) and _small(x, depth + 1) for k, x in v.items())
    return False


def validate_op(op: Any, repo: Path | None = None) -> str | None:
    """Why a patch op may not be applied, or None."""
    if not isinstance(op, dict):
        return "a patch op must be a mapping"
    kind = op.get("op")
    if kind not in OPS:
        return f"unknown op {kind!r}"
    f = op.get("file")
    allowed = SET_FILES if kind == "set" else OP_FILES.get(kind)
    if kind == "set" or f is not None:
        if allowed is None:
            return f"{kind} takes no file"
        if f not in allowed:
            return f"{kind} may only change {', '.join(sorted(allowed))}, not {f!r}"
        if repo is not None:
            target = (Path(repo) / f).resolve()
            if not str(target).startswith(str((Path(repo) / "config").resolve()) + os.sep):
                return f"{f!r} is outside config/"
    if kind == "set":
        path = op.get("path")
        if not isinstance(path, str) or not _DOTTED.match(path):
            return f"bad settings path {path!r}"
        # the rules themselves, anything inside them, and anything that holds them (`capital` would replace both)
        if f == "config/settings.yaml" and any(path == k or path.startswith(k + ".") or k.startswith(path + ".")
                                               for k in PROTECTED_SETTINGS):
            return (f"{path} is one of the owner's rules (mount first, play money): only `warchest`, `maxwager` and "
                    "`goal` commands change it")
        if "value" not in op or not _small(op["value"]):
            return "the value must be a number, text or a small list/map"
    elif kind in ("universe_add", "universe_remove", "universe_tag"):
        if kind == "universe_add":
            if not isinstance(op.get("line"), str) or not 0 < len(op["line"]) <= 300 or not _IDENT.match(str(op.get("group", ""))):
                return "universe_add needs a group id and an item line"
        elif not isinstance(op.get("name"), str) or not 0 < len(op["name"]) <= 120:
            return f"{kind} needs an item name"
        if kind == "universe_tag" and (not isinstance(op.get("add"), list) or not all(isinstance(t, str) and _IDENT.match(t) for t in op["add"])):
            return "universe_tag adds a list of tag names"
    elif kind == "calendar_set":
        if not _IDENT.match(str(op.get("id", ""))) or op.get("field") not in CALENDAR_FIELDS or not _small(op.get("value")):
            return f"calendar_set may change {', '.join(sorted(CALENDAR_FIELDS))} of an event"
    elif kind == "calendar_set_recurring":
        if not _IDENT.match(str(op.get("id", ""))) or op.get("field") not in RECURRING_FIELDS or not _scalar(op.get("value")):
            return f"calendar_set_recurring may change {', '.join(sorted(RECURRING_FIELDS))} of a recurring entry"
        if op["field"] == "rule" and op.get("value") not in RECURRING_RULES:
            return f"a recurring rule is one of {', '.join(sorted(RECURRING_RULES))}"
    elif kind == "gathering_set":
        if (not isinstance(op.get("name"), str) or not 0 < len(op["name"]) <= 120 or op.get("field") not in GATHERING_FIELDS
                or not _small(op.get("value"))):
            return f"gathering_set may change {', '.join(sorted(GATHERING_FIELDS))} of a scarce material, by name"
    elif kind == "gathering_yield":
        v = op.get("value")
        if (op.get("field") not in YIELD_FIELDS or not isinstance(v, (int, float)) or isinstance(v, bool)
                or not 0 < v <= 200):
            return f"gathering_yield sets one of {', '.join(sorted(YIELD_FIELDS))} to a number above 0 (200 at most)"
    elif kind == "fishing_water":
        w = op.get("water")
        if not isinstance(w, dict) or not _IDENT.match(str(w.get("id", ""))) or not _small(w) or set(w) - WATER_FIELDS:
            return f"fishing_water needs a water with an id and only {', '.join(sorted(WATER_FIELDS))}"
        catch = w.get("catch")
        if (not isinstance(w.get("zone"), str) or not isinstance(catch, dict) or not catch
                or not all(isinstance(k, str) and isinstance(v, (int, float)) and not isinstance(v, bool) and 0 < v <= 1
                           for k, v in catch.items()) or sum(catch.values()) > 1.0001):
            return "a water needs a zone and a catch: fish name -> its share of landed casts (shares add up to 1 at most)"
        for k in ("min_skill", "clean_skill"):
            if not isinstance(w.get(k), int) or isinstance(w.get(k), bool) or not 0 <= w[k] <= 600:
                return f"a water's {k} is a skill number"
        lv = w.get("levels")
        if lv is not None and not (isinstance(lv, list) and len(lv) == 2 and all(isinstance(x, int) and 1 <= x <= 70 for x in lv)):
            return "a water's levels are [lowest, highest]"
    elif kind == "fishing_set":
        v = op.get("value")
        if op.get("field") not in FISHING_FIELDS or not isinstance(v, list) or not _small(v) or not all(
                isinstance(x, dict) and isinstance(x.get("name"), str) for x in v):
            return f"fishing_set replaces {' or '.join(sorted(FISHING_FIELDS))} with a list of named entries"
    elif kind == "calendar_add":
        ev = op.get("event")
        if not isinstance(ev, dict) or not _IDENT.match(str(ev.get("id", ""))) or not ev.get("start") or not _small(ev):
            return "calendar_add needs an event with an id and a start"
    elif kind == "lab_promote":
        g = op.get("gladiator")
        if not isinstance(g, dict) or not isinstance(g.get("id"), int) or not _small(g):
            return "lab_promote needs a gladiator with a numeric id"
    elif kind == "lab_release":
        if not isinstance(op.get("id"), int):
            return "lab_release needs a numeric id"
    elif kind == "scout_add":
        w = op.get("wager")
        if not isinstance(w, dict) or not _IDENT.match(str(w.get("id", ""))) or not w.get("item") or not _small(w):
            return "scout_add needs a wager with an id and an item"
    elif kind == "scout_set":
        if not _IDENT.match(str(op.get("id", ""))) or op.get("field") not in SCOUT_FIELDS or not _scalar(op.get("value")):
            return f"scout_set may change {', '.join(sorted(SCOUT_FIELDS))}"
    elif kind == "note":
        if op.get("text") is not None and (not isinstance(op["text"], str) or len(op["text"]) > 500):
            return "a note is up to 500 characters of text"
    return None


EXTERNAL_IMPACTS = {"low", "medium", "high", "review"}


def validate_external(findings: Any, repo: Path | None = None) -> tuple[list[dict], list[str]]:
    """External findings (from a Claude session's web research) that are well-formed, and why the others aren't."""
    ok, problems = [], []
    if not isinstance(findings, list):
        return [], ["external findings must be a YAML list"]
    for i, f in enumerate(findings):
        where = f"#{i + 1}"
        if not isinstance(f, dict):
            problems.append(f"{where}: not a mapping")
            continue
        title, summary = f.get("title"), f.get("summary")
        if not isinstance(title, str) or not 0 < len(title) <= 200 or not isinstance(summary, str) or len(summary) > 4000:
            problems.append(f"{where}: needs a title (up to 200 characters) and a summary")
            continue
        conf = f.get("confidence")
        if not isinstance(conf, (int, float)) or isinstance(conf, bool) or not 0 <= conf <= 1:
            problems.append(f"{where} {title!r}: confidence must be between 0 and 1")
            continue
        if f.get("impact") not in EXTERNAL_IMPACTS:
            problems.append(f"{where} {title!r}: impact must be one of {', '.join(sorted(EXTERNAL_IMPACTS))}")
            continue
        patch = f.get("patch") or []
        bad = [r for r in (validate_op(op, repo) for op in (patch if isinstance(patch, list) else [None])) if r]
        if bad:
            problems.append(f"{where} {title!r}: " + "; ".join(bad))
            continue
        ok.append({"title": title, "summary": summary, "evidence": f.get("evidence") if _small(f.get("evidence")) else {},
                   "confidence": float(conf), "impact": f["impact"], "patch": patch})
    return ok, problems


def patch_summary(op: dict) -> str:
    """One plain line for a patch op, for every place the owner approves a finding (GitHub, Discord, the game)."""
    kind = op.get("op")
    short = lambda f: str(f or "").replace("config/", "").replace(".yaml", "")  # noqa: E731
    if kind == "set":
        old = op.get("old")
        return f"{short(op.get('file'))} {op.get('path')}: {'(unset)' if old is None else old} → {op.get('value')}"
    if kind == "universe_tag":
        return f"tag {op.get('name')}: + {', '.join(op.get('add') or [])}"
    if kind == "universe_add":
        return f"track {str(op.get('line', '')).split('|')[0].strip()} ({op.get('group')})"
    if kind == "universe_remove":
        return f"stop tracking {op.get('name')}"
    if kind == "calendar_set":
        return f"calendar {op.get('id')}: {op.get('field')} → {op.get('value')}"
    if kind == "calendar_add":
        ev = op.get("event") or {}
        return f"calendar: add {ev.get('name') or ev.get('id')} ({ev.get('start')})"
    if kind == "gathering_set":
        return f"gathering: {op.get('name')} {op.get('field')} → {op.get('value')}"
    if kind == "gathering_yield":
        return f"gathering yields: {op.get('field')} → {op.get('value')} (was {op.get('old')})"
    if kind == "fishing_water":
        w = op.get("water") or {}
        top = sorted((w.get("catch") or {}).items(), key=lambda kv: -kv[1])[:3]
        fish = ", ".join(f"{n} {round(100 * float(s))}%" for n, s in top)
        return (f"fishing water {w.get('zone')}{' (' + str(w['where']) + ')' if w.get('where') else ''}: {fish}; "
                f"no getaways from skill {w.get('clean_skill')}")
    if kind == "fishing_set":
        names = ", ".join(str(x.get("name")) for x in op.get("value") or [])
        return f"fishing {op.get('field')}: {names}"
    if kind == "calendar_set_recurring":
        v = op.get("value")
        if op.get("field") == "rule":
            v = str(v).replace("_", " ")
        return f"calendar {op.get('id')} (every time): {op.get('field')} → {v}"
    if kind == "lab_promote":
        g = op.get("gladiator") or {}
        return f"hire Gladiator #{g.get('id')} {g.get('name') or ''}".rstrip()
    if kind == "lab_release":
        return f"release Gladiator #{op.get('id')}"
    if kind == "scout_add":
        w = op.get("wager") or {}
        return (f"scout wager {w.get('item')}: buy under {w.get('buy_below_gold')}g, sell at {w.get('target_gold')}g "
                f"by {w.get('by')} ({w.get('confidence') or 'medium'} confidence)")
    if kind == "scout_set":
        return f"scout wager {op.get('id')}: {op.get('field')} → {op.get('value')}"
    if kind == "note":
        return f"note: {str(op.get('text', ''))[:120]}"
    return str(kind)


def _replace_value(mapping, key: str, value) -> None:
    """Set mapping[key] = value, and drop the end-of-line comment that described the old value (a comment saying
    "the Monday after the first Friday" beside a rule that now says Saturday misleads whoever reads the file). Full-line
    comments that follow it, which belong to the next key, are kept."""
    mapping[key] = value
    ca = getattr(mapping, "ca", None)
    item = ca.items.get(key) if ca is not None else None
    tok = item[2] if item and len(item) > 2 else None
    if tok is not None and getattr(tok, "value", None):
        first, nl, rest = tok.value.partition("\n")
        if first.lstrip().startswith("#"):
            if rest.strip():
                tok.value = nl + rest           # keep the comment lines that belong to what follows
            else:
                item[2] = None


def _apply_op(repo: Path, op: dict) -> None:
    why = validate_op(op, repo)
    if why:
        raise ValueError(f"refused: {why}")
    kind = op["op"]
    if kind == "set":
        p = repo / op["file"]
        data = _load_rt(p)
        keys = str(op["path"]).split(".")
        cur = data
        for k in keys[:-1]:
            if k not in cur or cur[k] is None:
                cur[k] = {}
            cur = cur[k]
            if not hasattr(cur, "keys"):
                raise ValueError(f"refused: {op['path']} runs through a value that isn't a mapping")
        old = cur.get(keys[-1]) if hasattr(cur, "get") else None
        new = op["value"]
        num = lambda v: isinstance(v, (int, float)) and not isinstance(v, bool)  # noqa: E731
        if old is not None and new is not None and (num(old) != num(new) or isinstance(old, bool) != isinstance(new, bool)):
            raise ValueError(f"refused: {op['path']} is {type(old).__name__} ({old!r}), not {type(new).__name__} ({new!r})")
        cur[keys[-1]] = _flowify(new)
        _dump_rt(p, data)
    elif kind in ("universe_add", "universe_remove", "universe_tag"):
        p = repo / "config" / "universe.yaml"
        data = _load_rt(p)
        groups = data["groups"]
        if kind == "universe_add":
            g = next((g for g in groups if g.get("id") == op["group"]), None)
            if g is None:
                g = {"id": op["group"], "tags": [], "items": []}
                groups.append(g)
            name = op["line"].split("|")[0].strip()
            if not any(str(x).split("|")[0].strip().lower() == name.lower() for x in g["items"]):
                g["items"].append(op["line"])
        elif kind == "universe_remove":
            for g in groups:
                g["items"] = [x for x in g["items"] if norm(str(x).split("|")[0]) != norm(op["name"])]
        else:
            for g in groups:
                for i, x in enumerate(g["items"]):
                    parts = [s.strip() for s in str(x).split("|")]
                    if norm(parts[0]) == norm(op["name"]):
                        tags = set(parts[1].split()) if len(parts) > 1 and parts[1] else set()
                        tags |= set(op["add"])
                        rest = parts[2:] if len(parts) > 2 else []
                        g["items"][i] = " | ".join([parts[0], " ".join(sorted(tags))] + rest)
        _dump_rt(p, data)
    elif kind == "calendar_set":
        p = repo / "config" / "calendar.yaml"
        data = _load_rt(p)
        for e in data.get("events", []):
            if e.get("id") == op["id"]:
                _replace_value(e, op["field"], op["value"])
        _dump_rt(p, data)
    elif kind == "calendar_set_recurring":
        p = repo / "config" / "calendar.yaml"
        data = _load_rt(p)
        hit = [r for r in (data.get("recurring") or []) if r.get("id") == op["id"]]
        if not hit:
            raise ValueError(f"no recurring calendar entry {op['id']}")
        for r in hit:
            _replace_value(r, op["field"], op["value"])
        _dump_rt(p, data)
    elif kind == "gathering_set":
        p = repo / "config" / "gathering.yaml"
        data = _load_rt(p)
        hit = [r for r in (data.get("scarce") or []) if str(r.get("name", "")).lower() == op["name"].lower()]
        if not hit:
            raise ValueError(f"no scarce material {op['name']} in gathering.yaml")
        for r in hit:
            r[op["field"]] = _flowify(op["value"])
        _dump_rt(p, data)
    elif kind == "gathering_yield":
        p = repo / "config" / "gathering.yaml"
        data = _load_rt(p)
        if data.get("yields") is None:
            raise ValueError("gathering.yaml has no yields block")
        _replace_value(data["yields"], op["field"], op["value"])
        _dump_rt(p, data)
    elif kind in ("fishing_water", "fishing_set"):
        from ruamel.yaml.comments import CommentedSeq

        p = repo / "config" / "gathering.yaml"
        data = _load_rt(p)
        fishing = data.get("fishing")
        if fishing is None:
            raise ValueError("gathering.yaml has no fishing block")
        if kind == "fishing_set":
            seq = CommentedSeq([_flowify(dict(x)) for x in op["value"]])
            seq.fa.set_block_style()
            fishing[op["field"]] = seq
        else:
            w = dict(op["water"])
            for k in ("levels", "catch", "sources"):
                if k in w:
                    w[k] = _flowify(w[k])
            cur = list(fishing.get("waters") or [])
            cur = [w if str(x.get("id")) == str(w["id"]) else x for x in cur] if any(
                str(x.get("id")) == str(w["id"]) for x in cur) else cur + [w]
            seq = CommentedSeq(cur)
            seq.fa.set_block_style()
            fishing["waters"] = seq
        _dump_rt(p, data)
    elif kind == "calendar_add":
        p = repo / "config" / "calendar.yaml"
        data = _load_rt(p)
        if not any(e.get("id") == op["event"]["id"] for e in data.get("events", [])):
            data["events"].append(op["event"])
        _dump_rt(p, data)
    elif kind in ("lab_promote", "lab_release"):
        from datetime import date as _date

        from ruamel.yaml.comments import CommentedSeq

        p = repo / op.get("file", "config/lab.yaml")
        data = _load_rt(p)
        cur = list(data.get("promoted") or [])
        if kind == "lab_promote":
            g = dict(op["gladiator"])
            if not any(int(x.get("id", -1)) == int(g["id"]) for x in cur):
                cur.append({"id": int(g["id"]), "name": g.get("name"), "since": g.get("since"),
                            "hired": _date.today().isoformat(), "g": _flowify(dict(g.get("g") or {}))})
        else:
            cur = [x for x in cur if int(x.get("id", -1)) != int(op["id"])]
        seq = CommentedSeq(cur)
        seq.fa.set_block_style()
        data["promoted"] = seq
        _dump_rt(p, data)
    elif kind in ("scout_add", "scout_set"):
        # early wagers from past launches (config/scout_wagers.yaml): added, re-stated or retired only by your decision
        from ruamel.yaml.comments import CommentedMap, CommentedSeq

        p = repo / op.get("file", "config/scout_wagers.yaml")
        if not p.exists():
            p.write_text(SCOUT_HEADER, encoding="utf-8")
        data = _load_rt(p) or CommentedMap()
        cur = list(data.get("wagers") or [])
        if kind == "scout_add":
            w = CommentedMap()
            for k, v in dict(op["wager"]).items():
                if isinstance(v, list):
                    v = CommentedSeq(v)
                    v.fa.set_flow_style()
                w[k] = v
            if not str(w.get("id") or "").strip() or not str(w.get("item") or "").strip():
                raise ValueError("a scout wager needs an id and an item")
            w.setdefault("status", "open")
            cur = [x for x in cur if str(x.get("id")) != str(w["id"])] + [w]
        else:
            hit = [x for x in cur if str(x.get("id")) == str(op["id"])]
            if not hit:
                raise ValueError(f"no scout wager {op['id']}")
            for x in hit:
                x[op["field"]] = op["value"]
        seq = CommentedSeq(cur)
        seq.fa.set_block_style()
        data["wagers"] = seq
        _dump_rt(p, data)
    elif kind == "note":
        return
    else:
        raise ValueError(f"unknown op {kind}")


SCOUT_HEADER = """\
# Scout wagers: early bets argued from past launches (research/history/), believed with the confidence given.
# Added, changed or retired only through research updates you decide (CLAUDE.md rule 5); each becomes a wager card
# with its own odds, and is paper-traded on the training dummy whether or not you place it.
# Fields: id, item (exact name), buy_below_gold, target_gold, expected_gold (where the pattern says the price goes
# by `peak`), peak, by, confidence (low | medium | high), max_qty, why, sources, status (open | done | retired).
wagers: []
"""


def issue_body(doc: dict, update_name: str) -> str:
    lines = [
        f"Market research update `{update_name}` ({doc.get('trigger')}, data as of {doc.get('data_as_of') or 'n/a'}).",
        "",
        "**Tick the findings you want incorporated, then close this issue.** Unticked findings are recorded as ignored.",
        "Each finding shows the evidence and the exact config change it would make.",
        "",
    ]
    for f in doc["findings"]:
        if f.get("status") != "pending":
            continue
        one = lambda s: " ".join(str(s or "").split())   # noqa: E731  a feed's text stays on its own line
        lines.append(f"- [ ] **{f['id']}** ({f['impact']}, confidence {f['confidence']:.0%}) {one(f['title'])}")
        lines.append(f"  {one(f['summary'])}")
        for op in f.get("patch") or []:
            why = validate_op(op)
            lines.append(f"  `{one(patch_summary(op)).replace('`', chr(39))}`" + (f" (will be refused: {why})" if why else ""))
    if not doc["findings"]:
        lines.append("No findings this time: the assumptions match the data.")
    return "\n".join(lines)


def parse_issue_decisions(body: str) -> tuple[list[str], list[str]]:
    import re
    accept, ignore, seen = [], [], set()
    # only a box at the start of a line, and only the first box of each id (a second one is someone's text)
    for m in re.finditer(r"(?m)^- \[( |x|X)\] \*\*(R[\d-]+[a-z]?)\*\*", body or ""):
        if m.group(2) in seen:
            continue
        seen.add(m.group(2))
        (accept if m.group(1).lower() == "x" else ignore).append(m.group(2))
    return accept, ignore
