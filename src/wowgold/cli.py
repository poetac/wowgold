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
    from .pipeline import run
    ctx = run(force=a.force, collect=not a.no_collect, alerts=not a.no_alerts, site_url=a.site_url)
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
    from .pipeline import analyze, load_context
    from .research import run_update
    ctx = load_context()
    analyze(ctx)
    external = []
    if a.external:
        import yaml
        external = yaml.safe_load(Path(a.external).read_text()) or []
    path = run_update({
        "paths": ctx.paths, "settings": ctx.settings, "view": ctx.view, "hourly": ctx.hourly, "daily": ctx.daily,
        "calendar": ctx.calendar, "priors": ctx.priors, "universe": ctx.universe, "unresolved": ctx.unresolved,
        "recipes": ctx.recipes, "meta": ctx.meta, "paper_summary": ctx.paper_summary, "store": ctx.store,
        "lab": ctx.lab,
        "now": ctx.now, "data_as_of": ctx.data_ts.isoformat() if ctx.data_ts else None, "external": external,
        "news": not getattr(a, "no_news", False),
    }, trigger=a.trigger)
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
    body = Path(a.body_file).read_text() if a.body_file else sys.stdin.read()
    acc, ign = parse_issue_decisions(body)
    print(json.dumps({"accept": acc, "ignore": ign}))
    return 0


def cmd_bet_add(a) -> int:
    from .config import Paths
    from ruamel.yaml import YAML
    y = YAML()
    p = Paths().ledger / "bets.yaml"
    data = y.load(p.read_text()) if p.exists() else {"bets": []}
    data = data or {"bets": []}
    data.setdefault("bets", [])
    today = date.today().isoformat()
    bid = a.id or f"B-{today}-{a.item.lower().replace(' ', '-')[:24]}"
    entry = {"id": bid, "opened": today, "item": a.item, "kind": a.kind, "thesis": a.thesis, "qty": a.qty,
             "entry": a.entry, "target": a.target, "target_date": a.by, "status": "open", "play_money": a.play}
    data["bets"].append({k: v for k, v in entry.items() if v is not None})
    with p.open("w") as fh:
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
    rep = poll(p, Store(p.data, p.cache), site=SiteData(site_dir=a.site_dir) if a.site_dir else None, dry_run=a.dry_run)
    print(json.dumps(rep, indent=1, default=str))
    return 0  # Discord trouble is reported, never fatal: the next poll retries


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
    dp.set_defaults(fn=cmd_discord_poll)

    ib = sub.add_parser("inbox", help="owner decisions from Discord and the addon")
    ibsub = ib.add_subparsers(dest="icmd", required=True)
    ip = ibsub.add_parser("process", help="apply every pending decision")
    ip.add_argument("--no-issues", action="store_true", help="don't update research-update issues on GitHub")
    ip.set_defaults(fn=cmd_inbox_process)
    il = ibsub.add_parser("list", help="show pending decisions")
    il.set_defaults(fn=cmd_inbox_list)

    t = sub.add_parser("selftest", help="end-to-end run on synthetic data (no API needed)")
    t.set_defaults(fn=cmd_selftest)

    a = ap.parse_args(argv)
    _setup_logging(a.verbose)
    return a.fn(a)


if __name__ == "__main__":
    sys.exit(main())
