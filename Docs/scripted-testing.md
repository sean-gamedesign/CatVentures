# Scripted play testing

**MUST READ before running or changing `Tools/Pound/unreal/pound_scripted.py`, `pound_trials.py` or `Tools/Pound/analysis/`.** Owner of: how the cat is driven and filmed by script, the trial sets, the traps, and the results on record (2026-12-15 and 2026-12-16).

## What it is, and what it is not

Editor Python injects real input into a play session every frame (the same path a key takes), records the cat's position, grab state, head and paws, and can film it. It answers **mechanical** questions — does a grab fire here, does the cat end up inside X, did a change alter the path — and gives before / after comparisons.

It does not judge feel, look or camera. Those stay with Sean at the keyboard (`Docs/tooling.md`, PIE workflow).

**Standing rulings (Sean, 2026-12-15):** keep it, extend it only when a task needs it, no testing framework. **Expanding automated movement testing is parked** (`Docs/pound-environment.md` §11): use what exists for a focused check of a change, sized to that change.

## Running a set

```python
import unreal
exec(open(r"C:\Projects\CatVentures\Tools\Pound\unreal\pound_scripted.py").read())
exec(open(r"C:\Projects\CatVentures\Tools\Pound\unreal\pound_trials.py").read())
run(doors(), name="doors")          # starts a play session and returns at once
```

- Build the trial list **before** `run` (it reads rig positions from the open map by actor label; that is refused during play).
- Wait for `Saved/Pound/Scripted/_done.flag` (it appears when the last trial ends), then `finish()` in a **later** call; start the next run in another call. `stop()` gives up early. `status()` reports progress and ticks per second.
- Results: `Saved/Pound/Scripted/<stamp>_<name>.json` — per trial the spec, where it ended, whether a grab or cling fired, and a per-frame track `t, x, y, z, vz, grabbing, grab_progress, clinging, kicking, vx, vy` (+ bones, + the other machine's copy in a 2-player run).

`trial(name, start, yaw, pre, jump, sprint, after, record, jump_after_travel, move, bones, who, jump2, steer)`: `jump` 0.04 = a tap, 0.7 = a full hold; `jump_after_travel` presses jump after a run-up of that length; `jump2=(delay, hold)` a second press (a kick off a cling); `steer` a different move input once airborne; `who="client"` drives the client's cat.

`run(trials, name, fps=None, film=None, players=1, knobs=None, map_name="Pound_KitReview")`: `fps` caps the frame rate for the session; `film` saves stills from a fixed camera (never measure on a filmed run); `players=2` plays a listen server plus one client in the editor and records each cat on both machines; `knobs={"wall_cling_reach": 45.0}` sets traversal values on that session's cats only, to try a value before anyone changes it.

**Trial sets** (`pound_trials.py`, all for `Pound_KitReview`; for `Pound_RoomKit` the trials were written in the call that ran them, with `map_name="Pound_RoomKit"` — see the second results table): `doors()` closed kennels must stay closed, open ones enterable · `grabs()` the ledge-grab set with head and paw tracks · `thin_ledges()` · `metrics()` jump lengths and crawl openings · `mp_set()` · `cling_sweep()`, `cling_steer()`, `cling_intended()` · `reach_limit()`.

**Reading results:** `Tools/Pound/analysis/` (see its README).

## Traps — each of these silently voided a run

- **Editor in the background = 3 ticks a second.** `run` switches the editor's background CPU throttle off and `finish` restores it. Check ticks per second in `status()`. Blender rendering at the same time also drags the rate down.
- **Stale input subsystem.** Subsystems of earlier play sessions linger; input sent to one goes nowhere. The tool picks the one whose world is the current game world.
- **`EditorAssetLibrary.load_asset` returns `None` during play.** Input actions are loaded with `unreal.load_object`, and each run keeps its own copies.
- **Always include cases that must succeed** (an open kennel, a solid block). They are what exposed two void runs. The tool also errors if the cat does not move in trial 1.
- **Aliasing.** A trotting cat moves exactly 2 cm a frame at 120 fps (4 at 60, 8 at 30). Take-off points a whole number of centimetres apart all meet a wall at the same point of that step — one phase measured many times. Space take-offs by an awkward number (6.37, 9.37, 15.41), and vary timings by more than a frame.
- **Score "ended on the ledge" before "a cling happened".** A one-frame cling followed by a clean landing is not a loss.
- **Filming:** Python cannot spawn into the play world, so the tool puts a scene capture in the editor map (tag `PoundTemp`) before play and uses the copy. Its PNGs carry an alpha channel that makes them look empty (flatten it), and it is far darker than the game view (exposure bias about 2.5). `cleanup()` removes the camera afterwards.
- **A/B of a code change** is possible by flipping it with Live Coding (about 25 s a compile); afterwards confirm from `git diff` that the source is exactly as approved, and remember patches die with the editor.
- Two players: the net mode cannot be read from Python; the tool checks the saved editor setting says *Play As Listen Server* and sets "number of players" to 2 for the run only.
- **A test line along a grid line runs into the pier at the node.** In the facility, walk mid-cell. Three "failed" routes of 2026-12-16 were this.
- **`run()` straight after `finish()` fails** (the play session is still closing and there is no editor world): start the next run in a later call. Do not `print` what `finish()` returns.
- **A frame-rate reading must list long frames,** not only the average: an average of 100 fps hid a 1.5 s stall every minute.

## Results on record (2026-12-15, `Pound_KitReview`, Sean's PC)

Frame caps were set on a fast PC; that is not the same as slow hardware. Two machines and network delay were never tested.

| Question | Result |
|---|---|
| Closed kennel doors (25 approaches: 0, ±25, ±45°, tap / held, pressed / run-up) | 25 of 25 stay out; 10 of 10 open approaches enter — before and after the mantle fix |
| Mantle fix, 11 scripted grabs | pressed start: body in the solid 0.48 s / 18.9 cm → 0.13 s / 6.3–6.8; head 0.19 s / 13.9 → 0.15 s / 11.1; paws 0.24 s / 8 → 0.07 s / 5.5. Start and landing points moved ≤ 0.07 cm, duration 0.87 s both |
| Thin ledges, 88 jumps per rate, before → after the fix | 30 fps 68 → 68 · 60 fps 73 → 74 · 120 fps 78 → 78. Ledges ≥ 20 thick at lip 150: 8 of 8 at every rate |
| Two players (listen server + client, one editor) | same path on both machines (≤ 3 cm apart during a grab), same end point, same overlap figures on the other machine |
| Wall cling, 78 run-up jumps at reachable ledges | reach 46: 18 lost · reach 45: 0 · reach 43: 0. Disk build with 45: 78 of 78 on the ledge |
| Cling's own jobs at 45 | plain-wall catches 8 of 8 (always at the top of the jump), kicks 2 of 2, chimney crossings 2 of 2 |
| Jump rise | tap 125 standing / 144 moving; held 234 at 30 fps, 245 at 60, 247 at 120 |
| Jump length, level / 100 drop (120 fps) | trot tap 194 / 216 · trot held 260 / 278 · sprint tap 314 / 351 · sprint held 423 / 452 |
| Crawl openings | all ten pass, down to 30 wide × 46 high |
| Highest reliable grab at 30 fps | 280: 15 of 15 · 300: about half |

Parked findings from these runs are listed in `Docs/pound-environment.md` §11 and explained in `Docs/traversal.md`.

## Telemetry files

PawPrint writes `Saved/PawPrint/<stamp>_host_*.csv` for every play session, scripted or not, and `pound_playlog.py` (install once per editor session; `Pound_KitReview` only) adds `<stamp>_pound_positions.csv` so a manual round can be placed on the map. A scripted run's PawPrint files share the timestamp of its result JSON — tell Sean which sessions were scripted.

## Results on record — `Pound_RoomKit`, batches 2 and 3 (2026-12-15, 30 fps)

Focused checks sized to each batch, with trials written ad hoc (start poses are the capsule centre, 24.2 above the surface). The raw files are `Saved/Pound/Scripted/*_batch2_route*.json` and `*_batch3_access*.json`.

| Question | Result |
|---|---|
| Low bank → duct or grille, running jump, early and at the very edge, four lanes | 8 of 8 once the bank stood a quarter grid from the duct. At its first position the edge take-off fell 2 times in 3 |
| The same from a standing start at the edge | 1 of 4: the gap (108 to the grille, 145 to the duct) wants a run |
| Along the duct, up the grille (33°), into the plant room; back out and down | 3 of 3 with the plant-room floor at 494. At 480 the cat could not walk back out over the sill |
| Along the duct over the tall bank; standing on the bend; tall bank back up onto the duct | 3 of 3 |
| Trolley: floor to the top tray | 3 of 4 (a tap jump pressed against it, or a held jump with a run; a running tap from close hit the side) |
| Trolley: into the bottom tray | 0 of 1 — every jump from beside it ends on the top tray |
| Carrier: walk in, walk out, onto the roof | 4 of 4 |
| Washer drum: in by a tap jump pressed against it, and out | 2 of 2 (a held jump lands on the washer's top instead) |
| Sink: walk underneath | 2 of 2 |
| Sink: into the basin by a held jump pressed against it, and out | 2 of 3 (a running jump from half a metre perched on the rim) |
| Laundry basket: in and out | 2 of 3 (lands on the rim first; keep walking and it drops in) |
| Open box: in | 0 of 2 (a short hop perched on the rim; a running tap cleared the whole box) |

## Results on record — `Pound_CatHolding` and `Pound_Facility` (2026-12-16, 30 fps)

Trials written in the call that ran them (`map_name=` the map), sized to one question: can the place be played as designed. Raw files in `Saved/Pound/Scripted/`; the frame-rate tour is in `Docs/pound-environment.md` §12.

| Question | Result |
|---|---|
| Section 1, 56 trials: out of each of the four start kennels; the three ways up, step by step; the duct ring and both ramps; the store's opening, the alley, under the table; what is shut stays shut | All as designed after four layout changes (`Docs/pound-environment.md` §10). Onto the table or the carrier roof 4 of 5: a jump from right under a table's edge goes nowhere |
| Ground-floor shell, 27 trials: one through each kind of opening, and the long routes across the building | All arrive. A tap jump clears the arcade's low wall and lands on the tree's ring; at the fountain it carries into the basin |
| Complete shell, 50 routes: stair A up and down; stair C four flights up and four down; stair B six flights up and two down, its roof door and yard door; the ramp up, down and down its middle; the fire escape to the dog hall's roof (z 743); ten upper-floor door routes; nine basement routes, the crawls to the sump and to the Old Kennels among them; four walks along the low roofs (all at z 518, no drop) | 50 of 50, after three test lines were moved off grid lines and one pier was taken out of the delivery bay's mouth |

The trials walk straight lines: they say nothing about feel, the camera in narrow places, or two cats.

Not scripted in `Pound_RoomKit`: dropping from the duct onto the tall bank (the landing strip is 89 deep), anything with two players, the camera. After playing the furnished bay Sean reported ledge-grab problems around the sink; they are recorded in `Docs/pound-environment.md` §11 and deliberately not investigated.

## The Lockdown check — `pound_lockdown_check.py` (2026-12-17, `Pound_Facility`)

A focused check of one encounter (`Docs/pound-environment.md` §13), not a trial set. It plays the map with one cat, or with a listen server and a client, drives the cats through the encounter with real input (walk, mouth grab), and at the end of every step writes down what each machine sees: the load on the scale, the gate's height, the leaf, the ram's rod, the deck, the lamps of the three indicators, where the two boxes are, and how many of the 212 loose props have moved.

```python
import unreal; exec(open(r"C:\Projects\CatVentures\Tools\Pound\unreal\pound_lockdown_check.py").read())
check(players=1)      # or 2. Starts play and returns at once
# wait for Saved/Pound/Scripted/_lockdown_done.flag, then in a LATER call:
check_finish()        # stops play, writes Saved/Pound/Scripted/<stamp>_lockdown_<n>p.json
```

- **One cat:** 34 steps, about 70 s. It also takes stills **from the play camera** into `Saved/Pound/Lockdown/play_*.png`, among them the `view_*` set the indicators' height was judged from: the approach shut and open, the locked aisle gate, the scale, the corridor twice. **Two players:** 22 steps, no stills.
- Two players need *Play → Net Mode → Play As Listen Server* set beforehand; the script asserts it.
- **Traps.** `AutomationLibrary.take_high_res_screenshot` ticks the engine from inside the call, which re-enters the tick callback that drives the run: a `busy` flag turns the nested calls away. A still is drawn a frame or two after it is asked for, so every still step is followed by a short hold. The play camera is pulled in close wherever furniture or a wall stands behind the cat (round the pad, in the corridor): a picture that must show one particular thing is better staged in the editor. A dragged box trails about 113 behind the cat, so a carry step ends when the *box* is over the deck (`until=`), not the cat.
- **A two-player run is not repeatable step for step.** The client's dragged box sometimes hangs back (the parked prop-sync issue), which changes how the rest of that run goes. What the check is for still holds: the two machines are compared at every step.
- Results on record: `Docs/pound-environment.md` §13 → *Checks on record*.

## The lockdown states check — `pound_lockstates_check.py` (2026-12-21, `Pound_Facility`)

Rewritten the same day for the catch and the counterweight (`Docs/pound-environment.md` §13); the first version, for the retired everyone-outside rule, is in `d978816`. It drives the cats, records every machine in every frame, and judges each step: the room's state, the hatch, the lamps, the hold time, and the counterweight's place on every machine.

```python
import unreal; exec(open(r"C:\Projects\CatVentures\Tools\Pound\unreal\pound_lockstates_check.py").read())
states_check("solo")         # or "multi", "ram", "mech", "rush" (these four need Play As Listen Server)
# wait for Saved/Pound/Scripted/_lockstates_done.flag, then in a LATER call:
states_finish()              # stops play, writes Saved/Pound/Scripted/<stamp>_catch_<suite>.json
```

- **`solo`** (19 steps): partial loads, pulses too short to count, a stalled machine, solving with the big box, the reset. **`multi`** (19): solving together, disconnects, late joins before, during and after the rise. **`ram`** (18): cats pushing at the part-open gate. **`mech`** (9): the counterweight's mast. **`rush`** (10): how soon a cat can be out.
- **A test must be able to fail.** The first stall step passed with the fix or without it: its stall was too short to finish the hold either way. Work out what the old code would have done with the step's numbers.
- **Trap: a standalone world says it is a server.** After a disconnect the client's world is the menu map, which runs standalone, so `is_server` cannot tell it from the host. The client's world is the play world that is not the host's.
- **Trap: a joiner's first frames show the map's defaults** until the actors have replicated. Measure how long that lasts; do not judge the first frame.
- **Trap: Lumen takes several seconds to settle** after a big light change. Wait about 8 s before a still.

## The integrated pass - `pound_opening_check.py` (2026-12-21, `Pound_Facility`)

Shares `pound_session.py`: a check is a generator, `session(...)` runs it in play, and it leaves a table in `Saved/Pound/Scripted/<name>.json` and a flag `_<name>.flag`. `session_stop()` goes in a LATER call.

```python
import unreal; exec(open(r"C:\Projects\CatVentures\Tools\Pound\unreal\pound_opening_check.py").read(), globals())
whole(1)                     # or 2, 4: from a shut kennel to the cleared hatch, out and back, with real input
opening_mp()                 # four players; some leave and come back at each stage. Then opening_mp_report()
kennels()                    # nobody gets out of a shut kennel; outside=True, style=0|1: nor in. open_control=True: the control
swing()                      # the release with a cat leaning on the bars and one in a door's way
tools()                      # commands, swat, carry, weigh, a late join, sending props home
last()                       # a bowl lost out of the world; the frames of a puzzle reset
routes()                     # floor routes with every door open
stills(folder, ...); clip("release"|"beacons"|"clear"|"winddown"|"highlight"); film_opening()
cam_remove(); auto(-1)       # ALWAYS last: the checks place a camera in the saved map and hold cat.Opening.Auto
```

Others: `pound_highlight_check.py` (is the lit object the one taken), `pound_perfcheck.py` (`perf(tag)`, `perf_moves()`), `pound_smallprops_check.py`. The older checks need `cat.Opening.Auto 0`.

- **A check that finds nothing needs a control.** "Nobody got into a shut kennel" was also true of open ones: the approach jumped over them. With a proper approach the open ones let 29 of 31 in.
- **Trap: a climb in progress undoes a teleport.** The next try then starts where the last one ended. Wait 0.45 s before placing the cat.
- **Trap: a route traced in the editor ignores what play has moved,** such as open doors. Trace it in the play world (`floor_path`).
- **Trap: `csvprofile` asked for as the last capture closes is lost.** Leave 2 s between captures.
- **Trap: a prop left alone for some 15 s is asleep,** and behaves differently from one just touched. Test both.

## The exposure check - `pound_exposure_check.py` (2026-12-21, `Pound_Facility`)

**It sees only faults of the exposure volumes:** it turns the camera, not the cat, and compares each view with itself. The highlight has its own check, next section. Does the picture's brightness depend on where the camera is? Each view is photographed twice in one session: as the map is, and with no exposure volume reaching past its walls (play world only). Same view, same light, so the difference IS the exposure.

```python
import unreal; exec(open(r"C:\Projects\CatVentures\Tools\Pound\unreal\pound_exposure_check.py").read(), globals())
expo("tag", "orbits")        # a still cat, its camera going round it, at four places. "lines": straight moves. "hold": does it settle?
expo_walk("tag")             # the three-second clearing, then a walk out through the hatch and back
cam_remove(); auto(-1)       # last, as always
```

Then `python Tools/Pound/unreal/pound_exposure_read.py tag`. Flag: `_expo.flag`.

- **`nan` for the gallery views is right:** the camera is inside a wall there and the picture is black. Judge those by the EV column.
- **Trap: a wait that looks for "any recent flag" finds the last check's.** Wait for the check's own name.
- **`along_the_front` (suite `mech`) can fail on time:** once in three runs the cat stood 1.1 s after the jump of the step before, then ran the same route at the same speed and was cut off. Run it again before believing it.

## The highlight's light check - `pound_highlight_light_check.py` (2026-12-22, `Pound_Facility`)

Does lighting an object change the room? The camera stands still and the **cat** turns, as Sean found it. Run it after any change to `PP_GrabHighlight`, the highlight component or the exposure.

```python
import unreal; exec(open(r"C:\Projects\CatVentures\Tools\Pound\unreal\pound_highlight_light_check.py").read(), globals()); auto(0)
hll("tag", "turn")                                     # the cat's full turn, line off and on, in all four states (about 60 s)
hll("tag", "switch", ("Operational", "PowerFailure"))  # each fade in slow motion, one object to the next, fast hopping (40 s)
hll("tag", "switch", ("Lockdown", "Cleared"))
hll("tag", "read")                                     # the line in shade and in sun: look at these pictures (50 s)
hll("tag", "clear")                                    # the three-second clearing with something lit and without (35 s)
session_stop()                                         # in a later call, after each; the flag is _hll_<tag>_<what>[_<initials>].flag
auto(-1)                                               # last, as always
```

Then `python Tools/Pound/unreal/pound_highlight_light_read.py tag`: "all ok", or the rows that fail. Pictures: `Saved/Pound/HighlightLight/`. Limits: 0.03 stops over the room, 0.12 in any one part, 0.06 on the clearing.

- **It can fail:** on the material as it was, every row with something lit failed, at 0.25 to 1.0 stops, but one (a towel in shade just after the clearing, 0.00, taken while the light was still settling).
- **Trap: `take_high_res_screenshot` is not the frame on screen;** it draws the view again at another size. This check uses `shot`, which is.
- **Trap: bounced light settles for up to 10 s** after a power cut or a clearing. Take the pair of pictures one straight after the other, or wait.
- **Trap: a cat put down beside a box nudges it.** In the switching test only the still part of the picture is judged tile by tile.
- **Trap: `cam_place()` puts a camera in the editor's map, and the next Python call saves the map with it** (the `lines` exposure check and `clip()` use it; this check does not). Afterwards run `cam_remove()` and look at `git status`; to get the exact file back, load another map, restore the file, load it again.
