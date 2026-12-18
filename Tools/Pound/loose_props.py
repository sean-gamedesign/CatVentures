"""Which of the pound's small props are PHYSICAL, and what each one weighs.  (2026-12-17, the first Lockdown milestone)

No Unreal imports here: plain numbers, read by
    Tools/Pound/unreal/pound_loose.py       - builds one Geometry Collection per prop from its kit mesh
    Tools/Pound/unreal/pound_catholding.py  - places these furnishings as loose props instead of static meshes

THE RULE the player can learn: small things move, furniture does not. Every piece of the props kit is here, so no
two identical-looking things behave differently. Furniture (trolley, carrier, basket, washer, sink, racks, tables,
shelves, beds) stays fixed.

ONE NUMBER PER PROP: its mass in kg. The physics uses it (how hard a swat sends it, how the grab spring carries it),
and a scale reads the same number: weight in cats = mass / CAT_KG. So what looks heavier is heavier in both senses.
The numbers are game numbers, chosen so that size reads as weight; a real cat is not 100 kg.

Keys are the furnishing keys of Tools/Pound/catholding_furnish.py (the manifests' "key").
"""

CAT_KG = 100.0                                   # this much prop weighs the same as one cat on a scale

LOOSE = {
    "bottle_spray": 6.0,
    "bottle_pump": 6.0,
    "bowl": 8.0,                                 # a kennel bowl
    "bowl_wide": 10.0,
    "towel": 10.0,                               # one folded towel
    "tub_lid": 10.0,
    "sign": 15.0,                                # the wet-floor sign: light, and tall enough to prop a gate (62)
    "bowl_stack": 20.0,
    "box_open": 20.0,                            # an empty open box
    "box_small": 25.0,
    "towel_stack": 25.0,
    "bucket": 25.0,
    "tub": 30.0,
    "box": 40.0,                                 # the big closed box: the heaviest thing a cat can move
}

COLLECTION_DIR = "/Game/Pound/Loose"


def weight(key):
    """What a prop weighs on a scale, in cats."""
    return LOOSE[key] / CAT_KG


def collection_name(mesh_name):
    """SM_Pound_Box_A -> GC_Pound_Box_A."""
    assert mesh_name.startswith("SM_Pound_"), mesh_name
    return "GC_Pound_" + mesh_name[len("SM_Pound_"):]
