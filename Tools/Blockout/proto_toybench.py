# Proto_ToyBench: M0 of The All Clear, the Toy Bench.  (2026-12-22)
#
# Eight bays side by side, plain shapes: the swat yard, two sliding slabs, the basket lift, the High Striker, the drum
# tank, Fetch, and (2026-12-23) the boiler room and its flume. The toys are C++ (CatToyBench.h, CatToyFlume.h). The map was made once with LevelEditorSubsystem.new_level.
#
#   import unreal; exec(open(r"C:\Projects\CatVentures\Tools\Blockout\proto_toybench.py").read())
#
# Idempotent: everything it makes carries the tag ToyGen and is deleted before a rebuild. Change a number and re-run.
# Every bay opens towards -Y; a toy's X runs along its back wall and its Y towards that wall.

import unreal

MAP_NAME, TAG = "Proto_ToyBench", "ToyGen"
EAL = unreal.EditorAssetLibrary
EAS = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
LES = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
UES = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem)
assert UES.get_editor_world().get_name() == MAP_NAME, "open %s first" % MAP_NAME
assert UES.get_game_world() is None, "stop PIE first"

V = unreal.Vector
CUBE = unreal.load_object(None, "/Engine/BasicShapes/Cube.Cube")
MAT = {k: unreal.load_object(None, "/Game/Pound/Materials/MI_Pound_%s.MI_Pound_%s" % (n, n)) for k, n in
       {"floor": "Concrete", "wall": "Steel", "yellow": "SafetyYellow"}.items()}
print("materials:", {k: bool(v) for k, v in MAT.items()})
CLS = {n: unreal.load_class(None, "/Script/CatVentures." + n) for n in
       ("CatToySlab", "CatToyLift", "CatToyStriker", "CatToyTank", "CatToyBoiler", "CatToyFlume", "CatToyRing", "CatToyLauncher", "CatToyButton", "CatLooseProp")}
GM = unreal.load_class(None, "/Game/Core/GM_PoundAdventure.GM_PoundAdventure_C")
assert all(CLS.values()) and GM, CLS

# ---------------------------------------------------------------- balls and drums: engine shapes as loose props
GC_DIR = "/Game/Prototypes/ToyBench"
SHAPES = {   # name: (engine mesh, size in cm, kilos, weight in cats, material)
    "Ball":      ("Sphere",   (26, 26, 26),  7.0, 0.15, "/Game/Materials/M_PowerPlug.M_PowerPlug"),
    "DrumSmall": ("Cylinder", (42, 42, 48), 10.0, 1.00, "/Game/Pound/Materials/MI_Pound_ConduitBlue.MI_Pound_ConduitBlue"),
    "DrumLarge": ("Cylinder", (60, 60, 60), 18.0, 2.00, "/Game/Materials/M_Destructible.M_Destructible"),
}
GC = {}
for name, (mesh, size, kilos, weight, mat) in SHAPES.items():
    path = "%s/GC_Toy_%s" % (GC_DIR, name)
    gc = unreal.load_object(None, path + ".GC_Toy_" + name) if EAL.does_asset_exist(path) else None
    if not gc:
        gc = unreal.AssetToolsHelpers.get_asset_tools().create_asset("GC_Toy_" + name, GC_DIR, unreal.GeometryCollection, None)
        # a collection's mass is its asset's at every scale: the real one is that times the scale's volume
        volume = size[0] * size[1] * size[2] / 1e6
        assert unreal.CatPoundEditorLibrary.build_loose_collection(gc, unreal.load_object(None, "/Engine/BasicShapes/%s.%s" % (mesh, mesh)), kilos / volume)
        EAL.save_asset(path, only_if_is_dirty=False)
        print("CREATED:", path)
    GC[name] = gc
KIT = {"Bucket": 0.60, "Box_A": 0.40, "Box_B": 0.25, "Bowl_A": 0.10, "Tub": 0.30, "Bottle_Spray": 0.05, "Sign_WetFloor": 0.15}
for k in KIT:
    GC[k] = unreal.load_object(None, "/Game/Pound/Loose/GC_Pound_%s.GC_Pound_%s" % (k, k))
    assert GC[k], k

# ---------------------------------------------------------------- helpers
def common(a, label, folder, tags=()):
    a.set_actor_label(label)
    a.set_folder_path(unreal.Name("ToyBench/" + folder))
    a.set_editor_property("tags", list(a.tags) + [unreal.Name(TAG)] + [unreal.Name(t) for t in tags])
    return a

def spawn(cls, x, y, z, yaw=0.0):
    a = EAS.spawn_actor_from_class(cls, V(x, y, z), unreal.Rotator(roll=0.0, pitch=0.0, yaw=float(yaw)))
    assert a, cls
    return a

def box(label, folder, x0, x1, y0, y1, z0, z1, mat="floor"):
    assert x1 > x0 and y1 > y0 and z1 > z0, label
    a = EAS.spawn_actor_from_class(unreal.StaticMeshActor, V((x0 + x1) / 2.0, (y0 + y1) / 2.0, (z0 + z1) / 2.0))
    a.static_mesh_component.set_static_mesh(CUBE)
    if MAT.get(mat):
        a.static_mesh_component.set_material(0, MAT[mat])
    a.set_actor_scale3d(V((x1 - x0) / 100.0, (y1 - y0) / 100.0, (z1 - z0) / 100.0))
    return common(a, label, folder)

def sign(text, folder, x, y, z, size=26, color=(255, 255, 255)):
    a = spawn(unreal.TextRenderActor, x, y, z, -90)
    t = a.text_render
    t.set_editor_property("text", unreal.Text(text))
    t.set_editor_property("world_size", float(size))
    t.set_editor_property("horizontal_alignment", unreal.HorizTextAligment.EHTA_CENTER)
    t.set_editor_property("vertical_alignment", unreal.VerticalTextAligment.EVRTA_TEXT_BOTTOM)
    t.set_editor_property("text_render_color", unreal.Color(r=color[0], g=color[1], b=color[2], a=255))
    return common(a, "Sign_" + "".join(c if c.isalnum() else "_" for c in text)[:40], folder)

def loose(key, label, bay, x, y, z, yaw=0.0, tags=()):
    """z = what it stands on. The kit's pivots are at the base, the engine shapes' in the middle."""
    shape = SHAPES.get(key)
    a = spawn(CLS["CatLooseProp"], x, y, z + (shape[1][2] / 2.0 + 0.5 if shape else 0.0), yaw)
    body = a.get_editor_property("body")
    body.set_rest_collection(GC[key])
    if shape:
        a.set_actor_scale3d(V(*[s / 100.0 for s in shape[1]]))
        m = unreal.load_object(None, shape[4])
        if m:
            body.set_material(0, m)
    a.set_editor_property("weight", shape[3] if shape else KIT[key])
    return common(a, label, bay, (bay,) + tuple(tags))

def toy(cls, label, bay, x, y, z=0.0, yaw=0.0, **props):
    a = spawn(CLS[cls], x, y, z, yaw)
    a.set_editor_property("bay", unreal.Name(bay))
    for k, v in props.items():
        a.set_editor_property(k, v)
    return common(a, label, bay)

def bay_front(bay, title, how, cx):
    sign(title, bay, cx, DEPTH - 2, 330, 70)
    if how:
        sign(how, bay, cx, DEPTH - 2, 285, 32, (255, 220, 120))
    toy("CatToyButton", "Reset_" + bay, bay, cx - 560, 60, 0, -90)
    common(spawn(unreal.TargetPoint, cx, -160, 40, 90), "Go_" + bay, bay, ("ToyGo_" + bay,))

removed = 0
for a in EAS.get_all_level_actors():
    if unreal.Name(TAG) in a.tags:
        EAS.destroy_actor(a)
        removed += 1
print("DELETED: %d" % removed)

# ---------------------------------------------------------------- the hall
W, DEPTH, FRONT = 1440, 1500, -900
BAYS = ["Swat", "Slab", "Lift", "Striker", "Tank", "Launcher", "Hybrid", "Flume"]
CX = {b: W * i + W / 2.0 for i, b in enumerate(BAYS)}
XE = W * len(BAYS)
box("Floor", "Hall", -30, XE + 30, FRONT - 30, DEPTH + 30, -30, 0)
box("Wall_N", "Hall", -30, XE + 30, DEPTH, DEPTH + 30, 0, 640, "wall")
box("Wall_S", "Hall", -30, XE + 30, FRONT - 30, FRONT, 0, 640, "wall")
box("Wall_W", "Hall", -30, 0, FRONT, DEPTH, 0, 640, "wall")
box("Wall_E", "Hall", XE, XE + 30, FRONT, DEPTH, 0, 640, "wall")
for i in range(1, len(BAYS)):
    box("Divider_%d" % i, "Hall", W * i - 10, W * i + 10, 0, DEPTH, 0, 640 if i >= 6 else 260, "wall")   # bay 6 keeps the full wall it had: no ball flies into 7

# ---------------------------------------------------------------- 1. the swat yard
b, cx = "Swat", CX["Swat"]
bay_front(b, "1  SWAT YARD", "move it, then swat it from every side - swat the green button to compare", cx)
old_new = toy("CatToyButton", "SwatOldNew", b, cx - 380, 60, 0, -90)
old_new.set_editor_property("action", type(old_new.get_editor_property("action")).SWAT_OLD_NEW)
for i, k in enumerate(("Bucket", "Box_A", "Bowl_A", "Tub", "Bottle_Spray", "Sign_WetFloor")):
    loose(k, "Swat_" + k, b, cx - 450 + 180 * i, 450, 0)
loose("Ball", "Swat_Ball", b, cx - 150, 700, 0, tags=("Ball",))
loose("DrumSmall", "Swat_Drum", b, cx + 150, 700, 0)
box("Swat_Table", b, cx - 250, cx + 250, 1000, 1150, 0, 90, "yellow")
for i, k in enumerate(("Bottle_Spray", "Bowl_A", "Box_B", "Bottle_Spray", "Bowl_A")):
    loose(k, "Swat_Table_%d" % i, b, cx - 200 + 100 * i, 1070, 90)

# ---------------------------------------------------------------- 2. the slabs
b, cx = "Slab", CX["Slab"]
bay_front(b, "2  RIDE THE SLAB", "ride, walk about, jump off and back on", cx)
toy("CatToySlab", "Slab_Up", b, cx - 330, 600, 8, travel=V(0, 0, 300))
box("Slab_Up_Ledge", b, cx - 440, cx - 220, 720, 1000, 0, 308)
toy("CatToySlab", "Slab_Across", b, cx + 280, 420, 100, travel=V(0, 680, 0), travel_seconds=5.0)
box("Slab_Across_A", b, cx + 160, cx + 400, 100, 300, 0, 100)
box("Slab_Across_B", b, cx + 160, cx + 400, 1220, 1420, 0, 100)

# ---------------------------------------------------------------- 3. the lift
b, cx = "Lift", CX["Lift"]
bay_front(b, "3  THE BASKET LIFT", "get into the yellow basket - then the orange cradle is worth climbing to", cx)
lx, ly = cx - 20, 700
toy("CatToyLift", "Lift", b, lx, ly)
def rest(n, x0, x1, y0, y1, top):
    box("Rest_%d" % n, b, lx + x0, lx + x1, ly + y0, ly + y1, top - 14, top)
    for i, (px, py) in enumerate(((x0 + 5, y1 - 5), (x1 - 5, y1 - 5))):
        box("Rest_%d_leg%d" % (n, i), b, lx + px - 5, lx + px + 5, ly + py - 5, ly + py + 5, 0, top - 14, "wall")
rest(1, -540, -330, -300, -110, 130)
rest(2, -540, -330, -80, 90, 260)
rest(3, -310, -95, 110, 270, 390)
rest(4, -290, -90, -70, 70, 510)
rest(5, -70, 145, 95, 250, 620)
box("Roof", b, lx + 100, lx + 560, ly + 275, ly + 560, 700, 1002)
for i, (px, py) in enumerate(((105, 545), (545, 545))):
    box("Roof_leg%d" % i, b, lx + px, lx + px + 12, ly + py, ly + py + 12, 0, 700, "wall")
box("Roof_Prize", b, lx + 280, lx + 380, ly + 380, ly + 460, 1002, 1024, "yellow")
loose("DrumSmall", "Lift_Ballast", b, cx + 380, 300, 0)

# ---------------------------------------------------------------- 4. the High Striker
b, cx = "Striker", CX["Striker"]
bay_front(b, "4  HIGH STRIKER", "land on the yellow pad: the water leaps as high as you fell from. Stop it in the brass", cx)
sx, sy = cx - 160, 700
toy("CatToyStriker", "Striker", b, sx, sy)
box("Shelf_Low", b, sx - 340, sx - 130, sy - 75, sy + 80, 169, 183)
box("Shelf_Low_leg", b, sx - 340, sx - 326, sy - 75, sy + 80, 0, 169, "wall")
box("Shelf_High", b, sx - 330, sx + 110, sy + 90, sy + 240, 374, 388)
box("Shelf_High_leg", b, sx - 330, sx + 110, sy + 228, sy + 240, 0, 374, "wall")
box("Roost", b, sx + 540, sx + 720, sy - 80, sy + 80, 316, 330, "yellow")
box("Roost_leg", b, sx + 706, sx + 720, sy - 80, sy + 80, 0, 316, "wall")
loose("Box_A", "Striker_Box_1", b, sx + 330, sy - 330, 0)
loose("Box_A", "Striker_Box_2", b, sx + 430, sy - 330, 0)
loose("Bucket", "Striker_Bucket", b, sx + 530, sy - 330, 0)

# ---------------------------------------------------------------- 5. the drum tank
b, cx = "Tank", CX["Tank"]
bay_front(b, "5  DRUM TANK", "drums raise the water, the water raises the pipe - the yellow pedal throws one back", cx)
tx, ty = cx, 600
toy("CatToyTank", "Tank", b, tx, ty)
box("Tank_Shelf", b, tx - 138, tx + 138, ty + 71, ty + 330, 0, 95)
box("Tank_Shelf_back", b, tx - 138, tx + 150, ty + 330, ty + 342, 0, 150, "wall")
box("Tank_Shelf_end", b, tx + 138, tx + 150, ty + 71, ty + 330, 0, 150, "wall")
box("Tank_Step", b, tx - 260, tx - 138, ty + 180, ty + 330, 0, 50, "yellow")
box("Tank_Shelf_lip", b, tx - 138, tx - 126, ty + 71, ty + 200, 95, 130, "wall")
loose("DrumSmall", "Tank_Small_1", b, tx - 80, ty + 125, 95)
loose("DrumSmall", "Tank_Small_2", b, tx - 5, ty + 145, 95)
loose("DrumLarge", "Tank_Large", b, tx + 80, ty + 130, 95)

# ---------------------------------------------------------------- 6. Fetch
b, cx = "Launcher", CX["Launcher"]
bay_front(b, "6  FETCH", "swat the launcher round, drop a ball in the dish - through the ring", cx)
ring = toy("CatToyRing", "Ring", b, cx, 1180, 0, 90)
toy("CatToyLauncher", "Launcher", b, cx, 300, 0, 90, ring=ring)
for i, (dx, y) in enumerate(((-170, 220), (-200, 300), (170, 220), (200, 300))):
    loose("Ball", "Fetch_Ball_%d" % (i + 1), b, cx + dx, y, 0, tags=("Ball",))

# ---------------------------------------------------------------- 7. the boiler room: ballast and a landing in one machine
b, cx = "Hybrid", CX["Hybrid"]
bay_front(b, "7  BOILER ROOM", "", cx)
hx, hy = cx - 240, 650
toy("CatToyBoiler", "Boiler", b, hx, hy)
box("Hybrid_Low", b, hx - 330, hx - 130, hy - 170, hy - 5, 146, 160)
box("Hybrid_Low_leg", b, hx - 330, hx - 316, hy - 170, hy - 5, 0, 146, "wall")
box("Hybrid_High", b, hx - 330, hx - 130, hy + 45, hy + 215, 326, 340)   # 180 above the low ledge: a full jump clears it with 60 to spare
box("Hybrid_High_leg", b, hx - 330, hx - 316, hy + 45, hy + 215, 0, 326, "wall")
# the loading shelf, level with the tank's rim; walls at its back and ends stop a drum that comes flying
box("Hybrid_Shelf", b, hx + 307, hx + 543, hy + 108, hy + 320, 0, 64)
box("Hybrid_Shelf_back", b, hx + 295, hx + 555, hy + 320, hy + 332, 0, 124, "wall")
box("Hybrid_Shelf_endL", b, hx + 295, hx + 307, hy + 108, hy + 320, 0, 64, "wall")
# glass above it, as the tank has: whoever swats the drum in sees the socket ride up behind it
glass = box("Hybrid_Shelf_glassL", b, hx + 295, hx + 307, hy + 108, hy + 320, 64, 92, "wall")
glass.static_mesh_component.set_visibility(False)
glass.static_mesh_component.set_collision_response_to_channel(unreal.CollisionChannel.ECC_CAMERA, unreal.CollisionResponseType.ECR_IGNORE)
box("Hybrid_Shelf_railL", b, hx + 299, hx + 303, hy + 108, hy + 320, 88, 92, "wall")
box("Hybrid_Shelf_endR", b, hx + 543, hx + 555, hy + 108, hy + 320, 0, 124, "wall")
drum = loose("DrumSmall", "Hybrid_Drum", b, hx + 425, hy + 185, 64, tags=("HybridDrum",))
# scaled evenly: a drum stretched one way misses its place when it is put back lying down, and is taken out of the game
drum.set_actor_scale3d(V(0.45, 0.45, 0.45))
drum.set_actor_location(V(hx + 425, hy + 185, 64 + 22.5 + 0.5), False, False)
drum.get_editor_property("body").set_material(0, unreal.load_object(None, SHAPES["DrumLarge"][4]))   # orange: seen against the water

# ---------------------------------------------------------------- 8. the flume, in a room of the Boiler's own size
# Tools/Pound/facility_plan.py, room "Boiler": 4 x 4 modules of 225, 870 clear, 450 high. North is +Y, west is +X.
# South door in the third cell from the west, east door in the north cell; 225 stays clear between them along both walls.
b, cx = "Flume", CX["Flume"]
fx, fy = cx, 650
CLEAR, OUT, CEIL, DOOR_H, HALF = 435, 465, 450, 307.5, 67.5
S_DOOR, E_DOOR = -112.5, 337.5
def rbox(label, x0, x1, y0, y1, z0, z1, mat="wall"):
    return box("Flume_" + label, b, fx + x0, fx + x1, fy + y0, fy + y1, z0, z1, mat)
rbox("Wall_N", -OUT, OUT, CLEAR, OUT, 0, CEIL)
rbox("Wall_W", CLEAR, OUT, -CLEAR, CLEAR, 0, CEIL)
rbox("Wall_S1", -OUT, S_DOOR - HALF, -OUT, -CLEAR, 0, CEIL)
rbox("Wall_S2", S_DOOR + HALF, OUT, -OUT, -CLEAR, 0, CEIL)
rbox("Wall_S3", S_DOOR - HALF, S_DOOR + HALF, -OUT, -CLEAR, DOOR_H, CEIL)
rbox("Wall_E1", -OUT, -CLEAR, -CLEAR, E_DOOR - HALF, 0, CEIL)
rbox("Wall_E2", -OUT, -CLEAR, E_DOOR + HALF, CLEAR, 0, CEIL)
rbox("Wall_E3", -OUT, -CLEAR, E_DOOR - HALF, E_DOOR + HALF, DOOR_H, CEIL)
rbox("Ceiling", -OUT, OUT, -OUT, OUT, CEIL, CEIL + 30, "floor")
for i, (px, py) in enumerate(((-1, -1), (-1, 1), (1, -1), (1, 1))):
    rbox("Post_%d" % i, min(px * 427.5, px * CLEAR), max(px * 427.5, px * CLEAR), min(py * 427.5, py * CLEAR), max(py * 427.5, py * CLEAR), 0, CEIL, "floor")
toy("CatToyFlume", "Flume", b, fx, fy)
# the take-offs are plant: a condensate chest, and the casing beside it that staff load the channel from
rbox("Chest", 62, 250, -195, -81, 0, 45, "yellow")
# open frames: from the door the water and its barrels are seen going by under them
rbox("Bench", 90, 250, -75, 150, 145, 155, "yellow")
for i, (px, py) in enumerate(((90, -75), (242, -75), (90, 142), (242, 142))):
    rbox("Bench_leg%d" % i, px, px + 8, py, py + 8, 0, 145)
rbox("Shelf", 250, 331, 0, 256, 145, 155)
for i, py in enumerate((0, 248)):
    rbox("Shelf_leg%d" % i, 256, 264, py, py + 8, 0, 145)
def barrel(label, broad, x, y, z, *tags):
    a = loose("DrumSmall", "Flume_" + label, b, fx + x, fy + y, 0, tags=("FlumeBarrel",) + tags)
    s = 0.56 if broad else 0.40
    a.set_actor_scale3d(V(s, s, s))
    a.set_actor_location(V(fx + x, fy + y, z + s * 50.0 + 0.5), False, False)
    a.set_editor_property("weight", 2.0 if broad else 1.0)      # the machine paints them red when play starts
for i, broad in enumerate((False, False, True)):
    barrel("Queue_%d" % (i + 1), broad, 379, -248 - 54 * i, 142 + 9 * i, "FlumeRack")
for i, broad in enumerate((False, True, False)):
    barrel("Spare_%d" % (i + 1), broad, 296, 26 + 51 * i, 155)
sign("8  FLUME", b, fx + 180, fy - OUT - 2, 350, 60)
toy("CatToyButton", "Reset_Flume", b, cx - 560, 60, 0, -90)
common(spawn(unreal.TargetPoint, fx + S_DOOR, -160, 40, 90), "Go_Flume", b, ("ToyGo_Flume",))
for i, (px, py) in enumerate(((-180, -180), (200, -200), (-160, 230), (210, 210))):
    lamp = spawn(unreal.PointLight, fx + px, fy + py, 375)
    lc = lamp.get_component_by_class(unreal.PointLightComponent)
    lc.set_mobility(unreal.ComponentMobility.MOVABLE)
    lc.set_editor_property("intensity_units", unreal.LightUnits.CANDELAS)
    lc.set_editor_property("intensity", 14.0)
    lc.set_editor_property("attenuation_radius", 900.0)
    lc.set_editor_property("light_color", unreal.Color(r=255, g=244, b=228, a=255))
    lc.set_editor_property("cast_shadows", i == 0)
    common(lamp, "Flume_Lamp_%d" % i, b)

# ---------------------------------------------------------------- spawns, light, world
for i in range(4):
    common(spawn(unreal.PlayerStart, CX["Swat"] - 150 + 100 * i, -400, 60, 90), "PlayerStart_%d" % (i + 1), "Spawns")
sun = spawn(unreal.DirectionalLight, 0, 0, 1500)
sun.set_actor_rotation(unreal.Rotator(roll=0.0, pitch=-52.0, yaw=62.0), False)
sc = sun.get_component_by_class(unreal.DirectionalLightComponent)
sc.set_mobility(unreal.ComponentMobility.MOVABLE)
sc.set_editor_property("intensity", 6.0)
common(sun, "Sun", "Light")
common(spawn(unreal.SkyAtmosphere, 0, 0, 0), "SkyAtmosphere", "Light")
sky = spawn(unreal.SkyLight, 0, 0, 1200)
kc = sky.get_component_by_class(unreal.SkyLightComponent)
kc.set_mobility(unreal.ComponentMobility.MOVABLE)
kc.set_editor_property("real_time_capture", True)
common(sky, "SkyLight", "Light")
ws = UES.get_editor_world().get_world_settings()
ws.set_editor_property("default_game_mode", GM)
print("BUILT: %d actors, saved %s" % (len([a for a in EAS.get_all_level_actors() if unreal.Name(TAG) in a.tags]), LES.save_current_level()))
