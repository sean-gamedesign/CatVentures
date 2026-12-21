# Pound kit -> Unreal: materials, FBX import, checks.  (2026-12-15)
#
# The Blender side (Tools/Pound/build_kennel.py / build_arch.py, with --export) writes one FBX per asset
# into Saved/BlenderExchange/Pound/fbx (git-ignored, rebuilt by one command) and a TRACKED manifest into
# Tools/Pound/manifest (kit_manifest.json = the kennel kit, arch_manifest.json = the architecture).
# This script brings them into /Game/Pound:
#
#   /Game/Pound/Materials   M_Pound_Master + one instance per palette entry (names = the FBX slot names)
#   /Game/Pound/Meshes      SM_Pound_*
#
# Run from the editor's Python (VibeUE execute_python_code), in three steps - each its own call:
#
#   import unreal; exec(open(r"C:\Projects\CatVentures\Tools\Pound\unreal\pound_import.py").read())
#   materials()                      # idempotent: creates what is missing, re-applies every value
#   start_import()                   # or start_import(["SM_Pound_Kennel_Shell"]) for one mesh
#   ...wait a moment...
#   finish_import()                  # assigns materials by slot name, checks every mesh, saves
#
# Why the import is split: an FBX import started from inside the MCP call pumps the game thread's
# task queue recursively and has crashed the editor (2026-07). start_import() only schedules the work
# on the next editor tick and uses Interchange's asynchronous entry point; finish_import() reads the result.
#
# Import settings that matter for the look (kit standard - do not change them per mesh):
#   * normals are IMPORTED, never recomputed: the bevel + weighted-normal shading made in Blender is the look;
#   * Blender's own triangulation is in the file (exporter option), so Unreal shades the same triangles;
#   * 16-bit tangent basis, so soft bevel gradients do not band;
#   * Nanite ON for opaque meshes since 2026-12-20 (see NANITE below): every triangle kept, a full-detail fallback,
#     one position step for the whole kit; OFF for glass and for the loose props' source meshes;
#   * collision comes from the UBX_ boxes in the file; a mesh with none gets none (no automatic hull);
#   * materials are not imported - the slots are matched by name to the instances made here.

import json
import os

import __main__
import unreal

EAL = unreal.EditorAssetLibrary
MEL = unreal.MaterialEditingLibrary
AT = unreal.AssetToolsHelpers.get_asset_tools()
SMES = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem)

PROJECT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())
EXCHANGE = os.path.join(PROJECT, "Saved", "BlenderExchange", "Pound")
MANIFEST_DIR = os.path.join(PROJECT, "Tools", "Pound", "manifest")
MAT_DIR = "/Game/Pound/Materials"
MESH_DIR = "/Game/Pound/Meshes"
LOOSE_DIR = "/Game/Pound/Loose"

# NANITE - the kit standard since 2026-12-20 (Sean's approval after the Pound_Facility performance investigation,
# Docs/pound-environment.md section 12). An opaque kit mesh is Nanite, so its shadow in each lamp's virtual shadow map
# is drawn on the GPU instead of costing one CPU draw per mesh per lamp face. Not Nanite:
#   * a mesh with a glass slot, or any slot whose material is not opaque or masked (Nanite cannot draw translucency);
#   * a loose prop's source mesh (a GC_Pound_* exists for it): the loose props are Geometry Collections, decided apart.
# The settings are there to keep the look exactly:
#   * every triangle is kept (no trimming, keep 100 %);
#   * a fallback mesh with 100 % of the triangles is generated on every platform - it is what ray tracing, complex
#     collision, DX11 and other non-Nanite hardware use, so thin bars survive there too;
#   * one fixed position step for every piece (2^-8 cm = 0.04 mm), so the shared edges of neighbouring modules
#     quantize to the same place and no seam opens;
#   * the most normal bits (15), so the bevel and weighted-normal shading made in Blender does not band.
NANITE_NO_SLOTS = ("MI_Pound_Glass", "MI_Pound_GlassClear")
# Meshes kept out of Nanite by measurement, with the reason. Checked in the packaged build against the non-Nanite one:
NANITE_EXCLUDE = {
    # Nanite drew its sun shadow wrongly - a jagged dark streak down the trunk and the canopy's shadow outline on the
    # colonnade lost its scallops - at every Nanite detail level tried; the same build with r.Nanite 0 (the 100 %
    # fallback) matches the old look. One instance in the facility, so no frame-rate cost. (2026-12-20)
    "SM_Pound_Tree_A": "sun-shadow artefact under Nanite",
}
NANITE_POSITION_PRECISION = 8
NANITE_NORMAL_PRECISION = 15
NANITE_MATERIALS = ("M_Pound_Master", "M_Pound_Lens", "MI_Pound_Lamp")   # the base materials of the opaque slots

# name: (base colour - linear, the same numbers as pound_kit/studio.py, roughness, metallic)
PALETTE = {
    "MI_Pound_WarmWhite": ((0.78, 0.75, 0.70), 0.72, 0.0),
    "MI_Pound_LightGrey": ((0.50, 0.50, 0.51), 0.80, 0.0),
    "MI_Pound_Charcoal": ((0.115, 0.12, 0.13), 0.55, 0.0),
    "MI_Pound_Steel": ((0.36, 0.37, 0.39), 0.45, 0.35),
    "MI_Pound_DarkGrey": ((0.17, 0.175, 0.185), 0.80, 0.0),
    "MI_Pound_Fabric": ((0.44, 0.44, 0.45), 0.95, 0.0),
    "MI_Pound_BowlSteel": ((0.60, 0.61, 0.63), 0.42, 0.35),
    # batch 1, architecture (2026-12-15) - the same numbers as pound_kit/studio.py
    "MI_Pound_Plaster": ((0.66, 0.645, 0.62), 0.88, 0.0),
    "MI_Pound_Dado": ((0.36, 0.365, 0.38), 0.72, 0.0),
    "MI_Pound_Trim": ((0.27, 0.275, 0.29), 0.60, 0.0),
    "MI_Pound_Concrete": ((0.46, 0.46, 0.47), 0.85, 0.0),
    "MI_Pound_FloorTile": ((0.50, 0.49, 0.48), 0.55, 0.0),
    "MI_Pound_Grout": ((0.24, 0.24, 0.25), 0.90, 0.0),
    "MI_Pound_Ceiling": ((0.76, 0.755, 0.74), 0.90, 0.0),
    "MI_Pound_SafetyYellow": ((0.78, 0.53, 0.08), 0.62, 0.0),      # batch 2: the hatch frame
    "MI_Pound_Cardboard": ((0.47, 0.37, 0.26), 0.92, 0.0),         # batch 3: the boxes
    # the facility shell (2026-12-16): outdoor ground, roofs, the Garden - the same numbers as pound_kit/studio.py
    "MI_Pound_Paving": ((0.52, 0.50, 0.47), 0.85, 0.0),
    "MI_Pound_Lawn": ((0.29, 0.37, 0.25), 0.95, 0.0),
    "MI_Pound_Roof": ((0.26, 0.26, 0.27), 0.90, 0.0),
    "MI_Pound_Water": ((0.20, 0.30, 0.34), 0.12, 0.0),
    "MI_Pound_Bark": ((0.27, 0.23, 0.19), 0.92, 0.0),
    "MI_Pound_Leaf": ((0.24, 0.35, 0.21), 0.90, 0.0),
    "MI_Pound_Soil": ((0.16, 0.13, 0.11), 0.95, 0.0),
    # a wing's own dado: not a mesh slot - pound_facility.py puts it on the dado slot of that wing's walls
    "MI_Pound_Dado_Clinic": ((0.30, 0.37, 0.34), 0.72, 0.0),
    "MI_Pound_Dado_Dog": ((0.29, 0.34, 0.42), 0.72, 0.0),
    "MI_Pound_Dado_Public": ((0.42, 0.34, 0.30), 0.72, 0.0),
    # the basement (2026-12-16, step 2): raw walls with a dark painted band; the Old Kennels' aged limewash and oxblood band.
    # Not mesh slots either: pound_facility.py puts them on the plaster and dado slots below ground.
    "MI_Pound_Cellar": ((0.40, 0.40, 0.39), 0.92, 0.0),
    "MI_Pound_Dado_Cellar": ((0.25, 0.26, 0.27), 0.80, 0.0),
    "MI_Pound_OldPlaster": ((0.55, 0.51, 0.44), 0.93, 0.0),
    "MI_Pound_Dado_Old": ((0.30, 0.21, 0.18), 0.80, 0.0),
    # the Lockdown, milestone 2 (2026-12-17). Floor paint: bay marks and pictograms, kept low in contrast against the tile.
    "MI_Pound_FloorPaint": ((0.66, 0.65, 0.62), 0.60, 0.0),
    # A conduit that joins two interactive mechanisms. EXPLORATORY: two candidates for Sean to compare with the neutral
    # pipe (teal = his reference #398C89, blue = #5C7C9C). Not mesh slots: pound_lockdown.py puts one on the conduit's
    # pipes and elbows when asked. Ordinary plumbing stays MI_Pound_WarmWhite.
    "MI_Pound_ConduitTeal": ((0.041, 0.262, 0.25), 0.60, 0.0),
    "MI_Pound_ConduitBlue": ((0.107, 0.202, 0.332), 0.60, 0.0),
}
SPECIAL = ("MI_Pound_Glass", "MI_Pound_Lamp")     # slots that are not the flat master: see _specials()
GLASS_GLOW, GLASS_OPACITY = (1.1, 1.3, 1.5), 0.32  # window glass: emissive colour (linear) and opacity
# review-map surfaces (not kit slots): name: (colour, roughness, metallic, grout strength, tile size)
REVIEW = {
    "MI_Pound_ReviewFloor": ((0.42, 0.42, 0.43), 0.62, 0.0, 1.0, 90.0),
    "MI_Pound_ReviewWall": ((0.70, 0.69, 0.67), 0.85, 0.0, 0.0, 90.0),
    "MI_Pound_ReviewCeiling": ((0.80, 0.80, 0.79), 0.90, 0.0, 0.0, 90.0),
    "MI_Pound_ReviewTrim": ((0.30, 0.31, 0.33), 0.70, 0.0, 0.0, 90.0),
    "MI_Pound_ReviewRig": ((0.33, 0.42, 0.50), 0.75, 0.0, 0.0, 90.0),      # test apparatus: reads apart from the kit
}

GROUT_CODE = """float2 q = WP.xy / max(Tile, 1.0);
float2 d = abs(frac(q) - 0.5);
float2 dist = (0.5 - d) * Tile;
float2 aa = max(fwidth(WP.xy), 0.02);
float2 m = saturate((HalfWidth + aa - dist) / (2.0 * aa));
return max(m.x, m.y);"""


def _load(path):
    return unreal.load_object(None, "%s.%s" % (path, path.rsplit("/", 1)[1])) if EAL.does_asset_exist(path) else None


def _master():
    """Flat PBR surface with an optional world-aligned tile grout (floors only; strength 0 everywhere else)."""
    path = MAT_DIR + "/M_Pound_Master"
    m = _load(path)
    if m:
        return m
    m = AT.create_asset("M_Pound_Master", MAT_DIR, unreal.Material, unreal.MaterialFactoryNew())
    assert m, "could not create " + path
    # The loose props (Tools/Pound/loose_props.py) are Geometry Collections wearing these instances. Without this
    # usage flag saved on the master, a COOKED build draws them in the default grey (the editor sets it on the fly
    # and hides the problem). Set on the existing asset on 2026-12-17; here so a rebuilt master has it too.
    m.set_editor_property("used_with_geometry_collections", True)
    m.set_editor_property("used_with_nanite", True)          # the same trap for the Nanite kit meshes (2026-12-20)

    def scalar(name, value, x, y):
        e = MEL.create_material_expression(m, unreal.MaterialExpressionScalarParameter, x, y)
        e.set_editor_property("parameter_name", name)
        e.set_editor_property("default_value", value)
        return e

    col = MEL.create_material_expression(m, unreal.MaterialExpressionVectorParameter, -1100, -260)
    col.set_editor_property("parameter_name", "BaseColor")
    col.set_editor_property("default_value", unreal.LinearColor(0.5, 0.5, 0.5, 1.0))
    rough = scalar("Roughness", 0.8, -400, 160)
    metal = scalar("Metallic", 0.0, -400, 60)
    tile = scalar("TileSize", 90.0, -1500, 80)
    half = scalar("GroutHalfWidth", 0.7, -1500, 170)
    strength = scalar("GroutStrength", 0.0, -1100, 260)
    tint = scalar("GroutTint", 0.62, -1100, -60)

    wp = MEL.create_material_expression(m, unreal.MaterialExpressionWorldPosition, -1500, -20)
    grout = MEL.create_material_expression(m, unreal.MaterialExpressionCustom, -1200, 60)
    grout.set_editor_property("code", GROUT_CODE)
    grout.set_editor_property("output_type", unreal.CustomMaterialOutputType.CMOT_FLOAT1)
    grout.set_editor_property("description", "TileGrout")
    ins = []
    for n in ("WP", "Tile", "HalfWidth"):
        ci = unreal.CustomInput()
        ci.set_editor_property("input_name", n)
        ins.append(ci)
    grout.set_editor_property("inputs", ins)
    assert MEL.connect_material_expressions(wp, "", grout, "WP")
    assert MEL.connect_material_expressions(tile, "", grout, "Tile")
    assert MEL.connect_material_expressions(half, "", grout, "HalfWidth")

    dark = MEL.create_material_expression(m, unreal.MaterialExpressionMultiply, -800, -120)
    assert MEL.connect_material_expressions(col, "", dark, "A")
    assert MEL.connect_material_expressions(tint, "", dark, "B")
    alpha = MEL.create_material_expression(m, unreal.MaterialExpressionMultiply, -800, 120)
    assert MEL.connect_material_expressions(grout, "", alpha, "A")
    assert MEL.connect_material_expressions(strength, "", alpha, "B")
    mix = MEL.create_material_expression(m, unreal.MaterialExpressionLinearInterpolate, -500, -200)
    assert MEL.connect_material_expressions(col, "", mix, "A")
    assert MEL.connect_material_expressions(dark, "", mix, "B")
    assert MEL.connect_material_expressions(alpha, "", mix, "Alpha")

    assert MEL.connect_material_property(mix, "", unreal.MaterialProperty.MP_BASE_COLOR)
    assert MEL.connect_material_property(rough, "", unreal.MaterialProperty.MP_ROUGHNESS)
    assert MEL.connect_material_property(metal, "", unreal.MaterialProperty.MP_METALLIC)
    MEL.recompile_material(m)
    EAL.save_loaded_asset(m, False)
    print("CREATED: %s" % path)
    return m


def _specials():
    """The two kit slots the flat master cannot do: window glass (translucent, so the sun passes and no
    shadow is cast) and the lamp diffuser (unlit, glowing). Each is a small material of its own, named
    like an instance so the slot-name mapping stays one rule."""
    out = {}
    path = MAT_DIR + "/MI_Pound_Glass"
    m = _load(path)
    if not m:
        m = AT.create_asset("MI_Pound_Glass", MAT_DIR, unreal.Material, unreal.MaterialFactoryNew())
        print("CREATED: %s" % path)
    # Obscured daylight glazing: lets the sun through (translucent casts no shadow), hides the fact that
    # nothing is built outside, and glows a little so a window reads as bright sky at the room's exposure.
    MEL.delete_all_material_expressions(m)
    m.set_editor_property("blend_mode", unreal.BlendMode.BLEND_TRANSLUCENT)
    m.set_editor_property("two_sided", True)
    m.set_editor_property("translucency_lighting_mode", unreal.TranslucencyLightingMode.TLM_SURFACE)
    col = MEL.create_material_expression(m, unreal.MaterialExpressionConstant3Vector, -500, -100)
    col.set_editor_property("constant", unreal.LinearColor(0.60, 0.70, 0.76, 1.0))
    glow = MEL.create_material_expression(m, unreal.MaterialExpressionConstant3Vector, -500, -260)
    glow.set_editor_property("constant", unreal.LinearColor(GLASS_GLOW[0], GLASS_GLOW[1], GLASS_GLOW[2], 1.0))
    op = MEL.create_material_expression(m, unreal.MaterialExpressionConstant, -500, 100)
    op.set_editor_property("r", GLASS_OPACITY)
    ro = MEL.create_material_expression(m, unreal.MaterialExpressionConstant, -500, 200)
    ro.set_editor_property("r", 0.08)
    assert MEL.connect_material_property(col, "", unreal.MaterialProperty.MP_BASE_COLOR)
    assert MEL.connect_material_property(glow, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    assert MEL.connect_material_property(op, "", unreal.MaterialProperty.MP_OPACITY)
    assert MEL.connect_material_property(ro, "", unreal.MaterialProperty.MP_ROUGHNESS)
    MEL.recompile_material(m)
    EAL.save_loaded_asset(m, False)
    out["MI_Pound_Glass"] = m
    path = MAT_DIR + "/MI_Pound_Lamp"
    m = _load(path)
    if not m:
        m = AT.create_asset("MI_Pound_Lamp", MAT_DIR, unreal.Material, unreal.MaterialFactoryNew())
        m.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT)
        m.set_editor_property("used_with_nanite", True)      # the ceiling light is a Nanite kit mesh
        e = MEL.create_material_expression(m, unreal.MaterialExpressionConstant3Vector, -400, 0)
        e.set_editor_property("constant", unreal.LinearColor(4.0, 3.6, 3.0, 1.0))
        assert MEL.connect_material_property(e, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
        MEL.recompile_material(m)
        EAL.save_loaded_asset(m, False)
        print("CREATED: %s" % path)
    out["MI_Pound_Lamp"] = m
    return out


def _glass_clear():
    """Clear glazing for a window that looks onto something built (pound_facility.py swaps it onto the glass slot):
    nearly see-through, a faint tint and a sheen, no glow. Made once; never re-saved."""
    path = MAT_DIR + "/MI_Pound_GlassClear"
    m = _load(path)
    if m:
        return m
    m = AT.create_asset("MI_Pound_GlassClear", MAT_DIR, unreal.Material, unreal.MaterialFactoryNew())
    m.set_editor_property("blend_mode", unreal.BlendMode.BLEND_TRANSLUCENT)
    m.set_editor_property("two_sided", True)
    m.set_editor_property("translucency_lighting_mode", unreal.TranslucencyLightingMode.TLM_SURFACE)
    col = MEL.create_material_expression(m, unreal.MaterialExpressionConstant3Vector, -500, -100)
    col.set_editor_property("constant", unreal.LinearColor(0.42, 0.50, 0.54, 1.0))
    op = MEL.create_material_expression(m, unreal.MaterialExpressionConstant, -500, 100)
    op.set_editor_property("r", 0.10)
    ro = MEL.create_material_expression(m, unreal.MaterialExpressionConstant, -500, 200)
    ro.set_editor_property("r", 0.06)
    assert MEL.connect_material_property(col, "", unreal.MaterialProperty.MP_BASE_COLOR)
    assert MEL.connect_material_property(op, "", unreal.MaterialProperty.MP_OPACITY)
    assert MEL.connect_material_property(ro, "", unreal.MaterialProperty.MP_ROUGHNESS)
    MEL.recompile_material(m)
    EAL.save_loaded_asset(m, False)
    print("CREATED: %s" % path)
    return m


def materials(only=None):
    """Master + instances. Safe to re-run: existing assets are kept and their values re-applied.
    only = a list of instance names: make or refresh just those (the others are not touched, so not re-saved)."""
    parent = _master()
    if only is None:
        _specials()
    _glass_clear()
    out = {}
    entries = {k: v + (0.0, 90.0) for k, v in PALETTE.items()}
    entries.update(REVIEW)
    for name, (rgb, rough, metal, grout, tile) in entries.items():
        if only is not None and name not in only:
            continue
        path = "%s/%s" % (MAT_DIR, name)
        mi = _load(path)
        if not mi:
            mi = AT.create_asset(name, MAT_DIR, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
            assert mi, "could not create " + path
            print("CREATED: %s" % path)
        if mi.get_editor_property("parent") != parent:
            MEL.set_material_instance_parent(mi, parent)
        MEL.set_material_instance_vector_parameter_value(mi, "BaseColor", unreal.LinearColor(rgb[0], rgb[1], rgb[2], 1.0))
        MEL.set_material_instance_scalar_parameter_value(mi, "Roughness", rough)
        MEL.set_material_instance_scalar_parameter_value(mi, "Metallic", metal)
        MEL.set_material_instance_scalar_parameter_value(mi, "GroutStrength", grout)
        MEL.set_material_instance_scalar_parameter_value(mi, "TileSize", tile)
        MEL.update_material_instance(mi)
        EAL.save_loaded_asset(mi, False)
        out[name] = mi
    print("MATERIALS: %d instance(s) under %s" % (len(out), MAT_DIR))
    return out


# The gate indicator's three lenses (the Lockdown, milestone 2): name: the lens's tint (linear)
LENS = {
    "MI_Pound_Lens_Red": (1.0, 0.055, 0.035),
    "MI_Pound_Lens_Amber": (1.0, 0.40, 0.025),
    "MI_Pound_Lens_Green": (0.07, 1.0, 0.18),
}


def lens_materials():
    """One small master, M_Pound_Lens - a dark glassy tint that glows by its "Glow" parameter, which ACatGateIndicator
    drives at run time - and an instance for each colour, named like the mesh slots. A lens at rest (Glow 0.3) is dark
    but still tells you its colour. Made once; safe to re-run."""
    path = MAT_DIR + "/M_Pound_Lens"
    m = _load(path)
    if not m:
        m = AT.create_asset("M_Pound_Lens", MAT_DIR, unreal.Material, unreal.MaterialFactoryNew())
        assert m, "could not create " + path
        m.set_editor_property("used_with_nanite", True)      # the indicator stack is a Nanite kit mesh
        tint = MEL.create_material_expression(m, unreal.MaterialExpressionVectorParameter, -800, -100)
        tint.set_editor_property("parameter_name", "Tint")
        tint.set_editor_property("default_value", unreal.LinearColor(1.0, 1.0, 1.0, 1.0))
        glow = MEL.create_material_expression(m, unreal.MaterialExpressionScalarParameter, -800, 140)
        glow.set_editor_property("parameter_name", "Glow")
        glow.set_editor_property("default_value", 0.3)
        body = MEL.create_material_expression(m, unreal.MaterialExpressionConstant, -800, -260)
        body.set_editor_property("r", 0.14)
        rough = MEL.create_material_expression(m, unreal.MaterialExpressionConstant, -400, 260)
        rough.set_editor_property("r", 0.22)
        base = MEL.create_material_expression(m, unreal.MaterialExpressionMultiply, -500, -200)
        assert MEL.connect_material_expressions(tint, "", base, "A")
        assert MEL.connect_material_expressions(body, "", base, "B")
        lit = MEL.create_material_expression(m, unreal.MaterialExpressionMultiply, -500, 40)
        assert MEL.connect_material_expressions(tint, "", lit, "A")
        assert MEL.connect_material_expressions(glow, "", lit, "B")
        assert MEL.connect_material_property(base, "", unreal.MaterialProperty.MP_BASE_COLOR)
        assert MEL.connect_material_property(lit, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
        assert MEL.connect_material_property(rough, "", unreal.MaterialProperty.MP_ROUGHNESS)
        MEL.recompile_material(m)
        EAL.save_loaded_asset(m, False)
        print("CREATED: %s" % path)
    out = {}
    for name, rgb in LENS.items():
        p = "%s/%s" % (MAT_DIR, name)
        mi = _load(p)
        if not mi:
            mi = AT.create_asset(name, MAT_DIR, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
            assert mi, "could not create " + p
            print("CREATED: %s" % p)
        if mi.get_editor_property("parent") != m:
            MEL.set_material_instance_parent(mi, m)
        MEL.set_material_instance_vector_parameter_value(mi, "Tint", unreal.LinearColor(rgb[0], rgb[1], rgb[2], 1.0))
        MEL.update_material_instance(mi)
        EAL.save_loaded_asset(mi, False)
        out[name] = mi
    print("LENSES: %d instance(s) of M_Pound_Lens" % len(out))
    return out


def manifest(name="kit_manifest.json"):
    """kit_manifest.json = the kennel kit; arch_manifest.json = the architecture (batch 1)."""
    with open(os.path.join(MANIFEST_DIR, name), "r", encoding="utf-8") as fh:
        return json.load(fh)


def _pipeline():
    p = unreal.new_object(unreal.InterchangeGenericAssetsPipeline)
    p.set_editor_property("use_source_name_for_asset", True)
    p.set_editor_property("asset_type_sub_folders", False)
    p.set_editor_property("scene_name_sub_folder", False)
    cm = p.get_editor_property("common_meshes_properties")
    cm.set_editor_property("force_all_mesh_as_type", unreal.InterchangeForceMeshType.IFMT_STATIC_MESH)
    cm.set_editor_property("recompute_normals", False)
    cm.set_editor_property("recompute_tangents", True)
    cm.set_editor_property("use_mikk_t_space", True)
    cm.set_editor_property("compute_weighted_normals", False)
    cm.set_editor_property("use_high_precision_tangent_basis", True)
    cm.set_editor_property("import_lods", False)
    cm.set_editor_property("bake_meshes", True)
    mp = p.get_editor_property("mesh_pipeline")
    mp.set_editor_property("import_static_meshes", True)
    mp.set_editor_property("import_skeletal_meshes", False)
    mp.set_editor_property("combine_static_meshes_behavior", unreal.InterchangeCombineStaticMeshesBehavior.ALL)
    mp.set_editor_property("collision", True)
    mp.set_editor_property("import_collision_according_to_mesh_name", True)
    mp.set_editor_property("fallback_collision_type", unreal.InterchangeMeshCollision.NONE)
    mp.set_editor_property("build_nanite", False)   # finish_import applies the kit's own Nanite settings (NANITE)
    mp.set_editor_property("generate_lightmap_u_vs", False)
    p.get_editor_property("material_pipeline").set_editor_property("import_materials", False)
    p.get_editor_property("animation_pipeline").set_editor_property("import_animations", False)
    return p


def start_import(names=None, man="kit_manifest.json"):
    """Schedule the import for the next editor tick. names = asset names; None = everything in the manifest."""
    names = list(names or manifest(man)["assets"].keys())
    for n in names:
        assert os.path.exists(os.path.join(EXCHANGE, "fbx", n + ".fbx")), "missing FBX for " + n
    state = {"names": names, "started": [], "error": None, "pipelines": []}
    __main__._pound_import = state

    def _run(_dt):
        unreal.unregister_slate_post_tick_callback(state["handle"])
        try:
            mgr = unreal.InterchangeManager.get_interchange_manager_scripted()
            for n in names:
                pipe = _pipeline()
                state["pipelines"].append(pipe)                     # keep it alive until the import has read it
                params = unreal.ImportAssetParameters()
                params.set_editor_property("is_automated", True)
                params.set_editor_property("replace_existing", True)
                params.set_editor_property("override_pipelines", [unreal.SoftObjectPath(pipe.get_path_name())])
                src = unreal.InterchangeManager.create_source_data(os.path.join(EXCHANGE, "fbx", n + ".fbx"))
                ok = mgr.scripted_import_asset_async(MESH_DIR, src, params)
                state["started"].append((n, bool(ok)))
        except Exception as ex:                                    # noqa: BLE001 - reported by finish_import
            state["error"] = repr(ex)

    state["handle"] = unreal.register_slate_post_tick_callback(_run)
    print("SCHEDULED: %d mesh(es): %s" % (len(names), ", ".join(names)))


def import_status():
    st = getattr(__main__, "_pound_import", None)
    if not st:
        return "nothing scheduled"
    done = [n for n in st["names"] if EAL.does_asset_exist("%s/%s" % (MESH_DIR, n))]
    return "started %s | error %s | present %d/%d" % (st["started"], st["error"], len(done), len(st["names"]))


def finish_import(names=None, man="kit_manifest.json"):
    """Assign the kit materials by slot name, check every mesh against the manifest, save."""
    man = manifest(man)
    names = list(names or man["assets"].keys())
    mats = {n: _load("%s/%s" % (MAT_DIR, n)) for n in tuple(PALETTE) + SPECIAL + tuple(LENS)}
    assert all(mats.values()), "run materials() first (and lens_materials() for the indicator's lenses): missing %s" % [n for n, m in mats.items() if not m]
    report, problems = [], []
    for n in names:
        path = "%s/%s" % (MESH_DIR, n)
        sm = _load(path)
        if not sm:
            problems.append("%s: not imported" % n)
            continue
        want = man["assets"][n]
        slots = sm.get_editor_property("static_materials")
        slot_names = [str(s.get_editor_property("imported_material_slot_name")) for s in slots]
        for i, sn in enumerate(slot_names):
            if sn in mats:
                sm.set_material(i, mats[sn])
            else:
                problems.append("%s: slot %d '%s' has no kit material" % (n, i, sn))
        if sorted(slot_names) != sorted(want["materials"]):
            problems.append("%s: slots %s, Blender had %s" % (n, slot_names, want["materials"]))
        tris = sm.get_num_triangles(0)
        if tris != want["tris"]:
            problems.append("%s: %d triangles, Blender had %d" % (n, tris, want["tris"]))
        if wants_nanite(sm):                                                             # the kit standard (NANITE)
            SMES.set_nanite_settings(sm, kit_nanite_settings(sm), True)
        coll = SMES.get_simple_collision_count(sm) + SMES.get_convex_collision_count(sm)      # boxes + convex hulls
        shapes = len(want["collision_boxes"]) + len(want.get("collision_hulls", []))     # boxes, and the ramps' convex hulls
        if coll != shapes:
            problems.append("%s: %d collision shape(s), the file had %d" % (n, coll, shapes))
        b = sm.get_bounding_box()
        nan = SMES.get_nanite_settings(sm).get_editor_property("enabled")
        bs = SMES.get_lod_build_settings(sm, 0)
        report.append("%-30s tris %5d  verts %5d  slots %-58s coll %d  nanite %s  recompNormals %s  bounds X %.1f..%.1f Y %.1f..%.1f Z %.1f..%.1f"
                      % (n, tris, SMES.get_number_verts(sm, 0), slot_names, coll, nan,
                         bs.get_editor_property("recompute_normals"),
                         b.min.x, b.max.x, b.min.y, b.max.y, b.min.z, b.max.z))
        EAL.save_loaded_asset(sm, False)
    for r in report:
        print(r)
    print("PROBLEMS: %s" % (problems if problems else "none"))
    return problems


# --- Nanite (the kit standard since 2026-12-20; see NANITE at the top) -------------------------------------------

def wants_nanite(sm):
    """True for an opaque kit mesh that is not a loose prop's source mesh and not in NANITE_EXCLUDE."""
    if sm.get_name() in NANITE_EXCLUDE:
        return False
    for s in sm.get_editor_property("static_materials"):
        if str(s.get_editor_property("imported_material_slot_name")) in NANITE_NO_SLOTS:
            return False
        mi = s.get_editor_property("material_interface")
        if mi and mi.get_base_material().get_editor_property("blend_mode") not in (unreal.BlendMode.BLEND_OPAQUE, unreal.BlendMode.BLEND_MASKED):
            return False
    return not EAL.does_asset_exist("%s/GC_Pound_%s" % (LOOSE_DIR, sm.get_name()[len("SM_Pound_"):]))


def kit_nanite_settings(sm):
    """The mesh's Nanite settings with the kit standard applied (every other field left as it is)."""
    ns = SMES.get_nanite_settings(sm)
    ns.enabled = True
    ns.keep_percent_triangles = 1.0
    ns.trim_relative_error = 0.0
    ns.generate_fallback = unreal.NaniteGenerateFallback.ENABLED
    ns.fallback_target = unreal.NaniteFallbackTarget.PERCENT_TRIANGLES
    ns.fallback_percent_triangles = 1.0
    ns.position_precision = NANITE_POSITION_PRECISION
    ns.normal_precision = NANITE_NORMAL_PRECISION
    return ns


def nanite_usage():
    """Save the Nanite usage flag on the kit's opaque base materials. The editor sets it on the fly when it draws a
    Nanite mesh and so hides the problem; a COOKED build draws a Nanite mesh whose material lacks it in the default
    material (the same trap as used_with_geometry_collections, 2026-12-17)."""
    done = []
    for n in NANITE_MATERIALS:
        m = _load("%s/%s" % (MAT_DIR, n))
        assert m, "missing " + n
        if not m.get_editor_property("used_with_nanite"):
            m.set_editor_property("used_with_nanite", True)
            EAL.save_loaded_asset(m, False)
            done.append(n)
    print("NANITE USAGE: set and saved on %s" % (done or "nothing - already set"))
    return done


def _mesh_facts(sm):
    b = sm.get_bounding_box()
    bs = sm.get_editor_property("body_setup")
    return {"tris": sm.get_num_triangles(0), "verts": SMES.get_number_verts(sm, 0), "lods": SMES.get_lod_count(sm),
            "slots": [str(s.get_editor_property("imported_material_slot_name")) for s in sm.get_editor_property("static_materials")],
            "mats": [s.get_editor_property("material_interface").get_path_name() if s.get_editor_property("material_interface") else None
                     for s in sm.get_editor_property("static_materials")],
            "boxes": SMES.get_simple_collision_count(sm), "hulls": SMES.get_convex_collision_count(sm),
            "trace": str(bs.get_editor_property("collision_trace_flag")) if bs else None,
            "bounds": [round(v, 3) for v in (b.min.x, b.min.y, b.min.z, b.max.x, b.max.y, b.max.z)],
            "nanite": SMES.get_nanite_settings(sm).enabled, "nanite_tris": sm.get_num_nanite_triangles()}


def nanite(names, report=None):
    """Apply the kit's Nanite standard to EXISTING meshes in place (no re-import, so geometry, normals, slots and
    collision come from the asset as it is), save each, and check it: same triangles in the fallback (= the render
    LOD 0) as before, same slots and materials, same collision shapes and trace flag, same bounds, Nanite data built.
    report = a JSON path for the before/after facts."""
    out, problems = {}, []
    for n in names:
        sm = _load("%s/%s" % (MESH_DIR, n))
        if not sm:
            problems.append("%s: missing" % n)
            continue
        if not wants_nanite(sm):
            problems.append("%s: glass, translucent or a loose-prop source - left alone" % n)
            continue
        before = _mesh_facts(sm)
        SMES.set_nanite_settings(sm, kit_nanite_settings(sm), True)
        EAL.save_loaded_asset(sm, False)                 # the save waits for the mesh build to finish
        after = _mesh_facts(sm)
        for k in ("tris", "verts", "lods", "slots", "mats", "boxes", "hulls", "trace", "bounds"):
            if before[k] != after[k]:
                problems.append("%s: %s changed %s -> %s" % (n, k, before[k], after[k]))
        if not after["nanite"] or after["nanite_tris"] <= 0:
            problems.append("%s: no Nanite data (enabled %s, %d Nanite triangles)" % (n, after["nanite"], after["nanite_tris"]))
        elif after["nanite_tris"] != before["tris"]:
            problems.append("%s: %d Nanite triangles for %d source triangles" % (n, after["nanite_tris"], before["tris"]))
        out[n] = {"before": before, "after": after}
    if report:
        with open(report, "w", encoding="utf-8") as fh:
            json.dump({"meshes": out, "problems": problems}, fh, indent=1)
    print("NANITE: %d mesh(es) done | PROBLEMS: %s" % (len(out), problems if problems else "none"))
    return problems
