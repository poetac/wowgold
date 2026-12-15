# WowGold sync for Windows: the Mac sync (mac/wowgold-sync.sh) for a PC the game runs on. A scheduled task runs it
# every 5 minutes (windows/install-sync.ps1 sets that up):
#  1. uploads WowGold.lua (the addon's SavedVariables) for every WoW account to the sync repository (SYNC_REPO, the
#     private poetac/wowgold-sync once it is set up: docs/SYNC_REPO.md; until then the public repo's data branch)
#  1d. uploads WowGoldScout.lua (Goblin Scout: auction house prices seen in game, bug reports) next to it
#  1e. uploads Accountant_Classic.lua (gold by kind and minutes online; GUID lines left out) next to it
#  1a. asks GitHub to analyze a new upload (a push to the data branch starts no workflow)
#  1b. uploads Auctionator.lua (its price history and your posts) at most every 6 hours, as a release asset
#  2. downloads the latest addon data file (prices, forecasts, targets, today's plan) into the addon folder
#  3. once a week, keeps a copy of the newest data backup bundle (derived-*.bundle) in backups\ beside this script
# The collect / Nixxle heartbeat is not here: windows/wowgold-heartbeat.ps1 does that on a PC (windows/README.md).
#
# Files: %LOCALAPPDATA%\WowGold\sync\ (this script, config.json, sync.log, state\, backups\). The tokens are saved
# encrypted for this Windows user (Export-Clixml):
#   sync\token.xml   uploads: a fine-grained token with Contents: Read and write on the sync repository
#   token.xml        (the heartbeat's, one folder up) Actions: Read and write on REPO: when it is there, an upload is
#                    analyzed through a workflow_dispatch with it; without it, through a repository_dispatch with the
#                    uploads token (which needs Contents: write on REPO, as the Mac's does).
# Save or replace the uploads token:  powershell -ExecutionPolicy Bypass -File wowgold-sync.ps1 -SetToken
#
# Written for the Windows PowerShell 5.1 every Windows 10/11 has (no PowerShell 7 syntax), and plain ASCII: 5.1 reads
# a script without a byte order mark in the PC's own code page. tests/test_windows_sync.py runs it against a
# stand-in for GitHub ($Api, $Uploads, $Web).
param([switch]$SetToken, [string]$SyncHome = "", [string]$Api = "https://api.github.com",
      [string]$Uploads = "https://uploads.github.com", [string]$Web = "https://github.com")

$ErrorActionPreference = "Stop"
# add TLS 1.2 (5.1 may offer only 1.0/1.1, which GitHub refuses) without dropping 1.3 where Windows has it
[Net.ServicePointManager]::SecurityProtocol = [Net.ServicePointManager]::SecurityProtocol -bor [Net.SecurityProtocolType]::Tls12
# 5.1 draws a progress bar for every download, which makes a big one many times slower
$ProgressPreference = "SilentlyContinue"

if (-not $SyncHome) { $SyncHome = Join-Path (Join-Path $env:LOCALAPPDATA "WowGold") "sync" }
$Conf = Join-Path $SyncHome "config.json"
$State = Join-Path $SyncHome "state"
$Log = Join-Path $SyncHome "sync.log"
$TokenFile = Join-Path $SyncHome "token.xml"
$DispatchTokenFile = Join-Path (Split-Path -Parent $SyncHome) "token.xml"
$Settle = 2
if ("$env:SETTLE" -match '^[0-9]+$') { $Settle = [int]$env:SETTLE }

# Never throws: a log held open by an editor or antivirus must not end the run.
function Write-Log([string]$Text) {
    try {
        $line = "{0}  {1}" -f [DateTime]::UtcNow.ToString("yyyy-MM-ddTHH:mm:ssZ"), $Text
        Add-Content -LiteralPath $Log -Value $line
        if ((Get-Item -LiteralPath $Log).Length -gt 1MB) {
            Get-Content -LiteralPath $Log -Tail 2000 | Set-Content -LiteralPath "$Log.tmp"
            Move-Item -LiteralPath "$Log.tmp" -Destination $Log -Force
        }
    } catch { }
}

function Read-Config {
    $c = @{ wow_dir = ""; repo = "poetac/wowgold"; sync_repo = ""; data_url = "https://poetac.github.io/wowgold/addon/WowGold_Data.lua" }
    if (Test-Path -LiteralPath $Conf) {
        $j = Get-Content -Raw -LiteralPath $Conf | ConvertFrom-Json
        foreach ($k in @($c.Keys)) { if ($j.$k) { $c[$k] = [string]$j.$k } }
    }
    if (-not $c.sync_repo) { $c.sync_repo = $c.repo }
    return $c
}

function Read-Token([string]$Path) {
    if (-not (Test-Path -LiteralPath $Path)) { return "" }
    try {
        $secure = Import-Clixml -LiteralPath $Path
        return (New-Object System.Net.NetworkCredential("", $secure)).Password
    } catch { return "" }
}

# The HTTP status of a failed request (0 when there was no answer): 5.1 and 7 wrap it differently.
function Get-HttpStatus($Err) {
    try {
        $r = $Err.Exception.Response
        if ($r -and $r.StatusCode) { return [int]$r.StatusCode }
    } catch { }
    return 0
}

# One request. Never throws: returns @{ Status = <HTTP status, 0 = no answer>; Content = <text> }. The token goes in
# a header (never on a command line), and every request has a deadline.
function Invoke-Http([string]$Method, [string]$Uri, $Body = $null, [string]$Auth = "", [string]$ContentType = "application/json",
                     [string]$InFile = "", [string]$OutFile = "", [int]$Timeout = 120) {
    $h = @{ Accept = "application/vnd.github+json" }
    if ($Auth) { $h["Authorization"] = "Bearer $Auth" }
    $p = @{ Uri = $Uri; Method = $Method; Headers = $h; UseBasicParsing = $true; TimeoutSec = $Timeout; UserAgent = "wowgold-sync" }
    if ($null -ne $Body) { $p["Body"] = $Body; $p["ContentType"] = $ContentType }
    if ($InFile) { $p["InFile"] = $InFile; $p["ContentType"] = $ContentType }
    if ($OutFile) { $p["OutFile"] = $OutFile; $p["PassThru"] = $true }
    try {
        $r = Invoke-WebRequest @p
        $text = ""
        if (-not $OutFile) {
            $text = $r.Content
            if ($text -is [byte[]]) { $text = [Text.Encoding]::UTF8.GetString($text) }
        }
        return @{ Status = [int]$r.StatusCode; Content = [string]$text }
    } catch {
        $msg = ""
        try { $msg = [string]$_.ErrorDetails.Message } catch { }
        return @{ Status = (Get-HttpStatus $_); Content = $msg }
    }
}

function ConvertFrom-JsonSafe([string]$Text) {
    try { return ($Text | ConvertFrom-Json) } catch { return $null }
}

function Get-Sha1([string]$Path) { return (Get-FileHash -LiteralPath $Path -Algorithm SHA1).Hash.ToLower() }

function Get-TextSha1([string]$Text) {
    $sha = [Security.Cryptography.SHA1]::Create()
    $bytes = $sha.ComputeHash([Text.Encoding]::UTF8.GetBytes($Text))
    return (($bytes | ForEach-Object { $_.ToString("x2") }) -join "")
}

function Get-Now { return [DateTimeOffset]::UtcNow.ToUnixTimeSeconds() }

# Seconds since the time stamped in a state file. Missing, garbled, or ahead of the clock: a very long time ago, so
# a throttle never holds until the clock catches up.
function Get-Age([string]$Name) {
    $f = Join-Path $State $Name
    $now = Get-Now
    $last = ""
    try { $last = ([string](Get-Content -Raw -LiteralPath $f)).Trim() } catch { }
    if ($last -notmatch '^[0-9]+$') { return 999999999 }
    $t = [int64]$last
    if ($t -gt $now) { return 999999999 }
    return [int64]($now - $t)
}

function Set-Stamp([string]$Name, [string]$Value) { Set-Content -LiteralPath (Join-Path $State $Name) -Value $Value -Encoding ASCII }
function Get-Stamp([string]$Name) {
    $f = Join-Path $State $Name
    if (-not (Test-Path -LiteralPath $f)) { return "" }
    try { return ([string](Get-Content -Raw -LiteralPath $f)).Trim() } catch { return "" }
}
function Remove-Stamp([string]$Name) {
    if ($Name) { Remove-Item -LiteralPath (Join-Path $State $Name) -Force -ErrorAction SilentlyContinue }
}

# ---------------------------------------------------------------------------------------------- -SetToken
if ($SetToken) {
    New-Item -ItemType Directory -Force -Path $SyncHome | Out-Null
    $cfg = Read-Config
    Write-Host "Paste the GitHub token for the sync (Contents: Read and write on $($cfg.sync_repo)) and press Enter."
    Write-Host "Nothing shows while you paste. It is saved encrypted for your Windows user only."
    $secure = Read-Host -Prompt "Token" -AsSecureString
    # (a pasted token can carry a space or line end; saved trimmed so the sync sends exactly what GitHub issued)
    $token = (New-Object System.Net.NetworkCredential("", $secure)).Password.Trim()
    if (-not $token) { Write-Host "Nothing pasted: the token is unchanged."; exit 1 }
    ConvertTo-SecureString $token -AsPlainText -Force | Export-Clixml -Path $TokenFile
    New-Item -ItemType Directory -Force -Path $State | Out-Null
    Remove-Stamp "token-refused"
    Remove-Stamp "no-token"
    $r = Invoke-Http GET "$Api/repos/$($cfg.sync_repo)" -Auth $token -Timeout 60
    if ($r.Status -eq 200) {
        Write-Host "Saved. GitHub takes it: the next run (within 5 minutes) uploads." -ForegroundColor Green
    } elseif ($r.Status -eq 0) {
        Write-Host "Saved. GitHub could not be reached to test it; the sync tries it when the network is back."
    } else {
        Write-Host ("Saved, but GitHub refused it (HTTP {0}): it must be a fine-grained token for {1} with 'Contents: Read and write'." -f $r.Status, $cfg.sync_repo) -ForegroundColor Red
        exit 1
    }
    exit 0
}

# ---------------------------------------------------------------------------------------------- the run
if (-not (Test-Path -LiteralPath $Conf)) { throw "No config in $Conf. Run windows\install-sync.ps1 first (windows/README.md)." }
$cfg = Read-Config
$WowDir = $cfg.wow_dir
$Repo = $cfg.repo
$SyncRepo = $cfg.sync_repo
$Branch = "main"
if ($SyncRepo -eq $Repo) { $Branch = "data" }
$DataUrl = $cfg.data_url

# One run at a time: a run by hand can meet the scheduled one, and two runs would race on the aliases and upload
# twice. (A copy that was killed leaves the lock "abandoned": WaitOne hands it over with an exception.)
$mutex = New-Object System.Threading.Mutex($false, "WowGoldSync")
$mine = $false
try { $mine = $mutex.WaitOne(0) } catch [System.Threading.AbandonedMutexException] { $mine = $true }
if (-not $mine) { exit 0 }

New-Item -ItemType Directory -Force -Path $State | Out-Null
# Every temporary file of a run lives in one private folder, removed however the run ends; a run that was killed
# leaves its folder, which the next run clears.
Get-ChildItem -LiteralPath $State -Directory -Filter "run.*" -ErrorAction SilentlyContinue | ForEach-Object {
    Remove-Item -LiteralPath $_.FullName -Recurse -Force -ErrorAction SilentlyContinue
}
$Work = Join-Path $State ("run." + [IO.Path]::GetRandomFileName())
New-Item -ItemType Directory -Force -Path $Work | Out-Null

# The game writes a SavedVariables file at logout and /reload: the run can meet it half written. A snapshot is a copy
# taken, then checked after $Settle seconds: returned only if the file did not change meanwhile and ends like a whole
# SavedVariables file (its last line closes a top-level table, "}", or is a one-line "Name = value"). A stable file
# that ends some other way is sent when a later run finds it unchanged (a check that delays, never one that blocks).
function Get-Snapshot([string]$File) {
    $copy = Join-Path $Work ([IO.Path]::GetRandomFileName())
    try { Copy-Item -LiteralPath $File -Destination $copy -Force } catch { return $null }
    if ($Settle -gt 0) { Start-Sleep -Seconds $Settle }
    $now = ""
    try { $now = Get-Sha1 $File } catch { }
    if ($now -ne (Get-Sha1 $copy)) { Write-Log ("{0} is being written; next run" -f (Split-Path -Leaf $File)); return $null }
    $last = ""
    foreach ($l in ([IO.File]::ReadAllText($copy)).Split("`n")) { if ($l.Trim().Length -gt 0) { $last = $l.TrimEnd("`r") } }
    $ok = $false
    if ($last -eq "}") { $ok = $true }
    elseif ($last.EndsWith(",") -or $last.EndsWith("{")) { $ok = $false }
    elseif ($last -cmatch '^[A-Za-z_].* = ') { $ok = $true }
    $key = "odd." + (Get-TextSha1 $File).Substring(0, 12)
    if (-not $ok) {
        $sum = Get-Sha1 $copy
        if ((Get-Stamp $key) -ne $sum) {
            Set-Stamp $key $sum
            Write-Log ("{0} looks cut short; next run" -f (Split-Path -Leaf $File))
            return $null
        }
    }
    Remove-Stamp $key
    return $copy
}

# Each WoW account folder gets a random alias, kept only on this PC (state\aliases.tsv): the folder's name (your
# account name) never leaves the PC, and an alias can't be turned back into it.
$Aliases = Join-Path $State "aliases.tsv"
function Get-Alias([string]$Account) {
    if (Test-Path -LiteralPath $Aliases) {
        foreach ($l in [IO.File]::ReadAllLines($Aliases, [Text.Encoding]::UTF8)) {
            $parts = $l.Split("`t")
            if ($parts.Count -ge 2 -and $parts[0] -ceq $Account) { return $parts[1] }
        }
    }
    $b = New-Object byte[] 4
    [Security.Cryptography.RandomNumberGenerator]::Create().GetBytes($b)
    $a = "acct-" + (($b | ForEach-Object { $_.ToString("x2") }) -join "")
    # (.NET, not Add-Content: 5.1 would start the file with a byte order mark)
    [IO.File]::AppendAllText($Aliases, ("{0}`t{1}`n" -f $Account, $a), (New-Object Text.UTF8Encoding($false)))
    return $a
}

function Get-Accounts([string]$FileName) {
    $root = Join-Path $WowDir "WTF\Account"
    if (-not (Test-Path -LiteralPath $root)) { return @() }
    $out = @()
    foreach ($d in Get-ChildItem -LiteralPath $root -Directory) {
        $f = Join-Path (Join-Path $d.FullName "SavedVariables") $FileName
        if (Test-Path -LiteralPath $f) { $out += New-Object PSObject -Property @{ Name = $d.Name; Path = $f } }
    }
    return $out
}

# Commits made by this script carry a neutral name instead of the GitHub account's (the repo is public).
$Identity = '"committer":{"name":"Goblin Ledger sync","email":"goblin-ledger-sync@users.noreply.github.com"},"author":{"name":"Goblin Ledger sync","email":"goblin-ledger-sync@users.noreply.github.com"}'

function Send-File([string]$File, [string]$Path) {
    $uri = "$Api/repos/$SyncRepo/contents/$Path"
    $r = Invoke-Http GET "${uri}?ref=$Branch" -Auth $Token
    $sha = ""
    if ($r.Status -eq 200) { $j = ConvertFrom-JsonSafe $r.Content; if ($j -and $j.sha) { $sha = [string]$j.sha } }
    $b64 = [Convert]::ToBase64String([IO.File]::ReadAllBytes($File))
    $json = '{"message":"sync: ' + $Path + '","branch":"' + $Branch + '",' + $Identity + ',"content":"' + $b64 + '"'
    if ($sha) { $json += ',"sha":"' + $sha + '"' }
    $json += '}'
    $r = Invoke-Http PUT $uri -Body ([Text.Encoding]::ASCII.GetBytes($json)) -Auth $Token
    if ($r.Status -eq 200 -or $r.Status -eq 201) { return $true }
    Write-Log ("upload {0} failed: HTTP {1}" -f $Path, $r.Status)
    return $false
}

# Asks GitHub to analyze the uploads: with the heartbeat's token (Actions: write) a workflow_dispatch, with the
# uploads token a repository_dispatch (which needs Contents: write on REPO). Returns the HTTP status (204 = started).
function Start-Analysis {
    if ($DToken) {
        # (source "pc" titles the run "... from the PC": the health check tells the PC's runs from the others)
        $r = Invoke-Http POST "$Api/repos/$Repo/actions/workflows/collect.yml/dispatches" -Auth $DToken `
            -Body ([Text.Encoding]::ASCII.GetBytes('{"ref":"main","inputs":{"source":"pc"}}'))
    } else {
        $r = Invoke-Http POST "$Api/repos/$Repo/dispatches" -Auth $Token -Body ([Text.Encoding]::ASCII.GetBytes('{"event_type":"addon-sync"}'))
    }
    return $r.Status
}

# ---- 1b's release: Auctionator.lua (~4 MB, changes with every scan) replaces an asset of the "sync-auctionator"
# release instead of adding commits to the data branch.
$AucTag = "sync-auctionator"
function Get-Release {
    $r = Invoke-Http GET "$Api/repos/$SyncRepo/releases/tags/$AucTag" -Auth $Token
    if ($r.Status -eq 404) {
        $b = '{"tag_name":"' + $AucTag + '","target_commitish":"' + $Branch + '","name":"Auctionator sync","prerelease":true,"body":"The latest Auctionator.lua for each WoW account, replaced by the Mac and PC syncs and imported by the collect workflow."}'
        $r = Invoke-Http POST "$Api/repos/$SyncRepo/releases" -Auth $Token -Body ([Text.Encoding]::ASCII.GetBytes($b))
    }
    if ($r.Status -ne 200 -and $r.Status -ne 201) { return $null }
    return (ConvertFrom-JsonSafe $r.Content)
}
function Find-Asset($Release, [string]$Name) {
    foreach ($a in @($Release.assets)) { if ($a -and $a.name -ceq $Name) { return [string]$a.id } }
    return ""
}

# Replaces the account's asset without a gap: the new file goes up under a staging name first (one the collect
# workflow's 'Auctionator-*.lua' doesn't fetch), and only once it is there is the old asset deleted and the new one
# renamed into its place.
function Send-Asset([string]$File, [string]$Name) {
    $rel = Get-Release
    if (-not $rel -or -not $rel.id) { Write-Log "auctionator: could not find or create release $AucTag"; return $false }
    $stage = "incoming-$Name"
    $old = Find-Asset $rel $stage
    if ($old) { $null = Invoke-Http DELETE "$Api/repos/$SyncRepo/releases/assets/$old" -Auth $Token }
    $r = Invoke-Http POST "$Uploads/repos/$SyncRepo/releases/$($rel.id)/assets?name=$stage" -Auth $Token -InFile $File `
        -ContentType "application/octet-stream" -Timeout 600
    $nid = ""
    if ($r.Status -eq 201) { $j = ConvertFrom-JsonSafe $r.Content; if ($j -and $j.id) { $nid = [string]$j.id } }
    if (-not $nid) { Write-Log ("auctionator upload failed: HTTP {0} (the last upload stays in place)" -f $r.Status); return $false }
    $aid = Find-Asset $rel $Name
    if ($aid) {
        $r = Invoke-Http DELETE "$Api/repos/$SyncRepo/releases/assets/$aid" -Auth $Token
        if ($r.Status -ne 204 -and $r.Status -ne 404) {
            Write-Log ("auctionator: could not replace the old upload (HTTP {0}); it stays in place, the next run tries again" -f $r.Status)
            return $false
        }
    }
    $r = Invoke-Http PATCH "$Api/repos/$SyncRepo/releases/assets/$nid" -Auth $Token -Body ([Text.Encoding]::ASCII.GetBytes('{"name":"' + $Name + '"}'))
    if ($r.Status -ne 200) { Write-Log ("auctionator: could not rename the new upload (HTTP {0}); the next run tries again" -f $r.Status); return $false }
    return $true
}

# True only for the generated shape: comment lines, then ONE line `WowGoldDataRaw = [==[json]==]` whose closing
# bracket appears once, at its end, so a tampered file can't carry code into the game. The game's Lua 5.1 ends a
# short comment at a carriage return as well as a newline, and `--[[` opens a long comment that code can follow, so
# a "comment line" could hide code: no CR or NUL anywhere, and no comment line starting `--[`. The same rules as the
# Mac sync's inert() and site.addon_file_is_inert.
function Test-Inert([byte[]]$Bytes) {
    if ([Array]::IndexOf($Bytes, [byte]0) -ge 0 -or [Array]::IndexOf($Bytes, [byte]13) -ge 0) { return $false }
    $text = [Text.Encoding]::GetEncoding(28591).GetString($Bytes)     # byte for byte
    $n = 0
    foreach ($line in $text.Split("`n")) {
        if ($line.StartsWith("--", [StringComparison]::Ordinal)) {
            if ($line.Length -ge 3 -and $line[2] -eq [char]'[') { return $false }
            continue
        }
        if ($line.Trim(" `t".ToCharArray()).Length -eq 0) { continue }
        $n++
        if ($n -gt 1 -or -not $line.StartsWith("WowGoldDataRaw = [", [StringComparison]::Ordinal)) { return $false }
        $rest = $line.Substring(18)
        $eq = ""
        while ($rest.StartsWith("=", [StringComparison]::Ordinal)) { $eq += "="; $rest = $rest.Substring(1) }
        if (-not $rest.StartsWith("[", [StringComparison]::Ordinal) -or $eq -eq "") { return $false }
        $close = "]" + $eq + "]"
        $body = $rest.Substring(1)
        $k = $body.IndexOf($close, [StringComparison]::Ordinal)
        if ($k -lt 0 -or ($k + $close.Length) -ne $body.Length) { return $false }
    }
    return ($n -eq 1)
}

function Test-SameBytes([string]$A, [string]$B) {
    if (-not (Test-Path -LiteralPath $A) -or -not (Test-Path -LiteralPath $B)) { return $false }
    return ((Get-Sha1 $A) -eq (Get-Sha1 $B))
}

# git, quietly: 5.1 turns a native program's stderr into errors, which "Stop" would throw.
function Invoke-Git {
    $ErrorActionPreference = "Continue"
    try { $null = & git @args 2>&1 } catch { return $false }
    return ($LASTEXITCODE -eq 0)
}

# ---- 3. a copy of the newest data backup on this PC (docs/RECOVERY.md). The repository is public, so the release
# listing and the download need no token. The bundle comes into the run's folder, is checked (its size as GitHub
# reports it, a git bundle's header, and git's own checks where git is installed) and only then renamed into
# backups\, which keeps the newest $BackupKeep.
$BackupDir = Join-Path $SyncHome "backups"
$BackupKeep = 4
function Save-Backup {
    $r = Invoke-Http GET "$Api/repos/$Repo/releases?per_page=100"
    if ($r.Status -ne 200) { Write-Log ("backup copy: could not list the releases (HTTP {0}); trying again later" -f $r.Status); return $false }
    $rels = ConvertFrom-JsonSafe $r.Content
    $newest = ""; $url = ""; $size = [int64]0
    foreach ($rel in @($rels)) {
        if (-not $rel -or -not ([string]$rel.tag_name).StartsWith("backup-")) { continue }
        foreach ($a in @($rel.assets)) {
            if (-not $a) { continue }
            $name = [string]$a.name
            if ($name -notmatch '^derived-[0-9]{4}-[0-9]{2}-[0-9]{2}\.bundle$') { continue }
            if ($newest -and [string]::CompareOrdinal($name, $newest) -le 0) { continue }
            # only a download from this repository's releases, of a size GitHub states
            if ([string]$a.browser_download_url -cne "$Web/$Repo/releases/download/$($rel.tag_name)/$name") { continue }
            if ("$($a.size)" -notmatch '^[0-9]+$' -or [int64]$a.size -le 0) { continue }
            $newest = $name; $url = [string]$a.browser_download_url; $size = [int64]$a.size
        }
    }
    if (-not $newest) { Write-Log "backup copy: no backup bundle on the releases yet; trying again later"; return $false }
    $f = Join-Path $BackupDir $newest
    if ((Test-Path -LiteralPath $f) -and (Get-Item -LiteralPath $f).Length -eq $size) { return $true }
    New-Item -ItemType Directory -Force -Path $BackupDir | Out-Null
    $tmp = Join-Path $Work $newest
    $r = Invoke-Http GET $url -OutFile $tmp -Timeout 900
    if ($r.Status -ne 200 -or -not (Test-Path -LiteralPath $tmp)) { Write-Log "backup copy: the download of $newest failed; trying again later"; return $false }
    $got = (Get-Item -LiteralPath $tmp).Length
    if ($got -ne $size) { Write-Log "backup copy: $newest came with $got bytes, GitHub says $size; not kept"; return $false }
    $fs = [IO.File]::OpenRead($tmp)
    try { $hb = New-Object byte[] 16; $null = $fs.Read($hb, 0, 16) } finally { $fs.Close() }
    $head = [Text.Encoding]::ASCII.GetString($hb)
    if (-not ($head.StartsWith("# v2 git bundle") -or $head.StartsWith("# v3 git bundle"))) {
        Write-Log "backup copy: $newest is not a git bundle; not kept"; return $false
    }
    if (Get-Command git -ErrorAction SilentlyContinue) {
        $v = Join-Path $Work "verify.git"
        $ok = (Invoke-Git init -q --bare $v) -and (Invoke-Git -C $v bundle verify -q $tmp) -and
              (Invoke-Git -C $v -c transfer.fsckObjects=true fetch -q $tmp '+refs/*:refs/*')
        if (-not $ok) { Write-Log "backup copy: git refused $newest (bundle verify and fetch); not kept"; return $false }
    }
    Get-ChildItem -LiteralPath $BackupDir -Filter ".incoming-*" -Force -ErrorAction SilentlyContinue | Remove-Item -Force -ErrorAction SilentlyContinue
    try {
        Move-Item -LiteralPath $tmp -Destination (Join-Path $BackupDir ".incoming-$newest") -Force
        Move-Item -LiteralPath (Join-Path $BackupDir ".incoming-$newest") -Destination $f -Force
    } catch { Write-Log "backup copy: could not move $newest into $BackupDir"; return $false }
    $have = @(Get-ChildItem -LiteralPath $BackupDir -File | Where-Object { $_.Name -match '^derived-[0-9]{4}-[0-9]{2}-[0-9]{2}\.bundle$' } | Sort-Object Name)
    for ($i = 0; $i -lt ($have.Count - $BackupKeep); $i++) { Remove-Item -LiteralPath $have[$i].FullName -Force }
    Write-Log "backup copy: saved $newest ($size bytes) in $BackupDir (the newest $BackupKeep kept)"
    return $true
}

try {
    $Token = Read-Token $TokenFile
    $DToken = Read-Token $DispatchTokenFile

    # Offline (asleep, no network): one quick look instead of a dozen timed-out requests, and one log line when the
    # network goes away and one when it is back.
    $r = Invoke-Http GET "$Api/rate_limit" -Auth $Token -Timeout 20
    if ($r.Status -eq 0) {
        if (-not (Test-Path -LiteralPath (Join-Path $State "offline"))) { Write-Log "offline; skipping until the network is back" }
        Set-Stamp "offline" "1"
        exit 0
    }
    if (Test-Path -LiteralPath (Join-Path $State "offline")) { Remove-Stamp "offline"; Write-Log "online again" }

    # A token GitHub refuses (deleted, or expired: a fine-grained token lasts at most a year): one clear line, no
    # further calls with it while it is refused, and the public data file still comes.
    if ($Token -and $r.Status -eq 401) {
        if (-not (Test-Path -LiteralPath (Join-Path $State "token-refused"))) {
            Write-Log "GitHub refused the token (HTTP 401): it was deleted or has expired. Make a new one (docs/SETUP.md step 4) and save it with: powershell -ExecutionPolicy Bypass -File `"$PSCommandPath`" -SetToken   Until then nothing is uploaded; the addon data file still comes."
            Set-Stamp "token-refused" "1"
        }
        $Token = ""
    } elseif ($Token -and (Test-Path -LiteralPath (Join-Path $State "token-refused"))) {
        Remove-Stamp "token-refused"; Write-Log "GitHub takes the token again"
    }

    # ---- 1. upload changed SavedVariables
    $synced = $false
    if (-not $Token) {
        if (-not (Test-Path -LiteralPath (Join-Path $State "token-refused")) -and -not (Test-Path -LiteralPath (Join-Path $State "no-token"))) {
            Write-Log "no GitHub token saved (sync\token.xml); skipping uploads until there is one (-SetToken)"
            Set-Stamp "no-token" "1"
        }
    } else {
        Remove-Stamp "no-token"
        foreach ($acc in Get-Accounts "WowGold.lua") {
            $alias = Get-Alias $acc.Name
            $sum = Get-Sha1 $acc.Path
            if ((Get-Stamp "$alias.sha") -eq $sum) { continue }
            $snap = Get-Snapshot $acc.Path
            if (-not $snap) { continue }
            $sum = Get-Sha1 $snap
            if (Send-File $snap "sync/$alias/WowGold.lua") {
                Set-Stamp "$alias.sha" $sum
                $synced = $true
                Write-Log ("uploaded {0} ({1} bytes)" -f $alias, (Get-Item -LiteralPath $snap).Length)
            }
        }

        # ---- 1d. Goblin Scout's sightings, next to WowGold.lua. At most every 10 minutes: it changes with every search.
        $scoutEvery = 600
        if ("$env:SCOUT_EVERY" -match '^[0-9]+$') { $scoutEvery = [int]$env:SCOUT_EVERY }
        foreach ($acc in Get-Accounts "WowGoldScout.lua") {
            $alias = Get-Alias $acc.Name
            $sum = Get-Sha1 $acc.Path
            if ((Get-Stamp "$alias.scout.sha") -eq $sum) { continue }
            if ((Get-Age "$alias.scout.time") -lt $scoutEvery) { continue }
            $now = Get-Now
            $snap = Get-Snapshot $acc.Path
            if (-not $snap) { continue }
            $sum = Get-Sha1 $snap
            if (Send-File $snap "sync/$alias/WowGoldScout.lua") {
                Set-Stamp "$alias.scout.sha" $sum; Set-Stamp "$alias.scout.time" "$now"
                $synced = $true
                Write-Log ("uploaded Goblin Scout for {0} ({1} bytes)" -f $alias, (Get-Item -LiteralPath $snap).Length)
            }
        }

        # ---- 1e. Accountant Classic's ledger (gold by kind, minutes online by hour), next to WowGold.lua, for gold an
        # hour by activity (src/wowgold/rates.py). At most every 10 minutes. Its character GUID lines are left out.
        foreach ($acc in Get-Accounts "Accountant_Classic.lua") {
            $alias = Get-Alias $acc.Name
            $sum = Get-Sha1 $acc.Path
            if ((Get-Stamp "$alias.accountant.sha") -eq $sum) { continue }
            if ((Get-Age "$alias.accountant.time") -lt $scoutEvery) { continue }
            $now = Get-Now
            $snap = Get-Snapshot $acc.Path
            if (-not $snap) { continue }
            $sum = Get-Sha1 $snap
            $clean = [System.IO.Path]::GetTempFileName()
            [System.IO.File]::WriteAllLines($clean, [string[]](Get-Content -LiteralPath $snap -Encoding UTF8 |
                Where-Object { $_ -notmatch '\["guid"\] = ' }), (New-Object System.Text.UTF8Encoding($false)))
            if (Send-File $clean "sync/$alias/Accountant_Classic.lua") {
                Set-Stamp "$alias.accountant.sha" $sum; Set-Stamp "$alias.accountant.time" "$now"
                $synced = $true
                Write-Log ("uploaded Accountant Classic for {0} ({1} bytes)" -f $alias, (Get-Item -LiteralPath $clean).Length)
            }
            Remove-Item -LiteralPath $clean -ErrorAction SilentlyContinue
        }
    }

    # ---- 1a. ask GitHub to analyze the new upload. At most once every 10 minutes: a /reload burst writes the file
    # several times.
    if ($synced -and (Get-Age "dispatch.time") -ge 600) {
        $now = Get-Now
        $code = Start-Analysis
        if ($code -eq 204) {
            Set-Stamp "dispatch.time" "$now"; Write-Log "asked GitHub to analyze the sync"
            Remove-Stamp "dispatch-refused"
        } elseif ($code -eq 401 -and $DToken) {
            if (-not (Test-Path -LiteralPath (Join-Path $State "dispatch-refused"))) {
                Write-Log "GitHub refused the heartbeat's token (HTTP 401): make a new one and run the heartbeat installer again (windows/README.md)"
                Set-Stamp "dispatch-refused" "1"
            }
        } else { Write-Log "dispatch failed: HTTP $code" }
    }

    # ---- 1b. Auctionator's database, at most every 6 hours per account
    if ($Token) {
        $aucEvery = 21600
        if ("$env:AUC_EVERY" -match '^[0-9]+$') { $aucEvery = [int]$env:AUC_EVERY }
        foreach ($acc in Get-Accounts "Auctionator.lua") {
            $alias = Get-Alias $acc.Name
            $sum = Get-Sha1 $acc.Path
            if ((Get-Stamp "$alias.auctionator.sha") -eq $sum) { continue }
            if ((Get-Age "$alias.auctionator.time") -lt $aucEvery) { continue }
            $now = Get-Now
            $snap = Get-Snapshot $acc.Path
            if (-not $snap) { continue }
            $sum = Get-Sha1 $snap
            if (Send-Asset $snap "Auctionator-$alias.lua") {
                Set-Stamp "$alias.auctionator.sha" $sum; Set-Stamp "$alias.auctionator.time" "$now"
                Write-Log ("uploaded Auctionator for {0} ({1} bytes)" -f $alias, (Get-Item -LiteralPath $snap).Length)
            }
        }
    }

    # ---- 2. the addon data file. The game reads it at the next login or /reload.
    $addonDir = Join-Path $WowDir "Interface\AddOns\WowGold"
    if ($WowDir -and (Test-Path -LiteralPath $addonDir)) {
        $tmp = Join-Path $Work "WowGold_Data.lua"
        $r = @{ Status = 0 }
        # (a plain GET, safe to repeat: two retries over a passing GitHub Pages hiccup)
        for ($i = 0; $i -lt 3; $i++) {
            $r = Invoke-Http GET $DataUrl -OutFile $tmp -Timeout 60
            if ($r.Status -eq 200) { break }
            if ($i -lt 2) { Start-Sleep -Seconds 5 }
        }
        if ($r.Status -eq 200 -and (Test-Path -LiteralPath $tmp)) {
            $bytes = [IO.File]::ReadAllBytes($tmp)
            $head = [Text.Encoding]::GetEncoding(28591).GetString($bytes, 0, [Math]::Min(200, $bytes.Length))
            $dest = Join-Path $addonDir "WowGold_Data.lua"
            if ($head -match 'WowGoldData|Generated by wowgold' -and (Test-Inert $bytes)) {
                if (-not (Test-SameBytes $tmp $dest)) {
                    # next to it first, then renamed over it: the game never finds half a file
                    Copy-Item -LiteralPath $tmp -Destination "$dest.new" -Force
                    Move-Item -LiteralPath "$dest.new" -Destination $dest -Force
                    Write-Log ("updated addon data ({0} bytes)" -f $bytes.Length)
                }
            }
        }
    }

    # ---- 3. the weekly backup copy (tried again an hour after a failure; it runs last and never holds up the rest)
    if ("$env:BACKUP_COPY" -ne "0" -and (Get-Age "backup.time") -ge 604800 -and (Get-Age "backup.try") -ge 3600) {
        if (Save-Backup) { Set-Stamp "backup.time" "$(Get-Now)"; Remove-Stamp "backup.try" }
        else { Set-Stamp "backup.try" "$(Get-Now)" }
    }
} catch {
    Write-Log ("error: " + $_.Exception.Message)
} finally {
    Remove-Item -LiteralPath $Work -Recurse -Force -ErrorAction SilentlyContinue
    try { $mutex.ReleaseMutex() } catch { }
}
exit 0
