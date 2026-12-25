[[_TOC_]]

# Chapter 19: Trail (a "zip" puzzle: one path through every square, on boards of any shape)

> **Who this is for:** a junior developer who knows basic HTML, CSS and JavaScript.
> **Status:** built and tested with a desktop mouse at phone size (drag, fast swipe, rub back). Puzzles were re-checked by a second program. **Finger dragging is not yet tested on a real phone.**
> **Prerequisite:** [Chapter 16](chap16-learning), [Chapter 18](chap18-learning).
> **Files:** `projects/ch19/{meta.json, body.html, game.css, game.js, puzzles.js}`, tools `tools/genall.js`, `tools/verify.py`, `tools/icon19.py`.

---

## 1. The big picture

### 1.1 What we built

Draw **one line** that starts at **1**, passes the numbers in order, visits **every square exactly once** and finishes on the last number. **Thick walls** cannot be crossed. The board is **not a square**: it can be a heart, a plus, a ring, a donut, a house and more.

| Item | Detail |
|---|---|
| Boards | 21 shapes (snake, L, T, U, hill, steps, S, house, pyramid, H, C, pentagon, hammer, plus, ring, heart, cross, zigzag, blob, frame, donut), 84 puzzles |
| **Options you asked for** | 6 trail colour sets, line / tinted squares / both, **5 number marker shapes** (circle, rounded square, diamond, hexagon, star), square / rounded / round cells |
| Drawing | drag with finger or mouse, drag back to rub out, or tap the next square; tap a square on your line to cut back to it |
| Keyboard / buttons | **arrow keys or W A S D** (and on-screen arrow buttons for phones) move the end of the line one square; moving back rubs out |
| Other | undo, hint (extends your line 3 steps along the true path), clear, pause, timer, best per level, daily, save and resume, installable |

### 1.2 Why these choices

| Decision | Why | What you give up |
|---|---|---|
| **Board = a mask** (list of rows, `#` playable, `.` hole) | One generator and one game for every shape. A new shape is just 6 lines of text | Shapes must allow a path (see 3.1) |
| Cells have a **grid index** `r*W+c` for the *bounding box* | Neighbours are simple arithmetic; holes are just cells nobody can enter | Some wasted array slots |
| **Walls as a set of "a,b" strings** | Easy to look up in both the solver and the game | Strings are slower than numbers (fine at this size) |
| Walls are added **only when needed** | Waypoints alone often leave several paths; a wall removes exactly one alternative | Slightly more code |
| Symmetry works on **non-square** boards | Transpose swaps width and height | `symmap` returns the new width and height |

---

## 2. How the pieces fit

::: mermaid
flowchart TD
  SH[shape mask] --> HAM[random Hamiltonian path]
  HAM --> WP[waypoints every ~4th square]
  WP --> CNT{solver finds 2 paths?}
  CNT -- yes --> WALL[wall on an edge only the other path uses]
  WALL --> CNT
  CNT -- no, exactly 1 --> MIN[remove walls and waypoints while still unique]
  MIN --> LV[easy / normal: add clues back]
  LV --> VER[verify.py second solver]
  VER --> JS[puzzles.js]
:::

---

## 3. Part A: the generator

### 3.1 A path through every square: does one even exist?

Colour the board like a chess board. A path alternates colours, so the counts of the two colours may differ by **at most 1**. My first set of shapes failed this test (a diamond has 16 of one colour and 9 of the other). Lessons:

- shapes that are **mirror symmetric with an even width** are always balanced, but some still have no path (two-wide spines), so I **tested every shape** by trying to find a path;
- the generator simply skips shapes without one.

### 3.2 Finding a random path

Randomised depth-first search that prefers squares with few free neighbours (Warnsdorff's idea: do the awkward squares first), with a step budget.

### 3.3 Counting paths (the uniqueness proof)

```js
function solve(g, wp, walls, limit, budget) {
  // DFS from waypoint 1; may only enter a numbered square if it is the NEXT number
  // pruning at every step:
  //   1. all unvisited squares must still be reachable from the head
  //   2. every unvisited square needs at least 2 free neighbours (the end square needs 1)
}
```

Those two prunings cut the search from impossible to almost instant. Stops at `limit` (2).

### 3.4 Making it unique with walls

If two paths exist, take the other one, pick a connection **it uses but the true path does not**, and put a wall there. That wall cannot hurt the true path, and it kills the alternative. Repeat. Then try removing every wall and waypoint one by one (**greedy minimising**) and keep the removal if the puzzle is still unique.

Levels: **Easy** puts clues back until about N/3 waypoints, **Normal** about N/5, **Hard** keeps the minimum (as few as 2 clues with no walls on some shapes).

### 3.5 Independent check

`tools/verify.py` re-checks each puzzle with its own solver (different data structures, different pruning). I also removed each clue in turn and confirmed the puzzle became ambiguous, which proves Hard puzzles really are minimal.

---

## 4. Part B: the game

### 4.1 State

`G = { W, H, ok[], wp[], num[], walls:Set, path:[cells], sol, ... }`. The **path is a list of cell indexes**. Everything (line, colours, win) comes from that list.

### 4.2 The rule for adding a square

```js
function canPush(c) {
  const P = G.path, head = P[P.length-1];
  if (!G.ok[c] || P.includes(c) || !adj(head, c) || wallBetween(head, c)) return false;
  if (G.num[head] === G.wp.length) return false;             // last number is the finish
  if (G.num[c] && G.num[c] !== reached() + 1) return false;  // numbers in order
  return true;
}
```

Going back one square just pops the list (that is the "rub out").

### 4.3 Dragging that does not skip squares

A fast swipe jumps many pixels between two `pointermove` events. So the code **samples along the straight line** between the old and new finger positions every quarter of a cell and tries each square in turn:

```js
for (let i = 1; i <= n; i++) { const c = cellAt(x0+(x-x0)*i/n, y0+(y-y0)*i/n); stepTo(c); }
```

To find the square under the finger it uses **geometry** (`(x - left) / width * W`) rather than `elementsFromPoint`, which is faster and works with holes.

`touch-action: none` on the board stops the page scrolling while you draw.

### 4.4 Drawing the line

An SVG on top of the grid, with `viewBox="0 0 W H"` so one unit is one square. Each step is a separate `<line>` with a colour made from the step number: `hsl(hue from palette, ...)`. That gives a smooth colour fade along the trail for free.

### 4.5 Number markers in five shapes

One element, one CSS class: `circle`, `square`, `diamond` and `hex` use `clip-path: polygon(...)`; the star is a 10-point polygon. Sizes use `calc(var(--fs) * k)`.

---

### 4.6 Arrow keys

```js
function move(dr, dc) {
  // first press puts you on square 1; later presses try the neighbour in that direction
  const t = (row+dr)*W + (col+dc); stepTo(t);   // same rule as dragging, so walls and order still apply
}
```

The same `stepTo` is used by dragging, tapping and keys, so the rules live in one place. `preventDefault()` stops the page scrolling on arrow keys.

---

## 5. Mistakes I made

| Mistake | Symptom | Fix |
|---|---|---|
| Shapes with unbalanced chess-board colours | Generator found no path | Test every shape; choose balanced ones |
| `KIT.el('div', {}, otherElement)` | Text "[object HTMLElement]" in the cells | `el()` takes text only; use `appendChild` |
| `font-size` and `width` in `em` on the same element | Marker 11 pixels wide | Size from the board's `--fs` variable |
| Only checking the square under the finger | Fast swipes lose squares | Sample along the movement |
| Test script with a short window | Mouse clicks off screen, "didn't win" | Taller test window |

---

## 6. Exercises

1. **Easy:** add a new shape (a letter) to `SHAPES`, run `node tools/genall.js`, and check it appears in the picker (add a label in `SHAPE_LABEL`).
2. **Easy:** a new palette (`PALETTES` holds `[hue start, hue end, saturation, lightness]`).
3. **Medium:** make the hint only *highlight* the next square instead of extending the path.
4. **Medium:** show a counter "squares left" as a progress bar.
5. **Hard:** teleport pairs (two squares joined by a tunnel). What changes in `solve` and `canPush`?
6. **Hard:** add diagonal moves as an option. Which pruning rules stop being true?

## 7. Glossary

| Term | Meaning |
|---|---|
| **Hamiltonian path** | A path that visits every square exactly once |
| **Mask** | A map of which squares exist |
| **Waypoint** | A numbered square the path must pass in order |
| **Warnsdorff rule** | Visit the square with the fewest onward moves first |
| **Pruning** | Stop searching a branch as soon as it cannot work |
| **Parity** | Chess-board colour; a path alternates between the two |
| **viewBox** | SVG's own coordinate system, independent of pixels |

## 8. Ideas for later

- Random blob boards generated on the fly.
- Share a puzzle by shape, level, index and `tseed`.
