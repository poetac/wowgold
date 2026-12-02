"""Minimal, safe parser for WoW SavedVariables files (Lua table literals only; nothing is executed)."""

from __future__ import annotations

import re
from typing import Any

_TOKEN = re.compile(
    r"""
    (?P<ws>\s+)
  | (?P<comment>--[^\n]*)
  | (?P<string>"(?:\\.|[^"\\])*"|'(?:\\.|[^'\\])*')
  | (?P<number>-?(?:0[xX][0-9a-fA-F]+|(?:\d+\.?\d*|\.\d+)(?:[eE][+-]?\d+)?))
  | (?P<name>[A-Za-z_][A-Za-z0-9_]*)
  | (?P<punct>[{}\[\]=,;])
    """,
    re.VERBOSE | re.DOTALL,
)

# Long brackets ([[...]], [==[...]==], and comments --[[...]]) are found with str.find, not a lazy regex: an
# unterminated opener would make `.*?` scan to the end at every position (quadratic: one 1 MB upload would take
# longer than the bot's whole run).
_LONG_OPEN = re.compile(r"(--)?\[(=*)\[")

_ESCAPES = {"n": "\n", "t": "\t", "r": "\r", "\\": "\\", '"': '"', "'": "'", "a": "\a", "b": "\b", "f": "\f", "v": "\v", "\n": "\n"}


class LuaParseError(ValueError):
    pass


def _unescape(s: str) -> str:
    out, i = [], 0
    while i < len(s):
        c = s[i]
        if c != "\\":
            out.append(c)
            i += 1
            continue
        i += 1
        if i >= len(s):
            break
        c = s[i]
        if c.isdigit():
            j = i
            while j < len(s) and j < i + 3 and s[j].isdigit():
                j += 1
            out.append(chr(int(s[i:j])))
            i = j
            continue
        out.append(_ESCAPES.get(c, c))
        i += 1
    raw = "".join(out)
    try:  # WoW writes UTF-8 bytes; \ddd escapes produce latin-1 code points that should be re-decoded
        return raw.encode("latin-1").decode("utf-8")
    except (UnicodeEncodeError, UnicodeDecodeError):
        return raw


def _tokens(text: str):
    pos = 0
    n = len(text)
    while pos < n:
        if text[pos] in "-[":
            lo = _LONG_OPEN.match(text, pos)
            if lo:
                close = "]" + lo.group(2) + "]"
                end = text.find(close, lo.end())
                if end < 0:
                    raise LuaParseError(f"unfinished long bracket at {pos}")
                if not lo.group(1):
                    body = text[lo.end():end]
                    for nl in ("\r\n", "\n\r", "\n", "\r"):     # Lua skips a newline right after the opener
                        if body.startswith(nl):
                            body = body[len(nl):]
                            break
                    yield ("str", body)
                pos = end + len(close)
                continue
        m = _TOKEN.match(text, pos)
        if not m:
            raise LuaParseError(f"unexpected character {text[pos]!r} at {pos}")
        pos = m.end()
        if m.group("ws") is not None or m.group("comment") is not None:
            continue
        if m.group("string") is not None:
            yield ("str", _unescape(m.group("string")[1:-1]))
        elif m.group("number") is not None:
            t = m.group("number")
            if t.lower().startswith(("0x", "-0x")):
                yield ("num", int(t, 16))
            elif re.fullmatch(r"-?\d+", t):
                yield ("num", int(t))
            else:
                yield ("num", float(t))
        elif m.group("name") is not None:
            v = m.group("name")
            if v == "true":
                yield ("val", True)
            elif v == "false":
                yield ("val", False)
            elif v == "nil":
                yield ("val", None)
            else:
                yield ("name", v)
        else:
            yield ("p", m.group("punct"))
    yield ("eof", None)


class _Parser:
    def __init__(self, text: str):
        self.toks = list(_tokens(text))
        self.i = 0

    def peek(self):
        return self.toks[self.i]

    def take(self):
        t = self.toks[self.i]
        self.i += 1
        return t

    def expect(self, kind, val=None):
        t = self.take()
        if t[0] != kind or (val is not None and t[1] != val):
            raise LuaParseError(f"expected {kind} {val!r}, got {t}")
        return t

    def value(self) -> Any:
        k, v = self.peek()
        if k == "p" and v == "{":
            return self.table()
        if k in ("str", "num", "val"):
            self.take()
            return v
        raise LuaParseError(f"unexpected token {self.peek()}")

    def table(self):
        self.expect("p", "{")
        d: dict = {}
        arr: list = []
        while True:
            k, v = self.peek()
            if k == "p" and v == "}":
                self.take()
                break
            if k == "p" and v == "[":
                self.take()
                key = self.value()
                self.expect("p", "]")
                self.expect("p", "=")
                d[key] = self.value()
            elif k == "name" and self.toks[self.i + 1] == ("p", "="):
                self.take()
                self.take()
                d[v] = self.value()
            else:
                arr.append(self.value())
            k, v = self.peek()
            if k == "p" and v in (",", ";"):
                self.take()
        if arr and not d:
            return arr
        for idx, item in enumerate(arr, start=1):
            d.setdefault(idx, item)
        if d and all(isinstance(key, int) for key in d) and sorted(d) == list(range(1, len(d) + 1)):
            return [d[i] for i in range(1, len(d) + 1)]
        return d

    def chunk(self) -> dict:
        out = {}
        while self.peek()[0] != "eof":
            name = self.expect("name")[1]
            self.expect("p", "=")
            out[name] = self.value()
            if self.peek() == ("p", ";"):
                self.take()
        return out


def parse_savedvariables(text: str) -> dict:
    """Parse a SavedVariables file into {global_name: python_value}."""
    return _Parser(text).chunk()


def to_lua(value: Any, indent: int = 0) -> str:
    """Serialize Python data to a Lua table literal (tests write SavedVariables with it).

    numpy scalars are converted explicitly (np.bool_ must become true/false: the string "False" is truthy in Lua),
    and an unknown type raises instead of being written as its str()."""
    pad = "\t" * indent
    try:  # numpy is optional here: convert its scalars to the Python ones
        import numpy as _np

        if isinstance(value, _np.bool_):
            value = bool(value)
        elif isinstance(value, _np.integer):
            value = int(value)
        elif isinstance(value, _np.floating):
            value = float(value)
    except ImportError:  # pragma: no cover
        pass
    if value is None:
        return "nil"
    if value is True:
        return "true"
    if value is False:
        return "false"
    if isinstance(value, int):
        return str(value)
    if isinstance(value, float):
        if value != value or value in (float("inf"), float("-inf")):
            return "nil"
        return repr(round(value, 6))
    if isinstance(value, str):
        s = value.replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n").replace("\r", "")
        return f'"{s}"'
    if isinstance(value, (list, tuple)):
        if not value:
            return "{}"
        inner = ",\n".join(f"{pad}\t{to_lua(v, indent + 1)}" for v in value)
        return "{\n" + inner + f",\n{pad}}}"
    if isinstance(value, dict):
        if not value:
            return "{}"
        parts = []
        for k, v in value.items():
            if type(k).__module__ == "numpy":
                k = k.item()
            if isinstance(k, bool):
                key = f"[{str(k).lower()}]"
            elif isinstance(k, int):
                key = f"[{k}]"
            elif isinstance(k, str) and re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", k) and k not in _LUA_KEYWORDS:
                key = k
            else:
                key = f"[{to_lua(str(k))}]"
            parts.append(f"{pad}\t{key} = {to_lua(v, indent + 1)}")
        return "{\n" + ",\n".join(parts) + f",\n{pad}}}"
    raise TypeError(f"to_lua: can't write {type(value).__name__} as Lua (convert it first)")


_LUA_KEYWORDS = {
    "and", "break", "do", "else", "elseif", "end", "false", "for", "function", "goto", "if", "in", "local", "nil",
    "not", "or", "repeat", "return", "then", "true", "until", "while",
}
