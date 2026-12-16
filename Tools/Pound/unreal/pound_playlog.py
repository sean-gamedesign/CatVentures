# Where was the cat?  An editor-side recorder for play rounds in Pound_KitReview.  (2026-12-15)
#
# PawPrint already records WHAT the cat did every frame (MantleReject, MantleProgress, JumpPhase, Speed)
# and writes Saved/PawPrint/<stamp>_host_channels.csv when a play session ends - but not WHERE.
# This adds the where, with no change to game code: an editor tick callback samples player 0's
# position while a play session runs in this map, and writes
#     Saved/PawPrint/<stamp>_pound_positions.csv      (Time, X, Y, Z, Vz)
# when it ends. Time is the play world's clock - the same clock PawPrint stamps its rows with -
# so the two files join on Time, and a grab (or a refusal) can be placed at a ledge.
#
#   import unreal; exec(open(r"C:\Projects\CatVentures\Tools\Pound\unreal\pound_playlog.py").read())
#   install()      # once per editor session; safe to call again
#   status()
#   uninstall()
#
# It lives in the editor session only: closing the editor removes it. It never raises out of the
# tick (a failure is stored and shown by status()), and it does nothing in any other map.

import datetime
import os

import __main__
import unreal

_MAP = "Pound_KitReview"


def install():
    st = getattr(__main__, "_pound_playlog", None)
    if st and st.get("handle") is not None:
        return "already installed: " + status()
    ues = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem)
    out_dir = os.path.join(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()), "Saved", "PawPrint")
    st = {"rows": [], "playing": False, "files": [], "error": None, "handle": None}

    def flush():
        if st["rows"]:
            os.makedirs(out_dir, exist_ok=True)
            path = os.path.join(out_dir, datetime.datetime.now().strftime("%Y%m%d-%H%M%S") + "_pound_positions.csv")
            with open(path, "w", encoding="utf-8") as fh:
                fh.write("Time,X,Y,Z,Vz\n")
                for r in st["rows"]:
                    fh.write("%.3f,%.1f,%.1f,%.1f,%.1f\n" % r)
            st["files"].append((path, len(st["rows"])))
        st["rows"] = []

    def tick(_dt):
        try:
            gw = ues.get_game_world()
            if gw is not None and gw.get_name() == _MAP:
                st["playing"] = True
                pawn = unreal.GameplayStatics.get_player_pawn(gw, 0)
                if pawn is not None:
                    loc, vel = pawn.get_actor_location(), pawn.get_velocity()
                    st["rows"].append((unreal.GameplayStatics.get_time_seconds(gw), loc.x, loc.y, loc.z, vel.z))
            elif st["playing"]:
                st["playing"] = False
                flush()
        except Exception as ex:                    # noqa: BLE001 - never raise out of an editor tick
            st["error"] = repr(ex)

    st["handle"] = unreal.register_slate_post_tick_callback(tick)
    st["flush"] = flush
    __main__._pound_playlog = st
    return "installed"


def status():
    st = getattr(__main__, "_pound_playlog", None)
    if not st:
        return "not installed"
    return "installed=%s playing=%s buffered=%d files=%s error=%s" % (
        st.get("handle") is not None, st["playing"], len(st["rows"]), st["files"], st["error"])


def uninstall():
    st = getattr(__main__, "_pound_playlog", None)
    if not st or st.get("handle") is None:
        return "not installed"
    unreal.unregister_slate_post_tick_callback(st["handle"])
    st["handle"] = None
    st["flush"]()
    return "removed: " + status()
