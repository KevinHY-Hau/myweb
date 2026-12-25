[[_TOC_]]

# Chapter 66: Banner Plane (3D flight)

> **Idea:** fly a small propeller plane over a random 3D city while towing an advertising banner with your own text. Take off from a runway, fly between towers, land again. Day, sunset or night with lit windows. You can also **load your own 3D city model** (GLB, glTF, OBJ or a zip) and fly over that.
> **Files:** one page, `chap66/index.html`, in three parts:
>
> | Part | What it does |
> |---|---|
> | `FS` (flight.js) | the flight physics, no drawing, tested in Node |
> | `CG` (city.js) | the random city and the **height grid** used for crashes, no drawing |
> | the screen code | three.js scene, plane model, banner, controls, instruments, model loader |
>
> three.js (MIT licence) is included in the page, so nothing loads from outside.
> **Before this:** Chapter 7 (three.js without a build step), Chapter 58 (3D ideas), Chapter 25 (a fixed time step).

---

## 1. How to play

- **Controls:**

| Action | Keys |
|---|---|
| More / less power | Shift / Ctrl, or the slider on a phone |
| Bank | A / D |
| Pitch | S pulls the nose up, like a real stick. A setting swaps it to "W = nose up". |
| Rudder | Q / E |
| Flaps (3 steps) | G |
| Brakes | B |
| Camera | C: side view, behind, cockpit, free camera |

- **On a phone:** a pad, a power slider and hold buttons. A setting also lets the mouse steer.
- **Easy mode (default):** the wings level themselves, and the nose never goes higher than the speed can hold, so you cannot stall.
- **Realistic mode:** the plane does only what you tell it.
- **Crashes:** hitting a roof, the ground or a wall, or a landing that is too hard, too tilted or nose-first.
- **Options:**
  - city size (1 km to 7.5 km across), start on the runway or in the sky;
  - wind and bumps (calm / light / strong), instrument units, top speed;
  - banner on or off, its text and colours.

## 2. The flight model (FS), in plain words

- **The plane's state:** position `p`, velocity `v`, a **quaternion** `q` for which way it points, and spin rate `w`.
  - A quaternion is 4 numbers that describe any rotation with no "gimbal lock" (the problem where two axes line up and the plane can't turn).
  - `rot(q, v)` turns a vector from plane coordinates to world coordinates; `rotInv` goes back.
- **Small steps:** each frame is cut into steps of at most 1/120 s (`step` calls `sub` several times), so fast changes stay stable.
- **Air:** the airflow is the plane's velocity minus the wind (plus gusts made from a few sine waves). From that come:
  - **angle of attack** `α` (how steeply the wing meets the air) and sideslip `β`;
  - **lift** `L = ½ρV² × S × CL`, where `CL` rises with `α` until the **stall angle** (0.28 rad, about 16°), then drops;
  - **drag** `D = ½ρV² × S × (CD0 + k × CL²)`: the second term is the drag that lift itself costs.
- **Thrust:** a propeller gives strong push when slow (static thrust) and less as speed rises (power ÷ speed). The page finds the engine power for the top speed you pick with a **binary search** (`pwrFor`).
- **Wheels:** three wheels (nose and two mains). Each is a spring and damper pushing up when below the ground, with rolling friction, brakes on the mains, and nose-wheel steering that fades with speed.
- **Crash tests:** six "hull points" (nose, wing tips, tail, top) are checked against the height grid every step. The first wheel touch is remembered and judged: sink rate over 5.5 m/s, roll over 0.6 rad or nose-down means a hard landing.
- **Easy mode is a small autopilot:**
  - the stick asks for a **bank angle**, and a controller turns the plane towards it;
  - pitch is limited by speed;
  - near the stall the nose is pushed down;
  - a bank turns the plane by itself (a "coordinated turn": `turn rate = g × tan(bank) ÷ speed`).
- **Checks (run for this page, in Node):**
  - At the default power, top speed in level flight is **117 kt**.
  - Full power from a standstill, pulling up at 55 kt: easy mode lifts off at **73 kt after 14.6 s**; realistic mode at **77 kt after 15.9 s**. Neither crashes.

## 3. The city and the height grid (CG)

- **Seeded:** the same seed gives the same city.
- **Layout:**
  - a square grid of blocks (56 m plus 12 m roads); some blocks are parks with trees;
  - a **downtown** placed a little off-centre: building height follows a bell curve from it, so towers cluster in the middle and houses sit at the edge;
  - tall towers sometimes get a narrower top section or a mast.
- **Size:**

| City | Building boxes | Tallest |
|---|---|---|
| Tiny (1 km) | 1,000 | 289 m |
| Medium (2.4 km) | 5,553 | 260 m |
| Giant (7.5 km) | 54,737 | 291 m |

- **One mesh for the whole city:** every box becomes 5 quads (4 walls and a roof) in **one** geometry, with window texture coordinates scaled to real metres. One draw call instead of thousands keeps it fast. Night uses a second texture of lit windows.
- **The height grid answers one question fast:** "how high is the highest roof or ground at (x, z)?"
  - It is a flat array of cells (6 m for the random city). Each building raises the cells it covers.
  - Crash tests, wheel contact and the banner touching roofs all use it, with no 3D maths.
- **An airport west of the city:** a 1 km runway on flat, empty ground, so take-off is always possible.

## 4. Your own 3D city

- **Formats:**
  - **OBJ:** read as text.
  - **GLB / glTF:** read with three.js's loader. A glTF's separate `.bin` and picture files are served to the loader as temporary `blob:` addresses.
  - **ZIP:** a small hand-written zip reader. It finds the "end of central directory" record, walks the file list, and unpacks each file with the browser's own `DecompressionStream('deflate-raw')`. No zip library needed.
- **Fitting:**
  - the model is turned if its "up" is Z;
  - it is scaled to the chosen width (1.5 km to 12 km, or as saved);
  - it is centred and sat on the ground;
  - plain models get gentle colours (low flat areas blue-grey like water, the rest light grey).
- **The collision map:**
  - every triangle is rasterised into the height grid (`Grid.tri`): for each covered cell, the height of the triangle at that point (barycentric coordinates), with a small tolerance so thin gaps don't leak;
  - this runs in **12 ms slices per frame** with a progress bar, so a model with a million triangles does not freeze the page.
- **Then:** a runway and airport buildings are added to the west, the runway cells are forced flat, and the flight restarts there.

## 5. The banner (a rope you can see)

- **A chain of 31 points:** 12 rope segments, then 18 banner segments. This is **Verlet integration**:
  - each point remembers where it was, and moves by "where it is minus where it was" (its velocity), plus gravity, times a damping factor;
  - then 4 passes pull each point back to the right distance from the one before it.
- **The first point is glued** to the plane's tail hook, so the rope trails naturally in turns and climbs.
- **No point may go below the height grid,** so the banner drags over roofs instead of through them.
- **The banner surface** is a strip of quads built from the points, with a flutter of two sine waves that grows with speed.
- **The text** is drawn onto a 2048 × 256 canvas, shrunk until it fits, and used as a texture. The back face uses a mirrored copy, so the text reads correctly from both sides.

## 6. Common mistakes

- **Euler angles for a plane.** Pitch, roll and yaw stored as three angles break when the nose points straight up. Quaternions don't.
- **A collision test against thousands of 3D boxes.** Too slow on a phone. A height grid turns it into one array read.
- **Parsing a big model in one go.** The page freezes. Slice the work across frames.
- **Forgetting the wind in the airflow.** Lift and drag come from the speed through the air, not over the ground.

## 7. Exercises

1. Add a "fly through the hoops" mode: rings placed between towers, timed.
2. Show a landing score from the touchdown numbers (sink rate, roll, distance from the runway centre line).
3. Let the banner snap if you pull more than a set g-load.

## 8. Honest limits

- The flight model is a simplified light-aircraft model tuned to feel right, not a certified simulator. There is no engine torque or propeller wash.
- The giant city (54,000 boxes) is heavy for phones.
- Models from the internet can be huge or oddly scaled. The page refuses files with no meshes, but a strange model may still give an odd collision map.
- Not tested on a real phone. Check the pad and power slider first.
