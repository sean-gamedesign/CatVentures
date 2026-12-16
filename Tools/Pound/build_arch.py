"""Headless build of the pound's architecture kit (batch 1): pieces, a review bay, previews, .blend, FBX.

    blender --background --factory-startup --python-exit-code 1 --python Tools/Pound/build_arch.py -- \
        --out Saved/BlenderExchange/Pound [--views sheet,bay,detail] [--samples 128] [--cat <cat.fbx>] [--export]

Writes  <out>/previews/arch_*.png and <out>/fbx/*.fbx (with --export) - regenerable, git-ignored - and two
TRACKED files: Tools/Pound/manifest/arch_manifest.json (read by the Unreal importer and pound_roomkit.py)
and the editable source Tools/Pound/blend/Pound_Arch.blend (modifiers live, saved before the cat comes
in). --cat is optional: it only adds the cat to the renders.

The review bay is a corner of the cat hall built ONLY from kit pieces - it is how the kit is judged
against the reference image, and a rehearsal of how the Unreal map will be assembled from the same parts.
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


os.environ["POUND_WORLD_SCALE"] = arg("--scale", "1.5")      # the kennels in the bay follow the kit's scale

import bpy                                   # noqa: E402

from pound_kit import arch as A              # noqa: E402
from pound_kit import kennel as K            # noqa: E402
from pound_kit import prims as P             # noqa: E402
from pound_kit import studio as S            # noqa: E402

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


c_assets, c_ucx, c_kennel = collection("Kit_Arch_Assets"), collection("Kit_Arch_Collision"), collection("Kit_Kennel_Assets")
c_bay, c_sheet, c_studio = collection("Review_Bay"), collection("Review_Sheet"), collection("Studio")
M = S.palette()
assets = A.build_all(c_assets, M)
ucx = A.build_collision(c_ucx, assets)
c_ucx.hide_render = True
kennel = K.build_all(c_kennel, M)            # for the review bay only; the kennel has its own build and FBX

# ------------------------------------------------------------------ the review bay (native cm)
# Interior: x 0..900, y 0..-900. The back wall is on y = 0, the left wall on x = 0. Hall height 900.
BX, BY = 4, 4


def put(key, x, y, z=0.0, yaw=0.0):
    return A.place(c_bay, assets[key], x, y, z, yaw)


for i in range(BX):
    for j in range(BY):
        put("floor_drain" if j == 2 else "floor", G / 2 + G * i, -G / 2 - G * j)
        put("ceiling", G / 2 + G * i, -G / 2 - G * j, 4 * T)
for i, j in ((1, 1), (3, 1), (1, 3), (3, 3)):
    put("light", G * i, -G / 2 - G * j, 4 * T)
for i in range(BX):                           # back wall: a low dado tier, then glazing from 225 to the top
    x = G / 2 + G * i
    if i == 3:
        put("wall_door", x, 0.0)
    else:
        put("wall_low", x, 0.0)
        put("window", x, 0.0, T)
        put("beam", x, 0.0, T)
    put("window", x, 0.0, 2 * T)
    put("window", x, 0.0, 3 * T)
    put("beam", x, 0.0, 4 * T)
for j in range(BY):                           # left wall
    y = -G / 2 - G * j
    put("wall_low", 0.0, y, 0.0, 90.0)
    put("beam", 0.0, y, T, 90.0)
    for k in (1, 2, 3):
        put("window", 0.0, y, k * T, 90.0)
    put("beam", 0.0, y, 4 * T, 90.0)
nodes = [(G * i, 0.0) for i in range(BX + 1)] + [(0.0, -G * j) for j in range(1, BY + 1)]
for (x, y) in nodes:
    put("column", x, y)
    put("column_upper", x, y, 2 * T)
    put("column_upper", x, y, 3 * T)
# the room behind the door (bay 3): proves the same pieces close a 450-high room
rx = G / 2 + G * 3
put("floor", rx, G / 2)
put("ceiling", rx, G / 2, 2 * T)
put("light", rx, G / 2, 2 * T)
put("wall", rx, G)
put("wall", rx - G / 2, G / 2, 0.0, 90.0)
put("wall", rx + G / 2, G / 2, 0.0, 90.0)
for (x, y) in ((rx - G / 2, G), (rx + G / 2, G)):
    put("column", x, y)


def bank(cols, tiers, doors, x, y, yaw):
    parts = K.assemble_bank(c_bay, kennel, cols, tiers, doors)
    root = bpy.data.objects.new("Bank_%dx%d" % (cols, tiers), None)
    c_bay.objects.link(root)
    for ob in parts:
        ob.parent = root
    root.location = (x * CM, y * CM, 0.0)
    root.rotation_euler = (0.0, 0.0, yaw * 3.141592653589793 / 180.0)
    return root


STANDOFF = 28.0                               # a bank's back clears the columns and the rail
bank(2, 3, {(0, 0): 0.0, (0, 1): 84.0, (0, 2): 0.0, (1, 0): 81.0, (1, 1): 0.0, (1, 2): 24.0}, STANDOFF, -G * 1.5, 90.0)
bank(2, 2, {(0, 0): 0.0, (0, 1): 0.0, (1, 0): 84.0, (1, 1): 0.0}, G * 1.5, -STANDOFF, 0.0)     # the kit has 1- and 2-column plinths


def ground(coll, name, x0, x1, y0, y1, z):
    me = bpy.data.meshes.new(name)
    me.from_pydata([(x0 * CM, y0 * CM, z * CM), (x1 * CM, y0 * CM, z * CM), (x1 * CM, y1 * CM, z * CM), (x0 * CM, y1 * CM, z * CM)], [], [(0, 1, 2, 3)])
    me.materials.append(M["floor"])
    ob = bpy.data.objects.new(name, me)
    coll.objects.link(ob)
    return ob


ground(c_studio, "Ground", -6000, 8000, -8000, 6000, -A.FLOOR_T - 0.2)

# ------------------------------------------------------------------ the kit sheet: every piece, standing in a row
SY = -3200.0
SHEET_MAT = S._mat("Studio_Sheet", (0.20, 0.21, 0.23), 0.90)      # dark, so the pale pieces read against it
ground(c_sheet, "Sheet_Ground", -400, 2600, SY - 900, SY + 500, 0.0).data.materials[0] = SHEET_MAT
SHEET = (("floor", -40, A.FLOOR_T), ("floor_drain", 215, A.FLOOR_T), ("wall", 480, 0.0), ("wall_low", 725, 0.0), ("wall_door", 970, 0.0),
         ("window", 1215, 0.0), ("column", 1385, 0.0), ("column_upper", 1465, 0.0), ("beam", 1630, A.BEAM_H), ("ceiling", 1890, 0.0),
         ("light", 2090, 5.6))
for key, x, z in SHEET:
    A.place(c_sheet, assets[key], x, SY, z)
back = bpy.data.meshes.new("Sheet_Back")
back.from_pydata([(-400 * CM, (SY + 500) * CM, 0), (2600 * CM, (SY + 500) * CM, 0), (2600 * CM, (SY + 500) * CM, 7.0), (-400 * CM, (SY + 500) * CM, 7.0)], [], [(0, 1, 2, 3)])
back.materials.append(SHEET_MAT)
c_sheet.objects.link(bpy.data.objects.new("Sheet_Back", back))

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
    """S.camera works in authoring units; these positions are native cm."""
    k = 1.0 / P.KS
    return S.camera(c_studio, "Cam_" + name, tuple(v * k for v in loc), tuple(v * k for v in tgt), lens)


CAMS = {
    "arch_sheet": ((1010, SY - 1480, 330), (1010, SY, 175), 28, (2200, 900), "sheet"),
    "arch_bay_hero": ((770, -870, 88), (250, -140, 250), 22, (1672, 941), "bay"),
    "arch_bay_wide": ((880, -1230, 330), (330, -200, 330), 24, (1600, 1100), "bay"),
    "arch_bay_cat_eye": ((610, -700, 34), (300, -150, 150), 18, (1600, 1000), "bay"),
    "arch_detail_dado": ((590, -150, 52), (668, -14, 64), 40, (1300, 1000), "detail"),
    "arch_detail_window": ((560, -330, 300), (500, 0, 400), 40, (1300, 1000), "detail"),
    "arch_detail_drain": ((520, -480, 58), (430, -563, 0), 35, (1300, 1000), "detail"),
    "arch_detail_door": ((640, -330, 150), (788, 0, 160), 28, (1200, 1200), "detail"),
}
cams = {n: (cam(n, loc, tgt, lens), res, grp) for n, (loc, tgt, lens, res, grp) in CAMS.items()}

# ------------------------------------------------------------------ numbers
tris = {k: P.tri_count(ob) for k, ob in assets.items()}
manifest = {
    "units": "Unreal cm, native: these pieces are space, sized by the cat, and do not follow the kit's world scale",
    "grid": {"plan": G, "tier": T, "wall_thickness": A.T, "room_height": A.ROOM_H, "column": A.COL,
             "dado_rail_top": A.DADO + A.RAIL_H, "door_clear": [A.DOOR_W, A.DOOR_H], "beam": [A.BEAM_W, A.BEAM_H]},
    "axes": "Blender: X right, Y back, Z up. Unreal import flips Y; every piece here is the same on both faces.",
    "origins": {"wall / wall_door / window / wall_upper": "centre of the grid line, at the foot of the tier",
                "column": "the grid node, at the floor", "beam": "centre of its TOP face (hangs below a tier line)",
                "floor": "centre, tile tops at z = 0", "ceiling": "centre, visible underside at z = 0",
                "light": "centre, on the ceiling plane"},
    "assets": {ob.name: {"key": k, "tris": tris[k], "materials": [m.name for m in ob.data.materials],
                         "collision_boxes": [list(bx) for bx in A.COLLISION.get(k, [])]} for k, ob in assets.items()},
}
MANIFEST_DIR = os.path.join(HERE, "manifest")      # tracked: a clone can import and generate without re-running Blender
os.makedirs(MANIFEST_DIR, exist_ok=True)
with open(os.path.join(MANIFEST_DIR, "arch_manifest.json"), "w", encoding="utf-8", newline="\n") as fh:
    json.dump(manifest, fh, indent=2)
    fh.write("\n")
print("TRIS", tris)
flat = {k: P.degenerate_count(ob) for k, ob in assets.items()}
print("DEGENERATE", {k: v for k, v in flat.items() if v} or "none")
assert not any(flat.values()), "zero-area triangles: Unreal would drop them and the counts would not match"
bay_tris = sum(P.tri_count(o) for o in c_bay.objects if o.type == 'MESH')
print("BAY: %d objects, %d triangles" % (len(c_bay.objects), bay_tris))

# ------------------------------------------------------------------ editable source
blend_dir = os.path.join(HERE, "blend")
os.makedirs(blend_dir, exist_ok=True)
scn.camera = cams["arch_bay_hero"][0]
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(blend_dir, "Pound_Arch.blend"), compress=True)
print("SAVED", os.path.join(blend_dir, "Pound_Arch.blend"))

# ------------------------------------------------------------------ FBX
if "--export" in _args():
    fbx_dir = os.path.join(OUT, "fbx")
    os.makedirs(fbx_dir, exist_ok=True)
    for akey, ob in assets.items():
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
c_kennel.hide_render = True
if CAT and os.path.exists(CAT):
    S.bring_cat(scn, CAT, (560 * CM, -560 * CM, 0.0), 150.0)
    S.bring_cat(scn, CAT, (1130 * CM, (SY - 330) * CM, 0.0), 180.0)

for name, (camera, res, grp) in cams.items():
    if grp not in VIEWS:
        continue
    sheet = grp == "sheet"
    sun_bay.hide_render, sun_sheet.hide_render = sheet, not sheet
    for nd in world.node_tree.nodes:               # the bay is lit by its sun; the sheet by an even sky
        if nd.type == "BACKGROUND":
            nd.inputs[1].default_value = 1.0 if sheet else 0.45
    S.render(scn, camera, os.path.join(PREV, name + ".png"), res)
print("DONE")
