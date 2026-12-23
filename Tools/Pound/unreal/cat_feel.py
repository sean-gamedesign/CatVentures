import math
# Cat Feel: timed ground-movement trials, measured or filmed.  (2026-12-22)
#
# pound_scripted.py ties its steering change to the jump; this one drives a timeline of real inputs and records facing,
# travel, wish, lean and the paws together. The play session runs on a FIXED time step, so a filmed run (slow to draw)
# moves the cat exactly like a measured one.
#
#   import unreal; exec(open(r"C:\Projects\CatVentures\Tools\Pound\unreal\cat_feel.py").read())
#   feel_run([ft("corner_L", [(1.2, (0, 1)), (2.4, (-1, 0))])], name="base", cvars={"cat.Feel": 0})
#   feel_status()      feel_finish()  (in a later call)
#
# ft(name, keys, sprint=[(t0, t1)], jump=[(t, hold)], cam=[(t0, t1, deg_per_s)], grab=[(t0, t1)], swat=[t], start, yaw, who)
#   keys = [(until, (right, forward))], camera-relative, times in seconds from the trial's start; None = no key.
# film = {"every": 2, "view": "game" | (dx, dy, dz), "size": (w, h), "fov"}: "game" is the player's own camera; an offset
#   is a camera that travels with the cat. Stills go to Saved/CatFeel/film_<name>/<trial>/.
# Results: Saved/CatFeel/<name>.json. Done flag: Saved/CatFeel/_done.flag

import json
import os
import shutil

import __main__
import unreal

_F_UES = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem)
_F_LES = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
_F_GS, _F_SL = unreal.GameplayStatics, unreal.SystemLibrary
_F_OUT = os.path.join(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()), "Saved", "CatFeel")
_F_BONES = ("Hand_L", "Hand_R", "Foot_L", "Foot_R", "Head", "Spine", "Spine_3", "Thigh_L", "Thigh_R", "Shoulder_L", "Shoulder_R", "tail_3", "tail_7")
_F_VARS = ("speed", "lean_amount", "turn_rate_anim", "speed_type", "go_turn", "go_pivot", "go_skid", "go_start_step",
           "jump_phase", "accel_lean_amount", "play_rate_interp", "is_grabbing", "is_sprinting", "foot_ik_alpha")
_F_EXTRA = ("feel_turn_rate", "feel_hip_yaw", "feel_chest_yaw", "feel_gait_rate")       # the pass's own; absent on the baseline


def ft(name, keys, sprint=(), jump=(), cam=(), grab=(), swat=(), start=(0.0, -600.0), yaw=90.0, who="host", tail=0.6, z=24.0, props=None):
    """props: cat settings for this trial only (put them back in the next one: they stay set)."""
    return {"name": name, "keys": list(keys), "sprint": list(sprint), "jump": list(jump), "cam": list(cam), "grab": list(grab),
            "swat": list(swat), "start": (start[0], start[1], z), "yaw": float(yaw), "who": who, "end": keys[-1][0] + tail, "props": props or {}}


def _f_engine():
    for i in range(4):
        o = unreal.find_object(None, "/Engine/Transient.UnrealEdEngine_%d" % i)
        if o:
            return o
    raise RuntimeError("no engine object")


def _f_val(o, n):
    try:
        v = o.get_editor_property(n)
    except Exception:                      # noqa: BLE001
        return None
    if isinstance(v, bool):
        return int(v)
    if isinstance(v, unreal.EnumBase):
        return v.value
    return round(float(v), 4)


def feel_run(trials, name, cvars=None, film=None, fps=60, players=1, map_name="Proto_CatFeel", props=None, speed=4):
    """speed: the session runs this many times faster with the SAME game step (one player, unfilmed runs only)."""
    speed = 1 if (film or players > 1) else speed
    old = getattr(__main__, "_feel", None)
    assert not (old and old["handle"] is not None), "a run is still going"
    assert not _F_LES.is_in_play_in_editor(), "stop play first"
    if _F_UES.get_editor_world().get_name() != map_name:
        assert not unreal.EditorLoadingAndSavingUtils.get_dirty_map_packages(), "unsaved map open"
        assert _F_LES.load_level("/Game/Maps/" + map_name)
    ia = {k: unreal.load_object(None, "/Game/Input/IA_%s.IA_%s" % (k, k)) for k in ("Move", "Jump", "Sprint", "Grab", "Swat")}
    assert all(ia.values())
    os.makedirs(_F_OUT, exist_ok=True)
    flag = os.path.join(_F_OUT, "_done.flag")
    if os.path.exists(flag):
        os.remove(flag)
    eng = _f_engine()
    perf = unreal.load_object(None, "/Script/UnrealEd.Default__EditorPerformanceSettings")
    play = unreal.load_object(None, "/Script/UnrealEd.Default__LevelEditorPlaySettings")
    st = {"name": name, "i": 0, "t0": None, "cur": None, "out": [], "err": None, "done": False, "handle": None, "ticks": 0,
          "was": (eng.get_editor_property("bUseFixedFrameRate"), eng.get_editor_property("FixedFrameRate"),
                  perf.get_editor_property("bThrottleCPUWhenNotForeground"), play.get_editor_property("PlayNumberOfClients")),
          "cast": None, "subs": {}, "setup": False, "rt": None, "wait": 0}
    eng.set_editor_property("FixedFrameRate", float(fps * speed))
    eng.set_editor_property("bUseFixedFrameRate", True)
    perf.set_editor_property("bThrottleCPUWhenNotForeground", False)
    play.set_editor_property("PlayNumberOfClients", players)
    if film:
        shutil.rmtree(os.path.join(_F_OUT, "film_" + name), ignore_errors=True)

    def cast():
        gw = _F_UES.get_game_world()
        if players == 1:
            if gw is None or gw.get_name() != map_name:
                return None
            p, c = _F_GS.get_player_pawn(gw, 0), _F_GS.get_player_controller(gw, 0)
            return {"host": (p, c, gw, p, None)} if p and c else None
        ws = [w for w in unreal.EditorLevelLibrary.get_pie_worlds(False) if w and w.get_name() == map_name]
        s = [w for w in ws if _F_SL.is_server(w)]
        k = [w for w in ws if not _F_SL.is_server(w)]
        if not s or not k:
            return None
        s, k = s[0], k[0]
        hp, hc, cs = _F_GS.get_player_pawn(s, 0), _F_GS.get_player_controller(s, 0), _F_GS.get_player_pawn(s, 1)
        cp, cc = _F_GS.get_player_pawn(k, 0), _F_GS.get_player_controller(k, 0)
        if None in (hp, hc, cs, cp, cc):
            return None
        oth = [a for a in _F_GS.get_all_actors_of_class(k, unreal.CatBase) if a != cp]
        if not oth:
            return None
        return {"host": (hp, hc, s, hp, oth[0]), "client": (cp, cc, k, cs, cs)}      # pawn, controller, world, server's copy, other machine's copy

    def sub_for(world):
        live = []
        for o in unreal.ObjectIterator(unreal.EnhancedInputLocalPlayerSubsystem):
            try:
                if not o.get_name().startswith("Default__") and o.get_world() == world:
                    live.append(o)
            except Exception:              # noqa: BLE001
                pass
        return live[-1] if live else None

    def pose(p):
        l, r, v = p.get_actor_location(), p.get_actor_rotation(), p.get_velocity()
        row = [round(l.x, 3), round(l.y, 3), round(l.z, 3), round(r.yaw, 3), round(v.x, 2), round(v.y, 2), round(v.z, 2)]
        for b in _F_BONES:
            q = p.mesh.get_socket_location(b)
            row += [round(q.x, 3), round(q.y, 3), round(q.z, 3)]
        return row

    def shoot(world, pawn, tr, cur):
        k = cur["frames"]
        cur["frames"] += 1
        if k % film.get("every", 2):
            return
        cams = _F_GS.get_all_actors_of_class_with_tag(world, unreal.SceneCapture2D, "CatFeelCam")
        if cams:
            a = cams[0]
        else:                          # another map: a camera that lives in the play session only
            _F_SL.execute_console_command(world, "summon /Script/Engine.SceneCapture2D", _F_GS.get_player_controller(world, 0))
            mine = _F_GS.get_all_actors_of_class(world, unreal.SceneCapture2D)
            if not mine:
                raise RuntimeError("no film camera")
            a = mine[-1]
            a.set_actor_enable_collision(False)
            a.tags = ["CatFeelCam"]
            a.root_component.set_mobility(unreal.ComponentMobility.MOVABLE)
            a.capture_component2d.set_editor_property("capture_every_frame", False)
        c = a.capture_component2d
        pcm = _F_GS.get_player_camera_manager(world, 0)
        if st["rt"] is None:
            w, h = film.get("size", (960, 540))
            st["rt"] = unreal.RenderingLibrary.create_render_target2d(world, w, h, unreal.TextureRenderTargetFormat.RTF_RGBA8)
            c.set_editor_property("texture_target", st["rt"])
            c.set_editor_property("capture_source", unreal.SceneCaptureSource.SCS_FINAL_COLOR_LDR)
            c.set_editor_property("always_persist_rendering_state", True)
        view = film.get("view", "game")
        if view == "game":
            loc, rot, fov = pcm.get_camera_location(), pcm.get_camera_rotation(), pcm.get_fov_angle()
        else:
            l = pawn.get_actor_location()
            f = 0.3
            s = cur.setdefault("cam", [l.x, l.y])
            s[0] += (l.x - s[0]) * f; s[1] += (l.y - s[1]) * f        # a calm follow, so turning is seen against the grid
            loc = unreal.Vector(s[0] + view[0], s[1] + view[1], view[2])
            rot = unreal.MathLibrary.find_look_at_rotation(loc, unreal.Vector(s[0], s[1], 15.0))
            fov = film.get("fov", 40.0)
        c.set_editor_property("fov_angle", fov)
        a.set_actor_location_and_rotation(loc, rot, False, True)
        c.capture_scene()
        d = os.path.join(_F_OUT, "film_" + name, tr["name"])
        os.makedirs(d, exist_ok=True)
        unreal.RenderingLibrary.export_render_target(world, st["rt"], d, "%04d.png" % (k // film.get("every", 2)))

    def tick(_dt):
        try:
            if st["done"]:
                return
            c = st["cast"] or cast()
            if c is None:
                st["wait"] += 1
                if st["wait"] > 3000:
                    raise RuntimeError("no session")
                return
            st["cast"] = c
            st["ticks"] += 1
            hw = c["host"][2]
            if not st["setup"]:
                st["setup"] = True
                for w in {id(v[2]): v[2] for v in c.values()}.values():
                    for k, v in (cvars or {}).items():
                        _F_SL.execute_console_command(w, "%s %s" % (k, v))
                    for v in c.values():
                        for p in (v[0], v[3], v[4]):
                            for k, x in (props or {}).items():
                                if p:
                                    p.set_editor_property(k, x)
                for k, v in c.items():
                    st["subs"][k] = sub_for(v[2])
                if speed != 1:
                    _F_GS.set_global_time_dilation(hw, float(speed))
                assert all(st["subs"].values()), "no input subsystem"
                return
            now = _F_GS.get_time_seconds(hw)
            if st["i"] >= len(trials):
                st["done"] = True
                open(flag, "w").write(name)
                return
            tr = trials[st["i"]]
            pawn, pc, world, auth, far = c[tr["who"]]
            sub = st["subs"][tr["who"]]
            if st["t0"] is None:
                if now < (1.5 if players == 1 else 4.0):
                    return
                for p in {id(q): q for q in (pawn, auth)}.values():
                    p.character_movement.stop_movement_immediately()
                    p.set_actor_location_and_rotation(unreal.Vector(*tr["start"]), unreal.Rotator(roll=0, pitch=0, yaw=tr["yaw"]), False, True)
                pc.set_control_rotation(unreal.Rotator(roll=0, pitch=-14, yaw=tr["yaw"]))
                for k, x in tr["props"].items():
                    for p in {id(q): q for q in (pawn, auth, far) if q}.values():
                        (p if hasattr(p, k) else p.character_movement).set_editor_property(k, x)
                st["t0"] = now + 0.5                       # stand still first
                st["cur"] = {"spec": tr, "rows": [], "far": [], "frames": 0}
                return
            t = now - st["t0"]
            cur = st["cur"]
            if t < 0:
                return
            mv = None
            for until, m in tr["keys"]:
                if t < until:
                    mv = m
                    break
            for a, b, rate in tr["cam"]:
                if a <= t < b:
                    r = pc.get_control_rotation()
                    pc.set_control_rotation(unreal.Rotator(roll=0, pitch=r.pitch, yaw=r.yaw + rate / fps))
            def put(k, v):
                sub.inject_input_vector_for_action(ia[k], v, [], [])
            if mv and (mv[0] or mv[1]):
                n = max(1.0, (mv[0] ** 2 + mv[1] ** 2) ** 0.5)
                put("Move", unreal.Vector(mv[0] / n, mv[1] / n, 0))
            one = unreal.Vector(1, 0, 0)
            if any(a <= t < b for a, b in tr["sprint"]):
                put("Sprint", one)
            if any(a <= t < a + h for a, h in tr["jump"]):
                put("Jump", one)
            if any(a <= t < b for a, b in tr["grab"]):
                put("Grab", one)
            if any(a <= t < a + 0.05 for a in tr["swat"]):
                put("Swat", one)
            wish = None
            if mv and (mv[0] or mv[1]):
                wish = pc.get_control_rotation().yaw + unreal.MathLibrary.atan2(mv[0], mv[1]) * 57.29578
            cur["rows"].append([round(t, 4), None if wish is None else round(wish, 2)] + pose(pawn)
                               + [_f_val(pawn, v) for v in _F_VARS + _F_EXTRA] + [round(pc.get_control_rotation().yaw, 2)])
            if far:
                cur["far"].append(pose(far) + [_f_val(far, v) for v in _F_VARS + _F_EXTRA])
            if film:
                shoot(world, pawn, tr, cur)
            if t >= tr["end"]:
                st["out"].append(cur)
                st["i"] += 1
                st["t0"] = None
        except Exception as ex:            # noqa: BLE001
            import traceback
            st["err"], st["done"] = traceback.format_exc(), True
            open(flag, "w").write("ERROR")

    st["handle"] = unreal.register_slate_post_tick_callback(tick)
    st["cvars"], st["fps"] = cvars, fps
    __main__._feel = st
    r = unreal.ToolsetRegistry.execute_tool("EditorToolset.EditorAppToolset", "StartPIE",
        json.dumps({"options": {"bSimulate": False, "playMode": "PlayMode_InViewPort", "warmupSeconds": 0}}))
    print("STARTED", name, len(trials), "trials,", round(sum(t["end"] + 0.6 for t in trials)), "s", r.error or "")


def feel_status():
    st = __main__._feel
    return "%s: %d done, ticks %d, done %s, err %s" % (st["name"], len(st["out"]), st["ticks"], st["done"], st["err"])


def feel_finish():
    st = __main__._feel
    if st["handle"] is not None:
        unreal.unregister_slate_post_tick_callback(st["handle"])
        st["handle"] = None
    eng = _f_engine()
    eng.set_editor_property("bUseFixedFrameRate", st["was"][0])
    eng.set_editor_property("FixedFrameRate", st["was"][1])
    unreal.load_object(None, "/Script/UnrealEd.Default__EditorPerformanceSettings").set_editor_property("bThrottleCPUWhenNotForeground", st["was"][2])
    unreal.load_object(None, "/Script/UnrealEd.Default__LevelEditorPlaySettings").set_editor_property("PlayNumberOfClients", st["was"][3])
    if _F_LES.is_in_play_in_editor():
        unreal.ToolsetRegistry.execute_tool("EditorToolset.EditorAppToolset", "StopPIE", "{}")
    path = os.path.join(_F_OUT, st["name"] + ".json")
    cols = ["t", "wish", "x", "y", "z", "yaw", "vx", "vy", "vz"] + [b + a for b in _F_BONES for a in ("_x", "_y", "_z")] + list(_F_VARS + _F_EXTRA) + ["cam"]
    json.dump({"name": st["name"], "cvars": st["cvars"], "fps": st["fps"], "cols": cols, "far_cols": cols[2:-1], "error": st["err"], "trials": st["out"]}, open(path, "w"))
    print("WROTE", path, feel_status())


# ---------------------------------------------------------------- the standard set
def _circle(name, side, secs, rate, **k):            # a held forward key with the camera swept: a steady curve, as with a mouse
    return ft(name, [(1.0 + secs, (0, 1))], cam=[(1.0, 1.0 + secs, side * rate)], **k)


def feel_set(reps=1):
    s = [(0.0, 99.0)]
    T = []
    for r in range(reps):
        dt = r * 0.071                                # another point of the stride each time
        T += [ft("straight_%d" % r, [(2.5 + dt, (0, 1))]),
              ft("corner_L_%d" % r, [(1.2 + dt, (0, 1)), (2.6 + dt, (-1, 0))]),
              ft("corner_R_%d" % r, [(1.2 + dt, (0, 1)), (2.6 + dt, (1, 0))]),
              ft("corner45_R_%d" % r, [(1.2 + dt, (0, 1)), (2.4 + dt, (1, 1))]),
              ft("s_straight_%d" % r, [(2.8 + dt, (0, 1))], sprint=s, start=(0, -1300)),
              ft("s_corner_L_%d" % r, [(1.6 + dt, (0, 1)), (3.2 + dt, (-1, 0))], sprint=s, start=(0, -1300)),
              ft("s_corner_R_%d" % r, [(1.6 + dt, (0, 1)), (3.2 + dt, (1, 0))], sprint=s, start=(0, -1300))]
    T += [_circle("circle_L", -1, 3.0, 120), _circle("circle_R", 1, 3.0, 120),
          _circle("s_circle_R", 1, 3.0, 90, sprint=s, start=(-400, -1300)),
          ft("eight", [(6.6, (0, 1))], cam=[(0.8, 3.6, 130), (3.6, 6.4, -130)]),
          ft("weave", [(0.8, (0, 1)), (1.15, (1, 1)), (1.5, (-1, 1)), (1.85, (1, 1)), (2.2, (-1, 1)), (2.8, (0, 1))]),
          ft("start_45", [(1.0, (1, 1))]), ft("start_90", [(1.2, (1, 0))]), ft("start_180", [(1.6, (0, -1))]),
          ft("tap_side", [(0.10, (1, 0))]), ft("tap_fwd", [(0.10, (0, 1))]),
          ft("nudge", [(0.8, (0, 1)), (0.9, (1, 0)), (1.4, (0, 1))]),
          ft("reverse_key", [(1.2, (0, 1)), (2.8, (0, -1))]),
          ft("s_reverse_key", [(1.6, (0, 1)), (3.4, (0, -1))], sprint=s, start=(0, -1300)),
          ft("reverse_cam", [(2.8, (0, 1))], cam=[(1.2, 1.35, 1200)]),
          ft("release_midturn", [(1.2, (0, 1)), (1.4, (1, 0))], tail=1.0),
          ft("stop", [(1.4, (0, 1))], tail=0.9), ft("s_stop", [(1.8, (0, 1))], sprint=s, start=(0, -1300), tail=1.0),
          ft("jump_midturn", [(1.2, (0, 1)), (2.6, (1, 0))], jump=[(1.35, 0.05)])]
    return T


def feel_checks():
    """The regression list: the square bends, a beam, jump and landing, a mantle, grab-carry-release, a swat, weaving posts."""
    s = [(0.0, 99.0)]
    return [ft("bends", [(1.75, (1, 0)), (3.6, (0, 1)), (5.6, (1, 0))], start=(-250, 545), yaw=0.0, cam=[], tail=0.6),
            ft("beam_thin", [(2.6, (0, 1))], start=(925, 652.5), yaw=0.0, z=70.0),
            ft("posts", [(0.35, (0, 1)), (0.75, (1, 1)), (1.35, (-1, 1)), (1.95, (1, 1)), (2.55, (-1, 1)), (3.1, (1, 1))], start=(-1560, 465), yaw=0.0),
            ft("jump_run", [(2.4, (0, 1))], jump=[(1.0, 0.25)]), ft("jump_stand", [(0.05, None)], jump=[(0.3, 0.25)], tail=1.6),
            ft("s_jump", [(2.6, (0, 1))], sprint=s, jump=[(1.3, 0.25)], start=(0, -1300)),
            ft("mantle", [(3.0, (0, 1))], jump=[(1.0, 0.25)], start=(1625, 620), yaw=90.0),
            ft("carry", [(0.3, None), (2.0, (0, -1)), (2.8, (1, -1)), (3.4, None)], grab=[(0.1, 3.2)], start=(-1240, 955), yaw=90.0),
            ft("swat", [(0.6, None), (1.6, (0, 1))], swat=[0.2, 1.0], start=(-1500, 965), yaw=90.0)]


def feel_small():
    """Small adjustments: single and repeated taps at several angles, a creep, and reversals on a beam and beside an edge."""
    a = lambda d: (math.sin(math.radians(d)), math.cos(math.radians(d)))
    T = [ft("tap%d" % d, [(0.1, a(d))], tail=0.9) for d in (0, 20, 45, 90, 180)]
    T += [ft("taps45", [(0.1, a(45)), (0.35, None), (0.45, a(45)), (0.7, None), (0.8, a(45))], tail=0.8),
          ft("creep", [(2.5, (0, .35))]), ft("walk90cm", [(2.5, (0, .375))]),
          ft("beam_reverse", [(1.2, (0, 1)), (2.2, (0, -1))], start=(925, 652.5), yaw=0.0, z=70.0),
          ft("rev_L", [(1.2, (0, 1)), (2.4, (-.1, -1))]), ft("rev_R", [(1.2, (0, 1)), (2.4, (.1, -1))]),
          ft("rev_twice", [(1.2, (0, 1)), (1.8, (0, -1)), (2.4, (0, 1))])]
    return T


def feel_pound():
    """The same cat in the real building (map_name="Pound_Facility", opening off). Places are world coordinates."""
    s = [(0.0, 99.0)]
    return [ft("hall", [(0.9, (0, 1)), (1.6, (1, 0)), (2.3, (0, -1)), (3.0, (-1, 0))], start=(1420, 2955), yaw=180.0),
            ft("corridor", [(2.2, (0, 1)), (3.6, (0, -1))], start=(1150, 3300), yaw=0.0),
            ft("corridor_sprint", [(2.6, (0, 1)), (4.0, (0, -1))], sprint=s, start=(1150, 3300), yaw=0.0),
            ft("stairs_up", [(2.45, (0, 1)), (3.5, (1, 0)), (6.0, (0, -1))], start=(2760, 2805), yaw=0.0),
            ft("stairs_down", [(2.4, (0, 1))], start=(3190, 2805), z=270.0, yaw=180.0),
            ft("ramp_down", [(2.2, (0, 1)), (3.6, (0, -1))], start=(8480, 450), z=30.0, yaw=180.0),
            ft("ramp_across", [(0.8, (0, 1)), (1.4, (1, 0)), (2.0, (-1, 0))], start=(8200, 450), z=-90.0, yaw=180.0)]
