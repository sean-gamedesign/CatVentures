# pound_perfcheck.py: frame costs at fixed places in Cat Holding, in each state, in the editor.  (2026-12-21)
#   exec(open(".../pound_perfcheck.py").read(), globals()); perf("before")     # ~75 s; flag _perf.flag
#   later call: session_stop(); perf_report("before")
# Editor numbers: compare them with each other only. The packaged figures are in Docs/pound-environment.md section 12.
import glob
import shutil
import statistics

exec(open(r"C:\Projects\CatVentures\Tools\Pound\unreal\pound_session.py").read(), globals())
PERF = r"C:\Projects\CatVentures\Saved\Pound\CatHoldingPass\Perf"
CSVS = r"C:\Projects\CatVentures\Saved\Profiling\CSV"
PERF_VIEWS = {"hall_in": (620.0, 2960.0, -45.0, -8.0), "gate": (1012.0, 2700.0, 90.0, -8.0), "aisle": (1690.0, 3000.0, -100.0, -8.0), "corridor": (640.0, 3265.0, 0.0, -8.0)}
PERF_COLS = ("FrameTime", "GameThreadTime", "RenderThreadTime", "GPUTime", "GPU/ShadowDepths", "GPU/ShadowProjection", "GPU/Lights", "GPU/LumenScreenProbeGather", "RHI/DrawCalls", "GPUMem/LocalUsedMB")


def perf(tag, states=("Operational", "Lockdown", "Cleared"), frames=240):
    def g(sw, cast):
        c, out = cast["host"], {}
        os.makedirs(PERF, exist_ok=True)
        for p in _GS.get_all_actors_of_class(sw, unreal.CatScalePlate):
            p.set_editor_property("cat_weight", 0.2)
        cmd(sw, "t.MaxFPS 0", c["pc"])
        cmd(sw, "r.VSync 0", c["pc"])
        for s in states:
            cmd(sw, "cat.Lockdown.Set CatHolding " + s, c["pc"])
            cmd(sw, "cat.Lockdown.Set CatCorridor " + ("Lockdown" if s == "Cleared" else s), c["pc"])
            yield from wait(sw, 4.0)
            for v, (x, y, yaw, pitch) in PERF_VIEWS.items():
                put(c, x, y, 26.0, yaw, pitch)
                yield from wait(sw, 1.3)
                had = set(glob.glob(CSVS + r"\*.csv"))
                cmd(sw, "csvprofile frames=%d" % frames, c["pc"])
                t = time.time()
                while time.time() - t < 12.0:
                    yield
                    new = [f for f in set(glob.glob(CSVS + r"\*.csv")) - had if os.path.getsize(f) > 1000]
                    if new and time.time() - os.path.getmtime(new[0]) > 0.4:
                        out["%s_%s" % (s, v)] = new[0]
                        break
        cmd(sw, "t.MaxFPS 120", c["pc"])
        with open(os.path.join(PERF, tag + ".json"), "w", encoding="utf-8") as fh:
            json.dump(out, fh, indent=1)
    session(g, 1, "perf")


def perf_read(path):
    import csv
    rows = list(csv.reader(open(path, encoding="utf-8", errors="replace")))
    head, out = rows[0], {}
    body = [r for r in rows[1:] if len(r) >= len(head) - 3 and not r[0].startswith("[")]
    for c in PERF_COLS:
        if c in head:
            k = head.index(c)
            v = []
            for r in body:
                try:
                    v.append(float(r[k]))
                except (ValueError, IndexError):
                    pass
            if v:
                out[c] = round(statistics.median(v), 2)
                if c == "FrameTime":
                    out["worst"] = round(max(v), 1)
    return out, head


def perf_report(tag):
    files = json.load(open(os.path.join(PERF, tag + ".json"), encoding="utf-8"))
    table = {}
    for k, f in files.items():
        table[k], head = perf_read(f)
        print("%-24s %s" % (k, table[k]))
    with open(os.path.join(PERF, tag + "_table.json"), "w", encoding="utf-8") as fh:
        json.dump(table, fh, indent=1)
    return head


def perf_moves(tag="moves"):
    """Frame spikes while something happens: 420 frames from just before each event. And which of our actors tick."""
    def g(sw, cast):
        c, out, ticks = cast["host"], {}, {}
        os.makedirs(PERF, exist_ok=True)
        for p in _GS.get_all_actors_of_class(sw, unreal.CatScalePlate):
            p.set_editor_property("cat_weight", 0.2)
        cmd(sw, "t.MaxFPS 0", c["pc"])
        cmd(sw, "cat.Kennels.Reset", c["pc"])
        put(c, 620.0, 2960.0, 26.0, -45.0, -8.0)
        cmd(sw, "cat.Lockdown.Set CatHolding Operational", c["pc"])
        cmd(sw, "cat.Lockdown.Set CatCorridor Operational", c["pc"])
        yield from wait(sw, 5.0)
        for name, texts in (("nothing", ()), ("power_cut", ("cat.Lockdown.Set CatHolding PowerFailure", "cat.Lockdown.Set CatCorridor PowerFailure")),
                            ("emergency", ("cat.Lockdown.Set CatHolding Lockdown", "cat.Lockdown.Set CatCorridor Lockdown")), ("release", ("cat.Kennels.Release",)),
                            ("clear", ("cat.Lockdown.Clear CatHolding",)), ("puzzle_reset", ("cat.Puzzle.Reset",))):
            yield from wait(sw, 2.0)                              # a capture asked for as the last one closes is lost
            had = set(glob.glob(CSVS + r"\*.csv"))
            cmd(sw, "csvprofile frames=420", c["pc"])
            yield from wait(sw, 0.5)
            for x in texts:
                cmd(sw, x, c["pc"])
            t = time.time()
            while time.time() - t < 14.0:
                yield
                new = [f for f in set(glob.glob(CSVS + r"\*.csv")) - had if os.path.getsize(f) > 1000]
                if new and time.time() - os.path.getmtime(new[0]) > 0.4:
                    out[name] = new[0]
                    break
            n = {}
            for a in _GS.get_all_actors_of_class(sw, unreal.Actor):
                k = a.get_class().get_name()
                if k.startswith("Cat") and a.is_actor_tick_enabled():
                    n[k] = n.get(k, 0) + 1
            ticks[name] = n
        cmd(sw, "t.MaxFPS 120", c["pc"])
        with open(os.path.join(PERF, tag + ".json"), "w", encoding="utf-8") as fh:
            json.dump(out, fh, indent=1)
        save("perf_ticks", ticks)
    session(g, 1, "perf")


def perf_moves_report(tag="moves"):
    import csv
    for n, path in json.load(open(os.path.join(PERF, tag + ".json"), encoding="utf-8")).items():
        with open(path, encoding="utf-8", errors="ignore") as fh:
            rows = list(csv.reader(fh))
        h, ft = rows[0], []
        i = [h.index(k) for k in ("FrameTime", "GameThreadTime", "RenderThreadTime", "GPUTime")]
        for r in rows[1:]:
            try:
                ft.append([float(r[k]) for k in i])
            except (ValueError, IndexError):
                pass
        ft = ft[3:]
        f = sorted(x[0] for x in ft)
        w = max(range(len(ft)), key=lambda k: ft[k][0])
        print(n.ljust(13), "frames", len(f), "median %.1f  99%% %.1f  worst %.1f (game %.1f render %.1f gpu %.1f, frame %d)  over 16.7 ms: %d" % (
            statistics.median(f), f[int(len(f) * .99)], f[-1], ft[w][1], ft[w][2], ft[w][3], w, sum(1 for x in f if x > 16.7)))
    print(json.load(open(os.path.join(SCRIPTED, "perf_ticks.json"), encoding="utf-8")))
