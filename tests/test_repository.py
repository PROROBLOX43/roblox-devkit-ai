"""Repository quality gates: plugin manifests, skills, agents, hooks, and every code sample in the docs.

Run from the repo root:  python -m unittest discover -s tests -v
StyLua (for Luau samples) is optional locally; CI installs it.
"""
import json
import re
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKILLS = ROOT / "skills"
AGENTS = ROOT / "agents"
PORTABLE_SKILL_FIELDS = {"name", "description", "license", "compatibility", "metadata", "allowed-tools"}
REQUIRED_SKILLS = {
    "roblox-dev", "game-architect", "luau-engineer", "blender-assets", "asset-pipeline", "map-builder",
    "ui-designer", "animation-engineer", "combat-systems", "vehicle-systems", "data-persistence",
    "network-security", "performance-audit", "bug-fixer", "playtest", "code-review", "economy-designer",
    "game-polish", "release-check", "studio-audit"}
AGENT_FIELDS = {"name", "description", "tools", "disallowedTools", "model", "color", "effort", "skills", "maxTurns",
                "memory", "background", "isolation", "omitClaudeMd"}


def frontmatter(path: Path):
    text = path.read_text(encoding="utf-8")
    if not text.startswith("---\n"):
        raise AssertionError(f"{path}: frontmatter must start on line 1")
    end = text.index("\n---", 4)
    fields = {}
    for line in text[4:end].splitlines():
        if not line.strip():
            continue
        key, _, value = line.partition(":")
        fields[key.strip()] = value.strip()
    return fields, text[end + 4:]


def code_blocks(text: str, lang: str):
    return re.findall(r"```" + lang + r"\n(.*?)```", text, re.S)


class ManifestTests(unittest.TestCase):
    def test_plugin_and_marketplace(self):
        plugin = json.loads((ROOT / ".claude-plugin" / "plugin.json").read_text())
        market = json.loads((ROOT / ".claude-plugin" / "marketplace.json").read_text())
        self.assertRegex(plugin["name"], r"^[a-z0-9]+(-[a-z0-9]+)*$")
        self.assertRegex(plugin["version"], r"^\d+\.\d+\.\d+$")
        self.assertEqual(market["plugins"][0]["name"], plugin["name"])
        self.assertEqual(market["plugins"][0]["source"], "./")
        changelog = (ROOT / "CHANGELOG.md").read_text()
        self.assertIn(f"## [{plugin['version']}]", changelog, "CHANGELOG must have an entry for the plugin version")
        pyproject = (ROOT / "mcp" / "pyproject.toml").read_text()
        self.assertIn(f'version = "{plugin["version"]}"', pyproject, "MCP package version must match the plugin")

    def test_mcp_config(self):
        cfg = json.loads((ROOT / ".mcp.json").read_text())
        server = cfg["mcpServers"]["roblox-devkit"]
        self.assertEqual(server["command"], "uvx")
        self.assertIn("${CLAUDE_PLUGIN_ROOT}/mcp", server["args"])
        for value in json.dumps(cfg).split('"'):
            self.assertFalse(re.match(r"^(/Users/|/home/|[A-Z]:\\\\)", value), f"hardcoded path: {value}")

    def test_hooks(self):
        hooks = json.loads((ROOT / "hooks" / "hooks.json").read_text())["hooks"]
        for event, groups in hooks.items():
            for group in groups:
                for hook in group["hooks"]:
                    self.assertEqual(hook["type"], "command")
                    for arg in hook.get("args", []):
                        if arg.startswith("${CLAUDE_PLUGIN_ROOT}/"):
                            self.assertTrue((ROOT / arg.split("/", 1)[1]).exists(), arg)

    def test_json_files_parse(self):
        for path in ROOT.rglob("*.json"):
            if any(p in path.parts for p in (".git", "node_modules", ".devkit")):
                continue
            json.loads(path.read_text(encoding="utf-8"))


class SkillTests(unittest.TestCase):
    def test_required_skills_exist(self):
        present = {p.parent.name for p in SKILLS.glob("*/SKILL.md")}
        self.assertTrue(REQUIRED_SKILLS <= present, REQUIRED_SKILLS - present)

    def test_skill_metadata_and_size(self):
        for skill in SKILLS.glob("*/SKILL.md"):
            fields, body = frontmatter(skill)
            self.assertEqual(fields.get("name"), skill.parent.name, skill)
            self.assertRegex(fields["name"], r"^[a-z0-9-]{1,64}$")
            desc = fields.get("description", "")
            self.assertTrue(40 <= len(desc) <= 1024, f"{skill}: description length {len(desc)}")
            self.assertNotIn("<", desc)
            self.assertTrue(set(fields) <= PORTABLE_SKILL_FIELDS, f"{skill}: non-portable fields {set(fields) - PORTABLE_SKILL_FIELDS}")
            self.assertLess(len(body.splitlines()), 200, f"{skill}: keep SKILL.md short; move detail to references/")

    def test_skill_links_resolve(self):
        for md in SKILLS.rglob("*.md"):
            for target in re.findall(r"\]\(([^)#]+)\)", md.read_text(encoding="utf-8")):
                if target.startswith(("http://", "https://")):
                    continue
                self.assertTrue((md.parent / target).exists(), f"{md}: broken link {target}")

    @unittest.skipUnless(shutil.which("stylua"), "StyLua not installed")
    def test_luau_samples_parse(self):
        docs = list(SKILLS.rglob("*.md")) + list((ROOT / "docs").rglob("*.md")) + [ROOT / "README.md"]
        failures = []
        with tempfile.TemporaryDirectory() as d:
            n = 0
            for md in docs:
                if not md.exists():
                    continue
                for i, block in enumerate(code_blocks(md.read_text(encoding="utf-8"), "lua")):
                    n += 1
                    f = Path(d) / f"sample_{n}.luau"
                    f.write_text(block, encoding="utf-8")
                    proc = subprocess.run(["stylua", "--check", str(f)], capture_output=True, text=True)
                    if "error parsing" in proc.stderr:
                        failures.append(f"{md.relative_to(ROOT)} block {i + 1}: {proc.stderr.strip()[:300]}")
            self.assertGreater(n, 5)
        self.assertEqual(failures, [], "\n".join(failures))

    def test_python_samples_compile(self):
        for md in list(SKILLS.rglob("*.md")) + list((ROOT / "docs").rglob("*.md")):
            for i, block in enumerate(code_blocks(md.read_text(encoding="utf-8"), "python")):
                compile(block.replace("<out>", "out"), f"{md}#{i}", "exec")


class AgentTests(unittest.TestCase):
    def test_agents(self):
        names = set()
        for agent in AGENTS.glob("*.md"):
            fields, body = frontmatter(agent)
            self.assertTrue(set(fields) <= AGENT_FIELDS, f"{agent}: unknown fields {set(fields) - AGENT_FIELDS}")
            self.assertRegex(fields["name"], r"^[a-z0-9-]+$")
            self.assertNotIn(":", fields["name"])
            self.assertTrue(fields.get("description"), agent)
            self.assertGreater(len(body.strip()), 200)
            names.add(fields["name"])
            for skill in re.findall(r"\*\*Skills to load:\*\* (.*)\.", body)[0].split(", "):
                self.assertTrue((SKILLS / skill / "SKILL.md").exists(), f"{agent}: unknown skill {skill}")
        self.assertIn("devkit-orchestrator", names)
        self.assertGreaterEqual(len(names), 15)
        orchestrator = (AGENTS / "devkit-orchestrator.md").read_text()
        for name in names - {"devkit-orchestrator"}:
            self.assertIn(name, orchestrator, f"orchestrator doesn't know about {name}")


TEXT_SUFFIXES = {".md", ".json", ".py", ".luau", ".lua", ".toml", ".yml", ".yaml", ".txt"}
EXAMPLE_PROJECTS = ["demo-game", "fps-movement", "vehicle-starter"]


def repo_files():
    skip = {".git", "__pycache__", ".pytest_cache", ".devkit", ".venv"}
    for path in ROOT.rglob("*"):
        if path.is_file() and not (skip & set(path.relative_to(ROOT).parts)):
            yield path


class PublishingTests(unittest.TestCase):
    def test_markdown_links_resolve(self):
        broken = []
        for md in [p for p in repo_files() if p.suffix == ".md"]:
            text = re.sub(r"```.*?```", "", md.read_text(encoding="utf-8"), flags=re.S)
            for target in re.findall(r"\]\(([^)#\s]+)(?:#[^)]*)?\)", text) + re.findall(r'src="([^"]+)"', text):
                if target.startswith(("http://", "https://", "mailto:")):
                    continue
                if not (md.parent / target).exists():
                    broken.append(f"{md.relative_to(ROOT)} -> {target}")
        self.assertEqual(broken, [], "\n".join(broken))

    def test_no_personal_paths_or_secrets(self):
        patterns = [
            re.compile(r"/home/[a-z]"), re.compile(r"/Users/[A-Za-z]"), re.compile(r"[A-Z]:\\\\Users\\\\"),
            re.compile(r"/tmp/cchome"), re.compile(r"sk-ant-[A-Za-z0-9]"), re.compile(r"ghp_[A-Za-z0-9]{20}"),
            re.compile(r"RBX-[A-Za-z0-9]{20}"), re.compile(r"discord(app)?\.com/api/webhooks/\d"),
        ]
        allowed = {Path("tests/test_repository.py"), Path("mcp/src/roblox_devkit_mcp/checks/security.py")}
        hits = []
        for path in repo_files():
            rel = path.relative_to(ROOT)
            if path.suffix not in TEXT_SUFFIXES or rel in allowed or "fixtures" in rel.parts:
                continue
            text = path.read_text(encoding="utf-8", errors="replace")
            hits += [f"{rel}: {p.pattern}" for p in patterns if p.search(text)]
        for path in repo_files():  # exported assets and renders can embed the path they were built in
            if path.suffix in {".fbx", ".blend", ".glb", ".png"}:
                data = path.read_bytes()
                if b"/home/" in data or b"/Users/" in data:
                    hits.append(f"{path.relative_to(ROOT)}: absolute home path inside the file")
        self.assertEqual(hits, [], "\n".join(hits))

    def test_community_files_and_branding(self):
        for name in ["README.md", "LICENSE", "CHANGELOG.md", "CONTRIBUTING.md", "SECURITY.md", "CODE_OF_CONDUCT.md",
                     "ROADMAP.md", ".gitignore", ".github/workflows/ci.yml", ".github/pull_request_template.md"]:
            self.assertTrue((ROOT / name).is_file(), name)
        self.assertIn(".devkit/", (ROOT / ".gitignore").read_text())
        icon = (ROOT / "assets" / "icon.png").read_bytes()
        width, height = int.from_bytes(icon[16:20], "big"), int.from_bytes(icon[20:24], "big")
        self.assertEqual(width, height)
        self.assertTrue(512 <= width <= 2048)

    def test_examples_are_complete(self):
        for name in EXAMPLE_PROJECTS:
            folder = ROOT / "examples" / name
            for doc in ["README.md", "LICENSE", "CHANGELOG.md", "default.project.json", "selene.toml",
                        "stylua.toml", "rokit.toml"]:
                self.assertTrue((folder / doc).is_file(), f"{name}/{doc}")
            json.loads((folder / "default.project.json").read_text(encoding="utf-8"))

    @unittest.skipUnless(shutil.which("stylua"), "StyLua not installed")
    def test_example_luau_is_formatted(self):
        for name in EXAMPLE_PROJECTS:
            proc = subprocess.run(["stylua", "--check", "src"], cwd=ROOT / "examples" / name,
                                  capture_output=True, text=True)
            self.assertEqual(proc.returncode, 0, f"{name}: {proc.stdout[:500]}{proc.stderr[:500]}")

    @unittest.skipUnless(shutil.which("rojo"), "Rojo not installed")
    def test_examples_build_with_rojo(self):
        with tempfile.TemporaryDirectory() as d:
            for name in EXAMPLE_PROJECTS:
                proc = subprocess.run(["rojo", "build", "-o", str(Path(d) / f"{name}.rbxlx")],
                                      cwd=ROOT / "examples" / name, capture_output=True, text=True)
                self.assertEqual(proc.returncode, 0, f"{name}: {proc.stdout}{proc.stderr}")


if __name__ == "__main__":
    unittest.main()
