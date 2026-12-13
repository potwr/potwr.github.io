# Product

<!-- impeccable:product-schema 1 -->

## Platform

web

## Users

One private Gloomhaven group of four Polish-speaking players. During play they share a single phone: whoever is nearest enters the initiative values for the table. The app is not meant for other groups.

## Product Purpose

Keeps the turn order ("kolejka inicjatywy") for each round: players' characters, enemies and their allies, sorted by initiative. Success (inferred): a round's order is entered and read quickly enough that play does not stall.

## Positioning

Built for this one group: its players and characters are preset, so a round starts without any setup.

## Operating Context

- Used at the table during a board game session, one shared phone passed or reached for.
- Each round: type initiative values (0–99; focus jumps to the next field after two digits), then sort.
- Enemies are added and removed as a scenario progresses.
- Characters can have allies (summons), each with a name, a token colour and a number from 1 to 4.

## Capabilities and Constraints

- Current functions: preset characters, add and delete entries, add and delete allies, sort by initiative.
- On a tie, player characters sort ahead of enemies.
- No persistence: reloading the page resets to the preset four.
- Currently plain HTML, CSS and JavaScript with jQuery, with no build step. Keeping this is not a stated requirement.
- Terminology in the UI: "przeciwnik" (enemy), "sojusznik" (ally), "Dodaj" (add), "Sortuj" (sort).
- Undecided: which characters are current. `script.js` has two preset lists that differ in the fourth entry (`playerList`: Ulmus, "Orchid"; unused `starterCharacters`: Squick, "Myślołap").

## Brand Commitments

- All interface text stays in Polish.
- Game art stays: character, monster and ally backgrounds (`backgrounds/`) and class symbols (`symbols/`).
- The Pirata One font and `logo.png` are current, but keeping them was not requested.

## Evidence on Hand

- Art in `backgrounds/` and `symbols/`; logo in `logo.png`; fonts in `fonts/`.
- Game art is third-party material (a `script.js` comment points to gloomhavencards.com), so it is for this group's private use.
- No testimonials, usage data or research exist. Do not invent any.

## Product Principles

1. Serve this group; do not generalise for hypothetical users.
2. One shared phone: every action must work for someone reaching over the table.
3. Speed of entry and reading the order come before everything else.
4. No setup at the start of a session.
