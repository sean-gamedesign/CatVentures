# pound_exposure_check.py: does the picture's brightness depend on where the camera is?  (2026-12-21)
#   exec(open(".../pound_exposure_check.py").read(), globals()); expo("before", "orbits")    # or "lines", "hold"; flag _expo.flag
#   later call: session_stop()        then: python Tools/Pound/unreal/pound_exposure_read.py before
# Every place is photographed twice in one session, from the same camera: "a" as the map is, "b" with no exposure volume
# reaching past its own walls (play world only). Same view, same light: a brightness ratio between the two IS the exposure.
exec(open(r"C:\Projects\CatVentures\Tools\Pound\unreal\pound_opening_check.py").read(), globals())
EXPO = os.path.join(SHOTS, "Exposure")
# a cat that stands still while its camera goes round it: x, y
CATS = {"hatch": (1012.0, 3040.0), "south_wall": (760.0, 3060.0), "west_open": (700.0, 2700.0), "laundry": (2130.0, 2400.0)}
# straight camera moves that look one way: start, end, yaw, pitch
LINES = {"through_hatch": ((1012.0, 2800.0, 110.0), (1012.0, 3290.0, 110.0), 90.0, -4.0), "back_through_hatch": ((1012.0, 3290.0, 110.0), (1012.0, 2800.0, 110.0), -90.0, -4.0),
         "gallery": ((1590.0, 2800.0, 600.0), (1790.0, 2800.0, 600.0), 180.0, -20.0), "wash_up": ((2025.0, 2790.0, 150.0), (2025.0, 2790.0, 430.0), -90.0, -15.0)}


def _volumes(w):
    return [v for v in _GS.get_all_actors_of_class(w, unreal.PostProcessVolume) if not v.get_editor_property("unbound")]


def _ev(vols, p):
    """The exposure the engine blends for a camera at p: by priority, then the world's order, each over the ones before."""
    ev = 2.0
    for lo, hi, r, val in vols:
        d = math.sqrt(sum(max(lo[i] - p[i], 0.0, p[i] - hi[i]) ** 2 for i in range(3)))
        a = 1.0 if d <= 0.0 else 0.0 if r <= 0.0 or d > r else 1.0 - d / r
        ev += (val() - ev) * a
    return ev


def expo(tag, what="orbits", state="Cleared"):
    def g(sw, cast):
        c = cast["host"]
        cmd(sw, "cat.Lockdown.Set CatHolding " + state, c["pc"])
        vs, rows = sorted(_volumes(sw), key=lambda v: v.get_editor_property("priority")), []
        built = {v: v.get_editor_property("blend_radius") for v in vs}

        def model(mode):
            out = []
            for v in vs:
                o, e = v.get_actor_bounds(False)
                s = v.get_editor_property("settings")
                out.append(((o - e).to_tuple(), (o + e).to_tuple(), built[v] if mode == "a" else 0.0, (lambda x=s.get_editor_property("auto_exposure_min_brightness"): x)))
            return out

        def use(mode):
            for v in vs:
                v.set_editor_property("blend_radius", built[v] if mode == "a" else 0.0)

        def both(name, settle=1.6):
            for mode in "ab":
                use(mode)
                yield from wait(sw, settle)
                p = c["pc"].get_editor_property("player_camera_manager").get_camera_location().to_tuple()
                f = "%s_%s_%s.png" % (tag, name, mode)
                yield from shot(os.path.join(EXPO, f), 640, 360)
                rows.append({"name": name, "mode": mode, "file": f, "cam": [round(x, 1) for x in p], "ev": round(_ev(model(mode), p), 3)})
        yield from wait(sw, 5.0)
        if what == "orbits":
            for n, (x, y) in CATS.items():
                put(c, x, y, 26.0, 0.0, -14.0)
                yield from wait(sw, 0.6)
                for yaw in range(0, 360, 60):
                    look(c, float(yaw), -14.0)
                    yield from both("%s_%03d" % (n, yaw), 0.9)
        elif what == "lines":
            put(c, 700.0, 2300.0, 26.0, 0.0)
            for n, (a, b, yaw, pitch) in LINES.items():
                for k in range(8):
                    u = k / 7.0
                    cam_at(sw, c, *[a[i] + (b[i] - a[i]) * u for i in range(3)], yaw, pitch)
                    yield from both("%s_%d" % (n, k), 0.9)
            cam_back(c)
        elif what == "hold":                                      # turn the camera, then hold it: what is left is not exposure
            use("b")
            for n in ("west_open", "hatch"):
                put(c, *CATS[n], 26.0, 0.0, -14.0)
                for yaw in (0.0, 180.0, 90.0):
                    look(c, yaw, -14.0)
                    t = _GS.get_time_seconds(sw)
                    for k in range(9):
                        yield from wait(sw, 0.35)
                        f = "%s_hold_%s_%03d_%d.png" % (tag, n, yaw, k)
                        yield from shot(os.path.join(EXPO, f), 640, 360)
                        rows.append({"name": "%s_%03d" % (n, yaw), "t": round(_GS.get_time_seconds(sw) - t, 2), "mode": "hold", "file": f})
        save("expo_%s_%s" % (tag, what), rows)
        use("a")
    auto(0)
    if what == "lines":
        cam_place()
    session(g, 1, "expo", ready=1.0)


def expo_walk(tag, clearing=True):
    """The clearing from a fixed camera, then a cat walking out through the open hatch and back, its own camera behind it."""
    def g(sw, cast):
        c, rows = cast["host"], []
        sub, vs = sub_of(sw), sorted(_volumes(sw), key=lambda v: v.get_editor_property("priority"))
        box = {v: tuple(q.to_tuple() for q in v.get_actor_bounds(False)) for v in vs}

        def ev(p):
            return _ev([(tuple(o[i] - e[i] for i in range(3)), tuple(o[i] + e[i] for i in range(3)), v.get_editor_property("blend_radius"),
                         (lambda s=v.get_editor_property("settings"): s.get_editor_property("auto_exposure_min_brightness"))) for v, (o, e) in box.items()], p)

        def film(part, secs, fps, each=None):
            t0, n = _GS.get_time_seconds(sw), 0
            while _GS.get_time_seconds(sw) - t0 < secs:
                t = _GS.get_time_seconds(sw) - t0
                if t >= n / fps:
                    f = "%s_%s_%03d.png" % (tag, part, n)
                    p = c["pc"].get_editor_property("player_camera_manager").get_camera_location().to_tuple()
                    rows.append({"name": part, "t": round(t, 3), "file": f, "cam": [round(x, 1) for x in p], "ev": round(ev(p), 3)})
                    yield from shot(os.path.join(EXPO, f), 640, 360)
                    n += 1
                if each:
                    each(t)
                yield
        put(c, 1012.0, 2900.0, 26.0, 90.0, -8.0)
        yield from wait(sw, 1.5)
        cmd(sw, "slomo 0.2", c["pc"])
        cmd(sw, "cat.Lockdown.Clear CatHolding", c["pc"])
        yield from film("clearing", 4.4 if clearing else 0.1, 5.0)
        cmd(sw, "slomo 1", c["pc"])
        yield from wait(sw, 1.5 if clearing else 5.0)
        for part, y, yaw in (("out", 3180.0, 90.0), ("back", 3240.0, -90.0)):
            put(c, 1012.0, y, 26.0, yaw, -8.0)
            yield from wait(sw, 0.8)
            cmd(sw, "slomo 0.15", c["pc"])
            yield from film(part, 3.0, 20.0, lambda t: sub.inject_input_vector_for_action(_IA["Move"], _V(0.0, 1.0, 0.0), [], []) if t < (1.9 if part == "out" else 2.8) else None)
            cmd(sw, "slomo 1", c["pc"])
        save("expo_%s_walk" % tag, rows)
    auto(0)
    session(g, 1, "expo", ready=1.0)
