"""What stands where in Pound_RoomKit (kit batch 3) - ONE list, read by both the Blender review bay
(build_furniture.py, through pound_kit/bay.py) and the Unreal map generator (pound_roomkit.py).

No Blender or Unreal imports here: plain numbers. Coordinates are UNREAL's - X right, +Y into the hall (the
north wall is on Y = 0, the laundry behind it at negative Y), Z up, yaw in degrees. An object's own frame is
Unreal's mesh frame: x to its right, +y to its FRONT.

The brief for the arrangement (Sean, 2026-12-15): the staff stepped away in the middle of the working day.
Nothing is square to the walls unless it is fixed to one; some shelves and surfaces are left clear on purpose,
for cats; the duct route and the landing strip on the tall bank stay free.
"""
import math


def _local(base, lx, ly, lz=0.0, yaw=0.0):
    """A spot in an object's own frame -> a world pose (x, y, z, yaw)."""
    bx, by, bz, byaw = base
    c, s = math.cos(math.radians(byaw)), math.sin(math.radians(byaw))
    return (bx + lx * c - ly * s, by + lx * s + ly * c, bz + lz, byaw + yaw)


def layout(S):
    """S = the furniture manifest's "sockets". Returns [{key, kit, x, y, z, yaw, label}]; kit "f" = furniture
    and props, "k" = the kennel kit."""
    F = []

    def put(key, pose, label, kit="f"):
        F.append({"key": key, "kit": kit, "x": round(pose[0], 2), "y": round(pose[1], 2), "z": round(pose[2], 2), "yaw": round(pose[3], 2), "label": label})

    # ---------------------------------------------------------------- the hall
    trolley = (238.0, 192.0, 0.0, -7.0)            # left askew in front of the low bank: also a gentler way up onto it
    t0, t1, t2 = S["trolley_trays"]
    put("trolley", trolley, "Trolley")
    put("bowl_stack", _local(trolley, 30.0, 12.0, t2), "Trolley_bowl_stack")
    put("bowl", _local(trolley, 2.0, -13.0, t2, 20.0), "Trolley_bowl", kit="k")
    put("towel", _local(trolley, -26.0, 6.0, t2, 12.0), "Trolley_towel_top")
    put("towel_stack", _local(trolley, 22.0, 0.0, t1, -5.0), "Trolley_towel_stack")
    put("towel", _local(trolley, -22.0, 3.0, t1, 14.0), "Trolley_towel_a")
    put("towel", _local(trolley, -21.0, 2.0, t1 + S["towel_h"], -9.0), "Trolley_towel_b")
    # ... and its bottom tray is left clear, for a cat
    put("towel", (176.0, 262.0, 0.0, 38.0), "Towel_dropped")
    carrier = (455.0, 345.0, 0.0, -40.0)           # left open on the floor, its door swung right back
    put("carrier", carrier, "Carrier")
    put("carrier_door", _local(carrier, S["carrier_hinge"][0], S["carrier_hinge"][1], 0.0, -112.0), "Carrier_door")
    put("bowl", (300.0, 124.0, 225.0, 0.0), "Bank_bowl_on_the_edge", kit="k")
    put("box_small", (78.0, 260.0, 322.5, 10.0), "TallBank_box")        # the north strip: the south one is the landing strip
    put("box", (95.0, 560.0, 0.0, 12.0), "Box_stack_a")
    put("box_small", (93.0, 562.0, S["box_h"], -18.0), "Box_stack_b")
    put("box_open", (300.0, 600.0, 0.0, -25.0), "Box_open")
    put("sign", (690.0, 400.0, 0.0, 25.0), "WetFloor_sign")

    # ---------------------------------------------------------------- the sink corner, on the east wall by the door
    sink = (885.0, 140.0, 0.0, 90.0)
    put("sink", sink, "Sink")
    put("bottle_pump", _local(sink, -30.0, 11.0, S["sink_rim"]), "Sink_soap")
    put("bottle_spray", _local(sink, 34.0, 10.0, S["sink_rim"], 35.0), "Sink_spray")
    put("bucket", (845.0, 238.0, 0.0, 70.0), "Bucket")
    put("bowl_wide", (790.0, 222.0, 0.0, 0.0), "Water_bowl")
    shelf_s = (885.0, 140.0, 215.0, 90.0)
    put("shelf", shelf_s, "Sink_shelf")
    for i, lx in enumerate((-38.0, 38.0)):
        put("shelf_bracket", _local(shelf_s, lx, 0.0, -S["shelf_t"]), "Sink_shelf_bracket_%d" % i)
    put("box_small", _local(shelf_s, -34.0, 21.0, 0.0, 8.0), "Sink_shelf_box")
    put("towel", _local(shelf_s, -2.0, 21.0, 0.0, -6.0), "Sink_shelf_towel")
    # ... the rest of that shelf is clear

    # ---------------------------------------------------------------- the laundry (the 450 room behind the door)
    wy = -210.0 + 8.0 + S["washer_depth"] / 2.0    # clear of the column that stands 7.5 proud of the back wall
    washer_a, washer_b = (790.0, wy, 0.0, 0.0), (684.0, wy, 0.0, 0.0)
    hx, hy, hz = S["washer_hinge"]
    put("washer", washer_a, "Washer_a")            # framed by the doorway, its door open: the drum is a place to be
    put("washer_door", _local(washer_a, hx, hy, hz, 108.0), "Washer_a_door")
    put("washer", washer_b, "Washer_b")
    put("washer_door_closed", _local(washer_b, hx, hy, hz), "Washer_b_door")
    shelf_r = (791.0, -210.0, 215.0, 0.0)          # between the column and the east wall, over washer A
    put("shelf_wide", shelf_r, "Laundry_shelf_right")
    for i, lx in enumerate((-62.0, 62.0)):
        put("shelf_bracket", _local(shelf_r, lx, 0.0, -S["shelf_t"]), "Laundry_shelf_right_bracket_%d" % i)
    put("tub", _local(shelf_r, 52.0, 21.0, 0.0, -3.0), "Laundry_tub")
    put("tub_lid", _local(shelf_r, 53.5, 21.0, S["tub_h"], 9.0), "Laundry_tub_lid")
    put("towel", _local(shelf_r, -62.0, 21.0, 0.0, 5.0), "Laundry_shelf_towel")
    shelf_l = (575.0, -210.0, 215.0, 0.0)          # left of the column
    put("shelf", shelf_l, "Laundry_shelf_left")
    for i, lx in enumerate((-38.0, 38.0)):
        put("shelf_bracket", _local(shelf_l, lx, 0.0, -S["shelf_t"]), "Laundry_shelf_left_bracket_%d" % i)
    put("towel_stack", _local(shelf_l, -30.0, 21.0, 0.0, 4.0), "Laundry_shelf_towels")
    # ... both shelves keep a clear stretch
    basket_a = (592.0, -150.0, 0.0, -12.0)
    put("basket", basket_a, "Basket_a")
    put("towel", _local(basket_a, 4.0, -2.0, S["basket_floor"], 24.0), "Basket_a_towel")
    put("basket", (700.0, -62.0, 0.0, 24.0), "Basket_b")
    put("box", (508.0, -176.0, 0.0, 4.0), "Laundry_box_a")
    put("box_small", (510.0, -174.0, S["box_h"], 22.0), "Laundry_box_b")
    put("bottle_spray", (668.0, wy + 6.0, S["washer_top"], 40.0), "Washer_b_spray")
    put("towel", (800.0, wy - 8.0, S["washer_top"], -8.0), "Washer_a_towel")

    # ---------------------------------------------------------------- the plant room: a little storage, seen through the hatch
    put("box", (700.0, -150.0, 494.0, 15.0), "Plant_box_a")
    put("box_small", (760.0, -110.0, 494.0, -30.0), "Plant_box_b")
    return F
