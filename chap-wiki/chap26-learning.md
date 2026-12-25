[[_TOC_]]

# Chapter 26: Klotski (華容道), a guided tour of the core code

> **How to read this:** each part says *what it does*, *the key lines*, *what you can change* and *what breaks if you do*.
> **Status:** version 8. Only the Klotski game is left (the Colour Blocks modes, shapes, gates and so on were taken out on request; a full copy is kept as `chapter26-colourblocks-full.zip`).
> **Files:** `projects/ch26/engine.js` (157 lines: rules, solver, puzzle maker), `game.js` (138 lines: the page), `body.html`, `game.css`, `meta.json`.

---

## 1. The whole thing in three ideas

- **Idea 1, the board:** a W x H grid with rectangular pieces. Piece 0 is the big red one (曹). Only piece 0 can leave, through a red gap in the wall.
- **Idea 2, a position is just numbers:** `x0, y0, x1, y1, ...` (one pair per piece). `255` means "this piece left". Undo, save and the solver all just copy these lists.
- **Idea 3, make puzzles backwards:** start from the *finished* board, find every position you can reach by sliding, then give the player one that is far away. It is solvable (every slide can be undone), and we know exactly how hard it is (the distance).

**Move = one slide of any length in a straight line.** (Not one cell at a time. That is why our "par" numbers are smaller than classic Klotski step counts.)

---

## 2. Part A: the data (what a puzzle looks like)

```js
P = { W: 4, H: 5,
      blocks: [ {c:0, w:2, h:2, x:2, y:0},    // piece 0: the big red one (c = 0)
                {c:-1, w:1, h:2, x:0, y:0},   // ordinary pieces have c = -1
                ... ],
      exits:  [ {c:0, side:'B', pos:0, len:2, line:4} ] }   // gap on the bottom wall, columns 0-1
pos = Uint8Array [x0,y0, x1,y1, ...]          // where every piece is right now
```
- `exits[0]`: `side` = which wall (T/B/L/R), `pos` = first cell along the wall, `len` = gap width in cells (must equal the big piece's width), `line` = the row/column of the cells touching the gap.
- **Change it:** make the big piece 2x1 or 3x2 (`tw`, `th` in `LEVELS`), add more exits (push more entries; `exitFor` already checks them all).
- **Careful:** the gap `len` must match the piece width, otherwise it can never leave.

---

## 3. Part B: the rules (3 small functions)

**`grid(P, pos)`** draws the board as a list of cells: `-1` empty, otherwise the piece number. Everything else asks this "who is standing here?" map.

**`room(P, g, pos, i, d)`** answers *"how many cells can piece i slide in direction d?"*
```js
for (;;) { nx = x + DX[d]*(k+1); ny = y + DY[d]*(k+1);
  if (outside the board) break;
  if (a cell at the FRONT of the piece is not -1) break;
  k++ }
```
- Only the front edge is checked because the rest of the piece is already free.
- **Change it (one-step Klotski):** stop the loop at `k = 1` (`if (k >= 1) break;`). Then every move is one cell like the classic game. Do the same in `solve` and `generate` (they call `room`), so everything stays consistent. Par numbers will go up a lot (classic Klotski is 81 steps).

**`exitFor(P, g, pos, i)`** answers *"can piece i leave right now?"*, three tests:
1. it is the big piece (`b.c === X.c`),
2. its width equals the gap and it is lined up (`x === X.pos`),
3. nothing is in the way until it touches the wall (`room(...) >= need`).

- **Change it:** let *any* piece leave (give each piece a colour and add more exits) to get back the "colour blocks" idea.

**`check(P, moves)`** replays a move list and checks every move with the same rules. It is only for testing (is the solver's answer legal?).

---

## 4. Part C: the "key" of a position (why the solver does not go in circles)

```js
gid = (k.c + 1) * 100 + k.w * 10 + k.h          // "what kind of piece": colour + size
a = a + mix(gid, position of this piece)         // add up over all pieces
```
- Two pieces with the **same size** are interchangeable, so swapping them gives the *same* position. The key *adds* the pieces up, so order does not matter. This makes the search many times smaller.
- **Change it:** if you make pieces different (names, colours), put that into `gid`, otherwise the solver will think two different positions are the same.
- Small risk: it is a hash, so two different positions *could* share a key. In practice it never showed up (all solutions were replayed and checked).

---

## 5. Part D: the solver (used for the Hint button and for "par")

**Breadth-first search.** Try every move; then every move after each of those; and so on, remembering what was seen. The first time the big piece can leave, that is the **shortest** answer.
```js
for (h = 0; h < states.length; h++) {            // states grows as we discover positions
  if (exitFor(...) >= 0) -> walk back through `parent` to list the moves, done
  for every piece i, direction d, slide length k: new position q; if not seen -> add it
}
```
- `cap` stops it if it explores too many positions (then "no hint found").
- Typical size: hint search explores about 700 positions (Easy), 9,000 (Medium), 20,000 (Hard), 15,000 (Expert).
- **Change it:** want a weaker hint? Return only the first move of a *longer* answer (e.g. use A* with a weight). Want "number of positions" shown to the player? `r.states` is already returned.
- The hint is recalculated from wherever you are now, so it still works after wrong moves.

---

## 6. Part E: the puzzle maker (where the difficulty comes from)

### E1. `pack()`: fill the board
- Put the big piece touching the gap.
- Walk over the cells left to right, top to bottom. At each empty cell, pick a random piece that fits: 1x1, 1x2, 2x1 (and sometimes 2x2).
- Leave exactly `empty` cells empty (default **2**, like the real game).
- **Knobs:** `empty` (fewer = tighter), `small` (more 1x1 pieces), `big` (chance of extra 2x2 pieces; makes it more jammed).

### E2. `generate()`: explore from the finished board
```js
goal = the packed board (big piece touching the gap)
BFS from goal: every position reachable by sliding, dist[k] = moves from the goal
pick a position whose distance is near the target  ->  that is the puzzle
solve() it again from there  ->  r.moves.length is the real par
```
- Because every slide can be undone, the puzzle can always be solved by going back to the goal. **That is the "always has a solution" guarantee.**
- `dist` tells us how hard it is *before* the player sees it. We aim near `max`.
- We try up to `tries` different boards and keep the one whose answer length is closest to the range `min..max`.

### E3. The knobs per level (`LEVELS`)
| Knob | What it does | Effect if raised |
|---|---|---|
| `W`, `H` | board size | bigger = more positions, longer generation |
| `empty` | empty cells | more empty = looser; **3 on 5x5 was tried: space explodes and the puzzle gets *easier*** |
| `min`, `max` | target answer length | raise both for harder puzzles (but capped by what the board allows) |
| `cap` | how many positions to explore | bigger finds deeper puzzles, slower |
| `tries` | boards to try | more = better pick, slower |
| `big`, `small` | piece mix | `big` = more jammed |

**Measured today (10 puzzles per level):**
| Level | Board | Best answer (moves) | Time to make |
|---|---|---|---|
| Easy | 4x4 | 18 to 28 (avg 22) | ~25 ms |
| Medium | 4x5 | 29 to 45 (avg 36) | ~0.3 s |
| Hard | 4x6 | 28 to 75 (avg 52) | ~0.6 s |
| Expert | 4x7 | 10 to 71 (avg 34) | ~2.4 s (up to 3.6 s) |

**Honest weakness:** Expert is *not* reliably harder than Hard (its average best answer is lower, and some are short). Reason: a tall 4-wide board with 2 empty cells often jams, so few positions are reachable and the far-away one is not that far. Ideas: more `tries` and keep the *deepest* (not the closest to `max`), use a 5-wide board with a smarter packing, or pick the starting position by `dist` only.

**Same puzzle every time:** the random numbers come from a seed made from the level and puzzle number (`rngOf(hash('klotski', level, number))`), so "Medium 7" is the same puzzle on every device.

---

## 7. Part F: the page (`game.js`)

| Part | What it does | Where to change |
|---|---|---|
| **Workers** | two background threads: one makes the puzzle you asked for, one makes the next in advance (`prefetch`) | if your device is slow, raise nothing here; lower `tries` |
| **`load()`** | gets puzzle n from the cache or the worker, restores a saved game | change the starting message |
| **Drag** (`pointerdown/move/up`, `limits`, `endDrag`) | first movement decides sideways/vertical; the piece snaps to whole cells; the big piece, lined up with the gap, leaves when pulled `need + 0.4` cells | the `0.4` is the "how far to pull to leave" feel |
| **`after()` / `win()`** | win when `pos[0] === 255`; stars: par or better = 3, within 30% = 2, else 1 | star thresholds in `win()` |
| **Undo** | a stack of old position lists | nothing to change, it just works |
| **Hint** | asks the solver; shows a dashed box where to move | text in `doHint()` |
| **Drawing** | `draw()`, `drawBlock()`, `exitRect()`; pieces are only visible on the board and in the corridor outside the gap (that is the "clip") | colours: `WOOD` and `RED` at the top |
| **Save** | board position + undo stack are saved in the browser after every move, so a reload continues | key `kevinhyhau.ch26.v8` (change it to reset everyone's progress) |

---

## 8. Quick "I want to change X" list

- **Harder:** raise `min`/`max`, set `empty: 2` (do not go to 3), pick bigger boards, use the "deepest, not closest" idea in E3.
- **Classic feel:** one-step moves (see Part B), classic 4x5 board with the big piece 2x2 (Medium already is).
- **Different big piece:** `tw`, `th` in `LEVELS`; the gap width follows automatically (`len`).
- **Several gaps / several big pieces:** add exits and give pieces colours; `exitFor` already handles colours; the solver needs `exitFor(... , 0)` changed to "any coloured piece" and the win test `pos[0] === 255` changed to "all coloured pieces left".
- **Give pieces nicer looks:** only `drawBlock()`.
- **Fixed hand-made puzzles:** build a `P` by hand and call `solve(P)`: if `ok`, it is solvable and `r.moves.length` is the par.

---

## 9. Testing notes (what I checked)

- Replayed the solver's answer with **real mouse drags** in a phone-size browser: Easy, Medium, Hard and Expert all win in exactly the par number of moves.
- `check()` confirms each answer obeys the rules; hints were tried from random wrong positions and always found a way.
- Resume after reload, undo and restart were tested earlier on the same page code.
- **Not tested:** a real phone and finger dragging.

## 10. History (why it looks like this)

The chapter started as "Colour Blocks" (many colours, gates, frozen blocks, one-way blocks, L/T shapes, double blocks). After testing, only the Klotski part was kept ("that part is good"). The big version is archived in `chapter26-colourblocks-full.zip`. One bug fixed on the way in the shared drag code: pulling the big piece *away* from its gap used to move it only one cell.
