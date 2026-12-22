# pound_lockstates_check.py: a scripted play check of the lockdown states, first milestone (States M1).  (2026-12-21)
#
# One focused check, sized to the change (Docs/scripted-testing.md: no framework). It plays Pound_Facility with one cat,
# or with a listen server and a client, drives the cats in and out of Cat Holding with real input, and at the end of
# every step writes down what EACH machine shows - each area's state and exposure, its lights, the hatch's height,
# whether it is latched - and checks it against what the step expects. The two-player run also disconnects the client
# and brings it back (a late join), once after the room has cleared and once while it is locked.
#
#   import unreal; exec(open(r"C:\Projects\CatVentures\Tools\Pound\unreal\pound_lockstates_check.py").read())
#   states_check(players=1)            # or 2 (Play > Net Mode must be Play As Listen Server). Starts play, returns at once
#   ... wait for Saved/Pound/Scripted/_lockstates_done.flag, then in a LATER call:
#   states_finish()                    # stops play, writes Saved/Pound/Scripted/<stamp>_lockstates_<n>p.json, prints the summary
#
# World coordinates. Reuses pound_scripted.py's helpers.

import datetime
import json
import os

import __main__
import unreal

exec(open(os.path.join(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()), "Tools", "Pound", "unreal", "pound_scripted.py")).read())

_LS_MAP = "Pound_Facility"
_LS_IA = {k: unreal.load_object(None, "/Game/Input/IA_%s.IA_%s" % (k, k)) for k in ("Move",)}
_LS_FLAG = os.path.join(_OUT, "_lockstates_done.flag")
_CAPZ = 24.2                                      # the capsule's centre above the floor

DECK = (1277.0, 2960.0, 12.0 + _CAPZ)             # on the scale
OFF_SCALE = (1430.0, 2955.0, _CAPZ)               # in the hall, off the scale
APPROACH = (1012.5, 3085.0, _CAPZ)                # in the hall, in front of the hatch
UNDER = (1012.5, 3161.0, _CAPZ)                   # under the leaf, in the doorway
CORRIDOR = (1012.5, 3290.0, _CAPZ)                # in the corridor, in front of the hatch
SOUTH, NORTH = 90.0, -90.0


def _ls_steps(players):
    """Each step: name, seconds, acts {who: {...}}, expect {...}. An act: place=(x, y, z, yaw) at the start, walk=yaw
    every tick, cmd=<console command on the host>, net="disconnect"|"rejoin" (the client). expect: hold=<CatHolding's
    state on every connected machine>, corr=<the corridor's>, latched=bool, gate_min / gate_max=<the hatch on the
    server>, exposure=<CatHolding's on the server at the end>, first=True: the client's first sight after a rejoin."""
    s = []

    def step(name, dur, expect=None, **acts):
        s.append({"name": name, "dur": dur, "acts": acts, "expect": expect or {}})

    L, C = "Lockdown", "Cleared"
    if players == 1:
        step("settle", 2.5, {"hold": L, "corr": L, "latched": False, "exposure": 0.9})
        step("cat_on_scale", 2.5, {"hold": L, "gate_min": 60}, host={"place": DECK + (142.0,)})
        step("in_the_doorway", 3.0, {"hold": L, "gate_min": 40, "gate_max": 60, "note": "the gate rests on the cat: still inside"},
             host={"place": UNDER + (SOUTH,)})
        step("walks_out", 1.5, {}, host={"walk": SOUTH})
        step("out_a_second", 2.0, {"hold": C, "corr": L, "latched": True}, host={"walk": SOUTH})
        step("latched_open", 2.5, {"hold": C, "latched": True, "gate_min": 134, "exposure": 0.45})
        step("back_in", 3.0, {"hold": C, "latched": True, "gate_min": 134}, host={"place": CORRIDOR + (NORTH,), "walk": NORTH})
        step("out_again", 3.5, {"hold": C, "latched": True, "gate_min": 134}, host={"place": APPROACH + (SOUTH,), "walk": SOUTH})
        step("reset_with_cat_out", 3.5, {"hold": L, "latched": False, "gate_max": 1, "note": "not armed: nobody inside since the reset"},
             host={"cmd": "cat.Lockdown.Reset"})
        step("back_in_arms_it", 2.0, {"hold": L}, host={"place": OFF_SCALE + (180.0,)})
        step("debug_clear", 4.0, {"hold": C, "latched": True, "gate_min": 134, "exposure": 0.45}, host={"cmd": "cat.Lockdown.Clear"})
        return s

    # ---- two players: "host" and "client"
    step("settle", 3.5, {"hold": L, "corr": L, "latched": False, "exposure": 0.9})
    step("host_on_scale", 2.5, {"hold": L, "gate_min": 60}, host={"place": DECK + (142.0,)})
    step("client_goes_out", 3.0, {"hold": L, "note": "one out, one in"}, client={"place": APPROACH + (SOUTH,), "walk": SOUTH})
    step("client_waits_out", 2.0, {"hold": L, "note": "one out, one in, for 2 s"})
    step("client_comes_back_in", 3.0, {"hold": L}, client={"place": CORRIDOR + (NORTH,), "walk": NORTH})
    step("client_out_again", 3.0, {"hold": L}, client={"place": APPROACH + (SOUTH,), "walk": SOUTH})
    step("host_in_the_doorway", 3.0, {"hold": L, "gate_min": 40, "gate_max": 60, "note": "client out, host holding the gate up: still locked"},
         host={"place": UNDER + (SOUTH,)})
    step("host_walks_out", 1.5, {}, host={"walk": SOUTH})
    step("both_out", 2.5, {"hold": C, "corr": L, "latched": True}, host={"walk": SOUTH})
    step("latched_open", 2.5, {"hold": C, "latched": True, "gate_min": 134, "exposure": 0.45})
    step("client_backtracks", 3.5, {"hold": C, "latched": True, "gate_min": 134}, client={"place": CORRIDOR + (NORTH,), "walk": NORTH})
    step("reset_client_inside", 3.0, {"hold": L, "latched": False, "note": "armed: the client is inside"}, host={"cmd": "cat.Lockdown.Reset", "place": CORRIDOR + (SOUTH,)})
    step("client_disconnects", 3.0, {"hold": C, "latched": True, "note": "the host is out and the leaver stops counting: clears"}, client={"net": "disconnect"})
    step("client_rejoins_after_clear", 9.0, {"hold": C, "latched": True, "gate_min": 134, "first": True, "note": "a late joiner: shown at once"},
         client={"net": "rejoin"})
    step("reset_everyone_out", 3.5, {"hold": L, "latched": False, "note": "not armed: nobody inside since the reset"}, host={"cmd": "cat.Lockdown.Reset"})
    step("client_disconnects_2", 2.5, {"hold": L}, client={"net": "disconnect"})
    step("client_rejoins_in_lockdown", 9.0, {"hold": L, "first": True, "note": "a late joiner into Lockdown"}, client={"net": "rejoin"})
    step("host_goes_in", 2.0, {"hold": L}, host={"place": OFF_SCALE + (180.0,)})
    step("debug_clear", 4.0, {"hold": C, "latched": True, "gate_min": 134, "exposure": 0.45}, host={"cmd": "cat.Lockdown.Clear"})
    return s


def states_check(players=1):
    old = getattr(__main__, "_pound_lockstates", None)
    assert not (old and old.get("handle") is not None), "a check is still going: states_finish()"
    assert _UES.get_editor_world().get_name() == _LS_MAP, "open %s first" % _LS_MAP
    assert not _LES.is_in_play_in_editor(), "a play session is already running"
    assert players in (1, 2)
    if players == 2:
        assert _net_mode_saved() == "PIE_ListenServer", "set Play > Net Mode to 'Play As Listen Server' first"
    st = {"players": players, "steps": _ls_steps(players), "i": -1, "t_step": None, "out": [], "done": False, "err": None,
          "handle": None, "cast": None, "subs": {}, "waited": 0, "first": None, "last": None, "ticks": 0, "track": [],
          "throttle_was": _throttle(False), "players_was": _pie_players(players), "finished": False, "offline": False,
          "first_sight": [], "want_first": False}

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

    def pie_worlds():
        return [w for w in unreal.EditorLevelLibrary.get_pie_worlds(False) if w is not None]

    def client_world_any(host_world):
        # After a disconnect the client's world is the menu map, which runs standalone, and a standalone world says it
        # is a server: so the client's world is simply the play world that is not the host's.
        cl = [w for w in pie_worlds() if w != host_world]
        return cl[0] if cl else None

    def look(world):
        out = {"areas": {}}
        for a in _GS.get_all_actors_of_class(world, unreal.CatLockdownArea):
            nm = str(a.get_editor_property("area_name"))
            out["areas"][nm] = {"state": a.get_lockdown_state().name.capitalize(), "exposure": round(a.get_shown_exposure(), 3), "describe": a.describe()}
        for g in _GS.get_all_actors_of_class(world, unreal.CatSashGate):
            if g.get_editor_property("plate"):
                out["gate"] = round(g.get_editor_property("height"), 1)
                out["leaf"] = round(g.get_editor_property("leaf").get_editor_property("relative_location").z, 1)
                out["latched"] = g.get_editor_property("latch_time") >= 0.0
        for ind in _GS.get_all_actors_of_class(world, unreal.CatGateIndicator):
            lab = ind.get_actor_label().replace("Lockdown_Lamps_", "").replace("_LOCKED", "")
            out["lamps_" + lab] = {"SHUT": "R", "PARTIAL": "A", "PASSABLE": "G"}.get(ind.get_editor_property("state").name.upper(), "?")
        return out

    def judge(step, sees):
        e, fails = step["expect"], []
        srv = sees.get("server", {})
        for who, v in sees.items():
            hold = v.get("areas", {}).get("CatHolding", {})
            corr = v.get("areas", {}).get("CatCorridor", {})
            if "hold" in e and hold.get("state") != e["hold"]:
                fails.append("%s: CatHolding %s, expected %s" % (who, hold.get("state"), e["hold"]))
            if "corr" in e and corr.get("state") != e["corr"]:
                fails.append("%s: CatCorridor %s, expected %s" % (who, corr.get("state"), e["corr"]))
            if "latched" in e and v.get("latched") != e["latched"]:
                fails.append("%s: latched %s, expected %s" % (who, v.get("latched"), e["latched"]))
        if "gate_min" in e and srv.get("gate", -1) < e["gate_min"]:
            fails.append("server: gate %s < %s" % (srv.get("gate"), e["gate_min"]))
        if "gate_max" in e and srv.get("gate", 999) > e["gate_max"]:
            fails.append("server: gate %s > %s" % (srv.get("gate"), e["gate_max"]))
        if "exposure" in e:
            for who, v in sees.items():
                ex = v.get("areas", {}).get("CatHolding", {}).get("exposure")
                if ex is None or abs(ex - e["exposure"]) > 0.02:
                    fails.append("%s: exposure %s, expected %s" % (who, ex, e["exposure"]))
        if e.get("first"):
            # The joiner's first frames show the map's defaults (Lockdown, the leaf shut) until the area and the gate
            # have replicated; after that it must show the end state AT ONCE: no rise, no blend. Measured on the track.
            rows = [r for r in st["track"] if r["step"] == step["name"] and "client" in r]
            if not rows:
                fails.append("client: never came back")
            else:
                want = e["hold"]
                t0 = rows[0]["t"]
                caught = [r for r in rows if r["client"]["hold"] == want]
                if not caught:
                    fails.append("client never showed %s" % want)
                else:
                    window = round(caught[0]["t"] - t0, 2)
                    st["first_sight"].append({"step": step["name"], "window_s": window, "first": rows[0]["client"], "then": caught[0]["client"]})
                    if window > 0.5:
                        fails.append("client took %.2f s to show %s" % (window, want))
                    if want == "Cleared":
                        mid = [r["client"]["leaf"] for r in rows if r["client"]["leaf"] is not None and 2.0 < r["client"]["leaf"] < 130.0]
                        if mid:
                            fails.append("client's leaf passed through %s: it rose in front of the joiner" % mid[:5])
                        blend = [r["client"]["exp"] for r in rows if r["client"]["exp"] is not None and 0.47 < r["client"]["exp"] < 0.88]
                        if blend:
                            fails.append("client's exposure blended through %s" % blend[:5])
        return fails

    def tick(_dt):
        try:
            if st["done"] or st.get("busy"):
                return
            worlds_all = pie_worlds()
            srv_w = [w for w in worlds_all if _SL.is_server(w) and w.get_name() == _LS_MAP]
            if not srv_w:
                return
            sw = srv_w[0]
            # who is who; the client may be away (disconnected) for a while
            if st["players"] == 1:
                pawn, pc = _GS.get_player_pawn(sw, 0), _GS.get_player_controller(sw, 0)
                if pawn is None or pc is None:
                    return
                cast = {"host": {"own": pawn, "pc": pc, "world": sw, "auth": pawn}}
            else:
                if st["cast"] is None and not st["offline"]:
                    st["cast"] = _cast(_LS_MAP)
                    if st["cast"] is None:
                        st["waited"] += 1
                        if st["waited"] > 6000 and st["i"] < 0:
                            st["err"], st["done"] = "the 2-player session never came up", True
                        return
                    st["subs"] = {}
                    st["want_first"] = False
                cast = st["cast"] if st["cast"] else {"host": {"own": _GS.get_player_pawn(sw, 0), "pc": _GS.get_player_controller(sw, 0), "world": sw, "auth": _GS.get_player_pawn(sw, 0)}}
            for k, c in cast.items():
                if k not in st["subs"] or st["subs"][k] is None:
                    st["subs"][k] = find_sub(c["world"])
            now = _GS.get_time_seconds(sw)
            st["first"] = now if st["first"] is None else st["first"]
            st["last"] = now
            st["ticks"] += 1
            if now < (1.5 if st["players"] == 1 else 3.5):
                return
            worlds = {"server": sw}
            if "client" in cast:
                worlds["client"] = cast["client"]["world"]

            step = st["steps"][st["i"]] if st["i"] >= 0 else None
            if step is not None and now - st["t_step"] >= step["dur"]:
                sees = {k: look(w) for k, w in worlds.items()}
                cats = {}
                for k, c in cast.items():
                    if c.get("own"):
                        l = c["own"].get_actor_location()
                        cats[k] = (round(l.x), round(l.y), round(l.z))
                inside = {}
                for a in _GS.get_all_actors_of_class(sw, unreal.CatLockdownArea):
                    if str(a.get_editor_property("area_name")) == "CatHolding":
                        for k, c in cast.items():
                            if c.get("auth"):
                                inside[k] = a.is_cat_inside(c["auth"])
                fails = judge(step, sees)
                st["out"].append({"step": step["name"], "note": step["expect"].get("note", ""), "t": round(now, 2), "cats": cats,
                                  "inside_on_server": inside, "sees": sees, "fails": fails, "pass": not fails})
                st["t_step"] = None
            if st["t_step"] is None:
                st["i"] += 1
                if st["i"] >= len(st["steps"]):
                    st["done"] = True
                    os.makedirs(_OUT, exist_ok=True)
                    with open(_LS_FLAG, "w") as fh:
                        fh.write("lockstates")
                    return
                st["t_step"] = now
                step = st["steps"][st["i"]]
                for who, act in step["acts"].items():
                    if "cmd" in act:
                        _SL.execute_console_command(sw, act["cmd"], _GS.get_player_controller(sw, 0))
                    if act.get("net") == "disconnect" and st["cast"]:
                        cw, cpc = st["cast"]["client"]["world"], st["cast"]["client"]["pc"]
                        st["cast"], st["offline"], st["subs"] = None, True, {}
                        _SL.execute_console_command(cw, "disconnect", cpc)
                        cast = {"host": {"own": _GS.get_player_pawn(sw, 0), "pc": _GS.get_player_controller(sw, 0), "world": sw, "auth": _GS.get_player_pawn(sw, 0)}}
                    if act.get("net") == "rejoin":
                        cw = client_world_any(sw)
                        if cw is not None:
                            st["offline"], st["want_first"] = False, True
                            _SL.execute_console_command(cw, "open 127.0.0.1:17777", _GS.get_player_controller(cw, 0))
                    if "place" in act and who in cast:
                        x, y, z, yaw = act["place"]
                        c = cast[who]
                        for p in ([c["own"]] if c["auth"] == c["own"] else [c["own"], c["auth"]]):
                            p.get_editor_property("character_movement").stop_movement_immediately()
                            p.set_actor_location_and_rotation(_V(x, y, z), unreal.Rotator(roll=0.0, pitch=0.0, yaw=yaw), False, True)
                        c["pc"].set_control_rotation(unreal.Rotator(roll=0.0, pitch=-12.0, yaw=yaw))
                    if "walk" in act and who in cast:
                        cast[who]["pc"].set_control_rotation(unreal.Rotator(roll=0.0, pitch=-12.0, yaw=act["walk"]))
            el = now - st["t_step"]
            for who, act in step["acts"].items():
                if "walk" in act and el >= 0.25 and who in cast and st["subs"].get(who):
                    st["subs"][who].inject_input_vector_for_action(_LS_IA["Move"], _V(0.0, 1.0, 0.0), [], [])
            if int(now * 10) != int((now - _dt) * 10) or step["expect"].get("first"):     # a thin track, 10 a second (every frame round a rejoin)
                row = {"t": round(now, 2), "step": step["name"]}
                for k, w in worlds.items():
                    lk = look(w)
                    row[k] = {"hold": lk["areas"].get("CatHolding", {}).get("state"), "exp": lk["areas"].get("CatHolding", {}).get("exposure"),
                              "gate": lk.get("gate"), "leaf": lk.get("leaf"), "latched": lk.get("latched")}
                st["track"].append(row)
        except Exception as ex:                    # noqa: BLE001 - never raise out of an editor tick
            st["err"], st["done"] = repr(ex), True

    if os.path.exists(_LS_FLAG):
        os.remove(_LS_FLAG)
    st["handle"] = unreal.register_slate_post_tick_callback(tick)
    __main__._pound_lockstates = st
    res = unreal.ToolsetRegistry.execute_tool("EditorToolset.EditorAppToolset", "StartPIE",
        json.dumps({"options": {"bSimulate": False, "playMode": "PlayMode_InViewPort", "warmupSeconds": 0}}))
    print("STARTED the lockdown-states check: %d player(s), %d steps, about %.0f s (error: %s)" % (
        players, len(st["steps"]), sum(x["dur"] for x in st["steps"]) + 4.0, res.error or "none"))


def states_status():
    st = getattr(__main__, "_pound_lockstates", None)
    if not st:
        return "nothing run"
    return "step %d of %d | done %s | error %s" % (st["i"] + 1, len(st["steps"]), st["done"], st["err"])


def states_finish(force=False):
    st = getattr(__main__, "_pound_lockstates", None)
    assert st, "nothing run"
    if st["finished"]:
        return
    if not st["done"] and not force:
        print("not done yet: " + states_status())
        return
    if st.get("handle") is not None:
        unreal.unregister_slate_post_tick_callback(st["handle"])
        st["handle"] = None
    if _LES.is_in_play_in_editor():
        unreal.ToolsetRegistry.execute_tool("EditorToolset.EditorAppToolset", "StopPIE", "{}")
    _throttle(st["throttle_was"])
    _pie_players(st["players_was"])
    os.makedirs(_OUT, exist_ok=True)
    path = os.path.join(_OUT, "%s_lockstates_%dp.json" % (datetime.datetime.now().strftime("%Y%m%d-%H%M%S"), st["players"]))
    with open(path, "w", encoding="utf-8") as fh:
        json.dump({"players": st["players"], "error": st["err"], "steps": st["out"], "first_sight": st["first_sight"], "track": st["track"]}, fh)
    st["finished"] = True
    n_ok = sum(1 for o in st["out"] if o["pass"])
    print("WROTE %s | error %s | %d of %d steps pass" % (path, st["err"], n_ok, len(st["out"])))
    for o in st["out"]:
        parts = []
        for k, v in o["sees"].items():
            h = v.get("areas", {}).get("CatHolding", {})
            c = v.get("areas", {}).get("CatCorridor", {})
            parts.append("%s %s/%s exp %.2f gate %s leaf %s%s lamps %s" % (k, h.get("state"), c.get("state"), h.get("exposure", -1), v.get("gate"),
                         v.get("leaf"), " L" if v.get("latched") else "", v.get("lamps_hall")))
        print("%-28s %s | %s | inside %s | %s" % (o["step"], "PASS" if o["pass"] else "FAIL", " || ".join(parts), o["inside_on_server"],
                                                  "; ".join(o["fails"])))
    for f in st["first_sight"]:
        print("first sight after rejoin:", f)
