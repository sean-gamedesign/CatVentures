# pound_highlight_check.py: is the lit object the one the cat takes?  (2026-12-21)
#   exec(open(".../pound_highlight_check.py").read(), globals())
#   hl_solo() | hl_walk() | hl_guest()     # wait for Saved/Pound/Scripted/_hl_<name>.flag, then in a LATER call:
#   session_stop(); hl_report("solo" | "walk" | "guest")
# Presses are marked in the log (HL|...), and what the server took is read from the game's own grab lines after them.
import re

exec(open(r"C:\Projects\CatVentures\Tools\Pound\unreal\pound_session.py").read(), globals())
HL_WAY = [(700, 2560), (640, 2290), (780, 2240), (960, 2640), (1000, 2780), (1130, 2830), (1260, 2700), (1230, 2500), (1190, 2230),
          (1290, 2110), (1380, 2110), (1230, 2520), (1250, 2850), (1130, 3040), (860, 3000), (780, 3040)]


def hl(c):
    return c["own"].get_component_by_class(unreal.CatGrabHighlightComponent)


def _press(c, sub, secs, extra=None):
    t = _GS.get_time_seconds(c["world"])
    while _GS.get_time_seconds(c["world"]) - t < secs:
        sub.inject_input_vector_for_action(IA_GRAB, _V(1.0, 0.0, 0.0), [], [])
        if extra:
            extra()
        yield


def _light(sw):
    for p in _GS.get_all_actors_of_class(sw, unreal.CatScalePlate):       # nothing in this check may solve the room
        p.set_editor_property("cat_weight", 0.2)


def _stepper(c, sub):
    st = {"k": 0, "last": _GS.get_time_seconds(c["world"])}

    def step():
        h, now = c["own"].get_actor_location(), _GS.get_time_seconds(c["world"])
        gx, gy = HL_WAY[st["k"] % len(HL_WAY)]
        if math.hypot(gx - h.x, gy - h.y) < 45 or now - st["last"] > 2.5:
            st["k"] += 1
            st["last"] = now
        c["pc"].set_control_rotation(unreal.Rotator(roll=0.0, pitch=-6.0, yaw=math.degrees(math.atan2(gy - h.y, gx - h.x))))
        sub.inject_input_vector_for_action(_IA["Move"], _V(0.0, 1.0, 0.0), [], [])
    return step


def hl_solo(n=70, seed=4, only=None):
    """n places round random props (only = part of a collection's name, e.g. "Bowl_A"): what is lit, then a real grab."""
    def g(sw, cast):
        _light(sw)
        c, rnd, sub = cast["host"], random.Random(seed), sub_of(sw)
        ok = [p for p in props(sw).values() if where(p).z < 75 and (not only or only in p.get_editor_property("body").get_editor_property("rest_collection").get_name())]
        for i in range(n):
            o, a, d = where(rnd.choice(ok)), rnd.uniform(0, 360), rnd.uniform(45, 120)
            put(c, o.x - d * math.cos(math.radians(a)), o.y - d * math.sin(math.radians(a)), 26.0, a + rnd.uniform(-18, 18))
            yield from wait(sw, 0.4)
            lit, tgt, amt = hl(c).get_lit(), hl(c).get_target(), hl(c).get_amount()
            unreal.log("HL|%d|%s|%s|%.2f|stand" % (i, label(lit), label(tgt), amt))
            yield from _press(c, sub, 0.3)
            unreal.log("HLEND|%d|%s|%s|%.2f" % (i, c["own"].get_editor_property("is_grabbing"), label(hl(c).get_lit()), hl(c).get_amount()))
            yield from wait(sw, 0.12)
    session(g, 1, "hl_solo")


def hl_walk(secs=40.0):
    """one lap at walking speed: every change of target, and how long each lasted"""
    def g(sw, cast):
        _light(sw)
        c = cast["host"]
        put(c, 620.0, 2700.0, 26.0, -60.0)
        yield from wait(sw, 0.5)
        step, rows, t = _stepper(c, sub_of(sw)), [], _GS.get_time_seconds(sw)
        while _GS.get_time_seconds(sw) - t < secs:
            step()
            yield
            rows.append((round(_GS.get_time_seconds(sw) - t, 3), label(hl(c).get_target()), label(hl(c).get_lit()), round(hl(c).get_amount(), 2), label(c["own"].find_grab_target())))
        save("hl_walk", rows)
    session(g, 1, "hl_walk")


def hl_guest(secs=50.0, lag=50, seed=5):
    """the client's cat walks a lap, lag ms each way; it presses 0-0.2 s after something lights, walking on or stopped"""
    def g(sw, cast):
        _light(sw)
        c, rnd = cast["client"], random.Random(seed)
        cw, sub = c["world"], sub_of(c["world"])
        put(c, 700.0, 2760.0, 26.0, -90.0)
        yield from wait(sw, 1.0)
        cmd(cw, "NetEmulation.PktLag %d" % lag, c["pc"])
        yield from wait(sw, 1.0)
        step, i, quiet, t0 = _stepper(c, sub), 0, 0.0, _GS.get_time_seconds(sw)
        while _GS.get_time_seconds(sw) - t0 < secs:
            step()
            yield
            if _GS.get_time_seconds(sw) < quiet or not hl(c).get_lit():
                continue
            stand, t, e = i % 2 == 0, _GS.get_time_seconds(sw), rnd.uniform(0, 0.2)
            while _GS.get_time_seconds(sw) - t < e:
                step()
                yield
            if stand:
                yield from wait(sw, 0.5)
            unreal.log("HL|%d|%s|%s|%.2f|%s" % (i, label(hl(c).get_lit()), label(hl(c).get_target()), hl(c).get_amount(), "stand" if stand else "walk"))
            yield from _press(c, sub, 0.35, None if stand else step)
            unreal.log("HLEND|%d|%s|%s|%.2f" % (i, c["own"].get_editor_property("is_grabbing"), label(hl(c).get_lit()), hl(c).get_amount()))
            i += 1
            quiet = _GS.get_time_seconds(sw) + 0.6
            yield from wait(sw, 0.3)
        cmd(cw, "NetEmulation.PktLag 0", c["pc"])
        yield from wait(sw, 0.3)
    session(g, 2, "hl_guest")


def hl_report(name):
    if name == "walk":
        rows = json.load(open(os.path.join(SCRIPTED, "hl_walk.json"), encoding="utf-8"))
        raw = sum(1 for a, b in zip(rows, rows[1:]) if a[4] != b[4])
        runs, start = [], 0
        for k in range(1, len(rows) + 1):
            if k == len(rows) or rows[k][1] != rows[start][1]:
                runs.append((rows[start][1], rows[k - 1][0] - rows[start][0]))
                start = k
        named = [r for r in runs if r[0]]
        print("walk: %d frames, target changes %d (raw selection %d), %d targets held, median %.2f s, under 0.1 s: %d; objects %d" % (
            len(rows), len(runs) - 1, raw, len(named), sorted(r[1] for r in named)[len(named) // 2], sum(1 for r in named if r[1] < 0.1), len({r[0] for r in named})))
        return
    log = open(os.path.join(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()), "Saved", "Logs", "CatVentures.log"), encoding="utf-8", errors="replace").read()
    log = log[log.rindex("HL|0|"):]
    same = none = other = unlit_took = unlit_none = carry = split = 0
    odd = []
    for m in re.finditer(r"HL\|(\d+)\|(.*?)\|(.*?)\|([\d.]+)\|(\w+)(.*?)HLEND\|\d+\|(\w+)\|(.*?)\|([\d.]+)", log, re.S):
        i, lit, tgt, _amt, how, body, held, lit2, amt2 = m.groups()
        took = re.search(r"Grab from the body — (.+?) bitten", body)
        took = took.group(1) if took else None
        split += lit != tgt
        if held == "True" and lit2 != "None" and float(amt2) > 0:
            carry += 1
        if tgt == "None":
            unlit_took += bool(took)
            unlit_none += not took
            if took:
                odd.append((i, how, tgt, took))
        elif took and tgt in took:
            same += 1
        elif took:
            other += 1
            odd.append((i, how, tgt, took))
        else:
            none += 1
            w = re.search(r"Grab from the body — (.+)", body)
            odd.append((i, how, tgt, w.group(1)[:120] if w else "no server line"))
    print("%s: lit and taken %d | lit, nothing taken %d | ANOTHER TAKEN %d | unlit, nothing %d | unlit, something taken %d | still lit while carrying %d | lit differs from target at the press %d" % (
        name, same, none, other, unlit_none, unlit_took, carry, split))
    for o in odd[:14]:
        print("  ", o)
