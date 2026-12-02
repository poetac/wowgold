# Installs the WowGold heartbeat on this PC for the Windows user who runs it. No administrator rights needed.
# Run in PowerShell:   irm https://raw.githubusercontent.com/poetac/wowgold/main/windows/install.ps1 | iex
# (wrapped in a block so nothing it sets stays behind in your PowerShell window)
& {
    $ErrorActionPreference = "Stop"
    # add TLS 1.2 (Windows PowerShell 5.1 may offer only 1.0/1.1, which GitHub refuses), keeping 1.3 where present
    [Net.ServicePointManager]::SecurityProtocol = [Net.ServicePointManager]::SecurityProtocol -bor [Net.SecurityProtocolType]::Tls12

    $Repo = "poetac/wowgold"
    $Dir = Join-Path $env:LOCALAPPDATA "WowGold"
    $Target = Join-Path $Dir "wowgold-heartbeat.ps1"
    $TokenFile = Join-Path $Dir "token.xml"
    $TaskName = "WowGold heartbeat"

    New-Item -ItemType Directory -Force -Path $Dir | Out-Null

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

    Write-Host ""
    Write-Host "1/4  Downloading the heartbeat script to $Dir ..."
    Invoke-WebRequest -UseBasicParsing -Uri "https://raw.githubusercontent.com/$Repo/main/windows/wowgold-heartbeat.ps1" -OutFile $Target

    Write-Host "2/4  Paste your GitHub token and press Enter. It stays hidden and is saved encrypted for your Windows user only."
    $secure = Read-Host -Prompt "Token" -AsSecureString

    Write-Host "3/4  Testing the token (this starts Nixxle once) ..."
    # (a pasted token can carry a space or line end; saved trimmed so the heartbeat sends exactly what GitHub issued)
    $token = (New-Object System.Net.NetworkCredential("", $secure)).Password.Trim()
    $secure = ConvertTo-SecureString $token -AsPlainText -Force
    $secure | Export-Clixml -Path $TokenFile
    $h = @{ Authorization = "Bearer $token"; Accept = "application/vnd.github+json"; "User-Agent" = "wowgold-heartbeat" }
    $ok = $true
    try {
        Invoke-RestMethod -Uri "https://api.github.com/repos/$Repo/actions/workflows/discord.yml/dispatches" -Headers $h -Method Post -Body '{"ref":"main","inputs":{"source":"pc"}}' -ContentType "application/json" -TimeoutSec 60 | Out-Null
        Write-Host "     GitHub accepted it." -ForegroundColor Green
    } catch {
        $ok = $false
        Write-Host ("     GitHub refused the token: " + $_.Exception.Message) -ForegroundColor Red
        Write-Host "     It must be a fine-grained token for the repository $Repo with 'Actions: Read and write' (and nothing else)."
        Write-Host "     Make a new one and run this installer again. Nothing was scheduled."
    }

    if ($ok) {
        Write-Host "4/4  Creating the scheduled task '$TaskName' ..."
        # A re-install: stop the copy that is running (it would keep running the old version until the next sign-in;
        # it also stops by itself within a minute when it sees its file replaced).
        if (Get-ScheduledTask -TaskName $TaskName -ErrorAction SilentlyContinue) {
            Stop-ScheduledTask -TaskName $TaskName -ErrorAction SilentlyContinue
        }
        $kind = Select-Launcher $Dir
        if ($kind -ne "wscript") { Remove-Item -LiteralPath (Join-Path $Dir "hidden-launch.js") -Force -ErrorAction SilentlyContinue }
        Write-Host "     It starts PowerShell through: $kind (conhost and wscript open no window)"
        $la = Get-LauncherAction $kind $Target $Dir
        $action = New-ScheduledTaskAction -Execute $la.Execute -Argument $la.Argument
        $trigger = New-ScheduledTaskTrigger -Once -At (Get-Date).AddMinutes(1) -RepetitionInterval (New-TimeSpan -Minutes 5)
        $settings = New-ScheduledTaskSettingsSet -MultipleInstances IgnoreNew -ExecutionTimeLimit ([TimeSpan]::Zero) -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -StartWhenAvailable
        Register-ScheduledTask -TaskName $TaskName -Action $action -Trigger $trigger -Settings $settings -Description "Keeps the wowgold collection running (github.com/$Repo)" -Force | Out-Null
        Start-ScheduledTask -TaskName $TaskName
        Start-Sleep -Seconds 8
        Write-Host ""
        Write-Host "Done. The heartbeat is running and starts again by itself after you sign in." -ForegroundColor Green
        Write-Host "Its log:"
        if (Test-Path (Join-Path $Dir "heartbeat.log")) { Get-Content (Join-Path $Dir "heartbeat.log") -Tail 5 }
        Write-Host ""
        Write-Host "Check any time:   Get-Content `$env:LOCALAPPDATA\WowGold\heartbeat.log -Tail 10"
    }
}
