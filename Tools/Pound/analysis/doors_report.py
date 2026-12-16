"""Read a scripted door run and say where each trial ended."""
import glob
import json
import os
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
DIR = os.path.join(ROOT, "Saved", "Pound", "Scripted")          # where pound_scripted.py writes its result files
OUT = os.path.join(DIR, "_analysis")                             # summaries land here (git-ignored, like the results)
os.makedirs(OUT, exist_ok=True)
pat = sys.argv[1] if len(sys.argv) > 1 else "*_doors_after_blocker.json"
path = sorted(glob.glob(os.path.join(DIR, pat)))[-1]
d = json.load(open(path, encoding="utf-8"))
print(os.path.basename(path), "| ticks/s", d["ticks_per_s"], "| error", d["error"], "| trials", len(d["trials"]))
FRONT = 2595.0
BANKS = {  # x range -> (name, tiers)
    (1122.0, 1234.5): ("1-tier", 1), (1237.5, 1350.0): ("2-tier", 2), (1353.0, 1578.0): ("3-tier 900", 3),
    (3787.5, 4012.5): ("3-tier 675", 3), (5285.0, 5400.0): ("corner", 3)}


def where(x, y, z):
    feet = z - 24.2
    if y < FRONT - 8.0:
        return "OUTSIDE, on the floor" if feet < 8 else "outside (feet %.0f)" % feet
    for (x0, x1), (nm, tiers) in BANKS.items():
        if x0 - 6 <= x <= x1 + 6:
            top = 22.5 + tiers * 97.5 + 7.5
            if abs(feet - top) < 6:
                return "ON TOP of the %s bank (%.0f)" % (nm, top)
            for t in range(tiers):
                fl = 22.5 + t * 97.5 + 7.5
                if fl - 3 <= feet <= fl + 12:
                    return "INSIDE the %s bank's %s kennel" % (nm, ("bottom", "middle", "top")[t])
            return "in the %s bank's footprint, feet %.0f" % (nm, feet)
    return "? (%.0f, %.0f, feet %.0f)" % (x, y, feet)


bad = 0
for tr in d["trials"]:
    s = tr["spec"]
    w = where(*tr["end"])
    exp = s["note"].get("expect", "")
    closed = s["name"].startswith("closed")
    ok = ("INSIDE" not in w) if closed else ("INSIDE" in w)
    bad += 0 if ok else 1
    g = tr["grab"]
    print("%s %-52s -> %-44s grab %s" % ("ok  " if ok else "FAIL", s["name"], w,
          ("at t+%.2f from (%.0f, %.0f, feet %.0f)" % (g["t"] - tr["tj"], g["at"][0], g["at"][1], g["at"][2] - 22)) if g else "none"))
print("FAILS:", bad)
