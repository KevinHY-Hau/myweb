[[_TOC_]]

# Chapter 47: Mancala (Kalah, Oware, Mangala), a guided tour of the core code

> **How to read this:** each part says *what it does*, *the key lines*, *what you can change* and *what breaks if you do*.
> **Idea:** the seed-sowing family. Pick up a pit, drop one seed in each following pit, and capture seeds by where the last one lands. One small engine plays three games: **Kalah** (the common Western rules), **Oware** (Abapa rules, West Africa) and **Mangala** (the Turkish / Arab treasure game).
> **Files:** `projects/ch47/mc.js` (board, sowing, captures, end of game, computer player, no drawing), `game.js` (drawing, sowing animation, input, game flow), `tools/rulecheck.js` (rule checks with hand-built positions, computer-only games), `body.html` (includes the written rules), `game.css`, `meta.json`, `tools/icon47.py`, `pwa/`.

---

## 1. The five ideas

- **Idea 1, one ring of 14 numbers.** Positions 0 to 5 are player 0's pits, 6 is player 0's store, 7 to 12 are player 1's pits (right to left along the top) and 13 is player 1's store. Sowing is "add 1 and wrap at 14", the pit opposite pit `i` is `12 - i`, and the owner of a pit is a one-line test. Oware has no sowing stores, but it still uses 6 and 13 as the places captured seeds are kept, so the same array and the same screen work for all three games.
- **Idea 2, the differences are in three small places.** `mcNext` decides which positions a seed may land in (skip the opponent's store in Kalah and Mangala, skip both stores and the starting house when a house has 12 or more in Oware). `mcPlay` has one branch per game for how the first seed behaves and what the last seed does. `mcAfter` has one branch per game for the end (side empty, 25 captured, nobody can move). Everything else is shared.
- **Idea 3, the last seed decides everything.** Kalah: last seed in your store = move again; in an empty pit of yours = capture the opposite pit. Mangala: store = move again; an opponent pit that is now even = capture it; an empty pit of yours = capture opposite. Oware: an opponent house that now holds 2 or 3 = capture it and walk backwards while the houses still hold 2 or 3. The Oware **grand slam** (a capture that would take every seed) is detected by comparing the chain total with the opponent's side total, and then nothing is captured. The **feeding rule** (you must give a starving opponent seeds) is a filter on the move list, `mcFeeds`, which sows the pit in a dry run.
- **Idea 4, a trace for the screen.** `mcPlay` changes the real state at once and also returns a trace: where the seeds went, which pits were captured, whether it's an extra turn, what the end-of-game sweep moved. The screen keeps its own copy of the counts (`view`) and replays the trace step by step (pick up, sow one seed at a time with a little hop, pause, whisk the captured seeds to the store). It is a list of timed operations, and each frame works out which one is current from the clock, so there are no chains of timers to cancel when you press New game.
- **Idea 5, alpha-beta with extra turns.** The search is negamax with alpha-beta, but a move that earns an extra turn doesn't flip the sign (the same player moves again), so `T.turn === p` picks the sign. Moves are tried captures and extra turns first. Hard uses iterative deepening up to about 14 plies under a one-second limit and keeps the last complete depth; Normal looks 7 plies; Easy looks 2 and adds noise. The evaluation is the store difference plus a little for seeds on your side.

## 2. The screen

- Tap one of your pits (the bottom row): the sowing is animated, and the message says if you captured or move again. The pits you may play glow. Keys 1 to 6 also play a pit.
- Pass and play lets the top player tap the top row. Undo takes back your move and the computer's reply. Hint shows what Hard would play.
- Oware tells you why a pit is refused when you must feed the opponent.

## 3. Things to check

- Tested by a bot: board set-ups and seed counts, Kalah extra turn, skipped store, capture, no capture on an occupied or opposite-empty pit, end of game and the sweep; Mangala first-seed rule, single stone, extra turn, even capture, empty-pit capture, skipped treasure, end of game; Oware sowing, captures of 2 and 3, chains backwards, stopping at the store, grand slam, the feeding rule, the 12-seed skip, winning at 25, no feeding move; computer-only games in all three (every seed accounted for); Normal beats Easy (about 9 in 10) and Hard beats Normal in a short sample; then the screen: taps, animation matches the engine, undo, pass and play, whole games in each variant, phone width. **Not tested on a real phone.**
- House rules differ. The Mangala end-of-game rule (the player with the empty row takes what is left on the other side) and the single-stone rule are the common tournament ones; some families play it differently. Oware stops after 400 moves with each side keeping its own seeds (a draw-ish stop for endless positions).
- Hard thinks for up to a second on a phone-sized CPU, maybe a little longer on an old phone.
