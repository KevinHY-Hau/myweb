[[_TOC_]]

# Chapter 25: Flying Pig (a flappy-style game)

> **Who this is for:** a junior developer. No need to read earlier chapters, but [Chapter 9](chap9-learning) explains the shared kit.
> **Status:** built and tested: a bot clears 150 gaps on every level (Easy, Normal, Hard, Daily) in 4 runs each; pause, restart, level buttons, end screen, records driven in a phone-size browser. **Not yet tested on a real phone.**
> **Files:** `projects/ch25/{meta.json, body.html, game.css, game.js}`, `tools/icon25.py`.

---

## 1. The big picture

- One tap = one flap. The pig jumps up a little, then gravity pulls it down. Pass between two pillars = 1 point.
- The wing is drawn in code and **moves**: quick up-stroke, slower down-stroke after each tap, and it droops while falling.
- Extras: 🍎 apples (counter), a golden ✨ halo (one free bump), 6 pig colours, 6 hats, 4 obstacle themes, sky that changes by score.
- Levels: Easy, Normal, Hard, and **Daily** (same course for everyone that day).

## 2. Physics: fixed time step

- The game updates in steps of exactly 1/120 s, however fast the screen refreshes. `acc += dt; while (acc >= DT) step(DT)`.
- Why: on a 60 Hz and a 120 Hz phone the jump height must be identical. Otherwise the game feels different per device.
- Numbers: gravity 1500 px/s², flap sets speed to −430 px/s (not "add", **set**, so spamming taps cannot stack).
- Ceiling stops the pig but does not kill it. Ground and pillars kill.

## 3. Collision

- The pig is a circle (radius 13). Pillars are rectangles.
- For each rectangle: find the nearest point on it to the circle centre, then check distance < radius. Circle-vs-rectangle in 3 lines.
- Circle is smaller than the drawing, so near misses feel fair.

## 4. Making sure every course can be flown

- Each new gap centre is picked within ±`delta` of the previous one (Easy 150, Normal 135, Hard 120 px) and kept away from the ceiling and the ground.
- So the next gap is always reachable at the given speed and spacing. The bot test proves it on hundreds of gaps.
- Speed grows with the score, up to +25%.

## 5. Daily run

- `rng.dailySeed('pig')` turns today's date into a number. `mulberry(seed)` gives a random generator that is the same everywhere for that seed.
- Same seed means the same gaps, apples and halos for every player today. The best score of the day is stored with the date, so tomorrow it resets.

## 6. Drawing the pig

- Layers in order: far wing (behind), tail, body, ear, cheek, snout, eye, feet, near wing, hat, shield ring.
- Wing angle is a function of **time since last flap** (`flapT`), so the animation needs no extra state.
- Body tilts with vertical speed. Eye blinks every few seconds.

## 7. Testing

- `KIT.hook` exposes `G`, `step`, `flap` so a script can play without a screen: the bot flaps when the pig is below the lower edge of the next gap minus a margin.
- Results: 150 points on all levels, 4 runs each.

## 8. Ideas to extend

- Moving gaps, a boss pillar every 50 points, a shop for hats bought with apples, online daily leaderboard.
