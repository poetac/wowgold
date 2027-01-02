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

## Second pass, Jan 2 evening: effects and set bonuses (owner: "keep pushing forward")
The first pass left two weak spots: healer and tank effects, and set bonuses that are not stats. This pass:
- **Every effect and set bonus is sorted** (`scripts/effects.py`): plain stats, no value in a boss fight (crowd
  control on you, movement, professions, PvP spells, procs the role never triggers), one creature type, zone type,
  resistances, a formula estimate, or still open. 298 of the 609 set bonuses are plain stats (280 before: decimals and
  healing lines now parse); for a Holy priest 201 more do nothing on a boss.
- **Set bonuses simulated** for damage builds (`scripts/fx3.py`): the 88 sets the simulator implements with a bonus
  beyond stats, k pieces against the same pieces' bare stats for each bonus count, at every level step the set is
  worn: 1,466 set-and-count results over 188 level steps. Values inside the seed-to-seed noise count as 0.
- **Caster weapon procs simulated** (`scripts/fx3w.py`): 3,365 weapon runs over 99 level steps, each weapon against a
  plain weapon of the same hand carrying the stat difference (a first version against an empty hand read the hand
  itself as an effect and was thrown away); two more plain weapons per run measure the noise (0.0 in every run).
- **Healer and tank estimates** (`effects.py`): on-use and proc mana as MP5 over a 5-minute boss, direct heals as
  healing power, absorbs and self heals as HP5; Mindtap Talisman's Intellect loss counted against it.
- **Which effects the simulator implements**: `scripts/impl.json` (479 of the 1,047 effect items), read by
  `scripts/implcheck_main.go`. A damage build's effect the simulator does not implement is not taken as worth 0.
- **Flags** in `wowgold bis` and the .md files (`src/wowgold/bis.py: flags`), and checked drop rates from Wowhead
  Forever in `library/gear/notes.json` (from the gear-plans recheck thread, Jan 2).
- Result: effects left unscored fell from 8,222 to about 2,750 places in the top-10 lists; 594 of 20,599 loadout
  picks (level by level, all builds, Horde) still carry an unscored effect and say so. The simulator's published sets:
  282 pieces our #1, 507 in our top 3, 736 in our top 10 of 972 (unchanged within one piece).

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
   Then `ITERS=1000 python3 py/fx3.py` (set bonuses, about 40 minutes) and `ITERS=1000 python3 py/fx3w.py` (caster
   weapons, about 30 minutes); copy `scripts/impl.json` to `/home/user/lvl/impl.json` (or rebuild it with
   `scripts/implcheck_main.go` as `cmd/implcheck/main.go`, the library's effect item ids on stdin).
5. Rank: `python3 /home/user/lvl/py/rank_all.py` (40 s; copy of `scripts/rank_all.py`, needs `effects.py` beside it), then
   `python3 research/gear-library/scripts/export.py /tmp/h library/gear`.
6. Check: `verify_tooltips.py` (Wowhead, cached), `verify_live.py` (EG Link), `check_presets.py` (the simulator's sets);
   `pytest -q tests/test_bis.py`.
