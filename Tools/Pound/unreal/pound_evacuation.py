# pound_evacuation.py: the materials of kit batch 8 (the evacuation system) and its import.  (2026-12-21)
#
#   import unreal; exec(open(r"C:\Projects\CatVentures\Tools\Pound\unreal\pound_evacuation.py").read()); evac_materials(); evac_start()
#   ... a few seconds later, in another call:  evac_finish()
#
# MATERIALS (rebuilt from here every time)
#   M_Pound_BeaconSweep .. a LIGHT FUNCTION: the picture a beacon's lamp shines through. It keeps a steady part and adds
#                          a lobe that turns about the fixture's own upright axis. It reads only the texture coordinate,
#                          so the engine draws it into its small light-function atlas: thirteen turning beams cost thirteen
#                          128-pixel tiles, and the lamps' shadow maps stay cached. The value can never pass 1 (the
#                          atlas is 8-bit), so Steady + Peak = 1 and the lamp's candela is set for the peak.
#   M_Pound_BeaconGlass .. the red dome: translucent; glows with the lamp's level and flares when the beam looks at you.
#   MI_Pound_Lens_Standby, MI_Pound_LampCold (the working fittings' lamp face in Operational: colder).
import unreal

_EV = {"__name__": "pound_import_for_evacuation"}
with open(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()) + "Tools/Pound/unreal/pound_import.py", "r", encoding="utf-8") as _fh:
    exec(_fh.read(), _EV)
_MEL, _EAL, _AT, _DIR = _EV["MEL"], _EV["EAL"], _EV["AT"], _EV["MAT_DIR"]
MAN = "evacuation_manifest.json"
_X = unreal.MaterialProperty

SWEEP = """float2 q = (UV - 0.5) * 2.0 * TanCone;      // the light's own axes: x forward, uv.x up, uv.y right
float3 L = normalize(float3(1.0, q.y, q.x));
float c = cos(Pitch), s = sin(Pitch);
float3 D = float3(L.x * c - L.z * s, L.y, L.x * s + L.z * c);     // the fixture's axes: z up
float flat = length(D.xy);
float d = dot(D.xy / max(flat, 1e-3), float2(cos(Angle), sin(Angle)));       // 1 = straight down the beam
float lobe = smoothstep(0.78, 0.985, d) * 0.85 + smoothstep(0.3, 0.85, d) * 0.15;
lobe *= smoothstep(0.08, 0.45, flat);                             // nothing turns right above or below the lamp
return saturate(Steady + Peak * lobe);"""

GLASS = """float2 v = normalize(Cam.xy + 1e-4);
float f = pow(saturate(dot(v, Beam.xy)), 10.0);
return Tint * (0.02 + Level * (1.1 + 16.0 * f));"""


def _new(name):
    path = "%s/%s" % (_DIR, name)
    m = _EV["_load"](path)
    if m:
        _MEL.delete_all_material_expressions(m)
    else:
        m = _AT.create_asset(name, _DIR, unreal.Material, unreal.MaterialFactoryNew())
        print("CREATED: " + path)
    return m


def _par(m, name, v, y, x=-900):
    cls = unreal.MaterialExpressionVectorParameter if isinstance(v, unreal.LinearColor) else unreal.MaterialExpressionScalarParameter
    e = _MEL.create_material_expression(m, cls, x, y)
    e.set_editor_property("parameter_name", name)
    e.set_editor_property("default_value", v)
    return e


def _custom(m, code, out, ins, x=-400, y=0):
    e = _MEL.create_material_expression(m, unreal.MaterialExpressionCustom, x, y)
    e.set_editor_property("code", code)
    e.set_editor_property("output_type", out)
    arr = []
    for n in ins:
        ci = unreal.CustomInput()
        ci.set_editor_property("input_name", n)
        arr.append(ci)
    e.set_editor_property("inputs", arr)
    for n, src in ins.items():
        assert _MEL.connect_material_expressions(src, "", e, n), n
    return e


def _done(m):
    _MEL.recompile_material(m)
    _EAL.save_loaded_asset(m, False)
    return m


def evac_materials():
    CMOT = unreal.CustomMaterialOutputType
    m = _new("M_Pound_BeaconSweep")
    m.set_editor_property("material_domain", unreal.MaterialDomain.MD_LIGHT_FUNCTION)
    uv = _MEL.create_material_expression(m, unreal.MaterialExpressionTextureCoordinate, -900, -200)
    ins = {"UV": uv}
    for i, (n, v) in enumerate((("Angle", 0.0), ("Pitch", -0.66), ("TanCone", 5.67), ("Steady", 0.4), ("Peak", 0.6))):
        ins[n] = _par(m, n, v, -80 + 100 * i)
    e = _custom(m, SWEEP, CMOT.CMOT_FLOAT1, ins)
    assert _MEL.connect_material_property(e, "", _X.MP_EMISSIVE_COLOR)
    _done(m)

    m = _new("MI_Pound_BeaconGlass")                   # a material named like the slot, as the kit's glass is
    m.set_editor_property("blend_mode", unreal.BlendMode.BLEND_TRANSLUCENT)
    m.set_editor_property("translucency_lighting_mode", unreal.TranslucencyLightingMode.TLM_SURFACE)
    m.set_editor_property("two_sided", True)
    cam = _MEL.create_material_expression(m, unreal.MaterialExpressionCameraVectorWS, -900, -300)
    tint = _par(m, "Tint", unreal.LinearColor(1.0, 0.03, 0.015, 1.0), -160)
    beam = _par(m, "Beam", unreal.LinearColor(1.0, 0.0, 0.0, 0.0), 40)
    lev = _par(m, "Level", 0.0, 220)
    tm = _MEL.create_material_expression(m, unreal.MaterialExpressionComponentMask, -650, -160)
    for ch, on in (("r", True), ("g", True), ("b", True), ("a", False)):
        tm.set_editor_property(ch, on)
    assert _MEL.connect_material_expressions(tint, "", tm, "")
    e = _custom(m, GLASS, CMOT.CMOT_FLOAT3, {"Cam": cam, "Tint": tm, "Beam": beam, "Level": lev})
    assert _MEL.connect_material_property(e, "", _X.MP_EMISSIVE_COLOR)
    base = _MEL.create_material_expression(m, unreal.MaterialExpressionConstant3Vector, -400, 300)
    base.set_editor_property("constant", unreal.LinearColor(0.32, 0.012, 0.008, 1.0))
    assert _MEL.connect_material_property(base, "", _X.MP_BASE_COLOR)
    for prop, v, y in ((_X.MP_OPACITY, 0.55, 420), (_X.MP_ROUGHNESS, 0.15, 520)):
        k = _MEL.create_material_expression(m, unreal.MaterialExpressionConstant, -400, y)
        k.set_editor_property("r", v)
        assert _MEL.connect_material_property(k, "", prop)
    _done(m)

    m = _new("MI_Pound_LampCold")
    m.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT)
    m.set_editor_property("used_with_nanite", True)
    k = _MEL.create_material_expression(m, unreal.MaterialExpressionConstant3Vector, -400, 0)
    k.set_editor_property("constant", unreal.LinearColor(5.2, 6.2, 7.0, 1.0))
    assert _MEL.connect_material_property(k, "", _X.MP_EMISSIVE_COLOR)
    _done(m)

    p = _DIR + "/MI_Pound_Lens_Standby"
    mi = _EV["_load"](p)
    if not mi:
        mi = _AT.create_asset("MI_Pound_Lens_Standby", _DIR, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
        print("CREATED: " + p)
    _MEL.set_material_instance_parent(mi, _EV["_load"](_DIR + "/M_Pound_Lens"))
    _MEL.set_material_instance_vector_parameter_value(mi, "Tint", unreal.LinearColor(1.0, 0.72, 0.42, 1.0))
    _MEL.update_material_instance(mi)
    _EAL.save_loaded_asset(mi, False)
    print("EVAC MATERIALS: 4")


def evac_start():
    _EV["start_import"](None, MAN)


def evac_finish():
    _EV["PALETTE"].update({"MI_Pound_BeaconGlass": None})
    _EV["LENS"].update({"MI_Pound_Lens_Standby": None})
    return _EV["finish_import"](None, MAN)
