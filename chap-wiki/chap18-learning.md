[[_TOC_]]

# Chapter 18: Sun and Moon (a "tango" puzzle: two symbols, no three in a row, equal counts, with = and × clues)

> **Who this is for:** a junior developer who knows basic HTML, CSS and JavaScript.
> **Status:** built and tested (phone-size screen, taps). The generator's puzzles were re-checked by a second program (Python). Not yet played on a real phone by the site owner.
> **Prerequisite:** [Chapter 16](chap16-learning) (offline generator, symmetries), [Chapter 17](chap17-learning).
> **Files:** `projects/ch18/{meta.json, body.html, game.css, game.js, gen.js, puzzles.js}`, tools `tools/genall.js`, `tools/verify.py`.

---

## 1. The big picture

### 1.1 What we built

Fill the grid with two symbols (sun and moon). Rules:
1. No more than **two of the same symbol in a row**, across or down.
2. Every row and column has the **same number** of each symbol.
3. A **=** between two squares means they are the same, a **×** means different.

| Item | Detail |
|---|---|
| Sizes | 4x4, 6x6, 8x8, 10x10 |
| Levels | Easy, Normal, Hard (Hard needs one "what if" step) |
| **Options you asked for** | **8 symbol pairs** (sun/moon, cat/dog, heart/star, red/blue discs, apple/pear, flower/clover, X/O letters, triangle/circle), coloured squares on or off, tap order |
| Variety | 8 symmetric versions, and the two symbols can be swapped |
| Other | undo, hint, clear, pause, timer, best per size and level, daily, save and resume, installable |

### 1.2 Why these choices

| Decision | Why | What you give up |
|---|---|---|
| Store the puzzle as **1 and 2**, never as pictures | The rules do not care what the symbols look like. Symbol choice is a setting | None |
| Puzzles by a **human-style solver** | I wanted puzzles that are solvable by thinking, not guessing | More code than a plain solver |
| **Greedy clue removal** | Start from a full solution with all clues, remove one at a time while the puzzle stays solvable by logic | Takes a little time offline |
| Swapping the two symbols is allowed | The rules are symmetric between 1 and 2 | Nothing |

---

## 2. How the pieces fit

::: mermaid
flowchart TD
  SOL[random valid full grid] --> CL[all clues: givens + = and ×]
  CL --> RM[remove clues one by one]
  RM --> LS{logic solver still finishes?}
  LS -- yes --> RM
  LS -- no --> UNDO[put it back]
  RM --> OUT[puzzle]
  OUT --> VER[verify.py: row-by-row search must find exactly 1]
  OUT --> JS[puzzles.js]
:::

---

## 3. Part A: the generator

### 3.1 The logic solver

It applies the rules the way a person would, again and again until nothing changes:

| Technique | Example |
|---|---|
| **Pairs** | `☀ ☀ _` means the third is 🌙 |
| **Sandwich (X_X)** | `☀ _ ☀` means the middle is 🌙 |
| **Count completion** | a row of 6 that already has three ☀ must have 🌙 everywhere else |
| **Edges** | `=` copies a known symbol, `×` flips it |
| **Look-ahead (Hard only)** | try one guess; if it breaks a rule, the opposite is true |

**If this solver can finish the puzzle, the answer is also unique** (each step is forced). Hard puzzles are the ones that need look-ahead, so Easy and Normal can be solved without any guessing.

### 3.2 Why also a second checker?

`tools/verify.py` does **not** use techniques. It lists every legal row (rows with equal counts and no three in a row), then searches row by row and counts solutions up to 2. A second program written a different way catches bugs in the first.

---

## 4. Part B: the game

### 4.1 State and tap

`G.v[i]` is 0, 1 or 2. Tap cycles empty, first, second, empty (order in settings). Given squares cannot change.

### 4.2 Showing mistakes

```js
// three in a row
if (v[a] && v[a] === v[b] && v[a] === v[c]) bad.add(a), bad.add(b), bad.add(c);
// too many of one symbol in a line
if (count(line, s) > N / 2) mark all of that symbol red
// edge clues
if (v[a] && v[b] && ((v[a] === v[b]) !== !!e.same)) red
```

### 4.3 Drawing the = and × badges

Each badge belongs to the *left or upper* square and is placed on its right or bottom border, centred. They are circles whose size comes from the board size:

```css
.edge{font-size:calc(var(--fs)*.3);width:1.5em;height:1.5em;border-radius:50%;...}
.edge.r{right:-.75em;top:50%;transform:translateY(-50%)}
```

---

## 5. Mistakes I made

| Mistake | Symptom | Fix |
|---|---|---|
| `(seed >> 3) % 3` for the daily level | Negative index, crash on some days | Use `>>>` (unsigned shift) |
| Badge `em` units relative to a tiny font | Badges almost invisible | Size from `--fs` |
| Level name inside the BOARD stat | Text wrapped on phones | Level shown in the message line |
| Trusting only my own solver | Risk of shared bugs | Second, differently written checker |

---

## 6. Exercises

1. **Easy:** add a new symbol pair to `SYMS` and the settings list.
2. **Easy:** make "tint squares" use your own colours.
3. **Medium:** add a hint that *explains* the rule used ("sandwich", "pair", ...). The solver already knows which one it used.
4. **Medium:** count mistakes and show them on the win screen.
5. **Hard:** add a 3-symbol version (each symbol exactly N/3 times). Which rules change?

## 7. Glossary

| Term | Meaning |
|---|---|
| **Takuzu / Binairo** | The classic name of the no-three-in-a-row puzzle |
| **Edge clue** | The = or × between two squares |
| **Propagation** | Deductions forced by the rules |
| **Look-ahead** | Try a guess for one step to see if it breaks a rule |
| **Greedy removal** | Remove clues one at a time, keep the removal if the puzzle is still fine |

## 8. Ideas for later

- A tutorial puzzle that introduces one technique at a time.
- A "one mistake allowed" relaxed mode for kids.
