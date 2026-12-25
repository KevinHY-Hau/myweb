[[_TOC_]]

# Chapter 44: Aeroplane Chess 飛行棋, a guided tour of the core code

> **How to read this:** each part says *what it does*, *the key lines*, *what you can change* and *what breaks if you do*.
> **Idea:** the classic dice race. Four planes each, a 52-square ring in four colours, a six to take off, colour jumps, a shortcut that flies across the board, landing on a rival sends it home, exact throw into the goal. 2 to 4 players: play the computer or pass and play.
> **Files:** `projects/ch44/aero.js` (rules and the computer player, no drawing), `game.js` (board, die, input, animation, game flow), `tools/rulecheck.js` (rule checks and 400 computer-only games), `body.html` (includes the written rules), `game.css`, `meta.json`, `tools/icon44.py`, `pwa/`.

---

## 1. The five ideas

- **Idea 1, one number per plane.** A plane is `-1` (hangar), `0` (its take-off square), `1..49` (the rest of the ring), `50..54` (its own home column) or `55` (goal). Player `p`'s number `k` sits on ring square `(13p + k) mod 52`, and ring square `a` has colour `a mod 4`. That one trick makes every take-off square the owner's colour, makes "own colour" simply "k is a multiple of 4", and lets the home column be off the ring so it can never be attacked.
- **Idea 2, a move is resolved into stops.** `aeResolve` turns "plane i with throw r" into a list of stops: walk, then maybe a **jump** (+4 on your own colour), and maybe a **fly** (+12 from the shortcut square, also reached by a jump that lands on it, so jump and fly chain). Captures are checked at every stop. Bounce-back at the goal is `55 - (overshoot)`.
- **Idea 3, turns are a tiny state machine.** `aeThrow` records the throw, counts sixes and applies the three-sixes penalty (the planes moved by those sixes go home). Then the caller plays a move with `aePlay` or `aePass`. A six always gives another throw, even when nothing can move.
- **Idea 4, a computer from a score table.** `aeScore` adds up: progress, taking off (more if nothing is out yet), captures (more for a plane that had come far), reaching the goal or the safe home column, and subtracts **danger**: how many enemy planes are 1 to 6 squares behind the landing square, plus enemy take-off squares. Easy adds big random noise, Hard none.
- **Idea 5, proving it.** `tools/rulecheck.js` checks the colours, take-off, each jump and shortcut chain, captures (single and stacked), home column, bounce, three sixes, the win, and plays 400 computer-only games with every player count and rule mix to make sure they finish.

## 2. The screen

- Fixed 640 x 640 canvas on a 17 x 17 grid in the **traditional cross shape** (copied from a classic printed board): the track is two squares thick, so lane squares are 2 wide, tip squares are 2 tall and each corner is a 2 x 2 square cut along its diagonal into two triangles (one for each of the two arms that meet there). Each arm has 13 track cells. Going clockwise round an arm: the inner-corner triangle, two squares, the outer-corner triangle, five tip squares, the outer triangle, two squares and the inner triangle. `RING` builds the top arm once and rotates it 4 times to get the 52 cells (each with its own polygon and centre), and `ringIdx(p, k)` turns a player's number into a place on it. The middle lane of each arm is the coloured home column that ends in a triangle in the middle; the hangars are solid corner squares.
- **Shortcut:** the dashed arrow of a colour starts at that colour's first own-colour square (number 4) and flies 12 squares ahead to the other end of the next arm, exactly as the arrows on the printed board go from one inner corner to the other. An option lets the plane jump once more after landing.
- **Seats:** every colour has a row with a tick to play it, a plane style (with a little preview) and a tick for a computer player. 2 to 4 colours can play, any mix of people and computers (all computers is a demo). Board looks: Classic, Pastel, Night, Wood.
- **Plane styles:** each seat picks a look (classic colour disc, white disc with a colour plane, F-16, F-22, B-2 bomber, chopper with a spinning rotor, UFO, sci-fi starfighter, 1942 P-38 Lightning, 1942 biplane) or Random, and *Shuffle all* re-rolls them. Every style is a small drawing function, nose up, in a 20 x 20 box (`SKINS`); random avoids giving two players the same look when it can.
- A throw is a big die (tap it or the Roll button, or press Space). If more than one move is possible the movable planes pulse and show a dashed ring where they would land; tap a plane or its landing ring. If only one move exists it is played for you (a setting).
- Planes glide along the squares; a jump or flight is a straight glide. A captured plane stays on the board until the winner has landed.

## 3. Things to check

- Tested by a bot: all rule checks, 400 computer-only games, a six to take off and a choice of planes, a shortcut flight with a capture, the win screen, and a phone-width page. **Not tested on a real phone.** Check tapping planes in the crowded hangar first.
- Aeroplane chess has many family versions. This one: a six (or any even number) takes off, a colour jump of 4, a shortcut of 12, three sixes lose the planes moved by them, planes only get hit where they stop, and exact finish with bounce-back. Planes passed over by a flight are not hit.
- By default you are Red (bottom) against three computers; tick or untick colours and the computer boxes to change that.
