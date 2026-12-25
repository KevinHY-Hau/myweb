[[_TOC_]]

# Chapter 35: Pool, a guided tour of the core code

> **How to read this:** each part says *what it does*, *the key lines*, *what you can change* and *what breaks if you do*.
> **Idea:** top-down pool with its own physics. Play 8-ball against the computer, or solve trick-shot puzzles. Physics, computer player, trick-shot finder, drawings, sounds and code are my own.
> **Files:** `projects/ch35/sim.js` (physics, shared), `game.js` (rules, drawing, input, computer player), `tricks.js` (the trick shots), `tools/gentricks.js` (finds them), `tools/mktricks.py`, `body.html`, `game.css`, `meta.json`, `tools/icon35.py`, `pwa/`.

---

## 1. The six ideas

- **Idea 1, one physics file for everyone.** `sim.js` steps the table at a fixed `1/180` second. The game animates it, the computer player runs it "in its head", and the trick-shot finder runs it thousands of times. Same shot, same result, everywhere.
- **Idea 2, what happens each step.** Friction slows each ball (`v -= (45 + .55v) dt`), pockets swallow balls whose centre enters them, cushions bounce (keeping 78% of speed), and overlapping balls are pushed apart and swap speed along the line between their centres (`e = .95`).
- **Idea 3, spin is a small cheat that feels right.** *Follow* and *draw* add or remove speed along the hit line, once, at the cue ball's first ball collision. *Side spin* kicks the cue ball sideways when it hits a cushion, then halves.
- **Idea 4, a recorder.** The sim writes down what happened: first ball hit, cushions before that, every pot (with how many cushions the ball touched and who touched it last), and a cue-ball pot. Rules and trick goals are just questions about that record (`judge`, `analyze`).
- **Idea 5, the computer tries shots.** `aiPlan` lists aim lines (the "ghost ball" line for each target and pocket, plus every 20 degrees), tries three powers each, scores the result (own pots +100, foul -300, early 8 -1000, win +3000) and picks. Easy, Normal and Hard differ by how often it picks the best and how wobbly its aim is. Hard also tries follow and draw. The work is done a few milliseconds at a time (`drive`, a generator) so the page never freezes.
- **Idea 6, trick shots are found, not designed.** `gentricks.js` makes a layout (random for bank and kick; built backwards from a pocket for combination and double), searches angles, powers and spin with the real sim, then keeps only shots that still work when the aim is nudged. Each stored level has a verified answer, used by the Hint button.

## 2. Table, sideways or upright

- The table is 800 x 400 units. `toC` / `toW` convert world to canvas and back; on a narrow portrait screen they swap x and y, so the table stands up. Balls are drawn upright, and the pointer uses the inverse.

## 3. Aiming and shooting

- Drag on the table: the aim angle is the direction from the cue ball to your finger. The guide ray finds the first ball or cushion it meets (`rayInfo`), draws the ghost ball, the target ball's path (yellow), and one cushion bounce when set to Long.
- Power slider, the arrows nudge the aim by 0.3 degree (hold to repeat), spin dot (up follow, down draw, sideways english). SHOOT first plays a short cue-stick strike, then calls `shoot`.

## 4. 8-ball rules (simplified)

- Player breaks first, then alternate. Table is open until the first legal pot sets who has solids or stripes. Potting your own ball keeps your turn. A foul (cue ball potted, nothing hit, wrong ball hit first) gives the other side the cue ball anywhere. The 8 wins only when all your balls are down and no foul; any other way of potting it loses. An 8 potted on the break is put back.
- Not included: "a ball must touch a cushion after contact", called pockets, push shots.

## 5. Trick shots

- Four kinds: **bank** (pot after a cushion), **kick** (cue hits a cushion first), **combination** (cue hits A which pots B) and **double** (pot two balls at once). Gold ring = ball to pot, blue ring = ball to hit first.
- Stars: 1-2 tries 3, up to 5 tries 2, else 1. Using the hint caps at 1. After a miss the balls reset but your aim stays so you can tweak it.

## 6. Things to check

- The test bot fired every stored solution through the real game and each one succeeded; a scripted player played 8-ball turns against the computer with no errors; rule cases were checked one by one.
- **Not tested on a real phone.** Check dragging to aim and the small spin dot first.
- Tight shots: some trick shots only work inside a window under one degree. Use the arrow buttons, or the Hint.
- The computer is decent but not clever about leaving the cue ball in a good place.
