"""The cat holding block: the plan proposed on 2026-12-15, BEFORE the facility master plan. Unreal axes: X right, Y down.

It is now section 1 of Docs/plans/pound-masterplan.html and has to be fitted to it before it is built (its exits,
the cat corridor on its south side, the observation corridor above the service rooms).

    python Docs/plans/pound-holding-block-plan.py     -> writes pound-holding-block-plan.html next to this file
"""
import math
import os

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "pound-holding-block-plan.html")
S, OX, OY = 0.5, 62.0, 46.0
X = lambda v: OX + S * v
Y = lambda v: OY + S * v
o = []


def rect(x0, y0, x1, y1, style, rx=0):
    o.append('<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" rx="%s" %s/>' % (X(x0), Y(y0), S * (x1 - x0), S * (y1 - y0), rx, style))


def text(x, y, s, cls="t", anchor="middle", dx=0.0, dy=0.0, extra=""):
    o.append('<text x="%.1f" y="%.1f" class="%s" text-anchor="%s" %s>%s</text>' % (X(x) + dx, Y(y) + dy, cls, anchor, extra, s))


def line(x0, y0, x1, y1, style):
    o.append('<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" %s/>' % (X(x0), Y(y0), X(x1), Y(y1), style))


G = 225.0
# ---- floors
rect(0, 0, 1125, 1125, 'fill="var(--zs)"')
rect(1125, 0, 1350, 1125, 'fill="var(--za)"')
rect(1350, 0, 1800, 450, 'fill="var(--zl)"')
rect(1350, 450, 1800, 900, 'fill="var(--zw)"')
rect(1350, 900, 1800, 1125, 'fill="var(--zt)"')
rect(450, 1125, 675, 1350, 'fill="var(--zt)"')

# ---- the plant gallery above the service aisle
o.append('<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" fill="url(#hatch)" stroke="var(--hi)" stroke-width="1.6" stroke-dasharray="5 3"/>' % (X(1140), Y(15), S * 195, S * 1095))

# ---- walls
W = 'fill="var(--wall)"'


def wall_h(x0, x1, y, gaps=()):
    xs = [x0] + [v for g in gaps for v in g] + [x1]
    for a, b in zip(xs[0::2], xs[1::2]):
        rect(a, y - 15, b, y + 15, W)


def wall_v(y0, y1, x, gaps=()):
    ys = [y0] + [v for g in gaps for v in g] + [y1]
    for a, b in zip(ys[0::2], ys[1::2]):
        rect(x - 15, a, x + 15, b, W)


def door(c):
    return (c - 67.5, c + 67.5)


wall_h(-15, 1815, 0)
wall_v(-15, 1140, 0)
wall_h(-15, 1815, 1125, gaps=(door(562.5),))
wall_v(-15, 1140, 1800)
wall_v(225, 450, 1125)                                  # arcade: the two solid bays under the hatches
wall_v(900, 1125, 1125)
wall_v(0, 1125, 1350, gaps=(door(337.5), door(562.5), door(1012.5)))
wall_h(1350, 1800, 450, gaps=(door(1687.5),))
wall_h(1350, 1800, 900)
wall_v(1125, 1365, 450); wall_v(1125, 1365, 675); wall_h(435, 690, 1350)
rect(0, 889, 225, 911, 'fill="var(--char)"')            # the isolation nook's low wall
WIN = 'stroke="var(--glass)" stroke-width="4.5"'
for i in range(5):
    line(G * i + 24, 0, G * (i + 1) - 24, 0, WIN)
    if i != 1:
        line(0, G * i + 24, 0, G * (i + 1) - 24, WIN)
for j in (0, 2, 3):                                      # the open arcade bays
    line(1125, G * j + 24, 1125, G * (j + 1) - 24, 'stroke="var(--wall)" stroke-width="1.6" stroke-dasharray="5 4"')
nodes = ([(G * i, 0) for i in range(9)] + [(G * i, 1125) for i in range(9)] + [(0, G * j) for j in range(1, 5)] + [(1125, G * j) for j in range(1, 5)]
         + [(1350, G * j) for j in range(1, 5)] + [(1800, G * j) for j in range(1, 5)] + [(1575, 450), (1575, 900), (225, 900), (450, 1350), (675, 1350)])
for nx, ny in nodes:
    rect(nx - 22.5, ny - 22.5, nx + 22.5, ny + 22.5, 'fill="var(--col)"')

# ---- ducts: a ring closed by the plant gallery, and a spur to the window wall
ring = "M%.1f,%.1f L%.1f,%.1f A%.1f,%.1f 0 0 0 %.1f,%.1f L%.1f,%.1f" % (X(562.5), Y(337.5), X(562.5), Y(900), S * 112.5, S * 112.5, X(675), Y(1012.5), X(1110), Y(1012.5))
trunk = "M%.1f,%.1f L%.1f,%.1f" % (X(1110), Y(337.5), X(15), Y(337.5))
for d in (trunk, ring):
    o.append('<path d="%s" fill="none" stroke="var(--char)" stroke-width="%.1f"/>' % (d, S * 90 + 2.2))
for d in (trunk, ring):
    o.append('<path d="%s" fill="none" stroke="var(--steel)" stroke-width="%.1f"/>' % (d, S * 90))
for hy in (337.5, 1012.5):                              # hatches and their grille ramps
    rect(1106, hy - 56, 1144, hy + 56, 'fill="var(--yel)"')
    rect(1030, hy - 60, 1106, hy + 60, 'fill="url(#slat)" stroke="var(--char)" stroke-width="1"')

# ---- kennel banks: tiers shown by tone and number
TONE = {1: "var(--k1)", 2: "var(--k2)", 3: "var(--k3)"}


def bank(x0, y0, x1, y1, tiers, lab=True):
    rect(x0, y0, x1, y1, 'fill="%s" stroke="var(--wall)" stroke-width="1.2"' % TONE[tiers])
    if lab:
        text((x0 + x1) / 2, (y0 + y1) / 2, str(tiers), "tb", dy=4.5)


bank(28, 225, 133, 450, 3); bank(28, 450, 133, 675, 2)                         # the start bank, west wall
bank(28, 956, 133, 1068, 2)                                                    # the isolation nook
bank(225, 28, 450, 133, 2); bank(472, 28, 585, 133, 1)                         # north wall
bank(427.5, 450, 532.5, 675, 3); bank(427.5, 675, 532.5, 787.5, 1)             # the island, west row
bank(592.5, 450, 697.5, 562.5, 3); bank(592.5, 562.5, 697.5, 787.5, 2)         # the island, east row
for sy in (281, 394, 506, 619):                                                # the four start kennels
    cx, cy = X(80), Y(sy)
    star = " ".join("%.1f,%.1f" % (cx + (7.5 if i % 2 == 0 else 3.3) * math.sin(math.pi * i / 5), cy - (7.5 if i % 2 == 0 else 3.3) * math.cos(math.pi * i / 5)) for i in range(10))
    o.append('<polygon points="%s" fill="var(--yel)" stroke="var(--wall)" stroke-width=".8"/>' % star)
    o.append('<path d="M%.1f,%.1f L%.1f,%.1f" stroke="var(--mid)" stroke-width="2" marker-end="url(#am)"/>' % (X(140), Y(sy), X(215), Y(sy)))

# ---- furniture
F = 'fill="var(--card)" stroke="var(--wall)" stroke-width="1"'
NEW = 'fill="var(--card)" stroke="var(--accent)" stroke-width="2"'


def item(x0, y0, x1, y1, lab, style=F, cls="ts"):
    rect(x0, y0, x1, y1, style, rx=2)
    text((x0 + x1) / 2, (y0 + y1) / 2, lab, cls, dy=3.5)


item(20, 720, 65, 832, "", NEW); text(70, 776, "rack", "ts", anchor="start", dy=3.5)
item(720, 20, 945, 65, "", NEW); text(832, 65, "rack", "ts", dy=11); item(700, 1060, 925, 1105, "rack", NEW)
item(825, 560, 975, 635, "table", NEW)
item(860, 705, 960, 765, "trolley"); item(190, 170, 290, 230, "trolley"); item(970, 110, 1070, 170, "trolley")
item(980, 470, 1040, 560, "carrier"); item(150, 990, 210, 1080, "carrier")
item(250, 1040, 320, 1100, "boxes"); item(340, 1010, 410, 1070, "box"); item(1040, 1050, 1100, 1100, "bskt")
item(1160, 60, 1230, 130, "boxes"); item(1255, 690, 1320, 750, "sign")
item(1420, 20, 1520, 115, "W"); item(1530, 20, 1630, 115, "W"); item(1640, 20, 1740, 115, "W")
item(1400, 300, 1475, 352, "bskt"); item(1560, 250, 1710, 325, "table", NEW)
item(1730, 600, 1800 - 15, 705, "sink"); item(1380, 855, 1605, 885, "rack", NEW); item(1640, 560, 1700, 620, "bkt")
item(1400, 1075, 1625, 1110, "rack", NEW); item(1650, 940, 1770, 1010, "boxes")
item(470, 1270, 560, 1330, "boxes")

# ---- routes
HI = 'fill="none" stroke="var(--hi)" stroke-width="2.4" stroke-dasharray="7 4"'
o.append('<path d="M%.1f,%.1f L%.1f,%.1f L%.1f,%.1f A%.1f,%.1f 0 0 0 %.1f,%.1f L%.1f,%.1f L%.1f,%.1f Z" %s/>'
         % (X(1240), Y(337.5), X(562.5), Y(337.5), X(562.5), Y(900), S * 112.5, S * 112.5, X(675), Y(1012.5), X(1240), Y(1012.5), X(1240), Y(337.5), HI))
o.append('<path d="M%.1f,%.1f L%.1f,%.1f" %s/>' % (X(562.5), Y(337.5), X(40), Y(337.5), HI))
MID = 'fill="none" stroke="var(--mid)" stroke-width="2.2" stroke-dasharray="3 3"'
o.append('<path d="M%.1f,%.1f L%.1f,%.1f L%.1f,%.1f L%.1f,%.1f" %s/>' % (X(80), Y(600), X(45), Y(776), X(112), Y(900), X(80), Y(1000), MID))
o.append('<path d="M%.1f,%.1f L%.1f,%.1f L%.1f,%.1f" %s/>' % (X(480), Y(735), X(645), Y(690), X(645), Y(506), MID))
o.append('<path d="M%.1f,%.1f L%.1f,%.1f L%.1f,%.1f L%.1f,%.1f" %s/>' % (X(338), Y(80), X(528), Y(80), X(735), Y(42), X(930), Y(42), MID))
LOW = 'fill="none" stroke="var(--low)" stroke-width="2.2" stroke-dasharray="1 4" stroke-linecap="round"'
o.append('<path d="M%.1f,%.1f L%.1f,%.1f L%.1f,%.1f L%.1f,%.1f L%.1f,%.1f L%.1f,%.1f L%.1f,%.1f" %s/>'
         % (X(1240), Y(337.5), X(1450), Y(337.5), X(1687.5), Y(380), X(1687.5), Y(520), X(1450), Y(562.5), X(1240), Y(562.5), X(1240), Y(337.5), LOW))
o.append('<path d="M%.1f,%.1f L%.1f,%.1f" %s/>' % (X(562.5), Y(440), X(562.5), Y(800), LOW))
for (ux, uy) in ((512, 470), (613, 470), (118, 262)):   # ways up onto the ducts
    cx, cy = X(ux), Y(uy)
    o.append('<path d="M%.1f,%.1f l6,10 l-12,0 z" fill="var(--hi)"/>' % (cx, cy - 6))

# ---- numbered landmarks
for n, (lx, ly) in enumerate(((170, 560), (760, 640), (610, 290), (1085, 250), (1125, 620), (1575, 200), (1575, 690), (180, 930), (1700, 1075), (562, 1240)), 1):
    o.append('<circle cx="%.1f" cy="%.1f" r="10.5" fill="var(--accent)" stroke="var(--card)" stroke-width="1.6"/><text x="%.1f" y="%.1f" font-size="12.5" font-weight="700" text-anchor="middle" style="fill:#fff">%d</text>'
             % (X(lx), Y(ly), X(lx), Y(ly) + 4.4, n))

# ---- labels
text(1300, 800, "service aisle", "t", extra='transform="rotate(-90 %.1f %.1f)"' % (X(1300), Y(800)))
text(1575, 400, "LAUNDRY", "tz"); text(1575, 800, "WASH ROOM", "tz"); text(1575, 1050, "STORE", "tz", dy=-14)
text(562, 1210, "exit, shut", "ts")
text(300, 760, "CAT HOLDING HALL", "tz"); text(300, 760, "900 high, windows north and west", "ts", dy=13)
text(562, 30, "windows", "ts", dy=-22, extra='style="fill:var(--glass)"')
text(1237, 30, "plant gallery above", "ts", dy=-22, extra='style="fill:var(--hi)"')
text(690, 1180, "hall 1125 × 1125 · whole block 1800 × 1350 · grid 225", "ts", anchor="start")

svg = ('<svg viewBox="0 0 1030 760" role="img" aria-label="Top-down plan of the cat holding block">'
       '<defs><marker id="am" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="5" markerHeight="5" orient="auto"><path d="M0,0 L10,5 L0,10 z" fill="var(--mid)"/></marker>'
       '<pattern id="hatch" width="7" height="7" patternUnits="userSpaceOnUse" patternTransform="rotate(45)"><line x1="0" y1="0" x2="0" y2="7" stroke="var(--hi)" stroke-width="1" stroke-opacity=".35"/></pattern>'
       '<pattern id="slat" width="4" height="4" patternUnits="userSpaceOnUse"><rect width="4" height="4" fill="var(--steel)"/><line x1="1" y1="0" x2="1" y2="4" stroke="var(--char)" stroke-width="1.2"/></pattern></defs>'
       + "\n".join(o) + "</svg>")

PAGE = """<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>CatVentures - The Pound: Phase 3 plan, the cat holding block</title>
<style>
  :root { --bg:#faf8f4; --card:#fff; --text:#20242a; --muted:#5b636e; --line:#e3ddd2; --accent:#a8500a;
          --zs:#ece8df; --za:#e2e6ea; --zl:#f1e6d2; --zw:#dfe9e4; --zt:#e6e2ee; --wall:#2b3038; --col:#555c66; --char:#3a3f47; --steel:#9aa1aa;
          --glass:#3b8fc4; --hi:#7a3fb0; --mid:#d2640a; --low:#0d7d86; --yel:#e0ac1c; --k1:#e9e2d0; --k2:#cdbf9f; --k3:#a08e68; }
  @media (prefers-color-scheme: dark) {
    :root { --bg:#15171a; --card:#1d2024; --text:#e7e8ea; --muted:#a2a9b3; --line:#30353c; --accent:#f0b35a;
            --zs:#26282b; --za:#222a31; --zl:#322c20; --zw:#22302a; --zt:#2a2733; --wall:#c9ced6; --col:#8d949e; --char:#aab1ba; --steel:#6f7781;
            --glass:#6db6e6; --hi:#c79bf0; --mid:#f0a35a; --low:#62d0d8; --yel:#f0c84a; --k1:#5a5546; --k2:#857a5c; --k3:#b7a777; }
  }
  body { margin:0; background:var(--bg); color:var(--text); font:16px/1.55 "Segoe UI", system-ui, sans-serif; }
  main { max-width:72rem; margin:0 auto; padding:1.6rem 1.25rem 3rem; }
  h1 { font-size:1.6rem; margin:0 0 .2rem; } .sub { color:var(--muted); margin:0 0 1rem; }
  svg { width:100%; height:auto; display:block; border:1px solid var(--line); border-radius:8px; background:var(--card); }
  svg text { font-family:"Segoe UI", system-ui, sans-serif; fill:var(--text); }
  .t { font-size:12px; } .ts { font-size:9.5px; fill:var(--muted); } .tz { font-size:12.5px; font-weight:700; letter-spacing:.04em; } .tb { font-size:12px; font-weight:700; }
  .cols { display:grid; grid-template-columns:repeat(auto-fit, minmax(20rem, 1fr)); gap:.2rem 2rem; margin-top:1rem; font-size:.93rem; }
  .cols p { margin:.15rem 0; } b.n { display:inline-block; min-width:1.5rem; color:var(--accent); }
  i.k { display:inline-block; width:2.2rem; height:.7rem; vertical-align:middle; margin-right:.4rem; border:1px solid var(--line); }
</style></head><body><main>
<h1>Phase 3: the cat holding block</h1>
<p class="sub">Proposed 2026-12-15, north at the top · nothing built · now <b>section 1</b> of the facility master plan (<code>pound-masterplan.html</code>) and to be fitted to it before it is built · map <code>Pound_CatHolding</code>; <code>Pound_RoomKit</code> stays as the test map</p>
SVG
<div class="cols">
<div>
<p><b class="n">1</b> <b>Start:</b> four kennels on the second tier of the west bank, doors open, facing the room</p>
<p><b class="n">2</b> <b>The island:</b> two banks back to back, three heights, a cat alley through the middle</p>
<p><b class="n">3</b> <b>Duct junction</b> over the island: where the high routes meet</p>
<p><b class="n">4</b> <b>Two yellow hatches</b> with grille ramps into the plant gallery</p>
<p><b class="n">5</b> <b>The arcade:</b> open bays to the service aisle, clerestory windows above</p>
</div><div>
<p><b class="n">6</b> <b>Laundry:</b> three washers, shelves, a table</p>
<p><b class="n">7</b> <b>Wash room:</b> the sink, supplies; an inner door to the laundry</p>
<p><b class="n">8</b> <b>Isolation nook</b> behind a low wall you can walk along</p>
<p><b class="n">9</b> <b>Store</b> off the aisle: racks and boxes</p>
<p><b class="n">10</b> <b>Vestibule:</b> the way out of the block, shut</p>
</div><div>
<p><i class="k" style="background:var(--k1)"></i>kennel bank, 1 tier, top 127.5</p>
<p><i class="k" style="background:var(--k2)"></i>2 tiers, top 225</p>
<p><i class="k" style="background:var(--k3)"></i>3 tiers, top 322.5</p>
<p><i class="k" style="background:var(--steel)"></i>duct, top 445; plant gallery floor 494</p>
<p><i class="k" style="border:2px solid var(--accent)"></i>new piece: rack, table (and a duct tee)</p>
</div><div>
<p><span style="color:var(--hi)">▬ ▬</span> high ring: ducts and plant gallery; ▲ = a way up onto it</p>
<p><span style="color:var(--mid)">▪ ▪ ▪</span> mid level: bank tops, rack tops, the low wall</p>
<p><span style="color:var(--low)">· · ·</span> floor loops: through the rooms, through the island's alley</p>
<p><span style="color:var(--glass)">▬</span> windows · dashed wall = open arcade bay</p>
</div></div>
</main></body></html>
"""
with open(OUT, "w", encoding="utf-8", newline="\n") as fh:
    fh.write(PAGE.replace("SVG", svg))
print("OK", OUT)
