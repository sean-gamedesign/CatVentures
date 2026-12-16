"""Shared modelling functions for the pound kit.

Rules these functions exist to enforce (learned in the Phase 0 smoke test):
  * one welded surface per solid - never stack boxes whose faces are coplanar;
  * edge softness comes from per-edge bevel weights + a Bevel modifier, so the
    .blend stays editable and the radii stay on the kit's standard values;
  * shading comes from a Weighted Normal modifier, edges left unbevelled and
    sharper than `sharp_deg` are marked sharp.
"""
import math
import os

import bmesh
import bpy
from mathutils import Vector

# World scale (2026-12-15, Sean's ruling after playing 1x / 1.5x / 2x: the pound is built at 1.5x).
# Every dimension in the kit's code is WRITTEN in Unreal cm at the 2x scale - the numbers the kennel
# was designed and approved in. The build scales them once, here, so the meshes come out at the pound's
# native size and sit at actor scale 1 in Unreal. To build the kit at another scale (the 2x or 1x
# comparison variants), run build_kennel.py with --scale 2 or --scale 1; nothing else changes.
AUTHOR_SCALE = 2.0
WORLD_SCALE = float(os.environ.get("POUND_WORLD_SCALE", "1.5"))
KS = WORLD_SCALE / AUTHOR_SCALE   # authoring cm -> native cm
CM = 0.01                     # one real Unreal unit (cm) in Blender metres
U = CM * KS                   # one AUTHORING unit in Blender metres - every builder multiplies by this
BW = "bevel_weight_edge"      # Blender's edge bevel-weight attribute


# --------------------------------------------------------------------------
# 2D outlines (x, z) - all counter-clockwise seen from the front (-Y)
# --------------------------------------------------------------------------
def octagon(w, h, c_top, c_bot=None, cx=0.0, z0=0.0):
    """Rectangle w x h with 45-degree corner cuts. 8 points, bottom edge first."""
    c_bot = c_top if c_bot is None else c_bot
    x0, x1, z1 = cx - w / 2.0, cx + w / 2.0, z0 + h
    return [(x0 + c_bot, z0), (x1 - c_bot, z0), (x1, z0 + c_bot), (x1, z1 - c_top),
            (x1 - c_top, z1), (x0 + c_top, z1), (x0, z1 - c_top), (x0, z0 + c_bot)]


def grow_chamfer(c, d):
    """Corner-cut length of an octagon after offsetting every side outward by d."""
    return c + d * (2.0 - math.sqrt(2.0))


def fillet_loop(pts, r, segs):
    """Round every corner of a closed convex outline. (segs + 1) points per corner."""
    out, n = [], len(pts)
    for i in range(n):
        p, a, b = Vector(pts[i]), Vector(pts[i - 1]), Vector(pts[(i + 1) % n])
        u, v = (a - p).normalized(), (b - p).normalized()
        ang = u.angle(v)
        t = r / math.tan(ang / 2.0)
        c = p + (u + v).normalized() * (r / math.sin(ang / 2.0))
        s, e = p + u * t, p + v * t
        a0 = math.atan2(s.y - c.y, s.x - c.x)
        a1 = math.atan2(e.y - c.y, e.x - c.x)
        da = (a1 - a0 + math.pi) % (2.0 * math.pi) - math.pi
        for k in range(segs + 1):
            th = a0 + da * k / segs
            out.append((c.x + r * math.cos(th), c.y + r * math.sin(th)))
    return out


# --------------------------------------------------------------------------
# bmesh building blocks
# --------------------------------------------------------------------------
def bw_layer(bm):
    return bm.edges.layers.float.get(BW) or bm.edges.layers.float.new(BW)


def add_loop(bm, pts, y):
    """Place a 2D outline (x, z) in the plane y (uu). Returns the new verts."""
    return [bm.verts.new((x * U, y * U, z * U)) for (x, z) in pts]


def bridge(bm, la, lb, mat=0, closed=True):
    """Quads between two loops that have the same vertex count."""
    n, faces = len(la), []
    for i in range(n if closed else n - 1):
        j = (i + 1) % n
        f = bm.faces.new((la[i], la[j], lb[j], lb[i]))
        f.material_index = mat
        faces.append(f)
    return faces


def cap(bm, loop, mat=0):
    f = bm.faces.new(loop)
    f.material_index = mat
    return f


def w_loop(bm, loop, w, closed=True):
    """Bevel weight on the edges running round a loop."""
    lay, n = bw_layer(bm), len(loop)
    for i in range(n if closed else n - 1):
        e = bm.edges.get((loop[i], loop[(i + 1) % n]))
        if e:
            e[lay] = w


def w_rungs(bm, la, lb, w):
    """Bevel weight on the edges joining two loops vertex to vertex."""
    lay = bw_layer(bm)
    for a, b in zip(la, lb):
        e = bm.edges.get((a, b))
        if e:
            e[lay] = w


def w_where(bm, verts, pred, w):
    """Bevel weight on every edge among `verts` whose (midpoint_uu, direction) passes pred."""
    lay, vset, seen = bw_layer(bm), set(verts), set()
    for v in verts:
        for e in v.link_edges:
            if e in seen or e.other_vert(v) not in vset:
                continue
            seen.add(e)
            a, b = e.verts[0].co / U, e.verts[1].co / U
            d = (b - a).normalized()
            if pred((a + b) / 2.0, d):
                e[lay] = w


def box(bm, x0, x1, y0, y1, z0, z1, mat=0, w=0.0):
    """Axis-aligned box in uu. `w` puts one bevel weight on all twelve edges."""
    co = [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0),
          (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)]
    vs = [bm.verts.new((x * U, y * U, z * U)) for x, y, z in co]
    faces = []
    for q in ((0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)):
        f = bm.faces.new([vs[i] for i in q])
        f.material_index = mat
        faces.append(f)
    if w > 0.0:
        lay = bw_layer(bm)
        for f in faces:
            for e in f.edges:
                e[lay] = w
    return vs


def cylinder(bm, p0, p1, r, sides=10, mat=0, w_ends=0.0):
    """Capped cylinder between two points (uu). `w_ends` bevels the two rim edges."""
    p0, p1 = Vector(p0), Vector(p1)
    ax = (p1 - p0).normalized()
    ref = Vector((0, 0, 1)) if abs(ax.z) < 0.9 else Vector((1, 0, 0))
    a = ax.cross(ref).normalized()
    b = ax.cross(a).normalized()
    rings = []
    for p in (p0, p1):
        rings.append([bm.verts.new(((p + (a * math.cos(t) + b * math.sin(t)) * r) * U)[:])
                      for t in (2.0 * math.pi * k / sides for k in range(sides))])
    bridge(bm, rings[0], rings[1], mat)
    cap(bm, rings[0], mat)
    cap(bm, rings[1], mat)
    if w_ends > 0.0:
        w_loop(bm, rings[0], w_ends)
        w_loop(bm, rings[1], w_ends)
    return rings


def lathe(bm, profile, steps=24, origin=(0.0, 0.0, 0.0), mat=0):
    """Revolve a (radius, z) profile about Z. A radius of 0 makes a pole."""
    ox, oy, oz = origin
    rings = []
    for r, z in profile:
        if r <= 1e-6:
            rings.append([bm.verts.new((ox * U, oy * U, (oz + z) * U))])
        else:
            rings.append([bm.verts.new(((ox + r * math.cos(t)) * U, (oy + r * math.sin(t)) * U, (oz + z) * U))
                          for t in (2.0 * math.pi * k / steps for k in range(steps))])
    for a, b in zip(rings, rings[1:]):
        for k in range(steps):
            k2 = (k + 1) % steps
            if len(a) == 1 and len(b) == 1:
                break
            if len(a) == 1:
                f = bm.faces.new((a[0], b[k], b[k2]))
            elif len(b) == 1:
                f = bm.faces.new((a[k], a[k2], b[0]))
            else:
                f = bm.faces.new((a[k], a[k2], b[k2], b[k]))
            f.material_index = mat
    return rings


def rounded_box(bm, x0, x1, y0, y1, z0, z1, r, segs=3, mat=0):
    """A box with every edge rounded to radius r - geometry, not a modifier (soft goods)."""
    vs = box(bm, x0, x1, y0, y1, z0, z1, mat)
    edges = list({e for v in vs for e in v.link_edges})
    res = bmesh.ops.bevel(bm, geom=edges, offset=r * U, offset_type='OFFSET', segments=segs,
                          profile=0.5, affect='EDGES', clamp_overlap=True)
    for f in res["faces"]:
        f.material_index = mat
    return res


def rrect(w, d, r, segs=3, cx=0.0, cy=0.0):
    """Rounded rectangle outline, w along the first axis and d along the second, counter-clockwise.
    (segs + 1) points per corner. Use with add_loop (x, z) or loop_xy (x, y)."""
    return fillet_loop([(cx - w / 2.0, cy - d / 2.0), (cx + w / 2.0, cy - d / 2.0), (cx + w / 2.0, cy + d / 2.0), (cx - w / 2.0, cy + d / 2.0)], r, segs)


def loop_xy(bm, pts, z):
    """Place a 2D outline (x, y) at height z (uu) - the horizontal twin of add_loop. Returns the new verts."""
    return [bm.verts.new((x * U, y * U, z * U)) for (x, y) in pts]


def arc(c, r, a0, a1, n, plane="xz"):
    """n + 1 points (uu) on a circular arc from a0 to a1 degrees, in the plane "xy", "xz" or "yz" through centre c."""
    out = []
    for i in range(n + 1):
        a = math.radians(a0 + (a1 - a0) * i / n)
        u, v = r * math.cos(a), r * math.sin(a)
        out.append({"xy": (c[0] + u, c[1] + v, c[2]), "xz": (c[0] + u, c[1], c[2] + v), "yz": (c[0], c[1] + u, c[2] + v)}[plane])
    return out


def sweep(bm, path, r, sides=12, mat=0, caps=True):
    """A round tube along a polyline of (x, y, z) points (uu): rings set square to the path, carried along it
    without twist. Give a bend enough points (arc()) and it reads as a swept bend. Returns the rings."""
    pts = [Vector(p) for p in path]
    n = len(pts)
    tans = [((pts[min(i + 1, n - 1)] - pts[max(i - 1, 0)]).normalized()) for i in range(n)]
    ref = Vector((0, 0, 1)) if abs(tans[0].z) < 0.9 else Vector((1, 0, 0))
    nrm = tans[0].cross(ref).normalized()
    rings = []
    for p, t in zip(pts, tans):
        nrm = (nrm - t * nrm.dot(t)).normalized()
        bn = t.cross(nrm)
        rings.append([bm.verts.new(((p + (nrm * math.cos(a) + bn * math.sin(a)) * r) * U)[:])
                      for a in (2.0 * math.pi * k / sides for k in range(sides))])
    for a, b in zip(rings, rings[1:]):
        bridge(bm, a, b, mat)
    if caps:
        cap(bm, rings[0], mat)
        cap(bm, rings[-1][::-1], mat)
    return rings


# --------------------------------------------------------------------------
# bmesh -> object
# --------------------------------------------------------------------------
def box_uv(bm):
    """World-scale box mapping, 1 UV unit = 1 m. The kit's flat materials never read it;
    it is there so Unreal can build tangents and so a later texture has a consistent density."""
    bm.normal_update()
    uv = bm.loops.layers.uv.verify()
    for f in bm.faces:
        n = f.normal
        ax = max(range(3), key=lambda i: abs(n[i]))
        for lp in f.loops:
            co = lp.vert.co
            lp[uv].uv = (co.y, co.z) if ax == 0 else (co.x, co.z) if ax == 1 else (co.x, co.y)


def ucx_boxes(coll, mesh_name, boxes):
    """Unreal simple collision: one box per entry, named UBX_<mesh>_NN (uu, the mesh's own space).
    UBX_ imports as a true box primitive - cheaper and steadier than a UCX_ convex hull."""
    out = []
    for i, (x0, x1, y0, y1, z0, z1) in enumerate(boxes):
        bm = bmesh.new()
        box(bm, x0, x1, y0, y1, z0, z1)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
        me = bpy.data.meshes.new("UBX_%s_%02d" % (mesh_name, i))
        bm.to_mesh(me)
        bm.free()
        ob = bpy.data.objects.new(me.name, me)
        ob.display_type = 'WIRE'
        ob.hide_render = True
        coll.objects.link(ob)
        out.append(ob)
    return out


def to_object(bm, name, mats, coll, bevel=None, segs=3, sharp_deg=40.0, weighted=True):
    """Finish a bmesh as an object carrying a live Bevel + Weighted Normal stack.

    bevel : the radius (uu) that a bevel weight of 1.0 stands for; None = no bevel.
    """
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    box_uv(bm)
    lay, lim = bw_layer(bm), math.radians(sharp_deg)
    for e in bm.edges:
        if len(e.link_faces) == 2 and e[lay] <= 0.0 and e.calc_face_angle(0.0) > lim:
            e.smooth = False
    for f in bm.faces:
        f.smooth = True
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    for m in mats:
        me.materials.append(m)
    ob = bpy.data.objects.new(name, me)
    coll.objects.link(ob)
    if bevel:
        b = ob.modifiers.new("Bevel", 'BEVEL')
        b.limit_method = 'WEIGHT'
        b.offset_type = 'OFFSET'
        b.width = bevel * U
        b.segments = segs
        b.use_clamp_overlap = True
        b.miter_outer = 'MITER_ARC'
    if weighted:
        wn = ob.modifiers.new("WeightedNormal", 'WEIGHTED_NORMAL')
        wn.keep_sharp = True
        wn.weight = 50
    return ob


def tri_count(ob):
    dg = bpy.context.evaluated_depsgraph_get()
    ev = ob.evaluated_get(dg)
    me = ev.to_mesh()
    me.calc_loop_triangles()
    n = len(me.loop_triangles)
    ev.to_mesh_clear()
    return n


def degenerate_count(ob, eps=1e-10):
    """Triangles with no area in the finished mesh. Unreal drops them on import, so the two
    triangle counts stop matching - keep this at zero."""
    dg = bpy.context.evaluated_depsgraph_get()
    ev = ob.evaluated_get(dg)
    me = ev.to_mesh()
    me.calc_loop_triangles()
    n = sum(1 for t in me.loop_triangles if t.area < eps)
    ev.to_mesh_clear()
    return n
