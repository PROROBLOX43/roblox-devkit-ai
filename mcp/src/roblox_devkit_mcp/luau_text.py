"""Small, dependency-free helpers for scanning Luau source.

These are not a parser. They give the static checks two things they need to avoid
false positives: source with comments and string contents blanked out (so `-- wait(1)`
or "require(123)" inside a string don't match), and a way to find the body of a
function or block. Line numbers are preserved everywhere.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Iterator, List, Optional, Tuple

_LONG_OPEN = re.compile(r"\[(=*)\[")


def _long_bracket_end(text: str, start: int, level: str) -> int:
    close = "]" + level + "]"
    end = text.find(close, start)
    return len(text) if end == -1 else end + len(close)


def strip_comments_and_strings(text: str, keep_strings: bool = False) -> str:
    """Return text with comments (and, unless keep_strings, string contents) replaced by spaces.

    Newlines are kept so line/column positions stay valid. String delimiters are kept so
    code like `x = ""` still looks like an assignment of a string.
    """
    out = list(text)
    i = 0
    n = len(text)

    def blank(a: int, b: int) -> None:
        for k in range(a, min(b, n)):
            if out[k] != "\n":
                out[k] = " "

    while i < n:
        ch = text[i]
        if ch == "-" and text.startswith("--", i):
            m = _LONG_OPEN.match(text, i + 2)
            if m:
                end = _long_bracket_end(text, m.end(), m.group(1))
            else:
                nl = text.find("\n", i)
                end = n if nl == -1 else nl
            blank(i, end)
            i = end
            continue
        if ch in "\"'`":
            j = i + 1
            while j < n:
                c = text[j]
                if c == "\\":
                    j += 2
                    continue
                if c == ch:
                    break
                if c == "\n" and ch != "`":
                    break  # unterminated; stop at end of line
                j += 1
            if not keep_strings:
                blank(i + 1, j)
            i = j + 1
            continue
        if ch == "[":
            m = _LONG_OPEN.match(text, i)
            if m:
                end = _long_bracket_end(text, m.end(), m.group(1))
                if not keep_strings:
                    blank(m.end(), end - len(m.group(0)))
                i = end
                continue
        i += 1
    return "".join(out)


def line_of(text: str, index: int) -> int:
    """1-based line number of a character index."""
    return text.count("\n", 0, index) + 1


def line_text(text: str, line: int) -> str:
    lines = text.splitlines()
    return lines[line - 1].strip() if 0 < line <= len(lines) else ""


_TOKEN = re.compile(r"\b(function|if|do|repeat|end|until)\b")
_EXPR_BEFORE = re.compile(r"(?:[=(,{\[]|\breturn|\band|\bor|\bnot|\bthen|\belse|\.\.)\s*$")


def _is_if_expression(code: str, if_index: int) -> bool:
    """Luau `local x = if a then b else c` has no `end`; detect it from what precedes `if`."""
    before = code[max(0, if_index - 40):if_index]
    return bool(_EXPR_BEFORE.search(before))


def block_end(code: str, start: int) -> int:
    """Given stripped code and the index of a block opener (`function`, `if`, `do`, `repeat`),
    return the index just after its matching `end`/`until`. Returns len(code) if unmatched.

    `while`/`for` loops open their block at `do`; `elseif`/`else`/`then` never open one.
    """
    depth = 0
    for m in _TOKEN.finditer(code, start):
        word = m.group(1)
        if word == "if" and _is_if_expression(code, m.start()):
            continue
        if word in ("function", "if", "do", "repeat"):
            depth += 1
        else:
            depth -= 1
            if depth == 0:
                return m.end()
    return len(code)


@dataclass
class FunctionBody:
    params: List[str]
    start: int  # index of `function`
    end: int
    body: str  # stripped code of the whole function


_FUNC_AT = re.compile(r"function\s*[\w.:]*\s*\(([^)]*)\)")


def function_at(code: str, index: int) -> Optional[FunctionBody]:
    """Parse the anonymous or named function that starts at or after `index` (first `function`)."""
    m = _FUNC_AT.search(code, index)
    if not m:
        return None
    params = [p.strip().split(":")[0].strip() for p in m.group(1).split(",") if p.strip()]
    end = block_end(code, m.start())
    return FunctionBody(params=params, start=m.start(), end=end, body=code[m.start():end])


def find_local_function(code: str, name: str) -> Optional[FunctionBody]:
    m = re.search(r"(?:local\s+)?function\s+" + re.escape(name) + r"\s*\(", code)
    if not m:
        m = re.search(r"(?:local\s+)?" + re.escape(name) + r"\s*=\s*function\s*\(", code)
        if not m:
            return None
    return function_at(code, m.start())


def iter_matches(pattern: re.Pattern, code: str) -> Iterator[Tuple[int, re.Match]]:
    for m in pattern.finditer(code):
        yield line_of(code, m.start()), m
