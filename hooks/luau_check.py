"""PostToolUse hook: after Claude writes or edits a .luau/.lua file, check it right away.

- Syntax errors (via StyLua's Luau parser, if StyLua is installed)
- Backdoor-style patterns that should never appear in game code (require(assetId), loadstring)

Findings go back to Claude as context; nothing is blocked or modified. Silent when all is well.
Standard library only, so it runs anywhere `uv run` does.
"""
import json
import re
import shutil
import subprocess
import sys

DANGEROUS = [
    (re.compile(r"\brequire\s*\(\s*\d{5,}\s*\)"), "require(<asset id>) loads unreviewed code at runtime"),
    (re.compile(r"\bloadstring\s*\("), "loadstring() runs strings as code"),
    (re.compile(r"\b(get|set)fenv\s*\("), "getfenv/setfenv tampers with environments"),
]


def strip_comments(text: str) -> str:
    text = re.sub(r"--\[(=*)\[.*?\]\1\]", "", text, flags=re.S)
    return re.sub(r"--[^\n]*", "", text)


def main() -> int:
    try:
        event = json.load(sys.stdin)
    except (json.JSONDecodeError, ValueError):
        return 0
    path = (event.get("tool_input") or {}).get("file_path") or ""
    if not path.endswith((".luau", ".lua")):
        return 0
    notes = []
    stylua = shutil.which("stylua")
    if stylua:
        try:
            proc = subprocess.run([stylua, "--check", path], capture_output=True, text=True, timeout=15,
                                  encoding="utf-8", errors="replace")
            if "error parsing" in proc.stderr:
                details = [l.strip(" -") for l in proc.stderr.splitlines() if l.strip().startswith("-")]
                notes.append(f"Syntax error in {path}: " + "; ".join(details[:3]))
        except (OSError, subprocess.TimeoutExpired):
            pass
    try:
        with open(path, encoding="utf-8", errors="replace") as fh:
            code = strip_comments(fh.read())
        for pattern, why in DANGEROUS:
            m = pattern.search(code)
            if m:
                line = code.count("\n", 0, m.start()) + 1
                notes.append(f"{path}:{line} uses {m.group(0).strip()}: {why}. Game code from DevKit shouldn't need it.")
    except OSError:
        pass
    if notes:
        print(json.dumps({"hookSpecificOutput": {"hookEventName": "PostToolUse",
                                                 "additionalContext": " ".join(notes)}}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
