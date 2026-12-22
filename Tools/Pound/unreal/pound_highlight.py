# pound_highlight.py: the material that draws the grab highlight, /Game/Materials/PP_GrabHighlight.  (2026-12-21)
#
#   import unreal; exec(open(r"C:\Projects\CatVentures\Tools\Pound\unreal\pound_highlight.py").read())
#
# A post-process material on the cat's own camera (UCatGrabHighlightComponent puts it there with a weight of 0 or 1).
# The one object the cat would grab writes custom depth; everything else in this shader works from that:
#   the line .... where two of the object's faces meet (scene normals either side of the pixel) and along its outline,
#                 weighted to the upper part of the object. A single crease needs several sample directions to agree,
#                 so a tape seam or a tile joint does not light up;
#   hidden ...... nothing is drawn where something stands in front (custom depth against scene depth): the cat hides
#                 the line like anything else;
#   Adapt ....... the line is at least this many times as bright as what is under it, so it holds in sunlight;
#   Key ......... a soft dark edge just outside the object, so a pale line reads on a pale object.
#   exposure .... the engine multiplies what this returns by the exposure, so the picture must be divided by it first. The
#                 SceneTexture node does that by itself; SceneTextureLookup, called from custom code, does NOT. Without the
#                 division the whole room went 0.4-0.8 stops darker whenever anything was lit (found by Sean, 2026-12-22).
#                 Check: pound_highlight_light_check.py.
# The approved look (Art Direction Bible 04; Sean, 2026-12-21) is the defaults below. The study behind them:
# Saved/.Aura/plans/interaction-readability-2026-12-21.html. The pass runs before motion blur and tone mapping.
import unreal

EAL, MEL = unreal.EditorAssetLibrary, unreal.MaterialEditingLibrary
AT = unreal.AssetToolsHelpers.get_asset_tools()
DIR, NAME = "/Game/Materials", "PP_GrabHighlight"
SCALARS = {"Amount": 0.0, "TopZ": 0.0, "Height": 1.0, "Width": 2.0, "Gain": 1.25, "Adapt": 2.6, "Key": 0.55}
TINT = (1.0, 0.74, 0.38)
HLSL = r"""
float2 UV = GetDefaultSceneTextureUV(Parameters, 14);
float4 Col = SceneTextureLookup(UV, 14, false);
Col.rgb *= View.OneOverPreExposure;
if (Amount <= 0.001) return Col.rgb;
float2 PX = View.BufferSizeAndInvSize.zw * (View.ViewSizeAndInvSize.y / 1080.0);
#define CD(u) SceneTextureLookup(u, 13, false).r
#define SD(u) SceneTextureLookup(u, 1, false).r
#define NN(u) SceneTextureLookup(u, 8, false).xyz
float d0 = CD(UV); bool in0 = d0 < 100000.0; bool vis0 = in0 && SD(UV) > d0 - 2.0;
float e = 0.0;
if (vis0)
{
  float hgt = saturate((WP.z - (TopZ - Height)) / max(Height, 1.0));
  float up = smoothstep(0.35, 1.0, hgt);
  float cr = 0.0, crT = 0.0, si = 0.0; float3 n0 = NN(UV);
  for (int r = 1; r <= 2; r++)
  for (int i = 0; i < 8; i++)
  {
    float a = i * 0.785398; float2 o = float2(cos(a), sin(a)) * PX * Width * (r * 0.5);
    float2 u1 = UV + o, u2 = UV - o;
    float d1 = CD(u1), d2 = CD(u2); bool i1 = d1 < 100000.0, i2 = d2 < 100000.0;
    if (i1 && i2 && SD(u1) > d1 - 2.0 && SD(u2) > d2 - 2.0)
    {
      float3 a1 = NN(u1), a2 = NN(u2);
      if (dot(a1, a2) < 0.72) { bool top = max(a1.z, a2.z) > 0.6; cr += 1.0; crT = max(crT, top ? smoothstep(0.3, 0.75, hgt) : 0.85 * up); }
    }
    else if (!i1 && SD(u1) > d0) { si += 1.0; crT = max(crT, (n0.z > 0.6) ? 0.8 * smoothstep(0.3, 0.75, hgt) : 0.45 * up); }
  }
  e = crT * saturate((max(cr, si * 1.5) - 2.0) / 5.0);
}
float key = 0.0;
if (!in0) for (int j = 0; j < 8; j++) { float b = j * 0.785398; float2 u = UV + float2(cos(b), sin(b)) * PX * Width * 2.0; float dk = CD(u); if (dk < 100000.0 && SD(u) > dk - 2.0 && SD(UV) > dk) key += 0.25; }
float3 outc = Col.rgb * (1.0 - Key * saturate(key) * Amount);
float lum = dot(Col.rgb, float3(0.3, 0.59, 0.11));
return lerp(outc, Tint * max(Gain, lum * Adapt), saturate(e) * Amount);
"""

path = "%s/%s" % (DIR, NAME)
m = unreal.load_object(None, "%s.%s" % (path, NAME)) if EAL.does_asset_exist(path) else None
if not m:
    m = AT.create_asset(NAME, DIR, unreal.Material, unreal.MaterialFactoryNew())
    print("CREATED: " + path)
old = MEL.get_material_property_input_node(m, unreal.MaterialProperty.MP_EMISSIVE_COLOR)
if old and not globals().get("HIGHLIGHT_REBUILD"):
    # The material is there: change the shader's text and leave its nodes. Deleting all of them once a play session has used
    # the material trips an engine assertion that takes the editor's Python down with it (2026-12-22). New inputs or defaults
    # need HIGHLIGHT_REBUILD = True, in an editor that has not played yet.
    old.set_editor_property("code", HLSL)
    print("MODIFIED: %s (shader text)" % path)
else:
    MEL.delete_all_material_expressions(m)
    m.set_editor_property("material_domain", unreal.MaterialDomain.MD_POST_PROCESS)
    m.set_editor_property("blendable_location", unreal.BlendableLocation.BL_SCENE_COLOR_AFTER_DOF)
    c = MEL.create_material_expression(m, unreal.MaterialExpressionCustom, -300, 0)
    c.set_editor_property("code", HLSL)
    c.set_editor_property("output_type", unreal.CustomMaterialOutputType.CMOT_FLOAT3)
    c.set_editor_property("description", "UpperEdges")
    srcs = []
    for k, v in SCALARS.items():
        x = MEL.create_material_expression(m, unreal.MaterialExpressionScalarParameter, -700, 70 * len(srcs))
        x.set_editor_property("parameter_name", k)
        x.set_editor_property("default_value", v)
        srcs.append((k, x))
    t = MEL.create_material_expression(m, unreal.MaterialExpressionVectorParameter, -700, 70 * len(srcs))
    t.set_editor_property("parameter_name", "Tint")
    t.set_editor_property("default_value", unreal.LinearColor(*TINT, 1.0))
    srcs.append(("Tint", t))
    srcs.append(("WP", MEL.create_material_expression(m, unreal.MaterialExpressionWorldPosition, -700, 760)))
    T = unreal.SceneTextureId
    for nm, sid in (("S0", T.PPI_POST_PROCESS_INPUT0), ("S1", T.PPI_CUSTOM_DEPTH), ("S2", T.PPI_SCENE_DEPTH), ("S3", T.PPI_WORLD_NORMAL)):
        x = MEL.create_material_expression(m, unreal.MaterialExpressionSceneTexture, -1000, 200 * len(srcs))   # wired in so the shader may read them
        x.set_editor_property("scene_texture_id", sid)
        srcs.append((nm, x))
    ins = []
    for k, _ in srcs:
        i = unreal.CustomInput()
        i.set_editor_property("input_name", k)
        ins.append(i)
    c.set_editor_property("inputs", ins)
    for k, x in srcs:
        assert MEL.connect_material_expressions(x, "", c, k), k
    MEL.connect_material_property(c, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
MEL.recompile_material(m)
EAL.save_loaded_asset(m, False)
print("SAVED: %s | %d pixel instructions" % (path, MEL.get_statistics(m).get_editor_property("num_pixel_shader_instructions")))
