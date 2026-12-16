# Converged stills of Pound_KitReview from the editor viewport.  (2026-12-15)
#
#   import unreal; exec(open(r"C:\Projects\CatVentures\Tools\Pound\unreal\pound_capture.py").read())
#   shoot("hero")                 # one named view -> Saved/Screenshots/Pound/hero.png
#   shoot_all()                   # every view in VIEWS
#
# Why it loops: the editor's capture tool draws ONE frame per call. Lumen, the shadows and the
# anti-aliasing all build their picture over several frames, so a single capture is speckled and
# its kennel interiors are near black. Pinning the viewport camera to the pose first and drawing the
# same view several times lets them settle (found 2026-12-15: 2 frames = noise, 8+ = clean).
# It works with the editor minimised.

import base64
import json
import os

import unreal

_UES = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem)
_LES = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
SHOT_DIR = os.path.join(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()), "Saved", "Screenshots", "Pound")

# name: (location, (pitch, yaw))   - the capture is 90 degrees wide.  The map is the native-scale hall
# (pound_kitreview.py): 900 bay X 0..2700, 675 bay X 2700..5400, kennel wall at Y 2700.
VIEWS = {
    "overview_900": ((1350, 40, 600), (-15, 90)),
    "overview_675": ((4050, 40, 480), (-13, 90)),
    # the Blender hero camera, carried over to the native group's 3-tier bank
    "hero": ((1518, 2242, 110), (-2.3, 108.25)),
    "kit_900": ((1500, 1750, 190), (2, 97)),
    "kit_675": ((3980, 1850, 170), (3, 92)),
    "cat_eye": ((1392, 2348, 30), (14, 96)),
    "gaps": ((1140, 330, 430), (-22, 90)),
    "gaps_side": ((2350, 1150, 190), (-6, 172)),
    "long_jump": ((1900, 1575, 150), (-14, 0)),
    "corridors": ((3480, 1560, 330), (-14, -90)),
    "crawl": ((3750, 1210, 105), (-4, 90)),
    "ducts": ((4250, 1230, 190), (-13, -90)),
    "room_450": ((5060, 1330, 170), (-2, -90)),
    "corner": ((4180, 640, 300), (4, -51)),
    "corner_bank": ((4880, 2120, 200), (6, 52)),
    "step_60": ((1430, 2240, 120), (-4, 62)),
    "reach_test": ((2040, 820, 230), (-3, -90)),
    "thin_edge_150": ((850, 900, 170), (0, -90)),
    "thin_edge_190": ((850, 30, 170), (0, 90)),
    # close-ups use a 35-degree lens: (location, (pitch, yaw), fov)
    "detail_hinge": ((1434, 2518, 99), (-6.1, 63.4), 35),
    "detail_latch": ((1611, 2518, 75), (-6.0, 118.8), 35),
    "detail_junction": ((1436, 2520, 133.5), (-9.5, 68.2), 35),
}

def shoot(name, loc=None, rot=None, frames=10, out=None, fov=None):
    if loc is None:
        v = VIEWS[name]
        loc, rot = v[0], v[1]
        fov = v[2] if len(v) > 2 else fov
    _LES.editor_set_game_view(True)
    _LES.set_level_viewport_fov(float(fov or 90.0), _LES.get_active_viewport_config_key())   # always set: a close-up leaves it narrow
    _UES.set_level_viewport_camera_info(unreal.Vector(*loc), unreal.Rotator(roll=0.0, pitch=rot[0], yaw=rot[1]))
    args = json.dumps({
        "captureTransform": {"location": {"x": loc[0], "y": loc[1], "z": loc[2]},
                             "rotation": {"pitch": rot[0], "yaw": rot[1], "roll": 0}, "scale": {"x": 1, "y": 1, "z": 1}},
        "annotations": {"gridSpacing": 0, "gridExtent": 0, "gridHeight": 0, "maxLabelDistance": 0,
                        "classFilter": {"refPath": "/Script/Engine.Actor"}, "maxLabels": 0}})
    data = None
    for _ in range(frames):
        res = unreal.ToolsetRegistry.execute_tool("EditorToolset.EditorAppToolset", "CaptureViewport", args)
        assert res.is_complete and not res.error, res.error
        data = res.get_value_as_json_string()
    obj = json.loads(data)
    if isinstance(obj, str):                      # the registry hands back a JSON string inside a JSON string
        obj = json.loads(obj)
    png = base64.b64decode(obj["returnValue"]["image"]["data"])
    os.makedirs(SHOT_DIR, exist_ok=True)
    path = out or os.path.join(SHOT_DIR, name + ".png")
    with open(path, "wb") as fh:
        fh.write(png)
    print("SHOT %s  (%d frames, %d bytes)" % (path, frames, len(png)))
    return path


def shoot_all(frames=10):
    return [shoot(n, frames=frames) for n in VIEWS]


# ---- the cat, as a stand-in for stills --------------------------------------------------------
# The capture tool draws the EDITOR world even while a play session runs, so the playable cat never
# shows in it. For scale shots a posed copy of the cat's mesh is put in the editor world, shot, and
# removed again. It is never saved with the map.
_EAS = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
TEMP_TAG = "PoundTemp"


def stand_in_cat(x, y, heading, z=0.0):
    """The cat's own mesh in its idle pose, feet at z, nose pointing along `heading` (degrees)."""
    sk = unreal.load_object(None, "/Game/AnimX/Cats/LowPoly/Mesh/SK_Cat_L.SK_Cat_L")
    anim = unreal.load_object(None, "/Game/AnimX/_Common/CatMannequin/Anim/Idle/A_Cat_Idle_Base.A_Cat_Idle_Base")
    assert sk and anim
    a = _EAS.spawn_actor_from_class(unreal.SkeletalMeshActor, unreal.Vector(x, y, z),
                                    unreal.Rotator(roll=0.0, pitch=0.0, yaw=heading - 90.0))   # the mesh faces its own +Y
    c = a.skeletal_mesh_component
    c.set_skinned_asset_and_update(sk)
    c.set_animation_mode(unreal.AnimationMode.ANIMATION_SINGLE_NODE)
    c.override_animation_data(anim, False, False, 0.0, 1.0)
    c.set_update_animation_in_editor(True)
    c.set_material(0, unreal.load_object(None, "/Game/AnimX/Cats/LowPoly/Materials/MI_Cat_L_Red.MI_Cat_L_Red"))   # as PrimeCatBase
    a.set_actor_label("TEMP_StandInCat")
    a.set_editor_property("tags", [unreal.Name(TEMP_TAG)])
    return a


GROUPS = (("kit", 1350.0, 1.0),)                 # name, group centre X, actor scale. With COMPARE_SCALES: the three groups the generator prints
ROOM_Y = 2700.0


def group_cat_spot(gx, s):
    """In front of the open column of a group's 3-tier bank, 170 clear of its face (kit numbers are native 1.5x)."""
    return gx + 84.75 * s, ROOM_Y - 105.0 * s - 170.0


def shoot_scale_set(frames=12):
    """The same cat and the same two cameras in front of each group: what changes is the kennel."""
    clear_stand_ins()
    for _name, gx, s in GROUPS:
        cx, cy = group_cat_spot(gx, s)
        stand_in_cat(cx, cy, 100.0)
    for name, gx, s in GROUPS:
        cx, cy = group_cat_spot(gx, s)
        # the game camera's own framing at rest (measured in a play session: 145 behind, 51 above the capsule centre, 13 down)
        shoot("gamecam_" + name, (cx + 25.0, cy - 143.0, 75.0), (-12.9, 100.0), frames=frames)
        shoot("wide_" + name, (cx + 60.0, cy - 500.0, 110.0), (5.0, 97.0), frames=frames)


def clear_stand_ins():
    n = 0
    for a in _EAS.get_all_level_actors():
        if unreal.Name(TEMP_TAG) in a.tags:
            _EAS.destroy_actor(a)
            n += 1
    print("DELETED: %d stand-in actor(s)" % n)
