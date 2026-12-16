"""Pound kit, batch 2: utilities and the first high route.  (2026-12-15)

Round ventilation duct (straight, half, elbow, wall collar), mounting hardware (clamp band, drop rod and its
ceiling plate, braced wall bracket, pipe clip), the service hatch (a wall tier with a framed opening, a
hinged louvred grille, the same grille closed) with a fixed wall grille, and pipes (straight, half, elbow,
flange).

UNITS. Like the architecture these pieces hang on the grid and are sized by the cat: every number here is
NATIVE Unreal cm, finished through arch._fin(). Front is -Y in Blender (+Y in Unreal mesh space).

Sizes approved with the batch 2 proposal (Sean, 2026-12-15):
  duct dia 90, elbow centreline radius 112.5 (half a grid) | hatch clear 112.5 x 75, sill 50 above its tier
  grille leaf 120.5 x 93, pivot on its hinge | pipe dia 9, 16 off the wall | bracket arm 170

Collision is flat: a duct is one box whose top is the crown (a strip 48 wide - the round shoulders are not
walkable), the hatch is a real opening, the grille is a slab 20 thick under its walking face. Rods, clamps,
brackets, collars, clips and pipes are dressing and have none.
"""
import math

import bmesh

from . import prims as P
from .arch import G, HT, N, TIER, _extrude_x, _fin

SQ = 2.0 - math.sqrt(2.0)

# ---- duct
DUCT_R = 45.0
ELBOW_R = 112.5
COLLAR_R, COLLAR_IN, COLLAR_OUT = 48.5, 7.0, 3.5      # sleeve at one end of every straight: 7 on the piece, 3.5 over the next
BEAD_PITCH, BEAD_H = 56.25, 0.9
WALK_HALF = 24.0                                       # half the walkable strip
FLANGE_R = 57.0                                        # wall collar

# ---- hardware
CLAMP_R, CLAMP_HALF, CLAMP_TOP = 47.0, 3.0, 54.5       # the rod meets the clamp this far above the duct's centre
ROD_R, ROD_LEN = 1.2, 100.0                            # stretched in Z where it is placed
BRACKET_ARM = 170.0

# ---- hatch
HATCH_W, HATCH_H, HATCH_SILL = 112.5, 75.0, 50.0
LIN, LIN_P = 9.0, 4.0                                  # frame bar, and how far it stands proud of the plaster
HINGE_R = 2.2
HINGE = (0.0, -(HT + LIN_P + HINGE_R), HATCH_SILL - 2.0)   # the grille's hinge axis, in the hatch tier's space
LEAF_W, LEAF_H, LEAF_BAR = 120.5, 93.0, 7.0
LEAF_YB, LEAF_YF = 1.9, -2.6                           # back face (the one walked on when dropped) and front face
SLAB = 20.0

# ---- pipes
PIPE_R, HUB_R = 4.5, 5.6
PIPE_BEND = 9.0                                        # centreline radius of the elbow
PIPE_LEG = 13.0                                        # the elbow reaches this far along each leg from the corner
PIPE_OFF = 16.0                                        # pipe centre to the wall face

MATS = {
    "duct": ("steel", "trim"),
    "duct_half": ("steel", "trim"),
    "duct_elbow": ("steel", "trim"),
    "duct_collar": ("trim", "steel"),
    "duct_clamp": ("trim", "steel"),
    "rod": ("steel",),
    "rod_plate": ("trim", "steel"),
    "bracket": ("trim", "steel"),
    "pipe_clip": ("trim", "steel"),
    "wall_hatch": ("plaster", "yellow", "charcoal", "steel"),
    "hatch_grille": ("interior", "charcoal", "steel"),
    "hatch_grille_closed": ("interior", "charcoal", "steel"),
    "grille_wall": ("interior", "dark", "steel"),
    "pipe": ("white",),
    "pipe_half": ("white",),
    "pipe_elbow": ("white",),
    "pipe_flange": ("steel",),
}


def _elbow_boxes():
    """The walkable strip of the bend as five upright boxes (mesh space: centre of curvature at the origin)."""
    out, r0, r1, n = [], ELBOW_R - WALK_HALF, ELBOW_R + WALK_HALF, 5
    for i in range(n):
        a0, a1 = math.radians(90.0 * i / n), math.radians(90.0 * (i + 1) / n)
        out.append((r0 * math.cos(a1), r1 * math.cos(a0), r0 * math.sin(a0), r1 * math.sin(a1), -DUCT_R, DUCT_R))
    return out


_HW = HATCH_W / 2.0
_SLAB = (-LEAF_W / 2.0, LEAF_W / 2.0, LEAF_YB - SLAB, LEAF_YB, 0.0, LEAF_H)
COLLISION = {
    "duct": [(-G / 2, G / 2, -WALK_HALF, WALK_HALF, -DUCT_R, DUCT_R)],
    "duct_half": [(-G / 4, G / 4, -WALK_HALF, WALK_HALF, -DUCT_R, DUCT_R)],
    "duct_elbow": _elbow_boxes(),
    "wall_hatch": [(-G / 2, -_HW, -HT, HT, 0.0, TIER), (_HW, G / 2, -HT, HT, 0.0, TIER),
                   (-_HW, _HW, -HT, HT, 0.0, HATCH_SILL), (-_HW, _HW, -HT, HT, HATCH_SILL + HATCH_H, TIER)],
    "hatch_grille": [_SLAB],
    # closed: the same slab plus an unseen plug through the opening - a thin barrier alone does not stop a ledge grab
    "hatch_grille_closed": [_SLAB, (-_HW + 0.5, _HW - 0.5, LEAF_YB, LEAF_YB + 2 * HT + 8.0, 2.5, HATCH_H + 1.5)],
}


# --------------------------------------------------------------------------
def _revolve_x(bm, prof, sides=24, caps=(0, 0)):
    """A solid of revolution about X. prof = [(x, radius, material of the band to the next point)];
    caps = materials of the two end discs (None = left open). Returns the rings."""
    rings = [[bm.verts.new((x * P.U, r * math.cos(a) * P.U, r * math.sin(a) * P.U))
              for a in (2.0 * math.pi * k / sides for k in range(sides))] for x, r, _m in prof]
    for (a, b), (_x, _r, m) in zip(zip(rings, rings[1:]), prof):
        P.bridge(bm, a, b, m)
    if caps[0] is not None:
        P.cap(bm, rings[0], caps[0])
    if caps[1] is not None:
        P.cap(bm, rings[-1][::-1], caps[1])
    return rings


def _bolt(bm, p, axis, r=1.5, h=1.2, mat=1):
    """A hex head standing on p along axis."""
    P.cylinder(bm, p, tuple(p[i] + axis[i] * h for i in range(3)), r, sides=6, mat=mat)


def build_duct(coll, mats, length=G, name="SM_Pound_Duct_225"):
    """Straight round duct along X, centred. Seam beads every 56.25, a joint sleeve at its +X end."""
    bm = bmesh.new()
    h = length / 2.0
    prof = [(-h + 6.0, DUCT_R - 2.2, 1), (-h, DUCT_R - 2.2, 0), (-h, DUCT_R, 0)]      # the plain end reads as an open mouth: a dark recess
    for i in range(1, int(round(length / BEAD_PITCH))):
        x = -h + BEAD_PITCH * i
        prof += [(x - 1.5, DUCT_R, 0), (x - 0.7, DUCT_R + BEAD_H, 0), (x + 0.7, DUCT_R + BEAD_H, 0), (x + 1.5, DUCT_R, 0)]
    prof += [(h - COLLAR_IN, DUCT_R, 1), (h - COLLAR_IN, COLLAR_R, 1), (h + COLLAR_OUT, COLLAR_R, 1)]
    rings = _revolve_x(bm, prof, caps=(1, 1))
    P.w_loop(bm, rings[-1], 1.0)
    P.w_loop(bm, rings[-2], 1.0)
    xc = h - COLLAR_IN / 2.0 + COLLAR_OUT / 2.0          # the sleeve's bolted lug, underneath: the crown stays clear
    P.box(bm, xc - 4.0, xc + 4.0, -3.2, 3.2, -(COLLAR_R + 3.8), -(COLLAR_R - 0.8), mat=1, w=1.0)
    P.cylinder(bm, (xc, -4.6, -(COLLAR_R + 1.7)), (xc, 4.6, -(COLLAR_R + 1.7)), 1.2, sides=8, mat=0)
    return _fin(bm, name, mats, coll, bevel=0.6)


def build_duct_elbow(coll, mats, name="SM_Pound_Duct_Elbow"):
    """90-degree lobster-back bend, five gores. Origin = centre of curvature; the centreline runs from
    (R, 0) heading +Y to (0, R) heading -X. A joint sleeve at both ends, so straights meet it plain end first."""
    bm = bmesh.new()
    R, r, sides, n_m = ELBOW_R, DUCT_R, 24, 4
    h = math.radians(90.0 / (2 * n_m))

    def gore_ring(m, t_of, rho):
        """A ring on the gore whose axis is the tangent at angle m; t_of(phi) = distance along that axis."""
        cm, sm, out = math.cos(m), math.sin(m), []
        for k in range(sides):
            ph = 2.0 * math.pi * k / sides
            rad, t = R + rho * math.cos(ph), t_of(ph, rho)
            out.append(bm.verts.new(((rad * cm - t * sm) * P.U, (rad * sm + t * cm) * P.U, rho * math.sin(ph) * P.U)))
        return out

    def flat(tv):
        return lambda ph, rho: tv

    def mitre(a, m, shift=0.0):
        return lambda ph, rho: (R + rho * math.cos(ph)) * math.tan(a - m) + shift

    seq = [(gore_ring(0.0, flat(-COLLAR_OUT), COLLAR_R), 1), (gore_ring(0.0, flat(COLLAR_IN), COLLAR_R), 1), (gore_ring(0.0, flat(COLLAR_IN), r), 0)]
    for j in range(n_m):                               # each mitre: a small raised seam, so the gores read
        a, mg, mn = (2 * j + 1) * h, 2 * j * h, 2 * (j + 1) * h
        seq += [(gore_ring(mg, mitre(a, mg, -0.8), r), 0), (gore_ring(mg, mitre(a, mg), r + BEAD_H), 0), (gore_ring(mn, mitre(a, mn, 0.8), r), 0)]
    e = math.pi / 2.0
    seq += [(gore_ring(e, flat(-COLLAR_IN), r), 1), (gore_ring(e, flat(-COLLAR_IN), COLLAR_R), 1), (gore_ring(e, flat(COLLAR_OUT), COLLAR_R), 1)]
    for (a, m), (b, _m) in zip(seq, seq[1:]):
        P.bridge(bm, a, b, m)
    P.cap(bm, seq[0][0], 1)
    P.cap(bm, seq[-1][0][::-1], 1)
    for i in (0, 1, -2, -1):
        P.w_loop(bm, seq[i][0], 1.0)
    return _fin(bm, name, mats, coll, bevel=0.6)


def build_duct_collar(coll, mats, name="SM_Pound_Duct_Collar"):
    """Wall flange. Origin on the wall face; the duct leaves along +X."""
    bm = bmesh.new()
    rings = _revolve_x(bm, [(0.0, FLANGE_R, 0), (2.0, FLANGE_R, 0), (2.0, COLLAR_R + 1.0, 0), (9.0, COLLAR_R + 1.0, 0), (9.0, DUCT_R - 1.0, 0)], caps=(0, 0))
    P.w_loop(bm, rings[1], 1.0)
    P.w_loop(bm, rings[3], 1.0)
    for k in range(8):
        a = 2.0 * math.pi * (k + 0.5) / 8
        _bolt(bm, (2.0, (FLANGE_R - 4.0) * math.cos(a), (FLANGE_R - 4.0) * math.sin(a)), (1.0, 0.0, 0.0), r=1.7, h=1.3)
    return _fin(bm, name, mats, coll, bevel=0.6)


def build_duct_clamp(coll, mats, name="SM_Pound_Duct_Clamp"):
    """Band round a duct (axis X), a threaded boss on top for the drop rod, bolted ears underneath."""
    bm = bmesh.new()
    rings = _revolve_x(bm, [(-CLAMP_HALF, CLAMP_R, 0), (CLAMP_HALF, CLAMP_R, 0)], caps=(0, 0))
    P.w_loop(bm, rings[0], 1.0)
    P.w_loop(bm, rings[1], 1.0)
    P.box(bm, -3.6, 3.6, -4.2, 4.2, CLAMP_R - 0.8, CLAMP_R + 4.6, mat=0, w=1.0)
    P.cylinder(bm, (0.0, 0.0, CLAMP_R + 4.6), (0.0, 0.0, CLAMP_TOP), 2.5, sides=6, mat=1)
    P.box(bm, -2.4, 2.4, -1.5, 1.5, -(CLAMP_R + 6.5), -(CLAMP_R - 0.8), mat=0, w=0.8)
    P.cylinder(bm, (-3.4, 0.0, -(CLAMP_R + 3.4)), (3.4, 0.0, -(CLAMP_R + 3.4)), 1.2, sides=8, mat=1)
    return _fin(bm, name, mats, coll, bevel=0.5)


def build_rod(coll, mats, name="SM_Pound_HangerRod"):
    """Drop rod, 100 long, hanging from its origin. The one piece that is stretched (in Z) to fit."""
    bm = bmesh.new()
    P.cylinder(bm, (0.0, 0.0, -ROD_LEN), (0.0, 0.0, 0.0), ROD_R, sides=12, mat=0)
    return _fin(bm, name, mats, coll)


def build_rod_plate(coll, mats, name="SM_Pound_Hanger_Plate"):
    """Ceiling plate for a drop rod. Origin on the ceiling plane."""
    bm = bmesh.new()
    P.box(bm, -6.5, 6.5, -6.5, 6.5, -1.4, 0.0, mat=0, w=1.0)
    P.cylinder(bm, (0.0, 0.0, -1.4), (0.0, 0.0, -4.2), 2.5, sides=6, mat=1)
    for sx, sy in ((-4.4, -4.4), (4.4, -4.4), (4.4, 4.4), (-4.4, 4.4)):
        _bolt(bm, (sx, sy, -1.4), (0.0, 0.0, -1.0), r=1.0, h=0.7)
    return _fin(bm, name, mats, coll, bevel=0.5)


def build_bracket(coll, mats, name="SM_Pound_Bracket_Wall"):
    """Braced cantilever bracket. Origin on the wall face at the level of the arm's top; the arm runs out along -Y."""
    bm = bmesh.new()
    P.box(bm, -4.5, 4.5, -1.6, 0.0, -122.0, 14.0, mat=0, w=0.7)                         # wall plate
    P.box(bm, -3.0, 3.0, -BRACKET_ARM, -1.6, -6.0, 0.0, mat=0, w=0.7)                   # arm
    _extrude_x(bm, [(-1.6, -116.0), (-1.6, -107.0), (-130.0, -5.4), (-137.0, -5.4)], -2.2, 2.2, [0, 0, 0, 0], {0: 0.6, 1: 0.6})   # brace
    P.box(bm, -3.6, 3.6, -BRACKET_ARM - 0.8, -BRACKET_ARM + 1.0, -6.6, 2.4, mat=0, w=0.6)     # end stop
    for z in (8.0, -30.0, -80.0, -114.0):
        _bolt(bm, (0.0, -1.6, z), (0.0, -1.0, 0.0), r=1.6, h=1.2)
    return _fin(bm, name, mats, coll, bevel=0.7)


def build_pipe_clip(coll, mats, name="SM_Pound_Pipe_Clip"):
    """Stand-off pipe clip. Origin on the wall face; it holds a pipe that runs along X, 16 out."""
    bm = bmesh.new()
    P.box(bm, -2.2, 2.2, -0.9, 0.0, -8.0, 8.0, mat=0, w=0.6)
    P.box(bm, -1.3, 1.3, -(PIPE_OFF - PIPE_R), -0.9, -1.6, 1.6, mat=0)
    P.cylinder(bm, (-1.7, -PIPE_OFF, 0.0), (1.7, -PIPE_OFF, 0.0), HUB_R + 0.5, sides=12, mat=0, w_ends=0.6)
    for z in (-5.6, 5.6):
        _bolt(bm, (0.0, -0.9, z), (0.0, -1.0, 0.0), r=0.9, h=0.6)
    return _fin(bm, name, mats, coll, bevel=0.5)


# --------------------------------------------------------------------------
def build_wall_hatch(coll, mats, name="SM_Pound_Wall_Hatch_225"):
    """Upper-wall tier with the service hatch: a clear 112.5 x 75 opening, sill 50 above the tier's foot, in a
    safety-yellow steel frame. The hinge knuckles for the grille are on the front (-Y) face, at the sill."""
    bm = bmesh.new()
    PL, YE, CH, ST = 0, 1, 2, 3
    ro, z0, z1 = _HW + LIN, HATCH_SILL, HATCH_SILL + HATCH_H
    P.box(bm, -G / 2, -ro, -HT, HT, 0.0, TIER, mat=PL)
    P.box(bm, ro, G / 2, -HT, HT, 0.0, TIER, mat=PL)
    P.box(bm, -ro, ro, -HT, HT, 0.0, z0 - LIN, mat=PL)
    P.box(bm, -ro, ro, -HT, HT, z1 + LIN, TIER, mat=PL)
    d = HT + LIN_P
    P.box(bm, -ro, -_HW, -d, d, z0 - LIN, z1 + LIN, mat=YE, w=1.0)                      # jambs
    P.box(bm, _HW, ro, -d, d, z0 - LIN, z1 + LIN, mat=YE, w=1.0)
    P.box(bm, -_HW, _HW, -d, d, z0 - LIN, z0, mat=YE, w=1.0)                            # sill
    P.box(bm, -_HW, _HW, -d, d, z1, z1 + LIN, mat=YE, w=1.0)                            # head
    hy, hz = HINGE[1], HINGE[2]
    for s in (-1.0, 1.0):                                                               # the frame's half of each hinge
        xa, xb = sorted((s * 36.0, s * 46.0))
        P.cylinder(bm, (xa, hy, hz), (xb, hy, hz), HINGE_R, sides=12, mat=CH, w_ends=0.5)
        P.cylinder(bm, (xa - 0.8, hy, hz), (xb + 0.8, hy, hz), 1.0, sides=8, mat=ST)
        P.box(bm, xa - 1.0, xb + 1.0, -d - 0.7, -d + 0.2, z0 - LIN + 0.5, z0 - 0.4, mat=CH, w=0.4)
    P.box(bm, -5.0, 5.0, -d - 1.6, -d + 0.2, z1 + 0.8, z1 + LIN - 0.8, mat=ST, w=0.6)   # keeper for the grille's latch
    return _fin(bm, name, mats, coll, bevel=0.8)


def _louvres(bm, x0, x1, z0, z1, y_back, y_front, n, mat, t=1.1):
    """n slanted blades between z0 and z1: each rises from its back edge to its front edge."""
    pitch = (z1 - z0) / n
    rise = pitch * 0.62
    for k in range(n):
        z = z0 + pitch * k + 0.4
        _extrude_x(bm, [(y_back, z), (y_front, z + rise), (y_front, z + rise + t), (y_back, z + t)], x0, x1, [mat] * 4)


def build_hatch_grille(coll, mats, name="SM_Pound_Hatch_Grille"):
    """Hinged louvred leaf. Origin = its hinge axis (along X); closed it stands up the wall, front at -Y.
    Dropped past the horizontal its BACK face is the one walked on."""
    bm = bmesh.new()
    LG, CH, ST = 0, 1, 2
    body = LEAF_H - 1.0
    outer = P.octagon(LEAF_W, body, 6.0, z0=1.0)
    in_w, in_h = LEAF_W - 2 * LEAF_BAR, body - 2 * LEAF_BAR
    inner = P.octagon(in_w, in_h, max(1.2, 6.0 - LEAF_BAR * SQ), z0=1.0 + LEAF_BAR)
    OF, IF = P.add_loop(bm, outer, LEAF_YF), P.add_loop(bm, inner, LEAF_YF)
    OB, IB = P.add_loop(bm, outer, LEAF_YB), P.add_loop(bm, inner, LEAF_YB)
    P.bridge(bm, OF, IF, LG)
    P.bridge(bm, IB, OB, LG)
    P.bridge(bm, OB, OF, LG)
    P.bridge(bm, IF, IB, LG)
    for lp in (OF, IF, OB, IB):
        P.w_loop(bm, lp, 0.9)
    zi0, zi1 = 1.0 + LEAF_BAR, 1.0 + LEAF_BAR + in_h
    P.box(bm, -2.0, 2.0, LEAF_YF + 0.35, LEAF_YB - 0.35, zi0 - 0.6, zi1 + 0.6, mat=LG)                # centre stile
    for s in (-1.0, 1.0):
        xa, xb = sorted((s * 2.0, s * (in_w / 2.0 + 0.6)))
        _louvres(bm, xa, xb, zi0 + 1.6, zi1 - 1.6, LEAF_YB - 0.3, LEAF_YF + 0.3, 11, LG)
    for s in (-1.0, 1.0):                                                                              # the leaf's half of each hinge
        xa, xb = sorted((s * 26.0, s * 36.0))
        P.cylinder(bm, (xa, 0.0, 0.0), (xb, 0.0, 0.0), HINGE_R, sides=12, mat=CH, w_ends=0.5)
        P.box(bm, xa, xb, LEAF_YF - 0.7, LEAF_YF + 0.2, 0.6, 9.5, mat=CH, w=0.4)
        for dz in (3.4, 7.2):
            _bolt(bm, ((xa + xb) / 2.0, LEAF_YF - 0.7, dz), (0.0, -1.0, 0.0), r=0.8, h=0.5, mat=ST)
    P.box(bm, -4.0, 4.0, LEAF_YF - 1.5, LEAF_YF + 0.2, LEAF_H - 6.5, LEAF_H - 1.4, mat=ST, w=0.6)     # latch
    return _fin(bm, name, mats, coll, bevel=0.9)


def build_grille_wall(coll, mats, name="SM_Pound_Grille_Wall"):
    """Fixed louvred register, 60 x 30. Origin = its centre on the wall face; front at -Y."""
    bm = bmesh.new()
    LG, DK, ST = 0, 1, 2
    w, h, bar, dep = 60.0, 30.0, 3.4, 2.6
    outer = P.octagon(w, h, 2.4, z0=-h / 2.0)
    inner = P.octagon(w - 2 * bar, h - 2 * bar, 1.0, z0=-h / 2.0 + bar)
    OB, OF = P.add_loop(bm, outer, 0.0), P.add_loop(bm, outer, -dep)
    IF, IB = P.add_loop(bm, inner, -dep), P.add_loop(bm, inner, -0.5)
    P.cap(bm, OB, LG)
    P.bridge(bm, OB, OF, LG)
    P.bridge(bm, OF, IF, LG)
    P.bridge(bm, IF, IB, LG)
    P.cap(bm, IB[::-1], DK)
    P.w_loop(bm, OF, 0.9)
    P.w_loop(bm, IF, 0.6)
    _louvres(bm, -(w / 2 - bar) + 0.3, w / 2 - bar - 0.3, -h / 2 + bar + 0.5, h / 2 - bar - 0.5, -0.7, -dep + 0.4, 6, LG, t=0.8)
    for sx, sz in ((-w / 2 + 1.7, 0.0), (w / 2 - 1.7, 0.0)):
        _bolt(bm, (sx, -dep, sz), (0.0, -1.0, 0.0), r=0.8, h=0.4, mat=ST)
    return _fin(bm, name, mats, coll, bevel=0.8)


# --------------------------------------------------------------------------
def build_pipe(coll, mats, length=G, name="SM_Pound_Pipe_225"):
    """Straight pipe along X, centred, with a coupling at its +X end."""
    bm = bmesh.new()
    h = length / 2.0
    P.cylinder(bm, (-h, 0.0, 0.0), (h, 0.0, 0.0), PIPE_R, sides=12, mat=0)
    P.cylinder(bm, (h - 8.0, 0.0, 0.0), (h, 0.0, 0.0), HUB_R, sides=12, mat=0, w_ends=1.0)
    return _fin(bm, name, mats, coll, bevel=0.5)


def build_pipe_elbow(coll, mats, name="SM_Pound_Pipe_Elbow"):
    """Swept 90-degree bend in the XZ plane. Origin = the corner where the two centrelines meet; one leg goes
    down (-Z), the other along +X. A hub at each end; the elbow reaches 13 along each leg."""
    bm = bmesh.new()
    sides, steps, rb = 12, 6, PIPE_BEND
    rings = []
    for i in range(steps + 1):
        th = math.radians(180.0 - 90.0 * i / steps)
        er = (math.cos(th), 0.0, math.sin(th))
        c = (rb + rb * er[0], 0.0, -rb + rb * er[2])
        rings.append([bm.verts.new(((c[0] + PIPE_R * math.cos(a) * er[0]) * P.U, (PIPE_R * math.sin(a)) * P.U, (c[2] + PIPE_R * math.cos(a) * er[2]) * P.U))
                      for a in (2.0 * math.pi * k / sides for k in range(sides))])
    for a, b in zip(rings, rings[1:]):
        P.bridge(bm, a, b, 0)
    P.cap(bm, rings[0], 0)
    P.cap(bm, rings[-1][::-1], 0)
    P.cylinder(bm, (0.0, 0.0, -PIPE_LEG), (0.0, 0.0, -rb + 0.6), HUB_R, sides=12, mat=0, w_ends=1.0)
    P.cylinder(bm, (rb - 0.6, 0.0, 0.0), (PIPE_LEG, 0.0, 0.0), HUB_R, sides=12, mat=0, w_ends=1.0)
    return _fin(bm, name, mats, coll, bevel=0.5)


def build_pipe_flange(coll, mats, name="SM_Pound_Pipe_Flange"):
    """Where a pipe meets a wall or the floor. Origin on that face; the pipe leaves along +X."""
    bm = bmesh.new()
    P.cylinder(bm, (0.0, 0.0, 0.0), (1.3, 0.0, 0.0), 9.0, sides=16, mat=0, w_ends=0.8)
    P.cylinder(bm, (1.3, 0.0, 0.0), (5.0, 0.0, 0.0), HUB_R + 0.4, sides=12, mat=0, w_ends=0.8)
    return _fin(bm, name, mats, coll, bevel=0.5)


# --------------------------------------------------------------------------
def build_all(coll, M):
    """M: palette dict from studio.palette(). Returns {key: object}, each at the origin."""
    def mm(key):
        return [M[k] for k in MATS[key]]
    return {
        "duct": build_duct(coll, mm("duct")),
        "duct_half": build_duct(coll, mm("duct_half"), length=G / 2, name="SM_Pound_Duct_112"),
        "duct_elbow": build_duct_elbow(coll, mm("duct_elbow")),
        "duct_collar": build_duct_collar(coll, mm("duct_collar")),
        "duct_clamp": build_duct_clamp(coll, mm("duct_clamp")),
        "rod": build_rod(coll, mm("rod")),
        "rod_plate": build_rod_plate(coll, mm("rod_plate")),
        "bracket": build_bracket(coll, mm("bracket")),
        "pipe_clip": build_pipe_clip(coll, mm("pipe_clip")),
        "wall_hatch": build_wall_hatch(coll, mm("wall_hatch")),
        "hatch_grille": build_hatch_grille(coll, mm("hatch_grille")),
        "hatch_grille_closed": build_hatch_grille(coll, mm("hatch_grille_closed"), name="SM_Pound_Hatch_Grille_Closed"),
        "grille_wall": build_grille_wall(coll, mm("grille_wall")),
        "pipe": build_pipe(coll, mm("pipe")),
        "pipe_half": build_pipe(coll, mm("pipe_half"), length=G / 2, name="SM_Pound_Pipe_112"),
        "pipe_elbow": build_pipe_elbow(coll, mm("pipe_elbow")),
        "pipe_flange": build_pipe_flange(coll, mm("pipe_flange")),
    }


def build_collision(coll, assets):
    return {k: P.ucx_boxes(coll, assets[k].name, [tuple(v * N for v in bx) for bx in boxes])
            for k, boxes in COLLISION.items() if k in assets}


def inst(coll, ob, loc, rot=(0.0, 0.0, 0.0), scale=(1.0, 1.0, 1.0), name=None):
    """A linked copy of a piece at a NATIVE-cm position, rotation in degrees (review scenes only)."""
    c = ob.copy()
    c.name = name or (ob.name + "_i")
    coll.objects.link(c)
    c.location = tuple(v * P.CM for v in loc)
    c.rotation_euler = tuple(math.radians(v) for v in rot)
    c.scale = scale
    return c


def pipe_pieces(length):
    """Fill a straight run with 225 and 112.5 pieces; the last one is stretched or squeezed to fit.
    -> [(key, start, scale)] along the run. The map generator carries the same few lines."""
    out, pos = [], 0.0
    while length - pos >= G + 40.0:
        out.append(("pipe", pos, 1.0))
        pos += G
    rem = length - pos
    if rem > 150.0:
        out.append(("pipe", pos, rem / G))
    elif rem > 0.5:
        out.append(("pipe_half", pos, rem / (G / 2)))
    return out


def ramp_angle(drop):
    """How far below the horizontal the dropped grille lies when the underside of its tip rests `drop` below the hinge."""
    lo, hi = 0.0, math.radians(80.0)
    for _ in range(40):
        mid = (lo + hi) / 2.0
        if LEAF_H * math.sin(mid) - LEAF_YF * math.cos(mid) < drop:
            lo = mid
        else:
            hi = mid
    return math.degrees(lo)
