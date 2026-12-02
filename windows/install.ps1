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
        Invoke-RestMethod -Uri "https://api.github.com/repos/$Repo/dispatches" -Headers $h -Method Post -Body '{"event_type":"nixxle-tick"}' -ContentType "application/json" -TimeoutSec 60 | Out-Null
        Write-Host "     GitHub accepted it." -ForegroundColor Green
    } catch {
        $ok = $false
        Write-Host ("     GitHub refused the token: " + $_.Exception.Message) -ForegroundColor Red
        Write-Host "     It must be a fine-grained token for the repository $Repo with 'Contents: Read and write'."
        Write-Host "     Make a new one and run this installer again. Nothing was scheduled."
    }

    if ($ok) {
        Write-Host "4/4  Creating the scheduled task '$TaskName' ..."
        $arg = '-NoProfile -NonInteractive -WindowStyle Hidden -ExecutionPolicy Bypass -File "' + $Target + '"'
        $action = New-ScheduledTaskAction -Execute "powershell.exe" -Argument $arg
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
