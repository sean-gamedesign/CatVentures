"""What stands where in Pound_CatHolding (Phase 3, section 1) - the furnishing list read by the Unreal map
generator (Tools/Pound/unreal/pound_catholding.py).

No Unreal imports here: plain numbers. Coordinates are the BLOCK's own - X east, Y south, Z up, the hall's
north-west corner at (0, 0); the generator adds the block's place on the facility grid. Yaw in degrees. An
object's own frame is Unreal's mesh frame: x to its right, +y to its FRONT.

    hall 0..1125 x 0..1125 | service aisle x 1125..1350 | laundry, wash room, store x 1350..1800
    plant gallery above the aisle, floor at 494

The brief for the arrangement (Sean, 2026-12-15 and -16): the staff stepped away in the middle of the working
day. Nothing is square to the walls unless it is fixed to one. Each area has its own character; banks and
furnishings differ a little from one another; some shelves and surfaces are left clear on purpose, for cats;
the duct ring, the take-offs onto it and the landing strips stay free.
"""
import math

PLANT_Z = 494.0


def _local(base, lx, ly, lz=0.0, yaw=0.0):
    """A spot in an object's own frame -> a world pose (x, y, z, yaw)."""
    bx, by, bz, byaw = base
    c, s = math.cos(math.radians(byaw)), math.sin(math.radians(byaw))
    return (bx + lx * c - ly * s, by + lx * s + ly * c, bz + lz, byaw + yaw)


def layout(S, X):
    """S = the furniture manifest's "sockets", X = the fit-out manifest's. Returns [{key, x, y, z, yaw, label}]."""
    F = []
    T0, T1, T2 = S["trolley_trays"]
    SH = X.get("rack_shelves", [30.0, 110.0, 190.0, 270.0])
    TT = X.get("table_top", 127.5)
    TOWEL, BOX, TUB = S["towel_h"], S["box_h"], S["tub_h"]

    def put(key, pose, label):
        F.append({"key": key, "x": round(pose[0], 2), "y": round(pose[1], 2), "z": round(pose[2], 2), "yaw": round(pose[3], 2), "label": label})

    def tub(pose, label, lid=True):
        put("tub", pose, label)
        if lid:
            put("tub_lid", _local(pose, 1.5, 0.0, TUB, 9.0), label + "_lid")

    def trolley(pose, label, load):
        put("trolley", pose, label)
        if load == "bowls":                          # the feeding round
            put("bowl_stack", _local(pose, 30.0, 10.0, T2), label + "_bowl_stack_a")
            put("bowl_stack", _local(pose, 6.0, -12.0, T2, 40.0), label + "_bowl_stack_b")
            put("bowl", _local(pose, -24.0, 8.0, T2, 20.0), label + "_bowl")
            put("box_small", _local(pose, -20.0, 2.0, T1, 8.0), label + "_box")
            put("bowl_wide", _local(pose, 22.0, -2.0, T1), label + "_bowl_wide")
        elif load == "towels":                       # clean linen on its way round
            put("towel_stack", _local(pose, 22.0, 0.0, T2, -5.0), label + "_towel_stack_top")
            put("towel", _local(pose, -24.0, 4.0, T2, 12.0), label + "_towel_top")
            put("towel_stack", _local(pose, -20.0, -2.0, T1, 6.0), label + "_towel_stack_mid")
            put("towel", _local(pose, 24.0, 3.0, T1, -14.0), label + "_towel_mid")
        elif load == "mixed":                        # the one by the start bank: half unloaded
            put("bowl", _local(pose, 2.0, -13.0, T2, 20.0), label + "_bowl")
            put("towel", _local(pose, -26.0, 6.0, T2, 12.0), label + "_towel")
            put("bottle_spray", _local(pose, 30.0, 8.0, T2, 50.0), label + "_spray")
            put("towel_stack", _local(pose, 22.0, 0.0, T1, -5.0), label + "_towel_stack")
        # ... the bottom tray is always left clear, for a cat

    def carrier(pose, label, door=-112.0, towel=False):
        put("carrier", pose, label)
        put("carrier_door", _local(pose, S["carrier_hinge"][0], S["carrier_hinge"][1], 0.0, door), label + "_door")
        if towel:
            put("towel", _local(pose, 0.0, -12.0, 5.0, 8.0), label + "_towel")

    def rack(pose, label, items, key="rack"):
        """items: (shelf index 0..3, x along the rack, key, yaw) - whatever is not listed stays clear."""
        put(key, pose, label)
        for n, (sh, lx, k, yw) in enumerate(items):
            p = _local(pose, lx, 0.0, SH[sh], yw)
            if k == "tub":
                tub(p, "%s_%d_tub" % (label, n))
            elif k == "box2":                        # a small box on a box
                put("box", p, "%s_%d_box" % (label, n))
                put("box_small", _local(p, 2.0, 1.0, BOX, 17.0), "%s_%d_box_top" % (label, n))
            else:
                put(k, p, "%s_%d_%s" % (label, n, k))

    def shelf(pose, label, items, wide=True):
        """A wall shelf at the level of its board's top, its two brackets, and what lies on it."""
        put("shelf_wide" if wide else "shelf", pose, label)
        for i, lx in enumerate((-62.0, 62.0) if wide else (-38.0, 38.0)):
            put("shelf_bracket", _local(pose, lx, 0.0, -S["shelf_t"]), "%s_bracket_%d" % (label, i))
        for n, (lx, k, yw) in enumerate(items):
            p = _local(pose, lx, 21.0, 0.0, yw)
            if k == "tub":
                tub(p, "%s_%d_tub" % (label, n))
            else:
                put(k, p, "%s_%d_%s" % (label, n, k))

    def washer(pose, label, door):
        hx, hy, hz = S["washer_hinge"]
        put("washer", pose, label)
        if door:
            put("washer_door", _local(pose, hx, hy, hz, door), label + "_door")
        else:
            put("washer_door_closed", _local(pose, hx, hy, hz), label + "_door")

    # ================================================================ THE HALL
    # ---- the start bank, west wall: the trolley was being unloaded into these kennels
    trolley((196.0, 712.0, 0.0, 14.0), "Start_trolley", "mixed")          # by the low bank's south end: also a gentler way up onto it
    put("towel", (286.0, 536.0, 0.0, 38.0), "Start_towel_dropped")
    put("bowl_wide", (204.0, 250.0, 0.0, 0.0), "Start_water_bowl")
    put("box_small", (80.0, 252.0, 322.5, 10.0), "StartTall_box")          # the north strip of the tall bank; the south one is the landing strip
    put("bowl", (62.0, 644.0, 225.0, 30.0), "StartLow_bowl_left_on_top")
    rack((49.5, 776.0, 0.0, -90.0), "West_rack", [                          # against the window wall: the middle step of the west side's high path
        (0, -22.0, "box", 6.0), (0, 30.0, "bowl_stack", 0.0), (1, 18.0, "towel_stack", -4.0), (2, -24.0, "box_small", 12.0)], key="rack_narrow")

    # ---- the north wall: the feeding station
    put("bowl_stack", (478.0, 72.0, 127.5, 0.0), "NorthLow_bowl_stack")    # the single kennel's top is a counter
    put("bottle_spray", (538.0, 98.0, 127.5, 35.0), "NorthLow_spray")
    put("towel", (512.0, 60.0, 127.5, -8.0), "NorthLow_towel")
    put("box", (286.0, 70.0, 225.0, -6.0), "NorthBank_box")
    rack((675.0, 50.5, 0.0, 0.0), "North_rack", [
        (0, -52.0, "tub", 3.0), (0, 14.0, "tub", -4.0), (0, 62.0, "bowl_stack", 0.0),
        (1, -50.0, "box2", 5.0), (1, 6.0, "bowl_stack", 0.0), (1, 34.0, "bowl_stack", 30.0), (1, 64.0, "bowl", 10.0),
        (2, 48.0, "box_small", -10.0),                # most of this shelf, and the top, are clear
        (3, -60.0, "tub", 2.0)])
    trolley((868.0, 168.0, 0.0, -22.0), "Feed_trolley", "bowls")
    put("bucket", (972.0, 78.0, 0.0, 20.0), "North_bucket")
    put("bowl_wide", (770.0, 172.0, 0.0, 0.0), "North_bowl_on_the_floor")
    put("bowl", (738.0, 205.0, 0.0, 0.0), "North_bowl_b")
    shelf((1012.5, 15.0, 215.0, 0.0), "North_shelf", [(-52.0, "towel_stack", 4.0), (40.0, "tub", -3.0)])

    # ---- the island: two rows back to back, the cat alley between them roofed by the duct
    put("bowl", (455.0, 470.0, 322.5, 0.0), "IslandTall_bowl")
    put("towel", (452.0, 704.0, 127.5, 12.0), "IslandLow_towel")           # the low kennel's top: its south-east corner stays clear, for the hop to the table
    put("bowl_stack", (436.0, 742.0, 127.5, 0.0), "IslandLow_bowl_stack")
    put("box_open", (464.0, 636.0, 322.5, -18.0), "IslandTall_open_box")   # a nest with a view, seen from the start kennels
    put("towel", (464.0, 636.0, 323.7, -18.0), "IslandTall_open_box_towel")
    put("bowl", (690.0, 600.0, 225.0, 0.0), "IslandEast_bowl")             # the two-tier top is a landing: nothing with collision near its edges
    put("box_small", (668.0, 472.0, 322.5, 22.0), "IslandEastTall_box")
    put("bed", (546.0, 636.0, 0.0, 96.0), "Alley_bed")                     # somebody's hiding place
    put("bowl", (590.0, 596.0, 0.0, 0.0), "Alley_bowl")
    put("towel", (584.0, 728.0, 0.0, 78.0), "Alley_towel")
    put("box_small", (536.0, 766.0, 0.0, 14.0), "Alley_box")

    # ---- the island's south end: the check-in table, pushed up against the east row.
    # It is the island's way up, in steps that the cat's grab is sure of (a jump ACROSS the alley, or a held jump
    # from the floor straight at a tall face, ends in a wall cling): floor or the low kennel 127.5 -> this table
    # 127.5 -> the two-tier top 225 -> the three-tier top 322.5 -> the duct 445. The cat walks underneath it too.
    table = (655.0, 831.0, 0.0, 3.0)
    put("table", table, "Hall_table")
    put("towel", _local(table, 52.0, 10.0, TT, 14.0), "Table_towel")
    put("bottle_pump", _local(table, 62.0, -18.0, TT), "Table_soap")
    put("box", (704.0, 842.0, 0.0, 4.0), "Table_box_underneath")
    # ---- east of the island, in its shadow: arrivals waiting in their carriers
    carrier((884.0, 600.0, 0.0, 62.0), "Arrival_carrier", door=-100.0, towel=True)
    carrier((1014.0, 492.0, 0.0, -35.0), "Floor_carrier")
    put("box", (826.0, 684.0, 0.0, 30.0), "East_box")
    put("box_small", (830.0, 682.0, BOX, 8.0), "East_box_top")
    trolley((916.0, 760.0, 0.0, 98.0), "Linen_trolley", "towels")
    put("bowl_wide", (780.0, 492.0, 0.0, 0.0), "East_water_bowl")

    # ---- the quiet corner, south-west, behind the low wall
    carrier((300.0, 958.0, 0.0, 58.0), "Quiet_carrier", door=-95.0, towel=True)      # clear of the low kennel's door (2026-12-21)
    put("bed", (186.0, 952.0, 0.0, -20.0), "Quiet_bed_on_the_floor")
    put("bowl_wide", (236.0, 1004.0, 0.0, 0.0), "Quiet_water_bowl")
    put("bowl", (150.0, 936.0, 0.0, 0.0), "Quiet_bowl")
    put("towel", (70.0, 1010.0, 225.0, 6.0), "QuietBank_towel")
    shelf((112.5, 1110.0, 215.0, 180.0), "Quiet_shelf", [(-48.0, "towel_stack", -5.0), (8.0, "bottle_pump", 0.0), (52.0, "box_small", 10.0)])

    # ---- the south wall: supplies, under the pipes
    shelf((337.5, 1110.0, 215.0, 180.0), "South_shelf", [(-56.0, "tub", 4.0), (50.0, "towel", -12.0)])
    put("box", (286.0, 1066.0, 0.0, 6.0), "South_box_a")
    put("box", (290.0, 1064.0, BOX, -11.0), "South_box_b")
    put("box_small", (288.0, 1066.0, 2 * BOX, 20.0), "South_box_c")
    put("box", (352.0, 1070.0, 0.0, -4.0), "South_box_d")
    put("box_open", (392.0, 1004.0, 0.0, 28.0), "South_open_box")
    rack((790.0, 1080.75, 0.0, 180.0), "South_rack", [
        (0, -50.0, "box", 4.0), (0, 10.0, "box", -7.0), (0, 62.0, "bucket", 0.0),
        (1, -48.0, "towel_stack", 3.0), (1, 0.0, "towel_stack", -6.0), (1, 52.0, "towel", 10.0),
        (2, -56.0, "bottle_spray", 20.0), (2, -34.0, "bottle_pump", 0.0),
        (3, 58.0, "tub", -2.0)])                      # its top is the last step of the third way up onto the ducts: clear at the east end
    # the third way up, again in sure steps: table 127.5 -> the roof of the carrier left on it 189.5 -> rack top 270
    # -> the south duct 445. (A wall shelf was tried as the middle step: a jump of 100 onto one clings.)
    stable = (1000.0, 1066.0, 0.0, 4.0)
    put("table", stable, "South_table")
    carrier(_local(stable, -28.0, 0.0, TT, 90.0), "South_table_carrier", door=-100.0, towel=True)   # its door faces the rack
    put("towel", _local(stable, 56.0, 20.0, TT, 20.0), "South_table_towel")
    put("box_small", (1040.0, 1076.0, 0.0, -12.0), "South_table_box_underneath")
    put("basket", (1078.0, 926.0, 0.0, -14.0), "South_basket")
    put("towel", (1082.0, 924.0, S["basket_floor"], 24.0), "South_basket_towel")
    put("box_open", (318.0, 812.0, 0.0, -25.0), "Hall_open_box")

    # ================================================================ THE SERVICE AISLE
    put("box", (1186.0, 92.0, 0.0, 8.0), "Aisle_box_a")
    put("box_small", (1184.0, 94.0, BOX, -14.0), "Aisle_box_b")
    put("box", (1262.0, 66.0, 0.0, -5.0), "Aisle_box_c")
    shelf((1335.0, 112.5, 215.0, 90.0), "Aisle_shelf_north", [(-50.0, "tub", 2.0), (46.0, "box_small", -8.0)])
    shelf((1335.0, 787.5, 215.0, 90.0), "Aisle_shelf_south", [(-54.0, "bottle_spray", 30.0), (-30.0, "bottle_pump", 0.0), (44.0, "towel_stack", 5.0)])
    put("sign", (1262.0, 704.0, 0.0, 28.0), "WetFloor_sign")               # outside the wash room
    put("basket", (1294.0, 452.0, 0.0, 80.0), "Aisle_basket")
    put("towel", (1292.0, 450.0, S["basket_floor"], 110.0), "Aisle_basket_towel")
    put("bucket", (1176.0, 1058.0, 0.0, 0.0), "Aisle_bucket")
    put("towel", (1236.0, 610.0, 0.0, 64.0), "Aisle_towel_dropped")

    # ================================================================ THE LAUNDRY
    wy = 15.0 + 8.0 + S["washer_depth"] / 2.0       # clear of the columns that stand 7.5 proud of the wall
    washer((1525.0, wy, 0.0, 0.0), "Washer_a", 112.0)                      # open: the drum is a place to be
    washer((1629.0, wy, 0.0, 0.0), "Washer_b", 0.0)
    washer((1733.0, wy, 0.0, 0.0), "Washer_c", 70.0)
    put("towel", (1520.0, wy - 6.0, S["washer_top"], -8.0), "Washer_a_towel")
    put("bottle_spray", (1612.0, wy + 8.0, S["washer_top"], 40.0), "Washer_b_spray")
    put("box_small", (1742.0, wy - 4.0, S["washer_top"], 12.0), "Washer_c_box")
    basket = (1418.0, 66.0, 0.0, 4.0)                # the corner under the future laundry chute
    put("basket", basket, "Chute_basket")
    put("towel", _local(basket, 4.0, -2.0, S["basket_floor"], 24.0), "Chute_basket_towel_a")
    put("towel", _local(basket, -6.0, 3.0, S["basket_floor"] + TOWEL, -30.0), "Chute_basket_towel_b")
    put("towel", (1436.0, 134.0, 0.0, 52.0), "Chute_towel_on_the_floor")
    ftable = (1596.0, 288.0, 0.0, -6.0)              # the folding table
    put("table", ftable, "Laundry_table")
    put("towel_stack", _local(ftable, -48.0, 6.0, TT, 4.0), "Laundry_table_stack_a")
    put("towel_stack", _local(ftable, -4.0, -8.0, TT, -7.0), "Laundry_table_stack_b")
    put("towel", _local(ftable, 44.0, 4.0, TT, 16.0), "Laundry_table_towel")
    put("basket", (1436.0, 330.0, 0.0, -12.0), "Laundry_basket")
    put("basket", (1590.0, 300.0, 0.0, 84.0), "Laundry_basket_under_the_table")
    put("towel", (1592.0, 300.0, S["basket_floor"], 100.0), "Laundry_basket_under_the_table_towel")
    shelf((1785.0, 122.0, 215.0, 90.0), "Laundry_shelf", [(-46.0, "tub", -3.0), (20.0, "towel", 5.0)])   # washer top -> shelf -> rack top
    rack((1755.75, 306.0, 0.0, 90.0), "Laundry_rack", [
        (0, -52.0, "tub", 2.0), (0, 12.0, "tub", -5.0), (0, 62.0, "bucket", 0.0),
        (1, -44.0, "towel_stack", 4.0), (1, 6.0, "towel_stack", -3.0), (1, 54.0, "bottle_pump", 0.0),
        (2, -50.0, "box", 8.0), (2, 40.0, "towel", -10.0)])
    put("box", (1394.0, 196.0, 0.0, 10.0), "Laundry_box")

    # ================================================================ THE WASH ROOM
    sink = (1785.0, 652.0, 0.0, 90.0)
    put("sink", sink, "Sink")
    put("bottle_pump", _local(sink, -30.0, 11.0, S["sink_rim"]), "Sink_soap")
    put("bottle_spray", _local(sink, 34.0, 10.0, S["sink_rim"], 35.0), "Sink_spray")
    shelf((1785.0, 652.0, 215.0, 90.0), "Sink_shelf", [(-34.0, "box_small", 8.0), (-2.0, "towel", -6.0)], wide=False)
    put("bucket", (1740.0, 756.0, 0.0, 70.0), "Wash_bucket")
    put("bowl_wide", (1690.0, 742.0, 0.0, 0.0), "Wash_water_bowl")
    wtable = (1475.0, 845.5, 0.0, 180.0)             # against the south wall: the way into the store is underneath it
    put("table", wtable, "Wash_table")
    tub(_local(wtable, -40.0, 4.0, TT, 4.0), "Wash_table_tub", lid=False)
    put("tub_lid", _local(wtable, 8.0, -14.0, TT, 30.0), "Wash_table_tub_lid_set_aside")
    put("towel_stack", _local(wtable, 48.0, 6.0, TT, -5.0), "Wash_table_towels")
    put("bottle_pump", _local(wtable, 14.0, 22.0, TT), "Wash_table_soap")
    rack((1399.25, 750.0, 0.0, -90.0), "Wash_rack", [
        (0, -24.0, "bucket", 0.0), (0, 24.0, "tub", 3.0), (1, -20.0, "bottle_spray", 10.0), (1, 2.0, "bottle_pump", 0.0),
        (1, 30.0, "bottle_spray", -40.0), (2, 0.0, "towel_stack", 4.0), (3, -16.0, "box_small", 14.0)], key="rack_narrow")
    put("basket", (1604.0, 522.0, 0.0, 12.0), "Wash_basket")
    put("towel", (1606.0, 520.0, S["basket_floor"], 40.0), "Wash_basket_towel")
    put("towel", (1642.0, 838.0, 0.0, -20.0), "Wash_towel_on_the_floor")
    put("tub", (1566.0, 650.0, 0.0, 15.0), "Wash_tub_on_the_floor")

    # ================================================================ THE STORE (its door is shut: boxes are stacked against it)
    put("box", (1392.0, 978.0, 0.0, 3.0), "Store_door_box_a")
    put("box", (1394.0, 980.0, BOX, -8.0), "Store_door_box_b")
    put("box_small", (1392.0, 978.0, 2 * BOX, 15.0), "Store_door_box_c")
    put("box", (1396.0, 1036.0, 0.0, -5.0), "Store_door_box_d")
    put("box_small", (1394.0, 1038.0, BOX, 24.0), "Store_door_box_e")
    rack((1755.75, 1012.5, 0.0, 90.0), "Store_rack_east", [
        (0, -50.0, "box2", 4.0), (0, 20.0, "tub", -3.0), (1, -52.0, "bowl_stack", 0.0), (1, -24.0, "bowl_stack", 20.0),
        (1, 6.0, "bowl_stack", 0.0), (1, 48.0, "tub", 2.0), (2, 44.0, "box", -6.0),
        (3, -46.0, "box_open", 12.0), (3, -46.0, "towel", 12.0)])            # a nest on the top shelf
    rack((1465.0, 1080.75, 0.0, 180.0), "Store_rack_south", [
        (0, -54.0, "box", 5.0), (0, 0.0, "box", -4.0), (0, 54.0, "box", 9.0), (1, -44.0, "towel_stack", 2.0),
        (1, 4.0, "towel_stack", -5.0), (2, 50.0, "box_small", 18.0), (3, 0.0, "tub", 4.0)])
    carrier((1646.0, 962.0, 0.0, 200.0), "Store_carrier", door=-20.0)
    for i in range(3):                               # the spare beds
        put("bed", (1612.0 + 2.0 * i, 1062.0 - 1.5 * i, 6.0 * i, 8.0 * i - 6.0), "Store_bed_%d" % i)
    put("box_open", (1548.0, 962.0, 0.0, 40.0), "Store_open_box")
    put("bowl_stack", (1580.0, 1010.0, 0.0, 0.0), "Store_bowl_stack")

    # ================================================================ THE PLANT GALLERY (cats only)
    Z = PLANT_Z
    put("bed", (1298.0, 566.0, Z, 80.0), "Gallery_bed")                    # somebody has been living up here
    put("bowl", (1304.0, 618.0, Z, 0.0), "Gallery_bowl")
    put("towel", (1290.0, 512.0, Z, 20.0), "Gallery_towel")
    put("box", (1298.0, 160.0, Z, 12.0), "Gallery_box_a")
    put("box_small", (1296.0, 158.0, Z + BOX, -20.0), "Gallery_box_b")
    put("bucket", (1304.0, 906.0, Z, 0.0), "Gallery_bucket")
    put("tub", (1296.0, 1076.0, Z, 6.0), "Gallery_tub")
    put("box", (1186.0, 1082.0, Z, -8.0), "Gallery_box_c")
    put("box_small", (1178.0, 646.0, Z, 30.0), "Gallery_box_d")
    return F
