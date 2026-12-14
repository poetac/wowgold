"""Write the Hardcore launch cards from the templates, once the opening day is known.

    python research/predictions/hardcore/instantiate.py --launch 2027-01-26T23:00Z
    python research/predictions/hardcore/instantiate.py --day 2027-01-26 --dry-run

L is the market day (10:00 UTC start) that holds the opening: `--launch` takes the moment (the Hardcore watch's
`state/hardcore.json: first_seen`, or Blizzard's announced time) and finds its market day; `--day` gives L itself.
Each TEMPLATE-*.yaml has {L+n} / {L-n}, {TODAY} and {YYYY-MM} filled (stated = today, UTC) and is written as
research/predictions/<id>.yaml, then checked with the grader's own validation (wowgold.predictions.validate).
A card file that exists is never overwritten (a card is written once); a card whose freeze deadline has passed is
not written (it could not be frozen). `--with-blackwater` adds the neutral house 118 to the Hardcore cards.
Then, per card: `wowgold predict check <card>`, and `wowgold predict freeze <card>` inside its freeze window
(printed below), through a PR as research/predictions/README.md says.
"""

from __future__ import annotations

import argparse
import re
import sys
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

import yaml

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
TOKEN = re.compile(r"\{L([+-]\d+)?\}")


def market_day(moment: datetime) -> date:
    """The market day (10:00 UTC start) that holds a moment."""
    return (moment.astimezone(timezone.utc) - timedelta(hours=10)).date()


def fill(text: str, launch_day: date, today: date) -> str:
    text = TOKEN.sub(lambda m: (launch_day + timedelta(days=int(m.group(1) or 0))).isoformat(), text)
    return text.replace("{TODAY}", today.isoformat()).replace("{YYYY-MM}", today.strftime("%Y-%m"))


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--launch", help="the opening moment, UTC (2027-01-26T23:00Z)")
    g.add_argument("--day", help="L, the market day of the opening (YYYY-MM-DD)")
    ap.add_argument("--today", help="stated date (default: today, UTC)")
    ap.add_argument("--out", default=str(REPO / "research" / "predictions"), help="where the cards go")
    ap.add_argument("--only", nargs="*", help="template slugs to fill (default: all), e.g. hc-starter normal-hc-pull")
    ap.add_argument("--with-blackwater", action="store_true", help="add house 118 to the Hardcore cards")
    ap.add_argument("--dry-run", action="store_true", help="validate and print, write nothing")
    a = ap.parse_args(argv)
    sys.path.insert(0, str(REPO / "src"))
    from wowgold.predictions import _when, day_start, validate

    if a.launch:
        t = datetime.fromisoformat(a.launch.replace("Z", "+00:00"))
        L = market_day(t if t.tzinfo else t.replace(tzinfo=timezone.utc))
    else:
        L = date.fromisoformat(a.day)
    now = datetime.now(timezone.utc)
    today = date.fromisoformat(a.today) if a.today else now.date()
    out = Path(a.out)
    print(f"L = market day {L} (starts {day_start(L.isoformat()).isoformat()}); stated {today}")
    bad = 0
    for tpl in sorted(HERE.glob("TEMPLATE-*.yaml")):
        slug = tpl.stem.removeprefix("TEMPLATE-")
        if a.only and slug not in a.only:
            continue
        text = fill(tpl.read_text(encoding="utf-8"), L, today)
        card = yaml.safe_load(text)
        if a.with_blackwater and 118 not in card["target"]["houses"] and 114 not in card["target"]["houses"]:
            text = text.replace("houses: [115, 112]", "houses: [115, 112, 118]")
            card = yaml.safe_load(text)
        problems = validate(card)
        dest = out / f"{card['id']}.yaml"
        t = card["target"]
        opens = day_start((date.fromisoformat(str(t["base_window"][1])) + timedelta(days=1)).isoformat())
        deadline = _when(card["freeze_deadline"])
        line = (f"{card['id']}: houses {t['houses']}, base {t['base_window'][0]}..{t['base_window'][1]}, target "
                f"{t['target_window'][0]}..{t['target_window'][1]}; freeze from {opens:%Y-%m-%d %H:%M} to "
                f"{deadline:%Y-%m-%d %H:%M} UTC; score on {card['score_on']}")
        if problems:
            bad += 1
            print(f"PROBLEM {line}\n  " + "\n  ".join(problems))
            continue
        if deadline <= now and not a.dry_run:
            print(f"SKIPPED (freeze deadline passed) {line}")
            continue
        if dest.exists():
            print(f"SKIPPED ({dest.name} exists; a card is written once) {line}")
            continue
        if not a.dry_run:
            dest.write_text(text, encoding="utf-8")
        print(("would write " if a.dry_run else "wrote ") + line)
    return 1 if bad else 0


if __name__ == "__main__":
    raise SystemExit(main())
