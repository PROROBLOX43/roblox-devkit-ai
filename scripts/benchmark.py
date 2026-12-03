"""Time every DevKit MCP tool on the bundled fixtures and examples.

    python scripts/benchmark.py [--runs 5] [--out benchmarks/RESULTS.md]

Calls the tool functions directly (no MCP transport), with external tools turned off where the tool allows it,
so the numbers measure the DevKit's own code. Reports the median and the slowest run in milliseconds.
"""

from __future__ import annotations

import argparse
import os
import platform
import statistics
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "mcp" / "src"))
os.environ["ROBLOX_DEVKIT_ROOTS"] = str(ROOT)

from roblox_devkit_mcp import __version__, server  # noqa: E402

TARGETS = {
    "vulnerable-game (7 scripts)": "mcp/tests/fixtures/vulnerable-game",
    "demo-game (8 scripts)": "examples/demo-game",
}
ASSETS = {
    "Coin.glb": "examples/blender-prop/export/Coin.glb",
    "Kart.fbx": "examples/vehicle-starter/blender/export/Kart.fbx",
}


def timed(fn, runs: int):
    samples = []
    for _ in range(runs):
        start = time.perf_counter()
        fn()
        samples.append((time.perf_counter() - start) * 1000)
    return statistics.median(samples), max(samples)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--runs", type=int, default=5)
    parser.add_argument("--out", help="write a Markdown table here")
    args = parser.parse_args()

    rows = []
    for label, path in TARGETS.items():
        calls = {
            "project_analyze": lambda p=path: server.project_analyze(p),
            "project_validate": lambda p=path: server.project_validate(p),
            "luau_lint": lambda p=path: server.luau_lint(p, use_external=False),
            "remote_security_audit": lambda p=path: server.remote_security_audit(p),
            "performance_report": lambda p=path: server.performance_report(p),
            "naming_convention_check": lambda p=path: server.naming_convention_check(p),
            "dependency_audit": lambda p=path: server.dependency_audit(p),
            "release_validate": lambda p=path: server.release_validate(p, use_external=False),
        }
        for tool, fn in calls.items():
            rows.append((tool, label, *timed(fn, args.runs)))
    for label, path in ASSETS.items():
        rows.append(("asset_export_validate", label, *timed(lambda p=path: server.asset_export_validate(p), args.runs)))
        rows.append(("asset_budget_check", label, *timed(lambda p=path: server.asset_budget_check(p), args.runs)))
    rows.append(("devkit_doctor", "-", *timed(server.devkit_doctor, args.runs)))

    lines = [
        f"DevKit {__version__}, Python {platform.python_version()}, {platform.system()} {platform.machine()}, "
        f"{os.cpu_count()} CPUs, {args.runs} runs each, external tools off.",
        "",
        "| Tool | Target | Median (ms) | Slowest (ms) |",
        "| --- | --- | ---: | ---: |",
    ]
    lines += [f"| `{tool}` | {target} | {median:.1f} | {worst:.1f} |" for tool, target, median, worst in rows]
    text = "\n".join(lines) + "\n"
    if args.out:
        Path(args.out).write_text(text, encoding="utf-8")
    print(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
