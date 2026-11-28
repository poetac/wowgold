#!/bin/bash
# wowgold Mac sync (runs from launchd; safe to run by hand).
#  1. uploads WowGold.lua (the addon's SavedVariables) for every WoW account to the repo's data branch
#  1b. uploads Auctionator.lua (its price history and your posts) at most every 6 hours, as a release asset
#  2. downloads the latest addon data file (prices, forecasts, targets, today's plan) into the addon folder
# Needs only macOS built-ins (bash, curl, base64, shasum, plutil, security). The GitHub token lives in the
# login Keychain: security add-generic-password -U -s wowgold-sync -a github -w 'TOKEN'

set -uo pipefail

HERE="$(cd "$(dirname "$0")" && pwd)"
CONF="$HERE/config"
[ -f "$CONF" ] && source "$CONF"
WOW_DIR="${WOW_DIR:-/Applications/World of Warcraft/_forever_}"
REPO="${REPO:-poetac/wowgold}"
BRANCH="${BRANCH:-data}"
DATA_URL="${DATA_URL:-https://poetac.github.io/wowgold/addon/WowGold_Data.lua}"
STATE="$HERE/state"
LOG="$HERE/sync.log"
mkdir -p "$STATE"

log() { echo "$(date -u +%Y-%m-%dT%H:%M:%SZ) $*" >> "$LOG"; }

# keep the log short
if [ -f "$LOG" ] && [ "$(wc -l < "$LOG")" -gt 2000 ]; then tail -n 500 "$LOG" > "$LOG.tmp" && mv "$LOG.tmp" "$LOG"; fi

TOKEN="$(security find-generic-password -s wowgold-sync -a github -w 2>/dev/null || true)"

upload() {  # $1 local file, $2 path in repo
  local f="$1" path="$2" api tmp body sha code
  api="https://api.github.com/repos/$REPO/contents/$path"
  tmp="$(mktemp)"; body="$(mktemp)"
  curl -sS -H "Authorization: Bearer $TOKEN" -H "Accept: application/vnd.github+json" "$api?ref=$BRANCH" -o "$tmp" || true
  sha="$(plutil -extract sha raw -o - "$tmp" 2>/dev/null || true)"
  {
    printf '{"message":"sync: %s","branch":"%s","content":"' "$path" "$BRANCH"
    base64 -i "$f" | tr -d '\n'
    printf '"'
    if [ -n "$sha" ]; then printf ',"sha":"%s"' "$sha"; fi
    printf '}'
  } > "$body"
  code="$(curl -sS -o "$tmp" -w '%{http_code}' -X PUT -H "Authorization: Bearer $TOKEN" \
          -H "Accept: application/vnd.github+json" -H "Content-Type: application/json" --data-binary @"$body" "$api")"
  rm -f "$body"
  if [ "$code" = "200" ] || [ "$code" = "201" ]; then
    rm -f "$tmp"; return 0
  fi
  log "upload $path failed: HTTP $code $(head -c 300 "$tmp")"
  rm -f "$tmp"; return 1
}

# ---- 1. upload changed SavedVariables
SYNCED=0
if [ -z "$TOKEN" ]; then
  log "no GitHub token in Keychain (service wowgold-sync); skipping upload"
else
  shopt -s nullglob
  for sv in "$WOW_DIR"/WTF/Account/*/SavedVariables/WowGold.lua; do
    acct_dir="$(basename "$(dirname "$(dirname "$sv")")")"
    alias="acct-$(printf '%s' "$acct_dir" | shasum -a 1 | cut -c1-8)"
    sum="$(shasum -a 1 "$sv" | cut -d' ' -f1)"
    stamp="$STATE/$alias.sha"
    if [ -f "$stamp" ] && [ "$(cat "$stamp")" = "$sum" ]; then continue; fi
    if upload "$sv" "sync/$alias/WowGold.lua"; then
      echo "$sum" > "$stamp"
      SYNCED=1
      log "uploaded $alias ($(wc -c < "$sv" | tr -d ' ') bytes)"
    fi
  done
fi

# ---- 1a. ask GitHub to re-run the pipeline on the new upload (a push to the data branch doesn't start one).
# At most once every 10 minutes: a /reload burst writes the file several times.
if [ "$SYNCED" = 1 ]; then
  now="$(date +%s)"; last="$(cat "$STATE/dispatch.time" 2>/dev/null || echo 0)"
  if [ $((now - last)) -ge 600 ]; then
    code="$(curl -sS -o /dev/null -w '%{http_code}' -X POST -H "Authorization: Bearer $TOKEN" \
            -H "Accept: application/vnd.github+json" -H "Content-Type: application/json" \
            --data '{"event_type":"addon-sync"}' "https://api.github.com/repos/$REPO/dispatches")"
    if [ "$code" = "204" ]; then echo "$now" > "$STATE/dispatch.time"; log "asked GitHub to analyze the sync"
    else log "dispatch failed: HTTP $code"; fi
  fi
fi

# ---- 1c. heartbeat. GitHub's own schedule barely fires for new repositories, so while this Mac is awake it
# starts the collector about every 15 minutes and Nixxle (the Discord bot) about every 5.
tick() {  # tick <event_type> <min seconds between> <state file>
  now="$(date +%s)"; last="$(cat "$STATE/$3" 2>/dev/null || echo 0)"
  [ $((now - last)) -ge "$2" ] || return 0
  code="$(curl -sS -o /dev/null -w '%{http_code}' -X POST -H "Authorization: Bearer $TOKEN" \
          -H "Accept: application/vnd.github+json" -H "Content-Type: application/json" \
          --data "{\"event_type\":\"$1\"}" "https://api.github.com/repos/$REPO/dispatches")"
  if [ "$code" = "204" ]; then echo "$now" > "$STATE/$3"; else log "$1 failed: HTTP $code"; fi
}
if [ "${HEARTBEAT:-1}" = 1 ]; then
  tick collect-tick 840 collect-tick.time
  tick nixxle-tick 270 nixxle-tick.time
fi

# ---- 1b. upload Auctionator's database. It is ~4 MB and changes with every scan, so it replaces an asset on the
# "sync-auctionator" release instead of adding commits to the data branch. Auctionator prunes prices older than
# 21 days, so the collect workflow imports each upload into backfill/auctionator/ on the data branch.
AUC_TAG="sync-auctionator"
AUC_EVERY="${AUC_EVERY:-21600}"
GH=(-sS -H "Authorization: Bearer $TOKEN" -H "Accept: application/vnd.github+json")

release_id() {  # prints the release id (creates the release once); leaves its JSON in $STATE/release.json
  local code
  code="$(curl "${GH[@]}" -o "$STATE/release.json" -w '%{http_code}' "https://api.github.com/repos/$REPO/releases/tags/$AUC_TAG")"
  if [ "$code" = "404" ]; then
    curl "${GH[@]}" -o "$STATE/release.json" -X POST -H "Content-Type: application/json" \
      --data '{"tag_name":"'"$AUC_TAG"'","target_commitish":"'"$BRANCH"'","name":"Auctionator sync","prerelease":true,"body":"The latest Auctionator.lua for each WoW account, replaced by the Mac sync and imported by the collect workflow."}' \
      "https://api.github.com/repos/$REPO/releases" > /dev/null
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
    curl "${GH[@]}" -o /dev/null -X DELETE "https://api.github.com/repos/$REPO/releases/assets/$aid" || true
  fi
  tmp="$(mktemp)"
  code="$(curl "${GH[@]}" -o "$tmp" -w '%{http_code}' -X POST -H "Content-Type: application/octet-stream" \
          --data-binary @"$1" "https://uploads.github.com/repos/$REPO/releases/$rid/assets?name=$2")"
  if [ "$code" = "201" ]; then rm -f "$tmp"; return 0; fi
  log "auctionator upload failed: HTTP $code $(head -c 300 "$tmp")"
  rm -f "$tmp"; return 1
}

if [ -n "$TOKEN" ]; then
  shopt -s nullglob
  for av in "$WOW_DIR"/WTF/Account/*/SavedVariables/Auctionator.lua; do
    acct_dir="$(basename "$(dirname "$(dirname "$av")")")"
    alias="acct-$(printf '%s' "$acct_dir" | shasum -a 1 | cut -c1-8)"
    sum="$(shasum -a 1 "$av" | cut -d' ' -f1)"
    stamp="$STATE/$alias.auctionator.sha"
    when="$STATE/$alias.auctionator.time"
    if [ -f "$stamp" ] && [ "$(cat "$stamp")" = "$sum" ]; then continue; fi
    now="$(date +%s)"
    last="$(cat "$when" 2>/dev/null || echo 0)"
    if [ $((now - last)) -lt "$AUC_EVERY" ]; then continue; fi
    if upload_asset "$av" "Auctionator-$alias.lua"; then
      echo "$sum" > "$stamp"; echo "$now" > "$when"
      log "uploaded Auctionator for $alias ($(wc -c < "$av" | tr -d ' ') bytes)"
    fi
  done
fi

# ---- 2. download the addon data file
ADDON_DIR="$WOW_DIR/Interface/AddOns/WowGold"
if [ -d "$ADDON_DIR" ]; then
  tmp="$(mktemp)"
  if curl -sSf --max-time 60 -o "$tmp" "$DATA_URL" && head -c 200 "$tmp" | grep -qE "WowGoldData|Generated by wowgold"; then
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
