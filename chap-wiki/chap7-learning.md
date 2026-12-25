[[_TOC_]]

# Chapter 7: Lucky Cat Rooftop Run (a 3D endless runner built with Three.js)

> **Who this is for:** a junior developer who knows basic HTML, CSS and JavaScript and wants to understand *why* this game is built the way it is.
> **How to read it:** each section starts with the idea in plain words, then shows the real code, then lists the mistakes I would expect you to make.
> **Status:** built and delivered. One file, about 560 KB. About 510 KB of that is the **Three.js** library (version r160) pasted in. The game itself is about 43 KB.
> **Prerequisite:** [Chapter 3](chap3-learning) (time in seconds, capping `dt`) and [Chapter 4](chap4-learning) (coyote time, jump buffer, lazy level generation). This chapter re-uses all three ideas in 3D.
> **A note on the code in this page:** the delivered file is minified (names like `Fx`, `Cx`). To make this readable, I renamed variables in the snippets. The logic is unchanged.

---

## 1. The big picture

### 1.1 What we built

A chubby lucky cat (maneki-neko) runs forever over a row of ancient roofs. You switch between **three lanes**, jump over blocks and walls, slide under gates, and avoid gaps in the roof. You collect coins. The longer you run, the faster it gets.

| Item | Detail |
|---|---|
| Page | `chapter7.html`, one file |
| 3D engine | Three.js r160 bundled inline (no network needed) |
| Lanes | 3 lanes at x = -2.2, 0, +2.2 |
| Track | Built in **chunks** of 10 units, created ahead and deleted behind |
| Hazards | Block (jump), wall (taller), gate (slide), gap in the roof (jump) |
| Pick-ups | Coins (instanced mesh), +500 bonus every 50 coins |
| Look | Lots of settings: cat fur/collar/eyes, Chinese or Japanese roofs, weather, camera, quality |
| Save | Settings (`ch7.set.v3`) and best score (`ch7.best.v1`) in `localStorage` |
| Test hook | `window.__lc` exposes state for automated tests |

### 1.2 Why these choices

| Decision | Why | What you give up |
|---|---|---|
| **Lane-based movement** | Easy to learn, easy to generate fair obstacles, works with swipe and 4 buttons | Less freedom than free movement |
| **Chunked track** | Endless track with almost no memory. Create the next chunk just before it appears | Must delete old chunks, or memory grows |
| **Distance-based speed curve** (smooth, saturating) | Starts friendly, never goes infinitely fast | Needs tuning numbers |
| **Instanced coins** | 400 coins drawn in 2 draw calls instead of 400 | Must update a matrix per coin each frame |
| **Procedural geometry** (made in code) | No model files, tiny, easy to recolour | Takes more code than loading a model |
| **Simple box collision** | Fast, predictable, fair | Not pixel-perfect |
| **Quality presets** (`low/medium/high`) | Phones are weaker than desktops | A few numbers to maintain |
| **`window.__lc` test hook** | I can step the game in a test with no real time passing | A global in production (harmless) |

---

## 2. How the pieces fit

::: mermaid
flowchart TD
  I[Keyboard / swipe / buttons] --> A[act: L R J S]
  A --> P[O: player state]
  R[requestAnimationFrame loop] --> D[dt capped at 0.05s]
  D --> U{state?}
  U -- running --> RUN[run: speed, lanes, jump, slide, collisions]
  U -- dying --> DIE[death animation]
  RUN --> CH[il: ensure chunks ahead, delete behind]
  CH --> GEN[Cx chunk builder uses Ax pattern generator]
  RUN --> COL[coins + obstacles lists]
  RUN --> CAM[camera follow]
  CAM --> DRAW[renderer.render scene, camera]
:::

The structure follows Chapter 3: **one loop, one state machine, one `dt`**. The state is a string:

`ready → running → dying → over` (and `paused` ↔ `running`)

Each state decides what `lf(dt)` does. That is the whole control flow of the game.

---

## 3. The scene: Three.js in 60 seconds

Three.js needs five things to show something:

| Thing | What it is | Here |
|---|---|---|
| **Scene** | Container of everything | `Oe = new Scene()` with a fog |
| **Camera** | The viewpoint | `Ce = new PerspectiveCamera(62, aspect, 0.1, 420)` |
| **Renderer** | Draws scene+camera into a canvas | `new WebGLRenderer({antialias, alpha})` |
| **Meshes** | Geometry (shape) + material (look) | roofs, cat, coins, trees |
| **Lights** | So materials with lighting are visible | one hemisphere light + one directional light |

Each frame: `renderer.render(scene, camera)`. That single call draws everything.

```js
Oe.fog = new Fog(skyColour, 30, 125);   // far things fade into the sky colour
```

**Fog does two jobs:** it looks nice and it hides the place where we stop creating track ahead. The track chunks are only built up to `fog distance + 25`, so you never see them pop into existence.

### 3.1 Quality presets and resizing

```js
const Q = {
  low:    {pr:1,   aa:false, fog:85,  petals:90,  segs:30, treeMul:.5, pagoda:false},
  medium: {pr:1.5, aa:true,  fog:125, petals:220, segs:52, treeMul:1,  pagoda:true},
  high:   {pr:2,   aa:true,  fog:165, petals:420, segs:80, treeMul:1,  pagoda:true}
};
```

- `pr` = max pixel ratio. Phones have a ratio of 3; drawing at 3x costs 9x the pixels. We cap it.
- `aa` = antialiasing. `fog` = view distance. `petals` = weather particle count.

`resize()` runs from a `ResizeObserver` on the stage element, sets the renderer size and updates the camera aspect. **Never forget `camera.updateProjectionMatrix()` after changing the aspect**, or the picture looks stretched.

Changing quality in the settings rebuilds the renderer (`dispose()` the old one first to free GPU memory).

### 3.2 Procedural meshes and a mesh cache

Roof pieces, pagodas, trees and lanterns are built in code from basic shapes: boxes, cones, cylinders. The helper `mt(group, geometry, material, x, y, z, sx, sy, sz)` makes a mesh, positions and scales it, and adds it to a group. Geometries and materials are **cached in objects** (`Bc`, `zc`, `Vc`), so a thousand roof chunks share a few geometries.

Why cache? Creating geometry is slow and uses GPU memory. Reusing one geometry for many meshes is nearly free. A beginner's mistake is to call `new BoxGeometry` in a loop.

Textures (the soft cloud, coin glow, petals) are drawn with a 2D canvas and used as a texture (`el("#fff", true)` makes a small canvas and returns a texture).

---

## 4. The track: chunks, gaps and the pattern generator

### 4.1 Chunks

The track is cut into **chunks** of `Qn = 10` units length. Chunk number `i` sits at `z = -i * 10` (the cat runs toward negative z).

```js
var Qn = 10, tf = 5;                 // chunk length, and a shortened length when there is a gap
function il(playerZ) {               // ensureChunks
  const ahead = Q[nt.quality].fog + 25;
  for (; nextChunk * Qn < -playerZ + ahead; ) buildChunk(nextChunk++);
  const behind = Math.floor(-playerZ / Qn) - 3;
  for (const [n, s] of chunks) if (n < behind) { root.remove(s.g); chunks.delete(n); }
  obstacles = obstacles.filter(o => o.z < playerZ + 16);
  coins     = coins.filter(c => c.z < playerZ + 16);
}
```

Plain words, every frame:

1. **Build ahead:** while the next chunk starts within `fog + 25` units of the player, build it.
2. **Delete behind:** chunks 3 behind the player are removed.
3. **Trim lists:** obstacles and coins behind the cat are forgotten.

This is the same "generate lazily" idea as Chapter 4, in a 3D tunnel.

`chunks` is a `Map` from index to `{g (the Three group), gap, swirls, st (style)}`.

### 4.2 Gaps in the roof

If the pattern generator says "this chunk has a gap", the roof piece is **shorter** (`tf = 5` instead of 10). The rest is empty space. You must jump over it.

How does the game know if the cat is over a roof or over a gap?

```js
function roofAt(z) {                 // Pu
  const idx = Math.floor(-z / Qn), c = chunks.get(idx);
  return c && c.gap ? (-z - idx * Qn) < tf : true;
}
const overRoof = z => roofAt(z + 0.35) || roofAt(z - 0.35);
```

- Find the chunk under `z`.
- If it is a gap chunk, the roof only exists in its first 5 units.
- `overRoof` checks the cat's front and back (±0.35). If either foot touches roof, we're safe. That's a **generous** rule: it feels fair when you land on the edge.

### 4.3 The pattern generator (`Ax`)

Each chunk calls `Ax(index)`, which returns `{gap, obs[], coins[]}`: what to place in this chunk.

```js
const e = Math.min(1, index / 70) * diffMul[nt.diff];   // difficulty ramp 0..1 (times a diff multiplier)
if (index < 3) return (coins only);                      // the first 3 chunks are safe
const table = [
  ["coins", 3], ["snake", 2], ["block", 3], ["blocks2", 1 + 2*e],
  ["wall", 2], ["gate", 1.6 + e], ["slalom", e * 2.4], ["wallgate", e * 1.6]
];
if (!lastWasGap) table.push(["gap", 2.6 + e]);
const kind = weightedPick(table);
```

This is a **weighted random table** (see Chapter 3). A few things make it fair:

| Trick | Why |
|---|---|
| `e` ramps from 0 to 1 over 70 chunks | Hard patterns (`slalom`, `wallgate`) have weight `e * something`, so they don't appear at all at the start |
| `lastWasGap` (`Ys`) flag | Two gaps in a row would be impossible. No gap right after a gap |
| Always one **free lane** `a` | Most patterns leave a safe lane; `blocks2` blocks two lanes but leaves `a` |
| Obstacles at fixed offsets within the chunk (`6.2`, `4.4`, `7.8`...) | Spacing is designed, not random, so you always have reaction time |
| Coins are placed along the *safe* path | Coins teach the player where to go |

The `weightedPick` function:

```js
function nf(list) {
  let total = list.reduce((n, s) => n + s[1], 0), r = Math.random() * total;
  for (const [value, weight] of list) { r -= weight; if (r <= 0) return value; }
  return list[0][0];
}
```

Pick a random number up to the total weight, subtract weights until you go below zero. The item you stopped on is the winner.

### 4.4 Building a chunk (`Cx`)

For each chunk:

1. Choose the roof **style** (Chinese `cn` or Japanese `jp`, alternating every 14 chunks in "mix" mode).
2. Ask `Ax` for the pattern.
3. Build the roof: top, underside, two ridges, end caps, a wall below.
4. For every obstacle in the pattern: build its mesh, place it at its lane x and offset z, and **also push a plain record** `{type, x, z}` into the global `obstacles` list.
5. For every coin: push `{x, y, z, ph, st, t}` into the `coins` list (no mesh yet).
6. Add decoration: lanterns, trees (random), a distant pagoda (30%), clouds (55%).

**Important pattern:** the **collision data** (`obstacles`, `coins`) are plain objects with numbers. The **visual** (meshes) is separate. Collision never touches Three.js. This makes testing easy and the loop fast.

---

## 5. The player

### 5.1 State

```js
const O = { x, y, vy, z, lane, ground, slide, coyote, jbuf, sbuf, dist, speed, coins, bonus, t, squash, run, cx };
```

| Field | Meaning |
|---|---|
| `x`, `y`, `z` | World position. `z` goes more negative as we run |
| `lane` | Target lane 0, 1, 2 |
| `vy`, `ground` | Vertical velocity; on the roof or not |
| `slide` | Seconds of slide left |
| `coyote`, `jbuf`, `sbuf` | Timers: coyote time, jump buffer, slide buffer |
| `dist`, `speed`, `coins`, `bonus` | Score ingredients |
| `squash` | Landing squash animation timer |
| `cx` | Smoothed camera x |

Score is `floor(dist) + coins*10 + bonus`.

### 5.2 Speed curve

```js
const start = { chill:[11,24,2000], normal:[14,32,1800], fast:[18,38,1500] }[nt.start];
O.speed = start[0] + (start[1] - start[0]) * (1 - Math.exp(-O.dist / start[2]));
const eff = O.speed * Math.min(1, 0.35 + O.t / 1);    // ease in during the first second
O.z -= eff * dt; O.dist += eff * dt;
```

- `1 - exp(-d/k)` goes from 0 smoothly up to 1 and never beyond. So speed climbs from `11` toward `24` m/s and *flattens*. A straight line would eventually be unplayable.
- The `0.35 + t` ease: at the start of a run the cat accelerates over 1 second instead of jumping to full speed.

### 5.3 Lane change

```js
O.x += (laneX[O.lane] - O.x) * Math.min(1, dt * 15);
```

`lane` jumps instantly (it's data); `x` **chases** it. This is *exponential smoothing*: each frame move 15*dt of the remaining distance. Fast but not instant, and framerate-safe because of `dt`. The cat's body also leans using `(laneX - x) * 0.14` as a tilt.

### 5.4 Input: buffers

```js
function act(kind) {
  if (state !== "running") return;
  if (kind === "L" && O.lane > 0) O.lane--;
  else if (kind === "R" && O.lane < 2) O.lane++;
  else if (kind === "J") O.jbuf = 0.14;
  else if (kind === "S") O.sbuf = 0.18;
}
```

Left/right are applied at once. Jump and slide just **set a timer**. The physics step then does:

```js
O.jbuf -= dt; O.sbuf -= dt; O.coyote -= dt;
if (O.ground) O.coyote = 0.09;                      // refresh while standing
if (O.jbuf > 0 && (O.ground || O.coyote > 0)) { jump }
```

- **Jump buffer (0.14 s):** press jump slightly before landing and the jump still happens when you land.
- **Coyote time (0.09 s):** you can still jump for 90 ms after running off an edge.
- **Slide buffer:** pressing slide in the air does a fast-fall (`vy = min(vy, -20)`) so you land and slide sooner.

These tiny timers are what make a runner feel *fair*. (Same idea as Chapter 4.)

### 5.5 Jump physics

```js
O.vy -= (GRAV / (j*j)) * dt;     // j = jump setting multiplier (short .8, normal 1, long 1.3, huge 1.7)
O.y  += O.vy * dt;
// jump start speed: vy = 12 / j
```

Both gravity and launch speed are scaled so the "jump" setting changes how *long* the jump is (hang time) while the height stays comparable. With launch speed `v` and gravity `g`, hang time is `2v/g`, so dividing `v` by `j` and `g` by `j²` multiplies hang time by `j`. A nice use of school physics.

Landing logic is subtle:

```js
if (overRoof && O.y <= 0) {
  if (prevY >= -0.001 || O.y > -0.45) { land: y=0, vy=0, ground=true, squash=.22 }
  else { die("fall") }       // you went below the roof edge sideways
} else if (O.y < -11) die("fall")
```

If the cat is above the roof and crosses `y = 0` from above → land. If the cat was already **below** the roof level (it dropped through a gap and reached the next roof's side) → that's a fall, not a landing.

When on the ground but there is no roof under the feet (ran off an edge), `ground` turns false and gravity starts, with coyote time still allowing a jump.

### 5.6 Collisions

```js
const feet = O.y, head = O.y + (O.slide > 0 ? 1.0 : 2.0);
for (const o of obstacles) {
  const dz = Math.abs(o.z - O.z);
  if (dz > 1.7) continue;                               // cheap reject
  if (o.type === "gate") {
    if (dz < 0.6 && feet < 3.1 && head > 1.6) die("hit");   // overhead bar
  } else if (dz < 0.95 && Math.abs(o.x - O.x) < 1 && feet < (o.type === "wall" ? 3.6 : 1.3) - 0.05) die("hit");
}
```

Everything is **axis-aligned box tests with numbers**:

- Same depth (`dz`), same lane (`|dx| < 1`), and feet lower than the obstacle top → hit.
- Block top 1.3; wall top 3.6 (so you need a bigger jump, or to dodge).
- Gate: a bar across the whole track (x ignored). It occupies heights 1.6 to 3.1. Standing (head 2.0) hits it; sliding (head 1.0) passes under; jumping (feet ≥ 3.1) passes over.

The `- 0.05` is a small mercy: clipping the very top by a hair is forgiven.

### 5.7 Coins

```js
for (const c of coins)
  if (c.st === 0 && |c.z - O.z| < .95 && |c.x - O.x| < 1.1 && |c.y - centreY| < 1) { c.st = 1; c.t = 0; O.coins++; ... }
```

A collected coin gets `st = 1` and flies up while shrinking for 0.45 s, then is removed. Every 50th coin gives +500 and a "福 +500!" popup.

**Instancing:** all coins draw as two `InstancedMesh` objects (a disc and a ring), capacity 420. Each frame we write one 4x4 matrix per coin (position, spin, scale) and set `needsUpdate`. Two draw calls total instead of hundreds.

---

## 6. Dying, camera, effects

### 6.1 Death

`die(kind)` stores a snapshot (`rf`: where, what was near) for tests, switches `state` to `"dying"` and sets a timer. Two kinds:

- `"fall"`: the cat falls with gravity, camera stops following, ends when `y < -13` or after 1.6 s.
- `"hit"` (bonk): small hop back, spin, then end after 1.15 s.

After the timer, `gameOver()` compares the score with the saved best and writes `localStorage` if beaten, then shows the end overlay.

### 6.2 Camera

The camera is a **chase camera**. Position and look-target are blended from an "intro orbit" position (while on the title screen) to a "chase" position (while running) using `lerpVectors(a, b, easedT)`. `easedT` comes from `Gs`, which moves 0→1 at 1.6 per second, passed through `smoothstep = t*t*(3-2t)`.

Details:

- Camera presets (`chase`, `high`, `low`, `sway`) are just different offset numbers.
- On narrow phone screens (`aspect < 1.3`) the camera pulls back so the three lanes still fit (`s` factor).
- Camera shake on a hit: add random offset that decays with `Oa`.
- FOV widens slightly with speed (`fovfx`): a cheap, great way to feel speed.
- Camera x follows the cat only at 55%, so the world doesn't whip side to side.

### 6.3 Weather and sky

Petals/snow are a `Points` cloud. Each frame, each particle moves down and sideways (sin wobble). When it falls below the camera it **wraps** back above: `y += 26`. Same for x and z, so a few hundred particles fill an infinite world. "Auto" weather picks snow or petals from the chosen time of day.

### 6.4 Cat animation without a rig

The cat is a hierarchy of groups (root → face → pose → legs/arms/tail/head). Animation = setting rotations from `sin` of time:

```js
const r = O.run * (7 + O.speed * 0.28);          // run-cycle phase grows faster at higher speed
legs[0].rotation.x =  Math.sin(r);
legs[1].rotation.x = -Math.sin(r);
pose.position.y = Math.abs(Math.sin(r)) * .14;   // bounce
```

Squash and stretch: `pose.scale.set(1/√h, h, 1/√h)` keeps volume constant when height `h` changes. That is why landing looks bouncy and not "cheap".

The blob shadow (`Fa`) is a flat circle under the cat that shrinks as the cat goes higher and hides when there's no roof.

---

## 7. Input on phones

Four buttons (◀ ▶ ⤓ ⤒) call `act()`. Swipe gestures on the stage call the same function. Touch controls show automatically on touch devices (`touch: "auto"`). A key point: **all inputs go through `act()`**, so keyboard, swipe, buttons and tests behave the same.

Keyboard code ignores keys when focus is in a form field, uses `preventDefault` for Space/arrows only while the game is active, and Enter or Space starts a run from the title and game-over screens (unless a button has focus, to avoid double triggering).

---

## 8. Settings, audio, saving

- `DEFAULTS` (`zu`) lists about 30 options. `SCHEMA` (`G_`) describes the panel as groups with `{k, t:"sel"|"tog"|"range", label, opts}` entries.
- Loading: `Object.assign(settings, JSON.parse(localStorage...))` in a `try`. Version in the key (`.v3`) so a change in options does not break old saves.
- The cat's appearance options (fur, collar, eyes, paw, head) rebuild the cat when changed.
- Audio is made with Web Audio: little tone functions for coin, jump, slide, bonk and a simple **step-sequencer** for background music (a pattern table, a scheduler that looks ahead by a short time). A "volume" setting multiplies everything. Audio only starts after a user gesture (a browser rule).

---

## 9. Common mistakes

| Mistake | What goes wrong | Where we avoid it |
|---|---|---|
| Creating new geometry per object | Slow, GPU memory leak | Caches (3.2) |
| Not deleting old chunks | Memory grows until the tab dies | `il()` deletes behind (4.1) |
| Collision reading Three.js objects | Slow and coupled to graphics | Plain `obstacles`/`coins` records (4.4) |
| Uncapped `dt` | Tab switch then teleport through walls | `dt` capped at 0.05 |
| Building ahead only to a fixed small distance | Chunks pop in sight | Build to `fog + 25` |
| Two gaps in a row | Impossible jump | `lastWasGap` flag |
| Jump only on the exact frame of press | Misses feel unfair | Jump buffer + coyote time |
| Forgetting `dispose()` on renderer rebuild | GPU leak when changing quality | `dn.dispose()` first |
| Pixel ratio uncapped on phones | 9x pixels, slow, hot phone | `pr` cap per preset |
| Starting audio without a gesture | Silent on iOS | Created lazily on first sound after a tap/key |

---

## 10. Exercises

1. **Easy:** Change `nr = [-2.2, 0, 2.2]` to wider lanes. What else must you change for the camera to look right?
2. **Easy:** Change the coin bonus from every 50 to every 20.
3. **Medium:** Add a fourth lane. List every place that assumes 3 lanes (hint: `lane < 2`, the pattern generator, `[0,1,2]`).
4. **Medium:** Add a new pattern `"double"`: two blocks in lane `a`, spaced 3 units apart. Add it to the weighted table.
5. **Medium:** Make speed ramp by time instead of distance. What changes about fairness?
6. **Hard:** Add a magnet power-up that pulls coins within 4 units toward the cat.
7. **Hard:** Make the pattern generator guarantee that after a `wallgate` there is at least one safe chunk.

---

## 11. Glossary

| Term | Meaning |
|---|---|
| **Three.js** | A JavaScript library that wraps WebGL for 3D |
| **Mesh** | Geometry + material; something you can draw |
| **Scene graph** | Tree of objects; moving a parent moves children |
| **Instancing** | Drawing many copies of one mesh in one GPU call |
| **Fog** | Colour blend with distance |
| **Chase camera** | Camera that follows behind the player |
| **Lerp** | `a + (b - a) * t` |
| **Smoothstep** | `t*t*(3-2t)`, an ease-in-out curve |
| **Coyote time** | Short grace period to still jump after leaving a ledge |
| **Jump buffer** | Remember an early jump press for a moment |
| **Draw call** | One command to the GPU to draw something; fewer is faster |
| **FOV** | Field of view of the camera |

---

## 12. Ideas for later

- Power-ups: magnet, shield, double coins.
- Daily seed so everyone gets the same track (use a seeded random number generator).
- Online leaderboard (see Chapter 1 for the backend pattern).
- Character shop using the collected coins.
