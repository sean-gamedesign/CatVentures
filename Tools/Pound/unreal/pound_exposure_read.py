"""Reads pound_exposure_check.py's stills: python pound_exposure_read.py <tag>. Brightness = median over the picture of linear light, a over b, in stops."""
import json, math, os, sys
import numpy as np
from PIL import Image
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
EX, SC = os.path.join(ROOT, "Saved", "Pound", "CatHoldingPass", "Exposure"), os.path.join(ROOT, "Saved", "Pound", "Scripted")
def lin(f):
    x = np.asarray(Image.open(os.path.join(EX, f)).convert("RGB"), float) / 255.0
    x = np.where(x <= 0.04045, x / 12.92, ((x + 0.055) / 1.055) ** 2.4)
    return x @ np.array([0.2126, 0.7152, 0.0722])
def stops(a, b):
    m = (a > 0.01) & (b > 0.01) & (a < 0.6) & (b < 0.6)
    return float(np.median(np.log2(a[m] / b[m])))
tag = sys.argv[1]
for what in ("orbits", "lines"):
    p = os.path.join(SC, "expo_%s_%s.json" % (tag, what))
    if not os.path.exists(p): continue
    R = {}
    for r in json.load(open(p)): R.setdefault(r["name"], {})[r["mode"]] = r
    print("==", what, " (EV a, EV b = what the volumes give; seen = a's brightness against b's, stops)")
    for n, d in R.items():
        print("%-22s cam %-24s EV %.2f %.2f  expected %+.2f  seen %+.2f" % (n, d["a"]["cam"], d["a"]["ev"], d["b"]["ev"], d["b"]["ev"] - d["a"]["ev"], stops(lin(d["a"]["file"]), lin(d["b"]["file"]))))
p = os.path.join(SC, "expo_%s_hold.json" % tag)
if os.path.exists(p):
    G = {}
    for r in json.load(open(p)): G.setdefault(r["name"], []).append(r)
    print("== hold (stops against the last frame)")
    for n, v in G.items():
        z = lin(v[-1]["file"]); print("%-16s" % n, " ".join("%.1fs %+.2f" % (r["t"], stops(lin(r["file"]), z)) for r in v))
p = os.path.join(SC, "expo_%s_walk.json" % tag)
if os.path.exists(p):
    last = None
    print("== walk (change of the middle brightness since the frame before, stops)")
    for r in json.load(open(p)):
        z = float(np.median(np.log2(lin(r["file"]) + 0.004)))
        print("%-9s %.2fs y %.0f EV %.2f  %+.2f" % (r["name"], r["t"], r["cam"][1], r["ev"], z - last[1] if last and last[0] == r["name"] else 0.0)); last = (r["name"], z)
