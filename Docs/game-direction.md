# Game Direction — what the game is

**Stated by Sean on 2026-11-28, in a talk-only session. Nothing on this page was built that day, and no code was touched. Since 2026-12-12 there is one exception: a prototype of §4's worked example (see §4).** This page owns *what the game is*; the system docs own how things work. Where a system doc describes the chaos match as the game's loop, this page is the newer statement. Everything here is labelled as Sean's words, Claude's read, or open — keep it that way.

## 1. The pitch (Sean's wording)

> Cats break out of the pound they've been locked up in and cross a Japanese town to reach Cat Island. There's no timer and no score. Every space is a physical problem that one cat can solve and more cats solve faster. Breaking things is part of the experience but is not always required to make forward progress.

Quote it, don't reword it. (One typo corrected from what he typed: "Japense".) He introduced it with: "that does sound like the game i want to make witha few minor corrections" — answering whether this was the game he wants to make in place of the chaos match.

## 2. Why (Sean, same session)

- On the loop that is built: "i dont think the loop is compelling right now and i even think its a bit overally complicated. all of the latest indie hits have been simple mechanics, simple graphcis but easy fun multiplayer hooks. we have a multiplayer cat game but we dont have that main hook that keeps people coming back. i think destruction is a part of it but i dont know what else".
- His reference was Big Walk (House House, released 2026-08-04, co-op for 2–12 players; he has not played it). What he likes about it: "the togtherness and the absence of a match and pressure".
- Asked what two cats would go and do with no meter and no timer: "figure out how to break out of the room".

## 3. The route

**Sean's:** the first room → "a bigger more complicated room" → "now the cats are outside and need to cross the busy street" → "i dunno more stuff" → "cat island where all cats can live in peace together". The pound as the starting place came with the pitch.

**Claude's fill, not agreed:** town → harbour → ferry → island. Japan has real cat islands (Aoshima, Tashirojima), which fits the suburb setting already chosen for `JPN_UrbanCity`.

## 4. The one worked example (Sean's)

The first room: "getting out of the first room required power to a gate or something, a cat has to mouth grab a power cable and plug it into the socket or something, both cats pulling on it makes it faster to pull."

This is the shape the pitch's third sentence describes: one cat can do it, more cats do it faster. Claude's notes, unchecked against the code: the plug could be an ordinary carried prop under the prop sync, the cable itself could be purely visual, and the Shrine already scales its damage with the number of cats.

**2026-12-12 — a first prototype of this example exists (the one built thing on this page; branch `proto/power-cord`, uncommitted).** Sean's rule for it, his words: "i think it just takes 2 plugged in cables to make the door open. 1 cat has to plug both in but 2 cats can each plug one in on their own." So the version built is two plugs and two sockets, not one cable that two cats pull faster. His two rulings for this pass: a carried plug seats itself when it reaches a socket, and a seated plug stays locked. He played it with two cats the same day: "it worked for the most part". How it works, what the log showed and what is still open: `Docs/match-destruction.md` → *Power-cord prototype*. The same day he added a concept image of the room, `Docs/Gemini_Generated_Image_mm2k41mm2k41mm2k.jpeg` ("HOW DO WE GET THE POWER ON?" — a pound cell block, four cats, one wall panel up on a stack of pallets), and named a more complex blockout built from it as the next thing to do; the plan is in that same section.

## 5. What it does to what is built

**Claude's read. Sean did not object to it, and he has not ruled on the code.**

| | What | State |
|---|---|---|
| Keeps | `ACatBase` and every verb, the mouth grab and spring carry, server-authoritative props (`UCatPropSyncComponent`), the Geometry Collection shatter, impact response, Steam sessions | all usable as they are |
| No longer the spine | the match phase machine, the Chaos Meter, the Shrine as a finale, the scoreboard, the rematch gate | **the code is untouched and is still what runs.** Shelve, delete or keep as a mode: undecided. RV-01, RV-02 and RV-05 live in this layer |
| New | the spaces themselves; a save of how far the cats have got | not designed |

Claude also described the pitch as a journey that players finish with friends, where the built loop is a match that players repeat. That framing is Claude's; Sean went on to affirm the pitch.

## 6. Standing rulings this does not change

- **Multiplayer stays** (2026-11-25).
- **Feel comes first** (2026-11-28): no real levels until the cat feels good. One grey-box pound room with the cable and the gate was offered as a test chamber for this idea; whether and when to build it is Sean's call. (2026-12-12: he parked the feel work — "i want to stop working on this part for a bit" — and asked for the power-cord prototype; a grey-box room for it exists, see §4. He did not withdraw the feel-first ruling.)
- **Steam Next Fest June 2027** is still the target (`Docs/multiplayer-steam.md`).
- **The four pillars are still DRAFT.** The pitch's third sentence says nearly the same thing as draft pillar 4, *Funnier with another cat, fine alone*.

## 7. Open — nothing below is decided

1. What happens to the match code, and to the Playtest 1 build that is live on Steam.
2. How many spaces the game has, and which of them make the demo (Claude suggested the pound rooms plus the street).
3. What the second room asks of the cats.
4. What a car does to a cat on the busy street. Claude suggested a comic knock-back to the kerb, grown from the impact-response system, so the street stays inside "no pressure".
5. How progress is saved, and whether a friend can join a journey that is already under way (the `PreLogin` gate refuses late joiners today — PR-03).
6. Whether a space has one answer to work out or several physical ways through. The pitch says "physical problem"; Claude leaned toward several ways through because it replays.
7. The art route, open since August.

## 8. Direction update — 2026-12-15 (the pound first)

Sean's rulings of 2026-12-13 to 12-15, delivered as pasted briefs he develops with Codex (the decisions are his; the wording may not be). Nothing in §1–§7 is withdrawn.

- **The immediate focus is the animal pound** — the first stop of the pitch. The Japanese town is **parked** until the pound exists.
- **Multiplayer remains fundamental**, and every space must also work solo.
- **The chaos match is not the intended primary loop** (§5 stands; its code is still untouched).
- **Guiding creative statement, adopted 2026-12-15: "A graceful cat in a precarious world."** The emphasis is environmental complexity, exploration, verticality, curiosity and physical mischief.
- **What Top Shelf taught.** `Proto_TopShelf` (2026-12-15) tried "get up, knock it down, go through" in one dense room. Played: climbing was fun and knocking things over was fun; the visuals were inadequate and the level design far too simple. The brief's summary: it had "confused simple mechanics with simple environments". The answer is a richer, better-made world, not more mechanics.
- **So the pound is built as "professional greybox art"** to an approved reference image (`Docs/reference/pound/reference.png`): recognisable, functional, modelled objects with a consistent construction language. It may grow into the production art direction; that is not decided.
- **No new movement-development cycle.** Much time has gone into movement and traversal; Sean does not want to fall back into it. Two traversal corrections were made for the pound and the subject is closed.
- The four draft pillars (CLAUDE.md, *Project Overview*) are still drafts, not adopted.

Owner of everything about the pound: `Docs/pound-environment.md`.

## 9. Direction update — 2026-12-15, evening (the pound as a whole place)

Sean's rulings from the same day's later briefs (again his decisions, in wording he develops with Codex). Nothing in §1–§8 is withdrawn.

- **The pound is the complete development focus.** It should feel like "an entire substantial facility that players gradually learn and explore": several wings and floors, a basement, courtyards, walkways, observation windows, maintenance corridors, connected ventilation, hidden spaces, shortcuts, rooms that overlook places already visited, service yards and rooftops. "The building itself should be a major part of the experience."
- **It should have enough depth and ambition to carry an entire adventure by itself. Whether it becomes the whole game is undecided** — the larger journey of §1 is not abandoned; the creative effort is concentrated on making this first location exceptional.
- **Three inspirations, for their principles only** — CatVentures keeps its own identity, tone, mechanics and original environment design:
  - *Resident Evil's* interconnected level design: architectural complexity, exploration, shortcuts, discovery, spatial progression.
  - *Big Walk's* relaxed multiplayer: co-operation, communication, environmental puzzles, shared adventures.
  - *An illustrated children's storybook:* charm and presentation; major locations might be presented as chapters. **This is an early presentation idea — "Nothing about that is decided yet."**
- **The experience wanted most is "gradually understanding a complex building":** finding that two distant places connect, looking down into a room explored earlier, finding a shortcut back to somewhere familiar, wondering how to reach something seen in the distance, discovering a whole area you did not know existed. Two cats should be able to take completely different routes and meet again unexpectedly.
- **Multiplayer and puzzles:** every required physical problem stays solvable solo; more cats add possibilities; players separate, explore and reunite; puzzles may span rooms or floors; one cat's action may affect another somewhere else; playful interference is welcome; the freedom to mess around without progressing is kept. **No timers, scores or unnecessary pressure.** Puzzle sites are considered in the architecture; no puzzle system is designed or built.
- **"Design the whole. Build in sections."** The facility master plan is approved as the working architectural direction — `Docs/plans/pound-masterplan.html`, summarised in `Docs/pound-environment.md` §8 — and is built one section at a time, starting with the cat holding block.
- **Shelter staff are an exploratory idea, not an approved feature:** AI employees going about their day who occasionally catch a cat, comically and recoverably. The architecture allows for it; nothing is implemented. Claude's assessment is in `Docs/pound-environment.md` §8.
- **The polished, stylised greybox look is a potential production art direction** (not decided), and all three kit batches are approved at that standard.
- **How the work is run** (the working agreement in `CLAUDE.md`): keep planning concise and proportionate, keep looking at every result, report with illustrated pages at finished milestones, avoid needless technical investigation, and spend the time building the environment.

## 10. Direction update — 2026-12-16 (the creative bible; gameplay next)

**The creative bible, working draft 01, is `Docs/creative-bible/creative-bible.md`.** Codex wrote it for Sean from his walkthrough and story discussion of 2026-12-16; it was brought into the repository unchanged at his request and is the Markdown master from now on (its PDF and HTML were presentation copies and are not tracked). This section does not repeat it; it says what in it is settled.

**How to read it.** The bible labels its passages: **Direction** is Sean's current intent, **Observed** describes the shell or a walkthrough, **Pitch** is a creative possibility, **Test** is a question a prototype could answer. **Only Direction is established.** In its own words: "A painting or a scene written here does not settle the lore", and "This draft grants no build approval." A pitch becomes direction only with Sean's approval. Nothing in §1–§9 is withdrawn except where *Changed* says so below.

**Established — the bible's Direction passages (Sean's decisions, in Codex's wording):**

- **Be a cat.** Ordinary cats. They never speak: players have voice chat and a meow to call each other with.
- **Find your way together.** Every required physical problem works for one cat; friends share the work, make it faster, improvise another answer or make a mess. No score, no countdown, no penalty for stopping to play (as §9).
- **Learn a building.** A mental map formed through repeated views, wrong turns, discoveries and shortcuts; the freedom to split up; finding each other again is a pleasure (as §9).
- **Let the mood change.** Real warmth upstairs, something genuinely eerie below, and room for the relief of a friend doing something ridiculous.
- **The frame of the story.** A lockdown opens some kennels. **Escape comes first.** **Something supernatural has awakened underground;** the cats discover a larger story while trying to leave, and the mystery grows through discovery. What the presence is, and how it ends, are open.

**Changed from §1 and §3.** The bible records, as existing project direction, that "No Japanese setting is assumed" and that "The destination beyond the Pound remains undecided for this draft." Read it as: the route beyond the pound — the Japanese town, Cat Island — is open again, not a working assumption. Sean has not restated the pitch of §1 in his own words; ask him before treating the town or the island as dropped for good.

**Exploratory — pitches and tests in the bible, none approved for building:**

- A playable opening: a normal shift, a tremor, the lights fail, emergency lamps come on, several latches release.
- Two ways the mystery might first show itself: water that runs to a drain upstairs and later rises toward a grate in the Old Kennels; a call from beneath the floor that answers a player's meow in the same rhythm.
- A role for each part of the building: Cat Holding as home, the Garden as reunion, the Main Hall as a promise of outside, the clinic as partial information, the dog wing as scale.
- **Sean's pressure-plate proposal:** one cat holds a door open for another and is left behind the glass — how does the last cat get out? The bible stages it with a movable weight, a solo answer and recovery safeguards to prototype one at a time.
- Experiments for later: carrying or dragging by mouth, two cats' combined weight, the vent and the loose board, the observer in the surgery gallery, the helpful human who returns a loose cat ("Staff patrols and capture still need a separate decision").
- One expressive meow, tested for direction and distance with voice chat off, with an optional visible cue.
- The blackout shown by what stops; a sound for each place; the storybook as one illustrated opening page that cuts to the same view inside the kennel. The paintings explore an illustrated finish; the final rendering style stays open.
- A proposed playtest in two passes: "the last cat" (the physical interaction), then "a reason to stay" (the story's invitation).

**Open story questions (the bible's own list):** what woke and what it wants; what ties this shelter to it; what would make a player stay when a way out appears; whether the storybook frames one adventure or many places.

**The next phase (Sean, 2026-12-16).** Extensive environment construction and furnishing are paused — the complete shell of the pound exists (`Docs/pound-environment.md`). **Gameplay development comes next: first an assessment of the existing systems, then the planning of the first playable co-operative encounter inside Cat Holding, provisionally titled The Lockdown. Its implementation is not approved.** The systems to assess are the cat and its verbs (`Docs/catbase.md`, `Docs/traversal.md`), carrying and the prop sync, the power-cord prototype and the match layer (`Docs/match-destruction.md`), objectives (`Docs/objectives.md`) and impact response (`Docs/impact-response.md`).

## 11. Direction update — 2026-12-17 (the first encounter played; a design principle; targets; what comes next)

Everything here is from Sean's briefs of 2026-12-17, which he develops with Codex: the decisions are his, the wording may not be. Nothing in §1–§10 is withdrawn.

**The Lockdown is built and he has played it.** The pressure-plate proposal of §10 became a scale that lifts a gate in proportion to the weight on it (milestone 1), and was then made legible as a trolley bay beside a goods hatch (milestone 2). He was "very happy" with both. It feels fairly easy, and that is right for an opening encounter: no difficulty changes until fresh players have been watched. One cat holding the gate up for another with its body is a feature. What was built, his rulings on it and its open issues: `Docs/pound-environment.md` §13.

**A design principle for every puzzle from now on.** "Design the facility for the humans who operate it. Let the cats discover how to exploit it." After playing milestone 2 he refined it: **"Design the facility for humans, let the cats exploit it, and prioritize readability from the player's perspective."** With it: "Every mechanism should have a believable purpose within the functioning facility. Players should learn how to interact with the environment through observation, experimentation and physical feedback." No HUD indicators, floating prompts, objective markers, numbers, progress bars or tutorial text. How it is applied: `Docs/pound-environment.md` §13.

**Where the larger structure is heading (context he gave; none of it approved for building).** Gradually unlocked, interconnected exploration on the principles of §9: escape Cat Holding, find the Garden and the Main Hall, find the main exterior gate and the three missing physical components that release it; wings, upper floors, roofs and the underground opening up; permanent shortcuts; coming back with new knowledge or objects; players separating and finding each other again. The supernatural story stays parked for a session of its own.

**Next priorities, in the order he listed them (none started; nothing approved for building):**

1. Multiplayer session architecture and adventure persistence design (hosting, joining, leaving, saving, resuming).
2. Facility-wide puzzle and progression design.
3. Focused multiplayer interaction reliability (the client's sticking drag and the 48-prop sync limit — `Docs/pound-environment.md` §13).
4. Dedicated audio development (the hooks and the list of files wanted: the same section).
5. Preparation for the second external playtest.

**Production targets — "subject to review":**

| Date | Target |
|---|---|
| 29 January 2027 | Playtest 2 |
| 19 March 2027 | A fully playable demo |
| 30 April 2027 | Release candidate |
| 14 June 2027 | Steam Next Fest begins |

Valve's own deadlines for the Fest are in `Docs/multiplayer-steam.md` → *Steam Next Fest*. Taking part in June is still a target and not a commitment.

**Performance targets (established 2026-12-17):**

| Platform | Target |
|---|---|
| PC | 60 fps |
| Base PS5 | 60 fps |
| Xbox Series X | 60 fps |
| Xbox Series S | 30 fps |

"High visual quality remains important on every platform." Future rendering investigations may consider alternatives to Lumen, including custom ray-traced global illumination approaches. **No rendering change is approved, and no console work has been asked for.** *(2026-12-20: after the two-PC Steam test Sean asked for a performance investigation of `Pound_Facility`. Its Step 1, Nanite on 85 opaque kit meshes, is the one rendering change he has approved and accepted. On PC1, facing into the Pound went from 44 to 144 fps measured, and Sean saw about 103 at the Lockdown gate and 140 in the Garden. Further rendering optimization is parked; the remaining issues are recorded in `Docs/pound-environment.md` §12, *Performance investigation*. Measured on PC1 only, so nothing is yet known against the console targets.)* For scale: play in the complete shell measured 47–120 fps on Sean's PC on 2026-12-16 (`Docs/pound-environment.md` §12).

**How production is run.** Codex is now Lead Producer, alongside its independent reviews, visual references and creative consultation. It keeps the production records (roadmap, decisions, playtests, backlog, session handoff) outside the repository and owns them; Claude Code keeps repository implementation and technical documentation. The repository owns implemented state and approved creative direction, and an entry in the external roadmap is not a build approval. The startup routine is in `AGENTS.md` and `CLAUDE.md` → *Working agreement*.

## 12. Direction update — 2026-12-20 (the lockdown states; how an area clears)

**From Sean's brief of 2026-12-20. This is design direction, not a build approval.**

**The facility has three environmental states, and light, not HUD markers, tells players how far they have come through the interconnected facility.**
- **Operational:** hard white fluorescent light, ordinary shelter operations, daylight still present.
- **Lockdown:** fluorescents off and red emergency lighting on. Daylight remains and sirens sound. The blue conduit, the scale, the gate and the clearance lamps stay readable.
- **Cleared:** the local emergency lighting goes out and the siren winds down. Fluorescents stay off; daylight and ambient light remain. Looking back, players can see the areas they have cleared.

**An area clears its lockdown when all its puzzles are solved.** **Cat Holding's approved rule (Sean, 2026-12-21): it clears the moment the mechanical catch takes the hatch,** with the cats still inside. The scale must carry enough weight, 1.17 cats, for 0.5 seconds without a break; a yellow counterweight shows how much is missing; the hatch then rises to full height and stays open for good. *(Corrected 2026-12-21. The provisional rule of 12-20, that every participating cat had to be outside, is retired.)*

**Update, 2026-12-21 (Sean).**
- **Seven rulings for Cat Holding,** listed in `Docs/pound-environment.md` §13 → *States M1 as built*: completion, the permanent latch, the light of Lockdown and Cleared, the gate lamps' power, standby light, the siren, and Lockdown as the default elsewhere.
- **States M1 was built on them.**
- **A change of direction the same day.** Players should be inside Cat Holding when it transforms. The room is the introductory puzzle: pressure plates, weight, cooperation, and cause and effect between a mechanism and its surroundings. "How does the last cat get out?" is retired in favour of "how do we get enough weight onto the scale?"; harder puzzles come later. A mechanical catch on the hatch replaced the everyone-outside rule; with its yellow counterweight it was built, played and approved the same day (`Docs/pound-environment.md` §13 → *The catch and the counterweight*).
- **The kennel release** (approved, built and played 2026-12-21): the evacuation system opens every connected kennel, occupied or empty, in solo and multiplayer. It does not clear Cat Holding.

**The opening, as built (2026-12-21; lengths provisional).** The cats wake in shut kennels on an ordinary day (14 s), the power fails (4 s, daylight only), emergency power comes on (8 s), and the evacuation circuit opens every connected kennel at 26 s. Sean played it that night: it "felt good", and he is happy with the direction. **Sound and music are now the biggest missing element;** he and Codex develop them in a separate session, and no audio work is approved here.

**Status at the end of 2026-12-20 (history):**
- **The investigation.** Lighting studies from the play cameras, the completion design and the hatch latch were investigated and reviewed.
- **Sean's choice.** He prefers the darker, dramatic 160 cd red treatment as the visual reference for Lockdown.
- **Waiting for his approval.** The remaining decisions and the first implementation milestone (M1).
- **The full record.** Findings, the open decisions and the proposed milestones are in `Docs/pound-environment.md` §13 → *The lockdown states*.
- **Where the creative direction comes from.** The production folder: Art Direction Bible 04 (the three benchmarks) and Opening 03 (the lockdown beats of the opening).
