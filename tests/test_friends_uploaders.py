"""The friends' uploaders (friends/mac, friends/windows): what a friend who is not a programmer meets.

The Mac script runs here for real in bash, with `curl` and `launchctl` replaced by stubs on PATH and HOME in a
temporary folder: install (found or dragged game folder, a pasted link, re-runs), check, send (sent, offline,
switched-off link, a file too big, a file the game is still writing) and the status it leaves for the addon. The
PowerShell script can't run here: it is read for the mistakes that would stop it before its first line runs.
"""

import json
import os
import re
import shutil
import subprocess
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
MAC = REPO / "friends" / "mac" / "scout-upload.sh"
WIN = REPO / "friends" / "windows" / "scout-upload.ps1"
SCOUT_VERSION = re.search(r"^## Version: *(\S+)", (REPO / "addon" / "WowGoldScout" / "WowGoldScout.toc")
                          .read_text(encoding="utf-8"), re.M).group(1)
URL = "https://discord.com/api/webhooks/123456789012345678/AbC-def_ghi"

CURL = r"""#!/bin/bash
# records each call; answers with the code the test asked for (GET: link check, POST: an upload)
cfg="" post="" file=""
while [ $# -gt 0 ]; do
  case "$1" in
    -K) cfg="$2"; shift ;;
    -F) post=1; file="${2#*=@}"; file="${file%%;*}"; shift ;;
  esac
  shift
done
url="$(sed -n 's/^url = "\(.*\)"$/\1/p' "$cfg")"
n=$(ls "$STUB_DIR" | grep -c '^call' || true)
if [ -n "$post" ]; then
  cp "$file" "$STUB_DIR/sent$n.lua"
  printf '{"post": true, "url": "%s"}\n' "$url" > "$STUB_DIR/call$n.json"
  printf '%s' "${STUB_POST:-200}"
else
  printf '{"post": false, "url": "%s"}\n' "$url" > "$STUB_DIR/call$n.json"
  printf '%s' "${STUB_GET:-200}"
fi
"""

LAUNCHCTL = r"""#!/bin/bash
echo "$*" >> "$STUB_DIR/launchctl.log"
case "$1" in
  bootstrap) touch "$STUB_DIR/loaded" ;;
  bootout) rm -f "$STUB_DIR/loaded" ;;
  print|list) [ -f "$STUB_DIR/loaded" ] ;;
esac
"""

SAVED = 'WowGoldScoutDB = {\n  ["v"] = 1,\n  ["obs"] = {\n  },\n}\n'


@pytest.fixture
def mac(tmp_path):
    if not shutil.which("bash") or not shutil.which("shasum"):
        pytest.skip("needs bash and shasum")
    home = tmp_path / "home"
    stubs = tmp_path / "stubs"
    calls = tmp_path / "calls"
    for d in (home, stubs, calls):
        d.mkdir()
    for name, text in (("curl", CURL), ("launchctl", LAUNCHCTL)):
        (stubs / name).write_text(text, encoding="utf-8")
        (stubs / name).chmod(0o755)

    class Mac:
        def __init__(self):
            self.home, self.calls = home, calls
            self.env = {**os.environ, "HOME": str(home), "PATH": f"{stubs}:{os.environ['PATH']}",
                        "STUB_DIR": str(calls)}
            self.env.pop("WOW_DIR", None)
            self.app = home / "Library" / "Application Support" / "GoblinScout"

        def game(self, where="Applications/World of Warcraft/_forever_", account="ACCOUNT1"):
            g = home / where
            (g / "WTF" / "Account" / account / "SavedVariables").mkdir(parents=True)
            return g

        def saved(self, game, text=SAVED, account="ACCOUNT1"):
            f = game / "WTF" / "Account" / account / "SavedVariables" / "WowGoldScout.lua"
            f.write_text(text, encoding="utf-8")
            return f

        def run(self, *args, stdin="", script=MAC, **env):
            r = subprocess.run(["bash", str(script), *args], input=stdin, capture_output=True, text=True,
                               env={**self.env, **env}, timeout=60, encoding="utf-8")
            return r

        def posts(self):
            out = []
            for f in sorted(calls.glob("call*.json"), key=lambda p: int(p.stem[4:])):
                c = json.loads(f.read_text(encoding="utf-8"))
                if c["post"]:
                    out.append(c)
            return out

        def log(self):
            p = self.app / "upload.log"
            return p.read_text(encoding="utf-8") if p.exists() else ""

    return Mac()


def test_install_finds_the_game_copies_the_addon_and_starts_the_agent(mac):
    game = mac.game()
    r = mac.run("install", stdin=URL + "\n")
    assert r.returncode == 0, r.stderr
    assert f"Found World of Warcraft: Forever in: {game}" in r.stdout
    assert "The link works (checked with Discord, nothing posted)." in r.stdout
    addon = game / "Interface" / "AddOns" / "WowGoldScout"
    assert sorted(p.name for p in addon.iterdir()) == ["Scout.lua", "Upload.lua", "WowGoldScout.toc"]
    conf = mac.app / "config"
    assert oct(conf.stat().st_mode & 0o777) == "0o600" and URL in conf.read_text(encoding="utf-8")
    assert (mac.app / "scout-upload.sh").exists()
    plist = (mac.home / "Library" / "LaunchAgents" / "com.goblinscout.upload.plist").read_text(encoding="utf-8")
    assert "<integer>600</integer>" in plist and str(mac.app / "scout-upload.sh") in plist
    assert (mac.calls / "loaded").exists()
    assert not mac.posts()                       # installing posts nothing
    assert URL not in r.stdout + r.stderr        # the link is never echoed


def test_a_dragged_folder_with_spaces_and_the_world_of_warcraft_folder_above_it(mac):
    game = mac.game("My Games/World of Warcraft/_forever_")
    dragged = str(game.parent).replace(" ", "\\ ") + " "         # what Terminal types when a folder is dropped
    r = mac.run("install", stdin=dragged + "\n" + URL + "\n")
    assert r.returncode == 0, r.stderr
    assert (game / "Interface" / "AddOns" / "WowGoldScout" / "Scout.lua").exists()


def test_a_classic_era_folder_or_a_bad_link_says_what_to_do(mac):
    era = mac.home / "WoW" / "_classic_era_"
    era.mkdir(parents=True)
    r = mac.run("install", stdin=f"'{era.parent}'\n")
    assert r.returncode == 1 and "has no _forever_ folder" in r.stderr and "What to do:" in r.stderr

    mac.game()
    r = mac.run("install", stdin="https://example.com/not-a-webhook\n")
    assert r.returncode == 1 and "isn't a Discord upload link" in r.stderr and "What to do:" in r.stderr
    assert not (mac.app / "config").exists()

    r = mac.run("install", stdin=URL + "\n", STUB_GET="404")
    assert r.returncode == 1 and "switched off or is incomplete" in r.stderr


def test_a_rerun_keeps_the_link_and_what_the_uploader_last_did(mac):
    game = mac.game()
    assert mac.run("install", stdin=URL + "\n").returncode == 0
    status = game / "Interface" / "AddOns" / "WowGoldScout" / "Upload.lua"
    status.write_text("GoblinScoutUpload = { t = 1, ok = true, bytes = 9, note = \"sent\" }\n", encoding="utf-8")
    r = mac.run("install", stdin="\n")                     # Enter: keep the link
    assert r.returncode == 0, r.stderr
    assert "Press Enter to keep the upload link" in r.stdout
    assert URL in (mac.app / "config").read_text(encoding="utf-8")
    assert "note = \"sent\"" in status.read_text(encoding="utf-8")


def test_send_once_per_change_and_the_status_the_game_reads(mac):
    game = mac.game()
    assert mac.run("install", stdin=URL + "\n").returncode == 0
    mac.saved(game)
    assert mac.run().returncode == 0
    posts = mac.posts()
    assert len(posts) == 1 and posts[0]["url"] == URL + "?wait=true"
    assert "sent (" in mac.log()
    status = (game / "Interface" / "AddOns" / "WowGoldScout" / "Upload.lua").read_text(encoding="utf-8")
    assert re.search(r"GoblinScoutUpload = \{ t = \d+, ok = true, bytes = \d+, note = \"sent\" \}", status)
    sent = sorted(mac.calls.glob("sent*.lua"))
    assert sent[0].read_text(encoding="utf-8") == SAVED

    assert mac.run().returncode == 0                       # unchanged: nothing sent
    assert len(mac.posts()) == 1
    mac.saved(game, SAVED.replace("1,", "2,"))
    assert mac.run().returncode == 0
    assert len(mac.posts()) == 2


@pytest.mark.parametrize("code,note,words", [("000", "offline", "no internet connection"),
                                             ("404", "link_off", "Ask the owner for a new one"),
                                             ("429", "rate_limited", "Discord asked to wait"),
                                             ("502", "http_502", "Discord answered http_502")])
def test_a_failed_send_is_retried_and_explained(mac, code, note, words):
    game = mac.game()
    assert mac.run("install", stdin=URL + "\n").returncode == 0
    mac.saved(game)
    assert mac.run(STUB_POST=code).returncode == 0
    assert words in mac.log()
    status = (game / "Interface" / "AddOns" / "WowGoldScout" / "Upload.lua").read_text(encoding="utf-8")
    assert f'ok = false, bytes = 0, note = "{note}"' in status
    # the next run sends it (a link Discord refused is tried again a day later: RECHECK=0 is that day)
    assert mac.run(RECHECK="0").returncode == 0
    assert len(mac.posts()) == 2


def test_a_file_too_big_or_half_written_is_not_sent(mac):
    game = mac.game()
    assert mac.run("install", stdin=URL + "\n").returncode == 0
    f = mac.saved(game, "WowGoldScoutDB = {\n  [\"obs\"] = {\n")          # the game is still writing it
    assert mac.run().returncode == 0
    assert not mac.posts() and "still writing" in mac.log()
    with f.open("w", encoding="utf-8") as fh:
        fh.write("WowGoldScoutDB = { d = \"" + "x" * 9_100_000 + "\" }\n")
    assert mac.run().returncode == 0
    assert not mac.posts() and "too large for Discord" in mac.log()
    assert 'note = "too_big"' in (game / "Interface" / "AddOns" / "WowGoldScout" / "Upload.lua").read_text(encoding="utf-8")


def test_check_says_what_is_set_up_and_sends_nothing(mac):
    r = mac.run("check")
    assert r.returncode == 1 and "Not set up yet" in r.stdout
    game = mac.game()
    assert mac.run("install", stdin=URL + "\n").returncode == 0
    mac.saved(game)
    r = mac.run("check")
    assert r.returncode == 0, r.stdout
    assert f"- Addon: installed, version {SCOUT_VERSION}" in r.stdout
    assert "- Upload link: works" in r.stdout and "- Background upload: running every 10 minutes" in r.stdout
    assert "would be sent on the next run" in r.stdout and "All good." in r.stdout
    assert not mac.posts() and URL not in r.stdout
    r = mac.run("check", STUB_GET="404")
    assert r.returncode == 1 and "switched off or mistyped" in r.stdout


def test_uninstall_stops_the_agent(mac):
    mac.game()
    assert mac.run("install", stdin=URL + "\n").returncode == 0
    r = mac.run("uninstall")
    assert r.returncode == 0 and "Stopped" in r.stdout
    assert not (mac.home / "Library" / "LaunchAgents" / "com.goblinscout.upload.plist").exists()
    assert not (mac.calls / "loaded").exists()


def test_no_link_saved_sends_nothing(mac):
    game = mac.game()
    mac.saved(game)
    assert mac.run().returncode == 0
    assert not mac.posts() and "no upload link" in mac.log()


# ------------------------------------------------------------------------------------------ Windows, read only
def _ps_code() -> str:
    """The script without its comments and here-strings' insides left alone (good enough for the checks below)."""
    return "\n".join(ln for ln in WIN.read_text(encoding="utf-8").splitlines() if not ln.lstrip().startswith("#"))


def test_powershell_strings_never_put_a_colon_right_after_a_variable():
    """`"in $WowDir: is"` is a parse error in PowerShell ($name: reads as a drive), so the whole script would not run.
    `${WowDir}:` or `$($WowDir):` are the ways to write it."""
    bad = []
    for n, ln in enumerate(_ps_code().splitlines(), 1):
        for s in re.findall(r'"(?:[^"`]|`.)*"', ln):
            for m in re.finditer(r"\$(\w+):", s):
                if m.group(1).lower() not in ("env", "script", "global", "local", "private", "using"):
                    bad.append((n, s))
    assert not bad, bad


def test_powershell_braces_and_parentheses_balance():
    code = re.sub(r'"(?:[^"`]|`.)*"|\'[^\']*\'', '""', _ps_code())
    for a, b in ("{}", "()"):
        assert code.count(a) == code.count(b), (a, code.count(a), code.count(b))


def test_powershell_has_the_same_commands_and_messages_as_the_mac():
    src = WIN.read_text(encoding="utf-8")
    for word in ("[switch]$Install", "[switch]$Uninstall", "[switch]$Check", "Upload.lua", "link_off", "offline",
                 "too_big", "rate_limited", "Problem:", "What to do:", "?wait=true"):
        assert word in src, word
    # the same link rule on both sides
    mac_re = re.search(r"WEBHOOK_RE='(.*)'", MAC.read_text(encoding="utf-8")).group(1)
    assert mac_re in src
