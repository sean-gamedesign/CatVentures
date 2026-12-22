# pound_lockdown_check.py: a scripted play check of the Lockdown.  (2026-12-17; the catch, 2026-12-21)
#
# One focused check, sized to this change (Docs/scripted-testing.md: no framework). It plays Pound_Facility with one
# cat, or with a listen server and a client, drives the cats through the encounter with real input, and writes down
# what the scale, the gate and the carried boxes did - on the server, and in a 2-player run on the client too, so the
# two can be compared: the load on the scale, the gate's height, the deck, the boxes' places, a cat passing under.
# Since the catch (2026-12-21) every step that matters has a pass or a fail; the early exits it used to test are gone.
# The catch's timing and the late joins are pound_lockstates_check.py's. views=True adds stills from the play camera.
#
#   import unreal; exec(open(r"C:\Projects\CatVentures\Tools\Pound\unreal\pound_lockdown_check.py").read())
#   check(players=1)            # starts a play session and returns at once; players=2 = listen server + client
#   ... wait for Saved/Pound/Scripted/_lockdown_done.flag, then in a LATER call:
#   check_finish()              # stops the session, writes Saved/Pound/Scripted/<stamp>_lockdown_<n>p.json, prints the summary
#
# It reuses the helpers of pound_scripted.py (throttle, number of players, who is who in a 2-player session).
# Coordinates below are section 1's BLOCK coordinates; W() turns them into the facility's.

import datetime
import json
import math
import os

import __main__
import unreal

exec(open(os.path.join(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()), "Tools", "Pound", "unreal", "pound_scripted.py")).read())

_LD_MAP = "Pound_Facility"
_LD_IA = {k: unreal.load_object(None, "/Game/Input/IA_%s.IA_%s" % (k, k)) for k in ("Move", "Grab")}
assert all(_LD_IA.values()), _LD_IA
_OX, _OY = 450.0, 2025.0
_CAP = 24.2                                       # the capsule's centre above the surface it stands on
_FLAG = os.path.join(_OUT, "_lockdown_done.flag")
_SHOTS = os.path.join(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()), "Saved", "Pound", "Lockdown")


def W(x, y, z=0.0):
    return (x + _OX, y + _OY, z)


# ---- the places (block coordinates)
DECK = (827.0, 935.0, 12.0)                       # the scale's deck, top at 12
DOOR_X, GATE_Y = 562.5, 1140.0                    # the hall's south door; the gate is on the wall's corridor face
BOX_1 = "East_box"                                # a big box (0.40 cats) on the floor north of the scale, a small one on top of it
BOX_2 = "South_rack_0_box"                        # another big box, on the bottom shelf of the rack south of the scale
DECK_IN = (55.0, 69.0)                            # "over the deck": within this of its centre in x and y (the deck is 126 x 154 as it lies)


def _steps(players, views=False):
    """Each step: name, seconds, {who: action}, what to expect, and optionally until=<prop label>: the step ends
    early once that prop is over the deck. An action: place=(x, y, z, yaw) once at the start of the step, then every
    tick walk=<yaw> and / or grab=True. who is "host" or "client"."""
    a = "host"
    b = "client" if players == 2 else "host"      # the cat that carries the first box and goes under the gate
    s = []

    def step(name, dur, note="", until=None, shot=None, want=None, **acts):
        s.append({"name": name, "dur": dur, "acts": acts, "note": note, "until": until, "shot": shot, "want": want})

    def park(who, x, y, yaw=180.0):
        return {} if who is None else {who: {"place": (x, y, _CAP, yaw)}}

    other = a if players == 2 else None           # in a solo run there is no second cat to park

    def view(name, x, y, z, yaw, pitch=-8.0, dur=2.2):
        """Solo only: a still from the PLAY camera with the cat stood at a place, and then a hold - a still is drawn a
        frame or two after it is asked for, and the next step must not have moved the cat by then. These are the
        views the indicators' height was judged from (2026-12-17): the scale, the approach from the hall, the corridor
        looking back, and the locked aisle door."""
        if players == 1:
            step("view_" + name, dur, "", shot="view_" + name, **{a: {"place": (x, y, z + _CAP, yaw), "pitch": pitch}})
            step("hold_" + name, 0.6, "")

    IN, OUT = "in", "out"                         # which side of the gate a cat must end on
    low = {"caught": False, "room": "Lockdown"}
    up = {"caught": True, "room": "Cleared", "gate": 135.0, "lamps": "G"}
    step("settle", 2.0, "nobody near anything: every loose prop must still be where it was placed", want=dict(low, load=0.0, gate=0.0, lamps="R", still=True))
    if views:
        view("approach_shut", 520.0, 960.0, 0.0, 62.0)
        view("aisle_locked", 1237.5, 900.0, 0.0, 90.0)
    # 1. a cat's weight: the gate rises, but not far enough
    step("cat_on_scale", 2.5, "one cat is not enough", shot="cat_on_scale", want=dict(low, load=1.0, gate=31.1, lamps="A"), **{a: {"place": (DECK[0], DECK[1], DECK[2] + _CAP, 142.0)}})
    if players == 2:
        step("friend_goes_under", 2.5, "the friend must NOT get through on one cat's weight", want=dict(low, load=1.0, gate=31.1, lamps="A", side={b: IN}), **{b: {"place": (DOOR_X, 1060.0, _CAP, 90.0), "walk": 90.0}})
        step("friend_comes_back_in", 0.6, "", **{b: {"place": (700.0, 930.0, _CAP, 0.0)}})
    step("step_off", 2.0, "gate shut", want=dict(low, load=0.0, gate=0.0, lamps="R"), **{a: {"place": (980.0, 930.0, _CAP, 180.0)}})
    step("shut_gate_holds", 2.0, "the cat must NOT get through", want=dict(low, load=0.0, gate=0.0, lamps="R", side={a: IN}), **{a: {"place": (DOOR_X, 1060.0, _CAP, 90.0), "walk": 90.0}})
    # 2. a box: b takes hold of the one on the floor north of the scale and backs south with it onto the deck
    acts = {b: {"place": (826.0, 790.0, _CAP, -90.0)}}
    acts.update(park(other, 1000.0, 930.0))
    step("to_box_1", 0.6, "", **acts)
    step("grab_box_1", 0.7, "", **{b: {"grab": True}})
    step("carry_box_1", 6.0, "the box is dragged south onto the deck", until=BOX_1, **{b: {"grab": True, "walk": 90.0}})
    step("leave_box_1", 2.5, "let go and off at once: the box (and what fell off it) alone lifts the gate a little", shot="one_box", want=dict(low, load=(0.4, 0.66), lamps="A"), **{b: {"place": (1000.0, 900.0, _CAP, 165.0)}})
    step("no_way_out_on_the_box", 2.0, "the old early exit is gone", want=dict(low, lamps="A", side={b: IN}), **{b: {"place": (DOOR_X, 1060.0, _CAP, 90.0), "walk": 90.0}})
    # 3. a cat beside the box: enough. It is caught after a second and the room clears; the gate goes on up by itself
    step("cat_and_box", 0.8, "enough weight, not yet for a second", want=dict(low, load=(1.4, 1.66), gate=40.0, lamps="A"), **{a: {"place": (DECK[0] + 20.0, DECK[1] + 35.0, DECK[2] + _CAP, 142.0)}})
    step("caught", 3.2, "caught, the room clears, the gate opens fully", shot="caught", want=up)
    step("off_again", 2.0, "nobody on the scale: it stays", want=up, **{a: {"place": (980.0, 930.0, _CAP, 180.0)}})
    step("walk_out", 2.5, "the cat walks out under the open gate", want=dict(up, side={b: OUT}), **{b: {"place": (DOOR_X, 1060.0, _CAP, 90.0), "walk": 90.0}})
    # 4. the second box comes off the rack's bottom shelf, over the scale: a caught gate takes no notice
    step("to_box_2", 0.6, "", **{a: {"place": (840.0, 990.0, DECK[2] + _CAP, 90.0)}})
    step("grab_box_2", 0.7, "", **{a: {"grab": True}})
    step("carry_box_2", 4.0, "the box is pulled off the shelf onto the deck", until=BOX_2, **{a: {"grab": True, "walk": -90.0}})
    step("leave_box_2", 2.0, "", want=up, **{a: {"place": (1000.0, 960.0, _CAP, 160.0)}})
    if views:
        view("scale", DECK[0], DECK[1] - 30.0, DECK[2], 142.0)
        view("approach_open", 520.0, 960.0, 0.0, 62.0)          # coming down the hall's west side
        view("approach_from_scale", 720.0, 1000.0, 0.0, 150.0)  # walking from the scale to the gate, along the conduit
        view("corridor", 700.0, 1290.0, 0.0, -125.0, pitch=-4.0)
        view("corridor_along", 860.0, 1250.0, 0.0, 180.0)        # coming back along the corridor from the east
    return s


def check(players=1, fps=None, views=False):
    old = getattr(__main__, "_pound_lockdown", None)
    assert not (old and old.get("handle") is not None), "a check is still going: check_finish()"
    assert _UES.get_editor_world().get_name() == _LD_MAP, "open %s first" % _LD_MAP
    assert not _LES.is_in_play_in_editor(), "a play session is already running"
    assert players in (1, 2)
    if players == 2:
        assert _net_mode_saved() == "PIE_ListenServer", "set Play > Net Mode to 'Play As Listen Server' first (it reads %s)" % _net_mode_saved()
    st = {"players": players, "steps": _steps(players, views), "i": -1, "t_step": None, "out": [], "done": False, "err": None, "handle": None,
          "subs": {}, "cast": None, "waited": 0, "ticks": 0, "first": None, "last": None, "fps": fps, "fps_set": False,
          "throttle_was": _throttle(False), "players_was": _pie_players(players), "finished": False, "track": [], "spawn": None}

    def find_sub(gw):
        live = []
        for o in unreal.ObjectIterator(unreal.EnhancedInputLocalPlayerSubsystem):
            if o is None or o.get_name().startswith("Default__"):
                continue
            try:
                if o.get_world() == gw:
                    live.append(o)
            except Exception:                       # noqa: BLE001 - a dying object
                continue
        return live[-1] if live else None

    def body_at(prop):
        o = _SL.get_component_bounds(prop.get_editor_property("body"))[0]     # (origin, box extent, sphere radius)
        return (round(o.x - _OX, 1), round(o.y - _OY, 1), round(o.z, 1))

    def look(world):
        """What one machine sees: the scale, the gate, the two boxes, and how many loose props have left their place."""
        out = {}
        for sc in _GS.get_all_actors_of_class(world, unreal.CatScalePlate):
            out["load"] = round(sc.get_editor_property("load"), 3)
            out["deck_z"] = round(sc.get_editor_property("deck").get_editor_property("relative_location").z, 2)
        for g in _GS.get_all_actors_of_class(world, unreal.CatSashGate):
            key = "gate" if g.get_editor_property("plate") else "locked_gate"
            out[key] = round(g.get_editor_property("height"), 2)
            out[key + "_leaf_z"] = round(g.get_editor_property("leaf").get_editor_property("relative_location").z, 2)
            if key == "gate":
                out["caught"] = g.get_editor_property("latch_time") >= 0.0
                out["lift_for_load"] = round(g.lift_for_load(out.get("load", 0.0)), 2)
            rod = g.get_editor_property("rod")
            if key == "gate" and rod.get_editor_property("static_mesh"):      # the ram's rod rides on the leaf
                out["rod_z"] = round(rod.get_world_location().z, 2)
        for ar in _GS.get_all_actors_of_class(world, unreal.CatLockdownArea):
            if str(ar.get_editor_property("area_name")) == "CatHolding":
                out["room"] = ar.get_lockdown_state().name.capitalize()
        # the three-lamp indicators: R shut, A lifting or not enough weight, G caught
        for ind in _GS.get_all_actors_of_class(world, unreal.CatGateIndicator):
            name = ind.get_actor_label().replace("Lockdown_Lamps_", "").replace("_LOCKED", "")
            out["lamps_" + name] = {"SHUT": "R", "PARTIAL": "A", "CAUGHT": "G"}.get(ind.get_editor_property("state").name.upper(), "?")
        props = _GS.get_all_actors_of_class(world, unreal.CatLooseProp)
        moved = 0
        for p in props:
            lab = p.get_actor_label()
            at = body_at(p)
            if lab in (BOX_1, BOX_2):
                out[lab] = at
            sp = st["spawn"].get((world.get_path_name(), lab)) if st["spawn"] else None
            if sp and max(abs(at[k] - sp[k]) for k in range(3)) > 1.0:
                moved += 1
        out["props"], out["props_moved"] = len(props), moved
        return out

    def judge(want, sees, where):
        f = []
        for k, v in sees.items():
            for key in ("caught", "room"):
                if key in want and v.get(key) != want[key]:
                    f.append("%s: %s is %s" % (k, key, v.get(key)))
            if "load" in want:
                lo, hi = want["load"] if isinstance(want["load"], tuple) else (want["load"], want["load"])
                if not lo - 0.02 <= v.get("load", -1) <= hi + 0.02:
                    f.append("%s: load %s" % (k, v.get("load")))
            goal = want.get("gate", v.get("lift_for_load"))      # not caught: exactly what the load lifts
            if abs(v.get("gate_leaf_z", -99) - goal) > 2.0:
                f.append("%s: gate %s, expected %.1f" % (k, v.get("gate_leaf_z"), goal))
            if "lamps" in want and (v.get("lamps_hall"), v.get("lamps_corridor"), v.get("lamps_aisle")) != (want["lamps"], want["lamps"], "R"):
                f.append("%s: lamps %s %s %s" % (k, v.get("lamps_hall"), v.get("lamps_corridor"), v.get("lamps_aisle")))
            if want.get("still") and v.get("props_moved"):
                f.append("%s: %d props moved" % (k, v["props_moved"]))
        for who, side in want.get("side", {}).items():
            if (where[who][1] > GATE_Y) != (side == "out"):
                f.append("%s ended %s, y %.0f" % (who, "outside" if where[who][1] > GATE_Y else "inside", where[who][1]))
        return f

    def tick(_dt):
        try:
            if st["done"] or st.get("busy"):
                return
            gw = _UES.get_game_world()
            if gw is None or gw.get_name() != _LD_MAP:
                return
            if st["players"] == 1:
                pawn, pc = _GS.get_player_pawn(gw, 0), _GS.get_player_controller(gw, 0)
                if pawn is None or pc is None:
                    return
                cast = {"host": {"own": pawn, "pc": pc, "world": gw, "auth": pawn, "far": None}}
            else:
                if st["cast"] is None:
                    st["cast"] = _cast(_LD_MAP)
                    if st["cast"] is None:
                        st["waited"] += 1
                        if st["waited"] > 3000:
                            st["err"], st["done"] = "the 2-player session never came up", True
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
            if not st["subs"]:
                for k, c in cast.items():
                    st["subs"][k] = find_sub(c["world"])
                if any(v is None for v in st["subs"].values()):
                    st["err"], st["done"] = "no input subsystem for %s" % [k for k, v in st["subs"].items() if v is None], True
                    return
            worlds = {"server": cast["host"]["world"]}
            if st["players"] == 2:
                worlds["client"] = cast["client"]["world"]
            if now < (1.5 if st["players"] == 1 else 3.5):
                return
            if st["spawn"] is None:                # where every loose prop stands before anyone has touched anything
                st["spawn"] = {}
                for w in worlds.values():
                    for p in _GS.get_all_actors_of_class(w, unreal.CatLooseProp):
                        st["spawn"][(w.get_path_name(), p.get_actor_label())] = body_at(p)

            def cats():
                d = {}
                for k, c in cast.items():
                    l = c["own"].get_actor_location()
                    d[k] = (round(l.x - _OX, 1), round(l.y - _OY, 1), round(l.z, 1))
                    if c["auth"] != c["own"]:
                        l = c["auth"].get_actor_location()
                        d[k + "_on_server"] = (round(l.x - _OX, 1), round(l.y - _OY, 1), round(l.z, 1))
                return d

            # ---- end of a step: write down what every machine sees, go on
            step = st["steps"][st["i"]] if st["i"] >= 0 else None
            if step is not None:
                over = now - st["t_step"] >= step["dur"]
                if step["until"] and not over and now - st["t_step"] > 0.5:
                    for p in _GS.get_all_actors_of_class(worlds["server"], unreal.CatLooseProp):
                        if p.get_actor_label() == step["until"]:
                            at = body_at(p)
                            over = abs(at[0] - DECK[0]) <= DECK_IN[0] and abs(at[1] - DECK[1]) <= DECK_IN[1]
                if over:
                    if step.get("shot") and st["players"] == 1:
                        # Taking a still ticks the engine a few times from inside this call, which would run this
                        # very function again half-way through a step: "busy" turns those nested calls away.
                        os.makedirs(_SHOTS, exist_ok=True)
                        st["busy"] = True
                        try:
                            unreal.AutomationLibrary.take_high_res_screenshot(1600, 900, os.path.join(_SHOTS, "play_%s.png" % step["shot"]))
                        finally:
                            st["busy"] = False
                        now = _GS.get_time_seconds(gw)
                    sees, where = {k: look(w) for k, w in worlds.items()}, cats()
                    st["out"].append({"step": step["name"], "expect": step["note"], "t": round(now, 2), "took": round(now - st["t_step"], 2),
                                      "cats": where, "sees": sees, "checked": step["want"] is not None, "fails": judge(step["want"], sees, where) if step["want"] else []})
                    st["t_step"] = None
            if st["t_step"] is None:
                st["i"] += 1
                if st["i"] >= len(st["steps"]):
                    st["done"] = True
                    os.makedirs(_OUT, exist_ok=True)
                    with open(_FLAG, "w") as fh:
                        fh.write("lockdown")
                    return
                st["t_step"] = now
                step = st["steps"][st["i"]]
                for who, act in step["acts"].items():
                    if "place" in act:
                        x, y, z, yaw = act["place"]
                        c = cast[who]
                        for p in ([c["own"]] if c["auth"] == c["own"] else [c["own"], c["auth"]]):
                            p.get_editor_property("character_movement").stop_movement_immediately()
                            p.set_actor_location_and_rotation(_V(*W(x, y, z)), unreal.Rotator(roll=0.0, pitch=0.0, yaw=yaw), False, True)
                        c["pc"].set_control_rotation(unreal.Rotator(roll=0.0, pitch=act.get("pitch", -12.0), yaw=yaw))
                    if "walk" in act:
                        cast[who]["pc"].set_control_rotation(unreal.Rotator(roll=0.0, pitch=-12.0, yaw=act["walk"]))
            # ---- during a step (its first tick included, so a held input never drops between two steps)
            el = now - st["t_step"]
            for who, act in step["acts"].items():
                sub = st["subs"][who]
                if "walk" in act and el >= 0.25:
                    sub.inject_input_vector_for_action(_LD_IA["Move"], _V(0.0, 1.0, 0.0), [], [])
                if act.get("grab"):
                    sub.inject_input_vector_for_action(_LD_IA["Grab"], _V(1.0, 0.0, 0.0), [], [])
            # a thin track of the gate and of the cat that is walking, for the passes under it (10 a second)
            if int(now * 10) != int((now - _dt) * 10):
                row = {"t": round(now, 2), "step": step["name"], "cats": cats()}
                for k, w in worlds.items():
                    for g in _GS.get_all_actors_of_class(w, unreal.CatSashGate):
                        if g.get_editor_property("plate"):
                            row["gate_" + k] = round(g.get_editor_property("leaf").get_editor_property("relative_location").z, 1)
                    for sc in _GS.get_all_actors_of_class(w, unreal.CatScalePlate):
                        row["load_" + k] = round(sc.get_editor_property("load"), 2)
                st["track"].append(row)
        except Exception as ex:                    # noqa: BLE001 - never raise out of an editor tick
            st["err"], st["done"] = repr(ex), True

    if os.path.exists(_FLAG):
        os.remove(_FLAG)
    st["handle"] = unreal.register_slate_post_tick_callback(tick)
    __main__._pound_lockdown = st
    res = unreal.ToolsetRegistry.execute_tool("EditorToolset.EditorAppToolset", "StartPIE",
        json.dumps({"options": {"bSimulate": False, "playMode": "PlayMode_InViewPort", "warmupSeconds": 0}}))
    print("STARTED the lockdown check: %d player(s), %d steps, about %.0f s of play (error: %s)" % (
        players, len(st["steps"]), sum(x["dur"] for x in st["steps"]) + 4.0, res.error or "none"))


def check_status():
    st = getattr(__main__, "_pound_lockdown", None)
    if not st:
        return "nothing run"
    span = (st["last"] - st["first"]) if st["first"] is not None else 0.0
    return "step %d of %d | done %s | error %s | %.0f ticks/s over %.1f s" % (
        st["i"] + 1, len(st["steps"]), st["done"], st["err"], (st["ticks"] / span) if span > 0 else 0.0, span)


def check_finish(force=False):
    st = getattr(__main__, "_pound_lockdown", None)
    assert st, "nothing run"
    if st["finished"]:
        return
    if not st["done"] and not force:
        print("not done yet: " + check_status())
        return
    if st.get("handle") is not None:
        unreal.unregister_slate_post_tick_callback(st["handle"])
        st["handle"] = None
    gw = _UES.get_game_world()
    if gw is not None and st["fps_set"]:
        _SL.execute_console_command(gw, "t.MaxFPS 0")
    if _LES.is_in_play_in_editor():
        unreal.ToolsetRegistry.execute_tool("EditorToolset.EditorAppToolset", "StopPIE", "{}")
    _throttle(st["throttle_was"])
    _pie_players(st["players_was"])
    span = (st["last"] - st["first"]) if st["first"] is not None else 0.0
    os.makedirs(_OUT, exist_ok=True)
    path = os.path.join(_OUT, "%s_lockdown_%dp.json" % (datetime.datetime.now().strftime("%Y%m%d-%H%M%S"), st["players"]))
    with open(path, "w", encoding="utf-8") as fh:
        json.dump({"players": st["players"], "error": st["err"], "ticks_per_s": round(st["ticks"] / span, 1) if span > 0 else None,
                   "steps": st["out"], "track": st["track"]}, fh)
    st["finished"] = True
    print("WROTE %s | error %s | %.0f ticks/s" % (path, st["err"], (st["ticks"] / span) if span > 0 else 0.0))
    judged = [o for o in st["out"] if o["checked"]]
    print("%d of %d checked steps pass" % (sum(not o["fails"] for o in judged), len(judged)))
    for o in st["out"]:                                # one line a step, one machine after the other
        if o["checked"]:
            print("%-22s %s %s" % (o["step"], "FAIL" if o["fails"] else "PASS", "; ".join(o["fails"])))
        for k, v in o["sees"].items():
            print("%-22s %-6s load %.2f gate %5.1f (leaf %5.1f rod %5.1f) deck %5.2f | lamps hall %s corridor %s aisle %s | %s %s | %s %s | moved %d of %d | cats %s" % (
                o["step"], k, v.get("load", -1), v.get("gate", -1), v.get("gate_leaf_z", -1), v.get("rod_z", -1), v.get("deck_z", -1),
                v.get("lamps_hall", "-"), v.get("lamps_corridor", "-"), v.get("lamps_aisle", "-"),
                BOX_1, v.get(BOX_1), BOX_2, v.get(BOX_2), v.get("props_moved", -1), v.get("props", -1), o["cats"]))
