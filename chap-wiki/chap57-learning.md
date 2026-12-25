[[_TOC_]]

# Chapter 57: Mahjong Puzzles, a guided tour of the core code

> **How to read this:** each part says *what it does*, *the key lines*, *what you can change* and *what breaks if you do*.
> **Idea:** four kinds of Hong Kong or Taiwan mahjong puzzle: which tiles win, which tile to throw, how many faan or tai a hand is worth, and which winning tile scores most. Every puzzle is made fresh and every answer is worked out by the same rules code as chapter 55.
> **Files:** `projects/ch57/mjcore.js` and `mjart.js` (copied from chapter 55: tiles, winning shapes, scoring, pictures), `mjpuz.js` (the puzzle makers and answer checkers), `game.js` (screen, points, explanations), `tools/rulecheck.js` (3,600 checks).

---

## 1. The four ideas

- **Idea 1, build a winning hand first, then spoil it.** `genSets` builds a complete hand (4 sets and a pair, or 5 in Taiwan) shaped by a theme: all chows, one suit, one suit plus honours, all pungs, dragons, winds. `build` then turns some sets into exposed melds (chow, pung, exposed or hidden kong), adds flowers, and picks seat and round winds. A puzzle is that hand with one tile taken away (for 'what wins?' and 'best tile'), one tile swapped for a useless one (for 'keep or toss?'), or left whole (for 'count the faan').
- **Idea 2, the answer is computed, never stored.** 'What wins?' tries all 34 tile kinds with `waits` and scores each with `score`, because a tile can finish the shape and still be too small to win (Hong Kong minimum faan, setting). 'Count the faan' is one call to `score`. 'Best tile' scores every winning tile and keeps the top one. The checker in `tools/rulecheck.js` recomputes all of them with a separate brute-force loop.
- **Idea 3, 'keep or toss?' counts what you cannot see.** For each tile you could throw, the code removes it, finds the winning tiles of what is left, and adds up how many copies of those tiles are still unseen: four, minus the ones in your hand, in melds, and in the pile of thrown tiles. The best throw has the most. The puzzle is only kept if the best throw wins by a clear margin (no ties) and at least two or three throws keep you ready, so there is a real choice. The table of thrown tiles is made after the first pass, leaning towards the winning tiles, so it changes the answer.
- **Idea 4, make, test, retry.** Each maker loops: build a random hand, check the puzzle is fair for the chosen level (few winning tiles on Easy, more or trickier ones on Hard; few scoring lines on Easy, many on Hard; unique best answer), and try again if not. The random numbers come from a seed, so the same seed always gives the same puzzle. After a few hundred tries it takes what it has, so you never wait.

## 2. How a few parts work

- **Tile pictures** come from `MA.tileImg`, turned into small images once and reused, so a hand is plain HTML buttons that wrap on a small screen.
- **Points.** 3 for a first-try answer, 1 for a second try or after a Hint, 0 if the answer is shown. A wrong faan or best-tile choice is greyed out; a wrong throw clears your selection; a wrong 'what wins?' tells you how many were right, extra, and missing.
- **Explanations.** 'What wins?' says how each tile completes the hand (`MP.how` lists the chow or pung or pair it makes). 'Keep or toss?' lists every throw that keeps you ready with its waits and tiles left. The scoring puzzles list every scoring line, the total, and the payment (Hong Kong table or 30 + 10 per tai).
- **Levels** change the number of exposed melds (up to 1, 2 or 3), the hand themes, and how fussy the puzzle maker is.

- **Three languages.** The 🌐 bar switches English / 繁體 / 简体 at once, and the choice is saved. Words live in one table (`D`) as English plus hand-written Traditional. Simplified is not written twice: `tools/mksc.py` makes a character table (`mjsc.js`) and every piece of text goes through it when 简体 is on. The tile faces redraw with 万 and 发 too, and messages are stored as functions so they change language along with the screen.

## 3. Things to check

- Tested by a bot: 3,600 checks on made puzzles for both rule sets, all levels and minimum faan settings (hand sizes, no tile used more than four times, winning tiles against brute force, the best throw against brute force with no ties, scoring lines adding up to the answer, one clear best tile), and by a scripted browser run of all four puzzle kinds in both rule sets.
- **Not tested on a real phone.** Check that the tile pictures are big enough to read and that the 34-tile picker is easy to tap.
- House rules differ from table to table. This uses the same rules as chapter 55 and leaves out seven pairs, nine gates and the rarer limit hands.
- 'Keep or toss?' only looks at the number of winning tiles left. It does not weigh what the hand scores, or what other players might be holding.
- The Chinese wording (including Cantonese-style names like 胡咩牌) was written by me and not checked by a native speaker. The page title and header stay English.
