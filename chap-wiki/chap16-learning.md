[[_TOC_]]

# Chapter 16: Killer Sudoku (Sudoku plus arithmetic cages, with an offline puzzle generator that proves every puzzle has one answer)

> **Who this is for:** a junior developer who knows basic HTML, CSS and JavaScript and wants to understand *why* this game is built the way it is.
> **How to read it:** each section starts with the idea in plain words, then shows the real code, then lists the mistakes I made or would expect you to make.
> **Status:** built and tested (desktop and phone-size screens, touch taps). Not yet played on a real phone by the site owner.
> **Prerequisite:** [Chapter 11](chap11-learning) (Sudoku, bitmasks, peers), [Chapter 14](chap14-learning) (the kit), [Chapter 15](chap15-learning) (daily seed, PWA).
> **Files:** `projects/ch16/{meta.json, body.html, game.css, game.js, puzzles.js}`, the generator `tools/gen.py`, the checker `tools/verify.py`, the icon maker `tools/icon16.py`.

---

## 1. The big picture

### 1.1 What we built

Killer Sudoku: the usual Sudoku rules (1 to 9 once in every row, column and 3x3 box), **plus** the board is divided into dotted **cages**. The small number in a cage's corner is the **sum** of its digits, and a digit **never repeats inside a cage**. There are very few starting digits, so you must reason with arithmetic.

| Item | Detail |
|---|---|
| Levels | Easy, Normal, Hard (24 + 24 + 12 base puzzles), plus a **Daily** puzzle (same for everyone on the same UTC date) |
| Variety | Each base puzzle is shown in one of 8 symmetric versions (flip / transpose), chosen at random |
| Helpers | Tap a cage square: the info bar shows the cage's sum, size, still-needed sum and **every digit set that can make it** (impossible sets are crossed out as you place digits) |
| Notes | Pencil notes, **Fill notes** (uses both Sudoku rules and cage sums), clear notes when you place a digit |
| Mistakes | Live conflict colouring (row/column/box/cage), a cage sum label turns red if broken and green when complete, a **Check** button that compares with the answer |
| Other | Undo (200 steps), Hint (reveals one square), pause (hides the board), timer, best time per level (only without hints), light/dark, sound |
| Save | The game in progress is saved every few seconds and on every move, and resumed on reload |
| App | Installable (PWA), like Chapter 15 |

### 1.2 Why these choices

| Decision | Why | What you give up |
|---|---|---|
| **Make puzzles offline in Python and embed them** | Making a *unique* killer puzzle is expensive (a solver has to prove no second answer exists). Doing it once on a computer keeps the page fast and the puzzles guaranteed | A fixed set (60 base x 8 versions); to get more, run the generator again |
| **Prove uniqueness with a solver** | A puzzle with two answers is unfair: you can be "right" and still be told you are wrong | Generation cost; the Hard level takes minutes |
| **Store only the solution and the cage map** | Sums are *computed* from the solution when the puzzle loads, so they can never disagree with it | We trust the generator for uniqueness (that is why it is double-checked) |
| **A one-square cage is a given digit** | In printed Killer Sudoku a 1-cell cage shows its own digit. It is the natural "starting clue" | None |
| **Cells are built once and repainted** | 81 elements rebuilt on every keypress is wasteful and loses focus | A `paint(i)` function that must cover every visual state |
| **Cage outline by CSS classes** | Each square gets `cT cR cB cL` when a *different* cage is on that side; CSS draws a dashed line only there | The outline looks like dashes inside each square, not one continuous shape (accepted) |
| **Built on the kit** | `store`, `ui`, `rng`, `sfx`, `settings`, `pwa`, `hook` were already written and tested | The kit's conventions |

---

## 2. How the pieces fit

::: mermaid
flowchart TD
  GEN[tools/gen.py: solution + cages + uniqueness proof] --> JSON[puzzles.json]
  JSON --> VER[tools/verify.py: independent plain solver, must find exactly 1]
  JSON --> JS[puzzles.js: PUZ easy/normal/hard]
  JS --> LOAD[load level idx tseed]
  SEED[random or daily seed] --> LOAD
  LOAD --> SYM[transformMap: 1 of 8 symmetries]
  SYM --> G[G state: sol, cid, cages, sums, v, nt, hist]
  G --> BUILD[buildBoard: 81 cells + cage borders]
  G --> PAINT[paint i: classes + sum label + digit or notes]
  INPUT[tap / keys / pad] --> ACT[setDigit, undo, hint, autoNotes]
  ACT --> G
  ACT --> SAVE[persist to localStorage]
  ACT --> WIN{solved?}
:::

Rule of thumb: **`G` is the single source of truth. `paint` reads `G`; actions change `G`.**

---

## 3. Part A: the generator (`tools/gen.py`)

This part runs once on a computer. It is a good example of "do the expensive thinking offline".

### 3.1 Step 1: a random complete Sudoku (the solution)

A backtracking fill with randomised digit order, using three bitmasks (row, column, box) to see which digits are free in O(1):

```python
ok = FULL & ~(rows[r] | cols[c] | boxes[b])      # digits not used yet in this row, column and box
ds = [d for d in range(9) if ok >> d & 1]; rng.shuffle(ds)
```

`FULL = 0x1FF` is nine 1-bits. Shuffling the digit order is what makes every seed give a different grid. The same random generator is seeded, so a puzzle can be reproduced from its seed.

### 3.2 Step 2: cut the board into cages

```python
for s in cells (shuffled):
    if already in a cage: continue
    size = weighted pick (e.g. easy: 1:2  2:6  3:5  4:1)
    grow the cage from s by adding neighbours (up, down, left, right)
        that are not in another cage
        AND whose solution digit is not already in this cage     # the "no repeat" rule
```

Two rules are enforced **while growing**: the cage stays connected (we only add orthogonal neighbours), and it never contains the same digit twice. The weights decide the style: Easy uses small cages, Hard uses bigger ones (sizes 2 to 5).

Leftover squares that cannot grow become 1-square cages. Those are the starting digits.

### 3.3 Step 3: the sums come free

```python
sums = [sum(sol[c] for c in cage) for cage in cages]
```

We know the solution, so the sums are just additions. The puzzle is "the cage map plus the sums". The solution is kept only so the game can check you and give hints.

### 3.4 Step 4: prove there is exactly one answer (the important bit)

A random cage map often allows **more than one** valid grid. The solver counts solutions up to 2 (it stops as soon as it finds a second one). If it finds two, we **repair**: take a square where the two answers disagree and make it its own 1-square cage (a revealed digit), then test again.

The solver has two layers.

**(a) Propagation: deductions that never guess.** Repeat until nothing changes:

1. **Cage pruning.** Each square has a bitmask of possible digits (`cand`). For a cage with `k` unknown squares that must add up to `rest`, look at every digit set of size `k` summing to `rest` (precomputed in `COMBOS`), drop sets that clash with digits already in the cage, and keep only digits that appear in some surviving set. If no set survives, this branch is impossible.

   ```python
   for cm in COMBOS.get((k, rest), []):
       if cm & fixed: continue          # uses a digit that's already placed in this cage
       union |= cm
   cand[c] &= union & ~fixed
   ```

   Example: 2 squares adding to 17 can only be {8,9}. So both squares can only be 8 or 9 and nothing else, before you even look at the rest of the board.

2. **Naked single.** A square with one candidate removes that digit from its peers (same row, column, box).
3. **Hidden single.** If a digit fits in only one square of a row, column or box, it goes there.

**(b) Search: only when stuck.** Pick the square with the fewest candidates (the "minimum remaining values" rule), try each digit on a copy of the board, recurse, and count solutions. Because propagation is strong, most easy puzzles need almost no search (median 7 search nodes), whereas Hard ones need about a thousand.

```python
n, sols, nodes = unique(cages, sums)      # n = 1 means unique
```

### 3.5 The repair step, and the bug it caused (a real story)

My first repair step simply removed the differing square from its cage. That is wrong when the square was in the **middle** of the cage: the rest of the cage splits into two separate pieces that are not touching, and a disconnected cage is not a legal Killer Sudoku cage. The solver could not notice because the sums were still consistent, so the puzzles were *unique* but *wrong-looking*.

I found it when a test in the browser checked each cage for connectivity (15 broken cages in one puzzle). The fix: after removing the square, compute the **connected components** of what is left and turn every piece into its own cage:

```python
pieces = components(old)
if len(pieces) > 1:
    old[:] = pieces[0]
    for pc in pieces[1:]: cages.append(pc); ...
```

Splitting a cage only *adds* information, so uniqueness is never lost. Then the whole set was regenerated.

**Lesson:** a test that checks the rules of the *output* (connected, no repeats, unique) catches bugs that a test of the code path cannot. Test the product, not just the function.

### 3.6 Levels

| Level | Cage sizes | Starting digits (1-square cages), in the puzzles | Cages (avg) | Solver search nodes (median / max) |
|---|---|---|---|---|
| Easy | mostly 2 and 3 | 7 to 16 | 39.8 | 7 / 2,573 |
| Normal | 1 to 5 (mostly 2 to 4) | 5 to 8 | 33.1 | 242 / 13,141 |
| Hard | 2 to 5, bigger | 2 to 4 | 29.7 | 1,019 / 13,717 |

**Honest note:** difficulty here is an *approximation* from the number of starting digits, cage sizes and the solver's effort. It is not a true "which human technique is needed" grade like Chapter 11's solver. A "Normal" can feel hard and a "Hard" can feel easy. Grading Killer puzzles by technique (cage combinations, innie/outie sums) is a good project for later.

### 3.7 Double-checking with a different solver (`tools/verify.py`)

The generator's proof depends on its own solver being right. If the propagation wrongly *removed* a valid candidate, the solver could report "one answer" while a second one exists. So a second, **deliberately simple** solver checks every puzzle: plain row-by-row backtracking, only the basic rules, with a partial-sum bound. It must also find exactly one answer. It also asserts that every cage is connected and has no repeated digit, and that the solution is a valid Sudoku.

All 24 Easy and 24 Normal puzzles passed. The simple solver is too slow for Hard, so `tools/verify2.py` (the same idea, but it always tries the square with the fewest options) checked all 12 Hard puzzles: each has exactly one solution.

A bug in the checker itself, for the record: inside it I reused the variable name `n` (number of cages) as a loop variable for neighbouring squares, so the next line built arrays of the wrong length. Python does not scope loop variables to the loop. Use distinct names, and run the checker on a known case first.

---

## 4. Part B: the game (`game.js`)

### 4.1 Tables built once

```js
const PEERS = ...                  // for each square, the 20 squares that share a row, column or box
const COMBOS = {};                 // COMBOS[n][s] = every set of n DIFFERENT digits 1..9 adding up to s
```

`COMBOS` is built with a tiny recursive function (choose digits in increasing order so each set appears once). For example `COMBOS[2][17] = [[8, 9]]` and `COMBOS[3][7] = [[1,2,4]]`. Both the info bar and Fill notes use it. The tables are small (for 4 digits summing to 15 there are only a handful of sets), so we build them once at start-up.

### 4.2 Loading a puzzle

```js
function load(level, idx, tseed, daily) {
  const p = PUZ[level][idx], map = transformMap(rng.mulberry(tseed)), { sol, cid } = applyMap(p, map);
  const n = Math.max(...cid) + 1, cages = Array.from({ length: n }, () => []);
  cid.forEach((c, i) => cages[c].push(i));
  const sums = cages.map(cg => cg.reduce((a, i) => a + sol[i], 0)), first = cages.map(cg => Math.min(...cg));
  // 1-square cage = given digit
  cages.forEach(cg => { if (cg.length === 1) { v[cg[0]] = sol[cg[0]]; given[cg[0]] = true; } });
  ...
}
```

- `PUZ[level][idx]` holds `{s, c}`: `s` is 81 digits (the solution) and `c` is 81 letters (a cage id per square, using a 64-letter alphabet).
- `first[cage]` is the smallest index in the cage, which is its top-left square in reading order; that is where the sum label is drawn.
- `tseed` picks the symmetry. The daily puzzle uses the date as the seed, so everyone sees the same puzzle in the same orientation; the saved game stores `level, idx, tseed`, so it is rebuilt exactly on reload and only your digits and notes are stored.

### 4.3 Making variety safely: the 8 symmetries

I first wanted to shuffle rows and columns (like in my Chapter 11 puzzle tricks). It looked fine in the code but broke the cages: swapping two rows inside a band tears apart a cage that spans those rows, and relabelling digits breaks the sums. The only transformations that keep **all three** of Sudoku rules, sums and connected cages are the symmetries of a square:

```js
const k = Math.floor(r() * 8), fr = k & 1, fc = k & 2, T = k & 4;   // bit 0: flip rows, bit 1: flip columns, bit 2: transpose
for each square: if (fr) rr = 8 - rr; if (fc) cc = 8 - cc; if (T) [rr, cc] = [cc, rr];
```

Eight variants per puzzle. I caught this with the same cage-connectivity test (run over all 60 puzzles under a random transform) that had passed on the identity transform.

### 4.4 The board and cage outlines

```js
if (!same(r - 1, c)) el.classList.add('cT');      // different cage above (or board edge): draw a dashed top line
if (!same(r, c + 1)) el.classList.add('cR');
...
```

```css
.kc::before { content:""; position:absolute; inset:3px; pointer-events:none; border:0 dashed var(--kcage); }
.kc.cT::before { border-top-width:2px }  /* and R, B, L */
```

A pseudo-element sits slightly inside each square, with only the sides that touch another cage turned on. The thick Sudoku box lines are real borders on squares in columns 2, 5 and rows 2, 5.

Font sizes are set from the board width in JS (`--fs = width / 9 * .62`), and everything inside (digits, sums `.36em`, notes `.26em`) is in `em`, so the board scales to any screen.

### 4.5 Painting: one function, every state

`paint(i)` builds the class list from state: selected, same cage as the selection (amber tint), peer (same row/col/box), same digit as the selection, given, conflict, wrong-after-Check. Then the content: the sum label (if this is the cage's first square), then either the digit or the 3x3 note grid. It compares with the last HTML (`el._h`) and writes only when it changed.

```js
function conflict(i) {      // does this digit break a row, column, box or cage?
  for (const p of PEERS[i]) if (G.v[p] === d) return true;
  for (const j of cage) if (j !== i && G.v[j] === d) return true;      // repeat in cage
  if (sum > target) return true;                                       // too big
  if (filled === cage.length && sum !== target) return true;           // full but wrong
}
```

Cage sum colours: `cageState(k)` returns `bad` if there is a repeat or the sum is exceeded or a full cage is wrong, `ok` when full and right.

**Important subtlety:** "Show mistakes as I type" shows *rule conflicts* only. It does **not** reveal wrong digits that do not yet break any rule (that would be a free hint). The **Check** button compares with the stored solution and marks every wrong square red.

### 4.6 The cage helper (the teaching feature)

```js
const all = combosOf(cg.length, G.sums[k]);                         // every digit set for this cage
all.map(c => '<span class="combo' + (placed.every(p => c.includes(p)) ? '' : ' dim') + '">' + c.join('') + '</span>')
```

Select a cage and you see e.g. `16 · 4 squares` with pills `1249 1258 1267 1348 1357 1456 2347 2356`. As you place digits, the sets that cannot work get crossed out. A big part of real Killer solving is exactly this: **memorise the sets** (2 squares = 3 is {1,2}; 3 squares = 6 is {1,2,3}; 4 squares = 10 is {1,2,3,4}, and so on).

### 4.7 Fill notes

A digit stays a note if (1) no peer holds it, and (2) at least one digit set of the cage that does not clash with placed cage digits contains it.

```js
for (const c of combosOf(left, need)) if (placed.every(p => !c.includes(p))) c.forEach(d => okm |= 1 << d);
G.nt[i] = m & okm;
```

`left` = cage squares still empty, `need` = sum still needed. Notes are stored as a **bitmask per square** (bit `d` set means note `d`), exactly like Chapter 11, so toggling a note is `nt ^= 1 << d`.

### 4.8 Actions, undo and hints

- `snap()` pushes a copy of `v` and `nt` before every change (max 200). Undo pops one. Hints are inside the snapshot so undoing a hint also gives the "hint" back.
- `hint()` fills the selected square with the true digit (or a random wrong/empty one if nothing is selected or it's already right) and counts it. Best times only count games with 0 hints.
- Placing a digit clears that digit from the notes of its peers if "Clear notes when I place a digit" is on.
- `win` is checked after every change with `solved()` (every square equals the stored answer). We compare with the stored solution rather than "no conflicts", because the puzzle is proven unique, so "equals the solution" and "obeys all rules" are the same thing.

### 4.9 Timer and save

The timer uses a 250 ms `setInterval` accumulating real elapsed milliseconds (`G.acc`), so slow tabs do not drift, and it is **ignored when the tab is hidden** or the gap is over 3 s (a sleeping phone). The game is saved on every change, every 5 seconds, and on `visibilitychange`. When loading we **validate** the saved arrays (length 81, digits 0..9) and fall back to a new game if anything is wrong.

### 4.10 Input

- Board: `pointerdown` selects a square. This is simple and works for mouse and touch (the squares are not inside a scroll area, so none of the Chapter 12 ghost-click trouble applies).
- Number pad: buttons with `data-act="digit"` handled by the kit's single delegated click handler. `touch-action: manipulation` on buttons stops double-tap zoom.
- Keyboard: 1-9, Backspace/Delete, arrows, N, Z, H, P.

---

## 5. Testing (what was actually run)

A Playwright script (headless Chromium, phone-size screen with touch) did the following:

- For all 60 base puzzles under random symmetries: cages are connected and contain no repeated digit, rows/columns/boxes of the solution are valid.
- Tapped a square, entered a wrong then a right digit, checked the info bar, notes on/off, undo, Fill notes.
- Filled the whole board through the test hook, checked the win overlay, the best-time record and that the saved game is cleared.
- Daily puzzle starts and a reload resumes the saved game.

`KIT.hook({...})` exposes `G`, `load`, `select`, `setDigit`, `hint`, `undo`, `autoNotes`, `PUZ`, `solved` as `window.__g` for exactly this.

Not tested: a real iPhone, and a human playing a whole Hard puzzle by logic alone.

---

## 6. Common mistakes

| Mistake | What goes wrong | Where we avoid it |
|---|---|---|
| Random cages without a uniqueness check | A puzzle with two answers; the "right" answer is marked wrong | Solver counts to 2, repair loop |
| Removing a middle square from a cage | The remaining cage is in two pieces | `components()` after any split |
| Relabelling digits to make variants | Cage sums no longer match | Only the 8 square symmetries |
| Swapping rows inside a band for variants | Cages torn apart | Same |
| Re-using a variable name in two loops (Python) | Silent wrong array sizes | Distinct names, and a test on a known case |
| Showing wrong-but-legal digits as errors | Free hints | Live check = rule conflicts only; Check button for the answer |
| Rebuilding 81 elements per key | Slow, loses focus | `paint(i)` with an HTML diff |
| Trusting saved data | Crash after an update | Validate on load |
| Counting a tab left open as playing time | Absurd times | Ignore hidden tab and gaps over 3 s |
| Calling difficulty exact | Players disagree | Said plainly: it is an approximation |

---

## 7. Exercises

1. **Easy:** Add a 4th level "Gentle" by changing the cage weights in `LEVELS` and generating a few puzzles.
2. **Easy:** Change the sum label size (`.36em` in `game.css`) and the cage dash colour.
3. **Medium:** Make the info bar also show the *minimum and maximum* sum for the cage size (e.g. 2 squares: 3 to 17).
4. **Medium:** Add a "show cage combinations only for sets that fit the notes" mode.
5. **Medium:** Add the classic 45-rule: every row, column and box adds to 45. For a row of cages that fits fully inside, the **innie/outie** trick says the leftover square equals `45 - sum of the full cages`. Show it as a hint.
6. **Hard:** Grade puzzles by *technique*: write a human-style solver (cage combinations, hidden singles, 45 rule) and label a puzzle by the hardest step needed.
7. **Hard:** Make the generator write `puzzles.js` for 500 puzzles, and add a "new set" check so the same puzzle is not served twice in a row.

---

## 8. Glossary

| Term | Meaning |
|---|---|
| **Cage** | A connected group of squares with a target sum, digits never repeating |
| **Given** | A square whose digit is shown from the start (here: a 1-square cage) |
| **Candidate** | A digit that could still go in a square (stored as a bit) |
| **Propagation** | Deductions that follow from the rules without guessing |
| **Naked / hidden single** | A square with one candidate / a digit with one place in a unit |
| **MRV** | "Minimum remaining values": try the square with the fewest options first |
| **Unique solution** | Exactly one valid grid; the proof is a search that finds no second one |
| **Symmetry** | A move (flip, rotate, transpose) that maps a valid board to a valid board |
| **Connected component** | A group of squares reachable from each other by orthogonal steps |
| **Innie / outie** | Killer trick: compare cage sums with the 45 of a row, column or box |

---

## 9. Ideas for later

- A technique-based difficulty grade (exercise 6).
- More puzzles generated in the background in a Web Worker, with a "generate a fresh one" button.
- A "tutorial puzzle" that teaches the cage-combination sets one at a time.
- Share a puzzle by its level, index and `tseed`.
