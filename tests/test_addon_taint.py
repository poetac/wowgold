"""Neither addon assigns a global that belongs to the game.

An addon that writes one of the game's own globals taints it, even when it writes back the same value: the game's code
that reads it later runs tainted, and a protected call it makes (a typed /cast, a macro, a quest item) is blocked with
"<addon> has been blocked from an action only available to the Blizzard UI". Goblin Scout 0.3.1 did this with
`SlashCmdList = SlashCmdList or {}` and the owner got that popup in the Hinterlands (Dec 28, 2026). Writing a key of
a game table (`SlashCmdList["GOBLINSCOUT"] = ...`, `StaticPopupDialogs["X"] = ...`) is the supported way and is fine.

The game's globals are every name the mocked WoW of test_addon.py defines, plus the ones below that the mock leaves
out but the real client has."""

import re
from pathlib import Path

import pytest

pytest.importorskip("lupa")

from test_addon import MOCK  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
GAME_GLOBALS = {
    "SlashCmdList", "hash_SlashCmdList", "StaticPopupDialogs", "UISpecialFrames", "UIParent", "WorldFrame",
    "GameTooltip", "ItemRefTooltip", "ShoppingTooltip1", "ShoppingTooltip2", "DEFAULT_CHAT_FRAME", "ChatFrame1",
    "SELECTED_CHAT_FRAME", "ChatEdit_ParseText", "ChatEdit_SendText", "MacroEditBox", "TooltipDataProcessor",
    "C_Timer", "C_AuctionHouse", "C_Item", "C_Container", "Enum", "CreateFrame", "hooksecurefunc",
}
# `Name =` or `A, B =` at the start of a statement, not `local`, not `==`
ASSIGN = re.compile(r"^\s*(?!local\b)([A-Za-z_]\w*(?:\s*,\s*[A-Za-z_]\w*)*)\s*=(?!=)")


def game_globals() -> set[str]:
    try:
        from lupa.lua51 import LuaRuntime
    except ImportError:
        from lupa import LuaRuntime
    lua = LuaRuntime(unpack_returned_tuples=True)
    lua.execute(MOCK)
    return {k for k in lua.globals().keys() if isinstance(k, str)} | GAME_GLOBALS


def writes(names: set[str]) -> list[str]:
    hits = []
    for f in sorted((ROOT / "addon").glob("*/*.lua")):
        for i, line in enumerate(f.read_text(encoding="utf-8").splitlines(), 1):
            m = ASSIGN.match(line)
            if not m:
                continue
            for n in re.split(r"\s*,\s*", m.group(1)):
                if n in names:
                    hits.append(f"{f.relative_to(ROOT)}:{i}: {line.strip()}")
    return hits


def test_no_addon_assigns_a_game_global():
    assert writes(game_globals()) == []


def test_the_check_catches_the_0_3_1_line():
    assert ASSIGN.match("SlashCmdList = SlashCmdList or {}").group(1) == "SlashCmdList"
    assert ASSIGN.match('SlashCmdList["GOBLINSCOUT"] = slash') is None
    assert ASSIGN.match("local SlashCmdList = {}") is None
    assert ASSIGN.match("if SlashCmdList == nil then") is None
