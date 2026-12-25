[[_TOC_]]

# Chapter 68: Furious Kingdoms 烈国 (2D weapon fighter)

> **Idea:** a 2D one-on-one weapon fighting game in the spirit of classic arcade fighters and Soul Calibur, with **10 animal generals** in Chinese armour. Each has their own weapon, normal attacks, special moves, a super, and cloth that swings as they move. Play the computer (3 levels), a friend on one keyboard, or watch two computers fight.
> **Files:**
> - `chap68/game.html`: the whole game in one canvas (rules, poses, drawing, sound, computer player).
> - `chap68/index.html`: the chapter page. It shows `game.html` in an iframe, and the game tells the page its height with `postMessage`, so the frame always fits.
> - No art files: everything is drawn by code.
> **Before this:** Chapter 13 (hit timing and telegraphs), Chapter 58 (fixed-step games), Chapter 2 (a settings schema).

---

## 1. How to play

- **Keys:**
  - Player 1: A D W S to move, F G H J R T to attack.
  - Player 2: the arrow keys, and `, . / ; M '`.
  - On a phone: on-screen buttons, held sideways.
- **Attacks:** light (a chain of up to 3), heavy, crouching attacks, jumping attacks, two specials, and a **super**.
  - The super needs a full **chi** bar (100). Chi fills by hitting, and a little by being hit.
- **Motion inputs,** as in arcade fighters:
  - quarter-circle forward (↓↘→): special 1;
  - dragon punch (→↓↘): special 2;
  - quarter-circle back (↓↙←): a counter stance.
- **Blocking:** hold back. A standing block stops high and overhead attacks; a crouching block stops lows.
  - A blocked hit still takes 10% "chip" damage, but never the last point of health.
- **Counter stances** (for example the cat's tai chi redirect): if hit during the stance window, you redirect the blow, stun the attacker, and can reflect arrows.
- **Rounds:** best of 3, 60 seconds each. At time-out, the one with more health (as a fraction of their maximum) wins.
- **The 10 generals:** cat, dog, lion, tiger, panda, dragon, wolf, elephant, unicorn and eagle. Each has a Chinese name, its own weapon (sword, staff, greatsword, three-section staff, hammer, crescent halberd, spiked club, spiked shield, lance, bow) and its own speed, health and reach.
- **3 stages:** Temple Courtyard 寺院, Bamboo Forest 竹林, Night Fortress 夜城.

## 2. The game loop: fixed 60 ticks per second

- The screen redraws as often as the browser allows, but the **game steps exactly 60 times a second**. An accumulator adds the real time passed, and runs `stepGame()` once for every 1/60 s collected.
- Everything is counted in **frames**: move lengths, hit windows, stun. That is how fighting games are designed and talked about ("this move is 14 frames").
- **Hit-stop:** on a hit, the whole game freezes for 3 to 18 frames (bigger hits, longer freeze). It is the single biggest reason a hit feels heavy.

## 3. Moves as data

- **A move is an object:**
  - `total` frames;
  - `hits` (the frame windows when it can hit);
  - `dmg`, `stun` and knockback;
  - `low` or `ovh` (overhead) for blocking;
  - `launch` (knocks the other fighter into the air);
  - `cls` (what it may be cancelled into);
  - `kf`, a list of **keyframe poses**.
- **One template, many moves.** `mv({...})` fills in defaults, so each move only states what is different.
- **Builders for whole weapon styles:**
  - `aChop`, `aSwing`, `aThrust`, `aSpin`, `aUpper`, `aLow` and `aKick` make a normal attack from a few numbers;
  - `family()` and `scaleM()` copy a set of moves and scale their speed and damage for a heavier or lighter fighter.
  - That is how 10 fighters fit in one page.
- **Cancels:** a light attack that hits can cancel into another normal; a stronger normal can cancel into a special; anything except the super can cancel into the super. This is the rule that makes **combos** possible.
- **Combo scaling:** each extra hit in a combo does 14% less damage, down to 35% at most. This stops one combo from winning a round.

## 4. Poses, joints and "what you see is what hits"

- **A pose is a handful of numbers:** body drop, lean, both feet, both hands, weapon angle, head tilt.
- **Each move is keyframes of poses,** blended with easing (`sample(kf, t)`). Animation is data, not hand-drawn frames.
- **Arms and legs are placed by two-bone IK** (`ik2`). Given the shoulder and where the hand must be, it works out where the elbow goes (the law of cosines). Bend direction is fixed, so elbows never flip.
- **Hit boxes come from the poses.** `derive()` plays each move's hit frames, finds where the weapon and hand really are, and builds the hit box from that.
  - Change an animation and the hit box follows automatically.
  - What the player sees really is what hits.
- **Secondary motion:**
  - sashes, tassels, robe panels and tails are **chains of points** (Verlet style): each point follows the one before at a fixed distance, with gravity and a little wind;
  - they swing on their own when the fighter turns or is hit, which makes the drawings feel alive.
- **Ink-painting look:**
  - shapes are filled with a gradient from a light direction;
  - outlines are thick ink lines;
  - a white "flash" pass shows a hit.

## 5. The computer player

- Every few frames it picks a **mode**:
  - far away: approach, dash in, jump, or shoot (if it has a projectile);
  - close: poke, heavy, special, low attack, retreat, wait.
- **Level changes two numbers:** reaction (how often it notices your attack and blocks, high or low as needed) and aggression (how often it chooses to attack).
- **Specials and cancels:**
  - it cancels into specials during its own hit;
  - it uses the super when it is full and close;
  - grabbers grab when you are near and on the ground;
  - anti-air moves when you jump in.
- **Check (run for this page):** every general played every other general once on each side, computer against computer on Hard (90 matches, about 73 s each, no draws).

| General | Matches won (of 18) |
|---|---|
| Eagle | 13 |
| Unicorn | 13 |
| Dragon | 12 |
| Cat | 10 |
| Dog | 9 |
| Elephant, lion, tiger, wolf | 7 each |
| Panda | 5 |

- The ranged and long-reach fighters do best when the computer plays both sides. That is one match per pairing, so treat it as a hint for balancing, not a verdict.

## 6. Common mistakes

- **Tying game speed to the frame rate.** On a 120 Hz screen the fight would run twice as fast. Step the game at a fixed 60 per second.
- **Drawing hit boxes by hand.** They drift away from the animation as it is tuned. Derive them from the poses.
- **No damage scaling.** Long combos end rounds instantly.
- **Reading motion inputs too strictly.** Players are not perfect. The input reader (`seq`) accepts the directions in order within an 18-frame window, with in-between directions allowed.

## 7. Exercises

1. Add a training mode that shows the hit boxes and frame data of the last move.
2. Make the computer learn: count which of your attacks it blocked late, and block those earlier next time.
3. Add a "guard break": blocking too many heavy attacks in a row stuns the blocker.

## 8. Honest limits

- Balance was checked only by computer-vs-computer matches, which favour some styles. Human testing will change the numbers.
- Two players share one keyboard. Some keyboards cannot register many keys at once, so a few combinations may be dropped.
- Not tested on a real phone. Check that the on-screen buttons are big enough when held sideways.
- The genre is inspired by classic fighters and Soul Calibur. The characters, moves, art and sounds are original, with nothing taken from those games.
