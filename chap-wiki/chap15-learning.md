[[_TOC_]]

# Chapter 15: Chicken Cross Road (an endless lane-runner: generated world, time-based hazards, a rival AI, unlockable chickens and an installable app)

> **Who this is for:** a junior developer who knows basic HTML, CSS and JavaScript and wants to understand *why* this game is built the way it is.
> **How to read it:** each section starts with the idea in plain words, then shows the real code from `projects/ch15/parts/*.js`, then lists the mistakes I would expect you to make.
> **Status:** built and delivered; later turned into an installable app (PWA). The user reported it works well on iPhone. The "unlock all chickens for 99p" idea was discussed but **not built**.
> **Prerequisite:** [Chapter 14](chap14-learning) (the kit), [Chapter 13](chap13-learning) (canvas, `dt` loop), [Chapter 12](chap12-learning) (seeded random, the AI idea).
> **Note:** the code is split into 4 source parts (`a_head`, `b_art`, `c_logic`, `d_draw`) and joined by `build.py` in name order. Inspired by the classic cross-the-road arcade genre; all chicken, car, art and sound code is original.

---

## 1. The big picture

### 1.1 What we built

An endless game: a chicken hops forward one tile at a time across grass, roads, rivers and railways. Cars and trains kill you, rivers need logs, trees block you, and a **fox creeps up from behind** so you can't stand still. You collect corn (score + unlocks), power-ups (shield, magnet, extra heart) and race a **rival chicken**.

| Item | Detail |
|---|---|
| World | Infinite, generated row by row from a **seed** (`mulberry32`). Grass → road/river/rail → grass... |
| Camera | Follows your furthest row; the fox pushes the camera up so you must keep moving |
| Hazards | Cars, vans, trucks (speeds grow with distance), logs on rivers (stay on them), trains with warning bell, the fox |
| Pickups | Corn (5 pts, gold = 25), shield, magnet (10 s), heart |
| Rival | Another chicken (appears at row 12). Same rules, a simple brain. Compare scores at the end |
| Lives | 1 to 9 (setting), 3 by default; brief invincibility after respawn |
| Daily road | Everyone gets the same world on the same date (seed from the UTC date) |
| Unlocks | 8 chickens; the first 3 free; others at 25, 60, 120, 250, 500 total corn; a Settings tick "Unlock all chickens" (preview) |
| Day/night | A smooth darkness cycle with headlights |
| Controls | Arrows / WASD / Space; on phone swipe or tap to hop forward; `P` pause |
| Settings | All in one schema → panel + saved data (sound, lives, speed, fox, rival, rivers, rails, night) |
| App | Installable (manifest + icons + offline service worker). iOS: Share → Add to Home Screen |
| Save | `kevinhyhau.ch15.v1`: best, daily best, total corn, chosen skin, settings |

### 1.2 Why these choices

| Decision | Why | What you give up |
|---|---|---|
| **Lanes generated on demand from a seed** | Endless world with no storage; the **daily road** and "replay this seed" are free | Never call `Math.random()` inside `gen` or you break determinism |
| **Hazards are pure functions of time** | `carX(lane, car, t)` can be computed for *any* t. Off-screen lanes need no updating; the rival AI and a bot can ask "where will the car be in 0.3 s?" | Slightly more maths than "x += speed" |
| **Fixed tile grid, hop animation 0.11 s** | Crisp, simple collision on tiles; classic feel | Not free movement |
| **Everything painted into sprites once** (`KIT.cache`) | Each frame is hundreds of `drawImage`, not thousands of path operations | Memory for sprites |
| **Rival uses the exact same `hopC`/`killC` functions as the player** | One rule set. No special cases, no cheating AI | The AI needs a `hazard()` lookahead |
| **Build on the kit** | Theme, store, settings panel, overlays, loop, canvas, sounds were already done | See Chapter 14 section 2 |

---

## 2. How the pieces fit

::: mermaid
flowchart TD
  SEED[seed] --> RND[rng.mulberry]
  RND --> GEN[gen row: type, cars, logs, trees, food]
  GEN --> LANES[(s.lanes)]
  INPUT[keys / swipe / tap] --> HOP[hop dir -> hopC]
  AI[aiThink rival] --> HOPC[hopC same function]
  HOP & HOPC --> HOPST[c.hop animation 0.11s]
  HOPST --> LAND[landC: river check, eat corn, power-up]
  LOOP[KIT.loop update dt] --> UPC[updC: collisions with carX / trainHit / supportAt]
  UPC --> KILL[killC: shield, lives, game over]
  LOOP --> CAM[camera + fox creep]
  LOOP --> DRAW[draw: lanes sprites, cars, chickens, night]
  LANES --> UPC & DRAW & AI
:::

---

## 3. Setting up the file

### 3.1 The head: state, settings, constants

```js
const { $, store, ui, canvas, loop, sfx, settings, rng, input } = KIT;
const S = store('kevinhyhau.ch15.v1', { dark: true, sound: true, diff: 'normal', creep: true, rival: true, lives: 3, rivers: true, rails: true, night: true,
                                         skin: 'classic', totalCorn: 0, unlockAll: false, best: 0, daily: { d: '', v: 0 } }), st = S.st;
const TS = 60, COLS = 9, W = COLS * TS, H = 720, ROWS = H / TS;      // tile size 60 px; 9 columns -> 540 wide, 12 rows -> 720 tall
const C = canvas($('cv'), W, H), ctx = C.ctx;                        // fixed 540x720 logical canvas, sharp on retina
const DIFF = { easy: .78, normal: 1, hard: 1.3 };                    // traffic speed multiplier
const LEN  = { car: 1.4, van: 1.75, truck: 2.7 };                    // vehicle length in tiles
```

- **All world sizes are in tiles** (`COLS`, `LEN`), converted to pixels only in `draw` (`* TS`). Game logic never sees pixels.
- `settings([...schema...], st, $('panel'), onChange)` builds the Settings panel, the saved values and the **Randomise** button from one list (kit module `60_settings`). `noRandom: true` on "Unlock all" keeps Randomise from flipping it. The schema also **clamps and validates** the saved values on load (a bad saved `lives: 99` becomes 9).
- Settings are stored in the same object as the progress (`st`), so one `S.save()` writes everything.

### 3.2 Sprites: draw once, stamp many times

```js
const spr = {};
const sprite = (key, w, h, fn) => spr[key] || (spr[key] = KIT.cache(w * 2, h * 2, g => { g.scale(2, 2); fn(g, w, h); }));
const blit   = (img, x, y, w, h) => ctx.drawImage(img, x, y, w, h);
```

`sprite('car|van#e74c3c', w, h, painter)` paints the picture the first time it's asked for and returns the cached canvas afterwards. It is painted at **2x size** and drawn smaller, so it stays sharp on retina screens. Every car colour/kind combination is created lazily, so only what you meet gets painted.

Even the "random" speckles on the grass use a **seeded** generator: `rng.fromString('grass' + v)`, so the grass looks the same every run and every row (no flicker, no per-frame randomness).

---

## 4. The world

### 4.1 Lanes from a seed

```js
function newWorld(seed, daily) {
  s = { seed, daily: !!daily, rnd: rng.mulberry(seed), lanes: [], state: 'title', t: 0, cam: 0, p: mk(1, 4), v: null, moved: false, parts: [], pops: [], shake: 0, ... };
  s.p.lives = st.lives; ensure(30);
}
function ensure(n) { while (s.lanes.length <= n) s.lanes.push(gen(s.lanes.length)); }     // make rows up to n
const laneAt = r => { ensure(r + 2); return s.lanes[Math.max(0, r)]; };                    // ANY access generates what's missing
```

`s` is the whole game state. The key trick: **`laneAt(r)` always works**, creating rows as needed, always in order (row 31 only exists after row 30), so the same seed always gives the same world. If the code asked for rows in a different order each time, the random numbers would be consumed in a different order and the world would differ.

> **Mistake to avoid:** generating lanes in `draw` using `Math.random()`. The world would change every time you looked at it.

### 4.2 Choosing the next lane type

```js
function nextType(prevType, r, R) {
  if (prevType !== 'grass') return 'grass';              // after a road/river/rail there is ALWAYS a grass strip
  const x = R(), wRiver = st.rivers && r >= 25 ? .26 : 0, wRail = st.rails && r >= 35 ? .2 : 0;
  return x < wRiver ? 'river' : x < wRiver + wRail ? 'rail' : 'road';      // weighted pick, features unlock with distance
}
const segLen = (type, r, R) => type === 'grass' ? 1 + floor(R()*3) : type === 'road' ? 3 + floor(R()*(r>100 ? 4 : 3)) : ...
```

Lanes come in **runs** (several roads in a row; `prev.run < prev.tgt` means "keep going with the same type"). Rivers appear only from row 25 and trains from row 35, so the early game teaches roads first. Run lengths grow after row 100. This is difficulty by *content*, not just by speed.

### 4.3 Guaranteeing the level can be finished (the best idea in this chapter)

Trees on grass could, by bad luck, form a wall. The generator prevents it:

```js
const pr = prev.reach;                       // which columns are reachable on the previous row
const reachOf = o => {                       // o = this row's obstacle columns
  const nx = new Set();
  pr.forEach(c => { if (!o.includes(c)) nx.add(c); });        // you can step straight up where there is no tree
  for (let ch = true; ch;) { ch = false;                      // then spread sideways until nothing new is found (flood fill)
    [...nx].forEach(c => [c-1, c+1].forEach(m => { if (m>=0 && m<COLS && !o.includes(m) && !nx.has(m)) { nx.add(m); ch = true; } })); }
  return nx; };
let reach = reachOf(obs); const minR = r < 60 ? 3 : 2;
while (reach.size < minR && obs.length) { obs.pop(); reach = reachOf(obs); }   // too blocked? remove trees until at least 2-3 columns are open
```

Each lane remembers `reach`, the set of columns you can stand on when you finish crossing it. The next grass row only counts a column as reachable if you could step up into it from a reachable column of the previous row and then move sideways freely. If the obstacles shrink reachability below a minimum, the generator removes trees one by one. Roads, rivers and rails reset `reach` to all columns (`ALL`), because you cross them in any column. Coins (`food`) and power-ups (`pw`) are only placed on a column from `reach` too, so nothing is ever placed where it can't be collected.

This is a **flood fill** ("which squares can I get to?"). It turns "random but maybe impossible" into "random but always fair".

### 4.4 Cars, logs, trains: functions of time

```js
function carX(lane, car, t) {
  const v = car.x0 + 3 + lane.dir * lane.speed * DIFF[st.diff] * t;
  return (((v % lane.L) + lane.L) % lane.L) - 3;                 // wrap around a loop of length L
}
```

A lane is a **loop of length `L`** with cars placed on it (`x0`). Position at time `t` is start + direction × speed × time, wrapped with modulo. Notes:

- `((v % L) + L) % L` is the correct "positive modulo". In JavaScript `-1 % 5 === -1`, which would break leftward cars.
- `L = max(COLS + 6, n*(maxLen + 2.9))` guarantees the loop is longer than the screen and that cars have ≥ 2.9 tiles between them, so there is always a gap you can fit through.
- Speed: `min(5.6, (1.05 + R()*1.35) * (1 + min(r,140)/80))`: faster with distance, capped so it stays humanly possible. Easy/Hard scale it by `DIFF`.
- Logs on rivers work the same (`logX`) but you *ride* them: in `updC`, `c.dx += lane.dir * lane.speed * dt` moves the chicken sideways with the log. `supportAt(lane, cx, t)` returns the log under you, or `null` = you drown. A small margin (`+.1`) makes it slightly forgiving.
- Trains (`trainState`) run on a cycle of period `T`: **warn** during the last 1.7 s before it arrives (bell + flashing lights), then **active** while it crosses (14 tiles long, speed 13 tiles/s). `trainHit` checks the interval.

Because everything is a function of `t`, the game never needs to "update every car". Only `s.t` advances.

### 4.5 `hazard(col, row, t0, t1)`: asking the future

```js
function hazard(col, row, t0, t1) {
  const l = laneAt(row);
  if (l.type === 'road')  { for (let t = t0; t <= t1; t += .05) for (const car of l.cars) { const x = carX(l, car, t);
                              if (col + .84 > x + .05 && col + .16 < x + LEN[car.kind] - .05) return true; } return false; }
  if (l.type === 'rail')  { for (let t = t0; t <= t1 + 1.2; t += .1) { const ts = trainState(l, t); if (ts.active || ts.warn) return true; } return false; }
  if (l.type === 'river') return !supportAt(l, col + .5, t0 + .12);
  return false;
}
```

"Would a chicken landing on this tile between `t0` and `t1` be in danger?" It samples the future every 0.05 s. It is used by the **rival AI** and by automated tests (the exported `hitsIn`). This is only possible because hazards are functions of time. 

The hitboxes are slightly generous to the player: the chicken is treated as ±0.27 tiles wide, and vehicles are shrunk by 0.05 on each end. Players feel unfair deaths far more than unfair survivals.

---

## 5. The chicken

### 5.1 State

```js
const mk = (row, col, rival) => ({ row, col, dx: 0, hop: null, q: null, face: 1, sq: 0, maxRow: row, bonus: 0, corn: 0,
                                    dead: false, hit: false, why: '', deadT: 0, rival: !!rival, think: .5, respawn: 0,
                                    lives: 1, inv: 0, shield: false, magnet: 0, skin: 'classic' });
```

The player and the rival are the *same kind of object*. `col` is an integer tile; `dx` is a fractional drift (when carried by a log); `hop` is the current jump `{t, fc, fr, tc, tr}` (from/to column/row, `t` 0..1); `q` is a **queued input**.

### 5.2 Hopping: `hopC`

```js
function hopC(c, dir) {
  if (c.dead) return false;
  if (c.hop) { if (!c.rival) c.q = dir; return false; }          // already hopping: remember ONE queued move (player only)
  const fcol = c.col + c.dx, base = Math.round(fcol);
  let col = base, row = c.row;
  if (dir === 0) col--; else if (dir === 2) col++; else if (dir === 1) row++; else row--;
  if (col < 0 || col >= COLS || row < Math.floor(s.cam) || row < 0) return false;      // walls, and you can't hop back off the bottom of the screen
  if (blocked(col, row)) { /* bump sound, small shake */ return false; }                  // tree/rock
  c.hop = { t: 0, fc: fcol, fr: c.row, tc: col, tr: row };
  ...
}
```

Design points:

- **Input buffering (`c.q`)**: if you press a key while a hop is in progress, it's remembered and executed on landing (`landC` → `hopC(c, d)`). Without it, quick tapping feels like the game is ignoring you. Only one move is buffered, so you can't pile up 20 hops.
- `Math.round(fcol)`: a chicken riding a log has a fractional column; hopping sideways rounds to the nearest tile.
- The hop is animated in `updC`: `c.hop.t += dt / .11` and `rowfOf/colfOf` use `lerp(from, to, t)` for the drawn position. Landing runs `landC`.

### 5.3 Landing: what happens when you arrive

`landC` records the new best row (`maxRow`), calls `ensure` to generate ahead, then checks: landed on a river without a log → `killC('Splash!')`; grass → eat corn if there's some on this tile, pick up the power-up. Then it runs the queued move.

### 5.4 Collisions: `updC`

While not hopping, and also *during* a hop, the code checks the lane under the chicken (`lr = hop.t > .5 ? hop.tr : hop.fr`: the half of the hop nearer to the destination counts as "in the target lane"):

- road: any car overlapping `cx ± .27` → `killC('Splat!')`;
- rail: `trainHit`;
- river: no log → drown; else drift with the log; swept off the edge → drown.
- `rowf < s.cam - .35` → "Too slow! The fox got you."

### 5.5 Death, lives, shield, game over: `killC`

```js
function killC(c, why, kind) {                  // kind: 'car' | 'train' | 'water' | 'fox'
  if (c.dead) return;
  if (!c.rival) {
    if (c.inv > 0 && kind !== 'fox') return;                                     // just respawned: brief invincibility (but never against the fox)
    if (c.shield && (kind === 'car' || kind === 'train')) { c.shield = false; c.inv = 1.3; ...; return; }   // shield absorbs ONE vehicle hit
  }
  c.dead = true; ... feathers(c, kind === 'water');                              // particle burst
  if (c.rival) { c.respawn = 3.2; ...; return; }                                 // the rival just respawns after 3.2 s
  c.lives--; s.shake = .45; ...
  if (c.lives > 0) { c.respawn = 1.1; hud(); return; }                           // respawn on a safe grass row via placeC
  s.state = 'dead'; ... save best / daily best ...
}
```

- `die()` (the fox) sets `lives = 1` first, so **the fox always ends the run**: otherwise extra lives would let you stand still forever.
- `placeC` finds the next grass row ahead of the camera, picks a free reachable column close to where you were, and gives 2.2 s of invincibility. It is also used for the rival.
- Best score: normal runs and the daily road have separate records. `st.daily = {d: date, v: score}`: a record from yesterday is automatically ignored because the date differs.

### 5.6 Score, corn and unlocking chickens

`score = maxRow - 1 + bonus`: **furthest row** plus bonus points from corn and pickups. Going backwards never reduces it. Eating corn also increments `st.totalCorn` (lifetime), and:

```js
SKINS.forEach(k => { if (k.need > before && k.need <= st.totalCorn) ui.toast('🐔 New chicken unlocked: ' + k.name + '!'); });
```

fires exactly **once** when a threshold is crossed (before < need ≤ after). `unlocked(k) = st.unlockAll || st.totalCorn >= k.need`.

(Idea discussed, **not built**: paying 99p to unlock all chickens. That would need a payment provider and server-side verification, and has app-store/China-market implications we discussed separately. Today the only shortcut is a free Settings tick, kept as a preview.)

---

## 6. The rival (a small, fair AI)

The rival is a chicken with the same hop rules, driven by `aiThink(c, dt)` every 0.14 to 0.36 s (0.05 to 0.12 s when "urgent", i.e. close to being caught by the fox):

1. **Am I in danger here?** On a road: `hazard(col, row, t, t + .42)`. On rails: train warning/active/next second. On a river near an edge: go inward.
2. If danger: try the moves in order (forward, sideways, back); each candidate is checked with `go(d)`: not blocked, not behind the camera, and `!hazard(newTile, t, t + win)`.
3. If safe: look up to 5 rows ahead for uneaten corn and sidestep towards it.
4. Otherwise hop forward, but only if there is "room" (not far ahead of the player and still inside the screen) and with a 7% chance of hesitating, so it doesn't look robotic.
5. If a tree is straight ahead, find the nearest free column and move toward it.

It is a **rule-based** AI: a priority list. The rival cannot see through anything the player cannot; it uses the same `hazard` function the tests use. It doesn't cheat, it just looks ahead. That makes it believable and fair. It also stays near the player so the race feels close, and it respawns after dying to avoid the game becoming a solo run.

---

## 7. Camera, fox and loop

```js
const target = Math.max(s.cam, rowf - 4.2);                        // keep the chicken ~4 rows from the bottom; camera never goes back
s.cam += (target - s.cam) * Math.min(1, dt * 6);                   // ease toward it (smooth follow)
if (st.creep && s.moved) s.cam += Math.min(.62, .2 + p.maxRow * .003) * dt;   // the fox: camera always creeps up, faster over time
```

The "fox" is just the camera's constant upward drift (rows per second); if the chicken's row falls below `cam - .35` the fox has you. It doesn't start until you move once (`s.moved`). Nice property: **one number creates tension** without a separate enemy object.

The loop is the kit's `KIT.loop(update, draw)`: capped `dt` (0.05 s), auto-pause on tab hidden (`L.onHide` shows the pause card). `update` also: spawns the rival at row 12, sounds the train bell while a train warns, runs the magnet (collects corn within 2.2 columns), and updates the HUD through `setText`, which only touches the DOM when the text changes (saves layout work).

---

## 8. Drawing

`draw()` goes **from the top row to the bottom row** (`for r = r1 ... r0`), painting each lane then the things on it, so closer rows (bottom) draw last and overlap further ones (painter's algorithm, like Chapter 13). For each lane type:

- grass: sprite alternating by row parity, corn/power-ups (bobbing with `Math.sin`), trees and rocks (as sprites), chickens on it;
- road: sprite + dashed lines, then cars (flipped with `ctx.scale(-1,1)` when going left) and the chickens (a squashed chicken is drawn *under* the car, a living one on top);
- river: scrolling water sprite (drawn twice, shifted, to loop), logs with a tiny bob;
- rail: sprite, crossing lights flash while `ts.warn`, then the train.

Cars are only drawn when `x` is on screen (`if (x > W+4 || x+w < -4) continue`), and only rows between the camera's top and bottom are visited, so the cost stays constant however far you've run.

**Night:** `nightAmt()` is a smooth 0..0.62 value: `0.62 * (1 - cos(2πt/160)) / 2`. A cosine gives smooth day↔night cycles (a full cycle = 160 s). At night a dark overlay is drawn, and each car adds a "light" record so headlights are cut out of the darkness with radial gradients.

**Skins:** `drawChickenG(ctx, x, y, {skin, k, t})` draws the same chicken with optional accessories. The same function draws the little previews in the chicken-picker grid and the in-game chicken.

---

## 9. Input on a phone

```js
$('cv').addEventListener('pointerdown', e => { pd = true; px = e.clientX; py = e.clientY; });
window.addEventListener('pointerup', e => { if (!pd) return; pd = false;
  const dx = e.clientX - px, dy = e.clientY - py;
  if (Math.max(Math.abs(dx), Math.abs(dy)) < 24) hop(1);                          // a TAP = hop forward
  else hop(Math.abs(dx) > Math.abs(dy) ? (dx < 0 ? 0 : 2) : (dy < 0 ? 1 : 3)); }); // a SWIPE = that direction
$('cv').addEventListener('touchmove', e => e.preventDefault(), { passive: false });   // no page scrolling while playing
```

Tap forward, swipe sideways/backward. The 24 px threshold separates a tap from a swipe. The same code and CSS `touch-action` stops the browser from scrolling or zooming.

---

## 10. Turning it into an app (PWA)

Added with one `pwa` block in `meta.json`:

```json
"pwa": { "name": "Chicken Cross Road", "short_name": "Chicken Cross", "theme": "#0d1117", "bg": "#0d1117", "orientation": "portrait", "icons_dir": "pwa" }
```

`build.py` then:

1. Adds to `<head>`: `<link rel="manifest">`, `theme-color`, the iOS meta tags (`apple-mobile-web-app-capable`, status bar style, title) and the touch icon.
2. Writes `manifest.json`, copies icons (`icon-192`, `icon-512`, `maskable-512`, `apple-touch-icon`) and writes `sw.js` (the service worker) with a **version hash of the page**, so each new build replaces old caches.
3. The page itself calls three kit helpers:

```js
KIT.pwa.register('sw.js');                    // offline support
KIT.pwa.hint($('iosHint'));                   // on iPhone Safari (not installed yet) show "Share, Add to Home Screen"
KIT.pwa.installButton($('installBtn'));       // on Android/Chrome, show an Install button when the browser offers it
```

When opened from the home screen, `KIT.pwa` adds class `app` to `<html>`; CSS then hides the site header and handles the safe areas (notch/home bar).

Service worker strategy: **network first for pages** (so updates arrive), **cache first for assets**, fall back to cache when offline. Required: HTTPS (Cloudflare gives that) or localhost.

---

## 11. Testing

The kit's `KIT.hook({...})` exposes `start, hop, update, die, carX, logX, laneAt, hazard, supportAt, trainState, blocked, spawnRival, placeC, killC, st, SKINS, unlocked, score` as `window.__g`. It exists so Playwright tests and bots can drive the game. Good things to check with it:

- the same seed gives the same lanes (the daily road);
- every grass row's `reach` set has at least 2 columns;
- a bot that only hops when `hazard` says safe survives a long way;
- the shield absorbs exactly one hit; the fox always ends the run; extra lives respawn on grass.

Writing the hook is cheap and makes this kind of testing possible.

---

## 12. Common mistakes

| Mistake | What goes wrong | Where we avoid it |
|---|---|---|
| `Math.random()` in world generation | Daily road differs between players | `s.rnd` (seeded) only; `Math.random()` used only for cosmetics (feathers) |
| Generating rows out of order | Same seed, different world | `ensure()` creates in order |
| Obstacles forming a wall | Impossible level | `reach` flood fill, remove trees if blocked |
| `v % L` for negative `v` | Cars vanish going left | `((v % L) + L) % L` |
| Updating every car every frame | Slow, and off-screen drift | Cars are functions of time |
| Different rules for the AI | Rival feels like it cheats | Same `hopC`, `killC`, `hazard` |
| Extra lives vs the fox | Players can wait forever | `die()` sets `lives = 1` |
| Hitbox exactly the sprite | Deaths feel unfair | ±0.27 tile chicken, shrunk vehicles |
| Ignoring taps during a hop | Game feels unresponsive | One buffered move `c.q` |
| Touch scrolls the page | Can't play | `touch-action`, `touchmove` preventDefault |
| Service worker caching forever | Players stuck on old versions | Network-first pages + versioned cache |

---

## 13. Exercises

1. **Easy:** Change `COLS` from 9 to 7. What else must you change? (hint: `W`, the tree counts)
2. **Easy:** Set a skin's `need` to 5 and unlock it by eating corn.
3. **Medium:** Add a new vehicle `bus` (length 3.4) and have it appear after row 20.
4. **Medium:** Add a "slow motion" power-up that scales `DIFF` for 5 seconds.
5. **Medium:** Show the rival's name and make it pick from the skins you haven't unlocked.
6. **Hard:** Add a **snow** lane type that makes hops slide one extra tile. What does `reach` mean now?
7. **Hard:** Write a bot using `__g.hazard` that plays 50 games and prints the median score.

---

## 14. Glossary

| Term | Meaning |
|---|---|
| **Seed** | A number that fixes a pseudo-random sequence |
| **Deterministic** | Same input always gives the same output |
| **Flood fill** | Spreading outward to find every reachable cell |
| **Sprite cache** | Pictures painted once and re-used |
| **Input buffering** | Remembering a key pressed slightly early |
| **Painter's algorithm** | Draw far things first |
| **PWA** | A website that installs like an app |
| **Service worker** | Background script that caches files for offline use |
| **Invincibility frames** | A short time you can't be hurt after respawn |
| **Hitbox** | The area used for collisions, often smaller than the picture |

---

## 15. Ideas for later

- Optional paid "unlock all chickens" (needs a real payment provider, a decision on where to sell, and a legal check; not built).
- Leaderboards for the daily road.
- Sound packs; haptic taps on iPhone via a native wrapper.
- Seasonal skins and weather lanes.
