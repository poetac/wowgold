# Installs the WowGold addons and the background sync on this PC (the Windows twin of mac/install.sh), for the
# Windows user who runs it. No administrator rights needed. From the repository folder, in PowerShell:
#   powershell -ExecutionPolicy Bypass -File windows\install-sync.ps1
#   powershell -ExecutionPolicy Bypass -File windows\install-sync.ps1 -WowDir "D:\Games\World of Warcraft\_forever_"
#   powershell -ExecutionPolicy Bypass -File windows\install-sync.ps1 -SyncRepo poetac/wowgold-sync   (docs/SYNC_REPO.md)
# Re-run it to update the addons or the sync script; it keeps the downloaded data file, the token and the settings.
# -NoToken skips the question about the token (save it later with wowgold-sync.ps1 -SetToken).
# In a git clone it first pulls the newest main (fast-forward only), so one run updates the addons; -NoPull skips that.
param([string]$WowDir = "", [string]$SyncRepo = "", [switch]$NoToken, [switch]$NoPull)

$ErrorActionPreference = "Stop"
[Net.ServicePointManager]::SecurityProtocol = [Net.ServicePointManager]::SecurityProtocol -bor [Net.SecurityProtocolType]::Tls12

$Root = Split-Path -Parent $PSScriptRoot
$Dir = Join-Path (Join-Path $env:LOCALAPPDATA "WowGold") "sync"
$Target = Join-Path $Dir "wowgold-sync.ps1"
$Conf = Join-Path $Dir "config.json"
$TaskName = "WowGold sync"

# ---- 0. the newest version of this clone (a failure is said and the files already here are installed)
if (-not $NoPull -and (Test-Path -LiteralPath (Join-Path $Root ".git")) -and (Get-Command git -ErrorAction SilentlyContinue)) {
    try {
        $out = & git -C $Root pull --ff-only 2>&1
        if ($LASTEXITCODE -eq 0) { Write-Host "Updated the clone: $(($out | Select-Object -Last 1))" }
        else { Write-Host "Couldn't update the clone (git pull --ff-only): $(($out | Select-Object -Last 1)). Installing the files already here." -ForegroundColor Yellow }
    } catch { Write-Host "Couldn't update the clone: $_. Installing the files already here." -ForegroundColor Yellow }
}

# ---- the game's folder: given, or the usual places (Battle.net installs to Program Files (x86) by default)
if ($WowDir) { $WowDir = $WowDir.Trim().Trim('"') }
if (-not $WowDir -and (Test-Path -LiteralPath $Conf)) {
    try { $WowDir = [string](Get-Content -Raw -LiteralPath $Conf | ConvertFrom-Json).wow_dir } catch { }
}
if (-not $WowDir) {
    $cands = @()
    foreach ($k in "HKLM:\SOFTWARE\WOW6432Node\Blizzard Entertainment\World of Warcraft", "HKLM:\SOFTWARE\Blizzard Entertainment\World of Warcraft") {
        try {
            $ip = (Get-ItemProperty -Path $k -ErrorAction Stop).InstallPath
            if ($ip) { $cands += Join-Path (Split-Path -Parent ($ip.TrimEnd('\'))) "_forever_"; $cands += Join-Path $ip "_forever_" }
        } catch { }
    }
    foreach ($base in "${env:ProgramFiles(x86)}", "$env:ProgramFiles") { if ($base) { $cands += Join-Path $base "World of Warcraft\_forever_" } }
    foreach ($d in Get-PSDrive -PSProvider FileSystem -ErrorAction SilentlyContinue) {
        foreach ($sub in "World of Warcraft\_forever_", "Games\World of Warcraft\_forever_", "Program Files (x86)\World of Warcraft\_forever_") {
            $cands += Join-Path $d.Root $sub
        }
    }
    foreach ($c in $cands) { if ($c -and (Test-Path -LiteralPath $c)) { $WowDir = $c; break } }
}
if (-not $WowDir -or -not (Test-Path -LiteralPath $WowDir)) {
    Write-Host "Couldn't find the World of Warcraft\_forever_ folder. Run again with -WowDir `"<path to _forever_>`"." -ForegroundColor Red
    exit 1
}
Write-Host "WoW Forever folder: $WowDir"

# ---- 1. the addons (keeping any data file the sync already downloaded)
$AddOns = Join-Path $WowDir "Interface\AddOns"
foreach ($name in "WowGold", "WowGoldScout") {
    $dest = Join-Path $AddOns $name
    New-Item -ItemType Directory -Force -Path $dest | Out-Null
    foreach ($f in Get-ChildItem -LiteralPath (Join-Path $Root "addon\$name") -File) {
        if ($f.Name -eq "WowGold_Data.lua" -and (Test-Path -LiteralPath (Join-Path $dest $f.Name))) { continue }
        Copy-Item -LiteralPath $f.FullName -Destination (Join-Path $dest $f.Name) -Force
    }
    Write-Host "Addon installed: $dest"
}

# ---- 2. the sync script and its settings (the sync repository is kept from an earlier install unless given again)
New-Item -ItemType Directory -Force -Path (Join-Path $Dir "state") | Out-Null
$repo = "poetac/wowgold"
if (-not $SyncRepo -and (Test-Path -LiteralPath $Conf)) {
    try { $SyncRepo = [string](Get-Content -Raw -LiteralPath $Conf | ConvertFrom-Json).sync_repo } catch { }
}
if ($SyncRepo -and $SyncRepo -notmatch '^[A-Za-z0-9._-]+/[A-Za-z0-9._-]+$') { Write-Host "-SyncRepo must be owner/name" -ForegroundColor Red; exit 1 }
if (-not $SyncRepo) { $SyncRepo = $repo }
Copy-Item -LiteralPath (Join-Path $PSScriptRoot "wowgold-sync.ps1") -Destination $Target -Force
$cfg = [ordered]@{ wow_dir = $WowDir; repo = $repo; sync_repo = $SyncRepo; data_url = "https://poetac.github.io/wowgold/addon/WowGold_Data.lua" }
Set-Content -LiteralPath $Conf -Value ($cfg | ConvertTo-Json) -Encoding UTF8
if ($SyncRepo -ne $repo) { Write-Host "Uploads go to the private repository $SyncRepo." }

# ---- 3. the token
if (Test-Path -LiteralPath (Join-Path $Dir "token.xml")) {
    Write-Host "GitHub token found (to replace it: powershell -ExecutionPolicy Bypass -File `"$Target`" -SetToken)."
} elseif (-not $NoToken) {
    & $Target -SetToken -SyncHome $Dir
} else {
    Write-Host "Next: save your GitHub token (docs/SETUP.md step 4, Contents: Read and write on $SyncRepo):"
    Write-Host "  powershell -ExecutionPolicy Bypass -File `"$Target`" -SetToken"
}

# ---- 4. the scheduled task: every 5 minutes while you are signed in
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

if (Get-ScheduledTask -TaskName $TaskName -ErrorAction SilentlyContinue) {
    Stop-ScheduledTask -TaskName $TaskName -ErrorAction SilentlyContinue
}
$kind = Select-Launcher $Dir
if ($kind -ne "wscript") { Remove-Item -LiteralPath (Join-Path $Dir "hidden-launch.js") -Force -ErrorAction SilentlyContinue }
Write-Host "The task starts PowerShell through: $kind (conhost and wscript open no window)"
$la = Get-LauncherAction $kind $Target $Dir
$action = New-ScheduledTaskAction -Execute $la.Execute -Argument $la.Argument
$trigger = New-ScheduledTaskTrigger -Once -At (Get-Date).AddMinutes(1) -RepetitionInterval (New-TimeSpan -Minutes 5)
$settings = New-ScheduledTaskSettingsSet -MultipleInstances IgnoreNew -ExecutionTimeLimit (New-TimeSpan -Hours 1) -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -StartWhenAvailable
Register-ScheduledTask -TaskName $TaskName -Action $action -Trigger $trigger -Settings $settings -Description "Uploads Goblin Ledger's saved data and fetches the addon data file (github.com/$repo)" -Force | Out-Null
Start-ScheduledTask -TaskName $TaskName
Write-Host ""
Write-Host "Done. The sync runs every 5 minutes while you are signed in, starting now." -ForegroundColor Green
Write-Host "Its log:   Get-Content `"$Dir\sync.log`" -Tail 10"
