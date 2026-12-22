"""Reads pound_highlight_light_check.py: python pound_highlight_light_read.py <tag>. (2026-12-22)
Every frame against the same view without the line, in stops of linear light. "room" = the middle change over the whole picture;
"worst part" = the largest middle change in any of 40 tiles, so a local change is not averaged away. In the switching test only the upper three rows of tiles count for it: below them the
cat's head turns and the box it brushes shifts a little, which is movement, not light. The fault itself measured 0.27 to 1.3.
Limits: ROOM and PART."""
import glob, json, os, sys
from concurrent.futures import ThreadPoolExecutor
from functools import lru_cache
import numpy as np
from PIL import Image
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
IM, SC = os.path.join(ROOT, "Saved", "Pound", "HighlightLight"), os.path.join(ROOT, "Saved", "Pound", "Scripted")
ROOM, PART = 0.03, 0.12
tag, bad = sys.argv[1], 0


@lru_cache(maxsize=400)
def lin(f):
    x = np.asarray(Image.open(os.path.join(IM, f)).convert("RGB").resize((640, 360), Image.BOX), float) / 255.0
    x = np.where(x <= 0.04045, x / 12.92, ((x + 0.055) / 1.055) ** 2.4)
    return x @ np.array([0.2126, 0.7152, 0.0722])


def against(f, ref, rows=5):
    a, b = lin(f), lin(ref)
    m, d = (a > 0.004) & (b > 0.004) & (a < 0.7) & (b < 0.7), np.log2(np.maximum(a, 1e-5) / np.maximum(b, 1e-5))
    tiles = [float(np.median(d[y:y + 72, x:x + 80][m[y:y + 72, x:x + 80]])) for y in range(0, 72 * rows, 72) for x in range(0, 640, 80) if m[y:y + 72, x:x + 80].sum() > 1000]
    return float(np.median(d[m])), max(tiles, key=abs)


def rows(what):
    return [r for p in sorted(glob.glob(os.path.join(SC, "hll_%s_%s*.json" % (tag, what)))) for r in json.load(open(p))]


def line(name, rs):
    global bad
    with ThreadPoolExecutor(8) as ex:
        v = list(ex.map(lambda r: against(r["file"], r["ref"], 3 if r["part"] in ("up", "across", "down", "hop") else 5), rs))
    if not v:
        print("%-34s NO FRAMES" % name); bad += 1; return
    room, part = max((q[0] for q in v), key=abs), max((q[1] for q in v), key=abs)
    ok = abs(room) <= ROOM and abs(part) <= PART
    bad += not ok
    print("%-34s %3d frames, amount %.2f-%.2f  room %+.3f  worst part %+.3f  %s" % (name, len(v), min(r["amount"] for r in rs), max(r["amount"] for r in rs), room, part, "ok" if ok else "FAIL"))


T = rows("turn")
for s in dict.fromkeys(r["state"] for r in T):
    line("turn %s, lit" % s, [r for r in T if r["state"] == s and r["on"] and r["lit"]])
    line("turn %s, nothing lit" % s, [r for r in T if r["state"] == s and r["on"] and not r["lit"]])
W = rows("switch")
for s in dict.fromkeys(r["state"] for r in W):
    for p in ("up", "across", "down", "hop"):
        line("%s %s" % (p, s), [r for r in W if r["state"] == s and r["part"] == p])
R = rows("read")
for r in R:
    if r["on"]:
        line("read %s %s (%s)" % (r["state"], r["place"], r["lit"]), [r])
C = rows("clear")
if C:
    cur = {on: np.array([(r["age"], np.median(np.log2(np.maximum(lin(r["file"]), 1e-4))), r["ev"]) for r in C if r["on"] == on]) for on in (0, 1)}
    at = np.arange(0.1, 4.4, 0.1)
    a, b = (np.interp(at, cur[o][:, 0], cur[o][:, 1]) for o in (0, 1))
    d = b - a
    ok = abs(d).max() <= 0.06
    bad += not ok
    print("clear: line on against off, worst %+.3f stops at %.1f s; the room itself goes %+.2f; exposure %.2f -> %.2f, there at %.1f s  %s" % (
        d[abs(d).argmax()], at[abs(d).argmax()], a[-1] - a[0], cur[1][0, 2], cur[1][-1, 2], next(r[0] for r in cur[1] if r[2] <= cur[1][-1, 2] + 0.001), "ok" if ok else "FAIL"))
print("RESULT", "%d FAILED" % bad if bad else "all ok")
