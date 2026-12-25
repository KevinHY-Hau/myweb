[[_TOC_]]

# Chapter 31: Sausage Dog Walk, a guided tour of the core code

> **How to read this:** each part says *what it does*, *the key lines*, *what you can change* and *what breaks if you do*.
> **Idea source:** the raycaster method explained in the open-source *tinyraycaster* (walls from a grid map, sprites with a depth buffer). The garden maker, animals, costumes, drawings and code here are my own.
> **Files:** `projects/ch31/game.js` (rules, 3D view, input), `art.js` (all pictures drawn by code: textures, props, dog, sky), `mapgen.js` (garden maker), `body.html`, `game.css`, `meta.json`, `tools/icon31.py`, `pwa/`.

---

## 1. The whole thing in six ideas

- **Idea 1, the world is a grid.** One number per cell: 0 = open, 1 to 7 = a wall type. Most walls are now **low** (flower bed, picket fence, stone wall, low hedge, planter, fountain basin). Only the far tree line is tall.
- **Idea 2, one ray per screen column.** Walk the ray across the grid (the DDA method). A ray that meets a low wall **keeps going** and records the hit, so you see the lawn behind a fence. It stops at a tall wall.
- **Idea 3, the floor is worked out row by row.** A lower row on screen is a nearer floor point. Each pixel looks up its cell and picks lawn (two shades for mowing stripes), gravel, flowers, plaza stone, picnic blanket or water. Walked cells are lighter with a paw print.
- **Idea 4, props and animals are flat pictures with a depth buffer.** Each is scaled by distance and sorted far to near. `zbuf[x]` hides things behind a tall wall; `lowZ[x]` and `lowTop[x]` hide the lower part of things behind a low wall, so a tree still shows above a fence.
- **Idea 5, you are the owner.** The camera is `LEAD = 1.6` cells behind the dog at `CAMC = 0.52` of a wall height (standing eye level). The dog is just another sprite, drawn from behind. If a wall is behind the camera, the lead shortens (`placeCamera`).
- **Idea 6, the sky is a picture wrapped round you.** `PAN` (clouds, sun, hills, far roofs) is looked up by the angle of each column, so it slides as you turn.

## 2. Part A: the garden (`genGarden`)

- The grid has a **6-cell margin** of lawn and trees outside the picket fence, then a tall tree line. Inside the fence: gravel **avenues** every 4 cells and 3×3 **plots**.
- Each plot gets one feature: lawn with flowers, **tree** (oak, blossom, pine), **flower bed**, **fountain** with stone plaza, **picnic set** (parasol, table, chairs) on a blanket, low **hedge** row, **bench**, or **rose planter**. Lamp posts stand at the corners of avenue crossings.
- **Walls vs props:** walls (beds, hedges, basin) are cells in `wm`. Trees, benches, the picnic set and lamps are **props** with a small collision circle (`p.r`); `pb` marks cells they fill so bones, animals and path-finding avoid them. Flowers and outside trees are **deco**: pictures only.
- After building, any lawn the dog could not reach is turned into a flower bed, so **every bone can be reached**. A test walked a path to a sample of cells on all three sizes with the real collision check: 0 blocked.
- Sizes: Small 4×3 plots, Medium 6×4, Large 9×6. **Daily** seeds the maker with the date.
- **Change it:** the list inside `pick([...'lawn','tree',...])` (more of one feature), the avenue pitch `4`, `MARGIN`.

## 3. Part B: the ray (`render3D`)

```js
n = 0; while (n < NH) { step to next grid line; if wm[cell]: record (distance, type, side, texture x); n++; if WH[type] >= 1 break }
draw the recorded hits from far to near:
  base = horizon + CAMC * lineHeight,  top = base - WH[type] * lineHeight
```
- `WH` is the height of each wall type (flower bed .22, fence .34, hedge .5, tree line 2.3). Wall textures are drawn in their **bottom** part, so a low wall just shows that part.
- Pixels with alpha below 128 are skipped: that is how the **gaps between fence pickets** are see-through.
- **Floor under a low wall** is painted with that wall's "top" picture (flowers, leaves, water), because the raycaster does not draw wall tops. It is a cheat that looks right from this height.
- **Fog:** `exp(-distance * 0.05)` mixes each pixel with the haze colour. Walls facing one way are 20% darker so corners show.
- Sprites are **alpha blended** (soft shadows and the lamp glow), not just on/off.
- The picture is drawn into a small pixel buffer (240×150, 320×200 or 480×300; High is the default) and scaled up.
- **A bug worth knowing:** a ray running along the fence passes through many fence cells in a row. With a limit of 6 hits it stopped early and left a one-pixel hole in the scenery. The limit is now 40, and `zbuf` is "infinite" unless a tall wall was really hit.

## 4. Part C: sprites (`add` and the loop after it)

- Turn a world position into screen terms with the camera matrix: `transformY` = depth, `transformX / transformY` = how far left or right.
- Sort far to near, then draw column by column, skipping any column where `transformY >= zbuf[x]`.
- Height is given as a fraction of a wall: squirrel .36, cat .44, person .72, bone .13, oak 2.5, lamp 1.2, bench .38 (`HR` for props).
- A walker is one picture of a person with their costumed dog on a leash. There is a "dog barking" version.

## 5. Part D: the animals and the peace rule

- **Wander:** each animal picks a random reachable cell (breadth-first search within its range) and walks the path. Squirrels are fast with tiny pauses, cats sit 3 to 7 seconds, walkers stroll far.
- **Too close:** if an animal is within its radius **and the line between you has no wall** (`los`), its `near` timer grows. At its fuse time you **bark**: peace falls (15 / 20 / 25 by difficulty), the animal runs or glares, others within 4.5 cells react.
- **Trot** makes the radius 35% bigger (you are louder). The *Nervous* bar is `near / fuse`, so you get a warning before the bark.
- **Calm for 3 seconds** and peace slowly comes back. Steaks give +30.
- **Win:** every free cell visited (a bone in each). Score = bones × 10 + peace × 10 + speed bonus; 3 stars need peace 80+ and at most 1 bark.

## 6. Part E: the dog and costumes (`drawDogBack`, `drawDog`)

- `drawDogBack` draws the dog **from behind**: tail, hind legs, a long body (squashed ellipses stretched upward so it reads as a sausage), ears, collar and the ring the lead clips to. The costume is drawn on the back (bandana knot, hot dog bun and mustard, robot plates and blinking lights, clown jumper and ruffle, pirate shirt and hat, astronaut backpack and helmet).
- Frames 0 to 7 are the walk (legs lift in turn, tail wags), 8 and 9 are standing and wagging, plus a **bark** version (head up, sound arcs). They are drawn the first time they are needed and cached (`dogSprite`).
- The **lead** is a curve from the owner's hand (bottom of the screen) to the collar position, which `render3D` saves in `DOGSCR` when it draws the dog.
- `drawDog` (front view) is still used for the portrait and the dogs that other walkers hold.
- **Add a costume:** one line in `COS`, a branch in `drawDog` and a branch in `drawDogBack`.

## 7. Try it yourself

- Add a leash: stop the dog from getting more than 8 cells from the start.
- Add a sniff button that shows bones through walls for 2 seconds.
- Add a new animal: a copy of one `TYPES` entry, a picture in `art.js`, and a line in `mkEnemy`.
