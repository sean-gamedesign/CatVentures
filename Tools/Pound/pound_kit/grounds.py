"""Pound kit, batch 5: the grounds.  (2026-12-16)

Outdoor paving, lawn and roof-deck modules, the dwarf wall for the arcade bays, the eaves fascia and its pier cap,
the concrete yard wall and its post, the steel bar fence and its post, and the formal garden fountain.

UNITS. Every number is NATIVE Unreal cm (SPACE, sized by the cat), finished through arch._fin(). Front is -Y in
Blender (+Y in Unreal mesh space); every piece is the same on both faces. Origins as noted per piece.

  paving / lawn / roof_deck   225 x 225 modules, top at z = 0, the slab goes down.
  dwarf_wall                  low plastered wall + concrete coping in an arcade bay; centre of the grid line at the floor.
  eaves / eaves_cap           fascia on a wall head and the pier cap between two of them; underside z = 0.
  yard_wall / yard_post       boundary wall panel (330 high) and its node post (346 high); on the ground.
  fence / fence_post          steel bar fence panel between posts (bars at 11.25 pitch: 8.5 clear, a cat cannot pass).
  fountain                    square basin with cut corners, pedestal and bowl; centre of the basin at the ground.
"""
import math

import bmesh

from . import prims as P
from .arch import _extrude_x, _fin, _ring, N

G = 225.0
GROUND_T, ROOF_T = 15.0, 36.0

# paving joints (same language as the floor tile)
PV_JOINT, PV_GROUT_D, PV_CHAMF = 1.6, 0.5, 1.0

MATS = {
    "paving": ("paving", "grout"),
    "lawn": ("lawn",),
    "roof_deck": ("roof",),
    "dwarf_wall": ("plaster", "concrete"),
    "eaves": ("concrete",),
    "eaves_cap": ("concrete",),
    "yard_wall": ("concrete",),
    "yard_post": ("concrete",),
    "fence": ("charcoal",),
    "fence_post": ("charcoal", "steel"),
    "fountain": ("concrete", "water"),
}

COLLISION = {
    "paving": [(-G / 2, G / 2, -G / 2, G / 2, -GROUND_T, 0.0)],
    "lawn": [(-G / 2, G / 2, -G / 2, G / 2, -GROUND_T, 0.0)],
    "roof_deck": [(-G / 2, G / 2, -G / 2, G / 2, -ROOF_T, 0.0)],
    "dwarf_wall": [(-91.5, 91.5, -21.0, 21.0, 0.0, 60.0)],
    "eaves": [(-90.5, 90.5, -21.0, 21.0, 0.0, 52.0)],
    "eaves_cap": [(-24.0, 24.0, -24.0, 24.0, 0.0, 58.0)],
    "yard_wall": [(-112.5, 112.5, -17.0, 17.0, 0.0, 330.0)],
    "yard_post": [(-19.0, 19.0, -19.0, 19.0, 0.0, 346.0)],
    "fence": [(-112.5, 112.5, -6.0, 6.0, 0.0, 322.0)],
    "fence_post": [(-4.5, 4.5, -4.5, 4.5, 0.0, 329.0)],
    "fountain": [(-173.0, 173.0, -173.0, -139.0, 0.0, 44.0), (-173.0, 173.0, 139.0, 173.0, 0.0, 44.0),
                 (-173.0, -139.0, -139.0, 139.0, 0.0, 44.0), (139.0, 173.0, -139.0, 139.0, 0.0, 44.0),
                 (-139.0, 139.0, -139.0, 139.0, 0.0, 6.0),
                 (-22.0, 22.0, -22.0, 22.0, 6.0, 148.0), (-62.0, 62.0, -62.0, 62.0, 148.0, 162.0)],
}

SOCKETS = {"ground_thickness": 15.0, "roof_deck_thickness": 36.0, "dwarf_wall_top": 60.0, "eaves_top": 52.0,
           "eaves_cap_top": 58.0, "yard_wall_top": 330.0, "yard_post_top": 346.0, "fence_top": 322.0,
           "fountain_rim": [173.0, 44.0], "fountain_water": 32.0}


# --------------------------------------------------------------------------
def _slab_tile(bm, x0, x1, y0, y1, mat):
    """A paving slab: sides run from the joint floor up to a 1.0 chamfer; its underside is buried in the bed."""
    j, c = PV_JOINT / 2.0, PV_CHAMF
    lo = [(x0 + j, y0 + j), (x1 - j, y0 + j), (x1 - j, y1 - j), (x0 + j, y1 - j)]
    hi = [(x0 + j + c, y0 + j + c), (x1 - j - c, y0 + j + c), (x1 - j - c, y1 - j - c), (x0 + j + c, y1 - j - c)]
    la = [bm.verts.new((x * P.U, y * P.U, -(PV_GROUT_D + 0.5) * P.U)) for x, y in lo]       # 0.5 into the bed
    lb = [bm.verts.new((x * P.U, y * P.U, 0.0)) for x, y in hi]
    P.bridge(bm, la, lb, mat=mat)
    P.cap(bm, lb, mat)
    P.cap(bm, la[::-1], mat)


def build_paving(coll, mats, name="SM_Pound_Paving_225"):
    bm = bmesh.new()
    h, s = G / 2.0, G / 4.0
    P.box(bm, -h, h, -h, h, -GROUND_T, -PV_GROUT_D, mat=1)
    for i in range(2):
        for k in range(2):
            _slab_tile(bm, -h + i * G / 2.0, -h + (i + 1) * G / 2.0, -h + k * G / 2.0, -h + (k + 1) * G / 2.0, 0)
    return _fin(bm, name, mats, coll)


def _slab(coll, mats, name, thick):
    bm = bmesh.new()
    P.box(bm, -G / 2.0, G / 2.0, -G / 2.0, G / 2.0, -thick, 0.0, mat=0)
    return _fin(bm, name, mats, coll)


def build_lawn(coll, mats, name="SM_Pound_Lawn_225"):
    return _slab(coll, mats, name, GROUND_T)


def build_roof_deck(coll, mats, name="SM_Pound_Roof_Deck_225"):
    return _slab(coll, mats, name, ROOF_T)


# --------------------------------------------------------------------------
def build_dwarf_wall(coll, mats, name="SM_Pound_Dwarf_Wall_180"):
    """Plastered body 30 thick, 52 high, with a concrete coping 42 wide to z = 60. Runs -91.5 .. 91.5."""
    bm = bmesh.new()
    prof = [(-15.0, 0.0), (-15.0, 52.0), (-21.0, 52.0), (-21.0, 60.0), (21.0, 60.0), (21.0, 52.0), (15.0, 52.0), (15.0, 0.0)]
    fm = [0, 1, 1, 1, 1, 1, 0, 0]
    _extrude_x(bm, prof, -91.5, 91.5, fm, {2: 0.8, 3: 1.0, 4: 1.0, 5: 0.8})
    return _fin(bm, name, mats, coll, bevel=0.8, segs=1)


def build_eaves(coll, mats, name="SM_Pound_Eaves_180"):
    """Concrete fascia 42 wide, 52 high, top corners cut 6. Underside z = 0. Runs -90.5 .. 90.5."""
    bm = bmesh.new()
    prof = [(-21.0, 0.0), (-21.0, 46.0), (-15.0, 52.0), (15.0, 52.0), (21.0, 46.0), (21.0, 0.0)]
    _extrude_x(bm, prof, -90.5, 90.5, [0] * 6, {0: 0.6, 1: 0.8, 2: 1.0, 3: 1.0, 4: 0.8, 5: 0.6})
    return _fin(bm, name, mats, coll, bevel=0.8, segs=1)


def _sq(bm, half, z):
    """Plain square plan outline at height z (no corner cut)."""
    return [bm.verts.new((x * P.U, y * P.U, z * P.U)) for x, y in ((-half, -half), (half, -half), (half, half), (-half, half))]


def build_eaves_cap(coll, mats, name="SM_Pound_Eaves_Cap"):
    """Pier cap 48 x 48, 58 high; the top edge chamfered all round by 6 (ring 52 at +-24, ring 58 at +-18)."""
    bm = bmesh.new()
    r0, r1, r2 = _sq(bm, 24.0, 0.0), _sq(bm, 24.0, 52.0), _sq(bm, 18.0, 58.0)
    P.bridge(bm, r0, r1)
    P.bridge(bm, r1, r2)
    P.cap(bm, r0[::-1])
    P.cap(bm, r2)
    P.w_rungs(bm, r0, r1, 0.6)
    P.w_loop(bm, r1, 0.8)
    P.w_loop(bm, r2, 0.6)
    return _fin(bm, name, mats, coll, bevel=0.8, segs=1)


# --------------------------------------------------------------------------
def build_yard_wall(coll, mats, name="SM_Pound_Yard_Wall_225"):
    """Concrete boundary wall panel: plinth 28 wide to z 22, sloped back to a 24 field, coping 34 wide at 320..330."""
    bm = bmesh.new()
    prof = [(-14.0, 0.0), (14.0, 0.0), (14.0, 22.0), (12.0, 24.0), (12.0, 320.0), (17.0, 320.0), (17.0, 326.0), (13.0, 330.0),
            (-13.0, 330.0), (-17.0, 326.0), (-17.0, 320.0), (-12.0, 320.0), (-12.0, 24.0), (-14.0, 22.0)]
    w = {5: 0.8, 6: 0.8, 7: 0.8, 8: 0.8, 9: 0.8, 10: 0.8}
    _extrude_x(bm, prof, -112.5, 112.5, [0] * len(prof), w)
    return _fin(bm, name, mats, coll, bevel=0.8, segs=1)


def build_yard_post(coll, mats, name="SM_Pound_Yard_Post"):
    """Concrete pier: shaft 38 square with 4 corner cuts to z 332, cap 46 wide at 332..340, chamfered in to 38 at 346."""
    bm = bmesh.new()
    rings = [_ring(bm, 19.0, 4.0, 0.0), _ring(bm, 19.0, 4.0, 332.0),
             _ring(bm, 23.0, P.grow_chamfer(4.0, 4.0), 332.0), _ring(bm, 23.0, P.grow_chamfer(4.0, 4.0), 340.0),
             _ring(bm, 19.0, 4.0, 346.0)]
    for a, b in zip(rings, rings[1:]):
        P.bridge(bm, a, b)
    P.cap(bm, rings[0][::-1])
    P.cap(bm, rings[-1])
    P.w_loop(bm, rings[2], 0.8)
    P.w_loop(bm, rings[3], 0.8)
    return _fin(bm, name, mats, coll, bevel=0.8, segs=1)


# --------------------------------------------------------------------------
def build_fence(coll, mats, name="SM_Pound_Fence_225"):
    """Steel bar fence panel -108 .. 108: three flat rails and 19 round bars at an 11.25 pitch."""
    bm = bmesh.new()
    P.box(bm, -108.0, 108.0, -1.6, 1.6, 316.0, 322.0, mat=0, w=0.5)       # top rail
    P.box(bm, -108.0, 108.0, -1.6, 1.6, 10.0, 16.0, mat=0, w=0.5)         # bottom rail
    P.box(bm, -108.0, 108.0, -1.2, 1.2, 163.0, 167.0, mat=0, w=0.5)       # mid rail
    for i in range(19):
        x = -101.25 + 11.25 * i
        P.cylinder(bm, (x, 0.0, 15.0), (x, 0.0, 317.0), 1.4, sides=8, mat=0)
    return _fin(bm, name, mats, coll, bevel=0.8, segs=1)


def build_fence_post(coll, mats, name="SM_Pound_Fence_Post"):
    """Steel post 9 square to z 326, a 11 square cap with chamfered top to 329, a base plate with four bolt heads."""
    from .utility import _bolt
    bm = bmesh.new()
    P.box(bm, -4.5, 4.5, -4.5, 4.5, 1.0, 327.0, mat=0, w=0.4)             # shaft, ends buried in plate and cap
    r0, r1, r2 = _sq(bm, 5.5, 326.0), _sq(bm, 5.5, 327.5), _sq(bm, 4.0, 329.0)
    P.bridge(bm, r0, r1)
    P.bridge(bm, r1, r2)
    P.cap(bm, r0[::-1])
    P.cap(bm, r2)
    P.w_loop(bm, r1, 0.4)
    P.w_loop(bm, r2, 0.3)
    P.box(bm, -9.0, 9.0, -9.0, 9.0, 0.0, 1.5, mat=1, w=0.4)               # base plate
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            _bolt(bm, (sx * 7.0, sy * 7.0, 1.2), (0.0, 0.0, 1.0), r=1.3, h=1.8, mat=1)
    return _fin(bm, name, mats, coll, bevel=0.8, segs=1)


# --------------------------------------------------------------------------
def _oct(half, cut):
    return P.octagon(2.0 * half, 2.0 * half, cut, cx=0.0, z0=-half)        # plan (x, y) outline about the centre


def build_fountain(coll, mats, name="SM_Pound_Fountain_A"):
    """Square basin with cut corners, a round bowl on a pedestal, a finial and two water surfaces."""
    bm = bmesh.new()
    CO, WA = 0, 1
    cut = 36.0
    c_in = P.grow_chamfer(cut, -28.0)                   # the inner outline offset 28 inward: its cut shrinks to match
    spec = [(170.0, cut, 0.0), (170.0, cut, 38.0), (173.0, P.grow_chamfer(cut, 3.0), 38.0), (173.0, P.grow_chamfer(cut, 3.0), 44.0),
            (139.0, P.grow_chamfer(c_in, -3.0), 44.0), (139.0, P.grow_chamfer(c_in, -3.0), 38.0),
            (142.0, c_in, 38.0), (142.0, c_in, 6.0)]
    loops = [P.loop_xy(bm, _oct(h, c), z) for h, c, z in spec]
    for a, b in zip(loops, loops[1:]):
        P.bridge(bm, a, b, CO)
    P.cap(bm, loops[0][::-1], CO)                       # underside
    P.cap(bm, loops[-1], CO)                            # basin floor, z 6
    P.w_loop(bm, loops[3], 0.7)                         # coping top edges
    P.w_loop(bm, loops[4], 0.7)
    # water in the basin: a thin octagon slab z 30..32, edges buried in the wall (inner face at 142)
    w_in = P.grow_chamfer(c_in, 1.0)
    wl = [P.loop_xy(bm, _oct(143.0, w_in), z) for z in (30.0, 32.0)]
    P.bridge(bm, wl[0], wl[1], WA)
    P.cap(bm, wl[0][::-1], WA)
    P.cap(bm, wl[1], WA)
    # pedestal and bowl: one closed lathe about the centre
    prof = [(0.0, 5.0), (30.0, 5.0), (30.0, 18.0), (24.0, 20.0), (20.0, 24.0), (16.0, 120.0), (23.0, 122.0), (26.0, 126.0),
            (24.0, 128.0), (17.0, 131.0), (30.0, 137.0), (52.0, 144.0), (70.0, 150.0), (74.0, 156.0), (74.0, 162.0),
            (70.0, 162.0), (60.0, 152.0), (0.0, 148.0)]
    P.lathe(bm, prof, steps=24, mat=CO)
    # upper water: a disc r 66, z 156..158, its rim buried in the bowl's inner wall
    P.lathe(bm, [(0.0, 156.0), (66.0, 156.0), (66.0, 158.0), (0.0, 158.0)], steps=24, mat=WA)
    # finial
    P.lathe(bm, [(0.0, 147.0), (7.0, 147.0), (7.0, 196.0), (9.0, 199.0), (9.0, 202.0), (7.0, 205.0), (4.0, 207.0), (0.0, 208.0)],
            steps=16, mat=CO)
    return _fin(bm, name, mats, coll, bevel=0.8, segs=1)


# --------------------------------------------------------------------------
def build_all(coll, M):
    def mm(key):
        return [M[k] for k in MATS[key]]
    return {
        "paving": build_paving(coll, mm("paving")),
        "lawn": build_lawn(coll, mm("lawn")),
        "roof_deck": build_roof_deck(coll, mm("roof_deck")),
        "dwarf_wall": build_dwarf_wall(coll, mm("dwarf_wall")),
        "eaves": build_eaves(coll, mm("eaves")),
        "eaves_cap": build_eaves_cap(coll, mm("eaves_cap")),
        "yard_wall": build_yard_wall(coll, mm("yard_wall")),
        "yard_post": build_yard_post(coll, mm("yard_post")),
        "fence": build_fence(coll, mm("fence")),
        "fence_post": build_fence_post(coll, mm("fence_post")),
        "fountain": build_fountain(coll, mm("fountain")),
    }


def build_collision(coll, assets):
    return {k: P.ucx_boxes(coll, assets[k].name, [tuple(v * N for v in bx) for bx in boxes])
            for k, boxes in COLLISION.items() if k in assets}
