#!/bin/bash
# Goblin Scout uploader for a friend's Mac (docs/FRIENDS.md).
#
#   bash scout-upload.sh install   once: installs the Goblin Scout addon, asks for your upload link, and runs this
#                                  every 10 minutes in the background (a launchd agent)
#   bash scout-upload.sh           send now (what the agent runs)
#   bash scout-upload.sh uninstall stops the background runs (the addon stays; remove it in the AddOns folder)
#
# It sends one file, WowGoldScout.lua: the prices you saw at the auction house and any /scout bug reports. Nothing
# else leaves your Mac (no account name, no characters, no bags). It goes to a Discord webhook the owner made for
# you: that link only lets you post into one Discord channel, and the owner can switch it off at any time. Keep it
# to yourself all the same. No GitHub account or token is involved.
set -uo pipefail

HERE="$(cd "$(dirname "$0")" && pwd)"
HOME_DIR="$HOME/Library/Application Support/GoblinScout"
CONF="$HOME_DIR/config"
STATE="$HOME_DIR/state"
LOG="$HOME_DIR/upload.log"
LABEL="com.goblinscout.upload"
PLIST="$HOME/Library/LaunchAgents/$LABEL.plist"
mkdir -p "$STATE"
# shellcheck source=/dev/null  # written by install below
[ -f "$CONF" ] && source "$CONF"
if [ -z "${WOW_DIR:-}" ] && [ -d "$HOME/Applications/World of Warcraft/_forever_" ]; then
  WOW_DIR="$HOME/Applications/World of Warcraft/_forever_"
fi
WOW_DIR="${WOW_DIR:-/Applications/World of Warcraft/_forever_}"
EVERY="${EVERY:-600}"

log() { echo "$(date -u +%Y-%m-%dT%H:%M:%SZ) $*" >> "$LOG"; }
if [ -f "$LOG" ] && [ "$(wc -l < "$LOG")" -gt 1000 ]; then tail -n 300 "$LOG" > "$LOG.tmp" && mv "$LOG.tmp" "$LOG"; fi

case "${1:-}" in
  install)
    if [ ! -d "$WOW_DIR" ]; then
      # Dragging the folder into Terminal types it with backslashes before spaces and a space at the end
      # ("/Applications/World\ of\ Warcraft/_forever_ "): read without -r undoes both; quotes are dropped too.
      echo "Where is your World of Warcraft _forever_ folder? (drag it into this window, then press Enter)"
      # shellcheck disable=SC2162  # the backslashes are the point
      read WOW_DIR
      WOW_DIR="${WOW_DIR#[\"\']}"; WOW_DIR="${WOW_DIR%[\"\']}"; WOW_DIR="${WOW_DIR%/}"
    fi
    [ -d "$WOW_DIR/Interface" ] || { echo "No Interface folder in $WOW_DIR: is that the _forever_ folder?" >&2; exit 1; }
    SRC="$HERE/../../addon/WowGoldScout"
    [ -f "$SRC/Scout.lua" ] || { echo "Run this from the unzipped wowgold folder (addon/WowGoldScout is missing)." >&2; exit 1; }
    mkdir -p "$WOW_DIR/Interface/AddOns/WowGoldScout"
    cp "$SRC"/* "$WOW_DIR/Interface/AddOns/WowGoldScout/"
    echo "Goblin Scout installed in $WOW_DIR/Interface/AddOns/WowGoldScout"
    echo "Paste the upload link the owner sent you (it starts with https://discord.com/api/webhooks/):"
    read -r -s URL; echo
    case "$URL" in https://discord.com/api/webhooks/*|https://discordapp.com/api/webhooks/*) ;;
      *) echo "That doesn't look like a Discord webhook link." >&2; exit 1 ;; esac
    umask 077
    printf 'WOW_DIR=%q\nWEBHOOK_URL=%q\n' "$WOW_DIR" "$URL" > "$CONF"
    chmod 600 "$CONF"
    cp "$0" "$HOME_DIR/scout-upload.sh"; chmod +x "$HOME_DIR/scout-upload.sh"
    mkdir -p "$HOME/Library/LaunchAgents"
    cat > "$PLIST" <<PL
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0"><dict>
  <key>Label</key><string>$LABEL</string>
  <key>ProgramArguments</key><array><string>/bin/bash</string><string>$HOME_DIR/scout-upload.sh</string></array>
  <key>StartInterval</key><integer>$EVERY</integer>
  <key>RunAtLoad</key><true/>
</dict></plist>
PL
    launchctl bootout "gui/$(id -u)" "$PLIST" 2>/dev/null || true
    # bootout returns before the old agent is gone; bootstrap right after fails with an I/O error: try again
    loaded=0
    for _ in 1 2 3 4 5; do
      if launchctl bootstrap "gui/$(id -u)" "$PLIST" 2>/dev/null; then loaded=1; break; fi
      sleep 2
    done
    [ "$loaded" = 1 ] || { echo "Couldn't start the background job. Log out and in again (it starts at login)." >&2; exit 1; }
    echo "Done. Log in, visit the auction house, and the next /reload or logout saves what you saw; it is sent within"
    echo "10 minutes. Check: tail \"$LOG\". In game: /scout shows what it holds."
    exit 0 ;;
  uninstall)
    launchctl bootout "gui/$(id -u)" "$PLIST" 2>/dev/null || true
    rm -f "$PLIST"
    echo "Stopped. Delete \"$HOME_DIR\" to forget the upload link."
    exit 0 ;;
esac

[ -n "${WEBHOOK_URL:-}" ] || { log "no upload link: run 'bash scout-upload.sh install'"; exit 0; }

# A link Discord no longer knows (the owner deleted the webhook, or it was copied wrong) answers 404 or 401 to every
# upload for good: say so once, plainly, and then try only once a day instead of every 10 minutes. A new link (run
# install again) is tried at once.
URLKEY="$(printf '%s' "$WEBHOOK_URL" | shasum -a 1 | cut -c1-12)"
REFUSED="$STATE/refused.$URLKEY"
if [ -f "$REFUSED" ]; then
  since="$(cat "$REFUSED" 2>/dev/null)"; now="$(date +%s)"
  case "$since" in ''|*[!0-9]*) since=0 ;; esac
  # (a stamp ahead of the clock, after the clock was set back, doesn't hold longer than a day)
  if [ "$since" -le "$now" ] && [ $((now - since)) -lt "${RECHECK:-86400}" ]; then exit 0; fi
fi

# One run at a time (a run by hand can meet the background one: the same file would be posted twice). mkdir is
# atomic; a lock left by a run that died is taken over.
LOCK="$STATE/lock"
if ! mkdir "$LOCK" 2>/dev/null; then
  holder="$(cat "$LOCK/pid" 2>/dev/null || true)"
  # alive and still this script: after a SIGKILL its pid can be reused by another program, which must not hold the lock
  if [ -n "$holder" ] && kill -0 "$holder" 2>/dev/null && ps -p "$holder" -o command= 2>/dev/null | grep -q scout-upload; then exit 0; fi
  rm -rf -- "${LOCK:?}"; mkdir "$LOCK" 2>/dev/null || exit 0
fi
echo $$ > "$LOCK/pid"
# The link goes to curl in a file only you can read, never on the command line (other programs can see those). It
# and the copies below live in one private folder, removed however the run ends (and by the next run after a crash).
rm -rf -- "${STATE:?}"/run.*
WORK="$(mktemp -d "$STATE/run.XXXXXX")" || { rm -rf -- "${LOCK:?}"; exit 0; }
trap 'rm -rf -- "${WORK:?}" "${LOCK:?}"' EXIT
trap 'exit 1' INT TERM HUP
CFG="$WORK/curl.cfg"
( umask 077; printf 'url = "%s?wait=true"\n' "$WEBHOOK_URL" > "$CFG" )

# The game writes the file at logout and /reload; a run that starts meanwhile would send half of it. Send a copy,
# and only if the file didn't change for SETTLE seconds and its last line closes the table (`}`) or is a one-line
# `Name = value`. A copy that stays odd across two runs is sent anyway (this delays, it never blocks).
SETTLE="${SETTLE:-2}"
snapshot() {  # $1 file, $2 key -> prints the path of a stable, complete copy
  local copy="$WORK/$2.lua" last sum
  cp "$1" "$copy" 2>/dev/null || return 1
  [ "$SETTLE" = 0 ] || sleep "$SETTLE"
  cmp -s "$1" "$copy" || { log "the game is still writing the file; next run"; return 1; }
  last="$(LC_ALL=C awk 'NF { l = $0 } END { print l }' "$copy" | tr -d '\r')"
  case "$last" in
    "}") ;;
    *[,\{]) last="" ;;
    [A-Za-z_]*" = "*) ;;
    *) last="" ;;
  esac
  if [ -z "$last" ]; then
    sum="$(shasum -a 1 "$copy" | cut -d' ' -f1)"
    if [ "$(cat "$STATE/$2.odd" 2>/dev/null)" != "$sum" ]; then
      echo "$sum" > "$STATE/$2.odd"; log "the file looks cut short; next run"; return 1
    fi
  fi
  rm -f -- "$STATE/$2.odd"
  printf '%s' "$copy"
}

shopt -s nullglob
for f in "$WOW_DIR"/WTF/Account/*/SavedVariables/WowGoldScout.lua; do
  key="$(printf '%s' "$f" | shasum -a 1 | cut -c1-12)"        # per account, without its name
  sum="$(shasum -a 1 "$f" | cut -d' ' -f1)"
  [ -f "$STATE/$key.sha" ] && [ "$(cat "$STATE/$key.sha")" = "$sum" ] && continue
  snap="$(snapshot "$f" "$key")" || continue
  sum="$(shasum -a 1 "$snap" | cut -d' ' -f1)"
  size="$(wc -c < "$snap" | tr -d ' ')"
  if [ "$size" -gt 9000000 ]; then log "file too large for Discord ($size bytes); /scout off and on, or ask the owner"; continue; fi
  # (a 10-minute agent: a request that hangs must end before the next run is due)
  code="$(curl -sS -K "$CFG" -o /dev/null -w '%{http_code}' --connect-timeout 15 --max-time 120 \
          -F "files[0]=@$snap;filename=WowGoldScout.lua;type=text/plain")"
  if [ "$code" = "200" ] || [ "$code" = "204" ]; then
    echo "$sum" > "$STATE/$key.sha"; log "sent ($size bytes)"
    rm -f -- "$STATE"/refused.*
  elif [ "$code" = "401" ] || [ "$code" = "404" ]; then
    date +%s > "$REFUSED"
    log "upload failed: HTTP $code. Discord doesn't know this upload link any more: the owner switched it off, or it was copied wrong. Ask the owner for a new link and run 'bash scout-upload.sh install' again. Until then this tries once a day."
    break
  else
    log "upload failed: HTTP $code"
  fi
done
exit 0
