[[_TOC_]]

# Chapter 48: Royal Game of Ur, a guided tour of the core code

> **How to read this:** each part says *what it does*, *the key lines*, *what you can change* and *what breaks if you do*.
> **Idea:** a 4,500-year-old race game from Mesopotamia. Throw four two-sided dice (0 to 4), race seven pieces along a 14-square path that crosses a shared lane, capture rivals there, land on rosettes for an extra throw, bear off with an exact throw. The computer plays by **expectimax**: it averages over the dice chances.
> **Files:** `projects/ch48/ur.js` (path, dice, moves, captures, computer player, no drawing), `game.js` (drawing, input, animation, game flow), `tools/rulecheck.js` (rule checks, computer-only games, strength checks), `body.html` (includes the written rules), `game.css`, `meta.json`, `tools/icon48.py`, `pwa/`.

---

## 1. The five ideas

- **Idea 1, a piece is one number.** 0 = waiting, 1 to 14 = a square on your path, 15 = borne off. A player is a list of seven numbers. Moving is `pos + throw`, the shared lane is path squares 5 to 12 for *both* players (the two paths cross, so the same number means the same square there), and the private squares 1 to 4 and 13 to 14 are separate for each player. No grid, no coordinates in the rules: the screen turns path numbers into board squares afterwards (`cellOf`).
- **Idea 2, the dice are a probability table.** Four coins give `[1, 4, 6, 4, 1] / 16` for 0 to 4. The same table drives the throw (four coin flips) and the computer's look-ahead, and the rule check simulates 160,000 throws to confirm the table.
- **Idea 3, the rules are four tests.** A target square is rejected if it is your own piece, if it is past the end (when exact bearing off is on), or if it is the central rosette with a rival on it. If it holds a rival in the lane it is a capture. If it is a rosette (squares 4, 8, 14) you throw again. Identical waiting pieces count as one move, so a first move has exactly one choice.
- **Idea 4, expectimax with a transposition table.** `urVal(S, d)` is the value for the player to move before throwing: for each throw (weighted by its chance) take the best of the moves. A move that lands on a rosette keeps the same player to move (no sign flip), otherwise the sign flips. Positions are remembered by a key of the two sorted piece lists plus whose turn and the depth, so a repeat costs nothing. Easy only looks at the move itself (plus noise), Normal looks 2 throws ahead, Hard 3.
- **Idea 5, a small hand-written score.** Progress (the sum of squares), a bonus for holding the central rosette, a smaller one for the other rosettes, and a penalty for pieces in the shared lane weighted by the chance a rival behind them throws exactly the distance. In tests each extra throw of depth helped a little (about 2 wins in 3 for 2 over 1, 3 over 1), so the judgement, not the depth, is the limit.

## 2. The screen

- Tap a glowing piece to move it; tap the waiting pieces to bring one on; tap the home tray to bear a piece off. A gold dashed ring shows where it lands (red tint = a capture). If only one move is possible it plays itself (a setting).
- The waiting pieces sit in the gap of your own row, finished pieces in the tray at the end. The coloured edge of a row shows whose private squares they are.
- Hint shows the Hard computer's choice (blue ring = the piece, gold ring = where it goes). Options: 5 or 7 pieces, exact or any throw to bear off, play first or second.

## 3. Things to check

- Tested by a bot: the dice table, set-ups, entering, own-piece block, capture only in the shared lane, the safe central rosette, extra throws on 4, 8 and 14, exact and any-throw bearing off, winning, computer-only games (never two pieces on one lane square), Normal beats a random mover and Easy by a wide margin, Hard beats Normal in a short sample; then the screen: tapping the waiting pieces, entering, the computer's reply, rosette, capture, safe rosette, bearing off, winning, whole games with 7 and 5 pieces, pass and play, phone width. **Not tested on a real phone.** Check tapping the waiting pieces first.
- Nobody knows the exact ancient rules. These are Irving Finkel's reconstruction (the common modern one). Other versions let a piece pass its own, or bear off with any throw.
- The computer is decent, not strong. Hard is only a little better than Normal.
