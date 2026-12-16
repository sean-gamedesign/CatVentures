"""Plain jump heights at each frame rate. Writes height_summary.json."""
import glob, json, os
from collections import defaultdict
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
DIR = os.path.join(ROOT, "Saved", "Pound", "Scripted")          # where pound_scripted.py writes its result files
OUT = os.path.join(DIR, "_analysis")                             # summaries land here (git-ignored, like the results)
os.makedirs(OUT, exist_ok=True)
out = {}
for fps in ("30", "60", "120"):
    fs = sorted(glob.glob(os.path.join(DIR, "*_height_%s.json" % fps)))
    if not fs:
        continue
    D = json.load(open(fs[-1], encoding="utf-8"))
    by = defaultdict(list)
    for tr in D["trials"]:
        T = tr["track"]
        tj = tr["tj"]
        zs = [r[3] for r in T if r[0] >= tj]
        top = max(zs)
        it = next(i for i, r in enumerate(T) if r[0] >= tj and r[3] == top)
        by[tr["spec"]["name"]].append((top - 24.2, T[it][0] - tj))
    out[fps] = {"ticks": D["ticks_per_s"], "rows": {k: v for k, v in by.items()}}
    print("%s fps (measured %s)" % (fps, D["ticks_per_s"]))
    for k, v in by.items():
        print("   %-16s rise %s   time to the top %s" % (k, ", ".join("%.1f" % a for a, _ in v), ", ".join("%.2f" % b for _, b in v)))
json.dump(out, open(os.path.join(OUT, "height_summary.json"), "w"))
