"""Headless build of the pound's evacuation kit (batch 8): rotating beacon, standby lamp, kennel strikes.  (2026-12-21)

    blender --background --factory-startup --python-exit-code 1 --python Tools/Pound/build_evacuation.py -- \
        --out Saved/BlenderExchange/Pound [--views detail] [--samples 64] [--export]

Writes <out>/previews/evac_*.png and <out>/fbx/*.fbx (regenerable, git-ignored) and two TRACKED files:
Tools/Pound/manifest/evacuation_manifest.json and Tools/Pound/blend/evacuation.blend.
"""
import json
import os
import sys

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)


def _args():
    return sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []


def arg(flag, default=None):
    a = _args()
    return a[a.index(flag) + 1] if flag in a and a.index(flag) + 1 < len(a) else default


os.environ["POUND_WORLD_SCALE"] = arg("--scale", "1.5")

import bpy                                    # noqa: E402

from pound_kit import arch as A               # noqa: E402
from pound_kit import prims as P              # noqa: E402
from pound_kit import studio as S             # noqa: E402
from pound_kit import evacuation as V         # noqa: E402
from pound_kit import kennel as K             # noqa: E402

OUT = os.path.abspath(arg("--out", os.path.join(HERE, "..", "..", "Saved", "BlenderExchange", "Pound")))
VIEWS = arg("--views", "detail")
SAMPLES = int(arg("--samples", "64"))
CM = P.CM
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.context.preferences.filepaths.save_version = 0
scn = bpy.context.scene
scn.unit_settings.system = 'METRIC'


def collection(name):
    c = bpy.data.collections.new(name)
    scn.collection.children.link(c)
    return c


c_assets, c_sheet, c_studio = collection("Kit_Evacuation_Assets"), collection("Review_Evacuation"), collection("Studio")
M = S.palette()
kit = V.build_all(c_assets, M)

tris = {k: P.tri_count(ob) for k, ob in kit.items()}
BUDGET = {"beacon_wall": 3200, "beacon_ceiling": 2800, "beacon_dome": 500, "beacon_reflector": 500, "standby_wall": 1300,
          "strike": 700, "evac_run1": 900, "evac_run2": 1200}
print("TRIS", tris, "| total", sum(tris.values()))
over = {k: (tris[k], BUDGET[k]) for k in kit if tris[k] > BUDGET[k]}
flat = {k: P.degenerate_count(ob) for k, ob in kit.items()}
assert not over, "over budget: %s" % over
assert not any(flat.values()), "zero-area triangles: %s" % flat
unused = {k: [m.name for i, m in enumerate(ob.data.materials) if not any(p.material_index == i for p in ob.data.polygons)] for k, ob in kit.items()}
assert not any(unused.values()), "material slots with no faces: %s" % unused
manifest = {
    "units": "Unreal cm, native", "axes": "Blender: Z up. Unreal import flips Y.",
    "wall_x": V.WALL_X, "ceil_z": V.CEIL_Z, "collision": "none on purpose: every piece is small, out of a cat's way or against a wall",
    "assets": {ob.name: {"key": k, "tris": tris[k], "materials": [m.name for m in ob.data.materials], "collision_boxes": [], "collision_hulls": []}
               for k, ob in kit.items()},
}
with open(os.path.join(HERE, "manifest", "evacuation_manifest.json"), "w", encoding="utf-8", newline="\n") as fh:
    json.dump(manifest, fh, indent=2)
    fh.write("\n")

if "--export" in _args():
    fbx = os.path.join(OUT, "fbx")
    os.makedirs(fbx, exist_ok=True)
    for ob in kit.values():
        bpy.ops.object.select_all(action='DESELECT')
        ob.select_set(True)
        bpy.context.view_layer.objects.active = ob
        bpy.ops.export_scene.fbx(filepath=os.path.join(fbx, ob.name + ".fbx"), use_selection=True, object_types={'MESH'},
                                 use_mesh_modifiers=True, mesh_smooth_type='FACE', use_triangles=True, add_leaf_bones=False,
                                 bake_anim=False, apply_scale_options='FBX_SCALE_UNITS')
        print("FBX", ob.name)

# ---- the review scene: a wall with a beacon and a standby lamp, a ceiling beacon, and one real kennel with its strike
kn = K.build_all(c_assets, M)


def put(ob, x, y, z=0.0, yaw=0.0):
    return A.place(c_sheet, ob, x, y, z, yaw)


for k in ("beacon_wall", "beacon_dome"):
    put(kit[k], 0, -24, 40, -90)
put(kit["beacon_reflector"], 0, -24, 40, -60)
put(kit["beacon_ceiling"], 60, -24, 40)
put(kit["standby_wall"], 120, 0, 40)
put(kit["beacon_reflector"], 170, -24, 40, -60)
KX = 330.0
put(kn["plinth1"], KX, 0)
for t in range(2):
    z = 22.5 + 97.5 * t
    put(kn["shell"], KX, 0, z)
    put(kn["door"], KX + V.HINGE[0], V.HINGE[1], z + V.HINGE[2], 70.0 if t else 0.0)
    put(kit["strike"], KX + V.HINGE[0], V.HINGE[1], z + V.HINGE[2])
put(kn["cap1"], KX, 0, 22.5 + 195.0)
put(kit["evac_run1"], KX, 0, 22.5 + 195.0)
import bmesh                                   # noqa: E402
bm = bmesh.new()
P.box(bm, -200, 500, 0.0, 10.0, -60, 330, mat=0)
P.box(bm, -200, 500, -600, 10.0, -62, -60, mat=0)
bmesh.ops.scale(bm, vec=(A.N, A.N, A.N), verts=bm.verts[:])
bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
me = bpy.data.meshes.new("Room")
bm.to_mesh(me)
me.materials.append(M["plaster"])
c_sheet.objects.link(bpy.data.objects.new("Room", me))
bpy.ops.object.select_all(action='DESELECT')
blend = os.path.join(HERE, "blend", "evacuation.blend")
bpy.ops.wm.save_as_mainfile(filepath=blend, compress=True)
print("SAVED", blend)

if VIEWS != "none":
    S.setup_cycles(scn, SAMPLES)
    w = bpy.data.worlds.new("W")
    scn.world = w
    w.use_nodes = True
    next(n for n in w.node_tree.nodes if n.type == 'BACKGROUND').inputs[0].default_value = (0.6, 0.65, 0.72, 1.0)
    sun = bpy.data.lights.new("Sun", 'SUN')
    sun.energy, sun.angle = 3.0, 0.1
    so = bpy.data.objects.new("Sun", sun)
    so.rotation_euler = (0.8, 0.25, 0.4)
    c_studio.objects.link(so)
    c_assets.hide_render = True
    for n, loc, tgt, lens in (("evac_fixtures", (45, -190, 70), (62, -10, 40), 40), ("evac_beacon", (38, -92, 62), (0, -18, 38), 55),
                              ("evac_kennel", (250, -330, 190), (KX, -60, 130), 35), ("evac_strike", (262, -190, 95), (282, -106, 78), 50)):
        d = bpy.data.cameras.new(n)
        d.lens = lens
        c = bpy.data.objects.new(n, d)
        c_studio.objects.link(c)
        from mathutils import Vector
        a, b = Vector([v * CM for v in loc]), Vector([v * CM for v in tgt])
        c.location = a
        c.rotation_euler = (b - a).to_track_quat('-Z', 'Y').to_euler()
        S.render(scn, c, os.path.join(OUT, "previews", n + ".png"), (1200, 900))
print("DONE")
