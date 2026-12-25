[[_TOC_]]

# Chapter 40: 3D Rubik's Cube, a guided tour of the core code

> **How to read this:** each part says *what it does*, *the key lines*, *what you can change* and *what breaks if you do*.
> **Idea:** a twisty cube you can spin and turn in 3D, drawn with the plain 2D canvas and no 3D library. Sizes 2×2, 3×3 and 4×4. Drag a sticker to turn a layer, drag the background to look around.
> **Files:** `projects/ch40/cube.js` (the cube and its turns, no drawing), `game.js` (3D drawing, drag reading, animation, timer, game flow), `tools/rulecheck.js` (proof checks), `body.html` (includes how to use it and a beginner solving guide), `game.css`, `meta.json`, `tools/icon40.py`, `pwa/`.

---

## 1. The six ideas

- **Idea 1, the cube is a list of small cubes.** A 3×3 is 27 "cubies". Each remembers its **position** (whole numbers: 2×index − (n−1), so the middle is 0 and the outside is ±2), where its **three own axes now point**, and the **colour on each of its 6 faces** (−1 means no sticker). Colours never change; only positions and directions do.
- **Idea 2, a turn is just "rotate everything in one layer".** A turn is `{ax, ly, an}`: axis, layer coordinate, and ±1 quarter turn. `cbTurn` finds every cubie whose coordinate on that axis equals `ly` and rotates its position *and* its three direction vectors. A quarter turn about an axis is three lines of integer swaps, so nothing ever drifts.
- **Idea 3, the same engine does every size.** Only the position numbers change with *n*. Face turns (`U D L R F B`) are written as data (axis, side, direction) so that "clockwise as you look at the face" is the same rule for all six faces.
- **Idea 4, proving the turns.** `tools/rulecheck.js` uses facts about the real cube: any face four times is the identity; `R U` repeated returns to solved after exactly **105** times; `R U2 D' B D'` after **1260** (the longest possible order); `R U R' U'` six times is the identity; scramble-then-reverse is solved for 2×2, 3×3 and 4×4; the colours always stay 9 per colour; every beginner-guide move leaves the finished layers alone.
- **Idea 5, 3D with the 2D canvas.** Every face of every cubie is a flat square. For each: build 4 corners in 3D, spin them by the view angles (yaw then pitch), add perspective (`k = D / (D − z)`), skip faces that look away from the camera, then **paint from far to near** (the painter's algorithm) as a black body with a smaller coloured sticker on top. While a layer turns, the cubies in it get an extra rotation by an angle that eases from 0 to 90°.
- **Idea 6, reading a drag.** A drag that starts on a sticker finds the sticker's face direction *n*. Of the four directions on that face (±u, ±w), it picks the one whose *screen* direction best matches your finger, *t*. The layer to turn is then about the axis **n × t** (the right-hand rule), on the layer the sticker is in. A drag on the background spins the view instead.

## 2. The screen

- Fixed 560 × 560 canvas, a soft shadow under the cube, and the drag turn is ignored while another turn is moving, so the picture you see is always the picture used to read your drag.
- Buttons: Scramble, Undo, Solve, Reset, size, look-around, and the 12 face turns. Keys: `u d l r f b` (Shift for anticlockwise), arrows, `z`, `n`.
- **Solve is honest:** it replays every turn backwards, newest first, so it only works from a cube scrambled here. It is not a real solver and never counts as a record.
- Timer starts with the first turn after a scramble and stops when every face is one colour. Best time per size is kept on the device.

## 3. Things to check

- Tested by a bot: the cube engine checks above, and in a browser: a drag turn matches the same button turn, keys, scramble, undo, auto-solve, a full solve with the win box on the 2×2, a 4×4 scramble and solve, and phone-width pages. **Not tested on a real phone.** Check dragging on the stickers first (the page itself must not scroll while you drag on the cube).
- Faces are painted in order of their centres, which is not perfect for every angle; tiny flickers at an edge during a turn are possible.
- Not included: a real solver, sizes above 4×4, and competition scramble rules. The 4×4 guide only says to join the centres and edges first, it does not teach it.
