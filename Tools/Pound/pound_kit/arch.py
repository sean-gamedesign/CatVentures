"""Pound kit, batch 1: the architecture.  (2026-12-15)

Floor (tiles, linear drain), walls with a painted dado and rail, a door panel, an industrial window bay,
columns, beams, ceiling and a ceiling light. Everything snaps to one grid: 225 in plan, 225 in height.

UNITS. Unlike the kennel (objects, written at 2x and scaled by the kit's world scale), these pieces are
SPACE, and space is sized by the cat: every number in this file is NATIVE Unreal cm, the number that is
in the pound's metrics and that the piece measures in Unreal. prims works in authoring units, so each
builder finishes through _fin(), which rescales once.

Provisional metrics used here (Sean, 2026-12-15, to be refined in the built rooms):
  grid 225 | room ceiling 450 | hall 675 or 900 (tiers of 225) | wall 30 thick | clear door 135 x 307.5
  dado rail top 127.5 = the top of a 1-tier kennel bank, so the rail and the first kennel junction line up.

Placement: walls, door panels and windows are centred on their grid line (y from -15 to +15) and are the
same on both faces, so one piece serves the room on either side. A column (45 x 45) stands on every grid
node that a wall ends or turns at; wall ends disappear into it.
"""
import math

import bmesh
import bpy

from . import prims as P

N = 1.0 / P.KS            # native cm -> the authoring units prims builds in
G = 225.0                 # plan grid = wall panel width
TIER = 225.0              # height module
ROOM_H = 2 * TIER         # 450
T = 30.0                  # wall thickness
HT = T / 2.0
DADO = 120.0              # top of the painted dado field
RAIL_H = 7.5              # dado rail: 120 .. 127.5
PROUD = 1.6               # the dado stands this far proud of the plaster
RAIL_P = 2.4              # the rail stands this far proud of the dado
COVE = 8.0                # sanitary cove where the wall meets the floor
WASH = 1.5                # the rail's top slopes back to the plaster over this height
COL = 45.0                # column, square
COL_CUT = 5.0             # its corner cut (the kit's 45-degree language)
DOOR_W, DOOR_H = 135.0, 307.5          # CLEAR opening
LINING = 10.0             # door lining thickness (the rough opening is this much bigger each side)
CASING = 9.0              # flat casing beyond the lining, on both faces
CASING_P = 4.2            # casing stands this far proud of the plaster (clears the rail)
BEAM_W, BEAM_H, BEAM_CUT = 36.0, 40.0, 6.0
FLOOR_T = 12.0
TILES = 4                 # tiles per module, each way (56.25)
JOINT, GROUT_D, CHAMF = 1.4, 0.4, 0.8
DRAIN_W = 22.5
CEIL_T = 8.0
SILL = 14.0               # window sill and head blocks
WIN_JAMB = 92.0           # outer edge of the steel frame (half width); wall piers fill the rest

# material slot order per asset: (palette key, ...)
MATS = {
    "wall": ("plaster", "dado", "trim"),
    "wall_low": ("plaster", "dado", "trim"),
    "wall_upper": ("plaster",),
    "wall_door": ("plaster", "dado", "trim"),
    "window": ("plaster", "concrete", "charcoal", "glass"),
    "column": ("plaster", "dado", "trim"),
    "column_upper": ("plaster",),
    "beam": ("concrete",),
    "floor": ("tile", "grout"),
    "floor_drain": ("tile", "grout", "steel", "dark"),
    "ceiling": ("ceiling",),
    "light": ("charcoal", "lamp"),
}

# simple collision, native cm, in each mesh's own space. Flat on purpose: a rail 4 cm proud is nothing
# to stand on, and the cat must not snag on it.
COLLISION = {
    "wall": [(-G / 2, G / 2, -HT, HT, 0.0, ROOM_H)],
    "wall_low": [(-G / 2, G / 2, -HT, HT, 0.0, TIER)],
    "wall_upper": [(-G / 2, G / 2, -HT, HT, 0.0, TIER)],
    "wall_door": [(-G / 2, -DOOR_W / 2, -HT, HT, 0.0, ROOM_H), (DOOR_W / 2, G / 2, -HT, HT, 0.0, ROOM_H),
                  (-DOOR_W / 2, DOOR_W / 2, -HT, HT, DOOR_H, ROOM_H)],
    "window": [(-G / 2, G / 2, -HT, HT, 0.0, TIER)],
    "column": [(-COL / 2, COL / 2, -COL / 2, COL / 2, 0.0, ROOM_H)],
    "column_upper": [(-COL / 2, COL / 2, -COL / 2, COL / 2, 0.0, TIER)],
    "beam": [(-G / 2, G / 2, -BEAM_W / 2, BEAM_W / 2, -BEAM_H, 0.0)],
    "floor": [(-G / 2, G / 2, -G / 2, G / 2, -FLOOR_T, 0.0)],
    "floor_drain": [(-G / 2, G / 2, -G / 2, G / 2, -FLOOR_T, 0.0)],
    "ceiling": [(-G / 2, G / 2, -G / 2, G / 2, 0.0, CEIL_T)],
}


def _fin(bm, name, mats, coll, bevel=None, segs=2, sharp_deg=40.0):
    """Native cm -> authoring units, then the kit's usual Bevel + Weighted Normal stack."""
    bmesh.ops.scale(bm, vec=(N, N, N), verts=bm.verts[:])
    return P.to_object(bm, name, mats, coll, bevel=(bevel * N) if bevel else None, segs=segs, sharp_deg=sharp_deg)


def _extrude_x(bm, prof, x0, x1, face_mats, weights=None):
    """A closed (y, z) outline swept from x0 to x1. face_mats[i] is the face from point i to i+1;
    weights {i: w} puts a bevel weight on the long edge through point i."""
    la = [bm.verts.new((x0 * P.U, y * P.U, z * P.U)) for y, z in prof]
    lb = [bm.verts.new((x1 * P.U, y * P.U, z * P.U)) for y, z in prof]
    n = len(prof)
    for i in range(n):
        j = (i + 1) % n
        f = bm.faces.new((la[i], la[j], lb[j], lb[i]))
        f.material_index = face_mats[i]
    P.cap(bm, la, face_mats[-1])
    P.cap(bm, lb[::-1], face_mats[-1])
    for i, w in (weights or {}).items():
        P.w_rungs(bm, [la[i]], [lb[i]], w)
    return la, lb


def _wall_profile(h):
    """Both faces alike: cove, dado field, rail with a sloped top, plaster above."""
    d, r = HT + PROUD, HT + PROUD + RAIL_P
    front = [(-(d + COVE), 0.0), (-d, COVE), (-d, DADO), (-r, DADO), (-r, DADO + RAIL_H), (-HT, DADO + RAIL_H + WASH), (-HT, h)]
    back = [(-y, z) for (y, z) in reversed(front)]
    prof = front + back
    #        cove dado  under rail  wash plaster  top   plaster wash rail under dado cove  bottom
    mats = [1,   1,    2,    2,    2,   0,       0,    0,      2,   2,   2,    1,   1,    1]
    weights = {1: 1.0, 3: 1.0, 4: 1.0, 9: 1.0, 10: 1.0, 12: 1.0}
    return prof, mats, weights


def build_wall(coll, mats, name="SM_Pound_Wall_225", h=ROOM_H):
    """Full-height wall panel with the dado on both faces."""
    bm = bmesh.new()
    prof, fm, w = _wall_profile(h)
    _extrude_x(bm, prof, -G / 2, G / 2, fm, w)
    return _fin(bm, name, mats, coll, bevel=0.8)


def build_wall_upper(coll, mats, name="SM_Pound_Wall_Upper_225"):
    """Plain plaster tier for above the room height (450-675, 675-900)."""
    bm = bmesh.new()
    P.box(bm, -G / 2, G / 2, -HT, HT, 0.0, TIER, mat=0)
    return _fin(bm, name, mats, coll)


def build_wall_door(coll, mats, name="SM_Pound_Wall_Door_225"):
    """Wall panel with a clear 135 x 307.5 opening: lining, and a flat casing on both faces."""
    bm = bmesh.new()
    prof, fm, w = _wall_profile(ROOM_H)
    rough = DOOR_W / 2 + LINING                       # half the rough opening
    _extrude_x(bm, prof, -G / 2, -rough, fm, w)
    _extrude_x(bm, prof, rough, G / 2, fm, w)
    P.box(bm, -rough, rough, -HT, HT, DOOR_H + LINING, ROOM_H, mat=0)           # the wall over the opening
    ld = HT + 3.0                                     # the lining stands 3 proud of the plaster
    P.box(bm, -rough, -DOOR_W / 2, -ld, ld, 0.0, DOOR_H + LINING, mat=2, w=0.8)
    P.box(bm, DOOR_W / 2, rough, -ld, ld, 0.0, DOOR_H + LINING, mat=2, w=0.8)
    P.box(bm, -DOOR_W / 2, DOOR_W / 2, -ld, ld, DOOR_H, DOOR_H + LINING, mat=2, w=0.8)
    cp, co = HT + CASING_P, rough + CASING            # casing: a flat band round the lining, both faces
    for s in (-1.0, 1.0):
        y0, y1 = sorted((s * (HT - 0.5), s * cp))
        P.box(bm, -co, -rough, y0, y1, 0.0, DOOR_H + LINING + CASING, mat=2, w=0.6)
        P.box(bm, rough, co, y0, y1, 0.0, DOOR_H + LINING + CASING, mat=2, w=0.6)
        P.box(bm, -rough, rough, y0, y1, DOOR_H + LINING, DOOR_H + LINING + CASING, mat=2, w=0.6)
    return _fin(bm, name, mats, coll, bevel=0.8)


def _ring(bm, half, cut, z):
    """Square (with corner cuts) plan outline at height z, counter-clockwise from above."""
    h, c = half, cut
    pts = [(-h + c, -h), (h - c, -h), (h, -h + c), (h, h - c), (h - c, h), (-h + c, h), (-h, h - c), (-h, -h + c)]
    return [bm.verts.new((x * P.U, y * P.U, z * P.U)) for x, y in pts]


def build_column(coll, mats, name="SM_Pound_Column_450", h=ROOM_H):
    """Square column with the same cove, dado and rail as the walls, corners cut at 45 degrees."""
    bm = bmesh.new()
    hc = COL / 2
    steps = [  # (extra half-width, z, material of the band ABOVE this ring)
        (PROUD + COVE, 0.0, 1), (PROUD, COVE, 1), (PROUD, DADO, 2), (PROUD + RAIL_P, DADO, 2),
        (PROUD + RAIL_P, DADO + RAIL_H, 2), (0.0, DADO + RAIL_H + WASH, 0), (0.0, h, 0)]
    rings = [_ring(bm, hc + e, P.grow_chamfer(COL_CUT, e), z) for e, z, _ in steps]
    for (a, b), (_, _, m) in zip(zip(rings, rings[1:]), steps):
        P.bridge(bm, a, b, mat=m)
    P.cap(bm, rings[0][::-1], 1)
    P.cap(bm, rings[-1], 0)
    for i in (1, 3, 4):                               # cove top, rail lower and upper edges
        P.w_loop(bm, rings[i], 1.0)
    for a, b in zip(rings, rings[1:]):                # the eight vertical arrises, a little softer than sharp
        P.w_rungs(bm, a, b, 0.6)
    return _fin(bm, name, mats, coll, bevel=0.8)


def build_column_upper(coll, mats, name="SM_Pound_Column_Upper_225"):
    """Plain column tier for above the room height."""
    bm = bmesh.new()
    a, b = _ring(bm, COL / 2, COL_CUT, 0.0), _ring(bm, COL / 2, COL_CUT, TIER)
    P.bridge(bm, a, b, mat=0)
    P.cap(bm, a[::-1], 0)
    P.cap(bm, b, 0)
    P.w_rungs(bm, a, b, 0.6)
    return _fin(bm, name, mats, coll, bevel=0.8)


def build_beam(coll, mats, name="SM_Pound_Beam_225"):
    """Concrete beam / string course, 225 long. Origin on its TOP face: it hangs below a tier line."""
    bm = bmesh.new()
    hw = BEAM_W / 2
    prof = [(-hw, 0.0), (-hw, -(BEAM_H - BEAM_CUT)), (-(hw - BEAM_CUT), -BEAM_H), (hw - BEAM_CUT, -BEAM_H),
            (hw, -(BEAM_H - BEAM_CUT)), (hw, 0.0)]
    _extrude_x(bm, prof, -G / 2, G / 2, [0] * 6, {1: 1.0, 2: 1.0, 3: 1.0, 4: 1.0})
    return _fin(bm, name, mats, coll, bevel=0.7)


def build_window(coll, mats, name="SM_Pound_Window_225"):
    """Industrial window bay, one tier: concrete sill and head, steel frame with 4 x 3 tall panes."""
    bm = bmesh.new()
    PL, CO, ST, GL = 0, 1, 2, 3
    P.box(bm, -G / 2, G / 2, -(HT + 2.0), HT + 2.0, 0.0, SILL, mat=CO, w=1.0)             # sill, 2 proud both faces
    P.box(bm, -G / 2, G / 2, -(HT + 2.0), HT + 2.0, TIER - SILL, TIER, mat=CO, w=1.0)     # head
    P.box(bm, -G / 2, -WIN_JAMB, -HT, HT, SILL, TIER - SILL, mat=PL)                      # wall piers
    P.box(bm, WIN_JAMB, G / 2, -HT, HT, SILL, TIER - SILL, mat=PL)
    fw, fd = 6.0, 3.0                                 # frame member: width, half depth
    z0, z1 = SILL, TIER - SILL
    P.box(bm, -WIN_JAMB, -WIN_JAMB + fw, -fd, fd, z0, z1, mat=ST, w=0.8)                  # jambs
    P.box(bm, WIN_JAMB - fw, WIN_JAMB, -fd, fd, z0, z1, mat=ST, w=0.8)
    xi = WIN_JAMB - fw
    P.box(bm, -xi, xi, -fd, fd, z0, z0 + fw, mat=ST, w=0.8)                               # bottom and top rails
    P.box(bm, -xi, xi, -fd, fd, z1 - fw, z1, mat=ST, w=0.8)
    gz0, gz1 = z0 + fw, z1 - fw
    cols, rows, bar = 4, 3, 3.0
    for k in range(1, cols):                          # mullions stand 0.5 proud of the transoms
        x = -xi + 2 * xi * k / cols
        P.box(bm, x - bar / 2, x + bar / 2, -2.5, 2.5, gz0, gz1, mat=ST)
    for k in range(1, rows):
        z = gz0 + (gz1 - gz0) * k / rows
        P.box(bm, -xi, xi, -2.0, 2.0, z - bar / 2, z + bar / 2, mat=ST)
    P.box(bm, -xi, xi, -0.4, 0.4, gz0, gz1, mat=GL)                                       # one pane behind the bars
    return _fin(bm, name, mats, coll, bevel=0.6)


def _tile(bm, x0, x1, y0, y1, mat):
    j, c = JOINT / 2, CHAMF
    lo = [(x0 + j, y0 + j), (x1 - j, y0 + j), (x1 - j, y1 - j), (x0 + j, y1 - j)]
    hi = [(x0 + j + c, y0 + j + c), (x1 - j - c, y0 + j + c), (x1 - j - c, y1 - j - c), (x0 + j + c, y1 - j - c)]
    la = [bm.verts.new((x * P.U, y * P.U, -GROUT_D * P.U)) for x, y in lo]
    lb = [bm.verts.new((x * P.U, y * P.U, 0.0)) for x, y in hi]
    P.bridge(bm, la, lb, mat=mat)
    P.cap(bm, lb, mat)
    P.cap(bm, la[::-1], mat)


def build_floor(coll, mats, name="SM_Pound_Floor_225"):
    """Tiled floor module: 4 x 4 tiles with modelled joints. Top of the tiles is z = 0."""
    bm = bmesh.new()
    h, s = G / 2, G / TILES
    P.box(bm, -h, h, -h, h, -FLOOR_T, -GROUT_D, mat=1)
    for i in range(TILES):
        for k in range(TILES):
            _tile(bm, -h + i * s, -h + (i + 1) * s, -h + k * s, -h + (k + 1) * s, 0)
    return _fin(bm, name, mats, coll, sharp_deg=40.0)


def build_floor_drain(coll, mats, name="SM_Pound_Floor_Drain_225"):
    """Floor module with a linear drain along X on its centre line: recessed trough, slotted steel grate."""
    bm = bmesh.new()
    TI, GR, ST, DK = 0, 1, 2, 3
    h, s, dw = G / 2, G / TILES, DRAIN_W / 2
    P.box(bm, -h, h, -h, -dw, -FLOOR_T, -GROUT_D, mat=GR)
    P.box(bm, -h, h, dw, h, -FLOOR_T, -GROUT_D, mat=GR)
    P.box(bm, -h, h, -dw, dw, -FLOOR_T, -6.0, mat=DK)                                    # trough bottom
    rows = ((-h, -(h + dw) / 2), (-(h + dw) / 2, -dw), (dw, (h + dw) / 2), ((h + dw) / 2, h))
    for i in range(TILES):
        for (y0, y1) in rows:
            _tile(bm, -h + i * s, -h + (i + 1) * s, y0, y1, TI)
    P.box(bm, -h, h, -dw, -dw + 1.2, -1.6, 0.0, mat=ST)                                  # frame angles
    P.box(bm, -h, h, dw - 1.2, dw, -1.6, 0.0, mat=ST)
    pitch, bar = 3.0, 1.7                             # fine slots: a paw must not look as if it could drop through
    n = int(G / pitch)
    for k in range(n):                                # grate bars across the channel
        x = -h + (k + 0.5) * pitch
        P.box(bm, x - bar / 2, x + bar / 2, -dw + 1.2, dw - 1.2, -1.4, -0.1, mat=ST)
    return _fin(bm, name, mats, coll, sharp_deg=40.0)


def build_ceiling(coll, mats, name="SM_Pound_Ceiling_225"):
    """Ceiling module. Origin on its underside: the visible face is z = 0, the slab goes up."""
    bm = bmesh.new()
    P.box(bm, -G / 2, G / 2, -G / 2, G / 2, 0.0, CEIL_T, mat=0)
    return _fin(bm, name, mats, coll)


def build_light(coll, mats, name="SM_Pound_CeilingLight_A"):
    """Surface-mounted light panel, 122 x 32. Origin on the ceiling plane; it hangs 5.6 below."""
    bm = bmesh.new()
    P.box(bm, -61.0, 61.0, -16.0, 16.0, -5.0, 0.0, mat=0, w=1.0)
    P.box(bm, -57.0, 57.0, -12.0, 12.0, -5.6, -4.6, mat=1)
    return _fin(bm, name, mats, coll, bevel=0.8)


def build_all(coll, M):
    """M: palette dict from studio.palette(). Returns {key: object}, each at the origin."""
    def mm(key):
        return [M[k] for k in MATS[key]]
    return {
        "wall": build_wall(coll, mm("wall")),
        # one tier high: the foot of a windowed wall, so the glazing can start at 225 (just over a 2-tier bank)
        "wall_low": build_wall(coll, mm("wall_low"), name="SM_Pound_Wall_Low_225", h=TIER),
        "wall_upper": build_wall_upper(coll, mm("wall_upper")),
        "wall_door": build_wall_door(coll, mm("wall_door")),
        "window": build_window(coll, mm("window")),
        "column": build_column(coll, mm("column")),
        "column_upper": build_column_upper(coll, mm("column_upper")),
        "beam": build_beam(coll, mm("beam")),
        "floor": build_floor(coll, mm("floor")),
        "floor_drain": build_floor_drain(coll, mm("floor_drain")),
        "ceiling": build_ceiling(coll, mm("ceiling")),
        "light": build_light(coll, mm("light")),
    }


def build_collision(coll, assets):
    """UBX_ boxes for every piece that has collision (authoring units, like every other object here)."""
    return {k: P.ucx_boxes(coll, assets[k].name, [tuple(v * N for v in bx) for bx in boxes])
            for k, boxes in COLLISION.items() if k in assets}


def place(coll, ob, x, y, z, yaw_deg=0.0, name=None):
    """A linked copy of a kit piece at a NATIVE-cm position (review scenes only)."""
    c = ob.copy()
    c.name = name or (ob.name + "_i")
    coll.objects.link(c)
    c.location = (x * P.CM, y * P.CM, z * P.CM)
    c.rotation_euler = (0.0, 0.0, math.radians(yaw_deg))
    return c
