[[_TOC_]]

# Chapter 67: Downhill Pixels (retro skiing)

> **Idea:** a retro pixel-art ski game seen from above. Dodge trees, rocks and other skiers, hit ramps for spins, flips and grabs, and make the crowd raise their phones and flash photos. Dress your skier in a wardrobe of sunglasses, jackets and hats.
> **Files:** one page, `chap67/index.html`, in three parts:
>
> | Part | What it does |
> |---|---|
> | `SK` (sim.js) | every rule; no drawing, no sound; bots run it in Node |
> | `ART` (art.js) | all pixel art drawn by code, so any skier can wear anything |
> | the screen code | drawing, synthesised sound and chiptune music, controls, menus, demo run |
>
> **Before this:** Chapter 27 (endless runner), Chapter 58 (rules that report events), Chapter 54 (bots that play the real rules).

---

## 1. How to play

- **Controls:**

| Key | On the snow | In the air |
|---|---|---|
| ← / → | steer | spin |
| ↓ | tuck (faster, turns slower) | flip |
| ↑ | brake | flip the other way |
| Space | | grab |

- **Endless run:** 3 lives (5 on Easy). An extra life every 2,500 points.
- **Race:** 1,500 m, 2,500 m or 4,000 m to a finish line with a crowd.
- **Points:**
  - spins (180, 360 … up to 1080 and more), flips and grabs;
  - combos for tricks in a row;
  - a bonus for a clean "stomp" landing;
  - **close calls** (passing a tree or skier very near at speed);
  - photos taken by the crowd.
- **Land badly** (more than 70° of spin or 60° of flip off) and you **bail**.
- **Other skiers:**
  - three kinds: beginners, intermediates and experts;
  - they steer round things, try ramps and tricks, sometimes wobble and fall;
  - a fallen skier is a new obstacle, and can knock others over.
- **The slope:** a new one every run, or a **daily slope** that is the same for everyone today (the seed is the date).

## 2. How the slope is made

- **Units:** 8 px = 1 m. `x` across the slope, `y` down the hill, `z` height for jumps.
- **Chunks:** the hill is cut into 160 px chunks.
  - `ensure()` builds the chunks just ahead and drops the ones far behind, so the slope is endless but memory stays small.
  - Each chunk has its own random generator seeded from `(run seed, chunk number)`. A chunk rebuilt later is identical, and the daily slope is the same on every phone.
- **What a chunk holds:**
  - trees lining both edges;
  - trees and rocks in the run, getting **denser with distance** (difficulty grows without a level system);
  - sometimes a ramp (small or big). Obstacles round a ramp are cleared, and spectators stand beside it.
- **Queries:** `query(w, y0, y1, kind)` returns only the things in nearby chunks, so collision checks look at a handful of objects, not the whole hill.

## 3. Skiing and jumping

- **On the snow:**
  - steering turns towards a target angle at a limited rate (slower in a tuck);
  - top speed grows gently with distance (`172 + 80 × (1 − e^(−dist/1400))`), is 22% higher in a tuck, and drops when you ski across the slope;
  - braking cuts it to 42%.
- **Collisions:** simple boxes (`boxHit`): half-width and half-depth, no circles or rotation needed for a top-down view.
- **Jumps:** crossing a ramp's lip at more than 55 px/s launches you upward (`vz = (62 + 0.5 × speed) × ramp power`). Gravity is 430 px/s². Spin and flip rates follow your keys.
- **Landing assist:** near the snow, a small spin or flip error is eased back to a clean angle. Real players feel "I landed that" more often, without making it automatic.
- **Scoring a landing:**
  - points for spins, flips, grab time and air time;
  - a multiplier when you mix trick types;
  - combos add 25% per trick in a row (up to 8);
  - a sloppy landing keeps only 40% and slows you.
- **Trick names** are built from the numbers, for example `BACKFLIP + 720 + GRAB` or `180 SWITCH` (landing backwards).

## 4. Other skiers and the crowd (simple AI that looks alive)

- **Each skier looks ahead** every 0.22 s. It tests 7 directions (straight, then wider and wider), samples points along each line, and takes the clear one nearest its current heading. Experts also look for ramps.
- **Skill differs by kind:** how often they look, how fast they go, how often they wobble (more when crowded), and how risky their tricks are.
- **States:** `ski → wob → fall → lie → getup → ski`, plus `air`. A short safe time after getting up stops chain falls.
- **Spectators:**
  - raise phones when you are near and in the air or just landed;
  - after a good landing, the ones holding phones flash a photo at random small delays, so it sounds like a crowd, not one click;
  - each photo adds points and is counted.

## 5. Pixel art by code (ART)

- **The skier is drawn pixel by pixel** from small shape rules, in a 30 px figure. Colours come from palettes: 6 skin tones, 7 hair, 12 jackets, 8 trousers, 6 skis. Glasses, hats and jacket styles are separate drawing pieces.
- **Every combination works** because nothing is a fixed picture. 9 glasses × 8 jacket styles × 12 jacket colours × … gives thousands of looks, and the other skiers get random ones.
- **Crisp scaling:** the game draws at 448 × 252 and is scaled up by whole numbers with smoothing off. Pixels stay square and sharp.
- **Extras:**
  - snow from a small repeating tile;
  - ski trails as lines of pixels;
  - an optional "old TV" scanline filter.
- **Sound and music are synthesised:**
  - ski hiss and wind are filtered noise, louder with speed;
  - a short chiptune loop plays faster as you speed up;
  - landing "dings" rise in pitch with the trick tier;
  - the camera shutter sound is rate-limited, so a flash storm doesn't become noise.

## 6. Bots and checks

- **An autopilot** (the same look-ahead idea as the other skiers) plays the real rules. It drives the start-screen demo and the tests. A smoothed version holds each steer for at least 0.35 s, so the demo looks human.
- **Run for this page** (10 bot runs per difficulty, endless mode, at most 3 minutes each):

| Difficulty | Distance | Score | Crashes | Tricks | Photos |
|---|---|---|---|---|---|
| Easy | 3,943 m | 23,921 | 3.9 | 27.5 | 96 |
| Normal | 3,792 m | 25,583 | 5.5 | 28.2 | 99 |
| Hard | 4,421 m | 32,398 | 6.7 | 34.6 | 99 |

- Hard has faster skiers, so the bot goes further and scores more, but it crashes more.
- **Race:** a 2,500 m race on Normal took the bot 110 s with 4 crashes.

## 7. Common mistakes

- **Generating the whole slope at the start.** It is endless, so it must be made in chunks, and old chunks must be dropped.
- **One random generator for everything.** If the order of calls changes (for example a skier spawns earlier), the whole slope changes. One seed per chunk keeps the course fixed.
- **Scaling pixel art by 1.5.** Pixels become uneven. Use whole-number scales.

## 8. Exercises

1. Add slalom gates for the race mode, with a time penalty for a missed gate.
2. Add a "photo album" that saves the best trick of the run as a small picture.
3. Give experts a racing line: they aim for the next ramp much earlier.

## 9. Honest limits

- The bot avoids obstacles perfectly and is not tuned to play like a person. Real difficulty needs a human feel test.
- Not tested on a real phone. Check the on-screen buttons for steering and tricks first.
- The daily slope uses the phone's local date, so players in different time zones may see a different "today" for a few hours.
