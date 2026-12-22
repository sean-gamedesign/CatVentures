# Pound_Facility: the whole pound as ONE map - the building's permanent shell.  (2026-12-16)
# Step 1 was the ground floor. Step 2 adds the upper floor, the basement, the stairs, the roofs and what stands on them.
#
# Everything is derived from one plan, Tools/Pound/facility_plan.py: rooms on the 225 grid, level by level, their
# heights and lids, and what stands on each edge. This script turns that into floors, ceilings, roof decks, walls,
# string courses, columns, beams, eaves, rails, stairs and house lights, all from kit pieces. It is built in ZONES;
# each actor carries PoundGen (lights: PoundRig) plus Zone_<name>, and a zone is wiped and rebuilt without touching
# the others:
#
#   import unreal; exec(open(r"C:\Projects\CatVentures\Tools\Pound\unreal\pound_facility.py").read())        # every zone
#   import unreal; POUND_ZONES = ["Garden", "Rig"]; exec(open(r"...\pound_facility.py").read())             # only these
#
# Zones: the plan's ZONES, plus "Stairs" (the three staircases), "Roofs" (section 1's roof, the fire escape, the
# tank, terrace rails) and "Rig" (sun, sky, exposure, world settings). The zone "CatHolding" is section 1: it is
# built by its own generator, pound_catholding.py, run here in host mode - the shell places nothing in its cells or
# on its ground-floor walls. A wall between two zones belongs to the zone listed first in the plan.
#
# HOW IT WORKS. The plan is worked out into a list of PARTS (one kit piece each, with its zone); then the parts of
# the zones asked for are placed. Nothing is placed while the plan is being worked out.
#
# AXES. X east, Y south, Z up; cell (i, j) spans 225 i .. 225 (i + 1) by 225 j .. 225 (j + 1).
# LEVELS. Basement floor -494, ground 0, upper floor and low roofs 494, high roofs 988; the dog hall's roof 719,
# section 1's hall roof 944, the Main Hall's 1394, the Lantern's 1844, stair B's head 1482. A storey is 450 with a
# 44 slab; a hall's wall above 450 is built in 225 tiers.
# Do not move generated actors by hand: change the plan and run the zone again.

import json
import math
import os

import unreal

MAP_NAME = "Pound_Facility"
MAP_PATH = "/Game/Maps/" + MAP_NAME
TAG, RIG_TAG = "PoundGen", "PoundRig"
EAS = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
LES = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
UES = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem)
EAL = unreal.EditorAssetLibrary

assert UES.get_game_world() is None, "stop PIE first"
if UES.get_editor_world().get_name() != MAP_NAME:
    dirty = unreal.EditorLoadingAndSavingUtils.get_dirty_map_packages()
    assert not dirty, "the open map has unsaved changes: %s" % [p.get_name() for p in dirty]
    if EAL.does_asset_exist(MAP_PATH):
        assert LES.load_level(MAP_PATH), "could not open " + MAP_PATH
    else:
        assert LES.new_level(MAP_PATH), "could not create " + MAP_PATH
        print("CREATED: %s" % MAP_PATH)
assert UES.get_editor_world().get_name() == MAP_NAME

# UNDO HISTORY. Every spawn and delete below is an editor transaction, and each one would stay in the undo history.
# After a day of runs that history held 2.6 GB; the editor's garbage collection, every 61 seconds, then took 1.5 s -
# a hitch in play (measured 2026-12-16: 20 ms once the history was gone). So the whole run is ONE transaction, and it
# is cancelled at the end: cancelling drops the record and keeps what was built, and whatever was in the undo history
# before the run stays there. The guard does the same on the next editor tick if the script stops on an error.
UNDO = unreal.ScopedEditorTransaction("Pound generator (not kept in the undo history)")
UNDO.__enter__()


def _undo_guard(_dt):
    UNDO.cancel()                                 # does nothing if the run already cancelled it
    unreal.unregister_slate_post_tick_callback(_UNDO_HANDLE)


_UNDO_HANDLE = unreal.register_slate_post_tick_callback(_undo_guard)

PROJECT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())
TOOLS = os.path.join(PROJECT, "Tools", "Pound")
PLAN = {}
with open(os.path.join(TOOLS, "facility_plan.py"), "r", encoding="utf-8") as fh:
    exec(fh.read(), PLAN)
G, GW, GH = PLAN["G"], PLAN["GW"], PLAN["GH"]
ROOM_H, TIER, SLAB = PLAN["ROOM_H"], PLAN["TIER"], PLAN["SLAB"]
ROOMS, CELL, room_at, lid_of = PLAN["ROOMS"], PLAN["CELL"], PLAN["room_at"], PLAN["lid_of"]
UC, BC, RC = PLAN["CELLS"]["U"], PLAN["CELLS"]["B"], PLAN["CELLS"]["R"]
Z_B, Z_U, Z_R = PLAN["LEVELS"]["B"], PLAN["LEVELS"]["U"], PLAN["LEVELS"]["R"]      # -494 | 494 | 988
ZONES = PLAN["ZONES"]
ZI = {z: n for n, z in enumerate(ZONES)}
EXTRA = ["Stairs", "Roofs", "Rig", "Lockdown", "LockStates"]   # Lockdown: the encounter layer, built by pound_lockdown.py after section 1;
                                                               # LockStates: the lockdown states, by pound_lockstates.py after the Lockdown
DO = list(globals().get("POUND_ZONES") or (ZONES + EXTRA))
assert all(z in ZONES or z in EXTRA for z in DO), "unknown zone in %s" % DO

M, SLOTS, TRIS, SOCK = {}, {}, {}, {}             # every kit piece by its key | its material slot names | its triangles | sockets
for man_name in ("arch_manifest.json", "kit_manifest.json", "utility_manifest.json", "furniture_manifest.json",
                 "fitout_manifest.json", "shell_manifest.json", "vertical_manifest.json"):
    with open(os.path.join(TOOLS, "manifest", man_name), "r", encoding="utf-8") as fh:
        man = json.load(fh)
    SOCK.update({k: v for k, v in man.get("sockets", {}).items() if not isinstance(v, dict)})
    for name, v in man["assets"].items():
        ob = unreal.load_object(None, "/Game/Pound/Meshes/%s.%s" % (name, name))
        assert ob, "missing mesh %s: import its kit first (pound_import.py)" % name
        assert v["key"] not in M, "two kit pieces share the key %s" % v["key"]
        M[v["key"]] = ob
        SLOTS[v["key"]] = [str(s.get_editor_property("imported_material_slot_name")) for s in ob.get_editor_property("static_materials")]
        TRIS[v["key"]] = v["tris"]


def mat(name):
    m = unreal.load_object(None, "/Game/Pound/Materials/%s.%s" % (name, name))
    assert m, "missing material %s: run pound_import.materials(only=...) first" % name
    return m


# The pound is an adventure, not a Chaos match (2026-12-19): no meter, score, objectives or scoreboard.
GM_CLS = unreal.load_class(None, "/Game/Core/GM_PoundAdventure.GM_PoundAdventure_C")
assert GM_CLS
TINT = {"clinic": mat("MI_Pound_Dado_Clinic"), "dog": mat("MI_Pound_Dado_Dog"), "public": mat("MI_Pound_Dado_Public")}
CLEAR = {"MI_Pound_Glass": mat("MI_Pound_GlassClear")}
CONCRETE = {"MI_Pound_Paving": mat("MI_Pound_Concrete")}
SLAB_MAT = {"MI_Pound_Roof": mat("MI_Pound_Concrete")}            # a roof-deck module used as a plain concrete slab: stair landings
STEEL_MAT = {"MI_Pound_Roof": mat("MI_Pound_Steel")}              # ... and as a steel plate: the fire escape's landings
# below ground: raw walls with a dark painted band, concrete over head and under foot; the Old Kennels have their own
CELLAR = {"MI_Pound_Plaster": mat("MI_Pound_Cellar"), "MI_Pound_Dado": mat("MI_Pound_Dado_Cellar"), "MI_Pound_Ceiling": mat("MI_Pound_Concrete"),
          "MI_Pound_Paving": mat("MI_Pound_Concrete")}
OLD = {"MI_Pound_Plaster": mat("MI_Pound_OldPlaster"), "MI_Pound_Dado": mat("MI_Pound_Dado_Old"), "MI_Pound_Ceiling": mat("MI_Pound_OldPlaster")}
CAM, IGNORE = unreal.CollisionChannel.ECC_CAMERA, unreal.CollisionResponseType.ECR_IGNORE
COUNT, TRI = {}, {}
PARTS, LAMPS = [], []                             # what the plan works out to: kit pieces and house lights, each with its zone


def add(zone, key, x, y, z, label, folder, yaw=0.0, scale=None, swap=None, see_past=False, pitch=0.0):
    assert key in M, "no kit piece '%s'" % key
    PARTS.append((zone, key, x, y, z, label, folder, yaw, scale, swap, see_past, pitch))


def _tagged(a, label, zone, folder, tag=TAG):
    a.set_actor_label(label)
    a.set_folder_path(unreal.Name("Facility/%s/%s" % (zone, folder)))
    a.set_editor_property("tags", [unreal.Name(tag), unreal.Name("Zone_" + zone)])
    COUNT[zone] = COUNT.get(zone, 0) + 1


def put(zone, key, x, y, z, label, folder, yaw=0.0, scale=None, swap=None, see_past=False, pitch=0.0):
    a = EAS.spawn_actor_from_class(unreal.StaticMeshActor, unreal.Vector(x, y, z), unreal.Rotator(roll=0.0, pitch=pitch, yaw=yaw))
    c = a.static_mesh_component
    c.set_static_mesh(M[key])
    if scale:
        a.set_actor_scale3d(unreal.Vector(*scale))
    for slot, m in (swap or {}).items():
        if slot in SLOTS[key]:
            c.set_material(SLOTS[key].index(slot), m)
    if see_past:
        c.set_collision_response_to_channel(CAM, IGNORE)
    _tagged(a, label, zone, folder)
    TRI[zone] = TRI.get(zone, 0) + TRIS[key]
    return a


def lamp(x, y, ceil, cd, radius, kelvin, zone, label):
    put(zone, "light", x, y, ceil, label + "_fixture", "Lights")
    r = EAS.spawn_actor_from_class(unreal.RectLight, unreal.Vector(x, y, ceil - 12.0), unreal.Rotator(roll=0.0, pitch=-90.0, yaw=0.0))
    rc = r.get_component_by_class(unreal.RectLightComponent)
    rc.set_mobility(unreal.ComponentMobility.MOVABLE)
    rc.set_editor_property("intensity_units", unreal.LightUnits.CANDELAS)
    rc.set_intensity(cd)
    rc.set_editor_property("source_width", 114.0)
    rc.set_editor_property("source_height", 24.0)
    rc.set_editor_property("barn_door_angle", 88.0)
    rc.set_attenuation_radius(radius)
    rc.set_editor_property("use_temperature", True)
    rc.set_editor_property("temperature", kelvin)
    _tagged(r, label, zone, "Lights", RIG_TAG)


# ---------------------------------------------------------------- the plan, worked out
def kind(name):
    return None if name is None else "site" if name == "Site" else ROOMS[name]["kind"]


def zone_of(name):
    return ROOMS[name]["zone"] if name in ROOMS else "Site"


def wing_of(name):
    return ROOMS[name]["wing"] if name in ROOMS else None


def cell_xy(c):
    return (c[0] + 0.5) * G, (c[1] + 0.5) * G


BUILT = ("room", "walk", "shaft")                 # ground-floor kinds that stand as building
S1 = ROOMS["CatHolding"]["rects"][0]
S1_HALL = {(i, j) for i in range(S1[0], S1[0] + 5) for j in range(S1[1], S1[3])}
S1_MONITOR = {(S1[0] + 1, S1[1] + 2), (S1[0] + 2, S1[1] + 2), (S1[0] + 3, S1[1] + 2)}
S1_GALLERY = {(S1[0] + 5, j) for j in range(S1[1], S1[3])}
S1_HALL_ROOF, S1_MONITOR_ROOF, S1_GALLERY_ROOF = 900.0 + SLAB, 1125.0 + SLAB, 692.0
LANTERN = PLAN["LANTERN"]


def own_node(i, j):
    return S1[0] <= i <= S1[2] and S1[1] <= j <= S1[3]


def deck(c):
    """The height of the roof surface over a cell (None: open ground)."""
    if c in RC:
        return Z_R + ROOM_H + SLAB
    u = UC.get(c)
    if u and ROOMS[u]["kind"] in ("room", "stair", "shaft"):
        return Z_U + ROOM_H + SLAB
    if c in S1_MONITOR:
        return S1_MONITOR_ROOF
    if c in S1_HALL:
        return S1_HALL_ROOF
    if c in S1_GALLERY:
        return S1_GALLERY_ROOF
    g = CELL.get(c)
    if g is None or ROOMS[g]["kind"] not in BUILT:
        return None
    lid = lid_of(*c)
    assert lid in ("roof", "hall"), "cell %s (%s) has lid %s and nothing over it" % (c, g, lid)
    return ROOMS[g]["h"] + SLAB


def hall_h(name):
    """A ground-floor hall's height (0: not a hall)."""
    return ROOMS[name]["h"] if name in ROOMS and ROOMS[name]["kind"] == "room" and ROOMS[name]["h"] > ROOM_H else 0.0


def offset(orient, x, y, towards_b, d):
    """A point d off an edge's line, towards its second cell (east / south) or its first."""
    s = d if towards_b else -d
    return (x + s, y) if orient == "v" else (x, y + s)


PIECES = {"W": ["wall"], "N": ["wall_low", "window"], "T": ["window", "window"], "D": ["wall_door"], "G": ["glazed"], "A": ["arch"],
          "S": ["arch"], "O": ["open"], "C": ["wall_crawl"], "R": ["open"]}
HGT = {"wall": ROOM_H, "wall_door": ROOM_H, "wall_crawl": ROOM_H, "open": ROOM_H, "arch": ROOM_H, "glazed": ROOM_H,
       "wall_low": TIER, "window": TIER, "wall_upper": TIER, "wall_hatch": TIER, "gap": TIER}
BAND = (1.0, 1.0, SLAB / 40.0)                    # a beam stretched to the slab's 44: the string course between two storeys
NODE = {}                                         # (i, j) -> what the edges meeting there ask of it


def node(i, j):
    return NODE.setdefault((i, j), {"g": [], "gtop": ROOM_H, "u": [], "u_tint": [], "attic": [], "r": [], "b": [], "b_old": False,
                                    "post": [], "caps": {}, "h_only": True})


def tint_swap(wings):
    t = sorted(w for w in wings if w in TINT)
    return {"MI_Pound_Dado": TINT[t[0]]} if t else {}


def stack(zone, keys, x, y, z, yaw, tag, swap_of, folder="Walls"):
    for n, key in enumerate(keys):
        if key not in ("open", "gap"):
            add(zone, key, x, y, z, "%s_%d_%s" % (tag, n, key), folder, yaw=yaw, swap=swap_of(key, z))
        z += HGT[key]
    return z


for orient, ni, nj in (("v", GW + 1, GH), ("h", GW, GH + 1)):
    for i in range(ni):
        for j in range(nj):
            key = (orient, i, j)
            ca, cb = ((i - 1, j), (i, j)) if orient == "v" else ((i, j - 1), (i, j))
            x, y = (i * G, (j + 0.5) * G) if orient == "v" else ((i + 0.5) * G, j * G)
            yaw = 90.0 if orient == "v" else 0.0
            ends = ((i, j), (i, j + 1)) if orient == "v" else ((i, j), (i + 1, j))
            tag = "%s_%d_%d" % (orient, i, j)
            ga, gb = room_at(*ca), room_at(*cb)
            ka, kb = kind(ga), kind(gb)
            ua, ub, ra, rb, ba, bb = UC.get(ca), UC.get(cb), RC.get(ca), RC.get(cb), BC.get(ca), BC.get(cb)
            da, db = deck(ca), deck(cb)

            # ---- the upper floor's letter comes first: a hall's wall is built differently where a storey stands against it
            lu = PLAN["EDGES_U"].get(key, None if ua == ub else "W")
            lu = None if lu == "_" else lu
            storey = lu is not None and lu not in ("R", "H")

            # ---- the ground floor
            lg = PLAN["EDGES"].get(key)
            if lg is None and ga != gb and not (ga is None and gb is None):
                lg = "Y" if None in (ka, kb) else None if {ka, kb} <= {"ext", "site"} else "W"
            if "own" in (ka, kb) or lg == "_":
                lg = None
            if lg:
                gz = min((zone_of(n) for n in (ga, gb) if n is not None), key=lambda z: ZI[z])
                open_air = {ka, kb} <= {"ext", "site", None}
                if lg in PIECES and not (lg == "R" and open_air):
                    wings = [wing_of(n) for n in (ga, gb)]
                    clear = all(k in ("room", "walk", "ext", "shaft") for k in (ka, kb))
                    top = stack(gz, PIECES[lg], x, y, 0.0, yaw, tag,
                                lambda k, z: dict(tint_swap(wings) if "MI_Pound_Dado" in SLOTS[k] else {}, **(CLEAR if clear else {})))
                    if lg == "S":
                        add(gz, "dwarf_wall", x, y, 0.0, tag + "_sill", "Walls", yaw=yaw)
                    if lg in ("O", "R"):
                        add(gz, "beam", x, y, ROOM_H, tag + "_lintel", "Structure", yaw=yaw)
                    if lg == "R":
                        add(gz, "rail", x, y, 0.0, tag + "_rail", "Rails", yaw=yaw, see_past=True)
                    hh = max(hall_h(ga), hall_h(gb))
                    if hh and not storey:         # a hall's wall above 450, in tiers
                        n_up = int(round((hh - ROOM_H) / TIER))
                        up = list(PLAN["UPPERS"].get(key, []))[:n_up]
                        top = stack(gz, up + ["wall_upper"] * (n_up - len(up)), x, y, ROOM_H, yaw, tag + "_t", lambda k, z: {})
                        add(gz, "beam", x, y, hh, tag + "_beam_top", "Structure", yaw=yaw)
                    for e in ends:
                        node(*e)["g"].append(gz)
                        node(*e)["gtop"] = max(node(*e)["gtop"], top)
                        node(*e).setdefault("g_tint", []).extend(w for w in wings if w in TINT)
                else:                             # a fence, a yard wall, a rail in the open
                    add(gz, {"F": "fence", "Y": "yard_wall", "R": "rail"}[lg], x, y, 0.0, tag + "_" + lg, "Yard", yaw=yaw, see_past=lg in "FR")
                    for e in ends:
                        node(*e)["post"].append((gz, lg))
                    if lg == "R":
                        node(*ends[1])["post"].append((gz, "r"))

            # ---- the upper floor
            if lu:
                uz = min((zone_of(n) for n in (ua, ub) if n is not None), key=lambda z: ZI[z])
                wings = [wing_of(n) for n in (ua, ub)]
                out_b = ub is None                # the side with no upper room: the open air, a low roof, or a hall
                outer = cb if ub is None else ca if ua is None else None
                if lu == "R":                     # a rail at a floor's edge: a gallery, the surgery's well
                    void_b = (ub is not None and ROOMS[ub]["kind"] == "void") or cb in PLAN["WELL"]
                    add(uz, "rail", x, y, Z_U, tag + "_U_rail", "Rails", yaw=yaw, see_past=True)
                    bx, by = offset(orient, x, y, void_b, 18.0)
                    add(uz, "beam", bx, by, Z_U, tag + "_U_edge", "Structure", yaw=yaw, scale=BAND)
                    node(*ends[1])["post"].append((uz, "u"))
                elif lu == "H":                   # over the plant gallery's roof: section 1's wall reaches 675; a window, then a head beam
                    add(uz, "window", x, y, 675.0, tag + "_U_high_window", "Walls", yaw=yaw, swap=CLEAR)
                    add(uz, "beam", x, y, Z_U + ROOM_H, tag + "_U_head", "Structure", yaw=yaw, scale=BAND)
                    for e in ends:
                        node(*e)["u"].append(uz)
                else:
                    clear = outer is None or room_at(*outer) not in ("Site", None)
                    stack(uz, PIECES[lu], x, y, Z_U, yaw, tag + "_U",
                          lambda k, z: dict(tint_swap(wings) if "MI_Pound_Dado" in SLOTS[k] else {}, **(CLEAR if clear else {})))
                    if lu == "O":
                        add(uz, "beam", x, y, Z_U + ROOM_H, tag + "_U_lintel", "Structure", yaw=yaw)
                    if outer is not None and deck(outer) != Z_U:      # the string course, on the face that has no roof against it
                        bx, by = offset(orient, x, y, out_b, 3.0)
                        add(uz, "beam", bx, by, Z_U, tag + "_band", "Structure", yaw=yaw, scale=BAND)
                    hh = max(hall_h(ga), hall_h(gb))
                    if hh > Z_U + ROOM_H:         # the Main Hall goes on above the gallery storey: a tier, then plain wall to its roof
                        add(uz, PLAN["ATTIC"].get(key, "wall_upper"), x, y, Z_U + ROOM_H, tag + "_attic", "Walls", yaw=yaw)
                        rest = hh - (Z_U + ROOM_H + TIER)
                        add(uz, "wall_upper", x, y, Z_U + ROOM_H + TIER, tag + "_attic_top", "Walls", yaw=yaw, scale=(1.0, 1.0, rest / TIER))
                        add(uz, "beam", x, y, hh, tag + "_beam_top", "Structure", yaw=yaw)
                    for e in ends:
                        n = node(*e)
                        n["u"].append(uz)
                        n["h_only"] = False
                        n["u_tint"] += [w for w in wings if w in TINT]
                        if hh > Z_U + ROOM_H:
                            n["attic"].append((uz, hh))

            # ---- the stair head on the roof
            lr = PLAN["EDGES_R"].get(key, None if ra == rb else "W")
            if lr and lr != "_":
                rz = min((zone_of(n) for n in (ra, rb) if n is not None), key=lambda z: ZI[z])
                stack(rz, PIECES[lr], x, y, Z_R, yaw, tag + "_R", lambda k, z: {})
                outer = cb if rb is None else ca
                if deck(outer) != Z_R:
                    bx, by = offset(orient, x, y, rb is None, 3.0)
                    add(rz, "beam", bx, by, Z_R, tag + "_R_band", "Structure", yaw=yaw, scale=BAND)
                for e in ends:
                    node(*e)["r"].append(rz)

            # ---- the basement
            lb = PLAN["EDGES_B"].get(key, None if ba == bb else "W")
            if lb and lb != "_":
                old = "old" in (wing_of(ba), wing_of(bb))
                sw = OLD if old else CELLAR
                stack("Basement", PIECES[lb], x, y, Z_B, yaw, tag + "_B", lambda k, z: sw)
                if lb == "O":
                    add("Basement", "beam", x, y, Z_B + ROOM_H, tag + "_B_lintel", "Structure", yaw=yaw)
                if any(n and ROOMS[n]["kind"] in ("ramp", "stair", "shaft") for n in (ba, bb)) or ca in PLAN["GRATES"] or cb in PLAN["GRATES"]:
                    add("Basement", "beam", x, y, 0.0, tag + "_B_band", "Structure", yaw=yaw, scale=BAND)     # the ground slab's edge, seen from an open well
                for e in ends:
                    node(*e)["b"].append("Basement")
                    node(*e)["b_old"] = node(*e)["b_old"] or old
            if key in PLAN["OLD_BARS"]:           # the iron bars still standing in a pen's arch: just behind it
                bx, by = offset(orient, x, y, j == 12, 22.0)
                add("Basement", "fence", bx, by, Z_B, tag + "_B_bars", "OldKennels", yaw=yaw, see_past=True)

            # ---- eaves: where a roof ends against something lower
            if da != db and not ("own" in (ka, kb) and max(d for d in (da, db) if d is not None) in (S1_HALL_ROOF, S1_MONITOR_ROOF, S1_GALLERY_ROOF)):
                hi = max(d for d in (da, db) if d is not None)
                hc = ca if da == hi else cb
                ez = zone_of(RC.get(hc) or (UC.get(hc) if UC.get(hc) and ROOMS[UC[hc]]["kind"] in ("room", "stair", "shaft") else None) or CELL.get(hc))
                add(ez, "eaves", x, y, hi - SLAB, tag + "_eaves_%d" % int(hi), "Roof", yaw=yaw)
                for e in ends:
                    node(*e)["caps"].setdefault(hi - SLAB, []).append(ez)

first = lambda zs: min(zs, key=lambda z: ZI.get(z, 99))
for (i, j), n in sorted(NODE.items()):
    x, y, tag = i * G, j * G, "n_%d_%d" % (i, j)
    if n["g"] and not own_node(i, j):
        z = first(n["g"])
        t = n.get("g_tint", [])
        add(z, "column", x, y, 0.0, tag + "_column", "Structure", swap={"MI_Pound_Dado": TINT[max(set(t), key=t.count)]} if t else None)
        zz = ROOM_H
        while zz < n["gtop"] - 1.0:
            add(z, "column_upper", x, y, zz, "%s_column_%d" % (tag, int(zz)), "Structure")
            zz += TIER
    elif n["post"]:
        letters = [l for _, l in n["post"]]
        if any(l in "YF" for l in letters):
            add(first([z for z, _ in n["post"]]), "yard_post" if "Y" in letters else "fence_post", x, y, 0.0, tag + "_post", "Yard")
    for z, l in n["post"]:                        # a rail's own post is at its west / north end: close the other end
        if l in "ru":
            add(z, "rail_post", x, y, 0.0 if l == "r" else Z_U, tag + "_rail_post_" + l, "Rails")
    if n["u"]:
        z = first(n["u"])
        if n["h_only"] or (i == S1[0] + 6 and S1[1] <= j <= S1[3]):      # on section 1's aisle wall: its own column reaches 675
            add(z, "column_upper", x, y, 675.0, tag + "_U_column", "Structure")
            add(z, "column_upper", x, y, 900.0, tag + "_U_column_head", "Structure", scale=(1.0, 1.0, SLAB / TIER))
        else:
            t = n["u_tint"]
            add(z, "column_upper", x, y, ROOM_H, tag + "_U_column_foot", "Structure", scale=(1.0, 1.0, SLAB / TIER))
            add(z, "column", x, y, Z_U, tag + "_U_column", "Structure", swap={"MI_Pound_Dado": TINT[max(set(t), key=t.count)]} if t else None)
        if n["attic"]:
            az, hh = n["attic"][0]
            add(az, "column_upper", x, y, Z_U + ROOM_H, tag + "_attic_column", "Structure")
            add(az, "column_upper", x, y, Z_U + ROOM_H + TIER, tag + "_attic_column_top", "Structure", scale=(1.0, 1.0, (hh - Z_U - ROOM_H - TIER) / TIER))
    if n["r"]:
        add(first(n["r"]), "column_upper", x, y, Z_U + ROOM_H, tag + "_R_column_foot", "Structure", scale=(1.0, 1.0, SLAB / TIER))
        add(first(n["r"]), "column", x, y, Z_R, tag + "_R_column", "Structure")
    if n["b"] and (i, j) not in PLAN["CLEAR_NODES_B"]:
        add("Basement", "column", x, y, Z_B, tag + "_B_column", "Structure", swap=OLD if n["b_old"] else CELLAR)
    for h, zs in n["caps"].items():
        add(first(zs), "eaves_cap", x, y, h, "%s_cap_%d" % (tag, int(h)), "Roof")

# ---------------------------------------------------------------- floors and lids, cell by cell
for (i, j), name in CELL.items():                 # the ground floor
    r = ROOMS[name]
    if r["kind"] == "own":
        continue
    (x, y), zone, tag = cell_xy((i, j)), r["zone"], "%s_%d_%d" % (name, i, j)
    f = r["floor"]
    if f == "garden":
        fx, fy = PLAN["FOUNTAIN"]
        f = "paving" if (i in (16, 23) or j in (10, 17) or (i in (fx - 1, fx) and j in (fy - 1, fy))) else "lawn"
    if (i, j) in PLAN["GRATES"]:
        add(zone, "grate", x, y, 0.0, tag + "_grate", "Floor", swap=CONCRETE if PLAN["GRATES"][(i, j)] == "concrete" else None)
    elif (i, j) in PLAN["HOLES_G"]:
        pass                                      # a stairwell, a shaft, the ramp: no floor here
    elif f == "tile":
        if (i, j) in PLAN["DRAINS"]:
            add(zone, "floor_drain", x, y, 0.0, tag + "_floor_drain", "Floor", yaw=PLAN["DRAINS"][(i, j)])
        else:
            add(zone, "floor", x, y, 0.0, tag + "_floor", "Floor")
    elif f == "lawn":
        add(zone, "lawn", x, y, 0.0, tag + "_lawn", "Ground")
    else:
        add(zone, "paving", x, y, 0.0, tag + "_" + f, "Ground", swap=CONCRETE if f == "concrete" else None)
    lid = lid_of(i, j)
    if lid in ("roof", "upper", "hall") and not (name == "MainHall" and LANTERN[0] <= i < LANTERN[2] and LANTERN[1] <= j < LANTERN[3]):
        if (i, j) in PLAN["SKYLIGHTS"]:
            add(zone, "skylight", x, y, r["h"], tag + "_skylight", "Roof", swap=CLEAR)
        else:
            add(zone, "ceiling", x, y, r["h"], tag + "_ceiling", "Ceiling")
            if lid in ("roof", "hall"):
                add(zone, "roof_deck", x, y, r["h"] + SLAB, tag + "_roof", "Roof")
for (i, j), name in UC.items():                   # the upper floor
    r = ROOMS[name]
    (x, y), zone, tag, k = cell_xy((i, j)), r["zone"], "%s_%d_%d" % (name, i, j), r["kind"]
    if k in ("room", "gallery") and (i, j) not in PLAN["WELL"]:
        add(zone, "floor", x, y, Z_U, tag + "_floor", "Floor")
        if k == "gallery" or kind(CELL.get((i, j))) in (None, "ext"):
            add(zone, "ceiling", x, y, ROOM_H, tag + "_soffit", "Ceiling")       # nothing under it but air: its own underside
    if k in ("room", "stair", "shaft") and (i, j) not in RC:
        add(zone, "ceiling", x, y, Z_U + ROOM_H, tag + "_ceiling", "Ceiling")
        add(zone, "roof_deck", x, y, Z_U + ROOM_H + SLAB, tag + "_roof", "Roof")
for (i, j), name in RC.items():                   # the stair head
    (x, y), zone, tag = cell_xy((i, j)), ROOMS[name]["zone"], "%s_%d_%d" % (name, i, j)
    add(zone, "ceiling", x, y, Z_R + ROOM_H, tag + "_ceiling", "Ceiling")
    add(zone, "roof_deck", x, y, Z_R + ROOM_H + SLAB, tag + "_roof", "Roof")
for (i, j), name in BC.items():                   # the basement
    r = ROOMS[name]
    (x, y), tag, k = cell_xy((i, j)), "%s_%d_%d" % (name, i, j), r["kind"]
    sw = OLD if r["wing"] == "old" else CELLAR
    if k != "ramp":
        add("Basement", "paving", x, y, Z_B, tag + "_floor", "Floor", swap=None if r["floor"] == "paving" else CONCRETE)
    if k not in ("ramp", "stair", "shaft") and (i, j) not in PLAN["GRATES"]:
        h = PLAN["CRAWL_H"] if k == "crawl" else PLAN["TUNNEL_H"] if k == "tunnel" else ROOM_H
        add("Basement", "ceiling", x, y, Z_B + h, tag + "_ceiling", "Ceiling", swap=sw)
for (i, j) in PLAN["PILLARS_B"]:
    add("Basement", "column", i * G, j * G, Z_B, "Pillar_B_%d_%d" % (i, j), "Structure", swap=CELLAR)
x0, y0, x1, y1 = PLAN["RAMP"]                     # the delivery ramp: from the bay's floor at its west end up to the yard
for k in range(x1 - x0):
    for j in range(y0, y1):
        add("Basement", "ramp", (x0 + k) * G, (j + 0.5) * G, Z_B + k * SOCK["ramp_rise"], "Ramp_%d_%d" % (k, j), "Ramp")

# roof beams across the halls, east-west on every grid line
for name, r in ROOMS.items():
    if r["lid"] != "hall" or r["level"] != "G":
        continue
    L = LANTERN if name == "MainHall" else (0, 0, 0, 0)
    for (i, j), n2 in CELL.items():
        if n2 == name and CELL.get((i, j - 1)) == name and not (L[0] <= i < L[2] and L[1] <= j <= L[3]):
            add(r["zone"], "beam", (i + 0.5) * G, j * G, r["h"], "%s_roofbeam_%d_%d" % (name, i, j), "Structure")

# house lights: plain working light, room by room (each section's own lighting comes with its furnishing)
KELVIN = {"cat": 4300.0, "service": 4300.0, "clinic": 5200.0, "dog": 5600.0, "public": 3600.0, "cloister": 3100.0, "cellar": 3900.0, "old": 3300.0}
for name, r in ROOMS.items():
    if r["kind"] not in ("room", "walk", "tunnel") or not r["lamps"]:
        continue
    lvl, hall = r["level"], r["lamps"] == "hall"
    base = PLAN["LEVELS"][lvl]
    ceil = base + (PLAN["TUNNEL_H"] if r["kind"] == "tunnel" else r["h"])
    cd, rad = (40.0, 1500.0) if hall else (9.0, 800.0) if r["wing"] == "old" else (14.0, 850.0) if lvl == "B" else (22.0, 950.0)
    step = 4.5 if lvl == "B" else 3.5             # below ground the lamps stand further apart: pools of light
    for n, (x0, y0, x1, y1) in enumerate(r["rects"]):
        if hall and n:
            continue
        if hall:                                  # the whole hall as one field
            x0, y0 = min(q[0] for q in r["rects"]), min(q[1] for q in r["rects"])
            x1, y1 = max(q[2] for q in r["rects"]), max(q[3] for q in r["rects"])
        nx = 1 if x1 - x0 <= 4 else int(math.ceil((x1 - x0) / step))
        ny = 1 if y1 - y0 <= 4 else int(math.ceil((y1 - y0) / step))
        for a in range(nx):
            for b in range(ny):
                cx, cy = x0 + (a + 0.5) * (x1 - x0) / nx, y0 + (b + 0.5) * (y1 - y0) / ny
                c = (int(cx - 0.01), int(cy - 0.01))
                if lvl == "G" and lid_of(*c) not in ("roof", "upper", "hall"):
                    continue                      # under an open lid: daylight
                spots = [(cx, cy)]
                if (lvl == "G" and c in PLAN["SKYLIGHTS"]) or (lvl == "U" and c in PLAN["WELL"]) or (lvl == "B" and c in PLAN["GRATES"]):
                    spots = [(x0 + 0.5, cy), (x1 - 0.5, cy)] if lvl == "U" else [(cx + 1.0, cy + 1.0)]      # either side of a well | the next cell
                for q, (px, py) in enumerate(spots):
                    LAMPS.append((r["zone"], px * G, py * G, ceil, cd, rad, KELVIN[r["wing"]], "%s_lamp_%d_%d_%d_%d" % (name, n, a, b, q)))


# ---------------------------------------------------------------- what no rule gives
def main_hall(zone="MainHall"):
    """The columns and beams that carry the gallery, and the Lantern over the roof."""
    sw = {"MI_Pound_Dado": TINT["public"]}
    for (i, j) in PLAN["GALLERY_COLUMNS"]:
        add(zone, "column", i * G, j * G, 0.0, "Gallery_column_%d_%d" % (i, j), "Gallery", swap=sw)
    for (i, j) in PLAN["GALLERY_BEAMS"]["h"]:
        add(zone, "beam", (i + 0.5) * G, j * G, ROOM_H, "Gallery_beam_h_%d_%d" % (i, j), "Gallery")
    for (i, j) in PLAN["GALLERY_BEAMS"]["v"]:
        add(zone, "beam", i * G, (j + 0.5) * G, ROOM_H, "Gallery_beam_v_%d_%d" % (i, j), "Gallery", yaw=90.0)
    x0, y0, x1, y1 = LANTERN
    h, tiers = ROOMS["MainHall"]["h"], PLAN["LANTERN_TIERS"]
    top = h + tiers * TIER
    ring = [((i + 0.5) * G, y * G, 0.0) for i in range(x0, x1) for y in (y0, y1)] + [(x * G, (j + 0.5) * G, 90.0) for j in range(y0, y1) for x in (x0, x1)]
    nodes = [(i * G, y * G) for i in range(x0, x1 + 1) for y in (y0, y1)] + [(x * G, j * G) for j in range(y0 + 1, y1) for x in (x0, x1)]
    for n, (x, y, yaw) in enumerate(ring):
        add(zone, "beam", x, y, h, "Lantern_curb_%d" % n, "Lantern", yaw=yaw)
        for t in range(tiers):
            add(zone, "window", x, y, h + t * TIER, "Lantern_glass_%d_%d" % (n, t), "Lantern", yaw=yaw)
        add(zone, "eaves", x, y, top, "Lantern_eaves_%d" % n, "Lantern", yaw=yaw)
    for n, (x, y) in enumerate(nodes):
        for t in range(tiers):
            add(zone, "column_upper", x, y, h + t * TIER, "Lantern_post_%d_%d" % (n, t), "Lantern")
        add(zone, "eaves_cap", x, y, top, "Lantern_cap_%d" % n, "Lantern")
    for i in range(x0, x1):
        for j in range(y0, y1):
            add(zone, "ceiling", (i + 0.5) * G, (j + 0.5) * G, top, "Lantern_ceiling_%d_%d" % (i, j), "Lantern")
            add(zone, "roof_deck", (i + 0.5) * G, (j + 0.5) * G, top + SLAB, "Lantern_roof_%d_%d" % (i, j), "Lantern")
    for i in range(x0 + 2, x1, 2):                 # trusses across the opening, and under the Lantern's own roof
        for j in range(y0, y1):
            add(zone, "beam", i * G, (j + 0.5) * G, h, "Lantern_truss_%d_%d" % (i, j), "Lantern", yaw=90.0)
            add(zone, "beam", i * G, (j + 0.5) * G, top, "Lantern_rafter_%d_%d" % (i, j), "Lantern", yaw=90.0)


def garden(zone="Garden"):
    add(zone, "tree", PLAN["TREE"][0] * G, PLAN["TREE"][1] * G, 0.0, "Garden_tree", "Landmarks")
    add(zone, "fountain", PLAN["FOUNTAIN"][0] * G, PLAN["FOUNTAIN"][1] * G, 0.0, "Garden_fountain", "Landmarks")


def site(zone="Site"):
    """The open ground inside the boundary, in as few slabs as cover it, and the land beyond."""
    free = {(i, j) for i in range(GW) for j in range(GH) if (i, j) not in CELL}
    n = 0
    while free:
        i0, j0 = min(free, key=lambda c: (c[1], c[0]))
        i1 = i0
        while (i1 + 1, j0) in free:
            i1 += 1
        j1 = j0
        while all((i, j1 + 1) in free for i in range(i0, i1 + 1)):
            j1 += 1
        free -= {(i, j) for i in range(i0, i1 + 1) for j in range(j0, j1 + 1)}
        w, d = i1 - i0 + 1, j1 - j0 + 1
        add(zone, "lawn", (i0 + w / 2.0) * G, (j0 + d / 2.0) * G, 0.0, "Site_ground_%d" % n, "Ground", scale=(w, d, 1.0))
        n += 1
    far = 1600.0                                   # modules of land beyond the boundary, each way: out to the horizon
    for k, (cx, cy, w, d) in enumerate(((GW / 2.0, -far / 2.0, GW + 2 * far, far), (GW / 2.0, GH + far / 2.0, GW + 2 * far, far),
                                        (-far / 2.0, GH / 2.0, far, GH), (GW + far / 2.0, GH / 2.0, far, GH))):
        add(zone, "lawn", cx * G, cy * G, -1.0, "Land_beyond_%d" % k, "Ground", scale=(w, d, 1.0))


RUN, FLIGHT, SW, GOING = SOCK["stair_run"], SOCK["stair_rise"], SOCK["stair_width"], SOCK["stair_going"]
LAND_T = 25.0                                     # a landing slab: thick enough to be the top riser of the flight that reaches it


def slab(zone, cx, cy, top, sx, sy, label, folder="Stairs", thick=LAND_T, swap=SLAB_MAT):
    add(zone, "roof_deck", cx, cy, top, label, folder, scale=(sx / G, sy / G, thick / SOCK["roof_deck_thickness"]), swap=swap)


def stairs(zone="Stairs"):
    """The two dog-leg stairs (B: four floors, C: three) and stair A, one straight run up to the Main Hall's gallery.
    A flight's collision is a ramp; a landing is a plain slab. Flights of one storey lie side by side, the first on
    the low side (north / west); the floor-level landings are at the well's low end, the half landings at the other."""
    for name, s in PLAN["STAIRS"].items():
        x0, y0, x1, y1 = s["rect"]
        along_x = s["along"] == "x"
        a0, a1 = ((x0 * G + 15.0, x1 * G - 15.0) if along_x else (y0 * G + 15.0, y1 * G - 15.0))      # the well, along the flights
        c0, c1 = ((y0 * G + 15.0, y1 * G - 15.0) if along_x else (x0 * G + 15.0, x1 * G - 15.0))      # ... and across them
        land = ((a1 - a0) - RUN) / 2.0
        gap = (c1 - c0) - 2 * SW                  # the slot between the two flights
        P = (lambda a, c: (a, c)) if along_x else (lambda a, c: (c, a))
        yaw_up, yaw_back, yaw_across = (0.0, 180.0, 90.0) if along_x else (90.0, -90.0, 0.0)
        mid_c = (c0 + c1) / 2.0
        lv = [PLAN["LEVELS"][l] for l in s["levels"]]
        for k, zb in enumerate(lv[:-1]):
            t = "Stair%s_%s" % (name, s["levels"][k])
            fx, fy = P(a0 + land, c0 + SW / 2.0)
            add(zone, "stair", fx, fy, zb, t + "_flight_1", "Stairs", yaw=yaw_up)
            rx, ry = P(a0 + land, c0 + SW - 2.5)
            add(zone, "stair_rail", rx, ry, zb, t + "_rail_1", "Stairs", yaw=yaw_up, see_past=True)
            fx, fy = P(a1 - land, c1 - SW / 2.0)
            add(zone, "stair", fx, fy, zb + FLIGHT, t + "_flight_2", "Stairs", yaw=yaw_back)
            rx, ry = P(a1 - land, c1 - SW + 2.5)
            add(zone, "stair_rail", rx, ry, zb + FLIGHT, t + "_rail_2", "Stairs", yaw=yaw_back, see_past=True)
            lx, ly = P(a1 - land / 2.0, mid_c)     # the half landing
            sx, sy = P(land, c1 - c0)
            slab(zone, lx, ly, zb + FLIGHT, sx, sy, t + "_half_landing")
            gx, gy = P(a1 - land, mid_c)
            add(zone, "rail", gx, gy, zb + FLIGHT, t + "_half_guard", "Stairs", yaw=yaw_across, scale=(gap / G, 1.0, 1.0), see_past=True)
            LAMPS.append((zone, lx, ly, zb + FLIGHT - LAND_T, 16.0, 750.0, 4300.0, t + "_lamp_half"))     # a lamp under each landing: the flights below it are lit
            fx, fy = P(a0 + land / 2.0, mid_c)
            LAMPS.append((zone, fx, fy, zb + 2 * FLIGHT - LAND_T, 16.0, 750.0, 4300.0, t + "_lamp_floor"))
        for k, z in enumerate(lv[1:]):             # the floor landings above the lowest floor
            t = "Stair%s_%s" % (name, s["levels"][k + 1])
            lx, ly = P(a0 + land / 2.0, mid_c)
            sx, sy = P(land, c1 - c0)
            slab(zone, lx, ly, z, sx, sy, t + "_landing")
            top = k == len(lv) - 2
            w = SW + gap if top else gap           # the top floor: nothing goes up, so the first flight's side is guarded too
            gx, gy = P(a0 + land, (c0 + w / 2.0) if top else mid_c)
            add(zone, "rail", gx, gy, z, t + "_guard", "Stairs", yaw=yaw_across, scale=(w / G, 1.0, 1.0), see_past=True)
        cx, cy = P((a0 + a1) / 2.0, mid_c)        # one lamp under the well's roof: the light falls down the flights
        LAMPS.append((zone, cx, cy, lv[-1] + ROOM_H, 34.0, 1500.0, 4300.0, "Stair%s_lamp" % name))
    a = PLAN["STAIR_A"]                            # stair A: north, up the east side of the Main Hall
    z, x = a["zone"], (a["cell_x"] + 0.5) * G - 7.5
    foot, top = a["foot_y"] * G, a["top_y"] * G
    rest = (foot - top) - 2 * RUN                  # the landing between the two flights
    ly = foot - RUN - rest / 2.0
    add(z, "stair", x, foot, 0.0, "StairA_flight_1", "StairA", yaw=-90.0)
    add(z, "stair", x, foot - RUN - rest, FLIGHT, "StairA_flight_2", "StairA", yaw=-90.0)
    slab(z, x, ly, FLIGHT, SW, rest, "StairA_landing", folder="StairA")
    add(z, "column_upper", x, ly, 0.0, "StairA_landing_post", "StairA", scale=(1.0, 1.0, (FLIGHT - LAND_T) / TIER))
    for side in (-1.0, 1.0):
        rx = x + side * (SW / 2.0 - 2.5)
        add(z, "stair_rail", rx, foot, 0.0, "StairA_rail_1_%d" % side, "StairA", yaw=-90.0, see_past=True)
        add(z, "stair_rail", rx, foot - RUN - rest, FLIGHT, "StairA_rail_2_%d" % side, "StairA", yaw=-90.0, see_past=True)
        add(z, "rail", rx, ly, FLIGHT, "StairA_landing_rail_%d" % side, "StairA", yaw=90.0, scale=(rest / G, 1.0, 1.0), see_past=True)
    # the gallery's edge where the stair arrives: the slab's face is the last riser
    add(z, "beam", x, top - 18.0, Z_U - 12.0, "StairA_arrival", "StairA", scale=(SW / G, 1.0, 32.0 / 40.0))


def roofs(zone="Roofs"):
    """Section 1's roofs (its own generator stops at the ceilings), the fire escape, the water tank, the terrace's rails."""
    for c in sorted(S1_HALL):
        x, y = cell_xy(c)
        add(zone, "roof_deck", x, y, deck(c), "S1_roof_%d_%d" % c, "Section1")
    for c in sorted(S1_GALLERY):
        x, y = cell_xy(c)
        add(zone, "roof_deck", x, y, S1_GALLERY_ROOF, "S1_gallery_roof_%d" % c[1], "Section1", scale=(1.0, 1.0, 0.25))
    caps = {}
    for cells, h in ((S1_HALL, 900.0), (S1_MONITOR, 1125.0), (S1_GALLERY, 675.0)):
        for (i, j) in sorted(cells):
            for (orient, ei, ej, other) in (("h", i, j, (i, j - 1)), ("h", i, j + 1, (i, j + 1)), ("v", i, j, (i - 1, j)), ("v", i + 1, j, (i + 1, j))):
                if other in cells or (cells is S1_GALLERY and (other in S1_HALL or other in UC)):
                    continue
                x, y = (ei * G, (ej + 0.5) * G) if orient == "v" else ((ei + 0.5) * G, ej * G)
                add(zone, "eaves", x, y, h, "S1_eaves_%s_%d_%d_%d" % (orient, ei, ej, int(h)), "Section1", yaw=90.0 if orient == "v" else 0.0)
                for e in (((ei, ej), (ei, ej + 1)) if orient == "v" else ((ei, ej), (ei + 1, ej))):
                    caps[(e, h)] = True
    for ((i, j), h) in sorted(caps):
        if h != 675.0:
            add(zone, "eaves_cap", i * G, j * G, h, "S1_cap_%d_%d_%d" % (i, j, int(h)), "Section1")
    # E, the fire escape: yard -> the food store's roof (two flights round a landing), then a flight up to the dog hall's roof
    f = PLAN["FIRE_ESCAPE"]
    wall, EW = f["wall_x"] * G, SOCK["escape_width"]
    top = Z_U + 8.0                                # level with the eaves it lands on
    sc = (1.0, 1.0, top / (2 * FLIGHT))
    xi, xo = wall + 25.0 + EW / 2.0, wall + 35.0 + 1.5 * EW      # the inner flight (the upper one) and the outer
    y_s, y_n = (f["rows"][1] - 0.45) * G, (f["rows"][1] - 0.45) * G - RUN
    add(zone, "escape", xo, y_s, 0.0, "Escape_flight_1", "FireEscape", yaw=-90.0, scale=sc, see_past=True)
    add(zone, "escape", xi, y_n, top / 2.0, "Escape_flight_2", "FireEscape", yaw=90.0, scale=sc, see_past=True)
    x_in, x_out, deep = wall + 21.0, xo + EW / 2.0 + 2.0, 140.0
    slab(zone, (xi - EW / 2.0 + x_out) / 2.0, y_n - deep / 2.0, top / 2.0, x_out - (xi - EW / 2.0), deep, "Escape_half_landing", "FireEscape", 9.0, STEEL_MAT)
    slab(zone, (x_in + xi + EW / 2.0) / 2.0, y_s + 50.0, top, xi + EW / 2.0 - x_in, 100.0, "Escape_top_landing", "FireEscape", 9.0, STEEL_MAT)
    for k, (px, py, h) in enumerate(((x_out - 4.0, y_n - deep + 4.0, top / 2.0), (x_out - 4.0, y_n - 4.0, top / 2.0),
                                     (xi + EW / 2.0 - 4.0, y_s + 4.0, top), (xi + EW / 2.0 - 4.0, y_s + 96.0, top))):
        add(zone, "fence_post", px, py, 0.0, "Escape_leg_%d" % k, "FireEscape", scale=(1.0, 1.0, (h - 9.0) / 329.0))
    for k, (rx, ry, yaw, length, z) in enumerate((((xi - EW / 2.0 + x_out) / 2.0, y_n - deep, 0.0, x_out - (xi - EW / 2.0), top / 2.0),
                                                  (x_out, y_n - deep / 2.0, 90.0, deep, top / 2.0),
                                                  (xi - EW / 2.0, y_n - deep / 2.0, 90.0, deep, top / 2.0),
                                                  (xi + EW / 2.0, y_s + 50.0, 90.0, 100.0, top),
                                                  ((x_in + xi + EW / 2.0) / 2.0, y_s + 100.0, 0.0, xi + EW / 2.0 - x_in, top))):
        add(zone, "rail", rx, ry, z, "Escape_rail_%d" % k, "FireEscape", yaw=yaw, scale=(length / G, 1.0, 1.0), see_past=True)
    hall_roof = ROOMS["DogHall"]["h"] + SLAB + 8.0  # the dog hall's eaves
    ry = f["rows"][0] * G + 21.0 + RUN
    add(zone, "escape", wall - 125.0, ry, Z_U, "Escape_flight_roof", "FireEscape", yaw=-90.0, scale=(1.0, 1.0, (hall_roof - Z_U) / FLIGHT), see_past=True)
    add(zone, "tank", PLAN["TANK"][0] * G, PLAN["TANK"][1] * G, Z_U + ROOM_H + SLAB, "Clinic_water_tank", "Landmarks")
    for name, (px, py, top) in PLAN["DOWNPIPES"].items():     # a rainwater pipe from a roof to the ground: no collision yet - a way up, later
        for k in range(int(math.ceil(top / G))):
            zc = min((k + 0.5) * G, top - G / 2.0)
            add(zone, "pipe", px, py, zc, "Downpipe_%s_%d" % (name, k), "Downpipes", pitch=90.0)
    for (orient, i, j) in PLAN["TERRACE_RAILS"]:   # on the eaves: the terrace's guard
        x, y = (i * G, (j + 0.5) * G) if orient == "v" else ((i + 0.5) * G, j * G)
        add(zone, "rail", x, y, Z_U + 8.0, "Terrace_rail_%s_%d_%d" % (orient, i, j), "Terrace", yaw=90.0 if orient == "v" else 0.0, see_past=True)


main_hall()
garden()
site()
stairs()
roofs()


def build_rig(zone="Rig"):
    """One sun and one sky for the whole building. The sun is section 1's own. The sky gives 3.5 times the light
    it gave in section 1's own map (10.5 against 3.0): out of doors, shade lit by the old value was nearly black;
    in section 1's hall the difference is slight (Sean accepted it, 2026-12-16).
    Exposure is locked, as in section 1, but to a few values: indoors (section 1's), under the cloister's roof, in
    the open air, and below ground - the same sun that makes a pool of light on a floor would burn out a whole
    garden. Every roofed room is a volume of its value; the camera's place decides, and the values blend over a
    short distance."""
    SUN_ELEV, SUN_YAW, SUN_LUX, SKY, GATHER = globals().get("POUND_SUN", 25.0), -20.0, 16.0, 10.5, 2.0
    EV_IN, EV_WALK, EV_OUT, EV_CELLAR, BLEND = 0.9, 1.3, 2.0, 0.2, 130.0
    SKY_SEEN = 3.0                                 # the sky you SEE is this much brighter; the light it gives is unchanged (the sky light is divided by it)
    cx, cy = GW * G / 2.0, GH * G / 2.0
    sun = EAS.spawn_actor_from_class(unreal.DirectionalLight, unreal.Vector(cx, cy, 2600.0), unreal.Rotator(roll=0.0, pitch=-SUN_ELEV, yaw=SUN_YAW))
    sc = sun.get_component_by_class(unreal.DirectionalLightComponent)
    sc.set_mobility(unreal.ComponentMobility.MOVABLE)
    sc.set_intensity(SUN_LUX)
    sc.set_light_color(unreal.LinearColor(1.0, 0.82, 0.62, 1.0))
    sc.set_editor_property("light_source_angle", 1.4)
    _tagged(sun, "Sun", zone, "Lighting", RIG_TAG)
    atm = EAS.spawn_actor_from_class(unreal.SkyAtmosphere, unreal.Vector(0.0, 0.0, 0.0), unreal.Rotator())
    atm.get_component_by_class(unreal.SkyAtmosphereComponent).set_editor_property("sky_luminance_factor", unreal.LinearColor(SKY_SEEN, SKY_SEEN, SKY_SEEN, 1.0))
    _tagged(atm, "SkyAtmosphere", zone, "Lighting", RIG_TAG)
    sky = EAS.spawn_actor_from_class(unreal.SkyLight, unreal.Vector(cx, cy, 2600.0), unreal.Rotator())
    kc = sky.get_component_by_class(unreal.SkyLightComponent)
    kc.set_mobility(unreal.ComponentMobility.MOVABLE)
    kc.set_editor_property("real_time_capture", True)
    kc.set_intensity(SKY / SKY_SEEN)
    _tagged(sky, "SkyLight", zone, "Lighting", RIG_TAG)
    ppv = EAS.spawn_actor_from_class(unreal.PostProcessVolume, unreal.Vector(cx, cy, 300.0), unreal.Rotator())
    ppv.set_editor_property("unbound", True)
    st = ppv.get_editor_property("settings")
    for k, v in (("auto_exposure_method", unreal.AutoExposureMethod.AEM_HISTOGRAM),
                 ("auto_exposure_min_brightness", EV_OUT), ("auto_exposure_max_brightness", EV_OUT),
                 ("auto_exposure_bias", 0.0), ("vignette_intensity", 0.25), ("bloom_intensity", 0.15),
                 ("lumen_final_gather_quality", GATHER)):
        st.set_editor_property("override_" + k, True)
        st.set_editor_property(k, v)
    ppv.set_editor_property("settings", st)
    _tagged(ppv, "PostProcess_OpenAir", zone, "Lighting", RIG_TAG)
    for name, r in ROOMS.items():
        if r["kind"] in ("ext", "void", "gallery", "ramp"):
            continue
        base = PLAN["LEVELS"][r["level"]]
        ev = EV_WALK if r["kind"] == "walk" else EV_CELLAR if r["level"] == "B" else EV_IN
        top = 900.0 if r["kind"] == "own" else r["h"]
        blend, prio = (BLEND if r["level"] != "B" else 60.0), 1.0
        boxes = [(rc, top, blend) for rc in r["rects"]]
        if name == "CatHolding":
            # An area whose exposure changes on its own (ACatLockdownArea). Its neighbours reach BLEND through the shared
            # walls, which nobody can see while they all hold one value; once this area cleared to 0.45, a camera within
            # 130 of a wall was drawn back to their 0.9 (Sean, 2026-12-21). So it wins inside its own walls, and its own
            # edge is half a wall: neither side reaches into the other's room. Two boxes, because the rooms east of the
            # aisle have another floor over them, which this area must not win.
            # The hatch is the one opening players cross between two values: a box behind it eases the change over 75 on the
            # corridor's side, or it lands within a few frames (measured: half a stop in 0.15 s at a run).
            prio = 2.0
            (x0, y0, x1, y1), = r["rects"]
            boxes = [((x0, y0, 8, y1), 900.0, 15.0), ((8, y0, x1, y1), 450.0, 15.0), ((940.0 / G, 3060.0 / G, 1085.0 / G, y1), 300.0, 75.0)]
        for n, ((x0, y0, x1, y1), top, blend) in enumerate(boxes):
            v = EAS.spawn_actor_from_class(unreal.PostProcessVolume, unreal.Vector((x0 + x1) * G / 2.0, (y0 + y1) * G / 2.0, base + top / 2.0), unreal.Rotator())
            v.set_actor_scale3d(unreal.Vector((x1 - x0) * G / 200.0, (y1 - y0) * G / 200.0, top / 200.0))     # the volume's own box is 200 each way
            v.set_editor_property("unbound", False)
            v.set_editor_property("priority", prio)
            v.set_editor_property("blend_radius", blend)
            st = v.get_editor_property("settings")
            for k in ("auto_exposure_min_brightness", "auto_exposure_max_brightness"):
                st.set_editor_property("override_" + k, True)
                st.set_editor_property(k, ev)
            v.set_editor_property("settings", st)
            _tagged(v, "Exposure_%s_%d" % (name, n), zone, "Exposure", RIG_TAG)
    ws = UES.get_editor_world().get_world_settings()
    ws.modify(True)
    ws.set_editor_property("default_game_mode", GM_CLS)


# ---------------------------------------------------------------- wipe the zones being rebuilt, then place their parts
if globals().get("POUND_DRY"):                    # work the plan out and stop: counts only, nothing placed or deleted
    per = {}
    for p in PARTS:
        per[p[0]] = per.get(p[0], 0) + 1
    print("DRY RUN: %d parts, %d lamps, by zone %s" % (len(PARTS), len(LAMPS), dict(sorted(per.items()))))
    UNDO.cancel()
else:
    names = [unreal.Name("Zone_" + z) for z in DO if z not in PLAN["EXTERNAL"]] + [unreal.Name("PoundTemp")]
    gone = 0
    for a in EAS.get_all_level_actors():
        if any(n in a.tags for n in names):
            EAS.destroy_actor(a)
            gone += 1
    print("DELETED: %d actor(s) of %s" % (gone, DO))
    HOSTED = {}
    for zone in DO:
        if zone in PLAN["EXTERNAL"]:
            ns = {"POUND_HOST": {"map": MAP_NAME}, "__name__": "pound_hosted_section"}
            with open(os.path.join(TOOLS, "unreal", PLAN["EXTERNAL"][zone]), "r", encoding="utf-8") as fh:
                exec(fh.read(), ns)
            HOSTED[zone] = ns.get("REPORT", "")
        elif zone == "Rig":
            build_rig()
    for p in PARTS:
        if p[0] in DO:
            put(*p)
    for l in LAMPS:
        if l[0] in DO:
            lamp(l[1], l[2], l[3], l[4], l[5], l[6], l[0], l[7])

    UNDO.cancel()                                 # see UNDO HISTORY: nothing of this run stays in the undo history
    saved = LES.save_current_level() if globals().get("POUND_SAVE", True) else "not asked"
    acts = EAS.get_all_level_actors()
    per = {}
    for a in acts:
        for t in a.tags:
            if str(t).startswith("Zone_"):
                per[str(t)[5:]] = per.get(str(t)[5:], 0) + 1
    tris = sum(a.static_mesh_component.static_mesh.get_num_triangles(0) for a in acts
               if isinstance(a, unreal.StaticMeshActor) and a.static_mesh_component.static_mesh)
    REPORT = "BUILT %s in %s | spawned %s | map now: %d actors, %d triangles placed, by zone %s | saved %s" % (
        DO, MAP_NAME, {z: COUNT.get(z, 0) for z in DO if z not in HOSTED}, len(acts), tris, dict(sorted(per.items())), saved)
    print(REPORT)
    for z, r in HOSTED.items():
        print("HOSTED %s: %s" % (z, r))
    os.makedirs(os.path.join(PROJECT, "Saved", "Pound"), exist_ok=True)
    with open(os.path.join(PROJECT, "Saved", "Pound", "facility_build.txt"), "a", encoding="utf-8") as fh:
        fh.write(REPORT + "\n")
