[[_TOC_]]

# Chapter 61: Morris (Nine Men's Morris)

> **How to read this:** part 1 is the game, part 2 is the engine and how it was checked, part 3 is the computer player and the level ladder, part 4 says what to check.
> **Idea:** the old mill game, built as a web page after I built a **Python Morris** for the Game Learner / Game Lab (work chapter `rlgames`). The JavaScript rules were checked against the Python ones, so the two programs agree on every legal move.
> **Files:** `projects/ch61/morrissim.js` (every rule and the computer player; nothing draws), `game.js` (board, stones, taps, animation, sounds, 5-step lesson), `tools/gen_ref.py` + `tools/rulecheck.js` (the check against Python), `tools/aitest.js` (level ladder), `body.html`, `game.css`, `meta.json`, `tools/icon61.py`.

---

## 1. The game in one minute

- **24 points** on three squares inside each other, joined by lines through the middle of the sides. Each player has **9 stones** (6 in the quicker option).
- **Placing:** White first; take turns putting a stone on any empty point until all are down.
- **Sliding:** then slide one stone per turn along a line to a neighbouring empty point.
- **Flying:** with exactly 3 stones left you may move a stone to **any** empty point (switch off in the Flying row).
- **Mill:** three of your stones on one line. Closing a mill (by placing or sliding) lets you **remove one enemy stone**, not one in a mill unless all are.
- **Win:** the enemy has **2 stones** (board plus hand), or cannot move. **Draw:** the same position three times, or 200 moves (the removal counts as a move).
- Known fact worth knowing: the game is **solved**, a draw with perfect play (Gasser, 1993-96). So the first mistake decides a game between perfect-ish players.
- Page features: four computer levels, two players on one screen, play as White or Black, hint, undo (takes back the whole turn and the computer's reply), 5-step lesson, animations and sounds you can switch off, record of wins.

## 2. The engine, and how I checked it

- **A mill does not pass the turn.** After you close a mill it is still your turn, and the second action is the removal. This is the main modelling choice: one removal is its own move, so undo, search and the Python replay all work with one rule.
- **Move numbers:** 0-23 place, 24+from*24+to move or fly, 600+point remove. Same numbers as the Python engine, so a recorded Python game can be replayed.
- **The check:** `gen_ref.py` makes 761 games with the **Python** engine (400 random, 361 from the Game Learner's own logs: weak search, strategy tests, self-play), with the legal moves at every step and the final result. `rulecheck.js` replays them with the **JavaScript** engine and compares: **121,831 position checks, 8,749 flying moves, 0 differences** (results: 432 won by reducing, 322 draws at the limit, 7 by blocking). It also checks that make then unmake restores everything, and the stone counts.
- **Honest gap:** both engines were written by me from the same reading of the rules, so this proves they agree, not that the rules are the ones in your family. Repetition draws are new in JavaScript (Python only has the 200-move limit), so they are not covered by the replay.

## 3. The computer player

- **Alpha-beta search** (try a move, the reply, the reply to that...; stop searching a branch once it cannot matter) with **iterative deepening** (depth 1, then 2, then 3... until the time is up) and move ordering (mills first, then blocking an enemy mill, then crossing points).
- **Score** of a position: 100 per stone (board plus hand) difference, plus open two-in-a-rows, mobility, blocked stones and standing on crossing points, with different weights while placing and while sliding; a waiting removal is worth about 70.
- **Depth does not shrink after a mill:** the removal is the same turn, so it is searched for free.
- **Repeat avoidance:** the computer will not walk into a third repeat if it has another move (otherwise a winning side could shuffle into a draw).
- **Levels** (depth, time per move, noise): Easy 2, 0.15 s, big noise; Normal 3, 0.5 s; Hard 5, 1.5 s; Master up to 10, 4 s. In my tests on a fast PC Master reached depth 8 in about 0.3-2 s while placing.
- **Level ladder** (JavaScript, alternating who is White):

| Match | Score for the first level (W / D / L) |
|---|---|
| Normal vs Easy | 12 / 0 / 0 |
| Hard vs Normal | 10 / 0 / 2 |
| Master vs Hard | 9 / 0 / 1 |
| Master vs Normal | 7 / 0 / 1 |

- Small samples (8-12 games). An early 4-game test showed Master and Hard level, so do not read single rows. Games always start from the same position, so the computer's play varies only through noise (Hard and Master have a little).

## 4. Things to check

- Tested by bot: 121,831 rule checks against Python (above), plus a scripted browser run with real taps: placing, a mill and choosing a removal (including tapping your own stone, which must do nothing), sliding, flying (and that 4 stones cannot fly), winning by reducing, the end screen, a mixed random game as Black against Normal (30 moves), hint, undo against the computer and in two-player mode, animations off, the 6-stone and no-flying options, and no sideways scrolling at 390 px wide.
- **Not tested on a real phone or on a slow phone.** Master thinks up to 4 s on a fast PC; on a phone it will search less deep in the same time. The stones are about 30 px wide on a 390 px screen; check that taps land on the point you meant.
- **Not tested:** by human players. The levels come from play against each other.
- **Rules differences between families:** flying, removing from a mill, and the draw rule vary. This page uses the rules written above (the same ones the Python Game Lab prints back for checking).
- Not included: online play, saved games, a rule-variant editor, an opening book.
