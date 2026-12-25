[[_TOC_]]

# Chapter 6: Box World (a crate-pushing puzzle with 100 levels, undo, auto-walk and a retro Windows look)

> **Who this is for:** a junior developer who knows basic HTML, CSS and JavaScript and wants to understand *why* this game is built the way it is.
> **How to read it:** each section starts with the idea in plain words, then shows the real code from `chapter6.html`, then lists the mistakes I would expect you to make.
> **Status:** built and delivered. One file, about 70 KB, no libraries.
> **Prerequisite:** [Chapter 2](chap2-learning) explains the settings panel and saving. [Chapter 5](chap5-learning) uses the same schema-driven panel in more detail.

---

## 1. The big picture

### 1.1 What we built

A tribute to the old Windows game *Box World* (Sokoban). You are a little man. You push crates onto red spots. You can only push, never pull, and only one crate at a time. When every crate sits on a spot you win. There are **100 worlds**.

| Item | Detail |
|---|---|
| Page | `chapter6.html`, one file |
| Levels | 100, stored as small text grids |
| Drawing | `<canvas>`, 16 x 14 tiles of 30 px, scaled with CSS |
| Sprites | Original pixel art embedded as Base64 PNG (`SPR`), or a clean vector set drawn in code |
| Moves | Arrow keys / WASD, swipe, on-screen pad, or click/tap a square to auto-walk |
| Extras | Undo (unlimited), retry, move + push counter, personal best per world, "dead square" helper |
| Look | Windows 95 / Windows 3.1 / flat window, 8 desktop colours, 3 scales |
| Progress | Saved in `localStorage` (solved, best moves, highest reached) |

### 1.2 Why these choices

| Decision | Why | What you give up |
|---|---|---|
| **Levels as text rows** (`"00131000"`) | Tiny, readable, easy to add more | Need a `parse()` step |
| **Separate flat arrays for terrain, goals and boxes** | A crate moving is just two array writes. Goals and walls never change | Three arrays instead of one |
| **Undo by storing the *move*, not the board** | One small object per step. Reversing a move is easy to compute | You must keep `hist` in sync with every move |
| **Canvas, not DOM** | Many tiles, smooth animation, one redraw function | No free hit-testing: we compute the clicked tile ourselves |
| **Sprites embedded as Base64** | Single file, no extra downloads, works offline | File is bigger and unreadable in the middle |
| **Optional "clean" art** | Legal safety and style choice: the user can pick | Two draw paths to keep working |
| **Pointer events, not separate mouse+touch** | One code path for mouse, finger, pen | Need our own tap-vs-swipe rule (6.2) |

---

## 2. How the pieces fit

::: mermaid
flowchart TD
  L[LEVELS text rows] --> P[parse n]
  P --> G[G state: terr, goal, box, man, hist, dead]
  K[Keyboard / swipe / pad] --> S[step dx,dy]
  C[Click / tap on a square] --> CC[clickCell] --> PT[pathTo BFS] --> W[walk path]
  W --> TM
  S --> TM[tryMove]
  TM --> A[Animation A + queue]
  TM --> V{all crates on spots?}
  V -- yes --> F[finish: save best, dialog]
  A --> D[draw canvas]
  U[undo] --> G
:::

Everything revolves around one object, `G` (the current world). Moves change `G`; `draw()` just shows `G`. That separation — **state first, drawing second** — is the rule that makes undo, auto-walk and animation easy.

---

## 3. The level format and `parse`

### 3.1 The digit code

Every level is an array of equal-length strings. Each character is one tile:

| Digit | Meaning |
|---|---|
| `0` | outside (nothing) |
| `1` | wall |
| `2` | floor |
| `3` | goal spot (empty) |
| `4` | crate on floor |
| `5` | crate already on a goal |
| `6` | the man (start position) |

```js
["00111000", "00131000", "00121111", "11142431", "13246111", "11114100", "00013100", "00011100"],
```

Read it like a picture. This is world 1, eight rows.

### 3.2 Turning text into state

```js
const g = { n, w, h,
  terr: new Uint8Array(w * h),   // 0 outside, 1 wall, 2 floor
  goal: new Uint8Array(w * h),   // 1 where a goal spot is
  box:  new Uint8Array(w * h),   // 1 where a crate is
  man: -1, dir: "front", frame: 0, moves: 0, pushes: 0, hist: [], nbox: 0, won: false, dead: null };
```

**Why three arrays?** Because they change at different speeds:

- `terr` and `goal` never change after loading.
- `box` changes whenever you push.

Keeping them separate means a push is `box[a] = 0; box[b] = 1;`. No searching a list of crates.

**Flat arrays with index `i = y*w + x`.** A 2D grid stored in one line. To go right: `i + 1`. To go down: `i + w`. To get x back: `i % w`. To get y back: `(i / w) | 0` (the `| 0` chops the decimals).

The digit loop fills the arrays:

```js
g.terr[i] = c === 0 ? 0 : c === 1 ? 1 : 2;
if (c === 3 || c === 5) g.goal[i] = 1;
if (c === 4 || c === 5) { g.box[i] = 1; g.nbox++; }
if (c === 6) g.man = i;
```

Notice that digits 3, 4, 5, 6 are all floor underneath, so `terr` becomes 2 for them.

`g.ox`, `g.oy` centre a small level inside the 16 x 14 board.

### 3.3 Dead squares (the optional helper)

A "dead square" is a floor tile where a crate can **never** reach any goal, however you play. If you push a crate there, the level is lost. The helper marks those tiles in red when the setting is on.

How do we find them? **Work backwards.** Instead of pushing crates *to* goals, imagine *pulling* a crate *away* from each goal and see which squares it can reach.

```js
while (q.length) {
  const c = q.pop(), cx = c % w, cy = (c / w) | 0;
  for (const [dx, dy] of D) {
    const px = cx + dx, py = cy + dy;
    if (fl(px, py) && fl(cx + 2 * dx, cy + 2 * dy) && !reach[py * w + px]) {
      reach[py * w + px] = 1; q.push(py * w + px);
    }
  }
}
```

Read it as: "a crate at `c` could have come from `p` (one step away) if there is also room for the man on the far side (two steps away)". Start from all goals, flood outward. Anything floor-like not reached is dead.

This is a **reverse search**, a very common trick: when going forward is hard, start at the end and go backwards.

(It only catches simple dead squares such as corners. A senior would say: it can't see *deadlocks*, like two crates stuck side by side. That would need a bigger search.)

---

## 4. Moving: `tryMove`

### 4.1 The rules in code

```js
function tryMove(dx, dy) {
  if (!G || G.won || busyWin) return false;
  const nx = mx + dx, ny = my + dy;
  G.dir = dirName(dx, dy);
  const ok = (x, y) => x >= 0 && y >= 0 && x < w && y < h && G.terr[y * w + x] === 2;
  if (!ok(nx, ny)) { blocked(); return false; }
  const ni = ny * w + nx;
  if (G.box[ni]) {
    const bx = nx + dx, by = ny + dy;
    if (!ok(bx, by) || G.box[by * w + bx]) { blocked(); return false; }
    G.box[ni] = 0; G.box[by * w + bx] = 1; pushed = true;
    ...
```

In plain words:

1. Where do I want to go? `(nx, ny)`.
2. Is it floor? If not, blocked.
3. Is there a crate? Then look one more square beyond it `(bx, by)`. If that is not floor, or has another crate, blocked. Otherwise move the crate.
4. Move the man.

The `ok()` check first tests the grid bounds, *then* reads the array. **Order matters:** reading `terr[-1]` gives `undefined`, not an error, but reading beyond the row wraps to the next row. The bounds test prevents that.

### 4.2 After a successful move

```js
G.man = ni; G.moves++;
if (S.walk) G.frame ^= 1;               // flip walking-animation frame 0/1
G.hist.push({ dx, dy, pushed });
...
const won = onGoals(G) === G.nbox;
```

- `frame ^= 1` toggles between 0 and 1. XOR with 1 is the cheap way to flip a bit.
- `hist` stores *only the direction and whether we pushed*. That is all we need to reverse the move.
- Win test: count crates on goals; equal to total crates → solved.

### 4.3 Undo

```js
const m = G.hist.pop(), back = mi - (m.dy * w + m.dx);
if (m.pushed) {
  const bi = mi + (m.dy * w + m.dx);
  G.box[bi] = 0;        // crate goes back to where the man is now
  G.box[mi] = 1;
  G.pushes--;
}
G.man = back; G.moves--;
```

Think of it as a film played backwards:

- the man steps back one tile,
- if a crate was pushed, it now sits one step in front of him (`bi`). Before the push it was on the square he is standing on now (`mi`). So we clear `bi` and put the crate back on `mi`, then move the man back.

Undo is **cheap and unlimited** because we kept tiny move records instead of copying the whole board.

**Mistake to avoid:** forgetting `G.pushes--` or `G.moves--`. The counters drift and the personal best becomes wrong.

### 4.4 Animation and the input queue

Moves are *instant* in the data but *smooth* on screen. `A` describes the running animation: start time, duration, where the man came from and where the crate went.

```js
function startAnim(done) {
  if (!A || !A.dur) { A = null; draw(); done(); return; }
  const step = (now) => {
    if (now - A.t0 >= A.dur) { A = null; draw(); done(); return; }
    draw(now); requestAnimationFrame(step);
  };
  requestAnimationFrame(step);
}
```

In `draw(now)` the progress is `p = (now - A.t0) / A.dur` clamped 0..1. A moving thing is drawn at `from + (to - from) * p`. That is **linear interpolation (lerp)**, used in almost every game.

What if the player presses keys faster than the animation? `step()` puts the key into a short **queue** (max 2) when an animation is running:

```js
function step(dx, dy) {
  cancelWalk();
  if (A) { if (queue.length < 2) queue.push([dx, dy]); return; }
  tryMove(dx, dy);
}
function drainQueue() { if (!queue.length) return; const m = queue.shift(); tryMove(m[0], m[1]) || drainQueue(); }
```

When one animation ends, `drainQueue` runs the next buffered move. Why limit to 2? A long queue means the man keeps walking after you let go. That feels laggy. A senior chooses small buffers.

Users with "reduced motion" turned on in their device (`prefers-reduced-motion`) get zero-duration animation (`dur: 0`) — accessibility in one line.

### 4.5 Blocked feedback

```js
w.classList.remove("shake"); void w.offsetWidth; w.classList.add("shake");
```

You met this in Chapter 5. Removing then re-adding a CSS class would normally do nothing (the browser merges the changes). Reading `offsetWidth` forces a *reflow* in between, so the animation restarts.

---

## 5. Click-to-walk: path finding

### 5.1 Why BFS

When you click a far-away square, the man should walk there around walls and crates. We need the **shortest path on a grid**. That is exactly what *Breadth-First Search* (BFS) does.

```js
function pathTo(target) {
  const prev = new Int16Array(w * h).fill(-2);   // -2 = not visited
  prev[start] = -1;
  const q = [start];
  for (let k = 0; k < q.length; k++) {
    const c = q[k];
    if (c === target) break;
    for (const [dx, dy] of D) {
      ... if (prev[i] !== -2 || G.terr[i] !== 2 || G.box[i]) continue;
      prev[i] = c; q.push(i);
    }
  }
```

Idea: explore tiles in rings: all tiles 1 step away, then 2 steps away, and so on. The first time you reach the target, you got there by a shortest route.

- `q` is the queue; `k` is the read pointer (we never `shift()`, which is slow on big arrays).
- `prev[i]` remembers *which tile we came from*.
- Crates and walls are skipped: we don't allow the walk to push anything by accident.

### 5.2 Rebuilding the path

```js
for (let c = target; c !== start; c = prev[c]) {
  const p = prev[c];
  out.push([(c % w) - (p % w), ((c / w) | 0) - ((p / w) | 0)]);
}
return out.reverse();
```

Walk backwards from the target to the start via `prev`, turn each pair of tiles into a direction `[dx, dy]`, then reverse the list. Result: a list of single steps like `[[1,0],[1,0],[0,1]]`.

### 5.3 Walking it

`walk(path)` calls `tryMove` once per step with a timer between steps (`S.speed`). It stops if the player presses a key (`cancelWalk()` in `step`), if a move fails, or if the level is won.

### 5.4 `clickCell` rules

1. Click right next to the man → just a normal step/push.
2. Click a floor tile → find path and walk.
3. Click a crate in the same row/column → walk to the square beside it and push once.
4. No route → shake and tell the player why.

Notice rule 3 insists on straight lines. A diagonal click on a crate is ambiguous, so we show a message instead of guessing. **When a design is ambiguous, tell the user rather than guess.**

---

## 6. Drawing

### 6.1 The draw function

```js
function draw(now) {
  ctx.imageSmoothingEnabled = false;
  // 1. fill whole board with land
  // 2. floor + goal tiles + walls
  // 3. crates (with animation offset)
  // 4. the man (with animation offset)
}
```

Painter's algorithm: draw back to front. Floor first, crates over it, the man on top.

`imageSmoothingEnabled = false` keeps pixel art crisp when scaled. Without it the browser blurs the sprites.

`drawTile(kind, px, py)` picks original sprite or a code-drawn version:

```js
if (S.sprites === "orig" && IMG[kind] && IMG[kind].complete && IMG[kind].naturalWidth) ctx.drawImage(...);
else cleanTile(kind, px, py);
```

The `complete && naturalWidth` test guards against drawing an image that has not loaded yet. The fallback keeps the game usable if it fails.

### 6.2 Sprites as Base64

`SPR` holds PNGs as `data:image/png;base64,...` strings. `new Image()` can load these directly. We create all images up front and call `draw()` once the last one arrives (`imgLoaded` counter). The same data URLs also feed the About dialog and the title-bar icon.

### 6.3 Scaling to fit the screen

The canvas has a fixed internal size (480 x 420) but we set its CSS width/height to fit the container:

```js
const eff = Math.min(S.scale, avail / (COLS * TILE));
cv.style.width = Math.floor(COLS * TILE * eff) + "px";
```

So drawing code never thinks about screen size. It always draws in tile units. **Separate "logical size" from "display size".**

### 6.4 Where was the click? (hit-testing)

```js
const r = cv.getBoundingClientRect();
const x = Math.floor(((e.clientX - r.left) / r.width) * COLS);
```

Fraction across the canvas x number of columns, rounded down. Works at any zoom level because it uses the on-screen rectangle.

---

## 7. Input

### 7.1 Keyboard

A lookup table maps keys to direction names; `DIRV` maps names to `[dx, dy]`:

```js
const KEYS = { ArrowUp: "up", ..., w: "up", W: "up", ... };
const DIRV = { up: [0, -1], down: [0, 1], left: [-1, 0], right: [1, 0] };
```

A table beats a long `if` chain: easy to read and extend. We call `e.preventDefault()` so arrow keys don't scroll the page. We ignore keys when focus is in an input, or Ctrl/Cmd is held (except Ctrl+Z for undo).

### 7.2 Swipe vs tap on touch screens

One `pointerdown` records start point and time; `pointerup` decides:

```js
if (e.pointerType !== "mouse" && S.swipe && Math.max(adx, ady) >= 26) {
  if (adx > ady) step(dx > 0 ? 1 : -1, 0); else step(0, dy > 0 ? 1 : -1);
  return;
}
if (Math.max(adx, ady) > 14) return;     // moved too much to be a tap, too little to be a swipe: ignore
...clickCell(x, y)
```

- Moved 26 px or more → swipe, pick the bigger axis.
- Moved 14 px or less → tap.
- In between → ignore (probably a clumsy touch).

Those "dead zones" are why it feels reliable on phones. (We learned the hard way in Chapter 12 that iPhones can send ghost clicks; see that chapter.)

### 7.3 Menu and dialogs

The "Windows" menu and message boxes are normal HTML. `openDlg(title, html, buttons, onOpen)` builds one reusable dialog: set title, set body HTML, create buttons from a list of `[label, handler, isDefault]`.

The Go-to-world dialog shows a grid of buttons 1..100, marks solved worlds, and disables unreached ones when "original rules" lock is on.

---

## 8. Progress, finishing, settings

### 8.1 What is saved

```js
let P = { highest: 1, world: 1, best: {}, solved: {} };
```

- `best[n]` = fewest moves on world `n`.
- `solved[n]` = true once finished.
- `highest` = how far you have unlocked (only matters with the "lock" setting).
- `world` = where you were, so reload resumes.

Loaded defensively (`Object.assign`, then fix missing objects and clamp numbers).

### 8.2 `finish()`

```js
const better = !old || mv < old;
P.solved[n] = 1;
if (better) P.best[n] = mv;
if (n < NL) P.highest = Math.max(P.highest, n + 1);
```

Shows the Windows-style "You have done a good job!" dialog with moves, pushes and best. Optionally moves to the next world after 1.6 s (`autoNext`). The timer re-checks that you're still on the same world and the dialog is open, because you may have clicked something in the meantime. (Stale-callback guard again.)

### 8.3 Settings

`DEFAULTS` + `SCHEMA` + `buildControl`, the same pattern as chapters 2 and 5. Notes:

- Window style (`ws`) and desktop colour are just CSS: `data-ws` attribute and a CSS variable `--desk`. JavaScript only sets the attribute.
- `dpad: coarse` — the on-screen pad is on by default if the device has a coarse pointer (a finger), detected with `matchMedia("(pointer: coarse)")`.
- "Randomise the look" picks a random combination so you can discover a style you like.

---

## 9. Common mistakes

| Mistake | What goes wrong | Where we avoid it |
|---|---|---|
| Reading `terr[y*w+x]` without bounds check | Wraps to next row, man walks through walls | `ok()` tests bounds first |
| Undo that copies whole boards | Slow and memory-heavy | Store `{dx, dy, pushed}` |
| Letting animation block input | Game feels sticky | Small input queue (4.4) |
| Long input queue | Man keeps walking after release | Queue length 2 |
| Using array `shift()` for BFS on big grids | Slow | Read pointer `k` |
| Walking path pushes crates by accident | Ruins levels | BFS treats crates as walls |
| Drawing before images load | Blank sprites | `complete && naturalWidth` guard + clean fallback |
| Not clearing a pending walk on key press | Two inputs fight | `cancelWalk()` first in `step` and `undo` |
| Same stuff happening twice on win | Double score | `G.won` set once; `busyWin` blocks input |

---

## 10. Exercises

1. **Easy:** Change `TILE` to 36 and `fit()` accordingly. What else has to change?
2. **Easy:** Add a new desktop colour to `DESKS`.
3. **Medium:** Add a "moves left to beat your best" counter in the status bar.
4. **Medium:** Add a new level at the end of `LEVELS`. Make sure it is solvable (play it).
5. **Medium:** Make `pathTo` allow pushing along the way — what changes in the state you search?
6. **Hard:** Detect *freeze deadlocks* (two crates side by side against a wall) and show the same red warning.
7. **Hard:** Write a solver using BFS over (man position, crate set). Why does it blow up for big levels?

---

## 11. Glossary

| Term | Meaning |
|---|---|
| **Sokoban** | The name of this puzzle type (Japanese for "warehouse keeper") |
| **BFS** | Breadth-first search: explore outward in rings; finds shortest paths on grids |
| **Lerp** | Linear interpolation: `a + (b - a) * t` |
| **Dead square** | A tile from which a crate can never reach a goal |
| **Deadlock** | Any position that can no longer be solved |
| **Hit-testing** | Working out which object is under the pointer |
| **Flat array** | A grid stored in one list using `y*w + x` |
| **Painter's algorithm** | Draw far things first, near things last |
| **Pointer events** | One event family for mouse, touch and pen |

---

## 12. Ideas for later

- Level packs and a level editor that exports the digit rows.
- A replay mode that plays back `hist`.
- Share a solution as a short text string of `UDLR` letters.
- Add a "hint" that uses a solver on small levels.
