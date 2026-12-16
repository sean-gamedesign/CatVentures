"""Headless build of the pound's furniture and props (batch 3): pieces, the furnished review bay, previews,
.blend, FBX.

    blender --background --factory-startup --python-exit-code 1 --python Tools/Pound/build_furniture.py -- \
        --out Saved/BlenderExchange/Pound [--views sheet,bay,detail] [--samples 128] [--cat <cat.fbx>] [--export]

Writes  <out>/previews/furn_*.png and <out>/fbx/*.fbx (with --export) - regenerable, git-ignored - and two
TRACKED files: Tools/Pound/manifest/furniture_manifest.json (read by the Unreal importer and pound_roomkit.py)
and the editable source Tools/Pound/blend/Pound_Furniture.blend. --cat is optional: it only adds the cat.

Two kit modules feed this build: pound_kit/furniture.py (trolley, carrier, basket, washer, sink) and
pound_kit/props.py (towels, boxes, tub, bowls, bottles, bucket, sign, shelves). What stands where is ONE
list, Tools/Pound/roomkit_furnish.py, shared with the Unreal map generator.
"""
import json
import os
import sys
import time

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

import roomkit_furnish                       # noqa: E402
from pound_kit import arch as A              # noqa: E402
from pound_kit import bay as B               # noqa: E402
from pound_kit import furniture as F         # noqa: E402
from pound_kit import kennel as K            # noqa: E402
from pound_kit import prims as P             # noqa: E402
from pound_kit import props as PR            # noqa: E402
from pound_kit import studio as S            # noqa: E402
from pound_kit import utility as U           # noqa: E402

OUT = os.path.abspath(arg("--out", os.path.join(HERE, "..", "..", "Saved", "BlenderExchange", "Pound")))
VIEWS = set(arg("--views", "sheet,bay,detail").split(","))
SAMPLES = int(arg("--samples", "128"))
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


c_assets, c_ucx = collection("Kit_Furniture_Assets"), collection("Kit_Furniture_Collision")
c_other = collection("Kit_Other_Assets")
c_bay, c_sheet, c_studio = collection("Review_Bay"), collection("Review_Sheet"), collection("Studio")
M = S.palette()
furn = F.build_all(c_assets, M)
furn.update(PR.build_all(c_assets, M))
COLLISION = dict(F.COLLISION)
COLLISION.update(PR.COLLISION)
ucx = F.build_collision(c_ucx, furn)
ucx.update(PR.build_collision(c_ucx, furn))
c_ucx.hide_render = True
arch, kennel, util = A.build_all(c_other, M), K.build_all(c_other, M), U.build_all(c_other, M)

SOCKETS = {                                   # in Unreal's mesh frame: +y is an object's front
    "trolley_trays": [t[0] for t in F.TR_TRAYS],
    "carrier_hinge": [F.CA_HINGE[0], -F.CA_HINGE[1]],
    "washer_hinge": [F.WA_HINGE[0], -F.WA_HINGE[1], F.WA_HINGE[2]],
    "washer_top": F.WA_H, "washer_depth": F.WA_D, "washer_port_z": F.WA_PORT_Z,
    "sink_rim": F.SK_RIM, "sink_floor": F.SK_FLOOR, "basket_floor": 2.5,
    "towel_h": PR.TOWEL[2], "box_h": PR.BOX_A[2], "tub_h": PR.TUB_H, "shelf_t": PR.SHELF_T,
}
LAYOUT = roomkit_furnish.layout(SOCKETS)

# ------------------------------------------------------------------ the furnished bay
bay = B.build(c_bay, arch, kennel, util, c_studio)
missing = B.furnish(c_bay, LAYOUT, {"f": furn, "k": kennel})
assert not missing, "the furnishing list names pieces no kit builds: %s" % missing
print("FURNISHED: %d pieces placed" % len(LAYOUT))


def ground(coll, name, x0, x1, y0, y1, z, mat):
    me = bpy.data.meshes.new(name)
    me.from_pydata([(x0 * CM, y0 * CM, z * CM), (x1 * CM, y0 * CM, z * CM), (x1 * CM, y1 * CM, z * CM), (x0 * CM, y1 * CM, z * CM)], [], [(0, 1, 2, 3)])
    me.materials.append(mat)
    ob = bpy.data.objects.new(name, me)
    coll.objects.link(ob)
    return ob


ground(c_studio, "Ground", -6000, 8000, -8000, 6000, -A.FLOOR_T - 0.2, M["floor"])

# ------------------------------------------------------------------ the kit sheet: furniture behind, props in front
SY = -3200.0
SHEET_MAT = S._mat("Studio_Sheet", (0.20, 0.21, 0.23), 0.90)
ground(c_sheet, "Sheet_Ground", -500, 1500, SY - 900, SY + 300, 0.0, SHEET_MAT)
back = bpy.data.meshes.new("Sheet_Back")
back.from_pydata([(-500 * CM, (SY + 300) * CM, 0), (1500 * CM, (SY + 300) * CM, 0), (1500 * CM, (SY + 300) * CM, 6.0), (-500 * CM, (SY + 300) * CM, 6.0)], [], [(0, 1, 2, 3)])
back.materials.append(SHEET_MAT)
c_sheet.objects.link(bpy.data.objects.new("Sheet_Back", back))


def sput(key, loc, rot=(0.0, 0.0, 0.0)):
    return U.inst(c_sheet, furn[key], loc, rot)


sput("trolley", (-40.0, SY, 0.0), (0.0, 0.0, 12.0))
sput("towel_stack", (-22.0, SY + 2.0, 72.0), (0.0, 0.0, 8.0))
sput("bowl_stack", (-12.0, SY - 6.0, 114.0))
sput("carrier", (140.0, SY, 0.0), (0.0, 0.0, 28.0))
sput("carrier_door", (140.0 + 32.5, SY - 31.0, 0.0), (0.0, 0.0, 28.0 + 112.0))
sput("basket", (285.0, SY - 10.0, 0.0), (0.0, 0.0, -14.0))
sput("towel", (285.0, SY - 10.0, 2.5), (0.0, 0.0, 10.0))
sput("washer", (450.0, SY + 20.0, 0.0))
sput("washer_door", (450.0 + F.WA_HINGE[0], SY + 20.0 + F.WA_HINGE[1], F.WA_HINGE[2]), (0.0, 0.0, -108.0))
sput("washer", (565.0, SY + 20.0, 0.0))
sput("washer_door_closed", (565.0 + F.WA_HINGE[0], SY + 20.0 + F.WA_HINGE[1], F.WA_HINGE[2]))
sput("sink", (745.0, SY + 60.0, 0.0))
sput("bottle_pump", (715.0, SY + 49.0, F.SK_RIM))
sput("shelf", (935.0, SY + 70.0, 150.0))
for dx in (-38.0, 38.0):
    sput("shelf_bracket", (935.0 + dx, SY + 70.0, 150.0 - PR.SHELF_T))
sput("towel", (915.0, SY + 49.0, 150.0), (0.0, 0.0, -6.0))
FY = SY - 190.0
for key, x, yaw in (("towel", -60.0, 12.0), ("towel_stack", 5.0, 0.0), ("box", 85.0, -10.0), ("box_small", 150.0, 14.0), ("box_open", 240.0, 20.0),
                    ("tub", 350.0, -8.0), ("bowl_wide", 505.0, 0.0), ("bowl_stack", 550.0, 0.0), ("bottle_pump", 590.0, -20.0),
                    ("bottle_spray", 615.0, 25.0), ("bucket", 665.0, 30.0), ("sign", 730.0, 20.0), ("shelf_wide", 880.0, 0.0)):
    sput(key, (x, FY + (40.0 if key == "shelf_wide" else 0.0), 60.0 if key == "shelf_wide" else 0.0), (0.0, 0.0, yaw))
sput("tub_lid", (425.0, FY - 22.0, 0.0), (0.0, 0.0, 16.0))

# ------------------------------------------------------------------ light and cameras
world = S.sky(scn, rgb=(0.66, 0.72, 0.86), strength=1.0)
sun_bay = S.sun(c_studio, "Sun_Bay", elev_deg=27.0, azim_deg=152.0, energy=8.0, rgb=(1.0, 0.78, 0.55), angle_deg=1.0)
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
    "furn_sheet": ((440, SY - 1150, 270), (440, SY - 70, 55), 26, (2400, 1000), "sheet"),
    "furn_bay_hero": ((800, -860, 300), (330, -213, 412), 15.1, (1830, 837), "bay"),      # the Unreal capture's pose, as batch 2
    "furn_bay_cat_eye": ((770, -870, 88), (250, -140, 250), 22, (1672, 941), "bay"),      # batch 1's hero
    "furn_start": ((748, -788, 100), (394, -434, 40), 18, (1830, 837), "bay"),            # about where the game camera starts
    "furn_laundry": ((742, -330, 105), (790, 150, 80), 24, (1600, 1000), "detail"),
    "furn_sink": ((640, -330, 150), (880, -140, 112), 28, (1500, 1000), "detail"),
    "furn_trolley": ((430, -420, 110), (245, -190, 72), 30, (1500, 1000), "detail"),
    "furn_carrier": ((625, -500, 66), (450, -345, 34), 35, (1500, 1000), "detail"),
}
cams = {n: (cam(n, loc, tgt, lens), res, grp) for n, (loc, tgt, lens, res, grp) in CAMS.items()}

# ------------------------------------------------------------------ numbers
tris = {k: P.tri_count(ob) for k, ob in furn.items()}
manifest = {
    "units": "Unreal cm, native: real-world size x 1.5, the pound's object scale",
    "axes": "Blender: X right, front at -Y, Z up. Unreal import flips Y, so a piece's front is +Y in mesh space.",
    "sockets": SOCKETS,
    "origins": {"most pieces": "centre of the footprint, at the base",
                "carrier_door": "its hinge axis, at the carrier's base height; closed it runs to -X",
                "washer_door / washer_door_closed": "its hinge axis at the porthole's height; closed it runs to +X",
                "sink": "on the wall behind it, at the floor, centred",
                "shelf / shelf_wide": "on the wall face at the level of the board's top, centred on its length",
                "shelf_bracket": "on the wall face at the level of the arm's top (the board's top minus its thickness)",
                "tub_lid": "centre of its underside"},
    "assets": {ob.name: {"key": k, "tris": tris[k], "materials": [m.name for m in ob.data.materials],
                         "collision_boxes": [list(bx) for bx in COLLISION.get(k, [])]} for k, ob in furn.items()},
}
MANIFEST_DIR = os.path.join(HERE, "manifest")
os.makedirs(MANIFEST_DIR, exist_ok=True)
with open(os.path.join(MANIFEST_DIR, "furniture_manifest.json"), "w", encoding="utf-8", newline="\n") as fh:
    json.dump(manifest, fh, indent=2)
    fh.write("\n")
print("TRIS", tris, "| kit total", sum(tris.values()))
flat = {k: P.degenerate_count(ob) for k, ob in furn.items()}
print("DEGENERATE", {k: v for k, v in flat.items() if v} or "none")
assert not any(flat.values()), "zero-area triangles: Unreal would drop them and the counts would not match"
unused = {k: [m.name for i, m in enumerate(ob.data.materials) if not any(p.material_index == i for p in ob.data.polygons)] for k, ob in furn.items()}
assert not any(unused.values()), "material slots with no faces: %s" % {k: v for k, v in unused.items() if v}
print("BAY: %d objects, %d triangles" % (len(c_bay.objects), sum(P.tri_count(o) for o in c_bay.objects if o.type == 'MESH')))

# ------------------------------------------------------------------ editable source
blend_dir = os.path.join(HERE, "blend")
os.makedirs(blend_dir, exist_ok=True)
scn.camera = cams["furn_bay_hero"][0]
blend_path = os.path.join(blend_dir, "Pound_Furniture.blend")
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
        time.sleep(2.0)
print("SAVED", blend_path)

# ------------------------------------------------------------------ FBX
if "--export" in _args():
    fbx_dir = os.path.join(OUT, "fbx")
    os.makedirs(fbx_dir, exist_ok=True)
    for akey, ob in furn.items():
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
c_other.hide_render = True
if CAT and os.path.exists(CAT) and VIEWS - {"none"}:
    S.bring_cat(scn, CAT, (560 * CM, -560 * CM, 0.0), 150.0)
    S.bring_cat(scn, CAT, (B.LEG_X * CM, -150 * CM, (B.DZ + U.DUCT_R) * CM), 90.0)
    S.bring_cat(scn, CAT, (640 * CM, (SY - 330) * CM, 0.0), 180.0)

for name, (camera, res, grp) in cams.items():
    if grp not in VIEWS:
        continue
    sheet = grp == "sheet"
    sun_bay.hide_render, sun_sheet.hide_render = sheet, not sheet
    bay["plant_lamp"].hide_render = sheet
    for nd in world.node_tree.nodes:               # the bay is lit by its sun; the sheet by an even sky
        if nd.type == "BACKGROUND":
            nd.inputs[1].default_value = 1.0 if sheet else 0.45
    S.render(scn, camera, os.path.join(PREV, name + ".png"), res)
print("DONE")
