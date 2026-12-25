[[_TOC_]]

# Chapter 58: Jet Strike, a guided tour of the core code

> **How to read this:** each part says *what it does*, *the key lines*, *what you can change* and *what breaks if you do*.
> **Idea:** a 3D jet shooter inspired by the Asteroids demo of the open-source Jet game engine (mfichman/jet-game-engine, a C++ engine with destructible meshes and fractal ideas). This is my own web game: no code or art from that engine. You fly forward into an asteroid field, shoot rocks that break into smaller rocks, dodge drones, boost, bomb, and beat a boss every third sector.
> **Files:** `projects/ch58/jetsim.js` (every rule: `update(S, dt, input)`), `jetart.js` (the 3D drawing, rock shapes, models, sparks), `game.js` (pad, keys, buttons, sounds, screen), `tools/rulecheck.js` (about 1.7 million checks and bots), `body.html`, `game.css`, `meta.json`, `tools/icon58.py`.

---

## 1. The five ideas

- **Idea 1, the jet stands still and the world flies at it.** The jet is always at depth `z = 0`. Everything else has a `z` (how far ahead) that shrinks by the flying speed each tick. That makes spawning, passing and boosting trivial: boost is just a bigger speed number. Rocks that pass behind (`z < -14`) are deleted.
- **Idea 2, 3D with plain 2D drawing.** A point `(x, y, z)` goes to the screen by dividing by its distance from a camera behind and above the jet: `screenX = centre + x * F / distance`. Triangles are filled flat-shaded (brightness from the angle to a light) and drawn far to near (the painter's method). Far things are blended toward the background colour (fog). No 3D library is used.
- **Idea 3, every rock is different.** A rock starts as a 20-triangle ball, is cut into 80 triangles, and every point is pushed in or out by three layers of waves (big, medium, small), a cheap kind of fractal. The seed picks the waves, so the same seed always gives the same rock, and the shape is cached. Backface culling hides triangles that face away.
- **Idea 4, rock hits are tested along the path, not at a point.** A bullet moves about 2 units per tick but a small rock is about 2.7 units wide, so a point test would let it jump through. Each bullet is tested as a line segment from where it was to where it is against each sphere (`seg`). The checks include 40 seeds of "a small rock dead ahead is always hit".
- **Idea 5, destruction is data.** A rock has a size (0, 1, 2) and hit points (1, 3, 6). Destroying size 2 makes 2 or 3 of size 1, size 1 makes 2 of size 0, size 0 makes nothing. The pieces fly outward from the break. Crashing into a rock hurts you and shatters it with no pieces, so you cannot be hit by the same rock twice.

## 2. How a few parts work

- **Rules and drawing are separate.** `update` writes events (`shot`, `pop`, `hurt`, `pick`, `bomb`, `sector`, `boss`, `dead` ...) into `S.ev`. The screen turns events into sounds, sparks, shake and banners. Because nothing draws inside the rules, a bot can fly 400 seconds in a few milliseconds.
- **Sectors.** Each sector is a distance (1400 + 200 per sector). Reaching it starts the next sector (+20 shield, a bonus) and the flying speed rises a little (up to +30). The end of sector 3, 6, 9 ... spawns the **Dreadnought** instead, and the sector only ends when it dies.
- **Spawning.** Rocks start far away and drift toward where the jet is now (6 in 10) or anywhere (4 in 10). Spawn gaps shrink with the sector down to a floor. Drones start in sector 2. While the boss is alive rocks come 2.6 times less often.
- **Drones** fly in to a hold distance, wander on a timer and fire a bolt aimed at the jet every 1.5 to 2.4 s. After 16 s they fly off sideways. **The boss** moves on slow sine curves, fires a fan of 3 bolts (5 when below half health) and calls 2 drones at two thirds and one third health.
- **Boost** raises speed 60% and drains an energy bar (it needs 15% to start). **Bombs** shatter every rock closer than 95 units, wipe the enemy bolts, damage drones and the boss.
- **Difficulty** changes the shield (120, 100, 90), the damage taken (0.7, 1, 1.3), the spawn rate, the speed and the drone fire rate.
- **Pause** happens by itself when the tab is hidden or the window loses focus.

## 3. Things to check

- Tested by bots: about 1.7 million checks. They cover no tunnelling, splitting, collisions and the invulnerable flash, difficulty damage, pickups, rapid and spread fire, bombs, drones, the boss and sector changes, boost, the jet staying in the box, and 36 full bot runs (12 per difficulty) with no impossible numbers.
- A scripted browser run checked launch, keys, boost, bomb, pause, game over, restart and difficulty buttons, and I looked at screenshots of the rocks, drones, power-ups and the boss.
- **The bot is perfect, so a person will do worse.** It aims straight at the nearest rock and survives about 6 minutes on every difficulty. Real play needs a feel test: tell me if it is too hard or too easy and I will change the numbers (spawn gaps, damage, speed).
- **Not tested on a real phone.** Check that the pad and the three buttons are comfortable for two thumbs, and that the frame rate is fine on your phone (about 2,000 triangles per frame at most).
- There is no saved mid-run state and no online score. Best score and furthest sector are saved on the device.
- Sound is made with the browser's audio and starts after your first tap.
