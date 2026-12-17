"""Headless build of the pound's vertical kit (batch 6): stairs, rails, roof and basement pieces.

  pound_kit/vertical.py   stair flight + rail, level rail + closing post, skylight, drain grate, roof tank,
                          vehicle-ramp module, steel fire-escape flight

    blender --background --factory-startup --python-exit-code 1 --python Tools/Pound/build_vertical.py -- \
        --out Saved/BlenderExchange/Pound [--views sheet,detail] [--samples 96] [--cat <cat.fbx>] [--export]

Writes  <out>/previews/vertical_*.png and <out>/fbx/*.fbx (with --export) - regenerable, git-ignored - and two
TRACKED files: Tools/Pound/manifest/vertical_manifest.json (read by the Unreal importer and the map generators)
and the editable source Tools/Pound/blend/Pound_Vertical.blend. Review scenes: a sheet of all nine pieces, and
one dog-leg stair assembled from two flights, two landings, rails and a rail panel, with the cat on a tread.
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

import bmesh                                  # noqa: E402
import bpy                                    # noqa: E402
from mathutils import Vector                  # noqa: E402

from pound_kit import arch as A               # noqa: E402
from pound_kit import prims as P              # noqa: E402
from pound_kit import studio as S             # noqa: E402
from pound_kit import vertical as V           # noqa: E402

OUT = os.path.abspath(arg("--out", os.path.join(HERE, "..", "..", "Saved", "BlenderExchange", "Pound")))
VIEWS = set(arg("--views", "sheet,detail").split(","))
SAMPLES = int(arg("--samples", "96"))
CAT = arg("--cat")
PREV = os.path.join(OUT, "previews")
os.makedirs(PREV, exist_ok=True)
CM = P.CM

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.context.preferences.filepaths.save_version = 0
scn = bpy.context.scene
scn.unit_settings.system = 'METRIC'


def collection(name):
    c = bpy.data.collections.new(name)
    scn.collection.children.link(c)
    return c


c_assets, c_ucx = collection("Kit_Vertical_Assets"), collection("Kit_Vertical_Collision")
c_sheet, c_studio = collection("Review_Vertical"), collection("Studio")
M = S.palette()
kit = dict(V.build_all(c_assets, M))
ucx = dict(V.build_collision(c_ucx, kit))
c_ucx.hide_render = True
MATS, COLLISION, HULLS = V.MATS, V.COLLISION, V.HULLS

# ------------------------------------------------------------------ the review scenes
SHEET_MAT = S._mat("Studio_Sheet", (0.20, 0.21, 0.23), 0.90)
gm = bpy.data.meshes.new("Sheet_Ground")
gm.from_pydata([(-3000 * CM, -4000 * CM, -0.16), (6000 * CM, -4000 * CM, -0.16), (6000 * CM, 3000 * CM, -0.16), (-3000 * CM, 3000 * CM, -0.16)], [], [(0, 1, 2, 3)])
gm.materials.append(SHEET_MAT)
c_sheet.objects.link(bpy.data.objects.new("Sheet_Ground", gm))


def put(key, x, y, z=0.0, yaw=0.0):
    return A.place(c_sheet, kit[key], x, y, z, yaw)


def slab(name, x0, x1, y0, y1, z0, z1):
    """A plain concrete box (a landing) for the review scene."""
    bm = bmesh.new()
    P.box(bm, x0, x1, y0, y1, z0, z1, mat=0)
    bmesh.ops.scale(bm, vec=(A.N, A.N, A.N), verts=bm.verts[:])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    me.materials.append(M["concrete"])
    ob = bpy.data.objects.new(name, me)
    c_sheet.objects.link(ob)
    return ob


# sheet: two rows, nine pieces
put("stair", 0, 0)
put("escape", 520, 0)
put("ramp", 1000, -112.5 + 112.5)
put("tank", 1500, 0)
put("stair_rail", 0, 330)
put("rail", 650, 330)
put("rail_post", 850, 330)
put("skylight", 1050, 420, 150.0)
put("grate", 1350, 420, 44.0)
# the dog-leg: two flights, two landings, rails on the inner sides, a rail panel and its closing post
DX, DY = 0.0, -2600.0
L1 = V.RUN
put("stair", DX, DY)
put("stair", DX + L1 + 180.0, DY + 190.0, V.TOTAL, 180.0)
slab("Landing_Mid", DX + L1, DX + L1 + 180.0, DY - 90.0, DY + 280.0, V.TOTAL - 18.0, V.TOTAL)
slab("Landing_Upper", DX - 200.0, DX + L1 - 174.375, DY + 100.0, DY + 280.0, 2 * V.TOTAL - 18.0, 2 * V.TOTAL)
put("stair_rail", DX, DY + 87.5)
put("stair_rail", DX + L1 + 180.0, DY + 102.5, V.TOTAL, 180.0)
put("rail", DX - 40.0, DY + 102.5, 2 * V.TOTAL)
put("rail_post", DX - 40.0 + 112.5, DY + 102.5, 2 * V.TOTAL)

# ------------------------------------------------------------------ light and cameras
S.sky(scn, rgb=(0.62, 0.70, 0.86), strength=1.0)
S.sun(c_studio, "Sun_Sheet", elev_deg=34.0, azim_deg=-128.0, energy=3.4, rgb=(1.0, 0.86, 0.70), angle_deg=4.0)
S.setup_cycles(scn, SAMPLES)
try:
    scn.view_settings.view_transform = 'AgX'
    scn.view_settings.look = 'AgX - Medium High Contrast'
except Exception as ex:                        # noqa: BLE001
    print("view transform:", str(ex)[:80])


def cam(name, loc, tgt, lens):
    k = 1.0 / P.KS                             # S.camera works in authoring units; these positions are native cm
    c = S.camera(c_studio, "Cam_" + name, tuple(v * k for v in loc), tuple(v * k for v in tgt), lens)
    c.data.clip_end = 400.0
    return c


CAMS = {
    "vertical_sheet": ((1350, -1500, 1000), (800, 180, 150), 30, (2200, 1100), "sheet"),
    "vertical_detail": ((900, DY - 850, 520), (330, DY + 100, 270), 28, (1500, 1100), "detail"),
    "vertical_detail_cat": ((20, DY - 260, 330), (150, DY, 100), 30, (1400, 1000), "detail"),
    "vertical_detail_top": ((-250, DY + 250, 640), (80, DY + 90, 480), 28, (1400, 1000), "detail"),
    "vertical_detail_roof": ((1150, 140, 380), (1050, 420, 110), 28, (1400, 1000), "detail"),
}
cams = {n: (cam(n, loc, tgt, lens), res, grp) for n, (loc, tgt, lens, res, grp) in CAMS.items()}


# ------------------------------------------------------------------ numbers
def bbox_cm(ob):
    dg = bpy.context.evaluated_depsgraph_get()
    ev = ob.evaluated_get(dg)
    me = ev.to_mesh()
    co = [v.co for v in me.vertices]
    lo = [min(c[i] for c in co) / CM for i in range(3)]
    hi = [max(c[i] for c in co) / CM for i in range(3)]
    ev.to_mesh_clear()
    return lo, hi


tris = {k: P.tri_count(ob) for k, ob in kit.items()}
BUDGET = {"stair": 700, "stair_rail": 900, "rail": 700, "rail_post": 60, "skylight": 500, "grate": 500,
          "tank": 2500, "ramp": 300, "escape": 1200}
for k, ob in kit.items():
    lo, hi = bbox_cm(ob)
    print("BBOX %-10s x %8.2f..%8.2f  y %8.2f..%8.2f  z %8.2f..%8.2f" % (k, lo[0], hi[0], lo[1], hi[1], lo[2], hi[2]))
manifest = {
    "units": "Unreal cm, native. Stair numbers: riser 24.7, going 39.375, 10 risers -> a flight rises 247.0 over 354.375",
    "axes": "Blender: X right, front at -Y, Z up. Unreal import flips Y, so a piece's front is +Y in mesh space.",
    "sockets": {k: (list(v) if isinstance(v, (tuple, list)) else v) for k, v in V.SOCKETS.items()},
    "origins": {"stair / escape": "foot of the first riser, centre of the width, on the lower floor; climbs along +X",
                "stair_rail": "the same origin, in the XZ plane at y = 0 (the map moves it onto a stringer)",
                "rail": "centre of its length at the floor; the one post is at the -X end",
                "rail_post": "centre at the floor",
                "skylight": "centre of the cell at the CEILING line; the roof surface is at z = 44",
                "grate": "centre of the cell at ground level; the slab goes down",
                "tank": "centre of the base",
                "ramp": "the low end, centre of the width, at the low level; climbs along +X"},
    "assets": {ob.name: {"key": k, "tris": tris[k], "materials": [m.name for m in ob.data.materials],
                         "collision_boxes": [list(bx) for bx in COLLISION.get(k, [])],
                         "collision_hulls": [[list(p) for p in h] for h in HULLS.get(k, [])]} for k, ob in kit.items()},
}
MANIFEST_DIR = os.path.join(HERE, "manifest")
os.makedirs(MANIFEST_DIR, exist_ok=True)
with open(os.path.join(MANIFEST_DIR, "vertical_manifest.json"), "w", encoding="utf-8", newline="\n") as fh:
    json.dump(manifest, fh, indent=2)
    fh.write("\n")
print("TRIS", tris, "| kit total", sum(tris.values()))
over = {k: (tris[k], BUDGET[k]) for k in kit if tris[k] > BUDGET[k]}
print("BUDGET", over or "all within")
flat = {k: P.degenerate_count(ob) for k, ob in kit.items()}
print("DEGENERATE", {k: v for k, v in flat.items() if v} or "none")
assert not over, "over budget: %s" % over
assert not any(flat.values()), "zero-area triangles: Unreal would drop them and the counts would not match"
unused = {k: [m.name for i, m in enumerate(ob.data.materials) if not any(p.material_index == i for p in ob.data.polygons)] for k, ob in kit.items()}
assert not any(unused.values()), "material slots with no faces: %s" % {k: v for k, v in unused.items() if v}


def check_hull(ob):
    """Convex (every vertex on or behind every face plane) with exactly eight corners."""
    me = ob.data
    ok = len(me.vertices) == 8
    for p in me.polygons:
        n, c = p.normal, me.vertices[p.vertices[0]].co
        if any((v.co - c).dot(n) > 1e-6 for v in me.vertices):
            ok = False
    return ok


bad = [h.name for hs in ucx.values() for h in hs if h.name.startswith("UCX_") and not check_hull(h)]
print("HULLS", sum(1 for hs in ucx.values() for h in hs if h.name.startswith("UCX_")), "| not convex-8:", bad or "none")
assert not bad, "bad hulls: %s" % bad

# ------------------------------------------------------------------ editable source
blend_dir = os.path.join(HERE, "blend")
os.makedirs(blend_dir, exist_ok=True)
scn.camera = cams["vertical_sheet"][0]
blend_path = os.path.join(blend_dir, "Pound_Vertical.blend")
for attempt in range(5):                       # a virus scanner or indexer can hold the file for a moment: try again
    try:
        bpy.ops.wm.save_as_mainfile(filepath=blend_path, compress=True)
        break
    except RuntimeError as ex:
        print("save attempt %d: %s" % (attempt + 1, str(ex).strip()[:90]))
        if os.path.exists(blend_path + "@"):
            os.remove(blend_path + "@")
        if attempt == 4:
            raise
        import time
        time.sleep(2.0)
print("SAVED", blend_path)

# ------------------------------------------------------------------ FBX
if "--export" in _args():
    fbx_dir = os.path.join(OUT, "fbx")
    os.makedirs(fbx_dir, exist_ok=True)
    for akey, ob in kit.items():
        bpy.ops.object.select_all(action='DESELECT')
        ob.select_set(True)
        for hull in ucx.get(akey, []):
            hull.select_set(True)
        bpy.context.view_layer.objects.active = ob
        bpy.ops.export_scene.fbx(filepath=os.path.join(fbx_dir, ob.name + ".fbx"), use_selection=True,
                                 object_types={'MESH'}, use_mesh_modifiers=True, mesh_smooth_type='FACE',
                                 use_triangles=True, add_leaf_bones=False, bake_anim=False,
                                 apply_scale_options='FBX_SCALE_UNITS')
        print("FBX", ob.name, "+ %d collision object(s)" % len(ucx.get(akey, [])))

# ------------------------------------------------------------------ previews
c_assets.hide_render = True                    # the originals sit at the origin for export only
if CAT and os.path.exists(CAT) and VIEWS - {"none"}:
    S.bring_cat(scn, CAT, (200 * CM, 0.0, 0.0), 0.0)                                    # sheet scale cat
    S.bring_cat(scn, CAT, (3.5 * V.GOING * CM + DX * CM, DY * CM, 4 * V.RISE * CM), 0.0)   # on tread 3 of the dog-leg

for name, (camera, res, grp) in cams.items():
    if grp not in VIEWS:
        continue
    S.render(scn, camera, os.path.join(PREV, name + ".png"), res)
print("DONE")
