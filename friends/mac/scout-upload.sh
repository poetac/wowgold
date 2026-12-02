#!/bin/bash
# Goblin Scout uploader for a friend's Mac (docs/FRIENDS.md).
#
#   bash scout-upload.sh install     once: installs the Goblin Scout addon, asks for your upload link, checks it, and
#                                    runs this every 10 minutes in the background (a launchd agent). Run it again any
#                                    time to update the addon; it keeps your link.
#   bash scout-upload.sh check       says what is set up and what would be sent, tests the link without posting
#                                    anything, and shows the last lines of the log
#   bash scout-upload.sh             send now (what the agent runs)
#   bash scout-upload.sh uninstall   stops the background runs (the addon stays; remove it in the AddOns folder)
#
# It sends one file, WowGoldScout.lua: the prices you saw at the auction house and any /scout bug reports. Nothing
# else leaves your Mac (no account name, no characters, no bags). It goes to a Discord webhook the owner made for
# you: that link only lets you post into one Discord channel, and the owner can switch it off at any time. Keep it
# to yourself all the same. No GitHub account or token is involved.
#
# Written for the bash that comes with macOS (3.2).
set -uo pipefail

HERE="$(cd "$(dirname "$0")" && pwd)"
HOME_DIR="${GOBLIN_SCOUT_HOME:-$HOME/Library/Application Support/GoblinScout}"
CONF="$HOME_DIR/config"
STATE="$HOME_DIR/state"
LOG="$HOME_DIR/upload.log"
LABEL="com.goblinscout.upload"
PLIST="$HOME/Library/LaunchAgents/$LABEL.plist"
MAX_BYTES=9000000            # Discord takes 10 MB a file from a webhook; Goblin Scout keeps its file near 3 MB
mkdir -p "$STATE"
WOW_DIR="${WOW_DIR:-}" WEBHOOK_URL="" WORK="" LOCK=""
# shellcheck source=/dev/null  # written by install below
[ -f "$CONF" ] && source "$CONF"
EVERY="${EVERY:-600}"

log() { echo "$(date -u +%Y-%m-%dT%H:%M:%SZ) $*" >> "$LOG"; }
say() { printf '%s\n' "$*"; }
fail() { printf '\nProblem: %s\n' "$1" >&2; [ -n "${2:-}" ] && printf 'What to do: %s\n' "$2" >&2; exit 1; }
if [ -f "$LOG" ] && [ "$(wc -l < "$LOG")" -gt 1000 ]; then tail -n 300 "$LOG" > "$LOG.tmp" && mv "$LOG.tmp" "$LOG"; fi

WEBHOOK_RE='^https://((ptb|canary)\.)?discord(app)?\.com/api/webhooks/[0-9]+/[A-Za-z0-9_-]+$'
valid_url() { [[ "$1" =~ $WEBHOOK_RE ]]; }

# A folder as a person types or drags it into Terminal: quotes, a trailing space, "\ " for spaces, a leading ~.
clean_path() {
  local p="$1"
  p="${p#"${p%%[![:space:]]*}"}"; p="${p%"${p##*[![:space:]]}"}"
  case "$p" in \"*\") p="${p#\"}"; p="${p%\"}" ;; \'*\') p="${p#\'}"; p="${p%\'}" ;; esac
  p="$(printf '%s' "$p" | sed -e 's/\\\(.\)/\1/g')"
  # shellcheck disable=SC2088  # a literal ~ typed by the person, matched as text
  case "$p" in "~") p="$HOME" ;; "~/"*) p="$HOME/${p#\~/}" ;; esac
  p="${p%/}"
  printf '%s' "$p"
}

# The game folder of Forever (_forever_) from what someone pointed at: that folder, the World of Warcraft folder
# above it, or a folder inside it. Prints the folder, or nothing.
forever_dir() {
  local p="$1"
  [ -d "$p" ] || return 0
  case "$(basename "$p")" in
    _forever_) printf '%s' "$p"; return 0 ;;
    Interface|WTF) [ "$(basename "$(dirname "$p")")" = "_forever_" ] && printf '%s' "$(dirname "$p")"; return 0 ;;
  esac
  [ -d "$p/_forever_" ] && printf '%s' "$p/_forever_"
  return 0
}

find_wow() {
  local c
  for c in "/Applications/World of Warcraft/_forever_" "$HOME/Applications/World of Warcraft/_forever_"; do
    [ -d "$c" ] && { printf '%s' "$c"; return 0; }
  done
  find /Applications "$HOME/Applications" "$HOME/Games" /Volumes -maxdepth 3 -type d -name "_forever_" 2>/dev/null | head -1
}

# Folders that macOS keeps background jobs out of unless the person allows it (Privacy & Security > Files and Folders).
protected_place() {
  case "$1" in "$HOME/Documents"*|"$HOME/Desktop"*|"$HOME/Downloads"*|"$HOME/Library/Mobile Documents"*) return 0 ;; esac
  return 1
}

curl_cfg() {   # the link goes to curl in a file only you can read, never on the command line (other programs see those)
  local cfg; cfg="$(mktemp)"; chmod 600 "$cfg"
  printf 'url = "%s"\n' "$WEBHOOK_URL" > "$cfg"
  printf '%s' "$cfg"
}

# Asks Discord about the link without posting anything: 200 when it works, 401/404 when it is switched off.
link_status() {
  local cfg code
  cfg="$(curl_cfg)"
  code="$(curl -sS -K "$cfg" -o /dev/null -w '%{http_code}' --max-time 20 2>/dev/null)"
  rm -f -- "$cfg"
  printf '%s' "${code:-000}"
}

# What the uploader last did, for the addon to show (/scout). A time, a size and one plain word; nothing else.
status_for_game() {
  local ok="$1" note="$2" bytes="${3:-0}" dir="$WOW_DIR/Interface/AddOns/WowGoldScout"
  [ -d "$dir" ] || return 0
  printf -- '-- written by the Goblin Scout uploader (friends/mac/scout-upload.sh); the game reads it at login\nGoblinScoutUpload = { t = %d, ok = %s, bytes = %d, note = "%s" }\n' \
    "$(date +%s)" "$ok" "$bytes" "$note" > "$dir/Upload.lua.tmp" && mv "$dir/Upload.lua.tmp" "$dir/Upload.lua"
}

scout_files() {
  local f
  for f in "$WOW_DIR"/WTF/Account/*/SavedVariables/WowGoldScout.lua; do [ -f "$f" ] && printf '%s\n' "$f"; done
}

describe_code() {
  case "$1" in
    200|204) echo "sent" ;;
    000) echo "offline" ;;
    401|403|404) echo "link_off" ;;
    413) echo "too_big" ;;
    429) echo "rate_limited" ;;
    *) echo "http_$1" ;;
  esac
}

explain() {
  case "$1" in
    sent) echo "sent" ;;
    offline) echo "no internet connection (or Discord didn't answer); it tries again in 10 minutes" ;;
    link_off) echo "Discord refused the upload link: it was switched off or mistyped. Ask the owner for a new one and run install again" ;;
    too_big) echo "the file is too big for Discord: tell the owner" ;;
    rate_limited) echo "Discord asked to wait; it tries again in 10 minutes" ;;
    *) echo "Discord answered $1; it tries again in 10 minutes" ;;
  esac
}

do_install() {
  say "Goblin Scout setup"
  say ""
  local found
  if [ -n "${WOW_DIR:-}" ] && [ -d "$WOW_DIR" ]; then found="$WOW_DIR"; else found="$(find_wow)"; fi
  if [ -n "$found" ]; then
    say "Found World of Warcraft: Forever in: $found"
    WOW_DIR="$found"
  else
    say "I couldn't find World of Warcraft: Forever by myself."
    say "In Finder, find the 'World of Warcraft' folder (Battle.net > Forever > the gear next to Play > Show in Finder),"
    say "drag it into this window and press Enter:"
    local typed; read -r typed || true
    typed="$(clean_path "$typed")"
    WOW_DIR="$(forever_dir "$typed")"
    if [ -z "$WOW_DIR" ]; then
      if [ -d "$typed/_classic_era_" ] || [ -d "$typed/_classic_" ] || [ -d "$typed/_retail_" ]; then
        fail "$typed has no _forever_ folder (it has another WoW version's)." \
          "Goblin Scout is for World of Warcraft: Forever. Start Forever once from Battle.net, then run this again."
      fi
      fail "No World of Warcraft: Forever folder at: ${typed:-(nothing typed)}" \
        "Drag the folder named 'World of Warcraft' (or the '_forever_' folder inside it) into the window."
    fi
  fi
  if protected_place "$WOW_DIR"; then
    say ""
    say "Note: the game is inside Documents, Desktop or Downloads. macOS may stop the background upload from reading it."
    say "If 'check' later says it can't read the files, allow 'bash' in System Settings > Privacy & Security > Full Disk Access."
  fi

  local src="$HERE/../../addon/WowGoldScout"
  [ -f "$src/Scout.lua" ] || fail "The addon files are not next to this script (addon/WowGoldScout is missing)." \
    "Run the script from inside the unzipped wowgold folder: bash <drag friends/mac/scout-upload.sh here> install"
  local dst="$WOW_DIR/Interface/AddOns/WowGoldScout" f
  mkdir -p "$dst" || fail "Couldn't create $dst" "Check that you can write to the game folder, or ask the owner."
  for f in "$src"/*; do
    # what the uploader last did stays when the addon is updated
    [ "$(basename "$f")" = "Upload.lua" ] && [ -f "$dst/Upload.lua" ] && continue
    cp "$f" "$dst/" || fail "Couldn't copy $(basename "$f") into $dst" "Close the game and run install again."
  done
  say "Addon installed: $dst"
  say ""

  local url=""
  if valid_url "${WEBHOOK_URL:-}"; then
    say "Press Enter to keep the upload link you gave before, or paste a new one:"
  else
    say "Paste the upload link the owner sent you (it starts with https://discord.com/api/webhooks/) and press Enter."
    say "Nothing shows while you paste; that is on purpose."
  fi
  read -r -s url || true; say ""
  url="$(printf '%s' "$url" | tr -d '[:space:]')"
  if [ -z "$url" ] && valid_url "${WEBHOOK_URL:-}"; then url="$WEBHOOK_URL"; fi
  [ -n "$url" ] || fail "No link pasted." "Copy the whole link from the owner's message and run install again."
  valid_url "$url" || fail "That isn't a Discord upload link (it should look like https://discord.com/api/webhooks/123.../abc...)." \
    "Copy the whole link from the owner's message, with nothing before or after it, and run install again."
  WEBHOOK_URL="$url"

  local code; code="$(link_status)"
  case "$code" in
    200) say "The link works (checked with Discord, nothing posted)." ;;
    401|403|404) fail "Discord says this link doesn't exist (it was switched off or is incomplete)." \
                   "Ask the owner for a new link and run install again." ;;
    000) say "Couldn't reach Discord to check the link (no internet?). Setting up anyway; it is checked again on each send." ;;
    *) say "Discord answered $code when checking the link. Setting up anyway; 'check' tells more later." ;;
  esac

  (umask 077; printf 'WOW_DIR=%q\nWEBHOOK_URL=%q\n' "$WOW_DIR" "$WEBHOOK_URL" > "$CONF")
  chmod 600 "$CONF"
  if [ "$HERE" != "$HOME_DIR" ]; then cp "$0" "$HOME_DIR/scout-upload.sh"; fi
  chmod +x "$HOME_DIR/scout-upload.sh"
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
  launchctl bootstrap "gui/$(id -u)" "$PLIST" 2>/dev/null \
    || launchctl load -w "$PLIST" 2>/dev/null \
    || say "Couldn't start the background upload (launchctl refused). Log out of your Mac and back in, then run: bash \"$HOME_DIR/scout-upload.sh\" check"
  say ""
  say "Done. Start the game (or type /reload). You should see one line from Goblin Scout in chat."
  say "Browse the auction house as you always do; after you log out or /reload it is sent within 10 minutes."
  say "Check any time: bash \"$HOME_DIR/scout-upload.sh\" check    In game: /scout"
}

do_check() {
  local problems=0
  say "Goblin Scout check (nothing is sent)"
  say ""
  if [ -z "${WOW_DIR:-}" ]; then say "- Not set up yet: run 'bash scout-upload.sh install'."; return 1; fi
  if [ -d "$WOW_DIR" ]; then say "- Game folder: $WOW_DIR"; else say "- Game folder is gone: $WOW_DIR (run install again)"; problems=1; fi
  local addon="$WOW_DIR/Interface/AddOns/WowGoldScout/WowGoldScout.toc"
  if [ -f "$addon" ]; then
    say "- Addon: installed, version $(sed -n 's/^## Version: *//p' "$addon" | tr -d '\r')"
  else
    say "- Addon: missing from Interface/AddOns (run install again)"; problems=1
  fi
  if valid_url "${WEBHOOK_URL:-}"; then
    local code; code="$(link_status)"
    case "$code" in
      200) say "- Upload link: works (Discord knows it)" ;;
      401|403|404) say "- Upload link: switched off or mistyped. Ask the owner for a new one, then run install again."; problems=1 ;;
      000) say "- Upload link: couldn't reach Discord (no internet?)"; problems=1 ;;
      *) say "- Upload link: Discord answered $code" ;;
    esac
  else
    say "- Upload link: none saved (run install again and paste it)"; problems=1
  fi
  if launchctl print "gui/$(id -u)/$LABEL" >/dev/null 2>&1 || launchctl list "$LABEL" >/dev/null 2>&1; then
    say "- Background upload: running every $((EVERY / 60)) minutes"
  else
    say "- Background upload: not running (run install again)"; problems=1
  fi
  local files n=0 f size key sum
  files="$(scout_files)"
  if [ -z "$files" ]; then
    say "- Saved file: none yet. Start the game with Goblin Scout on, then log out or /reload once."
  else
    while IFS= read -r f; do
      n=$((n + 1))
      if [ ! -r "$f" ]; then
        say "- Saved file $n: can't read it (macOS privacy settings?)"; problems=1; continue
      fi
      size="$(wc -c < "$f" | tr -d ' ')"
      key="$(printf '%s' "$f" | shasum -a 1 | cut -c1-12)"
      sum="$(shasum -a 1 "$f" | cut -d' ' -f1)"
      if [ "$size" -gt "$MAX_BYTES" ]; then
        say "- Saved file $n: $size bytes, too big for Discord. Tell the owner."; problems=1
      elif [ -f "$STATE/$key.sha" ] && [ "$(cat "$STATE/$key.sha")" = "$sum" ]; then
        say "- Saved file $n: $((size / 1000)) KB, already sent"
      else
        say "- Saved file $n: $((size / 1000)) KB, would be sent on the next run"
      fi
    done <<EOF
$files
EOF
  fi
  if [ -f "$LOG" ]; then say ""; say "Last lines of the log ($LOG):"; tail -n 5 "$LOG"; fi
  say ""
  if [ "$problems" = 0 ]; then say "All good."; else say "Something needs a fix: see the lines above."; fi
  return "$problems"
}

# The game writes the file at logout and /reload; a run that starts meanwhile would send half of it. Send a copy,
# and only if the file didn't change for SETTLE seconds and its last line closes the table (`}`) or is a one-line
# `Name = value`. A copy that stays odd across two runs is sent anyway (this delays, it never blocks).
SETTLE="${SETTLE:-2}"
snapshot() {  # $1 file, $2 key -> prints the path of a stable, complete copy
  local copy="$WORK/$2.lua" last sum
  # a copy, so the game writing the file at this moment can't change it halfway through the upload
  cp "$1" "$copy" 2>/dev/null || { log "can't read a saved file (macOS privacy settings?)"; return 1; }
  [ "$SETTLE" = 0 ] || sleep "$SETTLE"
  cmp -s "$1" "$copy" || { log "the game was still writing the file; next run"; return 1; }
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
      echo "$sum" > "$STATE/$2.odd"; log "the game was still writing the file (it looks cut short); next run"; return 1
    fi
  fi
  rm -f -- "$STATE/$2.odd"
  printf '%s' "$copy"
}

do_send() {
  if ! valid_url "${WEBHOOK_URL:-}"; then log "no upload link: run 'bash scout-upload.sh install'"; return 0; fi
  local f key sum size code note cfg snap urlkey refused since now holder

  # A link Discord no longer knows (the owner deleted the webhook, or it was copied wrong) answers 404 or 401 to
  # every upload for good: say so once, plainly, and then try only once a day instead of every 10 minutes. A new
  # link (run install again) is tried at once.
  urlkey="$(printf '%s' "$WEBHOOK_URL" | shasum -a 1 | cut -c1-12)"
  refused="$STATE/refused.$urlkey"
  if [ -f "$refused" ]; then
    since="$(cat "$refused" 2>/dev/null)"; now="$(date +%s)"
    case "$since" in ''|*[!0-9]*) since=0 ;; esac
    # (a stamp ahead of the clock, after the clock was set back, doesn't hold longer than a day)
    if [ "$since" -le "$now" ] && [ $((now - since)) -lt "${RECHECK:-86400}" ]; then return 0; fi
  fi

  # One run at a time (a run by hand can meet the background one: the same file would be posted twice). mkdir is
  # atomic; a lock left by a run that died is taken over.
  LOCK="$STATE/lock"
  if ! mkdir "$LOCK" 2>/dev/null; then
    holder="$(cat "$LOCK/pid" 2>/dev/null || true)"
    # alive and still this script: after a SIGKILL its pid can be reused by another program, which must not hold it
    if [ -n "$holder" ] && kill -0 "$holder" 2>/dev/null && ps -p "$holder" -o command= 2>/dev/null | grep -q scout-upload; then
      return 0
    fi
    rm -rf -- "${LOCK:?}"; mkdir "$LOCK" 2>/dev/null || return 0
  fi
  echo $$ > "$LOCK/pid"
  # The link goes to curl in a file only you can read, never on the command line (other programs see those). It and
  # the copies live in one private folder, removed however the run ends (and by the next run after a crash).
  rm -rf -- "${STATE:?}"/run.*
  WORK="$(mktemp -d "$STATE/run.XXXXXX")" || { rm -rf -- "${LOCK:?}"; return 0; }
  trap 'rm -rf -- "${WORK:?}" "${LOCK:?}"' EXIT     # globals: the trap runs after this function has returned
  trap 'exit 1' INT TERM HUP
  cfg="$WORK/curl.cfg"
  ( umask 077; printf 'url = "%s?wait=true"\n' "$WEBHOOK_URL" > "$cfg" )

  while IFS= read -r f; do
    [ -n "$f" ] || continue
    key="$(printf '%s' "$f" | shasum -a 1 | cut -c1-12)"        # per account, without its name
    sum="$(shasum -a 1 "$f" 2>/dev/null | cut -d' ' -f1)"
    [ -n "$sum" ] && [ -f "$STATE/$key.sha" ] && [ "$(cat "$STATE/$key.sha")" = "$sum" ] && continue
    snap="$(snapshot "$f" "$key")" || continue
    sum="$(shasum -a 1 "$snap" | cut -d' ' -f1)"
    size="$(wc -c < "$snap" | tr -d ' ')"
    if [ "$size" -gt "$MAX_BYTES" ]; then
      log "file too large for Discord ($size bytes): tell the owner"; status_for_game false too_big "$size"; continue
    fi
    # (a 10-minute agent: a request that hangs must end before the next run is due)
    code="$(curl -sS -K "$cfg" -o /dev/null -w '%{http_code}' --connect-timeout 15 --max-time 120 \
            -F "files[0]=@$snap;filename=WowGoldScout.lua;type=text/plain" 2>/dev/null)"
    note="$(describe_code "${code:-000}")"
    if [ "$note" = "sent" ]; then
      echo "$sum" > "$STATE/$key.sha"; log "sent ($size bytes)"; status_for_game true sent "$size"
      rm -f -- "$STATE"/refused.*
    elif [ "${code:-000}" = "401" ] || [ "${code:-000}" = "404" ]; then
      date +%s > "$refused"
      log "upload failed: $(explain "$note"). Until then this tries once a day."
      status_for_game false "$note" 0
      break
    else
      log "upload failed: $(explain "$note")"; status_for_game false "$note" 0
    fi
  done <<EOF
$(scout_files)
EOF
  return 0
}

case "${1:-}" in
  install) do_install; exit $? ;;
  check|--check|dry-run|--dry-run) do_check; exit $? ;;
  uninstall)
    launchctl bootout "gui/$(id -u)" "$PLIST" 2>/dev/null || launchctl unload "$PLIST" 2>/dev/null || true
    rm -f "$PLIST"
    say "Stopped: nothing is sent any more. To forget the upload link too, delete \"$HOME_DIR\"."
    say "To remove the addon, delete Interface/AddOns/WowGoldScout in the game folder${WOW_DIR:+ ($WOW_DIR)}."
    exit 0 ;;
  ""|send) do_send; exit 0 ;;
  *) say "Usage: bash scout-upload.sh install | check | uninstall   (no word: send now)"; exit 2 ;;
esac
