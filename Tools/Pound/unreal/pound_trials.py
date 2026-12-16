# The scripted trial sets for Pound_KitReview.  (2026-12-15)   Used with pound_scripted.py:
#
#   import unreal
#   exec(open(r"C:\Projects\CatVentures\Tools\Pound\unreal\pound_scripted.py").read())
#   exec(open(r"C:\Projects\CatVentures\Tools\Pound\unreal\pound_trials.py").read())
#   run(doors(), name="doors")                  # closed kennels must stay closed, open ones must still be enterable
#   run(grabs(), name="grabs")                  # the ledge-grab set: the before / after comparison for the grab path
#   run(thin_ledges(), name="thin_120")         # thin ledges at the editor's own frame rate
#   run(thin_ledges(), name="thin_30", fps=30)  # ...and capped
#   run(mp_set(), name="mp", players=2)         # 2 players: the same grabs on the client's cat and on the host's
#
# Every position is read from the rig pieces in the open map, by their label, so the sets follow the
# generator (pound_kitreview.py) if its numbers change.

import math

import unreal

_EAS = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
_FLOOR_Z = 24.2                      # the capsule's centre when the cat stands on the floor


def piece(label):
    """World box of a generated actor: (x0, x1, y0, y1, z0, z1)."""
    for a in _EAS.get_all_level_actors():
        if a.get_actor_label() == label:
            o, e = a.get_actor_bounds(False)
            return (o.x - e.x, o.x + e.x, o.y - e.y, o.y + e.y, o.z - e.z, o.z + e.z)
    raise AssertionError("no actor labelled %s in the open map" % label)


def approach(name, x, y, yaw, back, z=_FLOOR_Z, **kw):
    """A trial that starts `back` away from the point (x, y) and heads at it along `yaw`."""
    d = (math.cos(math.radians(yaw)), math.sin(math.radians(yaw)))
    return trial(name, (x - d[0] * back, y - d[1] * back, z), yaw=yaw, **kw)   # noqa: F821 - trial() comes from pound_scripted.py


# ---------------------------------------------------------------- closed and open kennels
def doors():
    """Banks face -Y, so the cat heads +Y (yaw 90). Angles are off that heading."""
    def front(shell):
        b = piece(shell)
        return (b[0] + b[1]) / 2.0, b[2]
    T = []
    xa, fy = front("KKit_A_c0_t0_Shell")            # 1-tier bank, closed: a grab onto its TOP is allowed, into it is not
    k0, _ = front("K675_C_c0_t0_Shell")             # 3-tier bank, column 0: every kennel closed
    k1, _ = front("K675_C_c1_t1_Shell")             # ...column 1: the middle kennel open
    c1, _ = front("KKit_C_c1_t0_Shell")             # 3-tier bank in the 900 bay, column 1: open doors
    b0, _ = front("KKit_B_c0_t0_Shell")             # 2-tier bank: bottom open
    for ang in (0, 25, -25, 45, -45):
        T.append(approach("closed BOTTOM (1-tier bank) tap pressed %+d" % ang, xa, fy, 90 + ang, 55, pre=0.7, jump=0.04, kind="closed"))
        T.append(approach("closed BOTTOM (1-tier bank) held pressed %+d" % ang, xa, fy, 90 + ang, 55, pre=0.7, jump=0.7, kind="closed"))
    for ang in (0, 25, -25):
        T.append(approach("closed BOTTOM (1-tier bank) tap run-up %+d" % ang, xa, fy, 90 + ang, 170, jump=0.04, jump_after_travel=115, kind="closed"))
        T.append(approach("closed BOTTOM (3-tier bank) tap pressed %+d" % ang, k0, fy, 90 + ang, 55, pre=0.7, jump=0.04, kind="closed"))
        T.append(approach("closed MIDDLE (3-tier bank) held pressed %+d" % ang, k0, fy, 90 + ang, 55, pre=0.7, jump=0.7, kind="closed"))
        T.append(approach("closed MIDDLE (3-tier bank) tap run-up %+d" % ang, k0, fy, 90 + ang, 170, jump=0.04, jump_after_travel=115, kind="closed"))
        T.append(approach("closed MIDDLE/TOP (3-tier bank) held run-up %+d" % ang, k0, fy, 90 + ang, 170, jump=0.7, jump_after_travel=115, kind="closed"))
    for ang in (0, 20, -20):
        T.append(approach("OPEN bottom (3-tier col 1) tap pressed %+d" % ang, c1, fy, 90 + ang, 55, pre=0.7, jump=0.04, kind="open"))
        T.append(approach("OPEN middle (3-tier col 1) tap run-up %+d" % ang, c1, fy, 90 + ang, 170, jump=0.04, jump_after_travel=115, kind="open"))
    T.append(approach("OPEN middle (3-tier col 1) held run-up +0", c1, fy, 90, 170, jump=0.7, jump_after_travel=115, kind="open"))
    T.append(approach("OPEN bottom (2-tier bank) tap pressed +0", b0, fy, 90, 55, pre=0.7, jump=0.04, kind="open"))
    T.append(approach("OPEN middle (675 bay col 1) tap run-up +0", k1, fy, 90, 170, jump=0.04, jump_after_travel=115, kind="open"))
    T.append(approach("OPEN middle (675 bay col 1) held run-up +0", k1, fy, 90, 170, jump=0.7, jump_after_travel=115, kind="open"))
    return T


# ---------------------------------------------------------------- the ledge-grab set (before / after a grab-path change)
def grabs():
    """Starts flat against a face (the case that clips) and starts from a run (the case that does not).
    Every trial records the head and paws, so the visible cat can be measured as well as its collision body."""
    T = []

    def pillar(h):
        b = piece("Reach_%d" % h)
        return (b[0] + b[1]) / 2.0, b[3]            # centre x, the face (it looks toward +Y; the cat heads -Y)
    for h, hold, tag in ((170, 0.04, "tap"), (280, 0.7, "held"), (300, 0.7, "held")):
        x, fy = pillar(h)
        T.append(approach("pillar %d, pressed, %s jump" % (h, tag), x, fy, -90, 55, pre=0.7, jump=hold, bones=True, kind="pressed", lip=h, face=fy))
    x, fy = pillar(300)
    T.append(approach("pillar 300, pressed at 30 degrees, held jump", x, fy, -60, 55, pre=0.8, jump=0.7, bones=True, kind="pressed", lip=300, face=fy))
    T.append(approach("pillar 300, sprint run-up, held jump", x, fy, -90, 330, sprint=True, jump=0.7, jump_after_travel=150, record=2.6, bones=True, kind="run", lip=300, face=fy))
    b = piece("Edge_150_solid")
    x, fy = (b[0] + b[1]) / 2.0, b[3]
    T.append(approach("block 150, pressed, tap jump", x, fy, -90, 55, pre=0.7, jump=0.04, bones=True, kind="pressed", lip=150, face=fy))
    for back, travel in ((170, 105), (170, 115), (170, 125)):
        T.append(approach("block 150, run-up (jump after %d), tap jump" % travel, x, fy, -90, back, jump=0.04, jump_after_travel=travel, bones=True, kind="run", lip=150, face=fy))
    b = piece("Edge_150_20")
    x, fy = (b[0] + b[1]) / 2.0, b[3]
    T.append(approach("thin ledge 20, run-up, tap jump", x, fy, -90, 170, jump=0.04, jump_after_travel=115, bones=True, kind="run", lip=150, face=fy))
    b = piece("KKit_A_c0_t0_Shell")
    T.append(approach("1-tier bank top 127, pressed, tap jump", (b[0] + b[1]) / 2.0, b[2], 90, 55, pre=0.7, jump=0.04, bones=True, kind="pressed", lip=127.5, face=b[2]))
    return T


# ---------------------------------------------------------------- wall cling against the ledge grab
def cling_sweep():
    """Run-up jumps at faces whose lip the cat CAN grab, over a sweep of take-off points, so the cat meets
    the face at every phase of its jump. Built to count how often the wall cling takes a jump that should
    have ended in a ledge grab. `out` in a trial's note is the take-off distance from the face.

    The take-off points are spaced by an awkward number on purpose. A trotting cat moves exactly 2 cm a
    frame at 120 frames a second (4 at 60, 8 at 30), so take-offs a whole number of centimetres apart all
    meet the wall at the SAME point of that step - the first version of this sweep did exactly that and
    measured one phase eleven times."""
    T = []

    def sweep(tag, x, face, yaw, lip, first, step, hold, sprint=False, run=110.0, n=13):
        for k in range(n):
            d = first + step * k
            T.append(approach("%s, take-off %.1f out" % (tag, d), x, face, yaw, run + d, jump=hold, sprint=sprint, jump_after_travel=run,
                              record=2.0, after=1.2, kind="sweep", set=tag, out=d, lip=lip, face=face))
    b = piece("Edge_150_solid")
    x, f = (b[0] + b[1]) / 2.0, b[3]
    sweep("block 150, trot, tap", x, f, -90, 150, 50.0, 6.37, 0.04)
    sweep("block 150, trot, tap, 25 degrees off", x, f, -65, 150, 50.0, 6.37, 0.04)
    b = piece("Reach_170")
    sweep("pillar 170, trot, tap", (b[0] + b[1]) / 2.0, b[3], -90, 170, 50.0, 6.37, 0.04)
    b = piece("Reach_300")
    x, f = (b[0] + b[1]) / 2.0, b[3]
    sweep("pillar 300, trot, held", x, f, -90, 300, 60.0, 9.37, 0.7)
    sweep("pillar 300, sprint, held", x, f, -90, 300, 80.0, 15.41, 0.7, sprint=True, run=200.0)
    b = piece("KKit_A_c0_t0_Shell")
    sweep("1-tier bank top 127, trot, tap", (b[0] + b[1]) / 2.0, b[2], 90, 127.5, 50.0, 6.37, 0.04)
    return T


def cling_steer():
    """The same run-up jumps, but the player steers 30 degrees aside once in the air. The ledge grab looks
    down the HELD direction and the cling looks down the body's facing, so here the two disagree about how
    far away the wall is - the case that equal reach alone does not settle."""
    T = []
    st = (math.sin(math.radians(30.0)), math.cos(math.radians(30.0)))
    for tag, label, lip, first, step, hold in (("block 150, trot, tap, steer 30 in the air", "Edge_150_solid", 150, 50.0, 6.37, 0.04),
                                               ("pillar 300, trot, held, steer 30 in the air", "Reach_300", 300, 60.0, 9.37, 0.7)):
        b = piece(label)
        x, f = (b[0] + b[1]) / 2.0, b[3]
        for k in range(13):
            d = first + step * k
            T.append(approach("%s, take-off %.1f out" % (tag, d), x, f, -90, 110.0 + d, jump=hold, jump_after_travel=110.0, steer=st,
                              record=2.0, after=1.2, kind="sweep", set=tag, out=d, lip=lip, face=f))
    return T


def reach_limit():
    """How high a ledge can be and still be grabbed every time: held jumps at the 280 and 300 pillars, from
    flat against the face and from a trot, over a sweep of take-off points. Run it capped at 30 (fps=30):
    near the top of its reach the cat has only the last frames of the rise to catch the lip."""
    T = []
    for h in (280, 300):
        b = piece("Reach_%d" % h)
        x, f = (b[0] + b[1]) / 2.0, b[3]
        tag = "pillar %d, held" % h
        for k in range(5):
            T.append(approach("%s, pressed (%d)" % (tag, k), x, f, -90, 55, pre=0.7 + 0.013 * k, jump=0.7, record=2.2, after=1.2,
                              kind="sweep", set=tag + ", from flat against it", out=14, lip=h, face=f))
        for k in range(10):
            d = 60.0 + 9.37 * k
            T.append(approach("%s, trot, take-off %.1f out" % (tag, d), x, f, -90, 110.0 + d, jump=0.7, jump_after_travel=110.0,
                              record=2.2, after=1.2, kind="sweep", set=tag + ", from a trot", out=d, lip=h, face=f))
    return T


def cling_intended():
    """What the wall cling is FOR, to be kept: catching a tall plain wall (from a press and from a run), a
    kick off the cling, and a chimney crossing between two close walls. Run it before and after any change
    to the cling."""
    T = []
    w = piece("Wall_ReachSide")
    x, f = 2850.0, w[3]                              # a bare stretch of the 900 wall; the cat heads -Y at it
    T.append(approach("plain wall, pressed, tap jump", x, f, -90, 55, pre=0.7, jump=0.04, record=2.4, kind="cling", face=f, axis="y"))
    T.append(approach("plain wall, pressed, held jump", x, f, -90, 55, pre=0.7, jump=0.7, record=2.6, kind="cling", face=f, axis="y"))
    for d in (60, 85, 110, 135):
        T.append(approach("plain wall, trot run-up, held jump, take-off %d out" % d, x, f, -90, 110 + d, jump=0.7, jump_after_travel=110,
                          record=2.6, kind="cling", face=f, axis="y"))
    for d in (120, 180):
        T.append(approach("plain wall, sprint run-up, held jump, take-off %d out" % d, x, f, -90, 200 + d, jump=0.7, sprint=True,
                          jump_after_travel=200, record=2.6, kind="cling", face=f, axis="y"))
    T.append(approach("plain wall, pressed, held jump, then a kick", x, f, -90, 55, pre=0.7, jump=0.7, jump2=(1.0, 0.04), record=2.8,
                      kind="kick", face=f, axis="y"))
    T.append(approach("plain wall, trot run-up, held jump, then a kick", x, f, -90, 195, jump=0.7, jump_after_travel=110, jump2=(0.9, 0.04),
                      record=2.8, kind="kick", face=f, axis="y"))
    for i in (0, 1):                                 # the 135 and 180 corridors: two walls close enough to cross between
        a, b = piece("Cor_wall_%d" % i), piece("Cor_wall_%d" % (i + 1))
        y = (a[2] + a[3]) / 2.0
        gap = b[0] - a[1]
        T.append(trial("chimney %d: held jump at one wall, then a kick" % round(gap), (b[0] - 30.0, y, _FLOOR_Z), yaw=0.0, pre=0.6, jump=0.7,
                       jump2=(1.0, 0.04), record=3.0, after=2.6, kind="chimney", near=b[0], far=a[1], axis="x"))
    return T


# ---------------------------------------------------------------- 2 players (run with players=2)
def mp_set():
    """The multiplayer check for a grab-path change: the same grabs driven on the CLIENT's cat and on the
    host's, plus one closed and one open kennel on the client. Each trial also records the cat as the other
    machine has it (see pound_scripted.py), which is what gets compared."""
    G = {t["name"]: t for t in grabs() + doors()}
    T = []
    for who, names in (
            ("client", ("block 150, pressed, tap jump", "block 150, run-up (jump after 105), tap jump", "pillar 170, pressed, tap jump",
                        "pillar 300, pressed, held jump", "pillar 300, pressed at 30 degrees, held jump", "1-tier bank top 127, pressed, tap jump",
                        "closed BOTTOM (1-tier bank) held pressed +0", "closed MIDDLE (3-tier bank) held pressed +0",
                        "OPEN bottom (3-tier col 1) tap pressed +0", "OPEN middle (3-tier col 1) tap run-up +0")),
            ("host", ("block 150, pressed, tap jump", "block 150, run-up (jump after 105), tap jump", "pillar 300, pressed, held jump"))):
        for n in names:
            t = dict(G[n])
            t["who"], t["name"], t["bones"] = who, who + ": " + n, True
            T.append(t)
    return T


# ---------------------------------------------------------------- the metrics rig: the mechanical half
def metrics():
    """Jump lengths (level and off a 100 drop, trot and sprint, tap and held) and which crawl openings pass.
    Numbers only: how any of it FEELS, and what the camera does, is for a person to judge."""
    T = []
    s = piece("Strip_start")
    y = (s[2] + s[3]) / 2.0
    r = piece("Gap_Runway")
    for sprint, gait in ((False, "trot"), (True, "sprint")):
        for hold, tag in ((0.04, "tap"), (0.7, "held")):
            T.append(trial("long jump, level, %s, %s" % (gait, tag), (s[0] - 420.0, y, _FLOOR_Z), yaw=0.0, sprint=sprint, jump=hold,
                           jump_after_travel=420.0, after=2.0, record=2.2, kind="jump", line=s[0], level=0.0))
            T.append(trial("long jump, drop 100, %s, %s" % (gait, tag), (r[1] - 440.0, (r[2] + r[3]) / 2.0, r[5] + _FLOOR_Z), yaw=0.0, sprint=sprint,
                           jump=hold, jump_after_travel=425.0, after=2.0, record=2.2, kind="jump", line=r[1], level=-r[5]))
    i = 0
    while True:
        try:
            b = piece("Crawl_%d_lintel" % i)
        except AssertionError:
            break
        T.append(trial("crawl %d: %.0f wide x %.0f high" % (i, b[1] - b[0], b[4]), ((b[0] + b[1]) / 2.0, b[2] - 90.0, _FLOOR_Z), yaw=90.0,
                       pre=0.2, jump=0.0, after=2.4, record=2.5, kind="crawl", wide=b[1] - b[0], high=b[4], far=b[3]))
        i += 1
    return T


# ---------------------------------------------------------------- thin ledges (run it at several frame rates)
def thin_ledges(repeats=2):
    """Each ledge of the THIN EDGE panel, both lips, tap and held jumps, from close in and from a walk-up.
    `repeats` shifts the take-off a little each time, so the jump meets the ledge at a different frame."""
    T = []
    for lip, heading in ((150, -90), (190, 90)):
        for nm in ("5", "10", "15", "20", "25", "30", "solid"):
            b = piece("Edge_%d_%s" % (lip, nm))
            x = (b[0] + b[1]) / 2.0
            edge = b[3] if heading == -90 else b[2]     # the ledge's free edge
            for r in range(repeats):
                for hold, tag in ((0.04, "tap"), (0.7, "held")):
                    if lip == 190 and tag == "tap" and nm != "solid":
                        continue                         # a tap jump tops out 28 below a thin ledge at 190: nothing to test
                    T.append(approach("lip %d, ledge %s, %s, close" % (lip, nm, tag), x, edge, heading, 44 + 6 * r, pre=0.15, jump=hold,
                                      record=2.0, after=1.0, kind="close", lip=lip, t=nm, hold=tag))
                    T.append(approach("lip %d, ledge %s, %s, walk-up" % (lip, nm, tag), x, edge, heading, 160, jump=hold, jump_after_travel=88 + 9 * r,
                                      record=2.0, after=1.0, kind="walk", lip=lip, t=nm, hold=tag))
    return T
