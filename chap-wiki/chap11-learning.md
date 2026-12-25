[[_TOC_]]

# Chapter 11: Sudoku (2,000 graded puzzles, a generator, and hints that teach you the technique)

> **Who this is for:** a junior developer who knows basic HTML, CSS and JavaScript and wants to understand *why* this game is built the way it is.
> **How to read it:** each section starts with the idea in plain words, then shows the real code from `chapter11.html`, then lists the mistakes I would expect you to make.
> **Status:** built and delivered. One file, about 225 KB. About 180 KB of that is puzzle data (2,000 puzzles as text), the rest is code.
> **Prerequisite:** [Chapter 2](chap2-learning) (settings panel, saving) and [Chapter 10](chap10-learning) (generate-and-test, seeded random, daily puzzle by date).
> **Note:** the delivered file is minified. Snippets use readable names; logic is unchanged.

---

## 1. The big picture

### 1.1 What we built

A full Sudoku game. The normal parts (pick a cell, enter a number, notes, undo) are there. What makes it special:

1. **A human-style solver.** It solves puzzles the way a person would (naked singles, hidden pairs, X-Wing...), and records *which technique* it used.
2. **Hints that explain.** The hint button does not just say "put 7 here". It tells you the *technique*, highlights the area, then explains why. You learn.
3. **A difficulty rating** based on the hardest technique needed, not on how few clues there are.
4. **A generator** for "Tricky" and "Expert" puzzles that makes new ones on demand.

| Item | Detail |
|---|---|
| Page | `chapter11.html`, one file |
| Board | 81 cells in flat arrays |
| Candidates | A 9-bit number per cell (bitmask) |
| Puzzle data | 4 levels x 500 puzzles in a JSON `<script>` (`"id:81digits"`) |
| Generated levels | Tricky, Expert (made in the browser, within 3.5 s) |
| Modes | Play, Daily (different level each weekday), Custom (paste your own 81 characters) |
| Helpers | Notes, auto-clean notes, fill notes, 9 techniques in hints, mistake counter, optional lives |
| Save | Settings, progress (`ch11.prog.v1`) and the **current game** (`ch11.game.v1`) so a reload resumes |

### 1.2 Why these choices

| Decision | Why | What you give up |
|---|---|---|
| **Bitmasks for candidates** | One small integer per cell holds "which of 1-9 are possible". Intersections are `&`, removal is `& ~bit` | Needs bit-thinking |
| **Pre-computed units and peers** | There are always 27 units (9 rows, 9 columns, 9 boxes). Build lists once | A small start-up cost |
| **Human techniques in rank order** | The solver tries easy techniques first; the "level" of the puzzle is the hardest used | More code than a plain backtracking solver |
| **A backtracking solver too** | Needed to count solutions (puzzle must have exactly 1) and to know the true answer | Two solvers in one file |
| **Ship 2,000 graded puzzles** | Instant start; no long generation for easy levels | Larger file |
| **Generate only the harder levels** | Hard puzzles are rare in random output; generation filters to the right grade | Occasionally a wait (up to 3.5 s) |
| **Store `givens` + `sol`** | Check input against the solution; allow "wrong number" feedback | Spoils the answer if you open DevTools (fine) |

---

## 2. How the pieces fit

::: mermaid
flowchart TD
  D[(DATA: 500 puzzles x 4 levels)] --> MK
  GEN[SDK.generate: solution + dig holes + grade] --> MK
  C[Custom paste of 81 chars] --> MK
  MK[mkGame: check exactly 1 solution, grade it] --> G[G: givens, sol, vals, notes, hist...]
  G --> UI[Board render]
  UI --> IN[setDigit / notes]
  IN --> CHK{matches sol?}
  G --> H[hint: human solver explains next step]
  SDK[(SDK: units, peers, cands, techniques, solver)] --- MK
  SDK --- H
  SDK --- GEN
:::

All the Sudoku knowledge sits in one object, `SDK`. The UI never knows how techniques work; it asks `SDK.hintFor(grid)` and displays what comes back.

---

## 3. Sudoku data structures

### 3.1 Cells, units and peers

Cell index `0..80`: `row = floor(i/9)`, `col = i % 9`. Name for humans: `R3C7`.

A **unit** is any group of 9 cells that must contain 1-9 once. There are 27: rows (0-8), columns (9-17), boxes (18-26).

```js
const UNITS = [];
for (r = 0..8) UNITS.push(cells of row r);
for (c = 0..8) UNITS.push(cells of column c);
for (b = 0..8) UNITS.push(cells of box b);         // box b = 3x3 block

const UNIT_OF[cell] = [rowIndex, 9 + colIndex, 18 + boxIndex];     // the 3 units a cell belongs to
const PEERS[cell]   = every other cell sharing a unit with it (20 cells)
```

These are built **once** at start-up. Then the rest of the code never does `Math.floor(i / 9)` arithmetic; it just uses `UNITS[u]`, `PEERS[c]`. Moving geometry into tables is the same trick as Chapter 9's move tables.

### 3.2 Bitmask candidates

Digit `d` (1-9) is bit `d - 1`: `bit(d) = 1 << (d - 1)`.

A cell's candidates = a number 0-511:

```
digits 3, 5, 9 possible  ->  bits 2, 4, 8  ->  4 + 16 + 256 = 276
```

| Operation | Code |
|---|---|
| Is digit `d` possible? | `mask & bit(d)` |
| Remove digit `d` | `mask &= ~bit(d)` |
| Count candidates | `pop(mask)` (counts set bits: `while (m) { m &= m - 1; n++ }`) |
| List candidates | `digits(mask)` |
| Union of two cells | `a | b` |

`m &= m - 1` clears the lowest set bit; the loop counts how many times it can do that. A classic trick.

`candsOf(grid)` returns candidates for every empty cell: start with `511` (all nine), then remove every digit that appears among the cell's 20 peers.

Notes in the UI use the same idea in a `Uint16Array(81)`: toggling a note is `notes[i] ^= bit(d)`.

### 3.3 The plain solver: `solveAll(grid, limit)`

Backtracking with a smart choice:

```js
// choose the empty cell with the FEWEST candidates (the most constrained cell)
// try each candidate; recurse; undo if it fails; stop when `limit` solutions have been found
```

Uses row/column/box bitmasks (`rowMask[r] | colMask[c] | boxMask[b]`) so a cell's candidates are `511 & ~(...)`, no list scanning. Picking the *fewest candidates* first is the most important optimisation in all Sudoku solving. It makes the tree tiny: most cells are forced.

`limit = 2` is a neat trick: to test "exactly one solution" you only need to find up to **2**. If you find 2, stop: it's not unique. `mkGame` rejects a puzzle with `solveAll(grid, 2).length !== 1`.

---

## 4. The human solver

### 4.1 The idea

A human uses simple rules first and only reaches for tricky ones when stuck. The solver does the same. It has a list of techniques ordered from easy to hard, and each technique is a function that looks at the grid and candidates and returns **one step** (or `null`):

```js
const ORDER = ["nakedSingle", "hiddenSingle", "locked", "nakedPair", "nakedTriple",
               "hiddenPair", "hiddenTriple", "xwing", "swordfish"];
function nextStep(grid, cands) {
  for (const name of ORDER) { const step = TECH[name](grid, cands); if (step) return step; }
  return null;
}
```

A step has a standard shape:

```js
{ tech: "Hidden single", lvl: 1, type: "place" | "elim",
  cell, digit,            // for placing
  elims: [[cell, digit]], // for eliminating
  cells: [...], units: [...],  // what to highlight
  text: "In row 4, the digit 7 fits in only one cell: R4C2." }
```

- `type: "place"`: put a digit in a cell.
- `type: "elim"`: remove candidates (no digit placed, but the grid is now easier).
- `text`: a **ready-written explanation** built from the real cells. This is what the hint shows.

The same function gives both the solver and the teaching text. One source of truth.

### 4.2 The techniques

| Level | Technique | Plain-words rule |
|---|---|---|
| 1 | **Naked single** | A cell has only one candidate left. Place it |
| 1 | **Hidden single** | In a unit, a digit can go in only one cell. Place it there |
| 2 | **Pointing pair/triple** | In a box, all places for digit `d` lie in one row (or column). So `d` can't be anywhere else in that row |
| 2 | **Box-line reduction** | In a row, all places for `d` lie in one box. So `d` can't be elsewhere in that box |
| 2 | **Naked pair** | Two cells in a unit have the same two candidates. Those digits can't go in the other cells of the unit |
| 3 | **Naked triple** | Same with three cells and three digits |
| 3 | **Hidden pair** | Two digits appear in only two cells of a unit. Those two cells can't have any other digits |
| 3 | **X-Wing** | A digit appears in exactly two places in each of two rows, and they line up in the same two columns. Remove it from those columns elsewhere |
| 4 | **Hidden triple, Swordfish** | The three-wide versions |
| 5 | (none of these works) | "needs advanced logic or guessing" |

Look at one in code. **Hidden single** loops over all 27 units and all 9 digits:

```js
for (let u = 0; u < 27; u++) for (let d = 1; d <= 9; d++) {
  const spots = UNITS[u].filter(c => !grid[c] && cands[c] & bit(d));     // where can d still go in this unit?
  if (spots.length === 1 && !UNITS[u].some(c => grid[c] === d))          // only one place, and not already placed
     return { tech: "Hidden single", lvl: 1, type: "place", cell: spots[0], digit: d, units: [u], ... };
}
```

**Naked pair/triple** uses a helper `combinations(list, k)` (recursive choose-k) to try every group of `k` cells with 2..k candidates; if the *union* of their candidates has exactly `k` digits, those digits are locked to those cells and can be removed from the rest of the unit.

**X-Wing/Swordfish** (`N(k)`): for each digit, for rows (then columns), find lines where the digit has 2..k positions; pick `k` such lines; if the positions fall in exactly `k` columns, the digit can be removed from those columns in all other rows.

### 4.3 Applying a step: `applyStep`

```js
if (step.type === "place") { grid[cell] = digit; cands[cell] = 0; PEERS[cell].forEach(p => cands[p] &= ~bit(digit)); }
else step.elims.forEach(([cell, d]) => cands[cell] &= ~bit(d));
```

When we place a digit, remove it from the candidates of all 20 peers. Elimination steps just clear bits.

### 4.4 Grading: `humanSolve(grid)`

```js
for (up to 600 steps while the grid is not full) {
  const step = nextStep(grid, cands);
  if (!step) { level = 5; break; }               // stuck: needs something we do not know
  level = max(level, step.lvl);
  applyStep(...)
}
return { solved, grid, steps, level };
```

**The puzzle's level = the hardest technique that was needed.** Not how many clues it has. A puzzle with 40 clues might need an X-Wing; one with 24 clues might be all singles. This is how real Sudoku sites grade, and it matches how hard the puzzle *feels*.

Level names: 1 Easy, 2 Medium, 3 Hard, 4 and 5 Expert. `hardest(grid)` also remembers the step with the highest `lvl`, so the UI can say: "Hardest technique needed: **X-Wing**."

### 4.5 Hint chain: `hintFor(grid)`

Sometimes the next *placement* needs eliminations first. `hintFor` runs the solver until it reaches a `place` step, collecting the `elim` steps along the way into `chain`:

```js
for (up to 200) {
  const s = nextStep(...);
  if (!s) return null;
  if (s.type === "place") return { place: s, chain };
  chain.push(s); applyStep(...);
}
```

The UI shows the hint in **three stages**, one per Hint press:

1. "Look for a **Naked pair** in the highlighted area." (just highlight the unit)
2. The explanation text, with the target cell selected, plus the last 3 chain texts ("First: ... Then: ...").
3. Fill the digit.

Teaching in small steps: nudge, explain, then do it.

If **no known technique** finds anything, the hint falls back to the cell with the fewest candidates and says honestly: "No technique I know finds a forced digit here, so here is a safe one." (It reads the answer from `sol`.) And if the board already has a wrong number, the hint reports *that first*: "Something is off: R3C5 has a wrong number."

---

## 5. Making puzzles

### 5.1 The pipeline

To make a puzzle:

1. **Random full grid** (`randomSolution(rng)`): fill cells 0..80 in order with backtracking, trying candidates in a **shuffled** order. A seeded random generator gives repeatable results.
2. **Dig holes** (`dig(grid, rng, minClues)`): visit cells in random order; blank one; if the puzzle no longer has a unique solution (`solveAll(..., 2).length !== 1`), put it back. Stop at the clue target (17-24).
3. **Grade** with `humanSolve`.
4. **Accept** if the level is what we want (`want(level)`), otherwise try again, remembering the closest result.

```js
function generate(rng, want, ms) {
  for (;;) {
    const sol = randomSolution(rng);
    const grid = dig(sol, rng, 17 + Math.floor(rng() * 8));
    const level = humanSolve(grid, false).level;
    if (want(level)) return { grid, solution: sol, level, ok: true };
    if (!best || |level - 3| < |best.level - 3|) best = {...};   // keep the closest to "medium-hard" as a fallback
    if (Date.now() - start > ms) return best;
  }
}
```

- **Tricky** wants level 2 exactly; **Expert** wants level ≥ 3.
- The time limit (3.5 s) protects the UI; if it times out the fallback is still a valid unique puzzle, just maybe a different grade.

### 5.2 Why ship 2,000 puzzles instead of generating everything?

Easy puzzles generate quickly, but the time is wasted; and a "Hard" puzzle (level 3-4) from the generator is rarer. The shipped puzzles were generated and graded **offline** with these same functions, so the app opens instantly. The rest are generated live. This is "do slow work ahead of time" thinking.

Data format: `"80653:020508000930000040..."`, an id then 81 digits (`0` for empty). `parse` also accepts `.`, `-`, `_` as blanks, so pasted puzzles from other sites work.

### 5.3 Daily puzzle

```js
const level = WEEK_LEVEL[new Date().getDay()];      // [4,1,2,2,3,3,4]: Sunday hard, Monday easy ... Saturday hard
let h = 0; for (const ch of "2026-10-14") h = (h * 31 + ch.charCodeAt(0)) >>> 0;
const puzzle = DATA[level][h % DATA[level].length];
```

A simple string hash of the date picks the puzzle. Everyone gets the same one, with no server. Difficulty follows the week like newspapers do.

### 5.4 Custom puzzles

The user can paste 81 characters. `loadCustom` checks the format, counts solutions and tells the user: "no solution" or "more than one solution, so it is not a proper sudoku". If valid, it is rated automatically, so the UI can say "Rated Hard (hardest technique: Hidden pair)".

---

## 6. Game state and the UI

### 6.1 `G`

```js
G = { givens, sol, vals, notes, sel, hist, redo, mistakes, hints, assisted, elapsed, over, paused,
      noteMode, hint, hintCells, hintUnits, padDigit, tech, grade, t0, mode, level, key, ... }
```

- `givens` never changes; `vals` is what is on the board; `sol` the answer.
- `hist`/`redo`: undo and redo stacks of snapshots (small: 81 + 81 numbers) pushed by `pushHist()` before each change.
- `assisted` becomes true if you used "Solve" or "Show answer", so it won't count as a clean win.

### 6.2 Entering a number

Key points in `setDigit(d)`:

1. No selected cell → just remember the number for highlighting (`padDigit`), like picking a pen.
2. Given cells cannot change.
3. **Note mode**: toggle the note bit and return.
4. Otherwise set `vals[cell]`, clear its notes, and if `autoClean` is on, remove that digit from the notes of all 20 peers. This is the "smart notes" feature people love.
5. If `d !== sol[cell]` it's a mistake: `mistakes++`; if the "lives" setting is on and you reach the limit, the board locks.
6. `checkWin()`.

Because we know `sol`, correctness is a simple comparison. A real Sudoku (unique solution) only has one valid answer, so this is the same as "doesn't break the rules".

`conflicts()` finds duplicate digits within any unit (for red highlighting) without needing `sol`: group cells by digit per unit; any group with more than one cell is a clash.

### 6.3 Saving the game in progress

```js
function persist() { localStorage.setItem(LS_GAME, JSON.stringify({ ...essential state as arrays... })); }
function resume()  { rebuild G from LS_GAME on load }
```

The whole game saves after each move; when finished (`G.over`) the key is removed. A phone browser reloading a tab, or you accidentally closing it, doesn't lose a half-solved puzzle. `Int8Array` etc. can't go straight into JSON, so convert with `Array.from` and back.

### 6.4 Rendering

`buildBoard()` creates the 81 `<div>` cells once and keeps them in an array `cells`. `render()` loops over them and toggles classes: given, selected, same row/col/box highlight (`hlLines`), same digit highlight (`hlDigit`), conflict, hint, wrong, and draws either the big digit or a 3x3 mini grid of notes. **Create once, update often**, as in Chapter 10.

The number pad shows how many of each digit are left (`padCount`) and greys out a digit once 9 are placed.

Extras: pause (blur the board so you can't peek), timer, mistakes counter, share result text, themes (6 colours, 4 fonts), keyboard support (digits, arrows, `N` notes, `H` hint, `Z`/`Y`).

---

## 7. Common mistakes

| Mistake | What goes wrong | Where we avoid it |
|---|---|---|
| Counting solutions without a limit | Slow on empty puzzles | `limit = 2` |
| Choosing the first empty cell in backtracking | Exponentially slower | Most constrained cell first |
| Grading by clue count | Easy and hard puzzles mixed up | Grade by hardest technique |
| Trusting pasted puzzles | Unsolvable or multiple solutions | `solveAll(…, 2)` check |
| Forgetting to remove candidates from peers after a placement | The solver finds false "singles" | `applyStep` clears peers |
| Rebuilding all 81 cells each render | Slow and loses touch focus | Create once, update classes |
| Saving typed arrays to JSON directly | `{"0":1,"1":0...}` objects | Convert with `Array.from` |
| Generating on the main thread without a time limit | Page freezes | 3.5 s limit and fallback |
| Hints that give away the answer at once | Player learns nothing | 3-stage hint |

---

## 8. Exercises

1. **Easy:** Add a colour palette to `PALS`.
2. **Easy:** Change `WEEK_LEVEL` so Friday is Easy.
3. **Medium:** Print `SDK.humanSolve(grid, true).steps` in the console for a puzzle. Count which techniques appear.
4. **Medium:** Add a "Show candidates only for this cell" option using `candsOf`.
5. **Medium:** Add the technique **Y-Wing**: three cells A, B, C where B and C each see A and share exactly one candidate... (hint: it removes a candidate from cells that see both B and C).
6. **Hard:** Move `generate` into a Web Worker so it can never block the UI.
7. **Hard:** Write a function to count how many different techniques a puzzle needs and use it for a "variety" rating.

---

## 9. Glossary

| Term | Meaning |
|---|---|
| **Unit** | A row, column or 3x3 box |
| **Peers** | The 20 cells that share a unit with a given cell |
| **Candidate** | A digit that could still go in a cell |
| **Bitmask** | A number whose bits stand for yes/no flags |
| **Naked single** | Only one candidate left in a cell |
| **Hidden single** | Only one cell in a unit can hold a digit |
| **Pair/triple** | Two/three cells sharing the same limited set of digits |
| **X-Wing / Swordfish** | Patterns across 2/3 rows and columns |
| **Backtracking** | Try, recurse, undo, try the next |
| **Unique solution** | Exactly one valid filled grid |

---

## 10. Ideas for later

- Killer Sudoku and other variants reusing the units idea.
- Worker-based generation.
- Statistics per level and a streak counter.
- "Learn" mode: a lesson per technique with a puzzle built around it.
