# hybrid_check.py: plays the Toy Bench's seventh bay, the boiler room, with real input.  (2026-12-23)
#   exec(open(".../hybrid_check.py").read(), globals()); tb("solo_hybrid")   # any name in TB; see toybench_check.py
# Picture sequences go to Saved/Pound/Hybrid/<name>/, lines to Saved/Pound/Scripted/tb_<name>.txt.
exec(open(r"C:\Projects\CatVentures\Tools\Pound\unreal\toybench_check.py").read(), globals())
FILM = r"C:\Projects\CatVentures\Saved\Pound\Hybrid"


def film(name, w, every=0.12):
    """an `each` callback: a picture of what the player sees, every so often"""
    d = os.path.join(FILM, name)
    os.makedirs(d, exist_ok=True)
    st = {"t": -9.0, "t0": now(w), "n": 0}

    def snap(_e=0.0):
        t = now(w)
        if t - st["t"] >= every:
            st["t"] = t
            unreal.AutomationLibrary.take_high_res_screenshot(960, 540, os.path.join(d, "%02d_%.2fs.png" % (st["n"], t - st["t0"])))
            st["n"] += 1
    return snap


def solo_before(sw, cast):
    """bays 4 and 5 as Sean played them, through the player's camera"""
    c = cast["host"]
    sx, sy, P = CXB["Striker"] - 160, 700, 24.2
    for name, frm, yaw in (("before_bay4_low", (sx - 175, sy, 183 + P), 0), ("before_bay4_high", (sx - 30, sy + 130, 388 + P), -90)):
        cmd(sw, "cat.Toy.Reset Striker")
        put(c, *frm, yaw)
        yield from wait(sw, 1.0)
        f = film(name, sw)
        yield from hold(c, 0.1, move=(0, 1), each=f)
        yield from hold(c, 0.6, move=(0, 1), jump=0.4, each=f)
        yield from hold(c, 1.8, each=f)
        say(name, "ended", feet(c["own"]))
        cmd(sw, "cat.Toy.Status")
        yield from wait(sw, 1.0)
    cmd(sw, "cat.Toy.Reset Tank")
    yield from wait(sw, 1.5)
    o = where(props(sw)["Tank_Small_1"])
    put(c, o.x, o.y + 52, 95 + P, -90)
    yield from wait(sw, 1.0)
    f = film("before_bay5_swat", sw)
    yield from hold(c, 2.2, swat=True, each=f)
    cmd(sw, "cat.Toy.Reset")
    yield from wait(sw, 2.0)


TB["solo_before"] = (solo_before, 1)


# ------------------------------------------------------------------ bay 7
CXB["Hybrid"] = W0 * 6 + W0 / 2
HX, HY, UP = CXB["Hybrid"] - 240, 650, 24.2
FROM = {"floor": (HX - 190, HY - 80, UP), "low": (HX - 160, HY - 88, 160 + UP), "high": (HX - 160, HY + 130, 340 + UP)}


def boiler(w):
    return toy(w, "Boiler")


def status(w):
    """the machine as that computer has it. lip = height of the blue pipe's top; socket = how far along its rail, 0..1"""
    t = boiler(w)
    z = lambda n: part(t, n).get_world_location().z
    bell = z("Mouth") - 16.0
    return {"lip": round(z("Pipe") + 1), "socket": round((bell - 34.0) / 46.0, 2), "pad": round(part(t, "Pad").get_world_scale().z * 100, 1),
            "water": round(part(t, "Water").get_world_scale().z * 100), "caught": z("Collar") - bell < 8.0}


def drum_at(w):
    o = where(props(w)["Hybrid_Drum"])
    return round(o.x - HX), round(o.y - HY), round(o.z)


def reset(sw, s=1.6):
    cmd(sw, "cat.Toy.Reset Hybrid")
    yield from wait(sw, s)


def drum_in(c, sw):
    """swat it off the shelf into the water, as a player does"""
    for k in range(6):
        x, y, z = drum_at(sw)
        if y < 90 and z < 62:
            break
        put(c, HX + x, HY + min(y + 52, 295), 64 + UP, -90)
        yield from wait(sw, 0.4)
        yield from hold(c, 1.1, swat=True)
    yield from wait(sw, 0.6)
    say("   drum in after", k, "swats, at", drum_at(sw))


def leap7(c, sw, frm, jump=0.4, run=0.12, each=None, after=1.9, own=None):
    """from a ledge on to the pump: walk, jump held for `jump`, keep walking until over the pad"""
    put(c, *FROM[frm], 0, pitch=-12)
    yield from wait(sw, 0.5)
    w, sub = c["world"], c.setdefault("sub", sub_of(c["world"]))
    pipe, t, air = part(boiler(w), "Pipe"), now(w), False
    top = [0.0]

    def look(e):
        top[0] = max(top[0], pipe.get_world_location().z)
        if each:
            each(e)
    while now(w) - t < 2.5:
        e, f = now(w) - t, feet(c["own"])
        if f[0] < HX - 45:
            sub.inject_input_vector_for_action(_IA["Move"], _V(0, 1.0, 0), [], [])
        if run <= e < run + jump:
            sub.inject_input_vector_for_action(_IA["Jump"], _V(1.0, 0, 0), [], [])
        look(e)
        falling = c["own"].get_editor_property("character_movement").is_falling()
        air |= falling
        if air and not falling and e > run + 0.1 and f[2] < 40:
            break
        yield
    yield from hold(c, after, each=look)
    f = feet(c["own"])
    return "peak lip %d, now %s, cat at (%d %d %d)" % (top[0], status(sw), f[0] - HX, f[1] - HY, f[2])


def solo_h_dry(sw, cast):
    """no drum: every height, short to full"""
    c = cast["host"]
    yield from reset(sw)
    say("at rest", status(sw), "drum", drum_at(sw))
    for frm, j in (("floor", 0.4), ("low", 0.0), ("low", 0.4), ("high", 0.0), ("high", 0.12), ("high", 0.4)):
        yield from reset(sw, 0.6)
        say("dry", frm, "jump", j, (yield from leap7(c, sw, frm, j)))


def solo_h_wet(sw, cast):
    """the drum in the water: the same jumps"""
    c = cast["host"]
    for frm, j in (("floor", 0.4), ("low", 0.0), ("low", 0.4), ("high", 0.0), ("high", 0.4)):
        yield from reset(sw)
        yield from drum_in(c, sw)
        say("wet", frm, "jump", j, (yield from leap7(c, sw, frm, j)), "drum", drum_at(sw))
    yield from wait(sw, 1.5)
    say("popped drum rests at", drum_at(sw), status(sw))


def solo_h_film(sw, cast):
    """what the player sees: short, over, caught"""
    c = cast["host"]
    put(c, CXB["Hybrid"], -160, UP, 90, pitch=-6)
    yield from reset(sw)
    still("hybrid_front")
    yield from wait(sw, 0.5)
    yield from leap7(c, sw, "low", each=film("dry_low", sw))
    yield from reset(sw, 0.6)
    yield from leap7(c, sw, "high", each=film("dry_high", sw))
    yield from reset(sw)
    yield from drum_in(c, sw)
    yield from leap7(c, sw, "high", each=film("wet_high", sw))
    yield from wait(sw, 1.0)
    yield from drum_in(c, sw)
    yield from leap7(c, sw, "low", each=film("wet_low", sw))


for _f in (solo_h_dry, solo_h_wet, solo_h_film):
    TB[_f.__name__] = (_f, 1)


def solo_h_abuse(sw, cast):
    """spam, getting stuck, a drum on the floor"""
    c = cast["host"]
    yield from reset(sw)
    put(c, HX, HY, 8 + UP, 0)
    yield from wait(sw, 0.3)
    yield from hold(c, 1.6, jump=0.4)
    say("a full standing jump on the pump", status(sw))
    hops = [0]
    for k in range(6):
        yield from hold(c, 0.55, jump=0.03)
    say("six quick taps on the pump", status(sw))
    # out of the water in every direction, with the drum in it
    yield from drum_in(c, sw)
    for yaw in (0, 90, 180, -90):
        put(c, HX + 460, HY - 40, 6 + UP, yaw)
        yield from wait(sw, 0.4)
        a = status(sw)
        yield from hold(c, 1.1, move=(0, 1), jump=0.4)
        f = feet(c["own"])
        say("in the water: socket", a["socket"], "water", a["water"], "| out towards", yaw, "->", (round(f[0] - HX), round(f[1] - HY), round(f[2])))
    # a landing after the catch changes nothing
    say("caught", (yield from leap7(c, sw, "low", after=0.8)), "drum", drum_at(sw))
    say("again, from high", (yield from leap7(c, sw, "high", after=0.8)), "drum", drum_at(sw))


def solo_h_stray(sw, cast):
    """swats in from different places on the shelf; then the drum is left on the floor"""
    c = cast["host"]
    for dx in (-25, 0, 25):
        yield from reset(sw)
        x, y, z = drum_at(sw)
        put(c, HX + x + dx, HY + y + 50, 64 + UP, -90 - dx * 0.8)
        yield from wait(sw, 0.4)
        yield from hold(c, 1.6, swat=True)
        say("one swat, off centre", dx, "-> drum", drum_at(sw))
    yield from reset(sw)
    p = props(sw)["Hybrid_Drum"].get_editor_property("body")
    p.wake_all_rigid_bodies()
    p.add_impulse(_V(-3500, -3500, 5500), unreal.Name("None"), False)
    put(c, HX, HY - 400, UP, 90)
    t = now(sw)
    yield from wait(sw, 2.5)
    say("thrown on the floor", drum_at(sw))
    while now(sw) - t < 14 and drum_at(sw)[2] < 80:
        yield
    say("home after %.1f s" % (now(sw) - t), drum_at(sw))


# ------------------------------------------------------------------ two players
def far_put(c, x, y, z, yaw):
    """a guest put somewhere snaps back to its old facing once: put it twice"""
    for _ in range(2):
        put(c, x, y, z, yaw)
        yield from wait(c["world"], 0.35)


def both(sw, cast, note):
    a, b = status(sw), status(cast["client"]["world"])
    say(note, "| server", a, "| guest", b, "" if a["caught"] == b["caught"] and abs(a["lip"] - b["lip"]) < 4 and abs(a["socket"] - b["socket"]) < 0.06 and abs(a["pad"] - b["pad"]) < 2 else "<<< DIFFER")


def duo_h_guest(sw, cast):
    """the delayed guest does everything: drum in, low ledge, high ledge, the pop"""
    c, h = cast["client"], cast["host"]
    lag(cast, 80)
    put(h, HX - 60, HY - 420, 26, 60)
    yield from wait(sw, 1.0)
    for wet, frm in ((False, "low"), (False, "high"), (True, "high"), (True, "low")):
        yield from reset(sw)
        if wet:
            yield from drum_in(c, sw)
        put(c, *FROM[frm], 0)
        yield from wait(sw, 0.5)
        say("guest", "wet" if wet else "dry", frm, (yield from leap7(c, sw, frm, after=1.6)))
        both(sw, cast, "   both:")
        a, b = drum_at(sw), drum_at(c["world"])
        say("   drum server", a, "guest", b)
    lag(cast, 0)


def duo_h_friend(sw, cast):
    """a friend in the water is ballast, whichever of the two jumps; then two on the pump at once"""
    lag(cast, 80)
    for who, other in (("host", "client"), ("client", "host")):
        yield from reset(sw)
        yield from far_put(cast[other], HX + 430, HY - 20, 6 + 26, 180)
        yield from wait(sw, 0.8)
        both(sw, cast, other + " sits in the water")
        say(who, "from high", (yield from leap7(cast[who], sw, "high", after=1.4)))
        both(sw, cast, "   both:")
    yield from reset(sw)
    yield from far_put(cast["client"], HX, HY + 90, 4 + 26, 0)
    put(cast["host"], HX, HY - 70, 4 + 26, 0)
    yield from wait(sw, 0.6)
    g = [hold(cast["host"], 2.2, jump=0.4), hold(cast["client"], 2.2, jump=0.15)]
    while g:
        for q in list(g):
            try:
                next(q)
            except StopIteration:
                g.remove(q)
        yield
    both(sw, cast, "two jump on the pump together")
    lag(cast, 0)


def duo_h_leave(sw, cast):
    """the guest leaves out of the water; the host solves it; the guest joins again"""
    c, h = cast["client"], cast["host"]
    yield from reset(sw)
    yield from far_put(c, HX + 430, HY - 20, 6 + 26, 180)
    yield from wait(sw, 0.8)
    both(sw, cast, "guest in the water")
    cmd(c["world"], "disconnect", c["pc"])
    yield from wait(sw, 3.0)
    say("guest gone:", status(sw))
    yield from drum_in(h, sw)
    say("host, drum in, high", (yield from leap7(h, sw, "high", after=0.8)))
    hw = sw.get_path_name()
    other = [w for w in worlds() if w.get_path_name() != hw]
    cmd(other[0], "open 127.0.0.1:17777")
    t0, w2 = now(sw), None
    while now(sw) - t0 < 20 and not w2:
        yield
        for w in worlds():
            if w.get_path_name() != hw and w.get_name() == sw.get_name() and not _SL.is_server(w) and _GS.get_player_pawn(w, 0) and boiler(w):
                w2 = w
    say("back after %.1f s" % (now(sw) - t0), bool(w2))
    if w2:
        cast["client"]["world"] = w2
        for s in (0.4, 2.5):
            yield from wait(sw, s)
            both(sw, cast, "after %.1f s" % s)
            say("   drum server", drum_at(sw), "guest", drum_at(w2))
        yield from reset(sw, 2.5)
        both(sw, cast, "reset")
        say("   drum server", drum_at(sw), "guest", drum_at(w2))


TB.update({f.__name__: (f, 1) for f in (solo_h_abuse, solo_h_stray)})
TB.update({f.__name__: (f, 2) for f in (duo_h_guest, duo_h_friend, duo_h_leave)})


def solo_h_home(sw, cast):
    """the drum tipped every way, then a reset: is it whole and back each time?"""
    c, rnd = cast["host"], random.Random(5)
    put(c, HX, HY - 500, UP, 90)
    bad = 0
    for k in range(9):
        b = props(sw)["Hybrid_Drum"].get_editor_property("body")
        b.wake_all_rigid_bodies()
        b.add_impulse(_V(rnd.uniform(-3000, 3000), rnd.uniform(-4500, -500), rnd.uniform(1500, 4500)), unreal.Name("None"), False)
        b.add_angular_impulse_in_degrees(_V(rnd.uniform(-9e5, 9e5), rnd.uniform(-9e5, 9e5), 0), unreal.Name("None"), False)
        yield from wait(sw, 1.6)
        a = drum_at(sw)
        yield from reset(sw, 1.8)
        d = drum_at(sw)
        ok = math.dist(d, (425, 185, 87)) < 4
        bad += not ok
        say("from", a, "home", d, "" if ok else "<<< NOT HOME")
    say("not home:", bad, "of 9")


TB["solo_h_home"] = (solo_h_home, 1)


def solo_h_worst(sw, cast):
    """the cat between the camera and the pipe; the camera level; a landing from the front"""
    c = cast["host"]
    yield from reset(sw)
    yield from drum_in(c, sw)
    for name, x, y, yaw, pitch in (("worst_close", 75, 5, 12, -12), ("worst_level", 40, 0, 10, 2), ("worst_front", 20, -150, 60, -12)):
        put(c, HX + x, HY + y, 8 + UP, yaw, pitch=pitch)
        yield from wait(sw, 0.8)
        yield from hold(c, 2.2, jump=0.4, each=film(name, sw, 0.2))
    yield from leap7(c, sw, "low", after=0.6)
    for name, x, y, yaw, pitch in (("worst_close", 75, 5, 12, -12), ("worst_level", 40, 0, 10, 2), ("worst_front", 20, -150, 60, -12)):
        put(c, HX + x, HY + y, 8 + UP, yaw, pitch=pitch)
        yield from wait(sw, 0.8)
        d = os.path.join(FILM, name)
        unreal.AutomationLibrary.take_high_res_screenshot(960, 540, os.path.join(d, "99_caught.png"))
        yield from wait(sw, 0.4)
    put(c, CXB["Hybrid"], -160, UP, 90, pitch=-6)
    yield from wait(sw, 0.8)
    still("hybrid_front_caught")
    yield from wait(sw, 0.4)


TB["solo_h_worst"] = (solo_h_worst, 1)


def solo_old45(sw, cast):
    """bays 4 and 5 still answer as they did"""
    c = cast["host"]
    sx, sy = CXB["Striker"] - 160, 700
    for h, n in ((0.0, "walk off low"), (0.10, "short hop from low"), (0.4, "full from low")):
        cmd(sw, "cat.Toy.Reset Striker")
        put(c, sx - 175, sy, 183 + UP, 0)
        yield from wait(sw, 0.4)
        yield from hold(c, 0.1, move=(0, 1))
        yield from hold(c, 0.55, move=(0, 1), jump=h)
        yield from wait(sw, 1.8)
        say(n)
    cmd(sw, "cat.Toy.Reset Tank")
    yield from wait(sw, 1.5)
    for lab in ("Tank_Small_1", "Tank_Large"):
        o = where(props(sw)[lab])
        put(c, o.x, o.y + 54, 95 + UP, -90)
        yield from wait(sw, 0.4)
        yield from hold(c, 1.6, swat=True)
    yield from wait(sw, 2.0)
    cmd(sw, "cat.Toy.Status")
    yield from wait(sw, 0.2)


TB["solo_old45"] = (solo_old45, 1)


def solo_h_film2(sw, cast):
    """the overshoot with its white spray, and the close view again"""
    c = cast["host"]
    yield from reset(sw)
    put(c, HX + 75, HY + 5, 8 + UP, 12)
    yield from wait(sw, 1.0)
    yield from hold(c, 2.0, jump=0.4, each=film("close", sw, 0.2))
    yield from drum_in(c, sw)
    yield from leap7(c, sw, "high", each=film("over", sw))
    # turned round to see where the drum went, and in again
    put(c, HX + 60, HY + 130, 8 + UP, 10)
    yield from wait(sw, 0.8)
    yield from hold(c, 0.5, each=film("over_after", sw, 0.4))
    yield from drum_in(c, sw)


TB["solo_h_film2"] = (solo_h_film2, 1)


def duo_h_more(sw, cast):
    """the friend AND the drum; misses in a row; the guest drops out in the middle of a jump"""
    c, h = cast["client"], cast["host"]
    lag(cast, 80)
    yield from far_put(c, HX - 60, HY - 420, 26, 60)
    yield from reset(sw)
    yield from drum_in(h, sw)
    for k in range(3):
        put(h, HX, HY, 4 + UP, 0)
        yield from wait(sw, 0.3)
        yield from hold(h, 1.9, jump=0.4)
        both(sw, cast, "drum in, standing jump %d" % (k + 1))
    yield from far_put(c, HX + 430, HY + 40, 6 + 26, 180)
    yield from wait(sw, 0.8)
    both(sw, cast, "drum and friend in the water")
    say("host from high", (yield from leap7(h, sw, "high", after=1.6)))
    both(sw, cast, "   both:")
    say("   drum server", drum_at(sw), "guest", drum_at(c["world"]), "| friend at", tuple(round(v) for v in feet(c["own"])), "friend from boiler", (round(feet(c["own"])[0] - HX), round(feet(c["own"])[1] - HY)))
    yield from reset(sw)
    yield from drum_in(h, sw)
    yield from far_put(c, HX + 430, HY + 40, 6 + 26, 180)
    put(h, HX, HY, 4 + UP, 0)
    yield from wait(sw, 0.8)
    yield from hold(h, 1.9, jump=0.4)
    both(sw, cast, "drum and friend, host stands and jumps")
    yield from reset(sw)
    yield from far_put(c, FROM["low"][0], FROM["low"][1], FROM["low"][2] + 4, 0)
    yield from wait(sw, 0.5)
    yield from hold(c, 0.5, move=(0, 1), jump=0.4)
    lag(cast, 0)
    cmd(c["world"], "disconnect", c["pc"])
    yield from wait(sw, 3.0)
    say("guest left in the air:", status(sw))
    say("host from high", (yield from leap7(h, sw, "high", after=0.8)))


TB["duo_h_more"] = (duo_h_more, 2)


def solo_h_lost(sw, cast):
    """a drum on the floor goes home: soon when nobody is near, later beside a cat"""
    c = cast["host"]
    for near in (False, True):
        yield from reset(sw)
        b = props(sw)["Hybrid_Drum"].get_editor_property("body")
        b.wake_all_rigid_bodies()
        b.add_impulse(_V(-3500, -3500, 5500), unreal.Name("None"), False)
        put(c, HX, HY - 1000, UP, 90)
        yield from wait(sw, 2.0)
        d, t = drum_at(sw), now(sw)
        if near:
            put(c, HX + d[0] - 70, HY + d[1], UP, 0)
        trail = []
        while now(sw) - t < 22 and math.dist(drum_at(sw), (425, 185, 87)) > 6:
            if near:
                p = c["own"].get_actor_location()
                e = drum_at(sw)
                gap = math.dist((p.x - HX, p.y - HY, p.z), e)
                if not trail or now(sw) - trail[-1][0] > 0.99:
                    trail.append((now(sw), round(gap)))
            yield
        say("cat beside it" if near else "nobody near", "| lay at", d, "| after %.1f s at" % (now(sw) - t), drum_at(sw), "| cat to drum each second", [g for _, g in trail])


TB["solo_h_lost"] = (solo_h_lost, 1)


# ------------------------------------------------------------------ stage 03: the moving socket
def solo_h_heights(sw, cast):
    """dry, from the upper ledge, every length of jump: nothing may reach the socket. Then two in a row"""
    c = cast["host"]
    yield from reset(sw, 1.8)
    for j in (0.0, 0.03, 0.06, 0.1, 0.15, 0.2, 0.3, 0.4):
        r = yield from leap7(c, sw, "high", j, after=1.4)
        say("dry high, jump held", j, "CAUGHT <<<" if status(sw)["caught"] else "not caught", r)


def duo_h_ballast(sw, cast):
    """a friend as ballast: leaves before, leaves after, comes too late, comes on top of the drum; two on the pad"""
    c, h = cast["client"], cast["host"]
    lag(cast, 80)
    IN, OUT = (HX + 430, HY - 20, 6 + 26, 180), (HX - 60, HY - 420, 26, 60)
    yield from far_put(c, *OUT)
    yield from reset(sw, 1.8)
    # two on the pad: is the plate still?
    yield from far_put(c, HX, HY + 60, 4 + 26, 0)
    lo, hi = 99, 0
    put(h, HX, HY - 60, 4 + UP, 0)
    yield from wait(sw, 0.8)
    t = now(sw)
    while now(sw) - t < 1.5:
        for w in (sw, c["world"]):
            z = status(w)["pad"]
            lo, hi = min(lo, z), max(hi, z)
        if now(sw) - t > 0.7 and h.get("off") is None:
            h["off"] = 1
            put(h, *OUT)
        yield
    say("two on the pad, one leaves: plate between", lo, "and", hi)
    # ballast there: caught; then it leaves
    yield from far_put(c, *IN)
    yield from wait(sw, 1.6)
    both(sw, cast, "friend in the tank")
    say("host high", (yield from leap7(h, sw, "high", after=1.0)))
    yield from far_put(c, *OUT)
    yield from wait(sw, 2.0)
    both(sw, cast, "friend has left after the catch")
    # leaves before
    yield from reset(sw, 1.8)
    yield from far_put(c, *IN)
    yield from wait(sw, 1.6)
    both(sw, cast, "friend in again")
    yield from far_put(c, *OUT)
    yield from wait(sw, 0.2)
    say("friend just left, host high", (yield from leap7(h, sw, "high", after=1.6)))
    both(sw, cast, "   both:")
    # the drum and the friend together
    yield from reset(sw, 1.8)
    yield from drum_in(h, sw)
    yield from far_put(c, HX + 430, HY + 40, 6 + 26, 180)
    yield from wait(sw, 1.6)
    both(sw, cast, "drum and friend")
    say("host high", (yield from leap7(h, sw, "high", after=1.0)))
    both(sw, cast, "   both:")
    lag(cast, 0)


def duo_h_stack(sw, cast):
    """dry: both leap from the upper ledge together; and the delayed guest wins with the drum in"""
    c, h = cast["client"], cast["host"]
    lag(cast, 80)
    yield from reset(sw, 1.8)
    yield from far_put(c, FROM["high"][0], FROM["high"][1] + 45, FROM["high"][2] + 4, 0)
    put(h, FROM["high"][0], FROM["high"][1] - 45, FROM["high"][2], 0)
    yield from wait(sw, 0.6)
    g = [hold(q, 0.85, move=(0, 1), jump=0.4) for q in (h, c)]
    while g:
        for q in list(g):
            try:
                next(q)
            except StopIteration:
                g.remove(q)
        yield
    yield from wait(sw, 0.9)
    both(sw, cast, "two from the upper ledge together, dry")
    yield from wait(sw, 1.5)
    lag(cast, 0)


TB.update({"solo_h_heights": (solo_h_heights, 1), "duo_h_ballast": (duo_h_ballast, 2), "duo_h_stack": (duo_h_stack, 2)})


def solo_h_travel(sw, cast):
    """the socket's ride as the cat sees it: from the shelf at the swat, then the worst places on the pad, dry, ready and caught"""
    c = cast["host"]
    WORST = (("front_edge", 20, -150, 60, -12), ("close", 75, 5, 12, -12), ("level", 40, 0, 10, 2), ("shelf_side", 60, 170, -20, -12))

    def worst(tag):
        for name, x, y, yaw, pitch in WORST:
            put(c, HX + x, HY + y, 4 + UP, yaw, pitch=pitch)
            yield from wait(sw, 0.7)
            os.makedirs(os.path.join(FILM, "s3_worst"), exist_ok=True)
            unreal.AutomationLibrary.take_high_res_screenshot(960, 540, os.path.join(FILM, "s3_worst", name + "_" + tag + ".png"))
            yield from wait(sw, 0.3)
    yield from reset(sw, 1.8)
    yield from worst("1dry")
    x, y, z = drum_at(sw)
    put(c, HX + x, HY + y + 52, 64 + UP, -90)
    yield from wait(sw, 0.6)
    yield from hold(c, 3.0, swat=True, each=film("s3_travel", sw, 0.2))
    say("after the swat", status(sw), drum_at(sw))
    yield from worst("2ready")
    say("ready, from high", (yield from leap7(c, sw, "high", after=1.0)))
    yield from worst("3caught")


TB["solo_h_travel"] = (solo_h_travel, 1)


def crossing(c, sw, secs, worlds, each=None):
    """walk straight ahead; slowest speed once moving, and how often the plate changed direction, on each machine"""
    slow, turns, last, way = 9999, [0] * len(worlds), [None] * len(worlds), [0] * len(worlds)
    t = now(sw)
    g = hold(c, secs, move=(0, 1), each=each)
    while True:
        try:
            next(g)
        except StopIteration:
            break
        if 0.6 < now(sw) - t < secs - 0.1:
            slow = min(slow, c["own"].get_velocity().length())
        for i, w in enumerate(worlds):
            z = status(w)["pad"]
            if last[i] is not None and abs(z - last[i]) > 0.05:
                d = 1 if z > last[i] else -1
                turns[i] += d != way[i]
                way[i] = d
            last[i] = z
        yield
    return "slowest %d cm/s, plate changed direction %s times (2 = down and up)" % (slow, turns)


def solo_h_cross(sw, cast):
    """walk right over the pad, square and diagonal, from all sides: does an edge stop the cat, does the plate flicker"""
    c = cast["host"]
    yield from reset(sw, 1.8)
    for name, x, y, yaw in (("from the front", -20, -380, 90), ("from the back", -20, 400, -90), ("diagonal", -200, -300, 55), ("other diagonal", 60, -360, 115)):
        put(c, HX + x, HY + y, UP, yaw)
        yield from wait(sw, 0.6)
        r = yield from crossing(c, sw, 3.4, (sw,))
        say(name, r, "ends", tuple(round(v) for v in feet(c["own"])), status(sw))


def solo_h_walkfilm(sw, cast):
    """matched: before, on, off, then a floor jump, with the gauge in view"""
    c = cast["host"]
    yield from reset(sw, 1.8)
    put(c, HX - 60, HY - 330, UP, 55, pitch=-8)
    yield from wait(sw, 0.6)
    yield from hold(c, 1.5, move=(0, 1), each=film("s3_walk", sw, 0.3))
    say("on", status(sw))
    yield from hold(c, 1.2, move=(0, -1), each=film("s3_walkoff", sw, 0.3))
    yield from wait(sw, 0.6)
    say("off", status(sw))
    put(c, HX, HY - 20, 4 + UP, 25, pitch=-8)
    yield from wait(sw, 0.6)
    yield from hold(c, 1.8, jump=0.4, each=film("s3_hop", sw, 0.3))


def duo_h_cross(sw, cast):
    """one cat stands on the pad while the delayed other walks over it"""
    c, h = cast["client"], cast["host"]
    lag(cast, 80)
    yield from reset(sw, 1.8)
    put(h, HX - 70, HY + 60, 4 + UP, 0)
    yield from far_put(c, HX + 30, HY - 380, 26, 90)
    yield from wait(sw, 0.8)
    say("guest walks over, host stands on it:", (yield from crossing(c, sw, 3.4, (sw, c["world"]))), "(0 = never moved)")
    put(h, HX - 60, HY - 420, UP, 60)
    yield from far_put(c, HX + 30, HY - 380, 26, 90)
    yield from wait(sw, 0.8)
    say("guest walks over alone:", (yield from crossing(c, sw, 3.4, (sw, c["world"]))))
    lag(cast, 0)


TB.update({"solo_h_cross": (solo_h_cross, 1), "solo_h_walkfilm": (solo_h_walkfilm, 1), "duo_h_cross": (duo_h_cross, 2)})


def duo_h_latejoin(sw, cast):
    """the guest leaves out of the water; the host solves it; the guest joins again"""
    c, h = cast["client"], cast["host"]
    yield from reset(sw)
    yield from far_put(c, HX + 430, HY - 20, 6 + 26, 180)
    yield from wait(sw, 0.8)
    both(sw, cast, "guest in the water")
    cmd(c["world"], "disconnect", c["pc"])
    yield from wait(sw, 3.0)
    say("guest gone:", status(sw))
    yield from drum_in(h, sw)
    say("ready, not caught:", status(sw))
    hw = sw.get_path_name()
    other = [w for w in worlds() if w.get_path_name() != hw]
    cmd(other[0], "open 127.0.0.1:17777")
    t0, w2 = now(sw), None
    while now(sw) - t0 < 20 and not w2:
        yield
        for w in worlds():
            if w.get_path_name() != hw and w.get_name() == sw.get_name() and not _SL.is_server(w) and _GS.get_player_pawn(w, 0) and boiler(w):
                w2 = w
    say("back after %.1f s" % (now(sw) - t0), bool(w2))
    if w2:
        cast["client"]["world"] = w2
        for s in (0.4, 2.5):
            yield from wait(sw, s)
            both(sw, cast, "after %.1f s" % s)
            say("   drum server", drum_at(sw), "guest", drum_at(w2))
        yield from reset(sw, 2.5)
        both(sw, cast, "reset")
        say("   drum server", drum_at(sw), "guest", drum_at(w2))


TB["duo_h_latejoin"] = (duo_h_latejoin, 2)
