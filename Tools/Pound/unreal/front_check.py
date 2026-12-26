# front_check.py: M1 The Front in Pound_Facility, played with real input.  (2026-12-24)
#   exec(open(".../front_check.py").read(), globals()); tb("solo_f_before")   # any name in TB; see toybench_check.py
# Places are the world's. Pictures: Saved/Pound/Front/<folder>/, lines: Saved/Pound/Scripted/tb_<name>.txt
exec(open(r"C:\Projects\CatVentures\Tools\Pound\unreal\pound_opening_check.py").read(), globals())      # floor_path, one
exec(open(r"C:\Projects\CatVentures\Tools\Pound\unreal\boiler_check.py").read(), globals())
FDIR = r"C:\Projects\CatVentures\Saved\Pound\Front"


def snap(folder, n, w=1280, h=720):
    d = os.path.join(FDIR, folder)
    os.makedirs(d, exist_ok=True)
    unreal.AutomationLibrary.take_high_res_screenshot(w, h, os.path.join(d, n + ".png"))


# (name, x, y, floor z, yaw, pitch): +x east, yaw 90 = south
FVIEWS = (("01_hatch_out", 562, 3215, 0, 20, -8), ("02_corridor", 1500, 3262, 0, 0, -8), ("03_stair_fork", 2600, 3262, 0, 0, -8), ("04_corridor_end", 3250, 3262, 0, 0, -8),
          ("05_west_walk", 3480, 3400, 0, 90, -8), ("06_south_walk", 3490, 4150, 0, 0, -8), ("07_hall_door", 4162, 4180, 0, 90, -8), ("08_hall", 4300, 4700, 0, 80, -8),
          ("09_treadle", 4500, 5190, 0, 90, -10), ("10_look_back", 4500, 5300, 0, -90, -8), ("11_office_door", 5500, 4640, 0, 0, -8), ("12_office", 6300, 4700, 0, 20, -8),
          ("13_lobby", 6800, 4838, 0, 0, -8), ("14_stairs_down", 2812, 3045, 0, 0, -20), ("15_stairs_half", 3287, 2830, -247, 180, -20), ("16_tunnel_c", 2812, 2600, -494, -90, -8),
          ("17_tee", 2812, 2250, -494, -60, -8), ("18_tunnel", 3600, 2137, -494, 0, -8), ("19_boiler_door", 4500, 2137, -494, -20, -8), ("20_boiler_in", 4837, 2080, -494, -90, -8),
          ("21_boiler_out", 4837, 1720, -494, 90, -8))


def tour(folder):
    def f(sw, cast):
        c = cast["host"]
        cmd(sw, "cat.Opening.Auto 0")
        for n, x, y, z, yaw, p in FVIEWS:
            put(c, x, y, z + UP, yaw, p)
            yield from wait(sw, 1.3)
            snap(folder, n)
            yield from wait(sw, 0.35)
        say("tour", folder, "done", feet(c["own"]))
    return f


TB["solo_f_before"] = (tour("before"), 1)


def look(sw, c, folder, rows):
    for n, x, y, z, yaw, p in rows:
        put(c, x, y, z + UP, yaw, p)
        yield from wait(sw, 1.3)
        snap(folder, n)
        yield from wait(sw, 0.35)


def f_close(sw, cast, folder="close"):
    """the machine near by, in each of its states"""
    c = cast["host"]
    cmd(sw, "cat.Opening.Auto 0")
    yield from look(sw, c, folder, (("a_shut", 4500, 5000, 0, 90, -8), ("b_stand", 4560, 5380, 0, 110, -8), ("c_cage", 7100, 4760, 0, 15, -5), ("d_cage_in", 7440, 4880, 0, 0, -20), ("e_dog_arch", 4837, 4180, 0, 90, -6)))
    cmd(sw, "cat.Front.Clear Cats")
    cmd(sw, "cat.Front.Clear Below")
    yield from look(sw, c, folder, (("f_two_clear", 4500, 5000, 0, 90, -8), ("g_gap_light", 4162, 5450, 0, 90, -4), ("h_hall_lit", 4612, 4180, 0, 90, -8), ("i_corridor_lit", 2300, 3262, 0, 0, -8)))
    cmd(sw, "cat.Front.Clear Part")
    yield from look(sw, c, folder, (("j_seated", 4560, 5380, 0, 110, -8),))
    cmd(sw, "cat.Front.Status")


TB["solo_f_after"] = (tour("after"), 1)
TB["solo_f_close"] = (f_close, 1)


# ------------------------------------------------------------------ what every machine knows of the front
def front(w):
    for a in _GS.get_all_actors_of_class(w, unreal.CatFront):
        return a


def fst(w):
    f = front(w)
    q = where(props(w)["Front_Piece"])
    return {"clear": "".join(n[0] if f.is_wing_clear(getattr(unreal.CatFrontWing, n)) else "-" for n in ("CATS", "BELOW", "CLINIC", "DOGS")).replace("CB", "CB"),
            "lift": tuple(round(f.get_shown_lift(i)) for i in range(4)), "home": f.is_part_home(), "open": f.is_open(), "piece": tuple(round(v) for v in (q.x, q.y, q.z))}


class World(Player):
    """input only, in the world's coordinates"""
    def at(self):
        return feet(self.c["own"])

    def go(self, pts, grab=False, sprint=False, near=35.0, secs=25.0, until=None):
        """steer along the points without stopping"""
        k, t = 0, now(self.w)
        while k < len(pts) and now(self.w) - t < secs:
            if self.dist(*pts[k]) < near:
                k += 1
                continue
            e = self.turn(*pts[k])
            if abs(e) < 60:
                self.press(_IA["Move"], 0.0, 1.0)
            if sprint:
                self.press(_IA["Sprint"])
            if grab:
                self.press(IA_GRAB)
            if until and until():
                return True
            yield from self.frame()
        ok = k == len(pts)
        self.fails += not (ok or until)
        say("   to", pts[-1], "->", tuple(round(v) for v in self.at()), "in %.0f s" % (now(self.w) - t), "" if ok else "<<< STOPPED at point %d" % k)
        return ok

    def piece(self):
        q = where(props(self.w)["Front_Piece"])
        return round(q.x), round(q.y), round(q.z)

    # ---- the staff's cage
    def into_cage(self):
        for _ in range(3):
            yield from self.go([(7300, 4480), (7510, 4440)])
            if (yield from self.leap(7510, 4646, 130, 112, name="floor to cupboard")):
                yield from self.leap(7535, 4775, 110, 228, stop=25, name="cupboard to the rim")
                yield from self.walk(7535, 4800, tol=20, secs=3)
                if self.at()[1] > 4715 and self.at()[2] < 20:
                    return True
        return False

    def swat_out(self):
        for k in range(6):
            x, y, z = self.piece()
            if x < 7330:
                break
            yield from self.walk(min(x + 70, 7612), y, tol=14, secs=4)
            yield from self.face(x, y)
            t = now(self.w)
            while now(self.w) - t < 1.0 and self.dist(x, y) > 31:
                self.turn(x, y)
                self.press(_IA["Move"], 0.0, 0.6)
                yield from self.frame()
            self.press(IA_SWAT)
            yield from self.rest(2.2)
            say("   swat", k + 1, (x, y, z), "->", self.piece())
        return self.piece()[0] < 7330

    def out_of_cage(self):
        for _ in range(3):
            yield from self.walk(7421, 4930, tol=16)
            if (yield from self.leap(7421, 4756, 120, 110, stop=20, name="floor to shelf")):
                yield from self.leap(7421, 4660, 120, 228, name="shelf to the rim")
                yield from self.walk(7421, 4600, tol=20, secs=3)
                if self.at()[1] < 4700 or self.at()[0] < 7340:
                    return True
        return False

    def take(self):
        """walk up to the piece and bite"""
        for _ in range(4):
            x, y, z = self.piece()
            t = now(self.w)
            yield from self.face(x, y)
            while now(self.w) - t < 6 and self.dist(x, y) > 48:
                self.turn(x, y)
                self.press(_IA["Move"], 0.0, 0.7)
                yield from self.frame()
            t = now(self.w)
            while now(self.w) - t < 0.6:
                self.press(IA_GRAB)
                yield from self.frame()
            if self.c["own"].is_grabbing:
                return True
            yield from self.rest(0.3)
        say("<<< could not take the piece", self.piece(), "cat at", self.at())
        self.fails += 1
        return False

    def bring(self):
        home = lambda: front(self.w).is_part_home()
        for k in range(4):
            if not (yield from self.take()):
                return False
            x, y, _ = self.at()
            pts = [(6640, 4850), (6500, 4650), (5700, 4612), (5512, 4720), (5512, 5380), (4760, 5440), (4500, 5420), (4500, 5530)]
            while len(pts) > 2 and x < pts[0][0] + 60 and (x < 5500 or pts[0][0] > x):
                pts.pop(0)
            yield from self.go(pts, grab=True, near=45, secs=45, until=home)
            yield from self.rest(0.6)
            if home():
                say("   the piece is home; cat at", tuple(round(v) for v in self.at()))
                return True
            say("   let go of it at", self.piece())
        self.fails += 1
        return False

    def treadle(self, x=4500):
        yield from self.go([(x, 5080)])
        a = fst(self.w)["lift"]
        yield from self.go([(x, 5200)], near=20)
        f, top, col, turn = front(self.w), [0] * 4, 0.0, 0.0
        t = now(self.w)
        while now(self.w) - t < 1.7:
            top = [max(p, f.get_shown_lift(i)) for i, p in enumerate(top)]
            col, turn = max(col, f.get_collar()), max(turn, f.get_shaft_angle())
            yield from self.frame()
        say("   pressed: collar %.2f, shaft %.0f deg, shutters %s -> at most %s" % (col, turn, a, [round(v, 1) for v in top]), fst(self.w))


# ------------------------------------------------------------------ the whole way, by input alone, from the start of a normal game
def solo_f_route(sw, cast, pics=None):
    """the kennel, the scale, the corridor, the front, the cage, the carry, the stairs, the flume, and back to a changed shutter"""
    c = cast["host"]
    p = World(sw, c, film(pics, sw, 1.0) if pics else None)
    t0 = now(sw)
    at = lambda: "at %.0f s:" % (now(sw) - t0)
    hatch = [x for x in all_of(sw, "CatSashGate") if x.get_editor_property("plate")][0]
    yield from p.learn()
    d = one(sw, "CatOpeningDirector")
    while "DONE" not in str(d.get_stage()):
        yield from p.frame()
    yield from p.rest(2.5)
    say(at(), "the kennels are open", tuple(round(v) for v in p.at()))
    yield from p.go([(690, p.at()[1])])
    box = [q for n, q in props(sw).items() if n.endswith("East_box")][0]
    caught = lambda: hatch.get_editor_property("latch_time") >= 0
    for _ in range(5):
        x, y, _z = p.at()
        b = where(box)
        if b.y < 2860:                                             # to the big box, from the scale's side of it
            yield from p.go((floor_path(sw, (x, y), (b.x, b.y + 82), r=22.0) or [(b.x, b.y + 82)]), near=22, secs=22)
            t = now(sw)
            while now(sw) - t < 2 and not c["own"].is_grabbing:
                p.turn(b.x, b.y)
                p.press(_IA["Move"], 0.0, 0.5)
                if now(sw) - t > 0.7:
                    p.press(IA_GRAB)
                yield from p.frame()
            say("   the big box at", (round(b.x), round(b.y)), "cat", tuple(round(v) for v in p.at()), "bitten", c["own"].is_grabbing)
        t = now(sw)
        while now(sw) - t < 2.6 and not caught():                  # back on to the scale with it
            p.press(IA_GRAB)
            if p.at()[1] < 2990:
                p.press(_IA["Move"], 0.0, 1.0)
            p.turn(1276, 3400)
            yield from p.frame()
        yield from p.rest(1.0)
        if caught():
            break
    say(at(), "the hatch is", "CAUGHT" if hatch.get_editor_property("latch_time") >= 0 else "<<< NOT CAUGHT", fst(sw))
    yield from p.rest(3.0)
    for r in (22.0, 18.0, 16.0):                                       # round whatever the box has pushed about
        x, y, _z = p.at()
        way = floor_path(sw, (x, y), (1012.5, 3050.0), r=r)
        if way and (yield from p.go(way + [(1012.5, 3230)], near=22, secs=14)):
            break
    assert p.at()[1] > 3150, "still in Cat Holding at %s" % (p.at(),)
    # ---- the line to the front
    yield from p.go([(1200, 3278), (3440, 3278), (3468, 4150), (4120, 4192), (4162, 4300)], sprint=True)
    say(at(), "in the hall", fst(sw))
    yield from p.go([(4300, 4900), (4500, 5080)])
    yield from p.rest(1.5)
    say(at(), "before the shutters", fst(sw))
    yield from p.treadle()
    # ---- the piece
    yield from p.go([(4760, 5440), (5512, 5440), (5512, 4640), (5700, 4612), (6500, 4640), (6700, 4850), (7200, 4850)], sprint=True)
    say(at(), "at the cage", p.piece())
    ok = yield from p.into_cage()
    ok = ok and (yield from p.swat_out())
    ok = ok and (yield from p.out_of_cage())
    say(at(), "out again" if ok else "<<< CAGE FAILED", p.piece())
    yield from p.bring()
    say(at(), "the drive", fst(sw))
    yield from p.go([(4700, 5420), (4720, 5080)])
    yield from p.treadle()
    # ---- Below
    yield from p.go([(4612, 4900), (4612, 4200), (4500, 4160), (3520, 4160), (3500, 3270), (2830, 3246), (2790, 3120), (2800, 3045), (3270, 3045), (3270, 2805), (2800, 2805), (2795, 2160), (2900, 2137),
                      (4790, 2137), (4837, 2060), (4837, 1905)], sprint=True, secs=60)
    say(at(), "in the boiler room", tuple(round(v) for v in p.at()))
    b = Cat(sw, c, p.snap)
    b.gain, b.t0 = p.gain, now(sw)
    yield from b.chock()
    yield from b.rest(2.0)
    yield from b.to_deck()
    yield from b.brake()
    yield from b.settle()
    yield from b.walk(160, 35, tol=14)
    got = yield from b.pump("deck, full")
    say(at(), "the water", "CONNECTED" if got else "<<< NOT CONNECTED", fst(sw))
    # ---- and back
    yield from b.walk(-112, -330, tol=30)
    yield from p.go([(4837, 2100), (4790, 2137), (2900, 2137), (2790, 2180), (2795, 2760), (2830, 2805), (3270, 2805), (3280, 3045), (2830, 3045), (2790, 3130), (2830, 3246), (3440, 3246), (3500, 4100),
                      (4560, 4160), (4612, 4300)], sprint=True, secs=60)
    say(at(), "back at the hall, before the shutters are in view", fst(sw))
    yield from p.go([(4612, 4850), (4540, 5060)])
    yield from p.rest(2.0)
    say(at(), "before the shutters", fst(sw))
    yield from p.treadle()
    s = fst(sw)
    say("ROUTE", "AS MEANT" if s["lift"][0] == 20 and s["lift"][2] == 20 and s["home"] and not s["open"] else "<<< NOT AS MEANT", "in %.0f s," % (now(sw) - t0), "missed steps", p.fails + b.fails)


def fsetup(sw, cast):
    cmd(sw, "cat.Opening.Auto 0")
    cmd(sw, "cat.Front.Reset")
    p = World(sw, cast["host"])
    yield from p.learn()
    return p


def solo_f_cage(sw, cast, fps=0):
    """in, out, the carry and the seat; then the reset"""
    if fps:
        was = _SL.get_console_variable_float_value("t.MaxFPS")
        cmd(sw, "t.MaxFPS %d" % fps)
    p = yield from fsetup(sw, cast)
    put(cast["host"], 6900, 4838, UP, 0)
    yield from p.rest(1.0)
    t = now(sw)
    ok = yield from p.into_cage()
    say("piece at", p.piece())
    ok = ok and (yield from p.swat_out())
    ok = ok and (yield from p.out_of_cage())
    say("CAGE", "ok" if ok else "<<< FAILED", "in %.0f s" % (now(sw) - t), "dt %.4f" % _GS.get_world_delta_seconds(sw))
    ok = yield from p.bring()
    say("CARRY", "ok" if ok else "<<< FAILED", "in %.0f s" % (now(sw) - t), fst(sw))
    yield from p.treadle(4640)
    cmd(sw, "cat.Front.Reset")
    yield from wait(sw, 2.5)
    b = props(sw)["Front_Piece"].get_editor_property("body")
    say("after a reset", fst(sw), "seen", b.is_visible(), "solid", props(sw)["Front_Piece"].get_actor_enable_collision(), "missed steps", p.fails)
    if fps:
        cmd(sw, "t.MaxFPS %g" % was)


def solo_f_press(sw, cast):
    """early, held, repeated and hasty presses; the four in several orders; the finale and what stands behind it"""
    import itertools
    p = yield from fsetup(sw, cast)
    c = cast["host"]
    f = front(sw)
    put(c, 4500, 5050, UP, 90)
    yield from p.rest(0.8)
    yield from p.treadle()
    say("held for 2 s more:", "collar", round(f.get_collar(), 2))
    cmd(sw, "cat.Front.Clear Part")
    yield from p.rest(1.0)
    yield from p.treadle()
    for n, order in enumerate((("Dogs", "Below", "Clinic", "Cats"), ("Below", "Cats", "Dogs", "Clinic"), ("Clinic", "Part", "Cats", "Dogs", "Below"))):
        cmd(sw, "cat.Front.Reset")
        yield from p.rest(2.2)
        if "Part" not in order:
            cmd(sw, "cat.Front.Clear Part")
        yield from p.go([(4500, 5100), (4500, 5200)], near=20)          # standing on it all the while
        for w in order:
            cmd(sw, "cat.Front.Clear " + w)
            yield from p.rest(1.2)
        say("order", order, "standing on the treadle:", fst(sw), "<<< OPENED BY HOLDING" if f.is_open() else "still shut, as meant")
        yield from p.go([(4500, 5060)])
        yield from p.treadle()
        say("   a fresh step:", "OPENS" if f.is_open() else "<<< DOES NOT OPEN")
    t = now(sw)
    while now(sw) - t < 6:
        yield
    say("after the run", fst(sw))
    for x in (4162, 4837):
        put(c, x, 5450, UP, 90)
        yield from p.rest(0.4)
        yield from hold(c, 2.2, move=(0, 1), yaw=90)
        a = feet(c["own"])
        yield from hold(c, 1.6, move=(0, 1), jump=0.5, yaw=90)
        say("out through the open arch: at the fence", a, "after a jump", feet(c["own"]), "<<< GOT OUT" if a[1] > 5710 or feet(c["own"])[1] > 5710 else "held")
        yield from p.go([(x, 5400)], secs=5)


def solo_f_bypass(sw, cast):
    """a freed shutter, every shut one, the cage from inside, the ground outside"""
    p = yield from fsetup(sw, cast)
    c = cast["host"]
    cmd(sw, "cat.Front.Clear All")
    put(c, 4300, 5000, UP, 90)
    yield from p.rest(5.0)
    for x in (4100, 4162, 4230, 4387, 4500, 4612, 4837, 4905):
        far = 0
        for jump in (0.0, 0.5):
            put(c, x, 5380, UP, 90)
            yield from p.rest(0.25)
            t = now(sw)
            yield from hold(c, 1.8, move=(0, 1), jump=jump, yaw=90, each=lambda e: p.press(_IA["Sprint"]))
            far = max(far, feet(c["own"])[1])
            top = feet(c["own"])[2]
        say("run and jump at the front, x", x, "-> furthest", far, "height", top, "<<< THROUGH" if far > 5606 else "held")
    for x, y in ((7610, 4730), (7610, 4970), (7380, 4970), (7500, 4850), (7400, 4860)):
        put(c, x, y, UP, 0)
        yield from p.rest(0.5)
        say("trapped in the cage from", (x, y), "OUT" if (yield from p.out_of_cage()) else "<<< TRAPPED", feet(c["own"]))
    for x, yaw in ((7300, 0), (7400, 180)):
        for jump in (0.0, 0.05):
            put(c, x, 4900, UP, yaw)
            yield from p.rest(0.4)
            yield from hold(c, 1.5, move=(0, 1), jump=jump, yaw=yaw)
            q = feet(c["own"])[0]
            say("under the wire from x", x, "->", q, "<<< THROUGH" if (q > 7350) == (x == 7300) else "held")
    for n, x, y, z in (("forecourt", 4500, 5900, 0), ("the lawn west", 300, 5000, 0), ("off the lobby roof", 7760, 4700, 500)):
        put(c, 4500, 4900, UP, 90)
        yield from p.rest(2.0)
        put(c, x, y, z + UP + 5, 90)
        yield from p.rest(3.0)
        a = feet(c["own"])
        say("put out of doors:", n, "->", a, "back" if abs(a[0] - 4500) < 300 else "<<< STILL OUT")


def solo_f_lost(sw, cast):
    """the piece left about. The rooms it may lie in are shrunk round it, since a script cannot put a loose prop somewhere"""
    p = yield from fsetup(sw, cast)
    c = cast["host"]
    f = front(sw)
    f.set_editor_property("part_forgotten_after", 6.0)
    grounds, rooms = f.get_editor_property("grounds"), f.get_editor_property("part_rooms")
    here = unreal.Box(_V(4000, 4300, -100), _V(5000, 5500, 500))
    for n, g, r, away, s in (("left in the lobby, nobody near", grounds, rooms, True, 10), ("off its way, a cat near", grounds, [here], False, 9), ("off its way, nobody near", grounds, [here], True, 10),
                             ("out of doors", [here], rooms, True, 4)):
        cmd(sw, "cat.Front.Reset")
        yield from wait(sw, 2.2)
        put(c, 7605, 4760, UP, 90)
        yield from p.rest(0.4)
        yield from p.swat_out()
        if away:
            put(c, 4500, 4900, UP, 90)
        else:
            put(c, 7000, 4500, UP, 90)
        f.set_editor_property("grounds", g)
        f.set_editor_property("part_rooms", r)
        a = p.piece()
        yield from wait(sw, s)
        q = p.piece()
        say("the piece", n, a, "->", q, "BACK IN ITS CAGE" if q[0] > 7480 else "stays")
        f.set_editor_property("grounds", grounds)
        f.set_editor_property("part_rooms", rooms)


TB.update({"solo_f_route": (solo_f_route, 1), "solo_f_cage": (solo_f_cage, 1), "solo_f_cage30": (lambda sw, cast: solo_f_cage(sw, cast, 30), 1),
           "solo_f_press": (solo_f_press, 1), "solo_f_bypass": (solo_f_bypass, 1), "solo_f_lost": (solo_f_lost, 1)})


def solo_f_paw(sw, cast):
    """the piece on the floor: swats from several distances and sides, then a cat that just walks into it"""
    c = cast["host"]
    p = yield from fsetup(sw, cast)
    put(c, 7605, 4850, UP, 180)
    yield from p.rest(0.5)
    p.press(IA_SWAT)
    yield from p.rest(2.5)
    for d, side in ((56, 0), (46, 0), (40, 0), (34, 0), (34, 90), (40, 90), (34, 45)):
        a = p.piece()
        r = math.radians(side)
        put(c, a[0] + d * math.cos(r), a[1] + d * math.sin(r), UP, 180 + side)
        yield from p.rest(0.4)
        a = p.piece()
        p.press(IA_SWAT)
        yield from p.rest(1.4)
        say("swat from", d, "side", side, a, "->", p.piece(), "HIT" if math.dist(a, p.piece()) > 5 else "miss")
    a = p.piece()
    put(c, a[0] + 90, a[1], UP, 180)
    yield from p.rest(0.4)
    yield from hold(c, 1.5, move=(0, 1), yaw=180)
    say("walked into it", a, "->", p.piece())


TB["solo_f_paw"] = (solo_f_paw, 1)


# ------------------------------------------------------------------ two machines
def both(sw, cast, tag):
    a, b = fst(sw), fst(cast["client"]["world"])
    same = all(a[k] == b[k] for k in ("clear", "home", "open")) and math.dist(a["piece"], b["piece"]) < 25
    say(tag, "\n      host ", a, "\n      guest", b, "" if same else "\n      <<< THEY DIFFER")


def duo_f_guest(sw, cast):
    """the guest, 80 ms away, does the cage, the carry and the treadle by input"""
    c, h = cast["client"], cast["host"]
    cmd(sw, "cat.Opening.Auto 0")
    cmd(sw, "cat.Front.Reset")
    lag(cast, 80)
    put(h, 4900, 4900, UP, 0)
    yield from bgo_w(c, 6900, 4838, 0, 0)
    p = World(sw, c)
    p.w = sw
    yield from p.learn()
    t = now(sw)
    ok = yield from p.into_cage()
    ok = ok and (yield from p.swat_out())
    ok = ok and (yield from p.out_of_cage())
    say("GUEST CAGE", "ok" if ok else "<<< FAILED", "in %.0f s" % (now(sw) - t))
    both(sw, cast, "after the cage")
    ok = yield from p.bring()
    yield from p.rest(1.0)
    both(sw, cast, "GUEST CARRY " + ("ok" if ok else "<<< FAILED") + " in %.0f s" % (now(sw) - t))
    yield from p.go([(4640, 5080), (4640, 5200)], near=20)
    top = [0.0, 0.0]
    t = now(sw)
    while now(sw) - t < 2.2:
        top = [max(x, front(w).get_shaft_angle()) for x, w in zip(top, (sw, c["world"]))]
        yield
    say("the guest's press turns the shaft on the host %.0f, on the guest %.0f degrees" % tuple(top))
    lag(cast, 0)


def bgo_w(c, x, y, z, yaw):
    for _ in range(3):
        put(c, x, y, z + UP, yaw)
        yield from wait(c["world"], 0.5)


def duo_f_split(sw, cast):
    """each cat sees a shutter let go for itself; a sleeper on the treadle; two mouths on the piece; gone with it in the mouth; joining late"""
    c, h = cast["client"], cast["host"]
    cw = c["world"]
    cmd(sw, "cat.Opening.Auto 0")
    cmd(sw, "cat.Front.Reset")
    lag(cast, 80)
    put(h, 4500, 5000, UP, 90)
    yield from bgo_w(c, 2812, 2400, -494, 90)
    cmd(sw, "cat.Front.Clear Cats")
    cmd(sw, "cat.Front.Clear Below")
    yield from wait(sw, 3.5)
    a, b = fst(sw)["lift"], fst(cw)["lift"]
    say("two wings clear; the host at the front, the guest in the tunnel: host sees", a, "guest", b, "ok" if a[0] == 20 and b == (0, 0, 0, 0) else "<<< NOT AS MEANT")
    yield from bgo_w(c, 4300, 4900, 0, 80)
    yield from wait(sw, 3.5)
    b = fst(cw)["lift"]
    say("the guest walks up: sees", b, "ok" if b[0] == 20 and b[2] == 20 else "<<< NOT SEEN")
    # a sleeper
    yield from bgo_w(c, 4400, 5200, 0, 90)
    yield from wait(sw, 1.6)
    put(h, 4600, 5060, UP, 90)
    yield from wait(sw, 0.5)
    w = World(sw, h)
    yield from w.learn()
    yield from w.go([(4600, 5200)], near=20)
    top = 0
    t = now(sw)
    while now(sw) - t < 1.0:
        top = max(top, front(sw).get_collar())
        yield
    say("the guest lies on the treadle, the host steps on: collar %.2f" % top, "ok" if top > 0.9 else "<<< BLOCKED")
    # two mouths
    put(h, 7605, 4760, UP, 90)
    yield from w.rest(0.4)
    yield from w.swat_out()
    x, y, _ = w.piece()
    put(h, x + 45, y, UP, 180)
    yield from bgo_w(c, x - 45, y, 0, 0)
    yield from together(hold(h, 2.5, move=(0, 1), grab=True, yaw=0), hold(c, 2.5, move=(0, 1), grab=True, yaw=180))
    say("both bite, both pull: host holds", h["own"].is_grabbing, "guest holds", c["auth"].is_grabbing)
    both(sw, cast, "contended")
    yield from wait(sw, 1.5)
    both(sw, cast, "let go")
    lag(cast, 0)


def duo_f_leave(sw, cast):
    """the guest leaves with the piece in its mouth; joins with things done; the host seats it; joins again"""
    c, h = cast["client"], cast["host"]
    cmd(sw, "cat.Opening.Auto 0")
    cmd(sw, "cat.Front.Reset")
    put(h, 7605, 4760, UP, 90)
    w = World(sw, h)
    yield from w.learn()
    yield from w.swat_out()
    x, y, _ = w.piece()
    yield from bgo_w(c, x + 45, y, 0, 180)
    yield from hold(c, 0.7, grab=True)
    say("the guest holds it", c["auth"].is_grabbing)
    yield from hold(c, 1.5, grab=True, move=(0, 1), yaw=180)
    a = w.piece()
    cmd(c["world"], "disconnect", c["pc"])
    yield from wait(sw, 3.0)
    say("the guest is gone: the piece from", a, "to", w.piece(), fst(sw))
    cmd(sw, "cat.Front.Clear Below")
    put(h, 7100, 4600, UP, 90)
    if not (yield from rejoin_f(sw, cast)):
        return
    yield from wait(sw, 3.5)
    both(sw, cast, "joined with Below clear (the host has not been to look)")
    ok = yield from w.bring()
    yield from wait(sw, 1.0)
    both(sw, cast, "the host brought the piece it had dropped: " + ("ok" if ok else "<<< FAILED"))
    cw = cast["client"]["world"]
    cmd(cw, "disconnect", _GS.get_player_controller(cw, 0))
    yield from wait(sw, 1.5)
    for n in ("Cats", "Dogs", "Clinic"):
        cmd(sw, "cat.Front.Clear " + n)
    if (yield from rejoin_f(sw, cast)):
        yield from wait(sw, 3.5)
        both(sw, cast, "joined with everything ready")
        cw = cast["client"]["world"]
        q = props(cw)["Front_Piece"]
        say("the loose piece on the late machine: seen", q.get_editor_property("body").is_visible(), "solid", q.get_actor_enable_collision())
        yield from w.go([(4640, 5080), (4640, 5200)], near=20)
        yield from wait(sw, 6.5)
        both(sw, cast, "opened")
        cmd(sw, "cat.Front.Reset")
        yield from wait(sw, 3.5)
        both(sw, cast, "reset")


def rejoin_f(sw, cast):
    ok = yield from rejoin(sw, cast)
    return ok


TB.update({f.__name__: (f, 2) for f in (duo_f_guest, duo_f_split, duo_f_leave)})


def run_all(*names):
    """several checks, one play session after another; each leaves its own flag and lines"""
    for n in names:
        f = os.path.join(SCRIPTED, "_tb_%s.flag" % n)
        if os.path.exists(f):
            os.remove(f)
    st = {"left": list(names), "on": None, "t": time.time() + 1}

    def tick(_dt):
        if time.time() < st["t"]:
            return
        if st["on"]:
            if os.path.exists(os.path.join(SCRIPTED, "_tb_%s.flag" % st["on"])):
                st["on"] = None
                st["t"] = time.time() + 2.0
                session_stop()
            return
        if not st["left"]:
            unreal.unregister_slate_post_tick_callback(st["h"])
            return
        if not _LES.is_in_play_in_editor():
            st["on"] = st["left"].pop(0)
            st["t"] = time.time() + 1.0
            tb(st["on"])
    st["h"] = unreal.register_slate_post_tick_callback(tick)
    __main__._runner = st


def solo_f_shots(sw, cast):
    """the moments, from the cat's own camera while it plays"""
    p = yield from fsetup(sw, cast)
    c, d = cast["host"], "moments"

    def press(tag, times):
        put(c, 4500, 5090, UP, 90, pitch=-8)
        yield from p.rest(1.3)
        n = front(sw)
        k = 0
        t = now(sw)
        while now(sw) - t < 1.2 and feet(c["own"])[1] < 5170:
            p.press(_IA["Move"], 0.0, 1.0)
            yield
        t = now(sw)
        while k < len(times):
            if now(sw) - t >= times[k]:
                snap(d, "%s_%d" % (tag, k), 1600, 900)
                k += 1
            yield
    yield from press("a_gap", (0.0, 0.3))
    put(c, 4162, 4400, UP, 80, pitch=-8)
    yield from p.rest(1.0)
    cmd(sw, "cat.Front.Clear Cats")
    t, k = now(sw), 0
    for s in (0.3, 0.8, 1.8):
        while now(sw) - t < s:
            yield
        snap(d, "b_cats_goes_%d" % k, 1600, 900)
        k += 1
    yield from p.rest(1.0)
    cmd(sw, "cat.Front.Clear Part")
    yield from p.rest(0.8)
    yield from press("c_turns", (0.3,))
    for w in ("Below", "Clinic", "Dogs"):
        cmd(sw, "cat.Front.Clear " + w)
    put(c, 4500, 4950, UP, 90, pitch=-8)
    yield from p.rest(5.0)
    snap(d, "d_ready", 1600, 900)
    yield from p.rest(0.4)
    yield from press("e_opens", (1.0, 2.4, 6.0))
    yield from p.rest(0.5)
    for n, x, y, yaw in (("f_at_the_fence", 4612, 5560, 90), ("g_open_wide", 4500, 4500, 90)):
        put(c, x, y, UP, yaw, pitch=-6)
        yield from p.rest(1.2)
        snap(d, n, 1600, 900)
        yield from p.rest(0.4)


TB["solo_f_shots"] = (solo_f_shots, 1)


def duo_f_tug(sw, cast):
    """both cats really hold the piece and pull apart; then the guest carries it off alone and drops out of the game with it in its mouth"""
    c, h = cast["client"], cast["host"]
    cmd(sw, "cat.Opening.Auto 0")
    cmd(sw, "cat.Front.Reset")
    put(h, 7605, 4850, UP, 180)
    a, b = World(sw, h), World(sw, c)
    yield from a.learn()
    yield from a.rest(0.4)
    yield from a.swat_out()
    yield from a.rest(2.5)
    x, y, _ = a.piece()
    put(h, x, y - 120, UP, 90)
    yield from bgo_w(c, x, y + 120, 0, -90)
    yield from b.learn()
    ok = yield from a.take()
    say("the host bites:", ok)
    st = {"t": now(sw), "n": 0, "far": 0.0}
    grabs = lambda: (h["own"].is_grabbing, c["auth"].is_grabbing)

    def keep():                                  # the host pulls east all the while
        while now(sw) - st["t"] < 7.0:
            a.press(IA_GRAB)
            if now(sw) - st["t"] > 4.0:
                a.turn(x, y - 900)
                a.press(_IA["Move"], 0.0, 1.0)
            yield

    def other():
        g = b.take()
        r = False
        try:
            while True:
                next(g)
                b.press(IA_GRAB) if c["own"].is_grabbing else None
                yield
        except StopIteration as e:
            r = e.value
        say("the guest bites the same piece:", r, "holding (host, guest)", grabs())
        while now(sw) - st["t"] < 7.0:
            b.press(IA_GRAB)
            if now(sw) - st["t"] > 4.0:
                b.turn(x, y + 900)
                b.press(_IA["Move"], 0.0, 1.0)
            if all(grabs()):
                st["n"] += 1
            yield
    yield from together(keep(), other())
    say("pulling apart: both held for", st["n"], "frames; now (host, guest)", grabs(), "piece", a.piece())
    yield from wait(sw, 1.5)
    both(sw, cast, "all let go")
    # ---- gone with it in the mouth
    put(h, 7100, 4400, UP, 90)
    for _ in range(3):
        if (yield from b.take()):
            break
    t = now(sw)
    while now(sw) - t < 1.5:
        b.press(IA_GRAB)
        b.turn(7000, 4450)
        b.press(_IA["Move"], 0.0, 1.0)
        yield
    q = a.piece()
    held = c["auth"].is_grabbing
    cmd(c["world"], "disconnect", c["pc"])
    yield from wait(sw, 2.5)
    say("the guest left while holding it:", held, "piece", q, "->", a.piece(), fst(sw))
    ok = yield from a.take()
    say("the host takes it up again:", ok, "" if ok and held else "<<< NOT PROVED")


TB["duo_f_tug"] = (duo_f_tug, 2)


def solo_f_perf(sw, cast):
    """frame time at the front and in the corridor, with the zone in sight and hidden, turn about"""
    p = yield from fsetup(sw, cast)
    c = cast["host"]
    cmd(sw, "cat.Front.Clear Cats")
    cmd(sw, "cat.Front.Clear Below")
    was = _SL.get_console_variable_float_value("t.MaxFPS")
    cmd(sw, "t.MaxFPS 1000")
    cmd(sw, "r.VSync 0")
    mine = [a for a in _GS.get_all_actors_with_tag(sw, "Zone_TheFront")]
    for n, x, y, yaw in (("the front", 4500, 4800, 90), ("the corridor", 1500, 3262, 0)):
        put(c, x, y, UP, yaw)
        yield from p.rest(4.0)
        res = {True: [], False: []}
        for k in range(6):
            hid = bool(k % 2)
            for a in mine:
                a.set_actor_hidden_in_game(hid)
                a.set_actor_tick_enabled(not hid)
            yield from p.rest(0.6)
            t, rows = time.perf_counter(), []
            while time.perf_counter() - t < 1.6:
                q = json.loads(unreal.PerformanceService.frame_timing())
                rows.append([float(q.get(k2, 0)) for k2 in ("frame_ms", "game_thread_ms", "gpu_ms")])
                yield
            if not k:
                say("timing fields", list(q))
            res[hid].append([round(sorted(col)[len(col) // 2], 2) for col in zip(*rows)])
        for a in mine:
            a.set_actor_hidden_in_game(False)
            a.set_actor_tick_enabled(True)
        say(n, "median ms (frame, game, gpu) with the zone", res[False], "hidden", res[True])
    cmd(sw, "t.MaxFPS %g" % was)


TB["solo_f_perf"] = (solo_f_perf, 1)


def solo_f_belowfirst(sw, cast):
    """the two real puzzles the other way round (the cat is put at the boiler door, then in the hall); then the front's reset with both solved"""
    c = cast["host"]
    p = yield from fsetup(sw, cast)
    b = Cat(sw, c)
    yield from b.begin("south")
    yield from b.chock()
    yield from b.rest(2.0)
    yield from b.to_deck()
    yield from b.brake()
    yield from b.settle()
    yield from b.walk(160, 35, tol=14)
    got = yield from b.pump("deck, full")
    put(c, 4500, 4950, UP, 90)
    yield from p.rest(3.0)
    say("Below first", "solved" if got else "<<< NOT", fst(sw))
    hatch = [x for x in all_of(sw, "CatSashGate") if x.get_editor_property("plate")][0]
    for _ in range(3):
        put(c, 1276, 2815, UP, -90)
        yield from p.rest(0.5)
        yield from hold(c, 0.7, grab=True)
        yield from hold(c, 1.9, grab=True, move=(0, 1), yaw=90)
        yield from p.rest(2.5)
        if hatch.get_editor_property("latch_time") >= 0:
            break
    yield from p.rest(3.0)
    s = fst(sw)
    say("then Cat Holding: hatch caught", hatch.get_editor_property("latch_time") >= 0, s, "" if s["lift"] == (0, 0, 20, 0) else "<<< SHOWN UNSEEN")
    put(c, 4500, 4950, UP, 90)
    yield from p.rest(3.0)
    s = fst(sw)
    say("back at the front", s, "ok" if s["lift"] == (20, 0, 20, 0) else "<<< NOT AS MEANT")
    cmd(sw, "cat.Front.Reset")
    yield from p.rest(4.0)
    s = fst(sw)
    say("the front reset by itself, both puzzles still solved", s, "ok" if s["lift"] == (20, 0, 20, 0) and not s["home"] else "<<< NOT AS MEANT")


TB["solo_f_belowfirst"] = (solo_f_belowfirst, 1)
