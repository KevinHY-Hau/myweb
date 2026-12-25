[[_TOC_]]

# Chapter 14: 2048 (a sliding-tile puzzle built on the shared "kit")

> **Who this is for:** a junior developer who knows basic HTML, CSS and JavaScript and wants to understand *why* this game is built the way it is.
> **How to read it:** each section starts with the idea in plain words, then shows the real code from `projects/ch14/game.js`, then lists the mistakes I would expect you to make.
> **Status:** built and delivered. The finished page is 15 KB. The game itself is only ~90 lines because the common parts live in the **kit** (section 2).
> **Prerequisite:** [Chapter 6](chap6-learning) (grids and undo), [Chapter 10](chap10-learning) (seeded random is helpful but not required here).
> **Note:** the idea of 2048 is Gabriele Cirulli's (2014), itself inspired by 1024 and Threes. This is our own code, and the page credits the original.

---

## 1. The big picture

### 1.1 What we built

A 2048 game: slide all tiles in one direction; equal numbers that touch **merge** into one tile of double value; after each move a new 2 (90%) or 4 (10%) appears. You win by making a 2048 tile (and can keep playing), and lose when no move is possible.

| Item | Detail |
|---|---|
| Board sizes | 4x4, 5x5, 6x6 (each has its own best score) |
| Input | Arrow keys, WASD, swipe on a phone |
| Undo | Up to 30 moves back (button or `Z`) |
| Animation | Tiles *slide* with CSS; merged tiles *pop*; new tiles *appear* |
| Score | Sum of merged tile values; "+N" floats up |
| Save | The game in progress, size, best scores and theme are stored; reopening resumes |
| Win | First 2048 shows a card with "Keep playing" |
| Lose | `canMove()` is false → "Game over" card |
| Page | HTML + CSS for the board; no canvas. Tiles are `<div>`s |

### 1.2 Why these choices

| Decision | Why | What you give up |
|---|---|---|
| **DOM tiles with CSS transitions, not canvas** | The browser animates movement for free (`transition: transform .13s`). Accessible text, crisp on any screen | Many DOM nodes if the board were huge (6x6 = 36 max, no problem) |
| **Tiles are objects that keep an identity (`id`, `el`)** | A tile that *moves* must be the same element so the CSS transition can slide it. Re-creating elements would make them teleport | Slightly more bookkeeping than a plain 2D number array |
| **Position through CSS variables `--r`, `--c`** | JS only writes row/column numbers; CSS converts them into pixels with `calc()`, so the board resizes without any JS | The CSS `calc` is a bit dense (see 4.2) |
| **Build on the kit** | Theme, saving, overlays, buttons, swipe, key table are the same in every game. They are written once and tested once | A small up-front investment (section 2) |
| **Keep a history of snapshots for undo** | Simple and bug-free: copy the board before each move; undo = restore | Memory: 30 small arrays, trivial |

---

## 2. The kit: shared parts that every new chapter reuses

From Chapter 14 on, new games are built with a small toolbox under `kit/js/` (about 12 KB in total) rather than copy-pasting boilerplate. It is **not a framework**; just small modules on one global object `KIT`.

| Module | What it gives | Used in ch14? |
|---|---|---|
| `00_core` | `$` (getElementById), `clamp`, `lerp`, `el(tag, attrs, html)`, `setText` | yes |
| `10_store` | `store(key, defaults)` → `{st, save, reset}`; safe `localStorage` | yes |
| `20_rng` | seeded random, `daily()` | no (ch15 yes) |
| `30_loop` | animation loop with capped `dt` | no |
| `40_canvas` | fixed logical size + retina | no |
| `50_sfx` | beeps/slides/noise | no |
| `60_settings` | one schema → panel + saved data | no |
| `70_ui` | `theme`, `toast`, `overlays`, `actions` | yes |
| `80_input` | `keys`, `swipe`, `pointer`, `hook` | yes |
| `90_pwa` | service worker, iOS hint, install button | optional |

How it fits together: `build.py` stitches the kit's JS + `base.css` + `template.html` + your `meta.json`, `body.html`, `game.css`, `game.js` into **one HTML file** and syntax-checks the JS.

```text
projects/ch14/
  meta.json   -> number, title, subtitle, credit line
  body.html   -> the markup inside <main>
  game.css    -> game-specific CSS
  game.js     -> game-specific JS (only the rules!)
python3 build.py projects/ch14   ->   out/chapter14.html
```

**Rule we follow:** only move code into the kit after it has appeared in **three** games. Moving it earlier means guessing what is shared. Also: never edit an old chapter just to use a newer kit; old chapters stay frozen.

Three kit functions worth understanding:

```js
// 10_store.js: never throws; saved values are merged OVER the defaults
KIT.store = function (key, defaults) {
  const st = JSON.parse(JSON.stringify(defaults || {}));          // deep copy of the defaults
  try { Object.assign(st, JSON.parse(localStorage.getItem(key) || '{}')); } catch (e) {}
  const save = () => { try { localStorage.setItem(key, JSON.stringify(st)); } catch (e) {} };
  return { st, save, reset };
};
```

New settings you add later automatically get their default for players who already have a save.

```js
// 70_ui.js: ONE click listener for every button marked data-act="..."
actions(root, table) {
  root.addEventListener('click', e => { const b = e.target.closest('[data-act]'); if (b && table[b.dataset.act]) table[b.dataset.act](b, e); });
}
```

This is **event delegation**: instead of `button.onclick = ...` on ten buttons, one listener on a parent asks "was a `data-act` element clicked?". Buttons can be created or removed later and still work.

```js
// 80_input.js: swipe
swipe(el, fn, min) {
  let sx = 0, sy = 0, down = false; min = min || 24;
  el.addEventListener('pointerdown', e => { down = true; sx = e.clientX; sy = e.clientY; });
  window.addEventListener('pointerup', e => { if (!down) return; down = false;
    const dx = e.clientX - sx, dy = e.clientY - sy;
    if (Math.max(Math.abs(dx), Math.abs(dy)) < min) return;                      // too short: it was a tap
    fn(Math.abs(dx) > Math.abs(dy) ? (dx < 0 ? 0 : 2) : (dy < 0 ? 1 : 3)); });  // pick the dominant axis
  el.addEventListener('touchmove', e => e.preventDefault(), { passive: false }); // stop the page from scrolling
}
```

The direction codes are the same everywhere in this game: **0 left, 1 up, 2 right, 3 down**. Keyboard (`input.keys`) maps `ArrowLeft` and `a` both to `0`, and so on, so keys and swipes call the same `move(dir)`.

---

## 3. Data model

```js
let N = st.n,                 // board size (4, 5 or 6)
    tiles = [],               // every tile on the board
    score = 0, over = false, won = false, keepGoing = false,
    hist = [],                // undo snapshots
    uid = 1,                  // next tile id
    busy = false;             // true while the 140 ms slide is playing
```

A tile is:

```js
{ id, v: 2, r: 0, c: 3, el: <div class="tile v2"> , merged: false }
```

The game is **tile-centred**: a tile knows its row and column. When we need the grid view (who is where), we build it on demand:

```js
const grid = () => {
  const g = Array.from({ length: N }, () => Array(N).fill(null));
  tiles.forEach(t => g[t.r][t.c] = t);
  return g;
};
```

Why not keep the grid as the source of truth? Because we need **identity**: "this very `<div>` slides from column 3 to column 1". With a plain `[[2,0,0,4], ...]` array you lose which element is which and can't animate.

> **Mistake to avoid:** `Array(N).fill(Array(N).fill(null))` makes N references to the *same* row. Use `Array.from({length:N}, () => Array(N).fill(null))` to make N separate rows.

---

## 4. The move: the heart of the game

### 4.1 The idea in words

For a move **left**, take each row separately. Walk from the left; skip empties; each tile moves to the first free slot `k`. But if the tile in front (`last`) has the **same value** and has not merged this move, the new tile goes onto it, doubles it, and we mark it `merged`.

Other directions are the same idea, just walking the line from a different end. The code builds each "line" as a list of coordinates in the walking order, so **one loop handles all four directions**:

```js
function move(dir) { // 0 left, 1 up, 2 right, 3 down
  if (over || busy || O.open('ovWin')) return false;           // ignore input while animating or when a card is open
  const before = snapshot(), g = grid();
  let moved = false, gained = 0; const dead = [], pops = [];

  for (let i = 0; i < N; i++) {                                // i = which line (row for left/right, column for up/down)
    const line = [];
    for (let j = 0; j < N; j++) {                              // j = position along the line, starting at the side we move TOWARD
      const r = dir === 0 || dir === 2 ? i : dir === 1 ? j : N - 1 - j,
            c = dir === 1 || dir === 3 ? i : dir === 0 ? j : N - 1 - j;
      line.push([r, c, g[r][c]]);                              // [row, col, tile-or-null]
    }
    let k = 0, last = null;                                    // k = next free slot index in this line, last = last tile placed
    for (let j = 0; j < N; j++) {
      const t = line[j][2]; if (!t) continue;                  // skip empty cells
      if (last && last.v === t.v && !last.merged) {            // MERGE into the previous tile
        t.r = last.r; t.c = last.c;                            // slide onto it
        last.v *= 2; last.merged = true; gained += last.v;
        dead.push(t); pops.push(last); moved = true; last = null;   // t will be deleted; last = null so a third equal tile does NOT merge again
        continue;
      }
      const [tr, tc] = line[k];                                // PLAIN SLIDE to the first free slot
      if (t.r !== tr || t.c !== tc) moved = true;
      t.r = tr; t.c = tc; last = t; k++;
    }
  }
  ...
```

Worked example, row `[2, 2, 2, 0]` moving left:

| j | tile | what happens | result so far |
|---|---|---|---|
| 0 | 2 | `last` is null → slide to slot 0; `last` = this, `k` = 1 | `[2]` |
| 1 | 2 | equal to `last` and not merged → merge: first tile becomes 4, this tile slides onto it and is queued for deletion, `last = null` | `[4]` |
| 2 | 2 | `last` is null → slide to slot `k`=1; `k` = 2 | `[4, 2]` |

Answer `[4, 2, 0, 0]`, which matches the official 2048 rule that a tile merges **once per move**, front-most pair first. `last = null` after a merge is the line that enforces it; `merged` guards the same thing from another angle.

> **Mistake to avoid:** merging in two passes ("first slide everything, then merge neighbours") gives wrong results for `[2,2,2,2]` (you get `[8]` instead of `[4,4]`) unless you take care.

### 4.2 Showing the move: CSS does the animation

After the loop, JS has only changed numbers (`t.r`, `t.c`). `tiles.forEach(place)` writes them to CSS variables:

```js
function place(t) { t.el.style.setProperty('--r', t.r); t.el.style.setProperty('--c', t.c); }
```

and CSS turns them into a movement:

```css
.tile {
  position: absolute;
  --cell: calc((100% - (var(--n) - 1) * var(--gap)) / var(--n));   /* one cell = (board - gaps) / N */
  width: var(--cell); height: var(--cell); left: 0; top: 0;
  transform: translate(calc(var(--c) * (100% + var(--gap))), calc(var(--r) * (100% + var(--gap))));
  transition: transform .13s ease-in-out;
}
```

Translation of the maths: `100%` inside `translate` means the tile's own size, so "move right by `c` tile-widths plus `c` gaps". Because it is `transform`, the GPU animates it smoothly. The board changes between 4, 5 and 6 only by setting `--n` and `--gap` on `#board`, and **all the layout adapts by itself** (see `build()`).

### 4.3 After the slide: cleanup, spawn, check

```js
  hist.push(before); if (hist.length > 30) hist.shift();       // store the undo snapshot
  score += gained;
  tiles.forEach(place); busy = true;                           // start the 130 ms slide; block input
  setTimeout(() => {                                           // 140 ms later (a bit after the transition ends)
    dead.forEach(t => { t.el.remove(); tiles = tiles.filter(x => x !== t); });   // delete merged-away tiles
    pops.forEach(t => { t.el.className = cls(t.v) + ' pop'; t.el.firstChild.textContent = t.v; });  // doubled tiles: new colour + pop animation
    tiles.forEach(t => t.merged = false);
    addRandom(); busy = false; updHud();
    if (!won && !keepGoing && tiles.some(t => t.v >= 2048)) { won = true; O.show('ovWin'); }
    if (!canMove()) { over = true; ...; O.show('ovLose'); }
    updHud(); persist();
  }, 140);
```

Why the two phases? During the 130 ms slide the two merging tiles are both visible, one moving onto the other. Only after the slide do we remove the covered one and change the surviving tile's number (with a "pop"). That looks like a merge, instead of the number changing before the tile arrives.

Why `busy`? If you press keys during the 140 ms, `move()` would run on a half-updated board. `busy` makes extra input ignored. (A more advanced approach is to queue the next input; for a puzzle, ignoring is fine.)

Early exit: `if (!moved) { tiles.forEach(t => t.merged = false); return false; }`. A move that changes nothing **does not spawn a new tile and does not cost an undo**. This is a classic rule of 2048 and also a classic bug if forgotten.

### 4.4 Spawning and game over

```js
function addRandom() {
  const g = grid(), free = [];
  for (let r = 0; r < N; r++) for (let c = 0; c < N; c++) if (!g[r][c]) free.push([r, c]);
  if (!free.length) return;
  const [r, c] = free[Math.floor(Math.random() * free.length)];
  mkTile(Math.random() < .9 ? 2 : 4, r, c, true);              // 90% a 2, 10% a 4
}
function canMove() {
  const g = grid();
  for (let r = 0; r < N; r++) for (let c = 0; c < N; c++) {
    const t = g[r][c]; if (!t) return true;                    // any empty cell = can move
    if (c < N - 1 && g[r][c + 1] && g[r][c + 1].v === t.v) return true;   // equal neighbour right
    if (r < N - 1 && g[r + 1][c] && g[r + 1][c].v === t.v) return true;   // equal neighbour below
  } return false;
}
```

`canMove` only looks right and down because every neighbour pair is seen once that way (left of X is "right of Y"). A full board with no equal neighbours is the only game-over state.

---

## 5. Undo, saving and resuming

**Snapshot = plain data, not elements:**

```js
const snapshot = () => ({ t: tiles.map(t => [t.v, t.r, t.c]), score });
function restore(s) { tl.innerHTML = ''; tiles = []; s.t.forEach(([v, r, c]) => mkTile(v, r, c, false)); score = s.score; }
function undo() { if (busy || !hist.length) return; restore(hist.pop()); over = false; O.hide('ovLose'); updHud(); persist(); }
```

Restoring **rebuilds** all tiles from numbers. No slide animation on undo, which is fine and avoids stale DOM nodes. Undo also lets you recover from "Game over" (it hides the card and clears `over`). The history is capped at 30 with `shift()`.

**Saving the game in progress:**

```js
function persist() { st.game = { N, t: tiles.map(t => [t.v, t.r, t.c]), score, won, keepGoing, over }; S.save(); }
// on startup:
const g0 = st.game;
if (g0 && g0.N === N && Array.isArray(g0.t) && g0.t.length && !g0.over) { /* rebuild tiles from g0 */ } else newGame();
```

Notes:

- The startup check **validates** the saved data (`Array.isArray`, size matches, not a finished game) before trusting it. Saved data can come from an old version, a different size or be edited. Never trust storage blindly.
- Best scores are per size (`st.best[N]`).
- `persist()` runs after every move and new game, so closing the tab at any moment loses nothing.

---

## 6. Hook for tests

The last line exposes a small control object:

```js
KIT.hook({ move, newGame, get tiles() {...}, set(arr) {...}, get score() {...}, get over() {...} });   // window.__g
```

A test script (Playwright, or a bot you type into the console) can call `__g.set([[2,0,0],[2,0,1]])` then `__g.move(0)` and read `__g.tiles`. That is how the merge rules above were checked: set up tiny boards (for example `[2,2,2,2]`, `[2,2,2,0]`, `[4,2,2,0]`) and compare with the expected result. A senior habit: **make your game testable from outside before you need to.**

---

## 7. Common mistakes

| Mistake | What goes wrong | Where we avoid it |
|---|---|---|
| Merging a tile twice in one move | `[2,2,2,2]` becomes `[8]` | `last = null` after merge + `merged` flag |
| Spawning a tile after a no-op move | Free tiles for nothing; the board fills while "nothing" happens | `if (!moved) return false` |
| Replacing DOM elements every move | No slide animation | Tiles keep their `<div>`; only `--r/--c` change |
| Using `Array(N).fill(Array(N))` | All rows share one array | `Array.from(...)` |
| Accepting input during animation | Half-updated state | `busy` flag |
| Trusting saved data | Crash after an update | Validate on load |
| Putting 4 directions in 4 copies of the code | 4x the bugs | One loop with a coordinate formula |
| Swipe that also scrolls the page | Board swipes scroll the page | `touch-action: none` + `touchmove` preventDefault |
| Colours by `if` chain | Hard to extend | CSS classes `.v2 .v4 ...` plus `.vbig` for tiles above 2048 |

---

## 8. Exercises

1. **Easy:** Change the 90/10 split to 80/20. How does the game feel?
2. **Easy:** Add a 7x7 board option (look for `data-n` in `body.html` and `--gap` in `build()`).
3. **Medium:** Show a "No moves" message instead of undoing silently.
4. **Medium:** Make the target selectable (1024, 2048, 4096).
5. **Medium:** Queue one extra input during the slide instead of ignoring it.
6. **Hard:** Replace `Math.random()` with the kit's seeded `rng` so "daily 2048" gives everyone the same spawn sequence.
7. **Hard:** Write a bot that plays by trying left/down/right/up and report its best tile after 100 games (use `window.__g`).

---

## 9. Glossary

| Term | Meaning |
|---|---|
| **Kit** | Our own small toolbox of reusable modules |
| **Event delegation** | One listener on a parent handles clicks on many children |
| **CSS variable** | A value like `--r` you set from JS and read in CSS |
| **Transition** | CSS animates a property change over time |
| **Snapshot** | A saved copy of the state, used for undo |
| **Identity** | Knowing which object is which across time |
| **Test hook** | A tiny control surface so tests can drive the game |
| **No-op** | An action that changes nothing |

---

## 10. Ideas for later

- Daily puzzle with the kit's `rng.daily()`.
- Animations for the 2048 win (confetti).
- Bigger-number theme art for 4096 and beyond.
- Install as an app via `meta.json` `pwa` fields (done for Chapter 15).
