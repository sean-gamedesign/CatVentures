"""Preview studio: palette, lights, cameras and renders used to JUDGE kit assets.

Nothing here ships to Unreal. The material names are the Unreal instance names
the meshes' slots will be mapped to on import.
"""
import math

import bpy
from mathutils import Vector

from .prims import CM, U


def _mat(name, rgb, rough=0.8, metal=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    b.inputs["Base Color"].default_value = (*rgb, 1.0)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    m.diffuse_color = (*rgb, 1.0)
    return m


def _glass(name, rgb=(0.80, 0.88, 0.92)):
    """Preview glass: mostly see-through, a little sheen. Lets the sun through, as the Unreal pane will."""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    mix = nt.nodes.new("ShaderNodeMixShader")
    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    gl = nt.nodes.new("ShaderNodeBsdfGlossy")
    tr.inputs[0].default_value = (*rgb, 1.0)
    gl.inputs["Roughness"].default_value = 0.08
    mix.inputs[0].default_value = 0.12
    nt.links.new(tr.outputs[0], mix.inputs[1])
    nt.links.new(gl.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], out.inputs[0])
    m.diffuse_color = (*rgb, 0.3)
    return m


def _lamp(name, rgb=(1.0, 0.93, 0.80), strength=9.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs[0].default_value = (*rgb, 1.0)
    em.inputs[1].default_value = strength
    nt.links.new(em.outputs[0], out.inputs[0])
    m.diffuse_color = (*rgb, 1.0)
    return m


def palette():
    return {
        # batch 1, architecture (2026-12-15)
        "plaster": _mat("MI_Pound_Plaster", (0.66, 0.645, 0.62), 0.88),
        "dado": _mat("MI_Pound_Dado", (0.36, 0.365, 0.38), 0.72),
        "trim": _mat("MI_Pound_Trim", (0.27, 0.275, 0.29), 0.60),
        "concrete": _mat("MI_Pound_Concrete", (0.46, 0.46, 0.47), 0.85),
        "tile": _mat("MI_Pound_FloorTile", (0.50, 0.49, 0.48), 0.55),
        "grout": _mat("MI_Pound_Grout", (0.24, 0.24, 0.25), 0.90),
        "ceiling": _mat("MI_Pound_Ceiling", (0.76, 0.755, 0.74), 0.90),
        "glass": _glass("MI_Pound_Glass"),
        "lamp": _lamp("MI_Pound_Lamp"),
        # batch 2, utilities: the hatch frame's safety yellow
        "yellow": _mat("MI_Pound_SafetyYellow", (0.78, 0.53, 0.08), 0.62),
        # batch 3, furniture and props: kraft board for the boxes
        "cardboard": _mat("MI_Pound_Cardboard", (0.47, 0.37, 0.26), 0.92),
        "white": _mat("MI_Pound_WarmWhite", (0.78, 0.75, 0.70), 0.72),
        "interior": _mat("MI_Pound_LightGrey", (0.50, 0.50, 0.51), 0.80),
        "charcoal": _mat("MI_Pound_Charcoal", (0.115, 0.12, 0.13), 0.55),
        "steel": _mat("MI_Pound_Steel", (0.36, 0.37, 0.39), 0.45, 0.35),
        "dark": _mat("MI_Pound_DarkGrey", (0.17, 0.175, 0.185), 0.80),
        "fabric": _mat("MI_Pound_Fabric", (0.44, 0.44, 0.45), 0.95),
        "bowl": _mat("MI_Pound_BowlSteel", (0.60, 0.61, 0.63), 0.42, 0.35),
        # the facility shell (2026-12-16): outdoor ground, roofs, the Garden
        "paving": _mat("MI_Pound_Paving", (0.52, 0.50, 0.47), 0.85),
        "lawn": _mat("MI_Pound_Lawn", (0.29, 0.37, 0.25), 0.95),
        "roof": _mat("MI_Pound_Roof", (0.26, 0.26, 0.27), 0.90),
        "water": _mat("MI_Pound_Water", (0.20, 0.30, 0.34), 0.12),
        "bark": _mat("MI_Pound_Bark", (0.27, 0.23, 0.19), 0.92),
        "leaf": _mat("MI_Pound_Leaf", (0.24, 0.35, 0.21), 0.90),
        "soil": _mat("MI_Pound_Soil", (0.16, 0.13, 0.11), 0.95),
        # the Lockdown, milestone 2 (2026-12-17): floor paint, and the three indicator lenses (emissive in Unreal:
        # M_Pound_Lens, made by pound_import.lens_materials(); here they are plain colours for the previews)
        "paint": _mat("MI_Pound_FloorPaint", (0.66, 0.65, 0.62), 0.60),
        "lens_red": _mat("MI_Pound_Lens_Red", (0.60, 0.05, 0.04), 0.25),
        "lens_amber": _mat("MI_Pound_Lens_Amber", (0.75, 0.38, 0.03), 0.25),
        "lens_green": _mat("MI_Pound_Lens_Green", (0.06, 0.50, 0.12), 0.25),
        # batch 8, the evacuation system (2026-12-21): the beacon's red glass, the standby lamp's opal, the control conduit
        "beacon_glass": _glass("MI_Pound_BeaconGlass", (0.95, 0.10, 0.07)),
        "lens_standby": _mat("MI_Pound_Lens_Standby", (0.75, 0.66, 0.50), 0.25),
        "conduit": _mat("MI_Pound_ConduitBlue", (0.107, 0.202, 0.332), 0.60),
        "floor": _mat("Studio_Floor", (0.47, 0.47, 0.48), 0.65),
        "wall": _mat("Studio_Wall", (0.66, 0.65, 0.63), 0.85),
    }


def setup_cycles(scn, samples=96):
    scn.render.engine = 'CYCLES'
    scn.cycles.samples = samples
    scn.cycles.use_denoising = True
    try:
        prefs = bpy.context.preferences.addons['cycles'].preferences
        for dev in ('OPTIX', 'CUDA'):
            try:
                prefs.compute_device_type = dev
                prefs.get_devices()
                if any(d.type == dev for d in prefs.devices):
                    for d in prefs.devices:
                        d.use = (d.type == dev)
                    scn.cycles.device = 'GPU'
                    print("CYCLES device:", dev)
                    return
            except Exception as ex:          # noqa: BLE001 - fall through to the next device
                print("CYCLES", dev, "unavailable:", str(ex)[:80])
    except Exception as ex:                  # noqa: BLE001
        print("CYCLES prefs unavailable:", str(ex)[:80])
    print("CYCLES device: CPU")


def room(coll, M, half=2600.0, wall_h=620.0):
    """Floor and a back wall so assets get contact shadows and bounce."""
    def plane(name, verts, mat):
        me = bpy.data.meshes.new(name)
        me.from_pydata([(x * U, y * U, z * U) for x, y, z in verts], [], [(0, 1, 2, 3)])
        me.materials.append(mat)
        ob = bpy.data.objects.new(name, me)
        coll.objects.link(ob)
        return ob
    f = plane("Studio_Floor", [(-half, -1600, 0), (half, -1600, 0), (half, 0.5, 0), (-half, 0.5, 0)], M["floor"])
    w = plane("Studio_Wall", [(-half, 0.5, 0), (half, 0.5, 0), (half, 0.5, wall_h), (-half, 0.5, wall_h)], M["wall"])
    return [f, w]


def sun(coll, name, elev_deg, azim_deg, energy=3.2, rgb=(1.0, 0.86, 0.70), angle_deg=2.5):
    """azim: direction the light COMES FROM, degrees from +X towards +Y."""
    d = bpy.data.lights.new(name, 'SUN')
    d.energy, d.color, d.angle = energy, rgb, math.radians(angle_deg)
    ob = bpy.data.objects.new(name, d)
    coll.objects.link(ob)
    e, a = math.radians(elev_deg), math.radians(azim_deg)
    src = Vector((math.cos(e) * math.cos(a), math.cos(e) * math.sin(a), math.sin(e)))
    ob.rotation_euler = (-src).to_track_quat('-Z', 'Y').to_euler()
    return ob


def sky(scn, rgb=(0.62, 0.70, 0.84), strength=0.9):
    w = bpy.data.worlds.new("Studio_Sky")
    w.use_nodes = True
    bg = next(n for n in w.node_tree.nodes if n.type == "BACKGROUND")
    bg.inputs[0].default_value = (*rgb, 1.0)
    bg.inputs[1].default_value = strength
    scn.world = w
    return w


def camera(coll, name, loc, target, lens=35.0):
    d = bpy.data.cameras.new(name)
    d.lens = lens
    d.clip_start, d.clip_end = 0.05, 200.0
    ob = bpy.data.objects.new(name, d)
    coll.objects.link(ob)
    ob.location = Vector(loc) * U
    ob.rotation_euler = (Vector(target) * U - ob.location).to_track_quat('-Z', 'Y').to_euler()
    return ob


def render(scn, cam, path, res=(1400, 1000)):
    scn.camera = cam
    scn.render.resolution_x, scn.render.resolution_y = res
    scn.render.resolution_percentage = 100
    scn.render.filepath = path
    scn.render.image_settings.file_format = 'PNG'
    bpy.ops.render.render(write_still=True)
    print("RENDERED", path)


def bring_cat(scn, path, loc_m, heading_deg):
    """The real game cat as a scale reference, in renders only. loc_m is in Blender metres.
    Bring it in AFTER the .blend is saved, so no pack asset ends up in the kit's source file."""
    before = set(bpy.data.objects)
    bpy.ops.import_scene.fbx(filepath=path)
    new = [o for o in bpy.data.objects if o not in before]
    scn.frame_set(1)
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    lo, hi = Vector((1e9,) * 3), Vector((-1e9,) * 3)
    fur = bpy.data.materials.get("Ref_Cat") or _mat("Ref_Cat", (0.80, 0.36, 0.10), 0.85)
    for o in new:
        if o.type != 'MESH':
            continue
        ev = o.evaluated_get(dg)
        me = ev.to_mesh()
        for v in me.vertices:
            w = ev.matrix_world @ v.co
            lo = Vector((min(lo.x, w.x), min(lo.y, w.y), min(lo.z, w.z)))
            hi = Vector((max(hi.x, w.x), max(hi.y, w.y), max(hi.z, w.z)))
        ev.to_mesh_clear()
        o.data.materials.clear()
        o.data.materials.append(fur)
    print("CAT size (uu): %.1f x %.1f x %.1f" % tuple((hi - lo) / CM))
    pivot = bpy.data.objects.new("Ref_Cat_Pivot", None)
    scn.collection.objects.link(pivot)
    pivot.location = Vector(((lo.x + hi.x) / 2.0, (lo.y + hi.y) / 2.0, lo.z))
    bpy.context.view_layer.update()
    for o in new:
        if o.parent is None:
            mw = o.matrix_world.copy()
            o.parent = pivot
            o.matrix_parent_inverse = pivot.matrix_world.inverted()
            o.matrix_world = mw
    pivot.location = Vector(loc_m)
    pivot.rotation_euler = (0.0, 0.0, math.radians(heading_deg))
    return pivot
