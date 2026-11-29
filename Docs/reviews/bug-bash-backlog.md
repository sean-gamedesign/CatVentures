# Bug Bash / Cleanup Backlog

**Status: RUNNING since 2026-08-09** (was PARKED 2026-07-24 pending the traversal verbs; those landed, so the pass started). Closed so far: BB-02, BB-03, BB-07, BB-08, BB-09, BB-10, BB-11, BB-13, BB-15, BB-17, BB-18, BB-22, BB-23, and BB-14 downgraded. Commits `c0e6ff7`, `9958b4e`, `d1cf874`, `4413321`, `cfce2ae`, plus the grab instrumentation in `4312481`.

**Verification round 2026-08-15** (two 2-player PIE sessions on the fresh UE 5.8 build, 117.7 s and 172.8 s, **0 warnings / 0 errors** on both machines): BB-13 and BB-15 verified, BB-18 observed-sane, **BB-17 found to have an unreachable trigger** (see its entry — a Geometry Collection survives its own fracture, so the destroyed-component path cannot fire for our props), BB-16 still untested. Remaining open items are unchanged below.

**Provenance:** produced by a full-project review pass (2026-07-24). Read every line of `Source/CatVentures` (8.9k) and inspected the live editor via VibeUE: `ABP_Cat_V2` state-machine topology + blend-tree connections + evaluator wiring, the `PrimeCatBase` CDO (99 tuning properties diffed against C++ defaults), all blendspace sample grids, every M5 clip's length/frame-rate/root-track, `GM_CatVentures`, `DT_ChaosRewards`, both input mapping contexts, and `TestMap_02`'s 190 World-Partition actors.

**Ground rule for the bash:** §9 lists things that were *verified clean* against known historical traps. Do not re-audit those — the evidence is recorded so the pass doesn't re-walk ground that has already cost PIE rounds.

---

## §1 — Content / asset defects

### BB-01 — `A_Cat_Start_Step` is 0.6 s but the ABP scrubs it ×0.5 (HIGH)

The clip is **16 keys at 25 fps = 0.600 s**. Every other M5 clip is 30 fps and matches its evaluator multiplier exactly:

| clip | length | keys | fps | ABP `ExplicitTime` mult |
|---|---|---|---|---|
| `A_Cat_Stop_Skid` | 0.800 | 25 | 30 | ×0.8 ✔ |
| `A_Cat_Move_Pivot90_L/R` | 1.000 | 31 | 30 | ×1.0 ✔ |
| `A_Cat_Move_Pivot180_L/R` | 2.000 | 61 | 30 | ×2.0 ✔ |
| `A_Cat_Jump_RunStart` | 0.500 | 16 | 30 | ×0.5 ✔ |
| **`A_Cat_Start_Step`** | **0.600** | **16** | **25** | **×0.5 ✘** |

Three consequences, all matching the failure modes already burned in for the skid:

1. `StartProgress × 0.5` tops out at 83% of the clip — the last ~3 keys (the `Run_F` stride handoff) never render; the blend-out to Move leaves from the push-off extension pose.
2. `StartClipCoilFrac = 0.24` (`CatBase.h`, private constexpr) maps coil-end to t=0.12 s = key 3.0. The authored coil keypose is frame 5 = t=0.20 s at 25 fps → the coil pose is ~40% short when the burst fires.
3. `StartCrouchDrop[11]` (`CatBase.cpp` §B2) peaks 4.5 cm at progress 0.3 → t=0.15 s = key 3.75, while the authored crouch peaks at key 5. That is exactly the "table lags the clip → all four paws float" class fixed on 2026-07-22 for the skid.

**ROOT CAUSE FOUND 2026-07-24** (while authoring the clamber): `start_builder.py` correctly sets `NFRAMES = 16   # 0.5 s @ 30 fps`, and the FBX exporter derives clip length from the **scene** frame rate — so the scene must have been at **25 fps** when `A_Cat_Start_Step` was exported. `M5_authoring.blend` is currently saved at 30 fps (the run-jump build corrected it), which is why every later clip is right. `clamber_builder.py` now asserts `scn.render.fps == 30` before authoring; add the same assert to the other builders.

**Fix:** re-open `M5_authoring.blend`, confirm 30 fps, re-run `start_builder.py`, re-export, re-import. CLAUDE.md, the C++ constant, and the ABP all agree on 0.5 s — the *asset* is the outlier, so nothing else should move. Re-verify `StartClipCoilFrac` against the re-exported coil keypose index afterwards.

**NOT free** — deliberately left for the bash rather than fixed on the spot: shortening the clip 0.6 → 0.5 s changes the start-step's on-screen timing, and Sean feel-approved the launch at its current (wrong) length. Needs a PIE feel pass, not just a re-export.

### BB-02 — ~~`IMC_LookOnly` maps `IA_Look` to key `None`~~ **CLOSED 2026-08-09**

Fixed: the keyless entry was replaced with `Mouse2D` (Negate Y) and `Gamepad_Right2D` (DeadZone Radial 0.2–1.0, then Negate Y), mirroring `IMC_Cat`'s stacks and modifier order exactly. Verified by reload round-trip.

**The `IA_Meow` sub-question is closed as BY DESIGN, not a defect** — Sean 2026-08-09: *"players don't need to meow when meow time is triggered since there's a camera take over and players don't see their player characters again."* Do not re-raise it.

**Authoring trap found doing this:** `unreal.new_object(Modifier, outer=imc)` produces an object the python shim treats as a **template**, and every property set fails with *"cannot be edited on templates"*. Create the modifier with a **transient outer**, configure it, then `rename(name, imc)` to move it under the asset. Same `modify(True)`-before-`map_key` rule as always.

<details><summary>original finding</summary>

```
/Game/Input/IMC_LookOnly  (1 mapping)
    IA_Look  <-  None
```

`ACatPlayerController::HandlePhase_Warning` removes `IMC_Cat` and adds `IMC_LookOnly`. The documented intent is "strip movement, keep camera look." Because the single mapping has no key bound, the player gets **zero** pawn input from the Warning phase onward — camera frozen, not just movement.

Also: `IMC_LookOnly` carries no `IA_Meow`. The one phase whose client hook is literally `OnMeowTimeTriggered()` is the phase where meowing is impossible.

**Fix:** bind `Mouse2D` (+ `Gamepad_Right2D`) on `IA_Look` in `IMC_LookOnly`, mirroring the `IMC_Cat` modifier stack; decide whether `IA_Meow` belongs there too. **Use the `modify(True)`-before-`map_key` recipe** and verify with a `reload_packages` round-trip — this asset is exactly the class that silently saved clean before (see the VibeUE serialization traps in CLAUDE.md).

</details>

### BB-03 — ~~`GM_CatVentures.WarningDuration = 0.01` is a debug value~~ **FULLY CLOSED 2026-08-09**

Fixed: CDO `WarningDuration` 0.01 → **3.0** (the C++ default), set as an explicit override rather than cleared, compiled + saved + reload-verified. Timer now schedules 0.600 game-secs = **3.00 real secs** instead of 0.002 (one frame).

The recurrence guard landed in batch 2 (commit `9958b4e`): `meta = (ClampMin = "0.1")` on `CatGameMode.h`'s `WarningDuration`, which is what let 0.01 in — it was the only `Match|Tuning` float without one. Deferred one batch so the header change rode a single rebuild.

<details><summary>original finding</summary>

C++ default is `3.0f`. The BP override is `0.01`, scheduled at `SlowMoDilation 0.2` → ~0.002 game-seconds → **one frame**. The whole slow-mo Warning beat and the Meow Time widget are created and instantly overtaken by `FinalCut`.

`WarningDuration` is also the only `Match|Tuning` float with no `ClampMin` meta — which is how 0.01 got in. Add `meta = (ClampMin = "0.1")` alongside the fix.

Likely causally linked to BB-02: a broken look-during-warning is invisible when the phase lasts one frame. Fix both together and re-feel the beat.

</details>

### BB-04 — PrimeCatBase grab/bumper overrides diverge from documented defaults (MEDIUM)

All jump-tuning mirrors are correctly in sync (99 properties diffed; only 8 differ, 4 intentional). The other 4 look like leftover debug values:

| property | C++ default | PrimeCatBase | note |
|---|---|---|---|
| `MaxGrabDistance` | 250 | **1500** | auto-release at 15 m ≈ safety disabled |
| `GrabTraceLength` | 175 | **300** | 3 m grab reach |
| `GrabTraceRadius` | 35 | **60** | 60 cm sphere sweep |
| `BumperPushForce` | 50000 | **1500** | header comment still says "start around 50000" |

Intentional four (leave alone): `MovementMaxWalkSpeed 400`, `MovementRotationRateYaw 200`, `TurnInPlaceThreshold 35`, `GrabConstraintMaxForce 500000`.

**Fix:** decide per-knob whether the BP value is the real feel (→ update the C++ default + header comment, per the mirror doctrine) or debug residue (→ revert). `BumperPushForce` in particular has a header comment that now actively misleads.

### BB-05 — `A_Cat_Move_Trot_F` has `bLoop = False` (LOW)

`A_Cat_Move_Walk_F` and `A_Cat_Move_Run_F` are `True`; `Trot_F` — the primary cruise gait at the shipped 400 cm/s — and all six L/R lean cycles are `False`. Blendspace players supply their own loop flag so this is very likely inert today, but the asymmetry is a latent trap the moment any of these is played through a Sequence Player (the `A_Cat_Jump_Land_run` lesson). Normalize the flags.

### BB-06 — Housekeeping (LOW)

- Shipping `ABP_Cat_V2` references `/Game/Drafts/M5` — a cook-critical folder named "Drafts". Rename/relocate when the M5 clips graduate from stub status.
- `/Game/Test/BP_TestActor` is leftover scaffolding.
- `IA_Grab`, `IA_Meow`, `IA_ToggleMenu` have no gamepad binding; every other action has both KB/M and pad. Grab in particular is unreachable on a controller.

---

## §2 — Anim state machine & scrub contracts

### BB-07 — ~~`Turn`, `Skid`, and `Start` have no airborne exit~~ **CLOSED 2026-07-24**

**Fixed** during the Mantle-state pass (Sean approved folding it in, since the SM was open anyway). Each of the three now has `→ Jump_Launch` (`Anim_JumpPhase == Launch`, blend 0.10) and `→ Jump_Fall` (`== Fall`, 0.15). Verified post-reload; `Locomotion_v2` is now 10 states / 39 transitions and compiles with 0 errors / 0 warnings. Original finding kept below for context.



Verified `Locomotion_v2` topology (9 states, 26 transitions):

```
Turn   out = [A_Cat_Idle_Base, Move]
Skid   out = [A_Cat_Idle_Base, Move]
Start  out = [A_Cat_Idle_Base, Move]
```

Only `Move` and `A_Cat_Idle_Base` have edges into `Jump_Launch` / `Jump_Fall`. Jumping or walking off a ledge out of a turn-in-place, a pivot, a skid, or a start-step therefore takes a **two-hop path** through Move/Idle before it can reach a jump state.

Worst case is the standstill jump out of a turn-in-place: the 0.12 s anticipation coil is entirely consumed by the `Turn → Idle` blend, so `Jump_Launch` is entered *after* the physical launch — potentially once `JumpPhase` is already `Apex`.

This is the same latent class as the missing-`None` exits fixed on the three `Jump_Land` entries (2026-07-08). **Do this one as part of adding the Mantle state**, since the Mantle state will need the same edges and the SM is open anyway.

### BB-08 — ~~Pivot L/R clip selector is live, not latched~~ **CLOSED 2026-08-09** (committed `4413321`)

**PIE-verified same evening** in a 2-player session: 16 pivot ENTER/EXIT pairs on both machines, zero warnings, zero errors across the run.

New `bPivotLeft` (replicated `COND_SkipOwner`), latched in `EnterPivot` from the **same signed entry angle** `PivotInitialAngleDeg` takes its magnitude from — so side and clip variant can never disagree about one pivot. Rides the existing reliable `Server_SetPivotBraking` edge (third param). ABP: new `bPivotLeft` var + EventGraph copy spliced between `Set PivotAngleDeg` and `Set bGoSkid`; both L/R selectors in the Turn state now read it, and the orphaned `float < float` + its `Get TurnRateAnim` were deleted. The blendspace's own `Get TurnRateAnim → X` is untouched.

Chose the extra bool over making `PivotAngleDeg` signed: signed would carry both in one already-replicated float, but the variant test is `PivotAngleDeg >= 110`, and a missing `Abs` there would silently stop left pivots selecting the 180 clip. Additive change risks nothing that already works.

<details><summary>original finding</summary>

The Turn state picks the pivot clip side on `TurnRateAnim < 0` (pose 0 = L, verified correct). But `TurnRateAnim` interps toward its target at speed 30, so if a preceding turn-in-place left it at e.g. +0.6 and a **left** pivot arms, it takes ~30 ms to cross zero — **1–2 frames of the R clip playing on a left pivot.**

This is precisely why `PivotAngleDeg` was latched at entry. Latch the side the same way: a `bPivotLeft` (or reuse the sign of the latched entry angle) written in `EnterPivot`, ridden across on the existing reliable `Server_SetPivotBraking` edge, and consumed by the ABP instead of live `TurnRateAnim`.

</details>

### BB-09 — ~~`PivotFootworkCap` is effectively dead~~ **FIXED 2026-08-09 — knob DELETED**

Deleted outright rather than repurposed. BB-08 finished killing it: with the side latched into `bPivotLeft`, `TurnRateAnim` is no longer read at all on the pivot path, so the cap shaped nothing. Turn-in-place footwork already has its own answer (`TurnStanceDrop 3.5`). A tuning value that reads meaningful and does nothing is a trap for a later session — same call as deleting `WallClingReleaseAwayDot` instead of defaulting it off.

**One real behavioural delta to feel-check:** the ~0.1 s crossfade window where the BS1 fallback is still partially weighted now sees full `TurnRateAnim` magnitude instead of ×0.4.

**BB-23 closed with it** — both CLAUDE.md claims corrected: the "only shapes the BS1 fallback (non-pivot turns)" sentence (wrong twice: non-pivot turns are turn-in-place, and `UpdateTurnInPlace` never multiplied by the cap) and the stale "KNOWN INTERIM" header, which was superseded when the authored Pivot90/180 clips shipped 2026-07-22.

<details><summary>original finding</summary>

`PivotFootworkCap` (`CatBase.cpp`, `UpdateMovingPivot`) scales `PivotTurnRateTarget`, which only reaches `TurnRateAnim` while `bIsPivoting`. While `bIsPivoting`, `bGoPivot` routes the Turn state to the dedicated Pivot90/180 evaluators, where `TurnRateAnim` is consumed **only as a sign test** for L/R. Magnitude therefore affects nothing except the ~0.1 s crossfade window where the BS1 fallback is still partially weighted.

CLAUDE.md's claim that it "now only shapes the BS1 fallback (non-pivot turns)" is **wrong**: non-pivot turns are turn-in-place, and `UpdateTurnInPlace` never multiplies by the cap.

**Fix:** either delete the knob (and the fallback-shaping claim) or genuinely apply it to the turn-in-place path if that shaping is still wanted. Resolve alongside BB-08, which changes how the side is chosen anyway.

</details>

---

## §3 — Networking & authority

### BB-10 — `Server_StartMantle` accepts arbitrary client positions with zero validation (HIGH)

```cpp
void ACatBase::Server_StartMantle_Implementation(FVector_NetQuantize InStart, FVector_NetQuantize InTarget)
{
    if (Traversal) Traversal->StartMantle(InStart, InTarget);
}
```

`StartMantle` then lerps the server's authoritative capsule from `InStart` to `InTarget` via `SetActorLocation`. A client can pass any two vectors and relocate its server-side pawn anywhere on the map. Compare `Server_BumperHitGC`, which does a 300 cm range check for a far less consequential action.

**Fix before the verbs multiply this pattern** — wall bounce, scramble, fence trot and curtain climb are all planned on the same "owner detects, server mirrors" model, so whatever validation shape is chosen here becomes the template. Minimum: clamp `InStart` to the server's own capsule position, bound `|InTarget - InStart|` by the mantle's own reach/height limits, and ideally re-run the lip + headroom probes server-side.

### BB-11 — Progress *resets* ride Unreliable RPCs while their enable edge is Reliable (MEDIUM)

`Server_SetPivotProgress` / `Server_SetSkidProgress` / `Server_SetStartProgress` are `Unreliable`; `Server_SetPivotBraking` / `Server_SetStopBraking` / `Server_SetStartStep` are `Reliable`. On the enter edge the reliable "clip on" lands, but the unreliable "progress = 0" can be dropped or reordered — so a proxy renders the *previous* pivot/skid's end-of-clip pose for the first frames.

`EnterStartCoil` doesn't even attempt the reset: it zeroes `StartProgress` and `LastSentStartProgress` locally, and `StreamStartProgress` won't fire until the delta reaches 0.05 (~25 ms into a 0.12 s coil). Proxies hold the previous launch's end pose for that window.

**Fix:** carry the reset in the reliable edge RPC, exactly as `Server_SetPivotBraking` already carries `EntryAngleDeg`. Apply the same shape to the mantle when `MantleProgress` gets an ABP consumer.

### BB-12 — `JumpPhase` / `SpeedType` / `MovementStage` have two authorities at once (MEDIUM — architectural)

`Tick` calls `UpdateAnimationStates()` unconditionally on **all** roles, which calls `UpdateJumpPhase()` → `SetJumpPhase()`. All three properties are also `DOREPLIFETIME` with no condition. On a simulated proxy each value is written locally *and* overwritten by replication every frame.

Consequences:
- Replication writes `JumpPhase` directly, bypassing `SetJumpPhase` — `bLandPredicted` isn't cleared, and `OnJumpPhaseChanged` fires from `OnRep_JumpPhase` at a different time than local derivation would.
- Any lag-induced disagreement produces spurious `OnJumpPhaseChanged` broadcasts.

The "proxy parked in the fall pose forever" bug lived in exactly this seam, and the fix went into the ABP transitions rather than the source. **Pick one owner:** either drop the replication (all three are derivable from replicated velocity + movement mode) or skip local derivation on `ROLE_SimulatedProxy`. Do this before the traversal verbs add more replicated anim state.

### BB-13 — ~~Three different listen-server RPC conventions in one file~~ **FIXED 2026-08-11 — VERIFIED 2026-08-15 (2-player PIE, UE 5.8)**

**Verification:** a 117.7 s 2-player listen-server session logged every takeover twice — once from each machine's component copy — 10–20 ms apart with matching parameters: mantle ledge heights within 1 uu, face-swings within 1°, durations within 0.01 s, wall-transfer gap/climb/kick-side identical (`gap 147 → climb 151/152`, `gap 161 → climb 163`). Across 7 mantles, 7 wall transfers, 6 bounces and 30 wall attaches there was **no divergence and no double-application**, which is exactly what the action-vs-mirror split is supposed to produce. `EWallAttachEnd::Remote` fired 13 times, proving the mirror edges are delivered and consumed rather than silently dropped. 0 warnings / 0 errors on both machines. A second 172.8 s session reproduced it with grabs added.

Normalized to **two** shapes, and the suggested fix below was **deliberately not followed**: putting everything behind `if (!HasAuthority())` would silently break swat and interact on the host, because for those the Server function *is* the action rather than a mirror of work the owner already did. The rule that shipped, as a doctrine block above `TriggerGrab` in `CatBase.cpp` and in CLAUDE.md's gotchas:

- **action RPC** (server function *is* the work — traces, spawns, multicasts) → call **unconditionally**; on authority UE resolves it to `FunctionCallspace::Local` and runs it in place. Swat, Interact, Grab/Release.
- **mirror RPC** (owner already applied it locally, the RPC only tells the server to match) → **`if (!HasAuthority())`**. Every M1/M2/traversal knob.

Only `TriggerGrab`/`TriggerRelease` changed: the hand-dispatch to `_Implementation` on authority was harmless but implied the wrong doctrine was real. **BB-22 closed with it.**

<details><summary>original finding</summary>

- `TriggerGrab` / `TriggerRelease`: `if (HasAuthority()) Server_X_Implementation(); else Server_X();`
- `TriggerSwat`, `TriggerInteract`: unconditional `Server_X();`
- All M1/M2 systems: `if (!HasAuthority()) Server_X();`

CLAUDE.md's rule — *"Listen server host: must bypass Server RPCs with `if (HasAuthority())`, otherwise the RPC call is a no-op on the host"* — would make swat and interact silently broken on the host, and they demonstrably are not (the host's swat multicasts to remote players fine). **The doctrine is what's wrong**: UE resolves a `FUNC_NetServer` function to `FunctionCallspace::Local` on authority, so the grab pattern is redundant rather than necessary. See BB-19.

Normalize on the `if (!HasAuthority()) Server_X();` shape the newer systems already use.

</details>

---

## §4 — CMC ownership & lifecycle

### BB-14 — ~~Mantle drives the capsule outside the CMC on both machines~~ **MEASURED 2026-08-14 — DOWNGRADED to a known characteristic, not a defect**

**The mechanism is real and confirmed; the feared symptom is not present.** Instrumented round, 2-player listen server, **18 client-driven mantles** (ledges 28–71 including the band edge) plus wall transfers. Diagnostic block since removed.

Corrections **do** arrive during takeovers, rate-normalised against the takeover windows:

| message | n | in-takeover ratio |
|---|---|---|
| `ClientUpdatePositionAfterServerUpdate Replaying N Moves` | 93 | **10.1×** |
| `ClientUpdatePositionAfterServerUpdate No saved moves to replay` | 44 | **4.0×** |
| `Not combining move [would collide / CanCombineWith]` | 463 | 8.8× |
| `ServerMove: TimeStamp expired` | 892 | **0.39×** (under-represented — unrelated to takeovers) |

**Read the evidence correctly or you will repeat the mistake made in this session:** `ClientAdjustPosition` does **not** log — it sets `ClientData->bUpdatePosition`. `ClientUpdatePositionAfterServerUpdate` early-returns unless that flag is set, so **every one of those 137 lines is downstream proof that the server sent a position adjustment.** Searching for a literal "ClientAdjustPosition" line and finding none led to a premature "zero corrections" conclusion mid-session.

Why it is nonetheless not a defect: during a takeover the client stops feeding the CMC (input suppressed, capsule driven by `SetActorLocation`), so client and server diverge *structurally* and essentially every server update lands as an adjustment. That is the expected consequence of the shape, and it produces no visible rubber-banding — **`MantleProgress` was monotonic on all 18 (zero backward steps), and 16/18 read visually clean to Sean.**

**Two things remain genuinely open, and both are honest limits of this round, not conclusions:**
1. **Adjustment MAGNITUDE is unmeasured.** `p.NetShowCorrections=1` should log at Warning, and no Warning line appeared — but the session logged **zero Warning lines across every category**, so "no large errors" cannot be distinguished from "Warnings are not reaching PawPrint's tap." **Verify the tap's Warning capture before trusting any future absence-of-Warning result.** This is the same class of trap as the original silent-category problem.
2. The takeover pattern is now shipped in mantle, transfer, bounce, cling and scramble, so the original framing ("settle the shape *before* four more verbs copy it") is moot — the pattern is already multiplied. Revisit only if rubber-banding is ever *felt*; the CMC-native alternatives (custom movement mode, `RootMotionSource`) remain the fallback.

<details><summary>original finding</summary>

Both the owner and the server run `DriveMantle` → `Cat->SetActorLocation()` while the CMC is in `MOVE_Flying`. That bypasses the movement prediction/replication system entirely, but the server is still processing the client's `ServerMove` packets. The two copies start ~RTT/2 apart on the same deterministic curve, so `ServerMoveHandleClientError` has a real chance of firing corrections mid-mantle.

**This is the one item that may deserve attention before the bash** — every remaining verb is planned on the same takeover pattern, so if this rubber-bands, the shape is wrong for all five. A 2-player listen-server PIE pass on the mantle is the cheap test. If it fights, the CMC-native alternatives are a custom movement mode or a `RootMotionSource`.

</details>

### BB-32 (MEDIUM) — big face-swing mantles read as jittery; now quantified

Sean, 2026-08-14, unprompted after an 18-mantle round: *"of all the mantles I visually saw two of them do a really odd jittery sort of animation thing."*

**Ruled OUT as the cause: network corrections.** Adjustment rate per mantle is flat — **6.3/s on big-swing mantles vs 5.6/s on the rest** — so no mantle carries a correction spike, and `MantleProgress` was monotonic on every one.

**The one variable that separates a small group is face-swing.** Sixteen of eighteen mantles landed at 1–40°; four were outliers at **116°, 55°, 49° and 45°**. That matches the existing 07-31 known-open (*"big-face-swing catches can still briefly clip body through the ledge"*) and the gate math predicts a visible hitch: `SwingGate = SmoothStep(35, 80, SwingDeg)` saturates at 116°, so `XYAlpha` is multiplied by `FaceAlpha` ramping 0→1 across `MantleFaceAlpha` 0.3 — the cat holds position, swings, then lurches across the face.

Fix shape (unbuilt, deliberately): the gate currently trades clip-through for a travel hitch. Either ease XY in over the swing rather than gating it near-zero, or cap how oblique a catch may arm at all. **Not a regression** — nothing in the 08-11 batch touches the mantle drive path.

### BB-15 — ~~Mantle headroom check is a line trace, not a capsule sweep~~ **FIXED 2026-08-11 — VERIFIED 2026-08-15 (2-player PIE, UE 5.8)**

**Verification:** exactly the watch item below came true. The first 2P session (no deliberate attempt) showed **zero** `NoHeadroom` samples; a second session that deliberately mantled beside a pillar and under a low overhang produced **8** `NoHeadroom` samples on the client — so the capsule sweep is now demonstrably the deciding rejection, and the shrink-1-uu tuning is not producing false rejects in ordinary play (client histogram was otherwise `NotAirborne` 11287 / `NoWall` 1058 / `LipTooHigh` 241 / `LipTooLow` 10 / `Cooldown` 203).

Now `OverlapBlockingTestByChannel` with the pawn's real capsule at the landing pose, **shrunk 1 uu**: the target deliberately floats 2 uu above the lip (that float is what makes `EndMantle` produce a real `Landed()`), and a full-size shape can graze the ledge surface or the face below it into a false reject — which is invisible except as a mantle that silently never arms. **Watch the `MantleReject` histogram for a `NoHeadroom` population that wasn't there before**; the old test's rejects were near-zero because it only sampled the centre line.

<details><summary>original finding</summary>

`TryDetectMantle` traces a single line from target-center to target-top. It tests neither the capsule radius nor the lower half of the capsule. A narrow ledge, a pillar beside the landing spot, or a low side overhang all pass. Swap to `SweepSingleByChannel` with the actual capsule shape — and reuse that helper for the scramble top-out and the fence-trot landing checks.

</details>

### BB-16 — ~~No CMC cleanup on unpossess / death / destroy~~ **FIXED 2026-08-11 — STILL UNTESTED (2026-08-15)**

Two 2P PIE sessions on 5.8 never unpossessed or destroyed a pawn, so this remains the one fix in the batch with no runtime evidence either way. It is awkward to trigger from normal play — the honest options are a console-driven unpossess/destroy mid-mantle, or waiting until whatever feature first destroys a pawn (death, level transition) actually exists.

`ACatBase::RestoreAllCMCOverrides()` from `EndPlay` **and** `UnPossessed`. It clears the owning flags FIRST (`bIsPivoting`/`bIsStopping`/`bIsStartCoiling`/`bIsStartBursting`) then restores through each system's own `Apply*(false)` — ordering that matters, because `ApplyStopBraking(false)` consults `bIsPivoting` and would otherwise re-assert the pivot boost it was called to clear. Traversal delegates to a new `UCatTraversalComponent::AbortAllTraversal()` (ends whichever of Mantle / WallTransfer / WallAttach is live, then the two timer-driven overrides that outlive any state: the bounce's lateral-friction window and the kick's yaw hold), keeping the component the single restore point for its own takeovers.

**UnPossessed is the case that actually bites** — the pawn outlives the controller there, so the tick paths that would restore stop running while the CMC values persist. On a plain `Destroy` the CMC dies with the pawn; `EndPlay` is belt-and-braces for level transitions and stops a live takeover driving `SetActorLocation` into teardown. Also clears the three server-owned anim flags (`bGoPivot`/`bGoSkid`/`bGoStartStep`) so a stranded state can't freeze a scrub pose on every proxy.

**New CMC-owning systems must be added to both this and `AbortAllTraversal`.**

### BB-17 — ~~`UpdateGrab`'s local-cleanup path never runs on clients~~ **FIXED 2026-08-11 — code correct, but the TRIGGER IS UNREACHABLE with current content (measured 2026-08-15)**

**This is the finding worth keeping.** Grab lifecycle logging was added (commit `4312481`, role-tagged SRV/OWN/SIM because PawPrint's log tap is process-wide) and a 2P PIE session grabbed 6 times, covering both role pairings — client grabs mirror as SRV+OWN, host grabs as SRV+SIM, all paired within 10–20 ms and all released on both machines. The held prop was then **deliberately smashed while held, once per role** (48.99 inside a 43.10–49.84 client grab; 75.28 inside a 73.05–76.08 host grab).

**The destroyed-component cleanup never fired — because a Geometry Collection component survives its own fracture.** The clusters break apart but the component and its actor stay alive (they must: the debris *is* that component, and `RegisterDebrisActor` retains it for the Aftermath camera), so `GrabbedComponent.IsValid()` never goes false. Proof is in the log itself — the RELEASE line 0.85 s *after* the break printed the actor's name rather than `<already gone>`, so the weak pointer was still valid.

So the premise in CLAUDE.md — *"a client can see the grabbed component die before the server does"* — **does not occur for our destructible props**. The branch would only run if a grabbed actor were genuinely destroyed, which nothing in the game currently does. The fix is still correct and worth keeping (it costs nothing and covers any future actor that does die while held); it simply cannot be exercised today. Behaviour was confirmed fine by direct play: the cat keeps holding the fractured collection and releases normally.

**Design question raised and deliberately parked (Sean, 2026-08-15):** should smashing a held prop knock it out of the cat's mouth? It currently does not, and that doesn't bother him — this would be new behaviour, not a fix.

The authority gate moved off the `Tick` call site and into the drift check only, so the destroyed-component cleanup now runs everywhere it was always written for. One deliberate deviation from the sketch: **`bIsGrabbing` keeps a single owner** — only the server clears it. A client clearing it locally would be overwritten on the next update *and* would suppress the very `OnRep_bIsGrabbing` that restores its movement (a RepNotify doesn't fire when the value arrives already matching). The owner does un-predict the drag settings, mirroring the press-time prediction in `TriggerGrab`.

<details><summary>original finding</summary>

The comment says *"if the grabbed actor was destroyed on this machine, tear down the local constraint immediately. No multicast needed — each machine detects destruction independently."* But `Tick` gates the whole call behind `if (HasAuthority())`. Clients never run it. Since GC fracture is simulated locally per machine, a client whose grabbed component goes invalid keeps a dangling `GrabConstraint` and stale `bIsGrabbing` until the server notices and multicasts.

**Fix:** move the invalidity check above the authority gate (keeping the drift-distance auto-release server-only), or correct the comment.

</details>

### BB-18 — ~~`Landed()` clobbers the cushion spring instead of composing~~ **FIXED 2026-08-11 — no misbehaviour observed, not positively proven (2026-08-15)**

**Verification status:** across two 2P PIE sessions on 5.8 the spring behaved sanely and never railed — `CushionZ` min −8.55/−8.38 in the first session and −8.48/−9.09 in the second, against the ±`LandCushionMaxDip` 10 clamp. That is consistent with composition (the deeper second-session value came from a round that included deliberate land-out-of-pivot attempts) but does not *prove* it, since telemetry can't distinguish a composed double kick from one slightly harder landing. Proving it needs a targeted case: a landing on the exact frame of a pivot plant / stop plant / start coil. Low value — the code change is two characters and bounded by the clamp.

`=` → `-=`. Bounded by construction — the integrator clamps `MeshCushionOffset` to ±`LandCushionMaxDip` every step regardless of stored velocity, so composition can't stack into a deeper dip than a single kick.

**The stated reachable case is stale, though**, and it's worth recording why the fix is still right: the 07-31 mantle rework made the top-out skip the cushion kick entirely (`bPostMantleLanding` collapses both the recovery window and `LandImpactIntensity` — a full kick there read as the cat "bouncing" after topping out). What remains reachable is a landing on the same frame a pivot plant, stop plant or start coil kicks — rare, but the assignment was the only site that could silently eat one.

<details><summary>original finding</summary>

```cpp
MeshCushionVelocity = -DipTarget * LandCushionFrequency * UE_EULERS_NUMBER;
```

Every other kick site uses `-=`, and their comments explicitly claim composition ("composes with a same-moment landing kick instead of clobbering it" — pivot plant, stop plant). `Landed()` is the one that assigns, discarding a same-frame pivot/stop/coil kick. Reachable today via the mantle exit, which deliberately routes through a real `Landed()`. Change to `-=` and re-feel the mantle top-out.

</details>

---

## §5 — Proxy parity & cosmetics

### BB-19 — Simulated proxies never lean, so remote cats never play the moving-turn layer (MEDIUM)

`LeanAmount` (`UpdateCosmeticInterpolation` §D) derives from `GetCharacterMovement()->GetCurrentAcceleration()`, which is **zero on a simulated proxy**. `LeanAmount` is the X axis of `BS2_Cat_Locomotion`. Remote cats therefore sit permanently at X=0 and never play the kit's L/R lean cycles — the whole M2-part-1 moving-turn layer is owner-only in practice.

`AccelLeanAmount` is fine (it derives from the speed delta, which replicates). **Fix:** derive the steering signal from the *rate of change of velocity direction* instead of acceleration — that works identically on owner and proxy, needs no new replicated state, and should read the same for the local cat.

---

## §6 — Performance

### BB-20 — Foot IK runs 6 line traces per frame per pawn even at alpha 0 (LOW)

`bZeroFromSpeedTaper` is true whenever grounded + IK enabled + not turning — i.e. essentially always at trot/sprint. Bypassing the early-out is correct (it keeps `MeshSlopePitch` and the spine/incline probes alive for ramps at gait speeds), but it also runs all four `SolveFoot` traces plus the over-extension skeleton walk to produce offsets the ABP multiplies by ~0. Split the paw solve from the slope/incline probes so only the probes survive the taper.

### BB-21 — `PawPrintSubsystem::DumpToCSV` builds multi-MB strings by `+=` in a loop (LOW)

Up to 40k points × ~30 channels plus 50k log lines, concatenated one `FString::Printf` at a time on world teardown — a noticeable hitch on every PIE exit. `TStringBuilder` + `Appendf` is a two-line fix. Also: `FLogCapture::TotalLinesAdded` is written but never read.

---

## §7 — CLAUDE.md corrections (documentation bugs)

These are wrong in the doc itself and will mislead future sessions (and the mirrored Gemini Gem). Fold into the same pass.

- **BB-22** — ~~The listen-server RPC rule ("the RPC call is a no-op on the host") is inaccurate~~ **CLOSED 2026-08-11 with BB-13.** Replaced with the action-vs-mirror rule; note the correction is *two* conventions, not one — a single convention was the trap.
- **BB-23** — "`PivotFootworkCap` now only shapes the BS1 fallback (non-pivot turns)" is wrong; see BB-09. No code path applies the cap outside a live pivot.
- **BB-24** — The Mouth Grab section implies `MaxGrabDistance` behaves as the shipped auto-release; the live value (1500) effectively disables it. Reconcile with BB-04.
- **BB-25** — `A_Cat_Start_Step` is documented as 0.5 s; the asset is 0.6 s. Resolves with BB-01 (fix the asset, doc stays).

---

## §8 — Content / data observations (design calls, not bugs)

- **`TestMap_02` barely clears its own threshold.** 8 `BP_Destructible_Base_C` actors, **all keyed `Vase`** (20 pts) = 160 total vs `ChaosThreshold = 100`. Every match ends on the 5th of 8 props. Side effects: the `TV` row (50 pts) is authored but unreferenced; the "top 3 most valuable" sort in `TransitionToAftermath` is meaningless when every value is identical; and the Aftermath director (lead-chunk pick, skip-ghost walk) has at most 5 registered props to cut between.
- **Both `DT_ChaosRewards` rows have an empty `DisplayName`**, so `ReportItemDestroyed` always falls back to `ItemName = Key.ToString()` — the scoreboard shows raw row keys, not "Porcelain Vase".
- `PlayerScores` is still the MVP even-split (known/intentional).
- `PlayRate` is never written, so `PlayRateInterp` is permanently 0 while still wired into the ABP; `PelvisDropZ` writes a constant 0 while still feeding the Spline IK pin. Both are live-but-dead surface — decide keep vs cut.

---

## §9 — Verified clean 2026-07-24 — do NOT re-audit

Checked specifically because each is a known historical trap. All passed; evidence recorded so the bash doesn't spend PIE rounds re-confirming.

1. **All six M5 clips have completely flat Root tracks** (sampled at 5 points each; translation and rotation identically zero). `force_root_lock = False` on them is therefore harmless — the Blender-side root-lock did its job, and the recurring in-pose-root-motion pop is not present.
2. **All four jump `BlendListByBool` nodes are wired correctly** — `BlendPose_0` (the TRUE pose) is the **Run** variant in `Jump_Launch`, `Jump_Apex`, `Jump_Fall`, and `Jump_Land`. The 2026-07-05 inversion fix held through the `A_Cat_Jump_RunStart` swap.
3. **The Turn state's pivot blend tree is correct**: `bGoPivot` → pose 0 = pivot subtree (BS1 fallback on pose 1); `PivotAngleDeg >= 110` → pose 0 = the 180 pair; `TurnRateAnim < 0` → pose 0 = L. Only the *timing* of that last test is at issue (BB-08).
4. **`IA_Sprint` still carries both bindings** (`LeftShift` + `Gamepad_LeftThumbstick`) — the `modify(True)`-before-`map_key` fix survived editor restarts.
5. **All jump-tuning PrimeCatBase ↔ C++ mirrors are in sync.** 99 tuning properties diffed; only 8 differ, and all 8 are accounted for in BB-04.
6. **Every blendspace has a populated sample grid**, including `BS2_Cat_Locomotion` at the documented 10 samples with the M1 rate scales (Walk@150 ×1.0 / Trot@400 ×1.7 / Run@650 ×1.4). No frozen-ref-pose asset anywhere.
7. **Clip length ↔ evaluator multiplier match** for skid (0.8/×0.8), Pivot90 (1.0/×1.0), Pivot180 (2.0/×2.0), RunStart (0.5/×0.5) and `A_Cat_Jump_InPlace` (1.2 / MapRange→1.2). Only the start-step disagrees (BB-01).
8. **`Locomotion_v2` has no orphan states** — every state has at least one incoming and one outgoing transition. The only gap is the missing airborne edges (BB-07).
9. Steam session/OSS layer, the `UAnimNotifyState_SwatTrace` CDO-safety pattern, and the match phase state machine all read clean.

---

## §10 — Suggested order when the bash runs

1. **BB-14** (mantle MP correction fight) — arguably *before* the remaining verbs, since all five share the takeover pattern.
2. **BB-02 + BB-03** together — one-line fixes that restore an entire designed phase currently non-functional.
3. **BB-01** — re-export at 30 fps (root cause now known: scene fps); needs a feel pass, not just a re-export.
4. **BB-10** — validate the mantle RPC before four more verbs copy the pattern.
5. ~~**BB-07**~~ — **DONE 2026-07-24**, folded into the Mantle-state pass.
6. **BB-08 / BB-09** together — one change, plus the doc correction.
7. **BB-12, BB-16** — architectural, best done while the traversal component is still the newest thing in the file.
8. Everything else, in whatever order the cleanup naturally touches.

**Added 2026-07-24 (new, from the Mantle pass):**
- **BB-26 (LOW)** — the 22 *pre-existing* transition rule graphs in `Locomotion_v2` are all still named `Transition` and can't be addressed unambiguously by the VibeUE graph services. The 13 added in the Mantle pass follow a `Rule_<From>To<To>` convention; renaming the older 22 to match would remove the trap permanently.
- **BB-27 (MEDIUM, tracked with the clamber polish)** — **clamber anim/action mismatch. Sean PIE read 2026-07-24: "in most cases I get the sense the cat is mantling up and over the lip, but in a few cases the anim didn't look like it matched the action on screen."** Two contributing causes, both structural:
  1. **One clip, variable action.** Measured ledges spanned 27–69 uu across 15 mantles, so the capsule's rise varies ~2.5× while the clip plays the identical pose arc every time — a low ledge gets a full haul-up performance for what is really a step-up. **This is exactly the M5 pivot round-1 lesson** ("lerped keyposes cannot serve both durations" → authored 90° and 180° variants selected by the latched `PivotInitialAngleDeg`). Same fix shape applies: **height-bucketed clamber variants (low/high) selected by a ledge height latched at `StartMantle`**, mirroring `PivotAngleDeg`'s ≥110 selector. The C++ side is nearly free — `MantleTarget.Z − MantleStart.Z` is already computed and logged at entry.
  2. **Forepaws don't counter-animate the capsule rise**, so hooked paws drift up with the body instead of pinning to the lip. Exact compensation can't live in one clip for the same reason as (1). Options: procedural paw-pin in C++ while `bGoMantle`, or fold it into the bucketed variants.

  Accepted stub behaviour for now — Sean: "fine for now… I anticipate a lot of anim work in the future to clean all this up."

- **BB-28 (LOW)** — `Mantle → Jump_Fall` exit rule. Telemetry (15 mantles) shows the phase during a takeover is `Apex` about half the time (velocity is zeroed, so `|Vz| ≤ ApexVelocityThreshold`) and `Fall` the other half. The Apex half exits cleanly straight to `Jump_Land`; the Fall half detours through `Jump_Fall` for ~30 ms with its 0.15 s blend barely started, bleeding a little fall pose into the top-out. **Fix:** delete `Rule_MantleToFall` and simplify `Rule_MantleToLand` to just `!bGoMantle`, letting the pre-existing `Jump_Land → Jump_Fall` escape transition (the predictive-landing miss path) cover genuine mid-air aborts. Strictly fewer rules, reuses hardened machinery. Sean 2026-07-24: "don't mind it right now, can go to the backlog."

**Added 2026-08-07 (from the Steam multiplayer session):**

- **BB-29 (MEDIUM) — no Quit button on the main menu.** `WBP_MainMenu` offers Host and Find but no way
  out of the game; the only exit is Alt-F4 / closing the window. Invisible in the editor (Esc/Stop
  ends PIE) and it surfaced the moment we started living in **packaged** builds for the Steam
  transport testing — every one of tonight's ~8 runs ended by killing the process. Fix is a Quit
  button wired to `QuitGame` (Quit Preference = *Quit*, Specific Player = the local PC). While in
  there, check `WBP_PauseMenu` for the same gap — a quit-to-desktop and/or leave-session entry is the
  natural companion, and with real sessions now working, "leave session" has meaning it didn't before
  (it should `DestroySession` rather than just travel, or the host leaves a stale lobby advertised).

- **BB-30 (LOW) — ~~server rows show `Ping=9999ms`~~ CLOSED 2026-08-09, and it was MIS-FILED.** The row
  never displayed ping at all — `WBP_ServerRow.Construct` is only
  `SessionData → GetServerName → To Text → Txt_ServerName`. The 9999 exists solely in the
  `JoinFoundSession` log line (`CatGameInstance.cpp:325`). No player-facing defect existed. Closed by
  adding a player count (`GetCurrentPlayers`/`GetMaxPlayers`) instead, plus a real defect found while
  looking: the Join button blanked its own label on click (empty `FText` into `SetText`). BB-29 also
  closed the same day — its `WBP_PauseMenu` half remains open, and `UCatGameInstance::QuitToDesktop()`
  now exists as the reusable teardown for it.

**Added 2026-08-09 (from the batch-2 verification session — 2-player, client-side traversal):**

- **BB-31 (MEDIUM) — chimney economy is NET NEGATIVE. Sean: "feels pretty weird", wants it soon, but
  AFTER the bash. This is a TUNING PASS, not a bash item.** Every inter-kick cling *loses* height —
  measured, with no positive value in the sample:

  ```
  Wall attach END — held 0.42 s, climbed -36 uu (kick)
  Wall attach END — held 0.26 s, climbed -18 uu (kick)
  Wall attach END — held 0.29 s, climbed -20 uu (kick)
  Wall attach END — held 0.43 s, climbed -36 uu (kick)
  ```

  `WallAttachPhase` sampled **764 SLIDE against 238 CATCH** — the cat spends ~3× longer sliding than
  gripping. The 0.15 s `WallClingCatchTime` pins Vz, then `WallClingSlideSpeed` 70 runs for the
  remaining 0.1–0.3 s of a 0.26–0.43 s dwell. Presents in play as *"a chimney climb that should have
  reached a ledge just ends with the cat on the ground."*

  **Ledge detection is NOT the cause** — ruled out from the same session's reject histogram. The 241
  `LipTooHigh` samples are the *correct* reading for a ledge genuinely above the band while the cat
  descends past it. You run out of wall before you get high enough. Sean reached the same conclusion
  independently ("not related to replication, can happen in any case") — correct on both counts.

  Knobs: `WallClingSlideSpeed` 70, `WallClingCatchTime` 0.15, `WallBounceVerticalSpeed` 620. Confirms
  and quantifies the CLAUDE.md known-open (*"every inter-kick cling slides 34–117 uu"*). Needs a feel
  round with Sean, not a code fix.
