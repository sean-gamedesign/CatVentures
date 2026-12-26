# flume_check.py: bay 8 of the Toy Bench, the flume.  (2026-12-23)
#   exec(open(".../flume_check.py").read(), globals()); tb("solo_f_look")   # any name in TB; see toybench_check.py
# Places are relative to the middle of the room: +y north, +x west. Pictures go to Saved/Pound/Hybrid/<name>/.
exec(open(r"C:\Projects\CatVentures\Tools\Pound\unreal\hybrid_play.py").read(), globals())
CXB["Flume"] = W0 * 7 + W0 / 2
HX, HY = CXB["Flume"], 650          # Player measures from these
PEDAL, PADDLE, PAD = (272, -265), (100, 205), (-30, 35)
QUEUE, SPARES = ("Queue_1", "Queue_2", "Queue_3"), ("Spare_1", "Spare_2", "Spare_3")


def bar(w, n):
    o = where(props(w)["Flume_" + n])
    return round(o.x - HX), round(o.y - HY), round(o.z)


def in_tank(p):
    return abs(p[0] - 60) < 110 and abs(p[1] - 344) < 79 and p[2] < 90


def fst(w):
    t = toy(w, "Flume")
    z = lambda n: part(t, n).get_world_location().z
    m = part(t, "Mouth").get_world_location()
    return {"units": round((part(t, "Water").get_world_scale().z * 100 - 14) / 10, 1), "socket": (round((m.x - HX + 178) * 0.174 + (m.y - HY - 50) * 0.985), round(m.z - 15)),
            "lip": round(z("Pipe") + 1), "pad": round(part(t, "Pad").get_world_scale().z * 100, 1), "caught": z("Collar") - m.z < -10}


def stock(w):
    return {n: bar(w, n) for n in QUEUE + SPARES}


def freset(sw, order=2, s=2.4):
    cmd(sw, "cat.Toy.FlumeOrder %d" % order)
    cmd(sw, "cat.Toy.Reset Flume")
    yield from wait(sw, s)


def fput(c, x, y, z, yaw, pitch=-12):
    put(c, HX + x, HY + y, z + UP, yaw, pitch=pitch)


def feed(c, sw, n, gap=2.2, each=None):
    """step on the pedal n times"""
    for _ in range(n):
        fput(c, 190, -265, 0, 0)
        yield from hold(c, 0.6, move=(0, 1), each=each)
        yield from hold(c, gap, each=each)


def calm(sw, secs=14):
    """until nothing is on its way in the channel and the water stands still"""
    t, was = now(sw), None
    while now(sw) - t < secs:
        yield from wait(sw, 0.4)
        s = (fst(sw)["units"], fst(sw)["socket"], sum(1 for p in stock(sw).values() if in_tank(p)))
        if s == was and not any(p[0] > 171 and 84 < p[2] < 134 and p[1] > -190 for p in stock(sw).values()):
            return
        was = s


def solo_f_look(sw, cast):
    """what the player sees from the doors and beside each part, at rest"""
    c = cast["host"]
    yield from freset(sw)
    say("at rest", fst(sw), stock(sw))
    for n, x, y, z, yaw, p in (("a_outside", -112, -560, 0, 90, -8), ("b_south_door", -112, -400, 0, 90, -8), ("c_inside", -112, -260, 0, 80, -10),
                               ("d_pedal", 190, -290, 0, 30, -8), ("e_chest", 170, -135, 55, 110, -12), ("f_casing", 170, 30, 155, 150, -16),
                               ("g_east_door", -400, 330, 0, -20, -8), ("h_shelf", 120, 60, 155, 20, -18)):
        fput(c, x, y, z, yaw, p)
        yield from wait(sw, 1.0)
        os.makedirs(os.path.join(FILM, "f_look"), exist_ok=True)
        unreal.AutomationLibrary.take_high_res_screenshot(960, 540, os.path.join(FILM, "f_look", n + ".png"))
        yield from wait(sw, 0.35)


def solo_f_feed(sw, cast):
    """three presses, one barrel each; standing on it gives no second; then the paddle gives one back"""
    c = cast["host"]
    yield from freset(sw)
    for k in range(3):
        fput(c, 190, -265, 0, 0)
        yield from hold(c, 0.6, move=(0, 1))
        t, last = now(sw), None
        while now(sw) - t < 11:
            p = bar(sw, QUEUE[k])
            if in_tank(p):
                break
            if now(sw) - (last or -9) > 1.2:
                last = now(sw)
                say("   ", QUEUE[k], "%.1f s" % (last - t), p)
            yield
        say("press", k + 1, QUEUE[k], "in the tank after %.1f s" % (now(sw) - t), fst(sw), "others", [bar(sw, q) for q in QUEUE])
    yield from calm(sw)
    say("loaded", fst(sw), stock(sw))
    fput(c, 20, 205, 0, 0)
    yield from hold(c, 0.55, move=(0, 1))
    yield from hold(c, 3.0)
    say("paddle", fst(sw), stock(sw))


TB.update({"solo_f_look": (solo_f_look, 1), "solo_f_feed": (solo_f_feed, 1)})


# ------------------------------------------------------------------ jumps
OFF = {"floor": (90, -230, 0, 128), "chest": (100, -140, 45, 127), "bench": (150, 35, 155, 180)}     # x, y, z, yaw


def jump8(c, sw, frm, jump=0.4, run=0.1, each=None, after=1.9):
    """walk at the pump from a take-off, jump held for `jump`, stop pressing over the pad"""
    x, y, z, yaw = OFF[frm]
    fput(c, x, y, z, yaw)
    yield from wait(sw, 0.45)
    w, sub = c["world"], c.setdefault("sub", sub_of(c["world"]))
    pipe, t, air, top, high = part(toy(w, "Flume"), "Pipe"), now(w), False, 0, 0
    cm = c["own"].get_editor_property("character_movement")
    while now(w) - t < 2.6:
        e, f = now(w) - t, feet(c["own"])
        if math.hypot(f[0] - HX - PAD[0], f[1] - HY - PAD[1]) > 45:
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
    t = now(w)
    while now(w) - t < after:
        top = max(top, pipe.get_world_location().z)
        if each:
            each(0)
        yield
    f = feet(c["own"])
    return "feet reached %d, peak lip %d, %s, cat (%d %d %d)" % (high, top, fst(sw), f[0] - HX, f[1] - HY, f[2])


def solo_f_dry(sw, cast):
    """empty tank: every take-off and jump length"""
    c = cast["host"]
    yield from freset(sw)
    for frm in ("floor", "chest", "bench"):
        for j in (0.0, 0.05, 0.12, 0.4):
            if frm != "floor" or j:
                say(frm, "jump", j, (yield from jump8(c, sw, frm, j)))


def loaded(c, sw, order, n):
    yield from freset(sw, order)
    yield from feed(c, sw, n, 1.9)
    yield from calm(sw)
    yield from wait(sw, 1.0)


def solo_f_three(sw, cast):
    """two small and the wrong stroke, then three units: strong blows, low is caught"""
    c = cast["host"]
    yield from loaded(c, sw, 0, 1)                                # the broad one alone: no single-barrel answer
    for frm, j in (("chest", 0.4), ("bench", 0.4)):
        say("2 units", frm, (yield from jump8(c, sw, frm, j)))
    yield from feed(c, sw, 1)
    yield from calm(sw)
    yield from wait(sw, 1.0)
    for frm, j in (("chest", 0.0), ("bench", 0.4), ("chest", 0.4)):
        say("3 units", frm, j, (yield from jump8(c, sw, frm, j)))


def solo_f_four(sw, cast):
    c = cast["host"]
    yield from loaded(c, sw, 2, 3)
    for frm, j in (("chest", 0.4), ("bench", 0.0), ("bench", 0.12)):
        say("4 units", frm, j, (yield from jump8(c, sw, frm, j)))


TB.update({"solo_f_dry": (solo_f_dry, 1), "solo_f_three": (solo_f_three, 1), "solo_f_four": (solo_f_four, 1)})


# ------------------------------------------------------------------ the loose spares, and visits by input alone
class Visitor(Player):
    """After cat.Toy.Go Flume nothing here sets a position, a facing, a camera or a prop."""
    def begin(self, order=2):
        cmd(self.w, "cat.Toy.FlumeOrder %d" % order)
        cmd(self.w, "cat.Toy.Reset Flume")
        cmd(self.w, "cat.Toy.Go Flume")
        yield from self.rest(2.2)
        self.t0 = now(self.w)
        say("at the door", tuple(round(v) for v in self.at()), fst(self.w))
        yield from self.learn()
        yield from self.walk(-112, -330)

    def swat_at(self, x, y, near=48):
        t = now(self.w)
        yield from self.face(x, y)
        while now(self.w) - t < 1.6 and self.dist(x, y) > near:
            self.turn(x, y)
            self.press(_IA["Move"], 0.0, 0.6)
            yield from self.frame()
        yield from self.rest(0.2)
        self.press(IA_SWAT)
        yield from self.rest(0.9)

    def press_pedal(self, n):
        for k in range(n):
            yield from self.walk(175, -265, tol=14)
            yield from self.walk(272, -265, tol=20, secs=2)
            yield from self.rest(1.0)

    def to_bench(self):
        for _ in range(3):
            yield from self.walk(20, -240)
            if self.at()[2] < 30 and not (yield from self.leap(110, -140, 90, 45, jump=0.1, name="floor to chest")):
                continue
            yield from self.walk(170, -160, tol=14)
            if (yield from self.leap(170, 0, 120, 155, name="chest to bench")):
                return True

    def spares(self, names):
        """from the bench: each barrel off the shelf into the water"""
        for n in names:
            for k in range(6):
                x, y, z = bar(self.w, n)
                if x > 331 or z < 150:
                    break
                yield from self.walk(228, max(-55, min(130, y)), tol=12, secs=3)
                yield from self.swat_at(x, y)
            say("  ", n, "after", k, "swats at", bar(self.w, n))

    def pump(self, name, jump=0.4, near=170):
        yield from self.leap(PAD[0], PAD[1], near, 6, jump=jump, stop=45, name=name)
        yield from self.rest(1.6)
        say("=>", name, fst(self.w), "at %.0f s" % (now(self.w) - self.t0))
        return fst(self.w)["caught"]


def solo_f_visit_feed(sw, cast, pics=None):
    p = Visitor(sw, cast["host"], film(pics, sw, 0.5) if pics else None)
    yield from p.begin()
    yield from p.press_pedal(3)
    yield from p.to_bench()
    yield from calm(sw)
    yield from p.walk(150, 35, tol=14)
    say("before the jump", fst(sw))
    yield from p.pump("bench, full")


def solo_f_visit_loose(sw, cast, pics=None):
    p = Visitor(sw, cast["host"], film(pics, sw, 0.5) if pics else None)
    yield from p.begin()
    yield from p.to_bench()
    yield from p.spares(("Spare_1", "Spare_2"))
    yield from calm(sw)
    say("three on their own", fst(sw), stock(sw))
    yield from p.walk(170, 40, tol=14)
    yield from p.pump("bench, full: too strong")
    yield from p.walk(20, -240)
    yield from p.leap(110, -140, 90, 45, jump=0.1, name="floor to chest")
    yield from p.pump("chest, full", near=190)


TB.update({"solo_f_visit_feed": (solo_f_visit_feed, 1), "solo_f_visit_loose": (solo_f_visit_loose, 1)})


# ------------------------------------------------------------------ mistakes, abuse, stock
def paddle(c, sw, each=None):
    fput(c, 20, 205, 0, 0)
    yield from hold(c, 0.55, move=(0, 1), each=each)
    yield from hold(c, 2.2, each=each)


def knock(c, sw, n):
    """a spare from the shelf into the water"""
    for k in range(5):
        x, y, z = bar(sw, n)
        if x > 331 or z < 150:
            break
        fput(c, x - 56, y, 155, 0)
        yield from wait(sw, 0.35)
        yield from hold(c, 0.9, swat=True)
    return k


def solo_f_over(sw, cast):
    """five in the tank: over; the paddle takes one out and the strong jump is caught. Then the queue's orders."""
    c = cast["host"]
    yield from freset(sw)
    yield from knock(c, sw, "Spare_1")
    yield from feed(c, sw, 3, 1.3)
    yield from calm(sw)
    yield from wait(sw, 1.2)
    say("too much", fst(sw), "|", (yield from jump8(c, sw, "bench", 0.4, after=1.5)))
    for k in range(3):
        if fst(sw)["units"] <= 4:
            break
        yield from paddle(c, sw)
        yield from wait(sw, 0.8)
        say("paddle", k + 1, fst(sw), stock(sw))
    if fst(sw)["units"] == 3:
        say("low", (yield from jump8(c, sw, "chest", 0.4, after=1.2)))
    else:
        say("strong", (yield from jump8(c, sw, "bench", 0.4, after=1.2)))
    yield from paddle(c, sw)
    say("ballast out after the catch", fst(sw))
    for o in (0, 1, 2):
        yield from freset(sw, o, 1.6)
        say("order", o, "front to back:", [q for q in sorted(QUEUE, key=lambda q: -bar(sw, q)[1])], "in the tank", fst(sw)["units"])


def solo_f_abuse(sw, cast):
    c = cast["host"]
    yield from freset(sw)
    # a cat stands in the entry: nothing drops on it
    fput(c, 379, -160, 84, 90)
    yield from wait(sw, 0.5)
    say("cat in the channel at", [round(v) for v in feet(c["own"])][2])
    yield from hold(c, 1.0, move=(0, 0), jump=0.4)
    say("   jumps", round(feet(c["own"])[2]))
    fput(c, 379, -60, 84, 180)
    yield from hold(c, 0.9, move=(0, 1), jump=0.35)
    yield from wait(sw, 0.5)
    f = feet(c["own"])
    say("   and out:", (round(f[0] - HX), round(f[1] - HY), round(f[2])))
    # a cat in the tank climbs out
    fput(c, 60, 330, 5, -90)
    yield from wait(sw, 1.0)
    say("cat in the tank", fst(sw))
    yield from hold(c, 1.2, move=(0, 1), jump=0.4)
    f = feet(c["own"])
    say("   and out:", (round(f[0] - HX), round(f[1] - HY), round(f[2])), fst(sw))
    # riding: on top of the broad one as it goes
    yield from freset(sw, 0)
    yield from feed(c, sw, 1, 1.4)
    b = bar(sw, "Queue_3")
    fput(c, b[0], b[1], b[2] + 34, 90)
    t = now(sw)
    while now(sw) - t < 5:
        yield from wait(sw, 1.0)
        f = feet(c["own"])
        say("   ride", "cat", (round(f[0] - HX), round(f[1] - HY), round(f[2])), "barrel", bar(sw, "Queue_3"))
    # reset with one in the air, one in the water
    yield from feed(c, sw, 1, 0.1)
    yield from freset(sw, 2, 3.0)
    say("reset in transit", fst(sw), stock(sw))
    # one on the floor comes back
    fput(c, 230, 26, 155, 180)
    yield from freset(sw, 2, 2.0)
    fput(c, 325, 26, 155, 180)
    yield from wait(sw, 0.3)
    yield from hold(c, 0.6, swat=True)
    fput(c, 325, 60, 155, 180)
    t = now(sw)
    fput(c, -100, -350, 0, 0)
    while now(sw) - t < 12 and not (bar(sw, "Spare_1")[2] > 150 and now(sw) - t > 1.5):
        yield
    say("knocked to the floor side; %.1f s" % (now(sw) - t), stock(sw))


TB.update({"solo_f_over": (solo_f_over, 1), "solo_f_abuse": (solo_f_abuse, 1)})


# ------------------------------------------------------------------ two machines
def both8(sw, cast, tag):
    w = cast["client"]["world"]
    a, b = stock(sw), stock(w)
    say(tag, "| host", fst(sw), "| guest", fst(w), "| barrels apart by at most", round(max(math.dist(a[n], b[n]) for n in a)), "cm")


def fgo(c, sw, x, y, z, yaw):
    yield from far_put(c, HX + x, HY + y, z + UP + 2, yaw)


def duo_f_guest(sw, cast):
    """the guest, 80 ms away, plays the whole machine by input"""
    c, h = cast["client"], cast["host"]
    lag(cast, 80)
    fput(h, -300, -300, 0, 45)
    yield from freset(sw)
    yield from fgo(c, sw, -112, -330, 0, 90)
    p = Visitor(sw, c)
    p.t0 = now(sw)
    yield from p.learn()
    yield from p.press_pedal(3)
    both8(sw, cast, "guest pressed three times")
    yield from p.to_bench()
    yield from calm(sw)
    yield from p.walk(150, 35, tol=14)
    both8(sw, cast, "loaded")
    yield from p.pump("guest, bench, full")
    both8(sw, cast, "after")
    lag(cast, 0)


def together(*gens):
    g = list(gens)
    while g:
        for q in list(g):
            try:
                next(q)
            except StopIteration:
                g.remove(q)
        yield


def duo_f_pair(sw, cast):
    """both at the pedal, pedal and paddle at once, a friend as ballast, both on the pump"""
    c, h = cast["client"], cast["host"]
    lag(cast, 80)
    yield from freset(sw)
    yield from fgo(c, sw, 200, -300, 0, 20)
    fput(h, 190, -240, 0, 0)
    yield from wait(sw, 0.5)
    yield from together(hold(h, 0.5, move=(0, 1)), hold(c, 0.5, move=(0, 1)))
    yield from wait(sw, 1.0)
    say("both step on it: on the rack", sum(1 for q in QUEUE if bar(sw, q)[1] < -230))
    yield from calm(sw)
    yield from fgo(c, sw, 20, 205, 0, 0)
    fput(h, 190, -265, 0, 0)
    yield from wait(sw, 0.5)
    yield from together(hold(h, 0.6, move=(0, 1)), hold(c, 0.6, move=(0, 1)))
    yield from wait(sw, 2.6)
    both8(sw, cast, "pedal and paddle together")
    yield from calm(sw)
    # two units and a friend
    say("in the tank", fst(sw)["units"])
    yield from feed(h, sw, 1)
    yield from fgo(c, sw, 90, 330, 6, -90)
    yield from calm(sw)
    yield from wait(sw, 1.2)
    both8(sw, cast, "the friend sits in the tank")
    u = fst(sw)["units"]
    say("host", (yield from jump8(h, sw, "bench" if u == 4 else "chest", 0.4, after=1.2)))
    both8(sw, cast, "after")
    yield from fgo(c, sw, -300, -300, 0, 0)
    yield from wait(sw, 1.5)
    both8(sw, cast, "the friend has left")
    # two at once on the pump
    yield from freset(sw)
    yield from fgo(c, sw, 150, 80, 155, 180)
    fput(h, 150, 0, 155, 180)
    yield from wait(sw, 0.5)
    yield from together(hold(h, 0.8, move=(0, 1), jump=0.4), hold(c, 0.8, move=(0, 1), jump=0.4))
    yield from wait(sw, 1.0)
    both8(sw, cast, "two jump together, dry")
    lag(cast, 0)


def duo_f_leave(sw, cast):
    """the guest pulls at a barrel in the channel and drops out; the host goes on; the guest joins while one is under way"""
    c, h = cast["client"], cast["host"]
    yield from freset(sw)
    fput(h, 190, -265, 0, 0)
    yield from hold(h, 0.6, move=(0, 1))
    yield from wait(sw, 1.6)
    b = bar(sw, "Queue_1")
    yield from fgo(c, sw, b[0], b[1] + 95, 84, -90)
    yield from hold(c, 0.5, grab=True)
    say("guest holds it:", c["auth"].get_editor_property("is_grabbing") if hasattr(c["auth"], "is_grabbing") else "?", bar(sw, "Queue_1"))
    cmd(c["world"], "disconnect", c["pc"])
    yield from calm(sw, 16)
    say("guest gone:", fst(sw), stock(sw))
    yield from feed(h, sw, 1, 0.2)
    hw = sw.get_path_name()
    other = [w for w in worlds() if w.get_path_name() != hw]
    cmd(other[0], "open 127.0.0.1:17777")
    t0, w2 = now(sw), None
    while now(sw) - t0 < 20 and not w2:
        yield
        for w in worlds():
            if w.get_path_name() != hw and w.get_name() == sw.get_name() and not _SL.is_server(w) and _GS.get_player_pawn(w, 0) and toy(w, "Flume"):
                w2 = w
    say("back after %.1f s" % (now(sw) - t0), bool(w2))
    if w2:
        cast["client"]["world"] = w2
        for s in (0.5, 3.0):
            yield from wait(sw, s)
            both8(sw, cast, "joined, after %.1f s" % s)
        yield from feed(h, sw, 1, 0.2)
        yield from calm(sw)
        yield from wait(sw, 1.0)
        say("host", (yield from jump8(h, sw, "bench", 0.4, after=1.0)))
        both8(sw, cast, "after")
        yield from freset(sw, 1, 3.0)
        both8(sw, cast, "reset")


TB.update({"duo_f_guest": (duo_f_guest, 2), "duo_f_pair": (duo_f_pair, 2), "duo_f_leave": (duo_f_leave, 2)})


def solo_f_escape(sw, cast):
    """out of the channel and the tank from several places, plain walk-and-jump"""
    c = cast["host"]
    yield from freset(sw)
    for tag, x, y, z, yaw, back in (("channel start", 379, -60, 84, 180, 0), ("channel start, held", 379, -60, 84, 180, 1), ("channel by the shelf", 379, 120, 84, 180, 0),
                                    ("bend", 385, 385, 84, -135, 0), ("channel north", 230, 379, 84, -90, 0), ("tank", 60, 330, 5, -90, 0), ("tank corner", 150, 400, 5, -90, 0),
                                    ("behind the tank legs", 300, 200, 0, 180, 0)):
        fput(c, x, y, z, yaw)
        yield from wait(sw, 0.5)
        path, t = [], [0]

        def each(e):
            if e - t[0] > 0.25:
                t[0] = e
                f = feet(c["own"])
                path.append((round(f[0] - HX), round(f[1] - HY), round(f[2])))
        yield from hold(c, 1.5, move=(0, 1), jump=0.4 if not back else 1.2, each=each)
        yield from wait(sw, 0.5)
        f = feet(c["own"])
        say(tag, "->", (round(f[0] - HX), round(f[1] - HY), round(f[2])), "path", path)


TB["solo_f_escape"] = (solo_f_escape, 1)


def solo_f_slow(sw, cast):
    """the whole visit at 30 frames a second, and how long the frames took"""
    c = cast["host"]
    was = _SL.get_console_variable_float_value("t.MaxFPS")
    cmd(sw, "t.MaxFPS 30")
    dts = []
    try:
        p = Visitor(sw, c, lambda: dts.append(_GS.get_world_delta_seconds(sw)))
        yield from p.begin(1)
        yield from p.press_pedal(3)
        yield from p.to_bench()
        yield from calm(sw)
        yield from p.walk(150, 35, tol=14)
        yield from p.pump("30 fps: bench, full")
        yield from freset(sw, 0)
        yield from loaded(c, sw, 0, 2)
        for frm, j in (("bench", 0.4), ("chest", 0.05), ("chest", 0.4)):
            say("30 fps, 3 units", frm, j, (yield from jump8(c, sw, frm, j, after=1.4)))
    finally:
        cmd(sw, "t.MaxFPS %g" % was)
    d = sorted(dts)
    say("frames %d, middle %.1f ms, worst %.1f ms" % (len(d), d[len(d) // 2] * 1000, d[-1] * 1000))


def solo_f_perf(sw, cast):
    """frame times at full speed: bay 7 at rest, bay 8 at rest, bay 8 with everything moving"""
    c = cast["host"]
    def run(tag, gen):
        d = []
        for _ in gen:
            d.append(_GS.get_world_delta_seconds(sw))
            yield
        d.sort()
        say(tag, "frames %d, middle %.1f ms, 99%% %.1f ms, worst %.1f ms" % (len(d), d[len(d) // 2] * 1e3, d[int(len(d) * .99)] * 1e3, d[-1] * 1e3))
    yield from freset(sw)
    put(c, W0 * 6.5 - 240, 100, UP, 90)
    yield from wait(sw, 1.5)
    yield from run("bay 7, at rest", hold(c, 4))
    fput(c, -112, -330, 0, 70)
    yield from wait(sw, 1.5)
    yield from run("bay 8, at rest", hold(c, 4))
    yield from run("bay 8, three barrels under way", feed(c, sw, 3, 1.6))
    fput(c, -112, -330, 0, 70)
    yield from run("bay 8, from the door meanwhile", hold(c, 6))
    yield from run("bay 8, the spray", jump8(c, sw, "bench", 0.4))


def solo_f_film(sw, cast):
    """as the player sees it: a barrel on its way, the dry spray, the blown joint, both catches"""
    c = cast["host"]
    yield from freset(sw, 0)
    _GS.set_global_time_dilation(sw, 0.25)     # taking a picture takes longer than a frame: slowed, the jumps are the real ones
    f = film("f8_dry", sw, 0.15)
    say("dry", (yield from jump8(c, sw, "bench", 0.4, each=f, after=1.2)))
    _GS.set_global_time_dilation(sw, 1.0)
    yield from freset(sw, 0)
    fput(c, 200, -290, 0, 25, -4)
    f = film("f8_drop", sw, 0.3)
    yield from hold(c, 0.45, move=(0.35, 1), each=f)
    yield from hold(c, 1.8, each=f)
    fput(c, 235, 90, 155, 35, -14)
    f = film("f8_bend", sw, 0.5)
    yield from hold(c, 7.5, each=f)
    yield from feed(c, sw, 1)
    yield from calm(sw)
    yield from wait(sw, 1)
    _GS.set_global_time_dilation(sw, 0.25)
    f = film("f8_blown", sw, 0.15)
    say("blown", (yield from jump8(c, sw, "bench", 0.4, each=f, after=1.4)))
    f = film("f8_low", sw, 0.15)
    say("low", (yield from jump8(c, sw, "chest", 0.4, each=f, after=1.2)))
    _GS.set_global_time_dilation(sw, 1.0)


def solo_f_film2(sw, cast):
    c = cast["host"]
    yield from loaded(c, sw, 2, 3)
    fput(c, 150, 35, 155, 150, -14)
    yield from wait(sw, 0.8)
    _GS.set_global_time_dilation(sw, 0.25)
    f = film("f8_high", sw, 0.15)
    say("high", (yield from jump8(c, sw, "bench", 0.4, each=f, after=1.5)))
    _GS.set_global_time_dilation(sw, 1.0)
    f = film("f8_paddle", sw, 0.4)
    fput(c, 20, 205, 0, 30)
    yield from hold(c, 0.55, move=(-0.45, 1), each=f)
    yield from hold(c, 2.6, each=f)


TB.update({"solo_f_slow": (solo_f_slow, 1), "solo_f_perf": (solo_f_perf, 1), "solo_f_film": (solo_f_film, 1), "solo_f_film2": (solo_f_film2, 1)})


def solo_f_naive(sw, cast):
    """a player who never lets go of forward: from the bench at every distance, walking and sprinting; is it on the pump?"""
    c = cast["host"]
    yield from freset(sw)
    for x in (230, 170, 120):
        for run in (0.0, 0.12, 0.4):
            fput(c, x, 35, 155, 180)
            yield from wait(sw, 0.4)
            hit, t, top = [], now(sw), 0
            def each(e):
                hit.append(feet(c["own"]))
            yield from hold(c, 0.08, move=(0, 1), each=each)
            yield from hold(c, 1.7, move=(0, 1), jump=run, each=each)
            land = next((p for k, p in enumerate(hit) if p[2] < 12 and k > 5), None)
            yield from wait(sw, 1.6)
            say("from x", x, "jump", run, "lands", land and (round(land[0] - HX), round(land[1] - HY), round(land[2])), "top", round(max(p[2] for p in hit)))


TB["solo_f_naive"] = (solo_f_naive, 1)


def solo_f_exit2(sw, cast):
    """out of the channel straight after another jump, watched until it is over; then again from where it ended"""
    c = cast["host"]
    yield from freset(sw)
    fput(c, 379, -160, 84, 90)
    yield from wait(sw, 0.5)
    yield from hold(c, 1.0, jump=0.4)
    fput(c, 379, -60, 84, 180)
    path = []
    t, last = now(sw), -1
    g = hold(c, 0.9, move=(0, 1), jump=0.35)
    while now(sw) - t < 4:
        try:
            next(g)
        except StopIteration:
            pass
        if now(sw) - t - last > 0.2:
            last = now(sw) - t
            f = feet(c["own"])
            path.append((round(last, 1), round(f[0] - HX), round(f[2])))
        yield
    say("exit after a jump (s, x, z):", path)
    yield from hold(c, 1.2, move=(0, 1), jump=0.4)
    yield from wait(sw, 0.8)
    f = feet(c["own"])
    say("one more jump:", (round(f[0] - HX), round(f[1] - HY), round(f[2])))


TB["solo_f_exit2"] = (solo_f_exit2, 1)
