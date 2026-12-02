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
#
# Written for the Windows PowerShell 5.1 every Windows 10/11 has (no PowerShell 7 syntax), and plain ASCII: 5.1 reads
# a script without a byte order mark in the PC's own code page. tests/test_uploaders.py runs it under pwsh
# against a stand-in for GitHub ($Api).
param([switch]$Once, [string]$Api = "https://api.github.com", [int]$Pause = 60)

$ErrorActionPreference = "Stop"
# add TLS 1.2 (5.1 may offer only 1.0/1.1, which GitHub refuses) without dropping 1.3 where Windows has it
[Net.ServicePointManager]::SecurityProtocol = [Net.ServicePointManager]::SecurityProtocol -bor [Net.SecurityProtocolType]::Tls12

$Repo = "poetac/wowgold"
$Dir = Join-Path $env:LOCALAPPDATA "WowGold"
$Log = Join-Path $Dir "heartbeat.log"
$TokenFile = Join-Path $Dir "token.xml"
$Jobs = @(
    @{ Name = "collect-tick"; Workflow = "collect.yml"; Every = 840 },
    @{ Name = "nixxle-tick"; Workflow = "discord.yml"; Every = 270 }
)

# Never throws: a log held open by an editor or antivirus used to escape the loop's catch (which logs too) and end
# the heartbeat until the next sign-in.
function Write-Log([string]$Text) {
    try {
        $line = "{0}  {1}" -f (Get-Date).ToString("yyyy-MM-dd HH:mm:ss"), $Text
        Add-Content -Path $Log -Value $line
        if ((Get-Item $Log).Length -gt 1MB) {
            Get-Content $Log -Tail 2000 | Set-Content "$Log.tmp"
            Move-Item "$Log.tmp" $Log -Force
        }
    } catch { }
}

# Every request has a deadline: PowerShell 7 waits forever by default, and a hung request would hold the loop (and
# its one-copy lock) for good.
$Timeout = 60

function Get-Headers {
    $secure = Import-Clixml -Path $TokenFile
    $token = (New-Object System.Net.NetworkCredential("", $secure)).Password
    return @{ Authorization = "Bearer $token"; Accept = "application/vnd.github+json"; "User-Agent" = "wowgold-heartbeat" }
}

function Get-SecondsSinceLastRun($Headers, [string]$Workflow) {
    $uri = "$Api/repos/$Repo/actions/workflows/$Workflow/runs?per_page=1"
    $r = Invoke-RestMethod -Uri $uri -Headers $Headers -Method Get -TimeoutSec $Timeout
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
    # (source "pc" titles the run "... from the PC": the health check counts it as one of the owner's ticks)
    $body = '{"ref":"main","inputs":{"source":"pc"}}'
    Invoke-RestMethod -Uri "$Api/repos/$Repo/actions/workflows/$Workflow/dispatches" -Headers $Headers -Method Post -Body $body -ContentType "application/json" -TimeoutSec $Timeout | Out-Null
}

if (-not (Test-Path $TokenFile)) { throw "No token saved in $TokenFile. Run the installer first (windows/README.md)." }

# one copy at a time: the scheduled task starts this script every few minutes in case it ever stopped
$mutex = New-Object System.Threading.Mutex($false, "WowGoldHeartbeat")
$mine = $false
# (a copy that was killed leaves the lock "abandoned": WaitOne hands it over with an exception, which used to end
# this copy too, under $ErrorActionPreference = Stop)
try { $mine = $mutex.WaitOne(0) } catch [System.Threading.AbandonedMutexException] { $mine = $true }
if (-not $mine) { exit 0 }

# The HTTP status of a failed request (0 when there was no answer): 5.1 and 7 wrap it differently.
function Get-HttpStatus($Err) {
    try {
        $r = $Err.Exception.Response
        if ($r -and $r.StatusCode) { return [int]$r.StatusCode }
    } catch { }
    return 0
}

# This copy's own file, to notice a re-install: the scheduled task's next start runs the new version only once
# this one has stopped (one copy at a time), and this loop used to run the old code until the next sign-in.
function Get-SelfStamp {
    try { $f = Get-Item -LiteralPath $PSCommandPath; return "{0}/{1}" -f $f.Length, $f.LastWriteTimeUtc.Ticks } catch { return "" }
}
$selfStamp = Get-SelfStamp

Write-Log "heartbeat started"
$lastSent = @{}
$fails = 0
$refused = $false
$waitUntil = [DateTime]::MinValue
while ($true) {
    # Uninstalled (the folder or the token removed): stop, instead of failing every minute until the next sign-in.
    if (-not (Test-Path -LiteralPath $TokenFile)) { Write-Log "no token any more (uninstalled?): stopping"; break }
    if ($selfStamp -and (Get-SelfStamp) -ne $selfStamp) {
        Write-Log "a new version was installed: stopping, the scheduled task starts it within 5 minutes"; break
    }
    # Times in UTC: the PC's clock going back an hour in the autumn (daylight saving) made the last tick look like
    # it was in the future, and nothing was sent for that hour.
    if ([DateTime]::UtcNow -ge $waitUntil) {
        try {
            $h = Get-Headers
            foreach ($j in $Jobs) {
                $since = 999999
                try { $since = Get-SecondsSinceLastRun $h $j.Workflow } catch { $since = 999999 }
                if ($lastSent.ContainsKey($j.Name)) {
                    $mine = [int]([DateTime]::UtcNow - $lastSent[$j.Name]).TotalSeconds
                    if ($mine -ge 0 -and $mine -lt $since) { $since = $mine }
                }
                if ($since -ge $j.Every) {
                    Send-Tick $h $j.Workflow
                    $lastSent[$j.Name] = [DateTime]::UtcNow
                    Write-Log ("sent {0} (the last run started {1} s ago)" -f $j.Name, $since)
                }
            }
            $fails = 0
            if ($refused) { Write-Log "GitHub takes the token again"; $refused = $false }
        } catch {
            $status = Get-HttpStatus $_
            # a 403 is also GitHub's answer to a secondary rate limit: that one is a pause, not a refused token
            $rateLimited = ($status -eq 403) -and (("{0} {1}" -f $_.ErrorDetails.Message, $_.Exception.Message) -match 'rate limit')
            if (($status -in 401, 403, 404) -and -not $rateLimited) {
                # A deleted or expired token (a fine-grained token lasts at most a year) is refused for good: asking
                # every minute only fills the log, and GitHub can lock out an address that keeps failing to sign in.
                if (-not $refused) {
                    Write-Log ("GitHub refused the token (HTTP {0}): it was deleted, has expired, or lacks 'Actions: Read and write' on {1}. Make a new one and run the installer again (windows/README.md). Trying again once an hour." -f $status, $Repo)
                }
                $refused = $true
                $waitUntil = [DateTime]::UtcNow.AddHours(1)
            } else {
                $fails++
                if ($fails -le 3 -or ($fails % 30) -eq 0) { Write-Log ("error: " + $_.Exception.Message) }
            }
        }
    }
    if ($Once) { break }
    Start-Sleep -Seconds $Pause
}
