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
param([switch]$Install, [switch]$Uninstall, [string]$WowDir = "")

$ErrorActionPreference = "Stop"
$Home_ = Join-Path $env:LOCALAPPDATA "GoblinScout"
$Conf = Join-Path $Home_ "config.json"
$State = Join-Path $Home_ "state"
$Log = Join-Path $Home_ "upload.log"
$Task = "Goblin Scout upload"
New-Item -ItemType Directory -Force -Path $State | Out-Null

function Log($m) { Add-Content -Path $Log -Value ("{0} {1}" -f (Get-Date).ToUniversalTime().ToString("yyyy-MM-ddTHH:mm:ssZ"), $m) }

if ($Uninstall) {
  Unregister-ScheduledTask -TaskName $Task -Confirm:$false -ErrorAction SilentlyContinue
  Write-Host "Stopped. Delete $Home_ to forget the upload link."
  exit 0
}

if ($Install) {
  if (-not $WowDir) {
    foreach ($c in @("C:\Program Files (x86)\World of Warcraft\_forever_", "C:\Program Files\World of Warcraft\_forever_")) {
      if (Test-Path (Join-Path $c "Interface")) { $WowDir = $c; break }
    }
  }
  if (-not $WowDir) { $WowDir = Read-Host "Where is your World of Warcraft _forever_ folder?" }
  if (-not (Test-Path (Join-Path $WowDir "Interface"))) { throw "No Interface folder in $WowDir: is that the _forever_ folder?" }
  $src = Join-Path $PSScriptRoot "..\..\addon\WowGoldScout"
  if (-not (Test-Path (Join-Path $src "Scout.lua"))) { throw "Run this from the unzipped wowgold folder (addon\WowGoldScout is missing)." }
  $dst = Join-Path $WowDir "Interface\AddOns\WowGoldScout"
  New-Item -ItemType Directory -Force -Path $dst | Out-Null
  Copy-Item -Path (Join-Path $src "*") -Destination $dst -Force
  Write-Host "Goblin Scout installed in $dst"
  $sec = Read-Host "Paste the upload link the owner sent you (it starts with https://discord.com/api/webhooks/)" -AsSecureString
  $url = [Runtime.InteropServices.Marshal]::PtrToStringAuto([Runtime.InteropServices.Marshal]::SecureStringToBSTR($sec))
  if ($url -notmatch '^https://(discord|discordapp)\.com/api/webhooks/\d+/[\w-]+$') { throw "That doesn't look like a Discord webhook link." }
  @{ wow_dir = $WowDir; webhook_url = $url } | ConvertTo-Json | Set-Content -Path $Conf -Encoding UTF8
  icacls $Conf /inheritance:r /grant:r "$($env:USERNAME):(R,W)" | Out-Null
  Copy-Item -Path $PSCommandPath -Destination (Join-Path $Home_ "scout-upload.ps1") -Force
  $action = New-ScheduledTaskAction -Execute "powershell.exe" -Argument ("-NoProfile -WindowStyle Hidden -ExecutionPolicy Bypass -File `"{0}`"" -f (Join-Path $Home_ "scout-upload.ps1"))
  $trigger = New-ScheduledTaskTrigger -Once -At (Get-Date) -RepetitionInterval (New-TimeSpan -Minutes 10)
  Register-ScheduledTask -TaskName $Task -Action $action -Trigger $trigger -Force | Out-Null
  Write-Host "Done. Visit the auction house; the next /reload or logout saves what you saw, and it is sent within 10 minutes."
  Write-Host "Check: Get-Content $Log -Tail 5. In game: /scout shows what it holds."
  exit 0
}

if (-not (Test-Path $Conf)) { Log "no upload link: run with -Install"; exit 0 }
$cfg = Get-Content $Conf -Raw | ConvertFrom-Json
# The link goes to curl in a file only this user can read, never on the command line.
$k = New-TemporaryFile
try {
  Set-Content -Path $k -Value ('url = "{0}?wait=true"' -f $cfg.webhook_url) -Encoding ASCII
  $files = Get-ChildItem -Path (Join-Path $cfg.wow_dir "WTF\Account\*\SavedVariables\WowGoldScout.lua") -ErrorAction SilentlyContinue
  foreach ($f in $files) {
    $key = (Get-FileHash -InputStream ([IO.MemoryStream]::new([Text.Encoding]::UTF8.GetBytes($f.FullName))) -Algorithm SHA1).Hash.Substring(0, 12)
    $sum = (Get-FileHash -Path $f.FullName -Algorithm SHA1).Hash
    $stamp = Join-Path $State "$key.sha"
    if ((Test-Path $stamp) -and ((Get-Content $stamp -Raw).Trim() -eq $sum)) { continue }
    if ($f.Length -gt 9000000) { Log "file too large for Discord ($($f.Length) bytes)"; continue }
    $code = & curl.exe -sS -K $k -o NUL -w "%{http_code}" --max-time 120 `
      -F ("files[0]=@{0};filename=WowGoldScout.lua;type=text/plain" -f $f.FullName)
    if ($code -eq "200" -or $code -eq "204") { Set-Content -Path $stamp -Value $sum; Log "sent ($($f.Length) bytes)" }
    else { Log "upload failed: HTTP $code" }
  }
} finally { Remove-Item -Force $k -ErrorAction SilentlyContinue }
