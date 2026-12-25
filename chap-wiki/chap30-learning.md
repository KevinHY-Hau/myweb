[[_TOC_]]

# Chapter 30: Countdown Numbers, a guided tour of the core code

> **How to read this:** each part says *what it does*, *the key lines*, *what you can change* and *what breaks if you do*.
> **Idea source:** my own Excel macro (`genFormula`, `genNum`, `runClock`) and the UK TV numbers round. Code is my own.
> **Files:** `projects/ch30/game.js`, `body.html`, `game.css`, `meta.json`, `tools/icon30.py`, `pwa/`.

---

## 1. The whole thing in four ideas

- **Idea 1, two number pools.** Small 1 to 10, big 25, 50, 75, 100 (the sheet has big up to 250). You choose Big or Small six times.
- **Idea 2, a solver tries everything.** It builds every value reachable from every subset of the six numbers (`solve`). That is at most a few tens of thousands of values, so it takes about 40 ms.
- **Idea 3, the solver makes two things possible.** It picks a target that *can* be reached (the macro did the same by building the target from the numbers), and it shows the computer's answer at the end.
- **Idea 4, you build the answer one step at a time.** Number, operation, number: two tiles become one. That avoids brackets, works on a phone, and undo is just a list of snapshots.

## 2. Part A: macro vs this game

| Macro | This game |
|---|---|
| `genNum(isBig)` picks from column J (small) or K (big), no duplicates | `draw(kind)` takes a card out of the deck, so no number is over-used |
| `genFormula` builds a chain until the answer is a whole number from 101 to 999 | `solve` lists everything reachable; the target is a random reachable value from 101 to 999 |
| `Computer Solution` sheet | the solution box at the end, as steps and as one line |
| `runClock`, 30 pie slices turn red | `drawClock`, a ring of slices; 30, 60 or 90 seconds, or no timer |

## 3. Part B: the solver (`solve`)

```js
best[mask] = Map(value -> node)        // mask = which of the 6 numbers are used
for each mask, for each split into two parts s and t:
    for each pair (a from s, b from t):  a+b, a*b, big-small, big/small if whole
```
- A node is `{v, op, l, r}` so the answer can be turned back into steps (`stepsOf`) and one line with the fewest brackets (`expr`).
- Rules like the show: whole positive results only; ×1 and ÷1 are skipped because they do nothing.
- **Change it:** allow negative or fractions by removing the checks in `add(...)`. The map will grow a lot.
- **Careful:** it keeps one way per value (the first found), so it may differ from what you would write, but it is always correct. A test checked every stored answer by recalculating it.

## 4. Part C: playing and scoring

- `clickTile`: first tile, then `setOp`, then second tile. `-` must stay positive, `÷` must divide exactly, else a message and nothing changes.
- Hitting the target ends the round at once. **Declare** or time out uses the closest tile you have.
- Points: exact 10, within 5 is 7, within 10 is 5. A hint halves them.
- **Today's puzzle:** the date seeds the random function, so everyone gets the same numbers (2 big, 4 small) and target.

## 5. Part D: testing

- The solver found `(3 + 100) × 6 × 75 ÷ 50 + 25 = 952` for 25, 50, 75, 100, 6, 3 and every one of 18,000 stored answers was rechecked.
- A bot picked six numbers through the buttons and played the computer's answer with taps; the game scored it exact.

## 6. Try it yourself

- Add a "letters and numbers" mix, or a streak bonus.
- Show how many numbers the answer used and give a small bonus for fewer.
