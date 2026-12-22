# pound_opening_check.py: the kennels, the opening, the beacons and the clearing - checked and filmed.  (2026-12-21)
#   exec(open(".../pound_opening_check.py").read(), globals()); film_opening()        # ... flag _opening_film.flag, then session_stop()
# Every check ends with a table in Saved/Pound/Scripted/<name>.json; frames go to Saved/Pound/CatHoldingPass/<folder>.
exec(open(r"C:\Projects\CatVentures\Tools\Pound\unreal\pound_session.py").read(), globals())
SHOTS = r"C:\Projects\CatVentures\Saved\Pound\CatHoldingPass"


def one(w, cls):
    a = _GS.get_all_actors_of_class(w, unreal.load_class(None, "/Script/CatVentures." + cls))
    return a[0] if a else None


def all_of(w, cls):
    return list(_GS.get_all_actors_of_class(w, unreal.load_class(None, "/Script/CatVentures." + cls)))


def shot(path, w=1280, h=720):
    """The host player's own view, as the game draws it. Yields until the file is there."""
    os.makedirs(os.path.dirname(path), exist_ok=True)
    if os.path.exists(path):
        os.remove(path)
    unreal.AutomationLibrary.take_high_res_screenshot(w, h, path)
    t = time.time()
    while not os.path.exists(path) and time.time() - t < 6.0:
        yield


def look(c, yaw, pitch):
    c["pc"].set_control_rotation(unreal.Rotator(roll=0.0, pitch=pitch, yaw=yaw))


def cam_at(sw, c, x, y, z, yaw, pitch, fov=80.0):
    """A fixed camera for the host player (the game's own view is given back by cam_back)."""
    cam = [a for a in _GS.get_all_actors_of_class(sw, unreal.CameraActor) if a.get_actor_label() == "CHK_Cam"][0]
    cam.set_actor_location_and_rotation(_V(x, y, z), unreal.Rotator(roll=0.0, pitch=pitch, yaw=yaw), False, True)
    cc = cam.camera_component
    cc.set_field_of_view(fov)
    cc.set_editor_property("constrain_aspect_ratio", False)
    c["pc"].set_view_target_with_blend(cam, 0.0)
    return cam


def cam_place():
    """Python cannot spawn into a play world: the camera stands in the editor's map while a check needs it. cam_remove() after."""
    eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    if not [a for a in eas.get_all_level_actors() if a.get_actor_label() == "CHK_Cam"]:
        a = eas.spawn_actor_from_class(unreal.CameraActor, _V(600.0, 2900.0, 300.0), unreal.Rotator())
        a.set_actor_label("CHK_Cam")


def cam_remove():
    eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    for a in eas.get_all_level_actors():
        if a.get_actor_label() == "CHK_Cam":
            eas.destroy_actor(a)
            _LES.save_current_level()


def auto(n):
    """cat.Opening.Auto: 0 = sessions start in the ordinary Lockdown; -1 = with the opening."""
    _SL.execute_console_command(None, "cat.Opening.Auto %d" % n)


def cam_back(c):
    c["pc"].set_view_target_with_blend(c["own"], 0.0)


def film_opening(folder="Opening", every=None):
    """Stills from the player's own camera through the whole opening."""
    def g(sw, cast):
        c = cast["host"]
        d = one(sw, "CatOpeningDirector")
        rows, last, t0 = [], None, _GS.get_time_seconds(sw)
        n = 0
        end = None
        while True:
            t = _GS.get_time_seconds(sw) - t0
            stage = str(d.get_stage())
            if stage != last:
                last = stage
                rows.append([round(t, 2), stage])
            look(c, 0.0 + 14.0 * math.sin(t * 0.5), -6.0)
            yield from shot(os.path.join(SHOTS, folder, "f%03d.png" % n), 960, 540)
            rows.append([round(t, 2), "f%03d" % n, [round(v) for v in c["own"].get_actor_location().to_tuple()]])
            n += 1
            yield from wait(sw, 0.8)
            if "DONE" in stage.upper():
                end = end or t
                if t - end > 6.0:
                    break
        save("opening_film", rows)
    session(g, 1, "opening_film", ready=1.0)


VIEWS = {"hall": (720.0, 2850.0, 250.0, -48.0, -8.0), "hall_se": (1480.0, 2160.0, 260.0, 128.0, -10.0), "beacon": (1080.0, 2190.0, 395.0, -124.0, 10.0), "beacon_c": (1640.0, 2330.0, 330.0, -60.0, 38.0), "opening": (640.0, 2700.0, 160.0, -60.0, -2.0), "strikes": (690.0, 2420.0, 130.0, 160.0, -4.0),
         "aisle": (1690.0, 3080.0, 160.0, -92.0, -4.0), "corridor": (560.0, 3265.0, 170.0, 0.0, -4.0), "store": (1850.0, 2960.0, 190.0, 25.0, -8.0),
         "quiet": (1020.0, 2830.0, 330.0, 155.0, -38.0), "bank": (900.0, 2420.0, 190.0, 178.0, -6.0)}


def stills(folder, states=("Operational", "PowerFailure", "Lockdown", "Cleared"), views=("hall", "hall_se", "aisle", "corridor"), sweep=0, released=True, size=(960, 540)):
    """The same places in every state; sweep = extra frames of each Lockdown view, a third of a second apart."""
    def g(sw, cast):
        c = cast["host"]
        put(c, 620.0, 2960.0, 26.0, -45.0)
        cmd(sw, "cat.Kennels.Release" if released else "cat.Kennels.Reset", c["pc"])
        for s in states:
            cmd(sw, "cat.Lockdown.Set CatHolding " + s, c["pc"])
            cmd(sw, "cat.Lockdown.Set CatCorridor " + ("Lockdown" if s == "Cleared" else s), c["pc"])
            yield from wait(sw, 4.0)
            for v in views:
                cam_at(sw, c, *VIEWS[v])
                yield from wait(sw, 0.8)
                yield from shot(os.path.join(SHOTS, folder, "%s_%s.png" % (v, s)), *size)
                for k in range(sweep if s == "Lockdown" else 0):
                    yield from wait(sw, 0.33)
                    yield from shot(os.path.join(SHOTS, folder, "%s_sweep%d.png" % (v, k)), *size)
        cam_back(c)
    auto(0)
    cam_place()
    session(g, 1, "stills", ready=1.0)


def kennels(seed=3, open_control=False, inside=True, outside=False, style=0):
    """The closed kennels hold a cat: from each start, every direction, jumping, climbing, sprinting - then nobody gets in
    from outside either; then the release with a cat leaning on the bars and one standing in a door's way."""
    def g(sw, cast):
        c, rng = cast["host"], random.Random(seed)
        one(sw, "CatOpeningDirector").set_editor_property("ordinary_seconds", 1000.0)      # the kennels stay shut for the check
        out = {"escapes": [], "intrusions": [], "tries": 0}
        doors = {d.get_actor_label(): d for d in all_of(sw, "CatKennelDoor")}
        sub = sub_of(c["world"])
        starts = sorted([(p.get_actor_location(), p.get_actor_rotation().yaw) for p in _GS.get_all_actors_of_class(sw, unreal.PlayerStart)], key=lambda q: q[0].y)
        cat = c["own"]

        def press(yaw, jump, secs):
            t = _GS.get_time_seconds(sw)
            look(c, yaw, -10.0)
            while _GS.get_time_seconds(sw) - t < secs:
                e = _GS.get_time_seconds(sw) - t
                sub.inject_input_vector_for_action(_IA["Move"], _V(0.0, 1.0, 0.0), [], [])
                if jump and (e % 0.45) < 0.25:
                    sub.inject_input_vector_for_action(_IA["Jump"], _V(1.0, 0.0, 0.0), [], [])
                yield

        def home(p):
            for n, d in doors.items():
                if d.is_inside(p):
                    return n
            return None
        if open_control:                                 # the same runs at open kennels: they must get in, or the check proves nothing
            cmd(sw, "cat.Kennels.Release", c["pc"])
            yield from wait(sw, 5.0)
        for k, (p, yaw) in enumerate(starts[:4] if inside else []):
            for a in range(0, 360, 45):
                yield from wait(sw, 0.45)
                put(c, p.x, p.y, p.z, yaw)
                yield from wait(sw, 0.12)
                out.setdefault("starts", []).append(home(cat.get_actor_location()))
                mine = home(cat.get_actor_location())
                yield from press(yaw + a, a % 90 == 0 or rng.random() < 0.5, 0.95)
                out["tries"] += 1
                now = home(cat.get_actor_location())
                if now != mine or mine is None:
                    out["escapes"].append([k, a, mine, now, [round(v) for v in cat.get_actor_location().to_tuple()]])
        if outside:
            for v, (dist, t0, t1) in (((0, (75.0, 0.30, 0.40)),), ((1, (95.0, 0.05, 0.45)),))[style]:      # a tap near the mouth | a held jump from further off
                for n, d in doors.items():
                    q, f, r = d.get_actor_location(), d.get_actor_right_vector(), d.get_actor_forward_vector()
                    o = q - r * 48.0 + f * dist
                    yaw = math.degrees(math.atan2(-f.y, -f.x))
                    yield from wait(sw, 0.45)            # a climb in progress would carry the cat on from where it was
                    put(c, o.x, o.y, 26.0, yaw)
                    look(c, yaw, -6.0)
                    yield from wait(sw, 0.05)
                    t, got = _GS.get_time_seconds(sw), None
                    while _GS.get_time_seconds(sw) - t < 1.3 and not got:
                        e = _GS.get_time_seconds(sw) - t
                        sub.inject_input_vector_for_action(_IA["Move"], _V(0.0, 1.0, 0.0), [], [])
                        if t0 <= e <= t1 or 0.75 < e < 0.85:
                            sub.inject_input_vector_for_action(_IA["Jump"], _V(1.0, 0.0, 0.0), [], [])
                        yield
                        got = home(cat.get_actor_location())
                    out["tries"] += 1
                    if got:
                        out["intrusions"].append([v, n, got, [round(v2) for v2 in cat.get_actor_location().to_tuple()], round(_GS.get_time_seconds(sw) - t, 2)])
                    else:
                        out.setdefault("ended", []).append([v, n, [round(v2) for v2 in (cat.get_actor_location() - q).to_tuple()]])
        save("kennels_open" if open_control else "kennels", out)
    auto(1)
    session(g, 1, "kennels", ready=0.5)


def swing():
    """The release itself: a cat leaning on its own bars, a cat standing in a door's way, the props near the doors, the bowls
    in the kennels; then the reset, with a cat in the way again."""
    def g(sw, cast):
        c, h = cast["host"], cast["client"]
        one(sw, "CatOpeningDirector").set_editor_property("ordinary_seconds", 1000.0)
        doors = {d.get_actor_label(): d for d in all_of(sw, "CatKennelDoor")}
        P = props(sw)
        out = {"bowls_z": {}, "track": [], "moved": {}, "throw": 0.0}
        yield from wait(sw, 1.5)
        for n, p in P.items():
            if n.startswith("K") and "Bowl" in n:
                door = doors[n.rsplit("_", 1)[0] + "_Door"]
                b = _SL.get_component_bounds(p.get_editor_property("body"))
                out["bowls_z"][n] = round(b[0].z - b[1].z - (door.get_actor_location().z - 8.025 + 7.5), 2)
        # the host's cat leans on the bars of the kennel it woke in; the guest stands where a floor-level door will swing
        mine = [d for d in doors.values() if d.is_inside(c["own"].get_actor_location())][0]
        way = doors["KIslWA_c0_t0_Door"]
        q, f, r = way.get_actor_location(), way.get_actor_right_vector(), way.get_actor_forward_vector()
        s = q - r * 45.0 + f * 42.0
        put(h, s.x, s.y, 26.0, 0.0)
        look(c, c["own"].get_actor_rotation().yaw, -8.0)
        t = _GS.get_time_seconds(sw)
        sub = sub_of(c["world"])
        while _GS.get_time_seconds(sw) - t < 1.0:
            sub.inject_input_vector_for_action(_IA["Move"], _V(0.0, 1.0, 0.0), [], [])
            yield
        before = {n: where(p) for n, p in P.items()}
        lean, stand = c["own"].get_actor_location(), h["auth"].get_actor_location()
        guest_way = {d.get_actor_label(): d for d in all_of(h["world"], "CatKennelDoor")}["KIslWA_c0_t0_Door"]
        cmd(sw, "cat.Kennels.Release", c["pc"])
        t, last, prev = _GS.get_time_seconds(sw), -1.0, dict(before)
        while True:
            e = _GS.get_time_seconds(sw) - t
            if e > 9.0:
                break
            if e - last >= 0.1:
                now = {n: where(p) for n, p in P.items()}
                if last > 0:
                    v = max((now[n].distance(prev[n]) / (e - last), n) for n in now)
                    if v[0] > out["throw"]:
                        out["throw"], out["throw_who"] = round(v[0], 1), v[1]
                prev, last = now, e
                out["track"].append([round(e, 2), round(mine.get_angle(), 1), round(way.get_angle(), 1), way.is_waiting(), round(guest_way.get_angle(), 1),
                                     round(c["own"].get_actor_location().distance(lean), 1), round(h["auth"].get_actor_location().distance(stand), 1)])
            if 5.0 < e < 5.2:                            # the guest walks off
                put(h, 1000.0, 2700.0, 26.0, 90.0)
            yield
        out["moved"] = {n: round(where(p).distance(before[n]), 1) for n, p in P.items() if where(p).distance(before[n]) > 1.5}
        out["open"] = sum(1 for d in doors.values() if abs(d.get_angle() - d.get_editor_property("open_angle")) < 0.5)
        # shut them again with the guest in the mouth of the same kennel
        s = q - r * 48.0 - f * 4.0
        put(h, s.x, s.y, 56.0, 0.0)
        yield from wait(sw, 0.6)
        cmd(sw, "cat.Kennels.Reset", c["pc"])
        yield from wait(sw, 2.5)
        out["reset_waiting"] = [round(way.get_angle(), 1), way.is_waiting(), sum(1 for d in doors.values() if d.get_angle() < 0.1)]
        put(h, 1000.0, 2700.0, 26.0, 90.0)
        yield from wait(sw, 1.5)
        out["reset_after"] = [round(way.get_angle(), 1), sum(1 for d in doors.values() if d.get_angle() < 0.1)]
        save("swing", out)
    auto(1)
    session(g, 2, "swing", ready=1.5)


def probe():
    def g(sw, cast):
        c = cast["host"]
        out = []
        sub = sub_of(c["world"])
        for n in ("KIslWA_c0_t0_Door", "KIslWA_c0_t1_Door", "KNorthB_c0_t0_Door"):
            d = {x.get_actor_label(): x for x in all_of(sw, "CatKennelDoor")}[n]
            q, f, r = d.get_actor_location(), d.get_actor_right_vector(), d.get_actor_forward_vector()
            o = q - r * 48.0 + f * 70.0
            yaw = math.degrees(math.atan2(-f.y, -f.x))
            put(c, o.x, o.y, 26.0, yaw)
            t, k = _GS.get_time_seconds(sw), 0
            while _GS.get_time_seconds(sw) - t < 1.6:
                e = _GS.get_time_seconds(sw) - t
                sub.inject_input_vector_for_action(_IA["Move"], _V(0.0, 1.0, 0.0), [], [])
                if (e % 0.45) < 0.25:
                    sub.inject_input_vector_for_action(_IA["Jump"], _V(1.0, 0.0, 0.0), [], [])
                k += 1
                if k % 12 == 0:
                    p = c["own"].get_actor_location()
                    out.append([n, round(e, 2), [round(v) for v in (p - q).to_tuple()], d.is_inside(p)])
                yield
        save("probe", out)
    auto(0)
    session(g, 1, "probe", ready=1.0)


def _snap(w):
    """What one machine shows."""
    ds = all_of(w, "CatKennelDoor")
    ar = {str(a.get_editor_property("area_name")): str(a.get_lockdown_state()).split(".")[-1].split(":")[0] for a in all_of(w, "CatLockdownArea")}
    return {"hold": ar.get("CatHolding"), "corr": ar.get("CatCorridor"), "open": sum(1 for d in ds if d.get_angle() > 60.0), "shut": sum(1 for d in ds if d.get_angle() < 0.1),
            "lit": sum(1 for a in all_of(w, "CatAreaLight") if a.get_editor_property("light").is_visible())}


PORT = 17777                                      # the editor's own listen port for play sessions


def _slot(w):
    """The play world's number: 0 the host, 1.. the clients (kept through a disconnect)."""
    p = w.get_path_name()
    return int(p.split("UEDPIE_")[1].split("_")[0]) if "UEDPIE_" in p else -1


def _pair(sw, w):
    """(own cat, server's copy) for the play world w, or None while it has none."""
    own = _GS.get_player_pawn(w, 0)
    if not own or not own.get_editor_property("player_state"):
        return None
    pid = own.get_editor_property("player_state").get_editor_property("player_id")
    for p in _GS.get_all_actors_of_class(sw, unreal.CatBase):
        ps = p.get_editor_property("player_state")
        if ps and ps.get_editor_property("player_id") == pid:
            return own, p
    return None


def opening_mp(players=4, plan=None):
    """The opening with everyone there; then players who leave and come back at each stage. plan: [(at s, player no, "out"|"in")]."""
    plan = plan or [(2.0, 3, "out"), (4.0, 3, "in"), (9.0, 2, "out"), (14.2, 2, "in"), (15.0, 1, "out"), (19.0, 1, "in"), (32.0, 3, "out"), (34.0, 3, "in")]

    def g(sw, cast):
        order = [cast[k] for k in ("host", "client", "client2", "client3")[:players]]
        ws = [c["world"] for c in order]
        doors = all_of(sw, "CatKennelDoor")
        rows, todo, t0, last = [], list(plan), _GS.get_time_seconds(sw), -1.0
        director = one(sw, "CatOpeningDirector")
        while True:
            t = _GS.get_time_seconds(sw) - t0
            if t > (max(p[0] for p in plan) if plan else 26.0) + 5.0:
                break
            while todo and t >= todo[0][0]:
                _, n, what = todo.pop(0)
                w = [x for x in unreal.EditorLevelLibrary.get_pie_worlds(False)]
                cw = [x for x in w if x not in (sw,) and _slot(x) == n]
                pc = _GS.get_player_controller(cw[0], 0) if cw else None
                cmd(cw[0], "disconnect" if what == "out" else "open 127.0.0.1:%d" % PORT, pc)
                rows.append(["net", round(t, 2), n, what])
            if t - last >= 0.5:
                last = t
                row = {"t": round(t, 2), "stage": str(director.get_stage()).split(".")[-1].split(":")[0], "m": {}, "cats": {}}
                for w in unreal.EditorLevelLibrary.get_pie_worlds(False):
                    if "Pound_Facility" not in w.get_name():
                        continue
                    n = _slot(w)
                    row["m"][n] = _snap(w)
                    pr = _pair(sw, w)
                    if pr:
                        p, q = pr[0].get_actor_location(), pr[1].get_actor_location()
                        row["cats"][n] = [next((d.get_actor_label()[:-5] for d in doors if d.is_inside(q)), None), round(p.distance(q), 1), [round(v) for v in q.to_tuple()]]
                rows.append(row)
            yield
        save("opening_mp", rows)
    auto(1)
    session(g, players, "opening_mp", ready=0.5)


def opening_mp_report():
    last = None
    for r in json.load(open(os.path.join(SCRIPTED, "opening_mp.json"), encoding="utf-8")):
        if isinstance(r, list):
            print(r)
            continue
        key = json.dumps([r["stage"], r["m"], {k: v[0] for k, v in r["cats"].items()}])
        if key != last:
            print(r["t"], r["stage"], {k: (v["hold"][:5], v["corr"][:5], v["open"], v["shut"], v["lit"]) for k, v in r["m"].items()}, r["cats"])
        last = key


def tools():
    """The debug commands, and the restored bowls and bottles: swat, carry to the scale, weigh, late join, the way home."""
    def g(sw, cast):
        c, h = cast["host"], cast["client"]
        out, P = {}, props(sw)
        home0 = {n: where(p) for n, p in P.items()}
        sub = sub_of(c["world"])
        plate = one(sw, "CatScalePlate")
        doors = {d.get_actor_label(): d for d in all_of(sw, "CatKennelDoor")}
        gate = [x for x in all_of(sw, "CatSashGate") if x.get_editor_property("plate")][0]
        d = one(sw, "CatOpeningDirector")

        def tap(ia, secs=0.12):
            t = _GS.get_time_seconds(sw)
            while _GS.get_time_seconds(sw) - t < secs:
                sub.inject_input_vector_for_action(ia, _V(1.0, 0.0, 0.0), [], [])
                yield

        def at(n, dist=34.0, side=0.0):
            p = where(P[n])
            a = math.radians(side)
            put(c, p.x - dist * math.cos(a), p.y - dist * math.sin(a), 26.0, side, -20.0)
        # 1. swat: a bowl on open floor beside a bucket on open floor
        for n, side in (("North_bowl_b", -90.0), ("North_bucket", -90.0)):
            b = where(P[n])
            at(n, 28.0, side)
            yield from wait(sw, 0.5)
            yield from tap(IA_SWAT)
            yield from wait(sw, 1.6)
            out["swat_" + n] = round(where(P[n]).distance(b), 1)
        yield from wait(sw, 18.0)                            # asleep again: a reset must bring sleepers home too
        # 2. carry a bowl to the scale and let go; the plate reads its weight
        n = "North_bowl_b"
        l0 = plate.get_editor_property("load")
        at(n, 40.0, -90.0)
        yield from wait(sw, 0.5)
        yield from tap(IA_GRAB, 0.5)
        spot = c["own"].get_actor_location()
        for k in range(1, 26):                              # held all the way, in short steps
            u = k / 25.0
            put(c, spot.x + (1277.0 - spot.x) * u, spot.y + (2935.0 - spot.y) * u, 130.0 if u < 0.96 else 38.0, 90.0)
            yield from tap(IA_GRAB, 0.1)
        yield from tap(IA_GRAB, 0.8)
        out["carried"] = bool(c["own"].get_editor_property("is_grabbing"))
        yield from wait(sw, 0.5)
        put(c, 1000.0, 2700.0, 26.0, 90.0)
        yield from wait(sw, 1.5)
        q = where(P[n])
        out["weigh"] = [round(l0, 3), round(plate.get_editor_property("load"), 3), P[n].get_editor_property("weight"), [round(v) for v in q.to_tuple()]]
        # 3. a guest leaves and comes back: the moved bowl is where it is
        cw = [x for x in unreal.EditorLevelLibrary.get_pie_worlds(False) if _slot(x) == 1][0]
        cmd(cw, "disconnect", _GS.get_player_controller(cw, 0))
        yield from wait(sw, 1.5)
        cw = [x for x in unreal.EditorLevelLibrary.get_pie_worlds(False) if _slot(x) == 1][0]
        cmd(cw, "open 127.0.0.1:%d" % PORT, _GS.get_player_controller(cw, 0))
        yield from wait(sw, 6.0)
        cw = [x for x in unreal.EditorLevelLibrary.get_pie_worlds(False) if _slot(x) == 1][0]
        Q = props(cw)
        off = sorted(((round(where(Q[m]).distance(where(P[m])), 1), m) for m in P if m in Q), reverse=True)
        out["late_join"] = {"props": len(Q), "worst": off[:3], "moved_bowl": round(where(Q[n]).distance(where(P[n])), 1)}
        # 4. the puzzle reset brings everything home, on both machines
        cmd(sw, "cat.Lockdown.Clear CatHolding", c["pc"])
        yield from wait(sw, 3.5)
        out["cleared"] = [_snap(sw)["hold"], round(gate.get_editor_property("height"), 1)]
        cmd(sw, "cat.Puzzle.Reset", c["pc"])
        yield from wait(sw, 4.0)
        far = sorted(((round(where(P[m]).distance(home0[m]), 1), m) for m in P), reverse=True)
        far2 = sorted(((round(where(Q[m]).distance(home0[m]), 1), m) for m in P), reverse=True)
        out["puzzle_reset"] = [_snap(sw)["hold"], far[:3], far2[:3], round(plate.get_editor_property("load"), 3), _snap(sw)["open"]]
        # 5. shutting the kennels with a cat in a mouth
        way = doors["KIslWA_c0_t0_Door"]
        w, f, r = way.get_actor_location(), way.get_actor_right_vector(), way.get_actor_forward_vector()
        s = w - r * 48.0 + f * 2.0
        put(c, s.x, s.y, w.z + 30.0, 0.0)
        yield from wait(sw, 0.5)
        cmd(sw, "cat.Kennels.Reset", c["pc"])
        yield from wait(sw, 2.0)
        out["shut_waits"] = [round(way.get_angle(), 1), way.is_waiting(), _snap(sw)["shut"], [round(v) for v in (c["own"].get_actor_location() - w).to_tuple()]]
        put(c, 1000.0, 2700.0, 26.0, 90.0)
        yield from wait(sw, 1.5)
        out["shut_after"] = _snap(sw)["shut"]
        # 6. replay, then skip
        cmd(sw, "cat.Opening.Play", c["pc"])
        yield from wait(sw, 1.2)
        out["replay"] = [str(d.get_stage()), _snap(sw), _snap(cw), [next((x for x, y in doors.items() if y.is_inside(p.get_actor_location())), None) for p in _GS.get_all_actors_of_class(sw, unreal.CatBase)]]
        cmd(sw, "cat.Opening.Skip", c["pc"])
        yield from wait(sw, 1.0)
        out["skip"] = [str(d.get_stage()), _snap(sw), _snap(cw)]
        save("tools", out)
    auto(0)
    session(g, 2, "tools", ready=2.5)


def faults():
    """What a sleeping prop reports when it is sent home; a door shutting on a cat in its mouth; swats by distance."""
    def g(sw, cast):
        c, out, P = cast["host"], {"swat": [], "door": [], "home": []}, props(sw)
        sub = sub_of(sw)
        way = {d.get_actor_label(): d for d in all_of(sw, "CatKennelDoor")}["KIslWA_c0_t0_Door"]
        w, f, r = way.get_actor_location(), way.get_actor_right_vector(), way.get_actor_forward_vector()
        for deep in (2.0, 25.0, -8.0):
            cmd(sw, "cat.Kennels.Release", c["pc"])
            yield from wait(sw, 3.5)
            s = w - r * 48.0 + f * deep
            put(c, s.x, s.y, w.z + 30.0, 0.0)
            yield from wait(sw, 0.5)
            row = [deep, round(way.get_angle(), 1), way.is_waiting()]
            cmd(sw, "cat.Kennels.Reset", c["pc"])
            for _ in range(14):
                yield from wait(sw, 0.1)
                p = c["own"].get_actor_location() - w
                row.append([round(way.get_angle(), 1), way.is_waiting(), round(p.dot(f), 1), round(p.dot(r), 1), round(p.z, 1)])
            out["door"].append(row)
            put(c, 1000.0, 2700.0, 26.0, 90.0)
            yield from wait(sw, 0.8)
        for n, side in (("North_bowl_b", -90.0), ("North_bucket", -90.0)):
            for dist in (28.0,):
                b, a = where(P[n]), math.radians(side)
                put(c, b.x - dist * math.cos(a), b.y - dist * math.sin(a), 26.0, side, -20.0)
                yield from wait(sw, 0.6)
                b, low = where(P[n]), 999.0
                gap = round(c["own"].get_actor_location().distance(b), 1)
                sub.inject_input_vector_for_action(IA_SWAT, _V(1.0, 0.0, 0.0), [], [])
                t = _GS.get_time_seconds(sw)
                while _GS.get_time_seconds(sw) - t < 1.2:
                    m = c["own"].get_editor_property("mesh")
                    low = min(low, *(m.get_socket_location(s).z for s in m.get_all_socket_names() if "hand" in str(s).lower() or "paw" in str(s).lower()), 999.0)
                    yield
                out["swat"].append([n, dist, gap, round(where(P[n]).distance(b), 1), round(low, 1)])
        yield from wait(sw, 20.0)                            # long enough to fall asleep
        cmd(sw, "cat.Puzzle.Reset", c["pc"])
        for k in range(8):
            yield from wait(sw, 0.4)
            for n in ("North_bowl_b", "North_bucket"):
                b = P[n].get_editor_property("body")
                out["home"].append([k, n, b.is_simulating_physics(), round(b.get_physics_linear_velocity().length(), 2), [round(v) for v in where(P[n]).to_tuple()]])
        save("faults", out)
    auto(0)
    session(g, 1, "faults", ready=1.0)

VIEWS.update({"b_hall_s": (1100.0, 2850.0, 330.0, 90.0, 12.0), "b_hall_n": (1125.0, 2320.0, 300.0, -90.0, 16.0), "b_hall_e": (1230.0, 2475.0, 300.0, 0.0, 12.0),
              "gate": (1010.0, 2790.0, 130.0, 88.0, -2.0), "scale": (1010.0, 2780.0, 120.0, 40.0, -10.0)})


def whole(players=1, film=0.0, folder="Whole"):
    """The whole encounter with real input, from a shut kennel to the cleared hatch, out to the corridor and back.
    One cat: the big box and itself on the scale. More: two cats on the scale. film = seconds between frames (it slows the play)."""
    def g(sw, cast):
        order = [cast[k] for k in ("host", "client", "client2", "client3")[:players]]
        subs = [sub_of(c["world"]) for c in order]
        doors = all_of(sw, "CatKennelDoor")
        gates = [[x for x in all_of(c["world"], "CatSashGate") if x.get_editor_property("plate")][0] for c in order]
        plate, d = one(sw, "CatScalePlate"), one(sw, "CatOpeningDirector")
        t0, ev, track, said = _GS.get_time_seconds(sw), [], [], {}
        now = lambda: round(_GS.get_time_seconds(sw) - t0, 2)

        def note(key, val):
            if said.get(key) != val:
                said[key] = val
                ev.append([now(), key, val])

        def go(i, pts, near=30.0, sprint=False, secs=14.0):
            c, k, t, held, last = order[i], 0, _GS.get_time_seconds(sw), 0.0, None
            while k < len(pts) and _GS.get_time_seconds(sw) - t < secs:
                p = c["own"].get_actor_location()
                x, y = pts[k]
                if math.hypot(x - p.x, y - p.y) < near:
                    k += 1
                    continue
                yaw = math.degrees(math.atan2(y - p.y, x - p.x))
                look(c, yaw, -12.0)
                subs[i].inject_input_vector_for_action(_IA["Move"], _V(0.0, 1.0, 0.0), [], [])
                if sprint:
                    subs[i].inject_input_vector_for_action(_IA["Sprint"], _V(1.0, 0.0, 0.0), [], [])
                e = _GS.get_time_seconds(sw)
                if last and p.distance(last[1]) < 6.0 and e - last[0] > 0.8:      # stuck on something: over it
                    note("cat%d stuck" % i, [round(v) for v in p.to_tuple()])
                    held = e + 0.15
                    last = None
                elif not last or p.distance(last[1]) >= 6.0:
                    last = (e, p)
                if e < held:
                    subs[i].inject_input_vector_for_action(_IA["Jump"], _V(1.0, 0.0, 0.0), [], [])
                yield
            note("cat%d arrived" % i, k == len(pts))

        def hold(i, ia, secs, walk=None):
            t = _GS.get_time_seconds(sw)
            while _GS.get_time_seconds(sw) - t < secs:
                subs[i].inject_input_vector_for_action(ia, _V(1.0, 0.0, 0.0), [], [])
                if walk is not None:
                    look(order[i], walk, -12.0)
                    subs[i].inject_input_vector_for_action(_IA["Move"], _V(0.0, 1.0, 0.0), [], [])
                yield

        def pause(i, secs):
            t = _GS.get_time_seconds(sw)
            while _GS.get_time_seconds(sw) - t < secs:
                yield

        def until(test, secs=40.0):
            t = _GS.get_time_seconds(sw)
            while not test() and _GS.get_time_seconds(sw) - t < secs:
                yield

        def act(i):
            c = order[i]
            t = _GS.get_time_seconds(sw)
            k = 0
            while not str(d.get_stage()).endswith("DONE: 4>") and "DONE" not in str(d.get_stage()):      # walking at the bars, meowing
                k += 1
                look(c, 25.0 * math.sin((_GS.get_time_seconds(sw) - t) * 0.6), -4.0)
                if k % 260 < 40:
                    subs[i].inject_input_vector_for_action(_IA["Move"], _V(0.0, 0.5, 0.0), [], [])
                if k % 400 == 390:
                    subs[i].inject_input_vector_for_action(IA_MEOW, _V(1.0, 0.0, 0.0), [], [])
                yield
            yield from pause(i, 2.2 + 0.5 * i)
            y = c["own"].get_actor_location().y
            yield from go(i, [(690.0, y)])
            here = c["own"].get_actor_location()
            aim = (1290.0, 2790.0) if players == 1 else (1330.0, 2935.0)
            path = floor_path(sw, (here.x, here.y), aim, r=22.0)
            note("cat%d route" % i, path is not None)
            yield from go(i, path or [], near=20.0, secs=22.0)
            if players == 1:
                yield from go(i, [(1276.0, 2800.0)], near=14.0)
                look(c, -90.0, -12.0)
                put(c, 1276.0, 2815.0, 24.2, -90.0)                  # the exact place of the approved box check
                yield from pause(i, 0.5)
                yield from hold(i, IA_GRAB, 0.7)
                yield from hold(i, IA_GRAB, 1.9, walk=90.0)
            else:
                yield from go(i, [(1262.0 + 34.0 * (i % 2), 2935.0 + 30.0 * (i // 2))], near=16.0)
            yield from until(lambda: gates[0].get_editor_property("latch_time") >= 0.0, 12.0)
            yield from pause(i, 3.6)
            yield from go(i, [(1250.0, 2975.0), (1130.0, 3003.0), (1012.5, 3065.0), (1012.5, 3265.0), (1420.0 - 60.0 * i, 3270.0)])
            yield from pause(i, 1.0)
            yield from go(i, [(1012.5, 3265.0), (1012.5, 3060.0), (1010.0 - 40.0 * i, 2990.0)])
            yield from pause(i, 1.0)

        runs, n, shot_at = [act(i) for i in range(players)], 0, 0.0
        while any(r is not None for r in runs) and now() < 85.0:
            for i, r in enumerate(runs):
                if r is not None:
                    try:
                        next(r)
                    except StopIteration:
                        runs[i] = None
            note("stage", str(d.get_stage()).split(".")[-1].split(":")[0])
            for i, c in enumerate(order):
                p = c["auth"].get_actor_location()
                note("cat%d kennel" % i, next((x.get_actor_label()[:-5] for x in doors if x.is_inside(p)), None))
                note("cat%d side" % i, "corridor" if p.y > 3150.0 else "hall")
                note("m%d hatch" % i, "caught" if gates[i].get_editor_property("latch_time") >= 0.0 else "free")
                note("m%d open" % i, gates[i].get_editor_property("height") >= 134.9)
                note("m%d hall" % i, _hold_of(c["world"], "CatHolding"))
                note("m%d corridor" % i, _hold_of(c["world"], "CatCorridor"))
            if film and now() - shot_at >= film and now() > 20.0:
                shot_at = now()
                yield from shot(os.path.join(SHOTS, folder, "f%03d.png" % n), 960, 540)
                n += 1
            track.append([now()] + [[round(v) for v in c["own"].get_actor_location().to_tuple()] for c in order])
            yield
        note("end", True)
        save("whole%d" % players, {"events": ev, "track": track[::15]})
    auto(1)
    session(g, players, "whole%d" % players, ready=0.5)


def _hold_of(w, name):
    for a in all_of(w, "CatLockdownArea"):
        if str(a.get_editor_property("area_name")) == name:
            return str(a.get_lockdown_state()).split(".")[-1].split(":")[0]


def floor_path(w, a, b, S=15, r=16.0, tight=None):
    """A walkable floor route a -> b through the level as it stands (open doors, props), or None."""
    import heapq
    T = [unreal.ObjectTypeQuery.ECC_WORLD_STATIC, unreal.ObjectTypeQuery.ECC_WORLD_DYNAMIC, unreal.ObjectTypeQuery.ECC_DESTRUCTIBLE]
    free = {}

    def ok(k):
        if k not in free:
            x, y = k[0] * S, k[1] * S
            free[k] = 470 < x < 1790 and 2040 < y < 3380 and not _SL.sphere_overlap_actors(w, _V(x, y, 30.0), r, T, None, [])
        return free[k]
    A, B = [(round(p[0] / S), round(p[1] / S)) for p in (a, b)]
    q, g, par = [(0, 0, A)], {A: 0}, {}
    while q:
        _, c, n = heapq.heappop(q)
        if math.dist(n, B) <= 2:
            p = [n]
            while n in par:
                n = par[n]
                p.append(n)
            p = p[::-1]
            return [(x * S, y * S) for i, (x, y) in enumerate(p) if i in (0, len(p) - 1) or (p[i][0] - p[i - 1][0], p[i][1] - p[i - 1][1]) != (p[i + 1][0] - p[i][0], p[i + 1][1] - p[i][1])]
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                m = (n[0] + dx, n[1] + dy)
                if m != n and ok(m):
                    k = c + math.hypot(dx, dy)
                    if k < g.get(m, 1e9):
                        g[m], par[m] = k, n
                        heapq.heappush(q, (k + math.dist(m, B), k, m))
    return None


def routes():
    def g(sw, cast):
        put(cast["host"], 1700.0, 2100.0, 26.0, 0.0)
        cmd(sw, "cat.Kennels.Release", cast["host"]["pc"])
        yield from wait(sw, 6.0)
        spots = {"start_tall": (690, 2294), "start_low": (690, 2600), "scale": (1330, 2935), "box": (1277, 2790), "hatch": (1012, 3060), "north": (1010, 2160), "aisle": (1690, 2700), "quiet": (700, 2950)}
        out = {}
        for n, b in spots.items():
            for r in (16.0, 22.0):
                p = floor_path(sw, spots["start_tall"], b, r=r)
                out["%s_%d" % (n, r)] = p and [round(sum(math.dist(p[i], p[i + 1]) for i in range(len(p) - 1))), p]
                yield
        save("routes", out)
    auto(0)
    session(g, 1, "routes", ready=1.0)


def clip(name):
    """Frames for one motion clip, 12 to a second of play, with time slowed so that none is missed: release | beacons | clear | highlight."""
    def g(sw, cast):
        c = cast["host"]
        sub = sub_of(sw)
        folder = "Clip_" + name
        FPS = 12.0

        def film(secs, each=None):
            t0, n = _GS.get_time_seconds(sw), 0
            while _GS.get_time_seconds(sw) - t0 < secs:
                if _GS.get_time_seconds(sw) - t0 >= n / FPS:
                    yield from shot(os.path.join(SHOTS, folder, "f%03d.png" % n), 800, 450)
                    n += 1
                if each:
                    each(_GS.get_time_seconds(sw) - t0)
                yield
        if name == "release":
            put(c, 640.0, 2900.0, 26.0, -60.0, -6.0)
            cmd(sw, "cat.Kennels.Reset", c["pc"])
            yield from wait(sw, 3.0)
            cam_at(sw, c, 905.0, 2420.0, 200.0, 176.0, -7.0, 88.0)
            cmd(sw, "slomo 0.2", c["pc"])
            yield from wait(sw, 0.2)
            cmd(sw, "cat.Kennels.Release", c["pc"])
            yield from film(4.0)
        elif name == "beacons":
            cam_at(sw, c, *VIEWS["hall_se"])
            yield from wait(sw, 1.0)
            cmd(sw, "slomo 0.2", c["pc"])
            yield from film(5.0)
        elif name in ("clear", "winddown"):
            cmd(sw, "cat.Kennels.Release", c["pc"])
            put(c, 1130.0, 2960.0, 26.0, 160.0, -4.0)
            yield from wait(sw, 3.5)
            cam_at(sw, c, *((1010.0, 2800.0, 185.0, 84.0, -5.0, 88.0) if name == "clear" else VIEWS["hall_se"]))
            cmd(sw, "slomo 0.2", c["pc"])
            yield from wait(sw, 0.3)
            cmd(sw, "cat.Lockdown.Clear CatHolding", c["pc"])
            yield from film(6.0)
        elif name == "highlight":
            b = where(props(sw)["North_bowl_b"])
            put(c, b.x + 60.0, b.y + 190.0, 26.0, -108.0, -16.0)
            yield from wait(sw, 1.0)
            cmd(sw, "slomo 0.2", c["pc"])

            def each(e):
                p, q = c["own"].get_actor_location(), where(props(sw)["North_bowl_b"])
                if 0.4 < e < 3.4 and math.hypot(q.x - p.x, q.y - p.y) > 40.0:
                    look(c, math.degrees(math.atan2(q.y - p.y, q.x - p.x)), -18.0)
                    sub.inject_input_vector_for_action(_IA["Move"], _V(0.0, 0.6, 0.0), [], [])
                if 3.8 < e < 5.2:
                    sub.inject_input_vector_for_action(IA_GRAB, _V(1.0, 0.0, 0.0), [], [])
            yield from film(6.0, each)
        cmd(sw, "slomo 1", c["pc"])
        cam_back(c)
        save("clip", {"name": name})
    auto(0)
    cam_place()
    session(g, 1, "clip", ready=1.5)


def last():
    """A restored bowl lost out of the world; and how long the frames of a puzzle reset are."""
    def g(sw, cast):
        c, out = cast["host"], {}
        sub, P, Q = sub_of(sw), props(sw), props(cast["client"]["world"])
        b0 = where(P["North_bowl_b"])
        put(c, b0.x, b0.y + 28.0, 26.0, -90.0, -20.0)
        yield from wait(sw, 0.6)
        sub.inject_input_vector_for_action(IA_SWAT, _V(1.0, 0.0, 0.0), [], [])
        yield from wait(sw, 2.0)
        out["swatted"] = round(where(P["North_bowl_b"]).distance(b0), 1)
        put(c, 1000.0, 2700.0, 26.0, 90.0)
        P["North_bowl_b"].set_actor_enable_collision(False)      # it falls out of the world
        P["North_bowl_b"].get_editor_property("body").wake_all_rigid_bodies()
        low, t = 0.0, _GS.get_time_seconds(sw)
        while _GS.get_time_seconds(sw) - t < 3.0:
            z = where(P["North_bowl_b"]).z
            low = min(low, z)
            if z < -520.0:
                P["North_bowl_b"].set_actor_enable_collision(True)
            yield
        out["fell_to"] = round(low)
        yield from wait(sw, 3.0)
        out["recovered"] = [round(where(X["North_bowl_b"]).distance(b0), 1) for X in (P, Q)]
        for k in range(3):
            cmd(sw, "cat.Puzzle.Reset", c["pc"])
            t, gaps = time.time(), []
            end = t + 3.0
            while time.time() < end:
                yield
                n = time.time()
                gaps.append((n - t) * 1000.0)
                t = n
            out["reset_%d" % k] = [round(x, 1) for x in sorted(gaps)[-4:]]
        save("last", out)
    auto(0)
    session(g, 2, "last", ready=2.0)
