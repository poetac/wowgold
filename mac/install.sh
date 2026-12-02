#!/bin/bash
# Installs the WowGold addon and the background sync on macOS.
#   bash mac/install.sh            (auto-detects World of Warcraft/_forever_)
#   WOW_DIR="/path/to/_forever_" bash mac/install.sh
# Re-run it after creating a new WoW account folder or to update the addon.

set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
ROOT="$(cd "$HERE/.." && pwd)"

if [ -z "${WOW_DIR:-}" ]; then
  for c in "/Applications/World of Warcraft/_forever_" "$HOME/Applications/World of Warcraft/_forever_"; do
    if [ -d "$c" ]; then WOW_DIR="$c"; break; fi
  done
fi
if [ -z "${WOW_DIR:-}" ]; then
  WOW_DIR="$(find /Applications "$HOME/Applications" -maxdepth 3 -type d -name "_forever_" 2>/dev/null | head -1 || true)"
fi
if [ -z "${WOW_DIR:-}" ] || [ ! -d "$WOW_DIR" ]; then
  echo "Couldn't find the World of Warcraft/_forever_ folder. Run again with WOW_DIR=\"/path/to/_forever_\"." >&2
  exit 1
fi
echo "WoW Forever folder: $WOW_DIR"

# 1. addon (keep any data file the sync already downloaded)
ADDONS="$WOW_DIR/Interface/AddOns"
mkdir -p "$ADDONS/WowGold"
for f in "$ROOT"/addon/WowGold/*; do
  name="$(basename "$f")"
  if [ "$name" = "WowGold_Data.lua" ] && [ -f "$ADDONS/WowGold/$name" ]; then continue; fi
  cp "$f" "$ADDONS/WowGold/$name"
done
echo "Addon installed: $ADDONS/WowGold"
# Goblin Scout: remembers the prices you see at the auction house between the hourly API snapshots
mkdir -p "$ADDONS/WowGoldScout"
cp "$ROOT"/addon/WowGoldScout/* "$ADDONS/WowGoldScout/"
echo "Addon installed: $ADDONS/WowGoldScout"

# 2. sync script + config, kept next to the game so it travels with it
SYNC_DIR="${SYNC_DIR:-$WOW_DIR/WowGoldSync}"
mkdir -p "$SYNC_DIR/state"
# the private sync repository (docs/SYNC_REPO.md), kept from an earlier install unless given again
if [ -z "${SYNC_REPO:-}" ] && [ -f "$SYNC_DIR/config" ]; then
  SYNC_REPO="$(sed -n 's/^SYNC_REPO="\([A-Za-z0-9._/-]*\)"$/\1/p' "$SYNC_DIR/config" | head -1)"
fi
cp "$HERE/wowgold-sync.sh" "$SYNC_DIR/wowgold-sync.sh"
chmod +x "$SYNC_DIR/wowgold-sync.sh"
# %q: the config is sourced by the sync, so a folder name with a quote, $ or backtick in it must stay text
printf 'WOW_DIR=%q\nREPO=%q\nBRANCH=%q\nDATA_URL=%q\n' "$WOW_DIR" "poetac/wowgold" "data" \
  "https://poetac.github.io/wowgold/addon/WowGold_Data.lua" > "$SYNC_DIR/config"
if [ -n "${SYNC_REPO:-}" ]; then
  [[ "$SYNC_REPO" =~ ^[A-Za-z0-9._-]+/[A-Za-z0-9._-]+$ ]] || { echo "SYNC_REPO must be owner/name" >&2; exit 1; }
  printf 'SYNC_REPO="%s"\n' "$SYNC_REPO" >> "$SYNC_DIR/config"
  echo "Uploads go to the private repository $SYNC_REPO."
fi

# 3. launchd agent: run whenever SavedVariables change, and every 5 minutes
# a path inside <string>; sed, because bash 5.2 reads & in a ${s//x/y} replacement as the matched text
xml() { printf '%s' "$1" | sed -e 's/&/\&amp;/g' -e 's/</\&lt;/g' -e 's/>/\&gt;/g'; }
WATCH=""
mkdir -p "$WOW_DIR/WTF/Account"
for d in "$WOW_DIR"/WTF/Account/*/SavedVariables; do
  [ -d "$d" ] && WATCH="$WATCH		<string>$(xml "$d")</string>
"
done
if [ -z "$WATCH" ]; then
  WATCH="		<string>$(xml "$WOW_DIR/WTF/Account")</string>
"
  echo "No account SavedVariables folder yet (log in once, then re-run this installer to watch it)."
fi
PLIST="$HOME/Library/LaunchAgents/com.poetac.wowgold.sync.plist"
mkdir -p "$HOME/Library/LaunchAgents"
TEMPLATE="$(cat "$HERE/com.poetac.wowgold.sync.plist")"
# Not ${TEMPLATE//token/value}: in bash 5.2 an & in the value stands for the matched text, and quoting it to stop
# that reads differently in macOS's bash 3.2. Cutting at each token works the same in both.
fill() {  # $1 text, $2 token, $3 value -> the text with every token replaced
  local t="$1" out=""
  while [[ "$t" == *"$2"* ]]; do out="$out${t%%"$2"*}$3"; t="${t#*"$2"}"; done
  printf '%s' "$out$t"
}
TEMPLATE="$(fill "$TEMPLATE" __SYNC_DIR__ "$(xml "$SYNC_DIR")")"
TEMPLATE="$(fill "$TEMPLATE" __WATCH_PATHS__ "${WATCH%$'\n'}")"
printf '%s\n' "$TEMPLATE" > "$PLIST"
plutil -lint "$PLIST" >/dev/null
launchctl bootout "gui/$(id -u)" "$PLIST" 2>/dev/null || true
# bootout returns before the old agent is gone, and bootstrap then fails ("Bootstrap failed: 5: Input/output
# error"), which stopped the installer halfway. Wait and try again a few times.
loaded=0
for _ in 1 2 3 4 5; do
  if launchctl bootstrap "gui/$(id -u)" "$PLIST" 2>/dev/null; then loaded=1; break; fi
  sleep 2
done
if [ "$loaded" != 1 ]; then
  echo "Could not load the sync agent. Log out and back in (it loads at login), or run:" >&2
  echo "  launchctl bootstrap gui/$(id -u) \"$PLIST\"" >&2
  exit 1
fi
echo "Sync agent loaded: $PLIST"

if security find-generic-password -s wowgold-sync -a github >/dev/null 2>&1; then
  echo "GitHub token found in Keychain."
else
  echo "Next: store your GitHub token (docs/SETUP.md step 4):"
  echo "  security add-generic-password -U -s wowgold-sync -a github -w"
fi
if [ -n "${SYNC_REPO:-}" ] && ! security find-generic-password -s wowgold-dispatch -a github >/dev/null 2>&1; then
  echo "Next: store the token that starts the workflows (docs/SYNC_REPO.md step 3):"
  echo "  security add-generic-password -U -s wowgold-dispatch -a github -w"
fi
echo "Logs: $SYNC_DIR/sync.log"
