"""Pound kit, batch 8: the evacuation system - the rotating beacon, the standby lamp, the kennels' strikes.  (2026-12-21)

What the staff have it for: when the mains fail or the alarm is raised, the emergency supply lights a rotating beacon
in every room, and one circuit lets go the electric strike on every fixed kennel, so that nobody has to go round 31
doors by hand. The circuit runs in the control system's blue conduit.

UNITS. Native Unreal cm, finished through arch._fin(). Blender (x, y, z) becomes Unreal mesh (x, -y, z).

  beacon_wall     fixed. Origin: the centre of the dome = the lamp. FRONT is +X (the light looks out along +X); the wall
                  is at x = -WALL_X. A back box on the wall, an arm, a round base with the motor under it, a
                  cage of six bars and two rings round the dome.
  beacon_ceiling  the same head hung upside down from a stem; the ceiling is at z = +CEIL_Z.
  beacon_dome     the red glass alone. Same origin. Translucent in Unreal, no shadow.
  beacon_reflector  turns about Z. The mirror looks along +X. Lamp bulb, mirror, drive collar.
  standby_wall    a maintained bulkhead lamp: cast body, opal glass behind a guard. Origin: on the wall face (y = 0),
                  centre of the plate, front -Y.
  strike          one per kennel. Origin: the DOOR'S HINGE AXIS at the leaf's foot (the actor's own origin), front -Y.
                  The electric strike above the latch keeper on the left jamb, its lamp, and one module's height of
                  conduit (97.5), so stacked kennels make one unbroken run.
  evac_run1 / 2   one per bank of one / two columns. Origin: the bank's own (centre, back, floor of the CAP). The
                  conduits come up in front of the cap to a relay box, and one pipe goes back to the wall.
"""
import math

import bmesh

from . import prims as P
from .arch import _fin
from .mechanism import _hex_y, _dome_y, _bezel_y

WALL_X, CEIL_Z = 24.0, 26.0
DOME_R, DOME_Z0, DOME_Z1 = 7.6, -8.0, 9.5         # the glass: a straight skirt and a round crown
MOD_W, MOD_H, MOD_D = 112.5, 97.5, 105.0          # one kennel, native
HINGE = (50.025, -106.8, 8.025)                    # from the module's origin (centre, back, base): kit_manifest sockets
KEEPER_Z = 0.75 * (10.7 + 8.5 + 0.42 * 91.6)       # the latch keeper's height above the module's base, about 43
CAP_FRONT = -(MOD_D + 3.0)

MATS = {
    "beacon_wall": ("steel", "charcoal", "dark"),
    "beacon_ceiling": ("steel", "charcoal", "dark"),
    "beacon_dome": ("beacon_glass",),
    "beacon_reflector": ("bowl", "charcoal", "lens_red"),
    "standby_wall": ("steel", "charcoal", "lens_standby"),
    "strike": ("dark", "steel", "conduit", "lens_red"),
    "evac_run1": ("dark", "steel", "conduit"),
    "evac_run2": ("dark", "steel", "conduit"),
}
COLLISION, HULLS = {}, {}


def _bm():
    bm = bmesh.new()
    P.bw_layer(bm)
    return bm


def _head(bm, s):
    """The beacon's head: base under the dome, cage round it. s = 1 standing, -1 hanging."""
    ST, CH, DK = 0, 1, 2
    prof = [(0.0, DOME_Z0 - 9.0), (6.4, DOME_Z0 - 9.0), (7.2, DOME_Z0 - 8.2), (7.2, DOME_Z0 - 3.4), (9.6, DOME_Z0 - 2.6),
            (9.6, DOME_Z0 - 0.4), (8.9, DOME_Z0 + 0.2), (7.9, DOME_Z0 + 0.2), (7.9, DOME_Z0 - 0.4), (0.0, DOME_Z0 - 0.4)]
    if s < 0:
        prof = [(r, -z) for r, z in prof][::-1]
    P.lathe(bm, prof, steps=20, mat=CH)
    R, z0, z1 = 9.9, DOME_Z0 - 1.2, DOME_Z1 + 2.6
    for k in range(6):                                     # the cage: bars that bend in over the crown
        a = math.radians(30.0 + 60.0 * k)
        c, n = math.cos(a), math.sin(a)
        path = [(R, z0), (R, 4.0), (R - 0.9, 7.6), (R - 3.4, 10.6), (2.6, z1)]
        P.sweep(bm, [(r * c, r * n, z * s) for r, z in path], 0.55, sides=6, mat=ST)
    for z, r in ((-1.2, R), (5.2, R - 0.25)):              # two hoops
        ring = [(r * math.cos(t), r * math.sin(t), z * s) for t in [2.0 * math.pi * i / 20 for i in range(21)]]
        P.sweep(bm, ring, 0.5, sides=6, mat=ST, caps=False)
    P.cylinder(bm, (0, 0, (z1 - 0.6) * s), (0, 0, (z1 + 0.7) * s), 3.3, sides=12, mat=ST)       # the crown plate
    P.cylinder(bm, (0, 0, (z1 + 0.6) * s), (0, 0, (z1 + 1.4) * s), 0.9, sides=6, mat=ST)


def build_beacon_wall(coll, mats, name="SM_Pound_Beacon_Wall"):
    bm = _bm()
    ST, CH, DK = 0, 1, 2
    _head(bm, 1.0)
    zb = DOME_Z0 - 5.0
    P.box(bm, -WALL_X, -WALL_X + 1.4, -9.0, 9.0, zb - 13.0, zb + 11.0, mat=DK, w=0.4)          # wall plate
    P.box(bm, -WALL_X + 1.0, -WALL_X + 8.5, -6.5, 6.5, zb - 9.5, zb + 7.5, mat=CH, w=1.0)      # junction box
    for y in (-7.6, 7.6):
        for z in (zb - 11.4, zb + 9.4):
            P.cylinder(bm, (-WALL_X + 1.2, y, z), (-WALL_X + 2.2, y, z), 0.8, sides=6, mat=ST)
    P.box(bm, -WALL_X + 8.0, -5.5, -2.2, 2.2, zb - 2.0, zb + 2.0, mat=CH, w=0.6)               # arm
    P.sweep(bm, [(-WALL_X + 6.0, 0, zb - 8.0), (-10.0, 0, zb - 5.6), (-3.0, 0, zb - 3.4)], 0.9, sides=8, mat=ST)   # brace
    P.cylinder(bm, (-WALL_X + 4.5, 0, zb + 7.0), (-WALL_X + 4.5, 0, zb + 11.5), 1.9, sides=12, mat=ST)     # gland, conduit up
    P.cylinder(bm, (-WALL_X + 4.5, 0, zb + 11.0), (-WALL_X + 4.5, 0, zb + 40.0), 1.3, sides=10, mat=DK)
    return _fin(bm, name, mats, coll, bevel=0.7, segs=2)


def build_beacon_ceiling(coll, mats, name="SM_Pound_Beacon_Ceiling"):
    bm = _bm()
    ST, CH, DK = 0, 1, 2
    _head(bm, -1.0)
    P.cylinder(bm, (0, 0, -DOME_Z0 + 8.5), (0, 0, CEIL_Z - 2.0), 2.4, sides=12, mat=ST)
    P.cylinder(bm, (0, 0, CEIL_Z - 2.4), (0, 0, CEIL_Z), 9.0, sides=20, mat=DK, w_ends=0.5)
    return _fin(bm, name, mats, coll, bevel=0.7, segs=2)


def build_beacon_dome(coll, mats, name="SM_Pound_Beacon_Dome"):
    """The glass: symmetrical enough to stand or hang (the actor turns it over)."""
    bm = _bm()
    prof = [(DOME_R, DOME_Z0), (DOME_R, 3.0)]
    for k in range(1, 7):
        t = math.pi / 2.0 * k / 6.0
        prof.append((DOME_R * math.cos(t) if k < 6 else 0.0, 3.0 + (DOME_Z1 - 3.0) * math.sin(t)))
    P.lathe(bm, prof, steps=24, mat=0)
    return _fin(bm, name, mats, coll)


def build_beacon_reflector(coll, mats, name="SM_Pound_Beacon_Reflector"):
    bm = _bm()
    MI, CH, LA = 0, 1, 2
    n, half = 8, math.radians(74.0)
    front, back = [], []                                    # a trough mirror behind the bulb, open toward +X
    for i in range(n + 1):
        a = math.pi - half + 2.0 * half * i / n
        front.append((4.7 * math.cos(a) + 0.8, 4.7 * math.sin(a)))
        back.append((5.3 * math.cos(a) + 0.8, 5.3 * math.sin(a)))
    pts = front + back[::-1]
    la = [bm.verts.new((x * P.U, y * P.U, -5.2 * P.U)) for x, y in pts]
    lb = [bm.verts.new((x * P.U, y * P.U, 5.6 * P.U)) for x, y in pts]
    P.bridge(bm, la, lb, MI)
    m = len(pts)
    for lp, flip in ((la, True), (lb, False)):
        for i in range(n):
            q = [lp[i], lp[i + 1], lp[m - 2 - i], lp[m - 1 - i]]
            bm.faces.new(q[::-1] if flip else q).material_index = CH
    P.cylinder(bm, (0, 0, -8.2), (0, 0, -5.0), 4.6, sides=16, mat=CH, w_ends=0.4)
    P.cylinder(bm, (0, 0, -5.2), (0, 0, -3.4), 1.7, sides=10, mat=CH)
    P.cylinder(bm, (0, 0, -3.6), (0, 0, 3.0), 1.5, sides=10, mat=LA, w_ends=0.6)            # the bulb
    return _fin(bm, name, mats, coll, bevel=0.3, segs=1)


def build_standby_wall(coll, mats, name="SM_Pound_Standby_Wall"):
    bm = _bm()
    ST, CH, LE = 0, 1, 2
    P.box(bm, -15.0, 15.0, -5.0, 0.0, -8.0, 8.0, mat=CH, w=1.0)
    P.box(bm, -12.5, 12.5, -9.0, -4.0, -5.6, 5.6, mat=LE, w=1.6)                            # opal glass
    for x in (-8.0, 0.0, 8.0):                                                              # guard
        P.sweep(bm, [(x, -4.6, -7.2), (x, -9.4, -6.4), (x, -10.2, 0.0), (x, -9.4, 6.4), (x, -4.6, 7.2)], 0.45, sides=6, mat=ST)
    P.sweep(bm, [(-14.0, -4.6, 0.0), (-13.2, -10.0, 0.0), (13.2, -10.0, 0.0), (14.0, -4.6, 0.0)], 0.45, sides=6, mat=ST)
    P.box(bm, -16.0, 16.0, -7.5, 0.0, 8.0, 9.6, mat=CH, w=0.5)                              # a little hood
    P.cylinder(bm, (11.0, -3.0, 9.0), (11.0, -3.0, 13.0), 1.7, sides=10, mat=ST)
    return _fin(bm, name, mats, coll, bevel=0.8, segs=2)


def build_strike(coll, mats, name="SM_Pound_Kennel_Strike"):
    bm = _bm()
    DK, ST, CO, LE = 0, 1, 2, 3
    ox, oy, oz = HINGE                                       # module space -> hinge space
    face = -MOD_D - oy                                       # the kennel's front face, y in hinge space
    xc = -52.4 - ox                                          # the middle of the free strip of the left jamb
    zk = KEEPER_Z - oz
    z0, z1 = zk + 5.6, zk + 20.6                              # the strike sits on the latch keeper
    P.box(bm, xc - 3.1, xc + 3.1, face - 4.6, face + 0.3, z0, z1, mat=DK, w=0.5)
    P.box(bm, xc - 1.5, xc + 2.4, face - 2.8, face - 0.2, zk + 1.0, z0 + 0.4, mat=ST, w=0.2)   # the pawl, down behind the latch's lever
    lz = z1 - 5.2
    _dome_y(bm, xc, lz, face - 4.6, 2.2, 1.3, 14, LE)
    _bezel_y(bm, xc, lz, face - 4.6, face - 5.4, 2.8, 2.15, 14, ST)
    for z in (z0 + 1.3, z1 - 1.3):
        _hex_y(bm, xc, z, face - 4.5, face - 5.0, 0.55, ST)
    px, py = -54.6 - ox, face - 1.5                           # the conduit, hard against the jamb's outer edge
    P.cylinder(bm, (px, py, -oz), (px, py, z0 + 0.5), 1.15, sides=10, mat=CO)
    P.cylinder(bm, (px, py, z1 - 0.5), (px, py, MOD_H - oz), 1.15, sides=10, mat=CO)
    for z in (8.0, MOD_H - 8.0):                              # saddle clips
        P.box(bm, px - 1.6, px + 2.6, py - 1.35, face + 0.2, z - oz - 1.0, z - oz + 1.0, mat=ST, w=0.15)
    return _fin(bm, name, mats, coll, bevel=0.6, segs=2)


def build_evac_run(coll, mats, cols, name):
    bm = _bm()
    DK, ST, CO = 0, 1, 2
    y = CAP_FRONT - 1.5
    xs = [(c - (cols - 1) / 2.0) * MOD_W - 54.6 for c in range(cols)]
    zp = 3.75
    P.box(bm, xs[0] - 2.4, xs[0] + 12.0, CAP_FRONT - 4.8, CAP_FRONT + 0.4, 0.2, 13.0, mat=DK, w=0.6)       # relay box on the cap's edge
    P.box(bm, xs[0] - 0.6, xs[0] + 10.2, CAP_FRONT - 5.4, CAP_FRONT - 4.6, 2.0, 11.2, mat=ST, w=0.3)       # its cover
    for x, z in ((xs[0] + 0.5, 3.1), (xs[0] + 9.1, 3.1), (xs[0] + 0.5, 10.1), (xs[0] + 9.1, 10.1)):
        _hex_y(bm, x, z, CAP_FRONT - 5.3, CAP_FRONT - 5.9, 0.5, DK)
    P.cylinder(bm, (xs[0], y, -1.0), (xs[0], y, 1.0), 1.15, sides=10, mat=CO)
    if cols == 2:
        P.sweep(bm, [(xs[1], y, -1.0), (xs[1], y, zp - 1.6), (xs[1] - 0.6, y, zp - 0.5), (xs[1] - 1.8, y, zp), (xs[0] + 11.5, y, zp)], 1.15, sides=10, mat=CO)
    ex = xs[0] - 3.6 + 1.0                                    # back to the wall along the top of the cap
    P.sweep(bm, [(xs[0] + 4.8, CAP_FRONT, 9.4), (xs[0] + 4.8, CAP_FRONT + 6.0, 9.4), (xs[0] + 4.8, 26.0, 9.4)], 1.15, sides=10, mat=CO)
    for k in range(3):
        yy = CAP_FRONT + 14.0 + 38.0 * k
        P.box(bm, xs[0] + 2.7, xs[0] + 6.9, yy - 1.2, yy + 1.2, 7.3, 10.8, mat=ST, w=0.15)
    return _fin(bm, name, mats, coll, bevel=0.6, segs=2)


def build_all(coll, M):
    def mm(k):
        return [M[n] for n in MATS[k]]
    return {
        "beacon_wall": build_beacon_wall(coll, mm("beacon_wall")),
        "beacon_ceiling": build_beacon_ceiling(coll, mm("beacon_ceiling")),
        "beacon_dome": build_beacon_dome(coll, mm("beacon_dome")),
        "beacon_reflector": build_beacon_reflector(coll, mm("beacon_reflector")),
        "standby_wall": build_standby_wall(coll, mm("standby_wall")),
        "strike": build_strike(coll, mm("strike")),
        "evac_run1": build_evac_run(coll, mm("evac_run1"), 1, "SM_Pound_Evac_Run_1"),
        "evac_run2": build_evac_run(coll, mm("evac_run2"), 2, "SM_Pound_Evac_Run_2"),
    }
