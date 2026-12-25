[[_TOC_]]

# Chapter 27: Jet Racer, a guided tour of the core code

> **How to read this:** each part says *what it does*, *the key lines*, *what you can change* and *what breaks if you do*.
> **Idea source:** the road trick is the classic arcade method explained in Jake Gordon's open-source *javascript-racer*. The car and jet drawings, jump, traffic and code here are my own.
> **Files:** `projects/ch27/game.js` (one file: track, rules, drawing, input), `body.html`, `game.css`, `meta.json`, `tools/icon27.py`, `pwa/`.

---

## 1. The whole thing in four ideas

- **Idea 1, the road is a list of flat strips.** Each strip ("segment") is 200 units long and has a height `y` and a `curve`. The track is just ~2000 of them in a row.
- **Idea 2, projection fakes 3D.** Far strips are small and high on screen, near strips are big and low. One formula (`scale = cameraDepth / distance`) does it all.
- **Idea 3, draw far to near, and hills hide things.** Keep `maxy` (the highest screen row drawn so far). A strip that would land below it is behind a hill: skip it.
- **Idea 4, jump = height vs height.** The car has a jump height `jy`. A traffic car has a roof height `CAR_H`. If `jy > CAR_H` while you overlap, you fly over. Otherwise you crash.

---

## 2. Part A: building the track (`buildTrack`)

```js
addRoad(enter, hold, leave, curve, y)   // ease the bend in, hold it, ease it out
```
- A **straight** is `addRoad(.., .., .., 0, 0)`. A **bend** has `curve` ±2..7. A **hill** has `y` ±25..70 (in segments of height).
- Sections are picked at random from a **seeded** generator (`KIT.rng.mulberry(seed)`), so *Easy/Normal/Hard* are always the same track, and *Daily* uses the date as the seed.
- The end of the lap slopes back to `y = 0`, so lap 2 joins lap 1 with no jump.
- **Change it:** the probabilities in the `if (k < .18)...` chain, or `len` and `curve` in `LEVELS`.
- **Careful:** if the lap does not end at height 0 you get a cliff at the finish line.

## 3. Part B: projecting to the screen (`project`, `draw`)

```js
scale = CAMD / camera.z            // far = small
screen.x = W/2 + scale * camera.x * W/2
screen.y = H/2 - scale * camera.y * H/2
```
- `CAMD = 1 / tan(fov/2)`: a wider field of view makes the world look more stretched.
- **Curves:** while looping over strips, `x += dx; dx += segment.curve`. Each strip is pushed sideways a little more than the one before, so the road *bends* with no real 3D.
- **Fog:** `1 / exp((n/N)^2 * FOG)`, a see-through sky-coloured rectangle over far strips.
- **Draw distance** (`st.dist`, 100 / 160 / 240) is how many strips to process. Fewer = faster on a slow phone.

## 4. Part C: driving (`step`)

- Fixed time step `1/60` s, with an accumulator (same as Chapters 25).
- `x` is sideways position: road edges are ±1. Steering speed grows with speed.
- **Centrifugal push:** `x -= dx * speedPercent * segment.curve * CENTRI`. Bends push you outward, so you must steer.
- **Off road** (`|x| > 1`): slower, and roadside sprites can hit you.
- **Speed:** gas adds `ACC`, brake subtracts, otherwise it coasts down. Max is `MAXV = 12000` (that is one segment per frame).

## 5. Part D: traffic (`updateCarOffset`)

- Each car has `z` (along the road), `offset` (sideways) and its own `speed` (a quarter to two-thirds of your top speed).
- Cars **look 20 segments ahead**. If a slower car is in the way of another car, it steers away by `1/i * speedDifference`, so near problems get a stronger push.
- Cars live in a per-segment list (`segment.cars`), so the collision test only looks at the **one strip under you**.

## 6. Part E: the jump (the new idea)

```js
jump():   air = true; jv = 2900                 // jets push up
step():   jv -= GRAV*dt; jy += jv*dt             // gravity pulls down; land when jy <= 0
car test: if (jy > CAR_H) -> "JUMPED!"  else if (speed > car.speed) -> crash
```
- Flight time is ~1.1 s and the peak is ~800. You are above the roof line (`CAR_H = 430`) for ~0.74 s, which is ~3000 to 6000 road units at normal closing speeds. So the timing window is generous.
- **You can land on a car.** The test runs every frame, so if you come down while still overlapping, it is a crash ("LANDED ON A CAR!").
- Jumping also clears short scenery (bushes, rocks), not trees.
- In the air steering is 70% and a speed gauge on the right shows height.
- **Change it:** `JV` (jump power), `GRAV`, `CAR_H`. Bigger `CAR_H` = harder to clear cars.

## 7. Part F: the car, jets and air (`drawCar`, particles)

- The car is drawn **in code** from rounded rectangles and polygons, 100 units wide, so one function draws any size. Traffic cars are the same drawing in 7 colours, painted once into hidden canvases with `KIT.cache`.
- **Jets:** each exhaust gets a radial gradient (white core, blue, orange, clear). Its size flickers with `Math.random()` and grows with gas and when airborne.
- **Air:** every ~0.03 s each pipe throws a small white puff that drifts outward and grows while it fades. On take-off a burst of 26 puffs blows down and out. When you land, dust puffs kick out sideways.
- **Speed lines:** thin white streaks at the screen sides, more of them the faster you go and while airborne.
- The shadow stays on the road and shrinks as you rise (`1 - jy/1400`).
- **Change it:** colours in `PLAYER` and `PALS`, puff rate (`G.puffT`), flame size (the `8 + fl * 26` line).

## 7b. Part F2: scenes and maps (new in version 2)

- **Scene = the look.** `SCENES` holds sky colours, fog colour, ground colour, road colours, two background layers and which scenery to plant: *Meadow*, *City* (buildings with lit windows, lamps, skyline), *Sunset coast* (forest on the left, a beach with palm trees and the sea on the right, a low sun, warm tint and moving light rays drawn with `globalCompositeOperation = 'lighter'`; the beach and sea are two extra strips drawn beside the road in `drawSegment`) and *Hills & cliffs* (layered rock walls, snowy peaks).
- **Map = the road shape.** `TRACKS` (Green Loop, Twisty, Big Hills, Daily) set the seed, length and how strong curves and hills are. **Level** (Easy/Normal/Hard) sets traffic and multiplies the curves.
- Scenery uses its **own random stream** (`r2`), so any scene on the same map has the *same road and traffic*.
- Best times are saved per map and level (`bk()` = `track:level`).
- **Wheel air:** while flying, `wheelPuff` fires small downward puffs from four spots under the car (`WHEELX`), plus pale cones under each wheel; low over the ground, dust blows out sideways.
- **Bug fixed:** the draw-distance menu stored text but the code kept turning it into a number, so the menu reset itself. Option values are now text and are only converted when read (`DIST()`).

## 7c. The car (version 3)

- Redrawn as a low wide sports car: big rear wing, full-width red light bar, number plate, diffuser with **four exhaust pipes**, wide tyres. `drawCar(g, cx, by, w, pal, o)` still takes a palette `{hi, lo}`, so any colour works and the dark parts are made with `shade(lo, .55)`.
- The player's colour is `st.car` (default silver) chosen with the round swatches (`CARCOLS`). Traffic uses the same drawing in other colours.
- Pipe jets and air puffs come from the four pipes (`PIPES`); jump air comes from four spots under the wheels (`WHEELX`).
- **Thin-line fix:** each road strip is drawn one pixel taller, and the grass rectangle is no longer taller than the road, so no light hairlines show between strips.

## 8. Part G: rules, laps and medals

- 3 laps. `dist` counts distance driven (crash push-backs do not count), so `lap = floor(dist / trackLen) + 1`.
- **Medal:** `par = 3 * trackLen / (MAXV * 0.8)`. Gold if you beat par, silver within 12%, bronze within 28%.
- Best time is saved per level in the browser.
- Crashes have a 0.4 s cooldown for sound and shake so one bump is one bump.

## 9. Controls and settings

| Input | Action |
|---|---|
| ← → / A D | steer |
| ↑ / W | gas (or turn on **Auto gas**) |
| ↓ / S | brake |
| Space / tap the picture / JUMP button | jump |
| P / R | pause / restart |

On a phone, hold the ◀ ▶ buttons and tap anywhere on the picture to jump.

## 10. Testing (what was done)

- A bot drives all three levels: it finishes 3 laps, jumps clear cars (21 clean jumps on Easy), crashes are counted.
- Screenshots show the car, jets, air puffs, speed lines and the car passing over a traffic car.
- Not tested: a real phone.

## 11. Common mistakes

- Forgetting `% segments.length` when reading a segment: crash at the lap end.
- Using the screen `y` of a segment *before* projecting it this frame: flicker.
- Making `CAR_H` bigger than the peak jump height: you can never clear a car.
- Setting `maxy` from a skipped strip: the road then has holes.

## 12. Exercises

1. Make a "turbo jump": hold Space longer for a higher jump.
2. Add a boost pad on the road (a coloured strip that sets `speed` to `MAXV`).
3. Add a police car that chases you.
4. Add rain: more particles, and lower grip (`CENTRI`).
5. Change the sky and colours for a night race.

## 13. Glossary

- **Segment:** one flat road strip.
- **Projection:** turning a 3D point into a screen point.
- **Clip (`maxy`):** the lowest-drawn screen row, so hills can hide the road behind them.
- **Closing speed:** how fast you approach a slower car.
- **Fixed time step:** the game always advances in 1/60 s pieces.
