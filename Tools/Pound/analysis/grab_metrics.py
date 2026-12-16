"""Shared: measure one grab of a scripted trial (owner track, or the 'far' copy in a 2-player run)."""
import math

R, HH, CYL = 14.0, 22.0, 8.0


def cap_depth(u, zc, solids):
    best, step = 0.0, 0.5
    a = u - R
    while a <= u + R:
        z = zc - HH
        while z <= zc + HH:
            dz = max(abs(z - zc) - CYL, 0.0)
            if (a - u) ** 2 + dz * dz <= R * R:
                for (u0, u1, z0, z1, sides) in solids:
                    if u0 < a < u1 and z0 < z < z1:
                        best = max(best, min((a - u0) if "front" in sides else 9e9, (z1 - z) if "top" in sides else 9e9,
                                             (z - z0) if "under" in sides else 9e9))
            z += step
        a += step
    return best


def pt_depth(u, z, solids):
    for (u0, u1, z0, z1, sides) in solids:
        if u0 < u < u1 and z0 < z < z1:
            return min((u - u0) if "front" in sides else 9e9, (z1 - z) if "top" in sides else 9e9, (z - z0) if "under" in sides else 9e9)
    return 0.0


def measure(tr, view="own"):
    """view = 'own' (the track) or 'far' (the other machine's copy). Returns None if no grab."""
    s = tr["spec"]
    note = s["note"]
    if "lip" not in note:
        return None
    lip, face = float(note["lip"]), float(note["face"])
    sgn = 1.0 if math.sin(math.radians(s["yaw"])) > 0 else -1.0
    solids = [(0.0, 999.0, -999.0, 0.0, ("front", "top"))]
    T = tr["track"]
    if view == "own":
        P = [(r[1], r[2], r[3], r[5], r[6]) for r in T]
        B = tr.get("bones")
    else:
        P = [(r[0], r[1], r[2], r[3], r[4]) for r in tr["far"]]
        B = tr.get("far_bones")
    g = [i for i, r in enumerate(P) if r[3] == 1 and r[4] is not None and r[4] < 0.9995]
    if not g:
        return None
    i0, i1 = g[0], min(g[-1] + 1, len(P) - 1)
    dt = (T[i1][0] - T[i0][0]) / max(i1 - i0, 1)

    def u_of(y):
        return -sgn * (face - y)
    body = [cap_depth(u_of(P[i][1]), P[i][2] - lip, solids) for i in range(i0, i1 + 1)]
    out = {"start": P[i0][:3], "land": P[i1][:3], "t_start": T[i0][0] - tr["tj"], "dur": T[i1][0] - T[i0][0],
           "start_out": sgn * (face - P[i0][1]), "body_s": sum(1 for x in body if x > 1.0) * dt, "body_max": max(body)}
    if B:
        head = [pt_depth(u_of(B[i][1]), B[i][2] - lip, solids) for i in range(i0, i1 + 1)]
        paws = [max(pt_depth(u_of(B[i][3 * k + 1]), B[i][3 * k + 2] - lip, solids) for k in (1, 2, 3, 4)) for i in range(i0, i1 + 1)]
        out.update(head_s=sum(1 for x in head if x > 1.0) * dt, head_max=max(head), paws_s=sum(1 for x in paws if x > 1.0) * dt, paws_max=max(paws))
        if i0 > 12:
            out["head_pre"] = max(pt_depth(u_of(B[i][1]), B[i][2] - lip, solids) for i in range(i0 - 12, i0))
    out["i0"], out["i1"] = i0, i1
    return out
