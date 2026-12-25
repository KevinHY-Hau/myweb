[[_TOC_]]

# Chapter 3: Breakout Studio (polygon bricks, mazes, power-ups and a physics engine in 68 KB)

> **Who this is for:** a junior developer who knows basic HTML, CSS and JavaScript and wants to understand *why* this game is built the way it is.
> **How to read it:** each section starts with the idea in plain words, then shows the real code from `chapter3.html`, then lists the mistakes I would expect you to make.
> **Status:** built and delivered. Single file, about 68 KB, no libraries.
> **Prerequisite:** read [Chapter 2](chap2-learning) first. This page does not repeat the settings-panel, saving and sound ideas that are explained there.

---

## 1. The big picture

### 1.1 What we built

Breakout (a ball, a bar and a wall of bricks), turned up to eleven. The bricks can be rectangles, squares, triangles, diamonds or a random mix. They can need several hits, move sideways, move down, spin, shoot at you, or be replaced by unbreakable rocks arranged as a maze. Broken bricks drop 17 kinds of power-ups and penalties.

| Item | Detail |
|---|---|
| Page | `chapter3.html`, one file |
| Drawing | One canvas. Each brick is painted **once** into a small hidden canvas (a *sprite*) and then stamped every frame |
| Physics | Own code: circle against convex polygon, with sub-steps so a fast ball cannot skip through a brick |
| Level builder | `generate()` builds rows of bricks, optionally a maze, then adds toughness and shooters |
| Difficulty | `levelStep` makes each level a bit harder **without** making the ball faster |
| Extras | 17 rewards, 4 weapons (gun, double gun, homing missile, bomb), shield/safety net, particles, shake |

### 1.2 Why these choices

| Decision | Why | What you give up |
|---|---|---|
| **Circle vs polygon collision written by hand** | Real shapes (triangles, diamonds) need real maths. A rectangle-only check would make triangles feel wrong | You must understand the maths (see 3.5) |
| **Sub-stepping the ball** | At high speed a ball can move further than a brick is thick in one frame, and pass through it ("tunnelling") | More collision checks per frame |
| **Sprite cache for bricks** | A gradient-filled polygon is slow to draw. Thousands of bricks every frame would stutter | A little memory, and the cache must be cleared when sizes change |
| **Cap at 7000 bricks (`MAXB`)** | Someone will set the brick width to 4 px | The field is limited and a note tells the player why |
| **The ball radius is limited by the smallest brick** | A ball bigger than a brick would get stuck inside it | The ball can end up smaller than the setting (a note explains) |
| **Level difficulty never changes ball speed** | Faster balls feel unfair, more bricks and rocks feel like progress | The game gets harder in other ways |
| **Time in seconds (`dt`) not milliseconds** | Physics formulas read naturally: `x += vx*dt` | Convert when you use `performance.now()` |

---

## 2. How the pieces talk to each other

::: mermaid
graph TD
  I[Mouse / touch / keys / d-pad] --> P[Bar target position]
  F[frame: dt capped at 1/30 s] --> U[update]
  U --> BR[Bricks: descent, slide, spin, shoot]
  U --> BA[Balls: stepBall with sub-steps]
  BA --> CB[collideBall: walls, floor, bar, bricks]
  CB --> CP[circlePoly: geometry]
  CB --> DM[damage] --> DR[maybeDrop]
  U --> W[Weapons and bullets]
  U --> D[Drops fall -> applyReward]
  G[(G: game state)] --> R[render]
  S[(S: settings)] --> GEN[generate: level layout]
  GEN --> G
:::

**Object roles:**

- `S` = settings (what the player chose), `G` = this game (bricks, balls, bar, score, timers). Same split as chapter 2.
- A brick, a ball, a bullet and a drop are all plain objects inside arrays on `G`.

---

## 3. Part A: the physics

### 3.1 Time in seconds, capped

```js
function frame(now){
  const dt = Math.min(1/30, Math.max(0, (now-last)/1000)); last = now;
  G.t += dt;
  if (G.state === 'running') update(dt);
  else { for (const p of G.parts){ p.life -= dt; } G.parts = G.parts.filter(p => p.life > 0); }
  render(); updateHUD();
  requestAnimationFrame(frame);
}
```

- `(now-last)/1000` turns milliseconds into **seconds**.
- `Math.min(1/30, ...)` means we never simulate more than 1/30 s at once. If the tab sleeps, the game does not leap forward.
- `Math.max(0, ...)` protects against a negative dt (it can happen when the clock jumps).
- When the game is paused we still age the particles so they fade instead of freezing.

Speeds are in **pixels per second** and positions move by `speed * dt`. This is the standard way to make motion independent of frame rate.

### 3.2 Sub-stepping: stopping the ball tunnelling through bricks

Say the ball moves 600 px/s and a frame lasts 1/60 s. It moves **10 px** per frame. If a brick is only 6 px thick, the ball can be on one side in frame N and the other side in frame N+1, and never "touch" it. That is called **tunnelling**.

The fix is to cut the frame into smaller pieces:

```js
function stepBall(ball, dt){
  const spd = ballSpd(), vl = Math.hypot(ball.vx, ball.vy) || 1;
  ball.vx = ball.vx/vl*spd; ball.vy = ball.vy/vl*spd;           // keep the speed exactly right
  const stepMax = Math.max(1.5, Math.min(ball.r*0.6, G.minD*0.45));
  const n = clamp(Math.ceil(spd*dt/stepMax), 1, 28), h = dt/n;
  for (let i=0;i<n && ball.alive;i++){
    ball.x += ball.vx*h; ball.y += ball.vy*h;
    collideBall(ball, spd);
    if (ball.stuck) return;
  }
  if (!isFinite(ball.x) || !isFinite(ball.y)){ ball.alive = false; }
}
```

- `ball.vx/vl*spd` rescales the velocity to the wanted speed. Collisions and rewards can change the direction, so we **re-normalise every frame** to avoid the speed drifting.
- `stepMax` is the farthest the ball may move per sub-step: about 60% of its radius, but also less than 45% of the smallest brick (`G.minD`). Small bricks mean smaller steps.
- `n` is how many sub-steps that needs, between 1 and 28 (the cap protects the CPU).
- After each little move we run the whole collision check.
- The last line is a **safety net**: if maths ever produced `NaN` or `Infinity`, we remove that ball instead of letting the game freeze.

> **Rule for you:** whenever something fast must collide with something thin, move in steps no bigger than half the thin thing.

### 3.3 Wall, floor and bar

```js
if (ball.x < r){ ball.x = r; ball.vx = Math.abs(ball.vx); sfx('wall'); }
else if (ball.x > W-r){ ball.x = W-r; ball.vx = -Math.abs(ball.vx); sfx('wall'); }
if (ball.y < r){ ball.y = r; ball.vy = Math.abs(ball.vy); sfx('wall'); }
```

Notice the pattern: **push the ball back inside** (`ball.x = r`) **and set the velocity's sign** with `Math.abs`. We use `Math.abs` / `-Math.abs` instead of `vx = -vx`. Why? If the ball were inside the wall for two frames in a row, `-vx` would flip it twice and send it back into the wall. Setting the *sign* is safe to repeat.

The **bar** is the player's tool, and its bounce is not a mirror. Where the ball lands decides the angle:

```js
const t = clamp((ball.x - P.x)/(P.w/2), -1, 1), a = t*1.05;
ball.vx = Math.sin(a)*spd; ball.vy = -Math.cos(a)*spd;
```

- `t` goes from -1 (left edge) to +1 (right edge). `a = t*1.05` radians is about +-60 degrees.
- `sin(a)` is the sideways part, `-cos(a)` is the upward part. The ball always leaves going **up**, and the further from the centre, the more sideways. That gives the player control.
- `ball.y = top - r` puts the ball exactly on top of the bar so it cannot be caught inside it.

The floor has three modes: nothing (the ball falls out), **safety net** (a limited number of bounces, `G.shield`), or **solid floor** (can never lose).

### 3.4 Avoiding the endless horizontal bounce

```js
const minVy = spd*0.16;
if (Math.abs(ball.vy) < minVy){
  ball.vy = (ball.vy < 0 || ball.vy === 0 ? -1 : 1)*minVy;
  const l = Math.hypot(ball.vx, ball.vy) || 1; ball.vx = ball.vx/l*spd; ball.vy = ball.vy/l*spd;
}
```

A ball that is almost perfectly horizontal can bounce between two side walls for a very long time. We force at least 16% of the speed into the vertical direction, then re-normalise. Real games have this rule because players hate boring stalemates.

### 3.5 Circle against a convex polygon (the clever part)

Bricks are polygons: a list of corner points. `circlePoly(px, py, r, b)` answers: *does a circle at (px, py) with radius r touch brick b, and if so, which way is "out" and how deep is the overlap?* The answer goes into three global variables (`CNx`, `CNy` = the push direction, `CPen` = how far to push).

**Step 1: world corners.** A brick is stored with corners relative to its centre (`b.lv`), and may be rotated (`b.ang`). We turn them into real positions with a rotation:

```js
function worldVerts(b){
  const c = Math.cos(b.ang), s = Math.sin(b.ang), lv = b.lv;
  for (let i=0;i<b.nv;i++){ const x = lv[2*i], y = lv[2*i+1];
    TMP[2*i] = b.cx + x*c - y*s; TMP[2*i+1] = b.cy + x*s + y*c; }
}
```

`x*c - y*s` and `x*s + y*c` is the standard 2D rotation formula. The result goes into one shared array `TMP` (a `Float64Array`) that is reused every time, so there is no memory churn (no new arrays 100 times a frame).

**Step 2: look at each edge.** For each side of the polygon we do two things:

```js
const ax = TMP[2*i], ay = TMP[2*i+1], j = (i+1)%n, ex = TMP[2*j]-ax, ey = TMP[2*j+1]-ay, l2 = ex*ex+ey*ey;
const wx = px-ax, wy = py-ay;
if (ex*wy - ey*wx <= 0) inside = false;
let t = l2 > 0 ? (wx*ex + wy*ey)/l2 : 0; t = t<0 ? 0 : t>1 ? 1 : t;
const qx = ax+t*ex, qy = ay+t*ey, dx = px-qx, dy = py-qy, d2 = dx*dx+dy*dy;
if (d2 < minD2){ minD2 = d2; bi = i; cpx = qx; cpy = qy; }
```

- **Inside test.** `ex*wy - ey*wx` is a **cross product**. Its sign tells you whether the point is on the left or right of the edge. If the point is on the "inside" side of *every* edge, it is inside the polygon (this works for convex shapes only, which is why we only use rectangles, triangles and diamonds).
- **Closest point on the edge.** Project the point onto the edge line (`t`), then **clamp `t` between 0 and 1** so the closest point stays on the segment, not on the infinite line. `qx, qy` is that closest point.
- Keep the edge with the smallest distance (compared as squared distance `d2`, so no slow square root until the end).

**Step 3: decide.**

```js
if (inside){ /* centre of the ball is inside the brick: push out through the nearest edge */ ... return true; }
if (minD2 >= r*r) return false;        // too far away: no touch
const d = Math.sqrt(minD2);
CNx = (px-cpx)/d; CNy = (py-cpy)/d; CPen = r - d; return true;
```

- If the centre is inside, push out through the nearest edge's normal.
- If the closest point is farther than the radius, there is no collision.
- Otherwise the push direction is *from the closest point to the ball centre*, and the penetration is `r - d`.

**Step 4: react (in `collideBall`).**

```js
ball.x += CNx*CPen; ball.y += CNy*CPen;                       // 1. move out of the brick
const dot = ball.vx*CNx + ball.vy*CNy;
if (dot < 0){ ball.vx -= 2*dot*CNx; ball.vy -= 2*dot*CNy; }     // 2. reflect the velocity
if (b.rock){ sfx('wall'); ... } else damage(b, 1);               // 3. hurt the brick
```

**Reflection formula.** `v' = v - 2 (v . n) n` mirrors a velocity around the surface normal `n`. `dot < 0` means the ball is moving *into* the surface. If it already moves away (dot >= 0), we leave the velocity alone, which avoids the ball sticking to a brick.

> **Why corners feel right:** because the push direction points from the *closest point* to the ball, hitting a corner bounces the ball diagonally away, like a real ball on a real corner.

**Cheap rejection first.** Before this maths, `collideBall` skips bricks that are obviously far away:

```js
const dy = b.cy - by, lim = b.R + r + 1;
if (dy > lim || dy < -lim) continue;
const dx = b.cx - bx; if (dx > lim || dx < -lim) continue;
```

`b.R` is the brick's "bounding radius" (centre to farthest corner). If the ball is farther than `R + r` in x or y, there is no way they touch. This **broad phase** check costs two comparisons and removes 99% of the work.

### 3.6 Fireball: pierce instead of bounce

With the fire power-up (`pierce`), the ball does not bounce off normal bricks. It destroys them (`damage(b, 999)`) and keeps going. Two details:

- `ball.hit` and `ball.seen` are sets of bricks. We only hit a brick **once** while the ball overlaps it; otherwise a piercing ball would "hit" the same brick on every sub-step.
- Rocks still bounce the ball.

### 3.7 Bullets, homing and bombs

| Weapon | Behaviour |
|---|---|
| Gun / double gun | Straight bullets at `vy = -760`. Auto-fire (setting) or hold click / Space |
| Homing | Looks for the nearest living non-rock brick, **turns toward it by at most 5 radians per second**, accelerates up to 520 px/s |
| Bomb | Slow, big. On impact calls `explode(x, y)`, which damages every brick within 75 px for 3 |

**Homing** is a nice example of simple steering:

```js
const want = Math.atan2(u.tgt.cy-u.y, u.tgt.cx-u.x), cur = Math.atan2(u.vy,u.vx);
let da = want - cur; while (da > Math.PI) da -= 6.283185; while (da < -Math.PI) da += 6.283185;
const na = cur + clamp(da, -5*dt, 5*dt);
```

- `atan2` gives an angle. `da` is the angle we want to turn.
- The two `while` loops wrap `da` into -180..+180 degrees, so the missile turns the **short way** round, not the long way.
- `clamp(da, -5*dt, 5*dt)` limits how fast it can turn, so the missile swings in an arc instead of snapping to the target.
- The target is only re-chosen every 0.25 s (`u.tt`), not every frame, which is both cheaper and looks smoother.

---

## 4. Part B: building a level (`generate`)

### 4.1 The big idea

`generate()` is a pipeline. It reads the settings and the current level number and fills `G.bricks`:

1. **Decide the shape and margins** (a maze forces rectangles; sliding bricks need side margins).
2. **Scale difficulty by level.**
3. **Work out the number of rows** (and cap the total).
4. **Optionally make a maze.**
5. **For each row, lay out cells, decide rock / spin, build the polygon.**
6. **Limit the ball size** so it fits.
7. **Second pass:** toughness and shooters.
8. **Per-row movement settings.**

### 4.2 Difficulty scaling that does not change ball speed

```js
const Lv = G.level - 1, st = S.levelStep;
const depthEff = Math.min(100, S.depth + Lv*st*0.8);
const rockEff  = Math.min(40,  S.rockPct + Lv*st*0.4), shootEff = Math.min(30, S.shootPct + Lv*st*0.4);
const toughEff = Math.min(100, S.toughPct + Lv*st*1.5), toughBias = Math.min(0.6, Lv*st*0.012);
```

- Each level adds a bit to the number of rows, rocks, shooters and tough bricks.
- Every value has a `Math.min(max, ...)` cap, so level 100 does not make an impossible field.
- The formula is `base + (level-1) * step * weight`. One setting (`levelStep`) controls everything, and the weights decide which thing grows faster.

### 4.3 Laying out cells for each shape

`rowCells(shape, r, topY, availW, margin, bw, bh, forceN)` returns the cells of one row as `{cx, cy, w, h, up}`:

- **Rectangle / square:** how many fit (`Math.floor(availW/w)`), then centre the row (`x0 = margin + (availW - n*w)/2`).
- **Triangle:** neighbouring triangles point up and down alternately (`up: (k+r)%2===0`) and overlap by half a width, so they tile with no gaps.
- **Diamond:** every second row is shifted by half a brick (`(r%2)*bw/2`), and rows are only half a brick apart (`step = bh/2`), so they interlock like a brick wall.

`localVerts(shape, w, h, up)` then returns the corner list relative to the centre. The brick keeps `hx, hy` (its **home** position) and `cx, cy` (its current position), so sliding and descending just change `cx, cy` from the home.

### 4.4 The maze: depth-first search with a stack

```js
function makeMaze(Rr, C, open){
  const g = new Uint8Array(Rr*C).fill(1), st = [[1,1]]; g[C+1] = 0;      // 1 = wall, 0 = corridor
  const D = [[-2,0],[2,0],[0,-2],[0,2]];
  while (st.length){
    const [r,c] = st[st.length-1], nb = [];
    for (const [dr,dc] of D){ const nr = r+dr, nc = c+dc;
      if (nr>0 && nr<Rr-1 && nc>0 && nc<C-1 && g[nr*C+nc]) nb.push([nr,nc,dr,dc]); }
    if (!nb.length){ st.pop(); continue; }                         // dead end: go back
    const [nr,nc,dr,dc] = nb[rnd(nb.length)];
    g[(r+dr/2)*C+(c+dc/2)] = 0; g[nr*C+nc] = 0; st.push([nr,nc]);  // carve a corridor
  }
  ...
```

**How it works:** start with a grid that is all wall. Stand on cell (1,1). Look at the cells **two steps** away that are still wall. Pick one at random, knock down the wall between and the cell itself, move there, and repeat. When you are stuck, walk back (pop the stack) until you find a cell with an unvisited neighbour. This always produces a maze where **every corridor cell is connected** (a "perfect maze").

Why steps of 2? Cells at odd positions are corridors, cells at even positions are walls between them. A step of 2 jumps to the next corridor cell, and the cell in between is the wall to remove.

Then two tweaks for gameplay:

- The bottom row gets entrances (`for c ... g[(Rr-1)*C+c] = 0`), so the ball can enter at the bottom.
- Some extra random holes (`open` percent) make loops, otherwise a perfect maze has only one path.

The maze cells that are walls become **rocks**; corridor cells become bricks.

### 4.5 Making sure the ball is never bigger than a brick

```js
let minDim = 1e9; for (const b of G.bricks) minDim = Math.min(minDim, b.hw*2, b.hh*2);
G.ballR = G.bricks.length ? clamp(Math.min(S.ballSize, minDim/2 - 0.25), 1, S.ballSize) : S.ballSize;
```

If the player picks a ball radius of 14 and brick height of 4, the ball would be bigger than the bricks and could never fit between them. We find the smallest brick dimension and shrink the ball to fit. A message in the panel (`statusBall()`) tells the player why, so it does not look like a bug.

The same style appears elsewhere: **never silently change what the player asked for**. If you must, tell them.

### 4.6 Tough bricks and numbers that fit

- A tough brick shows its remaining hits as a number. The number must fit **inside** the brick. `inD(shape, w, h)` computes the diameter of the biggest circle inside each shape (for a triangle this uses the inscribed-circle formula). If the smallest brick is too small for the digits, `G.numbersOk` is false and **every brick takes 1 hit**, with a note in the panel.
- Toughness spreads either randomly, toughest at the top, or at the bottom, mixed with a level "bias" so later levels are tougher everywhere.
- Hits needed: `clamp(2 + Math.round(f*(S.maxHits-2)), 2, S.maxHits)`.
- Score for a brick is `10 * its max hp`, so tough bricks are worth more.

### 4.7 Moving bricks

Bricks never move themselves. **Rows** move, and every brick follows its row:

```js
b.cx = b.hx + (row ? row.off : 0); b.cy = b.hy + G.descent;
```

- `row.off` is the sideways offset, bouncing between `-range` and `+range`.
- `G.descent` is how far everything has moved down (smoothly, or in steps of one brick height).
- **Fairness rule** (`keepClear`): a sliding row stops moving when its bottom comes within N px of the bar. That keeps the bottom rows from sweeping across and killing the player by surprise.
- Descent loses the game if a brick reaches the danger line just above the bar (`lost`). After losing a life the descent resets, so one mistake does not doom the rest of the level.

**Spin:** `b.ang += b.spin*dt`. A spinning brick is drawn smaller (`sx *= .8`) so the corners do not poke into neighbours.

### 4.8 Shooters

A shooter brick has a red dot. It counts down `shootT`, then fires a bullet straight down. A cap (`maxEBullets`) limits bullets on screen, and when full it tries again soon (`b.shootT = rf(.3,1)`). A bullet that hits the bar triggers one of three penalties: freeze the bar 1.2 s, shrink the bar, or lose a life. Notice the player never gets an instant game over from one bullet unless they chose the "life" mode.

---

## 5. Part C: rewards (power-ups)

### 5.1 Data table, again

```js
const REWARDS = {
  multi2:{ic:'x2', name:'Double balls', good:1, w:10, d:'Every ball splits into 2'},
  fire  :{ic:'🔥', name:'Fireball', good:1, w:8, d:'...', timed:1},
  death :{ic:'☠', name:'Death', good:0, w:2, d:'Lose a life'}
  ...
```

- `good` colours the drop green or red.
- `w` is the weight for random choice (the same dart-throw trick as chapter 2).
- `timed` means it lasts `fxDur` seconds.
- The settings panel gets one toggle per reward **generated from this table** (`rewardItems`). Add a reward = add one row + one `case` in `applyReward`.

### 5.2 Timers in one object

`G.fx = {fire:0, long:0, longL:0, short:0, ... weapon:''}` holds every timer. Each frame:

```js
for (const k of TIMED) if (f[k] > 0){ f[k] -= dt; if (f[k] <= 0){ f[k] = 0; if (k==='long') f.longL = 0; ... } }
```

- `longL` and `shortL` are **levels** (stacking up to 3), `long` and `short` are the timers.
- Opposite effects cancel each other (`fastbar` sets `slowbar = 0`).
- `padW()` and `ballSpd()` are small functions that **combine** the settings and the effects every time they are needed:

```js
function padW(){ const f = G.fx; return clamp(S.padW*levelBar()*Math.pow(1.35,f.longL)*Math.pow(0.72,f.shortL), 24, G.W*0.85); }
```

Each long power-up multiplies the width by 1.35, each short one by 0.72, and `clamp` keeps it sane. Computing a value from its sources on demand is much safer than adding and subtracting stored numbers (which drift when something is missed).

### 5.3 Multi-ball

Double or triple balls clone each ball that is flying, rotated a bit to each side with a rotation formula (`b.vx*c - b.vy*s`, `b.vx*s + b.vy*c`). `MAXBALLS = 30` stops a runaway. A **life is lost only when all balls are gone**, and the player is told when one is lost.

---

## 6. Part D: drawing

### 6.1 The sprite cache

Painting a gradient polygon for 2000 bricks every frame is too slow. Instead:

```js
function getSprite(b){
  let sp = G.sprites.get(b.key);
  if (sp) return sp;
  ... create a small canvas, draw the polygon with a gradient once ...
  sp = {cv:c, cw, ch}; G.sprites.set(b.key, sp); return sp;
}
```

- `b.key` is a string like `rect|#ef4444|0|560x220`: the shape, colour, rock flag and size. Bricks with the same key share **one** sprite. A rainbow of rows has about one sprite per row, not one per brick.
- The sprite is created at `dpr` resolution so it stays sharp on retina screens.
- Each frame we stamp it with `drawImage`, using `setTransform` to position and rotate it.
- `G.sprites` is cleared when the canvas size changes (`sizeCanvas`).

**This is called a sprite cache or a "paint once, stamp many" pattern**, and it is the single biggest speed-up in 2D canvas games.

### 6.2 Everything else

- Numbers on bricks are drawn in a second pass, only for tough bricks, with the font set only when the size changes (`lastFs`) because changing `ctx.font` is slow.
- Trails are the last 8 positions stored in a flat array `[x0,y0,x1,y1,...]`, drawn with rising opacity.
- Screen shake offsets the **transform**, not each shape (`setTransform(dpr,0,0,dpr,dpr*SX,dpr*SY)`).
- Culling: bricks that are off-screen are skipped (`b.cy + b.R < 0 || b.cy - b.R > H`).

---

## 7. Part E: panel, settings and state

The settings panel, loading, saving and randomise work exactly as in chapter 2, with three extras:

1. **`dep` is a function here**, `dep:s => s.palette==='custom'`, so one control can depend on a condition rather than just a toggle.
2. **`t:'status'` rows** show a line of text that is computed live (`statusBall()`, `statusMaze()`...). They explain automatic adjustments (ball limited, maze forced to rectangles, field capped).
3. **`restart:R`** marks settings that need a new level.

The state machine has a fifth state, `clear` (level finished), which the overlay turns into "Next level".

---

## 8. Mistakes to avoid (quick reference)

| Mistake | Fix |
|---|---|
| Moving a fast ball once per frame | Sub-step so each move is less than the thinnest obstacle |
| `vx = -vx` on a wall hit | `vx = Math.abs(vx)` (set the sign, so double hits do not flip back) |
| Mirror bounce off the bar | Angle from where it landed, ball always leaves upward |
| Testing every brick with full polygon maths | Cheap bounding-box test first (broad phase) |
| Creating new arrays inside the collision loop | Reuse one `Float64Array` |
| Reflecting the velocity when the ball is already leaving | Only when `dot < 0` |
| Forgetting a piercing ball hits the same brick every sub-step | Remember which bricks it is already inside |
| Painting every brick every frame | Sprite cache keyed by shape, colour and size |
| Ball bigger than the bricks | Limit the ball to the smallest brick, and explain it |
| Stacked power-ups stored as add and subtract | Compute from the sources on demand |
| Letting level number scale without caps | `Math.min(max, ...)` on every scaled value |
| Silent automatic changes | A `status` line in the panel |
| An endless horizontal bounce | Force a minimum vertical speed |

---

## 9. Try it yourself (exercises)

1. **Easy:** add a reward `slow bricks` that halves the sideways speed for 10 s. Where do the table row, the timer, the effect and the `applyReward` case go?
2. **Easy:** change the bar bounce so the maximum angle is 45 degrees. Which number?
3. **Medium:** add a pentagon brick. What do you need: `localVerts`, `rowCells`, `inD`? Which of them assumes convexity?
4. **Medium:** make the ball leave a small fire trail only when `pierce` is on.
5. **Hard:** add a second "boss brick" type with 30 hits that drops 3 rewards at once. Where do you hook in: `generate`, `damage`, `maybeDrop`?
6. **Hard:** write a function that checks a level is **winnable**: every non-rock brick must be reachable by a ball (hint: flood fill on the maze grid).

---

## 10. Glossary

| Term | Meaning |
|---|---|
| **Tunnelling** | A fast object skipping through a thin one between two frames |
| **Sub-step** | Splitting one frame of motion into smaller moves |
| **Normal** | A direction pointing straight out of a surface |
| **Reflection** | Mirroring a velocity around a normal: `v - 2(v.n)n` |
| **Cross product (2D)** | `ax*by - ay*bx`: its sign says which side of a line a point is on |
| **Broad phase / narrow phase** | A cheap rough test first, then the exact test only when needed |
| **Convex** | A shape with no inward dents, so any line between two points inside stays inside |
| **Sprite cache** | Painting something once to a hidden canvas and stamping it |
| **Depth-first search** | Go as far as you can, back up when stuck (used to carve the maze) |
| **Weight (random)** | A bigger weight means a bigger chance when you pick at random |
| **Steering** | Turning a velocity toward a target at a limited speed |
| **Danger line** | The height where a descending brick ends the game |

---

## 11. Ideas for later

- A level editor: draw bricks by clicking, export as JSON, load with `generate()` skipped.
- Save the settings of a fun random run as a code to share (the settings object as base64).
- Make it an installable app (see the PWA page).
