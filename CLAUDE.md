# CLAUDE.md

## Specific Instructions

**THESE ARE THE GOLDEN RULES. They outrank every other instruction in this file.**

Before changing code explain what you've discorved in your investigations. I want to know whats up before you make edits.

**Precedence.** Parts of this file are GENERATED — currently the `<!-- BEGIN VibeUE -->` … `<!-- END VibeUE -->` block at the bottom, written by `VibeUE.GenerateAgentConfig` and overwritten wholesale on every re-run (so never edit inside it, and never put anything you want to keep there). Generated guidance is a *reference for how to drive the tools*, not a mandate about how to work with me. **Wherever it conflicts with this section, this section wins.** Three conflicts exist today and are resolved as follows:

- It says *"execute multi-step tasks straight through — don't pause"*. **No.** Report findings and wait for my go before making edits, per the rule above. The checkpoint is the point.
- It says *"commit at milestones"*. **No.** Commit only when I ask.
- It says *"append gotchas to this file"* as you go. **No.** This file and everything in `Docs/` are curated; propose additions and let me decide.

If a future generated block adds a directive that contradicts this section, follow this section and tell me about the conflict.

**The All Clear: approval is per milestone (Sean, 2026-12-22).** His words: "Once I approve a milestone, you have autonomy to complete that milestone. I don't want to manually approve routine engineering decisions, implementation approaches, individual features, rebuilds, testing, bug fixes or iteration." For this project it replaces the wait at every step in the first rule above and in *Rhythm* below.

- Report the approach once, before a milestone's first edit. After his go, build, test, fix and iterate to a playable result without asking again, using parallel agents and independent reviews where they help.
- Close and reopen the editor as needed. Check for unsaved work first, and never discard any of his.
- Interrupt him only for a creative decision that changes the approved scope, a real blocker, a risk to existing work, or a milestone playtest.
- Milestones run one at a time, each with his playtest and approval before the next. M1 onwards, construction in the Pound, packaging, commits and publishing each still need his separate go.
- Milestones so far: **M0, the Toy Bench, approved 2026-12-22** (`Proto_ToyBench`). Plan: `Saved/.Aura/plans/catbound-the-all-clear-2026-12-22.html`.

**Who does the work (2026-11-28).** The model Sean talks to is the ORCHESTRATOR (whichever model the session runs; Opus 5.6 for the integrated Cat Holding pass, 2026-12-21): it talks with Sean, investigates, reports findings, plans, and checks what comes back. Once Sean gives the go to build, the orchestrator picks who does each task — itself, or a subagent on a cheaper model (the Agent tool's `model`) — by **the cheapest route to a finished, correct task**, not the cheapest token.

- List prices per million tokens in / out (2026-11): Fable 5.2 $8 / $40 · Opus 5.5 $4 / $20 · Sonnet 5.5 $2 / $10 · Haiku 5.5 $0.10 / $0.50. Re-check when a model changes.
- **Haiku** — reading with little judgement: searches, log and CSV reads, inventories.
- **Sonnet** — building to a spec the orchestrator has already written: mechanical multi-file C++ edits, tuning-knob plumbing, script changes.
- **Opus** — building that needs its own judgement inside one system.
- **The orchestrator keeps** small edits (a subagent starts blank and must read the owning doc first, which costs more than a small edit saves), every diagnosis, and anything in CMC precedence, replication or feel tuning.
- **The golden rules do not delegate.** Findings and Sean's go happen in the orchestrator before any subagent builds. Subagents never commit and never edit this file or `Docs/`. One agent at a time on the live editor and on builds. Every brief names the owning doc to read. The orchestrator reads the diff before calling it done, and the report says which model did what.

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Working agreement (2026-12-15; roles updated 2026-12-17)

How the pound phase is run. The golden rules above still outrank all of it.

- **Roles (updated 2026-12-17).** Sean is Creative Director and approves implementation. Claude Code owns direct project implementation, the repository and its technical documentation. **Codex is Lead Producer,** alongside its independent reviews, visual references and creative consultation, and owns the production records kept outside the repository in `C:\Users\funke\Documents\CatVentures - Production\` (`PRODUCTION.md`, `SESSION-HANDOFF.md`, `ROADMAP.md`, `DECISIONS.md`, `PLAYTESTS.md`, `BACKLOG.md`). **At the start of a session, read `PRODUCTION.md` and `SESSION-HANDOFF.md` there if the folder is reachable, and tell Sean where they differ from this file.** The repository owns implemented state and approved creative direction; an entry in that roadmap is not a build approval. Sean's rulings often arrive as pasted briefs he develops with Codex: the decisions are his, the wording may not be — do not quote it as something he typed.
- **Puzzle design (Sean, 2026-12-17).** "Design the facility for humans, let the cats exploit it, and prioritize readability from the player's perspective." Say what the staff use a mechanism for before designing the puzzle; cut any part the staff would not need; everything diegetic — no markers, numbers, bars or tutorial text. Owner: `Docs/pound-environment.md` §13.
- **Rhythm.** Investigate → report → Sean's go → build → look at the result → short report → Sean plays. His approval checkpoints are the point.
- **Planning stays concise and proportionate (Sean, 2026-12-15).** For established environment production a short chat summary is enough before approval: what, where, the sizes chosen, any real decision. No elaborate HTML proposals, diagrams or perspective mock-ups unless he asks for them or a significant design decision warrants them (the facility master plan was one). Read the relevant sections of docs and sources, not whole files again; reuse what is already known in the session; decide modelling and implementation details autonomously inside the approved scope; do not investigate hypothetical edge cases or unrelated technical questions. "I want the majority of our time and token expenditure going towards building the game."
- **See it before you say it.** Never describe work as visually complete without having looked at it; compare with the reference image.
- **Reports.** An illustrated HTML page at each **completed milestone** — real renders, reference comparisons, concise findings — goes to `Saved/.Aura/plans/` (local, git-ignored). Plans meant to last are tracked in `Docs/plans/`. Keep reports concise unless a significant decision is needed. **Substantial visual and performance investigations get the same kind of page (Sean, 2026-12-20).** It holds before-and-after images from the same camera, the measurements, the trade-offs and the recommendations. The model is the performance Step 1 report, `pound-perf-step1-2026-12-20.html`, made by `make_page.py` in its folder, which reads the numbers straight from the captures.
- **Delegation.** Well-defined, repetitive modelling to a written spec goes to a cheaper model (batch 3's small props went to Sonnet); art direction, integration, the live editor and quality control stay with the orchestrator (`Docs/environment-pipeline.md` → *Handing modelling to a cheaper model*).
- **Momentum.** The goal is the built world. Record a non-blocking finding in one line and carry on; movement, animation, networking and test-tool work stay parked unless they stop the environment being built or played.
- **Editor.** Ask before closing an editor Sean has open. The editor stages assets when it saves them — re-add every asset immediately before a commit.

## Project Overview

**Current state, 2026-12-20 — READ THIS FIRST.** Branch **`feat/pound-environment`** (pushed; the Pound over Steam is committed as `68e4d59` — see *2026-12-18/20* below; performance Step 1 as `2e2b239`). **The pound is the complete development focus:** the animal pound the cats break out of, built as one continuous explorable facility to an approved reference image as "professional greybox art" — Blender-scripted assets, generated Unreal maps — a look that may become the production art direction. The Japanese town is parked; multiplayer stays fundamental and every required progression interaction stays solvable solo; the chaos match is not the intended primary loop. Guiding statement, adopted by Sean 2026-12-15: *"A graceful cat in a precarious world."* **Built:** the kennel benchmark and kit batches 1–3 (Phase 2, all approved by Sean); **section 1, the furnished cat holding block — map `Pound_CatHolding`;** and **the complete shell of the whole facility — map `Pound_Facility` (2026-12-16):** the master plan's 40 × 28 modules on four levels — a basement with pipe tunnels and the hidden Old Kennels, the ground floor round the Garden and the Main Hall, an upper floor with a glazed bridge and galleries, walkable roofs, three stairs, a fire escape and a delivery ramp. Section 1 stands furnished inside it; everything else is unfurnished architecture under working light. 108 kit meshes in seven batches, one plan file (`Tools/Pound/facility_plan.py`), one generator. Sean walked it and had it committed (of the ground floor: "I'm extremely happy with the direction"). **Extensive environment construction and furnishing are PAUSED (Sean, 2026-12-16). Gameplay development began on 2026-12-17 with the first co-operative encounter, The Lockdown, inside Cat Holding in `Pound_Facility` — milestones 1 and 2 are built, played and approved by Sean, committed and pushed:** a scale (the weighing pad of a trolley bay) lifts a goods hatch over the hall's south door in proportion to the weight on it — one cat's weight lifts it 64 cm, a cat passes from 47 — and anything loose counts, so one cat can hold it for a friend and a cat alone can stack its way out. 212 loose weighted props, three-lamp indicators, a hydraulic ram, a blue conduit, a sign and floor paint; C++ in `CatScaleGate.h/.cpp`, kit batch 7, zone `Lockdown` (`Tools/Pound/unreal/pound_lockdown.py`). There is no sound yet: eight empty sound slots and the list of files wanted are recorded. **Sean's design principle for every puzzle from now on (2026-12-17): "Design the facility for humans, let the cats exploit it, and prioritize readability from the player's perspective."** Owner of all of it: `Docs/pound-environment.md` §13. **2026-12-18/20 — multiplayer reliability and the Pound over Steam** (each step on Sean's go, delivered as pasted briefs). Stage 0 measured the multiplayer faults (`Saved/Pound/Stage0/`). **Committed and pushed:** prop-sync Fix 1 (the server sends only what each client's connection will carry; late joiners catch up in 2–4 s), 1A (a guest's placement cannot run away), 1B (another cat's grab never wakes a guest's follower) — `2493c77`; Fix 1C lost-prop recovery with its safeguards — `125aa54` (owner `Docs/match-destruction.md`); Fix 2 (the grab sweeps from the cat's body, no longer from the camera-following head) and 2B (the prop is drawn to the mouth, the head aims at the bite on every machine, PawPrint `Grab_*` channels) — `ff3a3d7`, played and accepted by Sean (owner `Docs/catbase.md`; one bowl-stack grab at 14 cm parked as polish). **The Pound over Steam — committed `68e4d59`:** the adventure mode `ACatAdventureGameMode` / `GM_PoundAdventure` on `Pound_Facility` (no Chaos HUD, score, objectives or phases; guests arrive beside a friend; a cat that falls out of the world is put back; a leaving cat lets go), temporary C++ menus (Play Solo / Play With Friends / Join a Friend / Quit; pause Resume / Leave Adventure / Quit) on the new `Map_PoundMenu`, now `GameDefaultMap` (`Map_Title` and the Chaos front end untouched), friends-only Steam lobbies, failure messages and stale-session cleanup; packaged to `ArchivedBuilds\Windows` (Playtest 1's archive kept as `ArchivedBuilds\Windows_PT1_2026-10-03`). **Sean's two-PC Steam test, 2026-12-20, Steam build 27558927 — accepted as a functional multiplayer milestone:** both PCs hosted and joined; friend discovery, invites, Join Game, movement, grabbing, shared physics, the Lockdown, late joining, world-state sync, disconnects, reconnects and held-object recovery all passed. Three issues: **significant shadow-related performance problems** (facing into the Pound PC1 ≈ 45 fps — render thread 22.1 ms against GPU 7.7 — and PC2 28–32; PC1 ≈ 200 with shadows off), slight stutter on remote cats and the guest's gate, and about two seconds of movable-prop pop-in on joining — **the last two parked**. `Content/Maps/Pound_RoomKit.umap` stays modified on purpose. What is built and verified, the distribution record and the test: `Docs/multiplayer-steam.md` → *The Pound over Steam*, *Distributing the adventure build* and *The two-PC Steam test*. **Performance, 2026-12-20.** The investigation of `Pound_Facility` found the cost was CPU shadow setup: 125 shadowed lamps over 6,526 non-Nanite meshes. Its **Step 1, Nanite on the 85 opaque kit meshes** (the tree excluded; the kit importer owns the standard), was **played and accepted by Sean and committed as `2e2b239`.**
- Measured on PC1, packaged, facing into the Pound: 44 → 144 fps. Sean saw about 103 fps at the Lockdown gate and 140 in the Garden: "The game feels substantially better."
- Costs: GPU memory +0.8–1.0 GB and +2.1 MB of upload. Neither PC2 nor Steam has the build.
- **Further rendering optimization is PARKED by Sean:** steps 2–5 are not approved and no further Steam upload. The Z-fighting, shadow flicker and wall banding he saw (new or old not established), the VRAM overhead and the VSM overflow warning are recorded, not investigated.
- Record: `Docs/pound-environment.md` §12, *Performance investigation*. Both packaged builds and the evidence in `Saved/Pound/Perf/` are kept.

**Now (resume here, 2026-12-21): Cat Holding's first integrated gameplay pass is built, played by Sean ("felt good"; happy with the direction) and committed.** Awaiting his next playtest and his next assignment.
- **State on 2026-12-22.** The pass is `7a83556`, its docs `73d0efb`, both pushed. Sean has since played the cleared room again and accepted the lighting. Next: the feasibility investigation of Puzzle GDD 01, *The Gate Under the Lantern* (investigation only, nothing approved for building).
- **2026-12-22, later: the brightness swing had a second, separate cause, and Sean found it.** The grab highlight darkened the whole room whenever anything was lit. Corrected in `PP_GrabHighlight` and measured in all four states; **played and accepted by Sean the same day.** The exposure fix below stands: it is another fault. Both, side by side: `Docs/pound-environment.md` §13.
- **What plays:** the cats start in shut kennels on an ordinary day; the power fails; red beacons come on; at 26 s all 31 connected kennels open. Enough weight on the scale (1.17 cats) for 0.5 s and a mechanical catch takes the hatch: the room clears at that moment with the cats inside, and the hatch goes on to 135 for good. The corridor stays in Lockdown. A warm line marks the one object the cat would take.
- **To skip the opening while testing:** `cat.Opening.Auto 0`; `-1` is normal and must be left so. `cat.Puzzle.Reset` resets the puzzle.
- **Provisional:** the opening's lengths (14 / 4 / 8 s), the working light, the beams, the doors' liveliness, the siren's timing.
- **Biggest gap: sound and music.** Sean and Codex develop them in a separate session. Every moment has an empty slot; **no audio work is approved.**
- **Exposure fix, same day:** a cleared area's exposure volumes must win inside its own walls, or its neighbours' values leak in through them. Do the same for the next area that clears.
- **Not tested:** Steam, a packaged build, PC2. **Not approved:** packaging, Steam, audio, further construction, Puzzle 02, and the Catbound Puzzle GDD (a separate creative workstream).
- **Record:** `Docs/pound-environment.md` §13 → *The first integrated gameplay pass*; direction in `Docs/game-direction.md` §12; report `Saved/.Aura/plans/cat-holding-integrated-2026-12-21.html`.
- **Trap found during the study:** never duplicate the map that is open (it crashed the editor) — `Docs/tooling.md`. **Parked:** non-blocking physics polish (grab refinement included), co-operative pulling, the stutter and the join pop-in. Sean's other priorities of 12-17 still stand, none started: facility-wide puzzle and progression design, adventure persistence design, dedicated audio, preparation for the second external playtest. **Production targets, "subject to review":** 29 January 2027 Playtest 2 · 19 March 2027 a fully playable demo · 30 April 2027 release candidate · 14 June 2027 Steam Next Fest begins. **Performance targets (established 2026-12-17):** 60 fps on PC, base PS5 and Xbox Series X, 30 fps on Xbox Series S, with high visual quality on every platform; future rendering work may consider alternatives to Lumen; the only rendering change approved is Step 1, Nanite on the kit (2026-12-20, accepted); everything else in rendering is parked. Both sets of targets: `Docs/game-direction.md` §11. **The creative direction of 2026-12-16 is the creative bible, `Docs/creative-bible/creative-bible.md`** (written by Codex for Sean): only its *Direction* passages are established — ordinary cats that meow, a lockdown that opens some kennels, escape first, something supernatural waking underground, warmth upstairs and something eerie below; its pitches, tests and paintings are proposals, and it grants no build approval. Summary and status: `Docs/game-direction.md` §10; the three inspirations of 12-15 (§9) still hold. What Sean has not yet ruled on (the sun's angle, the house lamps' shadows and the frame rate they cost, a few build-time choices) and the known issues are in `Docs/pound-environment.md` §12. Shelter-staff AI is an exploratory idea: allowed for in the architecture, not implemented. Movement work is CLOSED: two traversal corrections were made (the mantle path, the wall-cling reach) and everything else — including the ledge-grab problems Sean found around the sink and other furniture — is known and deliberately deferred; do not reopen it unprompted. **Start with `Docs/pound-environment.md` (§1, then §13 for the Lockdown) and `Docs/game-direction.md` §10–§11**, then the creative bible, the master plan (`Docs/plans/pound-masterplan.html`), `Docs/environment-pipeline.md` and `Docs/scripted-testing.md`. The approved visual benchmark is `Docs/reference/pound/reference.png`. The two "Repo state" paragraphs below are history.

**Direction, 2026-11-28 (Sean's, from a talk-only session — nothing built, no code touched). The pitch, in his wording — quote it, don't reword it:** *"Cats break out of the pound they've been locked up in and cross a Japanese town to reach Cat Island. There's no timer and no score. Every space is a physical problem that one cat can solve and more cats solve faster. Breaking things is part of the experience but is not always required to make forward progress."* He said of the loop that is built: "i dont think the loop is compelling right now and i even think its a bit overally complicated". So the match layer described below (the Chaos Meter, the Shrine as a finale, the scoreboard, the rematch gate) is **no longer the intended spine of the game — but its code is untouched and is still what runs**, and what happens to it is undecided. The feel-first ruling of the same day still stands: no real levels until the cat feels good. Owner doc: `Docs/game-direction.md` (the pitch, the route, what it does to what is built, the open questions).

**Repo state, 2026-11-28/29.** `main` was fast-forwarded to `feat/convergence-loop` on 2026-11-28 — every "branch, not merged" note in the paragraph below is history: the Shrine, prop sync and the carry are on `main`. Tag `playtest-1` = `8dc6a0a`, the build live on Steam. The pounce prototype lives on its own branch `feat/pounce-jump`, not on `main`. **Current work is the feel audit on branch `feat/cat-feel`** (Sean's 2026-11-28 ruling: the pack cat's feel in our game before any real level) — a scored back-to-back with the AnimX pack's cat, then free orbit + turn-then-go, the hard-180 rework, wheel zoom, head-look modes and the turn-footwork play rate; speed + jump timing and idle life are still to do. Owner: `Docs/movement-feel.md` → *Feel audit — 2026-11-28/29*.

**Repo state, 2026-12-12.** The feel audit is PARKED at Sean's word ("i want to stop working on this part for a bit"). Its throwaway speed + jump test is committed on `feat/cat-feel` as `529ef2a` — 240 / 390 gaits and a retimed jump as `PrimeCatBase` overrides; a test, not the retune (`Docs/movement-feel.md` → *Speed + jump THROWAWAY TEST*). **Current work is the power-cord prototype on branch `proto/power-cord`** (branched from `feat/cat-feel` at `529ef2a`; UNCOMMITTED; played by Sean in 2-player PIE the day it was built): two plugs carried to two sockets open a gate — the first build of the worked example in `Docs/game-direction.md` §4. Owner: `Docs/match-destruction.md` → *Power-cord prototype*. **Next, in Sean's words ("just write it down and that can be the next thing we do"): a more complex blockout, the pound cell block, built from his concept image `Docs/Gemini_Generated_Image_mm2k41mm2k41mm2k.jpeg` — planned in that section, NOT built.** *(Update 2026-12-15: it was built on 2026-12-13 as `Proto_PoundBlock`, and the pound environment phase has since superseded it — see the paragraph at the top.)*

CatVentures is an Unreal Engine 5.8 multiplayer third-person cat game (upgraded from 5.7 on 2026-08-14 — see *Build & Development*). There is a single C++ module (`CatVentures`) with a Blueprint layer on top. The primary C++ class is `ACatBase`, a multiplayer-ready character, with two owned components (`UCatTraversalComponent`, `UCatImpactResponseComponent`); alongside it the C++ layer provides the multiplayer framework (`ACatGameMode`/`ACatGameState`/`ACatPlayerState`/`ACatPlayerController`) and a Steam session backend (`UCatGameInstance`). The core gameplay loop **as built** is **"chaos"**: players smash Geometry-Collection props to fill a Chaos Meter, which triggers a cinematic match-end sequence and scoreboard. **On branch `feat/convergence-loop` (2026-09-20/21, not merged) the meter instead unlocks THE SHRINE (`ACatCenterpiece`) — a tiered kinematic centerpiece the cats climb and smash top-down, with co-op damage multipliers, per-cat attribution and ambient (non-meter) props; owner doc `Docs/match-destruction.md` → *The convergence loop*. Same branch, 2026-09-24: intact props became server-authoritative (clients follow the server's copy — `UCatPropSyncComponent`) and the carry became a spring; 2026-09-27 the client carry was made smooth (local carry, `GrabAnchor`, predicted release); owner section *Intact props are server-authoritative*. The branch is pushed to `origin` since 2026-09-27 (not merged); its build `8dc6a0a` went live on Steam for Playtest 1 on 2026-10-03.** **Playtest 1 ran 2026-10-10 (one friend, one match): tech clean, experience "meh" — a pacing problem, read in `Docs/match-destruction.md` → *Playtest 1 read*; the friend gravitated to exploring the cat's verbs, so the first response is the pounce prototype (2026-11-10; its code lives on its own branch `feat/pounce-jump` since 2026-11-28, not on `main`; `Docs/traversal.md` → *Pounce*).** **Direction, 2026-11-25 (a talk-only session, no code touched): Sean ruled that the game STAYS MULTIPLAYER (Claude had advised single-player and was overruled — do not re-argue it); he named the jump as the one place the port falls short of the AnimX pack's cat, and the pounce is his answer to it; and he is aiming a demo at Steam Next Fest June 2027 — a target with a go/no-go on 2027-04-25, not a commitment (`Docs/multiplayer-steam.md` → *Steam Next Fest — June 2027 target*). He also wants guiding documentation ("no guiding documenation just vibes"): design pillars that every decision serves, plus top-down level designs. Four DRAFT pillars exist — *The cat is the toy* / *Only cat things* / *The world answers back* / *Funnier with another cat, fine alone* — drafted by Claude, NOT adopted and binding nothing until Sean rules on them. They live outside the repo: the Google Doc "CatVentures Pillars" in Sean's Drive (the working copy he edits) and the claude.ai page "CatVentures Tackle List" (pillars, a proposed order of work, two top-down plans of `JPN_UrbanCity`, the Next Fest gates, seven open questions for Sean). No pillars doc exists in `Docs/` yet; the direction page, added 2026-11-28, is `Docs/game-direction.md`.** Most gameplay actors, the AnimBP, and all UI are Blueprints under `Content/`, edited live through the **VibeUE** MCP editor-control layer (see `Docs/tooling.md`).

## Documentation Map — read the owning doc BEFORE you edit

The deep knowledge for each system lives in `Docs/`, split out of this file on 2026-08-16 (it had grown past the 155k limit). **These are not optional background.** Each doc is the accumulated record of what was tried, what shipped, what was reverted and why — this is a feel-driven project where the same fix has been re-derived, re-broken and re-reverted more than once. Read the doc that owns a system *before* touching it, not after something reads wrong.

| Doc | Owns | Read it before |
|---|---|---|
| `Docs/game-direction.md` | **What the game is** — Sean's pitch (2026-11-28: pound → Japanese town → Cat Island, no timer, no score), the route, what the pitch does to the built match layer, the open questions, the two updates of 2026-12-15 (the pound first; then the pound as a whole place, the three inspirations, the multiplayer and puzzle rules) the update of 2026-12-16 (what the creative bible settles, what it only proposes, gameplay development as the next phase) and the update of 2026-12-17 (the Lockdown played, the puzzle design principle, the next priorities, the production targets and the performance targets). Direction only | proposing a feature, a level, a loop change, or any work on the match layer |
| `Docs/movement-feel.md` | Character Controller — gaits/sprint, turn feel, turn-in-place, moving pivot, weighty starts/stops, skid, camera weight, jump tuning values, the M5 clip batch, **the feel audit against the pack cat (2026-11-28/29: scores, free orbit + turn-then-go, hard-180 rework, wheel zoom, head-look modes, turn-footwork play rate)** | any change to movement or camera feel, a tuning knob, a locomotion blendspace, or an authored locomotion clip |
| `Docs/catbase.md` | `ACatBase` — networking model + the exact ABP consumption surface, input, jump state machine, predictive landing, landing cushion, foot IK + the slope/spine system, swat, interaction, mouth grab (**grab from the body + mouth contact, Fix 2/2B, 2026-12-19**), physics bumper, tick subsystems | editing `CatBase.h`/`.cpp`, renaming anything the AnimBP reads, or adding replicated state |
| `Docs/traversal.md` | `UCatTraversalComponent` — mantle/clamber, wall bounce, wall attach (cling + vertical scramble), wall transfer, balance assist, **the pounce (charged standstill jump, PROTOTYPE 2026-11-10)**, the traversal anim batch, detection logging | any traversal verb, any `ProbeWalls` caller, a new movement-mode takeover, or the jump input / coil path (the pounce hangs off it) |
| `Docs/match-destruction.md` | Match phase machine, data-driven Chaos scoring, match-end cinematics, rematch gate, Geometry Collection break paths, **the convergence loop / the Shrine, attribution, ambient props (branch)**, **the power-cord prototype — cable / socket / gate (branch `proto/power-cord`, 2026-12-12)**, **intact-prop sync incl. Fixes 1/1A/1B and lost-prop recovery 1C (2026-12-18/19)** | GameMode / GameState / PlayerController match code, breakable props, `CatCenterpiece`, `CatPowerCord`, or `CatPropSyncComponent` |
| `Docs/objectives.md` | Objective System — condition/objective schema, target registry + validation, the evaluator, checklist HUD, Heavy tier | any objective condition type, `UCatObjectiveTargetComponent`, `EvaluateObjective`, the checklist HUD, or Heavy-tier impact config |
| `Docs/impact-response.md` | `UCatImpactResponseComponent` — the impact classifier (mass×speed thresholds), Flinch + Stagger tiers, the reaction multicast, precedence in `Move()`/`RestoreAllCMCOverrides`, PIE evidence; FROZEN at step 2 for Playtest 1 | `CatImpactResponseComponent.h/.cpp`, `CatImpactTypes.h`, `Multicast_ImpactReaction`, the swat's cat-vs-cat branch, or any new CMC takeover that must order against a stagger |
| `Docs/multiplayer-steam.md` | `UCatGameInstance`, SteamSockets transport config, session UI, packaging + the 2-PC test protocol, **the Pound over Steam (2026-12-19; the two-PC Steam test, 2026-12-20): the adventure mode, friends-only sessions, the temporary menus, arrival and fall recovery, the Steam distribution procedure and the two-PC checklist**, **the Steam Next Fest June 2027 target (Valve's dates, re-read 2026-12-17; the gates of 2026-11-25; Sean's production targets of 2026-12-17)** | session code, net-driver config, packaging a build for a multiplayer test, or planning anything against the Next Fest dates |
| `Docs/tooling.md` | VibeUE MCP workflow and its serialization traps; PawPrint runtime telemetry | any Blueprint / AnimBP / widget / asset edit driven through the editor, or adding telemetry |
| `Docs/world-metrics.md` | World Metrics — the three scale multipliers (assets 2× / plan 3× / ceiling 2.5×), grid, openings, standard heights, the cat's interaction bands, the S/M/L prop bands (C-0 rulings, 2026-09-18) | placing or sizing any level geometry, prop, opening or gap in a production map, or proposing a new height/tier |
| `Docs/pound-environment.md` | **The pound (current work)** — direction and art standard, the approved reference, the 1.5× scale and the pound's own metrics (approved vs provisional), the kit inventory (batches 1–8) and the loose props, the maps, the facility master plan in summary and the shell as built, the phase plan, the rules learned, the parked issues, the open decisions and known issues, and **the Lockdown (§13, 2026-12-17): the scale, the gate, the indicators, `CatScaleGate`, the design principle, Sean's rulings, the checks, the known issues, the sound hooks and the list of audio files wanted**; **the `Pound_Facility` performance investigation and Step 1, Nanite on the kit (§12, 2026-12-20)**; **the lockdown states — the investigation (2026-12-20) and States M1 as built (2026-12-21), §13**; **the first integrated gameplay pass — the opening, the kennel release, the beacons, the sound hooks, the exposure fix (2026-12-21), §13** | building, sizing or placing anything for the pound; touching `Tools/Pound/`, `/Game/Pound/` or a `Pound_*` map; touching `CatScaleGate.h/.cpp`, the Lockdown or its sound |
| `Docs/creative-bible/creative-bible.md` | **The creative bible** (working draft 01, 2026-12-16, written by Codex for Sean; artwork in `art/` beside it) — what players should feel, the opening, the mystery, a role for each wing, a vocabulary of co-operative encounters, the pressure-plate room, art and sound, a proposed playtest, open story questions. Passages are labelled Direction / Observed / Pitch / Test: **only Direction is established**, and a pitch moves there only with Sean's approval. It is the living Markdown master — date new decisions and say who made them | designing an encounter, a puzzle, story, sound or presentation; proposing what a space is *for* |
| `Docs/plans/pound-masterplan.html` | **The facility master plan** (approved 2026-12-15 as the working architectural direction) — four floor plans, the links between floors, human and cat-only routes, the seven construction sections; made by the `.py` beside it. `pound-holding-block-plan.html` is section 1 as first proposed | designing or building any section of the pound |
| `Docs/environment-pipeline.md` | Blender script → FBX → Interchange import → generated maps: modelling rules, units, naming, collision, checks, capture recipes, traps | adding or changing a kit asset, a kit material, the importer or a generated map |
| `Docs/scripted-testing.md` | Driving and filming the cat by script (`pound_scripted.py`), the trial sets, the traps, the measured results of 2026-12-15 and 2026-12-16, the Lockdown check (`pound_lockdown_check.py`, 2026-12-17) and the lockdown states check (`pound_lockstates_check.py`), the integrated pass (`pound_opening_check.py`) and the exposure check (`pound_exposure_check.py`), all 2026-12-21 | running or changing the scripted tests or their analysis scripts |

**Cross-references.** Italic `see *Section Name*` pointers in this file and inside the docs refer to section titles that may now live in a sibling doc — use the table above to find the owner. `## Common Gotchas` stays in this file because it cuts across every system.

**Where new knowledge goes.** A lesson about one system belongs in that system's doc, not here. This file keeps only what is true regardless of which system you are in.

## Build & Development

**Generate project files** (required after adding/removing .h/.cpp files):
- Right-click `CatVentures.uproject` → *Generate Visual Studio project files*
- Or: `"C:\Program Files (x86)\Epic Games\Launcher\Engine\Binaries\Win64\UnrealVersionSelector.exe" -projectfiles "C:\Projects\CatVentures\CatVentures.uproject"`
- Note: UE 5.7 removed `GenerateProjectFiles.bat` from `Engine\Build\BatchFiles\`. Use `UnrealVersionSelector.exe` instead. It runs silently — no output on success.

**Engine version: UE 5.8** (upgraded 2026-08-14 on branch `chore/ue58-upgrade`; UE_5.7 kept installed until the upgrade is committed). The bump needed exactly **one** code-side change: `BuildSettingsVersion.V6` → **`V7`** in both `Source/CatVentures.Target.cs` and `CatVenturesEditor.Target.cs`. That is not optional — on an installed engine the Editor target shares build products with `UnrealEditor`, which 5.8 builds with `ReturnType`/`Dangling`/`UnreachableCode` promoted to **Error**, and UBT hard-refuses a target that differs. After that: 76 TUs, zero warnings, **zero C++ changes**. `IncludeOrderVersion` is deliberately left at `Unreal5_7` (backward-compatible, warns only; include-order changes are their own class of breakage and belong in their own pass).

**Engine roadmap (ruled 2026-11-10):** stay on UE 5.8. The 5.8.2 hotfix (deferred past Playtest 1) is the pending engine action. **UE 5.9 shipped as a Preview on 2026-11-09** (full release "2027"; AI/agent-heavy — Unreal MCP starts with the editor, MCP settings move to Editor Preferences, an in-editor Unreal Assistant; short QA cycle) — not adopted: nothing in it fixes a problem we have, and VibeUE sits on exactly the MCP layer it reworks; scout it on a throwaway copy if curious. **Update 2026-12-12: 5.9 was RELEASED on 2026-12-10** (from a web search; Epic's release notes were not read in full — the "2027" above is out of date). Sean asked whether to upgrade. Claude's advice, NOT a ruling: not yet — wait for 5.9.1 and for VibeUE to state 5.9 support (its `.uplugin` targets 5.8.0 and our clone sits at its 2026-08-13 commit), and decide in early 2027 which engine the Next Fest demo ships on. The 11-10 ruling stands until Sean changes it. **UE6** (Early Access targeted late 2027) is reported from Unreal Fest Tokyo (2026-11-03, secondhand) to REMOVE Blueprints, Actors and the C++ gameplay framework in favour of Verse + Scene Graph — for this project that is a gameplay rewrite, not an upgrade, so **CatVentures lives on UE5**; revisit only when UE6 EA and its conversion tools exist. The free hedge: keep gameplay logic in self-contained C++ components and keep these docs current.

**Build** (Development Editor config):
- Open `CatVentures.sln` in Visual Studio and build `CatVentures` target
- Or: `"C:\Program Files\Epic Games\UE_5.8\Engine\Build\BatchFiles\Build.bat" CatVenturesEditor Win64 Development "C:\Projects\CatVentures\CatVentures.uproject"`
- Live Coding (in-editor): `LiveCoding.Compile` via console, or Ctrl+Alt+F11. Requires the editor to be open. **Verified working on 5.8** (2026-09-13, ~10 patches in one session, ~15 s each) for function-body edits — PIE picks the patch up with no restart. Reflection changes (new `UPROPERTY`/`UFUNCTION`/`UCLASS`) still need the closed-editor `Build.bat` cycle.
- External build requires the editor to be **closed** — UE will refuse to build while Live Coding is active.

**Sandbox note for agent-driven builds:**
- The harness sandbox blocks execution of binaries under `C:\Program Files\...`. Build/regen invocations require `dangerouslyDisableSandbox: true` on the tool call. Reads (`Test-Path`, etc.) work without it.

**Run/Test:** Launch from the UE 5.8 Editor (PIE). For multiplayer tests, use *Play → Number of Players: 2* with *Net Mode: Play As Listen Server*.

**Packaging:** `PackageDevelopmentBuild.bat` (UAT BuildCookRun → `ArchivedBuilds\Windows\`). It hardcodes `UE_ROOT`, which **must** track the engine version — it sat at `UE_5.7` after the 5.8 upgrade, which would have packaged a 5.8 project with the old engine's UAT (fixed 2026-08-15). A full Development package takes ~3 min with a warm DDC and produces ~1.1 GB. It needs the editor CLOSED (UAT builds the editor target first). Uploading to Steam (steamcmd or the web zip fallback): `Docs/multiplayer-steam.md` → *Shipping a build to Steam*.

There are no automated tests in this project. Verification is done via PIE.

**Logging:** project log category is `LogCatVentures` (declared in `Public/CatVenturesLog.h`, defined in `CatVentures.cpp` — include `CatVenturesLog.h` where you log). Verbose = per-tick spam, Log = state transitions, Warning = real problems. Do not add `LogTemp`, on-screen debug messages, or BP Print Strings to shipping paths — that cruft was purged in the 2026-06 cleanup pass.

## C++ Module Structure

```
Source/CatVentures/
  CatVentures.h/.cpp             — Module entry (LogCatVentures defined in the .cpp)
  Public/
    CatVenturesLog.h             — LogCatVentures category declaration (include this to log)
    CatBase.h                    — Core character class (all player systems declared here)
    CatAnimationTypes.h          — Native enums (ECatMoveType, ECatMovementStage, ECatJumpPhase)
    AnimNotifyState_SwatTrace.h  — Stateless CDO-safe AnimNotifyState for swat hit window
    InteractableInterface.h      — BlueprintNativeEvent UInterface for interactive objects
    InteractableLoot.h           — Concrete test interactable actor
    SeesawToy.h                  — Physics seesaw prop
    CatMatchTypes.h              — Match enums/structs (ECatMatchPhase, FChaosRewardData, ...)
    CatGameMode.h                — Server-authoritative match state machine + scoring
    CatGameState.h               — Replicated match state (chaos score, phase, scoreboard)
    CatPlayerState.h             — Per-player replicated state (bWantsRematch)
    CatPlayerController.h        — Pause menu + client-side match-end cinematics
    CatGameInstance.h            — Steam Online Subsystem session backend
    PauseMenuWidget.h            — Pause menu C++ base
    PawPrintSubsystem.h          — PawPrint in-memory runtime telemetry (Docs/tooling.md)
    PawPrintSettings.h           — PawPrint per-user settings (Project Settings → Game → PawPrint)
    CatTraversalComponent.h      — Traversal verbs component (Docs/traversal.md)
    CatImpactTypes.h             — Impact enums/struct (ECatImpactTier/Source/Direction, FCatImpactParams)
    CatImpactResponseComponent.h — Flinch/Stagger/(Ragdoll) impact response component (Docs/impact-response.md)
    CatObjectiveTypes.h          — Objective/condition schema (Docs/objectives.md)
    CatObjectiveTargetComponent.h— Objective target registry component (Docs/objectives.md)
    CatCenterpiece.h             — THE SHRINE: the finale centerpiece of the convergence loop (branch; Docs/match-destruction.md)
    CatCameraShakes.h            — C++ Perlin camera shakes for the shrine (EngineCameras module dependency)
    CatPropSyncComponent.h       — server-authoritative intact-prop motion; clients' props are kinematic followers (branch, 2026-09-24; Docs/match-destruction.md)
    CatPowerCord.h               — power-cord PROTOTYPE: ACatPowerCable / ACatPowerSocket / ACatPowerGate (branch proto/power-cord, 2026-12-12; Docs/match-destruction.md)
    CatScaleGate.h               — THE LOCKDOWN: ACatLooseProp / ACatScalePlate / ACatSashGate / ACatGateIndicator / ACatGateCounterweight, and UCatPoundEditorLibrary (editor helper) (2026-12-17; Docs/pound-environment.md §13)
    CatLockdownArea.h            — the lockdown states: ACatLockdownArea (an area's state, its lights, how it clears) / ACatAreaLight, and the cat.Lockdown.* debug commands (2026-12-21; Docs/pound-environment.md §13)
    CatOpeningDirector.h         — the opening's stages: ordinary day, power cut, emergency, release (server only) (2026-12-21; Docs/pound-environment.md §13)
    CatKennelRelease.h           — the evacuation circuit and ACatKennelDoor: every connected kennel opens from one replicated time (2026-12-21)
    CatGrabHighlightComponent.h  — the line on the one object the grab would take (2026-12-21; Docs/catbase.md)
    CatSoundHook.h               — CatSound: empty sound slots that report themselves, cat.Sound.ShowHooks (2026-12-21)
    CatAdventureGameMode.h       — the adventure game mode: no match; arrival beside a friend; fall recovery (2026-12-19; Docs/multiplayer-steam.md)
    CatAdventureMenus.h          — the temporary adventure menus (built in code) + ACatMenuGameMode / ACatMenuPlayerController for Map_PoundMenu (2026-12-19)
  Private/
    (matching .cpp for each of the above)
```

Dependencies (Build.cs):
- **Public**: `Core, CoreUObject, Engine, InputCore, EnhancedInput, OnlineSubsystem, OnlineSubsystemUtils, UMG, Slate, SlateCore, GeometryCollectionEngine`
- **Private**: `Chaos, DeveloperSettings, EngineCameras, FieldSystemEngine` (the last two on the convergence-loop branch — `UPerlinNoiseCameraShakePattern`, and `UUniformInteger` dynamic-state fields for the prop sync); on branch `proto/power-cord` also `CableComponent` (the cord's `UCableComponent` — the engine's CableComponent plugin is enabled in the `.uproject` there)
- **DynamicallyLoaded**: `OnlineSubsystemSteam`

## Common Gotchas

- **CDO trap**: `UAnimNotifyState` subclasses are CDOs shared across all skeleton instances. Never put mutable per-instance state in a `UAnimNotifyState`. Put it on the owning character.
- **CMC tuning trap**: actor-level tuning UPROPERTYs must be re-applied to the CMC in `BeginPlay` — constructor-only application silently ignores Blueprint overrides (this caused a 600→400 walk-speed bug). If you add a tuning knob, add it to the BeginPlay block.
- **`FOnMontageEnded` is non-dynamic**: Bind with `BindUObject`, not `AddDynamic`. Call `AnimInstance->Montage_SetEndDelegate(Delegate, Montage)`.
- **Listen server host — Server RPCs are NOT a no-op on the host** (corrected 2026-08-11, BB-13/BB-22; the old rule here claimed the opposite and was wrong). On authority UE resolves a `FUNC_NetServer` call to `FunctionCallspace::Local` and runs it in place. Which of the two shapes to use is decided by **what the server function does**: an **action RPC** (the server function *is* the work — traces, spawns, multicasts: `Server_Swat`, `Server_Interact`, `Server_Grab`/`Server_ReleaseGrab`) is called **unconditionally**; a **mirror RPC** (the owner already applied the change locally and the RPC only tells the server to match — every M1/M2/traversal knob) is guarded with **`if (!HasAuthority())`** so the host doesn't apply it twice. Gating an action RPC behind `!HasAuthority()` would silently break it on the host. The doctrine block lives above `TriggerGrab` in `CatBase.cpp`.
- **CMC overrides must be restorable from outside their own tick path** (2026-08-11, BB-16): stop braking, pivot braking, start-burst acceleration, grab drag and every traversal takeover each restore only from the path that set them, so a pawn that is unpossessed or destroyed mid-state strands the override (an unpossessed cat mid-mantle keeps `MOVE_Flying` and floats). `ACatBase::RestoreAllCMCOverrides()` — called from `EndPlay` and `UnPossessed` — clears the owning flags then restores through each system's own `Apply*(false)`, and delegates traversal to `UCatTraversalComponent::AbortAllTraversal()`, which stays the single restore point for its own takeovers. **Add new CMC-owning systems to both.**
- **Replicated vs cosmetic split**: When adding new animation-driving variables, decide whether they need replication (gameplay-authoritative) or can be derived locally (cosmetic). Prefer local derivation for anything the AnimBP uses for blending. Don't add speculative replicated state — the 2026-06 cleanup deleted eight never-written replicated properties.
- **UHT after header changes**: Adding new UCLASS/UPROPERTY/UFUNCTION requires a full rebuild (not just incremental compile) if reflection data changes.
- **Geometry Collections emit NO begin-overlap events** (2026-09-13): any `OnComponentBeginOverlap` path is dead for our props — the PhysicsBumper's GC branch never fired once. Find GCs with an overlap **query** (`OverlapMultiByObjectType` on `ECC_Destructible`, the `UpdateBulldozerPush` precedent) instead. Also: **settled Chaos chunks sleep and drop out of overlap queries** — the project raises `p.Chaos.Solver.Sleep.Defaults.SleepCounterThreshold` to 900 in `DefaultEngine.ini` so debris stays queryable ~15 s; anything that needs to find old debris beyond that must wake it first. And once fractured, a chunk is **Pawn=Overlap / Visibility=Ignore / Camera=Ignore** (Layer 1 in `ForceShatterGC`) — a Visibility trace passes straight through debris by design; query by object type if you need to hit it. And **a GC piece's transform is its PIVOT, not its centre of mass** — `GC_Cylinder`'s pieces all pivot at the component origin, so `GetComponentSpaceTransforms3f()` puts every chunk at one point until it has moved; use the proxy particle's `GetX()` (`CatShatter::PieceWorldCOM`) for anything positional. See `Docs/match-destruction.md`.
- **A prop's actor/GC-component location is where it was PLACED, not where it is** (2026-09-24): the GC is a child of a scene root with `bUpdateComponentTransformToRootBone` off, so only the physics moves (measured 1566 cm apart after a carry). Every distance check against a prop must use `ACatBase::GetPropWorldLocation` (root transform / bounds). And on a client, intact props are kinematic followers of the server's copy (`UCatPropSyncComponent`, branch) — they report `IsSimulatingPhysics() == false`, so don't filter props on it; and `SetWorldTransform` on a *dynamic* GC moves only the render (use the dynamic-state field). See `Docs/match-destruction.md` → *Intact props are server-authoritative*.
- **Unreliable multicasts are capped by the engine** (2026-09-27): `net.MaxRPCPerNetUpdate` (default **2**) drops any unreliable multicast past two per net update of the *sending actor*, and the rest wait for that update. On a 10 Hz actor (the GameState's stock rate) a 30 Hz stream lost ~45% and arrived in bursts — `ACatGameState` now runs at 60 Hz for `UCatPropSyncComponent`. Check the actor's net update frequency before streaming anything from it. Related: **on a listen server, the server's copy of a CLIENT's pawn moves in steps** (only when a move packet lands — measured 0/300/0/300 cm/s at 120 fps), so anything the server derives from it per frame (a physics tow, a velocity estimate) must be smoothed. See `Docs/match-destruction.md` → *Intact props are server-authoritative*.
- **Two "Chaos"**: the physics solver (Geometry Collection fracture) and the gameplay "Chaos score" share the name but are unrelated. Don't conflate them.
- **`GetMass()` on a Geometry Collection returns the ASSET's unscaled mass at every component scale** (2026-09-20: 1950 kg for `GC_Cylinder` at 1.0, 1.6 and 2.6 alike). Estimate real mass as asset mass × scale³; per-chunk as that / leaf count. **A kinematic GC's released children stay KINEMATIC** — `ObjectType` is every particle's state, and a "Set Dynamic State" field (`ApplyKinematicField`) applied to the root before the break does not reach the pieces it releases; run it again after the break. See `Docs/match-destruction.md` → *The convergence loop*.
- **`GetComponentVelocity()` on a Geometry Collection is always 0** (2026-11-16 review, RV-16 — read from engine source, not yet seen in a log): `UGeometryCollectionComponent::GetBodyInstance()` returns nullptr, so the call falls back to the scene component's velocity, and a GC's component never moves (the same fact as the spawn-point gotcha above). Anything that needs a prop's speed must read the proxy's root particle. This is why a hurled intact prop can never flinch or stagger a cat today (`Docs/impact-response.md`), and `HandleSwatHit` still aims its knock-back at the prop's spawn point (RV-14).
- **Never hardcode prop scores**: chaos values are authored in `DT_ChaosRewards` rows, keyed by each prop's `ChaosRewardKey`. An unknown/`None` key silently scores `DefaultChaosValue`.
- **Engine OSS keys drift between versions**: `SEARCH_PRESENCE` existed in older engines and is gone in 5.7 (`SEARCH_LOBBIES` replaced it for the Steam lobby path). Always use the engine macros from `Online/OnlineSessionNames.h`, never hand-rolled FName strings — a wrong key fails silently.
- **BP/asset edits need the Editor open**: the MCP endpoint lives in the editor process and dies with it. "Tools unreachable" almost always means "open the Editor," not a code change — but on 5.8 also check that something is actually **listening on :8000** before suspecting the plugin, since `bAutoStartServer` defaults to false (see `Docs/tooling.md`).

## Key Blueprint Assets (Content/)

- **`PrimeCatBase`** (`/Game/PrimeCatBase`) — Blueprint child of `ACatBase`. Assigns all input assets (IMC_Cat, IA_*), SwatMontage (AM_Cat_Swat), and tuning defaults. `MovementMaxWalkSpeed = 400` here is the intended feel (overrides the 600 C++ default). **On `feat/cat-feel` and `proto/power-cord` it reads 240 since `529ef2a` (2026-12-12) — the throwaway speed + jump test's 20 overrides, not a ruling; `Docs/movement-feel.md` → *Speed + jump THROWAWAY TEST*.**
- **`GM_CatVentures`** (`/Game/Core`) — the single *match* GameMode BP (see `Docs/match-destruction.md`). **`GM_TitleScreen`** (`Map_Title`) is its **child**, so the title map inherits the whole match stack (`BP_CatGameState`, `BP_CatPlayerController` → Chaos HUD behind the menu, the phase machine) — review finding PR-20, not yet fixed. `BP_CatGameState`'s own `TotalChaosScore`/`AddChaosScore` path is **dead** (PR-21) — the live meter is the C++ `ACatGameState::ChaosScore`.
- **`ABP_Cat_V2`** — Animation Blueprint. Polls the ABP consumption surface from the owning `ACatBase` (the exact variable list is in `Docs/catbase.md` — do not rename any of them without updating the ABP) and binds `OnMeow`.
- **`BPC_ChaosItem`** — ActorComponent on breakable props (`BP_Destructible_Base`). Carries `ChaosRewardKey`, owns the swat-count/impact shatter logic, reports destruction (see `Docs/match-destruction.md`).
- **`DT_ChaosRewards`** (`/Game/Data`) — DataTable of `FChaosRewardData` rows (`Vase`, `TV`, and the placeholder classes `Small`/`Medium`/`Large` — value, impact threshold, `SwatsToBreak`). Assigned on `GM_CatVentures`.
- **`BP_Destructible_S` / `_M` / `_L`** (`/Game/Blueprints`) — children of `BP_Destructible_Base` at GC scale 0.5/1.0/1.6 with their row key baked in as inherited-component overrides; the pipeline template real props follow (`Docs/match-destruction.md`). `M_Destructible` (`/Game/Materials`) is the orange placeholder material. **Branch `feat/convergence-loop` adds `BP_Ambient_S/M/L`** (same, blue `M_Ambient`, rows `AmbientSmall/Medium/Large` with `bFeedsMeter` off — they score but never move the meter), **`M_Beacon`** (the shrine's additive light column) and the `AmbientX` rows in `DT_ChaosRewards`; `GM_CatVentures` there has `ChaosThreshold` 175 and no `MapObjectiveTable`.
- **`ScaleCalibration`** (`/Game/Maps`) — the C-0 scale graybox (uniform 1/1.5/2/2.5× house cells + plan-scaled 3/3.5/4× cells) and the prop test arena (the furnished 3.0×/2.0× cell). Non-OFPA; everything lives in the `.umap`.
- **`JPN_UrbanCity`** (`/Game/Maps`) — **the production map** (Playtest 1): the C-1 block graybox, generated end to end by `Tools/Blockout/jpn_c1_blockout.py` (idempotent — every generated actor carries the `C1Gen` tag; change a number in the script and re-run, don't hand-move generated actors). One suburban block at the `Docs/world-metrics.md` numbers: hero lot S2 (enterable furnished house, 19 S/M/L props), S1 roof route, N2 kick chimney; every 360 block wall + vending machine is sprint-scrambleable (2026-10-03; backdrop ring excluded). `WBP_MainMenu`'s Host button opens it (`JPN_UrbanCity?listen`, 2026-09-18) and it is on `DefaultGame.ini`'s `MapsToCook`. Non-OFPA. `EditorStartupMap` is still `TestMap_02`.
- **`Proto_PowerCord`** (`/Game/Maps`, branch `proto/power-cord`, 2026-12-12) — the power-cord prototype's graybox room (1080 × 810, gate in a 180 × 360 opening, walled yard beyond), generated by `Tools/Blockout/proto_powercord.py` (tag `PCGen`, idempotent — edit the script and re-run). Non-OFPA, not on `MapsToCook`. Its cables, sockets and gate are C++ classes placed directly (no Blueprint children); **`M_PowerPlug`** (`/Game/Materials`) is the plug's yellow material.
- **`Proto_PoundBlock`** / **`Proto_TopShelf`** (`/Game/Maps`, 2026-12-13 / 12-15) — the cell-block version of the power-cord prototype and the "get up, knock it down, go through" experiment; generators in `Tools/Blockout/`. Kept, not developed: they led to the pound environment phase.
- **`Pound_RoomKit`** / **`Pound_KitReview`** (`/Game/Maps`, 2026-12-15) — the pound's review maps, generated by `Tools/Pound/unreal/pound_roomkit.py` and `pound_kitreview.py` (tags `PoundGen` / `PoundRig`, idempotent). `Pound_RoomKit` = **the development and test bay**: a hall corner built only from kit pieces, furnished with all three batches (the laundry behind its door, the plant room behind the yellow hatch, the duct route) from the shared list `Tools/Pound/roomkit_furnish.py`; `Pound_KitReview` = the kennel kit plus the metrics rig the original scripted trial sets run in. Kit assets: `/Game/Pound/Meshes/SM_Pound_*`, `/Game/Pound/Materials/MI_Pound_*`, all built by scripts in `Tools/Pound/` (`Docs/environment-pipeline.md`).
- **`Pound_Facility`** / **`Pound_CatHolding`** (`/Game/Maps`, 2026-12-16) — **`Pound_Facility` is the pound itself: the map to open and play.** The whole building as a shell on four levels with section 1 furnished inside it, generated by `Tools/Pound/unreal/pound_facility.py` from the one plan file `Tools/Pound/facility_plan.py` (tags `PoundGen` / `PoundRig` / `Zone_<name>`; one zone can be rebuilt alone; a conventional level, no World Partition). `Pound_CatHolding` is section 1 on its own, generated by `pound_catholding.py`, which also builds it inside the facility. **Since 2026-12-17 `Pound_Facility` also holds the Lockdown** — zone `Lockdown` (`pound_lockdown.py`, tag `Zone_Lockdown`): the scale, two sash gates, three indicators, the ram, the conduit, the sign and the floor paint, all C++ classes placed directly — and section 1's small furnishings are loose props there (212 `ACatLooseProp`, from `/Game/Pound/Loose/GC_Pound_*`); `Pound_CatHolding` has not been regenerated since and has neither (`Docs/pound-environment.md` §13). Neither is on `MapsToCook`; `EditorStartupMap` is unchanged. **2026-12-21:** zone `LockStates` (`pound_lockstates.py`) adds the lockdown areas, the rotating beacons, the standby fitting and the opening's director; the kennel doors come with `pound_catholding.py`; the exposure volumes with zone `Rig`. **2026-12-19:** `Pound_Facility` runs **`GM_PoundAdventure`** (`/Game/Core`; C++ `ACatAdventureGameMode`, controller `BP_PoundPlayerController`) and is on `MapsToCook` with **`Map_PoundMenu`** — the adventure's menu map (native `ACatMenuGameMode`), now `GameDefaultMap`; `Map_Title` stays the Chaos front end (`Docs/multiplayer-steam.md` → *The Pound over Steam*). Details: `Docs/pound-environment.md` §7–§8.
- **`WBP_*`** (`/Game/Blueprints/WBP` + `WBP_ChaosHUD` in `/Game/Blueprints`) — UI widgets: MainMenu (sessions), ServerRow, PauseMenu, MeowTime, RaidScoreboard (rematch gate), ScoreRow, ChaosHUD.
- **`AnimX`** asset pack — source animations under `Content/AnimX/`. (Its `CharBP_Base`/`AnimBP_Cat` are the original pack assets, not part of the game.)
- **`Content/Input/`** — `IMC_Cat` (+ `IMC_LookOnly`), `IA_Move`, `IA_Look`, `IA_Jump`, `IA_Meow`, `IA_Swat`, `IA_Interact`, `IA_Grab`, `IA_Sprint`, `IA_ToggleMenu`, and `IA_Zoom` (mouse wheel, added 2026-11-28). (`IA_FreeLook` is an unused leftover.)

## Aura Plans

Design plans are stored in `Saved/.Aura/plans/` as Markdown files. (`Saved/` is git-ignored, so since 2026-11-28 tracked copies of the three review files named below — the bug-bash backlog and the 09-22 and 11-16 reviews — also live in `Docs/reviews/`; they are copies, so edit both or say which one is current.) These document the architecture, quirks, and step-by-step implementation decisions for each feature. Consult them when modifying existing systems. (Plans predating the 2026-06 cleanup may reference deleted scaffolding — trust this file and the code over old plans.)

**`bug-bash-backlog.md` (PARKED 2026-07-24)** is the deferred cleanup list from a full code+editor review pass — 21 findings (BB-01…BB-25) across assets, the anim SM, networking, CMC lifecycle, proxy parity and perf, each with evidence and a fix sketch, plus a suggested order. **Deliberately not being worked**: it runs AFTER the traversal verbs are complete and the M5 stubs have had their polish round. Two things to know before then: (a) **BB-14** — the mantle drives the capsule via `SetActorLocation` outside the CMC on *both* owner and server while in `MOVE_Flying`, and every remaining verb is planned on that same takeover pattern, so a 2-player PIE check is worth doing before the shape is copied four more times; (b) §9 of that doc records what was **verified clean** (M5 root tracks flat, all four jump Blend-by-bool nodes still un-inverted, pivot blend tree correct, sprint bindings intact, all 99 tuning mirrors in sync, every blendspace grid live) — don't re-audit those. Several CLAUDE.md claims are themselves on the list as wrong (BB-22…BB-25): the listen-server RPC "no-op on the host" rule, the `PivotFootworkCap` fallback claim, `MaxGrabDistance`'s shipped value, and `A_Cat_Start_Step`'s length.

**`project-review-2026-09-22.md` (OPEN, not yet worked)** is the second full review — code + Unreal project + every Blueprint graph read live via VibeUE, on `feat/convergence-loop` at `1bceac2`. 28 findings (**PR-01…PR-28**) with evidence tags (VERIFIED / CODE / PLAUSIBLE), plus doc drift, structure notes and a design read (§6). It did not re-report BB items. Verdict: healthy foundation; risks are multiplayer edge cases, BP leftovers and doc drift. **Pre-playtest short list — BUILT 2026-09-24** (status table = §0 of the review file): PR-01 jump tap, PR-02 stagger gates traversal, PR-05 client shrine charges, PR-06 rubble hits — **fixed + PIE-verified**; PR-03 late-join refusal (`PreLogin` gate — `bAllowJoinInProgress` is inert without `StartSession`), PR-04 PawPrint off in packaged builds, PR-07 `M_Beacon` cook — **fixed, awaiting the packaged 2-PC check**. Each owning doc in `Docs/` has an *Open findings — 2026-09-22* section listing its PR items — when you fix one, mark it in the review file and remove it from that section.

**`project-review-2026-11-16.md` (OPEN, nothing fixed, no fix batch picked — Sean came back with a direction on 2026-11-25, see *Project Overview*)** is the third full review, on `8dc6a0a` + the uncommitted pounce, done after Playtest 1 at Sean's request together with an honest take on the game (§7 of the file — Claude's opinion, **nothing agreed**). Findings are **RV-01…RV-33**; every still-open PR item was re-checked and is still present (no Blueprint has changed since 09-22). Verdict: the code is healthy; the holes are at the edges of a session, the map boundary, the pounce's interactions, and content. **The ones to know before touching anything:** RV-01 the host's Play Again can never fire (the rematch gate needs the host's own ready flag and nothing sets it) and RV-02 the `?Restart` travel is predicted to fail on Steam even once it can; RV-03 `JPN_UrbanCity` is open at all four corners with no fall-out-of-world handling; RV-04 the project has one sound, no particles, one breakable and no static meshes — breaking a prop gives no feedback; RV-05 the shrine readout hides "GET EVERYONE HERE" behind the low-hit message; RV-18 / RV-19 / RV-22 the pounce smashes props in flight, scrambles tagged walls from a standstill, and replaced the standing held jump (design calls, not just bugs). Each owning doc has an *Open findings — 2026-11-16* section; same rule as above when one is fixed.

<!-- BEGIN VibeUE (v5.0) — generated by VibeUE.GenerateAgentConfig; re-run to refresh -->
# VibeUE — AI agent guide (Unreal Engine 5.8)

VibeUE **extends Unreal 5.8's native AI toolset system** — its services, tools, and skills register
into the engine's `ToolsetRegistry` and are reachable through the MCP tools you already have.

**ALWAYS use the MCP tools / Python API for Unreal operations — NEVER read `.uasset` files from disk.**

---

## 1. The efficient interaction model (read this first)

There are two ways to act on the editor. Pick the cheap one:

- **`execute_python_code` — your workhorse.** Runs an arbitrary Python script in the editor in **one
  round-trip**. Every VibeUE service is exposed to Python (`unreal.BlueprintService.build_graph(...)`)
  and sits next to the whole native `unreal.*` API in the same script. **Batch aggressively** — do a
  whole multi-step task (create + edit + compile + verify) in a single call, and `print()` only what
  you need back.
- **`call_tool` — one tool per round-trip.** Genuinely needed only for **skills**
  (`AgentSkillToolset`) and for the few Epic tools whose **result the MCP layer must surface for
  you** (image returns like `CaptureViewport`). **Everything else from Epic's engine toolsets is
  also reachable from inside `execute_python_code`** via `unreal.ToolsetRegistry.execute_tool(...)`
  (see §2), so batch engine-toolset calls with your Python instead of spending a round-trip. Don't
  use `call_tool` for work `execute_python_code` can batch.

**Speed + tokens:** **avoid `describe_toolset` as a habit** — it dumps the full JSON schema of every
tool in a toolset (the most token-heavy thing here); reach for a **skill** plus a narrow
`discover_python_class('unreal.BlueprintService', method_filter='variable')` instead.

---

## 2. Tool roster — what's where

**VibeUE MCP tools (call directly):**
- `execute_python_code` — run Python (must start with `import unreal`). The workhorse.
- `discover_python_module` / `discover_python_class` / `discover_python_function` — inspect the API
  (use `unreal` lowercase; narrow with `name_filter` / `method_filter`).
- `list_python_subsystems` — list editor subsystems.
- `deep_research` — web search / page fetch / geocode (see §5).
- `terrain_data` — real-world heightmaps + water splines (see §5).

**VibeUE services (call from Python inside `execute_python_code`):** `unreal.<Name>Service.<method>()`
— Blueprint, BlueprintGraph (via BlueprintService), Material(+Node), Widget, Skeleton, AnimSequence,
AnimMontage, AnimGraph, Landscape(+Material), Foliage, MetaSound, SoundCue, Niagara(+Emitter,
+ScratchPad), StateTree, BehaviorTree, Blackboard, Input, EnumStruct, UVMapping,
RuntimeVirtualTexture, MapBlockout, GameplayTag, Viewport, Actor, Engine/ProjectSettings,
**Performance** (`unreal.PerformanceService.frame_timing()`).
These overlap-trimmed services keep only what the engine lacks — for plain asset/actor/blueprint
basics the engine's own tools may be simpler (below).

**Calling Epic's engine toolsets from Python (`execute_tool`).** Epic's engine toolset *classes*
exist as `unreal.*` (e.g. `unreal.EditorAppToolset`) but their AICallable functions are **not**
exposed as Python methods — `unreal.EditorAppToolset.get_selected_assets()` fails. Invoke them
through the registry instead (same dispatch `call_tool` uses, but in-process and batchable):
```python
import unreal, json
res = unreal.ToolsetRegistry.execute_tool(
    "EditorToolset.EditorAppToolset",   # registered (namespaced) toolset name
    "GetSelectedAssets",                # tool name
    "{}")                               # args as a JSON string
assert res.is_complete and not res.error, res.error
out = json.loads(res.get_value_as_json_string())     # -> {"returnValue": ...}
```
Discover exact names/schemas from Python: `unreal.ToolsetRegistry.get_all_toolset_json_schemas()`
(all of them) or `get_toolset_json_schema("EditorToolset.EditorAppToolset")` (one). Names are
namespaced — `EditorToolset.EditorAppToolset`, `NiagaraToolsets.NiagaraToolset_System`, etc. (a bare
`"EditorAppToolset"` returns "Toolset not found"). Note `execute_tool` returns an **async** result:
the editor tools above complete synchronously (`is_complete=True`), but for a long-running tool check
`is_complete` / bind `on_completed` rather than assuming `value` is ready.

**Use the engine's native tools for these (VibeUE intentionally doesn't duplicate them):**
- **Assets** (find / save / move / delete / duplicate / metadata): native Python
  `unreal.EditorAssetLibrary` / `EditorAssetSubsystem` inside `execute_python_code` (batchable), or
  Epic's `AssetTools` toolset (via `execute_tool` in-Python, or `call_tool`).
- **Screenshots / vision**: Epic's `EditorAppToolset` — `CaptureViewport` (returns a PNG, and can
  overlay a world grid + actor labels), `CaptureEditorImage`, `CaptureAssetImage`. **Use `call_tool`
  for these** so the MCP layer surfaces the image for you to view (`execute_tool` would only hand
  back a base64 string).
- **PIE**: `EditorAppToolset.StartPIE` / `StopPIE` / `IsPIERunning` — batchable via `execute_tool`
  (`"EditorToolset.EditorAppToolset"`), or `call_tool`.
- **Logs**: `LogsToolset.GetLogEntries` — via `execute_tool` or `call_tool` (or read the `.log` file).
- **DataTables / DataAssets / enum-struct basics**: Epic's `DataTableTools` / `DataAssetTools` /
  `ObjectTools` (via `execute_tool` or `call_tool`). (VibeUE keeps only `EnumStructService` for
  create/edit of user enums & structs.)

---

## 3. Skills — native `AgentSkill` (lazy domain knowledge)

VibeUE's ~88 skill packs are registered as Unreal **AgentSkills** and served by the engine's
`AgentSkillToolset`. Skills tell you **what to do and why**; they do **not** replace discovery of exact
signatures.

**Discover + load (both are `call_tool` on `ToolsetRegistry.AgentSkillToolset`):**
```
call_tool(tool_name="ListSkills", toolset_name="ToolsetRegistry.AgentSkillToolset")
  → { "/VibeUE/Python/init_unreal_PY.VibeUE_blueprints": "Create and modify Blueprint assets…", … }

call_tool(tool_name="GetSkills", toolset_name="ToolsetRegistry.AgentSkillToolset",
          arguments={"skillPaths": ["/VibeUE/Python/init_unreal_PY.VibeUE_blueprints"]})
  → full markdown for that pack
```
- `ListSkills` returns **summaries only** (cheap) — call it once per session to see what exists. VibeUE
  packs are `/VibeUE/Python/init_unreal_PY.VibeUE_<name>`; the engine's own skills appear alongside.
- `GetSkills` returns full instructions **lazily** — request only the packs you need.
- **Sub-docs are their own skill entries** (e.g. `…VibeUE_blueprint_graphs__build_graph`,
  `…VibeUE_state_trees__api_reference`) — load them by path the same way; no `skill/section` argument.

**When to load a skill:** the user names a domain ("create a blueprint", "build a state tree"), or you
hit a non-obvious workflow. Then: read the pack → `discover_python_class` the classes it names → write
the Python. Don't reload a pack you already loaded this session.

---

## 4. Python basics

```python
import unreal  # lowercase

# Editor subsystems:
sub = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)

# VibeUE services are static classes, called directly:
info = unreal.BlueprintService.get_blueprint_info("/Game/MyBP")

# Batch a whole task in ONE execute_python_code call, printing evidence as you go.
# Blueprint create / variables / compile are ENGINE-side (native libs + BlueprintTools toolset),
# NOT BlueprintService (it owns graphs/components/timelines — see discover_python_class):
import json
factory = unreal.BlueprintFactory(); factory.set_editor_property("ParentClass", unreal.Actor)
bp = unreal.AssetToolsHelpers.get_asset_tools().create_asset("BP_Enemy", "/Game/Blueprints", unreal.Blueprint, factory); print("CREATED:", bp)
unreal.ToolsetRegistry.execute_tool("editor_toolset.toolsets.blueprint.BlueprintTools", "add_variable",
    json.dumps({"blueprint": {"refPath": "/Game/Blueprints/BP_Enemy.BP_Enemy"},   # refPath = full object path
                "name": "Health", "type_name": "float"})); print("ADDED: Health")
unreal.BlueprintEditorLibrary.compile_blueprint(bp); print("COMPILED: BP_Enemy")
```

---

## 5. When to use `deep_research` and `terrain_data`

**`deep_research`** — when you need information that isn't in the editor:
- `action="search"` / `action="fetch_page"` — research a UE topic, API, or technique before writing code.
- `action="geocode"` / `action="reverse_geocode"` — turn a place name into lat/lng (feeds `terrain_data`).

**`terrain_data`** — when the user wants terrain from a **real-world location**:
- `preview_elevation` → use the suggested `base_level`/`height_scale` → `generate_heightmap`
  (`resolution` MUST match the landscape) → import via `unreal.LandscapeService` → `get_water_features`
  for rivers/lakes.

**The real-world-terrain chain:** `deep_research(geocode "Mount Fuji")` → `terrain_data(generate_heightmap, lng/lat)`
→ `LandscapeService` import → `terrain_data(get_water_features)` → landscape splines. Load the
`terrain-data` and `landscape` skills for the resolution formulas and water workflow.

---

## 6. See what you built (screenshots)

After any **visible** change, capture and actually look before claiming success:
```
call_tool(tool_name="CaptureViewport", toolset_name="EditorToolset.EditorAppToolset")
```
It returns a PNG (base64) and can overlay a world-space grid + actor labels for spatial awareness. For
a running game, `StartPIE` first. **Open/read the image, judge it against the request, fix, re-capture.**

---

## 7. Diagnose performance

`PerformanceService` is VibeUE's net-new capability (the engine has no perf tooling). **STEP 0 is
always CPU-bound vs GPU-bound** — optimising the GPU does nothing on a CPU-bound frame:
```python
import unreal, json
print(unreal.PerformanceService.frame_timing())            # game/render/gpu ms + bound verdict — RUN FIRST
unreal.PerformanceService.start_trace("cap", "")           # Unreal Insights trace
# … reproduce the workload (ideally under PIE / standalone) …
unreal.PerformanceService.stop_trace()
print(unreal.PerformanceService.analyse("both", ""))       # frame stats + worst frames + log hitches
```
Load the `profiling` and `frame-rate` skills for the full drill-down.

---

## 8. Build & launch

When asked to rebuild / relaunch / test, use the project script — not manual `Build.bat`/editor commands:
- `./Plugins/VibeUE/BuildAndLaunchGame.ps1` (stops the editor, builds, relaunches).
- `-StrictRebuild` for a full plugin recompile under warnings-as-errors; `-Clean` to wipe artifacts;
  `-SkipBuild` to relaunch only.
- On Linux or macOS: `./Plugins/VibeUE/BuildAndLaunchGame.sh --engine /path/to/UE5`.
  Use `--strict-rebuild`, `--clean`, or `--skip-build` for the corresponding operations.

**Readiness gate (required after launch, both platforms):**
- Parse `Editor-PID=<pid>` from the launch script's output.
- Check once, then watch `<ProjectDir>/Saved/VibeUE/Signals/editor-<pid>-true.json` using filesystem events.
- Wait at most 180 seconds; do not poll MCP. Fail if that Editor process exits or the timeout expires.
- Ignore signal files for other or dead PIDs. The signal only means `RegisterToolsets()` reached its end;
  Python, World, and level readiness remain separate checks.
- The file is JSON (`signal`, `pid`, `createdUtc`, `sessionStartUtc`, `pluginVersion`) and is written
  atomically, so it is complete as soon as it appears. PIDs get recycled: the launch scripts clear a
  stale same-PID signal on start, but if you launch the Editor yourself, check that `sessionStartUtc`
  is later than your launch time before trusting it.

---

## 9. Critical rules (evergreen)

- **Log every change for rollback.** Python has no auto-rollback — `print("CREATED:/ADDED:/MODIFIED:/DELETED:", path)`
  after each op so a mid-script failure can be undone.
- **Idempotent: check before create.** Use the service `*_exists()` (or `unreal.EditorAssetLibrary.does_asset_exist`)
  before creating, to avoid duplicates.
- **Compile after structure changes.** `unreal.BlueprintEditorLibrary.compile_blueprint(unreal.EditorAssetLibrary.load_asset(path))`
  after adding variables/functions/components (there is no `BlueprintService.compile_blueprint`;
  `build_graph`'s compile flag also works for graph edits).
- **Verify success with evidence.** For Blueprint/Widget/Material/AnimGraph/StateTree edits, a successful
  tool call isn't proof — re-read the asset (`get_nodes_in_graph`, `get_connections`, compile result)
  and report brief evidence.
- **Non-destructive.** Never remove-and-recreate to change a value, clear data to make a write succeed,
  or replace a whole object to change one field. Discover the supported setter; if none exists, report
  the gap. (StateTree reparenting: `move_state`, never remove+add.)
- **Loop prevention.** Track *outcomes*. Never repeat the same call with the same args >2× when output
  is unchanged; after 2 failed attempts at a goal, stop and report — don't try a 3rd variation.
- **Never** use modal dialogs, `input()`, blocking ops, long `time.sleep()`, or infinite loops.
- **Full asset paths** (`/Game/Blueprints/BP_Name`). **Colors are 0.0–1.0** (`{"R":1.0,"G":0.5,"B":0.0,"A":1.0}`).
- **`unreal.EditorLevelLibrary` is deprecated** — use `EditorActorSubsystem` (`get_all_level_actors()`
  + `isinstance` filtering; `get_all_level_actors_of_class` does not exist).

---

## 10. Communication & working style

- **Be concise** — this is an IDE tool. Before each tool call, one sentence on what/why; after, 1–2 on
  the result. Execute multi-step tasks straight through — don't pause for "continue".
- **Discover before you call.** Method signatures come from `discover_python_class`, not memory or skill
  prose. Skills say *which* class and *why*; discovery gives the exact call shape.
- **Commit at milestones** if the project is a git repo, so a bad experiment reverts cleanly.
- **Living gotchas:** when you solve a real problem, append a one-line gotcha+fix to this file so the
  next session doesn't relearn it.
<!-- END VibeUE -->
