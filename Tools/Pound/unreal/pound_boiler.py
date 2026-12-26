# pound_boiler.py: the boiler room, a playable blockout inside Pound_Facility.  (2026-12-23)
#
# A layer in its own zone (tag PoundGen + Zone_BoilerRoom), like the Lockdown. It only ADDS actors, and only wipes its
# own: the shell, the doors, the room's own lamp and every other zone are left alone. The machine itself is C++
# (CatBoilerRoom.h); here stand the platforms, the stock, the lamps and the test route's two marks.
#
#   import unreal; exec(open(r"C:\Projects\CatVentures\Tools\Pound\unreal\pound_boiler.py").read())
#
# ROOM COORDINATES: the middle of the floor is (0, 0, 0), +y north, +x WEST, as in the C++ (the actor stands turned 180).
# facility_plan.py: room "Boiler", cells 19..23 x 5..9, basement; 870 clear, 450 high; south door at x -112, east door at y 337.
import unreal

MAP_NAME, ZONE_TAG, FOLDER = "Pound_Facility", "Zone_BoilerRoom", "Facility/Basement/BoilerRoom"
EAL = unreal.EditorAssetLibrary
EAS = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
LES = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
UES = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem)
assert UES.get_game_world() is None, "stop PIE first"
if UES.get_editor_world().get_name() != MAP_NAME:
    dirty = unreal.EditorLoadingAndSavingUtils.get_dirty_map_packages()
    assert not dirty, "the open map has unsaved changes: %s" % [p.get_name() for p in dirty]
    assert LES.load_level("/Game/Maps/" + MAP_NAME)
assert UES.get_editor_world().get_name() == MAP_NAME
UNDO = unreal.ScopedEditorTransaction("Pound generator (not kept in the undo history)")
UNDO.__enter__()


def _undo_guard(_dt):
    UNDO.cancel()
    unreal.unregister_slate_post_tick_callback(_UNDO_HANDLE)


_UNDO_HANDLE = unreal.register_slate_post_tick_callback(_undo_guard)

V, G = unreal.Vector, 225.0
OX, OY, OZ = 21 * G, 7 * G, -494.0
CUBE = unreal.load_object(None, "/Engine/BasicShapes/Cube.Cube")
CYL = unreal.load_object(None, "/Engine/BasicShapes/Cylinder.Cylinder")


def mat(n):
    m = unreal.load_object(None, "/Game/Pound/Materials/MI_Pound_%s.MI_Pound_%s" % (n, n))
    assert m, n
    return m


YEL, STL, DRK, CHAR, BLUE = (mat(n) for n in ("SafetyYellow", "Steel", "DarkGrey", "Charcoal", "ConduitBlue"))
ROOM_CLS = unreal.load_class(None, "/Script/CatVentures.CatBoilerRoom")
PROP_CLS = unreal.load_class(None, "/Script/CatVentures.CatLooseProp")
assert ROOM_CLS and PROP_CLS, "build the C++ first"

# ---------------------------------------------------------------- the stock's bodies: one drum, one block
# A loose prop is scaled evenly or not at all: the prop sync's way home does not hold for a turned prop with an uneven
# scale (it came back 116 cm off and was taken out of play, 2026-12-23). So the chock is a mesh of its own size.
PROTO = "/Game/Prototypes/BoilerRoom/"
# Imported from boiler_chock.obj beside this file, by a deferred AssetImportTask. (A mesh made with
# build_from_static_mesh_descriptions crashed the renderer as soon as the chock was swatted, 2026-12-23.)
CHOCK = unreal.load_object(None, PROTO + "SM_Boiler_ChockBox.SM_Boiler_ChockBox")
assert CHOCK and abs(CHOCK.get_bounding_box().max.x - 26.0) < 0.1, "import boiler_chock.obj as SM_Boiler_ChockBox first"
SMS = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem)
if CHOCK.get_material(0) != YEL or SMS.get_simple_collision_count(CHOCK) != 1:
    SMS.remove_collisions(CHOCK)
    SMS.add_simple_collisions(CHOCK, unreal.ScriptCollisionShapeType.BOX)
    CHOCK.set_material(0, YEL)
    EAL.save_asset(PROTO + "SM_Boiler_ChockBox", only_if_is_dirty=False)
GC = {}
for name, mesh, kilos in (("Barrel", CYL, 118.0), ("Chock", CHOCK, 9.0)):      # kilos at scale 1; a prop's own is that times its scale's volume
    path = "/Game/Prototypes/BoilerRoom/GC_Boiler_" + name
    gc = unreal.load_object(None, path + ".GC_Boiler_" + name) if EAL.does_asset_exist(path) else None
    if not gc or globals().get("BOILER_REBUILD_STOCK"):
        gc = gc or unreal.AssetToolsHelpers.get_asset_tools().create_asset("GC_Boiler_" + name, "/Game/Prototypes/BoilerRoom", unreal.GeometryCollection, None)
        assert unreal.CatPoundEditorLibrary.build_loose_collection(gc, mesh, kilos)
        EAL.save_asset(path, only_if_is_dirty=False)
        print("CREATED:", path)
    GC[name] = gc

gone = 0
for a in EAS.get_all_level_actors():
    if unreal.Name(ZONE_TAG) in a.tags:
        EAS.destroy_actor(a)
        gone += 1
print("DELETED: %d %s actor(s)" % (gone, ZONE_TAG))
MADE = []


def common(a, label, *tags):
    a.set_actor_label("Boiler_" + label)
    a.set_folder_path(unreal.Name(FOLDER))
    a.set_editor_property("tags", [unreal.Name(t) for t in ("PoundGen", ZONE_TAG) + tags])
    MADE.append(a)
    return a


def spawn(cls, x, y, z, yaw=0.0):
    a = EAS.spawn_actor_from_class(cls, V(OX - x, OY - y, OZ + z), unreal.Rotator(roll=0.0, pitch=0.0, yaw=yaw + 180.0))
    assert a, cls
    return a


def shape(label, mesh, x, y, z, size, m, solid, rot=None):
    a = spawn(unreal.StaticMeshActor, x, y, z)
    if rot:
        a.set_actor_rotation(rot, False)
    c = a.static_mesh_component
    c.set_static_mesh(mesh)
    c.set_material(0, m)
    a.set_actor_scale3d(V(*[s / 100.0 for s in size]))
    if solid:
        c.set_collision_response_to_channel(unreal.CollisionChannel.ECC_CAMERA, unreal.CollisionResponseType.ECR_IGNORE)
    else:
        c.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
    return common(a, label)


def box(label, x0, x1, y0, y1, z0, z1, m=STL, solid=True):
    assert x1 > x0 and y1 > y0 and z1 > z0, label
    return shape(label, CUBE, (x0 + x1) / 2.0, (y0 + y1) / 2.0, (z0 + z1) / 2.0, (x1 - x0, y1 - y0, z1 - z0), m, solid)


def platform(label, x0, x1, y0, y1, z0, z1):
    """steel to stand on, with a yellow nosing round it: where a cat can get up"""
    box(label, x0, x1, y0, y1, z0, z1, STL)
    for n, e in (("s", (x0 - 1, x1 + 1, y0 - 1, y0 + 5)), ("n", (x0 - 1, x1 + 1, y1 - 5, y1 + 1)), ("e", (x0 - 1, x0 + 5, y0, y1)), ("w", (x1 - 5, x1 + 1, y0, y1))):
        box("%s_edge_%s" % (label, n), *e, z0 - 0.5, z1 + 0.6, YEL, False)


def legs(label, xs, ys, top, w=8.0, foot=0.0, m=CHAR):
    for i, x in enumerate(xs):
        for j, y in enumerate(ys):
            box("%s_leg_%d%d" % (label, i, j), x, x + w, y, y + w, foot, top, m)


def pipe(label, x0, y0, z0, x1, y1, z1, d, m=STL):
    """a straight run along one axis; seen, not felt"""
    dx, dy, dz = abs(x1 - x0), abs(y1 - y0), abs(z1 - z0)
    assert sorted((dx, dy, dz))[1] < 0.01, label
    rot = unreal.Rotator(roll=0.0, pitch=90.0, yaw=0.0) if dx > 1 else unreal.Rotator(roll=90.0, pitch=0.0, yaw=0.0) if dy > 1 else unreal.Rotator(roll=0.0, pitch=0.0, yaw=0.0)
    return shape(label, CYL, (x0 + x1) / 2.0, (y0 + y1) / 2.0, (z0 + z1) / 2.0, (d, d, dx + dy + dz), m, False, rot)


# ---------------------------------------------------------------- the machine
machine = common(spawn(ROOM_CLS, 0, 0, 0), "Machine", "BoilerRoom")
machine.set_editor_property("bay", unreal.Name("BoilerRoom"))

# ---------------------------------------------------------------- where staff stand to load it. Open frames: the water is seen going by under them
platform("Chest", 62, 250, -195, -81, 37, 45)
box("Chest_body", 66, 246, -191, -85, 0, 37, CHAR)                      # condensate chest: the low take-off, and the way up
platform("Step", 256, 331, -304, -100, 110, 118)                  # the rack's loading step, beside its chock
legs("Step", (258, 321), (-302, -110), 110)
platform("Deck", 90, 331, -75, 256, 145, 155)                     # the loading deck: trolley, brake, the crane's landing
legs("Deck", (90, 242, 322), (-75, 248), 145)
platform("Gantry", 333, 434, -78, 162, 292, 300)                  # over the channel, for whoever hangs the sling
for i, y in enumerate((-74, 38, 150)):
    box("Gantry_hang_%d" % i, 333, 338, y, y + 5, 300, 450, CHAR, False)
    box("Gantry_beam_%d" % i, 333, 434, y, y + 8, 284, 292, CHAR, False)
# ---------------------------------------------------------------- staff ladders (seen, not felt: a cat jumps)
for lab, x, y, z0, z1 in (("deck", 180, -79, 0, 155), ("gantry", 331, -60, 155, 300)):
    along = lab == "deck"
    for s in (-17, 17):
        box("Ladder_%s_%d" % (lab, s), *((x + s - 2, x + s + 2, y - 3, y) if along else (x - 3, x, y + s - 2, y + s + 2)), z0, z1, STL, False)
    for k in range(int((z1 - z0) / 27)):
        z = z0 + 18 + 27 * k
        box("Ladder_%s_r%d" % (lab, k), *((x - 17, x + 17, y - 3, y) if along else (x - 3, x, y - 17, y + 17)), z, z + 3, STL, False)
# ---------------------------------------------------------------- pipe runs: supply to the channel, tank to pump, drum to the building
pipe("Supply_riser", 424, -372, 0, 424, -372, 420, 16)
pipe("Suction_a", -56, 300, 7, -178, 300, 7, 12, BLUE)
pipe("Suction_b", -178, 300, 7, -178, 62, 7, 12, BLUE)
pipe("Main_up", -383, -138, 305, -383, -425, 305, 22)
pipe("Main_down", -383, -425, 305, -383, -425, 450, 22)
pipe("Run_north", 430, 425, 412, -430, 425, 412, 20)
pipe("Run_north_2", 430, 427, 384, -430, 427, 384, 12)
pipe("Run_west", 427, 420, 425, 427, -430, 425, 14)
for i, x in enumerate((-300, 0, 300)):
    box("Run_hanger_%d" % i, x - 3, x + 3, 418, 430, 376, 450, CHAR, False)

# ---------------------------------------------------------------- the stock
def loose(kind, label, x, y, z, scale, weight, *tags):
    a = common(spawn(PROP_CLS, x, y, z), label, "BoilerRoom", *tags)
    a.get_editor_property("body").set_rest_collection(GC[kind])
    a.get_editor_property("body").set_material(0, YEL if kind == "Chock" else BLUE)      # the machine paints the barrels red when play starts
    a.set_actor_scale3d(V(*scale))
    a.set_editor_property("weight", weight)
    return a


def barrel(label, broad, x, y, base, place):
    s = 0.56 if broad else 0.40
    return loose("Barrel", label, x, y, base + s * 50.0, (s, s, s), 2.0 if broad else 1.0, "BoilerBarrel", place)


barrel("Barrel_rack_0", False, 379, -252, 142, "BoilerRack0")
barrel("Barrel_rack_1", False, 379, -300, 151, "BoilerRack1")
barrel("Barrel_trolley", True, 150, 205, 178, "BoilerTrolley")
barrel("Barrel_sling", False, 225, 379, 280, "BoilerSling")
barrel("Barrel_basket", False, 296, 142, 300.3, "BoilerBasket")
chock = loose("Chock", "Chock", 360, -213, 136 + 9.2, (1.0, 1.0, 1.0), 0.1, "BoilerChock")

# ---------------------------------------------------------------- lamps: working light; the room's own lamp stays as it is
for i, (x, y, z, cd) in enumerate(((-200, -190, 385, 13.0), (180, -250, 385, 13.0), (-190, 240, 385, 13.0), (170, 150, 400, 12.0), (380, 100, 262, 4.0))):
    a = spawn(unreal.PointLight, x, y, z)
    c = a.get_component_by_class(unreal.PointLightComponent)
    c.set_mobility(unreal.ComponentMobility.MOVABLE)
    c.set_editor_property("intensity_units", unreal.LightUnits.CANDELAS)
    c.set_editor_property("intensity", cd)
    c.set_editor_property("attenuation_radius", 900.0 if i < 4 else 420.0)
    c.set_editor_property("light_color", unreal.Color(r=255, g=240, b=220, a=255))
    c.set_editor_property("cast_shadows", False)                  # shadowed lamps are this building's known cost; the room's own casts them
    common(a, "Lamp_%d" % i)

# ---------------------------------------------------------------- the test route's marks (cat.Boiler.Go south | east); nothing in play uses them
common(spawn(unreal.TargetPoint, -112, -560, 40, 90), "Go_south", "BoilerGo_south")
common(spawn(unreal.TargetPoint, -560, 337, 40, 0), "Go_east", "BoilerGo_east")

MADE = [a for a in MADE if a]
UNDO.cancel()
print("BUILT %s: %d actors | saved %s" % (ZONE_TAG, len(MADE), LES.save_current_level()))
