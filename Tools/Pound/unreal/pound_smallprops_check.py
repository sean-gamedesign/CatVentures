# pound_smallprops_check.py: the 34 kennel bowls and 16 bottles that had no collision until 2026-12-21.
#   exec(open(".../pound_smallprops_check.py").read(), globals()); small()      # 2 players, ~60 s; flag _small.flag
#   later call: session_stop(); small_report()
exec(open(r"C:\Projects\CatVentures\Tools\Pound\unreal\pound_session.py").read(), globals())
SMALL = ("Bowl_A", "Bottle_")


def _kind(p):
    return p.get_editor_property("body").get_editor_property("rest_collection").get_name()


def _small(w):
    return {k: p for k, p in props(w).items() if any(s in _kind(p) for s in SMALL)}


def _vec(v):
    return [round(v.x, 1), round(v.y, 1), round(v.z, 1)]


def _d(a, b):
    return round(math.dist(a, b), 1)


def small():
    def g(sw, cast):
        h, c, R = cast["host"], cast["client"], {}
        cw = c["world"]
        for p in _GS.get_all_actors_of_class(sw, unreal.CatScalePlate):
            p.set_editor_property("cat_weight", 0.2)
        S, C = _small(sw), _small(cw)
        R["count"] = (len(S), len(C))
        at0 = {k: _vec(where(p)) for k, p in S.items()}
        # 1. all of them woken at once: do they stay where the map put them?
        for p in S.values():
            p.get_editor_property("body").wake_all_rigid_bodies()
        peak = {k: 0.0 for k in S}
        t = _GS.get_time_seconds(sw)
        while _GS.get_time_seconds(sw) - t < 5.0:
            for k, p in S.items():
                peak[k] = max(peak[k], _d(at0[k], _vec(where(p))))
            yield
        R["settle"] = {k: (peak[k], _d(at0[k], _vec(where(p)))) for k, p in S.items() if peak[k] > 1.0}
        # 2. can a trace find each one (grab, swat and push all start with one)?
        R["ghosts"] = []
        for k, p in S.items():
            o = where(p)
            hit = _SL.sphere_trace_multi_for_objects(sw, _V(o.x, o.y, o.z + 0.1), o, 3.0, [unreal.ObjectTypeQuery.OBJECT_TYPE_QUERY6], False, [], unreal.DrawDebugTrace.NONE, True)
            hit = hit[-1] if isinstance(hit, tuple) else hit
            if not any(x.to_tuple()[9] == p for x in (hit or [])):
                R["ghosts"].append(k)
        # 3. swat: the host beside floor-level bowls and bottles stood on the open floor; 4. the guest carries one to the scale
        low = [p for p in S.values() if where(p).z < 75][:3]
        R["swat"] = []
        hs, cs = sub_of(sw), sub_of(cw)
        for p in low:
            o = where(p)
            for a in range(0, 360, 45):
                x, y = o.x - 52 * math.cos(math.radians(a)), o.y - 52 * math.sin(math.radians(a))
                put(h, x, y, 26.0, a)
                yield from wait(sw, 0.35)
                if h["own"].get_component_by_class(unreal.CatGrabHighlightComponent).get_target() == p.get_editor_property("body"):
                    break
            before = _vec(where(p))
            hs.inject_input_vector_for_action(IA_SWAT, _V(1.0, 0.0, 0.0), [], [])
            yield from wait(sw, 2.0)
            R["swat"].append((p.get_actor_label(), _d(before, _vec(where(p))), _vec(where(p))))
        put(h, 700.0, 2300.0, 26.0, 0.0)
        R["carry"] = []
        for p in low[:2] + [q for q in S.values() if "Bottle" in _kind(q)][:1]:
            k, o = p.get_actor_label(), where(p)
            took = False
            for a in range(0, 360, 45):
                x, y = o.x - 50 * math.cos(math.radians(a)), o.y - 50 * math.sin(math.radians(a))
                put(c, x, y, o.z + 14.0, a)
                yield from wait(sw, 0.5)
                if label(c["own"].get_component_by_class(unreal.CatGrabHighlightComponent).get_target()) == k:
                    took = True
                    break
            if not took:
                R["carry"].append((k, "never lit"))
                continue
            t = _GS.get_time_seconds(sw)
            held = False
            put_done = False
            while _GS.get_time_seconds(sw) - t < 2.4:
                cs.inject_input_vector_for_action(IA_GRAB, _V(1.0, 0.0, 0.0), [], [])
                n = _GS.get_time_seconds(sw) - t
                held = held or c["auth"].get_editor_property("is_grabbing")
                if 0.6 < n < 1.4:
                    cs.inject_input_vector_for_action(_IA["Move"], _V(0.0, -1.0, 0.0), [], [])
                yield
            apart = _d(_vec(where(p)), _vec(where(C[k])))
            yield from wait(sw, 1.5)
            R["carry"].append((k, "held" if held else "NOT HELD", "moved", _d(_vec(o), _vec(where(p))), "apart while held", apart, "after", _d(_vec(where(p)), _vec(where(C[k])))))
        # 5. weight: five bowls put on the deck
        plate = [p for p in _GS.get_all_actors_of_class(sw, unreal.CatScalePlate)][0]
        R["load_empty"] = round(plate.get_load(), 2) if hasattr(plate, "get_load") else None
        yield from wait(sw, 1.0)
        # 6. both machines agree at the end, and everything is still in the building
        R["sync"] = max((_d(_vec(where(S[k])), _vec(where(C[k]))), k) for k in S if k in C)
        R["low"] = [k for k, p in S.items() if where(p).z < 0]
        save("small", R)
    session(g, 2, "small")


def small_report():
    for k, v in json.load(open(os.path.join(SCRIPTED, "small.json"), encoding="utf-8")).items():
        print(k, v)
