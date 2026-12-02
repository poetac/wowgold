# Goblin Scout uploader for a friend's Windows PC (docs/FRIENDS.md).
#
# The easy way: double-click install.cmd (next to this file). It runs:
#   powershell -ExecutionPolicy Bypass -File scout-upload.ps1 -Install    once: installs the Goblin Scout addon, asks
#             for your upload link, checks it, and runs this every 10 minutes (a scheduled task). Run it again any
#             time to update the addon; it keeps your link.
#   powershell -ExecutionPolicy Bypass -File scout-upload.ps1 -Check      says what is set up and what would be sent,
#             tests the link without posting anything (check.cmd)
#   powershell -ExecutionPolicy Bypass -File scout-upload.ps1             send now (what the task runs)
#   powershell -ExecutionPolicy Bypass -File scout-upload.ps1 -Uninstall  stops the scheduled task (uninstall.cmd)
#
# It sends one file, WowGoldScout.lua: the prices you saw at the auction house and any /scout bug reports. Nothing
# else leaves your PC. It goes to a Discord webhook the owner made for you: that link only posts into one Discord
# channel, and the owner can switch it off at any time. No GitHub account or token is involved.
#
# Written for Windows PowerShell 5.1 (Windows 10 and 11; no PowerShell 7 syntax) and curl.exe, which Windows has had
# since 2018. Plain ASCII: 5.1 reads a script without a byte order mark in the PC's own code page.
# tests/test_uploaders.py runs it under pwsh against a local stand-in for Discord.
param([switch]$Install, [switch]$Uninstall, [switch]$Check, [string]$WowDir = "")

$ErrorActionPreference = "Stop"
$Home_ = Join-Path $env:LOCALAPPDATA "GoblinScout"
$Conf = Join-Path $Home_ "config.json"
$State = Join-Path $Home_ "state"
$Log = Join-Path $Home_ "upload.log"
$Task = "Goblin Scout upload"
$MaxBytes = 9000000   # Discord takes 10 MB a file from a webhook; Goblin Scout keeps its file near 3 MB
$WebhookRe = '^https://((ptb|canary)\.)?discord(app)?\.com/api/webhooks/[0-9]+/[A-Za-z0-9_-]+$'
$Settle = 2        # seconds the saved file must stay unchanged before it is sent
if ($env:SETTLE) { $Settle = [int]$env:SETTLE }
$Recheck = 86400   # seconds between tries of a link Discord refused
if ($env:RECHECK) { $Recheck = [int]$env:RECHECK }
New-Item -ItemType Directory -Force -Path $State | Out-Null

function Log($m) {
  try { Add-Content -Path $Log -Value ("{0} {1}" -f (Get-Date).ToUniversalTime().ToString("yyyy-MM-ddTHH:mm:ssZ"), $m) } catch { }
}
function Say($m) { Write-Host $m }
function Fail($problem, $todo) {
  Write-Host ""
  Write-Host ("Problem: " + $problem) -ForegroundColor Red
  if ($todo) { Write-Host ("What to do: " + $todo) -ForegroundColor Yellow }
  exit 1
}
function Test-Link($u) { return ($u -is [string]) -and ($u -cmatch $WebhookRe) }

# Keep the log short.
if ((Test-Path $Log) -and ((Get-Content $Log).Count -gt 1000)) {
  $tail = Get-Content $Log -Tail 300; Set-Content -Path $Log -Value $tail
}

$cfg = $null
if (Test-Path $Conf) { try { $cfg = Get-Content $Conf -Raw | ConvertFrom-Json } catch { $cfg = $null } }

# A folder as someone pastes it: quotes from "Copy as path", spaces around it, a trailing backslash.
function Clean-Path($p) {
  if (-not $p) { return "" }
  $p = $p.Trim().Trim('"').Trim("'").Trim()
  return $p.TrimEnd('\', '/')
}

# The game folder of Forever (_forever_) from what someone pointed at: that folder, the World of Warcraft folder
# above it, or a folder inside it. Returns "" when there is none.
function Find-Forever($p) {
  if (-not $p) { return "" }
  # a candidate folder this account may not read (another user's drive, a locked folder) is no game folder: Test-Path
  # throws "Access ... denied" there under ErrorActionPreference Stop, and one guess must not end the setup
  try { if (-not (Test-Path -LiteralPath $p -PathType Container)) { return "" } } catch { return "" }
  $leaf = Split-Path -Leaf $p
  if ($leaf -eq "_forever_") { return $p }
  if (($leaf -eq "Interface" -or $leaf -eq "WTF") -and ((Split-Path -Leaf (Split-Path -Parent $p)) -eq "_forever_")) {
    return (Split-Path -Parent $p)
  }
  $inner = Join-Path $p "_forever_"
  try { if (Test-Path -LiteralPath $inner -PathType Container) { return $inner } } catch { }
  return ""
}

function Find-Wow {
  $tops = New-Object System.Collections.Generic.List[string]
  # Battle.net records where World of Warcraft is (its InstallPath names the retail folder inside it)
  foreach ($key in @("HKLM:\SOFTWARE\WOW6432Node\Blizzard Entertainment\World of Warcraft",
                     "HKLM:\SOFTWARE\Blizzard Entertainment\World of Warcraft",
                     "HKLM:\SOFTWARE\WOW6432Node\Microsoft\Windows\CurrentVersion\Uninstall\World of Warcraft")) {
    try {
      $item = Get-ItemProperty -Path $key -ErrorAction Stop
      foreach ($v in @($item.InstallPath, $item.InstallLocation)) {
        if ($v) { $v = $v.TrimEnd('\'); $tops.Add($v); $tops.Add((Split-Path -Parent $v)) }
      }
    } catch { }
  }
  # fixed disks only: a network drive that is gone can hang for a minute
  foreach ($d in ([IO.DriveInfo]::GetDrives() | Where-Object { $_.DriveType -eq "Fixed" -and $_.IsReady })) {
    foreach ($rel in @("Program Files (x86)\World of Warcraft", "Program Files\World of Warcraft", "World of Warcraft",
                       "Games\World of Warcraft", "Blizzard\World of Warcraft", "Battle.net\World of Warcraft")) {
      $tops.Add((Join-Path $d.RootDirectory.FullName $rel))
    }
  }
  foreach ($t in $tops) {
    $f = Find-Forever $t
    if ($f) { return $f }
  }
  return ""
}

# A file only this user can read that hands curl the link, so it is never on a command line.
function New-CurlConfig($u, $suffix) {
  $k = New-TemporaryFile
  Set-Content -Path $k -Value ('url = "{0}{1}"' -f $u, $suffix) -Encoding ASCII
  return $k
}

# Asks Discord about the link without posting anything: 200 when it works, 401/404 when it is switched off.
function Get-LinkStatus($u) {
  $k = New-CurlConfig $u ""
  try {
    $ErrorActionPreference = "Continue"   # curl.exe is a program: its exit code is read, never thrown
    $code = & curl.exe -s -K $k.FullName -o NUL -w "%{http_code}" --max-time 20
  } catch { $code = "000" } finally { Remove-Item -Force $k.FullName -ErrorAction SilentlyContinue }
  if (-not $code) { $code = "000" }
  return [string]$code
}

function Get-Note($code) {
  switch ($code) {
    "200" { return "sent" }
    "204" { return "sent" }
    "000" { return "offline" }
    "401" { return "link_off" }
    "403" { return "link_off" }
    "404" { return "link_off" }
    "413" { return "too_big" }
    "429" { return "rate_limited" }
  }
  return ("http_" + $code)
}

function Explain($note) {
  switch ($note) {
    "sent" { return "sent" }
    "offline" { return "no internet connection (or Discord didn't answer); it tries again in 10 minutes" }
    "link_off" { return "Discord refused the upload link: it was switched off or mistyped. Ask the owner for a new one and run install again" }
    "too_big" { return "the file is too big for Discord: tell the owner" }
    "rate_limited" { return "Discord asked to wait; it tries again in 10 minutes" }
  }
  return ("Discord answered " + $note + "; it tries again in 10 minutes")
}

# What the uploader last did, for the addon to show (/scout). A time, a size and one plain word; nothing else.
function Write-GameStatus($wow, [bool]$ok, $note, $bytes) {
  $dir = Join-Path $wow "Interface\AddOns\WowGoldScout"
  if (-not (Test-Path -LiteralPath $dir)) { return }
  $t = [DateTimeOffset]::UtcNow.ToUnixTimeSeconds()
  $okWord = "false"; if ($ok) { $okWord = "true" }
  $text = "-- written by the Goblin Scout uploader (friends/windows/scout-upload.ps1); the game reads it at login`r`n" +
          ('GoblinScoutUpload = {{ t = {0}, ok = {1}, bytes = {2}, note = "{3}" }}' -f $t, $okWord, [int64]$bytes, $note)
  try { Set-Content -LiteralPath (Join-Path $dir "Upload.lua") -Value $text -Encoding ASCII } catch { }
}

function Get-ScoutFiles($wow) {
  $acc = Join-Path $wow "WTF\Account"
  if (-not (Test-Path -LiteralPath $acc)) { return @() }
  $out = @()
  foreach ($a in (Get-ChildItem -LiteralPath $acc -Directory -ErrorAction SilentlyContinue)) {
    $f = Join-Path $a.FullName "SavedVariables\WowGoldScout.lua"
    if (Test-Path -LiteralPath $f) { $out += (Get-Item -LiteralPath $f) }
  }
  return $out
}

function Get-Key($path) {
  $bytes = [Text.Encoding]::UTF8.GetBytes($path)
  return (Get-FileHash -InputStream ([IO.MemoryStream]::new($bytes)) -Algorithm SHA1).Hash.Substring(0, 12)
}

function Test-TaskRunning {
  try { $null = Get-ScheduledTask -TaskName $Task -ErrorAction Stop; return $true } catch { return $false }
}

# >>> hidden launcher: the same block in windows/install.ps1 and friends/windows/scout-upload.ps1 (a test keeps
# them identical). CHECK IT ONCE ON A REAL PC: nothing on Linux can show whether a window flashes (README.md).
#
# A task that starts "powershell.exe -WindowStyle Hidden" still flashes a console window: Windows opens it before
# PowerShell reads -WindowStyle, every few minutes, and it can take the focus from the game running full screen.
# So the task starts PowerShell through the first of these launchers that works on this PC, tried at install
# time by running a probe script through it (a launcher the PC lacks or blocks is never scheduled):
#   conhost  conhost.exe --headless: the console host itself, with no window. Windows 10 1809 (build 17763) and
#            later, every Windows 11. Nothing more on disk, and the task still waits for PowerShell, so its time
#            limit and "one copy at a time" hold. The switch is undocumented, so it is probed, never assumed.
#   wscript  wscript.exe, which has no console, running hidden-launch.js: it starts PowerShell hidden (window
#            style 0) and waits for it. JScript, not VBScript: Microsoft is removing VBScript from Windows, and
#            JScript and wscript.exe are not part of that removal.
#   plain    powershell.exe -WindowStyle Hidden, as before: a flash, but it runs.
# To pick one by hand, set $env:WOWGOLD_LAUNCHER to conhost, wscript or plain before running the installer.
$LauncherJs = @'
// Hidden launcher written by the WowGold / Goblin Scout installer. wscript.exe runs it and has no console window:
// it starts Windows PowerShell on the script it is given with window style 0 (hidden), waits, and ends with its
// exit code.
var args = WScript.Arguments;
if (args.length < 1) { WScript.Quit(2); }
var shell = WScript.CreateObject("WScript.Shell");
var ps = shell.ExpandEnvironmentStrings("%SystemRoot%") + "\\System32\\WindowsPowerShell\\v1.0\\powershell.exe";
var cmd = '"' + ps + '" -NoProfile -NonInteractive -WindowStyle Hidden -ExecutionPolicy Bypass -File "' + args.Item(0) + '"';
WScript.Quit(shell.Run(cmd, 0, true));
'@
function Get-LauncherAction([string]$Kind, [string]$Script, [string]$Dir) {
    # (plain strings, not Join-Path: these are paths on the PC the task runs on)
    $win = "$env:SystemRoot".TrimEnd('\')
    if (-not $win) { $win = "C:\Windows" }
    $ps = "$win\System32\WindowsPowerShell\v1.0\powershell.exe"
    $psArgs = '-NoProfile -NonInteractive -WindowStyle Hidden -ExecutionPolicy Bypass -File "' + $Script + '"'
    if ($Kind -eq "conhost") {
        return @{ Kind = $Kind; Execute = "$win\System32\conhost.exe"; Argument = '--headless "' + $ps + '" ' + $psArgs }
    }
    if ($Kind -eq "wscript") {
        $js = Join-Path $Dir "hidden-launch.js"
        return @{ Kind = $Kind; Execute = "$win\System32\wscript.exe"; Argument = '//B //Nologo //E:jscript "' + $js + '" "' + $Script + '"' }
    }
    return @{ Kind = "plain"; Execute = $ps; Argument = $psArgs }
}
function Test-Launcher([string]$Kind, [string]$Dir) {
    $probe = Join-Path $Dir "launcher-probe.ps1"
    $mark = Join-Path $Dir "launcher-probe.txt"
    $ok = $false
    try {
        Set-Content -LiteralPath $probe -Value 'Set-Content -LiteralPath (Join-Path $PSScriptRoot "launcher-probe.txt") -Value ok' -Encoding ASCII
        Remove-Item -LiteralPath $mark -Force -ErrorAction SilentlyContinue
        $a = Get-LauncherAction $Kind $probe $Dir
        $p = Start-Process -FilePath $a.Execute -ArgumentList $a.Argument -WindowStyle Hidden -PassThru
        for ($i = 0; $i -lt 40 -and -not $ok; $i++) { $null = Start-Sleep -Milliseconds 500; $ok = Test-Path -LiteralPath $mark }
        if ($p -and -not $p.HasExited) { try { $p.Kill() } catch { } }
    } catch {
        $ok = $false
    } finally {
        Remove-Item -LiteralPath $probe, $mark -Force -ErrorAction SilentlyContinue
    }
    return $ok
}
function Select-Launcher([string]$Dir) {
    Set-Content -LiteralPath (Join-Path $Dir "hidden-launch.js") -Value $LauncherJs -Encoding ASCII
    $forced = "$env:WOWGOLD_LAUNCHER".Trim().ToLower()
    if ($forced -in "conhost", "wscript", "plain") { return $forced }
    $os = [Environment]::OSVersion
    foreach ($k in "conhost", "wscript") {
        if ($k -eq "conhost" -and $os.Platform -eq [PlatformID]::Win32NT -and $os.Version.Build -lt 17763) { continue }
        if (Test-Launcher $k $Dir) { return $k }
    }
    return "plain"
}
# <<< hidden launcher

# ------------------------------------------------------------------------------------------- uninstall
if ($Uninstall) {
  # stop a run that is going, then remove the task (and the launcher it used)
  try { if (Get-ScheduledTask -TaskName $Task -ErrorAction SilentlyContinue) { Stop-ScheduledTask -TaskName $Task -ErrorAction SilentlyContinue } } catch { }
  try { Unregister-ScheduledTask -TaskName $Task -Confirm:$false -ErrorAction Stop } catch { }
  Remove-Item -LiteralPath (Join-Path $Home_ "hidden-launch.js") -Force -ErrorAction SilentlyContinue
  Say "Stopped: nothing is sent any more. To forget the upload link too, delete the folder $Home_"
  if ($cfg -and $cfg.wow_dir) { Say ("To remove the addon, delete " + (Join-Path $cfg.wow_dir "Interface\AddOns\WowGoldScout")) }
  exit 0
}

# ------------------------------------------------------------------------------------------- install
if ($Install) {
  Say "Goblin Scout setup"
  Say ""
  if (-not (Get-Command curl.exe -ErrorAction SilentlyContinue)) {
    Fail "This Windows has no curl.exe (it came with Windows 10 in 2018)." "Run Windows Update, then run install again."
  }
  $found = ""
  if ($WowDir) { $found = Find-Forever (Clean-Path $WowDir) }
  if (-not $found -and $cfg -and $cfg.wow_dir) { $found = Find-Forever $cfg.wow_dir }
  if (-not $found) { $found = Find-Wow }
  if ($found) {
    Say ("Found World of Warcraft: Forever in: " + $found)
  } else {
    Say "I couldn't find World of Warcraft: Forever by myself."
    Say "In Battle.net, pick Forever, click the gear next to Play > Show in Explorer. Click the address bar of that"
    Say "window, copy the folder path (Ctrl+C), paste it here (right-click or Ctrl+V) and press Enter:"
    $typed = Clean-Path (Read-Host "Folder")
    $found = Find-Forever $typed
    if (-not $found) {
      foreach ($other in @("_classic_era_", "_classic_", "_retail_", "_ptr_")) {
        if ($typed -and (Test-Path -LiteralPath (Join-Path $typed $other))) {
          Fail ($typed + " has no _forever_ folder (it has another WoW version's).") "Goblin Scout is for World of Warcraft: Forever. Start Forever once from Battle.net, then run install again."
        }
      }
      if (-not $typed) { $typed = "(nothing pasted)" }
      Fail ("No World of Warcraft: Forever folder at: " + $typed) "Paste the path of the folder named 'World of Warcraft' (or of the '_forever_' folder inside it)."
    }
  }
  $WowDir = $found

  $src = Join-Path $PSScriptRoot "..\..\addon\WowGoldScout"
  if (-not (Test-Path -LiteralPath (Join-Path $src "Scout.lua"))) {
    Fail "The addon files are not next to this script (addon\WowGoldScout is missing)." "Unzip the whole wowgold download first (right-click the zip > Extract All), then run install.cmd from the friends\windows folder inside it."
  }
  $dst = Join-Path $WowDir "Interface\AddOns\WowGoldScout"
  try {
    New-Item -ItemType Directory -Force -Path $dst | Out-Null
    foreach ($f in (Get-ChildItem -LiteralPath $src -File)) {
      # what the uploader last did stays when the addon is updated
      if ($f.Name -eq "Upload.lua" -and (Test-Path -LiteralPath (Join-Path $dst "Upload.lua"))) { continue }
      Copy-Item -LiteralPath $f.FullName -Destination $dst -Force
    }
  } catch {
    Fail ("Couldn't copy the addon into " + $dst + " (" + $_.Exception.Message + ")") "Close the game and run install again. If it says access is denied, right-click install.cmd > Run as administrator."
  }
  Say ("Addon installed: " + $dst)
  Say ""

  $old = ""
  if ($cfg -and (Test-Link $cfg.webhook_url)) { $old = $cfg.webhook_url }
  if ($old) { Say "Press Enter to keep the upload link you gave before, or paste a new one." }
  else {
    Say "Paste the upload link the owner sent you (it starts with https://discord.com/api/webhooks/) and press Enter."
    Say "Right-click pastes. Only stars show while you paste; that is on purpose."
  }
  $sec = Read-Host "Upload link" -AsSecureString
  $bstr = [Runtime.InteropServices.Marshal]::SecureStringToBSTR($sec)
  try { $url = [Runtime.InteropServices.Marshal]::PtrToStringBSTR($bstr) } finally { [Runtime.InteropServices.Marshal]::ZeroFreeBSTR($bstr) }
  $url = ($url -replace '\s', '')
  if (-not $url -and $old) { $url = $old }
  if (-not $url) { Fail "No link pasted." "Copy the whole link from the owner's message and run install again." }
  if (-not (Test-Link $url)) {
    Fail "That isn't a Discord upload link (it should look like https://discord.com/api/webhooks/123.../abc...)." "Copy the whole link from the owner's message, with nothing before or after it, and run install again."
  }

  $code = Get-LinkStatus $url
  switch ($code) {
    "200" { Say "The link works (checked with Discord, nothing posted)." }
    { $_ -in "401", "403", "404" } { Fail "Discord says this link doesn't exist (it was switched off or is incomplete)." "Ask the owner for a new link and run install again." }
    "000" { Say "Couldn't reach Discord to check the link (no internet?). Setting up anyway; it is checked again on each send." }
    default { Say ("Discord answered " + $code + " when checking the link. Setting up anyway; check.cmd tells more later.") }
  }

  @{ wow_dir = $WowDir; webhook_url = $url } | ConvertTo-Json | Set-Content -Path $Conf -Encoding UTF8
  try { icacls $Conf /inheritance:r /grant:r ("{0}:(R,W)" -f $env:USERNAME) | Out-Null } catch { }

  $copy = Join-Path $Home_ "scout-upload.ps1"
  if ($PSCommandPath -ne $copy) { Copy-Item -LiteralPath $PSCommandPath -Destination $copy -Force }
  try { Unblock-File -LiteralPath $copy } catch { }

  # A window must never pop up over the game every 10 minutes: the task starts PowerShell through the hidden
  # launcher this PC runs (the block above).
  $kind = Select-Launcher $Home_
  if ($kind -ne "wscript") { Remove-Item -LiteralPath (Join-Path $Home_ "hidden-launch.js") -Force -ErrorAction SilentlyContinue }
  Say ("The upload starts through: " + $kind + " (conhost and wscript open no window)")
  $la = Get-LauncherAction $kind $copy $Home_
  $action = New-ScheduledTaskAction -Execute $la.Execute -Argument $la.Argument
  $trigger = New-ScheduledTaskTrigger -Once -At ((Get-Date).AddMinutes(1)) -RepetitionInterval (New-TimeSpan -Minutes 10) `
    -RepetitionDuration (New-TimeSpan -Days 3650)
  $settings = New-ScheduledTaskSettingsSet -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -StartWhenAvailable `
    -MultipleInstances IgnoreNew -ExecutionTimeLimit (New-TimeSpan -Minutes 5)
  try {
    Register-ScheduledTask -TaskName $Task -Action $action -Trigger $trigger -Settings $settings -Force | Out-Null
  } catch {
    Fail ("Windows wouldn't create the scheduled task (" + $_.Exception.Message + ")") "Right-click install.cmd > Run as administrator, or ask the owner."
  }
  Say ""
  Say "Done. Start the game (or type /reload). You should see one line from Goblin Scout in chat."
  Say "Browse the auction house as you always do; after you log out or /reload it is sent within 10 minutes."
  Say "Check any time: double-click check.cmd. In game: /scout"
  exit 0
}

# ------------------------------------------------------------------------------------------- check
if ($Check) {
  $problems = 0
  Say "Goblin Scout check (nothing is sent)"
  Say ""
  if (-not $cfg -or -not $cfg.wow_dir) { Say "- Not set up yet: double-click install.cmd."; exit 1 }
  $wow = [string]$cfg.wow_dir
  if (Test-Path -LiteralPath $wow) { Say ("- Game folder: " + $wow) } else { Say ("- Game folder is gone: " + $wow + " (run install again)"); $problems++ }
  $toc = Join-Path $wow "Interface\AddOns\WowGoldScout\WowGoldScout.toc"
  if (Test-Path -LiteralPath $toc) {
    $ver = "unknown"
    try { $ver = (Select-String -LiteralPath $toc -Pattern '^## Version:\s*(.+)$' | Select-Object -First 1).Matches[0].Groups[1].Value.Trim() } catch { }
    Say ("- Addon: installed, version " + $ver)
  } else { Say "- Addon: missing from Interface\AddOns (run install again)"; $problems++ }
  if (Test-Link $cfg.webhook_url) {
    $code = Get-LinkStatus $cfg.webhook_url
    switch ($code) {
      "200" { Say "- Upload link: works (Discord knows it)" }
      { $_ -in "401", "403", "404" } { Say "- Upload link: switched off or mistyped. Ask the owner for a new one, then run install again."; $problems++ }
      "000" { Say "- Upload link: couldn't reach Discord (no internet?)"; $problems++ }
      default { Say ("- Upload link: Discord answered " + $code) }
    }
  } else { Say "- Upload link: none saved (run install again and paste it)"; $problems++ }
  if (Test-TaskRunning) { Say "- Background upload: scheduled every 10 minutes" } else { Say "- Background upload: not scheduled (run install again)"; $problems++ }
  $files = @(Get-ScoutFiles $wow)
  if ($files.Count -eq 0) {
    Say "- Saved file: none yet. Start the game with Goblin Scout on, then log out or /reload once."
  }
  $i = 0
  foreach ($f in $files) {
    $i++
    $stamp = Join-Path $State ((Get-Key $f.FullName) + ".sha")
    $sum = (Get-FileHash -LiteralPath $f.FullName -Algorithm SHA1).Hash
    $kb = [int]($f.Length / 1000)
    if ($f.Length -gt $MaxBytes) { Say ("- Saved file " + $i + ": " + $f.Length + " bytes, too big for Discord. Tell the owner."); $problems++ }
    elseif ((Test-Path $stamp) -and ((Get-Content $stamp -Raw).Trim() -eq $sum)) { Say ("- Saved file " + $i + ": " + $kb + " KB, already sent") }
    else { Say ("- Saved file " + $i + ": " + $kb + " KB, would be sent on the next run") }
  }
  if (Test-Path $Log) { Say ""; Say ("Last lines of the log (" + $Log + "):"); Get-Content $Log -Tail 5 | ForEach-Object { Say $_ } }
  Say ""
  if ($problems -eq 0) { Say "All good." } else { Say "Something needs a fix: see the lines above." }
  exit $problems
}

# ------------------------------------------------------------------------------------------- send (the task)
# The game writes the file at logout and /reload; a run that starts meanwhile would send half of it. Send a copy,
# and only if the file didn't change for $Settle seconds and its last line closes the table (`}`) or is a one-line
# `Name = value`. A copy that stays odd across two runs is sent anyway (this delays, it never blocks).
function Get-Snapshot([string]$File, [string]$Key, [string]$Dir) {
  $copy = Join-Path $Dir ($Key + ".lua")
  # a copy, so the game writing the file at this moment can't change it halfway through the upload
  try { Copy-Item -LiteralPath $File -Destination $copy -Force } catch { Log "the game was still writing the file; next run"; return $null }
  if ($Settle -gt 0) { Start-Sleep -Seconds $Settle }
  if ((Get-FileHash -LiteralPath $File -Algorithm SHA1).Hash -ne (Get-FileHash -LiteralPath $copy -Algorithm SHA1).Hash) {
    Log "the game was still writing the file; next run"; return $null
  }
  $bytes = [IO.File]::ReadAllBytes($copy)
  $from = [Math]::Max(0, $bytes.Length - 4096)
  $tail = [Text.Encoding]::UTF8.GetString($bytes, $from, $bytes.Length - $from).TrimEnd()
  $last = $tail.Substring($tail.LastIndexOf("`n") + 1).Trim("`r")
  $whole = ($last -ceq "}") -or (($last -match '^[A-Za-z_][A-Za-z0-9_]* = ') -and ($last -notmatch '[,{]$'))
  $odd = Join-Path $State ($Key + ".odd")
  if (-not $whole) {
    $sum = (Get-FileHash -LiteralPath $copy -Algorithm SHA1).Hash
    $seen = ""
    if (Test-Path -LiteralPath $odd) { $seen = ([string](Get-Content -LiteralPath $odd -Raw)).Trim() }
    if ($seen -ne $sum) { Set-Content -LiteralPath $odd -Value $sum; Log "the game was still writing the file (it looks cut short); next run"; return $null }
  }
  Remove-Item -LiteralPath $odd -Force -ErrorAction SilentlyContinue
  return $copy
}

if (-not $cfg -or -not (Test-Link $cfg.webhook_url)) { Log "no upload link: run install.cmd"; exit 0 }
$wow = [string]$cfg.wow_dir

# A link Discord no longer knows (the owner deleted the webhook, or it was copied wrong) answers 404 or 401 to every
# upload for good: say so once, plainly, and then try only once a day instead of every 10 minutes. A new link (run
# install again) is tried at once.
$refused = Join-Path $State ("refused." + (Get-Key ([string]$cfg.webhook_url)))
$now = [DateTimeOffset]::UtcNow.ToUnixTimeSeconds()
[long]$since = -1
if (Test-Path -LiteralPath $refused) { [long]::TryParse(([string](Get-Content -LiteralPath $refused -Raw)).Trim(), [ref]$since) | Out-Null }
# (a stamp ahead of the clock, after the clock was set back, doesn't hold longer than a day)
if ($since -ge 0 -and $since -le $now -and ($now - $since) -lt $Recheck) { exit 0 }

# One run at a time: a run by hand can meet the scheduled one, and the same file would be posted twice. (A copy that
# was killed leaves the lock "abandoned": WaitOne hands it over with an exception.)
$mutex = New-Object System.Threading.Mutex($false, "GoblinScoutUpload")
$mine = $false
try { $mine = $mutex.WaitOne(0) } catch [System.Threading.AbandonedMutexException] { $mine = $true }
if (-not $mine) { exit 0 }

# The link goes to curl.exe in a file only this user can read, never on a command line. It and the copies live in
# one private folder of this run, removed however the run ends (and by the next run after a crash).
Get-ChildItem -LiteralPath $State -Directory -Filter "run.*" -ErrorAction SilentlyContinue | Remove-Item -Recurse -Force -ErrorAction SilentlyContinue
$work = Join-Path $State ("run." + $PID)
$code = "000"
try {
  New-Item -ItemType Directory -Force -Path $work | Out-Null
  $k = Join-Path $work "curl.cfg"
  Set-Content -LiteralPath $k -Value ('url = "{0}?wait=true"' -f $cfg.webhook_url) -Encoding ASCII
  foreach ($f in (Get-ScoutFiles $wow)) {
    try {
      $stamp = Join-Path $State ((Get-Key $f.FullName) + ".sha")
      $sent = ""
      # (an empty stamp, from a run cut off while writing it, reads as $null: [string] keeps that from stopping every run)
      if (Test-Path -LiteralPath $stamp) { $sent = ([string](Get-Content -LiteralPath $stamp -Raw)).Trim() }
      if ($sent -eq (Get-FileHash -LiteralPath $f.FullName -Algorithm SHA1).Hash) { continue }
      $snap = Get-Snapshot $f.FullName (Get-Key $f.FullName) $work
      if (-not $snap) { continue }
      $sum = (Get-FileHash -LiteralPath $snap -Algorithm SHA1).Hash
      $size = (Get-Item -LiteralPath $snap).Length
      if ($size -gt $MaxBytes) {
        Log ("file too large for Discord (" + $size + " bytes): tell the owner"); Write-GameStatus $wow $false "too_big" $size; continue
      }
      $ErrorActionPreference = "Continue"
      # (a 10-minute task: a request that hangs must end before the next run is due)
      $code = & curl.exe -s -K $k -o NUL -w "%{http_code}" --connect-timeout 15 --max-time 120 `
        -F ("files[0]=@" + $snap + ";filename=WowGoldScout.lua;type=text/plain")
      $ErrorActionPreference = "Stop"
      if (-not $code) { $code = "000" }
      $code = [string]$code
      $note = Get-Note $code
      if ($note -eq "sent") {
        Set-Content -LiteralPath $stamp -Value $sum; Log ("sent (" + $size + " bytes)"); Write-GameStatus $wow $true "sent" $size
        Get-ChildItem -LiteralPath $State -Filter "refused.*" -ErrorAction SilentlyContinue | Remove-Item -Force -ErrorAction SilentlyContinue
      } elseif ($code -eq "401" -or $code -eq "404") {
        Set-Content -LiteralPath $refused -Value $now
        Log ("upload failed: " + (Explain $note) + ". Until then this tries once a day.")
        Write-GameStatus $wow $false $note 0
        break
      } else {
        Log ("upload failed: " + (Explain $note)); Write-GameStatus $wow $false $note 0
      }
    } catch {
      $ErrorActionPreference = "Stop"
      # say what went wrong in the log (the task runs hidden), never the link itself
      Log ("upload failed: " + $_.Exception.Message.Replace([string]$cfg.webhook_url, "<link>"))
    }
  }
} finally {
  Remove-Item -LiteralPath $work -Recurse -Force -ErrorAction SilentlyContinue
  $mutex.ReleaseMutex()
}
exit 0
