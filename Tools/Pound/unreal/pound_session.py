# pound_session.py: the small helpers the focused checks share (highlight, opening, props).  (2026-12-21)
# A check is a generator run one step a frame in a play session; it yields nothing and writes a flag file when done.
#
#   exec(open(".../pound_session.py").read(), globals())
#   def g(sw, cast): ...; yield from wait(sw, 1.0); ...
#   session(g, players=1, name="mycheck")        # then wait for Saved/Pound/Scripted/_mycheck.flag, and in a LATER call:
#   session_stop()
# sw = the host's world; cast = {"host": {own, auth, pc, world}, "client": {...}}: own = the cat on its own machine,
# auth = the server's copy of it. Clients beyond the first are cast["client2"], cast["client3"].
import json
import math
import os
import random
import time

import __main__
import unreal

exec(open(os.path.join(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()), "Tools", "Pound", "unreal", "pound_scripted.py")).read(), globals())
SCRIPTED = os.path.join(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()), "Saved", "Pound", "Scripted")
IA_GRAB = unreal.load_object(None, "/Game/Input/IA_Grab.IA_Grab")
IA_MEOW = unreal.load_object(None, "/Game/Input/IA_Meow.IA_Meow")
IA_SWAT = unreal.load_object(None, "/Game/Input/IA_Swat.IA_Swat")


def worlds():
    """Every play world, the host's first."""
    out = []
    for w in unreal.EditorLevelLibrary.get_pie_worlds(False):
        out.append(w)
    out.sort(key=lambda w: 0 if _SL.is_server(w) else 1)
    return out


def sub_of(gw):
    live = []
    for o in unreal.ObjectIterator(unreal.EnhancedInputLocalPlayerSubsystem):
        try:
            if o and not o.get_name().startswith("Default__") and o.get_world() == gw:
                live.append(o)
        except Exception:                          # noqa: BLE001
            pass
    return live[-1] if live else None


def _players(n):
    """The cast for n players, or None while somebody is still missing."""
    ws = worlds()
    if len(ws) < n:
        return None
    sw, cast = ws[0], {}
    for k, w in enumerate(ws[:n]):
        pc = _GS.get_player_controller(w, 0)
        own = _GS.get_player_pawn(w, 0)
        if not pc or not own:
            return None
        auth = own
        if k:
            pid = own.get_editor_property("player_state")
            if not pid:
                return None
            pid = pid.get_player_id() if hasattr(pid, "get_player_id") else pid.get_editor_property("player_id")
            auth = None
            for p in _GS.get_all_actors_of_class(sw, unreal.CatBase):
                ps = p.get_editor_property("player_state")
                if ps and (ps.get_player_id() if hasattr(ps, "get_player_id") else ps.get_editor_property("player_id")) == pid:
                    auth = p
            if not auth:
                return None
        cast["host" if k == 0 else "client" if k == 1 else "client%d" % k] = {"own": own, "auth": auth, "pc": pc, "world": w}
    return cast


def put(c, x, y, z, yaw, pitch=-12.0):
    for p in {id(q): q for q in (c["own"], c["auth"])}.values():
        p.get_editor_property("character_movement").stop_movement_immediately()
        p.set_actor_location_and_rotation(_V(x, y, z), unreal.Rotator(roll=0.0, pitch=0.0, yaw=yaw), False, True)
    c["pc"].set_control_rotation(unreal.Rotator(roll=0.0, pitch=pitch, yaw=yaw))


def wait(w, s):
    t = _GS.get_time_seconds(w)
    while _GS.get_time_seconds(w) - t < s:
        yield


def cmd(w, text, pc=None):
    _SL.execute_console_command(w, text, pc)


def label(comp):
    return comp.get_owner().get_actor_label() if comp else None


def props(w):
    return {p.get_actor_label(): p for p in _GS.get_all_actors_of_class(w, unreal.CatLooseProp)}


def where(prop):
    return _SL.get_component_bounds(prop.get_editor_property("body"))[0]


def session(gen, players=1, name="session", ready=2.0, settings=None):
    """settings: {property of LevelEditorPlaySettings: value}, put back by session_stop()."""
    os.makedirs(SCRIPTED, exist_ok=True)
    flag = os.path.join(SCRIPTED, "_%s.flag" % name)
    st = {"g": None, "err": None, "done": False, "busy": False, "flag": flag}
    if os.path.exists(flag):
        os.remove(flag)

    def end(text):
        st["done"] = True
        with open(flag, "w", encoding="utf-8") as fh:
            fh.write(text)

    def tick(_dt):
        if st["done"] or st["busy"]:
            return
        st["busy"] = True
        try:
            if st["g"] is None:
                cast = _players(players)
                if not cast or _GS.get_time_seconds(cast["host"]["world"]) < ready:
                    return
                st["g"] = gen(cast["host"]["world"], cast)
            next(st["g"])
        except StopIteration:
            end("done")
        except Exception:                          # noqa: BLE001
            import traceback
            st["err"] = traceback.format_exc()[-1500:]
            end("error " + st["err"])
        finally:
            st["busy"] = False

    st["h"], st["thr"], st["pl"] = unreal.register_slate_post_tick_callback(tick), _throttle(False), _pie_players(players)
    __main__._session = st
    unreal.ToolsetRegistry.execute_tool("EditorToolset.EditorAppToolset", "StartPIE",
                                        json.dumps({"options": {"bSimulate": False, "playMode": "PlayMode_InViewPort", "warmupSeconds": 0}}))


def session_stop():
    st = __main__._session
    unreal.unregister_slate_post_tick_callback(st["h"])
    if _LES.is_in_play_in_editor():
        unreal.ToolsetRegistry.execute_tool("EditorToolset.EditorAppToolset", "StopPIE", "{}")
    _throttle(st["thr"])
    _pie_players(st["pl"])
    print("stopped", st["err"] or "clean")


def save(name, data):
    with open(os.path.join(SCRIPTED, name + ".json"), "w", encoding="utf-8") as fh:
        json.dump(data, fh, indent=1)
