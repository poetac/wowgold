"""Research finding for the Reagent watch: should the forecasts use reagent costs as a leading indicator?

The weekly research update re-runs the study in costpush.py on all the history collected so far. It proposes a change
only when the evidence moved:
  * the effect is proven (positive in the fixed-effects regression, the event study and out of sample) and the
    forecasts don't use it yet -> propose `forecast.cost_push: {enabled: true, beta, horizon_days: 7}`;
  * the forecasts use it but the evidence no longer supports it -> propose switching it off.
Nothing else: a study that's still too early or unsupported doesn't need the owner's time (the dashboard shows it).
"""

from __future__ import annotations

import math

from . import costpush


def _tags(universe) -> dict[int, set]:
    if universe is None or not hasattr(universe, "id_to_entry"):
        return {}
    return {int(i): set(e.tags) for i, e in universe.id_to_entry.items()}


def find_cost_push(ctx: dict) -> list[dict]:
    from .research import _finding

    daily, recipes = ctx.get("daily"), ctx.get("recipes") or []
    store, settings = ctx.get("store"), ctx.get("settings")
    if daily is None or getattr(daily, "empty", True) or not recipes:
        return []
    vendor = (store.read_json("static/vendor_prices.json", {}) or {}) if store is not None else {}
    g = costpush.build_graph(recipes)
    P = costpush.panels(daily)
    if P is None:
        return []
    C = costpush.costs(P, g, vendor)
    st = costpush.study(P, C, ctx.get("meta") or {}, _tags(ctx.get("universe")))
    cur = (settings.get("forecast.cost_push", {}) if settings is not None else {}) or {}
    h = st.get("horizon_days", 7)
    push = (st.get("push") or {}).get(h) or {}
    fe, ev, oos = push.get("fe") or {}, push.get("event") or {}, push.get("oos") or {}
    evidence = {"days": st.get("days"), "products": st.get("products"), "sources": st.get("sources"),
                "beta": (fe.get("coef") or {}).get("x"), "ci90": (fe.get("ci90") or {}).get("x"),
                "event": {k: ev.get(k) for k in ("events", "diff", "ci90", "hit")} if ev else None,
                "out_of_sample_ic": oos.get("ic"), "ic_t": oos.get("ic_t"), "noise": st.get("noise"),
                "subsets": st.get("subsets")}
    if st.get("verdict") == "proven" and not cur.get("enabled"):
        b = float(st["beta"])
        return [_finding(
            "cost_push", f"Reagent costs lead crafted items: about {b:.0%} of a cost jump shows up within {h} days",
            f"On {st.get('days')} days of our own history ({st.get('products')} crafted items), a rise in an item's "
            f"crafting cost while the item lagged was followed by the item rising: the regression with item effects "
            f"gives {b:.2f} (90% interval {evidence['ci90']}), items whose reagents jumped 15%+ beat same-day lookalikes "
            f"by {math.expm1(ev.get('diff') or 0):+.1%}, and the signal ranked later days correctly (IC "
            f"{oos.get('ic')}). Accepting adds that catch-up to the forecasts of the items on the Reagent watch, so "
            "their wagers and holds see it too.",
            evidence,
            [{"op": "set", "file": "config/settings.yaml", "path": "forecast.cost_push",
              "value": {"enabled": True, "beta": round(b, 3), "horizon_days": int(h)}, "old": cur or None}],
            0.6, "medium")]
    if cur.get("enabled") and st.get("verdict") == "not supported":
        return [_finding(
            "cost_push", "Reagent costs no longer lead crafted items: take the catch-up out of the forecasts",
            f"With {st.get('days')} days of history the effect is gone ({evidence['beta']}, 90% interval "
            f"{evidence['ci90']}). Accepting switches the cost-push term off; the Reagent watch list stays as a hint.",
            evidence,
            [{"op": "set", "file": "config/settings.yaml", "path": "forecast.cost_push",
              "value": {**cur, "enabled": False}, "old": cur}],
            0.5, "medium")]
    return []
