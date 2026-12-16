# Proto_PoundBlock — the pound CELL BLOCK graybox (2026-12-13, branch proto/power-cord).
#
# The second, more complex power-cord room, built from Sean's concept image
# (Docs/Gemini_Generated_Image_mm2k41mm2k41mm2k.jpeg) as a test bench for its ideas with today's
# cat. Plan: Docs/match-destruction.md -> "Power-cord prototype" (the NEXT paragraph).
# Proto_PowerCord stays as the simple baseline. No C++ is needed for this level.
#
#   Room 1260 x 2160 (7 x 12 grid modules), long axis +Y. Cage rows two high (tops 360) along both
#   long walls, a 900 aisle between them. Spawns in two open cages at the south end.
#   THE PANEL: both sockets side by side on the west wall, in a 540 gap in the west cage row, above
#   a platform 100 high. Three ways up, side by side: a ramp, 50-high pallet steps, a 90 crate.
#   PLUG A: on the floor at the south wall — the long carry up the aisle.
#   PLUG B: with its wall box on TOP of the east cage row at the north end — get up there unladen
#   (the 180 crate, then the row top) and knock or carry it down.
#   THE GATE: in the north wall, with a short exit corridor beyond it.
#
# Why the panel is NOT at the far end by the gate: each cord is sized to reach its far socket with
# 15% to spare, and the leash only fires past that. With the panel at the far end, everything else
# in the room is nearer than the panel and the leash can never fire (the first room's miss). Here
# the stretch in front of the gate is beyond plug A's cord and the south end is beyond plug B's.
#
# Run from the editor (VibeUE execute_python_code) with Proto_PoundBlock OPEN:
#   import unreal; exec(open(r"C:\Projects\CatVentures\Tools\Blockout\proto_poundblock.py").read())
# The map itself was made once with LevelEditorSubsystem.new_level("/Game/Maps/Proto_PoundBlock").
#
# Idempotent: every actor it spawns carries the actor tag PBGen and is deleted before a rebuild.
# The lighting rig (folder PoundBlock/Rig, untagged) is made once if the map has no sun, and left
# alone after that. Change a number here and re-run; don't hand-move generated actors.

import math
import unreal

MAP_NAME = "Proto_PoundBlock"
TAG = "PBGen"

EAS = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
LES = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
UES = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem)

assert UES.get_editor_world().get_name() == MAP_NAME, "open %s first" % MAP_NAME
assert UES.get_game_world() is None, "stop PIE first"

CUBE = unreal.load_object(None, "/Engine/BasicShapes/Cube.Cube")
CABLE_CLS = unreal.load_class(None, "/Script/CatVentures.CatPowerCable")
SOCKET_CLS = unreal.load_class(None, "/Script/CatVentures.CatPowerSocket")
GATE_CLS = unreal.load_class(None, "/Script/CatVentures.CatPowerGate")
GM_CLS = unreal.load_class(None, "/Game/Core/GM_CatVentures.GM_CatVentures_C")
assert CUBE and CABLE_CLS and SOCKET_CLS and GATE_CLS and GM_CLS, "an asset or class failed to load"

# ---------------------------------------------------------------- metrics (Docs/world-metrics.md)
GRID = 180
ROOM_X, ROOM_Y = 7 * GRID, 12 * GRID      # 1260 x 2160
WALL_T, FLOOR_T = 30, 30
# NOT the 600 ceiling. A cat standing on a 360 cage top reaches lips up to ~300 above it (the
# held-jump mantle band), so a 600 wall top would be a way out of the map. 900 is on the 180 ladder.
WALL_H = 900

CAGE_D = GRID                              # depth of a cage row
CAGE_H = GRID                              # one cage; the rows are two high
ROW_TOP = 2 * CAGE_H                       # 360
AISLE_X0, AISLE_X1 = CAGE_D, ROOM_X - CAGE_D          # 180 .. 1080 — the 900 aisle
SPAWN_CAGE_Y = 2 * GRID                    # the open cage at the south end of each row: 360 wide

DOOR_W, DOOR_H = 180, 360                  # the door opening the gate fills
DOOR_X0 = (ROOM_X - DOOR_W) / 2.0          # 540
DOOR_X1 = DOOR_X0 + DOOR_W                 # 720
NORTH_Y0, NORTH_Y1 = ROOM_Y, ROOM_Y + WALL_T          # the wall the gate is in: 2160 .. 2190
EXIT_W, EXIT_L = 360, 720                  # the exit corridor beyond the gate
EXIT_X0 = (ROOM_X - EXIT_W) / 2.0          # 450
EXIT_X1 = EXIT_X0 + EXIT_W                 # 810
EXIT_Y0, EXIT_Y1 = NORTH_Y1, NORTH_Y1 + EXIT_L        # 2190 .. 2910

# The panel bay: a 3-module gap in the west cage row, about two-thirds of the way up the room.
BAY_Y0, BAY_Y1 = 6 * GRID, 9 * GRID        # 1080 .. 1620
PLAT_H = 100                               # the platform (the card's bed height)
PLAT_D = 270                               # out from the west wall: the bay's 180 + 90 into the aisle.
                                           # Deep enough that a plug outside the platform is > SnapRadius
                                           # (90) from a socket whatever its height — the climb is required.
SOCKET_Z = 40                              # mouth height above the platform top (as in Proto_PowerCord)
SOCKET_DEPTH = 40                          # ACatPowerSocket.HousingSize.X
SOCKET_Y = (BAY_Y0 + 210, BAY_Y0 + 330)    # 1290 / 1410 — side by side, centred on the bay

LANE = GRID                                # three ways up, one lane each, south to north
RAMP_RUN = 270                             # rise 100 over 270 = 20.3 deg (the cat's walkable limit is 44.8)
STEP_H, STEP_D = 50, 120                   # one 50-high pallet in front of the 100 platform = two 50 risers.
                                           # PrimeCatBase MaxStepHeight is 10, so each riser is a hop.
CRATE_H, CRATE_D = 90, 90                  # the hop: crate top 90, then a 10 step onto the platform

CLIMB_Y0 = 9 * GRID                        # the 180 crate against the east row: floor -> 180 -> row top 360
CORD_SPARE = 1.15                          # cord = distance from the wall box to its FAR socket x this
ROPE_CM_PER_SEGMENT = 36.0                 # Proto_PowerCord's cord: 1000 cm in 28 segments, 4 solver iterations

# ---------------------------------------------------------------- helpers
def _common(a, label, folder, tags=(), generated=True):
    a.set_actor_label(label)
    a.set_folder_path(unreal.Name(folder))
    a.set_editor_property("tags", ([unreal.Name(TAG)] if generated else []) + [unreal.Name(t) for t in tags])

def box(label, folder, x0, x1, y0, y1, z0, z1, shadow=True):
    assert x1 > x0 and y1 > y0 and z1 > z0, ("bad box", label, x0, x1, y0, y1, z0, z1)
    a = EAS.spawn_actor_from_class(unreal.StaticMeshActor,
                                   unreal.Vector((x0 + x1) / 2.0, (y0 + y1) / 2.0, (z0 + z1) / 2.0))
    smc = a.static_mesh_component
    smc.set_static_mesh(CUBE)
    smc.set_editor_property("cast_shadow", shadow)
    a.set_actor_scale3d(unreal.Vector((x1 - x0) / 100.0, (y1 - y0) / 100.0, (z1 - z0) / 100.0))
    _common(a, label, folder)
    return a

def ramp_west(label, folder, x_foot, x_top, y0, y1, rise, thick=100.0):
    # A ramp whose top face runs from (x_foot, z 0) up to (x_top, z rise), rising toward -X. It is a
    # thick tilted box, not a plank: its body fills the wedge underneath (needs thick >= run*sin),
    # so nothing — cat, plug or cord — gets under it.
    run = float(x_foot - x_top)
    theta = math.atan2(rise, run)
    assert thick >= run * math.sin(theta), "ramp too thin to fill the wedge under it"
    nx, nz = math.sin(theta), math.cos(theta)              # the top face's up-normal
    cx = (x_foot + x_top) / 2.0 - nx * thick / 2.0
    cz = rise / 2.0 - nz * thick / 2.0
    # pitch is nose-up positive; -theta tilts local +X down toward the foot, local +Z onto the normal
    a = EAS.spawn_actor_from_class(unreal.StaticMeshActor, unreal.Vector(cx, (y0 + y1) / 2.0, cz),
                                   unreal.Rotator(roll=0.0, pitch=-math.degrees(theta), yaw=0.0))
    a.static_mesh_component.set_static_mesh(CUBE)
    a.set_actor_scale3d(unreal.Vector(math.hypot(run, rise) / 100.0, (y1 - y0) / 100.0, thick / 100.0))
    _common(a, label, folder)
    return a

def tag(text, folder, x, y, z, yaw, size=26, color=(255, 255, 255)):
    # A TextRenderActor reads from the side its +X points at: yaw -90 faces -Y (seen looking north),
    # yaw 0 faces +X (seen from the aisle looking at the west wall).
    a = EAS.spawn_actor_from_class(unreal.TextRenderActor, unreal.Vector(x, y, z),
                                   unreal.Rotator(roll=0.0, pitch=0.0, yaw=float(yaw)))
    tr = a.text_render
    tr.set_editor_property("text", unreal.Text(text))
    tr.set_editor_property("world_size", float(size))
    tr.set_editor_property("horizontal_alignment", unreal.HorizTextAligment.EHTA_CENTER)
    tr.set_editor_property("vertical_alignment", unreal.VerticalTextAligment.EVRTA_TEXT_BOTTOM)
    tr.set_editor_property("text_render_color", unreal.Color(r=color[0], g=color[1], b=color[2], a=255))
    _common(a, "Tag_" + text.replace(" ", "_")[:40], folder)
    return a

def place(cls, label, folder, x, y, z, yaw):
    a = EAS.spawn_actor_from_class(cls, unreal.Vector(x, y, z), unreal.Rotator(roll=0.0, pitch=0.0, yaw=float(yaw)))
    assert a, "spawn failed: %s" % label
    _common(a, label, folder)
    return a

def dist(a, b):
    return math.sqrt(sum((a[i] - b[i]) ** 2 for i in range(3)))

def cable(label, folder, x, y, z, yaw, mouths):
    # ACatPowerCable: origin = the foot of the wall box, +X into the room; the cord leaves the box
    # at AnchorOffset (48, 0, 40) and the leash measures straight from there to the plug.
    c = place(CABLE_CLS, label, folder, x, y, z, yaw)
    off = c.get_editor_property("anchor_offset")
    r = math.radians(yaw)
    anchor = (x + off.x * math.cos(r) - off.y * math.sin(r), y + off.x * math.sin(r) + off.y * math.cos(r), z + off.z)
    far = max(dist(anchor, m) for m in mouths)
    cord = int(round(far * CORD_SPARE / 10.0)) * 10
    c.set_editor_property("cord_length", float(cord))
    # Keep the first room's cord, per metre: the same segment length and the same solver iterations
    # per segment. (The component's own 28 segments would be 60 cm each on these cords.)
    rope = c.get_component_by_class(unreal.CableComponent)
    segs = max(28, int(round(cord / ROPE_CM_PER_SEGMENT)))
    rope.modify(True)
    rope.set_editor_property("num_segments", segs)
    rope.set_editor_property("solver_iterations", int(round(4.0 * segs / 28.0)))
    print("CORD: %s anchor (%.0f, %.0f, %.0f) | far socket %.0f cm | cord %d | %d segments"
          % (label, anchor[0], anchor[1], anchor[2], far, cord, segs))
    return c, anchor, cord

# ---------------------------------------------------------------- lighting rig (made once, never wiped)
if not [a for a in EAS.get_all_level_actors() if isinstance(a, unreal.DirectionalLight)]:
    RIG = "PoundBlock/Rig"
    # Proto_PowerCord's rig. The sun comes from the south-east: it lights the west wall (the panel)
    # and the cats' way north; the tall south wall shades the spawn end.
    sun = EAS.spawn_actor_from_class(unreal.DirectionalLight, unreal.Vector(ROOM_X / 2.0, ROOM_Y / 2.0, 1500),
                                     unreal.Rotator(roll=0.0, pitch=-62.0, yaw=110.0))
    sc = sun.get_component_by_class(unreal.DirectionalLightComponent)
    sc.set_mobility(unreal.ComponentMobility.MOVABLE)
    sc.set_intensity(6.0)
    _common(sun, "Sun", RIG, generated=False)
    _common(EAS.spawn_actor_from_class(unreal.SkyAtmosphere, unreal.Vector(0, 0, 0)), "SkyAtmosphere", RIG, generated=False)
    sky = EAS.spawn_actor_from_class(unreal.SkyLight, unreal.Vector(ROOM_X / 2.0, ROOM_Y / 2.0, 1200))
    kc = sky.get_component_by_class(unreal.SkyLightComponent)
    kc.set_mobility(unreal.ComponentMobility.MOVABLE)
    kc.set_editor_property("real_time_capture", True)
    _common(sky, "SkyLight", RIG, generated=False)
    print("CREATED: lighting rig (sun, sky atmosphere, sky light)")

# ---------------------------------------------------------------- wipe the previous build
removed = 0
for a in EAS.get_all_level_actors():
    if unreal.Name(TAG) in a.tags:
        EAS.destroy_actor(a)
        removed += 1
print("DELETED: %d %s actor(s)" % (removed, TAG))

# ---------------------------------------------------------------- shell
SHELL = "PoundBlock/Shell"
X0, X1 = -WALL_T, ROOM_X + WALL_T                      # outer faces of the long walls
box("Floor", SHELL, X0, X1, -WALL_T, EXIT_Y1 + WALL_T, -FLOOR_T, 0)
box("Wall_S", SHELL, 0, ROOM_X, -WALL_T, 0, 0, WALL_H)
box("Wall_W", SHELL, X0, 0, -WALL_T, NORTH_Y1, 0, WALL_H)
box("Wall_E", SHELL, ROOM_X, X1, -WALL_T, NORTH_Y1, 0, WALL_H)
box("Wall_N_left", SHELL, 0, DOOR_X0, NORTH_Y0, NORTH_Y1, 0, WALL_H)
box("Wall_N_right", SHELL, DOOR_X1, ROOM_X, NORTH_Y0, NORTH_Y1, 0, WALL_H)
box("Wall_N_lintel", SHELL, DOOR_X0, DOOR_X1, NORTH_Y0, NORTH_Y1, DOOR_H, WALL_H)
box("Exit_Wall_W", SHELL, EXIT_X0 - WALL_T, EXIT_X0, EXIT_Y0, EXIT_Y1 + WALL_T, 0, WALL_H)
box("Exit_Wall_E", SHELL, EXIT_X1, EXIT_X1 + WALL_T, EXIT_Y0, EXIT_Y1 + WALL_T, 0, WALL_H)
box("Exit_Wall_N", SHELL, EXIT_X0, EXIT_X1, EXIT_Y1, EXIT_Y1 + WALL_T, 0, WALL_H)

# ---------------------------------------------------------------- cage rows (solid; tops walkable at 360)
CAGES = "PoundBlock/Cages"
# West row, south run: the lower tier leaves the open spawn cage at its south end.
box("CageW_S_lower", CAGES, 0, CAGE_D, SPAWN_CAGE_Y, BAY_Y0, 0, CAGE_H)
box("CageW_S_upper", CAGES, 0, CAGE_D, 0, BAY_Y0, CAGE_H, ROW_TOP)
# West row, north run (beyond the panel bay).
box("CageW_N", CAGES, 0, CAGE_D, BAY_Y1, ROOM_Y, 0, ROW_TOP)
# East row: the full length, with its own open spawn cage.
box("CageE_lower", CAGES, AISLE_X1, ROOM_X, SPAWN_CAGE_Y, ROOM_Y, 0, CAGE_H)
box("CageE_upper", CAGES, AISLE_X1, ROOM_X, 0, ROOM_Y, CAGE_H, ROW_TOP)

# ---------------------------------------------------------------- the panel bay: platform + three ways up
PANEL = "PoundBlock/Panel"
box("Platform", PANEL, 0, PLAT_D, BAY_Y0, BAY_Y1, 0, PLAT_H)
LANE_RAMP = (BAY_Y0, BAY_Y0 + LANE)                    # 1080 .. 1260
LANE_STEPS = (BAY_Y0 + LANE, BAY_Y0 + 2 * LANE)        # 1260 .. 1440
LANE_CRATE = (BAY_Y0 + 2 * LANE, BAY_Y1)               # 1440 .. 1620
ramp_west("Way_Ramp", PANEL, PLAT_D + RAMP_RUN, PLAT_D, LANE_RAMP[0], LANE_RAMP[1], PLAT_H)
box("Way_Steps_Pallet", PANEL, PLAT_D, PLAT_D + STEP_D, LANE_STEPS[0], LANE_STEPS[1], 0, STEP_H)
box("Way_Crate", PANEL, PLAT_D, PLAT_D + CRATE_D, LANE_CRATE[0], LANE_CRATE[1], 0, CRATE_H)

# ---------------------------------------------------------------- the puzzle
PUZZLE = "PoundBlock/Puzzle"
MOUTH_Z = PLAT_H + SOCKET_Z                            # 140
mouths = [(SOCKET_DEPTH, y, MOUTH_Z) for y in SOCKET_Y]
sockets = []
for i, m in enumerate(mouths):
    # Socket: origin = the mouth, +X out of the west wall into the room (yaw 0).
    sockets.append(place(SOCKET_CLS, "Socket_" + "AB"[i], PUZZLE, m[0], m[1], m[2], 0))

# Plug A: wall box on the south wall, mid-aisle, on the floor (yaw 90 = +Y into the room).
cable_a, anchor_a, cord_a = cable("Cable_A", PUZZLE, ROOM_X / 2.0, 0, 0, 90, mouths)
# Plug B: wall box on the north wall ON TOP of the east row (yaw -90 = -Y); the plug sits mid-depth
# on the row top, 150 from the wall.
cable_b, anchor_b, cord_b = cable("Cable_B", PUZZLE, (AISLE_X1 + ROOM_X) / 2.0, ROOM_Y, ROW_TOP, -90, mouths)
# The way up to plug B: floor -> 180 crate -> row top 360 (a tap-jump mantle each).
box("Climb_Crate", PUZZLE, AISLE_X1 - GRID, AISLE_X1, CLIMB_Y0, CLIMB_Y0 + GRID, 0, GRID)

# Gate: origin on the floor in the middle of the opening; its thin axis (X) turned along Y.
gate = place(GATE_CLS, "Gate", PUZZLE, (DOOR_X0 + DOOR_X1) / 2.0, (NORTH_Y0 + NORTH_Y1) / 2.0, 0, 90)
gate.set_editor_property("required_sockets", sockets)

tag("PANEL - 2 plugs", PUZZLE, 2, (SOCKET_Y[0] + SOCKET_Y[1]) / 2.0, MOUTH_Z + 120, 0, size=36)
tag("GATE - needs 2 plugs", PUZZLE, ROOM_X / 2.0, NORTH_Y0 - 2, DOOR_H + 30, -90, size=40)
tag("OUT", PUZZLE, ROOM_X / 2.0, EXIT_Y1 - 2, 200, -90, size=120, color=(120, 255, 140))

# The leash must be findable: each cord has to leave part of the room out of reach.
slack = 20.0                                           # ACatPowerCable.LeashSlack
gate_front = (ROOM_X / 2.0, ROOM_Y - 30, 25)           # where a cat carrying plug A to the gate ends up
spawn_end = (AISLE_X0 + 30, SPAWN_CAGE_Y, 25)          # the far end of the aisle from plug B
assert dist(anchor_a, gate_front) > cord_a + slack, "plug A's cord reaches the gate — the leash can't fire"
assert dist(anchor_b, spawn_end) > cord_b + slack, "plug B's cord reaches the spawn end — the leash can't fire"
print("LEASH: plug A drops %.0f cm short of the gate (aisle centre line); plug B is out of reach south of about Y %.0f"
      % (ROOM_Y - (anchor_a[1] + math.sqrt((cord_a + slack) ** 2 - (anchor_a[2] - 25) ** 2)),
         anchor_b[1] - math.sqrt((cord_b + slack) ** 2 - (anchor_b[0] - ROOM_X / 2.0) ** 2 - (anchor_b[2] - 25) ** 2)))

# ---------------------------------------------------------------- spawns (in the two open cages, facing the aisle)
SPAWN = "PoundBlock/Spawns"
for i, (x, y, yaw) in enumerate(((CAGE_D / 2.0, 120, 0), (ROOM_X - CAGE_D / 2.0, 120, 180),
                                 (CAGE_D / 2.0, 240, 0), (ROOM_X - CAGE_D / 2.0, 240, 180))):
    place(unreal.PlayerStart, "PlayerStart_%d" % (i + 1), SPAWN, x, y, 60, yaw)

# ---------------------------------------------------------------- world settings + save
ws = UES.get_editor_world().get_world_settings()
ws.modify(True)
ws.set_editor_property("default_game_mode", GM_CLS)

saved = LES.save_current_level()
count = len([a for a in EAS.get_all_level_actors() if unreal.Name(TAG) in a.tags])
print("BUILT: %d %s actor(s) in %s | gate needs %d socket(s) | saved %s" % (count, TAG, MAP_NAME, len(sockets), saved))
