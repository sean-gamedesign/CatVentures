"""Headless build of the pound's fit-out kit (batch 4): racks, table, wall coping, door leaf (pound_kit/fitout.py)
and the pieces that join things - duct tee, crawl opening and its cover (pound_kit/links.py).

    blender --background --factory-startup --python-exit-code 1 --python Tools/Pound/build_fitout.py -- \
        --out Saved/BlenderExchange/Pound [--views sheet,detail] [--samples 96] [--cat <cat.fbx>] [--export]

Writes  <out>/previews/fitout_*.png and <out>/fbx/*.fbx (with --export) - regenerable, git-ignored - and two
TRACKED files: Tools/Pound/manifest/fitout_manifest.json (read by the Unreal importer and pound_catholding.py)
and the editable source Tools/Pound/blend/Pound_Fitout.blend. There is no review bay here: the pieces are shown
on a sheet beside the architecture and ducts they belong to, and judged in the level itself (Pound_CatHolding).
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


os.environ["POUND_WORLD_SCALE"] = arg("--scale", "1.5")

import bpy                                   # noqa: E402

from pound_kit import arch as A              # noqa: E402
from pound_kit import fitout as F            # noqa: E402
from pound_kit import links as L             # noqa: E402
from pound_kit import prims as P             # noqa: E402
from pound_kit import studio as S            # noqa: E402
from pound_kit import utility as U           # noqa: E402

OUT = os.path.abspath(arg("--out", os.path.join(HERE, "..", "..", "Saved", "BlenderExchange", "Pound")))
VIEWS = set(arg("--views", "sheet,detail").split(","))
SAMPLES = int(arg("--samples", "96"))
CAT = arg("--cat")
PREV = os.path.join(OUT, "previews")
os.makedirs(PREV, exist_ok=True)
CM, G = P.CM, A.G

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.context.preferences.filepaths.save_version = 0
scn = bpy.context.scene
scn.unit_settings.system = 'METRIC'


def collection(name):
    c = bpy.data.collections.new(name)
    scn.collection.children.link(c)
    return c


c_assets, c_ucx = collection("Kit_Fitout_Assets"), collection("Kit_Fitout_Collision")
c_arch, c_util = collection("Kit_Arch_Assets"), collection("Kit_Utility_Assets")
c_sheet, c_studio = collection("Review_Sheet"), collection("Studio")
M = S.palette()
kit = dict(F.build_all(c_assets, M))
kit.update(L.build_all(c_assets, M))
ucx = dict(F.build_collision(c_ucx, kit))
ucx.update(L.build_collision(c_ucx, kit))
c_ucx.hide_render = True
arch = A.build_all(c_arch, M)                 # for the sheet only; each has its own build and FBX
util = U.build_all(c_util, M)
MATS = dict(F.MATS)
MATS.update(L.MATS)
COLLISION = dict(F.COLLISION)
COLLISION.update(L.COLLISION)


def ground(coll, name, x0, x1, y0, y1, z, mat):
    me = bpy.data.meshes.new(name)
    me.from_pydata([(x0 * CM, y0 * CM, z * CM), (x1 * CM, y0 * CM, z * CM), (x1 * CM, y1 * CM, z * CM), (x0 * CM, y1 * CM, z * CM)], [], [(0, 1, 2, 3)])
    me.materials.append(mat)
    ob = bpy.data.objects.new(name, me)
    coll.objects.link(ob)
    return ob


# ------------------------------------------------------------------ the sheet: each piece beside what it belongs to
SHEET_MAT = S._mat("Studio_Sheet", (0.20, 0.21, 0.23), 0.90)
ground(c_sheet, "Sheet_Ground", -400, 2700, -1200, 500, 0.0, SHEET_MAT)
back = bpy.data.meshes.new("Sheet_Back")
back.from_pydata([(-400 * CM, 500 * CM, 0), (2700 * CM, 500 * CM, 0), (2700 * CM, 500 * CM, 7.0), (-400 * CM, 500 * CM, 7.0)], [], [(0, 1, 2, 3)])
back.materials.append(SHEET_MAT)
c_sheet.objects.link(bpy.data.objects.new("Sheet_Back", back))


def sput(ob, loc, rot=(0.0, 0.0, 0.0)):
    return U.inst(c_sheet, ob, loc, rot)


sput(kit["rack"], (0.0, 0.0, 0.0), (0.0, 0.0, 8.0))
sput(kit["rack_narrow"], (190.0, -10.0, 0.0), (0.0, 0.0, -14.0))
sput(kit["table"], (400.0, -20.0, 0.0), (0.0, 0.0, 6.0))
sput(arch["wall_low"], (660.0, 60.0, 0.0))
sput(kit["wall_cap"], (660.0, 60.0, A.TIER))
sput(arch["column"], (660.0 + G / 2, 60.0, 0.0))
sput(arch["wall_door"], (930.0, 60.0, 0.0))
sput(kit["door_leaf_closed"], (930.0 - 66.5, 60.0 - 12.0, 0.0))
sput(arch["wall_door"], (1170.0, 60.0, 0.0))
sput(kit["door_leaf"], (1170.0 - 66.5, 60.0 - 12.0, 0.0), (0.0, 0.0, -68.0))
sput(kit["wall_crawl"], (1410.0, 60.0, 0.0))
sput(kit["wall_crawl"], (1650.0, 60.0, 0.0))
sput(kit["crawl_flap"], (1650.0, 60.0 - A.HT, 0.0))
TZ = U.COLLAR_R + 4.0                         # the tee lies on the ground with the three ducts it joins
tee = (2140.0, -150.0, TZ)
sput(kit["duct_tee"], tee)
sput(util["duct"], (tee[0] - G, tee[1], TZ), (0.0, 0.0, 180.0))
sput(util["duct"], (tee[0] + G, tee[1], TZ))
sput(util["duct"], (tee[0], tee[1] - G, TZ), (0.0, 0.0, 90.0))

# ------------------------------------------------------------------ light and cameras
world = S.sky(scn, rgb=(0.66, 0.72, 0.86), strength=1.0)
S.sun(c_studio, "Sun_Sheet", elev_deg=48.0, azim_deg=-62.0, energy=2.8, rgb=(1.0, 0.86, 0.70), angle_deg=8.0)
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
    "fitout_sheet": ((1150, -1750, 330), (1150, 0, 130), 24, (2400, 760), "sheet"),
    "fitout_sheet_left": ((330, -640, 150), (330, 40, 130), 26, (1700, 1000), "sheet"),
    "fitout_detail_rack": ((150, -330, 60), (30, 0, 150), 28, (1300, 1000), "detail"),
    "fitout_detail_doors": ((1050, -520, 120), (1050, 60, 160), 28, (1500, 1000), "detail"),
    "fitout_detail_crawl": ((1530, -330, 40), (1530, 60, 45), 35, (1400, 900), "detail"),
    "fitout_detail_tee": ((2330, -560, 300), (2140, -190, 40), 30, (1400, 1000), "detail"),
}
cams = {n: (cam(n, loc, tgt, lens), res, grp) for n, (loc, tgt, lens, res, grp) in CAMS.items()}

# ------------------------------------------------------------------ numbers
tris = {k: P.tri_count(ob) for k, ob in kit.items()}
sockets = dict(F.SOCKETS)
sockets.update(L.SOCKETS)
manifest = {
    "units": "Unreal cm, native: furniture is real-world size x 1.5; the tee, the crawl panel and its cover hang on the grid",
    "axes": "Blender: X right, front at -Y, Z up. Unreal import flips Y, so a piece's front is +Y in mesh space.",
    "sockets": {k: (list(v) if isinstance(v, (tuple, list)) else v) for k, v in sockets.items()},
    "origins": {"rack / rack_narrow / table": "centre of the footprint, at the floor; the rack's braced back is -Y in Unreal mesh space",
                "wall_cap": "the grid line at the top of the low wall (its underside)",
                "door_leaf / door_leaf_closed": "its hinge axis at the floor; closed it runs to +X; it opens towards its front",
                "duct_tee": "where the axes cross; run along X (a sleeve at both ends), branch to the front, ending plain",
                "wall_crawl": "as a wall panel: centre of the grid line at the floor",
                "crawl_flap": "on the wall's plaster face at the floor, centred on the opening"},
    "assets": {ob.name: {"key": k, "tris": tris[k], "materials": [m.name for m in ob.data.materials],
                         "collision_boxes": [list(bx) for bx in COLLISION.get(k, [])]} for k, ob in kit.items()},
}
MANIFEST_DIR = os.path.join(HERE, "manifest")
os.makedirs(MANIFEST_DIR, exist_ok=True)
with open(os.path.join(MANIFEST_DIR, "fitout_manifest.json"), "w", encoding="utf-8", newline="\n") as fh:
    json.dump(manifest, fh, indent=2)
    fh.write("\n")
print("TRIS", tris, "| kit total", sum(tris.values()))
flat = {k: P.degenerate_count(ob) for k, ob in kit.items()}
print("DEGENERATE", {k: v for k, v in flat.items() if v} or "none")
assert not any(flat.values()), "zero-area triangles: Unreal would drop them and the counts would not match"
unused = {k: [m.name for i, m in enumerate(ob.data.materials) if not any(p.material_index == i for p in ob.data.polygons)] for k, ob in kit.items()}
assert not any(unused.values()), "material slots with no faces: %s" % {k: v for k, v in unused.items() if v}

# ------------------------------------------------------------------ editable source
blend_dir = os.path.join(HERE, "blend")
os.makedirs(blend_dir, exist_ok=True)
scn.camera = cams["fitout_sheet"][0]
blend_path = os.path.join(blend_dir, "Pound_Fitout.blend")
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
        print("FBX", ob.name, "+ %d collision box(es)" % len(ucx.get(akey, [])))

# ------------------------------------------------------------------ previews
c_assets.hide_render = True                    # the originals sit at the origin for export only
c_arch.hide_render = True
c_util.hide_render = True
if CAT and os.path.exists(CAT) and VIEWS - {"none"}:
    S.bring_cat(scn, CAT, (520 * CM, -150 * CM, 0.0), 150.0)
    S.bring_cat(scn, CAT, (1470 * CM, -70 * CM, 0.0), 80.0)
    S.bring_cat(scn, CAT, (2140 * CM, -150 * CM, (TZ + U.DUCT_R) * CM), 0.0)

for name, (camera, res, grp) in cams.items():
    if grp not in VIEWS:
        continue
    S.render(scn, camera, os.path.join(PREV, name + ".png"), res)
print("DONE")
