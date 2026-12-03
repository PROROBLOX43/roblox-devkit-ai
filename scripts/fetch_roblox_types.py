"""Download Roblox API type definitions for luau-lsp (used by the luau_typecheck tool).

    python fetch_roblox_types.py [--project PATH] [--security none|plugin]

Saves to <project>/.devkit/globalTypes.d.luau. Definitions come from the luau-lsp project
(github.com/JohnnyMorganz/luau-lsp, MIT). Use "none" for game scripts (default), "plugin" for Studio plugins.
Standard library only.
"""
import argparse
import sys
import urllib.request
from pathlib import Path

URLS = {
    "none": "https://raw.githubusercontent.com/JohnnyMorganz/luau-lsp/main/scripts/globalTypes.None.d.luau",
    "plugin": "https://raw.githubusercontent.com/JohnnyMorganz/luau-lsp/main/scripts/globalTypes.PluginSecurity.d.luau",
}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--project", default=".", help="project folder (default: current folder)")
    parser.add_argument("--security", choices=URLS, default="none")
    args = parser.parse_args()

    target_dir = Path(args.project).resolve() / ".devkit"
    target_dir.mkdir(parents=True, exist_ok=True)
    target = target_dir / "globalTypes.d.luau"
    print(f"Downloading {URLS[args.security]} ...")
    with urllib.request.urlopen(URLS[args.security], timeout=60) as resp:
        data = resp.read()
    if len(data) < 100_000 or b"declare" not in data[:20_000]:
        print("Download doesn't look like a Luau definitions file; not saving.", file=sys.stderr)
        return 1
    target.write_bytes(data)
    print(f"Saved {len(data) // 1024} KB to {target}")
    print("Tip: add .devkit/ to your .gitignore.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
