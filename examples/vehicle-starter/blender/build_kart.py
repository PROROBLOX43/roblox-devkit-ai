"""Build a small go-kart in Blender, ready for the vehicle-starter rig.

Run with Blender (4.2+):
    blender --background --factory-startup --python build_kart.py -- --out export
or with the `bpy` module from PyPI:
    python build_kart.py --out export

Objects (names matter, the rig looks for them):
    Body      chassis, nose, side pods, seat, steering wheel, engine and bumpers as one mesh
    WheelFL   front left wheel, pivot at its centre
    WheelFR   front right
    WheelRL   rear left
    WheelRR   rear right

Every object has one material and one small palette texture, UVs inside 0-1, and all body pieces
overlap the floor pan so nothing floats. Everything is exported as ONE combined FBX (Kart.fbx) for a
single 3D Importer import. The front of the kart is -Y in Blender. The rig works out forward from the
wheel names, so it drives correctly whichever way the import faces.
"""

from __future__ import annotations

import argparse
import json
import math
import os
import sys

import bpy  # noqa: I001  (bpy must be imported before bmesh when using the PyPI module)
import bmesh
from mathutils import Matrix, Vector

SWATCHES = {
    "paint": (0.90, 0.22, 0.16),
    "paint_dark": (0.62, 0.12, 0.10),
    "metal": (0.55, 0.57, 0.62),
    "black": (0.06, 0.06, 0.07),
    "tire": (0.11, 0.11, 0.12),
    "rim": (0.85, 0.86, 0.88),
    "seat": (0.15, 0.16, 0.20),
    "accent": (1.00, 0.78, 0.20),
}
NAMES = list(SWATCHES)

WHEELBASE = 4.6  # studs between axles
TRACK_FRONT = 3.9  # studs between front wheel centres
TRACK_REAR = 4.1
FRONT_RADIUS = 0.75
REAR_RADIUS = 0.85
FRONT_WIDTH = 0.7
REAR_WIDTH = 0.9


def parse_args() -> argparse.Namespace:
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else sys.argv[1:]
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--out", default="export")
    parser.add_argument("--no-render", action="store_true")
    parser.add_argument("--render-size", type=int, default=768)
    return parser.parse_args(argv)


def palette(folder: str) -> bpy.types.Image:
    size = 8 * 32
    image = bpy.data.images.new("KartPalette", width=size, height=32, alpha=False)
    pixels = []
    for _y in range(32):
        for x in range(size):
            r, g, b = SWATCHES[NAMES[x // 32]]
            pixels += [r, g, b, 1.0]
    image.pixels.foreach_set(pixels)
    image.filepath_raw = os.path.join(folder, "KartPalette.png")
    image.file_format = "PNG"
    image.save()
    return image


def material(image: bpy.types.Image) -> bpy.types.Material:
    mat = bpy.data.materials.new("KartPalette")
    if bpy.app.version < (5, 0, 0):
        mat.use_nodes = True
    nodes = mat.node_tree.nodes
    bsdf = next(n for n in nodes if n.type == "BSDF_PRINCIPLED")
    tex = nodes.new("ShaderNodeTexImage")
    tex.image = image
    tex.interpolation = "Closest"
    mat.node_tree.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.45
    return mat


class Builder:
    """Collects pieces into one BMesh, each tagged with a palette swatch."""

    def __init__(self) -> None:
        self.bm = bmesh.new()
        self.layer = self.bm.faces.layers.int.new("swatch")

    def _tag_new(self, before: set, swatch: str) -> None:
        for f in self.bm.faces:
            if f not in before:
                f[self.layer] = NAMES.index(swatch)

    def box(self, center, size, swatch: str, bevel: float = 0.0, rot_x: float = 0.0) -> None:
        before = set(self.bm.faces)
        matrix = Matrix.Translation(center) @ Matrix.Rotation(rot_x, 4, "X") @ Matrix.Diagonal((*size, 1.0))
        result = bmesh.ops.create_cube(self.bm, size=1.0, matrix=matrix)
        if bevel > 0:
            edges = list({e for v in result["verts"] for e in v.link_edges})
            bmesh.ops.bevel(self.bm, geom=edges, offset=bevel, segments=2, affect="EDGES", profile=0.5)
        self._tag_new(before, swatch)

    def cylinder(self, center, radius, depth, axis: str, swatch: str, segments: int = 16) -> None:
        before = set(self.bm.faces)
        rot = {"X": Matrix.Rotation(math.pi / 2, 4, "Y"), "Y": Matrix.Rotation(math.pi / 2, 4, "X"), "Z": Matrix()}[
            axis
        ]
        bmesh.ops.create_cone(
            self.bm,
            cap_ends=True,
            cap_tris=True,  # triangle-fan caps: no n-gons
            segments=segments,
            radius1=radius,
            radius2=radius,
            depth=depth,
            matrix=Matrix.Translation(center) @ rot,
        )
        self._tag_new(before, swatch)

    def torus_ring(self, center, radius, tube, axis_rot: Matrix, swatch: str) -> None:
        """Steering-wheel rim: a ring of short cylinders would be heavy, so use a low-poly torus."""
        before = set(self.bm.faces)
        major, minor = 16, 6
        rings = []
        for i in range(major):
            a = 2 * math.pi * i / major
            ring = []
            for j in range(minor):
                b = 2 * math.pi * j / minor
                p = Vector(((radius + tube * math.cos(b)) * math.cos(a), (radius + tube * math.cos(b)) * math.sin(a),
                            tube * math.sin(b)))
                ring.append(self.bm.verts.new(Vector(center) + axis_rot.to_3x3() @ p))
            rings.append(ring)
        for i in range(major):
            for j in range(minor):
                a, b = rings[i][j], rings[(i + 1) % major][j]
                c, d = rings[(i + 1) % major][(j + 1) % minor], rings[i][(j + 1) % minor]
                self.bm.faces.new((a, b, c, d))
        self._tag_new(before, swatch)

    def to_object(self, name: str, mat: bpy.types.Material, smooth_swatches=()) -> bpy.types.Object:
        bmesh.ops.recalc_face_normals(self.bm, faces=self.bm.faces)
        uv = self.bm.loops.layers.uv.new("UVMap")
        for f in self.bm.faces:
            index = f[self.layer]
            u = (index * 32 + 16) / (len(NAMES) * 32)
            for k, loop in enumerate(f.loops):
                loop[uv].uv = (u + 0.01 * math.cos(k), 0.5 + 0.2 * math.sin(k))
        mesh = bpy.data.meshes.new(name)
        smooth = {NAMES.index(s) for s in smooth_swatches}
        tags = [f[self.layer] for f in self.bm.faces]
        self.bm.to_mesh(mesh)
        self.bm.free()
        for poly, tag in zip(mesh.polygons, tags):
            poly.use_smooth = tag in smooth
        mesh.materials.append(mat)
        obj = bpy.data.objects.new(name, mesh)
        bpy.context.collection.objects.link(obj)
        return obj


def build_body(mat) -> bpy.types.Object:
    b = Builder()
    # Floor pan: everything else overlaps it, so the body is one solid, connected piece.
    b.box((0, 0, 0.55), (3.0, 6.2, 0.3), "metal", bevel=0.06)
    # Nose cone and front bumper.
    b.box((0, -3.0, 0.75), (2.6, 1.4, 0.55), "paint", bevel=0.18)
    b.box((0, -3.75, 0.55), (3.6, 0.3, 0.3), "black", bevel=0.08)
    b.box((0, -2.2, 0.95), (1.6, 1.0, 0.35), "accent", bevel=0.1)  # number plate
    # Side pods sit on the pan between the wheels.
    for side in (-1, 1):
        b.box((side * 1.55, 0.1, 0.8), (0.55, 2.6, 0.55), "paint", bevel=0.15)
        b.box((side * 1.55, 0.1, 1.1), (0.45, 2.2, 0.12), "paint_dark", bevel=0.04)
    # Seat: base and back, both resting on the pan.
    b.box((0, 0.8, 0.9), (1.4, 1.3, 0.4), "seat", bevel=0.12)
    b.box((0, 1.45, 1.55), (1.4, 0.3, 1.4), "seat", bevel=0.12, rot_x=math.radians(-12))
    # Steering column from the pan up to the wheel, and the wheel itself.
    column_base, column_top = Vector((0, -1.2, 0.7)), Vector((0, -0.55, 1.75))
    mid = (column_base + column_top) / 2
    length = (column_top - column_base).length
    tilt = math.atan2(column_top.y - column_base.y, column_top.z - column_base.z)
    b.box(mid, (0.14, 0.14, length), "black", rot_x=-tilt)
    rot = Matrix.Rotation(-tilt, 4, "X")
    b.torus_ring(column_top, 0.42, 0.06, rot, "black")
    b.box(column_top, (0.8, 0.08, 0.08), "black", rot_x=-tilt)
    # Engine block, exhaust and rear bumper behind the seat.
    b.box((0, 2.35, 1.0), (1.3, 0.9, 0.8), "metal", bevel=0.08)
    b.cylinder((0.45, 2.9, 1.05), 0.12, 0.6, "Y", "black", segments=10)
    b.box((0, 3.25, 0.65), (3.9, 0.3, 0.35), "black", bevel=0.08)
    # Axle housings: reach out to the wheel hubs so the wheels visibly mount to the chassis.
    for y, track, width in ((-WHEELBASE / 2, TRACK_FRONT, FRONT_WIDTH), (WHEELBASE / 2, TRACK_REAR, REAR_WIDTH)):
        b.cylinder((0, y, FRONT_RADIUS if y < 0 else REAR_RADIUS), 0.12, track - width, "X", "metal", segments=10)
        b.box((0, y, 0.6), (track - width - 0.2, 0.25, 0.25), "metal")
    return b.to_object("Body", mat)


def build_wheel(name, center, radius, width, mat) -> bpy.types.Object:
    b = Builder()
    b.cylinder((0, 0, 0), radius, width, "X", "tire", segments=24)
    b.cylinder((0, 0, 0), radius * 0.62, width + 0.04, "X", "rim", segments=16)
    b.cylinder((0, 0, 0), radius * 0.2, width + 0.1, "X", "metal", segments=10)
    obj = b.to_object(name, mat, smooth_swatches=("tire",))
    obj.location = center
    return obj


def render(objects, folder: str, size: int) -> list:
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = 48
    scene.render.resolution_x = scene.render.resolution_y = size
    world = bpy.data.worlds.new("Studio")
    if bpy.app.version < (5, 0, 0):
        world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    bg.inputs["Color"].default_value = (0.12, 0.13, 0.17, 1)
    bg.inputs["Strength"].default_value = 0.7
    scene.world = world
    sun = bpy.data.objects.new("Sun", bpy.data.lights.new("Sun", "SUN"))
    sun.data.energy = 3.5
    sun.rotation_euler = (math.radians(50), 0, math.radians(35))
    scene.collection.objects.link(sun)
    ground = bpy.data.objects.new("Ground", bpy.data.meshes.new("Ground"))
    gbm = bmesh.new()
    bmesh.ops.create_grid(gbm, x_segments=1, y_segments=1, size=30)
    gbm.to_mesh(ground.data)
    gbm.free()
    scene.collection.objects.link(ground)
    cam = bpy.data.objects.new("Camera", bpy.data.cameras.new("Camera"))
    cam.data.lens = 50
    scene.collection.objects.link(cam)
    scene.camera = cam
    target = Vector((0, 0, 0.9))
    views = {
        "front": Vector((0, -16, 2.5)),
        "rear": Vector((0, 16, 2.5)),
        "side": Vector((16, 0, 2.0)),
        "three_quarter": Vector((10, -11, 6.5)),
    }
    paths = []
    for name, location in views.items():
        cam.location = location
        cam.rotation_euler = (target - location).to_track_quat("-Z", "Y").to_euler()
        path = os.path.join(folder, f"Kart_{name}.png")
        scene.render.filepath = path
        bpy.ops.render.render(write_still=True)
        paths.append(path)
    for helper in (sun, ground, cam):
        bpy.data.objects.remove(helper)
    return paths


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
    bpy.ops.wm.read_factory_settings(use_empty=True)

    mat = material(palette(folder))
    body = build_body(mat)
    wheels = [
        build_wheel("WheelFL", (-TRACK_FRONT / 2, -WHEELBASE / 2, FRONT_RADIUS), FRONT_RADIUS, FRONT_WIDTH, mat),
        build_wheel("WheelFR", (TRACK_FRONT / 2, -WHEELBASE / 2, FRONT_RADIUS), FRONT_RADIUS, FRONT_WIDTH, mat),
        build_wheel("WheelRL", (-TRACK_REAR / 2, WHEELBASE / 2, REAR_RADIUS), REAR_RADIUS, REAR_WIDTH, mat),
        build_wheel("WheelRR", (TRACK_REAR / 2, WHEELBASE / 2, REAR_RADIUS), REAR_RADIUS, REAR_WIDTH, mat),
    ]
    objects = [body, *wheels]

    try:
        from roblox_export_kit import exporter

        result = exporter.export_objects(objects, folder, "Kart", fmt="FBX", mode="COMBINED")
        result["validator"] = "blender-roblox-export"
    except ImportError:
        bpy.ops.object.select_all(action="DESELECT")
        for o in objects:
            o.select_set(True)
        bpy.ops.export_scene.fbx(
            filepath=os.path.join(folder, "Kart.fbx"),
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
        result = {"validator": "build_kart.py (basic)", "issues": []}
    make_portable(folder, "Kart")
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(folder, "Kart.blend"))
    renders = [] if args.no_render else render(objects, folder, args.render_size)

    report = {}
    for o in objects:
        o.data.calc_loop_triangles()
        report[o.name] = {"triangles": len(o.data.loop_triangles), "size": [round(v, 2) for v in o.dimensions]}
    print(json.dumps({"objects": report, "validator": result.get("validator"), "issues": result.get("issues"),
                      "renders": [os.path.basename(p) for p in renders]}, indent=2))


if __name__ == "__main__":
    main()
