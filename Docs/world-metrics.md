# World Metrics — the card C-1 is built against

**Ruled by Sean in `/Game/Maps/ScaleCalibration` over 2026-09-13 → 09-18 (C-0). The cat's numbers are LOCKED (2026-08-24); the world scales to the cat.** Every number here is in Unreal units (cm). Anything placed in `JPN_UrbanCity` should be checkable against this page; if a new height/gap/opening isn't on it, it either fits an existing band or it needs a ruling — don't invent a fourth tier.

**The pound does not use this card (2026-12-15).** The pound environment is built at 1.5× object scale with its own, partly provisional, space metrics — `Docs/pound-environment.md` §4. This card stays the rule for `JPN_UrbanCity` and the town maps; the two do not mix.

## 1. Scale rules (three multipliers, not one)

| Rule | Value | Meaning |
|---|---|---|
| **Assets** | **2.0×** | Every mesh/kit piece is placed at uniform 2× real size. One scale for props, furniture, walls, doors. |
| **Plan** | **3.0×** | A *layout* rule, not an asset scale: rooms get ~1.5× more wall modules per side than a 2× room would. Reference room 1080 × 810 (a 6-tatami room at 3×). 3.5× also read well; 4× too big. |
| **Ceiling** | **2.5×** | Interior clear height **600** (from floor top to ceiling underside). 480 (2×) felt cramped standing on furniture; 720 too tall. |
| **Grid** | **180** | 2× the kit's 90 module. Reference room = 6 × 4.5 modules. Snap walls/openings to it. |

## 2. Openings

| Element | Size | Note |
|---|---|---|
| Door | **180 wide × 360 tall** | 2× kit door. Lintel above it is 240 tall under a 600 ceiling. |
| Hallway | **180 wide** | Camera boom is 150 — fits without clipping. |
| Room (reference) | 1080 × 810 | Furnished test cell. |

## 3. Standard heights (above floor top)

**Interior**

| Element | Height | Cat read |
|---|---|---|
| Step | 50 | walk-over |
| Low table | 70 | vault (mantle band) |
| Sofa / chair / TV stand / engawa | 90 | tap-jump vault |
| Bed | 100 | tap-jump vault |
| Dining table | 140 | tap-jump mantle |
| **Counter** | **170** | **the everyday counter — tap-jump mantle. 200/220 tested, not adopted.** |
| Bookshelf | 240 | held-jump mantle |
| Fridge | 360 | two-step: counter → fridge (190 rise) |
| Ceiling | 600 | — |

**Exterior** (approved on the round-1 2× cell)

| Element | Height | Cat read |
|---|---|---|
| Engawa / porch | 90 | tap-jump vault |
| AC unit / bins / low step | 180 | hop |
| Fence (thin) | 240 | held-jump mantle; walkable on top (≥20 wide is proven) |
| Block wall, vending machine | 360 | scramble + top-out (sprint run-up) |
| Low roof — engawa roof, carport, shed | 540 | hop from a wall top (+180) |
| 1-story eave (the hero house) | 720 | floor 90 + ceiling 600 + slab 30; hop from a low roof (+180) |
| Stair bulkhead / mid-step | 900 | hop (+180) |
| 2-story eave | 1080 | hop from a bulkhead (+180) |
| Roof / wall gap | 240 | wall-transfer (≤250) — also the house↔block-wall setback |

**The vertical ladder rule (C-1, 2026-09-18):** every exterior tier is a multiple of **180**. **+180 = a tap-jump hop, +360 = a sprint-scramble where there is runway, any two tall faces 240 apart = a kick chain.** The card's original "roof eave 540" was approved under the 480 ceiling; ceiling 600 pushes an *enterable* eave to 720, so 540 is now the low-roof tier (engawa roofs, carports, sheds). House floors sit at **90** (= the engawa), so interior heights are measured from 90.

**Scramble tagging (2026-10-03, `8dc6a0a`):** until then the generator never tagged any wall, so only the utility poles were `Scrambleable` in JPN_UrbanCity. `block_wall_x/_y` now tag every segment and both vending machines carry the tag; the four **backdrop ring walls opt out** (`scramble=False`) because the map edge must not be climbable — 6 m gaps between the backdrop masses lead out of bounds. Poles keep their tag (Sean). PIE: 4/4 sprint scrambles climbed 151–213 and vaulted the 360 top.

## 4. Cat interaction bands (why the heights above work — verify new numbers against these)

| Verb | Band | Source |
|---|---|---|
| Capsule | r 14 / half-height 22 | `PrimeCatBase` |
| Trot / sprint | 400 / 650 cm/s | `MovementMaxWalkSpeed` (BP override) / `SprintMaxWalkSpeed` |
| Jump apex | ~125 tap / ~240 held | measured (Docs/catbase.md) |
| Mantle catch | lip **25–70 above the capsule bottom** at any airborne frame → tap reaches lips ≤ ~190, held ≤ ~300 | `MantleMinLedgeHeight` / `MantleMaxLedgeHeight` |
| Vault vs climb clip | ≤ 70 = vault (ships vault-for-all) | `MantleVaultMaxHeight` |
| Scramble | wall ≥ 120 tall, entry ≥ 450 cm/s (sprint), climbs ~290 then mantles the top → walls ≤ ~360 | `ScrambleMinWallHeight` / `ScrambleMinEntrySpeed` |
| Wall transfer | gap ≤ 250; climb ≈ gap + 3% per crossing | `WallTransferMaxGap` |
| Wall bounce | 420 lateral / 620 up | `WallBounce*Speed` |
| Balance assist | surfaces ≤ 60 wide get centreline help | `FenceMaxSurfaceWidth` |
| Pounce (PROTOTYPE 2026-11-10) | standstill hold-and-release: apex **240 at every charge**, flat-ground reach **~130 → ~800** over a 0.8 s charge (0.88 s flight); dropping off a height reaches further | `PounceApexHeightMin/Max` / `PounceHorizontalSpeedMin/Max` (`Docs/traversal.md` → *Pounce*) — not a ruled band yet |
| Camera boom | 150 | `PrimeCatBase` |

## 5. Breakable prop bands (placeholders = `BP_Destructible_S/M/L`, `GC_Cylinder` at 0.5 / 1.0 / 1.6)

| Band | Ø in world | Real object | Row (`DT_ChaosRewards`) | Placeholder mass | Bump feel |
|---|---|---|---|---|---|
| **S** | 50 | 25 cm — vase, bottle, dish | `Small`: 5 pts · impact 400 · 1 swat | ~245 kg | slides / topples freely |
| **M** | 100 | 50 cm — lamp, plant pot, TV | `Medium`: 10 · 650 · 2 swats | ~1960 kg | rocks (~13% push) |
| **L** | 160 | 80 cm — low table, shelf | `Large`: 25 · 950 · 4 swats | ~8000 kg | barely (~3% push) |

Sean 09-18: bands + bump feel are a good place to start for stubs. Bump = `BumpPushAccel` 400 × min(mass, `BumpPushRefMass` 250); charge-smash at ≥ `ChargeShatterSpeed` 500 (sprint only). Masses come from the GC asset's density 2500 — **real props need their own density or the ref mass retuned**, and the S-on-counter fall (≈580 cm/s) is what the `Small` impact threshold 400 is tuned to.

## 6. Exterior plan numbers (C-1 block, `Tools/Blockout/jpn_c1_blockout.py`)

Plan 3× applies to exteriors too: **street 1440**, **alley 540**, **lot 3240 × 3720**, house footprint **2700 × 2340**, yard **~1080** deep on the street side, house↔block-wall setback **240**, block wall 30 thick, fence 20 thick, gates/doors 180. `JPN_UrbanCity` is generated from that script — change a number there and re-run rather than hand-moving actors.

**What the block contains (first pass, Sean: "feels pretty good", 2026-09-18):** 2 × 3 lots, streets on four sides, a N–S alley between columns 2 and 3, a backdrop ring beyond the streets. **S2 = HERO** (X 3240–6480, middle of the S street): gate → yard → engawa 90 under a 540 roof → main roof 720; enterable — LDK, washitsu, bedroom, study, hall, solid bath block; front + back doors, one bedroom window (sill 180); furniture at the card heights; 9 S / 8 M / 2 L props. **S1 = the roof route:** hero roof 720 → carport 540 (225 gap, −180) → wing 720 → bulkhead 900 → 2-story 1080 → down its engawa roof. **N2 = the kick chimney:** house + kura, both 1080, exactly 240 apart. S3 coin parking + shed 540; N1/N3 2-story masses; poles tagged `Scrambleable`, vending 360, AC units 180, bins, bikes. PlayerStarts ×4 on the S street facing the hero gate. Deliberately absent: pitched roofs, more windows, neighbour interiors, real props (C-2).

**Drawing this block top-down (2026-11-25).** Unreal's axes are left-handed, so a true top-down with **+Y up the page has +X running to the LEFT** (spawn street at the bottom; the player's right is the page's right). The script's `W` / `E` names (`Backdrop_WallW_0`, …) are therefore mirrored against a real compass — on a plan, label X by number, not by compass word. Two plans were drawn that day (the whole block and the hero lot) by a throwaway script that copied this file's numbers into SVG; they exist only on the claude.ai page "CatVentures Tackle List", not in the repo. If level top-downs become real docs (Sean wants them), the generator belongs under `Tools/` next to the blockout script, reading the same numbers, so plan and map cannot drift. What the plans showed about prop placement: `Docs/match-destruction.md` → *Playtest 1 read*.

## 7. Where these were tested

`/Game/Maps/ScaleCalibration`: round 1 (`Cell_1.0x…2.5x`, uniform) → exterior heights; round 2 (`R2_plan3.0x/3.5x/4.0x`, heights 2×, ceilings 480/600/720) → plan + ceiling; `R2_plan3.0x_furnished` (now at ceiling 600, door/hall 180) → furniture, counter 170/200/220, 17 S/M/L stubs. Keep the map — it is the prop test arena.

## 8. The finale shrine and the ambient layer (branch `feat/convergence-loop`, 2026-09-20/21)

**The Shrine** (`ACatCenterpiece`, placed by `shrine()` in the blockout script) stands in the hero yard at **(4300, 540)**, west end, in view from the gate and over the 360 block wall from the street. Four stacked kinematic cylinders at scales **2.8 / 2.2 / 1.6 / 1.0** → radii **140 / 110 / 80 / 50**, tops at **280 / 500 / 660 / 760**. The taper leaves a **30 cm ring ledge** at every step — inside the balance-assist band — so the shrine is its own stair: ground → base ledge 280 is a held-jump mantle, then +220 (held-jump mantle) and +160 (hop). The **fence spur** (`fence_x`, 240 tall, walkable top) runs from the west block wall (X 3270) to the base face (X 4160) at Y 540 as a second way onto the base ledge; the **engawa roof** (540) is ~215 off the north face at the second ledge's height. Its readout sits at 260 on the viewer's side. Its beacon rises to 3000 on the unlock. Rules and feel numbers live on the actor (`Finale|*`) — see `Docs/match-destruction.md`.

**Ambient breakables** (`BP_Ambient_S/M/L`, blue `M_Ambient`, rows `AmbientSmall/Medium/Large` with `bFeedsMeter` off): the same S/M/L bands and masses as §5, seeded by `aprop()` — 32 across the S/N/W/E streets, S1's driveway and engawa, S3's parking lot, shed and bins, the alley, and the N1/N2/N3 yards (off the kick chimney). They score for the cat and never move the meter. **Orange = fuel, blue = fun.** The meter's total is the hero lot only: 175.

## Open findings — 2026-09-22 project review (NOT fixed)

From the full code + Blueprint review on `feat/convergence-loop` (`1bceac2`). IDs are **PR-xx** in `Saved/.Aura/plans/project-review-2026-09-22.md` (file:line, evidence tag, fix sketch). Nothing below has been fixed yet — check that file for status before re-deriving.

This doc holds C-0 rulings; nothing here changes them. One **design question (not a ruling)** from the review's design read, for Sean to weigh at C-2: at plan 3.0× the hero house holds 19 breakables — cats want dense clutter (shelves of knick-knacks), so props per room may matter more to the fun than room size. Worth watching in the playtest: how much time is spent running between breakables vs breaking them. Full design read: §6 of the review file.

## Open findings — 2026-11-16 project review (NOT fixed)

IDs are **RV-xx** in `Saved/.Aura/plans/project-review-2026-11-16.md`. Read from the saved `JPN_UrbanCity` in the editor (338 actors: 147 mesh, 127 labels, 19 orange + 32 blue props, 4 PlayerStarts, the shrine; 25 `Scrambleable` tags).

- **RV-03 (HIGH) — the map is open at all four corners.** `Backdrop_WallW_0` and `Backdrop_WallE_0` span Y 0..7440 only, but `Street_S` (Y −1440..0) and `Street_N` (Y 7440..8880) run on to X −1440 and X 11700. Each street end is a 1440-wide opening with nothing across it, onto bare ground that ends at the `Ground` slab's edge (X −2880..13140, Y −2880..10320). The PlayerStarts are on `Street_S`, so ~71 m west along the spawn street walks out of the map. World `KillZ` is the engine default (−1,048,575) and no code handles a cat that falls out — it is gone for the match, and the shrine's presence rule then cuts everyone else's damage. The fix belongs in `Tools/Blockout/jpn_c1_blockout.py` (extend the W/E ring walls to Y −1470..8910, or add corner pieces) plus a kill plane with a return-to-start; **the 2026-10-03 note above ("the map edge must not be climbable") assumed the ring was closed.**
- **RV-19 / RV-22 — the pounce changes two rows of this card if it ships as built:** a pounce ≥ ~40% charge scrambles any `Scrambleable` 360 wall with no run-up (§3's "+360 = a sprint-scramble where there is runway" stops being true), and "held-jump mantle" (bookshelf 240, fence 240) can no longer be taken from a standstill as a straight-up jump — a standing hold is now a pounce that travels ≥ 1.3 m. Both are open design calls in `Docs/traversal.md`.
- LOW: only 4 PlayerStarts; the blockout script does not None-check its asset loads (a failed load throws after the wipe but before the save, so it is recoverable).
