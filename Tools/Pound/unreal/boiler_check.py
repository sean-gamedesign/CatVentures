# boiler_check.py: the boiler room in Pound_Facility, played with real input.  (2026-12-23)
#   exec(open(".../boiler_check.py").read(), globals()); tb("solo_b_look")   # any name in TB; see toybench_check.py
# Places are the room's own: middle of the floor (0, 0, 0), +y north, +x west. In the world the room stands turned 180.
exec(open(r"C:\Projects\CatVentures\Tools\Pound\unreal\hybrid_play.py").read(), globals())
OX, OY, OZ = 4725.0, 1575.0, -494.0
BOIL = r"C:\Projects\CatVentures\Saved\Pound\Boiler"
PAD = (-30, 35)
STOCK = ("rack_0", "rack_1", "trolley", "sling", "basket")


def loc(v):
    return OX - v.x, OY - v.y, v.z - OZ


def bfeet(p):
    x, y, z = loc(p.get_actor_location())
    return x, y, z - 22.0


def machine(w):
    for a in _GS.get_all_actors_of_class(w, unreal.CatBoilerRoom):
        return a


def bar(w, n):
    return tuple(round(v) for v in loc(where(props(w)["Boiler_" + ("Barrel_" + n if n in STOCK else n)])))


def in_tank(p):
    return abs(p[0] - 60) < 110 and abs(p[1] - 344) < 79 and p[2] < 90


def bst(w):
    m = machine(w)
    z = lambda n: loc(part(m, n).get_world_location())[2]
    mo = loc(part(m, "Mouth").get_world_location())
    return {"units": round((part(m, "Water").get_world_scale().z * 100 - 14) / 10, 1), "socket": (round((mo[0] + 178) * 0.174 + (mo[1] - 50) * 0.985), round(mo[2] - 15)),
            "lip": round(z("Pipe") + 1), "caught": bool(m.is_water_connected()), "cart": round(loc(part(m, "CartBed").get_world_location())[0]), "sling": round(z("SlingPan") + 23),
            "pour": part(m, "Pour").is_visible()}


def stock(w):
    return {n: bar(w, n) for n in STOCK}


def breset(sw, s=2.8):
    cmd(sw, "cat.Boiler.Reset")
    yield from wait(sw, s)


def bput(c, x, y, z, yaw, pitch=-12):
    put(c, OX - x, OY - y, OZ + z + UP, yaw + 180, pitch=pitch)


def shot(folder, n, w=1920, h=1080):
    d = os.path.join(BOIL, folder)
    os.makedirs(d, exist_ok=True)
    unreal.AutomationLibrary.take_high_res_screenshot(w, h, os.path.join(d, n + ".png"))


VIEWS = (("a_tunnel_south_door", -112, -560, 0, 90, -8), ("b_south_door", -112, -400, 0, 90, -8), ("c_inside", -112, -260, 0, 80, -8),
         ("d_east_door", -540, 337, 0, 0, -8), ("e_east_inside", -400, 330, 0, -20, -8), ("f_floor_middle", 20, -240, 0, 60, -4))


def solo_b_before(sw, cast):
    c = cast["host"]
    cmd(sw, "cat.Opening.Auto 0")
    for n, x, y, z, yaw, p in VIEWS:
        bput(c, x, y, z, yaw, p)
        yield from wait(sw, 1.6)
        shot("before", n)
        yield from wait(sw, 0.5)
        say(n, tuple(round(v) for v in bfeet(c["own"])))


TB.update({"solo_b_before": (solo_b_before, 1)})


LOOK = VIEWS + (("g_step", 290, -285, 118, 75, -14), ("h_chest", 200, -140, 45, 60, -8), ("i_brake", 135, 118, 155, 90, -14), ("j_deck_south", 200, -40, 155, 60, -10),
                ("k_gantry", 380, 120, 300, 200, -18), ("l_paddle", 20, 206, 0, 60, -8), ("m_jump", 170, 35, 155, 180, -14), ("n_pump", 40, 35, 4, 180, -4))


def solo_b_look(sw, cast):
    """what the player sees from the doors and beside each part, at rest"""
    c = cast["host"]
    cmd(sw, "cat.Opening.Auto 0")
    bput(c, -112, -400, 0, 90)
    yield from breset(sw)
    say("at rest", bst(sw), stock(sw), "chock", bar(sw, "Chock"))
    for n, x, y, z, yaw, p in LOOK:
        bput(c, x, y, z, yaw, p)
        yield from wait(sw, 1.0)
        shot("look", n, 960, 540)
        yield from wait(sw, 0.35)
    say("after the tour", bst(sw), stock(sw), "chock", bar(sw, "Chock"))


TB["solo_b_look"] = (solo_b_look, 1)


# ------------------------------------------------------------------ one restraint at a time
def film(folder, w, every=0.12, size=(960, 540)):
    d = os.path.join(BOIL, folder)
    os.makedirs(d, exist_ok=True)
    for f in os.listdir(d):
        if f.endswith(".png"):
            os.remove(os.path.join(d, f))
    st = {"t": -9.0, "n": 0, "t0": now(w)}

    def snap(_e=0.0):
        if now(w) - st["t"] >= every:
            st["t"] = now(w)
            unreal.AutomationLibrary.take_high_res_screenshot(size[0], size[1], os.path.join(d, "%03d_%05.2f.png" % (st["n"], now(w) - st["t0"])))
            st["n"] += 1
    return snap


def swat_from(c, sw, x, y, z, yaw, n=6, done=None, each=None, pitch=-12, after=0.9):
    """stand there, swat until done() says so; returns the number of swats"""
    bput(c, x, y, z, yaw, pitch)
    yield from wait(sw, 0.4)
    for k in range(n):
        yield from hold(c, after, swat=True, each=each)
        if done and done():
            return k + 1
    return 0


def out_of_seat(sw):
    p = bar(sw, "Chock")
    return math.dist(p, (360, -213, 145)) > 13


def pull_chock(c, sw, each=None):
    n = yield from swat_from(c, sw, 304, -213, 118, 0, done=lambda: out_of_seat(sw), each=each)
    say("   chock out after", n, "swat(s), lies at", bar(sw, "Chock"))


def ride_brake(c, sw, secs=4.0, each=None):
    bput(c, 135, 60, 155, 90, -14)
    yield from wait(sw, 0.3)
    t = now(sw)
    while now(sw) - t < 1.0 and bfeet(c["own"])[1] < 108:
        c.setdefault("sub", sub_of(c["world"])).inject_input_vector_for_action(_IA["Move"], _V(0, 0.6, 0), [], [])
        yield
    yield from hold(c, secs, each=each)


def tip_basket(c, sw, each=None):
    off = lambda: math.hypot(bar(sw, "basket")[0] - 296, bar(sw, "basket")[1] - 142) > 30
    n = yield from swat_from(c, sw, 342, 110, 300, 145, done=off, each=each, pitch=-14)
    say("   basket empty after", n, "swat(s), its barrel at", bar(sw, "basket"))


def quiet(sw, secs=14):
    """until nothing is on its way and the socket stands still"""
    t, was = now(sw), None
    while now(sw) - t < secs:
        yield from wait(sw, 0.5)
        s = (bst(sw)["units"], bst(sw)["socket"], bst(sw)["cart"], bst(sw)["sling"], tuple(in_tank(p) for p in stock(sw).values()))
        if s == was and not any(p[0] > 171 and 84 < p[2] < 134 and p[1] > -190 for p in stock(sw).values()):
            return
        was = s


def solo_b_stock(sw, cast, pics=None):
    """each restraint on its own: what lets go, how long until it is in the tank"""
    c = cast["host"]
    cmd(sw, "cat.Opening.Auto 0")
    for name, act in (("rack", pull_chock), ("trolley", ride_brake), ("basket", tip_basket)):
        yield from breset(sw)
        t = now(sw)
        yield from act(c, sw, each=film("st_" + name, sw, 0.5) if pics else None)
        while now(sw) - t < 24 and bst(sw)["units"] < {"rack": 2, "trolley": 2, "basket": 1}[name]:
            yield
        say(name, "in the tank after %.1f s" % (now(sw) - t), bst(sw), stock(sw))
    # let the trolley go halfway, step off, step on
    yield from breset(sw)
    yield from ride_brake(c, sw, 0.6)
    bput(c, 135, 20, 155, 90)
    yield from wait(sw, 0.6)
    a = bst(sw)["cart"]
    yield from wait(sw, 1.0)
    say("brake: stopped at", a, "a second later", bst(sw)["cart"], "barrel", bar(sw, "trolley"))
    yield from ride_brake(c, sw, 2.5)
    say("   and on again to", bst(sw)["cart"])


TB["solo_b_stock"] = (solo_b_stock, 1)


# ------------------------------------------------------------------ jumps
OFF = {"floor": (-30, -170, 0, 90), "chest": (100, -140, 45, 127), "deck": (150, 35, 155, 180)}     # x, y, z, yaw


def hop_at(sw):
    return machine(sw).get_editor_property("hop_fall") if False else None


def sprays(sw):
    return sum(1 for q in machine(sw).get_components_by_class(unreal.StaticMeshComponent) if q.get_name().startswith("Spray_") and q.is_visible())


def jumpb(c, sw, frm, jump=0.4, run=0.1, each=None, after=1.9):
    x, y, z, yaw = OFF[frm]
    bput(c, x, y, z, yaw)
    yield from wait(sw, 0.45)
    sub = c.setdefault("sub", sub_of(c["world"]))
    t, air, top, high, wet, land = now(sw), False, 0, 0, 0, None
    cm = c["own"].get_editor_property("character_movement")
    pipe = part(machine(sw), "Pipe")
    while now(sw) - t < 2.6:
        e, f = now(sw) - t, bfeet(c["own"])
        if math.hypot(f[0] - PAD[0], f[1] - PAD[1]) > 45:
            sub.inject_input_vector_for_action(_IA["Move"], _V(0, 1.0, 0), [], [])
        if run <= e < run + jump:
            sub.inject_input_vector_for_action(_IA["Jump"], _V(1.0, 0, 0), [], [])
        high = max(high, f[2])
        if each:
            each(e)
        fall = cm.is_falling()
        air |= fall
        if air and not fall and e > run + 0.1 and f[2] < 40:
            break
        yield
    t = now(sw)
    while now(sw) - t < after:
        top = max(top, loc(pipe.get_world_location())[2])
        n = sprays(sw)
        wet = max(wet, n)
        if n and land is None:
            land = now(sw) - t
        if each:
            each(0)
        yield
    return "feet reached %d, peak lip %d, drops %d from %.2f s, %s" % (high, top, wet, land or -1, bst(sw))


def solo_b_dry(sw, cast):
    """walking is dry; every jump gives water; quick hops too"""
    c = cast["host"]
    cmd(sw, "cat.Opening.Auto 0")
    yield from breset(sw)
    wet = 0
    for a, b in (((130, 35), 180), ((-30, -120), 90), ((-30, 190), 270), ((90, 160), 215)):       # over the plate and off it, four ways
        bput(c, a[0], a[1], 0, b)
        yield from wait(sw, 0.3)
        t = now(sw)
        while now(sw) - t < 1.6:
            c.setdefault("sub", sub_of(c["world"])).inject_input_vector_for_action(_IA["Move"], _V(0, 1.0, 0), [], [])
            wet = max(wet, sprays(sw))
            yield
    say("walked over it four ways: most drops seen", wet)
    bput(c, -30, 35, 4, 180)
    yield from wait(sw, 0.6)
    for j in (0.02, 0.05, 0.15, 0.4):
        wet = 0
        def see(_e):
            nonlocal wet
            wet = max(wet, sprays(sw))
        yield from hold(c, 1.3, jump=j, each=see)
        say("hop on the plate, jump held", j, "drops", wet, bst(sw)["lip"])
    # hop, hop, hop
    seen = []
    for k in range(5):
        wet = 0
        yield from hold(c, 0.75, jump=0.03, each=see)
        seen.append(wet)
    say("five quick hops, drops each", seen)
    for frm in ("floor", "chest", "deck"):
        for j in (0.0, 0.05, 0.4):
            if frm != "floor" or j:
                say(frm, "jump", j, (yield from jumpb(c, sw, frm, j, after=1.2)))


TB["solo_b_dry"] = (solo_b_dry, 1)


def solo_b_seat(sw, cast):
    """the chock after a reset, second by second; the basket swat from three places"""
    c = cast["host"]
    cmd(sw, "cat.Opening.Auto 0")
    bput(c, -112, -260, 0, 90)
    yield from pull_chock(c, sw)
    yield from wait(sw, 1.0)
    cmd(sw, "cat.Boiler.Reset")
    for _ in range(8):
        yield from wait(sw, 0.4)
        say("chock", bar(sw, "Chock"), "rack", bar(sw, "rack_0"))
    for x, y in ((342, 110), (345, 128), (344, 100)):
        yield from breset(sw)
        yaw = math.degrees(math.atan2(142 - y, 296 - x))
        n = yield from swat_from(c, sw, x, y, 300, yaw, n=3, done=lambda: math.hypot(bar(sw, "basket")[0] - 296, bar(sw, "basket")[1] - 142) > 30)
        yield from wait(sw, 3)
        say("basket from", (x, y), "swats", n, bar(sw, "basket"), bst(sw))


TB["solo_b_seat"] = (solo_b_seat, 1)


# ------------------------------------------------------------------ visits: nothing below sets a position, a facing, a camera or a prop
class Cat(Player):
    """Input only, from a door on. at() and view() are in the room's own coordinates."""
    def at(self):
        return bfeet(self.c["own"])

    def view(self):
        return self.c["pc"].get_control_rotation().yaw - 180.0

    def begin(self, door="south"):
        cmd(self.w, "cat.Boiler.Reset")
        cmd(self.w, "cat.Boiler.Go " + door)
        yield from self.rest(2.6)
        self.t0 = now(self.w)
        say("at the", door, "door", tuple(round(v) for v in self.at()), bst(self.w))
        yield from self.learn()
        if door == "south":
            yield from self.walk(-112, -330)
        else:
            yield from self.walk(-330, 337)
            yield from self.walk(-300, -200)
            yield from self.walk(-112, -300)

    def paw(self, x, y, near, n=5, done=None):
        """walk up to a thing and swat it until done()"""
        for k in range(n):
            t = now(self.w)
            yield from self.face(x, y)
            while now(self.w) - t < 1.6 and self.dist(x, y) > near:
                self.turn(x, y)
                self.press(_IA["Move"], 0.0, 0.6)
                yield from self.frame()
            yield from self.rest(0.2)
            self.press(IA_SWAT)
            yield from self.rest(0.9)
            if done and done():
                return k + 1
        return 0

    def to_chest(self):
        for _ in range(3):
            yield from self.walk(20, -240)
            if (yield from self.leap(130, -140, 95, 45, jump=0.1, name="floor to chest")):
                return True

    def to_step(self):
        yield from self.to_chest()
        for _ in range(3):
            yield from self.walk(180, -165, tol=14)
            if (yield from self.leap(296, -190, 95, 118, jump=0.15, name="chest to step")):
                return True

    def chock(self):
        yield from self.to_step()
        n = yield from self.paw(352, -213, 50, done=lambda: out_of_seat(self.w))
        say("   chock out after", n, "swat(s), at %.0f s" % (now(self.w) - self.t0), "watched from", tuple(round(v) for v in self.at()))

    def to_deck(self):
        """from the chest or the step"""
        for _ in range(3):
            if self.at()[2] < 30:
                yield from self.to_chest()
            yield from self.walk(180, -160, tol=16)
            if (yield from self.leap(190, 0, 115, 155, name="up to the deck")):
                return True

    def brake(self, secs=2.4):
        yield from self.walk(135, 20, tol=16)
        yield from self.walk(135, 112, tol=16, secs=3)
        yield from self.rest(secs)
        say("   trolley at", bst(self.w)["cart"], "at %.0f s" % (now(self.w) - self.t0))

    def basket(self):
        for _ in range(3):
            yield from self.walk(215, 10, tol=16)
            if (yield from self.leap(385, 10, 130, 300, name="deck to gantry")):
                break
        yield from self.walk(378, 80, tol=14, secs=3)
        n = yield from self.paw(296, 142, 58, done=lambda: math.hypot(bar(self.w, "basket")[0] - 296, bar(self.w, "basket")[1] - 142) > 30)
        say("   basket empty after", n, "swat(s), at %.0f s" % (now(self.w) - self.t0))

    def down(self):
        """from the gantry to the deck"""
        yield from self.walk(350, 20, tol=16, secs=3)
        yield from self.walk(230, 20, tol=30, secs=3)

    def pump(self, name, jump=0.4, near=170):
        yield from self.leap(PAD[0], PAD[1], near, 6, jump=jump, stop=45, name=name)
        yield from self.rest(2.2)
        s = bst(self.w)
        say("=>", name, s, "at %.0f s" % (now(self.w) - self.t0))
        return s["caught"]

    def settle(self):
        t = now(self.w)
        g = quiet(self.w)
        while now(self.w) - t < 14:
            try:
                next(g)
            except StopIteration:
                break
            if self.snap:
                self.snap()
            yield


def solo_b_visit_high(sw, cast, pics=None):
    """rack and trolley, four units, the big jump"""
    cmd(sw, "cat.Opening.Auto 0")
    p = Cat(sw, cast["host"], film(pics, sw, 0.5) if pics else None)
    yield from p.begin("south")
    yield from p.chock()
    yield from p.rest(2.0)
    yield from p.to_deck()
    yield from p.brake()
    yield from p.settle()
    yield from p.walk(160, 35, tol=14)
    yield from p.pump("deck, full")
    yield from p.rest(3.5)
    say("main", bst(sw))


def solo_b_visit_low(sw, cast, pics=None):
    """from the east door: trolley and sling, three units; the big jump blows, the smaller one from the chest is caught"""
    cmd(sw, "cat.Opening.Auto 0")
    p = Cat(sw, cast["host"], film(pics, sw, 0.5) if pics else None)
    yield from p.begin("east")
    yield from p.to_chest()
    yield from p.to_deck()
    yield from p.brake()
    yield from p.basket()
    yield from p.rest(3.0)
    yield from p.down()
    yield from p.settle()
    say("loaded", bst(sw), stock(sw))
    yield from p.walk(160, 35, tol=14)
    yield from p.pump("deck, full: too strong")
    yield from p.to_chest()
    yield from p.pump("chest, full", near=190)


TB.update({"solo_b_visit_high": (solo_b_visit_high, 1), "solo_b_visit_low": (solo_b_visit_low, 1)})


def _filmed(f, folder):
    def run(sw, cast):
        yield from f(sw, cast, folder)
    return run


TB.update({"solo_b_film_high": (_filmed(solo_b_visit_high, "v_high"), 1), "solo_b_film_low": (_filmed(solo_b_visit_low, "v_low"), 1), "solo_b_film_stock": (_filmed(solo_b_stock, "x"), 1)})


# ------------------------------------------------------------------ wrong loads, recovery, escapes
def crane(c, sw, secs=0.8):
    """onto its pedal from the floor, by walking"""
    bput(c, 20, 100, 0, 90)
    yield from wait(sw, 0.3)
    yield from hold(c, 0.45, move=(0, 1))
    yield from hold(c, secs)


def load(c, sw, *acts):
    yield from breset(sw)
    for a in acts:
        yield from a(c, sw)
    yield from quiet(sw)


def solo_b_wrong(sw, cast):
    """everything in, too much, brought back one at a time, then caught; and each load against both strokes"""
    c = cast["host"]
    cmd(sw, "cat.Opening.Auto 0")
    yield from load(c, sw, pull_chock, ride_brake, tip_basket)
    say("everything", bst(sw), stock(sw))
    say("  deck full:", (yield from jumpb(c, sw, "deck", after=1.4)))
    for k in range(5):
        if bst(sw)["units"] <= 4.3:
            break
        yield from crane(c, sw)
        bput(c, -200, -200, 0, 90)
        yield from wait(sw, 4.0)
        say("  crane", k + 1, bst(sw), stock(sw))
    say("  deck full:", (yield from jumpb(c, sw, "deck", after=1.4)))


def solo_b_loads(sw, cast):
    c = cast["host"]
    cmd(sw, "cat.Opening.Auto 0")
    for name, acts, tries in (("rack alone, 2", (pull_chock,), ("chest", "deck")), ("rack and trolley, 4: low stroke", (pull_chock, ride_brake), ("chest",)),
                              ("trolley and sling, 3: strong", (ride_brake, tip_basket), ("deck", "floor", "chest"))):
        yield from load(c, sw, *acts)
        for f in tries:
            say(name, f, (yield from jumpb(c, sw, f, after=1.4)))


def solo_b_escape(sw, cast):
    """walk and jump out of every place a cat could be caught in; best of four directions"""
    c = cast["host"]
    cmd(sw, "cat.Opening.Auto 0")
    yield from breset(sw)
    for n, x, y, z in (("channel start", 379, -100, 84), ("channel middle", 379, 60, 84), ("bend", 385, 385, 84), ("channel north", 230, 379, 84), ("tank", 60, 330, 5),
                       ("tank corner", 150, 400, 5), ("behind the deck legs", 300, 200, 0), ("behind the rack", 420, -380, 0), ("under the channel", 379, 0, 0),
                       ("basin", -411, 150, 4), ("behind the tank", -80, 400, 0), ("behind the gauge", -240, 120, 0), ("north-west corner", 425, 420, 0), ("rack shelf", 379, -280, 175)):
        got = []
        for yaw in (180, 270, 0, 90):
            bput(c, x, y, z, yaw)
            yield from wait(sw, 0.25)
            yield from hold(c, 1.1, move=(0, 1), jump=0.4)
            yield from wait(sw, 0.5)
            f = bfeet(c["own"])
            got.append((round(f[0]), round(f[1]), round(f[2])))
        say(n, "OUT" if max(math.hypot(g[0] - x, g[1] - y) for g in got) > 110 else "<<< STUCK?", got)


def solo_b_random(sw, cast, secs=50, seed=3):
    """a cat with no plan: anything lost, not finite, or out of the room?"""
    c, rnd = cast["host"], random.Random(seed)
    cmd(sw, "cat.Opening.Auto 0")
    yield from breset(sw)
    spots = ((200, -140, 45, 30), (290, -200, 118, 0), (200, 40, 155, 60), (380, 100, 300, 200), (20, 100, 0, 90), (60, 330, 5, 0), (-30, 35, 4, 0), (290, 150, 155, 90))
    t0, worst = now(sw), 0
    while now(sw) - t0 < secs:
        bput(c, *rnd.choice(spots))
        for _ in range(3):
            yield from hold(c, rnd.uniform(0.3, 0.9), move=(rnd.uniform(-1, 1), rnd.uniform(-1, 1)), jump=rnd.choice((0, 0, 0.1, 0.4)), swat=rnd.random() < 0.5, grab=rnd.random() < 0.3)
        for n, p in stock(sw).items():
            if max(abs(p[0]), abs(p[1])) > 440 or not -5 < p[2] < 440:
                worst += 1
                say("   outside: %s %s at %.0f s" % (n, p, now(sw) - t0))
    yield from hold(c, 0.2)
    bput(c, -300, -300, 0, 45)
    yield from wait(sw, 14)
    say("after it all", bst(sw), stock(sw), "times outside", worst)
    yield from breset(sw, 3.2)
    say("reset", bst(sw), stock(sw), "chock", bar(sw, "Chock"))


TB.update({f.__name__: (f, 1) for f in (solo_b_wrong, solo_b_loads, solo_b_escape, solo_b_random)})


# ------------------------------------------------------------------ frame rate
def solo_b_slow(sw, cast):
    was = _SL.get_console_variable_float_value("t.MaxFPS")
    cmd(sw, "t.MaxFPS 30")
    try:
        yield from solo_b_visit_high(sw, cast)
        c = cast["host"]
        yield from load(c, sw, ride_brake, tip_basket)
        for f in ("deck", "chest"):
            say("30 fps, 3 units", f, (yield from jumpb(c, sw, f, after=1.4)))
    finally:
        cmd(sw, "t.MaxFPS %g" % was)


def solo_b_perf(sw, cast):
    c = cast["host"]
    cmd(sw, "cat.Opening.Auto 0")

    def run(tag, gen):
        d = []
        for _ in gen:
            d.append(_GS.get_world_delta_seconds(sw))
            yield
        d.sort()
        say(tag, "frames %d, middle %.1f ms, 99%% %.1f ms, worst %.1f ms" % (len(d), d[len(d) // 2] * 1e3, d[int(len(d) * .99)] * 1e3, d[-1] * 1e3))
    yield from breset(sw)
    for tag, x, y, yaw in (("tunnel, looking away", -112, -700, 270), ("south door, at rest", -112, -400, 90), ("east door, at rest", -400, 337, 0), ("middle", 20, -240, 60)):
        bput(c, x, y, 0, yaw)
        yield from wait(sw, 1.5)
        yield from run(tag, hold(c, 3))
    yield from run("rack going", pull_chock(c, sw))
    yield from run("trolley", ride_brake(c, sw))
    yield from quiet(sw)
    yield from run("caught, water running", jumpb(c, sw, "deck", after=4))
    bput(c, -112, -400, 0, 90)
    yield from run("south door, water running", hold(c, 3))


TB.update({f.__name__: (f, 1) for f in (solo_b_slow, solo_b_perf)})


# ------------------------------------------------------------------ two machines
def bboth(sw, cast, tag):
    w = cast["client"]["world"]
    a, b = stock(sw), stock(w)
    say(tag, "| host", bst(sw), "| guest", bst(w), "| barrels apart by at most", round(max(math.dist(a[n], b[n]) for n in a)), "cm, chock", round(math.dist(bar(sw, "Chock"), bar(w, "Chock"))))


def bgo(c, x, y, z, yaw):
    yield from far_put(c, OX - x, OY - y, OZ + z + UP + 2, yaw + 180)


def together(*gens):
    g = list(gens)
    while g:
        for q in list(g):
            try:
                next(q)
            except StopIteration:
                g.remove(q)
        yield


def duo_b_guest(sw, cast):
    """the guest, 80 ms away, plays the whole room by input"""
    c, h = cast["client"], cast["host"]
    cmd(sw, "cat.Opening.Auto 0")
    lag(cast, 80)
    bput(h, -300, -300, 0, 45)
    yield from breset(sw)
    yield from bgo(c, -112, -330, 0, 90)
    p = Cat(sw, c)
    p.t0 = now(sw)
    yield from p.learn()
    yield from p.chock()
    bboth(sw, cast, "guest had the chock")
    yield from p.rest(1.5)
    yield from p.to_deck()
    yield from p.brake()
    bboth(sw, cast, "trolley")
    yield from p.settle()
    yield from p.walk(160, 35, tol=14)
    bboth(sw, cast, "loaded")
    yield from p.pump("guest, deck, full")
    bboth(sw, cast, "after")
    lag(cast, 0)


def duo_b_pair(sw, cast):
    """friends: one on the brake and one on the crane; a friend in the tank as a unit; both on the pump at once"""
    c, h = cast["client"], cast["host"]
    cmd(sw, "cat.Opening.Auto 0")
    lag(cast, 80)
    yield from breset(sw)
    yield from bgo(c, 20, 206, 4, 90)
    yield from ride_brake(h, sw, 3.0)
    yield from quiet(sw)
    bboth(sw, cast, "brake while the guest stands on the crane pedal")
    say("   ", stock(sw))
    yield from breset(sw)
    yield from bgo(c, -200, -200, 0, 0)
    yield from ride_brake(h, sw, 3.0)
    yield from quiet(sw)
    yield from bgo(c, 90, 330, 6, 270)
    yield from wait(sw, 2.5)
    bboth(sw, cast, "trolley plus the friend in the tank")
    say("host", (yield from jumpb(h, sw, "chest", after=1.4)))
    bboth(sw, cast, "after")
    yield from bgo(c, -200, -200, 0, 0)
    yield from wait(sw, 1.5)
    bboth(sw, cast, "the friend has left; still connected")
    yield from breset(sw)
    yield from bgo(c, 150, 80, 155, 180)
    bput(h, 150, 0, 155, 180)
    yield from wait(sw, 0.5)
    yield from together(hold(h, 0.8, move=(0, 1), jump=0.4), hold(c, 0.8, move=(0, 1), jump=0.4))
    yield from wait(sw, 1.0)
    bboth(sw, cast, "both jump, dry")
    lag(cast, 0)


def rejoin(sw, cast):
    hw = sw.get_path_name()
    other = [w for w in worlds() if w.get_path_name() != hw]
    cmd(other[0], "open 127.0.0.1:17777")
    t0 = now(sw)
    while now(sw) - t0 < 25:
        yield
        for w in worlds():
            if w.get_path_name() != hw and w.get_name() == sw.get_name() and not _SL.is_server(w) and _GS.get_player_pawn(w, 0) and machine(w):
                cast["client"]["world"] = w
                say("back after %.1f s" % (now(sw) - t0))
                return True
    say("<<< did not come back")
    return False


def duo_b_leave(sw, cast):
    """the guest drops out while standing on the brake; the host goes on; the guest joins with it half done, and again when it runs"""
    c, h = cast["client"], cast["host"]
    cmd(sw, "cat.Opening.Auto 0")
    bput(h, -200, -200, 0, 90)
    yield from breset(sw)
    yield from bgo(c, 135, 114, 157, 90)
    yield from wait(sw, 0.4)
    say("guest on the brake", bst(sw))
    cmd(c["world"], "disconnect", c["pc"])
    yield from wait(sw, 1.5)
    a = bst(sw)["cart"]
    yield from wait(sw, 1.0)
    say("guest gone: trolley", a, "a second later", bst(sw)["cart"])
    yield from pull_chock(h, sw)
    if not (yield from rejoin(sw, cast)):
        return
    for s in (0.5, 3.0):
        yield from wait(sw, s)
        bboth(sw, cast, "joined halfway, after %.1f s" % s)
    yield from ride_brake(h, sw, 3.0)
    yield from quiet(sw)
    say("host", (yield from jumpb(h, sw, "deck", after=1.4)))
    bboth(sw, cast, "caught")
    cw = cast["client"]["world"]
    cmd(cw, "disconnect", _GS.get_player_controller(cw, 0))
    yield from wait(sw, 1.5)
    if (yield from rejoin(sw, cast)):
        yield from wait(sw, 3.0)
        bboth(sw, cast, "joined after success")
        yield from breset(sw, 3.2)
        bboth(sw, cast, "reset")


TB.update({f.__name__: (f, 2) for f in (duo_b_guest, duo_b_pair, duo_b_leave)})


def solo_b_soak(sw, cast, secs=150):
    """the chock out, the rack running, a reset, again and again: does the editor live?"""
    c = cast["host"]
    cmd(sw, "cat.Opening.Auto 0")
    t0, n = now(sw), 0
    while now(sw) - t0 < secs:
        yield from breset(sw, 1.5)
        bput(c, 304, -213, 118, 0)
        yield from wait(sw, 0.2)
        yield from hold(c, 0.9, swat=True)
        yield from ride_brake(c, sw, 0.8)
        n += 1
        unreal.log("SOAK round %d at %.0f s" % (n, now(sw) - t0))
    say("rounds", n)


TB["solo_b_soak"] = (solo_b_soak, 1)


def solo_b_split(sw, cast, how="swat", secs=60):
    """which half of 'the chock out, the rack running' brings the editor down?"""
    c = cast["host"]
    cmd(sw, "cat.Opening.Auto 0")
    t0, n = now(sw), 0
    while now(sw) - t0 < secs:
        yield from breset(sw, 1.6)
        if how == "swat":                    # the swat, and home again before the rack has let anything go
            bput(c, 304, -213, 118, 0)
            yield from wait(sw, 0.2)
            yield from hold(c, 0.45, swat=True)
        else:                                # the rack, with nobody near it
            bput(c, -200, -200, 0, 90)
            b = props(sw)["Boiler_Chock"].get_editor_property("body")
            for _ in range(6):
                b.add_impulse(_V(400, 0, 250), unreal.Name("None"), True)
                yield
            yield from wait(sw, 2.6)
        n += 1
        unreal.log("SOAK %s round %d at %.0f s, chock %s" % (how, n, now(sw) - t0, bar(sw, "Chock")))
    say(how, "rounds", n)


def _split(how):
    def run(sw, cast):
        yield from solo_b_split(sw, cast, how)
    return run


TB.update({"solo_b_only_swat": (_split("swat"), 1), "solo_b_only_rack": (_split("rack"), 1)})


def _soak_with(*cv):
    """the soak that brings the editor down in 3 to 25 s, with something switched off; put back after"""
    def run(sw, cast):
        was = [(k, _SL.get_console_variable_float_value(k)) for k, _ in cv]
        for k, v in cv:
            cmd(sw, "%s %g" % (k, v))
        say("was", was)
        try:
            yield from solo_b_soak(sw, cast, 120)
        finally:
            for k, v in was:
                cmd(sw, "%s %g" % (k, v))
    return run


TB["solo_b_soak_nogcrt"] = (_soak_with(("r.RayTracing.Geometry.GeometryCollection", 0)), 1)
TB["solo_b_soak_nort"] = (_soak_with(("r.RayTracing.Enable", 0)), 1)
TB["solo_b_soak_nohl"] = (_soak_with(("cat.Grab.Highlight", 0)), 1)


# ------------------------------------------------------------------ the pictures for the review folder
LOOKDEV = r"C:\Users\funke\Documents\CatVentures - Production\Puzzle Review\Boiler Room\Lookdev"
SHOTS = {}


def take(c, sw, n, caption):
    os.makedirs(LOOKDEV, exist_ok=True)
    cm = c["pc"].player_camera_manager
    l, r = cm.get_camera_location(), cm.get_camera_rotation()
    SHOTS[n] = {"file": n + ".png", "caption": caption, "camera_cm": [round(l.x, 1), round(l.y, 1), round(l.z, 1)], "pitch_yaw_roll": [round(r.pitch, 2), round(r.yaw, 2), round(r.roll, 2)],
                "fov": round(cm.get_fov_angle(), 2), "size": [1920, 1080]}
    unreal.AutomationLibrary.take_high_res_screenshot(1920, 1080, os.path.join(LOOKDEV, n + ".png"))
    for _ in range(4):
        yield


def stand(c, sw, n, caption, x, y, z, yaw, pitch=-8, settle=1.0):
    bput(c, x, y, z, yaw, pitch)
    yield from wait(sw, settle)
    yield from take(c, sw, n, caption)


def slow(sw, on):
    _GS.set_global_time_dilation(sw, 0.2 if on else 1.0)


def jump_shots(c, sw, frm, tag, plan, yaw=None):
    """a jump, with pictures at the given times after the landing; the camera is the player's"""
    x, y, z, a = OFF[frm]
    bput(c, x, y, z, a, -10)
    yield from wait(sw, 0.4)
    sub, t, air = sub_of(c["world"]), now(sw), False
    cm = c["own"].get_editor_property("character_movement")
    while now(sw) - t < 2.6:
        e, f = now(sw) - t, bfeet(c["own"])
        if math.hypot(f[0] - PAD[0], f[1] - PAD[1]) > 45:
            sub.inject_input_vector_for_action(_IA["Move"], _V(0, 1.0, 0), [], [])
        if 0.1 <= e < 0.5:
            sub.inject_input_vector_for_action(_IA["Jump"], _V(1.0, 0, 0), [], [])
        fall = cm.is_falling()
        air |= fall
        if air and not fall and f[2] < 40:
            break
        yield
    t = now(sw)
    slow(sw, True)
    for at, n, cap in plan:
        while now(sw) - t < at:
            yield
        yield from take(c, sw, n, cap)
    slow(sw, False)


def save_shots(part):
    with open(os.path.join(LOOKDEV, "cameras_%s.json" % part), "w", encoding="utf-8") as f:
        json.dump(SHOTS, f, indent=1)


def solo_b_shots1(sw, cast):
    c = cast["host"]
    SHOTS.clear()
    cmd(sw, "cat.Opening.Auto 0")
    bput(c, -112, -400, 0, 90)
    yield from breset(sw)
    for a in ((sw, c, "01_south_tunnel", "From the pipe tunnel, before the south door.", -112, -560, 0, 90), (sw, c, "02_south_door", "Through the south door.", -112, -400, 0, 90),
              (sw, c, "03_east_door", "From the stair side, before the east door.", -540, 337, 0, 0), (sw, c, "04_east_inside", "Just inside the east door.", -400, 330, 0, -20),
              (sw, c, "05_restraint_chock", "On the loading step: two barrels held by the yellow chock.", 285, -190, 118, 45, -12),
              (sw, c, "06_restraint_brake", "On the deck, before the red brake bar and the trolley it holds.", 135, 60, 155, 80, -12),
              (sw, c, "07_restraint_basket", "On the gantry: the barrel in the basket keeps the one on the hook up.", 365, 60, 300, 130, -14),
              (sw, c, "08_crane_pedal", "The crane's pedal beside the tank: takes one barrel back out.", 20, 110, 0, 75, -8)):
        yield from stand(a[1], sw, a[2], a[3], *a[4:])
    # the dispenser at work
    bput(c, 304, -213, 118, 0, -12)
    yield from wait(sw, 0.4)
    yield from hold(c, 0.5, swat=True)
    bput(c, 290, -285, 118, 75, -14)
    yield from wait(sw, 0.9)
    slow(sw, True)
    yield from take(c, sw, "09_rack_running", "The chock is out: the barrels roll into the channel one at a time.")
    slow(sw, False)
    bput(c, 135, 114, 155, 80, -12)
    yield from wait(sw, 2.6)
    yield from take(c, sw, "10_trolley_tips", "Standing on the bar frees the brake; the trolley tips its broad barrel in.")
    save_shots("1")
    say("shots", len(SHOTS))


def solo_b_shots2(sw, cast):
    c = cast["host"]
    SHOTS.clear()
    cmd(sw, "cat.Opening.Auto 0")
    yield from breset(sw)
    yield from jump_shots(c, sw, "deck", "", ((0.45, "11_dry_overshoot", "A big jump with an empty tank: the pipe goes past the socket and sprays."),))
    yield from wait(sw, 2)
    yield from load(c, sw, pull_chock)
    yield from jump_shots(c, sw, "chest", "", ((0.4, "12_two_units_short", "Two units, jump from the chest: short, and water out of the open pipe."),))
    yield from wait(sw, 2)
    yield from ride_brake(c, sw, 3)
    yield from quiet(sw)
    yield from jump_shots(c, sw, "deck", "", ((0.5, "13_caught", "Four units, jump from the deck: the pipe is caught."), (2.0, "14_main_fills", "The sight glass of the drum fills."), (4.2, "15_outlet_runs", "Water runs from the outlet into the basin.")))
    yield from stand(c, sw, "16_outlet_close", "The outlet and its basin, by the east wall.", -315, -120, 0, 108, -6)
    yield from stand(c, sw, "17_success_south_door", "After success, from the south door.", -112, -400, 0, 90)
    yield from stand(c, sw, "18_success_east_door", "After success, inside the east door.", -400, 330, 0, -20)
    cmd(sw, "EnableCheats", c["pc"])
    cmd(sw, "summon /Script/Engine.CameraActor", c["pc"])
    yield from wait(sw, 0.3)
    cam = [a for a in _GS.get_all_actors_of_class(sw, unreal.CameraActor)][-1]
    c["own"].set_actor_hidden_in_game(False)
    cam.camera_component.set_editor_property("constrain_aspect_ratio", False)
    for n, cap, (x, y, z), (tx, ty, tz), fov in (("19_overview_south", "Overview, not a player's view: from the south wall.", (-150, -425, 410), (110, 130, 60), 95),
                                                 ("20_overview_south_west", "Overview, not a player's view: from the south-west corner.", (395, -410, 420), (-60, 150, 60), 88)):
        a, b = _V(OX - x, OY - y, OZ + z), _V(OX - tx, OY - ty, OZ + tz)
        cam.set_actor_location_and_rotation(a, unreal.MathLibrary.find_look_at_rotation(a, b), False, True)
        cam.camera_component.set_field_of_view(fov)
        c["pc"].set_view_target_with_blend(cam, 0.0)
        yield from wait(sw, 1.5)
        yield from take(c, sw, n, cap)
    c["pc"].set_view_target_with_blend(c["own"], 0.0)
    save_shots("2")
    say("shots", len(SHOTS))


TB.update({"solo_b_shots1": (solo_b_shots1, 1), "solo_b_shots2": (solo_b_shots2, 1)})


def solo_b_pull(sw, cast):
    """the chock taken out by mouth; the basket's barrel pulled out by mouth; the crane pressed four times"""
    c = cast["host"]
    cmd(sw, "cat.Opening.Auto 0")
    yield from breset(sw)
    bput(c, 306, -213, 118, 0)
    yield from wait(sw, 0.4)
    yield from hold(c, 0.5, grab=True)
    say("chock in the mouth", c["own"].get_editor_property("is_grabbing"), bar(sw, "Chock"))
    yield from hold(c, 1.2, grab=True, move=(0, -1))
    say("   pulled to", bar(sw, "Chock"), "cat", tuple(round(v) for v in bfeet(c["own"])))
    yield from hold(c, 0.4)
    yield from wait(sw, 5)
    say("   later", bst(sw), bar(sw, "Chock"))
    bput(c, 342, 110, 300, 145)
    yield from wait(sw, 0.4)
    yield from hold(c, 0.5, grab=True)
    yield from hold(c, 1.4, grab=True, move=(0, -1))
    say("barrel pulled out of the basket to", bar(sw, "basket"), "sling", bst(sw)["sling"])
    yield from hold(c, 0.3)
    yield from quiet(sw)
    say("   later", bst(sw), stock(sw))
    for k in range(4):
        yield from crane(c, sw)
        f = bfeet(c["own"])
        bput(c, -200, -200, 0, 90)
        yield from wait(sw, 3.2)
        say("press", k + 1, "cat stood at", (round(f[0]), round(f[1])), "units", bst(sw)["units"])


TB["solo_b_pull"] = (solo_b_pull, 1)


def solo_b_crane(sw, cast, secs=95):
    """everything in, everything out by the crane, thrown back in by hand (placed), again: does every press lift one?"""
    c = cast["host"]
    cmd(sw, "cat.Opening.Auto 0")
    t0, press, short = now(sw), 0, 0
    while now(sw) - t0 < secs:
        yield from load(c, sw, pull_chock, ride_brake, tip_basket)
        yield from wait(sw, 1.5)
        for k in range(5):
            was = bst(sw)["units"]
            yield from crane(c, sw, 0.2)
            bput(c, -200, -200, 0, 90)
            yield from wait(sw, 2.6)
            press += 1
            if bst(sw)["units"] > was - 0.5:
                short += 1
                say("press", press, "left", was, "at", bst(sw)["units"], stock(sw))
    say("presses", press, "that lifted nothing", short)


TB["solo_b_crane"] = (solo_b_crane, 1)


def solo_b_reach(sw, cast):
    """from where on the step does one swat take the chock out? a grid of places, facing it and up to 25 degrees off"""
    c = cast["host"]
    cmd(sw, "cat.Opening.Auto 0")
    for x in (322, 312, 302, 292):
        row = []
        for y in (-240, -213, -194, -175):
            for off in (0, 25):
                cmd(sw, "cat.Boiler.Reset")
                yield from wait(sw, 1.5)
                bput(c, x, y, 118, math.degrees(math.atan2(-213 - y, 352 - x)) + off)
                yield from wait(sw, 0.2)
                sub_of(sw).inject_input_vector_for_action(IA_SWAT, _V(1.0, 0.0, 0.0), [], [])
                yield from wait(sw, 0.9)
                row.append("x" if out_of_seat(sw) else ".")
            row.append(" ")
        say("x", x, "| y -240, -213, -194, -175 (straight, +25):", "".join(row))


TB["solo_b_reach"] = (solo_b_reach, 1)


PAWS = ("paw_r", "paw_l", "hand_r", "hand_l", "RightHand", "LeftHand")


def solo_b_pawpath(sw, cast):
    """where the paws go in a swat at the chock, how near they pass to it, and how far it moves"""
    c = cast["host"]
    cmd(sw, "cat.Opening.Auto 0")
    m = c["own"].get_component_by_class(unreal.SkeletalMeshComponent)
    names = [str(n) for n in m.get_all_socket_names()]
    say("sockets", [n for n in names if any(k in n.lower() for k in ("hand", "paw", "swat", "front", "wrist", "finger"))][:40])
    for x, y, off in ((316, -194, 0), (316, -194, 25), (304, -194, 0), (304, -213, 0), (322, -194, 0), (292, -240, 0), (292, -175, 0), (278, -213, 0)):
        cmd(sw, "cat.Boiler.Reset")
        yield from wait(sw, 1.5)
        yaw = math.degrees(math.atan2(-213 - y, 352 - x)) + off
        bput(c, x, y, 118, yaw)
        yield from wait(sw, 0.3)
        seat, far, t, rows = bar(sw, "Chock"), 0.0, now(sw), {}
        use = [n for n in names if n in PAWS] or [n for n in names if any(k in n.lower() for k in ("hand", "paw"))][:6]
        sub_of(sw).inject_input_vector_for_action(IA_SWAT, _V(1.0, 0.0, 0.0), [], [])
        while now(sw) - t < 0.9:
            far = max(far, math.dist(bar(sw, "Chock"), seat))
            for n in use:
                p = loc(m.get_socket_location(n))
                gap = math.dist((0, 0, 0), [max(0.0, abs(p[i] - (360, -213, 145)[i]) - (26, 11, 9)[i]) for i in range(3)])
                if n not in rows or gap < rows[n][0]:
                    rows[n] = (round(gap, 1), tuple(round(v) for v in p))
            yield
        say((x, y, off), "moved", round(far), "feet", tuple(round(v) for v in bfeet(c["own"])), rows)


TB["solo_b_pawpath"] = (solo_b_pawpath, 1)


def solo_b_swats(sw, cast, tries=7):
    """the walk from the south door to the chock, by input, again and again; every swat written down"""
    c = cast["host"]
    cmd(sw, "cat.Opening.Auto 0")
    m = c["own"].get_component_by_class(unreal.SkeletalMeshComponent)
    box = (360, -213, 145)
    for k in range(tries):
        if k:
            cmd(sw, "cat.Boiler.Reset")
            yield from wait(sw, 2.2)
        bput(c, -112, -400, 0, 90)
        yield from wait(sw, 0.4)
        p = Cat(sw, c); yield from p.begin("south")
        yield from p.to_step()
        for s in range(5):
            t = now(sw)
            yield from p.face(352, -213)
            while now(sw) - t < 1.6 and p.dist(352, -213) > 50:
                p.turn(352, -213)
                p.press(_IA["Move"], 0.0, 0.6)
                yield from p.frame()
            yield from p.rest(0.2)
            seat, gap, far = bar(sw, "Chock"), 999.0, 0.0
            r, v = c["own"].get_actor_rotation().yaw - 180, p.view()
            p.press(IA_SWAT)
            t, played = now(sw), False
            while now(sw) - t < 0.9:
                played = played or m.get_anim_instance().is_any_montage_playing()
                q = loc(m.get_socket_location("socket_paw_r"))
                gap = min(gap, math.dist((0, 0, 0), [max(0.0, abs(q[i] - box[i]) - (26, 11, 9)[i]) for i in range(3)]))
                far = max(far, math.dist(bar(sw, "Chock"), seat))
                yield
            say("try", k, "swat", s, "at", tuple(round(a) for a in p.at()), "body yaw %.0f view %.0f wanted %.0f" % (r % 360, v % 360, math.degrees(math.atan2(-213 - p.at()[1], 352 - p.at()[0])) % 360),
                "played", played, "paw gap %.0f" % gap, "chock from", seat, "moved %.0f" % far)
            if out_of_seat(sw):
                break


TB["solo_b_swats"] = (solo_b_swats, 1)
