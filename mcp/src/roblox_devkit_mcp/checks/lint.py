"""Built-in Luau lint rules that need no external tools.

Selene and luau-lsp are far more thorough; these rules fill the gap when they aren't installed
and catch Roblox-specific style issues they don't cover.
"""
from __future__ import annotations

import re
from typing import List

from ..findings import Finding
from ..luau_text import line_of, line_text
from ..project import Project, Script

RULES = [
    (re.compile(r"\bInstance\.new\s*\(\s*[^,()]+,\s*[^)]+\)"), "warning", "instance-new-parent",
     "Instance.new(class, parent) parents before properties are set, which replicates every property change.",
     "Create the instance, set its properties, then set .Parent last."),
    (re.compile(r"\bgame\.Workspace\b"), "info", "game-workspace", "Use the `workspace` global.", "Replace game.Workspace with workspace."),
    (re.compile(r"\bgame\.(Players|ReplicatedStorage|ServerStorage|ServerScriptService|RunService|TweenService|"
                r"UserInputService|DataStoreService|MarketplaceService|HttpService|Lighting|SoundService|Debris)\b"),
     "info", "direct-service-index", "Services are indexed directly instead of with GetService.",
     "Use game:GetService(\"...\") once at the top of the script."),
    (re.compile(r"(?<![\w.:])tick\s*\(\s*\)"), "info", "tick", "tick() is discouraged: it depends on the local timezone and is less precise for timing.",
     "Use os.clock() for durations and os.time()/DateTime for timestamps."),
    (re.compile(r":\s*Remove\s*\(\s*\)"), "warning", "remove", ":Remove() is deprecated and leaks connections.", "Use :Destroy()."),
    (re.compile(r"\.Parent\.Parent\.Parent\.Parent\b"), "info", "deep-parent-chain",
     "Long .Parent chains break as soon as the hierarchy changes.", "Reference the target through a known service or attribute."),
]
# Roblox engine changes with a date or a replacement (from Studio's get_best_practices, December 2026).
JOINT_WRITE = re.compile(r"([A-Za-z_][\w.:\[\]\"'()]*?)\s*\.\s*(C0|C1)\s*=(?!=)")
JOINT_HINT = re.compile(r"Motor6D|motor|joint|Neck|Waist|RootJoint|Shoulder|Hip|Knee|Elbow|Ankle|Wrist", re.I)
MOTOR6D_CHECK = re.compile(r"(IsA|FindFirstChildOfClass|FindFirstChildWhichIsA)\s*\(\s*[\"']Motor6D[\"']")
CAS_BIND = re.compile(r"ContextActionService[\w\s]*:\s*BindAction(AtPriority)?\s*\(|\bCAS\s*:\s*BindAction")
MARKER = re.compile(r"--\s*(TODO|FIXME|XXX|HACK)\b[:\s]*(.*)", re.I)


def lint_script(script: Script) -> List[Finding]:
    out: List[Finding] = []
    code = script.code
    for pattern, severity, rule, message, fix in RULES:
        for m in pattern.finditer(code):
            line = line_of(code, m.start())
            out.append(Finding(severity, rule, message, script.where, line, line_text(script.source, line)[:160], fix))
    for m in MARKER.finditer(script.source):
        line = line_of(script.source, m.start())
        out.append(Finding("info", "todo-marker", f"{m.group(1).upper()}: {m.group(2).strip()[:120]}", script.where,
                           line, None, "Finish it or track it in an issue before release."))
    _engine_changes(script, out)
    if script.class_name == "ModuleScript" and script.source.strip() and not re.search(r"^return\b", code, re.M):
        out.append(Finding("error", "module-no-return", "ModuleScript never returns a value; require() will error.",
                           script.where, None, None, "Return the module table at the end."))
    return out


def _engine_changes(script: Script, out: List[Finding]) -> None:
    """Code that Roblox engine changes will break or that uses a system Roblox is retiring."""
    code, text = script.code, script.code_with_strings
    for m in JOINT_WRITE.finditer(text):
        receiver = m.group(1)
        variable = re.split(r"[.:\[(]", receiver)[0]
        defined = re.search(r"\blocal\s+" + re.escape(variable) + r"\b[^\n=]*=([^\n]*)", text[:m.start()])
        if JOINT_HINT.search(receiver) or (defined and JOINT_HINT.search(defined.group(1))):
            line = line_of(text, m.start())
            out.append(Finding(
                "warning", "avatar-joint-upgrade",
                f"Writes a character joint's {m.group(2)}. From 18 February 2027 every R15 avatar uses "
                "AnimationConstraint joints instead of Motor6Ds, and writing C0/C1 on them errors.",
                script.where, line, line_text(script.source, line)[:160],
                "Set joint.Transform = offset * joint.Transform in a client RunService.PreSimulation handler, "
                "or use IKControl for look-at. Test with StarterPlayer.AvatarJointUpgrade enabled."))
    for m in MOTOR6D_CHECK.finditer(text):
        line = line_of(text, m.start())
        out.append(Finding(
            "warning", "avatar-joint-upgrade",
            "Looks for Motor6D joints. From 18 February 2027 R15 avatars have AnimationConstraint joints, so this "
            "finds nothing on them.",
            script.where, line, line_text(script.source, line)[:160],
            "Find character joints by class AnimationConstraint (or by name) as well as Motor6D."))
    for m in CAS_BIND.finditer(code):
        line = line_of(code, m.start())
        out.append(Finding(
            "info", "context-action-service",
            "ContextActionService is being sunset; Roblox's default player scripts now use the Input Action System.",
            script.where, line, line_text(script.source, line)[:160],
            "For new code, use InputContext / InputAction / InputBinding (one binding per device)."))


def lint(project: Project) -> List[Finding]:
    out: List[Finding] = []
    for script in project.scripts:
        out.extend(lint_script(script))
    return out
