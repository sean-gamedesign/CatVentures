"""Headless build of the pound's mechanism kit (batch 7): the platform scale and the counterweighted sash gate.

  pound_kit/mechanism.py   scale base + deck (moving), sash-gate frame + leaf (moving)

    blender --background --factory-startup --python-exit-code 1 --python Tools/Pound/build_mechanism.py -- \
        --out Saved/BlenderExchange/Pound [--views sheet,detail] [--samples 96] [--cat <cat.fbx>] [--export]

Writes  <out>/previews/mech_*.png and <out>/fbx/*.fbx (with --export) - regenerable, git-ignored - and two
TRACKED files: Tools/Pound/manifest/mechanism_manifest.json and Tools/Pound/blend/mechanism.blend.
Review scenes: a sheet of the four meshes; the scale with the deck at rest (top z = 12) and sunk 9; the gate on a
wall stand-in (135 x 307.5 opening), closed and with the leaf raised 64.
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
from pound_kit import mechanism as V          # noqa: E402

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


c_assets, c_ucx = collection("Kit_Mechanism_Assets"), collection("Kit_Mechanism_Collision")
c_sheet, c_studio = collection("Review_Mechanism"), collection("Studio")
M = S.palette()
kit = dict(V.build_all(c_assets, M))
ucx = dict(V.build_collision(c_ucx, kit))
c_ucx.hide_render = True
MATS, COLLISION, HULLS = V.MATS, V.COLLISION, V.HULLS

# ------------------------------------------------------------------ the review scenes
SHEET_MAT = S._mat("Studio_Sheet", (0.20, 0.21, 0.23), 0.90)
gm = bpy.data.meshes.new("Sheet_Ground")
gm.from_pydata([(-3000 * CM, -4000 * CM, -0.01), (6000 * CM, -4000 * CM, -0.01), (6000 * CM, 3000 * CM, -0.01), (-3000 * CM, 3000 * CM, -0.01)], [], [(0, 1, 2, 3)])
gm.materials.append(SHEET_MAT)
c_sheet.objects.link(bpy.data.objects.new("Sheet_Ground", gm))


def put(key, x, y, z=0.0, yaw=0.0):
    return A.place(c_sheet, kit[key], x, y, z, yaw)


def slab(name, x0, x1, y0, y1, z0, z1):
    """A plain plaster box (the wall stand-in) for the review scene."""
    bm = bmesh.new()
    P.box(bm, x0, x1, y0, y1, z0, z1, mat=0)
    bmesh.ops.scale(bm, vec=(A.N, A.N, A.N), verts=bm.verts[:])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    me.materials.append(M["plaster"])
    ob = bpy.data.objects.new(name, me)
    c_sheet.objects.link(ob)
    return ob


# sheet: the four meshes in a row (deck lying on the floor)
put("scale_base", -250, 0)
put("scale_deck", 30, 0, 2.5)
put("sash_frame", 330, 0)
put("sash_gate", 600, 0)
# the scale, deck at rest (top 12) and sunk 9 (top 3)
SX1, SX2 = 1200.0, 1700.0
put("scale_base", SX1, 0)
put("scale_deck", SX1, 0, 12.0)
put("scale_base", SX2, 0)
put("scale_deck", SX2, 0, 3.0)
# the gate on a plain wall with a 135 x 307.5 opening: closed, and the leaf raised 64
GX1, GX2, LIFT = 2800.0, 3300.0, 64.0
for gx in (GX1, GX2):
    slab("Wall_L_%d" % gx, gx - 330.0, gx - 67.5, 0.0, 30.0, 0.0, 450.0)
    slab("Wall_R_%d" % gx, gx + 67.5, gx + 330.0, 0.0, 30.0, 0.0, 450.0)
    slab("Wall_Lintel_%d" % gx, gx - 67.5, gx + 67.5, 0.0, 30.0, 307.5, 450.0)
    put("sash_frame", gx, 0)
put("sash_gate", GX1, 0, 0.0)
put("sash_gate", GX2, 0, LIFT)


# ---- milestone 2: the service dressing (svc_*)
# sheet: the seven new meshes side by side (the floor paint lying on the floor)
VX = 4000.0
put("indicator_stack", VX, 0, 0.0)
put("control_housing", VX + 60, 0, 0.0)
put("sign_trolley", VX + 120, 0, 40.0)
put("floormark_trolley", VX + 200, -60, 0.0)
put("floormark_corner", VX + 280, -60, 0.0)
put("ram_barrel", VX + 420, -20, 0.0)
put("ram_rod", VX + 600, -20, 0.0)
# the wall: a 30 thick wall, the door (135 x 307.5), the frame + leaf on the corridor face (y = 0, projecting -Y), and on the
# hall face (y = 30, the hall is +Y; hall pieces are turned 180 about Z so that they project toward +Y)
WX1, WX2 = 5000.0, 5600.0
for wx, lift in ((WX1, 0.0), (WX2, LIFT)):
    slab("W_L_%d" % wx, wx - 330.0, wx - 67.5, 0.0, 30.0, 0.0, 450.0)
    slab("W_R_%d" % wx, wx + 67.5, wx + 330.0, 0.0, 30.0, 0.0, 450.0)
    slab("W_Lintel_%d" % wx, wx - 67.5, wx + 67.5, 0.0, 30.0, 307.5, 450.0)
    slab("W_Col_%d" % wx, wx + 90.0, wx + 135.0, 30.0, 37.5, 0.0, 450.0)      # the column: x[90, 135], projects 7.5
    put("sash_frame", wx, 0)
    put("sash_gate", wx, 0, lift)
    put("ram_barrel", wx, 0)
    put("ram_rod", wx, 0, lift)
    put("indicator_stack", wx + 112.5, 37.5, 140.0, 180.0)
    put("sign_trolley", wx + 112.5, 37.5, 221.0, 180.0)
    put("control_housing", wx + 78.5, 30.0, 300.0, 180.0)
# the floor: the scale, four corner marks 8 outside its footprint corners, the trolley mark in front
SF = 6600.0
put("scale_base", SF, 0)
put("scale_deck", SF, 0, 12.0)
FX, FY = 108.0 + 8.0, 94.0 + 8.0
for sx, sy, yaw in ((1, 1, 180.0), (-1, 1, -90.0), (-1, -1, 0.0), (1, -1, 90.0)):
    put("floormark_corner", SF + sx * FX, sy * FY, 0.0, yaw)
put("floormark_trolley", SF, -190.0, 0.0)
# a plain wall carrying the three wall pieces, for close-ups
DX = 7600.0
slab("Detail_Wall", DX - 250.0, DX + 250.0, 0.0, 30.0, 0.0, 260.0)
put("indicator_stack", DX - 130.0, 0.0, 40.0)
put("sign_trolley", DX - 130.0, 0.0, 135.0)
put("control_housing", DX + 20.0, 0.0, 60.0)
put("sign_trolley", DX + 130.0, 0.0, 90.0)
put("floormark_trolley", DX + 130.0, -160.0, 0.0)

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
    "mech_sheet": ((130, -1250, 520), (130, 0, 110), 30, (2000, 900), "sheet"),
    "mech_scale": ((1450, -1000, 520), (1450, 0, 0), 32, (1500, 800), "detail"),
    "mech_scale_rest": ((1480, -330, 190), (1200, 0, 6), 30, (1400, 900), "detail"),
    "mech_scale_sunk": ((1980, -330, 150), (1700, 0, 4), 30, (1400, 900), "detail"),
    "mech_scale_low": ((1450, -350, 40), (1450, 0, 8), 28, (1500, 700), "detail"),
    "mech_gate_front": ((3050, -520, 45), (3050, 0, 150), 24, (1600, 1000), "detail"),
    "mech_gate_3q": ((3600, -560, 240), (3050, 0, 150), 26, (1600, 1000), "detail"),
    "mech_gate_closed_close": ((2740, -230, 120), (2800, 0, 120), 30, (1400, 1000), "detail"),
    "mech_gate_raised_close": ((3240, -230, 90), (3300, 0, 120), 30, (1400, 1000), "detail"),
    "mech_gate_raised_cat": ((3470, -300, 70), (3300, 0, 70), 30, (1400, 1000), "detail"),
    "svc_sheet": ((VX + 330, -520, 170), (VX + 330, 0, 65), 30, (2000, 800), "sheet"),
    "svc_wall": ((WX1 + 40, 380, 45), (WX1 + 30, 30, 165), 28, (1600, 1000), "detail"),
    "svc_wall_3q": ((WX1 + 330, 330, 190), (WX1 + 30, 30, 160), 28, (1600, 1000), "detail"),
    "svc_wall_raised": ((WX2 + 40, 380, 45), (WX2 + 30, 30, 165), 28, (1600, 1000), "detail"),
    "svc_wall_raised_3q": ((WX2 + 330, 330, 190), (WX2 + 30, 30, 160), 28, (1600, 1000), "detail"),
    "svc_ram": ((WX1 - 170, 190, 190), (WX1 - 70, 30, 150), 32, (1500, 1000), "detail"),
    "svc_floor": ((SF, -430, 340), (SF, -30, 0), 28, (1600, 1000), "detail"),
    "svc_detail_stack": ((DX - 90, -85, 90), (DX - 130, 0, 66), 36, (1200, 1200), "detail"),
    "svc_detail_control": ((DX + 70, -95, 120), (DX + 20, 0, 85), 36, (1200, 1200), "detail"),
    "svc_detail_sign": ((DX + 60, -85, 118), (DX + 130, 0, 90), 36, (1200, 1000), "detail"),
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
BUDGET = {"scale_base": 900, "scale_deck": 700, "sash_frame": 3000, "sash_gate": 2600,
          "indicator_stack": 1100, "control_housing": 600, "sign_trolley": 900, "floormark_trolley": 600,
          "floormark_corner": 40, "ram_barrel": 700, "ram_rod": 500}
EXPECT_OLD = {"scale_base": 432, "scale_deck": 328, "sash_frame": 1736, "sash_gate": 1036}
assert all(tris[k] == v for k, v in EXPECT_OLD.items()), "the four original meshes changed: %s" % {k: tris[k] for k in EXPECT_OLD}
for k, ob in kit.items():
    lo, hi = bbox_cm(ob)
    print("BBOX %-10s x %8.2f..%8.2f  y %8.2f..%8.2f  z %8.2f..%8.2f" % (k, lo[0], hi[0], lo[1], hi[1], lo[2], hi[2]))
manifest = {
    "units": "Unreal cm, native. Scale: deck rests at top z = 12 and sinks up to 9. Gate: leaf 160 high, lifts up to 135 behind the fixed upper grille.",
    "axes": "Blender: X right, front at -Y, Z up. Unreal import flips Y, so a piece's front is +Y in mesh space.",
    "sockets": {k: (list(v) if isinstance(v, (tuple, list)) else v) for k, v in V.SOCKETS.items()},
    "origins": {"scale_base": "centre of the 216 (x) x 188 (y) footprint on the floor (z = 0); front (junction box) at Blender -Y",
                "scale_deck": "centre of its TOP face (top z = 0, underside -2.5); rests with its origin at z = 12 above the base origin",
                "sash_frame": "on the wall face plane (y = 0), centre of the door opening in x, on the floor; everything projects to Blender -Y",
                "sash_gate": "same x / y as the frame; z = 0 is the bottom edge of the leaf (rubber strip); lifts along +Z",
                "indicator_stack": "on the mounting face (y = 0), centred in x, z = 0 at the bottom of the housing; projects to Blender -Y (turn 180 about Z for a hall-side wall)",
                "control_housing": "on the wall face (y = 0), centred in x, z = 0 at the bottom of the box; the gland collar (pipe radius 4.5) is on the underside at y = -16",
                "sign_trolley": "on the wall face (y = 0) at the centre of the 30 x 30 plate; projects to Blender -Y",
                "floormark_trolley": "centre of the pictogram on the floor (z = 0); icon top toward Blender +Y; paint z 0.15 .. 0.35",
                "floormark_corner": "the OUTER corner of the L at the origin; arms along +X and +Y; paint z 0.15 .. 0.35",
                "ram_barrel": "same as sash_frame (corridor wall face y = 0, centre of the opening, floor); the barrel stands on the HALL side at x = -78.5, y = 39",
                "ram_rod": "same as sash_gate; rod, clevis and lift arm; lifted with the leaf by the same amount"},
    "assets": {ob.name: {"key": k, "tris": tris[k], "materials": [m.name for m in ob.data.materials],
                         "collision_boxes": [list(bx) for bx in COLLISION.get(k, [])],
                         "collision_hulls": [[list(p) for p in h] for h in HULLS.get(k, [])]} for k, ob in kit.items()},
}
MANIFEST_DIR = os.path.join(HERE, "manifest")
os.makedirs(MANIFEST_DIR, exist_ok=True)
with open(os.path.join(MANIFEST_DIR, "mechanism_manifest.json"), "w", encoding="utf-8", newline="\n") as fh:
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
    """Convex: every vertex on or behind every face plane."""
    me = ob.data
    ok = len(me.vertices) >= 4
    for p in me.polygons:
        n, c = p.normal, me.vertices[p.vertices[0]].co
        if any((v.co - c).dot(n) > 1e-5 for v in me.vertices):      # 0.001 cm: float32 noise on a 2 m hull
            ok = False
    return ok


bad = [h.name for hs in ucx.values() for h in hs if h.name.startswith("UCX_") and not check_hull(h)]
print("HULLS", sum(1 for hs in ucx.values() for h in hs if h.name.startswith("UCX_")), "| not convex:", bad or "none")
assert not bad, "bad hulls: %s" % bad

# ------------------------------------------------------------------ editable source
blend_dir = os.path.join(HERE, "blend")
os.makedirs(blend_dir, exist_ok=True)
scn.camera = cams["mech_sheet"][0]
blend_path = os.path.join(blend_dir, "mechanism.blend")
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
    S.bring_cat(scn, CAT, (SX2 * CM, -20.0 * CM, 3.0 * CM), 0.0)                       # on the sunk deck
    S.bring_cat(scn, CAT, (GX2 * CM, -45.0 * CM, 0.0), 180.0)                          # about to pass under the raised leaf
    S.bring_cat(scn, CAT, ((WX2 - 20.0) * CM, 70.0 * CM, 0.0), 0.0)                    # in the hall, walking under the raised leaf

for name, (camera, res, grp) in cams.items():
    if grp not in VIEWS:
        continue
    S.render(scn, camera, os.path.join(PREV, name + ".png"), res)
print("DONE")
