"""Headless build of the pound's shell kit (batch 5): the pieces the whole-facility shell needs beyond batches 1-4.

  pound_kit/civic.py     the round arch, the glazed screen, the Garden's tree
  pound_kit/grounds.py   paving, lawn, roof deck, dwarf wall, eaves and pier cap, yard wall and post, fence and post, fountain

    blender --background --factory-startup --python-exit-code 1 --python Tools/Pound/build_shell.py -- \
        --out Saved/BlenderExchange/Pound [--views sheet,detail] [--samples 96] [--cat <cat.fbx>] [--export]

Writes  <out>/previews/shell_*.png and <out>/fbx/*.fbx (with --export) - regenerable, git-ignored - and two
TRACKED files: Tools/Pound/manifest/shell_manifest.json (read by the Unreal importer and pound_facility.py) and
the editable source Tools/Pound/blend/Pound_Shell.blend. The review scene is a piece of cloister: four arcade
bays, the walk behind them, its roof and eaves, lawn and paving in front, the tree, the fountain, a yard wall
and a fence. The pieces are judged in the level itself (Pound_Facility).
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

import bpy                                   # noqa: E402

from pound_kit import arch as A              # noqa: E402
from pound_kit import civic as C             # noqa: E402
from pound_kit import grounds as GR          # noqa: E402
from pound_kit import prims as P             # noqa: E402
from pound_kit import studio as S            # noqa: E402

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


c_assets, c_ucx = collection("Kit_Shell_Assets"), collection("Kit_Shell_Collision")
c_arch, c_sheet, c_studio = collection("Kit_Arch_Assets"), collection("Review_Cloister"), collection("Studio")
M = S.palette()
kit = dict(C.build_all(c_assets, M))
kit.update(GR.build_all(c_assets, M))
ucx = dict(C.build_collision(c_ucx, kit))
ucx.update(GR.build_collision(c_ucx, kit))
c_ucx.hide_render = True
arch = A.build_all(c_arch, M)                 # for the review scene only; it has its own build and FBX
MATS = dict(C.MATS)
MATS.update(GR.MATS)
COLLISION = dict(C.COLLISION)
COLLISION.update(GR.COLLISION)

# ------------------------------------------------------------------ the review scene: a piece of cloister
SHEET_MAT = S._mat("Studio_Sheet", (0.20, 0.21, 0.23), 0.90)
gm = bpy.data.meshes.new("Sheet_Ground")
gm.from_pydata([(-3000 * CM, -4000 * CM, -0.16), (5000 * CM, -4000 * CM, -0.16), (5000 * CM, 3000 * CM, -0.16), (-3000 * CM, 3000 * CM, -0.16)], [], [(0, 1, 2, 3)])
gm.materials.append(SHEET_MAT)
c_sheet.objects.link(bpy.data.objects.new("Sheet_Ground", gm))


def put(ob, x, y, z=0.0, yaw=0.0):
    return A.place(c_sheet, ob, x, y, z, yaw)


BAYS, EH = 4, GR.SOCKETS["eaves_top"]
for k in range(BAYS + 1):                      # piers on the arcade line and on the back wall, their caps at the roof edge
    for y in (0.0, G):
        put(arch["column"], k * G, y)
        put(kit["eaves_cap"], k * G, y, A.ROOM_H)
for k in range(BAYS):
    x = G / 2 + k * G
    put(kit["arch"], x, 0.0)
    if k != 2:                                 # bay 2 is a way into the garden
        put(kit["dwarf_wall"], x, 0.0)
    put({0: arch["wall"], 1: kit["glazed"], 2: arch["wall_door"], 3: kit["glazed"]}[k], x, G)
    put(kit["paving"], x, G / 2)
    put(arch["ceiling"], x, G / 2, A.ROOM_H)
    put(kit["roof_deck"], x, G / 2, A.ROOM_H + 44.0)
    for y in (0.0, G):
        put(kit["eaves"], x, y, A.ROOM_H)
    put(kit["paving"], x, -G / 2)              # the path along the arcade, then lawn
    for r in range(1, 7):
        put(kit["lawn"], x, -G / 2 - r * G)
for k in (-1, BAYS):                           # lawn either side
    for r in range(0, 7):
        put(kit["lawn"], G / 2 + k * G, -G / 2 - r * G)
TREE = (2 * G, -4 * G)
put(kit["tree"], TREE[0], TREE[1])
FOUNT = (BAYS * G + 420.0, -330.0)
for dx in (-1, 0, 1):
    for dy in (-1, 0, 1):
        put(kit["paving"], FOUNT[0] + dx * G, FOUNT[1] + dy * G)
put(kit["fountain"], FOUNT[0], FOUNT[1])
YX = BAYS * G + 900.0                          # a yard wall and a fence, at a right angle
for k in range(3):
    put(kit["yard_post"], YX + k * G, 300.0)
    put(kit["fence_post"], YX + 2 * G, 300.0 - (k + 1) * G) if k < 2 else None
for k in range(2):
    put(kit["yard_wall"], YX + G / 2 + k * G, 300.0)
    put(kit["fence"], YX + 2 * G, 300.0 - G / 2 - k * G, 0.0, 90.0)
for dx in range(3):
    for dy in range(3):
        put(kit["paving"], YX - G / 2 + dx * G, 300.0 - G / 2 - dy * G)

# ------------------------------------------------------------------ light and cameras
world = S.sky(scn, rgb=(0.62, 0.70, 0.86), strength=1.0)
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
    "shell_sheet": ((1500, -2900, 1150), (700, -500, 300), 26, (2200, 1150), "sheet"),
    "shell_cloister_cat": ((640, -560, 46), (420, 120, 230), 20, (1700, 1000), "sheet"),
    "shell_walk": ((40, 118, 60), (900, 104, 190), 18, (1700, 1000), "sheet"),
    "shell_detail_arch": ((300, -330, 250), (370, 0, 330), 35, (1400, 1000), "detail"),
    "shell_detail_glazed": ((330, 70, 110), (345, 225, 150), 26, (1400, 1000), "detail"),
    "shell_detail_tree": ((1000, -1650, 120), (430, -900, 470), 22, (1400, 1200), "detail"),
    "shell_detail_yard": ((1500, -520, 170), (2150, 60, 150), 24, (1500, 1000), "detail"),
}
cams = {n: (cam(n, loc, tgt, lens), res, grp) for n, (loc, tgt, lens, res, grp) in CAMS.items()}

# ------------------------------------------------------------------ numbers
tris = {k: P.tri_count(ob) for k, ob in kit.items()}
sockets = dict(C.SOCKETS)
sockets.update(GR.SOCKETS)
manifest = {
    "units": "Unreal cm, native. Everything here hangs on the 225 grid except the tree and the fountain",
    "axes": "Blender: X right, front at -Y, Z up. Unreal import flips Y, so a piece's front is +Y in mesh space.",
    "sockets": {k: (list(v) if isinstance(v, (tuple, list)) else v) for k, v in sockets.items()},
    "origins": {"arch / glazed": "as a wall panel: centre of the grid line at the floor; the same on both faces",
                "tree": "centre of the trunk at the ground; the low limb leaves towards -X, +Y in Unreal mesh space",
                "paving / lawn / roof_deck": "centre of the module, on its TOP face",
                "dwarf_wall": "centre of the grid line at the floor (it stands in an arch bay, between the two columns)",
                "eaves / eaves_cap": "the grid line / the node at the wall head: their underside",
                "yard_wall / fence": "centre of the grid line at the ground", "yard_post / fence_post": "the node at the ground",
                "fountain": "centre of the basin at the ground"},
    "assets": {ob.name: {"key": k, "tris": tris[k], "materials": [m.name for m in ob.data.materials],
                         "collision_boxes": [list(bx) for bx in COLLISION.get(k, [])]} for k, ob in kit.items()},
}
MANIFEST_DIR = os.path.join(HERE, "manifest")
os.makedirs(MANIFEST_DIR, exist_ok=True)
with open(os.path.join(MANIFEST_DIR, "shell_manifest.json"), "w", encoding="utf-8", newline="\n") as fh:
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
scn.camera = cams["shell_sheet"][0]
blend_path = os.path.join(blend_dir, "Pound_Shell.blend")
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
if CAT and os.path.exists(CAT) and VIEWS - {"none"}:
    S.bring_cat(scn, CAT, (520 * CM, -330 * CM, 0.0), 70.0)
    S.bring_cat(scn, CAT, (170 * CM, 0.0, GR.SOCKETS["dwarf_wall_top"] * CM), 0.0)
    S.bring_cat(scn, CAT, (560 * CM, 150 * CM, 0.0), 200.0)
    S.bring_cat(scn, CAT, ((FOUNT[0] - 156.0) * CM, (FOUNT[1] - 60.0) * CM, GR.SOCKETS["fountain_rim"][1] * CM), 90.0)

for name, (camera, res, grp) in cams.items():
    if grp not in VIEWS:
        continue
    S.render(scn, camera, os.path.join(PREV, name + ".png"), res)
print("DONE")
