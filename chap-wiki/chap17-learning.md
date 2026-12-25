[[_TOC_]]

# Chapter 17: Royal Regions (a "queens" puzzle: one crown per row, column and colour region, with a generator that proves one answer)

> **Who this is for:** a junior developer who knows basic HTML, CSS and JavaScript.
> **How to read it:** idea in plain words first, then the real code, then the mistakes.
> **Status:** built and tested (phone-size screen, taps, all puzzles re-checked by a second program). Not yet played on a real phone by the site owner.
> **Prerequisite:** [Chapter 14](chap14-learning) (the kit), [Chapter 16](chap16-learning) (offline generator, symmetries).
> **Files:** `projects/ch17/{meta.json, body.html, game.css, game.js, gen.js, puzzles.js}`, tools `tools/genall.js`, `tools/verify.py`.

---

## 1. The big picture

### 1.1 What we built

An N x N board is cut into N coloured regions. Put **one crown in every row, every column and every region**, and **no two crowns may touch**, not even diagonally. That is all, and it takes real logic.

| Item | Detail |
|---|---|
| Sizes | 5x5 up to 10x10 (204 puzzles in total) |
| Variety | 8 symmetric versions of each puzzle (flip rows, flip columns, transpose) |
| **Options you asked for** | **10 icons** (crown, star, heart, flower, cat, gem, rocket, bee, apple, chess queen), **4 colour sets** including a colour-blind friendly one, optional region letters |
| Helpers | tap once for a cross (a "not here" note), twice for the icon, third time clears; squares an icon rules out are dimmed; wrong icons turn red |
| Other | undo, hint, pause, timer, best per size, daily puzzle, save and resume, installable app |

### 1.2 Why these choices

| Decision | Why | What you give up |
|---|---|---|
| Icon is a **setting**, not part of the puzzle | The rule is about "a mark in a square". The picture is only paint, so changing it never changes the puzzle | None |
| Puzzles are **made offline** and embedded | Making a *unique* 10x10 takes about 2.5 s each; players should not wait | A fixed set. `gen.js` is shipped too, so more could be made in the browser |
| Only **8 symmetries** | Flips and transpose keep regions connected and crowns non-touching. Shuffling rows would break the touching rule | 8 versions, not thousands |
| Region colours from a **palette list** | Colour is paint again. The colour-blind palette is chosen so neighbours differ in lightness too | One more setting to test |

---

## 2. How the pieces fit

::: mermaid
flowchart TD
  GEN[gen.js QGEN: crowns, grow regions, repair until unique] --> PJ[puzzles.json]
  PJ --> VER[verify.py: separate solver counts solutions]
  PJ --> JS[puzzles.js PUZ by size]
  JS --> LOAD[load size idx tseed]
  LOAD --> SYM[symmetry: 1 of 8]
  SYM --> G[G: region, sol, marks]
  G --> PAINT[paint: region colour, borders, icon / cross / dim]
  TAP[tap] --> ACT[cycle mark] --> G
  ACT --> WIN{conflicts none and N icons?}
:::

---

## 3. Part A: the generator (`gen.js`)

### 3.1 Counting answers (the heart of everything)

The solver places one crown per row, left to right by row, remembering which columns and regions are used. It **stops at 2**, because we only care whether there is exactly one.

```js
function count(N, region, limit, found) {
  let n = 0; const cols = new Array(N).fill(-1);
  function rec(r, colMask, regMask) {
    if (n >= limit) return;
    if (r === N) { n++; if (found && n === 1) found.push(cols.slice()); return; }
    for (let c = 0; c < N; c++) {
      if (colMask >> c & 1) continue;                          // column used
      if (r > 0 && Math.abs(cols[r - 1] - c) <= 1) continue;   // touches the crown in the row above
      const g = region[r * N + c]; if (regMask >> g & 1) continue; // region used
      cols[r] = c; rec(r + 1, colMask | 1 << c, regMask | 1 << g); cols[r] = -1;
    }
  }
  rec(0, 0, 0); return n;
}
```

Notes for a junior:
- Because there is exactly **one crown per row**, the search only needs "which column in this row", so the search tree is tiny.
- "Touching" only needs a check against the **row above** (same column or one column either side), because a crown in the same row is already impossible.
- `colMask` and `regMask` are **bitmasks**: bit `c` set means column `c` is taken (see Chapter 11).

### 3.2 Making a puzzle

1. Pick a random valid crown layout (`randomCrowns`).
2. **Grow** N regions, one from each crown, by adding random neighbouring squares until the board is full.
3. Count answers. Almost always there is more than one for N of 8 or more.
4. **Repair loop:** ask the solver for a *wrong* answer. Move one of its crown squares into a neighbouring region (only if the region it leaves stays in one piece). That kills that wrong answer. Repeat until only the intended answer survives.

This "find a counter-example, then remove it" idea is called **counterexample-guided repair**. It was my second attempt: the first one (just retry random regions) almost never succeeded for big boards.

---

## 4. Part B: the game (`game.js`)

### 4.1 State

`G = { N, region[], sol[], mark[], hist[], secs, hints, done, paused }`. `mark[i]` is 0 empty, 1 cross, 2 icon.

### 4.2 The three-state tap

```js
G.mark[i] = (G.mark[i] + 1) % 3   // order can be swapped in settings (icon first)
```

### 4.3 Checking the rules while you play

For every pair of icons: same row, same column, same region, or neighbours (row difference at most 1 **and** column difference at most 1) means both icons turn red. You win when there are exactly N icons and no red ones. Because the puzzle is unique, "no rule broken with N icons" is the same as "equals the solution".

### 4.4 Paint is separate from rules

```js
const ICONS = { crown:'👑', star:'⭐', heart:'❤️', ... };
span.textContent = ICONS[st.icon]
```

The icon and palette come from `st` (the saved settings). Changing a setting calls `paintAll()` only; the puzzle and your progress are untouched.

### 4.5 "Dim squares an icon rules out"

For each placed icon, the squares in its row, column, region and its eight neighbours get a faint dot. It is a helper for beginners and can be switched off.

---

## 5. Mistakes I made (so you can skip them)

| Mistake | Symptom | Fix |
|---|---|---|
| Random region growth only | No unique puzzle for N of 8 or more | Counterexample repair loop |
| Moving a square out of a region without checking it stays connected | Regions in two pieces | `connectedWithout` check |
| Thick region lines drawn on every edge | Ugly grid | Thick line only where the neighbour is another region; thin faint lines elsewhere |
| Checking "touching" against all crowns | Slower and bug-prone | Only compare with the row above in the solver |

---

## 6. Exercises

1. **Easy:** add an 11th icon in `ICONS` and the settings list.
2. **Easy:** add a fifth colour palette.
3. **Medium:** show "crowns placed / N" in the stats.
4. **Medium:** add a hint that explains *why* (for example "this region only has squares in two rows").
5. **Hard:** write a human-style solver (region confined to a row or column rules out the rest of that row) and grade puzzles by the techniques needed.
6. **Hard:** make a "two crowns per row" variant (Star Battle 2). What changes in `count`?

## 7. Glossary

| Term | Meaning |
|---|---|
| **Region** | A connected coloured group of squares, one crown inside |
| **Bitmask** | A number used as a row of on/off switches |
| **Counterexample repair** | Find a wrong answer, change the puzzle so it is no longer an answer, repeat |
| **Unique solution** | Exactly one valid layout |
| **Symmetry** | Flip or transpose that keeps all rules true |

## 8. Ideas for later

- Generate fresh puzzles in the browser with `QGEN.make` on a "New random" button (about 2.5 s at 10x10, so use a Web Worker).
- Irregular boards with holes (like Chapters 19 and 20).
