[[_TOC_]]

# Chapter 51: Senet, a guided tour of the core code

> **How to read this:** each part says *what it does*, *the key lines*, *what you can change* and *what breaks if you do*.
> **Idea:** Senet is the ancient Egyptian race game. Five pieces each on an S-shaped track of 30 houses, four throwing sticks (1 to 4, or 5 when none is marked), extra throws on 1, 4 and 5, **swapping** places with an enemy piece instead of capturing it, and special houses (Rebirth, Happiness, Water and the last three). The rules are Timothy Kendall's reconstruction. The computer is **expectimax**, like the Ur chapter.
> **Files:** `projects/ch51/senet.js` (track, throws, moves, swaps, computer player, no drawing), `game.js` (drawing, input, animation, game flow), `tools/rulecheck.js` (rule checks, computer-only games, strength checks), `body.html` (includes the written rules), `game.css`, `meta.json`, `tools/icon51.py`.

---

## 1. The five ideas

- **Idea 1, a piece is one number.** A house from 1 to 30, or 31 for "off". A player is five numbers. The S shape is only for drawing: `cellOf(h)` turns a house number into a column and row (odd rows run backwards), so the rules never see the bend.
- **Idea 2, the throw is a small table.** Four coin flips give 0 to 4 marked sides; 0 counts as 5. That gives `[4, 6, 4, 1, 1] / 16` for rolls 1 to 5. The same table drives the real throw and the computer's look-ahead, and the rule check counts all 16 outcomes to confirm it. A roll of 1, 4 or 5 gives another throw.
- **Idea 3, a target house goes through a short list of tests.** Past 31, or past 26 without landing on it: illegal. Exactly 31: bear off. A blockade (three in a row) on the way: illegal. Your own piece: illegal. An enemy piece: swap, unless it is protected (next to a friend) or on a safe house (26, 28, 29, 30). House 27: the water, which sends the piece to 15 or the first free house behind it. If nothing can move forward, the same tests are run backwards.
- **Idea 4, a swap is just two assignments.** Your piece takes the target house and the enemy piece takes the house you left. Because both are plain numbers, the screen can animate it from the same data.
- **Idea 5, expectimax with a memo.** `snVal` averages over the five rolls (weighted by chance) and for each takes the best move; an extra throw keeps the same player to move (no sign flip). The score is progress, a bonus for borne-off pieces and a small one for pairs. Lookahead helps less than in most games because Senet is mostly luck: in tests Normal beats Easy about two games in three and Hard is only a little better than Normal.

## 2. The screen

- Throw, then tap a glowing piece. A ring shows where it lands (orange = swap, blue = water, gold = a plain move). If only one move is possible it plays itself (a setting).
- The ankh marks house 15, the star house 26, the waves house 27, and the dots on 28, 29 and 30 show the throw that takes a piece off.
- Options: protection and blockades on or off, who starts, the computer level, board colours, pass and play.

## 3. Things to check

- Tested by a bot: the set-up, the roll table, extra throws, own-piece blocking, swaps, protected pairs, blockades (and with the rules off), landing exactly on 26, the water with 15 and 14 taken, safe houses, bearing off from 26, 28, 29 and 30, backward moves only when stuck, winning, 12 computer-only games that never put two pieces on one house, and the whole screen at phone width.
- Nobody knows the exact ancient rules. Sources differ on the meaning of the last houses, on protection and on whether a throw of 5 exists. These are written on the page.
- Hard is only a little stronger than Normal, because luck decides so much.
