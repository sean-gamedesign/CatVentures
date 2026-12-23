# toybench_check.py: plays the Toy Bench (Proto_ToyBench) with real input and writes down what happened.  (2026-12-22)
#   exec(open(".../toybench_check.py").read(), globals()); tb("solo_swat")   # any name in TB
#   wait for Saved/Pound/Scripted/_tb_<name>.flag, then in a LATER call: session_stop()
# The lines go to Saved/Pound/Scripted/tb_<name>.txt; stills to Saved/Pound/ToyBench/.
exec(open(r"C:\Projects\CatVentures\Tools\Pound\unreal\pound_session.py").read(), globals())
SHOTS = r"C:\Projects\CatVentures\Saved\Pound\ToyBench"
W0 = 1440.0
CXB = {b: W0 * i + W0 / 2 for i, b in enumerate(("Swat", "Slab", "Lift", "Striker", "Tank", "Launcher"))}
LINES = []


def say(*a):
    LINES.append(" ".join(str(x) for x in a))
    unreal.log("TB|" + LINES[-1])


def now(w):
    return _GS.get_time_seconds(w)


def toy(w, lab):
    for a in _GS.get_all_actors_of_class(w, unreal.CatToy):
        if a.get_actor_label() == lab:
            return a


def part(a, name):
    for c in a.get_components_by_class(unreal.StaticMeshComponent):
        if c.get_name() == name:
            return c


def feet(p):
    l = p.get_actor_location()
    return round(l.x, 1), round(l.y, 1), round(l.z - 22.0, 1)


def hold(c, secs, move=None, jump=0.0, swat=False, grab=False, yaw=None, each=None):
    """Real input for secs: move = (right, forward); jump = held for that long from the start."""
    sub, t, first = c.setdefault("sub", sub_of(c["world"])), now(c["world"]), True
    if yaw is not None:
        c["pc"].set_control_rotation(unreal.Rotator(roll=0.0, pitch=-12.0, yaw=yaw))
    while now(c["world"]) - t < secs:
        e = now(c["world"]) - t
        if move:
            sub.inject_input_vector_for_action(_IA["Move"], _V(move[0], move[1], 0.0), [], [])
        if e < jump:
            sub.inject_input_vector_for_action(_IA["Jump"], _V(1.0, 0.0, 0.0), [], [])
        if swat and e < 0.1:
            sub.inject_input_vector_for_action(IA_SWAT, _V(1.0, 0.0, 0.0), [], [])
        if grab:
            sub.inject_input_vector_for_action(IA_GRAB, _V(1.0, 0.0, 0.0), [], [])
        if each:
            each(e)
        yield


def still(name):
    os.makedirs(SHOTS, exist_ok=True)
    unreal.AutomationLibrary.take_high_res_screenshot(1600, 900, os.path.join(SHOTS, name + ".png"))


def settle(w, s=0.6):
    yield from wait(w, s)


# ------------------------------------------------------------------ solo
def solo_tour(sw, cast):
    """a still of every bay from where a player enters it"""
    c = cast["host"]
    for b, x in CXB.items():
        put(c, x, -330, 24.2, 90, pitch=-6)
        yield from wait(sw, 1.2)
        still("tour_" + b)
        yield from wait(sw, 0.6)


def solo_swat(sw, cast):
    """each object: knocked away from its place, then swatted from random sides; new and old"""
    c, rnd = cast["host"], random.Random(3)
    for mode in (1, 0):
        cmd(sw, "cat.Swat.FromProp %d" % mode)
        for lab in ("Swat_Box_A", "Swat_Bucket", "Swat_Ball", "Swat_Drum", "Swat_Bottle_Spray"):
            cmd(sw, "cat.Toy.Reset Swat")
            yield from wait(sw, 2.5)
            rows = []
            for k in range(7):
                p = props(sw)[lab]
                for _ in range(120):                  # let it stop
                    a = where(p)
                    yield from wait(sw, 0.05)
                    if (where(p) - a).length() < 0.1:
                        break
                o = where(p)
                a = rnd.uniform(0, 360) if k else 90.0
                # stand on the side with room: towards the bay's middle if near a wall
                r = 34 + _SL.get_component_bounds(p.get_editor_property("body"))[1].x * 0.9
                put(c, o.x - r * math.cos(math.radians(a)), o.y - r * math.sin(math.radians(a)), 24.2, a)
                yield from wait(sw, 0.3)
                o = where(p)
                me = c["own"].get_actor_location()
                yield from hold(c, 1.3, swat=True)
                q = where(p)
                d = math.hypot(q.x - o.x, q.y - o.y)
                want = math.atan2(o.y - me.y, o.x - me.x)
                off = math.degrees(math.atan2(q.y - o.y, q.x - o.x) - want)
                rows.append("%d cm %+.0f" % (d, (off + 180) % 360 - 180))
            say("swat", "NEW" if mode else "OLD", lab, "| moved, degrees off 'away from me':", ", ".join(rows))
    cmd(sw, "cat.Swat.FromProp 1")


def solo_slab(sw, cast):
    c = cast["host"]
    for lab, dx, dy, dz in (("Slab_Up", 0, 0, 0), ("Slab_Across", 0, 0, 0)):
        t = toy(sw, lab)
        cmd(sw, "cat.Toy.Reset Slab")
        yield from wait(sw, 0.2)
        d = part(t, "Deck")
        o = d.get_world_location()
        put(c, o.x, o.y, o.z + 6 + 24.2, 90)
        worst, zs = 0.0, []
        t0 = now(sw)
        while now(sw) - t0 < 9.0:
            yield
            f, q = feet(c["own"]), d.get_world_location()
            zs.append(f[2] - q.z - 6)
            worst = max(worst, math.hypot(f[0] - q.x, f[1] - q.y))
        say("slab", lab, "ride 9 s: feet above deck %.1f..%.1f, slid %.1f" % (min(zs), max(zs), worst))
    # under the falling slab
    cmd(sw, "cat.Toy.Reset Slab")
    yield from wait(sw, 4.0)
    q = toy(sw, "Slab_Up").get_actor_location()
    put(c, q.x, q.y, 24.2, 90)
    yield from wait(sw, 6.0)
    say("slab under it 6 s:", feet(c["own"]), "deck z", round(part(toy(sw, "Slab_Up"), "Deck").get_world_location().z))
    put(c, q.x, q.y - 300, 24.2, 90)
    yield from wait(sw, 3.0)
    say("slab after leaving: deck z", round(part(toy(sw, "Slab_Up"), "Deck").get_world_location().z))


def leap(c, sw, frm, yaw, hold_s=0.4, run=0.15, secs=1.6, name=""):
    put(c, *frm, yaw)
    yield from wait(sw, 0.35)
    yield from hold(c, run, move=(0, 1))
    yield from hold(c, 0.9, move=(0, 1), jump=hold_s)
    yield from wait(sw, secs - 0.9)
    say("leap", name, "->", feet(c["own"]))


def solo_lift(sw, cast):
    c = cast["host"]
    lx, ly = CXB["Lift"] - 20, 700
    t = toy(sw, "Lift")
    B, C = part(t, "Basket"), part(t, "Cradle")
    P = 24.2
    yield from leap(c, sw, (lx - 435, ly - 370, P), 90, name="floor->130")
    yield from leap(c, sw, (lx - 435, ly - 150, 130 + P), 90, name="130->260")
    yield from leap(c, sw, (lx - 380, ly + 60, 260 + P), 45, name="260->390")
    yield from leap(c, sw, (lx - 190, ly + 135, 390 + P), -90, name="390->510")
    yield from leap(c, sw, (lx - 110, ly + 50, 510 + P), 60, name="510->620")
    yield from leap(c, sw, (lx + 100, ly + 170, 620 + P), 10, secs=4.5, name="620->roof direct, must fail")
    yield from leap(c, sw, (lx + 125, ly + 200, 620 + P), 60, secs=4.5, name="620->roof edge, must fail")
    # into the basket by walking off 510
    put(c, lx - 130, ly, 510 + P, 0)
    yield from wait(sw, 0.3)
    yield from hold(c, 0.8, move=(0, 1))
    ds, t0 = [], now(sw)
    while now(sw) - t0 < 6.5:
        yield
        ds.append(feet(c["own"])[2] - B.get_world_location().z - 4)
    say("lift solo: feet", feet(c["own"]), "over basket %.1f..%.1f" % (min(ds), max(ds)), "basket", round(B.get_world_location().z + 4), "cradle", round(C.get_world_location().z + 4))
    still("lift_basket_down")
    yield from wait(sw, 0.5)
    yield from leap(c, sw, (lx + 110, ly + 170, 620 + P), 0, name="620->cradle 790")
    yield from leap(c, sw, (lx + 290, ly + 180, 790 + P), 90, name="cradle->roof 1002")
    still("lift_roof")
    yield from wait(sw, 0.5)
    cmd(sw, "cat.Toy.Reset Lift")
    yield from wait(sw, 0.5)
    say("lift reset: basket", round(B.get_world_location().z + 4), "cradle", round(C.get_world_location().z + 4))


def solo_striker(sw, cast):
    c = cast["host"]
    sx, sy, P = CXB["Striker"] - 160, 700, 24.2
    s = toy(sw, "Striker")

    def tell(n):
        unreal.log("TB|striker next: " + n)
        cmd(sw, "cat.Toy.Status")
    yield from leap(c, sw, (sx, sy - 230, P), 90, secs=2.2, name="floor full leap onto pad")
    tell("floor leap")
    put(c, sx - 40, sy, 8 + P, 90)
    yield from hold(c, 2.6, jump=0.4)
    tell("standing full jump on the pad")
    yield from leap(c, sw, (sx - 400, sy, P), 0, name="floor->low shelf 183")
    for h, n in ((0.0, "walk off low"), (0.04, "tap from low"), (0.10, "0.10 s from low"), (0.4, "full leap from low")):
        cmd(sw, "cat.Toy.Reset Striker")
        put(c, sx - 175, sy, 183 + P, 0)
        yield from wait(sw, 0.4)
        yield from hold(c, 0.10, move=(0, 1))
        shot = {"d": False}
        yield from hold(c, 0.55, move=(0, 1), jump=h)
        yield from wait(sw, 1.0)
        if h == 0.04:
            still("striker_tap")
        yield from wait(sw, 1.6)
        say("striker", n, feet(c["own"]))
        tell(n)
    yield from leap(c, sw, (sx - 235, sy + 20, 183 + P), 90, name="low->high shelf 368")
    cmd(sw, "cat.Toy.Reset Striker")
    put(c, sx - 30, sy + 130, 388 + P, -90)
    yield from wait(sw, 0.4)
    yield from hold(c, 0.9, move=(0, 1))
    yield from wait(sw, 0.6)
    still("striker_blow")
    yield from wait(sw, 1.6)
    tell("step off the high shelf")


def solo_tank(sw, cast):
    c = cast["host"]
    tx, ty, P = CXB["Tank"], 600, 24.2
    yield from leap(c, sw, (tx - 60, ty - 260, P), 90, name="floor->tank rim or in")
    for lab in ("Tank_Small_1", "Tank_Small_2", "Tank_Large"):
        for k in range(8):
            o = where(props(sw)[lab])
            if o.y < ty + 55:
                break
            put(c, o.x, min(o.y + 52, ty + 300), 95 + P, -90)
            yield from wait(sw, 0.3)
            yield from hold(c, 1.2, swat=True)
        put(c, tx, -200, P, 90)
        yield from wait(sw, 2.0)
        o = where(props(sw)[lab])
        say("tank", lab, "after %d swats at" % k, (round(o.x - tx), round(o.y - ty), round(o.z)))
        cmd(sw, "cat.Toy.Status")
        still("tank_" + lab)
        yield from wait(sw, 0.5)
    for k in range(5):
        put(c, tx - 150, ty - 260, P, 90)
        yield from wait(sw, 0.3)
        yield from hold(c, 0.6, move=(0, 1))
        yield from wait(sw, 0.35)
        if k == 0:
            still("tank_scoop")
        yield from wait(sw, 2.2)
        say("tank scoop", k, {l: (round(where(p).x - tx), round(where(p).y - ty), round(where(p).z)) for l, p in props(sw).items() if l.startswith("Tank_")})
        cmd(sw, "cat.Toy.Status")
        yield from wait(sw, 1.4)
    put(c, tx, ty, 40, 90)
    yield from wait(sw, 1.0)
    yield from hold(c, 1.2, move=(0, 1), jump=0.4, yaw=-90)
    say("cat out of the tank:", feet(c["own"])[0] - tx, feet(c["own"])[1] - ty)


def carry_ball(c, sw, lab, to, w=None):
    """walk up to a ball, bite, walk so that the BALL comes over `to`, let go"""
    w = w or c["world"]
    o = where(props(w)[lab])
    a = math.atan2(to[1] - o.y, to[0] - o.x)
    put(c, o.x - 45 * math.cos(a), o.y - 45 * math.sin(a), 24.2, math.degrees(a))
    yield from hold(c, 0.4)
    yield from hold(c, 0.35, grab=True)
    ok = c["own"].get_editor_property("is_grabbing")
    t = now(w)
    while now(w) - t < 14:
        q = where(props(w)[lab])
        me = c["own"].get_actor_location()
        if math.hypot(q.x - to[0], q.y - to[1]) < 9:
            break
        yaw = math.degrees(math.atan2(to[1] - q.y, to[0] - q.x))
        yield from hold(c, 0.03, move=(0, 0.6), grab=True, yaw=yaw)
    yield from hold(c, 0.2, grab=True)
    q = where(props(w)[lab])
    say("carry", lab, "grabbed", ok, "ball now", (round(q.x - to[0]), round(q.y - to[1]), round(q.z)))
    yield from hold(c, 0.1)


def solo_fetch(sw, cast):
    c = cast["host"]
    lx, ly = CXB["Launcher"], 300
    L = toy(sw, "Launcher")
    turn = lambda: round(part(L, "Dish").get_world_rotation().yaw)
    say("launcher yaw", turn())
    still("fetch_before")
    yield from wait(sw, 0.4)
    # from its left (west) the paw pushes it east, from the right west
    for k in range(9):
        side = -1 if k < 5 else 1
        fwd = math.radians(turn())
        bx, by = lx + 60 * math.cos(fwd), ly + 60 * math.sin(fwd)
        nx, ny = -math.sin(fwd) * side * -1, math.cos(fwd) * side * -1
        put(c, bx + nx * 62, by + ny * 62, 24.2, math.degrees(math.atan2(-ny, -nx)))
        yield from wait(sw, 0.3)
        yield from hold(c, 1.0, swat=True)
        say("swat", k, "side", side, "yaw", turn())
    for k in range(10):
        if turn() == 90:
            break
        side = 1 if turn() > 90 else -1
        fwd = math.radians(turn())
        bx, by = lx + 60 * math.cos(fwd), ly + 60 * math.sin(fwd)
        nx, ny = math.sin(fwd) * side, -math.cos(fwd) * side
        nx, ny = -nx, -ny
        put(c, bx + nx * 62, by + ny * 62, 24.2, math.degrees(math.atan2(-ny, -nx)))
        yield from wait(sw, 0.3)
        yield from hold(c, 1.0, swat=True)
    say("aimed", turn())
    for lab in ("Fetch_Ball_1", "Fetch_Ball_3", "Fetch_Ball_2"):
        yield from carry_ball(c, sw, lab, (lx, ly))
        yield from wait(sw, 0.7)
        put(c, lx - 90, ly - 130, 24.2, 70)
        yield from wait(sw, 1.3)
        still("fetch_" + lab)
        yield from wait(sw, 2.0)
        o = where(props(sw)[lab])
        say("ball", lab, "ended", (round(o.x - lx), round(o.y), round(o.z)))
        cmd(sw, "cat.Toy.Status")


TB = {n: (f, 1) for n, f in list(globals().items()) if n.startswith("solo_")}


def tb(name, *a):
    LINES.clear()
    f, n = TB[name]

    def g(sw, cast):
        try:
            yield from f(sw, cast, *a)
        finally:
            with open(os.path.join(SCRIPTED, "tb_%s.txt" % name), "w", encoding="utf-8") as fh:
                fh.write("\n".join(LINES))
    session(g, n, "tb_" + name, ready=2.0 if n == 1 else 4.0)


def solo_resetball(sw, cast):
    c = cast["host"]
    for lab in ("Swat_Ball", "Swat_Drum"):
        for k in range(4):
            p = props(sw)[lab]
            o = where(p)
            b = _SL.get_component_bounds(p.get_editor_property("body"))[1]
            put(c, o.x, o.y - 45 - b.x * 0.5, 24.2, 90)
            yield from wait(sw, 0.4)
            hit = _SL.sphere_trace_single_for_objects(sw, _V(o.x, o.y - 100, o.z), _V(o.x, o.y + 100, o.z), 2.0, [unreal.ObjectTypeQuery.OBJECT_TYPE_QUERY5, unreal.ObjectTypeQuery.OBJECT_TYPE_QUERY6], False, [], unreal.DrawDebugTrace.NONE, True)
            yield from hold(c, 1.5, swat=True)
            q = where(p)
            say(lab, k, "bounds", (round(b.x), round(b.z)), "moved", round((q - o).length()), "vel", p.get_editor_property("body").get_physics_linear_velocity().length(), "trace", hit is not None and hit.to_tuple()[4:6])
            if k in (0, 1, 2):
                cmd(sw, "cat.Toy.Reset Swat")
                yield from wait(sw, 2.5)


TB["solo_resetball"] = (solo_resetball, 1)


def solo_sleep(sw, cast):
    c = cast["host"]

    def swat_it(lab, note):
        p = props(sw)[lab]
        o, b = where(p), _SL.get_component_bounds(p.get_editor_property("body"))[1]
        put(c, o.x, o.y - 40 - b.x * 0.5, 24.2, 90)
        yield from wait(sw, 0.4)
        awake = p.get_editor_property("body").is_any_rigid_body_awake()
        hit = _SL.sphere_trace_single_for_objects(sw, _V(o.x, o.y - 100, o.z), _V(o.x, o.y + 100, o.z), 2.0, [unreal.ObjectTypeQuery.OBJECT_TYPE_QUERY6], False, [], unreal.DrawDebugTrace.NONE, True)
        yield from hold(c, 1.6, swat=True)
        say(note, lab, "awake", awake, "trace", hit is not None, "moved", round((where(p) - o).length()), "half height", round(b.z))
    LABS = ("Swat_Box_A", "Swat_Drum", "Swat_Bottle_Spray", "Swat_Bucket")
    for lab in LABS:
        yield from swat_it(lab, "first")
    for lab in LABS:
        yield from swat_it(lab, "second, soon")
    put(c, 200, -400, 24.2, 90)
    yield from wait(sw, 30.0)
    for lab in LABS:
        yield from swat_it(lab, "after 30 s alone")
    for lab in LABS:
        yield from swat_it(lab, "again")


TB["solo_sleep"] = (solo_sleep, 1)


def solo_old(sw, cast):
    c = cast["host"]
    for mode in (0, 1):
        cmd(sw, "cat.Swat.FromProp %d" % mode)
        for lab in ("Swat_Drum", "Swat_Ball", "Swat_Box_A", "Swat_Bottle_Spray"):
            for k in range(3):
                p = props(sw)[lab]
                o, b = where(p), _SL.get_component_bounds(p.get_editor_property("body"))[1]
                a = (90, 180, 0)[k]
                r = 34 + min(b.x, b.y) * 0.9 if k == 0 else 28 + min(b.x, b.y)
                put(c, o.x - r * math.cos(math.radians(a)), o.y - r * math.sin(math.radians(a)), 24.2, a)
                yield from wait(sw, 0.4)
                hits = []
                yield from hold(c, 1.6, swat=True)
                q = where(p)
                al = p.get_actor_location()
                say("mode", mode, lab, k, "from", a, "actor", (round(al.x - o.x), round(al.y - o.y), round(al.z)), "moved", (round(q.x - o.x), round(q.y - o.y)), "half h", round(b.z), "cat", feet(c["own"]))
        cmd(sw, "cat.Toy.Reset Swat")
        yield from wait(sw, 3)
    cmd(sw, "cat.Swat.FromProp 1")


TB["solo_old"] = (solo_old, 1)


def solo_all(sw, cast):
    for f in (solo_lift, solo_striker, solo_tank, solo_fetch):
        try:
            yield from f(sw, cast)
        except Exception:                      # noqa: BLE001
            import traceback
            say("FAILED", f.__name__, traceback.format_exc()[-600:])


TB["solo_all"] = (solo_all, 1)


def solo_mass(sw, cast):
    c = cast["host"]
    for lab in ("Swat_Box_A", "Swat_Ball", "Swat_Drum", "Swat_Bucket"):
        p = props(sw)[lab]
        b = p.get_editor_property("body")
        o = where(p)
        put(c, o.x, o.y - 90, 24.2, 90)
        yield from wait(sw, 1.0)
        for how in ("at", "plain"):
            b.wake_all_rigid_bodies()
            if how == "at":
                b.add_impulse_at_location(_V(0, 0, 3000), where(p))
            else:
                b.add_impulse(_V(0, 0, 3000), unreal.Name("None"), False)
            v = []
            for _ in range(8):
                yield from wait(sw, 0.008)
                v.append(round(b.get_physics_linear_velocity().z))
            say(lab, how, "getmass", round(b.get_mass(), 1), "vz", v)
            yield from wait(sw, 1.5)


TB["solo_mass"] = (solo_mass, 1)


# ------------------------------------------------------------------ two players (listen server + client, both here)
def lag(cast, ms, loss=0):
    for k in ("client",):
        c = cast[k]
        cmd(c["world"], "NetEmulation.PktLag %d" % ms, c["pc"])
        cmd(c["world"], "NetEmulation.PktLoss %d" % loss, c["pc"])


def ride(c, w_own, w_srv, lab, deck, secs, each=None):
    """what the rider's own machine shows: how the cat moves against the deck it stands on, frame by frame"""
    d, ds = part(toy(w_own, lab), deck), part(toy(w_srv, lab), deck)
    gap, step, jump, srv, prev, air, n = [], [], 0.0, 0.0, None, 0, 0
    t0 = now(w_own)
    while now(w_own) - t0 < secs:
        yield
        f, q = feet(c["own"]), d.get_world_location()
        top = d.get_world_scale().z * 50
        rel = (f[0] - q.x, f[1] - q.y, f[2] - q.z - top)
        gap.append(rel[2])
        if prev:
            step.append(max(abs(rel[i] - prev[i]) for i in range(3)))
        prev = rel
        n += 1
        a, s = feet(c["auth"]), ds.get_world_location()
        srv = max(srv, abs(a[2] - s.z - top - 2.2), math.hypot(a[0] - s.x - rel[0], a[1] - s.y - rel[1]))
        air += c["own"].get_editor_property("character_movement").is_falling()
        if each:
            each(now(w_own) - t0)
    step.sort()
    say("ride", lab, deck, "%d frames | feet over deck %.1f..%.1f | against deck per frame: max %.2f, 99th %.2f | server's copy off by max %.1f | frames falling %d" % (
        n, min(gap), max(gap), step[-1], step[int(len(step) * .99)], srv, air))


def duo_slab(sw, cast):
    c, h = cast["client"], cast["host"]
    cw = c["world"]
    for ms, loss in ((0, 0), (60, 0), (120, 1)):
        lag(cast, ms, loss)
        yield from wait(sw, 1.5)
        say("--- guest, one-way delay", ms, "ms, loss", loss, "%")
        for lab in ("Slab_Up", "Slab_Across"):
            cmd(sw, "cat.Toy.Reset Slab")
            yield from wait(sw, 0.6)
            o = part(toy(sw, lab), "Deck").get_world_location()
            put(c, o.x, o.y, o.z + 6 + 24.2, 90)
            yield from wait(sw, 1.0)
            yield from ride(c, cw, sw, lab, "Deck", 13.0)
            # walk to and fro and hop while it moves
            sub = c.setdefault("sub", sub_of(cw))

            def busy(t):
                k = int(t / 0.7) % 4
                if k in (0, 2):
                    sub.inject_input_vector_for_action(_IA["Move"], _V(0, 0.5 if k == 0 else -0.5, 0), [], [])
                if t % 2.8 < 0.05:
                    sub.inject_input_vector_for_action(_IA["Jump"], _V(1, 0, 0), [], [])
            put(c, *[getattr(part(toy(sw, lab), "Deck").get_world_location(), a) + b for a, b in (("x", 0), ("y", 0), ("z", 32))], 90)
            yield from wait(sw, 0.5)
            say("   and walking and hopping on it:")
            yield from ride(c, cw, sw, lab, "Deck", 8.0, each=busy)
            say("   ended", feet(c["own"]), "server", feet(c["auth"]))
    lag(cast, 0)
    yield from wait(sw, 0.5)


def duo_lift(sw, cast):
    c, h = cast["client"], cast["host"]
    cw = c["world"]
    lx, ly = CXB["Lift"] - 20, 700
    for ms in (0, 80):
        for who, other in (("client", "host"), ("host", "client")):
            lag(cast, ms)
            put(cast[who], lx - 300, -200, 26, 90)
            put(cast[other], lx + 300, -200, 26, 90)
            yield from wait(sw, 0.5)
            cmd(sw, "cat.Toy.Reset Lift")
            yield from wait(sw, 1.0)
            say("--- basket:", who, "| cradle:", other, "| delay", ms)
            put(cast[other], lx + 290, ly + 180, 380 + 26, 90)
            yield from wait(sw, 0.8)
            put(cast[who], lx, ly - 20, 500 + 26, 90)
            r = [ride(cast[who], cast[who]["world"], sw, "Lift", "Basket", 6.5), ride(cast[other], cast[other]["world"], sw, "Lift", "Cradle", 6.5)]
            live = list(r)
            while live:
                for g in list(live):
                    try:
                        next(g)
                    except StopIteration:
                        live.remove(g)
                yield
            yield from leap(cast[other], sw, (lx + 290, ly + 180, 790 + 26), 90, name="%s cradle->roof" % other)
    lag(cast, 0)


def duo_striker(sw, cast):
    c, h = cast["client"], cast["host"]
    sx, sy = CXB["Striker"] - 160, 700
    s = toy(sw, "Striker")
    for ms in (0, 80):
        lag(cast, ms)
        yield from wait(sw, 1.0)
        for n in range(2):
            cmd(sw, "cat.Toy.Reset Striker")
            put(h, sx - 60, sy, 8 + 26, 90)
            put(c, sx + 60, sy, 8 + 26, 90)
            yield from wait(sw, 1.2)
            g = [hold(h, 2.6, jump=0.4), hold(c, 2.6, jump=0.4)]
            for _ in range(20000):
                for q in list(g):
                    try:
                        next(q)
                    except StopIteration:
                        g.remove(q)
                if not g:
                    break
                yield
            say("two standing leaps together, delay", ms, )
            unreal.log("TB|--")
        # the guest on the lid, the host blows it, then holds it with a box's worth: both on the lid
        for who, other in (("client", "host"), ("host", "client")):
            cmd(sw, "cat.Toy.Reset Striker")
            put(cast[who], sx + 460, sy, 8 + 26, 90)
            put(cast[other], sx - 30, sy + 130, 388 + 26, -90)
            yield from wait(sw, 1.0)
            # a guest placed by script may only turn round on its first walk: face it the right way first
            yield from hold(cast[other], 0.35, move=(0, 1), yaw=-90)
            if feet(cast[other]["own"])[2] > 350:
                put(cast[other], sx - 30, sy + 130, 388 + 26, -90)
                yield from wait(sw, 0.8)
            own, auth = cast[who]["own"], cast[who]["auth"]
            zs, back, last = [], 0, None
            fall = hold(cast[other], 1.1, move=(0, 1))
            t0 = now(sw)
            while now(sw) - t0 < 4.5:
                try:
                    next(fall)
                except StopIteration:
                    pass
                yield
                z = own.get_actor_location().z - 22
                vz = own.get_velocity().z
                if last is not None and abs(z - last) > 45:
                    back += 1
                last = z
                zs.append((z, auth.get_actor_location().z - 22))
            say("lid throws", who, "delay", ms, "| own apex %.0f, server's %.0f | jumps over 45 cm in a frame: %d | landed" % (max(a for a, _ in zs), max(b for _, b in zs), back), feet(own), feet(auth))
    lag(cast, 0)


def duo_tank(sw, cast):
    c, h = cast["client"], cast["host"]
    tx, ty, P = CXB["Tank"], 600, 24.2
    lag(cast, 60)
    say("client pushes the drums in")
    for lab in ("Tank_Small_2", "Tank_Large"):
        for k in range(6):
            o = where(props(sw)[lab])
            if o.y < ty + 55:
                break
            put(c, o.x, o.y + 54, 95 + P, -90)
            yield from wait(sw, 0.5)
            yield from hold(c, 1.3, swat=True)
        yield from wait(sw, 1.5)
        a, b = where(props(sw)[lab]), where(props(c["world"])[lab])
        say(lab, k, "swats: server", (round(a.x - tx), round(a.y - ty), round(a.z)), "client sees", (round(b.x - tx), round(b.y - ty), round(b.z)))
    put(h, tx - 40, ty - 330, P, 60)
    put(c, tx + 300, ty - 300, P, 120)
    yield from wait(sw, 2.0)
    cmd(sw, "cat.Toy.Status")
    cmd(c["world"], "cat.Toy.Status")
    still("duo_tank_joined")
    yield from wait(sw, 1.0)
    say("a cat swims, the other steps on the pedal")
    put(c, tx - 90, ty, 50, 90)
    yield from wait(sw, 1.0)
    put(h, tx - 150, ty - 260, P, 90)
    zs, t0 = [], now(sw)
    g = hold(h, 0.6, move=(0, 1))
    while now(sw) - t0 < 3.5:
        try:
            next(g)
        except StopIteration:
            pass
        yield
        zs.append((c["own"].get_actor_location().z, c["auth"].get_actor_location().z))
    say("scooped cat: own apex %.0f server %.0f, landed" % (max(a for a, _ in zs), max(b for _, b in zs)), (feet(c["own"])[0] - tx, feet(c["own"])[1] - ty, feet(c["own"])[2]))
    lag(cast, 0)


def duo_fetch(sw, cast):
    c, h = cast["client"], cast["host"]
    lx, ly = CXB["Launcher"], 300
    lag(cast, 60)
    for k in range(3):                          # the guest turns it straight
        yaw = [round(part(toy(w, "Launcher"), "Dish").get_world_rotation().yaw) for w in (sw, c["world"])]
        say("yaw server, client", yaw)
        fwd = math.radians(yaw[0])
        bx, by = lx + 60 * math.cos(fwd), ly + 60 * math.sin(fwd)
        nx, ny = math.sin(fwd), -math.cos(fwd)
        put(c, bx + nx * 62, by + ny * 62, 24.2, math.degrees(math.atan2(-ny, -nx)))
        yield from wait(sw, 0.6)
        yield from hold(c, 1.2, swat=True)
    say("yaw server, client", [round(part(toy(w, "Launcher"), "Dish").get_world_rotation().yaw) for w in (sw, c["world"])])
    put(h, lx, ly - 330, 24.2, 90)
    for lab in ("Fetch_Ball_1", "Fetch_Ball_3"):
        yield from carry_ball(c, sw, lab, (lx, ly), w=c["world"])
        yield from wait(sw, 1.0)
        put(c, lx - 90, ly - 130, 24.2, 70)
        yield from wait(sw, 3.0)
        a, b = where(props(sw)[lab]), where(props(c["world"])[lab])
        say("ball ended server", (round(a.x - lx), round(a.y)), "client", (round(b.x - lx), round(b.y)))
    # a friend in the way
    say("the guest stands before the muzzle")
    yield from carry_ball(h, sw, "Fetch_Ball_4", (lx, ly))
    put(h, lx - 120, ly - 80, 24.2, 70)
    t0 = now(sw)
    while where(props(sw)["Fetch_Ball_4"]).y < 700 and now(sw) - t0 < 3:
        yield
    put(c, lx, 830, 235, 90)
    zs, t0 = [], now(sw)
    while now(sw) - t0 < 2.5:
        yield
        l = c["own"].get_actor_location()
        zs.append((l.z, l.y))
    say("struck cat: top %.0f, from y %.0f to %.0f" % (max(z for z, _ in zs), zs[0][1], zs[-1][1]))
    lag(cast, 0)


TB.update({n: (f, 2) for n, f in list(globals().items()) if n.startswith("duo_")})


def duo_all(sw, cast):
    for f in (duo_lift, duo_striker, duo_tank, duo_fetch):
        try:
            yield from f(sw, cast)
        except Exception:                      # noqa: BLE001
            import traceback
            say("FAILED", f.__name__, traceback.format_exc()[-600:])
    lag(cast, 0)


TB["duo_all"] = (duo_all, 2)


def duo_sessions(sw, cast):
    """disconnect while riding, everything changed while away, join again: is it right at once?"""
    c, h = cast["client"], cast["host"]
    cw = c["world"]
    lag(cast, 60)
    lx, ly = CXB["Lift"] - 20, 700
    put(h, lx, ly - 20, 526, 90)
    put(c, lx + 290, ly + 180, 380 + 26, 90)
    yield from wait(sw, 2.5)
    say("guest leaves in the cradle on its way up: cradle at", round(part(toy(sw, "Lift"), "Cradle").get_world_location().z))
    lag(cast, 0)
    cmd(cw, "disconnect", c["pc"])
    yield from wait(sw, 5.0)
    say("lift after:", round(part(toy(sw, "Lift"), "Cradle").get_world_location().z + 4), "cats on the server", len(_GS.get_all_actors_of_class(sw, unreal.CatBase)))
    sx, sy = CXB["Striker"] - 160, 700
    put(h, sx - 175, sy, 183 + 26, 0)
    yield from wait(sw, 0.5)
    yield from hold(h, 0.10, move=(0, 1))
    yield from hold(h, 0.55, move=(0, 1), jump=0.04)
    yield from wait(sw, 1.5)
    t = toy(sw, "Launcher")
    for k in range(3):
        fwd = math.radians(part(t, "Dish").get_world_rotation().yaw)
        X = CXB["Launcher"]
        bx, by, nx, ny = X + 60 * math.cos(fwd), 300 + 60 * math.sin(fwd), math.sin(fwd), -math.cos(fwd)
        put(h, bx + nx * 62, by + ny * 62, 24.2, math.degrees(math.atan2(-ny, -nx)))
        yield from wait(sw, 0.3)
        yield from hold(h, 1.0, swat=True)
    yield from carry_ball(h, sw, "Fetch_Ball_1", (CXB["Launcher"], 300))
    yield from hold(h, 0.5, move=(0, -1))
    yield from wait(sw, 3.5)
    put(h, CXB["Slab"], -200, 24.2, 90)
    hw = sw.get_path_name()
    other = [w for w in worlds() if w.get_path_name() != hw]
    say("joining again from", [w.get_name() for w in other])
    cmd(other[0], "open 127.0.0.1:17777")
    t0, cast2 = now(sw), None
    while now(sw) - t0 < 25:
        yield
        ws = [w for w in worlds() if w.get_path_name() != hw]
        if ws and ws[0].get_name() == sw.get_name() and not _SL.is_server(ws[0]) and _GS.get_player_pawn(ws[0], 0) and toy(ws[0], "Lift"):
            cast2 = ws[0]
            break
    say("back after %.1f s" % (now(sw) - t0), bool(cast2))
    if not cast2:
        return
    for wait_s in (0.3, 3.0):
        yield from wait(sw, wait_s)
        row = []
        for w in (sw, cast2):
            f = lambda lab, p, ax: round(getattr(part(toy(w, lab), p).get_world_location(), ax))
            row.append({"cradle": f("Lift", "Cradle", "z"), "basket": f("Lift", "Basket", "z"), "slab": f("Slab_Up", "Deck", "z"), "across": f("Slab_Across", "Deck", "y"),
                        "mark": f("Striker", "Mark", "z"), "yaw": round(part(toy(w, "Launcher"), "Dish").get_world_rotation().yaw), "gate": f("Ring", "Gate", "x"),
                        "ball": tuple(round(v) for v in where(props(w)["Fetch_Ball_1"]).to_tuple())})
        say("after %.1f s | server" % wait_s, row[0])
        say("              guest ", row[1])
    say("new guest stands at", feet(_GS.get_player_pawn(cast2, 0)))
    # reset everything with somebody on a slab
    p = _GS.get_player_pawn(cast2, 0)
    a = [q for q in _GS.get_all_actors_of_class(sw, unreal.CatBase) if q != h["own"]][0]
    c2 = {"own": p, "auth": a, "pc": _GS.get_player_controller(cast2, 0), "world": cast2}
    o = part(toy(sw, "Slab_Across"), "Deck").get_world_location()
    put(c2, o.x, o.y, o.z + 32, 90)
    yield from wait(sw, 2.0)
    cmd(sw, "cat.Toy.Reset")
    top = 0.0
    t0 = now(sw)
    while now(sw) - t0 < 3:
        yield
        top = max(top, p.get_velocity().length())
    say("reset with the guest riding: guest at", feet(p), "server's copy", feet(a), "top speed %.0f" % top, "deck y", round(part(toy(sw, "Slab_Across"), "Deck").get_world_location().y))
    yield from ride(c2, cast2, sw, "Slab_Across", "Deck", 5.0)


TB["duo_sessions"] = (duo_sessions, 2)


def duo_shelf(sw, cast):
    c, h = cast["client"], cast["host"]
    sx, sy = CXB["Striker"] - 160, 700
    s = toy(sw, "Striker")
    put(h, sx + 460, sy, 8 + 26, 90)
    for n in range(3):
        put(c, sx - 30, sy + 130, 388 + 26, -90)
        yield from wait(sw, 1.0)
        say("client before", feet(c["own"]), feet(c["auth"]), "yaw", c["own"].get_actor_rotation().yaw, c["pc"].get_control_rotation().yaw)
        yield from hold(c, 1.4, move=(0, 1), yaw=-90)
        say("client after", feet(c["own"]), feet(c["auth"]))
        top = 0
        t0 = now(sw)
        while now(sw) - t0 < 3:
            yield
            top = max(top, h["own"].get_actor_location().z)
        say("host's top", round(top))
        cmd(sw, "cat.Toy.Reset Striker")


TB["duo_shelf"] = (duo_shelf, 2)
def duo_two(sw, cast):
    yield from duo_shelf(sw, cast)
    yield from duo_sessions(sw, cast)
TB["duo_two"] = (duo_two, 2)


def duo_last(sw, cast):
    c, h = cast["client"], cast["host"]
    sx, sy = CXB["Striker"] - 160, 700
    lag(cast, 60)
    yield from carry_ball(c, sw, "Striker_Box_2", (sx + 440, sy - 20), w=c["world"])
    put(h, sx + 480, sy + 40, 8 + 26, -90)
    put(c, sx - 30, sy + 130, 388 + 26, -90)
    yield from wait(sw, 1.0)
    for _ in range(2):                       # the first walk only turns the guest's cat round
        put(c, sx - 30, sy + 130, 388 + 26, -90)
        yield from wait(sw, 1.0)
        yield from hold(c, 1.4, move=(0, 1), yaw=-90)
        yield from wait(sw, 0.5)
        if feet(c["own"])[2] < 100:
            break
    cmd(sw, "cat.Toy.Status")
    say("lid held by a cat and a box; host at", feet(h["own"]))
    still("lid_held")
    yield from wait(sw, 0.5)
    cmd(sw, "cat.Toy.Reset Striker")
    yield from wait(sw, 2.5)
    o = where(props(sw)["Striker_Box_2"])
    say("box home again", (round(o.x - sx), round(o.y - sy)))
    yield from duo_fetch(sw, cast)


def solo_views(sw, cast):
    """stills for the report, from the play camera"""
    c = cast["host"]
    for lab, (x, y, z, yaw, pitch) in {
        "view_swat": (CXB["Swat"], 250, 24.2, 90, -14), "view_slab": (CXB["Slab"] - 20, 40, 24.2, 90, 2),
        "view_lift": (CXB["Lift"] - 80, 40, 24.2, 90, 14), "view_lift_top": (CXB["Lift"] - 210, 700, 534.2, 25, -14),
        "view_striker": (CXB["Striker"] + 20, 100, 24.2, 90, 4), "view_striker_shelf": (CXB["Striker"] - 420, 700, 207.2, 0, -14),
        "view_tank": (CXB["Tank"] + 10, 130, 24.2, 90, -4), "view_fetch": (CXB["Launcher"] - 40, 40, 24.2, 90, -3)}.items():
        put(c, x, y, z, yaw, pitch=pitch)
        yield from wait(sw, 1.4)
        still(lab)
        yield from wait(sw, 0.6)


def solo_dish(sw, cast):
    """drop a ball, stay: nothing; step back by walking: it fires, straight"""
    c = cast["host"]
    lx, ly = CXB["Launcher"], 300
    for k in range(20):
        t = part(toy(sw, "Launcher"), "Dish")
        yaw = round(t.get_world_rotation().yaw)
        if yaw == 90:
            break
        fwd = math.radians(yaw)
        bx, by, nx, ny = lx + 60 * math.cos(fwd), ly + 60 * math.sin(fwd), math.sin(fwd), -math.cos(fwd)
        put(c, bx + nx * 62, by + ny * 62, 24.2, math.degrees(math.atan2(-ny, -nx)))
        yield from wait(sw, 0.3)
        yield from hold(c, 1.0, swat=True)
    for lab in ("Fetch_Ball_1", "Fetch_Ball_3", "Fetch_Ball_2", "Fetch_Ball_4"):
        yield from carry_ball(c, sw, lab, (lx, ly))
        yield from wait(sw, 1.5)
        unreal.log("TB|--- stepping back")
        L = c["own"].get_actor_location()
        say("cat stands", round(math.hypot(L.x - lx, L.y - ly)), "from the dish; walks away for 1.2 s")
        d = []
        yield from hold(c, 1.2, move=(0, -1), each=lambda e: d.append((round(e, 1), round(math.hypot(c["own"].get_actor_location().x - lx, c["own"].get_actor_location().y - ly)))))
        say("   ", d[::15])
        yield from wait(sw, 4.0)


TB["solo_dish"] = (solo_dish, 1)
TB.update({"duo_last": (duo_last, 2), "solo_views": (solo_views, 1)})


def duo_views(sw, cast):
    """stills of the toys at work"""
    c, h = cast["client"], cast["host"]
    sx, sy = CXB["Striker"] - 160, 700
    put(c, sx + 460, sy, 26, -90)
    for _ in range(2):
        put(h, sx - 30, sy + 130, 388 + 26, -90)
        yield from wait(sw, 1.0)
        yield from hold(h, 0.62, move=(0, 1), yaw=-90)
        t0 = now(sw)
        while feet(h["own"])[2] > 60 and now(sw) - t0 < 1.5:
            yield
        if feet(h["own"])[2] < 60:
            break
    put(h, sx + 330, sy - 420, 26, 75, pitch=10)
    h["pc"].set_control_rotation(unreal.Rotator(roll=0.0, pitch=10.0, yaw=75.0))
    t0 = now(sw)
    while feet(c["own"])[2] < 260 and now(sw) - t0 < 2.0:
        yield
    still("shot_lid")
    yield from wait(sw, 2.0)
    tx, ty = CXB["Tank"], 600
    for lab in ("Tank_Small_1", "Tank_Large"):
        o = where(props(sw)[lab])
        put(c, o.x, o.y + 56, 119, -90)
        yield from wait(sw, 1.0)
        yield from hold(c, 1.4, swat=True)
    put(c, tx - 40, ty + 130, 119, -90)
    put(h, tx + 40, ty - 420, 26, 90, pitch=-3)
    yield from wait(sw, 3.0)
    still("shot_tank")
    yield from wait(sw, 0.6)
    lx, ly = CXB["Lift"] - 20, 700
    put(c, lx + 290, ly + 180, 380 + 26, -90)
    put(h, lx, ly - 20, 526, 40, pitch=8)
    yield from wait(sw, 2.6)
    still("shot_lift")
    yield from wait(sw, 4.0)


TB["duo_views"] = (duo_views, 2)


def duo_struck(sw, cast, ms=60):
    """a ball meets a cat in the air, over and over: guest and host; where does each machine have it?"""
    c, h = cast["client"], cast["host"]
    lx, ly = CXB["Launcher"], 300
    lag(cast, ms)
    for k in range(6):
        t = part(toy(sw, "Launcher"), "Dish")
        yaw = round(t.get_world_rotation().yaw)
        if yaw == 90:
            break
        fwd = math.radians(yaw)
        bx, by, nx, ny = lx + 60 * math.cos(fwd), ly + 60 * math.sin(fwd), math.sin(fwd), -math.cos(fwd)
        put(h, bx + nx * 62, by + ny * 62, 24.2, math.degrees(math.atan2(-ny, -nx)))
        yield from wait(sw, 0.4)
        yield from hold(h, 1.1, swat=True)
    for n in range(10):
        who = c if n % 3 else h
        cmd(sw, "cat.Toy.Reset Launcher")
        yield from wait(sw, 2.2)
        for k in range(6):
            yaw = round(part(toy(sw, "Launcher"), "Dish").get_world_rotation().yaw)
            if yaw == 90:
                break
            fwd = math.radians(yaw)
            bx, by, nx, ny = lx + 60 * math.cos(fwd), ly + 60 * math.sin(fwd), math.sin(fwd), -math.cos(fwd)
            put(h, bx + nx * 62, by + ny * 62, 24.2, math.degrees(math.atan2(-ny, -nx)))
            yield from wait(sw, 0.4)
            yield from hold(h, 1.1, swat=True)
        put(c, lx + 300, -200, 26, 90)
        yield from carry_ball(h, sw, "Fetch_Ball_1", (lx, ly))
        put(h, lx - 120, ly - 80, 24.2, 70)
        at = (560, 700, 830, 960)[n % 4]
        t0 = now(sw)
        while where(props(sw)["Fetch_Ball_1"]).y < at - 130 and now(sw) - t0 < 3:
            yield
        b = where(props(sw)["Fetch_Ball_1"])
        put(who, lx, at, b.z, 90)
        rows, t0 = [], now(sw)
        while now(sw) - t0 < 2.2:
            yield
            o, a = who["own"].get_actor_location(), who["auth"].get_actor_location()
            rows.append((o.x, o.y, o.z, a.y, a.z, who["own"].get_velocity().length()))
        say("host " if who is h else "guest", "at y", at, "| own y max %.0f end %.0f | server's y max %.0f end %.0f | top z %.0f | fastest %.0f | x off %.0f" % (
            max(r[1] for r in rows), rows[-1][1], max(r[3] for r in rows), rows[-1][3], max(r[2] for r in rows), max(r[5] for r in rows), max(abs(r[0] - lx) for r in rows[5:])))
    lag(cast, 0)


TB["duo_struck"] = (duo_struck, 2)


def duo_fall(sw, cast, rounds=24, ms=60):
    """a ball meets the guest in the air, over and over: set down in its way, or jumping into it like a player"""
    c, h = cast["client"], cast["host"]
    lx, ly = CXB["Launcher"], 300
    lag(cast, ms)
    toy(sw, "Launcher").set_editor_property("start_yaw", 0.0)
    low_all = []
    for n in range(rounds):
        cmd(sw, "cat.Toy.Reset Launcher")
        yield from wait(sw, 1.6)
        lab, real = "Fetch_Ball_%d" % (n % 4 + 1), n % 2 == 1
        put(c, *((lx, 540, 24.2, -90) if real else (lx - 90, ly - 130, 24.2, 70)))
        yield from carry_ball(h, sw, lab, (lx, ly))
        put(h, lx - 160, ly - 80, 24.2, 70)
        rows = []

        def note():
            o, a = c["own"], c["auth"]
            p, q = o.get_actor_location(), a.get_actor_location()
            m, k = o.get_editor_property("character_movement"), a.get_editor_property("character_movement")
            rows.append((p.z, q.z, "%.3f own x%.0f y%.0f z%.0f v%.0f %s | srv x%.0f y%.0f z%.0f v%.0f %s" % (now(sw), p.x - lx, p.y, p.z, o.get_velocity().z, str(m.movement_mode)[14:22],
                        q.x - lx, q.y, q.z, a.get_velocity().z, str(k.movement_mode)[14:22])))
        t0 = now(sw)
        while where(props(sw)[lab]).y < (322 if real else 700) and now(sw) - t0 < 3:
            yield
            note()
        if real:
            yield from hold(c, 2.4, jump=0.3, each=lambda e: note())
        else:
            put(c, lx, 830, 235, 90)
            t0 = now(sw)
            while now(sw) - t0 < 2.4:
                yield
                note()
        low = min(min(r[0], r[1]) for r in rows)
        low_all.append(round(low))
        if low < 0:
            say(n, "real jump" if real else "set down", "FELL")
            k = next(i for i, r in enumerate(rows) if min(r[0], r[1]) < 15)
            for r in rows[max(0, k - 110):k + 12:3]:
                say("   ", r[2])
            break
    say("lowest per round", low_all)
    lag(cast, 0)


TB["duo_fall"] = (duo_fall, 2)


def duo_final(sw, cast):
    yield from duo_fall(sw, cast, rounds=8)
    yield from duo_striker(sw, cast)


TB["duo_final"] = (duo_final, 2)


TB["duo_striker"] = (duo_striker, 2)


def duo_step(sw, cast):
    """the delayed guest walks off the striker's high shelf: where is it, and does the host on the lid get thrown?"""
    c, h = cast["client"], cast["host"]
    sx, sy = CXB["Striker"] - 160, 700
    for ms in (0, 80, 80, 80):
        lag(cast, ms)
        yield from wait(sw, 1.0)
        cmd(sw, "cat.Toy.Reset Striker")
        put(h, sx + 460, sy, 8 + 26, 90)
        put(c, sx - 30, sy + 130, 388 + 26, -90)
        yield from wait(sw, 1.5)
        top = 0
        for go in range(3):
            rows = []

            def note(e):
                o, a = c["own"], c["auth"]
                p, q = o.get_actor_location(), a.get_actor_location()
                rows.append("%.2f own (%.0f %.0f %.0f) yaw %.0f v%.0f | srv (%.0f %.0f %.0f) yaw %.0f" % (e, p.x - sx, p.y - sy, p.z - 22, o.get_actor_rotation().yaw, o.get_velocity().length(), q.x - sx, q.y - sy, q.z - 22, a.get_actor_rotation().yaw))
            yield from hold(c, 1.2, move=(0, 1), yaw=-90, each=note)
            say("delay", ms, "walk", go + 1)
            for r in rows[::24]:
                say("   ", r)
            t0 = now(sw)
            while now(sw) - t0 < 2.6:
                yield
                top = max(top, h["own"].get_actor_location().z - 22)
            if feet(c["own"])[2] < 300:
                break
        say("delay", ms, "| host's apex %.0f" % top)
    lag(cast, 0)


TB["duo_step"] = (duo_step, 2)
