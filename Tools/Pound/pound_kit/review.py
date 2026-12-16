"""Review-map apparatus: things that exist to be measured against, not to dress a room."""
import bmesh

from . import prims as P

FIGURE_H = 350.0          # a 1.75 m person at the 2x world scale


def build_scale_figure(coll, mats, name="SM_Pound_ScaleFigure"):
    """A plain turned figure the height of a person. Origin = between the feet. No collision."""
    bm = bmesh.new()
    prof = [(0, 0), (30, 0), (32, 3), (30, 8), (22, 36), (18, 150), (21, 196), (34, 250), (41, 276),
            (40, 286), (33, 296), (16, 302), (10.5, 305), (10.5, 310), (15, 313), (19, 320), (20.5, 329),
            (19, 338), (14, 345.5), (7, 349.3), (0, FIGURE_H)]       # shoulders 82 across, head 41 x 45
    P.lathe(bm, prof, steps=24)
    return P.to_object(bm, name, mats, coll, bevel=None, sharp_deg=40.0)
