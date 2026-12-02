#!/bin/bash
# wowgold Mac sync (runs from launchd; safe to run by hand).
#  1. uploads WowGold.lua (the addon's SavedVariables) for every WoW account to the sync repository (SYNC_REPO, the
#     private poetac/wowgold-sync once it is set up: docs/SYNC_REPO.md; until then the public repo's data branch)
#  1d. uploads WowGoldScout.lua (Goblin Scout: auction house prices seen in game, bug reports) next to it
#  1b. uploads Auctionator.lua (its price history and your posts) at most every 6 hours, as a release asset
#  2. downloads the latest addon data file (prices, forecasts, targets, today's plan) into the addon folder
# Needs only macOS built-ins (bash, curl, base64, shasum, plutil, security, od, awk). The GitHub tokens live in the
# login Keychain (a bare -w asks for the token: one typed on the command line would stay in the shell history):
#   security add-generic-password -U -s wowgold-sync -a github -w       uploads (Contents: write on SYNC_REPO)
#   security add-generic-password -U -s wowgold-dispatch -a github -w   optional: starts the workflows (Actions:
#     write on REPO only). Without it the uploads token also starts them, which needs Contents: write on REPO.

set -uo pipefail

HERE="$(cd "$(dirname "$0")" && pwd)"
CONF="$HERE/config"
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

TOKEN="$(security find-generic-password -s wowgold-sync -a github -w 2>/dev/null || true)"
# The token goes to curl in a file only this user can read, never on the command line (any process on the Mac can
# read other processes' arguments with ps).
AUTH="$(mktemp)"; chmod 600 "$AUTH"
printf 'Authorization: Bearer %s\n' "$TOKEN" > "$AUTH"
# Starting workflows: with a token of its own (Actions: write) it is a workflow_dispatch; with the uploads token it
# stays a repository_dispatch (which needs Contents: write on REPO).
DTOKEN="$(security find-generic-password -s wowgold-dispatch -a github -w 2>/dev/null || true)"
DAUTH="$(mktemp)"; chmod 600 "$DAUTH"
trap 'rm -f -- "${AUTH:?}" "${DAUTH:?}"' EXIT
printf 'Authorization: Bearer %s\n' "${DTOKEN:-$TOKEN}" > "$DAUTH"
start_workflow() {  # $1 event (addon-sync, collect-tick, nixxle-tick, forecast-backtest): prints the HTTP code (204 = started)
  local wf=collect.yml
  [ "$1" = nixxle-tick ] && wf=discord.yml
  [ "$1" = forecast-backtest ] && wf=forecast-backtest.yml
  if [ -n "$DTOKEN" ]; then
    curl -sS -o /dev/null -w '%{http_code}' -X POST -H @"$DAUTH" -H "Accept: application/vnd.github+json" \
      -H "Content-Type: application/json" --data '{"ref":"main"}' \
      "https://api.github.com/repos/$REPO/actions/workflows/$wf/dispatches"
  else
    curl -sS -o /dev/null -w '%{http_code}' -X POST -H @"$DAUTH" -H "Accept: application/vnd.github+json" \
      -H "Content-Type: application/json" --data "{\"event_type\":\"$1\"}" "https://api.github.com/repos/$REPO/dispatches"
  fi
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

upload() {  # $1 local file, $2 path in repo
  local f="$1" path="$2" api tmp body sha code
  api="https://api.github.com/repos/$SYNC_REPO/contents/$path"
  tmp="$(mktemp)"; body="$(mktemp)"
  curl -sS -H @"$AUTH" -H "Accept: application/vnd.github+json" "$api?ref=$BRANCH" -o "$tmp" || true
  sha="$(plutil -extract sha raw -o - "$tmp" 2>/dev/null || true)"
  {
    printf '{"message":"sync: %s","branch":"%s",%s,"content":"' "$path" "$BRANCH" "$IDENTITY"
    base64 -i "$f" | tr -d '\n'
    printf '"'
    if [ -n "$sha" ]; then printf ',"sha":"%s"' "$sha"; fi
    printf '}'
  } > "$body"
  code="$(curl -sS -o "$tmp" -w '%{http_code}' -X PUT -H @"$AUTH" \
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
  code="$(curl -sS -H @"$AUTH" -H "Accept: application/vnd.github+json" -o "$tmp" -w '%{http_code}' "$api?ref=$BRANCH")"
  sha="$(plutil -extract sha raw -o - "$tmp" 2>/dev/null || true)"
  rm -f "$tmp"
  if [ "$code" = "404" ]; then rm -f "$body"; return 0; fi
  if [ -z "$sha" ]; then rm -f "$body"; return 1; fi
  printf '{"message":"sync: retire an old account alias","branch":"%s",%s,"sha":"%s"}' "$BRANCH" "$IDENTITY" "$sha" > "$body"
  code="$(curl -sS -o /dev/null -w '%{http_code}' -X DELETE -H @"$AUTH" -H "Accept: application/vnd.github+json" \
          -H "Content-Type: application/json" --data-binary @"$body" "$api")"
  rm -f "$body"
  [ "$code" = "200" ]
}

# ---- 1. upload changed SavedVariables
SYNCED=0
if [ -z "$TOKEN" ]; then
  log "no GitHub token in Keychain (service wowgold-sync); skipping upload"
else
  shopt -s nullglob
  for sv in "$WOW_DIR"/WTF/Account/*/SavedVariables/WowGold.lua; do
    acct_dir="$(basename "$(dirname "$(dirname "$sv")")")"
    alias="$(alias_for "$acct_dir")"
    old="$(legacy_alias "$acct_dir")"
    sum="$(shasum -a 1 "$sv" | cut -d' ' -f1)"
    stamp="$STATE/$alias.sha"
    if [ -f "$stamp" ] && [ "$(cat "$stamp")" = "$sum" ] && [ ! -f "$STATE/$old.sha" ]; then continue; fi
    if upload "$sv" "sync/$alias/WowGold.lua"; then
      echo "$sum" > "$stamp"
      SYNCED=1
      log "uploaded $alias ($(wc -c < "$sv" | tr -d ' ') bytes)"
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
    now="$(date +%s)"; last="$(cat "$when" 2>/dev/null || echo 0)"
    if [ $((now - last)) -lt "${SCOUT_EVERY:-600}" ]; then continue; fi
    if upload "$sc" "sync/$alias/WowGoldScout.lua"; then
      echo "$sum" > "$stamp"; echo "$now" > "$when"
      SYNCED=1
      log "uploaded Goblin Scout for $alias ($(wc -c < "$sc" | tr -d ' ') bytes)"
    fi
  done
fi

# ---- 1a. ask GitHub to re-run the pipeline on the new upload (a push to the data branch doesn't start one).
# At most once every 10 minutes: a /reload burst writes the file several times.
if [ "$SYNCED" = 1 ]; then
  now="$(date +%s)"; last="$(cat "$STATE/dispatch.time" 2>/dev/null || echo 0)"
  if [ $((now - last)) -ge 600 ]; then
    code="$(start_workflow addon-sync)"
    if [ "$code" = "204" ]; then echo "$now" > "$STATE/dispatch.time"; log "asked GitHub to analyze the sync"
    else log "dispatch failed: HTTP $code"; fi
  fi
fi

# ---- 1c. heartbeat. GitHub's own schedule barely fires for new repositories, so while this Mac is awake it
# starts the collector about every 15 minutes, Nixxle (the Discord bot) about every 5, and the forecast backtest once a day.
tick() {  # tick <event_type> <min seconds between> <state file>
  now="$(date +%s)"; last="$(cat "$STATE/$3" 2>/dev/null || echo 0)"
  [ $((now - last)) -ge "$2" ] || return 0
  code="$(start_workflow "$1")"
  if [ "$code" = "204" ]; then echo "$now" > "$STATE/$3"; else log "$1 failed: HTTP $code"; fi
}
if [ "${HEARTBEAT:-1}" = 1 ]; then
  tick collect-tick 840 collect-tick.time
  tick nixxle-tick 270 nixxle-tick.time
  tick forecast-backtest 86400 forecast-backtest.time   # weekly in effect: the workflow skips itself within 6 days of a report
fi

# ---- 1b. upload Auctionator's database. It is ~4 MB and changes with every scan, so it replaces an asset on the
# "sync-auctionator" release instead of adding commits to the data branch. Auctionator prunes prices older than
# 21 days, so the collect workflow imports each upload into backfill/auctionator/ on the data branch.
AUC_TAG="sync-auctionator"
AUC_EVERY="${AUC_EVERY:-21600}"
GH=(-sS -H @"$AUTH" -H "Accept: application/vnd.github+json")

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

upload_asset() {  # $1 local file, $2 asset name
  local rid aid code tmp
  rid="$(release_id)"
  if [ -z "$rid" ]; then log "auctionator: could not find or create release $AUC_TAG"; return 1; fi
  if aid="$(asset_id "$2")"; then
    curl "${GH[@]}" -o /dev/null -X DELETE "https://api.github.com/repos/$SYNC_REPO/releases/assets/$aid" || true
  fi
  tmp="$(mktemp)"
  code="$(curl "${GH[@]}" -o "$tmp" -w '%{http_code}' -X POST -H "Content-Type: application/octet-stream" \
          --data-binary @"$1" "https://uploads.github.com/repos/$SYNC_REPO/releases/$rid/assets?name=$2")"
  if [ "$code" = "201" ]; then rm -f "$tmp"; return 0; fi
  log "auctionator upload failed: HTTP $code"
  rm -f "$tmp"; return 1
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
    last="$(cat "$when" 2>/dev/null || echo 0)"
    if [ "$moved" = 0 ] && [ $((now - last)) -lt "$AUC_EVERY" ]; then continue; fi
    if upload_asset "$av" "Auctionator-$alias.lua"; then
      echo "$sum" > "$stamp"; echo "$now" > "$when"
      log "uploaded Auctionator for $alias ($(wc -c < "$av" | tr -d ' ') bytes)"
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
  if curl -sSf --max-time 60 -o "$tmp" "$DATA_URL" && head -c 200 "$tmp" | grep -qE "WowGoldData|Generated by wowgold" \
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
exit 0
