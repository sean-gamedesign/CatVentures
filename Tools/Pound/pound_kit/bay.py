"""The Pound_RoomKit corner rebuilt in Blender from kit pieces, for the review renders.  (2026-12-15)

One definition, used by build_utility.py and build_furniture.py; Tools/Pound/unreal/pound_roomkit.py builds
the same room in Unreal, so a Blender render and an Unreal capture can be set side by side. Positions are
native cm; Blender's Y is Unreal's Y negated (the hall lies at -Y from the north wall).

build()    architecture (batch 1), the two kennel banks, utilities and the high route (batch 2)
furnish()  everything in a furnishing list (batch 3) - the list itself is Tools/Pound/roomkit_furnish.py
"""
import math

import bpy

from . import arch as A
from . import kennel as K
from . import prims as P
from . import utility as U

G, T, CM = A.G, A.TIER, P.CM
HALL_H, ROOM_H, PLANT_Z = 4 * T, 2 * T, 494.0
STANDOFF = 28.0                               # a bank's back clears the columns and the dado rail
KNORTH_X = G * 1.25                           # the low bank: a quarter grid clear of the duct, as in the map
WN = A.HT                                     # 15: the inner face of a wall that stands on a grid line
DZ, LEG_X, LEG_Y, HI_Z, HI_Y = 400.0, 562.5, 337.5, 680.0, 127.5


def build(c_bay, arch, kennel, util, c_studio=None):
    """Returns {"ramp": the grille's angle, "plant_lamp": the warm light in the plant room (or None)}."""
    def put(key, x, y, z=0.0, yaw=0.0):
        return A.place(c_bay, arch[key], x, y, z, yaw)

    def uput(key, loc, rot=(0.0, 0.0, 0.0), scale=(1.0, 1.0, 1.0)):
        return U.inst(c_bay, util[key], loc, rot, scale)

    for i in range(4):
        for j in range(4):
            put("floor_drain" if j == 2 else "floor", G / 2 + G * i, -G / 2 - G * j)
            put("ceiling", G / 2 + G * i, -G / 2 - G * j, HALL_H)
    for i, j in ((1, 1), (3, 1), (1, 3), (3, 3)):
        put("light", G * i, -G / 2 - G * j, HALL_H)
    for i in range(4):                            # north wall
        x = G / 2 + G * i
        if i == 3:                                # the door to the 450 room; solid above it, where the plant room is
            put("wall_door", x, 0.0)
            put("beam", x, 0.0, 2 * T)
            put("wall_upper", x, 0.0, 2 * T)
            put("window", x, 0.0, 3 * T)
        elif i == 2:                              # solid to 450, then the hatch tier, then a solid tier the high run enters
            put("wall", x, 0.0)
            put("beam", x, 0.0, 2 * T)
            uput("wall_hatch", (x, 0.0, 2 * T))
            put("wall_upper", x, 0.0, 3 * T)
        else:
            put("wall_low", x, 0.0)
            put("window", x, 0.0, T)
            put("beam", x, 0.0, T)
            put("window", x, 0.0, 2 * T)
            put("window", x, 0.0, 3 * T)
        put("beam", x, 0.0, HALL_H)
    for j in range(4):                            # west wall: glazed, with one solid panel where the route duct ends
        y = -G / 2 - G * j
        put("wall_low", 0.0, y, 0.0, 90.0)
        put("beam", 0.0, y, T, 90.0)
        for k in (1, 2, 3):
            put("wall_upper" if (j == 1 and k == 1) else "window", 0.0, y, k * T, 90.0)
        put("beam", 0.0, y, HALL_H, 90.0)
    for j in (0, 1):                              # two bays of the east wall: the sink corner, the pipes, the high run
        y = -G / 2 - G * j
        put("wall", 4 * G, y, 0.0, 90.0)
        put("wall_upper", 4 * G, y, 2 * T, 90.0)
        put("wall_upper", 4 * G, y, 3 * T, 90.0)
        put("beam", 4 * G, y, 2 * T, 90.0)
        put("beam", 4 * G, y, HALL_H, 90.0)
    for (x, y) in [(G * i, 0.0) for i in range(5)] + [(0.0, -G * j) for j in range(1, 5)] + [(4 * G, -G), (4 * G, -2 * G)]:
        put("column", x, y)
        put("column_upper", x, y, 2 * T)
        put("column_upper", x, y, 3 * T)
    for i in (2, 3):                              # the 450 room behind the door, and the plant room over it
        x = G / 2 + G * i
        put("floor", x, G / 2)
        put("ceiling", x, G / 2, ROOM_H)
        put("wall", x, G)
        put("floor", x, G / 2, PLANT_Z)
        put("ceiling", x, G / 2, 3 * T)
        put("wall_upper", x, G, 2 * T)
    for x in (2 * G, 4 * G):
        put("wall", x, G / 2, 0.0, 90.0)
        put("wall_upper", x, G / 2, 2 * T, 90.0)
    for x in (2 * G, 3 * G, 4 * G):
        put("column", x, G)
        put("column_upper", x, G, 2 * T)
    put("light", G * 3, G / 2, ROOM_H)
    put("light", G * 3, G / 2, 3 * T)

    def bank(cols, tiers, doors, x, y, yaw):
        parts = K.assemble_bank(c_bay, kennel, cols, tiers, doors)
        root = bpy.data.objects.new("Bank_%dx%d" % (cols, tiers), None)
        c_bay.objects.link(root)
        for ob in parts:
            ob.parent = root
        root.location = (x * CM, y * CM, 0.0)
        root.rotation_euler = (0.0, 0.0, math.radians(yaw))

    bank(2, 3, {(0, 0): 0.0, (0, 1): 84.0, (0, 2): 0.0, (1, 0): 81.0, (1, 1): 0.0, (1, 2): 24.0}, STANDOFF, -G * 1.5, 90.0)
    bank(2, 2, {(0, 0): 0.0, (0, 1): 0.0, (1, 0): 84.0, (1, 1): 0.0}, KNORTH_X, -STANDOFF, 0.0)

    # ---- batch 2 (the same numbers as pound_roomkit.py)
    uput("duct", (LEG_X, -G / 2, DZ), (0.0, 0.0, 90.0))                 # route duct: out of the wall under the hatch ...
    uput("duct_elbow", (2 * G, -G, DZ), (0.0, 0.0, -90.0))              # ... round the bend ...
    uput("duct", (1.5 * G, -LEG_Y, DZ), (0.0, 0.0, 180.0))              # ... and over the 3-tier bank to the window wall
    uput("duct", (0.5 * G, -LEG_Y, DZ), (0.0, 0.0, 180.0))
    uput("duct_collar", (LEG_X, -WN, DZ), (0.0, 0.0, -90.0))
    uput("duct_collar", (WN, -LEG_Y, DZ))
    rod_top = DZ + U.CLAMP_TOP
    for (x, y, rz) in ((LEG_X, -170.0, 90.0), (1.5 * G, -LEG_Y, 0.0), (150.0, -LEG_Y, 0.0)):
        uput("duct_clamp", (x, y, DZ), (0.0, 0.0, rz))
        uput("rod", (x, y, HALL_H - 1.4), scale=(1.0, 1.0, (HALL_H - 1.4 - rod_top) / U.ROD_LEN))
        uput("rod_plate", (x, y, HALL_H))
    uput("duct", (3.5 * G, -HI_Y, HI_Z))                                 # the high run on wall brackets, as in the reference
    uput("duct_elbow", (3 * G, -WN, HI_Z), (0.0, 0.0, 180.0))
    uput("duct_collar", (LEG_X, -WN, HI_Z), (0.0, 0.0, -90.0))
    uput("duct_collar", (4 * G - WN, -HI_Y, HI_Z), (0.0, 0.0, 180.0))
    for x in (720.0, 855.0):
        uput("bracket", (x, -WN, HI_Z - U.DUCT_R - 0.3))
        uput("duct_clamp", (x, -HI_Y, HI_Z))
    hinge = (LEG_X + U.HINGE[0], U.HINGE[1], 2 * T + U.HINGE[2])        # the grille, dropped onto the duct: the ramp in
    ramp = U.ramp_angle(hinge[2] - (DZ + U.DUCT_R))
    uput("hatch_grille", hinge, (90.0 + ramp, 0.0, 0.0))
    uput("grille_wall", (LEG_X, WN, DZ), (0.0, 0.0, 180.0))             # where the duct arrives inside the 450 room
    py = -(WN + U.PIPE_OFF)
    for rx, hz in ((645.0, 345.0), (632.0, 359.0)):                     # pipes: up beside the door's column, over the door
        for key, s0, sc in U.pipe_pieces(hz - U.PIPE_LEG):
            ln = G if key == "pipe" else G / 2
            uput(key, (rx, py, s0 + sc * ln / 2), (0.0, -90.0, 0.0), (sc, 1.0, 1.0))
        uput("pipe_elbow", (rx, py, hz))
        x0 = rx + U.PIPE_LEG
        for key, s0, sc in U.pipe_pieces(4 * G - WN - x0):
            ln = G if key == "pipe" else G / 2
            uput(key, (x0 + s0 + sc * ln / 2, py, hz), scale=(sc, 1.0, 1.0))
        uput("pipe_flange", (rx, py, 0.0), (0.0, -90.0, 0.0))
        uput("pipe_flange", (4 * G - WN, py, hz), (0.0, 0.0, 180.0))
        for z in (170.0, 290.0):
            uput("pipe_clip", (rx, -WN, z), (0.0, 90.0, 0.0))
        for x in (712.5, 825.0):
            uput("pipe_clip", (x, -WN, hz))

    lamp = None
    if c_studio is not None:                      # the plant room glows warm through the hatch
        d = bpy.data.lights.new("Plant_Lamp", 'AREA')
        d.energy, d.color, d.size = 60.0, (1.0, 0.70, 0.40), 1.6
        lamp = bpy.data.objects.new("Plant_Lamp", d)
        c_studio.objects.link(lamp)
        lamp.location = (LEG_X * CM, 1.2, 6.5)
    return {"ramp": ramp, "plant_lamp": lamp}


def furnish(c_bay, entries, kits):
    """entries: roomkit_furnish.layout() - Unreal coordinates. kits = {"f": {key: object}, "k": {...}}.
    Returns the keys that had no mesh (a kit still being built)."""
    missing = []
    for e in entries:
        ob = kits[e["kit"]].get(e["key"])
        if ob is None:
            missing.append(e["key"])
            continue
        U.inst(c_bay, ob, (e["x"], -e["y"], e["z"]), (0.0, 0.0, -e["yaw"]), name=e["label"])
    return sorted(set(missing))
