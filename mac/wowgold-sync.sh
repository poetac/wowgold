#!/bin/bash
# wowgold Mac sync (runs from launchd; safe to run by hand).
#  1. uploads WowGold.lua (the addon's SavedVariables) for every WoW account to the sync repository (SYNC_REPO, the
#     private poetac/wowgold-sync once it is set up: docs/SYNC_REPO.md; until then the public repo's data branch)
#  1d. uploads WowGoldScout.lua (Goblin Scout: auction house prices seen in game, bug reports) next to it
#  1e. uploads Accountant_Classic.lua (gold by kind and minutes online; GUID lines left out) next to it
#  1b. uploads Auctionator.lua (its price history and your posts) at most every 6 hours, as a release asset
#  2. downloads the latest addon data file (prices, forecasts, targets, today's plan) into the addon folder
#  3. once a week, keeps a copy of the newest data backup bundle (derived-*.bundle) in backups/ beside this script
# Needs only macOS built-ins (bash, curl, base64, shasum, plutil, security, od, awk; git, if installed, checks the
# backup copy). The GitHub tokens live in the
# login Keychain (a bare -w asks for the token: one typed on the command line would stay in the shell history):
#   security add-generic-password -U -s wowgold-sync -a github -w       uploads (Contents: write on SYNC_REPO)
#   security add-generic-password -U -s wowgold-dispatch -a github -w   optional: starts the workflows (Actions:
#     write on REPO only). Without it the uploads token also starts them, which needs Contents: write on REPO.

set -uo pipefail

HERE="$(cd "$(dirname "$0")" && pwd)"
CONF="$HERE/config"
# shellcheck source=/dev/null  # written by install.sh
[ -f "$CONF" ] && source "$CONF"
WOW_DIR="${WOW_DIR:-/Applications/World of Warcraft/_forever_}"
REPO="${REPO:-poetac/wowgold}"            # the public repository: its workflows are started from here
SYNC_REPO="${SYNC_REPO:-$REPO}"           # where uploads go
if [ "$SYNC_REPO" = "$REPO" ]; then BRANCH="${BRANCH:-data}"; else BRANCH="${SYNC_BRANCH:-main}"; fi
DATA_URL="${DATA_URL:-https://poetac.github.io/wowgold/addon/WowGold_Data.lua}"
STATE="$HERE/state"
LOG="$HERE/sync.log"
mkdir -p "$STATE"

log() { echo "$(date -u +%Y-%m-%dT%H:%M:%SZ) $*" >> "$LOG"; }

# keep the log short
if [ -f "$LOG" ] && [ "$(wc -l < "$LOG")" -gt 2000 ]; then tail -n 500 "$LOG" > "$LOG.tmp" && mv "$LOG.tmp" "$LOG"; fi

# One run at a time. launchd never starts the agent twice, but a run by hand can meet it, and two runs would race
# on state/aliases.tsv (two aliases for one account) and upload twice. mkdir is atomic; a lock whose process is gone
# (killed, Mac shut down mid-run) is taken over.
LOCK="$STATE/lock"
if ! mkdir "$LOCK" 2>/dev/null; then
  holder="$(cat "$LOCK/pid" 2>/dev/null || true)"
  # alive and still this script: after a SIGKILL its pid can be reused by another program, which must not hold the lock
  if [ -n "$holder" ] && kill -0 "$holder" 2>/dev/null && ps -p "$holder" -o command= 2>/dev/null | grep -q wowgold-sync; then exit 0; fi
  rm -rf -- "${LOCK:?}"; mkdir "$LOCK" 2>/dev/null || exit 0
fi
echo $$ > "$LOCK/pid"
# Every temporary file of this run (the token header, request bodies, snapshots, the downloaded data file) lives in
# one private folder next to the state, removed however the run ends: an interrupted run (sleep, logout, launchd's
# SIGTERM) used to leave its files in /tmp. Same disk as the game, so installing the data file is an atomic rename.
rm -rf -- "${STATE:?}"/run.*
WORK="$(mktemp -d "$STATE/run.XXXXXX")" || { rm -rf -- "${LOCK:?}"; exit 0; }
export TMPDIR="$WORK"
trap 'rm -rf -- "${WORK:?}" "${LOCK:?}"' EXIT
trap 'exit 1' INT TERM HUP

TOKEN="$(security find-generic-password -s wowgold-sync -a github -w 2>/dev/null || true)"
# The token goes to curl in a file only this user can read, never on the command line (any process on the Mac can
# read other processes' arguments with ps).
AUTH="$WORK/auth"
( umask 077; printf 'Authorization: Bearer %s\n' "$TOKEN" > "$AUTH" )
GH_STATUS=000   # what GitHub answered online()'s check: 401 means it refuses the token
# Starting workflows: with a token of its own (Actions: write) it is a workflow_dispatch; with the uploads token it
# stays a repository_dispatch (which needs Contents: write on REPO). Written after the token check below.
DTOKEN="$(security find-generic-password -s wowgold-dispatch -a github -w 2>/dev/null || true)"
DAUTH="$WORK/dauth"

# Every request has a time limit: without one a half-up network (hotel wifi, the Mac waking) can hang a run for
# good, and launchd starts no new run while one is still going, so the sync would stop until the next login.
NET=(--connect-timeout 15 --max-time 120)

start_workflow() {  # $1 event (addon-sync, collect-tick, nixxle-tick, forecast-backtest): prints the HTTP code (204 = started)
  local wf=collect.yml
  [ "$1" = nixxle-tick ] && wf=discord.yml
  [ "$1" = forecast-backtest ] && wf=forecast-backtest.yml
  if [ -n "$DTOKEN" ]; then
    # (source "mac" titles the run "... from the Mac": the health check tells the Mac's ticks from the others)
    curl -sS "${NET[@]}" -o /dev/null -w '%{http_code}' -X POST -H @"$DAUTH" -H "Accept: application/vnd.github+json" \
      -H "Content-Type: application/json" --data '{"ref":"main","inputs":{"source":"mac"}}' \
      "https://api.github.com/repos/$REPO/actions/workflows/$wf/dispatches"
  else
    curl -sS "${NET[@]}" -o /dev/null -w '%{http_code}' -X POST -H @"$DAUTH" -H "Accept: application/vnd.github+json" \
      -H "Content-Type: application/json" --data "{\"event_type\":\"$1\"}" "https://api.github.com/repos/$REPO/dispatches"
  fi
}

# The game writes a SavedVariables file at logout and /reload, and launchd starts this run as soon as the folder
# changes: the file can still be half written. snapshot copies it, waits SETTLE seconds, and returns the copy only
# if the file did not change meanwhile and ends like a whole SavedVariables file (its last line closes a top-level
# table, `}`, or is a one-line `Name = value`). A half-written file waits for the next run. A file that is stable
# but ends some other way is sent when a later run finds it unchanged (a check that delays, never one that blocks).
SETTLE="${SETTLE:-2}"
snapshot() {  # $1 file -> prints the path of a stable, complete copy (fails if the file is mid-write)
  local copy last key sum
  copy="$(mktemp)" || return 1
  cp "$1" "$copy" 2>/dev/null || return 1
  [ "$SETTLE" = 0 ] || sleep "$SETTLE"
  cmp -s "$1" "$copy" || { log "$(basename "$1") is being written; next run"; return 1; }
  key="$(printf '%s' "$1" | shasum -a 1 | cut -c1-12)"
  last="$(LC_ALL=C awk 'NF { l = $0 } END { print l }' "$copy" | tr -d '\r')"
  case "$last" in
    "}") ;;
    *[,\{]) last="" ;;
    [A-Za-z_]*" = "*) ;;
    *) last="" ;;
  esac
  if [ -z "$last" ]; then
    sum="$(shasum -a 1 "$copy" | cut -d' ' -f1)"
    if [ "$(cat "$STATE/odd.$key" 2>/dev/null)" != "$sum" ]; then
      echo "$sum" > "$STATE/odd.$key"
      log "$(basename "$1") looks cut short; next run"
      return 1
    fi
  fi
  forget "odd.$key"
  printf '%s' "$copy"
}

# Offline (asleep on wake, no wifi): one quick look instead of a dozen timed-out requests, and one log line when the
# network goes away and one when it is back, not a failure line per request every 5 minutes.
online() {
  local code
  code="$(curl -sS -o /dev/null -w '%{http_code}' --connect-timeout 10 --max-time 20 -H @"$AUTH" \
          -H "Accept: application/vnd.github+json" "https://api.github.com/rate_limit" 2>/dev/null)"
  GH_STATUS="${code:-000}"
  if [ "${code:-000}" = "000" ]; then
    [ -f "$STATE/offline" ] || log "offline; skipping until the network is back"
    touch "$STATE/offline"; return 1
  fi
  if [ -f "$STATE/offline" ]; then rm -f -- "$STATE/offline"; log "online again"; fi
  return 0
}

# Commits made by this script carry a neutral name instead of the GitHub account's (the repo is public).
IDENTITY='"committer":{"name":"Goblin Ledger sync","email":"goblin-ledger-sync@users.noreply.github.com"},"author":{"name":"Goblin Ledger sync","email":"goblin-ledger-sync@users.noreply.github.com"}'

# Each WoW account folder gets a random alias, kept only on this Mac (state/aliases.tsv): the folder's name (your
# account name) never leaves the Mac, and an alias can't be turned back into it. The first alias scheme hashed the
# name; an account still on it moves to a random alias once, and its old upload is retired on GitHub.
ALIASES="$STATE/aliases.tsv"
alias_for() {  # $1 account folder name -> prints its alias (creates one the first time)
  local a
  a="$(awk -F '\t' -v k="$1" '$1 == k { print $2; exit }' "$ALIASES" 2>/dev/null)"
  if [ -z "$a" ]; then
    a="acct-$(od -An -N4 -tx1 /dev/urandom | tr -d ' \n')"
    printf '%s\t%s\n' "$1" "$a" >> "$ALIASES"
    chmod 600 "$ALIASES"
  fi
  printf '%s' "$a"
}
legacy_alias() { printf 'acct-%s' "$(printf '%s' "$1" | shasum -a 1 | cut -c1-8)"; }
inert() {  # $1 file: true only for the generated shape (comment lines, then ONE line `WowGoldDataRaw = [==[json]==]`
  # whose closing bracket appears once, at its end), so a tampered file can't carry code into the game.
  # Lua (the game's 5.1) ends a short comment at a carriage return as well as a newline, and `--[[...]]` or `--[==[`
  # opens a long comment that code can follow on the same or a later line, so a "comment line" could hide code:
  # no CR (or NUL, which can cut awk's view of a line short) anywhere, and no comment line starting `--[`. The
  # generator (site.addon_file) writes neither.
  # shellcheck disable=SC2094  # both sides only read the file
  LC_ALL=C tr -d '\000\r' < "$1" | cmp -s - "$1" || return 1
  LC_ALL=C awk '
    /^--/ { if (substr($0, 3, 1) == "[") { bad = 1; exit } next }
    NF == 0 { next }
    { n++
      if (n > 1 || substr($0, 1, 18) != "WowGoldDataRaw = [") { bad = 1; exit }
      rest = substr($0, 19); eq = ""
      while (substr(rest, 1, 1) == "=") { eq = eq "="; rest = substr(rest, 2) }
      if (substr(rest, 1, 1) != "[" || eq == "") { bad = 1; exit }
      close_ = "]" eq "]"; body = substr(rest, 2)
      k = index(body, close_)
      if (k == 0 || k + length(close_) - 1 != length(body)) { bad = 1; exit }
    }
    END { exit (bad || n != 1) }
  ' "$1"
}
forget() {  # $1 state file name: drop one of our own state files (never anything outside $STATE)
  [ -n "$1" ] && [ -f "${STATE:?}/$1" ] && rm -f -- "${STATE:?}/${1:?}"
  return 0
}
# Seconds since the time stamped in file $1. Missing or garbled (a run cut off while writing it), or ahead of the
# clock (the clock was set back, or was wrong when it was written): a very long time ago. A throttle used to hold
# until the clock caught up with such a stamp, and a garbled one stopped the run (set -u reads a word as a name).
age() {
  local now last
  now="$(date +%s)"; last="$(cat "$1" 2>/dev/null)"
  case "$last" in ''|*[!0-9]*) echo 999999999; return 0 ;; esac
  if [ "$last" -gt "$now" ]; then echo 999999999; else echo $((now - last)); fi
}

upload() {  # $1 local file, $2 path in repo
  local f="$1" path="$2" api tmp body sha code
  api="https://api.github.com/repos/$SYNC_REPO/contents/$path"
  tmp="$(mktemp)"; body="$(mktemp)"
  curl -sS "${NET[@]}" -H @"$AUTH" -H "Accept: application/vnd.github+json" "$api?ref=$BRANCH" -o "$tmp" || true
  sha="$(plutil -extract sha raw -o - "$tmp" 2>/dev/null || true)"
  {
    printf '{"message":"sync: %s","branch":"%s",%s,"content":"' "$path" "$BRANCH" "$IDENTITY"
    base64 -i "$f" | tr -d '\n'
    printf '"'
    if [ -n "$sha" ]; then printf ',"sha":"%s"' "$sha"; fi
    printf '}'
  } > "$body"
  code="$(curl -sS "${NET[@]}" -o "$tmp" -w '%{http_code}' -X PUT -H @"$AUTH" \
          -H "Accept: application/vnd.github+json" -H "Content-Type: application/json" --data-binary @"$body" "$api")"
  rm -f "$body"
  if [ "$code" = "200" ] || [ "$code" = "201" ]; then
    rm -f "$tmp"; return 0
  fi
  log "upload $path failed: HTTP $code"
  rm -f "$tmp"; return 1
}

retire() {  # $1 path in repo: delete an upload that moved to a new alias (0 = gone or already gone)
  local path="$1" api tmp body sha code
  api="https://api.github.com/repos/$SYNC_REPO/contents/$path"
  tmp="$(mktemp)"; body="$(mktemp)"
  code="$(curl -sS "${NET[@]}" -H @"$AUTH" -H "Accept: application/vnd.github+json" -o "$tmp" -w '%{http_code}' "$api?ref=$BRANCH")"
  sha="$(plutil -extract sha raw -o - "$tmp" 2>/dev/null || true)"
  rm -f "$tmp"
  if [ "$code" = "404" ]; then rm -f "$body"; return 0; fi
  if [ -z "$sha" ]; then rm -f "$body"; return 1; fi
  printf '{"message":"sync: retire an old account alias","branch":"%s",%s,"sha":"%s"}' "$BRANCH" "$IDENTITY" "$sha" > "$body"
  code="$(curl -sS "${NET[@]}" -o /dev/null -w '%{http_code}' -X DELETE -H @"$AUTH" -H "Accept: application/vnd.github+json" \
          -H "Content-Type: application/json" --data-binary @"$body" "$api")"
  rm -f "$body"
  [ "$code" = "200" ]
}

online || exit 0

# A token GitHub refuses (deleted, or expired: a fine-grained token lasts at most a year) used to fail every upload
# and tick of every run, a dozen 401s and log lines every 5 minutes, and GitHub can lock out an address that keeps
# failing to sign in. Now: one clear line, no further GitHub calls while it is refused (the one check above per run),
# and the public data file still comes. A new token in the Keychain is taken at the next run.
if [ -n "$TOKEN" ] && [ "$GH_STATUS" = "401" ]; then
  if [ ! -f "$STATE/token-refused" ]; then
    log "GitHub refused the token (HTTP 401): it was deleted or has expired. Make a new one (docs/SETUP.md step 4) and store it with: security add-generic-password -U -s wowgold-sync -a github -w   Until then nothing is uploaded; the addon data file still comes."
    touch "$STATE/token-refused"
  fi
  TOKEN=""
elif [ -n "$TOKEN" ] && [ -f "$STATE/token-refused" ]; then
  rm -f -- "$STATE/token-refused"; log "GitHub takes the token again"
fi
( umask 077; printf 'Authorization: Bearer %s\n' "${DTOKEN:-$TOKEN}" > "$DAUTH" )

# ---- 1. upload changed SavedVariables
SYNCED=0
if [ -z "$TOKEN" ]; then
  # (once, not every 5 minutes)
  if [ ! -f "$STATE/token-refused" ] && [ ! -f "$STATE/no-token" ]; then
    log "no GitHub token in Keychain (service wowgold-sync); skipping uploads until there is one"
    touch "$STATE/no-token"
  fi
else
  forget no-token
  shopt -s nullglob
  for sv in "$WOW_DIR"/WTF/Account/*/SavedVariables/WowGold.lua; do
    acct_dir="$(basename "$(dirname "$(dirname "$sv")")")"
    alias="$(alias_for "$acct_dir")"
    old="$(legacy_alias "$acct_dir")"
    sum="$(shasum -a 1 "$sv" | cut -d' ' -f1)"
    stamp="$STATE/$alias.sha"
    if [ -f "$stamp" ] && [ "$(cat "$stamp")" = "$sum" ] && [ ! -f "$STATE/$old.sha" ]; then continue; fi
    snap="$(snapshot "$sv")" || continue
    sum="$(shasum -a 1 "$snap" | cut -d' ' -f1)"
    if upload "$snap" "sync/$alias/WowGold.lua"; then
      echo "$sum" > "$stamp"
      SYNCED=1
      log "uploaded $alias ($(wc -c < "$snap" | tr -d ' ') bytes)"
      # moved from the old hashed alias: retire its upload once the new one is in
      if [ "$old" != "$alias" ] && [ -f "$STATE/$old.sha" ]; then
        if retire "sync/$old/WowGold.lua"; then forget "$old.sha"; log "retired an old alias"; fi
      fi
    fi
  done
fi

# ---- 1d. upload Goblin Scout's sightings (its own SavedVariables: prices seen at the auction house, bug reports)
# next to WowGold.lua. Throttled to every 10 minutes: it changes with every search.
if [ -n "$TOKEN" ]; then
  shopt -s nullglob
  for sc in "$WOW_DIR"/WTF/Account/*/SavedVariables/WowGoldScout.lua; do
    acct_dir="$(basename "$(dirname "$(dirname "$sc")")")"
    alias="$(alias_for "$acct_dir")"
    sum="$(shasum -a 1 "$sc" | cut -d' ' -f1)"
    stamp="$STATE/$alias.scout.sha"; when="$STATE/$alias.scout.time"
    if [ -f "$stamp" ] && [ "$(cat "$stamp")" = "$sum" ]; then continue; fi
    now="$(date +%s)"
    if [ "$(age "$when")" -lt "${SCOUT_EVERY:-600}" ]; then continue; fi
    snap="$(snapshot "$sc")" || continue
    sum="$(shasum -a 1 "$snap" | cut -d' ' -f1)"
    if upload "$snap" "sync/$alias/WowGoldScout.lua"; then
      echo "$sum" > "$stamp"; echo "$now" > "$when"
      SYNCED=1
      log "uploaded Goblin Scout for $alias ($(wc -c < "$snap" | tr -d ' ') bytes)"
    fi
  done
fi

# ---- 1e. upload Accountant Classic's ledger (every gold change by kind: quests, loot, merchant, repairs, flights,
# training, the auction house; and minutes online by hour) next to WowGold.lua, so gold an hour by activity
# (src/wowgold/rates.py) updates from every session. At most every 10 minutes. Its character GUID lines are left out.
if [ -n "$TOKEN" ]; then
  shopt -s nullglob
  for ac in "$WOW_DIR"/WTF/Account/*/SavedVariables/Accountant_Classic.lua; do
    acct_dir="$(basename "$(dirname "$(dirname "$ac")")")"
    alias="$(alias_for "$acct_dir")"
    sum="$(shasum -a 1 "$ac" | cut -d' ' -f1)"
    stamp="$STATE/$alias.accountant.sha"; when="$STATE/$alias.accountant.time"
    if [ -f "$stamp" ] && [ "$(cat "$stamp")" = "$sum" ]; then continue; fi
    now="$(date +%s)"
    if [ "$(age "$when")" -lt "${ACCOUNTANT_EVERY:-600}" ]; then continue; fi
    snap="$(snapshot "$ac")" || continue
    sum="$(shasum -a 1 "$snap" | cut -d' ' -f1)"
    clean="$(mktemp)" || continue
    grep -v '\["guid"\] = ' "$snap" > "$clean" || true
    if upload "$clean" "sync/$alias/Accountant_Classic.lua"; then
      echo "$sum" > "$stamp"; echo "$now" > "$when"
      SYNCED=1
      log "uploaded Accountant Classic for $alias ($(wc -c < "$clean" | tr -d ' ') bytes)"
    fi
    rm -f -- "$clean"
  done
fi

# ---- 1a. ask GitHub to re-run the pipeline on the new upload (a push to the data branch doesn't start one).
# At most once every 10 minutes: a /reload burst writes the file several times.
if [ "$SYNCED" = 1 ]; then
  now="$(date +%s)"
  if [ "$(age "$STATE/dispatch.time")" -ge 600 ]; then
    code="$(start_workflow addon-sync)"
    if [ "$code" = "204" ]; then echo "$now" > "$STATE/dispatch.time"; log "asked GitHub to analyze the sync"
    else log "dispatch failed: HTTP $code"; fi
  fi
fi

# ---- 1c. heartbeat. GitHub's own schedule barely fires for new repositories, so while this Mac is awake it
# starts the collector about every 15 minutes, Nixxle (the Discord bot) about every 5, and the forecast backtest once a day.
tick() {  # tick <event_type> <min seconds between> <state file>
  now="$(date +%s)"
  [ "$(age "$STATE/$3")" -ge "$2" ] || return 0
  code="$(start_workflow "$1")"
  if [ "$code" = "204" ]; then
    echo "$now" > "$STATE/$3"
    if [ -f "$STATE/dispatch-refused" ]; then forget dispatch-refused; log "GitHub takes the dispatch token again"; fi
  elif [ "$code" = "401" ] && [ -n "$DTOKEN" ]; then
    # a refused dispatch token: said once (not twice every 5 minutes), and no more ticks this run
    if [ ! -f "$STATE/dispatch-refused" ]; then
      log "GitHub refused the dispatch token (HTTP 401): make a new one (docs/SYNC_REPO.md step 3) and store it with: security add-generic-password -U -s wowgold-dispatch -a github -w"
      touch "$STATE/dispatch-refused"
    fi
    return 1
  else log "$1 failed: HTTP $code"; fi
}
# (without a token every tick would be refused: a 401 logged twice every 5 minutes)
if [ "${HEARTBEAT:-1}" = 1 ] && [ -n "${DTOKEN:-$TOKEN}" ]; then
  tick collect-tick 840 collect-tick.time && tick nixxle-tick 270 nixxle-tick.time
  tick forecast-backtest 86400 forecast-backtest.time   # weekly in effect: the workflow skips itself within 7 days of a report
fi

# ---- 1b. upload Auctionator's database. It is ~4 MB and changes with every scan, so it replaces an asset on the
# "sync-auctionator" release instead of adding commits to the data branch. Auctionator prunes prices older than
# 21 days, so the collect workflow imports each upload into backfill/auctionator/ on the data branch.
AUC_TAG="sync-auctionator"
AUC_EVERY="${AUC_EVERY:-21600}"
GH=(-sS "${NET[@]}" -H @"$AUTH" -H "Accept: application/vnd.github+json")

release_id() {  # prints the release id (creates the release once); leaves its JSON in $STATE/release.json
  local code
  code="$(curl "${GH[@]}" -o "$STATE/release.json" -w '%{http_code}' "https://api.github.com/repos/$SYNC_REPO/releases/tags/$AUC_TAG")"
  if [ "$code" = "404" ]; then
    curl "${GH[@]}" -o "$STATE/release.json" -X POST -H "Content-Type: application/json" \
      --data '{"tag_name":"'"$AUC_TAG"'","target_commitish":"'"$BRANCH"'","name":"Auctionator sync","prerelease":true,"body":"The latest Auctionator.lua for each WoW account, replaced by the Mac sync and imported by the collect workflow."}' \
      "https://api.github.com/repos/$SYNC_REPO/releases" > /dev/null
  fi
  plutil -extract id raw -o - "$STATE/release.json" 2>/dev/null
}

asset_id() {  # $1 asset name
  local i=0 name
  while name="$(plutil -extract "assets.$i.name" raw -o - "$STATE/release.json" 2>/dev/null)"; do
    if [ "$name" = "$1" ]; then plutil -extract "assets.$i.id" raw -o - "$STATE/release.json"; return 0; fi
    i=$((i + 1))
  done
  return 1
}

# Replaces the account's asset without a gap: the new file goes up under a staging name first (one the collect
# workflow's 'Auctionator-*.lua' doesn't fetch), and only once it is there is the old asset deleted and the new one
# renamed into its place. Deleting first, as this used to, left no file at all when the upload then failed (a slow
# uplink, the Mac sleeping), and collect went without Auctionator's history until the next upload.
upload_asset() {  # $1 local file, $2 asset name
  local rid aid nid code tmp stage="incoming-$2"
  rid="$(release_id)"
  if [ -z "$rid" ]; then log "auctionator: could not find or create release $AUC_TAG"; return 1; fi
  # a staging copy left by a run that stopped halfway: GitHub refuses a second asset of the same name
  if nid="$(asset_id "$stage")"; then
    curl "${GH[@]}" -o /dev/null -X DELETE "https://api.github.com/repos/$SYNC_REPO/releases/assets/$nid" || true
  fi
  tmp="$(mktemp)"
  # (~4 MB over a slow uplink can take minutes: a longer ceiling than the other calls; curl keeps the last one)
  code="$(curl "${GH[@]}" --max-time 600 -o "$tmp" -w '%{http_code}' -X POST -H "Content-Type: application/octet-stream" \
          --data-binary @"$1" "https://uploads.github.com/repos/$SYNC_REPO/releases/$rid/assets?name=$stage")"
  nid="$(plutil -extract id raw -o - "$tmp" 2>/dev/null || true)"
  rm -f "$tmp"
  if [ "$code" != "201" ] || [ -z "$nid" ]; then
    log "auctionator upload failed: HTTP $code (the last upload stays in place)"; return 1
  fi
  if aid="$(asset_id "$2")"; then
    code="$(curl "${GH[@]}" -o /dev/null -w '%{http_code}' -X DELETE "https://api.github.com/repos/$SYNC_REPO/releases/assets/$aid")"
    if [ "$code" != "204" ] && [ "$code" != "404" ]; then
      log "auctionator: could not replace the old upload (HTTP $code); it stays in place, the next run tries again"
      return 1
    fi
  fi
  code="$(curl "${GH[@]}" -o /dev/null -w '%{http_code}' -X PATCH -H "Content-Type: application/json" \
          --data '{"name":"'"$2"'"}' "https://api.github.com/repos/$SYNC_REPO/releases/assets/$nid")"
  if [ "$code" != "200" ]; then log "auctionator: could not rename the new upload (HTTP $code); the next run tries again"; return 1; fi
  return 0
}

if [ -n "$TOKEN" ]; then
  shopt -s nullglob
  for av in "$WOW_DIR"/WTF/Account/*/SavedVariables/Auctionator.lua; do
    acct_dir="$(basename "$(dirname "$(dirname "$av")")")"
    alias="$(alias_for "$acct_dir")"
    old="$(legacy_alias "$acct_dir")"
    sum="$(shasum -a 1 "$av" | cut -d' ' -f1)"
    stamp="$STATE/$alias.auctionator.sha"
    when="$STATE/$alias.auctionator.time"
    moved=0
    if [ "$old" != "$alias" ] && [ -f "$STATE/$old.auctionator.sha" ]; then moved=1; fi
    if [ "$moved" = 0 ] && [ -f "$stamp" ] && [ "$(cat "$stamp")" = "$sum" ]; then continue; fi
    now="$(date +%s)"
    if [ "$moved" = 0 ] && [ "$(age "$when")" -lt "$AUC_EVERY" ]; then continue; fi
    snap="$(snapshot "$av")" || continue
    sum="$(shasum -a 1 "$snap" | cut -d' ' -f1)"
    if upload_asset "$snap" "Auctionator-$alias.lua"; then
      echo "$sum" > "$stamp"; echo "$now" > "$when"
      log "uploaded Auctionator for $alias ($(wc -c < "$snap" | tr -d ' ') bytes)"
      if [ "$moved" = 1 ]; then
        if aid="$(asset_id "Auctionator-$old.lua")"; then
          curl "${GH[@]}" -o /dev/null -X DELETE "https://api.github.com/repos/$SYNC_REPO/releases/assets/$aid" || true
        fi
        forget "$old.auctionator.sha"; forget "$old.auctionator.time"
      fi
    fi
  done
fi

# ---- 2. download the addon data file
ADDON_DIR="$WOW_DIR/Interface/AddOns/WowGold"
if [ -d "$ADDON_DIR" ]; then
  tmp="$(mktemp)"
  # (a plain GET, safe to repeat: two retries over a passing GitHub Pages hiccup)
  if curl -sSf --connect-timeout 15 --max-time 60 --retry 2 --retry-delay 5 -o "$tmp" "$DATA_URL" && head -c 200 "$tmp" | grep -qE "WowGoldData|Generated by wowgold" \
     && inert "$tmp"; then
    if ! cmp -s "$tmp" "$ADDON_DIR/WowGold_Data.lua"; then
      mv "$tmp" "$ADDON_DIR/WowGold_Data.lua"
      log "updated addon data ($(wc -c < "$ADDON_DIR/WowGold_Data.lua" | tr -d ' ') bytes)"
    else
      rm -f "$tmp"
    fi
  else
    rm -f "$tmp"
  fi
fi

# ---- 3. a copy of the newest data backup on this Mac, at most once a week (docs/RECOVERY.md "The Mac's copy").
# Every other copy of the derived data (the data branch, its backup bundles) lives on GitHub; this one survives
# losing it. The repository is public, so the release listing and the download need no token. The bundle comes into
# the run's private folder, is checked (its size as GitHub reports it, a git bundle's header, and `git bundle verify`
# where git is installed), and only then renamed into BACKUP_DIR, which keeps the newest BACKUP_KEEP. A failure is
# logged and tried again an hour later; it never holds up the rest of the sync (it runs last).
BACKUP_DIR="${BACKUP_DIR:-$HERE/backups}"
BACKUP_EVERY="${BACKUP_EVERY:-604800}"
BACKUP_KEEP="${BACKUP_KEEP:-4}"
have_git() {  # on a Mac without the command line tools /usr/bin/git only offers to install them (a dialog): not used
  command -v git >/dev/null 2>&1 || return 1
  [ "$(uname -s)" != Darwin ] || xcode-select -p >/dev/null 2>&1
}
backup_copy() {
  local rel="$WORK/releases.json" i=0 j tag name newest="" url="" size="" u z code got f head
  code="$(curl -sS "${NET[@]}" -o "$rel" -w '%{http_code}' -H "Accept: application/vnd.github+json" \
          "https://api.github.com/repos/$REPO/releases?per_page=100")"
  if [ "$code" != 200 ]; then log "backup copy: could not list the releases (HTTP $code); trying again later"; return 1; fi
  while tag="$(plutil -extract "$i.tag_name" raw -o - "$rel" 2>/dev/null)"; do
    case "$tag" in
      backup-*)
        j=0
        while name="$(plutil -extract "$i.assets.$j.name" raw -o - "$rel" 2>/dev/null)"; do
          case "$name" in
            derived-[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9].bundle)
              if [ -z "$newest" ] || [[ "$name" > "$newest" ]]; then
                u="$(plutil -extract "$i.assets.$j.browser_download_url" raw -o - "$rel" 2>/dev/null)"
                z="$(plutil -extract "$i.assets.$j.size" raw -o - "$rel" 2>/dev/null)"
                # only a download from this repository's releases, of a size GitHub states
                case "$u" in "https://github.com/$REPO/releases/download/$tag/$name") ;; *) u="" ;; esac
                case "$z" in ''|*[!0-9]*) z="" ;; esac
                if [ -n "$u" ] && [ -n "$z" ] && [ "$z" -gt 0 ]; then newest="$name"; url="$u"; size="$z"; fi
              fi ;;
          esac
          j=$((j + 1))
        done ;;
    esac
    i=$((i + 1))
  done
  if [ -z "$newest" ]; then log "backup copy: no backup bundle on the releases yet; trying again later"; return 1; fi
  f="$BACKUP_DIR/$newest"
  if [ -f "$f" ] && [ "$(wc -c < "$f" | tr -d ' ')" = "$size" ]; then return 0; fi   # the newest is already here
  mkdir -p "$BACKUP_DIR" || { log "backup copy: cannot create $BACKUP_DIR"; return 1; }
  # (a few MB now, half a gigabyte in a year: a longer ceiling than the other calls; curl keeps the last one)
  if ! curl -sSfL "${NET[@]}" --max-time 900 -o "$WORK/$newest" "$url"; then
    log "backup copy: the download of $newest failed; trying again later"; return 1
  fi
  got="$(wc -c < "$WORK/$newest" | tr -d ' ')"
  if [ "$got" != "$size" ]; then log "backup copy: $newest came with $got bytes, GitHub says $size; not kept"; return 1; fi
  head="$(head -c 16 "$WORK/$newest" | tr -d '\000')"
  case "$head" in "# v2 git bundle"*|"# v3 git bundle"*) ;; *) log "backup copy: $newest is not a git bundle; not kept"; return 1 ;; esac
  # (`git bundle verify` reads only the header; fetching the bundle into a scratch repository checks every object)
  if have_git; then
    if ! { git init -q --bare "$WORK/verify.git" >/dev/null 2>&1 \
           && git -C "$WORK/verify.git" bundle verify -q "$WORK/$newest" >/dev/null 2>&1 \
           && git -C "$WORK/verify.git" -c transfer.fsckObjects=true fetch -q "$WORK/$newest" '+refs/*:refs/*' >/dev/null 2>&1; }; then
      log "backup copy: git refused $newest (bundle verify and fetch); not kept"; return 1
    fi
    rm -rf -- "${WORK:?}/verify.git"
  fi
  # into the folder under a hidden name first, then renamed: a folder on another disk (BACKUP_DIR) never shows a
  # half-copied bundle under its real name
  rm -f -- "$BACKUP_DIR"/.incoming-*
  if ! { mv "$WORK/$newest" "$BACKUP_DIR/.incoming-$newest" && mv "$BACKUP_DIR/.incoming-$newest" "$f"; }; then
    rm -f -- "$BACKUP_DIR/.incoming-$newest"; log "backup copy: could not move $newest into $BACKUP_DIR"; return 1
  fi
  # the newest BACKUP_KEEP stay (a glob sorts by name, which is by date here)
  local have=() b k
  for b in "$BACKUP_DIR"/derived-[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9].bundle; do [ -f "$b" ] && have+=("$b"); done
  k=$((${#have[@]} - BACKUP_KEEP)); i=0
  while [ "$i" -lt "$k" ]; do rm -f -- "${have[$i]}"; i=$((i + 1)); done
  log "backup copy: saved $newest ($size bytes) in $BACKUP_DIR (the newest $BACKUP_KEEP kept)"
  return 0
}
if [ "${BACKUP_COPY:-1}" = 1 ] && [ "$(age "$STATE/backup.time")" -ge "$BACKUP_EVERY" ] \
   && [ "$(age "$STATE/backup.try")" -ge "${BACKUP_RETRY:-3600}" ]; then
  if backup_copy; then date +%s > "$STATE/backup.time"; forget backup.try; else date +%s > "$STATE/backup.try"; fi
fi
exit 0
