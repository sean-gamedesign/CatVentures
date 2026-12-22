# pound_highlight_light_check.py: does lighting an object change the room's brightness?  (2026-12-22)
#   exec(open(".../pound_highlight_light_check.py").read(), globals()); auto(0)
#   hll("tag", "turn" | "switch" | "read" | "clear" | "spots", states=None)   # "switch": two states a run. Flag Saved/Pound/Scripted/_hll_<tag>_<what>[_<states' initials>].flag
#   later call: session_stop()        last of all: auto(-1)
#   then: python Tools/Pound/unreal/pound_highlight_light_read.py tag
# The fault it guards against (Sean, 2026-12-22): PP_GrabHighlight redraws the whole picture, and it applied the exposure
# twice, so the room went darker whenever anything was lit. The camera stands still and the CAT turns: the exposure check
# turns only the camera and compares each view with itself, so it cannot see this.
# Pictures are the frames on screen ("shot"), not take_high_res_screenshot, which redraws at another size.
exec(open(r"C:\Projects\CatVentures\Tools\Pound\unreal\pound_opening_check.py").read(), globals())
HLL = r"C:\Projects\CatVentures\Saved\Pound\HighlightLight"
ALL = STATES = ("Operational", "PowerFailure", "Lockdown", "Cleared")
SPOT = (929.5, 2950.9, 183.15, -7.2)                          # Sean's own place: cat x, y, camera yaw, pitch


def hlc(c):
    return c["own"].get_component_by_class(unreal.CatGrabHighlightComponent)


def frame(sw, c, f):
    """The next frame on screen. Yields until the file is there."""
    f = f.replace("\\", "/")
    if os.path.exists(f):
        os.remove(f)
    cmd(sw, 'shot -nosuffix filename="%s"' % f, c["pc"])
    t = time.time()
    while not os.path.exists(f) and time.time() - t < 4.0:
        yield


def face(c, yaw, xy=None):
    p = c["own"].get_actor_location()
    c["own"].set_actor_location_and_rotation(_V(*(xy or (p.x, p.y)), p.z), unreal.Rotator(roll=0.0, pitch=0.0, yaw=yaw), False, True)


def still_beacons(sw):
    """The beams stop where they are (play world only), so that two pictures of Lockdown can be compared."""
    for a in all_of(sw, "CatAreaLight"):
        a.set_editor_property("turns_per_second", 0.0)


def no_solving(sw):
    for p in _GS.get_all_actors_of_class(sw, unreal.CatScalePlate):
        p.set_editor_property("cat_weight", 0.2)


def set_state(sw, c, s):
    cmd(sw, "cat.Lockdown.Set CatHolding " + s, c["pc"])
    cmd(sw, "cat.Lockdown.Set CatCorridor " + ("Lockdown" if s == "Cleared" else s), c["pc"])


def note(c, **k):
    h = hlc(c)
    return dict(k, lit=label(h.get_lit()), amount=round(h.get_amount(), 3), target=label(h.get_target()), t=round(_GS.get_time_seconds(c["world"]), 4))


def _spots(sw, c, rows, tag):
    """Places with two objects in reach, and what the sun strikes. For choosing the places below."""
    sun = unreal.MathLibrary.get_forward_vector(unreal.Rotator(roll=0.0, pitch=-25.0, yaw=-20.0))
    for x in range(480, 1780, 40):
        for y in range(2060, 3120, 40):
            if _SL.sphere_overlap_actors(sw, _V(x, y, 34.0), 16.0, [], None, [c["own"]]):
                continue
            seen = {}
            for yaw in range(0, 360, 15):
                face(c, float(yaw), (x, y))
                g = c["own"].find_grab_target()
                if g:
                    seen.setdefault(label(g), []).append(yaw)
            for n, ys in seen.items():
                rows.append({"x": x, "y": y, "prop": n, "yaws": ys, "of": len(seen)})
        yield
    lit = {}
    for n, p in props(sw).items():
        b, e = _SL.get_component_bounds(p.get_editor_property("body"))[:2]
        top = _V(b.x, b.y, b.z + e.z + 2.0)
        h = _SL.line_trace_multi(sw, top, _V(top.x - sun.x * 4000, top.y - sun.y * 4000, top.z - sun.z * 4000), unreal.TraceTypeQuery.TRACE_TYPE_QUERY1, False, [c["own"], p], unreal.DrawDebugTrace.NONE, True) or []
        lit[n] = [[round(v) for v in top.to_tuple()], [q.to_tuple()[9].get_actor_label() for q in h if q.to_tuple()[9]][:3]]
    save("hll_%s_sun" % tag, lit)


TWO = (1040.0, 2780.0, 215.0, -16.0)                          # a box and a towel in reach, one each side
BOX, TOWEL, NONE = 165.0, 260.0, 45.0
# readability: cat x, y, z, the way it faces, camera pitch
READ = {"shade_aisle_towel": (1720.0, 2620.0, 26.0, 150.0, -14.0),
        "sun_island_box": (905.0, 2590.0, 400.0, 80.0, -12.0), "sun_island_towel": (902.0, 2790.0, 170.0, -90.0, -14.0),
        "shade_rack_box": (560.0, 2825.0, 26.0, 180.0, 4.0), "open_box": (929.5, 2950.9, 26.0, 160.0, -8.0)}


def _turn(sw, c, rows, tag):
    """The camera still, the cat turning: every 20 degrees, without the line, then with it."""
    for s in STATES:
        set_state(sw, c, s)
        put(c, SPOT[0], SPOT[1], 26.0, SPOT[2], SPOT[3])
        yield from wait(sw, 4.0)
        for yaw in range(0, 360, 20):
            face(c, float(yaw))
            for on in (0, 1):                                  # side by side in time: after a power cut the bounced light settles for ~10 s
                cmd(sw, "cat.Grab.Highlight %d" % on, c["pc"])
                yield from wait(sw, 0.4 if on else 0.2)          # long enough for the line to be at full strength
                f = "%s_turn_%s_%d_%03d.png" % (tag, s, on, yaw)
                rows.append(note(c, state=s, on=on, yaw=yaw, file=f, part="turn", ref="%s_turn_%s_0_%03d.png" % (tag, s, yaw)))
                yield from frame(sw, c, os.path.join(HLL, f))


def _switch(sw, c, rows, tag):
    """On, from one object to the next, off: each fade at a twelfth of the speed. Then hopping at full speed."""
    for s in STATES:
        set_state(sw, c, s)
        put(c, TWO[0], TWO[1], 26.0, TWO[2], TWO[3])
        yield from wait(sw, 9.0 if s == "PowerFailure" else 4.0)
        ref = {}
        cmd(sw, "cat.Grab.Highlight 0", c["pc"])
        for n, yaw in (("box", BOX), ("towel", TOWEL), ("none", NONE)):
            face(c, yaw)
            yield from wait(sw, 0.3)
            ref[n] = "%s_switch_%s_ref_%s.png" % (tag, s, n)
            yield from frame(sw, c, os.path.join(HLL, ref[n]))
        cmd(sw, "cat.Grab.Highlight 1", c["pc"])
        k = 0
        yield from wait(sw, 0.2)
        cmd(sw, "slomo 0.08", c["pc"])
        for part, to, yaw, secs in (("up", "box", BOX, 0.14), ("across", "towel", TOWEL, 0.30), ("down", "none", NONE, 0.14)):
            face(c, yaw)
            t = _GS.get_time_seconds(sw)
            while _GS.get_time_seconds(sw) - t < secs:
                f = "%s_switch_%s_%03d.png" % (tag, s, k)
                rows.append(note(c, state=s, part=part, file=f, ref=ref[to]))
                yield from frame(sw, c, os.path.join(HLL, f))
                k += 1
                yield
        cmd(sw, "slomo 1", c["pc"])
        for j in range(24):
            n, yaw = (("box", BOX), ("towel", TOWEL), ("none", NONE))[(0, 1, 0, 1, 2, 1)[j % 6]]
            face(c, yaw)
            for _ in range((2, 6, 12)[j % 3]):
                yield
            f = "%s_switch_%s_%03d.png" % (tag, s, k)
            rows.append(note(c, state=s, part="hop", file=f, ref=ref[n]))
            yield from frame(sw, c, os.path.join(HLL, f))
            k += 1


def _read(sw, c, rows, tag):
    """The line in deep shade and in direct sun, to look at; and beside it the same picture without."""
    for s in STATES:
        set_state(sw, c, s)
        first = True
        for n, (x, y, z, yaw, pitch) in READ.items():
            put(c, x, y, z, yaw, pitch)
            yield from wait(sw, (9.0 if s in ("PowerFailure", "Cleared") else 4.0) if first else 0.7)   # the light settles slowly after these two
            first = False
            for on in (0, 1):
                cmd(sw, "cat.Grab.Highlight %d" % on, c["pc"])
                yield from wait(sw, 0.5)
                f = "%s_read_%s_%s_%d.png" % (tag, s, n, on)
                rows.append(note(c, state=s, place=n, on=on, part="read", file=f, ref="%s_read_%s_%s_0.png" % (tag, s, n), z=round(c["own"].get_actor_location().z)))
                yield from frame(sw, c, os.path.join(HLL, f))


def _clear(sw, c, rows, tag):
    """The three-second clearing, seen by a cat with something lit and by one without: the room must brighten alike."""
    area = [a for a in all_of(sw, "CatLockdownArea") if "Holding" in a.get_actor_label()][0]
    for on in (0, 1):
        set_state(sw, c, "Lockdown")
        put(c, SPOT[0], SPOT[1], 26.0, SPOT[2], SPOT[3])
        cmd(sw, "cat.Grab.Highlight %d" % on, c["pc"])
        face(c, 140.0)
        yield from wait(sw, 4.5)
        cmd(sw, "slomo 0.4", c["pc"])
        cmd(sw, "cat.Lockdown.Set CatHolding Cleared", c["pc"])
        t, k = _GS.get_time_seconds(sw), 0
        while _GS.get_time_seconds(sw) - t < 4.6:
            if _GS.get_time_seconds(sw) - t >= k * 0.1:
                f = "%s_clear_%d_%03d.png" % (tag, on, k)
                rows.append(note(c, on=on, part="clear", file=f, age=round(_GS.get_time_seconds(sw) - t, 3), ev=round(area.get_shown_exposure(), 3)))
                yield from frame(sw, c, os.path.join(HLL, f))
                k += 1
            yield
        cmd(sw, "slomo 1", c["pc"])


def hll(tag, what, states=None):
    """states: some of STATES, to keep one run under a minute. Each run has its own file; the reader joins them."""
    global STATES
    STATES, part = states or ALL, "_" + "".join(q[0] for q in states) if states else ""
    os.makedirs(HLL, exist_ok=True)

    def g(sw, cast):
        c, rows = cast["host"], []
        no_solving(sw)
        still_beacons(sw)
        put(c, SPOT[0], SPOT[1], 26.0, SPOT[2], SPOT[3])
        yield from wait(sw, 1.0)
        yield from {"spots": _spots, "turn": _turn, "switch": _switch, "read": _read, "clear": _clear}[what](sw, c, rows, tag)
        cmd(sw, "cat.Grab.Highlight 1", c["pc"])
        save("hll_%s_%s%s" % (tag, what, part), rows)
    session(g, 1, "hll_%s_%s%s" % (tag, what, part), ready=1.0)
