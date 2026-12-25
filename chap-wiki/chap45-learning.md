[[_TOC_]]

# Chapter 45: 波子棋 Chinese Checkers, a guided tour of the core code

> **How to read this:** each part says *what it does*, *the key lines*, *what you can change* and *what breaks if you do*.
> **Idea:** a six-pointed star with 121 holes. Move every marble into the opposite point first. A marble steps to a neighbouring hole or **hops** over one marble and lands the same distance beyond (the traditional long hop), and hops can be chained. 2, 3, 4 or 6 players; 10 or 15 marbles each; play the computer or pass and play.
> **Files:** `projects/ch45/cc.js` (board, moves, computer player, no drawing), `game.js` (drawing, input, animation, game flow), `tools/rulecheck.js` (board and rule checks, computer-only games), `body.html` (includes the written rules), `game.css`, `meta.json`, `tools/icon45.py`, `pwa/`.

---

## 1. The five ideas

- **Idea 1, a hexagonal board as three numbers.** Each hole has cube coordinates `(x, y, z)` with `x + y + z = 0`. The star is the middle hexagon (`|x|,|y|,|z| <= 4`, 61 holes) plus six corner triangles of 10 holes. A neighbour is one of six fixed `(dx, dy, dz)` steps, so a neighbour table is built once, and "straight line in direction d" is just "keep taking neighbour d". Distance between two holes is `(|dx| + |dy| + |dz|) / 2`.
- **Idea 2, camps are just numbered corners.** The six tips are numbered clockwise from the bottom, so the camp opposite camp `c` is `(c + 3) mod 6`. Two players use camps 0 and 3, three use 0, 2, 4, four use 0, 1, 3, 4 and six use all. A camp with five rows (15 marbles) is the same test with a smaller threshold.
- **Idea 3, the long hop.** From a hole, look along one direction until the first marble, `m` holes away. The hop lands `m` holes beyond it. It is allowed only if every hole before the marble, every hole after it and the landing hole is empty and on the board. The "short" setting only accepts `m = 1`.
- **Idea 4, chains by breadth-first search.** `ccReach` starts with the steps, then explores hops from every hole it reaches, remembering the path to each hole. The moving marble is lifted off the board while searching so it doesn't block itself. The result is a map from every reachable hole to the list of holes to pass through, which is exactly what the animation and the dashed hover path need.
- **Idea 5, a greedy computer with a nudge.** `ccChoose` scores each move by how much closer the marble gets to the tip of the opposite point, with a bonus for entering the target, a penalty for leaving it, and a bonus for moving laggards. Hard also adds half of the best gain the same marbles could make on the next turn (so it sets up ladders). Easy adds large noise.

## 2. The screen

- Marbles are drawn with radial gradients (or flat). Tap a marble: small dots are steps, rings are hops (the end of a whole chain). Tap a ring to go. Dragging a marble to a ring works too. On a computer the mouse shows the dashed path.
- Pass and play turns the whole board so the player to move is at the bottom (a setting). Undo takes back your move and the computer replies.
- Hint shows the Hard computer's choice.

## 3. Things to check

- Tested by a bot: the board counts (121 holes, camps of 10 and 15, no overlap), steps, short and long hops, blocked paths, landing off the board, chains, the win test, computer-only games for 2, 3, 4 and 6 players (finishing in roughly 40 to 70 moves each, since long hops are fast), a full game through the screen, undo, the rotating board and phone width. **Not tested on a real phone.** Check tapping the small rings on the star's tips.
- Winning needs all marbles in the opposite point. If a slow rival never leaves a marble in your target, you cannot fill it; the game then simply doesn't end for you (the computer always advances, so it only matters in pass and play).
- The computer is a greedy player, not a strong one.
