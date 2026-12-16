"""2-player runs: the cat as its owner has it against the same cat on the other machine. Writes mp_compare.json."""
import glob, json, math, os, sys
from grab_metrics import measure

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
DIR = os.path.join(ROOT, "Saved", "Pound", "Scripted")          # where pound_scripted.py writes its result files
OUT = os.path.join(DIR, "_analysis")                             # summaries land here (git-ignored, like the results)
os.makedirs(OUT, exist_ok=True)


def load(pat):
    f = sorted(glob.glob(os.path.join(DIR, pat)))[-1]
    return os.path.basename(f), json.load(open(f, encoding="utf-8"))


def one(tr):
    T, F = tr["track"], tr["far"]
    tj = tr["tj"]
    j0 = next(i for i, r in enumerate(T) if r[0] >= 0.3)            # after the settle: the teleport frames are not play
    gap = [math.dist(T[i][1:4], F[i][0:3]) for i in range(len(T))]
    g = [i for i, r in enumerate(T) if r[5] == 1]
    out = {"name": tr["spec"]["name"], "end": tr["end"], "far_end": [round(v, 1) for v in F[-1][0:3]],
           "end_gap": gap[-1], "gap_play_max": max(gap[j0:]), "grab": bool(g), "far_grab": any(r[3] == 1 for r in F)}
    if g:
        i0, i1 = g[0], g[-1]
        out["gap_grab_max"] = max(gap[i0:i1 + 1])
        out["gap_grab_end"] = gap[i1]
        # the far copy starts its own grab a frame or two later: how late
        f0 = next((i for i, r in enumerate(F) if r[3] == 1), None)
        out["far_lag_s"] = (T[f0][0] - T[i0][0]) if f0 is not None else None
        # a correction shows up as a jump in the OWNER's own path right after the grab: biggest single-frame step, 0.5 s after
        steps = [math.dist(T[i][1:4], T[i - 1][1:4]) for i in range(i1 + 1, min(i1 + 60, len(T)))]
        out["post_step_max"] = max(steps) if steps else 0.0
        steps_g = [math.dist(T[i][1:4], T[i - 1][1:4]) for i in range(i0 + 1, i1 + 1)]
        out["grab_step_max"] = max(steps_g) if steps_g else 0.0
    for v in ("own", "far"):
        m = measure(tr, v)
        if m:
            out[v] = {k: m[k] for k in ("start_out", "dur", "body_s", "body_max", "head_s", "head_max", "paws_s", "paws_max") if k in m}
            out[v]["land"] = m["land"]
    return out


res = {}
for tag, pat in (("before", "*_mp_before.json"), ("after", "*_mp_after.json")):
    try:
        fn, D = load(pat)
    except IndexError:
        continue
    print(fn, "| ticks/s", D["ticks_per_s"], "| players", D.get("players"), "| error", D["error"])
    res[tag] = {"file": fn, "ticks": D["ticks_per_s"], "rows": [one(t) for t in D["trials"]]}
    for r in res[tag]["rows"]:
        line = "  %-52s grab %s/%s | end gap %.1f | play gap max %5.1f" % (r["name"][:52], "Y" if r["grab"] else "n", "Y" if r["far_grab"] else "n", r["end_gap"], r["gap_play_max"])
        if r["grab"]:
            line += " | in grab: gap max %4.1f, far starts %+.3f s, step max %4.1f, after-grab step max %4.1f" % (r["gap_grab_max"], r["far_lag_s"] or 0, r["grab_step_max"], r["post_step_max"])
        for v in ("own", "far"):
            if v in r:
                line += " | %s (%.1f out) body %.2f s/%4.1f head %.2f s/%4.1f" % (v, r[v]["start_out"], r[v]["body_s"], r[v]["body_max"], r[v].get("head_s", -1), r[v].get("head_max", -1))
        print(line)
json.dump(res, open(os.path.join(OUT, "mp_compare.json"), "w"))
