# Pound_KitReview - the pound kit's review map and metrics rig.  (2026-12-15; native 1.5x since Phase 2 step 1)
#
# NOT a level. One lit hall that holds
#   * the kennel kit at its native scale (the pound is built at 1.5x - Sean, 2026-12-15) under the concept
#     lighting, in TWO ceiling bays: 900 (X 0..2700) and 675 (X 2700..5400);
#   * a metrics rig made of plain boxes, to play the provisional pound numbers before any more kit is modelled:
#       GAPS       a runway with landing pads 150..450 away, a drop long-jump and a level long-jump strip
#       CRAWL      openings 30..60 wide and 46..70 high, and three ducts (two straight, one with a bend)
#       CORRIDORS  135 / 180 / 225 / 270 wide between 450 walls (camera clearance; also chimneys)
#       ROOM 450   an ordinary-ceiling room behind a 135 x 307.5 door opening
#       CORNERS    a clean inside corner under that room's roof (450), and a 3-tier bank in the hall's corner
#       STEP       a 60 box in front of a 3-tier bank (its top is 10 beyond a grab from the floor)
#       REACH      pillars 170..340      THIN EDGE  ledges 5..30 thick at lips 150 and 190
#
# The room is a stand-in built from plain boxes; the modelled room kit is Phase 2 batch 1.
#
# Axes: X runs away from the window wall, Y runs from the reach-test wall to the kennel wall, Z up.
# (Unreal is left-handed: standing in the hall facing the kennels (+Y), +X is on your LEFT.)
#
# Run from the editor (VibeUE execute_python_code):
#   import unreal; exec(open(r"C:\Projects\CatVentures\Tools\Pound\unreal\pound_kitreview.py").read())
# It creates /Game/Maps/Pound_KitReview the first time, opens it if another map is open (refuses if that
# map has unsaved changes), and rebuilds everything it owns. Needs the kit imported first (pound_import.py).
#
# Options - set the variable before the exec line:
#   COMPARE_SCALES = True   the 1x / 1.5x / 2x comparison groups (the 2026-12-15 scale decision) stand on the
#                           900 bay's kennel wall instead of the native group. Built from the same meshes by
#                           actor scale, whatever scale the kit was built at. Re-run without it to go back.
#   KEEP_RIG = True         keep the lights, sky and post process as they are (hand-tuned lighting survives).
#
# Idempotent: every actor it spawns carries the tag PoundGen (geometry, signs, starts) or PoundRig
# (lights, sky, post process) and is deleted before the rebuild. Change a number here and re-run;
# do not hand-move generated actors.

import json
import math
import os

import unreal

MAP_NAME = "Pound_KitReview"
MAP_PATH = "/Game/Maps/" + MAP_NAME
TAG, RIG_TAG = "PoundGen", "PoundRig"
KEEP_RIG = bool(globals().get("KEEP_RIG", False))
COMPARE_SCALES = bool(globals().get("COMPARE_SCALES", False))

EAS = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
LES = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
UES = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem)
EAL = unreal.EditorAssetLibrary
MEL = unreal.MaterialEditingLibrary
AT = unreal.AssetToolsHelpers.get_asset_tools()

assert UES.get_game_world() is None, "stop PIE first"
if UES.get_editor_world().get_name() != MAP_NAME:
    dirty = unreal.EditorLoadingAndSavingUtils.get_dirty_map_packages()
    assert not dirty, "the open map has unsaved changes: %s" % [p.get_name() for p in dirty]
    if EAL.does_asset_exist(MAP_PATH):
        assert LES.load_level(MAP_PATH), "could not open " + MAP_PATH
    else:
        assert LES.new_level(MAP_PATH), "could not create " + MAP_PATH
        print("CREATED: %s" % MAP_PATH)
assert UES.get_editor_world().get_name() == MAP_NAME

PROJECT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())
with open(os.path.join(PROJECT, "Tools", "Pound", "manifest", "kit_manifest.json"), "r", encoding="utf-8") as fh:
    KIT = json.load(fh)
KIT_SCALE = float(KIT.get("world_scale", 2.0))    # the world scale the meshes were built at


def _asset(path):
    ob = unreal.load_object(None, "%s.%s" % (path, path.rsplit("/", 1)[1]))
    assert ob, "missing asset %s" % path
    return ob


CUBE = unreal.load_object(None, "/Engine/BasicShapes/Cube.Cube")
GM_CLS = unreal.load_class(None, "/Game/Core/GM_CatVentures.GM_CatVentures_C")
assert CUBE and GM_CLS
MESH = {v["key"]: _asset("/Game/Pound/Meshes/" + name) for name, v in KIT["assets"].items()}
assert "door_closed" in MESH, "the kit has no closed-door mesh: rebuild it (build_kennel.py) and import again"
MAT = {n: _asset("/Game/Pound/Materials/MI_Pound_" + n) for n in
       ("ReviewFloor", "ReviewWall", "ReviewCeiling", "ReviewTrim", "ReviewRig", "DarkGrey", "Charcoal", "WarmWhite")}

# ---------------------------------------------------------------- numbers (cm; the pound's provisional metrics)
GRID = 225.0                                     # two kennels wide = the 2-tier top = a real 1.5 m
ROOM_X, ROOM_Y = 5400.0, 2700.0                  # 24 x 12 grid cells
BAY_X = 2700.0                                   # the ceiling steps down here
CEIL_A, CEIL_B = 900.0, 675.0                    # the two hall heights under evaluation
WALL_T = 30.0

W, H, DEPTH = KIT["module"]["w"], KIT["module"]["h"], KIT["module"]["depth"]
PLINTH_H, CAP_H = KIT["module"]["plinth_h"], KIT["module"]["cap_h"]
SOCK = KIT["sockets_from_module_origin"]
TOP = lambda tiers: PLINTH_H + tiers * H + CAP_H   # noqa: E731 - standing surface of a bank

GROUP_GAP = 3.0                                  # between the banks of a group (the caps overhang 2.25)
GROUP_A_X = 1350.0                               # native group, 900 bay
GROUP_B_X = 3900.0                               # 3-tier bank, 675 bay
COMPARE = ((1.0, "1x", "REAL SIZE"), (1.5, "1.5x", "THE POUND'S SCALE"), (2.0, "2x", "THE TOWN MAPS' SCALE"))
GROUP_MARGIN = 330.0

WIN_SILL, WIN_HEAD = 135.0, 780.0                # window openings in the X = 0 wall
BAYS = ((150.0, 690.0), (810.0, 1350.0), (1470.0, 2010.0), (2130.0, 2580.0))
CLER_A = (450.0, 850.0)                          # clerestory sill / head in the kennel wall, 900 bay
CLER_B = (400.0, 625.0)                          # the same in the 675 bay
CLER_BAYS_A = tuple((120.0 + i * 645.0, 645.0 + i * 645.0) for i in range(4))
CLER_BAYS_B = tuple((2850.0 + i * 645.0, 3375.0 + i * 645.0) for i in range(4))

REACH = (170, 190, 210, 280, 300, 320, 340)      # pillar heights: a tap jump grabs to about 190, a held jump to about 312
REACH_X0, REACH_PITCH, REACH_SIZE = 1440.0, 174.0, 150.0
EDGE_T = (5, 10, 15, 20, 25, 30, None)           # ledge thickness; None = solid to the floor (the control)
EDGE_LIPS = (150.0, 190.0)                       # lip height on the +Y face and on the -Y face of the panel
EDGE_X0, EDGE_PITCH, EDGE_W, EDGE_D = 360.0, 140.0, 120.0, 60.0
EDGE_Y, EDGE_PANEL_T, EDGE_PANEL_H = 420.0, 20.0, 300.0

GAPS = (150, 200, 250, 300, 350, 400, 450)       # one lane each; arithmetic says 250 at a trot, about 400 at a sprint
GAP_X0, GAP_PITCH, GAP_PAD_W, GAP_PAD_D = 300.0, 240.0, 200.0, 250.0
GAP_Y0, GAP_Y1, GAP_H = 800.0, 1400.0, 100.0     # the runway: 600 deep for a run-up, 100 high (a tap jump gets back on)
STRIP_X0, STRIP_Y0, STRIP_Y1, STRIP_LEN = 2000.0, 1500.0, 1650.0, 700.0   # level long-jump strip on the floor

COR_W = (135.0, 180.0, 225.0, 270.0)             # corridor widths: the door, the card's camera minimum, the grid, wider
COR_X0, COR_Y0, COR_Y1, COR_H = 3000.0, 300.0, 1100.0, 450.0
CRAWL_Y0, CRAWL_Y1, CRAWL_H, CRAWL_X0, CRAWL_PITCH = 1500.0, 1650.0, 120.0, 3000.0, 150.0
CRAWL = ((45, 46), (45, 48), (45, 52), (45, 60), (45, 70), (30, 60), (32, 60), (36, 60), (45, 60), (60, 60))   # (wide, high)
DUCTS = ((4060.0, 45.0, 60.0), (4210.0, 75.0, 75.0))   # straight ducts: inner x0, inner width, inner height
DUCT_Y0, DUCT_Y1, DUCT_T = 300.0, 900.0, 10.0
BEND = (4380.0, 60.0, 60.0, 700.0, 4620.0)        # the duct with a bend: inner x0, width, height, turn at y, far end x
ROOM = (4725.0, 675.0, 450.0)                     # the 450 room: inner x0 (to ROOM_X), inner depth from Y = 0, ceiling
DOOR_W, DOOR_H = 135.0, 307.5

SPAWN_X, SPAWN_Y = 2790.0, 1180.0


# ---------------------------------------------------------------- helpers
def _common(a, label, folder, tag=TAG):
    a.set_actor_label(label)
    a.set_folder_path(unreal.Name(folder))
    a.set_editor_property("tags", [unreal.Name(tag)])


def box(label, folder, x0, x1, y0, y1, z0, z1, mat, shadow=True, collide=True, visible=True):
    assert x1 > x0 and y1 > y0 and z1 > z0, ("bad box", label)
    a = EAS.spawn_actor_from_class(unreal.StaticMeshActor,
                                   unreal.Vector((x0 + x1) / 2.0, (y0 + y1) / 2.0, (z0 + z1) / 2.0))
    c = a.static_mesh_component
    c.set_static_mesh(CUBE)
    c.set_material(0, mat)
    c.set_editor_property("cast_shadow", shadow)
    if not collide:
        c.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
    if not visible:
        c.set_visibility(False)
    a.set_actor_scale3d(unreal.Vector((x1 - x0) / 100.0, (y1 - y0) / 100.0, (z1 - z0) / 100.0))
    _common(a, label, folder)
    return a


def sign(label, folder, text, x, y, z, yaw, size=36.0, rgb=(20, 22, 26), flat=False):
    """Text facing the direction `yaw` points at (a TextRender's face is its +X).
    flat: lying on the floor. Its top then points along: yaw -90 -> +Y, 90 -> -Y, 180 -> +X, 0 -> -X."""
    a = EAS.spawn_actor_from_class(unreal.TextRenderActor, unreal.Vector(x, y, z),
                                   unreal.Rotator(roll=0.0, pitch=90.0 if flat else 0.0, yaw=yaw))
    t = a.text_render
    t.set_editor_property("text", text)
    t.set_editor_property("world_size", size)
    t.set_editor_property("horizontal_alignment", unreal.HorizTextAligment.EHTA_CENTER)
    t.set_editor_property("vertical_alignment", unreal.VerticalTextAligment.EVRTA_TEXT_CENTER)
    t.set_editor_property("text_render_color", unreal.Color(r=rgb[0], g=rgb[1], b=rgb[2], a=255))
    t.set_editor_property("cast_shadow", False)
    _common(a, label, folder)
    return a


WHITE = (235, 238, 242)


def zone(label, folder, text, x, y, yaw=-90.0, size=56.0, sub=None):
    """A title lying on the floor, and an optional smaller line under it."""
    sign(label, folder, text, x, y, 1.0, yaw, size=size, flat=True)
    if sub:
        dx, dy = {-90.0: (0.0, -1.0), 90.0: (0.0, 1.0), 180.0: (-1.0, 0.0), 0.0: (1.0, 0.0)}[yaw]
        sign(label + "_sub", folder, sub, x + dx * size * 0.95, y + dy * size * 0.95, 1.0, yaw, size=size * 0.42, rgb=(60, 64, 70), flat=True)


class Frame:
    """A placement frame for kit pieces: origin, yaw and uniform scale. Positions are given in the
    kit's own (Blender) axes - X right, front at -Y, Z up, in the kit's native cm - and converted here."""

    def __init__(self, x, y, z, yaw, scale=1.0):
        self.o, self.yaw, self.s = (x, y, z), yaw, scale
        self.c, self.sn = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))

    def world(self, p):
        lx, ly, lz = p[0] * self.s, -p[1] * self.s, p[2] * self.s        # the import flips Y
        return unreal.Vector(self.o[0] + lx * self.c - ly * self.sn, self.o[1] + lx * self.sn + ly * self.c, self.o[2] + lz)

    def place(self, key, p, label, folder, turn=0.0, flip=False):
        """turn: degrees about +Z in the kit's axes (an opening door is positive). flip: 180 about the depth axis."""
        rot = unreal.Rotator(roll=0.0, pitch=180.0 if flip else 0.0, yaw=self.yaw - turn)
        a = EAS.spawn_actor_from_class(unreal.StaticMeshActor, self.world(p), rot)
        a.static_mesh_component.set_static_mesh(MESH[key])
        a.set_actor_scale3d(unreal.Vector(self.s, self.s, self.s))
        _common(a, label, folder)
        return a


def bank(fr, name, folder, x0, cols, tiers, doors):
    """The same assembly as pound_kit.kennel.assemble_bank. doors[(col, tier)] = opening angle (0 = closed).
    A closed door is the Door_Closed mesh: the leaf plus an unseen plug, so a ledge grab cannot pass the bars."""
    fr.place("plinth%d" % cols, (x0, 0, 0), name + "_Plinth", folder)
    fr.place("cap%d" % cols, (x0, 0, PLINTH_H + tiers * H), name + "_Cap", folder)
    for c in range(1, cols):
        jx = x0 + (c - cols / 2.0) * W
        fr.place("junction_half", (jx, 0, PLINTH_H), "%s_Junction_c%d_plinth" % (name, c), folder)
        fr.place("junction_half", (jx, 0, PLINTH_H + tiers * H), "%s_Junction_c%d_cap" % (name, c), folder, flip=True)
        for t in range(1, tiers):
            fr.place("junction", (jx, 0, PLINTH_H + t * H), "%s_Junction_c%d_t%d" % (name, c, t), folder)
    for c in range(cols):
        cx = x0 + (c - (cols - 1) / 2.0) * W
        for t in range(tiers):
            tz = PLINTH_H + t * H
            tag = "%s_c%d_t%d" % (name, c, t)
            fr.place("shell", (cx, 0, tz), tag + "_Shell", folder)
            deg = doors.get((c, t), 0.0)
            d = fr.place("door" if deg else "door_closed",
                         (cx + SOCK["door_hinge"][0], SOCK["door_hinge"][1], tz + SOCK["door_hinge"][2]),
                         tag + ("_Door" if deg else "_DoorClosed"), folder, turn=deg)
            # you can see through bars: neither the leaf nor the plug may pull the camera in
            d.static_mesh_component.set_collision_response_to_channel(unreal.CollisionChannel.ECC_CAMERA,
                                                                      unreal.CollisionResponseType.ECR_IGNORE)
            fr.place("bed", (cx + SOCK["bed"][0], SOCK["bed"][1], tz + SOCK["bed"][2]), tag + "_Bed", folder)
            fr.place("bowl", (cx + SOCK["bowl"][0], SOCK["bowl"][1], tz + SOCK["bowl"][2]), tag + "_Bowl", folder)


# ---------------------------------------------------------------- wipe the previous build
TEMP_TAG = "PoundTemp"                            # capture stand-ins (pound_capture.py): never saved with the map
gone = {TAG: 0, RIG_TAG: 0, TEMP_TAG: 0}
for a in EAS.get_all_level_actors():
    for tg in (TAG, TEMP_TAG) if KEEP_RIG else (TAG, RIG_TAG, TEMP_TAG):
        if unreal.Name(tg) in a.tags:
            EAS.destroy_actor(a)
            gone[tg] += 1
            break
print("DELETED: %d %s + %d %s + %d %s actor(s)" % (gone[TAG], TAG, gone[RIG_TAG], RIG_TAG, gone[TEMP_TAG], TEMP_TAG))

# ---------------------------------------------------------------- the stand-in hall
SHELL = "Pound/Room"
# outside: a dark ground out to the horizon (a small one shows its edge as a black band through the windows)
box("Ground_Outside", SHELL, -300000, ROOM_X + 300000, -300000, ROOM_Y + 300000, -60, -WALL_T, MAT["ReviewTrim"], shadow=False)
box("Floor", SHELL, -WALL_T, ROOM_X + WALL_T, -WALL_T, ROOM_Y + WALL_T, -WALL_T, 0, MAT["ReviewFloor"])
box("Ceiling_900", SHELL, -WALL_T, BAY_X, -WALL_T, ROOM_Y + WALL_T, CEIL_A, CEIL_A + WALL_T, MAT["ReviewCeiling"])
box("Ceiling_675", SHELL, BAY_X, ROOM_X + WALL_T, -WALL_T, ROOM_Y + WALL_T, CEIL_B, CEIL_B + WALL_T, MAT["ReviewCeiling"])
box("Ceiling_Step", SHELL, BAY_X, BAY_X + WALL_T, -WALL_T, ROOM_Y + WALL_T, CEIL_B + WALL_T, CEIL_A + WALL_T, MAT["ReviewWall"])
box("Wall_ReachSide", SHELL, -WALL_T, ROOM_X + WALL_T, -WALL_T, 0, 0, CEIL_A, MAT["ReviewWall"])
box("Wall_Far", SHELL, ROOM_X, ROOM_X + WALL_T, 0, ROOM_Y, 0, CEIL_A, MAT["ReviewWall"])
WIN = "Pound/Room/Windows"


def window_wall(name, along_y, plane, a_from, a_to, bays, sill, head, across, up, ext=(0.0, 0.0)):
    """A wall with barred window bays. along_y: the wall runs along Y at X = plane (inner face, room on +X);
    otherwise it runs along X at Y = plane (inner face, room on -Y). It spans a_from..a_to along itself
    (ext lengthens its solid parts past each end, to close a corner). bays = [(start, end), ...]."""
    def wbox(label, a0, a1, d0, d1, z0, z1, mat, **kw):
        # a = along the wall, d = depth measured INTO the room from the wall's inner face (negative = in the wall)
        if along_y:
            box(label, WIN, plane + d0, plane + d1, a0, a1, z0, z1, mat, **kw)
        else:
            box(label, WIN, a0, a1, plane - d1, plane - d0, z0, z1, mat, **kw)
    lo, hi = a_from - ext[0], a_to + ext[1]
    wbox(name + "_Low", lo, hi, -WALL_T, 0, 0, sill, MAT["ReviewWall"])
    wbox(name + "_Head", lo, hi, -WALL_T, 0, head, CEIL_A, MAT["ReviewWall"])
    cuts = [lo] + [v for bay in bays for v in bay] + [hi]
    for i in range(0, len(cuts), 2):
        if cuts[i + 1] > cuts[i]:
            wbox("%s_Pier_%d" % (name, i // 2), cuts[i], cuts[i + 1], -WALL_T, 0, sill, head, MAT["ReviewWall"])
    for b, (a0, a1) in enumerate(bays):
        nm = "%s_Bay%d" % (name, b)
        for k in range(1, across):
            a = a0 + (a1 - a0) * k / across
            wbox("%s_BarV%d" % (nm, k), a - 4, a + 4, -20, -8, sill, head, MAT["ReviewTrim"])
        for k in range(1, up):
            z = sill + (head - sill) * k / up
            wbox("%s_BarH%d" % (nm, k), a0, a1, -20, -8, z - 4, z + 4, MAT["ReviewTrim"])
        wbox(nm + "_Sill", a0 - 10, a1 + 10, -WALL_T, 14, sill - 10, sill, MAT["ReviewTrim"])
        wbox(nm + "_FrameA", a0 - 10, a0, -WALL_T, 4, sill, head + 10, MAT["ReviewTrim"])
        wbox(nm + "_FrameB", a1, a1 + 10, -WALL_T, 4, sill, head + 10, MAT["ReviewTrim"])
        wbox(nm + "_FrameTop", a0, a1, -WALL_T, 4, head, head + 10, MAT["ReviewTrim"])
        # nothing leaves through the bars: an unseen pane closes each opening
        wbox(nm + "_Pane", a0, a1, -16, -12, sill, head, MAT["ReviewWall"], shadow=False, visible=False)


# side windows (X = 0): tall. Kennel wall (Y = ROOM_Y): a clerestory band above the banks in each bay -
# the sun comes over the kennels through it, as in the concept image.
window_wall("SideWin", True, 0.0, 0.0, ROOM_Y, BAYS, WIN_SILL, WIN_HEAD, 5, 5)
window_wall("Clerestory900", False, ROOM_Y, 0.0, BAY_X, CLER_BAYS_A, CLER_A[0], CLER_A[1], 5, 3, ext=(WALL_T, 0.0))
window_wall("Clerestory675", False, ROOM_Y, BAY_X, ROOM_X, CLER_BAYS_B, CLER_B[0], CLER_B[1], 5, 2, ext=(0.0, WALL_T))

# ---------------------------------------------------------------- the kennels
half = (2 * W + GROUP_GAP + W + GROUP_GAP + W) / 2.0        # half the width of a three-bank group, native
X_C = -half + W                                             # 3-tier, two columns  (kit X; +X is the window side)
X_B = X_C + W + GROUP_GAP + W / 2.0                         # 2-tier
X_A = X_B + W + GROUP_GAP                                   # 1-tier, nearest the windows
OPEN_C = {(1, 0): 84.0, (1, 1): 81.0, (1, 2): 24.0}        # the open column of a 3-tier bank, as in the reference


def group(gx, s, name, folder, note=""):
    """A 1-tier, a 2-tier and a 3-tier bank side by side, backs on the kennel wall, at scale s of the kit."""
    fr = Frame(gx, ROOM_Y, 0.0, 180.0, s)
    bank(fr, "K%s_A" % name, folder, X_A, 1, 1, {})
    bank(fr, "K%s_B" % name, folder, X_B, 1, 2, {(0, 0): 84.0})
    bank(fr, "K%s_C" % name, folder, X_C, 2, 3, OPEN_C)
    fr.place("figure", (-half - 150.0, -DEPTH - 60.0, 0.0), "Person_%s" % name, folder)
    fy = ROOM_Y - DEPTH * s - 250.0
    zone("Sign_%s" % name, folder, name, gx, fy, size=110.0,
         sub="tops  %d / %d / %d%s" % (round(TOP(1) * s), round(TOP(2) * s), round(TOP(3) * s), ("   -   " + note) if note else ""))
    return fr


groups = []
if COMPARE_SCALES:
    gx = 0.0
    for world, name, note in COMPARE:
        s = world / KIT_SCALE
        gx += GROUP_MARGIN + half * s
        group(gx, s, name, "Pound/Scale_%s" % name.replace(".", "_"), note)
        groups.append((name, gx, s))
        gx += half * s
else:
    fa = group(GROUP_A_X, 1.0, "Kit", "Pound/Kit_900bay", "ceiling 900")
    groups.append(("Kit (900 bay)", GROUP_A_X, 1.0))
    # STEP: the 3-tier top is 10 beyond a grab from the floor. From a 60 box (a carrier's height) it is in reach.
    sx = GROUP_A_X - (X_C - W / 2.0)                        # world X of the closed column's centre
    box("Step_60", "Pound/Rig_Step", sx - 40, sx + 40, ROOM_Y - DEPTH - 2.0 - 62.0, ROOM_Y - DEPTH - 2.0, 0, 60, MAT["ReviewRig"])
    sign("Step_60_label", "Pound/Rig_Step", "STEP 60", sx, ROOM_Y - DEPTH - 66.0, 30.0, -90.0, size=22.0, rgb=WHITE)

fb = Frame(GROUP_B_X, ROOM_Y, 0.0, 180.0, 1.0)
bank(fb, "K675_C", "Pound/Kit_675bay", 0.0, 2, 3, {(1, 1): 81.0})
fb.place("figure", (-W - 150.0, -DEPTH - 60.0, 0.0), "Person_675", "Pound/Kit_675bay")
zone("Sign_675", "Pound/Kit_675bay", "CEILING 675", GROUP_B_X, ROOM_Y - DEPTH - 250.0, size=80.0, sub="the same 3-tier bank (top %d) under the lower hall" % round(TOP(3)))
if not COMPARE_SCALES:                                      # the 1x comparison group stands where this sign lies
    zone("Sign_900", "Pound/Kit_900bay", "CEILING 900", 520.0, ROOM_Y - DEPTH - 250.0, size=80.0)
# CORNER BANK: a 3-tier bank with its side against the far wall - is the corner a wall-kick route to its top?
fc = Frame(ROOM_X - W / 2.0 - 2.5, ROOM_Y, 0.0, 180.0, 1.0)
bank(fc, "KCorner", "Pound/Rig_Corners", 0.0, 1, 3, {})
zone("Sign_CornerBank", "Pound/Rig_Corners", "CORNER BANK", ROOM_X - 330.0, ROOM_Y - DEPTH - 200.0, size=44.0,
     sub="top %d: can a kick off the side wall land on it?" % round(TOP(3)))

# ---------------------------------------------------------------- REACH TEST (wall Y = 0, faces +Y)
RT = "Pound/Rig_ReachTest"
for i, hgt in enumerate(REACH):
    x0 = REACH_X0 + i * REACH_PITCH
    box("Reach_%d" % hgt, RT, x0, x0 + REACH_SIZE, 0, REACH_SIZE, 0, hgt, MAT["ReviewRig"])
    sign("Reach_%d_label" % hgt, RT, "+%d" % hgt, x0 + REACH_SIZE / 2.0, REACH_SIZE + 1.0, min(hgt - 40.0, 150.0), 90.0, size=44.0, rgb=WHITE)
mid = REACH_X0 + (len(REACH) - 1) * REACH_PITCH / 2.0 + REACH_SIZE / 2.0
sign("Reach_title", RT, "REACH TEST", mid, 1.0, 470.0, 90.0, size=70.0)
sign("Reach_note", RT, "jump at the face and grab the top  -  170 to 210: tap jump   280 to 340: held jump", mid, 1.0, 410.0, 90.0, size=26.0)

# ---------------------------------------------------------------- THIN EDGE (free-standing panel, two faces)
TE = "Pound/Rig_ThinEdge"
EX1 = EDGE_X0 + EDGE_PITCH * len(EDGE_T)
box("Edge_Panel", TE, EDGE_X0, EX1, EDGE_Y - EDGE_PANEL_T / 2.0, EDGE_Y + EDGE_PANEL_T / 2.0, 0, EDGE_PANEL_H, MAT["ReviewTrim"])
for side, lip in zip((1.0, -1.0), EDGE_LIPS):
    face = EDGE_Y + side * EDGE_PANEL_T / 2.0
    ya, yb = sorted((face, face + side * EDGE_D))
    for k, t in enumerate(EDGE_T):
        xc = EDGE_X0 + EDGE_PITCH * (k + 0.5)
        nm = "solid" if t is None else str(t)
        box("Edge_%d_%s" % (lip, nm), TE, xc - EDGE_W / 2.0, xc + EDGE_W / 2.0, ya, yb,
            0 if t is None else lip - t, lip, MAT["ReviewRig"])
        sign("Edge_%d_%s_label" % (lip, nm), TE, nm, xc, face + side * 1.0, lip + 34.0, 90.0 * side, size=34.0, rgb=WHITE)
    # on the panel, not above it: text is visible from behind, mirrored
    sign("Edge_%d_title" % lip, TE, "THIN EDGE   lip %d   (number = ledge thickness)" % lip, (EDGE_X0 + EX1) / 2.0,
         face + side * 1.0, EDGE_PANEL_H - 24.0, 90.0 * side, size=26.0, rgb=WHITE)

# ---------------------------------------------------------------- GAPS: how far does the cat jump?
GP = "Pound/Rig_Gaps"
GAP_X1 = GAP_X0 + GAP_PITCH * len(GAPS)
box("Gap_Runway", GP, GAP_X0, GAP_X1, GAP_Y0, GAP_Y1, 0, GAP_H, MAT["ReviewRig"])
for i, g in enumerate(GAPS):
    xc = GAP_X0 + GAP_PITCH * (i + 0.5)
    box("Gap_%d_Pad" % g, GP, xc - GAP_PAD_W / 2.0, xc + GAP_PAD_W / 2.0, GAP_Y1 + g, GAP_Y1 + g + GAP_PAD_D, 0, GAP_H, MAT["ReviewRig"])
    sign("Gap_%d_label" % g, GP, str(g), xc, GAP_Y1 - 60.0, GAP_H + 1.0, -90.0, size=60.0, rgb=WHITE, flat=True)
    box("Gap_%d_Lane" % g, GP, xc - GAP_PITCH / 2.0 - 2.0, xc - GAP_PITCH / 2.0 + 2.0, GAP_Y0, GAP_Y1, GAP_H, GAP_H + 0.6,
        MAT["ReviewTrim"], shadow=False, collide=False)
zone("Gap_title", GP, "GAPS", (GAP_X0 + GAP_X1) / 2.0, GAP_Y0 - 70.0, size=70.0,
     sub="run up along the runway and jump to a pad  -  the number is the gap  -  everything is %d high" % GAP_H)
# drop long-jump: off the runway's +X end onto the floor
for d in range(50, 651, 50):
    x = GAP_X1 + d
    box("Drop_mark_%d" % d, GP, x - 1.5, x + 1.5, GAP_Y0 + 150.0, GAP_Y1 - 150.0, 0, 0.6, MAT["ReviewTrim"], shadow=False, collide=False)
    if d % 100 == 0:
        sign("Drop_num_%d" % d, GP, str(d), x, GAP_Y0 + 120.0, 1.0, 180.0, size=30.0, flat=True)
zone("Drop_title", GP, "LONG JUMP, DROP %d" % GAP_H, GAP_X1 + 330.0, GAP_Y1 - 100.0, yaw=180.0, size=32.0, sub="jump off this end of the runway")
# level long-jump: a strip on the floor
box("Strip_start", GP, STRIP_X0 - 3.0, STRIP_X0 + 3.0, STRIP_Y0, STRIP_Y1, 0, 0.6, MAT["Charcoal"], shadow=False, collide=False)
for d in range(50, int(STRIP_LEN) + 1, 50):
    x = STRIP_X0 + d
    box("Strip_mark_%d" % d, GP, x - 1.5, x + 1.5, STRIP_Y0, STRIP_Y1, 0, 0.6, MAT["ReviewTrim"], shadow=False, collide=False)
    if d % 100 == 0:
        sign("Strip_num_%d" % d, GP, str(d), x, STRIP_Y0 - 26.0, 1.0, 180.0, size=30.0, flat=True)
zone("Strip_title", GP, "LONG JUMP, LEVEL", STRIP_X0 + 350.0, STRIP_Y1 + 50.0, yaw=180.0, size=32.0, sub="jump from the dark line")

# ---------------------------------------------------------------- CORRIDORS: camera clearance, and chimneys
CO = "Pound/Rig_Corridors"
x = COR_X0
box("Cor_wall_0", CO, x, x + WALL_T, COR_Y0, COR_Y1, 0, COR_H, MAT["ReviewRig"])
x += WALL_T
for i, cw in enumerate(COR_W):
    zone("Cor_%d_label" % cw, CO, "%d" % cw, x + cw / 2.0, COR_Y1 + 70.0, yaw=90.0, size=54.0)
    x += cw
    box("Cor_wall_%d" % (i + 1), CO, x, x + WALL_T, COR_Y0, COR_Y1, 0, COR_H, MAT["ReviewRig"])
    x += WALL_T
COR_X1 = x
box("Cor_end", CO, COR_X0, COR_X1, COR_Y0 - WALL_T, COR_Y0, 0, COR_H, MAT["ReviewRig"])
zone("Cor_title", CO, "CORRIDORS", (COR_X0 + COR_X1) / 2.0, COR_Y1 + 190.0, yaw=90.0, size=60.0,
     sub="walk in, turn round, walk out  -  walls %d high  -  the number is the width" % COR_H)

# ---------------------------------------------------------------- CRAWL: openings, and ducts
CR = "Pound/Rig_Crawl"
edges = [CRAWL_X0]
for i, (cw, ch) in enumerate(CRAWL):
    xc = CRAWL_X0 + CRAWL_PITCH * (i + 0.5)
    a0, a1 = xc - cw / 2.0, xc + cw / 2.0
    box("Crawl_%d_pier" % i, CR, edges[-1], a0, CRAWL_Y0, CRAWL_Y1, 0, CRAWL_H, MAT["ReviewRig"])
    box("Crawl_%d_lintel" % i, CR, a0, a1, CRAWL_Y0, CRAWL_Y1, ch, CRAWL_H, MAT["ReviewRig"])
    edges.append(a1)
    for side, yaw in ((CRAWL_Y0 - 1.0, -90.0), (CRAWL_Y1 + 1.0, 90.0)):
        sign("Crawl_%d_label_%d" % (i, yaw), CR, "%d x %d" % (cw, ch), xc, side, CRAWL_H - 22.0, yaw, size=20.0, rgb=WHITE)
box("Crawl_last_pier", CR, edges[-1], CRAWL_X0 + CRAWL_PITCH * len(CRAWL), CRAWL_Y0, CRAWL_Y1, 0, CRAWL_H, MAT["ReviewRig"])
zone("Crawl_title", CR, "CRAWL", CRAWL_X0 + CRAWL_PITCH * len(CRAWL) / 2.0, CRAWL_Y0 - 70.0, size=60.0,
     sub="wide x high  -  the cat's body is 28 x 44  -  the wall is %d thick" % (CRAWL_Y1 - CRAWL_Y0))


def duct_run(name, x0, wid, hgt, y0, y1):
    """A straight duct along Y: two side walls and a roof on the hall floor. Open at both ends."""
    box(name + "_L", CR, x0 - DUCT_T, x0, y0, y1, 0, hgt + DUCT_T, MAT["ReviewRig"])
    box(name + "_R", CR, x0 + wid, x0 + wid + DUCT_T, y0, y1, 0, hgt + DUCT_T, MAT["ReviewRig"])
    box(name + "_Top", CR, x0, x0 + wid, y0, y1, hgt, hgt + DUCT_T, MAT["ReviewRig"])
    sign(name + "_label", CR, "%d x %d" % (wid, hgt), x0 + wid / 2.0, y1 + 40.0, 1.0, 90.0, size=24.0, flat=True)


for k, (dx0, dw, dh) in enumerate(DUCTS):
    duct_run("Duct_%d" % k, dx0, dw, dh, DUCT_Y0, DUCT_Y1)
bx0, bw, bh, by, bx1 = BEND
# the bend: along Y from DUCT_Y0 to the turn, then along +X to bx1
box("Bend_L", CR, bx0 - DUCT_T, bx0, DUCT_Y0, by + bw + DUCT_T, 0, bh + DUCT_T, MAT["ReviewRig"])
box("Bend_R", CR, bx0 + bw, bx0 + bw + DUCT_T, DUCT_Y0, by, 0, bh + DUCT_T, MAT["ReviewRig"])
box("Bend_Top_A", CR, bx0, bx0 + bw, DUCT_Y0, by + bw, bh, bh + DUCT_T, MAT["ReviewRig"])
box("Bend_Far", CR, bx0, bx1, by + bw, by + bw + DUCT_T, 0, bh + DUCT_T, MAT["ReviewRig"])
box("Bend_Near", CR, bx0 + bw + DUCT_T, bx1, by - DUCT_T, by, 0, bh + DUCT_T, MAT["ReviewRig"])
box("Bend_Top_B", CR, bx0 + bw, bx1, by, by + bw, bh, bh + DUCT_T, MAT["ReviewRig"])
sign("Bend_label", CR, "%d x %d, one bend" % (bw, bh), bx0 + bw / 2.0, DUCT_Y0 - 40.0, 1.0, 90.0, size=24.0, flat=True)
zone("Duct_title", CR, "DUCTS", 4250.0, DUCT_Y1 + 130.0, yaw=90.0, size=54.0, sub="go through - where does the camera end up?")

# ---------------------------------------------------------------- ROOM 450: an ordinary ceiling behind a door opening
RM = "Pound/Rig_Room450"
rx0, rd, rc = ROOM
dcx = (rx0 + ROOM_X) / 2.0
box("Room_wall_side", RM, rx0 - WALL_T, rx0, 0, rd + WALL_T, 0, rc, MAT["ReviewWall"])
box("Room_wall_front_a", RM, rx0, dcx - DOOR_W / 2.0, rd, rd + WALL_T, 0, rc, MAT["ReviewWall"])
box("Room_wall_front_b", RM, dcx + DOOR_W / 2.0, ROOM_X, rd, rd + WALL_T, 0, rc, MAT["ReviewWall"])
box("Room_wall_front_head", RM, dcx - DOOR_W / 2.0, dcx + DOOR_W / 2.0, rd, rd + WALL_T, DOOR_H, rc, MAT["ReviewWall"])
box("Room_roof", RM, rx0 - WALL_T, ROOM_X, 0, rd + WALL_T, rc, rc + WALL_T, MAT["ReviewCeiling"])
for nm, a0, a1 in (("jamb_a", dcx - DOOR_W / 2.0 - 8.0, dcx - DOOR_W / 2.0), ("jamb_b", dcx + DOOR_W / 2.0, dcx + DOOR_W / 2.0 + 8.0)):
    box("Room_door_" + nm, RM, a0, a1, rd - 4.0, rd + WALL_T + 4.0, 0, DOOR_H + 8.0, MAT["ReviewTrim"])
box("Room_door_head", RM, dcx - DOOR_W / 2.0, dcx + DOOR_W / 2.0, rd - 4.0, rd + WALL_T + 4.0, DOOR_H, DOOR_H + 8.0, MAT["ReviewTrim"])
zone("Room_title", RM, "ROOM, CEILING %d" % rc, dcx, rd + 150.0, yaw=90.0, size=44.0, sub="door opening %d x %s" % (DOOR_W, DOOR_H))
# CORNER: the room's outer wall meets the hall wall. Nothing else reaches its roof.
zone("Corner_title", "Pound/Rig_Corners", "CORNER", rx0 - 190.0, 250.0, yaw=90.0, size=54.0,
     sub="can the cat kick its way up this corner onto the roof (%d)?" % rc)

# ---------------------------------------------------------------- spawns: between the bays, facing the kennels
SP = "Pound/Spawns"
for i, (dx, dy) in enumerate(((0, 0), (90, 0), (-90, 0), (0, -90))):
    a = EAS.spawn_actor_from_class(unreal.PlayerStart, unreal.Vector(SPAWN_X + dx, SPAWN_Y + dy, 60.0),
                                   unreal.Rotator(roll=0.0, pitch=0.0, yaw=90.0))
    _common(a, "PlayerStart_%d" % (i + 1), SP)

# ---------------------------------------------------------------- lighting rig: the concept image's conditions
# Low warm sun over the kennel wall through the clerestory, long bar shadows across the tiles, cool sky
# fill, kennel fronts in soft bounce, neutral ceiling panels. Exposure is locked so the hall reads the
# same from every spot and in every capture.
SUN_ELEV, SUN_YAW, SUN_LUX = 40.0, -73.0, 11.0   # travels over the kennel wall into the room, drifting off the side windows
SKY_INTENSITY = 3.0
LAMP_CD, LAMP_K = 80.0, 5800.0                   # neutral: warm lamps turned every white in the room sepia
EXPOSURE_EV = 0.7                                # whites sit just under clipping, so the sun patches keep their colour
# Lumen's final gather at 2 instead of 1: at 1 the inside of a kennel seen through bars speckles for
# about a second every time the view changes (compared 2026-12-15). Provisional (Sean): permanent
# settings come once a furnished room exists and has been run on weaker hardware.
LUMEN_GATHER_QUALITY = 2.0
if not KEEP_RIG:
    RIG = "Pound/Lighting"
    sun = EAS.spawn_actor_from_class(unreal.DirectionalLight, unreal.Vector(-600, 600, 1400),
                                     unreal.Rotator(roll=0.0, pitch=-SUN_ELEV, yaw=SUN_YAW))
    sc = sun.get_component_by_class(unreal.DirectionalLightComponent)
    sc.set_mobility(unreal.ComponentMobility.MOVABLE)
    sc.set_intensity(SUN_LUX)
    sc.set_light_color(unreal.LinearColor(1.0, 0.85, 0.66, 1.0))      # warm sun, neutral fill: cream stripes, grey shade
    sc.set_editor_property("light_source_angle", 1.4)
    _common(sun, "Sun", RIG, RIG_TAG)
    _common(EAS.spawn_actor_from_class(unreal.SkyAtmosphere, unreal.Vector(0, 0, 0)), "SkyAtmosphere", RIG, RIG_TAG)
    sky = EAS.spawn_actor_from_class(unreal.SkyLight, unreal.Vector(ROOM_X / 2.0, ROOM_Y / 2.0, 1300))
    kc = sky.get_component_by_class(unreal.SkyLightComponent)
    kc.set_mobility(unreal.ComponentMobility.MOVABLE)
    kc.set_editor_property("real_time_capture", True)
    kc.set_intensity(SKY_INTENSITY)
    _common(sky, "SkyLight", RIG, RIG_TAG)

    lamp_mat_path = "/Game/Pound/Materials/M_Pound_ReviewLamp"
    if EAL.does_asset_exist(lamp_mat_path):
        lamp_mat = _asset(lamp_mat_path)
    else:
        lamp_mat = AT.create_asset("M_Pound_ReviewLamp", "/Game/Pound/Materials", unreal.Material, unreal.MaterialFactoryNew())
        lamp_mat.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT)
        e = MEL.create_material_expression(lamp_mat, unreal.MaterialExpressionConstant3Vector, -400, 0)
        e.set_editor_property("constant", unreal.LinearColor(4.0, 3.5, 2.8, 1.0))
        MEL.connect_material_property(e, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
        MEL.recompile_material(lamp_mat)
        EAL.save_loaded_asset(lamp_mat, False)
        print("CREATED: %s" % lamp_mat_path)

    def lamp(n, lx, ly, ceil, cd, w=260.0, h=68.0, radius=1700.0):
        p = box("Lamp_%d_Panel" % n, RIG, lx - w / 2.0, lx + w / 2.0, ly - h / 2.0, ly + h / 2.0, ceil - 8, ceil, lamp_mat, shadow=False, collide=False)
        p.set_editor_property("tags", [unreal.Name(RIG_TAG)])
        r = EAS.spawn_actor_from_class(unreal.RectLight, unreal.Vector(lx, ly, ceil - 14.0), unreal.Rotator(roll=0.0, pitch=-90.0, yaw=0.0))
        rc_ = r.get_component_by_class(unreal.RectLightComponent)
        rc_.set_mobility(unreal.ComponentMobility.MOVABLE)
        rc_.set_editor_property("intensity_units", unreal.LightUnits.CANDELAS)
        rc_.set_intensity(cd)
        rc_.set_editor_property("source_width", w)
        rc_.set_editor_property("source_height", h)
        rc_.set_editor_property("barn_door_angle", 88.0)
        rc_.set_attenuation_radius(radius)
        rc_.set_editor_property("use_temperature", True)
        rc_.set_editor_property("temperature", LAMP_K)
        _common(r, "Lamp_%d" % n, RIG, RIG_TAG)

    n = 0
    for lx in (540.0, 1350.0, 2160.0):                       # the 900 bay
        for ly in (720.0, 1880.0):
            n += 1
            lamp(n, lx, ly, CEIL_A, LAMP_CD)
    for lx in (3240.0, 4050.0, 4860.0):                      # the 675 bay: nearer the floor, so dimmer for the same light on it
        for ly in (980.0, 1880.0):
            n += 1
            lamp(n, lx, ly, CEIL_B, LAMP_CD * (CEIL_B / CEIL_A) ** 2)
    n += 1
    lamp(n, dcx, rd / 2.0, rc, 14.0, w=120.0, h=40.0, radius=900.0)   # inside the 450 room

    ppv = EAS.spawn_actor_from_class(unreal.PostProcessVolume, unreal.Vector(ROOM_X / 2.0, ROOM_Y / 2.0, 300))
    ppv.set_editor_property("unbound", True)
    st = ppv.get_editor_property("settings")
    for k, v in (("auto_exposure_method", unreal.AutoExposureMethod.AEM_HISTOGRAM),
                 ("auto_exposure_min_brightness", EXPOSURE_EV), ("auto_exposure_max_brightness", EXPOSURE_EV),
                 ("auto_exposure_bias", 0.0), ("vignette_intensity", 0.25), ("bloom_intensity", 0.35),
                 ("lumen_final_gather_quality", LUMEN_GATHER_QUALITY)):
        st.set_editor_property("override_" + k, True)
        st.set_editor_property(k, v)
    ppv.set_editor_property("settings", st)
    _common(ppv, "PostProcess_LockedExposure", RIG, RIG_TAG)
    print("CREATED: lighting rig (sun %.0f deg / %.1f lux, sky, %d lamps, exposure EV %.1f)" % (SUN_ELEV, SUN_LUX, n, EXPOSURE_EV))

# ---------------------------------------------------------------- world settings + save
ws = UES.get_editor_world().get_world_settings()
ws.modify(True)
ws.set_editor_property("default_game_mode", GM_CLS)
saved = LES.save_current_level()
acts = EAS.get_all_level_actors()
print("KIT: built at %.2fx | module %.1f x %.1f x %.1f | tops %.1f / %.1f / %.1f" % (KIT_SCALE, W, H, DEPTH, TOP(1), TOP(2), TOP(3)))
print("GROUPS: %s%s" % (", ".join("%s at X %.0f (scale %.3f)" % g for g in groups), "   [SCALE COMPARISON]" if COMPARE_SCALES else ""))
print("BUILT: %d %s + %d %s actor(s) in %s | saved %s" % (
    len([a for a in acts if unreal.Name(TAG) in a.tags]), TAG,
    len([a for a in acts if unreal.Name(RIG_TAG) in a.tags]), RIG_TAG, MAP_NAME, saved))
