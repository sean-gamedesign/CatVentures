"""Pound kit, batch 4: the fit-out pieces.  (2026-12-16)

Steel shelving rack (two widths from one builder), steel prep table, precast wall coping and the
flush steel door leaf (open and closed variants).

UNITS. Every number is NATIVE Unreal cm = real-world size x 1.5 (the pound's object scale), finished
through arch._fin(). Front is -Y in Blender (+Y in Unreal mesh space); origins as noted per piece.

Built for a cat (capsule 28 wide, 44 tall; it steps 10 and tap-jumps 125):
  rack      four shelves, tops at 30 / 110 / 190 / 270. Each deck is a folded steel pan with a 20-high
            fascia (the ledge the cat grabs) and a low raised rim. The back carries one X of flat braces.
  table     a prep table, top at 127.5 (a standing tap jump). Apron + four legs; nothing across the front,
            nothing low: the cat walks under.
  wall_cap  precast coping on SM_Pound_Wall_Low_225 (225 high, 30 thick). Origin at the wall's top.
  door      flush steel door leaf for SM_Pound_Wall_Door_225's 135 x 307.5 opening. Origin = hinge axis at the
            floor; closed pose runs along +X. The closed variant carries an unseen plug through the wall's
            thickness in its collision (a thin barrier alone does not stop a ledge grab).
"""
import math

import bmesh

from . import prims as P
from .arch import _extrude_x, _fin

# ---- rack
RK_W, RK_W_NARROW, RK_D = 168.75, 112.5, 52.5
RK_SHELVES = (30.0, 110.0, 190.0, 270.0)
RK_FASCIA, RK_RIM_H, RK_RIM_W = 20.0, 1.5, 2.0
RK_POST, RK_POST_TOP, RK_FOOT = 4.5, 276.0, 3.0

# ---- table
TB_W, TB_D, TB_TOP = 150.0, 75.0, 127.5
TB_SHEET, TB_APRON_H, TB_APRON_IN = 6.0, 14.0, 4.0
TB_LEG, TB_LEG_IN, TB_FOOT = 5.0, 6.0, 3.0

# ---- coping
WC_L, WC_W, WC_H = 225.0, 42.0, 7.5

# ---- door
DR_W, DR_H, DR_T = 133.0, 305.0, 6.0
DR_Z0 = 1.5

MATS = {
    "rack": ("bowl", "steel", "charcoal"),
    "rack_narrow": ("bowl", "steel", "charcoal"),
    "table": ("bowl", "steel", "charcoal"),
    "wall_cap": ("concrete",),
    "door_leaf": ("interior", "bowl", "steel", "charcoal", "glass"),
    "door_leaf_closed": ("interior", "bowl", "steel", "charcoal", "glass"),
}


def _rack_collision(w):
    return [(-w / 2.0, w / 2.0, -RK_D / 2.0, RK_D / 2.0, top - RK_FASCIA, top) for top in RK_SHELVES]


COLLISION = {
    "rack": _rack_collision(RK_W),
    "rack_narrow": _rack_collision(RK_W_NARROW),
    "table": [(-TB_W / 2.0, TB_W / 2.0, -TB_D / 2.0, TB_D / 2.0, TB_TOP - 20.0, TB_TOP)],
    "wall_cap": [(-WC_L / 2.0, WC_L / 2.0, -WC_W / 2.0, WC_W / 2.0, 0.0, WC_H)],
    "door_leaf": [(0.0, DR_W, -3.0, 3.0, 0.0, 306.5)],
    "door_leaf_closed": [(0.0, DR_W, -3.0, 3.0, 0.0, 306.5), (-1.0, 134.0, -3.0, 27.0, 0.0, 307.5)],
}

SOCKETS = {
    "rack_shelves": list(RK_SHELVES),
    "rack_depth": RK_D,
    "table_top": TB_TOP,
    "wall_cap_height": WC_H,
    "door_leaf_hinge": (0.0, 0.0, 0.0),
    "door_leaf_size": (DR_W, DR_T, 306.5),
}


# --------------------------------------------------------------------------
def _pan_loop(bm, w, d, inset, z, r=1.0):
    """One horizontal outline of a shelf deck, inset from the footprint, at height z."""
    return P.loop_xy(bm, P.rrect(w - 2 * inset, d - 2 * inset, max(0.5, r - inset * 0.5), 1), z)


def _deck(bm, w, d, top):
    """A folded steel shelf pan, one closed surface. Footprint w x d, top surface at `top`.
    Fascia 20 high all round with a pressed stiffening bead, a turned-under bottom edge, and a low
    raised rim 2 wide standing 1.5 above the deck face."""
    z0 = top - RK_FASCIA
    prof = [(1.5, z0), (0.0, z0 + 1.5), (0.0, top - 13.0), (0.7, top - 12.2), (0.7, top - 7.8), (0.0, top - 7.0),
            (0.0, top + RK_RIM_H), (RK_RIM_W, top + RK_RIM_H), (RK_RIM_W, top)]
    loops = [_pan_loop(bm, w, d, i, z) for i, z in prof]
    P.cap(bm, loops[0][::-1], 0)
    for a, b in zip(loops, loops[1:]):
        P.bridge(bm, a, b, 0)
    P.cap(bm, loops[-1], 0)
    P.w_loop(bm, loops[0], 0.5)
    P.w_loop(bm, loops[6], 0.5)
    P.w_loop(bm, loops[7], 0.35)


def _flat_brace(bm, xa, za, xb, zb, h, y0, y1, mat):
    """A flat bar from (xa, za) to (xb, zb), h tall at its square-cut ends, between planes y0 and y1."""
    pts = [(xa, za), (xb, zb), (xb, zb + h), (xa, za + h)]
    la, lb = P.add_loop(bm, pts, y0), P.add_loop(bm, pts, y1)
    P.bridge(bm, la, lb, mat)
    P.cap(bm, la[::-1], mat)
    P.cap(bm, lb, mat)


def build_rack(coll, mats, w=RK_W, name="SM_Pound_Rack_168"):
    """Steel shelving rack: four folded-steel shelves between four posts. Origin = centre of the footprint,
    on the floor. The back (+Y) carries an X of flat braces."""
    bm = bmesh.new()
    BO, ST, CH = 0, 1, 2
    hw, hd = w / 2.0, RK_D / 2.0
    for top in RK_SHELVES:
        _deck(bm, w, RK_D, top)
    px0, px1 = hw - 0.3 - RK_POST, hw - 0.3                # posts stand 0.3 inside the footprint: the fascia is proud of them
    py0, py1 = hd - 0.3 - RK_POST, hd - 0.3
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            xa, xb = sorted((sx * px0, sx * px1))
            ya, yb = sorted((sy * py0, sy * py1))
            fa, fb = sorted((sx * (px0 - 0.5), sx * (px1 + 0.2)))
            ga, gb = sorted((sy * (py0 - 0.5), sy * (py1 + 0.2)))
            P.box(bm, fa, fb, ga, gb, 0.0, RK_FOOT, mat=CH)                              # levelling foot
            P.box(bm, xa, xb, ya, yb, RK_FOOT - 0.5, RK_POST_TOP, mat=ST, w=0.4)         # post, sunk into the foot
    xa, xb = -(hw - 4.8 - 0.4), hw - 4.8 - 0.4              # the braces run between the posts' inner faces
    z_lo, z_hi, bh = 112.0, 244.0, 4.0
    _flat_brace(bm, xa, z_lo, xb, z_hi, bh, hd - 1.95, hd - 1.15, ST)
    _flat_brace(bm, xa, z_hi, xb, z_lo, bh, hd - 1.05, hd - 0.25, ST)
    return _fin(bm, name, mats, coll, bevel=0.9)


# --------------------------------------------------------------------------
def build_table(coll, mats, name="SM_Pound_Table_A"):
    """Steel prep table. Origin = centre of the footprint, on the floor. Open on all four sides below the apron
    except a stretcher between the back legs and one down each side."""
    bm = bmesh.new()
    BO, ST, CH = 0, 1, 2
    zt, zb = TB_TOP, TB_TOP - TB_SHEET                     # the sheet, 121.5 .. 127.5
    ring = [(1.2, zb, 5.0), (0.0, zb + 1.8, 5.0), (0.0, zt - 1.3, 5.0), (1.0, zt, 4.0)]
    loops = [P.loop_xy(bm, P.rrect(TB_W - 2 * i, TB_D - 2 * i, r, 2), z) for i, z, r in ring]
    P.cap(bm, loops[0][::-1], BO)
    for a, b in zip(loops, loops[1:]):
        P.bridge(bm, a, b, BO)
    P.cap(bm, loops[-1], BO)
    # the apron: a closed-section channel ring, 14 high, set in 4 from the edge, pushed 0.5 up into the sheet
    ao, ai = TB_APRON_IN, TB_APRON_IN + 3.0
    za, zc = TB_TOP - 20.0, zb + 0.5
    L = lambda i, z: P.loop_xy(bm, P.rrect(TB_W - 2 * i, TB_D - 2 * i, 3.0, 2), z)
    a0, a1, b1, b0 = L(ao, za), L(ao, zc), L(ai, zc), L(ai, za)
    for la, lb in ((a0, a1), (a1, b1), (b1, b0), (b0, a0)):
        P.bridge(bm, la, lb, ST)
    P.w_loop(bm, a0, 0.5)
    P.w_loop(bm, b0, 0.4)
    lx, ly = TB_W / 2.0 - TB_LEG_IN - TB_LEG / 2.0, TB_D / 2.0 - TB_LEG_IN - TB_LEG / 2.0
    h = TB_LEG / 2.0
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            cx, cy = sx * lx, sy * ly
            P.box(bm, cx - h - 1.0, cx + h + 1.0, cy - h - 1.0, cy + h + 1.0, 0.0, TB_FOOT, mat=CH)   # foot
            P.box(bm, cx - h, cx + h, cy - h, cy + h, TB_FOOT - 0.5, zt - TB_SHEET - 1.0, mat=ST, w=0.5)      # leg
    for sx in (-1.0, 1.0):                                  # side stretchers, front to back
        P.box(bm, sx * lx - 1.5, sx * lx + 1.5, -ly - 1.0, ly + 1.0, 58.0, 62.0, mat=ST)
    P.box(bm, -lx - 1.0, lx + 1.0, ly - 1.5, ly + 1.5, 58.0, 62.0, mat=ST)                                   # back stretcher
    return _fin(bm, name, mats, coll, bevel=0.9)


# --------------------------------------------------------------------------
def build_wall_cap(coll, mats, name="SM_Pound_Wall_Cap_225"):
    """Precast coping. Origin = the grid line at the top of the wall; underside z = 0. Plain flat ends."""
    bm = bmesh.new()
    hw = WC_W / 2.0
    prof = [(-hw + 0.6, 0.0), (-hw + 3.0, 0.0), (-hw + 3.4, 1.2), (-hw + 4.6, 1.2), (-hw + 5.0, 0.0),     # bottom (front), with the drip groove
            (hw - 5.0, 0.0), (hw - 4.6, 1.2), (hw - 3.4, 1.2), (hw - 3.0, 0.0), (hw - 0.6, 0.0),
            (hw, 0.6), (hw, WC_H - 1.2), (hw - 1.2, WC_H),
            (-hw + 1.2, WC_H), (-hw, WC_H - 1.2), (-hw, 0.6)]
    _extrude_x(bm, prof, -WC_L / 2.0, WC_L / 2.0, [0] * len(prof))
    return _fin(bm, name, mats, coll)


# --------------------------------------------------------------------------
def _rect(x0, x1, z0, z1):
    return [(x0, z0), (x1, z0), (x1, z1), (x0, z1)]


def _frame(bm, outer, inner, y0, y1, mat):
    """A flat picture-frame bead: outer and inner (x, z) outlines, a closed section from y0 to y1."""
    oa, ia = P.add_loop(bm, outer, y0), P.add_loop(bm, inner, y0)
    ob, ib = P.add_loop(bm, outer, y1), P.add_loop(bm, inner, y1)
    P.bridge(bm, oa, ia, mat)
    P.bridge(bm, ob, ib, mat)
    P.bridge(bm, ob, oa, mat)
    P.bridge(bm, ia, ib, mat)


def build_door_leaf(coll, mats, name="SM_Pound_Door_A"):
    """Flush institutional steel door. Origin = the hinge axis at the floor; closed it runs +X, front face -Y.
    Kick and push plates both faces, lever handle, a real vision opening with bead frames and a glass pane,
    three hinges on the front. The closed variant is the same mesh."""
    bm = bmesh.new()
    LF, BW, ST, CH, GL = 0, 1, 2, 3, 4
    t = DR_T / 2.0
    z0, z1 = DR_Z0, DR_Z0 + DR_H
    vx0, vx1, vz0, vz1 = 88.0, 118.0, 200.0, 262.0
    outer, inner = _rect(0.0, DR_W, z0, z1), _rect(vx0, vx1, vz0, vz1)
    OF, IF = P.add_loop(bm, outer, -t), P.add_loop(bm, inner, -t)
    OB, IB = P.add_loop(bm, outer, t), P.add_loop(bm, inner, t)
    P.bridge(bm, OF, IF, LF)
    P.bridge(bm, IB, OB, LF)
    P.bridge(bm, OB, OF, LF)
    P.bridge(bm, IF, IB, LF)
    P.w_loop(bm, OF, 0.8)
    P.w_loop(bm, OB, 0.8)
    P.box(bm, vx0 - 0.4, vx1 + 0.4, -0.4, 0.4, vz0 - 0.4, vz1 + 0.4, mat=GL)         # the pane, mid-thickness
    bead = 2.5
    for s in (-1.0, 1.0):                                                            # face-mounted fixings, both faces
        yo, yi = s * (t + 0.5), s * (t - 0.2)                                        # outer surface, buried back
        ya, yb = sorted((yo, yi))
        P.box(bm, 4.0, 129.0, ya, yb, 3.0, 39.0, mat=BW)                             # kick plate
        P.box(bm, 108.0, 126.0, ya, yb, 138.0, 186.0, mat=BW)                        # push plate
        _frame(bm, _rect(vx0 - bead + 0.6, vx1 + bead - 0.6, vz0 - bead + 0.6, vz1 + bead - 0.6),
               _rect(vx0 + 0.6, vx1 - 0.6, vz0 + 0.6, vz1 - 0.6), *sorted((s * (t + 0.6), s * (t - 0.2))), CH)
        y_boss = s * (t + 0.5)
        P.cylinder(bm, (120.0, y_boss - s * 0.2, 160.0), (120.0, s * (t + 4.5), 160.0), 2.6, sides=12, mat=ST)   # boss
        ya, yb = sorted((s * (t + 3.8), s * (t + 6.0)))
        P.box(bm, 105.0, 121.5, ya, yb, 158.2, 161.8, mat=ST, w=0.6)                 # lever, pointing back to the hinge
    for zc in (30.0, 153.0, 276.0):                                                  # hinges, on the front
        P.cylinder(bm, (-1.2, -4.4, zc - 6.0), (-1.2, -4.4, zc + 6.0), 1.6, sides=12, mat=CH, w_ends=0.3)
        P.box(bm, -0.8, 10.0, -t - 0.6, -t + 0.2, zc - 5.0, zc + 5.0, mat=CH, w=0.0)
    return _fin(bm, name, mats, coll, bevel=1.0)


# --------------------------------------------------------------------------
def build_all(coll, M):
    def mm(key):
        return [M[k] for k in MATS[key]]
    return {
        "rack": build_rack(coll, mm("rack"), RK_W, "SM_Pound_Rack_168"),
        "rack_narrow": build_rack(coll, mm("rack_narrow"), RK_W_NARROW, "SM_Pound_Rack_112"),
        "table": build_table(coll, mm("table")),
        "wall_cap": build_wall_cap(coll, mm("wall_cap")),
        "door_leaf": build_door_leaf(coll, mm("door_leaf")),
        "door_leaf_closed": build_door_leaf(coll, mm("door_leaf_closed"), name="SM_Pound_Door_A_Closed"),
    }


def build_collision(coll, assets):
    from .arch import N
    return {k: P.ucx_boxes(coll, assets[k].name, [tuple(v * N for v in bx) for bx in boxes])
            for k, boxes in COLLISION.items() if k in assets}
