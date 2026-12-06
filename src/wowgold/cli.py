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

    t = sub.add_parser("selftest", help="end-to-end run on synthetic data (no API needed)")
    t.set_defaults(fn=cmd_selftest)

    a = ap.parse_args(argv)
    _setup_logging(a.verbose)
    return a.fn(a)


if __name__ == "__main__":
    sys.exit(main())
