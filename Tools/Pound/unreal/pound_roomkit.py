# Pound_RoomKit: a corner of the cat hall assembled ONLY from kit pieces.  (2026-12-15, kit batch 1)
#
# The review map for the architecture kit: the same bay the Blender build renders (build_arch.py), closed
# on all four sides so it can be lit and played. Hall 900 x 900 on the 225 grid, 900 high; two tiers of
# industrial windows in the north and west walls; a 450-high room behind a kit door; two kennel banks.
# Every actor is generated (tag PoundGen, lighting PoundRig): change a number here and run it again,
# do not move generated actors by hand.
#
#   import unreal; exec(open(r"C:\Projects\CatVentures\Tools\Pound\unreal\pound_roomkit.py").read())
#
# Axes: Unreal X to the right, +Y into the hall (the windowed "north" wall is on Y = 0, the "west" wall
# on X = 0), Z up. Positions are native cm. Kit meshes keep Blender's X and Z; their Y is flipped.

import json
import math
import os

import unreal

MAP_NAME = "Pound_RoomKit"
MAP_PATH = "/Game/Maps/" + MAP_NAME
TAG, RIG_TAG = "PoundGen", "PoundRig"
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

PROJECT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())
MANIFEST_DIR = os.path.join(PROJECT, "Tools", "Pound", "manifest")      # tracked; written by the Blender builds
with open(os.path.join(MANIFEST_DIR, "arch_manifest.json"), "r", encoding="utf-8") as fh:
    ARCH = json.load(fh)
with open(os.path.join(MANIFEST_DIR, "kit_manifest.json"), "r", encoding="utf-8") as fh:
    KIT = json.load(fh)


def _asset(path):
    ob = unreal.load_object(None, "%s.%s" % (path, path.rsplit("/", 1)[1]))
    assert ob, "missing asset %s" % path
    return ob


MESH = {v["key"]: _asset("/Game/Pound/Meshes/" + name) for name, v in ARCH["assets"].items()}
KMESH = {v["key"]: _asset("/Game/Pound/Meshes/" + name) for name, v in KIT["assets"].items()}
CUBE = unreal.load_object(None, "/Engine/BasicShapes/Cube.Cube")
GM_CLS = unreal.load_class(None, "/Game/Core/GM_CatVentures.GM_CatVentures_C")
GROUND_MAT = _asset("/Game/Pound/Materials/MI_Pound_Concrete")

G = ARCH["grid"]["plan"]                         # 225
T = ARCH["grid"]["tier"]                         # 225
NX, NY, TIERS = 4, 4, 4                          # hall: 900 x 900, 900 high
ROOM_H = ARCH["grid"]["room_height"]             # 450
W, H, DEPTH = KIT["module"]["w"], KIT["module"]["h"], KIT["module"]["depth"]
PLINTH_H = KIT["module"]["plinth_h"]
SOCK = KIT["sockets_from_module_origin"]
STANDOFF = 28.0                                  # a bank's back clears the columns and the dado rail


def _common(a, label, folder, tag=TAG):
    a.set_actor_label(label)
    a.set_folder_path(unreal.Name(folder))
    a.set_editor_property("tags", [unreal.Name(tag)])


def put(key, x, y, z, label, folder, yaw=0.0):
    a = EAS.spawn_actor_from_class(unreal.StaticMeshActor, unreal.Vector(x, y, z), unreal.Rotator(roll=0.0, pitch=0.0, yaw=yaw))
    a.static_mesh_component.set_static_mesh(MESH[key])
    _common(a, label, folder)
    return a


class Frame:
    """Placement frame for the kennel kit (the same as in pound_kitreview.py): positions in the kit's own
    axes - X right, front at -Y, Z up - converted to Unreal here."""

    def __init__(self, x, y, z, yaw):
        self.o, self.yaw = (x, y, z), yaw
        self.c, self.sn = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))

    def world(self, p):
        lx, ly, lz = p[0], -p[1], p[2]
        return unreal.Vector(self.o[0] + lx * self.c - ly * self.sn, self.o[1] + lx * self.sn + ly * self.c, self.o[2] + lz)

    def place(self, key, p, label, folder, turn=0.0, flip=False):
        rot = unreal.Rotator(roll=0.0, pitch=180.0 if flip else 0.0, yaw=self.yaw - turn)
        a = EAS.spawn_actor_from_class(unreal.StaticMeshActor, self.world(p), rot)
        a.static_mesh_component.set_static_mesh(KMESH[key])
        _common(a, label, folder)
        return a


def bank(fr, name, folder, cols, tiers, doors):
    """A kennel bank, as in pound_kitreview.py. doors[(col, tier)] = opening angle; 0 = closed (blocker mesh)."""
    fr.place("plinth%d" % cols, (0, 0, 0), name + "_Plinth", folder)
    fr.place("cap%d" % cols, (0, 0, PLINTH_H + tiers * H), name + "_Cap", folder)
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
            deg = doors.get((c, t), 0.0)
            d = fr.place("door" if deg else "door_closed", (cx + SOCK["door_hinge"][0], SOCK["door_hinge"][1], tz + SOCK["door_hinge"][2]),
                         tag + ("_Door" if deg else "_DoorClosed"), folder, turn=deg)
            d.static_mesh_component.set_collision_response_to_channel(unreal.CollisionChannel.ECC_CAMERA, unreal.CollisionResponseType.ECR_IGNORE)
            fr.place("bed", (cx + SOCK["bed"][0], SOCK["bed"][1], tz + SOCK["bed"][2]), tag + "_Bed", folder)
            fr.place("bowl", (cx + SOCK["bowl"][0], SOCK["bowl"][1], tz + SOCK["bowl"][2]), tag + "_Bowl", folder)


# ---------------------------------------------------------------- wipe the previous build
gone = 0
for a in EAS.get_all_level_actors():
    if unreal.Name(TAG) in a.tags or unreal.Name(RIG_TAG) in a.tags or unreal.Name("PoundTemp") in a.tags:
        EAS.destroy_actor(a)
        gone += 1
print("DELETED: %d generated actor(s)" % gone)

# ---------------------------------------------------------------- the hall
HX, HY, HZ = NX * G, NY * G, TIERS * T
F_FLOOR, F_CEIL, F_WALL, F_STRUCT, F_KENNEL = "Pound/Floor", "Pound/Ceiling", "Pound/Walls", "Pound/Structure", "Pound/Kennels"
DRAIN_ROW = 2
for i in range(NX):
    for j in range(NY):
        x, y = G / 2 + G * i, G / 2 + G * j
        put("floor_drain" if j == DRAIN_ROW else "floor", x, y, 0.0, "Floor_%d_%d" % (i, j), F_FLOOR)
        put("ceiling", x, y, HZ, "Ceiling_%d_%d" % (i, j), F_CEIL)
DOOR_BAY = 3
for i in range(NX):
    x = G / 2 + G * i
    if i == DOOR_BAY:                                                                                 # windowed wall
        put("wall_door", x, 0.0, 0.0, "North_%d_door" % i, F_WALL)
        put("beam", x, 0.0, 2 * T, "North_%d_beam_sill" % i, F_STRUCT)
    elif i == DOOR_BAY - 1:                           # the 450 room is behind this bay too: solid to its ceiling
        put("wall", x, 0.0, 0.0, "North_%d_wall" % i, F_WALL)
        put("beam", x, 0.0, 2 * T, "North_%d_beam_sill" % i, F_STRUCT)
    else:
        put("wall_low", x, 0.0, 0.0, "North_%d_low" % i, F_WALL)
        put("window", x, 0.0, T, "North_%d_window_a" % i, F_WALL)
        put("beam", x, 0.0, T, "North_%d_beam_sill" % i, F_STRUCT)
    put("window", x, 0.0, 2 * T, "North_%d_window_b" % i, F_WALL)
    put("window", x, 0.0, 3 * T, "North_%d_window_c" % i, F_WALL)
    put("beam", x, 0.0, HZ, "North_%d_beam_top" % i, F_STRUCT)
    put("wall", x, HY, 0.0, "South_%d_wall" % i, F_WALL)                                              # closed wall
    put("wall_upper", x, HY, 2 * T, "South_%d_upper_a" % i, F_WALL)
    put("wall_upper", x, HY, 3 * T, "South_%d_upper_b" % i, F_WALL)
    put("beam", x, HY, 2 * T, "South_%d_beam_a" % i, F_STRUCT)
    put("beam", x, HY, HZ, "South_%d_beam_b" % i, F_STRUCT)
for j in range(NY):
    y = G / 2 + G * j
    put("wall_low", 0.0, y, 0.0, "West_%d_low" % j, F_WALL, yaw=90.0)
    put("beam", 0.0, y, T, "West_%d_beam_sill" % j, F_STRUCT, yaw=90.0)
    for k in (1, 2, 3):
        put("window", 0.0, y, k * T, "West_%d_window_%d" % (j, k), F_WALL, yaw=90.0)
    put("beam", 0.0, y, HZ, "West_%d_beam_top" % j, F_STRUCT, yaw=90.0)
    put("wall", HX, y, 0.0, "East_%d_wall" % j, F_WALL, yaw=90.0)
    put("wall_upper", HX, y, 2 * T, "East_%d_upper_a" % j, F_WALL, yaw=90.0)
    put("wall_upper", HX, y, 3 * T, "East_%d_upper_b" % j, F_WALL, yaw=90.0)
    put("beam", HX, y, 2 * T, "East_%d_beam_a" % j, F_STRUCT, yaw=90.0)
    put("beam", HX, y, HZ, "East_%d_beam_b" % j, F_STRUCT, yaw=90.0)
nodes = [(G * i, y) for i in range(NX + 1) for y in (0.0, HY)] + [(x, G * j) for j in range(1, NY) for x in (0.0, HX)]
for k, (x, y) in enumerate(nodes):
    put("column", x, y, 0.0, "Column_%d" % k, F_STRUCT)
    put("column_upper", x, y, 2 * T, "Column_%d_upper_a" % k, F_STRUCT)
    put("column_upper", x, y, 3 * T, "Column_%d_upper_b" % k, F_STRUCT)

# ---------------------------------------------------------------- the 450 room behind the door (two bays by one)
F_ROOM = "Pound/Room450"
RX0, RX1, RY = G * 2, G * 4, -G
for i in (2, 3):
    x = G / 2 + G * i
    put("floor", x, -G / 2, 0.0, "Room_floor_%d" % i, F_ROOM)
    put("ceiling", x, -G / 2, ROOM_H, "Room_ceiling_%d" % i, F_ROOM)
    put("wall", x, RY, 0.0, "Room_north_%d" % i, F_ROOM)
put("wall", RX0, -G / 2, 0.0, "Room_west", F_ROOM, yaw=90.0)
put("wall", RX1, -G / 2, 0.0, "Room_east", F_ROOM, yaw=90.0)
for k, x in enumerate((RX0, RX0 + G, RX1)):
    put("column", x, RY, 0.0, "Room_column_%d" % k, F_ROOM)

# ---------------------------------------------------------------- kennels
bank(Frame(STANDOFF, G * 1.5, 0.0, -90.0), "KWest", F_KENNEL, 2, 3, {(0, 1): 84.0, (1, 0): 81.0, (1, 2): 24.0})
bank(Frame(G * 1.5, STANDOFF, 0.0, 0.0), "KNorth", F_KENNEL, 2, 2, {(1, 0): 84.0})

# ---------------------------------------------------------------- outside, spawns
g = EAS.spawn_actor_from_class(unreal.StaticMeshActor, unreal.Vector(HX / 2, HY / 2, -40.0))
g.static_mesh_component.set_static_mesh(CUBE)
g.static_mesh_component.set_material(0, GROUND_MAT)
g.set_actor_scale3d(unreal.Vector(4000.0, 4000.0, 0.5))
_common(g, "Ground_Outside", "Pound/Outside")
for i, (dx, dy) in enumerate(((0, 0), (90, 0), (0, 90), (90, 90))):
    a = EAS.spawn_actor_from_class(unreal.PlayerStart, unreal.Vector(600.0 + dx, 640.0 + dy, 60.0), unreal.Rotator(roll=0.0, pitch=0.0, yaw=-135.0))
    _common(a, "PlayerStart_%d" % (i + 1), "Pound/Spawns")

# ---------------------------------------------------------------- lighting
# Low warm sun through the west windows, travelling along the north wall so it rakes the kennel fronts
# there and lays the window bars across the floor (the reference's light, and Sean's raking-sun ask).
SUN_ELEV, SUN_YAW, SUN_LUX = 30.0, 28.0, 11.0
SKY_INTENSITY, EXPOSURE_EV, LUMEN_GATHER_QUALITY = 2.0, 1.7, 2.0     # far more glass than the rig hall: darker exposure, less sky
LAMP_CD, LAMP_K = 30.0, 5800.0
RIG = "Pound/Lighting"
sun = EAS.spawn_actor_from_class(unreal.DirectionalLight, unreal.Vector(-600, -600, 1400), unreal.Rotator(roll=0.0, pitch=-SUN_ELEV, yaw=SUN_YAW))
sc = sun.get_component_by_class(unreal.DirectionalLightComponent)
sc.set_mobility(unreal.ComponentMobility.MOVABLE)
sc.set_intensity(SUN_LUX)
sc.set_light_color(unreal.LinearColor(1.0, 0.85, 0.66, 1.0))
sc.set_editor_property("light_source_angle", 1.4)
_common(sun, "Sun", RIG, RIG_TAG)
_common(EAS.spawn_actor_from_class(unreal.SkyAtmosphere, unreal.Vector(0, 0, 0)), "SkyAtmosphere", RIG, RIG_TAG)
sky = EAS.spawn_actor_from_class(unreal.SkyLight, unreal.Vector(HX / 2, HY / 2, 1300))
kc = sky.get_component_by_class(unreal.SkyLightComponent)
kc.set_mobility(unreal.ComponentMobility.MOVABLE)
kc.set_editor_property("real_time_capture", True)
kc.set_intensity(SKY_INTENSITY)
_common(sky, "SkyLight", RIG, RIG_TAG)


def lamp(n, x, y, ceil, cd, radius=1700.0):
    put("light", x, y, ceil, "Light_%d" % n, F_CEIL)
    r = EAS.spawn_actor_from_class(unreal.RectLight, unreal.Vector(x, y, ceil - 12.0), unreal.Rotator(roll=0.0, pitch=-90.0, yaw=0.0))
    rc = r.get_component_by_class(unreal.RectLightComponent)
    rc.set_mobility(unreal.ComponentMobility.MOVABLE)
    rc.set_editor_property("intensity_units", unreal.LightUnits.CANDELAS)
    rc.set_intensity(cd)
    rc.set_editor_property("source_width", 114.0)
    rc.set_editor_property("source_height", 24.0)
    rc.set_editor_property("barn_door_angle", 88.0)
    rc.set_attenuation_radius(radius)
    rc.set_editor_property("use_temperature", True)
    rc.set_editor_property("temperature", LAMP_K)
    _common(r, "Lamp_%d" % n, RIG, RIG_TAG)


n = 0
for (i, j) in ((1, 1), (3, 1), (1, 3), (3, 3)):
    n += 1
    lamp(n, G * i, G / 2 + G * j, HZ, LAMP_CD)
n += 1
lamp(n, G * 3, -G / 2, ROOM_H, 16.0, radius=900.0)

ppv = EAS.spawn_actor_from_class(unreal.PostProcessVolume, unreal.Vector(HX / 2, HY / 2, 300))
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

# ---------------------------------------------------------------- world settings + save
ws = UES.get_editor_world().get_world_settings()
ws.modify(True)
ws.set_editor_property("default_game_mode", GM_CLS)
saved = LES.save_current_level()
acts = EAS.get_all_level_actors()
tris = 0
for a in acts:
    if isinstance(a, unreal.StaticMeshActor) and a.static_mesh_component.static_mesh:
        tris += a.static_mesh_component.static_mesh.get_num_triangles(0)
print("BUILT: %d %s + %d %s actor(s) in %s | %d triangles placed | saved %s" % (
    len([a for a in acts if unreal.Name(TAG) in a.tags]), TAG,
    len([a for a in acts if unreal.Name(RIG_TAG) in a.tags]), RIG_TAG, MAP_NAME, tris, saved))
