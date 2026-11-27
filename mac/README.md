# Mac sync

`install.sh` puts the **WowGold** addon into `World of Warcraft/_forever_/Interface/AddOns/` and installs a
launchd agent that runs `wowgold-sync.sh`:

- whenever the game writes SavedVariables (logout, `/reload`, character switch): uploads `WowGold.lua` to
  `data/sync/acct-<hash>/WowGold.lua` in the repo, which triggers the pipeline in analyze mode;
- every 15 minutes: downloads the latest `WowGold_Data.lua` (prices, forecasts, targets, today's plan) into the
  addon folder. The game reads it at the next login or `/reload`.

Files live in `_forever_/WowGoldSync/` (script, config, `sync.log`, `state/`).
The account folder name is hashed before upload; character names inside the file are public (the repo is).

**Token**: a fine-grained GitHub token with Contents read/write on `poetac/wowgold`, stored in the login
Keychain (`security add-generic-password -U -s wowgold-sync -a github -w 'TOKEN'`). Nothing else is needed:
the script uses only macOS built-ins.

**Check**: `tail "/Applications/World of Warcraft/_forever_/WowGoldSync/sync.log"` ·
`launchctl print gui/$(id -u)/com.poetac.wowgold.sync | head` · run by hand: `bash .../WowGoldSync/wowgold-sync.sh`

**Uninstall**: `launchctl bootout gui/$(id -u) ~/Library/LaunchAgents/com.poetac.wowgold.sync.plist`, then delete
the plist, `_forever_/WowGoldSync/` and `Interface/AddOns/WowGold/`.
