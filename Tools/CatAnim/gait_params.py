# The numbers of every gait clip (gait_build.py). Phases are parts of one cycle; 0 = the left hind paw lands. Degrees and cm.
# Everything given as [(phase, value), ..] is a smooth closed curve. A leg's own curves run from ITS touchdown.
import copy


def clip(**k):
    k["body"].setdefault("turn", dict(hip_roll=4, chest_roll=8, hip_yaw=-3, chest_yaw=9, lean_in=1.6, sink=0.9, head_yaw=20, head_roll=4))
    k["body"].setdefault("head_line", 0.0)
    return k


TROT = clip(
    speed=240.0, T=0.385, carriage="Trot_F",
    fore=dict(td={"L": 0.5, "R": 0.0}, duty=0.33, ahead=-0.13, under=0.0, track=3.6, swing_out=0.8,
              heel=0.55, push=38, flare=10, toe=2.7, follow=0.26, retract=0.16, lift=5.2, lift_shape=(1.0, 1.0),
              curl=75, curl_peak=0.36, fold=26, pastern_follow=0.35, pastern=[(0.0, -14), (0.17, 14), (0.34, 4), (0.6, 0), (0.85, -8)],
              scap=[(0.0, -27), (0.16, -4), (0.34, 24), (0.55, 10), (0.84, -26)],
              scap_lift=[(0.0, 0.0), (0.16, 1.3), (0.36, 0.2), (0.65, -0.3)]),
    hind=dict(td={"L": 0.0, "R": 0.5}, duty=0.34, ahead=-0.07, under=-1.0, track=3.6, swing_out=0.3,
              heel=0.5, push=36, flare=6, toe=3.6, follow=0.12, retract=0.22, lift=2.8, lift_shape=(1.0, 0.7),
              curl=30, curl_peak=0.26, fold=20, hock=[(0.0, 4), (0.17, 8), (0.35, -8), (0.6, 6), (0.85, 4)]),
    body=dict(hip_z=[(0.0, -1.5), (0.16, -3.2), (0.33, -1.4), (0.42, -0.6), (0.5, -1.5), (0.66, -3.2), (0.83, -1.4), (0.92, -0.6)],
              chest_z=[(0.02, -3.2), (0.18, -5.4), (0.35, -3.0), (0.44, -2.2), (0.52, -3.2), (0.68, -5.4), (0.85, -3.0), (0.94, -2.2)],
              chest_mean=-3.6, surge=0.0, flex=[(0.05, 5), (0.3, -1), (0.55, 5), (0.8, -1)],
              hip_roll=5.5, hip_roll_at=0.67, hip_yaw=6.0, hip_yaw_at=0.5, chest_roll=5.0, chest_roll_at=0.17, chest_yaw=5.0, chest_yaw_at=0.0,
              sway=0.9, sway_at=0.17, neck=0, head=0, head_calm=0.8, nod=1.5, nod_f=2, nod_at=0.2, tail_wave=7, tail_at=0.1, tail_bounce=3))


# ---- walk: four beats, left hind, left fore, right hind, right fore. Always two or three paws down, so the weight is passed
# over a straight standing leg: the body is highest as a paw stands under it, each shoulder rises as it takes the load.
WALK = clip(
    speed=90.0, T=0.60, carriage="Walk_F",
    fore=dict(td={"L": 0.24, "R": 0.74}, duty=0.58, ahead=-0.09, under=0.0, track=2.9, swing_out=0.7,
              heel=0.62, push=40, flare=8, toe=2.7, follow=0.40, retract=0.72, lift=3.6, lift_shape=(1.0, 0.58),
              curl=66, curl_peak=0.34, fold=18, pastern_follow=0.35, pastern=[(0.0, -12), (0.25, 10), (0.56, 2), (0.75, 0), (0.92, -8)],
              scap=[(0.0, -25), (0.28, -2), (0.58, 23), (0.74, 8), (0.92, -24)],
              scap_lift=[(0.0, 0.1), (0.26, 1.7), (0.52, 0.5), (0.78, -0.5)]),
    hind=dict(td={"L": 0.0, "R": 0.5}, duty=0.60, ahead=-0.08, under=-0.8, track=3.0, swing_out=0.8,
              heel=0.55, push=42, flare=4, toe=3.6, follow=0.40, retract=1.0, lift=3.2, lift_shape=(1.0, 0.5),
              curl=50, curl_peak=0.32, fold=8, hock=[(0.0, 2), (0.3, 5), (0.6, -8), (0.78, 4)]),
    body=dict(hip_z=[(0.05, -2.3), (0.30, -1.5), (0.55, -2.3), (0.80, -1.5)], chest_z=[(0.02, -2.6), (0.27, -3.5), (0.52, -2.6), (0.77, -3.5)],
              chest_mean=-3.0, surge=0.0, flex=2.0, hip_roll=5.0, hip_roll_at=0.80, hip_yaw=6.0, hip_yaw_at=0.48,
              chest_roll=3.0, chest_roll_at=0.0, chest_yaw=5.0, chest_yaw_at=0.74, sway=0.9, sway_at=0.28,
              neck=0, head=0, head_calm=0.8, nod=1.2, nod_f=2, nod_at=0.1, tail_wave=9, tail_at=0.1, tail_bounce=2))

# ---- gallop: right hind follows left hind, a long flight, right fore, left fore, a short gathered flight. The back does the
# work: rounded with the hind paws far under it, then thrown open.
GALLOP = clip(
    speed=390.0, T=0.42, carriage="Run_F",
    fore=dict(td={"L": 0.595, "R": 0.465}, duty=0.20, ahead=-0.02, under=0.0, track=2.8, swing_out=0.6,
              heel=0.5, push=48, flare=14, toe=2.7, follow=0.22, retract=0.14, lift=8.5, lift_shape=(1.0, 0.85),
              curl=88, curl_peak=0.32, fold=34, pastern_follow=0.35, pastern=[(0.0, -16), (0.10, 16), (0.20, 4), (0.5, 0), (0.88, -8)],
              scap=[(0.0, -33), (0.10, -2), (0.21, 28), (0.45, 12), (0.86, -36)], scap_lift=[(0.0, 0.0), (0.10, 1.6), (0.24, 0.0), (0.6, -0.3)]),
    hind=dict(td={"L": 0.0, "R": 0.07}, duty=0.21, ahead=-0.02, under=-1.0, track=3.6, swing_out=1.2,
              heel=0.45, push=52, flare=6, toe=3.6, follow=0.46, retract=0.16, lift=9.0, lift_shape=(1.0, 1.15),
              curl=66, curl_peak=0.40, fold=22, hock=[(0.0, 6), (0.11, 12), (0.23, -12), (0.5, 8), (0.85, 4)]),
    body=dict(hip_z=[(0.0, -4.4), (0.12, -5.0), (0.28, -2.0), (0.42, 0.6), (0.60, 1.0), (0.80, -2.2), (0.92, -3.8)],
              chest_z=[(0.0, -1.0), (0.14, 0.2), (0.30, -0.8), (0.46, -5.2), (0.60, -6.6), (0.76, -4.4), (0.88, -2.2)],
              chest_mean=-2.8, surge=[(0.0, -0.4), (0.14, 0.6), (0.29, 2.4), (0.46, 0.8), (0.75, -1.4)],
              flex=[(0.0, 26), (0.10, 18), (0.26, -16), (0.40, -21), (0.55, -4), (0.74, 18), (0.90, 30)],
              hip_roll=2.5, hip_roll_at=0.5, hip_yaw=3.0, hip_yaw_at=0.5, chest_roll=2.0, chest_roll_at=0.5, chest_yaw=3.0, chest_yaw_at=0.5,
              sway=0.3, sway_at=0.2, neck=0, head=0, head_calm=0.6, nod=2.0, nod_f=1, nod_at=0.6, tail_wave=3, tail_at=0.1, tail_bounce=8))



# ---- in between: every number, curve and footfall part of the way from one gait to the next, so a half-pressed stick or a cat
# gathering speed never blends two clips whose paws disagree.
def _at(keys, p):
    from gait_curve import periodic
    return periodic(keys, p)


def mix(a, b, w, **over):
    def two(x, y, key=""):
        if key == "td":
            return {s: (x[s] + w * ((y[s] - x[s] + 0.5) % 1.0 - 0.5)) % 1.0 for s in x}
        if isinstance(x, dict):
            return {k: two(x[k], y[k], k) for k in x}
        if key in ("hip_roll_at", "hip_yaw_at", "chest_roll_at", "chest_yaw_at", "sway_at", "nod_at", "tail_at"):
            return (x + w * ((y - x + 0.5) % 1.0 - 0.5)) % 1.0
        if isinstance(x, list) or isinstance(y, list):
            f = lambda k, p: _at(k, p) if isinstance(k, list) else k
            return [(i / 16.0, f(x, i / 16.0) * (1 - w) + f(y, i / 16.0) * w) for i in range(16)]
        if isinstance(x, tuple):
            return tuple(u * (1 - w) + v * w for u, v in zip(x, y))
        if isinstance(x, str):
            return x if w < 0.5 else y
        if key == "nod_f":
            return x if w < 0.5 else y
        return x * (1 - w) + y * w
    c = two(a, b)
    c.update(over)
    return c


def _duty(c, fore, hind):
    c["fore"]["duty"], c["hind"]["duty"] = fore, hind
    return c


CREEP = copy.deepcopy(WALK)
CREEP.update(speed=40.0, T=0.86)
for _k, _d in (("fore", 0.66), ("hind", 0.67)):
    CREEP[_k].update(duty=_d, lift=CREEP[_k]["lift"] * 0.85, push=26)
    if "scap" in CREEP[_k]:
        CREEP[_k]["scap"] = [(p, v * 0.65) for p, v in CREEP[_k]["scap"]]

CANTER = _duty(mix(TROT, GALLOP, 0.5, speed=315.0, T=0.40), 0.25, 0.27)
CANTER["fore"]["td"] = {"L": 0.54, "R": 0.735}          # the short way round from the trot's pairs to the gallop's: four beats

GALLOP["body"]["turn"] = dict(hip_roll=9, chest_roll=12, hip_yaw=-4, chest_yaw=9, lean_in=2.6, sink=1.0, head_yaw=18, head_roll=5)

CLIPS = {"Day_Creep": CREEP, "Day_Walk": WALK, "Day_Brisk": _duty(mix(WALK, TROT, 0.5, speed=160.0, T=0.47), 0.41, 0.43),
         "Day_Trot": TROT, "Day_Canter": CANTER, "Day_Gallop": GALLOP}


# ---- the steady body: the same steps, but the cat no longer slides from side to side over them. (2026-12-23)
# From behind, the trot's slide and its bend (hips and chest turned opposite ways) threw rump, shoulders and head to the same side
# together, 2.6 times a second. Now each end works about the line the cat goes, and the neck keeps the head on it.
def steady(name, trot, walk):
    t, w = copy.deepcopy(TROT), copy.deepcopy(WALK)
    t["body"].update(trot); w["body"].update(walk)
    creep = copy.deepcopy(CREEP); creep["body"].update(walk)
    canter = _duty(mix(t, GALLOP, 0.5, speed=315.0, T=0.40), 0.25, 0.27); canter["fore"]["td"] = dict(CANTER["fore"]["td"])
    new = {"Creep": creep, "Walk": w, "Brisk": _duty(mix(w, t, 0.5, speed=160.0, T=0.47), 0.41, 0.43), "Trot": t, "Canter": canter}
    CLIPS.update({name + "_" + k: v for k, v in new.items()})


# The sprint has no such slide and stays Day_Gallop. Tried and left out: the trot with its hip and chest turn cut to 4.5 and 3 (looked the
# same from behind, with less hip and shoulder in it), and half the slide (the rump still swung more than twice as far on screen).
steady("Steady", dict(sway=0.0, head_line=0.8),
       dict(sway=0.4, sway_at=0.27, hip_yaw=4.0, chest_yaw=3.0, head_line=0.85))
