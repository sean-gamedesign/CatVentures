# The Pound — environment phase

**MUST READ before building, sizing or placing anything for the pound, or before touching `Tools/Pound/`, `/Game/Pound/` or the `Pound_*` maps.** Owner of: the pound's direction and art standard, its scale and metrics, the kit inventory, the maps, the facility master plan, the phase plan and the list of deliberately parked issues. How assets are made is in `Docs/environment-pipeline.md`; how the cat is tested by script is in `Docs/scripted-testing.md`.

**Where the words come from.** Sean's rulings in this phase arrived as pasted briefs he develops with Codex. The decisions are his; the wording may not be. Text in quotation marks below is from those briefs — do not present it as something Sean typed unless it says so.

## 1. Start here (state at the end of 2026-12-15)

- **What we are building:** the animal pound the cats break out of, as **a whole explorable facility** — the complete development focus. The approved master plan is §8.
- **Branch:** `feat/pound-environment`.
- **Done:** Phase 0 (investigation), Phase 1 (the kennel benchmark), all of Phase 2 — the kit at native 1.5×, and kit batches 1 (architecture), 2 (utilities and the first high route) and 3 (furniture, equipment, props). **All three batches are visually approved by Sean.** The furnished review bay is map `Pound_RoomKit`. The facility master plan is approved as the working architectural direction.
- **Next task: Phase 3, section 1 — the cat holding block and its plant gallery,** a new map `Pound_CatHolding`. Fit the existing holding-block proposal (`Docs/plans/pound-holding-block-plan.html`) into the master plan (`Docs/plans/pound-masterplan.html`), then build the playable level from the kit. `Pound_RoomKit` stays as the development and test map. No movement work, AI, objectives or complex puzzles.
- **Needs Sean's approval:** anything in §11 (parked), any change to movement, multiplayer, engine, packaging or Steam, commits, pushes, and edits to `CLAUDE.md` or `Docs/`. Provisional dimensions and modelling decisions inside an approved scope are Claude's to make sensibly (§4); say what was chosen.
- **Working rhythm (refined by Sean on 2026-12-15):** a short investigation → **a concise chat summary** → Sean's go → build → look at every Blender and Unreal result → an illustrated HTML report **at the completed milestone**, with real renders and reference comparisons → Sean plays. No elaborate HTML proposals, diagrams or mock-ups before a build unless he asks or a significant design decision warrants them (the master plan was such a case). Read docs selectively, decide autonomously inside the approved scope, do not investigate hypothetical edge cases, hand established repetitive modelling to a cheaper model. "I want the majority of our time and token expenditure going towards building the game."

## 2. Direction for this phase

- The Japanese town setting is **parked**. **The pound is the complete development focus.**
- Multiplayer stays fundamental; **every required progression interaction must remain solvable solo.** More cats add possibilities; no timers, no scores, no unnecessary pressure; the freedom to mess around without progressing stays.
- The chaos match (meter, Shrine, scoreboard) is not the intended primary loop (`Docs/game-direction.md`).
- Guiding creative statement, adopted by Sean 2026-12-15: **"A graceful cat in a precarious world."** The emphasis is environmental complexity, exploration, verticality, curiosity and physical mischief.
- **The creative direction of 2026-12-15 (evening) combines three inspirations — for their principles, not their content; CatVentures keeps its own identity and original environments:** the interconnected, architecturally complex exploration of Resident Evil (shortcuts, discovery, seeing places before you can reach them); the relaxed multiplayer co-operation, communication and environmental puzzles of Big Walk; and the charm of an illustrated children's storybook, with major locations perhaps presented as chapters. **The storybook presentation is exploratory.** Details: `Docs/game-direction.md` §9.
- **The pound should have enough depth and ambition to carry an entire adventure by itself. Whether it becomes the whole game is undecided.**
- **Why this phase exists — the Top Shelf lesson.** The `Proto_TopShelf` experiment (2026-12-15) was played: climbing was fun and knocking things over was fun, but the visuals were inadequate and the level design far too simple. The brief's own summary: it had "confused simple mechanics with simple environments". The project had **zero static meshes** until this phase; every earlier space was scaled engine cubes.
- **Do not fall back into movement development.** Sean, 2026-12-15: "we're starting to get lost in the weeds." Two traversal corrections were made for the pound and the subject is closed (§11). Keep the creative momentum in building the actual environment.

## 3. Art direction

- **The benchmark image** is `Docs/reference/pound/reference.png` (an AI concept image Sean approved; originally in a Codex folder). Warm low sun through industrial windows, kennel banks, ducts, a yellow service hatch, trolley, carrier, laundry alcove.
- **"Professional greybox art":** recognisable, functional, modelled objects in neutral matte materials — clean stylised geometry, consistent bevels, recognisable silhouettes, believable construction (45-degree corner cuts, recessed bands, visible hinges and fixings), a restrained palette with subtle variation — not scaled cubes, and not final art.
- **It is a potential production art direction.** Sean, with batch 3: "I'm increasingly interested in this aesthetic evolving into our actual production art direction" — build every asset with that possibility in mind. Not yet decided.
- **The quality standard is set by three approved batches.** The kennel: "the standard for future environment assets". Batch 2: "exactly the standard I want us to maintain". Batch 3 approved the same way.
- **Safety yellow is scarce and deliberate:** the hatch frame, the trolley handle, the wet-floor sign.
- **Objects are designed for a cat:** can I jump onto it, get under it, climb inside it, squeeze behind it, knock something off it; can another cat use it differently. Hollow things are real cavities with collision to match — no invisible blockers. Small objects are separate meshes with a base pivot, so they can later become physical. Some shelves and surfaces are left clear on purpose.
- **Arrangement:** the staff stepped away in the middle of the working day. Nothing is square to the walls unless it is fixed to one.
- Sean prefers the kennel's corner-cut door to the reference's rounded one. Soft goods may get softer later.
- **Lighting:** the warm reference light is the target, with sun **raking across kennel fronts**. The first pass (batch 3) is in `pound_roomkit.py`: sun 25° high, warm, 18 lux, turned to rake the middle of the floor; a cooler sky fill at 2.4; exposure 1.5; lamps reduced to a fill; bloom 0.15; Lumen final gather 2. Not to be polished further until a complete environment exists; permanent settings also wait for a weaker test machine (not yet named).
- **Images in `Docs/reference/pound/`:** `reference.png`; the kennel (`kennel_blender_hero.png`, `kennel_reference_blender_unreal.jpg`); batch 1 (`batch1_*`); batch 2 (`batch2_reference_blender_unreal.jpg`, `batch2_kit_sheet.jpg`, `batch2_unreal_closeups.jpg`); batch 3 (`batch3_reference_unreal.jpg`, `batch3_kit_sheet.jpg`, `batch3_unreal_bay.jpg`, `batch3_unreal_closeups.jpg`, `batch3_before_after.jpg`).

## 4. Scale and metrics

**Scale (approved 2026-12-15, after Sean played 1× / 1.5× / 2× side by side):** the pound's **objects are built at 1.5×** (1× read too small, 2× too big). **Space is sized by the cat**, not scaled: "I don't necessarily want to proportionally shrink everything." Accessibility and believable proportions outrank strict scale where they conflict (the pet carrier is a large one for that reason — approved). The town maps keep their own card (`Docs/world-metrics.md`, 2× / 3× / 2.5×) — the two do not mix.

| Metric | Value (native cm) | Status |
|---|---|---|
| Object scale | 1.5× | **Approved** |
| Kennel module | 112.5 wide × 97.5 high × 105 deep; plinth 22.5, cap 7.5 | **Approved** (the benchmark asset) |
| Kennel bank tops | 127.5 / 225 / 322.5 (1 / 2 / 3 tiers) | follows from the above |
| Frame rate that traversal must be reliable at | 30 fps | **Approved** |
| Minimum effective thickness of a ledge the player must use | 20 | **Approved as provisional** — meet it with believable construction (shelf lips, frames, table aprons) |
| Highest grab a required route may ask for | 280 above the take-off surface | **Approved as provisional** (300 only as an optional stretch) |
| Plan grid | 225, half 112.5 | In use everywhere; the master plan is drawn on it |
| Clear door | 135 × 307.5 | Provisional, in use |
| Aisle | ≥ 225 | Provisional |
| Room ceiling / hall ceiling | 450 / 900 (675 as the alternative) | Provisional, in use |
| Plant-space floor / hatch sill | **494** / 500 | In use. It began at 480: a 20 lip cannot be walked out over (the cat's step is 10) |
| Service hatch | clear 112.5 × 75 | **Approved** with batch 2 (two cats abreast) |
| Round duct | Ø 90, top at 445, elbow centreline radius 112.5 | **Approved** with batch 2 |
| Crawl opening | 45 wide × 60 high (the cat passes 30 × 46) | Provisional starting value |
| Height module 225, wall 30 thick, column 45, dado rail top 127.5, glazing from 225 | — | Batch 1, approved with it |
| Clear wall between two columns | 180 | Follows from grid and column: nothing 225 long fits between columns (the long shelf is 168.75) |

Sean on the provisional values: use them "to make sensible design decisions. We can refine dimensions when we experience them inside the actual environment." He has not yet ruled on hall 900 vs 675, corridor width, crawl size or gap bands; the rig for judging them is in `Pound_KitReview`.

**The cat, as measured on this branch** (`PrimeCatBase` carries the throwaway feel-test overrides: trot 240, sprint 390 — `Docs/movement-feel.md`):

| | Value |
|---|---|
| Body | capsule radius 14, half-height 22; mesh about 67 long × 16.5 wide × 40 tall; no crouch; step height 10; walks slopes up to 44.8° |
| Tap jump, feet rise | 125 standing, 144 moving (same at every frame rate) |
| Held jump, feet rise | **234 at 30 fps**, 245 at 60, 247 at 120 |
| Ledge grab | reaches 25–70 above the feet → highest catch ≈ rise + 70: about 304 at 30 fps, 316 at 120 |
| Jump length, level / off a 100 drop (120 fps) | trot tap 194 / 216 · trot held 260 / 278 · sprint tap 314 / 351 · sprint held 423 / 452 |
| At 30 fps | a 280 ledge was grabbed 15 of 15 times, a 300 ledge about half |
| Thin ledges | reliable at ≥ 20 thick at 30 fps (≥ 10 at 60, ≥ 5 at 120) |
| Not available | wall scramble (needs 450 entry speed, sprint is 390); pounce (other branch); **a low hop** — a 46-high slot cannot be entered, every jump from beside it goes up and over |

Size anything the player must clear from the 30 fps figures.

**Furniture heights worth knowing** (batch 3): trolley top tray 114 (a tap jump pressed against it), washer top 135, sink rim 127.5 with 85 clear underneath, carrier roof 62, wall shelves 215 (20 thick in collision), laundry basket 45.

## 5. Phases

| Phase | Content | Status |
|---|---|---|
| 0 | Investigation, workflow, first facility concept | Done 2026-12-15 |
| 1 | One kennel as the quality benchmark; review map; Sean plays | Done, approved |
| 2 step 1 | Kit at native 1.5×, closed-door blocker, metrics rig | Done; Sean has not yet ruled on the rig's numbers |
| 2 batch 1 | Architecture | **Done, approved** |
| 2 batch 2 | Ventilation ducts, mounting hardware, service hatch, grilles, pipework; the first high route | **Done, approved** |
| 2 batch 3 | Furniture, equipment and props; the furnished bay; first lighting pass | **Done, approved** |
| 3 | **The facility, built in seven sections (§8). Section 1: the cat holding block and its plant gallery — map `Pound_CatHolding`** | **Next** |
| 4 | Gameplay — objectives, puzzles, perhaps staff | Not started; nothing designed. The power-cord puzzle is not assumed to survive |

Each milestone is shown as reference vs Blender vs Unreal, with a map Sean can play.

## 6. The kit

Everything is generated by scripts in `Tools/Pound/` (`Docs/environment-pipeline.md`). Meshes are `/Game/Pound/Meshes/SM_Pound_*`, materials `/Game/Pound/Materials/MI_Pound_*`. Sizes, origins, sockets and triangle counts are in the manifests (`Tools/Pound/manifest/*.json`).

**Kennel kit** (`pound_kit/kennel.py`, 12 meshes): `Kennel_Shell` 1,972 tris, `Kennel_Door` 2,440, `Kennel_Door_Closed` (the same leaf plus an unseen blocker — §10), `Kennel_Plinth_1/_2`, `Kennel_Cap_1/_2`, `Kennel_Junction`, `Kennel_Junction_Half`, `Bed_A`, `Bowl_A`, `ScaleFigure`. A dressed kennel is 5,526 triangles. Banks are assembled from modules; plinths and caps exist for **one and two columns only** — a wider bank is several side by side.

**Architecture, batch 1** (`pound_kit/arch.py`, 12 meshes, written in native cm): `Floor_225` (4 × 4 tiles), `Floor_Drain_225` (slotted linear drain along X), `Wall_225` (450 high, cove + painted dado + rail, same on both faces), `Wall_Low_225` (225 high, the foot of a glazed wall), `Wall_Upper_225` (plain tier), `Wall_Door_225` (clear 135 × 307.5), `Window_225` (one tier, steel frame, 4 × 3 panes), `Column_450`, `Column_Upper_225`, `Beam_225`, `Ceiling_225`, `CeilingLight_A`.

- One grid: **225 in plan and in height**. Rooms 450 = two tiers; the hall 900 = four.
- Walls sit **centred on their grid line**; a **column on every node** a wall ends or turns at hides the wall ends.
- A glazed wall is `Wall_Low` + `Window` tiers from 225 up. (First build started glazing at 450: low sun could not reach the floor.)
- Collision is flat boxes: the rail and cove are not ledges.
- The window glass is obscured and faintly glowing: sun passes, nothing is built outside.
- Known weak spots: upper walls and columns are plain.

**Utilities, batch 2** (`pound_kit/utility.py`, 17 meshes, 10,176 tris, native cm): `Duct_225`, `Duct_112`, `Duct_Elbow` (five-gore bend, a sleeve at both ends), `Duct_Collar` (wall flange); `Duct_Clamp`, `HangerRod` (the one piece that is stretched, in Z), `Hanger_Plate`, `Bracket_Wall` (arm 170), `Pipe_Clip`; `Wall_Hatch_225` (an upper-wall tier with the framed opening), `Hatch_Grille` (louvred leaf, pivot on its hinge), `Hatch_Grille_Closed` (the same with a plug), `Grille_Wall`; `Pipe_225`, `Pipe_112` (stretched or squeezed to fit a run), `Pipe_Elbow`, `Pipe_Flange`.

- A duct's collision is **one box whose top is the crown** — a walkable strip 48 wide; the round shoulders are not walkable.
- The grille, dropped until its tip rests on a duct, is **a ramp** (33° in the bay) from the duct into the hatch.
- Rods, clamps, brackets, collars, clips and pipes are dressing: no collision.

**Furniture and props, batch 3** (`pound_kit/furniture.py` and `pound_kit/props.py`, 24 meshes, 25,700 tris, native cm = real size × 1.5):

- Furniture: `Trolley` (three trays, yellow handle), `Carrier` + `Carrier_Door` (hollow, 52 × 49 inside), `Basket` (lattice walls with real holes), `Washer` + `Washer_Door` / `Washer_Door_Closed` (a real drum behind a Ø 62 porthole), `Sink` (basin 36 deep, 85 clear underneath, tap and trap).
- Props: `Towel_Folded`, `Towel_Stack`, `Box_A`, `Box_B`, `Box_Open` (flaps out, hollow), `Tub` + `Tub_Lid`, `Bowl_B` (wide), `Bowl_Stack`, `Bottle_Pump`, `Bottle_Spray`, `Bucket`, `Sign_WetFloor`, `Shelf_112`, `Shelf_168`, `Shelf_Bracket`.
- Materials added: `MI_Pound_SafetyYellow`, `MI_Pound_Cardboard`.

**Shared:** `pound_kit/bay.py` assembles the review bay in Blender for every build; **`Tools/Pound/roomkit_furnish.py` is the one furnishing list** read by both the Blender bay and the Unreal generator.

**Still to make, when their section comes up:** a duct tee, a steel shelving rack, a steel table, a cap for low partition walls; then stairs, upper floors and railings, glazed partitions, door leaves, outdoor ground, roofs.

## 7. Maps

| Map (`/Game/Maps`) | Purpose | Generator |
|---|---|---|
| `Pound_RoomKit` | **The development and test bay** — kept as such. A 900 × 900 × 900 hall corner built only from kit pieces: two kennel banks, the 450 room behind a kit door furnished as a laundry, a plant room above it behind the yellow hatch, the route duct and the high run, pipes, and 49 placed pieces of furniture and props. 344 generated actors, about 159,000 triangles. | `Tools/Pound/unreal/pound_roomkit.py` + `Tools/Pound/roomkit_furnish.py` |
| `Pound_KitReview` | The kennel kit at native scale in a stand-in hall (900 bay + 675 bay) and the **metrics rig**: reach pillars, thin ledges, gap pads, long-jump strips, crawl openings, ducts, corridors, a 450 room, corners. The original scripted trial sets run here. | `Tools/Pound/unreal/pound_kitreview.py` |
| `Pound_CatHolding` | **Not built yet.** Section 1 of the facility. | to be written |
| `Proto_TopShelf` | The experiment that led here (§2). Kept, not developed. | `Tools/Blockout/proto_topshelf.py` |
| `Proto_PoundBlock`, `Proto_PowerCord` | Power-cord prototypes (`Docs/match-destruction.md`). Kept, not developed. | `Tools/Blockout/` |

All generated maps are idempotent (tags `PoundGen` / `PoundRig`): change a number in the script and run it again; never hand-move generated actors. None is on `MapsToCook`.

## 8. The facility master plan (approved 2026-12-15 as the working architectural direction)

**The plan itself — four floor plans, the vertical connection diagram, the build order — is `Docs/plans/pound-masterplan.html`** (self-contained; made by `Docs/plans/pound-masterplan.py`). Read it before designing any section. Nothing in it is built.

- **An old civic building expanded over different decades**, so each wing has its own architectural identity: the industrial cat hall (west), the tiled clinic (north), the concrete dog block (east), the grand public Main Hall (south).
- **40 × 28 modules — about 90 × 63 m in the game.** Ground floor, upper floor, a part basement and the rooftops; about forty named spaces.
- **Two central landmarks:** the Garden courtyard inside a cloister ring, seen from every corridor around it; and the Main Hall under its glass Lantern.
- **People walk the ring; cats cut across it.** Human circulation is the cloister ring with a wing on each side. The cat network is the roofs, ducts, the Garden tree, chutes, scaffolding and pipe tunnels that join the wings where no person can go.
- **You see places before you reach them, and look back on where you have been:** observation windows, galleries, skylights, light wells. From the holding hall's roof ventilators you look down on your own kennel.
- **Eleven links between floors (A–L):** three stairs, a fire escape and a delivery ramp for everyone; hatches and ducts, the tree, scaffolding, a laundry chute and a storm drain (both one way, down) for cats; a cat-sized dumbwaiter that needs someone to send it.
- **The Old Kennels** under the dog wing are the major hidden area, on no human route. Smaller secrets and discoveries are to be added as each section is designed.
- **The rooftop is the proposed ending of the chapter** — where the way out is.
- **Seven construction sections,** each playable on its own and ending on a shut door or a view into the next: (1) the cat holding block and plant gallery; (2) the rest of the cat wing, both floors; (3) the Garden and cloister; (4) the Main Hall and public front; (5) the clinic, service corridor and basement tunnels; (6) the dog wing, yards, kitchen and the Old Kennels; (7) the service yard, roofs and the way out.
- **Design the whole, build in sections.** "Be ambitious with the design and disciplined with the implementation." Scale must not come from bigger rooms or empty corridors: keep the bay's density.
- **Puzzle sites** are marked on the plan as places built to hold a future interaction; no puzzle is designed. The architecture should support later gameplay without being rebuilt.

**Section 1 as first proposed** is `Docs/plans/pound-holding-block-plan.html`: a 1125 × 1125 hall, 900 high, with an arcade onto a service aisle, laundry, wash room and store, and a plant gallery above the aisle; four start kennels on the second tier of the west bank; a kennel island with a cat alley; a duct ring closed by the plant gallery. It was drawn before the master plan and **must be fitted to it** (its exits, the cat corridor on its south side, the observation corridor that looks down into it from the upper floor). Sean wants to "start inside a kennel, emerge into a space that immediately inspires curiosity".

**Composition guidelines** (from Phase 0, still guidelines, not rules — the place should feel "naturally constructed"): a room must not become a linear staircase; at most two step-ups in a row; high places form a ring; heights not in sorted order; the first move is down or across; a hatch is reachable two ways. At 1.5× every object is one step easier than at 2×; keep vertical progression through composition, varied elevations, gaps and interconnected routes. **"Don't compensate by changing the cat's movement."**

**Shelter staff (exploratory, 2026-12-15 — account for it in the architecture, do not implement):** Sean is considering AI employees who do their rounds, investigate disturbances and occasionally catch a cat — comic and recoverable, ordinary people doing their jobs. No AI, navigation, detection or capture work. The plan allows for it: the human ring is a believable round; every room on it has a second, cat-only way out; anything from 320 up is out of reach; there are places no person enters; a caught cat would be carried to the nearest kennel bank, where another cat can lift the latch. Claude's assessment, recorded at Sean's request: it would give the human half of the building a purpose and make doors open without keys, but anything that patrols and catches is pressure, the cat's movement is not ready to be tested under pressure, and it would be the largest system the project has taken on — try one employee on a fixed round who opens doors and cannot catch before anything more.

## 9. Reports and plans

- **Tracked:** `Docs/plans/pound-masterplan.html` and `pound-holding-block-plan.html` with their generator scripts; the images in `Docs/reference/pound/`.
- **Local only** (`Saved/.Aura/plans/`, git-ignored, this PC): the illustrated reports of every step, `pound-*-2026-12-15.html` — Phase 0, the kennel, step 1, the mantle fix, batches 1, 2 and 3, the batch 2 proposal, and the first drafts of the two plans. Their findings are in this doc, `Docs/traversal.md` and `Docs/scripted-testing.md`. Scripted results are in `Saved/Pound/Scripted/`.

## 10. Rules learned the hard way

- **A thin barrier does not stop a ledge grab.** The grab looks for a floor 18 past the face it hit and only tests the landing pose, so it passed through closed kennel bars. A closed door is the `Door_Closed` mesh with an unseen plug filling the kennel (25 of 25 closed approaches stay out, 10 of 10 open ones enter). General rule: any thin barrier is ≥ 20 thick in collision, or plugged. The closed hatch grille and the closed washer door are built the same way.
- **A ledge the player must use is ≥ 20 thick** or has a face under it.
- **A bottom kennel the player must enter** wants a step or a lower plinth: from flat against the bank the floor is in grab range for one frame only.
- **A shelf against a wall** currently ends every grab onto it with a 0.16 s cling before the cat lands (parked, §11) — it works, it hesitates.
- **A sill the cat must walk over is within its step (10).** The plant-room floor went from 480 to 494 for this.
- **A jump that gains about 220 needs about 100 of flight.** With the low bank 52–88 from the duct, a running jump from the very edge hit the side too low and fell 2 times in 3; a quarter grid further (108 to the grille, 145 to the duct) every running jump works, early or late, and the standing jump from the edge no longer does. Fix such things by moving the furniture, never the cat.
- **Next to furniture, tap and held jumps go to different places:** pressed against the washer, a tap goes into the drum and a held jump lands on top; pressed against the sink, a tap ends underneath and a held jump lands in the basin.
- **Thin-walled hollow things are landed on the rim first** (basket, open box, basin). Keep walking and the cat drops in. A running jump clears a small one entirely.
- **Everything the cat can climb into, it can get out of** — checked for the carrier, the drum, the basin and the basket.
- **Keep the sink and thin-rimmed props off every required route** (§11).

## 11. Deliberately parked — do not reopen unprompted

Sean, 2026-12-15: no further movement investigations, tuning, animation changes, automated-testing expansions or networking investigations "unless something genuinely prevents us from building or playing the environment". Record a new finding in one line and carry on. Optional interactions being imperfect must not hold the level back: "Design around the known traversal limitations."

- **Ledge grabbing around furniture, the sink in particular.** Reported by Sean after playing the furnished bay: "some issues with ledge grabbing, particularly around the sink. Record those for later. Do not investigate or attempt to fix them at this stage." Nothing was investigated. (The scripted run had shown a running jump at the sink perching on its rim; the basin walls are 4 thick.)
- The trolley's bottom tray is clear and cat-sized, and cannot be reached: the cat has no low hop.
- The cling takes a jump when the player steers aside in the air (6 of 26 at a 30° steer).
- A grab onto a ledge with a wall close behind ends in a 0.16 s cling.
- On a client, about one grab in seven gets a 9–18 cm correction just after it ends (older than the mantle fix).
- The held jump is 12 lower at 30 fps than at 120.
- A cat pressed against any wall has its head 5–8 cm inside it; the fixed mantle still dips the head 11 cm for 0.15 s.
- Entering a bottom kennel from flat against it is a one-frame chance.
- **Never judged:** the camera inside hollow things (the drum, the carrier, under the sink, the 181-high plant room) and when starting inside a kennel; two cats in the furnished bay; frame rate (the bay is about 159,000 triangles; a section of the facility will be several times that).
- Details and numbers of the movement items: `Docs/traversal.md` → *Pound-phase corrections*.
