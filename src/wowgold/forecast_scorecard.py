"""The forecast scorecard: does the forecast beat the simple baselines, per kind of good and horizon? And where it
does not, the forecast he sees falls back to the better baseline (research/studies/2026-12-15-forecast-scorecard.md).

Every scored forecast (learn/scores: out of sample by construction, each made before its target) is compared with
two baselines on the same rows, each fitted at the forecast's day on rows that had resolved before it only:

  no_change  the price stays where it was when the forecast was made (the scorer's own `naive_err` base: the median
             mkt of the 3 hours before `made`); its 10-90 band is the 10th / 90th percentile of the earlier resolved
             log changes at that horizon (from a shorter horizon, widened by sqrt(h / h'), until MIN_BAND_ROWS exist)
  weekday    no change moved by the kind of good's day-of-week steps: the mean +1 d log change by the weekday it was
             made, learned from the earlier resolved +1 d rows (forecast days averaged first, shrunk toward the
             all-goods step and that toward 0 by SHRINK_DAYS days), summed over the h days ahead; +7 d and +14 d
             come back to the same weekday, so there it is no change. The same band, moved with the point.

Score: the weighted interval score of the median and the 10-90 band on log prices (backtest.wis: lower is better)
and the point error |log(actual / median)| (median and mean). Per cell (GROUPS x HORIZONS) the better baseline is
the one with the lower mean WIS; the forecast's WIS minus that baseline's is averaged per forecast day and the days
go through research.forecast_day_blocks (blocks of ceil(h) days, an effective n from their autocorrelation, a 90%
t-interval). Verdict: ADDS (interval below zero), HARMS (above zero), NO EDGE (it crosses zero), or "too little
data" (under MIN_ROWS rows, MIN_DAYS forecast days or two blocks). The same is done for the point error alone
(`point`): a call that acts on a predicted move (a "wait" for a dip, a "hold" for a rise) reads the median only.

`verdict_for` gives the verdict a forecast at any horizon falls under: the cell of the nearest scored horizon at or
below it (+2 d reads +1 d, +30 d reads +14 d); a cell with too little data takes the all-goods verdict at that
horizon, and one with none at all the verdict of the next shorter horizon (a forecast that adds nothing at +3 d is
not trusted at +7 d). With no scores yet, nothing falls back.

`apply_points` / `apply_summary` (pipeline, under `forecast.scorecard_fallback`, on by default): a forecast point in a
NO EDGE or HARMS cell shows the better baseline's point and band instead; its raw numbers stay in `median_raw`,
`p10_raw`, `p90_raw` and are what learn/forecasts logs and scores, so a cell can earn its way back.
"""
from __future__ import annotations

import math
from datetime import datetime

import numpy as np
import pandas as pd

# kinds of good, first match wins: what a good is (gear, a gathered material) before what drives its demand, since
# a herb tagged for raids is still a herb to the market
GROUPS: tuple[tuple[str, tuple[str, ...]], ...] = (
    ("gear", ("gear", "epic", "world_drop", "bag", "pre_raid_bis")),
    ("cloth", ("farm_cloth",)),
    ("herbs", ("farm_herb",)),
    ("enchanting mats", ("enchanting_mat",)),
    ("raw materials", ("farm_ore", "farm_leather", "farm_fish", "farm_elemental", "lowlevel_mat", "trade_goods",
                       "scarce_material", "crafted_tier_mat", "endgame_crafting", "cooldown_product")),
    ("raid consumables", ("raid_consumable", "flask", "elixir", "potion", "pvp_consumable")),
    ("consumables", ("consumable", "food", "bandage")),
    ("event goods", ("event_driven", "holiday_winter_veil", "winter_veil_cooking", "dmf_turnin", "resist_fire",
                     "resist_frost", "resist_nature", "resist_shadow", "resist_arcane", "hyjal_raid", "dungeon_drop")),
)
GROUP_NAMES = tuple(g for g, _ in GROUPS) + ("other",)
HORIZONS = (1, 3, 7, 14)
ADDS, NO_EDGE, HARMS, THIN = "ADDS", "NO EDGE", "HARMS", "too little data"
FALLBACK = (NO_EDGE, HARMS)
# the live engine since: rows logged before Dec 14 carry no `model`; v2 went live with 57d8ad1 (#19)
ENGINE_SINCE = {"v2": "2026-12-02T09:01:43+00:00"}
MIN_ROWS, MIN_DAYS = 40, 5
MIN_BAND_ROWS = 200          # resolved rows behind no change's band: every good's
MIN_GROUP_BAND_ROWS = 60     # ... or one kind of good's own (a calm good's band is far narrower than the pool's)
SHRINK_DAYS = 2.0
LAG = pd.Timedelta(hours=3, minutes=5)      # a row is resolved once a run 3 h after its target has scored it
WINDOW_DAYS = 28
STATE = "state/forecast_scorecard.json"
MODES = ("no_edge", "harms", "off")     # forecast.scorecard_fallback: what falls back (true = no_edge, false = off)


def mode_of(raw) -> str:
    """settings forecast.scorecard_fallback as a mode: true / no_edge (the default: NO EDGE and HARMS cells fall
    back), harms (only HARMS cells), false / off (nothing falls back; the scorecard is still kept)."""
    if raw is None or raw is True:
        return "no_edge"
    if raw is False:
        return "off"
    v = str(raw).strip().lower()
    return v if v in MODES else "no_edge"


def falls_back(verdict: str, mode: str = "no_edge") -> bool:
    return verdict == HARMS if mode == "harms" else verdict in FALLBACK if mode == "no_edge" else False


def group_of(tags) -> str:
    t = set(tags or ())
    for name, members in GROUPS:
        if t & set(members):
            return name
    return "other"


def horizon_key(h_days: float) -> int:
    """The scored horizon a forecast h days ahead is judged by: the nearest one at or below it."""
    h = float(h_days)
    k = HORIZONS[0]
    for H in HORIZONS:
        if h >= H - 0.25:
            k = H
    return k


def _mday(ts: pd.Series, boundary_h: int = 10) -> pd.Series:
    return (pd.to_datetime(ts, utc=True, format="ISO8601") - pd.Timedelta(hours=boundary_h)).dt.strftime("%Y-%m-%d")


def frame_from_scores(rows, tags_of, model: str | None = "v2", since=None, now=None,
                      window_days: float | None = WINDOW_DAYS) -> pd.DataFrame:
    """Scored log rows (learn/scores) as build's frame: one row per scored forecast with a stayed-put base, `own` True
    on the rows of `model` (a row without `model` counts as the engine live when it was made: v2 from ENGINE_SINCE,
    legacy before), the ones build scores; the others only feed the baselines.
    `tags_of(item) -> tags`. `window_days`: only targets within that many days before `now`."""
    df = pd.DataFrame(list(rows or []))
    cols = ["house", "item", "label", "h", "made", "target", "lm", "llo", "lhi", "la", "lb", "group", "own"]
    need = {"item", "label", "h_days", "made", "target", "median", "p10", "p90", "actual", "naive_err"}
    if df.empty or not need <= set(df.columns):
        return pd.DataFrame(columns=cols)
    for c in ("median", "p10", "p90", "actual", "naive_err", "h_days"):
        df[c] = pd.to_numeric(df[c], errors="coerce")
    df = df.dropna(subset=["median", "p10", "p90", "actual", "naive_err", "h_days", "made", "target"])
    df = df[(df["median"] > 0) & (df["p10"] > 0) & (df["p90"] > 0) & (df["actual"] > 0)]
    df = df[df["label"].astype(str).str.startswith("+")]
    made = pd.to_datetime(df["made"], utc=True, format="ISO8601")
    target = pd.to_datetime(df["target"], utc=True, format="ISO8601")
    # every engine's rows stay (no change's band and the weekday steps read the price, not the forecast); `own`
    # marks the rows of `model` that are scored
    own = pd.Series(True, index=df.index)
    if model:
        v2_from = pd.Timestamp(ENGINE_SINCE["v2"])
        implied = pd.Series(np.where(made >= v2_from, "v2", "legacy"), index=df.index)
        eng = df["model"].fillna(implied) if "model" in df else implied
        own &= eng.astype(str) == model
        if model in ENGINE_SINCE:
            own &= made >= pd.Timestamp(ENGINE_SINCE[model])
    if since is not None:
        own &= made >= pd.Timestamp(since)
    if window_days and now is not None:
        keep = target >= pd.Timestamp(now) - pd.Timedelta(days=window_days)
        df, made, target, own = df[keep], made[keep], target[keep], own[keep]
    if df.empty or not own.any():
        return pd.DataFrame(columns=cols)
    la = np.log(df["actual"].astype(float).to_numpy())
    items = df["item"].astype(int).to_numpy()
    gcache: dict[int, str] = {}
    groups = [gcache.setdefault(i, group_of(tags_of(i))) if i not in gcache else gcache[i] for i in items]
    return pd.DataFrame({
        "house": 0, "item": items, "label": df["label"].astype(str).to_numpy(), "h": df["h_days"].to_numpy(float),
        "made": made.to_numpy(), "target": target.to_numpy(),
        "lm": np.log(df["median"].astype(float).to_numpy()), "llo": np.log(df["p10"].astype(float).to_numpy()),
        "lhi": np.log(df["p90"].astype(float).to_numpy()), "la": la, "lb": la - df["naive_err"].to_numpy(float),
        "group": groups, "own": own.to_numpy(bool)})


# ------------------------------------------------------------------------------------------------ the baselines
def _band_at(past: pd.DataFrame, H: int, group: str | None = None) -> tuple[float, float] | None:
    """10/90 quantiles of the resolved log changes at horizon H (or a shorter one, widened by sqrt(H / H')): the kind
    of good's own when it has MIN_BAND_ROWS of them, else every good's."""
    for sub, need in (((past[past["group"] == group], MIN_GROUP_BAND_ROWS),) if group else ()) + ((past, MIN_BAND_ROWS),):
        for Hs in sorted((x for x in HORIZONS if x <= H), reverse=True):
            x = sub.loc[sub["H"] == Hs, "chg"].to_numpy()
            if len(x) >= need:
                k = math.sqrt(H / Hs)
                q10, q90 = np.quantile(x, [0.1, 0.9])
                return float(q10 * k), float(q90 * k)
    return None


def _dow_steps(past: pd.DataFrame) -> dict[str, np.ndarray]:
    """Per kind of good, the shrunk mean +1 d log change by the market weekday the forecast was made (0 = Monday)."""
    p1 = past[past["H"] == 1]
    out: dict[str, np.ndarray] = {}
    if p1.empty:
        return out
    per_day = p1.groupby(["group", "day", "wd"])["chg"].mean().reset_index()
    alld = p1.groupby(["day", "wd"])["chg"].mean().reset_index()
    s_all = np.zeros(7)
    for w, g in alld.groupby("wd"):
        s_all[int(w)] = g["chg"].sum() / (len(g) + SHRINK_DAYS)
    out["*"] = s_all
    for grp, gg in per_day.groupby("group"):
        s = s_all.copy()
        for w, g in gg.groupby("wd"):
            s[int(w)] = (g["chg"].sum() + SHRINK_DAYS * s_all[int(w)]) / (len(g) + SHRINK_DAYS)
        out[str(grp)] = s
    return out


def dow_shift(steps: np.ndarray | None, weekday: int, H: int) -> float:
    """The weekday baseline's move over H days from a forecast made on `weekday`: 0 for whole weeks."""
    if steps is None:
        return 0.0
    k = int(round(H)) % 7
    return float(sum(steps[(weekday + j) % 7] for j in range(k)))


def with_baselines(df: pd.DataFrame, lag: pd.Timedelta = LAG) -> pd.DataFrame:
    """build's frame with the baselines added (nc_lo, nc_hi: no change's band as log offsets from the base; ss: the
    weekday move), each fitted per house and forecast day on the rows resolved before that day's first forecast.
    Rows with no band yet (too few resolved rows) are dropped: they are the warm-up."""
    if df.empty:
        return df.assign(H=[], day=[], wd=[], chg=[], nc_lo=[], nc_hi=[], ss=[])
    d = df.copy()
    d["made"] = pd.to_datetime(d["made"], utc=True)
    d["target"] = pd.to_datetime(d["target"], utc=True)
    d["H"] = [horizon_key(h) for h in d["h"]]
    d = d[np.isclose(d["h"].to_numpy(float), d["H"].to_numpy(float), atol=0.25)]     # scored horizons only
    d["day"] = (d["made"] - pd.Timedelta(hours=10)).dt.strftime("%Y-%m-%d")
    d["wd"] = pd.to_datetime(d["day"]).dt.weekday.to_numpy()
    d["chg"] = d["la"] - d["lb"]
    d["nc_lo"], d["nc_hi"], d["ss"] = np.nan, np.nan, 0.0
    for house, dh in d.groupby("house"):
        resolved_at = dh["target"] + lag
        for day, g in dh.groupby("day"):
            t0 = g["made"].min()
            past = dh[resolved_at <= t0]
            steps = _dow_steps(past)
            for (H, grp), gh in g.groupby(["H", "group"]):
                band = _band_at(past, int(H), str(grp))
                if band is None:
                    continue
                d.loc[gh.index, "nc_lo"], d.loc[gh.index, "nc_hi"] = band
                if steps:
                    d.loc[gh.index, "ss"] = dow_shift(steps.get(grp, steps["*"]), int(gh["wd"].iloc[0]), int(H))
    d = d.dropna(subset=["nc_lo", "nc_hi"])
    return d[d["own"].astype(bool)] if "own" in d else d


# ------------------------------------------------------------------------------------------------ the card
def _wis(lo, md, hi, y):
    from .backtest import wis
    return wis(lo, md, hi, y)


def _verdict(per_day: pd.Series, H: int, n: int, level: float, min_rows: int, min_days: int) -> dict:
    from .research import forecast_day_blocks
    b = forecast_day_blocks(per_day, H, level)
    out = {"diff": round(float(b["mean"]), 4), "lo": None if b["lo"] is None else round(float(b["lo"]), 4),
           "hi": None if b["hi"] is None else round(float(b["hi"]), 4), "blocks": int(b["blocks"]),
           "n_eff": float(b["n_eff"])}
    if n < min_rows or b["days"] < min_days or b["lo"] is None:
        out["verdict"] = THIN
    elif b["hi"] < 0:
        out["verdict"] = ADDS
    elif b["lo"] > 0:
        out["verdict"] = HARMS
    else:
        out["verdict"] = NO_EDGE
    return out


def score_rows(d: pd.DataFrame) -> pd.DataFrame:
    """Per-row WIS and |error| of the forecast and both baselines (d from with_baselines)."""
    d = d.copy()
    la, lb = d["la"].to_numpy(float), d["lb"].to_numpy(float)
    ss = d["ss"].to_numpy(float)
    lo, hi = d["nc_lo"].to_numpy(float), d["nc_hi"].to_numpy(float)
    d["w_fc"] = _wis(d["llo"].to_numpy(float), d["lm"].to_numpy(float), d["lhi"].to_numpy(float), la)
    d["w_nc"] = _wis(lb + lo, lb, lb + hi, la)
    d["w_ss"] = _wis(lb + ss + lo, lb + ss, lb + ss + hi, la)
    d["e_fc"] = np.abs(la - d["lm"].to_numpy(float))
    d["e_nc"] = np.abs(la - lb)
    d["e_ss"] = np.abs(la - lb - ss)
    d["c_fc"] = ((la >= d["llo"]) & (la <= d["lhi"])).astype(float)
    d["c_nc"] = ((la >= lb + lo) & (la <= lb + hi)).astype(float)
    return d


def cell(g: pd.DataFrame, H: int, level: float = 0.9, min_rows: int = MIN_ROWS, min_days: int = MIN_DAYS) -> dict:
    """One kind of good at one horizon: errors, WIS, the better baseline and the verdicts."""
    n = int(len(g))
    r = {"h": int(H), "n": n, "items": int(g["item"].nunique()), "days": int(g["day"].nunique())}
    if not n:
        return dict(r, verdict=THIN, point={"verdict": THIN})
    for k in ("fc", "nc", "ss"):
        r[f"wis_{k}"] = round(float(g[f"w_{k}"].mean()), 4)
        r[f"mdae_{k}"] = round(float(g[f"e_{k}"].median()), 4)
        r[f"mae_{k}"] = round(float(g[f"e_{k}"].mean()), 4)
    r["cov_fc"], r["cov_nc"] = round(float(g["c_fc"].mean()), 3), round(float(g["c_nc"].mean()), 3)
    r["bias_fc"] = round(float((g["la"] - g["lm"]).median()), 4)
    base = "no_change" if r["wis_nc"] <= r["wis_ss"] else "weekday"
    bk = "nc" if base == "no_change" else "ss"
    r["baseline"] = base
    r["ratio"] = round(r["wis_fc"] / max(r[f"wis_{bk}"], 1e-12), 3)
    r.update(_verdict(g.groupby("day").apply(lambda x: (x["w_fc"] - x[f"w_{bk}"]).mean(), include_groups=False),
                      H, n, level, min_rows, min_days))
    pk = "nc" if r["mae_nc"] <= r["mae_ss"] else "ss"
    p = _verdict(g.groupby("day").apply(lambda x: (x["e_fc"] - x[f"e_{pk}"]).mean(), include_groups=False),
                 H, n, level, min_rows, min_days)
    p["baseline"] = "no_change" if pk == "nc" else "weekday"
    r["point"] = p
    return r


def build(df: pd.DataFrame, level: float = 0.9, min_rows: int = MIN_ROWS, min_days: int = MIN_DAYS,
          model: str = "v2", now=None, scored: pd.DataFrame | None = None) -> dict:
    """The scorecard of one forecaster from build's frame (frame_from_scores, or a replay's rows with a `house`).
    {model, made, rows, days, first_day, last_day, cells: [{group, h, ...}], all: [{h, ...}], band {h: [q10, q90]},
    dow {group: [7 steps]}, fallback [[group, h]]}."""
    d = scored if scored is not None else score_rows(with_baselines(df))
    card: dict = {"model": model, "made": (pd.Timestamp(now).isoformat() if now is not None else None),
                  "rows": int(len(d)), "days": int(d["day"].nunique()) if len(d) else 0, "level": level,
                  "cells": [], "all": []}
    if not len(d):
        card["fallback"] = []
        return card
    card["first_day"], card["last_day"] = str(d["day"].min()), str(d["day"].max())
    for H in HORIZONS:
        dh = d[d["H"] == H]
        card["all"].append(dict(cell(dh, H, level, min_rows, min_days), group="all"))
        for grp in GROUP_NAMES:
            g = dh[dh["group"] == grp]
            if len(g):
                card["cells"].append(dict(cell(g, H, level, min_rows, min_days), group=grp))
    # the baselines as they stand now (every resolved row), for the fallback's band and weekday move
    d2 = d.assign(H=d["H"])
    card["band"] = {str(H): [round(x, 4) for x in b] for H in HORIZONS if (b := _band_at(d2, H)) is not None}
    card["band_group"] = {f"{grp}|{H}": [round(x, 4) for x in b] for grp in GROUP_NAMES for H in HORIZONS
                          if len(sub := d2[d2["group"] == grp]) >= MIN_GROUP_BAND_ROWS
                          and (b := _band_at(sub, H, grp)) is not None}
    card["dow"] = {k: [round(float(x), 4) for x in v] for k, v in _dow_steps(d2).items()}
    card["fallback"] = [[c["group"], c["h"]] for c in card["cells"]
                        if verdict_for(card, c["group"], c["h"])[0] in FALLBACK]
    card["moves_off"] = [[c["group"], c["h"]] for c in card["cells"]
                         if verdict_for(card, c["group"], c["h"])[0] == ADDS and not moves_trusted(card, c["group"], c["h"])]
    return card


def verdict_for(card: dict | None, group: str, h_days: float) -> tuple[str, str, str]:
    """(verdict, baseline, from) for a forecast of a good of `group` h days ahead: the cell's own, else the all-goods
    one at that horizon, else the next shorter horizon's; THIN when nothing has been judged."""
    if not card or not card.get("cells") and not card.get("all"):
        return THIN, "no_change", "none"
    H = horizon_key(h_days)
    cells = {(c["group"], int(c["h"])): c for c in card.get("cells") or []}
    alls = {int(c["h"]): c for c in card.get("all") or []}
    for Hs in sorted((x for x in HORIZONS if x <= H), reverse=True):
        c = cells.get((group, Hs))
        if c and c.get("verdict") != THIN:
            return c["verdict"], c.get("baseline", "no_change"), f"{group} +{Hs}d"
        a = alls.get(Hs)
        if a and a.get("verdict") != THIN:
            return a["verdict"], a.get("baseline", "no_change"), f"all +{Hs}d"
    return THIN, "no_change", "none"


def moves_trusted(card: dict | None, group: str, h_days: float) -> bool:
    """A call that acts on the median's move (wait for a dip, hold for a rise) needs the cell whose verdict counts
    (verdict_for) to be ADDS on WIS and its point error ADDS too (a point verdict with too little data follows WIS):
    a band can earn a WIS win while the median moves no closer than no change."""
    v, _, src = verdict_for(card, group, h_days)
    if v == THIN:
        return True        # nothing judged yet: the forecast stands as before
    if v != ADDS:
        return False
    g, H = src.rsplit(" +", 1)
    H = int(H.rstrip("d"))
    pool = (card.get("all") or []) if g == "all" else (card.get("cells") or [])
    for c in pool:
        if (g == "all" or c.get("group") == g) and int(c["h"]) == H:
            return (c.get("point") or {}).get("verdict") in (ADDS, THIN)
    return True


# ------------------------------------------------------------------------------------------------ the fallback
def baseline_point(card: dict, group: str, h_days: float, base: float, baseline: str, weekday: int) -> tuple:
    """(median, p10, p90) of the baseline `baseline` for a good priced `base` now, h days ahead."""
    H = horizon_key(h_days)
    band = (card.get("band_group") or {}).get(f"{group}|{H}") or (card.get("band") or {}).get(str(H))
    q10, q90 = band if band else (-0.25 * math.sqrt(H), 0.25 * math.sqrt(H))
    if h_days > H:     # beyond the last scored horizon: widen like a random walk
        k = math.sqrt(float(h_days) / H)
        q10, q90 = q10 * k, q90 * k
    shift = 0.0
    if baseline == "weekday":
        steps = (card.get("dow") or {}).get(group) or (card.get("dow") or {}).get("*")
        if steps:
            shift = dow_shift(np.asarray(steps, float), weekday, int(round(h_days)))
    m = base * math.exp(shift)
    return m, m * math.exp(q10), m * math.exp(q90)


def apply_points(points: pd.DataFrame | None, card: dict | None, base: dict[int, float], tags_of, now: datetime,
                 boundary_h: int = 10, mode: str = "no_edge") -> pd.DataFrame | None:
    """Forecast points with every point of a NO EDGE / HARMS cell (`mode` harms: HARMS only) replaced by the better
    baseline's, the raw kept in median_raw / p10_raw / p90_raw. `edge` per row: "none" (fell back), "moves" (the
    forecast stands, but its median's move is not trusted for a call: moves_trusted), "yes". `base`: item -> the
    price now (no change's point). Points without a base stay as they are. Nothing changes under mode off or
    before any cell has been judged."""
    if points is None or points.empty or not card or mode == "off" or not card.get("cells"):
        return points
    p = points.copy()
    wd = (pd.Timestamp(now) - pd.Timedelta(hours=boundary_h)).weekday()
    gcache: dict[int, str] = {}
    vcache: dict[tuple, tuple] = {}
    med, lo, hi = p["median"].to_numpy(float).copy(), p["p10"].to_numpy(float).copy(), p["p90"].to_numpy(float).copy()
    edge = np.array(["yes"] * len(p), dtype=object)
    for k, (item, h) in enumerate(zip(p["item"].astype(int), p["h_days"].astype(float))):
        g = gcache.get(item)
        if g is None:
            g = gcache[item] = group_of(tags_of(item))
        key = (g, horizon_key(h))
        if key not in vcache:
            vcache[key] = verdict_for(card, g, h) + (moves_trusted(card, g, h),)
        v, bl, _, moves = vcache[key]
        b = base.get(item)
        if not b or not (b > 0):
            continue
        if falls_back(v, mode):
            med[k], lo[k], hi[k] = baseline_point(card, g, h, float(b), bl, wd)
            edge[k] = "none"
        elif not moves and mode == "no_edge":
            edge[k] = "moves"
    p["edge"] = edge
    if (edge == "none").any():
        p["median_raw"], p["p10_raw"], p["p90_raw"] = p["median"], p["p10"], p["p90"]
        p["median"], p["p10"], p["p90"] = np.round(med), np.round(lo), np.round(hi)
    return p


def apply_summary(summary: pd.DataFrame | None, points: pd.DataFrame | None) -> pd.DataFrame | None:
    """The forecast summary under the fallback: an item whose best point fell back shows the baseline there and no
    move to act on (event and drift parts 0), its raw best kept in best_median_raw / best_event_part_raw /
    best_drift_part_raw, and `edge` "none"."""
    if summary is None or summary.empty or points is None or "edge" not in getattr(points, "columns", ()):
        return summary
    s = summary.copy()
    flat = points[points["edge"] != "yes"]
    if flat.empty:
        return s
    # a fallen-back point shows the baseline; a "moves" point keeps its median but no move is acted on: the level
    at = {(int(i), str(lab)): (float(m) if e == "none" else None)
          for i, lab, m, e in zip(flat["item"], flat["label"], flat["median"], flat["edge"])}
    s["edge"] = "yes"
    for c in ("best_median", "best_event_part", "best_drift_part", "exp_return_best"):
        if c in s:
            s[f"{c}_raw"] = s[c]
    for i in s.index:
        lab = s.at[i, "best_label"] if "best_label" in s else None
        if lab is None or (int(i), str(lab)) not in at:
            continue
        m = at[(int(i), str(lab))]
        lv0 = s.at[i, "level"] if "level" in s else None
        if m is None:
            if lv0 is None or pd.isna(lv0):
                continue
            m = float(lv0)
        s.at[i, "edge"] = "none"
        if "best_median" in s:
            s.at[i, "best_median"] = round(m)
        lv = s.at[i, "level"] if "level" in s else None
        if "exp_return_best" in s and lv is not None and not pd.isna(lv) and float(lv) > 0:
            s.at[i, "exp_return_best"] = m / float(lv) - 1
        for c in ("best_event_part", "best_drift_part"):
            if c in s:
                s.at[i, c] = 0.0
    return s


# ------------------------------------------------------------------------------------------------ words
def edge_line(card: dict | None) -> str:
    """One plain line: where the forecast beats the baselines, and where it adds nothing (those show today's price)."""
    if not card or not card.get("rows"):
        return "The forecast scorecard has no scored forecasts yet: forecasts show as made."
    adds, none_, thin = [], [], []
    for c in card.get("cells") or []:
        lab = f"{c['group']} +{c['h']}d"
        v = verdict_for(card, c["group"], c["h"])[0]
        (adds if v == ADDS else none_ if v in FALLBACK else thin).append(lab)

    def say(xs: list[str]) -> str:
        by: dict[str, list[str]] = {}
        for x in xs:
            g, h = x.rsplit(" ", 1)
            by.setdefault(g, []).append(h)
        return "; ".join(f"{g} {', '.join(hs)}" for g, hs in by.items())

    head = f"The forecast beats 'no change' for {say(adds)}" if adds else "The forecast beats 'no change' nowhere yet"
    tail = (f"; it adds nothing for {say(none_)}, so those show today's price" if none_ else "")
    return f"{head}{tail} (scored on {card.get('days', 0)} forecast days)."
