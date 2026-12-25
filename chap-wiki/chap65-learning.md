[[_TOC_]]

# Chapter 65: Pirate Cannons (turn-based physics)

> **Idea:** two cartoon pirate ships take turns firing across the sea. Drag back to aim, and the wind and air drag bend the shot. Wooden blocks splinter, anything cut off falls into the sea, and a ship that loses too much hull sinks. Each round, both sides pick an upgrade.
> **Files:** one page, `chap65/index.html`. Inside it, the **rules and physics** (`PC`: `newWorld`, `fire`, `update`, upgrades and the computer, nothing that draws) sit apart from the **screen** (canvas drawing, drag to aim, sounds, overlays). The online part adds `worker/src/games/ch65.js` on the server.
> **Before this:** Chapter 35 (fixed-step ball physics), Chapter 58 (rules that report events, not pictures).

---

## 1. How to play

- **Win:** kill the enemy **captain** (he sits in the cabin at the back), or **sink** the enemy ship.
- **Aim:** drag on your ship. Choose **pull** (drag back like a slingshot) or **point** (drag towards the target) in the settings. A dotted guide shows the start of the path; the Spyglass upgrade makes it longer.
- **Shells:**

| Shell | What it does |
|---|---|
| Cannonball | Unlimited. All-round. |
| Heavy shot | 2.2 × the weight. Slower, less pushed by wind, shoves the ship hard. |
| Chain shot | 4 × damage on sails, 2.5 × on masts, weak on hulls. |
| Grapeshot | 5 small balls in a fan. Wipes out crew on deck. |
| Bomb | Explodes on contact. Hits everything within 3.6 blocks. |

- **Upgrades** (3 cards each round, pick one; the enemy picks too): iron plating, deck shield, strong mast, repair crew, more powder, spyglass, and packs of 3 special shells.
- **Settings:** difficulty (easy / normal / hard), wind (none / light / normal / strong), aiming style, upgrades on or off.

## 2. The five big ideas

- **Idea 1, a ship is a grid of blocks.** 14 × 10 cells. Each block has a type with its own **hit points and mass**: hull 200 / 0.35, iron 520 / 1.0, deck 170, mast 150, sail 28. The hull is 3 rows (10, 12, 14 wide), with a raised bow, a hollow stern cabin for the captain, a mast and sails.
- **Idea 2, damage is energy.** A shot carries `E = ½ m v²`. Each shell has a multiplier per block type (chain × 4 on sails).
  - If `E` is more than the block can take, the block breaks and the ball **goes on, slower** (the leftover energy sets the new speed).
  - If not, the block loses that much hp and the ball stops.
- **Idea 3, anything not joined to the hull falls off.** After every break, a flood fill starts from the bottom hull rows and walks to touching blocks. Any block it never reaches turns into falling debris. That is how one lucky shot can drop a whole mast and sails.
- **Idea 4, floating is real (but simple).** Each intact hull cell under the waterline pushes up.
  - A binary search finds the depth where **upthrust = weight** (22 halvings). That depth is where the ship wants to sit.
  - A spring pulls the ship towards that depth, and another tilts it towards the side where the weight is.
  - Lose hull at the waterline, or add heavy iron, and the ship sits lower. If no depth can hold the weight, it **sinks**.
- **Idea 5, the turn is a small state machine.** `aim → fly → settle → (next side) → upgrade → aim`.
  - **settle** waits until everything is quiet (no flying balls, debris landed, ships still), or 4.5 s at most.
  - Only then does the turn pass, so nobody fires at a ship that is still rocking.

## 3. How a shot flies

- **Every frame runs 4 small physics steps** (sub-steps), so a fast ball cannot jump through a block between frames.
- **Forces:** gravity, plus wind divided by √mass (heavy shot drifts less), plus air drag proportional to speed².
- **Muzzle speed:** `34 × (1 + 0.1 × powder) × power ÷ √(mass × count)`. That is why grapeshot (5 small balls) is slow, and why "more powder" adds range.
- **The sea:** the surface is two sine waves moving in time. A ball that touches the water slows fast (`v × e^(−7 dt)`) and is gone in under a second.
- **Hits:** the ball's position is turned into the ship's own grid coordinates (the ship rocks and tilts), then the nearest block within the ball's radius is tested. Wood is tested before crew, so a pirate behind a wall is covered.

## 4. The computer player

- **Pick a shell:** weighted dice. Chain shot when the enemy still has many sails, grapeshot when several crew are alive, a bomb often.
- **Pick a target:** the captain (65% of the time when he is alive), or the middle of the hull. Masts for chain shot.
- **Find the shot by simulating:** `trace()` flies a pretend ball (same gravity, wind and drag, no ships) for 7 random angles. For each angle it scans power in steps of 0.035, then 0.006 near the best one, and keeps the closest miss.
- **Make it human:** add noise to the angle and power. The noise depends on difficulty, shrinks after each shot ("learning the range"), and shrinks more with the Spyglass upgrade.
- **Check:** 40 computer-vs-computer battles (normal level) all ended, all by a captain kill, after **7.7 rounds on average**.

## 5. Online: two phones, one sea (lockstep)

The hard part. Physics is chaotic: a tiny difference becomes a different splinter, and then a captain who lives on one screen and dies on the other.

- **The server does not run physics.** `ch65.js` only keeps the **turn order**, the **move list** and a **seed**. Moves are numbers:
  - shot = `(1 + shell) × 10⁷ + angle×10 × 10⁴ + power×1000`
  - upgrade card = `100 + card` (103 = none)
  - `90 + side` = "this side won"
- **Both phones run the same physics, so they must get the same numbers:**
  - **Seeded random numbers** (mulberry32) instead of `Math.random`. The generator's state is visible, so it can be copied.
  - **A fixed time step** (1/60 s), not "however long the frame took".
  - **Its own `sin`, `cos`, `exp`, `atan`, `hypot`.** Browsers may round these differently; `+ − × ÷` and `sqrt` must be rounded the same by every browser (IEEE 754). The page shadows `Math` inside the physics with versions built only from those, using range reduction and short series. They match the browser's results to about 1 part in 10¹⁵.
  - **Quantised inputs:** the local shot is fired with the same rounded angle and power that goes over the wire.
- **Snapshots:** each move is applied to a copy of the world taken **the moment it started waiting** (aim or upgrade). A phone that is a little behind or ahead still starts the move from the identical state. A phone that is behind fast-forwards (no sound) to the waiting point first.
- **The end:** each phone's sea decides who won. The loser's phone reports it at once, and the winner's phone reports after 4 s, in case the loser's phone has gone.
- **Check:** two browsers played a whole 26-round battle. After every move both worlds were compared field by field (block hp, crew, wind, time): **36 checks, identical every time**. A reload in the middle rebuilt the same sea, and the rematch swapped sides.

## 6. Common mistakes (and what they break)

- **Variable `dt` in a shared simulation.** Fine offline, fatal online: two phones would never agree.
- **Calling `Math.random()` inside the physics.** Same problem. Every random number must come from the world's own seeded generator.
- **Forgetting the structure check after a break.** Floating masts in mid-air.
- **Testing a ball only where it ends up each step.** Fast shots go straight through thin sails. Sub-steps fix it.

## 7. Exercises

1. Add a new shell (for example "fire shot" that damages neighbours over time). Add it to `AMMO`, `MULT` and the upgrade list.
2. Make the AI prefer the mast when your ship has the iron-plating upgrade.
3. Online: send a short hash of the world with each move, and show a warning if the two phones disagree.

## 8. Honest limits

- Online, **the result is reported by the players' phones**, and shell counts are not checked by the server. Fine between friends, not for a ranked game.
- Online, the waves jump back a little at the moment of firing (the shot starts from the snapshot). The muzzle smoke hides most of it.
- Not tested on a real phone, or with Safari and Chrome playing each other online. Same results there are expected from the maths, but not proven.

## Glossary

- **Sub-step:** one frame cut into smaller physics steps for accuracy.
- **Lockstep:** every player runs the same simulation and only the inputs are shared.
- **Deterministic:** same start and same inputs give exactly the same result, every time, on every machine.
