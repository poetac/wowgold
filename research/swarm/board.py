#!/usr/bin/env python3
"""The swarm's board: every frozen model's line on the open houses, on the locked exam, and on each later day.

  enroll   --family F --model FILE [--tries N]   freeze a model: copy it to models/, record its hash, run it on
                                                 the open houses and, once, on the locked exam
  forward  --archives DIR                        score every enrolled model on full market days after its freeze
                                                 (all seven houses; it learns nothing from them)
  render                                         write BOARD.md from board.json

The exam is run once per file hash. A model's learned weights are re-derived from the first day's open-house
archives each time (--dev), which works while those raw rows exist (30 days); a model worth keeping past that gets
its weights written into its file.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import sys
import warnings
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import harness as H  # noqa: E402

# Models, their reports and the board are the edge: they live in the private lab repository (owner, Nov 29, 2026),
# a clone of which SWARM_HOME points at. The scorer and the rules stay here, in public.
HOME = Path(os.environ.get("SWARM_HOME", HERE))
BOARD, MODELS = HOME / "board.json", HOME / "models"
KEEP = ("rows", "hours", "ic", "ic_t", "ic_resid", "ic_binned", "ic_binned_t", "top_net", "any_row_net", "top_hard", "any_hard",
        "bottom_fell", "any_fell", "by_house", "known")


def _load() -> dict:
    return json.loads(BOARD.read_text()) if BOARD.exists() else {"models": {}, "known": {}}


def _save(b: dict) -> None:
    BOARD.write_text(json.dumps(b, indent=1, sort_keys=True) + "\n")


def _slim(res: dict) -> dict:
    return {h: {k: v[k] for k in KEEP if k in v} for h, v in res["horizons"].items()}


def enroll(a) -> None:
    src = Path(a.model)
    sha = hashlib.sha256(src.read_bytes()).hexdigest()
    model = H.load_model(str(src))
    name = getattr(model, "NAME", src.stem)
    b = _load()
    if b["models"].get(name, {}).get("sha256") == sha and not a.force:
        raise SystemExit(f"{name} is on the board with this hash: the exam is not run twice")
    static = H.load_static(a.data)
    dev_df = H.load(a.dev)
    dev = sorted(int(h) for h in dev_df["house"].unique())
    both = H.load(a.dev, a.vault)
    vault = sorted(set(int(h) for h in both["house"].unique()) - set(dev))
    MODELS.mkdir(exist_ok=True)
    dst = MODELS / f"{name}.py"
    shutil.copyfile(src, dst)
    b["models"][name] = {"family": a.family, "file": f"models/{dst.name}", "sha256": sha, "frozen": a.day,
                         "school": a.school, "tries": a.tries, "dev_houses": dev, "exam_houses": vault,
                         "red_team": a.red_team, "note": a.note,
                         "dev": _slim(H.evaluate(model, dev_df, static, "dev", dev, [])),
                         "exam": _slim(H.evaluate(model, both, static, "exam", dev, vault)), "forward": {}}
    if not b["known"]:
        for k, m in H.KNOWN.items():
            b["known"][k] = {"dev": _slim(H.evaluate(m, dev_df, static, "dev", dev, [])),
                             "exam": _slim(H.evaluate(m, both, static, "exam", dev, vault)), "forward": {}}
    _save(b)
    print(json.dumps({name: {k: b["models"][name][k] for k in ("sha256", "dev", "exam")}}, indent=1))


def forward(a) -> None:
    import pandas as pd

    b = _load()
    static = H.load_static(a.data)
    learned = H.load(a.dev)
    dev = sorted(int(h) for h in learned["house"].unique())
    df = H.load(a.archives)
    df["day"] = ((df["t"] - 10) // 24).map(lambda d: (H.EPOCH + pd.Timedelta(days=int(d))).strftime("%Y-%m-%d"))
    full = df.groupby("day")["t"].nunique()
    entries = [(n, m, H.load_model(str(HOME / m["file"]))) for n, m in b["models"].items()]
    entries += [(k, b["known"][k], H.KNOWN[k]) for k in b["known"]]
    for day in sorted(d for d, n in full.items() if n >= 22):
        block = df[df["day"] == day].drop(columns="day")
        houses = sorted(int(h) for h in block["house"].unique())
        for name, rec, model in entries:
            if day <= rec.get("frozen", "2026-11-28") or day in rec["forward"]:
                continue
            hs = [h for h in getattr(model, "HORIZONS", H.ALL_HORIZONS) if h in H.ALL_HORIZONS]
            rec["forward"][day] = {str(h): {k: v for k, v in H.metrics(H.run(model, block, static, dev, houses, h, learned=learned)).items()
                                            if k in KEEP} for h in hs}
            print(day, name, {h: v.get("ic") for h, v in rec["forward"][day].items()})
    _save(b)


def _cell(m: dict | None) -> str:
    if not m or m.get("ic") is None:
        return "n/a"
    beyond = "" if m.get("ic_binned") is None else f" ({m['ic_binned']:+.2f} beyond known)"
    buy, sell = m.get("top_hard") or {}, m.get("bottom_fell") or {}
    b = f"; buy {buy['won']:.0%}" if buy.get("rows") else ""
    c = f"; sell {sell['share']:.0%}" if sell.get("rows") else ""
    return f"{m['ic']:+.2f}{beyond}{b}{c}"


def render(_a=None) -> None:
    b = _load()
    lines = ["# The swarm's board", "",
             "Every model here is **unproven**: one day to learn on, two locked houses as the exam, then one line per",
             "later day. Each cell reads: how well the score ranked the moves (0 is nothing), what is left of that inside",
             "fifths of the three known effects, **buy**: how often its top tenth beat the cut for a player (a snapshot",
             "late, sold at the lowest listing, on goods with depth and sales), and **sell**: how often the lowest",
             "listing of its bottom tenth fell 5% or more. For any row at six hours: buy about 20%, sell about 36%.", ""]
    hs = sorted({h for m in b["models"].values() for h in m["dev"]} | {h for k in b["known"].values() for h in k["dev"]}, key=int)
    for h in hs:
        lines += [f"## {h} hour{'s' if h != '1' else ''}", "",
                  "| model | family | tries | red team, before the exam | open houses (one left out) | locked exam (114, 124) | house 114 alone | later days |",
                  "|---|---|---|---|---|---|---|---|"]
        rows = [(n, m) for n, m in sorted(b["models"].items()) if h in m["dev"]]
        rows += [(f"known: {k}", m) for k, m in sorted(b["known"].items()) if h in m["dev"]]
        for name, m in rows:
            ex = m["exam"].get(h) or {}
            home = (ex.get("by_house") or {}).get("114")
            fw = [d[h] for d in m.get("forward", {}).values() if h in d and d[h].get("ic") is not None]
            later = "none yet" if not fw else f"{len(fw)} day{'s' if len(fw) > 1 else ''}: ic {sum(x['ic'] for x in fw) / len(fw):+.3f}"
            verdict = (m.get("red_team") or "") + (f": {m['note']}" if m.get("note") else "")
            lines.append(f"| {name} | {m.get('family', '')} | {m.get('tries') or ''} | {verdict} | {_cell(m['dev'].get(h))} | {_cell(ex)} | "
                         f"{'n/a' if home is None else f'{home:+.3f}'} | {later} |")
        lines.append("")
    (HOME / "BOARD.md").write_text("\n".join(lines))
    print(f"BOARD.md: {len(b['models'])} models")


def main() -> None:
    ap = argparse.ArgumentParser(description="The swarm's board")
    ap.add_argument("cmd", choices=["enroll", "forward", "render"])
    ap.add_argument("--family")
    ap.add_argument("--model")
    ap.add_argument("--tries", type=int)
    ap.add_argument("--school", default="native")
    ap.add_argument("--red-team", dest="red_team", default="", help="the red team's verdict, written down before the exam is run")
    ap.add_argument("--note", default="", help="the red team's strongest reason, in a few words")
    ap.add_argument("--day", default="2026-11-28", help="the last market day the model was built on")
    ap.add_argument("--dev", default="/tmp/swarm/dev/arch")
    ap.add_argument("--vault", default="/tmp/swarm/vault/arch")
    ap.add_argument("--archives", help="directory with later days of all seven houses")
    ap.add_argument("--data", default="/tmp/ds")
    ap.add_argument("--force", action="store_true")
    a = ap.parse_args()
    warnings.simplefilter("ignore")
    {"enroll": enroll, "forward": forward, "render": render}[a.cmd](a)


if __name__ == "__main__":
    main()
