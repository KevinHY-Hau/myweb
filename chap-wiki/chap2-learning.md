[[_TOC_]]

# Chapter 2: Snake Studio (arcade game with settings, enemy AI and a 3D view)

> **Who this is for:** a junior developer who knows basic HTML, CSS and JavaScript and wants to understand *why* this game is built the way it is, not just what the code does.
> **How to read it:** each section starts with the idea in plain words, then shows the real code from `chapter2.html`, then lists the mistakes I would expect you to make (and that I made) so you can skip them.
> **Status:** built and delivered. Single file, about 48 KB, no libraries.

---

## 1. The big picture

### 1.1 What we built

Classic Snake, but turned into a small "studio": almost everything is a setting, there is an enemy snake with a brain, seven kinds of food, and the same game can be drawn flat (2D) or as a block world (isometric 3D).

| Item | Detail |
|---|---|
| Page | `chapter2.html`: HTML, CSS and JavaScript in one file |
| Drawing | One `<canvas>`, two renderers (`draw2D`, `draw3D`) that read the same game data |
| Game data | One object `G` (the current game) and one object `S` (the settings) |
| Saving | `localStorage` for settings and best score (wrapped so it never crashes the page) |
| Sound | Tiny synthesised beeps with the Web Audio API (no audio files) |
| Extras | Enemy snakes (1 to 3, three "brain" levels), rocks, wrap-around walls, power-up foods, particles, screen shake |

### 1.2 Why these choices

| Decision | Why | What you give up |
|---|---|---|
| **Game logic is separate from drawing** | The rules never touch the canvas. Because of that the same rules can be drawn in 2D or 3D | You must keep the two in sync by always reading `G`, never storing game facts in the drawing code |
| **A grid, one step per "tick"** | Snake is a grid game. Moving by whole cells makes collisions trivial (compare two numbers) | Movement looks "steppy" at low speed (we accept this, it is Snake) |
| **Fixed time step for moves, free time step for visuals** | The snake moves N times per second whatever the screen refresh rate is, while particles use real time so they look smooth | Two clocks to understand (see 3.2) |
| **One settings list (`SCHEMA`) builds the whole panel** | Add a setting by adding one line. No new HTML | The list format must be learned once (see 4.1) |
| **Everything is optional** | Sound, enemy, rocks, 3D can all be switched off | More `if (S.something)` checks |
| **Single file, no framework** | Nothing to install, easy to copy | You must keep it organised with comment headers |

> **Senior tip:** notice how the file is cut into sections with comment banners like `/* ---------- enemy AI ---------- */`. In a long single file the banners are your table of contents. Search for `----------` to jump around.

---

## 2. How the pieces talk to each other

::: mermaid
graph TD
  K[Keyboard / swipe / d-pad] -->|queueDir| Q[Direction queue on the player]
  T[requestAnimationFrame: frame] -->|dt| U[updateRunning]
  U -->|accumulate time| TK[tick: one move step]
  Q --> TK
  TK -->|step player| ST[step: walls, rocks, bodies, food]
  TK -->|aiDir then step| AI[Enemy brain]
  ST --> G[(G: game state)]
  AI --> G
  S[(S: settings)] --> U
  S --> R
  G --> R[render: draw2D or draw3D]
  R --> C[canvas]
  G --> H[updateHUD: score, length, speed]
:::

**The three loops inside one:**

1. **Every screen refresh** (about 60 times a second): `frame()` runs, draws, updates particles.
2. **Every "move"** (8 times a second by default): `tick()` moves the snakes one cell.
3. **Every time a setting changes:** `commit()` saves it, redraws, maybe restarts.

---

## 3. Part A: the game itself

### 3.1 State: two objects, one rule

```js
let G = null;          // current game
let PAL = null;        // board palette
let L = {};            // layout
```

- **`G`** is "everything that is true about the game right now": snakes, foods, rocks, score, particles, the state name (`ready`, `running`, `paused`, `over`).
- **`S`** is "what the player chose in settings".
- **`L`** is "how big things are on screen" (cell size, canvas size, a function that converts grid to pixels).

> **Rule of thumb for you as a junior:** if you are not sure where a variable should live, ask *"would this still be true after I restart the game?"* If yes it is a setting (`S`). If no it belongs in `G`.

A snake is also just a small object:

```js
function makeSnake(x,y,dx,dy,len,enemy,idx=0){
  const body = [];
  for (let i=0;i<len;i++) body.push({x:x-dx*i, y:y-dy*i});
  return {body, dir:{x:dx,y:dy}, queue:[], grow:0, alive:true, enemy, idx,
          fx:{speed:0,slow:0,ghost:0}, acc:0, respawn:0};
}
```

- `body` is an array of cells. **`body[0]` is the head**, the last item is the tail.
- `dir` is the direction it is going now, `queue` holds the next turns the player asked for.
- `grow` counts how many extra segments the snake still has to grow.
- `fx` holds timers (milliseconds left) for speed, slow and ghost effects.
- `acc` is used by enemies to move slower than the player (see 3.9).

The same function builds the player and the enemies. The only difference is the flag `enemy`. This is a good habit: **one shape for things that behave alike**.

### 3.2 Two clocks: why moves and visuals are separate

```js
function frame(now){
  const dt = Math.min(100, now-last); last = now;
  G.t += dt;
  if (G.state === 'running') updateRunning(dt);
  updateFx(dt);
  render(); updateHUD();
  requestAnimationFrame(frame);
}
```

- `now` is given by the browser. `dt` is "milliseconds since the last frame".
- **`Math.min(100, ...)` caps dt.** If the tab sleeps for 10 seconds and then wakes, dt would be 10000 and the snake would try to move 80 cells at once. The cap turns that into one normal-looking step.
- `updateRunning(dt)` adds `dt` to an accumulator and takes whole steps out of it:

```js
G.acc += dt;
const stepMs = 1000/effSpeed(); let n = 0;
while (G.acc >= stepMs && n++ < 5 && G.state === 'running'){ G.acc -= stepMs; tick(); }
if (n >= 5) G.acc = 0;
```

**Explain it like a bucket:** every frame we pour `dt` milliseconds into a bucket. Each time the bucket holds at least `stepMs` (say 125 ms at speed 8) we take that much out and make one move. If the bucket is very full we do a few moves in a row (at most 5), then empty it so we never "catch up" for too long.

> **Why this matters:** on a 144 Hz screen frames come every 7 ms, on a slow phone every 40 ms. The snake still moves exactly 8 cells per second on both. This pattern is called a **fixed time step with an accumulator**, and you will meet it in every game engine.

Speed is not a plain number. The effects change it:

```js
function effSpeed(){
  let v = G.speedBase;
  if (G.player.fx.speed > 0) v *= 1.6;
  if (G.player.fx.slow > 0) v *= 0.55;
  return clamp(v, 2, 30);
}
```

`clamp(v, 2, 30)` keeps any combination in a sane range. Whenever a value can be changed by several things, **clamp the final result once** instead of checking in every place.

### 3.3 Starting a game

`newGame()` builds a fresh `G`:

- Chooses where the snakes start from the board size: the player head sits at 78% of the height, enemies sit higher up, spread out (`rows*(0.12+0.16*i)`), so they do not overlap.
- Places rocks on random cells, but **never on a row where a snake starts**, so nobody begins trapped:

```js
const rowsUsed = new Set([G.player, ...G.enemies].map(s => s.body[0].y));
let tries = 0;
while (G.rocks.size < S.obstacleCount && tries++ < 600){
  const x = rnd(cols), y = rnd(rows);
  if (!rowsUsed.has(y)) G.rocks.add(y*cols+x);
}
```

- `tries++ < 600` is a **safety valve**: if the board is tiny and the rock count is high, the loop would otherwise never finish.
- `G.rocks` is a `Set` of numbers `y*cols+x`. This trick (one number per cell) is used everywhere in this file and is explained next.

**Cell index trick.** Instead of storing `{x:3, y:5}` you can store one number `index = y*cols + x`, and go back with `x = index % cols`, `y = Math.floor(index / cols)`. One number is easy to put in a `Set`, easy to compare, and fast to loop over.

### 3.4 Turning: the direction queue

When you press an arrow, the snake does **not** turn instantly. We store the request and apply it at the next tick:

```js
function queueDir(d){
  if (!G || G.state === 'over') return;
  const p = G.player, last = p.queue.length ? p.queue[p.queue.length-1] : p.dir;
  if (d.x === last.x && d.y === last.y) return;          // same direction: ignore
  if (d.x === -last.x && d.y === -last.y) return;        // reverse: ignore
  if (p.queue.length < 3) p.queue.push(d);               // remember at most 3 turns
}
```

Why a queue?

- Imagine going right and tapping *up* then *left* quickly (a U-turn). If there were no queue the second key would arrive before the first move happened, and "left" would be seen as a reverse of "right" and ignored. The snake would just go up. With a queue, both turns happen on consecutive ticks, which is what the player meant.
- We compare against the **last queued direction**, not the current one, so reverse-detection stays correct while turns are waiting.
- Max 3 keeps it from remembering a whole minute of key mashing.
- At the start of each tick the first queued turn is applied, and checked once more so a reversal can never get through:

```js
if (p.queue.length){ const d = p.queue.shift(); if (!(d.x === -p.dir.x && d.y === -p.dir.y)) p.dir = d; }
```

> **Mistake to avoid:** setting `snake.dir` directly from the key handler. Two quick keys in one tick will let the snake reverse into itself.

### 3.5 One step: `step(s)`

This function moves **any** snake (player or enemy) by one cell. Read it slowly, it is the heart of the game.

```js
function step(s){
  const p = !s.enemy, head = s.body[0];
  let nx = head.x+s.dir.x, ny = head.y+s.dir.y;
  if (nx < 0 || ny < 0 || nx >= G.cols || ny >= G.rows){
    if (S.walls === 'wrap'){ nx = (nx+G.cols)%G.cols; ny = (ny+G.rows)%G.rows; }
    else return kill(s,'wall');
  }
  ...
```

1. Work out the **next cell** (`nx`, `ny`).
2. If it is outside the board: either **wrap** to the other side with modulo `%`, or die. Note `(nx+G.cols)%G.cols`. Adding `G.cols` first matters because `-1 % 20` is `-1` in JavaScript, but `(-1+20)%20` is `19`.
3. Look for food in that cell, and compute how much the snake will grow:

```js
const fi = G.foods.findIndex(f => f.x === nx && f.y === ny);
const food = fi >= 0 ? G.foods[fi] : null, def = food ? FOODS[food.type] : null;
const pending = s.grow + ((def && def.grow) || 0);
const popTail = pending <= 0;
```

4. **Collision checks.** The tail cell is special:

```js
const self = popTail ? s.body.slice(0,-1) : s.body;
for (const b of self) if (b.x === nx && b.y === ny) return kill(s,'self');
```

If the snake is **not** growing this move, its tail will move away, so the tail cell is a legal place to go (you can chase your own tail). `slice(0,-1)` drops the tail from the list we check. If it **is** growing, the tail stays and counts as solid.

5. Other snakes: touching any body segment kills the mover. If it was the *head* of the other snake (head-on crash) **both** die:

```js
const headOn = b === o.body[0];
kill(s,'snake',o);
if (headOn) kill(o,'snake',s);
return false;
```

6. Ghost food lets the *player* skip rock and snake checks (`const ghost = p && s.fx.ghost > 0`). Walls still kill you.
7. If we survived: move.

```js
s.body.unshift({x:nx,y:ny});                       // new head
if (pending > 0) s.grow = pending-1; else s.body.pop();   // keep or drop the tail
if (food){ G.foods.splice(fi,1); eat(s, food, def); }
return s.alive;
```

**This is the Snake trick:** the snake moves by *adding a head and removing a tail*. Growing is simply "do not remove the tail this time". No segment is ever "moved".

`step` returns `false` when the snake died, so `tick()` can stop early:

```js
function tick(){
  const p = G.player;
  if (p.queue.length){ ... }
  if (!step(p)) return;                 // player died: stop everything
  for (const e of G.enemies){
    if (!e.alive) continue;
    e.acc += S.enemySpeed/100;          // enemy speed 80% adds 0.8 per tick
    if (e.acc < 1) continue;            // not enough yet, skip this tick
    e.acc -= 1;
    e.dir = aiDir(e);
    step(e);
    if (G.state !== 'running') return;
  }
}
```

**How an enemy moves slower than you without a second timer:** each tick it earns `enemySpeed/100` "move points". It only moves when it has a full point. At 80% it moves 4 ticks out of every 5. This is the same bucket idea as 3.2, just with simpler numbers.

### 3.6 Food: a table, not a pile of `if`s

```js
const FOODS = {
  apple :{emoji:'🍎', color:'#ef4444', grow:1, pts:10, w:0, ...},
  golden:{emoji:'⭐', color:'#facc15', grow:3, pts:50, w:8, ttl:9000, ...},
  speed :{..., fx:'speed', dur:5000, ...},
  poison:{..., pts:-20, poison:3, ...},
  ghost :{..., fx:'ghost', dur:6000, ...}
};
```

Each food is **data**: how many segments it grows (`grow`), points (`pts`), time before it disappears (`ttl`), which effect it starts (`fx`) and for how long (`dur`), and a **weight** `w` for how common it is. The code that eats food reads the fields, it does not know food names:

```js
if (def.fx){ s.fx[def.fx] = def.dur; ... }
if (def.shrink) shrinkSnake(s, def.shrink);
if (def.poison){ ... shrinkSnake(s, def.poison); }
```

> **Why this is good:** adding a new food (say "bomb") means adding one row. The logic stays the same. This is called **data-driven design** and it is one of the biggest time savers in game code.

**Picking a random special food by weight** (rarer foods have smaller `w`):

```js
function pickSpecial(){
  const types = Object.keys(FOODS).filter(k => k !== 'apple' && S['f_'+k]);
  if (!types.length) return null;
  let total = types.reduce((a,k) => a+FOODS[k].w, 0), r = Math.random()*total;
  for (const k of types){ r -= FOODS[k].w; if (r <= 0) return k; }
  return types[0];
}
```

Imagine a number line as long as the total weight, divided into stretches (one per food, as long as its weight). Throw a dart (`r`) at a random point and see which stretch it lands in. Subtracting weights one by one is the way to find that stretch.

**Placing food without ever putting it on a snake:** `spawnFood` first collects *all free cells* and then picks one.

```js
const occ = occupancy(false, true), free = [];
for (let i=0;i<occ.length;i++) if (!occ[i]) free.push(i);
if (!free.length) return false;
const i = free[rnd(free.length)];
```

The alternative (pick a random cell, retry if taken) gets slower and slower as the board fills up and may never finish. Listing the free cells always finishes. The cost is looping over the board (up to 1600 cells), which is nothing.

`occupancy()` returns a `Uint8Array` (one byte per cell) where 1 means blocked. A **typed array** is faster and smaller than an array of booleans. The first argument `skipTails` leaves each tail cell free because that cell is about to be vacated.

**Special foods expire:** every tick `ttl` goes down; the food is drawn blinking when under 2.5 seconds, with a ring around it that shrinks (see `drawFood`). The filter removes dead ones:

```js
G.foods = G.foods.filter(f => { if (f.ttl == null) return true; f.ttl -= dt; return f.ttl > 0; });
```

### 3.7 Eating, scoring and effects

`eat(s, food, def)` is called for both players and enemies, but only the player scores:

- Points: `G.score = Math.max(0, G.score + def.pts)`. `Math.max(0, ...)` means poison can lower the score but never below zero.
- **Speed-up as you eat** (optional): `G.speedBase = Math.min(22, S.speed + G.eaten*0.3)`. It is computed from the *starting* speed plus a bonus, not by adding to the current one. This avoids drift if a setting changes.
- Effects: `s.fx[def.fx] = def.dur` and speed/slow cancel each other, otherwise two opposite effects would stack in a confusing way.
- Poison: if the snake would be shorter than 2 afterwards it dies, else it shrinks. A snake never becomes 1 segment long, `shrinkSnake` stops at 2.
- Floating text and particles give feedback (see 3.11).

### 3.8 Dying and winning (there is no win)

```js
function kill(s, reason, by){
  if (!s.alive) return false;
  s.alive = false;
  ...
  if (!s.enemy){
    G.msg = MSG[reason] || 'Game over';
    G.shake = 320;
    if (G.score > best){ best = G.score; lsSet(BEST_KEY, String(best)); G.newBest = true; }
    sfx('die'); setState('over');
  } else {
    s.respawn = 3500;
    if (by === G.player){ G.kills++; G.score += 30; ... }
  }
  return false;
}
```

- `if (!s.alive) return false;` makes `kill` safe to call twice (a head-on crash calls it for both).
- The player's death ends the game and stores a new best. An enemy's death starts a **respawn timer** (3.5 s) and, if *you* caused it, gives you a kill and 30 points.
- `return false` is used so callers can write `return kill(...)` and the step reports "died".

**Respawning an enemy** tries up to 80 random places and rejects a place if:

- it is within 7 cells (Manhattan distance) of the player's head, or
- any cell where the new snake (plus 4 cells of warning in front of it) would be is occupied.

If no place is found, it tries again in 0.6 s. Never assume a random placement will succeed first time.

### 3.9 The enemy brain

An enemy picks a direction each time it moves (`aiDir`). It is a **scoring** AI: list the legal moves, give each one a score, take the best.

1. **Build the legal options.** Skip reversing, skip cells that are walls (unless wrap), skip occupied cells.

```js
const occ = occupancy(true, false);     // tails count as free
for (const d of DIRS){
  if (d.x === -e.dir.x && d.y === -e.dir.y) continue;
  ...
  if (occ[idx]) continue;
  opts.push({d, nx, ny, idx});
}
if (!opts.length) return e.dir;         // boxed in: keep going (and die)
```

2. **Choose a target:** the nearest apple or golden apple, using **Manhattan distance** (|dx|+|dy|). With wrap-around walls `wdist` takes the shorter way round: `Math.min(dx, G.cols-dx)`.
3. **Score each option:** closer to the target is better.

```js
let sc = target ? -wdist(o.nx, o.ny, target.x, target.y) : 0;
sc += Math.random()*0.5;               // tiny noise so it is not robotic
```

4. **Brain level (`enemyIQ`) adds more thinking:**

| Level | Name | Extra behaviour |
|---|---|---|
| 1 | Easy | 25% of the time picks a random legal move |
| 2 | Normal | Runs a **flood fill** to avoid dead ends, avoids poison |
| 3 | Hard | Also stays away from the player's head |

**Flood fill** is the clever part. After a candidate move, how many empty cells can the snake still reach from there?

```js
function flood(occ, start, limit){
  const seen = new Uint8Array(occ.length), q = [start]; seen[start] = 1; let n = 0;
  while (q.length && n < limit){
    const i = q.pop(); n++;
    ... for each of 4 neighbours: if free and not seen -> mark and push
  }
  return n;
}
```

If the reachable area is smaller than the snake's own length, that move leads into a pocket it cannot escape from, so it gets `-100` and is almost never chosen. `limit` (70 cells) stops the search early because we only need to know "is there room", not the exact size. This is how a very small piece of code makes the enemy look smart.

> **Why random noise matters:** without `Math.random()*0.5`, two enemies in the same situation would always make the same choice and look like robots. A tiny noise breaks ties.

### 3.10 Skins and colours

- `segColor(s, i, n)` returns the colour of segment `i` out of `n`, depending on the pattern: `solid`, `gradient` (mix from colour 1 to colour 2 along the body), `stripes` (alternate), `rainbow` (hue moves with time and position), `neon` (glow drawn in the renderer).
- A second or third enemy is shaded a little darker (`shade(c1, 1-0.16*s.idx)`) so you can tell them apart.
- Helpers `mix`, `shade`, `hsl2hex` are small colour maths functions. **`shade(c, f)`**: below 1 darkens (mixes with black), above 1 lightens (mixes with white).

### 3.11 Effects: particles and floating text

```js
function burst(x, y, color, n, power){
  if (!S.particles) return;
  for (let i=0;i<n;i++) G.parts.push({x:x+.5, y:y+.5, z:.5, vx:..., vy:..., vz:..., life:..., size:..., color});
  if (G.parts.length > 320) G.parts.splice(0, G.parts.length-320);
}
```

- A particle has position (x, y, **z = height**), velocity, and `life` in ms.
- `updateFx` moves them, applies gravity to `vz`, bounces on the ground (`vz *= -0.4`), then removes the dead ones.
- **Cap at 320**: if something creates thousands of particles, the oldest are dropped, keeping the game fast.
- **Screen shake:** `G.shake` counts down; while positive, `render()` does `ctx.translate(random, random)` before drawing.

Effects use **real time** (`dt`), not the move tick, so they stay smooth at any speed.

### 3.12 HUD without waste

```js
const setText = (el, v) => { v = String(v); if (el._v !== v){ el.textContent = v; el._v = v; } };
```

`updateHUD()` runs 60 times a second, but the text rarely changes. `setText` remembers the last value on the element (`el._v`) and only touches the DOM when it changed. Changing the DOM costs far more than comparing two strings. The effects bar uses the same idea with an HTML string compare (`bar._h`).

---

## 4. Part B: drawing

### 4.1 Layout: how big is everything?

`layout()` runs when the board size, cell size or view mode changes. It fills the object `L` with everything the renderers need.

**2D:** a cell is `c` pixels. `L.P(x, y, z)` converts a grid position to a pixel position: `[x*c, y*c - z*c*0.9]`. `z` lifts things up the screen (used by particles and floating text).

**3D (isometric):** an isometric view draws a square grid as a diamond. A cell is `tw` wide and `tw/2` high. The same function `L.P` now does the maths:

```js
L.P = (x,y,z=0) => [L.ox+(x-y)*tw/2, L.oy+(x+y)*th/2 - z*zu];
```

- `(x - y) * tw/2` moves right as x grows and left as y grows.
- `(x + y) * th/2` moves down as either grows.
- `- z*zu` moves up for height.

**The key idea:** every drawing function calls `L.P(...)` and never does its own maths. So the particles, food and floating text work in both modes without extra code. If you change the camera you change one function.

**Sharp on retina screens:** the canvas has a *pixel size* (`cv.width`) and a *display size* (`cv.style.width`). We multiply the pixel size by `devicePixelRatio` (capped at 2) and then `ctx.setTransform(L.dpr, 0, 0, L.dpr, 0, 0)` so all drawing code can keep using normal coordinates.

### 4.2 The 2D renderer

Draw order is back to front (painter's algorithm):

1. Fill the board colour, then paint a **checkerboard** by filling cells where `(x+y)&1` is 1. `&1` is a fast "is odd".
2. Optional grid lines in one `beginPath` and a single `stroke()` (one call is much faster than a stroke per line).
3. Rocks, food, enemies, then the player on top.
4. A border: solid red for deadly walls, dashed blue for wrap-around walls (so the rule is visible).

Segments are drawn **tail first** (`for i = n-1 down to 0`) so the head ends up on top.

### 4.3 The 3D renderer: sort by depth

In an isometric view, things nearer to the bottom-right of the board must be drawn **after** things behind them, otherwise a far block could paint over a near one. The fix is simple: give each thing a depth `d = x + y` and sort.

```js
const items = [];
G.rocks.forEach(i => items.push({d:x+y, f:() => cube(...)}));
G.foods.forEach(f => items.push({d:f.x+f.y+0.01, f:() => {...}}));
allSnakes().forEach(s => s.body.forEach((b,i) => items.push({d:b.x+b.y+(i===0?0.02:0), f:() => seg3D(s,i)})));
items.sort((a,b) => a.d-b.d).forEach(it => it.f());
```

- Each item is `{d, f}`: a depth and a function that draws it.
- The small additions (`+0.01`, `+0.02`) break ties so food sits above the floor and the head above its neighbours.
- A **cube** is three polygons: top (brightest), left side and right side (darker). Shading the sides darker is what makes a flat shape look like a block.

### 4.4 Eyes that face the right way

`drawEyes` places two eyes forward of the head centre and spread to each side of the direction of travel, using a perpendicular vector: for direction `(fx, fy)` the sideways vector is `(-fy, fx)`. Swapping and negating coordinates is the standard way to get a vector at 90 degrees.

---

## 5. Part C: input

| Input | How it works |
|---|---|
| **Keyboard** | A lookup table `KEYDIR` maps `ArrowUp` and `KeyW` to the same direction. We use `e.code` (physical key), so WASD works on any keyboard layout |
| **Swipe** | Remember the touch start. On release compare `dx` and `dy`. If the bigger of the two is under 24 px it was a tap, ignore it |
| **D-pad buttons** | Use `pointerdown` (fires immediately) instead of `click` (which waits for release) |
| **Pause** | `Space` or `P`. Also **auto-pause** when the tab is hidden (`visibilitychange`) |

Keyboard details a junior often misses:

```js
if (e.ctrlKey || e.metaKey || e.altKey) return;        // never steal browser shortcuts
...
if (t && /^(INPUT|SELECT|TEXTAREA|BUTTON)$/.test(t.tagName)){   // typing in a form?
  if (G.state !== 'running') return;                  // let the settings panel have the keys
  t.blur();
}
e.preventDefault();                                   // stop arrows scrolling the page
```

- Do not hijack `Ctrl+R`.
- If a settings control has focus and the game is not running, the arrow keys must still change the slider, so we return.
- `preventDefault()` stops the page scrolling when you press the arrow keys.
- `touchmove` calls `preventDefault` (with `{passive:false}`) so swiping on the board does not scroll the page.

---

## 6. Part D: the settings panel

### 6.1 One list builds everything

```js
const SCHEMA = [
  {g:'🎮 Game', open:true, items:[
    {k:'speed', t:'range', l:'Start speed', min:3, max:20, fmt:v=>v+' moves/s'},
    {k:'walls', t:'seg', l:'Walls', opts:[['solid','Deadly'],['wrap','Wrap around']]},
    {k:'cols', t:'range', l:'Board width', min:10, max:40, restart:1},
    {k:'obstacleCount', t:'range', l:'Rock count', min:2, max:40, dep:'obstacles', restart:1}
    ...
```

Each item says:

| Field | Meaning |
|---|---|
| `k` | the key in `S` (and in saved data) |
| `t` | control type: `range`, `toggle`, `seg` (button group), `select`, `color`, `swatch`, `button`, `note` |
| `l`, `h` | label and hint text |
| `min`, `max`, `step`, `fmt` | for ranges |
| `opts` | for `select` and `seg` |
| `dep` | greyed out unless this other setting is on |
| `restart` | changing it starts a new game |

`buildControl(it)` is one function with a branch per type. It builds the HTML with a small helper `el(tag, props, ...kids)` and registers two things:

- a **change handler** that calls `commit(it, value)`, and
- a **sync function** pushed into the array `syncs`, which writes the current setting back into the control.

```js
function commit(it, v){
  S[it.k] = v; save();
  if (it.k.startsWith('f_') && G) G.foods = G.foods.filter(...);   // food toggled off: remove it now
  if (it.restart) newGame();
  applyLook(); syncDeps(); syncAll();
}
```

**Why `syncAll()` after every change?** Some actions change many settings at once (Randomise, Reset). If every control can re-read `S`, then *any* code can change `S` and then call `syncAll()`, and the panel is correct. The panel never needs to know who changed what. This is a simple form of **one-way data flow**: data flows from `S` to the screen.

**`syncDeps()`** greys out the rows whose `dep` setting is off and disables their inputs (`x.disabled = !on`), so you cannot change "Rock count" when rocks are off.

### 6.2 Loading saved settings safely

```js
function loadSettings(){
  let saved = {};
  try { saved = JSON.parse(lsGet(KEY) || '{}') || {}; } catch(e) {}
  const out = {};
  for (const k in DEFAULTS) out[k] = (typeof saved[k] === typeof DEFAULTS[k]) ? saved[k] : DEFAULTS[k];
  SCHEMA.forEach(g => g.items.forEach(it => {
    if (it.t === 'range') out[it.k] = clamp(+out[it.k] || DEFAULTS[it.k], it.min, it.max);
    if (it.t === 'color' || it.t === 'swatch') if (!/^#[0-9a-f]{6}$/i.test(out[it.k])) out[it.k] = DEFAULTS[it.k];
    if (it.t === 'select' && !it.opts.some(o => o[0] === out[it.k])) out[it.k] = DEFAULTS[it.k];
    ...
```

Never trust saved data. It may be from an older version of the game, edited by hand, or corrupted. The loader:

1. Starts from `DEFAULTS` (so a new setting always has a value).
2. Accepts a saved value only if its **type matches** the default's type.
3. Re-checks it against the schema (clamp numbers, check colours with a regex, check a choice is in the list).

`lsGet`/`lsSet` wrap `localStorage` in `try/catch` because it can throw in private windows or when storage is full.

### 6.3 Randomise everything

`randomiseAll()` rolls new values for most settings (speed, walls, rocks, skins, enemy, view...) but **keeps board size, dark mode and sound** so the player's screen layout does not jump. It builds all the changes in one `Object.assign(S, {...})`, then `save(); applyLook(); newGame(); syncAll(); syncDeps();`. Notice that the same four calls appear after every bulk change. That pattern is deliberate.

The colours are chosen by **hue**, not by RGB: pick one random hue for the player (`h`), then pick the enemy hue far away (`eh = h + 120 + rnd(120)`) so the two snakes always contrast. Random RGB would often give two similar muddy colours.

---

## 7. Part E: sound

```js
function sfx(kind){
  if (!S.sound) return;
  try {
    AC = AC || new (window.AudioContext || window.webkitAudioContext)();
    if (AC.state === 'suspended') AC.resume();
    const tone = (f,t0,d,type='square',v=0.04) => { /* oscillator -> gain -> speakers */ };
    if (kind==='eat'){ tone(520,0,.09); tone(780,.07,.09); }
    ...
```

- No audio files: a **square wave** at 520 Hz then 780 Hz is a classic "eat" blip.
- The `AudioContext` is created on the first call (which happens after a keypress), because browsers do not allow sound before the user interacts.
- The volume is ramped down with `exponentialRampToValueAtTime(0.0001, ...)`, which avoids the click you hear if a sound stops abruptly.
- Everything is inside `try/catch`, so a browser without audio simply stays silent.

---

## 8. Mistakes to avoid (quick reference)

| Mistake | Fix |
|---|---|
| Moving the snake every animation frame | Use the accumulator (3.2) so speed does not depend on the screen |
| Not capping `dt` | `Math.min(100, ...)`, or the snake teleports after the tab sleeps |
| Setting direction directly from the key | Queue turns, and test against the last queued turn (3.4) |
| Treating the tail as solid when it is about to leave | `slice(0,-1)` when not growing (3.5) |
| Using `-1 % n` for wrap-around | `(n + x) % n` |
| Random food placement by retrying | List free cells, then pick one (3.6) |
| Writing food logic as `if (food === 'golden')...` | Put rules in a data table (3.6) |
| Enemy AI that only chases food | Flood fill so it does not trap itself (3.9) |
| Writing the same value to the DOM 60 times a second | `setText` compares first (3.12) |
| Trusting data from `localStorage` | Check type, clamp, whitelist (6.2) |
| Starting sound without a user gesture | Create the `AudioContext` on first use |
| Drawing 3D things in list order | Sort by depth `x + y` (4.3) |

---

## 9. Try it yourself (exercises)

1. **Easy:** add a new food `bomb` that removes all rocks. Which three places change (hint: `FOODS`, `eat`, and the settings list picks it up by itself)?
2. **Easy:** change the enemy respawn time from 3.5 s to 6 s. Which line?
3. **Medium:** add a score multiplier that doubles points for 5 seconds. Reuse the `fx` timers.
4. **Medium:** make the snake leave a trail of particles in its colour. Where would you call `burst`?
5. **Hard:** add a second flood fill check for the *player* that shows a warning when the snake is about to trap itself.
6. **Hard:** add a `moves/second` limit for enemy level 3 that gets faster over time, without adding a new timer (use the `acc` points idea).

---

## 10. Glossary

| Term | Meaning |
|---|---|
| **Tick** | One step of the game rules (one move), as opposed to one screen frame |
| **Fixed time step / accumulator** | Collect elapsed time in a bucket and take out whole steps, so speed is independent of frame rate |
| **dt** | Milliseconds since the previous frame |
| **Cell index** | `y*cols + x`: one number per grid cell |
| **Typed array** | `Uint8Array` and friends: fast fixed-type arrays |
| **Flood fill** | Counting the empty cells you can reach from a start cell |
| **Manhattan distance** | `|dx| + |dy|`, distance along a grid |
| **Data-driven** | Behaviour described by a table the code reads |
| **Schema** | A list that describes the shape of something (here: every setting) |
| **Isometric** | A diamond-looking 3D view made from a flat grid |
| **Painter's algorithm** | Draw far things first, near things last |
| **Particle** | A tiny short-lived dot for visual effects |
| **DPR** | Device pixel ratio: real pixels per CSS pixel |

---

## 11. Ideas for later

- Two-player mode on one keyboard (second `KEYDIR` table).
- Save a replay as the list of turns (`queueDir` calls with tick numbers), and play it back with a seeded random generator.
- A "daily" board using a seeded RNG for rocks and food.
- Make it an installable app with the kit's `tools/pwaify.py` (see the PWA page).
