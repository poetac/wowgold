"""The 10-minute daily plan: what to sell, buy, hold and craft right now, within your capital rules.

`next10` is the plan's spine: at most three steps that fit ten minutes at the keyboard (one auction house batch, when
the town trip is worth making, one farming action with a place, the walk's fishing), ranked by gold per minute of his
time, then the goal meters (riding while a reserve goal is open; leveling to 60 and the gold scoreboard after it). Every surface leads with it: the dashboard hero, Nixxle's `today`, the morning brief and the addon's first lines.
"""

from __future__ import annotations

import math
import re
from datetime import date, datetime, timedelta, timezone

import pandas as pd

from .ledger import bet_cost as ledger_bet_cost
from .ledger import exposure as ledger_exposure
from .ledger import unplaced_words as ledger_unplaced_words
from .ledger import wager_key as ledger_wager_key
from . import crosshouse
from . import riding as riding_mod
from .money import fmt

MAX_SELLS, MAX_BUYS, MAX_ALERTS = 6, 4, 4    # MAX_SELLS: the sell lines a short surface names (brief, next 10)
MIN_LINE_VALUE = 300        # copper: a sell line worth less than 3s doesn't ride along (about 20 seconds to post)
# One floor per town trip, not per line (owner, Dec 5: the sprint's "one floor per town trip"): the trip to the
# auction house is suggested when everything it sells comes to the floor for selling what he holds
# (alerts.floor_held_gold: 50s below 60, 5g at 60); every line from 3s up rides along with it. Until Dec 5 the plan
# listed the six biggest lines and dropped the rest: on Dec 5, 14 lines worth 3g 47s, Silk Cloth to a merchant
# (1g 64s) among them, while a trip worth 4s could still lead his ten minutes.
ALERT_WORTH = 10_000        # copper: the fallback floor (1g) when settings carry no alerts.floor_gold
# alerts.floor_gold (owner, Dec 4, 2026): an alert must be worth at least this to him, after the cut, to reach his
# phone or the Quest Log's headlines: 1g while leveling, 10g at 60. The rest are quiet lines. Questing pays a few gold
# an hour at 39; the 58 alerts of Nov 20 - Dec 4 held one worth more than 1g (docs/DECISIONS.md, Dec 4).
SAVING_HOLD_DAYS, SAVING_HOLD_GAIN = 14, 0.25   # while saving for riding: hold only for a big, near gain
# The auction deposit per unit as a share of the vendor price. The 8 h rate (20%) is measured: all 9 of the owner's
# deposit mails, Nov 27, and 243 of 286 sale mails to Dec 25. The 2 h (5%) and 24 h (60%) rates are Classic's,
# unchecked in Forever (no sale mail from a 2 h or 24 h post; owner's yes to the label, Dec 27, 2026; his check: the
# Deposit line for one Mooncloth at 2, 8 and 24 hours). 1c minimum since Nov 17. Back with a sale, lost on expiry.
DEPOSIT_RATE = {2: 0.05, 8: 0.20, 24: 0.60}
# When a short listing does best on his house (Phoenix): measured Dec 18 on house 114, market days Dec 3-16, 108 of his
# goods (research/studies/2026-12-18-post-hours.md). A 2 h post made 8 am-4 pm sold 83-89% of what was posted against
# 68-78% from 9 pm to 1 am, and the lowest listing runs 1-3% over the day's median from 6 am to 2 pm and 3-4% under
# it from 8 pm to midnight. Was "between 4 and 8 pm" (published retail/Classic studies, never measured here).
# Rerun on Dec 18-25 (research/gaps-2026-12-25/goldplan.md, section 6): the tide holds; the 8 h gain is about 1 point
# (count) and reversed under the certain reading; the 2 h contrast did not repeat (80% against 82%). His own posts are
# all 8 h.
PEAK_HOURS = "between 8 am and 4 pm"
# What followed a jump of the lowest listing on items that sell steadily: research/studies/2026-11-29-relists-and-
# dumps.md (seven houses, market day Nov 28; 389 jumps followed for six hours). A post at the jumped price sold
# nothing in those six hours in 51% to 87% of them (the estimate can't say more exactly), the lowest listing six
# hours on was a median 1.32x the level before, and a post at 1.3x that level earned less per unit than one at the
# jumped price on every house. Rerun the study on more days before changing these words.
JUMP_STUDY = {"where": "seven houses, Nov 28", "level_6h": 1.3}
# What followed a buyout and relist (analytics.resets, any good, not only steady sellers): the same study on both
# days, 1,597 relists on 926 goods. Nothing sold at the new price in the first hour after 82% of them, 89% still
# stood that high an hour later, and the lowest listing was back within 20% of the old level in 17% within three
# hours and 33% within six. The sentence is for a sell line whose price to match is such a relist and that the jump
# sentence does not cover (Nov 30: "Silk-threaded Trousers x1 at 4g 95s 99c, about 19 sell a day", an hour after five
# pairs were bought from 99s up and relisted).
RELIST_STUDY = {"where": "seven houses, Nov 28 and 29"}
# What the totals count for a unit whose price to match stands far above where the lowest listing has been. The line
# keeps the price to match (the posting price changes only if the posting rule passes its test); the total counts
# the unit at 1.3x the usual lowest listing of the last day, where the lowest listing stood six hours after a jump
# (JUMP_STUDY). The same study, both days: with the lowest listing 1.5x to 2x an item's usual low, 28% of a usual
# hour's units sold; at 3x or more, none (median; 2% on Nov 28, when 48% of those hours had no sale at all).
# Nov 30: "Post 6 items: about 6g 97s", of which 4g 71s was one pair of Silk-threaded Trousers at 4g 95s 99c an hour
# after a buyout (lowest listing near 60s for two days), and 63s a Greater Adept's Robe at 66s 10c (34s for two days).
COUNT_ON_X = JUMP_STUDY["level_6h"]
FEW_BUY_X = 3.0


def listing_hours(price: float, vendor: float) -> int:
    """The longest listing whose deposit is at most a tenth of the asking price: 24 h at 6x the vendor price or
    more, 8 h at 2-6x, 2 h below that (selling research, Nov 28). No vendor price: a 1c deposit, so 24 h."""
    if vendor <= 0 or price <= 0:
        return 24
    for hours in (24, 8, 2):
        if DEPOSIT_RATE[hours] * vendor <= 0.10 * price:
            return hours
    return 2


def deposit(qty: int, vendor: float, hours: int) -> int:
    """floor(vendor price x quantity x rate), at least 1c."""
    return max(1, int(qty * max(0.0, vendor) * DEPOSIT_RATE[hours]))


def duration_note(qty: int, price: float, vendor: float) -> tuple[int, int, str]:
    hours = listing_hours(price, vendor)
    dep = deposit(qty, vendor, hours)
    if hours == 2:
        return hours, dep, (f"List for 2 h {PEAK_HOURS} (deposit {fmt(dep)}); at other times 8 h "
                            f"(deposit {fmt(deposit(qty, vendor, 8))}).")
    return hours, dep, f"List for {hours} h (deposit {fmt(dep)}, back when it sells)."


def goal_level(goal: dict) -> int | None:
    """The character level a goal needs: its `level`, else the number its id ends with (riding40 -> 40)."""
    lv = (goal or {}).get("level")
    if isinstance(lv, (int, float)) and not isinstance(lv, bool):
        return int(lv)
    m = re.search(r"(\d+)$", str((goal or {}).get("id") or ""))
    return int(m.group(1)) if m else None


def waits_word(paused: dict | None) -> str:
    """What the War Chest waits for, in a sentence ("opens after riding", "opens after the Tailoring switch"): the paused
    goal's name without its parenthesis, "riding" for a riding or mount goal."""
    name = str((paused or {}).get("name") or (paused or {}).get("until") or "").strip()
    if not name:
        return "your goal"
    if re.search(r"riding|mount", name, re.I):
        return "riding"
    return re.sub(r"\s*\(.*\)\s*$", "", name).strip() or "your goal"


def capital_state(settings, gold_copper: int | None, exposure_play: int) -> dict:
    goals = settings.get("capital.reserve_goals", []) or []
    active = next((g for g in goals if g.get("reserve") and not g.get("done")), None)
    reserve = int(float(active["gold"]) * 10_000) if active else 0
    pm = settings.get("capital.play_money", {}) or {}
    budget = int(float(pm.get("budget_gold", 0)) * 10_000) if pm.get("enabled", True) else 0
    safety = int(float(settings.get("capital.safety_buffer_gold", 0) or 0) * 10_000)
    g = gold_copper if gold_copper is not None else None
    # the War Chest can wait for a goal (owner's choice): cards are still paper-traded, nothing is staked, and its
    # budget is not set aside (owner, Dec 15: paused for the Tailoring switch so that gold goes to it)
    until = pm.get("paused_until")
    waiting = next((x for x in goals if x.get("id") == until and not x.get("done")), None) if until else None
    paused = {"until": waiting["id"], "name": waiting["name"], "gold": int(float(waiting["gold"]) * 10_000)} if waiting else None
    set_aside = 0 if paused else max(0, budget - exposure_play)
    free = None if g is None else max(0, g - reserve - safety - set_aside)
    return {
        "gold": g,
        "reserve_goal": {"name": active["name"], "gold": reserve, "progress": (None if g is None else round(min(1.0, g / reserve), 3)) if reserve else None,
                         "id": active.get("id"), "level": goal_level(active)} if active else None,
        # never more than the gold you actually hold: a 5g War Chest with 3g in your bags is a 3g War Chest
        "play_money": {"budget": budget, "exposure": int(exposure_play), "paused": paused,
                       "available": 0 if paused else max(0, min(budget - int(exposure_play), g if g is not None else budget))},
        "free_for_bets": free,
        "rule": "Mount first: bets never touch the reserve. Play money is a fixed carve-out for learning.",
    }


# ------------------------------------------------------------------------------------------- his own supplies
# Tools and lures he uses, never "goods" to sell: fishing poles, the skinning knife, the hearthstone, lures.
TOOL_WORDS = re.compile(r"Fishing Pole|Skinning Knife|Mining Pick|Hearthstone|Blacksmith Hammer|Arclight Spanner|"
                        r"Bauble|Nightcrawlers|Fish Attractor|Flesh Eating Worm|Aquadynamic|Shiny Bauble|Lure", re.I)
# consumable subclasses he can use himself: potions, elixirs, flasks, scrolls, food & drink, bandages
SUPPLY_SUBCLASSES = {1, 2, 3, 4, 5, 7}


def is_supply(item: int, name: str, meta: dict | None, vendor_buy: float | None, level: int | None) -> str | None:
    """Why an item he holds is one of his supplies (kept, not sold), or None. Supplies: tools and lures; food and
    water an NPC sells (the innkeeper's price beats anything the AH nets); potions, elixirs, scrolls and food he can
    use at his level."""
    m = meta or {}
    if TOOL_WORDS.search(name or "") or (m.get("class_id") == 2 and "Fishing" in str(m.get("subclass") or "")):
        return "a tool you use"
    if m.get("class_id") != 0:
        return None
    if vendor_buy is not None and not pd.isna(vendor_buy) and float(vendor_buy) > 0 and m.get("subclass_id") == 5:
        return f"a vendor sells it for {fmt(vendor_buy)}: use it; selling it nets less than buying it back costs"
    req = m.get("req_level")
    if m.get("subclass_id") in SUPPLY_SUBCLASSES and level is not None and isinstance(req, (int, float)) and req <= level:
        return "you can use it at your level"
    return None


def build_plan(
    settings,
    now: datetime,
    view: pd.DataFrame,
    fc_summary: pd.DataFrame,
    portfolio: dict,
    best: list[dict],
    wild: list[dict],
    anomalies: list[dict],
    manual_bets: list[dict],
    auto_bets: list[dict],
    cooldowns: list[dict],
    upcoming: list,
    data_ts: datetime | None,
    meta: dict[int, dict] | None = None,
    level: int | None = None,
    placed: list[dict] | None = None,
    estimates: list[dict] | None = None,
    bought: dict[int, dict] | None = None,
    for_lists: dict[int, dict] | None = None,
) -> dict:
    """`placed`: wager cards he placed; `estimates`: today's event and scout cards as {id, item, kind, target, by,
    p_hit}, today's view of the wagers he bought into (see _targets_by_item); `bought`: what he bought at the auction
    house lately that is neither a wager nor a flip (ledger.recent_purchases): never sold for less than he paid. `for_lists`:
    the goods an open shopping list still buys (shopping.keeps): what he holds of them is kept, not sold."""
    cut = float(settings.get("game.fees.faction_cut", 0.05))
    exposure = ledger_exposure(auto_bets)
    exposure += sum(int(b.get("entry_copper", 0) or 0) * int(b.get("qty", 0) or 0) for b in manual_bets
                    if b.get("status", "open") == "open" and b.get("play_money"))
    cap = capital_state(settings, portfolio.get("gold") if portfolio.get("positions") or portfolio.get("gold") else None, exposure)
    targets = _targets_by_item(manual_bets, auto_bets, placed, estimates, cut)
    # wagers he decided to close early (ledger/exits.yaml): their units are sold at today's price, whatever the forecast
    exiting = {int(b["item"]): b for b in auto_bets
               if b.get("status", "open") == "open" and b.get("exit") and b.get("item") and int(b.get("qty") or 0) > 0}
    meta = meta or {}
    saving = bool(cap.get("reserve_goal"))
    to_go = _riding_to_go(cap)
    # post below this many times the vendor price and the merchant is the better buyer (settings: selling)
    vendor_x = float(settings.get("selling.vendor_below_x", 1.16) or 1.16)
    cross_sell = settings.get("selling.cross_house", False) is True       # research H7: the owner's switch

    sells, holds, kept, small = [], [], [], []
    for p in portfolio.get("positions", []):
        item = p["item"]
        # what is already on the auction house needs no line (Nov 30: he listed 80 eggs and the plan's next run had
        # either lost them or would have told him to post them again); "Your wagers" says where it stands
        qty = int(p["qty"]) - int(p.get("listed") or 0)
        if qty <= 0:
            continue
        r = view.loc[item] if item in view.index else None
        k = (for_lists or {}).get(int(item))
        if k and not targets.get(item):
            # an open shopping list buys it (Dec 15: the Tailoring route's Silk and Mageweave): selling it today and
            # buying it back for the list costs the cut and the spread both ways
            units = qty if k.get("qty") is None else min(qty, int(k["qty"]))
            if units > 0:
                mk = 0.0 if r is None else float(r.get("mkt") or 0)
                kept.append({"item": int(item), "name": p["name"], "qty": units, "value": int(round(units * mk * (1 - cut))),
                             "listed": k.get("list"), "why": f"your {k.get('list')} list needs it: keep it, buying it back costs more"})
                qty -= units
                if qty <= 0:
                    continue
        why_kept = is_supply(int(item), p["name"], meta.get(int(item)), None if r is None else r.get("vendor_buy"), level)
        if why_kept:
            # the units of a wager he bought into are goods whatever the item is: he bought them to sell. Dec 6: Scroll
            # of Intellect III (a swing wager, 8 held, 7s over what he paid) and Filet of Redgill (a long shot, 31 held)
            # read "you can use it at your level", so the plan said nothing about selling them and the Bags page
            # counted them as supplies. Only what he holds beyond the wager is a supply.
            staked = _wager_units(targets.get(item), exiting.get(int(item)), qty)
            if qty > staked:
                mk = 0.0 if r is None else float(r.get("mkt") or 0)
                row = {"item": int(item), "name": p["name"], "qty": qty - staked,
                       "value": int(round((qty - staked) * mk * (1 - cut))), "why": why_kept}
                kept.append(dict(row, wager=staked) if staked else row)
            if not staked:
                continue
            qty = staked
        if r is None:
            continue
        mn, mkt = float(r.get("min") or 0), float(r.get("mkt") or 0)
        if mn <= 0:
            continue
        fresh = (bought or {}).get(int(item))
        if fresh and not targets.get(item):
            # he bought it days ago, for a character to wear or to resell his own way: the plan can't know which, so
            # it doesn't tell him to sell it. It says what he paid and what posting it today would net, and leaves it.
            units, each = min(qty, int(fresh["qty"])), float(fresh["each"])
            would = _post_price(r) * (1 - cut)
            when = _when(fresh.get("at"))
            day = f" on {when:%b} {when.day}" if when else ""
            per = " each" if units > 1 else ""
            if units > 0:
                diff = would - each
                kept.append({"item": int(item), "name": p["name"], "qty": units, "value": int(round(units * would)),
                             "bought": True, "paid": int(round(each)), "would": int(round(would)),
                             "why": f"you bought it{day} for {fmt(each)}{per}; posting it today would net {fmt(would)}{per}"
                                    + (f", {fmt(diff)} more" if diff >= 1 else f", {fmt(-diff)} less" if diff <= -1 else "")})
                qty -= units
                if qty <= 0:
                    continue
        sold_day = r.get("sold_day_lo")
        sold_day = 0.0 if sold_day is None or pd.isna(sold_day) else float(sold_day)
        vendor = float(r.get("vendor_sell") or 0)
        f = fc_summary.loc[item] if (fc_summary is not None and not fc_summary.empty and item in fc_summary.index) else None
        tgt = targets.get(item)
        post = _post_price(r)
        net = post * (1 - cut)
        if tgt and mn >= tgt["target"]:
            q, price = min(qty, tgt.get("qty") or qty), max(post, tgt["target"])
            hours, dep, how = duration_note(q, price, vendor)
            # what selling now makes over what he paid (or what it nets, when the cost isn't known): a target hit
            # reaches his phone only when this clears the floor for what he holds (Mageweave Cloth, Dec 4: "Sell
            # target hit" for 4 units at a loss of about half a silver)
            each = tgt.get("each")
            gain = int(round(q * (price * (1 - cut) - (float(each) if each else 0.0))))
            sells.append(dict(_counted(_line(item, p["name"], q, price, "bet target hit",
                                             f"Bet {tgt['id']} target {fmt(tgt['target'])} reached (lowest is {fmt(mn)}). {how}", 1),
                                       r, price, _jump_words(r, post)),
                              hours=hours, deposit=dep, gain=gain))
            continue
        if tgt and _bet_running(tgt, now):
            # an open wager keeps its units until its target or its date: selling them today undoes the bet (the 80
            # Small Eggs bought at 1s 85c for Winter Veil were "Post all 80 at 1s 90c", 1s 80c each after the cut)
            keep = min(qty, int(tgt.get("qty") or qty))
            by = _when(tgt.get("target_date"))
            peak = _forecast_peak(f, mn)
            short = peak is not None and peak < 0.8 * float(tgt["target"])
            days = max(1.0, (by - now).total_seconds() / 86400) if by else None
            why = _hold_words(tgt, keep, mn, cut, vendor, None if short else days)
            if short:
                # say so when today's forecast falls well short of the bet's target (the Thorium Shells target of
                # 1s 23c came from a suggestion that read a stale forecast level as today's price, fixed Nov 28)
                why += (f" Today's forecast only reaches about {fmt(peak)}: that target looks out of reach, so post "
                        "them at the lowest listing in its last days rather than hold past it.")
                if tgt.get("each"):
                    why += f" You break even at {fmt(math.ceil(float(tgt['each']) / (1 - cut)))}."
            holds.append({"item": int(item), "name": p["name"], "qty": keep, "until": by.isoformat() if by else None,
                          "why": why, "short": short})
            qty -= keep
            if qty <= 0:
                continue
        chunk = qty if not sold_day else max(1, int(min(qty, max(1, sold_day * 0.5))))
        all_or_some = f"Post all {qty}." if chunk >= qty else f"Post {chunk} at a time so you don't flood the book."
        # a merchant pays: the AH has to beat him clearly (and by 5c) to be worth a listing that might not sell
        if vendor and (post < vendor * vendor_x or net < vendor + 5):
            line = _line(item, p["name"], qty, vendor, "vendor", f"A merchant pays {fmt(vendor)} each; the AH would net about {fmt(net)}.", 3)
            (sells if qty * vendor >= MIN_LINE_VALUE else small).append(line)
            continue
        ex = exiting.get(int(item))
        if ex:
            units = min(qty, int(ex["qty"]))
            each = ledger_bet_cost(ex) / max(1, int(ex["qty"]))
            diff = net - each
            when = _when(ex["exit"]) if isinstance(ex["exit"], str) else None
            hours, dep, how = duration_note(units, post, vendor)
            why = (f"You decided to sell this wager{f' on {when:%b} {when.day}' if when else ''}. You paid {fmt(each)} each: "
                   f"at {fmt(post)} it nets {fmt(abs(diff))} {'more' if diff >= 0 else 'less'} each "
                   f"({'+' if diff >= 0 else '-'}{fmt(abs(diff) * units)} in all). Post all {units}. {how}")
            # selling is decided; the hour is his. When the lowest listing sits well under where it has been half
            # the week, say what waiting out the dip is worth (the shells: 35c at 14:26 Phoenix on Nov 28, 44c or
            # 45c for most of the night before and 42c an hour earlier).
            usual = _pos(r.get("min_b50"))
            if usual and post < 0.9 * usual:
                why += (f" The lowest listing has been {fmt(usual)} or more half the time this week: if this is a dip, "
                        f"posting once it passes nets about {fmt((usual - post) * (1 - cut) * units)} more.")
            sells.append(dict(_counted(_line(item, p["name"], units, post, "wager exit", why, 1), r, post, _jump_words(r, post)),
                              hours=hours, deposit=dep))
            qty -= units
            if qty <= 0:
                continue
        hold = _hold_call(f, mkt, now, saving)
        if hold:
            holds.append({"item": int(item), "name": p["name"], "qty": qty, "until": hold["until"], "why": hold["why"]})
            continue
        no_edge = _no_edge_words(f, mkt, now, saving)
        # the other houses' price (research H7): words on every line it is 20% or more out of line; a call only under
        # the owner's switch selling.cross_house (off until he accepts the finding)
        peer = crosshouse.gap_words(r.get("peer_gap"), r.get("peer_houses"))
        xcall = crosshouse.sell_call(r.get("peer_gap"), cross_sell, saving)
        if xcall == "wait":
            holds.append({"item": int(item), "name": p["name"], "qty": qty, "until": (now + timedelta(days=1)).isoformat(),
                          "why": f"{peer} Wait a day before posting."})
            continue
        bp = r.get("band_pos")
        low_band = bp is not None and not pd.isna(bp) and float(bp) < 0.25 and xcall != "sell"
        if low_band and not saving:
            holds.append({"item": int(item), "name": p["name"], "qty": qty, "until": (now + timedelta(days=3)).isoformat(),
                          "why": "Near the bottom of its 7-day range: wait a few days for a better price."})
            continue
        sells_a_day = f" about {sold_day:,.0f} sell a day." if sold_day else ""
        why = (f"Upper half of its 7-day range;{sells_a_day or ' a good price.'} {all_or_some}" if bp is not None and not pd.isna(bp) and float(bp) >= 0.55
               else (f"You're saving for riding{f' ({fmt(to_go)} to go)' if to_go else ''}: sell now; waiting for a better day "
                     f"gains less than a few days of farming. {all_or_some}" if saving else f"Fair price today. {all_or_some}"))
        if peer:
            why = f"{why} {peer}"
        if no_edge:
            why = f"{why} {no_edge}"
        hours, dep, how = duration_note(chunk, post, vendor)
        line = dict(_counted(_line(item, p["name"], chunk, post, "sell", f"{why} {how}", 2), r, post, _jump_words(r, post)),
                    hours=hours, deposit=dep)
        (sells if _worth(line) >= MIN_LINE_VALUE else small).append(line)

    # what he decided to sell (a target hit, a wager he is closing) first, then the most gold: a merchant's 1g 64s for
    # Silk Cloth comes before a 36s post (every line rides along; the short surfaces name the first MAX_SELLS)
    sells.sort(key=lambda x: (x["priority"] > 1, -_worth(x)))
    floor = alert_floor(settings, level)
    held_floor = min(floor, alert_floor(settings, level, "alerts.floor_held_gold"))
    batch = sell_batch(sells, cut, held_floor)
    buys = []
    for b in best:
        q = int(b.get("qty_in_budget", b.get("qty", 0)) or 0)
        if q <= 0:
            continue
        buys.append({"item": b["item"], "name": b["name"], "qty": q, "max_price": b["entry_max"], "kind": b["kind"],
                     "bet_id": b["id"], "target": b["target"], "target_date": b["target_date"], "why": b["rationale"]})
        if len(buys) >= MAX_BUYS:
            break

    crafts = [c for c in cooldowns if c.get("ready")][:4]
    mode = alert_mode(settings, level)
    alerts, quiet = split_alerts(anomalies, {x["item"] for x in sells + holds}, bool((cap.get("play_money") or {}).get("paused")),
                                 floor=floor, kept=supplies(kept), held_floor=held_floor, leveling=mode == "leveling")
    events = []
    for e in upcoming[:5]:
        days = (e.start - now).total_seconds() / 86400
        events.append({"id": e.id, "name": e.name, "start": e.start.isoformat(), "in_days": round(days, 1),
                       "confidence": e.confidence, "prep": _prep_note(e, days), "type": e.type})
    notes = []
    if data_ts is not None:
        age_h = (now - data_ts).total_seconds() / 3600
        if age_h > 3:
            notes.append(f"Prices are {age_h:.0f} hours old: the hourly collector has fallen behind (Status says why).")
    if not portfolio.get("positions"):
        notes.append("No inventory synced yet: install the addon and sync so sells and holds use what you actually own.")
    minutes = errand_minutes({"sell_batch": batch, "buy": buys, "craft": crafts})
    headline = headline_of({"sell": sells, "sell_batch": batch, "buy": buys, "craft": crafts, "alerts": alerts})
    return {
        "generated": now.isoformat(),
        "data_as_of": data_ts.isoformat() if data_ts else None,
        "headline": headline,
        "minutes": minutes,
        "capital": cap,
        "sell": sells,
        "sell_batch": batch,
        "small_stuff": small[:12],
        "kept": kept,
        "alert_floor": floor,
        "alert_floor_held": held_floor,
        "alert_mode": mode,
        "buy": buys,
        "hold": holds[:10],
        "craft": crafts,
        "alerts": alerts,
        "quiet_alerts": quiet,
        "events": events,
        "best_bets": best,
        "wild_bets": wild,
        "notes": notes,
        "posting_tip": "Equal prices sell newest-first in Forever, so matching the lowest price usually beats undercutting by a copper.",
    }


def headline_of(plan: dict) -> str:
    """The one-line count (the addon's window header and minimap tooltip). The pipeline recounts it once the buys come
    from the wager cards and spikes on what he gathers become headline alerts, so it never says "0 alerts" above one."""
    n = {k: len(plan.get(k) or []) for k in ("sell", "buy", "craft", "alerts")}
    n["buy"] += len(plan.get("wild") or [])       # a staked long shot is a buy too (the game's "Buy today" lists it)
    # a town trip under the floor isn't today's errand: the lines wait for a trip that is (sell_batch)
    sell = (f"{n['sell']} to sell" if (plan.get("sell_batch") or {}).get("clears", True)
            else f"{n['sell']} small sell{'s' if n['sell'] != 1 else ''} (not worth a trip yet)")
    return f"{sell}, {n['buy']} to buy, {n['craft']} cooldowns, {n['alerts']} alert{'s' if n['alerts'] != 1 else ''}"


def errand_minutes(plan: dict) -> int:
    """Minutes at the keyboard for the day's lines: the town trip when it is worth making (sell_batch: posting about
    20 seconds a line), a minute and a half a buy, one a cooldown. The pipeline recounts it with the headline once the
    buys come from the wager cards."""
    batch = plan.get("sell_batch") or {}
    buys = len(plan.get("buy") or []) + len(plan.get("wild") or [])
    return round(2 + (int(batch.get("minutes") or 0) if batch.get("clears") else 0) + buys * 1.5 + len(plan.get("craft") or []))


def _riding_to_go(cap: dict) -> int | None:
    rg = (cap or {}).get("reserve_goal") or {}
    if not rg.get("gold") or cap.get("gold") is None:
        return None
    return max(0, int(rg["gold"]) - riding_fund(cap))


def riding_fund(cap: dict) -> int:
    """Gold that counts toward the riding goal: everything on his characters except the War Chest money that isn't
    in a wager yet (that's play money, set aside on purpose)."""
    g = int((cap or {}).get("gold") or 0)
    pm = (cap or {}).get("play_money") or {}
    return max(0, g - int(pm.get("available") or 0))


def _forecast_peak(f, price: float) -> float | None:
    """The forecast's best point in today's prices: its medians are moves from its own level (a 12-hour median), so
    the move is applied to today's lowest listing (v2's best_median holds events, drift and the cost push only, as
    legacy's). None without a forecast."""
    if f is None or price <= 0 or not f.get("best_median"):
        return None
    lvl = f.get("level")
    lvl = float(lvl) if lvl is not None and not pd.isna(lvl) and float(lvl) > 0 else None
    if lvl is None:
        return None
    return price * float(f["best_median"]) / lvl


def _no_edge_words(f, mkt: float, now: datetime, saving: bool) -> str:
    """The words for a hold the raw forecast would have called but the forecast scorecard took away (its move falls
    in a kind of good and horizon where the forecast has not beaten "no change": forecast_scorecard.apply_summary)."""
    if f is None or f.get("edge") != "none" or f.get("best_median_raw") is None or pd.isna(f.get("best_median_raw")):
        return ""
    raw = dict(f)
    for c in ("best_median", "best_event_part", "best_drift_part"):
        if f"{c}_raw" in raw:
            raw[c] = raw[f"{c}_raw"]
    if not _hold_call(raw, mkt, now, saving):
        return ""
    return ("The forecast sees a rise on an event, but it has not beaten 'the price stays put' on this kind of good "
            "that far ahead: no edge, so no hold for it.")


def _hold_call(f, mkt: float, now: datetime, saving: bool) -> dict | None:
    """Hold for a forecast peak only when an event drives it (a trend is not a reason to wait), and while saving for
    riding only when it is near (14 days) and big (+25%); otherwise sell as you go."""
    if f is None or not f.get("best_median") or not f.get("best_target") or mkt <= 0:
        return None
    # the forecast's medians are moves from its own level (a 12-hour median), not from today's price
    lvl = f.get("level")
    lvl = float(lvl) if lvl is not None and not pd.isna(lvl) and float(lvl) > 0 else mkt
    gain = float(f["best_median"]) / lvl - 1
    try:
        when = datetime.fromisoformat(str(f["best_target"]))
    except ValueError:
        return None
    days = (when - now).total_seconds() / 86400
    if days <= 1:
        return None
    event_part = float(f.get("best_event_part") or 0)
    drift_part = float(f.get("best_drift_part") or 0)
    if event_part <= 0 or event_part < 0.6 * (event_part + max(drift_part, 0)):
        return None                                   # mostly trend, or no event at all
    need_gain, max_days = (SAVING_HOLD_GAIN, SAVING_HOLD_DAYS) if saving else (0.12, 90)
    if gain < need_gain or days > max_days:
        return None
    return {"until": when.isoformat(), "why": f"Forecast {fmt(mkt * (1 + gain))} by {when:%b} {when.day} ({gain:+.0%}) "
                                              f"on an event; start selling a day or two before."}


def sell_batch(sells: list[dict], cut: float = 0.05, floor: int = 0) -> dict | None:
    """One trip to town: everything worth posting or selling to a merchant, in one line. The trip is worth making
    when all it sells, after the cut, comes to `floor` or more (the floor applies to the trip, not each line); under
    it `clears` is False and the text says what it comes to and that the lines wait for his next time in town."""
    if not sells:
        return None
    gold = sum(int(round(_worth(x) * (1 if x["kind"] == "vendor" else 1 - cut))) for x in sells)
    posts = sum(1 for x in sells if x["kind"] != "vendor")
    vend = len(sells) - posts
    minutes = max(1, round(1 + 0.3 * posts + 0.1 * vend))
    what = []
    if posts:
        what.append(f"post {posts} item{'s' if posts != 1 else ''}")
    if vend:
        what.append(f"vendor {vend}")
    clears = gold >= int(floor or 0)
    text = (f"{' and '.join(what).capitalize()} in one visit: about {fmt(gold)}, {minutes} minute{'s' if minutes != 1 else ''}."
            if clears else
            f"Not worth a trip yet: about {fmt(gold)} in all; a trip is worth it from {fmt(floor)}. "
            f"{' and '.join(what).capitalize()} next time you're in town.")
    return {"count": len(sells), "posts": posts, "vendor": vend, "gold": gold, "minutes": minutes,
            "floor": int(floor or 0), "clears": clears, "text": text}


def alert_floor(settings, level: int | None, key: str = "alerts.floor_gold") -> int:
    """The least an alert must be worth to him (copper) at his level: `alerts.floor_gold` maps a character level to the
    floor from that level up ({1: 1.0, 60: 10.0}: 1g below 60, 10g at 60). `alerts.floor_held_gold` is the floor for
    selling what he already holds into a spike (one post, nothing to buy): 50s below 60 (owner, Dec 5), 5g at 60."""
    table = settings.get(key, None) if settings is not None else None
    if not isinstance(table, dict) or not table:
        return ALERT_WORTH if key == "alerts.floor_gold" else ALERT_WORTH // 2
    steps = sorted((int(k), float(v)) for k, v in table.items())
    lv = int(level or 0)
    gold = steps[0][1]
    for at, g in steps:
        if lv >= at:
            gold = g
    return int(round(gold * 10_000))


BUY_SIDE = ("crash", "cross_house", "cap_arb")   # ideas that start with buying: gold and time to tie up


def alert_mode(settings, level: int | None) -> str:
    """"leveling" or "gold". `alerts.mode` auto (the default): leveling while his highest synced level is under
    `alerts.gold_level` (60). The owner, Dec 4-5: leveling is the priority and gold work waits for 60 unless it beats
    what questing pays; in leveling mode Discord stays nearly silent (no buy-side ideas, only what clears the floor)."""
    mode = str((settings.get("alerts.mode", "auto") if settings is not None else "auto") or "auto").lower()
    if mode in ("leveling", "gold"):
        return mode
    try:
        gold_level = int(settings.get("alerts.gold_level", 60)) if settings is not None else 60
    except (TypeError, ValueError):
        gold_level = 60
    return "gold" if level is not None and int(level) >= gold_level else "leveling"


def alert_worth(a: dict) -> int:
    """Gold an alert is worth to him (copper), for ranking and for deciding whether it's a headline."""
    n = a.get("numbers") or {}
    t = a.get("type")
    if t == "vendor_arb":
        return int(n.get("profit") or 0)
    if t == "cap_arb":
        return int(float(n.get("edge") or 0) * 10)
    if t == "crash":
        return int(float(n.get("gain_per_unit") or 0) * float(n.get("units") or 0))
    if t == "spike":
        # only the units buyers take at the spike count: one absurd listing (Magefist Gloves at 44g, Skinning Knives
        # at 1g, Dec 2026) had no buyer at all, so selling into it was worth nothing however many he held
        units = float(n.get("held") or 0)
        if "sold_day" in n:
            units = min(units, float(n.get("sold_day") or 0))
        # and at what is left of the spike three hours on (anomalies.SPIKE_KEEP_3H): 34 spike alerts reached his phone
        # by Dec 7, 2 kept 90% of their price three hours on (docs/notes/accuracy-audit-2026-12-07.md)
        from .anomalies import spike_gain
        return int(spike_gain(units, float(n.get("min") or 0), float(n.get("median") or 0)))
    if t in ("supply_drop", "supply_surge"):
        return 0    # "hold" or "wait": information, no gold of its own (Dec 4 audit: all six such alerts were worth 0)
    return int(a.get("worth") or 0)


def supplies(kept: list[dict]) -> set[int]:
    """The items of `kept` he uses (tools, food, potions): not the goods he bought lately and may resell, which the plan
    also keeps (Craftsman's Writs bought Dec 1 to resell, Dec 5: their spike is his to sell into), nor an item he also
    holds units of for a wager (`wager`: a spike is his to sell those into)."""
    return {int(k["item"]) for k in kept or [] if not k.get("bought") and not k.get("wager")}


def _wager_units(tgt: dict | None, ex: dict | None, qty: int) -> int:
    """How many of the `qty` units he holds belong to a wager: one he is closing (ledger/exits.yaml), one he bought into
    (a purchase linked to its card, and today's view of it) or one he wrote down by hand. A card he placed and has not
    bought into holds nothing. `tgt`: his targets for the item (_targets_by_item), `ex`: the wager he is closing."""
    if ex:
        return min(qty, max(0, int(ex.get("qty") or 0)))
    for c in ([tgt] + list(tgt.get("others") or [])) if tgt else []:
        if c.get("bought") or c.get("hand") or c.get("today"):
            return min(qty, int(c.get("qty") or qty))
    return 0


def split_alerts(anomalies: list[dict], planned: set[int], paused: bool = False, floor: int = ALERT_WORTH,
                 kept: set[int] | None = None, held_floor: int | None = None,
                 leveling: bool = False) -> tuple[list[dict], list[dict]]:
    """(headline alerts worth at least `floor` to him, quiet one-liners). An item already in the sell or hold list gets
    one call: the alert keeps its numbers but points at the list instead of giving a second, different instruction.
    While the War Chest waits for riding, buy-and-relist ideas (crashes, Blackwater) are quiet lines. `kept`: his
    supplies and tools (plan "kept"), which he does not sell, so a spike or a supply move on them is worth nothing to
    him (two Skinning Knives made a "1.9g" spike alert, Nov 29). Nothing reaches the headlines below the floor: market
    moves, vendor price changes and spikes on what he gathers included. `held_floor`: the lower floor for a spike on
    what he already holds (selling it is one post; the owner, Dec 5: the Craftsman's Writ alert, about 50s, "a great
    alert"). `leveling` (alert_mode): buy-side ideas (crashes, Blackwater, the Black Market) stay quiet lines whatever
    the War Chest says, until 60."""
    kept = kept or set()
    held_floor = floor if held_floor is None else min(floor, held_floor)
    loud, quiet = [], []
    for a in anomalies:
        a = dict(a)
        if (paused or leveling) and a.get("type") in BUY_SIDE:
            a["quiet"] = True
        if a.get("item") in kept and a.get("type") in ("spike", "supply_drop", "supply_surge"):
            a["worth"], a["quiet"] = 0, True
        if "worth" not in a or a.get("worth") is None:
            a["worth"] = alert_worth(a)
        if a.get("item") in planned and a.get("type") in ("spike", "supply_drop", "supply_surge"):
            a["action"] = "It's in your Sell/Hold list above: that's the call for it."
        promoted = a.get("gathered") and a.get("type") == "spike" and a.get("item") not in kept
        own = a.get("type") == "spike" and float((a.get("numbers") or {}).get("held") or 0) > 0
        if a["worth"] >= (held_floor if own else floor) and (promoted or not a.get("quiet")):
            loud.append(a)
        else:
            quiet.append(a)
    loud.sort(key=lambda x: (-x["worth"], -x.get("severity", 0)))
    # quiet lines: what he holds first, then what is worth most to him. In the order they were found (by severity),
    # spikes on thin goods he does not hold pushed "Thorium Shells supply fell to 33%" (500 held) off the eight shown.
    quiet.sort(key=lambda x: (not (x.get("numbers") or {}).get("held"), -x["worth"], -x.get("severity", 0)))
    return loud[:MAX_ALERTS], quiet[:8]


def _pos(v) -> float | None:
    try:
        v = float(v)
    except (TypeError, ValueError):
        return None
    return None if math.isnan(v) or v <= 0 else v


def _post_price(r: pd.Series) -> float:
    """Match the lowest price, never undercut: Forever sells commodities cheapest first and, at an equal price, the
    newest listing first (selling research, Nov 28; the owner's Auctionator undercuts by 0). A small dump (a few
    units: betting.is_snipe's rule) 15% or more below the normal low is ignored: match the normal low instead.
    The normal low is the week's 25th percentile of the LOWEST listing. (It was the typical price's band, the cheapest
    15% of units, which sits above the lowest: ordinary walls read as dumps, and 80 Small Eggs would have gone up at
    2s 75c over 35 listed at 1s 90c.) Without a count of units at the low there is no telling a dump: match it."""
    mn = float(r.get("min") or 0)
    low = _pos(r.get("min_b25")) or _pos(r.get("min_b15"))
    if low and mn < low * 0.85:
        d5 = _pos(r.get("d5"))
        sold = _pos(r.get("sold_day_lo")) or 0.0
        if d5 is not None and d5 < max(5.0, 0.1 * sold):
            return low
    return mn


def _jump_words(r: pd.Series, post: float) -> str:
    """One more sentence for a sell line whose price to match is a fresh jump (analytics.jumps): what followed such
    jumps where it was measured (JUMP_STUDY). It is there so he doesn't count on a sale that mostly doesn't come
    the same day. The posting price stays the lowest listing: in the study a lower price did no better."""
    before, age = _pos(r.get("jump_from")), r.get("jump_age_h")
    if not before or age is None or pd.isna(age) or post < 1.5 * before:
        return _relist_words(r, post)
    ago = "within the last hour" if age < 0.75 else "an hour ago" if age < 1.5 else f"{age:.0f} hours ago"
    # "jumped from X, N hours ago": N counts from the snapshot that showed the jump, where the old level was already gone
    return (f" The lowest listing jumped from about {fmt(before)} {ago}. After such a jump ({JUMP_STUDY['where']}) nothing sold "
            f"at the new price in six hours half the time or more, and the price typically ended near "
            f"{fmt(before * JUMP_STUDY['level_6h'])}. This may sit; a lower price did no better.")


def _relist_words(r: pd.Series, post: float) -> str:
    """The same for a price that is one seller's buyout and relist (analytics.resets) on a good the jump sentence
    does not cover: what followed relists where it was measured (RELIST_STUDY). The posting price stays the lowest
    listing; the line stops reading like a sale that is about to happen."""
    before, age = _pos(r.get("reset_from")), r.get("reset_age_h")
    if not before or age is None or pd.isna(age) or post < 1.5 * before:
        return ""
    ago = "within the last hour" if age < 0.75 else "an hour ago" if age < 1.5 else f"{age:.0f} hours ago"
    return (f" The lowest listing is one seller's relist: it stood near {fmt(before)} {ago}. After such relists "
            f"({RELIST_STUDY['where']}) nothing sold at the new price in the first hour four times in five, and a third "
            f"were back near the old price within six hours. This may sit.")


def _line(item, name, qty, price, kind, why, priority) -> dict:
    return {"item": int(item), "name": name, "qty": int(qty), "price": int(round(price)), "kind": kind, "why": why, "priority": priority}


def _count_on(r: pd.Series, post: float) -> tuple[float, float] | None:
    """(what the totals count for a unit, the usual lowest listing) when the price to match is more than COUNT_ON_X
    times that usual low: the median of the last day's hourly lows, or of the week's where a day of them is missing.
    None when the price is within reach of it, or when nothing says what is usual."""
    usual = _pos(r.get("min_med_24h")) or _pos(r.get("min_b50"))
    if not usual or post <= COUNT_ON_X * usual:
        return None
    return COUNT_ON_X * usual, usual


def _counted(line: dict, r: pd.Series, post: float, tail: str = "") -> dict:
    """A sell line with what the totals count for it (`count`, per unit) and the sentence that says so, ahead of
    the study's sentence about the jump or relist (`tail`): the in-game page shows whole sentences up to a length,
    and this is the one he needs."""
    c = _count_on(r, post)
    if c is None:
        line["why"] += tail
        return line
    count, usual = c
    x = post / usual
    each = " each" if line["qty"] > 1 else ""
    line["count"] = int(round(count))
    line["why"] += (f" The price to match is {x:.1f}x where the lowest listing stood most of the last day ({fmt(usual)}): "
                    f"the total counts {fmt(count)}{each}."
                    + (f" At {FEW_BUY_X:.0f}x the usual low or more almost nothing sold where that was measured "
                       f"({RELIST_STUDY['where']})." if x >= FEW_BUY_X else "") + tail)
    return line


def _worth(x: dict) -> float:
    """What a sell line is counted at: its quantity at the price the totals count (`count`), else at its price."""
    return x["qty"] * (x.get("count") or x["price"])


def _targets_by_item(manual: list[dict], auto: list[dict], placed: list[dict] | None = None,
                     estimates: list[dict] | None = None, cut: float = 0.05) -> dict[int, dict]:
    """Open bets by item: recorded by hand, linked from a purchase, or a wager card you placed (Discord or the addon).
    A purchase carries the card he placed with its terms at the click (ledger.load_autobets). `estimates` are today's
    event and scout cards: for an item he bought into they are today's view of the same thesis, so when one aims
    lower than the card he placed and above what he paid after the cut, the plan holds for that nearer target and
    says what the placed card aimed at (his eggs: placed at "15% for 10s 66c by Dec 22"; today's scout card says
    4s 50c by Dec 23). The one he wrote down by hand wins; otherwise the nearest target, so the plan says "sell" at
    the first target a thesis reaches. The others ride along in `others`."""
    cands: dict[int, list[dict]] = {}
    for b in manual:
        if b.get("status", "open") == "open" and b.get("item_id") and b.get("target_copper"):
            cands.setdefault(int(b["item_id"]), []).append(
                {"id": b.get("id"), "target": int(b["target_copper"]), "qty": b.get("qty"),
                 "target_date": b.get("target_date"), "hand": True})
    bought: set[str] = set()
    bets: dict[int, dict] = {}
    for b in auto:
        if b.get("status", "open") == "open" and b.get("exit"):
            # he decided to sell it: nothing is held for it, and a re-issued card of the same wager isn't a target
            bought.add(_wager_key(b.get("suggestion")))
            continue
        if b.get("status", "open") == "open" and b.get("item") and b.get("target"):
            qty = int(b.get("qty") or 0)
            each = ledger_bet_cost(b) / qty if qty > 0 else None
            c = {"id": b.get("suggestion"), "target": int(b["target"]), "qty": b.get("qty"),
                 "target_date": b.get("target_date"), "bought": True, "each": each, "p_hit": b.get("p_hit")}
            cands.setdefault(int(b["item"]), []).append(c)
            bought.add(_wager_key(b.get("suggestion")))
            if str(b.get("kind") or "").split("-")[0] in ("event", "scout"):
                bets.setdefault(int(b["item"]), c)
    for e in estimates or []:
        bet = bets.get(int(e.get("item") or 0))
        if bet is None or not e.get("target") or str(e.get("kind")) not in ("event", "scout"):
            continue
        if bet["each"] and float(e["target"]) * (1 - cut) < bet["each"]:
            continue    # an estimate under what he paid is a warning (the forecast note says it), not a target
        cands[int(e["item"])].append({"id": e.get("id"), "target": int(e["target"]), "qty": bet["qty"],
                                      "target_date": e.get("by"), "today": True, "each": bet["each"], "p_hit": e.get("p_hit")})
    for c in placed or []:
        if c.get("decision") == "placed" and c.get("item") and c.get("target"):
            if _wager_key(c.get("id")) in bought:
                # the same wager he already bought into: a placed decision follows the card when it is re-issued
                # (wagers.apply_decisions), but the re-issue's target is priced from today's lowest listing, not from
                # what he paid. The purchase keeps the target he bought for (Thorium Shells: a re-issue at 38c would
                # have won as "the nearer target" over 1s 23c and sold 500 bought at 46c for 38c each)
                continue
            cands.setdefault(int(c["item"]), []).append(
                {"id": c.get("id"), "target": int(c["target"]), "qty": None, "target_date": c.get("by")})
    out = {}
    for item, cs in cands.items():
        seen, uniq = set(), []
        for c in cs:
            key = (c["target"], str(c.get("target_date") or "")[:10])
            if key not in seen:
                seen.add(key)
                uniq.append(c)
        best = min(uniq, key=lambda c: (not c.get("hand"), c["target"]))
        others = [c for c in uniq if c is not best]
        out[item] = dict(best, others=others) if others else best
    return out


def _wager_key(wid) -> str:
    """A wager without its day (ledger.wager_key)."""
    return ledger_wager_key(wid)


STANDING_SHARE = 0.01   # a standing listing is cheap when a day's deposit is under 1% of what the sale would bring


def standing_listing(tgt: dict, keep: int, cut: float, vendor: float, days: float | None) -> int | None:
    """The 24-hour deposit of a listing at the wager's target, when a day of it is cheap next to the sale (under 1%
    of the proceeds) and the target pays back what he paid; else None. A card's chance counts the target as reached
    when the lowest listing stands there for an hour and something sells: that is a listing waiting at the price,
    not a player who logs in ten minutes a day and posts once he sees it. On Nov 28 the eggs' lowest listing stood
    at 4s 12c and 4s 2c for an hour each and was 2s again by evening. 80 eggs cost 1s 92c a day to keep listed;
    500 Thorium Shells would cost 30s a day, so for them the advice stays "post when it gets there"."""
    each = tgt.get("each")
    if not each or not days or days <= 0 or keep <= 0:
        return None
    proceeds = keep * float(tgt["target"]) * (1 - cut)
    dep = deposit(keep, vendor, 24)
    return dep if proceeds > keep * float(each) and dep <= STANDING_SHARE * proceeds else None


def _hold_words(tgt: dict, keep: int, mn: float, cut: float, vendor: float = 0.0, days: float | None = None) -> str:
    """The hold line of an open wager: what he holds and paid, the target the plan holds for, how to be there when
    the price is (a standing listing when its deposit is cheap), and what else is known (the card he placed when
    today's estimate is nearer, another estimate, another wager)."""
    by = _when(tgt.get("target_date"))
    each = tgt.get("each")
    paid = f" ({keep}, paid {fmt(each)} each)" if each else ""
    p0 = tgt.get("p_hit")
    odds = f"{round(100 * float(p0))}%" if isinstance(p0, (int, float)) and 0 <= p0 <= 1 else ""
    dep = standing_listing(tgt, keep, cut, vendor, days)
    how = (f" List them at that price when you log in: 24 hours costs {fmt(dep)} in deposit (back if they sell) and "
           "catches a spike while you're away." if dep is not None else " Post them when it gets there.")
    why = (f"Your wager{paid}: hold for {fmt(tgt['target'])}" + (f" by {by:%b} {by.day}" if by else "")
           + ((", today's estimate" + (f" ({odds})" if odds else "")) if tgt.get("today") else "")
           + f" (the lowest listing is {fmt(mn)} now).{how}")
    for o in tgt.get("others") or []:
        ob = _when(o.get("target_date"))
        when = f" by {ob:%b} {ob.day}" if ob else ""
        p = o.get("p_hit")
        shot = f", a {round(100 * float(p))}% chance then" if isinstance(p, (int, float)) and 0 <= p <= 1 else ""
        if o.get("bought"):
            why += f" The card you placed aimed at {fmt(o['target'])}{when}{shot}."
        elif o.get("today"):
            now_p = f" ({round(100 * float(p))}%)" if isinstance(p, (int, float)) and 0 <= p <= 1 else ""
            why += f" Today's other estimate: {fmt(o['target'])}{when}{now_p}."
        else:
            why += f" Your other wager on it aims at {fmt(o['target'])}{when}: this one comes first."
    return why


def _when(v) -> datetime | None:
    """A bet's date (ISO text or a YAML date) as an aware UTC datetime; a bare date means the end of that day."""
    if v is None or v == "":
        return None
    try:
        t = pd.Timestamp(str(v))
    except (TypeError, ValueError):
        return None
    if len(str(v)) <= 10:
        t = t + pd.Timedelta(hours=23, minutes=59)
    return (t.tz_localize("UTC") if t.tzinfo is None else t.tz_convert("UTC")).to_pydatetime()


def _bet_running(tgt: dict, now: datetime) -> bool:
    """An open bet is still running until its date (a bet without a date runs until it's closed)."""
    by = _when(tgt.get("target_date"))
    return by is None or now <= by


def _prep_note(e, days: float) -> str:
    if e.type == "raid_unlock":
        day = e.start
        before = day - timedelta(days=2)
        if days > 3:
            return (f"Raid consumables have been falling into the raid: don't stock up early. Keep the raid mats you "
                    f"farm (fire-resistance fish and herbs) and list them on {before:%b} {before.day}-{(day - timedelta(days=1)).day}.")
        if days > -1:
            return "Sell into the rush (raid consumables, fire resistance, flasks); don't buy now."
        return "Post-unlock: prices settle; restock for the weekly raid cycle."
    if e.type == "holiday":
        return "Holiday items and cooking mats get a short bump; more players online."
    if e.type == "darkmoon_faire":
        return faire_note(e.start, days)
    return e.notes[:140] if e.notes else ""


FAIRE_ZONES = ("Elwynn Forest", "Mulgore")   # it alternates; November 2026's was in Elwynn Forest


def faire_zone(start: datetime) -> str:
    months = (start.year - 2026) * 12 + (start.month - 11)
    return FAIRE_ZONES[months % 2]


def faire_note(start: datetime, days: float) -> str:
    """In November the turn-ins traded 1.84x their vendor price on day 3 and were back at vendor price by the last
    day, with no run-up before (research/history, the Nov 9-16 event study)."""
    d2, d3 = start + timedelta(days=1), start + timedelta(days=2)
    where = faire_zone(start)
    if days > 0:
        return (f"Darkmoon Faire opens {start:%a %b} {start.day} in {where}. Keep the Vibrant Plumes and Torn Bear Pelts "
                f"you loot and post them on {d2:%b} {d2.day}-{d3.day}: in November turn-ins traded about 1.8x their "
                f"vendor price on day 3, then fell back.")
    if days > -3:
        return "Faire days 2-3: post your Faire turn-ins now (plumes, pelts, paws, tails); the bump fades by day 5."
    return "The Faire bump is over: turn-ins are back near their vendor price."


# ------------------------------------------------------------------------------------- one source of truth
def buys_from_cards(cards: list[dict]) -> tuple[list[dict], list[dict]]:
    """(solid buys, long shots) from the wager cards: only the staked ones you haven't skipped, with the card's own
    quantity and price. The Quest Log, the Auctionator list, Nixxle's `quests` and the brief all use these."""
    solid, wild = [], []
    for c in cards or []:
        if int(c.get("qty") or 0) <= 0 or c.get("decision") == "skipped":
            continue
        row = {"item": int(c["item"]), "name": c.get("name"), "qty": int(c["qty"]), "max_price": int(c.get("entry") or 0),
               "kind": c.get("kind"), "bet_id": c.get("id"), "target": int(c.get("target") or 0), "target_date": c.get("by"),
               "why": c.get("why") or "", "ev": c.get("ev"), "p_hit": c.get("p_hit"), "decision": c.get("decision")}
        (wild if str(c.get("kind", "")).startswith("wild") else solid).append(row)
    return solid, wild


# ------------------------------------------------------------------------------------------- riding pace
GOLD_HISTORY = "state/gold_history.json"


def track_gold(store, inv: dict | None, day: str, keep_days: int = 90) -> list[list]:
    """Record the gold on his characters once per market day (the latest sync wins) and return [[day, copper], ...]."""
    doc = store.read_json(GOLD_HISTORY, {}) or {}
    pts = [p for p in doc.get("points") or [] if isinstance(p, list) and len(p) == 2]
    chars = (inv or {}).get("chars") or {}
    if chars:
        g = sum(int(ch.get("money") or 0) + int((ch.get("mail") or {}).get("money") or 0) for ch in chars.values())
        pts = [p for p in pts if p[0] != day] + [[day, g]]
        pts = sorted(pts)[-keep_days:]
        if pts != doc.get("points"):
            store.write_json(GOLD_HISTORY, {"points": pts}, indent=None)
    return pts


LEVEL_HISTORY = "state/level_history.json"


def track_level(store, inv: dict | None, day: str, keep_days: int = 90) -> list[list]:
    """Record his highest character level once per market day (the latest sync wins) and return [[day, level], ...].
    The riding outlook reads how fast levels come from it (the addon syncs the level, not the experience)."""
    doc = store.read_json(LEVEL_HISTORY, {}) or {}
    pts = [p for p in doc.get("points") or [] if isinstance(p, list) and len(p) == 2]
    chars = (inv or {}).get("chars") or {}
    lv = max((int(ch.get("level") or 0) for ch in chars.values() if isinstance(ch, dict)), default=0)
    if lv > 0:
        pts = [p for p in pts if p[0] != day] + [[day, lv]]
        pts = sorted(pts)[-keep_days:]
        if pts != doc.get("points"):
            store.write_json(LEVEL_HISTORY, {"points": pts}, indent=None)
    return pts


def leveling_char(inv: dict | None) -> tuple[str | None, dict | None]:
    """(name, record) of his highest character: the one the level history follows (`track_level`)."""
    chars = {k: v for k, v in ((inv or {}).get("chars") or {}).items() if isinstance(v, dict)}
    if not chars:
        return None, None
    name = max(chars, key=lambda k: int(chars[k].get("level") or 0))
    return name, chars[name]


def xp_samples(df, name: str | None) -> list[dict]:
    """His XP samples (the addon's progress log, `ledger.load_income(store, "progress")`) for one character."""
    if df is None or getattr(df, "empty", True) or not name or "k" not in df:
        return []
    rows = df[(df["k"] == "xp") & (df.get("c", pd.Series(dtype=str)).astype(str).str.split("-").str[0] == name.split("-")[0])]
    keep = [c for c in ("t", "lvl", "xp", "max", "rest", "k") if c in rows]
    return rows[keep].to_dict("records")


def gold_pace(points: list[list], days: int = 14) -> float | None:
    """Copper a day, the least-squares slope over the last `days` market days; None with fewer than 3 days."""
    pts = sorted(points or [])[-days:]
    if len(pts) < 3:
        return None
    try:
        xs = [(datetime.fromisoformat(d) - datetime.fromisoformat(pts[0][0])).days for d, _ in pts]
    except ValueError:
        return None
    if xs[-1] - xs[0] < 2:
        return None
    ys = [float(g) for _, g in pts]
    mx, my = sum(xs) / len(xs), sum(ys) / len(ys)
    den = sum((x - mx) ** 2 for x in xs)
    return sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / den if den else None


def riding_status(cap: dict, points: list[list], levels: list[list] | None = None, now: datetime | None = None,
                  cfg: dict | None = None, sell_gold: int | None = None, spend_day: int | None = None) -> dict | None:
    """The riding goal, what counts toward it and the straight-line days at this week's pace; with `now`, also the
    outlook (riding.outlook): a P10-P90 date range from his gold and level history, which gate binds, what moves it."""
    rg = (cap or {}).get("reserve_goal") or {}
    if not rg.get("gold"):
        return None
    have = riding_fund(cap) if cap.get("gold") is not None else None
    pace = gold_pace(points)
    left = None if have is None else max(0, int(rg["gold"]) - have)
    eta = None
    if left == 0:
        eta = 0
    elif left and pace and pace > 0:
        eta = int(math.ceil(left / pace))
    out = {"goal": int(rg["gold"]), "have": have, "name": rg.get("name"), "eta_days": eta,
           "pace_day": None if pace is None else int(round(pace))}
    if now is not None and have is not None:
        clean = [p for p in levels or [] if isinstance(p, (list, tuple)) and len(p) == 2]
        level = int(sorted(clean)[-1][1]) if clean else None
        out["outlook"] = riding_mod.outlook(have, int(rg["gold"]), level, rg.get("level") if level is not None else None,
                                            points, clean, now, cfg, sell_gold, spend_day=spend_day)
    return out


# ------------------------------------------------------------------------------------ the goals after riding
def _slope(pts: list[tuple[date, float]]) -> float | None:
    """Units a day, the least-squares slope of (day, value) points; None with fewer than 3 points or under 2 days."""
    if len(pts) < 3:
        return None
    xs = [(d - pts[0][0]).days for d, _ in pts]
    if xs[-1] - xs[0] < 2:
        return None
    ys = [float(v) for _, v in pts]
    mx, my = sum(xs) / len(xs), sum(ys) / len(ys)
    den = sum((x - mx) ** 2 for x in xs)
    return sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / den if den else None


def _day_points(points) -> list[tuple[date, float]]:
    """[[day, value], ...] as sorted (date, value) pairs, the malformed ones left out."""
    out = []
    for p in points or []:
        if not isinstance(p, (list, tuple)) or len(p) != 2:
            continue
        try:
            out.append((date.fromisoformat(str(p[0])[:10]), float(p[1])))
        except (TypeError, ValueError):
            continue
    return sorted(out)


def _market_today(now: datetime | None, pts: list[tuple[date, float]]) -> date | None:
    """Today's market day (it starts 10:00 UTC); without a clock, the last day of the history."""
    if now is not None:
        n = now if now.tzinfo else now.replace(tzinfo=timezone.utc)
        return (n.astimezone(timezone.utc) - timedelta(hours=10)).date()
    return pts[-1][0] if pts else None


def _hours_week(cfg: dict) -> tuple[float, float, float] | None:
    """(low, middle, high) hours of play a week from `goals.leveling.hours_week` (a number or [low, high])."""
    hw = cfg.get("hours_week")
    try:
        if isinstance(hw, (list, tuple)) and len(hw) == 2:
            lo, hi = sorted(float(x) for x in hw)
        elif hw is not None:
            lo = hi = float(hw)
        else:
            return None
    except (TypeError, ValueError):
        return None
    if lo <= 0:
        return None
    return lo, (lo + hi) / 2, hi


def played_week(days: dict | None, now: datetime | None, window: int = 7, min_days: float = 3.0,
                tz=None) -> dict | None:
    """The hours a week he is logged in on the leveling character, measured: Accountant Classic's minutes online per
    day of his local calendar (`ledger.ACCOUNTANT_DAYS`, the character's entry: {YYYY-MM-DD: {min, ...}}).

    Dec 18: the date at the 30-40 hours a week he expected (Dec 14) said Jan 2; his synced days said about 10 a week
    on the priest. The window is the last `window` local days, from the first day Accountant recorded at the
    earliest (it was installed Dec 14; that day from its first hour on record), up to yesterday; today counts, by the share of it gone by, only once it has
    minutes (a morning before he plays is not a day off). A day with no entry inside the window is a day he did not
    log in. {hours_week, hours (logged in, in the window), days (the window's length in days), since, until} or None
    with under `min_days` of window."""
    if not days or not now:
        return None
    from zoneinfo import ZoneInfo

    tz = tz or ZoneInfo("America/Phoenix")
    local = (now if now.tzinfo else now.replace(tzinfo=timezone.utc)).astimezone(tz)
    today = local.date()
    mins: dict[date, float] = {}
    for k, v in days.items():
        try:
            d = date.fromisoformat(str(k)[:10])
            m = float((v or {}).get("min") or 0)
        except (TypeError, ValueError, AttributeError):
            continue
        if d <= today and m == m and m > 0:
            mins[d] = mins.get(d, 0.0) + m
    known = [date.fromisoformat(str(k)[:10]) for k in days if re.fullmatch(r"\d{4}-\d{2}-\d{2}", str(k)[:10])]
    if not known:
        return None
    first = min(known)
    start = max(first, today - timedelta(days=window - 1))
    span = float((today - start).days)                        # closed days: start .. yesterday
    begin = datetime.combine(start, datetime.min.time(), tz)
    if start == first:
        # the first day's records start when Accountant was installed (Dec 14, 7 pm): count from that hour
        hrs = [int(h) for h, m in ((days.get(first.isoformat()) or {}).get("hours") or {}).items()
               if str(h).isdigit() and float(m or 0) > 0]
        span -= min(hrs) / 24.0 if hrs else 0.0
        begin += timedelta(hours=min(hrs) if hrs else 0)
    if mins.get(today):
        span += (local - datetime.combine(today, datetime.min.time(), tz)).total_seconds() / 86400.0
    if span < min_days:
        return None
    hours = sum(m for d, m in mins.items() if start <= d <= today) / 60.0
    return {"hours_week": round(hours / span * 7.0, 1), "hours": round(hours, 1), "days": round(span, 1),
            "since": start.isoformat(), "until": today.isoformat(), "start_ts": int(begin.timestamp())}


def played_days(store, name: str | None) -> dict:
    """Accountant Classic's days for one character (`played_week`'s input); {} without them."""
    from . import ledger as ledger_mod

    if not name:
        return {}
    try:
        acct = store.read_json(ledger_mod.ACCOUNTANT_DAYS, {}) or {}
    except Exception:  # noqa: BLE001  a damaged file only loses the measured hours
        return {}
    got = acct.get(str(name).split("|")[-1].split("-")[0]) if isinstance(acct, dict) else None
    return got if isinstance(got, dict) else {}


def leveling_status(levels: list[list] | None, now: datetime | None, cfg: dict | None, char: dict | None = None,
                    progress: list[dict] | None = None, played: dict | None = None) -> dict | None:
    """Fast leveling to the target level (60) by a date (the first raid week).

    Counted in experience, not levels: a level in the 50s takes up to 2.3 times the XP of level 40 (`wowgold.xp`), so
    a straight line through his levels promised dates the last levels can't keep.

    {level, target, by, days_left, need_day (levels a day the date needs), done, on_track, eta, eta_days, basis
    ("hours": the hours a week he plays, `hours_week`, at his XP an hour; "history": the XP slope of his level
    history over the last `pace_days` days), pace_day (the headline's pace as levels a day at the levels ahead, so
    levels to go over it is about the days), xp_left, hours: {left, xp_hour, rate ("measured" from the addon's XP
    samples, "played" from `xp_hour`, his /played history named by `xp_hour_from` in rate_from, or "prior"),
    week [low, mid, high], dates [late, mid, early], week_from ("played": his measured logged-in hours, `played`;
    "stated": `hours_week`), need_week (logged-in hours a week the raid date needs)} or None, history: {xp_day, eta,
    window} or None, played}. `char` is the leveling character's record (level, xp, xpMax: how far into the level he
    is); `progress` his XP samples; `played` his measured hours a week (`played_week`), which replace `hours_week`
    unless `hours_from: stated`. None without a level history or a target."""
    from . import xp as xp_mod

    cfg = cfg or {}
    pts = _day_points(levels)
    if not pts or not cfg.get("target_level"):
        return None
    level, target = int(pts[-1][1]), int(cfg["target_level"])
    frac = 0.5
    if char and int(char.get("level") or 0) == level and float(char.get("xpMax") or 0) > 0:
        frac = max(0.0, min(0.99, float(char.get("xp") or 0) / float(char["xpMax"])))
    today = _market_today(now, pts)
    by = None
    try:
        by = date.fromisoformat(str(cfg.get("by"))[:10]) if cfg.get("by") else None
    except ValueError:
        by = None
    out = {"level": level, "target": target, "by": by.isoformat() if by else None,
           "days_left": (by - today).days if by and today else None, "pace_day": None, "need_day": None,
           "eta": None, "on_track": None, "done": level >= target, "pace_window": int(cfg.get("pace_days") or 10),
           "basis": None, "hours": None, "history": None, "xp_left": 0, "played": played or None}
    if out["done"]:
        out["on_track"] = True
        return out
    left_xp = xp_mod.left(level, frac, target)
    out["xp_left"] = int(round(left_xp))
    togo = target - level
    if out["days_left"] is not None and out["days_left"] > 0:
        out["need_day"] = round(togo / out["days_left"], 3)
    # his levels so far, as XP: each day's level read as halfway through it (the offset cancels in the slope)
    window = out["pace_window"]
    recent = [(d, xp_mod.total(int(v), 0.5)) for d, v in pts if d >= pts[-1][0] - timedelta(days=window)]
    xp_day = _slope(recent)
    if xp_day is not None and today:
        hist = {"xp_day": int(round(xp_day)), "window": window, "eta": None}
        if xp_day > 0:
            hist["eta"] = (today + timedelta(days=int(math.ceil(left_xp / xp_day)))).isoformat()
        out["history"] = hist
    # the hours he plays a week: measured from Accountant Classic once it covers `played_week`'s days (Dec 18: about
    # 10 logged in on the priest against the 30-40 he expected, which had put 60 on Jan 2), else the hours he stated;
    # at his own XP an hour once the addon has measured it, else his /played table, else the bracket prior
    weeks, week_from = _hours_week(cfg), "stated"
    if played and played.get("hours_week") is not None and str(cfg.get("hours_from") or "played") != "stated":
        h = max(0.0, float(played["hours_week"]))
        weeks, week_from = (h, h, h), "played"
    if weeks and today:
        # his own samples replace the /played table only once they hold as many hours, over as many days, as the
        # measured rates ask of a live line (config/measured_rates.yaml live_min_hours, live_min_days). Dec 17: 2.1
        # hours of samples, 1.75 of them a profession evening at 0 XP, read as 7.5k an hour and moved 60 from Jan 2
        # to Feb 12 on the brief and the addon, while the coach page's own rates still called them too few.
        seen = xp_mod.measured_rate(progress or [])
        thin = None
        if seen and (seen["hours"] < float(cfg.get("measured_min_hours", 8))
                     or seen.get("days", 0) < int(cfg.get("measured_min_days", 3))):
            thin, seen = seen, None
        table = cfg.get("xp_hour") or None
        logged = None
        if seen and week_from == "played":
            # the hours a week are Accountant's logged-in hours, AFK included; the samples' rate counts only the
            # stretches that earned XP (the addon samples on XP, so an AFK hour leaves no samples). Dec 20: 60k an
            # hour "measured" (40k once the level-up samples were fixed) against 16.5 logged-in hours a week said
            # Jan 2 and "on track", while the XP he actually earned in those hours (351k in 13.9) said Jan 21. The
            # date multiplies hours by a rate, so both are counted in logged-in hours: the XP earned since the
            # window opened over the hours Accountant logged in it.
            logged = xp_mod.logged_rate(progress or [], played.get("start_ts"), played.get("hours"))
        if seen and logged:
            hrs, rate, basis = xp_mod.hours_left(level, frac, target, xp_hour=logged["xp_hour"]), logged["xp_hour"], "logged"
        elif seen:
            hrs, rate, basis = xp_mod.hours_left(level, frac, target, xp_hour=seen["xp_hour"]), seen["xp_hour"], "measured"
        else:
            hrs = xp_mod.hours_left(level, frac, target, table=table)
            rate, basis = (left_xp / hrs if hrs else None), ("played" if table else "prior")
        dates = [(today + timedelta(days=int(math.ceil(hrs / (w / 7.0))))).isoformat() if w > 0 else None
                 for w in weeks]
        need_week = None
        if out["days_left"] is not None and out["days_left"] > 0:
            need_week = round(hrs / (out["days_left"] / 7.0), 1)
        out["hours"] = {"left": round(hrs, 1), "xp_hour": int(round(rate)) if rate else None, "rate": basis,
                        "week_from": week_from, "need_week": need_week,
                        "rate_from": (cfg.get("xp_hour_from") or "your /played history") if basis == "played" else None,
                        "measured_hours": seen["hours"] if seen else None,
                        "active_xp_hour": int(round(seen["xp_hour"])) if seen else None,
                        "active_share": (round(min(1.0, seen["hours"] / logged["hours"]), 2)
                                         if seen and logged and logged["hours"] else None),
                        "sampled_hours": thin["hours"] if thin else None,
                        "week": [round(w, 1) for w in weeks], "dates": dates}
    if out["hours"] and out["hours"]["dates"][1]:
        eta = date.fromisoformat(out["hours"]["dates"][1])
        out["basis"] = "hours"
    elif out["history"] and out["history"]["eta"]:
        eta = date.fromisoformat(out["history"]["eta"])
        out["basis"] = "history"
    else:
        eta = None
    out["rested"] = _rested(level, char, progress, out["days_left"], left_xp)
    if eta and today:
        days = max(1, (eta - today).days)
        out["eta"], out["eta_days"] = eta.isoformat(), (eta - today).days
        out["pace_day"] = round((togo - frac) / days, 3)
        if by:
            out["on_track"] = eta <= by
    elif (out["history"] is not None or out["hours"]) and by:
        out["on_track"] = False          # no levels in the window and no hours played: the date isn't reached
        out["pace_day"] = 0.0
    return out


def _rested(level: int, char: dict | None, progress: list[dict] | None, days_left: int | None,
            xp_left: float) -> dict | None:
    """His rested bar and what it is worth (Dec 18): rested XP doubles kill XP until spent and refills while he is
    away, yet his XP is mostly quest turn-ins (62-88% at 45-47), so most of it waits unspent while it refills about
    a sixth of a level a day. {xp, of_level, day (rest a day away, measured from his samples, else None), spent and
    gained (rest his play spent against the XP it earned, last 7 days), cap_days (days away until the bar stops
    growing), to_raid (rest that refills by the raid date, capped at what 60 still needs)} or None without a bar."""
    from . import xp as xp_mod

    if not char or int(char.get("level") or 0) != level or level >= xp_mod.CAP:
        return None
    try:
        rest, mx = float(char.get("xpRested")), float(char.get("xpMax") or xp_mod.TO_NEXT[level])
    except (TypeError, ValueError):
        return None
    if rest != rest or rest < 0 or mx <= 0:
        return None
    use = xp_mod.rested_use(progress or [])
    day = use["day_frac"] * mx if use and use.get("day_frac") else None
    cap = xp_mod.REST_CAP * mx
    out = {"xp": int(rest), "of_level": round(rest / mx, 3), "day": int(round(day)) if day else None,
           "spent": use["spent"] if use else None, "gained": use["gained"] if use else None,
           "cap_days": round(max(0.0, cap - rest) / day, 1) if day else None, "to_raid": None}
    if day and days_left and days_left > 0:
        out["to_raid"] = int(min(xp_left, rest + day * days_left))
    return out


def gold_status(points: list[list] | None, capital: dict | None, now: datetime | None = None) -> dict | None:
    """The gold scoreboard: {have (copper, the latest point), week (the change over the last `goals.gold.week_days`
    days), pace_day (that change a day, None until 3 points over 2 days), since (the day the week is counted from)}. Both count only
    from the latest done goal's `done_on` on, so the purchase of a goal (riding on Dec 12) is not a loss. None without
    points."""
    capital = capital or {}
    pts = _day_points(points)
    if not pts:
        return None
    week_days = int(((capital.get("goals") or {}).get("gold") or {}).get("week_days") or 7)
    done = []
    for g in capital.get("reserve_goals") or []:
        if isinstance(g, dict) and g.get("done") and g.get("done_on"):
            try:
                done.append(date.fromisoformat(str(g["done_on"])[:10]))
            except ValueError:
                continue
    floor = max(done) if done else None
    today = _market_today(now, pts) or pts[-1][0]
    start = today - timedelta(days=week_days)
    if floor and floor > start:
        start = floor
    counted = [p for p in pts if p[0] >= start] or pts[-1:]
    base = counted[0]
    # the pace is the counted change over its days, so the line never says "+91s since Dec 12. About -1g 46s a day"
    # (Dec 16: a least-squares slope through five points was pulled down by one high day, Dec 13, while the change
    # since riding was up); None until 3 points over 2 days
    span = (pts[-1][0] - base[0]).days
    pace = (pts[-1][1] - base[1]) / span if len(counted) >= 3 and span >= 2 else None
    return {"have": int(pts[-1][1]), "week": int(pts[-1][1] - base[1]), "since": base[0].isoformat(),
            "pace_day": None if pace is None else int(round(pace)), "week_days": week_days,
            "short": bool(floor and floor > today - timedelta(days=week_days))}


def leveling_step(lv: dict) -> dict:
    """The leveling line of "Your next 10 minutes": where his level is, the date at the hours he plays (or at his
    recent pace) and what the raid date needs."""
    day = riding_mod.describe_day
    by = day(lv.get("by")) if lv.get("by") else None
    if lv.get("done"):
        return {"kind": "leveling", "title": f"Level {lv['level']}: you made {lv['target']}",
                "detail": f"Level {lv['target']} reached" + (f" ahead of the raid week of {by}." if by else "."),
                "minutes": 0, "gold": None, "items": []}
    hrs, hist, need = lv.get("hours"), lv.get("history"), lv.get("need_day")
    title = f"Level {lv['level']} of {lv['target']}"
    played = bool(hrs and hrs.get("week_from") == "played")
    if lv.get("eta") and lv.get("basis") == "hours":
        title += f": about {day(lv['eta'])} at " + (f"your {_h(hrs['week'][1])} hours a week" if played
                                                     else f"{_h(hrs['week'][1])} hours a week")
    elif played and not hrs["dates"][1]:
        title += ": no play logged on this character this week"
    elif lv.get("eta"):
        title += f": about {day(lv['eta'])} at your pace"
    elif by:
        title += f" by {by}"
    lines = []
    if hrs:
        rate = (f"your own {_k(hrs['xp_hour'])} XP a logged-in hour" if hrs["rate"] == "logged"
                else f"your own {_k(hrs['xp_hour'])} XP an hour" if hrs["rate"] == "measured"
                else f"about {_k(hrs['xp_hour'])} XP an hour, from {hrs.get('rate_from')}" if hrs["rate"] == "played"
                else f"about {_k(hrs['xp_hour'])} XP an hour, a guide's rate until your own XP samples sync")
        lo, _mid, hi = hrs["week"]
        late, _m, early = hrs["dates"]
        pw = lv.get("played") or {}
        if played:
            # first, so the addon's 320 characters keep it: what he plays against what the raid date asks
            line = (f"You were logged in about {_h(hrs['week'][1])} hours a week on this character since "
                    f"{day(pw.get('since'))}")
            if hrs.get("need_week") and by:
                line += (f"; the raid week of {by} needs about {_h(hrs['need_week'])} hours a week "
                         f"({_h(hrs['need_week'] / 7)} a day)")
            lines.append(line + ".")
        lines.append(f"About {round(hrs['left'])} hours of play left ({_k(lv['xp_left'])} XP at {rate}).")
        if not played and lo != hi:
            lines.append(f"{_h(lo)} to {_h(hi)} hours a week: {day(early)} to {day(late)}.")
        if hrs["rate"] == "logged" and hrs.get("active_xp_hour") and hrs.get("active_share") is not None:
            lines.append(f"While XP comes in you earn {_k(hrs['active_xp_hour'])} an hour; about "
                         f"{round(hrs['active_share'] * 100)}% of your logged-in time earned XP.")
    if hist:
        lines.append(f"At your last {hist['window']} days' pace, {day(hist['eta'])}." if hist.get("eta")
                     else f"No XP in your last {hist['window']} days.")
    rl = rested_line(lv.get("rested"), by)
    if rl:
        lines.append(rl)
    last = None
    if played and hrs.get("need_week") and by:
        pass                             # the hours line above already says what the raid week needs
    elif need is not None and by:
        last = f"The raid week of {by} needs {need:.2f} levels a day"
    elif by and lv.get("days_left") is not None and lv["days_left"] <= 0:
        last = f"The raid week of {by} has come"
    track = {True: ": on track.", False: ": behind, so leveling comes before gold work."}.get(lv.get("on_track"), ".")
    if last:
        lines.append(last + track)
    elif track != ".":
        lines.append(("On track." if lv.get("on_track") else "Behind, so leveling comes before gold work."))
    if not hrs and not hist:
        lines.append("Your pace shows after 3 days of synced levels.")
    detail = " ".join(lines)
    return {"kind": "leveling", "title": title, "detail": detail, "minutes": 0, "gold": None, "items": []}


def rested_line(r: dict | None, by: str | None = None) -> str | None:
    """One line on his rested bar: what it holds, how fast it refills, and that kills spend it while quest turn-ins
    don't. None when the bar is under a tenth of the level (nothing to call)."""
    if not r or r.get("of_level", 0) < 0.1:
        return None
    share = r["of_level"]
    of = ("a full level" if share >= 0.95 else "half a level" if 0.4 <= share <= 0.6
          else f"{round(share * 100)}% of a level")
    line = f"Rested: {_k(r['xp'])} XP ({of})"
    if r.get("day"):
        line += f", and time away adds about {_k(r['day'])} a day"
        if r.get("cap_days") is not None and r["cap_days"] < 3:
            line += (" but it is full now" if r["cap_days"] <= 0 else
                     f" until it fills in about {max(1, round(r['cap_days']))} days")
    line += ". Kills count double until it's spent; quest turn-ins don't use it."
    if r.get("spent") is not None and r.get("gained"):
        line += f" Your last week's play spent {_k(r['spent'])} of it in {_k(r['gained'])} XP"
        line += (", so start a session with a dungeon or a hub of kill quests." if r["spent"] < 0.5 * r["xp"]
                 else ".")
    if r.get("to_raid") and by:
        line += f" Spent every day, it is about {_k(r['to_raid'])} extra XP by {by}."
    return line


def _h(x: float) -> str:
    """Hours as a short number: 35, 32.5, 3.7."""
    return f"{round(float(x), 1):g}"


def _k(x: float | None) -> str:
    """A big count in thousands or millions: 45k, 2.2M."""
    x = float(x or 0)
    return f"{x / 1e6:.1f}M" if x >= 1e6 else f"{x / 1e3:.0f}k"


def gold_step(gd: dict) -> dict:
    """The gold scoreboard line: gold now, this week's change (from the last goal purchase on) and the pace. Gold work
    stays below leveling: it is only worth his time where it beats what normal play pays (owner, Dec 4)."""
    week, since = int(gd.get("week") or 0), gd.get("since")
    span = f"since {riding_mod.describe_day(since)}" if since else "this week"
    # "this week" when the count goes a full week back; "since Dec 12" when a goal purchase cut the week short
    title_span = span if gd.get("short") else "this week"
    change = f"+{fmt(week)}" if week > 0 else (f"-{fmt(-week)}" if week < 0 else "even")
    title = f"Gold: {fmt(gd.get('have'))}, {change} {title_span}"
    if gd.get("pace_day") is not None:
        detail = f"About {fmt(gd['pace_day'])} a day {span}."
    else:
        detail = f"Counted {span}; a pace shows after 3 days of synced gold."
    flow = gd.get("flow") or {}
    if flow.get("bought") or flow.get("sold"):
        # the change above is net of what he bought: say both sides, so a week of buying doesn't read as no income
        detail += f" Your auctions brought {fmt(flow.get('sold') or 0)} and you bought {fmt(flow.get('bought') or 0)} there."
    detail += " Gold work is worth your time only where it beats what normal play pays: leveling comes first."
    bl = budget_line(gd.get("budget"))
    if bl:
        # first, so the addon's 320 characters keep it: what the raid date costs against where his pace gets him
        detail = bl + " " + detail
    return {"kind": "gold", "title": title, "detail": detail, "minutes": 0, "gold": None, "items": []}


def level_by(lv: dict | None) -> int | None:
    """The level his leveling forecast reaches by its date (`leveling_status`): the target when he is on track, else
    the level the same XP pace gets him to in the days left (XP taken as even over the days to his forecast date).
    None without a forecast."""
    from . import xp as xp_mod

    if not lv or lv.get("level") is None:
        return None
    level, target = int(lv["level"]), int(lv.get("target") or xp_mod.CAP)
    if lv.get("done") or lv.get("on_track"):
        return target
    left, eta_days, days_left = lv.get("xp_left"), lv.get("eta_days"), lv.get("days_left")
    if not left or not eta_days or days_left is None:
        return level
    remaining = float(left) * max(0.0, 1.0 - float(days_left) / float(eta_days))
    reached = level
    for cand in range(level + 1, target + 1):
        if xp_mod.left(cand, 0.0, target) >= remaining:
            reached = cand
    return reached


def budget_status(capital_cfg: dict | None, gd: dict | None, shopping: dict | None = None,
                  now: datetime | None = None, lv: dict | None = None) -> dict | None:
    """The gold the raid date asks for (`capital.goals.gold.budget`), in the plan's order, against the gold his pace
    gets him by then. Each line is a fixed sum (`gold`), a goal's sum (`goal`: a key of `capital.goals`, e.g. the
    Tailoring switch's 40g), a sum by level (`levels`: {48: 5.6, ...}, class training, paid as he levels) or what a
    shopping list's groups still cost today (`shopping` + `groups`, after what he holds). A line drops out once `done`
    (or, for a goal, once its reserve goal is marked done).

    A line can wait for a level (owner's plan, Dec 19: the buys come due with the levels, not with the date). `lv` is
    his leveling forecast (`leveling_status`): a `levels` line counts the levels above his own up to the one his pace
    reaches by the date (`level_by`), and a line with `from_level` above that level goes to `later` instead of the
    sum. Without `lv` every line and every level counts, as before.

    {by, days_left, have, pace_day, at_by (copper his pace reaches by `by`; his gold now when the pace is unknown or
    falling), need (the lines' sum), short (need - at_by, at least 0), more_day (extra copper a day that covers
    everything), level_by, lines: [{id, name, gold, estimate, covered (inside at_by, in order), when (the day his pace
    reaches the running sum; None when it never does)}], later: [{id, name, gold, estimate, from_level}]}. None
    without a budget or a gold reading."""
    capital_cfg = capital_cfg or {}
    goals = capital_cfg.get("goals") or {}
    cfg = (goals.get("gold") or {}).get("budget") or {}
    if not cfg.get("lines") or not gd or gd.get("have") is None:
        return None
    try:
        by = date.fromisoformat(str(cfg.get("by") or (goals.get("leveling") or {}).get("by"))[:10])
    except ValueError:
        return None
    today = _market_today(now, []) or date.today()
    done_goals = {str(g.get("id")) for g in capital_cfg.get("reserve_goals") or [] if isinstance(g, dict) and g.get("done")}
    lists = {str(x.get("id")): x for x in (shopping or {}).get("lists") or [] if isinstance(x, dict)}
    reach = level_by(lv)
    level = int(lv["level"]) if lv and lv.get("level") is not None else None
    lines, later = [], []
    for ln in cfg["lines"]:
        if not isinstance(ln, dict) or ln.get("done") or (ln.get("done_with") and str(ln["done_with"]) in done_goals):
            continue
        cost, name = None, str(ln.get("name") or ln.get("id") or "?")
        if isinstance(ln.get("levels"), dict):
            # paid at the trainer as he levels: the levels still ahead of him, up to the one his pace reaches
            steps = sorted((int(k), float(v)) for k, v in ln["levels"].items() if _is_num(k) and _is_num(v))
            ahead = [(k, v) for k, v in steps if level is None or k > level]
            due = [(k, v) for k, v in ahead if reach is None or k <= reach]
            rest = [(k, v) for k, v in ahead if reach is not None and k > reach]
            if rest:
                later.append({"id": str(ln.get("id") or ""), "name": name,
                              "gold": int(round(sum(v for _, v in rest) * 10_000)), "estimate": bool(ln.get("estimate")),
                              "from_level": rest[0][0]})
            if not due:
                continue
            cost = int(round(sum(v for _, v in due) * 10_000))
            if rest or level is not None:
                name = f"{name} to {due[-1][0]}"
        elif ln.get("shopping"):
            lst = lists.get(str(ln["shopping"]))
            if lst is None:
                continue                 # the list is gone (or not built this run): nothing to count
            groups = {str(g) for g in ln.get("groups") or []}
            cost = sum(int(x.get("cost") or 0) for x in lst.get("lines") or []
                       if x.get("kit") and (not groups or str(x.get("group")) in groups))
        elif ln.get("goal"):
            g = goals.get(str(ln["goal"])) or {}
            cost = int(round(float(g["gold"]) * 10_000)) if g.get("gold") is not None else None
        elif ln.get("gold") is not None:
            cost = int(round(float(ln["gold"]) * 10_000))
        if not cost or cost <= 0:
            continue
        row = {"id": str(ln.get("id") or ""), "name": name, "gold": cost, "estimate": bool(ln.get("estimate"))}
        frm = int(ln["from_level"]) if _is_num(ln.get("from_level")) else None
        if frm is not None and reach is not None and frm > reach:
            later.append({**row, "from_level": frm})     # his pace doesn't reach that level by the date: not due yet
            continue
        lines.append(row)
    if not lines:
        return None
    have, pace = int(gd["have"]), gd.get("pace_day")
    days_left = max(0, (by - today).days)
    grow = pace if pace is not None and pace > 0 else 0
    at_by = have + grow * days_left
    cum = 0
    for ln in lines:
        cum += ln["gold"]
        ln["covered"] = cum <= at_by
        ln["when"] = (today.isoformat() if cum <= have
                      else (today + timedelta(days=math.ceil((cum - have) / grow))).isoformat() if grow else None)
    short = max(0, cum - at_by)
    return {"by": by.isoformat(), "days_left": days_left, "have": have, "pace_day": pace, "at_by": int(at_by),
            "need": int(cum), "short": int(short),
            "more_day": int(math.ceil(short / days_left)) if short and days_left else None, "level_by": reach,
            "pressing": cfg.get("pressing", True) is not False, "lines": lines, "later": later}


def _is_num(v) -> bool:
    try:
        float(v)
    except (TypeError, ValueError):
        return False
    return True


def _gold_round(c: int) -> str:
    """A budget sum in whole gold ("about 156g"); under 10g it keeps the silver (fmt)."""
    return f"{round(c / 10_000)}g" if c >= 100_000 else fmt(c)


def budget_line(b: dict | None) -> str | None:
    """One or two sentences for the gold scoreboard: what the raid date costs, line by line, and what his pace covers.
    "Before Jan 12 your buys come to about 66g: the Tailoring switch 40g, class training to 52 23g (a guess),
    Enchanting to 225 3g 5s. At 42s a day you'll have about 21g by then: not enough for the Tailoring switch yet; all
    of it needs about 2g more a day. Waiting for level 58: the raid kit's core 21g. The supplies you hold beyond your
    kits would sell for about 8g.\""""
    if not b or not b.get("lines"):
        return None
    by = riding_mod.describe_day(b["by"])
    parts = ", ".join(f"{ln['name']} {_gold_round(ln['gold'])}" + (" (a guess)" if ln.get("estimate") else "")
                      for ln in b["lines"])
    head = f"Before {by} your buys come to about {_gold_round(b['need'])}: {parts}."
    pace = b.get("pace_day")
    if not b.get("pressing", True):
        # owner, Dec 19: "I'm not immediately concerned with gold - that's a longer term goal". The order and the
        # sums, no verdict on his pace and no gold a day to find.
        out = f"Your next buys, in order: {parts}."
    elif not b["short"]:
        if b["have"] >= b["need"]:
            out = f"{head} You have it all now."
        else:
            out = f"{head} At {fmt(pace)} a day you get there by about {riding_mod.describe_day(b['lines'][-1]['when'])}."
    else:
        covered = [ln for ln in b["lines"] if ln["covered"]]
        reach = (f"At {fmt(pace)} a day you'll have about {_gold_round(b['at_by'])} by then" if pace and pace > 0
                 else f"Your gold hasn't grown this week, so it is about {_gold_round(b['have'])} by then")
        if covered:
            cover = f"enough for {_and([ln['name'] for ln in covered])}"
        else:
            cover = f"not enough for {b['lines'][0]['name']} yet"
        tail = f"; all of it needs about {fmt(b['more_day'])} more a day" if b.get("more_day") else ""
        out = f"{head} {reach}: {cover}{tail}."
    spare = b.get("spare") or {}
    if spare.get("value"):
        # what he can do about it today, before the lines that are not due yet
        top = [f"{x['qty']} {x['name']}" for x in spare["lines"][:3]]
        more = len(spare["lines"]) - 3
        names = ", ".join(top) + f" and {more} more" if more > 0 else _and(top)
        out += f" The supplies you hold beyond your kits would sell for about {_gold_round(spare['value'])} ({names})."
    later = b.get("later") or []
    if later:
        groups: dict[int, list[str]] = {}
        for ln in later:
            groups.setdefault(int(ln["from_level"]), []).append(
                f"{ln['name']} {_gold_round(ln['gold'])}" + (" (a guess)" if ln.get("estimate") else ""))
        out += " " + " ".join(f"Waiting for level {lvl}: {_and(names)}." for lvl, names in sorted(groups.items()))
    return out


def spare_supplies(kept: list[dict] | None, consumables: dict | None, cut_floor: int = 2000) -> dict | None:
    """The supplies he holds beyond what his kits ask him to carry (Dec 19: 43g of goods in bags and bank against 2g
    59s of gold, 9 Frost Protection Potions and 12 Lesser Mana Oil left from wagers among them, and the plan called
    every one "you can use it at your level"). `kept` is the plan's kept list (its values are already net of the cut);
    a row a shopping list holds (`listed`) is needed and never spare. For a supply the kits name, spare is what he
    holds over the kits' quantities at the levels of the classes he plays; a supply no kit names is all spare. A
    purchase the plan could not read (`bought`) counts only where a kit names the item. Food and water a vendor sells
    and tools are never spare. {value (copper), lines: [{item, name, qty, value}] by value}, rows under `cut_floor`
    copper left out; None when nothing is."""
    built = consumables or {}
    levels = {str(k): int(v) for k, v in (built.get("levels") or {}).items() if v is not None}
    need: dict[int, int] = {}
    named: set[int] = set()
    for kit in built.get("kits") or []:
        cls = kit.get("cls")
        lvl = levels.get(str(cls)) if cls else built.get("level")
        for ln in kit.get("lines") or []:
            if ln.get("item") is None:
                continue
            named.add(int(ln["item"]))
            if lvl is not None and int(ln.get("lo") or 1) <= int(lvl) <= int(ln.get("hi") or 60):
                need[int(ln["item"])] = need.get(int(ln["item"]), 0) + int(ln.get("qty") or 0)
    if not named:
        return None                      # no kits this run: nothing says what he should carry
    held: dict[int, dict] = {}
    for row in kept or []:
        why = str(row.get("why") or "")
        item, qty = row.get("item"), int(row.get("qty") or 0)
        if item is None or qty <= 0 or row.get("listed") or why.startswith(("a tool", "a vendor sells")):
            continue
        if row.get("bought") and int(item) not in named:
            continue
        if not (row.get("bought") or why.startswith("you can use it")):
            continue
        h = held.setdefault(int(item), {"item": int(item), "name": row.get("name"), "qty": 0, "value": 0})
        h["qty"] += qty
        h["value"] += int(row.get("value") or 0)
    lines = []
    for item, h in held.items():
        over = h["qty"] - need.get(item, 0)
        if over <= 0 or not h["value"]:
            continue
        value = int(round(h["value"] * over / h["qty"]))
        if value >= cut_floor:
            lines.append({"item": item, "name": h["name"], "qty": int(over), "value": value})
    if not lines:
        return None
    lines.sort(key=lambda x: -x["value"])
    return {"value": int(sum(x["value"] for x in lines)), "lines": lines}


def auction_flow(events: pd.DataFrame | None, since: str | None, day_start_hour: int = 10) -> dict | None:
    """What the auction house brought and took since the market day `since` (the gold scoreboard's start): {sold
    (copper, sales net of the cut, the returned deposit left out), bought, since}. None without events. The scoreboard's
    change is net of his purchases (Dec 12-18: -5g on the scoreboard, 48g sold and 66g bought), so the line says both."""
    if events is None or events.empty or not since or "e" not in events or "ts" not in events:
        return None
    try:
        start = pd.Timestamp(f"{str(since)[:10]}T{int(day_start_hour):02d}:00:00Z")
    except ValueError:
        return None
    ev = events[events["ts"] >= start]

    def col(df: pd.DataFrame, name: str) -> pd.Series:
        # an older log has no such column at all
        return pd.to_numeric(df[name], errors="coerce").fillna(0) if name in df else pd.Series(0.0, index=df.index)

    sold, buys = ev[ev["e"] == "sold"], ev[ev["e"] == "buy"]
    net, bought = col(sold, "net") - col(sold, "deposit"), col(buys, "total")
    if sold.empty and buys.empty:
        return None
    return {"sold": int(net.sum()), "bought": int(bought.sum()), "since": str(since)[:10]}


def _and(names: list[str]) -> str:
    """"a", "a and b", "a, b and c"."""
    return names[0] if len(names) == 1 else ", ".join(names[:-1]) + " and " + names[-1]


def attach_budget(n10: dict | None, capital_cfg: dict | None, shopping: dict | None,
                  now: datetime | None = None, spare: dict | None = None, flow: dict | None = None) -> dict | None:
    """Put the raid date's gold budget on the gold scoreboard once the shopping lists and the kits are priced (they
    are built after "Your next 10 minutes"), and rewrite the gold step with it. `spare`: the supplies he holds beyond
    his kits (`spare_supplies`); `flow`: what the auction house brought and took over the scoreboard's days
    (`auction_flow`). Returns the budget, or None."""
    gd = (n10 or {}).get("gold")
    if gd is not None and flow:
        gd["flow"] = flow
    b = budget_status(capital_cfg, gd, shopping, now, (n10 or {}).get("leveling"))
    if not b:
        if gd is not None and flow:
            n10["steps"] = [gold_step(gd) if st.get("kind") == "gold" else st for st in n10.get("steps") or []]
        return None
    cfg = (((capital_cfg or {}).get("goals") or {}).get("gold") or {}).get("budget") or {}
    if spare and cfg.get("spare") is True:
        # only where settings ask for it: what he holds beyond his kits is his to plan (owner, Dec 19: "I tooled up
        # for the next several levels of dungeons and questing")
        b["spare"] = spare
    gd["budget"] = b
    n10["steps"] = [gold_step(gd) if st.get("kind") == "gold" else st for st in n10.get("steps") or []]
    return b


# ------------------------------------------------------------------------------------- your next 10 minutes
def next10(plan: dict, points: list[list] | None = None, budget: int = 10, levels: list[list] | None = None,
           riding_cfg: dict | None = None, capital_cfg: dict | None = None, char: dict | None = None,
           progress: list[dict] | None = None, played: dict | None = None) -> dict:
    """At most three steps that fit `budget` minutes: one auction house batch, one farming action with a place, and
    the walk's fishing; ranked by gold per minute of his time, wagers only if minutes are left. After them the meters,
    which take no minutes: riding progress with a projected date while a reserve goal is open; otherwise (riding was
    bought Dec 12) the goals of `capital_cfg` (settings `capital`): leveling to 60 first, then the gold scoreboard."""
    cap = plan.get("capital") or {}
    farm = plan.get("farm") or {}
    cands = []
    batch = plan.get("sell_batch")
    # a flip counts toward a trip only at a price his own client gave (anomalies.merchant_check): Dec 7, five flips on
    # the data files' 2g 50s claimed about 53g a merchant didn't pay
    flips = [f for f in (plan.get("flips") or []) if f.get("confirmed", True) and int(f.get("profit") or 0) >= 2_000][:3]
    # one floor per town trip: what it sells and its flips together (sell_batch carries the floor); under it the
    # lines wait on the dashboard and in the Quest Log for a trip that is worth making
    trip_floor = int((batch or {}).get("floor") or plan.get("alert_floor_held") or 0)
    trip_gold = int((batch or {}).get("gold") or 0) + sum(int(f.get("profit") or 0) for f in flips)
    if (batch or flips) and trip_gold >= trip_floor:
        items = [{"item": x["item"], "name": x["name"], "qty": x["qty"], "price": x["price"]} for x in plan.get("sell") or []]
        gold = trip_gold
        minutes = int((batch or {}).get("minutes") or 1) + len(flips)
        bits = []
        if batch:
            bits.append(batch["text"])
        if flips:
            bits.append(f"Merchant flips: buy {', '.join(f['name'] for f in flips)} under their merchant price and "
                        f"sell to any vendor (+{fmt(sum(int(f.get('profit') or 0) for f in flips))}).")
        sells = plan.get("sell") or []
        if batch and len(sells) == 1:
            title = f"{'Vendor' if sells[0].get('kind') == 'vendor' else 'Post'} your {sells[0]['name']}"
            counted = f", counted at {fmt(sells[0]['count'])}" if sells[0].get("count") else ""
            bits[0] = f"×{sells[0]['qty']} at {fmt(sells[0]['price'])}{counted}: about {fmt(batch['gold'])} after the cut."
        elif batch:
            posts, vend = int(batch.get("posts", batch["count"])), int(batch.get("vendor") or 0)
            title = (f"Post {posts} item{'s' if posts != 1 else ''} at the auction house" + (f", vendor {vend}" if vend else "")
                     if posts else f"Vendor {vend} items at a merchant")
            more = len(sells) - MAX_SELLS
            bits[0] = (", ".join(f"{x['name']} ×{x['qty']}" for x in sells[:MAX_SELLS]) + (f" and {more} more" if more > 0 else "")
                       + f": about {fmt(batch['gold'])}.")
        else:
            title = "Merchant flips at the auction house"
        flip_gold = sum(int(f.get("profit") or 0) for f in flips)
        if batch and flips:
            # the title names both, the larger first: Dec 26 it read "Vendor your Lesser Wizard Oil (~4g 47s)" when
            # 4g 37s of that was merchant flips (owner's thread "Clean up the in game addon ui")
            if flip_gold > int(batch.get("gold") or 0):
                title = f"Merchant flips and {title[0].lower()}{title[1:]}"
            else:
                title = f"{title}, and merchant flips"
        cands.append({"kind": "ah", "title": title, "detail": " ".join(bits), "minutes": minutes, "gold": gold, "items": items})
    loops = farm.get("loops") or []
    loop = next((lp for lp in loops if lp.get("safe")), loops[0] if loops else None)
    if loop:
        detail = loop["detail"]
        # the character who farms this loop (farm.reach); another character's cap is not his (Dec 16: the main at
        # Skinning 279 was told "Your Skinning is capped at 75" from the level-16 alt's 75/75)
        who = ((farm.get("reach") or {}).get(loop.get("profession")) or {}).get("char")
        capped = next((t for t in farm.get("training") or [] if t.get("profession") == loop.get("profession")
                       and t.get("rank", 0) >= t.get("cap", 999) and (who is None or t.get("char") == who)), None)
        if capped:
            detail += f" Your {capped['profession']} is capped at {capped['cap']}: {capped['text']}"
        cands.append({"kind": "farm", "title": loop["title"], "detail": detail, "minutes": int(loop.get("minutes") or 8),
                      "gold": loop.get("gold"), "items": loop.get("items") or []})
    else:
        best = None
        for prof, rows in (farm.get("gather") or {}).items():
            for r in rows:
                if r.get("reach") is False:
                    continue
                v = int(r.get("value_each") or r.get("net_each") or 0)
                if best is None or v > best[1]:
                    best = (prof, v, r)
        if best:
            prof, v, r = best
            cands.append({"kind": "farm", "title": f"{prof}: {r['name']}", "detail": r.get("why") or "", "minutes": 8,
                          "gold": None, "items": [{"item": r["item"], "name": r["name"], "qty": None, "price": v}]})
    for c in (plan.get("craft") or [])[:1]:
        cands.append({"kind": "craft", "title": f"Cooldown ready: {c.get('recipe')}", "detail": f"On {c.get('char')}.",
                      "minutes": 1, "gold": None, "items": []})
    faire = next((e for e in plan.get("events") or [] if e.get("type") == "darkmoon_faire" and -3 < float(e.get("in_days") or 99) <= 5), None)
    if faire:
        ah_step = next((c for c in cands if c["kind"] == "ah"), None)
        if ah_step:
            ah_step["detail"] = (ah_step["detail"] + " " + (faire.get("prep") or "")).strip()
        else:
            cands.append({"kind": "ah", "title": "Darkmoon Faire turn-ins", "detail": faire.get("prep") or "", "minutes": 1,
                          "gold": None, "items": []})
    space = plan.get("bag_space")
    if space and space.get("free") is not None and int(space["free"]) <= 4:
        whose = f"{space['char']}'s bags" if space.get("char") else "Bags"
        note = f"{whose} nearly full ({space['free']} free): {space.get('advice') or 'vendor the junk first'}"
        farm_step = next((c for c in cands if c["kind"] == "farm"), None)
        if farm_step:
            farm_step["detail"] = f"{note} {farm_step['detail']}".strip()
        else:
            cands.append({"kind": "farm", "title": "Make bag space", "detail": note, "minutes": 1, "gold": None, "items": []})

    def rate(c):
        return (c["gold"] or 0) / max(c["minutes"], 1)
    ah = [c for c in cands if c["kind"] == "ah"]
    rest = sorted([c for c in cands if c["kind"] != "ah"], key=lambda c: (-(c["kind"] == "farm" and c.get("gold") is not None), -rate(c)))
    steps, used = [], 0
    for c in ah + rest:
        if len(steps) >= 2:
            break
        if used + c["minutes"] > budget and steps:
            c = {**c, "minutes": max(1, budget - used)}
            if c["minutes"] <= 0:
                continue
        steps.append(c)
        used += c["minutes"]
    paused = ((cap.get("play_money") or {}).get("paused"))
    staked = [w for w in (plan.get("wagers") or []) if int(w.get("qty") or 0) > 0 and w.get("decision") not in ("skipped", "placed")]
    if len(steps) < 2 and staked and used < budget and not paused:     # never a wager while the War Chest waits
        w = max(staked, key=lambda w: int(w.get("ev") or 0))
        steps.append({"kind": "wager", "title": f"Optional wager: {w.get('name')} ×{w.get('qty')}",
                      "detail": f"Buy at {fmt(w.get('entry'))} or less, sell at {fmt(w.get('target'))}: "
                                f"{round(100 * float(w.get('p_hit') or 0))}% chance. See Wagers.",
                      "minutes": 1, "gold": int(w.get("ev") or 0), "items": []})
        used += 1
    walk = walk_step(farm.get("fishing"))
    if walk:
        steps.append(walk)
    try:
        now = datetime.fromisoformat(plan["generated"]) if plan.get("generated") else None
    except (TypeError, ValueError):
        now = None
    riding = riding_status(cap, points or [], levels, now, riding_cfg, int((plan.get("sell_batch") or {}).get("gold") or 0),
                           spend_day=plan.get("use_spend_day"))
    if riding:
        have, goal = riding["have"], riding["goal"]
        o = riding.get("outlook") or {}
        lv = o.get("level") or {}
        if have is None:
            detail = f"{fmt(goal)} goal; your gold shows up after the next addon sync."
        elif riding["eta_days"] == 0 and lv.get("p50"):
            detail = (f"You have the gold; level {lv['goal']} by about {riding_mod.describe_day(lv.get('date'))} "
                      f"({riding_mod.describe_day(o['dates']['p10'])} to {riding_mod.describe_day(o['dates']['p90'])}), "
                      f"then go train riding.")
        elif riding["eta_days"] == 0:
            detail = "You have it: go train riding."
        elif riding["eta_days"]:
            detail = (f"At this week's pace ({fmt(riding['pace_day'])} a day), about {riding['eta_days']} days. "
                      f"{fmt(goal - have)} to go.")
        elif riding["pace_day"] is not None and riding["pace_day"] <= 0:
            detail = f"{fmt(goal - have)} to go; your gold hasn't grown this week."
        else:
            detail = f"{fmt(goal - have)} to go. A projected date shows after 3 days of synced gold."
        line = riding_mod.describe(o) if have is not None and riding["eta_days"] != 0 else None
        if line:
            detail += " " + line
        steps.append({"kind": "riding", "title": f"Riding: {fmt(have) if have is not None else '?'} of {fmt(goal)}",
                      "detail": detail, "minutes": 0, "gold": None, "items": []})
    out = {"minutes": int(used), "steps": steps[:4], "riding": {k: riding.get(k) for k in ("goal", "have", "eta_days", "pace_day", "outlook")} if riding else None,
           "leveling": None, "gold": None}
    goals = (capital_cfg or {}).get("goals") or {}
    if not riding and goals:
        # no reserve goal open: the meters are the owner's goals of Dec 13, leveling first. They come after the
        # actions (at most two and the walk), so they never crowd one out; the addon reads up to five steps.
        lv = leveling_status(levels, now, goals.get("leveling"), char, progress, played) if goals.get("leveling") else None
        gd = gold_status(points, capital_cfg, now) if goals.get("gold") else None
        out["steps"] = steps[:3] + ([leveling_step(lv)] if lv else []) + ([gold_step(gd)] if gd else [])
        out["leveling"], out["gold"] = lv, gd
    return out


def walk_step(fishing: dict | None) -> dict | None:
    """The fishing line of "Your next 10 minutes": where to fish on the walk and what 10 minutes there pay. It takes
    no keyboard minutes (he fishes from his phone), so it never crowds out the two steps before it. A water he has
    measured himself (the addon's catch log) is named when it pays more than the table's pick."""
    spot = (fishing or {}).get("spot")
    if not spot or not spot.get("per10"):
        return None
    mine = next((m for m in (fishing.get("measured") or []) if m.get("casts", 0) >= 60), None)
    if "per_cast" not in spot and not mine:
        return None     # the old four-spot table (the average of two named fish) isn't worth a headline
    walk = fishing.get("walk_minutes")

    def pays(per10: float) -> str:
        """"about 21s 18c per 10 minutes, 1g 27s in your hour" (the length of his usual walk: owner.walk_minutes)."""
        out = f"about {fmt(per10)} per 10 minutes"
        if walk:
            span = "your hour" if walk == 60 else f"your {walk} minutes"
            out += f", {fmt(per10 * walk / 10)} in {span}"
        return out
    if mine and mine["per10"] > spot["per10"]:
        where = f"{mine['where']} in {mine['zone']}" if mine.get("where") else mine["zone"]
        fish = ", ".join(f["name"] for f in mine.get("fish", [])[:2])
        return {"kind": "fish", "title": f"On your walk: fish {where} ({pays(mine['per10'])})",
                "detail": f"Measured from your own {mine['casts']} casts there: {mine['pace']:g} catches per 10 minutes"
                          + (f", mostly worth it for {fish}" if fish else "") + ".",
                "minutes": 0, "gold": None, "items": []}
    where = f"{spot['where']} in {spot['zone']}" if spot.get("where") else spot["zone"]
    bits = [f"From {spot['base']}." if spot.get("base") else ""]
    if spot.get("flight"):       # a far water he has the flight path to (owner.flight_paths)
        bits = [f"Fly to {spot['flight']} and run to the water; log out there and your next walk starts on the spot."]
    top = [f for f in spot.get("fish") or [] if f.get("price")][:2]
    if top:
        bits.append("For " + " and ".join(
            f"{f['name']} ({fmt(f['price'])}" + (f", cooked as {f['cook']}" if f.get("cook") else "") + ")" for f in top) + ".")
    lure = spot.get("lure")
    if lure:
        bits.append(f"Put {lure['name']} on your pole (+{lure['bonus']}): without them fish get away at your skill.")
    elif spot.get("getaways"):
        bits.append("Some fish get away at your skill.")
    if spot.get("travel"):
        bits.append(str(spot["travel"]))
    logged = int(fishing.get("logged_casts") or 0)
    bits.append("An estimate from catch tables" + (f"; your own log has {logged} casts so far." if logged else
                                                   ": the addon now logs your catches, so this becomes your own numbers."))
    return {"kind": "fish", "title": f"On your walk: fish {where} ({pays(spot['per10'])})",
            "detail": " ".join(b for b in bits if b), "minutes": 0, "gold": None,
            "items": [{"item": f["item"], "name": f["name"], "qty": None, "price": f["price"]} for f in top if f.get("item")]}


METER_KINDS = ("leveling", "gold")     # steps that are a scoreboard, not an action: no number, no minutes


def next10_text(n10: dict | None) -> list[str]:
    """Plain lines (Discord, the brief): one per step. The goal meters (leveling, gold) are not numbered steps:
    next10_meters gives their lines."""
    out = []
    acts = [st for st in (n10 or {}).get("steps") or [] if st.get("kind") not in METER_KINDS]
    for i, st in enumerate(acts, 1):
        mins = f" ({st['minutes']} min)" if st.get("minutes") else ""
        # the amount once: a step whose detail already says it ("...: about 10g 95s.") doesn't repeat it in front
        gold = f" ≈ {fmt(st['gold'])}" if st.get("gold") and fmt(st["gold"]) not in str(st.get("detail") or "") else ""
        out.append(f"{i}. **{st['title']}**{mins}{gold}: {st['detail']}")
    return out


def next10_meters(n10: dict | None) -> list[str]:
    """One short line per goal meter (Discord, the brief): "Level 44 → 60: about Jan 9 at your pace; raid week Jan 12,
    on track." and "Gold: 1g 12s, even since Dec 12." Empty while a reserve goal is open (riding is a step then)."""
    out = []
    lv = (n10 or {}).get("leveling") or {}
    if lv.get("level") is not None:
        by = f"raid week {riding_mod.describe_day(lv['by'])}" if lv.get("by") else ""
        if lv.get("done"):
            out.append(f"**Level {lv['level']}**: {lv['target']} reached" + (f" before the {by}." if by else "."))
        else:
            at = ("pace not known yet" if not lv.get("eta")
                  else f"about {riding_mod.describe_day(lv['eta'])} at {_h(lv['hours']['week'][1])} hours a week"
                  if lv.get("basis") == "hours" else f"about {riding_mod.describe_day(lv['eta'])} at your pace")
            track = {True: ", on track", False: ", behind"}.get(lv.get("on_track"), "")
            out.append(f"**Level {lv['level']} → {lv['target']}**: {at}" + (f"; {by}{track}." if by else "."))
    gd = (n10 or {}).get("gold") or {}
    if gd.get("have") is not None:
        st = gold_step(gd)
        pace = f" About {fmt(gd['pace_day'])} a day." if gd.get("pace_day") is not None else ""
        b = gd.get("budget") or {}
        if b.get("need") and b.get("pressing", True):
            by = riding_mod.describe_day(b["by"])
            pace += (f" Buys before {by}: about {_gold_round(b['need'])}; this pace reaches about "
                     f"{_gold_round(b['at_by'])}." if b.get("short") else
                     f" Buys before {by}: about {_gold_round(b['need'])}, covered at this pace.")
        out.append(f"**{st['title']}**.{pace}")
    return out


def discord_brief(plan: dict, site_url: str | None = None) -> dict:
    """Morning brief as a Discord webhook payload: today's 10 minutes first, then the lists behind them."""
    cap = plan["capital"]
    n10 = plan.get("next10") or {}
    lines = (next10_text(n10) or ["Nothing worth your 10 minutes today. Go fish."]) + next10_meters(n10)
    pm = cap.get("play_money") or {}
    if pm.get("paused"):      # the addon says the same: nothing to stake until the goal it waits for
        lines.append(f"War Chest opens after {waits_word(pm['paused'])}; the training dummy keeps learning.")
    elif pm.get("budget"):
        lines.append(f"War Chest (play money): {fmt(pm.get('available'))} of {fmt(pm.get('budget'))} free")
    # capital.link placed_only: buys on a card's tip without Place, which neither the chest nor the cap sees (F21)
    lines += ledger_unplaced_words((plan.get("war_chest") or {}).get("unplaced"), fmt)
    fields = []
    b = plan.get("sell_batch") or {}
    if plan.get("sell") and b.get("clears", True):
        # only a trip worth making: under the floor the lines wait for his next time in town (dashboard, Quest Log)
        more = plan["sell"][MAX_SELLS:]
        rows = [f"{s['name']} ×{s['qty']} @ {fmt(s['price'])}" + (" (vendor)" if s.get("kind") == "vendor" else "")
                for s in plan["sell"][:MAX_SELLS]]
        if more:
            rows.append(f"…and {len(more)} more on the dashboard")
        fields.append({"name": b.get("text") or "Sell", "value": "\n".join(rows)[:1000], "inline": False})
    if (plan.get("buy") or plan.get("wild")) and plan.get("alert_mode") != "leveling":
        # leveling mode: wagers are on the dashboard and `wagers`, not in the morning brief
        rows = (plan.get("buy") or []) + (plan.get("wild") or [])
        fields.append({"name": "Wagers you'd stake (optional)", "value": "\n".join(
            f"{b['name']} ×{b['qty']} ≤ {fmt(b['max_price'])} → {fmt(b['target'])}" for b in rows[:5])[:1000], "inline": False})
    if plan.get("alerts"):
        fields.append({"name": "Alerts", "value": "\n".join(f"{a['headline']}: {a['action']}" for a in plan["alerts"][:3])[:1000],
                       "inline": False})
    if plan.get("events"):
        e = plan["events"][0]
        d = float(e.get("in_days") or 0)
        # an event that started (Dec 16: "Feast of Winter Veil in -1 days") is under way, not in minus days
        when = "under way" if d <= 0 else "within a day" if d < 1 else f"in {d:.0f} day{'' if round(d) == 1 else 's'}"
        fields.append({"name": "Next event", "value": f"{e['name']} {when}: {e['prep']}"[:1000], "inline": False})
    embed = {"title": "Goblin Ledger: today's quests", "description": "\n".join(lines)[:4000], "fields": fields, "color": 0xC9A227}
    if site_url:
        embed["url"] = site_url
    return {"username": "Nixxle", "embeds": [embed]}
