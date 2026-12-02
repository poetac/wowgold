"""The uploaders that run on other computers: the friends' Goblin Scout uploaders (friends/mac/scout-upload.sh,
friends/windows/scout-upload.ps1) and the Windows heartbeat (windows/install.ps1, windows/wowgold-heartbeat.ps1).

Each runs for real against a local HTTP server standing in for Discord and GitHub, in a fake WoW folder whose path
has spaces in it, as tests/test_mac_sync.py does for the owner's Mac sync. The PowerShell tests need pwsh (PowerShell
7 on Linux) and are skipped without it; what PowerShell 7 can't show about the Windows PowerShell 5.1 the friends
have is checked from the scripts' syntax tree (test_windows_scripts_stay_powershell_5_compatible).
"""

from __future__ import annotations

import json
import os
import shutil
import stat
import subprocess
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
PWSH = shutil.which("pwsh")
needs_pwsh = pytest.mark.skipif(PWSH is None, reason="needs pwsh (PowerShell 7) to run the Windows scripts")
WEBHOOK_PATH = "/api/webhooks/123456/sekret-token_x"
SCOUT = 'WowGoldScoutDB = {\n\t["v"] = 1,\n\t["obs"] = {\n\t},\n}\n'
HALF = 'WowGoldScoutDB = {\n\t["v"] = 1,\n\t["obs"] = {\n\t\t{ 2589, 120,'


class Stub(ThreadingHTTPServer):
    daemon_threads = True

    def __init__(self):
        super().__init__(("127.0.0.1", 0), Handler)
        self.requests: list[dict] = []
        self.status: dict[str, int] = {}          # path prefix -> forced HTTP status
        self.runs: dict[str, str] = {}            # workflow file -> created_at of its last run

    @property
    def url(self) -> str:
        return f"http://127.0.0.1:{self.server_address[1]}"


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *a):  # quiet
        pass

    def _serve(self):
        n = int(self.headers.get("Content-Length") or 0)
        body = self.rfile.read(n) if n else b""
        srv: Stub = self.server
        srv.requests.append({"method": self.command, "path": self.path, "headers": dict(self.headers), "body": body})
        code, out = 200, b"{}"
        for prefix, forced in srv.status.items():
            if self.path.startswith(prefix):
                code, out = forced, b'{"message": "no"}'
                break
        else:
            if self.path.startswith("/api/webhooks/"):
                out = b'{"id": "1"}'
            elif "/actions/workflows/" in self.path:
                wf = self.path.split("/actions/workflows/")[1].split("/")[0]
                runs = [{"created_at": srv.runs[wf]}] if wf in srv.runs else []
                out = json.dumps({"workflow_runs": runs}).encode()
            elif self.path.endswith("/dispatches"):
                code, out = 204, b""
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(out)))
        self.end_headers()
        self.wfile.write(out)

    do_GET = do_POST = do_PUT = do_DELETE = _serve


@pytest.fixture()
def stub():
    s = Stub()
    t = threading.Thread(target=s.serve_forever, daemon=True)
    t.start()
    yield s
    s.shutdown()
    s.server_close()


def _clean_env(**extra) -> dict:
    """No proxy (the stub is on 127.0.0.1), and no half-second waits for the file to settle."""
    e = {k: v for k, v in os.environ.items() if "proxy" not in k.lower()}
    e.update(SETTLE="0", **extra)
    return e


def _exe(path: Path, text: str) -> None:
    path.write_text(text)
    path.chmod(path.stat().st_mode | stat.S_IEXEC)


def _wow(tmp_path: Path) -> tuple[Path, Path]:
    wow = tmp_path / "World of Warcraft" / "_forever_"
    sv = wow / "WTF" / "Account" / "FRIENDACCT#1" / "SavedVariables"
    sv.mkdir(parents=True)
    (wow / "Interface" / "AddOns").mkdir(parents=True)
    return wow, sv / "WowGoldScout.lua"


def _uploads(stub: Stub) -> list[dict]:
    return [r for r in stub.requests if r["path"].startswith("/api/webhooks/")]


def _check_multipart(req: dict, content: str) -> None:
    assert req["method"] == "POST" and req["path"] == WEBHOOK_PATH + "?wait=true"
    assert req["headers"]["Content-Type"].startswith("multipart/form-data")
    body = req["body"].decode()
    assert 'name="files[0]"' in body.replace("name=files[0]", 'name="files[0]"')
    assert "WowGoldScout.lua" in body and content in body


# ============================================================================= friends/mac/scout-upload.sh
@pytest.fixture()
def mac_friend(tmp_path, stub):
    if shutil.which("bash") is None or shutil.which("curl") is None or shutil.which("sha1sum") is None:
        pytest.skip("needs bash, curl and sha1sum")
    bin_ = tmp_path / "bin"
    bin_.mkdir()
    _exe(bin_ / "shasum", '#!/bin/sh\nshift 2\nexec sha1sum "$@"\n')
    argv = tmp_path / "curl-argv.log"            # every curl command line, for the leak check; then the real curl
    _exe(bin_ / "curl", f'#!/bin/sh\nprintf "%s\\n" "$*" >> "{argv}"\nexec {shutil.which("curl")} "$@"\n')
    home = tmp_path / "home"
    conf_dir = home / "Library" / "Application Support" / "GoblinScout"
    conf_dir.mkdir(parents=True)
    wow, scout = _wow(tmp_path)
    (conf_dir / "config").write_text(f"WOW_DIR={json.dumps(str(wow))}\nWEBHOOK_URL={json.dumps(stub.url + WEBHOOK_PATH)}\n")
    e = _clean_env(PATH=f"{bin_}:{os.environ['PATH']}", HOME=str(home))
    return e, scout, conf_dir, argv


def _run_mac(e: dict, *args: str, stdin: str = "") -> subprocess.CompletedProcess:
    p = subprocess.run(["bash", str(REPO / "friends" / "mac" / "scout-upload.sh"), *args], env=e, input=stdin,
                       capture_output=True, text=True, timeout=60)
    assert p.returncode == 0, p.stdout + p.stderr
    return p


def test_mac_friend_sends_the_file_once_and_keeps_the_link_off_the_command_line(mac_friend, stub):
    e, scout, conf_dir, argv = mac_friend
    scout.write_text(SCOUT)
    _run_mac(e)
    ups = _uploads(stub)
    assert len(ups) == 1
    _check_multipart(ups[0], SCOUT)
    assert "sekret-token" not in argv.read_text()                   # the link went in a config file, not argv
    assert not [r for r in stub.requests if "FRIENDACCT" in r["path"] or b"FRIENDACCT" in r["body"]]
    _run_mac(e)                                                      # unchanged: nothing more
    assert len(_uploads(stub)) == 1
    state = conf_dir / "state"
    assert not list(state.glob("run.*")) and not (state / "lock").exists()   # nothing left behind


def test_mac_friend_waits_for_a_half_written_file_and_retries_a_failed_upload(mac_friend, stub):
    e, scout, conf_dir, argv = mac_friend
    scout.write_text(HALF)
    _run_mac(e)
    assert not _uploads(stub) and "cut short" in (conf_dir / "upload.log").read_text()
    scout.write_text(SCOUT)                                          # the game finished writing
    stub.status["/api/webhooks/"] = 500
    _run_mac(e)
    assert "upload failed: HTTP 500" in (conf_dir / "upload.log").read_text()
    del stub.status["/api/webhooks/"]
    _run_mac(e)                                                      # a failure isn't remembered as sent
    assert len(_uploads(stub)) == 2 and _uploads(stub)[-1]["body"].count(b"WowGoldScoutDB") == 1


def test_mac_friend_offline_logs_and_exits_cleanly(mac_friend, stub):
    e, scout, conf_dir, argv = mac_friend
    scout.write_text(SCOUT)
    (conf_dir / "config").write_text((conf_dir / "config").read_text().replace(stub.url, "http://127.0.0.1:9"))
    _run_mac(e)
    assert "upload failed: HTTP 000" in (conf_dir / "upload.log").read_text()


def test_mac_friend_with_a_revoked_link_is_told_once_and_stops_knocking(mac_friend, stub):
    """The owner deleted the webhook: Discord answers 404 for good. One clear line, then one try a day (not one
    every 10 minutes); a new link (install again) is tried at once."""
    e, scout, conf_dir, argv = mac_friend
    scout.write_text(SCOUT)
    stub.status["/api/webhooks/"] = 404
    for _ in range(3):
        _run_mac(e)
    assert len(_uploads(stub)) == 1
    log = (conf_dir / "upload.log").read_text()
    assert log.count("Ask the owner for a new link") == 1
    _run_mac(dict(e, RECHECK="0"))                                   # a day later: one more try
    assert len(_uploads(stub)) == 2
    del stub.status["/api/webhooks/"]
    conf = conf_dir / "config"
    conf.write_text(conf.read_text().replace("sekret-token_x", "new-token"))   # the owner sent a new link
    _run_mac(e)
    assert len(_uploads(stub)) == 3 and _uploads(stub)[-1]["path"].startswith("/api/webhooks/123456/new-token")
    assert not list((conf_dir / "state").glob("refused.*"))


def test_mac_friend_install_takes_a_folder_dragged_into_terminal(tmp_path, stub):
    """Dragging a folder into Terminal types it with backslashes before the spaces and a space after it."""
    if shutil.which("bash") is None:
        pytest.skip("needs bash")
    bin_ = tmp_path / "bin"
    bin_.mkdir()
    _exe(bin_ / "launchctl", "#!/bin/sh\nexit 0\n")
    home = tmp_path / "home"
    home.mkdir()
    wow, _ = _wow(tmp_path)
    dragged = str(wow).replace(" ", "\\ ") + " "
    e = _clean_env(PATH=f"{bin_}:{os.environ['PATH']}", HOME=str(home))
    _run_mac(e, "install", stdin=f"{dragged}\nhttps://discord.com/api/webhooks/1/abc\n")
    assert (wow / "Interface/AddOns/WowGoldScout/Scout.lua").exists()
    conf = home / "Library/Application Support/GoblinScout/config"
    got = subprocess.run(["bash", "-c", 'source "$1"; printf "%s|%s" "$WOW_DIR" "$WEBHOOK_URL"', "_", str(conf)],
                         capture_output=True, text=True).stdout
    assert got == f"{wow}|https://discord.com/api/webhooks/1/abc"
    assert oct(conf.stat().st_mode & 0o777) == "0o600"


def test_friend_mac_script_passes_shellcheck():
    if shutil.which("shellcheck") is None:
        pytest.skip("needs shellcheck")
    for s in ("friends/mac/scout-upload.sh", "mac/wowgold-sync.sh", "mac/install.sh"):
        p = subprocess.run(["shellcheck", str(REPO / s)], capture_output=True, text=True)
        assert p.returncode == 0, p.stdout


# ============================================================================= Windows (pwsh)
def _pwsh(args: list[str], e: dict, cwd: Path) -> subprocess.CompletedProcess:
    return subprocess.run([PWSH, "-NoProfile", "-NonInteractive", *args], env=e, cwd=cwd, capture_output=True,
                          text=True, timeout=120)


@pytest.fixture()
def win_friend(tmp_path, stub):
    local = tmp_path / "Local AppData"
    home = local / "GoblinScout"
    home.mkdir(parents=True)
    wow, scout = _wow(tmp_path)
    (home / "config.json").write_text(json.dumps({"wow_dir": str(wow), "webhook_url": stub.url + WEBHOOK_PATH}))
    e = _clean_env(LOCALAPPDATA=str(local))
    return e, scout, home


def _run_win_scout(e: dict, cwd: Path, *args: str) -> subprocess.CompletedProcess:
    p = _pwsh(["-File", str(REPO / "friends/windows/scout-upload.ps1"), *args], e, cwd)
    assert p.returncode == 0, p.stdout + p.stderr
    return p


@needs_pwsh
def test_windows_friend_sends_the_file_once(win_friend, stub, tmp_path):
    e, scout, home = win_friend
    scout.write_text(SCOUT)
    _run_win_scout(e, tmp_path)
    ups = _uploads(stub)
    assert len(ups) == 1, (home / "upload.log").read_text() if (home / "upload.log").exists() else "no log"
    _check_multipart(ups[0], SCOUT)
    assert "sent (" in (home / "upload.log").read_text()
    _run_win_scout(e, tmp_path)
    assert len(_uploads(stub)) == 1
    assert not list((home / "state").glob("*.snap"))


@needs_pwsh
def test_windows_friend_waits_for_a_half_written_file_and_survives_failures(win_friend, stub, tmp_path):
    e, scout, home = win_friend
    scout.write_text(HALF)
    _run_win_scout(e, tmp_path)
    assert not _uploads(stub) and "cut short" in (home / "upload.log").read_text()
    scout.write_text(SCOUT)
    stub.status["/api/webhooks/"] = 429                              # Discord's rate limit
    _run_win_scout(e, tmp_path)
    assert "upload failed: HTTP 429" in (home / "upload.log").read_text()
    del stub.status["/api/webhooks/"]
    # a stamp cut off while being written (empty) used to stop every later run
    for f in (home / "state").glob("*.sha"):
        f.write_text("")
    _run_win_scout(e, tmp_path)
    assert len(_uploads(stub)) == 2 and _uploads(stub)[-1]["path"].endswith("?wait=true")


@needs_pwsh
def test_windows_friend_offline_never_logs_the_link(win_friend, stub, tmp_path):
    e, scout, home = win_friend
    scout.write_text(SCOUT)
    conf = home / "config.json"
    conf.write_text(conf.read_text().replace(stub.url, "http://127.0.0.1:9"))
    _run_win_scout(e, tmp_path)
    log = (home / "upload.log").read_text()
    assert "upload failed: no answer" in log and "sekret-token" not in log


@needs_pwsh
def test_windows_friend_with_a_revoked_link_is_told_once_and_stops_knocking(win_friend, stub, tmp_path):
    e, scout, home = win_friend
    scout.write_text(SCOUT)
    stub.status["/api/webhooks/"] = 404
    for _ in range(2):
        _run_win_scout(e, tmp_path)
    assert len(_uploads(stub)) == 1
    assert (home / "upload.log").read_text().count("Ask the owner for a new link") == 1
    _run_win_scout(dict(e, RECHECK="0"), tmp_path)                   # a day later: one more try
    assert len(_uploads(stub)) == 2
    del stub.status["/api/webhooks/"]
    conf = home / "config.json"
    conf.write_text(conf.read_text().replace("sekret-token_x", "new-token"))
    _run_win_scout(e, tmp_path)
    assert len(_uploads(stub)) == 3 and not list((home / "state").glob("refused.*"))


# Stand-ins for the Windows-only commands the installers call; each records its arguments.
STUBS = r'''
$global:calls = @()
function global:Record($name, $a) { $global:calls += ,@($name, (($a | ForEach-Object {
    if ($_ -is [hashtable]) { ($_.GetEnumerator() | ForEach-Object { "$($_.Key)=$($_.Value)" }) -join ';' } else { "$_" } }) -join ' ')) }
foreach ($n in "New-ScheduledTaskAction", "New-ScheduledTaskTrigger", "New-ScheduledTaskSettingsSet",
               "Register-ScheduledTask", "Start-ScheduledTask", "Start-Sleep", "icacls", "Invoke-RestMethod") {
    Set-Item -Path "function:global:$n" -Value ([scriptblock]::Create("Record '$n' `$args; '$n-result'"))
}
function global:Read-Host { param([string]$Prompt, [switch]$AsSecureString)
    if ($AsSecureString) { return (ConvertTo-SecureString $env:FAKE_SECRET -AsPlainText -Force) }
    return $env:FAKE_ANSWER }
function global:Invoke-WebRequest { Record "Invoke-WebRequest" $args
    $i = [array]::IndexOf($args, "-OutFile"); Copy-Item $env:FAKE_DOWNLOAD $args[$i + 1] }
'''


def _dump(out: Path) -> str:
    return f'; $global:calls | ConvertTo-Json -Depth 3 | Set-Content -Path "{out}"'


@needs_pwsh
def test_windows_friend_install_writes_the_config_and_a_task_that_runs_on_battery(tmp_path):
    local = tmp_path / "Local AppData"
    wow, _ = _wow(tmp_path)
    out = tmp_path / "calls.json"
    e = _clean_env(LOCALAPPDATA=str(local), USERNAME="friend", FAKE_ANSWER=f' "{wow}" ',   # Explorer's "Copy as path"
                   FAKE_SECRET=" https://discord.com/api/webhooks/42/abc-DEF_9 ")
    script = REPO / "friends/windows/scout-upload.ps1"
    p = _pwsh(["-Command", STUBS + f"; & '{script}' -Install" + _dump(out)], e, tmp_path)
    assert p.returncode == 0, p.stdout + p.stderr
    cfg = json.loads((local / "GoblinScout/config.json").read_text(encoding="utf-8-sig"))
    assert cfg == {"wow_dir": str(wow), "webhook_url": "https://discord.com/api/webhooks/42/abc-DEF_9"}
    assert (wow / "Interface/AddOns/WowGoldScout/Scout.lua").exists()
    assert (local / "GoblinScout/scout-upload.ps1").read_bytes() == script.read_bytes()
    calls = dict(json.loads(out.read_text()))
    for flag in ("-AllowStartIfOnBatteries", "-DontStopIfGoingOnBatteries", "-StartWhenAvailable", "IgnoreNew"):
        assert flag in calls["New-ScheduledTaskSettingsSet"], flag
    assert "-Settings" in calls["Register-ScheduledTask"]
    assert f'-File "{local / "GoblinScout" / "scout-upload.ps1"}"' in calls["New-ScheduledTaskAction"]
    assert "abc-DEF_9" not in json.dumps(calls)                    # the link is in no command line


@needs_pwsh
def test_windows_heartbeat_install_saves_the_trimmed_token_encrypted(tmp_path):
    local = tmp_path / "Local AppData"
    out = tmp_path / "calls.json"
    e = _clean_env(LOCALAPPDATA=str(local), FAKE_SECRET=" github_pat_TESTTOKEN \t",
                   FAKE_DOWNLOAD=str(REPO / "windows/wowgold-heartbeat.ps1"))
    p = _pwsh(["-Command", STUBS + f"; Get-Content -Raw '{REPO / 'windows/install.ps1'}' | Invoke-Expression" + _dump(out)],
              e, tmp_path)
    assert p.returncode == 0, p.stdout + p.stderr
    d = local / "WowGold"
    assert (d / "wowgold-heartbeat.ps1").read_bytes() == (REPO / "windows/wowgold-heartbeat.ps1").read_bytes()
    assert "TESTTOKEN" not in (d / "token.xml").read_text()
    tok = _pwsh(["-Command", f"(New-Object System.Net.NetworkCredential('', (Import-Clixml '{d / 'token.xml'}'))).Password"],
                e, tmp_path).stdout.strip()
    assert tok == "github_pat_TESTTOKEN"
    calls = dict(json.loads(out.read_text()))
    assert "Bearer github_pat_TESTTOKEN" in calls["Invoke-RestMethod"] and "-TimeoutSec" in calls["Invoke-RestMethod"]
    assert "-AllowStartIfOnBatteries" in calls["New-ScheduledTaskSettingsSet"]


@pytest.fixture()
def heartbeat(tmp_path, stub):
    if PWSH is None:
        pytest.skip("needs pwsh")
    local = tmp_path / "Local AppData"
    d = local / "WowGold"
    d.mkdir(parents=True)
    e = _clean_env(LOCALAPPDATA=str(local))
    p = _pwsh(["-Command", f"ConvertTo-SecureString 'github_pat_HB' -AsPlainText -Force | Export-Clixml '{d / 'token.xml'}'"],
              e, tmp_path)
    assert p.returncode == 0, p.stderr
    return e, d


def _beat(e: dict, tmp_path: Path, stub: Stub) -> subprocess.CompletedProcess:
    p = _pwsh(["-File", str(REPO / "windows/wowgold-heartbeat.ps1"), "-Once", "-Api", stub.url], e, tmp_path)
    assert p.returncode == 0, p.stdout + p.stderr
    return p


def _ticks(stub: Stub) -> list[str]:
    return sorted(json.loads(r["body"])["event_type"] for r in stub.requests if r["path"].endswith("/dispatches"))


@needs_pwsh
def test_windows_heartbeat_starts_only_what_is_due(heartbeat, stub, tmp_path):
    e, d = heartbeat
    from datetime import datetime, timedelta, timezone

    now = datetime.now(timezone.utc)
    stub.runs = {"collect.yml": (now - timedelta(minutes=30)).strftime("%Y-%m-%dT%H:%M:%SZ"),
                 "discord.yml": (now - timedelta(minutes=1)).strftime("%Y-%m-%dT%H:%M:%SZ")}
    _beat(e, tmp_path, stub)
    assert _ticks(stub) == ["collect-tick"]                          # Nixxle ran a minute ago: left alone
    auth = [r["headers"].get("Authorization") for r in stub.requests]
    assert set(auth) == {"Bearer github_pat_HB"}
    assert "sent collect-tick" in (d / "heartbeat.log").read_text()


@needs_pwsh
def test_windows_heartbeat_falls_back_and_logs_failures_without_dying(heartbeat, stub, tmp_path):
    e, d = heartbeat
    stub.status["/repos/poetac/wowgold/actions/"] = 403              # can't read the runs: send anyway
    _beat(e, tmp_path, stub)
    assert _ticks(stub) == ["collect-tick", "nixxle-tick"]
    stub.status["/repos/poetac/wowgold/dispatches"] = 401            # token revoked: logged, exits cleanly
    _beat(e, tmp_path, stub)
    assert "error:" in (d / "heartbeat.log").read_text()


# ============================================================================= PowerShell 5.1 compatibility
PS_SCRIPTS = ["windows/install.ps1", "windows/wowgold-heartbeat.ps1", "friends/windows/scout-upload.ps1"]

AST_CHECK = r'''
$bad = @()
$tokens = $null; $errors = $null
$ast = [System.Management.Automation.Language.Parser]::ParseFile($args[0], [ref]$tokens, [ref]$errors)
foreach ($e in $errors) { $bad += "parse: " + $e.Message }
$all = $ast.FindAll({ $true }, $true)
foreach ($n in $all) {
    $t = $n.GetType().Name
    if ($t -in "TernaryExpressionAst", "PipelineChainAst") { $bad += "PowerShell 7 only: $t at line $($n.Extent.StartLineNumber)" }
    if ($t -eq "BinaryExpressionAst" -and "$($n.Operator)" -eq "QuestionQuestion") { $bad += "?? at line $($n.Extent.StartLineNumber)" }
    if ($t -eq "AssignmentStatementAst" -and "$($n.Operator)" -eq "QuestionQuestionEquals") { $bad += "??= at line $($n.Extent.StartLineNumber)" }
    if ($t -in "MemberExpressionAst", "InvokeMemberExpressionAst", "IndexExpressionAst" -and $n.NullConditional) { $bad += "?. at line $($n.Extent.StartLineNumber)" }
    if ($t -eq "CommandParameterAst" -and $n.ParameterName -in "Parallel", "AsHashtable", "SkipHttpErrorCheck", "StatusCodeVariable") {
        $bad += "-$($n.ParameterName) (PowerShell 7) at line $($n.Extent.StartLineNumber)" }
}
$bad
'''


@pytest.mark.parametrize("script", PS_SCRIPTS)
def test_windows_scripts_are_plain_ascii(script):
    """Windows PowerShell 5.1 reads a script without a byte order mark in the PC's code page: one curly quote or
    dash can garble a string or break the parse."""
    data = (REPO / script).read_bytes()
    bad = [i for i, b in enumerate(data) if b > 127]
    assert not bad, f"{script}: non-ASCII byte at offset {bad[0]}"


@needs_pwsh
@pytest.mark.parametrize("script", PS_SCRIPTS)
def test_windows_scripts_stay_powershell_5_compatible(script, tmp_path):
    p = _pwsh(["-Command", AST_CHECK.replace("$args[0]", f"'{REPO / script}'")], _clean_env(), tmp_path)
    assert p.returncode == 0, p.stderr
    assert p.stdout.strip() == "", p.stdout
