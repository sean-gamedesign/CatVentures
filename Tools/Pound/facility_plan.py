"""The pound, as built: the ONE plan the whole-facility shell is generated from.  (2026-12-16)

Pure data, no Unreal: Tools/Pound/unreal/pound_facility.py reads it and derives floors, lids, walls, columns, eaves
and posts. Change a room, a height or an opening here and regenerate the zone it belongs to.

It follows the approved master plan (Docs/plans/pound-masterplan.py) with the departures Sean approved on
2026-12-16: stair B is a 2 x 3 tower on the yard side, stair C is 3 x 2 (Isolation loses a module), stair A is an
open flight inside the Main Hall, the dog wing's door is on row 14, and the back passage takes the dog hall's
north-west cell so that it reaches the cloister.

GRID. One module = 225. Cell (i, j) spans x 225 i .. 225 (i + 1) eastwards and y 225 j .. 225 (j + 1) southwards;
40 x 28 cells. An EDGE is ("v", i, j): on the line x = i, beside cell (i, j) to its east - or ("h", i, j): on the
line y = j, above cell (i, j) to its south.

STEP 1 (this file today) is the ground floor. The upper floor, stairs, roofs' fittings and basement are step 2;
what they need is reserved here (lids "upper" / "open", RESERVED).
"""
G, GW, GH = 225.0, 40, 28
ROOM_H, TIER, UPPER_TOP = 450.0, 225.0, 900.0      # room ceiling | a wall tier | where a two-storey part's walls will end
SLAB = 44.0                                        # a lid's top above its ceiling line: the upper floor and the low roofs are at 494

# Zones are regenerated one at a time. Their ORDER is who owns a shared wall: the zone listed first.
ZONES = ["CatHolding", "Garden", "MainHall", "CatWing", "Public", "Clinic", "DogWing", "ServiceYard", "Site"]
EXTERNAL = {"CatHolding": "pound_catholding.py"}   # zones another generator builds: the shell leaves their cells and walls alone

ROOMS = {}


def room(name, rects, zone, wing="cat", kind="room", h=ROOM_H, floor="tile", lid="upper", lamps="auto"):
    """kind: room | walk (roofed, open-sided) | ext (open air) | own (another generator's).
    lid:  roof  = ceiling + roof deck: nothing comes above       upper = ceiling only: an upper floor comes in step 2
          hall  = ceiling + roof deck at the room's own height   open  = no lid: a stairwell
    wing: whose dado tint the walls take (cat and service keep the kit's grey)."""
    ROOMS[name] = {"rects": rects, "zone": zone, "wing": wing, "kind": kind, "h": h, "floor": floor, "lid": lid, "lamps": lamps}


# ---------------------------------------------------------------- section 1, built by its own generator
room("CatHolding", [(2, 9, 10, 14)], "CatHolding", kind="own")
# ---------------------------------------------------------------- the cat wing
room("Intake", [(10, 9, 15, 12)], "CatWing")
room("Isolation", [(10, 12, 12, 14)], "CatWing")
room("StairC", [(12, 12, 15, 14)], "CatWing", lid="open")
room("CatCorridor", [(2, 14, 15, 15)], "CatWing", lid="roof")
room("Cattery", [(2, 15, 8, 18)], "CatWing", lid="roof")
room("Nursery", [(8, 15, 11, 18)], "CatWing", lid="roof")
room("Grooming", [(11, 15, 15, 18)], "CatWing", lid="roof")
room("Catio", [(2, 18, 8, 20)], "CatWing", kind="ext", floor="paving")
# ---------------------------------------------------------------- the Garden and its cloister
room("Cloister", [(15, 9, 25, 10), (15, 18, 25, 19), (15, 10, 16, 18), (24, 10, 25, 18)], "Garden", wing="cloister", kind="walk",
     floor="paving", lid="roof")
room("Garden", [(16, 10, 24, 18)], "Garden", kind="ext", floor="garden")
# ---------------------------------------------------------------- the public front
room("MainHall", [(15, 19, 25, 25)], "MainHall", wing="public", h=1350.0, lid="hall", lamps=None)
room("Lounge", [(8, 18, 15, 22)], "Public", wing="public", lid="roof")
room("MeetA", [(10, 22, 12, 25)], "Public", wing="public")
room("MeetB", [(12, 22, 15, 25)], "Public", wing="public")
room("FrontOffice", [(25, 19, 30, 25)], "Public", wing="public")
room("StaffLobby", [(30, 19, 34, 23)], "Public", wing="service", lid="roof")
room("Forecourt", [(13, 25, 27, 28)], "Public", kind="ext", floor="paving")
room("Alley", [(25, 18, 34, 19)], "Public", kind="ext", floor="concrete")
# ---------------------------------------------------------------- the clinic and the service side
room("Exam", [(15, 5, 19, 9)], "Clinic", wing="clinic")
room("Surgery", [(19, 5, 23, 9)], "Clinic", wing="clinic")
room("Recovery", [(23, 5, 25, 9)], "Clinic", wing="clinic")
room("BackPassage", [(15, 4, 26, 5), (25, 5, 26, 10)], "Clinic", wing="service", lid="roof")
room("Pharmacy", [(15, 1, 18, 4)], "Clinic", wing="clinic", lid="roof")
room("Workshop", [(18, 1, 22, 4)], "Clinic", wing="service", lid="roof")
room("LoadingDock", [(22, 1, 26, 4)], "Clinic", wing="service", lid="roof")
room("StairB", [(26, 5, 28, 8)], "Clinic", wing="service", lid="open")
# ---------------------------------------------------------------- the dog wing
room("DogHall", [(26, 9, 33, 10), (25, 10, 33, 15)], "DogWing", wing="dog", h=675.0, lid="hall", lamps="hall")
room("Kitchen", [(25, 15, 29, 18)], "DogWing", wing="dog")
room("FoodStore", [(29, 15, 33, 18)], "DogWing", wing="dog", lid="roof")
room("Runs", [(28, 6, 33, 9), (26, 8, 28, 9)], "DogWing", kind="ext", floor="concrete")
room("ExerciseYard", [(33, 9, 38, 18)], "DogWing", kind="ext", floor="lawn")
# ---------------------------------------------------------------- the service yard
room("ServiceYard", [(26, 1, 39, 5), (28, 5, 39, 6)], "ServiceYard", kind="ext", floor="concrete")

# cells whose lid differs from their room's
LIDS = {}
for _i in range(15, 25):
    LIDS[(_i, 9)] = "upper"                         # the north walk: the glazed bridge comes over it
for _c in ((20, 6), (21, 6), (20, 7), (21, 7)):
    LIDS[_c] = "open"                               # the surgery's viewing well: seen from the gallery above
LANTERN = (17, 20, 23, 24)                          # the Main Hall's roof is open here; the Lantern stands over it
LANTERN_TIERS = 2
# floor drains: cell -> yaw of the drain line (0 = east-west)
DRAINS = {}
for _i in range(25, 33):
    DRAINS[(_i, 10)] = 0.0
    DRAINS[(_i, 13)] = 0.0
DRAINS.update({(21, 7): 0.0, (12, 16): 0.0, (26, 16): 0.0})

# ---------------------------------------------------------------- openings
# What stands on an edge. Nothing listed = the rule: a wall between two different rooms and between a room and
# the open air; nothing between two open-air places. One letter per cell along the line:
#   W wall          N wall with a window from 225 up      D door panel (clear 135 x 307.5)     G glazed screen
#   A arch          S arch with the low wall in it         O open bay under a beam              C wall with a crawl opening
#   F fence         Y yard wall                            _ nothing
EDGES, UPPERS = {}, {}


def H(j, i0, letters):
    for k, c in enumerate(letters):
        EDGES[("h", i0 + k, j)] = c


def V(i, j0, letters):
    for k, c in enumerate(letters):
        EDGES[("v", i, j0 + k)] = c


def HU(j, i0, i1, tiers):
    """The tiers of a tall room's wall above 450, from the bottom. Nothing listed = plain wall."""
    for i in range(i0, i1):
        UPPERS[("h", i, j)] = list(tiers)


def VU(i, j0, j1, tiers):
    for j in range(j0, j1):
        UPPERS[("v", i, j)] = list(tiers)


# the lines y = j, west to east
H(1, 15, "WNW" "WNNW")                              # pharmacy, workshop: north light
H(1, 26, "Y" * 13)                                  # the service yard's north wall
H(4, 15, "WDW" "WDGW" "WOOW")                       # back passage: pharmacy, workshop, the loading dock's wide opening
H(5, 16, "D")                                       # exam room's back door
H(5, 26, "WD")                                      # stair tower: a door to the yard
H(6, 28, "FFFFF" "YYYYYY")                          # the dog runs' fence, then the yard's south wall
H(9, 10, "NNNNN")                                   # intake: north light
H(9, 15, "WNDN" "GGDW" "NW")                        # cloister north side: exam, the surgery behind glass, recovery
H(9, 26, "WW" "NCNCN")                              # dog hall north: two dog flaps into the runs
H(9, 33, "YYYYY")
H(10, 16, "SSSAASSS")                               # the north arcade
H(10, 25, "D")                                      # back passage -> dog hall
H(12, 10, "WDWDW")                                  # intake: doors to isolation and to the stair
H(14, 10, "GWWOO")                                  # corridor north: isolation behind glass, the stair hall open
H(15, 2, "WGDGGW" "WCD" "WDGW")                     # corridor south: cattery, nursery (and its cat door), grooming
H(15, 25, "WWDW")                                   # dog hall -> kitchen
H(18, 2, "WGGCGW" "WGG" "WWGW")                     # cattery -> catio (cat flap), nursery and grooming seen from the lounge
H(18, 16, "SSSAASSS")                               # the south arcade
H(18, 25, "WNDW")                                   # kitchen: back door to the alley
H(18, 33, "_YYYY")                                  # exercise yard south: open to the alley at its west end
H(19, 15, "WWGAAAAGWW")                             # Main Hall north: four arches onto the cloister
H(19, 25, "WNWNW" "WDNW")                           # front office and staff lobby onto the alley
H(20, 2, "FFFFFF")                                  # catio
H(22, 8, "NN" "GD" "GDG")                           # lounge south: the meet rooms
H(25, 10, "NW" "WNN" "WNNAAAANNW" "NNWNW")          # the south front: meet rooms, the Main Hall's four arches, the front office
H(28, 13, "F" * 14)                                 # the forecourt's railings
# the lines x = i, north to south
V(2, 14, "N" "NNN" "FF")                            # corridor end, cattery (afternoon sun), catio
V(8, 15, "WCG" "GG" "NN")                           # cattery | nursery, catio seen from the lounge, lounge west
V(10, 22, "WNW")
V(11, 15, "WDW")                                    # nursery | grooming
V(13, 25, "FFF")
V(15, 1, "WNW" "N" "WNNW")                          # pharmacy, the passage's end, exam: west light
V(15, 9, "W" "DG" "NW" "D" "WNW" "A" "GAG" "WGW")   # the cloister's west side, then the lounge and the Main Hall's west side
V(16, 10, "SSSAASSS")                               # the west arcade
V(19, 5, "WDWW")                                    # exam | surgery
V(22, 1, "WDW")                                     # workshop | dock
V(23, 5, "WDGW")                                    # surgery | recovery
V(24, 10, "SSSAASSS")                               # the east arcade
V(25, 5, "WWDW" "D" "WGGWD" "WNW" "C" "WDWGGW")     # recovery, the passage's door, the dog hall, kitchen, the alley's cat door, Main Hall east
V(26, 1, "WOO" "N" "WDW" "N" "W")                   # the dock's doors, passage end, stair tower, the passage's window
V(27, 25, "FFF")
V(28, 5, "WNW")
V(29, 6, "FFF")
V(29, 15, "WDW")                                    # kitchen | food store
V(30, 6, "FFF")
V(30, 19, "WWDWNW")                                 # front office east: the staff lobby's door
V(31, 6, "FFF")
V(32, 6, "FFF")
V(33, 6, "FFF" "WNWNWD" "WNW")                      # runs, dog hall east (the yard door on the long axis), food store
V(34, 18, "Y" "WNNW")
V(38, 9, "YYYYYFYYY")                               # the yard's east wall, a barred gate on the long axis
V(39, 1, "YYFYY")                                   # the service yard's gate
# tall rooms: above 450
HU(19, 17, 23, ["wall_upper", "window", "window", "wall_upper"])    # Main Hall north: over the cloister roof
HU(25, 16, 24, ["window", "window", "window", "wall_upper"])        # Main Hall south: the tall windows of the front
VU(15, 19, 22, ["wall_upper", "window", "window", "wall_upper"])    # Main Hall west: over the terrace; the low sun comes in here
HU(9, 26, 33, ["window"])                                           # dog hall: north clerestory
VU(33, 9, 15, ["window"])                                           # dog hall: east clerestory

# ---------------------------------------------------------------- landmarks and structure that no rule gives
TREE = (20, 14)                                     # node: both long axes pass beside it, under the crown
FOUNTAIN = (18, 12)                                 # node; the four cells round it are paved
GALLERY_COLUMNS = [(16, 20), (18, 20), (20, 20), (22, 20), (24, 20), (16, 22), (16, 24), (24, 22), (24, 24)]
GALLERY_BEAMS = {"h": [(i, 20) for i in range(16, 24)], "v": [(16, j) for j in range(20, 25)] + [(24, j) for j in range(20, 25)]}
AXES = {"west-east": ("row", 14, 2, 38), "south-north": ("column", 20, 28, 5)}     # the two long sightlines: cell row / column

# kept clear for step 2 and later sections: nothing in step 1 may stand here
RESERVED = {
    "Stair A (Main Hall, open flight)": (23, 20, 24, 23.5),
    "Stair B (service tower)": (26, 5, 28, 8),
    "Stair C (cat wing)": (12, 12, 15, 14),
    "D dumbwaiter": (25, 15, 26, 16),
    "E fire escape": (33, 16, 34, 17),
    "F laundry chute": (8, 9, 9, 10),
    "J scaffolding": (22, 10, 23, 11),
    "K storm drain": (18, 16, 19, 17),
    "L delivery ramp": (34, 1, 39, 3),
    "Surgery viewing well": (20, 6, 22, 8),
}

# ---------------------------------------------------------------- derived
CELL = {}
for _name, _r in ROOMS.items():
    for (_x0, _y0, _x1, _y1) in _r["rects"]:
        for _i in range(_x0, _x1):
            for _j in range(_y0, _y1):
                assert (_i, _j) not in CELL, "cell %s is in both %s and %s" % ((_i, _j), CELL[(_i, _j)], _name)
                CELL[(_i, _j)] = _name


def room_at(i, j):
    """Room name; "Site" for open ground inside the boundary; None outside the grid."""
    if not (0 <= i < GW and 0 <= j < GH):
        return None
    return CELL.get((i, j), "Site")


def lid_of(i, j):
    name = CELL.get((i, j))
    if not name or ROOMS[name]["kind"] in ("ext", "own"):
        return None
    return LIDS.get((i, j), ROOMS[name]["lid"])


SECTIONS = {  # the master plan's seven construction sections, for the status map in reports
    1: [(2, 9, 10, 14)], 2: [(10, 9, 15, 14), (2, 14, 15, 18), (2, 18, 8, 20)], 3: [(15, 9, 25, 19)],
    4: [(8, 18, 15, 25), (15, 19, 30, 25), (30, 19, 34, 23), (13, 25, 27, 28)], 5: [(15, 1, 26, 9)],
    6: [(25, 9, 33, 18), (26, 6, 33, 9), (33, 9, 38, 18)], 7: [(26, 1, 39, 6)]}
