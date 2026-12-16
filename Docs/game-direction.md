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
