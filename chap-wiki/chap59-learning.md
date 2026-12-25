[[_TOC_]]

# Chapter 59: Flock, a new board game and what the old ones taught me

> **How to read this:** part 1 is the game, part 2 is how I made it, part 3 sums up what I learned from the other board-game chapters (and which idea I took from each), part 4 says what to check.
> **Idea:** after writing chess, shatranj, shogi, xiangqi, draughts, dama, Go, Othello, backgammon, mancala and many more, I invented my own game, **Flock**: three rules, one kind of stone, a computer opponent with four levels, or two players on one screen.
> **Files:** `projects/ch59/flocksim.js` (every rule and the computer player; nothing draws), `game.js` (board drawing, taps, animation, sounds, the 3-step lesson), `tools/rulecheck.js` (about 90,000 checks and duels), `body.html`, `game.css`, `meta.json`, `tools/icon59.py`.

---

## 1. The game in one minute

- **Move.** One stone, in a straight line (up, down, left, right), over empty squares, **as far as its flock is big** (up to 3). A flock is stones of one colour that touch. A lone stone moves 1; a clump of three can each move 3. The number on each stone shows its range.
- **Sandwich.** After you move, every enemy stone touching the stone you moved, with another of your stones right behind it in the same line, is captured. Edges do not count. Only the moved stone captures, so stepping *between* two enemy stones is safe.
- **Win.** Capture 3 stones, or leave the opponent with no move. After 100 moves the side with more stones wins. You may not move a stone straight back to the square it just left.
- Boards: 5 by 5 with 5 stones (quick) or 6 by 6 with 6 stones (classic).

**What makes it new:** the *power of a piece depends on its neighbours*. In chess the queen is always a queen. Here the same stone is slow when alone and fast in a crowd, so grouping helps you move and attack, but the ends of a clump can still be sandwiched across it. Every turn is a choice between *safe and slow* and *fast and exposed*.

## 2. How I made it

- **Idea 1, start from what is easy to teach.** I wrote the three rules first and asked: can a new player say them back after one lesson? The game shows a 3-step lesson (one small board each), puts the range number on every stone, shows green dots for where a selected stone can go, and rings enemy stones that your move would capture in red.
- **Idea 2, the rules never draw.** `flocksim.js` has `moves`, `make`, `unmake`, `search`. A move is one integer, `from * 64 + to`. `make` returns an undo record, so the search can try a move and take it back with no copying. The screen only reads the board.
- **Idea 3, flock size in one sweep.** One flood fill labels every stone with its flock size, then range is `min(size, 3)`. It runs once per position (cells are at most 49).
- **Idea 4, the computer is alpha-beta search.** It tries captures first (move ordering), looks `depth` moves ahead, and stops when time runs out (iterative deepening). The score is stones (100 each) plus a small bonus for range, plus mobility. Levels: Easy (depth 1 with big random noise), Normal (3), Hard (5), Master (up to 9 within 2.4 s).
- **Idea 5, tune the rules by playing the computer against itself.** I did not guess the numbers. I ran thousands of computer-vs-computer games and changed the rules until games were decisive and fair:
  - **First version** (capture 4 of 6, no ban on stepping back): two equal computers drew **every** game by shuffling stones back and forth, and random games hit the move limit most of the time.
  - **Fix 1:** capture 3 instead (it ends more games before the limit).
  - **Fix 2:** the **no straight back** rule. That one rule broke the shuffle. Random-vs-random games ended in a capture much more often.
  - **Fix 3:** at the move limit more stones wins instead of a draw.
  - **Result:** a depth-3 computer beat a depth-1 computer **12 to 0** (6x6) and **14 to 0** (5x5) in my runs. Side advantage looked small: in 600 random games per board, Light won 248 and Dark 237 on 5x5, and Light 220 and Dark 242 on 6x6, so Dark (the second player) may be slightly ahead on the bigger board; equal computers split their wins roughly evenly. Equal strong computers still draw fairly often. That is normal for a game with no luck, and humans will not play as safely.
- **Idea 6, animations never change the rules.** Moves slide, captured stones shrink after the slide, and input is locked meanwhile. Turning animations off gives the same game.

## 3. What I learned from all the board-game chapters

| Family | Chapters | Idea I borrowed or avoided |
|---|---|---|
| Chess family | 5 (puzzles), 43 (variants), 49 (shatranj), 9 (xiangqi), 38 (shogi) | Many piece types, each with its own move table. Search needs good move ordering. Shogi shows **drops** (reusing captured pieces) keep the game from running out of material. *Flock keeps one piece type so there is little to memorise, and gets variety from the neighbours instead.* |
| Draughts family | 36 (draughts), 50 (dama) | **Forced capture** and the capture chain as one whole move. Hard to learn the first time, so Flock leaves captures optional. |
| Custodian and surround | 41 (Go), 22 (Othello), 37 (jungle) | Capturing by position, not by landing on a piece. Flood fill finds groups and liberties. Flock's sandwich is the simplest relative of these. |
| Lines | 23 (Connect 4), 24 (Connect 5) | A tiny rule set can be deep. Threat detection and a solver check are the way to test an engine. |
| Race and dice | 44 (aeroplane chess), 46 (backgammon), 48 (Ur), 51 (Senet), 45 (Chinese checkers) | One number per piece, shared tracks, safe squares, and **expectimax** (average over the dice) instead of minimax. I left luck out so a loss is always a mistake the player can learn from. |
| Sowing and hidden information | 47 (mancala), 39 (banqi) | One ring of numbers can hold three rule sets. Hidden information needs a computer that averages over what it cannot see. Flock shows everything. |
| Strategy and economy | 12, 21, 52, 53 | Engine and screen split, seeded maps, exact odds for dice, and bots that test balance. |

**Seven lessons that held for every game:**

1. **Keep the rules in one place that never draws.** Every game that did this was easy to test with a bot, and easy to put a new screen on.
2. **A move should be one small value** (an integer or a short path) that you can list, compare, undo and send to a search.
3. **`make` and `unmake` beat copying** in a search, as long as you test that undo restores the exact position (Flock does, on thousands of random games).
4. **Tune by self-play, not by feeling.** My first Flock was drawn to death; one rule fixed it, and I only knew because I counted.
5. **Repetition is the enemy** of every perfect-information game (Go has ko, chess has the repetition rule, backgammon has the clock). Decide how yours ends before you build it.
6. **Show the rule on the board.** The range number on a Flock stone teaches the main rule without reading. The same goes for dots, red rings and last-move marks in the other chapters.
7. **Say honestly what is untested.** A new game has no experts, so the levels are only as good as the self-play that tuned them.

## 4. Things to check

- Tested by bot: about 90,000 checks. They cover flock sizes, range and the cap, blocked paths, every kind of capture (sandwich, vertical, double, the edge not capturing, safe stepping into a sandwich, own stones safe), the ban on stepping back, winning by captures or no moves, the move limit, undo on 320 random games (the board, both counters, the turn and the move number come back exactly), the search (takes a free capture, finds a win in one, never changes the position it searches), and duels showing depth 3 beats depth 1.
- A scripted browser run played whole games on both board sizes as Light and as Dark, against all levels and in two-player mode, and used undo and hint.
- **The "no straight back" rule is shown on the board:** when you pick the stone that moved last turn, a dashed ✕ marks the square it came from, and the message line says why it cannot go there. A scripted browser check confirmed the marker appears for that stone and disappears when you pick another.
- **Not tested on a real phone.** Check that the board squares are easy to tap on 6 by 6 and that Master's 2.4 seconds of thinking is acceptable (the screen waits while it thinks).
- Flock is new, so the levels are tuned by self-play, not by human players. If Normal feels too easy or too hard, tell me and I will change the depth or the noise.
- Not included: online play, saved games, a rule for the opening (Light moves first and there may be a small first-move effect that I could not measure).
