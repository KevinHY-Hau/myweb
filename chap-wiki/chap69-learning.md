[[_TOC_]]

# Chapter 69: Brick Island (3D block building)

> **Idea:** a block-building sandbox like the famous one, but every block is a **moulded plastic toy brick** (no studs). You start on a random island with a cottage, trees and flowers. Walk or fly, break and place bricks, plates, slopes, round bricks, cones, arches, wall panels and flowers in 19 colours (including see-through glass and water). In the **workshop** you design your own pieces from 3D shapes.
> **Files:**
> - `chap69/index.html`: one module script with the world, the meshes, the player, the input and the workshop.
> - `three.module.min.js` and `addons/environments/RoomEnvironment.js`: three.js (MIT), loaded through an **import map**, so the code can say `import * as THREE from 'three'` with no build tool.
> **Before this:** Chapter 66 (three.js scenes), Chapter 31 (grid ray casting), Chapter 54 (a world as typed arrays).

---

## 1. How to play

- **On a computer:** click to capture the mouse, move with WASD, Space to jump. Fly on and off; while flying, Space goes up and Shift or C goes down.
- **On a phone:** the left side is a move stick, the right side looks around, a quick tap places, a long press breaks.
- **Building:** pick a shape and a colour, aim, and place. A see-through copy shows where the brick will go.
  - Slopes, arches and panels turn to face you; R (or ⟳) adds a quarter turn.
  - Q copies the shape and colour of the brick you look at.
- **Help:** H (or ❓) shows every control.
- **Breaking:** knocks a brick out with a burst of plastic bits. Under the sea line, the hole fills with water if water is next to it.
- **Options:** time of day (day / sunset / night with stars), view distance, shadows, look speed, invert.
- **Saving:** everything is saved on the device. A new island keeps your workshop pieces.

## 2. The world is three byte arrays

- **The world:** 96 × 40 × 96 cells (368,640). Each cell is stored in three `Uint8Array`s:
  - `SH`: the shape (0 = empty);
  - `CO`: the colour;
  - `RO`: the turn (0 to 3 quarter turns).
- **One cell is one number:** `idx = (y × 96 + z) × 96 + x`, so a cell is one array read.
- **Saving is tiny:** the island comes from a **seed**, so the save is the seed plus the list of changed cells (`edits`), your workshop pieces placed in the world, your position and settings. A fresh island with a few hundred changes is a few kilobytes.

## 3. How the island is made

- **Height from noise:**
  - value noise at four scales is added up (fractal noise, "fbm");
  - it is multiplied by an **island mask** that falls smoothly to zero towards the edge (with a little noise, so the coast is not a perfect circle);
  - a second noise adds a few hills and peaks.
- **Layers by height:** black bedrock, dark grey stone, brown earth, then a top that depends on height: sand near the sea, grass, light grey rock, and white snow on the peaks.
- **Water:** every empty cell up to the sea line is a water brick.
- **A flat lawn near the middle,** with a cottage (white walls, glass windows, an arched door, a red roof) and flowers.
- **Elsewhere:** trees, flowers and small rocks, picked by a seeded random number per grass cell.
- **Check (run for this page):** the default island fills 107,298 of the 368,640 cells.

## 4. Shapes from three small builders

- **Every shape lives inside one cell** and is made from:
  - `extrude`: a 2D profile pushed along an axis. Bricks, plates, slopes, inverted slopes, cheese slopes, wall panels.
  - `lathe`: a profile spun round the centre. Round bricks, cones, flower stems.
  - `flatPoly`: flat faces, for the arch and curved slope.
- **Each shape also lists collision boxes** (`box`). A slope is three stepped boxes, so you can walk up it.
- **Turning:** a turn rotates every point and normal by quarter turns. Tables are made once for each shape and turn (`BOX`, `SIDE_ROT`, `FACING`).
- **The moulded look without studs:**
  - one small texture with a soft dark seam round its edge goes on every face, so each brick reads as its own piece;
  - an environment map (`RoomEnvironment`) gives the plastic its shine;
  - each brick's colour is nudged by ±3% from a hash of its cell, so walls don't look flat.

## 5. Fast meshes: chunks, hidden faces, ambient occlusion

- **Chunks:** the world is cut into 16 × 16 columns (36 chunks). Each chunk is **one mesh** for solid bricks and one for see-through ones (glass, water), so the scene has about 72 draw calls, not 100,000.
- **Only rebuild what changed:** placing or breaking a brick marks its chunk (and its neighbours, if it is on an edge) as dirty, and only those are rebuilt.
- **Hidden faces are skipped:** a face that touches a full solid brick is never seen, so it is not emitted. Glass next to the same glass also hides its shared faces.
- **Ambient occlusion:** each corner of a face is darkened by how many solid neighbours touch it (0, 1, 2 or 3 → 100%, 80%, 66%, 54%). That gives the soft shadow in corners that makes block worlds look solid. The values are baked into vertex colours, so they cost nothing to draw.

## 6. Walking, aiming, placing

- **The player is a box** 0.6 wide and 1.7 tall. Movement is done **one axis at a time** (`moveAxis`): move along x, push out of anything hit; then y; then z.
  - This simple trick lets you slide along walls instead of sticking.
  - **Step-up:** a sideways hit lower than 0.56 lifts you on top, so plates and slopes can be walked over without jumping.
- **Aiming is a grid ray walk** (the same DDA idea as the Chapter 31 raycaster):
  - from the eye, step to the next cell boundary on x, y or z, whichever is nearest, up to 7 cells;
  - the first non-water brick is the target, and the side you crossed is the face normal.
- **Placing:**
  - the new brick goes in the cell next to that face, turned towards you (`faceRot` picks the nearest of the four directions);
  - it is refused if it would overlap your own box, or if a flower has nothing under it.

## 7. The workshop: your own pieces

- **A piece is up to 5 × 5 × 5 bricks,** made of shapes that may overlap: cube, cuboid, cylinder, cone, triangular prism, hemisphere, sphere, square pyramid, tetrahedron, wedge, hexagonal prism, half cylinder and ring.
- **Stored as data:** each part has its type, position, size, colour and how it is tipped. The saved list of pieces is kept separately from the island.
- **In the world:**
  - a piece covers several cells, each holding a special shape number (`CUS`) that points back to the placed piece;
  - breaking any of its cells removes the whole piece;
  - collision uses the box round each part.
- **Pictures for the brick bar** are drawn with a small second renderer, so every piece has its own thumbnail.

## 8. Common mistakes

- **One mesh per brick.** 100,000 meshes will not run. Merge by chunk.
- **Rebuilding the whole world on every edit.** Only dirty chunks.
- **Moving the player on all axes at once.** Corners trap you and you shake against walls. Resolve one axis at a time.
- **Drawing see-through bricks with the solid ones.** Glass must be drawn after the solids, in its own mesh, or what is behind it disappears.

## 9. Exercises

1. Add a "copy" tool: pick a box of cells and paste it somewhere else.
2. Add simple flowing water: a water brick placed above air spreads down and out, a few cells per second.
3. Export your build as a `.obj` file, using the same faces the chunk builder makes.

## 10. Honest limits

- The world is fixed at 96 × 96 × 40. There are no infinite worlds and no caves.
- Not tested on a real phone. Check the tap-to-place and long-press-to-break timing first, and try view distance "near" if it is slow.
- The idea mixes block-building games with classic plastic toy bricks. The brick shapes, island, look and code are original, and the bricks deliberately have no studs.
