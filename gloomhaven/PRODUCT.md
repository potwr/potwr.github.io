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

- Used at the table during a board game session, one shared device.
- Primary: Safari on iPhone 17 Pro, held upright and mirrored to a TV. Secondary: iPad Air 5 and desktop (two columns in landscape).
- Each round: type initiative values (focus jumps after two digits), sort, step through turns, start a new round.
- Enemies are added and removed as a scenario progresses.
- Characters can have allies (summons), each with a name, a token colour and a number from 1 to 4.

## Capabilities and Constraints

- Four preset characters; add and delete enemies (with a Polish suggestion list in `monsters.js`, names not yet verified against the game box) and allies.
- Sort by initiative; missing values go last; on a tie characters go before enemies.
- Current turn is highlighted; an enemy added mid-round never lands before the active entry.
- Round counter, "Nowa runda" with undo, "Nowy scenariusz" (in the side menu) with confirmation.
- Six elements with three states (inert, waning, strong), moved by drag or tap, decaying each new round.
- State is saved in `localStorage`, per device. No live sync between devices.
- A side menu (hamburger) holds "Nowy scenariusz" and "Przekaż scenariusz".
- "Przekaż scenariusz" shows a QR code and a shareable link that carry the whole state in the URL fragment; the receiving device asks before replacing its own game.
- Plain HTML, CSS and JavaScript, no build step. Hosted on GitHub Pages from `main`.
- Terminology in the UI: "przeciwnik" (enemy), "sojusznik" (ally), "Dodaj" (add), "Sortuj" (sort).
- Bump the `?v=` query in `index.html` when changing CSS or JS.

## Brand Commitments

- All interface text stays in Polish.
- Never separate information with a middle dot (·). Use separate lines or spacing.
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
