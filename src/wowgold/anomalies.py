"""Anomalous pricing events, each with a suggested action.

Types:
  vendor_arb   listings below what a vendor pays: buy and vendor them (risk-free)
  cap_arb      AH price above the Mister Graphed fixed price: buy from him, sell on the AH
  crash        min buyout far below its 7-day median: buy the cheap layer, relist near the median
  spike        min buyout far above its 7-day median: sell what you hold into it, don't buy
  supply_drop  listed quantity collapsed: price likely to rise; hold or raise your price
  supply_surge listed quantity exploded: price likely to fall; sell early or wait to buy
  cross_house  Blackwater (neutral) far cheaper than Horde after fees
  market_move  the whole market moved (ban wave, hotfix, patch): check the news
"""

from __future__ import annotations

import math
from datetime import datetime, timezone

import pandas as pd

from .money import fmt


def _g(c: float) -> float:
    return c / 10_000.0


def detect(
    view: pd.DataFrame,
    settings,
    holdings: dict[int, int] | None = None,
    blackwater: pd.DataFrame | None = None,
    index_change_24h: float | None = None,
    budget_copper: int = 0,
    day: str = "",
    merchant: dict | None = None,
) -> list[dict]:
    if view is None or view.empty:
        return []
    a = settings.get("anomalies", {}) or {}
    crash_ratio = float(a.get("crash_ratio", 0.45))
    spike_ratio = float(a.get("spike_ratio", 2.5))
    supply_drop = float(a.get("supply_drop", 0.35))
    supply_surge = float(a.get("supply_surge", 3.0))
    min_value = float(a.get("min_value_gold", 2.0)) * 10_000
    cut = float(settings.get("game.fees.faction_cut", 0.05))
    liq_days = float(settings.get("capital.liquidity_cap_days", 3))
    holdings = holdings or {}
    # what a merchant sells each good for (static/vendor_prices.json): a listing at or above that is nobody's price
    merchant = {int(k): float(v) for k, v in (merchant or {}).items() if v}
    out: list[dict] = []

    for item, r in view.iterrows():
        name = r.get("name") or f"item {item}"
        mn, mkt = float(r.get("min") or 0), float(r.get("mkt") or 0)
        if mn <= 0:
            continue
        med_min = float(r.get("min_b50") or 0) or float(r.get("b50") or 0)
        med = float(r.get("b50") or 0) or mkt
        qty, qty_med = float(r.get("qty") or 0), float(r.get("qty_med") or 0)
        d5 = float(r.get("d5") or 0)
        held = int(holdings.get(int(item), 0))
        sold_day = float(r.get("sold_day_lo") or 0)
        if not math.isfinite(sold_day):     # unmeasured (under 3 covered hours): "no sales measured yet", never "~nan"
            sold_day = 0.0
        thin = r.get("data_quality") == "thin"
        backfill = r.get("data_quality") == "backfill"  # daily mins from Auctionator: no order book, scan coverage varies
        market_size = qty_med * (float(r.get("b50") or 0) or mkt)
        vendor = float(r.get("vendor_sell") or 0)
        cap = r.get("cap")
        tags = set(r.get("tags") or [])

        # vendor arbitrage: guaranteed profit, when the vendor price is Forever's own
        if vendor and mn < vendor * 0.98:
            units, each = cheap_units(r, vendor * 0.98)
            profit = (vendor - each) * units
            # Forever changed some vendor prices; the client's own price (synced by the addon) is the ground truth.
            # A Classic-database price nobody has confirmed is a question, not 26g of free money: if hundreds of
            # units sit under it, a merchant almost certainly doesn't pay it anymore.
            classic = r.get("meta_source") == "wow-classic-items" and r.get("sell_source") not in ("addon", "client", "api")
            if profit >= 2_000:  # 20s+
                a = _mk("vendor_arb", item, name, day, 0.3 if classic else 0.9,
                        f"{name} listed under {'the Classic' if classic else 'its'} vendor price",
                        f"Lowest {fmt(mn)} vs vendor {fmt(vendor)} (at least {int(units)} unit{'s' if units != 1 else ''} under it)."
                        + (" That vendor price is from the Classic database and unconfirmed in Forever." if classic else ""),
                        (f"Hover it at a vendor first: so many units under it usually means Forever changed the price. "
                         f"Only if a merchant still pays {fmt(vendor)}, buy the units under {fmt(vendor * 0.98)}." if classic else
                         f"Buy the units under {fmt(vendor * 0.98)} and sell them to any vendor: {fmt(profit)} profit or more, no risk."),
                        {"min": mn, "vendor": vendor, "units": units, "profit": profit})
                if classic:
                    a["quiet"], a["worth"] = True, 0
                out.append(a)

        if cap and not pd.isna(cap) and mn > cap / (1 - cut) * 1.03:
            edge = mn * (1 - cut) - cap
            out.append(_mk("cap_arb", item, name, day, 0.8,
                           f"{name} above the Black Market fixed price",
                           f"AH lowest {fmt(mn)}; Mister Graphed sells unlimited at {fmt(cap)} (Bartering: {fmt(cap * 0.9)}).",
                           f"Buy from Mister Graphed (Powderfuse Port, Riverglades) and list just under {fmt(mn)}: about {fmt(edge)} per unit after the 5% cut.",
                           {"min": mn, "cap": cap, "edge": edge}))

        if thin or med_min <= 0:
            continue

        ratio = mn / med_min
        if ratio <= crash_ratio:
            layer_val = d5 * mn
            exit_px = med * 0.95
            gain = (exit_px * (1 - cut) - mn)
            affordable = not budget_copper or mn <= budget_copper   # one unit must fit the War Chest
            if gain > 0 and affordable and layer_val + gain * d5 >= min_value * 0.5:
                cap_units = min(d5, sold_day * liq_days if sold_day else d5)
                if budget_copper:
                    cap_units = min(cap_units, budget_copper / mn)
                units = max(1, int(cap_units))
                surge = qty_med and qty > supply_surge * qty_med
                risk = " Supply also surged, so this may be a dump that keeps going: buy only the cheapest layer." if surge else ""
                sales = f"~{sold_day:.0f} sell per day" if sold_day else "no sales measured yet"
                a = _mk("crash", item, name, day, min(1.0, 0.5 + (crash_ratio - ratio)),
                        f"{name} crashed to {ratio:.0%} of its 7-day median",
                        f"Lowest {fmt(mn)} vs 7-day median {fmt(med_min)}; {int(d5)} units near the low; {sales}.{risk}",
                        f"Buy up to {units} at {fmt(mn * 1.05)} or less, relist near {fmt(exit_px)} (about {fmt(gain)} per unit after the cut).",
                        {"min": mn, "median": med_min, "ratio": ratio, "units": units, "gain_per_unit": gain})
                if not sold_day:          # nobody seen buying: a relist may never sell
                    a["quiet"] = True
                out.append(a)
        elif (ratio >= spike_ratio and qty_med >= 10 and (held or ("curated" in tags and mn * max(qty, 1) >= min_value))
              and not (merchant.get(int(item)) and mn >= merchant[int(item)] and "recipe" not in tags)):
            # (a "spike" to what a merchant sells it for, or above, is skipped: buyers walk to the merchant, so the
            # listing says nothing about demand and listing his own there would be a dud. Recipes keep their
            # alerts: many are sold by one merchant, in one place or a few at a time, and do trade above his price)
            # only what buyers take at that price counts (none measured: none)
            gain_held = min(held, sold_day) * max(0.0, mn - med_min) * (1 - cut)
            sev = min(1.0, 0.4 + (ratio - spike_ratio) / 4 + (0.3 if held and gain_held >= 5_000 else 0))
            nums = {"min": mn, "median": med_min, "ratio": ratio, "held": held, "sold_day": sold_day}
            rts = r.get("reset_ts")
            if rts is not None and not pd.isna(rts):
                # one seller bought the cheap supply and relisted it (analytics.resets): others undercut within hours
                nums.update(reset=True, bought=int(r.get("reset_bought") or 0), relist=float(r.get("reset_min") or 0),
                            before=float(r.get("reset_from") or 0))
                when = _ago(r.get("reset_age_h"))
                headline = f"{name} was bought out and relisted at {ratio:.1f}x its 7-day median"
                detail = (f"About {nums['bought']:,} were bought from {fmt(nums['before'])} up {when}, then relisted at "
                          f"{fmt(nums['relist'])}; lowest now {fmt(mn)}, {int(qty):,} listed.")
                act = (f"You hold {held}: list some now at {fmt(mn)} (match the lowest) before others undercut it."
                       if held else "Don't buy: this is one seller's price, and others usually undercut it within hours.")
            else:
                headline = f"{name} spiked to {ratio:.1f}x its 7-day median"
                detail = (f"Lowest {fmt(mn)} vs 7-day median {fmt(med_min)}; {int(qty)} listed"
                          + (f" (usually {int(qty_med)})." if qty_med and qty < 0.8 * qty_med else "."))
                # equal prices sell newest-first in Forever: match the lowest instead of undercutting by a copper
                act = (f"You hold {held}: list some now at {fmt(mn)} (match the lowest). Spikes rarely last."
                       if held else "Don't buy into a spike.")
            a = _mk("spike", item, name, day, sev, headline, detail, act, nums)
            if not held or gain_held < 5_000:     # worth under 50s to you: a quiet line
                a["quiet"] = True
            out.append(a)

        commodity_like = bool(r.get("named", True)) and not tags & {"gear", "recipe"}
        # supply = units for sale near the going price (within 25% of the lowest), not everything listed: since the
        # 1c deposit, parking stock at 99s 99c is free (4,148 Small Eggs "listed", about 30 near the minimum)
        near = r.get("d25")
        near_med = r.get("d25_med")
        dumped = med_min and mn < 0.8 * med_min          # a one-off cheap listing makes "near the minimum" meaningless
        use_near = near is not None and near_med is not None and not pd.isna(near) and not pd.isna(near_med) and not dumped
        sup, sup_med = (float(near), float(near_med)) if use_near else (qty, qty_med)
        word = "near the lowest price" if use_near else "listed"
        if not backfill and sup_med >= 20 and (held or (commodity_like and (
                ("curated" in tags and market_size >= min_value * 5) or market_size >= min_value * 25))):
            held_value = held * mkt
            if sup <= supply_drop * sup_med:
                a = _mk("supply_drop", item, name, day, 0.45 + (0.2 if held else 0),
                        f"{name} supply fell to {sup / sup_med:.0%} of normal",
                        f"{int(sup)} {word} vs a 7-day median of {int(sup_med)}.",
                        ("Hold your stock or list above the old price; the price usually follows supply up."
                         if held else "Watch it: if the price hasn't moved yet, a small buy can ride the rise."),
                        {"qty": sup, "qty_med": sup_med, "held": held, "held_value": held_value, "near": use_near})
                a["quiet"] = held_value * 0.1 < 5_000
                out.append(a)
            elif sup >= supply_surge * sup_med:
                a = _mk("supply_surge", item, name, day, 0.4 + (0.2 if held else 0),
                        f"{name} supply jumped to {sup / sup_med:.1f}x normal",
                        f"{int(sup)} {word} vs a 7-day median of {int(sup_med)}.",
                        ("Sell early before the flood pushes the price down." if held
                         else "Wait to buy: prices usually sag for a day or two after a supply flood."),
                        {"qty": sup, "qty_med": sup_med, "held": held, "held_value": held_value, "near": use_near})
                a["quiet"] = held_value * 0.1 < 5_000
                out.append(a)

    if blackwater is not None and not blackwater.empty:
        common = view.index.intersection(blackwater.index)
        for item in common:
            h, b = view.loc[item], blackwater.loc[item]
            hm, bm = float(h.get("mkt") or 0), float(b.get("min") or 0)
            if hm <= 0 or bm <= 0 or h.get("data_quality") == "thin":
                continue
            # The Horde price to beat is the lower of today's and the week's usual one: a relist or one absurd
            # listing on the Horde side is not a price anyone pays ("Magefist Gloves is 6396% cheaper on
            # Blackwater", Nov 29, was one 69g listing). And the Horde house has to be buying the good at all.
            usual = float(h.get("b50") or 0)
            ref = min(hm, usual) if usual > 0 else hm
            if float(h.get("sold_day_lo") or 0) < 3:
                continue
            edge = ref * (1 - cut) - bm
            if edge / bm >= 0.30 and edge * min(float(b.get("d5") or 1), 20) >= min_value:
                name = h.get("name") or f"item {item}"
                out.append(_mk("cross_house", int(item), name, day, 0.5,
                               f"{name} is listed on Blackwater {1 - bm / ref:.0%} under the Horde price",
                               f"Blackwater lowest {fmt(bm)} vs Horde {fmt(ref)} (the lower of today's price and the week's usual).",
                               f"Buy at Blackwater (Booty Bay, Gadgetzan, Everlook) at {fmt(bm * 1.05)} or less and list on the Horde AH near {fmt(ref)}.",
                               {"bw_min": bm, "horde_mkt": hm, "horde_ref": ref, "edge": edge}))

    if index_change_24h is not None and abs(index_change_24h) >= float(a.get("index_move", 0.08)):
        direction = "up" if index_change_24h > 0 else "down"
        out.append(_mk("market_move", 0, "Market index", day, 0.6,
                       f"Whole market moved {direction} {abs(index_change_24h):.0%} in 24h",
                       "Broad moves usually mean a ban wave (supply drops), a hotfix, or a patch.",
                       "Check the news before trading; run a market research update if it persists.",
                       {"change": index_change_24h}))

    out.sort(key=lambda x: -x["severity"])
    return out


def _ago(hours) -> str:
    """'in the last hour' / '3 hours ago', for an age in hours before the newest snapshot."""
    try:
        h = float(hours)
    except (TypeError, ValueError):
        return "recently"
    if math.isnan(h):
        return "recently"
    if h < 1:
        return "in the last hour"
    return f"{int(round(h))} hour{'s' if round(h) != 1 else ''} ago"


def _mk(kind: str, item, name: str, day: str, severity: float, headline: str, detail: str, action: str, numbers: dict) -> dict:
    return {
        "id": f"{kind}:{int(item)}:{day}",
        "type": kind,
        "item": int(item),
        "name": name,
        "severity": round(float(severity), 3),
        "headline": headline,
        "detail": detail,
        "action": action,
        "numbers": {k: (round(v, 4) if isinstance(v, float) and not math.isnan(v) else v) for k, v in numbers.items()},
    }


def fresh_flips(doc: dict | None, now: datetime, max_age_hours: float = 3.0) -> list[dict]:
    """Merchant flips from the latest snapshot (state/flips.json), if it's recent enough to still be there."""
    if not doc or not doc.get("flips") or not doc.get("ts"):
        return []
    try:
        ts = datetime.fromisoformat(str(doc["ts"]))
    except ValueError:
        return []
    if ts.tzinfo is None:
        ts = ts.replace(tzinfo=timezone.utc)
    if (now - ts).total_seconds() > max_age_hours * 3600:
        return []
    return [dict(f, seen=doc["ts"]) for f in doc["flips"]]


def confirm_flips(flips: list[dict], meta: dict[int, dict], confirmed: set[int]) -> list[dict]:
    """The snapshot's flips at today's merchant prices: one whose price his client has since given differently is
    dropped (the next snapshot counts it at the new price), and each of the rest says whether its price is the one
    his own game client gave (`confirmed`, metadata.client_priced): the plan's ten minutes count only those."""
    out = []
    for f in flips or []:
        m = meta.get(int(f["item"])) or {}
        if m.get("sell") is not None and int(m["sell"]) != int(f["vendor"]):
            continue
        out.append(dict(f, confirmed=int(f["item"]) in confirmed))
    return out


def fresh_suspect(doc: dict | None, now: datetime, max_age_hours: float = 3.0) -> set[int]:
    """Items of the latest snapshot (state/flips.json "suspect") most of whose listed units sit under the merchant
    price we have for them: the market says that price is wrong (merchant_flips)."""
    doc = doc or {}
    return {int(f["item"]) for f in fresh_flips({"ts": doc.get("ts"), "flips": doc.get("suspect")}, now, max_age_hours)
            if f.get("item")}


def merchant_check(alerts: list[dict], confirmed: set[int], suspect: set[int] | None = None) -> int:
    """A merchant flip is sure money only at a price a merchant pays him: the one his own game client gave
    (`confirmed`, metadata.client_priced). Every other flip is a quiet line worth nothing, with words, until the addon
    has asked his client (it prices every item it is sent, see site.addon_vendor_check). Dec 7: five flip alerts on
    camping reagents new in Forever, priced at 2g 50s by the game's data files and Blizzard's item API, claimed about
    53g; a merchant paid far less, and 160 to 240 units of three of them had sat under that price for hours.
    `suspect`: items most of whose listed units sit under the price (snapshot.merchant_flips): the market says it is
    wrong even when his client gave it (a hotfix since he last looked). A flip already quiet keeps its own words (the
    Classic dataset's). Returns how many were quieted."""
    suspect = suspect or set()
    n = 0
    for a in alerts:
        if a.get("type") != "vendor_arb" or a.get("quiet"):
            continue
        item = int(a.get("item") or 0)
        vendor = fmt((a.get("numbers") or {}).get("vendor") or 0)
        if item in suspect:
            why = (f"Most of its listings sit under {vendor}, so a merchant most likely pays less than that now. "
                   "Hover it at a merchant before you buy any.")
        elif item not in confirmed:
            why = (f"Unconfirmed: {vendor} comes from the game's data files, and your game client hasn't priced it yet "
                   "(the addon asks it the next time you log in). Hover it at a merchant before you buy any.")
        else:
            continue
        a["quiet"], a["worth"], a["unconfirmed"] = True, 0, True
        a["headline"] = f"{a.get('headline')} (unconfirmed)"
        a["action"] = why
        n += 1
    return n


def cheap_units(r: pd.Series, line: float) -> tuple[int, float]:
    """(units surely listed under `line`, the most each of them can cost), read from the hourly book columns: the
    lowest listing, the units within 5% of it, the prices a tenth, a quarter and half of the units are listed
    under, and the market value (the mean of the cheapest 15% of units).

    The alert used to take every unit within 5% of the lowest listing at the lowest price. Nov 30, 17:26 UTC:
    Vibrant Plume, lowest 8s 5c, a merchant pays 8s 25c, 509 units within 5%: "about 1g 1s profit, no risk". The
    cheapest 15% of the units averaged 8s 28c: about four plumes stood at 8s 5c and the wall behind them at 8s 28c,
    above the merchant. Counted here, in this order:
      * the lowest listing is 5% or more under the line: every unit within 5% of it, at the lowest plus 5%
      * else the largest of half, a quarter or a tenth of the units whose price is under the line, at that price
      * else what the market value allows: with k the cheapest 15% of the units, at least k x (line - market
        value) / (line - lowest) of them are under the line when the market value is; priced at the line
      * else one unit at the lowest listing: something is listed there, and nothing says how much."""
    def num(k):
        v = r.get(k)
        return 0.0 if v is None or pd.isna(v) else float(v)

    mn, mkt, qty, d5 = num("min"), num("mkt"), num("qty"), num("d5")
    if mn <= 0 or mn >= line:
        return 0, 0.0
    if d5 and mn * 1.05 <= line:
        return int(d5), mn * 1.05
    for share, col in ((0.50, "p50"), (0.25, "p25"), (0.10, "p10")):
        price = num(col)
        if qty and 0 < price < line:
            return max(1, int(qty * share)), price
    if qty and 0 < mkt < line:
        k = max(1.0, math.ceil(qty * 0.15))
        return max(1, int(k * (line - mkt) / (line - mn))), line
    return 1, mn


def from_flips(flips: list[dict], day: str, have: set[int], min_profit: float = 2_000) -> list[dict]:
    """vendor_arb alarms for flips the market view didn't already flag (the snapshot sees every item, not only the
    tracked ones)."""
    out = []
    for f in flips:
        if f["item"] in have or f["profit"] < min_profit:
            continue
        out.append(_mk("vendor_arb", f["item"], f["name"], day, 0.9,
                       f"{f['name']}: {f['units']} listed under what a merchant pays",
                       f"{f['listings']} listings from {fmt(f['cheapest'])}; a vendor pays {fmt(f['vendor'])} each.",
                       f"Buy every listing under {fmt(f['buy_under'])} and sell them to any vendor: about "
                       f"{fmt(f['profit'])} profit, no risk (check the price on the tooltip first).",
                       {"min": f["cheapest"], "vendor": f["vendor"], "units": f["units"], "profit": f["profit"]}))
    return out


def from_vendor_changes(changes: list[dict], now: datetime, day: str, hours: float = 36) -> list[dict]:
    """Blizzard changed what merchants pay (seen in the item API after a reset, or by the game client)."""
    out = []
    for c in changes:
        try:
            seen = datetime.fromisoformat(str(c.get("seen")))
        except ValueError:
            continue
        if seen.tzinfo is None:
            seen = seen.replace(tzinfo=timezone.utc)
        if (now - seen).total_seconds() > hours * 3600 or c.get("old") in (None, 0) or c.get("new") is None:
            continue
        old, new = float(c["old"]), float(c["new"])
        down = new < old
        out.append(_mk("vendor_change", int(c["item"]), c.get("name") or f"item {c['item']}", day, 0.5,
                       f"Merchants now pay {fmt(new)} for {c.get('name')} (was {fmt(old)})",
                       ("A lower merchant price lowers its floor: losses on it are no longer capped where they were."
                        if down else "A higher merchant price lifts its floor: AH listings under it are now free gold."),
                       ("If you craft it to sell to vendors, check the math again; demand for its materials may drop."
                        if down else "Look for AH listings under the new price."),
                       {"old": old, "new": new}))
    return out
