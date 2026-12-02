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
[ -f "$CONF" ] && source "$CONF"
WOW_DIR="${WOW_DIR:-/Applications/World of Warcraft/_forever_}"
EVERY="${EVERY:-600}"

log() { echo "$(date -u +%Y-%m-%dT%H:%M:%SZ) $*" >> "$LOG"; }
if [ -f "$LOG" ] && [ "$(wc -l < "$LOG")" -gt 1000 ]; then tail -n 300 "$LOG" > "$LOG.tmp" && mv "$LOG.tmp" "$LOG"; fi

case "${1:-}" in
  install)
    if [ ! -d "$WOW_DIR" ]; then
      read -r -p "Where is your World of Warcraft _forever_ folder? " WOW_DIR
    fi
    [ -d "$WOW_DIR/Interface" ] || { echo "No Interface folder in $WOW_DIR: is that the _forever_ folder?" >&2; exit 1; }
    SRC="$HERE/../../addon/WowGoldScout"
    [ -f "$SRC/Scout.lua" ] || { echo "Run this from the unzipped wowgold folder (addon/WowGoldScout is missing)." >&2; exit 1; }
    mkdir -p "$WOW_DIR/Interface/AddOns/WowGoldScout"
    cp "$SRC"/* "$WOW_DIR/Interface/AddOns/WowGoldScout/"
    echo "Goblin Scout installed in $WOW_DIR/Interface/AddOns/WowGoldScout"
    echo "Paste the upload link the owner sent you (it starts with https://discord.com/api/webhooks/):"
    read -r -s URL; echo
    # exactly a webhook link: anything else (a quote, a space, a line break) could add options to curl's config
    [[ "$URL" =~ ^https://(discord|discordapp)\.com/api/webhooks/[0-9]+/[A-Za-z0-9_-]+$ ]] \
      || { echo "That doesn't look like a Discord webhook link." >&2; exit 1; }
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
    launchctl bootstrap "gui/$(id -u)" "$PLIST"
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
# The link goes to curl in a file only you can read, never on the command line (other programs can see those).
CFG="$(mktemp)"; chmod 600 "$CFG"
trap 'rm -f -- "${CFG:?}"' EXIT
printf 'url = "%s?wait=true"\n' "$WEBHOOK_URL" > "$CFG"

shopt -s nullglob
for f in "$WOW_DIR"/WTF/Account/*/SavedVariables/WowGoldScout.lua; do
  key="$(printf '%s' "$f" | shasum -a 1 | cut -c1-12)"        # per account, without its name
  sum="$(shasum -a 1 "$f" | cut -d' ' -f1)"
  [ -f "$STATE/$key.sha" ] && [ "$(cat "$STATE/$key.sha")" = "$sum" ] && continue
  size="$(wc -c < "$f" | tr -d ' ')"
  if [ "$size" -gt 9000000 ]; then log "file too large for Discord ($size bytes); /scout off and on, or ask the owner"; continue; fi
  code="$(curl -sS -K "$CFG" -o /dev/null -w '%{http_code}' --max-time 120 \
          -F "files[0]=@$f;filename=WowGoldScout.lua;type=text/plain")"
  if [ "$code" = "200" ] || [ "$code" = "204" ]; then
    echo "$sum" > "$STATE/$key.sha"; log "sent ($size bytes)"
  else
    log "upload failed: HTTP $code"
  fi
done
exit 0
