# pound_front.py: M1 The Front, a playable blockout inside Pound_Facility.  (2026-12-24)
#
# A layer in its own zone (PoundGen + Zone_TheFront), like the boiler room. It only ADDS actors and only wipes its own.
# The machine and the painted lines are C++ (CatFront.h); here stand the staff's cage, the boarded arches, the safety
# fence, lamps and the places of the lines. World coordinates: +x east, +y south.
#
#   import unreal; exec(open(r"C:\Projects\CatVentures\Tools\Pound\unreal\pound_front.py").read())
#   The first run imports the spool and ends; run it once more.
#   After loading the map, wait a few seconds: the stairs are traced, and the floor is not there at once.
import math
import os

import unreal

MAP_NAME, ZONE_TAG, FOLDER = "Pound_Facility", "Zone_TheFront", "Facility/TheFront"
TOOLS = r"C:\Projects\CatVentures\Tools\Pound"
EAL, MEL = unreal.EditorAssetLibrary, unreal.MaterialEditingLibrary
AT = unreal.AssetToolsHelpers.get_asset_tools()
EAS = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
LES = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
UES = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem)
SMS = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem)
SL, ML, V = unreal.SystemLibrary, unreal.MathLibrary, unreal.Vector
assert UES.get_game_world() is None, "stop PIE first"
assert UES.get_editor_world().get_name() == MAP_NAME, "open Pound_Facility first"
FRONT_CLS = unreal.load_class(None, "/Script/CatVentures.CatFront")
LINE_CLS = unreal.load_class(None, "/Script/CatVentures.CatFrontLine")
PROP_CLS = unreal.load_class(None, "/Script/CatVentures.CatLooseProp")
assert FRONT_CLS and LINE_CLS and PROP_CLS, "build the C++ first"
PROTO = "/Game/Prototypes/TheFront/"


def load(p):
    return unreal.load_object(None, "%s.%s" % (p, p.rsplit("/", 1)[1])) if EAL.does_asset_exist(p) else None


# ---------------------------------------------------------------- the spool: 44 long, 28 across its flanges, lying along X. (21 lay under the paw: a swat goes by 33 above the floor)
OBJ = os.path.join(TOOLS, "unreal", "front_spool.obj")


def write_spool():
    prof = ((-22, 0), (-22, 14), (-15, 14), (-15, 8), (15, 8), (15, 14), (22, 14), (22, 0))      # (x, radius)
    n, out, faces = 20, ["# the drive's missing piece, 44 x 28 cm, pivot in the middle", "o SM_Front_Spool"], []
    vi = 0
    for (x0, r0), (x1, r1) in zip(prof, prof[1:]):
        dx, dr = x1 - x0, r1 - r0
        l = math.hypot(dx, dr)
        nx, nr = -dr / l, dx / l
        for k in range(n):
            a, b = 2 * math.pi * k / n, 2 * math.pi * (k + 1) / n
            q = [(x0, r0, a), (x1, r1, a), (x1, r1, b), (x0, r0, b)]
            if r0 == 0:
                q = [q[0], q[1], q[2]]
            elif r1 == 0:
                q = [q[0], q[1], q[3]]
            for x, r, t in q:
                out.append("v %.4f %.4f %.4f" % (x, r * math.cos(t), r * math.sin(t)))
                out.append("vt %.4f %.4f" % (x / 44.0 + 0.5, t / 6.2832))
                out.append("vn %.4f %.4f %.4f" % (nx, nr * math.cos(t), nr * math.sin(t)))
            ids = list(range(vi + 1, vi + 1 + len(q)))
            vi += len(q)
            faces.append("f " + " ".join("%d/%d/%d" % (i, i, i) for i in reversed(ids)))
    with open(OBJ, "w") as fh:
        fh.write("\n".join(out + faces) + "\n")


SPOOL = load(PROTO + "SM_Front_Spool")
if not SPOOL or abs(SPOOL.get_bounding_box().max.z - 14.0) > 0.3:
    write_spool()

    def _import(_dt):
        unreal.unregister_slate_post_tick_callback(globals()["_FRONT_IMPORT"])
        t = unreal.AssetImportTask()
        for k, v in (("filename", OBJ), ("destination_path", PROTO[:-1]), ("destination_name", "SM_Front_Spool"), ("automated", True), ("replace_existing", True), ("save", True)):
            t.set_editor_property(k, v)
        AT.import_asset_tasks([t])
        print("IMPORTED:", list(t.get_editor_property("imported_object_paths")))

    _FRONT_IMPORT = unreal.register_slate_post_tick_callback(_import)
    raise SystemExit("importing the spool: run this again")
ext = SPOOL.get_bounding_box().max
assert abs(ext.x - 22) < 0.2 and abs(ext.z - 14.0) < 0.3, ext


# ---------------------------------------------------------------- paint: dim while its wing is to do; lit, with light running to the front, once clear
TINT = {"Cats": (0.42, 0.07, 0.95), "Clinic": (0.03, 0.75, 0.30), "Below": (0.02, 0.33, 1.0), "Dogs": (1.0, 0.17, 0.01), "Part": (1.0, 0.60, 0.02)}
PAINT_HLSL = """float p = frac(D / 700.0 + T * 0.40);
float k = pow(saturate(1.0 - abs(p * 2.0 - 1.0)), 5.0);
return Tint * lerp(DIM, 1.1 + 7.0 * k, Lit);"""
DIM = "0.30"


def paint_materials():
    path = PROTO + "M_Front_Paint"
    m = load(path)
    if not m or globals().get("FRONT_REBUILD_PAINT"):
        if m:
            MEL.delete_all_material_expressions(m)
        else:
            m = AT.create_asset("M_Front_Paint", PROTO[:-1], unreal.Material, unreal.MaterialFactoryNew())
            print("CREATED:", path)
        m.set_editor_property("used_with_instanced_static_meshes", True)
        mk = lambda c, x, y: MEL.create_material_expression(m, c, x, y)
        tint = mk(unreal.MaterialExpressionVectorParameter, -900, -100)
        tint.set_editor_property("parameter_name", "Tint")
        lit = mk(unreal.MaterialExpressionScalarParameter, -900, 120)
        lit.set_editor_property("parameter_name", "Lit")
        d = mk(unreal.MaterialExpressionPerInstanceCustomData, -900, 240)
        t = mk(unreal.MaterialExpressionTime, -900, 360)
        c = mk(unreal.MaterialExpressionCustom, -500, 100)
        c.set_editor_property("code", PAINT_HLSL.replace("DIM", DIM))
        c.set_editor_property("output_type", unreal.CustomMaterialOutputType.CMOT_FLOAT3)
        ins = []
        for n in ("Tint", "Lit", "D", "T"):
            i = unreal.CustomInput()
            i.set_editor_property("input_name", n)
            ins.append(i)
        c.set_editor_property("inputs", ins)
        for e, n in ((tint, "Tint"), (lit, "Lit"), (d, "D"), (t, "T")):
            assert MEL.connect_material_expressions(e, "", c, n), n
        body = mk(unreal.MaterialExpressionConstant, -500, -200)
        body.set_editor_property("r", 0.6)
        base = mk(unreal.MaterialExpressionMultiply, -300, -150)
        rough = mk(unreal.MaterialExpressionConstant, -300, 300)
        rough.set_editor_property("r", 0.7)
        assert MEL.connect_material_expressions(tint, "", base, "A") and MEL.connect_material_expressions(body, "", base, "B")
        assert MEL.connect_material_property(base, "", unreal.MaterialProperty.MP_BASE_COLOR)
        assert MEL.connect_material_property(c, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
        assert MEL.connect_material_property(rough, "", unreal.MaterialProperty.MP_ROUGHNESS)
        MEL.recompile_material(m)
        EAL.save_loaded_asset(m, False)
    out = {}
    for n, rgb in TINT.items():
        p = PROTO + "MI_Front_" + n
        mi = load(p)
        if not mi:
            mi = AT.create_asset("MI_Front_" + n, PROTO[:-1], unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
            MEL.set_material_instance_parent(mi, m)
            print("CREATED:", p)
        MEL.set_material_instance_vector_parameter_value(mi, "Tint", unreal.LinearColor(*rgb, 1.0))
        MEL.update_material_instance(mi)
        EAL.save_loaded_asset(mi, False)
        out[n] = mi
    b = load(PROTO + "MI_Front_Back")
    if not b:
        b = AT.create_asset("MI_Front_Back", PROTO[:-1], unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
        MEL.set_material_instance_parent(b, m)
        MEL.set_material_instance_vector_parameter_value(b, "Tint", unreal.LinearColor(0.012, 0.013, 0.016, 1.0))
        EAL.save_loaded_asset(b, False)
        print("CREATED: MI_Front_Back")
    out["Back"] = b
    s = load(PROTO + "MI_Front_Slat")
    if not s:
        s = AT.create_asset("MI_Front_Slat", PROTO[:-1], unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
        MEL.set_material_instance_parent(s, m)
        MEL.set_material_instance_vector_parameter_value(s, "Tint", unreal.LinearColor(0.10, 0.11, 0.12, 1.0))
        EAL.save_loaded_asset(s, False)
        print("CREATED: MI_Front_Slat")
    out["Slat"] = s
    return out


PAINT = paint_materials()


def pmat(n):
    m = load("/Game/Pound/Materials/MI_Pound_" + n)
    assert m, n
    return m


def kit(n):
    m = load("/Game/Pound/Meshes/SM_Pound_" + n)
    assert m, n
    return m


YEL, STL, DRK, CHAR, WARM = (pmat(n) for n in ("SafetyYellow", "Steel", "DarkGrey", "Charcoal", "WarmWhite"))
CUBE = unreal.load_object(None, "/Engine/BasicShapes/Cube.Cube")
if globals().get("FRONT_REBUILD_SPOOL") or SPOOL.get_material(0) != YEL or SMS.get_simple_collision_count(SPOOL) + SMS.get_convex_collision_count(SPOOL) != 1:
    SMS.remove_collisions(SPOOL)
    assert SMS.set_convex_decomposition_collisions(SPOOL, 1, 32, 100000)      # one round hull: it rolls
    SPOOL.set_material(0, YEL)
    EAL.save_loaded_asset(SPOOL, False)
GC = load(PROTO + "GC_Front_Spool")
if not GC or globals().get("FRONT_REBUILD_SPOOL"):
    GC = GC or AT.create_asset("GC_Front_Spool", PROTO[:-1], unreal.GeometryCollection, None)
    assert unreal.CatPoundEditorLibrary.build_loose_collection(GC, SPOOL, 9.0)
    EAL.save_asset(PROTO + "GC_Front_Spool", only_if_is_dirty=False)
    print("CREATED:", PROTO + "GC_Front_Spool")

assert SL.line_trace_single(UES.get_editor_world(), V(2800, 2805, -400), V(2800, 2805, -560), unreal.TraceTypeQuery.TRACE_TYPE_QUERY1, True, [], unreal.DrawDebugTrace.NONE, True), "the map has only just opened: run this again in a few seconds"
UNDO = unreal.ScopedEditorTransaction("Pound generator (not kept in the undo history)")
UNDO.__enter__()


def _undo_guard(_dt):
    UNDO.cancel()
    unreal.unregister_slate_post_tick_callback(_UNDO_HANDLE)


_UNDO_HANDLE = unreal.register_slate_post_tick_callback(_undo_guard)
gone = 0
for a in EAS.get_all_level_actors():
    if unreal.Name(ZONE_TAG) in a.tags:
        EAS.destroy_actor(a)
        gone += 1
print("DELETED: %d %s actor(s)" % (gone, ZONE_TAG))
MADE = []


def spawn(cls, x, y, z, yaw=0.0, label="", *tags):
    a = EAS.spawn_actor_from_class(cls, V(x, y, z), unreal.Rotator(roll=0.0, pitch=0.0, yaw=yaw))
    assert a, label
    a.set_actor_label("Front_" + label)
    a.set_folder_path(unreal.Name(FOLDER))
    a.set_editor_property("tags", [unreal.Name(t) for t in ("PoundGen", ZONE_TAG) + tags])
    MADE.append(a)
    return a


def mesh(label, m, x, y, z, scale=(1, 1, 1), yaw=0.0, pitch=0.0, roll=0.0, material=None, solid=False, seen=True):
    a = spawn(unreal.StaticMeshActor, x, y, z, 0.0, label)
    a.set_actor_rotation(unreal.Rotator(roll=roll, pitch=pitch, yaw=yaw), False)
    c = a.static_mesh_component
    c.set_static_mesh(m)
    if material:
        c.set_material(0, material)
    a.set_actor_scale3d(V(*scale))
    if solid:
        c.set_collision_response_to_channel(unreal.CollisionChannel.ECC_CAMERA, unreal.CollisionResponseType.ECR_IGNORE)
    else:
        c.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
    if not seen:
        c.set_visibility(False)
        c.set_cast_shadow(False)
    return a


def box(label, x0, x1, y0, y1, z0, z1, m=STL, solid=True, seen=True, claws=True):
    assert x1 > x0 and y1 > y0 and z1 > z0, label
    a = mesh(label, CUBE, (x0 + x1) / 2.0, (y0 + y1) / 2.0, (z0 + z1) / 2.0, [(b - c) / 100.0 for b, c in ((x1, x0), (y1, y0), (z1, z0))], material=m, solid=solid, seen=seen)
    if solid and not claws:                                   # the wall verbs look on Visibility: no hold here
        a.static_mesh_component.set_collision_response_to_channel(unreal.CollisionChannel.ECC_VISIBILITY, unreal.CollisionResponseType.ECR_IGNORE)
    return a


# ---------------------------------------------------------------- the plan's ground: every ground-floor room but the forecourt
PLAN = {}
exec(open(os.path.join(TOOLS, "facility_plan.py"), encoding="utf-8").read(), PLAN)
G = 225.0


def rects(names):
    return [unreal.Box(V(r[0] * G, r[1] * G, -100), V(r[2] * G, r[3] * G, 500)) for n in names for r in PLAN["ROOMS"][n]["rects"]]


ground = [n for n, r in PLAN["ROOMS"].items() if r["level"] == "G" and n != "Forecourt"]
# ---------------------------------------------------------------- the machine
FX, FY = 4500.0, 5601.0
WINGS = ("Cats", "Clinic", "Below", "Dogs", "Part")
SHUT = dict(zip(WINGS, (4162.5, 4387.5, 4612.5, 4837.5)))
f = spawn(FRONT_CLS, FX, FY, 0, 0, "Machine", "TheFront")
f.set_editor_property("bay", unreal.Name("TheFront"))
f.set_editor_property("grounds", rects(ground) + [unreal.Box(V(4040, 5600, -100), V(4960, 5725, 500))])      # and the strip before the safety fence
f.set_editor_property("part_rooms", rects(("MainHall", "FrontOffice", "StaffLobby", "Alley")))
f.set_editor_property("wing_materials", [PAINT[w] for w in WINGS])
f.set_editor_property("steel_material", PAINT["Slat"])
f.set_editor_property("back_material", PAINT["Back"])

# ---------------------------------------------------------------- beyond the shutters: a safety fence, to be seen; round it a wall and a lid, to be felt
for i, x in enumerate(SHUT.values()):
    mesh("Fence_%d" % i, kit("Fence_225"), x, 5712, 0)
for s, x in (("w", 4050), ("e", 4950)):
    mesh("Fence_" + s, kit("Fence_225"), x, 5680, 0, (0.30, 1, 1), yaw=90)
    box("Seal_" + s, x - 10, x + 10, 5645, 5722, 0, 420, solid=True, seen=False, claws=False)
box("Seal_s", 4040, 4960, 5702, 5722, 0, 420, solid=True, seen=False, claws=False)
box("Seal_top", 4040, 4960, 5645, 5722, 400, 420, solid=True, seen=False, claws=False)
for i, x in enumerate((4050, 4275, 4500, 4725, 4950)):
    box("Fence_foot_%d" % i, x - 14, x + 14, 5698, 5726, 0, 22, YEL, False)


# ---------------------------------------------------------------- signs
def sign(x, y, z, up, out, size):
    t = unreal.Transform()
    t.translation = V(x, y, z)
    t.rotation = ML.make_rot_from_yz(V(*up), V(*out)).quaternion()
    t.scale3d = V(size / 100.0, 1, 1)
    return t


FLOOR = (0, 0, 1)
N, S, E, W, UP = (0, -1, 0), (0, 1, 0), (1, 0, 0), (-1, 0, 0), (0, 0, 1)
signs = {w: [] for w in WINGS}
arrows = {w: [] for w in WINGS}


# ---------------------------------------------------------------- the two wings nobody works on yet: their arches out of the hall are barred
def barred(label, x, y, yaw, wing, wide=180.0):
    """a railing across an opening, two planks over it, and the wing's sign on both faces"""
    c, s = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
    mesh(label + "_rail", kit("Fence_225"), x, y, 0, (wide / 225.0, 1, 1.0), yaw=yaw)
    for k, p in enumerate((38.0, -38.0)):
        mesh("%s_plank_%d" % (label, k), CUBE, x - 5 * s, y + 5 * c, 118, (2.10, 0.05, 0.20), yaw=yaw, pitch=p, material=WARM) if wide > 150 else None
    b = mesh(label + "_block", CUBE, x, y, 196, (wide / 100.0, 0.2, 3.92), yaw=yaw, solid=True, seen=False)
    b.static_mesh_component.set_collision_response_to_channel(unreal.CollisionChannel.ECC_VISIBILITY, unreal.CollisionResponseType.ECR_IGNORE)
    out = (-s, c, 0)
    signs[wing].append(sign(x + 9 * out[0], y + 9 * out[1], 118, UP, out, 96))
    signs[wing].append(sign(x - 4 * out[0], y - 4 * out[1], 118, UP, (-out[0], -out[1], 0), 96))


barred("Clinic_arch", SHUT["Clinic"], 4275, 0, "Clinic")
barred("Dogs_arch", SHUT["Dogs"], 4275, 0, "Dogs")
barred("Dogs_door", 5625, 3262.5, 90, "Dogs", 134.0)                      # straight ahead of whoever leaves the corridor
# ---------------------------------------------------------------- the lines
TOP = 0.9


def drape(a, b):
    """down a stair from a to b (x, y), outwards: a point at every edge and foot of a step"""
    n = int(math.hypot(b[0] - a[0], b[1] - a[1]))
    d = ((b[0] - a[0]) / n, (b[1] - a[1]) / n)
    world, z, out = UES.get_editor_world(), a[2], []
    for k in range(n + 1):
        x, y = a[0] + d[0] * k, a[1] + d[1] * k
        hit = SL.line_trace_single(world, V(x, y, z + 60), V(x, y, z - 90), unreal.TraceTypeQuery.TRACE_TYPE_QUERY1, True, [], unreal.DrawDebugTrace.NONE, True)
        h = hit.to_tuple()[4].z if hit else None
        if h is None:
            continue
        if abs(h - z) > 2.0:
            out += [V(x + d[0] * 0.6, y + d[1] * 0.6, z + TOP), V(x + d[0] * 0.6, y + d[1] * 0.6, h + TOP)]
            z = h
    return out, z


P = lambda x, y, z=0.0: V(x, y, z + TOP)
LINES = {}
LINES["Cats"] = [P(SHUT["Cats"], 5596), P(SHUT["Cats"], 4192), P(3468, 4192), P(3468, 3278), P(562, 3278), P(562, 3160)]
LINES["Clinic"] = [P(SHUT["Clinic"], 5596), P(SHUT["Clinic"], 4290)]
LINES["Dogs"] = [P(SHUT["Dogs"], 5596), P(SHUT["Dogs"], 4290)]
d1, z1 = drape((2790, 3045, 0.0), (3270, 3045))
d2, z2 = drape((3270, 2805, z1), (2800, 2805))
print("stairs: %d + %d points, half landing %.1f, foot %.1f" % (len(d1), len(d2), z1, z2))
assert abs(z1 + 247) < 4 and abs(z2 + 494) < 4, (z1, z2)
LINES["Below"] = ([P(SHUT["Below"], 5596), P(SHUT["Below"], 4160), P(3500, 4160), P(3500, 3246), P(2790, 3246), P(2790, 3045)] + d1
                  + [P(3287, 3045, z1), P(3287, 2805, z1)] + d2 + [P(2790, 2805, z2), P(2790, 2137, z2), P(4837, 2137, z2), P(4837, 1660, z2)])
LINES["Part"] = [P(4560, 5530), P(4560, 5490), P(5512, 5490), P(5512, 4612), P(6500, 4612), P(6500, 4850), P(7520, 4850)]
B = -494.0
signs["Cats"] += [sign(562, 3262, 1.4, E, FLOOR, 100), sign(SHUT["Cats"], 4700, 1.4, S, FLOOR, 100)]
signs["Below"] += [sign(2790, 3165, 1.4, N, FLOOR, 90), sign(SHUT["Below"], 4700, 1.4, N, FLOOR, 100), sign(2790, 2330, B + 1.4, N, FLOOR, 90),
                   sign(4837, 2137, B + 1.4, N, FLOOR, 90), sign(4837, 1770, B + 1.4, N, FLOOR, 100)]
signs["Clinic"].append(sign(SHUT["Clinic"], 4700, 1.4, N, FLOOR, 100))
signs["Dogs"].append(sign(SHUT["Dogs"], 4700, 1.4, N, FLOOR, 100))
signs["Part"] += [sign(FX, FY - 31, 127, UP, N, 50), sign(5512, 4612, 1.4, E, FLOOR, 62), sign(6660, 4850, 1.4, E, FLOOR, 62), sign(7628, 4850, 150, UP, W, 90)]
for x in (900, 1500, 2100, 2550, 3150):                   # Cats: the way to the front
    arrows["Cats"].append(sign(x, 3278, 1.6, E, FLOOR, 46))
arrows["Cats"] += [sign(3468, y, 1.6, S, FLOOR, 46) for y in (3420, 3900)] + [sign(x, 4192, 1.6, E, FLOOR, 46) for x in (3600, 4040)]
arrows["Cats"].append(sign(SHUT["Cats"], 4400, 1.6, S, FLOOR, 46))
DASH = {"Cats": (200, 0, 16), "Clinic": (60, 40, 14), "Below": (120, 22, 14), "Dogs": (24, 24, 14), "Part": (30, 22, 9)}      # dash, space, width
for w in WINGS:
    a = spawn(LINE_CLS, LINES[w][0].x, LINES[w][0].y, LINES[w][0].z, 0, "Line_" + w)
    a.set_editor_property("wing", getattr(unreal.CatFrontWing, w.upper()))
    for k, v in (("dash", DASH[w][0]), ("space", DASH[w][1]), ("width", DASH[w][2]), ("paint", PAINT[w]), ("back_paint", PAINT["Back"]), ("points", LINES[w]),
                 ("signs", signs[w]), ("arrows", arrows[w])):
        a.set_editor_property(k, v)

# ---------------------------------------------------------------- the staff's tool cage in their lobby: open on top; the wire stops 38 cm above the floor
CX0, CX1, CY0, CY1, TALL, GAP = 7340.0, 7633.0, 4700.0, 5000.0, 225.0, 38.0
T = 20.0
box("Cage_front", CX0, CX0 + T, CY0, CY1, GAP, TALL, solid=True, seen=False)
box("Cage_north", CX0 + T, CX1, CY0, CY0 + T, 0, TALL, solid=True, seen=False)
box("Cage_south", CX0 + T, CX1, CY1 - T, CY1, 0, TALL, solid=True, seen=False)
for lab, r in (("f", (CX0, CX0 + T, CY0, CY1)), ("n", (CX0, CX1, CY0, CY0 + T)), ("s", (CX0, CX1, CY1 - T, CY1))):
    box("Cage_rim_" + lab, *r, TALL - 5, TALL + 0.5, YEL, False)
box("Cage_foot_f", CX0 + 6, CX0 + T - 6, CY0, CY1, GAP, GAP + 6, YEL, False)
for i in range(2):
    mesh("Cage_wire_f%d" % i, kit("Fence_225"), CX0 + T / 2, CY0 + 75 + 150 * i, GAP - 6, (0.667, 1, 0.62), yaw=90)
    for lab, y in (("n", CY0 + T / 2), ("s", CY1 - T / 2)):
        mesh("Cage_wire_%s%d" % (lab, i), kit("Fence_225"), CX0 + 74 + 147 * i, y, -6, (0.653, 1, 0.70))
for i, (x, y) in enumerate(((CX0, CY0), (CX0, CY1 - T), (CX1 - T, CY0), (CX1 - T, CY1 - T))):
    box("Cage_post_%d" % i, x, x + T, y, y + T, 0, TALL, CHAR, False)
box("Cage_step", 7450, 7570, 4596, 4696, 0, 112, STL)                      # a steel cupboard beside it: the way up
box("Cage_step_edge", 7449, 7571, 4595, 4600, 106, 112.6, YEL, False)
box("Cage_shelf", 7362, 7480, CY0 + T, CY0 + 88, 98, 110, STL)             # a shelf inside: the way back out
box("Cage_shelf_edge", 7362, 7480, CY0 + 84, CY0 + 89, 97, 110.6, YEL, False)
box("Cradle", 7518, 7562, 4824, 4876, 0, 14, DRK)
piece = spawn(PROP_CLS, 7540, 4850, 14 + 14.2, 90, "Piece", "TheFront", "FrontPart")
piece.get_editor_property("body").set_rest_collection(GC)
piece.get_editor_property("body").set_material(0, YEL)
piece.set_editor_property("weight", 0.1)


# ---------------------------------------------------------------- lamps, without shadows (shadowed ones are this building's known cost)
def lamp(label, x, y, z, cd, reach):
    c = spawn(unreal.PointLight, x, y, z, 0, label).get_component_by_class(unreal.PointLightComponent)
    c.set_mobility(unreal.ComponentMobility.MOVABLE)
    for k, v in (("intensity_units", unreal.LightUnits.CANDELAS), ("intensity", cd), ("attenuation_radius", reach),
                 ("light_color", unreal.Color(r=255, g=236, b=210, a=255)), ("cast_shadows", False)):
        c.set_editor_property(k, v)


for i, x in enumerate((4275.0, 4725.0)):
    lamp("Lamp_shutters_%d" % i, x, 5330, 330, 14.0, 700.0)
lamp("Lamp_cage", 7420, 4850, 340, 14.0, 650.0)

# ---------------------------------------------------------------- the test route's marks (cat.Front.Go); nothing in play uses them
for n, x, y, z, yaw in (("hall", 4162, 4180, 40, 90), ("cage", 6900, 4838, 40, 0), ("stairs", 2790, 3180, 40, -90), ("pump", 4837, 2080, B + 40, -90)):
    spawn(unreal.TargetPoint, x, y, z, yaw, "Go_" + n, "FrontGo_" + n)

UNDO.cancel()
print("BUILT %s: %d actors | saved %s" % (ZONE_TAG, len(MADE), LES.save_current_level()))
