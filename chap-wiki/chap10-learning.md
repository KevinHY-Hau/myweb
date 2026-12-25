[[_TOC_]]

# Chapter 10: Lights Out 24 (a three-state Lights Out puzzle with a maths solver that knows the *best* answer)

> **Who this is for:** a junior developer who knows basic HTML, CSS and JavaScript and wants to understand *why* this game is built the way it is.
> **How to read it:** each section starts with the idea in plain words, then shows the real code from `chapter10.html`, then lists the mistakes I would expect you to make.
> **Status:** built and delivered. One file, about 37 KB, no libraries.
> **Prerequisite:** [Chapter 2](chap2-learning) (settings panel, saving). No game loop here: this game is turn-based, so the interesting part is the maths and the "generate a puzzle with a known best answer" idea.
> **Note:** the delivered file is minified. Snippets use readable names; logic is unchanged.

---

## 1. The big picture

### 1.1 What we built

A grid of lights. When you press a light, it and its neighbours change. The goal: turn **every light off**.

This version has two twists on the classic:

1. **Three states, not two.** Each light cycles *bright → off → dim → bright*. So you may need to press a cell 0, 1 or 2 times (three presses is the same as none).
2. **A solver that knows the minimum number of presses**, so the game can say "the best possible is 16" and give honest hints.

| Item | Detail |
|---|---|
| Page | `chapter10.html`, one file |
| Board | N x N (default 5 x 5), size is a setting |
| Press shapes | Plus (cell + 4 neighbours), Cross (4 diagonals), Big square (9 cells) |
| Options | Wrap-around edges, locked "stone" cells |
| Modes | Free play, Campaign (4 worlds x 6 levels), Daily puzzle |
| Scoring | 1-3 stars versus the best possible number of presses ("par") |
| Helpers | Hint (one cell), Reveal (show full answer, no stars), Undo, press limit |
| Save | Settings (`ch10.set.v1`) and progress (`ch10.prog.v1`) |

### 1.2 Why these choices

| Decision | Why | What you give up |
|---|---|---|
| **Treat the game as linear algebra** | The classic Lights Out is a famous maths puzzle: all presses combine by adding. So "solve it" becomes "solve equations" | You need to know a little algebra (this chapter teaches it) |
| **Arithmetic mod 3** | Three states means counting 0,1,2 then back to 0 | Slightly harder to picture than on/off |
| **Compute the *minimum* solution** | Gives true par for stars and honest hints | More code; slower for big boards (see 4.3) |
| **Generate puzzles from a solution** | If we start from a solved board and press cells, the puzzle is *guaranteed* solvable | We must make sure the best answer isn't shorter than intended (see 5) |
| **Seeded random for levels and daily** | Same level for everyone; the same daily puzzle today for all players | Need a seeded generator |
| **No game loop** | Nothing moves by itself | Timer uses `setInterval` just for the clock |

---

## 2. How the pieces fit

::: mermaid
flowchart TD
  S[Spec: size, shape, wrap, walls, target presses, seed] --> M[matrix A: which cells does a press change?]
  M --> P[prep: Gaussian elimination mod 3, once per board]
  P --> GEN[generate: pick a press pattern x, compute state s = A x]
  GEN --> SOLVE[solve s: best solution + its weight = par]
  SOLVE --> GOOD{par == target?}
  GOOD -- no --> GEN
  GOOD -- yes --> G[Game state G: s, A, par]
  G --> PRESS[press cell: s -= column of A]
  G --> HINT[hint: solve current s, glow one cell]
  PRESS --> WIN{all zero?}
:::

All the maths lives in one object called `TG` ("toggle grid"). The rest of the file is UI.

---

## 3. The maths, in plain words

### 3.1 A press is "adding a column"

Take a 5 x 5 board. Number the cells 0..24. Write the board as a list `s` of 25 numbers, each 0 (off), 1 (bright) or 2 (dim).

A press on cell `j` changes some cells by 1 step. Record that in a table: `A[i][j] = 1` if pressing `j` affects cell `i`. For the plus shape, `A[i][j] = 1` when `i == j` or `i` is next to `j`. That table is the **matrix** `A` (25 x 25), and column `j` is "what a press on `j` does".

If you press cells with counts `x[0..24]` (each 0, 1 or 2), the total change to the board is just:

```
change = A · x      (mod 3)
```

Pressing in any order gives the same result, because adding doesn't care about order. **That one fact is why this game can be solved by maths.** We need to find `x` such that `s − A·x = 0`, which is `A·x = s`. That is a system of linear equations.

### 3.2 Building the matrix: `matrix(n, shape, wrap)`

```js
for (let y = 0; y < n; y++) for (let x = 0; x < n; x++) {
  const j = y * n + x;                           // the pressed cell
  for (const [dy, dx] of OFFS[shape]) {          // each cell it affects
    let yy = y + dy, xx = x + dx;
    if (wrap) { yy = (yy + n) % n; xx = (xx + n) % n; }      // edges wrap round
    else if (yy < 0 || xx < 0 || yy >= n || xx >= n) continue;   // falls off the edge: ignore
    A[yy * n + xx][j] = (A[yy * n + xx][j] + 1) % 3;
  }
}
```

- `OFFS.plus = [[0,0],[1,0],[-1,0],[0,1],[0,-1]]` (centre + 4 neighbours). `x` = four diagonals. `sq` = all nine.
- With **wrap**, `(y + n) % n` makes the left edge touch the right edge (a donut-shaped board).
- The `+ 1 ... % 3` is because with wrap on a tiny board two offsets could hit the same cell.

Results are cached in a `Map` by `n + shape + wrap`, since the matrix never changes for a given setting.

### 3.3 Solving equations: Gaussian elimination mod 3

Gaussian elimination is what you learnt in school for simultaneous equations: combine rows until each unknown is isolated. We do the same, but every number is taken **modulo 3**.

Maths in a field of size 3 works like normal maths: you can add, subtract, multiply, and every non-zero number has an inverse. (1·1 = 1 and 2·2 = 4 = 1 mod 3.) That is why we can use the usual algorithm. (A board with a non-prime number of states, like 4, would break this and need more care.)

`prep(A, usableColumns)` runs once per board. It builds an **augmented matrix** `[A | I]`: the matrix, with an identity matrix on its right. Row operations on the left side are recorded on the right side. After elimination:

- `piv`: which columns became "pivot" columns (the ones we can solve for),
- `rank`: how many pivots,
- `M`: the reduced matrix (its right half remembers the row operations),
- `basis`: the "null-space" vectors (see 3.4).

```js
// for each column v: find a row with non-zero entry, swap it up, scale it to make the pivot 1,
// then subtract multiples of it from every other row to clear the column
const g = d[b][v];                                            // pivot value (1 or 2)
for (m ...) d[b][m] = (d[b][m] * g) % 3;                      // multiplying by g also inverts it (1*1=1, 2*2=1)
for (m ...) if (m !== b && d[m][v]) { const A = d[m][v]; for (f ...) d[m][f] = (((d[m][f] - A * d[b][f]) % 3) + 3) % 3; }
```

The odd-looking `((x % 3) + 3) % 3` is a safe modulo. In JavaScript `-1 % 3` is `-1`, not `2`. **This is a classic bug.** Always add the modulus before taking the remainder when subtracting.

`usableColumns` excludes locked "stone" cells: those can't be pressed, so they're removed from the unknowns (but they still change when a neighbour is pressed).

### 3.4 One answer, or many?

Sometimes there are several different press patterns with the same result. That happens when the matrix has **free variables** (fewer pivots than unknowns). The set of patterns that do *nothing* (`A·x = 0`) is called the **null space**. If `x` solves the puzzle, `x + n` solves it too for any null vector `n`.

On a normal 5 x 5 plus board in two states, the null space has 2 dimensions: each solvable puzzle has 4 solutions. For three states the structure is different, but the idea is the same.

`basis` holds one null vector per free variable. Every solution = one particular solution + any combination of basis vectors (each used 0, 1 or 2 times).

### 3.5 Finding the *best* solution: `solve(prep, s)`

1. Multiply the right half of `M` by the board state `s` to get the transformed right-hand side `P`.
2. **Solvable test**: any row below the rank with a non-zero value means the equations contradict, so there is no solution. (Return `null`.) This is how we know a board is unsolvable. Not every 3-state board is solvable.
3. Read off one particular solution `C` (set free variables to 0).
4. The weight of a solution = total presses = sum of `x`. Find the **smallest weight** over all combinations of null vectors:
   - If there are `v ≤ 9` free variables: try all `3^v` combinations (at most 19,683). Pick the lowest weight. This is exact (`approx: false`).
   - Otherwise: **local search** (hill-climbing). Start with `C`, try adding each basis vector once or twice; if it lowers the weight, keep it; repeat until no change. Not guaranteed minimal, so flagged `approx: true`.

```js
if (v <= 9) { for (let mask = 0; mask < 3**v; mask++) { /* decode base-3 digits, add those basis vectors, keep the lightest */ } }
else { /* hill-climb */ }
```

The threshold 9 is a speed choice: 3^9 is small enough to check instantly; 3^15 would not be.

**What the game does with this:** `par` = weight of the best solution; `hint()` = solve the *current* board and make one of the cells glow; `reveal()` shows all counts.

---

## 4. Making puzzles

### 4.1 The trick: start from the answer

If I create a random board, it may be **unsolvable**. So instead:

1. Pick a random press pattern `x` (counts 0,1,2 per cell).
2. Compute `s = A·x`. This is the puzzle. By construction, `x` is a solution.

```js
function stateOf(A, cols, x) {          // s = A · x  (mod 3)
  const out = new Array(A.length).fill(0);
  cols.forEach((col, idx) => { if (x[idx]) for (let r = 0; r < A.length; r++) if (A[r][col]) out[r] += A[r][col] * x[idx]; });
  return out.map(v => v % 3);
}
```

Why is that fine? Because the game's press *subtracts* `A[:,j]` from the state, so applying `x` to the solved board and then replaying `x` brings it back. The player's presses undo your presses.

### 4.2 Hitting a target difficulty: `generate`

The problem: the random `x` isn't necessarily the *shortest* solution. We want par to equal a **target** (like 24 or 8). So:

```text
repeat up to `restarts` times:
    x = a random pattern with `target` presses
    s = A x ; best = solve(s) ; w = best.weight
    for up to `iters` iterations:
        mutate x slightly (change 1-2 cells)
        accept the mutation if the new weight is no further from the target
        stop if weight == target
    remember the closest result
    stop early if exact, or the time limit (1.5 s free, 2.5 s fixed) is up
```

This is **hill climbing toward a target**. It uses the solver as a measuring stick: change the puzzle a little, re-measure par, keep it if it moves closer.

If it can't hit the exact target within the time limit, it returns the closest one found. That's why the displayed par may differ slightly from the setting in unusual shapes. Always **provide a graceful result** instead of failing.

### 4.3 Making it deterministic (levels and daily)

```js
function rngOf(seed) {   // mulberry32: tiny seeded generator
  let a = seed >>> 0;
  return () => { a = (a + 0x6D2B79F5) >>> 0; let t = a; t = Math.imul(t ^ (t >>> 15), t | 1); t ^= t + Math.imul(t ^ (t >>> 7), t | 61); return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };
}
```

Same seed, same sequence, same puzzle. Campaign level `(world, level)` uses `seed = 7000 + world*100 + level`. The **daily puzzle** uses today's date:

```js
seed   = year*10000 + month*100 + day
target = 16 + ((year*372 + month*31 + day) % 9)      // 16..24
```

Everyone playing on the same date gets the same puzzle, with no server. (Because the generator stops after a time limit, a very slow device could in theory get a slightly different "closest" result. A small, known trade-off.)

### 4.4 Locked "stone" cells

`walls` cells are randomly chosen (at most a third of the board). They can't be pressed (excluded from `cols`), but they still change if a neighbour is pressed. The solver only uses the pressable columns, so unsolvable boards are possible; `generate` always starts from a valid press pattern, so it only produces solvable ones.

---

## 5. The game state and rules

### 5.1 `G` (current game)

```js
G = { spec, n, N, A, cols, P, walls, init, s, par, approx, mode, hist, tally, moves, t0, elapsed,
      over, locked, assisted, hints, reveal, hintCell, key };
```

- `s` is the current board (an `Int8Array` of 0-2); `init` is the starting copy (for Restart).
- `hist` is a list of pressed cells for Undo.
- `tally` records how many times *you* pressed each cell (mod 3), shown as small dots ("pips") so you can keep track.

### 5.2 Pressing

```js
for (const i of delta(j)) G.s[i] = (((G.s[i] - A[i][j]) % 3) + 3) % 3;
G.hist.push(j); G.moves++; G.tally[j] = (G.tally[j] + 1) % 3;
if (G.s.every(v => v === 0)) win();
```

`delta(j)` = the cells where column `j` is non-zero. Each cell loses `A[i][j]` (mod 3). Because 0=off, 1=bright, 2=dim, a press moves the cell *bright → off → dim → bright*: subtracting 1 takes 1→0, 0→2, 2→1. (The labels are chosen to make that read nicely.)

### 5.3 Undo

Reverse the subtraction: **add** the column instead, mod 3. Pop `hist`, `moves--`, `tally[j] = (tally[j] + 2) % 3` (subtracting 1 mod 3 is adding 2).

### 5.4 Stars

```js
stars = assisted ? 0 : moves <= par ? 3 : moves <= par + Math.max(2, Math.round(par * 0.2)) ? 2 : 1;
```

Three stars = match the best possible. Two = within 20% (at least 2 more). Using "Reveal" disqualifies stars (`assisted`). A better result is stored only if it improves stars, or ties with fewer moves.

### 5.5 Press limit and timer

Optional "limit": `par + extra` presses (default +6). When reached, the board `locked`s and a banner offers Undo or Restart. The timer starts on the first press (`t0 = now - elapsed`) and ticks every 250 ms to update the display; it stores `elapsed` when you win.

### 5.6 Sharing the daily result

`share()` builds a string like `Lights Out 24 2026-10-14: ⭐⭐ 18/16 presses · 1:22` and copies it with `navigator.clipboard.writeText`, with a fallback message if the clipboard is blocked. Sharing a text result is the cheapest "social feature".

---

## 6. The UI

- `buildBoard()` creates N x N buttons once; `render()` only updates their classes (`s0/s1/s2`, `locked`, `hint`, `reveal`), numbers and pips. **Create once, update often** is the pattern to remember.
- Cell look: colour palette (7), shape (round/soft/square), size (`size` %), pips, preview of which cells a press would change (hover or touch-hold).
- Tabs: Free play, Campaign (4 worlds, each with 6 par targets), Daily. Stars for each level are drawn from `prog.lv`.
- Settings: schema-driven panel (same as Chapter 2). Changing the board size, shape, wrap, walls or target starts a new free-play puzzle.
- Keyboard: arrows move a cursor, Space/Enter presses, `U` undo, `H` hint, `R` restart.
- `popCells(list)` adds a CSS "pop" animation class to changed cells.

---

## 7. Common mistakes

| Mistake | What goes wrong | Where we avoid it |
|---|---|---|
| `-1 % 3` in JavaScript | Gives `-1`, not `2`; board shows a wrong state | `((x % 3) + 3) % 3` |
| Random board as a puzzle | Often unsolvable | Generate from a press pattern (4.1) |
| Calling the solver on every render | Slow on big boards | Only on hint/par; `prep` done once and cached |
| Using exact search for large nullspace | `3^v` explodes | Switch to hill climbing at v > 9 |
| Assuming par equals the number of presses you made | Wrong stars | Par from solver; `moves` counted separately |
| Not removing locked cells from unknowns | The solver might "press" a stone | `cols` list excludes them |
| Changing the daily rules | Everyone's streak/shared score breaks | Spec built only from the date |
| Rebuilding the whole grid DOM every press | Flicker, lost focus | `buildBoard` once, `render` updates |

---

## 8. Exercises

1. **Easy:** Change the default `n` from 5 to 4. Does every board stay solvable? Check the returned `null` cases in the console.
2. **Easy:** Add a new palette colour.
3. **Medium:** Add a shape `knight` with the eight knight-move offsets.
4. **Medium:** Show the number of solutions: it equals `3^(free variables)`. Display it next to par.
5. **Medium:** Print `A` for a 3x3 plus board in the console and verify one column by hand.
6. **Hard:** Replace the brute force with a smarter minimum-weight search for `v` up to 14.
7. **Hard:** Add a "two-state" classic mode (mod 2). Which lines change? (Hint: the modulus, the inverse step and the labels.)

---

## 9. Glossary

| Term | Meaning |
|---|---|
| **Matrix** | A table of numbers; here, which cells a press changes |
| **Modulo (mod 3)** | Remainder after dividing by 3; numbers wrap 0,1,2,0,1,2... |
| **Gaussian elimination** | Solving linear equations by combining rows |
| **Pivot** | The leading non-zero entry used to clear a column |
| **Rank** | Number of independent equations |
| **Null space** | The set of press patterns that change nothing |
| **Free variable** | An unknown that can be chosen freely; each gives a null vector |
| **Par** | The smallest possible number of presses |
| **Hill climbing** | Improve a guess step by step, keeping changes that help |
| **Seed** | The starting value of a random generator; same seed gives same numbers |

---

## 10. Ideas for later

- A proper minimum-weight solver for large boards.
- Leaderboard for the daily puzzle (see Chapter 1's backend).
- Hexagonal grid shapes.
- "Challenge a friend": share a seed in the URL hash.
