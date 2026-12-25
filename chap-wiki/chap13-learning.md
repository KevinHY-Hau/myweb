[[_TOC_]]

# Chapter 13: Alien Patrol (a light-gun shooter on a canvas: enemies with timers, cover, hostages, disguises and bosses)

> **Who this is for:** a junior developer who knows basic HTML, CSS and JavaScript and wants to understand *why* this game is built the way it is.
> **How to read it:** each section starts with the idea in plain words, then shows the real code from `chapter13.html`, then lists the mistakes I would expect you to make.
> **Status:** built and delivered. One file, about 207 KB: 60 KB of embedded sound samples, ~160 KB of game code (most of it drawing code).
> **Prerequisite:** [Chapter 3](chap3-learning) (canvas + game loop), [Chapter 7](chap7-learning) (state machines, speed curves), [Chapter 12](chap12-learning) (pointer events).
> **Note:** the page is minified when delivered; the snippets are the readable source and the logic is the same.

---

## 1. The big picture

### 1.1 What we built

A **light-gun arcade game** (think point-and-shoot). You aim with the mouse or finger. Click or tap to fire. Enemies pop out of windows, cars and crates and **aim at you with a closing ring**. Shoot them before the ring closes, or you lose a life. But some people are innocent, and some "innocent" people are aliens in disguise.

| Item | Detail |
|---|---|
| Page | `chapter13.html`, one `<canvas>` of 960 x 540 "game units" scaled to any screen |
| Stages | 5: Downtown Block (static), Highway Chase (scrolling, truck boss), River Run (pier sweep), Neon City (mothership boss), The Invasion (queen boss) |
| Enemies | grunt, spitter (shoots acid), brute (armour only opens while charging), mimic, thug (human gunman), flyer, UFO, medic drone (gives a heart) |
| Tricks | hostages (shoot the kidnapper's head, not the hostage), threatened civilians, **disguised aliens** (tell: green eyes), **trap hostage** (an alien, only shoot once the eyes glow), holograms/decoys |
| Scoring | points per hit/headshot, a **combo multiplier**, rescue bonuses, end-of-stage accuracy rank S/A/B/C |
| Lives | start with 5, max 6, medic drones heal |
| Checkpoint | halfway through each stage |
| Loops | after beating stage 5 you can play again, harder (more waves, less time, more tricks) |
| Save | best score + sound settings in `localStorage` key `kevinhyhau.ch13.v1` |
| Phone | Pointer events (works for mouse and touch), fullscreen button, `P` pause, `M` mute, `F` fullscreen |
| Sound | Web Audio synth (tones + filtered noise) plus 5 short embedded WAV samples |

### 1.2 Why these choices

| Decision | Why | What you give up |
|---|---|---|
| **One canvas, fixed 960x540 world, scaled with a transform** | Every number in the code is in the same coordinate space. Hit-testing and drawing never care about the screen size | Letterboxing on odd screen shapes |
| **All art drawn by code (no image files)** | One file, no loading, can be recoloured, can animate (breathing, tells) | A lot of drawing code (~60% of the file) |
| **Backgrounds painted once into an offscreen canvas** | A detailed street is expensive. Paint once per stage, then each frame is one `drawImage` | Memory for the cached canvases |
| **Each enemy is a tiny state machine** (`rise -> aim -> cool -> leave / dying`) | Behaviour is easy to read and tune with timers | Needs discipline: every state must have a way out |
| **"Spots" (places things can appear)** | Windows, cars and crates are all the same idea: a rectangle that hides a creature | One more concept to learn |
| **Hit zones are circles per body part** | Headshots, bodies, hostages and weak points are one data-driven list per creature | Not pixel-accurate; it feels fair on a finger |
| **Fixed order of hit-testing** (bullets, flyers, then spots front-to-back) | Players expect to hit what they see on top | Needs careful thought about cover |
| **Waves picked by a weighted table that changes with stage** | Easy to tune difficulty per stage with numbers | Randomness can occasionally feel unfair; tips and fixed opening waves soften it |

---

## 2. How the pieces fit

::: mermaid
flowchart TD
  IN[pointerdown] --> SHOOT[shoot px py]
  SHOOT --> ORDER{Hit-test order}
  ORDER -->|1| PROJ[acid / bombs in the air]
  ORDER -->|2| FLY[flyers & UFOs]
  ORDER -->|3| SPOTS[spots front to back: cover blocks, creature inside]
  ORDER -->|4| OPEN[things in the open]
  PROJ & FLY & SPOTS & OPEN --> ONHIT[onHit by kind -> kill / hurtAlien / hurtPlayer]
  LOOP[loop: requestAnimationFrame] --> UPD[updGame dt]
  UPD --> QUEUE[spawn queue] --> WAVE[nextWave / spawnWave / pickKind]
  UPD --> ENTS[updEnt each entity: state machine]
  ENTS -->|aim timer runs out| FIRE[fire -> hurtPlayer]
  UPD --> FIN[updFinale: boss / sweep / test]
  LOOP --> REN[render: scene, HUD, crosshair]
:::

The three layers: **input** (`shoot`), **simulation** (`updGame` and friends, which take a `dt`), **drawing** (`render`). Drawing never changes game state.

---

## 3. Foundations

### 3.1 The fixed world and scaling

```js
const W = 960, H = 540;
function fit() {
  const r = $("stage").getBoundingClientRect();
  DPR = Math.min(2, window.devicePixelRatio || 1);
  cv.width  = Math.round(r.width  * DPR);          // real pixels
  cv.height = Math.round(r.height * DPR);
}
// every frame:
g.setTransform(cv.width / W, 0, 0, cv.height / H, 0, 0);   // from now on, 1 unit = 1/960 of the canvas width
```

All game code uses coordinates 0..960 and 0..540. The transform converts to real pixels. `DPR` is capped at 2 so a 3x phone screen doesn't do 9x the work for tiny gains.

Pointer input converts the other way:

```js
function setPtr(e) {
  const r = cv.getBoundingClientRect();
  PTR.x = ((e.clientX - r.left) / r.width)  * W;
  PTR.y = ((e.clientY - r.top)  / r.height) * H;
}
```

**Mistake to avoid:** comparing `e.clientX` directly with game coordinates. It works only at exactly 960 px wide.

### 3.2 Settings and safe storage

```js
const S = { sound: true, sega: true, hi: 0, dark: true };
try { Object.assign(S, JSON.parse(localStorage.getItem(LS) || "{}")); } catch (e) {}
const save = () => { try { localStorage.setItem(LS, JSON.stringify(S)); } catch (e) {} };
```

`Object.assign(defaults, saved)` means new settings added later still get default values for old saves. Wrapped in `try` because private browsing can throw. The game works without storage.

### 3.3 Sound: a tiny synthesizer

The browser's Web Audio API builds sound from parts:

```js
function tone(f0, f1, dur, vol, type, delay) {            // a beep that slides from f0 to f1 Hz
  const t0 = a.currentTime + (delay || 0), o = a.createOscillator(), g = a.createGain();
  o.type = type || "sine";
  o.frequency.setValueAtTime(f0, t0);
  o.frequency.exponentialRampToValueAtTime(Math.max(20, f1), t0 + dur);
  g.gain.setValueAtTime(vol, t0);
  g.gain.exponentialRampToValueAtTime(0.001, t0 + dur);   // fade out (exponential ramps can't reach 0, so 0.001)
  o.connect(g); g.connect(MASTER);
  o.start(t0); o.stop(t0 + dur + 0.02);
}
function noise(dur, vol, fc, q) {    // white noise through a low-pass filter, fading out
  for (let i = 0; i < n; i++) d[i] = (Math.random() * 2 - 1) * Math.pow(1 - i / n, 2.2);
  ...
}
```

A gunshot is `noise` (the crack) + a falling `square` tone (the thump) + optionally a sample. Wins, hurts, rescues and "unmask" are just short chains of `tone` calls (a rescue is the notes 523, 659, 784, 1047 Hz = a rising chord).

Rules the code follows:

- **Create the `AudioContext` lazily, inside the first user gesture** (`pointerdown` calls `audio()`). Browsers block sound before a tap.
- `if (AC.state === "suspended") AC.resume()` on every call, because iOS suspends it again.
- Sample files are Base64 text in the page; they are decoded once with `decodeAudioData` into `BUF[name]`.
- `sample(name)` returns `false` if the player switched samples off or decoding failed, so each effect can do `sample("burst") || synthFallback()`.

**Licensing note (be honest with yourself):** the footer says a few effects come from the PC release of a commercial arcade game. The art, aliens, levels and code are original, but a sound ripped from someone else's game is *their* copyrighted work. For a public site, either get permission or replace them with synthesized sounds (the code already has fallbacks, so this is a small change). The setting `S.sega` exists so players can turn them off.

---

## 4. Data: stages and spots

### 4.1 Stages are a table

```js
const STAGES = [
  { name: "Downtown Block", type: "facade",   waves: 12, sky: "..." },
  { name: "Highway Chase",  type: "road",     waves: 14, boss: "truck", sky: "..." },
  { name: "River Run",      type: "river",    waves: 14, boss: "sweep", water: 1.8, sky: "..." },
  { name: "Neon City",      type: "city",     waves: 15, boss: "mother", water: 1.4, sky: "..." },
  { name: "The Invasion",   type: "invasion", waves: 16, boss: "queen", tough: true, sky: "..." },
];
```

Every rule asks the table: `isMoving()` is true for the road/river/city types; `st.tough` makes enemies tougher; `st.boss` decides what happens after the last wave. Adding stage 6 is mostly a new row and a painter.

### 4.2 Spots: the central idea

A **spot** is a place an enemy or civilian can pop up from: a window, a car, a crate. It has a position, a scale `s` (smaller = further away, gives depth), a **rectangle** (`rect`) that acts as cover, and `busy` (who is using it right now).

```js
function mkSpot(o) { return spotRect(Object.assign({ id: SID++, busy: null, deco: true, cw: 110, ch: 54, s: 1, vx: 0 }, o)); }
function spotRect(p) {
  const w = p.cw * p.s, h = p.ch * p.s * (p.rf || 1);
  p.rect = { x1: p.x - w/2, x2: p.x + w/2, y1: p.y - h, y2: p.y + 8 };
  return p;
}
```

- Static stage (`facade`): 3 rows x 5 columns of windows plus 4 ground covers = a fixed list.
- Moving stages: spots have a velocity `vx` and drift across the screen (cars). A **traffic director** (`updRoad` every 0.5 s) keeps a quota of each lane (`near` cars, `far` cars, `win` windows scrolling by, `walk` objects) and adds new ones off-screen if there are too few and the lane has space (`addRoadSpot` refuses if another spot is within 210/330 px).
- `spotOK(p)` decides if a spot is a good place to spawn: not busy, and for a moving spot, **still on screen for at least 3.8 more seconds**, so an enemy never spawns somewhere that will leave before the ring closes. Good example of a rule that prevents a bug before it's reported.

---

## 5. Enemies as state machines

Every enemy is a plain object with a state `st` and a timer `t`:

```text
rise -> aim -> (fire!) -> cool -> leave          (killed at any time -> dying -> removed)
```

```js
function updEnt(e, dt) {
  e.t += dt;
  switch (e.st) {
    case "rise":  e.rise = ease(e.t / 0.35);                 // slide up from behind cover over 0.35 s
                  if (e.t >= 0.35) startAim(e); break;
    case "aim":   if (e.t >= e.aim) fire(e); break;          // the closing "!" ring = e.t / e.aim
    case "cool":  if (e.t >= e.coolT) leave(e); break;       // brute: aims again up to 3 times
    case "leave": e.rise = 1 - clamp(e.t / 0.3, 0, 1);
                  if (e.t >= 0.3) removeEnt(e); break;
    case "dying": if (e.t >= 0.55) removeEnt(e); break;
  }
}
```

Reading it as a story: the creature rises (0.35 s) → aims with a visible countdown → shoots you → ducks → leaves. The **aim time** is the difficulty dial:

```js
function aimTime(kind) {
  const base = clamp(2.1 - 0.1*G.stage - 0.03*G.waveIdx, 1.0, 2.2)     // gets shorter as you go
             * (isMoving() ? 1.25 : 1)                                  // more time while the world moves
             * (STAGES[G.stage].tough ? 1.2 : 1)
             * Math.max(0.62, 1 - 0.08*G.loop);                         // harder every loop, but never below 62%
  return base * ({ grunt:1, spitter:1.05, brute:1.45, mimic:1.1, civ:1, thug:1 }[kind] || 1);
}
```

Design lesson: **fairness comes from `clamp` limits**. Without the 1.0 s floor, wave 20 would be impossible.

`ease(t) = 1 - (1-t)^3` is an "ease-out cubic": fast start, soft finish. It is what makes the rise feel physical rather than robotic.

### 5.1 Kinds and special cases

| Kind | Rule |
|---|---|
| `grunt`, `thug` | 1 hit (2 on tough stages). Head = 300 pts, body = 100 |
| `spitter` | Shoots an acid glob (a projectile) toward you. Shoot the glob to stop it |
| `brute` | Armoured. A shot only counts on the head, or when it is aiming or just finished (`e.st==="aim"` or `cool && t<0.25`). Else "CLANG" |
| `civ` | Innocent. Shoot one and you lose a life. Some are **aliens in disguise**: `alien:true`, a `tell` value that goes 0→1 over the stay time (green eyes grow); at the end it transforms into a grunt |
| hostage (`hostage:true`) | A kidnapper with a civilian. Zones tagged `head` (the kidnapper) vs `civ` (the hostage). Hit `civ` = lose a life |
| `trap` hostage | The "hostage" is an alien. If you shoot the *civilian* once `tell > 0.45` you get "TRAP SPOTTED +800". Shooting the kidnapper while it's a trap triggers `betray`: the hostage turns on you |
| `threat` | A gunman aims at a civilian (`target`). If you're too slow, `fire` kills the civilian and costs a life. If you kill the gunman first: "SAVED +300" |
| `flyer` / `ufo` | Moves across, drops acid/plasma once (or twice) at fixed x positions. UFOs take 2-3 hits |
| `medic` | Shoot it: +1 life (max 6) |
| `decoy` | A hologram. Shoot it and you lose 300 points |
| bosses | See section 7 |

### 5.2 Hit zones: circles per body part

```js
function zonesOf(e) {
  place(e);
  const X = x => e.sx + x*e.s, Y = y => e.sy + y*e.s, R = r => r*e.s, z = [];
  const add = (x, y, r, tag, pts) => z.push({ x:X(x), y:Y(y), r:R(tag==="head" ? r*1.4 : r), tag, pts });
  switch (e.kind) {
    case "grunt": add(0,-68,23,"head",300); add(0,-36,37,"body",100); break;
    ...
```

- Zones are defined in the creature's own local coordinates, then scaled and moved by `X/Y/R`, so one definition works at any distance/size.
- **Heads get a 1.4x radius**: the head is the small, high-value target, so it's made slightly generous. Fairness for fingers.
- The countdown ring itself counts as a hit on aiming aliens (`pts: 100`). Players naturally shoot at the glowing "!"; if that missed, it would feel unfair.
- `inC(z, x, y)` is the circle test: `(x-zx)² + (y-zy)² ≤ r²`. No `sqrt` needed.

---

## 6. Shooting

The most important function: what does a click hit?

```js
function shoot(px, py) {
  if (G.state !== "play") return;
  const now = performance.now();
  if (now - G.lastShot < 120) return;             // fire-rate limit: 120 ms
  G.lastShot = now;
  G.st.shots++;
  SFX.gun();  PTR.kick = 1;                       // recoil animation on the crosshair

  // 1: acid globs and bombs, nearest first
  for (const p of [...G.projs].sort((a,b) => b.s - a.s))
    if ((px-p.x)**2 + (py-p.y)**2 <= (30*p.s + 6)**2) { remove it; +50 pts; return; }

  // 2: flyers (drawn on top of everything)
  for (const e of G.ents.filter(e => e.front && shootable(e)))
    for (const z of zonesOf(e)) if (inC(z, px, py)) { G.st.hits++; onHit(e, z, px, py); return; }

  // 3: spots, nearest (largest y) first. Cover rectangles BLOCK shots to anything behind them
  const covers = [];
  for (const sp of [...G.spots].sort((a,b) => b.y - a.y)) {
    if (!G.hideCovers) covers.push(sp.rect);
    const e = sp.busy;
    if (e && shootable(e))
      for (const z of zonesOf(e))
        if (inC(z, px, py) && !covers.some(r => inR(r, px, py))) { onHit(e, z, px, py); return; }
  }
  // 4: creatures standing in the open
  ...
  // nothing hit
  if (covers.some(r => inR(r, px, py))) { sparks; SFX.clang(); } else SFX.miss();
  G.holes.push({ x: px, y: py, t: 0 });           // a bullet hole that fades over 4 s
}
```

Key ideas:

1. **Order = what the player sees on top.** Nearest things are checked first, and the first hit wins (`return`).
2. **Cover works by building a list of rectangles as it walks front to back.** A creature behind a nearer cover can't be hit through it: `!covers.some(...)`. A creature hides *behind its own cover too*, because its own spot's rect is pushed *before* we test the creature. That's why you can only hit the head popping above a window sill.
3. **`shootable`**: not dying/leaving, and at least half risen (`rise >= 0.5`). You can't hit something still hidden.
4. **Fire-rate limit** stops a finger from spamming 60 shots a second and ruining accuracy stats.
5. `G.st.shots` and `hits` feed the end-of-stage **accuracy rank**.

### 6.1 `onHit`: one function, one `switch` on kind

All rules about *what a hit means* live here, not scattered in drawing code:

```js
case "civ":
  if (e.alien) { G.st.unmasked++; kill(e, {pts:500, tag:"body"}, px, py, "UNMASKED!"); }
  else { G.st.civ++; hurtPlayer(1, "CIVILIAN HIT!"); e.st = "dying"; }
```

Pattern: **one function that takes the thing hit and decides**. If you want to add a new creature, you add its `zonesOf` entry, its `drawX` function and its `onHit` case.

### 6.2 Score and combo

```js
function award(pts, x, y, label) {
  G.combo++;
  G.st.maxCombo = Math.max(G.st.maxCombo, G.combo);
  const mult = 1 + Math.min(G.combo - 1, 9) * 0.2;       // 1.0 .. 2.8 x
  const p = Math.round(pts * mult / 10) * 10;            // keep scores in tens
  G.score += p;
  ftext(x, y - 10, "+" + p, "#ffe14d", 24);              // floating "+300"
}
```

`hurtPlayer` resets `G.combo = 0`. That is the whole combo system: keep hitting without taking damage and the multiplier grows. Capped at 9 steps so the score can't explode.

### 6.3 Lives and ending

`hurtPlayer(n, msg)` reduces lives, resets combo, shakes the screen (`G.shake`), flashes red (`G.hurtFl`), plays a sound, shows the message, and calls `gameOver()` at 0 lives. `gameOver` stores the best score and, after 0.9 s (`setTimeout` guarded by `if (G.state === "over")`), shows the "Mission failed" card, which offers **Retry from checkpoint** if one exists for this stage.

---

## 7. Waves, the spawn queue and bosses

### 7.1 Waves

Each stage has `waves: N` (+2 per loop). When no hostile is left and a short timer (`waveWait`) finishes, `nextWave()` calls `spawnWave(i)`:

```js
const tot = 1 + (Math.random() < 0.35 + 0.08*n + 0.1*G.loop ? 1 : 0)         // 1, sometimes 2...
              + (i > 2 && Math.random() < 0.1 + 0.07*n + 0.1*G.loop ? 1 : 0)  // ...sometimes 3
              + (G.loop > 1 && i > 4 && Math.random() < 0.2 ? 1 : 0);
for (let k = 0; k < tot; k++) {
  const kind = pickKind(n, i + (k ? 1 : 0));
  G.queue.push({ t: k*0.6 + (k ? rnd(0, 0.3) : 0), fn: () => spawnKind(kind) });
}
```

- Wave 0, 1, 2... use **scripted openers** inside `pickKind` (e.g. on Downtown the first two waves are thugs, then a civilian, then later a hostage and a threat). This teaches the player step by step; tips (`tip(key, text)`) pop up once per new mechanic (`G.tips[key]`).
- Later waves roll from a **weighted table** per stage: pairs `[kind, weight]`. A weight of `0` removes an option until a given wave (`i >= 6 ? 12 : 0`). Rolling:

```js
let sum = t.reduce((a, b) => a + b[1], 0), r = Math.random() * sum;
for (const [k, w] of t) { r -= w; if (r <= 0) return k; }
```

This is the classic **weighted random pick** (same as Chapter 7's pattern table). `L = 1 + 0.5*loop` multiplies the tricky kinds' weights as loops go up.

- The final wave on a stage without a boss is a fixed trio (`heavy, heavy, grunt`).
- Halfway through, a **checkpoint** `G.ck = {stage, wave, score, s0}` is saved. "Retry" starts the stage at that wave with the saved score.
- A medic can be queued when lives ≤ 3 (30% chance after wave 2). **Dynamic mercy**: struggling players get help.

### 7.2 The spawn queue

```js
for (let i = G.queue.length - 1; i >= 0; i--) {
  const q = G.queue[i];  q.t -= dt;
  if (q.t <= 0) { if (q.fn() === false) q.t = 0.4; else G.queue.splice(i, 1); }
}
```

A list of `{t, fn}` delayed actions. If `fn` returns `false` (for example no free spot right now), the item **retries after 0.4 s** instead of vanishing. This is simpler and safer than `setTimeout`, which keeps running while the game is paused. Iterating **backwards** is the safe way to remove items from an array while looping.

### 7.3 Bosses

Each has a `finale`/boss entity with its own update function.

- **Truck (stage 2) / Mothership (stage 4) / Queen (stage 5):** the boss has 3 "bays" (`nodes`). One bay `open`s at a time; a gunner appears, and an aim bar `aimP` fills. **Shoot the open node** to damage the boss, otherwise "CLANG". If the bar fills, you take a hit and it picks a different bay (`i === q.last` is avoided). Below half health it speeds up (`low`: faster open cycles, 3 bombs instead of 2) and **summons helpers** every 9 s. Bombs/plasma are projectiles you can shoot down (section 6 step 1). On death it triggers explosions for 3 s, kills the remaining hostiles, then `stageClear()`.
- **Pier sweep (stage 3):** no one shoots back. A crowd of slow monsters, fast runners and humans walks around; you have to hit every alien and avoid humans. "Left: N" counts down. A disguised **girl** with a big book is the final tell.
- **The test (stage 4 finale / queen intro):** `updFinale` plays a timed script: "She is surrounded by monsters… nobody is attacking" at 3.2 s, eyes glowing, "She is changing!" at 13 s. If you shoot her too early you get the reveal (`girlReveal(true)`), too late (`t >= deadline`) the reveal happens anyway. It's a **scripted sequence driven by a timer `f.t` and flags `said.a, b, c...`** so each line is said only once.

---

## 8. The loop, states and drawing

### 8.1 Game states

`G.state` is one of `title | intro | play | paused | clear | over`. `loop` does a different thing for each:

```js
function loop(now) {
  const dt = Math.min(0.05, (now - last) / 1000);     // CAP dt: a tab that was asleep shouldn't teleport everything
  last = now;
  if (G.state !== "paused") {
    T += dt;
    if (G.state === "intro") { G.introT += dt; if (G.introT > 2.6) G.state = "play"; }
    else if (G.state === "play") updGame(dt);
    updFx(dt);                                         // particles & floating text keep moving in every state
  }
  render();
  requestAnimationFrame(loop);
}
```

- **`dt` clamped to 0.05 s** is a very important habit. Without it, switching tabs for 10 s gives a 10 s `dt` and enemies fire instantly.
- `document.addEventListener("visibilitychange", () => document.hidden && pause())` auto-pauses.
- Menus are plain HTML overlays (`#ovTitle`, `#ovMsg`) with `data-act` buttons and **one delegated click listener** that calls `act("start" | "next" | "retry" ...)`. Much easier to style than canvas menus.

### 8.2 Draw order = depth

`drawScene`:

1. Background (cached image, or the scrolling road layers).
2. Bullet holes.
3. Entities that are `back` (standing in the open), sorted by `y` (painter's algorithm: far first).
4. Each spot, sorted by `y`: its back decoration, the **creature inside**, then the **cover on top**. So the window frame draws over the gunman's legs: that's the "hiding" look.
5. Foreground car, then flyers, projectiles, particles, floating text.

Then `render` adds the screen shake (`translate(rnd(-1,1)*shake*16 ...)`), the red hurt vignette (a radial gradient), the white flash, the intro banner, the HUD and the crosshair.

**Painter's algorithm** = draw far things first, near things last, so near things cover far ones. No depth buffer needed.

### 8.3 Cached painting

```js
G.bg = BG[n] || (BG[n] = paintBG(n));
```

`paintBG` draws the whole city into an offscreen canvas **once per stage**, and `BG[n]` remembers it. Each frame does `g.drawImage(G.bg, 0, 0)`. A small seeded random (`seeded(seed)`, mulberry32) makes the "random" building details the same every time you visit, so the street doesn't flicker.

### 8.4 Characters are drawn from shapes

Helpers `blob`, `rrect`, `eyes`, `radial` build the body parts, and `drawGrunt/Spitter/Brute/Mimic/Civ/Girl/Thug/Decoy/Flyer/Queen/Truck` compose them with animation parameters (`t` for time, `ap` for aim progress, `tell` for the disguise reveal). The tells are drawn in the art itself (eyes turning green, a wrong shadow from `civShadow`), so the *game rule* ("watch her eyes") and the *picture* are tied to the same variable `e.tell`.

---

## 9. Common mistakes

| Mistake | What goes wrong | Where we avoid it |
|---|---|---|
| Using real pixels everywhere | Different on every screen | Fixed 960x540 world + transform |
| No `dt` cap | Teleporting after a pause | `Math.min(0.05, ...)` |
| `setTimeout` for game timing | Keeps firing while paused | Queue with `dt`, and `if (G.state === ...)` guards on the few `setTimeout`s |
| Removing from an array while looping forwards | Skips items | Loop backwards, or `[...G.ents].forEach` |
| Spawning where the thing will vanish | Unfair/invisible enemies | `spotOK` (3.8 s rule) |
| Tiny hit circles | Frustrating on touch | Head radius x1.4, ring counts as a hit |
| Audio before a gesture | Silent on iOS | Lazy `audio()` on pointerdown, resume on each call |
| Letting a player spam | Meaningless accuracy | 120 ms fire limit |
| Hard difficulty with no floor | Impossible later | `clamp` on aim time |
| Using someone else's audio/art | Copyright risk | Original art; samples are optional (and should be replaced for a public launch) |

---

## 10. Exercises

1. **Easy:** Change the fire-rate limit from 120 ms to 300 ms. How does it feel?
2. **Easy:** Change `STAGES[0].waves` to 4 and play a quick stage to the end card.
3. **Medium:** Add a new civilian type "Soldier" (already exists in the invasion stage). Make him give +100 if protected for the whole stay time.
4. **Medium:** Make head zones 1.2x instead of 1.4x. Test accuracy ranks on a phone.
5. **Medium:** Add a new weighted option to the Downtown table, `["hostage", 14]` → try 30.
6. **Hard:** Add a stage 6 row to `STAGES` (reuse `type:"facade"`, `tough:true`) and a boss function.
7. **Hard:** Replace the embedded samples with synthesized versions and remove the `S.sega` setting.

---

## 11. Glossary

| Term | Meaning |
|---|---|
| **Canvas** | A browser element you draw on with code |
| **DPR** | Device pixel ratio: real pixels per CSS pixel (2 on most phones) |
| **State machine** | Something that is in exactly one state at a time and follows rules to change |
| **Spot** | In this game, a place where something can appear (window, car, crate) |
| **Painter's algorithm** | Draw far things first, near things last |
| **Offscreen canvas** | A canvas you draw on but don't show, used as a cached picture |
| **Tell** | A visual clue that something is not what it seems |
| **Weighted random** | Choosing among options where some are more likely than others |
| **Easing** | A curve that makes motion look natural |
| **Combo** | A multiplier that grows with consecutive successes |
| **Checkpoint** | A saved restart point |

---

## 12. Ideas for later

- Two-player mode (two pointers).
- Online leaderboard by loop + score.
- Gyroscope aiming on phones.
- Install as an app, as with Chapters 12 and 15 (`tools/pwaify.py`).
- Replace the Sega-origin samples with original ones before any public or paid release.
