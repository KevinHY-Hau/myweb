[[_TOC_]]

# Chapter 9: River & Palace (Chinese chess with its own engine, 350+ puzzles, endgames and a puzzle maker)

> **Who this is for:** a junior developer who knows basic HTML, CSS and JavaScript and wants to understand *why* this game is built the way it is.
> **How to read it:** each section starts with the idea in plain words, then shows the real code from `chapter9.html`, then lists the mistakes I would expect you to make.
> **Status:** built and delivered. One file, about 195 KB. The engine is about 25 KB, the puzzle data about 100 KB, the UI about 35 KB.
> **Prerequisite:** [Chapter 5](chap5-learning) explains negamax, alpha-beta, Zobrist hashing, transposition tables and Web Workers. This chapter builds the same kind of engine for a **different game**, so I only explain what is *different*. Read Chapter 5 first.
> **Note:** the delivered file is minified. The snippets use readable names; the logic is the same.

---

## 1. The big picture

### 1.1 What we built

Xiangqi (Chinese chess) on a 9 x 10 board. Pieces: General (K), Advisor (A), Elephant (B), Horse (N), Chariot (R), Cannon (C), Soldier (P). You can:

- **Play** the computer at 6 levels (Beginner → Master),
- **Solve puzzles** in 5 "mate in N" sets plus 126 classic ancient problems (古譜),
- **Practise endgames**: 97 positions where you must win in N moves, or hold a draw,
- **Make a new puzzle** (the engine invents a position and proves it has a unique mate),
- get **hints**, **take back**, see move notation in Chinese style (e.g. 炮二平五).

| Item | Detail |
|---|---|
| Page | `chapter9.html`, one file, three scripts |
| Board model | 90-element `Int8Array`, 10 rows x 9 columns |
| Pieces | Signed numbers: red positive, black negative |
| Engine | Negamax + alpha-beta, TT, killer/history, PVS, quiescence, null-window re-search |
| Special engine modes | **Exact mate search** (`mateSearch`) for puzzles, `defend` for the best defence |
| Puzzle data | JSON inside a `<script type="application/json" id="puzdata">` |
| Rendering | SVG: static board + pieces + overlay layers |
| Runs where | In a Web Worker, with a fallback to the page |

### 1.2 Why these choices

| Decision | Why | What you give up |
|---|---|---|
| **Write a second engine instead of re-using Chapter 5's** | Different board, different pieces, different rules (cannon, palace, river, flying general). Reusing would force hacks | More code |
| **Signed piece numbers** | `piece > 0` = red; `-piece` = black. Colour tests are cheap, and `side` is `1` or `-1`, so `-side` flips turn | Need `Math.abs` for type |
| **Precomputed move tables** | The board never changes shape. Compute "where can a horse on square 37 go" once, at start | Memory for tables (small) |
| **Exact mate search for puzzles** | "Mate in 3" must be *proved*, not just "looks good". A normal engine can be fooled by a pretty-but-wrong move | Slower than a normal search |
| **Puzzle checking by asking the engine** | Many puzzles have several correct first moves. Compare against a stored list only for move 1; after that, ask the engine whether your move still forces mate | The worker has to be responsive |
| **SVG for the board** | Crisp at any size, easy to give each piece an element | More DOM than a canvas |
| **Worker + local fallback** | If workers are blocked, the game still works (just on the page, with lower limits) | Two code paths (see 5.4) |

---

## 2. How the pieces fit

::: mermaid
flowchart TD
  U[User moves a piece] --> UM[userMove]
  UM -->|mode puzzle| PM[puzzleMove]
  UM -->|mode play/endgame| AM[applyMove] --> AF[afterMove]
  PM -->|first move: compare w list| OK
  PM -->|later: ask worker 'mate' k| OK{forces mate?}
  OK -- no --> BAD[mistake + message]
  OK -- yes --> RP[Black replies: stored solution or worker 'defend']
  AF --> ST[pos.status: mate, stalemate, repetition, 60-move, material]
  AF --> ET[engineTurn -> worker 'best']
  W[(Worker: XQ.Engine)] --- PM
  W --- ET
:::

Three layers again, exactly like Chapter 5:

1. `XQ` engine (script 1). No DOM, no globals except `XQ`. Can run in a worker.
2. Puzzle data (script 2). Just JSON.
3. UI (script 3). Board SVG, modes, settings.

---

## 3. The board and the rules

### 3.1 90 squares

```js
P = sq => (sq / 9) | 0     // row 0..9   (0 = top = Black's back rank)
S = sq => sq % 9           // column 0..8
```

Square `sq = row*9 + col`. No "0x88" trick this time: the board is not square (9 x 10), and move tables make off-board checks unnecessary (see 3.2).

Pieces: `K=1, A=2, B=3, N=4, R=5, C=6, P=7`. Red uses `+`, black uses `-`.

FEN-like strings are read by `Pos.fromFEN("rnbakabnr/9/1c5c1/... w")`. Uppercase = red. `H` and `E` are accepted as aliases for horse and elephant.

### 3.2 Move tables built once

This is the main speed-up. At start-up a loop over all 90 squares builds lists of destinations:

| Table | Content |
|---|---|
| `X[side][sq]` | General steps that stay inside the 3x3 palace |
| `G[side][sq]` | Advisor diagonal steps inside the palace |
| `J[side][sq]` | Elephant moves: `[destination, eyeSquare]`, never crossing the river |
| `W[sq]` | Horse moves: `[destination, legSquare]` |
| `Y[sq]` | The **reverse** of the horse: from where could a horse attack this square, and which leg would block it |
| `z[sq]` | Four rays (up/down/left/right) as lists of squares, for chariot and cannon |

Examples of the rules these capture:

- **General/advisor stay in the palace**: the helper `$(row, col, side)` is true only for columns 3-5 and rows 0-2 (black) or 7-9 (red).
- **Elephant cannot cross the river**: `h(row)` accepts only the player's own half (`row >= 5` for red). The "eye" is the midpoint; if a piece sits there the elephant is blocked ("塞象眼").
- **Horse leg** (蹩馬腿): moving 2 steps then 1; the square directly in the first direction is the leg and must be empty.

```js
const leg = Math.abs(dy) === 2 ? (row + dy/2) * 9 + col : row * 9 + col + dx/2;
W[sq].push([dest, leg]);
```

At move time: `if (!board[leg]) addMove(dest)`. No bounds check, no geometry. The table did it already. **Moving work from "every move" to "once at start" is a classic senior trick.**

### 3.3 Generating moves

`gen(buffer, capturesOnly)` writes moves into a reusable `Int32Array` and returns the count. A move is one integer: `from | (to << 7)`.

Chariot (R) and cannon (C) both walk the four rays in `z[sq]`:

```js
// chariot: walk until blocked; capture the first enemy piece
for (; d < len; d++) { const m = ray[d], p = b[m]; if (!p) quiet(m); else { if (enemy(p)) capture(m); break; } }
```

```js
// cannon: slide over empty squares (quiet moves); skip the first piece (the "screen");
// then continue to the next piece. If it is an enemy, that is a capture.
for (; d < len && !b[ray[d]]; d++) quiet(ray[d]);
for (d++; d < len && !b[ray[d]]; ) d++;
if (d < len && enemy(b[ray[d]])) capture(ray[d]);
```

That is the cannon rule in 3 lines: **moves like a chariot, captures by jumping exactly one piece**.

Soldier: forward always; sideways only after crossing the river (`row <= 4` for red). Moves **never** go backwards.

Moves are "pseudo-legal"; `legal(move)` makes the move and checks whether your own general is attacked, then undoes. Same pattern as Chapter 5.

### 3.4 Check, and the "flying general" rule

Two Xiangqi-specific rules matter:

1. **Generals may not face each other** on an open file.

```js
kingsFacing() {
  if (col(redKing) !== col(blackKing)) return false;
  for (let i = blackKing + 9; i < redKing; i += 9) if (board[i]) return false;
  return true;
}
inCheck(side) { return this.kingsFacing() ? true : this.attacked(kingSquare, -side); }
```

If the generals face each other with nothing between, the side that just moved illegally exposed it. We treat it as "in check", so the legal-move filter removes those moves automatically. No special case in move generation.

2. **Attacked squares.** `attacked(sq, bySide)` looks outward:
   - along the 4 rays: first piece hit is an enemy chariot → attacked; or skip one piece (the screen) and hit an enemy cannon → attacked,
   - through the reverse-horse table: enemy horse there and its leg empty,
   - soldier: an enemy soldier directly in front, or beside it once across the river.

The general itself is covered by the "flying general" test.

### 3.5 `make` and `unmake` with an incremental score

Like Chapter 5, we keep a Zobrist hash (`h1`, `h2`) updated by XOR. New: we also keep a running **material + position score** `ev`, updated on each move.

```js
this.ev += piece > 0 ? E[piece][to] - E[piece][from] : -(E[-piece][89 - to] - E[-piece][89 - from]);
if (captured) this.ev -= value(captured) + positionBonus(captured at to);
```

Black's position table is the red table **mirrored** (`89 - sq`), so one set of tables serves both sides. `evalPos` then returns `ev` from the side-to-move's point of view (+8 for having the move).

So **evaluation costs nothing at the leaves**: it is already computed. This is called *incremental evaluation*. The trade-off: the evaluation is simple (material + piece-square tables, built by formula), no mobility or king safety. That is fine for puzzles, where search depth beats a clever score.

Piece values: Soldier 100, Advisor 200, Elephant 200, Horse 420, Cannon 450, Chariot 920 (the General is 0, since it can't be captured in a legal game).

Tables are built by short formulas. For example the soldier gets a big bonus after crossing the river (`h = [150,160,130,110,100,0,...]` by row) and a small bonus for being near the centre file.

### 3.6 Game status, repetition and "perpetual check"

`status()` returns `{over, result, why}`:

| Case | Result |
|---|---|
| No legal moves | The side to move **loses** (in xiangqi, stalemate is a loss too: `why: checkmate / stalemate`) |
| Repetition (3 times) | Look at who was giving checks (see below) |
| `clock >= 120` | Draw by the 60-move rule (120 half-moves without capture) |
| No mating material | Draw: no chariot/cannon/horse/soldier on the board |

**Repetition is not a simple draw in xiangqi.** If one side repeated the position by giving check every move (*perpetual check*), that side loses. So every entry in the history stores `{h1, h2, chk, cap}`: hash, "was the mover in check after this", and "was it a capture". `repetition()` walks back through the positions, and checks which side's moves were *all* checks:

```js
return redAllChecks && !blackAllChecks ? {result:"black", why:"perpetual check by Red"}
     : blackAllChecks && !redAllChecks ? {result:"red",   why:"perpetual check by Black"}
     : {result:"draw", why:"repetition"};
```

It only looks back as far as `clock` (the last capture) because a capture changes the position forever.

### 3.7 Chinese move notation

`notation(pos, move, simplified)` produces text like **炮二平五** (Cannon, file 2, moves horizontally to file 5). The rules:

1. Piece name (red pieces use traditional characters 帥仕相傌俥炮兵; black uses 將士象馬車砲卒, or simplified forms).
2. The **file number** counted from each player's own right. Red uses Chinese numerals (一…九), black uses full-width digits (１…９). Red's files count right-to-left from red's view, hence `rt[8 - col]`.
3. Direction: 進 forward, 退 backward, 平 sideways. (Simplified: 进 / 退 / 平.)
4. Target: for pieces that move in a line (chariot, cannon, soldier, general) the *distance*; for diagonal movers (horse, advisor, elephant) the *destination file*; for sideways moves the destination file.
5. **Disambiguation**: if two identical pieces stand on the same file, use 前 / 后 (front/back) instead of the file, or 中 (middle) if three.

It's a good exercise in turning rules into code, and it matters for UX: Chinese players read moves in this notation.

---

## 4. The search

All of these you met in Chapter 5. Here are the differences.

### 4.1 What is the same

Negamax, alpha-beta, iterative deepening, transposition table (`k1,k2,tm,ts,td,tf` arrays of 2^20 entries), killer moves (2 per ply), history heuristic, PVS (null-window re-search for later moves), late-move reduction (`!capture && depth>=3 && index>=4 && !inCheck → depth-1`), check extension, quiescence search with stand-pat.

### 4.2 Differences worth studying

**Mate scores** use `3e4 - ply` just like chess.

**Repetition inside the search.** The engine keeps a `line` array of `{h1,h2,chk}` entries for all positions from the start of the game through the current search path. If the current hash equals an earlier one in the same line, `repValue()` returns:

- `+MATE - ply` if the *opponent* was the one checking continuously (they lose),
- `-MATE + ply` if we were,
- `0` otherwise.

So the engine knows that giving perpetual check **loses**, and will avoid it, and will use it against you if you do it. Without that rule the engine would happily "draw" positions it should lose.

**Move ordering** is simpler: the hash move first (`1e7`), captures by "most valuable victim minus least valuable attacker" (`1e6 + victim*10 - attacker/10`), killers (`9e5`, `8e5`), then history. There is no SEE. Insertion sort is used since lists are short (a position has about 40 moves).

**Noise for weaker levels.** `go()` can add randomness:

```js
if (opts.noise && scores.size > 1) {
  const best = max score;
  const candidates = moves whose score is within `noise` of the best;
  if (candidates.length > 1 && |best| < 29500) pick one at random;
}
```

So "Beginner" (`noise: 220`) picks randomly among all moves within 2.2 soldiers of the best; "Strong" (`noise: 0`) always picks the best. **Difficulty levels = depth + time + noise.** The first 8 moves always have at least `noise: 14`, so games do not repeat the same opening.

```js
const LEVELS = [
  {n:"Beginner", depth:1,  ms:80,   noise:220},
  {n:"Casual",   depth:2,  ms:120,  noise:110},
  {n:"Club",     depth:4,  ms:400,  noise:30},
  {n:"Strong",   depth:9,  ms:1200, noise:0},
  {n:"Expert",   depth:14, ms:3000, noise:0},
  {n:"Master",   depth:30, ms:7000, noise:0}
];
```

**Avoiding a losing repetition at the root.** After choosing a move, `go()` tests whether playing it would trigger a perpetual-check loss, and if so picks the best alternative that doesn't. A small "look before you step" safety net.

### 4.3 The exact mate search (the heart of the puzzles)

A normal search answers "which move is best?". A puzzle asks "does this move **force mate in exactly N**?" These are different questions. The engine has a special switch, `exact = true`:

```js
mateSearch(pos, k) {
  this.exact = true;
  const depth = 2*k - 1;                        // k moves for us = 2k-1 plies
  for each legal move m:
      make(m)
      v = -search(pos, depth - 1, -30001, 30001, 1)
      unmake
      if (v >= 3e4 - depth) record {move: m, mate: ceil((3e4 - v)/2)}
  return all moves that mate within k
}
```

What `exact` changes in `search`:

- No quiescence at depth 0. Instead: "if the side to move has no legal moves it is mated, else 0". We want **proof**, not guesses.
- No check extension (it would blow up the depth), no late-move reductions, no null-window shortcuts. Every line is searched fully.
- **Move order**: moves that give check are tried first (`sort(giveCheck desc)`) because in a mating attack almost everything is a check.

Because mate in N needs just N of *our* moves (and opponent's replies are all searched), the tree is smaller than it looks and the result is a **proof**.

`mateIn(pos, maxK)` tries `k = 1, 2, 3...` and returns the first `k` that has any mating move. `defend(pos, k)` finds the opponent's *best defence*: for each reply, how long until we mate? It chooses the reply that lasts longest (mate not found counts as 99). That is exactly what a real defender does, and it makes puzzle opponents behave sensibly.

---

## 5. The page

### 5.1 The Worker with a glue script

The engine is stored in `<script id="engsrc" type="text/plain">`. The UI creates the worker from a Blob: `engineText + GLUE`. `GLUE` is a small message handler that turns requests into engine calls:

| Message `t` | Does |
|---|---|
| `ping` | Reply, so the page knows the worker is alive |
| `best` | `eng.go(pos, {ms, depth, noise, onDepth})` and stream progress |
| `mate` | `eng.mateSearch(pos, k)` → list of mating moves |
| `defend` | `eng.defend(pos, k)` → best defence |
| `line` | Build a full solution line: our best mating move, best defence, repeat |
| `gen` | Generate a new puzzle |

Every request has an `id`; replies carry the same `id` (the request-id idea from Chapter 5). `rpc(msg)` wraps this in a Promise.

The position is always sent as `startFen + list of moves`, so the worker replays the game and has the repetition history.

### 5.2 Worker fallback

If `new Worker` throws or does not answer a ping within 5 seconds, `failWorker()` sets `localMode = true`. From then on `runLocal(msg)` runs the same GLUE code **on the page** (with limits: `ms` capped at 8 s for generation, `depth` capped at 12) after a small `setTimeout` so the UI can paint first. Pending requests are re-issued in local mode.

A senior rule: **a game should not need a feature that some browsers block**. Provide a degraded path.

`cancelAll()` rejects all pending requests and *terminates and restarts* the worker. It is the only way to stop a busy search. Rejected promises throw `Error("cancelled")`, which callers treat as "ignore".

### 5.3 Game object `G`

```js
G = { id, mode: "play"|"puzzle"|"endgame", startFen, pos, moves, notes, last, sel, targets, hint,
      over, busy, human, puzzle, k, lim, hintLvl, mistakes, result };
```

Every new game increments `gid`. Async code checks `if (G.id !== myId) return;` after every `await`. This is the **stale-callback guard** (the `token` of Chapter 5).

`busy` means "the engine is thinking, don't let the user move". `human` is `1` (red) or `-1` (black). In endgame mode, `lim` is the move limit.

### 5.4 Puzzle flow (`puzzleMove`)

1. User moves. Convert to a string like `h2e2`.
2. **First move:** compare to `puzzle.w` (the list of accepted first moves, stored in data). Instant.
3. **Later moves:** ask the worker `{t:"mate", fen, k: G.k}`. Correct if your move is in the returned list.
4. Wrong → count a mistake, flash the square, tell the player why: "That move does not force mate in K".
5. Right → apply it; decrement `k`; if the opponent has no moves → solved.
6. Otherwise Black replies: use the stored solution line if still on it (`G.follow` and `puzzle.sol[...]`), else ask the worker for `defend`. Update `k` with the real remaining distance (the defender might delay).

Why not store full solutions only? Because Black can choose different defences; the player may also find a *different, faster* mate. Proving by search is more robust than comparing to a file.

### 5.5 Endgame practice

Endgame entries: `{fen, type: "win"|"draw", lim, side, name, hint}`.

- `win`: you must checkmate before `lim` half-moves.
- `draw`: you play Black and must survive `lim` half-moves ("hold on").

`afterMove` checks the move limit. The computer always plays at `{depth:30, ms:900, noise:0}` in this mode: a strong opponent makes the exercise meaningful.

### 5.6 The puzzle maker (`generate`)

"Make a fresh puzzle" invents a position and *proves* it is a good puzzle. This is a **generate and test** loop:

```text
repeat until time runs out (25 s):
    place the two generals randomly inside their palaces
    add 2-4 random attacking pieces (red) and 1-4 random defenders (black),
        each placed on legal-looking squares for that piece type
    reject if: generals face, either side already in check, red has < 8 moves,
               black has no moves
    ask the engine: mateIn(position, 3, 3 s)
    accept if: the mate is exactly 2 or 3 moves long AND there is exactly ONE mating first move
```

"Exactly one mating first move" is what makes it a *puzzle*, not a free-for-all. Random positions usually fail, so the loop tries thousands. A seeded random generator (`xorshift`) makes it testable.

This is the most "senior" idea in the chapter: **when making content is hard, let the computer make candidates and let a solver check them.**

### 5.7 Board rendering (SVG)

Layers inside one SVG (`viewBox` 608 x 688, squares 64 px, margin 46 px):

1. **Static**: background, grid lines, palace diagonals, river text (楚河 漢界), star marks, coordinate letters. Drawn once per theme.
2. **Pieces**: one `<g>` per piece, positioned with `transform: translate(x,y)`; moves animate through a CSS transition on `transform`.
3. **Overlay**: selected square, dots for legal targets, last-move marks, check warning, hint arrow. Rebuilt on each change.

`xy(sq)` converts a square to pixels, taking `flipped` into account (rotate 180°: `row → 9-row`, `col → 8-col`). `sqAt(x, y)` is the inverse: round to the nearest grid intersection and accept only if the click was within 0.62 of a square of that point, because xiangqi pieces sit on **intersections**, not inside cells.

Piece looks: classic disc (gradient and ring), flat, thin ring; characters in a Kai/Song font stack with fallbacks (important: CJK fonts differ by device).

### 5.8 Settings and progress

Same pattern as before (`DEF`, `SCHEMA`, `buildPanel`). Notable: `level` (1-6), `notation`/`nsimp` (show Chinese move text, simplified or traditional), `autoflip` (turn the board when you play Black), `cnHint` (show the Chinese hint text), `evalTxt` (show depth and score while thinking). Progress: `prog.solved[id]`, `streak`, `best` in `ch9.prog.v1`.

---

## 6. Common mistakes

| Mistake | What goes wrong | Where we avoid it |
|---|---|---|
| Treating stalemate as a draw | Wrong result: in xiangqi it's a loss | `status()` |
| Forgetting the flying-general rule | Illegal positions appear | `kingsFacing()` inside `inCheck` |
| Counting repetition as a simple draw | Perpetual check never punished | `chk` flag in history (3.6) |
| Computing move geometry at move time | Slow | Precomputed tables (3.2) |
| Puzzle check against a stored list only | Valid alternatives marked wrong | Ask `mateSearch` (5.4) |
| A normal search to verify mate | Might "see" a mate that is not forced | `exact` mode (4.3) |
| Letting the user move during engine thinking | Board corruption | `busy` flag + `G.id` guard |
| Reusing a killed worker | Calls silently never answer | `cancelAll()` restarts it |
| Not capping local fallback time | UI freezes for 20 s | `ms`/`depth` caps in `runLocal` |
| Fonts missing for 帥/炮 | Boxes instead of characters | Long font stack |

---

## 7. Exercises

1. **Easy:** Make the Beginner level pick from within 3 soldiers (`noise: 300`). Play it.
2. **Easy:** Add a new board theme in `THEMES`.
3. **Medium:** Add a puzzle to the data: `{id, ch:"mate1", mate:1, fen, w:[...], sol:[...]}`. How would you find `w` automatically? (Hint: run `mateSearch`.)
4. **Medium:** Show the engine's suggested move arrow for 2 seconds when the user presses H twice.
5. **Medium:** In `notation`, add a `+`/`-` style (e.g. `C2=5`) used by Western websites.
6. **Hard:** Add a simple opening book (first 6 moves) as a map from FEN to a few good moves.
7. **Hard:** Add a "chase" rule (a perpetual *chase* of a piece other than check is also forbidden in real xiangqi). Why is that difficult?

---

## 8. Glossary

| Term | Meaning |
|---|---|
| **Xiangqi** | Chinese chess |
| **Palace** | The 3x3 area each general and advisor must stay in |
| **River** | The gap between the halves; elephants cannot cross it; soldiers gain sideways moves after it |
| **Flying general** | The rule that generals may not face each other with no piece between |
| **Screen (炮架)** | The piece a cannon jumps over to capture |
| **Horse leg (蹩腿)** | The adjacent square that must be empty for the horse to move |
| **Perpetual check** | Repeating the position by checking every move; forbidden in xiangqi |
| **Incremental evaluation** | Updating the score in `make`/`unmake` rather than recomputing |
| **Exact search** | A search that proves a result instead of estimating |
| **Generate and test** | Create candidates randomly, keep those that pass a checker |

---

## 9. Ideas for later

- Opening book and a "learn the opening" mode.
- Replay of famous games with the notation panel.
- Online play using the Chapter 1 backend ideas for storing games.
- Tablebase-like endgame hints using the exact search.
