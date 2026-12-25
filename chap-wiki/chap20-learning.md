[[_TOC_]]

# Chapter 20: Patchwork (a "patches" puzzle: cut any shaped board into rectangles sized by their numbers)

> **Who this is for:** a junior developer who knows basic HTML, CSS and JavaScript.
> **Status:** built and tested (mouse drag at phone size, tap to remove, replace by drawing over, win, save and resume). Puzzles were re-checked by a second program. **Finger dragging is not yet tested on a real phone.**
> **Prerequisite:** [Chapter 18](chap18-learning), [Chapter 19](chap19-learning) (masks, symmetries, dragging).
> **Files:** `projects/ch20/{meta.json, body.html, game.css, game.js, puzzles.js}`, tools `tools/genall.js`, `tools/verify.py`, `tools/icon20.py`.

---

## 1. The big picture

### 1.1 What we built

Cover the whole board with **rectangles** (squares count). Every rectangle holds **exactly one number**, and the number is **how many squares** the rectangle covers. Some numbers also have a small **shape hint**: ▭ wide, ▯ tall, □ square.

| Item | Detail |
|---|---|
| Boards | 14 shapes (squares, L, T, plus, ring, house, heart, frame, blob, hourglass, zigzag, cross, big), 84 puzzles, non-square boards with holes |
| Levels | Easy (all hints shown), Normal (half the hints), Hard (no hints, bigger boards) |
| **Options you asked for** | 6 patch colour sets, **5 number marker shapes**, 3 patch corner styles (sharp, rounded, pill), hints on/off, dim broken patches on/off |
| Drawing | drag from one corner to the opposite corner (a dashed preview shows the patch, red if it covers a hole); drawing over old patches replaces them; tap a patch to remove it; **the smallest patch has 2 squares** (no number 1) |
| Other | undo, hint (places one correct patch), clear, pause, timer, best, daily, save and resume, installable |

### 1.2 Why these choices

| Decision | Why | What you give up |
|---|---|---|
| Patches are **rectangles in a list** `[r0,c0,r1,c1]` | A patch is fully described by two corners; no per-square bookkeeping | Overlaps must be handled (we replace) |
| Patches drawn as **absolutely positioned divs** in percent | One div per patch, any size, smooth rounded corners | The divs sit above the squares, so markers need a higher z-index |
| Hints are **extra information** | Uniqueness is proven *without* them, so hiding or showing them never changes the answer | None |
| Board is a **mask** like Chapter 19 | Same generator pattern and the same symmetry code | Shapes must be tileable by the numbers (always true, we build from a tiling) |

---

## 2. How the pieces fit

::: mermaid
flowchart TD
  SH[shape mask] --> PART[random tiling into rectangles, bigger ones preferred]
  PART --> PLACE[put one number in a random square of each rectangle]
  PLACE --> CNT{exact-cover solver: exactly 1 tiling?}
  CNT -- no --> PLACE
  CNT -- yes --> HINT[add shape hints by level]
  HINT --> VER[verify.py second solver]
  VER --> JS[puzzles.js]
:::

---

## 3. Part A: the generator

### 3.1 Build the answer first

Go through the squares in order. At the first uncovered square, pick a random rectangle of **area 2 or more** that has that square as its **top-left corner**, fits inside the mask and covers only free squares. Bigger rectangles are chosen more often (`weight = area^1.3`). Because 1x1 is banned, a square can get stranded, so the search **backtracks** (undo the last rectangle, try another) with a step budget.

### 3.2 Hiding the answer behind numbers

Put each number in a random square of its rectangle. The same tiling with different number positions is a different puzzle, so **retry the positions up to 25 times**, then take a new tiling.

### 3.3 Proving there is only one tiling

The **exact cover** search: for each number list every rectangle that
- has the right area,
- contains that number's square,
- contains no other number,
- lies fully inside the mask.

Then repeatedly choose the number with the **fewest live candidates** and try each one, marking squares as used. Stop at 2 solutions. A number with zero live candidates means a dead end (prune).

### 3.4 Independent check

`tools/verify.py` uses another method: always fill the **first uncovered square (row by row)**, which must be the top-left of its rectangle, and try all rectangles from there. It also re-checks that the stored answer covers every square once, holds one number each, matches its area and respects every hint.

---

## 4. Part B: the game

### 4.1 State and the rules

```js
const area = r => (r[2]-r[0]+1) * (r[3]-r[1]+1);
function rectOk(r) {
  const cs = cellsOf(r); if (cs.some(i => !G.ok[i])) return false;      // hole inside
  const cl = cs.filter(i => G.num[i]);
  if (cl.length !== 1 || G.num[cl[0]] !== cs.length) return false;      // one number, equal to size
  // hint (wide / tall / square) must agree
  return true;
}
const solved = () => covered().size === G.total && G.rects.every(rectOk);
```

Win means every square is covered and every patch is OK. Because the puzzle is unique, that equals the stored answer.

### 4.2 Drawing a patch

Pointer events on the board, with `touch-action: none`:
1. `pointerdown` remembers the start square.
2. `pointermove` computes the **bounding box** of start and current square, sets `G.drag`, and repaints a dashed preview.
3. `pointerup`: if the finger never moved to another square, it was a **tap** (remove the patch, or make a 1x1 on a number 1). Otherwise, add the rectangle if it contains no holes.

### 4.3 Replacing by drawing over

```js
G.rects = G.rects.filter(o => !overlap(o, r)); G.rects.push(r);
```

Two rectangles overlap unless one is entirely left, right, above or below the other.

### 4.4 Rotating the board changes hints

Hints say wide or tall. After a **transpose** a wide patch becomes tall, so the loader swaps hint 1 and 2 when the symmetry includes a transpose (`k & 4`). This is the sort of detail the "all puzzles solved under all 8 symmetries" test catches.

### 4.5 Paint

Each patch gets a colour from the palette by its index, and is dimmed with a diagonal stripe pattern when it breaks a rule (no number, two numbers, wrong size, wrong hint, or a hole). Corner style is only a CSS class.

---

## 5. Mistakes I made

| Mistake | Symptom | Fix |
|---|---|---|
| Banning 1x1 patches with a greedy tiler | Some shapes never produced a tiling | Backtracking tiler; shapes that still gave no unique puzzle (diamond, stairs, arrow) were dropped |
| `transposed` variable deleted by a sloppy edit | Reference error at load | Compute it from the symmetry number |
| Window too short in the test | Mouse drags happened off screen | Taller window |
| Hints stored once for the original orientation | Wrong hint after a transpose | Swap on transpose |

---

## 6. Exercises

1. **Easy:** add a new shape and regenerate.
2. **Easy:** change the patch colours (`PAL`).
3. **Medium:** a "check" button that outlines wrong patches in red instead of dimming.
4. **Medium:** snapping: if the drag ends on a hole, shrink the rectangle to the valid part.
5. **Hard:** two numbers per patch that must add up (a variant). What changes in `count`?
6. **Hard:** non-rectangular patches (L-shapes). What changes in the candidate list?

## 7. Glossary

| Term | Meaning |
|---|---|
| **Shikaku** | The classic name of this puzzle |
| **Exact cover** | Choose pieces so every square is covered exactly once |
| **Bounding box** | The smallest rectangle containing two squares |
| **Live candidate** | A candidate rectangle that does not overlap anything already placed |
| **Mask** | Map of which squares exist |

## 8. Ideas for later

- A tutorial that starts with 3x3.
- Generate a fresh Hard puzzle in the browser.
