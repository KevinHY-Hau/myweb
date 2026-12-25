[[_TOC_]]

# Chapter 4: Stairs Down (a platformer where the world rises and the level builds itself)

> **Who this is for:** a junior developer who knows basic HTML, CSS and JavaScript and wants to understand *why* this game is built the way it is.
> **How to read it:** each section starts with the idea in plain words, then shows the real code from `chapter4.html`, then lists the mistakes I would expect you to make.
> **Status:** built and delivered. Single file, about 74 KB, no libraries.
> **Prerequisite:** [Chapter 2](chap2-learning) explains the settings panel, saving and sound used here. [Chapter 3](chap3-learning) explains time in seconds and `dt` capping.

---

## 1. The big picture

### 1.1 What we built

A "down-well" style game. You stand on platforms that **rise** up the screen. You must keep stepping down to the next platform, or you get crushed on the spiked ceiling. Every 10 platforms is a floor. The platforms are generated forever, with 12 kinds (crumbling, ice, spikes, springs, conveyor belts and so on), 12 pick-ups, wall spikes, rolling barrels and cannon missiles.

| Item | Detail |
|---|---|
| Page | `chapter4.html`, one file |
| Idea | The **world scrolls up**. The player falls down relative to it |
| Level | Endless, built row by row just below the screen by `spawnRow` |
| Fairness | A reachability check guarantees there is always a safe platform you can drop to |
| Physics | Own code, fixed 1/120 s sub-steps, gravity, coyote time, jump buffer, variable jump height |
| Hazards | Spikes, pop-up spikes, burning/freezing platforms, barrels, missiles, wall spikes, ceiling |
| Damage | Each hazard has its own setting: harmless, 1 to 3 HP, or instant death |

### 1.2 Why these choices

| Decision | Why | What you give up |
|---|---|---|
| **Move the world, not the camera** | The player stays on screen and platforms slide up. No camera maths | Every moving thing needs the scroll speed added (see 3.3) |
| **Fixed sub-steps of 1/120 s** | Physics behaves the same on every screen, and fast landings do not tunnel through platforms | More `step()` calls per frame |
| **Generate rows lazily** | Endless game with a tiny memory cost: rows are created just below the screen and thrown away above it | You must make the generator fair, since you cannot look at the whole level |
| **Kinds as a data table (`KINDS`)** | Add a platform type by adding a row and a few lines of behaviour | Behaviour for one kind is spread over `step`, `landPlayer`, `drawPlat` |
| **Damage is a setting per hazard** | Players can pick how brutal the game is | The code uses a small helper `hurt(spec, src)` everywhere |
| **Items are never deadly** | Punishments (slow, no jump, sparse stairs) hurt, but do not kill | Fewer "gotcha" moments |

---

## 2. How the pieces talk to each other

::: mermaid
graph TD
  K[Keys / d-pad] --> KY[keys object + jump buffer]
  F[frame: dt] --> U[update: split into 1/120 s steps]
  U --> ST[step h]
  ST --> W[Scroll world up: platforms, rows, walls]
  ST --> FR[fillRows: spawnRow when space appears]
  ST --> PL[Player: move, jump, gravity, land]
  ST --> HZ[Hazards: spikes, ceiling, walls, barrels, missiles]
  FR --> SP[spawnRow: kinds, positions, fairness]
  G[(G: world)] --> R[render]
  P[(P: player)] --> R
  S[(S: settings)] --> ST
:::

Three global objects: `S` (settings), `G` (the world: platforms, barrels, missiles, timers) and `P` (the player).

---

## 3. Part A: the world and the player

### 3.1 The world moves up, the player falls

The scroll speed is not constant. It speeds up as you go deeper:

```js
const cur = G.cur = Math.min(S.speedRamp ? S.maxScroll : S.scroll, S.scroll + (S.speedRamp ? S.rampAmt*G.floor : 0));
const sc = cur*(fxOn('slowrise') ? .6 : 1)*(fxOn('fastrise') ? 1.5 : 1);
G.off += sc*dt;
```

- `cur` = base speed + a bit per floor, capped by `maxScroll`.
- `sc` = that, multiplied by power-up effects.
- Every platform gets `p.dy = -sc*dt` (how far it moved up this step) and `p.y += p.dy`.

> **Key idea:** `p.dy` is stored on the platform **because the landing test needs it** (see 3.5). The player must be compared with where the platform *was* in the previous step.

Platforms are removed when they leave the top and when they fall past the bottom:

```js
G.plats = G.plats.filter(p => !p.gone && Math.max(p.y, p.y + p.slope*(p.x2-p.x1)) > -40 && p.y < G.H+120);
```

A **slope** platform has two heights, so we test the higher of its two ends.

### 3.2 A platform is an object, a kind is a row in a table

```js
function mkPlat(kind, x1, x2, y, slope, row){
  return {kind, x1, x2, y, slope, row, dy:0, trig:-1, dt:-1, falling:false, fv:0, ghost:false, ...};
}
const surf = (p, x) => p.y + (clamp(x, p.x1, p.x2)-p.x1)*p.slope;
```

- A platform is a line from `x1` to `x2` at height `y`, tilted by `slope`. `surf(p, x)` returns the height of its top surface at a given x. For a flat platform that is just `y`.
- The fields `trig`, `dt`, `falling`, `ghost`... are **per-kind timers**. A crumbling platform uses `trig`, a dropping one uses `dt`/`falling`, a phasing one uses `ghost`. They exist on every platform (as -1 or false) so that code can read them without checking if they exist.

Behaviour by kind is added where it is needed:

| Kind | Where it acts | What it does |
|---|---|---|
| crumble | `landPlayer` sets `trig`, `step` counts down, then `gone = true` | Vanishes 0.6 s after you land |
| drop | `landPlayer` sets `dt`, then `falling = true` | Falls, accelerating at 1300 px/s^2 |
| phase | `step`: `ghost = f >= phaseOn` | Switches solid/empty on a timer (flashes before going empty) |
| ice | `step`: lower acceleration and friction | You slide |
| conveyor | `step`: `dx += belt*speed*dt` | Carries you sideways |
| spring | `landPlayer`: `vy = -springPower` | Launches you up |
| spike / pop | `step`: check spike zones under your feet | Hurts you |
| burn | `step`: `burnAcc += dt*dps` | Drains HP every second |
| freeze | `landPlayer`: `P.frozen = freezeTime` | You cannot move briefly |
| heal | `landPlayer`: one-time +1 HP | |
| slope | `p.spawner` and `p.slope` | Tilted; spawns barrels; slides you |

### 3.3 Fixed sub-steps

```js
function update(dt){
  const n = Math.max(1, Math.ceil(dt/(1/120))), h = dt/n;
  for (let i=0;i<n && G.state === 'running';i++) step(h);
  ...
}
```

A 60 Hz frame (16.7 ms) becomes two 1/120 s steps. A slow 30 Hz frame becomes four. This keeps the physics the same on every device and keeps falling speeds (up to 1000 px/s) from skipping over a platform. The loop also checks `G.state === 'running'` because the player may die in the middle of a frame, and then we must stop stepping.

### 3.4 Moving left and right: acceleration, not teleporting

```js
let acc, fr;
if (g && g.kind === 'ice'){ acc = fr = 2600*(1-S.iceSlip/100)+50; }
else if (g){ acc = fr = 4200; }
else { acc = 2400; fr = 500; }
if (dir){ const a = acc*dt; P.vx += clamp(dir*S.moveSpeed*spd() - P.vx, -a, a); }
else { const a = fr*dt; P.vx = Math.abs(P.vx) <= a ? 0 : P.vx - Math.sign(P.vx)*a; }
```

- `acc` is how fast you speed up, `fr` is how fast you slow down (friction).
- On the ground both are large, so you start and stop quickly. On **ice** both are small (the slider changes it), so you slide. In the **air** you accelerate slowly and barely slow down (`fr = 500`), so jumps keep their momentum.
- `clamp(target - P.vx, -a, a)` moves the velocity toward the target by **at most `a` this step**. This "approach a target by a limited amount" idiom is used for the player, the bar in chapter 3, and homing missiles. Learn it once.
- When no key is pressed, friction slows you to zero without overshooting (`Math.abs(P.vx) <= a ? 0 : ...`).

### 3.5 Landing on a moving platform (the heart of the physics)

The player falls, and the platform rises. When do they touch? Not "when the player is inside the platform" (a fast fall could skip past it). Instead, the rule is:

> **The player lands if their feet were above the platform surface last step, and are at or below it now.**

```js
function findLand(x, hw, footPrev, foot, useIgnore){
  let bestP = null, bs = 1e9;
  for (const p of G.plats){
    if (p.gone || p.ghost || x+hw < p.x1 || x-hw > p.x2) continue;
    const sN = surf(p, x), sP = sN - p.dy;                       // surface now, surface before
    if (useIgnore && P.ignoreT > 0 && sN < P.ignoreAbove) continue;
    if (footPrev <= sP + 1 && foot >= sN - 0.01 && sN < bs){ bestP = p; bs = sN; }
  }
  return bestP;
}
```

- `sN` is the platform's surface height now. `sP = sN - p.dy` is where it **was** one step ago (this is why we stored `dy`).
- Land if `footPrev <= sP + 1` (was above, with 1 px of tolerance) **and** `foot >= sN` (now at or below).
- If several platforms qualify, take the **highest** one (`sN < bs`, since smaller y is higher on screen).
- Ghost platforms and gone platforms are skipped; so are platforms in the horizontal range check.
- `useIgnore`: after being hurt by spikes you briefly ignore platforms above a height, so you are not pulled straight back onto the spiked platform.

This is the standard "one-way platform" test, and it is why you can jump up through a platform but land on it coming down.

When landing:

```js
function landPlayer(p){
  const sN = surf(p, P.x);
  P.y = sN - PH/2; P.vy = 0; P.jumping = false; P.airLeft = airJ();
  if (p.kind === 'spring'){ P.vy = -S.springPower; P.ground = null; ... return; }
  P.ground = p; ...
```

`P.ground` is the platform you stand on. While standing, each step the code **re-attaches** your feet to the surface (`P.y = surf(P.ground, P.x) - PH/2`), so you ride up with the platform and slide correctly down slopes.

You lose the ground when you walk past its edge (with a 5 px tolerance), or it disappears:

```js
if (g && (g.gone || g.ghost || P.x+5 < g.x1 || P.x-5 > g.x2)){ P.ground = g = null; P.coyote = .1; }
```

### 3.6 Jump feel: the three tricks every platformer uses

```js
G.jumpBuf = .12;                                      // when the jump key is pressed
...
if (S.jumpOn && G.jumpBuf > 0){
  if (P.ground || P.coyote > 0){ doJump(); }
  else if (P.airLeft > 0){ P.airLeft--; doJump(); }
}
if (S.varJump && !keys.jump && P.jumping && P.vy < -140){ P.vy *= .5; P.jumping = false; }
```

| Trick | What it does | Why players need it |
|---|---|---|
| **Jump buffer** (0.12 s) | Remember a jump press for a moment | If you press jump slightly *before* landing, the jump still happens when you land. Without it the game feels like it ignores you |
| **Coyote time** (0.1 s) | After walking off an edge you can still jump for a moment | Feels fair. Named after the cartoon coyote who hangs in the air after the cliff |
| **Variable jump height** | Releasing the key early cuts the upward speed in half | Tap = small hop, hold = full jump |

The jump speed comes from physics. To reach height `h` under gravity `g`, you need an initial speed of `sqrt(2*g*h)`:

```js
P.vy = -Math.sqrt(2*S.gravity*S.jumpHeight);
```

That means the setting is "jump height in pixels" and it stays correct if the player changes gravity. Settings should say what the player experiences, not an internal number.

### 3.7 Falling

```js
P.vy = Math.min(1000, P.vy + S.gravity*dt); P.y += P.vy*dt;
```

Gravity adds to the velocity each step, and `Math.min(1000, ...)` is **terminal velocity**, so you cannot fall fast enough to tunnel through platforms. The 1/120 s step plus a 1000 px/s cap means you move at most 8 px per step, less than a platform's thickness (12 px).

---

## 4. Part B: building the endless shaft

### 4.1 Rows appear just below the screen

```js
function fillRows(){
  while (true){
    const gap = S.rowGap*(fxOn('sparse') ? 1.4 : 1);
    if (G.lastRowY + gap > G.H + 30) break;
    G.lastRowY += gap; G.row++; spawnRow(G.lastRowY, G.row);
  }
}
```

`G.lastRowY` is the y of the lowest row so far. While there is room below the screen (plus a 30 px margin), create another row. Each frame the world scrolls up, `lastRowY` goes up too, and a new row is born. Rows above the screen are deleted. So memory stays small and the game is endless.

### 4.2 `spawnRow`: choosing platforms

For one row the code:

1. **Decides 1 or 2 platforms** (`twoSegPct` chance, or always 2 if the row above had 2 safe ones).
2. **Picks a kind** with `pickKind()`, a weighted random like chapter 2, with an extra twist:

```js
const f = S.hazardRamp ? 0.5 + 0.7*Math.min(1, G.row/70) : 1;
let tot = 40; ...
for (const k in KINDS) if (S['k_'+k]){ const w = S['w_'+k]*f; list.push([k,w]); tot += w; }
```

   The constant `tot = 40` is the weight of a **normal** platform. Special kinds' weights are multiplied by `f`, which grows from 0.5 to 1.2 over the first 70 rows. So early floors are mostly normal and later floors get more dangerous.

3. **Sets the width** (random 70% to 130% of the setting), special-casing slopes (wider), spiky platforms (at least 90 px), and sparse mode (narrower).
4. **Chooses x**: under the previous row's safe platform if possible (`placeBelow`), otherwise random.
5. **Avoids slivers:** `if (xa < 30) xa = 0; if (xb > W-30) xb = W;` A platform that ends 5 px from the wall would leave a gap too small for the character, so we snap it to the wall.
6. **Skips a second platform that would overlap the first.**

### 4.3 The fairness guarantee (the most important idea in this chapter)

If the generator is random, sometimes it will create a row that is **impossible**: the only safe platform is off to one side where you cannot reach it. Players would feel cheated. So after generating a row we **check it** and repair it.

**Rule 1: never a row of only dangerous platforms.**

```js
if (segs.every(p => unsafe(p.kind))){ segs[0].kind = 'normal'; decorate(segs[0]); }
```

`unsafe` lists the kinds that can hurt or vanish (spike, pop, crumble, spring, phase, drop, burn).

**Rule 2: there must be a safe platform you can reach from a safe platform above.**

```js
function dropReach(q, p, W){
  return (q[1] < W-1 && p.x2 >= q[1]-2 && p.x1 <= q[1]+36) || (q[0] > 1 && p.x1 <= q[0]+2 && p.x2 >= q[0]-36);
}
```

`q` is a platform on the row above, as `[left, right]`. You can get from `q` to `p` by **stepping off the right edge of q** (`q[1]`) and falling onto `p`, if `p` lies under or just beyond that edge (up to 36 px away, a small jump), or the same on the left edge. The `W-1` and `1` checks handle platforms that touch the wall (no edge to step off).

```js
let safe = segs.filter(p => !unsafe(p.kind));
if (pv.length && !safe.some(p => pv.some(q => dropReach(q, p, W)))){
  // nothing reachable: move the first safe platform under an edge of the row above
  const p = safe[0], q = pv[rnd(pv.length)], pw = p.x2-p.x1;
  let x1 = placeBelow(q, pw, W), ...
  p.x1 = xa; p.x2 = xb; decorate(p);
  segs = segs.filter(o => o === p || !(o.x1 < p.x2+10 && o.x2 > p.x1-10));
  safe = [p];
}
G.prevSafe = safe.map(p => [p.x1, p.x2]);
```

If no safe platform is reachable, **move one** so that it is. Then remember the safe platforms of this row (`G.prevSafe`) so the next row can check against them. This is a **chain of guarantees**: each row guarantees a path from the one above.

> **Principle:** randomness makes a level interesting, a check makes it fair. Generate, then verify, then repair. This is the same idea as the Sudoku solver check in a later chapter.

### 4.4 Items, wall spikes

- **Pickup** on a stair: only on safe platforms, from row 3 onward (so the start is calm), with chance `itemPct`. `mkItem` picks a reward or a punishment by `goodPct`. If the chosen pool is empty (the player switched everything off) it falls back to all enabled items.
- **Wall spike:** a block that sticks out from the left or right wall near the row, between half and full `wallDepth` percent of the width. `addWall` refuses to create one overlapping another on the same side (`G.walls.some(...)`). `wallExt(w)` animates it as a piston: hidden for 40% of the cycle, a warning bump, then shoots out, stays, retracts. Because the animation is a **function of time**, `f = ((G.t + w.ph) % period)/period`, there is no state to store, and `ph` (a random phase) makes the walls out of step with each other.

---

## 5. Part C: hazards

### 5.1 One damage function

```js
function hurt(spec, src){
  if (spec === '0' || G.state !== 'running') return false;
  if (P.spawnInv > 0 || fxOn('shield')) return false;
  if (spec === 'kill'){ die(src); return true; }
  if (P.inv > 0) return false;
  P.hp -= +spec; P.inv = 1.2; G.flash = .3; ...
  if (P.hp <= 0) die(src);
  return true;
}
```

Every hazard calls `hurt(S.dmgSpike, 'spike')`, `hurt(S.dmgBarrel, 'barrel')` and so on. `spec` is the player's chosen damage (`'0'`, `'1'`, `'2'`, `'3'` or `'kill'`). One function handles:

- harmless hazards,
- the shield power-up,
- **invulnerability frames** (`P.inv = 1.2` s) so a single touch cannot hurt you 120 times a second,
- instant death,
- HP going to zero.

It returns `true` if the hit landed. Callers use that, for example to destroy a barrel only when it actually hurt you.

### 5.2 Ceiling

The top has spikes. If your head goes above `CEIL`, you are pushed down a little and hurt, and you ignore platforms near you for 0.6 s (so you cannot be pinned between a platform and the ceiling).

### 5.3 Barrels (Donkey Kong style)

- A slope platform `spawner` creates a barrel at its high end every few seconds (up to `maxBarrels`).
- On a slope: `b.vx += p.slope*520*dt` (gravity along the slope), capped by `barrelSpeed`. The y is placed on the surface: `surf(p, b.x) - r*Math.sqrt(1+p.slope*p.slope)`. The square-root factor is the geometry of a circle resting on a tilted line: the centre sits `r / cos(angle)` above it, and `1/cos = sqrt(1+slope^2)`.
- Off the platform end it **falls** with gravity until `findLand` catches the next platform. The same landing test as the player uses (with `hw = 2`).
- Hit test against the player: clamp the barrel centre into the player's rectangle to find the **closest point**, then compare distance with the radius. This "circle vs rectangle" test is three lines.

```js
const cx = clamp(b.x, P.x-8, P.x+8), cy = clamp(b.y, P.y-12, P.y+13);
if ((b.x-cx)**2 + (b.y-cy)**2 < (r-1)**2){ ... }
```

The `r-1` makes the hit slightly forgiving (the player is hit only if the barrel clearly overlaps). Forgiving hit areas are a pattern from every game in this series.

### 5.4 Missiles: a warning first

A missile has three states: `warn` (flashing indicator, 1.2 s by default), `fly`, and `fall` (after being stomped or having hit you).

- During the **warning** an aimed missile follows your position (`m.y = clamp(P.y, ...)` for horizontal ones), and **stops tracking the last 0.35 s** (`m.warn > .35`), so you have time to react. The beeps during the warning are scheduled by `Math.floor(m.warn*6)` changing.
- **Stomp:** landing on top of a missile (your feet were above its top last step and are near it now) knocks it down and bounces you. The test uses the same "was above, now at" idea as platform landing.
- If you are not stomping, `hurt(S.dmgMissile, 'missile')` runs.

Fairness again: **you can always see it coming**.

---

## 6. Part D: dying, lives, floors, winning

- **Floors:** a floor is `SPF = 10` rows. `setFloor(n)` only goes up; when the floor index crosses a multiple of 10, a toast and a sound appear; if not endless and you reached the goal, you win. Floors are credited either when you land on a platform of a deeper row, or when your feet pass a row (`footY > r.y + 24`), so falling past rows still counts.
- **Best score** is the best floor reached.
- **Lives:** `die()` takes a life and, if any remain, creates a fresh platform near the top, resets HP and gives 2 s of spawn protection (`spawnInv`), clears missiles and barrels so you do not respawn into one.
- **Messages:** `DEATH[src]` maps the cause (`'ceiling'`, `'spike'`...) to a sentence, so the game over screen says *why*.

---

## 7. Part E: input and rendering (short)

- **Keys:** a `keys` object with `left`, `right`, `jump`, `down`. `keyup` and window `blur` clear them (otherwise a key held while you alt-tab stays "stuck down" forever).
- `pressJump()` sets `keys.jump = true` and `G.jumpBuf = .12` (the buffer from 3.6).
- **Touch:** a d-pad with `pointerdown` / `pointerup` / `pointerleave` / `pointercancel`, because a finger can slide off a button.
- **Drawing:** each kind has a colour pair (`body`, `top`) in a `switch`; crumbling and dropping platforms **shake** (`ox = Math.sin(G.t*60)*1.6`) before they go, and phasing ones **flash** (`alpha = .45 + .55*Math.abs(Math.sin(G.t*25))`) before turning empty. Warnings are shown with visuals, not only sound.
- Missiles, barrels and the player are drawn from the same state objects; nothing is stored just for drawing, except the motion trail and particles.

---

## 8. Mistakes to avoid (quick reference)

| Mistake | Fix |
|---|---|
| Landing test "player inside platform" | "Feet above last step, at or below now", using the platform's own movement (`dy`) |
| One big physics step per frame | Fixed 1/120 s sub-steps and a terminal velocity |
| Jump only when exactly on the ground | Coyote time and a jump buffer |
| Same jump speed whatever gravity is | `sqrt(2*g*h)` from the wanted height |
| Random level with no check | Reachability repair for each row |
| A row made only of hazards | Force at least one normal platform |
| A gap too small to fall through next to the wall | Snap platforms to the wall within 30 px |
| Damage every step while touching a hazard | Invulnerability frames after a hit |
| Respawning into the thing that killed you | Clear hazards and give spawn protection |
| Held keys sticking after alt-tab | Clear `keys` on `blur` |
| An enemy that appears with no warning | Warn visually first, stop tracking just before firing |
| Timers stored as many booleans | Per-kind timers on the object (`trig`, `dt`, `ph`) and animations as functions of time |

---

## 9. Try it yourself (exercises)

1. **Easy:** make the coyote time 0.2 s. Which two numbers change (hint: `P.coyote = .1`)?
2. **Easy:** add a platform kind `bouncy` that gives half the spring power. Where do you add the row, the case in `landPlayer` and the colour?
3. **Medium:** add a score that counts coins collected. Where would a pick-up with `f:0` (instant) go?
4. **Medium:** make wall spikes alternate sides strictly. What must `addWall` remember?
5. **Hard:** write a function `rowIsWinnable(row)` that checks, using `dropReach`, that **every** safe platform on a row is reachable from at least one platform above it. Use it in a test that generates 1000 rows and reports any failures.
6. **Hard:** add a second player who falls through platforms when holding down. How does `findLand` know to skip a platform (`ignoreT` and `ignoreAbove`)?

---

## 10. Glossary

| Term | Meaning |
|---|---|
| **One-way platform** | You can pass up through it but land on it coming down |
| **Coyote time** | A short grace period to jump after leaving a ledge |
| **Jump buffer** | Remembering a jump press for a moment before landing |
| **Terminal velocity** | The fastest you can fall |
| **Invulnerability frames** | A short time after a hit when you cannot be hurt again |
| **Sub-step** | Splitting a frame into smaller physics steps |
| **Lazy generation** | Creating content only when it is about to be seen |
| **Reachability** | Whether the player can get from A to B at all |
| **Phase** | A time offset, so many things with the same cycle are out of step |
| **Approach a target** | Move a value toward a target by at most N per step |
| **Stomp** | Landing on an enemy from above to defeat it |

---

## 11. Ideas for later

- A "daily shaft": a seeded random generator (see the kit page) so everyone gets the same stairs.
- Record the best run as the list of key presses and replay it as a ghost.
- Make it an installable phone app (see the PWA page).

## Update: falling off the end of a bar, and installable app

- **The bug:** the character stopped counting as "standing" once its centre was 5 pixels past the end of a bar, but the landing check still caught it up to 7 pixels past. At the end of a conveyor or slope it stepped off and was caught again in the same frame, over and over, so it hung at the end instead of falling. The fix remembers the bar it just stepped off (`P.leftP`) and does not catch it on that bar again until it has moved back over it. A scripted test now shows one step-off and a fall, with no re-landing, on conveyors and slopes.
- **Install:** chapter 4 now ships as `index.html` + `manifest.json` + `sw.js` + `icons/` so it can be added to a phone's home screen.
- Caveat: tested in a desktop browser with a scripted run, not on a real phone.
