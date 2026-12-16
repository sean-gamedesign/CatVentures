"""Take-off sweeps: how often does the wall cling take a jump that should have ended in a ledge grab?
Usage: cling_report.py <file pattern> [<file pattern> ...]   - one column per run. Writes cling_summary.json."""
import glob, json, math, os, sys
from collections import defaultdict, OrderedDict

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
DIR = os.path.join(ROOT, "Saved", "Pound", "Scripted")          # where pound_scripted.py writes its result files
OUT = os.path.join(DIR, "_analysis")                             # summaries land here (git-ignored, like the results)
os.makedirs(OUT, exist_ok=True)
G = 980.0


def classify(tr):
    s, note, T = tr["spec"], tr["spec"]["note"], tr["track"]
    lip, face = float(note["lip"]), float(note["face"])
    sgn = 1.0 if math.sin(math.radians(s["yaw"])) > 0 else -1.0
    feet_end = tr["end"][2] - 24.2
    on_top = abs(feet_end - lip) < 7.0
    gi = next((i for i, r in enumerate(T) if r[5] == 1), None)
    ci = next((i for i, r in enumerate(T) if len(r) > 7 and r[7] == 1), None)
    info = {}
    if ci is not None and (gi is None or ci < gi):
        r = T[ci]
        info = {"out": sgn * (face - r[2]), "feet": r[3] - 22.0, "vz": r[4], "t": r[0] - tr["tj"]}   # "feet" = the capsule bottom, as the grab measures
        info["lip_above"] = lip - info["feet"]
    if gi is not None and on_top:
        return ("grab after a cling" if info else "grab"), info
    if on_top:                                   # got there without a grab (jumped or stepped onto it), cling blip or not
        return "landed on it", {}
    if info:
        # the cling caught it. Was a ledge grab still on the cards at that moment?
        la, vz = info["lip_above"], info["vz"]
        if 25.0 <= la <= 70.0:
            why = "ledge was in reach"
        elif la > 70.0 and vz > 50.0:
            why = "still rising toward it"
        else:
            why = "ledge out of reach by then"
        return "cling, no grab (%s)" % why, info
    if on_top:
        return "landed on it", info
    return "no cling, no grab", info


runs = OrderedDict()
for pat in sys.argv[1:]:
    f = sorted(glob.glob(os.path.join(DIR, pat)))[-1]
    D = json.load(open(f, encoding="utf-8"))
    tag = os.path.basename(f).split("_", 1)[1].replace(".json", "")
    runs[tag] = D
    print("%-22s %s | ticks/s %s | knobs %s (were %s) | error %s" % (tag, os.path.basename(f), D["ticks_per_s"], D.get("knobs"), D.get("knobs_were"), D["error"]))

summary = {"runs": {}, "sets": []}
sets = []
for tr in next(iter(runs.values()))["trials"]:
    st = tr["spec"]["note"]["set"]
    if st not in sets:
        sets.append(st)
tot = {tag: defaultdict(int) for tag in runs}
print()
for st in sets:
    print(st)
    row = {"set": st, "runs": {}}
    for tag, D in runs.items():
        c = defaultdict(int)
        detail = []
        for tr in D["trials"]:
            if tr["spec"]["note"]["set"] != st:
                continue
            o, info = classify(tr)
            c[o] += 1
            tot[tag][o] += 1
            tot[tag]["n"] += 1
            if o.startswith("cling"):
                detail.append("take-off %.1f: caught %.1f out, feet %.0f, lip %.0f above, vz %+.0f" % (tr["spec"]["note"]["out"], info["out"], info["feet"], info["lip_above"], info["vz"]))
        n = sum(c.values())
        row["runs"][tag] = dict(c)
        print("   %-22s %s" % (tag, ", ".join("%s %d" % (k, v) for k, v in sorted(c.items()))))
        for d in detail:
            print("        " + d)
    summary["sets"].append(row)
print("\nTOTALS")
for tag in runs:
    t = tot[tag]
    grabs = t["grab"] + t["grab after a cling"] + t["landed on it"]
    stolen = t["cling, no grab (ledge was in reach)"] + t["cling, no grab (still rising toward it)"]
    late = t["cling, no grab (ledge out of reach by then)"]
    print("   %-22s on the ledge %d/%d | cling took a jump that could still have grabbed: %d | cling after the ledge was out of reach: %d | neither: %d" % (
        tag, grabs, t["n"], stolen, late, t["no cling, no grab"]))
    summary["runs"][tag] = {"n": t["n"], "on": grabs, "stolen": stolen, "late": late, "neither": t["no cling, no grab"], "after_cling": t["grab after a cling"],
                            "ticks": runs[tag]["ticks_per_s"], "knobs": runs[tag].get("knobs")}
json.dump(summary, open(os.path.join(OUT, "cling_summary.json"), "w"))
