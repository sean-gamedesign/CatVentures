# Proto_TopShelf — "the Top Shelf" graybox (2026-12-15, branch proto/power-cord).
#
# The first experiment for "a graceful cat in a precarious world": one densely furnished room, one
# visible exit (a high window), one physical obstruction on the way to it. No sockets, no objectives,
# no new gameplay code — only the cat and the breakable props that already exist.
#
#   Room 1080 x 810 (the reference room), ceiling 600. Every height is on the Docs/world-metrics.md
#   card: sofa/chair 90, dining table 140, counter 170, bookshelf/dresser 240, tall units/fridge 360.
#   THE WAY UP (north wall, rising to the west): floor -> COUNTER 170 -> TALL UNITS 360 (the card's
#   190 two-step) -> west along their top, THE TOP SHELF -> the WINDOW in the west wall at its end.
#   THE OBSTRUCTION: one LARGE prop plugs the shelf under a hood (20 cm above it: nothing goes over).
#   Small and medium props crowd the stretch before it.
#   OUTSIDE: the window drops 180 onto a shed roof in a walled alley; crate -> shed -> sill leads back in.
#   NOT ON THE WAY OUT: fridge, bookshelf, dresser + wardrobe, a 40-deep wall shelf over the sofa,
#   the dining table — all with things on them.
#
# Layout rules that come from the cat's code (read 2026-12-15):
#   * The mantle refuses a landing spot a prop occupies (capsule fit test), so every surface keeps a
#     clear landing edge: on the 90-deep shelves the props hug the wall, on deep tops they sit back.
#   * A walking cat shoves only what is AHEAD of it and touching, along its own direction of travel,
#     so the clutter stands on the path between a landing and the next jump.
#   * Floor -> 360 is out of reach (held-jump mantle tops out near 300). Nothing 60 or taller stands
#     within jumping range of the tall units' face west of the plug, so the plug cannot be skipped
#     from the furniture. (A loose prop used as a step is fair play.)
#   * Props are the AMBIENT (blue) breakables: their rows never feed the Chaos Meter, so smashing the
#     room cannot trigger GM_CatVentures' match end. Keep the total under 48 (prop-sync limit, RV-09).
#
# Blockout conventions follow book.leveldesignbook.com/process/blockout: gridded floor, walls a
# different shade from the floor, a human scale figure (a 2x-world person, no collision), and the
# whole thing is expected to change after the first playtest.
#
# Run from the editor (VibeUE execute_python_code) with Proto_TopShelf OPEN:
#   import unreal; exec(open(r"C:\Projects\CatVentures\Tools\Blockout\proto_topshelf.py").read())
# The map itself was made once with LevelEditorSubsystem.new_level("/Game/Maps/Proto_TopShelf").
#
# Idempotent: every actor it spawns carries the actor tag TSGen and is deleted before a rebuild.
# The lighting rig (folder TopShelf/Rig, untagged) is made once if the map has no sun, and left alone
# after that. The tint materials under /Game/Materials/TopShelf are created if missing and re-coloured
# on every run. Change a number here and re-run; don't hand-move generated actors.

import unreal

MAP_NAME = "Proto_TopShelf"
TAG = "TSGen"

EAS = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
LES = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
UES = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem)
EAL = unreal.EditorAssetLibrary
MEL = unreal.MaterialEditingLibrary
AT = unreal.AssetToolsHelpers.get_asset_tools()

assert UES.get_editor_world().get_name() == MAP_NAME, "open %s first" % MAP_NAME
assert UES.get_game_world() is None, "stop PIE first"

CUBE = unreal.load_object(None, "/Engine/BasicShapes/Cube.Cube")
BASIC = unreal.load_object(None, "/Engine/BasicShapes/BasicShapeMaterial.BasicShapeMaterial")
GRIDMAT = unreal.load_object(None, "/Engine/EngineMaterials/WorldGridMaterial.WorldGridMaterial")
GM_CLS = unreal.load_class(None, "/Game/Core/GM_CatVentures.GM_CatVentures_C")
PROP_CLS = {s: unreal.load_class(None, "/Game/Blueprints/BP_Ambient_%s.BP_Ambient_%s_C" % (s, s)) for s in "SML"}
assert CUBE and BASIC and GRIDMAT and GM_CLS and all(PROP_CLS.values()), "an asset or class failed to load"

# ---------------------------------------------------------------- metrics (Docs/world-metrics.md)
ROOM_X, ROOM_Y = 1080, 810                 # the reference room; X runs west -> east, Y south -> north
CEIL = 600                                 # clear interior height
WALL_T, FLOOR_T = 30, 30
FACADE_H = 900                             # the building's alley face above the room: keeps a cat off the roof

SOFA, TABLE, COUNTER, SHELF, TALL = 90, 140, 170, 240, 360     # the card's furniture heights
KIT_Y0 = ROOM_Y - 180                      # the kitchen run is 180 deep, against the north wall: Y 630..810
TALL_X1 = 540                              # tall units X 0..540 — their top is THE TOP SHELF
COUNTER_X1 = 900                           # counter X 540..900, fridge X 900..1080

WIN_Y0, WIN_Y1 = KIT_Y0, ROOM_Y            # the window: the full depth of the shelf, in the west wall
WIN_Z0, WIN_Z1 = TALL, 560                 # sill = the shelf top; 200 tall
HOOD_X0, HOOD_X1, HOOD_Z = 100, 300, 540   # the hood over the plug: 180 above the shelf, the plug is 160 tall
PLUG_X = 200                               # the LARGE prop that blocks the shelf (160 across on a 180-deep top)

ALLEY_W = 900                              # the alley beyond the west wall: X -930..-30
ALLEY_X0 = -WALL_T - ALLEY_W               # -930
ALLEY_WALL_H = 720                         # highest perch outside is the shed (180): 180 + ~300 < 720
SHED_H, CRATE_H = 180, 90                  # window sill 360 -> shed 180 -> crate 90 -> ground, and back up

MAX_PROPS = 47                             # the prop sync sends at most 48 poses a tick (RV-09)

# ---------------------------------------------------------------- materials (made once, re-tinted every run)
MAT_DIR = "/Game/Materials/TopShelf"

def tint(name, r, g, b):
    path = "%s/%s" % (MAT_DIR, name)
    mi = unreal.load_object(None, "%s.%s" % (path, name)) if EAL.does_asset_exist(path) else None
    if not mi:
        mi = AT.create_asset(name, MAT_DIR, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
        assert mi, "could not create %s" % path
        mi.set_editor_property("parent", BASIC)
        print("CREATED: %s" % path)
    MEL.set_material_instance_vector_parameter_value(mi, "Color", unreal.LinearColor(r, g, b, 1.0))
    MEL.update_material_instance(mi)
    EAL.save_loaded_asset(mi, False)
    return mi

def glow(name, r, g, b, strength):
    # Unlit emissive: the window frame. Made once; delete the asset to change its colour.
    path = "%s/%s" % (MAT_DIR, name)
    m = unreal.load_object(None, "%s.%s" % (path, name)) if EAL.does_asset_exist(path) else None
    if not m:
        m = AT.create_asset(name, MAT_DIR, unreal.Material, unreal.MaterialFactoryNew())
        assert m, "could not create %s" % path
        m.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT)
        c = MEL.create_material_expression(m, unreal.MaterialExpressionConstant3Vector, -400, 0)
        c.set_editor_property("constant", unreal.LinearColor(r * strength, g * strength, b * strength, 1.0))
        MEL.connect_material_property(c, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
        MEL.recompile_material(m)
        EAL.save_loaded_asset(m, False)
        print("CREATED: %s" % path)
    return m

M_WALL = tint("MI_TS_Wall", 0.52, 0.56, 0.62)          # cool grey-blue: reads apart from the floor grid
M_WOOD = tint("MI_TS_Wood", 0.62, 0.44, 0.26)          # furniture you can climb
M_WHITE = tint("MI_TS_Appliance", 0.86, 0.86, 0.82)    # the kitchen run: the way up
M_SOFT = tint("MI_TS_Soft", 0.55, 0.22, 0.20)          # sofa, rug
M_GROUND = tint("MI_TS_Ground", 0.30, 0.48, 0.24)      # outside
M_ROOF = tint("MI_TS_Roof", 0.66, 0.36, 0.24)          # the shed you land on
M_FIGURE = tint("MI_TS_Figure", 0.12, 0.12, 0.14)      # the human scale figure
M_GLOW = glow("M_TS_Glow", 1.0, 0.78, 0.36, 12.0)      # the window frame

# ---------------------------------------------------------------- helpers
def _common(a, label, folder, generated=True):
    a.set_actor_label(label)
    a.set_folder_path(unreal.Name(folder))
    a.set_editor_property("tags", [unreal.Name(TAG)] if generated else [])

def box(label, folder, x0, x1, y0, y1, z0, z1, mat=None, shadow=True, collide=True):
    assert x1 > x0 and y1 > y0 and z1 > z0, ("bad box", label, x0, x1, y0, y1, z0, z1)
    a = EAS.spawn_actor_from_class(unreal.StaticMeshActor,
                                   unreal.Vector((x0 + x1) / 2.0, (y0 + y1) / 2.0, (z0 + z1) / 2.0))
    smc = a.static_mesh_component
    smc.set_static_mesh(CUBE)
    if mat:
        smc.set_material(0, mat)
    smc.set_editor_property("cast_shadow", shadow)
    if not collide:
        smc.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
    a.set_actor_scale3d(unreal.Vector((x1 - x0) / 100.0, (y1 - y0) / 100.0, (z1 - z0) / 100.0))
    _common(a, label, folder)
    return a

_props = {"S": 0, "M": 0, "L": 0}
_sample = {}
def prop(size, folder, x, y, z_surface):
    # An AMBIENT breakable (S 50 / M 100 / L 160 across and tall), set down so its underside rests
    # 1 cm above the surface. Measured on the Geometry Collection itself: the Blueprint holds it
    # 49 cm above the actor origin at every size, so an actor placed "on" a surface leaves the small
    # one floating 25 cm and the large one 30 cm buried. (The actor's own bounds are no use either —
    # they are the editor billboard's.)
    _props[size] += 1
    a = EAS.spawn_actor_from_class(PROP_CLS[size], unreal.Vector(x, y, z_surface + 1.0))
    assert a, "prop spawn failed"
    gc = a.get_component_by_class(unreal.GeometryCollectionComponent)
    assert gc, "prop has no Geometry Collection"
    origin, extent, _r = unreal.SystemLibrary.get_component_bounds(gc)
    lift = (z_surface + 1.0) - (origin.z - extent.z)
    if abs(lift) > 0.05:
        a.set_actor_location(unreal.Vector(x, y, z_surface + 1.0 + lift), False, False)
        origin, extent, _r = unreal.SystemLibrary.get_component_bounds(gc)
    _sample.setdefault(size, (round(origin.z - extent.z - z_surface, 1), round(extent.x * 2), round(extent.z * 2)))
    _common(a, "Prop_%s_%02d" % (size, _props[size]), folder)
    return a

# ---------------------------------------------------------------- lighting rig (made once, never wiped)
if not [a for a in EAS.get_all_level_actors() if isinstance(a, unreal.DirectionalLight)]:
    RIG = "TopShelf/Rig"
    # The sun comes over the alley from the WEST, 40 degrees up, drifting a little south: the west wall
    # is in shade from inside, the window is the one hole in it, and the light through it falls on the
    # west end of the top shelf — the plug — and spills toward the dining table. The ceiling casts no
    # shadow (see below), so the east half of the room is in plain sun.
    sun = EAS.spawn_actor_from_class(unreal.DirectionalLight, unreal.Vector(ROOM_X / 2.0, ROOM_Y / 2.0, 1500),
                                     unreal.Rotator(roll=0.0, pitch=-40.0, yaw=-15.0))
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
SHELL = "TopShelf/Shell"
X0, X1 = -WALL_T, ROOM_X + WALL_T          # outer faces of the west / east walls
Y0, Y1 = -WALL_T, ROOM_Y + WALL_T          # outer faces of the south / north walls
box("Floor", SHELL, X0, X1, Y0, Y1, -FLOOR_T, 0, mat=GRIDMAT)
box("Wall_S", SHELL, X0, X1, Y0, 0, 0, CEIL, mat=M_WALL)
box("Wall_N", SHELL, X0, X1, ROOM_Y, Y1, 0, CEIL, mat=M_WALL)
box("Wall_E", SHELL, ROOM_X, X1, 0, ROOM_Y, 0, CEIL, mat=M_WALL)
# West wall, with the window at its north end.
box("Wall_W", SHELL, X0, 0, 0, WIN_Y0, 0, CEIL, mat=M_WALL)
box("Wall_W_sill", SHELL, X0, 0, WIN_Y0, WIN_Y1, 0, WIN_Z0, mat=M_WALL)
box("Wall_W_lintel", SHELL, X0, 0, WIN_Y0, WIN_Y1, WIN_Z1, CEIL, mat=M_WALL)
# The ceiling casts NO shadow: it closes the room (camera, escape) while the sun and sky still light it.
# A shadow-casting lid over a room with no lamps auto-exposes to the dark and blows the cat out.
box("Ceiling", SHELL, X0, X1, Y0, Y1, CEIL, CEIL + WALL_T, mat=M_WALL, shadow=False)
# The building rises above the room on the alley side, so nothing outside reaches the roof.
box("Facade_W", SHELL, X0, 0, Y0, Y1, CEIL + WALL_T, FACADE_H, mat=M_WALL)

# ---------------------------------------------------------------- the way up: the kitchen run
RUN = "TopShelf/WayUp"
box("TallUnits_360", RUN, 0, TALL_X1, KIT_Y0, ROOM_Y, 0, TALL, mat=M_WHITE)            # top = THE TOP SHELF
box("Counter_170", RUN, TALL_X1, COUNTER_X1, KIT_Y0, ROOM_Y, 0, COUNTER, mat=M_WHITE)
box("Fridge_360", RUN, COUNTER_X1, ROOM_X, KIT_Y0, ROOM_Y, 0, TALL, mat=M_WHITE)       # a perch, not the way out
box("Hood", RUN, HOOD_X0, HOOD_X1, KIT_Y0, ROOM_Y, HOOD_Z, CEIL, mat=M_WALL)           # over the plug

# The window: glowing frame inside and out (jamb + lintel; the other two sides are the shelf and the corner).
WIN = "TopShelf/Window"
box("Frame_in_jamb", WIN, 0, 8, WIN_Y0 - 18, WIN_Y0, WIN_Z0, WIN_Z1 + 18, mat=M_GLOW, shadow=False, collide=False)
box("Frame_in_lintel", WIN, 0, 8, WIN_Y0 - 18, WIN_Y1, WIN_Z1, WIN_Z1 + 18, mat=M_GLOW, shadow=False, collide=False)
box("Frame_out_jamb", WIN, X0 - 8, X0, WIN_Y0 - 18, WIN_Y0, WIN_Z0 - 18, WIN_Z1 + 18, mat=M_GLOW, shadow=False, collide=False)
box("Frame_out_lintel", WIN, X0 - 8, X0, WIN_Y0 - 18, WIN_Y1, WIN_Z1, WIN_Z1 + 18, mat=M_GLOW, shadow=False, collide=False)
box("Frame_out_sill", WIN, X0 - 8, X0, WIN_Y0 - 18, WIN_Y1, WIN_Z0 - 18, WIN_Z0, mat=M_GLOW, shadow=False, collide=False)
lamp = EAS.spawn_actor_from_class(unreal.PointLight, unreal.Vector(-WALL_T / 2.0, (WIN_Y0 + WIN_Y1) / 2.0, (WIN_Z0 + WIN_Z1) / 2.0))
lc = lamp.get_component_by_class(unreal.PointLightComponent)
lc.set_mobility(unreal.ComponentMobility.MOVABLE)
lc.set_editor_property("intensity_units", unreal.LightUnits.UNITLESS)
lc.set_intensity(4000.0)
lc.set_attenuation_radius(480.0)
lc.set_light_color(unreal.LinearColor(1.0, 0.80, 0.50, 1.0))
lc.set_cast_shadows(False)
_common(lamp, "Window_Light", WIN)

# ---------------------------------------------------------------- the rest of the room
ROOMF = "TopShelf/Furniture"
box("Bookshelf_240", ROOMF, ROOM_X - 90, ROOM_X, 180, 540, 0, SHELF, mat=M_WOOD)       # east wall, 90 deep
box("Wardrobe_360", ROOMF, 0, 150, 0, 150, 0, TALL, mat=M_WOOD)                        # south-west corner
box("Dresser_240", ROOMF, 150, 330, 0, 90, 0, SHELF, mat=M_WOOD)                       # the step to the wardrobe
box("Sofa_90", ROOMF, 330, 690, 0, 130, 0, SOFA, mat=M_SOFT)
box("WallShelf_240", ROOMF, 390, 690, 0, 40, SHELF - 10, SHELF, mat=M_WOOD)            # 40 deep: props overhang it
box("LowTable_70", ROOMF, 400, 640, 200, 290, 0, 70, mat=M_WOOD)
box("DiningTable_140", ROOMF, 420, 690, 330, 510, 0, TABLE, mat=M_WOOD)
box("Chair_90", ROOMF, 340, 400, 390, 450, 0, SOFA, mat=M_WOOD)
box("Rug", ROOMF, 360, 760, 290, 570, 0, 2, mat=M_SOFT)
box("Door_shut", ROOMF, 810, 990, 0, 6, 0, 360, mat=M_WOOD)                            # the way they came in; it stays shut

# A human scale figure for a 2x world (340 tall), no collision: it is there to be measured against.
FIG = "TopShelf/ScaleFigure"
FX, FY = 40, 430
box("Human_legL", FIG, FX - 20, FX + 20, FY - 48, FY - 6, 0, 160, mat=M_FIGURE, collide=False)
box("Human_legR", FIG, FX - 20, FX + 20, FY + 6, FY + 48, 0, 160, mat=M_FIGURE, collide=False)
box("Human_torso", FIG, FX - 25, FX + 25, FY - 50, FY + 50, 160, 285, mat=M_FIGURE, collide=False)
box("Human_head", FIG, FX - 22, FX + 22, FY - 22, FY + 22, 290, 340, mat=M_FIGURE, collide=False)

# ---------------------------------------------------------------- outside: the alley
OUT = "TopShelf/Outside"
box("Alley_Ground", OUT, ALLEY_X0 - WALL_T, X0, Y0, Y1, -FLOOR_T, 0, mat=M_GROUND)
box("Alley_Wall_W", OUT, ALLEY_X0 - WALL_T, ALLEY_X0, Y0, Y1, 0, ALLEY_WALL_H, mat=M_WALL)
box("Alley_Wall_S", OUT, ALLEY_X0, X0, Y0, 0, 0, ALLEY_WALL_H, mat=M_WALL)
box("Alley_Wall_N", OUT, ALLEY_X0, X0, ROOM_Y, Y1, 0, ALLEY_WALL_H, mat=M_WALL)
box("Shed_180", OUT, X0 - 330, X0, 450, ROOM_Y, 0, SHED_H, mat=M_ROOF)                 # under the window: the landing
box("Crate_90", OUT, X0 - 420, X0 - 330, KIT_Y0, ROOM_Y, 0, CRATE_H, mat=M_WOOD)       # the step back up

# ---------------------------------------------------------------- props (47: 5 L, 8 M, 34 S)
P = "TopShelf/Props"
# THE TOP SHELF (360). East end X 470..540 is the landing and stays clear.
prop("L", P, PLUG_X, 720, TALL)                        # THE PLUG, under the hood
prop("M", P, 440, 760, TALL)                           # back
prop("M", P, 330, 680, TALL)                           # front — pick a line between them, or don't
for x, y in ((400, 670), (385, 790), (310, 780), (290, 655), (455, 665)):
    prop("S", P, x, y, TALL)
prop("S", P, 60, 665, TALL)                            # past the plug, by the window
prop("S", P, 50, 780, TALL)
# Counter (170): back row; the front edge and the west end (the jump to the shelf) stay clear.
prop("M", P, 850, 760, COUNTER)
for x, y in ((660, 770), (725, 760), (785, 775), (700, 700)):
    prop("S", P, x, y, COUNTER)
# Fridge (360): at the back.
prop("M", P, 1025, 755, TALL)
prop("S", P, 945, 775, TALL)
# Bookshelf (240, 90 deep): against the wall, so the whole front edge takes a landing.
for y in (215, 285, 360, 430, 500):
    prop("S", P, ROOM_X - 28, y, SHELF)
# Dining table (140).
prop("M", P, 555, 420, TABLE)
for x, y in ((465, 380), (640, 380), (475, 468), (640, 465)):
    prop("S", P, x, y, TABLE)
# Low table (70).
for x in (440, 520, 600):
    prop("S", P, x, 245, 70)
# Dresser (240, 90 deep): the medium one overhangs it.
prop("M", P, 250, 45, SHELF)
prop("S", P, 180, 55, SHELF)
# Wardrobe (360).
prop("M", P, 55, 95, TALL)
prop("S", P, 118, 126, TALL)
# Wall shelf over the sofa (240, 40 deep): every one of these overhangs; walking it knocks them off.
for x in (450, 540, 630):
    prop("S", P, x, 26, SHELF)
# Floor.
prop("L", P, 90, 240, 0)                               # west wall
prop("L", P, 850, 400, 0)                              # east of the table: there is a run-up from the west
prop("M", P, 760, 250, 0)
prop("S", P, 300, 480, 0)
prop("S", P, 250, 330, 0)
# Outside. Nothing taller than a small one near the wall (a step onto the roof must not exist).
prop("L", P, ALLEY_X0 + 230, 200, 0)                   # a big one with a long run-up
prop("L", P, ALLEY_X0 + 180, 620, 0)
prop("S", P, X0 - 170, 500, SHED_H)
prop("S", P, X0 - 375, 700, CRATE_H)
prop("S", P, ALLEY_X0 + 330, 600, 0)

total = sum(_props.values())
assert total <= MAX_PROPS, "%d props: over the prop-sync limit" % total

# ---------------------------------------------------------------- spawns (south-east, by the shut door, facing the window)
SPAWN = "TopShelf/Spawns"
for i, (x, y) in enumerate(((860, 110), (940, 110), (860, 190), (780, 110))):
    a = EAS.spawn_actor_from_class(unreal.PlayerStart, unreal.Vector(x, y, 60), unreal.Rotator(roll=0.0, pitch=0.0, yaw=146.0))
    _common(a, "PlayerStart_%d" % (i + 1), SPAWN)

# ---------------------------------------------------------------- world settings + save
ws = UES.get_editor_world().get_world_settings()
ws.modify(True)
ws.set_editor_property("default_game_mode", GM_CLS)

saved = LES.save_current_level()
count = len([a for a in EAS.get_all_level_actors() if unreal.Name(TAG) in a.tags])
print("PROPS: %d (S %d / M %d / L %d) | set-down check (gap above surface, width, height): %s"
      % (total, _props["S"], _props["M"], _props["L"], _sample))
print("BUILT: %d %s actor(s) in %s | saved %s" % (count, TAG, MAP_NAME, saved))
