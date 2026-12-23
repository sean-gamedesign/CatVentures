# The gait trials (they need Tools/Pound/unreal/cat_feel.py run first). gait_look("name", gait=1): one measured run and films from the side and the
# player's camera. cat.Gait is always set by name: a console value stays set for the whole editor session.
def gait_trials():
    S = [(0.0, 99.0)]
    return [ft("walk", [(2.6, (0, .375))], start=(0, -600)), ft("trot", [(2.6, (0, 1))], start=(0, -600)),
            ft("sprint", [(2.8, (0, 1))], sprint=S, start=(0, -1300)), ft("trot_corner", [(1.2, (0, 1)), (2.4, (1, 0))]),
            ft("trot_stop", [(1.4, (0, 1))], tail=0.9), ft("stick60", [(2.4, (0, .6))]),
            ft("change", [(1.0, (0, .375)), (2.2, (0, 1)), (3.6, (0, 1)), (4.6, (0, 1)), (5.2, None)], sprint=[(2.2, 3.6)], start=(0, -1300))]



def gait_long(who="host", x=-300):
    """A steady trot into and out of two turns, and the walk's and the sprint's own changes of pace."""
    return [ft("trot_long", [(3.0, (0, 1)), (4.2, (1, 0)), (6.2, (0, 1)), (7.4, (-1, 0)), (8.8, (0, 1))], start=(x, -1100), who=who),
            ft("walk_change", [(1.8, (0, .375)), (3.2, (0, 1)), (5.0, (0, .375)), (5.6, None)], start=(x, -1000), who=who),
            ft("sprint_change", [(1.0, (0, 1)), (3.0, (0, 1)), (4.2, (0, 1)), (4.8, None)], sprint=[(1.0, 3.0)], start=(x, -1300), who=who)]


def gait_jobs(name, gait=1, films=("trot", "sprint"), views=("side", "game"), measure=True):
    T = gait_trials()
    F = [t for t in T if t["name"] in films]
    cv = {"cat.Feel": 1, "cat.Gait": gait}
    J = [dict(trials=T, name=name, speed=4, cvars=cv)] if measure else []
    V = {"side": dict(every=1, view=(-230, 0, 42), size=(960, 540), fov=34), "game": dict(every=2, view="game", size=(960, 540)),
         "rear": dict(every=1, view=(0, -200, 95), size=(960, 540), fov=30)}
    return J + [dict(trials=F, name=name + "_" + v, film=V[v], cvars=cv) for v in views]


def gait_stops(x=0):
    """Sprint releases at eight moments of the stride (0.42 s), an immediate restart, a reversal out of the stop, a trot stop, and small taps."""
    S = [(0.0, 99.0)]
    T = [ft("rel_%d" % i, [(1.8 + i * 0.0525, (0, 1))], sprint=S, start=(x, -1300), tail=1.0) for i in range(8)]
    T += [ft("restart", [(1.8, (0, 1)), (1.95, None), (3.0, (0, 1))], sprint=S, start=(x, -1300)),
          ft("rel_reverse", [(1.8, (0, 1)), (1.95, None), (3.0, (0, -1))], sprint=S, start=(x, -1300)),
          ft("tap_fwd", [(0.05, (0, 1))], tail=1.0), ft("tap_fwd2", [(0.1, (0, 1))], tail=1.0),
          ft("taps_fwd", [(0.05, (0, 1)), (0.4, None), (0.45, (0, 1)), (0.8, None), (0.85, (0, 1)), (1.05, None), (1.1, (0, 1))], tail=1.0),
          ft("taps_step", [(0.1, (0, 1)), (0.45, None), (0.55, (0, 1)), (0.9, None), (1.05, (0, 1)), (1.3, None), (1.4, (0, 1))], tail=1.0)]
    return T
