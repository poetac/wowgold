"""Merchant's Favor and the trade factions, priced from the auction data (config/trade_factions.yaml).

Owner, Dec 14: the healer recipes he wants (Enchant Necklace - Healing Power, the 300 enchants, Gilded Sandals) cost
Merchant's Favor and a standing with Durotar Supply and Logistics; the epic mount costs 100g less at Honored with
Undercity. This module answers, from the prices of the day:

  favor   what one Favor costs: a Waylaid Crate bought on the AH (or looted: then only its bundle), filled with the
          cheapest bundle it takes, less the silver the hand-in pays back. Per crate and the cheapest overall.
  writs   what one point of reputation costs through a Craftsman's Writ bought on the AH plus the item it asks for,
          also bought (no profession needed), with and without the assumed coin pouch.
  honored the cheapest road from Neutral 0: the three one-time quests (4 crates, 3 writs) plus those writs' own rep.
  beyond  past the quests: writs in order of cost, then receipts (15 Favor + an empty crate for 50 rep).
  targets each recipe he wants: its Favor priced at the cheapest Favor, the standing it needs, his skill against it.
  city    Undercity's cloth donations priced (60 cloth for 350 rep), against the 100g the mount saves at Honored.

Inputs are a price function (name -> copper or None), item metadata (for a writ's requested item level), and his
synced reputations and currencies when the addon has sent them. Nothing here acts in game or writes data.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Callable

import yaml

C = 10_000
WRIT_PREFIX = "Craftsman's Writ: "
STANDING_NAMES = {1: "Hated", 2: "Hostile", 3: "Unfriendly", 4: "Neutral", 5: "Friendly", 6: "Honored",
                  7: "Revered", 8: "Exalted"}
STANDING_RANK = {"neutral": 4, "friendly": 5, "honored": 6, "revered": 7, "exalted": 8}

PriceFn = Callable[[str], "float | None"]


def load(path: Path) -> dict:
    return yaml.safe_load(Path(path).read_text(encoding="utf-8")) or {}


# --------------------------------------------------------------------------------------------------------- crates
@dataclass
class Crate:
    name: str
    tier: str
    crafted: bool
    favor: int
    bundle: str | None        # the cheapest bundle's item
    bundle_qty: int
    bundle_cost: float | None  # copper
    crate_price: float | None  # copper on the AH (None: not listed)
    back: float                # silver paid back at the hand-in, copper

    @property
    def looted(self) -> float | None:
        """Copper per Favor when the crate was looted: only the bundle, less the silver back."""
        return None if self.bundle_cost is None else (self.bundle_cost - self.back) / self.favor

    @property
    def bought(self) -> float | None:
        """Copper per Favor with the crate bought on the AH too."""
        if self.bundle_cost is None or self.crate_price is None:
            return None
        return (self.crate_price + self.bundle_cost - self.back) / self.favor

    @property
    def outlay(self) -> float | None:
        """Copper for one filled crate (bought crate + bundle), before the silver back."""
        if self.bundle_cost is None or self.crate_price is None:
            return None
        return self.crate_price + self.bundle_cost


def crates(cfg: dict, price: PriceFn) -> list[Crate]:
    per = cfg.get("favor_per_crate") or {}
    back_per = float(cfg.get("silver_back_per_favor") or 0)
    out = []
    for name, c in (cfg.get("crates") or {}).items():
        tier, crafted = c["tier"], bool(c.get("crafted"))
        favor = int((per.get(tier) or [0, 0])[1 if crafted else 0])
        if favor <= 0:
            continue
        best = None
        for item, qty in (c.get("bundles") or {}).items():
            p = price(item)
            if p is not None and p > 0 and (best is None or p * qty < best[2]):
                best = (item, int(qty), p * qty)
        out.append(Crate(name, tier, crafted, favor, best[0] if best else None, best[1] if best else 0,
                         best[2] if best else None, price(name), favor * back_per))
    return out


def cheapest(cs: list[Crate], key: str = "bought") -> Crate | None:
    ok = [c for c in cs if getattr(c, key) is not None]
    return min(ok, key=lambda c: getattr(c, key)) if ok else None


# --------------------------------------------------------------------------------------------------------- writs
@dataclass
class Writ:
    item: str
    tier: str
    rep: int
    qty: int
    writ_price: float
    item_price: float
    coin: float                # assumed coin pouch, copper

    @property
    def gross(self) -> float:
        return self.writ_price + self.item_price * self.qty

    @property
    def per_rep(self) -> float:
        """Copper per point of reputation, before the coin pouch."""
        return self.gross / self.rep

    @property
    def per_rep_coin(self) -> float:
        return (self.gross - self.coin) / self.rep


def writ_tier(item_level: int | None, cfg: dict) -> str:
    cut = (cfg.get("writs") or {}).get("tier_by_item_level") or {}
    lvl = item_level or 0
    if lvl >= int(cut.get("artisan", 45)):
        return "artisan"
    if lvl >= int(cut.get("expert", 35)):
        return "expert"
    return "journeyman"


def writs(cfg: dict, price: PriceFn, meta: dict, level: int | None = None) -> list[Writ]:
    """Every writ listed on the AH whose item is listed too, cheapest rep first. A writ above his level is left out."""
    wc = cfg.get("writs") or {}
    tiers, share, bundles = wc.get("tiers") or {}, float(wc.get("coin_share") or 0), wc.get("bundle_items") or {}
    by_name: dict[str, dict] = {}
    for m in (meta or {}).values():
        if isinstance(m, dict) and m.get("name") and not m.get("missing"):
            by_name.setdefault(m["name"], m)
    out = []
    for name in sorted(by_name):
        if not name.startswith(WRIT_PREFIX):
            continue
        item = name[len(WRIT_PREFIX):]
        tier = writ_tier((by_name.get(item) or {}).get("level"), cfg)
        t = tiers.get(tier) or {}
        if level is not None and level < int(t.get("min_level") or 0):
            continue
        wp, ip = price(name), price(item)
        if wp is None or ip is None or not t.get("rep"):
            continue
        out.append(Writ(item, tier, int(t["rep"]), int(bundles.get(item, 1)), wp, ip,
                        share * float(t.get("coin_max") or 0)))
    return sorted(out, key=lambda w: w.per_rep)


# --------------------------------------------------------------------------------------------------------- plan
def standing_of(value: float | None, cfg: dict) -> str | None:
    if value is None:
        return None
    st = sorted((v, k) for k, v in (cfg.get("standings") or {}).items())
    name = None
    for v, k in st:
        if value >= v:
            name = k
    return name


def quests_left(cfg: dict, have: float | None) -> tuple[list[dict], list[dict]]:
    """(done, left) of the one-time quests, read from his synced rep: they come in order and each pays a fixed sum,
    so rep at or past a quest's running total means it is done (an inference: rep from older writs or receipts can
    make a quest look done early; the quest log says for sure)."""
    done, left, run = [], [], 0
    for q in cfg.get("quests") or []:
        run += int(q.get("rep") or 0)
        (done if have is not None and have >= run else left).append(q)
    return done, left


def honored_road(cfg: dict, cs: list[Crate], ws: list[Writ], have: float | None = None) -> dict:
    """From his rep now (`have`, Neutral 0 when not synced) to Honored: the one-time quests not done yet (crates: the
    cheapest filled crate, bought, as many as needed; writs: the cheapest distinct ones), then writs in cost order if
    the quests fall short, the rep and Favor they pay, and the gold it all takes."""
    done, qs = quests_left(cfg, have)
    start = float(have or 0)
    target = int((cfg.get("standings") or {}).get("honored", 9000))
    n_crates = sum(int(q.get("crates") or 0) for q in qs)
    n_writs = sum(int(q.get("writs") or 0) for q in qs)
    best = cheapest(cs, "bought")
    picked = list(ws[:n_writs])
    rep = start + sum(int(q.get("rep") or 0) for q in qs) + sum(w.rep for w in picked)
    for w in ws[n_writs:]:
        if rep >= target:
            break
        picked.append(w)
        rep += w.rep
    favor = sum(int(q.get("favor") or 0) for q in qs) + (best.favor * n_crates if best and n_crates else 0)
    cost = None
    if (best is not None or not n_crates) and len(picked) >= n_writs:
        cost = (best.outlay * n_crates if n_crates else 0) + sum(w.gross for w in picked)
    coin = sum(w.coin for w in picked) + (best.back * n_crates if best and n_crates else 0)
    return {"crates": n_crates, "writs": len(picked), "crate": best, "picked": picked, "rep": rep, "favor": favor,
            "cost": cost, "back": coin, "honored": rep >= target, "target": target, "start": start,
            "done": [str(q.get("name") or q.get("id")) for q in done],
            "left": [str(q.get("name") or q.get("id")) for q in qs]}


def rep_after(cfg: dict, ws: list[Writ], have: float, need: float, skip: int = 0, cpf: float | None = None) -> dict:
    """Gold to go from `have` to `need` rep with writs in cost order (after the first `skip`, used by the quests),
    then receipts at `cpf` copper per Favor (an empty crate costs nothing extra in this sum: they sell for copper)."""
    gap, cost, used = max(0.0, need - have), 0.0, 0
    for w in ws[skip:]:
        if gap <= 0:
            break
        gap -= w.rep
        cost += w.gross
        used += 1
    rc = cfg.get("receipt") or {}
    receipts = 0
    if gap > 0 and cpf is not None and rc.get("rep"):
        receipts = int(-(-gap // int(rc["rep"])))
        cost += receipts * int(rc["favor"]) * cpf
        gap = 0
    return {"writs": used, "receipts": receipts, "cost": cost if gap <= 0 else None, "short": max(0.0, gap)}


def targets(cfg: dict, cpf: float | None, favor_have: float | None, skills: dict[str, int]) -> list[dict]:
    out, running = [], 0.0
    for t in cfg.get("favor_targets") or []:
        running += float(t["favor"])
        need = max(0.0, running - (favor_have or 0))
        sk = skills.get(t.get("profession") or "")
        out.append({**t, "cost": None if cpf is None else t["favor"] * cpf, "running": running,
                    "gold_to_go": None if cpf is None else need * cpf, "his_skill": sk,
                    "skill_ok": (t.get("skill") is None or (sk is not None and sk >= int(t["skill"])))
                    if t.get("profession") in skills else None})
    return out


def city_donations(cfg: dict, price: PriceFn, level: int | None) -> list[dict]:
    out = []
    for d in (cfg.get("city") or {}).get("donations") or []:
        p = price(d["cloth"])
        cost = None if p is None else p * int(d["qty"])
        out.append({**d, "cost": cost, "per_rep": None if cost is None else cost / int(d["rep"]),
                    "open": level is None or level >= int(d.get("level") or 0)})
    return out


def his_state(inv: dict, cfg: dict) -> dict:
    """The main character's synced standings and Favor (None where the addon has not sent them)."""
    chars = [c for c in ((inv or {}).get("chars") or {}).values() if isinstance(c, dict)]
    main = max(chars, key=lambda c: int(c.get("level") or 0)) if chars else {}
    reps = main.get("reps") or {}
    names = cfg.get("faction_names") or {}

    def find(keys: list[str], fid: int | None = None) -> dict | None:
        for k, r in reps.items():
            if not isinstance(r, dict):
                continue
            if (fid is not None and str(k) == str(fid)) or r.get("name") in keys:
                return r
        return None

    city = cfg.get("city") or {}
    favor = None
    cur = main.get("currency")   # addon 0.4.0 (Character.lua): {id: {name, quantity, ...}}
    if isinstance(cur, dict):
        rec = cur.get(str(cfg.get("currency_id", 3402)))
        if not isinstance(rec, dict):
            rec = next((r for r in cur.values() if isinstance(r, dict)
                        and (r.get("name") or r.get("n")) in (cfg.get("currency_names") or [])), None)
        if isinstance(rec, dict):
            q = rec.get("quantity", rec.get("q"))
            favor = int(q) if isinstance(q, (int, float)) and not isinstance(q, bool) else None
    skills = {p.get("name"): p.get("rank") for p in main.get("professions") or [] if isinstance(p, dict)}
    return {"level": main.get("level"), "city": find([city.get("name", "")], city.get("faction_id")),
            "trade": find(names.get("trade") or []), "watchers": find(names.get("watchers") or []),
            "hyjal": find(names.get("hyjal") or []), "favor": favor, "skills": skills,
            "reps_synced": bool(reps), "favor_synced": favor is not None}


def cumulative(r: dict | None, cfg: dict) -> float | None:
    """A synced faction's reputation counted from the bottom of Neutral (the client's value is that already, Classic
    API: negative below Neutral)."""
    if not r:
        return None
    try:
        return float(r.get("value"))
    except (TypeError, ValueError):
        return None


def assess(cfg: dict, price: PriceFn, meta: dict, inv: dict) -> dict:
    me = his_state(inv, cfg)
    cs = crates(cfg, price)
    ws = writs(cfg, price, meta, me["level"])
    best_bought, best_looted = cheapest(cs, "bought"), cheapest(cs, "looted")
    cpf = best_bought.bought if best_bought else None
    trade_have = cumulative(me["trade"], cfg)
    road = honored_road(cfg, cs, ws, trade_have)
    st = cfg.get("standings") or {}
    after = {k: rep_after(cfg, ws, max(road["rep"], trade_have or 0), float(st[k]), skip=road["writs"], cpf=cpf)
             for k in ("revered", "exalted") if k in st}
    rc = cfg.get("receipt") or {}
    receipt_per_rep = None if cpf is None or not rc.get("rep") else int(rc["favor"]) * cpf / int(rc["rep"])
    city_have = cumulative(me["city"], cfg)
    don = city_donations(cfg, price, me["level"])
    return {"me": me, "crates": cs, "writs": ws, "best_bought": best_bought, "best_looted": best_looted,
            "cpf": cpf, "road": road, "after": after, "receipt_per_rep": receipt_per_rep,
            "targets": targets(cfg, cpf, me["favor"], me["skills"]), "city": don, "city_have": city_have,
            "trade_have": trade_have, "honored_saves_g": (cfg.get("city") or {}).get("honored_saves_g")}


# --------------------------------------------------------------------------------------------------------- text
def g(c: float | None, nd: int = 2) -> str:
    if c is None:
        return "unknown"
    v = c / C
    if abs(v) < 1:
        return f"{c / 100:.{0 if abs(c) >= 1000 else 1}f}s"
    return f"{v:,.{nd}f}g"


def per(c: float | None) -> str:
    return "unknown" if c is None else f"{c / 100:.1f}s"


def cper(c: float | None) -> str:
    """Copper per point of reputation."""
    return "unknown" if c is None else f"{c:.0f}c"


def standing_text(r: dict | None) -> str:
    if not r:
        return "not synced"
    s = STANDING_NAMES.get(int(r.get("standing") or 0), "?")
    lo, hi, v = r.get("min"), r.get("max"), r.get("value")
    if lo is not None and hi is not None and v is not None:
        return f"{s} {int(v) - int(lo):,}/{int(hi) - int(lo):,}"
    return s


def lines(a: dict, n_writs: int = 5) -> list[str]:
    """The coach page's section: a few lines, the numbers that decide the next step."""
    L: list[str] = []
    me, road, bb, bl = a["me"], a["road"], a["best_bought"], a["best_looted"]
    favor = "unknown" if me["favor"] is None else f"{me['favor']:,}"
    L.append(f"- His standing: Durotar Supply {standing_text(me['trade'])}, Undercity {standing_text(me['city'])}; "
             f"Merchant's Favor {favor}." + ("" if me["reps_synced"] else " (Reputations sync with the addon update.)"))
    trade_rank = int((me.get("trade") or {}).get("standing") or 0)
    if trade_rank >= STANDING_RANK["honored"]:
        L.append("- **Honored with Durotar Supply already**: every recipe on the list is open to Favor; rep past here "
                 "buys nothing he wants.")
    elif road["cost"] is not None:
        frm = "Neutral 0" if not me.get("trade") else f"{int(road['start']):,} rep ({standing_text(me['trade'])})"
        parts = []
        if road["crates"] and bb:
            parts.append(f"{road['crates']} crates of {bb.name.split(': ')[1]} filled with {bb.bundle_qty} {bb.bundle}")
        if road["writs"]:
            parts.append(f"{road['writs']} writs bought with their items")
        done = f" Done, judged from his rep: {', '.join(road['done'])}." if road["done"] else ""
        L.append(f"- **Honored with Durotar Supply from {frm}: about {g(road['cost'])} up front** "
                 f"({'; '.join(parts)}; quests left: {', '.join(road['left']) or 'none'}; ends at {int(road['rep']):,} "
                 f"rep, +{road['favor']} Favor), about {g(road['back'])} of it back from the hand-ins and coin pouches "
                 f"(assumed).{done}")
    else:
        L.append("- Honored with Durotar Supply: unknown (crates or writs unpriced).")
    if bb:
        L.append(f"- Cheapest Favor: **{per(bb.bought)} a Favor** ({bb.name.split(': ')[1]}: crate {g(bb.crate_price)} "
                 f"+ {bb.bundle_qty} {bb.bundle} {g(bb.bundle_cost)}, {bb.favor} Favor)"
                 + (f". A crate he loots costs only its bundle (cheapest: {bl.name.split(': ')[1]}, {bl.bundle_qty} "
                    f"{bl.bundle} for {g(bl.bundle_cost)}): fill every crate he finds." if bl else "."))
    big = cheapest([c for c in a["crates"] if c.favor >= 30], "bought")
    if big and big is not bb:
        L.append(f"- Fewest hand-ins: {big.name.split(': ')[1]} pays {big.favor} Favor a crate at {per(big.bought)} a Favor "
                 f"({g(big.outlay)} a crate).")
    ws = a["writs"]
    if ws:
        top = ", ".join(f"{w.item} ({w.tier}, {g(w.gross)} for {w.rep})" for w in ws[:n_writs])
        L.append(f"- Cheapest writs (writ + item, before the coin pouch): {top}.")
    if a["receipt_per_rep"] is not None:
        L.append(f"- Rep after the quests: the cheapest 20 writs cost {cper(ws[0].per_rep) if ws else 'unknown'} to "
                 f"{cper(ws[min(len(ws), 20) - 1].per_rep) if ws else 'unknown'} a point; receipts (from Friendly) "
                 f"{cper(a['receipt_per_rep'])}.")
    t = a["targets"]
    if t:
        L.append("- Favor he wants, in unlock order: " + "; ".join(
            f"{x['name'].split(' - ')[-1].replace('Recipe: ', '').replace('Pattern: ', '')} {x['favor']} "
            f"({x['standing'].title()}{', skill ' + str(x['skill']) if x.get('skill') else ''})" for x in t)
            + f". All {int(t[-1]['running'])} Favor: {g(t[-1]['gold_to_go'])} at today's cheapest Favor.")
    don = [d for d in a["city"] if not d.get("repeatable")]
    city_rank = int((me.get("city") or {}).get("standing") or 0)
    if city_rank >= STANDING_RANK["honored"]:
        L.append(f"- Undercity: {standing_text(me['city'])}: the {a['honored_saves_g']}g epic mount discount is already "
                 "his; no cloth donations needed.")
    elif don:
        tot = sum(d["cost"] for d in don if d["open"] and d["cost"] is not None)
        n = sum(d["rep"] for d in don if d["open"] and d["cost"] is not None)
        L.append(f"- Undercity cloth donations open to him: {n:,} rep for {g(tot)} ("
                 + ", ".join(f"{d['qty']} {d['cloth']} {g(d['cost'])}" for d in don if d["open"])
                 + f"); Honored saves {a['honored_saves_g']}g on the epic mount.")
    return L


def table(a: dict, n: int = 25) -> str:
    """The full page for `wowgold favor`: every crate, the cheapest writs, the plan's numbers."""
    L = ["# Merchant's Favor and the trade factions", ""]
    L += lines(a)
    L += ["", "## Crates (cheapest bundle each)", "",
          "| crate | Favor | bundle | bundle cost | crate on AH | per Favor, bought | per Favor, looted |",
          "|---|---|---|---|---|---|---|"]
    for c in sorted(a["crates"], key=lambda c: (c.bought is None, c.bought or 0)):
        L.append(f"| {c.name.split(': ')[1]} | {c.favor} | {c.bundle_qty} {c.bundle or 'unpriced'} | {g(c.bundle_cost)} "
                 f"| {g(c.crate_price)} | {per(c.bought)} | {per(c.looted)} |")
    L += ["", f"## Writs, cheapest {n} (tier estimated from the item's level; the quest says the real one)", "",
          "| item | tier | rep | writ | item | per rep | per rep, coin pouch counted |", "|---|---|---|---|---|---|---|"]
    for w in a["writs"][:n]:
        q = f"{w.qty} x " if w.qty > 1 else ""
        L.append(f"| {w.item} | {w.tier} | {w.rep} | {g(w.writ_price)} | {q}{g(w.item_price)} | {cper(w.per_rep)} "
                 f"| {cper(w.per_rep_coin)} |")
    L += ["", "## Beyond Honored (writs in cost order, then receipts)", ""]
    for k, v in a["after"].items():
        L.append(f"- To {k.title()}: {g(v['cost'])} ({v['writs']} writs, {v['receipts']} receipts)")
    L += ["", "## Undercity cloth donations", "", "| quest | cloth | rep | cost | per rep | open at his level |",
          "|---|---|---|---|---|---|"]
    for d in a["city"]:
        L.append(f"| {d['name']} | {d['qty']} {d['cloth']} | {d['rep']} | {g(d['cost'])} | {cper(d['per_rep'])} "
                 f"| {'yes' if d['open'] else 'at ' + str(d['level'])} |")
    return "\n".join(L) + "\n"


def main(out: str | None = None, as_of: str | None = None, rows: int = 25) -> int:
    from datetime import date, datetime, timezone

    from .coach import Prices
    from .config import Paths, Settings
    from .store import Store

    try:
        day = date.fromisoformat(as_of) if as_of else datetime.now(timezone.utc).date()
    except ValueError:
        print(f"--as-of: not a date: {as_of}")
        return 2
    paths = Paths()
    store = Store(paths.data, paths.cache)
    primary = Settings.load(paths).primary_house
    meta = store.load_items_meta()
    px = Prices(store, meta, day)
    days = px.days(primary)
    if not days:
        print(f"no full market day on house {primary} up to {day}")
        return 1
    last = days[-1]
    a = assess(load(paths.config / "trade_factions.yaml"), lambda n: px.span_median(primary, n, last), meta,
               store.read_json("ledger/inventory.json", {}) or {})
    text = table(a, rows).replace("# Merchant's Favor and the trade factions",
                                  f"# Merchant's Favor and the trade factions, house {primary}, prices of {last} "
                                  "(3-day median of the daily lowest listing)", 1)
    if out:
        Path(out).parent.mkdir(parents=True, exist_ok=True)
        Path(out).write_text(text, encoding="utf-8")
        print(f"wrote {out}")
    else:
        print(text, end="")
    return 0
