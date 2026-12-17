"""Pound kit, batch 4: the pieces that join things.  (2026-12-16)

A duct tee (so the ducts can form a ring), a wall panel with a cat-sized opening at floor level, and the bolted
louvred cover that shuts such an opening until the place behind it is built.

UNITS. Like the architecture and the utilities these hang on the grid: every number is NATIVE Unreal cm,
finished through arch._fin(). Front is -Y in Blender (+Y in Unreal mesh space).

  duct_tee    equal tee, dia 90. The run lies along X, 225 long, a joint sleeve at BOTH ends (straights meet it
              plain end first); the branch leaves towards the front (-Y) and ends PLAIN at 112.5 (a straight
              meets it sleeve first). Both crowns are at the same height: the cat walks from one onto the other.
  wall_crawl  SM_Pound_Wall_225 with a clear 45 x 60 opening at the floor, steel-lined (the provisional crawl
              size of the pound's metrics: the cat passes 30 x 46).
  crawl_flap  the cover for one face of that opening. Origin on the wall's plaster face, at the floor. Its
              collision is a plug through the wall: a thin barrier alone does not stop a ledge grab.
"""
import math

import bmesh

from . import prims as P
from . import arch as A
from . import utility as U
from .arch import G, HT, _fin

CRAWL_W, CRAWL_H, CRAWL_LIN = 45.0, 60.0, 4.0
FLAP_W, FLAP_Z0, FLAP_H, FLAP_BACK, FLAP_DEP, FLAP_BAR = 51.0, 0.6, 62.0, -3.0, 2.6, 4.0

MATS = {
    "duct_tee": ("steel", "trim"),
    "wall_crawl": ("plaster", "dado", "trim"),
    "crawl_flap": ("interior", "dark", "steel"),
}

_CW = CRAWL_W / 2.0
COLLISION = {
    "duct_tee": [(-G / 2, G / 2, -U.WALK_HALF, U.WALK_HALF, -U.DUCT_R, U.DUCT_R),
                 (-U.WALK_HALF, U.WALK_HALF, -G / 2, -U.WALK_HALF, -U.DUCT_R, U.DUCT_R)],
    "wall_crawl": [(-G / 2, -_CW, -HT, HT, 0.0, A.ROOM_H), (_CW, G / 2, -HT, HT, 0.0, A.ROOM_H),
                   (-_CW, _CW, -HT, HT, CRAWL_H, A.ROOM_H)],
    "crawl_flap": [(-_CW, _CW, FLAP_BACK, 2 * HT + 3.0, 0.0, CRAWL_H)],
}

SOCKETS = {"crawl_opening": [CRAWL_W, CRAWL_H], "crawl_lining_proud": 3.0}


# --------------------------------------------------------------------------
def build_duct_tee(coll, mats, name="SM_Pound_Duct_Tee"):
    """Equal tee. Origin = where the two axes cross. Run along X with a sleeve at both ends; the branch leaves
    along -Y and ends plain. The seam of two equal round ducts is a V seen from above: it is modelled, with a
    raised bead along it like the elbow's mitres."""
    bm = bmesh.new()
    h, r, sides = G / 2.0, U.DUCT_R, 24
    prof = [(-h - U.COLLAR_OUT, U.COLLAR_R, 1), (-h + U.COLLAR_IN, U.COLLAR_R, 1), (-h + U.COLLAR_IN, r, 0)]
    for x in (-U.BEAD_PITCH, U.BEAD_PITCH):
        prof += [(x - 1.5, r, 0), (x - 0.7, r + U.BEAD_H, 0), (x + 0.7, r + U.BEAD_H, 0), (x + 1.5, r, 0)]
    prof += [(h - U.COLLAR_IN, r, 1), (h - U.COLLAR_IN, U.COLLAR_R, 1), (h + U.COLLAR_OUT, U.COLLAR_R, 1)]
    rings = U._revolve_x(bm, prof, sides=sides, caps=(1, 1))
    for i in (0, 1, -2, -1):
        P.w_loop(bm, rings[i], 1.0)
    for s in (-1.0, 1.0):                                  # each sleeve's bolted lug, underneath: the crown stays clear
        xc = s * (h - U.COLLAR_IN / 2.0 + U.COLLAR_OUT / 2.0)
        P.box(bm, xc - 4.0, xc + 4.0, -3.2, 3.2, -(U.COLLAR_R + 3.8), -(U.COLLAR_R - 0.8), mat=1, w=1.0)
        P.cylinder(bm, (xc, -4.6, -(U.COLLAR_R + 1.7)), (xc, 4.6, -(U.COLLAR_R + 1.7)), 1.2, sides=8, mat=0)

    def ring(rho, y_of):
        """A ring of the branch (axis Y); y_of(|cos|, rho) = where each point sits along the branch."""
        out = []
        for k in range(sides):
            ph = 2.0 * math.pi * k / sides
            c = math.cos(ph)
            out.append(bm.verts.new((rho * c * P.U, y_of(abs(c), rho) * P.U, rho * math.sin(ph) * P.U)))
        return out

    def seam(shift):
        return lambda c, rho: -rho * c + shift           # on the run's surface where rho = r: y = -r |cos|

    def flat(y):
        return lambda c, rho: y

    bh = U.BEAD_H
    seq = [(ring(r - 0.6, seam(2.2)), 0), (ring(r + bh, seam(1.0)), 0), (ring(r + bh, seam(-0.8)), 0), (ring(r, seam(-1.8)), 0)]
    yb = -U.BEAD_PITCH
    seq += [(ring(r, flat(yb + 1.5)), 0), (ring(r + bh, flat(yb + 0.7)), 0), (ring(r + bh, flat(yb - 0.7)), 0), (ring(r, flat(yb - 1.5)), 0)]
    seq += [(ring(r, flat(-h)), 0), (ring(r - 2.2, flat(-h)), 1), (ring(r - 2.2, flat(-h + 6.0)), 1)]     # the plain end: a dark open mouth
    for (a, m), (b, _m) in zip(seq, seq[1:]):
        P.bridge(bm, a, b, m)
    P.cap(bm, seq[0][0], 0)                                # buried inside the run
    P.cap(bm, seq[-1][0][::-1], 1)
    return _fin(bm, name, mats, coll, bevel=0.6)


# --------------------------------------------------------------------------
def build_wall_crawl(coll, mats, name="SM_Pound_Wall_Crawl_225"):
    """Full-height wall panel, dado on both faces, with a clear 45 x 60 opening at the floor in a steel lining."""
    bm = bmesh.new()
    prof, fm, w = A._wall_profile(A.ROOM_H)
    rough = _CW + CRAWL_LIN
    zt = CRAWL_H + CRAWL_LIN
    A._extrude_x(bm, prof, -G / 2, -rough, fm, w)
    A._extrude_x(bm, prof, rough, G / 2, fm, w)
    d, r = HT + A.PROUD, HT + A.PROUD + A.RAIL_P            # the wall over the opening keeps the dado and the rail
    front = [(-d, zt), (-d, A.DADO), (-r, A.DADO), (-r, A.DADO + A.RAIL_H), (-HT, A.DADO + A.RAIL_H + A.WASH), (-HT, A.ROOM_H)]
    over = front + [(-y, z) for (y, z) in reversed(front)]
    A._extrude_x(bm, over, -rough, rough, [1, 2, 2, 2, 0, 0, 0, 2, 2, 2, 1, 1], {2: 1.0, 3: 1.0, 8: 1.0, 9: 1.0})
    ld = HT + SOCKETS["crawl_lining_proud"]
    P.box(bm, -rough, -_CW, -ld, ld, 0.0, zt, mat=2, w=0.8)
    P.box(bm, _CW, rough, -ld, ld, 0.0, zt, mat=2, w=0.8)
    P.box(bm, -_CW, _CW, -ld, ld, CRAWL_H, zt, mat=2, w=0.8)
    return _fin(bm, name, mats, coll, bevel=0.8)


def build_crawl_flap(coll, mats, name="SM_Pound_Crawl_Flap"):
    """Bolted louvred cover over a crawl opening. Origin on the wall's plaster face at the floor, centred;
    it sits on the lining, which stands 3 proud. Front at -Y."""
    bm = bmesh.new()
    LG, DK, ST = 0, 1, 2
    yb, yf = FLAP_BACK, FLAP_BACK - FLAP_DEP
    outer = P.octagon(FLAP_W, FLAP_H, 2.4, z0=FLAP_Z0)
    inner = P.octagon(FLAP_W - 2 * FLAP_BAR, FLAP_H - 2 * FLAP_BAR, 1.0, z0=FLAP_Z0 + FLAP_BAR)
    OB, OF = P.add_loop(bm, outer, yb), P.add_loop(bm, outer, yf)
    IF, IB = P.add_loop(bm, inner, yf), P.add_loop(bm, inner, yb - 0.5)
    P.cap(bm, OB, LG)
    P.bridge(bm, OB, OF, LG)
    P.bridge(bm, OF, IF, LG)
    P.bridge(bm, IF, IB, LG)
    P.cap(bm, IB[::-1], DK)
    P.w_loop(bm, OF, 0.9)
    P.w_loop(bm, IF, 0.6)
    xi = FLAP_W / 2.0 - FLAP_BAR
    U._louvres(bm, -xi + 0.3, xi - 0.3, FLAP_Z0 + FLAP_BAR + 0.5, FLAP_Z0 + FLAP_H - FLAP_BAR - 0.5, yb - 0.7, yf + 0.4, 9, LG, t=0.9)
    for sx in (-1.0, 1.0):
        for sz in (FLAP_Z0 + 2.0, FLAP_Z0 + FLAP_H - 2.0):
            U._bolt(bm, (sx * (FLAP_W / 2.0 - 5.5), yf, sz), (0.0, -1.0, 0.0), r=0.9, h=0.5, mat=ST)
    return _fin(bm, name, mats, coll, bevel=0.8)


# --------------------------------------------------------------------------
def build_all(coll, M):
    def mm(key):
        return [M[k] for k in MATS[key]]
    return {
        "duct_tee": build_duct_tee(coll, mm("duct_tee")),
        "wall_crawl": build_wall_crawl(coll, mm("wall_crawl")),
        "crawl_flap": build_crawl_flap(coll, mm("crawl_flap")),
    }


def build_collision(coll, assets):
    return {k: P.ucx_boxes(coll, assets[k].name, [tuple(v * A.N for v in bx) for bx in boxes])
            for k, boxes in COLLISION.items() if k in assets}
