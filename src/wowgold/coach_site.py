"""The coach on the dashboard: `data/coach.json`, read by the Coach tab (site/app.js, `#coach`).

Owner, Dec 14: one place to open while playing, on the phone or a second screen. The page reads the same build as
`wowgold coach` (coach.build) and the Discord coach (coach_discord.build), so the three never disagree, and it is
written on every pipeline run, so it is as fresh as the dashboard.

Its order is "what to do next" first, then goals and dates, then the deeper sections:
  1. `todo`: the things to do now, each with a number: the trainer ranks at his level, the next Enchanting stage and
     what it costs against his gold, the goods he holds whose call is to sell, and the coach's own conditions
     (coach_discord.callouts: Tailoring trigger, cheap raid kit, Mooncloth floor, level 60, epic mount, scored cards).
  2. `calls`: the page's big calls (coach.callouts).
  3. `glance`: gold and its pace, level and the date of 60, the epic mount date, the Tailoring trigger, the raid week.
  4. `sections`: the markdown page (coach.render) cut at its `## ` headings, each put in a group by SECTION_ORDER:
     "do" (shown open, after the to-do list), "goals" (open), "more" (folded). A heading the order does not know goes
     to "more" in the page's own order, so a section added to coach.render later appears without a change here.

Nothing here acts in the game or changes config: it only shows what the coach already measures.
"""

from __future__ import annotations

import re
from datetime import date
from typing import Any

from . import coach, coach_discord

C = coach.C

# heading prefix -> group, in the order the page shows them (a heading matches the first prefix it starts with)
SECTION_ORDER: list[tuple[str, str]] = [
    ("Healing gear", "do"),
    ("Trade factions", "do"),
    ("Sell or hold", "do"),
    ("Goals", "goals"),
    ("Raid readiness", "goals"),
    ("Dungeons vs questing", "goals"),
    ("Character", "goals"),
    ("Income at 60", "more"),     # deep: its mount date is on the tiles
    ("Raid kit", "more"),
    ("Profession signals", "more"),
    ("Talents", "more"),
    ("Prediction cards", "more"),
    ("Next ", "more"),           # "Next 90 days": the calendar
]
SKIP = ("Calls",)                # shown as `calls`, above the sections
GROUPS = ("do", "goals", "more")
MAX_TODO = 8


def _iso(d: Any) -> str | None:
    return d.isoformat() if isinstance(d, date) else None


def _kind(key: str) -> str:
    """The icon family of a to-do: train, enchant, sell, card, goal."""
    part = key.split(":")[1] if ":" in key else key
    return {"train": "train", "enchant": "enchant", "held": "sell", "card": "card"}.get(part, "goal")


def todo(r: dict, store, meta: dict, settings) -> list[dict]:
    """The coach's callouts true now, plus the next Enchanting stage while it is not yet affordable (a step with its
    gap), most useful first: training, professions, selling, then the rest."""
    items = [{**c, "kind": _kind(c["key"])} for c in coach_discord.callouts(r, store, meta, settings)]
    if not any(c["kind"] == "enchant" for c in items) and not coach_discord.waits(settings, "Enchanting", r.get("level")):
        st = coach_discord.next_stage(coach_discord.skill_of(r, "Enchanting"), r.get("level"))
        px = r.get("_px")
        if st and px is not None:
            cost, missing = coach_discord.stage_cost(store, meta, px, r["house"], r.get("price_day"), st)
            gold = r.get("gold")
            if cost is not None:
                gap = "" if gold is None else (f" You have {coach_discord.g(gold)}: "
                                              f"{coach_discord.g(max(0.0, cost - gold))} to go.")
                text = (f"**Next:** Enchanting {st['from']} to {st['to']} needs about {coach_discord.g(cost)} of "
                        f"materials on today's lowest listings, plus trainer fees.{gap} {st['note']}.")
            else:
                text = (f"**Next:** Enchanting {st['from']} to {st['to']}; not priced today: "
                        f"{', '.join(missing[:4])} not listed. {st['note']}.")
            items.append({"key": f"coach:enchant:{st['to']}:saving", "kind": "enchant",
                          "title": f"Enchanting {st['from']} to {st['to']}", "text": text})
    rank = {"train": 0, "enchant": 1, "sell": 2, "goal": 3, "card": 4}
    items.sort(key=lambda c: rank.get(c["kind"], 5))
    return items[:MAX_TODO]


def glance(r: dict) -> list[dict]:
    """The tiles under the to-do list: each a label, a value and one line under it."""
    out: list[dict] = []
    gold, p7 = r.get("gold"), (r.get("pace") or {}).get(7)
    sub = (f"{'+' if p7['per_day'] >= 0 else ''}{coach.g(p7['per_day'])} a day this week" if p7
           else "pace unknown")
    if p7 and p7.get("skipped"):
        # a big buy counts as 0 here (coach.saving_pace), so say so: the plan's gold line is the net change (Dec 16:
        # "+6.8g a day" here beside "+91s since Dec 12" there, after 17.7g of materials and card buys on Dec 14)
        sub += f", earned (a {coach.g(-p7['skipped'])} spend left out)"
    out.append({"id": "gold", "label": "Gold", "value": coach.g(gold), "sub": sub,
                "as_of": _iso(r.get("gold_day"))})
    inc = r.get("income60") or {}
    eta = (inc.get("eta60") or {}) if inc else {}
    e60 = eta.get("mid") or (r.get("level_eta") or {}).get(7)
    lvl = r.get("level")
    if lvl is not None and lvl >= coach.LEVEL_CAP:
        lsub = "level 60 reached"
    elif isinstance(e60, date):
        rng = ""
        if isinstance(eta.get("high"), date) and isinstance(eta.get("low"), date) and eta["high"] != eta["low"]:
            rng = f" ({coach.say_short(eta['high'])} to {coach.say_short(eta['low'])})"
        lsub = f"60 by {coach.say_short(e60)}{rng}"
    else:
        lsub = "60: date unknown"
    out.append({"id": "level", "label": "Level", "value": str(lvl) if lvl is not None else coach.UNKNOWN,
                "sub": lsub, "date": _iso(e60)})
    if inc:
        case = inc.get("case") or {}
        mid, hi, lo = ((case.get(k) or {}).get("mount") for k in ("mid", "high", "low"))
        goal = (inc.get("goal") or coach.EPIC_MOUNT_HONORED_GOLD * C) / C
        value = coach.say_short(mid) if isinstance(mid, date) else ("not within 3 years" if mid == "never"
                                                                    else coach.UNKNOWN)
        msub = f"{goal:,.0f}g, mid case"
        if isinstance(hi, date) and isinstance(lo, date):
            msub += f" ({coach.say_short(hi)} to {coach.say(lo)})"
        out.append({"id": "mount", "label": "Epic mount", "value": value, "sub": msub, "date": _iso(mid)})
    else:
        cs = next((c for c in r.get("cases") or [] if c.get("name") == "his 7-day pace"), {})
        v = cs.get("no_raid")
        out.append({"id": "mount", "label": "Epic mount", "value": coach._eta(v) if v is not None else coach.UNKNOWN,
                    "sub": f"{r.get('epic_list_gold', coach.EPIC_MOUNT_GOLD):,}g at this week's pace", "date": _iso(v)})
    if r.get("main_tailor"):
        out.append({"id": "tailoring", "label": "Tailoring", "value": "on the main", "sub": "Mooncloth every week"})
    else:
        t7 = ((r.get("trigger") or {}).get(7) or (None, None))[0]
        trig_g = r.get("trigger_gold", coach.TAILORING_TRIGGER_G)   # from settings once the goal numbers move there
        reached = gold is not None and gold >= trig_g * C
        out.append({"id": "tailoring", "label": "Tailoring switch",
                    "value": "reached" if reached else (coach.say_short(t7) if isinstance(t7, date) else coach._eta(t7)
                                                        if t7 else coach.UNKNOWN),
                    "sub": f"at {trig_g}g saved, this week's pace", "date": _iso(t7)})
    # the date tile only for a raid night he has set (config/raid_ready.yaml raid_start); r["raid_start"] is the shopping
    # list's pricing horizon, which the tile showed as "First raid week" after he said there is no rush (Dec 28)
    rs = (r.get("raid_ready") or {}).get("raid_start")
    if not isinstance(rs, date) and r.get("kit_full") is not None:
        out.append({"id": "raid", "label": "Raid kit", "value": f"{coach.g(r['kit_full'], 0)} a week",
                    "sub": "no raid night set", "date": None})
    if isinstance(rs, date):
        days = (rs - r["as_of"]).days
        out.append({"id": "raid", "label": "First raid week", "value": coach.say_short(rs),
                    "sub": (f"in {days} days" if days > 0 else "this week" if days > -7 else "under way")
                    + (f"; kit {coach.g(r['kit_full'], 0)} a week" if r.get("kit_full") is not None else ""),
                    "date": _iso(rs)})
    return out


def sections(md: str) -> tuple[list[dict], str | None]:
    """The page's markdown cut at its `## ` headings: [{id, title, group, md}] in page order, and the footnote (the
    closing italic line), kept apart so it is not read as part of the calendar."""
    lines = md.splitlines()
    foot = None
    while lines and not lines[-1].strip():
        lines.pop()
    if lines and lines[-1].startswith("_") and lines[-1].rstrip().endswith("_"):
        foot = lines.pop().strip().strip("_")
    out: list[dict] = []
    cur: dict | None = None
    for ln in lines:
        if ln.startswith("## "):
            title = ln[3:].strip()
            cur = {"title": title, "lines": []}
            out.append(cur)
        elif cur is not None:
            cur["lines"].append(ln)
    res, seen = [], set()
    for s in out:
        if s["title"].startswith(SKIP):
            continue
        body = "\n".join(s["lines"]).strip("\n")
        if not body.strip():
            continue
        group, pos = "more", len(SECTION_ORDER)
        for i, (prefix, grp) in enumerate(SECTION_ORDER):
            if s["title"].startswith(prefix):
                group, pos = grp, i
                break
        base = re.sub(r"[^a-z0-9]+", "-", s["title"].split(" (")[0].lower()).strip("-") or "section"
        sid, n = base, 2
        while sid in seen:
            sid, n = f"{base}-{n}", n + 1
        seen.add(sid)
        res.append({"id": sid, "title": s["title"], "group": group, "md": body, "_pos": (GROUPS.index(group), pos,
                                                                                         len(res))})
    res.sort(key=lambda x: x.pop("_pos"))
    return res, foot


def payload(r: dict, store, meta: dict, settings, generated=None) -> dict:
    """Everything the Coach tab shows, from one coach build (coach_discord.build: coach.build plus prices and bags)."""
    md = coach.render(r)
    secs, foot = sections(md)
    return {
        "generated": generated,
        "as_of": _iso(r.get("as_of")),
        "price_day": r.get("price_day"),
        "synced": _iso(r.get("synced")),
        "data_health": {k: v for k, v in (r.get("data_health") or {}).items() if k in ("status", "line", "items",
                                                                                         "save_at", "save_age_h")},
        "todo": todo(r, store, meta, settings),
        "calls": list(r.get("callouts") or []),
        "glance": glance(r),
        "sections": secs,
        "footnote": foot,
    }
