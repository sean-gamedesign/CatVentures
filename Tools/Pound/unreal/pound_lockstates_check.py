# pound_lockstates_check.py: a scripted play check of the goods hatch's catch and Cat Holding's clearing.  (2026-12-21)
#
# Rewritten when the catch replaced the everyone-outside rule (the first version is in git, d978816). It plays
# Pound_Facility, drives the cats with real input, records every frame on every machine, and checks each step.
#
#   import unreal; exec(open(r"C:\Projects\CatVentures\Tools\Pound\unreal\pound_lockstates_check.py").read())
#   states_check("solo")     # loads, transients, the real solo answer (a dragged box), the debug reset, a rush for the door
#   states_check("ram")      # 2 players: cats walk, sprint and jump at the part-open gate, at one cat's height and at the catch
#   states_check("multi")    # 2 players: solving together, disconnects, late joins, a joiner during the rise, the reset
#   states_check("mech")     # 2 players: the counterweight's mast: running into it, the weight falling beside a cat, the pocket behind it
#   states_check("rush")     # 2 players: who can be out of the door before the room changes, walking and sprinting
#   ... wait for Saved/Pound/Scripted/_lockstates_done.flag, then in a LATER call:
#   states_finish()          # stops play, writes Saved/Pound/Scripted/<stamp>_catch_<suite>.json, prints the summary
# The 2-player suites need Play > Net Mode = Play As Listen Server. World coordinates; pound_scripted.py's helpers.
#
# "weigh" steps change what a cat weighs on the scale (the play session's copy only), so that an exact load can be put
# on it for an exact time. The other loads are real cats and a real box.

import datetime
import json
import math
import os
import time

import __main__
import unreal

exec(open(os.path.join(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()), "Tools", "Pound", "unreal", "pound_scripted.py")).read())

_LS_MAP = "Pound_Facility"
_LS_IA = {k: unreal.load_object(None, "/Game/Input/IA_%s.IA_%s" % (k, k)) for k in ("Move", "Grab", "Sprint", "Jump")}
assert all(_LS_IA.values()), _LS_IA
_LS_FLAG = os.path.join(_OUT, "_lockstates_done.flag")
_CAPZ = 24.2                                      # the capsule's centre above the floor
DECK = (1277.0, 2960.0, 12.0 + _CAPZ)
DECK2 = (1277.0, 2995.0, 12.0 + _CAPZ)
OFF = (1430.0, 2955.0, _CAPZ)
FRONT = (1012.5, 3060.0, _CAPZ)                   # in the hall, in front of the hatch
CORR = (1012.5, 3290.0, _CAPZ)
BOX_AT = (1276.0, 2815.0, _CAPZ)                  # beside the big box north of the scale (East_box)
THROUGH_Y = 3165.0                                # a cat whose centre is past this is through the gate
MAST = (900.5, 3098.0, 19.0, 20.0)                # the counterweight's guard: centre x, y and half sizes
TOUCH_Y = 3140.0                                  # and one that is past this has the leaf against it
SOUTH, NORTH = 90.0, -90.0


def _ls_steps(suite):
    """name, seconds, expect, {who: act}. act: place=(x,y,z,yaw), walk=yaw, sprint, grab, jump=every n s, go=[(x,y)..]
    (steers), cmd=console command on the host, net=disconnect|rejoin, stall=(at s, for s). Step keys: weigh=[(from s, cat weight)..],
    gate={property: value} on the server, wait="caught"|"cleared" (go starts then), until="caught".
    expect: hold, latched, gate=(min, max), lamps, exposure, blocked=[who], rejoin=True, held=seconds never caught."""
    s = []

    def step(name, dur, expect=None, note="", weigh=None, gate=None, **acts):
        s.append({"name": name, "dur": dur, "acts": acts, "expect": expect or {}, "note": note, "weigh": weigh, "gate": gate})

    L, C = "Lockdown", "Cleared"
    shut = {"hold": L, "latched": False, "gate": (0, 0.1), "lamps": "R"}
    one = {"hold": L, "latched": False, "gate": (30, 32), "lamps": "A"}
    done = {"hold": C, "latched": True, "gate": (134.9, 135.1), "lamps": "G"}
    solved = dict(done, clears_at_catch=True)      # the room must clear with the catch, the gate still at 40 and every cat inside
    if suite == "solo":
        step("settle", 1.5, dict(shut, exposure=0.9))
        step("one_cat", 2.0, one, "1.00 cats", host={"place": DECK + (142.0,)})
        step("one_cat_1.15", 1.5, dict(one, gate=(38, 39.6)), "1.15: a cat and a wet-floor sign: not enough", weigh=[(0, 1.15)])
        step("pulse_0.25", 1.0, one, "enough weight for 0.25 s", weigh=[(0, 1.4), (0.25, 1.0)])
        step("pulse_0.5", 1.2, one, "enough for 0.5 s, of which the leaf needs 0.13 s to reach the catch", weigh=[(0, 1.4), (0.5, 1.0)])
        step("pulses_repeated", 2.6, one, "three pulses of 0.45 s with 0.25 s between: they do not add up", weigh=[(0, 1.4), (.45, 1), (.7, 1.4), (1.15, 1), (1.4, 1.4), (1.85, 1)])
        step("stall_is_not_holding", 1.4, dict(one, stalled=0.3), "enough weight for 0.7 s, of which the machine stood still for 0.4: counted in full the stall would catch the gate (0.17 + 0.4)", weigh=[(0, 1.4), (0.35, 1.0)], host={"stall": (0.3, 0.4)})
        step("hold_0.8", 3.4, solved, "enough for 0.8 s, then one cat's weight again: caught, and it carries on by itself", weigh=[(0, 1.4), (0.8, 1.0)])
        step("reset_1", 3.0, one, "Reset", host={"cmd": "cat.Lockdown.Reset"})
        step("cat_hops", 2.5, {"hold": L, "latched": False}, "one cat jumping on the scale", host={"jump": 0.9})
        step("off", 1.6, shut, host={"place": OFF + (180.0,)})
        step("to_box", 0.6, {}, host={"place": BOX_AT + (NORTH,)})
        step("grab_box", 0.7, {}, host={"grab": True})
        step("drag_box", 1.9, {"hold": L, "latched": False}, "a carried box weighs nothing until it is let go", host={"grab": True, "walk": SOUTH})
        step("let_go", 4.3, solved, "the solo answer: the cat and the big box, 1.40")
        step("eased", 1.8, dict(done, exposure=0.45))
        step("reset_loaded", 4.0, {"hold": L, "latched": False, "gate": (39.8, 40.2), "lamps": "A", "exposure": 0.9}, "Reset with the weight still on: it waits at the catch", host={"cmd": "cat.Lockdown.Reset"})
        step("weight_off", 1.6, {"hold": L, "latched": False, "gate": (0, 30)}, host={"place": OFF + (180.0,)})
        step("rush", 5.5, solved, "back on the scale; the moment it is caught, sprint for the door", host={"place": DECK + (180.0,), "go": [(1060.0, 3075.0), (1012.5, 3140.0), (1012.5, 3260.0), (1500.0, 3270.0)], "wait": "caught", "sprint": True})
        return s
    if suite == "ram":
        step("settle", 2.5, shut)
        for tag, w, g, gate in (("one_cat", 1.0, (30, 32), None), ("at_the_catch", 1.3, (39.8, 40.2), {"catch_hold_seconds": 9999.0})):
            step(tag, 1.6, {"hold": L, "latched": False, "gate": g}, "the host stands on the scale%s" % ("; for this suite the catch is told never to take the gate, so it stays at 40" if gate else ""),
                 weigh=[(0, w)], gate=gate, host={"place": DECK + (142.0,)}, client={"place": FRONT + (SOUTH,)})
            for how, x, y0, act in (("walk", 1012.5, 3060.0, {}), ("sprint", 1012.5, 2960.0, {"sprint": True}), ("sprint_side", 962.0, 2960.0, {"sprint": True}),
                                    ("jump", 1012.5, 3135.0, {"jump": 0.9}), ("sprint_jump", 1012.5, 3135.0, {"sprint": True, "jump": 0.8})):
                step("%s_%s" % (tag, how), 3.0, {"hold": L, "latched": False, "gate": g, "blocked": ["client"]}, "pushing for about 3 s",
                     weigh=[(0, w)], client=dict(act, place=(x, y0, _CAPZ, SOUTH), walk=SOUTH))
        step("pushing_as_it_moves", 4.0, {"hold": L, "latched": False, "blocked": ["client"]}, "the cat leans on the gate while it goes 40, 31, 40, 31",
             weigh=[(0, 1.3), (1, 1.0), (2, 1.3), (3, 1.0)], client={"place": (1012.5, 3100.0, _CAPZ, SOUTH), "walk": SOUTH, "sprint": True})
        step("swap", 1.4, {"hold": L, "gate": (39.8, 40.2)}, "now the client holds it and the host's cat rams it", weigh=[(0, 1.3)], client={"place": DECK + (142.0,)}, host={"place": FRONT + (SOUTH,)})
        for how, act in (("walk", {}), ("sprint", {"sprint": True}), ("sprint_jump", {"sprint": True, "jump": 0.7})):
            step("host_%s" % how, 2.6, {"hold": L, "latched": False, "gate": (39.8, 40.2), "blocked": ["host"]}, weigh=[(0, 1.3)], host=dict(act, place=(1012.5, 3060.0, _CAPZ, SOUTH), walk=SOUTH))
        return s
    if suite == "mech":
        safe = {"clear_of_mast": ["client"]}
        step("settle", 2.0, shut)
        step("walk_into_mast", 2.0, dict(shut, touched=("client", 3060.0), **safe), "the client walks at the counterweight's mast", client={"place": (900.5, 2985.0, _CAPZ, SOUTH), "walk": SOUTH})
        step("sprint_jump_at_mast", 3.0, dict(shut, touched=("client", 3060.0), **safe), "sprints and jumps at it", client={"place": (900.5, 2960.0, _CAPZ, SOUTH), "walk": SOUTH, "sprint": True, "jump": 0.8})
        step("along_the_front", 2.6, dict(shut, ends=("client", 960.0, 3080.0, 1070.0, 3150.0), **safe), "from the west of the hall past the mast to the hatch", client={"place": (800.0, 2930.0, _CAPZ, 0.0), "go": [(925.0, 2990.0), (1012.5, 3125.0)], "wait": "none"})
        step("beside_it", 1.4, dict(one, **safe), "one cat on the scale; the other pressed against the mast", host={"place": DECK + (142.0,)}, client={"place": (900.5, 3055.0, _CAPZ, SOUTH), "walk": SOUTH})
        step("weight_falls_beside_a_cat", 4.4, dict(solved, ends=("client", 860.0, 3030.0, 945.0, 3075.0), **safe), "caught with the cat leaning on the mast: the weight goes down, the cat stays where it is", weigh=[(0, 1.3)], client={"walk": SOUTH})
        step("reset_beside_it", 4.0, dict(shut, **safe), "Reset: the weight goes up again past the cat", host={"cmd": "cat.Lockdown.Reset", "place": OFF + (180.0,)}, client={"walk": SOUTH})
        step("pocket", 0.8, {}, "the client is put in the corner between the mast, the wall and the boxes", client={"place": (858.0, 3098.0, _CAPZ, NORTH)})
        step("out_of_the_pocket", 4.0, dict(shut, ends=("client", 460.0, 2030.0, 1100.0, 3040.0), **safe), "and gets out again by itself", client={"walk": NORTH, "jump": 1.2})
        return s
    if suite == "rush":
        OUT = [(1012.5, 3140.0), (1012.5, 3275.0), (1500.0, 3275.0)]
        SCALE_OUT = [(1060.0, 3075.0)] + OUT
        for tag, who, start, go, fast in (("friend_at_hatch_walks", "client", (1012.5, 3095.0, _CAPZ, SOUTH), OUT, False), ("friend_at_hatch_sprints", "client", (1012.5, 3095.0, _CAPZ, SOUTH), OUT, True),
                                          ("off_scale_walks", "host", None, SCALE_OUT, False), ("off_scale_sprints", "host", None, SCALE_OUT, True)):
            acts = {who: {"go": go, "sprint": fast}}
            place = {"host": {"place": DECK + (142.0,)}, "client": {"place": start or (900.0, 2900.0, _CAPZ, 0.0)}}
            step(tag + "_ready", 1.6, {}, weigh=[(0, 0.2)], gate={"lower_speed": 400.0}, **dict(place, host=dict(place["host"], cmd="cat.Lockdown.Reset")))
            step(tag, 4.9, solved, weigh=[(0, 1.3)], gate={"lower_speed": 45.0}, **acts)
        push = {"walk": SOUTH, "sprint": True}
        step("friend_pressing_ready", 1.6, {}, weigh=[(0, 0.2)], gate={"lower_speed": 400.0}, host={"place": DECK + (142.0,), "cmd": "cat.Lockdown.Reset"}, client=dict(push, place=(1012.5, 3095.0, _CAPZ, SOUTH)))
        step("friend_pressing", 3.9, solved, "already leaning on the gate when it is caught", weigh=[(0, 1.3)], gate={"lower_speed": 45.0}, client=push)
        return s
    assert suite == "multi", suite
    step("settle", 2.5, dict(shut, exposure=0.9))
    step("one_cat", 1.8, one, host={"place": DECK + (142.0,)}, client={"place": OFF + (180.0,)})
    step("friend_runs_across", 1.6, one, "a second cat sprints over the scale without stopping", client={"place": (1450.0, 3010.0, _CAPZ, 180.0), "walk": 180.0, "sprint": True})
    step("client_drops_out", 0.3, {}, "the client joins the host on the scale ...", client={"place": DECK2 + (142.0,)})
    step("client_gone_early", 1.8, one, "... and disconnects before the catch takes the gate", client={"net": "disconnect"})
    step("rejoin_locked", 5.0, dict(one, rejoin=True), client={"net": "rejoin"})
    step("both_cats", 4.4, solved, "two cats together", client={"place": DECK2 + (142.0,)})
    step("both_off", 2.0, dict(done, exposure=0.45), "nobody on the scale: it stays", host={"place": OFF + (180.0,)}, client={"place": FRONT + (SOUTH,)})
    step("through", 2.0, done, "the client walks out", client={"walk": SOUTH})
    step("back_in", 2.2, done, "and back in: backtracking changes nothing", client={"walk": NORTH})
    step("client_leaves", 1.2, done, client={"net": "disconnect"})
    step("rejoin_cleared", 5.0, dict(done, rejoin=True, exposure=0.45), "a late joiner", client={"net": "rejoin"})
    step("reset", 3.6, dict(shut, exposure=0.9), "Reset with nobody on the scale", host={"cmd": "cat.Lockdown.Reset"})
    step("client_leaves_2", 1.0, shut, client={"net": "disconnect"})
    step("caught_slowly", 3.1, {"hold": C, "clears_at_catch": True, "latched": True, "lamps": "G"}, "the drive slowed to 8 cm/s, so that a player can join during it", weigh=[(0, 1.3)], gate={"drive_speed": 8.0}, host={"place": DECK + (142.0,)})
    step("rejoin_rising", 5.0, {"hold": C, "exposure": 0.45, "latched": True, "lamps": "G", "rejoin": True}, "a joiner during the rise", client={"net": "rejoin"})
    step("finish_rise", 2.5, done, gate={"drive_speed": 50.0}, weigh=[(0, 1.0)])
    step("debug_reset_again", 3.4, {"hold": L, "latched": False}, host={"cmd": "cat.Lockdown.Reset", "place": OFF + (180.0,)})
    step("debug_clear", 3.4, dict(done, exposure=0.45), "Clear with nobody on the scale", host={"cmd": "cat.Lockdown.Clear"})
    return s


def states_check(suite="solo"):
    old = getattr(__main__, "_pound_lockstates", None)
    assert not (old and old.get("handle") is not None), "a check is still going: states_finish()"
    assert _UES.get_editor_world().get_name() == _LS_MAP, "open %s first" % _LS_MAP
    assert not _LES.is_in_play_in_editor(), "a play session is already running"
    players = 1 if suite == "solo" else 2
    if players == 2:
        assert _net_mode_saved() == "PIE_ListenServer", "set Play > Net Mode to 'Play As Listen Server' first"
    st = {"suite": suite, "players": players, "steps": _ls_steps(suite), "i": -1, "t_step": None, "out": [], "done": False, "err": None,
          "handle": None, "cast": None, "subs": {}, "waited": 0, "track": [], "throttle_was": _throttle(False), "players_was": _pie_players(players),
          "finished": False, "offline": False, "go": 0, "going": False, "refs": {}, "first_sight": []}

    def pie_worlds():
        return [w for w in unreal.EditorLevelLibrary.get_pie_worlds(False) if w is not None]

    def find_sub(gw):
        live = []
        for o in unreal.ObjectIterator(unreal.EnhancedInputLocalPlayerSubsystem):
            try:
                if o is not None and not o.get_name().startswith("Default__") and o.get_world() == gw:
                    live.append(o)
            except Exception:                       # noqa: BLE001 - a dying object
                continue
        return live[-1] if live else None

    def refs(world, key):
        """The few actors read every frame, found once per world."""
        r = st["refs"].get(key)
        if r and r["world"] == world and unreal.SystemLibrary.is_valid(r["gate"]):
            return r
        gates = [g for g in _GS.get_all_actors_of_class(world, unreal.CatSashGate) if g.get_editor_property("plate")]
        areas = {str(a.get_editor_property("area_name")): a for a in _GS.get_all_actors_of_class(world, unreal.CatLockdownArea)}
        lamps = [i for i in _GS.get_all_actors_of_class(world, unreal.CatGateIndicator) if gates and i.get_editor_property("gate") == gates[0]]
        cws = _GS.get_all_actors_of_class(world, unreal.CatGateCounterweight)
        if not gates or not cws or "CatHolding" not in areas or not lamps:
            return None
        st["refs"][key] = r = {"world": world, "gate": gates[0], "plate": gates[0].get_editor_property("plate"), "hold": areas["CatHolding"], "corr": areas["CatCorridor"], "lamps": lamps, "cw": cws[0]}
        return r

    def look(world, key):
        r = refs(world, key)
        if not r:
            return {}
        g = r["gate"]
        ls = {{"SHUT": "R", "PARTIAL": "A", "CAUGHT": "G"}.get(i.get_editor_property("state").name.upper(), "?") for i in r["lamps"]}
        return {"hold": r["hold"].get_lockdown_state().name.capitalize(), "corr": r["corr"].get_lockdown_state().name.capitalize(), "exp": round(r["hold"].get_shown_exposure(), 3),
                "gate": round(g.get_editor_property("height"), 2), "leaf": round(g.get_editor_property("leaf").get_editor_property("relative_location").z, 2),
                "gap": round(r["cw"].get_gap(), 2), "stop": round(r["cw"].get_stop_open(), 2),
                "latched": g.get_editor_property("latch_time") >= 0.0, "load": round(r["plate"].get_editor_property("load"), 3), "lamps": "".join(sorted(ls))}

    def judge(step, sees, rows):
        e, f = step["expect"], []
        for who, v in sees.items():
            for k, name in (("hold", "hold"), ("latched", "latched"), ("lamps", "lamps")):
                if k in e and v.get(name) != e[k]:
                    f.append("%s: %s %s, expected %s" % (who, k, v.get(name), e[k]))
            if "gate" in e and not (e["gate"][0] <= v.get("gate", -1) <= e["gate"][1]):
                f.append("%s: gate %s, expected %s" % (who, v.get("gate"), e["gate"]))
            if "exposure" in e and abs(v.get("exp", 9) - e["exposure"]) > 0.02:
                f.append("%s: exposure %s, expected %s" % (who, v.get("exp"), e["exposure"]))
            if v.get("corr") != "Lockdown":
                f.append("%s: corridor %s" % (who, v.get("corr")))
        # the counterweight: on every machine, in every frame, where that machine's own gate says
        off = []
        for row in rows:
            for who in ("server", "client"):
                v = row.get(who)
                if v:
                    free = 2.0 * (40.0 - v["leaf"])
                    want = max(free, -90.0) if v["stop"] > 0.0 or v["leaf"] > 43.0 else max(free, 0.0)
                    if abs(v["gap"] - want) > 1.0:
                        off.append((who, row["t"], v["leaf"], v["gap"], round(want, 1)))
        if off:
            f.append("the counterweight was off in %d frames: %s" % (len(off), off[:2]))
        for who, v in sees.items():
            if e.get("latched") is True and v.get("gate", 0) > 134.0 and (v["gap"], v["stop"]) != (-90.0, 1.0):
                f.append("%s: solved, but the weight is at %s and the stop at %s" % (who, v["gap"], v["stop"]))
            if e.get("latched") is False and v.get("gate", 99) <= 40.0 and v["stop"] != 0.0:
                f.append("%s: the stop is not back: %s" % (who, v["stop"]))
        for who in e.get("clear_of_mast", []):          # nobody's middle gets inside the guard
            bad = [p for row in rows for k, p in row["cats"].items() if k.startswith(who) and abs(p[0] - MAST[0]) < MAST[2] + 8.0 and abs(p[1] - MAST[1]) < MAST[3] + 8.0]
            if bad:
                f.append("%s inside the mast: %s" % (who, bad[0]))
        if e.get("ends"):
            who, x0, y0, x1, y1 = e["ends"]
            p = rows[-1]["cats"][who]
            if not (x0 <= p[0] <= x1 and y0 <= p[1] <= y1):
                f.append("%s ended at %s" % (who, p))
        if e.get("touched"):
            who, y = e["touched"]
            if max(row["cats"][who][1] for row in rows) < y:
                f.append("%s never reached the mast" % who)
        if e.get("latched") is False:
            hit = [r["t"] for r in rows if r.get("server", {}).get("latched")]
            if hit and "reset" not in step["name"]:
                f.append("caught at %.2f during the step" % hit[0])
        if e.get("stalled"):
            longest = max(b["t"] - a["t"] for a, b in zip(rows, rows[1:]))
            if longest < e["stalled"]:
                f.append("the stall never happened: longest frame %.2f s" % longest)
        for who in e.get("blocked", []):
            ys = [p[1] for r in rows for k, p in r["cats"].items() if k.startswith(who)]
            if not ys or max(ys) > THROUGH_Y:
                f.append("%s got through: y %.0f" % (who, max(ys) if ys else -1))
            elif max(ys) < TOUCH_Y:
                f.append("%s never reached the gate: y %.0f" % (who, max(ys)))
        if e.get("clears_at_catch"):
            caught = [r for r in rows if r["server"].get("latched")]
            cl = [r for r in rows if r["server"].get("hold") == "Cleared"]
            if not caught or not cl:
                f.append("never caught or never cleared")
            else:
                if cl[0]["t"] - caught[0]["t"] > 0.05 or cl[0]["server"]["gate"] > 43.0:
                    f.append("cleared %.2f s after the catch, gate %.0f" % (cl[0]["t"] - caught[0]["t"], cl[0]["server"]["gate"]))
                late = [k for k, p in cl[0]["cats"].items() if p[1] > THROUGH_Y]
                if late:
                    f.append("already outside when the room cleared: %s" % late)
                enough = [r["t"] for r in rows if r["t"] <= caught[0]["t"] and r["server"]["gate"] >= 39.8]
                if enough and not (0.45 <= caught[0]["t"] - enough[0] <= 0.65) and step["name"] != "let_go":
                    f.append("caught %.2f s after the leaf reached the catch" % (caught[0]["t"] - enough[0]))
        if e.get("rejoin"):
            back = [r for r in rows if r.get("client")]
            if not back:
                f.append("client: never came back")
            else:
                same = [r for r in back if r["client"]["latched"] == r["server"]["latched"] and r["client"]["hold"] == r["server"]["hold"] and abs(r["client"]["leaf"] - r["server"]["leaf"]) < 3.0]
                w = round(same[0]["t"] - back[0]["t"], 2) if same else None
                mid = sorted({r["client"]["leaf"] for r in back if 1.0 < r["client"]["leaf"] < r["server"]["leaf"] - 4.0})
                st["first_sight"].append({"step": step["name"], "window_s": w, "first": back[0]["client"], "then": same[0]["client"] if same else None})
                if w is None or w > 0.5:
                    f.append("client agreed with the server after %s s" % w)
                if mid:
                    f.append("client's leaf rose in front of the joiner: %s" % mid[:4])
        return f

    def tick(_dt):
        try:
            if st["done"]:
                return
            ws = pie_worlds()
            srv = [w for w in ws if _SL.is_server(w) and w.get_name() == _LS_MAP]
            if not srv:
                return
            sw = srv[0]

            def host_only():
                p = _GS.get_player_pawn(sw, 0)
                return {"host": {"own": p, "pc": _GS.get_player_controller(sw, 0), "world": sw, "auth": p}}
            if st["players"] == 1:
                cast = host_only()
                if cast["host"]["own"] is None:
                    return
            else:
                if st["cast"] is None and not st["offline"]:
                    st["cast"], st["subs"] = _cast(_LS_MAP), {}
                    if st["cast"] is None:
                        st["waited"] += 1
                        if st["i"] < 0:
                            if st["waited"] > 6000:
                                st["err"], st["done"] = "the 2-player session never came up", True
                            return
                cast = st["cast"] or host_only()
            for k, c in cast.items():
                if st["subs"].get(k) is None:
                    st["subs"][k] = find_sub(c["world"])
            now = _GS.get_time_seconds(sw)
            if now < (1.5 if st["players"] == 1 else 3.5):
                return
            R = refs(sw, "server")
            worlds = {"server": sw}
            if "client" in cast:
                worlds["client"] = cast["client"]["world"]

            step = st["steps"][st["i"]] if st["i"] >= 0 else None
            if step is not None and now - st["t_step"] >= step["dur"]:
                rows = [r for r in st["track"] if r["step"] == step["name"]]
                sees = {k: look(w, k) for k, w in worlds.items()}
                fails = judge(step, sees, rows)
                st["out"].append({"step": step["name"], "note": step["note"], "t": round(now, 2), "sees": sees, "cats": rows[-1]["cats"] if rows else {}, "fails": fails, "pass": not fails})
                st["t_step"] = None
            if st["t_step"] is None:
                st["i"] += 1
                if st["i"] >= len(st["steps"]):
                    st["done"] = True
                    os.makedirs(_OUT, exist_ok=True)
                    open(_LS_FLAG, "w").write("done")
                    return
                st["t_step"], st["go"], st["going"] = now, 0, False
                step = st["steps"][st["i"]]
                for k, v in (step["gate"] or {}).items():
                    R["gate"].set_editor_property(k, v)
                if not step["weigh"]:
                    R["plate"].set_editor_property("cat_weight", 1.0)
                for who, act in step["acts"].items():
                    if "cmd" in act:
                        _SL.execute_console_command(sw, act["cmd"], _GS.get_player_controller(sw, 0))
                    if act.get("net") == "disconnect" and st["cast"]:
                        c = st["cast"]["client"]
                        st["cast"], st["offline"], st["subs"] = None, True, {}
                        st["refs"].pop("client", None)
                        _SL.execute_console_command(c["world"], "disconnect", c["pc"])
                        cast = host_only()
                        worlds = {"server": sw}
                    if act.get("net") == "rejoin":
                        cw = [w for w in ws if w != sw]
                        if cw:
                            st["offline"] = False
                            _SL.execute_console_command(cw[0], "open 127.0.0.1:17777", _GS.get_player_controller(cw[0], 0))
                    if "place" in act and who in cast:
                        x, y, z, yaw = act["place"]
                        c = cast[who]
                        for p in ([c["own"]] if c["auth"] == c["own"] else [c["own"], c["auth"]]):
                            p.get_editor_property("character_movement").stop_movement_immediately()
                            p.set_actor_location_and_rotation(_V(x, y, z), unreal.Rotator(roll=0.0, pitch=0.0, yaw=yaw), False, True)
                        c["pc"].set_control_rotation(unreal.Rotator(roll=0.0, pitch=-12.0, yaw=yaw))
            el = now - st["t_step"]
            if step["weigh"]:
                R["plate"].set_editor_property("cat_weight", [w for t, w in step["weigh"] if el >= t][-1])
            for who, act in step["acts"].items():
                if act.get("stall") and el >= act["stall"][0] and st.get("stalled_in") != step["name"]:
                    st["stalled_in"] = step["name"]
                    time.sleep(act["stall"][1])          # the whole machine stands still: the next frame is this long
                sub, c = st["subs"].get(who), cast.get(who)
                if not sub or not c or not c.get("own"):
                    continue
                yaw = act.get("walk") if el >= 0.15 else None
                if "go" in act:
                    if not st["going"] and (act.get("wait") == "none" or R["gate"].get_editor_property("latch_time") >= 0.0):
                        st["going"] = True
                    if not st["going"] and R["gate"].get_editor_property("latch_time") >= 0.0:
                        st["going"] = True
                    here = c["own"].get_actor_location()
                    if st["going"] and st["go"] < len(act["go"]):
                        gx, gy = act["go"][st["go"]]
                        if math.hypot(gx - here.x, gy - here.y) < 28.0:
                            st["go"] += 1
                        yaw = math.degrees(math.atan2(gy - here.y, gx - here.x))
                    # it must be caught first: a box still lies on the scale, so one more cat is enough
                if yaw is not None:
                    c["pc"].set_control_rotation(unreal.Rotator(roll=0.0, pitch=-12.0, yaw=yaw))
                    sub.inject_input_vector_for_action(_LS_IA["Move"], _V(0.0, 1.0, 0.0), [], [])
                    if act.get("sprint"):
                        sub.inject_input_vector_for_action(_LS_IA["Sprint"], _V(1.0, 0.0, 0.0), [], [])
                if act.get("grab"):
                    sub.inject_input_vector_for_action(_LS_IA["Grab"], _V(1.0, 0.0, 0.0), [], [])
                if act.get("jump") and el % act["jump"] < 0.12 and el > 0.3:
                    sub.inject_input_vector_for_action(_LS_IA["Jump"], _V(1.0, 0.0, 0.0), [], [])
            row = {"t": round(now, 3), "step": step["name"], "cats": {}}
            for k, w in worlds.items():
                row[k] = look(w, k)
            for k, c in cast.items():
                for tag, p in (("", c.get("own")), ("_srv", c.get("auth"))):
                    if p and (tag == "" or c["auth"] != c["own"]):
                        l = p.get_actor_location()
                        row["cats"][k + tag] = (round(l.x, 1), round(l.y, 1), round(l.z, 1))
            st["track"].append(row)
        except Exception as ex:                    # noqa: BLE001 - never raise out of an editor tick
            import traceback
            st["err"], st["done"] = repr(ex) + traceback.format_exc()[-600:], True
            open(_LS_FLAG, "w").write("error")

    if os.path.exists(_LS_FLAG):
        os.remove(_LS_FLAG)
    st["handle"] = unreal.register_slate_post_tick_callback(tick)
    __main__._pound_lockstates = st
    res = unreal.ToolsetRegistry.execute_tool("EditorToolset.EditorAppToolset", "StartPIE",
        json.dumps({"options": {"bSimulate": False, "playMode": "PlayMode_InViewPort", "warmupSeconds": 0}}))
    print("STARTED %s: %d steps, about %.0f s (error: %s)" % (suite, len(st["steps"]), sum(x["dur"] for x in st["steps"]) + 4.0, res.error or "none"))


def states_finish(force=False):
    st = getattr(__main__, "_pound_lockstates", None)
    assert st, "nothing run"
    if st["finished"]:
        return
    if not st["done"] and not force:
        print("not done yet: step %d of %d" % (st["i"] + 1, len(st["steps"])))
        return
    if st.get("handle") is not None:
        unreal.unregister_slate_post_tick_callback(st["handle"])
        st["handle"] = None
    if _LES.is_in_play_in_editor():
        unreal.ToolsetRegistry.execute_tool("EditorToolset.EditorAppToolset", "StopPIE", "{}")
    _throttle(st["throttle_was"])
    _pie_players(st["players_was"])
    os.makedirs(_OUT, exist_ok=True)
    path = os.path.join(_OUT, "%s_catch_%s.json" % (datetime.datetime.now().strftime("%Y%m%d-%H%M%S"), st["suite"]))
    with open(path, "w", encoding="utf-8") as fh:
        json.dump({"suite": st["suite"], "error": st["err"], "steps": st["out"], "first_sight": st["first_sight"], "track": st["track"]}, fh)
    st["finished"] = True
    print("WROTE %s | error %s | %d of %d steps pass (%d planned)" % (path, st["err"], sum(o["pass"] for o in st["out"]), len(st["out"]), len(st["steps"])))
    for o in st["out"]:
        print("%-26s %s | %s | %s" % (o["step"], "PASS" if o["pass"] else "FAIL", " || ".join("%s %s gate %s%s load %s %s exp %s" % (
            k, v.get("hold"), v.get("gate"), " CAUGHT" if v.get("latched") else "", v.get("load"), v.get("lamps"), v.get("exp")) for k, v in o["sees"].items()), "; ".join(o["fails"])))
    if st["suite"] == "rush":
        for o in [o for o in st["out"] if not o["step"].endswith("_ready")]:
            rows = [r for r in st["track"] if r["step"] == o["step"]]
            who = "client" if o["step"].startswith("friend") else "host"
            t0 = [r["t"] for r in rows if r["server"]["latched"]]
            clear = [r["t"] for r in rows if r["server"]["hold"] == "Cleared"]
            out = [r["t"] for r in rows if who in r["cats"] and r["cats"][who][1] > THROUGH_Y]
            print("%-26s through the door %.2f s after the catch, room clears at %.2f s, gate then at %.0f" % (
                o["step"], out[0] - t0[0], clear[0] - t0[0], [r["server"]["gate"] for r in rows if r["t"] == out[0]][0]) if t0 and clear and out else (o["step"], bool(t0), bool(clear), bool(out)))
    for f in st["first_sight"]:
        print("rejoin:", f)
