# Proto_CatFeel: the practice room of the Cat Feel pass.  (2026-12-22)
#
# A big empty floor with a metre grid, and along the far side a few plain things to steer round, balance on, jump to,
# grab and swat. It exists so the walk can be judged with nothing else going on, and so scripted runs and films always
# happen on the same flat ground. The film camera (tag CatFeelCam) stands under the floor and does nothing in play.
#
#   import unreal; exec(open(r"C:\Projects\CatVentures\Tools\Blockout\proto_catfeel.py").read())
#
# Idempotent: makes the map if it is missing; everything it makes carries the tag FeelGen and is deleted first.

import unreal

MAP, TAG = "/Game/Maps/Proto_CatFeel", "FeelGen"
EAS = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
LES = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
UES = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem)
assert UES.get_game_world() is None, "stop PIE first"
if unreal.EditorAssetLibrary.does_asset_exist(MAP):
    if UES.get_editor_world().get_name() != "Proto_CatFeel":
        assert LES.load_level(MAP)
else:
    assert LES.new_level(MAP)
    print("CREATED:", MAP)
assert UES.get_editor_world().get_name() == "Proto_CatFeel"

V = unreal.Vector
CUBE = unreal.load_object(None, "/Engine/BasicShapes/Cube.Cube")
CYL = unreal.load_object(None, "/Engine/BasicShapes/Cylinder.Cylinder")
GRID = unreal.load_object(None, "/Engine/EngineMaterials/WorldGridMaterial.WorldGridMaterial")
MAT = {k: unreal.load_object(None, "/Game/Pound/Materials/MI_Pound_%s.MI_Pound_%s" % (n, n)) for k, n in
       {"concrete": "Concrete", "steel": "Steel", "yellow": "SafetyYellow", "blue": "ConduitBlue"}.items()}
MAT["grid"] = GRID

for a in EAS.get_all_level_actors():
    if unreal.Name(TAG) in a.tags:
        EAS.destroy_actor(a)


def common(a, label, tags=()):
    a.set_actor_label(label)
    a.set_editor_property("tags", list(a.tags) + [unreal.Name(TAG)] + [unreal.Name(t) for t in tags])
    return a


def spawn(cls, x, y, z, yaw=0.0, pitch=0.0):
    return EAS.spawn_actor_from_class(cls, V(x, y, z), unreal.Rotator(roll=0.0, pitch=float(pitch), yaw=float(yaw)))


def solid(label, x0, x1, y0, y1, z0, z1, mat, mesh=CUBE, yaw=0.0):
    a = spawn(unreal.StaticMeshActor, (x0 + x1) / 2.0, (y0 + y1) / 2.0, (z0 + z1) / 2.0, yaw)
    a.static_mesh_component.set_static_mesh(mesh)
    if MAT.get(mat):
        a.static_mesh_component.set_material(0, MAT[mat])
    a.set_actor_scale3d(V((x1 - x0) / 100.0, (y1 - y0) / 100.0, (z1 - z0) / 100.0))
    return common(a, label)


def sign(text, x, y, z, size=30):
    a = spawn(unreal.TextRenderActor, x, y, z, -90)
    t = a.text_render
    t.set_editor_property("text", unreal.Text(text))
    t.set_editor_property("world_size", float(size))
    t.set_editor_property("horizontal_alignment", unreal.HorizTextAligment.EHTA_CENTER)
    t.set_editor_property("text_render_color", unreal.Color(r=255, g=255, b=255, a=255))
    return common(a, "Sign_" + text.replace(" ", "_"))


X, Y = 2000, 1500
solid("Floor", -X, X, -Y, Y, -50, 0, "grid")
for n, b in {"N": (-X, X, Y, Y + 40), "S": (-X, X, -Y - 40, -Y), "W": (-X - 40, -X, -Y, Y), "E": (X, X + 40, -Y, Y)}.items():
    solid("Wall_" + n, *b, 0, 260, "steel")

# slalom posts, 150 apart: a figure eight round any two, or a weave through all six
for i in range(6):
    solid("Post_%d" % i, -1500 + i * 150 - 9, -1500 + i * 150 + 9, 500 - 9, 500 + 9, 0, 90, "yellow", CYL)
sign("WEAVE", -1125, 640, 60)

# a square-cornered corridor, 90 wide: two right angles, then two left
c, h = "concrete", 60
solid("Bend_1", -400, 200, 480, 500, 0, h, c); solid("Bend_2", -400, 110, 590, 610, 0, h, c)
solid("Bend_3", 200, 220, 480, 900, 0, h, c);  solid("Bend_4", 90, 110, 610, 1010, 0, h, c)
solid("Bend_5", 220, 700, 880, 900, 0, h, c);  solid("Bend_6", 110, 700, 990, 1010, 0, h, c)
sign("CORNERS", 0, 640, 75)

# beams to walk along, and steps
solid("Beam_Wide", 900, 1500, 485, 515, 0, 45, "blue")
solid("Beam_Thin", 900, 1500, 645, 660, 0, 45, "yellow")
for i in range(4):
    solid("Step_%d" % i, 900 + i * 130, 1000 + i * 130, 900, 1000, 0, 40 * (i + 1), c)
solid("Ledge", 1450, 1800, 860, 1040, 0, 150, "steel")
sign("BEAMS AND STEPS", 1300, 1060, 60)

# loose things: grab, carry and swat
LOOSE = unreal.load_class(None, "/Script/CatVentures.CatLooseProp")
KIT = {"Bucket": 0.60, "Box_A": 0.40, "Box_B": 0.25, "Bowl_A": 0.10, "Tub": 0.30, "Bottle_Spray": 0.05}
for i, (k, w) in enumerate(KIT.items()):
    a = spawn(LOOSE, -1500 + i * 130, 1000, 0.0)
    a.get_editor_property("body").set_rest_collection(unreal.load_object(None, "/Game/Pound/Loose/GC_Pound_%s.GC_Pound_%s" % (k, k)))
    a.set_editor_property("weight", w)
    common(a, "Loose_" + k)
sign("GRAB AND SWAT", -1175, 1130, 60)

# light, fixed exposure (films must match), start, camera
sun = common(spawn(unreal.DirectionalLight, 0, 0, 800, 35, -52), "Sun")
sun.light_component.set_editor_property("intensity", 6.0)
sun.light_component.set_mobility(unreal.ComponentMobility.MOVABLE)
common(spawn(unreal.SkyAtmosphere, 0, 0, 0), "Sky")
sl = common(spawn(unreal.SkyLight, 0, 0, 600), "SkyLight")
sl.light_component.set_mobility(unreal.ComponentMobility.MOVABLE)
sl.light_component.set_editor_property("real_time_capture", True)
pp = common(spawn(unreal.PostProcessVolume, 0, 0, 0), "Exposure")
pp.set_editor_property("unbound", True)
s = pp.get_editor_property("settings")
for k, v in {"auto_exposure_method": unreal.AutoExposureMethod.AEM_MANUAL, "auto_exposure_bias": 1.6,
             "auto_exposure_apply_physical_camera_exposure": False, "motion_blur_amount": 0.0}.items():
    s.set_editor_property("override_" + k, True)
    s.set_editor_property(k, v)
pp.set_editor_property("settings", s)
for i in range(4):
    common(spawn(unreal.PlayerStart, -90 + i * 60, -1200, 30, 90), "Start_%d" % i)
cam = common(spawn(unreal.SceneCapture2D, 0, 0, -300), "FilmCamera", ("CatFeelCam",))
cam.capture_component2d.set_editor_property("capture_every_frame", False)
cam.capture_component2d.set_editor_property("capture_on_movement", False)

UES.get_editor_world().get_world_settings().set_editor_property(
    "default_game_mode", unreal.load_class(None, "/Game/Core/GM_PoundAdventure.GM_PoundAdventure_C"))
print("SAVED:", LES.save_current_level())
