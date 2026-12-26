#!/usr/bin/env bash
# The data branch's raw rows on a rolling 30 days, history included (owner, Nov 28).
#
#   squash-data.sh -C <data checkout> backup     a derived-data backup bundle, attached to the backup-YYYY-MM release
#   squash-data.sh -C <data checkout> weekly     when due: that backup, then the branch's history replaced by one
#                                                commit holding its current tree
#   squash-data.sh -C <data checkout> daily      the backup, once a day (skipped when today's bundle is on the release)
#   add -n to print what would happen and change nothing
#
# Backups kept: the last 7 days' bundles and the newest bundle of each of the last 6 months. The owner's decisions,
# the forecasts and the paper record live only on the data branch (docs/RECOVERY.md), so a lost branch must cost a
# day at most, not the week since the last squash.
#
# Why: Blizzard's API terms ask that API data be deleted after 30 days. Retention (Store.apply_retention) takes hourly
# rows older than 30 days out of the tree and archive.prune_old deletes release assets older than 30 days, but git
# history would keep every hourly row ever committed. Once a week the history goes, so a raw row lives at most
# ~37 days anywhere in the repository. Everything derived from the raw rows is in the tree and stays: daily summaries,
# forecasts and their scores, the paper record, the Arena, research findings. Backups hold only that (no hourly/), so
# they can be kept for months.
#
# Runs inside the collect job, which holds the concurrency group every data-branch writer shares, after its commits.
# Due when state/maintenance.json's "squashed" day is 7 or more days ago (no file: today is recorded, the first squash
# comes a week later). The push is --force-with-lease against the head this script read: a Mac sync commit landing
# meanwhile makes it skip, and the next run tries again. Restore: docs/RUNBOOK.md#restore-the-data-branch.
set -uo pipefail

here="$(cd "$(dirname "$0")" && pwd)"   # before any cd: the collect job calls this script by a relative path
dir=. dry=0
while getopts "C:n" o; do
  case "$o" in
    C) dir=$OPTARG ;;
    n) dry=1 ;;
    *) echo "usage: squash-data.sh -C dir [-n] backup|daily|weekly" >&2; exit 2 ;;
  esac
done
shift $((OPTIND - 1))
mode="${1:-}"
case "$mode" in backup|daily|weekly) ;; *) echo "usage: squash-data.sh -C dir [-n] backup|daily|weekly" >&2; exit 2 ;; esac
cd "$dir" || exit 2

# commit-tree needs an identity. The backup workflow's runner has none (the collect job sets one) and git will not
# guess one there, so the monthly backup workflow could not have made its commit.
if [ -z "$(git config user.email || true)" ]; then
  export GIT_AUTHOR_NAME="${GIT_AUTHOR_NAME:-wowgold-bot}" GIT_COMMITTER_NAME="${GIT_COMMITTER_NAME:-wowgold-bot}"
  export GIT_AUTHOR_EMAIL="${GIT_AUTHOR_EMAIL:-41898282+github-actions[bot]@users.noreply.github.com}"
  export GIT_COMMITTER_EMAIL="${GIT_COMMITTER_EMAIL:-41898282+github-actions[bot]@users.noreply.github.com}"
fi

day="$(date -u +%Y-%m-%d)"
month="${day:0:7}"
repo="${GITHUB_REPOSITORY:-}"
state="state/maintenance.json"

last_squash() {  # the recorded squash day, or nothing
  python3 -I -c 'import json,sys
try: print(json.load(open(sys.argv[1])).get("squashed") or "")
except Exception: print("")' "$state"
}

# Files of what is kept for good (daily rows, the ledger, the learning record, the Arena, the inbox). Their number
# only grows: a month gzipped keeps its count, and raw rows (hourly/, gear/hourly/, contrib/, sync/, static/) are not counted.
derived_files() {
  git ls-files -- daily ledger learn arena inbox gear/daily | wc -l | tr -d ' '
}

recorded_files() {  # the count at the last squash, or 0
  python3 -I -c 'import json,sys
try: print(int(json.load(open(sys.argv[1])).get("derived_files") or 0))
except Exception: print(0)' "$state"
}

record_squash() {  # writes today's day and the derived-file count into state/maintenance.json, keeping other keys
  python3 -I -c 'import json,os,sys
p, d, n = sys.argv[1], sys.argv[2], int(sys.argv[3])
os.makedirs(os.path.dirname(p) or ".", exist_ok=True)
try: m = json.load(open(p))
except Exception: m = {}
m["squashed"] = d
m["derived_files"] = n
m["why"] = "raw rows on a rolling 30 days, history included (docs/DATA.md, Retention)"
json.dump(m, open(p, "w"), indent=1, sort_keys=True); open(p, "a").write("\n")' "$state" "$day" "$(derived_files)"
}

days_since() {  # $1 = YYYY-MM-DD
  python3 -I -c 'import sys
from datetime import date
print((date.fromisoformat(sys.argv[2]) - date.fromisoformat(sys.argv[1])).days)' "$1" "$day"
}

backup() {  # a bundle of one parentless commit: the tree without hourly/ (derived data only)
  local idx tree commit file
  idx="$(mktemp)"
  GIT_INDEX_FILE="$idx" git read-tree HEAD || { rm -f "$idx"; return 1; }
  GIT_INDEX_FILE="$idx" git rm -r -q --cached --ignore-unmatch hourly gear/hourly >/dev/null
  tree="$(GIT_INDEX_FILE="$idx" git write-tree)"; rm -f "$idx"
  [ -n "$tree" ] || return 1
  commit="$(git commit-tree "$tree" -m "data branch backup $day: derived data (no hourly rows)")" || return 1
  file="$PWD/../derived-$day.bundle"
  git update-ref refs/heads/backup-derived "$commit"
  git bundle create -q "$file" backup-derived && git bundle verify -q "$file" >/dev/null 2>&1
  local ok=$?
  git update-ref -d refs/heads/backup-derived
  [ "$ok" = 0 ] || { echo "::error::backup bundle failed"; return 1; }
  echo "backup: $(du -h "$file" | cut -f1) derived-$day.bundle (tree $tree)"
  if [ "$dry" = 1 ] || [ -z "$repo" ]; then return 0; fi
  if ! gh release view "backup-$month" --repo "$repo" >/dev/null 2>&1; then
    gh release create "backup-$month" --repo "$repo" --prerelease --title "Data branch backup $month" \
      --notes "Derived data only (no hourly rows): git clone -b backup-derived derived-YYYY-MM-DD.bundle restored (docs/RUNBOOK.md)." \
      >/dev/null || return 1
  fi
  gh release upload "backup-$month" "$file" --repo "$repo" --clobber || return 1
  # a tree that lost much of what is kept for good (the squash's tripwire below) keeps every older bundle: pruning
  # then would replace the last good copies with damaged ones within a week
  if shrunk; then
    echo "::warning::backup: $(derived_files) derived files now, $(recorded_files) at the last squash: older bundles kept (docs/RECOVERY.md)"
    return 0
  fi
  prune_backups
  return 0
}

shrunk() {  # a tenth fewer derived files than at the last squash
  local had now_n
  had="$(recorded_files)"; now_n="$(derived_files)"
  [ "$had" -gt 0 ] && [ $((now_n * 10)) -lt $((had * 9)) ]
}

prune_backups() {  # the last 7 days' bundles, and the newest bundle of each of the last 6 months
  local keep_from t names newest n
  keep_from="$(python3 -I -c 'import sys
from datetime import date, timedelta
print((date.fromisoformat(sys.argv[1]) - timedelta(days=6)).isoformat())' "$day")"   # today and the 6 days before it: 7 days
  gh release list --repo "$repo" --limit 100 --json tagName --jq '.[].tagName' \
    | grep '^backup-' | sort | head -n -6 | while read -r t; do
      gh release delete "$t" --repo "$repo" --yes --cleanup-tag || true
    done
  for t in $(gh release list --repo "$repo" --limit 100 --json tagName --jq '.[].tagName' | grep '^backup-'); do
    names="$(gh release view "$t" --repo "$repo" --json assets --jq '.assets[].name' | grep '^derived-.*\.bundle$' | sort)"
    newest="$(printf '%s\n' "$names" | tail -n 1)"
    for n in $names; do
      [ "$n" = "$newest" ] && continue
      [[ "${n:8:10}" < "$keep_from" ]] || continue
      gh release delete-asset "$t" "$n" --repo "$repo" --yes >/dev/null 2>&1 && echo "backup: pruned $n"
    done
  done
  return 0
}

if [ "$mode" = backup ]; then backup; exit $?; fi
if [ "$mode" = daily ]; then
  if [ -n "$repo" ] && gh release view "backup-$month" --repo "$repo" --json assets --jq '.assets[].name' 2>/dev/null \
      | grep -qx "derived-$day.bundle"; then
    echo "backup: today's bundle is already on backup-$month"; exit 0
  fi
  backup; exit $?
fi

last="$(last_squash)"
if [ -z "$last" ]; then
  echo "squash: first run, recording $day (the first squash is due in 7 days)"
  [ "$dry" = 1 ] && exit 0
  record_squash
  bash "$here/commit-push.sh" -C . -b data -m "data: squash schedule starts $day" -p "$state"
  exit $?
fi
since="$(days_since "$last")"
if [ "$since" -lt 7 ]; then echo "squash: not due (last $last, $since days ago)"; exit 0; fi

# A tripwire. A squash deletes the history that holds every earlier version of the tree, so a tree that lost much of
# what is kept for good (a bug that emptied daily/, the branch pushed over by mistake) must not be squashed: a tenth
# fewer derived files than at the last squash stops it, and history and backups stay as they are until someone looks
# (docs/RECOVERY.md).
if shrunk; then
  echo "::error::squash refused: $(derived_files) derived files now, $(recorded_files) at the last squash (docs/RECOVERY.md)"
  exit 3
fi

head="$(git rev-parse HEAD)"
remote="$(git ls-remote origin refs/heads/data | cut -f1)"
if [ "$remote" != "$head" ]; then echo "squash: skipped, the branch moved (the next run tries again)"; exit 0; fi
if ! backup; then echo "::warning::squash skipped: the backup failed"; exit 0; fi
if [ "$dry" = 1 ]; then echo "squash: would replace $(git rev-list --count HEAD 2>/dev/null || echo '?') commit(s) with one"; exit 0; fi

record_squash
git add -- "$state"
tree="$(git write-tree)"
new="$(git commit-tree "$tree" -m "data: history squashed $day (raw rows on a rolling 30 days, docs/DATA.md)")"
if git push -q --force-with-lease="refs/heads/data:$head" origin "$new:refs/heads/data"; then
  git update-ref refs/heads/data "$new" && git reset -q
  [ "$(git ls-remote origin refs/heads/data | cut -f1)" = "$new" ] || { echo "::error::squash push not visible"; exit 1; }
  echo "squash: data branch is now $(git rev-parse --short "$new") (history before $day removed)"
else
  git checkout -q -- "$state" 2>/dev/null || git reset -q -- "$state"
  echo "squash: skipped, the branch moved during the push (the next run tries again)"
fi
exit 0
