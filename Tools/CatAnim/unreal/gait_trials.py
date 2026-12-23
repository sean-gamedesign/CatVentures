# The gait trials (they need Tools/Pound/unreal/cat_feel.py run first). gait_look("name", gait=1): one measured run and films from the side and the
# player's camera. cat.Gait is always set by name: a console value stays set for the whole editor session.
def gait_trials():
    S = [(0.0, 99.0)]
    return [ft("walk", [(2.6, (0, .375))], start=(0, -600)), ft("trot", [(2.6, (0, 1))], start=(0, -600)),
            ft("sprint", [(2.8, (0, 1))], sprint=S, start=(0, -1300)), ft("trot_corner", [(1.2, (0, 1)), (2.4, (1, 0))]),
            ft("trot_stop", [(1.4, (0, 1))], tail=0.9), ft("stick60", [(2.4, (0, .6))]),
            ft("change", [(1.0, (0, .375)), (2.2, (0, 1)), (3.6, (0, 1)), (4.6, (0, 1)), (5.2, None)], sprint=[(2.2, 3.6)], start=(0, -1300))]


def gait_jobs(name, gait=1, films=("trot", "sprint"), views=("side", "game"), measure=True):
    T = gait_trials()
    F = [t for t in T if t["name"] in films]
    cv = {"cat.Feel": 1, "cat.Gait": gait}
    J = [dict(trials=T, name=name, speed=4, cvars=cv)] if measure else []
    V = {"side": dict(every=1, view=(-230, 0, 42), size=(960, 540), fov=34), "game": dict(every=2, view="game", size=(960, 540)),
         "rear": dict(every=1, view=(0, -200, 95), size=(960, 540), fov=30)}
    return J + [dict(trials=F, name=name + "_" + v, film=V[v], cvars=cv) for v in views]
