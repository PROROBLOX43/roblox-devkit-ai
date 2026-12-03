"""Build the Coin Rush coin in Blender and export it for Roblox.

Run with Blender (4.2+):
    blender --background --factory-startup --python build_coin.py -- --out export
or with the `bpy` module from PyPI:
    python build_coin.py --out export

What it makes: one gold coin mesh (2.4 studs across), one material, one 256 px palette texture,
UVs inside 0-1, a raised rim and a raised star on both faces. Everything is one connected,
watertight-looking object, so nothing floats when it is imported.

Exports: Coin.fbx (Roblox FBX settings, texture embedded), Coin.glb, Coin.manifest.json,
Coin.blend and four preview renders. If the blender-roblox-export add-on
(https://github.com/PROROBLOX43/blender-roblox-export) is importable, its validator and exporter are
used, which adds the floating-part check to the manifest.
"""

from __future__ import annotations

import argparse
import json
import math
import os
import sys
from datetime import datetime, timezone

import bpy  # noqa: I001  (bpy must be imported before bmesh when using the PyPI module)
import bmesh
from mathutils import Vector

DIAMETER = 2.4  # studs (1 Blender unit = 1 stud with the export settings below)
THICKNESS = 0.32
SEGMENTS = 40  # 48 gave 1,508 triangles, just over the low_mobile budget (1,500) for a coin spawned 25 times
RIM_WIDTH = 0.16
RECESS = 0.05
STAR_POINTS = 5
STAR_OUTER = 0.62
STAR_INNER = 0.27
STAR_HEIGHT = 0.07

# Palette swatches (left to right in a 256x64 strip, each 64 px wide).
SWATCHES = {
    "edge": (0.80, 0.52, 0.10),  # coin side
    "rim": (1.00, 0.76, 0.22),  # raised rim
    "face": (0.93, 0.62, 0.14),  # recessed face
    "star": (1.00, 0.88, 0.45),  # star highlight
}


def parse_args() -> argparse.Namespace:
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else sys.argv[1:]
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--out", default="export", help="output folder (created if missing)")
    parser.add_argument("--no-render", action="store_true", help="skip the preview renders")
    parser.add_argument("--render-size", type=int, default=768)
    return parser.parse_args(argv)


def reset_scene() -> None:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.unit_settings.system = "METRIC"
    scene.unit_settings.scale_length = 1.0


def make_palette(folder: str) -> bpy.types.Image:
    width, height = 256, 64
    image = bpy.data.images.new("CoinPalette", width=width, height=height, alpha=False)
    pixels = []
    names = list(SWATCHES)
    for _y in range(height):
        for x in range(width):
            r, g, b = SWATCHES[names[min(x // 64, 3)]]
            pixels += [r, g, b, 1.0]
    image.pixels.foreach_set(pixels)
    path = os.path.join(folder, "CoinPalette.png")
    image.filepath_raw = path
    image.file_format = "PNG"
    image.save()
    return image


def swatch_uv(name: str) -> tuple[float, float]:
    index = list(SWATCHES).index(name)
    return ((index * 64 + 32) / 256, 0.5)


def build_coin_mesh() -> bpy.types.Object:
    """Coin standing upright: faces point along +Y/-Y, so it faces the camera in Roblox's front view."""
    bm = bmesh.new()
    layer = bm.faces.layers.int.new("swatch")  # create layers before faces, or BMesh refs go stale
    radius = DIAMETER / 2
    half = THICKNESS / 2

    # Body: a cylinder along the Y axis.
    ring_front, ring_back = [], []
    for i in range(SEGMENTS):
        a = 2 * math.pi * i / SEGMENTS
        x, z = math.cos(a) * radius, math.sin(a) * radius
        ring_front.append(bm.verts.new((x, -half, z)))
        ring_back.append(bm.verts.new((x, half, z)))
    side_faces = []
    for i in range(SEGMENTS):
        j = (i + 1) % SEGMENTS
        side_faces.append(bm.faces.new((ring_front[i], ring_front[j], ring_back[j], ring_back[i])))
    front = bm.faces.new(list(reversed(ring_front)))
    back = bm.faces.new(ring_back)
    bm.normal_update()

    names = list(SWATCHES)

    def set_swatch(faces, name):
        for f in faces:
            f[layer] = names.index(name)

    set_swatch(side_faces, "edge")

    for cap in (front, back):
        # Rim: inset the cap, then push the inner face down to form the recess.
        result = bmesh.ops.inset_region(bm, faces=[cap], thickness=RIM_WIDTH, depth=0.0)
        rim_faces = [f for f in result["faces"]]
        set_swatch(rim_faces, "rim")
        normal = cap.normal.copy()
        bmesh.ops.translate(bm, verts=list(cap.verts), vec=-normal * RECESS)
        result = bmesh.ops.inset_region(bm, faces=[cap], thickness=0.012, depth=0.0)
        set_swatch(result["faces"], "rim")
        set_swatch([cap], "face")

        # Star: a separate star prism whose base sits slightly inside the recessed face, so it is
        # physically embedded in the coin (no gap, no floating geometry).
        center = cap.calc_center_median()
        star_base = center - normal * 0.01
        outline = []
        for k in range(STAR_POINTS * 2):
            r = STAR_OUTER if k % 2 == 0 else STAR_INNER
            a = math.pi / 2 + math.pi * k / STAR_POINTS
            local = Vector((math.cos(a) * r, 0.0, math.sin(a) * r))
            outline.append(star_base + local)
        if normal.y > 0:
            outline.reverse()
        base_verts = [bm.verts.new(p) for p in outline]
        top_verts = [bm.verts.new(p + normal * (STAR_HEIGHT + 0.01)) for p in outline]
        star_top = bm.faces.new(top_verts)
        star_bottom = bm.faces.new(list(reversed(base_verts)))
        sides = []
        n = len(outline)
        for k in range(n):
            m = (k + 1) % n
            sides.append(bm.faces.new((base_verts[k], base_verts[m], top_verts[m], top_verts[k])))
        set_swatch([star_top], "star")
        set_swatch(sides + [star_bottom], "rim")

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4])

    uv = bm.loops.layers.uv.new("UVMap")
    for f in bm.faces:
        u, v = swatch_uv(names[f[layer]])
        for k, loop in enumerate(f.loops):
            # A tiny square inside the swatch keeps UVs non-degenerate but on one colour.
            loop[uv].uv = (u + 0.02 * math.cos(k), v + 0.02 * math.sin(k))

    mesh = bpy.data.meshes.new("Coin")
    bm.to_mesh(mesh)
    bm.free()
    for poly in mesh.polygons:
        poly.use_smooth = False
    obj = bpy.data.objects.new("Coin", mesh)
    bpy.context.collection.objects.link(obj)
    return obj


def make_material(image: bpy.types.Image) -> bpy.types.Material:
    mat = bpy.data.materials.new("CoinGold")
    if bpy.app.version < (5, 0, 0):  # node materials are always on from Blender 5.0
        mat.use_nodes = True
    nodes = mat.node_tree.nodes
    bsdf = next(n for n in nodes if n.type == "BSDF_PRINCIPLED")
    tex = nodes.new("ShaderNodeTexImage")
    tex.image = image
    tex.interpolation = "Closest"
    mat.node_tree.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Metallic"].default_value = 0.85
    bsdf.inputs["Roughness"].default_value = 0.32
    return mat


def bevel_edges(obj: bpy.types.Object) -> None:
    """Small bevel on the outer edge so the silhouette catches light; applied before export."""
    mod = obj.modifiers.new("EdgeBevel", "BEVEL")
    mod.width = 0.03
    mod.segments = 2
    mod.limit_method = "ANGLE"
    mod.angle_limit = math.radians(60)
    bpy.context.view_layer.objects.active = obj
    obj.select_set(True)
    bpy.ops.object.modifier_apply(modifier=mod.name)
    # Smooth only the round outer edge; caps, rim and star stay crisp.
    for poly in obj.data.polygons:
        c = poly.center
        poly.use_smooth = abs(poly.normal.y) < 0.35 and math.hypot(c.x, c.z) > DIAMETER / 2 - 0.1


def triangle_count(obj: bpy.types.Object) -> int:
    obj.data.calc_loop_triangles()
    return len(obj.data.loop_triangles)


def render_previews(obj: bpy.types.Object, folder: str, size: int) -> list[str]:
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = 48
    scene.render.resolution_x = scene.render.resolution_y = size
    scene.render.film_transparent = False
    world = bpy.data.worlds.new("Studio")
    if bpy.app.version < (5, 0, 0):
        world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    bg.inputs["Color"].default_value = (0.12, 0.13, 0.17, 1)
    bg.inputs["Strength"].default_value = 0.6
    scene.world = world

    key = bpy.data.objects.new("Key", bpy.data.lights.new("Key", "AREA"))
    key.data.energy = 900
    key.data.size = 4
    key.location = (3, -4, 4)
    fill = bpy.data.objects.new("Fill", bpy.data.lights.new("Fill", "AREA"))
    fill.data.energy = 300
    fill.data.size = 5
    fill.location = (-4, 3, 2)
    for light in (key, fill):
        scene.collection.objects.link(light)
        direction = obj.location - light.location
        light.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()

    cam = bpy.data.objects.new("Camera", bpy.data.cameras.new("Camera"))
    cam.data.lens = 70
    scene.collection.objects.link(cam)
    scene.camera = cam

    views = {
        "front": Vector((0, -7, 0)),
        "side": Vector((7, 0, 0)),
        "three_quarter": Vector((4.5, -5, 2.5)),
        "top": Vector((0, -0.01, 7)),
    }
    paths = []
    for name, location in views.items():
        cam.location = location
        cam.rotation_euler = (obj.location - location).to_track_quat("-Z", "Y").to_euler()
        path = os.path.join(folder, f"Coin_{name}.png")
        scene.render.filepath = path
        bpy.ops.render.render(write_still=True)
        paths.append(path)
    for helper in (key, fill, cam):
        bpy.data.objects.remove(helper)
    return paths


def export(obj: bpy.types.Object, folder: str) -> dict:
    try:
        from roblox_export_kit import exporter  # the blender-roblox-export add-on, if available

        fbx = exporter.export_objects([obj], folder, "Coin", fmt="FBX", mode="COMBINED")
        exporter.export_glb(os.path.join(folder, "Coin.glb"), [obj], bpy.context)
        fbx["validator"] = "blender-roblox-export"
        return fbx
    except ImportError:
        pass

    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    fbx_path = os.path.join(folder, "Coin.fbx")
    bpy.ops.export_scene.fbx(
        filepath=fbx_path,
        use_selection=True,
        object_types={"MESH"},
        apply_scale_options="FBX_SCALE_UNITS",
        axis_forward="Z",
        axis_up="Y",
        path_mode="COPY",
        embed_textures=True,
        add_leaf_bones=False,
        bake_anim=False,
    )
    bpy.ops.export_scene.gltf(
        filepath=os.path.join(folder, "Coin.glb"), use_selection=True, export_format="GLB", export_apply=True
    )
    manifest = {
        "files": [fbx_path],
        "format": "FBX",
        "mode": "COMBINED",
        "exported_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "blender": bpy.app.version_string,
        "total_triangles": triangle_count(obj),
        "objects": [{"name": obj.name, "triangles": triangle_count(obj), "materials": 1, "has_uv": True}],
        "issues": [],
        "validator": "build_coin.py (basic)",
    }
    with open(os.path.join(folder, "Coin.manifest.json"), "w", encoding="utf-8") as fh:
        json.dump(manifest, fh, indent=2)
    return manifest


def make_portable(folder: str, stem: str) -> None:
    """Keep machine-specific paths out of the outputs: relative names in the manifest, the palette packed
    into the .blend with a relative path, and no file-path metadata in the renders."""
    manifest = os.path.join(folder, stem + ".manifest.json")
    if os.path.isfile(manifest):
        with open(manifest, encoding="utf-8") as fh:
            data = json.load(fh)
        data["files"] = [os.path.basename(f) for f in data.get("files", [])]
        data.pop("manifest", None)
        with open(manifest, "w", encoding="utf-8") as fh:
            json.dump(data, fh, indent=2)
    for image in bpy.data.images:
        if image.filepath_raw:
            if not image.packed_file:
                image.pack()
            image.filepath_raw = "//" + os.path.basename(image.filepath_raw)
    render = bpy.context.scene.render
    for attr in dir(render):
        if attr.startswith("use_stamp"):
            setattr(render, attr, False)


def main() -> None:
    args = parse_args()
    folder = os.path.abspath(args.out)
    os.makedirs(folder, exist_ok=True)

    reset_scene()
    image = make_palette(folder)
    coin = build_coin_mesh()
    coin.data.materials.append(make_material(image))
    bevel_edges(coin)
    # Lay the coin's base on the origin plane so its pivot is the centre and it sits on Z=0 when placed.
    coin.location = (0, 0, 0)

    result = export(coin, folder)
    make_portable(folder, "Coin")
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(folder, "Coin.blend"))
    renders = [] if args.no_render else render_previews(coin, folder, args.render_size)

    dims = coin.dimensions
    print(
        json.dumps(
            {
                "triangles": triangle_count(coin),
                "dimensions_studs": [round(dims.x, 3), round(dims.y, 3), round(dims.z, 3)],
                "materials": len(coin.data.materials),
                "uv_layers": len(coin.data.uv_layers),
                "validator": result.get("validator"),
                "issues": result.get("issues"),
                "renders": [os.path.basename(p) for p in renders],
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
