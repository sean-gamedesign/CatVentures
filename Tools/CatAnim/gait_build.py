# Cat locomotion clips, written by numbers. (2026-12-23)
#
# "<Blender 5.2>/blender.exe" -b --factory-startup -P Tools/CatAnim/gait_build.py -- [clip ..] [--render] [--export]
#
# Why by numbers: each clip is made for ONE ground speed. A paw on the floor goes back at exactly that speed, so nothing slides
# and the game does not have to stretch the legs. What makes the step long is the cat: a low body, a shoulder blade that swings,
# a pelvis that turns, time in the air. All in cm and in Blender's axes for this rig: forward is -Y, the cat's left is +X, up is +Z.
#
# CatMnq_Skeleton throws every authored translation away (docs: movement-feel), so what the body does up, down, forward and
# sideways, and the shoulder blades' rise, leave as curves (GaitX/Y/Z, ScapL/R, in the component's axes: +Y forward, +X the cat's left, as here)
# next to the FBX. FCatAnimProxy puts them back in the game.
import bpy, json, math, os, sys
import numpy as np
from mathutils import Matrix, Vector

ROOT = "C:/Projects/CatVentures/"
OUT = ROOT + "Saved/BlenderExchange/loco_day/"
N = 48                      # keys per cycle at 30 fps; the blendspace's rate scale makes the real time
sys.path.insert(0, ROOT + "Tools/CatAnim")
from gait_params import CLIPS     # noqa: E402
from gait_curve import periodic   # noqa: E402

pi2 = 2 * math.pi


def rx(a): c, s = math.cos(a), math.sin(a); return np.array([[1, 0, 0], [0, c, -s], [0, s, c]])   # + = nose/toes down, a hanging leg back
def ry(a): c, s = math.cos(a), math.sin(a); return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])   # + = the left side down
def rz(a): c, s = math.cos(a), math.sin(a); return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])   # + = the head to the right (-Y goes to +X = LEFT): see yaw()
def yaw_left(a): return rz(a)                                                                     # -Y turns to +X
D2R = math.pi / 180


def between(a, b):
    a, b = a / np.linalg.norm(a), b / np.linalg.norm(b)
    q = Vector(a).rotation_difference(Vector(b))
    return np.array(q.to_matrix())


def smooth(x): x = min(max(x, 0.0), 1.0); return x * x * x * (x * (6 * x - 15) + 10)


class Rig:
    def __init__(self):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        bpy.ops.import_scene.fbx(filepath=OUT + "src/Trot_F.fbx")
        self.arm = next(o for o in bpy.data.objects if o.type == 'ARMATURE')
        self.mesh = next(o for o in bpy.data.objects if o.type == 'MESH')
        self.bones = [b.name for b in self.arm.data.bones]
        self.par = {b.name: b.parent.name if b.parent else None for b in self.arm.data.bones}
        self.rot = {b.name: np.array(b.matrix_local.to_3x3().normalized()) for b in self.arm.data.bones}
        self.head = {b.name: np.array(b.head_local) for b in self.arm.data.bones}
        self.tail = {b.name: np.array(b.tail_local) for b in self.arm.data.bones}

    def kit_mean(self, clip):
        """The pack's own carriage: every bone's mean turn from rest over a clip. Head, face and tail start from it."""
        before = set(bpy.data.objects)
        bpy.ops.import_scene.fbx(filepath=OUT + "src/%s.fbx" % clip)
        new = [o for o in bpy.data.objects if o not in before]
        a = next(o for o in new if o.type == 'ARMATURE')
        acc = {b: np.zeros((3, 3)) for b in self.bones}
        f0, f1 = (int(x) for x in a.animation_data.action.frame_range)
        for f in range(f0, f1):
            bpy.context.scene.frame_set(f)
            for b in self.bones:
                acc[b] += np.array(a.pose.bones[b].matrix.to_3x3().normalized()) @ self.rot[b].T
        for o in new: bpy.data.objects.remove(o)
        r = {}
        for b in self.bones:
            u, _, v = np.linalg.svd(acc[b]); r[b] = u @ v
        return r


def leg_phase(t, td): return (t - td) % 1.0


def paw(c, side, fore, t, neutral):
    """Where the paw is, how it is turned, how its short last bone is turned. Everything from one leg's own phase."""
    L = c["fore" if fore else "hind"]
    d, v, T = L["duty"], c["speed"], c["T"]
    p = leg_phase(t, L["td"][side])
    S = v * T * d
    yf = -S * (0.5 + L.get("ahead", 0.0))                     # touchdown, from the joint; forward is negative
    yb = yf + S
    roll = fold = z = 0.0
    if p < d:
        q = p / d
        y = yf + S * q
        off = max(0.0, (q - L["heel"]) / (1 - L["heel"]))      # the heel comes up, the toes stay
        roll = L["push"] * off ** 1.6
        roll -= L["flare"] * (1 - smooth(q / 0.16))            # toes still a little up as it lands
        s = 0.0
    else:
        s = (p - d) / (1 - d)
        W = v * T * (1 - d)
        m0, m1 = W * L["follow"], W * L["retract"]
        s2, s3 = s * s, s * s * s
        y = (2*s3 - 3*s2 + 1) * yb + (s3 - 2*s2 + s) * m0 + (-2*s3 + 3*s2) * yf + (s3 - s2) * m1
        a, b = L["lift_shape"]
        z = L["lift"] * (s ** a) * ((1 - s) ** b) / ((a / (a + b)) ** a * (b / (a + b)) ** b)
        k = L["curl_peak"]
        up = smooth(s / k); down = smooth((s - k) / (0.92 - k))
        roll = (L["push"] + (L["curl"] - L["push"]) * up) * (1 - down) - L["flare"] * down
        fold = L["fold"] * up * (1 - down)
    x = L["track"] + L["swing_out"] * math.sin(math.pi * s) if s else L["track"]
    return np.array([x if side == "L" else -x, neutral + y, z]), roll * D2R, fold * D2R, p, s


def solve(top, a_vec, b_vec, target, c_vec=None):
    """a_vec and (c_vec) turn together, b_vec bends between them: returns the turns that reach the target."""
    to = target - top
    want = np.linalg.norm(to)
    c0 = np.zeros(3) if c_vec is None else c_vec
    f = lambda k: a_vec + rx(k) @ b_vec + c0
    base = math.atan2((a_vec + c0)[1], -(a_vec + c0)[2]) - math.atan2(b_vec[1], -b_vec[2])
    # k = base would be a straight leg; the rest pose (k = 0) is bent one way and stays that way
    sgn = -1.0 if base > 0 else 1.0
    full = np.linalg.norm(f(base))
    over = want - 0.997 * full; solve.ext = want / full
    want = min(want, 0.997 * full)
    lo, hi = base + sgn * 0.001, base + sgn * 2.75
    for _ in range(48):
        m = 0.5 * (lo + hi)
        if np.linalg.norm(f(m)) > want: lo = m
        else: hi = m
    k = 0.5 * (lo + hi)
    V = f(k)
    A = rx(math.atan2(to[1], -to[2]) - math.atan2(V[1], -V[2]))
    B = between(A @ V, to)
    return B @ A, B @ A @ rx(k), over


def pose(rig, c, kit, t):
    """All bones' turns from rest (in the armature's axes) and heads at cycle time t, and the body's own movement."""
    H, D = rig.head, {}
    w = lambda f, amp, lag=0.0: amp * math.cos(pi2 * f * (t - lag))
    B = c["body"]
    val = lambda k: periodic(B[k], t) if isinstance(B[k], list) else B[k]
    hz, cz, surge = val("hip_z"), val("chest_z"), val("surge")
    flex = val("flex") * D2R                                   # + = the back rounded
    pr, py = w(1, B["hip_roll"], B["hip_roll_at"]) * D2R, w(1, B["hip_yaw"], B["hip_yaw_at"]) * D2R
    cr, cy = w(1, B["chest_roll"], B["chest_roll_at"]) * D2R, w(1, B["chest_yaw"], B["chest_yaw_at"]) * D2R
    k = c.get("turn", 0.0); R = B["turn"]                      # 1 = a hard left: the ribs bend, the body leans in over its paws, the head leads
    pr += k * R["hip_roll"] * D2R; cr += k * R["chest_roll"] * D2R; py += k * R["hip_yaw"] * D2R; cy += k * R["chest_yaw"] * D2R
    hz -= abs(k) * R["sink"]; cz -= abs(k) * R["sink"]           # and it sits lower, so the outer legs can still bend
    share = {"Spine": -0.55, "Spine_1": -0.15, "Spine_2": 0.35, "Spine_3": 0.6}
    mix = {"Spine": 0.0, "Spine_1": 0.35, "Spine_2": 0.72, "Spine_3": 1.0}
    joint_h = 0.5 * (H["Thigh_L"] + H["Thigh_R"]); joint_c = H["Spine_3"]

    def spine(pitch):
        P = {"Spine": H["Spine"].copy()}
        last = None
        for b in ("Spine", "Spine_1", "Spine_2", "Spine_3"):
            m = mix[b]
            D[b] = yaw_left(py * (1 - m) + cy * m) @ rx(pitch + flex * share[b]) @ ry(pr * (1 - m) + cr * m)
            if last: P[b] = P[last] + D[last] @ (H[b] - H[last])
            last = b
        return P
    want = (joint_c[2] + cz) - (joint_h[2] + hz)
    lo, hi = -0.7, 0.7                                         # nose down is +, so the chest falls as pitch grows
    for _ in range(40):
        m = 0.5 * (lo + hi); P = spine(m)
        hip = P["Spine"] + D["Spine"] @ (joint_h - H["Spine"])
        if P["Spine_3"][2] - hip[2] > want: lo = m
        else: hi = m
    mid = 0.5 * (hip + P["Spine_3"])
    shift = np.array([w(1, B["sway"], B["sway_at"]) + k * R["lean_in"], 0.5 * (joint_h + joint_c)[1] - surge, joint_h[2] + hz])
    shift = np.array([shift[0] - mid[0], shift[1] - mid[1], shift[2] - hip[2]])
    for b in P: P[b] = P[b] + shift

    # the head: carried by the neck, but it keeps its own height and its own aim
    bob = P["Spine_3"][2] - (joint_c[2] + B["chest_mean"])
    neck = (B["neck"] * D2R) + B["head_calm"] * math.atan2(bob, 15.6)
    calm = lambda k: yaw_left(cy * k) @ ry(cr * k)
    look = lambda q: yaw_left(k * q * R["head_yaw"] * D2R) @ ry(k * q * R["head_roll"] * D2R)
    D["Neck"] = look(0.35) @ calm(0.55) @ rx(neck) @ kit["Neck"]
    D["Neck_1"] = look(0.7) @ calm(0.3) @ rx(neck) @ kit["Neck_1"]
    D["Head"] = look(1.0) @ calm(0.1) @ rx((B["head"] + w(B["nod_f"], B["nod"], B["nod_at"])) * D2R) @ kit["Head"]
    hold = B.get("head_line", 0.0)                             # 1 = the neck bends so the head stays on the line the cat goes, whatever the shoulders do
    if hold:
        def head_at(turn):
            q = P["Spine_3"] + D["Spine_3"] @ (H["Neck"] - H["Spine_3"])
            q = q + yaw_left(turn) @ D["Neck"] @ (H["Neck_1"] - H["Neck"])
            return (q + yaw_left(turn) @ D["Neck_1"] @ (H["Head"] - H["Neck_1"]))[0]
        still = dict(c, body=dict(B, head_line=0.0, sway=0.0, hip_roll=0.0, hip_yaw=0.0, chest_roll=0.0, chest_yaw=0.0))
        goal = head_at(0.0) + hold * (pose(rig, still, kit, t)[1]["Head"][0] - head_at(0.0))
        turn = 0.0
        for _ in range(6): turn += (goal - head_at(turn)) / max((head_at(turn + 0.01) - head_at(turn - 0.01)) / 0.02, 1.0)
        D["Neck"], D["Neck_1"] = yaw_left(turn) @ D["Neck"], yaw_left(turn) @ D["Neck_1"]

    scap, over, info = {}, 0.0, {}
    for s in "LR":
        for fore in (True, False):
            L = c["fore" if fore else "hind"]
            hj = "UpperArm_" + s if fore else "Thigh_" + s
            paw_b = "Hand_" + s if fore else "Foot_" + s
            ang = {True: 0, False: 0}
            tgt, roll, fold, p, sw = paw(c, s, fore, t, H[hj][1] + L["under"])
            toe = L["toe"]                                    # the paw turns about its toes while they are down
            D[paw_b] = rx(roll)
            pivot = np.array([0, -toe, -H[paw_b][2]])
            at = np.array([tgt[0], tgt[1], tgt[2] + H[paw_b][2]])
            if roll > 0: at = at + pivot - rx(roll) @ pivot
            if fore:
                sh = "Shoulder_" + s
                up = periodic(L["scap_lift"], p)
                scap[s] = up
                P[sh] = P["Spine_3"] + D["Spine_3"] @ (H[sh] - H["Spine_3"]) + np.array([0, 0, up])
                D[sh] = D["Spine_3"] @ rx(periodic(L["scap"], p) * D2R)
                P[hj] = P[sh] + D[sh] @ (H[hj] - H[sh])
                past, fa = "Pastern_" + s, "Forearm_" + s
                D[past] = rx(roll * L["pastern_follow"] + fold + periodic(L["pastern"], p) * D2R)
                wrist = at - D[past] @ (H[paw_b] - H[past])
                D[hj], D[fa], o = solve(P[hj], H[fa] - H[hj], H[past] - H[fa], wrist)
                P[fa] = P[hj] + D[hj] @ (H[fa] - H[hj]); P[past] = P[fa] + D[fa] @ (H[past] - H[fa])
                P[paw_b] = P[past] + D[past] @ (H[paw_b] - H[past])
            else:
                sn, hk = "Shin_" + s, "Hook_" + s
                P[hj] = P["Spine"] + D["Spine"] @ (H[hj] - H["Spine"])
                extra = fold + periodic(L["hock"], p) * D2R
                D[hj], D[sn], o = solve(P[hj], H[sn] - H[hj], H[hk] - H[sn], at, rx(extra) @ (H[paw_b] - H[hk]))
                D[hk] = D[hj] @ rx(extra)
                P[sn] = P[hj] + D[hj] @ (H[sn] - H[hj]); P[hk] = P[sn] + D[sn] @ (H[hk] - H[sn])
                P[paw_b] = P[hk] + D[hk] @ (H[paw_b] - H[hk])
            info[paw_b] = (at, o, sw, p, solve.ext)
            over = max(over, o)
    for i in range(8):                                         # the tail: the pack's carriage, with a slow wave running down it
        b = "tail" if i == 0 else "tail_%d" % i
        a = B["tail_wave"] * (0.3 + 0.12 * i)
        D[b] = yaw_left((py * 0.5 if i < 2 else 0) + a * D2R * math.cos(pi2 * (t - 0.09 * i - B["tail_at"]))) \
            @ rx(B["tail_bounce"] * D2R * math.cos(pi2 * B["nod_f"] * (t - 0.05 * i - B["tail_at"]))) @ kit[b]
    for b in rig.bones:
        if b not in D:                                         # face, ears: go with what carries them
            q = rig.par[b]; D[b] = D[q] @ (kit[q].T @ kit[b])
        if b not in P:
            q = rig.par[b]; P[b] = P[q] + D[q] @ (H[b] - H[q])
    return D, P, shift, scap, over, info


def bake(rig, name, c, kit):
    arm = rig.arm
    act = bpy.data.actions.new(name); act.use_fake_user = True
    arm.animation_data_create(); arm.animation_data.action = act
    arm.rotation_mode = 'XYZ'; arm.location = (0, 0, 0); arm.rotation_euler = (0, 0, 0)
    if hasattr(arm.animation_data, "action_slot") and not arm.animation_data.action_slot:
        arm.animation_data.action_slot = act.slots.new(id_type='OBJECT', name=name)
    cur = {k: [] for k in ("GaitX", "GaitY", "GaitZ", "ScapL", "ScapR")}
    worst, last, track, ext = 0.0, {}, [], {b: [] for b in ('Hand_L', 'Hand_R', 'Foot_L', 'Foot_R')}
    for f in range(N + 1):
        t = f / N
        D, P, sh, scap, over, info = pose(rig, c, kit, t)
        worst = max(worst, over)
        for b in ext: ext[b].append((info[b][3], info[b][4]))
        for b in rig.bones:
            pb = arm.pose.bones[b]; q = rig.par[b]
            G = D[b] @ rig.rot[b]
            R = rig.rot[b] if q is None else (D[q] @ rig.rot[q]) @ (rig.rot[q].T @ rig.rot[b])
            u = Matrix((R.T @ G).tolist()).to_quaternion()
            if b in last and last[b].dot(u) < 0: u.negate()
            last[b] = u.copy()
            pb.rotation_mode = 'QUATERNION'; pb.rotation_quaternion = u
            pb.location = Vector(rig.rot[b].T @ sh) if q is None else Vector((D[q] @ rig.rot[b]).T @ np.array([0, 0, scap[b[-1]]])) if b.startswith("Shoulder") else (0, 0, 0)
            pb.keyframe_insert("rotation_quaternion", frame=f + 1)
            if q is None or b.startswith("Shoulder"): pb.keyframe_insert("location", frame=f + 1)
        for k, v in zip(cur, (sh[0], -sh[1], sh[2], scap["L"], scap["R"])): cur[k].append(round(float(v), 4))
        track.append({b: [round(float(x), 2) for x in P[b]] for b in P})
    for lay in act.layers:
        for st in lay.strips:
            for bag in st.channelbags:
                for fc in bag.fcurves:
                    for kp in fc.keyframe_points: kp.interpolation = 'LINEAR'
    print("CLIP %-10s T %.3f  %.0f cm/s  cycle %.0f cm  over-reach %.2f cm  body z %.1f..%.1f" %
          (name, c["T"], c["speed"], c["speed"] * c["T"], worst, min(cur["GaitZ"]), max(cur["GaitZ"])))
    for b in ext:
        L = c['fore' if b[0] == 'H' else 'hind']; e = sorted(ext[b]); near = lambda q: min(e, key=lambda x: abs(x[0] - q))[1]
        print('     %s leg length used: lands %.2f, under %.2f, leaves %.2f, longest %.2f at %.2f, shortest %.2f at %.2f' % (b, near(0), near(L['duty'] * .45), near(L['duty']), max(x[1] for x in e), max(e, key=lambda x: x[1])[0], min(x[1] for x in e), min(e, key=lambda x: x[1])[0]))
    cur["GaitT"] = [c["T"]] * (N + 1); cur["GaitVT"] = [c["speed"] * c["T"]] * (N + 1)      # their ratio is the ground speed of whatever is blended
    json.dump({"speed": c["speed"], "T": c["T"], "keys": N + 1, "curves": cur, "track": track}, open(OUT + name + ".json", "w"))
    return act


def export(rig, name, act):
    s = bpy.context.scene
    s.render.fps = 30; s.frame_start, s.frame_end = 1, N + 1
    rig.arm.animation_data.action = act; rig.arm.animation_data.action_slot = act.slots[0]
    bpy.ops.object.select_all(action='DESELECT')
    for o in (rig.arm, rig.mesh): o.select_set(True)
    bpy.context.view_layer.objects.active = rig.arm
    bpy.ops.export_scene.fbx(filepath=OUT + name + ".fbx", use_selection=True, add_leaf_bones=False, mesh_smooth_type='FACE',
                             bake_anim_simplify_factor=0.0, object_types={'ARMATURE', 'MESH'}, bake_anim_use_all_actions=False, bake_anim_use_nla_strips=False)


def render(rig, name, c, act, views=("side", "chase", "front"), cells=12):
    s = bpy.context.scene
    rig.arm.animation_data.action = act; rig.arm.animation_data.action_slot = act.slots[0]
    s.render.engine = 'BLENDER_WORKBENCH'
    if not s.world: s.world = bpy.data.worlds.new('w'); s.world.color = (.45, .5, .55)
    sh = s.display.shading; sh.light = 'STUDIO'; sh.color_type = 'OBJECT'; sh.show_cavity = True; sh.show_shadows = True
    s.render.resolution_x, s.render.resolution_y = 480, 300
    rig.mesh.color = (0.85, 0.36, 0.08, 1)
    if "stripes" not in bpy.data.objects:
        me = bpy.data.meshes.new("stripes"); V, F = [], []
        for i in range(-30, 31):
            y = i * 0.1; V += [(-1, y - .004, 0), (1, y - .004, 0), (1, y + .004, 0), (-1, y + .004, 0)]; F.append(tuple(range(len(V) - 4, len(V))))
        me.from_pydata(V, [], F); o = bpy.data.objects.new("stripes", me); o.color = (0.1, 0.1, 0.12, 1); s.collection.objects.link(o)
        me = bpy.data.meshes.new("floor"); me.from_pydata([(-3, -3, -.001), (3, -3, -.001), (3, 3, -.001), (-3, 3, -.001)], [], [(0, 1, 2, 3)])
        o = bpy.data.objects.new("floor", me); o.color = (0.6, 0.6, 0.6, 1); s.collection.objects.link(o)
        cam = bpy.data.cameras.new("cam"); s.camera = bpy.data.objects.new("cam", cam); s.collection.objects.link(s.camera)
    cam = s.camera
    for v in views:
        at = Vector((0, 0.02, 0.18))
        cam.location = {"side": (-1.5, 0.02, 0.24), "chase": (0.0, 1.35, 0.75), "front": (0.35, -1.3, 0.3)}[v]
        cam.data.lens = {"side": 60, "chase": 75, "front": 75}[v]
        cam.rotation_euler = (at - cam.location).to_track_quat('-Z', 'Y').to_euler()
        for i in range(cells):
            f = 1 + i * N / cells
            s.frame_set(int(f))
            bpy.data.objects["stripes"].location.y = (c["speed"] * c["T"] * i / cells / 100) % 0.1
            s.render.filepath = OUT + "prev/%s_%s_%02d.png" % (name, v, i)
            bpy.ops.render.render(write_still=True)


def main():
    a = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    names = [x for x in a if not x.startswith("--")] or list(CLIPS)
    if "--turns" in a: names += [n + e for n in names for e in ("_L", "_R")]
    rig = Rig(); kits = {}
    os.makedirs(OUT + "prev", exist_ok=True)
    for n in names:
        c = dict(CLIPS[n[:-2]], turn=1.0 if n[-1] == "L" else -1.0) if n[-2:] in ("_L", "_R") else CLIPS[n]
        k = c["carriage"]
        if k not in kits: kits[k] = rig.kit_mean(k)
        act = bake(rig, n, c, kits[k])
        if "--render" in a: render(rig, n, c, act)
        if "--export" in a: export(rig, n, act)


main()
