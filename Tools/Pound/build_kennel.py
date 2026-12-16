"""Headless build of the pound kennel: assets, review bank, previews, .blend, FBX.

    blender --background --factory-startup --python Tools/Pound/build_kennel.py -- \
        --out Saved/BlenderExchange/Pound [--views hero,turn,silhouette,raking,detail]
        [--samples 128] [--cat <cat.fbx>] [--export]

Writes  <out>/previews/*.png and <out>/fbx/*.fbx (with --export) - both regenerable, both git-ignored -
and two TRACKED files: Tools/Pound/manifest/kit_manifest.json (what the Unreal importer and the map
generators read: sizes, sockets, triangle counts, collision) and the editable source
Tools/Pound/blend/Pound_Kennel.blend (modifiers left live, saved BEFORE the scale-reference cat is
brought in, so no pack asset ends up in it). --cat is optional: it only adds the cat to the renders.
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


# The world scale the kit is built at. 1.5 is the pound's standard (Sean, 2026-12-15); --scale 2 or
# --scale 1 rebuilds the comparison variants from the same code. Must be set before pound_kit loads.
os.environ["POUND_WORLD_SCALE"] = arg("--scale", "1.5")

import bpy                                   # noqa: E402
from mathutils import Vector                 # noqa: E402

from pound_kit import kennel as K            # noqa: E402
from pound_kit import prims as P             # noqa: E402
from pound_kit import review as R            # noqa: E402
from pound_kit import studio as S            # noqa: E402
from pound_kit.prims import U                # noqa: E402

print("WORLD SCALE %.2fx (code written at %.1fx, factor %.3f)" % (P.WORLD_SCALE, P.AUTHOR_SCALE, P.KS))


def real(v):
    """Real Unreal cm -> the kit's authoring units (things that must NOT follow the kit's scale)."""
    return v / P.KS


OUT = os.path.abspath(arg("--out", os.path.join(HERE, "..", "..", "Saved", "BlenderExchange", "Pound")))
VIEWS = set(arg("--views", "hero,turn,silhouette,raking,detail,scale").split(","))
SAMPLES = int(arg("--samples", "128"))
CAT = arg("--cat")
PREV = os.path.join(OUT, "previews")
os.makedirs(PREV, exist_ok=True)

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.context.preferences.filepaths.save_version = 0
scn = bpy.context.scene
scn.unit_settings.system = 'METRIC'


def collection(name):
    c = bpy.data.collections.new(name)
    scn.collection.children.link(c)
    return c


c_assets, c_bank, c_studio = collection("Kit_Kennel_Assets"), collection("Review_Bank"), collection("Studio")
M = S.palette()
assets = K.build_all(c_assets, M)
assets["figure"] = R.build_scale_figure(c_assets, [M["dark"]])
c_ucx = collection("Kit_Kennel_Collision")       # Unreal simple collision: exported with each mesh, never rendered
ucx = K.build_collision(c_ucx, assets)
c_ucx.hide_render = True

# ---- review bank: 2 columns x 3 tiers, like the reference's left bank --------
doors = {(0, 0): 0.0, (0, 1): 0.0, (0, 2): 0.0, (1, 0): 84.0, (1, 1): 81.0, (1, 2): 24.0}
K.assemble_bank(c_bank, assets, 2, 3, doors)

# ---- scale row: the same two-tier stack at 1x, 1.5x and 2x world scale --------
c_scale = collection("Review_ScaleRow")
SCALE_X0 = 1700.0
SCALE_ROW = ((1.0, -250.0), (1.5, -75.0), (2.0, 150.0))         # (world scale, x offset in real cm)
for world, dx in SCALE_ROW:
    factor = world / P.WORLD_SCALE                              # relative to the kit as built
    parts = K.assemble_bank(c_scale, assets, 1, 2, {(0, 0): 84.0, (0, 1): 0.0})
    root = bpy.data.objects.new("Scale_%sx" % world, None)
    c_scale.objects.link(root)
    for ob in parts:
        ob.parent = root
    root.location = ((SCALE_X0 + real(dx)) * U, 0.0, 0.0)
    root.scale = (factor, factor, factor)
S.room(c_studio, M)
S.sky(scn, rgb=(0.68, 0.72, 0.84), strength=1.0)
key = S.sun(c_studio, "Sun_Key", elev_deg=50.0, azim_deg=-66.0, energy=2.6, rgb=(1.0, 0.82, 0.64), angle_deg=9.0)
rake = S.sun(c_studio, "Sun_Rake", elev_deg=9.0, azim_deg=-172.0, energy=4.0, rgb=(1, 1, 1), angle_deg=0.5)
rake.hide_render = True
S.setup_cycles(scn, SAMPLES)
try:
    scn.view_settings.view_transform = 'AgX'
    scn.view_settings.look = 'AgX - Medium High Contrast'
except Exception as ex:                        # noqa: BLE001
    print("view transform:", str(ex)[:80])

tier1 = K.PLINTH_H
junction = K.PLINTH_H + K.H                    # where tier 1 meets tier 2
mid = K.PLINTH_H + 1.5 * K.H
right_x = K.W / 2.0                            # centre of the right-hand column
front = -K.DEPTH
hz = junction + K.DOOR_Z0 + K.DOOR_H * 0.2

CAMS = {
    # matched to the reference crop: nearly square-on to the open column, eye at the tier junction
    "hero_matched": ((-70, front - 470, junction - 14), (right_x + 10, front, junction - 34), 40, (1100, 1500), "hero"),
    "turn_front": ((0, front - 620, mid), (0, front, mid), 50, (1200, 1300), "turn"),
    "turn_left34": ((-430, front - 470, mid + 60), (0, front + 30, mid - 20), 45, (1300, 1300), "turn"),
    "turn_right34": ((470, front - 430, mid + 60), (0, front + 30, mid - 20), 45, (1300, 1300), "turn"),
    "turn_cat_eye": ((60, front - 260, 48), (40, front, 150), 24, (1400, 1000), "turn"),
    "detail_hinge": ((-K.W / 2 + K.HINGE.x + 40, front - 78, hz + 18), (-K.W / 2 + K.HINGE.x - 2, front - 1, hz), 60, (1200, 1000), "detail"),
    "detail_latch": ((-K.W / 2 - 120, front - 120, tier1 + K.LATCH_Z + 30),
                     (-K.W / 2 - K.DOOR_W / 2 - 2, front, tier1 + K.LATCH_Z), 60, (1200, 1000), "detail"),
    "detail_inside": ((right_x - 30, front - 95, tier1 + 72), (right_x - 8, front + 80, tier1 + 22), 28, (1300, 1000), "detail"),
    "detail_junction": ((-46, front - 96, junction + 30), (0, front, junction - 2), 70, (1200, 1000), "detail"),
    "detail_junction_plinth": ((40, front - 110, tier1 + 34), (0, front, tier1 + 4), 70, (1200, 1000), "detail"),
    "raking_light": ((120, front - 520, junction + 40), (0, front, junction + 20), 50, (1300, 1300), "raking"),
    "silhouette": ((-330, front - 420, mid + 40), (20, front + 30, mid - 10), 45, (1100, 1100), "silhouette"),
    # the scale row is laid out in real cm, so this view is the same whatever scale the kit is built at
    "scale_row": ((SCALE_X0 + real(-60), real(-780), real(120)), (SCALE_X0 + real(-40), real(-120), real(135)), 42, (1700, 1000), "scale"),
}
cams = {n: (S.camera(c_studio, "Cam_" + n, loc, tgt, lens), res, grp) for n, (loc, tgt, lens, res, grp) in CAMS.items()}

# ---- numbers ---------------------------------------------------------------
tris = {k: P.tri_count(ob) for k, ob in assets.items()}
dressed = tris["shell"] + tris["door"] + tris["bed"] + tris["bowl"]
def n(v):
    """Authoring cm -> the native cm the meshes are exported in."""
    return round(v * P.KS, 4)


manifest = {
    "units": "Unreal cm at the kit's native world scale (below); the Blender file is metres",
    "world_scale": P.WORLD_SCALE,
    "authoring_scale": P.AUTHOR_SCALE,
    "module": {"w": n(K.W), "h": n(K.H), "depth": n(K.DEPTH), "plinth_h": n(K.PLINTH_H), "cap_h": n(K.CAP_H),
               "interior_floor": n(K.FLOOR), "tray_lip": n(K.RAIL - K.FLOOR), "wall": n(K.WALL)},
    "axes": "Blender: X right, front faces -Y, Z up. Unreal import flips Y: the front faces +Y there.",
    "sockets_from_module_origin": {
        "door_hinge": [n(K.HINGE.x), n(K.HINGE.y - K.DEPTH), n(K.HINGE.z)],
        "bed": [n(K.BED_POS.x), n(K.BED_POS.y - K.DEPTH), n(K.BED_POS.z)],
        "bowl": [n(K.BOWL_POS.x), n(K.BOWL_POS.y - K.DEPTH), n(K.BOWL_POS.z)],
    },
    "door": {"w": n(K.DOOR_W), "h": n(K.DOOR_H), "thickness": n(K.DOOR_T), "open_is": "positive rotation about +Z in Blender",
             "closed": "a door placed closed uses SM_Pound_Kennel_Door_Closed (the leaf + an unseen plug behind the bars); "
                       "an open or moving door uses SM_Pound_Kennel_Door"},
    "opening": {"w": n(K.OPEN_W), "h": n(K.OPEN_H), "sill_above_module_base": n(K.RAIL)},
    "junction": {"where": "every seam between two columns: full piece between tiers, half piece on the plinth, "
                          "half piece turned 180 degrees about the depth axis under the cap",
                 "origin": "the junction line at the back plane"},
    "figure_height": n(R.FIGURE_H),
    "assets": {ob.name: {"key": k, "tris": tris[k], "materials": [m.name for m in ob.data.materials],
                         "collision_boxes": [[n(v) for v in bx] for bx in K.COLLISION.get(k, [])]} for k, ob in assets.items()},
    "dressed_kennel_tris": dressed,
}
MANIFEST_DIR = os.path.join(HERE, "manifest")      # tracked: a clone can import and generate without re-running Blender
os.makedirs(MANIFEST_DIR, exist_ok=True)
with open(os.path.join(MANIFEST_DIR, "kit_manifest.json"), "w", encoding="utf-8", newline="\n") as fh:
    json.dump(manifest, fh, indent=2)
    fh.write("\n")
print("TRIS", tris, "| dressed kennel:", dressed)
flat = {k: P.degenerate_count(ob) for k, ob in assets.items()}
print("DEGENERATE", {k: v for k, v in flat.items() if v} or "none")
assert not any(flat.values()), "zero-area triangles: Unreal would drop them and the counts would not match"

# ---- editable source (before the cat, before any render-only changes) ---------
blend_dir = os.path.join(HERE, "blend")
os.makedirs(blend_dir, exist_ok=True)
scn.camera = cams["hero_matched"][0]
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(blend_dir, "Pound_Kennel.blend"), compress=True)
print("SAVED", os.path.join(blend_dir, "Pound_Kennel.blend"))

# ---- FBX (only when asked) ---------------------------------------------------
if "--export" in _args():
    fbx_dir = os.path.join(OUT, "fbx")
    os.makedirs(fbx_dir, exist_ok=True)
    for akey, ob in assets.items():
        bpy.ops.object.select_all(action='DESELECT')
        ob.select_set(True)
        for hull in ucx.get(akey, []):           # the mesh's UCX_ boxes travel in the same file
            hull.select_set(True)
        bpy.context.view_layer.objects.active = ob
        # use_triangles: Blender's own triangulation goes out, so Unreal shades exactly what was rendered here
        bpy.ops.export_scene.fbx(filepath=os.path.join(fbx_dir, ob.name + ".fbx"), use_selection=True,
                                 object_types={'MESH'}, use_mesh_modifiers=True, mesh_smooth_type='FACE',
                                 use_triangles=True, add_leaf_bones=False, bake_anim=False,
                                 apply_scale_options='FBX_SCALE_UNITS')
        print("FBX", ob.name, "+ %d collision box(es)" % len(ucx.get(akey, [])))

# ---- previews ----------------------------------------------------------------
c_assets.hide_render = True                    # the originals sit at the origin for export only


def bring_cat(path, loc, heading_deg):
    """The real game cat, as a scale reference in the renders only."""
    before = set(bpy.data.objects)
    bpy.ops.import_scene.fbx(filepath=path)
    new = [o for o in bpy.data.objects if o not in before]
    scn.frame_set(1)
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    lo, hi = Vector((1e9,) * 3), Vector((-1e9,) * 3)
    for o in new:
        if o.type != 'MESH':
            continue
        ev = o.evaluated_get(dg)
        me = ev.to_mesh()
        for v in me.vertices:
            w = ev.matrix_world @ v.co
            lo = Vector((min(lo.x, w.x), min(lo.y, w.y), min(lo.z, w.z)))
            hi = Vector((max(hi.x, w.x), max(hi.y, w.y), max(hi.z, w.z)))
        ev.to_mesh_clear()
        fur = S._mat("Ref_Cat", (0.80, 0.36, 0.10), 0.85)
        o.data.materials.clear()
        o.data.materials.append(fur)
    print("CAT size (uu): %.1f x %.1f x %.1f" % tuple((hi - lo) / P.CM))
    pivot = bpy.data.objects.new("Ref_Cat_Pivot", None)
    scn.collection.objects.link(pivot)
    pivot.location = Vector(((lo.x + hi.x) / 2.0, (lo.y + hi.y) / 2.0, lo.z))
    bpy.context.view_layer.update()
    for o in new:
        if o.parent is None:
            mw = o.matrix_world.copy()
            o.parent = pivot
            o.matrix_parent_inverse = pivot.matrix_world.inverted()
            o.matrix_world = mw
    pivot.location = Vector(loc) * U
    pivot.rotation_euler = (0.0, 0.0, math.radians(heading_deg))
    return pivot


if CAT and os.path.exists(CAT):
    # the cat is real size: it stands a real distance in front of the bank, wherever that front is
    bring_cat(CAT, (right_x - real(26), front - real(112), 0.0), float(arg("--cat-heading", "200")))
    if "scale" in VIEWS:
        bring_cat(CAT, (SCALE_X0 + real(-165), real(-180), 0.0), 265.0)

for name, (cam, res, grp) in cams.items():
    if grp not in VIEWS or grp in ("raking", "silhouette"):
        continue
    S.render(scn, cam, os.path.join(PREV, name + ".png"), res)

if "raking" in VIEWS:
    key.hide_render, rake.hide_render = True, False
    S.render(scn, cams["raking_light"][0], os.path.join(PREV, "raking_light.png"), cams["raking_light"][1])
    key.hide_render, rake.hide_render = False, True

if "silhouette" in VIEWS:
    black = bpy.data.materials.new("Silhouette")
    black.use_nodes = True
    nt = black.node_tree
    nt.nodes.clear()
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs[0].default_value = (0, 0, 0, 1)
    nt.links.new(em.outputs[0], nt.nodes.new("ShaderNodeOutputMaterial").inputs[0])
    for o in c_studio.objects:
        if o.type == 'MESH':
            o.hide_render = True
    for n in scn.world.node_tree.nodes:
        if n.type == "BACKGROUND":
            n.inputs[0].default_value, n.inputs[1].default_value = (1, 1, 1, 1), 1.0
    bpy.context.view_layer.material_override = black
    scn.view_settings.view_transform = 'Standard'
    try:
        scn.view_settings.look = 'None'
    except Exception:                          # noqa: BLE001
        pass
    S.render(scn, cams["silhouette"][0], os.path.join(PREV, "silhouette.png"), cams["silhouette"][1])
print("DONE")
