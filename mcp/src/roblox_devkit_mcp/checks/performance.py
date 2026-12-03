"""Static performance review of scripts and place files.

This finds patterns that are known to cost frame time, memory or bandwidth. It does not
measure anything: real numbers come from the MicroProfiler, Developer Console and Studio's
Performance Simulator. Reports say "likely cost", never "X FPS faster".
"""
from __future__ import annotations

import re
from typing import List

from ..findings import Finding
from ..luau_text import block_end, function_at, line_of, line_text
from ..project import Project, Script

PER_FRAME = re.compile(r"\b(RenderStepped|Heartbeat|Stepped|PreRender|PreAnimation|PreSimulation|PostSimulation)\s*:\s*Connect\s*\(")
HEAVY_IN_FRAME = [
    (re.compile(r"\bInstance\.new\s*\("), "Creates instances every frame (garbage + replication). Pool or reuse them."),
    (re.compile(r":\s*GetDescendants\s*\("), "Walks the whole subtree every frame. Cache the list and update it on DescendantAdded/Removing."),
    (re.compile(r":\s*FindFirstChild\s*\([^)]*,\s*true\s*\)"), "Recursive FindFirstChild every frame. Cache the reference."),
    (re.compile(r":\s*(FireServer|FireAllClients|FireClient)\s*\("), "Sends a network message every frame. Send on change or throttle to a few times a second."),
    (re.compile(r":\s*Clone\s*\("), "Clones instances every frame. Pool them."),
    (re.compile(r":\s*GetPlayers\s*\(\s*\)\s*\)?\s*do"), "Loops over all players every frame; usually fine on small servers, but consider a slower tick."),
    (re.compile(r"\bworkspace\s*:\s*(Raycast|GetPartBoundsInBox|GetPartBoundsInRadius|GetPartsInPart|Blockcast|Spherecast)\s*\("),
     "Spatial query every frame. Fine in moderation; throttle if this runs for many objects."),
]
DEPRECATED = [
    (re.compile(r"(?<![\w.:])wait\s*\("), "wait()", "task.wait()", "wait() throttles and can resume late; task.wait() is precise."),
    (re.compile(r"(?<![\w.:])spawn\s*\("), "spawn()", "task.spawn()", "spawn() delays a frame and can be throttled."),
    (re.compile(r"(?<![\w.:])delay\s*\("), "delay()", "task.delay()", "delay() is throttled like wait()."),
    (re.compile(r":\s*connect\s*\("), ":connect()", ":Connect()", "Lowercase connect is deprecated."),
]


def _f(script: Script, line: int, severity: str, rule: str, message: str, fix: str) -> Finding:
    return Finding(severity, rule, message, script.where, line, line_text(script.source, line)[:160], fix)


def _loop_bodies(code: str):
    """Yield (start, end, header) of while/for/repeat loops."""
    for m in re.finditer(r"\b(while\b[^\n]*?\bdo|for\b[^\n]*?\bdo|repeat)\b", code):
        start = m.end() - (2 if m.group(0).endswith("do") else len("repeat"))
        end = block_end(code, start)
        yield start, end, m.group(0)


def _audit_script(script: Script, out: List[Finding], max_prints: int = 10) -> None:
    code = script.code

    for pattern, old, new, why in DEPRECATED:
        hits = list(pattern.finditer(code))
        if hits:
            out.append(_f(script, line_of(code, hits[0].start()), "warning", "deprecated-api",
                          f"{old} used {len(hits)} time(s). {why}", f"Replace with {new}."))

    for m in re.finditer(r"\bwhile\s+wait\s*\(", code):
        out.append(_f(script, line_of(code, m.start()), "warning", "while-wait-loop",
                      "`while wait() do` hides the loop condition and uses deprecated wait().",
                      "Use `while condition do ... task.wait(interval) end`."))

    for start, end, header in _loop_bodies(code):
        body = code[start:end]
        if header.startswith("while true") or header.startswith("repeat"):
            if not re.search(r"\b(task\.wait|wait|coroutine\.yield|:\s*Wait\s*\(|Heartbeat:Wait|RenderStepped:Wait|"
                             r"break|return)\b", body):
                out.append(_f(script, line_of(code, start), "error", "unyielding-loop",
                              "Infinite loop without a yield or exit. This freezes the script (and the client "
                              "or server) as soon as it runs.",
                              "Add task.wait() inside the loop or give it a real exit condition."))
        if re.search(r":\s*Connect\s*\(", body):
            out.append(_f(script, line_of(code, start), "info", "connect-in-loop",
                          "Connections are created inside a loop. Unless the objects are destroyed or the "
                          "connections disconnected, they pile up (memory + repeated callbacks).",
                          "Keep the connections in a table and Disconnect() them, or connect once outside the loop."))
        if re.search(r":\s*FireAllClients\s*\(", body) and header.startswith("while"):
            out.append(_f(script, line_of(code, start), "warning", "broadcast-in-loop",
                          "FireAllClients inside a loop sends to every player each iteration.",
                          "Send only when the value changes, batch updates, or use replicated attributes."))

    for m in PER_FRAME.finditer(code):
        func = function_at(code, m.end())
        if not func:
            continue
        for pattern, why in HEAVY_IN_FRAME:
            hit = pattern.search(func.body)
            if hit:
                out.append(_f(script, line_of(code, func.start + hit.start()), "warning", "heavy-per-frame",
                              f"Inside a {m.group(1)} callback: {why}", "Move it out of the per-frame callback or throttle it."))

    prints = len(re.findall(r"(?<![\w.:])print\s*\(", code))
    if prints > max_prints:
        out.append(Finding("info", "print-spam", f"{prints} print() calls. Output spam costs time on busy servers "
                           "and buries real errors.", script.where, None, None,
                           "Remove debug prints or gate them behind a DEBUG flag."))


def audit(project: Project) -> List[Finding]:
    out: List[Finding] = []
    max_prints = int(project.config.get("max_prints", 10))
    for script in project.scripts:
        _audit_script(script, out, max_prints)
    for place in project.places:
        stats = place.as_dict()
        if stats["base_parts"] > 5000 and place.streaming_enabled is False:
            out.append(Finding("warning", "streaming-disabled",
                               f"{stats['base_parts']} parts with StreamingEnabled off: every client loads the "
                               "whole map, which hurts low-memory phones most.", place.file, None, None,
                               "Turn on Workspace.StreamingEnabled and test that scripts wait for streamed parts."))
        if stats["unanchored_parts"] > 300:
            out.append(Finding("warning", "many-unanchored-parts",
                               f"{stats['unanchored_parts']} unanchored parts. Each is simulated by physics.",
                               place.file, None, None, "Anchor static scenery; weld moving assemblies together."))
        if stats["lights_with_shadows"] > 20:
            out.append(Finding("warning", "many-shadow-lights",
                               f"{stats['lights_with_shadows']} lights cast shadows. Shadowed local lights are expensive, "
                               "especially on mobile.", place.file, None, None,
                               "Turn off Shadows on small/decorative lights."))
        for path in stats["high_rate_emitters"][:5]:
            out.append(Finding("info", "high-rate-particles", "ParticleEmitter Rate over 100.", f"{place.file}: {path}",
                               None, None, "Lower Rate/Lifetime or use fewer, larger particles."))
    return out
