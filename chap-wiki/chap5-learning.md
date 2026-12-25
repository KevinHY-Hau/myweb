[[_TOC_]]

# Chapter 5: Chess Puzzles (a chess engine written from scratch, plus a puzzle trainer on top)

> **Who this is for:** a junior developer who knows basic HTML, CSS and JavaScript and wants to understand *why* this game is built the way it is.
> **How to read it:** each section starts with the idea in plain words, then shows the real code from `chapter5.html`, then lists the mistakes I would expect you to make.
> **Status:** built and delivered. One file, about 270 KB. Most of that size is a bundled Parquet reader (about 170 KB). The chess engine itself is only about 35 KB.
> **Prerequisite:** [Chapter 2](chap2-learning) explains the settings panel, saving and sound. Read it first, because this page re-uses the same ideas with a bigger schema.

---

## 1. The big picture

### 1.1 What we built

A chess puzzle trainer. It loads about 1,500 real puzzles from a Parquet file on GitHub (the Lichess puzzle database), shows you a position, and you must find the winning move. It also has a real chess engine that can:

- check every move you make,
- give you a hint,
- analyse the position with an evaluation bar,
- let you "play on" against it,
- answer a draw offer.

| Item | Detail |
|---|---|
| Page | `chapter5.html`, one file |
| Board | 0x88 board array (explained in 3.1) |
| Engine | Written from scratch: legal moves, SAN/UCI, draw rules, search, evaluation |
| Search | Alpha-beta with a lot of the standard tricks (table in 4.2) |
| Runs where | In a **Web Worker** (a background thread) so the page never freezes |
| Data | Parquet file fetched from GitHub, decoded in the browser |
| Player rating | Elo-style, saved in `localStorage` |
| Settings | About 35 options in a schema-driven panel (same idea as Chapter 2) |

### 1.2 Why these choices

| Decision | Why | What you give up |
|---|---|---|
| **Write our own engine** | No library to download, no licence, and I can explain every line | It is weaker than Stockfish. Fine for puzzles |
| **0x88 board** | Off-board checks become one cheap bit test | Looks strange to beginners |
| **Moves packed into one integer** | Fast, no objects created in the hot loop | Need helper functions to read them |
| **Run the engine in a Web Worker** | Thinking for 1.5 s must not freeze the buttons | The worker needs the engine code as text |
| **Engine source stored in a `<script type="text/plain">`** | The same text runs on the page *and* inside the worker (via a Blob) | A bit of a trick; see 5.3 |
| **Parquet, not JSON** | The file is tiny and typed. 1,500 puzzles download fast | Needs a ~170 KB reader library |
| **Accept "any move that gives mate"** | Many puzzles have several mating moves. Only matching the file would be unfair | One extra `make`/`undo` per wrong move |
| **Settings as a schema** | Add an option by adding one line | Data-driven UI is harder to read than hand-written HTML |

---

## 2. How the pieces fit

::: mermaid
flowchart TD
  A[Page loads] --> B[autoLoad: fetch Parquet from GitHub]
  B --> C[loadParquetBuffer: decode columns]
  C --> D[setData: store arrays + count themes]
  D --> E[applyFilter: rating / theme / skip solved]
  E --> F[nextPuzzle -> startPuzzle]
  F --> G[Opponent plays first move]
  G --> H{Player moves}
  H -- matches file or gives mate --> I[Correct: opponent replies]
  H -- wrong --> J[onWrong: shake, lose rating]
  I --> K{Moves left?}
  K -- no --> L[finishPuzzle: update rating, save stats]
  K -- yes --> H
  L --> M[Analyse / Play on / Next]
  M --> W[(Web Worker running ChessEngine.search)]
:::

The page has three layers. Keep this picture in your head:

1. **Engine** (`ChessEngine`): knows the rules of chess and how to think. Knows nothing about the screen.
2. **Puzzle logic**: loads data, picks puzzles, checks your answers, keeps your score.
3. **UI**: draws the board, handles clicks and drags, builds the settings panel.

A senior rule: **the engine must never touch the DOM**. That is exactly why it can run inside a Worker, which has no `document` at all.

---

## 3. The chess engine: board and moves

### 3.1 The 0x88 board

Idea: instead of an 8x8 grid, use a 16-wide by 8-tall array of 128 numbers. A square is `rank*16 + file`. The "extra" 8 columns on the right are off-board.

Why? Because of one trick: **a square is off the board exactly when `square & 0x88` is non-zero**. That is a single cheap check, instead of four `if` statements (`x<0 || x>7 || y<0 || y>7`).

```js
const KN = [33,31,18,14,-33,-31,-18,-14], BD = [17,15,-17,-15], RD = [16,-16,1,-1], KD = [17,15,-17,-15,16,-16,1,-1];
```

Those are the "step" numbers. A knight move of "up two, right one" is `+2*16 + 1 = 33`. A rook step up is `+16`. A bishop step up-right is `+17`.

Piece numbers: pawn=1, knight=2, bishop=3, rook=4, queen=5, king=6. Black adds 8 (so a black pawn is 9). That means:

- `p & 7` = type,
- `p & 8` = colour.

```js
const P = 1, N = 2, B = 3, R = 4, Q = 5, K = 6;
const WHITE = 0, BLACK = 8;
```

**Mistake to avoid:** mixing up index maths. `s += 7` in the loops below skips the 8 off-board columns:

```js
for (let from=0; from<128; from++){
  if (from & 0x88){ from += 7; continue; }
```

If `from` lands on an off-board square (like 8), it jumps by 7 and the loop's `from++` takes it to 16, the start of the next rank.

### 3.2 A move is one integer

A move needs: from-square, to-square, promotion piece, and some flags. Instead of an object, pack them into bits of one 32-bit integer:

```js
const mFrom = m => m & 127, mTo = m => (m >> 7) & 127, mPromo = m => (m >> 14) & 7, mFlags = m => (m >> 17) & 15;
const mk = (f, t, promo, flags) => f | (t << 7) | (promo << 14) | (flags << 17);
const F_CAP = 1, F_EP = 2, F_CASTLE = 4, F_DBL = 8;
```

Think of it as a row of boxes: 7 bits for from, 7 bits for to, 3 bits for promotion, 4 bits for flags. `mk` fills the boxes, the `mFrom`... functions read them back.

Why bother? The search looks at **millions** of moves. Creating an object for each would flood the garbage collector. An integer costs nothing.

Flags tell us what is special: a capture, en passant, castling, or a pawn's double step.

### 3.3 The `Position` class

It holds everything needed to describe a game state:

| Field | Meaning |
|---|---|
| `b` | the 128-square board (`Int8Array`) |
| `side` | whose turn: 0 white, 8 black |
| `castle` | 4 bits: K, Q, k, q rights |
| `ep` | en passant target square, or -1 |
| `half` | half-move clock (for the 50-move rule) |
| `full` | move number |
| `kingSq` | where each king is (so check tests are fast) |
| `hLo`, `hHi` | the position's hash (3.6) |
| `uMove`, `uCap`, ... | the undo history |

`load(fen)` reads a FEN string like `rnbqkbnr/pppppppp/8/... w KQkq - 0 1`. Digits mean empty squares; letters are pieces; lower case is black.

One subtle line:

```js
this.ep = ep >= 0 && this.epCapturable(ep, this.side) ? ep : -1;
```

An en passant square only counts if a pawn can *really* capture there. Otherwise two positions that are identical for play would get different hashes, and the engine would not see a repetition. A senior habit: **normalise your state so equal positions are equal.**

### 3.4 Is this square attacked?

`attacked(sq, by)` answers "can colour `by` capture on `sq`?" It looks **outward from the square**, not from the pieces:

1. Pawns: look at the two diagonal squares from which an enemy pawn would hit us.
2. Knights: try the 8 knight jumps and see if an enemy knight is there.
3. King: try 8 neighbours.
4. Bishops/queens: walk along each diagonal until you hit something. If it is an enemy bishop or queen, we are attacked.
5. Rooks/queens: same on ranks and files.

```js
for (let i=0;i<4;i++){ const d = BD[i]; let s = sq + d;
  while (!(s & 0x88)){ const p = b[s]; if (p){ if (p === (B|by) || p === (Q|by)) return true; break; } s += d; } }
```

`inCheck()` is just `attacked(myKing, theirColour)`. Notice we get "is the king in check" with no special code.

### 3.5 Generating moves

`gen(buf, off, capsOnly)` writes **pseudo-legal** moves into a reusable buffer and returns how many.

*Pseudo-legal* = follows the piece's movement rules but may leave your own king in check. We filter that in `legal()`:

```js
legal(capsOnly){
  const ps = this.pseudo(capsOnly), out = [], us = this.side;
  for (const m of ps){ this.make(m); if (!this.attacked(this.kingSq[us ? 1 : 0], us ^ 8)) out.push(m); this.undo(); }
  return out;
}
```

"Try every move, see if my king is attacked, undo." Simple and hard to get wrong. That is the right choice for the UI side, where speed does not matter. (The search does the same check inline for speed.)

Interesting parts of `gen`:

- **Pawns**: direction depends on colour (`us ? -16 : 16`). One step if empty. Two steps from the start rank if both squares are empty (flagged `F_DBL`). Diagonal captures. En passant is a capture on the `ep` square. Promotion generates 4 moves (Q, R, B, N).
- **Knights and kings**: loop over the 8 jump offsets.
- **Sliders** (bishop, rook, queen): walk each direction until blocked. Stop *after* a capture.
- **Castling**: all of these must be true: you still have the right, the king is on e1/e8, the squares between are empty, the rook is there, the king is not in check, and the squares it crosses are not attacked.
- `capsOnly` is a switch used by quiescence search (4.3). It skips quiet moves.

### 3.6 `make` and `undo`

`make(m)` updates the board **in place** and saves what it needs to reverse it into arrays indexed by `ply` (half-move depth):

```js
this.uMove.push(m); this.uCap[sp] = cap; this.uCast[sp] = this.castle; this.uEp[sp] = this.ep; this.uHalf[sp] = this.half; this.uLo[sp] = this.hLo; ...
```

Special cases handled inside:

- en passant removes a pawn that is *not* on the destination square,
- castling also moves the rook,
- promotion swaps the pawn for the chosen piece,
- `CMASK` removes castling rights when a king or rook moves or a rook is captured:

```js
this.castle &= CMASK[from] & CMASK[to];
```

`undo()` reverses everything. **Why not copy the board each time?** Copying 128 bytes millions of times is slower than patching and un-patching.

### 3.7 Zobrist hashing

Idea: give every (piece, square) pair a random number. XOR them all together to get a "fingerprint" of the position. Because XOR is its own opposite, moving a piece is: XOR out its old spot, XOR in its new spot. No need to recompute from scratch.

```js
let seed = 0x9e3779b9;
const rnd32 = () => { seed ^= seed << 13; seed ^= seed >>> 17; seed ^= seed << 5; return seed | 0; };
```

That is *xorshift*, a tiny random number generator. It is **seeded with a fixed number**, so the "random" values are the same on every run, in the page and in the worker. That matters: if they differed, the worker and page would disagree about hashes.

We keep **two** 32-bit hashes (`hLo`, `hHi`) because JavaScript has no fast 64-bit integer. The low one picks the table slot; the high one is the check value.

The hash gives us two features: repetition detection (3.8) and the transposition table (4.1).

### 3.8 Draw rules

| Rule | Code idea |
|---|---|
| Checkmate | `inCheck() && legal().length === 0` |
| Stalemate | no legal moves but not in check |
| Dead position | `insufficient()` counts remaining pieces: K v K, K+minor v K, only same-coloured bishops |
| Threefold repetition | `repetitions()` compares stored hashes of earlier positions, stepping back 2 plies at a time (same side to move) |
| 50-move rule | `half >= 100` (half-moves since a pawn move or capture) |

Detail worth studying: `repetitions()` never looks back further than the last irreversible move (`ply - half`), and never past a null move (a "pass" the search uses). Why? A position cannot repeat across a capture or pawn move.

### 3.9 SAN and UCI

- **UCI** (`e2e4`, `e7e8q`): trivial. Used in the puzzle file and between page and worker.
- **SAN** (`Nf3`, `exd5`, `O-O`, `Qh4+`): what humans read. `san()` has to add the piece letter, work out disambiguation (two knights can reach the same square: `Nbd2`), add `x` for captures, `=Q` for promotion, and `+`/`#` by making the move and checking.

```js
this.make(m);
if (this.inCheck()) s += this.legal().length ? '+' : '#';
this.undo();
```

`perft(d)` is a test helper: it counts all legal move paths to depth `d`. If its numbers match the known ones for the start position (20, 400, 8902, ...), your move generator is correct. **Every chess programmer writes this first.**

---

## 4. The chess engine: thinking

### 4.1 The big idea: negamax with alpha-beta

The engine plays out future moves in its head: "if I do this, you do that, I do this...". It scores the end positions, then picks the move that is best **assuming the opponent also plays their best**.

**Negamax** is a neat shortcut. Since one side's gain is the other's loss, `score for me = -(score for you)`. So one function serves both sides:

```js
const v = -negamax(nd, -beta, -alpha, ply + 1, ...);
```

The minus signs and swapped `alpha`/`beta` flip the viewpoint.

**Alpha-beta** skips work. `alpha` = "the best I'm already guaranteed". `beta` = "the most the opponent will allow". If a move is already better than `beta`, the opponent would never let us reach this position, so we stop looking at the other moves (`break`). This is called a *cutoff*. With good move ordering it lets us look twice as deep in the same time.

### 4.2 The tricks, in plain words

Each trick below is a sentence of idea plus where it lives. You do not need to memorise them. You need to know *why each exists*.

| Trick | Plain idea | Where |
|---|---|---|
| **Iterative deepening** | Search depth 1, then 2, then 3... Each pass gives a best move to try first in the next. Also lets us stop on time with an answer ready | bottom of `search()` |
| **Aspiration window** | From depth 5 on, search with a narrow window around last score. If it fails, widen and retry | `delta = 28` loop |
| **Transposition table (TT)** | Remember positions already searched (by hash). Different move orders reach the same position | `ttKey`, `ttMove`, ... arrays |
| **Move ordering** | Try the likely-best moves first so cutoffs happen early | `scoreMoves`, `pick` |
| **PVS** (principal variation search) | First move gets a full window. Later moves get a cheap "null window" test, and are re-searched only if they surprise us | `moveCount === 1` branch |
| **Null move pruning** | "If I pass and I'm still winning, this position is great, skip it." Not used when we have only pawns (zugzwang risk) | `makeNull` |
| **Late move reductions (LMR)** | Moves late in the ordered list are probably bad. Search them shallower; re-search deeper if they look good | `LMR[][]` table |
| **Futility / razoring / reverse futility** | If the static score is far below alpha (or far above beta) at low depth, skip | block before the move loop |
| **SEE pruning** | Static Exchange Evaluation asks "if we start a capture sequence on that square, who comes out ahead?" Drop clearly losing captures | `see()` |
| **Check extension** | A move that gives check searches one ply deeper | `ext` |
| **Killer / history / counter-move** | Remember quiet moves that caused cutoffs before; try them early | `killers`, `hist`, `counter` |
| **Internal iterative reduction** | No TT move at high depth? Reduce depth a bit | `if (!ttm && depth >= 5) depth--` |

### 4.3 Quiescence search (`qs`)

Problem: if we stop at a fixed depth in the middle of a capture sequence, the evaluation is wrong. Example: we capture a pawn with our queen, and the search stops. It thinks we won a pawn. One ply later we lose the queen.

Fix: at depth 0, don't evaluate straight away. Keep playing **only captures** until things are quiet:

```js
if (!inChk){ best = evaluate(pos); if (best >= beta) return best; if (best > alpha) alpha = best; }
```

"Stand pat": you are allowed to just not capture, so the static score is a floor. Losing captures are skipped (`SB[i] < 0`) and hopeless ones too (`delta pruning`).

### 4.4 Scoring moves (ordering)

`scoreMoves` gives each move a number; `pick` selects the highest each time (a lazy selection sort, since we often stop after the first few):

| Score | Move type |
|---|---|
| 1e8 | the move stored in the transposition table |
| ~2e6+ | captures that win or trade evenly (victim value high, attacker low = "MVV-LVA") |
| 1.6e6 / 1.5e6 / 1.4e6 | killer 1, killer 2, counter-move |
| history score | other quiet moves |
| about -1e6 | captures that lose material (SEE negative), tried last |

### 4.5 Mate scores

```js
const MATE = 30000, MAXPLY = 96;
```

A mate found at depth `ply` scores `MATE - ply`. So *faster* mates score higher. When storing in the TT we adjust by `ply` because the same position could be reached at different depths. This is the line that does it:

```js
if (ttS > MATE - MAXPLY) ttS -= ply; else if (ttS < -MATE + MAXPLY) ttS += ply;
```

**Mistake to avoid:** storing raw mate scores in the TT. You get "mate in 3" reported for positions that are mate in 1, or vice versa.

### 4.6 The transposition table layout

Five parallel typed arrays, each of size 2^20 (about one million):

```js
const ttKey = new Int32Array(TT_SIZE), ttMove = new Int32Array(TT_SIZE), ttScore = new Int16Array(TT_SIZE), ttDepth = new Int8Array(TT_SIZE), ttFlag = new Uint8Array(TT_SIZE);
```

- Index = low hash bits (`hLo & TT_MASK`); verification = the other half (`hHi`).
- `flag`: 1 exact score, 2 lower bound (we beat beta), 3 upper bound (we didn't beat alpha). Only exact scores, or bounds that help, can be used to return early.
- Low bits of the flag also carry a "generation" number so old entries can be replaced.

Why parallel arrays and not an array of objects? Typed arrays are compact and the garbage collector never sees them.

### 4.7 Evaluation: how the engine judges a still position

`evaluate(pos)` returns centipawns (100 = one pawn) from the side-to-move's view. Parts:

1. **Material**: pawn 100, knight 325, bishop 335, rook 500, queen 975 (middle game). The endgame table differs a bit (`EGV`).
2. **Piece-square tables**: a bonus for a good square. They are built by short formulas (centre control, pawn advancement, king shelter), not typed in.
3. **Pawn structure**: doubled pawns, isolated pawns (no pawn on neighbouring files), supported pawns, **passed pawns** (no enemy pawn ahead or beside). Passed pawns get big bonuses growing with rank, and a king-distance term in endgames.
4. **Mobility**: more safe squares = better, for knights, bishops, rooks, queens.
5. **Rooks**: open and half-open files, rook on the 7th.
6. **Bishop pair** bonus.
7. **King safety**: pawn shield in the middle game; and a "king attack" bonus that rises fast with the number of attackers (needs a queen).
8. **Draw knowledge**: if no pawns and no mating material, return 0 (e.g. K+N v K, two knights v bare king).
9. **Mop-up**: in a won endgame with a bare enemy king, push that king to the edge and bring our king close.

**Tapered evaluation** is the key concept: compute a middle-game score `mg` and an endgame score `eg`, then blend by game phase (how much material is left):

```
score = (mg * phase + eg * (24 - phase)) / 24
```

Why? A king in the centre is terrible in the middle game and great in the endgame. One fixed table cannot say both.

### 4.8 Static Exchange Evaluation (SEE)

Question: "I take the pawn on e5 with my knight. They retake with a bishop. I retake with a rook... who comes out ahead?"

`see()` temporarily removes pieces from the board as they capture, repeatedly finds the **cheapest attacker** (`leastAttacker`), and builds a list of gains. Then it walks backwards: each side may stop capturing if continuing loses.

```js
for (let i=n-1;i>=0;i--){ b[seeSq[i]] = seePc[i]; }   // restore the board
```

Restore the board **always**. A bug here corrupts the game silently.

---

## 5. The page: from data to a playable puzzle

### 5.1 Puzzle data and the Parquet file

Lichess publishes puzzles as: `PuzzleId, FEN, Moves, Rating, Themes, GameUrl`. The `Moves` column is UCI moves separated by spaces; **the first move is played by the opponent**, then you answer.

We fetch from GitHub (`SRC` holds the URL, Base64-encoded so it is not searchable at a glance; that is cosmetic, not security).

```js
for (const u of SRC){
  try { const resp = await fetch(u, {cache:'force-cache'}); if (!resp.ok) throw new Error('HTTP '+resp.status); buf = await resp.arrayBuffer(); break; } catch(e){ err = e; }
}
```

It tries each URL in turn. `cache:'force-cache'` lets the browser reuse a previous download.

`loadParquetBuffer`:

1. Read file metadata to find the column names.
2. Map them by a lookup table (`COLS`) so `PuzzleId`, `puzzleid` or `id` all work.
3. Read only the columns we want.
4. Turn each row into a plain object, tolerating arrays for `moves` and `themes`.
5. Hand over to `setData`.

If the Parquet reader or file fails, the overlay offers **Retry** or a **built-in demo** of a few puzzles. A game should degrade, not die.

`parseCsv` / `splitCsv` are fallbacks for CSV: split lines, then split commas but ignore commas inside quotes (the `q` flag).

### 5.2 Column storage (`D`) and filtering

```js
const D = {n:0, id:[], fen:[], mv:[], rt:[], th:[], url:[], source:''};
```

This is **structure of arrays** rather than an array of objects. `D.rt` is an `Int16Array` of ratings. Filtering loops over numbers instead of chasing object pointers. For 1,500 puzzles it does not matter; for 3,000,000 it would.

`applyFilter()` builds `F`, a list of *indices* that pass the rating range, theme and "skip solved" tests. Notice the theme test pads with spaces:

```js
const th = S.theme === 'any' ? null : ' '+S.theme+' ';
... (' '+D.th[i]+' ').includes(th)
```

Why the spaces? So searching for `mate` does not match `mateIn2`. **Classic substring bug avoided.**

`themeCounts` (a `Map`) counts how many puzzles have each theme, to fill the drop-down with the top 80.

### 5.3 Running the engine in a Worker

A Web Worker needs its own script file. We don't want a second file. Trick:

1. The engine source lives in `<script id="engineSrc" type="text/plain">`. A script with an unknown type is **not run**; it is just text.
2. On the page: `new Function(text + '\nreturn ChessEngine;')()` evaluates it to get the engine for quick UI work.
3. For the worker: build a Blob from the same text plus a small message handler, make an object URL, and `new Worker(url)`.

```js
const w = new Worker(URL.createObjectURL(new Blob([src], {type:'text/javascript'})));
```

Messages:

- page → worker: `{id, fen, depth, time, hfen, hmoves, contempt}`
- worker → page: `{id, type:'info', ...}` while thinking, then `{type:'done', move, score, ...}`

Details that show seniority:

- **Request ids**. Each request gets a number. Replies for old ids are ignored. Without this, a slow old answer arrives and moves a piece in the wrong game.
- **`cancelEngine()` terminates the worker**. You cannot interrupt a busy JS loop politely, so you kill the thread and start a fresh one next time.
- **History is sent too** (`hfen` + `hmoves`): the worker replays the game moves so repetition detection knows what happened. Without that, the engine would happily repeat positions.
- **Fallback**: if workers are unavailable, `engineSearch` runs the search on the main thread after a `setTimeout`.

### 5.4 The game state

```js
function newGameState(fen){
  const pos = new Position(fen);
  return {pos, legal:pos.legal(), mode:'puzzle', idx:0, playerColor:pos.side^8, list:[], ...};
}
```

`playerColor = pos.side ^ 8`: in the file, the side to move in the FEN plays the *first* (opponent) move, so **you are the other colour**. `^ 8` flips 0↔8.

`game.legal` is cached after every move so the UI does not regenerate it on each click. `game.idx` is the pointer into the solution moves.

### 5.5 Starting a puzzle

```js
function startPuzzle(i, fromHist){
  ...
  token++; cancelEngine();
  ...
  const my = token;
  setTimeout(() => { if (my !== token) return; playOpponent(true).then(() => { if (my !== token) return; busy = false; ... }); }, 350);
}
```

The **token pattern** is the most important idea on this page. Many things are asynchronous: timeouts, awaited sleeps, worker replies. If you click "Next" while one is pending, the old callback would still fire and mess with the new puzzle. So:

- `token` is a counter that increments whenever the "world" changes.
- Every async job remembers `const my = token`.
- When it wakes up, `if (my !== token) return;` means "the world moved on; I'm stale, do nothing".

You will see this in `startPuzzle`, `commitUserMove`, `showSolution`, `engineMove`, `analyse`.

### 5.6 Checking your move

```js
const exp = game.moves[game.idx];
let ok = uciOf(m) === exp;
if (!ok){ game.pos.make(m); const mate = game.pos.isMate(); game.pos.undo(); ok = mate; }
```

Correct if it matches the stored solution **or** if it checkmates. Many Lichess puzzles have alternative mates; failing someone for a valid mate would feel wrong.

If wrong → `onWrong`:

- counts a mistake and marks the puzzle failed (first time only): rating drops, streak resets,
- shakes the board with a CSS class trick (remove class, force reflow with `void el.offsetWidth`, add class again, so the animation restarts),
- optionally shows the solution after N tries (`maxMistakes`).

If right: apply it, then `playOpponent(false)` plays the next stored move (with a small delay so you can see it), and so on until moves run out → `finishPuzzle()`.

### 5.7 The rating (Elo)

```js
function updateRating(score){
  const exp = 1/(1 + Math.pow(10, (cur.rating - ST.rating)/400));
  ST.rating = Math.round(ST.rating + 24*(score - exp));
}
```

- `exp` = the chance you *should* win given the rating gap.
- `score` is 1 for a clean solve, 0 for a failure.
- `24` is the K-factor: how big a swing one result gives.

Beat a much harder puzzle → `exp` small → big gain. Fail an easy one → big loss. `scored` stops the same puzzle from changing your rating twice (e.g. fail, then solve it).

### 5.8 Hint, solution, play on, draw offer, undo

- **Hint**: first press highlights the piece to move; second shows an arrow to the target. A hint counts as a failure for scoring.
- **Solution**: plays the remaining moves with delays.
- **Play on**: switches `mode` to `'play'`; from now the engine replies to you via `engineMove()` using `playDepth` and `playTime` from settings.
- **Draw offer** (`offerDraw`): the engine searches the position for 0.7 s and converts the score to *its own* viewpoint:

```js
const cp = sideAt === eng ? r.score : -r.score;
if (cp <= 40 || (game.pos.repetitions() >= 2 && cp <= 120)) -> accept
```

If the engine thinks it is not better than 0.4 pawns (or it's repeating and only slightly ahead), it accepts. Otherwise it explains why it declines.

- **Undo** in play mode removes 2 plies if it's your turn (your move and the engine's reply), otherwise 1.
- **Contempt** (`contempt: 14` while playing on): makes the engine slightly prefer playing on over drawing when it thinks it is better. `drawScore(ply)` flips sign by ply so the penalty always applies to the engine, not the player.

### 5.9 The evaluation bar

```js
const p = 1/(1+Math.exp(-cpWhite/220)); $('evalfill').style.height = (p*100)+'%';
```

A **sigmoid** squashes any score into 0..1. +100 centipawns is a small tilt; +900 is almost full. Without this a big material lead would peg the bar and a small edge would be invisible. `scoreText` prints `#3` or `-#2` for mates.

---

## 6. Drawing and input

### 6.1 Rendering with absolutely positioned divs

`render()` rebuilds the board's HTML every time. Squares and pieces are two separate layers, each element positioned with `left`/`top` in **percent** (`col*12.5%`), so the board scales to any size.

Orientation is handled by two helpers:

```js
const dispCol = (sq, fl) => fl ? 7 - (sq & 7) : (sq & 7);
const dispRow = (sq, fl) => fl ? (sq >> 4) : 7 - (sq >> 4);
```

`fl` = flipped. Everything else uses these, so flipping the board is a one-flag change. `flipped()` combines "auto-turn to my side" with a manual flip using XOR (`!==` on booleans).

Classes decide the look: `last`, `sel`, `hint`, `check`, `wrong`, `dot` (quiet move target), `capt` (capture target). CSS does the colours.

Slide animation uses the Web Animations API on the destination piece: start it translated back to where it came from and animate to zero.

### 6.2 Arrows

An overlay `<svg>` with a 0..8 coordinate system draws the hint and engine arrows. The line stops a quarter square short (`dx/len*.25`) so the arrowhead tip lands on the square, not beyond.

### 6.3 Pointer input: click and drag in one handler

Using **Pointer Events** (`pointerdown/move/up`) covers mouse, touch and pen with one code path.

`sqAt(e)` converts a pixel to a square: get the board rectangle, find the fraction across, multiply by 8, undo the flip.

Flow in `onDown`:

1. If a piece is selected and you tapped one of its targets → make the move.
2. Else if you tapped your own piece → select it (show dots). If drag is on, create a **ghost** (a clone that follows the pointer) and dim the original.
3. Else → clear selection.

`onMove` moves the ghost. `onUp` decides: if you dragged (more than 4 px) to a legal square → move. If it was just a tap, the piece stays selected so a second tap on the destination works. That "4 px" threshold is how we tell a **tap** from a **drag**.

`setPointerCapture` keeps move events coming even if the finger leaves the board.

`tryMove` collects matching legal moves; if there are more than one it must be a promotion (four moves, same from/to), so `askPromotion` shows a picker.

---

## 7. Settings, saving, stats

Same pattern as Chapter 2, but bigger. Three layers:

| Piece | Job |
|---|---|
| `DEFAULTS` | The truth for every setting and its type |
| `SCHEMA` | Groups and controls that describe the panel (toggle / range / select / status) |
| `buildControl` | Creates the right element for each item and registers a `sync` function |

`loadSettings()` is defensive:

```js
for (const k in DEFAULTS) out[k] = (typeof saved[k] === typeof DEFAULTS[k]) ? saved[k] : DEFAULTS[k];
```

If a saved value has the wrong type (or the key is new in this version), use the default. Ranges are clamped. Selects check the value is still a valid option. **Never trust data you stored earlier. Versions change.** The key name ends `.v1` so a breaking change can bump to `.v2`.

`commit(it, v)` is the single place where a change is applied: store, save, re-filter if it was a filter key, redraw. `syncs` is a list of functions that push current state back into the controls (so Reset works), and `deps` greys out controls that depend on others (slide speed needs "slide pieces").

`lsGet` / `lsSet` wrap `localStorage` in `try/catch` because private mode or blocked storage throws.

Stats (`ST`): rating, streak, best, solved, failed, plus `seen` (ids already solved, capped at 6,000 entries) and a `Set` copy for fast lookup.

URL hash: `startPuzzle` calls `history.replaceState(null, '', '#p'+(i+1))`. Sharing `…/chapter5.html#p42` opens puzzle 42. `startFromHash` reads it back.

History for Back/Next: `hist` array plus `histPos`; going forward when not at the end replays the stored list instead of picking a new puzzle.

---

## 8. Common mistakes (so you can spot them in review)

| Mistake | What goes wrong | Where we avoid it |
|---|---|---|
| Letting stale async callbacks run | Old timer moves a piece in the new puzzle | `token` pattern (5.5) |
| Running the engine on the main thread | UI freezes while it thinks | Web Worker (5.3) |
| Forgetting to restore the board in SEE | Silent corruption | Restore loop at the end of `see()` |
| Raw mate score in TT | Wrong mate distance | `±ply` adjust (4.5) |
| Counting repetition across a capture | False draws | `repetitions()` stops at `ply - half` |
| Substring theme match | `mate` matches `mateIn2` | Space padding (5.2) |
| Rating changes twice per puzzle | Farmable | `game.scored` flag |
| Trusting stored settings | Crash after an update | Type check and clamp in `loadSettings` |
| Treating tap and drag the same | Piece "sticks" or moves by accident | 4 px threshold (6.3) |
| Only accepting the file's move | Valid alternative mates marked wrong | `isMate()` check (5.6) |

---

## 9. Exercises (do these in order)

1. **Easy:** Change the K-factor from 24 to 32. Play five puzzles. What changes?
2. **Easy:** Add a new board colour pair to `BOARDS`. Find where the select reads it.
3. **Medium:** Add `'mateIn6'` to `prettyTheme`. Then find a theme that prints badly and fix its label.
4. **Medium:** In `evaluate`, double the bishop-pair bonus. Use "Analyse" on the start position. Does the score change?
5. **Medium:** Use `perft` from the browser console: `__chess.CE` is exposed. Does `new CE.Position().perft(3)` give 8902?
6. **Hard:** Add a "Show best reply" button that runs `engineSearch` at depth 3 for the opponent after a wrong move.
7. **Hard:** Add a timer per puzzle and give bonus rating for fast solves.

---

## 10. Glossary

| Term | Meaning |
|---|---|
| **FEN** | Text that describes a chess position |
| **UCI / SAN** | Machine / human move notation |
| **Ply** | One move by one side (half a "move") |
| **Centipawn** | 1/100 of a pawn; unit of evaluation |
| **Pseudo-legal** | Obeys piece movement but may leave own king in check |
| **Negamax** | Minimax written with one function and sign flips |
| **Alpha-beta** | Skipping moves that cannot change the result |
| **TT** | Transposition table: cache of searched positions |
| **PVS / LMR / SEE** | Principal variation search / Late move reductions / Static exchange evaluation |
| **Quiescence** | Extra search of captures to avoid evaluating mid-fight |
| **Zobrist hash** | XOR of random numbers per piece-square; position fingerprint |
| **Web Worker** | A background thread with no access to the page |
| **Parquet** | A compact, typed, column-based data file format |

---

## 11. Ideas for later

- Opening explorer or "puzzle of the day" using the date as an index.
- Put the Parquet file on your own domain, with Cloudflare caching, so the page never depends on GitHub.
- A "puzzle storm" mode: 3 minutes, as many as you can.
- Store progress per theme and recommend your weakest one.
- Add opening book moves to the engine for the Play-on mode.

## Update: installable and playable offline

- Chapter 5 now ships as `index.html` + `manifest.json` + `sw.js` + `icons/` + `puzzles_filtered_1500.parquet`. Add it to a phone's home screen and it opens full screen.
- **Offline:** the chess engine and the puzzle-file reader are already inside the page. The only outside piece was the puzzle file, which used to load from GitHub. It now sits next to the page, the page asks for that local copy first (GitHub is only the backup), and the service worker saves it on first visit. Open the app once while online, then it works with no signal.
- Caveat: tested in a desktop browser by going offline after the first visit (the board and puzzle loaded), not on a real phone. The bundled puzzle file is my local copy, so if you have updated the one on GitHub, put the newer file in the folder.
