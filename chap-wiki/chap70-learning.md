[[_TOC_]]

# Chapter 70: Tafl (Viking chess)

> **Idea:** the Norse board game where the two sides are **not equal**. A king and his defenders sit in the middle; twice as many attackers surround them. The king wins by **escaping**; the attackers win by **capturing the king**. Four rule sets, from a quick 7×7 to the full Copenhagen 11×11.
> **Files:** one page, `chap70/index.html`. The first script is the **rules and the computer** (`tf...` functions, nothing that draws, loadable in Node). The second is the board, taps, sounds and game flow. Online play adds `worker/src/games/ch70.js`, made from the same rules by `tools/make_engine_kit.py`.
> **Before this:** Chapter 38 (a move packed into one integer, perft), Chapter 41 (flood fill, Zobrist hashing), Chapter 49 (alpha-beta with move ordering).

---

## 1. How to play

- **Every piece moves like a chess rook:** any distance in a straight line, never jumping.
- **Capture by sandwich:** move so that an enemy piece is caught between two of yours, in a straight line. Moving *into* a sandwich is safe.
- **Special squares:** the **throne** (centre) and, in corner games, the 4 **corners**. Only the king may stop on them. They count as "hostile", so they can be one side of a sandwich (the throne only when empty).
- **The king:** in the small games he is captured like any piece (two sides), except on or next to the throne, where he needs four. In the 11×11 games he always needs attackers on **all four sides**.
- **The four rule sets:**

| Rule set | Board | King escapes to | Extra rules |
|---|---|---|---|
| Brandubh | 7×7 | a corner | none, a quick game |
| Tablut | 9×9 | any edge square | the old Swedish game |
| Fetlar | 11×11 | a corner | king needs 4 attackers |
| Copenhagen | 11×11 | a corner | shieldwall, exit fort, encirclement, repetition loses for the defenders |

- **Other ways to end:** no legal moves loses. 200 moves in a row without a capture is a draw. The same position for the 3rd time is a draw (in Copenhagen the defenders lose).
- **Help on the board:** dots show where a piece can go, and a warning says when the king has an open line to an escape square.

## 2. How the rules are built

- **The board is one array.** `Int8Array(n × n)`, square = `row × n + col`. Pieces: 0 empty, 1 attacker, 2 defender, 3 king.
- **A move is one number:** `from × 256 + to`. Easy to list, compare, store and send online.
- **Geometry is built once per rule set** (`tfGeo`), then reused:
  - `nb[sq][d]` is the neighbour in each of 4 directions.
  - `ray[sq][d]` is the list of squares in that direction, so move generation is just "walk the ray until something blocks".
  - There are also small lookup arrays for corner, edge, throne and escape squares.
- **`tfMake` / `tfUnmake`:** play a move on the raw board and record what was captured, then put everything back exactly. The search tries millions of moves this way **without copying the board**.
- **One small function per rule:**
  - `tfAnvil`: can this square be the far side of a sandwich? A friendly piece (the king counts: he is armed), a corner, or the empty throne.
  - `tfKingTaken`: two-sided or four-sided, depending on the rule set and where the king stands.
  - `tfShield` (Copenhagen): a row of 2+ enemy pieces along the edge, closed at both ends, each with one of yours in front, is captured all at once. The king is never taken this way.
  - `tfFort` (Copenhagen): the king on the edge, able to move, inside a wall of defenders that can never be broken. It finds the king's region by flood fill, then removes every defender that two attackers could ever sandwich, until nothing changes. If the whole wall survives, it is a fort and the defenders win.
  - `tfEncircled` (Copenhagen): flood fill from every edge square that is not an attacker. If it never reaches a defender, they are all shut in and the attackers win.
- **`tfApply` checks the endings in a fixed order:** escape, king captured, fort, encirclement, no moves, quiet limit, length limit.

## 3. The computer player

- **Alpha-beta search** with iterative deepening, a time limit and a transposition table.

| Level | Time | Search depth | Noise |
|---|---|---|---|
| Easy | 0.2 s | 1 | big |
| Normal | 0.7 s | up to 3 | small |
| Hard | 1.5 s | up to 12 | tiny |

- **Zobrist hashing:** every (piece, square) has two random 32-bit numbers. A position's key is all of them XOR-ed together, updated move by move in two XORs, never recomputed from scratch. Two keys together make a mistaken match practically impossible.
- **Move ordering** makes alpha-beta fast. Try first:
  - the best move from the last search,
  - "killer" moves that cut off before,
  - king moves (escapes first),
  - attackers stepping next to the king,
  - moves that make a capture.
- **The score (from the defenders' view):**
  - defenders 150 each, attackers −100 each;
  - attackers closing in round the king;
  - escape squares the king can reach in one move (two open lines is almost a win);
  - "forks" (a square from which the king has two ways out);
  - king mobility, attackers next to the king;
  - distance to the nearest corner, and a penalty when attackers guard the 3 squares that close each corner.
- **Shortcuts:** if the king can walk out next move, the search stops and scores it as a win. Positions that would be the 3rd repeat are scored by the rule set (draw, or a loss for the defenders).
- **Check (run for this page):** Normal against Easy, alternating sides, 60 ms per move. Brandubh: Normal won 7 of 8. Copenhagen: Normal won 8 of 8.

## 4. Proving the rules: perft

- `tfPerft(s, d)` counts every possible game `d` moves deep. A bug in move generation almost always changes these numbers.
- From the start position (depths 1 / 2 / 3):

| Rule set | Depth 1 | Depth 2 | Depth 3 |
|---|---|---|---|
| Brandubh | 40 | 960 | 39,512 |
| Tablut | 80 | 4,400 | 353,200 |
| Fetlar | 116 | 6,788 | 806,344 |
| Copenhagen | 116 | 6,788 | 806,344 |

- Fetlar and Copenhagen have the same start, so they agree at low depth. Their differences (shieldwall, fort) only appear later in a game.
- Unlike chess, there are no widely published tafl perft tables, so these numbers prove **consistency** (a change that alters them is a change in the rules), not correctness against an outside source.

## 5. Online

- The server runs the **same rules file**, converted to a module, so it can refuse an illegal move.
- On the wire a move is its **position in the list of legal moves** (0, 1, 2 …). Both sides build that list with the same code, so they agree on what number 17 means.
- The repetition rule needs history, so the server state keeps a count of every position seen. After a reload, the server rebuilds the state by replaying the move list.
- Sides swap at every rematch.

## 6. Common mistakes

- **Letting pieces stop on the throne.** Only the king may. Other pieces may pass *over* it when it is empty.
- **Capturing when moving into a sandwich.** Only the piece that moved makes captures.
- **Forgetting the king is armed.** He can be one side of a sandwich.
- **Recomputing the hash from scratch at every node.** It works, but it is far slower than two XORs.

## 7. Exercises

1. Add **Ard Rí** (7×7, king captured on 4 sides) as a fifth rule set: one new entry in `TF_VARIANTS` and a perft check.
2. Show the computer's planned line (the principal variation) as faint arrows.
3. Add an "edge fort" rule to Fetlar as an option, and measure with self-play how much it helps the defenders.

## 8. Honest limits

- Not tested on a real phone. Check tapping on the 11×11 board first.
- Tafl rules differ between clubs and books. This follows common modern rules (Copenhagen and Fetlar as played online); some details, like the 200-move quiet limit, are house rules.
- Hard is strong for casual play, not for tournament players. The attackers' long-term blockade plans are hard for a short search.
