"""Headless build of the pound's utility kit (batch 2): pieces, the review bay with them in it, previews,
.blend, FBX.

    blender --background --factory-startup --python-exit-code 1 --python Tools/Pound/build_utility.py -- \
        --out Saved/BlenderExchange/Pound [--views sheet,bay,detail] [--samples 128] [--cat <cat.fbx>] [--export]

Writes  <out>/previews/util_*.png and <out>/fbx/*.fbx (with --export) - regenerable, git-ignored - and two
TRACKED files: Tools/Pound/manifest/utility_manifest.json (read by the Unreal importer and pound_roomkit.py)
and the editable source Tools/Pound/blend/Pound_Utility.blend. --cat is optional: it only adds the cat to
the renders.

The review bay is the Pound_RoomKit corner rebuilt from kit pieces - architecture, kennels and this batch -
so the Blender render and the Unreal map can be set side by side. Positions are native cm; Blender's Y is
Unreal's Y negated (the hall lies at -Y from the north wall).
"""
import json
import math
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


os.environ["POUND_WORLD_SCALE"] = arg("--scale", "1.5")      # the kennels in the bay follow the kit's scale

import bpy                                   # noqa: E402

from pound_kit import arch as A              # noqa: E402
from pound_kit import kennel as K            # noqa: E402
from pound_kit import prims as P             # noqa: E402
from pound_kit import studio as S            # noqa: E402
from pound_kit import utility as U           # noqa: E402

OUT = os.path.abspath(arg("--out", os.path.join(HERE, "..", "..", "Saved", "BlenderExchange", "Pound")))
VIEWS = set(arg("--views", "sheet,bay,detail").split(","))
SAMPLES = int(arg("--samples", "128"))
CAT = arg("--cat")
PREV = os.path.join(OUT, "previews")
os.makedirs(PREV, exist_ok=True)
CM, G, T = P.CM, A.G, A.TIER

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.context.preferences.filepaths.save_version = 0
scn = bpy.context.scene
scn.unit_settings.system = 'METRIC'


def collection(name):
    c = bpy.data.collections.new(name)
    scn.collection.children.link(c)
    return c


c_assets, c_ucx = collection("Kit_Utility_Assets"), collection("Kit_Utility_Collision")
c_arch, c_kennel = collection("Kit_Arch_Assets"), collection("Kit_Kennel_Assets")
c_bay, c_sheet, c_studio = collection("Review_Bay"), collection("Review_Sheet"), collection("Studio")
M = S.palette()
util = U.build_all(c_assets, M)
ucx = U.build_collision(c_ucx, util)
c_ucx.hide_render = True
arch = A.build_all(c_arch, M)                # for the review bay only; each has its own build and FBX
kennel = K.build_all(c_kennel, M)

# ------------------------------------------------------------------ the bay: Pound_RoomKit's corner (pound_kit/bay.py)
from pound_kit import bay as B               # noqa: E402

_bay = B.build(c_bay, arch, kennel, util, c_studio)
RAMP, pl = _bay["ramp"], _bay["plant_lamp"]
LEG_X, DZ = B.LEG_X, B.DZ
print("RAMP %.1f degrees below the horizontal" % RAMP)


def ground(coll, name, x0, x1, y0, y1, z, mat):
    me = bpy.data.meshes.new(name)
    me.from_pydata([(x0 * CM, y0 * CM, z * CM), (x1 * CM, y0 * CM, z * CM), (x1 * CM, y1 * CM, z * CM), (x0 * CM, y1 * CM, z * CM)], [], [(0, 1, 2, 3)])
    me.materials.append(mat)
    ob = bpy.data.objects.new(name, me)
    coll.objects.link(ob)
    return ob


ground(c_studio, "Ground", -6000, 8000, -8000, 6000, -A.FLOOR_T - 0.2, M["floor"])

# ------------------------------------------------------------------ the kit sheet
SY = -3200.0
SHEET_MAT = S._mat("Studio_Sheet", (0.20, 0.21, 0.23), 0.90)
ground(c_sheet, "Sheet_Ground", -400, 2400, SY - 900, SY + 500, 0.0, SHEET_MAT)
back = bpy.data.meshes.new("Sheet_Back")
back.from_pydata([(-400 * CM, (SY + 500) * CM, 0), (2400 * CM, (SY + 500) * CM, 0), (2400 * CM, (SY + 500) * CM, 7.0), (-400 * CM, (SY + 500) * CM, 7.0)], [], [(0, 1, 2, 3)])
back.materials.append(SHEET_MAT)
c_sheet.objects.link(bpy.data.objects.new("Sheet_Back", back))


def sput(key, loc, rot=(0.0, 0.0, 0.0), scale=(1.0, 1.0, 1.0)):
    return U.inst(c_sheet, util[key], loc, rot, scale)


LIE = U.COLLAR_R + 4.0
sput("duct", (20.0, SY, LIE))
sput("duct_half", (250.0, SY, LIE))
sput("duct_elbow", (370.0, SY - 70.0, LIE))
sput("duct_collar", (640.0, SY, U.FLANGE_R), (0.0, 0.0, -125.0))
sput("duct_clamp", (790.0, SY, U.CLAMP_R + 7.0), (0.0, 0.0, 55.0))
sput("rod", (900.0, SY, 160.0), scale=(1.0, 1.0, 1.55))
sput("rod_plate", (900.0, SY, 161.4))
sput("bracket", (980.0, SY, 123.0), (0.0, 0.0, 90.0))
sput("pipe_clip", (1200.0, SY - 60.0, 8.5), (-90.0, 0.0, 0.0))
sput("wall_hatch", (1400.0, SY, 0.0))
sput("hatch_grille", (1400.0 + U.HINGE[0], SY + U.HINGE[1], U.HINGE[2]), (62.0, 0.0, 0.0))
sput("hatch_grille_closed", (1620.0, SY, U.HINGE_R))
sput("grille_wall", (1760.0, SY, 16.0))
sput("pipe", (1960.0, SY, U.HUB_R))
sput("pipe_half", (1900.0, SY - 50.0, U.HUB_R))
sput("pipe_elbow", (2110.0, SY, U.PIPE_LEG))
sput("pipe_flange", (2110.0, SY - 50.0, 0.0), (0.0, -90.0, 0.0))

# ------------------------------------------------------------------ light and cameras
world = S.sky(scn, rgb=(0.66, 0.72, 0.86), strength=1.0)
sun_bay = S.sun(c_studio, "Sun_Bay", elev_deg=31.0, azim_deg=150.0, energy=7.0, rgb=(1.0, 0.80, 0.58), angle_deg=1.0)
sun_sheet = S.sun(c_studio, "Sun_Sheet", elev_deg=50.0, azim_deg=-66.0, energy=2.6, rgb=(1.0, 0.86, 0.70), angle_deg=9.0)
S.setup_cycles(scn, SAMPLES)
try:
    scn.view_settings.view_transform = 'AgX'
    scn.view_settings.look = 'AgX - Medium High Contrast'
except Exception as ex:                        # noqa: BLE001
    print("view transform:", str(ex)[:80])


def cam(name, loc, tgt, lens):
    k = 1.0 / P.KS                             # S.camera works in authoring units; these positions are native cm
    return S.camera(c_studio, "Cam_" + name, tuple(v * k for v in loc), tuple(v * k for v in tgt), lens)


CAMS = {
    "util_sheet": ((1010, SY - 1700, 270), (1010, SY, 75), 25, (2400, 640), "sheet"),
    "util_bay_hero": ((800, -860, 300), (330, -213, 412), 15.1, (1830, 837), "bay"),      # the Unreal capture's pose
    "util_bay_cat_eye": ((770, -870, 88), (250, -140, 250), 22, (1672, 941), "bay"),      # batch 1's hero
    "util_route": ((70, -500, 500), (520, -110, 440), 22, (1600, 1000), "bay"),
    "util_detail_hatch": ((330, -200, 545), (565, -20, 478), 34, (1400, 1000), "detail"),
    "util_detail_clamp": ((235, -500, 535), (337, -337, 452), 40, (1300, 1000), "detail"),
    "util_detail_bracket": ((560, -360, 540), (770, -60, 650), 35, (1300, 1000), "detail"),
    "util_detail_pipes": ((610, -300, 190), (720, -20, 300), 26, (1300, 1000), "detail"),
}
cams = {n: (cam(n, loc, tgt, lens), res, grp) for n, (loc, tgt, lens, res, grp) in CAMS.items()}

# ------------------------------------------------------------------ numbers
tris = {k: P.tri_count(ob) for k, ob in util.items()}
manifest = {
    "units": "Unreal cm, native: these pieces hang on the grid and do not follow the kit's world scale",
    "axes": "Blender: X right, front at -Y, Z up. Unreal import flips Y, so a piece's front is +Y in mesh space.",
    "duct": {"radius": U.DUCT_R, "elbow_radius": U.ELBOW_R, "walk_half": U.WALK_HALF},
    "hatch": {"opening": [U.HATCH_W, U.HATCH_H], "sill": U.HATCH_SILL, "hinge_blender": list(U.HINGE),
              "leaf": [U.LEAF_W, U.LEAF_H], "leaf_front": U.LEAF_YF, "leaf_back": U.LEAF_YB},
    "hanger": {"rod_length": U.ROD_LEN, "clamp_top": U.CLAMP_TOP, "plate_drop": 1.4},
    "bracket": {"arm": U.BRACKET_ARM},
    "pipe": {"radius": U.PIPE_R, "elbow_leg": U.PIPE_LEG, "off_wall": U.PIPE_OFF},
    "origins": {"duct / duct_half / pipe / pipe_half": "centre, axis X; the sleeve or coupling is at +X",
                "duct_elbow": "centre of curvature; centreline from (R, 0) heading +Y to (0, R) heading -X (Blender)",
                "duct_collar / pipe_flange": "on the wall face; the duct or pipe leaves along +X",
                "duct_clamp": "the duct's centre, axis X", "rod": "its top; hangs 100 down, stretched in Z",
                "rod_plate": "on the ceiling plane", "bracket": "on the wall face at the arm's top; the arm runs to the front",
                "pipe_clip": "on the wall face; holds a pipe along X", "wall_hatch": "as a wall tier; the hinge is on its front",
                "hatch_grille": "its hinge axis (X); closed it stands up, dropped it is rolled past 90 degrees",
                "grille_wall": "its centre on the wall face", "pipe_elbow": "the corner; legs down (-Z) and along +X"},
    "assets": {ob.name: {"key": k, "tris": tris[k], "materials": [m.name for m in ob.data.materials],
                         "collision_boxes": [list(bx) for bx in U.COLLISION.get(k, [])]} for k, ob in util.items()},
}
MANIFEST_DIR = os.path.join(HERE, "manifest")
os.makedirs(MANIFEST_DIR, exist_ok=True)
with open(os.path.join(MANIFEST_DIR, "utility_manifest.json"), "w", encoding="utf-8", newline="\n") as fh:
    json.dump(manifest, fh, indent=2)
    fh.write("\n")
print("TRIS", tris, "| kit total", sum(tris.values()))
flat = {k: P.degenerate_count(ob) for k, ob in util.items()}
print("DEGENERATE", {k: v for k, v in flat.items() if v} or "none")
assert not any(flat.values()), "zero-area triangles: Unreal would drop them and the counts would not match"
unused = {k: [m.name for i, m in enumerate(ob.data.materials) if not any(p.material_index == i for p in ob.data.polygons)] for k, ob in util.items()}
assert not any(unused.values()), "material slots with no faces: %s" % {k: v for k, v in unused.items() if v}
print("BAY: %d objects, %d triangles" % (len(c_bay.objects), sum(P.tri_count(o) for o in c_bay.objects if o.type == 'MESH')))

# ------------------------------------------------------------------ editable source
blend_dir = os.path.join(HERE, "blend")
os.makedirs(blend_dir, exist_ok=True)
scn.camera = cams["util_bay_hero"][0]
blend_path = os.path.join(blend_dir, "Pound_Utility.blend")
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
    for akey, ob in util.items():
        bpy.ops.object.select_all(action='DESELECT')
        ob.select_set(True)
        for hull in ucx.get(akey, []):
            hull.select_set(True)
        bpy.context.view_layer.objects.active = ob
        bpy.ops.export_scene.fbx(filepath=os.path.join(fbx_dir, ob.name + ".fbx"), use_selection=True,
                                 object_types={'MESH'}, use_mesh_modifiers=True, mesh_smooth_type='FACE',
                                 use_triangles=True, add_leaf_bones=False, bake_anim=False,
                                 apply_scale_options='FBX_SCALE_UNITS')
        print("FBX", ob.name, "+ %d collision box(es)" % len(ucx.get(akey, [])))

# ------------------------------------------------------------------ previews
c_assets.hide_render = True                    # the originals sit at the origin for export only
c_arch.hide_render = True
c_kennel.hide_render = True
if CAT and os.path.exists(CAT) and VIEWS - {"none"}:
    S.bring_cat(scn, CAT, (560 * CM, -560 * CM, 0.0), 150.0)
    S.bring_cat(scn, CAT, (LEG_X * CM, -150 * CM, (DZ + U.DUCT_R) * CM), 90.0)
    S.bring_cat(scn, CAT, (1130 * CM, (SY - 360) * CM, 0.0), 180.0)

for name, (camera, res, grp) in cams.items():
    if grp not in VIEWS:
        continue
    sheet = grp == "sheet"
    sun_bay.hide_render, sun_sheet.hide_render = sheet, not sheet
    pl.hide_render = sheet
    for nd in world.node_tree.nodes:               # the bay is lit by its sun; the sheet by an even sky
        if nd.type == "BACKGROUND":
            nd.inputs[1].default_value = 1.0 if sheet else 0.45
    S.render(scn, camera, os.path.join(PREV, name + ".png"), res)
print("DONE")
