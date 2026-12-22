# pound_loose.py: one Geometry Collection per loose prop, built from its kit mesh.  (2026-12-17)
#
# A prop a cat can move in multiplayer has to be a Geometry Collection: the server-authoritative prop sync, the smooth
# client carry and the bump-push all work on those and on nothing else (Docs/match-destruction.md, "Intact props are
# server-authoritative"). This script makes /Game/Pound/Loose/GC_Pound_<Thing> from /Game/Pound/Meshes/SM_Pound_<Thing>
# for every key in Tools/Pound/loose_props.py: ONE unfractured piece with the kit mesh's geometry, materials and
# authored box collision, and the mass from that table. Run it again after a kit mesh or a mass changes: it rebuilds
# each collection in place, so placed props keep their reference.
#
#   import unreal; exec(open(r"C:\Projects\CatVentures\Tools\Pound\unreal\pound_loose.py").read())
#
# The building is done by UCatPoundEditorLibrary::BuildLooseCollection (C++, editor only), because the engine's own
# Geometry Collection factory ends in a "Choose Dataflow Setup" dialog that a script cannot answer.

import json
import os

import unreal

EAL = unreal.EditorAssetLibrary
PROJECT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())
TOOLS = os.path.join(PROJECT, "Tools", "Pound")

_loose = {}
with open(os.path.join(TOOLS, "loose_props.py"), "r", encoding="utf-8") as fh:
    exec(fh.read(), _loose)
LOOSE, GC_DIR, gc_name = _loose["LOOSE"], _loose["COLLECTION_DIR"], _loose["collection_name"]

KEY2MESH = {}
for man in ("kit_manifest.json", "furniture_manifest.json"):
    with open(os.path.join(TOOLS, "manifest", man), "r", encoding="utf-8") as fh:
        for name, v in json.load(fh)["assets"].items():
            KEY2MESH.setdefault(v["key"], name)
missing = [k for k in LOOSE if k not in KEY2MESH]
assert not missing, "no kit mesh has the key(s) %s" % missing

TOOLS_ASSET = unreal.AssetToolsHelpers.get_asset_tools()
built, problems = [], []
ONLY = globals().get("POUND_LOOSE_ONLY")          # a list of keys: rebuild just those
for key, mass in sorted(LOOSE.items(), key=lambda kv: kv[1]):
    if ONLY and key not in ONLY:
        continue
    mesh_name = KEY2MESH[key]
    mesh = unreal.load_object(None, "/Game/Pound/Meshes/%s.%s" % (mesh_name, mesh_name))
    name = gc_name(mesh_name)
    path = "%s/%s" % (GC_DIR, name)
    if not mesh:
        problems.append("%s: mesh %s is not imported" % (key, mesh_name))
        continue
    gc = unreal.load_object(None, "%s.%s" % (path, name)) if EAL.does_asset_exist(path) else None
    if not gc:
        gc = TOOLS_ASSET.create_asset(name, GC_DIR, unreal.GeometryCollection, None)   # no factory: an empty collection, no dialog
        print("CREATED: %s" % path)
    if not gc or not unreal.CatPoundEditorLibrary.build_loose_collection(gc, mesh, mass):
        problems.append("%s: could not build %s" % (key, path))
        continue
    mats = [m.get_name() if m else None for m in gc.get_editor_property("materials")]
    if not EAL.save_asset(path, only_if_is_dirty=False):
        problems.append("%s: could not save %s" % (key, path))
    built.append("%-14s %-22s %5.1f kg  %.2f cats  materials %s" % (key, name, gc.get_editor_property("mass"), _loose["weight"](key), mats))
    print("MODIFIED: %s" % path)

print("\n".join(built))
REPORT = "LOOSE: %d collection(s) in %s | PROBLEMS: %s" % (len(built), GC_DIR, "; ".join(problems) or "none")
print(REPORT)
