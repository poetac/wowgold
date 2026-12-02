# WowGold heartbeat for Windows: keeps the collection running while the Mac sleeps.
#
# About once a minute it looks at when the two workflows of the repository last started and, when one is due,
# asks GitHub to start it (a workflow_dispatch, so its token needs only "Actions: Read and write": it can start the
# two workflows and nothing else, and can't change code or reach the repository's secrets):
#   collect.yml (prices)   about every 15 minutes
#   discord.yml (Nixxle)   about every 5 minutes
# Because it looks first, this PC and the Mac never double up.
#
# It reads nothing from the game and writes nothing outside its own folder (%LOCALAPPDATA%\WowGold).
# Install: see windows/README.md in the repository.
param([switch]$Once)

$ErrorActionPreference = "Stop"
[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12

$Repo = "poetac/wowgold"
$Dir = Join-Path $env:LOCALAPPDATA "WowGold"
$Log = Join-Path $Dir "heartbeat.log"
$TokenFile = Join-Path $Dir "token.xml"
$Jobs = @(
    @{ Name = "collect-tick"; Workflow = "collect.yml"; Every = 840 },
    @{ Name = "nixxle-tick"; Workflow = "discord.yml"; Every = 270 }
)

function Write-Log([string]$Text) {
    $line = "{0}  {1}" -f (Get-Date).ToString("yyyy-MM-dd HH:mm:ss"), $Text
    Add-Content -Path $Log -Value $line
    if ((Get-Item $Log).Length -gt 1MB) {
        Get-Content $Log -Tail 2000 | Set-Content "$Log.tmp"
        Move-Item "$Log.tmp" $Log -Force
    }
}

function Get-Headers {
    $secure = Import-Clixml -Path $TokenFile
    $token = (New-Object System.Net.NetworkCredential("", $secure)).Password
    return @{ Authorization = "Bearer $token"; Accept = "application/vnd.github+json"; "User-Agent" = "wowgold-heartbeat" }
}

function Get-SecondsSinceLastRun($Headers, [string]$Workflow) {
    $uri = "https://api.github.com/repos/$Repo/actions/workflows/$Workflow/runs?per_page=1"
    $r = Invoke-RestMethod -Uri $uri -Headers $Headers -Method Get
    if (-not $r.workflow_runs -or @($r.workflow_runs).Count -eq 0) { return 999999 }
    $v = @($r.workflow_runs)[0].created_at
    if ($v -is [datetime]) {
        $started = $v.ToUniversalTime()
    } else {
        $style = [Globalization.DateTimeStyles]::AssumeUniversal -bor [Globalization.DateTimeStyles]::AdjustToUniversal
        $started = [datetime]::Parse([string]$v, [Globalization.CultureInfo]::InvariantCulture, $style)
    }
    return [int]((Get-Date).ToUniversalTime() - $started).TotalSeconds
}

function Send-Tick($Headers, [string]$Workflow) {
    Invoke-RestMethod -Uri "https://api.github.com/repos/$Repo/actions/workflows/$Workflow/dispatches" -Headers $Headers -Method Post -Body '{"ref":"main"}' -ContentType "application/json" | Out-Null
}

if (-not (Test-Path $TokenFile)) { throw "No token saved in $TokenFile. Run the installer first (windows/README.md)." }

# one copy at a time: the scheduled task starts this script every few minutes in case it ever stopped
$mutex = New-Object System.Threading.Mutex($false, "WowGoldHeartbeat")
if (-not $mutex.WaitOne(0)) { exit 0 }

Write-Log "heartbeat started"
$lastSent = @{}
$fails = 0
while ($true) {
    try {
        $h = Get-Headers
        foreach ($j in $Jobs) {
            $since = 999999
            try { $since = Get-SecondsSinceLastRun $h $j.Workflow } catch { $since = 999999 }
            if ($lastSent.ContainsKey($j.Name)) {
                $mine = [int]((Get-Date) - $lastSent[$j.Name]).TotalSeconds
                if ($mine -lt $since) { $since = $mine }
            }
            if ($since -ge $j.Every) {
                Send-Tick $h $j.Workflow
                $lastSent[$j.Name] = Get-Date
                Write-Log ("sent {0} (the last run started {1} s ago)" -f $j.Name, $since)
            }
        }
        $fails = 0
    } catch {
        $fails++
        if ($fails -le 3 -or ($fails % 30) -eq 0) { Write-Log ("error: " + $_.Exception.Message) }
    }
    if ($Once) { break }
    Start-Sleep -Seconds 60
}
