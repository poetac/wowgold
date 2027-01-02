# Gear library: how it was built (Jan 2, 2027)

Owner, Jan 2: "run more analysis and research now. ensure we have BiS fully accurate for each class/spec/level so we can
use it at any point going forward without having to scrape other databases." The result is `library/gear/` (what it
holds and how to ask it: `library/gear/README.md`); the checks are in `verify-2027-01-02.md`.

## What changed from the Dec 26 rankings (PR 202)
Dec 26 ranked only what the auction house can sell, for the gear watch. This ranks every source and keeps the facts:
- **Every source**: drops (with measured chances where players recorded them), quests (level, given or choice, side),
  vendors (price by standing, Honor and Real costs), crafting (profession, skill, how the recipe is learned: trainer,
  drop, vendor or reputation, with reagents for Tailoring and Enchanting), reputation and PvP.
- **Effect pieces bound on pickup are simulated** (`fx2.py`, 188 runs of the level-built simulator). Dec 26 skipped them, so
  Heart of Wyrmthalak, Blackhand's Breadth, Eye of the Beast and their kind scored nothing; 11% more of the simulator's
  own published set pieces now land in our top 10.
- **Percent bonuses** kept apart in the item data (pseudo stats) count as ratings (`pseudo.py`).
- **Set bonuses** that are plain stats count in the loadout (`setbonus.py`, 280 of 609 bonuses).
- **Whole loadouts per side** at every level, rings and trinkets as two different pieces, PvP rank rewards left out of
  the loadout (lists only).
- **Item facts checked** against Wowhead's Forever tooltips and the live game's own tooltips (EG Link).

## Inputs
- github.com/wowsims/forever at 718355b (Jan 1, 2027) for the item data (client 1.60.1.71619, hotfixes to Dec 25); the
  simulator itself at fda2018 (Dec 25), the commit the Dec 26 stat worths were measured on.
- github.com/JIVESCORP/eg-link-output-wowf (Efficient Games, CC BY 4.0) at 047c5fb: loot, quests, vendors, trainers,
  tooltip scans, item names, every Forever build.
- wago.tools client tables of build 1.60.1.71619: Faction, ItemSparse.
- This repository's `config/professions/*.yaml` (Tailoring and Enchanting recipes, checked Dec 25-26).
- `library/gear/notes.json`: facts a session checked by hand (Torch of Light's formula).

## Rebuild (a hotfix changed items, or a new phase opens)
1. Harness: `tar xzf /mnt/project-files/gear-rankings/harness-2027-01-02.tgz -C /tmp && ln -sfn /tmp/h /home/user/lvl`
   (the Dec 26 harness plus this pass's scripts and results; simulator binaries are not in it).
2. Clones: wowsims/forever to `/home/user/ext/wowsims-head` (newest, for items) and a worktree at the simulator commit
   to `/home/user/ext/wowsims`; EG Link to `/home/user/ext/eglink`; wago CSVs (Faction, ItemSparse) to `/tmp/wago`.
3. Items: `python3 scripts/build_items.py --wowsims /home/user/ext/wowsims-head --eglink /home/user/ext/eglink --wago
   /tmp/wago --profs config/professions --notes library/gear/notes.json --out library/gear` (2 s).
4. Only if stat worths or effects must be remeasured: build the level simulators (protoc 29.3 + protoc-gen-go 1.36.12,
   `scripts/levelsim_main.go` as `cmd/levelsim/main.go`, `python3 /home/user/lvl/mkov.py 10 15 ... 60`, `go build -tags
   with_db -overlay /home/user/lvl/ov/<L>/overlay.json -o /home/user/lvl/bin/sim<L> ./cmd/levelsim`; `go build -tags
   with_db -o /home/user/ext/wowsimcli ./cmd/wowsimcli`), then `python3 py/fx2.py` (about 2 hours on 4 cores).
5. Rank: `python3 /home/user/lvl/py/rank_all.py` (20 s; copy of `scripts/rank_all.py`), then
   `python3 research/gear-library/scripts/export.py /tmp/h library/gear`.
6. Check: `verify_tooltips.py` (Wowhead, cached), `verify_live.py` (EG Link), `check_presets.py` (the simulator's sets);
   `pytest -q tests/test_bis.py`.
