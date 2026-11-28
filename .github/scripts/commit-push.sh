#!/usr/bin/env bash
# Commit what changed in a checkout and push it to a branch, without ever losing a commit quietly (F03).
#
#   commit-push.sh -C <dir> -b <branch> -m <message> [-p <pathspec>]... [-i <file>]... [-r '<regenerate command>']
#
# * no change: exit 0, nothing pushed; -i names files that change every run (timestamps): if nothing else
#   changed, there's nothing to commit either (F33: no commit every 15 minutes for a new "finished" time)
# * push rejected: fetch, rebase onto the remote branch; on a conflict, abort the rebase, reset to the remote branch
#   and run the regenerate command (the change is re-made on top of the latest state), then retry
# * after a push, the remote branch must contain our commit (checked with a fresh fetch), else it counts as a failure
# * out of tries, or a conflict with no regenerate command: exit 1 with an ::error:: line (the job goes red and the
#   workflow's failure step tells Discord)
set -uo pipefail

dir=. branch= msg= regen= paths=() volatile=()
while getopts "C:b:m:p:r:i:" o; do
  case "$o" in
    C) dir=$OPTARG ;;
    b) branch=$OPTARG ;;
    m) msg=$OPTARG ;;
    p) paths+=("$OPTARG") ;;
    r) regen=$OPTARG ;;
    i) volatile+=("$OPTARG") ;;
    *) echo "usage: commit-push.sh -C dir -b branch -m message [-p path]... [-r regenerate]" >&2; exit 2 ;;
  esac
done
[ -n "$branch" ] && [ -n "$msg" ] || { echo "commit-push.sh: -b and -m are required" >&2; exit 2; }
cd "$dir" || exit 2

stage() {
  if [ ${#paths[@]} -gt 0 ]; then git add -A -- "${paths[@]}" 2>/dev/null || true; else git add -A; fi
}
commit() {
  stage
  if git diff --cached --quiet; then return 1; fi
  if [ ${#volatile[@]} -gt 0 ]; then
    local f other=0
    while IFS= read -r f; do
      local hit=0 v
      for v in "${volatile[@]}"; do [ "$f" = "$v" ] && hit=1; done
      [ "$hit" = 1 ] || other=1
    done < <(git diff --cached --name-only)
    if [ "$other" = 0 ]; then git reset -q; return 1; fi
  fi
  git commit -q -m "$msg"
}

if ! commit; then echo "nothing to commit"; exit 0; fi

for i in 1 2 3 4 5; do
  if git push -q origin "HEAD:refs/heads/$branch"; then
    if git fetch -q origin "$branch" && git merge-base --is-ancestor HEAD "origin/$branch"; then
      echo "pushed $(git rev-parse --short HEAD) to $branch"
      exit 0
    fi
    echo "::warning::the push said ok but $branch doesn't contain $(git rev-parse --short HEAD); retrying"
  fi
  git fetch -q origin "$branch" || { sleep $((i * 3)); continue; }
  if git rebase -q "origin/$branch" >/dev/null 2>&1; then
    sleep $((i * 2))
    continue
  fi
  git rebase --abort >/dev/null 2>&1 || true
  if [ -z "$regen" ]; then
    echo "::error::$branch moved and our change conflicts with it; nothing to regenerate it with, so it was NOT pushed"
    exit 1
  fi
  echo "conflict with $branch: resetting to it and regenerating the change"
  git reset -q --hard "origin/$branch"
  if ! bash -c "$regen"; then
    echo "::error::regenerating the change for $branch failed; it was NOT pushed"
    exit 1
  fi
  if ! commit; then echo "nothing left to commit after regenerating (already on $branch)"; exit 0; fi
  sleep $((i * 2))
done
echo "::error::could not push to $branch after 5 tries; the change was NOT pushed"
exit 1
