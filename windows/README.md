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

If GitHub stops taking the token (deleted, or expired: a fine-grained token lasts at most a year), the log says
`GitHub refused the token` once and the heartbeat asks only once an hour: make a new token and run the installer
again. Running the installer again is also how to update: the running copy stops by itself within a minute when its
file is replaced, and the task starts the new one.

## No window (check this once on a real PC)
A task that starts `powershell.exe -WindowStyle Hidden` still flashes a console window every few minutes, which can
take the focus from the game running full screen. The installer starts PowerShell through a launcher that opens no
window: `conhost.exe --headless` (Windows 10 1809 and later, every Windows 11), or, where that doesn't work,
`wscript.exe` with a small JScript file (`hidden-launch.js`; not VBScript, which Microsoft is removing). It tries
each with a probe script first and says which it chose ("It starts PowerShell through: ..."). This could only be
tested on Linux, so after installing, **watch the screen for ten minutes** with a window in front: nothing should
flash, and `heartbeat.log` should still gain lines. If a window does flash, or the log stops, run the installer again
with a launcher picked by hand, then tell the owner which one worked:
```
$env:WOWGOLD_LAUNCHER = "wscript"     # or "conhost", or "plain" (the old way: it flashes, but it runs)
irm https://raw.githubusercontent.com/poetac/wowgold/main/windows/install.ps1 | iex
```

## Remove
```
Stop-ScheduledTask -TaskName "WowGold heartbeat"
Unregister-ScheduledTask -TaskName "WowGold heartbeat" -Confirm:$false
Remove-Item -Recurse $env:LOCALAPPDATA\WowGold
```
(A copy still running stops by itself within a minute once its token is gone.) Then delete the token on github.com
(Settings > Developer settings).

The token is saved encrypted with Windows' own protection for your user account: another user or another PC
cannot read the file.
