# The Pound — environment phase

**MUST READ before building, sizing or placing anything for the pound, or before touching `Tools/Pound/`, `/Game/Pound/` or the `Pound_*` maps.** Owner of: the pound's direction and art standard, its scale and metrics, the kit inventory, the maps, the phase plan and the list of deliberately parked issues. How assets are made is in `Docs/environment-pipeline.md`; how the cat is tested by script is in `Docs/scripted-testing.md`.

**Where the words come from.** Sean's rulings in this phase arrived as pasted briefs he develops with Codex. The decisions are his; the wording may not be. Text in quotation marks below is from those briefs — do not present it as something Sean typed unless it says so.

## 1. Start here (state on 2026-12-15)

- **What we are building:** the animal pound the cats break out of — the first stop of the pitch in `Docs/game-direction.md`. A fully furnished, interconnected facility, to the standard of the approved reference image.
- **Branch:** `feat/pound-environment`.
- **Done:** Phase 0 (investigation), Phase 1 (one kennel, approved as the quality benchmark), Phase 2 step 1 (native-scale kit, closed-door blocker, metrics rig), Phase 2 batch 1 (architecture kit) — **batch 1 is built and awaits Sean's review** in map `Pound_RoomKit`.
- **Next task:** Phase 2 batch 2 — ventilation ducts, mounting hardware, service hatch, grilles, pipework. They hang on the batch 1 structure and go into the same bay.
- **Needs Sean's approval:** anything in §11 (parked), any change to movement, multiplayer, engine, packaging or Steam, commits, pushes, and edits to `CLAUDE.md` or `Docs/`. Provisional dimensions are Claude's to choose sensibly (§4); say what was chosen.
- **Working rhythm:** investigate → Sean's go → build → look at it (never call something visually complete unseen) → short report with pictures → Sean plays. Keep reports concise unless a significant decision is needed. Do not let side findings grow into movement work.

## 2. Direction for this phase

- The Japanese town setting is **parked**. The whole focus is the pound.
- Multiplayer stays fundamental; everything must also work solo.
- The chaos match (meter, Shrine, scoreboard) is not the intended primary loop (`Docs/game-direction.md`).
- Guiding creative statement, adopted by Sean 2026-12-15: **"A graceful cat in a precarious world."** The emphasis is environmental complexity, exploration, verticality, curiosity and physical mischief.
- **Why this phase exists — the Top Shelf lesson.** The `Proto_TopShelf` experiment (2026-12-15) was played: climbing was fun and knocking things over was fun, but the visuals were inadequate and the level design far too simple. The brief's own summary: it had "confused simple mechanics with simple environments". The project had **zero static meshes** until this phase; every earlier space was scaled engine cubes.
- **Do not fall back into movement development.** Sean, 2026-12-15: "we're starting to get lost in the weeds." Two traversal corrections were made for the pound and the subject is closed (§11).

## 3. Art direction

- **The benchmark image** is `Docs/reference/pound/reference.png` (an AI concept image Sean approved; originally in a Codex folder). Warm low sun through industrial windows, kennel banks, ducts, a yellow service hatch, trolley, carrier, laundry alcove.
- **"Professional greybox art":** recognisable, functional, modelled objects in neutral matte materials — consistent bevels, one construction language (45-degree corner cuts, recessed bands, visible hinges and fixings) — not scaled cubes, and not final art. It may evolve into the production art direction; that is not decided.
- **The kennel is the quality standard.** Sean on the Blender model: "the visual quality benchmark for our future environment assets"; after playing it in Unreal: "the standard for future environment assets". See `kennel_blender_hero.png` and `kennel_reference_blender_unreal.jpg` in `Docs/reference/pound/`.
- Sean prefers the kennel's corner-cut door to the reference's rounded one. Soft goods (the bed) may get softer later.
- **Lighting:** the warm reference light is the target. Sean wants to try sun **raking across kennel fronts** in the real holding room. Lumen final gather quality 2 is provisional; permanent settings wait for a furnished room and a weaker test machine (not yet named).
- Batch 1 against the reference: `batch1_reference_blender_unreal.jpg`, `batch1_kit_sheet.jpg`.

## 4. Scale and metrics

**Scale (approved 2026-12-15, after Sean played 1× / 1.5× / 2× side by side):** the pound's **objects are built at 1.5×** (1× read too small, 2× too big). **Space is sized by the cat**, not scaled: "I don't necessarily want to proportionally shrink everything." The town maps keep their own card (`Docs/world-metrics.md`, 2× / 3× / 2.5×) — the two do not mix.

| Metric | Value (native cm) | Status |
|---|---|---|
| Object scale | 1.5× | **Approved** |
| Kennel module | 112.5 wide × 97.5 high × 105 deep; plinth 22.5, cap 7.5 | **Approved** (the benchmark asset) |
| Kennel bank tops | 127.5 / 225 / 322.5 (1 / 2 / 3 tiers) | follows from the above |
| Frame rate that traversal must be reliable at | 30 fps | **Approved** |
| Minimum effective thickness of a ledge the player must use | 20 | **Approved as provisional** — meet it with believable construction (shelf lips, frames, table aprons) |
| Highest grab a required route may ask for | 280 above the take-off surface | **Approved as provisional** (300 only as an optional stretch) |
| Plan grid | 225, half 112.5 | Provisional starting value |
| Clear door | 135 × 307.5 | Provisional starting value |
| Aisle | ≥ 225 | Provisional starting value |
| Room ceiling / hall ceiling | 450 / 900 (675 as the alternative) | Provisional starting value |
| Plant-space floor / hatch sill | 480 / 500 | Provisional starting value |
| Crawl opening | 45 wide × 60 high (the cat passes 30 × 46) | Provisional starting value |
| Height module 225, wall 30 thick, column 45, dado rail top 127.5, glazing from 225 | — | Claude's choices in batch 1, not yet reviewed |

Sean on the provisional values: use them "to make sensible design decisions. We can refine dimensions when we experience them inside the actual environment." He has not yet ruled on hall 900 vs 675, corridor width, crawl size or gap bands; the rig for judging them is in `Pound_KitReview`.

**The cat, as measured on this branch** (`PrimeCatBase` carries the throwaway feel-test overrides: trot 240, sprint 390 — `Docs/movement-feel.md`):

| | Value |
|---|---|
| Body | capsule radius 14, half-height 22; mesh about 67 long × 16.5 wide × 40 tall; no crouch; step height 10 |
| Tap jump, feet rise | 125 standing, 144 moving (same at every frame rate) |
| Held jump, feet rise | **234 at 30 fps**, 245 at 60, 247 at 120 |
| Ledge grab | reaches 25–70 above the feet → highest catch ≈ rise + 70: about 304 at 30 fps, 316 at 120 |
| Jump length, level / off a 100 drop (120 fps) | trot tap 194 / 216 · trot held 260 / 278 · sprint tap 314 / 351 · sprint held 423 / 452 |
| At 30 fps | a 280 ledge was grabbed 15 of 15 times, a 300 ledge about half |
| Thin ledges | reliable at ≥ 20 thick at 30 fps (≥ 10 at 60, ≥ 5 at 120) |
| Not available | wall scramble (needs 450 entry speed, sprint is 390); pounce (other branch) |

Size anything the player must clear from the 30 fps figures.

## 5. Phases

| Phase | Content | Status |
|---|---|---|
| 0 | Investigation, workflow, facility concept | Done 2026-12-15 |
| 1 | One kennel as the quality benchmark; review map; Sean plays | Done, approved |
| 2 step 1 | Kit at native 1.5×, closed-door blocker, metrics rig | Done; Sean has not yet ruled on the rig's numbers |
| 2 batch 1 | Architecture | **Built, awaiting review** |
| 2 batch 2 | Ventilation ducts, mounting hardware, service hatch, grilles, pipework | **Next** |
| 2 batch 3 | Furniture and objects: utility trolley, pet carrier, laundry basket, shelving, sink, washing machine, boxes, towels | After batch 2 |
| 2 close | An assembled corner with everything in it; raking-sun study | After batch 3 |
| 3 | The cat holding room, a new standalone map (`Pound_CatHolding`) | Not started |
| 4 | The whole facility | Not started |
| 5 | Gameplay | Not started; the power-cord puzzle is not assumed to survive |

Batch order (architecture → utilities and high routes → furniture) is approved. Each batch is shown as reference vs Blender vs Unreal, with a map Sean can play.

## 6. The kit

Everything is generated by scripts in `Tools/Pound/` (`Docs/environment-pipeline.md`). Meshes are `/Game/Pound/Meshes/SM_Pound_*`, materials `/Game/Pound/Materials/MI_Pound_*`.

**Kennel kit** (`pound_kit/kennel.py`, 12 meshes): `Kennel_Shell` 1,972 tris, `Kennel_Door` 2,440, `Kennel_Door_Closed` (the same leaf plus an unseen blocker — §10), `Kennel_Plinth_1/_2`, `Kennel_Cap_1/_2`, `Kennel_Junction`, `Kennel_Junction_Half`, `Bed_A`, `Bowl_A`, `ScaleFigure`. A dressed kennel is 5,526 triangles. Banks are assembled from modules; plinths and caps exist for **one and two columns only** — a wider bank is several side by side.

**Architecture, batch 1** (`pound_kit/arch.py`, 12 meshes, written in native cm): `Floor_225` (4 × 4 tiles), `Floor_Drain_225` (slotted linear drain along X), `Wall_225` (450 high, cove + painted dado + rail, same on both faces), `Wall_Low_225` (225 high, the foot of a glazed wall), `Wall_Upper_225` (plain tier), `Wall_Door_225` (clear 135 × 307.5), `Window_225` (one tier, steel frame, 4 × 3 panes), `Column_450`, `Column_Upper_225`, `Beam_225`, `Ceiling_225`, `CeilingLight_A`.

- One grid: **225 in plan and in height**. Rooms 450 = two tiers; the hall 900 = four.
- Walls sit **centred on their grid line**; a **column on every node** a wall ends or turns at hides the wall ends.
- A glazed wall is `Wall_Low` + `Window` tiers from 225 up. (First build started glazing at 450: low sun could not reach the floor.)
- Collision is flat boxes: the rail and cove are not ledges.
- The window glass is obscured and faintly glowing: sun passes, nothing is built outside.
- Known weak spots: upper walls and columns are plain; lighting is a first pass and cooler than the reference.

## 7. Maps

| Map (`/Game/Maps`) | Purpose | Generator |
|---|---|---|
| `Pound_RoomKit` | Batch 1 review: a 900 × 900 × 900 hall corner built only from kit pieces, a 450 room behind a kit door, two kennel banks. Later batches are added here. | `Tools/Pound/unreal/pound_roomkit.py` |
| `Pound_KitReview` | The kennel kit at native scale in a stand-in hall (900 bay + 675 bay) and the **metrics rig**: reach pillars, thin ledges, gap pads, long-jump strips, crawl openings, ducts, corridors, a 450 room, corners. All scripted tests run here. | `Tools/Pound/unreal/pound_kitreview.py` |
| `Proto_TopShelf` | The experiment that led here (§2). Kept, not developed. | `Tools/Blockout/proto_topshelf.py` |
| `Proto_PoundBlock`, `Proto_PowerCord` | Power-cord prototypes (`Docs/match-destruction.md`). Kept, not developed. | `Tools/Blockout/` |

All generated maps are idempotent (tags `PoundGen` / `PoundRig`): change a number in the script and run it again; never hand-move generated actors. None is on `MapsToCook`.

## 8. Facility concept and traversal guidelines (working concept, provisional)

Approved as a working concept in Phase 0, not as a plan: about 36 × 21 grid modules, some 16 rooms plus yards, with a **cat network at three heights** — ducts and a plant space above the utility rooms; windows and transoms over doors; floor-level grilles and animal doors.

- The holding room must **not** become a linear staircase.
- The duct is reached **through the plant space, as a loop** (a kennel top to the duct directly is beyond the cat's reach).
- Composition guidelines — **guidelines, not rules**; the place should feel "naturally constructed": at most two step-ups in a row, high places form a ring, heights not in sorted order, the first move is down or across, the hatch is reachable two ways.
- At 1.5× every object is one step easier than at 2× (a 2-tier bank is a plain held jump). Keep vertical progression through composition, varied elevations, gaps and interconnected routes. **"Don't compensate by changing the cat's movement."**

## 9. Reports and telemetry (local only)

Illustrated HTML reports of every step are in `Saved/.Aura/plans/pound-*-2026-12-15.html` (git-ignored, this PC only). Their findings are in this doc, `Docs/traversal.md` and `Docs/scripted-testing.md`. Scripted results are in `Saved/Pound/Scripted/`.

## 10. Rules learned the hard way

- **A thin barrier does not stop a ledge grab.** The grab looks for a floor 18 past the face it hit and only tests the landing pose, so it passed through closed kennel bars. A closed door is the `Door_Closed` mesh with an unseen plug filling the kennel (25 of 25 closed approaches stay out, 10 of 10 open ones enter). General rule: any thin barrier is ≥ 20 thick in collision, or plugged.
- **A ledge the player must use is ≥ 20 thick** or has a face under it.
- **A bottom kennel the player must enter** wants a step or a lower plinth: from flat against the bank the floor is in grab range for one frame only.
- **A shelf against a wall** currently ends every grab onto it with a 0.16 s cling before the cat lands (parked, §11) — it works, it hesitates.

## 11. Deliberately parked — do not reopen unprompted

Sean, 2026-12-15: no further movement investigations, tuning, animation changes, automated-testing expansions or networking investigations "unless something genuinely prevents us from building or playing the environment". Record a new finding in one line and carry on.

- The cling takes a jump when the player steers aside in the air (6 of 26 at a 30° steer).
- A grab onto a ledge with a wall close behind ends in a 0.16 s cling.
- On a client, about one grab in seven gets a 9–18 cm correction just after it ends (older than the mantle fix).
- The held jump is 12 lower at 30 fps than at 120.
- A cat pressed against any wall has its head 5–8 cm inside it; the fixed mantle still dips the head 11 cm for 0.15 s.
- Entering a bottom kennel from flat against it is a one-frame chance.
- Details and numbers: `Docs/traversal.md` → *Pound-phase corrections*.
