"""Pound kit, batch 6: the vertical pieces.  (2026-12-16)

Concrete stair flight and its rails, the level balustrade panel and closing post, a skylight, a ground drain
grate, the roof water tank, a vehicle-ramp module and the steel fire-escape flight.

UNITS. Every number is NATIVE Unreal cm (SPACE, sized by the cat), finished through arch._fin(). Front is -Y in
Blender (+Y in Unreal mesh space); every piece is symmetric about y = 0. Origins as noted per piece.

  stair         flight climbing along +X. Origin: foot of the first riser, centre of the width, on the lower floor.
                10 risers of 24.7 over 9 goings of 39.375 -> rises 247.0 over 354.375. The nosing line is
                z = 24.7 + SLOPE * x. Collision is a RAMP hull (the cat cannot step more than 10).
  stair_rail    one side's balustrade, same origin, in the XZ plane at y = 0 (moved onto a stringer by the map).
  rail          level balustrade panel on a grid line, origin at the floor in the middle of its length (-112.5..112.5);
                one post at the -X end. rail_post is the closing post (origin at the floor, centre).
  skylight      replaces one 225 cell of ceiling and roof. Origin: centre of the cell at the CEILING line (z = 0);
                the roof surface is at z = 44; the glass top at 77.
  grate         replaces one paving cell. Origin: centre of the cell at ground level; the slab goes down.
  tank          roof water tank on a steel stand. Origin: base centre.
  ramp          one 225 module of a vehicle ramp. Origin: the LOW end, centre of the width, at the low level.
  escape        open steel fire-escape flight, same step geometry as the stair, width 105.
"""
import math

import bmesh
import bpy

from . import prims as P
from .arch import _fin, N

G = 225.0
RISE, GOING, RISERS = 24.7, 39.375, 10
SLOPE = RISE / GOING
RUN = GOING * (RISERS - 1)          # 354.375
TOTAL = RISE * RISERS               # 247.0
NOSING_O = 2.5                      # tread overhang past the riser
XC = 30.0 / SLOPE                   # where the waist slab underside reaches the floor


def line(x):
    """The nosing line."""
    return RISE + SLOPE * x


MATS = {
    "stair": ("concrete", "charcoal"),
    "stair_rail": ("charcoal", "steel"),
    "rail": ("charcoal", "steel"),
    "rail_post": ("charcoal",),
    "skylight": ("ceiling", "roof", "concrete", "charcoal", "glass"),
    "grate": ("paving", "concrete", "charcoal"),
    "tank": ("charcoal", "steel"),
    "ramp": ("concrete",),
    "escape": ("charcoal", "steel"),
}

COLLISION = {
    "rail": [(-112.5, 112.5, -3.0, 3.0, 0.0, 150.0)],
    "skylight": [(-112.5, 112.5, -112.5, -67.5, 0.0, 44.0), (-112.5, 112.5, 67.5, 112.5, 0.0, 44.0),
                 (-112.5, -67.5, -67.5, 67.5, 0.0, 44.0), (67.5, 112.5, -67.5, 67.5, 0.0, 44.0),
                 (-79.5, 79.5, -79.5, 79.5, 44.0, 77.0)],
    "grate": [(-112.5, 112.5, -112.5, 112.5, -15.0, 0.0)],
    "tank": [(-135.0, 135.0, -135.0, 135.0, 150.0, 430.0)] +
            [(sx * 95.0 - 5.0, sx * 95.0 + 5.0, sy * 95.0 - 5.0, sy * 95.0 + 5.0, 0.0, 150.0)
             for sx in (-1.0, 1.0) for sy in (-1.0, 1.0)],
}


def _prism(quad, y0, y1):
    """Eight corner points of an XZ quad extruded from y0 to y1."""
    return [(x, y0, z) for x, z in quad] + [(x, y1, z) for x, z in quad]


_WALK = [(-GOING, 0.0), (24.0, 0.0), (RUN, 207.0), (RUN, TOTAL)]
HULLS = {
    "stair": [_prism(_WALK, -90.0, 90.0)],
    "stair_rail": [_prism([(0.0, 0.0), (RUN, TOTAL), (RUN, 387.0), (0.0, 165.0)], -3.0, 3.0)],
    "ramp": [_prism([(0.0, 0.0), (225.0, 123.5), (225.0, 103.5), (0.0, -20.0)], -112.5, 112.5)],
    "escape": [_prism(_WALK, -52.5, 52.5),
               _prism([(0.0, RISE), (RUN, TOTAL), (RUN, 387.0), (0.0, 165.0)], -54.0, -50.0),
               _prism([(0.0, RISE), (RUN, TOTAL), (RUN, 387.0), (0.0, 165.0)], 50.0, 54.0)],
}

SOCKETS = {"stair_rise": TOTAL, "stair_run": RUN, "stair_riser": RISE, "stair_going": GOING, "stair_width": 180.0,
           "escape_width": 105.0, "rail_height": 150.0, "ramp_rise": 123.5, "skylight_opening": 135.0,
           "skylight_top": 77.0, "grate_opening": 120.0, "tank_top": 455.0}


# --------------------------------------------------------------------------
# helpers
# --------------------------------------------------------------------------
def _prism_xz(bm, pts, y0, y1, mat=0, face_mats=None):
    """A closed (x, z) outline swept across y0..y1. Returns both vertex loops."""
    la = [bm.verts.new((x * P.U, y0 * P.U, z * P.U)) for x, z in pts]
    lb = [bm.verts.new((x * P.U, y1 * P.U, z * P.U)) for x, z in pts]
    n = len(pts)
    for i in range(n):
        j = (i + 1) % n
        f = bm.faces.new((la[i], la[j], lb[j], lb[i]))
        f.material_index = face_mats[i] if face_mats else mat
    P.cap(bm, la, mat)
    P.cap(bm, lb[::-1], mat)
    return la, lb


def _bar(bm, p0, p1, w, h, mat=0, wt=0.0, y=0.0):
    """A rectangular bar between two (x, z) points, w wide (y), h high (z), centred on y."""
    rings = []
    for x, z in (p0, p1):
        rings.append([bm.verts.new((x * P.U, (y + dy) * P.U, (z + dz) * P.U))
                      for dy, dz in ((-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2))])
    P.bridge(bm, rings[0], rings[1], mat)
    P.cap(bm, rings[0][::-1], mat)
    P.cap(bm, rings[1], mat)
    if wt > 0.0:
        P.w_rungs(bm, rings[0], rings[1], wt)
    return rings


def _sring(bm, ho, hi, z0, z1, mats=(0, 0, 0, 0)):
    """A square annulus: outer half-width ho, inner hi, from z0 to z1. mats = (bottom, top, outer, inner).
    Returns the four vertex loops (outer bottom, outer top, inner bottom, inner top)."""
    def sq(half, z):
        return [bm.verts.new((x * P.U, y * P.U, z * P.U)) for x, y in ((-half, -half), (half, -half), (half, half), (-half, half))]
    o0, o1, i0, i1 = sq(ho, z0), sq(ho, z1), sq(hi, z0), sq(hi, z1)
    for k in range(4):
        j = (k + 1) % 4
        for quad, m in (((o0[k], o0[j], i0[j], i0[k]), mats[0]), ((o1[k], o1[j], i1[j], i1[k]), mats[1]),
                        ((o0[k], o0[j], o1[j], o1[k]), mats[2]), ((i0[k], i0[j], i1[j], i1[k]), mats[3])):
            bm.faces.new(quad).material_index = m
    return o0, o1, i0, i1


def _post(bm, x, y, z0, z1, s, mat=0, wt=0.0):
    """Square post s x s centred on (x, y); wt weights only the top edges."""
    vs = P.box(bm, x - s / 2, x + s / 2, y - s / 2, y + s / 2, z0, z1, mat=mat)
    if wt > 0.0:
        P.w_loop(bm, vs[4:8], wt)
    return vs


# --------------------------------------------------------------------------
def build_stair(coll, mats, name="SM_Pound_Stair_Flight"):
    """Cast concrete flight (steps + waist slab, one solid, y -85..85) between two 5 thick steel plate stringers."""
    bm = bmesh.new()
    P.bw_layer(bm)
    pts = [(0.0, 0.0), (XC, 0.0), (RUN, TOTAL - 30.0), (RUN, 9 * RISE)]
    weighted = []
    for k in range(8, -1, -1):
        top = (k + 1) * RISE
        weighted.append(len(pts))
        pts += [(k * GOING - NOSING_O, top), (k * GOING - NOSING_O, top - 3.0), (k * GOING, top - 3.0)]
        if k > 0:
            pts.append((k * GOING, k * RISE))             # riser foot; the last riser runs down to the first point (0, 0)
    la, lb = _prism_xz(bm, pts, -85.0, 85.0, mat=0)
    P.w_rungs(bm, [la[i] for i in weighted], [lb[i] for i in weighted], 0.7)
    prof = [(0.0, 0.0), (XC, 0.0), (RUN, TOTAL - 30.0), (RUN, line(RUN) + 10.0), (0.0, line(0.0) + 10.0)]
    for y0, y1 in ((-90.0, -85.0), (85.0, 90.0)):
        _prism_xz(bm, prof, y0, y1, mat=1)
    return _fin(bm, name, mats, coll, bevel=0.8, segs=2)


def build_stair_rail(coll, mats, name="SM_Pound_Stair_Rail"):
    bm = bmesh.new()
    P.bw_layer(bm)
    top = lambda x: 159.7 + SLOPE * x                                  # handrail top
    _bar(bm, (0.0, top(0.0) - 2.0), (RUN, top(RUN) - 2.0), 5.0, 4.0, mat=1, wt=0.6)
    _post(bm, 2.0, 0.0, 0.0, top(2.0) - 4.0 + 1.0, 4.0, mat=0, wt=0.5)
    _post(bm, 352.4, 0.0, TOTAL, top(352.4) - 4.0 + 1.0, 4.0, mat=0, wt=0.5)
    for k in range(17):
        x = 19.7 + k * 19.6875
        P.cylinder(bm, (x, 0.0, 34.7 + SLOPE * x), (x, 0.0, top(x) - 4.0 + 0.5), 1.1, sides=8, mat=0)
    return _fin(bm, name, mats, coll, bevel=0.6, segs=1)


def build_rail(coll, mats, name="SM_Pound_Rail_225"):
    bm = bmesh.new()
    P.bw_layer(bm)
    h = 112.5
    _post(bm, -h, 0.0, 0.0, 150.0, 4.0, mat=0, wt=0.5)
    _bar(bm, (-h, 148.0), (h, 148.0), 5.0, 4.0, mat=1, wt=0.6)
    P.box(bm, -h, h, -1.5, 1.5, 10.0, 13.0, mat=0)
    for k in range(11):
        x = -93.75 + k * 18.75
        P.cylinder(bm, (x, 0.0, 12.5), (x, 0.0, 146.5), 1.1, sides=8, mat=0)
    return _fin(bm, name, mats, coll, bevel=0.6, segs=1)


def build_rail_post(coll, mats, name="SM_Pound_Rail_Post"):
    bm = bmesh.new()
    P.bw_layer(bm)
    _post(bm, 0.0, 0.0, 1.0, 150.0, 4.0, mat=0, wt=0.5)
    P.box(bm, -4.5, 4.5, -4.5, 4.5, 0.0, 1.2, mat=0)
    return _fin(bm, name, mats, coll, bevel=0.5, segs=1)


def build_skylight(coll, mats, name="SM_Pound_Skylight_225"):
    bm = bmesh.new()
    P.bw_layer(bm)
    CE, RO, CO, CH, GL = 0, 1, 2, 3, 4
    _sring(bm, 112.5, 67.5, 0.0, 44.0, mats=(CE, RO, RO, CE))                # slab ring
    _sring(bm, 79.5, 67.5, 44.0, 74.0, mats=(CO, CO, CO, CO))                # kerb
    z0, z1 = 74.0, 77.0
    for sx in (-1.0, 1.0):                                                   # glazing frame: border ...
        vs = P.box(bm, -79.5, 79.5, sx * 77.0 - 2.5, sx * 77.0 + 2.5, z0, z1, mat=CH)
        P.w_loop(bm, vs[4:8], 0.4)
        vs = P.box(bm, sx * 77.0 - 2.5, sx * 77.0 + 2.5, -74.5, 74.5, z0, z1, mat=CH)
        P.w_loop(bm, vs[4:8], 0.4)
    P.box(bm, -74.5, 74.5, -2.5, 2.5, z0, z1, mat=CH)                        # ... and the cross
    P.box(bm, -2.5, 2.5, -74.5, -2.5, z0, z1, mat=CH)
    P.box(bm, -2.5, 2.5, 2.5, 74.5, z0, z1, mat=CH)
    for sx in (-1.0, 1.0):                                                   # four panes
        for sy in (-1.0, 1.0):
            xa, xb = sorted((sx * 1.5, sx * 75.5))
            ya, yb = sorted((sy * 1.5, sy * 75.5))
            P.box(bm, xa, xb, ya, yb, 75.0, 76.5, mat=GL)
    return _fin(bm, name, mats, coll, bevel=0.8, segs=1)


def build_grate(coll, mats, name="SM_Pound_Grate_225"):
    bm = bmesh.new()
    P.bw_layer(bm)
    PA, CO, CH = 0, 1, 2
    o0, o1, i0, i1 = _sring(bm, 112.5, 60.0, -15.0, 0.0, mats=(PA, PA, PA, PA))
    P.w_loop(bm, o1, 0.8)
    P.w_loop(bm, i1, 0.8)
    _sring(bm, 72.0, 60.0, -44.0, -15.0, mats=(CO, CO, CO, CO))
    _sring(bm, 60.0, 54.0, -6.0, 0.0, mats=(CH, CH, CH, CH))
    for k in range(13):
        y = (k - 6) * 9.23
        P.box(bm, -57.0, 57.0, y - 2.0, y + 2.0, -3.0, 0.0, mat=CH)
    return _fin(bm, name, mats, coll, bevel=0.8, segs=1)


def build_tank(coll, mats, name="SM_Pound_Tank_A"):
    bm = bmesh.new()
    P.bw_layer(bm)
    CH, ST = 0, 1
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            P.box(bm, sx * 95.0 - 5.0, sx * 95.0 + 5.0, sy * 95.0 - 5.0, sy * 95.0 + 5.0, 0.0, 150.0, mat=CH, w=0.5)
    for s in (-1.0, 1.0):                                                    # ring frame under the tank
        P.box(bm, -100.0, 100.0, s * 95.0 - 5.0, s * 95.0 + 5.0, 138.0, 150.0, mat=CH, w=0.5)
        P.box(bm, s * 95.0 - 5.0, s * 95.0 + 5.0, -90.0, 90.0, 138.0, 150.0, mat=CH, w=0.5)
    for s in (-1.0, 1.0):                                                    # one X brace per side
        for a, b in (((-95.0, 12.0), (95.0, 136.0)), ((95.0, 12.0), (-95.0, 136.0))):
            P.cylinder(bm, (a[0], s * 95.0, a[1]), (b[0], s * 95.0, b[1]), 1.8, sides=6, mat=CH)
            P.cylinder(bm, (s * 95.0, a[0], a[1]), (s * 95.0, b[0], b[1]), 1.8, sides=6, mat=CH)
    P.lathe(bm, [(0.0, 150.0), (150.0, 150.0), (150.0, 430.0), (24.0, 452.0), (24.0, 453.0), (14.0, 455.0), (0.0, 455.0)],
            steps=24, mat=ST)
    for zc in (210.0, 290.0, 370.0):                                         # raised bands
        P.cylinder(bm, (0.0, 0.0, zc - 3.0), (0.0, 0.0, zc + 3.0), 151.5, sides=24, mat=CH, w_ends=0.5)
    return _fin(bm, name, mats, coll, bevel=0.8, segs=1)


def build_ramp(coll, mats, name="SM_Pound_Ramp_225"):
    """Slab 20 thick (vertically), top rising 123.5 over 225, closed all round, with eight shallow transverse grooves.
    Built as a conforming quad grid so the grooves need no boolean."""
    bm = bmesh.new()
    P.bw_layer(bm)
    s = 123.5 / 225.0
    xs = [0.0]
    for i in range(1, 9):
        xs += [25.0 * i - 1.5, 25.0 * i + 1.5]
    xs.append(225.0)
    ys = [-112.5, -102.5, 102.5, 112.5]
    V = lambda x, y, z: bm.verts.new((x * P.U, y * P.U, z * P.U))
    tv = [[V(x, y, s * x) for y in ys] for x in xs]
    ub = [[V(x, y, s * x - 20.0) for y in (-112.5, 112.5)] for x in xs]
    F = lambda *vs: bm.faces.new(vs)
    n = len(xs)
    for a in range(n - 1):
        groove = a % 2 == 1
        for b in range(3):
            if groove and b == 1:
                continue
            F(tv[a][b], tv[a + 1][b], tv[a + 1][b + 1], tv[a][b + 1])
        F(ub[a][0], ub[a][1], ub[a + 1][1], ub[a + 1][0])
        F(tv[a][0], ub[a][0], ub[a + 1][0], tv[a + 1][0])
        F(tv[a][3], tv[a + 1][3], ub[a + 1][1], ub[a][1])
        if groove:
            g = [[V(xs[a + d], ys[b], s * xs[a + d] - 1.0) for b in (1, 2)] for d in (0, 1)]
            F(g[0][0], g[1][0], g[1][1], g[0][1])                                # floor
            F(tv[a][1], g[0][0], g[0][1], tv[a][2])                              # front wall
            F(tv[a + 1][1], tv[a + 1][2], g[1][1], g[1][0])                      # back wall
            F(tv[a][1], tv[a + 1][1], g[1][0], g[0][0])                          # end walls
            F(tv[a][2], g[0][1], g[1][1], tv[a + 1][2])
    for a, apex in ((0, ub[0][0]), (n - 1, ub[n - 1][0])):                      # end faces, fanned from one bottom corner
        t = tv[a]
        F(apex, t[1], t[0])
        F(apex, t[2], t[1])
        F(apex, t[3], t[2])
        F(apex, ub[a][1], t[3])
    return _fin(bm, name, mats, coll, bevel=None)


def build_escape(coll, mats, name="SM_Pound_Escape_Flight"):
    bm = bmesh.new()
    P.bw_layer(bm)
    CH, ST = 0, 1
    for sy in (-1.0, 1.0):                                                   # channel stringers
        yc = sy * 51.0
        _prism_xz(bm, [(0.0, 0.0), (RUN, TOTAL - RISE), (RUN, TOTAL - RISE + 22.0), (0.0, 22.0)], yc - 0.75, yc + 0.75, mat=CH)
    for k in range(9):                                                       # treads with a down-turned front lip
        top, x0 = (k + 1) * RISE, k * GOING
        x1 = (k + 1) * GOING + 1.5
        pts = [(x0, top), (x1, top), (x1, top - 3.0), (x0 + 3.0, top - 3.0), (x0 + 3.0, top - 7.0), (x0, top - 7.0)]
        la, lb = _prism_xz(bm, pts, -52.5, 52.5, mat=ST)
        P.w_rungs(bm, [la[0]], [lb[0]], 0.5)
    for sy in (-1.0, 1.0):                                                   # handrails on both sides
        y = sy * 52.0
        for x in (2.0, 352.0):
            _post(bm, x, y, line(x) - 24.7, line(x) + 133.0, 3.5, mat=CH, wt=0.0)
        P.cylinder(bm, (0.0, y, line(0.0) + 133.0), (RUN, y, line(RUN) + 133.0), 2.0, sides=8, mat=CH)
        P.cylinder(bm, (0.0, y, line(0.0) + 70.0), (RUN, y, line(RUN) + 70.0), 1.25, sides=8, mat=CH)
    return _fin(bm, name, mats, coll, bevel=0.6, segs=1)


# --------------------------------------------------------------------------
def build_all(coll, M):
    def mm(key):
        return [M[k] for k in MATS[key]]
    return {
        "stair": build_stair(coll, mm("stair")),
        "stair_rail": build_stair_rail(coll, mm("stair_rail")),
        "rail": build_rail(coll, mm("rail")),
        "rail_post": build_rail_post(coll, mm("rail_post")),
        "skylight": build_skylight(coll, mm("skylight")),
        "grate": build_grate(coll, mm("grate")),
        "tank": build_tank(coll, mm("tank")),
        "ramp": build_ramp(coll, mm("ramp")),
        "escape": build_escape(coll, mm("escape")),
    }


def _hull_obj(coll, name, pts):
    """One convex mesh object (UCX_) from eight corner points (native cm, the mesh's own space)."""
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
