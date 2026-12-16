# Proto_PowerCord — the power-cord PROTOTYPE room (2026-12-12, branch proto/power-cord).
#
# One closed graybox room at the Docs/world-metrics.md numbers (reference room 1080 x 810, walls
# 600, door 180 x 360), with the gate in its door opening and a walled yard beyond it:
#   two ACatPowerCable (wall box + cord + plug) on the south wall,
#   two ACatPowerSocket on the north wall either side of the door,
#   one ACatPowerGate in the door opening that needs BOTH sockets powered.
# Either plug reaches either socket (cord 1000); the far corners are past the cord's reach, which
# is where the leash can be tried.
#
# Run from the editor (VibeUE execute_python_code) with Proto_PowerCord OPEN:
#   import unreal; exec(open(r"C:\Projects\CatVentures\Tools\Blockout\proto_powercord.py").read())
#
# Idempotent: every actor it spawns carries the actor tag PCGen and is deleted before a rebuild.
# The map's lighting rig (sun, sky light, sky atmosphere) is NOT generated and is left alone.
# Change a number here and re-run; don't hand-move generated actors.

import unreal

MAP_NAME = "Proto_PowerCord"
TAG = "PCGen"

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
assert CABLE_CLS and SOCKET_CLS and GATE_CLS and GM_CLS, "a class failed to load"

# ---------------------------------------------------------------- metrics (Docs/world-metrics.md)
ROOM_X, ROOM_Y = 1080, 810         # the reference room (a 6-tatami room at plan 3x)
WALL_T, WALL_H = 30, 600           # wall thickness, clear height (the 2.5x ceiling; no ceiling here)
DOOR_W, DOOR_H = 180, 360          # the door opening the gate fills
YARD_Y = 900                       # depth of the walled yard beyond the gate
FLOOR_T = 30

CORD = 1000                        # cm a plug can be carried from its wall box
SOCKET_Z = 40                      # socket mouth height: a carried plug rides at about mouth height
SOCKET_DEPTH = 40                  # ACatPowerSocket.HousingSize.X — the housing stands this far off the wall
SIDE_X = (250, 830)                # the two cable / socket columns, either side of the door

DOOR_X0 = (ROOM_X - DOOR_W) / 2.0  # 450
DOOR_X1 = DOOR_X0 + DOOR_W         # 630
NORTH_Y0, NORTH_Y1 = ROOM_Y, ROOM_Y + WALL_T          # the wall the gate is in: 810 .. 840
YARD_Y0, YARD_Y1 = NORTH_Y1, NORTH_Y1 + YARD_Y        # 840 .. 1740

# ---------------------------------------------------------------- helpers
def _common(a, label, folder, tags=()):
    a.set_actor_label(label)
    a.set_folder_path(unreal.Name(folder))
    a.set_editor_property("tags", [unreal.Name(TAG)] + [unreal.Name(t) for t in tags])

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

def tag(text, folder, x, y, z, size=26, color=(255, 255, 255)):
    # yaw -90: the text faces -Y, so it reads from inside the room looking at the gate wall
    a = EAS.spawn_actor_from_class(unreal.TextRenderActor, unreal.Vector(x, y, z),
                                   unreal.Rotator(roll=0.0, pitch=0.0, yaw=-90.0))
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

# ---------------------------------------------------------------- wipe the previous build
removed = 0
for a in EAS.get_all_level_actors():
    if unreal.Name(TAG) in a.tags:
        EAS.destroy_actor(a)
        removed += 1
print("DELETED: %d %s actor(s)" % (removed, TAG))

# ---------------------------------------------------------------- shell
SHELL = "PowerCord/Shell"
X0, X1 = -WALL_T, ROOM_X + WALL_T                      # outer faces of the side walls
box("Floor", SHELL, X0, X1, -WALL_T, YARD_Y1 + WALL_T, -FLOOR_T, 0)
box("Wall_S", SHELL, 0, ROOM_X, -WALL_T, 0, 0, WALL_H)
box("Wall_W", SHELL, X0, 0, -WALL_T, YARD_Y1 + WALL_T, 0, WALL_H)
box("Wall_E", SHELL, ROOM_X, X1, -WALL_T, YARD_Y1 + WALL_T, 0, WALL_H)
box("Wall_N_left", SHELL, 0, DOOR_X0, NORTH_Y0, NORTH_Y1, 0, WALL_H)
box("Wall_N_right", SHELL, DOOR_X1, ROOM_X, NORTH_Y0, NORTH_Y1, 0, WALL_H)
box("Wall_N_lintel", SHELL, DOOR_X0, DOOR_X1, NORTH_Y0, NORTH_Y1, DOOR_H, WALL_H)
box("Wall_Yard_N", SHELL, 0, ROOM_X, YARD_Y1, YARD_Y1 + WALL_T, 0, WALL_H)

# ---------------------------------------------------------------- the puzzle
PUZZLE = "PowerCord/Puzzle"
sockets = []
for i, x in enumerate(SIDE_X):
    name = "AB"[i]
    # Cable: origin at the foot of the wall box on the south wall, +X into the room (yaw 90 = +Y).
    c = place(CABLE_CLS, "Cable_" + name, PUZZLE, x, 0, 0, 90)
    c.set_editor_property("cord_length", float(CORD))
    # Socket: origin = the mouth, +X out of the north wall into the room (yaw -90 = -Y).
    s = place(SOCKET_CLS, "Socket_" + name, PUZZLE, x, NORTH_Y0 - SOCKET_DEPTH, SOCKET_Z, -90)
    sockets.append(s)

# Gate: origin on the floor in the middle of the opening; its thin axis (X) turned along Y.
gate = place(GATE_CLS, "Gate", PUZZLE, (DOOR_X0 + DOOR_X1) / 2.0, (NORTH_Y0 + NORTH_Y1) / 2.0, 0, 90)
gate.set_editor_property("required_sockets", sockets)

tag("GATE - needs 2 plugs", PUZZLE, ROOM_X / 2.0, NORTH_Y0 - 2, DOOR_H + 30, size=30)
tag("OUT", PUZZLE, ROOM_X / 2.0, YARD_Y1 - 2, 200, size=120, color=(120, 255, 140))

# ---------------------------------------------------------------- spawns (facing the gate)
SPAWN = "PowerCord/Spawns"
for i, (x, y) in enumerate(((440, 420), (640, 420), (440, 260), (640, 260))):
    place(unreal.PlayerStart, "PlayerStart_%d" % (i + 1), SPAWN, x, y, 60, 90)

# ---------------------------------------------------------------- world settings + save
ws = UES.get_editor_world().get_world_settings()
ws.modify(True)
ws.set_editor_property("default_game_mode", GM_CLS)

saved = LES.save_current_level()
count = len([a for a in EAS.get_all_level_actors() if unreal.Name(TAG) in a.tags])
print("BUILT: %d %s actor(s) in %s | gate needs %d socket(s) | saved %s" % (count, TAG, MAP_NAME, len(sockets), saved))
