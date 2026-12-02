# Goblin Scout uploader for a friend's Windows PC (docs/FRIENDS.md).
#
#   powershell -ExecutionPolicy Bypass -File scout-upload.ps1 -Install    once: installs the Goblin Scout addon, asks
#                                       for your upload link, and runs this every 10 minutes (a scheduled task)
#   powershell -ExecutionPolicy Bypass -File scout-upload.ps1             send now (what the task runs)
#   powershell -ExecutionPolicy Bypass -File scout-upload.ps1 -Uninstall  stops the scheduled task
#
# It sends one file, WowGoldScout.lua: the prices you saw at the auction house and any /scout bug reports. Nothing
# else leaves your PC. It goes to a Discord webhook the owner made for you: that link only posts into one Discord
# channel, and the owner can switch it off at any time. No GitHub account or token is involved.
#
# Written for the Windows PowerShell 5.1 every Windows 10/11 has (no PowerShell 7 syntax), and plain ASCII: 5.1 reads
# a script without a byte order mark in the PC's own code page. tests/test_uploaders.py runs it under pwsh.
param([switch]$Install, [switch]$Uninstall, [string]$WowDir = "")

$ErrorActionPreference = "Stop"
# Windows PowerShell 5.1 may still offer only TLS 1.0/1.1, which Discord refuses; add 1.2 (keeping 1.3 if present).
[Net.ServicePointManager]::SecurityProtocol = [Net.ServicePointManager]::SecurityProtocol -bor [Net.SecurityProtocolType]::Tls12
Add-Type -AssemblyName System.Net.Http
$Home_ = Join-Path $env:LOCALAPPDATA "GoblinScout"
$Conf = Join-Path $Home_ "config.json"
$State = Join-Path $Home_ "state"
$Log = Join-Path $Home_ "upload.log"
$Task = "Goblin Scout upload"
$Settle = 2
if ($env:SETTLE) { $Settle = [int]$env:SETTLE }
$Recheck = 86400   # seconds between tries of a link Discord refused
if ($env:RECHECK) { $Recheck = [int]$env:RECHECK }
New-Item -ItemType Directory -Force -Path $State | Out-Null

# A log that can't be written (an editor or antivirus holding it) must not stop the upload.
function Log($m) {
  try { Add-Content -Path $Log -Value ("{0} {1}" -f (Get-Date).ToUniversalTime().ToString("yyyy-MM-ddTHH:mm:ssZ"), $m) } catch { }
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

if ($Uninstall) {
  # stop a run that is going, then remove the task (and the launcher it used)
  if (Get-ScheduledTask -TaskName $Task -ErrorAction SilentlyContinue) { Stop-ScheduledTask -TaskName $Task -ErrorAction SilentlyContinue }
  Unregister-ScheduledTask -TaskName $Task -Confirm:$false -ErrorAction SilentlyContinue
  Remove-Item -LiteralPath (Join-Path $Home_ "hidden-launch.js") -Force -ErrorAction SilentlyContinue
  Write-Host "Stopped. Delete $Home_ to forget the upload link."
  exit 0
}

if ($Install) {
  if (-not $WowDir) {
    foreach ($c in @("C:\Program Files (x86)\World of Warcraft\_forever_", "C:\Program Files\World of Warcraft\_forever_")) {
      if (Test-Path -LiteralPath "$c\Interface") { $WowDir = $c; break }
    }
  }
  if (-not $WowDir) { $WowDir = Read-Host "Where is your World of Warcraft _forever_ folder?" }
  # Explorer's "Copy as path" puts quotes around it, and a pasted line can carry spaces
  $WowDir = $WowDir.Trim().Trim('"').TrimEnd('\')
  if (-not (Test-Path (Join-Path $WowDir "Interface"))) { throw "No Interface folder in ${WowDir}: is that the _forever_ folder?" }
  $src = Join-Path $PSScriptRoot "..\..\addon\WowGoldScout"
  if (-not (Test-Path (Join-Path $src "Scout.lua"))) { throw "Run this from the unzipped wowgold folder (addon\WowGoldScout is missing)." }
  $dst = Join-Path $WowDir "Interface\AddOns\WowGoldScout"
  New-Item -ItemType Directory -Force -Path $dst | Out-Null
  Copy-Item -Path (Join-Path $src "*") -Destination $dst -Force
  Write-Host "Goblin Scout installed in $dst"
  $sec = Read-Host "Paste the upload link the owner sent you (it starts with https://discord.com/api/webhooks/)" -AsSecureString
  # (NetworkCredential reads a SecureString the same way on every Windows; no unmanaged copy left behind)
  $url = (New-Object System.Net.NetworkCredential("", $sec)).Password.Trim()
  if ($url -notmatch '^https://(discord|discordapp)\.com/api/webhooks/\d+/[\w-]+$') { throw "That doesn't look like a Discord webhook link." }
  @{ wow_dir = $WowDir; webhook_url = $url } | ConvertTo-Json | Set-Content -Path $Conf -Encoding UTF8
  icacls $Conf /inheritance:r /grant:r "$($env:USERNAME):(R,W)" | Out-Null
  Copy-Item -Path $PSCommandPath -Destination (Join-Path $Home_ "scout-upload.ps1") -Force
  $kind = Select-Launcher $Home_
  if ($kind -ne "wscript") { Remove-Item -LiteralPath (Join-Path $Home_ "hidden-launch.js") -Force -ErrorAction SilentlyContinue }
  Write-Host "The upload starts through: $kind (conhost and wscript open no window)"
  $la = Get-LauncherAction $kind (Join-Path $Home_ "scout-upload.ps1") $Home_
  $action = New-ScheduledTaskAction -Execute $la.Execute -Argument $la.Argument
  $trigger = New-ScheduledTaskTrigger -Once -At (Get-Date) -RepetitionInterval (New-TimeSpan -Minutes 10)
  # A task's defaults skip it on battery and stop it when the laptop unplugs, and don't catch up after sleep: a
  # friend playing on a laptop would never upload. One copy at a time, and a run never lasts past the next one.
  $settings = New-ScheduledTaskSettingsSet -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -StartWhenAvailable `
    -MultipleInstances IgnoreNew -ExecutionTimeLimit (New-TimeSpan -Minutes 9)
  Register-ScheduledTask -TaskName $Task -Action $action -Trigger $trigger -Settings $settings -Force | Out-Null
  Write-Host "Done. Visit the auction house; the next /reload or logout saves what you saw, and it is sent within 10 minutes."
  Write-Host "Check: Get-Content `"$Log`" -Tail 5. In game: /scout shows what it holds."
  exit 0
}

# The game writes the file at logout and /reload; a run that starts meanwhile would send half of it. Send a copy,
# and only if the file didn't change for $Settle seconds and its last line closes the table (`}`) or is a one-line
# `Name = value`. A copy that stays odd across two runs is sent anyway (this delays, it never blocks).
function Get-Snapshot([string]$File, [string]$Key) {
  $copy = Join-Path $State "$Key.snap"
  try { Copy-Item -LiteralPath $File -Destination $copy -Force } catch { Log "the game is still writing the file; next run"; return $null }
  if ($Settle -gt 0) { Start-Sleep -Seconds $Settle }
  if ((Get-FileHash -LiteralPath $File -Algorithm SHA1).Hash -ne (Get-FileHash -LiteralPath $copy -Algorithm SHA1).Hash) {
    Log "the game is still writing the file; next run"; return $null
  }
  $bytes = [IO.File]::ReadAllBytes($copy)
  $from = [Math]::Max(0, $bytes.Length - 4096)
  $tail = [Text.Encoding]::UTF8.GetString($bytes, $from, $bytes.Length - $from).TrimEnd()
  $last = $tail.Substring($tail.LastIndexOf("`n") + 1).Trim("`r")
  $whole = ($last -ceq "}") -or (($last -match '^[A-Za-z_][A-Za-z0-9_]* = ') -and ($last -notmatch '[,{]$'))
  $odd = Join-Path $State "$Key.odd"
  if (-not $whole) {
    $sum = (Get-FileHash -LiteralPath $copy -Algorithm SHA1).Hash
    $seen = ""
    if (Test-Path $odd) { $seen = ([string](Get-Content -LiteralPath $odd -Raw)).Trim() }
    if ($seen -ne $sum) { Set-Content -LiteralPath $odd -Value $sum; Log "the file looks cut short; next run"; return $null }
  }
  Remove-Item -LiteralPath $odd -Force -ErrorAction SilentlyContinue
  return $copy
}

# Posts the file to the webhook with .NET's own HTTP client: no curl.exe (older Windows 10 has none), and the link
# never appears on a command line other programs can read or in a temporary file. Returns the HTTP status, 0 if
# there was no answer (offline, timed out).
function Send-File([string]$Url, [string]$Path) {
  $client = New-Object System.Net.Http.HttpClient
  $client.Timeout = [TimeSpan]::FromSeconds(120)
  $form = New-Object System.Net.Http.MultipartFormDataContent
  try {
    $part = [System.Net.Http.ByteArrayContent]::new([IO.File]::ReadAllBytes($Path))
    $part.Headers.ContentType = [System.Net.Http.Headers.MediaTypeHeaderValue]::Parse("text/plain")
    $form.Add($part, "files[0]", "WowGoldScout.lua")
    $resp = $client.PostAsync($Url + "?wait=true", $form).GetAwaiter().GetResult()
    return [int]$resp.StatusCode
  } catch {
    $script:SendError = $_.Exception.Message
    return 0
  } finally {
    $form.Dispose(); $client.Dispose()
  }
}

if (-not (Test-Path $Conf)) { Log "no upload link: run with -Install"; exit 0 }

# One run at a time: a run by hand can meet the scheduled one, and the same file would be posted twice.
$mutex = New-Object System.Threading.Mutex($false, "GoblinScoutUpload")
$mine = $false
try { $mine = $mutex.WaitOne(0) } catch [System.Threading.AbandonedMutexException] { $mine = $true }
if (-not $mine) { exit 0 }

$cfg = $null
try {
  $cfg = Get-Content $Conf -Raw | ConvertFrom-Json
  # A link Discord no longer knows (the owner deleted the webhook, or it was copied wrong) answers 404 or 401 to
  # every upload for good: say so once, plainly, and then try only once a day instead of every 10 minutes. A new
  # link (run -Install again) is tried at once.
  $urlKey = (Get-FileHash -InputStream ([IO.MemoryStream]::new([Text.Encoding]::UTF8.GetBytes([string]$cfg.webhook_url))) -Algorithm SHA1).Hash.Substring(0, 12)
  $refused = Join-Path $State "refused.$urlKey"
  $now = [DateTimeOffset]::UtcNow.ToUnixTimeSeconds()
  $files = @()
  [long]$since = -1
  if (Test-Path -LiteralPath $refused) { [long]::TryParse(([string](Get-Content -LiteralPath $refused -Raw)).Trim(), [ref]$since) | Out-Null }
  # (a stamp ahead of the clock, after the clock was set back, doesn't hold longer than a day)
  if (-not ($since -ge 0 -and $since -le $now -and ($now - $since) -lt $Recheck)) {
    $files = Get-ChildItem -Path (Join-Path $cfg.wow_dir "WTF\Account\*\SavedVariables\WowGoldScout.lua") -ErrorAction SilentlyContinue
  }
  foreach ($f in $files) {
    $key = (Get-FileHash -InputStream ([IO.MemoryStream]::new([Text.Encoding]::UTF8.GetBytes($f.FullName))) -Algorithm SHA1).Hash.Substring(0, 12)
    $stamp = Join-Path $State "$key.sha"
    $sent = ""
    # (an empty stamp, from a run cut off while writing it, reads as $null: [string] keeps that from stopping every run)
    if (Test-Path $stamp) { $sent = ([string](Get-Content -LiteralPath $stamp -Raw)).Trim() }
    if ($sent -eq (Get-FileHash -LiteralPath $f.FullName -Algorithm SHA1).Hash) { continue }
    $snap = Get-Snapshot $f.FullName $key
    if (-not $snap) { continue }
    $size = (Get-Item -LiteralPath $snap).Length
    if ($size -gt 9000000) { Log "file too large for Discord ($size bytes); /scout off and on, or ask the owner"; continue }
    $script:SendError = ""
    $code = Send-File $cfg.webhook_url $snap
    if ($code -eq 200 -or $code -eq 204) {
      Set-Content -LiteralPath $stamp -Value (Get-FileHash -LiteralPath $snap -Algorithm SHA1).Hash
      Log "sent ($size bytes)"
      Remove-Item -Path (Join-Path $State "refused.*") -Force -ErrorAction SilentlyContinue
    } elseif ($code -eq 401 -or $code -eq 404) {
      Set-Content -LiteralPath $refused -Value $now
      Log "upload failed: HTTP $code. Discord doesn't know this upload link any more: the owner switched it off, or it was copied wrong. Ask the owner for a new link and run scout-upload.ps1 -Install again. Until then this tries once a day."
      Remove-Item -LiteralPath $snap -Force -ErrorAction SilentlyContinue
      break
    } elseif ($code -eq 0) {
      Log ("upload failed: no answer (" + $script:SendError.Replace([string]$cfg.webhook_url, "<link>") + ")")
    } else {
      Log "upload failed: HTTP $code"
    }
    Remove-Item -LiteralPath $snap -Force -ErrorAction SilentlyContinue
  }
} catch {
  # say what went wrong in the log (the task runs hidden), never the link itself
  $m = $_.Exception.Message
  if ($cfg -and $cfg.webhook_url) { $m = $m.Replace([string]$cfg.webhook_url, "<link>") }
  Log "error: $m"
  exit 1
} finally {
  $mutex.ReleaseMutex()
}
