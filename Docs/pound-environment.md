# The Pound — environment phase

**MUST READ before building, sizing or placing anything for the pound, or before touching `Tools/Pound/`, `/Game/Pound/` or the `Pound_*` maps.** Owner of: the pound's direction and art standard, its scale and metrics, the kit inventory, the maps, the facility master plan, the phase plan and the list of deliberately parked issues. How assets are made is in `Docs/environment-pipeline.md`; how the cat is tested by script is in `Docs/scripted-testing.md`.

**Where the words come from.** Sean's rulings in this phase arrived as pasted briefs he develops with Codex. The decisions are his; the wording may not be. Text in quotation marks below is from those briefs — do not present it as something Sean typed unless it says so.

## 1. Start here (state on 2026-12-21)

- **What we are building:** the animal pound the cats break out of, as **one continuous, interconnected facility** — the complete development focus. The approved master plan is §8.
- **Branch:** `feat/pound-environment`, pushed.
- **Done:** Phases 0–2 (the kennel benchmark, the kit at native 1.5×, kit batches 1–3, all visually approved by Sean). **Phase 3, section 1 — `Pound_CatHolding`,** the furnished cat holding block. **The complete shell of the whole facility — `Pound_Facility`:** basement, ground floor, upper floor and walkable roofs, with section 1 furnished inside it and nothing else furnished (§7, §8). Kit batches 4–6 were made for them (§6).
- **Sean on the shell,** after walking the ground floor: "I'm extremely happy with the direction." He walked the complete shell the same day and had it committed; what he found is in §8, what he has not yet ruled on in §12.
- **Extensive environment construction and furnishing are PAUSED (Sean, 2026-12-16).** Sections 2–7 stay an unfurnished shell for now.
- **Gameplay development has begun: The Lockdown, milestones 1 and 2, is built, played and approved (Sean, 2026-12-17).** The first co-operative encounter, inside Cat Holding in `Pound_Facility`: a scale that lifts a goods hatch in proportion to the weight on it, 212 loose props that count as weight, three-lamp indicators, a hydraulic ram, a sign and floor paint. Committed and pushed. **Everything about it is in §13.**
- **Multiplayer reliability and the Pound over Steam (2026-12-18/19).** Committed and pushed: the prop-sync fixes 1, 1A, 1B and lost-prop recovery 1C with its safeguards (`Docs/match-destruction.md`), and the grab from the body with mouth contact, Fix 2 and 2B (`Docs/catbase.md`), played and accepted by Sean. **The Pound over Steam — built 2026-12-19, passed Sean's two-PC Steam test on 2026-12-20 (build 27558927), accepted as a functional multiplayer milestone and committed (`68e4d59`):** `Pound_Facility` now runs its own **adventure mode** (`GM_PoundAdventure`: no Chaos HUD, score, objectives or match phases; guests arrive beside a friend; a cat that falls out of the world is put back), the game starts on temporary menus on `Map_PoundMenu`, and multiplayer is friends-only over Steam. All of it: `Docs/multiplayer-steam.md` → *The Pound over Steam*. **The test found one real blocker, shadow-related rendering cost** (facing into the Pound, PC1 ≈ 45 fps and PC2 28–32). **The performance investigation of 2026-12-20 led to Step 1, Nanite on 85 opaque kit meshes: built, played and accepted by Sean the same day, and committed** (PC1 facing in, 44 → 144 fps measured; Sean saw about 103 fps at the Lockdown gate and 140 in the Garden). **Further rendering optimization is parked by Sean.** Steps 2–5 are not approved, and the remaining rendering issues are recorded but not investigated (§12, *Performance investigation*). Attention returns to gameplay and creative development. **Next: Cat Holding's lockdown states.** Operational, Lockdown and Cleared were investigated on 2026-12-20, with lighting studies and a completion rule (all participating cats exit), and nothing is built yet. Sean's preferred Lockdown reference is the 160 cd red treatment. The decisions and M1 wait for his approval (§13 → *The lockdown states*). Parked: the slight stutter on remote cats and the guest's gate, the ~2 s prop pop-in on joining, non-blocking physics polish, co-operative pulling and restoring the 50 collisionless props.
- **States M1 — built 2026-12-21:** Cat Holding and the cat corridor in Lockdown, Cat Holding's Cleared state, the hatch's permanent latch. §13 → *States M1 as built*. **Superseded the same day:** the everyone-outside rule.
- **The catch and the counterweight — built, played and approved by Sean, 2026-12-21.** Enough weight on the scale for half a second, and a mechanical catch takes the hatch; the room clears at that moment, with the players inside it. A yellow counterweight on a two-to-one pulley shows how much weight is still missing. §13 → *The catch and the counterweight*.
- **The first integrated gameplay pass — built 2026-12-21, played by Sean the same night ("felt good").** From a shut kennel to the open hatch: the opening, the release of all 31 kennels, rotating beacons, the clearing, the grab highlight, the 50 props restored, empty sound hooks, and the exposure fix that followed his play. **2026-12-22:** a second, separate brightness fault, in the grab highlight, found by Sean and corrected; measured in all four states, played and accepted by Sean the same day. The two are told apart in §13. §13 → *The first integrated gameplay pass*.
- **Next (Sean, 2026-12-17), in the order he listed them — the multiplayer items are now under way as above; nothing else approved for building:** multiplayer session architecture and adventure persistence design; facility-wide puzzle and progression design; focused multiplayer interaction reliability (§13, *Known issues*); dedicated audio development (§13 holds the hooks and the list of files wanted); preparation for the second external playtest. His production targets and performance targets: `Docs/game-direction.md` §11. The direction and the proposals behind the gameplay: `Docs/game-direction.md` §10–§11 and the creative bible, `Docs/creative-bible/creative-bible.md`.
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
- **One building (Sean, 2026-12-16).** The pound must end up one continuous, interconnected playable environment: a permanent shell first, furnished section by section afterwards. It is a conventional persistent level — no World Partition, no One File Per Actor — kept regenerable by tagged zones and one central plan file (§7).
- **What he asks of the architecture, in every brief of 2026-12-16:** destinations visible above and beyond; looking back into familiar places from new viewpoints ("I particularly like the opportunity to look back down into the starting hall"); landmarks, and a different silhouette on each side of the Garden; interconnected vertical circulation; room for future cat shortcuts, exploration and co-operation; a distinct atmosphere below ground; a roof network round the Garden; dead-end cat openings that hint at a way up. Walking the ground floor, seeing something interesting in the distance or above made him want to investigate: "Preserve and build upon that."
- **Story and gameplay direction of 2026-12-16** (ordinary cats, a lockdown, something waking underground; gameplay development next) is in `Docs/game-direction.md` §10.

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
- **Wings are told apart by a subtle tinted dado** (2026-12-16): clinic sage, dog-wing slate, public-front terracotta; below ground a dark painted band on raw walls; in the Old Kennels aged limewash with an oxblood band. Everything else stays the restrained monochrome greybox, and safety yellow stays reserved. Whether the tints are subtle enough is Sean's to judge (§12).
- **Glass:** obscured where nothing is built outside; clear (`MI_Pound_GlassClear`) wherever a window faces something built. In the facility map only, section 1's high east and south windows and its roof monitor are clear.
- **Lighting in the facility is working light, not designed lighting** — enough to walk every room. One rig in `pound_facility.py` (`build_rig`): sun 25° high, 16 lux (25° or 40° is open, §12); a sky light giving 3.5 times what section 1's own map has (accepted by Sean: shade out of doors was nearly black); exposure locked per place by bounded volumes (indoors 0.9, cloister 1.3, open air 2.0, basement 0.2); plain ceiling lamps in every room, their colour temperature by wing (cat and service 4300 K, clinic 5200, dog wing 5600, public rooms 3600, cloister 3100, basement 3900, Old Kennels 3300). Each section gets designed lighting when it is furnished.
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
| Storey | 450 clear + 44 slab = **494** floor to floor; basement floor −494, upper floor and low roofs 494, two-storey roofs 988 | In use in the facility |
| Tall volumes | holding hall 900 (roof 944, monitor 1169) · dog hall 675 (roof 719) · Main Hall 1350 (roof 1394, Lantern 1844) | In use; each is one number, none ruled on |
| Corridor | one module, 195 clear | In use; for Sean to judge at walking pace |
| Stair | riser 24.7, going 39.375 (about 32°); a flight rises 247 over 354.375 and is 180 wide; two flights a storey; a landing slab 25 thick is the top riser | In use; every flight walked by script |
| Rail, ramp, fire escape | rail 150 high · a ramp module rises 123.5 over 225 · fire-escape flight 105 wide | In use |
| Pipe tunnel / basement crawl | 330 high / 75 high | In use |

Sean on the provisional values: use them "to make sensible design decisions. We can refine dimensions when we experience them inside the actual environment." He has not yet ruled on hall 900 vs 675, corridor width, crawl size or gap bands; the rig for judging them is in `Pound_KitReview`, and since 2026-12-16 the real rooms are in `Pound_Facility`.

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
| 3 section 1 | The cat holding block and its plant gallery, furnished — map `Pound_CatHolding`; kit batch 4 | **Done 2026-12-16**, played by Sean |
| 3 shell | The whole facility as one shell on four levels — map `Pound_Facility` (step 1 the ground floor, step 2 the upper floor, basement, stairs and roofs); kit batches 5 and 6 | **Done 2026-12-16**, walked by Sean, committed |
| 3 furnishing | Sections 2–7 furnished one at a time, each taking over its cells from the shell | **Paused** (Sean, 2026-12-16) |
| 4 | Gameplay development — an assessment of the existing systems, then the first co-operative encounter in Cat Holding, **The Lockdown**: milestone 1 (the scale, the gate, loose weighted props) and milestone 2 (the mechanism made legible as a trolley bay and goods hatch: lamps, ram, sign, paint); kit batch 7 | **Done 2026-12-17**, both milestones played and approved by Sean, committed (§13) |
| 5 | Design before more building: multiplayer session architecture and adventure persistence; facility-wide puzzle and progression. Then interaction reliability, audio, and preparing Playtest 2 | **Next** (Sean, 2026-12-17). Nothing started; no implementation approved |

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

**Fit-out, batch 4** (`pound_kit/fitout.py` and `links.py`, 9 meshes, 8,412 tris, made for section 1): `Rack_168`, `Rack_112` (steel racks), `Table_A`, `Wall_Cap_225` (coping for a low wall), `Door_A` / `Door_A_Closed` (a door leaf, open and shut), `Duct_Tee`, `Wall_Crawl_225` (a wall panel with a 45 × 60 cat opening) and `Crawl_Flap` (its bolted cover).

**Shell, batch 5** (`pound_kit/civic.py` and `grounds.py`, 14 meshes, 8,620 tris): `Arch_225` (round arch), `Glazed_225` (glazed screen), `Tree_A`; `Paving_225`, `Lawn_225`, `Roof_Deck_225`, `Dwarf_Wall_180` (the arcade's low wall), `Eaves_180`, `Eaves_Cap`, `Yard_Wall_225`, `Yard_Post`, `Fence_225`, `Fence_Post`, `Fountain_A`. Eleven materials came with it, among them the three wing dado tints and the clear glass.

**Vertical circulation, batch 6** (`pound_kit/vertical.py`, 9 meshes, 3,688 tris): `Stair_Flight`, `Stair_Rail`, `Rail_225`, `Rail_Post`, `Skylight_225`, `Grate_225`, `Tank_A`, `Ramp_225`, `Escape_Flight`. Flights and ramps are a convex ramp in collision (§10). Four materials for below ground: `Cellar`, `Dado_Cellar`, `OldPlaster`, `Dado_Old`.

**Mechanism, batch 7** (`pound_kit/mechanism.py`, 11 meshes, 6,478 tris, made for the Lockdown — §13): `Scale_Base` + `Scale_Deck` (footprint 216 × 188, deck 154 × 126, resting 12 high), `Sash_Frame` + `Sash_Gate` (a vertical gate for a 135-wide door, travel 135, a yellow bottom rail), `Indicator_Stack` (three lenses in one housing, 56 high), `Control_Housing`, `Sign_Trolley`, `FloorMark_Trolley`, `FloorMark_Corner`, `Ram_Barrel` + `Ram_Rod`. Seven of them were modelled by Sonnet 5.5 to a written spec. Materials added: **`M_Pound_Lens`** (a second master, with `Tint` and `Glow`) and `MI_Pound_Lens_Red` / `_Amber` / `_Green`; `MI_Pound_FloorPaint`; `MI_Pound_ConduitBlue` (in use) and `MI_Pound_ConduitTeal` (turned down by Sean, kept for the comparison).

**Evacuation, batch 8** (`pound_kit/evacuation.py`, 8 meshes, 6,614 tris, 2026-12-21 — §13): `Beacon_Wall`, `Beacon_Ceiling`, `Beacon_Dome`, `Beacon_Reflector`, `Standby_Wall`, `Kennel_Strike`, `Evac_Run_1`, `Evac_Run_2`. Modelled in native cm; the beacons are placed at 1.5. Materials (`unreal/pound_evacuation.py`): `M_Pound_BeaconSweep` (the light function), `MI_Pound_BeaconGlass`, `MI_Pound_LampCold`, `MI_Pound_Lens_Standby`.

**Loose props** (`Tools/Pound/loose_props.py`, `unreal/pound_loose.py`): 14 Geometry Collections, `/Game/Pound/Loose/GC_Pound_<Thing>`, each one unfractured piece built from the batch 3 prop mesh of the same name, with its box collision and an authored mass. They are what a cat carries, pushes and weighs things down with (§13).

- The whole kit is 108 meshes. The walls, floors, columns and windows of batch 1 build every room of the facility; nothing was modelled per room.
- No collision yet on the tree's limbs and crown, or on the two rainwater pipes that lead the eye from the catio and the dog runs up to the roofs.

**Shared:** `pound_kit/bay.py` assembles the review bay in Blender for every build; **`Tools/Pound/roomkit_furnish.py` is the one furnishing list** of `Pound_RoomKit`, read by both the Blender bay and the Unreal generator; `Tools/Pound/catholding_furnish.py` is section 1's.

**Still to make, when their section comes up:** furniture and equipment for the other wings (clinic, dog wing, kitchen, public rooms), door leaves outside section 1, the Main Hall's front doors.

## 7. Maps

| Map (`/Game/Maps`) | Purpose | Generator |
|---|---|---|
| `Pound_RoomKit` | **The development and test bay** — kept as such. A 900 × 900 × 900 hall corner built only from kit pieces: two kennel banks, the 450 room behind a kit door furnished as a laundry, a plant room above it behind the yellow hatch, the route duct and the high run, pipes, and 49 placed pieces of furniture and props. 344 generated actors, about 159,000 triangles. | `Tools/Pound/unreal/pound_roomkit.py` + `Tools/Pound/roomkit_furnish.py` |
| `Pound_KitReview` | The kennel kit at native scale in a stand-in hall (900 bay + 675 bay) and the **metrics rig**: reach pillars, thin ledges, gap pads, long-jump strips, crawl openings, ducts, corridors, a 450 room, corners. The original scripted trial sets run here. | `Tools/Pound/unreal/pound_kitreview.py` |
| `Pound_Facility` | **The whole building — the map to open and play.** Basement, ground floor, upper floor and roofs on the master plan's 40 × 28 grid; section 1 stands in it furnished, the rest is an unfurnished shell (§8). 6,917 generated actors, 1.68 M triangles; a full rebuild takes about 15 s. A conventional level: no World Partition, no file per actor. Play starts in one of section 1's four kennels. | `Tools/Pound/unreal/pound_facility.py`, which reads the one plan file `Tools/Pound/facility_plan.py`, and runs section 1's generator inside the map |
| `Pound_CatHolding` | **Section 1 on its own, furnished and playable.** 1800 × 1125, plan modules (2, 9) to (10, 14): the 900-high holding hall with nine kennel banks (31 kennels, no two banks alike; four start kennels at three heights on the west bank), a kennel island with a 90-wide alley under the duct, the service aisle, laundry, wash room, a store entered only through a cat-sized opening, and the plant gallery behind two yellow hatches, closing the duct ring. Three ways up to the ducts, all in small steps. 880 generated actors, about 498,000 triangles, 248 furnishings and props. | `Tools/Pound/unreal/pound_catholding.py` + `Tools/Pound/catholding_furnish.py` |
| `Proto_TopShelf` | The experiment that led here (§2). Kept, not developed. | `Tools/Blockout/proto_topshelf.py` |
| `Proto_PoundBlock`, `Proto_PowerCord` | Power-cord prototypes (`Docs/match-destruction.md`). Kept, not developed. | `Tools/Blockout/` |

**Since 2026-12-17 `Pound_Facility` also holds the Lockdown:** zone `Lockdown` (tag `Zone_Lockdown`, 21 actors, `Tools/Pound/unreal/pound_lockdown.py`), a layer that only adds actors on top of section 1, and section 1's small furnishings are loose props there (212 `ACatLooseProp`, the kennels' bowls included). `POUND_ZONES = ["Lockdown"]` rebuilds the zone alone in about a second. **`Pound_CatHolding`, the stand-alone map, has not been regenerated since:** it still has static furnishings and no Lockdown. §13.

All generated maps are idempotent (tags `PoundGen` / `PoundRig`; in the facility also `Zone_<name>`, so one zone can be wiped and rebuilt alone): change a number in the script or the plan and run it again; never hand-move generated actors. None is on `MapsToCook`. How the facility generator is run: `Docs/environment-pipeline.md` → *Generated maps*.

## 8. The facility master plan (approved 2026-12-15 as the working architectural direction)

**The plan itself — four floor plans, the vertical connection diagram, the build order — is `Docs/plans/pound-masterplan.html`** (self-contained; made by `Docs/plans/pound-masterplan.py`). Read it before designing any section. Its shell is built — *The shell as built* below says where the building differs from the drawing.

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

**Section 1 as first proposed** is `Docs/plans/pound-holding-block-plan.html`: a 1125 × 1125 hall, 900 high, with an arcade onto a service aisle, laundry, wash room and store, and a plant gallery above the aisle; four start kennels on the second tier of the west bank; a kennel island with a cat alley; a duct ring closed by the plant gallery. Sean wanted to "start inside a kennel, emerge into a space that immediately inspires curiosity". **It was built on 2026-12-16, fitted to the master plan** (§7), with four choices of Claude's that Sean has played and not ruled on: starts at three heights instead of all on the second tier; the alley widened from 60 to 90 so the duct roofs it; a high duct run along the north windows, as in the reference; the store's door shut, so the store is a find.

### The shell as built (2026-12-16)

`Pound_Facility` holds every space of the master plan as plain architecture. Only section 1 is furnished; outside it there are no door leaves, no furniture and no designed lighting, so rooms read as empty volumes.

- **Ground floor:** every room of the plan; the Garden with its tree and fountain inside a cloister of round arches (a low wall in most bays, which a cat hops over); the Main Hall, 1350 high under its Lantern, entered beneath the piers of its gallery; the cat corridor, 13 modules long, on the long west–east line; the yards, the forecourt and the boundary wall. On foot 31 of the 33 ground-floor places are reached through doors; the catio and the dog runs only through cat-sized openings, by design.
- **Upper floor:** the observation corridor, linen room, quiet ward and landing over the cat wing; **the glazed bridge** along the Garden's north side; the lab, the surgery gallery round its open well, the on-call room and an upper passage over the clinic; the Main Hall's gallery on three sides; the manager's office, the archive, the staff room and a link over the alley.
- **Basement:** the old laundry, the pipe tunnels (330 high), the boiler room, the delivery bay and its ramp up to the service yard, the cold store, lost property, the sump (reached by a crawl 75 high) and the culvert. **The Old Kennels** lie under the dog wing with their own materials and barred fronts, and are reached only through a crawl from the cold store.
- **Roofs:** walkable low roofs at 494 run unbroken along the west, south and east sides of the Garden. **The ring is not closed at one level:** the north side is the bridge, one storey up. Roof lights look down into the rooms below, and **the roof monitor over section 1 looks straight down on the start kennels.** The clinic's roof carries the water tank; the dog hall's roof (719) is reached by the fire escape.
- **Links between floors, built:** stair A in the Main Hall (to the gallery); stair B in its tower by the service yard (basement to roof, with a roof door); stair C in the cat wing (basement to upper floor); the fire escape; the delivery ramp. The roofs are reached without any cat-only route: doors from the cat wing's landing, the gallery and the staff room, stair B's roof door and the fire escape.
- **Links reserved, not built:** the laundry chute (it would cut through section 1's finished laundry), the Garden scaffolding, the dumbwaiter (its shaft is kept clear on three floors), the cat route up the tree (no collision on its limbs). Section 1's third hatch, its covered opening to the south and the store's door stay shut for later sections.
- **Departures from the drawing that Sean accepted (2026-12-16):** stair B as a 2 × 3 tower on the yard side; stair C at 3 × 2, with Isolation one module smaller; stair A inside the Main Hall; the dog wing's door on row 14; the clinic's back passage takes the dog hall's north-west cell, so the staff route meets the cloister; an open-air alley along row 18 between the dog wing and the public front; house lamps and locked exposures in a shell first described as sun and sky only; the stronger sky light; and **the loss of the view from section 1's ducts out to the Garden**, traded for the upper floor's views. Decisions made while building the upper floor and basement are not yet ruled on (§12).
- **What Sean found walking it.** Seeing something interesting in the distance or above made him want to investigate. From the Garden he recognised the roof of the room he had started in, went back, climbed the ducts and looked out toward the Garden. In the crawl toward the Old Kennels he could only find his way back by the light behind him — the creative bible asks to keep that anchor. (The last two come from the bible's record of his walkthrough; he did not send them as a brief.)
- **A view that is weaker than promised:** from the upper observation corridor only the upper half of the start hall shows — ducts and high windows over the plant gallery's roof, not the kennels or the floor. The view down is from the roof monitor.

**Composition guidelines** (from Phase 0, still guidelines, not rules — the place should feel "naturally constructed"): a room must not become a linear staircase; at most two step-ups in a row; high places form a ring; heights not in sorted order; the first move is down or across; a hatch is reachable two ways. At 1.5× every object is one step easier than at 2×; keep vertical progression through composition, varied elevations, gaps and interconnected routes. **"Don't compensate by changing the cat's movement."**

**Shelter staff (exploratory, 2026-12-15 — account for it in the architecture, do not implement):** Sean is considering AI employees who do their rounds, investigate disturbances and occasionally catch a cat — comic and recoverable, ordinary people doing their jobs. No AI, navigation, detection or capture work. The plan allows for it: the human ring is a believable round; every room on it has a second, cat-only way out; anything from 320 up is out of reach; there are places no person enters; a caught cat would be carried to the nearest kennel bank, where another cat can lift the latch. Claude's assessment, recorded at Sean's request: it would give the human half of the building a purpose and make doors open without keys, but anything that patrols and catches is pressure, the cat's movement is not ready to be tested under pressure, and it would be the largest system the project has taken on — try one employee on a fixed round who opens doors and cannot catch before anything more.

## 9. Reports and plans

- **Tracked:** `Docs/plans/pound-masterplan.html` and `pound-holding-block-plan.html` with their generator scripts; the images in `Docs/reference/pound/`; the creative bible and its artwork in `Docs/creative-bible/`.
- **Local only** (`Saved/.Aura/plans/`, git-ignored, this PC): the illustrated reports of every step, `pound-*-2026-12-15.html` — Phase 0, the kennel, step 1, the mantle fix, batches 1, 2 and 3, the batch 2 proposal, and the first drafts of the two plans — and the three of 2026-12-16: `pound-phase3-section1-…`, `pound-facility-shell-step1-…` and `pound-facility-shell-step2-…` (plans of every level, overviews, cat-height views, the sun comparison, the frame-rate tour). Their findings are in this doc, `Docs/traversal.md` and `Docs/scripted-testing.md`. Scripted results are in `Saved/Pound/Scripted/`.

- **The Lockdown's milestone pages** (local, the same folder): `pound-lockdown-milestone1-2026-12-17.html` and `pound-lockdown-milestone2-2026-12-17.html`, each with a folder of the same name holding its pictures and the script that made it. The play-camera stills and the conduit comparison are in `Saved/Pound/Lockdown/`.

- **The performance Step 1 report** (local, the same folder): `pound-perf-step1-2026-12-20.html`, with its folder holding the pictures and `make_page.py`, which reads the numbers from the CSVs. Its contents: before/after screenshots from the same camera at every view, close-ups, difference maps, the Nanite coverage mask, the measurements, the trade-offs and the recommendations. Sean asked (2026-12-20) to keep this format for future substantial visual and performance investigations (`CLAUDE.md` → *Working agreement*).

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

From section 1 and the shell (2026-12-16), all found by scripted play and fixed in the layout, never in the cat:

- **Every required way up is a chain of steps of about 125 or less** (a tap jump). A held jump from the floor straight at a tall face — a two-tier bank — ends in a wall cling.
- **Keep 20 or more clear behind a landing edge.** The grab tests the spot it will land on: an open box 20 from the edge of a bank top made it fail.
- **A table is boarded from a little way off:** it has no face underneath to grab, so a jump from right under its edge goes nowhere. A step up onto a wall shelf wants 80 or less (100 from a trolley clung).
- **A jump across a gap onto a higher top clings and drops** (low kennel to a two-tier top across the alley): put a step in between.
- **Start kennels:** the door stands at 90° and the kennel south of each start is shut, so a neighbour's door never swings across the opening view.
- **The cat cannot climb stairs as steps** (its step is 10, a riser 24.7). A flight is a ramp in collision, about 32°, inside the 44.8° it can walk; the same for the delivery ramp and the fire escape.
- **A tap jump clears a 60-high wall** (the arcade's low wall) and lands on the tree's stone ring; at the fountain it carries over the rim into the basin.
- **A hall's wall beside a storey is built in storey pieces** (ground piece, string course, upper piece), not in 225 tiers, so floors and openings line up on both sides.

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
- **Never judged:** the camera inside hollow things (the drum, the carrier, under the sink, the 181-high plant gallery, the store's opening, the basement crawls) and in narrow places; two or more cats anywhere in the pound; a weaker PC. Nobody but Sean has played any of it.
- Details and numbers of the movement items: `Docs/traversal.md` → *Pound-phase corrections*.

**Parked by Sean on 2026-12-16:** multiplayer testing in the facility, camera edge cases and lower-end hardware. **Paused:** furnishing sections 2–7, designed lighting per section, and any further extensive construction. **Reserved in the shell, not built:** the laundry chute, the Garden scaffolding, the dumbwaiter, collision on the tree's limbs and on the two rainwater pipes, door leaves outside section 1, the Main Hall's front doors.

## 12. Open with Sean, and known issues (2026-12-16)

**Decisions he has not made** (asked in the step 2 report; he committed the shell without ruling on them):

1. **The sun: 25° as built, or 40°.** At 25° most of the Garden's floor is in shade; at 40° about half the lawn is in sun, and section 1's hall and the Main Hall change little. Claude recommends 40°. It is one number (`POUND_SUN`). *(2026-12-20, the lockdown lighting study: a 40° sun puts more sun on the hall floor but none on the trolley bay.)*
2. **The house lamps' shadows.** Frame rate in play fell from about 100 fps with the ground floor alone to 47–120 with the complete shell (Sean's PC, editor viewport size; slowest on the low roofs and from the forecourt into the Main Hall). The measured cause is the 125 shadow-casting lamps, not the number of pieces: with lamp shadows off the slowest views ran at 118 fps against 45, while hiding about 1,000 pieces gained 6–13. Options measured and not applied, because each changes the look: switch lamps off beyond 4,500 (46 → 61–69) or beyond 3,000 (71–117), or distance-field shadows (66–94). Claude recommends deciding when each section gets its own lighting. Instancing is not justified by these numbers ("Avoid premature optimization. Use instancing where measurements justify it."). **Update 2026-12-20 — the packaged build over Steam on two PCs** (`Docs/multiplayer-steam.md` → *The two-PC Steam test*): facing into the Pound, PC1 (RTX 5080) ≈ 45–46 fps with the render thread at 22.10 ms against GPU 7.73 and game 2.56, and 11,945 draws; PC2 (RTX 5070 Ti) 28–32; facing away 135 and 94–96; shadows off ≈ 200 on PC1. Sean called it a significant problem and asked for an investigation — measured, reversible tests only, no permanent change before his review. **Update, the same day: Step 1 accepted.** Nanite on the kit took PC1, facing in, from 44 to 144 fps. The rest of the plan is parked (*Performance investigation* below).
3. **The upper corridor's weak view into the start hall** (§8): accept it, or later open section 1's shut third hatch between the corridor and the plant gallery as the cat's way back down.
4. **The roof monitor's glass** was made clear in the facility map, which goes beyond the east and south windows he approved. The view down from the roof needs it.
5. **Decisions made while building step 2:** the kitchen gave one module to the dumbwaiter shaft; the doors of the stair tower and of the intake moved one bay to meet the landings; the upper passage and the link over the alley; a roof door from the staff room; a rail round the terrace; the pier in the mouth of the delivery bay removed so the ramp can be walked down its middle; lamps in every upper and basement room.
6. **The Old Kennels' crawl is open,** so the place can be walked. How it is hidden is a design matter.
7. **Still unruled from earlier:** the tall volumes and the corridor width (§4), the crawl size, whether the wing tints are subtle enough and the cloister lamps too warm, the tree's stone ring standing on both long sightlines, and section 1's four choices (§8).

**Known issues, none fixed:**

- **The "camera does not pull in" setting does not hold.** The generators ask doors, rails, fences and small hollow props to ignore the Camera channel. Found 2026-12-16: in `Pound_Facility` none of 6,714 static-mesh actors ignores it, neither that map's file nor `Pound_CatHolding`'s contains the setting, and `Pound_RoomKit` lost it when it was reloaded and saved. Probable cause, read from memory of the engine and not tested: a static-mesh component left on "use default collision" takes its collision back from the mesh whenever it re-registers or loads. Probable fix: switch that flag off (or set a collision profile) in the three generators' placement functions, then regenerate the maps. Sean has played both maps in this state.
- **`Pound_RoomKit.umap` shows as modified in git and is deliberately left so** — neither committed nor discarded. Established from the editor log and the two files: Sean opened and played the map on the morning of 2026-12-16; it was unsaved by 07:56; the importer's save-everything step wrote it to disk at 08:31 at the start of the batch 4 import. Same actors as the committed file (340 static-mesh actors, the same lights and player starts); what differs is the camera setting above and some light bookkeeping, 3.4 KB in all. Suggested end: regenerate it from `pound_roomkit.py` when the camera setting is fixed, which replaces both versions.
- **The editor Python tool saves every unsaved package before an import** (`pound_import.start_import`). An unsaved map of Sean's goes to disk with it.
- **Renderer warnings in the complete shell:** "[VSM] One Pass Projection max lights overflow" and "Non-Nanite Marking Job Queue overflow". No shadow fault was seen in about 45 captures. *(2026-12-20: the VSM overflow is still logged once per session by the Nanite build, Sean's playtest included. The job-queue overflow was not logged by any packaged run that day, with or without Nanite.)*
- **Long frames:** none over 50 ms on the frame-rate tour; the longest in two minutes standing in the Garden was 45 ms. The hitches Sean felt every minute or two were the editor's undo history (`Docs/environment-pipeline.md` → *Traps*), fixed.
- **Editor memory** with the facility open: about 4 GB working set, 11 GB committed.

### Performance investigation (2026-12-20)

Asked by Sean after the two-PC Steam test (`Docs/multiplayer-steam.md` → *The two-PC Steam test*). The rules: measured evidence, reversible tests only, no permanent change before his review, and nothing done that hides a warning or lowers quality. Evidence, scripts and screenshots are in `Saved/Pound/Perf/` (README.txt).

**Method — a reproducible baseline.**
- The uploaded Development build (Steam build 27558927, kept as `ArchivedBuilds\Windows_Steam_27558927_2026-12-19`), solo and offline.
- Straight into `Pound_Facility`, 1920 × 1080 windowed, VSync off, CSV profiler with GPU stats.
- The camera is pinned with `BugItGo` (a cheat; a solo game is standalone, so cheats work). V1 = PlayerStart_1 facing into the Pound (`552 2294 152 -10 0 0`) or away (yaw 180). V2 = the holding hall looking back at the kennels (`1200 2600 54 -12 180 0`). V3 = the basement pipe tunnel (`3260 2137 -390 -8 0 0`).
- 2,400 frames per run; the first 6 s after the camera settles are skipped.
- Scripts: `Saved/Pound/Perf/tools/run_perf2.sh` and `analyse_perf.py`.
- Editor PIE tests used the same view. The editor holds PIE at 120 fps, so they are compared on shadow cost, not frame rate.

**What is expensive, and why (PC1, Ryzen 7 9800X3D / RTX 5080):**
- **Facing in: 43.6–46.0 fps.** Render thread 22.9 ms, of which 15.2 ms is waiting for shadow setup on the worker threads (`ShadowInitDynamic`, 12.7 ms). GPU 5.4 ms. 11,865 draw calls, **11,028 of them shadow-depth draws**; the base pass is 86. Facing away: 185 fps. All dynamic shadows off: 240.
- **125 movable, shadow-casting rect lamps.** The engine renders a rect light's shadow like a point light's, a cube of six faces (`ShadowSetup.cpp`). Lamp radius 600–1,700 cm (median 950).
- **6,526 static-mesh components from 91 meshes, none Nanite, none instanced, all casting shadows**, plus 212 non-Nanite loose props. A lamp's sphere takes in a median of 470 meshes, so the CPU builds about 11,000 shadow draws every frame.
- **Lights are culled only by the view frustum, not by walls.** The spawn is at the building's west edge, so facing in, all 125 lamp spheres are in view on every floor (5 facing away). Geometry is already occlusion-culled well.
- **The furnished section costs most:** the 23 lamps of Cat Holding and the Cat Wing (18 %) make half the shadow draws. Furnishing the rest will raise the cost.
- **"[VSM] One Pass Projection max lights overflow":**
  - Cause: more than 16 shadowed local lights reach some pixels (8 % of sampled surface points; up to 24), because the lamp spheres cross walls and floors.
  - Effect: lights past 16 fall back to one unfiltered shadow sample with a large bias (`VirtualShadowMapMaskBitsCommon.ush`) — a quality loss, not the frame-rate cost.
  - Reporting: logged once per session; on screen it reads "0 seconds ago" continuously at the spawn.
- PC2 (i7-12700K / RTX 5070 Ti) is held up by the same render thread on a slower CPU: 28–32 fps facing in.

**Measured options:**

| Test | Result | Look |
|---|---|---|
| MegaLights (`r.MegaLights.EnableForProject 1`, packaged) | **204.7 fps** facing in (4.89 ms); 187.7 at full resolution (`DownsampleMode 0`) | Changes it: blotchy floor noise at half resolution, lost contact shadows (the cat, kennel-door bars). The tunnel is identical. UE 5.8 labels it "Experimental"; it needs hardware ray tracing. |
| Nanite on the 86 opaque kit meshes (editor) | Shadow wait 11.05 → **0.94 ms**, shadow setup 10.48 → 1.22, shadow draws 10,819 → 4,111, GPU unchanged | Identical |
| 102 of 125 lamps off — a stand-in for a room-based lamp manager (editor, PIE world only) | 11.05 → 3.34 ms; with Nanite 0.94 → 0.25 | Identical from that view |

**Recommendations, in Sean's order of approval.** Step 1 was approved, built and accepted on 2026-12-20. Steps 2–5 were parked by Sean the same day ("We're deliberately parking further rendering optimization"); none is approved.
1. Nanite on the opaque kit meshes, through the kit importer.
2. The loose props (Geometry Collections), which are most of the remaining non-Nanite shadow draws.
3. A room-based lamp manager: per client, cosmetic, conservative neighbours.
4. A lamp-radius pass in the generator — the overflow's cause.
5. MegaLights as a separate evaluation, later.

**Not recommended:** raising `r.Shadow.Virtual.OnePassProjection.MaxLightsPerPixel` (hides the warning, costs VRAM, no speed); switching distant lamps off (changes the look); lower shadow quality.

**Step 1 — Nanite on the kit (approved, built, played and accepted by Sean on 2026-12-20; committed as `2e2b239`).**
- **The kit importer owns it.** `Tools/Pound/unreal/pound_import.py`, `NANITE` (constants and comment at the top) and `nanite(names)`; `finish_import` applies the same standard to every future import.
  - The settings: every triangle kept; a fallback mesh with 100 % of the triangles generated on every platform (ray tracing, complex collision, DX11 and other non-Nanite hardware use it); one position step for the whole kit (2^-8 cm), so module seams quantize alike; 15-bit normals, so the Blender bevel shading does not band.
  - Not Nanite: glass and anything not opaque; the loose props' source meshes (step 2); and `NANITE_EXCLUDE`.
- **85 meshes, not 86.** `SM_Pound_Tree_A` is excluded by measurement. Under Nanite its sun shadow drew a jagged streak down the trunk, and its canopy shadow on the colonnade lost its scallops. Finer Nanite detail and finer sun shadow pages did not cure it; the same build with `r.Nanite 0` matched the old look. One instance, so no cost.
- **Materials.** `M_Pound_Master`, `M_Pound_Lens` and `MI_Pound_Lamp` (a base material, despite its name) have `used_with_nanite` saved. A cooked build draws a Nanite mesh in the default material if its material lacks the flag. These three are the only material files committed.
  - **14 instances were also re-saved during the build, and were restored from git before the commit.** The 14: Fabric, DarkGrey, FloorTile, Grout, FloorPaint, Water, Paving, Lawn, Bark, Leaf, Soil and the three lenses.
  - The cause: UE 5.8 lets an instance override its parent's usage flags. When the editor draws an instance on a Nanite mesh before the parent has the flag, it sets the flag on the instance itself (`bOverride_UsageFlags`, `UMaterialInstance::CheckMaterialUsage`) and marks it dirty, and VibeUE's autosave then wrote them to disk.
  - With the parents flagged, those overrides only repeated what the instances inherit.
  - After the restore, `Pound_Facility` was reopened in the editor: no usage message was logged, and nothing was dirtied or re-saved.
  - The packaged Nanite build was cooked with the overrides. They change no shader, because an instance whose flags equal its parent's is not a separate permutation (`HasOverridenBaseProperties`). None of that build's logs, Sean's playtest included, has a missing-usage warning.
  - The rule is in `Docs/environment-pipeline.md` → *Traps*.
- **Checks on all 85.** Triangles, fallback triangles, slots, materials, collision shapes and collision trace flag are unchanged. Nanite triangles equal the source.
- **Bounds grew.** A Nanite mesh's bounds include its coarse cluster levels: millimetres for most meshes, up to +54 cm on the sash frame. The one gameplay reader, the adventure mode's arrival check (`IsNearMechanism`), so keeps a few centimetres more clear of the scale and gates. The map generators do not use mesh bounds.
- **Packaged, measured on PC1** (same method; old build = `Windows_Steam_27558927_2026-12-19`, new = `ArchivedBuilds\Windows`):

  | View | Old fps | Nanite fps | Old ms | Nanite ms | Draws old → new |
  |---|---|---|---|---|---|
  | V1 facing in | 44.3 | 144.3 | 22.6 | 6.9 | 11,865 → 4,675 |
  | V1 facing away | 173.8 | 175.4 | 5.75 | 5.70 | 2,232 → 1,255 |
  | V2 hall | 130.6 | 169.4 | 7.7 | 5.9 | 4,782 → 2,528 |
  | V3 tunnel | 66.5 | 190.2 | 15.0 | 5.3 | 5,186 → 1,475 |
  | V4 Garden | 69.7 | 166.4 | 14.4 | 6.0 | 4,735 → 1,166 |

  - The render thread's wait for shadow setup is now 0.0–0.9 ms (was 1.4–14.8). The frame is now nearly limited by the GPU (4.5–5.6 ms).
  - The remaining shadow draws are the non-Nanite loose props, the cat and the glass.
- **Pictures.**
  - Five views were compared pixel by pixel with the old build. Differences are at the level of two runs of the old build, except the cat's idle pose and a loose box the teleported cat knocks or not.
  - Close-ups of kennel bars and the sash gate are identical.
  - Screenshots: `Saved/Pound/Perf/shots/` (and the step report in `Saved/.Aura/plans/`).
- **Size and memory.**
  - Upload set 723.7 → 725.8 MB (+2.1 MB).
  - CPU memory unchanged (about 1.7 GB).
  - **GPU memory +0.8–1.0 GB at every view.** About 0.35 GB of that is Nanite's 512 MB default streaming pool, which the kit's ~2 MB of Nanite data does not need: `r.Nanite.Streaming.StreamingPoolSize 64` gave back 342 MB with the same frame rate (diagnostic only). The rest is Nanite's fixed buffers.
- **Compatibility.**
  - Nanite needs DirectX 12 with Shader Model 6 (the project's default) on a GPU that supports it. Elsewhere — DX11, older GPUs, `r.Nanite 0` — the 100 % fallback draws instead: the same picture without the speed-up.
  - Consoles and the Steam Deck support Nanite.
  - The VRAM increase matters most for Series S and 6–8 GB PCs.
- **Sean's playtest (2026-12-20, the packaged Nanite build, solo):**
  - About 103 fps round the Lockdown gate (about 45 before) and about 140 in the Garden.
  - "The game feels substantially better," and overall visual quality "remains very good".
  - He saw some Z-fighting, shadow flicker while moving and shadow banding on walls. Whether these are new with Nanite or were already there is not established (below).
  - He accepted Step 1 on that play.
- **Kept:** both packaged builds (`ArchivedBuilds\Windows_Steam_27558927_2026-12-19`, without Nanite; `ArchivedBuilds\Windows`, with Nanite) and the evidence in `Saved/Pound/Perf/`, with the illustrated report `Saved/.Aura/plans/pound-perf-step1-2026-12-20.html`. `PackageDevelopmentBuild.bat` writes into `ArchivedBuilds\Windows`, so rename the Nanite build before the next package.

**Remaining rendering issues and known limitations.** These are recorded for a later investigation and have not been investigated: Sean parked rendering work on 2026-12-20.
- **What Sean saw:** Z-fighting, shadow flicker in motion and shadow banding on walls, new or old not established. Both builds are kept, so the first test is the same spot in each.
- **GPU memory +0.8–1.0 GB.**
  - About 0.35 GB of it is Nanite's 512 MB default streaming pool.
  - The measured candidate fix is a smaller `r.Nanite.Streaming.StreamingPoolSize` in config: 64 MB gave back 342 MB at the same frame rate. Not approved.
  - It matters most on Series S and on 6–8 GB graphics cards.
- **"[VSM] One Pass Projection max lights overflow".**
  - Still logged by the Nanite build, once per session (Sean's playtest included). Cause and effect are above.
  - The measured lead is step 4, a lamp-radius pass. Raising the per-pixel limit only hides the warning.
- **The tree** (`SM_Pound_Tree_A`) stays non-Nanite. Why Nanite drew its sun shadow wrongly is not known.
- **Still not Nanite:**
  - the loose props (step 2), now most of the remaining shadow draws;
  - the cat and the glass;
  - the three opaque kit meshes not placed in `Pound_Facility` (`Bracket_Wall`, `Pipe_112`, `ScaleFigure`). They become Nanite when next imported (`finish_import`).
- **The lamps** are still culled by the view frustum only (step 3). Furnishing more rooms will raise the shadow cost again.
- **Bounds** grew, as above.
- **Measured on PC1 only.** PC2 and the consoles are not measured. Sean is keeping the next two-PC test for when a meaningful set of improvements is ready.

**An incident during the investigation.** The Nanite test, meant to stay in memory, was written to disk by VibeUE's autosave: 86 meshes, 35 material instances and this map. It was restored from git the same evening and verified (`Docs/tooling.md` → VibeUE). The 14 instance re-saves under *Materials* were a later side effect of the same setting.

## 13. The Lockdown — the trolley bay and the goods hatch (milestones 1 and 2, 2026-12-17)

**MUST READ before touching `CatScaleGate.h/.cpp`, `Tools/Pound/loose_props.py`, `unreal/pound_loose.py`, `unreal/pound_lockdown.py`, `unreal/pound_lockdown_check.py`, kit batch 7 or `/Game/Pound/Loose/`.** The first co-operative encounter, inside Cat Holding in `Pound_Facility`. Built on 2026-12-17 in two milestones; Sean played both, approved both and had them committed. Text in quotation marks is from his briefs (see the note at the top of this file).

> **2026-12-21: the hatch no longer works in proportion all the way.** Below, wherever one cat lifts the gate to 64, two boxes hold it at 51, green means 47 or more, or stepping off always shuts it, read *The catch and the counterweight* instead. The rest of this section stands.

### What it is

- Sean's pressure-plate proposal (`Docs/game-direction.md` §10), built on Claude's recommendation as a **scale** and not a switch. A weighing pad on the free floor of the holding hall lifts a vertical gate over the hall's south door **in proportion to what stands on it**: one cat's weight lifts it 64, and a cat passes from 47. Step off and it comes down. The hall's south door is the exit; the aisle's south door has the same gate with no scale and stays shut.
- **Anything loose counts as weight.** A cat on the pad lets a friend out and is left behind; a cat alone drags or knocks loose things onto the pad until the gate stays up (two big boxes hold it at 51). Solo-solvable, quicker with a friend, and open to answers nobody planned: a cat standing in the doorway holds the gate up with its body, and Sean ruled that a feature.
- **Players learn it from physical feedback only:** "no objective markers, numerical weight indicators, progress bars or tutorial text".
- **The fiction (milestone 2):** a trolley bay beside a goods hatch. A loaded trolley on the pad pumps the hatch open hydraulically, so staff carry through with full hands; it shuts when the trolley leaves. The control housing, the ram, the sign, the floor paint and the lamps all say that.

### The design principle (Sean, 2026-12-17 — for every puzzle from now on)

"Design the facility for the humans who operate it. Let the cats discover how to exploit it." After playing milestone 2 he refined it: **"Design the facility for humans, let the cats exploit it, and prioritize readability from the player's perspective."**

- **Say what the staff use a mechanism for before designing the puzzle,** and start from the room and its constraints. The scale and gate became a trolley bay because the pad sits beside the door and the leaf only lifts 135. "Every mechanism should have a believable purpose within the functioning facility."
- **The staff test for every added part.** He cut a proposed needle gauge on the scale: staff would not need it in normal operation, and the lamps, the moving deck, the ram and the gate already say enough. An extra indicator is added only when looking in the engine shows a real visibility problem.
- **Where a believable mounting and the player's view disagree, the player's view wins.** The lamps were first hung at a person's eye level; from the play camera they sat too high and he had them lowered (*Where it stands*, below).
- **Everything is diegetic.** Visual languages in use: **safety yellow** for cat traversal openings and safety details, kept scarce (here, the gate's bottom rail); **red / amber / green lamps** for a mechanism's state from the cat's point of view; **the faded blue conduit** for the line that joins a control to the thing it moves, with neutral clips and housings; ordinary plumbing stays neutral; floor paint stays low in contrast.
- Lamps in the future blackout: he will "establish emergency backup power" when the lockdown sequence is designed. Do not design round it now.

### The parts, and the numbers a player feels

All in `Source/CatVentures/Public/CatScaleGate.h`. The numbers are the classes' defaults; the generator sets only what depends on the meshes, plus the lamp values.

| Class | What it does | Numbers |
|---|---|---|
| `ACatLooseProp` | An unbreakable one-piece Geometry Collection a cat can carry by mouth, push and swat; tag `HeavyProp`. It starts **asleep**, so every machine has it exactly where it was placed, and the server wakes it when a cat comes near. It replicates so the prop sync tracks it (`Docs/match-destruction.md` → *Intact props are server-authoritative*) | `Weight` in cats = mass / 100 · `WakeRadius` 150 · push-out speed for bodies that start overlapping capped at 12 cm/s |
| `ACatScalePlate` | Every tick the server counts the grounded cats whose feet are over the deck and the loose props whose centre is over it and that no cat is holding, into one replicated `Load`. The deck sinks on a spring; that is cosmetic, per machine | `CatWeight` 1 · deck rests at 12 and sinks 9 × (Load / 2)^0.5 · spring 3 Hz, damping 0.45 |
| `ACatSashGate` | Height = `Load` × `LiftPerUnit`, one replicated `Height`. Coming down, the server sweeps under the leaf and **rests it on whatever is there** (a cat, a box); it never presses down. On each machine the leaf bounces a little on stopping and on shutting (upward only), and the `Rod` component (the ram's rod and lift arm) rides with it. `GetGateState()` gives Shut / Partial / Passable | `LiftPerUnit` 64 · `MaxLift` 135 · up 70 cm/s, down 45 cm/s · `PassableClearance` 47 (the cat's capsule top is 46.2) · bounce 2.2 / 1.0 |
| `ACatGateIndicator` | Three lenses in one housing and a small spill light. Each machine reads its own gate: **red** shut, **amber** up but under 47, **green** a cat fits — right while the gate moves, settles and rests on something. Nothing replicated. The lamps fade like filaments and the green one flashes once when it is first reached | fade 0.12 s · flash × 2.6 for 0.45 s · class defaults 12 / 0.3 / 5 cd; **the generator sets lit 5.0, dark 0.08 and a 1.4 cd spill placed inside the housing**, tuned by eye in the hall's daylight |
| `UCatPoundEditorLibrary` | `BuildLooseCollection`: builds a Geometry Collection from a kit mesh (editor only; `Docs/environment-pipeline.md` → *Loose props*) | |

Measured in play: a cat on the pad, load 1.00, deck down 6.4, gate 64. One big box, 0.40, gate 25.6, amber. Two, 0.80, gate 51.2, green. A gate coming down on a cat rests at about 48 and the cat walks out from under it.

**Loose props.** `Tools/Pound/loose_props.py` is the one table, 100 = one cat: bottles 6; bowl 8; wide bowl, folded towel and tub lid 10; wet-floor sign 15; bowl stack and open box 20; small box, towel stack and bucket 25; tub 30; the big box 40. `pound_catholding.py` places every furnishing whose kind is in the table as an `ACatLooseProp`: 212 in `Pound_Facility`. Identical things behave the same (Sean). The weights and the gate's speeds are accepted provisionally.

**`CatBase` changed in one place** (`UpdateBulldozerPush`): a `HeavyProp`-tagged prop is no longer charged, it is bump-pushed at any speed (`Docs/catbase.md` → the physics bumper).

### Where it stands (block coordinates of section 1)

- **The scale** at (827, 935), turned 90°, on the only free floor between the hall table, the linen trolley, the south table and the south rack. **The gate** at (562.5, 1140), on the corridor face of the south wall; the locked one at (1237.5, 1140). The hall's south door leaf is not placed in the facility: standing open, it hid the gate.
- **The conduit** runs from the scale's junction box across the floor and up the door's east jamb to the control housing (underside at 300). Pipes and elbows are the **faded blue**; clips and the housing are neutral. Sean chose it from a three-way comparison (neutral, muted teal, faded blue): "The teal is too visually dominant under our lighting." `POUND_CONDUIT = "neutral"` or `"teal"` builds the two he turned down.
- **The indicators, all three with their underside at 62: lamps at 74, 90 and 106.** Hall side clamped to the conduit's riser; corridor side on the corridor face of the column beside the door; the third by the locked aisle gate, always red (what "shut" looks like before anyone has found the scale).
  - *Why the riser and not the column, as his concept had it:* from the scale the south rack hid the column. On the riser the pad looks straight at it, so no indicator was needed at the scale.
  - *Why so low:* they were first built at a person's eye level (underside 236 and 200). After playing he found them too high from the gameplay camera and gave "approximately 90–110 cm above the floor as an initial reference": the player should see the lamps and the opening under the gate together. Checked from the play camera at a middle lamp of 100 and of 90: in the hall both read; in the corridor the wall behind the cat pushes the camera in close and low, and at 100 the top lamp left the screen. At 90 the corridor view holds green and amber whole and most of red. `POUND_LAMPS_Z` tries another height.
- **The ram** on the door's west jamb, hall side. **The trolley sign** on the column, at a person's eye level (190). **Floor paint:** a trolley in the lane a cat comes down from the hall, and four corner marks round the pad, three of them half hidden under furniture. He approved them as they are and wants the furniture left where it is.
- **The linen trolley the sign means does not move;** its towels are the removable load. A pushable trolley would be the heavy two-cat drag, which is not approved.

### Sean's rulings (2026-12-17)

- **After milestone 1:** "very happy with the result". It feels fairly easy, and that is right for an opening encounter: **no difficulty changes until fresh players have been watched.** A cat holding the gate up for another with its body is a feature. Keep wedging with objects and other unplanned answers where practical. Loose props are unbreakable for now.
- **After milestone 2:** very happy; "The service entrance feels much more integrated into the facility". Approved as built: the ram (he missed it on his first playthrough and appreciated it on the second — leave it), the three-state lamps, the red lamp on the locked aisle gate, the lamp spill, the settle, the floor markings and the sign. Keep the eight silent sound hooks. Two adjustments, both made: the blue conduit and the lower lamps. "consider Milestone 2 complete for this stage."
- **Not approved, by his word:** a lockdown sequence, more rooms or encounters, a heavy two-cat drag, staff AI, anything supernatural, menus, packaging, unrelated movement or environment changes.

### Checks on record (2026-12-17, scripted play — `Docs/scripted-testing.md` → *The Lockdown check*)

- **One cat:** none of the 212 props moves before a cat comes near; a cat on the pad lifts the gate to 64; a shut gate stops a cat; the gate rests on a cat at about 48 and the cat walks out; one box, amber at 25.6; two boxes, green at 51.2, and the cat walks out with nobody on the pad. The ram's rod is at the leaf's height at every step.
- **Listen server and a client:** the load, the deck and the gate at rest are the same on both; the lamps are the same at all 22 steps of every run; boxes at rest within 0.1 cm; the gate up to 2.7 cm apart while it moves; no network warnings.
- **Not tested:** wedging the gate with an object (the same code path as resting on a cat); real latency (play-in-editor only); more than two cats; fresh players.

### Known issues — parked by Sean for a dedicated assessment before Playtest 2

- **A client's dragged box can hang back on that client** while the server's copy follows the cat. In five scripted two-player runs the gap at release was 158 (the pose was rejected and the box glided 205 to the server's place), 37, 3, 10 and 78 cm. At 78 the server adopted the client's place, so the box ended short of the pad and that run's last steps went differently. Both machines agreed afterwards every time. It is prop-sync work (`Docs/match-destruction.md`). **2026-12-19:** assessed — mostly the old head-aimed grab, fixed by Fix 2 (`Docs/catbase.md`); after Fix 2B a lagged guest completed the Lockdown with its copies 0.03–0.06 cm from the server's.
- **The prop sync sends at most 48 poses a tick (RV-09).** With 212 loose props in one room, more than 48 moving at once will outrun it. **2026-12-19:** Fix 1 makes the server send only what each client's connection will carry and catch late joiners up (2–4 s at any count); bursts of 80 converge (`Docs/match-destruction.md`). The 50 props without collision remain (restoring them: Sean's direction, separate approval).
- Dragging the big box is slow, about 60 cm/s. Props ease out of authored overlaps at 12 cm/s when first woken (27 pairs of section 1's dressing start overlapping, by up to 7).
- Round the pad and in the corridor the play camera is pulled in close by the furniture and the wall behind the cat.
- The Chaos HUD still shows *(gone since 2026-12-19 — `Pound_Facility` runs the adventure mode)*. There is no sound.

### The catch and the counterweight (2026-12-21, built, played and approved by Sean)

**What it does.** The scale alone lifts the hatch only as far as a catch, too low for a cat. Enough weight for half a second and the catch takes it: at that moment the room clears, the ram drives the leaf on to 135, and it stays there for the rest of the adventure whatever is on the scale. The question the puzzle asks is "how do we get enough weight onto the scale?".

| Number (`ACatSashGate`) | Value | Why |
|---|---|---|
| `CatchLoad` | 1.17 cats | one cat alone is not enough; a cat and one big box (1.40) or two cats are |
| `CatchHeight` | 40 | under the 47 a cat needs, so nobody leaves before the room clears |
| `LiftCurve` | 1.6 | height = 40 × (load / 1.17)^1.6: one cat lifts it 31 |
| `CatchHoldSeconds` | **0.5** | first 0.5, then 1.0, and back to 0.5 after Sean's second playtest ("too long"). Counted from the leaf reaching the catch, 0.13 s after the weight lands |
| `DriveSpeed` / `MaxLift` | 50 cm/s / 135 | the ram, once caught |

- **A stall is not holding.** One frame adds at most 0.1 s to the hold. The host hitches for about 0.35 s when a player drops out, and before this that one frame could finish the hold.
- **Lamps:** red shut, amber lifting or not enough, green **caught**.
- **The room** clears because `ACatLockdownArea::ExitGate` is latched; no rule looks at where the cats are any more.
- **After a debug reset** the catch re-arms only once the weight has come off the scale.

**The counterweight** (`ACatGateCounterweight`, blocks by `pound_lockdown.py`) stands in a guarded mast west of the hatch. The gap between the yellow weight and the yellow stop is the weight still missing: 80 with nothing on the scale, 18 with one cat, 0 at the catch. Then the stop gives way and the weight goes to the floor.
- **Two to one:** the gate hangs on a travelling sheave, so the weight moves twice as far as the gate and the gap is large enough to read from the scale. The weight lands before the gate is fully up; a take-up reel on the head stands for the slack rope.
- **It decides nothing.** Each machine works it out from its own gate's height, so nothing is replicated for it and late joiners and resets come out right.
- **Collision:** only one still box, matching the visible mast; the moving parts have none. The camera ignores it.
- **Why there and why so chunky:** the camera on the scale looks along this wall at about 30°. Flat marks on the door's jambs (the first version) could not be read from the scale; things that stand out from the wall and move up and down can.
- It is **a working prototype in plain blocks.** Finished shapes, a landing bounce and dust, and sound come later.

**Sean's verdict (second playtest, 2026-12-21):** it looks great, the gap communicates the need for more weight, the mechanism feels believable and the clearing feels rewarding. **Accepted for now:** a player who runs straight through the hatch can miss part of the room's change (the quickest is out 0.3 s after the catch, a sprint from the scale takes 1.4 s). To be judged again when the environmental audio and finished lighting transitions exist.

**Checks on record, with the 0.5 s hold:** solo 19 of 19 steps, two players 19, mast 9, ramming 18, rushing the door 10; the Lockdown check 11 of 11 with one cat and 12 of 12 with two. **Not tested:** Steam, a packaged build, real latency, more than two cats, props thrown at the mast, the frame rate. Reports: `Saved/.Aura/plans/cat-holding-catch-m1-2026-12-21.html` and `cat-holding-counterweight-2026-12-21.html`.

**The order Sean gave for later, none approved to build:** the kennel release, then States M2 (permanent emergency fixtures, with rotating red beacons and a steady emergency light under them), then States M3 (transitions and audio).

### The first integrated gameplay pass (2026-12-21; played by Sean the same night)

**What it is.** Cat Holding from a shut kennel to the open hatch, in one go: the highlight, the 50 props restored, the kennel release, permanent emergency fixtures, the transitions with their sound hooks, and the opening that joins them. All six milestones were approved in advance (his brief of 2026-12-21). Report: `Saved/.Aura/plans/cat-holding-integrated-2026-12-21.html`. Where this section and *States M1* below differ, this one is right.

**The sequence** (`ACatOpeningDirector`, server only, placed by `pound_lockstates.py`; seconds are its properties).

| Stage | Seconds | What happens |
|---|---|---|
| Ordinary | 14 | Operational light, every kennel shut, one cat in each occupied kennel. Moving, looking and meowing work |
| PowerCut | 4 | The working lights fail. Daylight only; the indicators and the strikes' lenses go dark |
| Emergency | 8 | The beacons wake one after another (0.16 s apart); the alarm begins |
| Done | - | The evacuation circuit trips and all 31 doors swing open. From here nothing is timed |

Then the players leave when they like, solve the scale, and the room clears round them. The director never runs again because someone joins: a joiner gets the stage the world is in.

**The kennel release** (`CatKennelRelease.h/.cpp`; doors by `pound_catholding.py`).
- **Connected: all 31 fixed kennels in the nine banks,** occupied or not. They are built in and wired: a blue conduit up each column, a relay box on the cap, a strike at every latch. Staff must be able to empty the block from one place, and a circuit cannot know who is home. The portable carriers have no wire, so they stay as they are. (Sean: "regardless of occupancy. This supersedes the occupied-only wording in Opening 03.")
- **One replicated number,** the server time of the release. Each machine swings its own doors from it, so they agree without streaming. More than 4 s late = shown open at once.
- **Each door differs a little:** delay 0.10-1.05 s, speed, bounce and final angle (80-88 degrees; the north bank's 101). The values are the same every build.
- **A door waits for a cat in its way, opening or shutting,** and goes on when the cat has moved. It remembers who it waits for: without that it crept the last degree on uneven frames, touched the cat, took it for one leaning on the bars and shut through it.
- **The closed kennels hold.** The invisible plugs are gone; the leaf itself blocks. A mantle or a wall transfer that would cross a shut door is refused (`ACatKennelDoor::CrossesClosedDoor`).
- **It never clears the lockdown.**
- **Arrival:** while the kennels are shut, each newcomer gets a free kennel. After the release they arrive beside a friend, as before.

**The fixtures** (kit batch 8; `ACatAreaLight`).
- **13 rotating beacons,** 9 in Cat Holding and 4 in the corridor, on walls, columns and ceilings: a cage, a red dome, a turning reflector. A steady part (0.24) keeps the room red between passes; a soft beam (0.76) turns through it at about one turn in three seconds, each at its own speed and start.
- **How the beam is cheap:** the lamp and its shadow map never move. A light function turns the picture it shines through, and the engine keeps those in one small atlas (`Docs/environment-pipeline.md`, *Traps*). No moving shadow-casting light was added.
- **On clearing** the red goes out and the reflectors coast to a stop over about 3.5 s.
- **One standby fitting,** in the store, the only room of this wing with no window or door light. Warm, 4 cd, lit in Lockdown and Cleared.
- **Operational** is cold, hard working light: 6400 K, about 2 lux at the floor whatever the ceiling height.

**Two brightness faults, independent of each other.** Both make the picture brighten and dim in the cleared hall, so the first was taken for the whole of what Sean had seen. It was not: he found the second on 2026-12-22.

| | Fault 1: exposure through the walls | Fault 2: the grab highlight |
|---|---|---|
| **What sets it off** | the camera comes within 130 cm of a wall shared with a room of another value | anything is lit for grabbing, so the CAT's turning or walking does it, wherever the camera is |
| **States** | Cleared only | all four |
| **Size** | up to 0.8 stops | 0.3 to 1.0 stops over the whole picture |
| **Cause** | the neighbours' exposure volumes reach through the walls | `PP_GrabHighlight` applied the exposure to the picture twice |
| **Fix** | three exposure volumes, `build_rig` in `pound_facility.py` (`7a83556`) | one line in the material, `pound_highlight.py` (2026-12-22) |
| **Check** | `pound_exposure_check.py`: the camera turns | `pound_highlight_light_check.py`: the cat turns |

**Fault 1: one exposure value cannot leak into the next room (2026-12-21, after Sean's first play).**
- **What was seen:** in the cleared hall the picture brightened and dimmed again with the camera.
- **Cause, reproduced with a cat standing still and only its camera turning:** every room's exposure volume reaches 130 cm past its walls. The neighbours stayed at EV 0.90, so once the hall had cleared to 0.45, a camera within 130 cm of a shared wall was drawn back towards 0.90: up to 0.4 stops darker at the hatch, 0.7 at the south wall, 0.8 at the laundry wall, and nothing in the middle of the room. It had been there since States M1. Not the lights, the reflections or the indirect light: with the reach taken away the same views were level, and lighting settled within a second of a turn.
- **Fix** (`build_rig` in `pound_facility.py`, three volumes, no C++): Cat Holding's own volumes win inside its walls (priority 2) and reach out only 15 cm, half a wall. A small one behind the hatch reaches 75 cm into the corridor, so walking through eases the change over about half a second; without it the change landed in 0.15 s.
- **After:** the same 24 turns are level to 0.01 stops; all four states match the earlier stills to 0.05; the three-second clearing is unchanged; so is the frame cost. Check: `Docs/scripted-testing.md`, *The exposure check*.
- **What remains, by design:** the hall and the corridor hold different values, so within 75 cm of the hatch on the corridor's side the picture still changes with the camera.
- **For the next area that clears:** give its volumes the same treatment in `build_rig`, or this comes back.
- **Checked again on 2026-12-22,** after fault 2 was corrected: 24 turns, level to 0.01 stops. Nothing of this fix was touched.

**Fault 2: lighting an object no longer darkens the room (2026-12-22, found by Sean).**
- **What he saw:** the camera still, the cat turning about 120 degrees by the trolley bay: the room dims and brightens. The open box beside it lights and goes out as the cat turns.
- **Cause:** the highlight redraws the whole picture to add its line. The engine multiplies such a material's output by the exposure, so the picture has to be divided by it on the way in; the ordinary texture node does that by itself, and the call used in this shader does not. While anything was lit the picture carried the exposure twice. It had been there since the highlight was built.
- **Why the first check missed it:** it turned only the camera, and compared each view with itself.
- **Fix:** the missing division. Line, tint, strength and fades are unchanged, and so is every light in the room.
- **After** (all four states): lit or not, the room holds to 0.00 stops through a full turn of the cat, and to 0.02 through each fade, from one object to the next, and hopping between two. The three-second clearing is the same with something lit as without, to 0.03 stops.
- **The line itself** reads as before in shade and on boxes in the sun. **On a white bowl on a white top in full sun it is faint, as it was before;** the approved look was not changed to help it.

**The restored props.** The 34 `Bowl_A` and 16 bottles have collision again. A bowl weighs 0.08 of a cat and a bottle 0.06, so they cannot stand in for the box. The kennel bowls rest inside; none traps a cat.

**Sending props home** (`cat.Puzzle.Reset`, `UCatPropSyncComponent::ReturnAllHome`) uses the lost-prop recovery. It wakes a prop first: a sleeping body takes the switch to kinematic without ever reporting it, and was isolated after 5 s. A prop sent home on request can no longer be isolated for failing to hold still.

**Commands** (host; the ` key).

| Command | What it does |
|---|---|
| `cat.Opening.Auto 0` | sessions start in the ordinary Lockdown with the kennels open. `-1` = normal (the opening), `1` = always the opening. Lasts until the editor closes |
| `cat.Opening.Skip` / `Play` / `Status` | go straight to Lockdown / everything back to the start and play again / where it is |
| `cat.Puzzle.Reset` | hatch, lockdown and every loose prop as at the start; cats and kennels stay |
| `cat.Kennels.Release` / `Reset` / `Status` | the doors alone |
| `cat.Lockdown.Set <Area> <Operational, PowerFailure, Lockdown or Cleared>` | one area; also `Clear`, `Reset`, `Show`, `Status` |
| `cat.Grab.Highlight 0/1` | the line |
| `cat.Sound.ShowHooks 1` | writes each sound's name in the world where and when it would play |

**Checks on record** (play-in-editor, `Docs/scripted-testing.md`, *The integrated pass*).
- **Whole encounter with real input:** one, two and four cats, kennel to corridor and back. Every machine agreed on every stage.
- **Players leaving and coming back** in each stage of the opening, four players: each got the current state within about a second, and the opening never restarted.
- **Shut kennels:** no cat got out or in, in 32 tries from inside and 62 from outside. The same approaches at open kennels got in 29 times of 31, so the check can fail.
- **Regression:** catch suites 75 of 75 steps, Lockdown check 11 of 11.
- **Highlight:** 38 solo and 19 guest presses at a lit object took that object; nothing unlit was ever taken.
- **With all 31 doors open** every part of the room still has a floor route wider than a cat.

**Cost** (editor, medians, the same four views before and after). Lockdown: render thread +0.5 to +1.4 ms, GPU +0.2 to +0.8 ms. Cleared: GPU +0.1 to +0.4 ms. No transition gave a frame over 16.7 ms. The game thread read higher too; most of that is the editor's own interface, 0.1-0.3 ms is ours. **Not measured:** a packaged build, PC2.

**Sean's first play (2026-12-21):** it "felt good" and he is happy with the direction. The biggest missing element is sound and music, which he and Codex develop creatively in a separate session; no audio work here until then.

**Provisional still, not ruled on one by one:** the stage lengths (14 / 4 / 8 s, doors at 26 s), the working light's coldness, the beam's strength and speed, the doors' liveliness, the siren's timing.

**Known limits:** folded towels in the linen trolley creep up to 5 cm after a reset. One `cat.Puzzle.Reset` hitched for 0.67 s and did not in three repeats; cause unknown. Nothing beyond the corridor has lockdown states. Three players were not run on their own; one, two and four were.

**Not tested:** Steam, a packaged build, PC2, real network conditions beyond 50 ms of simulated lag for the highlight.

### Sound — the hooks, and the files wanted (for the audio milestone)

Eight `USoundBase` slots exist on the placed actors and are empty. Each machine plays them from what its own scale and gate do, so nothing more is replicated: put an asset in a slot and it plays.

| Slot | When it fires | What to record or source |
|---|---|---|
| Scale · `LoadSound` | weight comes onto the deck; louder for more | a steel plate taking weight: a short creak with a low hydraulic sigh. 3 variants |
| Scale · `UnloadSound` | weight leaves | the spring letting go: a lighter creak and a tick. 2 variants |
| Gate · `StartSound` | the leaf starts to move | a valve opening and the leaf taking up its slack. 2 variants |
| Gate · `MoveLoopSound` | while it moves | a low hydraulic hum, the bars rattling faintly in their guides. 1 loop, about 2 s |
| Gate · `StopSound` | it stops anywhere above the floor; scaled by how far it travelled | a clunk and a short settling rattle, to go with the bounce. 3 variants |
| Gate · `ShutSound` | the bottom rail lands | heavy steel on a rubber strip, then the bounce. 2 variants |
| Gate · `PassableSound` | the leaf first clears a cat's height | one distinct mechanical latch clack: the confirmation that goes with the green flash. 1 |
| Indicator · `RelaySound` | the lamps change | a relay click. 2 variants |

**Added by the integrated pass (2026-12-21), all empty.** Everything goes through `CatSound` (`CatSoundHook.h`), so an empty slot still reports itself: `cat.Sound.ShowHooks 1`.

| Slot | When it fires | What to record or source |
|---|---|---|
| Area · `VentilationLoop` | Operational | air through big ducts: the building's normal breath. Its absence is the power cut. 1 loop |
| Area · `FluorescentLoop` | Operational | a tube hum, faint. 1 loop |
| Area · `PowerCutSound` | the power fails | a heavy contactor dropping out, the fans running down. 1 |
| Area · `EmergencyPowerSound` | Lockdown begins | a distant generator catching, relays. 1 |
| Area · `AlarmLoop` | the first 15 s of Lockdown | a tired institutional siren, urgent, not frightening. 1 loop |
| Area · `AlarmReminderSound` | every 22 s after that | the same siren further away, one short call. 2 variants |
| Area · `AlarmWindDownSound` | the area clears | the siren losing its motor. 1 |
| Area · `ClearedSound` | the area clears | the room letting go: quiet, warm, no fanfare. 1 |
| Beacon · `RelaySound`, `MotorLoopSound`, `SpinDownSound` | it wakes; while it turns; when it coasts | a click; a small geared motor; the motor running down. 2 variants, 1 loop, 2 variants |
| Kennel circuit · `TripSound` | the release | one big relay for the whole block. 1 |
| Kennel · `StrikeSound`, `SwingSound`, `SettleSound`, `LockSound` | the latch lets go; the door moves; it comes to rest; it is shut again | a solenoid clack; a hinge; a light steel rattle; a latch. 3-4 variants each: 31 go in one second |
| Gate · `CatchSound`, `RamLoopSound` | the catch takes the hatch; the ram drives it to 135 | the key sound of the puzzle: one heavy, final clunk; a hydraulic push. 1 and 1 loop |
| Counterweight · `PulleyLoopSound`, `WeightOnStopSound`, `WeightLandsSound` | the weight moves; meets the stop; lands | cable over a sheave; iron on iron; iron into a cradle. 1 loop, 2, 1 |

**Not wired — each needs a small hook first:** loose props hitting things, by material (cardboard thud, plastic tub knock, steel bowl clang with a ring, bucket clatter, bottle tock, towel flump: 2 or 3 each, about 15 files); props dragged along the floor (cardboard on tile, plastic on tile: 2 loops); **the meow**, which is silent today (3 variants); room tone for the hall and the corridor (2 loops). About sixteen files for the mechanism and twenty or so more for the rest.

### Running it

- Rebuild the zone alone: `import unreal; POUND_ZONES = ["Lockdown"]; exec(open(r"C:\Projects\CatVentures\Tools\Pound\unreal\pound_facility.py").read())`. Rebuild section 1 with it (`["CatHolding", "Lockdown"]`) after staging anything in the editor: it puts every prop back.
- After a kit prop mesh or a mass changes: run `unreal/pound_loose.py`, then rebuild `CatHolding`.
- A reflected C++ change needs the closed-editor build (`CLAUDE.md` → *Build & Development*).
- Play it by script: `Docs/scripted-testing.md` → *The Lockdown check*.

### The lockdown states — States M1 as built (2026-12-21)

**What it is.** Cat Holding and the cat corridor start in Lockdown. Cat Holding clears once, for the rest of the adventure; the corridor has no puzzle yet and stays in Lockdown. The rest of the cat wing and the upper floor keep their lighting. Report: `Saved/.Aura/plans/cat-holding-states-m1-2026-12-21.html`; stills and profiles in `Saved/Pound/LockStates/`.

**Sean's rulings (2026-12-21, from his brief).**
1. **Completion:** all participating cats outside at the same time for about 1 s; a player who leaves stops counting; Cleared holds for the adventure. **Superseded the same day:** the room now clears when the catch takes the hatch (*The catch and the counterweight*, above).
2. **The hatch** latches fully open at 135 when the room clears, permanently.
3. **Light:** Lockdown is the 160 cd red at EV 0.9. Cleared eases to EV 0.45 over about 3 s with the warm pool on. He confirmed later that day that the warm pool is **off** in Lockdown.
4. **The gate's lamps** are always powered.
5. **Rooms without windows** get a dim, warm standby light, in the end from believable fittings.
6. **The siren:** about 15 s of urgency, then quieter, intermittent, distant; it winds down when an area clears. Audio is deferred.
7. **Lockdown is the default** for areas not cleared, introduced as they are developed.

**How it works** (`CatLockdownArea.h/.cpp`, placed by `unreal/pound_lockstates.py`, zone `LockStates`).
- **`ACatLockdownArea`,** one per area, always relevant, replicates its state and the server time it changed. Each machine switches its own lights from that. A change more than 2 s old when it arrives (a late joiner) is shown at once.
- **What belongs to an area is what stands inside its room boxes:** the house lamps, the ceiling fittings' lamp faces, the exposure volume and the `ACatAreaLight`s. A lamp tagged `LockdownAmbient` (the warm pool, tagged by `pound_catholding.py`) is off in Lockdown and on in Cleared.
- **`ACatAreaLight`:** 13 temporary emergency fittings (red spot lights, 9 in Cat Holding and 4 in the corridor) and one standby light in the store.
- **The completion rule in M1 (retired the same day; the code is in `d978816`):** the server looks at the cats ten times a second. A cat is inside while its capsule touches a room box; the doorway counts to the far face of the leaf.
- **The latch:** `ACatSashGate` replicates `LatchTime`; a latched leaf is driven to 135 and stays.
- **Debug:** `cat.Lockdown.Status`, `Clear`, `Reset`, `Set <Area> <Operational|Lockdown|Cleared>`, `Show`. Operational is the lighting as it was before M1.

**Checks on record** (`Docs/scripted-testing.md` → *The lockdown states check*; play-in-editor).
- **One cat 11 of 11 steps; a listen server and a client 19 of 19,** including the doorway, backtracking, a disconnect and two late joins. Two earlier two-player runs failed at the late join (17 and 18 of 19), before the check and the net priority were corrected.
- The room cleared 1.00 s after the last cat was out. A late joiner showed Cleared and the leaf at 135 after 0.05 s of the map's defaults.
- The Lockdown check of 12-17 gave the same results with Cat Holding set to Operational. In the two-player run the client's dragged box hung back once (the parked prop-sync issue).
- **Not tested:** Steam, a packaged build, real latency, more than two cats.

**Cost** (editor play session, V1 view, medians): as built before M1 GPU 5.41 ms and 4,215 shadow-depth draws; Lockdown 4.44 and 2,951; Cleared 4.23 and 2,462.

**Limits of M1, most since dealt with by the integrated pass.** The fittings are stand-ins and the standby light has no fitting (M2). The red goes out at once; Lumen's bounce light follows over a few seconds. The corridor's red is denser than the hall's. The trolley view measures slightly brighter than the reference still (mean 58 against 50 of 255, with a slightly different framing). No sound slots (M3).

**The kennel release has since been built** (*The first integrated gameplay pass*, above). As first described: the evacuation system opens every connected kennel, occupied or empty. It does not clear Cat Holding. The closed kennel meshes carry invisible collision blockers that will need replacing.

### The lockdown states — investigation (2026-12-20; the study behind States M1)

**Sean's direction (pasted brief of 2026-12-20; design direction, not build approval).** The facility has three environmental states, and light tells players how far they have progressed through the interconnected facility, with no HUD markers.
- **Operational.** Hard white fluorescent light and ordinary shelter operations; daylight is still present.
- **Lockdown.** Fluorescents off, red emergency lighting on, daylight remains, sirens sound. The blue conduit, the scale, the gate and the clearance indicators must stay readable.
- **Cleared.** The local emergency lighting goes out and the siren winds down. Fluorescents stay off; daylight and ambient light remain. Looking back, players can see which areas they have cleared.

**How an area clears.**
- **An area clears its lockdown when all its puzzles are solved.**
- **Cat Holding's provisional rule:** all participating player cats have physically left the room through the escape route (solo: the one cat). Sean restated it at the end of the day.
- **From the production record (`DECISIONS.md`, 20 Dec):** gate height alone never clears the room, there is no manual release, and the first cat out can still help the others.
- **Keep:** the scale mechanics, the creative solutions, and the problem of getting the last cat through.
- **Under evaluation:** the hatch rising fully and locking open once the room clears.

**Sources read.** Both are in the production folder:
- Art Direction Bible 04: three benchmarks of the trolley-bay view, and "separate the gate from the room".
- Opening 03: eight beats in 66 s; a 4-second power cut, daylight only, comes before the steady red and the siren.

**What exists.**
- **Lamps.** Cat Holding has 12 movable rect lamps, all shadowed:
  - in the hall, three 12 cd fill lamps under the 900 ceiling, plus a warm 320 cd pool (`Lamp_4`) high over the south-west corner;
  - one or more each in the aisle, laundry, wash room, store and plant gallery.
  The cat wing has 18 more.
- **Daylight.** One sun at 25°, a real-time sky light, and an exposure locked at EV 0.9 in each room. Today's look is mostly daylight, so it is nearer Cleared than Operational.
- **Not enough for the three states:**
  - the kit has no emergency light fitting;
  - the ceiling fitting's lamp face (`MI_Pound_Lamp`, unlit) glows whatever the light is doing;
  - Operational needs brighter, whiter working light, with about three more fittings in the hall;
  - the store has no windows, so it is black with its lamp off.

**The lighting study.** It was run in a throwaway copy of the map, deleted afterwards, with stills at the measured play-camera framing.
- **Lockdown.**
  - The fluorescents go off. Eleven red spot lights go on in section 1 and the corridor.
  - The hall's four fittings sit high on the walls (380–420 cm): 160 cd, reach 900, cones 62°/15°, colour 1.0 / 0.02 / 0.012. The small rooms use 50–60 cd and the store 20 cd.
  - **Sean's preferred reference (2026-12-20): the darker, dramatic 160 cd treatment at the committed exposure (EV 0.9),** stills `l2_trolley` and `l2_wide`.
  - Claude had proposed the same lights at a shared lights-out exposure of EV 0.45; Sean did not choose it.
- **Readability.** The blue conduit stays blue under red light, and the green and amber lenses read. A red lens in red light is the weak case, so keep the red fittings high (3.5–4 m) and at least 2 m from any gate lamp.
- **Cleared.**
  - With the lamps simply off, the trolley bay is grey in the south wall's shade.
  - The bible's warm patches return only if the warm pool stays on as ambient light (shown at EV 0.45).
  - A 40° sun (decision 1 in §12) does not reach the trolley bay.
- **Rooms without windows.** A dim, warm, unshadowed standby light of 3–6 cd, once the room has cleared.
- **The opening.** From the start kennel through Operational → power cut → Lockdown, the cut is gentle because the hall is daylit. Hold the exposure through the cut, then ease it.
- **Measured.** These come from an editor play session from the V1 view; the editor caps play at 120 fps, so compare costs, not frame rates.

  | Lighting | GPU (ms) | Shadow-depth draws | Shadow wait (ms) |
  |---|---|---|---|
  | As built | 5.50 | 4,218 | 0.83 |
  | Lockdown | 4.50 | 2,179 | 0.46 |
  | Operational | 6.33 | 4,951 | 1.02 |

  - Lockdown costs less than today: a spot light needs one shadow view, a rect lamp six.
  - Operational exists only in the opening.

**Proposed design (not approved).**
- **Completion.**
  - **The volume:** hall, aisle, rooms, plant gallery and ducts, from floor to roof.
  - **The rule:** the server counts the room clear when every player cat in the game is outside that volume at the same moment, for about a second, and then holds Cleared for the rest of the adventure.
  - **When a cat counts as out:** only once it is fully past the leaf, so a cat holding the gate up with its body is inside.
  - **Disconnects and joiners:** a disconnected player stops counting. Late joiners arrive beside a friend, under the existing rule.
  - **Other ways out:** section 1's only open way out is the hatch; M1 checks the boundary has no other.
- **Latch (recommended).**
  - **What happens:** when the room clears, the ram drives the leaf to its full 135 and a catch locks it there with a clunk. The lamp stays green.
  - **What it leaves alone:** the last-cat problem, because the latch comes after the last cat is out.
  - **What it gives:** backtracking, and a dropped player can never strand anyone.
- **State.**
  - **One small replicated actor per area** (`ACatLockdownArea`), holding the area's name, its state and the time the state changed.
  - **Lights:** each machine switches its own lights by zone tag.
  - **Late joiners:** anyone joining after a change gets the end state at once.
- **Room state vs gate lamps.**
  - **The gate's lamps** are small, at cat height, in three colours; they follow the weight and are joined to the mechanism by the conduit.
  - **The lockdown** is the colour of the whole room, from high fittings: red only, steady, and it changes once.
- **More areas later.**
  - **When an area with two or more puzzles exists,** each puzzle gets a "solved" flag; nothing is built ahead of that.
  - **Meanwhile (proposed):** everything outside Cat Holding stays in Lockdown.
- **The opening and the sound.**
  - **One server call, `BeginLockdown`,** carries Opening 03's timing.
  - **Until the opening exists,** the adventure starts in Lockdown, and a console command replays the change.
  - **Empty sound slots:** power cut, emergency on, siren loop, siren wind-down, cleared room tone, the gate's latch.
  - **Siren proposal:** loud at first, settling after about 15 s (the creative bible asks for no implied countdown), winding down on clear, played from speakers in each area.
- **Keeping the Nanite gains:**
  - emergency lights as spot lights with a small reach;
  - lights switched by visibility, not by dimming;
  - standby lights without shadows;
  - the new fitting built to the Nanite standard;
  - a profile of the moment many lights change at once.

**Proposed milestones (none approved).**
1. **M1, Lockdown and Cleared playable.**
   - **Build:** the area actor and its rule; the latch; lamps off by zone tag; temporary red spot lights in the study's places; the fitting glow on and off; debug commands.
   - **Check by script, with one and two players:** crossing back and forth, a cat in the doorway, a disconnect, a late join.
   - **Then Sean plays.**
2. **M2, the fittings and the look.**
   - The emergency fitting as a kit piece (wall and ceiling variants), placed by the generator from the plan.
   - The standby light.
   - The red tuned to Sean's preferred reference.
   - Operational's working light.
3. **M3, the transitions and the hooks.**
   - The clearing rhythm and the Operational → Lockdown sequence.
   - The empty sound slots, and profiling.
   - Late join and reconnect at the next two-PC test.

**Open decisions (Sean's).**
1. The exact completion test: everyone out at the same moment (recommended), or each cat out at least once.
2. Latching the hatch.
3. Cleared's warmth (the warm pool kept as ambient light) and Cleared's exposure, now that the preferred Lockdown reference keeps EV 0.9.
4. Putting the gate lamps on the emergency circuit.
5. Standby lights for rooms without windows.
6. The siren.
7. Lockdown everywhere else in the meantime.
8. Approving M1.

**Evidence.**
- **The report:** `Saved/.Aura/plans/cat-holding-lockdown-states-2026-12-20.html`.
- **The rest:** captures, CSVs, the study script and the light inventory in `Saved/Pound/LightStudy/` (see `README.txt` there).
- **How the study was run safely, and the editor crash it caused:** `Docs/tooling.md`.
