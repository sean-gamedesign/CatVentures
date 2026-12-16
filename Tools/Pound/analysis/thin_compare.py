"""Thin ledges before / after the grab-path change, trial by trial, per frame rate. Writes thin_compare.json."""
import glob, json, os
from collections import defaultdict

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
DIR = os.path.join(ROOT, "Saved", "Pound", "Scripted")          # where pound_scripted.py writes its result files
OUT = os.path.join(DIR, "_analysis")                             # summaries land here (git-ignored, like the results)
os.makedirs(OUT, exist_ok=True)
ORDER = ("5", "10", "15", "20", "25", "30", "solid")


def outcome(tr):
    n = tr["spec"]["note"]
    lip = float(n["lip"])
    thick = 150.0 if n["t"] == "solid" else float(n["t"])
    feet = tr["end"][2] - 24.2
    on = abs(feet - lip) < 7.0
    grabbed = tr["grab"] is not None
    if on and grabbed:
        return "grab"
    if on:
        return "landed"
    if tr["z_max"] < lip - thick + 0.5:
        return "under"
    return "passed" if not grabbed else "other"


res = {}
for fps in ("30", "60", "120"):
    fb = sorted(glob.glob(os.path.join(DIR, "*_thin_%s.json" % fps)))
    fa = sorted(glob.glob(os.path.join(DIR, "*_thin_%s_after.json" % fps)))
    if not fb or not fa:
        continue
    B, A = json.load(open(fb[-1], encoding="utf-8")), json.load(open(fa[-1], encoding="utf-8"))
    assert len(B["trials"]) == len(A["trials"])
    diff, ok_b, ok_a = [], 0, 0
    cells = defaultdict(lambda: [0, 0, 0])     # (lip, t) -> [n, ok before, ok after]
    req = [0, 0, 0]                            # ledges 20 and thicker, held jump from close: the rule's own case
    for b, a in zip(B["trials"], A["trials"]):
        assert b["spec"]["name"] == a["spec"]["name"]
        ob, oa = outcome(b), outcome(a)
        gb, ga = ob in ("grab", "landed"), oa in ("grab", "landed")
        ok_b += gb
        ok_a += ga
        n = b["spec"]["note"]
        c = cells[(int(n["lip"]), n["t"])]
        c[0] += 1; c[1] += gb; c[2] += ga
        if ob != oa:
            diff.append((b["spec"]["name"], ob, oa))
    res[fps] = {"ticks_before": B["ticks_per_s"], "ticks_after": A["ticks_per_s"], "n": len(B["trials"]), "ok_before": ok_b, "ok_after": ok_a,
                "diff": diff, "cells": {"%d/%s" % k: v for k, v in cells.items()}}
    print("%s fps (measured %.1f before, %.1f after): on the ledge %d/%d before, %d/%d after; %d trial(s) changed outcome" % (
        fps, B["ticks_per_s"], A["ticks_per_s"], ok_b, len(B["trials"]), ok_a, len(A["trials"]), len(diff)))
    for d in diff:
        print("     %-44s %s -> %s" % d)
    for lip in (150, 190):
        print("   lip %d: " % lip + "  ".join("%s: %d>%d/%d" % (t, cells[(lip, t)][1], cells[(lip, t)][2], cells[(lip, t)][0]) for t in ORDER))
json.dump(res, open(os.path.join(OUT, "thin_compare.json"), "w"))
