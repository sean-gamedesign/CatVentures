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

LEVELS. Step 1 was the ground floor (G). Step 2 adds the upper floor (U, floor at 494), the basement (B, floor at
-494), the stair head on the roof (R, floor at 988), the three staircases, the roofs and what stands on them.
Every storey is 450 high with a 44 slab between: ground 0..450, upper 494..944, high roofs at 988.
A room belongs to one level; EDGES / EDGES_U / EDGES_B / EDGES_R say what stands on an edge at that level.
"""
G, GW, GH = 225.0, 40, 28
ROOM_H, TIER = 450.0, 225.0                        # room ceiling (a storey) | a wall tier
SLAB = 44.0                                        # a lid's top above its ceiling line: the upper floor and the low roofs are at 494
LEVELS = {"B": -(ROOM_H + SLAB), "G": 0.0, "U": ROOM_H + SLAB, "R": 2 * (ROOM_H + SLAB)}   # each level's floor

# Zones are regenerated one at a time. Their ORDER is who owns a shared wall: the zone listed first.
ZONES = ["CatHolding", "Garden", "MainHall", "CatWing", "Public", "Clinic", "DogWing", "ServiceYard", "Site",
         "CatUpper", "ClinicUpper", "PublicUpper", "Basement"]
EXTERNAL = {"CatHolding": "pound_catholding.py",   # zones another generator builds: the shell leaves their cells and walls alone
            "Lockdown": "pound_lockdown.py",       # the first encounter (2026-12-17): a layer of its own on top of section 1
            "LockStates": "pound_lockstates.py"}   # the lockdown states (2026-12-21): areas, emergency and standby lights

ROOMS = {}


def room(name, rects, zone, wing="cat", kind="room", h=ROOM_H, floor="tile", lid="upper", lamps="auto", level="G"):
    """kind: room | walk (roofed, open-sided) | ext (open air) | own (another generator's)
             stair (a stairwell: the stair builder gives it its landings) | shaft (no floor above the lowest level)
             gallery (a floor inside a hall, open to it) | void (the hall's own air at the upper level)
             tunnel (a low passage) | crawl (cat-sized: a very low ceiling) | ramp (open to the sky, a sloping floor)
    lid:  roof  = ceiling + roof deck: nothing comes above       upper = ceiling only: a room of the next level stands on it
          hall  = ceiling + roof deck at the room's own height   open  = no lid: a stairwell, a shaft, a well
    wing: whose dado tint the walls take (cat and service keep the kit's grey; cellar and old are the basement's)."""
    ROOMS[name] = {"rects": rects, "zone": zone, "wing": wing, "kind": kind, "h": h, "floor": floor, "lid": lid, "lamps": lamps,
                   "level": level}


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
room("Kitchen", [(26, 15, 29, 18), (25, 16, 26, 18)], "DogWing", wing="dog")
room("Shaft_G", [(25, 15, 26, 16)], "DogWing", wing="dog", kind="shaft", lid="open", lamps=None)      # D, the dumbwaiter
room("FoodStore", [(29, 15, 33, 18)], "DogWing", wing="dog", lid="roof")
room("Runs", [(28, 6, 33, 9), (26, 8, 28, 9)], "DogWing", kind="ext", floor="concrete")
room("ExerciseYard", [(33, 9, 38, 18)], "DogWing", kind="ext", floor="lawn")
# ---------------------------------------------------------------- the service yard
room("ServiceYard", [(26, 1, 39, 5), (28, 5, 39, 6)], "ServiceYard", kind="ext", floor="concrete")

# cells whose lid differs from their room's
LIDS = {}
for _i in range(15, 25):
    LIDS[(_i, 9)] = "upper"                         # the north walk: the glazed bridge comes over it
for _j in range(5, 10):
    LIDS[(25, _j)] = "upper"                        # the back passage's north-south leg: the upper passage to stair B
WELL = [(20, 6), (21, 6), (20, 7), (21, 7)]         # the surgery's viewing well: seen from the gallery above
for _c in WELL:
    LIDS[_c] = "open"
SKYLIGHTS = [(4, 16), (7, 16), (27, 12), (29, 12), (31, 12)]     # roof lights: the cattery, the dog hall
GRATES = {(19, 12): None, (18, 16): None, (30, 11): "concrete"}  # ground grates over the sump, the storm drain, the Old Kennels
RAMP = (34, 1, 38, 3)                               # L, the delivery ramp: open to the sky, down to the delivery bay at its west end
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
#   R rail (at the ground: an open bay under a beam with a rail across it)
# Upper floor, basement and roof level use the same letters, and:
#   T two windows one on the other (494..944)     H a window over the plant gallery's roof (the wall under it is section 1's)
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
H(3, 34, "RRRR")                                    # the ramp pit: a rail along its south side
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
H(12, 10, "WDDWW")                                  # intake: doors to isolation and to the stair's landing
H(14, 10, "GWORW")                                  # corridor north: isolation behind glass, the stair hall open, a railed bay beside the flights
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
V(26, 1, "WOO" "N" "DWW" "N" "W")                   # the dock's doors, passage end, stair tower (onto its landing), the passage's window
V(27, 25, "FFF")
V(28, 5, "WNW")
V(29, 6, "FFF")
V(29, 15, "WDW")                                    # kitchen | food store
V(30, 6, "FFF")
V(30, 19, "WWDWNW")                                 # front office east: the staff lobby's door
V(31, 6, "FFF")
V(32, 6, "FFF")
V(33, 6, "FFF" "WNWNWD" "WNW")                      # runs, dog hall east (the yard door on the long axis), food store
V(34, 1, "RR")                                      # the ramp pit's west end, over the delivery bay's mouth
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

# ================================================================ STEP 2: the upper floor
# ---------------------------------------------------------------- the cat wing's upper floor (over section 1's rooms and the intake)
room("ObsCorridor", [(8, 9, 9, 14)], "CatUpper", level="U")          # looks over the plant gallery's roof into the holding hall
room("Linen", [(9, 9, 10, 12)], "CatUpper", level="U")
room("UpperLobby", [(9, 12, 10, 14)], "CatUpper", level="U")
room("QuietWard", [(10, 9, 15, 12)], "CatUpper", level="U")
room("Landing", [(10, 12, 12, 14)], "CatUpper", level="U")
room("StairC_U", [(12, 12, 15, 14)], "CatUpper", level="U", kind="stair", lamps=None)
# ---------------------------------------------------------------- the clinic's upper floor and the glazed bridge
room("Bridge", [(15, 9, 25, 10)], "ClinicUpper", wing="clinic", level="U")
room("Lab", [(15, 5, 19, 9)], "ClinicUpper", wing="clinic", level="U")
room("SurgeryGallery", [(19, 5, 23, 9)], "ClinicUpper", wing="clinic", level="U")
room("OnCall", [(23, 5, 25, 9)], "ClinicUpper", wing="clinic", level="U")
room("UpperPassage", [(25, 5, 26, 10)], "ClinicUpper", wing="service", level="U")
room("StairB_U", [(26, 5, 28, 8)], "ClinicUpper", wing="service", level="U", kind="stair", lid="open", lamps=None)
room("StairB_R", [(26, 5, 28, 8)], "ClinicUpper", wing="service", level="R", kind="stair")       # the stair head: the roof door
# ---------------------------------------------------------------- the Main Hall's gallery and the offices
room("Gallery", [(15, 19, 25, 20), (15, 20, 16, 25), (24, 20, 25, 25)], "MainHall", wing="public", level="U", kind="gallery", lamps=None)
room("HallVoid", [(16, 20, 24, 25)], "MainHall", wing="public", level="U", kind="void", lamps=None)
room("Manager", [(10, 22, 15, 25)], "PublicUpper", wing="public", level="U")
room("Archive", [(25, 19, 30, 25)], "PublicUpper", wing="public", level="U")
room("StaffRoom", [(26, 15, 29, 18), (25, 16, 26, 18)], "PublicUpper", wing="dog", level="U")
room("Shaft_U", [(25, 15, 26, 16)], "PublicUpper", wing="dog", level="U", kind="shaft", lamps=None)
room("Link", [(25, 18, 26, 19)], "PublicUpper", wing="service", level="U")                       # a bridge over the alley
# ================================================================ the basement
room("OldLaundry", [(8, 9, 11, 12)], "Basement", wing="cellar", level="B")
room("PipeTunnel", [(11, 9, 25, 10), (24, 10, 25, 20)], "Basement", wing="cellar", level="B", kind="tunnel")
room("TunnelC", [(12, 10, 13, 12)], "Basement", wing="cellar", level="B", kind="tunnel")
room("StairC_B", [(12, 12, 15, 14)], "Basement", wing="cellar", level="B", kind="stair", lid="open", lamps=None)
room("Boiler", [(19, 5, 23, 9)], "Basement", wing="cellar", level="B")
room("TunnelB", [(23, 5, 26, 6)], "Basement", wing="cellar", level="B", kind="tunnel")
room("StairB_B", [(26, 5, 28, 8)], "Basement", wing="cellar", level="B", kind="stair", lid="open", lamps=None)
room("DeliveryBay", [(25, 1, 34, 5)], "Basement", wing="cellar", level="B")
room("Ramp", [RAMP], "Basement", wing="cellar", level="B", kind="ramp", lid="open", lamps=None)
room("ColdStore", [(26, 15, 29, 18), (25, 16, 26, 18)], "Basement", wing="cellar", level="B")
room("Shaft_B", [(25, 15, 26, 16)], "Basement", wing="cellar", level="B", kind="shaft", lid="open", lamps=None)
room("LostProperty", [(17, 19, 24, 24)], "Basement", wing="cellar", level="B")
room("Sump", [(19, 12, 21, 14)], "Basement", wing="cellar", level="B")
room("CrawlSump", [(20, 10, 21, 12)], "Basement", wing="cellar", level="B", kind="crawl", lamps=None)
room("Culvert", [(18, 13, 19, 17)], "Basement", wing="cellar", level="B", kind="crawl", lamps=None)   # K, the storm drain
room("OldKennels", [(27, 9, 33, 14)], "Basement", wing="old", level="B", floor="paving")
room("CrawlOld", [(28, 14, 29, 15)], "Basement", wing="old", level="B", kind="crawl", lamps=None)
TUNNEL_H, CRAWL_H = 330.0, 75.0                     # a tunnel's and a crawl's clear height
PILLARS_B = [(27, 3), (29, 3), (31, 3), (33, 3), (19, 21), (22, 21)]        # free-standing columns in the two big cellars: nodes
CLEAR_NODES_B = [(34, 2)]                           # no pier here: the delivery bay's mouth is one clear span, two modules wide

EDGES_U, EDGES_B, EDGES_R, ATTIC = {}, {}, {}, {}


def _letters(table, orient, a, b0, letters):
    for k, c in enumerate(letters):
        table[(orient, b0 + k, a) if orient == "h" else (orient, a, b0 + k)] = c


def UH(j, i0, letters):
    _letters(EDGES_U, "h", j, i0, letters)


def UV(i, j0, letters):
    _letters(EDGES_U, "v", i, j0, letters)


def BH(j, i0, letters):
    _letters(EDGES_B, "h", j, i0, letters)


def BV(i, j0, letters):
    _letters(EDGES_B, "v", i, j0, letters)


# ---------------------------------------------------------------- the upper floor's openings
UV(8, 9, "HHHHH")                                   # the observation corridor: windows over the plant gallery's roof, into the hall
UH(9, 8, "NN" "NNNNN")                              # north light: corridor end, linen, the quiet ward
UV(9, 9, "WDW" "OO")                                # corridor | linen, then the lobby open to it
UV(10, 12, "OO")                                    # lobby | landing
UH(12, 10, "WD" "WGG")                              # quiet ward | landing (its door), and the stair seen through glass
UV(12, 12, "__")                                    # landing | the stair's own landing: one floor
UH(14, 8, "NN" "ND" "WNN")                          # south, over the cat wing's low roofs: a door out onto them from the landing
UV(15, 9, "D" "NN" "TT")                            # ward -> bridge | windows onto the cloister roof | the stair's tall windows, towards the tree
UH(5, 15, "WNNW" "NWWN" "NW" "N")                   # the clinic's north face, over the low service roofs
UV(15, 5, "WNNW")                                   # lab: west light
UH(9, 15, "WGDG" "GDGG" "WD")                       # bridge north wall: lab, the surgery gallery, the on-call room
UH(10, 15, "N" "GGGGGGGG" "N")                      # bridge south wall: glass over the arcade, the Garden below
UV(19, 5, "WGGW")                                   # lab | surgery gallery
UV(23, 5, "WWDW")                                   # surgery gallery | on-call
UV(25, 5, "WDWW" "_")                               # on-call | upper passage, and the bridge runs into the passage
UV(26, 5, "DWW" "N")                                # passage -> stair B's landing | a window over the runs
UH(5, 26, "WN")
UV(28, 5, "WNW")
for _e in (("h", 20, 6), ("h", 21, 6), ("h", 20, 8), ("h", 21, 8), ("v", 20, 6), ("v", 20, 7), ("v", 22, 6), ("v", 22, 7)):
    EDGES_U[_e] = "R"                               # the rail round the surgery's viewing well
UH(19, 15, "WTTTTTTTTW")                            # Main Hall north: tall windows over the cloister roof, to the Garden
UH(25, 15, "WTTTTTTTTW")                            # Main Hall south: the front
UV(15, 19, "TDT" "WDW")                             # Main Hall west: a door onto the terrace | the manager's door
UV(25, 19, "WWD" "GGW")                             # Main Hall east: the archive, seen through glass
UH(20, 16, "RRRRRRR" "_")                           # the gallery's edge: a rail; stair A arrives in the last bay
UV(16, 20, "RRRRR")
UV(24, 20, "RRRRR")
UH(22, 10, "NDNNN")                                 # manager: north onto the terrace, a door out
UV(10, 22, "WNW")
UH(25, 10, "NNWNN")
UH(19, 25, "D" "NWNW")                              # archive north: the link's door, then windows over the alley
UV(30, 19, "WNNW" "NW")                             # archive east: over the staff lobby's roof, then the street side
UH(25, 25, "NNWNW")
UH(15, 26, "NNN")                                   # staff room north: windows over the dog hall's roof (its lower half is the hall's wall)
UV(26, 15, "C")                                     # the dumbwaiter's hatch
UV(25, 16, "NN")                                    # staff room west: onto the cloister roof and the Garden
UV(29, 15, "WDW")                                   # staff room east: a door onto the food store's roof - the way to the fire escape
UH(18, 25, "D" "NWN")                               # staff room south: the link's door, windows over the alley
UV(25, 18, "N")                                     # link: over the south cloister roof
UV(26, 18, "N")                                     # link: down the alley
# the Main Hall above the gallery storey: one tier of windows (944..1169), then plain wall to the roof
for _i in range(16, 24):
    ATTIC[("h", _i, 19)] = "window"
    ATTIC[("h", _i, 25)] = "window"
for _j in range(19, 22):
    ATTIC[("v", 15, _j)] = "window"                 # over the terrace: the low sun
# the stair head on the roof
EDGES_R[("v", 26, 5)] = "D"                         # the roof door
EDGES_R[("v", 28, 6)] = "N"
EDGES_R[("h", 27, 5)] = "N"
# rails on low roofs: (orient, i, j) on a wall head
TERRACE_RAILS = [("v", 8, 18), ("v", 8, 19), ("v", 8, 20), ("v", 8, 21), ("h", 8, 22), ("h", 9, 22)]

# ---------------------------------------------------------------- the basement's openings (earth beyond a room: a wall)
BV(11, 9, "D")                                      # old laundry -> pipe tunnel
BH(10, 12, "_")                                     # pipe tunnel -> the stair C tunnel
BH(12, 12, "D")                                     # -> stair C's landing
BH(10, 20, "C")                                     # pipe tunnel -> the crawl to the sump
BH(12, 20, "C")
BV(19, 13, "C")                                     # the storm drain's culvert -> the sump
BH(9, 21, "D")                                      # boiler room -> pipe tunnel
BV(23, 5, "D")                                      # boiler room -> stair B's tunnel
BV(26, 5, "D")                                      # -> stair B's landing
BH(5, 25, "_")                                      # the tunnel's east cell opens into the delivery bay
BH(5, 27, "D")                                      # stair B -> delivery bay
BV(34, 1, "OO")                                     # delivery bay -> the ramp
BV(38, 1, "__")                                     # the ramp's top: the yard
BV(25, 16, "D")                                     # east tunnel -> cold store
BV(26, 15, "C")                                     # the dumbwaiter's hatch
BV(24, 19, "D")                                     # east tunnel -> lost property
BH(14, 28, "C")                                     # Old Kennels -> the crawl ...
BH(15, 28, "C")                                     # ... -> the cold store: the only way in, and only for a cat
# the Old Kennels: an aisle along row 11, arched pens north and south of it, a few still barred
BH(11, 27, "AAAAAA")
BH(12, 27, "AAAAAA")
for _i in range(28, 33):
    BV(_i, 9, "WW")
    BV(_i, 12, "WW")
OLD_BARS = [("h", 27, 11), ("h", 30, 11), ("h", 31, 11), ("h", 28, 12), ("h", 32, 12)]     # pens whose iron bars still stand

# ---------------------------------------------------------------- stairs, the fire escape, the tank
# A stair: the cells of its well; "along" = the axis the flights run on; "floor_end" = where the floor-level landings are;
# "levels" = the floors it joins, bottom to top. Flights dog-leg: the first of each storey on the "first" side.
STAIRS = {
    "B": {"rect": (26, 5, 28, 8), "along": "y", "floor_end": "low", "first": "low", "levels": ["B", "G", "U", "R"], "zone": "ClinicUpper"},
    "C": {"rect": (12, 12, 15, 14), "along": "x", "floor_end": "low", "first": "low", "levels": ["B", "G", "U"], "zone": "CatUpper"},
}
STAIR_A = {"cell_x": 23, "foot_y": 23.5, "top_y": 20.0, "zone": "MainHall"}     # one straight flight with a short landing, up to the gallery
FIRE_ESCAPE = {"wall_x": 33, "rows": (15, 18)}      # E: on the food store's east wall, yard -> its roof -> the dog hall's roof
TANK = (22.5, 8.5)                                  # the clinic's water tank, near the roof's Garden edge
# Rainwater pipes where a cat-sized opening leads to a yard that goes nowhere yet: they point up at the roof above
# (x, y, the roof's height). No collision: the routes themselves come with the gameplay design.
DOWNPIPES = {"catio": (8 * G - 31.0, 18 * G + 60.0, 494.0), "runs": (30 * G, 9 * G - 31.0, 719.0)}
TREE_RING = "the low roofs at 494 round the Garden: the west, south and east walks, joined to the cat wing's roofs and the terrace"

# not built: kept clear
RESERVED = {
    "F laundry chute (through section 1's laundry: not cut)": (8, 9, 9, 10),
    "J scaffolding (a cat's way from the Garden to the bridge and the clinic roof)": (22, 10, 23, 11),
}

# ---------------------------------------------------------------- derived
CELLS = {"B": {}, "G": {}, "U": {}, "R": {}}
for _name, _r in ROOMS.items():
    for (_x0, _y0, _x1, _y1) in _r["rects"]:
        for _i in range(_x0, _x1):
            for _j in range(_y0, _y1):
                _c = CELLS[_r["level"]]
                assert (_i, _j) not in _c, "cell %s is in both %s and %s" % ((_i, _j), _c[(_i, _j)], _name)
                _c[(_i, _j)] = _name
CELL = CELLS["G"]
HOLES_G = set(GRATES) | {(_i, _j) for _i in range(RAMP[0], RAMP[2]) for _j in range(RAMP[1], RAMP[3])}
for _s in STAIRS.values():
    if "G" in _s["levels"]:
        HOLES_G |= {(_i, _j) for _i in range(_s["rect"][0], _s["rect"][2]) for _j in range(_s["rect"][1], _s["rect"][3])}
HOLES_G |= {c for c, n in CELL.items() if ROOMS[n]["kind"] == "shaft"}


def room_at(i, j):
    """Ground-floor room name; "Site" for open ground inside the boundary; None outside the grid."""
    if not (0 <= i < GW and 0 <= j < GH):
        return None
    return CELL.get((i, j), "Site")


def lid_of(i, j):
    name = CELL.get((i, j))
    if not name or ROOMS[name]["kind"] in ("ext", "own"):
        return None
    return LIDS.get((i, j), ROOMS[name]["lid"])


for _c, _n in CELL.items():                         # every ground cell that waits for an upper floor has one
    if ROOMS[_n]["kind"] in ("room", "walk") and LIDS.get(_c, ROOMS[_n]["lid"]) == "upper":
        assert _c in CELLS["U"], "ground cell %s (%s) has lid 'upper' and nothing above it" % (_c, _n)

SECTIONS = {  # the master plan's seven construction sections, for the status map in reports
    1: [(2, 9, 10, 14)], 2: [(10, 9, 15, 14), (2, 14, 15, 18), (2, 18, 8, 20)], 3: [(15, 9, 25, 19)],
    4: [(8, 18, 15, 25), (15, 19, 30, 25), (30, 19, 34, 23), (13, 25, 27, 28)], 5: [(15, 1, 26, 9)],
    6: [(25, 9, 33, 18), (26, 6, 33, 9), (33, 9, 38, 18)], 7: [(26, 1, 39, 6)]}
