[[_TOC_]]

# Chapter 22: Othello (a two-player board game with a computer opponent that searches ahead)

> **Who this is for:** a junior developer who knows basic HTML, CSS and JavaScript.
> **Status:** built and tested: the rules engine matches the known move counts, the four levels beat each other in the right order (script matches), and the page was driven in a phone-size browser (moves, AI reply, undo, hint, save and resume). **Not yet tested on a real phone.**
> **Prerequisite:** [Chapter 5](chap5-learning) (chess engine idea), [Chapter 21](chap21-learning) (canvas drawing).
> **Files:** `projects/_g/shell.js` (shared by Chapters 22 to 24), `projects/ch22/{meta.json, extra.json, body.html, game.css, game.js, engine.js}`, `tools/icon22.py`.

---

## 1. The big picture

- **Goal:** trap enemy discs in a straight line between your new disc and one of your own. They all flip. Most discs when nobody can move wins.
- **Modes:** vs computer (Easy / Medium / Hard / Expert, you pick Black, White or random) or two players on one device.
- **Extras:** undo, hint, legal-move dots, last-move ring, flip animation, 4 disc styles, 4 boards, save and resume, a win/loss record per level.

### Three files, three jobs

| File | Job | Why separate |
|---|---|---|
| `engine.js` | Rules and the computer player. **No drawing, no page.** | The same code runs in the page, in a Web Worker, and in Node for testing |
| `shell.js` | Everything every board game needs: setup buttons, turns, AI calls, undo, hint, save, records | Written once, used by Chapters 22, 23 and 24 |
| `game.js` | Draws the board, animates, turns taps into moves | The only part that is different for each look |

```mermaid
flowchart TD
  TAP[Tap a square] --> HM[shell.humanMove]
  HM --> PL[engine.play: flips, next turn, pass, game over]
  PL --> ST[game.js onState: start animation]
  PL --> AI{Computer's turn?}
  AI -->|yes| W[Web Worker runs engine.job]
  W --> PL
  PL --> SV[save moves list]
```

---

## 2. The rules engine (`engine.js`)

### 2.1 The board
`Int8Array(64)`: 0 empty, 1 black, 2 white. Square `i = row*8 + col`. A typed array is small, fast, and cheap to copy.

### 2.2 Rays: the trick that makes flipping simple
For every square, I pre-compute **rays**: the list of squares you meet walking from it in each of the 8 directions until the edge. Then:

```js
function flipsAt(b, me, i, out) {
  out.length = 0; if (b[i] !== EMPTY) return out;
  for (const ray of RAYS[i]) {
    let k = 0; while (k < ray.length && b[ray[k]] === opp) k++;        // walk over enemy discs
    if (k > 0 && k < ray.length && b[ray[k]] === me) for (let j = 0; j < k; j++) out.push(ray[j]);   // closed by my own disc
  }
  return out;
}
```
A move is legal if this returns at least one disc. No `if (row > 0 && col < 7 ...)` edge checks at move time, because the edge is already baked into the rays.

### 2.3 Passing and the end
After a move, the next player is the opponent **if they have a move**. Otherwise I move again (the opponent *passes*, and `s.passed` remembers who, so the screen can say so). If neither can move, or the board is full, the game is over.

### 2.4 How I know the rules are right
I count every possible game sequence to a depth (*perft*) and compare with the numbers published for Othello: 4, 12, 56, 244, 1396, 8200, 55092 for depths 1 to 7. My engine gives exactly those. If a rule were wrong anywhere (a missed direction, a pass bug), these numbers would drift.

---

## 3. The computer player

### 3.1 Minimax with alpha-beta (the idea)
Imagine looking ahead: "if I play here, they play there, then I play...". Score the end positions, assume each side picks its best, and choose the move with the best outcome. **Negamax** is minimax written so both sides use the same code: `score = -negamax(opponent)`. **Alpha-beta** skips branches that cannot change the answer, so the search can go much deeper.

### 3.2 The evaluation (how a position is scored)
When the search stops (depth 0), a position needs a number. Mine mixes:

| Part | Meaning |
|---|---|
| Square values | Corners +100, squares touching a corner −20 or −50 (they hand the corner over), edges small plus |
| Mobility | How many moves I have vs. them: having options is power in Othello |
| Corners owned | Corners cannot ever be flipped |
| Frontier | Discs touching empty squares give the opponent moves: fewer is better |
| Disc count | Only matters near the end (early on, fewer discs is often better!) |

The weights change with the game phase (`early` factor).

### 3.3 Iterative deepening and the clock
Search depth 1, then 2, then 3 and so on, until time is up. If the clock runs out in the middle of a depth, throw that depth away and use the last finished one. The previous best move is tried first next time (good ordering = more pruning).

### 3.4 Perfect endgame
With 8 (Hard) or 13 (Expert) empty squares left, the search ignores the evaluation and plays **to the end**, counting real discs. That is exact, so the computer cannot blunder the ending.

### 3.5 The four levels

| Level | How it plays |
|---|---|
| Easy | Takes the move that flips the most, 30% random |
| Medium | Looks 3 moves ahead; 25% of the time plays the second best |
| Hard | Up to 6 moves ahead in 0.7 s, perfect for the last 8 |
| Expert | Up to 12 moves ahead in 1.8 s, perfect for the last 13 |

My test (alternating colours): Easy beat random 8–2, Medium beat Easy 8–0, Hard beat Medium 6–0, Expert beat Hard 2–0.

---

## 4. The shell (shared by Chapters 22 to 24)

- **State is rebuilt from the list of moves.** `moves = [19, 18, 17, ...]`. To undo: remove the last move(s) and replay from the start. To save: store the list. To resume: replay it. There is no separate "undo stack" to get out of sync.
- **Undo against the computer** removes the computer's move *and* yours, so it is your turn again.
- **The computer runs in a Web Worker.** The worker is made from the engine's own source (`ENGINE.toString()` into a Blob), so there is no second file. If a browser refuses workers, the same call runs in the page.
- **Stale answers are ignored.** Each request has a `token`. If you undo while the computer is thinking, the old answer arrives and is thrown away.
- **A short delay (about 0.4 s)** is added so a fast reply does not feel like it jumped out of nowhere.
- **Records** are stored per level (and one for two players).

---

## 5. Drawing (`game.js`)

- One canvas, logical size 480×480, scaled by CSS.
- Discs are radial gradients (a bright spot top-left, dark at the rim) plus a shadow.
- **Flip animation:** squeeze the disc horizontally (`scaleX = |cos(πt)|`) and swap colour at the middle. Each flipped disc starts a bit later the further it is from the new disc, so the flip ripples outward.
- **Animation state is separate from game state.** `shown[]` holds what is on screen; `anims{}` holds discs that are mid-animation. When animations end, `shown` catches up with the real board.

---

## 6. Mistakes to expect

| Mistake | What happens |
|---|---|
| Forgetting the pass rule | The game freezes when a player has no move |
| Counting discs as the early-game score | The computer grabs discs and loses badly (more discs early = fewer options) |
| Using the evaluation in the endgame | Throws away a position that could be solved exactly |
| Not discarding the unfinished depth after a time-out | The computer plays a random-looking move from a half-searched list |
| Letting an old AI answer arrive after Undo | A move appears from nowhere (the `token` fixes it) |

## 7. Exercises
1. Add a "show flips" option: when you hover a legal square, show which discs would flip.
2. Add a 6×6 board. What needs to change? (Tip: look at everything that says 8 or 64.)
3. Make Medium more human: sometimes miss a corner. Where would you put that?
4. Add an "opening book": the computer's first move is chosen at random from the 4 symmetric ones.

## 8. Glossary

| Word | Meaning |
|---|---|
| Negamax | Minimax where both sides use the same function and you flip the sign |
| Alpha-beta | Cut off branches that cannot change the result |
| Mobility | Number of legal moves a side has |
| Frontier | Discs next to empty squares |
| Perft | Counting all move sequences to a depth, to test the rules |
| Web Worker | A background thread so the page does not freeze |
