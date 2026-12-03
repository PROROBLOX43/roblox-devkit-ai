"""Exported-asset inspection and budgets.

Reads what it can without Blender:
- .glb / .gltf: full parse (meshes, triangles, materials, embedded image sizes)
- .obj: faces and triangles
- .fbx: header check; triangle data comes from the `<name>.manifest.json` that the
  Roblox Export Kit Blender add-on writes next to the file (or from Blender itself)

Hard limits come from Roblox's documentation (20,000 triangles per mesh, textures up to 4096 px,
one material per MeshPart). Everything else is a configurable budget, not a rule.
"""
from __future__ import annotations

import json
import math
import struct
from pathlib import Path
from typing import Dict, List, Optional

from ..findings import Finding

ROBLOX_MAX_TRIANGLES_PER_MESH = 20000
ROBLOX_MAX_TEXTURE_PX = 4096
PX_PER_STUD = 1024 / 20  # Roblox guidance: 256px for 5 studs, 512 for 10, 1024 for 20
MODEL_EXTS = (".glb", ".gltf", ".obj", ".fbx")


# ---------------------------------------------------------------- readers

def _png_size(data: bytes):
    if data[:8] == b"\x89PNG\r\n\x1a\n" and len(data) >= 24:
        return struct.unpack(">II", data[16:24])
    return None


def _jpeg_size(data: bytes):
    if data[:2] != b"\xff\xd8":
        return None
    i = 2
    while i + 9 < len(data):
        if data[i] != 0xFF:
            i += 1
            continue
        marker = data[i + 1]
        if marker in (0xC0, 0xC1, 0xC2):
            h, w = struct.unpack(">HH", data[i + 5:i + 9])
            return w, h
        seg = struct.unpack(">H", data[i + 2:i + 4])[0]
        i += 2 + seg
    return None


def read_gltf(path: Path) -> Dict:
    raw = path.read_bytes()
    bin_chunk = b""
    if path.suffix.lower() == ".glb":
        if raw[:4] != b"glTF":
            raise ValueError("Not a GLB file (bad magic).")
        version = struct.unpack("<I", raw[4:8])[0]
        if version != 2:
            raise ValueError(f"GLB version {version}; Roblox needs glTF 2.0.")
        offset = 12
        doc = None
        while offset + 8 <= len(raw):
            length, ctype = struct.unpack("<II", raw[offset:offset + 8])
            chunk = raw[offset + 8:offset + 8 + length]
            if ctype == 0x4E4F534A:
                doc = json.loads(chunk.decode("utf-8"))
            elif ctype == 0x004E4942:
                bin_chunk = chunk
            offset += 8 + length
        if doc is None:
            raise ValueError("GLB has no JSON chunk.")
    else:
        doc = json.loads(raw.decode("utf-8"))

    accessors = doc.get("accessors", [])
    meshes = []
    for mesh in doc.get("meshes", []):
        tris = 0
        for prim in mesh.get("primitives", []):
            mode = prim.get("mode", 4)
            if mode != 4:
                continue  # points/lines don't render as triangles
            if "indices" in prim:
                tris += accessors[prim["indices"]]["count"] // 3
            elif "POSITION" in prim.get("attributes", {}):
                tris += accessors[prim["attributes"]["POSITION"]]["count"] // 3
        materials = {p.get("material") for p in mesh.get("primitives", []) if p.get("material") is not None}
        has_uv = all("TEXCOORD_0" in p.get("attributes", {}) for p in mesh.get("primitives", []))
        meshes.append({"name": mesh.get("name", "mesh"), "triangles": tris, "materials": len(materials),
                       "has_uv": has_uv})

    images = []
    views = doc.get("bufferViews", [])
    for img in doc.get("images", []):
        size = None
        if "bufferView" in img and bin_chunk:
            v = views[img["bufferView"]]
            data = bin_chunk[v.get("byteOffset", 0):v.get("byteOffset", 0) + v["byteLength"]]
            size = _png_size(data) or _jpeg_size(data)
        images.append({"name": img.get("name") or img.get("uri", "embedded"),
                       "embedded": "bufferView" in img, "size": list(size) if size else None})

    bounds = None
    for node_acc in (p["attributes"]["POSITION"] for m in doc.get("meshes", []) for p in m.get("primitives", [])
                     if "POSITION" in p.get("attributes", {})):
        acc = accessors[node_acc]
        if "min" in acc and "max" in acc:
            lo, hi = acc["min"], acc["max"]
            bounds = [lo, hi] if bounds is None else [[min(a, b) for a, b in zip(bounds[0], lo)],
                                                       [max(a, b) for a, b in zip(bounds[1], hi)]]
    size = [round(hi - lo, 3) for lo, hi in zip(*bounds)] if bounds else None
    return {"format": "glTF", "meshes": meshes, "images": images, "materials": len(doc.get("materials", [])),
            "size": size}


def read_obj(path: Path) -> Dict:
    tris = 0
    has_uv = False
    objects: Dict[str, int] = {}
    current = "default"
    with path.open("r", encoding="utf-8", errors="replace") as fh:
        for line in fh:
            if line.startswith("o ") or line.startswith("g "):
                current = line[2:].strip() or current
            elif line.startswith("vt "):
                has_uv = True
            elif line.startswith("f "):
                n = len(line.split()) - 1
                objects[current] = objects.get(current, 0) + max(0, n - 2)
                tris += max(0, n - 2)
    return {"format": "OBJ", "meshes": [{"name": k, "triangles": v, "materials": None, "has_uv": has_uv}
                                        for k, v in objects.items()], "images": [], "materials": None, "size": None}


def read_fbx(path: Path) -> Dict:
    with path.open("rb") as fh:
        head = fh.read(27)
    if head.startswith(b"Kaydara FBX Binary"):
        version = struct.unpack("<I", head[23:27])[0]
        kind = f"binary FBX {version}"
    elif head.lstrip().startswith(b";") or b"FBX" in head:
        kind = "ASCII FBX"
        version = None
    else:
        raise ValueError("Not an FBX file (unknown header).")
    info: Dict = {"format": kind, "meshes": [], "images": [], "materials": None, "size": None}
    if version is not None and version < 7100:
        info["warning"] = f"FBX version {version} is very old; re-export as FBX 7.4+ for Roblox."
    sidecar = path.with_suffix(".manifest.json")
    if not sidecar.is_file():
        stem_manifest = path.parent / (path.stem + ".manifest.json")
        sidecar = stem_manifest if stem_manifest.is_file() else sidecar
    if sidecar.is_file():
        data = json.loads(sidecar.read_text(encoding="utf-8"))
        info["manifest"] = sidecar.name
        info["meshes"] = [{"name": o["name"], "triangles": o.get("triangles"), "materials": len(o.get("materials", [])),
                           "size_studs": o.get("size_studs")} for o in data.get("objects", [])]
        info["manifest_issues"] = [i for i in data.get("issues", []) if i.get("severity") in ("ERROR", "WARNING")]
    return info


def read_model(path: Path) -> Dict:
    ext = path.suffix.lower()
    if ext in (".glb", ".gltf"):
        return read_gltf(path)
    if ext == ".obj":
        return read_obj(path)
    if ext == ".fbx":
        return read_fbx(path)
    raise ValueError(f"Unsupported model format '{ext}'. Roblox imports .fbx, .glb/.gltf and .obj.")


# ---------------------------------------------------------------- budgets

def _merge(base: Dict, extra: Dict) -> Dict:
    for key, value in extra.items():
        if isinstance(value, dict) and isinstance(base.get(key), dict):
            _merge(base[key], value)
        else:
            base[key] = value
    return base


def load_budgets(plugin_config: Path, project_root: Path) -> Dict:
    """Bundled budgets, deep-merged with the project's .devkit.json "asset_budgets" (so a project can
    change one number without restating the whole profile)."""
    budgets = json.loads(plugin_config.read_text(encoding="utf-8")) if plugin_config.is_file() else {}
    override = project_root / ".devkit.json"
    if override.is_file():
        user = json.loads(override.read_text(encoding="utf-8")).get("asset_budgets")
        if isinstance(user, dict):
            _merge(budgets, user)
    return budgets


def budget_for(budgets: Dict, profile: str, importance: str) -> Dict:
    profiles = budgets.get("profiles", {})
    if profile not in profiles:
        raise ValueError(f"Unknown device profile '{profile}'. Choose from: {', '.join(profiles)}")
    tiers = profiles[profile].get("triangles", {})
    if importance not in tiers:
        raise ValueError(f"Unknown importance '{importance}'. Choose from: {', '.join(tiers)}")
    return {
        "triangles": tiers[importance],
        "max_texture_px": profiles[profile].get("max_texture_px", 1024),
        "max_materials_per_mesh": budgets.get("max_materials_per_mesh", 1),
    }


def recommended_texture_px(size_studs: Optional[List[float]]) -> Optional[int]:
    """Roblox's guidance scaled to the object's largest dimension, rounded up to a power of two."""
    if not size_studs:
        return None
    largest = max(size_studs)
    px = max(64, largest * PX_PER_STUD)
    return min(ROBLOX_MAX_TEXTURE_PX, 2 ** math.ceil(math.log2(px)))


def check_asset(path: Path, info: Dict, budget: Optional[Dict], where: str) -> List[Finding]:
    out: List[Finding] = []
    if path.stat().st_size == 0:
        return [Finding("error", "empty-file", "File is empty.", where)]
    if info.get("warning"):
        out.append(Finding("warning", "old-format", info["warning"], where))
    total = 0
    for mesh in info.get("meshes", []):
        tris = mesh.get("triangles") or 0
        total += tris
        if tris > ROBLOX_MAX_TRIANGLES_PER_MESH:
            out.append(Finding("error", "over-roblox-triangle-limit",
                               f"Mesh '{mesh['name']}' has {tris:,} triangles; Roblox rejects meshes over "
                               f"{ROBLOX_MAX_TRIANGLES_PER_MESH:,}.", where, fix="Decimate it or split it into several meshes."))
        elif budget and tris > budget["triangles"]:
            out.append(Finding("warning", "over-triangle-budget",
                               f"Mesh '{mesh['name']}' has {tris:,} triangles; the budget for this asset is "
                               f"{budget['triangles']:,}.", where, fix="Reduce detail or move it to a higher-importance tier."))
        if mesh.get("materials") and budget and mesh["materials"] > budget["max_materials_per_mesh"]:
            out.append(Finding("info", "multiple-materials",
                               f"Mesh '{mesh['name']}' uses {mesh['materials']} materials; Roblox imports one MeshPart "
                               "per material.", where))
        if mesh.get("has_uv") is False and info.get("images"):
            out.append(Finding("error", "missing-uvs", f"Mesh '{mesh['name']}' has textures but no UVs.", where))
    for img in info.get("images", []):
        size = img.get("size")
        if not size:
            if not img.get("embedded"):
                out.append(Finding("warning", "external-texture",
                                   f"Texture '{img['name']}' isn't embedded; it may not come along on import.", where,
                                   fix="Re-export with embedded textures."))
            continue
        largest = max(size)
        if largest > ROBLOX_MAX_TEXTURE_PX:
            out.append(Finding("error", "texture-too-large", f"Texture '{img['name']}' is {size[0]}x{size[1]}; "
                               f"Roblox supports up to {ROBLOX_MAX_TEXTURE_PX}px.", where))
        elif budget and largest > budget["max_texture_px"]:
            out.append(Finding("warning", "texture-over-budget", f"Texture '{img['name']}' is {size[0]}x{size[1]}; "
                               f"budget is {budget['max_texture_px']}px for this device profile.", where))
        rec = recommended_texture_px(info.get("size"))
        if rec and largest > rec * 2:
            out.append(Finding("info", "texture-oversized-for-object",
                               f"Texture '{img['name']}' is {largest}px but the object is only ~{max(info['size']):.1f} "
                               f"studs; Roblox's guidance suggests about {rec}px.", where))
        if size[0] & (size[0] - 1) or size[1] & (size[1] - 1):
            out.append(Finding("info", "non-power-of-two", f"Texture '{img['name']}' is {size[0]}x{size[1]} "
                               "(not a power of two).", where))
    for issue in info.get("manifest_issues", []):
        out.append(Finding("error" if issue["severity"] == "ERROR" else "warning", f"blender:{issue.get('code')}",
                           f"{issue.get('object')}: {issue.get('message')}", where))
    info["total_triangles"] = total
    return out
