"""The pound's cat kennel - first quality benchmark of the kit.

One module is 150 x 130 x 140 uu (a real 75 x 65 x 70 cm cage at the 2x world
scale). Stacked on a 30 plinth with a 10 cap, standing surfaces land on
40 / 170 / 300 / 430 - the heights the cat's jump bands already reach.

Module frame of reference while building: X right, Z up, front face at y = 0,
depth running to +y. Finished assets are shifted so the origin is the
bottom-back-centre (wall pieces rule); the door's origin is its hinge axis.
"""
import math

import bmesh
from mathutils import Vector

from . import prims as P
from .prims import U

SQ = 2.0 - math.sqrt(2.0)

# ---- module ---------------------------------------------------------------
W, H, DEPTH = 150.0, 130.0, 140.0
CH = 9.0                 # 45-degree cut along the module's long edges (the diamond where four modules meet)
RAIL = 16.0              # face-frame width, all four sides (about 11% of the module, as in the reference)
BAND = 6.0               # recessed band round the opening - the door closes into it
STEP = 3.6               # depth of that recess
FRAME_D = 12.0           # face-frame depth (the opening's tunnel)
WALL = 6.0
FLOOR = 10.0             # interior floor above the module base; tray lip = RAIL - FLOOR = 6 (step limit is 10)
OPEN_W, OPEN_H, OPEN_CH = W - 2 * RAIL, H - 2 * RAIL, 13.0
PLINTH_H, CAP_H = 30.0, 10.0

# ---- door (overlay leaf that nests in the recess) ---------------------------
DOOR_GAP, DOOR_T, DOOR_BAR = 0.7, 5.0, 8.5
BAR_R = 1.5
DOOR_W = OPEN_W + 2 * BAND - 2 * DOOR_GAP
DOOR_H = OPEN_H + 2 * BAND - 2 * DOOR_GAP
DOOR_Z0 = RAIL - BAND + DOOR_GAP
DOOR_CH = P.grow_chamfer(OPEN_CH, BAND) - DOOR_GAP * SQ
DOOR_YB = STEP - 0.4                  # back face of the leaf (front-relative y)
DOOR_YF = DOOR_YB - DOOR_T            # front face - stands 1.9 proud of the frame
N_BARS = 8
HINGE_R = 2.1
HINGE_HALF = 8.0                      # half the barrel's length
HINGE = Vector((DOOR_W / 2.0 + 0.3 + HINGE_R, -2.4, DOOR_Z0))    # hinge axis, front-relative
HINGE_FRACS = (0.27, 0.73)            # clear of the leaf's corner cuts
LATCH_Z = DOOR_Z0 + DOOR_BAR + 0.42 * (DOOR_H - 2 * DOOR_BAR)

# ---- default dressing positions inside a module (front-relative, uu) --------
BED_POS = Vector((-19.0, 95.0, FLOOR))
BOWL_POS = Vector((48.0, 36.0, FLOOR))

# ---- junction filler (the diamond where four modules meet) -------------------
JUNC_RECESS = 2.5        # its face sits this far behind the modules' front faces
JUNC_PAD = 1.1           # the raised key in the middle stands this far proud of that face
JUNC_INSET = 2.4         # margin between the key and the modules' cut faces
JUNC_DEPTH = 22.0        # how far the plug runs back into the gap
JUNC_BURY = 0.6          # overlap into the neighbours' cut faces: no slit of light round it

# ---- simple collision, in each mesh's own space (uu): x0, x1, y0, y1, z0, z1 ----
_FY = -DEPTH             # the module's front face
_CAV_TOP = H - WALL      # cavity ceiling
_HX = HINGE.x
COLLISION = {
    "shell": [
        (-W / 2, W / 2, _FY, 0.0, 0.0, FLOOR),                               # floor slab
        (-W / 2, W / 2, _FY, _FY + FRAME_D, 0.0, RAIL),                      # sill (the tray lip)
        (-W / 2, W / 2, _FY, 0.0, _CAV_TOP, H),                              # ceiling slab
        (-W / 2, W / 2, _FY, _FY + FRAME_D, RAIL + OPEN_H, H),               # header
        (-W / 2, -W / 2 + WALL, _FY, 0.0, 0.0, H),                           # left wall
        (W / 2 - WALL, W / 2, _FY, 0.0, 0.0, H),                             # right wall
        (-W / 2, -W / 2 + RAIL, _FY, _FY + FRAME_D, 0.0, H),                 # left jamb
        (W / 2 - RAIL, W / 2, _FY, _FY + FRAME_D, 0.0, H),                   # right jamb
        (-W / 2, W / 2, -WALL, 0.0, 0.0, H),                                 # back
    ],
    # the leaf as one slab; the review map tells it to ignore the camera (you can see through bars)
    "door": [(-_HX - DOOR_W / 2, -_HX + DOOR_W / 2, DOOR_YF - HINGE.y, DOOR_YB - HINGE.y, 0.0, DOOR_H)],
    # The CLOSED door: the same leaf plus an unseen plug that fills the kennel behind the bars.
    # Why (2026-12-15, played by script 3 of 3): the cat's ledge grab looks for a floor 18 past the face it
    # hit and only tests the landing pose, so a 5-thick leaf with a floor behind it let the cat grab its way
    # INTO a closed kennel. A door that is placed closed uses this mesh; a door that stands open, or will
    # move, uses the plain one (a plug that swung out with the leaf would be an unseen wall in the room).
    "door_closed": [
        (-_HX - DOOR_W / 2, -_HX + DOOR_W / 2, DOOR_YF - HINGE.y, DOOR_YB - HINGE.y, 0.0, DOOR_H),
        (-W / 2 + WALL - _HX, W / 2 - WALL - _HX, DOOR_YB - HINGE.y, (DEPTH - WALL) - HINGE.y, FLOOR - DOOR_Z0, _CAV_TOP - DOOR_Z0),
    ],
    "plinth1": [(-W / 2, W / 2, _FY - 2.0, 0.0, 0.0, PLINTH_H)],
    "plinth2": [(-W, W, _FY - 2.0, 0.0, 0.0, PLINTH_H)],
    "cap1": [(-W / 2 - 3.0, W / 2 + 3.0, _FY - 4.0, 0.0, 0.0, CAP_H)],
    "cap2": [(-W - 3.0, W + 3.0, _FY - 4.0, 0.0, 0.0, CAP_H)],
    # the pad only, 8 high (under the 10 step limit): the cat walks onto the bed and sinks 4 into it.
    # No collision on the bolster or the junction fillers.
    "bed": [(-31.4, 31.4, -32.0, 19.0, 0.0, 8.0)],
    # The bowl is a loose prop (2026-12-21): the engine's generated shape for it had no working collision, so no cat
    # could take, swat or push one. Wider than the foot, inside the rim: stable, and it does not catch on a neighbour.
    "bowl": [(-14.5, 14.5, -14.5, 14.5, 0.0, 12.5)],
}


def _yf(d):
    """front-relative depth -> final y (origin at the module's back)."""
    return d - DEPTH


def _screw(bm, x, y_face, z, mat):
    P.cylinder(bm, (x, y_face + 0.05, z), (x, y_face - 0.35, z), 0.6, sides=8, mat=mat)


# --------------------------------------------------------------------------
def build_shell(coll, mats, name="SM_Pound_Kennel_Shell"):
    """Moulded shell + face frame as ONE welded surface. mats = [white, interior, steel, charcoal]."""
    bm = bmesh.new()
    band_oct = P.octagon(OPEN_W + 2 * BAND, OPEN_H + 2 * BAND, P.grow_chamfer(OPEN_CH, BAND), z0=RAIL - BAND)
    open_oct = P.octagon(OPEN_W, OPEN_H, OPEN_CH, z0=RAIL)
    cav_oct = P.octagon(W - 2 * WALL, H - WALL - FLOOR, 12.0, 2.0, z0=FLOOR)
    out_oct = P.octagon(W, H, CH)

    A = P.add_loop(bm, out_oct, _yf(0))               # outer edge of the face
    B = P.add_loop(bm, band_oct, _yf(0))              # where the proud band ends
    B2 = P.add_loop(bm, band_oct, _yf(STEP))          # bottom of the step
    C = P.add_loop(bm, open_oct, _yf(STEP))           # edge of the opening
    C2 = P.add_loop(bm, open_oct, _yf(FRAME_D))       # back of the opening tunnel
    E = P.add_loop(bm, cav_oct, _yf(FRAME_D))         # cavity, front
    F = P.add_loop(bm, cav_oct, _yf(DEPTH - WALL))    # cavity, back
    G = P.add_loop(bm, out_oct, _yf(DEPTH))           # outer back

    P.bridge(bm, A, B, 0)
    P.bridge(bm, B, B2, 0)
    P.bridge(bm, B2, C, 0)
    P.bridge(bm, C, C2, 0)
    P.bridge(bm, C2, E, 1)
    P.bridge(bm, E, F, 1)
    P.cap(bm, F, 1)
    P.bridge(bm, A, G, 0)
    P.cap(bm, G, 0)

    # bevel weights - 1.0 stands for the 3 uu radius (kit standard M)
    P.w_loop(bm, A, 1.0)              # front perimeter
    P.w_rungs(bm, A, G, 1.0)          # the eight long edges of the module
    P.w_loop(bm, G, 1.0 / 3.0)
    P.w_loop(bm, B, 0.36)
    P.w_loop(bm, B2, 0.36)
    P.w_loop(bm, C, 0.4)
    P.w_loop(bm, C2, 0.27)
    P.w_rungs(bm, C, C2, 0.27)

    # frame-side hardware: two hinge leaves on the right (dark), the latch keeper on the left (steel)
    hx0, hx1 = HINGE.x - 0.2, W / 2.0 - 3.3
    for frac in HINGE_FRACS:
        zc = DOOR_Z0 + DOOR_H * frac
        P.box(bm, hx0, hx1, _yf(-1.1), _yf(0.3), zc - HINGE_HALF, zc + HINGE_HALF, 3, w=0.12)
        for dz in (-4.9, 4.9):
            _screw(bm, (hx0 + hx1) / 2.0 + 1.1, _yf(-1.1), zc + dz, 2)
    kx0, kx1 = -(W / 2.0 - 3.3), -(DOOR_W / 2.0 + 0.9)
    P.box(bm, kx0, kx1, _yf(-0.9), _yf(0.3), LATCH_Z - 7.0, LATCH_Z + 7.0, 2, w=0.1)
    P.box(bm, kx0 + 1.2, kx1 - 1.0, _yf(-2.7), _yf(-0.6), LATCH_Z - 2.4, LATCH_Z + 2.4, 2, w=0.12)
    for dz in (-4.9, 4.9):
        _screw(bm, (kx0 + kx1) / 2.0, _yf(-0.9), LATCH_Z + dz, 2)

    return P.to_object(bm, name, mats, coll, bevel=3.0, segs=3)


# --------------------------------------------------------------------------
def build_door(coll, mats, name="SM_Pound_Kennel_Door"):
    """Barred leaf. Origin = hinge axis at the leaf's bottom. mats = [charcoal, steel]."""
    bm = bmesh.new()
    outer = P.fillet_loop(P.octagon(DOOR_W, DOOR_H, DOOR_CH, z0=DOOR_Z0), 6.5, 4)
    in_w, in_h = DOOR_W - 2 * DOOR_BAR, DOOR_H - 2 * DOOR_BAR
    inner = P.fillet_loop(P.octagon(in_w, in_h, DOOR_CH - DOOR_BAR * SQ, z0=DOOR_Z0 + DOOR_BAR), 3.0, 4)

    OF, IF = P.add_loop(bm, outer, DOOR_YF), P.add_loop(bm, inner, DOOR_YF)
    OB, IB = P.add_loop(bm, outer, DOOR_YB), P.add_loop(bm, inner, DOOR_YB)
    P.bridge(bm, OF, IF, 0)
    P.bridge(bm, IB, OB, 0)
    P.bridge(bm, OB, OF, 0)
    P.bridge(bm, IF, IB, 0)
    for lp in (OF, IF, OB, IB):
        P.w_loop(bm, lp, 0.9)

    ymid = (DOOR_YF + DOOR_YB) / 2.0
    z_in0, z_in1 = DOOR_Z0 + DOOR_BAR, DOOR_Z0 + DOOR_H - DOOR_BAR
    for k in range(1, N_BARS + 1):
        x = -in_w / 2.0 + in_w * k / (N_BARS + 1)
        P.cylinder(bm, (x, ymid, z_in0 - 1.2), (x, ymid, z_in1 + 1.2), BAR_R, sides=12, mat=0)
    P.box(bm, -in_w / 2.0 - 1.2, in_w / 2.0 + 1.2, ymid - 1.2, ymid + 1.2, LATCH_Z - 1.9, LATCH_Z + 1.9, 0, w=0.5)

    # hinges: barrel + strap on the leaf (the matching leaf is on the shell) - dark, as in the reference
    for frac in HINGE_FRACS:
        zc = DOOR_Z0 + DOOR_H * frac
        P.cylinder(bm, (HINGE.x, HINGE.y, zc - HINGE_HALF), (HINGE.x, HINGE.y, zc + HINGE_HALF), HINGE_R, sides=12, mat=0, w_ends=0.3)
        P.cylinder(bm, (HINGE.x, HINGE.y, zc - HINGE_HALF - 0.9), (HINGE.x, HINGE.y, zc + HINGE_HALF + 0.9), 1.05, sides=8, mat=1)
        sx0, sx1 = DOOR_W / 2.0 - 13.5, DOOR_W / 2.0 + 0.9
        P.box(bm, sx0, sx1, DOOR_YF - 1.1, DOOR_YF + 0.2, zc - 6.0, zc + 6.0, 0, w=0.3)
        for dx in (3.2, 8.4):
            _screw(bm, sx0 + dx, DOOR_YF - 1.1, zc, 1)

    # latch on the free edge: body, lever that reaches over the keeper, thumb knob
    lx = -DOOR_W / 2.0
    P.box(bm, lx + 0.2, lx + 8.0, DOOR_YF - 2.4, DOOR_YF + 0.2, LATCH_Z - 6.0, LATCH_Z + 6.0, 1, w=0.6)
    P.box(bm, lx - 2.6, lx + 6.2, DOOR_YF - 3.9, DOOR_YF - 2.2, LATCH_Z - 1.6, LATCH_Z + 1.6, 1, w=0.5)
    P.cylinder(bm, (lx + 4.2, DOOR_YF - 3.7, LATCH_Z), (lx + 4.2, DOOR_YF - 5.4, LATCH_Z), 1.4, sides=12, mat=1, w_ends=0.3)

    bmesh.ops.translate(bm, vec=-HINGE * U, verts=bm.verts[:])
    return P.to_object(bm, name, mats, coll, bevel=1.0, segs=2)


# --------------------------------------------------------------------------
def build_plinth(coll, mats, n=1, name=None):
    """Dark base, n modules wide, 2 uu proud at the front. mats = [dark]."""
    bm = bmesh.new()
    hw = W * n / 2.0
    vs = P.box(bm, -hw, hw, _yf(-2.0), 0.0, 0.0, PLINTH_H, 0)
    top = lambda m, d: m.z > PLINTH_H - 0.1 and (m.y < _yf(-1.9) or abs(abs(m.x) - hw) < 0.1)
    P.w_where(bm, vs, top, 0.7)
    P.w_where(bm, vs, lambda m, d: abs(d.z) > 0.9 and m.y < _yf(-1.9), 0.35)
    return P.to_object(bm, name or f"SM_Pound_Kennel_Plinth_{n}", mats, coll, bevel=3.0, segs=3)


def build_cap(coll, mats, n=1, name=None):
    """Rounded top cap, n modules wide, overhanging 3 at the sides and 4 at the front."""
    bm = bmesh.new()
    hw = W * n / 2.0 + 3.0
    vs = P.box(bm, -hw, hw, _yf(-4.0), 0.0, 0.0, CAP_H, 0)
    edge = lambda m, d: m.y < _yf(-3.9) or abs(abs(m.x) - hw) < 0.1
    P.w_where(bm, vs, lambda m, d: m.z > CAP_H - 0.1 and edge(m, d), 1.0)
    P.w_where(bm, vs, lambda m, d: m.z < 0.1 and edge(m, d), 0.25)
    P.w_where(bm, vs, lambda m, d: abs(d.z) > 0.9 and m.y < _yf(-3.9), 0.6)
    return P.to_object(bm, name or f"SM_Pound_Kennel_Cap_{n}", mats, coll, bevel=4.5, segs=4)


# --------------------------------------------------------------------------
def _bolster_profile(hw, h):
    """Upright sides and a half-round top. 9 points, (side offset, z)."""
    pts = [(-hw, 0.0), (-hw, max(h - hw, 0.1))]
    for k in range(1, 6):
        t = math.radians(30.0 * k)
        pts.append((-hw * math.cos(t), max(h - hw, 0.1) + hw * math.sin(t)))
    pts += [(hw, max(h - hw, 0.1)), (hw, 0.0)]
    return pts


def build_bed(coll, mats, name="SM_Pound_Bed_A"):
    """Bolster bed: a U-shaped rolled rim round a flat pad. Origin = bottom centre."""
    bm = bmesh.new()
    P.rounded_box(bm, -31.4, 31.4, -32.0, 19.0, 0.0, 12.0, r=3.8, segs=3)

    xs, yb, yfr, rc, hw = 38.5, 26.0, -23.0, 12.0, 8.0
    pts = [Vector((-xs, y)) for y in (yfr, -11.0, 2.0, yb - rc)]
    for k in range(1, 6):
        t = math.radians(180.0 - 18.0 * k)
        pts.append(Vector((-xs + rc + rc * math.cos(t), yb - rc + rc * math.sin(t))))
    pts.append(Vector((0.0, yb)))
    for k in range(0, 6):
        t = math.radians(90.0 - 18.0 * k)
        pts.append(Vector((xs - rc + rc * math.cos(t), yb - rc + rc * math.sin(t))))
    pts += [Vector((xs, y)) for y in (2.0, -11.0, yfr)]

    def height(p):
        return 25.0 + 13.0 * min(max((p.y - yfr) / 30.0, 0.0), 1.0)

    specs = []
    n = len(pts)
    for i, p in enumerate(pts):
        tan = (pts[min(i + 1, n - 1)] - pts[max(i - 1, 0)]).normalized()
        specs.append((p, Vector((-tan.y, tan.x)), 1.0, tan))
    nose = ((1.9, 0.92), (3.9, 0.72), (5.3, 0.42))
    p0, s0, _, t0 = specs[0]
    p1, s1, _, t1 = specs[-1]
    head = [(p0 - t0 * d, s0, q, t0) for d, q in reversed(nose)]
    tail = [(p1 + t1 * d, s1, q, t1) for d, q in nose]
    rings = []
    for p, side, q, _ in head + specs + tail:
        h = height(p) * q
        rings.append([bm.verts.new(((p.x + side.x * s) * U, (p.y + side.y * s) * U, z * U))
                      for s, z in _bolster_profile(hw * q, h)])
    for a, b in zip(rings, rings[1:]):
        P.bridge(bm, a, b, 0)
    P.cap(bm, rings[0], 0)
    P.cap(bm, rings[-1], 0)
    return P.to_object(bm, name, mats, coll, bevel=None, sharp_deg=50.0)


def build_bowl(coll, mats, name="SM_Pound_Bowl_A"):
    """Tapered steel bowl with a rolled rim. Origin = bottom centre."""
    bm = bmesh.new()
    prof = [(0, 0), (12.0, 0), (13.2, 0.8), (16.6, 10.6), (17.6, 11.2), (17.6, 12.0), (17.0, 12.5),
            (16.0, 12.5), (15.4, 11.9), (12.6, 2.6), (11.4, 1.9), (0, 1.9)]
    P.lathe(bm, prof, steps=24)
    return P.to_object(bm, name, mats, coll, bevel=None, sharp_deg=40.0)


# --------------------------------------------------------------------------
def build_junction(coll, mats, half=False, name=None):
    """Filler for the diamond where modules meet: a recessed plug with a raised key.

    Origin = the junction line (where the modules' corners would touch) at the back plane.
    half=True is the upper half only, apex up - the notch above the plinth. Turned over
    (180 degrees about the depth axis) it fills the notch under the cap.
    """
    bm = bmesh.new()
    c = CH + JUNC_BURY
    k = CH - JUNC_INSET * math.sqrt(2.0)                  # the key's half-diagonal
    if half:
        outer = [(-c, -JUNC_BURY), (c, -JUNC_BURY), (0.0, c)]
        key = [(-(k - JUNC_INSET), JUNC_INSET), (k - JUNC_INSET, JUNC_INSET), (0.0, k)]
    else:
        outer = [(0.0, -c), (c, 0.0), (0.0, c), (-c, 0.0)]
        key = [(0.0, -k), (k, 0.0), (0.0, k), (-k, 0.0)]
    face = P.add_loop(bm, outer, _yf(JUNC_RECESS))
    key0 = P.add_loop(bm, key, _yf(JUNC_RECESS))
    key1 = P.add_loop(bm, key, _yf(JUNC_RECESS - JUNC_PAD))
    back = P.add_loop(bm, outer, _yf(JUNC_DEPTH))
    P.bridge(bm, face, key0, 0)
    P.bridge(bm, key0, key1, 0)
    P.cap(bm, key1, 0)
    P.bridge(bm, face, back, 0)
    P.cap(bm, back, 0)
    P.w_loop(bm, key1, 0.8)          # the key's top edge only: a bevel at its foot makes zero-area triangles
    return P.to_object(bm, name or ("SM_Pound_Kennel_Junction_Half" if half else "SM_Pound_Kennel_Junction"),
                       mats, coll, bevel=1.0, segs=2)


# --------------------------------------------------------------------------
def build_all(coll, M):
    """Every kennel asset, each at the world origin. M = material palette (studio.palette)."""
    return {
        "shell": build_shell(coll, [M["white"], M["interior"], M["steel"], M["charcoal"]]),
        "door": build_door(coll, [M["charcoal"], M["steel"]]),
        "door_closed": build_door(coll, [M["charcoal"], M["steel"]], name="SM_Pound_Kennel_Door_Closed"),   # same leaf, see COLLISION
        "plinth1": build_plinth(coll, [M["dark"]], 1),
        "plinth2": build_plinth(coll, [M["dark"]], 2),
        "cap1": build_cap(coll, [M["white"]], 1),
        "cap2": build_cap(coll, [M["white"]], 2),
        "junction": build_junction(coll, [M["white"]]),
        "junction_half": build_junction(coll, [M["white"]], half=True),
        "bed": build_bed(coll, [M["fabric"]]),
        "bowl": build_bowl(coll, [M["bowl"]]),
    }


def build_collision(coll, assets):
    """UCX_ boxes for every asset that has an entry in COLLISION. Returns {asset key: [objects]}."""
    return {k: P.ucx_boxes(coll, assets[k].name, boxes) for k, boxes in COLLISION.items() if k in assets}


def hinge_world(col_x, tier_z):
    """World position of a module's door hinge, given the module origin."""
    return Vector((col_x + HINGE.x, _yf(HINGE.y), tier_z + HINGE.z))


def assemble_bank(coll, assets, cols, tiers, door_deg, dressed=None, x0=0.0):
    """Linked copies arranged as a bank. door_deg[(col, tier)] in degrees; None = no door."""
    out = []

    def inst(key, loc, rot_z=0.0, rot_y=0.0):
        ob = assets[key].copy()
        coll.objects.link(ob)
        ob.location = (loc[0] * U, loc[1] * U, loc[2] * U)
        ob.rotation_euler = (0.0, math.radians(rot_y), math.radians(rot_z))
        out.append(ob)
        return ob

    inst(f"plinth{cols}", (x0, 0, 0))
    inst(f"cap{cols}", (x0, 0, PLINTH_H + tiers * H))
    for c in range(1, cols):                               # fillers on every seam between two columns
        jx = x0 + (c - cols / 2.0) * W
        inst("junction_half", (jx, 0, PLINTH_H))
        inst("junction_half", (jx, 0, PLINTH_H + tiers * H), rot_y=180.0)
        for t in range(1, tiers):
            inst("junction", (jx, 0, PLINTH_H + t * H))
    for c in range(cols):
        cx = x0 + (c - (cols - 1) / 2.0) * W
        for t in range(tiers):
            tz = PLINTH_H + t * H
            inst("shell", (cx, 0, tz))
            deg = door_deg.get((c, t), 0.0)
            if deg is not None:
                inst("door", hinge_world(cx, tz), deg)
            if dressed is None or (c, t) in dressed:
                inst("bed", (cx + BED_POS.x, _yf(BED_POS.y), tz + BED_POS.z))
                inst("bowl", (cx + BOWL_POS.x, _yf(BOWL_POS.y), tz + BOWL_POS.z))
    return out
