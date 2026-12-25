[[_TOC_]]

# Chapter 23: Connect 4 (drop discs, line up four, a computer that nearly never misses a trick)

> **Who this is for:** a junior developer. Read [Chapter 22](chap22-learning) first: it explains the shell, the worker and negamax, which this chapter reuses.
> **Status:** built and tested: the win check agrees with a second, slow checker on 3,000 random games; the search agrees with plain minimax; levels beat each other in order; page driven in a phone-size browser. **Not yet tested on a real phone.**
> **Files:** `projects/_g/shell.js`, `projects/ch23/{meta.json, extra.json, body.html, game.css, game.js, engine.js}`, `tools/icon23.py`.

---

## 1. The big picture

- 7×6 classic board (also 6×5 small and 8×7 big). Take turns dropping a disc; it falls to the lowest free spot. First to four in a row wins.
- Same extras as Chapter 22: computer at four levels, two players, undo, hint, save/resume, records.
- New here: a **falling-disc animation with a small bounce**, a hover column, a winning-line highlight.

## 2. Rules engine

- Board: `Int8Array(C*R)`, index `row*C + col`, **row 0 is the bottom**. This makes "drop" simple: the next free row of column `c` is `h[c]` (a *height* array).
- A move is just a column number. Legal = column not full.
- **Win check looks only around the new disc.** For each of 4 directions count same-colour discs forward and backward; 4 or more wins. That is much cheaper than scanning the whole board and also gives the winning line to highlight.
- **How I tested it:** a second, deliberately slow checker scans the entire board after every move of 3,000 random games on all three sizes. They never disagree.

## 3. The computer player

### 3.1 Search
Negamax with alpha-beta (Chapter 22) plus these Connect 4 specific tricks:

| Trick | Why |
|---|---|
| **Try the middle first** (`ORDER`) | Middle columns are stronger, so good moves come first and alpha-beta prunes more |
| **Win now?** | If any column wins right now, return immediately |
| **Must block?** | If the opponent wins somewhere next move, that column is the *only* move to consider. Two such columns = I have lost |
| **Do not give a square away** | Skip a move if the disc *above* it would let the opponent win (unless forced) |
| **Transposition table** | The same position can be reached by different move orders. Remember its result (key from Zobrist hashing) and reuse it |

### 3.2 Zobrist hashing (the position key)
Give every (cell, colour) a random 32-bit number. A position's key is the XOR of the numbers of its discs. Adding or removing a disc is one XOR, so the key updates in one step, and two different orders reaching the same position give the same key.

### 3.3 Evaluation
Look at every group of 4 cells in a line (a *window*). If only one colour is in it, it scores more the more discs it has (1, 6, 30). Windows with both colours score 0 (nobody can use them). Plus a small bonus for the middle columns.

### 3.4 Levels

| Level | How it plays |
|---|---|
| Easy | Takes a win, usually blocks, otherwise likes the middle with a lot of luck |
| Medium | 4 moves ahead, sometimes plays the second best |
| Hard | Up to 9 moves ahead in 0.6 s |
| Expert | Iterative deepening up to the end of the game within 2 s, with the table. If it finds a forced win it stops early |

Tests (alternating who starts, 7×6): Easy beat random 8–2, Medium beat Easy 9–1, Hard beat Medium 8–0, Expert vs Hard 2 wins and 2 draws (a draw against a strong opponent is a good sign: Connect 4 is a first-player win only with perfect play).

### 3.5 Checking the search
For 25 random positions late in a 6×5 game, I compared the search's result (win, loss or draw) with a plain full-width minimax. They agreed every time. If the table or pruning were wrong, they would disagree.

## 4. Drawing

- The board is drawn **in front of** the discs with round holes cut using one path and the `evenodd` fill rule, so discs appear to fall *behind* the board.
- Fall time uses `t = a * sqrt(distance)`: a longer fall takes longer but not proportionally. Position is `y0 + (y1-y0) * p*p` (gravity), then a short sine bounce.
- The canvas size depends on the board size, so `fit()` recreates it when you change size.

## 5. Mistakes to expect

| Mistake | What happens |
|---|---|
| Row 0 at the top | Drop logic needs "next free from the top" and gets messy |
| Checking wins on the whole board each move | Works, but slow in the search and gives no winning line |
| Searching columns left to right | Same answer, but far slower (poor pruning) |
| Putting the unfinished depth's result in the table | Wrong values come back later. Clear or ignore after a time-out |

## 6. Exercises
1. Add the "Pop Out" variant (you may remove a disc from the bottom of your own colour).
2. Make a 4-player version (hard: what changes in negamax?).
3. Show a small bar of how good each column is (use the scores `rootSearch` already returns).
4. Add a "five in a row on 9×7" size.

## 7. Glossary

| Word | Meaning |
|---|---|
| Height array | How many discs each column holds |
| Window | A group of 4 cells in a line |
| Transposition table | A memory of positions already searched |
| Zobrist hash | A position key made by XOR-ing random numbers |
| Forced move | The only move that avoids losing right away |
