# Project review — 2026-09-22 (branch `feat/convergence-loop`, tip `1bceac2`)

Full code + Unreal project + Blueprint review. **Read-only — nothing was edited or fixed by the review.** Blueprints were read live in the editor via VibeUE (graphs dumped node-by-node, asset-registry dependencies, CDO settings); the ~17.7k lines of C++ were read by three parallel reviewers (CatBase / traversal+impact+PawPrint / match+shrine+Steam). Findings are IDed **PR-xx** so the owning docs can cite them (the `BB-xx` convention from `bug-bash-backlog.md`, which this review did NOT re-report — existing BB items were cited by ID).

**Evidence tags:** **VERIFIED** = confirmed by reading the code/asset directly in the lead session. **CODE** = reported by a reviewer with file:line, code path confirmed, not re-read by the lead. **PLAUSIBLE** = the code path is real, the in-game symptom has not been observed.

**Overall verdict:** healthy. Everything compiles (all 25 project BPs `BS_UP_TO_DATE`), the RPC doctrine (action RPCs unconditional, mirror RPCs `!HasAuthority()`-guarded) is followed everywhere, Steam net-driver config is correct, nothing editor-only leaks into packaging. The problems cluster in (1) multiplayer edge cases solo/friendly PIE doesn't exercise, (2) Blueprint leftovers, (3) doc/comment drift. Structural concern = file size (`CatBase.cpp` 4.5k lines).

---

## 0. Fix status (updated 2026-09-24)

Batch PR-01…07 built 2026-09-24 (clean build, 0 warnings) on `feat/convergence-loop`.

| ID | Status | Evidence |
|---|---|---|
| PR-01 | **FIXED + PIE-verified** | `OnJumpInputReleased` + `FireDeferredJump`: a deferred launch (coil or buffered retry) fired after release stops one tick after takeoff. Taps 119.2 cm / 0.35 s (×6, each logs `[Jump] … tap released`), holds 240.3 / 0.53, partial holds 136–165. |
| PR-02 | **FIXED + PIE-verified** | Traversal detection + `TryWallBounce` gated on `IsStaggerSuppressing()`. 2P tripwire on the client's cat: 5 staggers → cling `aborted` on both machines same frame, no re-cling inside the window, first bounce 0.459 s after a stagger (window 0.45). |
| PR-03 | **FIXED + VERIFIED (packaged 2-PC Steam, 2026-10-03)** | Both directions: each host logged `Join REFUSED … Aftermath` and the joiner bounced to the title with "The match is ending…". The suggested `bAllowJoinInProgress = false` was a **no-op** — nothing calls `StartSession`, so the session never leaves Pending — and every join is mid-match by design (the host opens the map with `?listen`). Built instead: `ACatGameMode::PreLogin` refuses connections when the phase isn't `Playing` (Sean: only after Playing, not once smashing starts). Log: `[CatMatch] Join REFUSED`. |
| PR-04 | **FIXED + VERIFIED (packaged, 2026-10-03)** | Headless packaged host without the flag: no `PawPrint capture started`, no `Saved/PawPrint`; with `-PawPrint` it starts. Outside the editor PawPrint needs `-PawPrint`; CSVs forced UTF-8 (verified: the log dump is UTF-8 with em-dashes intact). The packaged "no Saved/PawPrint" check waits for the package. |
| PR-05 | **FIXED + PIE-verified** | `Server_BumperHitGC` measures reach to the stack axis (`ACatCenterpiece::DistanceToStackAxis`) and calls `ReceiveHit` directly (host path too — no multicast hop). Client ledge charge landed on section 1, zero rejections. |
| PR-06 | **FIXED + PIE-verified** | `ReceiveHit` rejects swat/impact hits on a section above the top intact one; charges clamp to the top. 13 rubble swats from both cats logged `REJECTED — rubble`, tier HP unmoved. |
| PR-07 | **FIXED + VERIFIED (packaged, 2026-10-03)** | `M_Beacon` present in `Saved/Cooked`. Same class found 10-03 for the impact clips (`/Game/Drafts/Impact`, soft paths in `UCatImpactResponseComponent`'s constructor) — added to `DirectoriesToAlwaysCook`. `/Game/Materials` added to `DirectoriesToAlwaysCook`. Confirm `M_Beacon` in `Saved/Cooked` after packaging. |
| PR-16 | **LIKELY MOOT (2026-09-24)** | The prop sync made intact props server-authoritative (clients follow the server's copy), so a server-only swat impulse is now the right shape. Not re-verified. |
| PR-10 | **PARTIAL** | `AbortAllTraversal` now clears `PendingKickTimer` + `MantleExitBoostTimer` (part of the PR-02 fix). The land-inside-0.22 s ground superjump (attach ended by timeout/wall-lost before the kick fires) is still open. |

---

## 1. Pre-playtest priorities (suggested order)

| ID | Sev | What | Evidence |
|---|---|---|---|
| PR-01 | HIGH | Standstill jump **tap = full hold height** | VERIFIED |
| PR-02 | HIGH | **Stagger doesn't gate traversal** — knocked-off cat re-clings / wall-bounces | VERIFIED (read site) |
| PR-03 | MED→playtest-critical | **Join-in-progress on, no late-joiner catch-up** → can block rematch forever | CODE |
| PR-04 | MED | **PawPrint runs in packaged builds** | VERIFIED (`EWorldType::Game`) |
| PR-05 | MED | **Client charge can't hit elevated shrine tiers** (host/client asymmetry) | CODE, derived |
| PR-06 | MED | **Swatting fallen-tier rubble damages the current tier** | CODE + logs |
| PR-07 | MED | `M_Beacon` may not cook | PLAUSIBLE |
| PR-20 | MED | Title screen runs the whole match stack | VERIFIED |
| PR-22 | MED | Main menu: repeated Find duplicates server rows | VERIFIED |

~~Cheapest PT1 answer to PR-03: `bAllowJoinInProgress = false`.~~ **Wrong (2026-09-24):** a no-op without `StartSession`, and it would forbid the normal join flow if it did work. See §0.

---

## 2. C++ findings

### HIGH
- **PR-01 — standstill jump tap gives the full held jump.** `CatBase.cpp:4061-4065` arms `JumpAnticipationTimer` (0.12 s) instead of `Jump()`; `:4237-4244` fires `Jump()` on expiry. A release inside the window runs `StopJumping` (IA_Jump Completed, `:895`) *first*; the late `Jump()` then sets `bPressedJump=true` and nothing clears it until `JumpMaxHoldTime` (0.18 s) → ~240 cm instead of ~125. Variable height is lost for every standing jump. Fix sketch: remember "released during coil" and call `StopJumping()` right after the deferred `Jump()` (or let the hold clock start from the press).
- **PR-02 — stagger doesn't suppress traversal.** `IsStaggerSuppressing()` is read only in `Move()` (`CatBase.cpp:944`). `StartStagger` (`CatImpactResponseComponent.cpp:409-423`) aborts traversal once; detection (`CatTraversalComponent.cpp:357-368`) and `TryWallBounce` (`:1110-1128`) never check it. After the 0.12 s `WallAttachCooldown` a cat launched into a wall re-clings (cling zeroes XY → knock-off cancelled); a jump press near a wall mid-stagger fires `DoWallBounce`; a rising stagger can arm a mantle. Violates impact-outranks-traversal (`Docs/impact-response.md`). The 09-12 tripwire round couldn't catch it (no held input; tested abort, not re-attach).

### MED
- **PR-03 — late joiners.** `CatGameInstance.cpp:276` `bAllowJoinInProgress = true`; `ACatGameMode` has no `PostLogin`/`HandleStartingNewPlayer` override. Joiner during Aftermath: no phase RPC → no scoreboard, full movement, and `AllPlayersReadyForRematch` waits on a `bWantsRematch` they have no UI to set → host's Play Again silently dead (the BP button just no-ops, PR-24). Joiner after a tier fell: `Multicast_ShatterSection` isn't replayed and `OnRep_State` doesn't shatter fallen sections → intact solid tiers on their machine. (Same gap exists for ordinary props.)
- **PR-04 — PawPrint ships.** `PawPrintSubsystem.cpp:141` accepts `EWorldType::Game`; no `WITH_EDITOR`/build-config gate. Packaged builds: GLog tap on every line (50k line / 40k-per-channel buffers), a CSV dump to `Saved/PawPrint` on every world teardown (each map travel, unpruned), plus the BB-21 `+=` string-build hitch during travel. (The Slate window IS correctly `WITH_EDITOR`-guarded; Build.cs adds editor modules only under `Target.bBuildEditor`.) Also `DumpToCSV` saves with auto-detect encoding (`:318-319`) → em-dashes make the log file UTF-16 — the real cause of the "two files, two encodings" note in `Docs/tooling.md`; force UTF-8.
- **PR-05 — client shrine charge range.** `Server_BumperHitGC` (`CatBase.cpp:244-251`) checks `MaxReachCm = 300` against `GCActor->GetActorLocation()` = the shrine's base centre on the ground; a cat on the base ledge (z≈330, r≈125) is ~350 away → every client ledge charge rejected. The host calls the multicast directly and skips the check. Fix sketch: route shrine hits straight to `Shrine->ReceiveHit` in `Server_BumperHitGC` with a range check against the section's own position — which also removes the multicast-as-RPC traffic (see §5).
- **PR-06 — rubble hits count on the live tier.** `CatCenterpiece.cpp:344`, `:399-401`: tier is taken from `SectionIndexOf(FHitComponent)`; the swat sweep (ECC_Destructible) still finds debris from a fallen section → counts as a "low" hit. Logs show `swat ... on section 1 (low) — 8 dmg -> tier 4/4 at 8/100` after section 1 fell. Fix: reject `SectionIndex > TopIntactSection()` / check `bSectionIntact` (as the bulldozer does).
- **PR-07 — `M_Beacon` cook (PLAUSIBLE).** Referenced only via `ConstructorHelpers` on the native CDO (`CatCenterpiece.cpp:157`); the placed instance matches default so the umap doesn't import it; not in `DirectoriesToAlwaysCook`. Check the cook log / staged pak before the 2-PC test.
- **PR-08 — shrine prop-impact path has never fired.** `CatCenterpiece.cpp:349-369`: zero `[Finale] impact on` lines across all 10 logs (likely `GetComponentVelocity()` ≈ 0 on a GC, or no hit events on kinematic sections — PLAUSIBLE). Latent if ever fixed: no `OtherActor == this` guard (fallen-tier chunks landing on the tier below would resolve to the last swatter and cascade tiers every 0.4 s), and the 50k threshold uses `GetMass()` (unscaled 1950 kg → ~26 cm/s passes, not the header's "245 kg at 200 cm/s").
- **PR-09 — scramble/wall-run from the ground stays grounded on the server (PLAUSIBLE).** Owner switches to `MOVE_Falling` (`CatTraversalComponent.cpp:736-745`); `Server_SetWallAttach` → `StartWallAttach` (`CatBase.cpp:1904`) doesn't → server walking mode discards the vertical velocity `DriveWallAttach` writes. BB-14's 2P round covered mantle/transfer, not scramble.
- **PR-10 — the delayed cling-kick outlives its guards.** `:263-281`, `:1039-1051`: a pending kick is cancelled only if the attach is still live. If the attach ends first (Timeout/WallLost), `DoWallBounce` has no airborne check → a cat that lands inside the 0.22 s window gets the ground "superjump" (620 up / 420 lateral) the comment says is prevented. `AbortAllTraversal` (`:1075`) doesn't clear `PendingKickTimer` or `MantleExitBoostTimer` → the kick fires after a stagger/unpossess and overrides the stagger launch.
- **PR-11 — lagging-server start functions (PLAUSIBLE race).** `StartWallTransfer` (`:1390`) silently drops a request while the server is still in WallTransfer (a buffered jump chained on the first cling frame can be dropped server-side while the owner crosses). `StartMantle` (`:1929`) only refuses if already mantling — it overwrites a live WallAttach/WallTransfer without its `End*` → `bGoWallAttach` can stick true on proxies. Owner-side `EndMantle(false)`/`EndWallTransfer(false)` are never mirrored to the server.
- **PR-12 — `EndWallTransfer` always forces Falling + zero velocity** (`:1582-1586`), unlike `EndMantle` which only restores if still Flying. A `Server_WallBounce` landing mid-transfer on a lagging server gets its launch wiped.
- **PR-13 — sprint turn rate sticks after a grab.** `CatBase.cpp:2577-2580`, `2598-2605`: `ApplyGaitMovementSettings` early-outs while grabbing; `RestoreNormalMovementSettings` restores `MaxWalkSpeed` but not `RotationRate`. Grab while sprinting, drop Shift, release → trots at 400 turning at 150°/s until sprint is toggled.
- **PR-14 — grab input breaks the wall-kick turn.** `RestoreNormalMovementSettings` unconditionally sets `bOrientRotationToMovement=true` (`:2603`); a missed grab (`Client_GrabFailed`) or a release during a kick's yaw hold (`CatTraversalComponent.cpp:1343`) snaps the body to velocity mid-turn.
- **PR-15 — client charge-shatter for ordinary props is not rate-limited.** `CatBase.cpp:542-547`, `236-251`: a charging client overlapping an intact prop sends a Reliable `Server_BumperHitGC` every tick until the collision flip round-trips (indefinitely while the server rejects for drift); each accepted call re-multicasts `ForceShatterGC`. The shrine path has a 0.5 s limit (`:513-514`).
- **PR-16 — swat impulse on GC props is server-only.** `HandleSwatHit` `AddImpulse` (`CatBase.cpp:2155-2158`) on the server's copy only; GCs aren't replicated → another drift source feeding the 300 cm rejections (sibling of the queued drag-drift sync). Cross-check against `BPC_ChaosItem`'s `Multicast_ApplySwatImpulse` before fixing — the two may double-push on the server.
- **PR-17 — server yaw chase vs orient-to-movement (PLAUSIBLE).** `CatBase.cpp:2879-2890`, `4009-4021`, `2087-2093`: `bHasClientTurnTarget` only clears at `!bGoTurn` and within 0.1°; the target freezes at the last yaw sent during the ~0.3 s `TurnRateAnim` decay. Running a new heading → chase and orient settle at a 10–30° offset → proxies see a crabwise run until the next turn.
- **PR-18 — `bIsSprinting` replicates back to the owner (PLAUSIBLE).** `:2645`, no `COND_SkipOwner`; a Shift tap inside one RTT gets overwritten by the stale server value → gait flip and a false start coil (`bSprintOnEdge`, `:1686`).
- **PR-19 — CMC modifiers aren't in saved moves (architectural, PLAUSIBLE).** Braking/accel/jump-gravity changes reach the server as separate RPCs or are recomputed from local state (`:1394-1398`, `1571`, `1827`; `GravityScale` `4169-4206`) → ~½ RTT of replay with different params → corrections at pivot/stop/burst edges and gravity swaps. Related to BB-12/BB-14. Long-term fix: custom saved-move flags, not more mirror RPCs.

### LOW
- `CatCenterpiece.cpp:418-426` — `HitSetThisWindow.Num()` still counts a player who disconnected mid-window (co-op multiplier inflated until the window lapses).
- `CatGameMode.cpp:795` — a leaver's row + points vanish (PlayerState destroyed, no inactive list); props they touched credit nobody. `LastAttackers` (`CatGameMode.h:283`) is never pruned.
- `CatGameState.cpp:156` — `OnMatchPhaseChanged` only broadcasts from the OnRep, never on the listen host (nothing binds it today — a trap).
- `CatPlayerController.cpp:64-72` — closing the pause menu during Aftermath forces GameOnly + hidden cursor, undoing the scoreboard's GameAndUI.
- `CatGameInstance.cpp:181-198`, `418-434` — a second Host/Join while a destroy is pending overwrites `DestroySessionCompleteDelegateHandle` (leaked binding; UI busy-guard makes it unlikely).
- `FinaleChaosValue` 500 (`CatCenterpiece.h:143`) is a score-like number outside `DT_ChaosRewards` — only weights the hotspot, not player-facing; acceptable, doc it.
- `CatCenterpiece.cpp:926-949` — per-tier "+0.5s" speed probe is diagnostic scaffolding logging at `Log` on every machine.
- Traversal: `bEnableWallScramble=false` with `bEnableWallRun=true` still scrambles head-on ≥450 (`:629`, `:680-692`); the mantle validator omits `MantleForwardClearance` (`:1897` vs `:447-450`, `:505` — worst legit reach ~76 vs 77 bound; raising the knob breaks far catches); `Server_SetWallAttach` passes rise/run speeds unvalidated and `Server_WallBounce` has no probe/cooldown (`CatBase.cpp:1884`, `1904`); the GC skip filter covers only the chest probe (attach-alive `:949`, transfer far-wall `:1175`, lip/side traces don't) → a transfer can target an intact prop; balance assist = ≥12 line traces per grounded frame per cat on owner+server and writes velocity outside the CMC on the server (`:1659`, BB-14 class).
- CatBase: `RestoreAllCMCOverrides` (`:2673-2719`) doesn't clear `bGoTurn`/`bHasClientTurnTarget`/`bIsTurningInPlace`/`JumpAnticipationTimer`/`bGoWallKick`/`WallKickAnimTimer` (unpossessed mid-turn-in-place stays in Turn on proxies; BB-16 class); `MovementBrakingFriction` is inert outside stops (`:158`, `:1634`); `SeesawToy::PlankTiltLimitDegrees` applied only in the constructor (the CMC-tuning trap) and the plank is both replicated and locally simulated (PLAUSIBLE fight); `static int32 LocoMachineIdx` (`:812`) goes stale on ABP recompile (telemetry only); bump-push `min(GetMass(), BumpPushRefMass)` is always 250 (`:569`); `WakeAllRigidBodies` every tick near debris on every machine (`:589`) keeps debris awake against the sleep tuning; IMC added only in `BeginPlay`/`OnRep_PlayerState` (`:118-125`, `:2727`) — `NotifyControllerChanged` is the robust hook (PLAUSIBLE).
- Dead state: `TimeInRun`, `LaunchVelocityZ` (written, never read), `bIsCommittingTurn` (never written — check the ABP), `ECatMoveType::Crouch`, `ETraversalReject::NoFacing`, `Solve()`'s `SlopeZU == SlopeU` (ratio always 1, `:80-82`), the empty `Tick` on the tickable `UPawPrintSubsystem`.

---

## 3. Blueprint findings (read live in the editor)

**Clean:** all 25 BPs compile up to date; `GM_CatVentures` wiring correct (BP_CatGameState / BP_CatPlayerController / PrimeCatBase / CatPlayerState, `DT_ChaosRewards`, `ChaosThreshold` 175, no `MapObjectiveTable`); destructible/ambient children have `bCanEverTick=False` (the compiler pruned their pass-through Tick events — not a perf issue).

- **PR-20 — `GM_TitleScreen` runs the whole match stack.** It is a child of `GM_CatVentures`, so `Map_Title` gets `BP_CatGameState`, `BP_CatPlayerController` (whose BeginPlay creates `WBP_ChaosHUD` behind the main menu) and the C++ PC BeginPlay forcing GameOnly + hidden cursor (`CatPlayerController.cpp:39-47`) against the menu, plus the match phase machine and `DT_ChaosRewards`. Should be a lean menu GameMode (plain `AGameModeBase` + plain PC).
- **PR-21 — `BP_CatGameState` carries a dead second score system.** BP vars `TotalChaosScore`/`TargetChaosScore`/`bWinTriggered`, function `AddChaosScore` (→ `Multicast_ChaosComplete`, an **empty** custom event), `OnRep_TotalChaosScore` → `HUD_Ref.UpdateChaosBar`. Nothing calls `AddChaosScore`; the HUD bar is bound to the C++ `ChaosScore`/`ChaosThreshold` (`Get_ChaosProgressBar_Percent`), which also overrides `UpdateChaosBar` every frame. The dead path makes `BP_CatGameState` hard-depend on `BP_CatPlayerController` + `WBP_ChaosHUD`. Delete it (and `UpdateChaosBar`).
- **PR-22 — `WBP_MainMenu`: Find twice duplicates server rows.** `SB_ServerList.ClearChildren` is only on the join-failed path; the Find handler appends. The 15 s timeout timers (`Set Timer by Event`) are never cleared, so a Host success arriving after the timeout still opens the level.
- **PR-23 — `BP_CatPlayerController` event-graph defects.**
  - The cleanup chain (validated Get `MeowTimeWidget` → `RemoveFromParent` → validated Get `MeowAudioComponent` → `Stop`) has **no exec input** — orphaned; the stinger is never explicitly stopped.
  - `OnShowScoreboard` calls `MeowTimeWidget.RemoveFromParent` **unvalidated** → Accessed None if the Warning phase was skipped (late joiner, PR-03).
  - `OnCinematicTakeover` (fired locally on the client by `HandlePhase_FinalCut`) routes through `Client_StartCinematic`, a Client RPC called on the client — a hop that never crosses the wire.
  - Tick tracker-camera: `IsCinematicActive` is never reset, no IsValid on `TrackerCamera`; rotation `RInterp` speed 100 is effectively a snap; mixes Tick delta and `GetWorldDeltaSeconds`. Coexists with the C++ aftermath orbit camera — two camera systems.
- **PR-24 — `WBP_RaidScoreboard`: host Play Again silently no-ops** when not all ready (no feedback, button not disabled). Casts to `BP_CatPlayerController` where the C++ `CatPlayerController` suffices.
- **PR-25 — `WBP_MeowTime.StartMeowSequence` plays nothing (very likely).** `Play Animation`'s `InAnimation` is unconnected (a widget-animation pin can't hold a literal) → MeowTime is visually inert.
- **PR-26 — `BPC_ChaosItem`.** Scoring (`ReportItemDestroyed`) is chained behind a successful `Cast(GetPlayerController(0))` → `RegisterDebrisActor`; fine on a listen server, silently no scoring on a dedicated server. The break event is bound twice (`BP_Destructible_Base`'s component-bound `On Chaos Break Event` → `Native Shatter`, AND `BPC_ChaosItem` BeginPlay binds `OnChaosBreakEvent` → `Native_Shatter`) — only the two Do Once nodes keep it single. Heavy-prop swat branch `then` is unconnected (heavy props ignore swats — confirm intended).
- **PR-27 — `WBP_ChaosHUD`.** Tick rebuilds `GetObjectiveChecklistText` every frame (objectives are tabled on this branch); `CheckMeterWarning` hardcodes 0.6, duplicating C++ `UnlockPercent`/`UnlockChaosPercent` 0.6 — drift risk.
- **PR-28 — leftovers.** `BP_TestActor` (unreferenced, ticking, on-screen Print String — violates the logging rule); `BP_CatToy_Base` (empty graph, only in TestMap_02); `PrimeCatBase` raw `C` key → `SetControlRotation` via `GetPlayerController(0)` outside Enhanced Input; `WBP_ScoreRow.SetData` has 7 orphan duplicate nodes.
- **ABP note (LOW):** `ABP_Cat_V2` `BlueprintUpdateAnimation` copies ~50 vars on the game thread (52 Set nodes). Fine at 4 cats; Property Access + thread-safe update is a later-stage option, and it would remove the hand-maintained mirror layer.

---

## 4. Doc / comment drift found

- `Docs/catbase.md` Interaction: said the host calls `PerformInteractTrace()` directly — code calls `Server_Interact()` unconditionally (`CatBase.cpp:2196-2199`). **Fixed in the doc 09-22.**
- `Docs/catbase.md` Mouth Grab: said only the server clears `bIsGrabbing` — `Multicast_Grab`/`Multicast_ReleaseGrab` write it on every machine (`:2414`, `:2461`); only the `UpdateGrab` auto-cleanup path is authority-only (`:2504`). **Fixed in the doc 09-22.**
- `Docs/match-destruction.md`: line 9 `ChaosThreshold = 100`; line 24 "MVP even-split" (superseded by attribution on the branch); the "Untested … two players" note (7 two-player rounds have since run). **Annotated 09-22.**
- `CatCenterpiece.h:4-7`, `:303-305` still describe the old "every cat must hit inside a StageWindow" rule; `ECatFinaleEvent::WindowExpired` / `WrongSection` (default mode) are never sent; "NEEDS %d CATS ON TOP" text dead; `FCatFinaleState` still replicates `CatsHitThisWindow`/`WindowEndsAt`/`RequiredCats` with changed meaning; the `ImpactMassSpeedThreshold` comment contradicts the `GetMass()` gotcha.
- CatBase comments: Tick (`:641-643`) and banner (`:1986`) reference root-motion turn montages / `TryTurnInPlace` (procedural now); bulldozer comment (`:540-541`) says no push below charge speed (bump-push does); RPC doctrine block (`:2255`) says hand-dispatch is gone (bumper paths `:223-232`, `517`, `545` still hand-dispatch); `ClientTurnTargetYaw` says "at the turn speed" (it's exponential); dead comment block `:3501-3507`.
- Traversal comments: "Why 45°" (`LaunchDeg` is 55, `:25-30`); `ProbeWalls` "forward-only" (`:163`); Fence Trot block (`:1609-1622`) describes a deleted right-vector probe; header `ECatTraversalState` references the 1.07 s JumpDown clip; orphan "Seconds for the whole crossing" on `WallTransferPlayRate` (h:311); `WallBounceReach` "single forward probe"; `CatImpactTypes.h` "v1 implements Flinch only"; duplicated timeout comment `:932-937`; 6+ "X is GONE" tombstones in the header.

---

## 5. Structure & maintainability

- **File size.** `CatBase.cpp` 4,492 lines / header ~2,000 (~170 properties), much of it design history that belongs in `Docs/`. Extraction candidates, cheapest first: camera weight (already the named valve) → pose layer (foot IK, landing cushion, slope/spine, wall-hug/crouch-drop tables — one shared mesh-transform write) → weighty locomotion (pivot/stop/start + their 9 mirror RPCs) → mouth grab → destruction helpers (`ForceShatterGC`, `CatShatter` are static and called by the shrine; they don't belong on the character). The wall-kick clip-time/yaw-sweep/anim timers in `ACatBase::Tick` (`:663-760`) belong to the traversal component; the telemetry block (`:762-865`) should be its own function.
- **Coupling.** The traversal component writes ~15 `ACatBase` fields through `friend` access; the kick-anim reset (`bGoWallKick`/`bWallKickArcPhase`/`WallKickAnimTimer`) is repeated 4× — one helper on `ACatBase`.
- **`CatCenterpiece.cpp` (1,242 lines)** mixes server rules (ReceiveHit / stage machine / presence), all-machine cosmetics (readout, beacon, tint, eruption, reveal) and diagnostics; splitting cosmetics out makes the authority boundary legible instead of scattered `HasAuthority()`.
- **Duplication:** `PieceWorldCOM` copied from `CatShatter::PieceWorldCOM`; eruption hardcodes `RefMass = 250` instead of `BumpPushRefMass`; the per-chunk impulse loop exists 3× (bulldozer, eruption, burst); Catmull-Rom sampler 2× (`CatTraversalComponent.cpp:43` + lambda `:2039`); `Solve()` recomputed every tick in `DriveWallTransfer` (could be computed once at start).
- **`ACatGameMode`** now owns phase machine + objectives + attribution + finale bookkeeping — attribution (`NoteAttacker`/`ResolveAttacker` + map) is a clean component candidate.
- **Shrine hits go through `Multicast_BumperHitGC`** — a multicast used as an RPC; every client receives a message only the server acts on (see PR-05's fix).

---

## 6. Design read (lead reviewer's opinion, not a defect list)

Written from code, docs and notes — **not from playing the game.**

- **Strong:** the fantasy is legible in one sentence (cats knocking things over, co-op, Japanese suburb); movement feel investment is unusually deep and is the hardest thing to retrofit; **the Shrine is the right structural move** — it makes traversal serve destruction (climb to smash top-down), the co-op multiplier pulls players together for a natural climax, and ambient props cleanly separate messing-around from progress.
- **Risk — polish asymmetry.** Movement has had 20+ rounds per verb; destruction (what players do most) rests on **one Geometry Collection asset** in the whole project, orange S/M/L placeholders, and an inert MeowTime. A destruction game is judged by its destruction (break variety, sounds, chain reactions). C-2 (kit decision + test-fracture real meshes) likely matters more to the playtest than more movement work.
- **Risk — signature verb.** The iconic cat move is the slow deliberate *nudge off the ledge*. If that one interaction (nudge → teeter → fall → shatter, maybe a beat of eye contact) is the funniest thing in the game, it's the identity and the trailer. Worth checking the swat/nudge on a mid-height counter prop feels that good.
- **Risk — sandbox with a timer.** Chaos sandboxes are fun for ~15 minutes; what brings friends back is escalating goals (objectives, tabled — fine for PT1) or a counterforce (Untitled Goose Game had the humans). Watch in the playtest for when the fun flattens and whether the Shrine arrives before or after that point.
- **Risk — scale vs density.** 3× plan scale with 19 props in the hero house: cats want dense clutter (shelves of knick-knacks). Props per room may matter more than house size.
- **Playtest questions to go in with:** time-to-first-laugh; do players converge on the Shrine on their own or need herding; which prop do people return to and which do they ignore.
