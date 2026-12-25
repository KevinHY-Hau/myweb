[[_TOC_]]

# Chapter 46: Backgammon (Tawla), a guided tour of the core code

> **How to read this:** each part says *what it does*, *the key lines*, *what you can change* and *what breaks if you do*.
> **Idea:** the national board game of the Middle East (Tawla, Tavla, Shesh Besh). Two dice, 15 checkers each, race home and bear off. One engine plays three rule sets: **Backgammon** (hit a lone checker, doubling cube), **Plakoto** (pin a lone checker instead of hitting it, close to Egypt's Mahbousa) and **Fevga** (no hitting, a point with any enemy checker is closed).
> **Files:** `projects/ch46/bg.js` (board, moves, rules, scoring, computer player, no drawing), `game.js` (drawing, input, animation, game flow), `tools/rulecheck.js` (rule checks and computer-only games), `body.html` (includes the written rules), `game.css`, `meta.json`, `tools/icon46.py`, `pwa/`.

---

## 1. The five ideas

- **Idea 1, each player has a route number, the board has a point number.** Points are numbered 1 to 24 round the board. A player's *route index* counts how far a checker still has to go: 24 = the start, 1 = the last point before bearing off. White uses `index = point`. Black uses `25 - point`, except in Fevga where both go the same way round and Black's route is `24 - ((12 - point) mod 24)`. The tables `idx[player][point]` and `abs[player][index]` are built once per variant, and after that every rule is written in route numbers ("move `d` closer to home") and never mentions a direction.
- **Idea 2, a die is one step.** A roll is a list of dice (`[a, b]`, or `[a, a, a, a]` for doubles). `bgSteps(S, p, d)` returns every single move one die allows: enter from the bar, move to an open point, or bear off. A turn is just playing the dice list down to empty. Hitting, pinning and blocking are three versions of one question, "may I land on point `t`?": enemy count at most 1 (Backgammon), enemy count 0 (Fevga), enemy count 0 or a single unpinned checker (Plakoto).
- **Idea 3, "use as many dice as you can" by search.** The rule says you must play both numbers if possible, and if only one can be played it must be the larger. `bgMaxUse` finds the most dice that can still be played from a position (depth-first, with a memo keyed by the position and the dice left). `bgLegal` keeps only the first steps that don't lose a die, and if only one die can ever be played, only the larger. Finishing the game counts as using every die, so a winning move is never filtered out. This is also why doubles are cheap: the memo makes four moves cost about the same as three.
- **Idea 4, one engine, three games.** The variant is a string on the state and only three places look at it: `can(t)` (may I land here), the first-checker and six-point rules (Fevga) and the pin bookkeeping and "mother" rule (Plakoto, in `bgApply`). A pin is a flag per point (`pin[a]` = whose checker is pinned) that is cleared when the pinner leaves. Scores differ too: gammon and backgammon with the cube, "mars" (loser has borne off nothing) = 2 in the other two.
- **Idea 5, a computer that measures risk.** `bgPlans` lists every distinct final position for the dice on the table (with a visited set, so doubles stay fast). `bgEval` is "pips ahead" plus structure: points made (home points are worth more), runs of points, stacked checkers, checkers on the bar and, above all, **blots weighted by the chance of being hit** (`bgHitRolls` counts the rolls out of 36 that reach the blot, including combined and doubled steps through open points). A blot is dangerous only if the *other* side rolls next, so the same blot counts a third as much for the player who is about to roll. Easy adds big noise; Hard also looks at the opponent's best reply to its top five candidates over all 21 rolls. Cube advice turns the evaluation into a win chance and doubles at about 70 to 92%, takes above 26%.

## 2. The screen

- Tap a checker (or the bar): ringed spots show where it can go. Tap one to move. Tap the selected checker again to play it with the bigger die. Dragging works too. A glowing tray means "bear off here".
- Forced moves (only one possible) play themselves, a setting. **Undo move** takes back single steps within your turn; the dice come back.
- Pins in Plakoto show the pinned checker at the bottom of the stack with a pin icon. The starting corners of Plakoto and Fevga are dashed.
- The cube sits in the right-hand tray: in the middle until someone doubles, then on its owner's side.

## 3. Things to check

- Tested by a bot: set-ups and pip counts for all three variants, blocking, hitting and the bar, both-dice and larger-die cases (dead rolls, forced order, one die only), doubles, bearing off (exact, higher, highest only), single, gammon and backgammon scores, the cube, Plakoto pins, pin release and the mother rule, Fevga's first-checker rule, closed points and six-in-a-row, computer-only games in all three variants, a strength check (Normal beats Easy about 4 times in 5; Hard is about even with Normal), then the screen: taps, undo, hit, win, cube cards, whole Plakoto and Fevga games, phone width. **Not tested on a real phone.** Check tapping tall stacks first.
- The computer is a casual player, not a bot-grade engine. Its cube advice is a rule of thumb. There is no Crawford rule and no match play, only a running score.
- House rules vary a lot. Plakoto's mother rule and Fevga's six-in-a-row rule are the common versions; Egyptian Mahbousa, Turkish Tavla and Iranian Nard sometimes differ in the details.
