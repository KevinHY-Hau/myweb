[[_TOC_]]

# Chapter 12: Three Kingdoms Battle (a turn-based tactics game with generals, terrain, weather, fire, ambushes and an AI)

> **Who this is for:** a junior developer who knows basic HTML, CSS and JavaScript and wants to understand *why* this game is built the way it is.
> **How to read it:** each section starts with the idea in plain words, then shows the real code from `chapter12.html`, then lists the mistakes I would expect you to make.
> **Status:** built and delivered, then fixed for phones (tap handling) and turned into an installable app (PWA). One file, about 445 KB: 280 KB retro portrait pack, 47 KB general data (71 generals, 5 languages of biography), 84 KB game code.
> **Prerequisite:** [Chapter 3](chap3-learning), [Chapter 5](chap5-learning) (stale-callback `token` idea), [Chapter 6](chap6-learning) (grids, BFS/pathing, pointer input). This chapter combines most of what came before.
> **Note:** the delivered file is minified. The snippets use readable names; the logic is the same.

---

## 1. The big picture

### 1.1 What we built

A turn-based battle on a 20 x 15 tile map. One army invades, the other defends a castle. Each army has 3 to 9 generals. You move them, attack, or use **strategies** (fire, rock drop, ambush, provoke, lure). The computer plays the other side (3 AI levels), or plays both sides if you just want to watch.

| Item | Detail |
|---|---|
| Page | `chapter12.html`, one file |
| Map | Procedurally generated from a seed: plains, forest, hills, river, desert, mountains, castle |
| Units | Generals with troops (`n`), `war` (strength) and `int` (intelligence); type = cavalry / swordsmen / archers |
| Turn structure | Phase 0 (invaders) then phase 1 (defenders); the **day** counter goes up after the defenders |
| Win | Invaders: hold the castle at the end of their phase, or destroy the defenders. Defenders: survive N days, or destroy the invaders |
| Strategies | Fire (spreads with the wind), rock drop, ambush, provoke, lure; each can **backfire** for low-INT generals |
| Environment | Weather (sunny/cloudy/rainy/windy), wind direction, fire, flood |
| Data | 71 generals: stats, team, Chinese names (traditional + simplified), biographies in EN / 繁 / 简 / 日 / 한 |
| Portraits | 8-colour 64x40 pixel portraits, decoded and smoothed in the browser |
| Phone | Tap handling for iOS, bottom command sheet, fullscreen, installable app |
| Save | Settings (`ch12.set.v3`), win/loss record (`ch12.prog.v1`), your face overrides (`ch12.faces.v1`) |

### 1.2 Why these choices

| Decision | Why | What you give up |
|---|---|---|
| **Engine separate from UI (`BT`)** | The engine has **no DOM**. The same rules run for human and AI, and can be tested without a browser | Two layers to keep in sync, with an *event list* between them (see 5.1) |
| **Seeded random for the whole battle** | The map, weather and every dice roll come from one seed. "Map seed 42" always gives the same map, and a bug report can be reproduced | Must never call `Math.random()` inside the engine |
| **Chebyshev distance (8 directions)** | Diagonal moves cost the same as straight, like most strategy games; range checks become `max(|dx|,|dy|)` | Tiles are not "round" |
| **Damage with a hard cap (1% to 20% of the army)** | A single hit can never wipe an army; battles last several turns | Less dramatic |
| **Strategies as data** | Add a strategy by adding a table entry plus its target list, effect, AI value | Behaviour is still spread across 4 functions |
| **AI = score every reachable tile** | Simple, strong enough, and easy to tune (see 4.7) | It does not plan more than one unit ahead |
| **Show what happened with an event queue** | The engine instantly resolves a turn; the UI replays events with animation | One more concept |

---

## 2. How the pieces fit

::: mermaid
flowchart TD
  DATA[(gendata: 71 generals)] --> ARMY[armyOf: choose generals per side]
  SET[Settings S_] --> NB
  ARMY --> NB[BT.newBattle seed, armies, options]
  NB --> MAP[genMap: terrain] --> UNITS[placeUnits + types] --> FIELD[distance fields]
  NB --> S[S state: grid, units, fire, flood, weather, wind, day, phase, log, ev]
  UI[UI clicks] --> CMD[reach / moveUnit / attack / doStrat / endUnit]
  AI[runAI loop] --> AIU[BT.aiUnit per unit] --> CMD
  CMD --> S
  CMD --> EV[S.ev events]
  EV --> FLUSH[flush: animate hits, pops, moves, sounds]
  S --> RENDER[render board, HUD, roster]
  S --> END{checkEnd}
:::

Memorise the pattern: **the engine changes state and appends events; the UI reads the state to draw and the events to animate.**

---

## 3. Data

### 3.1 The generals table

`gendata` is a JSON array. Each row is a list (a *tuple*) to keep the file small:

```text
[ name, INT, WAR, faceId, team, 繁體, 简体, bioEN, bio繁, bio简, female, bioJA, bioKO ]
 e.g. ["Cao Cao", 95, 91, 102, 0, "曹操", "曹操", "Cao Cao was a statesman...", ...]
```

- `team`: 0 Wei, 1 Shu, 2 Wu, 3 others (warlords).
- `faceId`: index into the portrait pack (0..218).
- `female` flag (index 10) is used to guarantee some women in mixed armies (`S_.fem` setting).

Tuples are less readable than objects, so the code uses small accessors (`x[1] + x[2]` for "power", `x[10]` for female). It is an acceptable trade for 71 rows x 13 fields when bandwidth matters; for a big team I would use objects.

### 3.2 Choosing an army: `armyOf(team, seed, usedNames, side)`

1. A **seeded shuffle** (Fisher-Yates using the battle seed) so the same seed gives the same armies.
2. For a team (Wei/Shu/Wu/Warlords): take `fem` women first, then the rest, preferring generals of that team and filling from others if the team is too small.
3. For "Random mix": same but from everyone.
4. For "Choose generals myself": the player's pick list first, then fill randomly.
5. Never use a general who is already in the other army (`usedNames`).
6. Sort by `int + war` so the strongest is first. That one becomes the **commander** (`cmd`).

Fisher-Yates shuffle (the right way to shuffle):

```js
for (let i = arr.length - 1; i > 0; i--) { const j = (rand() * (i + 1)) | 0; [arr[i], arr[j]] = [arr[j], arr[i]]; }
```

**Mistake to avoid:** `arr.sort(() => Math.random() - 0.5)`. It is biased and inconsistent.

### 3.3 Portraits: a 960-byte image format

The portrait pack is a single Base64 string in `<script id="kao" type="text/plain">`. Each of the 219 faces is exactly **960 bytes**: 64 x 40 pixels, with 3 "bitplanes".

How to read one pixel (`x` 0..63, `y` 0..39):

```js
const base = face * 960;
const byte = base + y * 24 + (x >> 3) * 3;       // 24 bytes per row = 8 bytes x 3 planes
const bit  = 7 - (x & 7);                        // leftmost pixel is the highest bit
const colour = ((K[byte] >> bit) & 1) | (((K[byte+1] >> bit) & 1) << 1) | (((K[byte+2] >> bit) & 1) << 2);   // 0..7
const rgb = FPAL[colour];                        // 8-colour palette
```

Three planes give 3 bits per pixel, so 8 colours. This is how old PC games packed graphics: the first byte holds one bit of 8 pixels, the second byte another bit, and so on. 64 x 40 x 3 bits = 7,680 bits = 960 bytes. No compression needed.

Making a tiny 8-colour picture look good (`faceURL`):

1. Decode into floating-point RGB.
2. **Blur** a little (a 1-2-1 filter horizontally then vertically, called `b`) to soften the blocky edges.
3. Draw to a 64x40 canvas, **scale up** to 128x141 and then 256x282 with the browser's high-quality smoothing.
4. **Unsharp mask**: blur the big image 3 times, then compute `pixel + 0.85 * (pixel - blurred)` to bring the edges back.
5. Slightly boost saturation and contrast.
6. Save as a JPEG data URL and **cache** it (`FACE_CACHE[id]`).

Result: a 1980s pixel portrait that looks like a clean painted face rather than ugly squares. The cache means the work is done once per face.

Players can fix a wrong portrait with the **face fixer** (`renderFaceFix`): their choice is stored in `ch12.faces.v1` as `{name: faceId}` and `faceOf(general)` prefers it. In the current roster, Jiang Wei uses face 43 and one unwanted general was removed from the table; both were done by editing the data array, not code.

---

## 4. The battle engine (`BT`)

### 4.1 State

```js
S = { seed, W, H,
      t: Int8Array(W*H),         // terrain id per tile
      grid: Int16Array(W*H),     // unit id on each tile, or -1
      fire, flood, burnt: Uint8Array(W*H),
      units: [...],              // all generals
      castle, atkSpots,
      day, phase, over, log, ev, weather, wind, r (random function), field }
```

**Why `grid` as well as `units`?** Looking up "who stands on tile 57?" would otherwise loop through all units. `grid[tile]` answers in one step. Cost: you must update it every time a unit moves or dies. The functions `moveUnit`, `ce` (damage) and `Ze` (kill) do that.

A unit is:

```js
{ id, side, name, int, war, face, type, n (troops), max, x, y, mp (move points), moved, done,
  sp (strategy points = 1 + floor(int/30)), hidden, hiddenDays, cmd, alive }
```

### 4.2 The map generator (`genMap`)

Goal: natural-looking terrain from a seed, with a castle and starting spots for the invaders, that is also **fair**.

1. Sprinkle **seed tiles** of random terrain (about 2.6% of the map).
2. **Grow** them: repeatedly pick empty tiles next to filled ones and copy a neighbour's terrain (90%) or roll a new type (10%). This produces blobs, like crystals growing.
3. **Smooth** 3 times: each tile takes the most common neighbour terrain if enough neighbours agree. This removes noisy single tiles.
4. Cap mountains at 10% of the map.
5. Add a river and a castle; pick attack start tiles.
6. The whole thing is inside a loop of up to 40 tries with `seed + try * 7919`. If a try fails the checks (castle reachable, enough start tiles), the next try uses a different but still deterministic seed.

Terrain is a data table:

| Terrain | Move cost | Cavalry cost | Attack mult | Defence mult | Flammable | Height |
|---|---|---|---|---|---|---|
| Plains | 2 | 2 | 1.0 | 0.9 | 0.6 | 0 |
| Forest | 3 | 4 | 1.1 | 1.15 | 1.0 | 0 |
| Hills | 3 | 4 | 1.1 | 1.1 | 0.35 | 1 |
| River | 4 | 6 | 0.8 | 0.8 | 0 | -1 |
| Desert | 3 | 3 | 0.9 | 0.9 | 0.2 | 0 |
| Mountains | 5 | 8 | 1.0 | 1.2 | 0.1 | 2 |
| Castle | 2 | 2 | 1.1 | 1.3 | 0 | 1 |

Everything about terrain in the game reads from this table. To add a swamp, add a row. **Data-driven design** again.

### 4.3 Unit types

```js
TYPES = { knight: {mp:12}, swordsman: {mp:8}, archer: {mp:8} }
```

Types are given at battle start: top third by `war` become cavalry; of the rest, top third by `int` become archers; the remainder are swordsmen. So brawny generals ride, clever ones shoot. The rule is a one-line sort, but it gives each army a sensible mix.

**Rock-paper-scissors:** archers beat cavalry, cavalry beat swordsmen, swordsmen beat archers.

```js
const BEATS = { archer: "knight", knight: "swordsman", swordsman: "archer" };
const typeMul = (att, def) => BEATS[att] === def ? 1.12 : BEATS[def] === att ? 0.9 : 1;
```

A small 12% edge, not a hard counter: matchups matter, but a good position matters more.

### 4.4 Distance fields (`field`)

For each unit type, at battle start, the engine runs **Dijkstra's algorithm** from the castle over the whole map, with that type's move costs. The result is `field[type][tile]`, the "travel cost to the castle" from every tile.

```js
function distanceField(S, startTile, type) {
  const d = new Float32Array(W*H).fill(1e9);  d[startTile] = 0;
  const queue = [[0, startTile]];
  while (queue.length) {
    queue.sort((a, b) => a[0] - b[0]);  const [cost, tile] = queue.shift();
    if (cost > d[tile]) continue;
    for (each of 8 neighbours) { const nc = cost + moveCost(type, neighbour); if (nc < d[nb]) { d[nb] = nc; queue.push([nc, nb]); } }
  }
  return d;
}
```

Why? The AI needs to answer "which way is the castle?" a thousand times per turn. Compute it once; afterwards it is a single array lookup, `field[type][tile]`. (A real priority queue would be faster than sorting each loop, but for 300 tiles it makes no difference. A senior would know and note it.)

### 4.5 Movement: `reach` and `moveUnit`

`reach(S, unit)` works out where the unit may go. It is Dijkstra again, but limited by **move points** (`mp`), with these rules:

- Terrain cost from the table; **flooded** tiles cost +3.
- Cannot enter a tile with a visible enemy, or one that is on fire.
- **Zone of control:** if you start next to an enemy, or you step next to one, you must stop. (`Ue` builds the set of tiles adjacent to visible enemies; the search `continue`s when it reaches such a tile unless it is the start.) This stops units from running past a line of enemies.
- Result: `tiles` (where you may stand, with the cost) and `prev` (to rebuild the path).

Because `reach` only needs the state, the **UI can use it to show the green dots** and the AI can use it to list its options. One function, both uses.

`moveUnit` follows the path **tile by tile** (not teleporting), because things can happen on the way:

- **Fire:** entering a burning tile costs men (`ze`).
- **Ambush:** each step, `qe` checks whether a hidden enemy is adjacent. The mover's INT gives a chance to spot it (`0.1 + (int diff)/150`, capped at 60%); if not spotted, the ambusher strikes at ×1.25 damage and the mover's move points go to 0.
- **Walking into a hiding place** also triggers an ambush.
- Updates `grid`, remaining `mp` and emits a `move` event with the path for animation.

Moving *in steps* is more work than "teleport to the destination", but it makes ambushes, fire and zones work **naturally**, without special cases.

### 4.6 Combat: damage, counterattack, reinforcement

```js
function dmgCalc(S, att, def, mult, rand, range) {
  const A = att.n * (0.5 + att.war / 100);                        // attacker force
  let   D = (0.7 + def.war / 250) * terrain(def).def;             // defender toughness (x0.85 if flooded)
  let   M = typeMul(att.type, def.type) * (mult ?? 1);            // type edge x situation multiplier
  if (att.type === "archer") { if (rainy) M *= 0.8; if (range === 1) M *= 0.7; }   // archers are bad in rain and point-blank
  const dmg = 0.05 * A * terrain(att).atk * M * (rand ?? 1) / D;
  return clamp(round(dmg), round(def.max * 0.01), round(def.max * 0.2));
}
```

Reading it as a story: *force* depends on troops and the general's WAR; *toughness* depends on the defender's WAR and the terrain they stand on; attacks are scaled by type matchup, weather and range. Then the number is **clamped between 1% and 20% of the target's maximum**.

`attack()`:

1. Range check: archers hit at range 2 (3 if shooting downwind in windy weather), everyone else at 1.
2. Damage with `mult = 1.15` if the attacker moved this turn (momentum bonus), and a random factor 0.88 to 1.12 from the **battle's seeded generator**.
3. **Reinforcement:** up to 2 idle allies in range join in at half strength (`0.5`), and are marked `assisted` so they can only help once per turn.
4. **Counterattack:** the target, if alive and in its own range, strikes back at half strength.
5. The attacker is `done`.

A unit dies at 6% of its max troops or less (`ce`), which feels more natural than waiting until exactly zero. Dying removes it from `grid`, emits a `dead` event, and calls `checkEnd`.

### 4.7 Strategies

Each general has **strategy points** `sp = 1 + floor(INT / 30)`. A strategy costs 1-2 points and ends the unit's turn.

| Strategy | Who | Effect |
|---|---|---|
| 🔥 Fire | anyone | Light a flammable tile within range. Fire burns 3-4 days, hurts whoever stands there, **spreads to neighbours with a chance that depends on wind alignment** (x2.3 downwind, x0.35 upwind, x1.5 more in windy weather). Rain puts all fires out |
| 🪨 Rock drop | unit on higher ground | Hits an enemy standing lower; damage grows with the height difference and the general's INT |
| 🌲 Ambush | in a forest | Hide. Next enemy to end a move beside you is hit hard |
| 🗡️ Provoke | INT 90+ | Tricks an enemy into attacking its own neighbour. Success chance `0.5 + (INT-90)*0.04` (50-90%) |
| 🧲 Lure | INT 70+ | Pulls an enemy up to 3 tiles toward a chosen tile (e.g. into your fire) |

Each strategy has a **target finder** (`stratTargets`) that returns the legal tiles. The UI uses it to highlight options and the AI uses it to enumerate them. Same pattern as `reach`.

**Backfire:** the chance a plan goes wrong is `clamp((55 - INT)/100 * 1.3, 0.02, 0.6)`. At INT 95 that's 2%, at INT 30 it's about 33%. A backfire is *specific to the strategy* (`et`): fire sets fire to yourself or a neighbour, rock hurts you and your neighbours, ambush gives away your hiding place, and so on. This keeps the smart generals valuable without making dumb ones useless.

Fire spreading each night (`nt`):

```js
for each burning tile:
    hurt the unit on it;  if raining: skip spreading;
    for each of 8 neighbours that is flammable, not already burning, not flooded:
        wind = how well does the direction to this neighbour line up with the wind? (dot product, -1..1)
        mult = wind > .7 ? 2.3 : wind < -.7 ? .35 : .85
        if windy weather: mult *= 1.5;  if diagonal: mult *= .7
        chance = 0.3 * terrain.flammability * mult
```

The wind alignment function is a **dot product of normalised vectors**: 1 = same direction, 0 = sideways, -1 = opposite. A tiny bit of vector maths gives believable fire.

### 4.8 Turns, days and winning

- `endPhase`: if invaders just finished and one of them holds the castle → invaders win. Otherwise it becomes the defenders' phase. After the defenders, `nightUpdate` runs (fire spread and burning down, flood drain, weather and wind may change, hidden units age), then `day++`. If `day > maxDay` the defenders win by holding out.
- `startPhase` (`Xe`): reset `done`, `moved`, `mp` for the side that is about to play. A "dazed" unit (hit by provoke) gets half movement.
- `checkEnd`: an army with no living units loses. Optional rule: commander killed = lose (`cmdKill`).

### 4.9 The AI (`aiUnit`)

The AI is a **one-ply evaluator**: for each unit, enumerate every tile it can reach; for each tile, enumerate every action available there (just move, attack each enemy in range, use each strategy); give each (tile, action) a **score**; do the best.

Score pieces:

| Part | Meaning |
|---|---|
| Position (invaders) | `(field[here] - field[tile]) * weight`: how much closer to the castle. The weight grows as days pass (`1 + 1.6 * dayFraction`), so invaders get bolder when time runs out |
| Position (defenders) | Stay near the castle: penalty `25 * max(0, distance - 5)`; the commander is pulled to the castle harder |
| Terrain (normal AI and up) | `+ (def - 0.9) * 140`: like good ground |
| Danger | Estimated damage enemies could do on that tile (`it`), scaled by AI level |
| Fire / flood | -60 / -40 if the tile is on fire / flooded |
| Attack | `+ expectedDamage*0.06`, `+120` if it would kill, `+40` for a commander, `+30` for an invader attacking the castle holder, `-` expected counter damage |
| Strategy | `value * (1 - backfireChance) - backfireRisk`; value is estimated per strategy (e.g. fire counts enemy troops in the burning tiles and *subtracts* friendly ones with a 1.6 penalty) |

Three levels:

- **Easy (0)**: adds random noise ±20 to each score and often skips strategies.
- **Normal (1)**: considers terrain and danger lightly, uses strategies.
- **Hard (2)**: weighs danger and terrain more, focuses on wounded enemies.

The order units move in (`aiOrder`) matters too: invaders move those closest to the castle first (`field` ascending), defenders move strongest first.

Notes for a junior: this is a **greedy** AI. It does not look ahead to what the opponent will do. It is easy to understand, easy to tune by changing numbers, and plays an interesting game. If you want a smarter AI, add lookahead on top of this evaluator rather than throwing it away.

One more thing to notice in the engine: the code for a "river flood" exists (`Ye`, backfire case and AI scoring) and there is a `flood` setting, but in this version the strategy menu table does not list it, so the player and the AI never get it. A good example of **dead code** that needs a decision (finish or remove).

---

## 5. The page

### 5.1 Events: how a fast engine drives a slow animation

The engine resolves everything instantly, and pushes small records into `S.ev`:

```js
{k:"hit", from, to}  {k:"dmg", id, x, y, amt, why, left, max}  {k:"dead", id}  {k:"move", id, from, to, path}
{k:"strat", id, s, tile}  {k:"fire", i}  {k:"flood", tiles}  {k:"ambush", ...}  {k:"backfire", id}
```

After each action the UI calls `flush()`, which takes all events (`S.ev.splice(0)`), and for each one schedules animations with a running time cursor: hit flash, floating damage numbers ("-342, 2,658 left"), screen shake on a big hit (≥12% of max), sounds, units walking along their `path`. `flush` returns how long the show will last, and the AI loop `await sleep(...)`s that long before the next unit moves.

**Why this is good design:** the engine is simple and deterministic. The animation is a *separate view* of what happened. You can turn animations off (`anim: false`) and the game still works identically.

### 5.2 The AI loop with a stale-callback guard

```js
async function runAI() {
  const gen = G.gen;                    // which battle are we in?
  G.busy = true;
  while (!over && phase !== human && gen === G.gen) {
    for (const unit of BT.aiOrder(S, S.phase)) {
      if (over || gen !== G.gen) break;
      while (G.paused && gen === G.gen) await sleep(200);
      BT.aiUnit(S, unit, level);
      const wait = flush();  render();  await sleep(speed + wait);
    }
    BT.endPhase(S); ...
  }
}
```

`G.gen` is incremented for every new battle. If you press "New battle" while the AI is mid-turn, the old loop sees `gen !== G.gen` and stops. This is the same stale-callback guard as Chapter 5's `token`. A human side being `-1` ("Watch") means the AI plays both sides.

### 5.3 The UI state `G`

`G` holds `sel` (selected unit), `view` (unit shown in the info panel), `mode` (null / "attack" / "strat:fire" ...), `busy` (animation/AI running), `hover`, `rc` (cached `reach` result), `lureT` (lure's first click target), `paused`. `render()` rebuilds the board from `S` and `G`: tile colours from the terrain palette, glyphs, fire/flood overlays, unit tokens with troop bars, highlighted reachable tiles (green dots), attackable enemies (red outline), the strategy targets.

`computeOverlay()` decides the highlight sets once per render from `reach`, `attackable` and `stratTargets`, so `render()` only paints.

### 5.4 Turning clicks into game actions: `onCell`

A decision tree driven by `G.mode` and what's on the tile:

1. Mode is a strategy → is this tile a legal target? Do it.
2. Own unit clicked → select it (`pickUnit`).
3. Selected unit, clicked a green tile → `moveUnit`.
4. Selected unit, clicked an enemy in range → `attack`.
5. Else → friendly message: "That tile is out of reach. Tap a green dot to move."

The bottom **command sheet** (`#cmd`) offers Attack, strategies, Wait. After each action `afterAction` clears the selection, and `autoEnd` ends the turn when every unit is done.

### 5.5 The phone bug and its fix (a real story)

Symptom: *on iPhone, tapping a troop shows the green dots, but tapping a dot does not move the troop.*

I could not reproduce it exactly, so I fixed the two most likely causes, with a short test for each.

**Cause A: tap handled by `click`.** On touch devices `click` fires after `pointerup` with a delay, and may be suppressed or retargeted after scrolling or while an element moves under the finger. Fix: act on **`pointerup`**, with limits so a scroll or long press is not a tap:

```js
bd.addEventListener("pointerdown", e => { if (e.pointerType === "mouse") return; tap = {id: e.pointerId, x: e.clientX, y: e.clientY, t: Date.now(), c: e.target.closest(".c")}; });
bd.addEventListener("pointerup", e => {
  if (e.pointerType === "mouse" || !tap || tap.id !== e.pointerId) return;
  const d = tap; tap = null;
  if (Math.hypot(e.clientX - d.x, e.clientY - d.y) > 16 || Date.now() - d.t > 900) return;   // moved too much / held too long: not a tap
  const cell = cellAt(e.clientX, e.clientY) || d.c;       // elementFromPoint at the release point
  if (cell) { lastTap = Date.now(); onCell(+cell.dataset.i); }
});
```

Mouse still uses plain `click`.

**Ghost click.** After `pointerup` the browser *also* fires a `click`. If our tap opened a popup, that late click could land on the popup button underneath (for example "Attack"). Fix: a capture-phase listener on the document that swallows any click within 500 ms of a handled tap:

```js
document.addEventListener("click", e => { if (Date.now() - lastTap < 500) { e.stopPropagation(); e.preventDefault(); } }, true);
```

`true` means capture phase: it sees the click before any button does. And the board's own `click` handler returns early in the same window so a tap is never handled twice.

**Cause B: the selected unit is hidden under the bottom sheet.** On a phone, the command sheet is fixed to the bottom and may cover the green dots you need to tap. Fix: `keepVisible(unit)` adds bottom padding equal to the sheet height and scrolls so the selected unit sits above the sheet:

```js
if (cell.bottom > sheetTop - 70 || cell.top < 60) window.scrollBy({ top: cellMid - wantedY, behavior: "smooth" });
```

Lessons: (1) touch is not "mouse with a finger"; (2) test with real touch emulation (`hasTouch`, `isMobile`, an iPhone user agent, `elementFromPoint` to check what is *really* under a point); (3) if you can't reproduce a bug, fix the likely causes and say so honestly, and ask for the one detail (the message text on screen) that would settle it.

### 5.6 Installing it as an app (PWA)

A script (`tools/pwaify.py`) turns any finished page into an installable app without changing the game code. It:

1. Injects `<link rel="manifest">`, theme colour, and iOS meta tags (`apple-mobile-web-app-capable`, status bar style, title, touch icon).
2. Adds CSS that applies **only in standalone mode** (`html.app`): safe-area padding (`env(safe-area-inset-*)`) so nothing hides under the notch or home bar, and hides the site header.
3. Adds a tiny script: registers the service worker; detects standalone (`navigator.standalone` or `display-mode: standalone`); on iPhone Safari (not yet installed) shows a one-time hint "tap Share, then Add to Home Screen".
4. Writes `manifest.json`: name, `display: standalone`, icons (192, 512, maskable 512).
5. Writes `sw.js`, the **service worker**: network-first for pages (so updates arrive), cache-first for static assets, with a version hash of the page so a new build replaces the old cache.

Offline test: load, go offline, reload; the game still opens. The app icon is a pixel-art battle scene (swords, shield, arrows, horse) made with `tools/icon12.py`.

---

## 6. Common mistakes

| Mistake | What goes wrong | Where we avoid it |
|---|---|---|
| `Math.random()` in the engine | Can't replay a battle or reproduce a bug | One seeded generator `S.r` |
| UI logic inside the rules | Can't test, can't reuse for the AI | `BT` has no DOM |
| Teleporting units | Fire, ambush, zone of control need special cases | Step along the path |
| One-shot kills | Battles end too fast | Damage clamp 1-20% |
| `arr.sort(() => Math.random() - .5)` | Biased shuffle | Fisher-Yates |
| Handling `click` only on touch | Missed or ghost taps on iOS | pointerup + swallow click (5.5) |
| Fixed sheet covering the board | Targets unreachable | `keepVisible` |
| Animation blocking game logic | Hard to test, slow | Event queue + `flush` |
| AI stuck on a stale async loop | Two AIs play at once | `G.gen` guard |
| Large image as a PNG per face | Many requests, big size | One packed 960-byte-per-face pack, decoded on demand |
| Forgetting `gen` of the `reach` cache | Old green dots after a move | `G.rc` cleared in `endTurn` / after actions |

---

## 7. Exercises

1. **Easy:** Change `TYPES.knight.mp` from 12 to 10. Play a battle. What changed?
2. **Easy:** Add a terrain row `Swamp` (cost 4, cav 7, atk .9, def .85, fl 0, hi 0). Where else must you add it for it to appear on maps? (hint: `genMap`).
3. **Medium:** Make a strategy `Rain Dance` (cost 2, INT 80+) that switches weather to rainy. Where do `Ee`, `Oe`, `Je` and `et` need entries?
4. **Medium:** Add a roster row to `gendata` (use any unused face id) and check it appears in "Choose generals myself".
5. **Medium:** Use the seed field to replay a battle. Note down the seed of a good map.
6. **Hard:** Give the AI a 2-ply lookahead for attacks (assume the enemy replies with its best attack).
7. **Hard:** Either finish the **flood** strategy (add `flood` to the table and write its tip) or remove all its code.

---

## 8. Glossary

| Term | Meaning |
|---|---|
| **Tuple** | A fixed-order list used as a record |
| **Bitplane** | One bit of each pixel's colour stored in its own array |
| **Palette** | A small list of colours that pixel values point to |
| **Unsharp mask** | Sharpen by adding back the difference between a picture and a blurred copy |
| **Dijkstra** | Shortest path search with different costs per step |
| **Distance field** | A map where every tile stores its distance to some target |
| **Zone of control** | Tiles next to enemies, where you must stop |
| **Greedy AI** | Chooses the best-looking move now, without planning |
| **Event queue** | A list of "what happened" records for the UI to animate |
| **Ghost click** | The extra `click` browsers send after a touch |
| **PWA** | Progressive Web App: a website that installs like an app |
| **Service worker** | A background script that caches files for offline use |

---

## 9. Ideas for later

- Campaign mode: a chain of battles with surviving generals.
- Real generals' special skills (each general has a signature strategy).
- Multiplayer by sharing a seed plus a list of moves (the engine is deterministic).
- Replace sort-based Dijkstra with a binary-heap priority queue.
- Remove or finish the flood strategy.
