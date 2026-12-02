# Windows heartbeat

GitHub's own schedule almost never fires for this repository, so something has to ask it to run. The Mac does
that while it is awake (`mac/`). This is the same heartbeat for a Windows PC that stays on: about every 15 minutes
it starts the collector and about every 5 minutes Nixxle. It looks at when each last ran first, so the Mac and the
PC never double up. It reads nothing from the game and writes nothing outside `%LOCALAPPDATA%\WowGold`.

## Install (about 10 minutes, no administrator rights)
1. **Make a token** on github.com: your picture (top right) > Settings > Developer settings > Personal access
   tokens > Fine-grained tokens > Generate new token. Name it `wowgold PC heartbeat`. Repository access: *Only
   select repositories* > `poetac/wowgold`. Permissions > Repository permissions > **Actions: Read and write** and nothing else (it only starts the two
   workflows: it can't change code or reach the repository's secrets). Expiration: 90 days.
   Generate, and copy the token (it starts with `github_pat_`). It is shown once.
2. **Open PowerShell** on the PC: press Start, type `powershell`, press Enter.
3. **Run the installer**: paste this line and press Enter.
   ```
   irm https://raw.githubusercontent.com/poetac/wowgold/main/windows/install.ps1 | iex
   ```
   When it asks for the token, paste it (right-click pastes; nothing shows while you paste) and press Enter.
   It tests the token, then creates a scheduled task called "WowGold heartbeat".
4. **Keep the PC awake**: Settings > System > Power > Screen and sleep > "When plugged in, put my device to sleep
   after" > Never. The screen may turn off. Stay signed in (locking with Win+L is fine). After a restart, sign in
   once and the heartbeat starts again within five minutes.

## Check
```
Get-Content $env:LOCALAPPDATA\WowGold\heartbeat.log -Tail 10
```
A healthy log gains a `sent nixxle-tick` line about every five minutes and a `sent collect-tick` line about every
fifteen (fewer while the Mac is awake and doing the same job).

## Remove
```
Unregister-ScheduledTask -TaskName "WowGold heartbeat" -Confirm:$false
Remove-Item -Recurse $env:LOCALAPPDATA\WowGold
```
Then delete the token on github.com (Settings > Developer settings).

The token is saved encrypted with Windows' own protection for your user account: another user or another PC
cannot read the file.
