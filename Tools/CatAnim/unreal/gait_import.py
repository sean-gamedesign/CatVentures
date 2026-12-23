# Brings gait_build.py's clips into the editor and lays out their blendspace. (2026-12-23)
#   exec(open(r"C:\Projects\CatVentures\Tools\CatAnim\unreal\gait_import.py").read())
#   gait_import(["Day_Trot"])      then, in a LATER call (the import runs on the next editor tick; from inside a call it crashes the editor):
#   gait_finish()                  curves, settings, blendspace, save.
import json
import os

import __main__
import unreal

_G_SRC = "C:/Projects/CatVentures/Saved/BlenderExchange/loco_day/"
_G_DIR = "/Game/CatAnim/Day"
_G_BS = _G_DIR + "/BS2_Cat_DayGait"
_G_AXIS = 240.0 / 400.0                     # ABP_Cat_V2 feeds the blendspace Speed x 1.6667


def gait_import(names):
    st = {"names": list(names), "done": False, "err": None, "h": None}

    def go(_dt):
        unreal.unregister_slate_post_tick_callback(st["h"])
        try:
            tasks = []
            for n in names:
                o = unreal.FbxImportUI()
                o.set_editor_property("import_mesh", False)
                o.set_editor_property("import_animations", True)
                o.set_editor_property("import_materials", False)
                o.set_editor_property("import_textures", False)
                o.set_editor_property("automated_import_should_detect_type", False)
                o.set_editor_property("skeleton", unreal.load_asset("/Game/AnimX/_Common/CatMannequin/Mesh/CatMnq_Skeleton"))
                o.set_editor_property("mesh_type_to_import", unreal.FBXImportType.FBXIT_ANIMATION)
                o.anim_sequence_import_data.set_editor_property("animation_length", unreal.FBXAnimationLengthImportType.FBXALIT_EXPORTED_TIME)
                t = unreal.AssetImportTask()
                t.filename, t.destination_path, t.destination_name = _G_SRC + n + ".fbx", _G_DIR, "A_" + n
                t.automated, t.replace_existing, t.save, t.options, t.factory = True, True, False, o, unreal.FbxFactory()
                tasks.append(t)
            unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks(tasks)
        except Exception:                   # noqa: BLE001
            import traceback
            st["err"] = traceback.format_exc()
        st["done"] = True
    st["h"] = unreal.register_slate_post_tick_callback(go)
    __main__._gait = st


def gait_finish():
    st = __main__._gait
    assert st["done"] and not st["err"], st
    L = unreal.AnimationLibrary
    for n in st["names"]:
        a = unreal.load_asset(_G_DIR + "/A_" + n)
        assert a, n
        d = json.load(open(_G_SRC + n + ".json"))
        a.set_editor_property("enable_root_motion", False)
        a.set_editor_property("force_root_lock", True)
        a.set_editor_property("loop", True)
        times = [i / 30.0 for i in range(d["keys"])]
        for c, v in d["curves"].items():
            if L.does_curve_exist(a, c, unreal.RawCurveTrackTypes.RCT_FLOAT):
                L.remove_curve(a, c)
            L.add_curve(a, c, unreal.RawCurveTrackTypes.RCT_FLOAT, False)
            L.add_float_curve_keys(a, c, times, v)
        unreal.EditorAssetLibrary.save_loaded_asset(a)
        print(n, round(a.get_play_length(), 3), "rate", round(a.get_play_length() / d["T"], 3), sorted(map(str, L.get_animation_curve_names(a, unreal.RawCurveTrackTypes.RCT_FLOAT))))


def gait_blendspace(rows):
    """rows = [(clip, lean -1..1, speed)]. The idle stays at 0."""
    E = unreal.EditorAssetLibrary
    if not E.does_asset_exist(_G_BS):
        E.duplicate_asset("/Game/Blueprints/BS2_Cat_Locomotion", _G_BS)
    b = unreal.load_asset(_G_BS)
    keep = [s for s in b.get_editor_property("sample_data") if s.get_editor_property("sample_value").y == 0.0][:1]
    out = list(keep)
    for n, x, v in rows:
        a = unreal.load_asset(_G_DIR + "/A_" + n)
        d = json.load(open(_G_SRC + n + ".json"))
        s = unreal.BlendSample()
        s.set_editor_property("animation", a)
        s.set_editor_property("sample_value", unreal.Vector(x, v / _G_AXIS, 0))
        s.set_editor_property("rate_scale", a.get_play_length() / d["T"])
        out.append(s)
    b.modify()
    b.set_editor_property("sample_data", out)
    if hasattr(unreal.CatAnimInstance, "rebuild_blend_space"):
        unreal.CatAnimInstance.rebuild_blend_space(b)      # new samples alone leave the old lookup table in place
    E.save_loaded_asset(b)
    for s in b.get_editor_property("sample_data"):
        print(s.get_editor_property("animation").get_name(), s.get_editor_property("sample_value").to_tuple(), round(s.get_editor_property("rate_scale"), 3))


_G_ROWS = (("Day_Creep", 40.0), ("Day_Walk", 90.0), ("Day_Brisk", 160.0), ("Day_Trot", 240.0), ("Day_Canter", 315.0), ("Day_Gallop", 390.0))


def gait_steady_paths():
    """The steady body (cat.Body 1) has a folder and a blendspace of its own; Day's stay as they were for cat.Body 0."""
    global _G_DIR, _G_BS
    _G_DIR = "/Game/CatAnim/Steady"
    _G_BS = _G_DIR + "/BS2_Cat_SteadyGait"


def gait_steady_import():
    gait_steady_paths()
    gait_import(["Steady_" + n[4:] + e for n, _ in _G_ROWS[:-1] for e in ("", "_L", "_R")])


def gait_steady_layout():
    """In a later call than gait_steady_import. Day's blendspace with every clip but the idle and the sprint swapped for its steady one."""
    gait_steady_paths()
    gait_finish()
    E = unreal.EditorAssetLibrary
    if not E.does_asset_exist(_G_BS):
        E.duplicate_asset("/Game/CatAnim/Day/BS2_Cat_DayGait", _G_BS)
    b, out = unreal.load_asset(_G_BS), []
    for s in unreal.load_asset("/Game/CatAnim/Day/BS2_Cat_DayGait").get_editor_property("sample_data"):
        a = s.get_editor_property("animation")
        p = _G_DIR + "/A_Steady_" + a.get_name()[6:]
        q = unreal.BlendSample()
        q.set_editor_property("animation", unreal.load_asset(p) if a.get_name().startswith("A_Day_") and E.does_asset_exist(p) else a)
        q.set_editor_property("sample_value", s.get_editor_property("sample_value"))
        q.set_editor_property("rate_scale", s.get_editor_property("rate_scale"))
        out.append(q)
    b.modify()
    b.set_editor_property("sample_data", out)
    unreal.CatAnimInstance.rebuild_blend_space(b)
    E.save_loaded_asset(b)
    print([s.get_editor_property("animation").get_name() for s in b.get_editor_property("sample_data")])


def gait_layout():
    """Every gait at its own speed, straight on and turning hard left (-1) and right (1)."""
    gait_blendspace([(n + e, x, v) for n, v in _G_ROWS for e, x in (("_L", -1.0), ("", 0.0), ("_R", 1.0))])


def gait_all(then=None):
    """Import everything, then finish and lay out a few ticks later; then() afterwards (start the trials)."""
    import time
    gait_import([n + e for n, _ in _G_ROWS for e in ("", "_L", "_R")])
    h = {"t": time.time()}

    def wait(_dt):
        if not __main__._gait["done"] or time.time() - h["t"] < 2.0:
            return
        unreal.unregister_slate_post_tick_callback(h["h"])
        gait_finish()
        gait_layout()
        if then:
            then()
    h["h"] = unreal.register_slate_post_tick_callback(wait)
