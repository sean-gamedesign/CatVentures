# Pound_CatHolding: Phase 3, section 1 of the pound - the cat holding block and its plant gallery.  (2026-12-16)
#
# The first piece of the facility (Docs/plans/pound-masterplan.html, section 1), built ONLY from kit pieces:
# the 1125 x 1125 holding hall (900 high, glazed north and west, a roof monitor over the island), the arcade onto
# the service aisle, laundry, wash room and store, and the plant gallery above the aisle behind two yellow
# hatches. Every actor is generated (tag PoundGen, lighting PoundRig): change a number here or in
# Tools/Pound/catholding_furnish.py and run it again; do not move generated actors by hand.
#
#   import unreal; exec(open(r"C:\Projects\CatVentures\Tools\Pound\unreal\pound_catholding.py").read())
#
# AXES. X east, Y south, Z up. The numbers below are the BLOCK's own: the hall's north-west corner is (0, 0),
# the hall 0..1125 both ways, the aisle x 1125..1350, the rooms x 1350..1800. put() adds ORIGIN, the block's place
# on the facility grid (module (2, 9) of the master plan), so later sections drop in beside it.
# Kit meshes keep Blender's X and Z; their Y is flipped: a piece's FRONT is +Y in mesh space.
#
# WHAT JOINS THE REST OF THE FACILITY (kept from the master plan; all shut in this section)
#   hall south door, aisle south door ....... the cat corridor (section 2). Door leaves, closed.
#   store south wall, a cat-sized opening ... the cat route to the nursery (section 2). A bolted cover.
#   plant gallery east wall, a third hatch .. the upper corridor (section 2). Its grille is closed.
#   hall east wall, top tier ................ window panels: the observation corridor will look in over the gallery roof.
#   the roof monitor ........................ from the roof you will look down on your own kennel (section 7).
#   laundry north-west corner ............... kept clear for the laundry chute from the linen room (section 2).

import json
import math
import os

import unreal

# HOST MODE. Tools/Pound/unreal/pound_facility.py runs this script inside the whole-facility map with POUND_HOST set:
# the section is built at the same place on the facility grid, tagged as a zone of that map, WITHOUT its own
# ground, sun, sky and exposure (the facility has one of each), and with its two doors to the cat corridor open.
# Run on its own it builds Pound_CatHolding exactly as before.
HOST = globals().get("POUND_HOST")
MAP_NAME = HOST["map"] if HOST else "Pound_CatHolding"
MAP_PATH = "/Game/Maps/" + MAP_NAME
TAG, RIG_TAG, ZONE_TAG = "PoundGen", "PoundRig", "Zone_CatHolding"
EAS = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
LES = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
UES = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem)
EAL = unreal.EditorAssetLibrary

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

# UNDO HISTORY. The whole run is one editor transaction that is cancelled at the end, so that hundreds of spawns and
# deletes do not pile up in the undo history (the reason and the measurements: pound_facility.py, UNDO HISTORY).
# In host mode the host's own transaction covers this script.
UNDO = None
if not HOST:
    UNDO = unreal.ScopedEditorTransaction("Pound generator (not kept in the undo history)")
    UNDO.__enter__()

    def _undo_guard(_dt):                         # the same on the next editor tick if the script stops on an error
        UNDO.cancel()
        unreal.unregister_slate_post_tick_callback(_UNDO_HANDLE)

    _UNDO_HANDLE = unreal.register_slate_post_tick_callback(_undo_guard)

PROJECT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())
MANIFEST_DIR = os.path.join(PROJECT, "Tools", "Pound", "manifest")      # tracked; written by the Blender builds


def _manifest(name):
    with open(os.path.join(MANIFEST_DIR, name), "r", encoding="utf-8") as fh:
        return json.load(fh)


ARCH, KIT, UTIL, FURN, FIT, EVAC = (_manifest(n) for n in ("arch_manifest.json", "kit_manifest.json", "utility_manifest.json",
                                                      "furniture_manifest.json", "fitout_manifest.json", "evacuation_manifest.json"))
M = {}                                           # every kit piece by its key (the keys are unique across the kits)
for man in (ARCH, KIT, UTIL, FURN, FIT, EVAC):
    for name, v in man["assets"].items():
        ob = unreal.load_object(None, "/Game/Pound/Meshes/%s.%s" % (name, name))
        assert ob, "missing mesh %s: import its kit first (pound_import.py)" % name
        assert v["key"] not in M, "two kit pieces share the key %s" % v["key"]
        M[v["key"]] = ob
CUBE = unreal.load_object(None, "/Engine/BasicShapes/Cube.Cube")
GM_CLS = unreal.load_class(None, "/Game/Core/GM_CatVentures.GM_CatVentures_C")
GROUND_MAT = unreal.load_object(None, "/Game/Pound/Materials/MI_Pound_Concrete.MI_Pound_Concrete")
assert CUBE and GM_CLS and GROUND_MAT

ORIGIN = (2 * 225.0, 9 * 225.0)                  # the facility grid: this block's north-west corner is module (2, 9)
G = ARCH["grid"]["plan"]                         # 225
T = ARCH["grid"]["tier"]                         # 225
ROOM_H = ARCH["grid"]["room_height"]             # 450
WN = ARCH["grid"]["wall_thickness"] / 2.0        # 15: the face of a wall that stands on a grid line
NX, NY, TIERS = 5, 5, 4
HX, HY, HZ = NX * G, NY * G, TIERS * T           # the hall: 1125 x 1125, 900 high
AX, RX = HX + G, HX + 3 * G                      # 1350: the aisle's east wall | 1800: the rooms' east wall
PLANT_Z = 494.0                                  # the gallery floor: 6 under the hatch sills, so the cat walks over them both ways
GAL_TOP = 3 * T                                  # 675: the gallery's ceiling
W, H, DEPTH = KIT["module"]["w"], KIT["module"]["h"], KIT["module"]["depth"]
PLINTH_H, K_FLOOR = KIT["module"]["plinth_h"], KIT["module"]["interior_floor"]
SOCK = KIT["sockets_from_module_origin"]
STANDOFF = 28.0                                  # a bank's back clears the columns and the dado rail
CAM, IGNORE = unreal.CollisionChannel.ECC_CAMERA, unreal.CollisionResponseType.ECR_IGNORE


def _common(a, label, folder, tag=TAG):
    a.set_actor_label(label)
    a.set_folder_path(unreal.Name(folder))
    a.set_editor_property("tags", [unreal.Name(tag), unreal.Name(ZONE_TAG)])


def spawn(cls, x, y, z, yaw=0.0, pitch=0.0, roll=0.0):
    return EAS.spawn_actor_from_class(cls, unreal.Vector(ORIGIN[0] + x, ORIGIN[1] + y, z), unreal.Rotator(roll=roll, pitch=pitch, yaw=yaw))


# In the facility the hall's high east and south windows and the roof monitor look onto built places - the upper
# corridor, the cat wing's roofs, the roof itself - so their glass is clear there (Sean, 2026-12-16). On its own this
# map keeps the obscured glass everywhere.
CLEAR_GLASS = unreal.load_object(None, "/Game/Pound/Materials/MI_Pound_GlassClear.MI_Pound_GlassClear") if HOST else None
GLASS_SLOT = [str(s.get_editor_property("imported_material_slot_name")) for s in M["window"].get_editor_property("static_materials")].index("MI_Pound_Glass")
SEEN_THROUGH = ("East_", "South_", "Monitor_")


# LOOSE PROPS (2026-12-17, the first Lockdown milestone). Every small prop named in Tools/Pound/loose_props.py is
# placed as a physical ACatLooseProp - a Geometry Collection built from the same kit mesh by pound_loose.py - with
# the weight a scale reads. That goes for the furnishing list AND for the bowls inside the kennels: a bowl is a bowl.
# Furniture stays a static mesh. Same pose, same label; nothing else about the room changes.
_loose = {}
with open(os.path.join(PROJECT, "Tools", "Pound", "loose_props.py"), "r", encoding="utf-8") as fh:
    exec(fh.read(), _loose)
LOOSE_CLS = unreal.load_class(None, "/Script/CatVentures.CatLooseProp")
assert LOOSE_CLS, "no ACatLooseProp class: build the C++ first"
LOOSE_GC = {}
for _key in _loose["LOOSE"]:
    _n = _loose["collection_name"](M[_key].get_name())
    LOOSE_GC[_key] = unreal.load_object(None, "%s/%s.%s" % (_loose["COLLECTION_DIR"], _n, _n))
    assert LOOSE_GC[_key], "missing %s: run Tools/Pound/unreal/pound_loose.py first" % _n
F_LOOSE = "Pound/Loose"
LOOSE_PLACED = []


def put_loose(key, x, y, z, label, yaw=0.0):
    a = spawn(LOOSE_CLS, x, y, z, yaw)
    a.get_editor_property("body").set_rest_collection(LOOSE_GC[key])
    a.set_editor_property("weight", _loose["weight"](key))
    _common(a, label, F_LOOSE)
    LOOSE_PLACED.append(label)
    return a


def put(key, x, y, z, label, folder, yaw=0.0, pitch=0.0, roll=0.0, scale=None, see_past=False):
    if key in LOOSE_GC:
        assert not pitch and not roll and not scale, "a loose prop is placed upright and unscaled: %s" % label
        return put_loose(key, x, y, z, label, yaw)
    a = spawn(unreal.StaticMeshActor, x, y, z, yaw, pitch, roll)
    a.static_mesh_component.set_static_mesh(M[key])
    if HOST and key == "window" and label.startswith(SEEN_THROUGH):
        assert CLEAR_GLASS, "missing MI_Pound_GlassClear"
        a.static_mesh_component.set_material(GLASS_SLOT, CLEAR_GLASS)
    if scale:
        a.set_actor_scale3d(unreal.Vector(*scale))
    if see_past:                                 # the camera does not pull in for it
        a.static_mesh_component.set_collision_response_to_channel(CAM, IGNORE)
    _common(a, label, folder)
    return a


class Frame:
    """Placement frame for the kennel kit: positions in the kit's own axes - X right, front at -Y, Z up."""

    def __init__(self, x, y, z, yaw):
        self.o, self.yaw = (x, y, z), yaw
        self.c, self.sn = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))

    def world(self, p):
        lx, ly, lz = p[0], -p[1], p[2]
        return (self.o[0] + lx * self.c - ly * self.sn, self.o[1] + lx * self.sn + ly * self.c, self.o[2] + lz)

    def place(self, key, p, label, folder, turn=0.0, flip=False, see_past=False):
        x, y, z = self.world(p)
        return put(key, x, y, z, label, folder, yaw=self.yaw - turn, pitch=180.0 if flip else 0.0, see_past=see_past)


# THE KENNEL RELEASE (2026-12-21). Every fixed kennel's door is an ACatKennelDoor on one evacuation circuit
# (ACatKennelRelease): the nine banks are built in and wired - the blue conduit up each column to the relay box on the
# cap, and a strike at every latch - because the staff must be able to empty the block from one place, and the circuit
# cannot know which kennels are occupied. The portable carriers are not wired and stay as they are.
DOOR_CLS = unreal.load_class(None, "/Script/CatVentures.CatKennelDoor")
RELEASE_CLS = unreal.load_class(None, "/Script/CatVentures.CatKennelRelease")
assert DOOR_CLS and RELEASE_CLS, "no ACatKennelDoor / ACatKennelRelease class: build the C++ first"
KENNEL_DOORS = []


def kennel_door(fr, x, y, z, label, folder, angle):
    wx, wy, wz = fr.world((x, y, z))
    a = spawn(DOOR_CLS, wx, wy, wz, yaw=fr.yaw)
    a.get_editor_property("leaf").set_static_mesh(M["door"])
    a.get_editor_property("strike").set_static_mesh(M["strike"])
    n = len(KENNEL_DOORS)
    r = [((n * k) % 31) / 30.0 for k in (7, 11, 17)]          # the same every build; no two doors alike
    a.set_editor_property("open_angle", angle)
    a.set_editor_property("release_delay", 0.10 + 0.95 * r[0])
    a.set_editor_property("swing_rate", 2.3 + 1.3 * r[1])
    a.set_editor_property("swing_damping", 0.66 + 0.2 * r[2])
    _common(a, label, folder)
    KENNEL_DOORS.append(a)
    return a


def bank(fr, name, folder, cols, tiers, doors, empty=(), linen=()):
    """A kennel bank. doors[(col, tier)] = how far that door opens when the circuit lets it go; the rest have the
    default. A door with a neighbour on its hinge side stays under 90, or it would stand across that one's mouth.
    empty = kennels with nothing in them; linen = kennels with a folded towel instead of a bed and a bowl."""
    fr.place("plinth%d" % cols, (0, 0, 0), name + "_Plinth", folder)
    fr.place("cap%d" % cols, (0, 0, PLINTH_H + tiers * H), name + "_Cap", folder)
    fr.place("evac_run%d" % cols, (0, 0, PLINTH_H + tiers * H), name + "_EvacRun", folder)
    for c in range(1, cols):
        jx = (c - cols / 2.0) * W
        fr.place("junction_half", (jx, 0, PLINTH_H), "%s_Junction_c%d_plinth" % (name, c), folder)
        fr.place("junction_half", (jx, 0, PLINTH_H + tiers * H), "%s_Junction_c%d_cap" % (name, c), folder, flip=True)
        for t in range(1, tiers):
            fr.place("junction", (jx, 0, PLINTH_H + t * H), "%s_Junction_c%d_t%d" % (name, c, t), folder)
    for c in range(cols):
        cx = (c - (cols - 1) / 2.0) * W
        for t in range(tiers):
            tz = PLINTH_H + t * H
            tag = "%s_c%d_t%d" % (name, c, t)
            fr.place("shell", (cx, 0, tz), tag + "_Shell", folder)
            deg = doors.get((c, t), 80.0 + (5 * len(KENNEL_DOORS)) % 9)
            kennel_door(fr, cx + SOCK["door_hinge"][0], SOCK["door_hinge"][1], tz + SOCK["door_hinge"][2], tag + "_Door", folder, deg)
            if (c, t) in linen:
                fr.place("towel", (cx + SOCK["bed"][0], SOCK["bed"][1], tz + SOCK["bed"][2]), tag + "_Towel", folder)
            elif (c, t) not in empty:
                fr.place("bed", (cx + SOCK["bed"][0], SOCK["bed"][1], tz + SOCK["bed"][2]), tag + "_Bed", folder)
                fr.place("bowl", (cx + SOCK["bowl"][0], SOCK["bowl"][1], tz + SOCK["bowl"][2]), tag + "_Bowl", folder)


STARTS = []


def start_in(fr, cols, c, t):
    """A player start inside kennel (c, t) of a bank, at the front of its tray, looking out."""
    cx = (c - (cols - 1) / 2.0) * W
    x, y, z = fr.world((cx + 12.0, -74.0, PLINTH_H + t * H + K_FLOOR + 24.0))
    a = spawn(unreal.PlayerStart, x, y, z, yaw=fr.yaw + 90.0)
    _common(a, "PlayerStart_%d" % (len(STARTS) + 1), "Pound/Spawns")
    STARTS.append((x, y, z))


# ---------------------------------------------------------------- wipe the previous build
gone = 0
for a in EAS.get_all_level_actors():
    if (unreal.Name(ZONE_TAG) in a.tags) if HOST else (unreal.Name(TAG) in a.tags or unreal.Name(RIG_TAG) in a.tags or unreal.Name("PoundTemp") in a.tags):
        EAS.destroy_actor(a)
        gone += 1
print("DELETED: %d generated actor(s)" % gone)

F_FLOOR, F_CEIL, F_WALL, F_STRUCT, F_KENNEL = "Pound/Floor", "Pound/Ceiling", "Pound/Walls", "Pound/Structure", "Pound/Kennels"
F_DUCT, F_HATCH, F_PIPE, F_DOOR, F_FURN = "Pound/Ducts", "Pound/Hatches", "Pound/Pipes", "Pound/Doors", "Pound/Furniture"
HGT = {"wall": ROOM_H, "wall_door": ROOM_H, "wall_crawl": ROOM_H, "open": ROOM_H,
       "wall_low": T, "window": T, "wall_upper": T, "wall_hatch": T, "gap": T}


def stack(x, y, yaw, keys, name, folder=F_WALL):
    """Wall pieces one on another from the floor. "open" (450) and "gap" (225) leave their height out."""
    z = 0.0
    for n, k in enumerate(keys):
        if k not in ("open", "gap"):
            put(k, x, y, z, "%s_%d_%s" % (name, n, k), folder, yaw=yaw)
        z += HGT[k]


def bx(i):
    return G / 2 + G * i


def pillar(x, y, name, top=HZ, folder=F_STRUCT):
    put("column", x, y, 0.0, name, folder)
    z = ROOM_H
    while z < top - 1.0:
        put("column_upper", x, y, z, "%s_upper_%d" % (name, int(z)), folder)
        z += T


# ---------------------------------------------------------------- the hall: floor, ceiling, the roof monitor
MON_I, MON_J = (1, 2, 3), 2                       # the monitor: three modules long, over the north end of the island
MON_Z = HZ + T                                    # 1125
for i in range(NX):
    for j in range(NY):
        if i == 1:                                # the drain runs north-south, between the start bank and the island
            put("floor_drain", bx(i), bx(j), 0.0, "Floor_%d_%d_drain" % (i, j), F_FLOOR, yaw=90.0)
        else:
            put("floor", bx(i), bx(j), 0.0, "Floor_%d_%d" % (i, j), F_FLOOR)
        if i in MON_I and j == MON_J:
            put("ceiling", bx(i), bx(j), MON_Z, "Monitor_ceiling_%d" % i, F_CEIL)
        else:
            put("ceiling", bx(i), bx(j), HZ, "Ceiling_%d_%d" % (i, j), F_CEIL)
MY0, MY1, MX0, MX1 = G * MON_J, G * (MON_J + 1), G * MON_I[0], G * (MON_I[-1] + 1)
for i in MON_I:
    put("window", bx(i), MY0, HZ, "Monitor_north_%d" % i, F_WALL)
    put("window", bx(i), MY1, HZ, "Monitor_south_%d" % i, F_WALL)
put("window", MX0, bx(MON_J), HZ, "Monitor_west", F_WALL, yaw=90.0)
put("window", MX1, bx(MON_J), HZ, "Monitor_east", F_WALL, yaw=90.0)
for n, x in enumerate([G * i for i in range(MON_I[0], MON_I[-1] + 2)]):
    for y in (MY0, MY1):
        put("column_upper", x, y, HZ, "Monitor_post_%d_%d" % (n, int(y)), F_STRUCT)
for n, x in enumerate([G * i for i in MON_I[1:]]):  # the roof trusses under it
    put("beam", x, bx(MON_J), HZ, "Monitor_truss_%d" % n, F_STRUCT, yaw=90.0)
for j in range(1, NY):                             # the roof beams, east-west
    for i in range(NX):
        put("beam", bx(i), G * j, HZ, "RoofBeam_%d_%d" % (j, i), F_STRUCT)

# ---------------------------------------------------------------- the hall: walls
for i in range(NX):
    x = bx(i)
    # north: the window wall. One solid panel where the high duct run turns into it
    stack(x, 0.0, 0.0, ["wall_low", "window", "wall_upper" if i == 1 else "window", "window"], "North_%d" % i)
    put("beam", x, 0.0, T, "North_%d_beam_sill" % i, F_STRUCT)
    put("beam", x, 0.0, HZ, "North_%d_beam_top" % i, F_STRUCT)
    # south: solid, a clerestory over the cat corridor's roof; the door to that corridor in the middle bay
    stack(x, HY, 0.0, ["wall_door" if i == 2 else "wall", "wall_upper", "window"], "South_%d" % i)
    put("beam", x, HY, ROOM_H, "South_%d_beam_a" % i, F_STRUCT)
    put("beam", x, HY, HZ, "South_%d_beam_b" % i, F_STRUCT)
for j in range(NY):
    y = bx(j)
    # west: the window wall behind the start bank; solid where the trunk duct meets it and round the quiet corner
    if j == 4:
        stack(0.0, y, 90.0, ["wall", "wall_upper", "wall_upper"], "West_%d" % j)
        put("beam", 0.0, y, ROOM_H, "West_%d_beam_sill" % j, F_STRUCT, yaw=90.0)
    else:
        stack(0.0, y, 90.0, ["wall_low", "wall_upper" if j == 1 else "window", "window", "window"], "West_%d" % j)
        put("beam", 0.0, y, T, "West_%d_beam_sill" % j, F_STRUCT, yaw=90.0)
    put("beam", 0.0, y, HZ, "West_%d_beam_top" % j, F_STRUCT, yaw=90.0)
    # east: the arcade onto the service aisle, the plant gallery's wall with its two hatches, a clerestory
    solid = j in (1, 4)
    stack(HX, y, 90.0, ["wall" if solid else "open", "wall_hatch" if solid else "wall_upper", "window"], "East_%d" % j)
    put("beam", HX, y, ROOM_H, "East_%d_beam_arcade" % j, F_STRUCT, yaw=90.0)
    put("beam", HX, y, HZ, "East_%d_beam_top" % j, F_STRUCT, yaw=90.0)
nodes = [(G * i, y) for i in range(NX + 1) for y in (0.0, HY)] + [(x, G * j) for j in range(1, NY) for x in (0.0, HX)]
for k, (x, y) in enumerate(nodes):
    pillar(x, y, "Column_%d" % k)
pillar(G, 4 * G, "Column_quiet_corner")           # the one column standing in the room: the low wall ends on it
put("wall_low", bx(0), 4 * G, 0.0, "Quiet_low_wall", F_WALL)
put("wall_cap", bx(0), 4 * G, T, "Quiet_low_wall_cap", F_WALL)

# ---------------------------------------------------------------- the service aisle and the plant gallery over it
F_AISLE, F_GAL, F_ROOMS = "Pound/Aisle", "Pound/PlantGallery", "Pound/Rooms"
AXC = HX + G / 2                                  # 1237.5
for j in range(NY):
    y = bx(j)
    put("floor", AXC, y, 0.0, "Aisle_floor_%d" % j, F_AISLE)
    put("ceiling", AXC, y, ROOM_H, "Aisle_ceiling_%d" % j, F_AISLE)
    put("floor", AXC, y, PLANT_Z, "Gallery_floor_%d" % j, F_GAL)
    put("ceiling", AXC, y, GAL_TOP, "Gallery_ceiling_%d" % j, F_GAL)
    # the aisle's east wall: doors to the laundry, the wash room and the store; over it the gallery's east wall,
    # with the third hatch (shut) where the cat link to the upper corridor will be
    low = {1: "wall_door", 2: "wall_door", 4: "wall_door"}.get(j, "wall")
    stack(AX, y, 90.0, [low, "wall_hatch" if j == 3 else "wall_upper"], "AisleEast_%d" % j)
stack(AXC, 0.0, 0.0, ["wall", "wall_upper"], "Aisle_north")
stack(AXC, HY, 0.0, ["wall_door", "wall_upper"], "Aisle_south")
for j in range(NY + 1):
    pillar(AX, G * j, "AisleColumn_%d" % j, top=GAL_TOP)

# ---------------------------------------------------------------- laundry, wash room, store
for i in (6, 7):
    for j in range(NY):
        drain = (i, j) == (7, 3)                  # the wash room's floor drain
        put("floor_drain" if drain else "floor", bx(i), bx(j), 0.0, "Room_floor_%d_%d" % (i, j), F_ROOMS)
        put("ceiling", bx(i), bx(j), ROOM_H, "Room_ceiling_%d_%d" % (i, j), F_ROOMS)
    stack(bx(i), 0.0, 0.0, ["wall_low", "window"], "Laundry_north_%d" % i, F_ROOMS)       # north light over the washers
stack(bx(6), 2 * G, 0.0, ["wall"], "Laundry_south_6", F_ROOMS)
stack(bx(7), 2 * G, 0.0, ["wall_door"], "Laundry_south_7_door", F_ROOMS)                  # the inner door to the wash room
stack(bx(6), 4 * G, 0.0, ["wall_crawl"], "Wash_south_6_crawl", F_ROOMS)                   # the cat's way into the store, under the table
stack(bx(7), 4 * G, 0.0, ["wall"], "Wash_south_7", F_ROOMS)
stack(bx(6), HY, 0.0, ["wall"], "Store_south_6", F_ROOMS)
stack(bx(7), HY, 0.0, ["wall_crawl"], "Store_south_7_crawl", F_ROOMS)                     # the future cat route south: covered
put("crawl_flap", bx(7), HY - WN, 0.0, "Store_south_crawl_cover", F_ROOMS, yaw=180.0)
for j in range(NY):
    stack(RX, bx(j), 90.0, ["wall"], "Rooms_east_%d" % j, F_ROOMS)
for k, (x, y) in enumerate([(AX + G, 0.0), (RX, 0.0), (RX, G), (RX, 2 * G), (AX + G, 2 * G), (RX, 3 * G), (RX, 4 * G), (AX + G, 4 * G),
                            (RX, HY), (AX + G, HY)]):
    put("column", x, y, 0.0, "RoomColumn_%d" % k, F_ROOMS)

# ---------------------------------------------------------------- door leaves
# A leaf's origin is its hinge; closed it runs along its +X and its front is +Y. Opening it adds to its yaw.
LEAF_HALF, LEAF_SET = 66.5, 12.0                  # hinge to the door's centre line | the leaf's plane, in from the wall's centre
if HOST:                                          # the cat corridor is built beyond them
    # The hall's south doorway has NO leaf in the facility (2026-12-17): a sash gate closes it from the corridor side
    # (pound_lockdown.py), and a leaf standing open at 104 degrees hid that gate from the whole east half of the hall.
    put("door_leaf", AXC + LEAF_HALF, HY - LEAF_SET, 0.0, "Door_aisle_south_open", F_DOOR, yaw=180.0 + 91.0, see_past=True)
else:
    put("door_leaf_closed", bx(2) + LEAF_HALF, HY - LEAF_SET, 0.0, "Door_hall_south_SHUT", F_DOOR, yaw=180.0)
    put("door_leaf_closed", AXC + LEAF_HALF, HY - LEAF_SET, 0.0, "Door_aisle_south_SHUT", F_DOOR, yaw=180.0)
put("door_leaf_closed", AX - LEAF_SET, bx(4) - LEAF_HALF, 0.0, "Door_store_SHUT", F_DOOR, yaw=90.0)
put("door_leaf", AX + LEAF_SET, bx(1) + LEAF_HALF, 0.0, "Door_laundry_open", F_DOOR, yaw=-90.0 + 96.0, see_past=True)
put("door_leaf", AX + LEAF_SET, bx(2) + LEAF_HALF, 0.0, "Door_wash_open", F_DOOR, yaw=-90.0 + 122.0, see_past=True)
put("door_leaf", bx(7) - LEAF_HALF, 2 * G + LEAF_SET, 0.0, "Door_laundry_wash_open", F_DOOR, yaw=164.0, see_past=True)

# ---------------------------------------------------------------- kennels: nine banks, no two alike
ISL_W, ISL_E = 2.3 * G, 2.7 * G                   # 517.5 | 607.5: the backs of the island's two rows; the alley between is 90 wide, under the duct
B = {}
B["StartTall"] = (Frame(STANDOFF, 1.5 * G, 0.0, -90.0), 2, 3)       # west wall, y 225..450
B["StartLow"] = (Frame(STANDOFF, 2.5 * G, 0.0, -90.0), 2, 2)        # west wall, y 450..675
B["Quiet"] = (Frame(STANDOFF, 4.5 * G, 0.0, -90.0), 1, 2)           # the quiet corner
B["NorthA"] = (Frame(1.5 * G, STANDOFF, 0.0, 0.0), 2, 2)            # north wall, x 225..450
B["NorthB"] = (Frame(2.25 * G, STANDOFF, 0.0, 0.0), 1, 1)           # north wall, x 450..562.5: a counter
B["IslWA"] = (Frame(ISL_W, 2.5 * G, 0.0, 90.0), 2, 3)               # island, west row, y 450..675, faces the start bank
B["IslWB"] = (Frame(ISL_W, 3.25 * G, 0.0, 90.0), 1, 1)              # island, west row, y 675..787.5: the step up
B["IslEA"] = (Frame(ISL_E, 2.25 * G, 0.0, -90.0), 1, 3)             # island, east row, y 450..562.5
B["IslEB"] = (Frame(ISL_E, 3.0 * G, 0.0, -90.0), 2, 2)              # island, east row, y 562.5..787.5
# Where each door ends is its own; what stands beside it was measured (pound_kennels_check.py, doors()).
bank(*B["StartTall"][:1], "KStartTall", F_KENNEL, 2, 3, {}, linen=((1, 2),))
bank(*B["StartLow"][:1], "KStartLow", F_KENNEL, 2, 2, {})
bank(*B["Quiet"][:1], "KQuiet", F_KENNEL, 1, 2, {}, empty=((0, 1),))
bank(*B["NorthA"][:1], "KNorthA", F_KENNEL, 2, 2, {}, linen=((1, 1),))
bank(*B["NorthB"][:1], "KNorthB", F_KENNEL, 1, 1, {(0, 0): 101.0}, linen=((0, 0),))
bank(*B["IslWA"][:1], "KIslWA", F_KENNEL, 2, 3, {}, empty=((0, 2),))
bank(*B["IslWB"][:1], "KIslWB", F_KENNEL, 1, 1, {})
bank(*B["IslEA"][:1], "KIslEA", F_KENNEL, 1, 3, {}, empty=((0, 2),), linen=((0, 0),))
bank(*B["IslEB"][:1], "KIslEB", F_KENNEL, 2, 2, {})
circuit = spawn(RELEASE_CLS, HX / 2, HY / 2, 300.0)
circuit.set_editor_property("doors", KENNEL_DOORS)
_common(circuit, "KennelRelease_Circuit", F_KENNEL)
# the four starts: neighbours on the west bank at three heights, all looking east into the hall
start_in(B["StartTall"][0], 2, 1, 1)                # y 281, second tier
start_in(B["StartTall"][0], 2, 0, 2)                # y 394, top tier
start_in(B["StartLow"][0], 2, 1, 1)                 # y 506, second tier
start_in(B["StartLow"][0], 2, 0, 0)                 # y 619, at the floor

# ---------------------------------------------------------------- ducts: the ring, and the high run
# A piece's front is +Y in mesh space; a straight's sleeve is at its +X end. The tee's run ends are sleeved
# and its branch end is plain; the elbow is sleeved at both ends.
DUCT_R = UTIL["duct"]["radius"]
DZ = 400.0                                        # the ring's centre height: its top is at 445
TRUNK_Y, SOUTH_Y, LEG_X = 1.5 * G, 4.5 * G, 2.5 * G   # 337.5 | 1012.5 | 562.5
HI_Z, HI_Y = 600.0, WN + UTIL["duct"]["elbow_radius"]  # the high run, out of reach on the north side: 127.5 off the wall line
ROD_LEN, CLAMP_TOP, PLATE_DROP = UTIL["hanger"]["rod_length"], UTIL["hanger"]["clamp_top"], UTIL["hanger"]["plate_drop"]
put("duct", 0.5 * G, TRUNK_Y, DZ, "Duct_trunk_w0", F_DUCT, yaw=180.0)             # from the west wall, over the tall start bank ...
put("duct", 1.5 * G, TRUNK_Y, DZ, "Duct_trunk_w1", F_DUCT, yaw=180.0)
put("duct_tee", LEG_X, TRUNK_Y, DZ, "Duct_tee", F_DUCT)                            # ... the tee over the island's north end ...
put("duct", 3.5 * G, TRUNK_Y, DZ, "Duct_trunk_e0", F_DUCT)
put("duct", 4.5 * G, TRUNK_Y, DZ, "Duct_trunk_e1", F_DUCT)                         # ... to the wall under the north hatch
put("duct", LEG_X, 2.5 * G, DZ, "Duct_alley_0", F_DUCT, yaw=-90.0)                 # the branch: south, roofing the island's alley ...
put("duct", LEG_X, 3.5 * G, DZ, "Duct_alley_1", F_DUCT, yaw=-90.0)
put("duct_elbow", 3 * G, 4 * G, DZ, "Duct_south_elbow", F_DUCT, yaw=180.0)         # ... round the bend ...
put("duct", 3.5 * G, SOUTH_Y, DZ, "Duct_south_0", F_DUCT)
put("duct", 4.5 * G, SOUTH_Y, DZ, "Duct_south_1", F_DUCT)                          # ... to the wall under the south hatch
put("duct_collar", WN, TRUNK_Y, DZ, "Duct_collar_west", F_DUCT)
put("duct_collar", HX - WN, TRUNK_Y, DZ, "Duct_collar_east_n", F_DUCT, yaw=180.0)
put("duct_collar", HX - WN, SOUTH_Y, DZ, "Duct_collar_east_s", F_DUCT, yaw=180.0)
for k, y in enumerate((TRUNK_Y, SOUTH_Y)):                                         # both go on across the aisle, into the laundry and the store
    put("duct", AXC, y, DZ, "Duct_aisle_%d" % k, F_DUCT)
    put("duct_collar", HX + WN, y, DZ, "Duct_aisle_%d_collar_w" % k, F_DUCT)
    put("duct_collar", AX - WN, y, DZ, "Duct_aisle_%d_collar_e" % k, F_DUCT, yaw=180.0)
    put("grille_wall", AX + WN, y, DZ, "Duct_arrives_%d" % k, F_DUCT, yaw=-90.0)


def hang(x, y, z, yaw, name, ceil=HZ):
    """A clamp on a duct at (x, y, z) and the drop rod that holds it from the ceiling."""
    top, rz = z + CLAMP_TOP, ceil - PLATE_DROP
    put("duct_clamp", x, y, z, name + "_clamp", F_DUCT, yaw=yaw)
    put("rod", x, y, rz, name + "_rod", F_DUCT, scale=(1.0, 1.0, (rz - top) / ROD_LEN))
    put("rod_plate", x, y, ceil, name + "_plate", F_DUCT)


for k, x in enumerate((240.0, 700.0, 960.0)):
    hang(x, TRUNK_Y, DZ, 0.0, "Duct_trunk_hanger_%d" % k)
for k, y in enumerate((745.0, 870.0)):
    hang(LEG_X, y, DZ, -90.0, "Duct_alley_hanger_%d" % k)
for k, x in enumerate((790.0, 1000.0)):
    hang(x, SOUTH_Y, DZ, 0.0, "Duct_south_hanger_%d" % k)
put("duct_elbow", 2 * G, WN, HI_Z, "Duct_high_elbow", F_DUCT, yaw=180.0)           # the high run: out of the north wall, along the windows ...
put("duct_collar", 1.5 * G, WN, HI_Z, "Duct_high_collar_n", F_DUCT, yaw=90.0)
for k, i in enumerate((2, 3, 4)):
    put("duct", bx(i), HI_Y, HI_Z, "Duct_high_%d" % k, F_DUCT)                      # ... into the wall over the arcade
    hang(bx(i), HI_Y, HI_Z, 0.0, "Duct_high_hanger_%d" % k)
put("duct_collar", HX - WN, HI_Y, HI_Z, "Duct_high_collar_e", F_DUCT, yaw=180.0)

# ---------------------------------------------------------------- hatches: two open onto the ring, one shut
HB = UTIL["hatch"]["hinge_blender"]
LEAF_LEN, LEAF_FRONT = UTIL["hatch"]["leaf"][1], UTIL["hatch"]["leaf_front"]


def hinge_of(x, y, yaw, z=2 * T):
    """Where the grille's hinge is for a hatch tier standing at (x, y) with this yaw."""
    c, s = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
    lx, ly = HB[0], -HB[1]
    return x + lx * c - ly * s, y + lx * s + ly * c, z + HB[2]


drop, lo, hi = hinge_of(HX, TRUNK_Y, 90.0)[2] - (DZ + DUCT_R), 0.0, math.radians(80.0)
for _ in range(40):                               # the grille dropped until the underside of its tip rests on the duct: a ramp
    mid = (lo + hi) / 2.0
    lo, hi = (mid, hi) if LEAF_LEN * math.sin(mid) - LEAF_FRONT * math.cos(mid) < drop else (lo, mid)
RAMP = math.degrees(lo)
for k, y in enumerate((TRUNK_Y, SOUTH_Y)):
    hx, hy, hz = hinge_of(HX, y, 90.0)
    put("hatch_grille", hx, hy, hz, "Hatch_grille_%d" % k, F_HATCH, yaw=90.0, roll=90.0 + RAMP, see_past=True)
hx, hy, hz = hinge_of(AX, bx(3), 90.0)
put("hatch_grille_closed", hx, hy, hz, "Hatch_grille_upper_corridor_SHUT", F_HATCH, yaw=90.0)

# ---------------------------------------------------------------- pipes
PIPE_OFF = UTIL["pipe"]["off_wall"]


def pipe_pieces(length):
    """Fill a straight run with 225 and 112.5 pieces; the last one is stretched or squeezed to fit (as utility.py)."""
    out, pos = [], 0.0
    while length - pos >= G + 40.0:
        out.append(("pipe", pos, 1.0, G))
        pos += G
    rem = length - pos
    if rem > 150.0:
        out.append(("pipe", pos, rem / G, G))
    elif rem > 0.5:
        out.append(("pipe_half", pos, rem / (G / 2), G / 2))
    return out


# the hall's south wall: two pipes from wall to wall, over the shut door and the shelves
for k, hz in enumerate((345.0, 359.0)):
    sy = HY - WN - PIPE_OFF
    for n, (key, s0, sc, ln) in enumerate(pipe_pieces(HX - 2 * WN)):
        put(key, WN + s0 + sc * ln / 2, sy, hz, "Pipe_south_%d_%d" % (k, n), F_PIPE, scale=(sc, 1.0, 1.0))
    put("pipe_flange", WN, sy, hz, "Pipe_south_%d_flange_w" % k, F_PIPE)
    put("pipe_flange", HX - WN, sy, hz, "Pipe_south_%d_flange_e" % k, F_PIPE, yaw=180.0)
    for n, x in enumerate((112.0, 338.0, 562.5, 788.0, 1012.0)):
        put("pipe_clip", x, HY - WN, hz, "Pipe_south_%d_clip_%d" % (k, n), F_PIPE, yaw=180.0)
# the plant gallery: two pipes the length of its east wall
for k, z in enumerate((PLANT_Z + 108.0, PLANT_Z + 122.0)):
    gx = AX - WN - PIPE_OFF
    for n, (key, s0, sc, ln) in enumerate(pipe_pieces(HY - 2 * WN)):
        put(key, gx, WN + s0 + sc * ln / 2, z, "Pipe_gallery_%d_%d" % (k, n), F_PIPE, yaw=90.0, scale=(sc, 1.0, 1.0))
    for n, y in enumerate((WN, HY - WN)):
        put("pipe_flange", gx, y, z, "Pipe_gallery_%d_flange_%d" % (k, n), F_PIPE, yaw=90.0 if n == 0 else -90.0)
    for n, y in enumerate((112.0, 450.0, 675.0, 1010.0)):
        put("pipe_clip", AX - WN, y, z, "Pipe_gallery_%d_clip_%d" % (k, n), F_PIPE, yaw=90.0)
for n in range(2):                                # a riser through the gallery's north end: plant, and something to hide behind
    put("duct_half", 1290.0, 66.0, PLANT_Z + G / 4 + n * G / 2, "Gallery_riser_%d" % n, F_GAL, pitch=90.0)
put("grille_wall", AX - WN, bx(1), PLANT_Z + 60.0, "Gallery_register", F_GAL, yaw=90.0)   # the bay kept clear for a future interaction

# ---------------------------------------------------------------- furniture and props: Tools/Pound/catholding_furnish.py
_furnish = {}
with open(os.path.join(PROJECT, "Tools", "Pound", "catholding_furnish.py"), "r", encoding="utf-8") as fh:
    exec(fh.read(), _furnish)
SEE_PAST = ("carrier", "carrier_door", "basket", "box_open", "bucket", "washer_door", "sign")   # small or hollow: the camera does not pull in for them
LAYOUT = _furnish["layout"](FURN["sockets"], FIT["sockets"])

for e in LAYOUT:                                  # put() itself places the loose ones as physical props
    put(e["key"], e["x"], e["y"], e["z"], e["label"], F_FURN, yaw=e["yaw"], see_past=e["key"] in SEE_PAST)
N_LOOSE = len(LOOSE_PLACED)

# ---------------------------------------------------------------- outside
if not HOST:
    g = spawn(unreal.StaticMeshActor, RX / 2, HY / 2, -40.0)
    g.static_mesh_component.set_static_mesh(CUBE)
    g.static_mesh_component.set_material(0, GROUND_MAT)
    g.set_actor_scale3d(unreal.Vector(4000.0, 4000.0, 0.5))
    _common(g, "Ground_Outside", "Pound/Outside")

# ---------------------------------------------------------------- lighting
# A low warm sun in the south-west: through the west windows it lays the window bars across the floor and
# rakes the island's kennel fronts, leaving the start bank and the quiet corner in the wall's shade; through
# the roof monitor and the south clerestory it reaches the far wall high up, round the hatches. The north
# windows give only cool sky. Rooms are lit by their own lamps; the plant gallery's are warm, so the hatches glow.
SUN_ELEV, SUN_YAW, SUN_LUX = 25.0, -20.0, 16.0
SKY_INTENSITY, EXPOSURE_EV, LUMEN_GATHER_QUALITY = 3.0, 0.9, 2.0     # a bigger, deeper room than the kit bay (18 lux / 2.4 / 1.5): a slightly softer sun, more fill, a brighter exposure
RIG = "Pound/Lighting"
if not HOST:
    sun = spawn(unreal.DirectionalLight, -600.0, 1700.0, 1500.0, yaw=SUN_YAW, pitch=-SUN_ELEV)
    sc = sun.get_component_by_class(unreal.DirectionalLightComponent)
    sc.set_mobility(unreal.ComponentMobility.MOVABLE)
    sc.set_intensity(SUN_LUX)
    sc.set_light_color(unreal.LinearColor(1.0, 0.82, 0.62, 1.0))
    sc.set_editor_property("light_source_angle", 1.4)
    _common(sun, "Sun", RIG, RIG_TAG)
    _common(spawn(unreal.SkyAtmosphere, 0.0, 0.0, 0.0), "SkyAtmosphere", RIG, RIG_TAG)
    sky = spawn(unreal.SkyLight, HX / 2, HY / 2, 1500.0)
    kc = sky.get_component_by_class(unreal.SkyLightComponent)
    kc.set_mobility(unreal.ComponentMobility.MOVABLE)
    kc.set_editor_property("real_time_capture", True)
    kc.set_intensity(SKY_INTENSITY)
    _common(sky, "SkyLight", RIG, RIG_TAG)
LAMPS = 0


def lamp(x, y, ceil, cd, radius, kelvin, ambient=False):
    """ambient: not a working light - off in Lockdown, back on once Cleared (tag LockdownAmbient, read by ACatLockdownArea)."""
    global LAMPS
    LAMPS += 1
    put("light", x, y, ceil, "Light_%d" % LAMPS, F_CEIL)
    r = spawn(unreal.RectLight, x, y, ceil - 12.0, pitch=-90.0)
    rc = r.get_component_by_class(unreal.RectLightComponent)
    rc.set_mobility(unreal.ComponentMobility.MOVABLE)
    rc.set_editor_property("intensity_units", unreal.LightUnits.CANDELAS)
    rc.set_intensity(cd)
    rc.set_editor_property("source_width", 114.0)
    rc.set_editor_property("source_height", 24.0)
    rc.set_editor_property("barn_door_angle", 88.0)
    rc.set_attenuation_radius(radius)
    rc.set_editor_property("use_temperature", True)
    rc.set_editor_property("temperature", kelvin)
    _common(r, "Lamp_%d" % LAMPS, RIG, RIG_TAG)
    if ambient:
        r.set_editor_property("tags", list(r.tags) + [unreal.Name("LockdownAmbient")])


# The warm pool is ambient light, not working light: off in Lockdown, back on in Cleared (Sean, 2026-12-21).
for (x, y, ceil, cd, radius, kelvin, *amb) in (
        (225.0, 150.0, HZ, 12.0, 1700.0, 4800.0), (900.0, 150.0, HZ, 12.0, 1700.0, 4800.0), (900.0, 960.0, HZ, 12.0, 1700.0, 4800.0),   # the hall: fill only
        (300.0, 1010.0, HZ, 320.0, 1300.0, 3200.0, True),                                                                         # the quiet corner: a warm pool from high up
        (AXC, 150.0, ROOM_H, 22.0, 900.0, 4300.0), (AXC, 700.0, ROOM_H, 22.0, 900.0, 4300.0),                                    # the aisle
        (1575.0, 250.0, ROOM_H, 24.0, 900.0, 4600.0),                                                                             # laundry
        (1575.0, 675.0, ROOM_H, 30.0, 900.0, 5600.0),                                                                             # wash room: cooler, brighter
        (1575.0, 1012.5, ROOM_H, 9.0, 700.0, 3000.0),                                                                             # store: dim
        (AXC, TRUNK_Y, GAL_TOP, 12.0, 650.0, 3000.0), (AXC, 675.0, GAL_TOP, 8.0, 600.0, 3000.0), (AXC, SOUTH_Y, GAL_TOP, 12.0, 650.0, 3000.0)):
    lamp(x, y, ceil, cd, radius, kelvin, ambient=bool(amb and amb[0]))

saved = "left to the host"
if not HOST:
    ppv = spawn(unreal.PostProcessVolume, HX / 2, HY / 2, 300.0)
    ppv.set_editor_property("unbound", True)
    st = ppv.get_editor_property("settings")
    for k, v in (("auto_exposure_method", unreal.AutoExposureMethod.AEM_HISTOGRAM),
                 ("auto_exposure_min_brightness", EXPOSURE_EV), ("auto_exposure_max_brightness", EXPOSURE_EV),
                 ("auto_exposure_bias", 0.0), ("vignette_intensity", 0.25), ("bloom_intensity", 0.15),
                 ("lumen_final_gather_quality", LUMEN_GATHER_QUALITY)):
        st.set_editor_property("override_" + k, True)
        st.set_editor_property(k, v)
    ppv.set_editor_property("settings", st)
    _common(ppv, "PostProcess_LockedExposure", RIG, RIG_TAG)

    # ------------------------------------------------------------ world settings + save
    ws = UES.get_editor_world().get_world_settings()
    ws.modify(True)
    ws.set_editor_property("default_game_mode", GM_CLS)
    UNDO.cancel()
    saved = LES.save_current_level()
acts = [a for a in EAS.get_all_level_actors() if unreal.Name(ZONE_TAG) in a.tags]
tris = 0
for a in acts:
    if isinstance(a, unreal.StaticMeshActor) and a.static_mesh_component.static_mesh:
        tris += a.static_mesh_component.static_mesh.get_num_triangles(0)
REPORT = "BUILT: %d %s + %d %s actor(s) in %s | %d triangles placed (static meshes) | %d furnishings; %d loose props with the kennels' bowls | grille ramp %.1f deg | starts %s | saved %s" % (
    len([a for a in acts if unreal.Name(TAG) in a.tags]), TAG,
    len([a for a in acts if unreal.Name(RIG_TAG) in a.tags]), RIG_TAG, MAP_NAME, tris, len(LAYOUT), N_LOOSE, RAMP,
    [tuple(round(v) for v in s) for s in STARTS], saved)
print(REPORT)
os.makedirs(os.path.join(PROJECT, "Saved", "Pound"), exist_ok=True)
with open(os.path.join(PROJECT, "Saved", "Pound", "catholding_host_build.txt" if HOST else "catholding_build.txt"), "w", encoding="utf-8") as fh:
    fh.write(REPORT + "\n")
