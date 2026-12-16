"""The pound: facility master plan. Four floor plans, a vertical diagram, a build order.

Approved by Sean on 2026-12-15 as the WORKING architectural direction (Docs/pound-environment.md, section 8).
One module = 225 cm (the kit's grid). North is up. Nothing in it is built yet.

    python Docs/plans/pound-masterplan.py        -> writes pound-masterplan.html next to this file

The page is self-contained (inline SVG, no images). Change a room here and run it again.
"""
import math
import os

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "pound-masterplan.html")
M, OX, OY = 23.0, 16.0, 14.0
GW, GH = 40, 28
X = lambda v: OX + M * v
Y = lambda v: OY + M * v

FILL = {"cat": "var(--cat)", "hub": "var(--hub)", "clinic": "var(--clinic)", "dog": "var(--dog)", "svc": "var(--svc)", "corr": "var(--corr)",
        "ext": "var(--ext)", "garden": "var(--garden)", "roof1": "var(--roof1)", "roof2": "var(--roof2)", "base": "var(--base)",
        "tunnel": "var(--tunnel)", "secret": "var(--secret)", "void": "url(#void)", "gvoid": "var(--garden)", "lantern": "var(--yel)",
        "crawl": "var(--crawl)", "catwalk": "var(--catwalk)"}

# ---------------------------------------------------------------- the four floors: (label, x0, y0, x1, y1, kind)
GROUND = [
    ("Forecourt", 13, 25, 27, 28, "ext"), ("Catio", 2, 18, 8, 20, "ext"), ("_THE GARDEN", 16, 10, 24, 18, "garden"),
    ("Outdoor runs", 26, 6, 33, 9, "ext"), ("Exercise|yard", 33, 9, 38, 18, "ext"), ("Service yard", 26, 1, 39, 6, "ext"),
    ("_CAT HOLDING|HALL", 2, 9, 7, 14, "cat"), ("", 7, 9, 8, 14, "corr"), ("Laundry", 8, 9, 10, 11, "cat"), ("Wash", 8, 11, 10, 13, "cat"),
    ("Store", 8, 13, 10, 14, "cat"), ("Intake", 10, 9, 15, 12, "cat"), ("Isolation", 10, 12, 13, 14, "cat"),
    ("cat corridor", 2, 14, 15, 15, "corr"), ("Cattery", 2, 15, 8, 18, "cat"), ("Nursery", 8, 15, 11, 18, "cat"), ("Grooming", 11, 15, 15, 18, "cat"),
    ("Adoption lounge", 8, 18, 15, 22, "hub"), ("Meet rooms", 10, 22, 15, 25, "hub"), ("MAIN HALL", 15, 19, 25, 25, "hub"),
    ("Front office", 25, 19, 30, 25, "hub"), ("Staff|door", 30, 19, 34, 23, "svc"),
    ("", 15, 9, 25, 10, "corr"), ("cloister", 15, 18, 25, 19, "corr"), ("", 15, 10, 16, 18, "corr"), ("", 24, 10, 25, 18, "corr"),
    ("Exam", 15, 5, 19, 9, "clinic"), ("Surgery", 19, 5, 23, 9, "clinic"), ("Reco-|very", 23, 5, 25, 9, "clinic"), ("", 25, 5, 26, 9, "corr"),
    ("service corridor", 15, 4, 26, 5, "corr"), ("Pharmacy", 15, 1, 18, 4, "clinic"), ("Workshop", 18, 1, 22, 4, "svc"), ("Loading|dock", 22, 1, 26, 4, "svc"),
    ("DOG KENNELS", 25, 9, 33, 15, "dog"), ("Kitchen", 25, 15, 29, 18, "dog"), ("Food store", 29, 15, 33, 18, "dog"),
]
UPPER = [
    ("open to the|hall below", 2, 9, 7, 14, "void"), ("_garden below", 16, 10, 24, 18, "gvoid"),
    ("", 7, 9, 8, 14, "catwalk"), ("", 8, 9, 9, 14, "cat"), ("Linen", 9, 9, 10, 12, "cat"), ("", 9, 12, 10, 14, "cat"),
    ("Quiet ward", 10, 9, 15, 12, "cat"), ("landing", 10, 12, 13, 14, "corr"),
    ("cattery roof, skylights", 2, 14, 15, 18, "roof1"), ("Staff terrace", 8, 18, 15, 22, "roof1"), ("Manager", 10, 22, 15, 25, "hub"),
    ("open to the Main Hall", 16, 20, 24, 25, "void"), ("gallery", 15, 19, 25, 20, "corr"), ("", 15, 20, 16, 25, "corr"), ("", 24, 20, 25, 25, "corr"),
    ("Archive", 25, 19, 30, 25, "hub"), ("Staff room", 25, 15, 29, 18, "svc"), ("", 25, 18, 26, 19, "corr"),
    ("glazed bridge", 15, 9, 25, 10, "corr"), ("Lab", 15, 5, 19, 9, "clinic"), ("Surgery|gallery", 19, 5, 23, 9, "clinic"), ("", 20, 6, 22, 8, "void"),
    ("On-|call", 23, 5, 25, 9, "clinic"),
    ("", 15, 10, 16, 18, "catwalk"), ("", 24, 10, 25, 18, "catwalk"), ("cloister roof", 15, 18, 25, 19, "catwalk"),
    ("dog wing roof, skylights", 25, 9, 33, 15, "roof1"), ("", 29, 15, 33, 18, "roof1"), ("low service roofs", 15, 1, 26, 5, "roof1"), ("", 30, 19, 34, 23, "roof1"),
]
ROOF = [
    ("_garden below", 16, 10, 24, 18, "gvoid"),
    ("", 2, 14, 15, 18, "roof1"), ("", 8, 18, 15, 22, "roof1"), ("", 25, 9, 33, 15, "roof1"), ("", 29, 15, 33, 18, "roof1"), ("low roofs", 15, 1, 26, 5, "roof1"),
    ("", 30, 19, 34, 23, "roof1"), ("", 15, 10, 16, 18, "roof1"), ("", 24, 10, 25, 18, "roof1"), ("", 15, 18, 25, 19, "roof1"),
    ("_holding hall|roof", 2, 9, 7, 14, "roof2"), ("^cat wing roof", 7, 9, 15, 14, "roof2"), ("clinic roof: plant, water tank", 15, 5, 25, 10, "roof2"),
    ("_MAIN HALL ROOF", 15, 19, 25, 25, "roof2"), ("THE LANTERN", 17, 20, 23, 24, "lantern"), ("", 10, 22, 15, 25, "roof2"), ("", 25, 19, 30, 25, "roof2"),
    ("", 25, 15, 29, 18, "roof2"), ("", 3, 11.2, 6, 11.8, "lantern"),
]
BASE = [
    ("Boiler room", 19, 5, 23, 9, "base"), ("", 23, 6, 25, 7, "tunnel"), ("Delivery bay", 25, 1, 34, 5, "base"), ("ramp", 34, 1, 39, 3, "ext"),
    ("pipe tunnel", 11, 9, 25, 10, "tunnel"), ("", 24, 10, 25, 19, "tunnel"), ("Old|laundry", 8, 9, 11, 12, "base"), ("", 13, 10, 14, 12, "tunnel"),
    ("Cold store", 25, 15, 29, 18, "base"), ("", 24, 19, 25, 20, "tunnel"), ("Lost property|and archive", 17, 19, 24, 24, "base"),
    ("_sump", 19, 12, 21, 14, "base"), ("", 20, 10, 21, 12, "crawl"), ("THE OLD KENNELS", 27, 9, 33, 14, "secret"), ("", 28, 14, 29, 15, "crawl"),
]
STAIRS = {"A": (23, 20, 25, 22), "B": (25, 5, 26, 7), "C": (13, 12, 15, 14)}
ON = {"G": "ABC", "U": "ABC", "R": "B", "B": "BC"}

# connectors: letter -> {floor: (x, y)}
CONN = {
    "A": {"G": (24, 21), "U": (24, 21)}, "B": {"B": (25.5, 6), "G": (25.5, 6), "U": (25.5, 6), "R": (25.5, 6)},
    "C": {"B": (14, 13), "G": (14, 13), "U": (14, 13)}, "D": {"B": (25.7, 15.7), "G": (25.7, 15.7), "U": (25.7, 15.7)},
    "E": {"G": (33.6, 16.5), "U": (33.6, 16.5), "R": (33.6, 16.5)}, "F": {"U": (9.5, 11.4), "G": (8.0, 9.5), "B": (8.6, 9.6)},
    "G": {"G": (20, 14), "U": (20, 14)}, "H": {"G": (6.5, 10.3), "U": (7.5, 11.5)}, "J": {"G": (22.5, 10.6), "U": (22.5, 10.6), "R": (22.5, 9.4)},
    "K": {"G": (18.2, 16.2), "B": (19.5, 12.5)}, "L": {"G": (36.5, 2.2), "B": (36.5, 2)},
}
HUMAN = {
    "G": [[(20, 27.4), (20, 18.5)], [(15.5, 18.5), (24.5, 18.5), (24.5, 9.5), (15.5, 9.5), (15.5, 18.5)], [(15.5, 14.5), (2.6, 14.5)], [(4.5, 14.5), (4.5, 13.2)],
          [(15, 21), (12, 20.4)], [(12.5, 22), (12.5, 23.4)], [(25, 22), (27.5, 22), (32, 21.2)], [(17, 9.5), (17, 7.2)], [(21, 9.5), (21, 7.4)],
          [(25.5, 9.5), (25.5, 4.5), (15.6, 4.5)], [(24, 4.5), (24, 2.6), (27, 2.6)], [(24.5, 12), (29, 12)], [(27, 15), (27, 16.6), (31, 16.6)], [(7.5, 14.5), (7.5, 9.6)]],
    "U": [[(15.5, 24.6), (15.5, 19.5), (24.5, 19.5), (24.5, 24.6)], [(15, 23.5), (12.5, 23.5)], [(25, 22), (27.5, 22), (25.5, 19), (27, 16.6)],
          [(14, 13), (11.5, 13), (11.5, 10.6), (15, 9.5), (24.6, 9.5), (25.5, 7)], [(17, 9.5), (17, 7.2)], [(21, 9.5), (21, 8.5)], [(11.5, 13), (8.5, 13), (8.5, 9.6)]],
    "R": [[(25.5, 6), (22, 7.5)]],
    "B": [[(25.5, 6), (24, 6.5), (22, 7)], [(21, 9), (21, 9.5)], [(11.2, 9.5), (24.5, 9.5), (24.5, 19.5), (23, 20.5)], [(13.5, 9.5), (13.5, 12)], [(25.5, 5), (29, 3), (35, 2)], [(25, 16.5), (26.5, 16.5)]],
}
CAT = {
    "G": [[(3, 12.8), (6.3, 12.8), (6.3, 10.2), (3, 10.2)], [(9, 13.6), (9, 15.6), (5, 16.5), (5, 19)], [(15.5, 12.5), (17.5, 13), (20, 14)],
          [(26.2, 7.5), (32.8, 7.5), (35.5, 11), (33.6, 16.5)], [(30, 6), (30, 3.5), (24, 0.6)], [(29, 15), (29, 18.5), (25.2, 18.5)], [(10, 19), (9, 17.6)]],
    "U": [[(7.5, 9.5), (7.5, 13.5)], [(7.5, 12.6), (8.5, 12.6)], [(15, 10.6), (15.5, 10.6), (15.5, 18.5), (24.5, 18.5), (24.5, 10.5), (26, 12), (33.6, 16.5)],
          [(20, 14), (17, 16.5), (15.8, 16.5)], [(22.5, 10.6), (22.5, 9.8)], [(15.2, 14.5), (9, 16), (11, 20), (10.4, 22.6)], [(22, 18.6), (22, 19.6)]],
    "R": [[(22.5, 9.4), (20, 7.5), (15, 12.6), (6.4, 12.6)], [(24.5, 14), (27, 16.5), (27.5, 21), (20, 22)], [(20, 5), (24, 3), (26.2, 0.6)]],
    "B": [[(20.5, 10), (20.5, 12)], [(28.5, 15), (28.5, 13.5)], [(9.5, 10.3), (11.2, 9.5)]],
}
# views: (floor, from, to) - a place from which you see somewhere you cannot yet reach, or look back on where you were
VIEWS = [("G", (11, 18.6), (9.6, 17)), ("G", (15.6, 16), (18.5, 15)), ("U", (8.5, 11), (5, 11)), ("U", (13, 23.4), (18, 22.6)), ("U", (19.5, 7), (20.8, 7)),
         ("U", (20, 9.6), (20, 12)), ("U", (28, 10.4), (29.5, 12.6)), ("R", (3.4, 11.5), (3.4, 13.2)), ("R", (18.2, 21), (18.2, 23)), ("B", (20, 13.4), (20, 12.4))]
SITES = {"G": [(32.4, 14.3), (20, 23), (26, 2.6), (18, 12)], "U": [(7.5, 10.3), (21, 5.6)], "B": [(21, 7.6), (20.6, 13.0)], "R": []}
STARS = {"G": [((2.8, 11.2), "start")], "U": [], "R": [((27.5, 0.7), "the way out")], "B": []}
STAFF = {"G": [(27.6, 23.6), (20, 21.4), (26.6, 17.3)], "U": [(28.3, 17.4), (12.5, 24.2), (24, 7.6)], "R": [], "B": []}
BACK = {"G": [(3.0, 9.7), (14.3, 11.3), (24, 8.2), (5, 17.3)], "U": [(12.5, 10.2)], "R": [], "B": []}


def plan(key, title, rooms, note):
    o = ['<svg viewBox="0 0 %d %d" role="img" aria-label="%s">' % (OX * 2 + M * GW, OY * 2 + M * GH + 8, title),
         '<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" fill="var(--site)" rx="6"/>' % (X(0), Y(0), M * GW, M * GH)]
    for (lab, x0, y0, x1, y1, kind) in rooms:
        dash = ' stroke-dasharray="4 3"' if kind in ("ext", "garden", "gvoid", "void", "roof1", "crawl") else ""
        op = ' fill-opacity=".55"' if kind in ("roof1",) else ""
        o.append('<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" fill="%s" stroke="var(--wall)" stroke-width="%s"%s%s/>'
                 % (X(x0), Y(y0), M * (x1 - x0), M * (y1 - y0), FILL[kind], "1.6" if kind not in ("ext", "garden", "gvoid", "roof1", "void") else "1", dash, op))
    if key == "G":                                   # the garden's tree, fountain
        o.append('<circle cx="%.1f" cy="%.1f" r="%.1f" fill="var(--tree)" fill-opacity=".75"/>' % (X(20), Y(14), M * 1.7))
        o.append('<circle cx="%.1f" cy="%.1f" r="%.1f" fill="var(--water)"/>' % (X(18), Y(12), M * 0.55))
    if key in ("U", "R"):
        o.append('<circle cx="%.1f" cy="%.1f" r="%.1f" fill="var(--tree)" fill-opacity=".45"/>' % (X(20), Y(14), M * 1.9))
    for s in ON[key]:
        x0, y0, x1, y1 = STAIRS[s]
        o.append('<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" fill="url(#steps)" stroke="var(--wall)" stroke-width="1.4"/>' % (X(x0), Y(y0), M * (x1 - x0), M * (y1 - y0)))
    for (lab, x0, y0, x1, y1, kind) in rooms:
        if not lab:
            continue
        anchor = lab[0] if lab[0] in "^_" else "c"
        lab = lab.lstrip("^_")
        big = lab.replace("|", " ").isupper()
        w = M * (x1 - x0)
        lines = lab.split("|")
        cls = "rb" if big else ("rs" if (w < 60 or kind in ("corr", "tunnel", "roof1", "catwalk", "ext")) else "rn")
        cy = Y((y0 + y1) / 2.0) - (len(lines) - 1) * 5.0
        if anchor == "^":
            cy = Y(y0) + 10.0
        elif anchor == "_":
            cy = Y(y1) - 12.0 - (len(lines) - 1) * 10.5
        for i, ln in enumerate(lines):
            o.append('<text x="%.1f" y="%.1f" class="%s" text-anchor="middle">%s</text>' % (X((x0 + x1) / 2.0), cy + 3.5 + i * 10.5, cls, ln))
    for seg in HUMAN[key]:
        d = "M" + " L".join("%.1f,%.1f" % (X(a), Y(b)) for a, b in seg)
        o.append('<path d="%s" fill="none" stroke="var(--human)" stroke-width="2.2" stroke-linejoin="round" stroke-linecap="round" opacity=".9"/>' % d)
    for seg in CAT[key]:
        d = "M" + " L".join("%.1f,%.1f" % (X(a), Y(b)) for a, b in seg)
        o.append('<path d="%s" fill="none" stroke="var(--catline)" stroke-width="2.4" stroke-dasharray="6 4" stroke-linejoin="round" stroke-linecap="round"/>' % d)
    for (f, a, b) in VIEWS:
        if f == key:
            o.append('<path d="M%.1f,%.1f L%.1f,%.1f" stroke="var(--view)" stroke-width="2" marker-end="url(#av)"/><circle cx="%.1f" cy="%.1f" r="3.6" fill="var(--view)"/>'
                     % (X(a[0]), Y(a[1]), X(b[0]), Y(b[1]), X(a[0]), Y(a[1])))
    for (sx, sy) in SITES[key]:
        o.append('<path d="M%.1f,%.1f l6,6 l-6,6 l-6,-6 z" fill="var(--site-mark)" stroke="var(--card)" stroke-width="1"/>' % (X(sx), Y(sy) - 6))
    for letter, at in CONN.items():
        if key in at:
            cx, cy = X(at[key][0]), Y(at[key][1])
            o.append('<circle cx="%.1f" cy="%.1f" r="8.6" fill="var(--accent)" stroke="var(--card)" stroke-width="1.5"/><text x="%.1f" y="%.1f" font-size="11" font-weight="700" text-anchor="middle" style="fill:#fff">%s</text>'
                     % (cx, cy, cx, cy + 3.9, letter))
    for (sx, sy) in STAFF[key]:
        o.append('<rect x="%.1f" y="%.1f" width="11" height="11" fill="var(--human)" stroke="var(--card)" stroke-width="1.2"/>' % (X(sx) - 5.5, Y(sy) - 5.5))
    for (sx, sy) in BACK[key]:
        o.append('<path d="M%.1f,%.1f l7,6 l0,7 l-14,0 l0,-7 z" fill="var(--yel)" stroke="var(--wall)" stroke-width="1"/>' % (X(sx), Y(sy) - 7))
    for (pos, lab) in STARS[key]:
        cx, cy = X(pos[0]), Y(pos[1])
        star = " ".join("%.1f,%.1f" % (cx + (9 if i % 2 == 0 else 4) * math.sin(math.pi * i / 5), cy - (9 if i % 2 == 0 else 4) * math.cos(math.pi * i / 5)) for i in range(10))
        o.append('<polygon points="%s" fill="var(--yel)" stroke="var(--wall)" stroke-width=".8"/><text x="%.1f" y="%.1f" class="rs" text-anchor="start" font-weight="700">%s</text>' % (star, cx + 12, cy + 3.5, lab))
    o.append('<text x="%.1f" y="%.1f" class="rs" text-anchor="end">N ↑ · one square of the grid = 225 · %d × %d modules</text>' % (X(GW) - 6, Y(GH) - 7, GW, GH))
    o.append("</svg>")
    return '<h2>%s</h2><p class="note">%s</p><figure>%s</figure>' % (title, note, "\n".join(o))


# ---------------------------------------------------------------- the vertical diagram
def stack():
    cols = [("Cat holding hall", 70), ("Cat wing rooms", 205), ("Garden and cloister", 340), ("Main Hall, south front", 475), ("Clinic", 610), ("Dog wing, kitchen", 745), ("Service yard", 880)]
    rows = [("ROOF", 60), ("UPPER FLOOR", 150), ("GROUND", 240), ("BASEMENT", 330)]
    has = {
        (0, 0): "roof ventilators", (1, 0): "roof", (3, 0): "roof, the Lantern", (4, 0): "roof plant",
        (0, 1): "(double height)", (1, 1): "plant gallery, ward", (2, 1): "cloister roofs", (3, 1): "gallery, offices", (4, 1): "lab, surgery gallery", (5, 1): "roof terrace",
        (0, 2): "START", (1, 2): "laundry, cattery", (2, 2): "the Garden", (3, 2): "Main Hall", (4, 2): "exam, surgery", (5, 2): "kennels, kitchen", (6, 2): "dock, van, bins",
        (1, 3): "old laundry", (2, 3): "sump, pipe tunnels", (3, 3): "lost property", (4, 3): "boiler room", (5, 3): "cold store, Old Kennels", (6, 3): "delivery bay",
    }
    o = ['<svg viewBox="0 0 960 400" role="img" aria-label="How the floors connect">']
    for (lab, y) in rows:
        o.append('<rect x="0" y="%d" width="960" height="80" fill="var(--band)" opacity=".5"/>' % (y - 32))
        o.append('<text x="954" y="%d" class="rs" text-anchor="end" font-weight="700">%s</text>' % (y - 20, lab))
    # links first, so they show only in the gaps between floors: (letter, x, top row, bottom row, style)
    links = [("H", 104, 1, 2, "cat"), ("F", 170, 1, 3, "down"), ("C", 236, 1, 3, "both"), ("G", 318, 1, 2, "cat"), ("K", 362, 2, 3, "down"), ("A", 475, 1, 2, "both"),
             ("J", 580, 0, 2, "cat"), ("B", 640, 0, 3, "both"), ("D", 716, 1, 3, "both"), ("E", 774, 0, 2, "both"), ("L", 880, 2, 3, "both")]
    dots = []
    for (letter, x, r0, r1, style) in links:
        col = "var(--catline)" if style in ("cat", "down") else "var(--human)"
        dash = ' stroke-dasharray="6 4"' if style in ("cat", "down") else ""
        o.append('<line x1="%d" y1="%d" x2="%d" y2="%d" stroke="%s" stroke-width="3.4"%s/>' % (x, rows[r0][1] + 10, x, rows[r1][1] - (2 if style == "down" else 10), col, dash))
        for r in range(r0, r1):
            gy = rows[r][1] + 54
            if style == "down":
                dots.append('<path d="M%d,%d l6,-11 l-12,0 z" fill="var(--catline)"/>' % (x, rows[r + 1][1] - 15))
            dots.append('<circle cx="%d" cy="%d" r="9" fill="var(--accent)" stroke="var(--card)" stroke-width="1.5"/><text x="%d" y="%d" font-size="11" font-weight="700" text-anchor="middle" style="fill:#fff">%s</text>' % (x, gy - 2, x, gy + 2, letter))
    for (x, r0, r1) in ((36, 0, 2), (510, 0, 2)):                 # looking down from the roof
        o.append('<line x1="%d" y1="%d" x2="%d" y2="%d" stroke="var(--view)" stroke-width="2.2" stroke-dasharray="2 4"/>' % (x, rows[r0][1] + 10, x, rows[r1][1] - 14))
        dots.append('<path d="M%d,%d l5,-10 l-10,0 z" fill="var(--view)"/>' % (x, rows[r1][1] - 14))
    for ci, (lab, x) in enumerate(cols):
        o.append('<text x="%d" y="16" class="rn" text-anchor="middle" font-weight="700">%s</text>' % (x, lab))
        for ri, (_l, y) in enumerate(rows):
            if (ci, ri) in has:
                kind = ["cat", "cat", "garden", "hub", "clinic", "dog", "svc"][ci]
                if ri == 3:
                    kind = "base"
                if ri == 0:
                    kind = "roof2"
                elif (ci, ri) in ((2, 1), (5, 1)):
                    kind = "catwalk"
                o.append('<rect x="%d" y="%d" width="124" height="46" rx="5" fill="%s" stroke="var(--wall)" stroke-width="1.2"/><text x="%d" y="%d" class="rn" text-anchor="middle">%s</text>'
                         % (x - 62, y - 14, FILL[kind], x, y + 13, has[(ci, ri)]))
    o.extend(dots)
    o.append("</svg>")
    return "\n".join(o)


def order():
    seq = {1: [(2, 9, 10, 14)], 2: [(10, 9, 15, 14), (2, 14, 15, 18), (2, 18, 8, 20)], 3: [(15, 9, 25, 19)], 4: [(8, 18, 15, 25), (15, 19, 30, 25), (30, 19, 34, 23), (13, 25, 27, 28)],
           5: [(15, 1, 26, 9)], 6: [(25, 9, 33, 18), (26, 6, 33, 9), (33, 9, 38, 18)], 7: [(26, 1, 39, 6)]}
    m = 11.0
    o = ['<svg viewBox="0 0 %d %d" role="img" aria-label="Build order">' % (m * GW + 20, m * GH + 20)]
    for n, rects in seq.items():
        for (x0, y0, x1, y1) in rects:
            o.append('<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" fill="var(--s%d)" stroke="var(--wall)" stroke-width="1"/>' % (10 + m * x0, 10 + m * y0, m * (x1 - x0), m * (y1 - y0), n))
        x0, y0, x1, y1 = rects[0]
        cx, cy = 10 + m * (x0 + x1) / 2, 10 + m * (y0 + y1) / 2
        o.append('<circle cx="%.1f" cy="%.1f" r="9" fill="var(--card)" stroke="var(--wall)"/><text x="%.1f" y="%.1f" font-size="12" font-weight="700" text-anchor="middle">%d</text>' % (cx, cy, cx, cy + 4.2, n))
    o.append("</svg>")
    return "\n".join(o)


DEFS = ('<svg width="0" height="0" style="position:absolute"><defs>'
        '<pattern id="void" width="8" height="8" patternUnits="userSpaceOnUse" patternTransform="rotate(45)"><rect width="8" height="8" fill="var(--voidbg)"/><line x1="0" y1="0" x2="0" y2="8" stroke="var(--muted)" stroke-width="1" stroke-opacity=".5"/></pattern>'
        '<pattern id="steps" width="5" height="5" patternUnits="userSpaceOnUse"><rect width="5" height="5" fill="var(--card)"/><line x1="0" y1="0" x2="5" y2="0" stroke="var(--wall)" stroke-width="1.6"/></pattern>'
        '<marker id="av" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="5" markerHeight="5" orient="auto"><path d="M0,0 L10,5 L0,10 z" fill="var(--view)"/></marker>'
        '<marker id="ad" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="4.5" markerHeight="4.5" orient="auto"><path d="M0,0 L10,5 L0,10 z" fill="var(--catline)"/></marker>'
        '</defs></svg>')

PAGE = """<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>CatVentures - The Pound: facility master plan</title>
<style>
  :root { --bg:#faf8f4; --card:#fff; --text:#20242a; --muted:#5b636e; --line:#e3ddd2; --accent:#a8500a; --wall:#2b3038; --site:#f1efe9; --band:#ece7dc;
          --cat:#f0d9a8; --hub:#efc9bb; --clinic:#cfe6dd; --dog:#cdd9e6; --svc:#ddd3c8; --corr:#f7f4ee; --ext:#e4e7dc; --garden:#c9dfb6; --tree:#5f9a55; --water:#8fc1dc;
          --roof1:#d9d6cf; --roof2:#bdb8ae; --base:#c9c4d6; --tunnel:#e3dfea; --secret:#e6b8c0; --crawl:#d9c2ee; --catwalk:#e3d0f2; --voidbg:#f6f3ec; --yel:#e9c046;
          --human:#27548a; --catline:#8a3fc0; --view:#0d7d86; --site-mark:#c0392b;
          --s1:#f0b648; --s2:#f0d9a8; --s3:#c9dfb6; --s4:#efc9bb; --s5:#cfe6dd; --s6:#cdd9e6; --s7:#ddd3c8; }
  @media (prefers-color-scheme: dark) {
    :root { --bg:#15171a; --card:#1d2024; --text:#e7e8ea; --muted:#a2a9b3; --line:#30353c; --accent:#d9882a; --wall:#c9ced6; --site:#1b1d20; --band:#24272c;
            --cat:#6a5320; --hub:#6a3d36; --clinic:#27463c; --dog:#2a3b4f; --svc:#443b33; --corr:#2e3035; --ext:#2a2f28; --garden:#2f4a2a; --tree:#6fae63; --water:#3f7d9c;
            --roof1:#34363a; --roof2:#4a4d53; --base:#3a3550; --tunnel:#2c2a3a; --secret:#5a2f3a; --crawl:#4a3566; --catwalk:#43325a; --voidbg:#202226; --yel:#e9c046;
            --human:#7fb2ee; --catline:#c79bf0; --view:#62d0d8; --site-mark:#f08a7a;
            --s1:#a67c1c; --s2:#6a5320; --s3:#2f4a2a; --s4:#6a3d36; --s5:#27463c; --s6:#2a3b4f; --s7:#443b33; }
  }
  body { margin:0; background:var(--bg); color:var(--text); font:16px/1.55 "Segoe UI", system-ui, sans-serif; }
  main { max-width:70rem; margin:0 auto; padding:1.8rem 1.25rem 4rem; }
  h1 { font-size:1.8rem; margin:0 0 .2rem; } h2 { font-size:1.25rem; margin:2.2rem 0 .1rem; padding-top:.8rem; border-top:1px solid var(--line); }
  .sub, .note { color:var(--muted); margin:0 0 .6rem; } p, li { max-width:54rem; }
  figure { margin:.4rem 0 0; } figure svg, .wide svg { width:100%; height:auto; display:block; border:1px solid var(--line); border-radius:8px; background:var(--card); }
  svg text { font-family:"Segoe UI", system-ui, sans-serif; fill:var(--text); }
  .rb { font-size:11.5px; font-weight:700; letter-spacing:.03em; } .rn { font-size:10.5px; } .rs { font-size:9px; fill:var(--muted); }
  .key { display:flex; flex-wrap:wrap; gap:.35rem 1.4rem; font-size:.9rem; margin:.8rem 0; }
  .key span { white-space:nowrap; } i.sw { display:inline-block; width:1.5rem; height:.75rem; vertical-align:middle; margin-right:.35rem; border:1px solid var(--line); }
  i.ln { display:inline-block; width:1.9rem; height:0; vertical-align:middle; margin-right:.35rem; border-top:3px solid; }
  b.c { display:inline-block; width:1.3rem; height:1.3rem; line-height:1.3rem; text-align:center; border-radius:50%; background:var(--accent); color:#fff; font-size:.75rem; margin-right:.3rem; }
  table { border-collapse:collapse; width:100%; font-size:.92rem; margin:.6rem 0; } th, td { text-align:left; vertical-align:top; padding:.35rem .55rem; border-bottom:1px solid var(--line); }
  th { color:var(--muted); font-weight:600; } .two { display:grid; grid-template-columns:minmax(0,1fr) minmax(0,1.25fr); gap:1.5rem; align-items:start; }
  @media (max-width:820px) { .two { grid-template-columns:1fr; } }
  .card { background:var(--card); border:1px solid var(--line); border-left:5px solid var(--accent); border-radius:10px; padding:.8rem 1.1rem; margin:1rem 0; }
</style></head><body>DEFS<main>
<h1>The Pound: facility master plan</h1>
<p class="sub">Drawn 2026-12-15 · approved by Sean the same evening as the <b>working architectural direction</b> · nothing built yet · an original building, laid out on the kit's 225 grid at our existing scale and metrics · the page is made by <code>Docs/plans/pound-masterplan.py</code></p>

<div class="card">
<b>The idea in four lines</b>
<ul>
<li><b>An old civic building that grew wings.</b> Each wing was added in a different decade, so each has its own look: the industrial cat hall, the tiled clinic, the concrete dog block, the grand public hall.</li>
<li><b>Two hearts you can always find your way by:</b> the Garden, seen from every corridor around it, and the Main Hall under its glass Lantern.</li>
<li><b>People walk a ring; cats cut across it.</b> The human building is a cloister ring with a wing on each side. The cat building is the roofs, ducts, tree, chutes and cellars that join those wings in ways no person can use.</li>
<li><b>You keep seeing where you have been, and where you cannot get yet.</b> Windows, galleries, skylights and light wells are placed so that most rooms are seen from somewhere else first.</li>
</ul>
</div>

<div class="key">
<span><i class="ln" style="border-color:var(--human)"></i>human circulation</span>
<span><i class="ln" style="border-color:var(--catline);border-top-style:dashed"></i>cat network (no person can use it)</span>
<span><i class="ln" style="border-color:var(--view)"></i>a view: you see it from here</span>
<span><b class="c">A</b>a link between floors</span>
<span style="color:var(--site-mark)">◆ a place built to hold a future puzzle or interaction</span>
<span><i class="sw" style="background:var(--human)"></i>where staff would be based</span>
<span><i class="sw" style="background:var(--yel)"></i>where a caught cat would be put back</span>
<span><i class="sw" style="background:var(--cat)"></i>cat wing</span><span><i class="sw" style="background:var(--hub)"></i>public front</span>
<span><i class="sw" style="background:var(--clinic)"></i>clinic</span><span><i class="sw" style="background:var(--dog)"></i>dog wing</span>
<span><i class="sw" style="background:var(--svc)"></i>service</span><span><i class="sw" style="background:var(--garden)"></i>open air</span>
</div>

GROUND
UPPER
ROOFPLAN
BASEMENT

<h2>How the floors connect</h2>
<p class="note">Solid = stairs people use. Dashed = cat-only. An arrow = one way, down. Dotted green = you look down from the roof onto where you began.</p>
<div class="wide">STACK</div>
<table>
<tr><th></th><th>Link</th><th>Joins</th><th>Who</th></tr>
<tr><td><b class="c">A</b></td><td>Main stair</td><td>Main Hall ↔ gallery</td><td>everyone</td></tr>
<tr><td><b class="c">B</b></td><td>Service stair</td><td>basement ↔ ground ↔ upper ↔ roof</td><td>everyone, once you are behind the clinic</td></tr>
<tr><td><b class="c">C</b></td><td>Cat-wing stair</td><td>basement ↔ ground ↔ upper</td><td>everyone</td></tr>
<tr><td><b class="c">D</b></td><td>Dumbwaiter</td><td>cold store ↔ kitchen ↔ staff room</td><td>cat-sized; one cat rides, another sends it</td></tr>
<tr><td><b class="c">E</b></td><td>Fire escape</td><td>exercise yard ↔ dog roof ↔ main roof</td><td>everyone, outdoors</td></tr>
<tr><td><b class="c">F</b></td><td>Laundry chute</td><td>linen room → laundry → old laundry</td><td>cats, one way down</td></tr>
<tr><td><b class="c">G</b></td><td>The Garden tree</td><td>garden ↔ cloister roofs</td><td>cats</td></tr>
<tr><td><b class="c">H</b></td><td>Hatches and ducts</td><td>holding hall ↔ plant gallery</td><td>cats (built in the bay already)</td></tr>
<tr><td><b class="c">J</b></td><td>Scaffolding</td><td>garden ↔ glazed bridge roof ↔ clinic roof</td><td>cats</td></tr>
<tr><td><b class="c">K</b></td><td>Storm drain</td><td>garden → sump under it</td><td>cats, one way down</td></tr>
<tr><td><b class="c">L</b></td><td>Delivery ramp</td><td>service yard ↔ delivery bay</td><td>everyone</td></tr>
</table>

<div class="two">
<div>
<h2>Build it in sections</h2>
<div class="wide">ORDER</div>
</div>
<div>
<h2>&nbsp;</h2>
<table>
<tr><th></th><th>Section</th><th>What it proves</th></tr>
<tr><td><b>1</b></td><td>Cat holding block and its plant gallery</td><td>The first room, at full density. The plan you saw, with its exits placed for the rest</td></tr>
<tr><td><b>2</b></td><td>Rest of the cat wing, both floors, catio</td><td>Stairs, an upper floor, the first look back down into the hall</td></tr>
<tr><td><b>3</b></td><td>The Garden and its cloister</td><td>Outdoors, the tree, the roof ring: the first big loop</td></tr>
<tr><td><b>4</b></td><td>Main Hall and the public front</td><td>The hub, the gallery, the Lantern</td></tr>
<tr><td><b>5</b></td><td>Clinic, service corridor, basement tunnels</td><td>A second wing with its own look; below ground</td></tr>
<tr><td><b>6</b></td><td>Dog wing, yards, kitchen, the Old Kennels</td><td>The third look; the secret area</td></tr>
<tr><td><b>7</b></td><td>Service yard, roofs, the way out</td><td>The whole building read from above</td></tr>
</table>
<p class="note">Each section is playable on its own and ends on a shut door or a view into the next one. Upper floors, stairs, railings, glazed partitions, outdoor ground and roofs are new kit work, made when their section comes up.</p>
</div>
</div>

<h2>If staff walk the building</h2>
<p class="note">An exploratory idea (Sean, 2026-12-15): account for it in the architecture, do not implement it. The plan already carries it, and these are the choices that make it work.</p>
<div class="two">
<div>
<table>
<tr><th>The architecture gives</th><th>Where</th></tr>
<tr><td>A believable round</td><td>The blue lines are it: office → Main Hall → cloister → each wing → kitchen → back. A ring with loops, never a dead end</td></tr>
<tr><td>Two ways out of every room on the round</td><td>One door for people, at least one cat route: a duct, a transom, a roof, a chute</td></tr>
<tr><td>Height out of reach</td><td>Anything from 320 up: ducts, the plant gallery, cloister roofs, tall banks, rack tops</td></tr>
<tr><td>Quiet places no person enters</td><td>Roofs, the pipe crawl, the sump, the Old Kennels, the plant gallery</td></tr>
<tr><td>Broken sightlines</td><td>Kennel islands, racks, the arcade, cloister piers, glazed partitions you can be seen through but not reached through</td></tr>
<tr><td>Doors opened by routine</td><td>Every wing meets the cloister at a door a person opens on the round: a shortcut that appears without a key</td></tr>
<tr><td>A soft landing</td><td>Yellow marks: a caught cat is carried to the nearest kennel bank. Another cat can lift the latch</td></tr>
</table>
</div>
<div>
<p><b>Where it helps.</b> It gives the human half of the building a reason to exist and makes the cat half worth learning. Staff opening doors is the gentlest possible way to gate a mansion-style building: no keys, no locks, just a person doing their job. Being carried back to a kennel and let out by a friend is a ready-made co-operative moment, and it makes the yellow marks places you remember.</p>
<p><b>Where it pulls against us.</b> Your own rules say no pressure, and the freedom to mess around. Anything that patrols and catches is pressure, so it has to play as hide-and-seek with a slow, distractible grown-up, never as a chase. The cat's movement is not ready to be tested under pressure: it cannot crouch or hop low, and ledge grabs still miss, which is funny when nothing is at stake and unfair when someone is reaching for you. It is also the largest system we would have taken on: people who walk three floors, open doors and do it in step for two players.</p>
<p><b>What I would do.</b> Build the architecture for it, which costs nothing extra. When the first wings exist, try one employee on a fixed round who opens doors, tidies what cats knock over and reacts, but cannot catch. If that alone makes the building feel alive, catching is an option on top, not a foundation.</p>
</div>
</div>

<h2>Decided on 2026-12-15</h2>
<ul>
<li><b>The premise is approved:</b> an old civic building expanded over different decades, with a distinct architectural identity for each wing.</li>
<li><b>The size is approved:</b> 40 × 28 modules, about 90 × 63 m in the game; ground floor, upper floor, basement and rooftops; about forty named spaces.</li>
<li><b>The Garden and the Main Hall</b> are the central landmarks.</li>
<li><b>The Old Kennels</b> are the major hidden area; smaller secrets and discoveries are to be added as each section is designed.</li>
<li><b>The rooftop</b> is the proposed ending of the chapter.</li>
<li><b>Seven construction sections,</b> built and validated one at a time. Next: section 1, the cat holding block and its plant gallery.</li>
<li><b>Every required progression interaction stays solvable solo;</b> multiplayer remains fundamental. No timers, no scores.</li>
<li><b>Shelter staff</b> remain exploratory: allowed for in the architecture, not implemented.</li>
</ul>
</main></body></html>
"""
G_NOTE = "The cloister ring around the Garden joins every wing. The cat hall, where you start, is the far west. People reach the service side only through the clinic's back passage; cats go over the dog runs."
U_NOTE = "Two upper human areas that do not join: the Main Hall gallery and offices in the south, the clinic and cat ward in the north. Only the cloister roofs link them, and only a cat can walk those."
R_NOTE = "From the holding hall's roof ventilators you look down on your own kennel; from the Lantern, on the Main Hall. The Main Hall roof is an island: seen from the clinic roof across the Garden long before it is reached."
B_NOTE = "Pipe tunnels under the cloister join the wings below ground. The Old Kennels are not on any human route. The sump under the fountain looks up into the Garden through a grate."
page = (PAGE.replace("DEFS", DEFS).replace("GROUND", plan("G", "Ground floor", GROUND, G_NOTE)).replace("UPPER", plan("U", "Upper floor", UPPER, U_NOTE))
        .replace("ROOFPLAN", plan("R", "Roofs", ROOF, R_NOTE)).replace("BASEMENT", plan("B", "Basement", BASE, B_NOTE)).replace("STACK", stack()).replace("ORDER", order()))
with open(OUT, "w", encoding="utf-8", newline="\n") as fh:
    fh.write(page)
print("OK", OUT, len(page))
