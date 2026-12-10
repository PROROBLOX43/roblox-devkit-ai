"""Offline tests for the Roblox DevKit MCP server. No Studio, Blender or network needed.

Run:  cd mcp && python -m unittest discover -s tests -v
"""
import asyncio
import json
import os
import shutil
import struct
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "src"))

from roblox_devkit_mcp import externals, server  # noqa: E402
from roblox_devkit_mcp.checks import assets, deps, lint, naming, performance, security, snapshot, structure  # noqa: E402
from roblox_devkit_mcp.luau_text import block_end, function_at, strip_comments_and_strings  # noqa: E402
from roblox_devkit_mcp.project import load_project  # noqa: E402
from roblox_devkit_mcp.sandbox import SandboxError, resolve  # noqa: E402

FIXTURES = HERE / "fixtures"
VULN = FIXTURES / "vulnerable-game"
CLEAN = FIXTURES / "clean-game"


def rules(findings):
    return {f.rule for f in findings}


class Env:
    """Temporarily point the sandbox at a folder."""

    def __init__(self, root):
        self.root = str(root)

    def __enter__(self):
        self.old = os.environ.get("ROBLOX_DEVKIT_ROOTS")
        os.environ["ROBLOX_DEVKIT_ROOTS"] = self.root
        return self

    def __exit__(self, *exc):
        if self.old is None:
            os.environ.pop("ROBLOX_DEVKIT_ROOTS", None)
        else:
            os.environ["ROBLOX_DEVKIT_ROOTS"] = self.old


class LuauTextTests(unittest.TestCase):
    def test_strip_keeps_lines_and_blanks_comments_strings(self):
        src = 'local a = "require(1234567)" -- wait(1)\n--[[ loadstring() ]]\nlocal b = [=[ x ]=]\nwait(2)\n'
        out = strip_comments_and_strings(src)
        self.assertEqual(out.count("\n"), src.count("\n"))
        self.assertNotIn("require", out)
        self.assertNotIn("loadstring", out)
        self.assertIn("wait(2)", out)
        self.assertNotIn("wait(1)", out)

    def test_block_end_handles_if_expressions_and_loops(self):
        code = strip_comments_and_strings(
            "f(function(a, b)\n local x = if a then 1 else 2\n for i = 1, 3 do end\n"
            " if b then elseif a then else end\n repeat until true\nend)\nprint(1)\n")
        func = function_at(code, 0)
        self.assertEqual(func.params, ["a", "b"])
        self.assertTrue(code[:func.end].rstrip().endswith("end"))
        self.assertNotIn("print", func.body)

    def test_unmatched_block_runs_to_end(self):
        self.assertEqual(block_end("function f()\n", 0), len("function f()\n"))


class ProjectTests(unittest.TestCase):
    def test_rojo_tree_and_contexts(self):
        p = load_project(VULN)
        self.assertEqual(p.kind, "rojo")
        paths = {s.path: (s.class_name, s.context) for s in p.scripts}
        self.assertEqual(paths["ServerScriptService.Server.Shop"], ("Script", "server"))
        self.assertEqual(paths["StarterPlayer.StarterPlayerScripts.Client.Gun"], ("LocalScript", "client"))
        self.assertEqual(paths["ReplicatedStorage.Shared.Config"], ("ModuleScript", "shared"))
        self.assertIn("rojo_missing_path", {x["code"] for x in p.problems})

    def test_place_file(self):
        place = """<roblox version="4">
  <Item class="Workspace"><Properties><string name="Name">Workspace</string>
    <bool name="StreamingEnabled">false</bool></Properties>
    <Item class="Part"><Properties><string name="Name">Part</string><bool name="Anchored">false</bool></Properties></Item>
    <Item class="PointLight"><Properties><string name="Name">Lamp</string><bool name="Shadows">true</bool></Properties></Item>
  </Item>
  <Item class="ServerScriptService"><Properties><string name="Name">ServerScriptService</string></Properties>
    <Item class="Script"><Properties><string name="Name">Main</string>
      <ProtectedString name="Source"><![CDATA[while true do end]]></ProtectedString></Properties></Item>
  </Item>
  <Item class="ReplicatedStorage"><Properties><string name="Name">ReplicatedStorage</string></Properties>
    <Item class="RemoteEvent"><Properties><string name="Name">buy_item</string></Properties></Item>
  </Item>
</roblox>"""
        with tempfile.TemporaryDirectory() as d:
            f = Path(d) / "Game.rbxlx"
            f.write_text(place, encoding="utf-8")
            p = load_project(f)
            stats = p.places[0].as_dict()
            self.assertEqual(stats["unanchored_parts"], 1)
            self.assertEqual(stats["lights_with_shadows"], 1)
            self.assertFalse(stats["streaming_enabled"])
            self.assertEqual(p.scripts[0].path, "game.ServerScriptService.Main")
            self.assertEqual(p.scripts[0].context, "server")
            self.assertIn("unyielding-loop", rules(performance.audit(p)))
            self.assertIn("remote-name-case", rules(naming.check(p)))


class SecurityTests(unittest.TestCase):
    def test_vulnerable_game_findings(self):
        found = rules(security.audit(load_project(VULN)))
        for expected in ("remote-unvalidated-args", "client-authoritative-value", "remote-no-rate-limit",
                         "remote-missing-permission", "remote-require", "loadstring", "receipt-never-retries",
                         "receipt-not-saved", "receipt-no-dedupe", "datastore-no-pcall", "datastore-race",
                         "client-sends-sensitive-value", "name-based-permission"):
            self.assertIn(expected, found)

    def test_trust_rules(self):
        found = [f for f in security.audit(load_project(VULN)) if f.where.endswith("Trust.server.luau")]
        self.assertTrue({"yield-before-grant", "client-controlled-http", "teleport-data-trust",
                         "touch-damage-unchecked", "client-network-ownership"} <= rules(found))

    def test_trust_rules_accept_safe_code(self):
        safe = (
            'local busy = {}\n'
            'local store = game:GetService("DataStoreService"):GetDataStore("x")\n'
            'game.ReplicatedStorage.Claim.OnServerEvent:Connect(function(player)\n'
            '\tif busy[player] then return end\n\tbusy[player] = true\n'
            '\tlocal ok = pcall(function() return store:GetAsync("k") end)\n'
            '\tif ok then player.leaderstats.Coins.Value += 1 end\n\tbusy[player] = nil\nend)\n'
            'part.Touched:Connect(function(hit)\n'
            '\tif (hit.Position - part.Position).Magnitude < 8 then hit.Parent.Humanoid:TakeDamage(10) end\nend)\n'
            'part:SetNetworkOwner(nil)\n')
        with tempfile.TemporaryDirectory() as d:
            Path(d, "Safe.server.luau").write_text(safe, encoding="utf-8")
            found = rules(security.audit(load_project(Path(d))))
            self.assertFalse(found & {"yield-before-grant", "touch-damage-unchecked", "client-network-ownership"},
                             found)

    def test_clean_game_has_no_findings(self):
        self.assertEqual(security.audit(load_project(CLEAN)), [])

    def test_named_handler_is_followed(self):
        found = [f for f in security.audit(load_project(VULN)) if f.where.endswith("Admin.server.luau")]
        self.assertIn("client-authoritative-value", rules(found))

    def test_comments_and_strings_dont_trigger(self):
        with tempfile.TemporaryDirectory() as d:
            Path(d, "Safe.server.luau").write_text('-- require(1234567890)\nlocal s = "loadstring(x)"\n',
                                                   encoding="utf-8")
            self.assertEqual(security.audit(load_project(Path(d))), [])


class QualityTests(unittest.TestCase):
    def test_performance(self):
        found = rules(performance.audit(load_project(VULN)))
        self.assertTrue({"unyielding-loop", "heavy-per-frame", "deprecated-api"} <= found)
        self.assertEqual(performance.audit(load_project(CLEAN)), [])

    def test_engine_change_rules(self):
        found = [f for f in lint.lint(load_project(VULN)) if f.where.endswith("Aim.client.luau")]
        self.assertEqual(sum(f.rule == "avatar-joint-upgrade" for f in found), 2)  # IsA("Motor6D") + neck.C0
        self.assertIn("context-action-service", rules(found))
        with tempfile.TemporaryDirectory() as d:
            Path(d, "Weld.server.luau").write_text('local weld = Instance.new("Weld")\nweld.C0 = CFrame.new()\n',
                                                    encoding="utf-8")
            self.assertEqual(lint.lint(load_project(Path(d))), [])

    def test_lint(self):
        found = rules(lint.lint(load_project(VULN)))
        self.assertTrue({"module-no-return", "todo-marker", "instance-new-parent", "direct-service-index"} <= found)
        self.assertEqual(lint.lint(load_project(CLEAN)), [])

    def test_structure(self):
        found = structure.validate(load_project(VULN))
        self.assertIn("require-not-found", rules(found))
        self.assertIn("rojo_missing_path", rules(found))
        missing = [f for f in found if f.rule == "require-not-found"]
        self.assertIn("DoesNotExist", missing[0].message)
        self.assertEqual(structure.validate(load_project(CLEAN)), [])

    def test_analyze(self):
        info = structure.analyze(load_project(VULN))
        self.assertEqual(info["scripts"]["total"], 9)
        self.assertIn("DataStoreService", info["services_used"])
        self.assertEqual(info["datastores"], {"PlayerData": 1, "DailyClaims": 1})
        self.assertTrue(info["has_process_receipt"])

    def test_naming(self):
        with tempfile.TemporaryDirectory() as d:
            Path(d, "inventory.luau").write_text("return {}\n", encoding="utf-8")
            Path(d, "Script.server.luau").write_text("print(1)\n", encoding="utf-8")
            Path(d, "Shop.lua").write_text("return {}\n", encoding="utf-8")
            found = rules(naming.check(load_project(Path(d))))
            self.assertTrue({"file-name-case", "default-script-name", "mixed-extensions"} <= found)

    def test_deps(self):
        with tempfile.TemporaryDirectory() as d:
            Path(d, "rokit.toml").write_text('[tools]\nrojo = "rojo-rbx/rojo@7.4.0"\nstylua = "JohnnyMorganz/StyLua@2.6.0"\n',
                                             encoding="utf-8")
            Path(d, "wally.toml").write_text('[package]\nname = "a/b"\nversion = "0.1.0"\nrealm = "shared"\n'
                                             '[dependencies]\nPromise = "evaera/promise@*"\n', encoding="utf-8")
            data = deps.audit(load_project(Path(d)))
            found = rules(data["findings"])
            self.assertIn("tool-outdated", found)
            self.assertIn("unpinned-package", found)
            self.assertIn("no-lockfile", found)
            outdated = [f for f in data["findings"] if f.rule == "tool-outdated"]
            self.assertEqual(len(outdated), 1)  # stylua is current


def _glb(path, triangles, image_size=None, with_uv=True):
    doc = {"asset": {"version": "2.0"}, "accessors": [{"count": 3 * triangles, "componentType": 5125, "type": "SCALAR"},
                                                      {"count": 3, "componentType": 5126, "type": "VEC3",
                                                       "min": [0, 0, 0], "max": [10, 4, 2]}],
           "meshes": [{"name": "Crate", "primitives": [{"indices": 0, "attributes": dict(
               {"POSITION": 1}, **({"TEXCOORD_0": 1} if with_uv else {})), "material": 0}]}],
           "materials": [{"name": "Wood"}]}
    binary = b""
    if image_size:
        png = b"\x89PNG\r\n\x1a\n" + struct.pack(">I", 13) + b"IHDR" + struct.pack(">II", *image_size) + b"\x08\x06\x00\x00\x00"
        binary = png + b"\x00" * ((4 - len(png) % 4) % 4)
        doc["bufferViews"] = [{"buffer": 0, "byteOffset": 0, "byteLength": len(png)}]
        doc["images"] = [{"name": "WoodAlbedo", "bufferView": 0, "mimeType": "image/png"}]
    js = json.dumps(doc).encode()
    js += b" " * ((4 - len(js) % 4) % 4)
    chunks = struct.pack("<II", len(js), 0x4E4F534A) + js
    if binary:
        chunks += struct.pack("<II", len(binary), 0x004E4942) + binary
    path.write_bytes(b"glTF" + struct.pack("<II", 2, 12 + len(chunks)) + chunks)


class AssetTests(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def test_glb_reader_and_limits(self):
        _glb(self.tmp / "ok.glb", 1200, (512, 512))
        _glb(self.tmp / "huge.glb", 25000, (8192, 8192))
        ok = assets.read_model(self.tmp / "ok.glb")
        self.assertEqual(ok["meshes"][0]["triangles"], 1200)
        self.assertEqual(ok["images"][0]["size"], [512, 512])
        self.assertEqual(ok["size"], [10, 4, 2])
        self.assertEqual(assets.check_asset(self.tmp / "ok.glb", ok, None, "ok.glb"), [])
        huge = assets.check_asset(self.tmp / "huge.glb", assets.read_model(self.tmp / "huge.glb"), None, "huge.glb")
        self.assertTrue({"over-roblox-triangle-limit", "texture-too-large"} <= rules(huge))

    def test_budget(self):
        budgets = json.loads((Path(server.BUDGETS_FILE)).read_text())
        b = assets.budget_for(budgets, "low_mobile", "background")
        _glb(self.tmp / "rock.glb", 900, (1024, 1024))
        found = rules(assets.check_asset(self.tmp / "rock.glb", assets.read_model(self.tmp / "rock.glb"), b, "rock"))
        self.assertTrue({"over-triangle-budget", "texture-over-budget"} <= found)
        with self.assertRaises(ValueError):
            assets.budget_for(budgets, "toaster", "hero")
        # Roblox guidance: ~1024px for a 20-stud object
        self.assertEqual(assets.recommended_texture_px([20, 5, 5]), 1024)
        self.assertEqual(assets.recommended_texture_px([5, 5, 5]), 256)

    def test_missing_uvs(self):
        _glb(self.tmp / "nouv.glb", 100, (256, 256), with_uv=False)
        found = rules(assets.check_asset(self.tmp / "nouv.glb", assets.read_model(self.tmp / "nouv.glb"), None, "x"))
        self.assertIn("missing-uvs", found)

    def test_obj_and_fbx_with_blender_manifest(self):
        (self.tmp / "box.obj").write_text("o Box\nv 0 0 0\nv 1 0 0\nv 1 1 0\nv 0 1 0\nf 1 2 3 4\n")
        self.assertEqual(assets.read_model(self.tmp / "box.obj")["meshes"][0]["triangles"], 2)
        (self.tmp / "Car.fbx").write_bytes(b"Kaydara FBX Binary  \x00\x1a\x00" + struct.pack("<I", 7400) + b"\x00" * 64)
        (self.tmp / "Car.manifest.json").write_text(json.dumps({
            "objects": [{"name": "Body", "triangles": 21000, "materials": ["Paint"]}],
            "issues": [{"severity": "ERROR", "object": "Spoiler", "code": "floating_object", "message": "floating"}]}))
        info = assets.read_model(self.tmp / "Car.fbx")
        self.assertEqual(info["format"], "binary FBX 7400")
        found = rules(assets.check_asset(self.tmp / "Car.fbx", info, None, "Car.fbx"))
        self.assertTrue({"over-roblox-triangle-limit", "blender:floating_object"} <= found)

    def test_bad_files(self):
        (self.tmp / "fake.glb").write_bytes(b"nope")
        with self.assertRaises(ValueError):
            assets.read_model(self.tmp / "fake.glb")
        with self.assertRaises(ValueError):
            assets.read_model(self.tmp / "model.blend")


class SandboxAndSnapshotTests(unittest.TestCase):
    def test_sandbox_blocks_outside_paths(self):
        with tempfile.TemporaryDirectory() as d, Env(d):
            self.assertEqual(resolve(None), Path(d).resolve())
            with self.assertRaises(SandboxError):
                resolve("/etc")
            with self.assertRaises(SandboxError):
                resolve("../")
            os.symlink("/", Path(d, "escape"))
            with self.assertRaises(SandboxError):
                resolve("escape/etc")

    def test_snapshot_create_and_compare(self):
        with tempfile.TemporaryDirectory() as d, Env(d):
            root = Path(d)
            (root / "src").mkdir()
            (root / "src" / "A.luau").write_text("return 1\n")
            (root / "src" / "B.luau").write_text("return 2\n")
            made = snapshot.create(root, "before refactor")
            self.assertEqual(made["files"], 2)
            (root / "src" / "A.luau").write_text("return 10\n")
            (root / "src" / "C.luau").write_text("return 3\n")
            (root / "src" / "B.luau").unlink()
            diff = snapshot.compare(root)
            self.assertEqual(diff["changed"], ["src/A.luau"])
            self.assertEqual(diff["added"], ["src/C.luau"])
            self.assertEqual(diff["removed"], ["src/B.luau"])
            self.assertTrue((root / ".devkit" / "snapshots").is_dir())


class ToolTests(unittest.TestCase):
    """The MCP tool functions themselves, as Claude would call them."""

    def test_studio_import_audits_at_instance_paths(self):
        trust = (VULN / "src" / "server" / "Trust.server.luau").read_text(encoding="utf-8")
        with tempfile.TemporaryDirectory() as d, Env(d):
            first = server.studio_import([{"path": ["ServerScriptService", "Trust"], "class": "Script",
                                           "source": trust}], label="My Place!", replace=True)
            self.assertEqual(first["audit_path"], ".devkit/studio/My-Place")
            second = server.studio_import([{"path": "game.ReplicatedStorage.Mod.Child", "class": "ModuleScript",
                                            "source": "return 1\n"}], label="My Place!")
            self.assertEqual(second["stored"], 2)
            audit = server.remote_security_audit(second["audit_path"])
            wheres = {f["where"] for f in audit["findings"]}
            self.assertIn("game.ServerScriptService.Trust", wheres)
            self.assertIn("yield-before-grant", {f["rule"] for f in audit["findings"]})
            self.assertEqual(server.project_analyze(second["audit_path"])["scripts"]["total"], 2)
            with self.assertRaises(Exception):
                server.studio_import([{"path": ["Workspace", "Part"], "class": "Part", "source": ""}])
            # Nothing outside .devkit/ was written.
            self.assertEqual(sorted(p.name for p in Path(d).iterdir()), [".devkit"])

    def test_tools_registered_with_annotations(self):
        tools = asyncio.run(server.mcp.list_tools())
        names = {t.name for t in tools}
        self.assertEqual(len(names), 15)
        self.assertIn("release_validate", names)
        by = {t.name: t for t in tools}
        # mcp 2.x names the field read_only_hint, 1.x readOnlyHint; the wire format is the same.
        dumped = {name: tool.annotations.model_dump(by_alias=True) for name, tool in by.items()}
        self.assertTrue(dumped["remote_security_audit"]["readOnlyHint"])
        self.assertFalse(dumped["project_snapshot"]["readOnlyHint"])

    def test_release_validate_verdicts(self):
        with Env(FIXTURES):
            bad = server.release_validate("vulnerable-game", use_external=False)
            good = server.release_validate("clean-game", use_external=False)
        self.assertEqual(bad["verdict"], "NOT READY")
        self.assertTrue(any(b["rule"] == "loadstring" for b in bad["blocking"]))
        self.assertEqual(good["verdict"], "READY", good["blocking"])

    def test_tool_outputs_are_json(self):
        with Env(FIXTURES):
            for fn in (server.project_analyze, server.project_validate, server.remote_security_audit,
                       server.performance_report, server.naming_convention_check, server.dependency_audit):
                json.dumps(fn("vulnerable-game"))
            json.dumps(server.devkit_doctor())

    def test_tool_rejects_outside_path(self):
        with Env(FIXTURES):
            with self.assertRaises(server.ToolError):
                server.project_analyze("/etc")

    def test_doctor_shape(self):
        result = server.devkit_doctor()
        self.assertIn(result["overall"], ("ok", "warn", "fail"))
        names = {c["check"] for c in result["checks"]}
        self.assertTrue({"python", "mcp_sdk", "tool:rojo", "roblox_studio_mcp", "blender_mcp"} <= names)

    @unittest.skipUnless(externals.which("stylua"), "StyLua not installed")
    def test_stylua_syntax_errors(self):
        with tempfile.TemporaryDirectory() as d, Env(d):
            Path(d, "Broken.luau").write_text("local x = = 1\nreturn x\n")
            Path(d, "Fine.luau").write_text("local t: { number } = {}\nreturn `n={#t}`\n")
            result = server.luau_lint(".")
            syntax = [f for f in result["findings"] if f["rule"] == "syntax"]
            self.assertEqual({f["where"] for f in syntax}, {"Broken.luau"})
            self.assertIn("stylua", result["external_tools"]["ran"])


class AnalyzerRegressionTests(unittest.TestCase):
    def test_constants_and_string_patterns(self):
        with tempfile.TemporaryDirectory() as d:
            Path(d, "Data.server.luau").write_text(
                'local DataStoreService = game:GetService("DataStoreService")\n'
                'local STORE: string = "Saves_v2"\n'
                "local store = DataStoreService:GetDataStore(STORE)\n"
                '-- Instance.new("RemoteEvent") in a comment does not count\n'
                'local r = Instance.new("RemoteEvent")\n'
                'local b = Instance.new("BindableEvent")\n'
            )
            report = structure.analyze(load_project(Path(d)))
            self.assertEqual(report["datastores"], {"Saves_v2": 1})
            self.assertEqual(report["remotes_created_in_code"], 1)
            self.assertEqual(report["services_used"], {"DataStoreService": 1})

    def test_require_through_getservice_is_resolved(self):
        with tempfile.TemporaryDirectory() as d:
            Path(d, "default.project.json").write_text(json.dumps({"name": "t", "tree": {
                "$className": "DataModel",
                "ReplicatedStorage": {"Shared": {"$path": "shared"}},
                "ServerScriptService": {"Main": {"$path": "Main.server.luau"}}}}))
            Path(d, "shared").mkdir()
            Path(d, "shared", "Util.luau").write_text("return {}\n")
            Path(d, "Main.server.luau").write_text(
                'local a = require(game:GetService("ReplicatedStorage").Shared.Util)\n'
                'local b = require(game:GetService("ReplicatedStorage").Shared.Missing)\n')
            found = [f for f in structure.validate(load_project(Path(d))) if f.rule == "require-not-found"]
            self.assertEqual(len(found), 1)
            self.assertIn("Missing", found[0].message)

    def test_project_config_is_used(self):
        with tempfile.TemporaryDirectory() as d, Env(d):
            Path(d, "Noisy.server.luau").write_text("print(1)\n" * 5)
            Path(d, ".devkit.json").write_text(json.dumps({
                "max_prints": 3,
                "budgets": {"profile": "pc", "importance": "hero"},
                "asset_budgets": {"profiles": {"pc": {"triangles": {"hero": 123}}}}}))
            self.assertIn("print-spam", rules(performance.audit(load_project(Path(d)))))
            _glb(Path(d, "m.glb"), 200)
            result = server.asset_budget_check("m.glb")
            self.assertEqual((result["profile"], result["importance"]), ("pc", "hero"))
            self.assertEqual(result["budget"]["triangles"], 123)
            self.assertEqual(result["budget"]["max_texture_px"], 2048)  # untouched values survive the merge
            self.assertIn("over-triangle-budget", {f["rule"] for f in result["findings"]})


EXAMPLES = HERE.parent.parent / "examples"


@unittest.skipUnless((EXAMPLES / "demo-game").is_dir(), "examples not present")
class ExampleTests(unittest.TestCase):
    def test_demo_game_is_release_ready(self):
        with Env(EXAMPLES):
            result = server.release_validate("demo-game", use_external=False)
            self.assertEqual(result["verdict"], "READY", result["blocking"])
            self.assertEqual(sum(c["warning"] for c in result["sections"].values()), 0)

    def test_blender_coin_export_passes_budget(self):
        export = EXAMPLES / "blender-prop" / "export"
        if not (export / "Coin.glb").is_file():
            self.skipTest("coin not built")
        with Env(EXAMPLES):
            for name in ("Coin.glb", "Coin.fbx"):
                self.assertEqual(server.asset_export_validate(f"blender-prop/export/{name}")["counts"]["error"], 0)
            budget = server.asset_budget_check("blender-prop/export/Coin.glb", "low_mobile", "standard")
            self.assertEqual(budget["counts"], {"error": 0, "warning": 0, "info": 0})


if __name__ == "__main__":
    unittest.main()
