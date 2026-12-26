# hybrid_play.py: bay 7 played from its entrance with input actions only (look, move, jump, swat).  (2026-12-23)
#   exec(open(".../hybrid_play.py").read(), globals()); tb("solo_play_dry")
# After cat.Toy.Go Hybrid nothing here sets a position, a facing, a camera or a prop. Places are relative to the boiler.
exec(open(r"C:\Projects\CatVentures\Tools\Pound\unreal\hybrid_check.py").read(), globals())
IA_LOOK = unreal.load_object(None, "/Game/Input/IA_Look.IA_Look")
TURN = 220.0      # the most the mouse turns the view, degrees a second


class Player:
    def __init__(self, sw, c, snap=None):
        self.w, self.c, self.snap, self.gain, self.fails = sw, c, snap, None, 0
        self.sub = c.setdefault("sub", sub_of(c["world"]))

    def at(self):
        x, y, z = feet(self.c["own"])
        return x - HX, y - HY, z

    def view(self):
        return self.c["pc"].get_control_rotation().yaw

    def press(self, a, x=1.0, y=0.0):
        self.sub.inject_input_vector_for_action(a, _V(x, y, 0.0), [], [])

    def frame(self):
        if self.snap:
            self.snap()
        yield

    def rest(self, s):
        t = now(self.w)
        while now(self.w) - t < s:
            yield from self.frame()

    def learn(self):
        """how far one unit of mouse turns the view"""
        a = self.view()
        for _ in range(6):
            self.press(IA_LOOK, 1.0)
            yield from self.frame()
        yield from self.rest(0.1)
        self.gain = ((self.view() - a + 180) % 360 - 180) / 6.0
        say("one unit of look turns the view %.3f degrees" % self.gain)

    def off(self, x, y):
        p = self.at()
        return (math.degrees(math.atan2(y - p[1], x - p[0])) - self.view() + 180) % 360 - 180

    def turn(self, x, y):
        e = self.off(x, y)
        dt = max(_GS.get_world_delta_seconds(self.w), 0.004)
        if abs(e) > 0.5:
            self.press(IA_LOOK, max(-TURN * dt, min(TURN * dt, e * 0.2)) / self.gain)
        return e

    def dist(self, x, y):
        p = self.at()
        return math.hypot(x - p[0], y - p[1])

    def face(self, x, y):
        t = now(self.w)
        while now(self.w) - t < 3 and abs(self.turn(x, y)) > 2:
            yield from self.frame()

    def walk(self, x, y, tol=18, secs=9):
        yield from self.face(x, y)
        t = now(self.w)
        while now(self.w) - t < secs and self.dist(x, y) > tol:
            if self.dist(x, y) > 40:
                self.turn(x, y)
            self.press(_IA["Move"], 0.0, 1.0)
            yield from self.frame()
        yield from self.rest(0.35)
        p = self.at()
        good = self.dist(x, y) < tol + 30
        say("   walk to", (x, y), "->", tuple(round(v) for v in p), "" if good else "<<< NOT REACHED")

    def leap(self, x, y, near, want, jump=0.4, stop=35, name=""):
        """run at a place, jump when `near` cm from it, stop pressing over it; `want` = the height to stand at"""
        yield from self.face(x, y)
        t, tj, air = now(self.w), None, False
        cm = self.c["own"].get_editor_property("character_movement")
        while now(self.w) - t < 4:
            if tj is None and self.dist(x, y) <= near:
                tj = now(self.w)
            if self.dist(x, y) > stop:
                self.press(_IA["Move"], 0.0, 1.0)
            if tj is not None and now(self.w) - tj < jump:
                self.press(_IA["Jump"])
            fall = cm.is_falling()
            air |= fall
            if tj is not None and air and not fall and now(self.w) - tj > 0.25 and abs(self.c["own"].get_velocity().z) < 1:
                break
            yield from self.frame()
        yield from self.rest(0.6)     # a clamber over the edge takes a moment
        p = self.at()
        good = abs(p[2] - want) < 12
        self.fails += not good
        say("   jump", name, "->", tuple(round(v) for v in p), "ok" if good else "<<< MISSED, wanted height %d" % want)
        return good

    # the places of the bay
    def enter(self):
        cmd(self.w, "cat.Toy.Reset Hybrid")
        cmd(self.w, "cat.Toy.Go Hybrid")
        yield from self.rest(1.6)
        say("at the entrance", tuple(round(v) for v in self.at()), "view", round(self.view()), status(self.w))
        yield from self.learn()

    def to_low(self):
        for _ in range(3):
            yield from self.walk(-230, -330)
            if (yield from self.leap(-230, -90, 190, 160, name="floor to low ledge")):
                return True

    def to_high(self, nears=(190, 150, 240)):
        """from the low ledge: back up a little, then up and across"""
        for near in nears:
            yield from self.walk(-230, -130, tol=14)
            if (yield from self.leap(-230, 120, near, 340, name="low ledge to high ledge")):
                return True
            if self.at()[2] < 100:
                yield from self.to_low()

    def to_pump(self, y, name):
        yield from self.leap(0, y, 160, 4, name=name)
        yield from self.rest(1.7)
        s = status(self.w)
        say("=>", name, "CAUGHT" if s["caught"] else "not caught", s, "drum", drum_at(self.w))
        return s["caught"]

    def load(self):
        """on to the shelf over its low end wall, round behind the drum, and swat until it is in the water"""
        for k in range(6):
            x, y, z = drum_at(self.w)
            if y < 90 and z < 62:
                break
            if self.at()[2] < 55:
                if self.at()[1] < -120:
                    yield from self.walk(70, -220)
                yield from self.walk(110, 285)
                if not (yield from self.leap(345, 285, 160, 64, name="floor to shelf")):
                    continue
            yield from self.walk(max(330, min(520, x)), min(y + 75, 296), tol=12, secs=3)
            t = now(self.w)
            yield from self.face(x, y)
            while now(self.w) - t < 2.5 and self.dist(x, y) > 54:
                self.turn(x, y)
                self.press(_IA["Move"], 0.0, 1.0)
                yield from self.frame()
            yield from self.rest(0.25)
            a = drum_at(self.w)
            for _ in range(6):
                self.press(IA_SWAT)
                yield from self.frame()
            yield from self.rest(1.5)
            say("   swat", k + 1, "cat", tuple(round(v) for v in self.at()), "drum", a, "->", drum_at(self.w))
        x, y, z = drum_at(self.w)
        ok = y < 90 and z < 62
        self.fails += not ok
        say("   drum in the water" if ok else "   <<< DRUM NOT IN", (x, y, z))

    def down(self):
        """off the shelf the way it came"""
        yield from self.walk(350, 285, tol=14, secs=3)
        yield from self.leap(170, 285, 165, 0, jump=0.25, name="shelf to floor")


def on_and_off(p):
    """walk on to the pad, stand, walk off"""
    yield from p.walk(-10, -290)
    say("   beside the pad", status(p.w))
    yield from p.walk(-10, -60, tol=14)
    say("   standing on it", status(p.w))
    yield from p.rest(0.8)
    yield from p.walk(-230, -330)
    yield from p.rest(0.4)
    say("   off it again", status(p.w))


def play_dry(sw, cast, snap=None):
    """walk on and off; then the high jump with nothing in the tank, twice"""
    p = Player(sw, cast["host"], snap)
    t = now(sw)
    yield from p.enter()
    yield from on_and_off(p)
    got = False
    for k in range(2):
        yield from p.to_low()
        yield from p.to_high()
        got |= yield from p.to_pump(130, "high ledge to pump, dry")
    say("DRY", "CAUGHT <<< BYPASS" if got else "NEVER CAUGHT, as meant", "in %.0f s, missed steps %d" % (now(sw) - t, p.fails))


def play_wet(sw, cast, snap=None):
    """drum in, both ledges, jump"""
    p = Player(sw, cast["host"], snap)
    t = now(sw)
    yield from p.enter()
    yield from p.load()
    say("   the socket now", status(sw))
    yield from p.down()
    yield from p.to_low()
    yield from p.to_high()
    ok = yield from p.to_pump(130, "high ledge to pump, drum in")
    say("PREPARED ROUTE", "SOLVED" if ok else "FAILED", "in %.0f s, missed steps %d" % (now(sw) - t, p.fails))


def play_all(sw, cast, snap=None):
    """a first visit: walk on, jump high and miss, put the drum in, the same jump again"""
    p = Player(sw, cast["host"], snap)
    t = now(sw)
    yield from p.enter()
    yield from on_and_off(p)
    yield from p.to_low()
    yield from p.to_high()
    dry = yield from p.to_pump(130, "high ledge to pump, dry")
    yield from p.load()
    yield from p.down()
    yield from p.to_low()
    low = yield from p.to_pump(-88, "low ledge to pump, drum in")
    yield from p.to_low()
    yield from p.to_high()
    ok = yield from p.to_pump(130, "high ledge to pump, drum in")
    say("FIRST VISIT", "as meant" if ok and not dry and not low else "<<< NOT AS MEANT", "in %.0f s, missed steps %d" % (now(sw) - t, p.fails))


def play_ledge(sw, cast):
    """low to high from the take-off points the first run left open (130 missed, 190 and 220 were good): how fussy is it?"""
    p = Player(sw, cast["host"])
    yield from p.enter()
    n = 0
    for near in (245, 160, 145):
        if p.at()[2] < 100 or p.at()[2] > 200:
            if p.at()[2] > 200:
                yield from p.to_pump(130, "high ledge to pump")
                cmd(sw, "cat.Toy.Reset Hybrid")
            yield from p.to_low()
        say("take-off %d cm before the middle of the ledge" % near)
        yield from p.walk(-230, -130, tol=14)
        n += bool((yield from p.leap(-230, 120, near, 340, name="low to high")))
    say("LOW TO HIGH", n, "of 3")


def filmed(f, name):
    def g(sw, cast):
        yield from f(sw, cast, film("s3_" + name, sw, 0.5))
    return g


TB.update({"solo_play_ledge": (play_ledge, 1), "solo_play_dry": (play_dry, 1), "solo_play_wet": (play_wet, 1), "solo_play_all": (play_all, 1),
           "solo_playfilm_dry": (filmed(play_dry, "play_dry"), 1), "solo_playfilm_wet": (filmed(play_wet, "play_wet"), 1),
           "solo_playfilm_all": (filmed(play_all, "play_all"), 1)})
