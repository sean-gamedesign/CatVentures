# pound_lockdown.py: the first Lockdown milestone - the scale and the two sash gates in Cat Holding.  (2026-12-17)
#
# A layer on top of section 1 inside Pound_Facility, in its own zone (tag PoundGen + Zone_Lockdown). It only ADDS
# actors; nothing of another zone is touched, so every other zone still regenerates on its own, and this one does too:
#
#   import unreal; POUND_ZONES = ["Lockdown"]; exec(open(r"C:\Projects\CatVentures\Tools\Pound\unreal\pound_facility.py").read())
#   import unreal; exec(open(r"C:\Projects\CatVentures\Tools\Pound\unreal\pound_lockdown.py").read())      # the same, on its own
#
# WHAT IT PLACES (block coordinates of section 1: X east, Y south, the hall's north-west corner at (0, 0))
#   the scale ........ on the free floor east of the hall's south door, 2.5 m from it and in full view of it. Long
#                      side north-south; its junction box faces west, toward the door.
#   the gate ......... over the hall's south door, on the CORRIDOR face of the wall. Lifted by the scale.
#   the locked gate .. the same gate over the aisle's south door, with no scale: it stays shut.
#   the conduit ...... kit pipes from the scale's junction box across the floor and up the door jamb to the height of
#                      the gate's head box: the one visible hint that the two belong together. No collision.
#
# MILESTONE 2 (2026-12-17): the mechanism explained by what stands round it - a trolley bay and goods hatch for the
# staff ("design the facility for the humans who operate it; let the cats discover how to exploit it"):
#   the control housing .. at the top of the conduit's riser, where the line used to turn into the wall.
#   the indicators ....... three lamps (red shut, amber lifting, green caught: open for good): hall side on the conduit's
#                          riser, corridor side on the column beside the door, and a third by the locked aisle door,
#                          which stays red. All three hang LOW, their middle lamp 90 off the floor (Sean,
#                          2026-12-17): a person would mount them at eye level, but the play camera sits behind a cat,
#                          and the player has to see the lamps and the gap under the gate in one look.
#   the sign ............. a loaded trolley, on the column beside the door.
#   the floor paint ...... four corner marks round the scale and the same trolley in the approach lane north of it.
#   the ram .............. a hydraulic cylinder on the door's west jamb; its rod rides up with the gate's leaf.
# The conduit's pipes and elbows are the faded blue Sean chose from the comparison of 2026-12-17; its clips and the
# control housing stay neutral. POUND_CONDUIT = "neutral" or "teal" (a global set before the exec) builds one of the
# two he turned down, for a comparison.
#
# THE COUNTERWEIGHT (2026-12-21, a working prototype in plain blocks; ACatGateCounterweight moves it): what the catch
# looks like from the scale. The gate hangs on a travelling sheave, so its counterweight moves twice as far as the gate.
# With too little weight on the scale it hangs above a yellow stop, and the gap is what is missing; at the catch it rests
# on the stop, the stop gives way, and it goes down to its pad while the gate goes up. It stands in a guarded mast in
# front of the column west of the hatch: the camera on the scale looks along this wall, so what stands out from it reads.
#
# The loose props that weigh the scale down are section 1's own furnishings (Tools/Pound/loose_props.py,
# pound_catholding.py); this script places none.
#
# The numbers a player feels - how far one cat lifts the gate, how fast it moves - are the actors' own defaults
# (Source/CatVentures/Public/CatScaleGate.h); only what depends on the meshes is set here, from the manifest.

import json
import math
import os

import unreal

HOST = globals().get("POUND_HOST")
MAP_NAME = HOST["map"] if HOST else "Pound_Facility"
TAG, ZONE_TAG, FOLDER = "PoundGen", "Zone_Lockdown", "Pound/Lockdown"
EAS = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
LES = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
UES = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem)
EAL = unreal.EditorAssetLibrary

assert UES.get_game_world() is None, "stop PIE first"
if UES.get_editor_world().get_name() != MAP_NAME:
    dirty = unreal.EditorLoadingAndSavingUtils.get_dirty_map_packages()
    assert not dirty, "the open map has unsaved changes: %s" % [p.get_name() for p in dirty]
    assert LES.load_level("/Game/Maps/" + MAP_NAME), "could not open " + MAP_NAME
assert UES.get_editor_world().get_name() == MAP_NAME

UNDO = None
if not HOST:                                      # on its own: nothing of the run stays in the undo history (pound_facility.py, UNDO HISTORY)
    UNDO = unreal.ScopedEditorTransaction("Pound generator (not kept in the undo history)")
    UNDO.__enter__()

    def _undo_guard(_dt):
        UNDO.cancel()
        unreal.unregister_slate_post_tick_callback(_UNDO_HANDLE)

    _UNDO_HANDLE = unreal.register_slate_post_tick_callback(_undo_guard)

PROJECT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())
MANIFEST_DIR = os.path.join(PROJECT, "Tools", "Pound", "manifest")


def _manifest(name):
    with open(os.path.join(MANIFEST_DIR, name), "r", encoding="utf-8") as fh:
        return json.load(fh)


ARCH, UTIL, MECH = _manifest("arch_manifest.json"), _manifest("utility_manifest.json"), _manifest("mechanism_manifest.json")
M = {}
for man in (UTIL, MECH):
    for name, v in man["assets"].items():
        ob = unreal.load_object(None, "/Game/Pound/Meshes/%s.%s" % (name, name))
        assert ob, "missing mesh %s: import its kit first (pound_import.py)" % name
        M[v["key"]] = ob
SCALE_CLS = unreal.load_class(None, "/Script/CatVentures.CatScalePlate")
GATE_CLS = unreal.load_class(None, "/Script/CatVentures.CatSashGate")
LAMPS_CLS = unreal.load_class(None, "/Script/CatVentures.CatGateIndicator")
assert SCALE_CLS and GATE_CLS and LAMPS_CLS, "no ACatScalePlate / ACatSashGate / ACatGateIndicator class: build the C++ first"
CONDUIT = {"neutral": None, "teal": "MI_Pound_ConduitTeal", "blue": "MI_Pound_ConduitBlue"}[globals().get("POUND_CONDUIT", "blue")]
CONDUIT_MAT = unreal.load_object(None, "/Game/Pound/Materials/%s.%s" % (CONDUIT, CONDUIT)) if CONDUIT else None
assert CONDUIT_MAT or not CONDUIT, "missing %s: pound_import.materials(only=[...]) makes it" % CONDUIT

# ---------------------------------------------------------------- where (the same numbers as pound_catholding.py)
ORIGIN = (2 * 225.0, 9 * 225.0)                  # section 1's north-west corner on the facility grid
G = ARCH["grid"]["plan"]                         # 225
WN = ARCH["grid"]["wall_thickness"] / 2.0        # 15
HX, HY = 5 * G, 5 * G                            # the hall: 1125 x 1125
DOOR_HALL_X = G / 2 + G * 2                      # 562.5: the hall's south door (bay 2)
DOOR_AISLE_X = HX + G / 2                        # 1237.5: the aisle's south door
FACE_Y = HY + WN                                 # 1140: the corridor face of the south wall
SC = MECH["sockets"]["scale"]
GT = MECH["sockets"]["gate"]

# The scale: the free floor between the hall table (x up to 732), the linen trolley (y up to 814), the south table
# (x from 923) and the south rack (y from 1054). Turned 90: its long side runs north-south, its front faces west.
SCALE_X, SCALE_Y, SCALE_YAW = 827.0, 935.0, 90.0
assert SC["footprint"][1] <= 190.0 and SC["footprint"][0] <= 226.0, "the scale no longer fits its pocket: %s" % SC["footprint"]

PIPE_R, PIPE_LEG, PIPE_OFF = UTIL["pipe"]["radius"], UTIL["pipe"]["elbow_leg"], UTIL["pipe"]["off_wall"]
JAMB_X = DOOR_HALL_X + ARCH["grid"]["door_clear"][0] / 2.0 + 11.0     # 641: between the door's edge (630) and the column (652.5)
RISE_Y = HY - WN - PIPE_OFF                                            # 1094: a pipe's axis off the hall face of the wall
CONTROL_Z = 300.0                                                      # the control housing's underside: beside the top corner of the door
COL_X, COL_HALF = G * 3, ARCH["grid"]["column"] / 2.0                  # 675: the column between the door and the south rack | 22.5
# An indicator's underside: lamps at 74 / 90 / 106. Judged from the play camera (2026-12-17): in the hall anything
# from here to 20 higher reads beside the gap under the gate; in the corridor the wall behind the cat pushes the camera
# in close and low, and a stack 10 higher lost its top lamp off the top of the screen.
LAMPS_Z = float(globals().get("POUND_LAMPS_Z", 62.0))
SIGN_Z = 190.0                                                         # the sign's centre, at a person's eye level
IND, CTL = MECH["sockets"]["indicator"], MECH["sockets"]["control"]
assert abs(-CTL["gland_y"] - PIPE_OFF) < 0.01, "the control housing's gland is not on the riser's axis"


def _common(a, label):
    a.set_actor_label(label)
    a.set_folder_path(unreal.Name(FOLDER))
    a.set_editor_property("tags", [unreal.Name(TAG), unreal.Name(ZONE_TAG)])


def spawn(cls, x, y, z, yaw=0.0, pitch=0.0, roll=0.0):
    return EAS.spawn_actor_from_class(cls, unreal.Vector(ORIGIN[0] + x, ORIGIN[1] + y, z), unreal.Rotator(roll=roll, pitch=pitch, yaw=yaw))


def put(key, x, y, z, label, yaw=0.0, pitch=0.0, roll=0.0, scale=None):
    a = spawn(unreal.StaticMeshActor, x, y, z, yaw, pitch, roll)
    a.static_mesh_component.set_static_mesh(M[key])
    if scale:
        a.set_actor_scale3d(unreal.Vector(*scale))
    _common(a, label)
    return a


def _turn_to(x_dir, negz_dir=None):
    """The rotation that points a piece's +X along x_dir and, if given, its -Z along negz_dir. Quarter turns only:
    found by trying them, so no sign convention has to be remembered."""
    for roll in (0.0, 90.0, 180.0, 270.0):
        for pitch in (0.0, 90.0, -90.0):
            for yaw in (0.0, 90.0, 180.0, 270.0):
                r = unreal.Rotator(roll=roll, pitch=pitch, yaw=yaw)
                f, u = unreal.MathLibrary.get_forward_vector(r), unreal.MathLibrary.get_up_vector(r)
                if abs(f.x - x_dir[0]) + abs(f.y - x_dir[1]) + abs(f.z - x_dir[2]) > 0.01:
                    continue
                if negz_dir and abs(-u.x - negz_dir[0]) + abs(-u.y - negz_dir[1]) + abs(-u.z - negz_dir[2]) > 0.01:
                    continue
                return {"roll": roll, "pitch": pitch, "yaw": yaw}
    raise AssertionError("no quarter-turn rotation for %s / %s" % (x_dir, negz_dir))


# ---------------------------------------------------------------- wipe this zone
gone = 0
for a in EAS.get_all_level_actors():
    if unreal.Name(ZONE_TAG) in a.tags:
        EAS.destroy_actor(a)
        gone += 1
print("DELETED: %d %s actor(s)" % (gone, ZONE_TAG))

# ---------------------------------------------------------------- the scale
scale_a = spawn(SCALE_CLS, SCALE_X, SCALE_Y, 0.0, yaw=SCALE_YAW)
scale_a.get_editor_property("base").set_static_mesh(M["scale_base"])
scale_a.get_editor_property("deck").set_static_mesh(M["scale_deck"])
scale_a.set_editor_property("deck_size", unreal.Vector2D(SC["deck_size"][0], SC["deck_size"][1]))
scale_a.set_editor_property("deck_rest_height", SC["deck_rest_z"])
scale_a.set_editor_property("deck_travel", SC["deck_travel"])
_common(scale_a, "Lockdown_Scale")
scale_a.get_editor_property("deck").set_relative_location(unreal.Vector(0.0, 0.0, SC["deck_rest_z"]), False, False)   # as it rests, in the editor too

# ---------------------------------------------------------------- the gates (frame on the corridor face, front to the south)
def gate(x, label, plate, ram):
    a = spawn(GATE_CLS, x, FACE_Y, 0.0)
    a.get_editor_property("frame").set_static_mesh(M["sash_frame"])
    a.get_editor_property("leaf").set_static_mesh(M["sash_gate"])
    a.set_editor_property("max_lift", GT["max_lift"])
    if plate:
        a.set_editor_property("plate", plate)
    if ram:                                       # the rod and lift arm ride on the leaf; the barrel stands on the hall side
        a.get_editor_property("rod").set_static_mesh(M["ram_rod"])
        put("ram_barrel", x, FACE_Y, 0.0, label + "_ram_barrel")
    _common(a, label)
    return a


gate_a = gate(DOOR_HALL_X, "Lockdown_Gate_hall_south", scale_a, True)
locked_a = gate(DOOR_AISLE_X, "Lockdown_Gate_aisle_south_LOCKED", None, False)


# ---------------------------------------------------------------- the counterweight: a prototype made of blocks
CW_CLS = unreal.load_class(None, "/Script/CatVentures.CatGateCounterweight")
assert CW_CLS, "no ACatGateCounterweight class: build the C++ first"
SHAPES = {k: unreal.load_object(None, "/Engine/BasicShapes/%s.%s" % (k, k)) for k in ("Cube", "Cylinder")}
YEL, CHAR, STL, BRIGHT, DARK = "MI_Pound_SafetyYellow", "MI_Pound_Charcoal", "MI_Pound_Steel", "MI_Pound_BowlSteel", "MI_Pound_DarkGrey"
CW_X, CW_Y = DOOR_HALL_X - 112.0, HY - WN         # under the weight | the hall face of the wall. Local +X west, +Y out of the wall
CW_OUT = 40.0                                     # the plane of the weight and the ropes. The column behind stands out 17
STOP_TOP, PAD_TOP, WEIGHT_H, WEIGHT_W, WEIGHT_D = 100.0, 10.0, 46.0, 28.0, 24.0
HINGE_OUT, STOP_T = 21.5, 8.0                     # hanging, the stop fits between the column (17) and the weight (28)
MAST_W, MAST_IN, MAST_OUT, MAST_TOP = 38.0, 17.0, 57.0, 338.0      # under the two pipes that cross the wall at 339
HEAD_Z, HEAD_R, TRAV_R = 318.0, 13.75, 6.0
TRAV_E, TRAV_Z = 33.5, 164.0                      # the travelling sheave: over the ram, on its lift arm (shut). E = to the east
assert abs(TRAV_E - TRAV_R - 2.0 * HEAD_R) < 0.01, "the ropes between the two sheaves do not hang straight"
WEIGHT_Z = STOP_TOP + 2.0 * gate_a.get_editor_property("catch_height")      # with the gate shut


def _mat(name):
    ob = unreal.load_object(None, "/Game/Pound/Materials/%s.%s" % (name, name))
    assert ob, "missing material " + name
    return ob


cw_a = spawn(CW_CLS, CW_X, CW_Y, 0.0, yaw=180.0)
_common(cw_a, "Lockdown_Counterweight")
cw_a.set_editor_property("gate", gate_a)
for k, v in (("stop_top", STOP_TOP), ("pad_top", PAD_TOP), ("rope_top", HEAD_Z), ("rope_eye", WEIGHT_H + 6.0), ("head_sheave_radius", HEAD_R), ("gate_sheave_radius", TRAV_R)):
    cw_a.set_editor_property(k, v)
CW = {k: cw_a.get_editor_property(k) for k in ("guard", "weight", "stop", "head_sheave", "gate_sheave", "rope_weight", "rope_gate_down", "rope_gate_up")}
CW["guard"].set_box_extent(unreal.Vector(MAST_W / 2.0, (MAST_OUT - MAST_IN) / 2.0, MAST_TOP / 2.0))
for k, at in (("guard", (0.0, (MAST_IN + MAST_OUT) / 2.0, MAST_TOP / 2.0)), ("weight", (0.0, CW_OUT, WEIGHT_Z)), ("stop", (0.0, HINGE_OUT, STOP_TOP - STOP_T / 2.0)),
              ("head_sheave", (-HEAD_R, CW_OUT, HEAD_Z)), ("gate_sheave", (-TRAV_E, CW_OUT, TRAV_Z))):
    CW[k].set_relative_location(unreal.Vector(*at), False, False)
for k, x, z in (("rope_weight", 0.0, WEIGHT_Z + WEIGHT_H + 6.0), ("rope_gate_down", -2.0 * HEAD_R, TRAV_Z), ("rope_gate_up", -TRAV_E - TRAV_R, TRAV_Z)):
    CW[k].set_static_mesh(SHAPES["Cylinder"])
    CW[k].set_material(0, _mat(DARK))
    CW[k].set_relative_location(unreal.Vector(x, CW_OUT, (z + HEAD_Z) / 2.0), False, False)
    CW[k].set_relative_scale3d(unreal.Vector(0.02, 0.02, (HEAD_Z - z) / 100.0))


def block(label, x, y, z, size, mat, to=None, shape="Cube", roll=0.0):
    """A block with its centre at the counterweight's local (x, y, z), attached to a moving component if given. No collision."""
    a = spawn(unreal.StaticMeshActor, CW_X - x, CW_Y - y, z, yaw=180.0, roll=roll)
    c = a.static_mesh_component
    if to:
        c.set_mobility(unreal.ComponentMobility.MOVABLE)
    c.set_static_mesh(SHAPES[shape])
    c.set_material(0, _mat(mat))
    c.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
    a.set_actor_scale3d(unreal.Vector(*[v / 100.0 for v in size]))
    _common(a, "Lockdown_CW_" + label)
    if to:
        keep = unreal.AttachmentRule.KEEP_WORLD
        assert a.attach_to_component(to, "", keep, keep, keep, False), label
    return a


# the weight: a yellow block between two dark plates, its eye on top
for lab, z, h, m in (("weight_plate_low", 3.0, 6.0, CHAR), ("weight_block", WEIGHT_H / 2.0, WEIGHT_H - 12.0, YEL), ("weight_plate_top", WEIGHT_H - 3.0, 6.0, CHAR)):
    block(lab, 0.0, CW_OUT, WEIGHT_Z + z, (WEIGHT_W, WEIGHT_D, h), m, CW["weight"])
block("weight_eye", 0.0, CW_OUT, WEIGHT_Z + WEIGHT_H + 3.0, (9.0, 9.0, 8.0), BRIGHT, CW["weight"])
# the stop: a yellow shelf on a hinge pin between the mast's back posts
block("stop_shelf", 0.0, HINGE_OUT + 17.0, STOP_TOP - STOP_T / 2.0, (24.0, 34.0, STOP_T), YEL, CW["stop"])
block("stop_hinge", 0.0, HINGE_OUT, STOP_TOP - STOP_T / 2.0, (8.8, 8.8, 33.0), BRIGHT, CW["stop"], "Cylinder").set_actor_relative_rotation(unreal.Rotator(roll=0.0, pitch=90.0, yaw=0.0), False, False)
# the mast: four posts, two rails a cat cannot get between, the pad the weight lands on
for sx, side in ((1.0, "west"), (-1.0, "east")):
    for y, d in ((MAST_IN + 1.5, "back"), (MAST_OUT - 1.5, "front")):
        block("post_%s_%s" % (side, d), sx * (MAST_W / 2.0 - 1.5), y, MAST_TOP / 2.0, (3.0, 3.0, MAST_TOP), STL)
    for z in (24.0, 46.0):
        block("rail_%s_%d" % (side, z), sx * (MAST_W / 2.0 - 1.5), (MAST_IN + MAST_OUT) / 2.0, z, (2.0, MAST_OUT - MAST_IN - 4.0, 3.0), STL)
for z in (24.0, 46.0):
    block("rail_front_%d" % z, 0.0, MAST_OUT - 1.5, z, (MAST_W - 4.0, 2.0, 3.0), STL)
block("pad", 0.0, CW_OUT, PAD_TOP / 2.0, (WEIGHT_W + 3.0, WEIGHT_D + 4.0, PAD_TOP), CHAR)
# the head: two cheeks with the big sheave between them, and the reel that takes up the slack once the weight is down
HEAD_W = MAST_W / 2.0 + TRAV_E + TRAV_R + 5.0
for y, d in ((CW_OUT - 5.0, "back"), (CW_OUT + 5.0, "front")):
    block("head_cheek_" + d, MAST_W / 2.0 - HEAD_W / 2.0, y, HEAD_Z + 4.0, (HEAD_W, 2.0, 32.0), CHAR)
block("head_bracket", 0.0, (MAST_IN + CW_OUT) / 2.0 - 2.0, HEAD_Z + 12.0, (MAST_W - 6.0, CW_OUT - MAST_IN - 4.0, 12.0), CHAR)
block("head_reel", 8.0, CW_OUT + 9.0, HEAD_Z + 6.0, (18.0, 18.0, 7.0), STL, None, "Cylinder", 90.0)
for lab, comp, x, z, r in (("head_sheave", "head_sheave", -HEAD_R, HEAD_Z, HEAD_R), ("gate_sheave", "gate_sheave", -TRAV_E, TRAV_Z, TRAV_R)):
    block(lab, x, CW_OUT, z, (2.0 * r, 2.0 * r, 5.0), BRIGHT, CW[comp], "Cylinder", 90.0)
    block(lab + "_spoke", x, CW_OUT, z, (1.7 * r, 5.8, 0.3 * r), CHAR, CW[comp])
# the arm that carries the travelling sheave rides on the ram's rod
block("gate_sheave_arm", -TRAV_E, (9.0 + CW_OUT) / 2.0 - 2.0, TRAV_Z, (4.0, CW_OUT - 9.0, 5.0), CHAR, gate_a.get_editor_property("rod"))
n_cw = sum(1 for a in EAS.get_all_level_actors() if a.get_actor_label().startswith("Lockdown_CW_"))


# Tuned by eye in the hall's daylight (2026-12-17), against the class defaults of 5 / 12 / 0.3:
LAMP_SPILL = 1.4                                  # candelas. At 5 the lit lamp washed the rack beside it in its colour
LAMP_LIT, LAMP_DARK = 5.0, 0.08                   # a lens's glow lit and dark. At 12 the lit lens bleached to white; at 0.3 a dark green lens still looked on
# ---------------------------------------------------------------- the indicators: on a face that looks the way `yaw` says
def lamps(x, y, yaw, label, of_gate, z=LAMPS_Z):
    a = spawn(LAMPS_CLS, x, y, z, yaw=yaw)
    a.get_editor_property("housing").set_static_mesh(M["indicator_stack"])
    a.set_editor_property("gate", of_gate)
    a.set_editor_property("spill_intensity", LAMP_SPILL)
    a.set_editor_property("lit_glow", LAMP_LIT)
    a.set_editor_property("dark_glow", LAMP_DARK)
    # The spill light sits INSIDE the housing, behind its face: it has no shadows, so it still reaches the wall, the
    # pipe and the floor, but it cannot light the housing's own front or the two dark lenses (in front of the housing,
    # where the class puts it, it washed all three lenses in the lit one's colour).
    a.get_editor_property("spill").set_relative_location(unreal.Vector(0.0, 4.0, 28.0), False, False)
    _common(a, label)
    return a


NORTH, SOUTH = 180.0, 0.0                         # a wall piece's front is its +Y: yaw 180 turns it to face the hall
# Hall side: clamped to the conduit's riser, beside the gap the gate opens. On the column beside it the south rack
# hides it from the scale (seen in the editor, 2026-12-17); here the deck looks straight at it.
lamps(JAMB_X, RISE_Y - PIPE_R - 0.5, NORTH, "Lockdown_Lamps_hall", gate_a)
lamps(COL_X, HY + COL_HALF, SOUTH, "Lockdown_Lamps_corridor", gate_a)           # the same column's corridor face: for the cat that got out
AISLE_JAMB_X = DOOR_AISLE_X - ARCH["grid"]["door_clear"][0] / 2.0 - 11.0        # 1159: the strip of wall west of the aisle door
lamps(AISLE_JAMB_X, HY - WN, NORTH, "Lockdown_Lamps_aisle_LOCKED", locked_a)    # always red: this is how "shut" looks
put("sign_trolley", COL_X, HY - COL_HALF, SIGN_Z, "Lockdown_Sign_trolley", yaw=NORTH)

# ---------------------------------------------------------------- the floor paint
SX0, SX1 = SCALE_X - SC["footprint"][1] / 2.0, SCALE_X + SC["footprint"][1] / 2.0     # the scale as it lies (turned 90): 733..921
SY0, SY1 = SCALE_Y - SC["footprint"][0] / 2.0, SCALE_Y + SC["footprint"][0] / 2.0     # 827..1043
OUT = 8.0                                         # a corner mark's outer corner, this far outside the footprint's corner
for label, x, y, yaw in (("nw", SX0 - OUT, SY0 - OUT, 90.0), ("ne", SX1 + OUT, SY0 - OUT, 180.0),
                         ("se", SX1 + OUT, SY1 + OUT, 270.0), ("sw", SX0 - OUT, SY1 + OUT, 0.0)):
    put("floormark_corner", x, y, 0.0, "Lockdown_Paint_corner_" + label, yaw=yaw)
# the trolley, in the lane a cat comes down from the hall, between the hall table and the linen trolley; its top to the scale
put("floormark_trolley", 808.0, 772.0, 0.0, "Lockdown_Paint_trolley", yaw=180.0)

# ---------------------------------------------------------------- the conduit: scale -> floor -> door jamb -> control housing
# The junction box's stub leaves the scale's front, which faces west (yaw 90) and ends at x = SCALE_X + junction_y.
# The first pipe starts 5 back from there, over the stub, so the two read as one joint. The riser ends in the gland
# under the control housing; the line carries on through the wall to the gate inside it.
z_floor = PIPE_R
stub_x = SCALE_X + SC["junction_y"] + 5.0
riser_top = CONTROL_Z - 3.5
runs = [                                          # (label, from, to): straight pieces between the elbows' legs
    ("Conduit_floor_west", (stub_x, SCALE_Y, z_floor), (JAMB_X + PIPE_LEG, SCALE_Y, z_floor)),
    ("Conduit_floor_south", (JAMB_X, SCALE_Y + PIPE_LEG, z_floor), (JAMB_X, RISE_Y - PIPE_LEG, z_floor)),
    ("Conduit_riser", (JAMB_X, RISE_Y, z_floor + PIPE_LEG), (JAMB_X, RISE_Y, riser_top)),
]
conduit = []
for label, p0, p1 in runs:
    d = [p1[i] - p0[i] for i in range(3)]
    length = math.sqrt(sum(v * v for v in d))
    mid = [(p0[i] + p1[i]) / 2.0 for i in range(3)]
    conduit.append(put("pipe", mid[0], mid[1], mid[2], label, scale=(length / G, 1.0, 1.0), **_turn_to([v / length for v in d])))
elbows = [                                        # (label, corner, the way its +X leg points, the way its -Z leg points)
    ("Conduit_elbow_floor", (JAMB_X, SCALE_Y, z_floor), (1, 0, 0), (0, 1, 0)),
    ("Conduit_elbow_foot", (JAMB_X, RISE_Y, z_floor), (0, 0, 1), (0, -1, 0)),
]
for label, c, xd, zd in elbows:
    conduit.append(put("pipe_elbow", c[0], c[1], c[2], label, **_turn_to(xd, zd)))
if CONDUIT_MAT:                                   # the candidate colour: pipes and elbows only
    for a in conduit:
        a.static_mesh_component.set_material(0, CONDUIT_MAT)
put("control_housing", JAMB_X, HY - WN, CONTROL_Z, "Lockdown_Control_housing", yaw=NORTH)
assert LAMPS_Z - 20.0 > z_floor + PIPE_LEG, "no room for a clip under the hall-side indicator"
for k, z in enumerate((LAMPS_Z - 20.0, 215.0)):   # two clips hold the riser to the wall: under the indicator and well above it
    put("pipe_clip", JAMB_X, HY - WN, z, "Conduit_clip_%d" % k, yaw=180.0, pitch=90.0)
n_pipe = len(conduit) + 2

# ---------------------------------------------------------------- done
saved = "the host saves"
if not HOST:
    UNDO.cancel()
    saved = LES.save_current_level()
REPORT = "BUILT %s in %s: scale at (%.0f, %.0f) deck %s, gate over the hall's south door lifted by it (travel %.0f) with its ram, locked gate over the aisle's south door, 3 indicators (lamps from %.0f), sign, 5 floor marks, control housing, the counterweight (%d blocks; stop at %.0f), %d conduit pieces (%s) | saved %s" % (
    ZONE_TAG, MAP_NAME, SCALE_X, SCALE_Y, SC["deck_size"], GT["max_lift"], LAMPS_Z + IND["lens_z"][-1], n_cw, STOP_TOP, n_pipe, CONDUIT or "neutral", saved)
print(REPORT)
