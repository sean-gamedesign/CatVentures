# Scripted play: drive the real cat through the game's own input, and record what it does.  (2026-12-15)
#
# For MECHANICAL questions only - "does a grab fire here", "does the cat end up inside X", "what path did
# the body take" - and for before / after comparisons of a code or kit change. Feel and looks stay with
# a person at the keyboard. Small on purpose: one file, no framework.
#
#   import unreal; exec(open(r"C:\Projects\CatVentures\Tools\Pound\unreal\pound_scripted.py").read())
#   run([trial(...), trial(...)], name="doors")     # starts a play session and returns at once
#   status()                                        # poll: "trial 3 of 12 ..."
#   finish()                                        # when done: stops the session, restores settings, writes the file
#   stop()                                          # give up early (same clean-up)
#
# A trial puts the cat somewhere, faces it (and the camera) along `yaw`, holds the move input, and presses
# jump once. Everything is in the map's world units and seconds:
#
#   trial(name, start=(x, y, z), yaw=90, pre=0.45, jump=0.04, sprint=False, after=1.3, record=2.3,
#         jump_after_travel=None, move=(0, 1), bones=False)
#     pre                 seconds of walking before the jump press (use it for "pressed against the face")
#     jump_after_travel   or: press jump once the cat has moved this far from `start` (use it for run-ups)
#     jump                seconds the jump input is held: 0 = no jump, 0.04 = a tap, 0.7 = a full hold
#     after / record      seconds after the jump press that the move input stays held / that the trial lasts
#     move                the move input, (right, forward) relative to the camera
#     bones               also record the head and the four paws every frame (for "is the visible cat inside it")
#     jump2               (delay, hold): a SECOND jump press, `delay` seconds after the first (a kick off a wall cling)
#     steer               a different move input from the jump press on (steering in the air)
#
# run(..., fps=30) caps the frame rate for the session (t.MaxFPS) and puts it back afterwards.
# run(..., film={"trials": {0: (camera_xyz, look_at_xyz)}}) also saves stills of those trials from a fixed
# camera, into Saved/Pound/Scripted/film_<name>/ - the only way to SEE a scripted trial. Filming costs
# frame time, so film in a run of its own and never measure on it.
# run(..., players=2) plays a 2-player session (listen server + one client, both in this process) and a
# trial takes who="client" to drive the CLIENT's cat. Such a trial also records "far": the same cat as the
# OTHER machine has it (the server's copy of the client's cat; for a host trial, the client's copy of the
# host's cat) - x, y, z, grabbing, grab progress per frame, in step with the track. That is the multiplayer
# check: do the two machines move the cat along the same path, and does it end in the same place.
# run(..., knobs={"wall_cling_reach": 45.0}) is for EXPERIMENTS: it sets those properties on the traversal
# component of the play session's cats, so a proposed value can be tried before anyone changes it. Nothing
# is saved - the cats of a play session are thrown away with it - and the result file records the knobs.
# While a run is going, Saved/Pound/Scripted/_done.flag does not exist; it appears when the last trial ends.
#
# Results: Saved/Pound/Scripted/<stamp>_<name>.json - per trial the spec, where it ended, whether and where a
# grab fired, and the frame-by-frame track (t, x, y, z, vz, grabbing, grab progress, clinging, kicking, vx, vy
# [, bones]). PawPrint
# writes its own channel and log files for the session as always.
#
# Two things this depends on (found 2026-12-15):
#   * with the editor window in the background the whole editor ticks at 3 frames a second and every result
#     is garbage. The run switches the editor's "use less CPU when in background" off and finish() restores it;
#   * input is injected through the Enhanced Input subsystem every frame, which is the same path a key takes.

import datetime
import json
import os

import __main__
import unreal

_UES = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem)
_LES = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
_GS = unreal.GameplayStatics
_SL = unreal.SystemLibrary
_V = unreal.Vector
_OUT = os.path.join(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()), "Saved", "Pound", "Scripted")
# load_object, not EditorAssetLibrary: that one refuses to work during play and hands back None - and this
# file is run again for every status() call. (It happened: the first poll of a run silenced the cat.)
_IA = {k: unreal.load_object(None, "/Game/Input/IA_%s.IA_%s" % (k, k)) for k in ("Move", "Jump", "Sprint")}
assert all(_IA.values()), "input actions not found: %s" % _IA
_BONES = ("Head", "Hand_L", "Hand_R", "Foot_L", "Foot_R")
_SETTLE = 0.30


def trial(name, start, yaw=90.0, pre=0.45, jump=0.04, sprint=False, after=1.3, record=2.3,
          jump_after_travel=None, move=(0.0, 1.0), bones=False, who="host", jump2=None, steer=None, **note):
    return {"name": name, "start": tuple(start), "yaw": float(yaw), "pre": pre, "jump": jump, "sprint": sprint,
            "after": after, "record": record, "jump_after_travel": jump_after_travel, "move": tuple(move),
            "bones": bones, "who": who, "jump2": jump2, "steer": steer, "note": note}


def _throttle(value=None):
    cdo = unreal.load_object(None, "/Script/UnrealEd.Default__EditorPerformanceSettings")
    was = cdo.get_editor_property("bThrottleCPUWhenNotForeground")
    if value is not None:
        cdo.set_editor_property("bThrottleCPUWhenNotForeground", value)
    return was


def _pie_players(n=None):
    """The editor's "number of players" for a play session. (The net mode cannot be read or set from Python;
    run() checks the saved setting says listen server.)"""
    cdo = unreal.load_object(None, "/Script/UnrealEd.Default__LevelEditorPlaySettings")
    was = cdo.get_editor_property("PlayNumberOfClients")
    if n is not None and n != was:
        cdo.set_editor_property("PlayNumberOfClients", n)
    return was


def _net_mode_saved():
    ini = os.path.join(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()),
                       "Saved", "Config", "WindowsEditor", "EditorPerProjectUserSettings.ini")
    try:
        with open(ini, encoding="utf-8", errors="replace") as fh:
            for line in fh:
                if line.startswith("PlayNetMode="):
                    return line.strip().split("=", 1)[1]
    except OSError:
        pass
    return None


def _cast(map_name):
    """Who is who in a 2-player session: per player the cat as its OWNER has it, its controller, its world,
    the server's copy of it, and the copy the other machine sees."""
    worlds = [w for w in unreal.EditorLevelLibrary.get_pie_worlds(False) if w is not None and w.get_name() == map_name]
    srv = [w for w in worlds if _SL.is_server(w)]
    cli = [w for w in worlds if not _SL.is_server(w)]
    if not srv or not cli:
        return None
    ws, wc = srv[0], cli[0]
    host_pc, host_pawn = _GS.get_player_controller(ws, 0), _GS.get_player_pawn(ws, 0)
    cli_pawn_srv = _GS.get_player_pawn(ws, 1)
    cli_pc, cli_pawn = _GS.get_player_controller(wc, 0), _GS.get_player_pawn(wc, 0)
    if None in (host_pc, host_pawn, cli_pawn_srv, cli_pc, cli_pawn):
        return None
    others = [a for a in _GS.get_all_actors_of_class(wc, unreal.CatBase) if a != cli_pawn]
    if not others:
        return None
    return {"host": {"own": host_pawn, "pc": host_pc, "world": ws, "auth": host_pawn, "far": others[0]},
            "client": {"own": cli_pawn, "pc": cli_pc, "world": wc, "auth": cli_pawn_srv, "far": cli_pawn_srv}}


def _prop(obj, *names):
    for n in names:
        try:
            return obj.get_editor_property(n)
        except Exception:                       # noqa: BLE001 - the property is not exposed under that name
            continue
    return None


def _film_frame(gw, st, cur, t_rel):
    """One still of the play world from a fixed camera (a scene capture: the editor's own screenshot
    tools draw the EDITOR world, even during play). Filming costs frame time - never measure on a filmed run."""
    f = st["film"]
    cam, look = f["trials"][st["i"]]
    if st.get("cap") is None:
        # Python cannot spawn into the play world, so run() put a capture actor in the EDITOR map
        # (tag PoundTemp) and the play session copied it. Find the copy.
        found = _GS.get_all_actors_of_class(gw, unreal.SceneCapture2D)
        assert found, "no film camera in the play world"
        a = found[0]
        c = a.capture_component2d
        size = f.get("size", (960, 540))
        st["rt"] = unreal.RenderingLibrary.create_render_target2d(gw, size[0], size[1], unreal.TextureRenderTargetFormat.RTF_RGBA8)
        c.set_editor_property("texture_target", st["rt"])
        c.set_editor_property("capture_source", unreal.SceneCaptureSource.SCS_FINAL_COLOR_LDR)
        c.set_editor_property("capture_every_frame", False)
        c.set_editor_property("capture_on_movement", False)
        c.set_editor_property("always_persist_rendering_state", True)     # keeps Lumen's and the anti-aliasing's history between stills
        c.set_editor_property("fov_angle", float(f.get("fov", 35.0)))
        # a scene capture comes out far darker than the game view (it has no exposure history): lift it
        pp = c.get_editor_property("post_process_settings")
        pp.set_editor_property("override_auto_exposure_bias", True)
        pp.set_editor_property("auto_exposure_bias", float(f.get("exposure_bias", 2.5)))
        c.set_editor_property("post_process_settings", pp)
        c.set_editor_property("post_process_blend_weight", 1.0)
        st["cap"] = a
        st["film_dir"] = os.path.join(_OUT, "film_" + st["name"])
        os.makedirs(st["film_dir"], exist_ok=True)
    a = st["cap"]
    a.set_actor_location_and_rotation(_V(*cam), unreal.MathLibrary.find_look_at_rotation(_V(*cam), _V(*look)), False, True)
    a.capture_component2d.capture_scene()
    if t_rel >= -0.02:                                  # the frames before that only warm the picture up
        k = cur.setdefault("stills", 0)
        unreal.RenderingLibrary.export_render_target(gw, st["rt"], st["film_dir"], "t%02d_%02d_%+.2fs.png" % (st["i"], k, t_rel))
        cur["stills"] = k + 1


def run(trials, name="run", fps=None, map_name="Pound_KitReview", film=None, players=1, knobs=None):
    """film = {"trials": {trial index: (camera (x, y, z), look-at (x, y, z))}, "every": 0.1, "seconds": 1.5, "fov": 35}
    players = 2: a listen server and one client; trials with who="client" drive the client's cat."""
    old = getattr(__main__, "_pound_scripted", None)
    assert not (old and old.get("handle") is not None), "a scripted run is still going: status() / finish() / stop()"
    assert _UES.get_editor_world().get_name() == map_name, "open %s first" % map_name
    assert not _LES.is_in_play_in_editor(), "a play session is already running"
    assert players in (1, 2)
    assert players == 2 or all(t.get("who", "host") == "host" for t in trials), "a client trial needs players=2"
    if players == 2:
        assert _net_mode_saved() == "PIE_ListenServer", "set Play > Net Mode to 'Play As Listen Server' first (it reads %s)" % _net_mode_saved()
    st = {"name": name, "trials": list(trials), "i": 0, "t0": None, "cur": None, "out": [], "done": False, "err": None,
          "handle": None, "sub": None, "ticks": 0, "first": None, "last": None, "fps": fps, "fps_set": False,
          "map": map_name, "throttle_was": _throttle(False), "file": None, "finished": False, "film": film, "cap": None,
          "ia": dict(_IA),                         # the run keeps its own copies: nothing a later exec does can blank them
          "players": players, "players_was": _pie_players(players), "cast": None, "subs_by": {}, "waited": 0,
          "knobs": dict(knobs or {}), "knobs_was": None}

    def find_sub(gw):
        # Subsystems of EARLIER play sessions can still be in memory; input sent to one of those goes
        # nowhere and the cat stands still (it happened: a whole run of 35 trials). Take this world's.
        live = []
        for o in unreal.ObjectIterator(unreal.EnhancedInputLocalPlayerSubsystem):
            if o is None or o.get_name().startswith("Default__"):
                continue
            try:
                if o.get_world() == gw:
                    live.append(o)
            except Exception:                       # noqa: BLE001 - a dying object
                continue
        st["subs"] = len(live)
        return live[-1] if live else None

    def tick(_dt):
        try:
            if st["done"]:
                return
            gw = _UES.get_game_world()
            if gw is None or gw.get_name() != map_name:
                return
            if st["players"] == 1:
                pawn, pc = _GS.get_player_pawn(gw, 0), _GS.get_player_controller(gw, 0)
                if pawn is None or pc is None:
                    return
                cast = {"host": {"own": pawn, "pc": pc, "world": gw, "auth": pawn, "far": None}}
            else:
                if st["cast"] is None:
                    st["cast"] = _cast(map_name)
                    if st["cast"] is None:
                        st["waited"] += 1
                        if st["waited"] > 3000:
                            st["err"], st["done"] = "the 2-player session never came up (one server world + one client world, both with a cat)", True
                        return
                cast = st["cast"]
                gw = cast["host"]["world"]
            now = _GS.get_time_seconds(gw)
            st["first"] = now if st["first"] is None else st["first"]
            st["last"] = now
            st["ticks"] += 1
            if st["fps"] and not st["fps_set"]:
                _SL.execute_console_command(gw, "t.MaxFPS %d" % st["fps"])
                st["fps_set"] = True
            if not st["subs_by"]:
                for k, c in cast.items():
                    st["subs_by"][k] = find_sub(c["world"])
                if any(v is None for v in st["subs_by"].values()):
                    st["err"], st["done"] = "no EnhancedInputLocalPlayerSubsystem for %s" % [k for k, v in st["subs_by"].items() if v is None], True
                    return
                st["sub"] = st["subs_by"]["host"]
            if st["knobs"] and st["knobs_was"] is None:          # an experiment's values, on every copy of every cat in this session
                st["knobs_was"] = {}
                for c in cast.values():
                    for p in (c["own"], c["auth"], c["far"]):
                        if p is None:
                            continue
                        for k, v in st["knobs"].items():
                            st["knobs_was"].setdefault(k, p.traversal.get_editor_property(k))
                            p.traversal.set_editor_property(k, v)
            if st["i"] >= len(st["trials"]):
                st["done"] = True
                os.makedirs(_OUT, exist_ok=True)
                with open(os.path.join(_OUT, "_done.flag"), "w") as fh:     # something outside the editor can wait on this
                    fh.write(st["name"])
                return
            tr = st["trials"][st["i"]]
            who = cast[tr.get("who", "host")]
            pawn, pc, other, sub = who["own"], who["pc"], who["far"], st["subs_by"][tr.get("who", "host")]
            if st["t0"] is None:
                if now < (1.5 if st["players"] == 1 else 3.0):
                    return
                # the owner's copy and - for the client's cat - the server's copy too, so the two start agreed
                for p in ([pawn] if who["auth"] == pawn else [pawn, who["auth"]]):
                    p.get_editor_property("character_movement").stop_movement_immediately()
                    p.set_actor_location_and_rotation(_V(*tr["start"]), unreal.Rotator(roll=0.0, pitch=0.0, yaw=tr["yaw"]), False, True)
                pc.set_control_rotation(unreal.Rotator(roll=0.0, pitch=-12.0, yaw=tr["yaw"]))
                st["t0"] = now
                st["cur"] = {"spec": tr, "t_start": round(now, 3), "tj": None, "track": [], "grab": None, "bones": [] if tr["bones"] else None,
                             "far": [] if other is not None else None, "far_bones": [] if (other is not None and tr["bones"]) else None}
                return
            cur = st["cur"]
            el = now - st["t0"]
            loc, vel = pawn.get_actor_location(), pawn.get_velocity()
            if cur["tj"] is None and el >= _SETTLE:
                travelled = ((loc.x - tr["start"][0]) ** 2 + (loc.y - tr["start"][1]) ** 2) ** 0.5
                far = tr["jump_after_travel"] is not None and travelled >= tr["jump_after_travel"]
                late = el >= _SETTLE + (tr["pre"] if tr["jump_after_travel"] is None else 6.0)
                if far or late:
                    cur["tj"] = el
                    cur["at_jump"] = (round(loc.x, 1), round(loc.y, 1), round(loc.z, 1), round((vel.x ** 2 + vel.y ** 2) ** 0.5, 1))
            tj = cur["tj"]
            if el >= _SETTLE and (tj is None or el < tj + tr["after"]):
                mv = tr["steer"] if (tj is not None and tr.get("steer")) else tr["move"]
                sub.inject_input_vector_for_action(st["ia"]["Move"], _V(mv[0], mv[1], 0.0), [], [])
                if tr["sprint"]:
                    sub.inject_input_vector_for_action(st["ia"]["Sprint"], _V(1.0, 0.0, 0.0), [], [])
            if tj is not None and tr["jump"] > 0.0 and el < tj + tr["jump"]:
                sub.inject_input_vector_for_action(st["ia"]["Jump"], _V(1.0, 0.0, 0.0), [], [])
            j2 = tr.get("jump2")
            if tj is not None and j2 and tj + j2[0] <= el < tj + j2[0] + j2[1]:
                sub.inject_input_vector_for_action(st["ia"]["Jump"], _V(1.0, 0.0, 0.0), [], [])
            grabbing = bool(_prop(pawn, "go_mantle", "b_go_mantle", "bGoMantle"))
            prog = _prop(pawn, "mantle_progress", "MantleProgress")
            if grabbing and cur["grab"] is None:
                cur["grab"] = {"t": round(el, 3), "at": (round(loc.x, 1), round(loc.y, 1), round(loc.z, 1)), "vz": round(vel.z, 1)}
            clinging = bool(_prop(pawn, "go_wall_attach"))
            if clinging and cur.get("cling") is None:
                cur["cling"] = {"t": round(el, 3), "at": (round(loc.x, 1), round(loc.y, 1), round(loc.z, 1)), "vz": round(vel.z, 1)}
            cur["track"].append((round(el, 4), round(loc.x, 2), round(loc.y, 2), round(loc.z, 2), round(vel.z, 1),
                                 1 if grabbing else 0, None if prog is None else round(float(prog), 3), 1 if clinging else 0,
                                 1 if _prop(pawn, "go_wall_kick") else 0, round(vel.x, 1), round(vel.y, 1)))
            if cur["bones"] is not None:
                mesh = pawn.mesh
                row = []
                for b in _BONES:
                    p = mesh.get_socket_location(b)
                    row.extend((round(p.x, 1), round(p.y, 1), round(p.z, 1)))
                cur["bones"].append(row)
            if cur["far"] is not None:                      # the same cat on the other machine, same instant
                fl, fp = other.get_actor_location(), _prop(other, "mantle_progress")
                cur["far"].append((round(fl.x, 2), round(fl.y, 2), round(fl.z, 2), 1 if _prop(other, "go_mantle") else 0,
                                   None if fp is None else round(float(fp), 3)))
                if cur["far_bones"] is not None:
                    row = []
                    for b in _BONES:
                        p = other.mesh.get_socket_location(b)
                        row.extend((round(p.x, 1), round(p.y, 1), round(p.z, 1)))
                    cur["far_bones"].append(row)
            fm = st["film"]
            if fm and st["i"] in fm["trials"] and (tj is None or el <= tj + fm.get("seconds", 1.5)):
                if el - cur.get("filmed", -9.0) >= fm.get("every", 0.1):
                    cur["filmed"] = el
                    _film_frame(gw, st, cur, (el - tj) if tj is not None else -9.0)
            if tj is not None and el >= tj + tr["record"]:
                cur["end"] = (round(loc.x, 1), round(loc.y, 1), round(loc.z, 1))
                cur["z_max"] = max(r[3] for r in cur["track"])
                # the tool's own check: a cat that was told to move and did not means the input is not arriving
                reach = max(((r[1] - tr["start"][0]) ** 2 + (r[2] - tr["start"][1]) ** 2) ** 0.5 for r in cur["track"])
                if reach < 2.0 and (tr["move"][0] or tr["move"][1]):
                    st["stood_still"] = st.get("stood_still", 0) + 1
                    if st["i"] == 0:
                        st["err"], st["done"] = "the cat did not move in the first trial: input is not reaching it", True
                st["out"].append(cur)
                st["i"] += 1
                st["t0"] = None
        except Exception as ex:                    # noqa: BLE001 - never raise out of an editor tick
            st["err"], st["done"] = repr(ex), True

    flag = os.path.join(_OUT, "_done.flag")
    if os.path.exists(flag):
        os.remove(flag)
    if film:
        old_dir = os.path.join(_OUT, "film_" + name)
        if os.path.isdir(old_dir):                  # an earlier run's stills would mix with this one's
            for fn in os.listdir(old_dir):
                if fn.endswith(".png"):
                    os.remove(os.path.join(old_dir, fn))
        eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
        cam = eas.spawn_actor_from_class(unreal.SceneCapture2D, _V(0.0, 0.0, 500.0))
        cam.set_actor_label("TEMP_FilmCamera")
        cam.set_editor_property("tags", [unreal.Name("PoundTemp")])     # the map generator deletes PoundTemp; finish() does too
        cam.capture_component2d.set_editor_property("capture_every_frame", False)
        cam.capture_component2d.set_editor_property("capture_on_movement", False)
    st["handle"] = unreal.register_slate_post_tick_callback(tick)
    __main__._pound_scripted = st
    res = unreal.ToolsetRegistry.execute_tool("EditorToolset.EditorAppToolset", "StartPIE",
        json.dumps({"options": {"bSimulate": False, "playMode": "PlayMode_InViewPort", "warmupSeconds": 0}}))
    total = sum(_SETTLE + (t["pre"] if t["jump_after_travel"] is None else 1.5) + t["record"] for t in trials)
    print("STARTED '%s': %d trial(s), %d player(s), about %.0f s of play%s (error: %s)" % (name, len(trials), players, total + 2.0,
          (", capped at %d fps" % fps) if fps else "", res.error or "none"))


def status():
    st = getattr(__main__, "_pound_scripted", None)
    if not st:
        return "nothing run"
    span = (st["last"] - st["first"]) if st["first"] is not None else 0.0
    return "'%s': trial %d of %d | done %s | error %s | %.0f ticks/s over %.1f s | file %s" % (
        st["name"], min(st["i"] + 1, len(st["trials"])), len(st["trials"]), st["done"], st["err"],
        (st["ticks"] / span) if span > 0 else 0.0, span, st["file"])


def finish(force=False):
    """Stop the play session, put the settings back, write the result file. Returns the result list."""
    st = getattr(__main__, "_pound_scripted", None)
    assert st, "nothing run"
    if st["finished"]:
        return st["out"]
    if not st["done"] and not force:
        print("not done yet: " + status())
        return None
    if st.get("handle") is not None:
        unreal.unregister_slate_post_tick_callback(st["handle"])
        st["handle"] = None
    gw = _UES.get_game_world()
    if gw is not None and st["fps_set"]:
        _SL.execute_console_command(gw, "t.MaxFPS 0")
    if _LES.is_in_play_in_editor():
        unreal.ToolsetRegistry.execute_tool("EditorToolset.EditorAppToolset", "StopPIE", "{}")
    _throttle(st["throttle_was"])
    _pie_players(st.get("players_was", 1))
    st["remove_film_camera"] = bool(st["film"])       # the editor's copy goes once the play session is really over: see _cleanup()
    os.makedirs(_OUT, exist_ok=True)
    span = (st["last"] - st["first"]) if st["first"] is not None else 0.0
    path = os.path.join(_OUT, "%s_%s.json" % (datetime.datetime.now().strftime("%Y%m%d-%H%M%S"), st["name"]))
    with open(path, "w", encoding="utf-8") as fh:
        json.dump({"name": st["name"], "map": st["map"], "fps_cap": st["fps"], "ticks_per_s": round(st["ticks"] / span, 1) if span > 0 else None,
                   "error": st["err"], "players": st.get("players", 1), "bones": list(_BONES),
                   "track_columns": ["t", "x", "y", "z", "vz", "grabbing", "grab_progress", "clinging", "kicking", "vx", "vy"],
                   "knobs": st.get("knobs") or None, "knobs_were": st.get("knobs_was"),
                   "far_columns": ["x", "y", "z", "grabbing", "grab_progress"],
                   "trials": st["out"]}, fh)
    st["file"], st["finished"] = path, True
    print("WROTE %s  (%d of %d trials, %.0f ticks/s, error %s, stood still in %d)" % (path, len(st["out"]), len(st["trials"]),
          (st["ticks"] / span) if span > 0 else 0.0, st["err"], st.get("stood_still", 0)))
    return st["out"]


def stop():
    return finish(force=True)


def cleanup():
    """After a FILMED run, once the play session has ended: remove the film camera from the editor map.
    It leaves the map marked as changed - re-run the map generator (which also deletes PoundTemp and saves)
    or simply do not save."""
    assert not _LES.is_in_play_in_editor(), "the play session is still ending: call this again in a moment"
    eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    n = 0
    for a in eas.get_all_level_actors():
        if a.get_actor_label() == "TEMP_FilmCamera":
            eas.destroy_actor(a)
            n += 1
    print("DELETED: %d film camera(s)" % n)
