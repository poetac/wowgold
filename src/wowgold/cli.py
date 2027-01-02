"""Command line: `wowgold <command>`. See docs/RUNBOOK.md for when to use each."""

from __future__ import annotations

import argparse
import json
import logging
import sys
from datetime import date
from pathlib import Path


def _setup_logging(verbose: bool) -> None:
    logging.basicConfig(level=logging.DEBUG if verbose else logging.INFO, format="%(levelname)s %(name)s: %(message)s")


def cmd_run(a) -> int:
    from .pipeline import FatalError, run
    try:
        ctx = run(force=a.force, collect=not a.no_collect, alerts=not a.no_alerts, site_url=a.site_url,
                  collect_only=a.collect_only)
    except FatalError as exc:
        print(json.dumps({"fatal": str(exc)[:500]}))
        return 2
    print(json.dumps({"errors": ctx.health["errors"], "steps": ctx.health["steps"], "plan": ctx.plan.get("headline")}, indent=1, default=str))
    return 0 if not ctx.health["errors"] else 1


def cmd_status(a) -> int:
    from .config import Paths
    from .store import Store
    p = Paths()
    st = Store(p.data, p.cache)
    print(json.dumps(st.read_json("state/health.json", {}), indent=1, default=str))
    return 0


def cmd_research_run(a) -> int:
    """Analyze a throwaway copy of the data (analysis steps the Arena and log paper trades as a side effect; a
    research update must change nothing but research/ and the news watcher's memory)."""
    import shutil
    import tempfile

    from .config import Paths
    from .pipeline import analyze, load_context
    from .research import run_update
    real = Paths()
    tmp = None
    paths = real
    if not getattr(a, "write", False) and real.data.exists():
        tmp = Path(tempfile.mkdtemp(prefix="wowgold-ro-"))
        shutil.copytree(real.data, tmp / "data", ignore=shutil.ignore_patterns(".git"), symlinks=True)
        paths = Paths(repo=real.repo, data=tmp / "data", cache=tmp / "cache", site_out=tmp / "site")
    try:
        ctx = load_context(paths)
        analyze(ctx)
        external = []
        if a.external:
            from .research import validate_external
            import yaml
            external, problems = validate_external(yaml.safe_load(Path(a.external).read_text(encoding="utf-8")) or [], real.repo)
            for p_ in problems:
                print(f"external finding dropped: {p_}", file=sys.stderr)
        path = run_update({
            "paths": ctx.paths, "settings": ctx.settings, "view": ctx.view, "hourly": ctx.hourly, "daily": ctx.daily,
            "calendar": ctx.calendar, "priors": ctx.priors, "universe": ctx.universe, "unresolved": ctx.unresolved,
            "recipes": ctx.recipes, "meta": ctx.meta, "paper_summary": ctx.paper_summary, "store": ctx.store,
            "lab": ctx.lab,
            "now": ctx.now, "data_as_of": ctx.data_ts.isoformat() if ctx.data_ts else None, "external": external,
            "news": not getattr(a, "no_news", False),
        }, trigger=a.trigger)
        if tmp is not None:   # keep only the news watcher's and the Forever watch's memory
            for keep in ("news_seen.json", "forever_watch.json"):
                src = paths.data / "state" / keep
                if src.exists():
                    (real.data / "state").mkdir(parents=True, exist_ok=True)
                    shutil.copy2(src, real.data / "state" / keep)
    finally:
        if tmp is not None:
            shutil.rmtree(tmp, ignore_errors=True)
    print(str(path))
    return 0


def cmd_research_apply(a) -> int:
    from .config import Paths
    from .research import apply_update, latest_update
    p = Paths()
    upd = Path(a.update) if a.update else latest_update(p.research)
    if not upd:
        print("no research update found", file=sys.stderr)
        return 1
    if not upd.is_absolute():
        upd = p.repo / upd if (p.repo / upd).exists() else p.research / "updates" / upd.name
    accept = [x for x in (a.accept or "").split(",") if x]
    ignore = [x for x in (a.ignore or "").split(",") if x] if a.ignore is not None else None
    res = apply_update(p.repo, upd, accept, ignore, reason=a.reason or "", decided_by=a.by)
    print(json.dumps(res, indent=1))
    return 0 if not res["errors"] else 1


def cmd_research_issue(a) -> int:
    from .config import Paths
    from .research import issue_body, latest_update, load_update
    p = Paths()
    upd = Path(a.update) if a.update else latest_update(p.research)
    doc = load_update(upd)
    print(issue_body(doc, upd.name))
    return 0


def cmd_research_parse(a) -> int:
    from .research import parse_issue_decisions
    body = Path(a.body_file).read_text(encoding="utf-8") if a.body_file else sys.stdin.read()
    acc, ign = parse_issue_decisions(body)
    print(json.dumps({"accept": acc, "ignore": ign}))
    return 0


def cmd_config_check(a) -> int:
    from .configcheck import check, notes
    errors = check()
    for e in errors:
        print(f"::error::{e}" if a.github else e)
    for n in notes():       # worth knowing, never a failure: a shopping list's name that matches no item yet
        print(f"::notice::{n}" if a.github else f"note: {n}")
    print("config ok" if not errors else f"{len(errors)} config problem(s)")
    return 0 if not errors else 1


def cmd_site_check(a) -> int:
    from .configcheck import check_site
    problems = check_site(a.dir)
    for p_ in problems:
        print(p_)
    print("site complete" if not problems else "site incomplete: not deploying it")
    return 0 if not problems else 1


def cmd_rebuild_daily(a) -> int:
    """Recompute daily rows from archived days (release assets h<house>_<day>.csv.gz, e.g. downloaded with
    `gh release download archive-2026-11 --pattern 'h114_*'`): repairs a day after a bug or a schema change."""
    from .config import Paths
    from .store import Store, daily_from_archive
    p = Paths()
    st = Store(p.data, p.cache)
    done = {}
    for f in sorted(Path(a.from_dir).glob(f"h{a.house}_*.csv.gz")):
        day = f.name[len(f"h{a.house}_"): -len(".csv.gz")]
        if a.days and day not in a.days.split(","):
            continue
        rows = daily_from_archive(f, day)
        if rows is not None and not rows.empty:
            done[day] = st.replace_daily(int(a.house), rows)
    print(json.dumps({"house": a.house, "days": done}, indent=1))
    return 0 if done else 1


def cmd_restore(a) -> int:
    """Refill the data dir (WOWGOLD_DATA) from downloaded archive release files after a loss: hourly rows of the
    tracked items, missing daily days, order-book shapes and intraday weeks (restore.refill, docs/RECOVERY.md)."""
    from .config import Paths, Settings
    from .restore import check_archives, refill
    from .store import Store
    p = Paths()
    bad = check_archives(Path(a.archives))
    if bad:
        print("\n".join(bad))
        print("archive files that cannot be read: nothing written (download them again)")
        return 2
    rep = refill(Store(p.data, p.cache), Settings.load(p), Path(a.archives), dry_run=a.dry_run)
    print(json.dumps(rep, indent=1))
    return 0 if rep["archives"] else 1


def cmd_sales_check(a) -> int:
    """What the sales estimate between a market day's two raw snapshots rests on (snapshot.pair_report)."""
    import json

    import pandas as pd

    from .snapshot import pair_report

    first, second = pd.read_csv(a.first), pd.read_csv(a.second)
    gap = 1.0
    if "ts" in first and "ts" in second and len(first) and len(second):
        gap = (pd.Timestamp(second["ts"].iloc[0]) - pd.Timestamp(first["ts"].iloc[0])).total_seconds() / 3600.0
    if gap <= 0:
        print("the second file is not later than the first")
        return 2
    rep = pair_report(first, second, gap, top=a.top)
    if a.json:
        print(json.dumps(rep, indent=1))
        return 0
    lo = rep["sold_lo"] or 0
    print(f"{rep['gap_hours']} h between the snapshots, {rep['items']} items with listings that changed")
    print(f"counted as sold: {lo:,} units (upper bound {rep['sold_hi']:,})")
    print(f"  certain (taken from a listing still there): {rep['sold_sure']:,}"
          + (f" = {rep['sure_share']:.0%}" if rep["sure_share"] is not None else ""))
    if rep.get("sold_chain"):
        print(f"  whole listings gone ahead of a certain fill (sold unless cancelled first): {rep['sold_chain']:,}"
              + (f" = {rep['sold_chain'] / lo:.0%}" if lo else ""))
    rp = rep.get("reposts") or {}
    if rp.get("listings", {}).get("gone_lo"):
        rates = rp["twin_rate"]
        show = ", ".join(f"{k} {v:.0%}" for k, v in rates.items() if v is not None)
        print(f"  whole listings with a twin posted (same quantity, at or up to 5% under): {rp['repost_units']:,} units"
              + (f" = {rp['repost_units'] / lo:.0%}" if lo else "")
              + f"; the mark on listings: {show} (a repost sign only if gone_lo is clearly above partial)")
    g = rep["gone_whole"]
    print(f"  whole listings gone from the bottom (sold or cancelled): {g['units']:,} units in {g['listings']:,} listings")
    for b in g["by_size"]:
        size = f"{b['from']}-{b['to']}" if b["to"] else f"{b['from']}+"
        print(f"    {size:>9} units a listing: {b['units']:>10,} units in {b['listings']:>6,}"
              f"  reprice suspects: {b['suspect_units']:,} in {b['reprice_suspects']}")
    for m in rep.get("most_unsure") or []:
        print(f"  item {m['item']}: {m['sold_lo'] - m['sold_sure']:,} of {m['sold_lo']:,} not certain")
    return 0


def cmd_bet_add(a) -> int:
    from .config import Paths
    from ruamel.yaml import YAML
    y = YAML()
    p = Paths().ledger / "bets.yaml"
    data = y.load(p.read_text(encoding="utf-8")) if p.exists() else {"bets": []}
    data = data or {"bets": []}
    data.setdefault("bets", [])
    today = date.today().isoformat()
    bid = a.id or f"B-{today}-{a.item.lower().replace(' ', '-')[:24]}"
    entry = {"id": bid, "opened": today, "item": a.item, "kind": a.kind, "thesis": a.thesis, "qty": a.qty,
             "entry": a.entry, "target": a.target, "target_date": a.by, "status": "open", "play_money": a.play}
    data["bets"].append({k: v for k, v in entry.items() if v is not None})
    with p.open("w", encoding="utf-8") as fh:
        y.dump(data, fh)
    print(bid)
    return 0


def cmd_auctionator_import(a) -> int:
    from .auctionator import import_file
    from .config import Paths
    from .store import Store
    p = Paths()
    rep = import_file(Store(p.data, p.cache), a.file, a.realm)
    print(json.dumps(rep, indent=1))
    return 0


def cmd_contrib_ingest(a) -> int:
    from . import contrib
    from .config import Paths
    from .store import Store
    p = Paths()
    rep = contrib.ingest_text(Store(p.data, p.cache), Path(a.file).read_text(encoding="utf-8", errors="replace"),
                              a.who, cfg=contrib.load_config(p), source="upload")
    print(json.dumps(rep, indent=1))
    return 0 if not rep.get("error") else 1


def cmd_contrib_summary(a) -> int:
    from . import contrib
    from .config import Paths
    from .store import Store
    p = Paths()
    print(contrib.to_text(contrib.summary(Store(p.data, p.cache), days=a.days)), end="")
    return 0


def cmd_bugs_list(a) -> int:
    from . import bugs
    from .config import Paths
    from .store import Store
    p = Paths()
    for r in bugs.pending(Store(p.data, p.cache)):
        print(f"{r['uid']}  {r['at']}  {r['who']}: {r['text'][:100]}")
    return 0


def cmd_bugs_file(a) -> int:
    from . import bugs
    from .config import Paths
    from .store import Store
    p = Paths()
    rep = bugs.file_issues(Store(p.data, p.cache))
    print(json.dumps(rep, indent=1))
    return 0 if not rep.get("error") else 1


def cmd_metadata_import_classic(a) -> int:
    from .auctionator import load_backfill
    from .config import Paths
    from .metadata import import_classic_items
    from .store import Store
    p = Paths()
    store = Store(p.data, p.cache)
    bf = load_backfill(store)
    market = set(bf["item"].astype(int)) if not bf.empty else set()
    print(json.dumps(import_classic_items(store, a.file, market), indent=1))
    return 0


def cmd_discord_poll(a) -> int:
    from .config import Paths
    from .discord_bot import SiteData, poll
    from .store import Store
    p = Paths()
    rep = poll(p, Store(p.data, p.cache), site=SiteData(site_dir=a.site_dir) if a.site_dir else None, dry_run=a.dry_run,
               defer=a.defer)
    print(json.dumps(rep, indent=1, default=str))
    return 0  # Discord trouble is reported, never fatal: the next poll retries


def cmd_discord_deliver(a) -> int:
    from .config import Paths
    from .discord_bot import SiteData, deliver
    from .store import Store
    p = Paths()
    rep = deliver(p, Store(p.data, p.cache), site=SiteData(site_dir=a.site_dir) if a.site_dir else None)
    print(json.dumps(rep, indent=1, default=str))
    return 0


def cmd_inbox_reapply(a) -> int:
    """Re-apply decisions to a fresh checkout of main (after a push conflict reset it): the handlers are idempotent,
    so a decision already on main changes nothing."""
    from .config import Paths
    from .inbox import reapply
    from .store import Store
    p = Paths()
    uids = [u for u in (a.uids or "").split(",") if u]
    if a.from_report:
        rep = json.loads(Path(a.from_report).read_text(encoding="utf-8") or "{}")
        inb = rep.get("inbox") or rep
        uids += [r["uid"] for b in ("applied", "skipped") for r in inb.get(b) or [] if r.get("uid")]
    print(json.dumps(reapply(p, Store(p.data, p.cache), uids), indent=1, default=str))
    return 0


def cmd_inbox_process(a) -> int:
    from .config import Paths
    from .inbox import process
    from .store import Store
    p = Paths()
    rep = process(p, Store(p.data, p.cache), sync_issues=not a.no_issues)
    print(json.dumps(rep, indent=1, default=str))
    return 0  # a bad decision (unknown id) is recorded as failed, not retried


def cmd_inbox_list(a) -> int:
    from .config import Paths
    from .inbox import pending
    from .store import Store
    p = Paths()
    print(json.dumps(pending(Store(p.data, p.cache)), indent=1, default=str))
    return 0


def cmd_notify(a) -> int:
    """Post one Discord message from a workflow (research ready, a failed run), never crashing the job and never
    printing the webhook (docs/RUNBOOK.md)."""
    from .alerts import Discord
    from .config import Paths, Settings
    from .store import Store
    p = Paths()
    disc = Discord(Store(p.data, p.cache), Settings.load(p))
    if not disc.enabled:
        print("discord not configured")
        return 0
    try:
        if a.what == "research":
            ok = disc.research_ready(a.title or "Scout report ready", a.url or "", int(a.count or 0))
        else:
            ok = disc.health(a.message or "A workflow run failed.", key=a.key or a.what, hours=float(a.hours))
            disc.save()
    except Exception as exc:  # a notification must never fail the job
        print(f"notify failed: {type(exc).__name__}")
        return 0
    print("sent" if ok else "not sent (deduplicated or Discord said no)")
    return 0


def cmd_health(a) -> int:
    """How fresh the data is and whether the workflows run (wowgold.health). Exit 0, or with --strict 1 when there
    is a problem worth an alert. --notify posts each problem to Discord once (never fails the job)."""
    from .config import Paths, Settings
    from .health import notify, report, text
    from .store import Store
    p = Paths()
    store, settings = Store(p.data, p.cache), Settings.load(p)
    runs = None
    for f in a.runs or []:
        try:
            d = json.loads(Path(f).read_text(encoding="utf-8"))
        except (OSError, ValueError) as exc:     # a failed `gh api` leaves an empty file: report without the runs
            print(f"runs file {f}: {type(exc).__name__}", file=sys.stderr)
            continue
        runs = (runs or []) + list((d.get("workflow_runs") if isinstance(d, dict) else d) or [])
    study = None
    if a.study_commits:
        try:
            d = json.loads(Path(a.study_commits).read_text(encoding="utf-8"))
            study = d if isinstance(d, list) else None
        except (OSError, ValueError) as exc:     # unread: the study check stays silent rather than guess
            print(f"study commits file {a.study_commits}: {type(exc).__name__}", file=sys.stderr)
    rep = report(store, settings, runs=runs, study_commits=study)
    print(json.dumps(rep, indent=1, default=str) if a.json else text(rep))
    if a.notify:
        from .alerts import Discord
        try:
            disc = Discord(store, settings)
            if disc.enabled:
                sent = notify(rep, disc, tz=settings.get("time.timezone", "America/Phoenix"))
                disc.save()
                print(f"alerts sent: {len(sent)}")
            else:
                print("discord not configured")
        except Exception as exc:  # an alert must never fail the job
            print(f"notify failed: {type(exc).__name__}")
    return 1 if a.strict and rep["status"] == "alert" else 0


def cmd_selftest(a) -> int:
    from .selftest import main as st_main
    return st_main()


def _predict_ctx(a):
    from datetime import datetime, timezone

    from .config import Paths
    from .store import Store
    p = Paths()
    return p, Store(p.data, p.cache), Path(a.dir) if a.dir else p.research / "predictions", datetime.now(timezone.utc)


def cmd_predict(a) -> int:
    """Prediction cards (research/predictions/README.md): check, freeze, score once, summary."""
    from . import predictions as pr
    p, store, pdir, now = _predict_ctx(a)
    try:
        if a.pcmd == "check":
            card = pr.load_card(a.card)
            problems = pr.validate(card)
            for x in problems:
                print(f"problem: {x}")
            if card.get("kind") == "play_call":
                ids = pr.resolve_goods(list(card.get("quantities") or {}), store.load_items_meta())
                if not problems:
                    base = pr.call_prices(store, {**card, "extend_days": 0}, ids,
                                          {"base": pr._window(card["base_window"])})["prices"]["base"]
                    for n in ids:
                        v = base.get(n)
                        print(f"base {card.get('column', 'min_med')} {n} on {card['house']}: "
                              + (f"{v:.0f}c ({v / 10000:.2f}g)" if v else "short"))
                print(f"{card.get('id')}: a play call, " + ("ok" if not problems else f"{len(problems)} problem(s)"))
                return 1 if problems else 0
            t = card.get("target") or {}
            ids = pr.resolve_goods(t.get("goods") or [], store.load_items_meta())
            print("goods: " + ", ".join(f"{n} = {i}" for n, i in ids.items()))
            if not problems:
                hv = pr.house_values(store, card, ids)
                for h, vals in hv["base"].items():
                    for n, i in ids.items():
                        v = vals.get(i)
                        print(f"base {t['column']} {n} on {h}: " + (f"{v:.0f}c ({v / 10000:.2f}g)" if v else "short"))
                for h, c in hv["control"].items():
                    print(f"control on {h} (base to target window, so far): {c:+.4f}")
            print("card ok" if not problems else f"{len(problems)} problem(s)")
            return 1 if problems else 0
        if a.pcmd == "freeze":
            fz = pr.freeze(Path(a.card), pdir, store, now, p.repo)
            print(json.dumps(fz, indent=1))
            return 0
        if a.pcmd == "factory":
            from . import factory as fa
            rep = fa.run(a.month, pdir, store, now, p.repo, p.config, Path(a.rule) if a.rule else None)
            print(fa.report_text(rep))
            return 0
        if a.pcmd == "score":
            res = pr.score(a.id, pdir, store, now)
            print(f"{a.id}: {res['line']}")
            for x in res["data_incidents"]:
                print(f"DATA INCIDENT: {x}")
            return 0
        s = pr.summary(pdir)
        if a.line:
            print(pr.status_line(s, now.date()))
            return 0
        for r in s["rows"]:
            print(f"{r['id']}  lead {r['lead_days']} d  {r['line']}")
        ct = s["clusters"]
        ci = f"[{ct['ci'][0]:+.3f}, {ct['ci'][1]:+.3f}]" if ct["ci"] else "none yet"
        print(f"{s['cards']} scored, {s['void']} void; {ct['k']} clusters, 90% interval of the score against "
              f"no_change {ci}; coverage {s['coverage']} (expected 90% ranges {s['coverage_expected_90pct']})")
        print(f"record: {s['word']}")
        fac = (s.get("tracks") or {}).get("factory")
        if fac is not None:
            ft = fac["clusters"]
            fci = f"[{ft['ci'][0]:+.3f}, {ft['ci'][1]:+.3f}]" if ft["ci"] else "none yet"
            print(f"factory record ({s['factory']['frozen']} frozen): {fac['cards']} scored, {fac['void']} void; "
                  f"{ft['k']} clusters, 95% interval {fci}; {fac['word']}")
        c = s["calls"]
        print(f"play calls: {c['scored']} scored, {c['void']} void; {c['value_g']:+.2f}g against the defaults, "
              f"regret {c['regret_g']:.2f}g; {c['verdicts']}")
        print(f"{s['frozen']} frozen; next score dates: "
              + (", ".join(f"{r['score_on']} {r['id']}" for r in s["next"]) or "none"))
        return 0
    except pr.CardError as exc:
        print(f"refused: {exc}")
        return 2


def cmd_replay(a) -> int:
    """Replay the coach's Discord callouts hour by hour over the history and score each in hindsight (replay.py)."""
    from .replay import main as replay_main
    return replay_main(a.start, a.end, a.out, a.quiet, a.with_rules, a.only)


def cmd_favor(a) -> int:
    """Merchant's Favor and the trade factions priced from the data (favor.py): crates, writs, Honored, Undercity."""
    from .favor import main as favor_main
    return favor_main(a.out, a.as_of, a.rows)


def cmd_quests(a) -> int:
    """The quests he is carrying and the readings beside them (questlog.py), from the synced character record."""
    from . import questlog
    from .config import Paths
    from .store import Store

    p = Paths()
    print(questlog.main(Store(p.data, p.cache), a.char, a.json))
    return 0


def cmd_legacy(a) -> int:
    """Legacy points, the challenges and the Explorer sweep from the addon sync (legacy.py)."""
    from .legacy import main as legacy_main
    return legacy_main(a.out, a.char)


def cmd_coach(a) -> int:
    """The coach page (coach.py): goals, raid kit, profession signals, prediction cards, calendar, callouts."""
    from .coach import main as coach_main
    return coach_main(a.out, a.as_of)


def cmd_forecast_shadow_report(a) -> int:
    """The live forecasts against the shadow model's (forecast.shadow) on paired scored rows: WIS ratio, coverage,
    by horizon, with day-clustered ranges (forecast.shadow_report)."""
    from datetime import timedelta

    from .config import Paths, Settings, now_utc
    from .forecast import shadow_report, shadow_report_text
    from .store import Store
    p = Paths()
    store, settings = Store(p.data, p.cache), Settings.load(p)
    model = a.model or str(settings.get("forecast.shadow", "v2") or "off")
    if model in ("off", "False"):
        print("forecast.shadow is off: name a shadow with --model (legacy, v2, v3)", file=sys.stderr)
        return 2
    since = (now_utc() - timedelta(days=a.days)).isoformat()
    months = max(2, a.days // 28 + 2)
    live = [r for r in store.read_scores(months=months) if str(r.get("target", "")) >= since]
    shadow = [r for r in store.read_monthly(f"learn/scores_{model}", months) if str(r.get("target", "")) >= since]
    rep = shadow_report(live, shadow, market_day=settings.market_day, model=model)
    print(json.dumps(rep, indent=1) if a.json else shadow_report_text(rep))
    return 0


def cmd_training(a) -> int:
    """What class training costs to 60, from the trainer's window as the addon read it (training.py)."""
    from . import training
    from .config import Paths
    from .store import Store
    p = Paths()
    inv = Store(p.data, p.cache).read_json("ledger/inventory.json", {}) or {}
    print(training.report(inv))
    return 0


def cmd_clock(a) -> int:
    """The market clock: per kind of good, its buy or sell hours and whether they held in the left-out weeks."""
    from . import clock
    from .config import Paths, Settings
    from .store import Store
    from datetime import datetime, timezone
    p = Paths()
    store, s = Store(p.data, p.cache), Settings.load(p)
    now = datetime.now(timezone.utc)
    if a.rebuild:
        hourly = store.load_hourly(s.primary_house, days=int(s.get("market_clock.days", 28)), end=now,
                                   columns=["n", "min", "mkt", "sold_sure", "gap_h"])
        c = clock.build(hourly, store.load_items_meta(), now, tz_hours=int(s.get("market_clock.tz_hours", -7)),
                        threshold=float(s.get("market_clock.threshold", 0.02)), min_gain=float(s.get("market_clock.min_gain", 0.01)))
    else:
        c = store.read_json(f"learn/clock/{s.primary_house}.json", None)
    print("\n".join(clock.describe(c)))
    return 0


def cmd_gear_watch(a) -> int:
    """The watched gear on the auction house now, each random suffix apart (gearwatch.py)."""
    from . import gearwatch as gw
    from .config import Paths, Settings
    from .money import fmt
    from .store import Store
    p = Paths()
    store = Store(p.data, p.cache)
    names = {int(i): str(r.get("name") or "") for i, r in store.load_items_meta().items()}
    t, ts = gw.table(store, a.house or Settings.load(p).primary_house, p.config, names)
    if ts is None:
        print("The gear watch has no rows yet: the collector writes them from its first snapshot after the merge.")
        return 0
    t = t[(t["req"] >= a.min_level) & (t["req"] <= a.max_level)]
    if a.slot:
        t = t[t["slot"].str.lower() == a.slot.lower()]
    if a.name:
        t = t[t["name"].str.contains(a.name, case=False, regex=False)]
    if a.cheap:
        t = t[t["days"].ge(3) & t["ratio"].le(0.7)].sort_values("ratio")
    print(f"{len(t)} watched pieces, snapshot {ts}. usual: median of the last 14 days' median lowest price.")
    for r in t.head(a.top).itertuples():
        was = f"usual {fmt(int(r.usual))} ({int(r.days)} days, {r.gone_day:.1f} gone a day)" if r.usual == r.usual else "no usual price yet"
        print(f"  {r.name}  level {r.req}  {r.slot}  {fmt(int(r.min))} x{r.n}  {was}  in {r.uses} lists, best #{r.best}")
    return 0


def cmd_profession(a) -> int:
    """A profession's cheapest leveling path priced from the latest snapshots (profpath.py)."""
    from .profpath import main as prof_main
    return prof_main(a.name, a.start, a.target, a.level, a.house, a.faction, a.out, a.json, a.sources,
                     a.max_visits, a.trip_gold, a.detour, a.char, a.disenchant)


def cmd_bis(a) -> int:
    """Best gear for a class, spec and level from every source, from library/gear (bis.py). Reads only."""
    from . import bis
    try:
        if a.item:
            for r in bis.find_items(a.item):
                print(f"{r['name']} (id {r['id']}, item level {r.get('ilvl')}, requires {r.get('req') or '-'}, {r.get('bind')}, "
                      f"{r['slot']}{' ' + (r.get('armor') or r.get('kind') or '') if (r.get('armor') or r.get('kind')) else ''})")
                print("  " + (bis.stat_text(r) or "no stats"))
                if bis.needs(r):
                    print("  " + bis.needs(r))
                print("  " + bis.source_text(r, None, limit=12))
                if r.get("suffixes"):
                    print("  random suffixes: " + ", ".join(bis.suffixes()[str(s)]["name"] for s in r["suffixes"][:12])
                          + (" ..." if len(r["suffixes"]) > 12 else ""))
                if r.get("set") and r.get("set_id") and str(r["set_id"]) in bis.sets():
                    for b in bis.sets()[str(r["set_id"])]["bonuses"]:
                        print(f"  set ({b['count']}): {b['text']}")
            return 0
        if not a.build:
            print("builds: " + ", ".join(bis.specs()))
            return 0
        spec = bis.find_spec(" ".join(a.build))
        side = None if a.side == "any" else a.side.capitalize()
        if a.slot:
            rows = bis.slot_list(spec, a.level, a.slot, side, a.source.split(",") if a.source else None, a.top)
            if a.json:
                print(json.dumps(rows, indent=1))
                return 0
            print(f"{bis.spec_data(spec)['label']}, level {a.level}, {a.slot}" + (f", {a.source}" if a.source else "")
                  + f" ({side or 'either side'}; score in {bis.spec_data(spec)['ref']} points)")
            for n, r in enumerate(rows, 1):
                print(f"{n:2}. {r['score']:6.1f} {r['how']:8} {r['name']} (req {r['req'] or '-'}): {r['stats']}")
                print(f"              {r['source']}" + (f" [{r['needs']}]" if r['needs'] else ""))
                for f in r["flags"]:
                    print(f"              ! {f}")
            return 0
        lo = bis.loadout(spec, a.level, side or "Horde")
        if a.json:
            print(json.dumps(lo, indent=1))
            return 0
        print(f"{lo['label']}, level {a.level}, {lo['side']}: total {lo['total']} {lo['ref']} points")
        for r in lo["rows"]:
            print(f"  {r['slot']:13} {r['score']:6.1f} {r['name']}: {r['stats']}")
            print(f"  {'':13}        {r['source']}" + (f" [{r['needs']}]" if r['needs'] else ""))
            for f in r["flags"]:
                print(f"  {'':13}        ! {f}")
        for s in lo["active_sets"]:
            parts = s[4]
            kept = [p[0] if isinstance(p, list) else p for p in parts if not isinstance(p, list) or p[1] in ("open", "vs", "biome")]
            how = "simulated" if any(isinstance(p, list) and p[1] == "sim" for p in parts) else "counted"
            print(f"  set bonus {how}: {s[1]} ({s[2]} pieces, +{s[3]} points)"
                  + (f"; ! not scored: {'; '.join(k[:70] for k in kept)}" if kept else ""))
        return 0
    except ValueError as exc:
        print(exc)
        return 2


def cmd_gear_search(a) -> int:
    """Gear and weapons listed on the auction house by slot, type and level (gearsearch.py). Reads only."""
    from . import auctionator, gearsearch
    from .config import Paths, Settings
    from .ledger import parse_price
    from .store import Store
    p = Paths()
    store = Store(p.data, p.cache)
    house = a.house or Settings.load(p).primary_house
    daily = store.load_daily(house, months=2)
    scans = auctionator.load_backfill(store) if house == 114 and not a.no_scan else None
    sfx = store.read_json(gearsearch.SUFFIX_FILE, None)
    # per-suffix rows of his scans (house 114 only: they are his Auctionator's): the newest day and the 7 before
    per = auctionator.load_suffixes(store, last=gearsearch.USUAL_DAYS + 1) if a.suffix and house == 114 else None
    try:
        rows = gearsearch.search(
            store.load_items_meta(), daily, scans, slot=_csv(a.slot), type=_csv(a.type), kind=a.kind,
            min_level=a.min_level, max_level=a.max_level, quality=a.quality, name=a.name,
            max_price=parse_price(a.max_price) if a.max_price else None,
            suffix_items=sfx if isinstance(sfx, list) else None, sort=a.sort, top=a.top, suffix=a.suffix, suffixes=per)
    except ValueError as exc:
        print(exc)
        return 2
    if a.json:
        print(json.dumps(rows, indent=1, default=str))
    else:
        print(gearsearch.report(rows, house, suffix_known=isinstance(sfx, list)))
    return 0


def _csv(v: str | None) -> list[str] | None:
    return [x.strip().lower() for x in v.split(",") if x.strip()] if v else None


def cmd_patchwatch(a) -> int:
    """Blizzard's posts against the facts the plans rest on (patch_watch.py, docs/PATCH-WATCH.md). Never fails a job."""
    from . import patch_watch as pw
    from .config import Paths, Settings
    from .store import Store
    p = Paths()
    store = Store(p.data, p.cache)
    cfg = pw.load(p.config / "patch_watch.yaml")
    if a.pwcmd == "close":
        print(f"closed: {pw.close(store, a.links)}")
        return 0
    if a.pwcmd == "stale":
        print(json.dumps(pw.stale(cfg), indent=1))
        return 0
    if a.pwcmd == "list":
        st = store.read_json(pw.STATE, {}) or {}
        print(json.dumps({"last_check": st.get("last_check"), "errors": st.get("errors"), "open": st.get("open") or []},
                         indent=1))
        return 0
    try:
        rep = pw.check(cfg, store, force=a.force)
    except Exception as exc:   # the watch must never fail the collect run
        print(f"patch watch failed: {type(exc).__name__}")
        return 0
    print(json.dumps({k: (len(v) if k == "new" else v) for k, v in rep.items()}, indent=1))
    for e in rep["new"]:
        print(f"- {e['title']}: {', '.join(h['fact'] for h in e['hits'])}")
    if a.notify:
        from .alerts import Discord
        try:
            disc = Discord(store, Settings.load(p))
            print(f"callouts sent: {pw.notify(store, disc)}" if disc.enabled else "discord not configured")
        except Exception as exc:
            print(f"notify failed: {type(exc).__name__}")
    return 0


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="wowgold", description="WoW Forever auction house intelligence")
    ap.add_argument("-v", "--verbose", action="store_true")
    sub = ap.add_subparsers(dest="cmd", required=True)

    r = sub.add_parser("run", help="hourly pipeline: ingest, collect, analyze, plan, alerts, site")
    r.add_argument("--force", action="store_true", help="process even if the snapshot is unchanged")
    r.add_argument("--no-collect", action="store_true", help="analyze existing data only")
    r.add_argument("--collect-only", action="store_true", help="stop after collecting (commit before analyzing)")
    r.add_argument("--no-alerts", action="store_true")
    r.add_argument("--site-url", default=None)
    r.set_defaults(fn=cmd_run)

    s = sub.add_parser("status", help="print the last run's health")
    s.set_defaults(fn=cmd_status)

    rs = sub.add_parser("research", help="market research updates")
    rsub = rs.add_subparsers(dest="rcmd", required=True)
    rr = rsub.add_parser("run", help="write a new research update with findings")
    rr.add_argument("--trigger", default="manual", choices=["manual", "weekly", "session"])
    rr.add_argument("--external", help="YAML list of external findings (from a Claude session)")
    rr.add_argument("--no-news", action="store_true", help="skip the news feeds (e.g. no internet in this session)")
    rr.add_argument("--write", action="store_true",
                    help="analyze the real data dir instead of a throwaway copy (steps the Arena, logs paper trades)")
    rr.set_defaults(fn=cmd_research_run)
    ra = rsub.add_parser("apply", help="accept/ignore findings and patch config")
    ra.add_argument("--update", help="update file (default: latest)")
    ra.add_argument("--accept", default="", help="comma-separated finding ids")
    ra.add_argument("--ignore", default=None, help="comma-separated ids (default: everything not accepted)")
    ra.add_argument("--reason", default="")
    ra.add_argument("--by", default="you")
    ra.set_defaults(fn=cmd_research_apply)
    ri = rsub.add_parser("issue-body", help="print the GitHub issue body for an update")
    ri.add_argument("--update")
    ri.set_defaults(fn=cmd_research_issue)
    rp = rsub.add_parser("parse-issue", help="read ticked findings from an issue body")
    rp.add_argument("--body-file")
    rp.set_defaults(fn=cmd_research_parse)

    cf = sub.add_parser("config", help="check the config files")
    cfsub = cf.add_subparsers(dest="cfcmd", required=True)
    cc = cfsub.add_parser("check", help="load every config file with the real loaders and check types")
    cc.add_argument("--github", action="store_true", help="print problems as GitHub annotations")
    cc.set_defaults(fn=cmd_config_check)
    sc = sub.add_parser("site", help="check a built dashboard before deploying it")
    scsub = sc.add_subparsers(dest="scmd", required=True)
    sck = scsub.add_parser("check")
    sck.add_argument("--dir", required=True)
    sck.set_defaults(fn=cmd_site_check)

    rd = sub.add_parser("rebuild-daily", help="recompute daily rows from archived days (repairs)")
    rd.add_argument("--house", required=True)
    rd.add_argument("--from", dest="from_dir", required=True, help="folder with h<house>_<day>.csv.gz archive files")
    rd.add_argument("--days", default="", help="only these days (comma-separated YYYY-MM-DD)")
    rd.set_defaults(fn=cmd_rebuild_daily)

    rs_ = sub.add_parser("restore", help="refill a restored data branch from archive release files (docs/RECOVERY.md)")
    rs_.add_argument("--archives", required=True, help="folder with h<house>_<day>.csv.gz files of the archive releases")
    rs_.add_argument("--dry-run", action="store_true", help="report what would be refilled, write nothing")
    rs_.set_defaults(fn=cmd_restore)

    sk = sub.add_parser("sales-check", help="what the sales estimate between a day's two raw snapshots rests on")
    sk.add_argument("--first", required=True, help="raw<house>_<day>.csv.gz (the day's first snapshot)")
    sk.add_argument("--second", required=True, help="rawb<house>_<day>.csv.gz (the next one)")
    sk.add_argument("--top", type=int, default=10)
    sk.add_argument("--json", action="store_true")
    sk.set_defaults(fn=cmd_sales_check)

    b = sub.add_parser("bet", help="record a bet by hand in ledger/bets.yaml")
    bsub = b.add_subparsers(dest="bcmd", required=True)
    ba = bsub.add_parser("add")
    ba.add_argument("--item", required=True)
    ba.add_argument("--qty", type=int)
    ba.add_argument("--entry", help="e.g. 6s or 1g 20s")
    ba.add_argument("--target", help="e.g. 9s")
    ba.add_argument("--by", help="target date YYYY-MM-DD")
    ba.add_argument("--kind", default="event", choices=["event", "swing", "craft", "wild"])
    ba.add_argument("--thesis", default="")
    ba.add_argument("--play", action="store_true", help="counts against play money")
    ba.add_argument("--id")
    ba.set_defaults(fn=cmd_bet_add)

    au = sub.add_parser("auctionator", help="import Auctionator's price history and posting history")
    ausub = au.add_subparsers(dest="acmd", required=True)
    ai = ausub.add_parser("import")
    ai.add_argument("--file", required=True, help="path to Auctionator.lua (SavedVariables)")
    ai.add_argument("--realm", default="PvE Horde", help='Auctionator realm key; Normal Horde is "PvE Horde"')
    ai.set_defaults(fn=cmd_auctionator_import)

    md = sub.add_parser("metadata", help="item names and recipes from offline sources")
    mdsub = md.add_subparsers(dest="mcmd", required=True)
    mc = mdsub.add_parser("import-classic", help="import the open wow-classic-items dataset (npm pack wow-classic-items)")
    mc.add_argument("--file", required=True, help="path to package/data/json/data.json")
    mc.set_defaults(fn=cmd_metadata_import_classic)

    dc = sub.add_parser("discord", help="Nixxle, the two-way Discord bot (docs/DISCORD.md)")
    dcsub = dc.add_subparsers(dest="dcmd", required=True)
    dp = dcsub.add_parser("poll", help="answer commands, read reactions, apply the inbox, post new cards")
    dp.add_argument("--site-dir", help="read dashboard JSON from a local site build instead of GitHub Pages")
    dp.add_argument("--dry-run", action="store_true", help="read only: post nothing, change nothing")
    dp.add_argument("--defer", action="store_true",
                    help="decide and apply, but keep replies and card posts for `discord deliver` (after the pushes)")
    dp.set_defaults(fn=cmd_discord_poll)
    dd = dcsub.add_parser("deliver", help="send what a deferred poll decided (replies, cards, issue ticks)")
    dd.add_argument("--site-dir")
    dd.set_defaults(fn=cmd_discord_deliver)

    ib = sub.add_parser("inbox", help="owner decisions from Discord and the addon")
    ibsub = ib.add_subparsers(dest="icmd", required=True)
    ip = ibsub.add_parser("process", help="apply every pending decision")
    ip.add_argument("--no-issues", action="store_true", help="don't update research-update issues on GitHub")
    ip.set_defaults(fn=cmd_inbox_process)
    ir = ibsub.add_parser("reapply", help="re-apply decisions after main was reset (push conflict)")
    ir.add_argument("--uids", default="")
    ir.add_argument("--from-report", help="poll.json from `discord poll` (its applied/skipped uids)")
    ir.set_defaults(fn=cmd_inbox_reapply)
    il = ibsub.add_parser("list", help="show pending decisions")
    il.set_defaults(fn=cmd_inbox_list)

    nt = sub.add_parser("notify", help="post a Discord message from a workflow (research ready, a failed run)")
    nt.add_argument("what", choices=["research", "health"])
    nt.add_argument("--title")
    nt.add_argument("--url")
    nt.add_argument("--count", default="0")
    nt.add_argument("--message")
    nt.add_argument("--key", help="de-duplication key for health messages")
    nt.add_argument("--hours", default="6", help="send the same health message at most once per this many hours")
    nt.set_defaults(fn=cmd_notify)

    pw = sub.add_parser("patchwatch", help="Blizzard's posts against the facts the plans rest on (docs/PATCH-WATCH.md)")
    pwsub = pw.add_subparsers(dest="pwcmd", required=True)
    pc = pwsub.add_parser("check", help="read the official feeds (at most once an hour) and keep the posts with hits")
    pc.add_argument("--force", action="store_true", help="ignore the hourly limit")
    pc.add_argument("--notify", action="store_true", help="post a Discord callout for each new post with hits")
    pc.set_defaults(fn=cmd_patchwatch)
    pwsub.add_parser("list", help="the open hits").set_defaults(fn=cmd_patchwatch)
    pwsub.add_parser("stale", help="facts not checked lately, announced facts not yet live").set_defaults(fn=cmd_patchwatch)
    pcl = pwsub.add_parser("close", help="a session handled these posts (by link)")
    pcl.add_argument("links", nargs="+")
    pcl.set_defaults(fn=cmd_patchwatch)

    ct = sub.add_parser("contrib", help="friends' auction house sightings (Goblin Scout, docs/FRIENDS.md)")
    ctsub = ct.add_subparsers(dest="ctcmd", required=True)
    ci = ctsub.add_parser("ingest", help="read one WowGoldScout.lua by hand")
    ci.add_argument("file")
    ci.add_argument("--who", required=True, help="the contributor's alias (config/contributors.yaml)")
    ci.set_defaults(fn=cmd_contrib_ingest)
    cs = ctsub.add_parser("summary", help="who sent what, and the sightings per house and day")
    cs.add_argument("--days", type=int, default=7)
    cs.set_defaults(fn=cmd_contrib_summary)

    bg = sub.add_parser("bugs", help="bug reports from the game and Discord")
    bgsub = bg.add_subparsers(dest="bgcmd", required=True)
    bgsub.add_parser("list", help="reports not yet filed").set_defaults(fn=cmd_bugs_list)
    bgsub.add_parser("file", help="file them as GitHub issues (needs GH_TOKEN, GITHUB_REPOSITORY)").set_defaults(fn=cmd_bugs_file)

    he = sub.add_parser("health", help="how fresh the data is, missed snapshot hours, failing workflows")
    he.add_argument("--runs", action="append", help="a saved Actions runs API answer (repeatable)")
    he.add_argument("--study-commits", help="a saved commits API answer for research/AGENDA.md (the daily study)")
    he.add_argument("--json", action="store_true")
    he.add_argument("--notify", action="store_true", help="post each new problem to Discord once")
    he.add_argument("--strict", action="store_true", help="exit 1 when there is a problem worth an alert")
    he.set_defaults(fn=cmd_health)

    pd_ = sub.add_parser("predict", help="long-horizon prediction cards (research/predictions/README.md)")
    pd_.add_argument("--dir", help="the cards' directory (default research/predictions)")
    pdsub = pd_.add_subparsers(dest="pcmd", required=True)
    pdsub.add_parser("check", help="validate a card; print its goods and base values").add_argument("card")
    pdsub.add_parser("freeze", help="freeze a card: base values, grader hash, sha256").add_argument("card")
    pdsub.add_parser("score", help="score a frozen card once, after score_on").add_argument("id")
    fa_ = pdsub.add_parser("factory", help="write and freeze the month's due factory cards (research/predictions/"
                                           "factory.yaml; read only under RECORD_RULES v3)")
    fa_.add_argument("--month", required=True, help="YYYY-MM: the month whose periods are written")
    fa_.add_argument("--rule", help="the rule file (default <dir>/factory.yaml)")
    pdsub.add_parser("summary", help="the record: verdicts, void rate, cluster t-interval, play calls' gold") \
        .add_argument("--line", action="store_true", help="one plain line for docs/STATUS.md")
    pd_.set_defaults(fn=cmd_predict)

    co = sub.add_parser("coach", help="the coach page: long goals, raid kit, profession signals, big calls only")
    co.add_argument("--out", help="write the markdown page here (default: print it)")
    co.add_argument("--as-of", dest="as_of", help="read the data as of this day (YYYY-MM-DD; default today, UTC)")
    co.set_defaults(fn=cmd_coach)
    fv = sub.add_parser("favor", help="Merchant's Favor, Durotar Supply and Undercity reputation, priced from the data")
    fv.add_argument("--out", help="write the page here instead of printing it")
    fv.add_argument("--as-of", dest="as_of", help="price as of this day (YYYY-MM-DD), default today")
    fv.add_argument("--rows", type=int, default=25, help="writs to list (default 25)")
    fv.set_defaults(fn=cmd_favor)

    qs = sub.add_parser("quests", help="his active quest log, where he is, hearthstone, guide step, talents, lockouts")
    qs.add_argument("--char", help="main (default), alt or a character's name")
    qs.add_argument("--json", action="store_true", help="the cleaned readings as JSON")
    qs.set_defaults(fn=cmd_quests)

    lg = sub.add_parser("legacy", help="Legacy points, the challenges and the Explorer sweep, from the addon sync")
    lg.add_argument("--char", help="the character's name (default: the highest-level synced character)")
    lg.add_argument("--out", help="write the page here instead of printing it")
    lg.set_defaults(fn=cmd_legacy)

    rp = sub.add_parser("replay", help="replay the Discord callouts over past weeks and score each in hindsight")
    rp.add_argument("--from", dest="start", help="first hour, UTC (YYYY-MM-DD[THH:MM]; default 14 days before --to)")
    rp.add_argument("--to", dest="end", help="last hour, UTC (default now)")
    rp.add_argument("--out", help="write the markdown report here (default: print it)")
    rp.add_argument("--quiet", action="store_true", help="no progress lines")
    rp.add_argument("--with", dest="with_rules", help="candidate rules to add, comma-separated (dip, sell_window)")
    rp.add_argument("--only", action="store_true", help="the --with rules alone, without the shipped ones")
    rp.set_defaults(fn=cmd_replay)

    pf = sub.add_parser("profession", help="the cheapest path to level a profession, priced from the latest data")
    pf.add_argument("name", help="a file in config/professions/ (enchanting, tailoring)")
    pf.add_argument("--from", dest="start", type=int, help="start skill (default: his synced skill, else 1)")
    pf.add_argument("--to", dest="target", type=int, help="target skill (default: the profession's cap)")
    pf.add_argument("--level", type=int, help="character level (default: synced)")
    pf.add_argument("--house", type=int, help="auction house id (default: the primary)")
    pf.add_argument("--faction", choices=["horde", "alliance"], help="default: synced, else horde")
    pf.add_argument("--sources", help="recipe sources to use (default trainer,vendor,auction; add favor, drop, quest, reputation)")
    pf.add_argument("--max-visits", dest="max_visits", type=int, default=3, help="visits to try per far trainer")
    pf.add_argument("--trip-gold", dest="trip_gold", type=float, default=1.0,
                    help="take an extra trainer trip only when it saves this much gold (default 1)")
    pf.add_argument("--char", help="main, alt or a character's name (default: the one with the profession, else main)")
    pf.add_argument("--detour", action="append", default=[], help="a vendor stop to include (e.g. Desolace)")
    pf.add_argument("--disenchant", action="store_true",
                    help="he is an enchanter: count a craft at what it disenchants into when that beats a merchant")
    pf.add_argument("--out", help="write the markdown plan here (default: print it)")
    pf.add_argument("--json", help="also write the plan as JSON here")
    pf.set_defaults(fn=cmd_profession)

    gw = sub.add_parser("gear-watch", help="the gear players look for (config/gear_watch.csv) on the primary house now, "
                                           "each random suffix apart, against its usual price")
    gw.add_argument("--slot", help="Head, Neck, Shoulder, Back, Chest, Wrist, Hands, Waist, Legs, Feet, Finger, Trinket, "
                                   "Weapon, Ranged")
    gw.add_argument("--name", help="text the name contains, suffix included")
    gw.add_argument("--min-level", type=int, default=0)
    gw.add_argument("--max-level", type=int, default=60)
    gw.add_argument("--cheap", action="store_true", help="only pieces at 70%% or less of their usual price")
    gw.add_argument("--top", type=int, default=40)
    gw.add_argument("--house", type=int, help="default: the primary house")
    gw.set_defaults(fn=cmd_gear_watch)
    ck = sub.add_parser("clock", help="the market clock: buy, sell or neutral hours by kind of good, and how they "
                                       "held in the left-out weeks")
    ck.add_argument("--rebuild", action="store_true", help="rebuild from the hourly rows instead of reading the stored one")
    ck.set_defaults(fn=cmd_clock)
    sub.add_parser("training", help="what class training costs to 60, from the trainer's window the addon read") \
        .set_defaults(fn=cmd_training)
    bs = sub.add_parser("bis", help="best gear for any class, spec and level 1-60 from every source (library/gear): "
                                     "a whole loadout, or one slot's list")
    bs.add_argument("build", nargs="*", help="class and spec, e.g. priest holy, rogue combat, warrior fury "
                                             "(none: list the builds)")
    bs.add_argument("--level", type=int, default=60)
    bs.add_argument("--slot", help="one slot's list: Head ... Feet, Finger, Trinket, Two-hand, Main hand, Off hand, "
                                   "Held off-hand, Shield, Ranged, Relic")
    bs.add_argument("--source", help="only these kinds (commas): auction house, crafted, quest, vendor, reputation, "
                                     "dungeon, world drop, drop, raid, pvp")
    bs.add_argument("--side", default="horde", choices=["horde", "alliance", "any"])
    bs.add_argument("--top", type=int, default=10)
    bs.add_argument("--item", help="an item's facts: name text or id")
    bs.add_argument("--json", action="store_true")
    bs.set_defaults(fn=cmd_bis)
    gs = sub.add_parser("gear-search", help="gear and weapons listed on the auction house, by slot, type and level "
                                            "(every item of the newest market day or his newest scan)")
    gs.add_argument("--slot", help="head,neck,shoulder,back,chest,wrist,hands,waist,legs,feet,finger,trinket,"
                                   "one-hand,main-hand,off-hand,two-hand,ranged,shield,held (commas: any of them)")
    gs.add_argument("--type", help="cloth,leather,mail,plate,misc,dagger,sword,axe,mace,staff,polearm,fist,bow,gun,"
                                   "crossbow,thrown,wand")
    gs.add_argument("--kind", choices=["armor", "weapon"])
    gs.add_argument("--min-level", type=int, default=0, help="lowest required level")
    gs.add_argument("--max-level", type=int, default=60, help="highest required level (the character's level)")
    gs.add_argument("--quality", default="uncommon", help="this quality or better (default uncommon)")
    gs.add_argument("--name", help="text the item's name contains")
    gs.add_argument("--max-price", help="e.g. 5g or 80s")
    gs.add_argument("--sort", choices=["level", "price", "discount"], default="level")
    gs.add_argument("--top", type=int, default=40)
    gs.add_argument("--house", type=int, help="default: the primary house")
    gs.add_argument("--no-scan", action="store_true", help="daily rows only (skip his Auctionator scans)")
    gs.add_argument("--suffix", help="one row a random suffix, from his Auctionator scans: a suffix number (12), a "
                                     "measured name (owl, 'of the Whale') or 'all'")
    gs.add_argument("--json", action="store_true")
    gs.set_defaults(fn=cmd_gear_search)
    fc = sub.add_parser("forecast", help="the forecasts' own instruments")
    fcsub = fc.add_subparsers(dest="fccmd", required=True)
    fsr = fcsub.add_parser("shadow-report", help="live against the shadow model: WIS ratio, coverage, by horizon")
    fsr.add_argument("--model", choices=["legacy", "v2", "v3"], help="the shadow (default: settings forecast.shadow)")
    fsr.add_argument("--days", type=int, default=28, help="scored targets of the last this many days (default 28)")
    fsr.add_argument("--json", action="store_true")
    fsr.set_defaults(fn=cmd_forecast_shadow_report)

    t = sub.add_parser("selftest", help="end-to-end run on synthetic data (no API needed)")
    t.set_defaults(fn=cmd_selftest)

    a = ap.parse_args(argv)
    _setup_logging(a.verbose)
    return a.fn(a)


if __name__ == "__main__":
    sys.exit(main())
