[[_TOC_]]

# Chapter 32: Space Invaders, a guided tour of the core code

> **How to read this:** each part says *what it does*, *the key lines*, *what you can change* and *what breaks if you do*.
> **Idea source:** the classic 1978 arcade shooter genre (marching grid of aliens, bunkers that wear away, a mystery saucer). The alien drawings, weapons, sounds and all code are my own.
> **Files:** `projects/ch32/game.js`, `body.html`, `game.css`, `meta.json`, `tools/icon32.py`, `pwa/`.

---

## 1. The six ideas

- **Idea 1, only the corner moves.** Aliens live in a grid (`F.alive[row*cols+col]`). The formation has one corner `(ox, oy)`. Each alien's place is `ox + col*pitchX`, `oy + row*pitchY`. Moving 100 aliens = changing two numbers.
- **Idea 2, two styles, one engine.** `cfgFor(style)` returns sizes: Classic has big blocks (`px = 3.2`), New style multiplies by `k` (0.25 = 75% smaller, 0.5 = 50% smaller). Everything else reads `cfg`, so the rules do not change, only the numbers.
- **Idea 3, my own alien art as text.** `BITS` holds 3 designs x 2 frames as 10x8 strings of `X` and `.`. `RUNS` turns each row into horizontal runs once, so drawing an alien is a handful of `fillRect`s with no images.
- **Idea 4, stepped vs smooth.** Classic: a timer decides when the whole formation hops 6px (faster when fewer aliens are left, and the four-note "march" sound plays on each hop). New: `ox += dir * speed * dt` every frame.
- **Idea 5, fast shots move in small sub-steps.** A laser at 760 px/s moves 12px per frame, more than a tiny alien is tall. So each shot is moved in steps of at most 3px and checked for a hit at each step. Without this, shots would skip over aliens. `pad` also makes the hit area a little bigger than the picture for the tiny aliens.
- **Idea 6, weapons are data plus one switch.** `WEAP` lists name, ammo, cooldown, colour and letter. `fire()` has one branch per weapon that creates bullets with a type (`n l b h r`). `stepPB()` moves and tests each type.

## 2. Part A: the weapons

| Weapon | What `fire()` makes | What happens on a hit |
|---|---|---|
| Normal gun | 1 bullet. Classic: only one in the air. New: cooldown 0.24s | kills one alien |
| **L** Tri-laser | 3 bullets at angles 0 and +/-30 degrees (`vx = sin(a)*760, vy = -cos(a)*760`) | pierce 2 aliens, bounce once off a side wall |
| **B** Bomb | slow bullet (250 px/s) | `explode(x, y, 70)`: kills every alien within the radius |
| **H** Homing x3 | 3 missiles, start angled -0.55, 0, +0.55 rad | each steers toward its own target (`b.ang += clamp(diff, +/-7*dt)`), picks a new one if the target dies; small blast |
| **R** Rocket | starts slow then accelerates to 780 px/s, smoke trail | `explode(x, y, 46)` |

- Power-ups: **F** rapid fire (halves cooldown for 10s), **S** shield (absorbs one hit, 15s), **Z** freeze (aliens stop for 4s), **+** extra life.
- Weapons have **ammo** (laser 18, bomb 6, homing 8 volleys, rocket 10). At 0 you go back to the normal gun. Picking the same weapon again adds ammo.
- **Drops are New style only.** Classic is plain shooting. In New style each kill rolls 7% (many aliens) and diving aliens 12%. `dropKind()` picks by weights (`DROPS`). The saucer always drops one. Capsules fall at 88 px/s and are caught by touching the ship.
- **Change it:** the ammo numbers, `DROPS` weights, blast radii (`r` in `fire`).

## 3. Part B: bunkers

- A bunker is a small grid of cells (12x9) with the top corners cut and an arch at the bottom. A hit removes the cell and, by chance, its 8 neighbours, so shots chew ragged holes.
- Only alien shots and descending aliens damage bunkers. **Your own shots pass through them** (a choice: it keeps the weapons fun).

## 4. Part C: waves and rules

- A wave is cleared when `F.n` (alive count) hits 0. After 1.8s `nextWave()` makes a new formation lower down (up to 6 levels lower) and fresh bunkers. Aliens shoot more and move faster each wave.
- You lose when lives reach 0 or the lowest alien reaches the ship's row ("The aliens landed").
- Extra life every 2000 points (max 6 lives). Best score is saved per style.
- Controls: arrows or A / D, Space (hold), drag on the screen, on-screen buttons. **Auto-fire** is a setting (on by default on touch screens).

## 5. Part D: divers, the background saucer and the look

- **Divers:** every few seconds (Classic: every 7 to 12s from wave 2, max 1 to 2; New: every 2.5 to 5s, max 2 to 4) the lowest alien of a random column leaves the grid (`alive[i] = 0`) and becomes an object in `G.dv`. It sways with a sine wave while loosely steering toward you, fires one shot, and is worth double. If it flies off the bottom it **returns to its slot**. The wave is only cleared when the grid is empty **and** no diver is in the air (`checkClear`).
- **Background saucer:** a dim non-shootable saucer drifts across the top now and then (`G.bg`), just for atmosphere. The red saucer you can shoot is separate.
- **Classic speed:** the hop timer is now `max(.1, (.07 + .75*alive/total) / (1 + level*.06))` and the drop is 11px, so the last aliens no longer rush down. (There are no weapons to make up for it.)
- **Look:** New style has a cached nebula and planet, parallax stars, additive glow on sparks and explosions, a shaded ship with an animated engine. Classic has red / white / green bands like the old cellophane screen overlay, shaded bunkers, a glowing ground line, and a CRT overlay (vignette and scanlines) painted once and reused.

## 6. Things to check

- Tested by a bot in Chromium for both styles and both sizes (every weapon killed aliens, wave change, game over, aliens-landed, phone-size layout). **Not tested on a real phone.** Check the on-screen buttons and dragging first.
- "75% smaller" is taken as 75% smaller in width and height. At that size aliens are about 8px wide on the game's 480px width, which is small on a phone, so a 50% setting is included.
