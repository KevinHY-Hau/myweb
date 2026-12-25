[[_TOC_]]

# Chapter 41: Go 圍棋, a guided tour of the core code

> **How to read this:** each part says *what it does*, *the key lines*, *what you can change* and *what breaks if you do*.
> **Idea:** the classic territory game on boards from 5×5 to 19×19, with handicap stones, play against the computer or a friend. Area scoring (Chinese style), positional superko, dead-stone marking at the end. The computer thinks by playing out thousands of quick random games (Monte Carlo tree search).
> **Files:** `projects/ch41/go.js` (board, rules, scoring and computer player, no drawing), `game.js` (board drawing, aiming, dead-stone marking, game flow), `tools/rulecheck.js` (proof checks), `body.html` (includes the written rules), `game.css`, `meta.json`, `tools/icon41.py`, `pwa/`.

---

## 1. The six ideas

- **Idea 1, the board is one flat array with a wall round it.** A 9×9 board is 11×11 numbers: 0 empty, 1 black, 2 white, 3 edge. The edge ring means "look at the four neighbours" never needs a bounds check. A point is `y*(n+2)+x`.
- **Idea 2, groups by flood fill.** `goGroup` walks out from a stone through same-colour neighbours, counting distinct empty neighbours (liberties) with a "stamp" number instead of clearing arrays. A move is: put the stone down, look at each enemy neighbour group, remove those with no liberties, then check your own group. If you have no liberties and captured nothing, it was suicide and the stone is taken back.
- **Idea 3, ko and superko.** After a move that captures exactly one stone and leaves a lone stone with one liberty, the captured point becomes the **ko point** for one turn. For the real game I also use *positional superko*: each board gets a Zobrist hash (a random number per colour per point, XORed together; two numbers to make clashes unlikely) and a move that recreates any earlier hash is refused.
- **Idea 4, scoring.** `goArea` counts stones plus every empty region that touches only one colour. Passing both ends the game, then `goDeadGroups` guesses which groups are dead: it plays 120 to 600 random games from the final position (`goOwnership`) and marks a group dead if most games gave its area to the other side. You can tap to correct the guess. Dead stones count as empty when scoring.
- **Idea 5, the computer: Monte Carlo tree search.** `goSearch` grows a tree of candidate moves. Each round: walk down the tree choosing moves by *win rate plus a bonus for moves tried little* (UCT), add one new move, then finish the game with fast random play (`goPlayout`: random legal moves that never fill your own eye, with a rule to capture or save a stone in atari) and score it. The result is added back up the path. After the time budget the most-visited move is played. On big boards only moves within two points of existing stones are tried, which keeps the search focused.
- **Idea 6, proving it.** `tools/rulecheck.js` has small pictures of positions for each rule (capture, corner capture, group capture, suicide, a move that is legal only because it captures, ko, superko, scoring, dead stones, eye shapes, handicap points), plus 100 random games checking the board never gets into a broken state, plus a strength test: the search beats a random player.

## 2. The screen

- Fixed 600×600 canvas, margins sized per board so edge stones never touch the coordinates. Star points, last-move ring, ko marker, a ghost stone showing where you are aiming, and a red ✕ if that point is illegal.
- **Mouse:** click to play. **Touch:** press and drag; the stone shows 40 pixels above your finger; let go and press **Place stone**. A switch in Settings gives mouse users the same two-step play.
- Settings: handicap (2 to 9 stones), your colour, level, komi, board styles (wood, light wood, paper, night), stone styles (glossy, flat, diagram).
- The search runs in short slices so the page stays responsive while the computer thinks. A thin line at the bottom of the board shows progress, and a line under the board shows the computer's own win estimate.

## 3. Things to check

- Tested by a bot: the rule pictures and random games above; in a browser: playing a move and getting the computer's reply on all five sizes (about 1.5 to 4 seconds), capture, suicide and ko messages, pass-pass into marking, tapping to unmark, scoring, resign, undo, handicap, a whole random-vs-computer game on 5×5, and phone width with a touch tap. **Not tested on a real phone.** Check dragging to aim first.
- The computer plays a reasonable game on 9×9, is casual on 13×13 and weak on 19×19 (it only gets a few hundred practice games per move there). Its dead-stone guess can be wrong, especially for seki, so check the ✕ marks before pressing Done.
- Not included: Japanese territory scoring, seki handling, and online play. Komi defaults (7 on 9×9, 7.5 on larger, 0.5 with handicap) are common choices, not official rules.
