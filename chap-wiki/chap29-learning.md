[[_TOC_]]

# Chapter 29: Word Search, a guided tour of the core code

> **How to read this:** each part says *what it does*, *the key lines*, *what you can change* and *what breaks if you do*.
> **Idea source:** a port of the VBA macro in my own Excel word-search workbook (`generateWordSearch`, `creategrid`, `laydownWords`), plus extras.
> **Files:** `projects/ch29/game.js`, `words.js`, `body.html`, `game.css`, `meta.json`, `tools/icon29.py`, `pwa/`.

---

## 1. The whole thing in four ideas

- **Idea 1, same recipe as the macro.** Shuffle the words, take the first N, drop each into the grid at a random spot and direction, then fill empty cells with random letters.
- **Idea 2, overlap is allowed only when letters match.** A cell must be empty or already hold the same letter. That is how words cross.
- **Idea 3, check the result.** After filling, count how often each word appears. If a word shows up twice by accident, refill the random letters and check again.
- **Idea 4, drag snaps to 8 directions.** The line from the first cell to the pointer is rounded to the nearest 45 degrees.

## 2. Part A: macro vs this game

| Macro (`Main.bas`) | This game |
|---|---|
| `NUM_WORD = 10` | Number of words (4 to 20) |
| `GRID_W / GRID_H = 20` | Grid size (8 to 25) |
| `MAX_LEN = 10` | Longest word (6 to 16) |
| `IS_CAP = True` | CAPITAL letters |
| direction `1 to 8` | Easy (2 ways), Medium (4), Hard (8, same as macro) |
| `Chr(65 + Rnd*26)` filler | same, lowercase then shown as capitals |

## 3. Part B: placing a word (`gen`)

```js
d = random direction; r, c = random start
end = start + d * (len-1)        // must stay inside the grid
every cell empty or same letter  // else try again (up to 400 times)
```
- Words that sit inside another word (or its reverse) are skipped, otherwise a short word would be "found" inside a long one.
- If a word cannot be placed in 400 tries, another one is taken.
- **Daily:** same code, but the random function is a seeded one from the date and settings.

## 4. Part C: selecting

- `snap(start, pointer)`: angle = `round(atan2(dy,dx) / 45deg)`, length = pointer distance along that direction, clamped to the grid.
- `lineText` reads the letters along the line. A word counts if it equals the text **or its reverse**.
- Tap mode: tap the first letter, then the last. Handy on phones.

## 5. Part D: testing

- A script made 15 puzzles for each of 12 setting mixes and checked: every word is at its stored place, and appears **exactly once** in the grid.
- A bot then solved a whole puzzle with real mouse drags.

## 6. Try it yourself

- Add a "no backwards" mode: use `DIRS.easy` plus the two diagonals going down.
- Print mode: `copy()` already makes plain text; add a button that opens `window.print()` on a print-only page.
