"""Pound kit, batch 3: small furniture and props.  (2026-12-15)

Folded towels (one, a stack of four), cardboard boxes (two closed, one open), a plastic tub with its lid, two
steel bowls (one wide, one nested stack of three), two bottles (soap pump, trigger spray), a bucket with a
swung-down bail, a yellow wet-floor sign, two steel wall shelves and a shelf bracket.

UNITS. Props are sized by real objects x 1.5 and do not follow the kit scale setting: every number here is
NATIVE Unreal cm, finished through arch._fin(). Front is -Y in Blender (+Y in Unreal mesh space). Unless a
builder says otherwise the origin is the centre of the footprint at the base (z = 0 is the surface it stands on).

Hollow things (open box, tub, bucket) are real shells with an interior, so a cat can climb in; their collision is
a floor and walls (open box) or a single bounding box (the rest, to be refined when they become physics props).
"""
import math

import bmesh
from mathutils import Matrix, Vector

from . import prims as P
from .arch import N, _extrude_x, _fin

# ---- sizes (native cm)
TOWEL = (42.0, 30.0, 7.0)
BOX_A = (52.0, 40.0, 36.0)
BOX_B = (36.0, 28.0, 24.0)
BOX_OPEN = (66.0, 48.0, 40.0)
BOX_WALL = 1.2
TUB_H = 32.0
SHELF_DEPTH, SHELF_T, SHELF_LIP, SHELF_UP = 42.0, 4.0, 6.0, 5.0

MATS = {
    "towel": ("white",),
    "towel_stack": ("white",),
    "box": ("cardboard",),
    "box_small": ("cardboard",),
    "box_open": ("cardboard",),
    "tub": ("interior",),
    "tub_lid": ("dado",),
    "bowl_wide": ("bowl",),
    "bowl_stack": ("bowl",),
    "bottle_pump": ("white", "trim"),
    "bottle_spray": ("interior", "trim"),
    "bucket": ("interior", "charcoal"),
    "sign": ("yellow",),
    "shelf": ("bowl",),
    "shelf_wide": ("bowl",),
    "shelf_bracket": ("trim", "steel"),
}


def _walls(x, y, h, t=3.0):
    """Four wall boxes of an open-topped container x by y (centred), walls t thick."""
    return [(-x / 2, x / 2, -y / 2, -y / 2 + t, 0.0, h), (-x / 2, x / 2, y / 2 - t, y / 2, 0.0, h),
            (-x / 2, -x / 2 + t, -y / 2 + t, y / 2 - t, 0.0, h), (x / 2 - t, x / 2, -y / 2 + t, y / 2 - t, 0.0, h)]


COLLISION = {
    "towel": [(-21.0, 21.0, -15.0, 15.0, 0.0, 7.0)],
    "towel_stack": [(-22.0, 22.0, -16.0, 16.0, 0.0, 28.0)],
    "box": [(-26.0, 26.0, -20.0, 20.0, 0.0, BOX_A[2])],
    "box_small": [(-18.0, 18.0, -14.0, 14.0, 0.0, BOX_B[2])],
    "box_open": [(-33.0, 33.0, -24.0, 24.0, 0.0, BOX_WALL)] + _walls(66.0, 48.0, 40.0),
    "tub": [(-30.0, 30.0, -20.0, 20.0, 0.0, TUB_H)],
    "tub_lid": [(-31.5, 31.5, -21.5, 21.5, 0.0, 3.5)],
    "bowl_wide": [(-18.0, 18.0, -18.0, 18.0, 0.0, 9.5)],
    "bowl_stack": [(-13.2, 13.2, -13.2, 13.2, 0.0, 16.0)],
    # the bottles (2026-12-21; without a box they had no working collision): the body, and the pump's or trigger's head
    "bottle_pump": [(-4.5, 4.5, -4.5, 4.5, 0.0, 15.0), (-2.7, 2.7, -4.5, 2.7, 15.0, 21.0)],
    "bottle_spray": [(-5.0, 5.0, -3.4, 3.4, 0.0, 15.6), (-2.4, 2.4, -4.6, 2.8, 15.6, 24.0)],
    "bucket": [(-18.0, 18.0, -18.0, 18.0, 0.0, 34.0)],
    "sign": [(-15.0, 15.0, -8.0, 8.0, 0.0, 62.0)],
    "shelf": [(-56.25, 56.25, -SHELF_DEPTH, 0.0, -20.0, 0.0)],
    "shelf_wide": [(-84.375, 84.375, -SHELF_DEPTH, 0.0, -20.0, 0.0)],
}


# --------------------------------------------------------------------------
def _new(bm, before):
    return [v for v in bm.verts if v not in before]


def _xf(bm, verts, rot=None, move=(0.0, 0.0, 0.0)):
    """Rotate (about the origin) then move a set of freshly built verts. Move is in the builders' units."""
    if rot is not None:
        bmesh.ops.rotate(bm, cent=(0.0, 0.0, 0.0), matrix=rot, verts=verts)
    bmesh.ops.translate(bm, vec=Vector(move) * P.U, verts=verts)


# ---------------------------------------------------------------- towels
def _towel_geo(bm, rot=0.0, dx=0.0, dy=0.0, z0=0.0, flip=False, grow=0.0):
    """One folded towel in place: three stacked soft layers meeting a rolled fold on the +Y side
    (or the -Y side when flip). Built at the origin, then turned and moved."""
    before = set(bm.verts)
    w, d, h = TOWEL
    for za, zb, xo, yo in ((0.0, 2.45, 0.0, 0.0), (2.3, 4.8, 0.55, -0.35), (4.65, h, -0.45, 0.3)):
        P.rounded_box(bm, -w / 2 + xo, w / 2 + xo, -d / 2, 11.9 + yo, za, zb, r=0.95, segs=2)
    P.cylinder(bm, (-w / 2 + 0.3, 11.5, h / 2), (w / 2 - 0.3, 11.5, h / 2), h / 2 - 0.1, sides=14, mat=0)
    new = _new(bm, before)
    m = Matrix.Rotation(math.radians(rot + (180.0 if flip else 0.0)), 3, 'Z')
    _xf(bm, new, m, (dx, dy, z0))


def build_towel(coll, mats, name="SM_Pound_Towel_Folded"):
    bm = bmesh.new()
    _towel_geo(bm)
    return _fin(bm, name, mats, coll)


def build_towel_stack(coll, mats, name="SM_Pound_Towel_Stack"):
    bm = bmesh.new()
    h = TOWEL[2]
    for i, (rot, dx, dy, flip) in enumerate(((0.0, 0.0, 0.0, False), (3.0, 1.4, -1.0, True),
                                             (-2.5, -1.2, 1.2, False), (3.8, 1.0, 0.6, True))):
        _towel_geo(bm, rot, dx, dy, h * i, flip)
    return _fin(bm, name, mats, coll)


# ---------------------------------------------------------------- cardboard
def build_box(coll, mats, dims=BOX_A, name="SM_Pound_Box_A"):
    """A closed shipping box, folded construction showing: a bottom flap proud of the body, the short end flaps
    lying under the two long flaps, which meet along the centre with a visible gap."""
    bm = bmesh.new()
    L, W, H = dims
    t = 0.6
    P.box(bm, -L / 2 - 0.2, L / 2 + 0.2, -W / 2 - 0.1, W / 2 + 0.1, 0.0, t, w=1.0)                      # bottom flap, edge proud
    P.box(bm, -L / 2, L / 2, -W / 2, W / 2, t, H - 2 * t)                                                 # body
    for s in (-1.0, 1.0):                                                                                  # short end flaps
        xa, xb = sorted((s * (L / 2 - W / 2), s * (L / 2 + 0.12)))
        P.box(bm, xa, xb, -W / 2 - 0.08, W / 2 + 0.08, H - 2 * t, H - t, w=1.0)
    for s in (-1.0, 1.0):                                                                                  # long flaps, gap between
        ya, yb = sorted((s * 0.45, s * (W / 2 + 0.2)))
        P.box(bm, -L / 2 - 0.2, L / 2 + 0.2, ya, yb, H - t, H, w=1.0)
    return _fin(bm, name, mats, coll, bevel=0.25, segs=1)


def _flap(bm, hinge, yaw, span, depth, thick, ang, w=1.0):
    """A thin slab hinged at `hinge`, closed it lies along +X (local) over the box; `ang` degrees from closed."""
    before = set(bm.verts)
    P.box(bm, 0.0, depth, -span / 2, span / 2, 0.0, thick, w=w)
    new = _new(bm, before)
    _xf(bm, new, Matrix.Rotation(math.radians(yaw), 3, 'Z') @ Matrix.Rotation(-math.radians(ang), 3, 'Y'), hinge)


def build_box_open(coll, mats, name="SM_Pound_Box_Open"):
    """Open box, hollow, floor and walls 1.2, four top flaps folded out at different angles."""
    bm = bmesh.new()
    L, W, H = BOX_OPEN
    t = BOX_WALL
    hx, hy = L / 2, W / 2
    O0 = P.loop_xy(bm, [(-hx, -hy), (hx, -hy), (hx, hy), (-hx, hy)], 0.0)
    O1 = P.loop_xy(bm, [(-hx, -hy), (hx, -hy), (hx, hy), (-hx, hy)], H)
    I1 = P.loop_xy(bm, [(-hx + t, -hy + t), (hx - t, -hy + t), (hx - t, hy - t), (-hx + t, hy - t)], H)
    I0 = P.loop_xy(bm, [(-hx + t, -hy + t), (hx - t, -hy + t), (hx - t, hy - t), (-hx + t, hy - t)], t)
    P.cap(bm, O0)
    P.bridge(bm, O0, O1)
    P.bridge(bm, O1, I1)
    P.bridge(bm, I1, I0)
    P.cap(bm, I0)
    P.w_loop(bm, O1, 1.0)
    P.w_loop(bm, I1, 1.0)
    P.w_loop(bm, O0, 0.7)
    P.w_rungs(bm, O0, O1, 0.7)
    P.w_rungs(bm, I1, I0, 0.5)
    th, g = 0.9, 0.5
    _flap(bm, (-hx, 0.0, H), 0.0, W - 2 * g, hy, th, 95.0)        # left
    _flap(bm, (0.0, -hy, H), 90.0, L - 2 * g, hy, th, 100.0)      # front
    _flap(bm, (hx, 0.0, H), 180.0, W - 2 * g, hy, th, 125.0)      # right
    _flap(bm, (0.0, hy, H), -90.0, L - 2 * g, hy, th, 150.0)      # back
    return _fin(bm, name, mats, coll, bevel=0.35, segs=1)


# ---------------------------------------------------------------- tub and lid
def build_tub(coll, mats, name="SM_Pound_Tub"):
    """Storage tub, 60 x 40 x 32 at the rim, 54 x 34 at the base: tapered walls, a rolled rim band, hollow."""
    bm = bmesh.new()

    def ring(w, d, r, z):
        return P.loop_xy(bm, P.rrect(w, d, r, 3), z)

    seq = [ring(52.4, 32.4, 4.4, 0.0), ring(54.0, 34.0, 5.0, 1.2), ring(59.0, 39.0, 5.9, 28.0),
           ring(60.0, 40.0, 6.2, 28.0), ring(60.0, 40.0, 6.2, 30.6), ring(58.6, 38.6, 5.6, TUB_H),
           ring(56.2, 36.2, 4.6, TUB_H), ring(50.2, 30.2, 3.3, 3.0)]
    for a, b in zip(seq, seq[1:]):
        P.bridge(bm, a, b)
    P.cap(bm, seq[0])
    P.cap(bm, seq[-1])
    for i in (0, 1, 3, 4, 5, 6):
        P.w_loop(bm, seq[i], 1.0 if i in (3, 4, 5, 6) else 0.6)
    return _fin(bm, name, mats, coll, bevel=0.8, segs=2)


def build_tub_lid(coll, mats, name="SM_Pound_Tub_Lid"):
    """Lid, 63 x 43 x 3.5: a shallow skirt that drops over the tub rim, a recessed centre panel, two finger grips.
    Origin = the centre of its underside."""
    bm = bmesh.new()

    def ring(w, d, r, z):
        return P.loop_xy(bm, P.rrect(w, d, r, 2), z)

    O0, O1, O2 = ring(63.0, 43.0, 7.0, 0.0), ring(63.0, 43.0, 7.0, 2.7), ring(61.6, 41.6, 6.4, 3.5)
    R0, R1 = ring(54.0, 34.0, 4.6, 3.5), ring(52.6, 32.6, 4.1, 2.6)
    U0, U1 = ring(60.4, 40.4, 5.6, 0.0), ring(60.4, 40.4, 5.6, 1.7)
    for a, b in ((O0, O1), (O1, O2), (O2, R0), (R0, R1), (O0, U0), (U0, U1)):
        P.bridge(bm, a, b)
    P.cap(bm, R1)
    P.cap(bm, U1)
    for lp in (O0, O1, O2, R0):
        P.w_loop(bm, lp, 0.8)
    for s in (-1.0, 1.0):
        ya, yb = sorted((s * 11.8, s * 14.4))
        P.rounded_box(bm, -8.5, 8.5, ya, yb, 2.2, 3.5, r=0.55, segs=1)
    return _fin(bm, name, mats, coll, bevel=0.6, segs=1)


# ---------------------------------------------------------------- bowls
def build_bowl_wide(coll, mats, name="SM_Pound_Bowl_B"):
    """Wide shallow water bowl, 36 across and 9 high: a flared foot and a rolled rim."""
    bm = bmesh.new()
    prof = [(0, 0), (9.5, 0), (10.6, 0.8), (16.8, 7.8), (17.9, 8.4), (18.0, 8.9), (17.5, 9.5), (16.6, 9.5),
            (16.1, 8.9), (10.2, 2.5), (9.0, 1.7), (0, 1.7)]
    P.lathe(bm, prof, steps=24)
    return _fin(bm, name, mats, coll)


def build_bowl_stack(coll, mats, name="SM_Pound_Bowl_Stack"):
    """Three of the kennel's bowls (its profile x 0.75), nested, 3.3 apart."""
    bm = bmesh.new()
    k = 0.75
    prof = [(r * k, z * k) for r, z in ((0, 0), (12.0, 0), (13.2, 0.8), (16.6, 10.6), (17.6, 11.2), (17.6, 12.0),
                                        (17.0, 12.5), (16.0, 12.5), (15.4, 11.9), (12.6, 2.6), (11.4, 1.9), (0, 1.9))]
    del prof[2]                                                       # budget: drop the foot chamfer
    hid = [(0.0, 0.0), prof[1], prof[2], prof[3], prof[4], prof[5], prof[6], prof[7], (0.0, 8.6)]   # nested bowls: only the outside and rim show
    hid = [hid[0], hid[1], (hid[2][0], hid[2][1]), hid[3], hid[4], (hid[5][0], 9.375), (hid[6][0], 9.375), (11.4, 8.9), hid[8]]
    for i in range(3):
        P.lathe(bm, prof if i == 2 else hid, steps=18, origin=(0.0, 0.0, 3.3 * i))
    return _fin(bm, name, mats, coll)


# ---------------------------------------------------------------- bottles
def build_bottle_pump(coll, mats, name="SM_Pound_Bottle_Pump"):
    bm = bmesh.new()
    prof = [(0, 0), (3.7, 0), (4.4, 0.7), (4.5, 1.6), (4.5, 12.6), (4.2, 13.8), (3.2, 14.8), (2.2, 15.5), (0, 15.5)]
    P.lathe(bm, prof, steps=12, mat=0)
    P.cylinder(bm, (0, 0, 15.2), (0, 0, 17.4), 2.7, sides=12, mat=1, w_ends=1.0)                  # collar
    P.cylinder(bm, (0, 0, 17.4), (0, 0, 19.3), 1.0, sides=8, mat=1)                                # stem
    P.rounded_box(bm, -1.9, 1.9, -2.1, 2.3, 19.2, 21.0, r=0.6, segs=1, mat=1)                      # head
    P.box(bm, -0.85, 0.85, -7.0, -1.0, 19.7, 20.9, mat=1, w=1.0)                                   # spout
    return _fin(bm, name, mats, coll, bevel=0.5, segs=1)


def build_bottle_spray(coll, mats, name="SM_Pound_Bottle_Spray"):
    bm = bmesh.new()
    before = set(bm.verts)
    prof = [(0, 0), (4.3, 0), (4.9, 0.8), (5.0, 2.0), (5.0, 12.5), (4.4, 14.5), (2.6, 15.6), (2.1, 16.4), (0, 16.4)]
    P.lathe(bm, prof, steps=12, mat=0)
    bmesh.ops.scale(bm, vec=(1.0, 0.65, 1.0), verts=_new(bm, before))                              # flat oval
    P.cylinder(bm, (0, 0, 15.8), (0, 0, 19.2), 2.45, sides=12, mat=1, w_ends=0.8)                  # collar
    P.rounded_box(bm, -1.8, 1.8, -4.6, 2.8, 19.0, 24.0, r=0.8, segs=1, mat=1)                      # head
    P.cylinder(bm, (0, -4.4, 21.6), (0, -6.9, 21.6), 1.1, sides=12, mat=1, w_ends=0.4)             # nozzle
    before = set(bm.verts)
    P.rounded_box(bm, -1.1, 1.1, -0.7, 0.5, -7.4, 0.0, r=0.45, segs=1, mat=1)                     # trigger
    _xf(bm, _new(bm, before), Matrix.Rotation(math.radians(-18.0), 3, 'X'), (0.0, -3.0, 19.6))
    return _fin(bm, name, mats, coll, bevel=0.5, segs=1)


# ---------------------------------------------------------------- bucket
def build_bucket(coll, mats, name="SM_Pound_Bucket"):
    """Open bucket: 36 across the top, 27 at the base, 34 high; hollow, rolled rim, two ears and a wire bail
    swung down against the front."""
    bm = bmesh.new()
    prof = [(0, 0), (12.6, 0), (13.5, 0.8), (17.2, 32.4), (18.0, 33.2), (17.8, 34.0), (17.0, 34.0), (16.5, 33.3),
            (12.2, 2.6), (11.0, 1.7), (0, 1.7)]
    P.lathe(bm, prof, steps=20, mat=0)
    cz, br = 30.2, 18.5
    for s in (-1.0, 1.0):                                                                           # ears
        xa, xb = sorted((s * 16.4, s * 19.5))
        P.box(bm, xa, xb, -1.6, 1.6, 28.2, 31.8, mat=1, w=1.0)
        P.cylinder(bm, (s * 18.4, -2.4, cz), (s * 18.4, 2.4, cz), 0.8, sides=8, mat=1)
    phi = math.radians(104.0)
    path = []
    for (x, _y, z) in P.arc((0.0, 0.0, 0.0), br, 0.0, 180.0, 12, "xz"):                              # semicircle, then swung down
        path.append((x, -z * math.sin(phi), cz + z * math.cos(phi)))
    P.sweep(bm, path, 0.5, sides=8, mat=1)
    return _fin(bm, name, mats, coll, bevel=0.6, segs=2)


# ---------------------------------------------------------------- wet floor sign
def build_sign(coll, mats, name="SM_Pound_Sign_WetFloor"):
    """A-frame, 30 wide and 62 tall, feet 30 apart front to back. Two 1.65 thick panels meet in a solid
    top with a grip bar over it; a raised warning triangle with an exclamation mark on each face."""
    bm = bmesh.new()
    H, top, foot = 62.0, 60.2, 15.0
    sl = (foot - 1.5) / top                                    # horizontal run per cm of height
    tt = 1.65
    zi = 54.6
    prof = [(-foot, 0.0), (-foot + tt, 0.0), (-foot + tt + sl * zi, zi), (foot - tt - sl * zi, zi), (foot - tt, 0.0),
            (foot, 0.0), (1.5, top), (-1.5, top)]
    _extrude_x(bm, prof, -15.0, 15.0, [0] * 8, {0: 0.6, 5: 0.6, 6: 0.6, 7: 0.6})
    P.rounded_box(bm, -8.5, 8.5, -2.1, 2.1, 57.4, H, r=1.0, segs=2)                                  # grip bar over the apex
    th = math.atan(sl)
    for s in (-1.0, 1.0):                                       # s = -1 front, +1 back
        zc = 31.0
        cy = s * (foot - sl * zc)
        t = (0.0, -s * math.sin(th), math.cos(th))                 # up the face (toward the apex)
        n = (0.0, s * math.cos(th), math.sin(th))                  # out of the face

        def pt(u, v, d):
            return bm.verts.new((u * P.U, (cy + t[1] * v + n[1] * d) * P.U, (zc + t[2] * v + n[2] * d) * P.U))

        tri = ((-11.0, -9.0), (11.0, -9.0), (0.0, 11.5))
        ins = ((-7.0, -6.2), (7.0, -6.2), (0.0, 6.7))
        O0 = [pt(u, v, -0.2) for u, v in tri]
        O1 = [pt(u, v, 0.95) for u, v in tri]
        I1 = [pt(u, v, 0.95) for u, v in ins]
        I0 = [pt(u, v, -0.2) for u, v in ins]
        for a, b in ((O0, O1), (O1, I1), (I1, I0), (I0, O0)):
            P.bridge(bm, a, b)
        for lp in (O1, I1):
            P.w_loop(bm, lp, 0.6)
        for (u0, u1, v0, v1) in ((-1.1, 1.1, -1.0, 4.6), (-1.1, 1.1, -4.6, -2.4)):                   # exclamation mark
            vs = [pt(u, v, d) for (u, v, d) in
                  ((u0, v0, -0.2), (u1, v0, -0.2), (u1, v1, -0.2), (u0, v1, -0.2),
                   (u0, v0, 0.95), (u1, v0, 0.95), (u1, v1, 0.95), (u0, v1, 0.95))]
            for q in ((0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)):
                bm.faces.new([vs[i] for i in q])
    return _fin(bm, name, mats, coll, bevel=0.5, segs=1)


# ---------------------------------------------------------------- shelves
def build_shelf(coll, mats, length=112.5, name="SM_Pound_Shelf_112"):
    """Steel wall shelf, a pressed section run along X. Origin on the wall face at the level of the board's top,
    centred on the length; the board runs to -42, a 6 high lip turns down at its front, a 5 high upstand
    stands on the wall."""
    bm = bmesh.new()
    d, lt, ut = SHELF_DEPTH, 1.4, 1.4
    prof = [(0.0, SHELF_UP), (-ut, SHELF_UP), (-ut, 0.0), (-d, 0.0), (-d, -SHELF_LIP), (-d + lt, -SHELF_LIP),
            (-d + lt, -SHELF_T), (0.0, -SHELF_T)]
    _extrude_x(bm, prof, -length / 2, length / 2, [0] * 8, {1: 0.6, 2: 0.5, 3: 0.9, 4: 0.8, 5: 0.5, 0: 0.5})
    return _fin(bm, name, mats, coll, bevel=0.7, segs=2)


def build_shelf_bracket(coll, mats, name="SM_Pound_Shelf_Bracket"):
    """Pressed-steel bracket: wall leg 30, arm 36, a diagonal web and two screw heads. Origin on the wall face at
    the arm's top; the arm runs out along -Y."""
    bm = bmesh.new()
    _extrude_x(bm, [(0.0, 0.0), (-36.0, 0.0), (-36.0, -1.6), (-1.6, -1.6), (-1.6, -30.0), (0.0, -30.0)],
               -1.5, 1.5, [0] * 6, {1: 0.4, 2: 0.4, 4: 0.4, 5: 0.4})
    _extrude_x(bm, [(-1.6, -27.2), (-1.6, -23.4), (-28.6, -0.8), (-34.6, -0.8)], -0.6, 0.6, [0] * 4)
    for z in (-5.0, -25.0):
        P.cylinder(bm, (0.0, -1.5, z), (0.0, -2.7, z), 1.1, sides=6, mat=1)
    return _fin(bm, name, mats, coll, bevel=0.5, segs=1)


# --------------------------------------------------------------------------
def build_all(coll, M):
    """M: palette dict from studio.palette(). Returns {key: object}, each at the origin."""
    def mm(key):
        return [M[k] for k in MATS[key]]
    return {
        "towel": build_towel(coll, mm("towel")),
        "towel_stack": build_towel_stack(coll, mm("towel_stack")),
        "box": build_box(coll, mm("box")),
        "box_small": build_box(coll, mm("box_small"), dims=BOX_B, name="SM_Pound_Box_B"),
        "box_open": build_box_open(coll, mm("box_open")),
        "tub": build_tub(coll, mm("tub")),
        "tub_lid": build_tub_lid(coll, mm("tub_lid")),
        "bowl_wide": build_bowl_wide(coll, mm("bowl_wide")),
        "bowl_stack": build_bowl_stack(coll, mm("bowl_stack")),
        "bottle_pump": build_bottle_pump(coll, mm("bottle_pump")),
        "bottle_spray": build_bottle_spray(coll, mm("bottle_spray")),
        "bucket": build_bucket(coll, mm("bucket")),
        "sign": build_sign(coll, mm("sign")),
        "shelf": build_shelf(coll, mm("shelf")),
        # three quarters of a grid: the clear wall between two columns is 180, so a 225 shelf would never fit
        "shelf_wide": build_shelf(coll, mm("shelf_wide"), length=168.75, name="SM_Pound_Shelf_168"),
        "shelf_bracket": build_shelf_bracket(coll, mm("shelf_bracket")),
    }


def build_collision(coll, assets):
    return {k: P.ucx_boxes(coll, assets[k].name, [tuple(v * N for v in bx) for bx in boxes])
            for k, boxes in COLLISION.items() if k in assets}
