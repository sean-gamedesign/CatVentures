"""Pound kit, batch 7: the weighing-platform scale and the counterweighted sash gate.  (2026-12-17)

Two mechanisms, each a fixed piece and a moving piece (the moving parts are separate meshes; code moves them).

UNITS. Every number is NATIVE Unreal cm, finished through arch._fin(). Blender (x, y, z) becomes Unreal mesh
(x, -y, z); a piece's FRONT is Blender -Y.

  scale_base   fixed. Origin: centre of the 216 (x) x 188 (y) footprint on the floor - sized to the free floor east
               of the hall's south door. Four ramped sides (mitred), a 12 high lip, a 154 x 126 well. Deck rests
               at z = 12 (its top) and sinks up to 9. The junction box is on the FRONT (-Y).
  scale_deck   moving. Origin: centre of its TOP face (top at z = 0, underside -2.5). 154 (x) x 126 (y).
  sash_frame   fixed. Origin: on the wall FACE plane (y = 0), centre of the door opening, on the floor. Everything
               projects to -Y. Guide posts, head box with sheaves, the counterweight seen through a window in the
               +x post, fixed upper grille. Nothing is wider than x = +-89.5: the clear wall between two columns is 180.
  sash_gate    moving. Origin: same x / y as the frame; z = 0 is the gate's bottom edge. Lower grille leaf in the
               BACK plane (bar centres y = -4.5), sliding straight up behind the fixed grille (bars at y = -10.5).
"""
import math

import bmesh
import bpy

from . import prims as P
from .arch import _fin, N

# ---------------------------------------------------------------- numbers
EX = 14.0                                     # every half size below is along Y; along X it is this much more
BASE_OUT, BASE_TOE_Z = 94.0, 0.8
BASE_RAMP_TOP, LIP_Z = 64.5, 12.0
WELL, WELL_Z = 63.3, 0.5
DECK = 63.0                                   # half size of the deck along Y (126); along X it is 77 (154)
DECK_T = 2.5
BAR_X = [-63.0 + 9.0 * k for k in range(15)]  # -63 ... 63 (shared by the fixed grille and the leaf)

MATS = {
    "scale_base": ("steel", "charcoal", "dark", "trim"),
    "scale_deck": ("steel", "bowl"),
    "sash_frame": ("steel", "dark", "charcoal", "trim"),
    "sash_gate": ("steel", "yellow", "charcoal"),
    "indicator_stack": ("dark", "steel", "charcoal", "lens_red", "lens_amber", "lens_green"),
    "control_housing": ("white", "interior", "steel", "charcoal"),
    "sign_trolley": ("white", "charcoal", "steel"),
    "floormark_trolley": ("paint",),
    "floormark_corner": ("paint",),
    "ram_barrel": ("steel", "charcoal", "trim"),
    "ram_rod": ("bowl", "charcoal", "steel"),
}

COLLISION = {
    "scale_deck": [(-(DECK + EX), DECK + EX, -DECK, DECK, -6.0, 0.0)],
    "sash_frame": [(72.0, 84.0, -13.0, 0.0, 0.0, 312.0), (-84.0, -72.0, -13.0, 0.0, 0.0, 312.0),
                   (-89.5, 89.5, -18.0, 0.0, 312.0, 340.0),
                   (-72.0, 72.0, -14.0, 6.0, 150.0, 312.0)],
    "sash_gate": [(-71.5, 71.5, -14.0, 6.0, 0.0, 160.0)],
    "ram_barrel": [(-84.5, -72.5, 30.0, 45.0, 0.0, 152.0)],
}


def _wedge(side):
    """One side's collision wedge: toe, lip, inner wall, mitred in plan. side 0 +X, 1 +Y, 2 -X, 3 -Y."""
    prof = [(BASE_OUT, 0.0), (BASE_OUT, BASE_TOE_Z), (BASE_RAMP_TOP, LIP_Z), (WELL, LIP_Z), (WELL, 0.0)]
    pts = []
    for h, z in prof:
        for s in (-1.0, 1.0):
            if side in (0, 2):
                pts.append(((h + EX) * (1.0 if side == 0 else -1.0), s * h, z))
            else:
                pts.append((s * (h + EX), h * (1.0 if side == 1 else -1.0), z))
    return pts


HULLS = {"scale_base": [_wedge(k) for k in range(4)]}

SOCKETS = {
    "scale": {"deck_size": [2 * (DECK + EX), 2 * DECK], "deck_rest_z": 12.0, "deck_travel": 9.0,
              "footprint": [2 * (BASE_OUT + EX), 2 * BASE_OUT], "junction_y": -(BASE_OUT + 16.0)},
    "gate": {"gate_height": 160.0, "gate_width": 143.0, "max_lift": 135.0, "post_outer": 84.0, "head_top": 340.0, "half_width": 89.5},
    "indicator": {"lens_z": [44.0, 28.0, 12.0], "lens_order": ["red", "amber", "green"], "height": 56.0},
    "control": {"size": [22.0, 46.0, 23.0], "gland_y": -16.0},
    "ram": {"x": -78.5, "y": 39.0, "barrel_top": 152.0, "travel": 135.0},
    "marks": {"corner_arm": 36.0, "trolley": [70.0, 64.0]},
}


# ---------------------------------------------------------------- helpers (native cm)
def _sq(bm, h, z):
    hx = h + EX
    return [bm.verts.new((x * P.U, y * P.U, z * P.U)) for x, y in ((-hx, -h), (hx, -h), (hx, h), (-hx, h))]


def _loft(bm, prof, seg_mats):
    """Concentric rectangular loops (half size along Y, z), bridged. seg_mats[i] is the material of segment i -> i + 1."""
    loops = [_sq(bm, h, z) for h, z in prof]
    for i, m in enumerate(seg_mats):
        a, b = loops[i], loops[i + 1]
        for k in range(4):
            j = (k + 1) % 4
            bm.faces.new((a[k], a[j], b[j], b[k])).material_index = m
    return loops


def _prism_xy(bm, pts, z0, z1, mat=0):
    """A closed (x, y) outline (concave allowed) swept from z0 to z1. Returns both loops."""
    la = [bm.verts.new((x * P.U, y * P.U, z0 * P.U)) for x, y in pts]
    lb = [bm.verts.new((x * P.U, y * P.U, z1 * P.U)) for x, y in pts]
    P.bridge(bm, la, lb, mat)
    P.cap(bm, la[::-1], mat)
    P.cap(bm, lb, mat)
    return la, lb


def _hex(bm, x, y, z0, z1, r, mat):
    """A hexagonal bolt head standing on a face; axis along z."""
    P.cylinder(bm, (x, y, z0), (x, y, z1), r, sides=6, mat=mat)


def _hex_y(bm, x, z, y0, y1, r, mat):
    """A bolt head on a face that looks toward -Y (axis along y)."""
    P.cylinder(bm, (x, y0, z), (x, y1, z), r, sides=6, mat=mat)


# ---------------------------------------------------------------- SM_Pound_Scale_Base
def build_scale_base(coll, mats, name="SM_Pound_Scale_Base"):
    bm = bmesh.new()
    P.bw_layer(bm)
    ST, CH, DK, TR = 0, 1, 2, 3
    prof = [(BASE_OUT, 0.0), (BASE_OUT, BASE_TOE_Z)]
    dz = LIP_Z - BASE_TOE_Z
    dh = BASE_OUT - BASE_RAMP_TOP
    zr = lambda t: BASE_TOE_Z + dz * t
    hr = lambda t: BASE_OUT - dh * t
    d = 0.55 / dh                                         # a rib is 1.1 wide along the slope
    for tc in (0.2, 0.4, 0.6, 0.8):                       # four anti-slip ribs per ramp, 0.4 proud
        prof += [(hr(tc - d), zr(tc - d)), (hr(tc - d), zr(tc - d) + 0.4), (hr(tc + d), zr(tc + d) + 0.4), (hr(tc + d), zr(tc + d))]
    prof += [(BASE_RAMP_TOP, LIP_Z), (WELL, LIP_Z), (WELL, WELL_Z)]
    n = len(prof)
    mm = [ST] * (n - 2) + [CH]                            # the last segment (inner wall) is charcoal
    loops = _loft(bm, prof, mm)
    P.cap(bm, loops[0][::-1], ST)                         # underside
    P.cap(bm, loops[-1], CH)                              # well floor
    P.w_loop(bm, loops[1], 0.4)                           # toe edge
    P.w_loop(bm, loops[n - 3], 0.55)                       # lip outer edge
    P.w_loop(bm, loops[n - 2], 0.55)                       # lip inner edge
    # junction box on the front (-Y), just outside the toe, with its conduit stub
    jy = -(BASE_OUT + 10.0)                               # the box's front face; it overlaps 1.5 into the toe
    P.box(bm, -8.0, 8.0, jy, -(BASE_OUT - 1.5), 0.0, 9.0, mat=DK, w=0.5)
    for sx in (-5.5, 5.5):
        _hex_y(bm, sx, 6.5, jy, jy - 0.8, 1.1, TR)
    P.cylinder(bm, (0.0, jy, 4.5), (0.0, jy - 1.5, 4.5), 3.6, sides=10, mat=TR)
    P.cylinder(bm, (0.0, jy - 1.5, 4.5), (0.0, jy - 6.0, 4.5), 3.0, sides=10, mat=TR)
    return _fin(bm, name, mats, coll, bevel=0.8, segs=2)


# ---------------------------------------------------------------- SM_Pound_Scale_Deck
def build_scale_deck(coll, mats, name="SM_Pound_Scale_Deck"):
    bm = bmesh.new()
    P.bw_layer(bm)
    ST, BO = 0, 1
    # outer wall, top band, inner step: steel. The field cap is bowl steel, recessed 0.6 under the frame.
    prof = [(DECK, -DECK_T), (DECK, 0.0), (DECK - 5.0, 0.0), (DECK - 5.0, -0.6)]
    loops = _loft(bm, prof, [ST, ST, ST])
    P.cap(bm, loops[0][::-1], ST)
    P.cap(bm, loops[-1], BO)
    P.w_loop(bm, loops[1], 0.6)
    P.w_loop(bm, loops[2], 0.3)
    for k in range(9):                                    # anti-slip bars along X
        y = (k - 4) * 12.0
        P.box(bm, -(DECK + EX - 15.0), DECK + EX - 15.0, y - 1.2, y + 1.2, -0.7, -0.2, mat=BO)
    bx, by = DECK + EX - 2.5, DECK - 2.5
    for x, y in ((-bx, -by), (bx, -by), (bx, by), (-bx, by), (0.0, -by), (0.0, by), (-bx, 0.0), (bx, 0.0)):
        _hex(bm, x, y, -1.0, 0.4, 1.4, ST)                # fixing bolts in the frame band
    return _fin(bm, name, mats, coll, bevel=0.8, segs=2)


# ---------------------------------------------------------------- SM_Pound_Sash_Frame
def build_sash_frame(coll, mats, name="SM_Pound_Sash_Frame"):
    bm = bmesh.new()
    P.bw_layer(bm)
    ST, DK, CH, TR = 0, 1, 2, 3
    # guide posts: C channels, the slot facing the opening
    for s in (1.0, -1.0):
        pts = [(72.0, 0.0), (84.0, 0.0), (84.0, -13.0), (72.0, -13.0), (72.0, -8.5), (79.0, -8.5), (79.0, -2.5), (72.0, -2.5)]
        pts = [(s * x, y) for x, y in pts]
        if s < 0:
            pts = pts[::-1]
        la, lb = _prism_xy(bm, pts, 0.0, 312.0, ST)
        P.w_loop(bm, lb, 0.4)
        # floor plate and bolts
        P.box(bm, s * 72.0 - (0.0 if s > 0 else 16.0), s * 72.0 + (16.0 if s > 0 else 0.0), -15.0, 0.0, 0.0, 1.5, mat=ST)
        for by in (-4.0, -10.0):
            _hex(bm, s * 86.0, by, 1.0, 2.5, 1.3, ST)
        # strap plates on the post front, each with two bolts
        for zc in (26.0, 156.0, 296.0):
            P.box(bm, s * 73.0 - (0.0 if s > 0 else 10.0), s * 73.0 + (10.0 if s > 0 else 0.0), -14.0, -12.6, zc - 6.0, zc + 6.0, mat=ST)
            for bx in (75.5, 80.5):
                _hex_y(bm, s * bx, zc, -14.0, -15.0, 1.3, ST)
    # head box (pulley housing) with end plates and sheaves
    P.box(bm, -87.0, 87.0, -18.0, 0.0, 312.0, 340.0, mat=ST, w=0.8)
    for s in (1.0, -1.0):
        P.box(bm, s * 87.0 - (0.0 if s > 0 else 2.5), s * 87.0 + (2.5 if s > 0 else 0.0), -18.5, -0.5, 312.5, 339.5, mat=DK, w=0.3)
        xs = s * 74.0
        P.cylinder(bm, (xs, -18.0, 326.0), (xs, -21.0, 326.0), 9.0, sides=12, mat=CH)
        P.cylinder(bm, (xs, -21.0, 326.0), (xs, -22.4, 326.0), 2.6, sides=8, mat=DK)
    # the counterweight, seen through a tall window in the front of the +x post, and the cable it hangs on
    P.box(bm, 74.6, 81.4, -13.5, -12.7, 168.0, 286.0, mat=CH)            # the window's dark back
    P.box(bm, 75.6, 80.4, -14.1, -13.3, 176.0, 236.0, mat=DK, w=0.3)     # the block
    P.cylinder(bm, (78.0, -13.7, 235.0), (78.0, -13.7, 285.5), 0.6, sides=6, mat=TR)
    # fixed upper grille in the front plane
    yo0, yo1 = -11.9, -9.1
    P.box(bm, -72.0, -68.0, -12.0, -9.0, 150.0, 312.0, mat=ST, w=0.6)
    P.box(bm, 68.0, 72.0, -12.0, -9.0, 150.0, 312.0, mat=ST, w=0.6)
    P.box(bm, -68.5, 68.5, yo0, yo1, 308.0, 312.0, mat=ST, w=0.5)
    P.box(bm, -68.5, 68.5, yo0, yo1, 150.0, 154.0, mat=ST, w=0.5)
    P.box(bm, -68.5, 68.5, -11.8, -9.2, 229.0, 233.0, mat=ST, w=0.5)
    for x in BAR_X:
        P.cylinder(bm, (x, -10.5, 151.5), (x, -10.5, 310.5), 1.1, sides=12, mat=TR)
    return _fin(bm, name, mats, coll, bevel=0.8, segs=1)


# ---------------------------------------------------------------- SM_Pound_Sash_Gate
def build_sash_gate(coll, mats, name="SM_Pound_Sash_Gate"):
    bm = bmesh.new()
    P.bw_layer(bm)
    ST, YL, CH = 0, 1, 2
    P.box(bm, -71.5, 71.5, -7.5, -1.5, 1.0, 8.0, mat=YL, w=0.8)         # stout bottom rail
    P.box(bm, -70.5, 70.5, -7.0, -2.0, 0.0, 2.0, mat=CH)                # rubber strip (overlaps the rail's underside)
    P.box(bm, -71.5, 71.5, -6.0, -3.0, 156.0, 160.0, mat=ST, w=0.5)     # top rail
    for s in (-1.0, 1.0):                                               # side stiles, 3.5 wide
        x0, x1 = (s * 68.0, s * 71.5) if s > 0 else (s * 71.5, s * 68.0)
        P.box(bm, x0, x1, -5.8, -3.2, 7.5, 156.5, mat=ST, w=0.4)
    P.box(bm, -68.5, 68.5, -5.9, -3.1, 80.0, 84.0, mat=ST, w=0.5)      # mid rail
    for x in BAR_X:
        P.cylinder(bm, (x, -4.5, 7.5), (x, -4.5, 156.5), 1.1, sides=12, mat=ST)
    for s in (-1.0, 1.0):                                               # lifting lugs
        P.box(bm, s * 50.0 - 3.0, s * 50.0 + 3.0, -5.5, -3.5, 159.5, 164.0, mat=ST, w=0.4)
        P.cylinder(bm, (s * 50.0, -6.0, 162.0), (s * 50.0, -6.8, 162.0), 1.2, sides=8, mat=CH)   # clevis pin head
    return _fin(bm, name, mats, coll, bevel=0.8, segs=1)


# ================================================================ milestone 2: the service dressing
def _poly_slab(bm, pts, f, d0, d1, mat, bottom=True):
    """A closed 2D outline (u, v), counter-clockwise looking down the +d axis, swept from d0 to d1. f(u, v, d) -> native
    (x, y, z); (u, v, d) must be right-handed. bottom=False leaves the underside open (paint, plates against a wall)."""
    la = [bm.verts.new(tuple(c * P.U for c in f(u, v, d0))) for u, v in pts]
    lb = [bm.verts.new(tuple(c * P.U for c in f(u, v, d1))) for u, v in pts]
    P.bridge(bm, la, lb, mat)
    P.cap(bm, lb, mat)
    if bottom:
        P.cap(bm, la[::-1], mat)
    return la, lb


def _trolley_icon(s=1.0):
    """The service-trolley pictogram, centred on 0, in a 22 x 20 box scaled by s. Returns (rects, discs): rects are
    (u0, u1, v0, v1) that touch but never overlap; discs are (cu, cv, r), drawn as 12-gons standing on a vertex."""
    rects = [
        (-8.0, 11.0, -6.4, -5.2),            # lower shelf
        (-8.0, 11.0, 0.3, 1.5),              # upper shelf
        (-8.0, -6.8, -5.2, 0.3),             # left upright, between the shelves
        (9.8, 11.0, -5.2, 0.3),              # right upright
        (-8.0, -6.8, 1.5, 8.8),              # left upright continues up: the handle
        (-11.0, -6.8, 8.8, 10.0),            # the grip, pointing left
        (-5.8, 1.0, -5.2 + 0.0, -0.7),       # lower load
        (2.0, 8.8, -5.2, -0.7),
        (-5.8, 1.0, 1.5, 6.0),               # upper load
        (2.0, 8.8, 1.5, 6.0),
    ]
    discs = [(-5.5, -8.2, 1.8), (8.5, -8.2, 1.8)]
    return ([tuple(c * s for c in r) for r in rects], [(a * s, b * s, r * s) for a, b, r in discs])


def _icon_slabs(bm, s, f, d0, d1, mat, bottom=True):
    rects, discs = _trolley_icon(s)
    for u0, u1, v0, v1 in rects:
        _poly_slab(bm, [(u0, v0), (u1, v0), (u1, v1), (u0, v1)], f, d0, d1, mat, bottom)
    for cu, cv, r in discs:
        _poly_slab(bm, [(cu + r * math.cos(math.radians(90.0 + 30.0 * k)), cv + r * math.sin(math.radians(90.0 + 30.0 * k))) for k in range(12)],
                   f, d0, d1, mat, bottom)


def _ring_y(bm, cx, cz, y, r, n):
    """A circle of n verts in the plane y, counter-clockwise seen from the front (-Y)."""
    return [bm.verts.new(((cx + r * math.cos(2.0 * math.pi * k / n)) * P.U, y * P.U, (cz + r * math.sin(2.0 * math.pi * k / n)) * P.U)) for k in range(n)]


def _dome_y(bm, cx, cz, y0, r, h, n, mat, rad_fracs=(1.0, 0.8, 0.5)):
    """A shallow spherical cap standing on the plane y0 and bulging toward -Y by h. No back face."""
    R = (r * r + h * h) / (2.0 * h)
    rings = []
    for fr in rad_fracs:
        rr = r * fr
        rings.append(_ring_y(bm, cx, cz, y0 - (math.sqrt(R * R - rr * rr) - (R - h)), rr, n))
    pole = bm.verts.new((cx * P.U, (y0 - h) * P.U, cz * P.U))
    for a, b in zip(rings, rings[1:]):
        P.bridge(bm, a, b, mat)
    last = rings[-1]
    for k in range(n):
        f = bm.faces.new((last[k], last[(k + 1) % n], pole))
        f.material_index = mat


def _hood_y(bm, cx, cz, y_back, y_front_end, y_front_top, r_in, r_out, n, mat):
    """A half-ring visor over the upper half (angles 0 .. 180), straight at the ends and longest at the top."""
    ob, of, ib, if_ = [], [], [], []
    for k in range(n + 1):
        th = math.pi * k / n
        c, sn = math.cos(th), math.sin(th)
        yf = y_front_end + (y_front_top - y_front_end) * sn
        for lst, rr, y in ((ob, r_out, y_back), (of, r_out, yf), (ib, r_in, y_back), (if_, r_in, yf)):
            lst.append(bm.verts.new(((cx + rr * c) * P.U, y * P.U, (cz + rr * sn) * P.U)))
    for k in range(n):
        for q in ((ob[k], ob[k + 1], of[k + 1], of[k]), (of[k], of[k + 1], if_[k + 1], if_[k]), (ib[k + 1], ib[k], if_[k], if_[k + 1])):
            bm.faces.new(q).material_index = mat
    bm.faces.new((ob[0], of[0], if_[0], ib[0])).material_index = mat
    bm.faces.new((ib[n], if_[n], of[n], ob[n])).material_index = mat


def _bezel_y(bm, cx, cz, y0, y1, r_out, r_in, n, mat):
    """An annulus (bezel) between y0 (back, on the housing) and y1 (front), open at the back."""
    ro0, ro1 = _ring_y(bm, cx, cz, y0, r_out, n), _ring_y(bm, cx, cz, y1, r_out, n)
    ri0, ri1 = _ring_y(bm, cx, cz, y0, r_in, n), _ring_y(bm, cx, cz, y1, r_in, n)
    P.bridge(bm, ro0, ro1, mat)
    for k in range(n):
        j = (k + 1) % n
        bm.faces.new((ro1[k], ro1[j], ri1[j], ri1[k])).material_index = mat
        bm.faces.new((ri1[j], ri1[k], ri0[k], ri0[j])).material_index = mat


# ---------------------------------------------------------------- SM_Pound_Indicator_Stack
def build_indicator_stack(coll, mats, name="SM_Pound_Indicator_Stack"):
    bm = bmesh.new()
    P.bw_layer(bm)
    DK, ST, CH = 0, 1, 2
    LENS = {44.0: 3, 28.0: 4, 12.0: 5}                       # z -> slot (red / amber / green)
    P.box(bm, -10.0, 10.0, -1.0, 0.0, -2.0, 58.0, mat=DK, w=0.25)          # back plate
    for sx in (-9.0, 9.0):
        for sz in (-1.0, 57.0):
            _hex_y(bm, sx, sz, -0.8, -1.6, 0.7, ST)
    P.box(bm, -8.0, 8.0, -9.0, -0.5, 0.0, 56.0, mat=CH, w=0.6)             # housing
    for z, slot in LENS.items():
        _dome_y(bm, 0.0, z, -9.0, 4.75, 2.5, 16, slot)
        _bezel_y(bm, 0.0, z, -9.0, -10.2, 5.6, 4.6, 16, ST)
        _hood_y(bm, 0.0, z, -8.5, -11.5, -13.5, 5.75, 6.5, 8, CH)
    P.cylinder(bm, (0.0, -5.0, 55.5), (0.0, -5.0, 60.0), 2.2, sides=12, mat=ST)   # cable gland
    P.cylinder(bm, (0.0, -5.0, 55.5), (0.0, -5.0, 58.0), 3.0, sides=6, mat=ST)    # its nut
    return _fin(bm, name, mats, coll, bevel=1.0, segs=2)


# ---------------------------------------------------------------- SM_Pound_Control_Housing
def build_control_housing(coll, mats, name="SM_Pound_Control_Housing"):
    bm = bmesh.new()
    P.bw_layer(bm)
    WH, IN, ST, CH = 0, 1, 2, 3
    P.box(bm, -11.0, 11.0, -23.0, 0.0, 0.0, 46.0, mat=WH, w=0.7)                     # body
    P.box(bm, -9.0, 9.0, -23.8, -22.5, 3.0, 43.0, mat=IN, w=0.3)                    # door panel, proud
    for zc in (10.0, 36.0):                                                          # hinges on the left edge
        P.box(bm, -9.6, -5.5, -24.5, -23.8, zc - 3.5, zc + 3.5, mat=ST)
        P.cylinder(bm, (-9.8, -23.7, zc - 4.0), (-9.8, -23.7, zc + 4.0), 0.9, sides=8, mat=ST)
    P.cylinder(bm, (7.0, -23.4, 23.0), (7.0, -24.6, 23.0), 1.8, sides=10, mat=ST)    # quarter-turn latch
    P.box(bm, 4.0, 8.8, -25.5, -24.5, 22.1, 23.9, mat=ST)
    for sx in (-10.0, 10.0):                                                         # corner bolts
        for sz in (1.5, 44.5):
            _hex_y(bm, sx, sz, -22.8, -23.7, 0.7, ST)
    P.box(bm, -6.0, 6.0, -1.2, 0.0, 45.5, 51.0, mat=ST)                       # mounting ears
    P.box(bm, -6.0, 6.0, -1.2, 0.0, -5.0, 0.5, mat=ST)
    _hex_y(bm, 0.0, 48.5, -1.2, -2.0, 0.9, ST)
    _hex_y(bm, 0.0, -2.5, -1.2, -2.0, 0.9, ST)
    # gland collar where the pipe (radius 4.5) comes in from below: a ring, open at the bottom
    cx, cy, n = 0.0, -16.0, 12
    ang = [2.0 * math.pi * k / n for k in range(n)]
    ring = lambda r, z: [bm.verts.new(((cx + r * math.cos(a)) * P.U, (cy + r * math.sin(a)) * P.U, z * P.U)) for a in ang]
    ro0, ro1, ri0, ri1 = ring(6.5, -3.5), ring(6.5, 0.5), ring(4.7, -3.5), ring(4.7, 0.5)
    P.bridge(bm, ro0, ro1, CH)
    for k in range(n):
        j = (k + 1) % n
        bm.faces.new((ro0[j], ro0[k], ri0[k], ri0[j])).material_index = CH
        bm.faces.new((ri0[k], ri0[j], ri1[j], ri1[k])).material_index = CH
    return _fin(bm, name, mats, coll, bevel=1.0, segs=1)


# ---------------------------------------------------------------- SM_Pound_Sign_Trolley
def build_sign_trolley(coll, mats, name="SM_Pound_Sign_Trolley"):
    bm = bmesh.new()
    P.bw_layer(bm)
    WH, CH, ST = 0, 1, 2
    f = lambda u, v, d: (u, -d, v)                      # (u, v, d) right-handed: d runs toward -Y, out of the wall
    _, lb = _poly_slab(bm, P.rrect(30.0, 30.0, 2.5, segs=3), f, 0.0, 1.2, WH, bottom=False)
    P.w_loop(bm, lb, 0.4)
    po, pi_ = P.rrect(26.0, 26.0, 1.2, segs=3), P.rrect(24.4, 24.4, 0.4, segs=3)       # the inset border line
    n = len(po)
    oa = [bm.verts.new(tuple(c * P.U for c in f(u, v, 1.2))) for u, v in po]
    ob = [bm.verts.new(tuple(c * P.U for c in f(u, v, 1.35))) for u, v in po]
    ia = [bm.verts.new(tuple(c * P.U for c in f(u, v, 1.2))) for u, v in pi_]
    ib = [bm.verts.new(tuple(c * P.U for c in f(u, v, 1.35))) for u, v in pi_]
    P.bridge(bm, oa, ob, CH)
    for k in range(n):
        j = (k + 1) % n
        bm.faces.new((ob[k], ob[j], ib[j], ib[k])).material_index = CH
        bm.faces.new((ib[j], ib[k], ia[k], ia[j])).material_index = CH
    _icon_slabs(bm, 1.0, f, 1.2, 1.45, CH, bottom=False)
    for sx in (-14.0, 14.0):
        for sz in (-14.0, 14.0):
            _hex_y(bm, sx, sz, -1.1, -1.8, 0.75, ST)
    return _fin(bm, name, mats, coll, bevel=0.8, segs=2)


# ---------------------------------------------------------------- floor marks
def build_floormark_trolley(coll, mats, name="SM_Pound_FloorMark_Trolley"):
    bm = bmesh.new()
    P.bw_layer(bm)
    _icon_slabs(bm, 70.0 / 22.0, lambda u, v, d: (u, v, d), 0.15, 0.35, 0, bottom=False)
    return _fin(bm, name, mats, coll, bevel=None)


def build_floormark_corner(coll, mats, name="SM_Pound_FloorMark_Corner"):
    bm = bmesh.new()
    P.bw_layer(bm)
    _poly_slab(bm, [(0.0, 0.0), (36.0, 0.0), (36.0, 6.0), (6.0, 6.0), (6.0, 36.0), (0.0, 36.0)],
               lambda u, v, d: (u, v, d), 0.15, 0.35, 0, bottom=False)
    return _fin(bm, name, mats, coll, bevel=None)


# ---------------------------------------------------------------- the hydraulic ram
RAM_X, RAM_Y = -78.5, 39.0


def build_ram_barrel(coll, mats, name="SM_Pound_Ram_Barrel"):
    bm = bmesh.new()
    P.bw_layer(bm)
    ST, CH, TR = 0, 1, 2
    P.cylinder(bm, (RAM_X, RAM_Y, 8.0), (RAM_X, RAM_Y, 149.0), 5.0, sides=12, mat=ST)           # barrel (the caps cover its ends)
    P.cylinder(bm, (RAM_X, RAM_Y, 3.6), (RAM_X, RAM_Y, 11.0), 6.0, sides=12, mat=CH, w_ends=0.4)   # base cap
    P.cylinder(bm, (RAM_X, RAM_Y, 145.0), (RAM_X, RAM_Y, 152.0), 6.0, sides=12, mat=CH)               # head gland
    P.cylinder(bm, (RAM_X, RAM_Y, 151.5), (RAM_X, RAM_Y, 153.5), 3.4, sides=12, mat=CH)            # wiper ring
    P.box(bm, -86.0, -71.0, 31.0, 47.0, 0.0, 4.0, mat=CH, w=0.5)                                   # floor foot plate
    for by in (32.0, 46.0):
        _hex(bm, RAM_X, by, 3.8, 5.0, 0.8, ST)
    for zc in (40.0, 118.0):                                                                       # saddle brackets
        P.cylinder(bm, (RAM_X, RAM_Y, zc - 3.0), (RAM_X, RAM_Y, zc + 3.0), 6.2, sides=12, mat=CH)
        P.box(bm, -84.0, -73.0, 29.8, 31.4, zc - 5.0, zc + 5.0, mat=CH)                     # foot plate on the wall
        P.box(bm, -81.0, -76.0, 31.0, 33.5, zc - 3.0, zc + 3.0, mat=CH)                     # web to the band
        for bx in (-82.5, -74.5):
            _hex_y(bm, bx, zc, 31.4, 32.2, 0.9, ST)
    P.cylinder(bm, (RAM_X, 35.5, 22.0), (RAM_X, 33.0, 22.0), 2.6, sides=6, mat=TR)                 # port boss
    P.cylinder(bm, (RAM_X, 33.2, 22.0), (RAM_X, 29.9, 22.0), 1.6, sides=8, mat=TR)                 # pipe stub to the wall
    P.cylinder(bm, (RAM_X, 32.5, 22.0), (RAM_X, 31.5, 22.0), 2.3, sides=8, mat=TR)                 # its collar
    return _fin(bm, name, mats, coll, bevel=0.8, segs=1)


def build_ram_rod(coll, mats, name="SM_Pound_Ram_Rod"):
    bm = bmesh.new()
    P.bw_layer(bm)
    BO, CH, ST = 0, 1, 2
    P.cylinder(bm, (RAM_X, RAM_Y, 8.0), (RAM_X, RAM_Y, 156.0), 2.3, sides=12, mat=BO)
    P.box(bm, -81.5, -75.5, 36.0, 42.0, 155.0, 165.0, mat=CH, w=0.4)                   # clevis
    P.cylinder(bm, (-82.3, RAM_Y, 161.0), (-74.7, RAM_Y, 161.0), 1.3, sides=8, mat=ST)  # its pin
    la, lb = _poly_slab(bm, [(-77.0, 38.0), (-66.0, 38.0), (-66.0, -6.0), (-62.0, -6.0), (-62.0, 42.0), (-77.0, 42.0)],
                        lambda u, v, d: (u, v, d), 160.0, 163.5, CH)                    # the lift arm: out, then along -Y
    P.w_loop(bm, lb, 0.3)
    P.box(bm, -66.0, -62.0, -7.5, -5.5, 156.0, 162.0, mat=CH, w=0.3)                    # tab bolted to the leaf's top rail
    for bx in (-64.8, -63.2):                                                           # two bolts, facing -Y
        _hex_y(bm, bx, 158.0, -7.45, -7.95, 0.5, ST)
    return _fin(bm, name, mats, coll, bevel=0.8, segs=1)


# ---------------------------------------------------------------- all
def build_all(coll, M):
    def mm(key):
        return [M[k] for k in MATS[key]]
    return {
        "scale_base": build_scale_base(coll, mm("scale_base")),
        "scale_deck": build_scale_deck(coll, mm("scale_deck")),
        "sash_frame": build_sash_frame(coll, mm("sash_frame")),
        "sash_gate": build_sash_gate(coll, mm("sash_gate")),
        "indicator_stack": build_indicator_stack(coll, mm("indicator_stack")),
        "control_housing": build_control_housing(coll, mm("control_housing")),
        "sign_trolley": build_sign_trolley(coll, mm("sign_trolley")),
        "floormark_trolley": build_floormark_trolley(coll, mm("floormark_trolley")),
        "floormark_corner": build_floormark_corner(coll, mm("floormark_corner")),
        "ram_barrel": build_ram_barrel(coll, mm("ram_barrel")),
        "ram_rod": build_ram_rod(coll, mm("ram_rod")),
    }


def _hull_obj(coll, name, pts):
    bm = bmesh.new()
    vs = [bm.verts.new((x * P.CM, y * P.CM, z * P.CM)) for x, y, z in pts]
    res = bmesh.ops.convex_hull(bm, input=vs, use_existing_faces=False)
    extra = res.get("geom_interior", []) + res.get("geom_unused", [])
    if extra:
        bmesh.ops.delete(bm, geom=extra, context='VERTS')
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name, me)
    ob.display_type = 'WIRE'
    ob.hide_render = True
    coll.objects.link(ob)
    return ob


def build_collision(coll, assets):
    out = {}
    for k, boxes in COLLISION.items():
        if k in assets:
            out[k] = list(P.ucx_boxes(coll, assets[k].name, [tuple(v * N for v in bx) for bx in boxes]))
    for k, hulls in HULLS.items():
        if k in assets:
            out.setdefault(k, [])
            for i, pts in enumerate(hulls):
                out[k].append(_hull_obj(coll, "UCX_%s_%02d" % (assets[k].name, i), pts))
    return out
