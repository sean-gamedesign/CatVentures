# pound_lockstates.py: the lockdown states, first milestone (States M1) - Cat Holding and the cat corridor.  (2026-12-21)
#
# A layer inside Pound_Facility, in its own zone (tag PoundGen + Zone_LockStates). It only ADDS actors; nothing of
# another zone is touched. Build it after section 1 and the Lockdown:
#
#   import unreal; POUND_ZONES = ["LockStates"]; exec(open(r"C:\Projects\CatVentures\Tools\Pound\unreal\pound_facility.py").read())
#   import unreal; exec(open(r"C:\Projects\CatVentures\Tools\Pound\unreal\pound_lockstates.py").read())      # the same, on its own
#
# WHAT IT PLACES (Docs/pound-environment.md §13 -> "The lockdown states"; Sean's rulings of 2026-12-21)
#   two areas (ACatLockdownArea) .... Cat Holding, which clears when every cat is outside it at once for a second and
#                                    then latches its hatch fully open; and the cat corridor, which stays in Lockdown
#                                    (an area without a puzzle yet). Each owns what stands inside its room boxes: the
#                                    house lamps (off out of Operational; the warm pool, tagged LockdownAmbient by
#                                    pound_catholding.py, off in Lockdown and on once Cleared), the ceiling fittings' lamp faces, the exposure
#                                    volume (EV 0.9 in Lockdown, easing to 0.45 over 3 s when cleared).
#   emergency fittings (ACatAreaLight) the study's places of 2026-12-20, 160 cd in the hall: Sean's preferred
#                                    reference. TEMPORARY: a red spot light with a stand-in fitting (a scaled-down
#                                    ceiling fitting with a red lens). The real kit piece is M2.
#   standby lights .................. dim, warm, no shadow, lit once the area clears, where no daylight reaches.
#                                    TEMPORARY: a light with no fitting (Sean: these should get believable sources).
#
# World coordinates throughout (the study's); section 1's north-west corner is (450, 2025).

import json
import os

import unreal

HOST = globals().get("POUND_HOST")
MAP_NAME = HOST["map"] if HOST else "Pound_Facility"
TAG, ZONE_TAG, FOLDER = "PoundGen", "Zone_LockStates", "Pound/LockStates"
EAS = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
LES = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
UES = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem)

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

AREA_CLS = unreal.load_class(None, "/Script/CatVentures.CatLockdownArea")
LIGHT_CLS = unreal.load_class(None, "/Script/CatVentures.CatAreaLight")
assert AREA_CLS and LIGHT_CLS, "no ACatLockdownArea / ACatAreaLight class: build the C++ first"


def _load(path):
    ob = unreal.load_object(None, path)
    assert ob, "missing " + path
    return ob


LAMP_ON = _load("/Game/Pound/Materials/MI_Pound_Lamp.MI_Pound_Lamp")              # a ceiling fitting's lamp face, lit
LAMP_OFF = _load("/Game/Pound/Materials/MI_Pound_LightGrey.MI_Pound_LightGrey")   # ... and switched off
LENS_RED = _load("/Game/Pound/Materials/MI_Pound_Lens_Red.MI_Pound_Lens_Red")
FIXTURE = _load("/Game/Pound/Meshes/SM_Pound_CeilingLight_A.SM_Pound_CeilingLight_A")
FIXTURE_LAMP_SLOT = 1                             # its lamp face

# ---------------------------------------------------------------- the rooms (world space, walls to their centre lines)
# Section 1: the hall 450..1575 x 2025..3150, 900 high; the service aisle 1575..1800 with the plant gallery over it
# (ceiling 675); the laundry, wash room and store 1800..2250 (ceiling 450; the upper floor is at 494). Each box stops
# at its ceiling, below any floor or roof a cat could stand on, and starts just under the floor.
FLOOR = -20.0
HALL = ((450.0, 2025.0, FLOOR), (1575.0, 3150.0, 910.0))
AISLE = ((1575.0, 2025.0, FLOOR), (1800.0, 3150.0, 685.0))
ROOMS = ((1800.0, 2025.0, FLOOR), (2250.0, 3150.0, 460.0))
CORRIDOR = ((450.0, 3150.0, FLOOR), (3375.0, 3375.0, 460.0))     # the cat corridor: room CatCorridor of the plan

# The hatch: the hall's south door and the space under its gate's leaf, to the far side of the leaf. A cat counts
# as out of Cat Holding only once its whole capsule is past it, so a cat holding the gate up is still inside.
gate = None
for a in EAS.get_all_level_actors():
    if unreal.Name("Zone_Lockdown") in a.tags and a.get_class().get_name() == "CatSashGate" and a.get_editor_property("plate"):
        gate = a
assert gate, "no scale gate in Zone_Lockdown: build the Lockdown first"
leaf_o, leaf_e, _r = unreal.SystemLibrary.get_component_bounds(gate.get_editor_property("leaf"))
DOORWAY = ((leaf_o.x - leaf_e.x, 3140.0, FLOOR), (leaf_o.x + leaf_e.x, leaf_o.y + leaf_e.y, 200.0))
assert DOORWAY[1][1] > 3150.0, "the leaf is not on the corridor side of the wall: %s" % (DOORWAY,)

# ---------------------------------------------------------------- the lights
RED = unreal.LinearColor(1.0, 0.02, 0.012, 1.0)
# (name, x, y, z, aim yaw, aim pitch, candela, reach). Wall-mounted where a wall is near, on the ceiling in the
# small rooms; high (3.5 - 4 m) and at least 2 m from any gate lamp, so a red lens never sits in red light.
EMERGENCY = {
    "CatHolding": [
        ("Hall_S_west", 700.0, 3122.0, 380.0, -90.0, -38.0, 160.0, 900.0),
        ("Hall_S_east", 1460.0, 3122.0, 380.0, -125.0, -38.0, 160.0, 900.0),
        ("Hall_N", 1012.0, 2045.0, 420.0, 90.0, -38.0, 160.0, 950.0),
        ("Hall_E", 1555.0, 2450.0, 380.0, 180.0, -38.0, 160.0, 900.0),
        ("Aisle", 1688.0, 2250.0, 380.0, 90.0, -35.0, 100.0, 750.0),
        ("Laundry", 2025.0, 2400.0, 420.0, 0.0, -90.0, 60.0, 550.0),
        ("Wash", 2025.0, 2700.0, 420.0, 0.0, -90.0, 60.0, 550.0),
        ("Store", 2025.0, 3038.0, 420.0, 0.0, -90.0, 20.0, 450.0),   # 20 cd: at 50 the small white room saturated
        ("Gallery", 1688.0, 2700.0, 640.0, 0.0, -90.0, 50.0, 500.0),
    ],
    "CatCorridor": [                              # on the corridor's south wall, facing the hall's
        ("Corridor_0", 720.0, 3355.0, 370.0, -90.0, -38.0, 120.0, 750.0),
        ("Corridor_1", 1560.0, 3355.0, 370.0, -90.0, -38.0, 120.0, 750.0),
        ("Corridor_2", 2290.0, 3355.0, 370.0, -90.0, -38.0, 120.0, 750.0),
        ("Corridor_3", 3020.0, 3355.0, 370.0, -90.0, -38.0, 120.0, 750.0),
    ],
}
# (name, x, y, z, candela, reach): pointing down, 80 degree cone, no shadow, warm.
STANDBY = {
    "CatHolding": [
        ("Store", 2025.0, 3038.0, 440.0, 4.0, 450.0),
    ],
    "CatCorridor": [],
}


def _common(a, label):
    a.set_actor_label(label)
    a.set_folder_path(unreal.Name(FOLDER))
    a.set_editor_property("tags", [unreal.Name(TAG), unreal.Name(ZONE_TAG)])


def _box(b):
    bx = unreal.Box()
    bx.set_editor_property("min", unreal.Vector(*b[0]))
    bx.set_editor_property("max", unreal.Vector(*b[1]))
    try:
        bx.set_editor_property("is_valid", True)
    except Exception:                             # noqa: BLE001 - the C++ makes the boxes valid anyway
        pass
    return bx


def emergency(area, name, x, y, z, yaw, pitch, cd, reach):
    a = EAS.spawn_actor_from_class(LIGHT_CLS, unreal.Vector(x, y, z), unreal.Rotator(roll=0.0, pitch=0.0, yaw=yaw))
    a.set_editor_property("light_role", unreal.CatAreaLightRole.EMERGENCY)
    lc = a.get_editor_property("light")
    lc.set_relative_rotation(unreal.Rotator(roll=0.0, pitch=pitch, yaw=0.0), False, False)
    lc.set_intensity(cd)
    lc.set_attenuation_radius(reach)
    lc.set_light_color(RED)
    lc.set_cast_shadows(True)
    fx = a.get_editor_property("fitting")                    # the study's stand-in, above the light: scaled down, turned across
    fx.set_static_mesh(FIXTURE)
    fx.set_material(FIXTURE_LAMP_SLOT, LENS_RED)
    fx.set_relative_location(unreal.Vector(0.0, 0.0, 7.0), False, False)
    fx.set_relative_rotation(unreal.Rotator(roll=0.0, pitch=0.0, yaw=90.0), False, False)
    fx.set_relative_scale3d(unreal.Vector(0.5, 0.7, 1.4))
    a.set_editor_property("lens_material_index", FIXTURE_LAMP_SLOT)
    _common(a, "LockStates_Emergency_%s_%s" % (area, name))
    return a


def standby(area, name, x, y, z, cd, reach):
    a = EAS.spawn_actor_from_class(LIGHT_CLS, unreal.Vector(x, y, z), unreal.Rotator())
    a.set_editor_property("light_role", unreal.CatAreaLightRole.STANDBY)
    a.set_editor_property("lens_material_index", -1)
    lc = a.get_editor_property("light")
    lc.set_relative_rotation(unreal.Rotator(roll=0.0, pitch=-90.0, yaw=0.0), False, False)
    lc.set_intensity(cd)
    lc.set_attenuation_radius(reach)
    lc.set_editor_property("outer_cone_angle", 80.0)
    lc.set_editor_property("inner_cone_angle", 40.0)
    lc.set_light_color(unreal.LinearColor(1.0, 1.0, 1.0, 1.0))
    lc.set_editor_property("use_temperature", True)
    lc.set_editor_property("temperature", 2700.0)
    lc.set_cast_shadows(False)
    _common(a, "LockStates_Standby_%s_%s" % (area, name))
    return a


def area(name, boxes, clears, latch):
    cx = sum((b[0][0] + b[1][0]) / 2.0 for b in boxes) / len(boxes)
    cy = sum((b[0][1] + b[1][1]) / 2.0 for b in boxes) / len(boxes)
    a = EAS.spawn_actor_from_class(AREA_CLS, unreal.Vector(cx, cy, 50.0), unreal.Rotator())
    a.set_editor_property("area_name", unreal.Name(name))
    a.set_editor_property("rooms", [_box(b) for b in boxes])
    a.set_editor_property("start_state", unreal.CatLockdownState.LOCKDOWN)
    a.set_editor_property("clears_when_every_cat_is_out", clears)
    a.set_editor_property("lamp_on_material", LAMP_ON)
    a.set_editor_property("lamp_off_material", LAMP_OFF)
    a.set_editor_property("lockdown_exposure", 0.9)      # Sean's preferred reference: the committed exposure
    a.set_editor_property("cleared_exposure", 0.45)
    a.set_editor_property("exposure_blend_seconds", 3.0)
    if latch:
        a.set_editor_property("latch_gate", latch)
    _common(a, "LockStates_Area_" + name)
    return a


# ---------------------------------------------------------------- wipe this zone, then place it
gone = 0
for a in EAS.get_all_level_actors():
    if unreal.Name(ZONE_TAG) in a.tags:
        EAS.destroy_actor(a)
        gone += 1
print("DELETED: %d %s actor(s)" % (gone, ZONE_TAG))

holding = area("CatHolding", [HALL, AISLE, ROOMS, DOORWAY], True, gate)
corridor = area("CatCorridor", [CORRIDOR], False, None)
n_em = n_sb = 0
for name in ("CatHolding", "CatCorridor"):
    for e in EMERGENCY[name]:
        emergency(name, *e)
        n_em += 1
    for s in STANDBY[name]:
        standby(name, *s)
        n_sb += 1

# the warm pool must say it is ambient light (pound_catholding.py tags it); say so if section 1 predates that
ambient = [a for a in EAS.get_all_level_actors() if unreal.Name("LockdownAmbient") in a.tags]

saved = "the host saves"
if not HOST:
    UNDO.cancel()
    saved = LES.save_current_level()
REPORT = "BUILT %s in %s: areas CatHolding (clears when every cat is out, latches '%s'; doorway to y %.1f) and CatCorridor (stays in Lockdown), %d emergency fittings, %d standby light(s); %d lamp(s) tagged LockdownAmbient%s | saved %s" % (
    ZONE_TAG, MAP_NAME, gate.get_actor_label(), DOORWAY[1][1], n_em, n_sb, len(ambient),
    "" if ambient else " - REBUILD CatHolding: the warm pool has no LockdownAmbient tag and will go out", saved)
print(REPORT)
