# pound_lockstates.py: the lockdown states, first milestone (States M1) - Cat Holding and the cat corridor.  (2026-12-21)
#
# A layer inside Pound_Facility, in its own zone (tag PoundGen + Zone_LockStates). It only ADDS actors; nothing of
# another zone is touched. Build it after section 1 and the Lockdown:
#
#   import unreal; POUND_ZONES = ["LockStates"]; exec(open(r"C:\Projects\CatVentures\Tools\Pound\unreal\pound_facility.py").read())
#   import unreal; exec(open(r"C:\Projects\CatVentures\Tools\Pound\unreal\pound_lockstates.py").read())      # the same, on its own
#
# WHAT IT PLACES (Docs/pound-environment.md §13 -> "The lockdown states"; Sean's rulings of 2026-12-21)
#   two areas (ACatLockdownArea) .... Cat Holding, which clears the moment the catch
#                                    takes its goods hatch; and the cat corridor, which stays in Lockdown
#                                    (an area without a puzzle yet). Each owns what stands inside its room boxes: the
#                                    house lamps (off out of Operational; the warm pool, tagged LockdownAmbient by
#                                    pound_catholding.py, off in Lockdown and on once Cleared), the ceiling fittings' lamp faces, the exposure
#                                    volume (EV 0.9 in Lockdown, easing to 0.45 over 3 s when cleared).
#   rotating beacons (ACatAreaLight) the study's places of 2026-12-20, at the strength Sean preferred: kit batch 8,
#                                    a caged red dome with a turning reflector. The lamp stands still and keeps its
#                                    cached shadow; a light function turns the beam (pound_evacuation.py).
#   standby lamps ................... maintained bulkhead lamps (kit batch 8): dim, warm, no shadow, lit in Lockdown
#                                    and once cleared, where no daylight reaches.
#   the opening director ............ the ordinary spell, the power cut, the emergency power, the release (server only).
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
LAMP_COLD = _load("/Game/Pound/Materials/MI_Pound_LampCold.MI_Pound_LampCold")    # ... lit, in Operational: colder
SWEEP = _load("/Game/Pound/Materials/M_Pound_BeaconSweep.M_Pound_BeaconSweep")
KIT8 = {k: _load("/Game/Pound/Meshes/SM_Pound_%s.SM_Pound_%s" % (k, k)) for k in ("Beacon_Wall", "Beacon_Ceiling", "Beacon_Dome", "Beacon_Reflector", "Standby_Wall")}
DIRECTOR_CLS = unreal.load_class(None, "/Script/CatVentures.CatOpeningDirector")
assert DIRECTOR_CLS, "no ACatOpeningDirector class: build the C++ first"
BEACON_SCALE = 1.5                                # read from across an 11 m hall
OFF_WALL, OFF_CEIL = 24.0 * BEACON_SCALE, 26.0 * BEACON_SCALE      # the dome's centre from the wall face | from the ceiling
STEADY, PEAK = 0.24, 0.76                         # the light that is always there, and what the beam adds (together 1)

# ---------------------------------------------------------------- the rooms (world space, walls to their centre lines)
# Section 1: the hall 450..1575 x 2025..3150, 900 high; the service aisle 1575..1800 with the plant gallery over it
# (ceiling 675); the laundry, wash room and store 1800..2250 (ceiling 450; the upper floor is at 494). Each box stops
# at its ceiling, below any floor or roof a cat could stand on, and starts just under the floor.
FLOOR = -20.0
HALL = ((450.0, 2025.0, FLOOR), (1575.0, 3150.0, 910.0))
AISLE = ((1575.0, 2025.0, FLOOR), (1800.0, 3150.0, 685.0))
ROOMS = ((1800.0, 2025.0, FLOOR), (2250.0, 3150.0, 460.0))
CORRIDOR = ((450.0, 3150.0, FLOOR), (3375.0, 3375.0, 460.0))     # the cat corridor: room CatCorridor of the plan

# The hatch's gate: Cat Holding clears when the catch takes it.
gate = None
for a in EAS.get_all_level_actors():
    if unreal.Name("Zone_Lockdown") in a.tags and a.get_class().get_name() == "CatSashGate" and a.get_editor_property("plate"):
        gate = a
assert gate, "no scale gate in Zone_Lockdown: build the Lockdown first"

# ---------------------------------------------------------------- the lights
RED = unreal.LinearColor(1.0, 0.02, 0.012, 1.0)
# (name, x, y, z, aim yaw, aim pitch, candela, reach, mount). High (3.5 - 4 m) and at least 2 m from any gate lamp, so a
# red lens never sits in red light. candela = the accepted steady strength of States M1; the lamp's own is higher, for the beam.
# A fixture stands on a wall or on a column (7.5 proud of the wall), never across a window, a pipe or another fitting.
_S, _N, _E, _C = 3135.0 - OFF_WALL, 2047.5 + OFF_WALL, 1552.5 - OFF_WALL, 3352.5 - OFF_WALL
EMERGENCY = {
    "CatHolding": [
        ("Hall_S_west", 745.0, _S, 425.0, -90.0, -38.0, 160.0, 1000.0, "wall"),
        ("Hall_S_east", 1460.0, _S, 425.0, -90.0, -38.0, 160.0, 1000.0, "wall"),
        ("Hall_N", 1125.0, _N, 420.0, 90.0, -38.0, 160.0, 1050.0, "wall"),
        ("Hall_E", _E, 2475.0, 380.0, 180.0, -38.0, 160.0, 1000.0, "wall"),
        ("Aisle", 1688.0, 2250.0, 450.0 - OFF_CEIL, 90.0, -90.0, 80.0, 750.0, "ceiling"),
        ("Laundry", 2025.0, 2400.0, 450.0 - OFF_CEIL, 0.0, -90.0, 60.0, 550.0, "ceiling"),
        ("Wash", 2025.0, 2790.0, 450.0 - OFF_CEIL, 0.0, -90.0, 60.0, 550.0, "ceiling"),
        ("Store", 2110.0, 3095.0, 450.0 - OFF_CEIL, 0.0, -90.0, 20.0, 450.0, "ceiling"),   # 20 cd: at 50 the small white room saturated
        ("Gallery", 1688.0, 2800.0, 675.0 - OFF_CEIL, 0.0, -90.0, 40.0, 500.0, "ceiling"),
    ],
    "CatCorridor": [                              # on the corridor's south wall, facing the hall's
        ("Corridor_0", 675.0, _C, 370.0, -90.0, -38.0, 120.0, 750.0, "wall"),
        ("Corridor_1", 1575.0, _C, 370.0, -90.0, -38.0, 120.0, 750.0, "wall"),
        ("Corridor_2", 2250.0, _C, 370.0, -90.0, -38.0, 120.0, 750.0, "wall"),
        ("Corridor_3", 3150.0, _C, 370.0, -90.0, -38.0, 120.0, 750.0, "wall"),
    ],
}
# (name, x, y, z, yaw the lamp faces, candela, reach): on a wall, 80 degree cone, no shadow, warm.
STANDBY = {
    "CatHolding": [
        ("Store", 2234.0, 3038.0, 345.0, 180.0, 4.0, 450.0),
    ],
    "CatCorridor": [],
}
N_BEACON = 0
WORKING_LUX = 2.0                                 # Operational: cold, hard working light (Sean, 2026-12-21)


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


def emergency(area, name, x, y, z, yaw, pitch, cd, reach, mount):
    global N_BEACON
    a = EAS.spawn_actor_from_class(LIGHT_CLS, unreal.Vector(x, y, z), unreal.Rotator(roll=0.0, pitch=0.0, yaw=yaw))
    a.set_editor_property("light_role", unreal.CatAreaLightRole.EMERGENCY)
    lc = a.get_editor_property("light")
    lc.set_relative_rotation(unreal.Rotator(roll=0.0, pitch=pitch, yaw=0.0), False, False)
    lc.set_intensity(cd * 1.85)                              # steady part 0.44 of the accepted strength, the passing beam 1.85
    lc.set_attenuation_radius(reach)
    lc.set_editor_property("outer_cone_angle", 80.0)
    lc.set_editor_property("inner_cone_angle", 50.0)
    lc.set_light_color(RED)
    lc.set_cast_shadows(True)
    up = 1.0 if mount == "wall" else -1.0                    # a hanging head is the standing one turned over
    size = unreal.Vector(BEACON_SCALE, BEACON_SCALE, BEACON_SCALE)
    turned = unreal.Vector(BEACON_SCALE, BEACON_SCALE, up * BEACON_SCALE)
    for part, mesh, s in (("fitting", "Beacon_Wall" if up > 0 else "Beacon_Ceiling", size), ("dome", "Beacon_Dome", turned), ("reflector", "Beacon_Reflector", turned)):
        c = a.get_editor_property(part)
        c.set_static_mesh(KIT8[mesh])
        c.set_relative_scale3d(s)
    a.get_editor_property("fitting").set_cast_shadow(False)  # it stands round its own lamp: its shadow would black out the floor below
    a.set_editor_property("lens_material_index", -1)
    a.set_editor_property("sweep_material", SWEEP)
    a.set_editor_property("steady", STEADY)
    a.set_editor_property("peak", PEAK)
    a.set_editor_property("turns_per_second", 0.36 + 0.012 * ((N_BEACON * 5) % 7))      # slightly apart, so they drift
    a.set_editor_property("start_angle", (N_BEACON * 137.5) % 360.0)
    N_BEACON += 1
    _common(a, "LockStates_Emergency_%s_%s" % (area, name))
    return a


def standby(area, name, x, y, z, yaw, cd, reach):
    a = EAS.spawn_actor_from_class(LIGHT_CLS, unreal.Vector(x, y, z), unreal.Rotator(roll=0.0, pitch=0.0, yaw=yaw))
    a.set_editor_property("light_role", unreal.CatAreaLightRole.STANDBY)
    fx = a.get_editor_property("fitting")
    fx.set_static_mesh(KIT8["Standby_Wall"])                 # its front is +Y in mesh space; the actor's is +X
    fx.set_relative_rotation(unreal.Rotator(roll=0.0, pitch=0.0, yaw=-90.0), False, False)
    a.set_editor_property("lens_material_index", fx.get_material_index("MI_Pound_Lens_Standby"))
    a.set_editor_property("lens_lit_glow", 5.0)
    lc = a.get_editor_property("light")
    lc.set_relative_location(unreal.Vector(16.0, 0.0, 0.0), False, False)
    lc.set_relative_rotation(unreal.Rotator(roll=0.0, pitch=-30.0, yaw=0.0), False, False)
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


def area(name, boxes, exit_gate):
    cx = sum((b[0][0] + b[1][0]) / 2.0 for b in boxes) / len(boxes)
    cy = sum((b[0][1] + b[1][1]) / 2.0 for b in boxes) / len(boxes)
    a = EAS.spawn_actor_from_class(AREA_CLS, unreal.Vector(cx, cy, 50.0), unreal.Rotator())
    a.set_editor_property("area_name", unreal.Name(name))
    a.set_editor_property("rooms", [_box(b) for b in boxes])
    a.set_editor_property("start_state", unreal.CatLockdownState.LOCKDOWN)
    a.set_editor_property("lamp_on_material", LAMP_ON)
    a.set_editor_property("lamp_off_material", LAMP_OFF)
    a.set_editor_property("lamp_working_material", LAMP_COLD)
    a.set_editor_property("working_kelvin", 6400.0)
    a.set_editor_property("working_lux", WORKING_LUX)
    a.set_editor_property("lockdown_exposure", 0.9)      # Sean's preferred reference: the committed exposure
    a.set_editor_property("cleared_exposure", 0.45)
    a.set_editor_property("exposure_blend_seconds", 3.0)
    if exit_gate:
        a.set_editor_property("exit_gate", exit_gate)
    _common(a, "LockStates_Area_" + name)
    return a


# ---------------------------------------------------------------- wipe this zone, then place it
gone = 0
for a in EAS.get_all_level_actors():
    if unreal.Name(ZONE_TAG) in a.tags:
        EAS.destroy_actor(a)
        gone += 1
print("DELETED: %d %s actor(s)" % (gone, ZONE_TAG))

holding = area("CatHolding", [HALL, AISLE, ROOMS], gate)
corridor = area("CatCorridor", [CORRIDOR], None)
n_em = n_sb = 0
for name in ("CatHolding", "CatCorridor"):
    for e in EMERGENCY[name]:
        emergency(name, *e)
        n_em += 1
    for s in STANDBY[name]:
        standby(name, *s)
        n_sb += 1

# ---------------------------------------------------------------- the opening
circuits = [a for a in EAS.get_all_level_actors() if a.get_class().get_name() == "CatKennelRelease"]
assert len(circuits) == 1, "no kennel circuit (or two): build CatHolding first"
director = EAS.spawn_actor_from_class(DIRECTOR_CLS, unreal.Vector(1012.0, 2587.0, 350.0), unreal.Rotator())
director.set_editor_property("areas", [holding, corridor])
director.set_editor_property("kennels", circuits[0])
_common(director, "LockStates_Opening")

# the warm pool must say it is ambient light (pound_catholding.py tags it); say so if section 1 predates that
ambient = [a for a in EAS.get_all_level_actors() if unreal.Name("LockdownAmbient") in a.tags]

saved = "the host saves"
if not HOST:
    UNDO.cancel()
    saved = LES.save_current_level()
REPORT = "BUILT %s in %s: areas CatHolding (clears when '%s' is caught) and CatCorridor (stays in Lockdown), %d emergency fittings, %d standby light(s); %d lamp(s) tagged LockdownAmbient%s | saved %s" % (
    ZONE_TAG, MAP_NAME, gate.get_actor_label(), n_em, n_sb, len(ambient),
    "" if ambient else " - REBUILD CatHolding: the warm pool has no LockdownAmbient tag and will go out", saved)
print(REPORT)
