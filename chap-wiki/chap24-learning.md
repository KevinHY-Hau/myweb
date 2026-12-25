[[_TOC_]]

# Chapter 24: Connect 5 (five in a row, also called Gomoku)

> **Who this is for:** a junior developer. Read [Chapter 22](chap22-learning) (shell, worker, negamax) and [Chapter 23](chap23-learning) first.
> **Status:** built and tested: the win check agrees with a slow checker on 800 random games (both rules, three board sizes); the engine finds a win and blocks a four; levels beat each other in order; page driven in a phone-size browser. **Not yet tested on a real phone.**
> **Files:** `projects/_g/shell.js`, `projects/ch24/{meta.json, extra.json, body.html, game.css, game.js, engine.js}`, `tools/icon24.py`.

---

## 1. The big picture

- Stones go on the **crossings** of a 13×13, 15×15 (default) or 19×19 grid. Black goes first. First to five in a row wins.
- **Two rules:** *Free* (five or more wins) and *Exactly 5* (six or more does not count).
- Black has a real advantage in this game. So playing White against Expert is a proper challenge.
- Phone help: tap once to **aim** (crosshair and a ghost stone), tap the same spot again to place. Switch off in settings.

## 2. Rules engine

- `board = Int8Array(N*N)`, a move is a cell index, every empty cell is legal.
- After each stone, `runAt` counts the run through it in 4 directions. Free: length ≥ 5 wins. Exact: length must be exactly 5. The same function returns the cells so the winning line can glow.
- Draw when the board is full.

## 3. The computer player: the big idea is "windows"

### 3.1 Windows
A *window* is 5 cells in a row. On a 15×15 board there are 4 × 11 × 15 = 660 of them. For each window I keep two counters: black stones inside and white stones inside.

| Black / White in the window | Worth |
|---|---|
| only black, 1 / 2 / 3 / 4 / 5 stones | +1, +12, +150, +2,500, +300,000 |
| only white | the same, but negative |
| both colours | 0 (nobody can ever win there) |

The **total score** is the sum over all windows. When a stone is placed, only the ≤ 20 windows covering that cell change, so the score updates in 20 small steps and can be undone in 20. That is what makes a deep search possible. (Re-scanning the whole board each time would be 40 times slower.)

### 3.2 Which moves to try
Only squares within 2 of an existing stone (`near[]` counters, updated with every put/take). Each is given a quick *heuristic*: attack value (what I gain) plus defence value (what the opponent would gain there), and the best few are searched first.

### 3.3 Forced moves, the same idea as Connect 4
- I can make five now → do it.
- The opponent can make five next move → I must block. Two different such squares → I have lost.

### 3.4 Search width
Alpha-beta over only the best K moves: 12–14 at the top, 7–8 deeper. The depth is 2 (Medium), up to 5 (Hard), up to 9 (Expert) within the time limit, with iterative deepening, like Chapter 22.

### 3.5 Levels

| Level | How it plays |
|---|---|
| Easy | Sees a direct win, blocks a four 75% of the time, otherwise picks a decent square with luck |
| Medium | 2 moves ahead, sometimes second best |
| Hard | Up to 5 moves ahead in 0.9 s |
| Expert | Up to 9 moves ahead in 2.2 s |

Tests (15×15, alternating colours): Easy beat random 10–0, Medium beat Easy 10–0, Hard beat Medium 6–2, Expert beat Hard 4–0.

### 3.6 Tactics test
A black four with open end: the engine plays the winning square; as White it blocks an open four; it also answers an open three by taking one of its ends. These small hand-made positions are the fastest way to catch a broken threat check.

## 4. Drawing and input

- Stones sit on crossings, so board coordinates use `Math.round((x - M) / CS)` (nearest crossing), not `floor`.
- Letters skip "I" (like Go boards) so it is not confused with 1.
- Stones pop in with a short overshoot; the last stone gets a red ring; the winning five glow.
- 19×19 has small cells on a phone. That is the reason for the tap-twice option.

## 5. Mistakes to expect

| Mistake | What happens |
|---|---|
| Searching every empty cell | 225 moves at every level: the search never gets deep |
| Evaluating by scanning the whole board each time | Correct, but too slow to look ahead |
| Forgetting that a window with both colours is worth 0 | The computer thinks dead lines are valuable |
| Using `floor` to find the nearest crossing | Taps land on the wrong stone |
| Overline rule forgotten | In "Exactly 5" games a six wins by mistake |

## 6. Exercises
1. Add a rule that stops Black from making a double three (a *3-3 ban*, as in Renju).
2. Show the computer's top 3 candidate squares as faint numbers (the search already sorts them).
3. Add "swap": after Black's first move, White may swap sides. How would the shell know?
4. Make Easy sometimes miss a block 40% of the time instead of 25%.

## 7. Glossary

| Word | Meaning |
|---|---|
| Window | 5 cells in a line, with counters for each colour |
| Open three / open four | Three or four in a row with both ends free (a four cannot be stopped) |
| Overline | Six or more in a row |
| Heuristic | A quick guess of how good a move is, used to order the search |
