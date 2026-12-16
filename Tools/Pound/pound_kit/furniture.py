"""Pound kit, batch 3: furniture and equipment.  (2026-12-15)

Utility trolley, pet carrier (+ its door), laundry basket, washing machine (+ its door, open and closed),
utility sink. The small props of the same batch are in props.py.

UNITS. Every number is NATIVE Unreal cm = real-world size x 1.5 (the pound's object scale), finished
through arch._fin(). Front is -Y in Blender (+Y in Unreal mesh space); origins are at the base.

Built for a cat (capsule 28 wide, 44 tall; it passes 30 x 46; it steps 10 and tap-jumps 125):
  trolley   three trays: the top one (floor 114) is a standing tap jump, the bottom one has 46 clear above it
  carrier   a LARGE carrier, bigger than strict 1.5x (approved): hollow, 52 x 49 inside, door 38 x 47
  basket    open and hollow, lattice walls with real holes
  washer    the drum is a real cavity (32 x 48 of it is collision-clear) behind a porthole dia 62
  sink      a basin to sit in (36 deep) and 85 clear underneath, open at the front

Collision follows the real shapes - floors, walls and roofs as boxes, no invisible blockers. A CLOSED washer
door carries an unseen plug (a thin barrier alone does not stop a ledge grab).
"""
import math

import bmesh
from mathutils import Matrix, Vector

from . import prims as P
from .arch import _extrude_x, _fin

SQ = 2.0 - math.sqrt(2.0)

# ---- trolley
TR_L, TR_W = 100.0, 60.0
TR_TRAYS = ((24.0, 4.5), (72.0, 4.5), (114.0, 6.0))          # (tray floor height, lip above it)
TR_POST = (46.0, 26.0)

# ---- carrier
CA_W, CA_D, CA_H = 60.0, 90.0, 62.0
CA_WALL, CA_FLOOR, CA_ROOF = 4.0, 5.0, 8.0
CA_DOOR_W, CA_DOOR_H = 38.0, 47.0
CA_HINGE = (CA_DOOR_W / 2.0 + 1.5, -(CA_D / 2.0 + 1.0), 0.0)  # door hinge axis in the carrier's space

# ---- basket
BK_TOP, BK_BASE, BK_H, BK_R = (75.0, 52.0), (66.0, 44.0), 45.0, 9.0

# ---- washer
WA_W, WA_D, WA_H, WA_PLINTH = 100.0, 95.0, 135.0, 9.0
WA_PORT_Z, WA_PORT_R = 64.0, 31.0
WA_CAV = (16.0, 24.0, 66.0)                                   # the collision-clear part of the drum: half width, half height, depth
WA_HINGE = (-(WA_PORT_R + 7.5), -(WA_D / 2.0 + 2.2), WA_PORT_Z)

# ---- sink
SK_W, SK_D, SK_RIM, SK_BOTTOM, SK_FLOOR = 105.0, 70.0, 127.5, 85.5, 91.5
SK_DECK = 14.0                                                # the back of the rim is this deep: the tap stands on it

MATS = {
    "trolley": ("bowl", "yellow", "charcoal"),
    "carrier": ("white", "interior", "dado", "dark"),
    "carrier_door": ("steel", "charcoal"),
    "basket": ("white",),
    "washer": ("interior", "dado", "bowl", "dark"),
    "washer_door": ("bowl", "charcoal"),
    "washer_door_closed": ("bowl", "charcoal"),
    "sink": ("white", "steel", "bowl"),
}

_cw, _cd = CA_W / 2.0, CA_D / 2.0
_ww, _wd = WA_W / 2.0, WA_D / 2.0
_cx, _cz, _cy = WA_CAV
_sw = SK_W / 2.0
_LEAF = (0.0, 2.0 * (WA_PORT_R + 7.5), -3.4, 2.0, -(WA_PORT_R + 7.5), WA_PORT_R + 7.5)
COLLISION = {
    # the walking face of each tray; the top one is 20 thick (a ledge the player may grab), and the middle one
    # stays above 70 so a cat (44) fits on the bottom tray
    "trolley": [(-48.0, 48.0, -28.0, 28.0, 21.0, 24.0), (-48.0, 48.0, -28.0, 28.0, 70.0, 72.0), (-48.0, 48.0, -28.0, 28.0, 94.0, 114.0)],
    "carrier": [(-_cw, _cw, -_cd, _cd, 0.0, CA_FLOOR), (-_cw, -_cw + CA_WALL, -_cd, _cd, CA_FLOOR, CA_H - CA_ROOF),
                (_cw - CA_WALL, _cw, -_cd, _cd, CA_FLOOR, CA_H - CA_ROOF), (-_cw + CA_WALL, _cw - CA_WALL, _cd - CA_WALL, _cd, CA_FLOOR, CA_H - CA_ROOF),
                (-_cw, _cw, -_cd, _cd, CA_H - CA_ROOF, CA_H),
                (-_cw + CA_WALL, -CA_DOOR_W / 2.0, -_cd, -_cd + CA_WALL, CA_FLOOR, CA_H - CA_ROOF),
                (CA_DOOR_W / 2.0, _cw - CA_WALL, -_cd, -_cd + CA_WALL, CA_FLOOR, CA_H - CA_ROOF)],
    "basket": [(-33.0, 33.0, -22.0, 22.0, 0.0, 3.0), (-37.5, -34.5, -26.0, 26.0, 3.0, BK_H), (34.5, 37.5, -26.0, 26.0, 3.0, BK_H),
               (-34.5, 34.5, -26.0, -23.0, 3.0, BK_H), (-34.5, 34.5, 23.0, 26.0, 3.0, BK_H)],
    "washer": [(-_ww, _ww, -_wd, _wd, 0.0, WA_PORT_Z - _cz), (-_ww, _ww, -_wd, _wd, WA_PORT_Z + _cz, WA_H),
               (-_ww, -_cx, -_wd, _wd, WA_PORT_Z - _cz, WA_PORT_Z + _cz), (_cx, _ww, -_wd, _wd, WA_PORT_Z - _cz, WA_PORT_Z + _cz),
               (-_cx, _cx, -_wd + _cy, _wd, WA_PORT_Z - _cz, WA_PORT_Z + _cz)],
    "washer_door": [_LEAF],
    "washer_door_closed": [_LEAF, (-WA_HINGE[0] - _cx + 0.5, -WA_HINGE[0] + _cx - 0.5, 2.0, 2.0 + _cy - 4.0, -_cz + 0.5, _cz - 0.5)],
    "sink": [(-_sw, _sw, -SK_D, -4.0, SK_BOTTOM, SK_FLOOR), (-_sw, _sw, -SK_D, -SK_D + 4.0, SK_FLOOR, SK_RIM),
             (-_sw, -_sw + 4.0, -SK_D, -4.0, SK_FLOOR, SK_RIM), (_sw - 4.0, _sw, -SK_D, -4.0, SK_FLOOR, SK_RIM),
             (-_sw, _sw, -4.0 - SK_DECK, -4.0, SK_FLOOR, SK_RIM), (-_sw, _sw, -4.0, 0.0, 108.0, 148.0)]
            + [(sx * 47.0 - 2.25, sx * 47.0 + 2.25, y - 2.25, y + 2.25, 0.0, SK_BOTTOM) for sx in (-1.0, 1.0) for y in (-10.0, -64.0)],
}


# --------------------------------------------------------------------------
def _tail(bm, n0):
    bm.verts.ensure_lookup_table()
    return bm.verts[n0:]


def _turn(bm, n0, pivot, deg, axis='Z'):
    """Rotate everything added since vertex n0 about an axis through pivot (native numbers)."""
    bmesh.ops.rotate(bm, cent=Vector(pivot) * P.U, matrix=Matrix.Rotation(math.radians(deg), 3, axis), verts=_tail(bm, n0))


def _tray(bm, w, d, floor_z, lip, r, mat, floor_t=2.0, wall=1.6, cy=0.0):
    """A shallow tray as one closed surface: rounded plan, a floor and a lip standing round it."""
    out, inn = P.rrect(w, d, r, 3, cy=cy), P.rrect(w - 2 * wall, d - 2 * wall, max(0.8, r - wall), 3, cy=cy)
    ob, ot = P.loop_xy(bm, out, floor_z - floor_t), P.loop_xy(bm, out, floor_z + lip)
    it, fl = P.loop_xy(bm, inn, floor_z + lip), P.loop_xy(bm, inn, floor_z)
    P.cap(bm, ob[::-1], mat)
    P.bridge(bm, ob, ot, mat)
    P.bridge(bm, ot, it, mat)
    P.bridge(bm, it, fl, mat)
    P.cap(bm, fl, mat)
    P.w_loop(bm, ot, 1.0)
    P.w_loop(bm, it, 0.7)
    P.w_loop(bm, ob, 0.7)


def _ring_band(bm, out0, out1, in0, in1, z0, z1, mat, w=0.6):
    """A closed band between two heights: outer and inner outlines at the bottom (0) and the top (1)."""
    a, b = P.loop_xy(bm, out0, z0), P.loop_xy(bm, out1, z1)
    c, d = P.loop_xy(bm, in1, z1), P.loop_xy(bm, in0, z0)
    for la, lb in ((a, b), (b, c), (c, d), (d, a)):
        P.bridge(bm, la, lb, mat)
    for lp in (a, b, c, d):
        P.w_loop(bm, lp, w)


def _circle(bm, r, y, cz, angles, mat=None):
    return [bm.verts.new((r * math.cos(a) * P.U, y * P.U, (cz + r * math.sin(a)) * P.U)) for a in angles]


def _revolve_y(bm, prof, cz=0.0, steps=32):
    """Revolve a (radius, y, material of the band to the next point) profile about the Y axis at height cz."""
    rings = []
    for r, y, _m in prof:
        rings.append([bm.verts.new((0.0, y * P.U, cz * P.U))] if r <= 1e-6 else
                     [bm.verts.new((r * math.cos(a) * P.U, y * P.U, (cz + r * math.sin(a)) * P.U)) for a in (2.0 * math.pi * k / steps for k in range(steps))])
    for (a, b), (_r, _y, m) in zip(zip(rings, rings[1:]), prof):
        for k in range(steps):
            k2 = (k + 1) % steps
            if len(a) == 1 and len(b) == 1:
                break
            f = bm.faces.new((a[0], b[k], b[k2]) if len(a) == 1 else (a[k], a[k2], b[0]) if len(b) == 1 else (a[k], a[k2], b[k2], b[k]))
            f.material_index = m
    return rings


# --------------------------------------------------------------------------
def build_trolley(coll, mats, name="SM_Pound_Trolley"):
    """Three-tray utility trolley on casters, a yellow push handle at its -X end. Origin = centre, on the floor."""
    bm = bmesh.new()
    ST, YE, CH = 0, 1, 2
    for floor_z, lip in TR_TRAYS:
        _tray(bm, TR_L - 4.0, TR_W - 4.0, floor_z, lip, 5.0, ST)
    px, py = TR_POST
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            P.cylinder(bm, (sx * px, sy * py, 22.4), (sx * px, sy * py, 117.0), 1.7, sides=12, mat=ST)
            P.cylinder(bm, (sx * px, sy * py, 116.0), (sx * px, sy * py, 118.6), 2.2, sides=12, mat=ST, w_ends=0.6)       # post cap
    hx = -(TR_L / 2.0 + 0.6)                           # the handle: one bent tube bolted to the end of the top tray
    path = ([(hx, -py, 102.0), (hx, -py, 127.0)] + P.arc((hx, -py + 7.0, 127.0), 7.0, 180.0, 90.0, 6, "yz")[1:]
            + P.arc((hx, py - 7.0, 127.0), 7.0, 90.0, 0.0, 6, "yz") + [(hx, py, 102.0)])
    P.sweep(bm, path, 2.1, sides=12, mat=YE)
    for sy in (-1.0, 1.0):
        P.box(bm, hx - 2.6, hx + 3.4, sy * py - 2.8, sy * py + 2.8, 104.0, 110.0, mat=ST, w=0.6)                          # handle clamps
    for (cx, cy, yaw) in ((-40.0, -21.0, 25.0), (-40.0, 21.0, -40.0), (40.0, -21.0, 0.0), (40.0, 21.0, 8.0)):          # casters, as they were left
        n0 = len(bm.verts)
        P.box(bm, cx - 4.2, cx + 4.2, cy - 4.2, cy + 4.2, 20.4, 22.0, mat=ST, w=0.5)                                    # plate under the tray
        P.cylinder(bm, (cx, cy, 13.0), (cx, cy, 20.6), 1.9, sides=10, mat=ST)                                           # swivel stem
        for s in (-1.0, 1.0):
            P.box(bm, cx + 0.2, cx + 8.6, cy + s * 2.3 - 0.5, cy + s * 2.3 + 0.5, 3.6, 13.6, mat=ST)                    # fork
        P.box(bm, cx - 2.6, cx + 8.6, cy - 2.8, cy + 2.8, 12.6, 14.0, mat=ST, w=0.5)
        P.cylinder(bm, (cx + 4.6, cy - 1.7, 5.6), (cx + 4.6, cy + 1.7, 5.6), 5.6, sides=14, mat=CH, w_ends=1.0)          # wheel
        P.cylinder(bm, (cx + 4.6, cy - 2.6, 5.6), (cx + 4.6, cy + 2.6, 5.6), 1.2, sides=8, mat=ST)                       # axle
        _turn(bm, n0, (cx, cy, 0.0), yaw)
    return _fin(bm, name, mats, coll, bevel=0.9)


# --------------------------------------------------------------------------
def _carrier_outlines():
    body = P.fillet_loop(P.octagon(CA_W, CA_H, 11.0, 5.0), 5.0, 3)
    # the sill stands 0.8 above the cavity floor: with the two level, their points coincide and the bevel's
    # overlap clamp collapses every bevel on the mesh to nothing
    door = P.fillet_loop(P.octagon(CA_DOOR_W, CA_DOOR_H - 0.8, 7.0, 2.2, z0=CA_FLOOR + 0.8), 1.8, 3)
    cav = P.fillet_loop(P.octagon(CA_W - 2 * CA_WALL, CA_H - CA_FLOOR - CA_ROOF, 8.0, 2.6, z0=CA_FLOOR), 3.0, 3)
    return body, door, cav


def build_carrier(coll, mats, name="SM_Pound_Carrier"):
    """Pet carrier, hollow, the doorway at -Y. Origin = centre of its footprint. The door is its own mesh."""
    bm = bmesh.new()
    WH, IN, DA, DK = 0, 1, 2, 3
    body, door, cav = _carrier_outlines()
    A, C = P.add_loop(bm, body, -_cd), P.add_loop(bm, door, -_cd)
    C2, E = P.add_loop(bm, door, -_cd + CA_WALL), P.add_loop(bm, cav, -_cd + CA_WALL)
    F, G = P.add_loop(bm, cav, _cd - CA_WALL), P.add_loop(bm, body, _cd)
    P.bridge(bm, A, C, WH)
    P.bridge(bm, C, C2, WH)
    P.bridge(bm, C2, E, IN)
    P.bridge(bm, E, F, IN)
    P.cap(bm, F, IN)
    P.bridge(bm, A, G, WH)
    P.cap(bm, G, WH)
    P.w_loop(bm, A, 1.0)
    P.w_loop(bm, G, 1.0)
    P.w_loop(bm, C, 0.5)
    P.w_loop(bm, C2, 0.3)
    for s in (-1.0, 1.0):                              # the seam where the two halves clip together, and its clips
        xa, xb = sorted((s * (_cw - 0.4), s * (_cw + 1.1)))
        P.box(bm, xa, xb, -_cd + 3.0, _cd - 2.0, 28.4, 32.4, mat=DA, w=0.5)
        for yc in (-22.0, 24.0):
            xc, xd = sorted((s * (_cw + 0.6), s * (_cw + 2.3)))
            P.box(bm, xc, xd, yc - 3.4, yc + 3.4, 26.0, 34.4, mat=DA, w=0.7)
        # a louvred vent in the upper half: dark back, a raised surround, slats
        y0, y1, z0, z1 = -27.0, 31.0, 36.6, 47.4
        xp = lambda d: tuple(sorted((s * (_cw - 0.3), s * (_cw + d))))
        P.box(bm, *xp(0.3), y0, y1, z0, z1, mat=DK)
        for (ya, yb, za, zb) in ((y0 - 1.6, y1 + 1.6, z1, z1 + 1.6), (y0 - 1.6, y1 + 1.6, z0 - 1.6, z0), (y0 - 1.6, y0, z0, z1), (y1, y1 + 1.6, z0, z1)):
            P.box(bm, *xp(1.3), ya, yb, za, zb, mat=WH, w=0.5)
        for k in range(4):
            zc = z0 + (z1 - z0) * (k + 0.5) / 4.0
            P.box(bm, *xp(0.9), y0, y1, zc - 0.85, zc + 0.85, mat=WH)
    P.box(bm, -_cw + 5.0, _cw - 5.0, _cd - 0.4, _cd + 1.1, 28.4, 32.4, mat=DA, w=0.5)
    P.box(bm, -8.0, 8.0, -15.0, 15.0, CA_H - 0.5, CA_H + 1.3, mat=DA, w=0.7)                           # handle: base, posts, grip
    for yc in (-11.5, 11.5):
        P.box(bm, -1.9, 1.9, yc - 2.2, yc + 2.2, CA_H + 1.0, CA_H + 7.6, mat=DA, w=0.5)
    P.box(bm, -2.5, 2.5, -15.5, 15.5, CA_H + 6.6, CA_H + 10.4, mat=DA, w=1.0)
    hx, hy = CA_HINGE[0], CA_HINGE[1]                   # the shell's half of the door hinges
    for zc in (CA_FLOOR + 9.0, CA_FLOOR + CA_DOOR_H - 9.0):
        P.box(bm, hx - 0.4, hx + 3.6, -_cd - 1.5, -_cd + 0.4, zc - 3.0, zc + 3.0, mat=DA, w=0.5)
    return _fin(bm, name, mats, coll, bevel=0.9)      # the outline is already filleted: this only softens the front and back edges


def build_carrier_door(coll, mats, name="SM_Pound_Carrier_Door"):
    """The carrier's wire door. Origin = its hinge axis, at the carrier's base height; the leaf runs to -X."""
    bm = bmesh.new()
    ST, CH = 0, 1
    bar, yf, yb = 1.8, -0.9, 0.7
    ow, oh = CA_DOOR_W + 2.0, CA_DOOR_H + 1.0
    outer = P.octagon(ow, oh, 7.4, 2.8, z0=CA_FLOOR - 0.5)
    inner = P.octagon(ow - 2 * bar, oh - 2 * bar, 7.4 - bar * SQ, 2.0, z0=CA_FLOOR - 0.5 + bar)
    OF, IF = P.add_loop(bm, outer, yf), P.add_loop(bm, inner, yf)
    OB, IB = P.add_loop(bm, outer, yb), P.add_loop(bm, inner, yb)
    P.bridge(bm, OF, IF, ST)
    P.bridge(bm, IB, OB, ST)
    P.bridge(bm, OB, OF, ST)
    P.bridge(bm, IF, IB, ST)
    for lp in (OF, IF, OB, IB):
        P.w_loop(bm, lp, 0.9)
    z0, z1 = CA_FLOOR - 0.5 + bar, CA_FLOOR - 0.5 + oh - bar
    for k in range(1, 6):
        x = -(ow / 2 - bar) + (ow - 2 * bar) * k / 6.0
        P.cylinder(bm, (x, -0.1, z0 - 0.6), (x, -0.1, z1 + 0.6), 0.7, sides=8, mat=ST)
    for k in (1, 2):
        z = z0 + (z1 - z0) * k / 3.0
        P.cylinder(bm, (-(ow / 2 - bar) - 0.6, -0.1, z), (ow / 2 - bar + 0.6, -0.1, z), 0.7, sides=8, mat=ST)
    P.box(bm, -ow / 2 - 0.6, -ow / 2 + 3.6, yf - 1.2, yf + 0.2, CA_FLOOR + 20.0, CA_FLOOR + 27.0, mat=CH, w=0.6)     # latch
    for zc in (CA_FLOOR + 9.0, CA_FLOOR + CA_DOOR_H - 9.0):
        P.cylinder(bm, (CA_HINGE[0], -0.1, zc - 4.6), (CA_HINGE[0], -0.1, zc + 4.6), 1.2, sides=10, mat=CH, w_ends=0.4)
    bmesh.ops.translate(bm, vec=Vector((-CA_HINGE[0], 0.1, 0.0)) * P.U, verts=bm.verts[:])
    return _fin(bm, name, mats, coll, bevel=0.6)


# --------------------------------------------------------------------------
def _perimeter(outline, n):
    """n points evenly along a closed outline, each with its outward normal (counter-clockwise outline)."""
    pts = [Vector(p) for p in outline]
    seg = [(pts[(i + 1) % len(pts)] - pts[i]).length for i in range(len(pts))]
    total, out = sum(seg), []
    for k in range(n):
        s, i = total * k / n, 0
        while s > seg[i]:
            s -= seg[i]
            i += 1
        t = (pts[(i + 1) % len(pts)] - pts[i]).normalized()
        out.append((pts[i] + t * s, Vector((t.y, -t.x)), t))
    return out


def build_basket(coll, mats, name="SM_Pound_Basket"):
    """Laundry basket: a solid base, a rolled rim, and between them a lattice with real holes. Open and hollow."""
    bm = bmesh.new()
    M0, wall = 0, 1.8

    def out_at(z, grow=0.0, fine=3):
        t = z / BK_H
        return P.rrect(BK_BASE[0] + (BK_TOP[0] - BK_BASE[0]) * t + 2 * grow, BK_BASE[1] + (BK_TOP[1] - BK_BASE[1]) * t + 2 * grow, BK_R + grow, fine)

    ob, o9 = P.loop_xy(bm, out_at(0.0), 0.0), P.loop_xy(bm, out_at(9.0), 9.0)          # the base: a shallow tub
    i9, fl = P.loop_xy(bm, out_at(9.0, -wall), 9.0), P.loop_xy(bm, out_at(2.5, -wall), 2.5)
    P.cap(bm, ob[::-1], M0)
    P.bridge(bm, ob, o9, M0)
    P.bridge(bm, o9, i9, M0)
    P.bridge(bm, i9, fl, M0)
    P.cap(bm, fl, M0)
    for lp in (ob, o9, i9):
        P.w_loop(bm, lp, 0.7)
    _ring_band(bm, out_at(37.5), out_at(BK_H), out_at(37.5, -wall), out_at(BK_H, -wall), 37.5, BK_H, M0)             # rim band
    _ring_band(bm, out_at(42.6, 1.3), out_at(BK_H + 0.7, 1.3), out_at(42.6, -wall - 0.3), out_at(BK_H + 0.7, -wall - 0.3), 42.6, BK_H + 0.7, M0, w=1.0)
    for z in (17.0, 27.0):                              # two hoops through the lattice
        _ring_band(bm, out_at(z), out_at(z + 2.6), out_at(z, -wall + 0.3), out_at(z + 2.6, -wall + 0.3), z, z + 2.6, M0, w=0.4)
    n, z0, z1, hw, th = 36, 8.4, 38.1, 1.25, 1.5       # the slats
    lo, hi = _perimeter(out_at(z0, -0.15, 8), n), _perimeter(out_at(z1, -0.15, 8), n)
    for (p0, n0, t0), (p1, n1, t1) in zip(lo, hi):
        q = []
        for p, nr, t, z in ((p0, n0, t0, z0), (p1, n1, t1, z1)):
            for a, b in ((-hw, 0.0), (hw, 0.0), (hw, -th), (-hw, -th)):
                v = p + t * a + nr * b
                q.append(bm.verts.new((v.x * P.U, v.y * P.U, z * P.U)))
        for i in range(4):
            j = (i + 1) % 4
            bm.faces.new((q[i], q[j], q[4 + j], q[4 + i])).material_index = M0
        bm.faces.new(q[3::-1]).material_index = M0
        bm.faces.new(q[4:]).material_index = M0
    for s in (-1.0, 1.0):                               # grips on the two short ends
        xa, xb = sorted((s * (BK_TOP[0] / 2.0 + 0.4), s * (BK_TOP[0] / 2.0 + 3.6)))
        P.box(bm, xa, xb, -10.0, 10.0, 38.6, 42.2, mat=M0, w=1.0)
    return _fin(bm, name, mats, coll, bevel=0.8)


# --------------------------------------------------------------------------
def build_washer(coll, mats, name="SM_Pound_Washer"):
    """Industrial front-loader. Origin = centre of its footprint, front at -Y. The porthole opens on a real drum;
    the door is its own mesh, hinged on the left."""
    bm = bmesh.new()
    BO, PA, ST, DK = 0, 1, 2, 3
    zb, zt, cz = WA_PLINTH, WA_H, WA_PORT_Z
    corners = [math.atan2(z - cz, x) % (2 * math.pi) for x, z in ((_ww, zt), (-_ww, zt), (-_ww, zb), (_ww, zb))]
    angles = [2.0 * math.pi * k / 40 for k in range(40)]
    for ca in corners:                                  # a ray through each corner, so the front keeps square corners
        k = min(range(40), key=lambda i: abs((angles[i] - ca + math.pi) % (2 * math.pi) - math.pi))
        angles[k] = ca
    def _hit(a):
        c, s = math.cos(a), math.sin(a)
        t = min((_ww / abs(c)) if abs(c) > 1e-9 else 1e9, ((zt - cz) / s) if s > 1e-9 else ((zb - cz) / s) if s < -1e-9 else 1e9)
        return (t * c, cz + t * s)
    pts_c = [_hit(ca) for ca in corners]              # drop rays that land within 6 of a corner: slivers the bevel cannot take
    angles = sorted(a for a in angles if a in corners or min(math.dist(_hit(a), pc) for pc in pts_c) > 6.0)
    NA = len(angles)

    def rect(y):
        out = []
        for a in angles:
            c, s = math.cos(a), math.sin(a)
            t = min((_ww / abs(c)) if abs(c) > 1e-9 else 1e9, ((zt - cz) / s) if s > 1e-9 else ((zb - cz) / s) if s < -1e-9 else 1e9)
            out.append(bm.verts.new((t * c * P.U, y * P.U, (cz + t * s) * P.U)))
        return out

    yf = -_wd
    F, B = rect(yf), rect(_wd)
    r_seat, r_port = WA_PORT_R + 5.0, WA_PORT_R
    S0, S1 = _circle(bm, r_seat, yf, cz, angles), _circle(bm, r_seat, yf + 2.2, cz, angles)
    G0, D0 = _circle(bm, r_port, yf + 2.2, cz, angles), _circle(bm, r_port, yf + 5.0, cz, angles)
    D1 = _circle(bm, r_port, yf + WA_CAV[2] + 3.0, cz, angles)
    P.bridge(bm, F, S0, BO)                             # the front, round the porthole
    P.bridge(bm, S0, S1, BO)                            # the seat the door closes into
    P.bridge(bm, S1, G0, DK)                            # the gasket
    P.bridge(bm, G0, D0, DK)
    P.bridge(bm, D0, D1, ST)                            # the drum
    P.cap(bm, D1, ST)
    P.bridge(bm, F, B, BO)
    P.cap(bm, B, BO)
    P.w_loop(bm, F, 1.0)
    P.w_loop(bm, B, 0.6)
    P.w_loop(bm, S0, 0.5)
    P.w_loop(bm, G0, 0.3)
    ci = [min(range(NA), key=lambda i: abs(angles[i] - ca)) for ca in corners]
    P.w_rungs(bm, [F[i] for i in ci], [B[i] for i in ci], 1.0)
    for k in range(3):                                  # the drum's lifters
        n0 = len(bm.verts)
        P.box(bm, -2.4, 2.4, yf + 8.0, yf + WA_CAV[2] - 2.0, cz + r_port - 4.6, cz + r_port + 0.6, mat=ST, w=1.0)
        _turn(bm, n0, (0.0, 0.0, cz), 60.0 + 120.0 * k, 'Y')
    P.box(bm, -_ww + 2.5, _ww - 2.5, yf + 3.0, _wd - 1.5, 0.0, zb + 0.6, mat=DK)                          # plinth, set back
    py = yf - 1.1                                       # control panel: drawer, buttons, display, two dials
    P.box(bm, -_ww + 3.0, _ww - 3.0, py, yf + 0.3, 113.5, 131.5, mat=PA, w=0.4)       # a part's bevels must fit in its thickness
    P.box(bm, -_ww + 6.0, -22.0, py - 0.7, py + 0.2, 116.0, 129.0, mat=BO, w=0.2)
    P.box(bm, -_ww + 11.0, -27.0, py - 1.0, py - 0.5, 118.0, 120.6, mat=DK)
    for k in range(3):
        P.box(bm, -17.0 + 6.2 * k, -12.8 + 6.2 * k, py - 0.9, py + 0.2, 120.4, 124.6, mat=ST, w=0.25)
    P.box(bm, 3.0, 17.0, py - 0.35, py + 0.2, 118.4, 126.6, mat=DK)
    for x in (27.0, 39.0):
        P.cylinder(bm, (x, py + 0.2, 122.5), (x, py - 3.0, 122.5), 4.4, sides=16, mat=ST, w_ends=0.6)
        P.box(bm, x - 0.6, x + 0.6, py - 3.5, py - 2.6, 122.5, 126.4, mat=DK)
    hx, hy = WA_HINGE[0], WA_HINGE[1]                   # the body's half of the door hinge
    for dz in (-14.0, 14.0):
        P.box(bm, hx - 3.6, hx + 0.6, yf - 1.0, yf + 0.3, cz + dz - 4.0, cz + dz + 4.0, mat=PA, w=0.35)
    return _fin(bm, name, mats, coll, bevel=1.5)


def build_washer_door(coll, mats, name="SM_Pound_Washer_Door"):
    """The porthole door: a steel ring round a dark glass bowl. Origin = its hinge axis (Z) at the porthole's
    height; the leaf runs to +X. The closed variant is the same mesh with a plug in its collision."""
    bm = bmesh.new()
    ST, GL = 0, 1
    ro, ri = WA_PORT_R + 6.5, WA_PORT_R - 5.0
    _revolve_y(bm, [(0.0, -1.0, GL), (ri - 3.0, -1.5, GL), (ri, -4.4, ST), (ro - 1.2, -4.4, ST), (ro, -3.2, ST), (ro, 1.6, ST), (0.0, 1.6, ST)], steps=32)
    P.box(bm, ro - 5.5, ro + 1.4, -6.6, -4.0, -6.5, 6.5, mat=ST, w=1.0)                                # pull
    for dz in (-14.0, 14.0):
        P.cylinder(bm, (-(ro + 1.0), 0.0, dz - 5.0), (-(ro + 1.0), 0.0, dz + 5.0), 1.7, sides=10, mat=ST, w_ends=0.4)
        P.box(bm, -(ro + 1.0), -(ro - 4.0), -0.8, 0.8, dz - 3.4, dz + 3.4, mat=ST)
    bmesh.ops.translate(bm, vec=Vector((ro + 1.0, 0.0, 0.0)) * P.U, verts=bm.verts[:])
    return _fin(bm, name, mats, coll, bevel=0.8)


# --------------------------------------------------------------------------
def build_sink(coll, mats, name="SM_Pound_Sink"):
    """Utility trough sink on a steel frame. Origin = on the wall behind it, at the floor, centred; front at -Y.
    Open at the front underneath; the trap and its pipe are plain to see."""
    bm = bmesh.new()
    WH, FR, TP = 0, 1, 2
    cy, dd = -(SK_D + 4.0) / 2.0, SK_D - 4.0            # the basin's plan: from the wall-side upstand to the front
    ob = P.loop_xy(bm, P.rrect(SK_W - 5.0, dd - 5.0, 6.0, 3, cy=cy), SK_BOTTOM)
    ot = P.loop_xy(bm, P.rrect(SK_W, dd, 7.0, 3, cy=cy), SK_RIM)
    icy, idd = -(SK_D + SK_DECK) / 2.0, dd - 4.0 - SK_DECK
    it = P.loop_xy(bm, P.rrect(SK_W - 8.0, idd, 4.5, 3, cy=icy), SK_RIM)
    fl = P.loop_xy(bm, P.rrect(SK_W - 13.0, idd - 5.0, 4.0, 3, cy=icy), SK_FLOOR)
    P.cap(bm, ob[::-1], WH)
    P.bridge(bm, ob, ot, WH)
    P.bridge(bm, ot, it, WH)
    P.bridge(bm, it, fl, WH)
    P.cap(bm, fl, WH)
    P.w_loop(bm, ot, 1.0)
    P.w_loop(bm, it, 1.0)
    P.w_loop(bm, ob, 0.8)
    P.w_loop(bm, fl, 0.6)
    P.box(bm, -_sw, _sw, -4.2, 0.0, 108.0, 148.0, mat=WH, w=1.0)                                        # upstand against the wall
    for sx in (-1.0, 1.0):                              # frame: four legs, side and back rails, the front left open
        for y in (-10.0, -64.0):
            P.box(bm, sx * 47.0 - 2.25, sx * 47.0 + 2.25, y - 2.25, y + 2.25, 1.2, SK_BOTTOM + 0.8, mat=FR, w=0.6)
            P.box(bm, sx * 47.0 - 3.2, sx * 47.0 + 3.2, y - 3.2, y + 3.2, 0.0, 1.6, mat=FR, w=0.4)
        P.box(bm, sx * 47.0 - 1.5, sx * 47.0 + 1.5, -62.0, -12.0, 20.0, 24.0, mat=FR)
        P.box(bm, sx * 47.0 - 1.5, sx * 47.0 + 1.5, -62.0, -12.0, 79.5, 83.5, mat=FR)
    P.box(bm, -45.0, 45.0, -11.5, -8.5, 20.0, 24.0, mat=FR)
    P.box(bm, -45.0, 45.0, -11.5, -8.5, 79.5, 83.5, mat=FR)
    P.box(bm, -45.0, 45.0, -65.5, -62.5, 79.5, 83.5, mat=FR)
    ty = -4.0 - SK_DECK / 2.0                           # the tap: base, gooseneck, two levers
    P.cylinder(bm, (0.0, ty, SK_RIM - 0.3), (0.0, ty, SK_RIM + 3.4), 3.4, sides=14, mat=TP, w_ends=0.6)
    neck = [(0.0, ty, SK_RIM + 3.0), (0.0, ty, SK_RIM + 22.0)] + P.arc((0.0, ty - 10.0, SK_RIM + 22.0), 10.0, 0.0, 180.0, 10, "yz")[1:] + [(0.0, ty - 20.0, SK_RIM + 16.0)]
    P.sweep(bm, neck, 1.8, sides=12, mat=TP)
    P.cylinder(bm, (0.0, ty - 20.0, SK_RIM + 16.4), (0.0, ty - 20.0, SK_RIM + 14.2), 2.3, sides=12, mat=TP, w_ends=0.4)
    for sx in (-1.0, 1.0):
        P.cylinder(bm, (sx * 11.0, ty, SK_RIM - 0.3), (sx * 11.0, ty, SK_RIM + 5.0), 2.2, sides=12, mat=TP, w_ends=0.5)
        xa, xb = sorted((sx * 10.0, sx * 18.5))
        P.box(bm, xa, xb, ty - 1.3, ty + 1.3, SK_RIM + 4.6, SK_RIM + 6.4, mat=TP, w=0.6)
    dy = icy                                            # the waste: tailpiece, slip nut, P-trap, arm into the wall
    P.cylinder(bm, (0.0, dy, SK_BOTTOM + 0.5), (0.0, dy, 74.0), 3.3, sides=12, mat=WH)
    P.cylinder(bm, (0.0, dy, 77.0), (0.0, dy, 73.0), 4.4, sides=12, mat=WH, w_ends=0.8)
    trap = ([(0.0, dy, 75.0), (0.0, dy, 64.0)] + P.arc((0.0, dy + 7.5, 64.0), 7.5, 180.0, 360.0, 10, "yz")[1:]
            + P.arc((0.0, dy + 21.0, 66.0), 6.0, 180.0, 90.0, 5, "yz") + [(0.0, 0.0, 72.0)])
    P.sweep(bm, trap, 3.1, sides=12, mat=WH)
    P.cylinder(bm, (0.0, dy + 15.0, 62.5), (0.0, dy + 15.0, 66.5), 4.2, sides=12, mat=WH, w_ends=0.8)
    P.cylinder(bm, (0.0, -1.8, 72.0), (0.0, 0.0, 72.0), 6.4, sides=14, mat=WH, w_ends=0.4)
    for sx in (-1.0, 1.0):                              # two stop valves on the wall
        P.cylinder(bm, (sx * 13.0, 0.0, 99.0), (sx * 13.0, -4.4, 99.0), 1.5, sides=10, mat=TP)
        P.box(bm, sx * 13.0 - 2.6, sx * 13.0 + 2.6, -6.0, -4.2, 98.0, 100.0, mat=TP, w=0.6)
        P.cylinder(bm, (sx * 13.0, -2.6, 99.0), (sx * 13.0, -2.6, 108.5), 1.1, sides=8, mat=TP)
    return _fin(bm, name, mats, coll, bevel=1.2)


# --------------------------------------------------------------------------
def build_all(coll, M):
    def mm(key):
        return [M[k] for k in MATS[key]]
    return {
        "trolley": build_trolley(coll, mm("trolley")),
        "carrier": build_carrier(coll, mm("carrier")),
        "carrier_door": build_carrier_door(coll, mm("carrier_door")),
        "basket": build_basket(coll, mm("basket")),
        "washer": build_washer(coll, mm("washer")),
        "washer_door": build_washer_door(coll, mm("washer_door")),
        "washer_door_closed": build_washer_door(coll, mm("washer_door_closed"), name="SM_Pound_Washer_Door_Closed"),
        "sink": build_sink(coll, mm("sink")),
    }


def build_collision(coll, assets):
    from .arch import N
    return {k: P.ucx_boxes(coll, assets[k].name, [tuple(v * N for v in bx) for bx in boxes])
            for k, boxes in COLLISION.items() if k in assets}
