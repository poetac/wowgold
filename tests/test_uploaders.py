"""The uploaders that run on other computers: the friends' Goblin Scout uploaders (friends/mac/scout-upload.sh,
friends/windows/scout-upload.ps1) and the Windows heartbeat (windows/install.ps1, windows/wowgold-heartbeat.ps1).

Each runs for real against a local HTTP server standing in for Discord and GitHub, in a fake WoW folder whose path
has spaces in it, as tests/test_mac_sync.py does for the owner's Mac sync. The friends' uploaders take only a real
Discord link, so a curl stand-in on PATH (curl, curl.exe) sends what they hand it to the local server instead.
tests/test_friends_uploaders.py covers what a friend meets (install, check, the status for the game); this file the
robustness underneath (a settled file, one run at a time, nothing left behind, a revoked link said once). The PowerShell tests need pwsh (PowerShell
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
WEBHOOK = "https://discord.com" + WEBHOOK_PATH
SCOUT = 'WowGoldScoutDB = {\n\t["v"] = 1,\n\t["obs"] = {\n\t},\n}\n'
HALF = 'WowGoldScoutDB = {\n\t["v"] = 1,\n\t["obs"] = {\n\t\t{ 2589, 120,'


class Stub(ThreadingHTTPServer):
    daemon_threads = True

    def __init__(self):
        super().__init__(("127.0.0.1", 0), Handler)
        self.requests: list[dict] = []
        self.status: dict[str, int] = {}          # a part of the path -> forced HTTP status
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
            if prefix in self.path:
                code, out = forced, b'{"message": "no"}'
                break
        else:
            if self.path.startswith("/api/webhooks/"):
                out = b'{"id": "1"}'
            elif self.path.endswith("/dispatches"):
                code, out = 204, b""
            elif "/actions/workflows/" in self.path:
                wf = self.path.split("/actions/workflows/")[1].split("/")[0]
                runs = [{"created_at": srv.runs[wf]}] if wf in srv.runs else []
                out = json.dumps({"workflow_runs": runs}).encode()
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
    path.write_text(text, encoding="utf-8")
    path.chmod(path.stat().st_mode | stat.S_IEXEC)


def _wow(tmp_path: Path) -> tuple[Path, Path]:
    wow = tmp_path / "World of Warcraft" / "_forever_"
    sv = wow / "WTF" / "Account" / "FRIENDACCT#1" / "SavedVariables"
    sv.mkdir(parents=True)
    (wow / "Interface" / "AddOns").mkdir(parents=True)
    return wow, sv / "WowGoldScout.lua"


# curl (and curl.exe) for the friends' uploaders: logs its command line, then runs the real curl with the link's
# Discord address swapped for the local stand-in ($CURL_TARGET, the stub unless a test says otherwise).
FAKE_CURL = r"""#!/bin/bash
printf '%s\n' "$*" >> "$CURL_ARGV"
args=()
while [ $# -gt 0 ]; do
  if [ "$1" = -K ]; then
    sed "s#https://discord.com#$CURL_TARGET#" "$2" > "$2.stub"; args+=(-K "$2.stub"); shift 2; continue
  fi
  args+=("$1"); shift
done
exec "$REAL_CURL" "${args[@]}"
"""


def _fake_curl(bin_: Path, stub: Stub, argv: Path) -> dict:
    bin_.mkdir(exist_ok=True)
    for name in ("curl", "curl.exe"):
        _exe(bin_ / name, FAKE_CURL)
    return {"CURL_ARGV": str(argv), "CURL_TARGET": stub.url, "REAL_CURL": shutil.which("curl"),
            "PATH": f"{bin_}:{os.environ['PATH']}"}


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
    home = tmp_path / "home"
    conf_dir = home / "Library" / "Application Support" / "GoblinScout"
    conf_dir.mkdir(parents=True)
    wow, scout = _wow(tmp_path)
    (conf_dir / "config").write_text(f"WOW_DIR={json.dumps(str(wow))}\nWEBHOOK_URL={json.dumps(WEBHOOK)}\n", encoding="utf-8")
    e = _clean_env(HOME=str(home), **_fake_curl(bin_, stub, argv))
    return e, scout, conf_dir, argv


def _run_mac(e: dict, *args: str, stdin: str = "") -> subprocess.CompletedProcess:
    p = subprocess.run(["bash", str(REPO / "friends" / "mac" / "scout-upload.sh"), *args], env=e, input=stdin,
                       capture_output=True, text=True, timeout=60, encoding="utf-8")
    assert p.returncode == 0, p.stdout + p.stderr
    return p


def test_mac_friend_sends_the_file_once_and_keeps_the_link_off_the_command_line(mac_friend, stub):
    e, scout, conf_dir, argv = mac_friend
    scout.write_text(SCOUT, encoding="utf-8")
    _run_mac(e)
    ups = _uploads(stub)
    assert len(ups) == 1
    _check_multipart(ups[0], SCOUT)
    assert "sekret-token" not in argv.read_text(encoding="utf-8")                   # the link went in a config file, not argv
    assert not [r for r in stub.requests if "FRIENDACCT" in r["path"] or b"FRIENDACCT" in r["body"]]
    _run_mac(e)                                                      # unchanged: nothing more
    assert len(_uploads(stub)) == 1
    state = conf_dir / "state"
    assert not list(state.glob("run.*")) and not (state / "lock").exists()   # nothing left behind


def test_mac_friend_waits_for_a_half_written_file_and_retries_a_failed_upload(mac_friend, stub):
    e, scout, conf_dir, argv = mac_friend
    scout.write_text(HALF, encoding="utf-8")
    _run_mac(e)
    assert not _uploads(stub) and "cut short" in (conf_dir / "upload.log").read_text(encoding="utf-8")
    scout.write_text(SCOUT, encoding="utf-8")                                          # the game finished writing
    stub.status["/api/webhooks/"] = 500
    _run_mac(e)
    assert "upload failed: Discord answered http_500" in (conf_dir / "upload.log").read_text(encoding="utf-8")
    del stub.status["/api/webhooks/"]
    _run_mac(e)                                                      # a failure isn't remembered as sent
    assert len(_uploads(stub)) == 2 and _uploads(stub)[-1]["body"].count(b"WowGoldScoutDB") == 1


def test_mac_friend_offline_logs_and_exits_cleanly(mac_friend, stub):
    e, scout, conf_dir, argv = mac_friend
    scout.write_text(SCOUT, encoding="utf-8")
    _run_mac(dict(e, CURL_TARGET="http://127.0.0.1:9"))
    log = (conf_dir / "upload.log").read_text(encoding="utf-8")
    assert "upload failed: no internet connection" in log and "sekret-token" not in log
    state = conf_dir / "state"
    assert not list(state.glob("run.*")) and not (state / "lock").exists()


def test_mac_friend_with_a_revoked_link_is_told_once_and_stops_knocking(mac_friend, stub):
    """The owner deleted the webhook: Discord answers 404 for good. One clear line, then one try a day (not one
    every 10 minutes); a new link (install again) is tried at once."""
    e, scout, conf_dir, argv = mac_friend
    scout.write_text(SCOUT, encoding="utf-8")
    stub.status["/api/webhooks/"] = 404
    for _ in range(3):
        _run_mac(e)
    assert len(_uploads(stub)) == 1
    log = (conf_dir / "upload.log").read_text(encoding="utf-8")
    assert log.count("Ask the owner for a new one") == 1 and "tries once a day" in log
    _run_mac(dict(e, RECHECK="0"))                                   # a day later: one more try
    assert len(_uploads(stub)) == 2
    del stub.status["/api/webhooks/"]
    conf = conf_dir / "config"
    conf.write_text(conf.read_text(encoding="utf-8").replace("sekret-token_x", "new-token"), encoding="utf-8")   # the owner sent a new link
    _run_mac(e)
    assert len(_uploads(stub)) == 3 and _uploads(stub)[-1]["path"].startswith("/api/webhooks/123456/new-token")
    assert not list((conf_dir / "state").glob("refused.*"))


def test_mac_friend_one_run_at_a_time_and_a_dead_runs_leftovers_are_cleared(mac_friend, stub):
    e, scout, conf_dir, argv = mac_friend
    scout.write_text(SCOUT, encoding="utf-8")
    state = conf_dir / "state"
    state.mkdir(exist_ok=True)
    (state / "lock").mkdir()
    holder = subprocess.Popen(["bash", "-c", "exec -a scout-upload.sh sleep 30"])     # a live run holds the lock
    try:
        (state / "lock" / "pid").write_text(f"{holder.pid}\n", encoding="utf-8")
        _run_mac(e)
        assert not _uploads(stub)                                    # this one leaves at once
    finally:
        holder.kill()
        holder.wait()
    (state / "lock" / "pid").write_text(f"{os.getpid()}\n", encoding="utf-8")         # alive, but not the uploader: taken over
    (state / "run.dead01").mkdir()
    (state / "run.dead01" / "curl.cfg").write_text('url = "' + WEBHOOK + '"\n', encoding="utf-8")
    _run_mac(e)
    assert len(_uploads(stub)) == 1
    assert not (state / "lock").exists() and not list(state.glob("run.*"))


def test_friend_mac_script_passes_shellcheck():
    if shutil.which("shellcheck") is None:
        pytest.skip("needs shellcheck")
    for s in ("friends/mac/scout-upload.sh", "mac/wowgold-sync.sh", "mac/install.sh"):
        p = subprocess.run(["shellcheck", str(REPO / s)], capture_output=True, text=True, encoding="utf-8")
        assert p.returncode == 0, p.stdout


# ============================================================================= Windows (pwsh)
def _pwsh(args: list[str], e: dict, cwd: Path) -> subprocess.CompletedProcess:
    return subprocess.run([PWSH, "-NoProfile", "-NonInteractive", *args], env=e, cwd=cwd, capture_output=True,
                          text=True, timeout=120, encoding="utf-8")


@pytest.fixture()
def win_friend(tmp_path, stub):
    local = tmp_path / "Local AppData"
    home = local / "GoblinScout"
    home.mkdir(parents=True)
    wow, scout = _wow(tmp_path)
    (home / "config.json").write_text(json.dumps({"wow_dir": str(wow), "webhook_url": WEBHOOK}), encoding="utf-8")
    e = _clean_env(LOCALAPPDATA=str(local), **_fake_curl(tmp_path / "bin", stub, tmp_path / "curl-argv.log"))
    return e, scout, home


def _run_win_scout(e: dict, cwd: Path, *args: str) -> subprocess.CompletedProcess:
    p = _pwsh(["-File", str(REPO / "friends/windows/scout-upload.ps1"), *args], e, cwd)
    assert p.returncode == 0, p.stdout + p.stderr
    return p


@needs_pwsh
def test_windows_friend_sends_the_file_once(win_friend, stub, tmp_path):
    e, scout, home = win_friend
    scout.write_text(SCOUT, encoding="utf-8")
    _run_win_scout(e, tmp_path)
    ups = _uploads(stub)
    assert len(ups) == 1, (home / "upload.log").read_text(encoding="utf-8") if (home / "upload.log").exists() else "no log"
    _check_multipart(ups[0], SCOUT)
    assert "sent (" in (home / "upload.log").read_text(encoding="utf-8")
    _run_win_scout(e, tmp_path)
    assert len(_uploads(stub)) == 1
    assert not list((home / "state").glob("run.*"))                 # the link and the copy went with the run
    assert "sekret-token" not in (tmp_path / "curl-argv.log").read_text(encoding="utf-8")


@needs_pwsh
def test_windows_friend_waits_for_a_half_written_file_and_survives_failures(win_friend, stub, tmp_path):
    e, scout, home = win_friend
    scout.write_text(HALF, encoding="utf-8")
    _run_win_scout(e, tmp_path)
    assert not _uploads(stub) and "cut short" in (home / "upload.log").read_text(encoding="utf-8")
    scout.write_text(SCOUT, encoding="utf-8")
    stub.status["/api/webhooks/"] = 429                              # Discord's rate limit
    _run_win_scout(e, tmp_path)
    assert "upload failed: Discord asked to wait" in (home / "upload.log").read_text(encoding="utf-8")
    del stub.status["/api/webhooks/"]
    # a stamp cut off while being written (empty) used to stop every later run
    for f in (home / "state").glob("*.sha"):
        f.write_text("", encoding="utf-8")
    _run_win_scout(e, tmp_path)
    assert len(_uploads(stub)) == 2 and _uploads(stub)[-1]["path"].endswith("?wait=true")


@needs_pwsh
def test_windows_friend_offline_never_logs_the_link(win_friend, stub, tmp_path):
    e, scout, home = win_friend
    scout.write_text(SCOUT, encoding="utf-8")
    _run_win_scout(dict(e, CURL_TARGET="http://127.0.0.1:9"), tmp_path)
    log = (home / "upload.log").read_text(encoding="utf-8")
    assert "upload failed: no internet connection" in log and "sekret-token" not in log


@needs_pwsh
def test_windows_friend_with_a_revoked_link_is_told_once_and_stops_knocking(win_friend, stub, tmp_path):
    e, scout, home = win_friend
    scout.write_text(SCOUT, encoding="utf-8")
    stub.status["/api/webhooks/"] = 404
    for _ in range(2):
        _run_win_scout(e, tmp_path)
    assert len(_uploads(stub)) == 1
    assert (home / "upload.log").read_text(encoding="utf-8").count("Ask the owner for a new one") == 1
    _run_win_scout(dict(e, RECHECK="0"), tmp_path)                   # a day later: one more try
    assert len(_uploads(stub)) == 2
    del stub.status["/api/webhooks/"]
    conf = home / "config.json"
    conf.write_text(conf.read_text(encoding="utf-8").replace("sekret-token_x", "new-token"), encoding="utf-8")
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
foreach ($n in "Stop-ScheduledTask", "Unregister-ScheduledTask") {
    Set-Item -Path "function:global:$n" -Value ([scriptblock]::Create("Record '$n' `$args")) }
function global:Get-ScheduledTask { Record "Get-ScheduledTask" $args; if ($env:FAKE_TASK_EXISTS) { "a task" } }
# The launcher probe: a launcher named in FAKE_PROBE_FAIL starts but its probe never writes (blocked, or no such
# switch); any other runs the probe script for real, as Windows would through conhost or wscript.
function global:Start-Process { param($FilePath, $ArgumentList, $WindowStyle, [switch]$PassThru)
    Record "Start-Process" @($FilePath, $ArgumentList)
    $exe = ($FilePath -split '\\')[-1]
    if ("$env:FAKE_PROBE_FAIL".Split(",") -contains $exe) { return $null }
    if ($ArgumentList -match '"([^"]*launcher-probe\.ps1)"') { & $matches[1] }
    return $null }
'''


def _curl_ok(tmp_path: Path) -> str:
    """A PATH with a curl.exe that answers the installer's link check (200, nothing posted)."""
    bin_ = tmp_path / "okbin"
    bin_.mkdir(exist_ok=True)
    _exe(bin_ / "curl.exe", "#!/bin/sh\nprintf 200\n")
    return f"{bin_}:{os.environ['PATH']}"


def _dump(out: Path) -> str:
    return f'; $global:calls | ConvertTo-Json -Depth 3 | Set-Content -Path "{out}"'


@needs_pwsh
def test_windows_friend_install_writes_the_config_and_a_task_that_runs_on_battery(tmp_path):
    local = tmp_path / "Local AppData"
    wow, _ = _wow(tmp_path)
    out = tmp_path / "calls.json"
    e = _clean_env(LOCALAPPDATA=str(local), USERNAME="friend", FAKE_ANSWER=f' "{wow}" ',   # Explorer's "Copy as path"
                   FAKE_SECRET=" https://discord.com/api/webhooks/42/abc-DEF_9 ", PATH=_curl_ok(tmp_path))
    script = REPO / "friends/windows/scout-upload.ps1"
    p = _pwsh(["-Command", STUBS + f"; & '{script}' -Install" + _dump(out)], e, tmp_path)
    assert p.returncode == 0, p.stdout + p.stderr
    cfg = json.loads((local / "GoblinScout/config.json").read_text(encoding="utf-8-sig"))
    assert cfg == {"wow_dir": str(wow), "webhook_url": "https://discord.com/api/webhooks/42/abc-DEF_9"}
    assert (wow / "Interface/AddOns/WowGoldScout/Scout.lua").exists()
    assert (local / "GoblinScout/scout-upload.ps1").read_bytes() == script.read_bytes()
    calls = dict(json.loads(out.read_text(encoding="utf-8")))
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
    assert "TESTTOKEN" not in (d / "token.xml").read_text(encoding="utf-8")
    tok = _pwsh(["-Command", f"(New-Object System.Net.NetworkCredential('', (Import-Clixml '{d / 'token.xml'}'))).Password"],
                e, tmp_path).stdout.strip()
    assert tok == "github_pat_TESTTOKEN"
    calls = dict(json.loads(out.read_text(encoding="utf-8")))
    assert "Bearer github_pat_TESTTOKEN" in calls["Invoke-RestMethod"] and "-TimeoutSec" in calls["Invoke-RestMethod"]
    assert "-AllowStartIfOnBatteries" in calls["New-ScheduledTaskSettingsSet"]


# ----------------------------------------------------------------------------- the hidden launcher
# What can be checked here: which launcher the installers choose, the task action they register (split the way
# Windows splits a command line), the JScript launcher's command (run under node with a stand-in WScript), and that
# the two installers carry the same block. What can't: whether a window flashes on a real PC (windows/README.md).
WINROOT = "C:\\Windows"
PS_EXE = WINROOT + "\\System32\\WindowsPowerShell\\v1.0\\powershell.exe"


def _win_argv(cmdline: str) -> list[str]:
    """Split a command line as Windows' CommandLineToArgvW does (enough for these: quotes, no backslash-quote)."""
    out, cur, quoted, any_ = [], "", False, False
    for ch in cmdline:
        if ch == '"':
            quoted, any_ = not quoted, True
        elif ch in " \t" and not quoted:
            if cur or any_:
                out.append(cur)
            cur, any_ = "", False
        else:
            cur += ch
    if cur or any_:
        out.append(cur)
    return out


def _calls(out: Path) -> list[tuple[str, str]]:
    return [tuple(c) for c in json.loads(out.read_text(encoding="utf-8"))]


def _action(calls: list) -> tuple[str, list[str]]:
    """The registered task action: (Execute, Argument split into argv)."""
    (a,) = [c[1] for c in calls if c[0] == "New-ScheduledTaskAction"]
    assert a.startswith("-Execute ") and " -Argument " in a
    exe, arg = a[len("-Execute "):].split(" -Argument ", 1)
    return exe, _win_argv(arg)


def _install_friend(tmp_path: Path, **env) -> tuple[Path, list, Path]:
    local = tmp_path / "Local AppData" / "O'Brien x"                # a space and an apostrophe in the user's folder
    wow, _ = _wow(tmp_path)
    out = tmp_path / "calls.json"
    e = _clean_env(LOCALAPPDATA=str(local), USERNAME="friend", FAKE_ANSWER=str(wow), SystemRoot=WINROOT,
                   FAKE_SECRET="https://discord.com/api/webhooks/42/abc", PATH=_curl_ok(tmp_path), **env)
    p = _pwsh(["-Command", STUBS + f"; & '{REPO / 'friends/windows/scout-upload.ps1'}' -Install" + _dump(out)], e, tmp_path)
    assert p.returncode == 0, p.stdout + p.stderr
    return local / "GoblinScout", _calls(out), out


@needs_pwsh
def test_windows_installers_pick_conhost_headless_when_its_probe_runs(tmp_path):
    home, calls, _ = _install_friend(tmp_path)
    exe, argv = _action(calls)
    script = str(home / "scout-upload.ps1")
    assert exe == WINROOT + "\\System32\\conhost.exe"
    assert argv == ["--headless", PS_EXE, "-NoProfile", "-NonInteractive", "-WindowStyle", "Hidden",
                    "-ExecutionPolicy", "Bypass", "-File", script]
    probes = [c for c in calls if c[0] == "Start-Process"]
    assert len(probes) == 1 and probes[0][1].startswith(WINROOT + "\\System32\\conhost.exe --headless ")
    assert sorted(f.name for f in home.iterdir()) == ["config.json", "scout-upload.ps1", "state"]   # no probe, no .js


@needs_pwsh
def test_windows_installers_fall_back_to_wscript_then_to_plain_powershell(tmp_path):
    home, calls, _ = _install_friend(tmp_path / "a", FAKE_PROBE_FAIL="conhost.exe")
    exe, argv = _action(calls)
    js = home / "hidden-launch.js"
    assert exe == WINROOT + "\\System32\\wscript.exe"
    assert argv == ["//B", "//Nologo", "//E:jscript", str(js), str(home / "scout-upload.ps1")]
    assert js.read_bytes().isascii() and "shell.Run(cmd, 0, true)" in js.read_text(encoding="utf-8")
    assert not list(home.glob("launcher-probe*"))

    home, calls, _ = _install_friend(tmp_path / "b", FAKE_PROBE_FAIL="conhost.exe,wscript.exe")
    exe, argv = _action(calls)
    assert exe == PS_EXE and argv[-2:] == ["-File", str(home / "scout-upload.ps1")] and "Hidden" in argv
    assert not (home / "hidden-launch.js").exists()

    home, calls, _ = _install_friend(tmp_path / "c", WOWGOLD_LAUNCHER="wscript")    # picked by hand: no probe
    assert _action(calls)[0].endswith("\\wscript.exe") and not [c for c in calls if c[0] == "Start-Process"]


@needs_pwsh
def test_windows_heartbeat_reinstall_stops_the_running_copy_and_uses_the_launcher(tmp_path):
    local = tmp_path / "Local AppData"
    out = tmp_path / "calls.json"
    e = _clean_env(LOCALAPPDATA=str(local), FAKE_SECRET="github_pat_X", SystemRoot=WINROOT, FAKE_TASK_EXISTS="1",
                   FAKE_DOWNLOAD=str(REPO / "windows/wowgold-heartbeat.ps1"))
    p = _pwsh(["-Command", STUBS + f"; Get-Content -Raw '{REPO / 'windows/install.ps1'}' | Invoke-Expression" + _dump(out)],
              e, tmp_path)
    assert p.returncode == 0, p.stdout + p.stderr
    calls = _calls(out)
    names = [c[0] for c in calls]
    assert "Stop-ScheduledTask" in names and names.index("Stop-ScheduledTask") < names.index("Register-ScheduledTask")
    exe, argv = _action(calls)
    assert exe.endswith("\\conhost.exe") and argv[-1] == str(local / "WowGold" / "wowgold-heartbeat.ps1")


@needs_pwsh
def test_windows_friend_uninstall_stops_and_removes_the_task_and_its_launcher(tmp_path):
    home, _, out = _install_friend(tmp_path, WOWGOLD_LAUNCHER="wscript")
    assert (home / "hidden-launch.js").exists()
    e = _clean_env(LOCALAPPDATA=str(home.parent), FAKE_TASK_EXISTS="1")
    p = _pwsh(["-Command", STUBS + f"; & '{REPO / 'friends/windows/scout-upload.ps1'}' -Uninstall" + _dump(out)], e, tmp_path)
    assert p.returncode == 0, p.stdout + p.stderr
    names = [c[0] for c in _calls(out)]
    assert names.index("Stop-ScheduledTask") < names.index("Unregister-ScheduledTask")
    assert not (home / "hidden-launch.js").exists()


def _launcher_block(path: str) -> list[str]:
    text = (REPO / path).read_text(encoding="utf-8")
    block = text[text.index("# >>> hidden launcher"):text.index("# <<< hidden launcher")]
    return [line.strip() for line in block.splitlines() if line.strip()]


def test_the_windows_installers_carry_the_same_launcher_block():
    assert _launcher_block("windows/install.ps1") == _launcher_block("friends/windows/scout-upload.ps1")
    assert _launcher_block("windows/install.ps1") == _launcher_block("windows/install-sync.ps1")


def test_the_jscript_launcher_starts_powershell_hidden_and_waits(tmp_path):
    """Run hidden-launch.js under node with a stand-in for WScript: the command quotes a path with spaces and an
    apostrophe, the window style is 0 (hidden), it waits, and PowerShell's exit code is passed on."""
    node = shutil.which("node")
    if node is None:
        pytest.skip("needs node")
    text = (REPO / "windows/install.ps1").read_text(encoding="utf-8")
    js = text[text.index("$LauncherJs = @'\n") + len("$LauncherJs = @'\n"):text.index("\n'@")]
    script = "C:\\Users\\O'Brien x\\AppData\\Local\\WowGold\\wowgold-heartbeat.ps1"
    harness = """
const ran = [];
const WScript = {
  Arguments: Object.assign([process.argv[2]], { Item(i) { return this[i]; } }),
  CreateObject(name) {
    if (name !== "WScript.Shell") throw new Error(name);
    return { ExpandEnvironmentStrings: s => s.replace("%SystemRoot%", "C:\\\\Windows"),
             Run: (cmd, style, wait) => { ran.push([cmd, style, wait]); return 7; } };
  },
  Quit(code) { console.log(JSON.stringify({ ran, code })); process.exit(0); },
};
""" + js
    (tmp_path / "launcher.js").write_text(harness, encoding="utf-8")
    p = subprocess.run([node, str(tmp_path / "launcher.js"), script], capture_output=True, text=True, timeout=30, encoding="utf-8")
    assert p.returncode == 0, p.stderr
    got = json.loads(p.stdout)
    (cmd, style, wait), = got["ran"]
    assert style == 0 and wait is True and got["code"] == 7
    assert _win_argv(cmd) == [PS_EXE, "-NoProfile", "-NonInteractive", "-WindowStyle", "Hidden", "-ExecutionPolicy",
                              "Bypass", "-File", script]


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
    """The workflows the heartbeat started (workflow_dispatch: its token needs only Actions: write)."""
    out = []
    for r in stub.requests:
        if r["method"] == "POST" and r["path"].endswith("/dispatches"):
            assert "/actions/workflows/" in r["path"] and json.loads(r["body"]) == {"ref": "main", "inputs": {"source": "pc"}}
            out.append(r["path"].split("/actions/workflows/")[1].split("/")[0])
    return sorted(out)


@needs_pwsh
def test_windows_heartbeat_starts_only_what_is_due(heartbeat, stub, tmp_path):
    e, d = heartbeat
    from datetime import datetime, timedelta, timezone

    now = datetime.now(timezone.utc)
    stub.runs = {"collect.yml": (now - timedelta(minutes=30)).strftime("%Y-%m-%dT%H:%M:%SZ"),
                 "discord.yml": (now - timedelta(minutes=1)).strftime("%Y-%m-%dT%H:%M:%SZ")}
    _beat(e, tmp_path, stub)
    assert _ticks(stub) == ["collect.yml"]                           # Nixxle ran a minute ago: left alone
    auth = [r["headers"].get("Authorization") for r in stub.requests]
    assert set(auth) == {"Bearer github_pat_HB"}
    assert "sent collect-tick" in (d / "heartbeat.log").read_text(encoding="utf-8")


@needs_pwsh
def test_windows_heartbeat_falls_back_and_logs_failures_without_dying(heartbeat, stub, tmp_path):
    e, d = heartbeat
    stub.status["/runs?"] = 403                                      # can't read the runs: send anyway
    _beat(e, tmp_path, stub)
    assert _ticks(stub) == ["collect.yml", "discord.yml"]
    stub.status["/dispatches"] = 401                                 # token revoked: said plainly, exits cleanly
    _beat(e, tmp_path, stub)
    assert "GitHub refused the token (HTTP 401)" in (d / "heartbeat.log").read_text(encoding="utf-8")
    assert "Actions: Read and write" in (d / "heartbeat.log").read_text(encoding="utf-8")
    del stub.status["/dispatches"]
    stub.status["/runs?"] = 502                                      # anything else: an error line, as before
    stub.status["/dispatches"] = 502
    _beat(e, tmp_path, stub)
    assert "error:" in (d / "heartbeat.log").read_text(encoding="utf-8")


def _loop(e: dict, tmp_path: Path, stub: Stub, script: Path) -> subprocess.Popen:
    return subprocess.Popen([PWSH, "-NoProfile", "-NonInteractive", "-File", str(script), "-Api", stub.url, "-Pause", "1"],
                            env=e, cwd=tmp_path, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, encoding="utf-8")


def _wait_for(pred, seconds: float = 30) -> bool:
    import time
    end = time.time() + seconds
    while time.time() < end:
        if pred():
            return True
        time.sleep(0.2)
    return False


@needs_pwsh
def test_windows_heartbeat_loop_asks_a_refused_token_once_an_hour_and_stops_when_reinstalled(heartbeat, stub, tmp_path):
    """The running loop: a refused token is said once and not asked again every minute; a re-install (the script
    file replaced) and an uninstall (the token removed) stop it, so the task's next start runs the new version."""
    e, d = heartbeat
    script = d / "wowgold-heartbeat.ps1"
    shutil.copy(REPO / "windows/wowgold-heartbeat.ps1", script)
    stub.status["/dispatches"] = 401
    p = _loop(e, tmp_path, stub, script)
    try:
        log = d / "heartbeat.log"
        assert _wait_for(lambda: log.exists() and "refused the token" in log.read_text(encoding="utf-8"))
        n = len(stub.requests)
        import time
        time.sleep(4)                                                # four more loops, no new requests
        assert len(stub.requests) == n and log.read_text(encoding="utf-8").count("refused the token") == 1
        script.write_text(script.read_text(encoding="utf-8") + "\n# a new version\n", encoding="utf-8")
        assert _wait_for(lambda: p.poll() is not None), "the old loop kept running after a re-install"
        assert p.returncode == 0 and "a new version was installed" in log.read_text(encoding="utf-8")
    finally:
        p.kill()
        p.wait()
    del stub.status["/dispatches"]
    p = _loop(e, tmp_path, stub, script)
    try:
        assert _wait_for(lambda: len(_ticks(stub)) >= 1)
        (d / "token.xml").unlink()                                   # uninstalled
        assert _wait_for(lambda: p.poll() is not None), "the loop kept running without its token"
        assert "stopping" in (d / "heartbeat.log").read_text(encoding="utf-8")
    finally:
        p.kill()
        p.wait()


# ============================================================================= PowerShell 5.1 compatibility
PS_SCRIPTS = ["windows/install.ps1", "windows/wowgold-heartbeat.ps1", "windows/install-sync.ps1", "windows/wowgold-sync.ps1",
              "friends/windows/scout-upload.ps1"]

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
