"""Pound kit, batch 5: the old building's own pieces.  (2026-12-16)

The round arch of the cloister and the Main Hall, the glazed screen the newer wings are divided with, and the
Garden's tree. Built for the facility shell (Tools/Pound/unreal/pound_facility.py).

UNITS. Native Unreal cm, finished through arch._fin(). Front is -Y in Blender (+Y in Unreal mesh space); the
arch and the screen are the same on both faces.

  arch     SM_Pound_Arch_225: a wall panel (225 x 450, 30 thick) with a round-headed opening 183 wide, springing
           at 290, crown at 381.5. Its jambs stand 1.5 behind the faces of the columns on its two nodes, so the
           arch springs from the columns: an arcade is columns + this. A raised band round the arch and a
           keystone, both faces. Origin: centre of the grid line at the floor.
  glazed   SM_Pound_Glazed_225: a steel-framed glazed screen from a 30 plinth to the door-head line (317.5),
           plaster above. A mid rail at the dado rail's height carries that line across the glass. Its glass
           slot is MI_Pound_Glass; the map generator swaps in the clear glass where both sides are built.
           The plinth is in the dado slot, so it takes a wing's tint. Origin as a wall panel.
  tree     SM_Pound_Tree_A: the Garden's tree in its stone ring. About 1060 high, crown about 900 across,
           clear under the crown from about 500 (the cloister's arches look under it). One low limb leaves to
           the front-left at about 340: the start of a future cat route. Collision: the trunk and the ring only.
           Origin: centre of the trunk at the ground.
"""
import math

import bmesh
from mathutils import Vector

from . import prims as P
from . import arch as A
from .arch import G, HT, ROOM_H, _fin

AR_HALF, AR_SPRING, AR_SEG = 91.5, 290.0, 14        # half the opening | where the arch springs | segments in the half circle
AV_IN, AV_W, AV_P = 1.0, 14.0, 2.4                  # the band round the arch: set back from the opening, width, proud of the plaster
AR_CROWN = AR_SPRING + AR_HALF                      # 381.5
GZ_JAMB, GZ_PLINTH, GZ_HEAD = 92.0, 30.0, A.DOOR_H + A.LINING    # frame's outer edge | plinth top | 317.5
TREE_RING_R, TREE_RING_H, TREE_TRUNK = 150.0, 42.0, 36.0

MATS = {
    "arch": ("plaster", "concrete"),
    "glazed": ("plaster", "dado", "charcoal", "glass"),
    "tree": ("bark", "leaf", "concrete", "soil"),
}

_HX = 64.0                                          # the haunch boxes start here
COLLISION = {
    "arch": [(-G / 2, -AR_HALF, -HT, HT, 0.0, ROOM_H), (AR_HALF, G / 2, -HT, HT, 0.0, ROOM_H),
             (-AR_HALF, AR_HALF, -HT, HT, AR_CROWN, ROOM_H),
             (-AR_HALF, -_HX, -HT, HT, AR_SPRING + math.sqrt(AR_HALF ** 2 - _HX ** 2), AR_CROWN),
             (_HX, AR_HALF, -HT, HT, AR_SPRING + math.sqrt(AR_HALF ** 2 - _HX ** 2), AR_CROWN)],
    "glazed": [(-G / 2, G / 2, -HT, HT, 0.0, ROOM_H)],
    "tree": [(-TREE_TRUNK, TREE_TRUNK, -TREE_TRUNK, TREE_TRUNK, 0.0, 300.0),
             (-150.0, 150.0, -62.0, 62.0, 0.0, TREE_RING_H), (-62.0, 62.0, -150.0, 150.0, 0.0, TREE_RING_H),
             (-106.0, 106.0, -106.0, 106.0, 0.0, TREE_RING_H)],
}

SOCKETS = {"arch_opening": [2 * AR_HALF, AR_CROWN], "arch_spring": AR_SPRING, "glazed_glass_from": GZ_PLINTH + 6.0,
           "glazed_head": GZ_HEAD, "tree_ring": [TREE_RING_R, TREE_RING_H], "tree_height": 1060.0, "tree_crown_radius": 460.0,
           "tree_low_limb": [-385.0, -335.0, 387.0]}


def _w(bm, a, b, val=1.0):
    lay = P.bw_layer(bm)                               # made by the builder BEFORE any edge exists: a new layer drops edge references
    e = bm.edges.get((a, b))
    if e:
        e[lay] = val


# --------------------------------------------------------------------------
def build_arch(coll, mats, name="SM_Pound_Arch_225"):
    """Wall panel with a round-headed opening; a raised band round the arch and a keystone on both faces."""
    bm = bmesh.new()
    P.bw_layer(bm)
    PLA, CON = 0, 1
    h, S, H, n = AR_HALF, AR_SPRING, ROOM_H, AR_SEG
    arc = [(-h * math.cos(math.pi * k / n), S + h * math.sin(math.pi * k / n)) for k in range(n + 1)]   # left springing, crown, right springing

    def face(y):
        def v(x, z):
            return bm.verts.new((x * P.U, y * P.U, z * P.U))
        return {"bl": v(-G / 2, 0.0), "jl": v(-h, 0.0), "sl": v(-G / 2, S), "tl": v(-G / 2, H),
                "br": v(G / 2, 0.0), "jr": v(h, 0.0), "sr": v(G / 2, S), "tr": v(G / 2, H),
                "a": [v(x, z) for x, z in arc], "t": [v(x, H) for x, _z in arc]}

    def q(vs, m=PLA):
        bm.faces.new(vs).material_index = m

    F, B = face(-HT), face(HT)
    for d in (F, B):                                   # the two faces: jambs, the wall beside the arch, the wall over it
        q((d["bl"], d["jl"], d["a"][0], d["sl"]))
        q((d["sl"], d["a"][0], d["t"][0], d["tl"]))
        for k in range(n):
            q((d["a"][k], d["a"][k + 1], d["t"][k + 1], d["t"][k]))
        q((d["a"][n], d["sr"], d["tr"], d["t"][n]))
        q((d["jr"], d["br"], d["sr"], d["a"][n]))
    q((F["bl"], F["jl"], B["jl"], B["bl"]))            # feet, reveals, the soffit
    q((F["jl"], F["a"][0], B["a"][0], B["jl"]))
    for k in range(n):
        q((F["a"][k], F["a"][k + 1], B["a"][k + 1], B["a"][k]))
    q((F["a"][n], F["jr"], B["jr"], B["a"][n]))
    q((F["jr"], F["br"], B["br"], B["jr"]))
    q((F["br"], F["sr"], B["sr"], B["br"]))            # right end, top, left end
    q((F["sr"], F["tr"], B["tr"], B["sr"]))
    q((F["tr"], F["t"][n], B["t"][n], B["tr"]))
    for k in range(n):
        q((F["t"][k + 1], F["t"][k], B["t"][k], B["t"][k + 1]))
    q((F["t"][0], F["tl"], B["tl"], B["t"][0]))
    q((F["tl"], F["sl"], B["sl"], B["tl"]))
    q((F["sl"], F["bl"], B["bl"], B["sl"]))
    for d in (F, B):                                   # soften the opening's arris
        _w(bm, d["jl"], d["a"][0])
        _w(bm, d["jr"], d["a"][n])
        for k in range(n):
            _w(bm, d["a"][k], d["a"][k + 1])

    r0, r1 = h + AV_IN, h + AV_IN + AV_W               # the raised band, on each face; its back is sunk in the plaster
    for s in (-1.0, 1.0):
        yf, yb = s * (HT + AV_P), s * (HT - 0.5)
        rings = []
        for k in range(n + 1):
            a = math.pi * k / n
            c, sn = -math.cos(a), math.sin(a)
            rings.append([bm.verts.new((r * c * P.U, y * P.U, (S + r * sn) * P.U)) for r, y in ((r0, yf), (r1, yf), (r1, yb), (r0, yb))])
        for ra, rb in zip(rings, rings[1:]):
            P.bridge(bm, ra, rb, CON)
            _w(bm, ra[0], rb[0], 0.6)
            _w(bm, ra[1], rb[1], 0.6)
        P.cap(bm, rings[0], CON)
        P.cap(bm, rings[-1][::-1], CON)

    kz0, kz1, ky = AR_CROWN - 2.0, AR_CROWN + AV_IN + AV_W + 5.0, HT + 4.2    # the keystone: one block through the wall
    pts = [(-8.0, kz0), (8.0, kz0), (11.5, kz1), (-11.5, kz1)]
    la, lb = P.add_loop(bm, pts, -ky), P.add_loop(bm, pts, ky)
    P.bridge(bm, la, lb, CON)
    P.cap(bm, la, CON)
    P.cap(bm, lb[::-1], CON)
    P.w_loop(bm, la, 0.8)
    P.w_loop(bm, lb, 0.8)
    P.w_rungs(bm, la, lb, 0.8)
    return _fin(bm, name, mats, coll, bevel=0.8)


# --------------------------------------------------------------------------
def build_glazed(coll, mats, name="SM_Pound_Glazed_225"):
    """Steel-framed glazed screen: plinth, glass in three lights with a mid rail at the dado rail's height, plaster over."""
    bm = bmesh.new()
    P.bw_layer(bm)
    PL, DA, ST, GL = 0, 1, 2, 3
    j, z0, z1 = GZ_JAMB, GZ_PLINTH, GZ_HEAD
    P.box(bm, -G / 2, -j, -HT, HT, 0.0, ROOM_H, mat=PL)                                   # wall piers (inside the columns)
    P.box(bm, j, G / 2, -HT, HT, 0.0, ROOM_H, mat=PL)
    P.box(bm, -j, j, -HT, HT, z1, ROOM_H, mat=PL)                                         # the wall over the screen
    P.box(bm, -j, j, -(HT + 2.0), HT + 2.0, 0.0, z0, mat=DA, w=1.0)                       # plinth, 2 proud both faces
    fw, fd = 6.0, 3.0                                                                     # frame member: width, half depth
    P.box(bm, -j, -j + fw, -fd, fd, z0, z1, mat=ST, w=0.8)                                # jambs
    P.box(bm, j - fw, j, -fd, fd, z0, z1, mat=ST, w=0.8)
    xi = j - fw
    P.box(bm, -xi, xi, -fd, fd, z0, z0 + fw, mat=ST, w=0.8)                               # bottom and head rails
    P.box(bm, -xi, xi, -fd, fd, z1 - fw, z1, mat=ST, w=0.8)
    gz0, gz1 = z0 + fw, z1 - fw
    P.box(bm, -xi, xi, -3.6, 3.6, A.DADO, A.DADO + A.RAIL_H, mat=ST, w=0.8)               # the mid rail: the dado rail's line
    for k in (1, 2):                                                                      # two mullions: three lights
        x = -xi + 2 * xi * k / 3
        P.box(bm, x - 1.5, x + 1.5, -2.5, 2.5, gz0, gz1, mat=ST)
    P.box(bm, -xi, xi, -0.4, 0.4, gz0, gz1, mat=GL)                                       # one pane behind the bars
    return _fin(bm, name, mats, coll, bevel=0.6)


# --------------------------------------------------------------------------
def _bez(a, c, b, n):
    """n + 1 points on the quadratic curve from a to b, pulled towards c."""
    a, c, b = Vector(a), Vector(c), Vector(b)
    return [tuple((1 - t) ** 2 * a + 2 * (1 - t) * t * c + t ** 2 * b) for t in (i / n for i in range(n + 1))]


def _limb(bm, pts, radii, sides=10, mat=0):
    """A round limb along a path, its radius running through `radii` (two numbers = a straight taper)."""
    pts = [Vector(p) for p in pts]
    n = len(pts)
    if len(radii) == 2:
        radii = [radii[0] + (radii[1] - radii[0]) * i / (n - 1) for i in range(n)]
    tans = [(pts[min(i + 1, n - 1)] - pts[max(i - 1, 0)]).normalized() for i in range(n)]
    ref = Vector((0, 0, 1)) if abs(tans[0].z) < 0.9 else Vector((1, 0, 0))
    nrm = tans[0].cross(ref).normalized()
    rings = []
    for p, t, r in zip(pts, tans, radii):
        nrm = (nrm - t * nrm.dot(t)).normalized()
        bn = t.cross(nrm)
        rings.append([bm.verts.new(((p + (nrm * math.cos(a) + bn * math.sin(a)) * r) * P.U)[:])
                      for a in (2.0 * math.pi * k / sides for k in range(sides))])
    for ra, rb in zip(rings, rings[1:]):
        P.bridge(bm, ra, rb, mat)
    P.cap(bm, rings[0], mat)
    P.cap(bm, rings[-1][::-1], mat)
    return rings


def _blob(bm, c, r, mat, seed):
    """One mass of the crown: a ball, flattened underneath, pushed a little out of true."""
    res = bmesh.ops.create_icosphere(bm, subdivisions=3, radius=1.0)
    faces = set()
    for v in res["verts"]:
        u = v.co.copy()
        z = u.z if u.z > -0.35 else -0.35 + (u.z + 0.35) * 0.45
        k = 1.0 + 0.08 * math.sin(u.x * 3.1 + seed) * math.sin(u.y * 2.7 + seed * 1.7) * math.sin(u.z * 3.5 + seed * 0.6)
        v.co = Vector(((c[0] + u.x * r[0] * k) * P.U, (c[1] + u.y * r[1] * k) * P.U, (c[2] + z * r[2] * k) * P.U))
        faces.update(v.link_faces)
    for f in faces:
        f.material_index = mat


def build_tree(coll, mats, name="SM_Pound_Tree_A"):
    """The Garden's tree: a stone ring, a trunk, five limbs, seven masses of leaves."""
    bm = bmesh.new()
    P.bw_layer(bm)
    BARK, LEAF, CON, SOIL = 0, 1, 2, 3
    R, RH = TREE_RING_R, TREE_RING_H
    ring = P.lathe(bm, [(R, 0.0), (R, RH - 6.0), (R - 5.0, RH), (R - 27.0, RH), (R - 32.0, RH - 5.0), (R - 32.0, 0.0)], steps=32, mat=CON)
    for k in range(32):                                # close the ring underneath
        k2 = (k + 1) % 32
        bm.faces.new((ring[-1][k], ring[-1][k2], ring[0][k2], ring[0][k])).material_index = CON
    for i in (1, 2, 3, 4):
        P.w_loop(bm, ring[i], 1.0)
    P.lathe(bm, [(0.0, 22.0), (R - 31.0, 22.0), (R - 31.0, 30.0), (0.0, 30.0)], steps=32, mat=SOIL)      # the soil in it

    trunk = [(0.0, 0.0, 24.0), (0.0, 0.0, 42.0), (1.0, 0.0, 70.0), (3.0, -1.0, 120.0), (6.0, -2.0, 190.0), (9.0, -3.0, 250.0), (10.0, -3.0, 318.0)]
    _limb(bm, trunk, [78.0, 62.0, 54.0, 49.0, 46.0, 45.0, 44.0], sides=12, mat=BARK)
    top = (10.0, -3.0, 290.0)
    limbs = [  # (from, pulled towards, to, radius at the trunk, radius at the tip)
        (top, (-120.0, 10.0, 520.0), (-250.0, 30.0, 660.0), 30.0, 12.0),
        (top, (90.0, 90.0, 540.0), (200.0, 210.0, 720.0), 31.0, 12.0),
        (top, (110.0, -80.0, 500.0), (220.0, -200.0, 650.0), 29.0, 12.0),
        (top, (20.0, -10.0, 600.0), (10.0, 0.0, 840.0), 33.0, 12.0),
        ((0.0, 0.0, 236.0), (-190.0, -140.0, 345.0), (-385.0, -335.0, 372.0), 30.0, 15.0),     # the low limb
        ((-250.0, 30.0, 660.0), (-150.0, 150.0, 640.0), (-50.0, 235.0, 640.0), 13.0, 8.0),
        ((220.0, -200.0, 650.0), (80.0, -250.0, 620.0), (-55.0, -250.0, 625.0), 13.0, 8.0),
    ]
    for a, c, b, ra, rb in limbs:
        _limb(bm, _bez(a, c, b, 7), [ra, rb], sides=10, mat=BARK)

    for seed, (c, r) in enumerate([((-240.0, 30.0, 690.0), (200.0, 200.0, 160.0)), ((200.0, 210.0, 750.0), (210.0, 200.0, 170.0)),
                                   ((220.0, -200.0, 680.0), (200.0, 200.0, 160.0)), ((10.0, 0.0, 880.0), (270.0, 260.0, 180.0)),
                                   ((-40.0, 240.0, 650.0), (190.0, 170.0, 145.0)), ((-60.0, -250.0, 630.0), (190.0, 180.0, 150.0)),
                                   ((-372.0, -322.0, 440.0), (140.0, 130.0, 100.0))]):
        _blob(bm, c, r, LEAF, 1.3 + seed * 2.1)
    return _fin(bm, name, mats, coll, bevel=0.8, sharp_deg=50.0)


# --------------------------------------------------------------------------
def build_all(coll, M):
    def mm(key):
        return [M[k] for k in MATS[key]]
    return {
        "arch": build_arch(coll, mm("arch")),
        "glazed": build_glazed(coll, mm("glazed")),
        "tree": build_tree(coll, mm("tree")),
    }


def build_collision(coll, assets):
    return {k: P.ucx_boxes(coll, assets[k].name, [tuple(v * A.N for v in bx) for bx in boxes])
            for k, boxes in COLLISION.items() if k in assets}
