# Pound_Facility: the whole pound as ONE map - the building's permanent shell.  (2026-12-16, step 1: the ground floor)
#
# Everything is derived from one plan, Tools/Pound/facility_plan.py: rooms on the 225 grid, their heights and lids,
# and what stands on each edge. This script turns that into floors, ceilings, roof decks, walls, columns, beams,
# eaves, fences and house lights, all from kit pieces. It is built in ZONES; each actor carries PoundGen (lights:
# PoundRig) plus Zone_<name>, and a zone is wiped and rebuilt without touching the others:
#
#   import unreal; exec(open(r"C:\Projects\CatVentures\Tools\Pound\unreal\pound_facility.py").read())        # every zone
#   import unreal; POUND_ZONES = ["Garden", "Rig"]; exec(open(r"...\pound_facility.py").read())             # only these
#
# Zones: the plan's ZONES, plus "Rig" (sun, sky, exposure, world settings). The zone "CatHolding" is section 1:
# it is built by its own generator, pound_catholding.py, run here in host mode - the shell places nothing in its
# cells or on its walls. A section that is furnished later is handed over the same way (the plan's EXTERNAL).
# A wall between two zones belongs to the zone listed first in the plan.
#
# AXES. X east, Y south, Z up; cell (i, j) spans 225 i .. 225 (i + 1) by 225 j .. 225 (j + 1). Levels: ground 0,
# the upper floor and the low roofs 494 (step 2), high roofs about 944, the Main Hall 1350, the Lantern 1800.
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

PROJECT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())
TOOLS = os.path.join(PROJECT, "Tools", "Pound")
PLAN = {}
with open(os.path.join(TOOLS, "facility_plan.py"), "r", encoding="utf-8") as fh:
    exec(fh.read(), PLAN)
G, GW, GH = PLAN["G"], PLAN["GW"], PLAN["GH"]
ROOM_H, TIER, UPPER_TOP, SLAB = PLAN["ROOM_H"], PLAN["TIER"], PLAN["UPPER_TOP"], PLAN["SLAB"]
ROOMS, CELL, room_at, lid_of = PLAN["ROOMS"], PLAN["CELL"], PLAN["room_at"], PLAN["lid_of"]
ZONES = PLAN["ZONES"]
ZI = {z: n for n, z in enumerate(ZONES)}
DO = list(globals().get("POUND_ZONES") or (ZONES + ["Rig"]))
assert all(z in ZONES or z == "Rig" for z in DO), "unknown zone in %s" % DO

M, SLOTS, TRIS = {}, {}, {}                      # every kit piece by its key | its material slot names | its triangles
for man_name in ("arch_manifest.json", "kit_manifest.json", "utility_manifest.json", "furniture_manifest.json",
                 "fitout_manifest.json", "shell_manifest.json"):
    with open(os.path.join(TOOLS, "manifest", man_name), "r", encoding="utf-8") as fh:
        man = json.load(fh)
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


GM_CLS = unreal.load_class(None, "/Game/Core/GM_CatVentures.GM_CatVentures_C")
assert GM_CLS
TINT = {"clinic": mat("MI_Pound_Dado_Clinic"), "dog": mat("MI_Pound_Dado_Dog"), "public": mat("MI_Pound_Dado_Public")}
CLEAR = {"MI_Pound_Glass": mat("MI_Pound_GlassClear")}
CONCRETE = {"MI_Pound_Paving": mat("MI_Pound_Concrete")}
CAM, IGNORE = unreal.CollisionChannel.ECC_CAMERA, unreal.CollisionResponseType.ECR_IGNORE
COUNT, TRI = {}, {}


def _tagged(a, label, zone, folder, tag=TAG):
    a.set_actor_label(label)
    a.set_folder_path(unreal.Name("Facility/%s/%s" % (zone, folder)))
    a.set_editor_property("tags", [unreal.Name(tag), unreal.Name("Zone_" + zone)])
    COUNT[zone] = COUNT.get(zone, 0) + 1


def put(key, x, y, z, label, zone, folder, yaw=0.0, scale=None, swap=None, see_past=False):
    a = EAS.spawn_actor_from_class(unreal.StaticMeshActor, unreal.Vector(x, y, z), unreal.Rotator(roll=0.0, pitch=0.0, yaw=yaw))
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
    put("light", x, y, ceil, label + "_fixture", zone, "Lights")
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


def height(name):
    return ROOMS[name]["h"] if kind(name) in ("room", "walk") else 0.0


def final_top(name, cell):
    """How high this cell's building will stand when step 2 is done: what an eaves must look over."""
    if kind(name) not in ("room", "walk"):
        return 0.0
    return max(ROOMS[name]["h"], UPPER_TOP) if lid_of(*cell) in ("upper", "open") else ROOMS[name]["h"]


GROUND = {"W": ["wall"], "N": ["wall_low", "window"], "D": ["wall_door"], "G": ["glazed"], "A": ["arch"], "S": ["arch"],
          "O": ["open"], "C": ["wall_crawl"]}
HGT = {"wall": ROOM_H, "wall_door": ROOM_H, "wall_crawl": ROOM_H, "open": ROOM_H, "arch": ROOM_H, "glazed": ROOM_H,
       "wall_low": TIER, "window": TIER, "wall_upper": TIER, "wall_hatch": TIER, "gap": TIER}
S1 = ROOMS["CatHolding"]["rects"][0]


def own_node(i, j):
    return S1[0] <= i <= S1[2] and S1[1] <= j <= S1[3]


ED = {}                                           # edge -> what stands on it
for orient, ni, nj in (("v", GW + 1, GH), ("h", GW, GH + 1)):
    for i in range(ni):
        for j in range(nj):
            ca, cb = ((i - 1, j), (i, j)) if orient == "v" else ((i, j - 1), (i, j))
            a, b = room_at(*ca), room_at(*cb)
            ka, kb = kind(a), kind(b)
            if (a is None and b is None) or "own" in (ka, kb):
                continue
            letter = PLAN["EDGES"].get((orient, i, j))
            if letter is None:
                if a == b:
                    continue
                letter = "Y" if None in (ka, kb) else None if {ka, kb} <= {"ext", "site"} else "W"
            if letter in (None, "_"):
                continue
            zone = min((zone_of(n) for n in (a, b) if n is not None), key=lambda z: ZI[z])
            e = {"letter": letter, "zone": zone, "x": i * G if orient == "v" else (i + 0.5) * G,
                 "y": (j + 0.5) * G if orient == "v" else j * G, "yaw": 90.0 if orient == "v" else 0.0,
                 "cells": (ca, cb), "rooms": (a, b), "struct": letter in GROUND}
            if e["struct"]:
                top = max(height(a), height(b), ROOM_H)
                n_up = int(round((top - ROOM_H) / TIER))
                up = list(PLAN["UPPERS"].get((orient, i, j), []))[:n_up]
                e["stack"] = GROUND[letter] + up + ["wall_upper"] * (n_up - len(up))
                e["top"] = top
                tints = sorted((ZI[zone_of(n)], ROOMS[n]["wing"]) for n in (a, b) if n in ROOMS and ROOMS[n]["wing"] in TINT)
                e["tint"] = tints[0][1] if tints else None
                e["clear"] = all(k in ("room", "walk", "ext") for k in (ka, kb))
                tops = [(final_top(a, ca), lid_of(*ca) if a in ROOMS else None, height(a)), (final_top(b, cb), lid_of(*cb) if b in ROOMS else None, height(b))]
                e["eaves"] = any(lid in ("roof", "hall") and h == top and other[0] < top for (ft, lid, h), other in (tops, tops[::-1]))
            ED[(orient, i, j)] = e


def at_node(i, j):
    return [ED[k] for k in (("h", i - 1, j), ("h", i, j), ("v", i, j - 1), ("v", i, j)) if k in ED]


def swaps(e, key):
    s = {}
    if e.get("tint") and "MI_Pound_Dado" in SLOTS[key]:
        s["MI_Pound_Dado"] = TINT[e["tint"]]
    return s


# ---------------------------------------------------------------- wipe the zones being rebuilt
names = [unreal.Name("Zone_" + z) for z in DO if z not in PLAN["EXTERNAL"]] + [unreal.Name("PoundTemp")]
gone = 0
for a in EAS.get_all_level_actors():
    if any(n in a.tags for n in names):
        EAS.destroy_actor(a)
        gone += 1
print("DELETED: %d actor(s) of %s" % (gone, DO))


# ---------------------------------------------------------------- one zone of the shell
def build_zone(zone):
    # floors and lids, cell by cell
    for (i, j), name in CELL.items():
        r = ROOMS[name]
        if r["zone"] != zone or r["kind"] == "own":
            continue
        x, y, tag = (i + 0.5) * G, (j + 0.5) * G, "%s_%d_%d" % (name, i, j)
        f = r["floor"]
        if f == "garden":
            fx, fy = PLAN["FOUNTAIN"]
            f = "paving" if (i in (16, 23) or j in (10, 17) or (i in (fx - 1, fx) and j in (fy - 1, fy))) else "lawn"
        if f == "tile":
            if (i, j) in PLAN["DRAINS"]:
                put("floor_drain", x, y, 0.0, tag + "_floor_drain", zone, "Floor", yaw=PLAN["DRAINS"][(i, j)])
            else:
                put("floor", x, y, 0.0, tag + "_floor", zone, "Floor")
        elif f == "lawn":
            put("lawn", x, y, 0.0, tag + "_lawn", zone, "Ground")
        else:
            put("paving", x, y, 0.0, tag + "_" + f, zone, "Ground", swap=CONCRETE if f == "concrete" else None)
        lid = lid_of(i, j)
        L = PLAN["LANTERN"]
        if lid in ("roof", "upper", "hall") and not (name == "MainHall" and L[0] <= i < L[2] and L[1] <= j < L[3]):
            put("ceiling", x, y, r["h"], tag + "_ceiling", zone, "Ceiling")
            if lid in ("roof", "hall"):
                put("roof_deck", x, y, r["h"] + SLAB, tag + "_roof", zone, "Roof")
    # walls, their beams and eaves
    for (orient, i, j), e in ED.items():
        if e["zone"] != zone:
            continue
        tag = "%s_%d_%d" % (orient, i, j)
        if not e["struct"]:
            put("fence" if e["letter"] == "F" else "yard_wall", e["x"], e["y"], 0.0, tag + "_" + e["letter"], zone, "Yard", yaw=e["yaw"],
                see_past=e["letter"] == "F")
            continue
        z = 0.0
        for n, key in enumerate(e["stack"]):
            if key not in ("open", "gap"):
                sw = swaps(e, key)
                if e["clear"] and z < ROOM_H:
                    sw.update(CLEAR)
                put(key, e["x"], e["y"], z, "%s_%d_%s" % (tag, n, key), zone, "Walls", yaw=e["yaw"], swap=sw)
            z += HGT[key]
        if e["letter"] == "S":
            put("dwarf_wall", e["x"], e["y"], 0.0, tag + "_sill", zone, "Walls", yaw=e["yaw"])
        if e["letter"] == "O":
            put("beam", e["x"], e["y"], ROOM_H, tag + "_lintel", zone, "Structure", yaw=e["yaw"])
        if e["top"] > ROOM_H:
            put("beam", e["x"], e["y"], e["top"], tag + "_beam_top", zone, "Structure", yaw=e["yaw"])
        if e["eaves"]:
            put("eaves", e["x"], e["y"], e["top"], tag + "_eaves", zone, "Roof", yaw=e["yaw"])
    # roof beams across the halls, east-west on every grid line
    for name, r in ROOMS.items():
        if r["zone"] != zone or r["lid"] != "hall":
            continue
        L = PLAN["LANTERN"] if name == "MainHall" else (0, 0, 0, 0)
        for (i, j), n2 in CELL.items():
            if n2 == name and CELL.get((i, j - 1)) == name and not (L[0] <= i < L[2] and L[1] <= j <= L[3]):
                put("beam", (i + 0.5) * G, j * G, r["h"], "%s_roofbeam_%d_%d" % (name, i, j), zone, "Structure")
    # columns, posts and eaves caps, node by node
    for i in range(GW + 1):
        for j in range(GH + 1):
            es = at_node(i, j)
            if not es or own_node(i, j) or min(ZI[e["zone"]] for e in es) != ZI[zone]:
                continue
            x, y, tag = i * G, j * G, "n_%d_%d" % (i, j)
            st = [e for e in es if e["struct"]]
            if st:
                tints = [e["tint"] for e in st if e["tint"]]
                sw = {"MI_Pound_Dado": TINT[max(set(tints), key=tints.count)]} if tints else None
                put("column", x, y, 0.0, tag + "_column", zone, "Structure", swap=sw)
                z = ROOM_H
                while z < max(e["top"] for e in st) - 1.0:
                    put("column_upper", x, y, z, "%s_column_%d" % (tag, int(z)), zone, "Structure")
                    z += TIER
                for z in sorted(set(e["top"] for e in st if e["eaves"])):
                    put("eaves_cap", x, y, z, "%s_cap_%d" % (tag, int(z)), zone, "Roof")
            else:
                put("yard_post" if any(e["letter"] == "Y" for e in es) else "fence_post", x, y, 0.0, tag + "_post", zone, "Yard")
    # house lights: plain working light, room by room (each section's own lighting comes with its furnishing)
    KELVIN = {"cat": 4300.0, "service": 4300.0, "clinic": 5200.0, "dog": 5600.0, "public": 3600.0, "cloister": 3100.0}
    for name, r in ROOMS.items():
        if r["zone"] != zone or r["kind"] not in ("room", "walk") or not r["lamps"]:
            continue
        hall = r["lamps"] == "hall"
        for n, (x0, y0, x1, y1) in enumerate(r["rects"]):
            if hall and n:
                continue
            if hall:                              # the whole hall as one field
                x0, y0 = min(q[0] for q in r["rects"]), min(q[1] for q in r["rects"])
                x1, y1 = max(q[2] for q in r["rects"]), max(q[3] for q in r["rects"])
            nx = 1 if x1 - x0 <= 4 else int(math.ceil((x1 - x0) / 3.5))
            ny = 1 if y1 - y0 <= 4 else int(math.ceil((y1 - y0) / 3.5))
            for a in range(nx):
                for b in range(ny):
                    cx, cy = x0 + (a + 0.5) * (x1 - x0) / nx, y0 + (b + 0.5) * (y1 - y0) / ny
                    if lid_of(int(cx - 0.01), int(cy - 0.01)) not in ("roof", "upper", "hall"):
                        continue                  # under an open lid: daylight
                    lamp(cx * G, cy * G, r["h"], 40.0 if hall else 22.0, 1500.0 if hall else 950.0, KELVIN[r["wing"]], zone,
                         "%s_lamp_%d_%d_%d" % (name, n, a, b))


def build_main_hall(zone="MainHall"):
    """What no rule gives: the columns and beams that will carry the gallery, and the Lantern over the roof."""
    sw = {"MI_Pound_Dado": TINT["public"]}
    for (i, j) in PLAN["GALLERY_COLUMNS"]:
        put("column", i * G, j * G, 0.0, "Gallery_column_%d_%d" % (i, j), zone, "Gallery", swap=sw)
    for (i, j) in PLAN["GALLERY_BEAMS"]["h"]:
        put("beam", (i + 0.5) * G, j * G, ROOM_H, "Gallery_beam_h_%d_%d" % (i, j), zone, "Gallery")
    for (i, j) in PLAN["GALLERY_BEAMS"]["v"]:
        put("beam", i * G, (j + 0.5) * G, ROOM_H, "Gallery_beam_v_%d_%d" % (i, j), zone, "Gallery", yaw=90.0)
    x0, y0, x1, y1 = PLAN["LANTERN"]
    h, tiers = ROOMS["MainHall"]["h"], PLAN["LANTERN_TIERS"]
    top = h + tiers * TIER
    ring = [((i + 0.5) * G, y * G, 0.0) for i in range(x0, x1) for y in (y0, y1)] + [(x * G, (j + 0.5) * G, 90.0) for j in range(y0, y1) for x in (x0, x1)]
    nodes = [(i * G, y * G) for i in range(x0, x1 + 1) for y in (y0, y1)] + [(x * G, j * G) for j in range(y0 + 1, y1) for x in (x0, x1)]
    for n, (x, y, yaw) in enumerate(ring):
        put("beam", x, y, h, "Lantern_curb_%d" % n, zone, "Lantern", yaw=yaw)
        for t in range(tiers):
            put("window", x, y, h + t * TIER, "Lantern_glass_%d_%d" % (n, t), zone, "Lantern", yaw=yaw)
        put("eaves", x, y, top, "Lantern_eaves_%d" % n, zone, "Lantern", yaw=yaw)
    for n, (x, y) in enumerate(nodes):
        for t in range(tiers):
            put("column_upper", x, y, h + t * TIER, "Lantern_post_%d_%d" % (n, t), zone, "Lantern")
        put("eaves_cap", x, y, top, "Lantern_cap_%d" % n, zone, "Lantern")
    for i in range(x0, x1):
        for j in range(y0, y1):
            put("ceiling", (i + 0.5) * G, (j + 0.5) * G, top, "Lantern_ceiling_%d_%d" % (i, j), zone, "Lantern")
            put("roof_deck", (i + 0.5) * G, (j + 0.5) * G, top + SLAB, "Lantern_roof_%d_%d" % (i, j), zone, "Lantern")
    for i in range(x0 + 2, x1, 2):                 # trusses across the opening, and under the Lantern's own roof
        for j in range(y0, y1):
            put("beam", i * G, (j + 0.5) * G, h, "Lantern_truss_%d_%d" % (i, j), zone, "Lantern", yaw=90.0)
            put("beam", i * G, (j + 0.5) * G, top, "Lantern_rafter_%d_%d" % (i, j), zone, "Lantern", yaw=90.0)


def build_garden(zone="Garden"):
    put("tree", PLAN["TREE"][0] * G, PLAN["TREE"][1] * G, 0.0, "Garden_tree", zone, "Landmarks")
    put("fountain", PLAN["FOUNTAIN"][0] * G, PLAN["FOUNTAIN"][1] * G, 0.0, "Garden_fountain", zone, "Landmarks")


def build_site(zone="Site"):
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
        put("lawn", (i0 + w / 2.0) * G, (j0 + d / 2.0) * G, 0.0, "Site_ground_%d" % n, zone, "Ground", scale=(w, d, 1.0))
        n += 1
    far = 1600.0                                   # modules of land beyond the boundary, each way: out to the horizon
    for k, (cx, cy, w, d) in enumerate(((GW / 2.0, -far / 2.0, GW + 2 * far, far), (GW / 2.0, GH + far / 2.0, GW + 2 * far, far),
                                        (-far / 2.0, GH / 2.0, far, GH), (GW + far / 2.0, GH / 2.0, far, GH))):
        put("lawn", cx * G, cy * G, -1.0, "Land_beyond_%d" % k, zone, "Ground", scale=(w, d, 1.0))


def build_rig(zone="Rig"):
    """One sun and one sky for the whole building. The sun is section 1's own. The sky gives 3.5 times the light
    it gave in section 1's own map (10.5 against 3.0): out of doors, shade lit by the old value was nearly black;
    in section 1's hall the difference is slight (compared 2026-12-16, both in the milestone report).
    Exposure is locked, as in section 1, but to three values: indoors (section 1's), under the cloister's roof, and
    in the open air - the same sun that makes a pool of light on a floor would burn out a whole garden. Every roofed
    room is a volume of the indoor value; the camera's place decides, and the values blend over a short distance."""
    SUN_ELEV, SUN_YAW, SUN_LUX, SKY, GATHER = 25.0, -20.0, 16.0, 10.5, 2.0
    EV_IN, EV_WALK, EV_OUT, BLEND = 0.9, 1.3, 2.0, 130.0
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
        if r["kind"] == "ext":
            continue
        ev, top = (EV_WALK, r["h"]) if r["kind"] == "walk" else (EV_IN, 900.0 if r["kind"] == "own" else r["h"])
        for n, (x0, y0, x1, y1) in enumerate(r["rects"]):
            v = EAS.spawn_actor_from_class(unreal.PostProcessVolume, unreal.Vector((x0 + x1) * G / 2.0, (y0 + y1) * G / 2.0, top / 2.0), unreal.Rotator())
            v.set_actor_scale3d(unreal.Vector((x1 - x0) * G / 200.0, (y1 - y0) * G / 200.0, top / 200.0))     # the volume's own box is 200 each way
            v.set_editor_property("unbound", False)
            v.set_editor_property("priority", 1.0)
            v.set_editor_property("blend_radius", BLEND)
            st = v.get_editor_property("settings")
            for k in ("auto_exposure_min_brightness", "auto_exposure_max_brightness"):
                st.set_editor_property("override_" + k, True)
                st.set_editor_property(k, ev)
            v.set_editor_property("settings", st)
            _tagged(v, "Exposure_%s_%d" % (name, n), zone, "Exposure", RIG_TAG)
    ws = UES.get_editor_world().get_world_settings()
    ws.modify(True)
    ws.set_editor_property("default_game_mode", GM_CLS)


# ---------------------------------------------------------------- build
HOSTED = {}
for zone in DO:
    if zone in PLAN["EXTERNAL"]:
        ns = {"POUND_HOST": {"map": MAP_NAME}, "__name__": "pound_hosted_section"}
        with open(os.path.join(TOOLS, "unreal", PLAN["EXTERNAL"][zone]), "r", encoding="utf-8") as fh:
            exec(fh.read(), ns)
        HOSTED[zone] = ns.get("REPORT", "")
        continue
    if zone == "Rig":
        build_rig()
        continue
    build_zone(zone)
    if zone == "MainHall":
        build_main_hall()
    elif zone == "Garden":
        build_garden()
    elif zone == "Site":
        build_site()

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
