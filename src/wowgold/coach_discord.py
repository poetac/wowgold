"""The coach on Discord: a daily card and hourly callouts, each one with something to do (owner, Dec 14).

Owner, Dec 14: "I want discord as active as it can be useful. I'd be happy with hourly updates if they were actually
valuable." So the bar is value per message, not quiet: every message names one thing to do and what it is worth to
him (gold, or a healing rank). It reads the coach page (coach.build) and adds nothing the page doesn't measure, plus
two tables the page doesn't carry: the priest's trainer ranks from 46 to 60 and the Enchanting route by stage.

1. **The coach card**, once a day from `coach.discord_hour` (local time; 8 by default, an hour after the brief):
   gold and its pace, the epic mount date, level and the date of 60, the next step and whether he can afford it,
   what he holds that should go on the next trip, the raid kit against its 30-day median, the Mooncloth cooldown, the
   next events, and the page's calls.
2. **Callouts**, checked at most once an hour (`coach.discord_check_minutes`): a message only when a state changes,
   each state once (its key is kept in state/alerts_sent.json for 14 days, like the market alerts):
   - a new trainer level: the healing ranks to train and their cost, and the ranks a Holy priest can skip;
   - the next Enchanting stage now affordable (the last stage only from level 60, as the plan says);
   - a good he holds (`coach.held_min_copper` or more of it) whose sell-or-hold call is to sell;
   - the Tailoring trigger reached, the raid kit cheap enough to buy two weeks, the Mooncloth cooldown under its
     floor, level 60, the epic mount affordable (the coach page's own conditions);
   - a prediction card due to score or scored.
   At most `coach.discord_max_per_check` callouts a check; the rest wait for the next one.

Nothing here acts in the game or changes config: it only tells him.
"""

from __future__ import annotations

import logging
import math
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfo

import yaml

from . import coach, datahealth, favor, hold_sell, ledger

log = logging.getLogger(__name__)

C = coach.C
COLOR = 0x8E44AD

# ---------------------------------------------------------------------------------------------- trainer (priest)
# Forever trainer prices by level, method.gg "All Priest spells" (read Dec 14, 2026): one price per level.
# "heal": the ranks a Holy priest in dungeons and raids uses; "skip": ranks he can leave until he wants them.
# Alliance-only and talent ranks are left out (he is Horde; talents vary).
TRAINING: dict[int, dict[str, Any]] = {
    46: {"each": 17_000, "heal": ["Greater Heal 2", "Resurrection 4"], "skip": ["Mind Blast 7", "Smite 7"]},
    48: {"each": 18_000, "heal": ["Power Word: Shield 8", "Power Word: Fortitude 5"],
         "skip": ["Holy Fire 6", "Shadow Word: Death 3", "Mana Burn 4"]},
    50: {"each": 20_000, "heal": ["Renew 8", "Flash Heal 6", "Prayer of Healing 3", "Inner Fire 5", "Divine Spirit 3"],
         "skip": ["Shadow Word: Pain 7", "Fade 5"]},
    52: {"each": 24_000, "heal": ["Greater Heal 3"], "skip": ["Mind Blast 8", "Holy Nova 5", "Devouring Plague 5"]},
    54: {"each": 25_000, "heal": ["Power Word: Shield 9"], "skip": ["Holy Fire 7", "Smite 8"]},
    56: {"each": 26_000, "heal": ["Renew 9", "Flash Heal 7", "Shadow Protection 3"],
         "skip": ["Shadow Word: Death 4", "Mana Burn 5", "Psychic Scream 4"]},
    58: {"each": 27_000, "heal": ["Greater Heal 4", "Resurrection 5"],
         "skip": ["Mind Blast 9", "Shadow Word: Pain 8", "Mind Control 3"]},
    60: {"each": 28_000, "heal": ["Divine Spirit 4", "Inner Fire 6", "Power Word: Fortitude 6", "Power Word: Shield 10",
                                  "Prayer of Healing 4", "Fade 6"],
         "skip": ["Devouring Plague 6", "Holy Fire 8", "Holy Nova 6", "Shackle Undead 3"]},
}

# ---------------------------------------------------------------------------------------------- Enchanting route
# Warcraft Tavern's Forever Enchanting 1-300 guide (read Dec 13, 2026), cut into stages. The last
# 50 points waited for 60 until Dec 28, when the owner chose 225 to 300 now, before 60. Materials priced live on the primary house;
# vendor goods at static/vendor_prices.json. Trainer fees are not counted.
ENCHANT_STAGES: list[dict[str, Any]] = [
    {"to": 130, "note": "Journeyman at 50 (Undercity or Orgrimmar), Expert at 125 (Hgarth, Sun Rock Retreat)",
     "mats": [("Copper Rod", 1), ("Mote of Magic", 31), ("Simple Wood", 118), ("Lesser Magic Essence", 168),
              ("Silver Rod", 1), ("Strange Dust", 3), ("Shadowgem", 1)]},
    {"to": 200, "note": "then on to 225",
     "mats": [("Soul Dust", 77), ("Golden Rod", 1), ("Iridescent Pearl", 1), ("Greater Astral Essence", 1)]},
    # The guide's Vision Dust for 200 to 250 is left out here: from 225 our own route below counts it.
    {"to": 225, "note": "then Artisan from Annora in Uldaman",
     "mats": [("Stranglethorn Seed", 34), ("Leaded Vial", 17), ("Truesilver Rod", 1),
              ("Black Pearl", 1), ("Greater Mystic Essence", 1)]},
    # 225 to 300 with bad luck allowed for (gold study, section 10): Gloves - Agility to 258, Lesser Mana Oil to
    # 276, Wizard Oil to 294, Shield - Greater Stamina to 300.
    {"to": 276, "note": "paid by the Jan 1 Mooncloth; train Artisan first (Annora, Uldaman)",
     "mats": [("Vision Dust", 61), ("Dream Dust", 41), ("Purple Lotus", 41), ("Crystal Vial", 41)]},
    {"to": 300, "note": "paid by the Jan 5 Mooncloth; keep your class training money first",
     "mats": [("Illusion Dust", 70), ("Firebloom", 47), ("Crystal Vial", 23), ("Dream Dust", 65)]},
]

CALL_WORDS = {hold_sell.SELL_DAILY: "sell it on every trip", hold_sell.SELL_WEEKLY: "sell it within the week"}


def g(c: float | None) -> str:
    """Copper as gold with silver: 25g 10s, 3s 60c under a gold."""
    if c is None or not math.isfinite(c):
        return "unknown"
    c = int(round(c))
    if abs(c) >= C:
        gold, rest = divmod(abs(c), C)
        s = f"{gold:,}g {rest // 100:02d}s" if rest // 100 else f"{gold:,}g"
        return ("-" if c < 0 else "") + s
    return ("-" if c < 0 else "") + f"{abs(c) // 100}s {abs(c) % 100:02d}c"


# ---------------------------------------------------------------------------------------------- inputs
def training_level(level: int | None) -> int | None:
    """The highest trainer level in TRAINING at or under his level."""
    if level is None:
        return None
    lv = [x for x in TRAINING if x <= level]
    return max(lv) if lv else None


def training(level: int) -> dict:
    t = TRAINING[level]
    return {"level": level, "heal": t["heal"], "skip": t["skip"], "heal_cost": t["each"] * len(t["heal"]),
            "skip_cost": t["each"] * len(t["skip"])}


def skill_of(r: dict, name: str) -> int | None:
    main = (r.get("chars") or [None])[0]
    for n, rank, _mx in (main or {}).get("profs") or []:
        if n == name:
            try:
                return int(rank)
            except (TypeError, ValueError):
                return None
    return None


def vendor_price(store, meta: dict, name: str) -> float | None:
    vend = store.read_json("static/vendor_prices.json", {}) or {}
    for i, m in (meta or {}).items():
        if (m or {}).get("name") == name and str(i) in vend:
            return float(vend[str(i)])
    return None


def stage_cost(store, meta: dict, px: coach.Prices, house: int, day: str | None, stage: dict) -> tuple[float | None, list]:
    """Materials of one Enchanting stage: auction price on `day`, else the merchant's price; (None, missing) if any
    material has neither."""
    total, missing = 0.0, []
    for name, q in stage["mats"]:
        p = px.price(house, name, day) if day else None
        if p is None:
            p = vendor_price(store, meta, name)
        if p is None:
            missing.append(name)
        else:
            total += p * q
    return (None if missing else total), missing


def next_stage(skill: int | None, level: int | None) -> dict | None:
    if skill is None:
        return None
    for i, st in enumerate(ENCHANT_STAGES):
        if skill < st["to"]:
            return {**st, "from": ENCHANT_STAGES[i - 1]["to"] if i else 1}
    return None


def waits(settings, name: str, level: int | None) -> bool:
    """Whether the plan holds this profession until a level (settings capital.goals.professions_wait: `names` wait
    for `until_level`). Dec 25: the to-do list said "train Artisan Enchanting" and "Enchanting 200 to 250" at 53
    with 7g, the day the gold study found neither pays before 60."""
    from .farming import holding
    return name in holding(settings, level)


def held_goods(inv: dict, meta: dict, hs: dict, min_copper: float) -> list[dict]:
    """Goods he holds (bags, bank, mail; soulbound left out) whose call is to sell, worth min_copper or more there."""
    try:
        h = ledger.holdings(inv or {}, meta, sellable=True)
    except (KeyError, TypeError, ValueError):
        return []
    if h.empty:
        return []
    qty = h[h["container"] != "auctions"].groupby("item")["qty"].sum().to_dict()
    out = []
    for r in hs.get("rows") or []:
        if r.get("call") not in CALL_WORDS or not r.get("price"):
            continue
        q = int(qty.get(r["item"], 0))
        if q and q * r["price"] >= min_copper:
            out.append({**r, "qty": q, "value": q * r["price"]})
    return sorted(out, key=lambda x: -x["value"])


def rank_up(config_dir: Path | None, name: str, rank: int | None, cap: int | None, level: int | None,
            faction: str = "horde") -> dict | None:
    """The next rank of a profession he can train now: his skill has reached its `at` (Journeyman at 50, Expert at
    125, Artisan at 200) and his level its `level`, and his cap is still under its cap. From
    config/professions/<name>.yaml (ranks and trainers); None when there is no such file or nothing to train. A
    trainer trains the ranks up to its `ranks_to` cap, or its `teaches_to` where the two are the same."""
    if config_dir is None or rank is None or cap is None:
        return None
    p = Path(config_dir) / "professions" / f"{name.lower()}.yaml"
    if not p.exists():
        return None
    try:
        d = yaml.safe_load(p.read_text(encoding="utf-8")) or {}
    except (OSError, yaml.YAMLError):
        return None
    for rk in sorted(d.get("ranks") or [], key=lambda x: x.get("cap", 0)):
        if rk.get("cap", 0) > cap and rank >= rk.get("at", 10**6) and (level or 0) >= rk.get("level", 0):
            who = next((t for t in sorted((d.get("trainers") or {}).get(faction) or [], key=lambda t: t["teaches_to"])
                        if t.get("ranks_to", t["teaches_to"]) >= rk["cap"]), None)
            return {**rk, "who": (who or {}).get("who"), "stop": (who or {}).get("stop")}
    return None


def held_stake(x: dict) -> float:
    """Copper his units of a good stand to lose (or miss) in a week at the measured drift."""
    return abs(hold_sell.stake(x)) * x.get("qty", 0)


# ---------------------------------------------------------------------------------------------- callouts
def callouts(r: dict, store, meta: dict, settings) -> list[dict]:
    """Every callout true now, as {key, title, text}; the key changes when the state does."""
    out: list[dict] = []
    gold, level = r.get("gold"), r.get("level")
    tl = training_level(level)
    if tl is not None and level is not None and level - tl <= 1:
        t = training(tl)
        afford = "" if gold is None else (" You have it." if gold >= t["heal_cost"] else f" You have {g(gold)}.")
        out.append({"key": f"coach:train:{tl}", "title": f"Level {tl}: train your healing ranks",
                    "text": f"**Do:** train {', '.join(t['heal'])} ({g(t['heal_cost'])}).{afford}\n"
                            f"Can wait: {', '.join(t['skip'])} ({g(t['skip_cost'])}).",
                    "claim": {"rule": "train", "kind": "step", "cost": t["heal_cost"], "saves": t["skip_cost"]}})
    st = None if waits(settings, "Enchanting", level) else next_stage(skill_of(r, "Enchanting"), level)
    px = r.get("_px")
    if st and px is not None and gold is not None:
        cost, missing = stage_cost(store, meta, px, r["house"], r.get("price_day"), st)
        # the rank the stage climbs past (Artisan at 225 for 200 to 250) is part of its price: Dec 17 called 200 to
        # 250 affordable at 9g 69s for 7g 12s of materials, beside the 5g Artisan step the stage can't pass without
        fee, rank = 0, None
        for name, rk, mx in ((r.get("chars") or [None])[0] or {}).get("profs") or []:
            if name == "Enchanting":
                try:
                    if int(mx) < st["to"]:
                        rank = rank_up(r.get("_config"), name, int(rk), int(mx), level)
                except (TypeError, ValueError):
                    pass
        if rank and rank.get("fee"):
            fee = int(rank["fee"])
        # the gold order (settings capital.goals.gold.budget, Dec 19): the Tailoring switch comes before Enchanting,
        # so until it is done its gold is spoken for (Dec 20: "affordable" at 12g of his 17g 80s, with the 40g switch
        # still ahead of it on the gold step)
        ahead = (float(r.get("trigger_gold", coach.TAILORING_TRIGGER_G)) * C
                 if not r.get("main_tailor") else 0.0)
        if cost is not None and gold >= cost + fee + ahead:
            fees = (f", plus {g(fee)} for {rank['name']} and the recipe fees" if fee else ", plus trainer fees")
            out.append({"key": f"coach:enchant:{st['to']}", "title": f"Enchanting {st['from']} to {st['to']} is affordable",
                        "text": f"**Do:** buy the materials for Enchanting {st['from']} to {st['to']}: about {g(cost)} "
                                f"on today's lowest listings{fees}. You have {g(gold)}. "
                                f"{st['note'][:1].upper()}{st['note'][1:]}.",
                        "claim": {"rule": "enchant", "kind": "step", "cost": cost + fee}})
    main = (r.get("chars") or [None])[0]
    for name, rank, mx in (main or {}).get("profs") or []:
        try:
            rank, mx = int(rank), int(mx)
        except (TypeError, ValueError):
            continue
        nx = None if waits(settings, str(name), level) else rank_up(r.get("_config"), str(name), rank, mx, level)
        if nx:
            where = f" from {nx['who']}" if nx.get("who") else ""
            out.append({"key": f"coach:rank:{name}:{nx['name']}", "title": f"{name} {rank}/{mx}: train {nx['name']}",
                        "text": f"**Do:** train {nx['name']} {name}{where} ({g(nx.get('fee'))}). Past {mx} your "
                                f"skill stops rising: every point from here waits for it.",
                        "claim": {"rule": "rank", "kind": "step", "cost": nx.get("fee")}})
    for x in held_goods(r.get("_inv") or {}, meta, r.get("hold_sell") or {},
                        float(settings.get("coach.held_min_copper", 5000))):
        # the replay of Nov 28 to Dec 14 (research/studies/2026-12-14-callout-replay.md): the one held callout was
        # right and worth 7s. What a week of waiting costs him, not what the stock is worth, decides a message.
        if held_stake(x) < float(settings.get("coach.held_min_stake_copper", 5000)):
            continue
        n_dir = x["h_down"] if x["call"] == hold_sell.SELL_DAILY else x["houses"] - x["h_down"]
        verb = "falling" if x["call"] == hold_sell.SELL_DAILY else "rising on the raid run-up, already in the price,"
        out.append({"key": f"coach:held:{x['item']}:{x['call']}", "title": f"Sell your {x['good']}",
                    "text": f"**Do:** {CALL_WORDS[x['call']]}. You hold {x['qty']} ({g(x['value'])} at {g(x['price'])}); "
                            f"{hold_sell.wk(x['drift'])} a week here, {verb} on {n_dir} of {x['houses']} houses: "
                            f"about {g(held_stake(x))} a week at stake.",
                    "claim": {"rule": "held", "kind": "sell_trend", "item": x["item"], "qty": x["qty"],
                              "price": x["price"]}})
    fa = r.get("favor") or {}
    road, me = fa.get("road") or {}, fa.get("me") or {}
    trade = (me.get("trade") or {}).get("standing")
    if road.get("cost") is not None and (trade is None or trade < favor.STANDING_RANK["honored"]) \
            and gold is not None and gold >= road["cost"]:
        bb = road["crate"]
        crates = (f"{road['crates']} filled crates (cheapest today: {bb.name.split(': ')[1]} with {bb.bundle_qty} "
                  f"{bb.bundle}) and " if road["crates"] and bb else "")
        out.append({"key": f"coach:trade_honored:{len(road.get('left') or [])}",
                    "title": "Honored with Durotar Supply is cheap",
                    "text": f"**Do:** at Dokimi (Crossroads camp): hand in {crates}{road['writs']} Craftsman's Writs "
                            f"(buy writ and item on the AH) for {', '.join(road.get('left') or []) or 'the quests'}: "
                            f"about {g(road['cost'])} up front, ending at {int(road['rep']):,} rep with "
                            f"{road['favor']} more Favor. Unlocks Wicked Smoothie and the Friendly healer recipes; "
                            "`wowgold favor` lists the writs.",
                    "claim": {"rule": "trade_honored", "kind": "step", "cost": road["cost"]}})
    have_favor = me.get("favor")
    for t in fa.get("targets") or []:
        if have_favor is None or trade is None or not t.get("skill_ok"):
            continue
        if have_favor >= t["favor"] and trade >= favor.STANDING_RANK.get(t["standing"], 9):
            out.append({"key": f"coach:favor_buy:{t['name']}", "title": f"Buy {t['name']}",
                        "text": f"**Do:** buy {t['name']} for {t['favor']} Merchant's Favor (you have {have_favor}): "
                                f"{t.get('why', '')}.",
                        "claim": {"rule": "favor_buy", "kind": "step"}})
    trig = r.get("trigger_gold", coach.TAILORING_TRIGGER_G)
    if gold is not None and gold >= trig * C and not r.get("main_tailor"):
        out.append({"key": "coach:tailoring_trigger", "title": "Tailoring trigger reached",
                    "text": f"**Do:** {g(gold)} saved, the trigger is {trig}g. Drop Skinning for Tailoring and "
                            f"level it to {r.get('trigger_skill', coach.TAILORING_TO_SKILL)} for the Mooncloth "
                            "cooldown.",
                    "claim": {"rule": "tailoring_trigger", "kind": "state"}})
    core, med = r.get("kit_core"), r.get("kit_median")
    if core is not None and med and core <= (1 - coach.KIT_CHEAP_DROP) * med:
        # once a raid week (Tuesday reset to reset), not once a price day: the same cheap kit is one decision
        pd_ = coach._day(r.get("price_day")) or r["as_of"]
        # no raid night set (config/raid_ready.yaml raid_start; owner, Dec 28: "No rush to first raid"): stock up slowly
        raid_night = (r.get("raid_ready") or {}).get("raid_start")
        week = (pd_ - timedelta(days=(pd_.weekday() - coach.RAID_WEEKDAY) % 7)).isoformat()
        out.append({"key": f"coach:kit_cheap:{week}", "title": "Raid kit cheap: buy two weeks" if raid_night else "Raid potions cheap today",
                    "text": f"**Do:** the raid kit's core is {g(core)}, {1 - core / med:.0%} under its 30-day median "
                            f"({g(med)}): " + ("buy two weeks of it." if raid_night else
                            "buy its potions a few at a time, from gold above your training money and the 5g you keep. "
                            "No raid night is set, so nothing is urgent."),
                    "claim": {"rule": "kit_cheap", "kind": "state"}})
    moon = r.get("moon")
    if moon is not None and moon < coach.MOONCLOTH_FLOOR_G * C and not r.get("main_tailor"):
        out.append({"key": "coach:mooncloth_floor", "title": "Mooncloth no longer pays for the switch",
                    "text": f"**Do:** rethink Tailoring before dropping Skinning: a cooldown is worth {g(moon)}, under "
                            f"the {coach.MOONCLOTH_FLOOR_G}g floor.",
                    "claim": {"rule": "mooncloth_floor", "kind": "state"}})
    if level is not None and level >= coach.LEVEL_CAP:
        out.append({"key": "coach:level60", "title": "Level 60",
                    "text": "**Do:** train the level 60 healing ranks, then pick your second spec.",
                    "claim": {"rule": "level60", "kind": "state"}})
        epic = r.get("epic_gold", coach.EPIC_MOUNT_HONORED_GOLD)
        if gold is not None and gold >= epic * C:
            out.append({"key": "coach:epic", "title": "Epic mount affordable",
                        "text": f"**Do:** {g(gold)} saved: the epic mount is {epic:,}g ({coach.epic_words(r)}).",
                        "claim": {"rule": "epic", "kind": "state"}})
    for c in r.get("cards") or []:
        if c["status"] != "open":
            out.append({"key": f"coach:card:{c['id']}:{c['status'][:12]}", "title": f"Call {c['id']}: {c['status']}",
                        "text": f"{c['decision']}\n**Do:** read its score on the coach page; it changes that decision.",
                        "claim": {"rule": "card", "kind": "state"}})
    return out


# ---------------------------------------------------------------------------------------------- the daily card
def card(r: dict, store, meta: dict, settings, site_url: str | None = None) -> dict:
    """The coach card's embed: short lines, each with a number from the data."""
    L: list[str] = []
    dh = r.get("data_health") or {}
    if dh.get("line"):
        # first, so a stale save or a hole in the prices is read before the numbers that rest on them
        L.append(("\u26a0\ufe0f " if dh.get("status") == "warn" else "") + dh["line"])
    gold, p7 = r.get("gold"), (r.get("pace") or {}).get(7)
    if gold is not None:
        pace = f" (+{g(p7['per_day'])} a day this week)" if p7 and p7["per_day"] > 0 else ""
        cases = {c["name"]: c for c in r.get("cases") or []}
        mount = cases.get("his 7-day pace", {}).get("no_raid")
        at60 = cases.get("assumed at 60", {}).get("no_raid")
        m = f" Epic mount: {coach.say(mount)} at this week's pace" if isinstance(mount, date) else ""
        m += f", {coach.say(at60)} at {coach.AT60_INCOME_G:.0f}g a day at 60." if isinstance(at60, date) else ("." if m else "")
        L.append(f"**Gold** {g(gold)}{pace}.{m}")
    if r.get("level") is not None:
        lv = r.get("leveling") or {}
        eta = (r.get("level_eta") or {}).get(7)
        if lv.get("eta") and lv.get("basis") == "hours" and lv["hours"].get("week_from") == "played":
            need = lv["hours"].get("need_week")
            L.append(f"**Level** {r['level']}, 60 around {coach.say(date.fromisoformat(lv['eta']))} at the "
                     f"{lv['hours']['week'][1]:g} hours a week you were logged in" +
                     (f"; the raid week needs {need:g}." if need else ".") +
                     (f" {coach.say(eta)} at this week's pace." if eta else ""))
        elif lv.get("eta") and lv.get("basis") == "hours":
            late, mid, early = lv["hours"]["dates"]
            L.append(f"**Level** {r['level']}, 60 around {coach.say(date.fromisoformat(mid))} at "
                     f"{lv['hours']['week'][1]:g} hours a week ({coach.say(date.fromisoformat(early))} to "
                     f"{coach.say(date.fromisoformat(late))})" +
                     (f"; {coach.say(eta)} at this week's pace." if eta else "."))
        else:
            L.append(f"**Level** {r['level']}" + (f", 60 around {coach.say(eta)} at this week's pace." if eta else "."))
    from . import sessions as sessions_mod
    sl = sessions_mod.card_line(r.get("sessions"))
    if sl:
        L.append(sl)
    steps = []
    tl = training_level(r.get("level"))
    if tl is not None and r.get("level") is not None and r["level"] - tl <= 1:
        t = training(tl)
        steps.append(f"level {tl} healing ranks, {g(t['heal_cost'])}")
    st = next_stage(skill_of(r, "Enchanting"), r.get("level"))
    if st and r.get("_px") is not None:
        cost, _ = stage_cost(store, meta, r["_px"], r["house"], r.get("price_day"), st)
        if cost is not None:
            have = "" if gold is None else (", you have it" if gold >= cost else f", {g(cost - gold)} to go")
            steps.append(f"Enchanting {st['from']} to {st['to']}, about {g(cost)} of materials{have}")
    trig = (r.get("trigger") or {}).get(7)
    if not r.get("main_tailor") and trig and isinstance(trig[0], date):
        steps.append(f"Tailoring at {r.get('trigger_gold', coach.TAILORING_TRIGGER_G)}g around {coach.say(trig[0])}")
    if steps:
        L.append("**Next** " + "; ".join(steps) + ".")
    held = held_goods(r.get("_inv") or {}, meta, r.get("hold_sell") or {},
                      float(settings.get("coach.held_min_copper", 5000)))
    if held:
        L.append("**Sell on your next trip** " + ", ".join(f"{x['qty']} {x['good']} ({g(x['value'])})" for x in held[:4])
                 + ".")
    if r.get("kit_core") is not None:
        med = r.get("kit_median")
        vs = f", {r['kit_core'] / med - 1:+.0%} against its 30-day median" if med else ""
        rng = r.get("kit_range")
        lo = f"; cheapest on house {rng['lo_h']} at {g(rng['lo'])}" if rng and rng["lo_h"] != r["house"] else ""
        L.append(f"**Raid kit** core {g(r['kit_core'])} today{vs}{lo}. Buy two weeks only at "
                 f"{coach.KIT_CHEAP_DROP:.0%} under.")
    if r.get("moon") is not None:
        tr = f", {r['moon_trend']:+.0%} in {coach.TREND_DAYS} days" if r.get("moon_trend") is not None else ""
        L.append(f"**Mooncloth** a cooldown is worth {g(r['moon'])}{tr}.")
    evs = [e for e in r.get("events") or [] if e.start.date() <= r["as_of"] + timedelta(days=30)]
    if evs:
        L.append("**Coming up** " + "; ".join(f"{e.short or e.name} {coach.say_short(e.start.date())}" for e in evs[:3])
                 + ".")
    calls = r.get("callouts") or []
    L.append("**Calls** " + (" ".join(calls) if calls else coach.NO_CALLS))
    L.append("_Hourly, Nixxle posts only when one of these changes. `wowgold coach` has the full page._")
    embed = {"title": f"Coach, {coach.say(r['as_of'])}", "description": "\n".join(L)[:3900], "color": COLOR}
    if site_url:
        embed["url"] = site_url
    return {"username": "Nixxle", "embeds": [embed]}


# ---------------------------------------------------------------------------------------------- send
def build(store, settings, paths, as_of: date, inv: dict | None = None, now: datetime | None = None) -> dict:
    r = coach.build(store, settings, paths.config, paths.research / "predictions", as_of)
    meta = store.load_items_meta()
    r["_px"] = coach.Prices(store, meta, as_of)
    r["_inv"] = inv if inv is not None else (store.read_json("ledger/inventory.json", {}) or {})
    r["_config"] = paths.config
    # how old each input is (datahealth.py): the first line of the card, the page and the Coach tab
    r["data_health"] = datahealth.build(store, settings, now, r["_inv"], Path(paths.config).parent)
    return r


def send(disc, store, settings, paths, now: datetime, site_url: str | None = None, inv: dict | None = None,
         r: dict | None = None) -> int:
    """The coach card when it's due, and the callouts not yet sent. Returns messages posted."""
    if not settings.get("coach.discord", True) or not disc.enabled:
        return 0
    tz = ZoneInfo(settings.get("time.timezone", "America/Phoenix"))
    local = now.astimezone(tz)
    card_key = f"coach:card:{local.strftime('%Y-%m-%d')}"
    card_due = local.hour >= int(settings.get("coach.discord_hour", 8)) and card_key not in disc.state
    check_due = disc._fresh("coach:check", float(settings.get("coach.discord_check_minutes", 55)) / 60)
    if not (card_due or check_due):
        return 0
    if r is None:
        r = build(store, settings, paths, local.date(), inv, now=now)
    meta = store.load_items_meta()
    n = 0
    if card_due and disc.post(card(r, store, meta, settings, site_url)):
        disc._mark(card_key)
        n += 1
    if check_due:
        cap = int(settings.get("coach.discord_max_per_check", 4))
        sent = 0
        for c in callouts(r, store, meta, settings):
            if c["key"] in disc.state or sent >= cap:
                continue
            if not disc.post({"username": "Nixxle", "content": "Coach",
                              "embeds": [{"title": c["title"][:250], "description": c["text"][:3900], "color": COLOR}]}):
                break
            disc._mark(c["key"])
            sent += 1
        n += sent
        disc._mark("coach:check")
    return n
